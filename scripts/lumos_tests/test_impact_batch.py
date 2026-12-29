# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_impact_batch:查一支檔的筆記加速([[Projects/查一支檔的筆記加速_計劃]])。由 scripts/test_lumos.py 載入,不單獨執行。
# 「結果不變」那幾題的預期值是手寫的字面值,先在加速前的程式(主線 f56fbe08d)跑過確認是現況;不從新程式算預期。
# ruff: noqa: F821
import contextlib

_IB_CAFE = "src/caf\u00e9.py"          # é 是一個字(NFC)
_IB_CAFE_NFD = "src/cafe\u0301.py"     # 同一個名字拆成 e 加重音


def _ib_repo(notes, files=("src/pay.py", "src/app.py", "lib/app.py", "src/other.py")):
    """{節點名: 正文} → (專案根, 圖譜)。檔案都進 git 索引(裸檔名要在被追蹤的檔裡唯一才算數)。"""
    root = Path(tempfile.mkdtemp(prefix="gctl-ibatch-")).resolve() / "repo"
    for f in files:
        p = root / f
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("line1\nline2\nline3\n", encoding="utf-8")
    vault = root / "docs" / "kg-knowledge"
    for rel, body in notes.items():
        p = vault / (rel + ".md")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(f"---\ntype: system\nstatus: done\n---\n# {rel.rsplit('/', 1)[-1]}\n{body}\n", encoding="utf-8")
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
    return root, vault


_IB_SHAPES = {
    "Systems/完整路徑": "實作在 `src/pay.py`。",
    "Systems/只寫檔名": "實作在 `pay.py`。",
    "Systems/帶行號": "看 `src/pay.py:2`。",
    "Systems/釘提交": "看 `src/pay.py@abc1234:2`。",
    "Systems/程式碼區塊": "```\n`src/pay.py`\n```",
    "Systems/只在網址": "看 `https://x.test/src/pay.py`。",
    "Systems/沒包反引號": "看 src/pay.py 這支。",
    "Systems/加旗標": "跑 `src/pay.py --fast`。",
    "Systems/加子指令": "跑 `src/pay.py doctor`。",
    "Systems/別處同名": "看 `lib/app.py`。",
    "Systems/同名裸寫": "看 `app.py`。",
    "Systems/測試入口": "測試在 `scripts/test_lumos.py`。",
    "Systems/組合字": f"看 `{_IB_CAFE}`。",
    "Systems/拆開的組合字": f"看 `{_IB_CAFE_NFD}`。",
    "Systems/沒提到": "這篇什麼檔都沒寫。",
}


def _ib_shapes_repo():
    return _ib_repo(_IB_SHAPES, ("src/pay.py", "src/app.py", "lib/app.py", "scripts/test_lumos.py",
                                 "scripts/lumos_tests/test_x.py", _IB_CAFE))


def t_impact_fast_lookup_shapes():
    """[S2] 筆記用各種寫法提到一支檔、查的路徑用別種寫法,命中的筆記等於手寫清單。
    應抓到的錯:先看檔名那一步只拿輸入字串比(組合字拆開、反斜線、尾端空白、測試分檔的入口都會漏);關掉「只寫檔名也算」的開關失效。"""
    import os
    m = _load_lumos_inproc()
    root, vault = _ib_shapes_repo()
    full, base = "body-inline-code", "basename-match"
    pay = {"完整路徑": full, "只寫檔名": base, "帶行號": full, "加旗標": full, "加子指令": full}
    cases = [("一般路徑", "src/pay.py", pay),
             ("絕對路徑", str(root / "src/pay.py"), pay),
             ("反斜線", "src\\pay.py", pay),
             ("尾端空白", "src/pay.py ", pay),
             ("有別的同名檔:裸檔名不算", "src/app.py", {}),
             ("別的資料夾那支", "lib/app.py", {"別處同名": full}),
             ("測試分檔查到入口", "scripts/lumos_tests/test_x.py", {"測試入口": full}),
             ("沒人提到", "src/nobody.py", {}),
             ("組合字一個字", _IB_CAFE, {"組合字": full}),
             ("組合字拆開", _IB_CAFE_NFD, {"組合字": full, "拆開的組合字": full})]
    old = os.environ.get("LUMOS_IMPACT_BASENAME_MATCH")
    try:
        for knob in ("1", "0"):
            os.environ["LUMOS_IMPACT_BASENAME_MATCH"] = knob
            env = m.Env(vault)
            for name, q, want in cases:
                want = {f"Systems/{n}.md": h for n, h in want.items() if knob == "1" or h == full}
                shared, alone = dict(m._impact_reverse_lookup(q, env, root)), dict(m._impact_reverse_lookup(q, m.Env(vault), root))
                check(f"開關 {knob}:{name}", shared == want and alone == want, f"共用 {shared}\n單獨 {alone}\n預期 {want}")
    finally:
        os.environ.pop("LUMOS_IMPACT_BASENAME_MATCH", None) if old is None else os.environ.__setitem__("LUMOS_IMPACT_BASENAME_MATCH", old)


def t_impact_lookup_skips_unrelated():
    """[S3] 查一支檔:不含那個檔名的筆記不抽路徑,任何一篇都不核對引用;先查甲再查乙、反過來,答案一樣。
    應抓到的錯:把「這支沒提到」記成「什麼檔都沒提到」,第二支就漏;反查又走回整套核對。"""
    m = _load_lumos_inproc()
    root, vault = _ib_repo({"Systems/甲": "看 `src/pay.py:99`,還有不存在的 `src/gone.py`。", "Systems/乙": "看 `src/other.py`。", "Systems/丙": "沒寫檔。"})
    seen, checked = [], []
    real = {n: getattr(m, n) for n in ("_node_code_ref_tokens", "_validate_repo_ref", "_git_ignored")}
    m._node_code_ref_tokens = lambda text, *a, **k: (seen.append(text.split("# ", 1)[1][0]), real["_node_code_ref_tokens"](text, *a, **k))[1]
    for n in ("_validate_repo_ref", "_git_ignored"):
        setattr(m, n, lambda *a, _n=n, **k: (checked.append(_n), real[_n](*a, **k))[1])
    try:
        env = m.Env(vault)
        a1 = m._impact_reverse_lookup("src/pay.py", env, root)
        check("查甲檔只抽甲那篇、各抽一次", seen == ["甲"], seen)
        b1 = m._impact_reverse_lookup("src/other.py", env, root)
        check("再查乙檔只多抽乙那篇", seen == ["甲", "乙"], seen)
        m._impact_reverse_lookup("src/pay.py", env, root)
        check("同一次查詢問過的不重抽", seen == ["甲", "乙"], seen)
        check("三篇都沒有做引用核對", checked == [], checked)
        env = m.Env(vault)
        b2, a2 = m._impact_reverse_lookup("src/other.py", env, root), m._impact_reverse_lookup("src/pay.py", env, root)
        check("先後順序不影響答案", a1 == a2 == [("Systems/甲.md", "body-inline-code")] and b1 == b2 == [("Systems/乙.md", "body-inline-code")], f"{a1} {a2} {b1} {b2}")
    finally:
        for n, f in real.items():
            setattr(m, n, f)


def t_impact_extracted_basename_in_text():
    """[S10] 抽出來的每個路徑,檔名都在那篇原文裡找得到(先看檔名那一步靠這件事才不會漏)。
    應抓到的錯:日後抽取規則改成命中可以不含檔名(例如支援萬用字元),先看檔名那一步就會安靜漏掉。"""
    m = _load_lumos_inproc()
    repo = Path(GRAPHCTL).resolve().parent.parent
    vaults = [(_ib_shapes_repo())]
    if (repo / "docs" / "lumos-toolchain-knowledge").is_dir():
        vaults.append((repo, repo / "docs" / "lumos-toolchain-knowledge"))
    for root, vault in vaults:
        n, bad, top = 0, [], m._repo_top_dirs(root)
        for p in sorted(vault.rglob("*.md")):
            text = p.read_text(encoding="utf-8-sig", errors="replace")
            for tok in m._impact_ref_tokens(text, root, top)[0] | m._impact_ref_tokens(text, root, top)[1]:
                n += 1
                if not m._impact_text_mentions(text, {Path(tok).name}):
                    bad.append((p.name, tok))
        check(f"{root.name}:{n} 個路徑都找得到檔名", n >= 8 and not bad, bad[:5])


def t_refcheck_split_same_output():
    """[S7] refcheck 拆成「抽路徑」與「核對」兩段後,輸出跟手寫的一樣。
    應抓到的錯:拆的時候漏帶參數(指令只取第一個詞、釘提交、計劃新增、被忽略)或順序變了。"""
    import json as _j
    root, _v = _ib_repo({"Systems/甲": "x"}, ("src/pay.py", "src/app.py"))
    git = ["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.invalid"]
    (root / ".gitignore").write_text("src/run.log\n", encoding="utf-8")
    subprocess.run([*git, "add", "-A"], check=True)
    subprocess.run([*git, "commit", "-qm", "x", "--no-verify"], check=True)
    sha = subprocess.run([*git, "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    md = root / "plan.md"
    md.write_text(f"`src/pay.py` `src/pay.py:2` `src/pay.py:99` `src/gone.py` `src/new.py`(新增) `src/run.log`\n"
                  f"`src/app.py --fast` `src/pay.py@{sha}:3` `src` `src/` `pay.py` `nodir/x.py`\n```\n`src/fence.py`\n```\n", encoding="utf-8")
    r = subprocess.run([sys.executable, GRAPHCTL, "refcheck", str(md), "--repo", str(root), "--json"], capture_output=True, text=True)
    d = _j.loads(r.stdout.strip().splitlines()[-1])
    got = [(c["token"], c["line"], c["status"], c["excerpt"], c.get("dir", False)) for c in d.pop("claims")]
    want = [(f"src/pay.py@{sha}", "3", "ok", "line3", False), ("src/pay.py", "", "ok", "", False), ("src/pay.py", "2", "ok", "line2", False),
            ("src/pay.py", "99", "line_out_of_range", "", False), ("src/gone.py", "", "missing", "", False), ("src/new.py", "", "planned", "", False),
            ("src/run.log", "", "ignored", "", False), ("src/app.py", "", "ok", "", False), ("src/", "", "ok", "", True)]
    check("逐條與順序等於手寫", got == want, f"{got}\n預期 {want}")
    check("統計與離開碼", d == {"missing": 1, "out_of_range": 1, "ok": 5, "planned": 1, "ignored": 1} and r.returncode == 1, f"{d} rc={r.returncode}")


_IB_RANK_NOTES = {
    "Systems/付款": "`src/pay.py` 處理付款 retry 與逾時,付款失敗要重試。",
    "Systems/畫面": "`src/app.py` 與 `src/pay.py` 的畫面,顯示 render 結果。",
    "Systems/其他": "`src/other.py` 清理 cache,也看 `src/pay.py`。[[Systems/付款]]",
    "Systems/鄰居": "render 與 cache 的說明。[[Systems/畫面]]",
    "Systems/無關": "[[Systems/鄰居]]",
}
_IB_RANK_Q = {"src/pay.py": "付款 retry 逾時", "src/app.py": "render 畫面 結果", "src/other.py": "cache 清理 付款"}


def _ib_quiet(fn, *a, **k):
    import contextlib as _cl, io as _io
    out, err = _io.StringIO(), _io.StringIO()
    with _cl.redirect_stdout(out), _cl.redirect_stderr(err):
        rc = fn(*a, **k)
    return rc, out.getvalue(), err.getvalue()


def t_impact_rank_tokenizes_once():
    """[S4] 一次查多支檔,每篇筆記只斷詞一次;每支的排序、分數、命中的詞等於動工前記下的字面值,也等於單獨查。
    應抓到的錯:只存「這次查詢用到的詞」,第二支換了查詢詞就少分;把詞的稀有程度也存起來(它跟候選清單有關)。"""
    import json as _j
    m = _load_lumos_inproc()
    root, vault = _ib_repo(_IB_RANK_NOTES)
    raw = {q: m._rank_score_candidates(m.Env(vault), q, [f"Systems/{n}.md" for n in c]) for q, c in (
        ("付款 retry 逾時", ("付款", "畫面", "其他")), ("render cache", ("付款", "畫面", "其他", "鄰居", "無關")))}
    check("分數與命中的詞等於動工前的字面值", raw == _IB_RANK_RAW, raw)
    real, read = m._rank_fields, []
    m._rank_fields = lambda env, rel: (read.append(rel), real(env, rel))[1]
    try:
        env, got = m.Env(vault), {}
        for f, q in _IB_RANK_Q.items():
            _rc, out, _e = _ib_quiet(m.cmd_impact, f, repo=str(root), as_json=True, ranked=True, payload={"query": q}, preloaded=(vault, env))
            got[f] = _j.loads(out)
        check("每篇恰好斷詞一次", sorted(read) == sorted(set(read)) and len(read) == 5, sorted(read))
    finally:
        m._rank_fields = real
    for f, q in _IB_RANK_Q.items():
        _rc, out, _e = _ib_quiet(m.cmd_impact, f, repo=str(root), as_json=True, ranked=True, payload={"query": q})
        check(f"{f}:一起查等於單獨查,而且有文字分數", got[f] == _j.loads(out) and any(r.get("L") for r in got[f]["results"]), got[f])
        check(f"{f}:排序與分數等於動工前的字面值", [(r["node"], r["score"], r.get("L")) for r in got[f]["results"]] == _IB_RANK_FULL[f],
              [(r["node"], r["score"], r.get("L")) for r in got[f]["results"]])


# 動工前的程式(主線 f56fbe08d)跑出來的,不從新程式更新
_IB_RANK_RAW = {
    "付款 retry 逾時": [("Systems/付款.md", 4.4973, ["付款", "逾時", "retry"]), ("Systems/其他.md", 1.0455, ["付款"]), ("Systems/畫面.md", 0.0, [])],
    "render cache": [("Systems/鄰居.md", 3.2815, ["render", "cache"]), ("Systems/其他.md", 1.4351, ["cache"]), ("Systems/畫面.md", 1.3915, ["render"]),
                     ("Systems/付款.md", 0.0, []), ("Systems/無關.md", 0.0, [])]}
_IB_RANK_FULL = {"src/pay.py": [("Systems/付款.md", 1.0, 1.0), ("Systems/其他.md", 0.4692, 0.2417), ("Systems/畫面.md", 0.3, 0.0)],
                 "src/app.py": [("Systems/畫面.md", 1.0, 1.0)], "src/other.py": [("Systems/其他.md", 1.0, 1.0)]}


def _ib_impact(root, *args, stdin=None):
    return subprocess.run([sys.executable, GRAPHCTL, "impact", "--repo", str(root), *args], input=stdin, capture_output=True, text=True)


def _ib_rows(out):
    import json as _j
    return [_j.loads(ln) for ln in out.strip().splitlines()]


def t_impact_files_stdin():
    """[S5] 一個程序查多支:每項印一行、順序照輸入、內容跟單獨查相同;一項丟例外不影響其他項;輸入不對就擋下。
    應抓到的錯:例外讓整批中斷;重複的檔被合併;舊旗標或不合法輸入被安靜忽略;算完沒立刻送出,被砍時前面的一行都收不到。"""
    import contextlib as _cl, io as _io, json as _j
    m = _load_lumos_inproc()
    root, _vault = _ib_repo(_IB_RANK_NOTES)
    items = [{"file": "src/pay.py", "payload": {"query": "付款 retry 逾時"}}, {"file": "src/app.py"},
             {"file": str(root / "src/other.py"), "incidents_only": True, "不認得的欄位": 1}, {"file": "src/pay.py"}]
    real = m._match_incident_triggers

    def boom(rel, *a, **k):
        if rel == "src/app.py":
            raise RuntimeError("替身丟的例外")
        return real(rel, *a, **k)
    for ranked in (True, False):
        want = []
        for it in items:
            _rc, out, _e = _ib_quiet(m.cmd_impact, it["file"], repo=str(root), as_json=True, ranked=ranked, payload=it.get("payload"),
                                     incidents_only=it.get("incidents_only", False))
            want.append(_j.loads(out.strip().splitlines()[-1]))
        m._match_incident_triggers = boom
        old_in = sys.stdin
        try:
            sys.stdin = _io.StringIO(_j.dumps({"files": items}))
            rc, out, err = _ib_quiet(m.cmd_impact_files, repo=str(root), as_json=True, ranked=ranked)
        finally:
            sys.stdin, m._match_incident_triggers = old_in, real
        rows = _ib_rows(out)
        tag = "排序版" if ranked else "一般版"
        check(f"{tag}:四行、順序照輸入、整批離開碼 0", rc == 0 and [r["file"] for r in rows] == [i["file"] for i in items], f"rc={rc} {rows}")
        check(f"{tag}:丟例外那項 rc 非 0、result 是 null,而且講得出原因", rows[1]["rc"] != 0 and rows[1]["result"] is None and "src/app.py" in err and "替身丟的例外" in err, f"{rows[1]} {err}")
        check(f"{tag}:其他三項等於單獨查", [(r["rc"], r["result"]) for i, r in enumerate(rows) if i != 1] == [(0, w) for i, w in enumerate(want) if i != 1], rows)
        check(f"{tag}:查到的不是空的", bool(want[0].get("results") or want[0].get("homes") or want[0].get("direct")), want[0])
    ok = _j.dumps({"files": [{"file": "src/pay.py"}]})
    r = _ib_impact(root, "--files-stdin", "--json", "--ranked", stdin=ok)
    single = _ib_impact(root, "--file", "src/pay.py", "--json", "--ranked")
    check("從命令列走一次:內容等於 --file 查的", r.returncode == 0 and _ib_rows(r.stdout)[0]["result"] == _ib_rows(single.stdout)[-1], f"{r.stdout} {r.stderr}")
    plain = _ib_rows(r.stdout)[0]["result"]
    for flag in (["--top", "0"], ["--min-score", "9"], ["--depth", "1"]):
        got, want = (_ib_rows(_ib_impact(root, *how, "--json", "--ranked", *flag, stdin=ok).stdout)[-1] for how in (["--files-stdin"], ["--file", "src/pay.py"]))
        check(f"{flag[0]} 有作用,而且跟 --file 帶同一個旗標查的一樣", got["result"] == want and want != plain, f"{got} {want}")
    # --diff 共用同一段查詢,但它遇到例外要整個失敗,不可以安靜少一支(審查會漏看那支檔的合約)
    git = ["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.invalid"]
    subprocess.run([*git, "commit", "-qm", "一", "--no-verify"], check=True)
    for f in ("src/pay.py", "src/app.py"):
        (root / f).write_text("改過\n", encoding="utf-8")
    subprocess.run([*git, "commit", "-qam", "二", "--no-verify"], check=True)
    _rc, out, _e = _ib_quiet(m.cmd_impact_diff, "HEAD~1..HEAD", repo=str(root), as_json=True)
    check("--diff 平常查得到兩支", [x["file"] for x in _j.loads(out)["meta"]["per_file"]] == ["src/app.py", "src/pay.py"], out[-600:])
    m._match_incident_triggers, raised = boom, None
    try:
        _ib_quiet(m.cmd_impact_diff, "HEAD~1..HEAD", repo=str(root), as_json=True)
    except RuntimeError as e:
        raised = e
    finally:
        m._match_incident_triggers = real
    check("--diff 其中一支丟例外:整個失敗,不吞掉", str(raised) == "替身丟的例外", raised)
    bad = [("清單是空的", ["--json"], '{"files": []}'), ("少 file", ["--json"], '{"files": [{"payload": {}}]}'), ("沒帶 --json", [], ok),
           ("跟 --file 一起給", ["--json", "--file", "src/pay.py"], ok), ("跟 --node 一起給", ["--json", "--node", "付款"], ok),
           ("跟 --diff 一起給", ["--json", "--diff", "HEAD"], ok), ("不是 JSON", ["--json"], "x"), ("file 是數字", ["--json"], '{"files": [{"file": 3}]}'),
           ("file 只有空白", ["--json"], '{"files": [{"file": "  "}]}'),
           ("incidents_only 是字串", ["--json"], '{"files": [{"file": "a.py", "incidents_only": "yes"}]}'),
           ("payload 是字串", ["--json"], '{"files": [{"file": "a.py", "payload": "x"}]}'), ("最外層是清單", ["--json"], "[]"),
           ("跟只管單支的 --incidents-only 一起給", ["--json", "--incidents-only"], ok)]
    for name, flags, text in bad:
        old_in, old_argv, buf, err = sys.stdin, sys.argv, _io.StringIO(), _io.StringIO()
        try:
            sys.stdin, sys.argv = _io.StringIO(text), ["lumos", "impact", "--repo", str(root), "--files-stdin", *flags]
            with _cl.redirect_stdout(buf), _cl.redirect_stderr(err):
                try:
                    rc = m.main()
                except SystemExit as e:
                    rc = e.code
        finally:
            sys.stdin, sys.argv = old_in, old_argv
        check(f"擋下:{name}", rc == 2 and not buf.getvalue() and "擋下" in err.getvalue(), f"rc={rc} {buf.getvalue()} {err.getvalue()}")
    empty = Path(tempfile.mkdtemp(prefix="gctl-ibatch-novault-"))
    r = _ib_impact(empty, "--files-stdin", "--json", stdin=ok)
    check("沒有圖譜:整批離開碼 3、不印任何一行", r.returncode == 3 and not r.stdout.strip(), f"{r.returncode} {r.stdout}")


def _ib_stuck_lumos(root, stuck, flag):
    """真的 lumos,只把查 stuck 那支換成留下記號後卡住。回可以直接執行的腳本路徑。"""
    p = root.parent / "stuck_lumos.py"
    p.write_text("import importlib.machinery, importlib.util, pathlib, sys, time\n"
                 f"l = importlib.machinery.SourceFileLoader('_stuck', {str(GRAPHCTL)!r})\n"
                 "m = importlib.util.module_from_spec(importlib.util.spec_from_loader('_stuck', l)); l.exec_module(m)\n"
                 "real = m._match_incident_triggers\n"
                 "def slow(rel, *a, **k):\n"
                 f"    if rel == {stuck!r}:\n        pathlib.Path({str(flag)!r}).touch(); time.sleep(600)\n"
                 "    return real(rel, *a, **k)\n"
                 "m._match_incident_triggers = slow\n"
                 "if __name__ == '__main__':\n    sys.exit(m.main())\n", encoding="utf-8")
    return p


def _ib_run_until(flag, calls):
    """subprocess.run 的替身:子程序真的跑,等到它留下卡住的記號就當成逾時(不靠秒數,機器忙也不會亂紅)。"""
    import time as _t
    real_popen = subprocess.Popen

    def run_(cmd, *a, input=None, timeout=None, **k):
        calls.append(list(cmd))
        text = bool(k.get("text"))
        out = tempfile.TemporaryFile()
        p = real_popen(cmd, stdin=subprocess.PIPE, stdout=out, stderr=subprocess.DEVNULL)
        p.stdin.write(input.encode("utf-8") if isinstance(input, str) else (input or b""))
        p.stdin.close()
        for _ in range(3000):
            if flag.exists() or p.poll() is not None:
                break
            _t.sleep(0.05)
        done = p.poll()
        if done is None:
            p.kill()
        p.wait()
        out.seek(0)
        got = out.read()
        if done is None:
            raise subprocess.TimeoutExpired(cmd, timeout, output=got)
        return subprocess.CompletedProcess(cmd, done, got.decode("utf-8") if text else got, "" if text else b"")
    return run_


def _ib_hook(m, root, files, session, run_=None, lumos=GRAPHCTL, budget=None):
    """用 apply_patch 改 files,跑一次推筆記的掛鉤 → (附上的文字, 記進事件帳的 (種類, 說明) 清單)。"""
    import io as _io, json as _j, os as _os
    from unittest.mock import patch
    cmd = "*** Begin Patch\n" + "".join(f"*** Update File: {f}\n@@\n-1\n+2\n" for f in files) + "*** End Patch"
    pl = {"tool_name": "apply_patch", "tool_input": {"command": cmd}, "cwd": str(root), "session_id": session}
    marks, buf = [], _io.StringIO()
    m._BUDGET_START = None
    with patch.object(m.sys, "stdin", _io.StringIO(_j.dumps(pl))), patch.object(m, "_find_lumos_script", lambda: str(lumos)), \
         patch.dict(_os.environ, {"CLAUDE_PROJECT_DIR": str(root)}), patch.object(m, "_mark_event", lambda k, n: marks.append((k, n))), \
         patch.object(m.subprocess, "run", run_ or subprocess.run), patch.object(m, "APPLY_PATCH_BUDGET_SEC", budget or 120.0), \
         patch.object(m, "_inner_budget", lambda elapsed=0.0, **_k: 120.0 - elapsed), patch.object(m.sys, "stdout", buf):
        rc = m.main()
    assert rc == 0, rc
    out = buf.getvalue()
    return (_j.loads(out)["hookSpecificOutput"]["additionalContext"] if out.strip() else ""), marks


@contextlib.contextmanager
def _ib_clock():
    """可以往前撥的時鐘:回一個 skew(秒),呼叫後 time.monotonic 就多那麼多。拿來驗「上限是剩下的時間」,不必真的等。"""
    import time
    from unittest.mock import patch
    real, ahead = time.monotonic, [0.0]

    def skew(sec):
        ahead[0] += sec
    with patch.object(time, "monotonic", lambda: real() + ahead[0]):
        yield skew


def _ib_session():
    import os as _os
    return "ib-" + _os.urandom(4).hex()


def _ib_cooling(m, root, session, files):
    return [f for f in files if m._ttl_marker_path(session, str(Path(root) / f)).exists()]


_IB_THREE = ("src/pay.py", "src/app.py", "src/other.py")


def t_impact_hook_multi_one_process():
    """[S6] 一次改多支檔:每個工作區只開一個查詢程序;逾時時算好的照推、沒算完的列出來並撤掉冷卻標記;沒跑成的每一種都講原因、記事件帳。
    應抓到的錯:算好的跟著逾時一起丟掉;沒推出東西的檔被冷卻標記鎖二十分鐘;某一種失敗安靜過去。"""
    from unittest.mock import patch
    m = _load_hook_mod("impact_hook_ib", "impact-hook.py")
    root, _vault = _ib_repo(_IB_RANK_NOTES)
    flag, calls, s = root.parent / "stuck", [], _ib_session()
    ctx, marks = _ib_hook(m, root, _IB_THREE, s, _ib_run_until(flag, calls), _ib_stuck_lumos(root, "src/app.py", flag))
    check("卡住:只開一個查詢程序", len(calls) == 1 and "--files-stdin" in calls[0], calls)
    check("卡住:第一支照推", "Systems/付款" in ctx, ctx)
    check("卡住:另外兩支列出來、第一支不列", "src/app.py" in ctx.split("沒查完")[-1] and "src/other.py" in ctx.split("沒查完")[-1]
          and "沒查完" in ctx and "src/pay.py" not in ctx.split("沒查完")[-1], ctx[-400:])
    check("卡住:講逾時、事件帳記 timeout", "查詢逾時" in ctx and [k for k, _n in marks] == ["timeout"], f"{marks} {ctx[-300:]}")
    check("卡住:只有推出去的那支留著冷卻標記", _ib_cooling(m, root, s, _IB_THREE) == ["src/pay.py"], _ib_cooling(m, root, s, _IB_THREE))
    calls2, real = [], subprocess.run
    ctx, marks = _ib_hook(m, root, _IB_THREE, s, lambda cmd, *a, **k: (calls2.append((list(cmd), k.get("input"))), real(cmd, *a, **k))[1])
    sent = __import__("json").loads(next(i for c, i in calls2 if "--files-stdin" in c))["files"]
    check("再改一次:沒推成的兩支整份重查,推過的只查事故", [bool(x.get("incidents_only")) for x in sent] == [True, False, False], sent)
    check("再改一次:兩支都推出來、沒有失敗說明", "Systems/畫面" in ctx and "Systems/其他" in ctx and not marks and "沒跑成" not in ctx, f"{marks} {ctx}")

    # 兩個工作區:各開一個,各用自己的筆記
    wt = root.parent / "wt"
    git = ["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.invalid"]
    real([*git, "commit", "-qm", "x", "--no-verify"], check=True)
    real([*git, "worktree", "add", "-q", str(wt), "-b", "wt"], check=True, capture_output=True)
    (wt / "docs/kg-knowledge/Systems/只在分支.md").write_text("---\ntype: system\nstatus: done\n---\n# 只在分支\n`src/app.py`\n", encoding="utf-8")
    seen = []
    ctx, marks = _ib_hook(m, root, ("src/pay.py", str(wt / "src/app.py"), "src/other.py"), _ib_session(),
                          lambda cmd, *a, **k: (seen.append(list(cmd)), real(cmd, *a, **k))[1])
    imp = [c for c in seen if "impact" in c]
    check("分屬兩個工作區:開兩個,--repo 各是自己的", [c[c.index("--repo") + 1] for c in imp] == [str(root), str(wt)], imp)
    check("分屬兩個工作區:三支都推出來、工作區那支讀自己的筆記", all(n in ctx for n in ("Systems/付款", "Systems/只在分支", "Systems/其他")) and not marks, f"{marks} {ctx}")

    # 其餘用替身:查詢程序回什麼就考什麼
    import json as _j
    def row(f, node="Systems/甲.md", rc=0):
        return _j.dumps({"file": f, "rc": rc, "result": None if rc else {
            "file": f, "results": [{"node": node, "kind": "direct", "pinned": True, "score": 1.0, "contract": "INVARIANT"}], "meta": {}}}, ensure_ascii=False)
    p, a, o = (str(root / f) for f in _IB_THREE)

    def fake(rc, out, timeout=False, exc=None):
        n = []

        def run_(cmd, *_a, **k):
            if "impact" not in cmd:
                return real(cmd, *_a, **k)
            n.append(cmd)
            if exc:
                raise exc
            if timeout:
                raise subprocess.TimeoutExpired(cmd, 1, output=out)
            return subprocess.CompletedProcess(cmd, rc, out, b"")
        return run_, n
    half = (row(p) + "\n" + row(a, "Systems/乙.md")).encode("utf-8")
    half = half[:half.index("乙".encode("utf-8")) + 1]      # 停在「乙」這個字的第一個位元組
    all3 = "\n".join((row(p), row(a), row(o))).encode("utf-8") + b"\n"
    for name, runner, pushed, listed, why, kind in (
            ("第二行停在一個中文字中間", fake(0, half, timeout=True), [0], [1, 2], "查詢逾時", "timeout"),
            ("逾時而且什麼都沒收到", fake(0, None, timeout=True), [], [0, 1, 2], "查詢逾時", "timeout"),
            ("程式開不起來", fake(0, b"", exc=OSError("x")), [], [0, 1, 2], "啟動失敗", "error"),
            ("整批離開碼 1、只收到一支", fake(1, (row(p) + "\n").encode()), [0], [1, 2], "結束碼 1", "error"),
            ("整批離開碼 1、但三支都收到", fake(1, all3), [0, 1, 2], [], None, None),
            ("整批離開碼 2、但已經收到一支(不是舊版,不重查)", fake(2, (row(p) + "\n").encode()), [0], [1, 2], "結束碼 2", "error"),
            ("整批離開碼 3", fake(3, b""), [], [0, 1, 2], "找不到圖譜", "error"),
            ("離開碼 0 卻少一行", fake(0, (row(p) + "\n" + row(a) + "\n").encode()), [0, 1], [2], "讀不懂", "error"),
            ("中間一行讀不懂", fake(0, (row(p) + "\n{壞\n" + row(o) + "\n").encode()), [0, 2], [1], "讀不懂", "error"),
            ("某一行的檔名對不上", fake(0, (row(p) + "\n" + row(o) + "\n" + row(o) + "\n").encode()), [0, 2], [1], "讀不懂", "error"),
            ("某一項 rc 非 0", fake(0, (row(p) + "\n" + row(a, rc=5) + "\n" + row(o) + "\n").encode()), [0, 2], [1], "結束碼 5", "error")):
        s = _ib_session()
        ctx, marks = _ib_hook(m, root, _IB_THREE, s, runner[0], "/bin/true")
        tail = ctx.split("沒查完")[-1] if "沒查完" in ctx else ""
        check(f"{name}:只開一個程序", len(runner[1]) == 1, runner[1])
        check(f"{name}:只有推出去的留冷卻標記", _ib_cooling(m, root, s, _IB_THREE) == [_IB_THREE[i] for i in pushed], _ib_cooling(m, root, s, _IB_THREE))
        check(f"{name}:沒查完的列出來", [f for f in _IB_THREE if f in tail] == [_IB_THREE[i] for i in listed], ctx[-400:])
        check(f"{name}:" + (f"講「{why}」、事件帳記 {kind}" if why else "沒有失敗說明"), [k for k, _n in marks] == ([kind] if kind else [])
              and (why in ctx if why else "沒跑成" not in ctx), f"{marks} {ctx[-400:]}")
    s = _ib_session()
    none = _j.dumps({"file": p, "rc": 0, "result": {"file": p, "results": [], "meta": {}}})
    ctx, marks = _ib_hook(m, root, _IB_THREE, s, fake(0, (none + "\n" + row(a) + "\n" + row(o) + "\n").encode())[0], "/bin/true")
    check("查到空的:撤標記、不算失敗、不列名", _ib_cooling(m, root, s, _IB_THREE) == ["src/app.py", "src/other.py"] and not marks and "沒查完" not in ctx, f"{marks} {ctx}")
    bare = root.parent / "沒有圖譜"
    (bare / "src").mkdir(parents=True)
    for f in _IB_THREE:
        (bare / f).write_text("x\n", encoding="utf-8")
    ctx, marks = _ib_hook(m, bare, _IB_THREE, _ib_session(), fake(3, b"")[0], "/bin/true")
    check("沒有圖譜的專案:不出聲、不列名", ctx == "" and not marks, f"{marks} {ctx}")

    # 時間上限與查詢內容真的有交給查詢程序(替身不會自己逾時,少給時間上限時別題照綠)
    def limits(budget):
        got = []

        def run_(cmd, *_a, **k):
            if "impact" not in cmd:
                return real(cmd, *_a, **k)
            got.append((k.get("timeout"), _j.loads(k["input"])["files"]))
            skew(7)      # 這一組用掉 7 秒
            return subprocess.CompletedProcess(cmd, 0, b"".join(row(x["file"]).encode() + b"\n" for x in got[-1][1]), b"")
        with _ib_clock() as skew, patch.object(m, "extract_delta_query", lambda _pl: "改動的字"):
            _ib_hook(m, root, ("src/pay.py", str(wt / "src/app.py")), _ib_session(), run_, "/bin/true", budget=budget)
        return got
    got = limits(60.0)
    check("兩個工作區都給時間上限:不超過多檔總預算,第二組要扣掉第一組用掉的", len(got) == 2 and all(isinstance(t, float) for t, _f in got)
          and 0 < got[0][0] <= 60.0 and 0 < got[1][0] <= got[0][0] - 7, [t for t, _f in got])
    check("改動文字有送到每一項", [x["payload"].get("query") for _t, fs in got for x in fs] == ["改動的字"] * 2, got)
    got = limits(900.0)
    check("總預算很大時,時間上限不超過掛鉤自己剩的時間,也要扣掉用掉的", len(got) == 2 and all(isinstance(t, float) for t, _f in got)
          and 0 < got[0][0] <= 120.0 and 0 < got[1][0] <= got[0][0] - 7, [t for t, _f in got])


def t_impact_hook_old_lumos_fallback():
    """[S9] 遇到不認得新旗標的舊 lumos:改回一支一支查;整份查還是只查事故沿用認領時算好的;每次都用掉大半預算時至少推出第一支。
    應抓到的錯:重判冷卻時看到自己剛寫的標記,誤以為在冷卻中,整批只查事故。"""
    import json as _j
    m = _load_hook_mod("impact_hook_ib2", "impact-hook.py")
    root, _vault = _ib_repo(_IB_RANK_NOTES)
    fake = root.parent / "old_lumos.py"
    log = root.parent / "calls.txt"
    fake.write_text("import json, sys, time\n"
                    f"open({str(log)!r}, 'a').write(json.dumps(sys.argv[1:]) + '\\n')\n"
                    "if '--files-stdin' in sys.argv: sys.exit(2)\n"
                    "f = sys.argv[sys.argv.index('--file') + 1]\n"
                    "time.sleep(float(__import__('os').environ.get('IB_SLEEP', '0')))\n"
                    "print(json.dumps({'file': f, 'results': [{'node': 'Systems/' + f.rsplit('/', 1)[-1] + '.md', 'kind': 'direct', 'pinned': True, 'score': 1.0, 'contract': 'INVARIANT'}], 'meta': {}}))\n",
                    encoding="utf-8")
    s = _ib_session()
    m._ttl_mark(s, str(root / "src/app.py"))
    ctx, marks = _ib_hook(m, root, _IB_THREE, s, None, fake)
    calls = [_j.loads(x) for x in log.read_text(encoding="utf-8").splitlines()]
    check("先試一次新旗標,再一支一支查", ["--files-stdin" in c for c in calls] == [True, False, False, False], calls)
    check("只有本來就在冷卻中的那支帶「只查事故」", ["--incidents-only" in c for c in calls[1:]] == [False, True, False], calls)
    check("三支都推出來、不算失敗", all(f"Systems/{Path(f).name}" in ctx for f in _IB_THREE) and not marks, f"{marks} {ctx}")
    log.unlink()
    import os as _os
    from unittest.mock import patch
    s = _ib_session()
    with patch.dict(_os.environ, {"IB_SLEEP": "6"}):       # 預算 10 秒的六成;第二支開始時剩不到 4 秒,會逾時或輪不到
        ctx, marks = _ib_hook(m, root, _IB_THREE, s, None, fake, budget=10.0)
    tail = ctx.split("沒查完")[-1] if "沒查完" in ctx else ""
    check("每支都用掉六成預算:至少推出第一支", "Systems/pay.py" in ctx and _ib_cooling(m, root, s, _IB_THREE) == ["src/pay.py"], ctx)
    check("每支都用掉六成預算:沒輪到的列出來", "src/app.py" in tail and "src/other.py" in tail and "src/pay.py" not in tail, ctx[-400:])
    check("每支都用掉六成預算:剩不到 3 秒就不再開程序", "src/other.py" not in log.read_text(encoding="utf-8"), log.read_text(encoding="utf-8"))

    # 兩個工作區,查詢換成立刻回的替身
    wt, real, seen = root.parent / "wt2", subprocess.run, []
    git = ["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.invalid"]
    real([*git, "commit", "-qm", "x", "--no-verify"], check=True)
    real([*git, "worktree", "add", "-q", str(wt), "-b", "wt2"], check=True, capture_output=True)
    files = ("src/pay.py", str(wt / "src/app.py"))

    def old(cmd, *a, **k):
        if "impact" not in cmd:
            return real(cmd, *a, **k)
        seen.append("新旗標" if "--files-stdin" in cmd else Path(cmd[cmd.index("--file") + 1]).name)
        if seen[-1] == "新旗標":
            return subprocess.CompletedProcess(cmd, 2, b"", b"")
        return subprocess.CompletedProcess(cmd, 0, _j.dumps({"results": [{"node": f"Systems/{seen[-1]}.md", "kind": "direct", "pinned": True, "score": 1.0,
                                                                         "contract": "INVARIANT"}], "meta": {}}), "")
    ctx, marks = _ib_hook(m, root, files, _ib_session(), old, "/bin/true")
    check("舊版、兩個工作區:新旗標只試一次", seen == ["新旗標", "pay.py", "app.py"] and not marks and "Systems/pay.py" in ctx and "Systems/app.py" in ctx, f"{seen} {ctx}")
    seen.clear()
    ctx, marks = _ib_hook(m, root, files, _ib_session(), old, "/bin/true", budget=1.0)
    check("一開始就剩不到 3 秒:第一支照查照推,第二個工作區不開、列出來", seen == ["新旗標", "pay.py"] and "Systems/pay.py" in ctx
          and "src/app.py" in ctx.split("沒查完")[-1] and "沒查完" in ctx, f"{seen} {ctx}")


def t_dispatch_lens_spec_one_process():
    """[S11] 設計審的派工附筆記:計劃提到多支檔只開一個查詢程序,附的節點跟逐支查一樣;卡住時收到幾支附幾支,其餘列為略過。
    應抓到的錯:卡住一支就整批丟掉;某一支查失敗被當成「沒牽到任何節點」。"""
    import json as _j
    m = _load_lumos_inproc()
    root, vault = _ib_repo({"Systems/甲篇": "`src/pay.py`", "Systems/乙篇": "`src/app.py`", "Systems/丙篇": "`src/other.py`", "Systems/無關篇": "沒寫檔"})
    plan = vault / "Projects" / "甲_計劃.md"
    plan.parent.mkdir(parents=True)
    plan.write_text("---\ntype: project\nstatus: doing\n---\n# 甲\n改 `src/pay.py`、`src/app.py`、`src/other.py`。\n", encoding="utf-8")
    real, calls = subprocess.run, []

    def lens(run_):
        calls.clear()
        subprocess.run = run_
        try:
            _rc, out, _err = _ib_quiet(m.cmd_dispatch_lens_spec, str(plan), repo=str(root), as_json=True)
        finally:
            subprocess.run = real
        return _j.loads(out.strip().splitlines()[-1])
    limits = []

    def watch(cmd, *a, **k):
        if "impact" in cmd:
            calls.append(list(cmd))
            limits.append(k.get("timeout"))
        return real(cmd, *a, **k)
    landing = m._nodehome_landing_sizes
    with _ib_clock() as skew:
        m._nodehome_landing_sizes = lambda *a, **k: (landing(*a, **k), skew(7))[0]      # 查詢之前的步驟用掉 7 秒
        try:
            d = lens(watch)
        finally:
            m._nodehome_landing_sizes = landing
    check("查詢程序的時間上限是整個鏡頭剩下的預算", len(limits) == 1 and isinstance(limits[0], float) and 0 < limits[0] <= m._LENS_SPEC_BUDGET - 7, limits)
    def nodes(d):
        return [n for n in ("甲篇", "乙篇", "丙篇", "無關篇") if f"Systems/{n}" in d["text"]]
    check("只開一個程序、三支都查到、沒有略過", len(calls) == 1 and nodes(d) == ["甲篇", "乙篇", "丙篇"] and d["skipped_files"] == [], f"{len(calls)} {d}")
    flag = root.parent / "stuck2"
    stuck = _ib_stuck_lumos(root, "src/app.py", flag)
    until = _ib_run_until(flag, calls)

    def swap(cmd, *a, **k):
        if "impact" not in cmd:
            return real(cmd, *a, **k)
        subprocess.run = real
        return until([cmd[0], str(stuck), *cmd[2:]], *a, **k)
    d = lens(swap)
    check("第二支卡住:附第一支的、略過另外兩支", len(calls) == 1 and nodes(d) == ["甲篇"] and d["skipped_files"] == ["src/app.py", "src/other.py"], d)

    def second(change):
        def run_(cmd, *a, **k):
            r = real(cmd, *a, **k)
            if "impact" in cmd:
                rows = r.stdout.splitlines()
                rows[1] = _j.dumps({**_j.loads(rows[1]), **change}).encode()
                r.stdout = b"\n".join(rows) + b"\n"
            return r
        return run_
    for name, change in (("回 null", {"rc": 1, "result": None}), ("離開碼 0 卻是 null", {"result": None}), ("結果是清單", {"result": []}), ("結果是字串", {"result": "x"}), ("離開碼非 0", {"rc": 1}), ("檔名對不上", {"file": "src/沒問的.py"})):
        d = lens(second(change))
        check(f"第二支{name}:只略過它,另外兩支照附", d["skipped_files"] == ["src/app.py"] and nodes(d) == ["甲篇", "丙篇"], d)

    def broken(cmd, *a, **k):
        if "impact" in cmd:
            raise OSError("替身:開不起來")
        return real(cmd, *a, **k)
    d = lens(broken)
    check("程式開不起來:三支都列為略過", d["skipped_files"] == ["src/pay.py", "src/app.py", "src/other.py"] and nodes(d) == [], d)
