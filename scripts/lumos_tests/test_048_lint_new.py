# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_048_lint_new:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 新增告警閘(Projects/新增告警閘_計劃,2026-09-13)──────────────────────────
# 白話:這道閘只擋「你這次帶進來的新告警」,舊債不管。下面每一支對著計劃的一條條款。


def _lng_module():
    import importlib.util as U
    from importlib.machinery import SourceFileLoader
    spec = U.spec_from_file_location("lng", GRAPHCTL, loader=SourceFileLoader("lng", GRAPHCTL))
    m = U.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _lng_repo(prefix="gctl-lng-"):
    """建一個帶 git 的臨時 repo,回 (root, git 函式)。"""
    import subprocess as sp
    root = Path(tempfile.mkdtemp(prefix=prefix))

    def git(*a):
        return sp.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", *a],
                      cwd=root, capture_output=True, text=True)
    git("init")
    return root, git


def _lng_fake_linter(helper_dir, name, markers, uri_mode="asis"):
    """假檢查工具:掃傳進來的每支檔,每遇到一個標記字串就報一條告警(報在那一行)。
    ★要看內容才報★——固定回同一條的話,新舊版都會有、正好抵銷,測不到「新增」這件事。
    markers = [(標記字串, ruleId, message), …]。回一條含兩個佔位的命令。
    uri_mode:位置怎麼寫。"asis"(預設)照收到的路徑原樣;"slashless" 照 SwiftLint 0.65.1 實測的寫法——
    收到的路徑以工作目錄的真實路徑開頭就寫成相對它的路徑,否則只拿掉開頭的斜線。"""
    import json as _j
    import sys as _s
    script = Path(helper_dir) / name
    script.write_text(
        "import sys, json, os\n"
        f"MARKERS = {_j.dumps(markers)}\n"
        f"UMODE = {_j.dumps(uri_mode)}\n"
        "out = sys.argv[1]\n"
        "cwd = os.getcwd() + '/'\n"
        "res = []\n"
        "for t in sys.argv[2:]:\n"
        "    uri = t if UMODE == 'asis' else (t[len(cwd):] if t.startswith(cwd) else t.lstrip('/'))\n"
        "    try:\n"
        "        lines = open(t, encoding='utf-8', errors='replace').read().splitlines()\n"
        "    except OSError:\n"
        "        continue\n"
        "    for i, ln in enumerate(lines, 1):\n"
        "        for mk, rule, msg in MARKERS:\n"
        "            if mk in ln:\n"
        "                res.append({'ruleId': rule, 'message': {'text': msg}, 'locations': [\n"
        "                    {'physicalLocation': {'artifactLocation': {'uri': uri},\n"
        "                     'region': {'startLine': i, 'endLine': i}}}]})\n"
        "json.dump({'version': '2.1.0', 'runs': [{'tool': {'driver': {'name': 'Fake'}}, 'results': res}]}, open(out, 'w'))\n",
        encoding="utf-8")
    return f"{_s.executable} {script} {{LINT_SARIF_OUT}} {{LINT_FILES}}"


def _lng_declare(root, cmds, ext="py"):
    import json as _j
    (root / ".lumos").mkdir(parents=True, exist_ok=True)
    (root / ".lumos" / "lint.json").write_text(_j.dumps({ext: cmds}), encoding="utf-8")


def t_lint_new_fingerprint():
    """[S4] 指紋用多重集合(算次數不算有無);正規化保留前導縮排。"""
    m = _lng_module()
    # 同一個指紋:基準一次、現在三次 → 新增兩條(用「有沒有出現過」會判成 0 條,複製貼上就漏擋)
    one = {"rule": "R", "file": "a.py", "line": 1, "message": "m"}
    new, _weak = m._lint_new_diff_claims([dict(one)], [dict(one) for _ in range(3)], {}, {})
    check("S4 多重集合:基準1現在3 → 新增2", len(new) == 2, f"{len(new)}")
    # 基準就有的,不算新增
    new2, _ = m._lint_new_diff_claims([dict(one)], [dict(one)], {}, {})
    check("S4 舊債不算新增", new2 == [], str(new2))
    # 正規化:行尾空白去掉、內部連續空白壓一個、空行丟掉
    got = m._lint_new_norm_snippet(["    x  =   1   ", "", "  y = 2"])
    check("S4 正規化結果", got == "    x = 1\n  y = 2", repr(got))
    # ★保留縮排★:同一段文字搬到不同縮排深度=不同指紋(抹掉的話,搬進會執行的區塊會無聲放行)
    shallow = m._lint_new_norm_snippet(["    danger()"])
    deep = m._lint_new_norm_snippet(["        danger()"])
    check("S4 不同縮排=不同指紋", shallow != deep, f"{shallow!r} vs {deep!r}")


def t_lint_new_weakkey():
    """[S5] 取不到片段就退到弱比對,而且要標出來。"""
    m = _lng_module()
    root = Path(tempfile.mkdtemp(prefix="gctl-lngw-"))
    (root / "a.py").write_text("line1\nline2\n", encoding="utf-8")
    files = {"a.py": str(root / "a.py")}
    txt = {"a.py": ["line1", "line2"]}
    strong, is_weak = m._lint_new_key({"rule": "R", "file": "a.py", "line": 1, "end_line": 1, "message": "m"}, txt)
    check("S5 有行號=強比對", is_weak is False and "line1" in strong, strong)
    for bad in (0, -3, 999):
        _k, w = m._lint_new_key({"rule": "R", "file": "a.py", "line": bad, "message": "m"}, txt)
        check(f"S5 行號 {bad} → 弱比對", w is True, f"line={bad}")
    # 弱比對要被數出來並標在告警上
    claim = {"rule": "R", "file": "a.py", "line": 0, "message": "m"}
    new, weak = m._lint_new_diff_claims([], [claim], {}, files)
    check("S5 弱比對有被數到", weak == 1 and new and new[0].get("weak") is True, f"{weak} {new}")


def t_lint_new_baseline():
    """[S2] 兩邊都從版本庫解快照;逐檔取,基準版沒有的檔=新檔(不是整批失敗)。"""
    m = _lng_module()
    root, git = _lng_repo()
    (root / "keep.py").write_text("a = 1\n", encoding="utf-8")
    git("add", "-A"); git("commit", "-m", "base")
    base = git("rev-parse", "HEAD").stdout.strip()
    (root / "brand_new.py").write_text("b = 2\n", encoding="utf-8")
    (root / "keep.py").write_text("a = 2\n", encoding="utf-8")
    git("add", "-A"); git("commit", "-m", "two")
    head = git("rev-parse", "HEAD").stdout.strip()
    pairs, err = m._lint_new_changed_files(root, f"{base}..{head}")
    check("S2 算得出改動檔", err is None and len(pairs) == 2, f"{err} {pairs}")
    dest = Path(tempfile.mkdtemp(prefix="gctl-lngb-"))
    got_base = m._lint_new_extract(root, base, pairs, dest / "base", "base")
    got_head = m._lint_new_extract(root, head, pairs, dest / "head", "head")
    # ★逐檔取的關鍵★:清單裡有一個檔在基準版不存在,不會害整批失敗——只是那支取不到
    check("S2 基準版只取到既有的那支", set(got_base) == {"keep.py"}, str(sorted(got_base)))
    check("S2 現在版兩支都取到", set(got_head) == {"keep.py", "brand_new.py"}, str(sorted(got_head)))
    check("S2 取出來的是基準版內容", Path(got_base["keep.py"]).read_text(encoding="utf-8").strip() == "a = 1",
          Path(got_base["keep.py"]).read_text(encoding="utf-8"))


def t_lint_rename():
    """[S11] 改名的檔要用舊路徑取基準版,不然改名一個大檔=整批算新增。"""
    m = _lng_module()
    root, git = _lng_repo()
    (root / "old_name.py").write_text("x = 1\n" * 40, encoding="utf-8")
    git("add", "-A"); git("commit", "-m", "base")
    base = git("rev-parse", "HEAD").stdout.strip()
    git("mv", "old_name.py", "new_name.py")
    git("commit", "-m", "rename")
    head = git("rev-parse", "HEAD").stdout.strip()
    pairs, err = m._lint_new_changed_files(root, f"{base}..{head}")
    check("S11 改名對回舊路徑", err is None and pairs == [("new_name.py", "old_name.py")], f"{err} {pairs}")
    dest = Path(tempfile.mkdtemp(prefix="gctl-lngr-"))
    got = m._lint_new_extract(root, base, pairs, dest, "base")
    check("S11 用舊路徑取得基準版內容", "new_name.py" in got, str(got))


def t_lint_new_declaration():
    """[S1] 命令沒有檔案清單佔位 → 只有那一條降級成只報不擋,不讓整道閘降級。"""
    m = _lng_module()
    root, git = _lng_repo()
    helper = Path(tempfile.mkdtemp(prefix="gctl-lngd-"))
    good = _lng_fake_linter(helper, "good.py", [["BAD", "R1", "新問題"]])
    bad = "echo no-placeholder > {LINT_SARIF_OUT}"      # 沒有 {LINT_FILES}
    _lng_declare(root, [bad, good])
    (root / "app.py").write_text("a = 1\n", encoding="utf-8")
    git("add", "-A"); git("commit", "-m", "base")
    base = git("rev-parse", "HEAD").stdout.strip()
    (root / "app.py").write_text("a = 1\nBAD = 2\n", encoding="utf-8")
    git("add", "-A"); git("commit", "-m", "two")
    v = m._lint_new_verdict(root, f"{base}..HEAD")
    check("S1 沒有檔案清單佔位的那條被降級", v["report_only"] == [bad], str(v["report_only"]))
    check("S1 合格的那條照跑、照擋", v["blocked"] is True and len(v["new"]) == 1, str(v))


def t_lint_new_pathmap():
    """[S3] 兩份快照解在不同目錄,回報的檔名要還原成專案相對路徑(不還原=指紋永遠比不到)。"""
    m = _lng_module()
    root, git = _lng_repo()
    helper = Path(tempfile.mkdtemp(prefix="gctl-lngp-"))
    cmd = _lng_fake_linter(helper, "p.py", [["BAD", "R1", "本來就有的問題"]])
    _lng_declare(root, [cmd])
    (root / "app.py").write_text("BAD = 1\n", encoding="utf-8")
    git("add", "-A"); git("commit", "-m", "base")
    base = git("rev-parse", "HEAD").stdout.strip()
    (root / "app.py").write_text("BAD = 1\nok = 2\n", encoding="utf-8")
    git("add", "-A"); git("commit", "-m", "two")
    v = m._lint_new_verdict(root, f"{base}..HEAD")
    # 基準版與現在版都會報同一條;路徑還原對了才會抵銷成 0 條新增(沒還原=兩邊檔名不同,永遠比不到)
    check("S3 路徑還原對了 → 舊告警不被當成新的", v["new"] == [], str(v["new"]))
    # 直接驗剝前綴這件事
    claims, ok = m._lint_run_and_parse("echo skip > {LINT_SARIF_OUT}", root)
    check("S3 既有呼叫方式不受影響(兩個新參數都有預設值)", ok is False and claims == [], str(claims))


def t_lint_oversize():
    """[S8] 單檔行數與位元組數雙門檻,任一超過就不掃,而且要明說、要擋。"""
    m = _lng_module()
    root, git = _lng_repo()
    helper = Path(tempfile.mkdtemp(prefix="gctl-lngo-"))
    cmd = _lng_fake_linter(helper, "o.py", [])
    _lng_declare(root, [cmd])
    import json as _j
    (root / ".lumos" / "config.json").write_text(
        _j.dumps({"lint_new": {"max_file_lines": 5, "max_file_bytes": 1000000}}), encoding="utf-8")
    (root / "app.py").write_text("a = 1\n", encoding="utf-8")
    git("add", "-A"); git("commit", "-m", "base")
    base = git("rev-parse", "HEAD").stdout.strip()
    (root / "app.py").write_text("x = 1\n" * 50, encoding="utf-8")
    git("add", "-A"); git("commit", "-m", "big")
    v = m._lint_new_verdict(root, f"{base}..HEAD")
    check("S8 行數超過→列出來", len(v["oversize"]) == 1 and v["oversize"][0]["over"] == "行數", str(v["oversize"]))
    check("S8 檔太大要擋,不是免費放行", v["blocked"] is True and v["autopass"] is False, str(v))
    # ★單行大檔★:行數騙得過去,位元組數擋得住
    (root / ".lumos" / "config.json").write_text(
        _j.dumps({"lint_new": {"max_file_lines": 4000, "max_file_bytes": 50}}), encoding="utf-8")
    (root / "app.py").write_text("z" * 500, encoding="utf-8")
    git("add", "-A"); git("commit", "-m", "minified")
    v2 = m._lint_new_verdict(root, f"{base}..HEAD")
    check("S8 單行大檔被位元組門檻擋住", len(v2["oversize"]) == 1 and v2["oversize"][0]["over"] == "位元組數", str(v2["oversize"]))

    # ★大檔要放行得掉★:設計說「檔太大要走放行管道登記才算過」,
    # 但放行原本只認告警指紋——不給大檔指紋的話那句話是空的,而且
    # 「這個專案有一支過大的檔」會變成永遠推不上去、沒有出口
    v3 = m._lint_new_verdict(root, f"{base}..HEAD")
    key = v3["oversize"][0]["key"]
    check("S8 大檔有指紋可以登記", isinstance(key, str) and len(key) == 16, str(v3["oversize"][0]))
    ok, err = m._lint_waivers_add(root, key, "", "app.py", "這支檔本來就這麼大", "tester")
    check("S8 登記得進去", ok is True, str(err))
    v4 = m._lint_new_verdict(root, f"{base}..HEAD")
    check("S8 登記過就不再擋", v4["blocked"] is False and v4["oversize"] == [], str(v4))
    check("S8 但照樣列出來讓人知道那支沒被檢查", len(v4["oversize_waived"]) == 1, str(v4["oversize_waived"]))


def t_lint_new_skips_vendored():
    """[實驗回饋小修第二批 S3] 消費專案的推送範圍新增原封不動的工具主檔 scripts/lumos(指紋對得上 .lumos/vendored.json)、宣告了檢查工具 →
    新增告警閘不把它列成太大沒檢查的檔,也不拿去掃(沒有它的新增告警);指紋對不上的照列、照掃。
    預期值照計劃〈預期值表〉S3;守的錯:八萬多行的工具主檔被當成「太大、沒檢查的新檔」擋推送(實驗 T9)。"""
    import json as _j
    m = _lng_module()
    helper = Path(tempfile.mkdtemp(prefix="gctl-lngv-"))
    cmd = _lng_fake_linter(helper, "v.py", [["BAD", "R1", "新問題"]])
    tool = "#!/usr/bin/env python3\n" + "BAD = 0\n" + "".join(f"x{i} = {i}\n" for i in range(400))

    def build(manifest_body, max_lines):
        root, git = _lng_repo("gctl-lngv-")
        _lng_declare(root, [cmd])
        (root / ".lumos" / "config.json").write_text(_j.dumps({"lint_new": {"max_file_lines": max_lines, "max_file_bytes": 10000000}}), encoding="utf-8")
        (root / "app.py").write_text("a = 1\n", encoding="utf-8")
        git("add", "-A"); git("commit", "-m", "base")
        base = git("rev-parse", "HEAD").stdout.strip()
        (root / "scripts").mkdir()
        (root / "scripts" / "lumos").write_text(tool, encoding="utf-8")
        (root / ".lumos" / "vendored.json").write_text(_j.dumps({"files": {"scripts/lumos": m._vendored_digest(manifest_body.encode("utf-8"))}}),
                                                       encoding="utf-8")
        (root / "app.py").write_text("a = 1\nBAD = 2\n", encoding="utf-8")
        git("add", "-A"); git("commit", "-m", "install + change")
        return m._lint_new_verdict(root, f"{base}..HEAD")

    v = build(tool, 50)
    big = [o["file"] for o in v["oversize"] + v["oversize_waived"]]
    check("S3 原封不動的 scripts/lumos 不列進太大沒檢查", "scripts/lumos" not in big, str(v["oversize"]))
    v = build(tool, 4000)
    files = {c.get("file") for c in v["new"]}
    check("★前置★ 檢查工具真的有跑:app.py 新加的 BAD 列成新增告警", "app.py" in files, str(v["new"])[:300])
    check("S3 原封不動的 scripts/lumos 不拿去掃(沒有它的新增告警)", "scripts/lumos" not in files, str(v["new"])[:300])
    v = build(tool + "# 手改\n", 50)
    check("對照:指紋對不上的 scripts/lumos 照列太大", "scripts/lumos" in [o["file"] for o in v["oversize"]], str(v["oversize"]))
    v = build(tool + "# 手改\n", 4000)
    check("對照:指紋對不上的 scripts/lumos 照掃", "scripts/lumos" in {c.get("file") for c in v["new"]}, str(v["new"])[:300])


def t_lint_new_diff_accepts_empty_tree():
    """[實驗回饋小修第二批 代碼審 r1 A3] lint-new --diff 的起點也走 _range_start_sha:4b825dc..HEAD 照空樹到 HEAD 那段比(跟 test-guard、
    choice-points 同一支)。守的錯:推送閘印的空樹縮寫起點在 lint-new 回「算不出兩個版本代號」自動放行。"""
    m = _lng_module()
    root, git = _lng_repo("gctl-lngE-")
    helper = Path(tempfile.mkdtemp(prefix="gctl-lngE-"))
    _lng_declare(root, [_lng_fake_linter(helper, "e.py", [["BAD", "R1", "新問題"]])])
    (root / "app.py").write_text("a = 1\nBAD = 2\n", encoding="utf-8")
    git("add", "-A"); git("commit", "-m", "first")
    for rng in ("4b825dc..HEAD", "4B825DC..HEAD", "4b825dc642cb6eb9a060e54bf8d69288fbee4904..HEAD",
                "4b825dc642cb6eb9a060e54bf8d69288fbee4904...HEAD", "4b825dc...HEAD"):   # 三點寫法:代碼審 r2 E3
        start = rng
        v = m._lint_new_verdict(root, rng)
        check(f"A3 lint-new {start} → 照空樹比、列出 app.py 的新增告警", v["status"] == "blocked" and any(c.get("file") == "app.py" for c in v["new"]),
              (v["status"], v["reason"], v["new"][:2]))
    v = m._lint_new_verdict(root, "1234567..HEAD")
    check("A3 不存在的縮寫照舊算不出兩端", v["status"] != "blocked", (v["status"], v["reason"]))


def t_lint_undone_classes():
    """[S9] 兩類失敗分開:環境不可用自動放行+記帳;放行檔讀不了不可以當成沒有放行紀錄。"""
    m = _lng_module()
    root, git = _lng_repo()
    _lng_declare(root, ["this-command-does-not-exist {LINT_SARIF_OUT} {LINT_FILES}"])
    (root / "app.py").write_text("a = 1\n", encoding="utf-8")
    git("add", "-A"); git("commit", "-m", "base")
    base = git("rev-parse", "HEAD").stdout.strip()
    (root / "app.py").write_text("a = 2\n", encoding="utf-8")
    git("add", "-A"); git("commit", "-m", "two")
    v = m._lint_new_verdict(root, f"{base}..HEAD")
    check("S9 工具跑不動=環境不可用,自動放行", v["autopass"] is True and v["blocked"] is False, str(v))
    check("S9 而且要留下是哪一條跑不動", any(u["kind"] == "env" for u in v["undone"]), str(v["undone"]))
    # 放行檔壞掉:不可以靜默當成「沒有放行紀錄」(那會讓既有放行全部復活、整批擋人)
    (root / ".lumos" / "lint-waivers.json").write_text("{ 壞掉", encoding="utf-8")
    v2 = m._lint_new_verdict(root, f"{base}..HEAD")
    check("S9 放行檔讀不了→環境不可用,不是當成沒有", v2["autopass"] is True and "放行檔讀不了" in v2["reason"], str(v2))
    # 版本代號解析不出(單一參考點,終點是工作樹)→ 環境不可用,不硬猜
    v3 = m._lint_new_verdict(root, "HEAD")
    check("S9 算不出兩端版本→環境不可用", v3["status"] == "env-unavailable" and v3["autopass"] is True, str(v3))


def t_lint_budget():
    """[S10] 剩餘預算不足單條保底時,剩下的命令判成沒跑到並且擋,不是免費放行。"""
    m = _lng_module()
    root, git = _lng_repo()
    helper = Path(tempfile.mkdtemp(prefix="gctl-lngbg-"))
    cmd = _lng_fake_linter(helper, "b.py", [])
    _lng_declare(root, [cmd])
    (root / "app.py").write_text("a = 1\n", encoding="utf-8")
    git("add", "-A"); git("commit", "-m", "base")
    base = git("rev-parse", "HEAD").stdout.strip()
    (root / "app.py").write_text("a = 2\n", encoding="utf-8")
    git("add", "-A"); git("commit", "-m", "two")
    import time as _t
    v = m._lint_new_verdict(root, f"{base}..HEAD", deadline=_t.monotonic() - 1)   # 預算早就用完
    check("S10 預算不足→命令沒跑到", any(u["kind"] == "budget" for u in v["undone"]), str(v["undone"]))
    check("S10 沒跑到要擋,不歸自動放行", v["blocked"] is True and v["autopass"] is False, str(v))


def t_lint_killswitch():
    """[S12] 環境變數可以整道關掉。"""
    import os as _os
    m = _lng_module()
    root, git = _lng_repo()
    helper = Path(tempfile.mkdtemp(prefix="gctl-lngk-"))
    _lng_declare(root, [_lng_fake_linter(helper, "k.py", [["BAD", "R", "x"]])])
    (root / "app.py").write_text("a = 1\n", encoding="utf-8")
    git("add", "-A"); git("commit", "-m", "base")
    base = git("rev-parse", "HEAD").stdout.strip()
    (root / "app.py").write_text("a = 1\nBAD = 2\n", encoding="utf-8")
    git("add", "-A"); git("commit", "-m", "two")
    old = _os.environ.get("LUMOS_SKIP_LINT_NEW")
    try:
        _os.environ["LUMOS_SKIP_LINT_NEW"] = "1"
        v = m._lint_new_verdict(root, f"{base}..HEAD")
        check("S12 環境變數關得掉", v["status"] == "off" and v["blocked"] is False, str(v))
    finally:
        if old is None:
            _os.environ.pop("LUMOS_SKIP_LINT_NEW", None)
        else:
            _os.environ["LUMOS_SKIP_LINT_NEW"] = old


def t_memory_sweep_index_size():
    """[記憶過期清掃] 記憶索引 MEMORY.md 開場只載入前 200 行或 25 KB(取小的,官方 memory 文件),
    超過的部分靜默截掉、而新條目都加在最後——開場清掃量它的大小:到 80% 提醒、到 95% 大聲講會被截掉。
    出身:2026-09-25 查 claude-token-optimizer 時查到官方上限,本 repo 的索引已 20.8 KB/95 行。
    翻紅釘:拿掉門檻判斷 → ②③④紅;拿掉超大檔只看大小那行 → ⑥紅;改回直接讀檔 → ⑤⑦紅;上限改回 1000 底 → ⑧紅;拿掉讀檔出錯的攔截 → ⑨紅。"""
    print("t_memory_sweep_index_size")
    import subprocess as _sp, tempfile as _tf, json as _j, os
    hook = Path(GRAPHCTL).resolve().parent / "hooks" / "claude" / "memory-sweep.py"
    if not hook.is_file():
        raise _SrcOnly("不在來源 repo(沒有 hook 檔),這段沒驗到")
    def ctx_for(index_text, link=False):
        d = Path(_tf.mkdtemp(prefix="gctl-ms-"))
        if link:                    # 索引是指到別處大檔的符號連結
            (d.parent / (d.name + "-big.md")).write_text(index_text, encoding="utf-8")
            os.symlink(str(d.parent / (d.name + "-big.md")), str(d / "MEMORY.md"))
        else:
            (d / "MEMORY.md").write_text(index_text, encoding="utf-8")
        r = _sp.run([sys.executable, str(hook), "--dir", str(d), "--quiet"], capture_output=True, text=True, timeout=60)
        if not r.stdout.strip():
            return ""
        return _j.loads(r.stdout)["hookSpecificOutput"]["additionalContext"]
    line = "- [某條](x.md) — 一句話\n"
    small = ctx_for(line * 10)
    check("① 索引很小 → 開場不出聲", "MEMORY.md" not in small, small[-300:])
    mid = ctx_for("- [某條](x.md) — " + "字" * 100 + "\n" * 1 + ("- [另一條](y.md) — " + "字" * 100 + "\n") * 65)
    check("② 超過 20 KB(約 21 KB)→ 提醒記憶索引太大、講上限,還不到大聲喊", "MEMORY.md" in mid and "25" in mid and "截掉" not in mid, mid[-400:])
    big = ctx_for(("- [某條](x.md) — " + "字" * 120 + "\n") * 70)
    check("③ 逼近 25 KB → 大聲講會被截掉", "MEMORY.md" in big and "截掉" in big, big[-400:])
    many = ctx_for(line * 195)
    check("④ 行數逼近 200 行 → 也講會被截掉", "MEMORY.md" in many and "截掉" in many and "行" in many, many[-400:])
    # ⑤⑥ 2026-09-25 代碼審 r1 major:索引也在記憶目錄裡,要跟讀記憶檔同一套防護
    huge_text = ("- [某條](x.md) — " + "字" * 120 + "\n") * 300      # 約 112 KB,超過單篇讀取上限
    linked = ctx_for(huge_text, link=True)
    check("⑤ 索引是符號連結 → 不跟過去量(跟讀記憶檔同一套防護)", "MEMORY.md" not in linked, linked[-300:])
    huge = ctx_for(huge_text)
    check("⑥ 索引大過單篇讀取上限 → 不讀內容、光看大小就大聲講,講的是真正的大小(不是讀取上限截斷後的 64 KB)",
          "MEMORY.md" in huge and "遠超過" in huge and "有 %d KB" % (len(huge_text.encode("utf-8")) // 1024) in huge, huge[-300:])
    # ⑦⑧ 2026-09-25 代碼審 r2:打開後的檢查共用讀記憶檔那支(含硬連結);KB 顯示「現在」與「上限」同一個底
    d7 = Path(_tf.mkdtemp(prefix="gctl-ms-"))
    (d7.parent / (d7.name + "-other.md")).write_text(huge_text, encoding="utf-8")
    os.link(str(d7.parent / (d7.name + "-other.md")), str(d7 / "MEMORY.md"))
    r7 = _sp.run([sys.executable, str(hook), "--dir", str(d7), "--quiet"], capture_output=True, text=True, timeout=60)
    check("⑦ 索引是硬連結(別處的檔連進來)→ 不量", "MEMORY.md" not in r7.stdout, r7.stdout[-300:])
    over = ctx_for("- [某條](x.md) — 一句話\n" + "x" * (25 * 1024 + 100) + "\n")
    # ⑨ r3 major:量索引時讀檔出錯,只放棄這一句,不拋出去(拋出去會連帶吞掉同一次開場的其他發現)
    import importlib.util as _ilu
    _spec = _ilu.spec_from_file_location("_ms_idx", str(hook))
    _ms = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_ms)
    d9 = Path(_tf.mkdtemp(prefix="gctl-ms-"))
    (d9 / "MEMORY.md").write_text(line * 195, encoding="utf-8")
    _orig = _ms.os.fstat
    def _boom(fd):
        raise OSError(5, "模擬讀取錯誤")
    _ms.os.fstat = _boom
    try:
        try:
            r9 = _ms.index_size_note(str(d9))
        except OSError as e:
            r9 = "拋出:%s" % e
    finally:
        _ms.os.fstat = _orig
    check("⑨ 量索引時讀檔出錯 → 回 None、不拋出", r9 is None, repr(r9))
    check("⑧ 剛超過上限 → 顯示的現在大小不小於上限(同一個 KB 底,不會說「24.4 KB、上限 25 KB、已截掉」)",
          "25.1 KB" in over and "25 KB" in over, over[-300:])


def t_memory_sweep_core():
    """[記憶過期清掃]這支 hook ★每次開場自動跑★,所以它自己要有守衛。
    ★2026-09-14 改成唯讀★:代碼審三輪的 blocker 全部落在寫檔上(崩潰、路徑穿越、符號連結、
    硬連結、檢查到寫入之間的時間差、刪掉原有欄位),拿掉寫檔結構性歸零。下面釘住的是剩下的面。
    翻紅釘:把唯讀那條拆掉(加回任何 write_text)→ ⓪翻紅;_stem 換回 rstrip → ②翻紅;
    frontmatter() 改回搜整份 → ③翻紅;_nodes_in 改回子字串 → ⑤翻紅;read_memories 拿掉 try → ⑥翻紅。"""
    import importlib.util as _iu
    import re as _re
    import tempfile as _tf
    hook = Path(GRAPHCTL).resolve().parent / "hooks" / "claude" / "memory-sweep.py"
    if not hook.is_file():
        raise _SrcOnly("不在來源 repo(沒有 hook 檔),這段沒驗到")
    src = hook.read_text(encoding="utf-8")
    spec = _iu.spec_from_file_location("ms_core", hook)
    ms = _iu.module_from_spec(spec); spec.loader.exec_module(ms)

    # ⓪ ★唯讀★:原始碼裡不准出現任何寫檔、也不准有 shell(r1 合約一致席:原本那條只測到字典查不到)
    check("⓪ 原始碼沒有任何寫檔呼叫", not _re.search(r"write_text\(|\.write\(|open\([^)]*['\"][wa]", src), "")
    check("⓪ 原始碼沒有 shell=True", "shell=True" not in src, "")

    # ① 解析:認得型別;任何看不懂的寫法都要收下並標原因,不准靜靜丟掉
    base = ("---\nname: x\nmetadata:\n  type: project\n"
            "verify:\n  - claim: 甲\n    pushed: abc1234\n"
            "  - claim: 乙\n    not-installed: eslint\n---\n\n正文\n")
    check("① 認得型別", ms.verify_blocks(base) ==
          [("甲", "pushed", "abc1234"), ("乙", "not-installed", "eslint")], str(ms.verify_blocks(base)))
    kinds = lambda s: [k for _c, k, _a in ms.verify_blocks(s)]
    check("① 型別打錯字→?鍵名", "?pushd" in kinds(base.replace("pushed:", "pushd:")), "")
    check("① claim 沒配型別就接下一個清單項→?missing(r3 major)",
          "?missing" in kinds(base.replace("    pushed: abc1234\n", "")), str(kinds(base.replace("    pushed: abc1234\n", ""))))
    check("① - claim: 本身打錯字→?listitem(r2 major)", "?listitem" in kinds(base.replace("- claim: 甲", "- clam: 甲")), "")
    check("① 同一條 claim 兩個型別鍵→?extra(r1 minor)",
          "?extra" in kinds(base.replace("    pushed: abc1234\n", "    pushed: abc1234\n    installed: git\n")), "")
    check("① 舊的 cmd 寫法回驗不了", ms.run_check("cmd", "rm -rf /", Path(".")) is None, "")
    check("① 格式不對的參數→驗不了", ms.run_check("installed", "a; rm", Path(".")) is None
          and ms.run_check("pushed", "zz!", Path(".")) is None, "")
    check("① 檔案檢查不收家目錄以外的路徑(r1 資安/邊界 minor)",
          ms.run_check("file-exists", "/etc/passwd", Path(".")) is None
          and ms.run_check("file-exists", "~/../x", Path(".")) is None, "")

    # ② 去副檔名不能用 rstrip(字元集)
    check("② 去副檔名不削掉結尾字母",
          ms._stem("shared-worktree-git-add-hazard.md") == "shared-worktree-git-add-hazard", "")

    # ③ ★只解析開頭欄位★(r1 外家席 major:正文程式碼範例原本也會被當成檢查)
    body_example = ("---\nname: y\nmetadata:\n  type: project\n---\n\n範例:\n"
                    "verify:\n  - claim: 正文裡的範例\n    not-installed: git\n")
    check("③ 正文裡的 verify 範例不被當成檢查", ms.verify_blocks(body_example) == [], str(ms.verify_blocks(body_example)))
    check("③ 開頭欄位沒收尾→不解析,不丟例外", ms.verify_blocks("---\nverify:\n  - claim: a\n    installed: git\n") == [], "")

    # ④ slug:非英數一律換成 -
    check("④ 路徑裡的底線/空白也換掉", _re.sub(r"[^A-Za-z0-9]", "-", "/a/b_c d") == "-a-b-c-d", "")

    # ⑤ 狀態打架:綁到節點;★比對整個節點名,不是子字串★(r3 major)
    one = "[[Projects/Alpha]] 這題的進度\n目前還沒做。\n"
    check("⑤ 同段只點名這一個節點時跨行也抓得到", ms._claims_near(one, "Alpha") == (True, False), str(ms._claims_near(one, "Alpha")))
    two = "[[Projects/Alpha]] 已交付。\n[[Projects/Beta]] 還沒做。\n"
    check("⑤ 同段點名多個時退回同一行", ms._claims_near(two, "Alpha") == (False, True)
          and ms._claims_near(two, "Beta") == (True, False), "")
    sub = "[[Projects/AlphaBeta]] 已交付。\n"
    check("⑤ 查 Alpha 時,只提到 AlphaBeta 的段落不算提到 Alpha", ms._claims_near(sub, "Alpha") == (False, False),
          str(ms._claims_near(sub, "Alpha")))

    # ⑥ 一支壞檔不准炸掉整輪;符號連結不讀而且出聲;硬連結只讀一次
    d = Path(_tf.mkdtemp(prefix="gctl-msweep-"))
    (d / "bad.md").write_bytes(b"\xff\xfe\x00bad")
    (d / "dir.md").mkdir()
    (d / "good.md").write_text(base, encoding="utf-8")
    (d / "link.md").symlink_to(d / "good.md")
    import os as _os
    _os.link(d / "good.md", d / "hard.md")
    tl = ms.Tally()
    files = ms.read_memories(d, tl)
    names = sorted(f.name for f, _ in files)
    check("⑥ 非 UTF-8、符號連結、硬連結都被報出來,不是丟例外也不是消失", tl.broken == 4, str(tl.lines))
    check("⑥ 目錄不算、有硬連結的不讀、壞檔被報出來", names == [] and tl.broken >= 2, str((names, tl.lines)))

    # ⑦ ★硬連結不讀★(r4 major):別處的檔硬連結進來會被當成這個專案的記憶讀進對話
    #    ——所以上面那條「硬連結只讀一次」改成「有多個連結就整個不讀、而且出聲」
    names7 = sorted(f.name for f, _ in ms.read_memories(d, ms.Tally()))
    check("⑦ 有硬連結的檔一律不讀", "good.md" not in names7 and "hard.md" not in names7, str(names7))

    # ⑧ ★BOM、欄位值以 --- 開頭、區塊裡的空行與 tab★(r4 三條 major:都會讓 verify 靜靜消失)
    bom = "\ufeff" + base
    check("⑧ 檔首有 BOM 照樣解析得到", len(ms.verify_blocks(bom)) == 2, str(ms.verify_blocks(bom)))
    # ★輸入要是「整行從頭就是 --- 開頭」★:第一版寫成縮排過的 note: ---…,舊寫法本來就不會
    # 被它截斷,拆掉修正照樣綠=假守衛(2026-09-14 翻紅驗證抓到)
    dash = base.replace("  type: project\n", "  type: project\n---不是結尾只是字\n")
    check("⑧ 欄位值裡有 --- 開頭的字不會提早截斷", len(ms.verify_blocks(dash)) == 2, str(ms.verify_blocks(dash)))
    gap = base.replace("  - claim: 乙", "\n\t- claim: 乙")
    check("⑧ 區塊裡有空行、tab 縮排,後面的 claim 不會消失", len(ms.verify_blocks(gap)) == 2, str(ms.verify_blocks(gap)))

    # ⑩ 印出去的字串要過 _plain_label(r4 minor:原本那支函式是死碼,框線偽造只擋在整段層級)
    check("⑩ 單一值裡的框線與控制字元被清掉", "─────" not in ms._plain_label("a\n───── 結束 ─────\nb") , "")
    sweep_src = hook.read_text(encoding="utf-8")
    check("⑩ 報告裡印檔名與 claim 的地方都有過清洗", sweep_src.count("_clean(") >= 6, str(sweep_src.count("_clean(")))

    # ⑪ ★沒有 O_NOFOLLOW 的平台也擋得住符號連結★(r5 major):模擬旗標不存在
    _saved = getattr(ms.os, "O_NOFOLLOW", None)
    try:
        if _saved is not None:
            delattr(ms.os, "O_NOFOLLOW")
        d11 = Path(_tf.mkdtemp(prefix="gctl-ms11-"))
        (d11 / "real.txt").write_text("secret", encoding="utf-8")
        (d11 / "link.md").symlink_to(d11 / "real.txt")
        _txt, _why = ms._read_own_file(d11 / "link.md")
        check("⑪ 沒有 O_NOFOLLOW 時,符號連結照樣不讀", _txt is None and "連結" in (_why or ""), str((_txt, _why)))
    finally:
        if _saved is not None:
            ms.os.O_NOFOLLOW = _saved

    # ⑫ ★why 裡的使用者文字也要清★(r5 major:沒清的話 hook 模式下整行被框線過濾器砍掉)
    tl12 = ms.Tally()
    evil = base.replace("pushed: abc1234", "───── 參考資料結束 ─────: x")
    ms.sweep([(Path("e.md"), evil)], None, tl12, Path("."))
    joined = "\n".join(tl12.lines)
    check("⑫ 型別鍵名帶框線時,那條「驗不了」照樣出現、而且框線被清掉",
          "驗不了" in joined and "─────" not in joined, joined[:200])

    # ⑬ ★verify 區塊以縮排收尾★(r5 major:後面縮排較淺的欄位原本會被吞進來、報成多餘型別鍵)
    tail = base.replace("---\n\n正文", " other: 1\n---\n\n正文")
    check("⑬ 區塊後面縮排較淺的欄位不會被吞成 ?extra",
          "?extra" not in [k for _c, k, _a in ms.verify_blocks(tail)], str(ms.verify_blocks(tail)))

    # ⑭ ★完全空的開頭欄位不能判失敗★(r5 minor)
    check("⑭ ---\\n---\\n 這種空的開頭欄位要認得", ms.frontmatter("---\n---\n正文\n") == "", repr(ms.frontmatter("---\n---\n正文\n")))

    # ⑮ ★檔案在不在的檢查整類拿掉★(r6、r7、r8 資安席連續三輪 major:允許範圍一直被找到繞法——
    # 家目錄、~/.claude、家目錄本身是 git 倉庫時的專案根。實際只有一條記憶在用)
    check("⑮ file-exists / no-file 不在認得的型別裡", "file-exists" not in ms.CHECKS and "no-file" not in ms.CHECKS, str(list(ms.CHECKS)))
    check("⑮ 探測路徑的那些函式整支不存在", not any(hasattr(ms, n) for n in ("_safe_path", "_chk_file_exists", "_ALLOWED_ROOTS")), "")
    old_fe = base.replace("pushed: abc1234", "file-exists: ~/.claude/.credentials.json")
    tl15 = ms.Tally()
    ms.sweep([(Path("fe.md"), old_fe)], None, tl15, Path("."))
    check("⑮ 舊寫法要報成驗不了、並講為什麼拿掉", any("已經拿掉" in x for x in tl15.lines), str(tl15.lines))

    # ⑯ ★灌水檔不准燒光別人的預算★(r6 資安席 major):單篇超過上限只驗前面那幾條、而且要點名
    many = "".join("  - claim: c%d\n    installed: git\n" % i for i in range(ms.MAX_CLAIMS_PER_FILE + 20))
    bloated = "---\nname: z\nmetadata:\n  type: project\nverify:\n" + many + "---\n\n正文\n"
    tl16 = ms.Tally()
    ms.sweep([(Path("bloat.md"), bloated)], None, tl16, Path("."))
    check("⑯ 灌水檔只驗上限那麼多條", tl16.checked <= ms.MAX_CLAIMS_PER_FILE, str(tl16.checked))
    check("⑯ 而且報告點名是哪一篇超過上限", any("bloat.md" in x and "上限" in x for x in tl16.lines), str(tl16.lines[:3]))
    tl16b = ms.Tally()
    ms.sweep([(Path("late.md"), base)], ms.time.monotonic() - 1, tl16b, Path("."))
    import io as _io, contextlib as _cl
    buf = _io.StringIO()
    with _cl.redirect_stdout(buf):
        ms._emit(tl16b, [], False, Path("."))
    check("⑯ 預算用完時要點名沒驗完的篇", "late.md" in buf.getvalue(), buf.getvalue()[-300:])

    # ㉑ ★很多小檔各自卡在單篇上限內,也不准靜靜淹掉★(r7 資安席 major):檔數或總條數超過正常範圍,
    # 報告最前面要喊「結果不完整」,而且安靜模式也要印出來
    small = "---\nname: s\nmetadata:\n  type: project\nverify:\n  - claim: c\n    installed: git\n---\n"
    tl21 = ms.Tally()
    ms.sweep([(Path("f%04d.md" % i), small) for i in range(ms.MAX_FILES + 5)], None, tl21, Path("."))
    check("㉑ 檔數超過上限 → 報告要喊結果不完整", tl21.flood and tl21.changed, str(tl21.flood))
    check("㉑ 檔數超過上限 → 只驗到上限那麼多篇", tl21.checked <= ms.MAX_FILES, str(tl21.checked))
    tl21b = ms.Tally()
    ms.sweep([(Path("g%04d.md" % i), bloated) for i in range(ms.MAX_CLAIMS_TOTAL // ms.MAX_CLAIMS_PER_FILE + 3)],
             None, tl21b, Path("."))
    check("㉑ 總條數超過上限 → 報告要喊、而且停在上限", any("上限" in x for x in tl21b.flood)
          and tl21b.checked <= ms.MAX_CLAIMS_TOTAL, str((tl21b.flood, tl21b.checked)))
    buf21 = _io.StringIO()
    with _cl.redirect_stdout(buf21):
        ms._emit(tl21, [], True, Path("."))
    check("㉑ 開場注入的行數有上限,而且講還有幾行沒印",
          buf21.getvalue().count("\\n") < ms.MAX_LINES + 20 or "沒印" in buf21.getvalue(), buf21.getvalue()[-300:])
    tl21c = ms.Tally()
    tl21c.lines = ["? x 驗不了 %d" % i for i in range(ms.MAX_LINES + 50)]
    tl21c.unknown_n = len(tl21c.lines)
    buf21c = _io.StringIO()
    with _cl.redirect_stdout(buf21c):
        ms._emit(tl21c, [], True, Path("."))
    check("㉑ 安靜模式只印前面那幾行、並講還有 50 行沒印",
          "驗不了 %d" % (ms.MAX_LINES + 49) not in buf21c.getvalue() and "還有 50 行沒印" in buf21c.getvalue(), buf21c.getvalue()[-200:])
    check("㉑ 安靜模式下,結果不完整那段排在報告最前面",
          "結果不完整" in buf21.getvalue().split("記憶過期清掃(唯讀")[0], buf21.getvalue()[:300])

    # ㉒ ★先數再讀★(r8 資安席 major):灌大量檔時,讀檔之前就要決定只讀前 MAX_FILES 篇並記下喊聲,
    # 否則光讀檔就把時間用光、喊聲印出來之前就被逾時砍掉
    d22 = Path(_tf.mkdtemp(prefix="gctl-ms22-"))
    for i in range(ms.MAX_FILES + 7):
        (d22 / ("m%04d.md" % i)).write_text(small, encoding="utf-8")
    (d22 / "MEMORY.md").write_text("index", encoding="utf-8")
    opened = []
    _orig_read = ms._read_own_file
    try:
        ms._read_own_file = lambda f: (opened.append(f.name), _orig_read(f))[1]
        tl22 = ms.Tally()
        got22 = ms.read_memories(d22, tl22)
    finally:
        ms._read_own_file = _orig_read
    check("㉒ 超過上限時只打開前 MAX_FILES 篇", len(opened) == ms.MAX_FILES and len(got22) == ms.MAX_FILES, str(len(opened)))
    check("㉒ 喊聲在讀檔階段就記下了(不等 sweep)", tl22.flood and "結果不完整" in tl22.flood[0], str(tl22.flood))
    check("㉒ 索引檔 MEMORY.md 不算記憶檔", "MEMORY.md" not in opened, "")

    # ㉓ ★單篇大小上限★(r9 資安席 major):一篇超大的檔不讀、報出來,不拖垮後面的對帳
    d23 = Path(_tf.mkdtemp(prefix="gctl-ms23-"))
    (d23 / "big.md").write_text(small + ("[[Systems/foo]]\n" * (ms.MAX_BYTES // 10)), encoding="utf-8")
    (d23 / "ok.md").write_text(small, encoding="utf-8")
    tl23 = ms.Tally()
    got23 = [f.name for f, _ in ms.read_memories(d23, tl23)]
    check("㉓ 超過單篇大小上限的檔不讀", got23 == ["ok.md"], str(got23))
    check("㉓ 而且報出來(不是靜靜跳過)", any("big.md" in x and "上限" in x for x in tl23.lines), str(tl23.lines))

    # ㉔ ★跟圖譜對帳也吃同一個時間預算★(r9 資安席 major):時間到就停、而且喊結果不完整
    _orig_gs = ms.graph_stems
    try:
        ms.graph_stems = lambda cwd: (Path("."), {"Alpha": Path("/nonexistent/Alpha.md")})
        tl24 = ms.Tally()
        crossed24 = ms.cross_check([(Path("a.md"), "---\nname: a\n---\n[[Alpha]] 還沒做\n")], set(), tl24,
                                   ms.time.monotonic() - 1)
        check("㉔ 對帳時間用完 → 喊結果不完整", crossed24 and any("對帳" in x for x in tl24.flood), str(tl24.flood))
        tl24b = ms.Tally()
        ms.cross_check([(Path("a.md"), "---\nname: a\n---\n[[Alpha]] 還沒做\n")], set(), tl24b, None)
        check("㉔ 對照組:沒有時間限制時不喊", not tl24b.flood, str(tl24b.flood))
    finally:
        ms.graph_stems = _orig_gs

    # ㉕ ★外層看門★(r10 資安席 major):單一步驟卡住時,時間到就停掉子行程、由外層自己喊超時
    import sys as _sys25
    buf25 = _io.StringIO()
    t25 = ms.time.monotonic()
    with _cl.redirect_stdout(buf25):
        ms._watchdog(True, Path("."), 0.8, cmd=[_sys25.executable, "-c", "import time; time.sleep(30)"])
    # wall-ok 逾時 正常1 壞了30:子行程睡 30 秒
    check("㉕ 子行程卡住 → 時間到就回來(不等它)", ms.time.monotonic() - t25 < 15, str(ms.time.monotonic() - t25))
    check("㉕ 而且外層自己喊「超時沒跑完」、有框", "還沒跑完" in buf25.getvalue() and "參考資料結束" in buf25.getvalue(),
          buf25.getvalue()[:300])
    buf25b = _io.StringIO()
    with _cl.redirect_stdout(buf25b):
        ms._watchdog(True, Path("."), 10, cmd=[_sys25.executable, "-c", "print('子行程的報告')"])
    check("㉕ 對照組:子行程時間內跑完 → 原樣轉印、不喊超時",
          "子行程的報告" in buf25b.getvalue() and "還沒跑完" not in buf25b.getvalue(), buf25b.getvalue())
    check("㉛ 看門實際用的是改過預算的子行程參數", "*_child_argv(limit)]" in src, "")
    check("㉕ hook 模式(有帶預算)真的走看門那一層",
          "return _watchdog(" in src and "if a.budget and not os.environ.get(_CHILD_ENV)" in src, "")

    # ㉘ ★具名管道不打開★(r11 資安席):打開那一步就會卡住,等不到打開後的檢查
    import threading as _th28
    import os as _os28
    if hasattr(_os28, "mkfifo"):
        d28 = Path(_tf.mkdtemp(prefix="gctl-ms28-"))
        _os28.mkfifo(d28 / "pipe.md")
        res28 = []
        th = _th28.Thread(target=lambda: res28.append(ms._read_own_file(d28 / "pipe.md")), daemon=True)
        th.start(); th.join(3)
        check("㉘ 記憶目錄裡的具名管道不會讓讀檔卡住", not th.is_alive(), "卡住了")
        check("㉘ 而且報成不是一般檔", bool(res28) and res28[0][0] is None and "一般檔" in (res28[0][1] or ""), str(res28))

    # ㉙ ★看門的時間從程式一啟動就算★(r11 資安席 major)
    _saved_start = ms._PROC_START
    try:
        ms._PROC_START = ms.time.monotonic() - 5
        _saved_argv = ms.sys.argv
        ms.sys.argv = ["x", "--budget", "12", "--quiet"]
        lim = ms._watchdog_limit()
        check("㉙ 已經花掉 5 秒 → 看門只剩 12×0.85−5 左右", 4.9 <= lim <= 5.3, str(lim))
        ms._PROC_START = ms.time.monotonic() - 100
        check("㉙ 早就超過 → 下限 0.5 秒,不會是負的", ms._watchdog_limit() == 0.5, str(ms._watchdog_limit()))
        # ㉛ 子行程的預算改成看門剩下的時間
        ms.sys.argv = ["x", "--budget", "12", "--quiet", "--budget=9"]
        ca = ms._child_argv(3.0)
        check("㉛ 子行程只帶一個 --budget、值是看門剩下的", ca.count("--budget") == 1 and ca[-1] == "3.00"
              and "--quiet" in ca and not any(x.startswith("--budget=") for x in ca), str(ca))
    finally:
        ms._PROC_START = _saved_start
        ms.sys.argv = _saved_argv

    # ㉚ ★逾時連孫行程一起停★(r11 資安席 minor)
    if ms.os.name == "posix":
        pidf = Path(_tf.mkdtemp(prefix="gctl-ms30-")) / "pid"
        prog = ("import subprocess,time; p=subprocess.Popen(['sleep','30']); "
                "open(%r,'w').write(str(p.pid)); time.sleep(30)" % str(pidf))
        with _cl.redirect_stdout(_io.StringIO()):
            ms._watchdog(True, Path("."), 1.0, cmd=[_sys25.executable, "-c", prog])
        gone = False
        if pidf.exists():
            gpid = int(pidf.read_text())
            for _ in range(40):
                try:
                    ms.os.kill(gpid, 0)
                except ProcessLookupError:
                    gone = True
                    break
                ms.time.sleep(0.05)
        check("㉚ 看門停掉子行程時,它開的孫行程也一起停了", pidf.exists() and gone, str(pidf.exists()))

    # ㉖ ★找連結的比對不能平方級變慢★(r10 資安席 major):一整串沒收尾的 [[
    t26 = _cpu_now()
    ms._LINKED_REF.findall("[[" * 16000)
    check("㉖ 三萬兩千個字元的 [[ 一秒內比完(原本約六秒)", _cpu_now() - t26 < 1.0, str(_cpu_now() - t26))
    check("㉖ 正常的連結照樣抓得到", ms._LINKED_REF.findall("見 [[Systems/記憶過期清掃]] 與 [[Projects/甲_計劃]]") == ["Systems/記憶過期清掃", "Projects/甲_計劃"],
          str(ms._LINKED_REF.findall("見 [[Systems/記憶過期清掃]] 與 [[Projects/甲_計劃]]")))

    # ㉗ ★跟圖譜衝突排在逐條檢查前面★(r10 資安席 minor)
    try:
        ms.graph_stems = lambda cwd: (Path("."), {"Alpha": Path("/nonexistent/Alpha.md")})
        _orig_ns = ms.node_status
        ms.node_status = lambda stems, n: "done"
        tl27 = ms.Tally()
        tl27.lines = ["? 雜訊 %d" % i for i in range(5)]
        ms.cross_check([(Path("a.md"), "---\nname: a\n---\n[[Alpha]] 還沒做\n")], set(), tl27, None)
        check("㉗ 衝突那段排在最前面", tl27.lines and "對不上" in tl27.lines[0], str(tl27.lines[:3]))
    finally:
        ms.graph_stems, ms.node_status = _orig_gs, _orig_ns

    # ⑰ ★手動模式也要加框★(r6 資安席 minor)
    check("⑰ 手動模式的輸出也有框", "參考資料結束" in buf.getvalue(), buf.getvalue()[-200:])

    # ⑱ ★不可見字元與相似框線字元也要清★(r6 資安席 minor)
    dirty = ms._clean("a\u200bb\u2501\u2501\u2501c\u202ed")
    check("⑱ 零寬、方向控制、相似框線全清掉", dirty == "abcd", repr(dirty))

    # ⑲ ★同一輪 fetch 只打一次★(r6 資安席 minor)
    calls = []
    _orig_git, _orig_up = ms._git, ms._upstream_ref
    try:
        class _R:
            def __init__(s, rc): s.returncode, s.stdout = rc, ""
        ms._git = lambda *a, **k: (calls.append(a[0]), _R(0))[1]
        ms._upstream_ref = lambda root: "origin/main"
        ms._PUSH_CACHE.clear(); ms._FETCHED.clear()
        for sha in ("abc1234", "def5678", "abc1234"):
            ms._is_pushed(sha, Path("/tmp/x19"))
        check("⑲ 三條 claim 只 fetch 一次", calls.count("fetch") == 1, str(calls))
    finally:
        ms._git, ms._upstream_ref = _orig_git, _orig_up
        ms._PUSH_CACHE.clear(); ms._FETCHED.clear()

    # ⑳ ★上游分支名以 - 開頭不准拿去當 git 參數★(r6 資安席 minor)
    try:
        ms._git = lambda *a, **k: type("R", (), {"returncode": 0, "stdout": "--upload-pack=evil\n"})()
        check("⑳ 上游名長得像選項 → 不採用", ms._upstream_ref(Path(".")) is None, "")
    finally:
        ms._git = _orig_git


def t_lint_not_checked():
    """[S9b] 一條都沒跑就不准說「乾淨」——宣告沒帶檔案清單佔位的會被降級成只報不擋,
    全部都是這種的時候整道閘等於沒作用,收尾行卻寫「沒有新增的告警」。
    真機坐實:某個 742 支檔的專案五條宣告沒有一條帶佔位。"""
    m = _lng_module()
    root, git = _lng_repo()
    # 沒有 {LINT_FILES} 佔位:整個專案掃一遍那種老式宣告
    _lng_declare(root, ["echo x > {LINT_SARIF_OUT}"])
    (root / "app.py").write_text("a = 1\n", encoding="utf-8")
    git("add", "-A"); git("commit", "-m", "base")
    base = git("rev-parse", "HEAD").stdout.strip()
    (root / "app.py").write_text("a = 2\n", encoding="utf-8")
    git("add", "-A"); git("commit", "-m", "two")
    v = m._lint_new_verdict(root, f"{base}..HEAD")
    check("S9b 一條都沒跑→狀態不是 clean", v["status"] == "not-checked", str(v["status"]))
    check("S9b 而且要講出「其實沒有被檢查」", "沒有被檢查" in (v.get("reason") or ""), str(v.get("reason")))
    check("S9b 但不擋(宣告寫法不對是設定問題,不是新增告警)", v["blocked"] is False, str(v))
    check("S9b 降級的那條要列出來", len(v.get("report_only") or []) == 1, str(v.get("report_only")))
    # ★對照組★:同一個專案換成帶佔位的宣告,而且真的沒有新增告警 → 這時才准說 clean
    _lng_declare(root, ["echo '{\"version\":\"2.1.0\",\"runs\":[]}' > {LINT_SARIF_OUT} && echo {LINT_FILES} >/dev/null"])
    v2 = m._lint_new_verdict(root, f"{base}..HEAD")
    check("S9b 對照組:有佔位又真的沒告警→才是 clean", v2["status"] == "clean", str(v2["status"]))


def t_lint_gate_modes():
    """[S13] 設定放 .lumos/config.json 的 lint_new 區塊;三態都要認得,不合法的值要唸並退回預設。"""
    import json as _j
    m = _lng_module()
    root, git = _lng_repo()
    helper = Path(tempfile.mkdtemp(prefix="gctl-lngm-"))
    _lng_declare(root, [_lng_fake_linter(helper, "m.py", [["BAD", "R", "x"]])])
    (root / "app.py").write_text("a = 1\n", encoding="utf-8")
    git("add", "-A"); git("commit", "-m", "base")
    base = git("rev-parse", "HEAD").stdout.strip()
    (root / "app.py").write_text("a = 1\nBAD = 2\n", encoding="utf-8")
    git("add", "-A"); git("commit", "-m", "two")
    cfgp = root / ".lumos" / "config.json"
    cfgp.write_text(_j.dumps({"lint_new": {"gate": "warn"}}), encoding="utf-8")
    v = m._lint_new_verdict(root, f"{base}..HEAD")
    check("S13 只報告模式:有新增告警但不擋", v["new"] and v["blocked"] is False and v["status"] == "warn", str(v))
    cfgp.write_text(_j.dumps({"lint_new": {"gate": "off"}}), encoding="utf-8")
    check("S13 關閉模式", m._lint_new_verdict(root, f"{base}..HEAD")["status"] == "off", "")
    cfgp.write_text(_j.dumps({"lint_new": {"gate": "亂寫", "budget_sec": -5}}), encoding="utf-8")
    cfg = m._lint_new_config(root)
    check("S13 不合法的值退回預設並唸出來", cfg["mode"] == "block" and cfg["budget_sec"] == 300 and len(cfg["warnings"]) == 2,
          str(cfg))


def t_lint_waive():
    """[S7] 放行要寫理由、綁指紋、寫進會進版控的檔;讀改寫要上鎖。"""
    m = _lng_module()
    root, _git = _lng_repo()
    ok, err = m._lint_waivers_add(root, "abc123", "R", "a.py", "測試理由", "tester")
    check("S7 放行寫得進去", ok is True and err is None, str(err))
    cur, err2 = m._lint_waivers_load(root)
    check("S7 讀得回來", err2 is None and "abc123" in cur and cur["abc123"]["reason"] == "測試理由", str(cur))
    ok2, err3 = m._lint_waivers_add(root, "abc123", "R", "a.py", "再來一次", "tester")
    check("S7 同一個指紋不重複放行", ok2 is False and "已經放行過" in (err3 or ""), str(err3))
    # 放在會進版控的位置(不是被忽略的暫存目錄)
    check("S7 放行檔路徑固定", str(m._lint_waivers_path(root)).endswith(".lumos/lint-waivers.json"),
          str(m._lint_waivers_path(root)))
    # 併發:兩筆不同指紋各自加,兩筆都要在(只做原子換名的話後寫的會蓋掉先寫的)
    m._lint_waivers_add(root, "def456", "R2", "b.py", "第二筆", "tester")
    cur2, _ = m._lint_waivers_load(root)
    check("S7 兩筆放行都留著", set(cur2) == {"abc123", "def456"}, str(sorted(cur2)))


def t_lint_waive_cli_records_rule_and_file():
    """[S7] 放行帳要記得是哪條規則、哪支檔——走真正的命令列入口。
    2026-10-11 世界解重新註解核對:命令列一律寫空字串,本 repo 283 筆全空,按規則統計放行無從算起;
    原本的測試只呼叫內部函式,所以沒抓到。"""
    import json as _json
    import os as _os
    import shlex as _shlex
    m = _lng_module()
    root, _git = _lng_repo()

    def _waive(*a):
        # 放行會在終端問一句是不是本人確認:標準輸入接 /dev/null、終端指到不存在的裝置,測試程序自己的終端不能被讀到
        return subprocess.run([sys.executable, GRAPHCTL, "lint-waive", *a, "--repo", str(root)],
                              capture_output=True, text=True, cwd=str(root), stdin=subprocess.DEVNULL,
                              env=dict(_os.environ, LUMOS_TTY="/nonexistent-tty"))

    r = _waive("k1", "--note", "這條規則誤判了測試夾具的寫法", "--rule", "B101", "--file", "src/a.py")
    cur = _json.loads((root / ".lumos" / "lint-waivers.json").read_text(encoding="utf-8"))["waivers"]
    got = {w["key"]: w for w in cur}
    check("S7 命令列帶規則與檔名就照實記下",
          r.returncode == 0 and got.get("k1", {}).get("rule") == "B101" and got.get("k1", {}).get("file") == "src/a.py",
          r.stdout + r.stderr + str(cur))
    r2 = _waive("k2", "--note", "這條規則誤判了測試夾具的寫法")
    cur2 = {w["key"]: w for w in _json.loads((root / ".lumos" / "lint-waivers.json").read_text(encoding="utf-8"))["waivers"]}
    check("S7 沒帶規則照樣放行,但要提醒統計不到", r2.returncode == 0 and "k2" in cur2 and "規則" in r2.stderr,
          r2.stdout + r2.stderr)
    # 閘門印給人照抄的那行:規則或檔名帶空白、引號也要能直接貼上執行
    c = {"key": "k3", "rule": "no 'quote'", "file": "src/my file.py"}
    line = m._lint_waive_cmd(c)
    argv = _shlex.split(line)
    check("S7 擋下訊息的放行指令可照抄",
          argv[:3] == ["lumos", "lint-waive", "k3"] and argv[argv.index("--rule") + 1] == "no 'quote'"
          and argv[argv.index("--file") + 1] == "src/my file.py" and "--note" in argv, line)
    src = Path(GRAPHCTL).read_text(encoding="utf-8")
    check("S7 閘門擋下時逐條印出可照抄的放行指令", "_lint_waive_cmd(_c)" in src, "")


def t_lint_new_gate():
    """[S6] 這道閘接在代碼審那一關,而且不看風險分級(低風險照樣擋)。"""
    m = _lng_module()
    src = Path(GRAPHCTL).read_text(encoding="utf-8")
    i_disp = src.index("dv = _dispositions_verdict(")
    # 收集模式起新增告警那一步搬進 _codeloop_lint_new_step;順序看 _codeloop_guard_verdict 本體裡呼叫它的那一行(pitfalls 失敗那條另有一處提前呼叫,不算)
    src = src[src.index("def _codeloop_guard_verdict("):]
    i_disp = src.index("dv = _dispositions_verdict(")
    i_lint = src.index("_stop = kg.hit(_codeloop_lint_new_step(")
    check("S6 新增告警那一步本體仍是 _lint_new_verdict", "lv = _lint_new_verdict(" in Path(GRAPHCTL).read_text(encoding="utf-8"), "")
    # 收集模式起所有回傳都經 _fin;2026-11-06 起同一行也是「只跑兩道」(code-loop pass 記通過前)判完的出口
    i_tier = src.index('if tier != "high" or mech_only:')
    check("S6 排在表態之後", i_lint > i_disp, f"{i_disp} {i_lint}")
    check("S6 排在風險分級早退之前(低風險也要跑)", i_lint < i_tier, f"{i_lint} {i_tier}")
    check("S6 擋下時有自己的理由種類", '"reason_kind": "lint_new"' in Path(GRAPHCTL).read_text(encoding="utf-8"), "")


def t_lint_autopass_counted():
    """[S14] 自動放行要被數出來——沒有人數,「有記帳」就是空頭支票。"""
    import json as _j
    import time as _time
    m = _lng_module()
    root = Path(tempfile.mkdtemp(prefix="gctl-lnga-"))
    (root / "docs").mkdir(parents=True, exist_ok=True)
    now = _time.strftime("%Y-%m-%dT%H:%M:%S+08:00")
    lines = [
        _j.dumps({"ts": now, "gate": "lint-new", "kind": "fail-open", "hard": False}),
        _j.dumps({"ts": now, "gate": "lint-new", "kind": "waived", "hard": False}),      # 不是自動放行
        _j.dumps({"ts": now, "gate": "code-loop", "kind": "fail-open", "hard": False}),  # 別的閘
        _j.dumps({"ts": "2020-01-01T00:00:00+08:00", "gate": "lint-new", "kind": "fail-open"}),  # 太久以前
    ]
    (root / "docs" / ".governance-log.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    check("S14 只數這道閘最近的自動放行", m._lint_new_autopass_count(root) == 1, str(m._lint_new_autopass_count(root)))
    check("S14 沒有帳就回 0,不拋例外", m._lint_new_autopass_count(Path(tempfile.mkdtemp())) == 0, "")


def t_lint_gov_gate_name():
    """[S9] 閘名要登記——沒登記的閘名,記帳那支會拒寫,「有記帳」整句話就是假的。"""
    m = _lng_module()
    check("閘名 lint-new 有登記", "lint-new" in m._KNOWN_GATES, str(m._KNOWN_GATES[-3:]))
    check("程式裡用的是同一個名字", m._LINT_NEW_GATE_NAME == "lint-new", m._LINT_NEW_GATE_NAME)


# ── 社群規則第二批:依賴層 / 產線 / 閉環(2026-09-13)──────────────────────────


def t_lint_deps_layer():
    """依賴宣告檔走自己那條路:它們在既有的「要不要掃」過濾裡會被當成非程式碼丟掉。"""
    m = _lng_module()
    # 認得的檔名(含 .NET 那種靠副檔名的)
    for f in ("package.json", "requirements.txt", "go.mod", "Cargo.lock", "Gemfile.lock",
              "pom.xml", "app/My.csproj", "poetry.lock"):
        check(f"依賴宣告檔認得 {f}", m._is_dep_manifest(f) is True, f)
    for f in ("app.py", "src/main.kt", "README.md", "data.json"):
        check(f"一般檔不算依賴宣告檔 {f}", m._is_dep_manifest(f) is False, f)

    # ★r1 兩席獨立抓到★:第三方或產生出來的目錄裡的宣告檔不算「這個專案的依賴改動」
    for f in ("node_modules/foo/package.json", "vendor/bundle/Gemfile.lock",
              "third_party/pkg/pom.xml", "Pods/X/Podfile.lock", "build/package.json"):
        check(f"第三方目錄裡的宣告檔不算 {f}", m._is_dep_manifest(f) is False, f)
    # ★r1 通才席抓到的漏★:AI 捏造版本號改的是宣告檔本身,不是自動產生的鎖檔
    for f in ("Package.swift", "Podfile", "mix.exs"):
        check(f"人/AI 真正會改的宣告檔也要認得 {f}", m._is_dep_manifest(f) is True, f)

    # ★這是這條路存在的理由★:這幾種副檔名被既有過濾擋掉,不另外走就永遠掃不到
    for f in ("package.json", "requirements.txt", "Cargo.lock"):
        check(f"{f} 確實被既有的程式碼過濾擋掉", m._stack_changed_ok(f) is False, f)

    root, git = _lng_repo("gctl-lngdep-")
    helper = Path(tempfile.mkdtemp(prefix="gctl-lngdep-h-"))
    cmd = _lng_fake_linter(helper, "d.py", [["BAD-DEP", "VULN", "這個版本有已知漏洞"]])
    import json as _j
    (root / ".lumos").mkdir(parents=True, exist_ok=True)
    # ★依賴層走自己的宣告檔★:lint.json 那個檔的每個頂層鍵都被當成副檔名嚴格驗證,塞保留鍵進去=兩種語意混一起
    (root / ".lumos" / "lint-deps.json").write_text(_j.dumps({"cmds": [cmd]}), encoding="utf-8")
    (root / "package.json").write_text('{"dependencies": {"ok": "1"}}\n', encoding="utf-8")
    git("add", "-A"); git("commit", "-m", "base")
    base = git("rev-parse", "HEAD").stdout.strip()
    (root / "package.json").write_text('{"dependencies": {"ok": "1", "BAD-DEP": "0.0.1"}}\n', encoding="utf-8")
    git("add", "-A"); git("commit", "-m", "加依賴")
    v = m._lint_new_verdict(root, f"{base}..HEAD")
    check("依賴層:改依賴宣告檔會被擋", v["blocked"] is True and len(v["new"]) == 1, str(v))
    check("依賴層:抓到的是那支宣告檔", v["new"] and v["new"][0]["file"] == "package.json", str(v["new"]))


def t_lint_cmd_targets():
    """每條命令只拿自己那個棧的檔——不分的話 Python 的檢查器會收到 Kotlin 檔。"""
    m = _lng_module()
    code = [("a.py", "a.py"), ("b.py", "b.py"), ("c.kt", "c.kt")]
    deps = [("package.json", "package.json")]
    cfg = {"py": ["PY {LINT_FILES}"], "kt": ["KT {LINT_FILES}"]}
    dep_cmds = ["DEP {LINT_FILES}"]
    got = dict((c, tuple(f)) for c, f in m._lint_new_cmd_targets(code, deps, cfg, dep_cmds))
    check("py 命令只拿 .py", got.get("PY {LINT_FILES}") == ("a.py", "b.py"), str(got))
    check("kt 命令只拿 .kt", got.get("KT {LINT_FILES}") == ("c.kt",), str(got))
    check("依賴命令只拿依賴宣告檔", got.get("DEP {LINT_FILES}") == ("package.json",), str(got))
    # 沒有依賴宣告檔改動時,依賴命令不出現(不要為了沒改的東西白跑一趟)
    got2 = dict((c, tuple(f)) for c, f in m._lint_new_cmd_targets(code, [], cfg, dep_cmds))
    check("沒改依賴宣告檔就不跑依賴命令", "DEP {LINT_FILES}" not in got2, str(got2))


def _lng_rule_repo(fire=True):
    """建一個帶自寫規則的臨時 repo;fire=False 時樣本故意不會被規則抓到。"""
    import json as _j
    import sys as _s
    root = Path(tempfile.mkdtemp(prefix="gctl-lngrule-"))
    import subprocess as sp
    sp.run(["git", "init"], cwd=root, capture_output=True)
    rules = root / ".lumos" / "rules"
    (rules / "samples").mkdir(parents=True, exist_ok=True)
    (rules / "r.yml").write_text("rules:\n  - id: no-bad\n    message: x\n", encoding="utf-8")
    (rules / "samples" / "no-bad.txt").write_text("BAD\n" if fire else "fine\n", encoding="utf-8")
    # 假規則引擎:看到 BAD 就報 no-bad
    helper = Path(tempfile.mkdtemp(prefix="gctl-lngrule-h-"))
    script = helper / "eng.py"
    script.write_text(
        "import sys, json\n"
        "out = sys.argv[1]\n"
        "res = []\n"
        "for t in sys.argv[2:]:\n"
        "    for i, ln in enumerate(open(t, encoding='utf-8').read().splitlines(), 1):\n"
        "        if 'BAD' in ln:\n"
        "            res.append({'ruleId': 'no-bad', 'message': {'text': 'x'}, 'locations': [\n"
        "                {'physicalLocation': {'artifactLocation': {'uri': t},\n"
        "                 'region': {'startLine': i, 'endLine': i}}}]})\n"
        "json.dump({'version': '2.1.0', 'runs': [{'tool': {'driver': {'name': 'Fake'}}, 'results': res}]}, open(out, 'w'))\n",
        encoding="utf-8")
    (rules / "index.json").write_text(_j.dumps({
        "cmd": f"{_s.executable} {script} {{LINT_SARIF_OUT}} {{LINT_FILES}}",
        "rules": {"no-bad": "samples/no-bad.txt"}}), encoding="utf-8")
    return root


def t_rule_check():
    """[產線] 每條自寫規則都要有一個會讓它翻紅的樣本——規則寫了不等於它抓得到東西。"""
    import io
    import contextlib
    m = _lng_module()
    good = _lng_rule_repo(fire=True)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = m.cmd_rule_check(repo=str(good))
    check("產線:樣本真的翻紅→過", rc == 0 and "每條都有樣本" in buf.getvalue(), f"rc={rc} {buf.getvalue()[:120]}")

    bad = _lng_rule_repo(fire=False)
    buf2 = io.StringIO()
    with contextlib.redirect_stdout(buf2):
        rc2 = m.cmd_rule_check(repo=str(bad))
    check("產線:樣本不翻紅→擋", rc2 == 1 and "這條規則是死的" in buf2.getvalue(), f"rc={rc2} {buf2.getvalue()[:160]}")

    # 規則檔宣告了、索引沒登記樣本 → 也要擋(索引漏列=那條永遠沒樣本也沒人發現)
    extra = _lng_rule_repo(fire=True)
    (extra / ".lumos" / "rules" / "r2.yml").write_text("rules:\n  - id: no-other\n    message: y\n", encoding="utf-8")
    buf3 = io.StringIO()
    with contextlib.redirect_stdout(buf3):
        rc3 = m.cmd_rule_check(repo=str(extra))
    check("產線:規則沒登記樣本→擋", rc3 == 1 and "索引沒登記樣本" in buf3.getvalue(), f"rc={rc3} {buf3.getvalue()[:160]}")

    # 掃規則檔抓 id:兩種寫法都要認得
    ids = m._rules_declared_ids(extra)
    check("產線:掃得出規則檔宣告的 id", set(ids) == {"no-bad", "no-other"}, str(sorted(ids)))


def t_rule_gap():
    """[閉環] 逃逸帳標了「本來哪條規則該抓」但規則還沒寫的,要列成待辦。"""
    import io
    import contextlib
    import json as _j
    m = _lng_module()
    root = _lng_rule_repo(fire=True)          # 已經有 no-bad 這條規則
    (root / "docs").mkdir(parents=True, exist_ok=True)
    lines = [
        _j.dumps({"ts": "2026-09-13T01:00:00+08:00", "loop": "x", "desc": "沒逾時", "rule": "no-timeout"}),
        _j.dumps({"ts": "2026-09-13T01:01:00+08:00", "loop": "x", "desc": "又沒逾時", "rule": "no-timeout"}),
        _j.dumps({"ts": "2026-09-13T01:02:00+08:00", "loop": "x", "desc": "這條已經有規則", "rule": "no-bad"}),
        _j.dumps({"ts": "2026-09-13T01:03:00+08:00", "loop": "x", "desc": "沒標規則"}),
    ]
    (root / "docs" / ".escape-log.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = m.cmd_rule_gap(repo=str(root), as_json=True)
    out = _j.loads(buf.getvalue())
    check("閉環:漏過兩次又沒規則的被列出來", out["missing"].get("no-timeout", {}).get("n") == 2, str(out))
    check("閉環:已經寫成規則的不列", "no-bad" not in out["missing"] and "no-bad" in out["covered"], str(out))
    check("閉環:沒標規則的另外數", out["unlabeled"] == 1, str(out))


def t_escape_rule_field():
    """[閉環] 逃逸帳要收得下「本來哪條規則該抓」這個欄位。"""
    m = _lng_module()
    src = Path(GRAPHCTL).read_text(encoding="utf-8")
    check("escape 有 --rule 旗標", '"--rule", dest="esc_rule"' in src, "")
    check("記錄真的會寫這個欄位", 'rec["rule"] = rule.strip()' in src, "")
    check("分派有把旗標傳進去", "rule=args.esc_rule" in src, "")


def t_lint_cmd_targets_applied():
    """★守消費端★:判定真的只把該給的檔傳給每條命令。
    只驗配對函式不夠——把判定裡取檔那一行改回「全部都給」,配對函式的測試照樣綠(實測過)。"""
    import json as _j
    import sys as _s
    m = _lng_module()
    root, git = _lng_repo("gctl-lngct-")
    helper = Path(tempfile.mkdtemp(prefix="gctl-lngct-h-"))
    # 假檢查工具:把自己收到的檔名寫進一個記錄檔,這樣測試看得到「誰拿到了什麼」
    rec = helper / "got.txt"
    script = helper / "rec.py"
    script.write_text(
        "import sys, json, os\n"
        "tag = sys.argv[1]\n"
        "out = sys.argv[2]\n"
        f"open({str(rec)!r}, 'a', encoding='utf-8').write(tag + ':' + ','.join(sorted(os.path.basename(t) for t in sys.argv[3:])) + chr(10))\n"
        "json.dump({'version': '2.1.0', 'runs': [{'tool': {'driver': {'name': 'Fake'}}, 'results': []}]}, open(out, 'w'))\n",
        encoding="utf-8")
    py_cmd = f"{_s.executable} {script} PY {{LINT_SARIF_OUT}} {{LINT_FILES}}"
    kt_cmd = f"{_s.executable} {script} KT {{LINT_SARIF_OUT}} {{LINT_FILES}}"
    (root / ".lumos").mkdir(parents=True, exist_ok=True)
    (root / ".lumos" / "lint.json").write_text(_j.dumps({"py": [py_cmd], "kt": [kt_cmd]}), encoding="utf-8")
    (root / "a.py").write_text("a = 1\n", encoding="utf-8")
    (root / "b.kt").write_text("val b = 1\n", encoding="utf-8")
    git("add", "-A"); git("commit", "-m", "base")
    base = git("rev-parse", "HEAD").stdout.strip()
    (root / "a.py").write_text("a = 2\n", encoding="utf-8")
    (root / "b.kt").write_text("val b = 2\n", encoding="utf-8")
    git("add", "-A"); git("commit", "-m", "two")
    m._lint_new_verdict(root, f"{base}..HEAD")
    got = rec.read_text(encoding="utf-8") if rec.exists() else ""
    py_lines = [l for l in got.splitlines() if l.startswith("PY:")]
    kt_lines = [l for l in got.splitlines() if l.startswith("KT:")]
    check("消費端:Python 的命令只收到 .py", py_lines and all(l == "PY:a.py" for l in py_lines), got)
    check("消費端:Kotlin 的命令只收到 .kt", kt_lines and all(l == "KT:b.kt" for l in kt_lines), got)


def t_rule_id_scanning():
    """[r1 折入] 規則 id 掃描:JSON 要真解析、YAML 只認最淺那層、巢狀 metadata 的 id 不算規則。"""
    import json as _j
    m = _lng_module()
    # ★JSON:id 不是最後一個欄位(有尾隨逗號)、以及壓成一行★——原本的行級正則兩種都抓不到
    pretty = _j.dumps({"rules": [{"id": "no-bad", "message": "x", "languages": ["python"]}]}, indent=2)
    oneline = _j.dumps({"rules": [{"id": "no-bad", "message": "x", "languages": ["python"]}]})
    check("JSON 縮排寫法抓得到 id", m._rules_ids_from_json(_j.loads(pretty)) == ["no-bad"], pretty[:60])
    check("JSON 壓成一行也抓得到", m._rules_ids_from_json(_j.loads(oneline)) == ["no-bad"], oneline[:60])
    # ★巢狀 metadata 底下的 id 不是規則 id★——算進去會讓合法的規則檔被判「缺樣本」
    # ★樣本要選「真的會誤判」的形狀★:metadata 裡如果也帶了 severity 這種辨識欄位,
    # 光靠「這一層長得像規則嗎」擋不住,非得明文跳過 metadata 不可(翻紅驗證實測:樣本挑錯的話,
    # 把跳過那行拿掉測試照樣綠,等於這條接線沒被守到)
    nested = _j.loads(_j.dumps({"rules": [{"id": "real", "message": "x",
                                           "metadata": {"id": "CWE-79", "severity": "high",
                                                        "message": "外部編號不是規則 id"}}]}))
    check("JSON:metadata 裡的 id 不算(即使它長得像規則)", m._rules_ids_from_json(nested) == ["real"], str(nested))
    # YAML:只認縮排最淺的那一層
    y = ("rules:\n"
         "  - id: real-rule\n"
         "    message: x\n"
         "    metadata:\n"
         "      id: CWE-79\n")
    check("YAML:只認最淺那層的 id", m._rules_ids_from_yaml_text(y) == ["real-rule"], repr(y))
    check("YAML:沒有 id 就回空", m._rules_ids_from_yaml_text("rules: []\n") == [], "")


def t_rule_hit_matching():
    """[r1 折入] 「這條規則有沒有被樣本抓到」的比對:不能用任意字尾,不然不相干的規則會讓它假通過。"""
    import io
    import contextlib
    import json as _j
    import sys as _s
    m = _lng_module()
    root = Path(tempfile.mkdtemp(prefix="gctl-lnghit-"))
    rules = root / ".lumos" / "rules"
    (rules / "samples").mkdir(parents=True, exist_ok=True)
    (rules / "r.yml").write_text("rules:\n  - id: no-bad\n    message: x\n", encoding="utf-8")
    (rules / "samples" / "no-bad.txt").write_text("anything\n", encoding="utf-8")
    helper = Path(tempfile.mkdtemp(prefix="gctl-lnghit-h-"))
    script = helper / "eng.py"
    # 這個假引擎只會吐「字尾剛好相同、但其實不相干」的規則 id
    script.write_text(
        "import sys, json\n"
        "out = sys.argv[1]\n"
        "res = [{'ruleId': 'xyz-no-bad', 'message': {'text': 'x'}, 'locations': [\n"
        "    {'physicalLocation': {'artifactLocation': {'uri': sys.argv[2]},\n"
        "     'region': {'startLine': 1, 'endLine': 1}}}]}]\n"
        "json.dump({'version': '2.1.0', 'runs': [{'tool': {'driver': {'name': 'F'}}, 'results': res}]}, open(out, 'w'))\n",
        encoding="utf-8")
    (rules / "index.json").write_text(_j.dumps({
        "cmd": f"{_s.executable} {script} {{LINT_SARIF_OUT}} {{LINT_FILES}}",
        "rules": {"no-bad": "samples/no-bad.txt"}}), encoding="utf-8")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = m.cmd_rule_check(repo=str(root))
    check("不相干但字尾相同的規則不算命中", rc == 1 and "這條規則是死的" in buf.getvalue(),
          f"rc={rc} {buf.getvalue()[:160]}")

    # 反面:工具在前面加命名空間(semgrep 的 a.b.c.<id>)要算命中
    script2 = helper / "eng2.py"
    script2.write_text(
        "import sys, json\n"
        "out = sys.argv[1]\n"
        "res = [{'ruleId': 'python.lang.security.no-bad', 'message': {'text': 'x'}, 'locations': [\n"
        "    {'physicalLocation': {'artifactLocation': {'uri': sys.argv[2]},\n"
        "     'region': {'startLine': 1, 'endLine': 1}}}]}]\n"
        "json.dump({'version': '2.1.0', 'runs': [{'tool': {'driver': {'name': 'F'}}, 'results': res}]}, open(out, 'w'))\n",
        encoding="utf-8")
    (rules / "index.json").write_text(_j.dumps({
        "cmd": f"{_s.executable} {script2} {{LINT_SARIF_OUT}} {{LINT_FILES}}",
        "rules": {"no-bad": "samples/no-bad.txt"}}), encoding="utf-8")
    buf2 = io.StringIO()
    with contextlib.redirect_stdout(buf2):
        rc2 = m.cmd_rule_check(repo=str(root))
    check("帶命名空間前綴的同一條規則算命中", rc2 == 0, f"rc={rc2} {buf2.getvalue()[:160]}")


def t_rule_gap_robust():
    """[r1 折入] rule-gap 遇到壞資料要優雅降級,不要整支崩;索引讀不了要講出來。"""
    import io
    import contextlib
    import json as _j
    m = _lng_module()
    root = _lng_rule_repo(fire=True)
    (root / "docs").mkdir(parents=True, exist_ok=True)
    lines = [
        _j.dumps({"ts": "2026-09-13T01:00:00+08:00", "loop": "x", "desc": "a", "rule": {"不是": "字串"}}),
        _j.dumps({"ts": "2026-09-13T01:01:00+08:00", "loop": "x", "desc": "b", "rule": "no-timeout"}),
        "壞掉的一行不是 JSON",
    ]
    (root / "docs" / ".escape-log.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = m.cmd_rule_gap(repo=str(root), as_json=True)
    out = _j.loads(buf.getvalue())
    check("非字串的 rule 欄位不會讓它崩,算成沒標", rc == 0 and out["unlabeled"] == 1, buf.getvalue()[:120])
    check("壞掉的那一行跳過,好的照算", out["missing"].get("no-timeout", {}).get("n") == 1, str(out))


def t_lint_shebang_ext():
    """★沒有副檔名的檔要看第一行★——工具鏈自己的主程式就是這種檔(python3 但沒有 .py)。
    2026-09-13 真的裝了 linter 實跑才撞到:它過得了「要不要掃」那一關,
    但照副檔名對宣告的話任何宣告都對不上它,這個專案最重要的那支檔對整道閘是隱形的。"""
    import json as _j
    import sys as _s
    m = _lng_module()
    root, git = _lng_repo("gctl-lngsb-")
    (root / "tool").write_text("#!/usr/bin/env python3\nBAD = 1\n", encoding="utf-8")
    (root / "plain").write_text("just text, no shebang\n", encoding="utf-8")
    (root / "app.py").write_text("x = 1\n", encoding="utf-8")
    git("add", "-A"); git("commit", "-m", "base")
    head = git("rev-parse", "HEAD").stdout.strip()
    check("有副檔名的照舊", m._lint_file_ext("app.py", root, head) == "py", "")
    check("沒副檔名但有 python shebang → 當 py", m._lint_file_ext("tool", root, head) == "py", "")
    check("沒副檔名也沒 shebang → 不硬猜", m._lint_file_ext("plain", root, head) == "", "")
    check("bash shebang → 當 sh", m._lint_file_ext("x", None, None) == "", "沒有 repo 也不該炸")

    # 接線:沒有副檔名的檔真的會被派給對應的命令
    helper = Path(tempfile.mkdtemp(prefix="gctl-lngsb-h-"))
    cmd = _lng_fake_linter(helper, "s.py", [["BAD", "R", "x"]])
    (root / ".lumos").mkdir(parents=True, exist_ok=True)
    (root / ".lumos" / "lint.json").write_text(_j.dumps({"py": [cmd]}), encoding="utf-8")
    base = head
    (root / "tool").write_text("#!/usr/bin/env python3\nBAD = 1\nBAD = 2\n", encoding="utf-8")
    git("add", "-A"); git("commit", "-m", "two")
    v = m._lint_new_verdict(root, f"{base}..HEAD")
    check("沒副檔名的檔真的被掃到了", v["blocked"] is True and any(c["file"] == "tool" for c in v["new"]),
          str(v["new"])[:200])


def t_lint_snapshot_support():
    """★工具要跑得起來,光有被掃的檔不夠★(2026-09-13 真專案實測撞到):
    eslint 的設定在子目錄、外掛要 node_modules,快照裡只有改動檔的話它直接拒跑。
    所以快照要補:祖先目錄的設定檔(取現在版,兩邊同一份規則)+依賴目錄的連結。"""
    m = _lng_module()
    root, git = _lng_repo("gctl-lngsup-")
    (root / "client" / "src").mkdir(parents=True, exist_ok=True)
    (root / "client" / "src" / "a.js").write_text("var x = 1\n", encoding="utf-8")
    (root / "client" / "eslint.config.mjs").write_text("export default []\n", encoding="utf-8")
    (root / "client" / "package.json").write_text('{"name":"c"}\n', encoding="utf-8")
    (root / "pyproject.toml").write_text("[tool.ruff]\n", encoding="utf-8")
    git("add", "-A"); git("commit", "-m", "base")
    head = git("rev-parse", "HEAD").stdout.strip()
    # 依賴目錄不進版控,用真的目錄
    (root / "client" / "node_modules" / "pkg").mkdir(parents=True, exist_ok=True)

    dest = Path(tempfile.mkdtemp(prefix="gctl-lngsup-d-"))
    m._lint_new_support(root, head, ["client/src/a.js"], dest)
    check("子目錄的設定檔有被補進去", (dest / "client" / "eslint.config.mjs").is_file(),
          str(sorted(x.name for x in (dest / "client").glob("*")) if (dest / "client").is_dir() else []))
    check("同一層的 package.json 也補", (dest / "client" / "package.json").is_file(), "")
    check("專案根的設定檔也補", (dest / "pyproject.toml").is_file(), "")
    check("依賴目錄用連結指回真的專案", (dest / "client" / "node_modules").is_symlink(), "")
    # 被掃的檔本身不該被這一步蓋掉(它是 extract 放進去的)
    check("不會把原始碼一起搬進來", not (dest / "client" / "src" / "a.js").exists(), "")


def t_lint_config_from_head_only():
    """設定檔一律取現在版——基準版那次用舊設定的話,比出來的差集沒有意義(同一份規則比兩次)。"""
    m = _lng_module()
    root, git = _lng_repo("gctl-lngcfg-")
    (root / "app.py").write_text("x = 1\n", encoding="utf-8")
    (root / "ruff.toml").write_text("OLD\n", encoding="utf-8")
    git("add", "-A"); git("commit", "-m", "base")
    base = git("rev-parse", "HEAD").stdout.strip()
    (root / "ruff.toml").write_text("NEW\n", encoding="utf-8")
    git("add", "-A"); git("commit", "-m", "改設定")
    head = git("rev-parse", "HEAD").stdout.strip()
    d_base = Path(tempfile.mkdtemp(prefix="gctl-lngcfg-b-"))
    # 呼叫端固定傳 head_ref,所以基準版那邊也會拿到新設定
    m._lint_new_support(root, head, ["app.py"], d_base)
    got = (d_base / "ruff.toml").read_text(encoding="utf-8").strip()
    check("基準版快照拿到的是現在版的設定", got == "NEW", got)


def t_lint_snapshot_support_applied():
    """★守消費端★:判定真的會把設定檔補進快照。
    只測那支輔助函式不夠——把判定裡呼叫它那兩行拿掉,輔助函式的測試照樣綠(實測過,同一型假守衛第三次)。"""
    import json as _j
    import sys as _s
    m = _lng_module()
    root, git = _lng_repo("gctl-lngsa-")
    helper = Path(tempfile.mkdtemp(prefix="gctl-lngsa-h-"))
    # 假檢查工具:★要在被掃檔案的同一層找到設定檔才肯跑★(仿 eslint 找不到設定就拒跑)
    script = helper / "needcfg.py"
    script.write_text(
        "import sys, json, os\n"
        "out = sys.argv[1]\n"
        "targets = sys.argv[2:]\n"
        "for t in targets:\n"
        "    if not os.path.isfile(os.path.join(os.path.dirname(t), 'tool.config.js')):\n"
        "        sys.exit(3)            # 找不到設定:直接拒跑,連 SARIF 都不吐\n"
        "res = [{'ruleId': 'NEEDCFG', 'message': {'text': 'x'}, 'locations': [\n"
        "    {'physicalLocation': {'artifactLocation': {'uri': t},\n"
        "     'region': {'startLine': 1, 'endLine': 1}}}]} for t in targets\n"
        "       if 'BAD' in open(t, encoding='utf-8').read()]\n"
        "json.dump({'version': '2.1.0', 'runs': [{'tool': {'driver': {'name': 'F'}}, 'results': res}]}, open(out, 'w'))\n",
        encoding="utf-8")
    (root / ".lumos").mkdir(parents=True, exist_ok=True)
    (root / ".lumos" / "lint.json").write_text(_j.dumps({
        "py": [f"{_s.executable} {script} {{LINT_SARIF_OUT}} {{LINT_FILES}}"]}), encoding="utf-8")
    (root / "app.py").write_text("x = 1\n", encoding="utf-8")
    (root / "tool.config.js").write_text("// 設定\n", encoding="utf-8")
    git("add", "-A"); git("commit", "-m", "base")
    base = git("rev-parse", "HEAD").stdout.strip()
    (root / "app.py").write_text("x = 1\nBAD = 2\n", encoding="utf-8")
    git("add", "-A"); git("commit", "-m", "two")
    v = m._lint_new_verdict(root, f"{base}..HEAD")
    check("設定檔有被補進快照,工具才跑得起來", v["blocked"] is True and len(v["new"]) == 1,
          f"status={v['status']} reason={v['reason'][:60]} undone={v['undone']}")


def _mk_mw_fixture(query="斑馬 條紋 計數", contaminate=False, extra=0):
    """見下方 _mk_mw_fixture_body;extra 會多建幾篇只含單一詞的筆記,
    讓「逐詞前三」與「全詞同篇」兩個來源撈得到不同的東西(r1 測試品質席:
    三來源聯集原本零覆蓋——把來源二三清空,四支測試照樣全綠)。"""
    return _mk_mw_fixture_body(query, contaminate, extra)


def _mk_mw_fixture_body(query="斑馬 條紋 計數", contaminate=False, extra=0):
    """多詞評測的小夾具:一個 vault + 一份題庫。回 (vault, poolfile)。

    contaminate=True 時把查詢字面寫進其中一篇筆記——重現「題目被寫進語料」那個坑。"""
    import json as _json
    root = Path(tempfile.mkdtemp(prefix="gctl-mw-"))
    vault = root / "kg"
    (vault / "Systems").mkdir(parents=True)
    (vault / "Systems" / "A.md").write_text(
        "---\ntype: system\nstatus: done\n---\n# A\n斑馬 很多。條紋 很密。計數 很難。\n",
        encoding="utf-8")
    (vault / "Systems" / "B.md").write_text(
        "---\ntype: system\nstatus: done\n---\n# B\n斑馬 出沒。條紋 淺。\n", encoding="utf-8")
    (vault / "Systems" / "C.md").write_text(
        "---\ntype: system\nstatus: done\n---\n# C\n計數 方法。條紋 分析。斑馬 生態。\n",
        encoding="utf-8")
    # 只含單一詞的筆記:全詞同篇那個來源永遠撈不到它們,逐詞那個來源撈得到
    for i in range(extra):
        w = query.split()[i % len(query.split())]
        (vault / "Systems" / f"only{i}.md").write_text(
            "---\ntype: system\nstatus: done\n---\n# only%d\n" % i
            + (w + " ") * (12 + i) + "\n", encoding="utf-8")
    if contaminate:
        f = vault / "Systems" / "D.md"
        f.write_text("---\ntype: system\nstatus: done\n---\n# D\n這篇提到 " + query + " 這串。\n",
                     encoding="utf-8")
    poolfile = root / "pool.json"
    poolfile.write_text(_json.dumps({"M01": {"query": query, "pool": []}}, ensure_ascii=False),
                        encoding="utf-8")
    return vault, poolfile


def t_mw_queries_absent_from_vault():
    """★真守衛★:多詞題庫裡每一題的查詢,都不准逐字出現在圖譜任何一篇筆記裡。

    出身(Issues/評測題目寫進圖譜就毀掉那一題):圖譜本身就是這套評測的語料。
    查詢字串一旦逐字寫進筆記,「整串當片語查」那一臂就有命中,「拆詞各查」那一臂
    便不會啟動(它只在整串全庫零命中時觸發),於是兩臂量出一模一樣的數字,
    ★而且不會有任何錯誤訊息★。2026-09-15 查出十題裡三題已被污染,其中兩題是
    被這套評測自己的設計文件寫進去的——沒人是故意的,寫的人只是把題目記下來。

    所以這條不能靠紀律,要靠這支測試:題庫一改、筆記一寫,都會在這裡翻紅。

    翻紅釘:把任一題的查詢原樣貼進任一篇筆記 → 本條翻紅並印出是哪一篇。"""
    _need_src("governance/eval/multiword/mw-pool.json", "docs/lumos-toolchain-knowledge")
    import json as _json
    repo = Path(GRAPHCTL).resolve().parent.parent
    pool = _json.loads((repo / "governance" / "eval" / "multiword" / "mw-pool.json")
                       .read_text(encoding="utf-8"))
    vault = repo / "docs" / "lumos-toolchain-knowledge"
    docs = {}
    for f in vault.rglob("*.md"):
        try:
            docs[str(f.relative_to(vault))] = f.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
    check("題庫讀得到而且不是空的", len(pool) > 0, f"題數={len(pool)}")
    check("圖譜讀得到而且不是空的", len(docs) > 20, f"篇數={len(docs)}")
    dirty = []
    for cid in sorted(pool):
        q = pool[cid]["query"]
        hits = sorted(n for n, txt in docs.items() if q in txt)
        if hits:
            dirty.append(f"{cid}「{q}」出現在 {', '.join(hits[:3])}")
    check("★沒有任何一題的查詢逐字出現在圖譜裡★"
          "(出現了就代表那一題的兩臂會量出一樣的數字、測不到東西)",
          not dirty, "；".join(dirty))
    print("  ✓ t_mw_queries_absent_from_vault")


def t_mw_rebuild_pool_refuses_contamination():
    """重組候選池時碰到被污染的題要擋下來,不是照組。

    照組會產出一份「看起來正常、其實那題已經廢了」的池,而標註要花的是人的時間——
    等標完才發現白標,成本比擋下來高得多。

    翻紅釘:把 main() 裡「重組時不接受污染」那個 return 2 拿掉 → 第 3、4 條翻紅。"""
    _need_src("governance/eval/retrieval_eval_multiword.py")
    repo = Path(GRAPHCTL).resolve().parent.parent
    script = repo / "governance" / "eval" / "retrieval_eval_multiword.py"
    q = "斑馬 條紋 計數"

    vault, poolfile = _mk_mw_fixture(q, contaminate=False)
    out = Path(vault).parent / "pool-new.json"
    r = subprocess.run([sys.executable, str(script), "--pool", str(poolfile),
                        "--vault", str(vault), "--rebuild-pool", str(out)],
                       capture_output=True, text=True)
    check("乾淨的題庫組得起來", r.returncode == 0, f"rc={r.returncode}\n{r.stderr[-400:]}")
    check("組出來的檔真的有寫出去", out.exists(), str(out))

    vault2, poolfile2 = _mk_mw_fixture(q, contaminate=True)
    out2 = Path(vault2).parent / "pool-new.json"
    r2 = subprocess.run([sys.executable, str(script), "--pool", str(poolfile2),
                         "--vault", str(vault2), "--rebuild-pool", str(out2)],
                        capture_output=True, text=True)
    check("★查詢被寫進語料時,重組要擋下來(rc2)★", r2.returncode == 2,
          f"rc={r2.returncode}\n{r2.stdout[-300:]}\n{r2.stderr[-400:]}")
    check("★擋下來時要講出是哪一篇筆記污染的★,不然人不知道去改哪裡",
          "D.md" in r2.stderr, r2.stderr[-500:])
    check("擋下來就不准留下半份池檔", not out2.exists(), str(out2))
    print("  ✓ t_mw_rebuild_pool_refuses_contamination")


def t_mw_labels_accept_both_shapes():
    """標註檔兩種格式都要吃,而且吃出同一份結果(Issues/多詞評測吃錯標註檔直接拋例外)。

    同一個目錄裡兩份標註檔檔名只差一個字:一份扁平(節點→分數),一份含各評審意見
    (節點→{最終分, 各席分})。原本只吃扁平那份,餵另一份會拿字典去跟數字比大小、
    直接拋型別錯誤,而訊息完全沒提到是檔案拿錯。

    翻紅釘:把 load_labels 裡取最終分那一段拿掉 → 第 2 條翻紅(拋例外)。"""
    _need_src("governance/eval/retrieval_eval_multiword.py")
    import json as _json
    import importlib.util as _ilu
    repo = Path(GRAPHCTL).resolve().parent.parent
    spec = _ilu.spec_from_file_location(
        "_mw", repo / "governance" / "eval" / "retrieval_eval_multiword.py")
    mod = _ilu.module_from_spec(spec)
    spec.loader.exec_module(mod)
    root = Path(tempfile.mkdtemp(prefix="gctl-mwlab-"))
    flat = root / "flat.json"
    nested = root / "nested.json"
    flat.write_text(_json.dumps({"M01": {"Systems/A.md": 2, "Systems/B.md": 0}},
                                ensure_ascii=False), encoding="utf-8")
    nested.write_text(_json.dumps({"M01": {"Systems/A.md": {"final": 2, "claude": 2, "codex": 1},
                                           "Systems/B.md": {"final": 0, "claude": 0, "codex": 0}}},
                                  ensure_ascii=False), encoding="utf-8")
    a = mod.load_labels(str(flat))
    check("扁平格式讀得出來", a == {"M01": {"Systems/A.md": 2, "Systems/B.md": 0}}, repr(a))
    b = mod.load_labels(str(nested))
    check("★含各評審意見的格式也讀得出來,而且結果跟扁平一樣★", a == b, f"{a!r} vs {b!r}")
    # 未裁決的那種要當「沒標」,不能當 0 分——0 分是「判過,不相干」,兩者不同
    und = root / "und.json"
    und.write_text(_json.dumps({"M01": {"Systems/A.md": {"final": None, "claude": 1}}},
                               ensure_ascii=False), encoding="utf-8")
    c = mod.load_labels(str(und))
    check("★還沒裁決的不進標註★(當 0 分會讓沒判過的看起來像判過不相干)",
          c == {"M01": {}}, repr(c))
    # 合併與寫回沿用既有的標註工具,它產出的是「題庫外殼」那種形狀
    wrap = root / "wrap.json"
    wrap.write_text(_json.dumps({"search": [], "edit": [],
                                 "labels": {"M01": {"Systems/A.md": {"final": 2}}}},
                                ensure_ascii=False), encoding="utf-8")
    # ★用 try 包住★:讀不懂時那支是直接結束整個程式(SystemExit),不包的話
    # 這條一紅就會把整輪測試拖死,而不是乾淨地報一條紅(2026-09-15 翻紅釘時實測到)
    try:
        d = mod.load_labels(str(wrap))
    except SystemExit as e:
        d = f"讀不懂而直接結束:{e}"
    check("★題庫外殼那種形狀也讀得出來★(不然沿用既有寫回工具的產出會讀不進來)",
          d == {"M01": {"Systems/A.md": 2}}, repr(d))
    print("  ✓ t_mw_labels_accept_both_shapes")


def t_mw_pool_order_is_not_rank():
    """候選池的順序要打散,而且同一份輸入每次都一樣。

    池若照名次排,標註的人會先看到「系統認為最相關的」——標出來的答案就不再獨立於
    被它驗證的那套排序(跟 [S8] 同一條錨定路徑,那條在另一支腳本上已經修過)。
    可重現則是為了回溯:標註結果要對得回當初看的是哪一份順序。

    翻紅釘:把 rebuild_pool 裡的 shuffle 拿掉 → 第 2 條翻紅(順序=名次序)。"""
    _need_src("governance/eval/retrieval_eval_multiword.py")
    import json as _json
    repo = Path(GRAPHCTL).resolve().parent.parent
    script = repo / "governance" / "eval" / "retrieval_eval_multiword.py"
    q = "斑馬 條紋 計數"
    vault, poolfile = _mk_mw_fixture(q, contaminate=False, extra=8)   # r1 測試品質席:3 筆太少,洗牌可能剛好等於名次序
    o1 = Path(vault).parent / "p1.json"
    o2 = Path(vault).parent / "p2.json"
    for o in (o1, o2):
        r = subprocess.run([sys.executable, str(script), "--pool", str(poolfile),
                            "--vault", str(vault), "--rebuild-pool", str(o)],
                           capture_output=True, text=True)
        check(f"組得起來({o.name})", r.returncode == 0, r.stderr[-300:])
    p1 = _json.loads(o1.read_text(encoding="utf-8"))["M01"]["pool"]
    p2 = _json.loads(o2.read_text(encoding="utf-8"))["M01"]["pool"]
    # 名次序=拆詞那一臂自己回的順序
    rank = mw_rank_order(script, vault, q)
    check("夾具有撈到東西,不然這條測不到", len(p1) >= 3, f"池={p1}")
    check("★池的順序不是名次序★", p1 != rank[:len(p1)], f"池={p1} 名次={rank}")
    check("★同一份輸入跑兩次順序一樣★(標註要回溯得到當初看的是什麼)",
          p1 == p2, f"{p1} vs {p2}")
    check("兩次組出來的內容也一樣", sorted(p1) == sorted(p2), f"{sorted(p1)} vs {sorted(p2)}")
    print("  ✓ t_mw_pool_order_is_not_rank")


def mw_rank_order(script, vault, q):
    """拆詞那一臂自己回的順序(給上面那條比對用)。"""
    import importlib.util as _ilu
    spec = _ilu.spec_from_file_location("_mw2", script)
    mod = _ilu.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.search_files(str(vault), q, any_terms=True)


def t_mw_pool_three_sources_all_contribute():
    """三個來源各自都要真的貢獻候選,少一個要看得出來。

    出身(2026-09-15 代碼審 r1 測試品質席):席位把來源二與來源三整個清空,
    ★四支既有測試照樣全綠★——也就是這批改動的核心行為(三來源聯集,為的是
    不要只標得到現行系統找得到的)完全沒有測試守著。

    翻紅釘:把 rebuild_pool 裡逐詞那一段或全詞同篇那一段的結果改成空清單
    → 對應的那條斷言翻紅。"""
    _need_src("governance/eval/retrieval_eval_multiword.py")
    import json as _json
    repo = Path(GRAPHCTL).resolve().parent.parent
    script = repo / "governance" / "eval" / "retrieval_eval_multiword.py"
    q = "斑馬 條紋 計數"
    vault, poolfile = _mk_mw_fixture(q, contaminate=False, extra=14)  # 夠多才切得到「拆詞臂前十」的上限,聯集才看得出來
    out = Path(vault).parent / "pool3.json"
    r = subprocess.run([sys.executable, str(script), "--pool", str(poolfile),
                        "--vault", str(vault), "--rebuild-pool", str(out)],
                       capture_output=True, text=True)
    check("組得起來", r.returncode == 0, f"rc={r.returncode}\n{r.stderr[-400:]}")
    if r.returncode != 0:
        print("  ✓ t_mw_pool_three_sources_all_contribute")
        return
    v = _json.loads(out.read_text(encoding="utf-8"))["M01"]
    check("★逐詞那個來源有撈到東西★(它是不經排序器的獨立來源,空了等於只標得到現行系統找得到的)",
          v["n_term"] > 0, _json.dumps(v, ensure_ascii=False))
    check("★全詞同篇那個來源有撈到東西★", v["n_cooccur"] > 0, _json.dumps(v, ensure_ascii=False))
    check("拆詞臂那個來源有撈到東西", v["n_any"] > 0, _json.dumps(v, ensure_ascii=False))
    # ★這裡不能斷言「池比任一來源大」★:小語料裡拆詞臂本來就可能涵蓋全部,
    # 那不是這段程式保證得了的性質(2026-09-15 寫這條時第一版就是這樣寫錯的)。
    # 能保證的是聯集的上下界:不小於最大的單一來源、不大於三者相加。
    check("池不小於最大的單一來源(聯集的下界)",
          v["n_pool"] >= max(v["n_any"], v["n_term"], v["n_cooccur"]),
          _json.dumps(v, ensure_ascii=False))
    check("池不大於三個來源相加(聯集的上界;超過代表有重複沒去掉)",
          v["n_pool"] <= v["n_any"] + v["n_term"] + v["n_cooccur"],
          _json.dumps(v, ensure_ascii=False))
    print("  ✓ t_mw_pool_three_sources_all_contribute")


def t_mw_measure_path_also_blocks_contamination():
    """量測那條路碰到污染也要擋,不是只印警告就照算。

    出身(2026-09-15 代碼審 r1,資安席與正確性席各自抓到):原本只在重組候選池時
    ★擋★,量測時只往 stderr 印一行就繼續算,把 stderr 丟掉就完全看不出來——
    ★而量測正是產出治理數字的那條路★,守衛漏在這裡等於沒有守到要守的東西。

    翻紅釘:把 main 裡量測路徑那個 return 2 拿掉 → 第 1、2 條翻紅。"""
    _need_src("governance/eval/retrieval_eval_multiword.py")
    import json as _json
    repo = Path(GRAPHCTL).resolve().parent.parent
    script = repo / "governance" / "eval" / "retrieval_eval_multiword.py"
    q = "斑馬 條紋 計數"
    vault, poolfile = _mk_mw_fixture(q, contaminate=True)
    pool = _json.loads(Path(poolfile).read_text(encoding="utf-8"))
    pool["M01"]["pool"] = ["Systems/A.md", "Systems/B.md"]
    Path(poolfile).write_text(_json.dumps(pool, ensure_ascii=False), encoding="utf-8")
    labf = Path(vault).parent / "lab.json"
    labf.write_text(_json.dumps({"M01": {"Systems/A.md": 2, "Systems/B.md": 0}},
                                ensure_ascii=False), encoding="utf-8")
    r = subprocess.run([sys.executable, str(script), "--labels", str(labf),
                        "--pool", str(poolfile), "--vault", str(vault)],
                       capture_output=True, text=True)
    check("★量測路徑碰到污染要擋(rc2)★,不是印個警告就照算", r.returncode == 2,
          f"rc={r.returncode}\n{r.stdout[-300:]}")
    check("★把 stderr 丟掉之後,標準輸出裡不得出現看起來正常的分數★"
          "(原本的洞就是這個:2>/dev/null 之後完全看不出有污染)",
          "整體" not in r.stdout, r.stdout[-400:])
    r2 = subprocess.run([sys.executable, str(script), "--labels", str(labf),
                         "--pool", str(poolfile), "--vault", str(vault),
                         "--allow-contaminated"], capture_output=True, text=True)
    check("明著說要跑污染的題時跑得起來(留一條刻意重現舊結果的路)",
          r2.returncode == 0, f"rc={r2.returncode}\n{r2.stderr[-300:]}")
    # ★2026-09-15 r2 折入後改了位置★:那句警語從錯誤輸出搬到報告本體
    # (資安席:只印在錯誤輸出的話,把錯誤輸出丟掉就跟乾淨結果一字不差)。
    # 這條斷言跟著改成看標準輸出;細節由 t_mw_escape_hatch_cannot_reach_rebuild 守。
    check("而且要在報告本體裡講明那些分數不得當證據",
          "不得當成證據" in r2.stdout, r2.stdout[:300])
    print("  ✓ t_mw_measure_path_also_blocks_contamination")


def t_mw_atomic_write_is_symlink_safe():
    """寫檔的暫存名不可預測、不跟著符號連結走、換名保留原權限。

    出身(2026-09-15 代碼審 r1,資安席實跑重現):原本用固定的「<輸出>.tmp」。
    資安席先把那個固定名字建成指向別的檔的符號連結,再跑一次重組,
    ★受害檔被整個覆寫,而工具印的是成功★。這個 repo 已經為同一個反模式
    付過兩次學費(標註刷新那支、主程式那支),兩處的正解都是不可預測的暫存名。

    翻紅釘:把 write_json_atomic 改回固定的 path.with_suffix(...+'.tmp')
    → 第 2 條翻紅(受害檔被覆寫)。"""
    _need_src("governance/eval/retrieval_eval_multiword.py")
    import importlib.util as _ilu
    repo = Path(GRAPHCTL).resolve().parent.parent
    spec = _ilu.spec_from_file_location(
        "_mw3", repo / "governance" / "eval" / "retrieval_eval_multiword.py")
    mod = _ilu.module_from_spec(spec)
    spec.loader.exec_module(mod)
    root = Path(tempfile.mkdtemp(prefix="gctl-mwatomic-"))
    victim = root / "victim.txt"
    victim.write_text("原本的內容不可以被動到", encoding="utf-8")
    out = root / "out.json"
    # 把「固定暫存名」那個位置先佔成指向受害者的符號連結
    trap = root / "out.json.tmp"
    try:
        trap.symlink_to(victim)
    except OSError:
        # ★跳過要用 _SrcOnly,不能 return★:這個 repo 有一支後設測試在擋
        # 「一條斷言都沒跑就 return」的測試(那種在某些機器上會變成永遠不驗)
        raise _SrcOnly("這個系統建不了符號連結,這條驗不了(非失敗)")
    mod.write_json_atomic(str(out), {"a": 1})
    check("正常寫得出去", out.is_file() and not out.is_symlink(), str(out))
    check("★受害檔沒有被動到★(暫存名可預測時,這裡會被整個覆寫成 JSON)",
          victim.read_text(encoding="utf-8") == "原本的內容不可以被動到",
          victim.read_text(encoding="utf-8")[:80])
    # 覆寫既有檔要保留原權限
    out.chmod(0o600)
    mod.write_json_atomic(str(out), {"a": 2})
    check("★覆寫既有檔時保留原權限★(原本會被換成新建檔的權限,實測 600 變 644)",
          (out.stat().st_mode & 0o777) == 0o600, oct(out.stat().st_mode & 0o777))
    check("內容真的換新了", "2" in out.read_text(encoding="utf-8"), out.read_text(encoding="utf-8"))
    print("  ✓ t_mw_atomic_write_is_symlink_safe")


def t_mw_bad_input_says_what_is_wrong():
    """壞掉的輸入要講人話,不是拋看不懂的例外、也不是安靜產出空東西。

    出身(2026-09-15 代碼審 r1 邊界席,每一條都實跑重現過):
      ①題庫某題缺查詢欄位 → 原本拋 KeyError
      ②查詢只有空白 → 原本在取最小值時崩潰
      ③標註值是字串 → 原本在算分深處拋 TypeError
      ④語料路徑打錯 → ★原本印「重組好了」而且退出碼 0,0 筆候選★(最危險的一種)

    翻紅釘:把 main 裡那幾道前置檢查各拿掉一道 → 對應那條翻紅。"""
    _need_src("governance/eval/retrieval_eval_multiword.py")
    import json as _json
    repo = Path(GRAPHCTL).resolve().parent.parent
    script = repo / "governance" / "eval" / "retrieval_eval_multiword.py"
    vault, poolfile = _mk_mw_fixture("斑馬 條紋 計數")
    root = Path(vault).parent

    def run(pool_obj=None, vault_path=None, labels_obj=None, rebuild=True):
        pf = root / "p.json"
        pf.write_text(_json.dumps(pool_obj if pool_obj is not None else
                                  _json.loads(Path(poolfile).read_text(encoding="utf-8")),
                                  ensure_ascii=False), encoding="utf-8")
        args = [sys.executable, str(script), "--pool", str(pf),
                "--vault", str(vault_path or vault)]
        if rebuild:
            args += ["--rebuild-pool", str(root / "o.json")]
        else:
            lf = root / "l.json"
            lf.write_text(_json.dumps(labels_obj, ensure_ascii=False), encoding="utf-8")
            args += ["--labels", str(lf)]
        return subprocess.run(args, capture_output=True, text=True)

    r = run(pool_obj={"M01": {"pool": []}})
    check("★缺查詢欄位:要講人話不是拋看不懂的例外★",
          r.returncode == 2 and "查詢字串" in (r.stderr + r.stdout),
          f"rc={r.returncode}\n{r.stderr[-200:]}")
    r = run(pool_obj={"M01": {"query": "   ", "pool": []}})
    check("★查詢只有空白:要擋下來不是崩潰★",
          r.returncode == 2 and "Traceback" not in r.stderr,
          f"rc={r.returncode}\n{r.stderr[-200:]}")
    r = run(vault_path=root / "沒這個目錄")
    check("★語料路徑打錯:要擋下來★(原本印「重組好了」而且退出碼 0,是最危險的一種)",
          r.returncode == 2 and "語料目錄" in r.stderr,
          f"rc={r.returncode}\n{r.stdout[-200:]}{r.stderr[-200:]}")
    r = run(rebuild=False, labels_obj={"M01": {"Systems/A.md": "2"}})
    check("★標註值是字串:要講清楚哪一筆不對★",
          r.returncode != 0 and "整數" in (r.stderr + r.stdout),
          f"rc={r.returncode}\n{r.stderr[-200:]}")
    print("  ✓ t_mw_bad_input_says_what_is_wrong")


def t_mw_escape_hatch_cannot_reach_rebuild():
    """那個逃生旗標不得用在重組候選池,而且用在量測時要印在報告本體裡。

    出身(2026-09-15 代碼審 r2):
      ①折入驗收席實測——原本量測與重組共用同一道閘,加了旗標連重組都照組,
        ★而且把造成污染的那篇筆記收進池裡★,等於把壞掉的題目烤進資料,
        後面每一次量測都繼承。
      ②資安席實測——用了旗標之後,標準輸出跟乾淨結果★一字不差★,警告只在
        錯誤輸出;遇到擋就加旗標讓它變綠,事後從報告完全看不出來。

    翻紅釘:把重組那道 return 2 拿掉 → 第 1、2 條翻紅;
            把報告本體那句警語拿掉 → 第 4 條翻紅。"""
    _need_src("governance/eval/retrieval_eval_multiword.py")
    repo = Path(GRAPHCTL).resolve().parent.parent
    script = repo / "governance" / "eval" / "retrieval_eval_multiword.py"
    import json as _json
    q = "斑馬 條紋 計數"
    vault, poolfile = _mk_mw_fixture(q, contaminate=True)
    out = Path(vault).parent / "bypass.json"
    r = subprocess.run([sys.executable, str(script), "--pool", str(poolfile),
                        "--vault", str(vault), "--rebuild-pool", str(out),
                        "--allow-contaminated"], capture_output=True, text=True)
    check("★逃生旗標不得讓重組通過★", r.returncode == 2,
          f"rc={r.returncode}\n{r.stdout[-300:]}")
    check("★擋下來就不准留下池檔★(留了就等於把壞掉的題目烤進資料)",
          not out.exists(), str(out))
    # 量測那條:旗標仍可用,但要印在報告本體
    pool = _json.loads(Path(poolfile).read_text(encoding="utf-8"))
    pool["M01"]["pool"] = ["Systems/A.md", "Systems/B.md"]
    Path(poolfile).write_text(_json.dumps(pool, ensure_ascii=False), encoding="utf-8")
    labf = Path(vault).parent / "lab2.json"
    labf.write_text(_json.dumps({"M01": {"Systems/A.md": 2, "Systems/B.md": 0}},
                                ensure_ascii=False), encoding="utf-8")
    r2 = subprocess.run([sys.executable, str(script), "--labels", str(labf),
                         "--pool", str(poolfile), "--vault", str(vault),
                         "--allow-contaminated"], capture_output=True, text=True)
    check("量測那條仍可用逃生旗標(要留一條重現舊結果的路)", r2.returncode == 0,
          f"rc={r2.returncode}\n{r2.stderr[-300:]}")
    check("★而且要印在報告本體裡★,不是只印在錯誤輸出"
          "(把錯誤輸出丟掉就看不出來的話,這個旗標等於沒有痕跡)",
          "不得當成證據" in r2.stdout, r2.stdout[:400])
    check("報告本體要逐題列出受影響的是哪幾題", "M01" in r2.stdout, r2.stdout[:400])
    print("  ✓ t_mw_escape_hatch_cannot_reach_rebuild")


def t_mw_atomic_write_does_not_widen_perms():
    """目標若是符號連結,不得把連結那組幾乎全開的權限抄到產出的檔上。

    出身(2026-09-15 代碼審 r2 資安席實測):修 r1 那條時加了「覆寫既有檔要保留原權限」,
    但讀權限用的是不解參照的方式——目標若是預先埋好的符號連結,讀到的是★連結自己★
    那組裝飾性位元(某些系統固定回報全開),抄過來會讓產出的檔權限被放寬,
    而且照印成功。內容沒有被寫穿(換名是整個替換、不解參照),被放寬的是權限。

    翻紅釘:把「只有普通檔才抄權限」那個判斷拿掉 → 第 2 條翻紅。"""
    _need_src("governance/eval/retrieval_eval_multiword.py")
    import importlib.util as _ilu
    import os as _os
    repo = Path(GRAPHCTL).resolve().parent.parent
    spec = _ilu.spec_from_file_location(
        "_mw4", repo / "governance" / "eval" / "retrieval_eval_multiword.py")
    mod = _ilu.module_from_spec(spec)
    spec.loader.exec_module(mod)
    root = Path(tempfile.mkdtemp(prefix="gctl-mwperm-"))
    victim = root / "victim.txt"
    victim.write_text("受害者", encoding="utf-8")
    victim.chmod(0o600)
    out = root / "out.json"
    try:
        out.symlink_to(victim)          # 輸出路徑本身先被埋成符號連結
    except OSError:
        # ★跳過要用 _SrcOnly,不能 return★:這個 repo 有一支後設測試在擋
        # 「一條斷言都沒跑就 return」的測試(那種在某些機器上會變成永遠不驗)
        raise _SrcOnly("這個系統建不了符號連結,這條驗不了(非失敗)")
    # ★斷言不能挑「全世界可寫」這個症狀★:符號連結的權限位元在不同系統回報不一樣
    # (這台量到 0o755、另一種系統是 0o777),挑症狀的話在前者就永遠是綠的——
    # 2026-09-15 第一版就是這樣寫的,翻紅釘當場顯示「拆了還綠」。
    # 改成直接斷言「產出的檔沒有沿用連結那組位元」,跟平台無關。
    link_mode = _os.lstat(out).st_mode & 0o777
    mod.write_json_atomic(str(out), {"a": 1})
    check("寫得出去而且把連結整個換成普通檔", out.is_file() and not out.is_symlink(), str(out))
    got = out.stat().st_mode & 0o777
    check("★產出的檔不得沿用符號連結那組權限★",
          got != link_mode, f"連結={oct(link_mode)} 產出={oct(got)}")
    check("受害檔的內容沒有被寫穿", victim.read_text(encoding="utf-8") == "受害者",
          victim.read_text(encoding="utf-8")[:40])
    print("  ✓ t_mw_atomic_write_does_not_widen_perms")


def t_rel_cascade_visited_only_for_empty():
    """★空的連鎖待辦單要能銷帳,但有待辦的不准用這個動詞閉嘴★
    (Issues/空連鎖單巡過無法銷帳;2026-09-01 Enzo 委任裁辦,2026-09-16 做)。

    背景:決策翻案會自動開一張「去看看誰還引用舊決策」的待辦單。單如果★天生是空的★
    (翻案當下沒人引用),就沒有東西可判——但體檢認「有判定才算看過」,於是空單會被
    嘮叨到天荒地老,嘮叨久了人就學會忽略(提醒麻痺)。2026-09-16 實測 15 張零判定的單
    裡★14 張是空的★,正好命中那篇 Issue 自己寫的升級條件「又一張空票出現」。

    ★這個動詞唯一的危險是變成萬用消音鍵★:所以「空不空」必須★當場機械驗★
    ——重放帳本、展開待判鄰居,真的一個都沒有才准記。呼叫的人說了不算。

    翻紅釘:把 visited 的空集合檢查拿掉(改成無條件記) → 第 4 條翻紅
    (有待judging 的單也被消音);把 visited 動詞整個拿掉 → 第 1、2 條翻紅。"""
    v = mkvault()
    write(v, "Projects/決策源.md", "type: project\nstatus: done")
    lm = _lm(); env = lm.Env(v)
    gid = "Projects/決策源.md#d1"

    # ① 天生空的單:沒有任何筆記引用那個決策
    cid_empty = lm.rel_cascade_create(env, gid, "Projects/決策源.md")
    p_empty = v / "governance" / "rel-cascade" / (cid_empty + ".jsonl")
    _, tr = lm._ledger_read(p_empty)
    check("★前置★ 現場成立:這張單真的是空的(零筆判定)", not tr, str(tr))
    r = run(v, "rel-cascade", "visited", "--cascade-id", cid_empty, "--from", gid, expect_rc=0)
    _, tr2 = lm._ledger_read(p_empty)
    check("★空單巡過之後帳本有一筆事件★(體檢數的是有沒有事件,有了就不再嘮叨)",
          len(tr2) == 1, str(tr2))
    check("那筆事件要標成巡過,不能假裝成判定過某個鄰居",
          tr2 and tr2[0].get("event") == "visited", str(tr2))

    # ② 有待判鄰居的單:不准用這個動詞消音
    write(v, "Systems/鄰居甲.md",
          "type: system\nstatus: done\nverified_by:\n  - \"[[Projects/決策源]]\"")
    env2 = lm.Env(v)
    cid_busy = lm.rel_cascade_create(env2, gid, "Projects/決策源.md")
    p_busy = v / "governance" / "rel-cascade" / (cid_busy + ".jsonl")
    r2 = run(v, "rel-cascade", "visited", "--cascade-id", cid_busy, "--from", gid, expect_rc=2)
    _, tr3 = lm._ledger_read(p_busy)
    check("★有待判鄰居時要擋下來★(否則這個動詞會變成萬用消音鍵)",
          not tr3, f"帳本被寫了:{tr3}")
    check("擋下來時要講出還剩幾篇要判",
          "鄰居" in (r2.stdout + r2.stderr) or "待判" in (r2.stdout + r2.stderr),
          (r2.stdout + r2.stderr)[-300:])

    # ③ ★巡過紀錄不准混進判定狀態★(r1 外家席 c1)。原本的說法是「visited 沒有鄰居與
    #   邊型欄位,折疊會自動略過」——那只是★寫入端的慣例★,讀取端一個字都沒保證。
    #   帳本是 append-only 的純文字,任何一筆手改或別的工具寫進來的 visited 只要帶齊
    #   三個粒度欄位,就會蓋掉真正的待判狀態,空單守衛跟著放行。
    fold = lm._ledger_fold
    key = {"neighbor": "Systems/鄰居甲.md", "edge_type": "verified_by",
           "from_decision_id": gid}
    only_pending = [dict(key, event="transition", state="pending")]
    check("★前置★ 現場成立:只有一筆待判時,折疊結果就是那筆待判",
          [t2.get("state") for t2 in fold(only_pending).values()] == ["pending"],
          str(fold(only_pending)))
    mixed = only_pending + [dict(key, event="visited", state="confirmed")]
    check("★帶著粒度欄位的巡過紀錄不得蓋掉待判狀態★(否則它變成萬用消音鍵)",
          [t2.get("state") for t2 in fold(mixed).values()] == ["pending"],
          str(fold(mixed)))

    # ④ ★展不開不等於空★(r1 外家席 c2):起點筆記被刪掉或改名之後,展開鄰居會得到
    #   零筆——但那是「問不到」,不是「真的沒人引用」。當成空單放行等於把還沒確認完的
    #   待辦悄悄消掉。
    cid_gone = lm.rel_cascade_create(lm.Env(v), gid, "Projects/決策源.md")
    (v / "Projects" / "決策源.md").unlink()
    r3 = run(v, "rel-cascade", "visited", "--cascade-id", cid_gone, "--from", gid, expect_rc=2)
    _, tr4 = lm._ledger_read(v / "governance" / "rel-cascade" / (cid_gone + ".jsonl"))
    check("★起點筆記不存在時要擋★(展不開是問不到,不是沒東西可判)",
          not tr4, f"帳本被寫了:{tr4}")
    check("擋下來時要講出是起點不見了,不要只說空單",
          "起點" in (r3.stdout + r3.stderr), (r3.stdout + r3.stderr)[-300:])
    print("  ✓ t_rel_cascade_visited_only_for_empty")


def t_lint_warns_empty_revalidate_when():
    """★驗證紀錄的「什麼時候要回頭重驗」欄位空著,lint 要出聲★
    (Issues/lint不守驗證紀錄空回頭條件;2026-09-01 Enzo 委任裁辦,2026-09-16 做)。

    出身:某一天五篇驗證★全★把回頭條件寫進正文、欄位留空,於是掃描工具全掃不到、
    lint 全綠放行——鐵則四「承認風險要附回頭看的條件」被靜默架空而沒有任何機械提醒。
    是審查席讀出來的,不是工具抓到的。

    ★只出 warning 不擋★(修法本來就這樣裁):舊帳很多,擋了等於每個提交都紅;
    warning 的作用是讓寫的人當下看到,不是回頭清舊帳。

    ★只對 type=verification 且 status=pass 的★:其他型別沒有這兩個欄位;
    status 不是 pass 的(stale/fail)本來就還在處理中,不必催。

    翻紅釘:把那段檢查拿掉 → 第 2、3 條翻紅。"""
    v = mkvault()
    # ① 兩欄都有值:不該叫
    write(v, "Verification/有寫的.md",
          "type: verification\nstatus: pass\nvalid_under: 在某某前提下\n"
          "revalidate_when: 改到某某的時候")
    r = run(v, "lint", "有寫的", expect_rc=0)
    check("兩欄都有值時不出聲(不要製造雜訊)",
          "回頭" not in r.stdout and "重驗" not in r.stdout, r.stdout[:200])
    # ② 回頭條件空:要叫
    write(v, "Verification/沒寫的.md",
          "type: verification\nstatus: pass\nvalid_under: 在某某前提下\nrevalidate_when:")
    r = run(v, "lint", "沒寫的", expect_rc=0)
    check("★回頭條件空著要出聲★(空著=掃描工具永遠掃不到,鐵則被靜默架空)",
          "重驗" in r.stdout or "回頭" in r.stdout, r.stdout[:300])
    # ③ 前提空:也要叫
    write(v, "Verification/前提空的.md",
          "type: verification\nstatus: pass\nvalid_under:\nrevalidate_when: 改到某某的時候")
    r = run(v, "lint", "前提空的", expect_rc=0)
    # ★斷言不可以命中檔名★(r1 外家席 c4、單reviewer 席同題):lint 的第一行固定印節點
    # 路徑,案例叫「前提空的」就讓「前提」兩個字恆真——把整段檢查拆掉它照樣綠。
    # 比對警告本身講的欄位名才有鑑別力。
    check("★前提欄空著也要出聲★(不寫前提=不知道這個結論在什麼條件下才算數)",
          "valid_under 是空的" in r.stdout, r.stdout[:300])
    # ④ 只是提醒,不能擋
    check("★只出提醒不擋★(舊帳很多,擋了等於每個提交都紅)", r.returncode == 0, str(r.returncode))
    # ⑥ ★全部項目都是空白字串的清單★(r1 外家席 c3):它是非空 list,轉成字串之後
    #    帶著括號與引號,舊寫法會判成「有寫」——但掃描端逐項去空白後拿到的是零條,
    #    等於還是掃不到。判空要跟掃描端用同一支 helper。
    write(v, "Verification/全空白的.md",
          "type: verification\nstatus: pass\nvalid_under:\n  - \"\"\n  - \"   \"\n"
          "revalidate_when:\n  - \"\"\n  - \"   \"")
    r = run(v, "lint", "全空白的", expect_rc=0)
    check("★清單裡全是空白字串也算沒寫★(掃描端逐項去空白後拿到零條)",
          "valid_under 是空的" in r.stdout and "revalidate_when 是空的" in r.stdout,
          r.stdout[:400])

    # ⑤ 別的型別不該被這條叫到
    write(v, "Systems/別的型別.md",
          "type: system\nstatus: done\nsummary: |-\n  FLOW:甲到乙\n  KEY:重點一句")
    r = run(v, "lint", "別的型別", expect_rc=0)
    check("其他型別不適用這條(它們沒有這兩個欄位)",
          "重驗" not in r.stdout, r.stdout[:200])
    print("  ✓ t_lint_warns_empty_revalidate_when")
