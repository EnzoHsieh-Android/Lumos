# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_query_launch:唯讀查詢改用編好的主程式(scripts/query_launch.py)與安裝的新入口。由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 條款與預期值在圖譜 Projects/唯讀查詢讀編好的主程式_計劃。多數測試用假的小程式當主程式(編一次不到 0.1 秒),要真的主程式的只編一次、每個案例分岔出去跑。
# _SB_PY、_sb_env 在 test_shared_build.py。
# ruff: noqa: F821
import contextlib as _ql_ctx
import json as _ql_json
import os as _ql_os
import shutil as _ql_sh
import signal as _ql_signal
import stat as _ql_stat
import subprocess as _ql_sp

_QL_PROG = '''import os, sys
print("開始", "@TAG@", flush=True)
def go(k):
    if k == "err": raise ValueError("壞了")
    if k == "chain":
        try: go("err")
        except ValueError as e: raise KeyError(1) from e
    if k == "exit": sys.exit("說一句")
    if k == "two": sys.exit(2)
    if k == "intr":
        import signal, time
        os.kill(os.getpid(), signal.SIGINT); time.sleep(9)
    if k == "bg":
        import signal
        os.kill(os.getpid(), signal.SIGINT); print("還在跑")
    if k == "deep":
        seen = []
        def down(): seen.append(1); down()
        try: down()
        except RecursionError: print(len(seen))
    if k == "env": print(sorted(globals()), sys.path, __file__, sys.argv, sorted(sys.modules), __spec__, type(__loader__), globals().get("__cached__"), sys.flags)
go(sys.argv[-1])
'''
# 每支 Python 啟動時先跑這段:原檔被編譯記 c、編好的那份被打開來讀記 r;QL_PRE 是這個案例要先做的事
_QL_WATCH = '''import os, sys
def _note(what, log=os.environ["QL_LOG"], op=os.open, wr=os.write, cl=os.close):
    fd = op(log, os.O_WRONLY | os.O_APPEND); wr(fd, what); cl(fd)
def _watch(ev, args, main=os.environ["QL_MAIN"]):
    if ev == "compile" and args[1] == main: _note(b"c")
    if ev == "open" and str(args[0]).endswith("/code") and args[1] == "r": _note(b"r")
sys.addaudithook(_watch)
exec(os.environ.get("QL_PRE", ""))
'''


def _ql_guard():
    _need_src("scripts/shared_build.py")
    if sys.platform == "win32" or sys.version_info < (3, 14):
        raise _SrcOnly("Windows 與 3.14 以下不用編好的那份,這段沒驗到")


class _QlBox:
    """一個家目錄、一支假的主程式(旁邊放真的啟動檔與共用模組)、一支裝好的入口。"""

    def __init__(self, main=None):
        _ql_guard()
        self.dir = Path(tempfile.mkdtemp(prefix="gctl-qlaunch-")).resolve()
        self.home = self.dir / "home"
        self.work = self.dir / "work"
        self.log = self.dir / "log"
        self.build = self.home / ".cache" / "lumos" / "build"
        self.entry = self.home / ".local" / "share" / "lumos" / "entry.py"
        for d in (self.home, self.work, self.entry.parent):
            d.mkdir(parents=True)
        self.log.touch()
        self.src = Path(GRAPHCTL).resolve().parent
        self.mod = _load_sibling("query_launch")
        site_dir = _ql_sp.run([_SB_PY, "-c", "import site; print(site.getusersitepackages())"], capture_output=True, text=True,
                              env=dict(_sb_env(), PYTHONUSERBASE=str(self.dir / "user")), check=True).stdout.strip()
        Path(site_dir).mkdir(parents=True)
        (Path(site_dir) / "usercustomize.py").write_text(_QL_WATCH, encoding="utf-8")
        self.use(main or self.tool("工具"))

    def tool(self, name, tag="A"):
        d = self.dir / name / "scripts"
        d.mkdir(parents=True)
        for n in ("query_launch.py", "shared_build.py"):
            _ql_sh.copy(self.src / n, d / n)
        (d / "lumos").write_text(_QL_PROG.replace("@TAG@", tag), encoding="utf-8")
        return d / "lumos"

    def use(self, main):
        self.main = Path(main)
        self.entry.write_bytes(self.mod.entry_bytes(str(main)))
        self.entry.chmod(0o755)

    def run(self, prog, *args, flags=(), pre="", cwd=None, before=None, timeout=60, watch=True, **env):
        e = dict(_sb_env(), HOME=str(self.home), **env)
        if watch:
            e.update(PYTHONUSERBASE=str(self.dir / "user"), QL_LOG=str(self.log), QL_MAIN=str(self.main), QL_PRE=pre)

        def child():
            _ql_signal.signal(_ql_signal.SIGINT, _ql_signal.SIG_DFL)      # 背景起的程序(推送前閘的分片就是)會傳下「忽略 Ctrl-C」,先還原
            if before:
                before()
        r = _ql_sp.run([_SB_PY, *flags, str(prog), *args], capture_output=True, env=e, cwd=cwd or self.work, timeout=timeout,
                       check=False, preexec_fn=child, stdin=_ql_sp.DEVNULL)
        return r.returncode, r.stdout.decode(), r.stderr.decode()

    def ask(self, *args, **kw):
        """用入口跑 → (結果, 原檔編了幾次, 編好的那份被打開幾次)。"""
        self.log.write_bytes(b"")
        r = self.run(self.entry, *(args or ("search", "x")), **kw)
        seen = self.log.read_bytes()
        return r, seen.count(b"c"), seen.count(b"r")

    def names(self, head=""):
        return sorted(n for n in _ql_os.listdir(self.build) if n.startswith(head)) if self.build.is_dir() else []

    def code(self):
        [name] = self.names("shared-")
        return self.build / name / "code"

    def close(self):
        for d in (self.build, self.home):
            if d.is_dir() and not d.is_symlink():
                d.chmod(0o700)
        _ql_sh.rmtree(self.dir, ignore_errors=True)


@_ql_ctx.contextmanager
def _ql_box(main=None):
    b = _QlBox(main)
    try:
        yield b
    finally:
        b.close()


def _ql_vault(root, word="獨特詞"):
    """一個最小的專案:兩篇互連的筆記。"""
    k = Path(root) / "docs" / "demo-knowledge" / "Systems"
    k.mkdir(parents=True)
    (k.parent / "MOC").mkdir()
    head = "---\ntype: system\nstatus: active\nupdated: 2026-12-01\nsummary: |-\n  KEY:{}\n---\n"
    (k / "甲.md").write_text(head.format(word) + f"# 甲\n\n{word} 連到 [[Systems/乙]]\n", encoding="utf-8")
    (k / "乙.md").write_text(head.format("另一篇") + "# 乙\n\n連到 [[Systems/甲]]\n", encoding="utf-8")
    return Path(root)


# 載入主程式一次,之後每個案例分岔出去跑,省掉每次約 1 秒的編譯。watch 時記下開程序與寫檔
_QL_DRIVER = '''import json, os, sys, traceback, types
main = sys.argv[1]
with open(main, "rb") as f:
    code = compile(f.read(), main, "exec", dont_inherit=True)
m = types.ModuleType("ql_main"); m.__file__ = main; sys.modules["ql_main"] = m
exec(code, m.__dict__)
for line in sys.stdin:
    q = json.loads(line)
    pid = os.fork()
    if not pid:
        rc = 1
        try:
            os.environ.clear(); os.environ.update(q["env"]); os.chdir(q["cwd"]); os.umask(q["umask"])
            for n, p in ((1, q["out"]), (2, q["err"])):
                os.dup2(os.open(p, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), n)
            fd = os.open(q["ran"], os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            sys.addaudithook(lambda ev, a: os.write(fd, (json.dumps([str(x) for x in a[1]] if isinstance(a[1], (list, tuple)) else [str(a[1])]) + "\\n").encode())
                             if ev in ("subprocess.Popen", "os.posix_spawn", "os.exec") else None)
            sys.argv = [main, *q["args"]]
            rc = m._cli() or 0
        except SystemExit as e:
            rc = e.code if isinstance(e.code, int) else int(e.code is not None)
        except BaseException:
            traceback.print_exc()
        sys.stdout.flush(); sys.stderr.flush(); os._exit(rc)
    print(os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]), flush=True)
'''


class _QlCli:
    def __init__(self, main):
        self.dir = Path(tempfile.mkdtemp(prefix="gctl-qlcli-")).resolve()
        self.p = _ql_sp.Popen([sys.executable, "-c", _QL_DRIVER, str(main)], stdin=_ql_sp.PIPE, stdout=_ql_sp.PIPE, text=True)

    def __call__(self, *args, home, cwd, umask=0o022, **env):
        files = {k: str(self.dir / k) for k in ("out", "err", "ran")}
        e = dict(_sb_env(), HOME=str(home), USERPROFILE=str(home), **env)
        self.p.stdin.write(_ql_json.dumps(dict(files, args=args, cwd=str(cwd), umask=umask, env=e)) + "\n")
        self.p.stdin.flush()
        rc = int(self.p.stdout.readline())
        out, err, ran = (Path(files[k]).read_text(encoding="utf-8", errors="replace") for k in ("out", "err", "ran"))
        return rc, out, err, [_ql_json.loads(x) for x in ran.splitlines()]

    def close(self):
        self.p.stdin.close()
        self.p.wait(timeout=60)
        self.p.stdout.close()
        _ql_sh.rmtree(self.dir, ignore_errors=True)


def _ql_tree(*roots):
    """整棵樹的樣子:每個檔、資料夾、捷徑的權限與內容。"""
    out = {}
    for root in roots:
        for p in sorted(Path(root).rglob("*")):
            s = p.lstat()
            out[str(p)] = (s.st_mode, _ql_os.readlink(p) if p.is_symlink() else p.read_bytes() if p.is_file() else None)
    return out


def t_query_launch_same_output():
    """[S1] 真的主程式:第一次存一份,之後不再編譯原檔;印的字與離開碼都跟跑原檔相同。
    翻紅釘:存好的那份沒被拿來用 → 「沒有編譯原檔」紅。"""
    with _ql_box(GRAPHCTL) as b:
        _ql_vault(b.work)
        for i, args in enumerate((("search", "獨特詞"), ("context", "Systems/甲"), ("decisions", "Systems/甲"))):
            ref = b.run(GRAPHCTL, *args)
            first, second = b.ask(*args), b.ask(*args)
            check(f"S1 {args[0]}:三次結果逐字相同", ref == first[0] == second[0] and ref[0] == 0, (ref, first, second))
            check(f"S1 {args[0]}:只有整組第一次編譯原檔", (first[1], second[1]) == (int(i == 0), 0), (first[1:], second[1:]))
        check("S1 快取資料夾剛好 1 份", len(b.names()) == 1 and "甲" in ref[1] + first[0][1], b.names())


def t_query_launch_only_listed():
    """[S2] 沒列的指令或參數、縮寫、前面有全域參數、碰到審查證據:都直接跑原檔,連快取資料夾都不建。
    翻紅釘:清單比對只看指令名 → 帶沒列參數的幾格紅。"""
    with _ql_box() as b:
        rr = b.work / "governance" / "review-reports"
        rr.mkdir(parents=True)
        for args, cwd in ((("impact", "--file", "x"), None), (("context", "x", "--recommend"), None), (("search", "a", "--jso"), None), (("search", "--jso", "a"), None), (("search", "a", "--", "b"), None),
                          (("--vault", "x", "search", "a"), None), (("zzz",), None), ((), None), (("search", "governance/review-reports/L1/"), None),
                          (("search", "a"), rr), (("search", "a", "--jso=1"), None), (("--help", "x"), None), (("search", "a", "--top", "-1"), None)):
            b.log.write_bytes(b"")
            rc, out, err = b.run(b.entry, *(args or ("-",)), cwd=cwd)
            check(f"S2 {args} {cwd and cwd.name}:原檔跑一次、沒碰快取", (rc, out.count("開始"), b.log.read_bytes()) == (0, 1, b"c") and not b.build.exists(), (rc, out, err))
        py = ["-O", "-X", "utf8"]
        ref, got = (b.run(prog, "zzz", "env", flags=py, watch=False) for prog in (b.main, b.entry))
        check("S2 改跑原檔時 Python 自己的參數照帶", ref == got and "optimize=1" in ref[1], (ref, got))
        for args in (("--help",), ("-h",), ("search", "a", "--top=3", "-h"), ("map", "a", "--depth", "1")):
            b.ask(*args)
            check(f"S2 {args}:列了的用得到編好的", b.ask(*args)[1:] == (0, 1), args)


def t_query_launch_listed_are_read_only():
    """[S3] 清單上每個指令乘每個參數:一般工作區不寫檔、不開程序;瘦身過的工作區只多問 git。context、show 只多寫用量那一行。
    翻紅釘:把會寫檔的指令放進清單 → 前後比對那格紅。"""
    with _ql_box() as b:
        value = {"--path": "Systems", "--top": "3", "--match": "甲", "--days": "5", "--depth": "1"}
        base = {"search": ["獨特詞"], "context": ["Systems/甲"], "show": ["Systems/甲"], "links": ["Systems/甲"], "backlinks": ["Systems/甲"], "map": ["Systems/甲"],
                "decisions": ["Systems/甲"], "contracts": ["Systems/甲"]}
        base["stale --candidate"] = ["--match", "甲"]
        cases = [["--help"], ["-h"]]
        for cmd, opts in b.mod.LISTED.items():
            cases += [[cmd, *base.get(cmd, [])], [cmd, "--help"]] + [[cmd, *base.get(cmd, []), o, *([value[o]] if o in value else []), *base.get(f"{cmd} {o}", [])] for o in opts]
        check("★前置★ 清單讀得到", len(cases) > 30, cases)
        cli = _QlCli(GRAPHCTL)
        try:
            for kind in ("一般", "瘦身"):
                root = _ql_vault(b.dir / kind)
                (root / "governance" / "review-reports" / "L1").mkdir(parents=True)
                (root / "governance" / "review-reports" / "L1" / "r1.md").write_text("證據\n", encoding="utf-8")
                for a in (["init", "-q"], ["add", "."], ["commit", "-qm", "x"]):
                    _ql_sp.run(["git", "-C", str(root), *a], check=True, capture_output=True)
                if kind == "瘦身":
                    _ql_sp.run(["git", "-C", str(root), "sparse-checkout", "set", "--no-cone", "/*", "!/governance/review-reports/*/"], check=True, capture_output=True)
                    check("★前置★ 證據真的不在磁碟上", not (root / "governance" / "review-reports" / "L1").exists())
                usage = str(root / "docs" / ".usage-local.jsonl")
                asked = 0
                for args in cases:
                    before = _ql_tree(root, b.home)
                    rc, out, err, ran = cli(*args, home=b.home, cwd=root)
                    after = _ql_tree(root, b.home)
                    changed = {k for k in before.keys() | after.keys() if before.get(k) != after.get(k)}
                    want = {usage} if args[0] in ("context", "show") and "--help" not in args else set()
                    lines = len((after.get(usage) or (0, b""))[1].splitlines()) - len((before.get(usage) or (0, b""))[1].splitlines())
                    check(f"S3 {kind} {args}:跑得過,只寫准寫的那一行", rc == 0 and out and changed == want and lines == len(want), (rc, err[-300:], changed, lines))
                    git = [r for r in ran if Path(r[0]).name == "git"]
                    asked += len(git)
                    check(f"S3 {kind} {args}:沒開不該開的程序", git == ran and (kind == "瘦身" or not ran), ran)
                check(f"★前置★ {kind}:問 git 的情形符合預期", bool(asked) == (kind == "瘦身"), asked)
        finally:
            cli.close()


def t_query_launch_follows_main():
    """[S4] 原檔換了內容(大小、修改時間都不變)或切了分支,下一次就跑新的那份。
    翻紅釘:改用大小加時間認版本 → 第二格紅。"""
    with _ql_box() as b:
        text = b.main.read_text(encoding="utf-8")
        tag = lambda: b.ask()[0][1].split()[1]
        first, s = tag(), b.main.stat()
        b.main.write_text(text.replace('"A"', '"B"'), encoding="utf-8")
        _ql_os.utime(b.main, ns=(s.st_atime_ns, s.st_mtime_ns))
        check("★前置★ 大小與時間都沒變", (b.main.stat().st_size, b.main.stat().st_mtime_ns) == (s.st_size, s.st_mtime_ns))
        got = [first, tag()]
        git = lambda *a: _ql_sp.run(["git", "-C", str(b.main.parent), *a], check=True, capture_output=True)
        git("init", "-q"); git("add", "."); git("commit", "-qm", "b"); git("branch", "old"); git("checkout", "-qb", "new")
        b.main.write_text(text.replace('"A"', '"C"'), encoding="utf-8")
        git("commit", "-qam", "c")
        got.append(tag())
        git("checkout", "-q", "old")
        got.append(tag())
        check("S4 依序跑到當下那份", got == ["A", "B", "C", "B"], got)


def t_query_launch_keeps_warnings():
    """[S1] 主程式一編就有警告時不用編好的,警告照印;先在不顯示警告的設定下跑過也一樣。
    翻紅釘:編的時候照使用者的設定濾掉警告 → 存了一份、之後看不到警告,紅。"""
    with _ql_box() as b:
        with b.main.open("a", encoding="utf-8") as f:
            f.write("\nif 'a' is 'b': pass\n")
        ref = b.run(b.main, "search", "x")
        quiet = b.ask(PYTHONWARNINGS="ignore")
        got = b.ask()
        check("S1 有編譯警告:沒存、警告照印", "SyntaxWarning" in ref[2] and got[0] == ref and quiet[0][:2] == ref[:2] and not b.names("shared-"), (ref, quiet, got, b.names()))


def t_query_launch_two_workspaces():
    """[S5] 兩個工作區共用一個快取:MAIN 指誰就跑誰;內容相同時追蹤印各自的路徑;直接執行工作區那支不碰快取。
    翻紅釘:讀回來不換檔名 → 追蹤路徑那格紅。"""
    with _ql_box() as b:
        two = [b.tool("甲區", "甲"), b.tool("乙區", "乙")]
        got = []
        for m in (*two, *two):
            b.use(m)
            got.append(b.ask()[0][1].split()[1])
        check("S5 指到哪支就跑哪支", got == ["甲", "乙", "甲", "乙"], got)
        two[1].write_bytes(two[0].read_bytes())
        for m, other in (two, two[::-1]):
            b.use(m)
            (rc, _out, err), compiled, _r = b.ask("search", "err")
            check("S5 內容相同:共用一份,追蹤裡是自己的路徑", rc == 1 and str(m) in err and str(other) not in err and compiled == 0, (compiled, err))
        before = _ql_tree(b.home)
        check("S5 直接執行不碰快取", b.run(two[0], "search", "x")[0] == 0 and _ql_tree(b.home) == before)


def t_query_launch_rejects_bad_build():
    """[S6] 編好的那份壞了、被換掉、別人能寫:不用它、不卡住,這次就換成好的,下一次用得到。上層資料夾不可信就整個不碰。
    翻紅釘:不驗編譯結果的指紋 → 改一個位元、別版內容紅;先開檔再看屬性 → 管線那格逾時。"""
    with _ql_box() as b:
        good, _c, _r = b.ask()
        code = b.code()
        blob, box = code.read_bytes(), code.parent
        other = b.tool("別版", "Z")
        b.use(other)
        b.ask()
        [other_blob] = [(b.build / n / "code").read_bytes() for n in b.names() if n != box.name]
        _ql_sh.rmtree(b.build / next(n for n in b.names() if n != box.name))
        b.use(b.dir / "工具" / "scripts" / "lumos")
        away = b.dir / "away"

        def swap(make):
            code.unlink()
            make()

        def big():
            with open(code, "wb") as f:
                f.truncate((64 << 20) + 1)

        def linked_box():
            _ql_sh.move(box, away)
            box.symlink_to(away)

        (b.dir / "blob").write_bytes(blob)
        for name, harm, opened in (
                ("不見", code.unlink, 0), ("0 位元組", lambda: code.write_bytes(b""), 1), ("截到一半", lambda: code.write_bytes(blob[:len(blob) // 2]), 1),
                ("改 1 個位元", lambda: code.write_bytes(blob[:60] + bytes([blob[60] ^ 1]) + blob[61:]), 1), ("別版的內容", lambda: code.write_bytes(other_blob), 1),
                ("捷徑", lambda: swap(lambda: code.symlink_to(b.dir / "blob")), 0), ("管線", lambda: swap(lambda: _ql_os.mkfifo(code)), 0),
                ("資料夾", lambda: swap(code.mkdir), 0), ("別人能寫", lambda: code.chmod(0o666), 0), ("太大", big, 0),
                ("資料夾別人能寫", lambda: box.chmod(0o777), 0), ("資料夾是捷徑", linked_box, 0)):
            harm()
            got = b.ask(timeout=20)
            check(f"S6 {name}:結果對、重新編、沒打開不該開的", got == (good, 1, opened), got)
            check(f"S6 {name}:已換成好的,下一次用得到", b.ask(timeout=20) == (good, 0, 1) and code.read_bytes() == blob and not code.is_symlink(), b.names())
        check("S6 捷徑指到的地方沒被動", (b.dir / "blob").read_bytes() == blob and _ql_os.listdir(away) == ["code"], _ql_os.listdir(away))
        got = b.ask(pre="import os\nos.getuid = lambda: 1")
        check("S6 不是自己的檔:跑原檔", got == (good, 1, 0), got)
        real = code.parent
        real.rename(b.build / f"shared-{b.main.stat().st_size}-名字缺一段")
        check("S6 名字怪的資料夾:重新編一份,下一次用得到", [b.ask(), b.ask()] == [(good, 1, 0), (good, 0, 1)], b.names())
        _ql_sh.rmtree(b.build)
        got = b.ask(pre="import os\nreal = os.listdir\nos.listdir = lambda p: real(p) + ['tmp-gone', 'shared-1-gone-gone']")
        check("S6 列出來之後才被別的程序刪掉的:照存,下一次用得到", got == (good, 1, 0) and b.ask() == (good, 0, 1), (got, b.names()))
        _ql_sh.rmtree(b.build.parent)
        away2 = b.dir / "away2"
        away2.mkdir()
        b.build.parent.symlink_to(away2)
        check("S6 ~/.cache/lumos 是捷徑:跑原檔、不寫東西", [b.ask(), b.ask()] == [(good, 1, 0)] * 2 and not list(away2.iterdir()), list(away2.iterdir()))


def t_query_launch_cannot_save():
    """[S7] 存不進去時查詢照常;不留半份與暫存。權限遮罩很寬或很窄,存的檔都是 0600、下一次用得到。
    翻紅釘:存檔失敗往外丟又沒刪暫存 → 寫到一半那格紅;不收權限 → 0277 那格紅。"""
    import resource
    if _ql_os.getuid() == 0:
        raise _SrcOnly("管理者帳號什麼都能寫,這段沒驗到")
    with _ql_box() as b:
        good = b.run(b.main, "search", "x")
        b.build.mkdir(parents=True)
        b.build.chmod(0o500)
        check("S7 快取資料夾不能寫", b.ask() == (good, 1, 0) and not b.names(), b.names())
        b.build.chmod(0o700)
        limit = lambda: resource.setrlimit(resource.RLIMIT_FSIZE, (300, 300))
        check("S7 寫到一半沒空間:照常、不留暫存", b.ask(before=limit) == (good, 1, 0) and not b.names("tmp-"), b.names())
        got = b.ask(pre="import os\ndef stop(*a): raise KeyboardInterrupt\nos.replace = stop")
        check("S7 存到一半按 Ctrl-C:結束、不留暫存", got[0][0] == -_ql_signal.SIGINT and "開始" not in got[0][1] and not b.names("tmp-"), (got, b.names()))
        for mask in (0o000, 0o002, 0o077, 0o277):
            _ql_sh.rmtree(b.home / ".cache")
            first = b.ask(before=lambda m=mask: _ql_os.umask(m))
            check(f"S7 遮罩 {mask:03o}:權限 0600、下一次用得到", first == (good, 1, 0) and _ql_stat.S_IMODE(b.code().stat().st_mode) == 0o600 and b.ask() == (good, 0, 1), (first, b.names()))
            dirs = [b.code().parent, b.build, b.build.parent, b.build.parent.parent]
            check(f"S7 遮罩 {mask:03o}:建的資料夾只有自己進得去", {_ql_stat.S_IMODE(d.stat().st_mode) for d in dirs} == {0o700}, [oct(d.stat().st_mode) for d in dirs])
        real, b.home = b.home, b.dir / "沒有這個家"
        got = b.run(b.entry, "search", "x")
        check("S7 家目錄不存在:照常、不建它", got == good and not b.home.exists(), got)
        (b.work / "rel").mkdir()
        b.home = Path("rel")
        got = b.run(b.entry, "search", "x")
        check("S7 家目錄是相對路徑:照常、不在目前的專案裡放或讀編好的", got == good and not list((b.work / "rel").iterdir()), got)
        b.home = real


def t_query_launch_concurrent():
    """[S8] 8 個程序同時第一次查詢都成功、只留一份;只留最新 3 份,剛存的一定在;一天前的暫存清掉、剛剛的不動。
    翻紅釘:清舊時不排除剛存的 → 時鐘倒退那格紅;暫存不看時間就清 → 剛剛的那格紅。"""
    with _ql_box() as b:
        e = dict(_sb_env(), HOME=str(b.home))
        ps = [_ql_sp.Popen([_SB_PY, str(b.entry), "search", "x"], env=e, cwd=b.work, stdout=_ql_sp.PIPE, stderr=_ql_sp.PIPE) for _ in range(8)]
        outs = {(*p.communicate(timeout=120), p.returncode) for p in ps}
        check("S8 8 份輸出相同、只留一份", outs == {("開始 A\n".encode(), b"", 0)} and len(b.names()) == 1 and b.names("shared-"), (outs, b.names()))
        text, made = b.main.read_text(encoding="utf-8"), []
        for tag in "BCDEF":
            before = set(b.names())
            b.main.write_text(text.replace('"A"', f'"{tag}"'), encoding="utf-8")
            b.ask()
            made += set(b.names()) - before
        check("S8 剩下的剛好是最後 3 個版本", len(made) == 5 and b.names() == sorted(made[-3:]), (made, b.names()))
        _ql_sh.rmtree(b.build)
        b.build.mkdir()
        for n, age in (("shared-1-a-a", -3600), ("shared-1-b-b", -3601), ("shared-1-c-c", -3602), ("tmp-old", 2 * 86400), ("tmp-new", 5)):
            (b.build / n).mkdir() if n.startswith("s") else (b.build / n).touch()
            when = time.time() - age
            _ql_os.utime(b.build / n, (when, when))
        b.ask()
        days = time.time() - 3 * 86400
        for n in b.names("shared-1-"):
            _ql_os.utime(b.build / n, (days, days))
        b.main.write_text(text.replace('"A"', '"G"'), encoding="utf-8")
        _ql_sh.rmtree(b.build / b.names("shared-1-")[0])
        kept = b.names("shared-")
        b.ask()
        check("S8 三天前編好的那份,份數沒滿就留著", len(kept) == 2 and set(kept) < set(b.names("shared-")), (kept, b.names()))
        b.main.write_text(text.replace('"A"', '"F"'), encoding="utf-8")
        check("S8 時鐘倒退:剛存的還在、共 3 份", b.ask()[1:] == (0, 1) and len(b.names("shared-")) == 3, b.names())
        check("S8 舊暫存清掉、新的不動", b.names("tmp-") == ["tmp-new"], b.names("tmp-"))


def t_query_launch_broken_falls_back():
    """[S9] 啟動檔或共用模組怎麼壞,入口都改跑原檔,主程式剛好跑一次。
    翻紅釘:入口不接例外 → 整排紅;擺環境出錯當成主程式開始了 → Runpy 那格紅。"""
    with _ql_box() as b:
        launch, shared = (b.main.with_name(n) for n in ("query_launch.py", "shared_build.py"))
        reached = b.dir / "換掉的那支真的被叫到"
        late = f"\nRunpy._run_module_as_main = lambda *a: open({str(reached)!r}, 'w').close() or 1/0\n"
        ok = b.run(b.main, "search", "x")
        b.ask()
        for name, f, text in (("不見", launch, None), ("語法錯", launch, "((("), ("沒權限", launch, ""), ("載入時丟例外", launch, "1/0"), ("回 3", launch, "def prepare(main): return 3"),
                              ("沒有 prepare", launch, "x = 1"), ("共用模組丟例外", shared, "1/0"),
                              ("擺環境時丟例外", shared, shared.read_text(encoding="utf-8") + late)):
            if name == "沒權限" and _ql_os.getuid() == 0:
                continue
            old = f.read_bytes()
            f.unlink() if text is None else f.write_text(text, encoding="utf-8")
            if name == "沒權限":
                f.chmod(0)
            got = b.ask()
            check(f"S9 {name}:改跑原檔、只跑一次", got[0] == ok and ok[1].count("開始") == 1 and got[1] == 1, got)
            if f.exists():
                f.unlink()
            f.write_bytes(old)
        check("★前置★ 擺環境那格的例外真的在交棒時丟出,不是載入就失敗", reached.exists())
        check("★前置★ 還原後又用得到編好的", b.ask() == (ok, 0, 1))


def t_query_launch_errors_once():
    """[S10] 查詢自己丟例外、非 0 結束、收到 Ctrl-C:主程式只跑一次,離開碼、追蹤、訊號都跟跑原檔相同。
    deep 比的是往下呼叫幾層才撞上限:入口多墊的那幾層要補回來。
    翻紅釘:追蹤沒去掉入口那幾層 → 丟例外的幾格紅;主程式的例外也改跑原檔 → 開始變 2 行;上限沒補 → deep 紅;準備階段裝回 Ctrl-C 的處理 → 放背景跑那格紅。"""
    with _ql_box() as b:
        b.ask()
        for kind, rc in (("err", 1), ("chain", 1), ("exit", 1), ("two", 2), ("intr", -_ql_signal.SIGINT), ("deep", 0)):
            ref = b.run(b.main, "search", kind)
            _ql_sh.rmtree(b.build)
            first, second = b.ask("search", kind), b.ask("search", kind)
            check(f"S10 {kind}:剛編好與讀編好的都逐字相同", ref == first[0] == second[0] and ref[0] == rc and second[1:] == (0, 1), (ref, first, second))
            check(f"S10 {kind}:只跑一次", second[0][1].count("開始") == 1, second)
        ignore = lambda: _ql_signal.signal(_ql_signal.SIGINT, _ql_signal.SIG_IGN)
        ref = b.run(b.main, "search", "bg", before=ignore)
        _ql_sh.rmtree(b.build)
        first, second = b.ask("search", "bg", before=ignore), b.ask("search", "bg", before=ignore)
        check("S10 放背景跑(忽略 Ctrl-C):剛編好與讀編好的都跟跑原檔一樣照常跑完", ref[0] == 0 and "還在跑" in ref[1] and first == (ref, 1, 0) and second == (ref, 0, 1), (ref, first, second))


def t_query_launch_interrupt_before_run():
    """[S11] 準備階段收到 Ctrl-C:就此結束,不跑主程式。
    翻紅釘:入口連 Ctrl-C 都接起來改跑原檔 → 紅。"""
    with _ql_box() as b:
        pre = "sys.addaudithook(lambda ev, a, m=os.environ['QL_MAIN'], k=os.kill, p=os.getpid(): k(p, 2) if ev == 'open' and a[0] == m else None)"
        got = b.ask(pre=pre)
        check("S11 被 SIGINT 結束、主程式沒跑", got[0][0] == -_ql_signal.SIGINT and got[0][1] == "" and got[1] == 0 and "query_launch.py" in got[0][2], got)
        shared = b.main.with_name("shared_build.py")
        with shared.open("a", encoding="utf-8") as f:
            f.write("\ndef stop(*a): raise KeyboardInterrupt('交棒時')\nRunpy._run_module_as_main = stop\n")
        got = b.ask()[0]
        check("S11 交棒那一刻收到:照樣結束、追蹤印得出來", got[:2] == (-_ql_signal.SIGINT, "") and "Error in sys.excepthook" not in got[2] and "in stop" in got[2], got)


def t_query_launch_same_environment():
    """[S12] 主程式看到的自己(檔名、參數、搜尋路徑、全域名稱、已載入的模組)跟直接執行相同,剛編好與讀編好的都是。
    翻紅釘:準備時多載入的模組沒拿掉 → 剛編好那次紅;-P 沒先放空格 → 帶 -P 紅。"""
    with _ql_box() as b:
        for name, flags, env in (("一般", [], {}), ("-P", ["-P"], {}), ("PYTHONSAFEPATH", [], {"PYTHONSAFEPATH": "1"}), ("-O", ["-O"], {}), ("-X utf8", ["-X", "utf8"], {})):
            ref = b.run(b.main, "search", "env", flags=flags, watch=False, **env)
            before = b.names()
            first, second = (b.run(b.entry, "search", "env", flags=flags, watch=False, **env) for _ in range(2))
            check(f"S12 {name}:剛編好的相同", ref == first and ref[0] == 0, (ref, first))
            check(f"S12 {name}:讀編好的相同", ref == second and b.names(), (ref, second))
            check(f"★前置★ {name}:一般與 -O 是第一次編", (b.names() != before) == (name in ("一般", "-O")), (before, b.names()))


def _ql_hooks():
    d = Path(GRAPHCTL).resolve().parent / "hooks" / "claude"
    return [f for f in sorted(d.glob("*.py")) if "def _trusted_lumos" in f.read_text(encoding="utf-8")]


def _ql_listed_calls(text, listed):
    """程式文字裡把清單上的查詢當成 lumos 子指令的地方。"""
    import ast
    try:
        tree = ast.parse(text)
    except SyntaxError:         # shell 掛鉤
        tree = None
    if tree:
        hits = []
        for n in ast.walk(tree):
            words = [e.value if isinstance(e, ast.Constant) else None for e in n.elts] if isinstance(n, (ast.List, ast.Tuple)) else []
            if words and words[0] in (None, "lumos", "python3"):      # 第一個字是 git、obsidian 的是在叫別的程式
                hits += [b for a, b in zip(words, words[1:]) if a in (None, "lumos") and b in listed]
        return hits
    return [ln for ln in text.splitlines() if not ln.lstrip().startswith("#") and re.search(r"(?i)lumos[\"'}\]@)]*\s+(" + "|".join(listed) + r")\b", ln) and "echo" not in ln]


def t_query_launch_hooks_bypass():
    """[S13] 掛鉤找到新入口時拿原檔、用同一套規則再驗;空檔與壞掉的入口不採用。掛鉤檔複製失敗時捷徑還指到原檔。掛鉤不叫清單上的查詢。
    翻紅釘:回傳入口自己 → 第一格紅;不驗原檔 → 0666 那格紅。"""
    import importlib.util as iu
    with _ql_box() as b:
        hooks = _ql_hooks()
        check("★前置★ 六支掛鉤會找 lumos", len(hooks) == 6, hooks)
        bodies = {re.search(r"def _trusted_lumos\(\):.*?\n    return None\n", f.read_text(encoding="utf-8"), re.S).group(0) for f in hooks}
        check("S13 六份找法逐字相同", len(bodies) == 1, len(bodies))
        bind = b.home / ".local" / "bin"
        bind.mkdir()
        (bind / "lumos").symlink_to(b.entry)
        real, old = b.entry.read_bytes(), dict(_ql_os.environ)
        try:
            _ql_os.environ.pop("LUMOS_HOME", None)
            _ql_os.environ.update(PATH=f"{bind}:/usr/bin:/bin", HOME=str(b.home))
            for f in hooks:
                spec = iu.spec_from_file_location("ql_" + f.stem.replace("-", "_"), f)
                m = iu.module_from_spec(spec)
                spec.loader.exec_module(m)
                b.main.chmod(0o644)
                check(f"S13 {f.name}:新入口 → 原檔", m._trusted_lumos() == str(b.main), m._trusted_lumos())
                b.main.chmod(0o666)
                check(f"S13 {f.name}:原檔別人能寫 → 不採用", m._trusted_lumos() is None, m._trusted_lumos())
                b.main.chmod(0o644)
                for what, text in (("MAIN 那行壞掉", real.replace(b"MAIN = ", b"MAIN = (")), ("MAIN 不是字", real.replace(b"MAIN = ", b"MAIN = 3 #")), ("MAIN 不是字面值", real.replace(b"MAIN = ", b"MAIN = x() #")),
                                   ("MAIN 指到自己", re.sub(rb"MAIN = .*", lambda _: b"MAIN = " + ascii(str(b.entry)).encode(), real)), ("MAIN 是相對路徑", re.sub(rb"MAIN = .*", b"MAIN = 'x/lumos'", real)), ("空檔", b"")):
                    b.entry.write_bytes(text)
                    check(f"S13 {f.name}:{what} → 不採用", m._trusted_lumos() is None, m._trusted_lumos())
                b.entry.write_bytes(b"#!/usr/bin/env python3\nprint('x')\n")
                check(f"S13 {f.name}:不是入口的照舊回它自己", m._trusted_lumos() == str(bind / "lumos"), m._trusted_lumos())
                b.entry.write_bytes(real)
        finally:
            _ql_os.environ.clear()
            _ql_os.environ.update(old)
        listed = [c for c in b.mod.LISTED if c != "stats"] + ["stats"]
        check("★前置★ 掃得出違規", len(_ql_listed_calls("x = [sys.executable, lumos, 'search', 'a']\ny = ['lumos', 'show', 'a']\nz = ['git', d, 'show']\n", listed)) == 2 and _ql_listed_calls('python3 "$LUMOS" search a\n', listed))
        root = Path(GRAPHCTL).resolve().parent / "hooks"
        files = [f for f in sorted(root.rglob("*")) if f.is_file() and "__pycache__" not in f.parts]
        hits = [(f.name, h) for f in files for h in _ql_listed_calls(f.read_text(encoding="utf-8"), listed)]
        check("S13 掛鉤裡沒有叫清單上的查詢", len(files) > 8 and not hits, hits)
        if _ql_os.getuid() == 0:
            raise _SrcOnly("管理者帳號什麼都能寫,掛鉤檔複製失敗那格沒驗到")
        cli, home = _QlCli(GRAPHCTL), b.dir / "home2"
        try:
            (home / ".claude" / "hooks").mkdir(parents=True)
            (home / ".claude" / "hooks").chmod(0o500)
            rc, _out, err, _ = cli("install", home=home, cwd=b.work)
            link = home / ".local" / "bin" / "lumos"
            check("S13 掛鉤檔複製失敗:捷徑指到原檔、沒有入口檔", rc != 0 and link.resolve() == Path(GRAPHCTL).resolve() and not (home / ".local" / "share" / "lumos").exists(), (rc, err[-300:]))
        finally:
            (home / ".claude" / "hooks").chmod(0o700)
            cli.close()


def t_query_launch_install_cycle():
    """[S14] 安裝換新入口、解除安裝收乾淨;使用者自己的檔不動;原檔一個位元組都不變;路徑有特別的字也能用。
    翻紅釘:沿著捷徑寫入口檔 → 原檔指紋那格紅;新入口當成別人的 → 重裝要 --force 那格紅;
    解除安裝前不看是不是自己的 → 「自己放的檔」「捷徑那頭」兩格紅;不可信時不換回原檔 → 「後來變得不可信」那格紅。"""
    import hashlib
    with _ql_box() as b:
        for ch in (" ", "中", '"', "'", "\\", "\n"):
            m = b.tool(f"x{ch}y")
            b.use(m)
            check(f"S14 路徑帶 {ch!r}:入口直接執行得了", [b.ask()[0][:2], b.ask()[1:]] == [(0, "開始 A\n"), (0, 1)], b.ask())
        repo = Path(GRAPHCTL).resolve().parent.parent
        src = b.dir / 'r "中\\\n' / "scripts"
        src.mkdir(parents=True)
        for n in ("lumos", "query_launch.py", "shared_build.py", "merge-claude-settings.py", "evidence_sparse.py"):
            _ql_sh.copy(repo / "scripts" / n, src / n)
        _ql_sh.copytree(repo / "scripts" / "hooks", src / "hooks", ignore=_ql_sh.ignore_patterns("__pycache__"))
        _ql_sh.copytree(repo / "skills", src.parent / "skills")
        main = src / "lumos"
        digest = lambda: hashlib.sha256(main.read_bytes()).hexdigest()
        was, cli = digest(), _QlCli(main)
        no = 0

        def fresh(make=None):
            nonlocal no
            no += 1
            h = b.dir / f"h{no}"
            (h / ".local" / "bin").mkdir(parents=True)
            if make:
                make(h, h / ".local" / "bin" / "lumos")
            return h

        def entry_elsewhere(h, link):
            e = h / ".local" / "share" / "lumos" / "entry.py"
            e.parent.mkdir(parents=True)
            e.write_bytes(b.mod.entry_bytes(str(b.main)))
            link.symlink_to(e)

        def state(h):
            link, e = h / ".local" / "bin" / "lumos", h / ".local" / "share" / "lumos" / "entry.py"
            new = link.is_symlink() and link.resolve() == e.resolve() and e.is_file() and e.read_bytes() == b.mod.entry_bytes(str(main)) and _ql_stat.S_IMODE(e.stat().st_mode) == 0o755
            return "新入口" if new else "原檔" if link.is_symlink() and link.resolve() == main else "別的" if link.exists() else "沒有"
        try:
            shapes = {"沒裝過": None, "舊捷徑": lambda h, link: link.symlink_to(main), "別人的檔": lambda h, link: link.write_text("mine\n"),
                      "指到別處": lambda h, link: link.symlink_to(b.main), "入口指到別處": entry_elsewhere}
            for name, make in shapes.items():
                mine = name in ("沒裝過", "舊捷徑")
                h = fresh(make)
                before = _ql_tree(h)
                rc, out, err, _ = cli("install", home=h, cwd=b.work)
                check(f"S14 {name} install", (rc, state(h)) == ((0, "新入口") if mine else (2, "別的")) and (mine or _ql_tree(h) == before), (rc, state(h), out[-300:], err[-300:]))
                if "指到別處" in name:
                    check(f"S14 {name}:提示講得出現在是哪一支主程式", str(b.main) in err, err[-300:])
                if not mine:
                    rc, out, err, _ = cli("install", "--force", home=h, cwd=b.work)
                    check(f"S14 {name} install --force", (rc, state(h)) == (0, "新入口"), (rc, state(h), err[-300:]))
                rc, out, err, _ = cli("install", home=h, cwd=b.work)
                check(f"S14 {name} 已是新入口,重裝不用 --force、講已經裝好", (rc, state(h)) == (0, "新入口") and "已安裝" in out, (rc, state(h), err[-300:]))
                h2 = fresh(make)
                rc, out, err, _ = cli("uninstall", home=h2, cwd=b.work)
                check(f"S14 {name} uninstall:別人的檔留著,捷徑收掉", rc == 0 and state(h2) == ("別的" if name == "別人的檔" else "沒有"), (rc, state(h2), out))
            h = fresh()
            out = cli("install", home=h, cwd=b.work, umask=0o077)[1]
            check("S14 裝好會講查詢走哪個入口", "查詢入口" in out and str(h / ".local" / "share" / "lumos" / "entry.py") in out, out[-400:])
            r = _ql_sp.run([str(h / ".local" / "bin" / "lumos"), "--help"], capture_output=True, text=True, env=dict(_sb_env(), HOME=str(h)), cwd=b.work, timeout=60, check=False)
            built = h / ".cache" / "lumos" / "build"
            check("S14 遮罩 077:裝好的指令直接執行得了、用得到快取", state(h) == "新入口" and r.returncode == 0 and "usage: lumos" in r.stdout and len(list(built.glob("shared-*/code"))) == 1, r.stderr[-300:])
            rc, out, err, _ = cli("uninstall", home=h, cwd=b.work)
            left = [p for p in (h / ".local" / "bin" / "lumos", h / ".local" / "share" / "lumos" / "entry.py", built) if p.exists() or p.is_symlink()]
            check("S14 解除安裝:捷徑、入口檔、編好的那份都刪掉、都講了", rc == 0 and not left and {f"  {built}", f"  {h / '.local' / 'share' / 'lumos' / 'entry.py'}"} <= set(out.splitlines()), (left, out))
            h = fresh()
            (h / ".local" / "share").mkdir()
            (h / ".local" / "share").chmod(0o777)
            rc, out, err, _ = cli("install", home=h, cwd=b.work)
            check("S14 放入口檔的地方不可信:停在原檔、講原因", (rc, state(h)) == (0, "原檔") and "share/lumos" in out + err, (rc, state(h), err[-300:]))
            h = fresh()
            cli("install", home=h, cwd=b.work)
            check("★前置★ 先裝好新入口", state(h) == "新入口")
            (h / ".local" / "share").chmod(0o777)
            rc, out, err, _ = cli("install", home=h, cwd=b.work)
            check("S14 後來變得不可信,重裝:捷徑換回原檔", (rc, state(h)) == (0, "原檔"), (rc, state(h), err[-300:]))
            h = fresh()
            _ql_sh.rmtree(h / ".local")
            rc, out, err, _ = cli("install", home=h, cwd=b.work, umask=0o002)
            check("S14 遮罩 002、還沒有 .local:自己建的資料夾自己信得過", (rc, state(h)) == (0, "新入口") and "不會變快" not in out + err, (rc, state(h), out[-300:], err[-300:]))
            h = fresh()
            (h / ".local" / "bin").rmdir()
            (h / ".local").chmod(0o775)
            rc, out, err, _ = cli("install", home=h, cwd=b.work)
            check("S14 原本的 .local 別人能寫、還沒有 bin:照樣裝得起來,停在原檔", (rc, state(h)) == (0, "原檔"), (rc, state(h), err[-300:]))
            h = fresh()
            (h / ".cache").mkdir()
            (h / ".cache").chmod(0o777)
            rc, out, err, _ = cli("install", home=h, cwd=b.work)
            check("S14 快取資料夾不可信:照裝、講不會變快", (rc, state(h)) == (0, "新入口") and ".cache/lumos/build" in out + err and "不會變快" in out + err, (rc, out[-400:], err[-300:]))
            rc, out, err, _ = cli("install", home=fresh(), cwd=b.work, PATH=str(b.dir / "沒有東西"))
            check("S14 找不到 python3:照裝、講不會變快", rc == 0 and "這台的 python3" in out, (rc, out[-400:], err[-300:]))
            far = b.dir / "far-cache"
            (far / "build").mkdir(parents=True)
            (far / "build" / "mine").touch()
            for name, make in {"沒有標記的": "# 我自己的\n", **{f"第三行是 {x} 的": f"#!/x\n# lumos-managed: entry\nMAIN = {x}\n" for x in ("{[]}", "((", "x()")}}.items():
                h = fresh()
                e = h / ".local" / "share" / "lumos" / "entry.py"
                e.parent.mkdir(parents=True)
                e.write_text(make, encoding="utf-8")
                (h / ".cache").mkdir()
                (h / ".cache" / "lumos").symlink_to(far)
                rc, out, err, _ = cli("uninstall", home=h, cwd=b.work)
                check(f"S14 解除安裝:入口檔位置上{name},自己放的檔留著", rc == 0 and e.read_text(encoding="utf-8") == make, (rc, out, err[-300:]))
                check(f"S14 解除安裝({name}):快取是捷徑,不刪捷徑那頭的東西", (far / "build" / "mine").exists(), out)
            if _ql_os.getuid():
                for name, wide, broke, want in (("入口", None, None, (0, "新入口")), ("停在原檔", "先", None, (0, "原檔")), ("後來變得不可信", None, "後", (2, "新入口"))):
                    h = fresh()
                    share, bind = h / ".local" / "share", h / ".local" / "bin"
                    share.mkdir()
                    share.chmod(0o777 if wide else 0o755)
                    cli("install", home=h, cwd=b.work)
                    share.chmod(0o777 if wide or broke else 0o755)
                    bind.chmod(0o500)
                    rc, out, err, _ = cli("install", home=h, cwd=b.work)
                    bind.chmod(0o700)
                    check(f"S14 放指令的資料夾不能寫、重裝({name}):不用換就不換,要換換不了就講一句", (rc, state(h)) == want and "Traceback" not in err, (rc, state(h), err[-400:]))
                h = fresh()
                cli("install", home=h, cwd=b.work)
                box = h / ".local" / "share" / "lumos"
                stuck = h / ".cache" / "lumos" / "build"
                (stuck / "x").mkdir(parents=True, exist_ok=True)
                for d in (box, stuck):
                    d.chmod(0o500)
                rc, out, err, _ = cli("uninstall", home=h, cwd=b.work)
                for d in (box, stuck):
                    d.chmod(0o700)
                check("S14 編好的那份刪不掉:講一句、不當掉", rc == 0 and str(stuck) in err and stuck.is_dir(), (rc, err[-300:]))
                check("S14 入口檔刪不掉:講一句、其他照樣收完", rc == 0 and "entry.py" in err and state(h) == "沒有" and not list((h / ".claude" / "skills").iterdir()), (rc, err[-300:]))
            sizes, sync, lum = [], _ql_os.fsync, _load_lumos()
            _ql_os.fsync = lambda fd: sizes.append(_ql_os.fstat(fd).st_size) or sync(fd)
            try:
                lum._write_bytes_atomic(b.dir / "synced", b"12345", mode=0o755)
            finally:
                _ql_os.fsync = sync
            check("S14 入口檔換名前,內容已經整份進硬碟", sizes == [5], sizes)
            spot = b.dir / "spot"
            (spot / "lumos").mkdir(parents=True)
            stale = spot / f"other.{_ql_os.getpid()}.tmp"
            stale.touch()
            lum._swap_symlink(spot / "other", main)
            check("S14 上次留下同名的暫存檔:照樣換得上去", (spot / "other").resolve() == main and not stale.exists(), list(spot.iterdir()))
            try:
                lum._swap_symlink(spot / "lumos", main)
                failed = False
            except OSError:
                failed = True
            check("S14 捷徑換不上去:往外丟、不留暫存的捷徑", failed and {x.name for x in spot.iterdir()} == {"lumos", "other"}, (failed, list(spot.iterdir())))
            h = fresh()
            (h / ".local" / "bin").rmdir()
            (h / ".local" / "bin").symlink_to(src)
            rc, out, err, _ = cli("install", home=h, cwd=b.work)
            check("S14 放指令的資料夾是捷徑、那頭就是原檔:不動它", rc == 2 and digest() == was and not main.is_symlink(), (rc, err[-300:]))
            h = fresh()
            (h / ".local" / "share" / "lumos" / "entry.py").mkdir(parents=True)
            rc, out, err, _ = cli("install", home=h, cwd=b.work)
            check("S14 入口檔寫不進去:停在原檔、離開碼 2、講原因", (rc, state(h)) == (2, "原檔") and "entry.py" in err, (rc, state(h), err[-300:]))
            (src / "query_launch.py").unlink()
            h = fresh()
            rc, out, err, _ = cli("install", home=h, cwd=b.work)
            check("S14 沒有啟動檔的原檔:指到原檔", (rc, state(h)) == (0, "原檔"), (rc, state(h), err[-300:]))
            check("S14 原檔一個位元組都沒變", digest() == was)
        finally:
            cli.close()


def t_query_launch_other_project():
    """[S15] 在別的專案打 lumos 也用得到編好的、查的是那個專案;舊版 Python 直接跑原檔、照 LUMOS_PYTHON 的規則;啟動檔或原檔不見各有交代。
    翻紅釘:入口自己換 Python → relative/py 那格紅。"""
    import ast
    with _ql_box(GRAPHCTL) as b:
        _ql_vault(b.work, "獨特詞")
        b.ask("--help")
        got = b.ask("search", "獨特詞")
        check("S15 別的專案:用編好的、查到那篇", got[0][0] == 0 and "Systems/甲" in got[0][1] and got[1:] == (0, 1), got)
        _ql_sh.rmtree(b.build)
        # 假裝這支 Python 是 3.13;主程式換 Python 重跑的那一次、問候選版本的那幾次照實
        old = ("import collections\nif 'LUMOS_REEXEC_PYTHON' not in os.environ and '-c' not in sys.orig_argv:\n"
               "    sys.version_info = collections.namedtuple('v', 'major minor micro releaselevel serial')(3, 13, 0, 'final', 0)")
        for name, env, rc in (("沒設", {}, 0), ("另一支 3.14", {"LUMOS_PYTHON": _SB_PY}, 0), ("relative/py", {"LUMOS_PYTHON": "relative/py"}, 2)):
            env = dict(env, LUMOS_PYTHON_SEARCH_DIRS=str(Path(_SB_PY).parent))
            ref, got = b.run(GRAPHCTL, "--help", pre=old, **env), b.run(b.entry, "--help", pre=old, **env)
            check(f"S15 3.13、LUMOS_PYTHON {name}:跟直接跑原檔相同、沒碰快取", ref == got and ref[0] == rc and not b.build.exists(), (ref[0], ref[2][-300:], got[0], got[2][-300:]))
        ast.parse(b.entry.read_text(encoding="ascii"), feature_version=(3, 9))
        check("S15 入口檔 3.9 讀得懂、第二行是標記", b.entry.read_text(encoding="ascii").splitlines()[1] == "# lumos-managed: entry")
        fake = b.tool("假的")
        b.use(fake)
        fake.with_name("query_launch.py").unlink()
        check("S15 切到沒有啟動檔的版本:照原檔", b.ask()[:2] == ((0, "開始 A\n", ""), 1))
        fake.unlink()
        got = b.ask()[0]
        check("S15 原檔不見:離開碼 2、講怎麼重裝", got[0] == 2 and "install --force" in got[2] and "Traceback" not in got[2] and "can't open file" not in got[2], got)


def t_query_launch_trust_matches_main():
    """[S17] 啟動檔、主程式、掛鉤三份可信檢查,對同一批資料夾給同一個答案。
    翻紅釘:啟動檔少查一項 → 對應那格紅。"""
    import importlib.util as iu
    with _ql_box() as b:
        spec = iu.spec_from_file_location("ql_hookshared", Path(GRAPHCTL).resolve().parent / "hooks" / "claude" / "_hookshared.py")
        hs = iu.module_from_spec(spec)
        spec.loader.exec_module(hs)
        ways = {"啟動檔": lambda *s: b.mod.trusted_box(*s) is not None, "主程式": _load_lumos()._mkdir_trusted_under_home, "掛鉤": hs._mkdir_under_home}

        def link(h, seg):
            (b.dir / "far" / "z").mkdir(parents=True, exist_ok=True)
            p = h.joinpath(*seg)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.symlink_to(b.dir / "far")

        def mode(h, m):
            (h / "x" / "y" / "z").mkdir(parents=True)
            (h / "x" / "y").chmod(m)
        shapes = {"真資料夾": (lambda h: mode(h, 0o755), True), "最後一層是捷徑": (lambda h: link(h, ("x", "y", "z")), False), "中間層是捷徑": (lambda h: link(h, ("x", "y")), False),
                  "群組可寫": (lambda h: mode(h, 0o775), False), "其他人可寫": (lambda h: mode(h, 0o757), False), "不存在": (lambda h: None, True),
                  "是一般檔": (lambda h: (h / "x").touch(), False)}
        old = _ql_os.environ.get("HOME")
        try:
            for name, (make, want) in shapes.items():
                got = {}
                for i, (who, ask) in enumerate(ways.items()):
                    h = b.dir / f"{name}{i}"
                    h.mkdir()
                    make(h)
                    _ql_os.environ["HOME"] = str(h)
                    got[who] = bool(ask("x", "y", "z"))
                check(f"S17 {name}:三邊都是 {want}", set(got.values()) == {want}, got)
        finally:
            _ql_os.environ["HOME"] = old
