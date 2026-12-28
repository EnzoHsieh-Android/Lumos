# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_shared_build:測試執行時共用一份當場編好的主程式(scripts/shared_build.py)。由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 條款與預期值在圖譜 Projects/測試共用編好的主程式_計劃。這裡的「主程式」多半是假的小程式,編一次不到 0.1 秒;檔尾名字帶 real_program 的三支才開真的。
# ruff: noqa: F821
import os as _sb_os
import signal as _sb_signal
import subprocess as _sb_sp

_SB_PROG = '''import sys, os, time
G = 1
def frames():
    f, n = sys._getframe(), 0
    while f:
        f, n = f.f_back, n + 1
    return n
def kept():
    try:
        assert 0
    except AssertionError:
        return True
    return False
if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["how"]: print("shared" if frames() > 2 else "direct")
    if a[:1] == ["env"]: print(__file__, sys.argv, sys.path[:2], __spec__, __package__, __name__, type(__loader__).__name__, __loader__.name, __loader__.path, sorted(globals()), frames.__code__.co_filename, sys.path_importer_cache.get(sys.argv[0], "none"))
    if a[:1] == ["hooks"]: print(sys.path_hooks)
    if a[:1] == ["mods"]: print(sorted(set(sys.modules) - {"usercustomize"}), sorted(vars(sys.modules.get("importlib", object))))
    if a[:1] == ["exit"]: sys.exit(int(a[1]))
    if a[:1] == ["msg"]: sys.exit("bye")
    if a[:1] == ["cat"]: print(sys.stdin.read()[::-1])
    if a[:1] == ["boom"]: raise RuntimeError("boom")
    if a[:1] == ["merged"]:
        import atexit
        atexit.register(os.write, 1, b"at exit\\n")
        print("printed first")
        sys.stderr.write("note ")
        if a[1] == "raise": raise RuntimeError("boom")
        if a[1] == "exit": sys.exit("bye")
        if a[1] == "closed": sys.stdout.close(); sys.stderr = None; sys.exit(0)
        if a[1] == "none": sys.stderr = None; sys.exit(0)
        if a[1] == "odd":
            class Odd:
                write = flush = lambda *a: sys.exit(7)
            sys.stdout = Odd()
            raise RuntimeError("boom")
    if a[:1] == ["sleep"]: print("up", flush=True); time.sleep(60)
    print("G", G)
'''


# 用虛擬環境的 Python 跑測試時,改用它背後那支:虛擬環境不載入使用者的啟動檔,拿它跑等於什麼都沒驗
_SB_PY = getattr(sys, "_base_executable", None) or sys.executable
# 外面設了這幾個會讓共用關掉或編出不一樣的東西,每一種環境都先拿掉
_SB_DROP = ("PYTHONUSERBASE", "PYTHONNOUSERSITE", "PYTHONNODEBUGRANGES", "PYTHONOPTIMIZE", "PYTHONWARNINGS", "LUMOS_TEST_SHARED_BUILD")
# 開頭接上這段,最後印 how():這支檔是重新編的(compiled)還是拿編好的(reused)。Python 每次真的編譯都會發 compile 稽核事件
_SB_WATCH = """import sys
seen = []
sys.addaudithook(lambda event, args: seen.append(args[1]) if event == "compile" else None)
def how(path): return "compiled" if path in seen else "reused"
"""


def _sb_env():
    return {k: v for k, v in _sb_os.environ.items() if k not in _SB_DROP}


def _sb_guard():
    _need_src("scripts/shared_build.py")
    if sys.platform == "win32" or sys.version_info < (3, 14):
        raise _SrcOnly("Windows 與 3.14 以下不共用,這段沒驗到")


class _SbBox:
    """一支假的主程式、一份替它編好的共用檔,與「不共用」「共用」兩種環境。編的時候跟執行器一樣開子程序,不碰這個測試程序自己的環境。"""

    def __init__(self):
        _sb_guard()
        self.mod = _load_sibling("shared_build")
        self.dir = Path(tempfile.mkdtemp(prefix="gctl-sharedbuild-")).resolve()
        self.prog = self.dir / "d" / "prog"
        self.prog.parent.mkdir()
        self.prog.write_text(_SB_PROG, encoding="utf-8")
        self.off = _sb_env()
        self.where = self.build(self.off)
        self.on = dict(self.off, PYTHONUSERBASE=str(self.where))

    def build(self, env):
        box = tempfile.mkdtemp(dir=self.dir)
        r = _sb_sp.run([_SB_PY, self.mod.__file__, box, str(self.prog)], capture_output=True, text=True, env=env, timeout=120, check=False)
        check("★前置★ 編得出共用檔", r.returncode == 0, r.stderr[-500:])
        return next(Path(box).glob("shared-*"))

    def run(self, env, *args, inp="", cwd=None):
        r = _sb_sp.run([_SB_PY, *map(str, args)], capture_output=True, text=True, env=env, cwd=cwd or self.dir, input=inp, timeout=120, check=False)
        return r.returncode, r.stdout, r.stderr

    def how(self, prog=None):
        return self.run(self.on, prog or self.prog, "how")[1].split()[0]

    def start(self, prog, before="", box=None, python=None, where=None, quiet="", **env):
        """在另一個 Python 裡叫 start() → (有沒有共用, 那句說明, 環境變數有沒有被設, 之後開的程序是 shared 還是 direct)。where 是放 shared_build.py 的資料夾。"""
        box = box or tempfile.mkdtemp(dir=self.dir)
        code = (f"import os, subprocess, sys\nsys.path.insert(0, {str(where or Path(self.mod.__file__).parent)!r})\nimport shared_build as s\n{before}\n"
                f"print(*s.start({str(box)!r}, {str(prog)!r}), sep='\\n')\nprint('PYTHONUSERBASE' in os.environ)\n"
                f"print(subprocess.run([sys.executable, {str(self.prog)!r}, 'how'], capture_output=True, text=True, env={{**os.environ, {quiet}}}).stdout.split()[0])")
        r = _sb_sp.run([str(python or _SB_PY), "-c", code], capture_output=True, text=True, env=dict(self.off, **env), timeout=120, check=False)
        return tuple(r.stdout.splitlines()[-4:]) or r.stderr[-500:]


def t_shared_build_same_as_direct():
    """[S1] 用共用檔跑跟直接執行的離開碼、輸出、錯誤輸出都相同,而且真的用到共用檔。
    翻紅釘:sys.path[0] 沒擺回去、檔名沒換 → env 那幾條紅;不分是誰在問就接手 → run_path 那兩條紅;載入後沒把其他資料夾找完 → 列過的資料夾那條紅。"""
    import shutil as _sh
    b = _SbBox()
    try:
        p = b.prog
        (b.dir / "link").symlink_to(p)
        check("★前置★ 不共用時是直接執行", b.run(b.off, p, "how") == (0, "direct\nG 1\n", ""), b.run(b.off, p, "how"))
        check("S1 共用時真的用到共用檔", b.run(b.on, p, "how") == (0, "shared\nG 1\n", ""), b.run(b.on, p, "how"))
        run_path = f"import runpy, sys; sys.argv = ['x', 'env']; runpy.run_path({str(p)!r}, run_name='__main__'); print(sys.path[:2])"
        for name, args in (("絕對路徑", [p, "env"]), ("相對路徑", ["d/prog", "env"]), ("連結檔", [b.dir / "link", "env"]), ("-P", ["-P", p, "env"]),
                           ("-u -B", ["-u", "-B", p, "env"]), ("離開碼", [p, "exit", "7"]), ("帶話結束", [p, "msg"]), ("讀標準輸入", [p, "cat"]),
                           ("runpy.run_path", ["-c", run_path])):
            x, y = b.run(b.off, *args, inp="abc"), b.run(b.on, *args, inp="abc")
            check(f"S1 {name}:兩邊逐字相同", x == y, (x, y))
        # 多載入的模組會蓋掉主程式漏寫的匯入:測試過、使用者那邊當掉
        x, y = b.run(b.off, p, "mods"), b.run(b.on, p, "mods")
        check("S1 直接執行時已載入的模組:兩邊相同", x == y and x[0] == 0, set(re.findall(r"'([^']+)'", y[1])) ^ set(re.findall(r"'([^']+)'", x[1])))
        # Python 啟動時找過的資料夾會記住;啟動檔提早被找到的話,後面的沒列過,會變成程式自己匯入時才去列。
        # 放一支 sitecustomize 讓它也提早被找到:沒有那支的 Python 在找它的時候就全部列過了,驗不到
        early = b.dir / "early"
        early.mkdir()
        (early / "sitecustomize.py").write_text("import importlib\n", encoding="utf-8")
        (early / "broken_here.py").write_text("def (:\n", encoding="utf-8")
        off, on = dict(b.off, PYTHONPATH=str(early)), dict(b.on, PYTHONPATH=str(early))
        listed = ("import sys\nprint(sorted(set(sys.modules) - {'usercustomize'}))\nseen = []\n"
                  "sys.addaudithook(lambda event, args: seen.append(args[0]) if event == 'os.listdir' else None)\n"
                  "try: import no_such_module_here\nexcept ImportError: pass\nprint(seen)")
        x, y = b.run(off, "-B", "-c", listed), b.run(on, "-B", "-c", listed)
        check("S1 啟動後已載入的模組、第一次匯入失敗時才列的資料夾:兩邊相同,沒有套件資料夾", x == y and x[0] == 0 and "site-packages" not in x[1], (x, y))
        x, y = b.run(off, "-B", p, "mods"), b.run(on, "-B", p, "mods")
        check("S1 啟動時就載入過 importlib 的環境:它底下掛的子模組兩邊相同", x == y and x[0] == 0 and "import_module" in x[1], (x, y))
        x, y = b.run(off, "-B", "-c", "import broken_here"), b.run(on, "-B", "-c", "import broken_here")
        check("S1 匯入有語法錯的檔:呼叫堆疊逐字相同", x == y and x[0] == 1 and "SyntaxError" in x[2], (x, y))
        x, y = b.run(b.off, p, "hooks"), b.run(b.on, p, "hooks")
        check("S1 接手之後把自己從 sys.path_hooks 拿掉", x[0] == y[0] == 0 and x[1].count("<") == y[1].count("<") and "main_hook" not in y[1], (x, y))
        x, y = b.run(b.off, p, "boom"), b.run(b.on, p, "boom")
        check("S1 沒接住的例外:離開碼與最後一行相同", x[0] == y[0] == 1 and x[2].splitlines()[-1] == y[2].splitlines()[-1] == "RuntimeError: boom", (x, y))
        # 分開收看不出先後:直接執行時 Python 在印例外、跑結束回呼之前會先沖出輸出
        for how, first in (("raise", "note printed first"), ("exit", "note printed first"), ("normal", "note printed first"),
                           ("closed", "printed first"), ("none", "printed first"), ("odd", "RuntimeError: boom")):
            x, y = (_sb_sp.run([_SB_PY, str(p), "merged", how], stdout=_sb_sp.PIPE, stderr=_sb_sp.STDOUT, text=True, env=env, timeout=120, check=False) for env in (b.off, b.on))
            lines = [[t for t in z.stdout.splitlines() if not t.startswith((" ", "Traceback"))] for z in (x, y)]
            check(f"S1 兩種輸出併成一條收({how}):先後相同,結束前沖出的在最前面", (x.returncode, lines[0]) == (y.returncode, lines[1]) and first in lines[1][:2], (x.stdout, y.stdout))
        for sig in (_sb_signal.SIGINT, _sb_signal.SIGTERM):
            got = []
            for env in (b.off, b.on):
                q = _sb_sp.Popen([_SB_PY, str(p), "sleep"], env=env, stdout=_sb_sp.PIPE, stderr=_sb_sp.PIPE, text=True, preexec_fn=_ppc_sigint_default)
                q.stdout.readline()
                q.send_signal(sig)
                got.append((q.communicate(timeout=60)[1].splitlines()[-1:], q.returncode))
            check(f"S1 被 {sig.name} 結束:兩邊相同", got[0] == got[1] and got[0][1] == -sig, got)
        me = b.run(b.off, "-B", "-c", _SB_WATCH + f"sys.path.insert(0, {str(Path(b.mod.__file__).parent)!r}); import shared_build as s, runpy; "
                                f"print(s.start({tempfile.mkdtemp(dir=b.dir)!r}, {str(p)!r})[1]); "
                                f"x = s.sys.modules['importlib.machinery'].SourceFileLoader('zz', {str(p)!r}).get_code('zz'); print(how({str(p)!r})); print(runpy.run_path({str(p)!r}, run_name='__main__')['G'])")
        check("S1 執行器自己的程序:匯入用共用檔,run_path 也正常", me == (0, "開跑時編好一份主程式給這一輪共用\nreused\nG 1\n1\n", ""), me)
    finally:
        _sh.rmtree(b.dir, ignore_errors=True)


# 印出啟動後的狀態;前兩行先記,後面的匯入才不會混進來
_SB_STATE = """import sys
mods, names = sorted(sys.modules), {k: v if isinstance(v, str) else type(v).__name__ for k, v in globals().items()}
import builtins, gc, json, locale, os, signal, threading, warnings
def depth():
    f, n = sys._getframe(1), 0
    while f: f, n = f.f_back, n + 1
    return n
print(json.dumps({"已載入的模組": mods, "全域變數": names, "環境變數": dict(os.environ), "工作目錄": os.getcwd(), "搜尋路徑": sys.path,
    "訊號": [repr(signal.getsignal(i)) for i in sorted(signal.valid_signals())], "遮住的訊號": repr(signal.pthread_sigmask(signal.SIG_BLOCK, [])),
    "輸出設定": [[f.encoding, f.errors, f.line_buffering, f.write_through, f.newlines] for f in (sys.stdin, sys.stdout, sys.stderr)],
    "參數": [sys.argv, sys.orig_argv, sys.executable, sys.prefix], "旗標": [repr(sys.flags), sys._xoptions, sys.warnoptions, sys.dont_write_bytecode],
    "警告過濾": repr(warnings.filters), "匯入尋找器": repr(sys.meta_path), "路徑鉤子": [h.__name__ for h in sys.path_hooks],
    "找過的資料夾": sorted(sys.path_importer_cache), "遞迴上限": sys.getrecursionlimit(), "堆疊層數": depth(),
    "執行緒": [t.name for t in threading.enumerate()], "例外鉤子": [sys.excepthook is sys.__excepthook__, sys.unraisablehook is sys.__unraisablehook__],
    "記憶體回收": [gc.isenabled(), gc.get_threshold()], "語系": locale.setlocale(locale.LC_ALL), "檔案權限遮罩": os.umask(0o22),
    "內建名稱": sorted(vars(builtins)), "追蹤": [repr(sys.gettrace()), repr(sys.getprofile())]}))
"""


def t_shared_build_startup_state():
    """[S10] 主程式開始跑的那一刻,Python 的狀態除了列明的五項都跟直接執行一樣;那五項也只差列明的內容。
    翻紅釘:多載入模組、改了訊號、輸出設定、搜尋路徑的其他部分 → 紅。"""
    import json as _j
    import shutil as _sh
    b = _SbBox()
    try:
        b.prog.write_text(_SB_STATE, encoding="utf-8")
        where = str(b.build(b.off))
        x, y = b.run(b.off, b.prog, "a"), b.run(dict(b.off, PYTHONUSERBASE=where), b.prog, "a")
        check("★前置★ 兩邊都印得出狀態", x[0] == y[0] == 0 and not x[2] and not y[2], (x, y))
        x, y = _j.loads(x[1]), _j.loads(y[1])
        check("S10 不同的只有列明的五項", {k for k in x if x[k] != y[k]} == {"已載入的模組", "環境變數", "搜尋路徑", "找過的資料夾", "堆疊層數"},
              {k: (x[k], y[k]) for k in x if x[k] != y[k]})
        check("S10 模組只多啟動檔自己", set(y["已載入的模組"]) ^ set(x["已載入的模組"]) == {"usercustomize"}, "")
        check("S10 環境變數只多指到共用檔的那個", y["環境變數"] == {**x["環境變數"], "PYTHONUSERBASE": where}, y["環境變數"])
        usual = b.run(b.off, "-c", "import site; print(site.getusersitepackages())")[1].strip()
        for k in ("搜尋路徑", "找過的資料夾"):      # 使用者自己的套件資料夾換成共用的那個;原本那個不一定存在
            mine = [d for d in y[k] if d.startswith(where)]
            check(f"S10 {k}只有使用者套件資料夾換掉,順序不變", len(mine) == 1 and [d for d in y[k] if d not in mine] == [d for d in x[k] if d != usual], (x[k], y[k]))
        check("S10 呼叫堆疊只多一層", y["堆疊層數"] == x["堆疊層數"] + 1, (x["堆疊層數"], y["堆疊層數"]))
    finally:
        _sh.rmtree(b.dir, ignore_errors=True)


def t_shared_build_missing_import_still_fails():
    """[S11] 主程式漏寫匯入時,開不開共用都要當掉,而且錯在同一行、同一句話。
    翻紅釘:啟動檔或接手的方式多載入了那個模組 → 共用那邊不當掉。"""
    import shutil as _sh
    b = _SbBox()
    try:
        cases = {"只匯入上層套件": "import importlib\nprint(importlib.util.find_spec('os'))\n", "從已載入的模組拿": "import sys\nprint(sys.modules['hashlib'].sha256)\n",
                 "啟動流程會用到的": "import sys\nprint(sys.modules['runpy'].run_path)\n", "整行漏掉": "print(json.dumps({}))\n"}
        real = Path(GRAPHCTL).read_text(encoding="utf-8")
        check("★前置★ 真的主程式有這一行可以拿掉", real.count("\nimport re\n") >= 1, "")
        cases["真的主程式漏掉一行"] = real.replace("\nimport re\n", "\n#mport re\n", 1)
        for name, text in cases.items():
            b.prog.write_text(text, encoding="utf-8")
            on = dict(b.off, PYTHONUSERBASE=str(b.build(b.off)))
            x, y = b.run(b.off, b.prog, "hook-api"), b.run(on, b.prog, "hook-api")
            tail = x[2][x[2].find(f'  File "{b.prog}"'):]
            check(f"S11 {name}:兩邊都當掉,錯在同一行、同一句話", x[0] == y[0] == 1 and x[1] == y[1] and "Error" in tail and y[2].endswith(tail), (x[2][-500:], y[2][-700:]))
            check(f"★前置★ {name}:共用那邊真的走共用", "_run_module_as_main" in y[2], y[2][-500:])
    finally:
        _sh.rmtree(b.dir, ignore_errors=True)


def t_shared_build_changed_program_wins():
    """[S2] 主程式被改過任何一個字,一定跑到改過的那份,大小與修改時間相同也一樣。
    翻紅釘:只比大小、或改看修改時間 → 全部紅;匯入那一半沒掛上 → 「匯入沒改過的」紅。殺傷力驗證靠這條才有意義。"""
    import shutil as _sh
    b = _SbBox()
    try:
        st = b.prog.stat()

        def write(path, g):
            path.write_text(_SB_PROG.replace("G = 1", f"G = {g}"), encoding="utf-8")
            _sb_os.utime(path, ns=(st.st_atime_ns, st.st_mtime_ns))
        load = (_SB_WATCH + "import importlib.machinery as m, importlib.util as u\nl = m.SourceFileLoader('zz', sys.argv[1])\n"
                "x = u.module_from_spec(u.spec_from_loader('zz', l)); l.exec_module(x); print(x.G, x.frames.__code__.co_filename, how(sys.argv[1]))")
        same = [b.run(env, "-B", "-c", load, b.prog) for env in (b.off, b.on)]
        check("★對照★ 不共用時匯入會重新編", same[0] == (0, f"1 {b.prog} compiled\n", ""), same[0])
        check("S1 匯入沒改過的:用共用檔,內容與檔名都對", same[1] == (0, f"1 {b.prog} reused\n", ""), same[1])
        bad = b.dir / "bad"
        write(bad, 2)
        check("★前置★ 改過的複本大小與修改時間都沒變", (bad.stat().st_size, bad.stat().st_mtime_ns) == (st.st_size, st.st_mtime_ns), "")
        check("S2 直接執行改過的複本 → 跑到改過的", b.run(b.on, bad, "how") == (0, "direct\nG 2\n", ""), b.run(b.on, bad, "how"))
        x, y = b.run(b.off, bad, "mods"), b.run(b.on, bad, "mods")
        check("S2 改過的複本:已載入的模組跟平常一樣,算指紋用的有收掉", x == y and x[0] == 0, (x, y))
        got = b.run(b.on, "-B", "-c", load, bad)
        check("S2 匯入改過的複本 → 跑到改過的", got == (0, f"2 {bad} compiled\n", ""), got)
        write(b.prog, 3)
        check("S2 原地改 → 跑到改過的", b.run(b.on, b.prog, "how") == (0, "direct\nG 3\n", ""), b.run(b.on, b.prog, "how"))
        other = b.prog.with_name("next")
        write(other, 4)
        other.replace(b.prog)
        check("S2 用改名整支換掉 → 跑到換上去的", b.run(b.on, b.prog, "how") == (0, "direct\nG 4\n", ""), b.run(b.on, b.prog, "how"))
        write(b.prog, 1)
        check("★對照★ 改回來又用共用檔", b.how() == "shared", b.how())
    finally:
        _sh.rmtree(b.dir, ignore_errors=True)


def t_shared_build_bad_copy_ignored():
    """[S3] 共用檔壞掉、被換掉、不見(只少那支檔、整個資料夾消失)、讀不到,或 Python 版本、最佳化等級不同 → 照平常,不多印字。
    翻紅釘:不驗共用檔的指紋 → 「換成假程式」紅;指紋不含版本 → 最後一條紅。"""
    import marshal as _m
    import shutil as _sh
    b = _SbBox()
    try:
        code, good = b.where / "code", (b.where / "code").read_bytes()
        want = (0, "direct\nG 1\n", "")
        for name, blob in (("少 9 個位元組", good[:-9]), ("空的", b""), ("翻一個位元", good[:50] + bytes([good[50] ^ 1]) + good[51:]),
                           ("換成假程式", _m.dumps(compile("print('fake')", "x", "exec")))):
            code.write_bytes(blob)
            check(f"S3 共用檔{name} → 照平常", b.run(b.on, b.prog, "how") == want, b.run(b.on, b.prog, "how"))
        code.write_bytes(good)
        check("★對照★ 放回好的又用得到", b.how() == "shared", b.how())
        code.chmod(0)
        r = b.run(b.on, b.prog)
        check("S3 共用檔讀不到 → 輸出一樣", r == (0, "G 1\n", ""), r)
        code.unlink()
        check("S3 共用檔不見 → 照平常", b.run(b.on, b.prog, "how") == want, b.run(b.on, b.prog, "how"))
        code.write_bytes(good)
        gone = b.where.with_name("moved")
        b.where.rename(gone)
        check("S3 整個資料夾中途消失 → 照平常", b.run(b.on, b.prog, "how") == want, b.run(b.on, b.prog, "how"))
        gone.rename(b.where)
        check("★對照★ 放回來又用得到", b.how() == "shared", b.how())
        for flag in ("-O", "-I"):
            check(f"S3 帶 {flag} → 照平常", b.run(b.on, flag, b.prog, "how") == want, b.run(b.on, flag, b.prog, "how"))
        no_columns = b.build(dict(b.off, PYTHONNODEBUGRANGES="1"))
        for name, env, flags in (("用環境變數", dict(b.on, PYTHONNODEBUGRANGES="1"), ()), ("用 -X", b.on, ("-X", "no_debug_ranges")),
                                 ("編的時候不留、跑的時候要留", dict(b.off, PYTHONUSERBASE=str(no_columns)), ())):
            r = b.run(env, *flags, b.prog, "how")
            check(f"S3 要不要留欄位位置不同({name})→ 照平常", r == want, r)
        level = (_SB_WATCH + "import importlib.machinery as m\nl = m.SourceFileLoader('zz', sys.argv[1]); g = {'__name__': 'zz'}\n"
                 "exec(l.source_to_code(l.get_data(l.path), l.path, _optimize=int(sys.argv[2])), g); print(g['kept'](), how(l.path))")
        for opt, kept in (("-1", "True reused"), ("1", "False compiled")):
            r = b.run(b.on, "-c", level, b.prog, opt)
            check(f"S3 匯入時指定最佳化等級 {opt} → 拿到照那個等級編的", r == (0, kept + "\n", ""), r)
        ask = (f"import sys; sys.path.insert(0, {str(Path(b.mod.__file__).parent)!r}); import pathlib, shared_build as s; data = pathlib.Path({str(b.prog)!r}).read_bytes()\n"
               f"for version in (sys.version, '3.99.0 (fake)'): sys.version = version; print(s.pick({str(b.where)!r}, data, 'x') is not None)")
        r = b.run(b.off, "-c", ask)
        check("S3 同一版 Python 認得這份,別的版本不認", r == (0, "True\nFalse\n", ""), r)
        plain = (f"import sys; sys.path.insert(0, {str(Path(b.mod.__file__).parent)!r}); import shared_build as s; sys.modules['_hashlib'] = None; print(s._digest(b'abc'), sys.modules['_hashlib'])\n"
                 "del sys.modules['_hashlib']; import hashlib; mine = sys.modules['_hashlib']; print(s._digest(b'abc') == hashlib.sha256(b'abc').hexdigest(), sys.modules['_hashlib'] is mine)\n"
                 "sys.modules['_sha2'] = None; print(len(s._digest(b'abc')))")
        r = b.run(b.off, "-c", plain)
        check("S3 沒有 OpenSSL 的 Python 也算得出同一個指紋;程式自己載入過的不會被收走;有 OpenSSL 時不碰慢的那個",
              r == (0, "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad None\nTrue True\n64\n", ""), r)
    finally:
        _sh.rmtree(b.dir, ignore_errors=True)


def t_shared_build_start_failure_is_harmless():
    """[S4] 共用檔做不出來 → 回一句「不共用主程式」加原因,環境變數不動,之後開的程序照平常;執行器照樣全過。
    翻紅釘:先設環境變數再掛載、或掛載那步沒包在接意外的範圍裡 → 「內部介面不見」紅。"""
    import shutil as _sh
    b = _SbBox()
    try:
        ok = b.start(b.prog)
        check("★對照★ 正常時會共用", ok == ("True", "開跑時編好一份主程式給這一輪共用", "True", "shared"), ok)
        for i, (name, noise) in enumerate((("啟動時多印一行", "print('site hello')"), ("啟動時多印字、不換行", "import sys; sys.stdout.write('site hello ')"),
                                           ("結束時多印一行", "import atexit; atexit.register(print, 'zz-1')"))):
            d = b.dir / f"noisy{i}"
            d.mkdir()
            (d / "sitecustomize.py").write_text(f"import os\nif 'ZZ_QUIET' not in os.environ:\n    {noise}\n", encoding="utf-8")
            got = b.start(b.prog, before="os.environ.pop('ZZ_QUIET')", quiet="'ZZ_QUIET': '1'", PYTHONPATH=str(d), ZZ_QUIET="1")
            check(f"S4 編譯的那支 Python {name}:說共用就真的用得到", got == ok, got)
        (b.dir / "gone").mkdir()
        text = (Path(GRAPHCTL).resolve().parent / "shared_build.py").read_text(encoding="utf-8")
        check("★前置★ 讀共用檔要用的內部函式只有一處匯入", text.count("import _fix_co_filename") == 1, "")
        (b.dir / "gone" / "shared_build.py").write_text(text.replace("import _fix_co_filename", "import _zz_gone as _fix_co_filename"), encoding="utf-8")
        warn = b.dir / "warn"
        warn.write_text(_SB_PROG + 'x = "\\d"\n', encoding="utf-8")
        _sb_sp.run([_SB_PY, "-m", "venv", "--without-pip", str(b.dir / "venv")], check=True, capture_output=True, timeout=120)
        for name, why, got in (
                ("暫存不能寫", "Error", b.start(b.prog, box=b.prog / "x")),
                ("主程式不存在", "FileNotFoundError", b.start(b.dir / "none")),
                ("編譯有警告", "警告", b.start(warn)),
                ("虛擬環境不載入啟動檔", "啟動檔", b.start(b.prog, python=b.dir / "venv" / "bin" / "python")),
                ("內部介面不見", "ImportError", b.start(b.prog, before="import importlib._bootstrap_external as e; del e.SourceLoader")),
                ("讀回來要用的內部函式不見", "ImportError", b.start(b.prog, where=b.dir / "gone"))):
            check(f"S4 {name} → 說不共用與原因、環境不動、照平常", len(got) == 4 and got[0] == "False" and got[1].startswith("不共用主程式:") and why in got[1] and got[2:] == ("False", "direct"), got)
        box, runner, marks = _sb_runner_box(prog=_SB_PROG + 'x = "\\d"\n')
        try:
            r, seen = _sb_runner_run(runner, marks, "--serial")
            check("S4 執行器遇到做不出來 → 全過、離開碼 0、結尾講原因", r.returncode == 0 and "24 passed, 0 failed" in r.stdout
                  and "不共用主程式:編譯時有警告" in "\n".join(r.stdout.splitlines()[-25:]) and set(seen) == {"direct"}, (r.returncode, seen, r.stdout[-600:], r.stderr[-300:]))
        finally:
            _sh.rmtree(box, ignore_errors=True)
    finally:
        _sh.rmtree(b.dir, ignore_errors=True)


# 執行器分片與挑關鍵字子集時,會跟主程式要這四個名字(讀表規則那個不寫成 def:有測試守著整套測試的原文裡不准有第二份)
_SB_FOR_RUNNER = '''
_TEST_DURATIONS_REL = "none"
_read_durations_table = lambda path: (None, None)
def _suite_part_rels(root): return []
def _keys_mentioned(text, keys): return [k for k in keys if k in text]
'''
_SB_NAMES = [f"t_zzsb_{i:02d}" for i in range(24)]
_SB_FAKES = '\n\n' + _TS_STUB + '''


def _zzsb_mark(name):
    import os, subprocess
    r = subprocess.run([sys.executable, GRAPHCTL, "how"], capture_output=True, text=True)
    (Path(os.environ["ZZSB_DIR"]) / name).write_text(r.stdout.split()[0] + "|" + os.environ.get("PYTHONUSERBASE", "") + "|" + os.environ["TMPDIR"], encoding="utf-8")
    check(name, r.returncode == 0, r.stderr)
''' + "".join(f'\n\ndef {n}():\n    _zzsb_mark("{n}")\n' for n in _SB_NAMES)


def _sb_runner_box(prog=_SB_PROG, share=True, body=True):
    """沙盒執行器:假的主程式加 24 支假測試;share 帶不帶 shared_build.py,body 是不是工具鏈本體。回 (box, 執行器, 收標記的資料夾)。"""
    import shutil as _sh
    box = Path(tempfile.mkdtemp(prefix="gctl-sbrunner-"))
    (box / "scripts").mkdir()
    (box / "marks").mkdir()
    (box / "scripts" / "lumos").write_text(prog + _SB_FOR_RUNNER, encoding="utf-8")
    if share:
        _sh.copy(Path(__file__).resolve().parent / "shared_build.py", box / "scripts" / "shared_build.py")
    if body:
        (box / "skills" / "lumos-project-notes").mkdir(parents=True)
    src, tail = _ts_entry(), '\n\nif __name__ == "__main__":'
    check("★前置★ 沙盒:執行器檔尾的進入點只有一處", src.count(tail) == 1, src.count(tail))
    (box / "scripts" / "test_lumos.py").write_text(src.replace(tail, _SB_FAKES + tail), encoding="utf-8")
    return box, box / "scripts" / "test_lumos.py", box / "marks"


def _sb_runner_run(runner, marks, *args, **env_extra):
    """跑沙盒執行器 → (結果, 每支假測試看到的 [shared 或 direct]);標記檔留在 marks 給呼叫端再看。"""
    drop = ("LUMOS_TEST_SHARDS", "LUMOS_FANOUT_CHILD", "CLAUDECODE")
    for f in marks.iterdir():
        f.unlink()
    r = _sb_sp.run([_SB_PY, str(runner), *args], capture_output=True, text=True, timeout=170, check=False,
                   env=dict({k: v for k, v in _sb_env().items() if k not in drop}, **{"ZZSB_DIR": str(marks), "LUMOS_TEST_SHARDS": "2", **env_extra}))
    return r, [f.read_text(encoding="utf-8").split("|")[0] for f in sorted(marks.iterdir())]


def t_shared_build_runner_wiring():
    """[S5] 分片、單一程序、子集開共用並在結尾講;不帶條件(切片)時各片都共用,有哪一片沒共用彙總講得出來。
    翻紅釘:執行器沒叫 start → 第一條紅;彙總不讀那一欄、或靠字面認有沒有共用 → 「第 1 片」紅;門檻寫成大於 → 「10 支」紅。"""
    import json as _j
    import shutil as _sh
    _sb_guard()
    box, runner, marks = _sb_runner_box()
    try:
        for args, n in ((("--shard", "1/2"), 12), (("--serial",), 24), (("--suite", "keys", "--keys", ",".join(_SB_NAMES)), 24),
                        (("--suite", "keys", "--keys", ",".join(_SB_NAMES[:10])), 10)):
            out = box / "sum.json"
            r, seen = _sb_runner_run(runner, marks, *args, "--json-summary", str(out))
            check(f"S5 {args[0]}({n} 支):每支假測試都用到共用檔", r.returncode == 0 and seen == ["shared"] * n, (r.returncode, seen, r.stdout[-500:], r.stderr[-300:]))
            check(f"S5 {args[0]}({n} 支):結尾 25 行內講了、機讀摘要也有", "開跑時編好一份主程式給這一輪共用" in "\n".join(r.stdout.splitlines()[-25:])
                  and _j.loads(out.read_text(encoding="utf-8")).get("shared_build") == [True, "開跑時編好一份主程式給這一輪共用"], r.stdout[-300:])
        used = (marks / "t_zzsb_00").read_text(encoding="utf-8").split("|")
        check("S5 全綠後共用檔跟著這一輪的暫存刪掉", used[1].startswith(used[2]) and not Path(used[1]).exists(), used)
        r, seen = _sb_runner_run(runner, marks)
        check("S5 不帶條件:兩片都共用,彙總不囉嗦", r.returncode == 0 and seen == ["shared"] * 24 and "片開跑" not in r.stdout and "片不共用" not in r.stdout, (r.returncode, seen, r.stdout[-400:]))
        r, _ = _sb_runner_run(runner, marks, LUMOS_TEST_SHARED_BUILD="0")
        check("S5 關掉開關:彙總每一片都講", all(f"第 {i} 片不共用主程式:設了 LUMOS_TEST_SHARED_BUILD=0" in r.stdout for i in (1, 2)), r.stdout[-400:])
        r, _ = _sb_runner_run(runner, marks, LUMOS_TEST_SHARDS="3")
        check("S5 每片不到 10 支:彙總每一片都講", all(f"第 {i} 片不共用主程式:只有 8 支" in r.stdout for i in (1, 2, 3)), r.stdout[-400:])
        sb = box / "scripts" / "shared_build.py"
        real = sb.read_text(encoding="utf-8")
        sb.write_text(real + "\n_start = start\ndef start(box, main):\n    return (False, ',今天換了說法') if '1/2' in sys.argv else _start(box, main)\n", encoding="utf-8")
        r, seen = _sb_runner_run(runner, marks)
        sb.write_text("raise OSError('載入就壞')\n", encoding="utf-8")
        broken, _ = _sb_runner_run(runner, marks)
        check("S5 那支檔載入就壞:照樣綠、彙總講原因", broken.returncode == 0 and "第 1 片不共用主程式:OSError: 載入就壞" in broken.stdout, broken.stdout[-400:])
        check("S5 有一片沒共用:彙總講是哪一片與原因,照樣綠", r.returncode == 0 and "第 1 片,今天換了說法" in r.stdout and "第 2 片," not in r.stdout
              and sorted(set(seen)) == ["direct", "shared"], (r.returncode, r.stdout[-400:]))
    finally:
        _sh.rmtree(box, ignore_errors=True)


def t_shared_build_runner_stays_off():
    """[S5] 該不共用的都不共用、測試一支不少:帶關鍵字、不到 10 支、關掉開關、沒有那支檔、不是工具鏈本體、只列名字。
    翻紅釘:拿掉其中任一個條件 → 那一條紅。"""
    import shutil as _sh
    _sb_guard()
    box, runner, marks = _sb_runner_box()
    quiet = "共用主程式"
    try:
        r, seen = _sb_runner_run(runner, marks, "-k", "t_zzsb_")
        check("S5 帶關鍵字:不共用、不印", r.returncode == 0 and seen == ["direct"] * 24 and quiet not in r.stdout and "編好一份主程式" not in r.stdout, (seen, r.stdout[-300:]))
        r, seen = _sb_runner_run(runner, marks, "--suite", "keys", "--keys", ",".join(_SB_NAMES[:9]))
        check("S5 只挑到 9 支:不共用、講原因", r.returncode == 0 and seen == ["direct"] * 9 and "不共用主程式:只有 9 支" in r.stdout, (seen, r.stdout[-300:]))
        r, seen = _sb_runner_run(runner, marks, "--serial", LUMOS_TEST_SHARED_BUILD="0")
        check("S5 關掉開關:不共用、講是開關關的、一支不少", r.returncode == 0 and seen == ["direct"] * 24 and "不共用主程式:設了 LUMOS_TEST_SHARED_BUILD=0" in r.stdout, (seen, r.stdout[-300:]))
        r, seen = _sb_runner_run(runner, marks, "--list")
        check("S5 只列名字:不印", r.returncode == 0 and seen == [] and r.stdout.count("t_zzsb_") == 24 and quiet not in r.stdout, r.stdout[-300:])
        for name, kw in (("沒有那支檔", {"share": False}), ("不是工具鏈本體", {"body": False})):
            other, run2, marks2 = _sb_runner_box(**kw)
            try:
                r, seen = _sb_runner_run(run2, marks2, "--serial")
                check(f"S5 {name}:不共用、不印", r.returncode == 0 and seen == ["direct"] * 24 and quiet not in r.stdout, (r.returncode, seen, r.stdout[-300:]))
            finally:
                _sh.rmtree(other, ignore_errors=True)
    finally:
        _sh.rmtree(box, ignore_errors=True)


def t_shared_build_only_inside_run():
    """[S6] 測試的共用只活在一輪測試裡:掛鉤、流程檔、主程式都不碰它(唯讀查詢的啟動檔另外借用編與認的函式,不靠這個環境變數);外面繼承來、指向別輪共用檔的環境變數不會留著。
    翻紅釘:掛鉤裡設了環境變數 → 第一條紅;執行器不清繼承值 → 帶 -k 那條紅。"""
    import shutil as _sh
    b = _SbBox()
    repo = Path(GRAPHCTL).resolve().parent.parent
    files = [f for d in ("scripts/hooks", ".github/workflows") for f in sorted((repo / d).rglob("*")) if f.is_file() and "__pycache__" not in f.parts]
    check("★前置★ 掃得到掛鉤、流程檔", len(files) > 10, len(files))
    hits = []
    for f in [*files, repo / "scripts" / "lumos"]:
        text = f.read_text(encoding="utf-8", errors="replace")
        hits += [(f.name, w) for w in ("PYTHONUSERBASE", "usercustomize", "shared_build") if text.count(w) != (1 if (f.name, w) == ("lumos", "shared_build") else 0)]
    check("S6 沒有一處設定或載入(主程式只有簽章清單那一行)", not hits, hits)
    box, runner, marks = _sb_runner_box()
    try:
        stale = Path(tempfile.mkdtemp(prefix="gctl-run-zzold-")) / b.where.name
        _sh.copytree(b.where, stale)
        _, seen = _sb_runner_run(runner, marks, "--serial", PYTHONUSERBASE=str(stale))
        used = (marks / "t_zzsb_00").read_text(encoding="utf-8").split("|")
        check("S6 開共用:換成這一輪的", seen == ["shared"] * 24 and used[1].startswith(used[2]) and used[1] != str(stale), used)
        _, seen = _sb_runner_run(runner, marks, "-k", "t_zzsb_0", PYTHONUSERBASE=str(stale))
        used = (marks / "t_zzsb_00").read_text(encoding="utf-8").split("|")
        check("S6 不開共用:別輪的拿掉", seen == ["direct"] * 10 and used[1] == "", (seen, used))
        _, seen = _sb_runner_run(runner, marks, "-k", "t_zzsb_0", PYTHONUSERBASE="/zz/mine")
        used = (marks / "t_zzsb_00").read_text(encoding="utf-8").split("|")
        check("S6 使用者自己設的不動", used[1] == "/zz/mine", used)
        _sh.rmtree(stale.parent, ignore_errors=True)
    finally:
        _sh.rmtree(box, ignore_errors=True)
        _sh.rmtree(b.dir, ignore_errors=True)


# ── 真的主程式 ──
# 整套測試開共用之後,各支測試開的主程式幾乎都走共用那條路。下面幾支把環境清掉、從原始檔啟動,守住使用者實際走的那條。

_SB_CALLER = """import sys
callers = []
def note(event, args):
    if event == "exec" and args[0].co_filename in sys.orig_argv:
        try: callers.append(sys._getframe(1).f_code.co_name)
        except ValueError: callers.append("python")
sys.addaudithook(note)
"""


def _sb_real(env, *args, vault=None, prog=None, probe=False):
    """跑真的主程式 → (離開碼, 標準輸出, 標準錯誤);probe 改回 (這次有沒有走共用, 標準輸出):-i 讓 Python 跑完主程式再回答一句。
    看主程式開始跑的那一刻是誰叫的:直接執行時上面沒有 Python 程式,共用時是替身。"""
    if probe:
        watch = Path(tempfile.mkdtemp(prefix="gctl-sbwatch-"))
        (watch / "sitecustomize.py").write_text(_SB_CALLER, encoding="utf-8")
        env = dict(env, PYTHONPATH=str(watch))
    cmd = [_SB_PY, *(["-i"] if probe else []), str(prog or GRAPHCTL), *(["--vault", str(vault)] if vault else []), *args]
    ask = "import sitecustomize; print('USED', sitecustomize.callers == ['_run_module_as_main'])\n"
    r = _sb_sp.run(cmd, capture_output=True, text=True, env=env, input=ask if probe else "", timeout=120, check=False)
    return ("USED True" in r.stdout, r.stdout) if probe else (r.returncode, r.stdout, r.stderr)


def t_shared_build_real_program_reads_from_source():
    """[S9] 不用共用、從原始檔啟動真的主程式:查得到筆記、檢查筆記講得出缺什麼、打錯指令照樣擋。
    翻紅釘:環境沒清掉共用 → 前置紅;主程式直接啟動就壞 → 全部紅。"""
    _sb_guard()
    v, env = mkvault(), _sb_env()
    write(v, "Systems/甲.md", "type: system\nstatus: doing\nsummary: |-\n  KEY:zzsource 找得到這句\ntags:\n  - type/system")
    write(v, "Systems/乙.md", "type: system\nstatus: doing")
    used, out = _sb_real(env, "hook-api", probe=True)
    check("★前置★ 這個環境真的從原始檔啟動", not used and "LUMOS-HOOK-API:" in out and "USED False" in out, out)
    rc, out, err = _sb_real(env, "search", "zzsource", vault=v)
    check("S9 查得到筆記", rc == 0 and "甲" in out, (rc, out[-300:], err[-300:]))
    rc, out, err = _sb_real(env, "lint", "乙", vault=v)
    check("S9 檢查一篇沒有摘要的筆記:離開碼 1、講得出缺什麼", rc == 1 and "沒有摘要區塊" in out, (rc, out[-300:], err[-300:]))
    rc, out, err = _sb_real(env, "zz-no-such-command")
    check("S9 打錯指令:離開碼 2、講得出是哪個", rc == 2 and "zz-no-such-command" in out + err, (rc, out[-300:], err[-300:]))


def t_shared_build_real_program_writes_from_source():
    """[S9] 不用共用、從原始檔啟動真的主程式:寫得進筆記,而且只改該改的那一欄。"""
    _sb_guard()
    v, env = mkvault(), _sb_env()
    note = write(v, "Systems/甲.md", "type: system\nstatus: doing\ntags:\n  - type/system\n  - status/doing", "# 甲\n內文不動\n")
    used, out = _sb_real(env, "hook-api", probe=True)
    check("★前置★ 這個環境真的從原始檔啟動", not used and "USED False" in out, out)
    rc, out, err = _sb_real(env, "set", "甲", "status", "done", vault=v)
    text = read(note)
    check("S9 改得到狀態", rc == 0 and "\nstatus: done\n" in text and "status: doing" not in text, (rc, text, out[-300:], err[-300:]))
    check("S9 內文與別的欄位不動", text.endswith("# 甲\n內文不動\n") and "type: system" in text and "type/system" in text, text)


def t_shared_build_real_program_same_both_ways():
    """[S1][S2] 真的主程式:共用與從原始檔啟動的結果逐字相同;放在別的資料夾、改過一個字的複本跑到改過的那份。
    翻紅釘:共用那邊拿到別的程式 → 逐字相同紅;不比內容 → 「改過的複本」紅。"""
    import re as _re
    import shutil as _sh
    _sb_guard()
    d, env, v = Path(tempfile.mkdtemp(prefix="gctl-sbreal-")), _sb_env(), mkvault()
    try:
        r = _sb_sp.run([_SB_PY, str(Path(GRAPHCTL).resolve().parent / "shared_build.py"), str(d), GRAPHCTL], capture_output=True, text=True, env=env, timeout=150, check=False)
        check("★前置★ 真的主程式編得出共用檔", r.returncode == 0, r.stderr[-300:])
        on = dict(env, PYTHONUSERBASE=str(next(d.glob("shared-*"))))
        write(v, "Systems/甲.md", "type: system\nstatus: doing\nsummary: |-\n  KEY:zzsource 找得到這句\ntags:\n  - type/system")
        used, out = _sb_real(on, "hook-api", probe=True)
        check("★前置★ 共用那邊真的用到共用檔", used, out)
        for args, vault in ((("--help",), None), (("hook-api",), None), (("lint", "甲"), v), (("show", "甲"), v), (("zz-no-such-command",), None)):
            a, b = _sb_real(env, *args, vault=vault), _sb_real(on, *args, vault=vault)
            check(f"S1 真的主程式 {args[0]}:兩邊逐字相同", a == b and (a[1] or a[2]), (a, b))
        src = Path(GRAPHCTL).read_text(encoding="utf-8")
        changed, n = _re.subn(r"LUMOS-HOOK-API: ", "LUMOS-HOOK-ZZZ: ", src)
        other = d / "other" / "lumos"
        other.parent.mkdir()
        other.write_text(changed, encoding="utf-8")
        check("★前置★ 複本真的改到、大小不變", n >= 1 and other.stat().st_size == Path(GRAPHCTL).stat().st_size, n)
        used, out = _sb_real(on, "hook-api", prog=other, probe=True)
        check("S2 別的資料夾裡改過的複本 → 跑到改過的那份", not used and "LUMOS-HOOK-ZZZ:" in out, out)
    finally:
        _sh.rmtree(d, ignore_errors=True)
