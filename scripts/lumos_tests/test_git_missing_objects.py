# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_git_missing_objects:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
import contextlib
import io
import os
import shutil

# ═══ 部分複製(只下載了部分內容的專案):要讀的舊版內容本機沒有時,Lumos 不自己連遠端,講明沒查成、不回成功 ═══
_GMO_MARK = "沒查成:[缺物件]"


_GMO_FILES = {      # 上一版 → 最後一版:程式、測試、選擇點看的 Kotlin、筆記
    "src/a.py": ("def f():\n    return 1\n", "def f(x):\n    if x > 3:\n        return 2\n    return 1\n"),
    "src/A.kt": ("fun f(x: Int): Int {\n    return 1\n}\n", "fun f(x: Int): Int {\n    if (x > 3) return 2\n    return 1\n}\n"),
    "tests/test_a.py": ("def test_a():\n    assert 1 == 1\n    assert 2 == 2\n", "def test_a():\n    assert 1 == 1\n"),
    "docs/x-knowledge/Systems/a.md": ("---\ntype: system\nstatus: active\nabout_code:\n  - src/a.py\nsummary: |-\n  WHY:舊的一句 [出處:t] [因:t]\n---\n# a\n內容一\n",
                                      "---\ntype: system\nstatus: active\nabout_code:\n  - src/a.py\nsummary: |-\n  WHY:舊的一句 [出處:t] [因:t]\n---\n# a\n內容二\n"),
}
_GMO_LINT = "true {LINT_FILES}; printf '{\"version\":\"2.1.0\",\"runs\":[{\"tool\":{\"driver\":{\"name\":\"x\"}},\"results\":[]}]}' > {LINT_SARIF_OUT}"


def _gmo_repo(cut=True, tag="gmo"):
    """有圖譜、三個提交的專案,最後一筆改了程式、測試與筆記;cut 時把上一版的那幾份內容從本機拿掉,並標成部分複製(遠端指到不存在的地方)。"""
    root, g = _gee_repo(tag)
    (root / ".lumos").mkdir()
    (root / ".lumos" / "lint.json").write_text(json.dumps({"py": [_GMO_LINT], "kt": [_GMO_LINT]}), encoding="utf-8")
    for at in (0, 1):
        for rel, texts in _GMO_FILES.items():
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_text(texts[at], encoding="utf-8")
        g("add", "-A"); g("commit", "-qm", str(at + 2))
    if cut:
        _gmo_cut(root, g, *(f"HEAD~1:{rel}" for rel in _GMO_FILES))
    return root, g


def _gmo_cut(root, g, *objs):
    """把這幾份內容從本機拿掉,標成部分複製(遠端指到不存在的地方)。"""
    for x in objs:
        o = g("rev-parse", x).stdout.strip()
        (root / ".git" / "objects" / o[:2] / o[2:]).unlink()
    g("config", "remote.origin.url", "https://me:s3cret@example.invalid/team/x.git?token=s3cret")
    g("config", "remote.origin.promisor", "true"); g("config", "remote.origin.partialclonefilter", "blob:none")


def _gmo_ledger(root):
    return "".join(p.read_text(encoding="utf-8") for p in sorted((root / "docs").rglob("*.jsonl")))


_GMO_CMDS = {"impact --diff": 1, "test-guard --diff": 2, "note-shape --diff": 1, "choice-points --diff": 2, "note-audit reread-check --diff": 1, "lint-new --diff": 2,
             "pitfalls --diff": 1, "home check --diff": 1}      # 指令 → 沒查成時的離開碼(推送前掛鉤叫的是 1,那裡把 2 當工具出錯而放行)


def _gmo_run(root, env=None):
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(4) as ex:
        return dict(zip(_GMO_CMDS, ex.map(lambda c: _gee_lumos(root, *c.split(), *(["HEAD~1..HEAD"] if "--diff" in c else []), env=env), _GMO_CMDS)))


def t_git_missing_never_success():
    """缺物件時,原本照樣回成功的指令都改成不成功、講明沒查成與補法;同一個專案不缺東西時一個字都不多。"""
    whole, _g = _gmo_repo(cut=False)
    for c, r in _gmo_run(whole).items():
        check(f"不缺東西時不提這件事:{c}", _GMO_MARK not in r.stderr + r.stdout, r.stderr[-300:])
    root, g = _gmo_repo()
    got = _gmo_run(root)
    hit = {c for c, r in got.items() if _GMO_MARK in r.stderr}
    check("★前置★ 場景真的讓這幾支碰到缺物件", hit == set(_GMO_CMDS), sorted(set(_GMO_CMDS) - hit))
    for c, rc in _GMO_CMDS.items():
        check(f"沒查成就不回成功:{c}", got[c].returncode == rc, (got[c].returncode, got[c].stderr[-300:]))
    say = got["impact --diff"].stderr
    say = say[say.index(_GMO_MARK):]
    check("講明結果不能當成沒問題,也不能當成真的有問題(新增告警那支不能把舊的當新的)", "不能當成沒問題" in say and "不能當成真的有問題" in say, say)
    check("補法那句之前先講信任、先給遠端網址", 0 < say.index("example.invalid/team/x.git") < say.index("只有你信任這個專案才執行") < say.index("fetch --refetch --no-filter origin"), say)
    check("網址去掉帳密", "s3cret" not in say and "me:" not in say, say)
    check("講明 git 要多新、更舊的怎麼辦", "2.36" in say and "更舊" in say or "比 2.36 舊" in say, say)
    doc, dg = _gee_repo("gmo-doctor")      # 體檢碰到的是沒取出的審查證據:要用時從版本庫放回來,版本庫裡也沒有
    ev = doc / "governance" / "review-reports" / "a" / "r1-intake.md"
    ev.parent.mkdir(parents=True)
    ev.write_text("# r1 收貨\n", encoding="utf-8")
    dg("add", "-A"); dg("commit", "-qm", "2")
    dg("sparse-checkout", "set", "--no-cone", "/*", "!/governance/review-reports/*/")
    r = _gee_lumos(doc, "doctor")
    check("★前置★ 體檢不缺東西時放得回來", r.returncode == 0 and ev.exists() and _GMO_MARK not in r.stderr, r.stderr[-300:])
    dg("sparse-checkout", "reapply"); ev.unlink(missing_ok=True); dg("sparse-checkout", "set", "--no-cone", "/*", "!/governance/review-reports/*/")
    _gmo_cut(doc, dg, "HEAD:governance/review-reports/a/r1-intake.md")
    r = _gee_lumos(doc, "doctor")
    check("沒查成就不回成功:doctor", r.returncode == 1 and _GMO_MARK in r.stderr, (r.returncode, r.stderr[-400:]))
    check("沒有自己去補", not list((root / ".git" / "objects" / "pack").glob("*.promisor")) and g("rev-list", "--objects", "--missing=print", "HEAD").stdout.count("\n?") >= 2, "")


def t_git_missing_nothing_recorded():
    """讀不全時算出來的結果不准留下來:治理帳、簽核與筆記、快取、判定檔的共用寫入口都先問過。"""
    m = _load_lumos_module()
    root, _g = _gmo_repo()
    was = _gmo_ledger(root)
    for a in (["code-loop", "check", "--diff", "HEAD~1..HEAD"], ["note-shape", "--diff", "HEAD~1..HEAD"]):
        r = _gee_lumos(root, *a)
        check(f"{a[0]} {a[1]} 不成功", r.returncode != 0, r.stderr[-300:])
        if _GMO_MARK in r.stderr:
            check(f"{a[0]} {a[1]} 沒查成時帳上沒有多一筆", _gmo_ledger(root) == was, _gmo_ledger(root)[len(was):][:300])
        was = _gmo_ledger(root)
    docs, note = root / "docs", root / "docs" / "x-knowledge" / "Systems" / "a.md"
    keep = dict(m._GIT_TRACE)
    with tempfile.TemporaryDirectory() as td, contextlib.redirect_stderr(io.StringIO()) as err:
        try:
            for hits, name in (({}, "沒事"), ({"s": "origin"}, "缺物件")):
                m._GIT_TRACE.update(path=os.devnull, pos=0, hits=hits, where={})
                f = Path(td) / f"{name}.jsonl"
                f.touch()
                ok = {"治理帳": m._ledger_target_or_none(docs, "governance") is not None, "簽核與筆記": m._write_refusal_reason(note) is None,
                      "一行一筆的帳": m._jsonl_append_verified(f, {"id": "1"}, "id", "1") == 0 and f.stat().st_size > 0,
                      "判定檔": m._note_audit_write_verdict(root, {"a": 1})[0] is not None, "紅燈版": m._redbase_target_why(root, "governance/x", "governance/x/a.json") is None}
                for k, v in ok.items():
                    check(f"{name}時{k}{'照寫' if not hits else '不寫'}", v is (not hits), err.getvalue()[-300:])
        finally:
            m._GIT_TRACE.clear(); m._GIT_TRACE.update(keep)


def t_git_missing_cache_not_written():
    """快取也不准留:下次命中會安靜地當成算好了。"""
    m = _load_lumos_module()
    keep = dict(m._GIT_TRACE)
    try:
        p = m.Path.home() / ".cache" / "lumos" / "gmo" / "x.json"
        for hits in ({}, {"s": None}):
            m._GIT_TRACE.update(path=os.devnull, pos=0, hits=hits, where={})
            check(f"快取{'照寫' if not hits else '不寫'}", m._home_cache_write("gmo", p, {"a": 1}) is (not hits), "")
    finally:
        m._GIT_TRACE.clear(); m._GIT_TRACE.update(keep)


def t_git_missing_every_command_judged():
    """每支指令都從同一個出口結束,新寫的也會走到這個判斷:①原始碼裡 main 只有入口叫、入口只有一個出口;②主程式怎麼結束(回 0、丟離開、寫入被擋)都會被改成不成功。"""
    import ast
    m = _load_lumos_module()
    tree = ast.parse(Path(GRAPHCTL).read_text(encoding="utf-8"))
    own = _gee_owner(tree)
    calls = lambda name: sorted(own[n] for n in ast.walk(tree) if isinstance(n, ast.Call) and ast.unparse(n.func) == name)
    cli = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_cli")
    check("① 只有入口叫 main、只有檔尾叫入口", calls("main") == ["_cli"] and calls("_cli") == ["<模組>"], (calls("main"), calls("_cli")))
    check("① 入口只有一個出口,就是判斷那一支", [ast.unparse(n) for n in ast.walk(cli) if isinstance(n, ast.Return)] == ["return _git_missing_judge(rc)"], "")
    keep, argv = dict(m._GIT_TRACE), sys.argv

    def run(fn, cmd, hits):
        m._GIT_TRACE.update(path=os.devnull, pos=0, hits=hits, where={})
        m.main, m._EVIDENCE_CMD, m._EVIDENCE_RC, sys.argv = fn, cmd, 1 if cmd in m.EVIDENCE_PUSH_HOOK else 2, ["lumos", "x"]
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            try:
                rc = m._cli()
            except SystemExit as e:
                rc = ("離開", e.code)
        return rc, _GMO_MARK in err.getvalue()

    def leave(code):
        def fn():
            raise SystemExit(code)
        return fn

    def blocked():
        raise m.WriteBlocked("x")
    real = m.main
    try:
        for name, fn, plain in (("回 0", lambda: 0, 0), ("回空的", lambda: None, None), ("離開 0", leave(0), ("離開", 0)), ("離開帶字", leave("字"), ("離開", "字")), ("寫入被擋", blocked, 2)):
            check(f"② {name}:沒缺東西時照原樣", run(fn, "search", {}) == (plain, False), run(fn, "search", {}))
            check(f"② {name}:缺物件時回 2 並講明", run(fn, "search", {"s": "origin"}) == (2, True), run(fn, "search", {"s": "origin"}))
        check("② 推送前掛鉤叫的回 1(那裡把 2 當工具出錯而放行)", run(lambda: 0, "note-shape", {"s": "origin"}) == (1, True), "")
        check("② 推送前掛鉤叫的,本來回 2 的也改回 1", run(lambda: 2, "note-shape", {"s": "origin"}) == (1, True), run(lambda: 2, "note-shape", {"s": "origin"}))
        check("② 修安裝用的只講、不改離開碼", run(lambda: 0, "update", {"s": "origin"}) == (0, True), "")
    finally:
        m.main, sys.argv = real, argv
        m._GIT_TRACE.clear(); m._GIT_TRACE.update(keep)


def t_git_missing_seen_reads_git_events():
    """從 git 的事件記錄認出「想連遠端補抓」:新舊兩種 git、寫到一半的行、看不懂的行、別種抓取;同一次 git 只算一次。"""
    import json as _j
    m = _load_lumos_module()
    keep = dict(m._GIT_TRACE)
    ev = lambda **k: _j.dumps({"sid": "A", **k}) + "\n"
    lazy = ["git", "-c", "fetch.negotiationAlgorithm=noop", "fetch", "up", "--no-tags", "--no-write-fetch-head", "--recurse-submodules=no", "--filter=blob:none", "--stdin"]
    try:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "t"

            def seen(*chunks):
                m._GIT_TRACE.update(path=str(p), pos=0, hits={}, where={})
                p.write_text("", encoding="utf-8")
                out = []
                for c in chunks:
                    with open(p, "a", encoding="utf-8") as f:
                        f.write(c)
                    out.append(dict(m._git_missing_seen()))
                return out
            check("新版 git:另開一個抓取", seen(ev(event="def_repo", worktree="/p") + ev(event="child_start", argv=lazy)) == [{"A": "up"}] and m._GIT_TRACE["where"] == {"A": "/p"}, m._GIT_TRACE)
            check("子行程自己的錯誤不另算一次", seen(ev(event="child_start", argv=lazy) + ev(sid="A/B", event="error", msg="transport 'file' not allowed")) == [{"A": "up"}], "")
            check("舊版 git:同一個行程直接連", seen(ev(event="error", msg="transport 'ssh' not allowed")) == [{"A": None}], "")
            whole = ev(event="child_start", argv=lazy)
            check("寫到一半的行等下次", seen(whole[:40], whole[40:]) == [{}, {"A": "up"}], "")
            check("看不懂的行跳過、後面照讀", seen('{"event":"child_start"\n["child_start"]\n{"event":"error"}\n' + whole) == [{"A": "up"}], "")
            for a in (["git", "fetch", "origin"], ["git", "fetch", "--filter=blob:none", "origin"], ["git", "log", "--stdin"]):
                check(f"不算:{' '.join(a)}", seen(ev(event="child_start", argv=a)) == [{}], "")
            check("不算:別的錯誤", seen(ev(event="error", msg="bad object x")) == [{}], "")
    finally:
        m._GIT_TRACE.clear(); m._GIT_TRACE.update(keep)


def t_git_missing_report_safe_to_print():
    """說明裡的外來文字:網址只在主機那一段去掉帳密,其餘原樣(印錯會害人認錯遠端);交給外部程式處理的位址不附補法;
    遠端名、專案路徑不像話時不塞進要人照打的指令;每個專案各給一句,講明在哪裡跑。"""
    m = _load_lumos_module()
    root, g = _gee_repo("gmo say")
    keep = dict(m._GIT_TRACE)
    at = m._cmd_arg_quote(str(root))
    try:
        for url, want in (("https://u:p%40w@h.invalid/a", "https://h.invalid/a"), ("https://u:p@w@h.invalid/a?k=p@w", "https://h.invalid/a(後面還有參數,沒印)"),
                          ("https://evil.invalid/x@github.com/a", "https://evil.invalid/x@github.com/a"), ("ssh://git@h.invalid:22/a@b#c", "ssh://h.invalid:22/a@b#c"),
                          ("git@h.invalid:t/a@b", "h.invalid:t/a@b"), ("h.invalid:t/me@x:y", "h.invalid:t/me@x:y"), ("/srv/a@b#c?d", "/srv/a@b#c?d"), ("../a@b", "../a@b"),
                          ("file:///srv/a@b#c", "file:///srv/a@b#c"), ("git@[::1]:t/a", "[::1]:t/a"), ("ssh://git@[::1]:22/a@b", "ssh://[::1]:22/a@b"), ("https://h.invalid:zz/a", "https://h.invalid:zz/a")):
            g("config", "remote.up.url", url)
            m._GIT_TRACE.update(where={"s": str(root)})
            out = m._git_missing_report({"s": "up"})
            check(f"網址印對、只去帳密:{url}", f"遠端 up:{want}\n" in out and "p@w" not in out and "u:p" not in out, out)
            check(f"補法講明在哪個專案跑:{url}", f"    git -C {at} fetch --refetch --no-filter up\n" in out, out)
        g("config", "remote.up.url", "https://h.invalid/\x1b[31ma")
        check("控制字元清掉", "\x1b" not in m._git_missing_report({"s": "up"}), "")
        for url in ("ext::sh -c x", "foo::https://h.invalid/a", "foo://h.invalid/a"):
            g("config", "remote.up.url", url)
            out = m._git_missing_report({"s": "up"})
            check(f"外部程式處理的位址:講明、不附補法:{url}", "不是一般網址" in out and "fetch --refetch" not in out, out)
        for url in ("https://u:pa?ss@h.invalid/x", "https://u:pa#ss@h.invalid/x", "https://u:pa/ss@h.invalid/x", "https://m@u:pa/ss@h.invalid/x", "ssh://u:pa/ss@h.invalid/x"):
            g("config", "remote.up.url", url)
            out = m._git_missing_report({"s": "up"})
            check(f"帳密沒編碼、分不出主機:整段不印、不附補法:{url}", "u:pa" not in out and "ss@h" not in out and "沒有編碼" in out and "fetch --refetch" not in out, out)
        g("config", "remote.up.url", "https://h.invalid/a")
        g("config", "remote.up.vcs", "zz")      # 網址看起來一般,但這個遠端另外指定了協助程式
        out = m._git_missing_report({"s": "up"})
        check("遠端另外指定協助程式:講明、不附補法", "不是一般網址" in out and "fetch --refetch" not in out, out)
        g("config", "--unset", "remote.up.vcs")
        for bad in ("--upload-pack=x", "a;b", "$(x)", "https://h.invalid/a"):
            out = m._git_missing_report({"s": bad})
            check(f"怪遠端名不進指令:{bad}", f"--no-filter {bad}" not in out, out)
        two, g2 = _gee_repo("gmo-say2")
        g2("config", "remote.up.url", "https://h.invalid/b")
        m._GIT_TRACE.update(where={"s": str(root), "t": str(two)})
        out = m._git_missing_report({"s": "up", "t": "up"})
        check("兩個專案各給一句", out.count("fetch --refetch --no-filter up") == 2 and m._cmd_arg_quote(str(two)) in out, out)
        m._GIT_TRACE.update(where={"s": "/tmp/a\x1b[2Jb"})
        check("路徑有控制字元:不進指令", "\x1b" not in m._git_missing_report({"s": "up"}), "")
        for hit, where in (({"x": None}, {}), ({"s": None}, {"s": str(root)}), ({"s": "up"}, {"s": None})):
            m._GIT_TRACE.update(where=where)
            no = m._git_missing_report(hit)
            check(f"看不出網址:沒東西可以核對,不附補法、照樣講得完:{hit} {bool(where)}", "看不出來" in no and "fetch --refetch" not in no and "重新做一份完整" in no, no)
        check("★不教人拿掉部分複製的記號★(拿掉後再也看不出缺)", "--unset" not in out and "重新做一份完整" in out, out)
    finally:
        m._GIT_TRACE.clear(); m._GIT_TRACE.update(keep)


def t_git_missing_user_env_cannot_blind():
    """使用者環境裡的 git 變數不會讓「缺內容」看不出來,也不會算錯次數:不准補抓的開關、外層 git 留下的事件記錄編號。"""
    root, _g = _gmo_repo()
    for extra in ({"GIT_NO_LAZY_FETCH": "1"}, {"GIT_NO_LAZY_FETCH": "true"}, {"GIT_TRACE2_PARENT_SID": "outer"}):
        env = {**_GEE_CLEAN, **extra}
        r = _gee_lumos(root, "impact", "--diff", "HEAD~1..HEAD", env=env)
        base = _gee_lumos(root, "impact", "--diff", "HEAD~1..HEAD")
        line = lambda x: next((ln for ln in x.stderr.splitlines() if ln.startswith(_GMO_MARK)), "")
        check(f"照樣看得出缺、次數相同:{extra}", r.returncode == 1 and line(r) and line(r) == line(base) and str(root) in r.stderr, (r.returncode, line(r), line(base)))
    m = _load_lumos_module()
    keep, saved = dict(m._GIT_TRACE), {k: os.environ.get(k) for k in _LUMOS_ENTRY_ENV}
    try:
        os.environ.update(GIT_NO_LAZY_FETCH="1", GIT_TRACE2_PARENT_SID="outer")
        m._git_entry_env()
        check("取出本機版本那幾處也一樣", (lambda e: (e.get("GIT_NO_LAZY_FETCH"), e.get("GIT_TRACE2_PARENT_SID")))(m._git_hook_env(checkout_in=root)) == ("0", None), "")
        check("使用者的指令看到自己設的", m._git_user_env().get("GIT_NO_LAZY_FETCH") == "1", "")
        ask = m._git_claude_env()
        check("叫 claude 只還原連線那幾項,其餘防護照留", ask.get("GIT_NO_LAZY_FETCH") == "1" and "GIT_ALLOW_PROTOCOL" not in ask and "GIT_TRACE2_EVENT" not in ask
              and ask["GIT_PAGER"] == "cat" and "core.fsmonitor=" in ask["GIT_CONFIG_PARAMETERS"], ask.get("GIT_CONFIG_PARAMETERS"))
    finally:
        m._GIT_TRACE.clear(); m._GIT_TRACE.update(keep); m._GIT_ENTRY_SAVED.clear()
        for k, v in saved.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)


def _gmo_again_problems(tree):
    """再叫一層 lumos 卻沒走 _lumos_again 的地方(那一層缺內容,外面不會知道)→ 函式名。背景暖快取沒人等它的結果、平行的各份由轉印那支認。"""
    import ast
    own, ok = _gee_owner(tree), set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and ast.unparse(n.func) == "_lumos_again":
            ok |= {id(x) for x in ast.walk(n)}
    return sorted(own[n] for n in ast.walk(tree) if isinstance(n, ast.List) and id(n) not in ok and own[n] not in ("_lens_spawn_warmer", "_choice_shard_cmd")
                  and any("sys.executable" in ast.unparse(e) for e in n.elts) and any("__file__" in ast.unparse(e) for e in n.elts))


def t_git_missing_seen_through_second_layer():
    """Lumos 再叫一層 Lumos 時,裡面那一層缺內容,外面這支也算沒查成;不印「可以推」、不留帳。"""
    import ast
    m = _load_lumos_module()
    tree = ast.parse(Path(GRAPHCTL).read_text(encoding="utf-8"))
    check("每一處都走共用的那支", _gmo_again_problems(tree) == [], _gmo_again_problems(tree))
    check("守衛會紅", _gmo_again_problems(ast.parse("def f():\n    subprocess.run([sys.executable, str(Path(__file__).resolve()), 'x'])")) == ["f"], "")
    keep, out = dict(m._GIT_TRACE), io.StringIO()
    real = m.subprocess.run
    say = f"別的提醒\n{_GMO_MARK} 裡面講的\n  專案 /p,遠端 origin:https://h.invalid/a\n"
    try:
        for err, want in ((say, True), ("別的錯\n", False), (None, False)):
            m._GIT_TRACE.update(path=os.devnull, pos=0, hits={}, where={}, below="")
            m.subprocess.run = lambda *a, **k: subprocess.CompletedProcess(a, 1, "", err)
            m._lumos_again(["x"])
            m.subprocess.run = real
            check(f"裡面{'缺內容' if want else '沒缺'}:外面{'知道' if want else '不誤報'}", bool(m._git_missing_seen()) is want, m._GIT_TRACE)
            if want:
                rep = m._git_missing_report(m._git_missing_seen())
                check("把裡面講的照印一次,不另編一段看不出來的", rep.startswith(_GMO_MARK) and "裡面講的" in rep and "https://h.invalid/a" in rep and "看不出來" not in rep and "別的提醒" not in rep, rep)
        m._GIT_TRACE.update(path=os.devnull, pos=0, hits={}, where={}, below="")
        m.subprocess.run = lambda *a, **k: subprocess.CompletedProcess(a, 1, b"", say.encode() + b"\xff")
        m._lumos_again(["x"], text=False)
        m.subprocess.run = real
        check("收位元組的那種叫法也認得", bool(m._git_missing_seen()), m._GIT_TRACE)
        m._GIT_TRACE.update(path=os.devnull, pos=0, hits={}, where={}, below="")
        with contextlib.redirect_stdout(out):
            m._choice_shard_emit(contextlib.nullcontext(), 1, 2, f"{_GMO_MARK} x\n".encode())
        check("平行的各份:轉印時認出來", bool(m._git_missing_seen()) and "[1/2]" in out.getvalue(), "")
        m._GIT_TRACE.update(path=None, hits={}, below="")
        m._git_missing_from_child(say)
        check("自己沒有記錄檔時也認得裡面那層", bool(m._git_missing_seen()), "")
    finally:
        m.subprocess.run = real
        m._GIT_TRACE.clear(); m._GIT_TRACE.update(keep)
    root, _g = _gmo_repo()
    was = _gmo_ledger(root)
    r = _gee_lumos(root, "code-loop", "check", "--diff", "HEAD~1..HEAD")
    check("推送前的代碼審判定:不印可以推、回 1、講沒查成", r.returncode == 1 and _GMO_MARK in r.stderr and "可以推" not in r.stdout + r.stderr, (r.returncode, r.stdout[-300:], r.stderr[-300:]))
    check("帳上沒有多一筆", _gmo_ledger(root) == was, "")


def t_git_missing_checkout_stays_local():
    """取出本機版本的那幾處(開隔離工作樹、還原檔案):部分複製裡缺檔就失敗並算沒查成,不連遠端;一般專案的掛鉤照舊看到使用者的環境。"""
    m = _load_lumos_module()
    keep, saved = dict(m._GIT_TRACE), {k: os.environ.get(k) for k in _LUMOS_ENTRY_ENV}
    try:
        m._git_entry_env()
        whole, _g = _gmo_repo(cut=False)
        env = m._git_hook_env(checkout_in=whole)
        check("一般專案:照使用者的", "GIT_ALLOW_PROTOCOL" not in env and "GIT_TRACE2_EVENT" not in env, "")
        root, _g = _gmo_repo()
        check("部分複製:照留不准連", m._git_hook_env(checkout_in=root)["GIT_ALLOW_PROTOCOL"] == "", "")
        real = m._git_partial_clone
        try:
            m._git_partial_clone = lambda _r: None
            check("判不了是不是部分複製:當成是,不准連", m._git_hook_env(checkout_in=whole).get("GIT_ALLOW_PROTOCOL") == "", "")
        finally:
            m._git_partial_clone = real
        check("要連遠端的那幾處不受影響", "GIT_ALLOW_PROTOCOL" not in m._git_hook_env(), "")
        with m._isolated_worktree(root, commit="HEAD~1", prefix="gmo-wt-") as wt:
            check("缺檔的版本開不成隔離工作樹,算沒查成", not wt.ok and bool(m._git_missing_seen()), wt.err)
    finally:
        m._GIT_TRACE.clear(); m._GIT_TRACE.update(keep)
        for k, v in saved.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)


def t_git_missing_trace_file_cleanup():
    """事件記錄檔:只有本人讀得到、指令結束就刪;使用者自己的指令看到的是他原本設的;被強制停掉留下的一天後掃掉。"""
    m = _load_lumos_module()
    root, _g = _gee_repo("gmo-trace")
    with tempfile.TemporaryDirectory() as td:
        env = {**_GEE_CLEAN, "TMPDIR": td}
        old, new = Path(td) / (m._GIT_TRACE_PREFIX + "old"), Path(td) / (m._GIT_TRACE_PREFIX + "new")
        old.touch(); new.touch(); os.utime(old, (1577836800, 1577836800))
        r = _gee_lumos(root, "search", "x", env=env)      # 不看差異的指令也要掃
        left = sorted(p.name for p in Path(td).glob(m._GIT_TRACE_PREFIX + "*"))
        check("自己的刪了、過期的掃了、別人正在用的不動", left == [new.name], (left, r.returncode, r.stderr[-200:]))
    keep, saved = dict(m._GIT_TRACE), {k: os.environ.get(k) for k in _LUMOS_ENTRY_ENV}
    try:
        m._GIT_TRACE.update(path=None)
        os.environ["GIT_TRACE2_EVENT"], os.environ["GIT_ALLOW_PROTOCOL"] = "/使用者的", "https"
        m._git_entry_env()
        check("只有本人讀得到", os.stat(os.environ["GIT_TRACE2_EVENT"]).st_mode & 0o077 == 0, "")
        check("Lumos 自己的 git 哪裡都不准連", os.environ["GIT_ALLOW_PROTOCOL"] == "", "")
        env = m._git_user_env()
        check("使用者的指令看到自己設的", (env["GIT_TRACE2_EVENT"], env["GIT_ALLOW_PROTOCOL"]) == ("/使用者的", "https"), "")
    finally:
        m._GIT_TRACE.clear(); m._GIT_TRACE.update(keep)
        for k, v in saved.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)


def t_git_missing_trace_file_removed_on_term():
    """工作樹模式被 SIGTERM 停掉時走 os._exit,行程結束的收尾不會跑:處理器自己刪記錄檔。"""
    import signal
    with tempfile.TemporaryDirectory() as td:
        r = _lumos_entry_probe("import os\nassert os.path.exists(m._GIT_TRACE['path'])\nm._lint_wt_on_term(15, None)\n", {**_GEE_CLEAN, "TMPDIR": td})
        check("被停掉也不留", r.returncode == 3 and not list(Path(td).glob("lumos-git-trace-*")), (r.returncode, os.listdir(td), r.stderr[-300:], signal.SIGTERM))


def t_git_missing_hooks_only_remind():
    """自動鉤子碰到缺物件只提醒、不卡住會談:四支認得同一個開頭,各自講明沒查成、離開碼照舊是 0。"""
    m = _load_lumos_module()
    hs, im, ln, dl = (_load_hook_mod(n.replace("-", "_").removesuffix(".py") + "_gmo", n) for n in ("_hookshared.py", "impact-hook.py", "stop-lint-hook.py", "dispatch-lens-hook.py"))
    check("開頭跟主程式同一個字串", {im.MISSING_OBJECTS, ln.MISSING_OBJECTS, dl.MISSING_OBJECTS} == {m._GIT_MISSING_MARK.strip()} == {_GMO_MARK}, "")
    for n in ("lumos-entry-hook.py", "check-graph-sync.py"):
        check(f"{n} 也認得", _load_hook_mod(n[:5] + "_gmo_mark", n).MISSING_OBJECTS == _GMO_MARK, "")
    keep = os.environ.get("GIT_ALLOW_PROTOCOL"), os.environ.get("GIT_CONFIG_PARAMETERS"), os.environ.get("GIT_OPTIONAL_LOCKS"), os.environ.get("GIT_PAGER")
    try:
        hs._harden_git_env()
        check("鉤子自己叫的 git 也不准連遠端", os.environ["GIT_ALLOW_PROTOCOL"] == "", "")
    finally:
        for k, v in zip(("GIT_ALLOW_PROTOCOL", "GIT_CONFIG_PARAMETERS", "GIT_OPTIONAL_LOCKS", "GIT_PAGER"), keep):
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
    root, g = _gmo_repo()
    fails = []
    got = im._run_impact([sys.executable, GRAPHCTL, "impact", "--diff", "HEAD~1..HEAD", "--json", "--repo", str(root)], "", 60, str(root), fails)
    check("改檔前推播:沒跑成的原因是缺物件", got is None and [c for c, _r in fails] == ["missing"] and "部分複製" in im.IMPACT_FAIL_REASONS["missing"], fails)
    real, one = im.subprocess.run, {"file": "/x/a.py", "in_cooldown": False, "payload": {}}
    row = json.dumps({"file": "/x/a.py", "rc": 0, "result": {"direct": []}}).encode() + b"\n"
    try:
        for err, want in ((_GMO_MARK + " x\n", ([None, None], ["missing"])), ("別的錯\n", ([{"direct": []}, None], ["rc"]))):
            fails = []
            im.subprocess.run = lambda *a, **k: subprocess.CompletedProcess(a, 1, row, err.encode())
            got = im._run_impact_files([one, {**one, "file": "/x/b.py"}], 60, "/x", "/x/lumos", fails)
            check(f"改檔前推播一次查多支檔:{'缺物件整批算沒查成' if want[0][0] is None else '別的失敗照舊收得到幾支算幾支'}", (got, [c for c, _r in fails]) == want, (got, fails))
    finally:
        im.subprocess.run = real
    r = subprocess.run([sys.executable, GRAPHCTL, "dispatch-lens", "HEAD~1..HEAD"], cwd=root, capture_output=True, text=True, env=_GEE_CLEAN)
    fake = subprocess.CompletedProcess([], 2, "", _GMO_MARK + " x\n")
    check("派工:附的說明講缺物件,不說成審查證據", dl._blocked_note(fake) == dl.MISSING_NOTE != dl._blocked_note(subprocess.CompletedProcess([], 2, "", dl.EVIDENCE_BLOCKED + " x\n")) and dl._lumos_blocked(fake) and not dl._lumos_blocked(fake, dl.EVIDENCE_BLOCKED), r.returncode)


def _gmo_stop(root, cmd):
    """跑一次收工同步檢查(這一輪敲過 cmd)。"""
    tr = root.parent / f"{root.name}.jsonl"
    tr.write_text(json.dumps({"type": "user", "message": {"content": "x"}}) + "\n" + json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Bash", "input": {"command": cmd}}]}}) + "\n", encoding="utf-8")
    bin_ = Path(tempfile.mkdtemp(prefix="gctl-gmo-bin-"))      # 鉤子從 PATH 找 lumos:讓它找到這一份,不是這台電腦裝的那份
    (bin_ / "lumos").write_text(f"import runpy, sys\nsys.argv[0] = {GRAPHCTL!r}\nrunpy.run_path({GRAPHCTL!r}, run_name='__main__')\n", encoding="utf-8")
    (bin_ / "lumos").chmod(0o755)
    return subprocess.run([sys.executable, str(Path(GRAPHCTL).resolve().parent / "hooks" / "claude" / "check-graph-sync.py"), "--budget", "120"], cwd=root, capture_output=True, text=True,      # 註冊時本來就會帶預算;不帶的話機器忙時裡面那層會先被截掉
                          input=json.dumps({"cwd": str(root), "session_id": "gmo", "transcript_path": str(tr), "hook_event_name": "Stop"}), env={**_GEE_CLEAN, "CLAUDE_PROJECT_DIR": str(root), "PATH": f"{bin_}{os.pathsep}{_GEE_CLEAN['PATH']}"})


def t_git_missing_stop_sync_says_so():
    """收工同步檢查三處會碰到缺內容,各一個場景:只講、不擋;完整的專案一個字都不多,拿掉子模組也不說成部分複製。"""
    def lost(root, g, spec):
        o = g("rev-parse", spec).stdout.strip()
        (root / ".git" / "objects" / o[:2] / o[2:]).unlink()

    def say(name, r, want):
        check(f"{name}:{'講沒查成、不擋' if want else '不提部分複製'}", r.returncode == 0 and ("部分複製" in r.stderr) is want and not (want and '"block"' in r.stdout), (r.returncode, r.stdout[-200:], r.stderr[-300:]))
    for cut in (False, True):      # ①刪掉的無副檔名腳本:要讀上一版的第一行才知道是不是程式
        root, g = _gmo_repo(cut=cut)
        (root / "tool").write_text("#!/bin/sh\necho 1\n", encoding="utf-8")
        g("add", "tool"); g("commit", "-qm", "4")
        if cut:
            lost(root, g, "HEAD:tool")
        (root / "tool").unlink()
        say(f"刪掉腳本({'缺' if cut else '不缺'})", _gmo_stop(root, "rm tool"), cut)
    root, g = _gmo_repo(cut=False)      # 完整的專案、檔案壞掉:不是部分複製,別叫人去補
    (root / "tool").write_text("#!/bin/sh\necho 1\n", encoding="utf-8")
    g("add", "tool"); g("commit", "-qm", "4")
    lost(root, g, "HEAD:tool")
    (root / "tool").unlink()
    say("完整的專案、那一份壞掉", _gmo_stop(root, "rm tool"), False)
    root, g = _gmo_repo()      # ②上一版的目錄清單不在:連改了哪些檔都算不出來
    lost(root, g, "HEAD^{tree}")
    say("缺上一版的目錄清單", _gmo_stop(root, "touch src/a.py"), True)
    root, g = _gmo_repo()      # ③動了筆記、再叫 lumos 算該動哪幾篇,那一層缺內容
    lost(root, g, "HEAD:src/a.py")
    (root / "src" / "a.py").write_text("def f(x):\n    return 3\n", encoding="utf-8")
    n = root / "docs/x-knowledge/Systems/a.md"
    n.write_text(n.read_text(encoding="utf-8") + "三\n", encoding="utf-8")
    say("算該動哪幾篇時缺內容", _gmo_stop(root, "sed -i x src/a.py"), True)
    for part in (False, True):      # ④拿掉子模組:那個編號是別的專案的提交,本來就不在這裡
        root, g = _gmo_repo(cut=False)
        g("update-index", "--add", "--cacheinfo", "160000," + "1" * 40 + ",sub"); g("commit", "-qm", "4")
        if part:
            _gmo_cut(root, g)
        g("rm", "-q", "--cached", "sub")
        say(f"拿掉子模組({'部分複製' if part else '完整的專案'})", _gmo_stop(root, "git rm sub"), False)


def t_git_missing_pre_push_tier():
    """推送前掛鉤算風險分級那一步平常不印錯誤訊息;讀不到舊版內容例外:要印出來、記成擋下。取掛鉤原文那一段來跑。"""
    src = (Path(GRAPHCTL).resolve().parent / "hooks" / "pre-push").read_text(encoding="utf-8")
    a = src.index('  _pf_err="$_PP_TMP/pf-err-')
    part = src[a:src.index("  _tier_high=0\n", a)]
    with tempfile.TemporaryDirectory() as td:
        for tmp in (td, ""):      # 空的=開不了暫存資料夾:分級照跑
            for err, want in ((f"別的提醒\n{_GMO_MARK} x\n  怎麼補", True), ("別的錯", False)):
                fake = Path(td) / "py"
                fake.write_text(f"#!/bin/bash\necho '{{\"tier\": \"high\"}}'\nprintf '%s\\n' '{err}' >&2\nexit 1\n", encoding="utf-8")
                fake.chmod(0o755)
                r = subprocess.run(["bash", "-c", "set -uo pipefail\npp_record_block() { echo \"擋下 $1\"; }\n" + part + "\necho \"JSON $pf_json\"\n"], capture_output=True, text=True,
                                   env={**_GEE_CLEAN, "_PP_TMP": tmp, "PY": str(fake), "GRAPHCTL": "x", "_brange": "a..b", "REPO_ROOT": td, "_rref": "refs/tags/v"})
                name = f"{'有' if tmp else '沒有'}暫存資料夾、{'缺內容' if want else '別的錯'}"
                check(f"{name}:分級結果照收", '"tier": "high"' in r.stdout, (r.stdout, r.stderr[-300:]))
                if tmp:
                    check(f"{name}:{'印出來並擋下' if want else '照舊不印、不擋'}", ("擋下 code-loop" in r.stdout) is want and (_GMO_MARK in r.stderr and "怎麼補" in r.stderr) is want and "別的" not in r.stderr, (r.stdout, r.stderr[-300:]))


def t_git_missing_submodule_is_not_missing():
    """子模組那一格記的是別的專案的提交,補齊也不會有:部分複製裡換過子模組的版本不算缺內容(算了的話補齊後照樣永遠推不出去);同一個專案真的缺檔時照樣講。"""
    root, g = _gmo_repo(cut=False)
    for i in "12":
        g("update-index", "--add", "--cacheinfo", "160000," + i * 40 + ",sub"); g("commit", "-qm", "s" + i)
    r0 = _gee_lumos(root, "pitfalls", "--diff", "HEAD~1..HEAD", "--no-lint")
    _gmo_cut(root, g)      # 標成部分複製,一份都沒少
    m = _load_lumos_module()
    r = _gee_lumos(root, "pitfalls", "--diff", "HEAD~1..HEAD", "--no-lint")
    check("只換了子模組的版本:不算缺、結果跟完整的專案一樣", (r.returncode, _GMO_MARK in r.stderr) == (r0.returncode, False), (r.returncode, r0.returncode, r.stderr[-400:]))
    keep, saved = dict(m._GIT_TRACE), {k: os.environ.get(k) for k in _LUMOS_ENTRY_ENV}
    try:
        m._GIT_TRACE.update(path=None)
        m._git_entry_env()
        m._lens_git(root, "show", "HEAD~1:sub")
        raw = Path(m._GIT_TRACE["path"]).read_text(encoding="utf-8")
        check("★前置★ git 真的想補抓過那一格", '"--filter=blob:none"' in raw or "not allowed" in raw, raw[-300:])
        check("那一格不算", m._git_missing_seen() == {}, m._GIT_TRACE["hits"])
        o = g("rev-parse", "HEAD~2:src/a.py").stdout.strip()
        (root / ".git" / "objects" / o[:2] / o[2:]).unlink()
        m._lens_git(root, "show", "HEAD~1:sub"); m._lens_git(root, "show", "HEAD~2:src/a.py"); m._lens_git(root, "show", "HEAD~1:sub")
        check("真的缺的照樣算", len(m._git_missing_seen()) >= 1, m._GIT_TRACE["hits"])
    finally:
        m._GIT_TRACE.clear(); m._GIT_TRACE.update(keep); m._GIT_ENTRY_SAVED.clear()
        for k, v in saved.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)


def _gmo_net_problems(tree):
    """叫 git 的地方跟「准不准連遠端」對不上的:取出本機版本的(取出、開工作樹、還原)要講明是在哪個專案取(部分複製時照留不准連);抓取、拉、複製才照使用者的環境連。"""
    import ast
    out = []
    for line, fn, verb, rest, call in _gee_git_calls(tree):
        env = next((ast.unparse(k.value) for k in (call.keywords if call else ()) if k.arg == "env"), "")
        local = verb in ("checkout", "switch", "restore", "reset") or verb == "worktree" and rest and ast.unparse(rest[0]) == "'add'"
        if "_git_hook_env(" in env and local != ("checkout_in=" in env):
            out.append(f"{line} {fn} {verb}")
        if verb in ("fetch", "pull", "clone", "push") and "_git_hook_env()" not in env and not any(k.arg == "hooks" for k in (call.keywords if call else ())):
            out.append(f"{line} {fn} {verb}")
    return out


_GMO_NET_WORDS = ("fetch", "pull", "clone", "push", "ls-remote", "submodule", "remote-https", "archive")
_GMO_NET_KNOWN = {("evidence_sparse.py", "clone", "clone"),              # 開審查複本:只放行本機檔案
                  ("memory-sweep.py", "_is_pushed", "fetch"),            # 清記憶前查有沒有推上去:本來就要問遠端,照使用者的環境
                  # 下面幾處是認使用者打的指令、認線上事件用的字詞,沒有叫 git
                  ("deploy-verify-hook.py", "<模組>", "fetch"), ("deploy-verify-hook.py", "<模組>", "pull"),
                  ("ci_all_green.py", "<模組>", "push"), ("bypass-ask-hook.py", "<模組>", "push"), ("bypass-ask-hook.py", "_exempt", "push"),
                  ("review_cover.py", "<模組>", "fetch")}                 # 只抓最近歷史時印給人看的修法那一句
_GMO_MAIN_NET = {("_pull_source_or_abort", "pull"), ("cmd_bootstrap", "clone"),      # 使用者叫 Lumos 更新、安裝它自己的來源,不碰眼前這個專案
                 ("cmd_decision_amend", "fetch"),                      # 使用者打的指令本來就要先跟遠端對過才改決策,照他的環境連
                 ("_ss_ask_mains", "ls-remote"),                       # 秘密掃描問遠端主線在哪;只還原使用者自己設的那兩項
                 ("_git_missing_report", "ls-remote")}                 # 只套設定算出網址來印(--get-url),不連線


def _gmo_net_words(tree):
    """配套檔與鉤子裡出現會連線的 git 子命令的地方 → {(函式, 子命令)}。★收所有字面文字,不只直接當參數傳的★:先存進變數、放進清單、
    寫成一整句殼層指令都看得到;說明文字(docstring)不算。"""
    import ast
    own = _gee_owner(tree)
    doc = {id(n.body[0].value) for n in ast.walk(tree) if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and n.body and isinstance(n.body[0], ast.Expr)}
    out = set()
    for n in ast.walk(tree):
        text = n.value if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in doc else \
            "".join(x.value if isinstance(x, ast.Constant) else "x" for x in n.values) if isinstance(n, ast.JoinedStr) else None
        if text:
            hit = {text} & set(_GMO_NET_WORDS) or set(re.findall(r"\bgit\s(?:[^\n|;&]*\s)?(" + "|".join(_GMO_NET_WORDS) + r")\b", text))
            out |= {(own.get(n, "<模組>"), w) for w in hit}
    return out


def _gmo_main_net(tree):
    """主程式裡明寫會連遠端的 git → {(函式, 子命令)}。"""
    return {(fn, verb) for _l, fn, verb, _r, _c in _gee_git_calls(tree) if verb in _GMO_NET_WORDS}


def t_git_missing_other_files_network():
    """跟著主程式跑的配套檔與自動鉤子也掃:會連線的 git 只有列名的這幾處,多一處就紅;開審查複本那一處只放行本機檔案,來源那一側照樣不准補抓。
    翻紅釘:複本那一步不放行 → 複製失敗;來源那一側不關 → 缺的那份從遠端補回來。"""
    import ast
    here = Path(GRAPHCTL).resolve().parent
    dev = {"cloud_run.py", "merge_pr.py", "suite_split.py", "scenario_probe.py", "slim-gen.py", "slim-scan.py"}      # 本 repo 自己的開發工具,不跟著主程式跑
    files = [p for p in (*here.glob("*.py"), *(here / "hooks" / "claude").glob("*.py")) if not p.name.startswith("test_") and p.name not in dev]
    got = {(p.name, *x) for p in files for x in _gmo_net_words(ast.parse(p.read_text(encoding="utf-8")))}
    check("會連線的只有列名的", got == _GMO_NET_KNOWN, sorted(got ^ _GMO_NET_KNOWN))
    check("守衛會紅:包裝換個名字也看得到", _gmo_net_words(ast.parse("def f(x):\n    step(x, 'fetch', 'origin')")) == {("f", "fetch")}, "")
    for bad in ("def f(x):\n    a = ['git', 'fetch']\n    run(a + x)", "def f(x):\n    v = 'fetch'\n    run(['git', v])", "def f(x):\n    run(f'git -C {x} fetch origin', shell=True)", "def f(x):\n    run('cd a; git fetch origin', shell=True)"):
        check(f"守衛會紅:{bad[14:60]!r}", ("f", "fetch") in _gmo_net_words(ast.parse(bad)), _gmo_net_words(ast.parse(bad)))
    root, g = _gmo_repo(cut=False)
    ok = root.parent / f"{root.name}-c1"
    r = _gee_lumos(root, "evidence", "clone", str(ok))
    check("完整的專案:複本開得成", r.returncode == 0 and (ok / "src" / "a.py").is_file(), r.stderr)
    g("tag", "-a", "v1", "-m", "x")
    o = g("rev-parse", "v1").stdout.strip()
    full = root.parent / f"{root.name}-full"
    shutil.copytree(root / ".git", full)
    _gmo_cut(root, g, "v1")
    g("config", "remote.origin.url", str(full))      # 本機路徑:複製那一步放行的正是這一種,所以來源那一側一定要另外關
    old = {**_GEE_CLEAN, "GIT_NO_LAZY_FETCH": "0"}      # 0=跟舊版 git 一樣會補抓
    r = _gee_lumos(root, "evidence", "clone", str(root.parent / f"{root.name}-c3"))
    check("來源缺內容、git 自己預設不補抓:一樣算沒查成,不留下缺一塊的複本", r.returncode != 0 and _GMO_MARK in r.stderr, (r.returncode, r.stderr[-300:]))
    r = _gee_lumos(root, "evidence", "clone", str(root.parent / f"{root.name}-c2"), env=old)
    loose = root / ".git" / "objects" / o[:2] / o[2:]
    packs = list((root / ".git" / "objects" / "pack").glob("*.pack"))
    check("來源缺內容:沒有去它的遠端補回來,算沒查成", r.returncode != 0 and _GMO_MARK in r.stderr and not loose.exists() and not packs, (r.returncode, loose.exists(), packs, r.stderr[-600:]))
    subprocess.run(["git", "-C", str(root), "cat-file", "-e", o], env=old, capture_output=True, check=False)
    check("★前置★ 不關的話真的補得回來", loose.exists() or list((root / ".git" / "objects" / "pack").glob("*.pack")) != [], "")


def t_git_missing_network_only_where_meant():
    """哪裡可以連遠端:掃主程式每一處叫 git 的地方,本機取出的不准連、真的要連的才還原;問遠端主線在哪的那一處只還原使用者自己設的那兩項。"""
    import ast
    tree = ast.parse(Path(GRAPHCTL).read_text(encoding="utf-8"))
    check("每一處都對得上", _gmo_net_problems(tree) == [], _gmo_net_problems(tree))
    check("明寫會連遠端的只有列名的(多一處、少一處都紅:要先想清楚為什麼准)", _gmo_main_net(tree) == _GMO_MAIN_NET, sorted(_gmo_main_net(tree) ^ _GMO_MAIN_NET))
    for bad in ("_lens_git(r, 'fetch', 'origin', hooks=True)", "_lens_git_dl(r, *k, '-c', 'a.b=c', 'fetch', n, hooks=True)", "subprocess.run(['git', '-C', r, 'pull'], env=_git_hook_env())"):
        check(f"守衛會紅:還原了環境也要列名 {bad[:50]}", len(_gmo_main_net(ast.parse(f"def f(r, k, n):\n    {bad}"))) == 1, bad)
    for bad in ("subprocess.run(['git', 'checkout', x], env=_git_hook_env())", "subprocess.run(['git', 'worktree', 'add', x], env=_git_hook_env())", "subprocess.run(['git', 'fetch', x], env=_git_hook_env(checkout_in=x))",
                "subprocess.run(['git', 'clone', x])"):
        check(f"守衛會紅:{bad[15:60]}", len(_gmo_net_problems(ast.parse(f"def f(x):\n    {bad}"))) >= 1, bad)
    m = _load_lumos_module()
    keep, saved, got = dict(m._GIT_TRACE), {k: os.environ.get(k) for k in _LUMOS_ENTRY_ENV}, []
    real = m._ss_spawn_wait
    try:
        for mine in ({}, {"GIT_ALLOW_PROTOCOL": "https"}):
            for k in _LUMOS_ENTRY_ENV:
                os.environ.pop(k, None)
            m._GIT_ENTRY_SAVED.clear()
            os.environ.update(mine)
            m._git_entry_env()
            m._ss_spawn_wait = lambda argv, tmp, name, t, env: (got.append(env), (1, "", ""))[1]
            m._ss_ask_mains(".", "origin", 5)
            add, drop = got[-1]
            check(f"問遠端主線:照使用者原本的({mine or '沒設'})", add.get("GIT_ALLOW_PROTOCOL") == mine.get("GIT_ALLOW_PROTOCOL") and ("GIT_ALLOW_PROTOCOL" in drop) is (not mine), got[-1])
    finally:
        m._ss_spawn_wait = real
        m._GIT_ENTRY_SAVED.clear()
        m._GIT_TRACE.clear(); m._GIT_TRACE.update(keep)
        for k, v in saved.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)


def t_git_missing_hooks_say_so():
    """開場、領席、收工寫法檢查三支收到「缺物件」時真的把話說出來(不只認得字串);別的失敗不說成缺物件。"""
    from types import SimpleNamespace
    from unittest.mock import patch
    en, dl = _load_hook_mod("entry_gmo", "lumos-entry-hook.py"), _load_hook_mod("dlens_gmo", "dispatch-lens-hook.py")
    for err, want in ((_GMO_MARK + " x\n", True), ("別的錯\n", False)):
        with patch.object(en, "_trusted_lumos", lambda: "/x/lumos"), patch.object(en.subprocess, "run", lambda *a, **k: SimpleNamespace(returncode=2, stdout="", stderr=err)):
            said = en._enforcement_line("/tmp") or ""
        check(f"開場:{'講沒查成' if want else '別的失敗不說成缺物件'}", ("部分複製" in said) is want, said)
    out = io.StringIO()
    with patch.object(dl, "_find_lumos_script", lambda: "/x/lumos"), patch.object(dl, "_mark_event", lambda *a: None), patch.object(dl.sys, "stdout", out), \
         patch.object(dl.subprocess, "run", lambda *a, **k: SimpleNamespace(returncode=2, stdout="", stderr=_GMO_MARK + " x\n")):
        rc = dl._claim_codex_seat({"cwd": "/tmp"})
    check("領席:附的說明講部分複製", rc == 0 and "部分複製" in out.getvalue(), out.getvalue()[:300])
    base = Path(tempfile.mkdtemp(prefix="gctl-gmo-stop-")).resolve()
    env, _home, repo, _bin = _slh_env(base)
    _slh_plan(base, {"lint": {"rc": 2, "stdout": "", "stderr": _GMO_MARK + " x\n"}})
    ev = {"session_id": "s", "prompt_id": "p", "cwd": str(repo)}
    _slh_run({"hook_event_name": "UserPromptSubmit", **ev}, env)
    r = _slh_run({"hook_event_name": "Stop", "stop_hook_active": False, **ev}, env)
    check("收工寫法檢查:講部分複製、不擋", r.returncode == 0 and "部分複製" in r.stderr and "block" not in r.stdout and "重跑安裝" not in r.stderr, (r.returncode, r.stderr[-300:]))
