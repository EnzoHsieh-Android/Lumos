#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# MIT licensed. Full text: scripts/lumos header, or LICENSE at
# https://github.com/EnzoHsieh-Android/Lumos
"""push_queue.py — 同一台機器的推送檢查與整套測試排隊,一次只跑一份(只用標準函式庫;只給工具鏈本體用,不裝進消費專案)。

為什麼要有:好幾個會談同時推送時,測試互搶資源變慢而假紅,整次推送要重來(Projects/推送排隊與挑測試修復_計劃)。
★排隊不是檢查★:等到上限、鎖用不了都只印一行原因,呼叫端照常跑完全部檢查,不准拿它當略過的理由。

用法有兩種:
  測試執行器  在自己的程序裡叫 acquire("整套測試"),回來的檔案要一直留著,程序結束鎖就放掉。
  推送掛鉤    背景起 `push_queue.py hold --hook-pid <掛鉤> --status <檔>`:結果寫進狀態檔後一直握著鎖,掛鉤不在了就結束。
              掛鉤是 bash,自己握著鎖的話檔案描述子會被測試起的常駐程序繼承走、放不掉,所以由這支不起子程序的小程序握。
"""
import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

HELD_ENV = "LUMOS_PUSH_QUEUE_HELD"    # 內部標記:上層已經排過(不論有沒有拿到),底下的不再排
WAIT_ENV = "LUMOS_PUSH_QUEUE_WAIT"    # 使用者調總等待秒數;0 是試一次、拿不到就不等
WAIT_DEFAULT = 3000                   # 50 分鐘:加上一次推送最長約 60 分鐘,湊在背景工具 120 分鐘的上限裡
WAIT_MAX = 3600
LOAD_WAIT = 300                       # 拿到鎖之後等負載降下來最多幾秒(握著鎖等,不能長:後面的人都在等)
LOAD_FACTOR = 3                       # 一分鐘負載超過核心數的幾倍算太忙
TICK = 1.0
REPORT_EVERY = 60
_GO = "照常跑完全部檢查,不略過"


def _say(msg):
    print("排隊:" + msg, file=sys.stderr, flush=True)


def _load_lumos():
    """載入隔壁的主程式:家目錄的信任檢查與「是不是在雲端」都用它那一份,不另寫。"""
    import importlib.machinery
    import importlib.util
    loader = importlib.machinery.SourceFileLoader("_lumos_for_queue", str(Path(__file__).resolve().parent / "lumos"))
    mod = importlib.util.module_from_spec(importlib.util.spec_from_loader("_lumos_for_queue", loader))
    loader.exec_module(mod)
    return mod


def wait_limit(environ):
    """總等待秒數:只收 0 到 3600 的半形整數;看不懂就講一聲、用預設(nan、inf 這種值不能變成無限等)。"""
    v = environ.get(WAIT_ENV)
    if v is None or v == "":
        return WAIT_DEFAULT
    if re.fullmatch(r"[0-9]{1,4}", v) and int(v) <= WAIT_MAX:
        return int(v)
    _say(f"{WAIT_ENV} 只收 0 到 {WAIT_MAX} 的整數,改用預設 {WAIT_DEFAULT} 秒")
    return WAIT_DEFAULT


def _mins(secs):
    return f"{secs:.0f} 秒" if secs < 60 else f"{secs / 60:.0f} 分鐘"


def _holder(fd):
    """鎖檔裡寫的持有者,一行人話;讀不懂回「不知道是誰」。內容只拿來印,控制字元拿掉。"""
    try:
        d = json.loads(os.pread(fd, 4096, 0).decode("utf-8", "replace"))
        txt = f"程序 {int(d['pid'])}({d['what']},{d['cwd']},{d['since']} 開始)"
    except (OSError, ValueError, KeyError, TypeError):
        return "不知道是誰(還沒寫下來)"
    return "".join(c for c in txt if c.isprintable())[:300]


def _open_lock(lumos):
    """開鎖檔,回 (檔案描述子, 開不了的原因)。目錄與鎖檔的檢查都用主程式既有那一份(不是自己的、別人可寫、經過符號連結、不是一般檔都不用)。"""
    if not lumos._mkdir_trusted_under_home(".cache", "lumos"):
        return None, "家目錄底下的 .cache/lumos 不能信任或建不出來"
    fd = lumos._regular_own_fd(Path.home() / ".cache" / "lumos" / "push-queue.lock", os.O_RDWR | os.O_CREAT, 0o600)
    return (fd, None) if fd is not None else (None, "鎖檔開不了(沒有權限,或那個位置不是自己的一般檔)")


def _wait_lock(fd, limit, flock, start, clock, sleep, alive=lambda: True):
    """非阻塞地試,每秒一次;拿到回 True,到上限回 False。等的時候馬上印一次、之後每分鐘印一次。
    alive 回假就馬上不排了(替掛鉤排隊的小程序:掛鉤都不在了還排下去,會白佔名額、一直印字)。"""
    said = None
    while alive():
        if flock(fd):
            return True
        waited = clock() - start
        if waited >= limit:
            _say(f"等到上限({_mins(limit)})還沒輪到,在等 {_holder(fd)};不等了,{_GO}。")
            return False
        if said is None or waited - said >= REPORT_EVERY:
            _say(f"在等 {_holder(fd)},已等 {_mins(waited)},最多等 {_mins(limit)}。")
            said = waited
        sleep(min(TICK, limit - waited))
    return False


def _wait_load(limit, load, cores, start, clock, sleep, alive=lambda: True):
    """一分鐘負載超過核心數的 LOAD_FACTOR 倍就再等,最多 LOAD_WAIT 秒、也不超過總上限。"""
    began, said = clock(), None
    while alive():
        try:
            now = load()
        except (OSError, AttributeError):
            return
        if now <= cores * LOAD_FACTOR:
            return
        waited = clock() - began
        cap = min(LOAD_WAIT, max(0, limit - (began - start)))
        if waited >= cap:
            _say(f"機器還是很忙(一分鐘負載 {now:.0f},{cores} 核心),已等 {_mins(waited)};不等了,{_GO}。")
            return
        if said is None or waited - said >= REPORT_EVERY:
            _say(f"機器很忙(一分鐘負載 {now:.0f},{cores} 核心,要降到 {cores * LOAD_FACTOR} 以下),已等 {_mins(waited)},最多等 {_mins(cap)}。")
            said = waited
        sleep(min(TICK, cap - waited))


def _flock_fn():
    """核心檔案鎖:拿著的程序結束或被殺掉,核心自己放鎖。沒有的平台(Windows)回 None。"""
    try:
        import fcntl
    except ImportError:
        return None

    def take(fd):
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except BlockingIOError:
            return False
    return take


def acquire(what, load=None, cores=None, clock=time.monotonic, sleep=time.sleep, alive=lambda: True):
    """排隊。拿到回檔案描述子(留著就是握著鎖,別關);不用排、排不到、用不了回 None——三種都照常往下跑。"""
    if os.environ.get(HELD_ENV):
        return None
    flock = _flock_fn()
    if flock is None:
        _say(f"這個平台沒有檔案鎖,這次不排隊;{_GO}。")
        return None
    try:
        lumos = _load_lumos()
        in_ci = lumos._in_ci()
    except Exception as e:   # 載入主程式丟什麼都有可能;排隊壞掉不能擋推送,但要講出來
        _say(f"主程式載不進來({type(e).__name__}),這次不排隊;{_GO}。")
        return None
    if in_ci:
        return None
    limit, start = wait_limit(os.environ), clock()
    fd, why = _open_lock(lumos)
    if fd is None:
        _say(f"{why},這次不排隊;{_GO}。")
        return None
    try:
        got = _wait_lock(fd, limit, flock, start, clock, sleep, alive)
    except OSError as e:
        _say(f"鎖用不了({e.strerror}),這次不排隊;{_GO}。")
        got = False
    if not got:
        os.close(fd)
        return None
    me = {"pid": os.getpid(), "what": what, "cwd": os.getcwd(), "since": time.strftime("%H:%M:%S")}
    try:
        os.ftruncate(fd, 0)
        os.pwrite(fd, json.dumps(me, ensure_ascii=False).encode("utf-8", "replace"), 0)
    except OSError:
        pass   # 寫不下來只影響別人看不到在等誰,鎖照樣有效
    _wait_load(limit, load or (lambda: os.getloadavg()[0]), cores or os.cpu_count() or 1, start, clock, sleep, alive)
    return fd


def _hold(args):
    def alive():
        return os.getppid() == args.hook_pid
    fd = acquire("推送檢查", alive=alive)
    if fd is not None and not alive():   # 沒拿到就不看:沒有檔案鎖的平台上父程序編號對不上,不回報的話掛鉤會說這支壞了
        return 0
    tmp = args.status + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write("got\n" if fd is not None else "none\n")
    os.replace(tmp, args.status)
    if fd is None:
        return 0
    null = os.open(os.devnull, os.O_RDWR)   # 不握著掛鉤的輸出:`git push | tee` 要收得了尾
    os.dup2(null, 1)
    os.dup2(null, 2)
    while alive():
        time.sleep(0.5)
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="push_queue.py", description="推送檢查與整套測試的排隊;平常由推送掛鉤與測試執行器自己叫。")
    h = p.add_subparsers(dest="cmd", required=True).add_parser("hold", help="拿鎖、寫狀態檔、握到掛鉤結束")
    h.add_argument("--hook-pid", type=int, required=True)
    h.add_argument("--status", required=True)
    return _hold(p.parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
