#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# MIT licensed. Full text: scripts/lumos header, or LICENSE at
# https://github.com/EnzoHsieh-Android/Lumos
"""push_queue.py — 同一台機器的推送檢查與測試共用名額,滿了就排隊(只用標準函式庫;只給工具鏈本體用,不裝進消費專案)。

為什麼要有:好幾個會談同時推送時,測試互搶資源變慢而假紅,整次推送要重來(Projects/推送排隊與挑測試修復_計劃)。
★排隊不是檢查★:等到上限、鎖用不了都只印一行原因,呼叫端照常跑完全部檢查,不准拿它當略過的理由。

名額算「一次操作」(敲一次測試、一次推送、一次殺傷力驗證),分三隊,一次操作只排一隊、只等一張(Projects/本機測試共用名額_計劃):
  HEAVY  推送檢查與整套,一次一份
  LONG   挑幾支跑、估計超過 SHORT_SECS 秒,以及主程式自己開測試的檢查
  SHORT  估計 SHORT_SECS 秒以內;沒有長的在等時可以借用長的空名額
★先領到才開始計時★:逾時都從領到之後算,底下的子程序帶 HELD_ENV 不再排,所以排隊不會害測試逾時,裡層也不會等自己。

用法有兩種:
  測試執行器與主程式  在自己的程序裡叫 queue(...),回來的 Grant 要一直留著,關掉或程序結束名額就還。
  推送掛鉤    背景起 `push_queue.py hold --hook-pid <掛鉤> --status <檔>`:結果寫進狀態檔後一直握著鎖,掛鉤不在了就結束。
              掛鉤是 bash,自己握著鎖的話檔案描述子會被測試起的常駐程序繼承走、放不掉,所以由這支不起子程序的小程序握。
"""
import argparse
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path

HELD_ENV = "LUMOS_PUSH_QUEUE_HELD"    # 內部標記:上層已經排過(不論有沒有拿到),底下的不再排
WAIT_ENV = "LUMOS_PUSH_QUEUE_WAIT"    # 使用者調總等待秒數;0 是試一次、拿不到就不等
CARRY_ENV = "LUMOS_PUSH_QUEUE_CARRY"  # 內部:重新啟動自己時把握著的名額交給新的那個(Grant.restart 寫、carried 讀完就拿掉)
WAIT_DEFAULT = 3000                   # 50 分鐘:加上一次推送最長約 60 分鐘,湊在背景工具 120 分鐘的上限裡
WAIT_MAX = 3600
LOAD_WAIT = 300                       # 拿到鎖之後等負載降下來最多幾秒(握著鎖等,不能長:後面的人都在等)
LOAD_FACTOR = 3                       # 一分鐘負載超過核心數的幾倍算太忙
TICK = 1.0
REPORT_EVERY = 60
HEAVY, LONG, SHORT = "heavy", "long", "short"
SLOT_FILES = {HEAVY: ("push-queue.lock",),   # 檔名不能改:還沒更新的工作區認的是同一把鎖
              LONG: ("test-long-1.lock", "test-long-2.lock", "test-long-3.lock", "test-long-4.lock"),
              SHORT: ("test-short-1.lock", "test-short-2.lock")}
SHORT_SECS = 30
LINE_DIR = "test-queue"               # 排隊票與等待紀錄放這裡(家目錄的 .cache/lumos 底下)
TICKET_KEEP = 600                     # 排到一半被砍的票留幾秒:同一個目錄重敲同一件事會接回原位
TICKET_STUCK = 60                     # 人還在、但這麼多秒沒更新票(被暫停):不等他。票只管先後,跳過他不會多給名額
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


def _open_lock(lumos, name=SLOT_FILES[HEAVY][0]):
    """開鎖檔,回 (檔案描述子, 開不了的原因)。目錄與鎖檔的檢查都用主程式既有那一份(不是自己的、別人可寫、經過符號連結、不是一般檔都不用)。"""
    if not lumos._mkdir_trusted_under_home(".cache", "lumos"):
        return None, "家目錄底下的 .cache/lumos 不能信任或建不出來"
    fd = lumos._regular_own_fd(Path.home() / ".cache" / "lumos" / name, os.O_RDWR | os.O_CREAT, 0o600)
    return (fd, None) if fd is not None else (None, "鎖檔開不了(沒有權限,或那個位置不是自己的一般檔)")


class _Line:
    """一隊的排隊票。★票只決定先後,不決定有沒有名額★:票出任何差錯,頂多先後亂掉,名額不會多給。
    一張票是一個檔,名字是「隊-開始排的時間-哪件事」,排的程序握著它的核心鎖;鎖不在了就是人不在了,不算在前面。"""

    def __init__(self, lumos, lane, what):
        self.dir, self.fd, self.name = Path.home() / ".cache" / "lumos" / LINE_DIR, None, ""
        self._open, key = lumos._regular_own_fd, hashlib.sha256(f"{os.getcwd()}\0{what}".encode("utf-8", "replace")).hexdigest()[:12]
        if not lumos._mkdir_trusted_under_home(".cache", "lumos", LINE_DIR):
            return
        flock = _flock_fn()
        for old in self._names(lane):   # 同一件事先前排到一半被砍:接回那張票
            if old.endswith("-" + key) and self._age(old) <= TICKET_KEEP:
                fd = self._open(self.dir / old, os.O_RDWR)
                if fd is not None and flock(fd):
                    self.fd, self.name = fd, old
                    return
                if fd is not None:
                    os.close(fd)
        # 先上鎖再改成正式的名字:別人看得到這張票的時候,它一定已經是活的
        tmp, name = self.dir / f"new-{os.getpid()}-{time.time_ns()}", f"{lane}-{time.time_ns():020d}-{key}"
        fd = self._open(tmp, os.O_RDWR | os.O_CREAT | os.O_EXCL, 0o600)
        if fd is None:
            return
        try:
            flock(fd)
            os.rename(tmp, self.dir / name)
            self.fd, self.name = fd, name
        except OSError:
            os.close(fd)

    def _names(self, lane):
        try:
            return sorted(n for n in os.listdir(self.dir) if n.startswith(lane + "-"))
        except OSError:
            return []

    def _age(self, name):
        try:
            return time.time() - os.stat(self.dir / name, follow_symlinks=False).st_mtime
        except OSError:
            return TICKET_KEEP + 1

    def _live(self, name):
        import fcntl
        fd = self._open(self.dir / name, os.O_RDONLY)
        if fd is None:
            return False
        try:
            fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)   # 用共用鎖探:好幾個人同時探一張死票,不會互相以為它還活著
        except BlockingIOError:
            return self._age(name) <= TICKET_STUCK
        except OSError:
            return False
        else:
            if self._age(name) > TICKET_KEEP:
                self._drop(name)
            return False
        finally:
            os.close(fd)

    def _drop(self, name):
        try:
            os.unlink(self.dir / name)
        except OSError:
            pass

    def ahead(self):
        """排在我前面、人還在的有幾個;順便把自己的票碰一下(票的時間是「最後還活著的時間」)。"""
        if self.fd is None:
            return 0
        try:
            os.utime(self.fd)
        except OSError:
            pass
        return sum(self._live(n) for n in self._names(self.name.partition("-")[0]) if n < self.name)

    def waiting(self, lane):
        """那一隊除了我以外有沒有人在等。"""
        return any(self._live(n) for n in self._names(lane) if n != self.name)

    def close(self):
        if self.fd is not None:
            self._drop(self.name)
            os.close(self.fd)
            self.fd = None


class Grant:
    """領到的名額。fds 是握著的鎖;missed 不是空的代表沒領到就跑(等到上限、鎖用不了),那句原因要讓結果摘要也看得到。
    waited 是等了幾秒:★等過的話,呼叫端在排隊之前讀進來的東西可能已經被人改了,要重讀★。"""

    def __init__(self, fds, missed="", waited=0.0):
        self.fds, self.missed, self.waited = fds, missed, waited

    def restart(self):
        """握著名額,把整個程序換成重新啟動的自己,排隊前讀進來的檔全部重讀;不會回來,換不成就丟例外(不准沿用舊的往下跑)。
        程序編號不變、鎖跟著檔案描述子過去;新的那個自己叫 carried() 接手,不會再排一次。"""
        os.environ[HELD_ENV] = "1"
        os.environ[CARRY_ENV] = json.dumps({"pid": os.getpid(), "fds": self.fds, "missed": self.missed})
        for fd in self.fds:
            os.set_inheritable(fd, True)
        sys.stdout.flush()
        sys.stderr.flush()
        os.execv(sys.executable, [sys.executable, *sys.orig_argv[1:]])

    def close(self):
        while self.fds:
            os.close(self.fds.pop())


def _wait_lock(fd, limit, flock, start, clock, sleep, alive=lambda: True, who=None):
    """非阻塞地試,每秒一次;拿到回 True,到上限回 False。等的時候馬上印一次、之後每分鐘印一次。
    alive 回假就馬上不排了(替掛鉤排隊的小程序:掛鉤都不在了還排下去,會白佔名額、一直印字)。
    who 講在等誰;不給就讀 fd 那把鎖的持有者。"""
    said, who = None, who or _holder
    while alive():
        if flock(fd):
            return True
        waited = clock() - start
        if waited >= limit:
            _say(f"等到上限({_mins(limit)})還沒輪到,在等 {who(fd)};不等了,{_GO}。")
            return False
        if said is None or waited - said >= REPORT_EVERY:
            _say(f"在等 {who(fd)},已等 {_mins(waited)},最多等 {_mins(limit)}。")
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


def _write_holder(fd, what):
    me = {"pid": os.getpid(), "what": what, "cwd": os.getcwd(), "since": time.strftime("%H:%M:%S")}
    try:
        os.ftruncate(fd, 0)
        os.pwrite(fd, json.dumps(me, ensure_ascii=False).encode("utf-8", "replace"), 0)
    except OSError:
        pass   # 寫不下來只影響別人看不到在等誰,鎖照樣有效


def _log(lumos, lane, what, waited, grant):
    """有等過、或沒領到就跑的,各記一行:事後數得出名額夠不夠、有幾次是沒排到就跑。寫不進去不影響排隊。"""
    if waited < 1 and not grant.missed:
        return
    row = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "lane": lane, "what": what[:200], "waited": round(waited), "slots": len(grant.fds), "missed": grant.missed}
    lumos._home_cache_append_line((".cache", "lumos", LINE_DIR), "events.jsonl", json.dumps(row, ensure_ascii=False) + "\n")


def _take(files, flock, what, want):
    """從 files 裡拿空的名額,最多 want 張,拿不到就算了(絕不等)→ 握著的檔案描述子。"""
    got = []
    for fd in files:
        if len(got) < want and flock(fd):
            _write_holder(fd, what)
            got.append(fd)
    return got


def _wait_slots(lumos, flock, lane, what, want, limit, start, clock, sleep, alive):
    """排進那一隊、等到第一張;想要更多張時,其餘的有空才拿 → Grant。只等一張,所以兩個操作不會各握一半互等。"""
    files = []
    for name in SLOT_FILES[lane] + (SLOT_FILES[LONG] if lane == SHORT else ()):
        fd, why = _open_lock(lumos, name)
        if fd is None:
            Grant(files).close()
            _say(f"{why},這次不排隊;{_GO}。")
            return Grant([], why)
        files.append(fd)
    own, got, line = len(SLOT_FILES[lane]), [], _Line(lumos, lane, what)

    def attempt(_fd):
        if line.ahead():
            return False
        # 短的只在沒有長的在等時借長的名額,不然長的會一直被插隊
        usable = files[:own] if lane == SHORT and line.waiting(LONG) else files
        got.extend(_take(usable, flock, what, want if not line.waiting(lane) else 1))
        return bool(got)

    def who(_fd):
        return "、".join(_holder(fd) for fd in files[:own]) + f"(你排第 {line.ahead() + 1})"
    try:
        if _wait_lock(None, limit, attempt, start, clock, sleep, alive, who):
            return Grant(got)
        return Grant([], f"等到上限({_mins(limit)})還沒輪到" if alive() else "叫它排隊的程序不在了")
    except OSError as e:
        _say(f"鎖用不了({e.strerror}),這次不排隊;{_GO}。")
        return Grant([], f"鎖用不了({e.strerror})")
    finally:
        line.close()
        for fd in files:
            if fd not in got:
                os.close(fd)


def queue(what, lane=HEAVY, want=1, load_lumos=None, load=None, cores=None, clock=time.monotonic, sleep=time.sleep, alive=lambda: True):
    """領名額。不用排(上層領過、雲端)回 None;其他回 Grant,沒領到的原因在 missed。★不管哪一種,呼叫端都照常把測試跑完★。
    load_lumos:呼叫端已經有載入主程式的方法就給(載一次約 0.3 秒,不重載)。"""
    if os.environ.get(HELD_ENV):
        return None
    flock = _flock_fn()
    if flock is None:
        _say(f"這個平台沒有檔案鎖,這次不排隊;{_GO}。")
        return Grant([], "這個平台沒有檔案鎖")
    try:
        lumos = (load_lumos or _load_lumos)()
        in_ci = lumos._in_ci()
    except Exception as e:   # 載入主程式丟什麼都有可能;排隊壞掉不能擋推送,但要講出來
        _say(f"主程式載不進來({type(e).__name__}),這次不排隊;{_GO}。")
        return Grant([], "主程式載不進來")
    if in_ci:
        return None
    limit, start = wait_limit(os.environ), clock()
    grant = _wait_slots(lumos, flock, lane, what, want, limit, start, clock, sleep, alive)
    _log(lumos, lane, what, clock() - start, grant)
    if lane == HEAVY and grant.fds:
        _wait_load(limit, load or (lambda: os.getloadavg()[0]), cores or os.cpu_count() or 1, start, clock, sleep, alive)
    grant.waited = clock() - start
    return grant


def carried():
    """重新啟動之前領到的名額;不是這樣來的回 None。程序編號對不上(被別的程序繼承到)也不認。"""
    raw = os.environ.pop(CARRY_ENV, None)
    if raw is None:
        return None
    try:
        d = json.loads(raw)
        if d["pid"] != os.getpid():
            return None
        for fd in d["fds"]:
            os.set_inheritable(fd, False)   # 關回來:測試開的程序不能把名額帶走
        return Grant(d["fds"], d["missed"])
    except (ValueError, KeyError, TypeError, OSError):
        return None


def acquire(what, **kw):
    """重隊伍,只要那把鎖:拿到回檔案描述子(留著就是握著鎖,別關);不用排、排不到、用不了回 None——三種都照常往下跑。"""
    grant = queue(what, **kw)
    return grant.fds[0] if grant and grant.fds else None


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
