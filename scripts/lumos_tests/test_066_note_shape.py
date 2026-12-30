# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_066_note_shape:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 代碼審修正關卡第0步(Projects/代碼審修正關卡第0步_計劃)的測試夾具與條款測試 ──
_FC_RUNNER = '''import importlib.util, os, sys
name = sys.argv[sys.argv.index("-k") + 1]
log = os.environ.get("FC_LOG")
if log:
    with open(log, "a", encoding="utf-8") as fh:
        fh.write(f"cwd={os.getcwd()} link={os.path.islink('node_modules')}\\n")
spec = importlib.util.spec_from_file_location("tx", os.path.join("tests", "test_x.py"))
m = importlib.util.module_from_spec(spec)
sys.path.insert(0, os.getcwd())
spec.loader.exec_module(m)
sel = sorted(n for n in dir(m) if n.startswith("t_") and name in n)
print(f"lumos 測試({sum(getattr(getattr(m, n), 'cases', 1) for n in sel)} 案例)")
if not sel:
    print(f"選中 0 個測試: {name}")
    sys.exit(1)
bad = 0
for n in sel:
    try:
        getattr(m, n)()
        print(f"ok {n}")
    except Exception as e:
        bad += 1
        print(f"FAIL {n} {e!r}")
print(f"{len(sel) - bad} passed, {bad} failed")
sys.exit(1 if bad else 0)
'''


def _fc_git(root, *a):
    import subprocess as sp
    return sp.run(["git", "-C", str(root), *a], capture_output=True, text=True)


def _fc_env(prod_fix=True, tests_extra="", contract=False, base_files=None):
    """合成 code- 迴圈:base 提交 clamp 沒上限;修正後提交加上上限 + 測試。回 (root, v, base, head)。"""
    root = Path(tempfile.mkdtemp(prefix="gctl-fc-"))
    _fc_git(root, "init", "-q"); _fc_git(root, "config", "user.email", "t@t.t"); _fc_git(root, "config", "user.name", "t")
    (root / "run.py").write_text(_FC_RUNNER, encoding="utf-8")
    (root / "tests").mkdir()
    (root / "prod.py").write_text("def clamp(n):\n    return n\n", encoding="utf-8")
    (root / "tests" / "test_x.py").write_text("import prod\n\ndef t_old_ok():\n    assert prod.clamp(1) == 1\n", encoding="utf-8")
    (root / ".lumos").mkdir()
    (root / ".lumos" / "config.json").write_text(
        '{"test_profile": "python", "test": {"run_cmd": "python3 run.py -k {method}"}}', encoding="utf-8")
    v = root / "docs" / "kg-knowledge"
    (v / "Systems").mkdir(parents=True)
    (v / "MOC").mkdir()
    (v / "MOC" / "i.md").write_text("---\ntype: moc\n---\n", encoding="utf-8")
    if contract:
        (v / "Systems" / "Clamp.md").write_text(
            "---\ntype: system\nstatus: doing\nsummary: |-\n"
            "  KEY:★INVARIANT★ clamp 上限恆為 5 [test:t_inv_cap] [audit:x/2026-10-02]\n  DEP:`prod.py`\n---\n# Clamp\n主邏輯在 `prod.py`。\n",
            encoding="utf-8")
    for _bf, _bt in (base_files or {}).items():
        (root / _bf).write_text(_bt, encoding="utf-8")
    _fc_git(root, "add", "-A"); _fc_git(root, "commit", "-qm", "base")
    base = _fc_git(root, "rev-parse", "HEAD").stdout.strip()
    if prod_fix:
        (root / "prod.py").write_text("def clamp(n):\n    return min(n, 5)\n", encoding="utf-8")
    (root / "tests" / "test_x.py").write_text(
        "import prod\n\ndef t_old_ok():\n    assert prod.clamp(1) == 1\n\n"
        "def t_clamp_cap():\n    assert prod.clamp(9) == 5\n" + tests_extra, encoding="utf-8")
    _fc_git(root, "add", "-A"); _fc_git(root, "commit", "-qm", "fix")
    head = _fc_git(root, "rev-parse", "HEAD").stdout.strip()
    return root, v, base, head


def _fc_lum(root, v, *a, env_extra=None):
    import subprocess as sp, os
    e = {k: val for k, val in os.environ.items() if not k.startswith("LUMOS_SKIP_")}   # 外面設的跳過變數不准滲進來(r1 通才B F3)
    if env_extra:
        e.update(env_extra)
    return sp.run([sys.executable, GRAPHCTL, "--vault", str(v), *a], capture_output=True, timeout=150, text=True, cwd=root, env=e)


def _fc_ledger(root, v, loop="code-fx", rnd="r1", findings="f1", folded="f1", kinds=None, sevs=None, severity="major", extra=()):
    """記一筆載體席(帶 --findings-set)。"""
    d = root / "docs"
    rep = d / f"rep-{rnd}.md"
    ids = [x for x in findings.split(",") if x]
    rep.write_text(f"severity: {severity}\n" + "".join(f"## {i}\nseverity: {severity}\n" for i in ids) + "引句:「這是修正關卡載體可核對的完整凍結材料」\n", encoding="utf-8")
    snap = d / f"snap-{rnd}.patch"
    snap.write_text("這是修正關卡載體可核對的完整凍結材料\n", encoding="utf-8")
    args = ["canary", "record", "none", "--loop", loop, "--round", rnd, "--auditor", "s1-sonnet", "--severity", severity,
            "--findings", str(len(ids)), "--report", str(rep), "--snapshot", str(snap), "--tier", "standard",
            "--findings-set", findings, "--folded-set", folded, "--refuted-set", "none", *extra]
    for k, val in (kinds or {}).items():
        args += ["--finding-kind", f"{k}={val}"]
    for k, val in (sevs or {}).items():
        args += ["--finding-severity", f"{k}={val}"]
    r = _fc_lum(root, v, *args)
    assert r.returncode == 0, r.stderr
    return r


def _fc_record(root, base, groups, loop="code-fx", rnd="r1"):
    import json as _j
    d = root / "governance" / "review-reports" / loop
    d.mkdir(parents=True, exist_ok=True)
    p = d / f"{rnd}-fix.json"
    p.write_text(_j.dumps({"base": base, "groups": groups}, ensure_ascii=False), encoding="utf-8")
    return p


def _fc_group(gid="G1", cat="boundary", findings=("f1",), at="prod.py:clamp", tests=("t_clamp_cap",), **kw):
    g = {"id": gid, "category": cat, "findings": list(findings),
         "paths": [{"at": at, "status": "fixed", "tests": list(tests)}]}
    g.update(kw)
    return g


def _fc_check(root, v, *extra, rnd="r1", loop="code-fx", env_extra=None):
    return _fc_lum(root, v, "loop", "fix-check", loop, "--round", rnd, *extra, env_extra=env_extra)


def _fc_events(root):
    import json as _j
    p = root / "docs" / ".governance-log.jsonl"
    if not p.is_file():
        return []
    return [d for d in (_j.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()) if d.get("gate") == "fix-check"]


def t_fix_check_record_complete():
    """[S1] 紀錄完整:漏收折入的發現、類別不在清單、fixed 沒測試、unaffected 沒理由、函式段空或找不到、fixed 的檔沒改過
    (含中文檔名)、at 是資料夾或含 ..、測試名含 ] 或 , 都回 1 並全部列出;fixed 的檔修正後已刪掉不驗函式段;
    web:t_x 與中間有空白的測試名過得了格式檢查;spec/process 類的折入不用落在組裡。"""
    root, v, base, head = _fc_env(base_files={"gone.py": "y = 1\n"})
    (root / "中文.py").write_text("x = 1\n", encoding="utf-8")
    (root / "gone.py").unlink()
    _fc_git(root, "add", "-A")
    _fc_git(root, "commit", "-qm", "more + rm gone")
    _fc_ledger(root, v, findings="f1,f2,f3", folded="f1,f2,f3", kinds={"f1": "code", "f2": "code", "f3": "spec"})
    groups = [
        _fc_group("G1", cat="weird", findings=["f1"]),
        {"id": "G2", "category": "path", "findings": [], "paths": [
            {"at": "prod.py:clamp", "status": "fixed", "tests": []},
            {"at": "prod.py:nosuchfn", "status": "unaffected", "reason": ""},
            {"at": "prod.py:", "status": "fixed", "tests": ["t_clamp_cap"]},
            {"at": "run.py:sys", "status": "fixed", "tests": ["t_clamp_cap"]},
            {"at": "tests:x", "status": "unaffected", "reason": "這是資料夾不是檔"},
            {"at": "../prod.py:clamp", "status": "unaffected", "reason": "路徑爬出去"},
            {"at": "prod.py:clamp", "status": "fixed", "tests": ["a]b", "a,b"]},
            {"at": "gone.py:whatever", "status": "fixed", "tests": ["t_clamp_cap"]},
            {"at": "中文.py:x", "status": "fixed", "tests": ["web:t_x", "t clamp"]},
            {"at": "lnk.py:x", "status": "unaffected", "reason": "連結指到別的檔"},
        ]},
    ]
    import os as _os
    _os.symlink("中文.py", root / "lnk.py")
    _fc_git(root, "add", "-A"); _fc_git(root, "commit", "-qm", "link")
    _fc_record(root, base, groups)
    r = _fc_check(root, v)
    out = r.stdout
    check("①回 1", r.returncode == 1, f"rc={r.returncode} {r.stderr[-300:]}")
    check("②漏收 f2 寫出 id", "發現 f2 折入了" in out, out[-1500:])
    check("③spec 類 f3 不要求落在組裡", "發現 f3" not in out and "f3" in out, out[-1500:])
    check("④類別不在清單", "'weird' 不在固定清單" in out, out[-1500:])
    check("⑤fixed 沒測試", "fixed 至少要列一支測試" in out, out[-1500:])
    check("⑥unaffected 沒理由", "unaffected 要寫理由" in out, out[-1500:])
    check("⑦函式段空", "兩段都不能是空的" in out, out[-1500:])
    check("⑧fixed 的檔沒改過", "run.py 在 base..修正後 沒有改動" in out, out[-1500:])
    check("⑨at 是資料夾", "tests 在修正後的提交裡不是一般檔" in out, out[-1500:])
    check("⑩含 ..", "不能含 .." in out, out[-1500:])
    check("⑪測試名含 ] 與 ,", "'a]b'" in out and "'a,b'" in out, out[-1500:])
    check("⑫找不到函式段", "找不到 'nosuchfn'" in out, out[-1500:])
    check("⑬已刪掉的 fixed 檔不驗函式段", "gone.py" not in out, out[-1500:])
    check("⑮at 是符號連結判不過", "lnk.py 在修正後的提交裡不是一般檔(link)" in out, out[-1500:])
    check("⑭中文檔名認得改動、web:t_x 與空白名過格式", "中文.py 在 base..修正後 沒有改動" not in out
          and "'web:t_x'" not in out and "'t clamp'" not in out, out[-1500:])


def t_fix_check_bad_input():
    """[S2] 回 2 不寫事件:非 code- 迴圈、輪次含 / 或 ..、紀錄不是合法 JSON 或超過上限、base 轉不成提交(含 -x)、
    樹裡設定讀不懂(含 load_platforms 丟例外);平台釘不住只印說明、照常驗;主工作目錄有沒提交改動照常驗並列出;
    樹裡的設定檔不被改寫。"""
    import json as _j
    root, v, base, head = _fc_env()
    _fc_ledger(root, v)
    _fc_ledger(root, v, loop="plain-loop")
    rp = _fc_record(root, base, [_fc_group()])
    r = _fc_check(root, v, loop="plain-loop")
    check("①非 code- 迴圈 rc2", r.returncode == 2 and "code-" in r.stderr, f"rc={r.returncode} {r.stderr[:200]}")
    for bad in ("r1/x", "..", "r1\x01"):
        r = _fc_check(root, v, rnd=bad)
        check(f"②輪次 {bad!r} rc2", r.returncode == 2, f"rc={r.returncode}")
    r = _fc_check(root, v, loop="code-a/b")
    check("②迴圈編號含 / rc2", r.returncode == 2, f"rc={r.returncode}")
    for nul in ({"base": base + "\u0000x", "groups": [_fc_group()]}, {"base": base, "groups": [_fc_group(at="pro\u0000d.py:clamp")]}):
        rp.write_text(_j.dumps(nul), encoding="utf-8")
        r = _fc_check(root, v)
        check("②紀錄含空字元 rc2(不是當掉)", r.returncode == 2 and "空字元" in r.stderr, f"rc={r.returncode} {r.stderr[-200:]}")
    rp.write_text('{"base": "' + base + '", "groups": [{"id": "G1", "category": "boundary", "findings": ["f1"], '
                  '"paths": [{"at": "prod.py:clamp", "status": "fixed", "tests": ["t_\\ud800x"]}]}]}', encoding="utf-8")
    r = _fc_check(root, v)
    check("②紀錄含孤立代理字元 rc2(不是當掉)", r.returncode == 2 and "UTF-8" in r.stderr, f"rc={r.returncode} {r.stderr[-200:]}")
    rp.write_text("{not json", encoding="utf-8")
    r = _fc_check(root, v)
    check("③紀錄不是合法 JSON rc2", r.returncode == 2 and "讀不懂" in r.stderr, r.stderr[:200])
    rp.write_text(_j.dumps({"base": base, "groups": [_fc_group(tests=[f"t{i}" for i in range(201)])]}), encoding="utf-8")
    r = _fc_check(root, v)
    check("④測試名超過上限 rc2", r.returncode == 2 and "上限" in r.stderr, r.stderr[:200])
    for b in ("nosuchrev", "-x", ""):
        _fc_record(root, b, [_fc_group()])
        r = _fc_check(root, v)
        check(f"⑤base {b!r} rc2", r.returncode == 2 and "轉不成" in r.stderr, f"rc={r.returncode} {r.stderr[:200]}")
    check("⑥回 2 都不寫事件", not _fc_events(root), str(_fc_events(root))[:200])
    ok_note = [_fc_group(cat="other", note="紀錄含 \\u0000 字樣時回 2")]
    rp.write_text(_j.dumps({"base": base, "groups": ok_note}, ensure_ascii=False), encoding="utf-8")
    r = _fc_check(root, v)
    check("⑥b note 裡寫字面的反斜線 u0000 不算空字元", r.returncode != 2, f"rc={r.returncode} {r.stderr[-200:]}")
    _fc_record(root, base, [_fc_group()])
    cfg = root / ".lumos" / "config.json"
    cfg.write_text('{"default_platform": "ios", "platforms": {"web": {"profile": "python", "root": ".", "run_cmd": "python3 run.py -k {method}"}}}', encoding="utf-8")
    _fc_git(root, "commit", "-qam", "bad cfg")
    r = _fc_check(root, v)
    check("⑦預設平台不在清單 → 樹裡設定讀不懂 rc2", r.returncode == 2 and "設定讀不懂" in r.stderr, f"rc={r.returncode} {r.stderr[:300]}")
    cfg.write_text(_j.dumps({"default_platform": "py", "platforms": {
        "py": {"profile": "python", "root": ".", "run_cmd": "python3 run.py -k {method}"},
        "mae": {"profile": "python", "root": ".maestro", "run_cmd": "true"}}}), encoding="utf-8")
    _fc_git(root, "commit", "-qam", "multi cfg")
    (root / ".maestro").mkdir()
    before = _fc_git(root, "show", "HEAD:.lumos/config.json").stdout
    (root / "prod.py").write_text("def clamp(n):\n    return min(n, 5)  # dirty\n", encoding="utf-8")
    r = _fc_check(root, v)
    check("⑧沒進版控的平台只印「釘不住版本」、照常驗", r.returncode == 0 and "平台 mae 釘不住版本" in r.stdout, f"rc={r.returncode} {r.stdout[-600:]} {r.stderr[-300:]}")
    check("⑨主工作目錄沒提交的改動照常驗並列出", "prod.py" in r.stdout and "沒提交的改動不算" in r.stdout, r.stdout[-600:])
    check("⑩樹裡的設定檔不被改寫(提交裡那份沒變)", _fc_git(root, "show", "HEAD:.lumos/config.json").stdout == before, "")
    # 絕對路徑的平台根(解析出來在主工作目錄、不在樹裡)、子模組當平台根:紀錄用到它們 → 第 3 項判「釘不住版本」
    (root / "prod.py").write_text("def clamp(n):\n    return min(n, 5)\n", encoding="utf-8")
    sub_sha = _fc_git(root, "rev-parse", "HEAD").stdout.strip()
    _fc_git(root, "update-index", "--add", "--cacheinfo", f"160000,{sub_sha},subm")
    cfg.write_text(_j.dumps({"default_platform": "py", "platforms": {
        "py": {"profile": "python", "root": ".", "run_cmd": "python3 run.py -k {method}"},
        "abs": {"profile": "python", "root": str(root), "run_cmd": "python3 run.py -k {method}"},
        "sm": {"profile": "python", "root": "subm", "run_cmd": "python3 run.py -k {method}"}}}), encoding="utf-8")
    _fc_git(root, "add", ".lumos/config.json"); _fc_git(root, "commit", "-qm", "abs+submodule")
    _fc_record(root, base, [_fc_group(tests=["abs:t_clamp_cap", "sm:t_clamp_cap"])])
    r = _fc_check(root, v)
    check("⑪絕對路徑的平台根:釘不住版本,紀錄用到 → 第 3 項判不過", r.returncode == 1 and "平台 abs 釘不住版本:平台根在樹外" in r.stdout
          and "abs:t_clamp_cap:平台 abs 釘不住版本" in r.stdout,
          f"rc={r.returncode} {r.stdout[-800:]} {r.stderr[-200:]}")
    check("⑫子模組當平台根:釘不住版本", "平台 sm 釘不住版本:平台根是子模組" in r.stdout, r.stdout[-800:])


def t_fix_check_test_must_exist():
    """[S3] 紀錄裡的測試名在樹的測試索引裡找不到(或只在原始碼文字裡出現)→ 回 1 並寫出名字。"""
    root, v, base, head = _fc_env(tests_extra="\nNAME = 't_only_in_text'\n")
    _fc_ledger(root, v)
    _fc_record(root, base, [_fc_group(tests=["t_clamp_cap", "t_nosuch", "t_only_in_text"])])
    r = _fc_check(root, v)
    check("①回 1", r.returncode == 1, f"rc={r.returncode} {r.stderr[-300:]}")
    check("②寫出找不到的那支", "t_nosuch:在樹的測試索引裡找不到" in r.stdout, r.stdout[-800:])
    check("③只在文字裡出現的也算不過", "t_only_in_text:在樹的測試索引裡找不到(只在原始碼文字裡出現)" in r.stdout, r.stdout[-800:])
    check("④存在的那支不報", "t_clamp_cap:" not in r.stdout, r.stdout[-800:])


def t_fix_check_listed_tests_green():
    """[S4] 紀錄裡的測試在修正後是綠的:紅的回 1;子字串撞名(t_fcdemo vs t_fcdemo_strip)回 1 附「篩選匹配到」;
    run_cmd 沒有 {method} 判不過;第 3 項不存在的不再送去跑;全綠時過;多平台(平台根是子資料夾)判法一樣;
    跑完沒有殘留工作樹、主工作目錄除了治理帳之外不變。"""
    import json as _j
    extra = ("\ndef t_red_one():\n    assert prod.clamp(9) == 9\n"
             "\ndef t_fcdemo():\n    assert True\n\ndef t_fcdemo_strip():\n    assert True\n"
             "\ndef t_param_cap():\n    assert prod.clamp(9) == 5\n\nt_param_cap.cases = 3\n")
    root, v, base, head = _fc_env(tests_extra=extra)
    _fc_ledger(root, v)
    _fc_record(root, base, [_fc_group(tests=["t_clamp_cap", "t_red_one", "t_fcdemo"])])
    st0 = _fc_git(root, "status", "--porcelain").stdout
    r = _fc_check(root, v)
    out = r.stdout
    check("①回 1", r.returncode == 1, f"rc={r.returncode} {r.stderr[-300:]}")
    check("②紅的寫出名字", "t_red_one:紅" in out, out[-1200:])
    check("③撞名附篩選匹配到", "t_fcdemo:" in out and "篩選匹配到" in out, out[-1200:])
    check("④綠的不報", "t_clamp_cap:" not in out, out[-1200:])
    _fc_record(root, base, [_fc_group(tests=["t_clamp_cap", "t_nosuch"])])
    missing = _fc_check(root, v)
    check("⑤第 3 項不存在先回報、不啟動其餘測試", missing.returncode == 1
          and missing.stdout.count("t_nosuch") == 1 and "未執行" in missing.stdout, missing.stdout[-1200:])
    wts = [ln for ln in _fc_git(root, "worktree", "list").stdout.splitlines()[1:] if ln.strip()]
    check("⑥沒有殘留工作樹", not wts, str(wts))
    st1 = "\n".join(ln for ln in _fc_git(root, "status", "--porcelain").stdout.splitlines() if ".governance-log" not in ln)
    st0 = "\n".join(ln for ln in st0.splitlines() if ".governance-log" not in ln)
    check("⑦主工作目錄除了治理帳之外不變", st0 == st1, f"{st0!r} vs {st1!r}")
    _fc_record(root, base, [_fc_group(tests=["t_clamp_cap", "t_param_cap"])])
    r = _fc_check(root, v)
    check("⑧全綠時過(一支宣告、三個案例的參數化測試不算撞名)", r.returncode == 0 and "全部通過" in r.stdout, f"rc={r.returncode} {r.stdout[-600:]} {r.stderr[-300:]}")
    cfg = root / ".lumos" / "config.json"
    cfg.write_text('{"test_profile": "python", "test": {"run_cmd": "python3 run.py -k t_clamp_cap"}}', encoding="utf-8")
    _fc_git(root, "commit", "-qam", "nomethod")
    r = _fc_check(root, v)
    check("⑨run_cmd 沒有 {method} 判不過", r.returncode == 1 and "沒有 {method}" in r.stdout, r.stdout[-600:])
    # 多平台:平台根是子資料夾 app
    root2 = Path(tempfile.mkdtemp(prefix="gctl-fc-mp-"))
    _fc_git(root2, "init", "-q"); _fc_git(root2, "config", "user.email", "t@t.t"); _fc_git(root2, "config", "user.name", "t")
    app = root2 / "app"
    (app / "tests").mkdir(parents=True)
    (app / "run.py").write_text(_FC_RUNNER, encoding="utf-8")
    (app / "prod.py").write_text("def clamp(n):\n    return n\n", encoding="utf-8")
    (app / "tests" / "test_x.py").write_text("import prod\n", encoding="utf-8")
    (root2 / ".lumos").mkdir()
    (root2 / ".lumos" / "config.json").write_text(_j.dumps({"default_platform": "app", "platforms": {
        "app": {"profile": "python", "root": "app", "run_cmd": "python3 run.py -k {method}"}}}), encoding="utf-8")
    v2 = root2 / "docs" / "kg-knowledge"
    (v2 / "MOC").mkdir(parents=True); (v2 / "Systems").mkdir()
    (v2 / "MOC" / "i.md").write_text("---\ntype: moc\n---\n", encoding="utf-8")
    _fc_git(root2, "add", "-A"); _fc_git(root2, "commit", "-qm", "base")
    b2 = _fc_git(root2, "rev-parse", "HEAD").stdout.strip()
    (app / "prod.py").write_text("def clamp(n):\n    return min(n, 5)\n", encoding="utf-8")
    (app / "tests" / "test_x.py").write_text("import prod\n\ndef t_clamp_cap():\n    assert prod.clamp(9) == 5\n", encoding="utf-8")
    _fc_git(root2, "add", "-A"); _fc_git(root2, "commit", "-qm", "fix")
    _fc_ledger(root2, v2)
    _fc_record(root2, b2, [_fc_group(at="app/prod.py:clamp", tests=["app:t_clamp_cap"])])
    r = _fc_check(root2, v2)
    check("⑩多平台(平台根是子資料夾)全綠時過", r.returncode == 0, f"rc={r.returncode} {r.stdout[-600:]} {r.stderr[-300:]}")


def t_fix_check_bound_tests_green():
    """[S5] 受波及合約測試:合約綁的測試在修正後是紅的 → 回 1 寫出名字;綠的過;LUMOS_SKIP_BOUND_TESTS=1 判不過;
    回 no-config 判不過;有程式檔改名只印提醒、不因此判不過。"""
    root, v, base, head = _fc_env(contract=True, tests_extra="\ndef t_inv_cap():\n    assert prod.clamp(9) == 4\n",
                                  base_files={"util.py": "def helper():\n    return 1\n"})
    _fc_ledger(root, v)
    _fc_record(root, base, [_fc_group()])
    r = _fc_check(root, v)
    check("①合約測試紅 → 回 1 寫出名字", r.returncode == 1 and "[bound-tests]" in r.stdout and "t_inv_cap" in r.stdout,
          f"rc={r.returncode} {r.stdout[-800:]} {r.stderr[-300:]}")
    (root / "tests" / "test_x.py").write_text((root / "tests" / "test_x.py").read_text(encoding="utf-8").replace("== 4", "== 5"), encoding="utf-8")
    _fc_git(root, "add", "-A"); _fc_git(root, "commit", "-qm", "inv green")
    _fc_git(root, "mv", "util.py", "util2.py"); _fc_git(root, "commit", "-qm", "rename util")
    r = _fc_check(root, v)
    check("②合約測試綠 → 過", r.returncode == 0, f"rc={r.returncode} {r.stdout[-800:]} {r.stderr[-300:]}")
    check("③有程式檔改名只印提醒", "改名的檔" in r.stdout and "util.py" in r.stdout, r.stdout[-800:])
    r = _fc_check(root, v, env_extra={"LUMOS_SKIP_BOUND_TESTS": "1"})
    check("④LUMOS_SKIP_BOUND_TESTS=1 判不過", r.returncode == 1 and "合約測試被跳過" in r.stdout, r.stdout[-600:])
    import json as _j
    (root / ".lumos" / "config.json").write_text(_j.dumps({"default_platform": "py", "platforms": {
        "py": {"profile": "python", "root": ".", "run_cmd": "python3 run.py -k {method}"},
        "doc": {"profile": "python", "root": "."}}}), encoding="utf-8")
    cl = v / "Systems" / "Clamp.md"
    cl.write_text(cl.read_text(encoding="utf-8").replace("[test:t_inv_cap]", "[test:t_inv_cap] [test:doc:t_inv_cap]"), encoding="utf-8")
    _fc_git(root, "add", "-A"); _fc_git(root, "commit", "-qm", "doc platform without run_cmd")
    r = _fc_check(root, v)
    check("⑥合約測試閘回 green 但有平台沒設 run_cmd 沒跑 → 判不過", r.returncode == 1 and "沒設 run_cmd" in r.stdout, f"rc={r.returncode} {r.stdout[-600:]}")
    (root / ".lumos" / "config.json").write_text('{"platforms": {"a": {"profile": "python", "root": "."}, "b": {"profile": "python", "root": "."}}}', encoding="utf-8")
    _fc_git(root, "commit", "-qam", "cfg no default")
    r = _fc_check(root, v)
    check("⑤設定壞(沒有預設平台)在先決條件就回 2", r.returncode == 2, f"rc={r.returncode} {r.stderr[-300:]}")


def t_fix_check_repeat_category_needs_why():
    """[S6] 同類連兩輪:前一輪有同類別、這輪收了 major 的發現、沒寫 prior → 回 1;寫了(各 ≥10 字)過;
    沒記個別嚴重度而這輪最高只到 minor → 不要求;兩組都是 other → 不要求。"""
    root, v, base, head = _fc_env()
    _fc_ledger(root, v, rnd="r1")
    _fc_record(root, base, [_fc_group(cat="boundary")], rnd="r1")
    _fc_ledger(root, v, rnd="r2", findings="g1", folded="g1", sevs={"g1": "major"})
    _fc_record(root, base, [_fc_group(cat="boundary", findings=["g1"])], rnd="r2")
    r = _fc_check(root, v, rnd="r2")
    check("①同類連兩輪、major、沒寫 prior → 回 1", r.returncode == 1 and "[repeat]" in r.stdout, f"rc={r.returncode} {r.stdout[-600:]}")
    _fc_record(root, base, [_fc_group(cat="boundary", findings=["g1"], prior={"why_failed": "太短", "new_approach": "也太短"})], rnd="r2")
    r = _fc_check(root, v, rnd="r2")
    check("①b prior 兩欄不到十個字 → 仍回 1", r.returncode == 1 and "[repeat]" in r.stdout, f"rc={r.returncode} {r.stdout[-400:]}")
    _fc_record(root, base, [_fc_group(cat="boundary", findings=["g1"],
                                      prior={"why_failed": "上次只修了文字輸出那條路沒顧到", "new_approach": "改成在共用出口統一處理所有路徑"})], rnd="r2")
    r = _fc_check(root, v, rnd="r2")
    check("②寫了 prior → 這項過", "[repeat]" not in r.stdout, r.stdout[-600:])
    _fc_ledger(root, v, rnd="r3", findings="h1", folded="h1", severity="minor")
    _fc_record(root, base, [_fc_group(cat="boundary", findings=["h1"])], rnd="r3")
    r = _fc_check(root, v, rnd="r3")
    check("③這輪最高只到 minor → 不要求", "[repeat]" not in r.stdout, r.stdout[-600:])
    _fc_record(root, base, [_fc_group(cat="other", note="一次性的拼字錯誤", findings=["h1"])], rnd="r3")
    _fc_ledger(root, v, rnd="r4", findings="k1", folded="k1", sevs={"k1": "major"})
    _fc_record(root, base, [_fc_group(cat="other", note="另一件不相干的事", findings=["k1"])], rnd="r4")
    r = _fc_check(root, v, rnd="r4")
    check("④兩組都是 other → 不要求", "[repeat]" not in r.stdout, r.stdout[-600:])


def t_fix_check_gov_event():
    """[S7] 每次驗完恰好一筆 fix-check 事件(passed/warned、hard false、帶 loop/round/record_sha256/head_sha/secs/token);
    同提交連跑兩次 gov 讀出兩筆;加了欄位型別後既有帳的筆數不變;LUMOS_SKIP_FIX_CHECK=1 回 0 記 skipped-env;
    不用跑與回 2 不寫事件;寫不進帳時印「這次結果沒記到帳」。"""
    import hashlib
    root, v, base, head = _fc_env()
    _fc_ledger(root, v)
    rp = _fc_record(root, base, [_fc_group()])
    r = _fc_check(root, v)
    evs = _fc_events(root)
    check("①過了寫一筆 passed", r.returncode == 0 and len(evs) == 1 and evs[0]["kind"] == "passed", f"rc={r.returncode} {evs}")
    e = evs[-1] if evs else {}
    check("②欄位齊", e.get("hard") is False and e.get("loop") == "code-fx" and e.get("round") == "r1"
          and e.get("record_sha256") == hashlib.sha256(rp.read_bytes()).hexdigest() and e.get("head_sha") == head
          and isinstance(e.get("secs"), (int, float)) and e.get("token"), str(e))
    _fc_check(root, v)
    g = _fc_lum(root, v, "gov", "--full", "--since", "9999")
    n_fc = g.stdout.count("fix-check/passed")
    check("③同提交連跑兩次 gov 讀出兩筆(去重鍵帶事件隨機碼)", n_fc == 2, f"{n_fc} {g.stdout[-500:]}")
    r = _fc_check(root, v, env_extra={"LUMOS_SKIP_FIX_CHECK": "1"})
    check("④LUMOS_SKIP_FIX_CHECK=1 回 0 記 skipped-env", r.returncode == 0 and _fc_events(root)[-1]["kind"] == "skipped-env", r.stdout[-300:])
    _fc_record(root, base, [_fc_group(tests=["t_nosuch"])])
    r = _fc_check(root, v)
    check("⑤沒過寫 warned", r.returncode == 1 and _fc_events(root)[-1]["kind"] == "warned", f"rc={r.returncode}")
    n = len(_fc_events(root))
    _fc_ledger(root, v, rnd="r2", findings="s1", folded="s1", kinds={"s1": "spec"})
    r = _fc_check(root, v, rnd="r2")
    check("⑥不用跑(只有 spec 類折入)回 0、不寫事件", r.returncode == 0 and "不用跑" in r.stdout and len(_fc_events(root)) == n, r.stdout[-300:])
    r = _fc_check(root, v, rnd="r9")
    check("⑦回 2 不寫事件", r.returncode == 2 and len(_fc_events(root)) == n, f"rc={r.returncode}")
    import importlib.util as _iu, importlib.machinery as _im, json as _jj
    _ld = _im.SourceFileLoader("lumos_types_probe", GRAPHCTL)
    _md = _iu.module_from_spec(_iu.spec_from_loader("lumos_types_probe", _ld)); _ld.exec_module(_md)
    _new = ("record_sha256", "head_sha", "secs", "failed_items")
    _old_types = {k: t for k, t in _md._GOV_FIELD_TYPES.items() if k not in _new}
    _docs = Path(GRAPHCTL).resolve().parent.parent / "docs"
    n_new = n_old = 0
    for _f in (".governance-log.jsonl", ".canary-log.jsonl", ".signoff-log.jsonl", ".kill-log.jsonl", ".bypass-log.jsonl"):
        _p = _docs / _f
        if not _p.is_file():
            continue
        for _ln in _p.read_bytes().split(b"\n"):
            try:
                _d = _jj.loads(_ln)
            except ValueError:
                continue
            if not isinstance(_d, dict):
                continue
            n_new += _md._gov_event_types_ok(_d)
            n_old += all(not (k in _d and not isinstance(_d[k], t)) for k, t in _old_types.items()) and _md._gov_event_types_ok(dict((k, x) for k, x in _d.items() if k not in _new))
    check("⑦b 加了新欄位型別之後,本 repo 各本帳型別對的行數不變", n_new == n_old and n_new > 0, f"new={n_new} old={n_old}")
    gl = root / "docs" / ".governance-log.jsonl"
    keep = gl.read_bytes()
    gl.unlink(); gl.mkdir()
    _fc_record(root, base, [_fc_group()])
    r = _fc_check(root, v)
    check("⑧寫不進帳時印「這次結果沒記到帳」", "這次結果沒記到帳" in r.stdout, r.stdout[-400:])
    gl.rmdir(); gl.write_bytes(keep)


def t_loop_next_fix_check_reminder():
    """[S8] loop next 提醒:最新一輪有要修正紀錄的折入、沒有符合條件的 passed 事件 → 印提醒附指令(狀態與 rc 不變);
    通過後不印;之後只提交審查帳不印;提交了程式、紀錄改過、事件是 warned 都印;skipped-env 改印「已跳過」;
    --json 的 fix_check 三鍵;設計審迴圈不印;第 2 輪範本含 --regression-set、填 none 真跑成功。"""
    import json as _j, shlex
    root, v, base, head = _fc_env()
    _fc_ledger(root, v)

    def nxt(loop="code-fx"):
        return _fc_lum(root, v, "loop", "next", loop, "--json")

    def fcj(r):
        return (_j.loads(r.stdout.strip().splitlines()[-1]) or {}).get("fix_check")
    r = nxt()
    fc = fcj(r)
    check("①沒有修正紀錄 → needed 附 --record-template", fc and fc["status"] == "needed" and "--record-template" in fc["cmd"]
          and set(fc) == {"status", "round", "cmd"}, str(fc))
    rp = _fc_record(root, base, [_fc_group()])
    _fc_git(root, "add", "-A")
    _fc_git(root, "commit", "-qm", "record")
    rt = _fc_lum(root, v, "loop", "next", "code-fx")
    check("②還沒驗 → 文字模式印提醒與指令", "修正關卡" in rt.stdout and "lumos loop fix-check code-fx --round r1" in rt.stdout, rt.stdout[-500:])
    base_rc = rt.returncode
    _fc_check(root, v)
    r = nxt()
    check("③通過後 status=passed", fcj(r)["status"] == "passed", str(fcj(r)))
    rt = _fc_lum(root, v, "loop", "next", "code-fx")
    check("④通過後文字模式不印提醒、rc 不變", "修正關卡" not in rt.stdout and rt.returncode == base_rc, rt.stdout[-400:])
    _fc_git(root, "add", "docs/.canary-log.jsonl", "docs/.governance-log.jsonl")
    _fc_git(root, "commit", "-qm", "ledger")
    r = nxt()
    check("⑤之後只提交了帳本 → 仍 passed", fcj(r)["status"] == "passed", str(fcj(r)))
    (root / "prod.py").write_text("def clamp(n):\n    return min(n, 5)  # again\n", encoding="utf-8")
    _fc_git(root, "commit", "-qam", "more code")
    r = nxt()
    check("⑥之後提交了程式 → needed", fcj(r)["status"] == "needed", str(fcj(r)))
    _fc_check(root, v)
    rp.write_text(rp.read_text(encoding="utf-8") + " ", encoding="utf-8")
    r = nxt()
    check("⑦紀錄改過 → needed", fcj(r)["status"] == "needed", str(fcj(r)))
    _fc_record(root, base, [_fc_group(tests=["t_nosuch"])])
    _fc_check(root, v)
    r = nxt()
    check("⑧最後一筆是 warned → needed", fcj(r)["status"] == "needed", str(fcj(r)))
    _fc_record(root, base, [_fc_group()])
    _fc_check(root, v)
    gl = root / "docs" / ".governance-log.jsonl"
    evl = [_j.loads(line) for line in gl.read_text(encoding="utf-8").splitlines() if line.strip()]
    fake = dict([e for e in evl if e.get("gate") == "fix-check"][-1], head_sha=12345, token="fake")   # 型別不對(手寫帳)不能讓 loop next 當掉
    with open(gl, "a", encoding="utf-8") as fh:
        fh.write(_j.dumps(fake, ensure_ascii=False) + "\n")
    r = nxt()
    check("⑧b 最後一筆 passed 但 head_sha 型別不對 → needed(不當掉)", fcj(r)["status"] == "needed", str(fcj(r)))
    _fc_check(root, v, env_extra={"LUMOS_SKIP_FIX_CHECK": "1"})
    r = nxt()
    check("⑨skipped-env → skipped", fcj(r)["status"] == "skipped", str(fcj(r)))
    rt = _fc_lum(root, v, "loop", "next", "code-fx")
    check("⑩文字模式印「已跳過」", "已跳過" in rt.stdout, rt.stdout[-300:])
    _fc_ledger(root, v, loop="design-x")
    r = nxt("design-x")
    check("⑪設計審迴圈不出 fix_check", fcj(r) is None, r.stdout[-300:])
    r = nxt()
    dc = _j.loads(r.stdout.strip().splitlines()[-1]).get("disposal_cmd") or ""
    check("⑫第 2 輪範本含 --regression-set", "--regression-set" in dc, dc)
    filled = (dc.replace("<席>", "s2-sonnet").replace("<s>", "major").replace("<id串|none>", "none")
              .replace("--findings-set <id串>", "--findings-set z1").replace("--folded-set <id串>", "--folded-set z1")
              .replace("--accepted-set <id串>", "").replace("--accept-reason <id=理由>", "")
              .replace("<席報告.md>", str(root / "docs" / "rep-r1.md")).replace("--spec <這一輪凍結的整份材料>", "").replace("<該席 tokens>", "10").replace("<這一席審的那份凍結材料(拆包審時填該席那一包)>", str(root / "docs" / "snap-r1.patch")).replace("<這一席那份的行數(拆包審時填該席那一包)>", "10")
              .replace("--spec <計劃節點.md>", "").replace("--reviewed <sha256>", "")
              .replace("--finding-seat <id=席名>", "--finding-seat z1=s2-sonnet"))   # 代碼審發現記出處席位_計劃 範圍⑤:範本多的那段照填
    argv = shlex.split(filled)
    rr = _fc_lum(root, v, *argv[1:])
    check("⑬第 2 輪範本填 none 真跑成功", rr.returncode == 0, f"{filled}\n{rr.stderr[-300:]}")


def t_fix_check_record_template():
    """[S10] --record-template:骨架 JSON 印到標準輸出(base 取自派工單 base_commit、每條要修正紀錄的折入一組),
    提示只在標準錯誤、不寫檔;派工單沒有或壞掉時 base 留空並在標準錯誤說明。"""
    import json as _j
    root, v, base, head = _fc_env()
    _fc_ledger(root, v, findings="f1,f2,f3", folded="f1,f2,f3", kinds={"f1": "code", "f2": "code", "f3": "process"})
    d = root / "governance" / "review-reports" / "code-fx"
    d.mkdir(parents=True)
    (d / "r1-dispatch.json").write_text(_j.dumps({"round": "r1", "base_commit": base}), encoding="utf-8")
    st0 = _fc_git(root, "status", "--porcelain").stdout
    r = _fc_check(root, v, "--record-template")
    j = _j.loads(r.stdout)
    check("①stdout 是骨架 JSON、base 帶入", r.returncode == 0 and j["base"] == base, r.stdout[:300])
    check("②每條 code 類折入一組、process 類不列", [g["findings"] for g in j["groups"]] == [["f1"], ["f2"]], str(j["groups"]))
    check("③提示在標準錯誤", "process" in r.stderr or "f3" in r.stderr, r.stderr[:300])
    check("④不寫檔", _fc_git(root, "status", "--porcelain").stdout == st0 and not (d / "r1-fix.json").exists(), "")
    (d / "r1-dispatch.json").write_text("{broken", encoding="utf-8")
    r = _fc_check(root, v, "--record-template")
    check("⑤派工單壞掉 → base 留空並說明", _j.loads(r.stdout)["base"] == "" and "base 留空" in r.stderr, r.stderr[:300])


def t_fix_check_tree_setup():
    """[S12] 設定檔沒進版控 → 複製進樹並說明;主工作目錄那份有沒提交改動 → 用提交裡那份並說明;
    依賴資料夾預設連回主工作目錄,link_deps=false 時不連;主工作目錄不乾淨又連了依賴時印警告。
    (規格閘三處與合約測試閘改用共用函式後字面不變,由既有 spec_gate/bound_tests 測試守。)"""
    import json as _j
    root, v, base, head = _fc_env()
    _fc_ledger(root, v)
    _fc_record(root, base, [_fc_group()])
    (root / "node_modules").mkdir()
    log = Path(tempfile.mkdtemp(prefix="gctl-fclog-")) / "log.txt"
    env = {"FC_LOG": str(log)}
    r = _fc_check(root, v, env_extra=env)
    check("①預設連依賴資料夾(樹裡是連結)", r.returncode == 0 and "link=True" in log.read_text(encoding="utf-8"), f"{r.stdout[-400:]} {log.read_text(encoding='utf-8') if log.exists() else ''}")
    cfg = root / ".lumos" / "config.json"
    cfg.write_text(_j.dumps({"test_profile": "python", "test": {"run_cmd": "python3 run.py -k {method}"}, "fix_check": {"link_deps": False}}), encoding="utf-8")
    _fc_git(root, "commit", "-qam", "nolink")
    log.write_text("", encoding="utf-8")
    r = _fc_check(root, v, env_extra=env)
    check("②link_deps=false 時不連", "link=False" in log.read_text(encoding="utf-8") and "link=True" not in log.read_text(encoding="utf-8"), log.read_text(encoding="utf-8"))
    cfg.write_text(_j.dumps({"test_profile": "python", "test": {"run_cmd": "python3 run.py -k {method}"}}), encoding="utf-8")
    r = _fc_check(root, v)
    check("③主工作目錄設定有沒提交改動 → 用提交裡那份並說明", "這次用提交裡那份設定" in r.stdout, r.stdout[-500:])
    check("③b 提交裡那份不連依賴 → 主工作目錄不乾淨也不印「可能被載到」", "可能被樹裡的測試載到" not in r.stdout, r.stdout[-500:])
    _fc_git(root, "commit", "-qam", "link back on")
    r = _fc_check(root, v)
    check("④a 主工作目錄乾淨又連了依賴 → 不印那句警告", "可能被樹裡的測試載到" not in r.stdout, r.stdout[-500:])
    (root / "prod.py").write_text("def clamp(n):\n    return min(n, 5)  # dirty\n", encoding="utf-8")
    r = _fc_check(root, v)
    check("④主工作目錄不乾淨又連了依賴 → 警告", "可能被樹裡的測試載到" in r.stdout, r.stdout[-500:])
    _fc_git(root, "checkout", "--", "prod.py")
    with open(root / "docs" / ".governance-log.jsonl", "a", encoding="utf-8") as fh:
        fh.write('{"gate": "x", "kind": "y"}\n')
    _fc_git(root, "add", "-A"); _fc_git(root, "commit", "-qm", "gov ledger tracked")
    with open(root / "docs" / ".governance-log.jsonl", "a", encoding="utf-8") as fh:
        fh.write('{"gate": "x", "kind": "z"}\n')
    r = _fc_check(root, v)
    check("④c 只有簿記檔(治理帳)沒提交 → 不列成「沒提交的改動」", "沒提交的改動不算" not in r.stdout, r.stdout[-500:])
    (root / "node_modules").rmdir()
    (root / "prod.py").write_text("def clamp(n):\n    return min(n, 5)  # dirty again\n", encoding="utf-8")
    r = _fc_check(root, v)
    check("④d 主工作目錄沒有任何依賴資料夾 → 不印「可能被載到」(沒連到東西)", "可能被樹裡的測試載到" not in r.stdout
          and "沒提交的改動不算" in r.stdout, r.stdout[-500:])
    _fc_git(root, "checkout", "--", "prod.py")
    (root / "venv").mkdir()
    (root / "venv" / "marker.txt").write_text("tracked\n", encoding="utf-8")
    _fc_git(root, "add", "venv/marker.txt"); _fc_git(root, "commit", "-qm", "venv tracked")
    (root / "prod.py").write_text("def clamp(n):\n    return min(n, 5)  # dirty 3\n", encoding="utf-8")
    r = _fc_check(root, v)
    check("④e 依賴資料夾進了版控(樹裡本來就有、沒建連結)→ 不印「可能被載到」", "可能被樹裡的測試載到" not in r.stdout, r.stdout[-500:])
    _fc_git(root, "checkout", "--", "prod.py")
    _fc_git(root, "rm", "-q", "--cached", ".lumos/config.json"); _fc_git(root, "commit", "-qm", "untrack cfg")
    r = _fc_check(root, v)
    check("⑤設定檔沒進版控 → 複製進樹並說明、照常驗", r.returncode == 0 and "設定檔沒進版控" in r.stdout, f"rc={r.returncode} {r.stdout[-500:]} {r.stderr[-300:]}")


# ── 筆記測試綁定要存在(Projects/筆記測試綁定要存在_計劃,2026-10-03)────────────────────────────────
_TR_HEAD = "碰到的筆記裡有指不到真測試的綁定"


def _tr_repo(test_refs="block", cfg_extra=None, tests=True):
    """測試綁定的測試專案:python profile、tests/test_x.py 有 test_alive 與 test_other,已提交。→ (root, 起點提交)"""
    cfg = {"test_profile": "python"}
    if test_refs is not None:
        cfg["note_shape"] = {"test_refs": test_refs}
    if cfg_extra:
        for k, v in cfg_extra.items():
            if isinstance(v, dict) and isinstance(cfg.get(k), dict):
                cfg[k].update(v)
            else:
                cfg[k] = v
    root = _ns_repo(cfg)
    if tests:
        _nh_file(root, "tests/test_x.py", "def test_alive():\n    pass\n\n\ndef test_other():\n    pass\n")
    _nh_commit(root, "tests")
    return root, _nh_git(root, "rev-parse", "HEAD").stdout.strip()


def _tr_push(root, base, tip="HEAD", env=None):
    return _ns(root, "--diff", f"{base}..{tip}", env=env)


def _tr_commit_note(root, msg="note", **kw):
    _ns_note(root, **kw)
    _nh_commit(root, msg)


def _tr_write(root, rel, text):
    p = root / "docs" / "kg-knowledge" / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return p


def _tr_plan(root, body, name="P_計劃"):
    return _nh_node(root, name, typ="project", folder="Projects", body=body, summary="WHY:計劃")


def t_note_shape_test_refs_touched_note():
    """[S1] 推送時碰到的筆記整篇要乾淨:舊行上指不到的名稱也列(筆記、行號、名稱、原因),回 1;改成真名就放行。
    翻紅釘:碰到的筆記只查新寫行 → ①紅;_ns_tr_judge 第①道不看 real → ②紅。"""
    print("t_note_shape_test_refs_touched_note")
    root, base0 = _tr_repo()
    _tr_commit_note(root, summary="KEY:x\nWHY:舊的一句 [test:test_gone_old]")
    base = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    _tr_commit_note(root, summary="KEY:x\nWHY:舊的一句 [test:test_gone_old]", body="這次新寫一行正文。")
    rc, out = _tr_push(root, base)
    check("①碰到的筆記:舊行上的指不到也擋,列筆記行號名稱原因", rc == 1 and _TR_HEAD in out and "Systems/A.md:" in out
          and "test_gone_old" in out and "指不到真測試(dangling)" in out, out[-800:])
    _tr_commit_note(root, summary="KEY:x\nWHY:舊的一句 [test:test_alive]", body="這次新寫一行正文。")
    rc, out = _tr_push(root, base)
    check("②改成真的測試名就放行", rc == 0 and _TR_HEAD not in out, out[-600:])


def t_note_shape_test_refs_untouched_kinds():
    """[S2] 只改開頭欄位其他欄、只改名、新增的行後來又刪掉、別篇碰到——指不到的那篇都不算碰到,不擋。
    翻紅釘:碰到的筆記改成 notes 全部路徑 → ②③紅;區塊不濾 other → ①紅。"""
    print("t_note_shape_test_refs_untouched_kinds")
    root, _b = _tr_repo()
    _tr_commit_note(root, summary="KEY:x\nWHY:舊的一句 [test:test_gone_old]")
    base = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    p = root / "docs" / "kg-knowledge" / "Systems" / "A.md"
    p.write_text(p.read_text(encoding="utf-8").replace("updated: 2026-09-11", "updated: 2026-10-03"), encoding="utf-8")
    _nh_commit(root, "only updated")
    rc, out = _tr_push(root, base)
    check("①只改 updated: → 不算碰到", rc == 0 and _TR_HEAD not in out, out[-600:])
    _nh_git(root, "reset", "-q", "--hard", base)
    _nh_git(root, "mv", "docs/kg-knowledge/Systems/A.md", "docs/kg-knowledge/Systems/A2.md")
    _nh_commit(root, "rename")
    rc, out = _tr_push(root, base)
    check("②只改名 → 不算碰到", rc == 0 and _TR_HEAD not in out, out[-600:])
    _nh_git(root, "reset", "-q", "--hard", base)
    _tr_commit_note(root, summary="KEY:x\nWHY:舊的一句 [test:test_gone_old]", body="暫時加的一行")
    _tr_commit_note(root, summary="KEY:x\nWHY:舊的一句 [test:test_gone_old]", body="")
    rc, out = _tr_push(root, base)
    check("③新增的行後來又刪掉 → 不算碰到", rc == 0 and _TR_HEAD not in out, out[-600:])
    _nh_git(root, "reset", "-q", "--hard", base)
    _nh_node(root, "B", summary="KEY:別篇", body="別篇新寫的正文")
    _nh_commit(root, "other note")
    rc, out = _tr_push(root, base)
    check("④只碰別篇 → 指不到的那篇不擋", rc == 0 and "test_gone_old" not in out, out[-600:])


def t_note_shape_test_refs_mainline_merge():
    """[S3] 分支先推過、合了主線再推(起點=上次推的提交):主線那段改的筆記不算碰到。
    翻紅釘:碰到的筆記改成 notes 全部路徑 → ①紅(B 在淨差異裡但 rows 是空的)。"""
    print("t_note_shape_test_refs_mainline_merge")
    root, _b = _tr_repo()
    bare = Path(tempfile.mkdtemp(prefix="gctl-tr-bare-"))
    _nh_git(bare, "init", "-q", "--bare")
    main = _nh_git(root, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    _nh_git(root, "remote", "add", "origin", str(bare))
    _nh_git(root, "push", "-q", "-u", "origin", main)       # 主線判定只認有設上游追蹤的(_mainline_ref)
    _nh_git(root, "checkout", "-q", "-b", "feat")
    _tr_commit_note(root, summary="KEY:x", body="分支寫的正文")
    _nh_git(root, "push", "-q", "origin", "feat")
    p1 = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    _nh_git(root, "checkout", "-q", main)
    _nh_node(root, "B", summary="KEY:主線 [test:test_from_main_dead]", body="主線新寫的")
    _nh_commit(root, "main adds B")
    _nh_git(root, "push", "-q", "origin", main)
    _nh_git(root, "checkout", "-q", "feat")
    _nh_git(root, "merge", "-q", "--no-edit", f"origin/{main}")
    rc, out = _tr_push(root, p1)
    check("①合進來的主線筆記不算碰到(起點是上次推的提交)", rc == 0 and "test_from_main_dead" not in out, out[-800:])


def t_note_shape_test_refs_placeholder():
    """[S4][S5] 佔位字:PITFALL 給防回歸無與 repro 兩種改法;不是 PITFALL 叫人拿掉或改真名、不給防回歸。"""
    print("t_note_shape_test_refs_placeholder")
    root, base = _tr_repo()
    _tr_commit_note(root, summary="KEY:x\nPITFALL:坑 [test:待補]")
    rc, out = _tr_push(root, base)
    ln = next((l for l in out.splitlines() if "佔位字" in l), "")
    check("①PITFALL 佔位字:擋,給防回歸無與 repro", rc == 1 and "[防回歸:無 理由]" in ln and "[repro:" in ln, out[-600:])
    root, base = _tr_repo()
    _tr_commit_note(root, summary="KEY:x\nWHY:一句 [test:TODO]")
    rc, out = _tr_push(root, base)
    ln = next((l for l in out.splitlines() if "佔位字" in l), "")
    check("②非 PITFALL 佔位字:擋,叫人拿掉或改真名、不給防回歸", rc == 1 and "拿掉" in ln and "防回歸" not in ln, out[-600:])


def t_note_shape_test_refs_empty():
    """[S6] 摘要條目的 [test:] 方括號沒名稱 → 擋;包在反引號裡、或在正文散文裡 → 不算。"""
    print("t_note_shape_test_refs_empty")
    for label, kw, want in (("摘要空方括號", {"summary": "KEY:x\nWHY:一句 [test:]"}, 1),
                            ("摘要反引號裡", {"summary": "KEY:x\nWHY:提到 `[test:]` 這個標記"}, 0),
                            ("正文散文", {"summary": "KEY:x", "body": "正文提到 [test:] 這個標記"}, 0)):
        root, base = _tr_repo()
        _tr_commit_note(root, **kw)
        rc, out = _tr_push(root, base)
        check(f"{label}:{'擋' if want else '不擋'}", rc == want, out[-500:])


def t_note_shape_test_gone_marker():
    """[S7][S8] [test-gone:名稱] 指不到真測試放行(帶不帶 @提交 都一樣);指得到、空的、佔位字 → 擋。"""
    print("t_note_shape_test_gone_marker")
    for label, s, want in (("指不到", "[test-gone:test_deleted]", 0), ("帶提交", "[test-gone:test_deleted@abc1234]", 0),
                           ("還在", "[test-gone:test_alive]", 1), ("佔位字", "[test-gone:待補]", 1), ("空的", "[test-gone:]", 1)):
        root, base = _tr_repo()
        _tr_commit_note(root, summary=f"KEY:x\nWHY:一句 {s}")
        rc, out = _tr_push(root, base)
        check(f"{label}:{'擋' if want else '放行'}", rc == want, out[-500:])


def t_note_shape_test_gone_pitfall():
    """[S9] PITFALL 只剩 [test-gone:]、沒有 test/repro/防回歸 → 擋;補防回歸無就放行。"""
    print("t_note_shape_test_gone_pitfall")
    root, base = _tr_repo()
    _tr_commit_note(root, summary="KEY:x\nPITFALL:坑 [test-gone:test_deleted]")
    rc, out = _tr_push(root, base)
    check("①只剩 test-gone:擋", rc == 1 and "PITFALL 只剩 [test-gone:]" in out, out[-500:])
    _tr_commit_note(root, summary="KEY:x\nPITFALL:坑 [test-gone:test_deleted] [防回歸:無 測試刪了]")
    rc, out = _tr_push(root, base)
    check("②補防回歸無:放行", rc == 0, out[-500:])


def t_note_shape_retired_line_live_test():
    """[S10] 作廢的條目掛活測試 → 擋,改法照那種行:一般條目移走、合約行刪掉或拿掉記號、條款行改 manual;
    合約行與條款行不作廢時不驗存在。"""
    print("t_note_shape_retired_line_live_test")
    root, base = _tr_repo()
    _tr_commit_note(root, summary="KEY:x\nWHY:舊說法 [test:test_alive] [status:superseded] [被取代:無 不用了]")
    rc, out = _tr_push(root, base)
    check("①一般條目:擋,給移走的改法", rc == 1 and "作廢的條目還掛活測試" in out and "接手的那一條" in out, out[-600:])
    root, base = _tr_repo()
    _tr_commit_note(root, summary="KEY:x\nKEY:★INVARIANT★ 不變的事 [test:test_alive] [status:superseded]")
    rc, out = _tr_push(root, base)
    check("②合約行:擋,改法是整行刪掉或拿掉記號", rc == 1 and "★INVARIANT★ 記號" in out and "整行刪掉" in out, out[-600:])
    root, base = _tr_repo()
    _tr_plan(root, "- [S1] 當 x 時應 y [test:test_alive] [status:superseded]")
    _nh_commit(root, "plan")
    rc, out = _tr_push(root, base)
    check("③條款定義行:擋,改法是 manual 已撤除", rc == 1 and "[manual:已撤除" in out, out[-600:])
    root, base = _tr_repo()
    _tr_plan(root, "- [S1] 當 x 時應 y [test:test_not_written_yet]")
    _tr_commit_note(root, summary="KEY:x\nKEY:★INVARIANT★ 不變 [test:test_contract_dead]")
    rc, out = _tr_push(root, base)
    check("④沒作廢的條款行與合約行:不驗存在", rc == 0 and _TR_HEAD not in out, out[-600:])


def t_note_shape_test_refs_skip_examples():
    """[S11] 程式碼圍欄裡的名稱不算;HTML 註解裡的照算(不偵測註解)。"""
    print("t_note_shape_test_refs_skip_examples")
    root, base = _tr_repo()
    _tr_commit_note(root, summary="KEY:x", body="範例:\n```\n- x [test:test_in_fence]\n```")
    rc, out = _tr_push(root, base)
    check("①圍欄裡的不算", rc == 0 and "test_in_fence" not in out, out[-500:])
    root, base = _tr_repo()
    _tr_commit_note(root, summary="KEY:x", body="<!-- 舊的 [test:test_in_comment] -->")
    rc, out = _tr_push(root, base)
    check("②HTML 註解裡的照算", rc == 1 and "test_in_comment" in out, out[-500:])


def t_note_shape_test_refs_lenient_syntax():
    """[S12] 大寫鍵、全形冒號、全形逗號、全形冒號的平台前綴、反引號包名稱、摘要續行、單行 summary(帶不帶引號)都抽得到。
    翻紅釘:_test_names_of 不去反引號 → ⑤紅;不換全形冒號前綴 → ⑥紅;改用 _ns_summary_logical → ⑧⑨紅。"""
    print("t_note_shape_test_refs_lenient_syntax")
    cases = [("大寫鍵", "WHY:一句 [TEST:test_dead1]", 1), ("全形冒號", "WHY:一句 [test：test_dead2]", 1),
             ("全形逗號", "WHY:一句 [test:test_alive，test_dead3]", 1), ("反引號包死名", "WHY:一句 [test:`test_dead4`]", 1),
             ("反引號包真名", "WHY:一句 [test:`test_alive`]", 0), ("續行", "WHY:很長的一句\n  接續 [test:test_dead5]", 1)]
    for label, sm, want in cases:
        root, base = _tr_repo()
        _tr_commit_note(root, summary="KEY:x\n" + sm)
        rc, out = _tr_push(root, base)
        check(f"{label}:{'擋' if want else '放行'}", rc == want, out[-500:])
    root, base = _tr_repo(cfg_extra={"platforms": {"py": {"profile": "python", "root": "."}}, "default_platform": "py"})
    _tr_commit_note(root, summary="KEY:x\nWHY:一句 [test:py：test_alive]")
    rc, out = _tr_push(root, base)
    check("全形冒號平台前綴:認得,真名放行", rc == 0, out[-500:])
    for label, line in (("單行 summary 帶引號", 'summary: "WHY:單行 [test:test_dead8]"'),
                        ("單行 summary 不帶引號", "summary: WHY:單行 [test:test_dead9]")):
        root, base = _tr_repo()
        _tr_write(root, "Systems/S.md", f"---\ntype: system\nstatus: doing\n{line}\n---\n# S\n")
        _nh_commit(root, "single")
        rc, out = _tr_push(root, base)
        check(f"{label}:抽得到、擋", rc == 1 and "test_dead" in out, out[-500:])


def t_note_shape_test_refs_clause_def():
    """[S13] 條款編號先在行內提到、後面才寫在行首:後面那行是定義行,不驗它的測試名;同名在一般正文行照驗。"""
    print("t_note_shape_test_refs_clause_def")
    root, base = _tr_repo()
    _tr_plan(root, "見 [S1] 的說明。\n- [S1] 當 x 時應 y [test:test_clause_later]")
    _nh_commit(root, "plan")
    rc, out = _tr_push(root, base)
    check("①後面寫在行首的是定義行:不驗", rc == 0 and _TR_HEAD not in out, out[-500:])
    root, base = _tr_repo()
    _tr_plan(root, "- [S1] 當 x 時應 y [test:test_alive]\n一般正文 [test:test_clause_later]")
    _nh_commit(root, "plan")
    rc, out = _tr_push(root, base)
    check("②一般正文行照驗", rc == 1 and "test_clause_later" in out, out[-500:])


def t_note_shape_test_refs_undecidable():
    """[S14] 第②道判不了(git 回其他值、逾時、平台根在 repo 外、平台根底下有子模組而找不到)→ 不擋、印一行。
    翻紅釘:_ns_tr_judge 把 notfound 一律判指不到 → ④紅;error 判指不到 → ①紅。"""
    print("t_note_shape_test_refs_undecidable")
    import subprocess as _sp
    m = _load_lumos_inproc()
    root, _b = _tr_repo()
    _nh_file(root, "tests/test_wd.py", "def test_only_wd():\n    pass\n")      # 工作目錄有、沒提交
    pidx = m._platform_test_index(root)
    judge, st = m._ns_tr_judge(root, "0" * 39 + "1", pidx)
    check("①git 回其他值(終點不存在)→ 判不了", judge("test_alive")[0] == "undecidable", str(st["notes"]))
    orig = m._test_in_tree
    m._test_in_tree = lambda *a, **k: (_ for _ in ()).throw(_sp.TimeoutExpired("git", 1))
    try:
        tip = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
        judge, st = m._ns_tr_judge(root, tip, m._platform_test_index(root))
        check("②逾時 → 判不了", judge("test_alive")[0] == "undecidable" and any("逾時" in x for x in st["notes"]), str(st["notes"]))
    finally:
        m._test_in_tree = orig
    outside = Path(tempfile.mkdtemp(prefix="gctl-tr-out-"))
    (outside / "test_o.py").write_text("def test_outside():\n    pass\n", encoding="utf-8")
    root2, _b2 = _tr_repo(cfg_extra={"platforms": {"o": {"profile": "python", "root": str(outside)}}, "default_platform": "o"})
    tip2 = _nh_git(root2, "rev-parse", "HEAD").stdout.strip()
    judge, st = m._ns_tr_judge(root2, tip2, m._platform_test_index(root2))
    check("③平台根在 repo 外 → 判不了", judge("test_outside")[0] == "undecidable", str(st["notes"]))
    tip = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    judge, _st = m._ns_tr_judge(root, tip, m._platform_test_index(root))
    check("④對照:沒有子模組時,工作目錄有、推送版本沒有 → 指不到", judge("test_only_wd")[0] == "no", "")
    _nh_git(root, "update-index", "--add", "--cacheinfo", f"160000,{tip},vendor/sub")
    _nh_git(root, "commit", "-qm", "gitlink", "--no-verify")
    _ns_note(root, summary="KEY:x\nWHY:一句 [test:test_only_wd]")
    _nh_git(root, "add", "docs")                    # 只加筆記:測試檔留在工作目錄、子模組項留在樹裡
    _nh_git(root, "commit", "-qm", "note", "--no-verify")
    rc, out = _tr_push(root, tip)
    check("⑤平台根底下有子模組而找不到 → 不擋、印判不了", rc == 0 and "判不了" in out, out[-600:])


def t_note_shape_test_refs_uncommitted_test():
    """[S15] 測試寫在一支新開、還沒追蹤的測試檔,筆記已經綁它而推送 → 擋。"""
    print("t_note_shape_test_refs_uncommitted_test")
    root, base = _tr_repo()
    _nh_file(root, "tests/test_new.py", "def test_brand_new():\n    pass\n")
    _ns_note(root, summary="KEY:x\nWHY:一句 [test:test_brand_new]")
    _nh_git(root, "add", "docs")
    _nh_git(root, "commit", "-qm", "note only", "--no-verify")
    rc, out = _tr_push(root, base)
    check("①新開未追蹤的測試檔:推送版本找不到 → 擋", rc == 1 and "test_brand_new" in out and "找不到" in out, out[-600:])


def t_note_shape_test_refs_checked_version():
    """[S16] 簽出的不是推送終點、測試檔有沒提交的修改、設定檔有沒提交的改動 → 只提醒;只有不是測試檔的程式檔改動照擋。
    翻紅釘:_ns_tr_guard 拿掉檔名規則改看副檔名 → ④紅;拿掉設定檔那條 → ③紅。"""
    print("t_note_shape_test_refs_checked_version")
    root, base = _tr_repo()
    main = _nh_git(root, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    _nh_git(root, "checkout", "-q", "-b", "side")
    _tr_commit_note(root, summary="KEY:x\nWHY:一句 [test:test_dead_side]")
    _nh_git(root, "checkout", "-q", main)
    rc, out = _tr_push(root, base, tip="side")
    check("①推的不是目前簽出那條 → 只提醒", rc == 0 and "只提醒不擋" in out and "推送終點" in out, out[-600:])
    for label, path, content, want in (
            ("測試檔有沒提交的修改", "tests/test_x.py", "def test_alive():\n    pass\n# 改了\n", 0),
            ("設定檔有沒提交的改動", ".lumos/config.json", None, 0),
            ("只有不是測試檔的程式檔改動", "src/a.py", "x = 1\n", 1)):
        root, base = _tr_repo()
        _tr_commit_note(root, summary="KEY:x\nWHY:一句 [test:test_dead_x]")
        p = root / path
        p.write_text(content if content is not None else p.read_text(encoding="utf-8") + "\n", encoding="utf-8")
        rc, out = _tr_push(root, base)
        check(f"{label} → {'只提醒' if want == 0 else '照擋'}", rc == want and (want == 1 or "只提醒不擋" in out), out[-600:])


def t_note_shape_test_refs_index_fail_open():
    """[S17] 索引建不起來、平台根不存在、掃不到任何測試方法、這組丟例外 → 跳過並印一行,照其他規則判。"""
    print("t_note_shape_test_refs_index_fail_open")
    import io, contextlib
    root, base = _tr_repo(tests=False)
    _tr_commit_note(root, summary="KEY:x\nWHY:一句 [test:test_whatever]")
    rc, out = _tr_push(root, base)
    check("①掃不到任何測試方法 → 不查、印一行", rc == 0 and "掃不到任何測試方法" in out, out[-500:])
    root, base = _tr_repo(cfg_extra={"platforms": {"py": {"profile": "python", "root": "nope"}}, "default_platform": "py"})
    _tr_commit_note(root, summary="KEY:x\nWHY:一句 [test:test_whatever]")
    rc, out = _tr_push(root, base)
    check("②平台根不存在 → 不查、印一行", rc == 0 and "不查這個平台" in out, out[-500:])
    m = _load_lumos_inproc()
    root, base = _tr_repo()
    _tr_commit_note(root, summary="KEY:x\nWHY:一句 [test:test_whatever]")
    orig = m._platform_test_index
    m._platform_test_index = lambda *a, **k: (_ for _ in ()).throw(ValueError("壞設定"))
    buf = io.StringIO()
    try:
        with contextlib.redirect_stderr(buf), contextlib.redirect_stdout(buf):
            rc = m.cmd_note_shape(repo=str(root), diff_range=f"{base}..HEAD")
    finally:
        m._platform_test_index = orig
    check("③索引建不起來(丟例外)→ 整組不查、印一行", rc == 0 and "筆記測試綁定這次沒查" in buf.getvalue(), buf.getvalue()[-400:])


def t_note_shape_test_refs_commit_warns():
    """[S18] 提交時這組有違規 → 只提醒,回傳碼照其他規則。"""
    print("t_note_shape_test_refs_commit_warns")
    root, _b = _tr_repo()
    _ns_note(root, summary="KEY:x\nWHY:一句 [test:test_dead_commit]")
    _ns_stage(root)
    rc, out = _ns(root)
    check("①提交時:只提醒、rc 0", rc == 0 and "提醒(這組只提醒,不擋)" in out and "test_dead_commit" in out, out[-500:])


def t_note_shape_test_refs_config():
    """[S19][S20] 沒寫 test_refs 只提醒、block 才擋;test_refs 或總開關 off 不跑;總開關 warn 只提醒;壞值照 warn 並提醒。"""
    print("t_note_shape_test_refs_config")
    for label, tr, gate, want_rc, want_sec, extra in (
            ("沒寫", None, None, 0, True, ""), ("block", "block", None, 1, True, ""),
            ("test_refs off", "off", None, 0, False, ""), ("總開關 off", "block", "off", 0, False, ""),
            ("總開關 warn", "block", "warn", 0, True, ""), ("壞值", "BLOCK", None, 0, True, "看不懂")):
        cfg_extra = {"note_shape": {"gate": gate}} if gate else None
        root, base = _tr_repo(test_refs=tr, cfg_extra=cfg_extra)
        _tr_commit_note(root, summary="KEY:x\nWHY:一句 [test:test_dead_cfg]")
        rc, out = _tr_push(root, base)
        check(f"{label}:rc={want_rc}、{'有' if want_sec else '沒有'}這段", rc == want_rc and ((_TR_HEAD in out) == want_sec)
              and extra in out, out[-500:])


def t_note_shape_test_refs_ledger():
    """[S21][S22] 這組擋下:extra.test_refs 帶 mode、blocked、條數、new,nodes 含那篇;只有別的規則擋時 blocked 為假;
    提交時單次跳過、格子 off 時照樣帶 test_refs。
    翻紅釘:_note_shape_report 不併 trnodes → ①紅;_ns_skip_slot_extra 照舊在格子 off 時提早回 None → ③紅。"""
    print("t_note_shape_test_refs_ledger")
    root, base = _tr_repo()
    _tr_commit_note(root, summary="KEY:x\nWHY:舊 [test:test_dead_old]")
    base2 = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    _tr_commit_note(root, summary="KEY:x\nWHY:舊 [test:test_dead_old]\nWHY:新 [test:test_dead_new]")
    rc, _out = _tr_push(root, base2)
    ev = [e for e in _ns_gov(root) if e.get("gate") == "note-shape"][-1]
    tr = ev.get("test_refs") or {}                      # 治理帳把 extra 的鍵攤在事件最上層
    items = {i["name"]: i["new"] for i in tr.get("items", [])}
    check("①擋下:mode/blocked/條數/new,nodes 含那篇", rc == 1 and ev.get("kind") == "blocked" and tr.get("mode") == "block"
          and tr.get("blocked") is True and tr.get("n") == 2 and items == {"test_dead_old": False, "test_dead_new": True}
          and any(n.endswith("Systems/A.md") for n in ev.get("nodes", [])), str(ev)[-600:])
    root, base = _tr_repo(test_refs="warn")
    _tr_commit_note(root, summary="KEY:x\nWHY:一句 [test:test_dead_w]", body="新寫 `src/a.py:5` 那一行")
    rc, _out = _tr_push(root, base)
    ev = [e for e in _ns_gov(root) if e.get("gate") == "note-shape"][-1]
    tr = ev.get("test_refs") or {}
    check("②只有別的規則擋、這組只提醒 → blocked 為假", rc == 1 and ev.get("kind") == "blocked" and tr.get("blocked") is False
          and tr.get("mode") == "warn", str(ev)[-600:])
    root, _b = _tr_repo(cfg_extra={"note_shape": {"slots": "off"}})
    _ns_note(root, summary="KEY:x\nWHY:一句 [test:test_dead_skip]")
    _ns_stage(root)
    rc, _out = _ns(root, "--staged", "--slots", env={"LUMOS_SKIP_NOTE_SHAPE": "1"})
    ev = [e for e in _ns_gov(root) if e.get("gate") == "note-shape"][-1]
    check("③提交時單次跳過、格子 off → 照樣帶 test_refs", rc == 0 and ev.get("kind") == "skipped-env"
          and (ev.get("test_refs") or {}).get("n") == 1, str(ev)[-600:])


def t_doctor_note_test_refs():
    """[S23] doctor S20 列全庫指不到、test-gone 不對、作廢掛活測試、佔位字、散文撤除候選;不影響回傳碼。"""
    print("t_doctor_note_test_refs")
    import subprocess as sp
    root, _b = _tr_repo()
    vault = root / "docs" / "kg-knowledge"
    r0 = sp.run([sys.executable, GRAPHCTL, "--vault", str(vault), "doctor"], capture_output=True, text=True, cwd=str(root))
    _ns_note(root, summary="KEY:x\nWHY:死 [test:test_dead_doc]\nWHY:佔位 [test:待補]\nWHY:還在 [test-gone:test_alive]\n"
                           "WHY:作廢 [test:test_alive] [status:superseded] [被取代:無 x]")
    _tr_plan(root, "- [S1] 當 x 時應 y [test:test_alive]\n  - 裁定:這條撤除了")
    r1 = sp.run([sys.executable, GRAPHCTL, "--vault", str(vault), "doctor"], capture_output=True, text=True, cwd=str(root))
    o = r1.stdout + r1.stderr
    sec = o[o.find("[S20]"):][:3000]
    check("①S20 段五類都列", all(x in sec for x in ("test_dead_doc", "佔位字", "[test-gone:] 的測試還在", "作廢的條目還掛活測試", "下一層寫了撤除")), sec)
    check("②不影響回傳碼", r1.returncode == r0.returncode, f"{r0.returncode} {r1.returncode}")


def t_slots_test_gone_key():
    """[S24] 舊寫法 PITFALL 只把 [test:X] 改成 [test-gone:X] → 格子不當新文法、不要求補新格子;test-gone 可重複,@ 後要 7 碼以上十六進位。"""
    print("t_slots_test_gone_key")
    m = _load_lumos_inproc()
    root, _g = _slot_golive_repo()
    _ns_note(root, summary="KEY:x\nPITFALL:舊坑 [test:t_x]")
    _nh_commit(root, "old pitfall")
    _ns_note(root, summary="KEY:x\nPITFALL:舊坑 [test-gone:t_x]")
    _ns_stage(root)
    rc, out = _ns(root, "--staged", "--slots")
    check("①只改成 test-gone:格子不唸新格子", _SLOT_HEAD not in out, out[-600:])
    check("②test-gone 可重複、@ 後 7 碼放行", m.slot_check("WHY", "x [出處:a] [因:b] [test-gone:t_a@abc1234] [test-gone:t_b]") == [], "")
    check("③@ 後不是提交編號 → 唸", any("test-gone" in x for x in m.slot_check("WHY", "x [出處:a] [因:b] [test-gone:t_a@zz]")), "")


def t_dispositions_test_in_tree_unchanged():
    """[S25] 表態閘改用 _test_in_tree 後,根在 repo 外、整字找不到、git 回其他值、逾時四種的判定與訊息跟原本一樣。"""
    print("t_dispositions_test_in_tree_unchanged")
    import subprocess as _sp
    m = _load_lumos_inproc()
    root, _b = _tr_repo()
    tip = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    _nh_file(root, "tests/test_wd.py", "def test_only_wd():\n    pass\n")
    pidx = m._platform_test_index(root)
    check("①找得到 → 過", m._dispositions_check_test(root, tip, "test:test_alive", pidx) == (True, ""), "")
    ok, msg = m._dispositions_check_test(root, tip, "test:test_only_wd", pidx)
    check("②整字找不到 → 不過、原訊息", not ok and "整字 grep 不到" in msg, msg)
    ok, msg = m._dispositions_check_test(root, "0" * 39 + "1", "test:test_alive", pidx)
    check("③git 回其他值 → 不過、原訊息帶回傳碼", not ok and "無法對推送版本的樹驗證(git grep rc=" in msg, msg)
    orig = m._disp_git_timeout
    m._disp_git_timeout = lambda: 0.000001
    try:
        raised = False
        try:
            m._dispositions_check_test(root, tip, "test:test_alive", pidx)
        except _sp.TimeoutExpired:
            raised = True
        check("④逾時 → 照舊丟例外給外層", raised, "")
    finally:
        m._disp_git_timeout = orig
    outside = Path(tempfile.mkdtemp(prefix="gctl-tr-out-"))
    (outside / "test_o.py").write_text("def test_outside():\n    pass\n", encoding="utf-8")
    root2, _b2 = _tr_repo(cfg_extra={"platforms": {"o": {"profile": "python", "root": str(outside)}}, "default_platform": "o"})
    tip2 = _nh_git(root2, "rev-parse", "HEAD").stdout.strip()
    check("⑤根在 repo 外 → 過(只做工作樹那一道)", m._dispositions_check_test(root2, tip2, "test:test_outside", m._platform_test_index(root2)) == (True, ""), "")


def t_note_shape_test_refs_without_slots():
    """[S26] 沒帶 --slots(舊掛鉤)時這組照跑、格子不跑(帳上沒有格子的鍵)。"""
    print("t_note_shape_test_refs_without_slots")
    root, _g = _slot_golive_repo()
    _nh_file(root, ".lumos/config.json", '{"test_profile": "python", "note_shape": {"test_refs": "block"}}')
    _nh_file(root, "tests/test_x.py", "def test_alive():\n    pass\n")
    _nh_commit(root, "cfg")
    _ns_note(root, summary="KEY:x\nWHY:缺格子的句 [test:test_dead_ns]")
    _ns_stage(root)
    rc, out = _ns(root, "--staged")
    ev = [e for e in _ns_gov(root) if e.get("gate") == "note-shape"][-1]
    check("①這組照跑、格子不跑", _TR_HEAD in out and _SLOT_HEAD not in out and "test_refs" in ev and "slots_lines" not in ev, out[-600:] + str(ev))


def t_note_shape_test_refs_class_method():
    """[S27] 「類別.方法」寫法、測試已提交 → 指得到不擋(第②道找最後一段);方法不存在照擋。
    翻紅釘:_ns_tr_judge 拿整串去找 → ①紅。"""
    print("t_note_shape_test_refs_class_method")
    root, base = _tr_repo()
    _tr_commit_note(root, summary="KEY:x\nWHY:一句 [test:Suite.test_alive]")
    rc, out = _tr_push(root, base)
    check("①類別.方法、已提交 → 不擋", rc == 0 and _TR_HEAD not in out, out[-500:])
    root, base = _tr_repo()
    _tr_commit_note(root, summary="KEY:x\nWHY:一句 [test:Suite.test_nope]")
    rc, out = _tr_push(root, base)
    check("②方法不存在 → 擋", rc == 1, out[-500:])


def t_note_shape_test_refs_line_attribution():
    """代碼審 r1 通才席 F1、F2(行號歸屬一族):帳上的 new 看名稱實際所在的行(續行新加、只改第一行兩個方向);
    單行 summary 只改那一行也算碰到。翻紅釘:new 改回比條目第一行 → ①②紅;拿掉 summary 鍵行那條判法 → ③紅。"""
    print("t_note_shape_test_refs_line_attribution")
    root, _b = _tr_repo()
    _tr_commit_note(root, summary="KEY:x\nWHY:很長的一句")
    base = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    _tr_commit_note(root, summary="KEY:x\nWHY:很長的一句\n  接續 [test:test_dead_cont]")
    rc, _o = _tr_push(root, base)
    ev = [e for e in _ns_gov(root) if e.get("gate") == "note-shape"][-1]
    items = {i["name"]: i["new"] for i in (ev.get("test_refs") or {}).get("items", [])}
    check("①名稱寫在新加的續行 → new 為真", rc == 1 and items.get("test_dead_cont") is True, str(items))
    root, _b = _tr_repo()
    _tr_commit_note(root, summary="KEY:x\nWHY:很長的一句\n  接續 [test:test_dead_cont]")
    base = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    _tr_commit_note(root, summary="KEY:x\nWHY:很長的一句改了字\n  接續 [test:test_dead_cont]")
    rc, _o = _tr_push(root, base)
    ev = [e for e in _ns_gov(root) if e.get("gate") == "note-shape"][-1]
    items = {i["name"]: i["new"] for i in (ev.get("test_refs") or {}).get("items", [])}
    check("②只改第一行、名稱在沒動的續行 → new 為假", rc == 1 and items.get("test_dead_cont") is False, str(items))
    root, _b = _tr_repo()
    _tr_write(root, "Systems/S.md", "---\ntype: system\nstatus: doing\nsummary: WHY:舊 [test:test_dead_s]\n---\n# S\n")
    _nh_commit(root, "single")
    base = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    _tr_write(root, "Systems/S.md", "---\ntype: system\nstatus: doing\nsummary: WHY:舊的改了 [test:test_dead_s]\n---\n# S\n")
    _nh_commit(root, "edit single")
    rc, out = _tr_push(root, base)
    check("③單行 summary 只改那一行 → 算碰到、擋", rc == 1 and "test_dead_s" in out, out[-500:])
    # 代碼審 r2 通才席 F1:名稱互為子字串、前綴寫全形冒號時,new 照名稱實際所在的行判
    m = _load_lumos_inproc()
    lines = ["x", "WHY:一句 [test:t_a]", "  接續 [test:t_ab]", "  前綴 [test:x：t_pre]", "  另一個 [test:t_new]"]
    check("④名稱是別人的子字串:t_a 在舊行 → new 為假", m._ns_tr_is_new("t_a", [2, 3, 4, 5], lines, {3, 5}) is False, "")
    # 2026-10-15 起 _test_names_of 回那一格原字串(前綴交給 _split_test_ref 解,Projects/測試名收自由字串_計劃),名稱是「x：t_pre」原樣
    check("⑤前綴寫全形冒號:x：t_pre 在舊行 → new 為假", m._ns_tr_is_new("x：t_pre", [2, 3, 4, 5], lines, {3, 5}) is False, "")
    check("⑥對照:t_ab 在新行 → new 為真", m._ns_tr_is_new("t_ab", [2, 3, 4, 5], lines, {3, 5}) is True, "")
    # 代碼審 r3 通才席 F1(同一類第三次,換形狀:用產生名稱的同一套切分找行,不拿正則去原文找)
    for label, old, new_, nm in (("類別.方法", "[test:test_x]", "[test:FooTest.test_x]", "test_x"),
                                 ("平台前綴", "[test:t_p]", "[test:ios:t_p]", "t_p"),
                                 ("連字號", "[test:work]", "[test:should-work]", "work"),
                                 ("反引號名稱帶冒號", "[test:`given a: then b`]", "[test:t_zz]", "given a: then b"),
                                 ("前綴後接反引號", "[test:android: `my test`]", "[test:t_zz]", "android:my test")):
        ln = ["x", "WHY:一句 " + old, "  接續 " + new_]
        want = nm in ("given a: then b", "android:my test")
        check(f"⑦{label}:{nm} 在舊行 → new 為假", m._ns_tr_is_new(nm, [2, 3], ln, {3}) is False if not want
              else m._ns_tr_is_new(nm, [2, 3], ln, {2}) is True, "")


def t_note_shape_test_refs_scope_consistency():
    """代碼審 r1 通才席 F3、F4(規則套用範圍一族):正文散文的空 [test-gone:] 跟空 [test:] 一樣不算;
    合約行只免判存在,佔位字、空方括號、[test-gone:] 說假話照查;條款行照查 [test-gone:],佔位字免查(設計階段)。
    翻紅釘:合約行與條款行改回提早返回 → ②③④紅;空 test-gone 不分區塊 → ①紅。"""
    print("t_note_shape_test_refs_scope_consistency")
    cases = [("①正文散文空 test-gone", {"summary": "KEY:x", "body": "正文提到 [test-gone:] 這個標記"}, None, 0),
             ("②合約行佔位字", {"summary": "KEY:x\nKEY:★INVARIANT★ 不變的事 [test:待補]"}, None, 1),
             ("②合約行空方括號", {"summary": "KEY:x\nKEY:★INVARIANT★ 不變的事 [test:]"}, None, 1),
             ("③合約行 test-gone 說假話", {"summary": "KEY:x\nKEY:★INVARIANT★ 不變的事 [test:test_other] [test-gone:test_alive]"}, None, 1),
             ("④條款行 test-gone 說假話", None, "- [S1] 當 x 時應 y [test:test_other] [test-gone:test_alive]", 1),
             ("⑤條款行佔位字免查", None, "- [S1] 當 x 時應 y [test:待補]", 0),
             ("⑥合約行指不到照舊不驗", {"summary": "KEY:x\nKEY:★INVARIANT★ 不變的事 [test:test_contract_dead]"}, None, 0)]
    for label, kw, plan, want in cases:
        root, base = _tr_repo()
        if kw:
            _ns_note(root, **kw)
        if plan:
            _tr_plan(root, plan)
        _nh_commit(root, "c")
        rc, out = _tr_push(root, base)
        check(f"{label}:{'擋' if want else '不擋'}", rc == want, out[-500:])


def t_note_shape_test_refs_git_fail_and_guard():
    """代碼審 r1 通才席 F5、F6(判不了與保險一族):列子模組清單失敗 → 判不了、印原因,不退成指不到;
    工作目錄跟推送版本對不上時,沒有違規也要提醒(test-gone 的假話會因為工作目錄刪了測試而被放過)。
    翻紅釘:ls-tree 失敗當成沒有子模組 → ①紅;保險只在有違規時跑 → ②紅。"""
    print("t_note_shape_test_refs_git_fail_and_guard")
    m = _load_lumos_inproc()
    root, _b = _tr_repo()
    _nh_file(root, "tests/test_wd.py", "def test_only_wd():\n    pass\n")
    tip = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    orig = m._lens_git
    m._lens_git = lambda r, *a, **k: None if (a and a[0] == "ls-tree") else orig(r, *a, **k)
    try:
        judge, st = m._ns_tr_judge(root, tip, m._platform_test_index(root))
        r = judge("test_only_wd")
    finally:
        m._lens_git = orig
    check("①列不出子模組清單 → 判不了、印原因,剩下的不查(同第②道逾時)", r[0] == "undecidable" and st["out"] is True
          and any("子模組清單" in x and "剩下的名稱這次不查" in x for x in st["notes"]), f"{r} {st['notes']}")
    check("①之後的名稱真的跳過(代碼審 r3 通才席 F2)", judge("test_other")[0] == "skip", "")
    root, base = _tr_repo()
    _tr_commit_note(root, summary="KEY:x\nWHY:一句 [test-gone:test_alive]")
    (root / "tests" / "test_x.py").write_text("def test_other():\n    pass\n", encoding="utf-8")   # 工作目錄拿掉 test_alive、沒提交
    rc, out = _tr_push(root, base)
    check("②工作目錄拿掉測試(沒提交)、沒有違規 → 照樣提醒對不上", "只提醒不擋" in out and "test_x.py" in out, out[-500:])


def t_note_shape_test_refs_check_key():
    """代碼審 r1 架構對齊席 F1:帳本 extra 帶 check(只有測試綁定 → test_refs;跟形狀一起 → shape+test_refs),
    提交時單次跳過的帳也帶。翻紅釘:_ns_tr_extra 併 extra 時不補 check → ①②③紅。"""
    print("t_note_shape_test_refs_check_key")
    root, base = _tr_repo()
    _tr_commit_note(root, summary="KEY:x\nWHY:一句 [test:test_dead_c]")
    _tr_push(root, base)
    ev = [e for e in _ns_gov(root) if e.get("gate") == "note-shape"][-1]
    check("①只有測試綁定 → check=test_refs", ev.get("check") == "test_refs", str(ev)[-400:])
    root, base = _tr_repo()
    _tr_commit_note(root, summary="KEY:x\nWHY:一句 [test:test_dead_c]", body="新寫 `src/a.py:5` 那一行")
    _tr_push(root, base)
    ev = [e for e in _ns_gov(root) if e.get("gate") == "note-shape"][-1]
    check("②跟形狀一起 → check=shape+test_refs", ev.get("check") == "shape+test_refs", str(ev)[-400:])
    root, _b = _tr_repo()
    _ns_note(root, summary="KEY:x\nWHY:一句 [test:test_dead_c]")
    _ns_stage(root)
    _ns(root, "--staged", env={"LUMOS_SKIP_NOTE_SHAPE": "1"})
    ev = [e for e in _ns_gov(root) if e.get("gate") == "note-shape"][-1]
    m = _load_lumos_inproc()
    src = {"check": "slots", "slots_lines": 1}
    got = m._ns_tr_extra_merged(src, "warn", [("a.md", 1, "x", "n", "f")], None)
    check("④併帳本欄位回新字典、不改傳進來的(代碼審 r2 架構對齊席 F2)", src == {"check": "slots", "slots_lines": 1}
          and got.get("check") == "slots+test_refs", str(src) + str(got))
    check("③提交時單次跳過(沒帶 --slots)→ check=test_refs", ev.get("kind") == "skipped-env" and ev.get("check") == "test_refs", str(ev)[-400:])


def t_doctor_s20_escape_and_memory_env():
    """代碼審 r1 通才席 F7、架構對齊席 F2(doctor S20 一族):整行清控制字元;記憶體 Env 也讀得到全文(走 env_text)。
    翻紅釘:只清名稱不清路徑 → ①紅;改回自己 read_text → ②紅。"""
    print("t_doctor_s20_escape_and_memory_env")
    import subprocess as sp
    root, _b = _tr_repo()
    vault = root / "docs" / "kg-knowledge"
    _tr_write(root, "Systems/E\x1b[2J.md", "---\ntype: system\nstatus: doing\nsummary: |-\n  WHY:死 [test:test_dead_esc]\n---\n# E\n")
    r = sp.run([sys.executable, GRAPHCTL, "--vault", str(vault), "doctor", "--verbose"], capture_output=True, text=True, cwd=str(root))
    o = r.stdout + r.stderr
    sec = o[o.find("[S20]"):][:3000]
    check("①S20 印的路徑清掉控制字元", "test_dead_esc" in sec and "\x1b[2J" not in sec, repr(sec[:400]))
    m = _load_lumos_inproc()
    e = m.Env.from_texts(vault, {"Systems/M.md": "---\ntype: system\nstatus: doing\nsummary: |-\n  WHY:死 [test:test_dead_mem]\n---\n# M\n"})
    cats = m._doctor_test_ref_lines(e, root)
    check("②記憶體 Env 也讀得到全文", any("test_dead_mem" in x for x in cats["dead"]), str(cats))


def t_doctor_s20_prose_retire_by_verdict_verb():
    """doctor S20 散文撤除候選看裁定之後的動作詞(rtb 清理循環第 2 輪回傳:「裁定：改寫：…撤除…」三條被誤列):
    裁定後接改寫、保留、維持的不算;其他照舊(有撤除、沒保留);條款已標作廢的不列。
    翻紅釘:_ns_tr_says_retire 改回只看有沒有「撤除」→ ①紅;只看第一個裁定 → ⑥紅;有裁定就只看冒號後 → ⑨紅;裁定前綴放寬成裁定到冒號之間任意字 → ⑬紅;不跳過已作廢的條款 → ④紅。"""
    print("t_doctor_s20_prose_retire_by_verdict_verb")
    m = _load_lumos_inproc()
    root, _b = _tr_repo()
    vault = root / "docs" / "kg-knowledge"
    head = "---\ntype: project\nstatus: doing\nsummary: |-\n  WHY:計劃\n---\n# P\n"
    cases = [("①裁定：改寫(說明裡提到撤除)", "- [S1] 當 x 時應 y [test:test_alive]\n  - 2026-09-26 代使用者裁定：改寫：舊守衛明確撤除,新行為照測", False),
             ("②裁定：撤除", "- [S1] 當 x 時應 y [test:test_alive]\n  - 2026-09-26 代使用者裁定：撤除展示卡片與舊測試", True),
             ("②半形冒號與括號日期", "- [S1] 當 x 時應 y [test:test_alive]\n  - 代使用者裁定(2026-09-26): 撤除這條", True),
             ("②裁定後一句話講撤除", "- [S1] 當 x 時應 y [test:test_alive]\n  - 裁定:這條撤除了", True),
             ("①裁定：保留", "- [S1] 當 x 時應 y [test:test_alive]\n  - 代使用者裁定：保留,只把舊說法撤除", False),
             ("⑤裁定前綴很長(括號日期加理由)", "- [S1] 當 x 時應 y [test:test_alive]\n  - 代使用者裁定(2026-09-26,理由是展示批次改版之後原本的流程不再需要): 改寫:舊守衛撤除", False),
             ("⑥同一行兩個裁定,第二個撤除", "- [S1] 當 x 時應 y [test:test_alive]\n  - 裁定:改寫 x;另裁定:撤除這條", True),
             ("⑦裁定:改為", "- [S1] 當 x 時應 y [test:test_alive]\n  - 裁定:改為新行為,舊守衛撤除", False),
             ("⑦裁定:引號包改寫", "- [S1] 當 x 時應 y [test:test_alive]\n  - 裁定:「改寫」舊守衛撤除", False),
             ("⑧兩行說明,第二行才撤除", "- [S1] 當 x 時應 y [test:test_alive]\n  - 裁定:改寫 x\n  - 2026-09-30 再裁定:撤除這條", True),
             ("⑧空行之後的說明不算下一層", "- [S1] 當 x 時應 y [test:test_alive]\n\n  - 這條撤除了", False),
             ("⑨裁定與撤除之間沒有冒號", "- [S1] 當 x 時應 y [test:test_alive]\n  - 代使用者裁定撤除這條,理由:展示不再需要", True),
             ("⑨撤除在裁定之前", "- [S1] 當 x 時應 y [test:test_alive]\n  - 撤除這條(使用者裁定,見 https://example.com/x)", True),
             ("⑨裁定撤除後面有欄位冒號", "- [S1] 當 x 時應 y [test:test_alive]\n  - 裁定撤除舊測試,改綁 [test:t_new]", True),
             ("⑩不保留不算保留", "- [S1] 當 x 時應 y [test:test_alive]\n  - 裁定:撤除,不保留舊測試", True),
             ("⑩已改寫", "- [S1] 當 x 時應 y [test:test_alive]\n  - 裁定:已改寫,舊守衛撤除", False),
             ("⑩粗體改寫", "- [S1] 當 x 時應 y [test:test_alive]\n  - 裁定:**改寫** 舊守衛撤除", False),
             ("⑪裁定:改成", "- [S1] 當 x 時應 y [test:test_alive]\n  - 裁定:改成新行為,舊守衛撤除", False),
             ("⑪裁定:維持", "- [S1] 當 x 時應 y [test:test_alive]\n  - 裁定:維持原條款,舊測試撤除", False),
             ("⑫只有空白字元的行也算斷開", "- [S1] 當 x 時應 y [test:test_alive]\n      \n  - 這條撤除了", False),
             ("⑬裁定與冒號之間夾著撤除,冒號後是改寫兩字", "- [S1] 當 x 時應 y [test:test_alive]\n  - 代使用者裁定撤除這條,理由:改寫後的新測試已涵蓋", True),
             ("⑭箭頭與方頭括號包改寫", "- [S1] 當 x 時應 y [test:test_alive]\n  - 裁定:→ 改寫 x,舊守衛撤除\n  - 裁定:【改寫】舊守衛撤除", False),
             ("⑮未保留、沒有保留、無需保留都不算保留", "- [S1] 當 x 時應 y [test:test_alive]\n  - 這條撤除,未保留也沒有保留,無需保留", True),
             ("③沒有裁定前綴:照舊", "- [S1] 當 x 時應 y [test:test_alive]\n  - 這條撤除了", True),
             ("③沒有裁定前綴、寫保留", "- [S1] 當 x 時應 y [test:test_alive]\n  - 撤除一半,其餘保留", False),
             ("④條款已標作廢(另由作廢掛活測試那條管)", "- [S1] 當 x 時應 y [test:test_alive] [status:superseded] [被取代:無 x]\n  - 代使用者裁定：撤除這條", False)]
    for label, body, want in cases:
        e = m.Env.from_texts(vault, {"Projects/P_計劃.md": head + body + "\n"})
        got = m._doctor_test_ref_lines(e, root)["prose"]
        check(f"{label}:{'列' if want else '不列'}", bool(got) == want, str(got))


def _s21_cases(label, cases):
    """S21 三支測試共用:每格 (說明, 來源句, X 全文或 None, 要不要列) → 在假圖譜跑 _doctor_revisit_ref_lines 逐格比。回 m 或 None。"""
    m = _load_lumos_inproc()
    root, _b = _tr_repo()
    vault = root / "docs" / "kg-knowledge"
    fn = getattr(m, "_doctor_revisit_ref_lines", None)
    check(f"★前置★ {label}:有 _doctor_revisit_ref_lines", fn is not None, "")
    if fn is None:
        return None
    for desc, src, xtext, want in cases:
        texts = {"Projects/P_計劃.md": _S21_HEAD + src + "\n"}
        if xtext is not None:
            texts["Systems/X.md"] = _S21_HEAD + xtext + "\n"
        got = fn(m.Env.from_texts(vault, texts))
        check(f"{desc}:{'列' if want else '不列'}", bool(got) == want, str(got))
    return m, vault


_S21_HEAD = "---\ntype: project\nstatus: doing\nsummary: |-\n  WHY:x\n---\n# 標題\n"


def t_doctor_s21_revisit_ref_dated():
    """[A3 S1] doctor S21:「[[X]] … REVISIT 日期」(日期在 REVISIT 前或後、24 字內;REVISIT 與日期包在反引號裡也認)
    而 X 沒有那天的回頭條件行 → 列;X 有那天的日期式、條件式 [by:]、或那天但已結案的行 → 不列(rtb 第三輪提案 A3)。
    翻紅釘:不認 [by:] → ③紅;把已結案當沒有 → ④紅;剝掉行內程式碼才找 REVISIT → ②紅。"""
    print("t_doctor_s21_revisit_ref_dated")
    x = "REVISIT:2026-10-20 量一次"
    r = _s21_cases("S1", [
        ("①的 REVISIT 日期,X 沒有那天", "見 [[Systems/X]] 的 REVISIT 2026-11-08 再量。", x, True),
        ("②既有那條 `REVISIT:日期`(包在反引號裡也認),X 沒有那天", "跟 [[Systems/X]] 既有那條 `REVISIT:2026-11-08` 量的是同一件事。", x, True),
        ("③X 有條件式 [by:那天]", "見 [[Systems/X]] 的 REVISIT 2026-11-08 再量。", "REVISIT:[when-file:a.py][by:2026-11-08] 回頭", False),
        ("④X 有那天但已結案", "見 [[Systems/X]] 的 REVISIT 2026-11-08 再量。", "REVISIT:2026-11-08 量 [closed:2026-10-01 已量過了]", False),
        ("⑤日期寫在 REVISIT 前面,X 有那天", "由 [[Systems/X]] 的 2026-10-20 REVISIT 承接。", x, False),
        ("⑥日期寫在 REVISIT 前面,X 沒有那天", "由 [[Systems/X]] 的 2026-11-08 REVISIT 承接。", x, True),
        # 代碼審 r1 正確性席 F2:全形冒號後的日期要讀到(原本退化成「X 有任一條就不列」)
        ("⑧全形冒號:REVISIT:日期,X 沒有那天", "見 [[Systems/X]] 的 REVISIT：2026-11-08 再量。", x, True)])
    if r:
        m, vault = r
        got = m._doctor_revisit_ref_lines(m.Env.from_texts(vault, {
            "Projects/P_計劃.md": _S21_HEAD + "見 [[Systems/X]] 的 REVISIT 2026-11-08 再量。\n", "Systems/X.md": _S21_HEAD + x + "\n"}))
        check("⑦列出那行帶來源篇、行號、目標與日期",
              bool(got) and "Projects/P_計劃.md:" in got[0] and "Systems/X" in got[0] and "2026-11-08" in got[0], str(got))


def t_doctor_s21_revisit_ref_undated():
    """[A3 S2] doctor S21:「回頭條件見/在/寫在/記在/放在 [[X]]」不帶日期,X 一條回頭條件行都沒有 → 列;有任一條(含已結案)→ 不列。"""
    print("t_doctor_s21_revisit_ref_undated")
    _s21_cases("S2", [
        ("①回頭條件見 X,X 一條都沒有", "回頭條件見 [[Systems/X]]。", "沒有回頭條件", True),
        ("②回頭條件記在 X,X 一條都沒有", "這件事的回頭條件記在 [[Systems/X]]。", "沒有回頭條件", True),
        ("③回頭條件寫在 X,X 有一條(已結案也算)", "回頭條件寫在 [[Systems/X]]。", "REVISIT:2026-01-01 x [closed:2026-02-01 已處理完畢]", False),
        ("④回頭條件在 X,X 有一條未結案", "回頭條件在 [[Systems/X]]。", "REVISIT:2026-10-20 量一次", False),
        # 代碼審 r2 正確性席 F1:日期緊接在連結後、中間隔分號也要讀到(r1 把分號算句尾後切掉了)
        ("⑤回頭條件見 X;日期,X 沒有那天", "回頭條件見 [[Systems/X]];2026-11-08。", "REVISIT:2026-10-20 量一次", True)])


def t_doctor_s21_revisit_ref_excluded():
    """[A3 S3] doctor S21 不列的情形:連結到 REVISIT 或日期之後 30 字內(到句號為止)有待辦指示詞、X 不存在、連結包在行內程式碼裡、
    整句在圍欄裡;30 字之外的指示詞不排除(真懸空那句後半有「規則改成軟提醒」)。翻紅釘:不排除待辦指示 → ①②紅;看整句 → ③紅。"""
    print("t_doctor_s21_revisit_ref_excluded")
    x = "REVISIT:2026-10-20 量一次"
    _s21_cases("S3", [
        ("①待辦指示:REVISIT 之後 30 字內有「改寫」", "[[Systems/X]] 各有一條 `REVISIT:2026-11-08`,兩條都改寫成已由本計劃回答。", x, False),
        ("②待辦指示:REVISIT 前面有「把…改成」", "[[Systems/X]] 把 11-01 那行 REVISIT 改成指向本計劃。", "沒有回頭條件", False),
        ("③30 字之外的「改成」不排除", "跟 [[Systems/X]] 既有那條 `REVISIT:2026-11-08` 量的是同一件事,到期時用本口徑一次量、兩處合併,之後規則改成軟提醒。", x, True),
        ("④連結包在行內程式碼裡(舉例)", "回頭條件在 `[[Systems/X]]` 的 REVISIT 2026-11-08。", x, False),
        ("⑤整句在圍欄裡", "```\n見 [[Systems/X]] 的 REVISIT 2026-11-08\n```", x, False),
        ("⑥X 不存在(壞連結歸既有檢查)", "見 [[Systems/X]] 的 REVISIT 2026-11-08。", None, False)])
    # 代碼審 r2 正確性席 F2:連結跟 REVISIT 不跨句配對(;後面是本篇自己的回頭條件);r2 架構對齊席:句尾只准一份定義
    r2 = _s21_cases("S3-r2", [("⑫連結與 REVISIT 隔著分號(本篇自己的回頭條件)", "沿用 [[Systems/X]] 的做法;REVISIT:2026-11-08 重看。", x, False)])
    if r2:
        m2 = r2[0]
        check("⑬句尾只有一份定義(S21 與漂移檢查共用 _SENT_END_RE)",
              not hasattr(m2, "_RREF_SENT_END_RE") and getattr(m2, "_DRIFT_M1_CUT_RE", None) is getattr(m2, "_SENT_END_RE", 0), "")
    # 代碼審 r1 正確性席 F1、F4:待辦詞範圍不含連結本身的名稱;句尾除了。也認!?;
    m = _load_lumos_inproc()
    vault = _tr_repo()[0] / "docs" / "kg-knowledge"
    for desc, src, tname, want in (
            ("⑧連結名稱含「結案」,句子本身不是待辦", "見 [[Systems/結案X]] 的 REVISIT 2026-11-08 再量。", "Systems/結案X.md", True),
            ("⑨回頭條件見名稱含「改成」的篇,那篇一條都沒有", "回頭條件見 [[Systems/改成X]]。", "Systems/改成X.md", True),
            ("⑩分號斷句:下一句的「改成」不算", "見 [[Systems/X]] 的 REVISIT 2026-11-08 再量;另外把 Y 改成 Z。", "Systems/X.md", True)):
        body = x if tname == "Systems/X.md" or "結案" in tname else "沒有回頭條件"
        got = m._doctor_revisit_ref_lines(m.Env.from_texts(vault, {"Projects/P_計劃.md": _S21_HEAD + src + "\n", tname: _S21_HEAD + body + "\n"}))
        check(f"{desc}:{'列' if want else '不列'}", bool(got) == want, str(got))
    # 代碼審 r1 正確性席 F3:同一行大量行內程式碼加大量引用,判「在不在程式碼裡」原本每次掃全部區段,成平方
    e = m.Env.from_texts(vault, {"Projects/P_計劃.md": _S21_HEAD + "`a` [[Systems/X]] REVISIT 2026-11-08 " * 30000 + "\n", "Systems/X.md": _S21_HEAD + x + "\n"})
    t0 = _cpu_now()
    m._doctor_revisit_ref_lines(e)
    check("⑪同一行三萬組行內程式碼加引用(5 秒內)", _cpu_now() - t0 < 5, f"{_cpu_now() - t0:.1f}s")
    # ⑦效能:一行兩萬個 [[ 原本回溯成平方(85KB 要 41 秒);連結內文不收 [ 之後是線性
    m = _load_lumos_inproc()
    e = m.Env.from_texts(_tr_repo()[0] / "docs" / "kg-knowledge",
                         {"Projects/P_計劃.md": _S21_HEAD + "[[" * 20000 + "REVISIT" + "]]" * 20000 + "\n", "Systems/X.md": _S21_HEAD})
    t0 = _cpu_now()
    m._doctor_revisit_ref_lines(e)
    check("⑦一行兩萬個 [[ 不回溯成平方(5 秒內)", _cpu_now() - t0 < 5, f"{_cpu_now() - t0:.1f}s")


def t_doctor_s20_prose_retire_manual():
    """[C5 S1] doctor S20 散文撤除候選也看掛 [manual:] 的條款(rtb 2026-10-03 第三輪:Phase 13 七條子行寫撤除、主行掛 [manual:]
    沒標作廢,只看 [test:] 的偵測漏掉):整篇沒有 [test:] 也照看;[manual:] 已寫成已撤除、已標作廢、下一層沒寫撤除的不列;
    修法提示講標作廢。翻紅釘:入口篩選不認 [manual:] → ①紅;候選條件只認測試名 → ②紅;不跳過已撤除 → ③紅。"""
    print("t_doctor_s20_prose_retire_manual")
    m = _load_lumos_inproc()
    root, _b = _tr_repo()
    vault = root / "docs" / "kg-knowledge"
    head = "---\ntype: project\nstatus: doing\nsummary: |-\n  WHY:計劃\n---\n# P\n"
    cases = [("①整篇只有 [manual:]、下一層寫撤除", "- [S1] 當 x 時應 y [manual:開頁面目測一次]\n  - 代使用者裁定:撤除這條", True),
             ("②同篇另有 [test:] 條款,[manual:] 那條下一層寫撤除", "- [S1] 當 x 時應 y [test:test_alive]\n- [S2] 當 a 時應 b [manual:開頁面目測一次]\n  - 裁定:撤除", True),
             ("③[manual:] 已寫成已撤除", "- [S1] 當 x 時應 y [manual:已撤除,見 Issues/X]\n  - 裁定:撤除", False),
             ("④已標作廢", "- [S1] 當 x 時應 y [manual:開頁面目測一次] [status:superseded] [被取代:無 x]\n  - 裁定:撤除", False),
             ("⑤下一層沒寫撤除", "- [S1] 當 x 時應 y [manual:開頁面目測一次]\n  - 裁定:改寫 x", False),
             ("⑦[manual:] 太短(條款解析判成未標)", "- [S1] 當 x 時應 y [manual:x]\n  - 裁定:撤除", False)]
    for label, body, want in cases:
        e = m.Env.from_texts(vault, {"Projects/P_計劃.md": head + body + "\n"})
        got = m._doctor_test_ref_lines(e, root)["prose"]
        check(f"{label}:{'列' if want else '不列'}", bool(got) == want, str(got))
    e = m.Env.from_texts(vault, {"Projects/P_計劃.md": head + cases[0][1] + "\n"})
    got = m._doctor_test_ref_lines(e, root)["prose"]
    check("⑥列出的那行講是 [manual:] 條款", got and "[manual:]" in got[0], str(got))
    e = m.Env.from_texts(vault, {"Projects/P_計劃.md": head + "- [S1] 當 x 時應 y [test:test_alive] [manual:開頁面目測一次]\n  - 裁定:撤除\n"})
    got = m._doctor_test_ref_lines(e, root)["prose"]
    check("⑧同一行同時掛 [test:] 與 [manual:] → 只列一次(以 [test:] 為準)", len(got) == 1 and "[test:]" in got[0], str(got))
    # ⑨同編號定義兩次:條款解析判成重複(要人先修),[manual:] 這條路照它的判定不列、不自己重判(Enzo 2026-10-07 裁;
    # 代碼審 r3 架構對齊席);[test:] 那條路照舊列——兩條路在這個形狀上刻意不同,釘住免得被「修成一致」又長出第二套判法
    for tag, want in (("[manual:開頁面目測一次]", False), ("[test:test_alive]", True)):
        e = m.Env.from_texts(vault, {"Projects/P_計劃.md": head + f"- [S1] 當 x 時應 y {tag}\n  - 裁定:撤除\n- [S1] 當 z 時應 w [manual:另一個說明喔]\n"})
        got = m._doctor_test_ref_lines(e, root)["prose"]
        check(f"⑨同編號定義兩次、第一條掛 {tag} 下一層寫撤除 → {'列' if want else '不列'}", bool(got) == want, str(got))
    # ⑩⑪ 代碼審收尾輪正確性席:[manual:] 這條路要跟 [test:] 那條路看同一批行——同行的 [test:] 寫法 [test:] 那條路認得(全形冒號、
    # 括號內空白)就讓它列;摘要(開頭欄位)裡長得像條款的行不是驗收條款,兩條路都不列
    for label, tag in (("全形冒號", "[test：test_alive]"), ("括號內空白", "[ test : test_alive ]")):
        e = m.Env.from_texts(vault, {"Projects/P_計劃.md": head + f"- [S1] 當 x 時應 y [manual:開頁面目測一次] {tag}\n  - 裁定:撤除\n"})
        got = m._doctor_test_ref_lines(e, root)["prose"]
        check(f"⑩同一行掛 [manual:] 與{label}的 [test:] → 只列一次", len(got) == 1, str(got))
    fm = "---\ntype: project\nstatus: doing\nsummary: |-\n  WHY:計劃\n  - [S1] a [manual:開頁面目測一次]\n    - 裁定:撤除\n---\n# P\n- [S2] 當 x 時應 y [manual:開頁面目測一次]\n"
    e = m.Env.from_texts(vault, {"Projects/P_計劃.md": fm})
    got = m._doctor_test_ref_lines(e, root)["prose"]
    check("⑪開頭欄位摘要裡長得像條款的行:不列", got == [], str(got))
    print("  ✓ t_doctor_s20_prose_retire_manual")
