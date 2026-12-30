#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# MIT licensed. Full text: scripts/lumos header, or LICENSE at
# https://github.com/EnzoHsieh-Android/Lumos
"""指令改檔後推筆記(command-notes-hook.py)的找變動那一半:拍快照、比對、記時段、判是誰改的、排待推。家:[[Systems/指令改檔偵測]]。

只回「哪些檔、是誰」,不印東西。只給別支匯入。★一載入就先設好 git 防護★:Python 載入一支檔會先跑完最外層,別人才拿得到裡面的函式,所以不管誰、用什麼寫法載入都已經設好(守衛 t_git_entry_env_other_files_guard)。
★不跑 git status、log、show,也不跑讀工作樹的 diff★:它們會執行被打開的專案自己設定的程式;開 git 只有 _git 一個入口,只准 _GIT_ALLOW 列的子指令與旗標。"""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
import re
import stat
import subprocess
import time
from pathlib import Path

from _hookshared import _cache_dir_under_home, _claim_mark, _harden_git_env, _is_excluded_path, _stop_dir_ok, CODE_EXTS, run_fed

_harden_git_env()      # ★最外層、第一件事★:之後的 git 與叫起來的 lumos(裝著舊版也一樣)都繼承

STATE_VERSION = 1                 # 存檔形狀改了就加一;讀到別的數字一律重拍
BIG_FILE = 20 * 1024 * 1024       # 超過就不讀內容,只列檔名;推筆記時一次讀進來的內容(舊版與現在的)加起來不超過這個的兩倍,剛好放得下最大的一對
PENDING_MAX = 20                  # 一個工作區最多排幾支待推
KEEP_MAX = 200 * 1024 * 1024      # 全部存檔加起來超過就從最舊的刪起;五萬支檔的 repo 一份約 5.6 MB,每個子代理一份
SEEN_KEEP = 10                    # 每支檔記幾個看過的指紋(一次看記原樣與換行統一後兩個,所以是最近 5 次)
CLAIM_SEC = 35.0                  # 認領多久到期:外層 30 秒就會砍掉整支鉤子,多留 5 秒,活著的查詢不會被別人接手
DEFAULT_SEC, DEFAULT_BG_SEC = 600, 1800      # 指令沒宣告上限時,時段算多久(一般、背景)
LOOK_SEC = 1.0                    # 逐支看內容至少給幾秒:前面的步驟用光時限時,一條只看一支會永遠看不完
SLACK_NS = 10_000_000             # 檔案時間比程式的時鐘粗,比開始時間早這麼多以內都算之後


class FindFail(Exception):
    """找變動沒查成(git 失敗、逾時、存檔讀寫不了)。快照不動,下次照舊比。kind:記事件帳用的種類。kept:先前的快照還能比,下一條看得到這次漏掉的。"""
    kind = "error"
    kept = True


class FindTimeout(FindFail):
    """時間到了還沒查成。"""
    kind = "timeout"


class BaseGone(FindFail):
    """快照記的那個提交已經不在這個 repo 裡(改寫歷史後清掉、整個 git 資料夾重建):再比也比不成,要重拍。"""


# ── 開 git 的唯一入口 ─────────────────────────────────────────────
# 旗標也是只准列出來的:cat-file 的 --textconv、--filters 會執行專案指定的程式,diff-tree 的 --output 會寫檔
_GIT_ALLOW = {
    "ls-files": {"-t", "-z", "-o", "-s", "-v", "--debug", "--exclude-standard", "--full-name"},
    "ls-tree": {"-r", "-z", "--full-tree"},
    "cat-file": {"--batch", "--batch-check"},
    "rev-parse": {"-q", "--verify", "--show-toplevel", "--show-prefix", "--git-path", "--show-object-format"},
    "diff-tree": {"-r", "-z", "--root", "--cc", "--raw", "--stdin", "--no-abbrev", "--no-renames", "--no-ext-diff", "--no-textconv"},
    "diff-index": {"-z", "--cached", "--raw", "--no-abbrev", "--no-renames", "--no-ext-diff", "--no-textconv"},
    "hash-object": {"--no-filters", "--stdin-paths"},
}
_GIT_NEED = {"diff-tree": {"--no-ext-diff", "--no-textconv"}, "diff-index": {"--cached", "--no-ext-diff", "--no-textconv"}, "hash-object": {"--no-filters"}}

# 稀疏取出時 git 會逐一確認收起來的檔還在不在;列新檔用不到(收起來的檔在索引裡,本來就不算新檔)。別的指令不要帶:那個確認會認出又被放回來的檔
_NO_SPARSE_CHECK = "sparse.expectFilesOutsideOfPatterns=true"


def _git_refused(args) -> str | None:
    """這組參數不在允許清單 → 為什麼;可以開 → None。子指令前面只准 -C <路徑> 與那一條固定的設定;-- 後面是路徑,不看。"""
    a = list(args)
    while a[:1] == ["-C"] or a[:2] == ["-c", _NO_SPARSE_CHECK]:
        a = a[2:]
    if not a or a[0] not in _GIT_ALLOW:
        return f"子指令 {a[0] if a else '(沒有)'} 不在允許清單"
    rest = a[1:a.index("--")] if "--" in a else a[1:]
    flags = {x for x in rest if x.startswith("-")}
    if flags - _GIT_ALLOW[a[0]]:
        return f"{a[0]} 不准帶 {sorted(flags - _GIT_ALLOW[a[0]])[0]}"
    need = _GIT_NEED.get(a[0], set()) - flags
    return f"{a[0]} 少帶 {sorted(need)[0]}" if need else None


def _git(root, *args, data=None, until=None, wait=True, no_fetch=False):
    """在 root 開一個 git。wait=False 只開不等,回程序(同時跑幾個用);其餘回跑完的結果。清單外的丟例外、不開程序。
    no_fetch:本機沒有的物件逐份回「缺」,不要整批中止(部分複製)。連遠端本來就被鉤子的防護擋住。"""
    why = _git_refused(args)
    if why:
        raise FindFail(f"擋下 git:{why}")
    cmd = ["git", "-C", os.fspath(root), *args]
    env = {**os.environ, "GIT_NO_LAZY_FETCH": "1"} if no_fetch else None
    left = None if until is None else max(0.1, until - time.monotonic())
    try:
        if not wait:
            return subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=env)
        if data is not None:
            return run_fed(cmd, data, timeout=left, env=env)
        return subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, timeout=left, check=False, env=env)
    except (OSError, ValueError, subprocess.TimeoutExpired) as e:
        late = isinstance(e, subprocess.TimeoutExpired)
        raise (FindTimeout if late else FindFail)(f"git {next((x for x in args if x in _GIT_ALLOW), '')} {'逾時' if late else '沒跑成:' + type(e).__name__}") from None


def _git_out(root, *args, **kw) -> bytes:
    r = _git(root, *args, **kw)
    if r.returncode != 0:
        raise FindFail(f"git 離開碼 {r.returncode}")
    return r.stdout


# ── 工作區 ──────────────────────────────────────────────────────
def find_root(path) -> str | None:
    """path 所在的工作區根(往上找 .git),不開 git。"""
    try:
        p = Path(os.path.realpath(path))
    except (OSError, ValueError):
        return None
    return next((str(d) for d in (p, *p.parents) if os.path.lexists(d / ".git")), None)


def git_dir(root) -> Path:
    g = Path(root) / ".git"
    if g.is_dir():
        return g
    try:
        line = g.read_text(encoding="utf-8", errors="surrogateescape").partition("gitdir:")[2].strip("\n").strip()
    except OSError as e:
        raise FindFail(f"讀不到 .git:{type(e).__name__}") from None
    return Path(os.path.normpath(os.path.join(root, line)))


def common_dir(root) -> Path:
    """幾個工作區共用的那個 git 資料夾。"""
    g = git_dir(root)
    try:
        return Path(os.path.realpath(os.path.join(g, (g / "commondir").read_text(encoding="utf-8", errors="surrogateescape").strip("\n"))))
    except OSError:
        return Path(os.path.realpath(g))


def registered(common: Path) -> list:
    """git 資料夾裡登記的工作區根。★只當候選★:登記會過期、路徑可能換成別的專案,用之前要再過 _sibling_worktree_root。"""
    out = [str(common.parent)] if common.name == ".git" else []
    with contextlib.suppress(OSError):
        for d in sorted((common / "worktrees").iterdir()):
            with contextlib.suppress(OSError):
                out.append(os.path.realpath(os.path.dirname((d / "gitdir").read_text(encoding="utf-8", errors="surrogateescape").strip("\n"))))
    return out


_TOKEN = re.compile(r"""[^\s'"`;&|()<>=,:]+""")


def _odd_roots(command: str, cwd: str, roots) -> set:
    """路徑裡有空白、括號、逗號這類字元的工作區:切詞會切碎,反過來拿它的路徑去指令文字裡找(引號與反斜線先去掉)。"""
    text, home, forms = re.sub(r"""["'\\]""", "", command), os.path.expanduser("~"), {}
    for r in roots:
        if not _TOKEN.fullmatch(r):
            tails = [r[len(home):]] if r.startswith(home + os.sep) else []
            near = [os.path.relpath(r, cwd)] if os.path.splitdrive(r)[0] == os.path.splitdrive(cwd)[0] else []
            for f in (r, *near, *(v + t for t in tails for v in ("~", "$HOME", "${HOME}"))):
                forms[re.sub(r"""["'\\]""", "", f)] = r
    if not forms:
        return set()
    pat = r"(?<![\w./~}-])(?:" + "|".join(map(re.escape, sorted(forms, key=len, reverse=True))) + r")(?=$|[\s/;&|()<>,:])"
    return {forms[m] for m in re.findall(pat, text)}


def mentioned(command: str, cwd: str, roots) -> set:
    """指令文字裡出現過路徑的工作區。只看字面(展開 ~ 與 $HOME、相對路徑從 cwd 接);用變數組出來的看不到。"""
    roots, home = set(roots), os.path.expanduser("~")
    got = _odd_roots(command, cwd, roots)
    for tok in set(_TOKEN.findall(command.replace("\\ ", "\0"))):
        tok = tok.replace("\0", " ")
        for v in ("${HOME}", "$HOME", "~"):
            if tok.startswith(v):
                tok = home + tok[len(v):]
                break
        if "/" not in tok and tok != "..":
            continue
        try:
            p = os.path.realpath(os.path.join(cwd, tok))
        except (OSError, ValueError):
            continue
        while p not in roots and p != os.path.dirname(p):      # 最近的那個:工作區可以放在另一個工作區裡面
            p = os.path.dirname(p)
        if p in roots:
            got.add(p)
    return got


# ★下面這支是 impact-hook.py 同名函式的逐字複本★(判是不是同一個 repo 是安全邏輯,照 [[Systems/hook信任邊界]];守衛 t_cmdpush_verbatim_copies)
def _sibling_worktree_root(file_path: str, repo: str) -> str | None:
    """被改的檔若在「同一個 repo 的另一個 worktree」裡,回那個 worktree 的根;其餘一律 None(照舊用 repo)。

    ★為什麼要有這支★(2026-10-02 實測):session 切進 worktree 後,啟動目錄變數與 hook 行程的位置
    都還是主 repo;拿主 repo 去查 worktree 裡的檔,lumos impact 回 0 筆、這支 hook 靜默放行——
    照規矩開 worktree 做事的 session 反而一篇推播都收不到。
    ★為什麼只認同一個 repo★:換成「檔在哪個 repo 就讀哪個 repo 的筆記」的話,改到一個陌生 repo
    (例如剛 clone 的)裡的檔,就會把對方寫的筆記推進對話;原本不會。共用同一份 git 資料
    (git-common-dir 相同)的 worktree 筆記是自己的,沒有這個問題。子模組的 common dir 不同,照舊。
    任何一步失敗(不是絕對路徑、找不到 .git、git 逾時)都回 None——寧可照舊,不可中斷推播。"""
    if not repo:
        return None
    p = Path(file_path)
    if not p.is_absolute():
        return None
    root = next((d for d in p.parents if (d / ".git").exists()), None)
    if root is None:
        return None
    try:
        if root.resolve() == Path(repo).resolve():
            return None

        def _common(d):
            r = subprocess.run(["git", "-C", str(d), "rev-parse", "--path-format=absolute", "--git-common-dir"],
                               capture_output=True, text=True, timeout=3)
            # 同 scripts/lumos 的 _git_line(掛鉤是獨立檔、匯入不到):只去 git 加的那一個換行,目錄名本身可以以換行或空白結尾
            out = r.stdout.removesuffix("\n")
            return Path(out).resolve() if r.returncode == 0 and out else None

        mine, theirs = _common(root), _common(repo)
    except (OSError, subprocess.SubprocessError, ValueError):
        return None
    return str(root) if mine is not None and mine == theirs else None


# ★下面這支是主程式 scripts/lumos 同名函式的逐字複本★(守衛 t_lwt_r3_nofilter_verbatim、t_cmdpush_verbatim_copies)
def _wt_changed_nofilter(repo_root, run, paths=()):
    """工作樹上還沒提交的改動,★不跑 git status、不經任何內容過濾器★ → [(X, Y, 路徑, 舊路徑或 None)] 或 None(任何一個 git 指令失敗)。
    狀態碼同 git status --porcelain=v1:X 是 HEAD 對索引、Y 是索引對工作樹;?? 未追蹤、UU 衝突;HEAD 與索引同一物件、只換了路徑的算 R。
    為什麼:git status 遇到大小不變、內容改過的檔會跑 .gitattributes 指到的 clean/process 過濾器,過濾器的名字與指令由被打開的目錄決定,
    列名字再逐個關掉的做法被打穿三次。這裡只用不執行內容過濾器的指令:ls-tree -r -z(HEAD)、ls-files -s -z(索引的模式與物件編號)、
    ls-files -s --debug -z(索引記下的時間與大小,只拿來省雜湊、格式認不得就全部算)、ls-files -o --exclude-standard -z(未追蹤)、
    hash-object --no-filters --stdin-paths(工作樹內容照原樣算,https://git-scm.com/docs/git-hash-object )。
    只看一般檔(100644、100755),符號連結與子模組(120000、160000)跳過。時間與大小跟索引記的一樣、而且比索引檔早寫的才不算雜湊(同 git 的 racy 判法)。
    用了真過濾器的專案(LFS、autocrlf)會多報幾支(工作樹原樣跟索引裡轉過的不同),方向是多查不漏查。
    ★索引旗標照 git status★(代碼審 r5 正確性席 F1):ls-files -v 標 S(skip-worktree,sparse-checkout 圈外的檔也是這個)或小寫
    (assume-unchanged)的條目不比工作樹(Y 一律空白、不 lstat 不算雜湊),HEAD 對索引照比——git status 對這類檔也只報索引那一欄
    (https://git-scm.com/docs/git-ls-files 的 -t、-v)。
    run(*參數, data=位元組或 None) → 有 returncode 與 stdout(位元組)的結果或 None;-C 與 -c 參數由呼叫端決定。paths 給了就只看這幾支(字面路徑)。
    ★路徑基準一律是 repo 根★(代碼審 r4 正確性席 F1、邊界席 F1、通才席 F1):repo_root 可以是 repo 的子目錄(monorepo);先用
    rev-parse --show-toplevel 取根、之後每個 git 指令都帶 -C <根>(ls-tree --full-tree 從根算、hash-object --stdin-paths 也從根開檔,
    跟 ls-files 不統一時乾淨的樹會被報成一堆刪除與改名、改過的檔整次回 None),ls-files 加 --full-name;lstat 用根接路徑;
    paths 是相對 repo_root 的,前面補 --show-prefix。回傳的路徑從 repo 根算起(同 git status --porcelain)。"""
    import os as _os
    import stat as _st

    def ok(*a, data=None, here=False):    # here=True 在呼叫端給的目錄跑(只有取根那兩次),其餘一律在 repo 根跑
        r = (run if here else in_top)(*a, data=data)
        return r.stdout if r is not None and r.returncode == 0 else None
    t, pfx = ok("rev-parse", "--show-toplevel", here=True), ok("rev-parse", "--show-prefix", here=True)
    if not t or pfx is None:
        return None
    top = _os.fsdecode(t[:-1] if t.endswith(b"\n") else t)
    pfx = _os.fsdecode(pfx[:-1] if pfx.endswith(b"\n") else pfx)
    lit = ("--", *(pfx + p for p in paths)) if paths else ()

    def in_top(*a, data=None):            # 呼叫端給的 run(-C 是 repo_root)前面再補 -C <根>;不重綁 run 這個名字(代碼審 r5 架構對齊席 F2)
        return run("-C", top, *a, data=data)

    def entries(raw, n=3):
        for ent in (raw or b"").split(b"\0"):
            meta, tab, p = ent.partition(b"\t")
            f = meta.split(b" ")
            if tab and len(f) == n:
                yield f, p
    reg = (b"100644", b"100755")
    h = in_top("rev-parse", "--verify", "-q", "HEAD")
    if h is None or h.returncode not in (0, 1):
        return None
    raw = ok("ls-tree", "-r", "-z", "--full-tree", "HEAD", *lit) if h.returncode == 0 else b""
    idx = ok("ls-files", "-s", "-v", "-z", "--full-name", *lit)
    unt = ok("ls-files", "-o", "--exclude-standard", "-z", "--full-name", *lit)
    if raw is None or idx is None or unt is None:
        return None
    head, index, conflict, skip, hold = {}, {}, set(), set(), set()
    for f, p in entries(raw):
        if f[0] in reg:
            head[p] = f[2]
        else:
            skip.add(p)
    for g, p in entries(idx, 4):          # -v 多一欄旗標:S 是 skip-worktree、小寫是 assume-unchanged
        tag, f = g[0], g[1:]
        if f[2] != b"0":
            conflict.add(p)
        elif f[0] in reg:
            index[p] = f[1]
            if tag == b"S" or tag.islower():
                hold.add(p)
        else:
            skip.add(p)
    stamp = {}
    dbg = ok("ls-files", "-s", "--debug", "-z", "--full-name", *lit) or b""
    prev = None
    for chunk in dbg.split(b"\0"):
        lines = chunk.split(b"\n")
        info = {}
        while lines and lines[0].startswith(b"  "):
            for kv in lines.pop(0).strip().split(b"\t"):
                k, _c, v = kv.partition(b": ")
                info[k.strip()] = v.strip()
        try:
            if prev is not None and info:
                sec, _c, ns = info[b"mtime"].partition(b":")
                stamp[prev] = (int(sec) * 1000000000 + int(ns), int(info[b"size"]))
        except (KeyError, ValueError):
            pass
        rest = b"\n".join(lines)
        prev = rest.partition(b"\t")[2] if b"\t" in rest else None
    gp = ok("rev-parse", "--git-path", "index")
    try:
        idx_ns = _os.stat(_os.path.join(top, _os.fsdecode(gp.removesuffix(b"\n")))).st_mtime_ns if gp else None
    except OSError:
        idx_ns = None
    wt, ask = {}, []
    for p, oid in index.items():
        if p in hold:
            continue                      # git status 不比這類檔的工作樹,Y 留空白
        try:
            s = _os.lstat(_os.path.join(top, _os.fsdecode(p)))
        except (FileNotFoundError, NotADirectoryError):
            wt[p] = "D"
            continue
        except OSError:
            wt[p] = "M"
            continue
        if not _st.S_ISREG(s.st_mode):
            wt[p] = "T"
        elif idx_ns is not None and s.st_mtime_ns < idx_ns and stamp.get(p) == (s.st_mtime_ns, s.st_size & 0xFFFFFFFF):
            wt[p] = " "
        elif b"\n" in p or p[:1] == b'"' or p.endswith(b"\r"):
            wt[p] = "M"                   # 一行一個路徑的輸入表達不了(結尾的 CR 會被當行尾吃掉,代碼審 r4 正確性席 F2),當改過(多查)
        else:
            ask.append(p)
    if ask:
        got = ok("hash-object", "--no-filters", "--stdin-paths", data=b"\n".join(ask) + b"\n")
        sums = (got or b"").split()
        if got is None or len(sums) != len(ask):
            return None
        for p, sha in zip(ask, sums):
            wt[p] = " " if sha == index[p] else "M"
    res = {}
    for p in set(head) | set(index) | conflict:
        if p in skip:
            continue
        if p in conflict:
            res[p] = ["U", "U", None]
            continue
        x = " " if head.get(p) == index.get(p) else ("A" if p not in head else ("D" if p not in index else "M"))
        y = wt.get(p, " ") if p in index else " "
        if x + y != "  ":
            res[p] = [x, y, None]
    gone = {}
    for p, v in res.items():
        if v[0] == "D":
            gone.setdefault(head[p], []).append(p)
    for p, v in res.items():
        old = gone.get(index.get(p)) if v and v[0] == "A" else None
        if old and len(old) == 1 and (res.get(old[0]) or [None])[0] == "D":
            v[0], v[2] = "R", old[0]
            res[old[0]] = None
    out = [(v[0], v[1], _os.fsdecode(p), _os.fsdecode(v[2]) if v[2] is not None else None) for p, v in res.items() if v]
    out += [("?", "?", _os.fsdecode(p), None) for p in (unt or b"").split(b"\0") if p]
    return sorted(out, key=lambda e: e[2])


def same_repo(root: str, start: str) -> bool:
    """root 跟會談啟動的工作區 start 是不是同一個 repo 的工作區(自己就是)。"""
    return root == start or _sibling_worktree_root(os.path.join(root, "x"), start) is not None


# ── 找變動 ──────────────────────────────────────────────────────
def wanted(p: str) -> bool:
    """要不要盯這個路徑:程式檔副檔名,或沒有副檔名(內容真的變了才讀開頭判是不是腳本)。"""
    suffix = os.path.splitext(p)[1].lower()      # 每條指令要看幾萬個路徑,不為每個開一個 Path
    return (suffix in CODE_EXTS or not suffix) and not _is_excluded_path(p)


def is_test(p: str) -> bool:
    """看起來是測試檔:排在後面查。只影響先後,認錯不會漏推。"""
    low = p.lower()
    name = low.rsplit("/", 1)[-1]
    return bool({"test", "tests", "__tests__", "spec", "specs"} & set(low.split("/")[:-1])) or name.startswith("test_") or bool(re.search(r"[._-](test|tests|spec)\.", name)) or bool(re.search(r"Tests?\.\w+$", p))


def _oid(data: bytes, width: int) -> str:
    """跟 git 的物件編號同一個算法。"""
    return hashlib.new("sha256" if width == 64 else "sha1", b"blob %d\0" % len(data) + data).hexdigest()


def _prints(data: bytes, width: int) -> list:
    """內容的指紋:[換行統一成 LF 的, 原樣的](相同就一個)。換行自動轉換的專案,工作目錄是 CRLF、提交裡是 LF。"""
    raw = _oid(data, width)
    return [raw] if b"\r\n" not in data else [_oid(data.replace(b"\r\n", b"\n"), width), raw]


def _read(root: str, p: str) -> bytes | None:
    """讀不到、或超過 BIG_FILE → None(大小讀的當下再看一次:列檔之後它可能長大)。"""
    try:
        with open(os.path.join(root, p), "rb") as f:
            data = f.read(BIG_FILE + 1)
    except OSError:
        return None
    return data if len(data) <= BIG_FILE else None


def _is_code(p: str, head: bytes) -> bool:
    """沒有副檔名的檔要開頭是 #! 才算程式檔。"""
    return bool(os.path.splitext(p)[1]) or head.startswith(b"#!")


def _head(root: str, p: str) -> bytes:
    try:
        with open(os.path.join(root, p), "rb") as f:
            return f.read(2)
    except OSError:
        return b""


def _width(root: str, head: str, until: float) -> int:
    """這個 repo 的物件編號幾個字。還沒有提交時問 git;舊版 git 不認得那個旗標會照印回來,那種 repo 只有一種格式。"""
    return len(head) or (64 if _git_out(root, "rev-parse", "--show-object-format", until=until).strip() == b"sha256" else 40)


def _here(root: str, p: str) -> bool:
    return os.path.lexists(os.path.join(root, p))


def _ctime(path) -> int | None:
    try:
        return os.lstat(path).st_ctime_ns
    except OSError:
        return None


def _stats(root: str, paths) -> dict:
    """{路徑: [狀態變動時間, 大小, 檔案編號]};不在、讀不到、不是一般檔的不列。"""
    snap = {}
    for p in paths:
        try:
            s = os.lstat(os.path.join(root, p))
        except (OSError, ValueError):
            continue
        if stat.S_ISREG(s.st_mode):
            snap[p] = [s.st_ctime_ns, s.st_size, s.st_ino]
    return snap


def _list(root: str, sub: str, until: float) -> dict:
    """現在有哪些程式檔:snap={路徑: [狀態變動時間, 大小, 檔案編號]}(只有一般檔)、unmerged、skip(git 標記刻意不取出的;這兩個也只列要盯的)、listed(在索引裡的)、head。
    三個 git 同時跑;逾時就全部砍掉、都等它結束。sub:圖譜在 repo 的子目錄時只看那底下。"""
    at = os.path.join(root, sub) if sub else root
    procs, outs, tracked = [], [], []
    try:
        procs.append(_git(at, "-c", _NO_SPARSE_CHECK, "ls-files", "-o", "--exclude-standard", "-z", "--full-name", wait=False))
        procs.insert(0, _git(at, "ls-files", "-t", "-z", "--full-name", wait=False))
        procs.append(_git(at, "rev-parse", "-q", "--verify", "HEAD", wait=False))
        for p in procs:
            outs.append(p.communicate(timeout=max(0.1, until - time.monotonic()))[0])
            if not tracked:      # 列新檔那個要走過所有資料夾、最慢:趁它在跑先整理這幾萬筆
                tracked = [(e[:1], f) for e in outs[0].split(b"\0") if e for f in [os.fsdecode(e[2:])] if wanted(f)]
    except subprocess.TimeoutExpired:
        raise FindTimeout("列檔逾時") from None
    finally:
        for p in procs:
            if p.poll() is None:
                p.kill()
        for p in procs:
            p.wait()
            p.stdout.close()
    if procs[0].returncode or procs[1].returncode or procs[2].returncode not in (0, 1):
        raise FindFail("列檔的 git 失敗")
    skip = {p for t, p in tracked if t == b"S"}
    paths = {p for t, p in tracked if t != b"S"}
    listed = set(paths)
    paths |= {p for e in outs[1].split(b"\0") if e for p in [os.fsdecode(e)] if wanted(p)}
    return {"snap": _stats(root, paths), "unmerged": {p for t, p in tracked if t == b"M"}, "skip": skip, "listed": listed, "head": outs[2].decode("ascii", "replace").strip()}


def _tree(root: str, rev: str, paths, until: float) -> dict:
    """那個提交裡這些路徑的 {路徑: 物件編號}(只有一般檔)。一次列完,次數不隨檔數變。"""
    if not rev or not paths:
        return {}
    lit = ["--", *sorted(paths)] if len(paths) <= 200 else []
    out = {}
    for e in _git_out(root, "ls-tree", "-r", "-z", "--full-tree", rev, *lit, until=until).split(b"\0"):
        meta, tab, p = e.partition(b"\t")
        if tab and meta[:3] == b"100":
            out[os.fsdecode(p)] = meta.split()[2].decode()
    return out


def _raw_pairs(raw: bytes):
    """diff-tree --raw -z 的輸出 → 逐個 (路徑, 舊編號, 新編號);那一邊沒有這個檔、或不是一般檔就是 None。合併提交只取第一個上一版當舊的。"""
    meta = None
    for tok in raw.split(b"\0"):
        if tok.startswith(b":"):
            meta = tok
        elif meta is not None:
            n = len(meta) - len(meta.lstrip(b":"))
            f = meta.lstrip(b":").split()
            yield os.fsdecode(tok), *(f[n + 1 + i].decode() if f[i][:3] == b"100" else None for i in (0, n))
            meta = None


def _line_id(line: bytes) -> str:
    """動作紀錄的一行 → 指紋。原文有提交訊息與作者,不存。"""
    return hashlib.sha256(line).hexdigest()


def _log_mark(root: str) -> list:
    """動作紀錄(HEAD 的 reflog)讀到哪:[檔案大小, 最後一行的指紋]。沒有那個檔 → [-1, ""]。"""
    try:
        with open(git_dir(root) / "logs" / "HEAD", "rb") as f:
            f.seek(0, 2)
            size = f.tell()
            f.seek(max(0, size - 65536))
            return [size, _line_id(f.read().rstrip(b"\n").rsplit(b"\n", 1)[-1]) if size else ""]
    except OSError:
        return [-1, ""]


_OWN = ("commit:", "commit (", "cherry-pick:", "revert:", "am:", "rebase (continue)", "rebase -i (continue)")


def _own_commits(root: str, mark: list, since: int = 0) -> list | None:
    """動作紀錄從 mark 之後,自己做的提交(提交、挑選、撤銷、套補丁、變基途中手動續行)的編號;合併、變基、切換、拉取帶進來的不算。
    讀不到、或找不到上次那一行 → None(當判不出)。git 會自己清掉舊紀錄,位置對不上時改找那一行。since:只要這個時間(奈秒)之後的。"""
    try:
        data = (git_dir(root) / "logs" / "HEAD").read_bytes()
    except OSError:
        return None
    size, last = mark
    if size > 0:
        if len(data) < size or _line_id(data[:size].rstrip(b"\n").rsplit(b"\n", 1)[-1]) != last:
            rows = data.splitlines(keepends=True)
            at = next((i for i in range(len(rows) - 1, -1, -1) if _line_id(rows[i].rstrip(b"\n")) == last), None)
            if at is None:
                return None
            size = sum(map(len, rows[:at + 1]))
        data = data[size:]
    out = []
    for ln in data.decode("utf-8", "replace").splitlines():
        left, _tab, msg = ln.partition("\t")
        f = left.split(" ")
        if len(f) > 3 and re.fullmatch(r"[0-9a-f]{40,64}", f[1]) and msg.startswith(_OWN) and (not since or (f[-2].isdigit() and int(f[-2]) >= since // 10**9 - 1)):
            out.append(f[1])
    return out


def _ops(root: str) -> list:
    """合併、變基、挑選、撤銷做到一半的記號。變基解過衝突、做完之後 REBASE_HEAD 會留著,所以要變基的資料夾還在才算。"""
    g = git_dir(root)
    got = [n for n in ("MERGE_HEAD", "REBASE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge", "rebase-apply") if (g / n).exists()]
    return got if "rebase-merge" in got or "rebase-apply" in got else [n for n in got if n != "REBASE_HEAD"]


def _racy(snap: dict, t0: int) -> None:
    """看的當下(前後 1 秒)才寫的檔,同一瞬間再寫一次時間可能不變:把時間清掉,下次強制再讀一次內容。
    太大的檔本來就不讀內容、再看一次也比不出來,不清:清了下一條沒改檔的指令會把它再講一次。"""
    for v in snap.values():
        if v[0] >= t0 - 1_000_000_000 and v[1] <= BIG_FILE:
            v[0] = 0


def _add_seen(state: dict, p: str, prints) -> None:
    kept = state["seen"].setdefault(p, [])
    for x in prints:
        if x in kept:
            kept.remove(x)
        kept.append(x)
    del kept[:-SEEN_KEEP]


def new_state(root: str) -> dict:
    return {"v": STATE_VERSION, "root": root, "files": {}, "sig": {}, "seen": {}, "gone": [], "head": "", "log": [-1, ""], "ops": [], "shot": False,
            "pending": [], "seq": 0, "told": {}, "find_fail": 0, "find_until": 0, "ask_fail": 0, "ask_until": 0, "lost": [], "reshot": None, "width": 40, "owed": []}


def shoot(state: dict, root: str, sub: str, until: float) -> list:
    """拍第一份快照(待推與計數不動)→ 目前還沒提交的程式檔。"""
    t0 = time.time_ns()
    now = _list(root, sub, until)
    ents = _wt_changed_nofilter(os.path.join(root, sub) if sub else root, lambda *a, data=None: _git(root, *a, data=data, until=until))
    if ents is None:
        raise FindFail("看目前的改動沒看成")
    snap, width = now["snap"], _width(root, now["head"], until)
    log = _log_mark(root)
    dirty = [p for _x, _y, p, _old in ents if p.startswith(sub + "/" if sub else "") and wanted(p) and p not in now["skip"]]
    sig, seen = {}, {}
    for p in dirty:
        data = _read(root, p) if p in snap and snap[p][1] <= BIG_FILE else None
        if data is not None:
            got = _prints(data, width)
            sig[p], seen[p] = got[0], got
    _racy(snap, t0)
    state.update(files=snap, sig=sig, seen=seen, gone=sorted(p for p in {*dirty, *now["listed"]} if p not in snap), head=now["head"], log=log, ops=_ops(root), shot=True, width=width)
    return sorted(dirty)


class _Scan:
    """scan 的一輪:各步共用的東西。順序:兩邊的提交差在哪 → 逐支看內容 → 刪掉的 → 只在提交裡看得到的 → 往前記。"""

    def __init__(self, state: dict, root: str, sub: str, until: float, now: dict, log: list):
        self.state, self.root, self.sub, self.until, self.now, self.log = state, root, sub, until, now, log
        self.snap, self.old, self.head, self.was_head = now["snap"], state["files"], now["head"], state["head"]
        self.cand = sorted((p for p, v in self.snap.items() if self.old.get(p) != v), key=lambda p: (is_test(p), p))
        self.gone = [p for p in self.old if p not in self.snap and p not in now["skip"] and not _here(root, p)]
        self.cands, self.gones = set(self.cand), set(self.gone)      # 一次提交幾萬支時要逐支問在不在裡面
        self.sig, self.lost, self.files, self.done = state["sig"], set(state["gone"]), dict(self.old), {}
        self.out, self.unread, self.left = [], [], 0

    def idle(self) -> bool:
        """跟上次一模一樣,不用往下看。"""
        if self.cand or self.gone or self.head != self.was_head or self.log != self.state["log"]:
            return False
        return self.snap.keys() == self.old.keys()

    def commits(self) -> None:
        """這段期間提交有沒有動、哪些是自己提交的、各檔在兩邊提交裡是哪一版。"""
        if self.was_head and self.was_head != self.head:
            r = _git(self.root, "rev-parse", "-q", "--verify", self.was_head + "^{commit}", until=self.until, no_fetch=True)
            if r.returncode == 1:
                raise BaseGone("上次看到的那個提交已經不在了")
        self.own, self.mine = self._own_versions()
        look = self.look = {*self.cand, *self.gone, *self.mine}
        self.tip = _tree(self.root, self.head, look, self.until)
        self.before = self.tip if self.head == self.was_head else _tree(self.root, self.was_head, look, self.until)
        self.ops = _ops(self.root)
        self.prior = prior = {p: None if p in self.lost else self.sig.get(p, self.before.get(p)) for p in look}
        seen0 = {p: {*self.state["seen"].get(p, ()), prior[p], self.before.get(p)} for p in self.mine}
        self.fresh = {p: next((b for b in reversed(bs) if (b if b else "-") not in seen0[p] and not (b is None and prior[p] is None)), "") for p, bs in self.mine.items()}      # 自己提交過、從沒看過的那一版("" = 都看過)
        self.shift = [(p, a) for p, a in self._moved_base() if (p in self.snap and p not in look) or (p in self.mine and p not in self.cands)]
        self.others = self._other_sides()
        self.dirs = {d for p in self.old for d in _parents(p)}

    def _own_versions(self) -> tuple:
        """→ (自己的提交;判不出是 None, {路徑: 那些提交裡的物件編號(舊到新),刪掉是 None})"""
        moved, logged = self.head != self.was_head, self.log != self.state["log"]
        own = _own_commits(self.root, self.state["log"]) if logged or moved else []
        if moved and not logged:      # 提交動了、紀錄卻沒多:專案關掉了紀錄,或用沒有文字檔的新格式
            own = None
        mine: dict = {}
        if own:
            raw = _git_out(self.root, "diff-tree", "--stdin", "-r", "-z", "--root", "--cc", "--raw", "--no-abbrev", "--no-renames", "--no-ext-diff", "--no-textconv", data="".join(c + "\n" for c in own).encode(), until=self.until)
            for p, _a, b in _raw_pairs(raw):
                if wanted(p) and p.startswith(self.sub + "/" if self.sub else ""):
                    mine.setdefault(p, []).append(b)
        return own, mine

    def _moved_base(self) -> list:
        """基準往前:時間沒變、所以沒重看的檔,兩個提交裡不同的先記下它現在的內容,之後才不會拿錯的基準比。"""
        if self.head == self.was_head or not self.was_head:
            return []
        if not self.head:
            return list(_tree(self.root, self.was_head, set(self.snap), self.until).items())
        raw = _git_out(self.root, "diff-tree", "-r", "-z", "--raw", "--no-abbrev", "--no-renames", "--no-ext-diff", "--no-textconv", self.was_head, self.head, until=self.until)
        return [(p, a) for p, a, _b in _raw_pairs(raw) if a]

    def _other_sides(self) -> dict:
        """合併、變基、挑選、撤銷做到一半時,另一邊那個提交裡各檔的物件編號。"""
        others: dict = {}
        for name in self.ops:
            if not name.endswith("HEAD"):
                continue
            with contextlib.suppress(OSError, UnicodeError):
                for rev in (git_dir(self.root) / name).read_text(encoding="ascii").split():
                    if re.fullmatch(r"[0-9a-f]{40,64}", rev):
                        for p, b in _tree(self.root, rev, self.look, self.until).items():
                            others.setdefault(p, set()).add(b)
        return others

    def add(self, p, kind, new, unsure=False) -> None:
        self.out.append({"p": p, "kind": kind, "new": new, "base": self.before.get(p), "times": _times(self.root, p, self.snap.get(p), self.dirs, p in self.old), "unsure": unsure})

    def contents(self) -> None:
        """時間變了的檔一支一支讀內容;超過時限就停,剩幾支記在 left。"""
        width = self.state["width"] = _width(self.root, self.head, self.until) if self.cand else self.state["width"]
        end = max(self.until, time.monotonic() + LOOK_SEC)
        for k, p in enumerate(self.cand):
            if k and time.monotonic() > end:
                self.left = len(self.cand) - k
                break
            if self.snap[p][1] > BIG_FILE:
                self.files[p] = self.done[p] = self.snap[p]
                if _is_code(p, _head(self.root, p)):
                    self.add(p, "big", None)
                continue
            data = _read(self.root, p)
            if data is None:
                self.unread.append(p)
                continue
            got = _prints(data, width)
            self.files[p] = self.done[p] = self.snap[p]
            kind, unsure = self._judge(p, got)
            self.sig[p] = got[0]
            _add_seen(self.state, p, got)
            self.lost.discard(p)
            if kind == "own":
                self.add(p, "changed" if self.fresh[p] else "deleted", self.fresh[p] or "")
            elif kind and _is_code(p, data[:2]):
                self.add(p, kind, None, unsure)

    def _judge(self, p: str, got: list) -> tuple:
        """這支檔現在的內容算哪一種 → (kind;None=不推, 判不出是不是自己改的)。"""
        mine = self.fresh.get(p, "") != ""
        if self.prior[p] in got:
            return "own" if mine else None, False
        if self.tip.get(p) in got:      # 內容就是現在這個提交的:自己提交的才算,合併、切換帶進來的不算;沒動過提交就是還原
            if self.head == self.was_head:
                return None, False
            return ("changed", False) if mine else ("changed", True) if self.own is None else (None, False)
        if self.others.get(p, set()) & set(got):
            return None, False
        return "merged" if self.ops and not self.state["ops"] and p not in self.now["unmerged"] and p in self.tip else "changed", False

    def removed(self) -> None:
        for p in self.gone:
            self.files.pop(p, None)
            self.sig.pop(p, None)
            self.lost.add(p)
            if p in self.tip or None in self.mine.get(p, ()):
                self.add(p, "deleted", "")

    def only_in_commits(self) -> None:
        """自己提交過又切走:現在的檔看不出來,只有提交裡有。"""
        for p, b in self.fresh.items():
            if p in self.cands and p not in self.done:      # 還沒看到的(超時、讀不到)不算看過,下一條接著看時才認得出來
                continue
            if b != "" and p not in self.cands and p not in self.gones:
                self.add(p, "deleted" if b is None else "changed", b or "")
            for x in self.mine[p]:
                _add_seen(self.state, p, [x or "-"])

    def advance(self) -> None:
        """全部看完才把提交、紀錄與基準往前記。"""
        for p, a in self.shift:
            self.sig.setdefault(p, a)
            _add_seen(self.state, p, [a])
        for p in self.look:
            if p in self.sig and self.sig[p] == self.tip.get(p):
                del self.sig[p]
        for p in [p for p in self.files if p not in self.snap]:      # 改成被忽略、換成連結、或收窄取出範圍的:不再盯
            del self.files[p]
        self.state.update(head=self.head, log=self.log, ops=self.ops)
        self.lost |= {p for p in self.now["listed"] if p not in self.snap}


def scan(state: dict, root: str, sub: str, until: float) -> dict:
    """跟快照比,找出內容真的變了的程式檔,並把快照往前。
    → {out: [{p, kind, new, base, times, unsure}], left: 還幾支沒看完, unread: 讀不到的, moved: 快照有沒有動過}
    kind:changed、deleted、merged(合併帶進來或手改的分不出)、big(太大沒比對);new:None=用現在的檔、""=刪掉了、物件編號=取自那個提交;
    base:基準(上次看到的那個提交)裡的物件編號;times:拿來對時段的時間。"""
    t0 = time.time_ns()
    now = _list(root, sub, until)
    s = _Scan(state, root, sub, until, now, _log_mark(root))
    if s.idle():
        return {"out": [], "left": 0, "unread": [], "moved": False}
    s.commits()
    s.contents()
    s.removed()
    s.only_in_commits()
    if not s.left:
        s.advance()
    _racy(s.done, t0)
    state.update(files=s.files, gone=sorted(s.lost - s.files.keys()))
    return {"out": s.out, "left": s.left, "unread": s.unread, "moved": True}


def _parents(p: str):
    d = os.path.dirname(p)
    while d:
        yield d
        d = os.path.dirname(d)


def _times(root: str, p: str, st, dirs: set, known: bool) -> dict:
    """拿來對時段的時間:file=檔案自己的;dir=整個資料夾是新出現的時候,最上面那層新資料夾的(搬資料夾時裡面的檔時間不動);
    near=檔案不在了,最近一層還在的資料夾的。"""
    if st is None:
        near = next((t for d in (*_parents(p), "") for t in [_ctime(os.path.join(root, d))] if t is not None), None)
        return {"near": near}
    top = None if known else next((d for d in reversed(list(_parents(p))) if d not in dirs), None)
    return {"file": st[0], "dir": _ctime(os.path.join(root, top)) if top else None}


def fresh_tree(state: dict, root: str, sub: str, dirty: list, since: int, until: float) -> list:
    """剛拍過快照、指令前還不存在的工作區:這條指令自己提交的檔,加上這段期間寫、還沒提交的檔 → 跟 scan 的 out 同樣形狀。
    搬過來的舊工作區也長這樣,所以兩種都要看時間。"""
    out, had = [], set()
    dirs: set = set()
    for p in dirty:
        times = _times(root, p, state["files"].get(p) and [_ctime(os.path.join(root, p)) or 0], dirs, True)
        if max((t for t in times.values() if t), default=0) >= since - SLACK_NS:
            had.add(p)
            out.append({"p": p, "kind": "changed" if p in state["files"] else "deleted", "new": None if p in state["files"] else "", "base": None, "times": times, "unsure": False})
    own = _own_commits(root, [0, ""], since)
    if own:
        raw = _git_out(root, "diff-tree", "--stdin", "-r", "-z", "--root", "--cc", "--raw", "--no-abbrev", "--no-renames", "--no-ext-diff", "--no-textconv", data="".join(c + "\n" for c in own).encode(), until=until)
        last = {}
        for p, a, b in _raw_pairs(raw):
            if wanted(p) and p.startswith(sub + "/" if sub else ""):
                last[p] = (last[p][0] if p in last else a, b)
        for p, (a, b) in last.items():
            if p not in had:
                st = state["files"].get(p) and [_ctime(os.path.join(root, p)) or 0]
                out.append({"p": p, "kind": "changed" if b else "deleted", "new": b or "", "base": a, "times": _times(root, p, st, dirs, True), "unsure": False})
    return out


def after_edit(state: dict, root: str, paths) -> None:
    """編輯工具改完的那幾支:只把它們的快照更新成現在的樣子,下一條指令才不會重推。"""
    width, t0 = state["width"], time.time_ns()
    for p in paths:
        try:
            s = os.lstat(os.path.join(root, p))
        except OSError:
            state["files"].pop(p, None)
            state["sig"].pop(p, None)
            state["gone"] = sorted({*state["gone"], p})
            continue
        if stat.S_ISREG(s.st_mode) and s.st_size > BIG_FILE:
            state["files"][p] = [s.st_ctime_ns, s.st_size, s.st_ino]
            continue
        data = _read(root, p) if stat.S_ISREG(s.st_mode) else None
        if data is None:
            continue
        got = _prints(data, width)
        one = {p: [s.st_ctime_ns, s.st_size, s.st_ino]}
        _racy(one, t0)
        state["files"].update(one)
        state["sig"][p] = got[0]
        _add_seen(state, p, got)
        state["gone"] = [x for x in state["gone"] if x != p]


def _sizes(root: str, want: list, until: float) -> dict:
    """{物件編號: 大小};本機沒有的、git 沒跑成的不列。"""
    try:
        r = _git(root, "cat-file", "--batch-check", data="".join(o + "\n" for o in want).encode(), until=until, no_fetch=True) if want else None
    except FindFail:
        r = None
    rows = [ln.split() for ln in r.stdout.splitlines()] if r and r.returncode == 0 else []
    return {f[0].decode(): int(f[2]) for f in rows if len(f) == 3}


def _too_big(root: str, left: list, size: dict) -> set:
    """哪幾支的哪一邊不讀:{(路徑, "new" 或 "base")}。切行之後要用好幾倍的記憶體,所以全部加起來有上限,照順序放;工作目錄現在的內容也算。"""
    out, room = set(), 2 * BIG_FILE
    for it in left:
        now = 0 if it["new"] else next((v[1] for v in _stats(root, [it["p"]]).values()), 0)
        for side, n in (("new", size.get(it["new"], now)), ("base", size.get(it["base"], 0))):
            if n > min(room, BIG_FILE):
                out.add((it["p"], side))
            else:
                room -= n
    return out


def _contents(root: str, want: list, until: float) -> dict:
    """{物件編號: 內容};一次 git 取完,取不到的不列。"""
    if not want:
        return {}
    try:
        r = _git(root, "cat-file", "--batch", data="".join(o + "\n" for o in want).encode(), until=until, no_fetch=True)
    except FindFail:
        return {}
    raw, got = io.BytesIO(r.stdout if r.returncode == 0 else b""), {}
    for head in iter(raw.readline, b""):
        f = head.split()
        if len(f) == 3:      # 沒有的物件只有兩欄
            got[f[0].decode()] = raw.read(int(f[2]))
            raw.readline()      # 內容後面 git 自己補的那個換行
    return got


def _now_text(root: str, p: str) -> bytes | None:
    """工作目錄現在的內容;量完大小之後又變太大 → None;不在了或讀不到 → 空的(當成沒有新增的行)。"""
    data = _read(root, p)
    return None if data is None and any(v[1] > BIG_FILE for v in _stats(root, [p]).values()) else data or b""


def _added(old: bytes | None, new: bytes | None) -> str:
    """new 比 old 多了哪些行;換行寫法不算差別。"""
    was, now = ((x or b"").replace(b"\r\n", b"\n").split(b"\n") for x in (old, new))
    had = set(was)
    return b"\n".join(ln for ln in now if ln not in had).decode("utf-8", "replace")


def added_text(root: str, items: list, until: float) -> dict:
    """這幾筆待推各自新增了哪些行:{路徑: (文字, 比不成的原因:"" 沒事、"缺" 本機沒有那份內容、"大" 太大沒讀)}。"""
    left = [it for it in items if it["new"] != ""]
    size = _sizes(root, list(dict.fromkeys(o for it in left for o in (it["base"], it["new"]) if o)), until)
    big = _too_big(root, left, size)
    got = _contents(root, list(dict.fromkeys(it[k] for it in left for k in ("base", "new") if it[k] in size and (it["p"], k) not in big)), until)
    out = {it["p"]: ("", "") for it in items}
    for it in left:
        skip = {k for k in ("base", "new") if (it["p"], k) in big}
        new = None if "new" in skip else got.get(it["new"]) if it["new"] else _now_text(root, it["p"])
        old = None if "base" in skip else got.get(it["base"]) if it["base"] else b""
        out[it["p"]] = (_added(old, new), "大" if skip or (new is None and not it["new"]) else "缺" if new is None or old is None else "")
    return out


# ── 待推清單(純邏輯,時鐘與「那個程序還在不在」由呼叫的一方給;規則見 [[Projects/指令改檔後推筆記_計劃]]〈推〉) ──
def pend_add(state: dict, items: list) -> list:
    """放進待推 → 放不下的檔名。items:[{p, base, new, who}]。同一支又變了:換新序號、次數歸零,認領留著;基準留最早那個,還沒送出的內容才不會少。"""
    now = {x["p"]: x for x in state["pending"]}
    dropped = []
    for it in items:
        old = now.get(it["p"])
        if old is None and len(state["pending"]) >= PENDING_MAX:
            dropped.append(it["p"])
            continue
        state["seq"] += 1
        row = {**it, "seq": state["seq"], "tries": 0, "rank": 1, "claim": old["claim"] if old else None}
        if old:
            row["base"] = old["base"]
            state["pending"][state["pending"].index(old)] = row
        else:
            state["pending"].append(row)
        now[it["p"]] = row
    return dropped


def _strike(state: dict, row: dict) -> list:
    """這一筆又沒成:加一次、排到最後;滿兩次就劃掉並回檔名,由呼叫的一方講明。"""
    row["tries"] += 1
    row["rank"] = 2
    if row["tries"] < 2:
        return []
    state["pending"].remove(row)
    return [row["p"]]


def pend_take(state: dict, me: int, now: float, alive, limit: int) -> tuple[list, list]:
    """收掉過期的認領,再認領最多 limit 支 → (要查的, 試了兩次都沒確認送到的檔名)。
    有後者時這次不認領:它們這時已經劃掉,要馬上講;先去查別支的話,查到一半被砍就永遠沒講。"""
    told = []
    for row in list(state["pending"]):
        c = row["claim"]
        if c and (now > c[1] or not alive(c[0])):
            row["claim"] = None
            if c[2] == row["seq"]:      # 檔後來又變過的,那次失敗不算在新的這筆頭上
                told += _strike(state, row)
    if told:
        return [], told
    free = sorted((r for r in state["pending"] if not r["claim"]), key=lambda r: (r["rank"], is_test(r["p"]), r["seq"]))[:limit]
    for row in free:
        row["claim"] = [me, now + CLAIM_SEC, row["seq"]]
    return [dict(r) for r in free], told


def pend_done(state: dict, me: int, results: list) -> list:
    """查完回報:results=[(路徑, 認領時的序號, "sent"、"later" 或 "failed")] → 試了兩次都沒確認送到的檔名。"""
    told = []
    for p, seq, how in results:
        row = next((r for r in state["pending"] if r["p"] == p), None)
        if row is None:
            continue
        same = row["seq"] == seq
        if row["claim"] and row["claim"][0] == me:
            row["claim"] = None
            if how == "later" and not row["tries"]:      # 查成了但放不下、或沒輪到:下一條最先查,不算試過;先前沒查成過的留在最後,不然它一直排第一、一直卡住別支
                row["rank"] = 0
        if how == "sent" and same:
            state["pending"].remove(row)
        elif how == "failed" and same:
            row["claim"] = None
            told += _strike(state, row)
    return told


def alive(pid: int) -> bool:
    """認領的程序還在不在;查不了(Windows)就當還在,等到期。"""
    if os.name == "nt":
        return True
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except OSError:
        return True
    return True


# ── 存檔、鎖、時段 ────────────────────────────────────────────────
def _h(s: str) -> str:
    return hashlib.sha1(os.fsencode(s)).hexdigest()[:16]


class Book:
    """一個會談(子代理各算一個)在一個 repo 的紀錄:每個工作區一份存檔,加一個只加行的時段檔。資料夾不可信就丟 FindFail。"""

    def __init__(self, who: str, common: Path):
        self.dir = _cache_dir_under_home("command-notes", "指令改檔後推筆記")
        if not _stop_dir_ok(self.dir):
            raise FindFail(f"存檔資料夾 {self.dir} 不可信或建不起來")
        self.who, self.repo = _h(who), _h(str(common))
        self.spans_at = self.dir / f"{self.repo}.{self.who}.spans"
        self.reload()

    def reload(self) -> None:
        self.spans, self.seen, self.waiting = _read_spans(self.spans_at)

    def path(self, root: str) -> Path:
        return self.dir / f"{self.who}.{_h(root)}.json"

    @contextlib.contextmanager
    def lock(self, at: Path, wait: float = 3.0):
        """鎖檔最多等 wait 秒,給的是有沒有拿到。沒有檔案鎖的平台就不鎖。順手更新時間,免得還在用的存檔被 7 天清理刪掉。"""
        try:
            import fcntl
        except ImportError:
            fcntl = None
        try:
            fd = os.open(str(at) + ".lock", os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0), 0o600)
        except OSError:
            yield False
            return
        try:
            end, got = time.monotonic() + wait, fcntl is None
            while not got:
                try:
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    got = True
                except OSError:
                    if time.monotonic() > end:
                        break
                    time.sleep(0.02)
            if got:
                for f in (fd, *([at] if at.suffix == ".json" else [])):
                    with contextlib.suppress(OSError):
                        os.utime(f)
            yield got
        finally:
            os.close(fd)

    def load(self, root: str) -> dict | None:
        """讀存檔;不在、壞掉、版本不認得都是 None。"""
        try:
            st = json.loads(self.path(root).read_bytes())
            return st if isinstance(st, dict) and st.get("v") == STATE_VERSION and st.get("root") == root and st.keys() == new_state(root).keys() else None
        except (OSError, ValueError, RecursionError):
            return None

    def save(self, root: str, state: dict) -> None:
        """呼叫的一方要拿著這個工作區的鎖。"""
        _replace(self.path(root), json.dumps(state, separators=(",", ":")).encode())
        on = bool(state["pending"] or state["owed"])
        self.reload()      # 同時跑的另一條可能剛改過;拿載入時的舊值比,會以為不用寫
        if (root in self.waiting) != on:
            self.note({"p": root, "on": on})
        if root not in self.seen:
            self.note({"w": root})

    def trim(self, root: str) -> None:
        """存檔太多就刪最久沒動的。被刪的那個會談下一條會重拍並講明,但排隊中、已經提交的檔它再也列不出來,所以剛存的這份、一天內還有話或待推的都留著。"""
        kept = []
        for f in self.dir.glob("*.json"):
            with contextlib.suppress(OSError):
                s = f.stat()
                kept.append((s.st_mtime_ns, s.st_size, f))
        total = sum(n for _t, n, _f in kept)
        for t, n, f in sorted(kept):
            if total <= KEEP_MAX:
                break
            left = False
            with contextlib.suppress(OSError, ValueError, KeyError, TypeError):      # 讀不懂的那份本來就沒用了
                st = json.loads(f.read_bytes()) if t > time.time_ns() - 86400 * 10**9 else {"pending": [], "owed": []}
                left = bool(st["pending"] or st["owed"])
            if f != self.path(root) and not left:
                with contextlib.suppress(OSError):
                    f.unlink(missing_ok=True)      # 別的會談同時在清、先刪掉了,也算省到了
                    total -= n

    def note(self, *rows) -> None:
        """往時段檔加行,檔案的修改時間設成裡面最晚的到期時間:別人不必打開就知道要不要看。"""
        with self.lock(self.spans_at):
            try:
                fd = os.open(self.spans_at, os.O_CREAT | os.O_WRONLY | os.O_APPEND | getattr(os, "O_NOFOLLOW", 0), 0o600)
                with os.fdopen(fd, "ab") as f:
                    f.write("".join(json.dumps(r, separators=(",", ":")) + "\n" for r in rows).encode())
                    size = f.tell()
            except OSError as e:
                raise FindFail(f"時段檔寫不進去:{type(e).__name__}") from None
            self.reload()
            if size > 1_000_000:      # 很長的會談:一天前就結束的時段不再有人要對
                keep = {k: s for k, s in self.spans.items() if s["t1"] > time.time_ns() - 86400 * 10**9}
                rows2 = [{"b": k, **s} for k, s in keep.items()] + [{"w": w} for w in self.seen] + [{"p": w, "on": True} for w in self.waiting]
                _replace(self.spans_at, "".join(json.dumps(r, separators=(",", ":")) + "\n" for r in rows2).encode())
                self.spans = keep
            last = max((s["t1"] for s in self.spans.values()), default=0)
            with contextlib.suppress(OSError):
                os.utime(self.spans_at, ns=(last, last))

    def once(self, code: str) -> bool:
        """這個會談講過這件事了沒;沒講過就記下並回 True。同時跑的兩條只有一條是 True。"""
        return _claim_mark(self.dir, f"{self.repo}.{self.who}.said-{code}")

    def others(self, root: str, since: int) -> list:
        """別的會談看著同一個工作區、在 since 之後才到期的時段。★要在收齊檔案的變動時間之後才叫★,反過來會漏掉中間才開始的。"""
        out = []
        for f in self.dir.glob(f"{self.repo}.*.spans"):
            with contextlib.suppress(OSError):
                if f != self.spans_at and f.stat().st_mtime_ns >= since:
                    out += [s for s in _read_spans(f)[0].values() if root in s["roots"] and s["t1"] >= since]
        return out


def _replace(at: Path, data: bytes) -> None:
    tmp = at.with_name(f"{at.name}.{os.getpid()}.tmp")
    try:
        with open(os.open(tmp, os.O_CREAT | os.O_WRONLY | os.O_TRUNC | getattr(os, "O_NOFOLLOW", 0), 0o600), "wb") as f:
            f.write(data)
        os.replace(tmp, at)
    except OSError as e:
        with contextlib.suppress(OSError):
            tmp.unlink()
        raise FindFail(f"存檔寫不進去:{type(e).__name__}") from None


def _read_spans(at: Path):
    """→ ({編號: {t0, t1, bg, roots, files}}, 看過的工作區, 有待推或有話還沒講完的工作區)。讀不懂的行跳過。"""
    spans, seen, waiting = {}, set(), set()
    try:
        lines = at.read_bytes().splitlines()
    except OSError:
        return spans, seen, waiting
    for ln in lines:
        try:
            r = json.loads(ln)
            if "b" in r:
                spans[r["b"]] = {k: r[k] for k in ("t0", "t1", "bg", "roots", "files")}
            elif "e" in r and r["e"] in spans:
                spans[r["e"]]["t1"] = r["t"]
            elif "w" in r:
                seen.add(r["w"])
            elif "p" in r:
                (waiting.add if r["on"] else waiting.discard)(r["p"])
        except (ValueError, KeyError, TypeError):
            continue
    return spans, seen, waiting


# ── 是誰改的 ────────────────────────────────────────────────────
def whose(ch: dict, root: str, cur: dict | None, mine: list, others: list) -> str:
    """this=這條指令期間;shared=別的會談也在跑,判不出;theirs=只落在別人的時段;later=都沒有或只在我先前的時段;unsure=判不出。"""
    at = os.path.join(root, ch["p"])

    def inside(t, spans):
        return any(s["t0"] - SLACK_NS <= t <= s["t1"] and root in s["roots"] and (not s["files"] or at in s["files"]) for s in spans)

    def one(t):
        now, before, them = cur is not None and inside(t, [cur]), inside(t, mine), inside(t, others)
        if them:
            return "shared" if now or before else "theirs"
        return "this" if now else "later"
    times = ch["times"]
    if cur is None or ch["unsure"]:
        return "unsure"
    if "near" in times:      # 檔案不在了,只剩資料夾的時間;早於我這條、又只落在別人時段才算別人的
        t = times["near"]
        return "theirs" if t is not None and t < cur["t0"] - SLACK_NS and one(t) == "theirs" else "unsure"
    got = {one(t) for t in times.values() if t is not None}
    return got.pop() if len(got) == 1 else "unsure"
