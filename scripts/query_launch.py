# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# MIT licensed. Full text: scripts/lumos header, or LICENSE at
# https://github.com/EnzoHsieh-Android/Lumos
"""query_launch.py — 只讀不寫的查詢改用編好的主程式,省掉每次約 1 秒的編譯(只用標準函式庫;只給工具鏈本體用)。

`lumos install` 把 ENTRY 填上主程式的位置,寫成 repo 外的入口檔;~/.local/bin/lumos 指到它。入口每次讀這支檔、叫 prepare(主程式):
能用編好的就回一個可以呼叫的東西,不能就回 None 或丟例外,由入口直接跑原檔。掛鉤、提交、推送、線上檢查都直接叫原檔,不經過這裡。

★只認內容★:每次都重讀原檔算指紋,編好的那份對不上、壞了、別人能寫,就當場重編。驗的方法跟測試共用主程式同一套(shared_build.py)。
★LISTED 只收結果不會拿來放行、而且查詢本身不寫檔的★。唯一例外是 context 與 show:只准在用量檔加一行,多寫任何東西都不收
(瘦身工作區上次補取證據做到一半時,主程式一啟動會先補完,跑哪個指令都一樣,不算查詢寫的)。除了 -h 與 --help,沒列到的指令與參數一律跑原檔。
要加先確認沒有掛鉤、線上檢查或別的程式拿它的結果決定放行(測試只掃得到掛鉤),再看 t_query_launch_listed_are_read_only。家:Systems/查詢啟動檔。
"""
import os
import stat
import sys

# 入口檔:要讓 3.9 也讀得懂(舊版 Python 直接轉給原檔,由原檔挑 Python)。第二行是「lumos 裝的」記號,掛鉤靠它找到第三行的原檔
ENTRY = '''#!/usr/bin/env python3
# lumos-managed: entry
MAIN = @MAIN@


def _main(main):
    import os
    import sys
    try:
        if sys.version_info >= (3, 14):
            path = os.path.join(os.path.dirname(main), "query_launch.py")
            space = {"__name__": "query_launch", "__file__": path}
            with open(path, "rb") as f:
                exec(compile(f.read(), path, "exec", dont_inherit=True), space)
            run = space["prepare"](main)
            if run:
                return run()
    except Exception as e:
        tb = e.__traceback__
        while tb:
            if tb.tb_frame.f_code.co_filename == main:      # the main program has started: its own error, never run it twice
                raise
            tb = tb.tb_next
    if not os.path.exists(main):
        sys.stderr.write("lumos: main program not found / \\u627e\\u4e0d\\u5230\\u4e3b\\u7a0b\\u5f0f: %s\\n    python3 scripts/lumos install --force\\n" % ascii(main))
        sys.exit(2)
    flags = getattr(sys, "orig_argv", sys.argv)
    flags = flags[1:len(flags) - len(sys.argv)]
    os.execv(sys.executable, [sys.executable] + flags + [main] + sys.argv[1:])


_main(MAIN)
'''

_HELP = ("-h", "--help")
LISTED = {
    "search": ("--path", "--regex", "--files-only", "--code", "--ranked", "--any", "--no-any", "--cjk-loose", "--legacy", "--top", "--json", "--include-superseded"),
    "context": ("--brief", "--include-superseded"),
    "show": ("--body-only",),
    "decisions": ("--superseded",),
    "contracts": (),
    "rejections": ("--json",),
    "stale": ("--match", "--candidate", "--legacy"),
    "recent": ("--days",),
    "links": (),
    "backlinks": (),
    "stats": (),
    "map": ("--depth",),
}
_KEEP = 3               # 一份約 10 MB
_MAX = 64 << 20         # 編好的那份超過這個大小一定不對,不讀進記憶體


def entry_bytes(main):
    """入口檔的內容。ascii() 寫出來的字面值還原得回引號、換行、中文與不是 UTF-8 的位元組。"""
    return ENTRY.replace("@MAIN@", ascii(main)).encode("ascii")


def _listed(args):
    if len(args) == 1 and args[0] in _HELP:
        return True
    # 碰到審查證據的查詢會先把沒取出的證據放回來(寫檔)
    if not args or args[0] not in LISTED or any("review-reports" in a for a in (*args, os.getcwd())):
        return False
    return all(a in _HELP or a.split("=")[0] in LISTED[args[0]] for a in args[1:] if a.startswith("-"))


def _mine(path, is_kind):
    """是這一種東西(不跟著捷徑走)、是自己的、別人不能寫。"""
    try:
        s = os.lstat(path)
    except OSError:
        return False
    return is_kind(s.st_mode) and s.st_uid == os.getuid() and not s.st_mode & 0o022


def trusted_box(*names):
    """家目錄底下這幾層資料夾:逐層建、逐層查,回最裡面那層;有一層不可信回 None。
    ★判準跟主程式的 _mkdir_trusted_under_home 相同,一邊改另一邊要跟★(這時主程式還沒載入,叫不到;t_query_launch_trust_matches_main 比兩邊)。
    多一條:家目錄不是絕對路徑就不用。放的是要拿來執行的程式,不能照目前的資料夾去找。"""
    cur = os.path.expanduser("~")
    if not os.path.isabs(cur):
        return None
    for name in names:
        cur = os.path.join(cur, name)
        try:
            os.mkdir(cur, 0o700)
            os.chmod(cur, 0o700)        # mkdir 給的權限會被 umask 遮掉
        except OSError:         # 本來就有,或建不出來:下面這一查會分
            pass
        if not _mine(cur, stat.S_ISDIR):
            return None
    return cur


def _remove(path):
    """刪檔、捷徑或整個資料夾,不跟著捷徑走;刪不掉就算了。"""
    try:
        if stat.S_ISDIR(os.lstat(path).st_mode):
            for name in os.listdir(path):
                _remove(os.path.join(path, name))
            os.rmdir(path)
        else:
            os.unlink(path)
    except OSError:
        pass


def _mtime(path):
    try:
        return os.lstat(path).st_mtime
    except OSError:
        return float("inf")     # 剛被別的程序換走或刪掉:當成最新的,不動它


def _find(box, data, main, shared):
    """找得到、驗得過的編好的那份,沒有回 None。先看屬性再開檔:管線會卡住,捷徑會讀到別的地方。"""
    for name in os.listdir(box):
        where = os.path.join(box, name)
        code = os.path.join(where, "code")
        if _mine(where, stat.S_ISDIR) and _mine(code, stat.S_ISREG) and os.lstat(code).st_size <= _MAX:
            try:
                found = shared["pick"](where, data, main)
            except Exception:           # 名字不合格式、內容不是編好的程式
                found = None
            if found is not None:
                return found
    return None


def _save(box, name, blob):
    """存一份、清掉舊的。存不進去不影響這次查詢;不管怎麼結束都不留自己的暫存檔。"""
    import time
    tmp = os.path.join(box, f"tmp-{os.getpid()}-{os.urandom(4).hex()}")
    try:
        for left in os.listdir(box):            # 別的程序被強制結束時留下的
            if left.startswith("tmp-") and time.time() - _mtime(os.path.join(box, left)) > 86400:
                _remove(os.path.join(box, left))
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with open(fd, "wb") as f:
            os.fchmod(fd, 0o600)
            f.write(blob)
        where = os.path.join(box, name)
        if not _mine(where, stat.S_ISDIR):
            _remove(where)
            os.mkdir(where, 0o700)
            os.chmod(where, 0o700)
        code = os.path.join(where, "code")
        if not _mine(code, stat.S_ISREG):       # 是資料夾的話換不上去
            _remove(code)
        os.replace(tmp, code)
        others = [os.path.join(box, n) for n in os.listdir(box) if n.startswith("shared-") and n != name]
        for old in sorted(others, key=_mtime, reverse=True)[_KEEP - 1:]:      # 剛存的不參加排序:時鐘倒退時它可能不是最新
            _remove(old)
    except OSError:
        pass
    finally:
        _remove(tmp)


def prepare(main):
    """這次能用編好的主程式就回一個可以呼叫的東西,不能回 None。丟例外跟回 None 一樣:入口會跑原檔。"""
    if not _listed(sys.argv[1:]):
        return None
    before = set(sys.modules)
    with open(main, "rb") as f:
        data = f.read()         # 之後只用這一份:讀第二次可能已經是別的版本
    box = trusted_box(".cache", "lumos", "build")
    if box is None:
        return None
    path = os.path.join(os.path.dirname(main), "shared_build.py")
    shared = {"__name__": "shared_build", "__file__": path}
    with open(path, "rb") as f:
        exec(compile(f.read(), path, "exec", dont_inherit=True), shared)
    code = _find(box, data, main, shared)
    if code is None:
        code, blob, name = shared["compiled"](data, main)
        _save(box, name, blob)
    show = sys.excepthook

    def hook(kind, value, tb):
        """沒接住的例外:去掉入口與這支檔的那幾層,印出來跟直接執行原檔一樣。"""
        inner = tb
        while inner and inner.tb_frame.f_code.co_filename != main:
            inner = inner.tb_next
        tb = inner or tb
        show(kind, value.with_traceback(tb), tb)

    def run():
        """擺成 Python 正要直接執行原檔的樣子,再交給測試共用的那個替身去跑。"""
        for name in set(sys.modules) - before:      # 多載入的模組會蓋掉主程式漏寫的匯入
            del sys.modules[name]
        space = vars(sys.modules["__main__"])
        for name in [n for n in space if not n.startswith("__")]:
            del space[name]
        sys.argv[0] = main
        if sys.flags.safe_path:
            sys.path.insert(0, "")      # 替身會拿掉第一格;-P 時第一格是標準函式庫,先墊一個給它拿
        sys.excepthook = hook
        sys.setrecursionlimit(sys.getrecursionlimit() + 4)      # 入口的 _main、這支、替身與交棒那一層:不補的話很深的遞迴會早 4 層撞上限
        sys.modules["runpy"] = shared["Runpy"](code, main)
        sys.modules["runpy"]._run_module_as_main()
    return run
