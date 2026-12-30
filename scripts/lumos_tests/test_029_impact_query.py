# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_029_impact_query:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ══ edit面查詢品質閘([[Projects/edit面查詢品質閘_計劃]] r1 收斂版) ══

def t_impact_query_junk_unit():
    """①判準單測:低資訊判準(剝 shebang 行後壓縮空白殘餘<MINLEN)/防呆/旋鈕語意連續。"""
    import os
    m = _load_lumos()
    def junk(q, minlen=None):
        old = os.environ.get("LUMOS_IMPACT_QGATE_MINLEN")
        try:
            if minlen is not None:
                os.environ["LUMOS_IMPACT_QGATE_MINLEN"] = str(minlen)
            else:
                os.environ.pop("LUMOS_IMPACT_QGATE_MINLEN", None)
            with m._knobs_from_env():
                return m._impact_query_junk(q)
        finally:
            if old is None:
                os.environ.pop("LUMOS_IMPACT_QGATE_MINLEN", None)
            else:
                os.environ["LUMOS_IMPACT_QGATE_MINLEN"] = old
    check("純 shebang 行=junk", junk("#!/usr/bin/env python3") is True, "")
    check("shebang+換行空白=junk(殘餘空)", junk("#!/bin/sh\n   \n") is True, "")
    check("★shebang+大段真內容不誤殺★", junk("#!/usr/bin/env python3\ndef real_function_with_logic(argv):\n    return argv") is False, "")
    check("★短文非 junk(落地後發現:E15 17 字真代碼被閘致倒退,長度假說撤)★", junk("if len(argv) < 3:") is False, "")
    check("短佔位敘述非 junk(E01 型,預設 MINLEN=1)", junk("(結構性變更)") is False, "")
    check("正常長敘述非 junk", junk("重構檢索排序的融合權重計算,抽出共用函式並補回歸測試") is False, "")
    check("稀疏空白預設不觸發(壓縮後 2 字 ≥1)", junk("A" + " " * 30 + "B") is False, "")
    check("旋鈕語意:MINLEN=20 時短文仍可閘(網格消融用)", junk("if len(argv) < 3:", 20) is True, "")
    check("shebang+殘餘 1 字:預設非 junk(邊界)", junk("#!/bin/sh\nx") is False, "")
    check("非字串防呆:int 不炸回 False", junk(123) is False, "")
    check("非字串防呆:None 不炸回 False", junk(None) is False, "")
    check("MINLEN=0 整閘停用(shebang 也 False)", junk("#!/bin/sh", 0) is False, "")
    check("MINLEN 負值=停用", junk("#!/bin/sh", -5) is False, "")
    check("MINLEN=nan=停用", junk("#!/bin/sh", "nan") is False, "")


def _mk_qgate_fixture():
    """查詢閘 e2e fixture:git repo+vault(direct/hop1/hop2 各有)+code 檔。"""
    import os, subprocess as sp
    root = Path(tempfile.mkdtemp(prefix="gctl-qgate-")) / "repo"
    kg = root / "docs" / "kg-knowledge"
    (kg / "Systems").mkdir(parents=True)
    (kg / "Projects").mkdir(parents=True)
    (root / "src").mkdir()
    (root / "src" / "app.py").write_text("def f():\n    return 1\n", encoding="utf-8")
    (kg / "Systems" / "Direct.md").write_text(
        "---\ntype: system\nstatus: done\n---\n# Direct\n實作在 `src/app.py`。\n", encoding="utf-8")
    (kg / "Systems" / "Hop1.md").write_text(
        "---\ntype: system\nstatus: done\n---\n# Hop1\n關聯 [[Systems/Direct]]。python 模組說明。\n", encoding="utf-8")
    (kg / "Projects" / "Hop2.md").write_text(
        "---\ntype: project\nstatus: doing\n---\n# Hop2\n連到 [[Systems/Hop1]]。python env 環境設定計劃。\n", encoding="utf-8")
    env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t.t",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t.t"}
    for cmd in (["git", "init", "-q"], ["git", "add", "-A"], ["git", "commit", "-qm", "init"]):
        sp.run(cmd, cwd=root, env=env, capture_output=True)
    return root


def t_impact_query_gate_e2e():
    """②③④⑤:stdin 路徑觸發(gated 欄+stderr 註記+hop2 退場+direct 基分)/正常與空 query 不標/
    --diff 聚合轉發/incidents-only 不標/旋鈕 0 停用。"""
    import json as _json, subprocess as sp, os
    root = _mk_qgate_fixture()
    def impact(payload, *extra, env_extra=None):
        env = {**os.environ, **(env_extra or {})}
        return sp.run([sys.executable, GRAPHCTL, "impact", "--file", "src/app.py",
                       "--repo", str(root), "--ranked", "--stdin-payload", "--json", *extra],
                      capture_output=True, text=True, input=_json.dumps(payload), env=env)
    # ② junk query 觸發
    r = sp.run if False else impact({"query": "#!/usr/bin/env python3", "prospective": {}})
    d = _json.loads(r.stdout.strip().splitlines()[-1])
    check("junk:query_gated 欄在", d.get("query_gated") is True, r.stdout[-300:])
    check("junk:stderr 品質閘註記在", "品質閘" in r.stderr, r.stderr[-200:])
    frees = [x for x in d.get("results", []) if not x.get("pinned")]
    check("junk:全部 L=0", all((x.get("L") or 0) == 0 for x in frees), str(frees)[:300])
    check("junk:hop≥2 免詞彙背書者退場", not any(x.get("kind") == "indirect" and (x.get("hop") or 0) >= 2 for x in frees), str(frees)[:300])
    check("junk:direct=基分 0.30", any(x.get("kind") == "direct" and abs(x["score"] - 0.30) < 1e-6 for x in frees), str(frees)[:300])
    # 正常 query 不標
    r2 = impact({"query": "python 模組 env 環境 設定 說明 相關的長查詢文本", "prospective": {}})
    d2 = _json.loads(r2.stdout.strip().splitlines()[-1])
    check("正常 query:無 gated 欄", "query_gated" not in d2, r2.stdout[-200:])
    check("正常 query:無 stderr 註記", "品質閘" not in r2.stderr, r2.stderr[-200:])
    # 原生空 query 不標
    r3 = impact({"query": "", "prospective": {}})
    d3 = _json.loads(r3.stdout.strip().splitlines()[-1])
    check("空 query:無 gated 欄(不誤標)", "query_gated" not in d3, r3.stdout[-200:])
    # ④ incidents-only 不標
    r4 = impact({"query": "#!/usr/bin/env python3", "prospective": {}}, "--incidents-only")
    d4 = _json.loads(r4.stdout.strip().splitlines()[-1])
    check("incidents-only:無 gated 欄", "query_gated" not in d4, r4.stdout[-200:])
    # ⑤ 旋鈕 0=整閘停用
    r5 = impact({"query": "#!/usr/bin/env python3", "prospective": {}},
                env_extra={"LUMOS_IMPACT_QGATE_MINLEN": "0"})
    d5 = _json.loads(r5.stdout.strip().splitlines()[-1])
    check("旋鈕0:shebang 也不被閘", "query_gated" not in d5, r5.stdout[-200:])
    # ③ --diff 聚合轉發
    import subprocess as sp2
    env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t.t",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t.t"}
    # 新增純 shebang 檔=垃圾 hunk(收窄版判準下,實質小改動不再觸發——那是對的)
    (root / "src" / "app.py").write_text("#!/usr/bin/env python3\ndef f():\n    return 1\n", encoding="utf-8")
    # 讓 diff 的 hunk 只有 shebang 行:對既有檔頂部插入 shebang
    sp2.run(["git", "add", "-A"], cwd=root, env=env, capture_output=True)
    sp2.run(["git", "commit", "-qm", "add shebang"], cwd=root, env=env, capture_output=True)
    rd = sp2.run([sys.executable, GRAPHCTL, "impact", "--diff", "HEAD~1..HEAD",
                  "--repo", str(root), "--json"],
                 capture_output=True, text=True, cwd=root)
    dd = _json.loads(rd.stdout.strip().splitlines()[-1])
    metas = dd.get("meta", {}).get("per_file", [])
    check("--diff:hunk 為純 shebang 時聚合 per_file 轉發 query_gated",
          any(x.get("query_gated") for x in metas), rd.stdout[-400:])


# ══ 標註刷新([[Projects/標註刷新_計劃]] r1 收斂版;[[Projects/標註刷新_實作計畫]]) ══

def t_goldset_force_full_guard():
    """T1:build_goldset 裸跑防護——無 --force-full 即 rc2 零寫入(拆「裸跑清空 429 筆金標」雷)。
    fixture=把腳本複製進 tmp 假 repo 樹跑,防真 repo 金標被誤傷(即使防護壞了也只炸 tmp)。"""
    _need_src("governance/eval")
    import shutil as _sh
    repo = Path(GRAPHCTL).resolve().parent.parent
    root = Path(tempfile.mkdtemp(prefix="gctl-goldguard-"))
    (root / "governance" / "eval").mkdir(parents=True)
    (root / "docs" / "kg-knowledge").mkdir(parents=True)
    (root / "scripts").mkdir()
    _sh.copy(repo / "governance" / "eval" / "build_goldset.py", root / "governance" / "eval" / "build_goldset.py")
    _sh.copy(repo / "scripts" / "lumos", root / "scripts" / "lumos")
    r = subprocess.run([sys.executable, str(root / "governance" / "eval" / "build_goldset.py")],
                       capture_output=True, text=True)
    check("裸跑 rc2", r.returncode == 2, f"rc={r.returncode}\n{r.stderr[-300:]}")
    check("stderr 指路 --force-full", "--force-full" in r.stderr, r.stderr[-300:])
    check("零寫入(無 goldset 檔產生)",
          not (root / "governance" / "eval" / "retrieval-goldset.json").exists(), "")
    check("零寫入(無 sheet 檔產生)",
          not (root / "governance" / "eval" / "retrieval-labeling-sheet.md").exists(), "")


def _mk_eval_fixture():
    """標註刷新測試共用 fixture:tmp git repo+docs/kg-knowledge 小 vault+一支 code 檔。
    回 (root, goldset_dict)。goldset 手造三態:S01 Beta 已判1/Gamma 未標;
    E01 Alpha 已判0(不算未標)、其餘命中未標;E02 file-gone。"""
    root = Path(tempfile.mkdtemp(prefix="gctl-evalfx-")) / "repo"
    kg = root / "docs" / "kg-knowledge"
    for sub in ("Systems", "Projects"):
        (kg / sub).mkdir(parents=True)
    (root / "src").mkdir(parents=True)
    (root / "src" / "app.py").write_text("def zeb():\n    return 1\n", encoding="utf-8")
    (kg / "Systems" / "Alpha.md").write_text(
        "---\ntype: system\nstatus: done\n---\n# Alpha\n本模組實作在 `src/app.py`。\n", encoding="utf-8")
    (kg / "Systems" / "Beta.md").write_text(
        "---\ntype: system\nstatus: done\n---\n# Beta\nzebrafish 核心規則。\n", encoding="utf-8")
    (kg / "Projects" / "Gamma.md").write_text(
        "---\ntype: project\nstatus: doing\n---\n# Gamma\nzebrafish 排程計劃,關聯 `src/app.py`。\n", encoding="utf-8")
    import os
    env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t.t",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t.t"}
    for cmd in (["git", "init", "-q"], ["git", "add", "-A"],
                ["git", "commit", "-qm", "init"]):
        subprocess.run(cmd, cwd=root, env=env, capture_output=True, text=True)
    gs = {"snapshot_commit": "deadbee", "split_salt": "x",
          "search": [{"id": "S01", "query": "zebrafish", "cat": "zh_short", "split": "held"}],
          "edit": [{"id": "E01", "file": "src/app.py", "delta": "(x)", "commit": "deadbee", "split": "held"},
                   {"id": "E02", "file": "src/gone.py", "delta": "(x)", "commit": "deadbee", "split": "held"}],
          "labels": {"S01": {"Systems/Beta.md": {"final": 1, "claude": 1, "codex": 1}},
                     "E01": {"Systems/Alpha.md": {"final": 0, "claude": 0, "codex": 0}}}}
    return root, gs


def _load_retrieval_eval(root):
    """以 fixture 為根載入 retrieval_eval 模組(獨立實例,不污染其他測試)。"""
    import importlib.util
    repo = Path(GRAPHCTL).resolve().parent.parent
    spec = importlib.util.spec_from_file_location(
        f"retrieval_eval_fx_{id(root)}", repo / "governance" / "eval" / "retrieval_eval.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.ROOT = root
    m.VAULT = root / "docs" / "kg-knowledge"
    return m


def t_eval_universe_and_unjudged():
    """T2:共用原語——search_universe/edit_universe/collect_unjudged(三態判定唯一實作)。"""
    _need_src("governance/eval")
    root, gs = _mk_eval_fixture()
    m = _load_retrieval_eval(root)
    uni = m._touched_search(*m._search_arms("zebrafish"))
    check("計分觸及集含 Beta", "Systems/Beta.md" in uni, str(uni))
    check("計分觸及集含 Gamma", "Projects/Gamma.md" in uni, str(uni))
    e1 = m.edit_universe(gs["edit"][0])
    check("edit_universe 回結果列表且含 node 欄", isinstance(e1, list) and all("node" in x for x in e1), str(e1)[:200])
    check("edit_universe 命中 Alpha(inline-code 直連)", any(x["node"] == "Systems/Alpha.md" for x in e1), str(e1)[:300])
    check("edit_universe file-gone 回 None", m.edit_universe(gs["edit"][1]) is None, "")
    u = m.collect_unjudged(gs, "held")
    check("unjudged 回傳五鍵", set(u) >= {"per_case", "skipped", "denom", "count", "rate"}, str(u)[:200])
    check("S01:未標含 Gamma、不含已判 Beta",
          "Projects/Gamma.md" in u["per_case"].get("S01", []) and
          "Systems/Beta.md" not in u["per_case"].get("S01", []), str(u["per_case"]))
    check("E01:已判0 的 Alpha 不算未標", "Systems/Alpha.md" not in u["per_case"].get("E01", []), str(u["per_case"]))
    check("E02 file-gone 進 skipped", any(s.startswith("E02") for s in u["skipped"]), str(u["skipped"]))
    check("rate=count/denom 一致", u["denom"] > 0 and abs(u["rate"] - u["count"] / u["denom"]) < 1e-9, str(u))


def t_goldset_append():
    """★加題只加不碰既有★:append 新 edit 題,既有題目與 labels 必須一字不動。

    既有 labels 是累積數月的雙評審資產(build_goldset 裸跑防護就是為它立的)。
    加題如果動到既有,等於用一個「擴充」動作偷偷換尺。
    翻紅釘:把 append_edit_cases 改成重建 gs["edit"] → 第 1、2 條翻紅。"""
    _need_src("governance/eval")
    import importlib.util, json as _json
    repo = Path(GRAPHCTL).resolve().parent.parent
    spec = importlib.util.spec_from_file_location(
        "build_goldset_fx2", repo / "governance" / "eval" / "build_goldset.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

    gs = {"edit": [{"id": "E01", "file": "a.py", "delta": "x", "split": "train"},
                   {"id": "E02", "file": "b.py", "delta": "y", "split": "held"}],
          "labels": {"E01": {"N1.md": {"final": 2}}, "E02": {"N2.md": {"final": 1}}},
          "search": [], "snapshot_commit": "abc"}
    before = _json.dumps(gs, sort_keys=True)

    new = [({"file": "c.py", "delta": "z", "commit": "s1"}, ["N3.md", "N4.md"]),
           ({"file": "a.py", "delta": "dup", "commit": "s2"}, ["N9.md"]),   # 已有 file → 該跳過
           ({"file": "d.py", "delta": "w", "commit": "s3"}, [])]            # 空池 → 該跳過
    out = m.append_edit_cases(gs, new)

    check("★既有兩題原封不動★", [e["id"] for e in out["edit"]][:2] == ["E01", "E02"],
          str(out["edit"])[:200])
    check("★既有 labels 一字不動★",
          out["labels"]["E01"] == {"N1.md": {"final": 2}} and out["labels"]["E02"] == {"N2.md": {"final": 1}},
          str(out["labels"])[:200])
    ids = [e["id"] for e in out["edit"]]
    check("新題接續編號 E03", "E03" in ids, str(ids))
    check("★重複 file 不重出題★", sum(1 for e in out["edit"] if e["file"] == "a.py") == 1, str(ids))
    check("★空池題不進卷★", not any(e["file"] == "d.py" for e in out["edit"]), str(ids))
    check("新題 labels 全是未標(等 delta 補)",
          all(v == {"final": None} for v in out["labels"]["E03"].values()), str(out["labels"].get("E03")))
    check("新題有分到 split", out["edit"][-1].get("split") in ("train", "held"), str(out["edit"][-1]))
    # 傳進來的 gs 不該被就地改壞(純函式紀律)
    check("★不就地竄改輸入★", _json.dumps(gs, sort_keys=True) == before, "輸入被改了")


def _load_build_goldset(name):
    import importlib.util
    repo = Path(GRAPHCTL).resolve().parent.parent
    spec = importlib.util.spec_from_file_location(name, repo / "governance" / "eval" / "build_goldset.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def t_goldset_edit_cases_hook_eligible():
    """★改檔題的出題母體=改檔前掛鉤會觸發的檔★(Projects/改檔題庫擴充_計劃 S1)。

    改檔題量的是掛鉤推筆記;掛鉤不會觸發的檔(審查報告、規則樣本 yml、文件、沒有直譯器宣告的無副檔名檔)
    出成題目,量的是一條不存在的路。2026-11-12 實測近 400 個提交「改過的檔」上千支,幾乎全是這類。
    預期值來源:掛鉤自己的觸發規則(副檔名清單+無副檔名看開頭的直譯器宣告),不是出題腳本另抄的清單。
    翻紅釘:拿掉出題時那道掛鉤判斷 → yml/txt/無宣告檔會出題,第 2 到 4 條翻紅。"""
    _need_src("governance/eval")
    import shutil as _sh, subprocess as _sp
    m = _load_build_goldset("build_goldset_s1")
    d = Path(tempfile.mkdtemp(prefix="gctl-gs-s1-"))
    try:
        _git_init_commit(d)
        files = {
            "src/app.py": "def f():\n    return 1\n",
            "tools/runner": "#!/usr/bin/env python3\nprint('x')\n",
            "tools/notes": "just some words here\nmore words\n",
            "governance/review-reports/x/r1.txt": "seat report line one\n",
            "configs/ast-grep/rules/api.yml": "id: some-rule-here\n",
            "configs/ast-grep/samples/bad/r1/src/main/kotlin/r1.kt": "fun bad() = Unit\n",
        }
        for rel, body in files.items():
            p = d / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(body, encoding="utf-8")
            _sp.run(["git", "add", rel], cwd=d, capture_output=True)
            _sp.run(["git", "commit", "-qm", f"add {rel}"], cwd=d, capture_output=True)
        got = {c["file"] for c in m.edit_cases(20, root=d)}
        check("★一般程式檔會出題★", "src/app.py" in got, str(got))
        check("★審查報告不出題★", "governance/review-reports/x/r1.txt" not in got, str(got))
        check("★規則樣本 yml 不出題(掛鉤不觸發)★", "configs/ast-grep/rules/api.yml" not in got, str(got))
        check("★沒有直譯器宣告的無副檔名檔不出題★", "tools/notes" not in got, str(got))
        check("★規則範例 .kt(掛鉤會觸發但是測試資料)不出題★",
              "configs/ast-grep/samples/bad/r1/src/main/kotlin/r1.kt" not in got, str(got))
        check("有 python 直譯器宣告的無副檔名檔會出題(跟掛鉤一致)", "tools/runner" in got, str(got))
    finally:
        _sh.rmtree(d, ignore_errors=True)


def t_goldset_file_quota_cap():
    """★同一支檔可以出多題,但有上限★(Projects/改檔題庫擴充_計劃 S2)。

    舊規則「同檔只出一題」的理由是候選池幾乎一樣;2026-11-12 實測常改的大檔不成立
    (同檔不同改動推出的前 8 名兩兩重疊 0 到 0.2),但同檔的題不完全獨立,所以要上限。
    預期值來源:計劃 S2——題庫裡已有的算進名額、同檔同提交或同改動片段不重出。
    翻紅釘:上限不算既有題 → a.py 會出到 4 題;不比改動片段 → 重複片段那題會進卷。"""
    _need_src("governance/eval")
    import json as _json
    import shutil as _sh, subprocess as _sp
    m = _load_build_goldset("build_goldset_s2")
    gs = {"edit": [{"id": "E01", "file": "a.py", "delta": "d1", "commit": "s1", "split": "train"}],
          "labels": {"E01": {"N1.md": {"final": 1}}}, "search": [], "snapshot_commit": "abc"}
    new = [({"file": "a.py", "delta": "d1b", "commit": "s1"}, ["N2.md"]),  # 同提交(片段不同) → 跳過
           ({"file": "a.py", "delta": "d2", "commit": "s2"}, ["N3.md"]),   # 第 2 題
           ({"file": "a.py", "delta": "d2", "commit": "s9"}, ["N4.md"]),   # 改動片段重複 → 跳過
           ({"file": "a.py", "delta": "d3", "commit": "s3"}, ["N5.md"]),   # 第 3 題
           ({"file": "a.py", "delta": "d4", "commit": "s4"}, ["N6.md"]),   # 超過上限 → 跳過
           ({"file": "b.py", "delta": "e1", "commit": "s5"}, ["N7.md"])]
    out = m.append_edit_cases(gs, new, per_file=3)
    a = [(e["commit"], e["delta"]) for e in out["edit"] if e["file"] == "a.py"]
    check("★題庫已有的算進名額:a.py 剛好 3 題★", len(a) == 3, str(a))
    check("★同檔同提交不重出★", sum(1 for c, _ in a if c == "s1") == 1, str(a))
    check("★同檔同改動片段不重出★", sum(1 for _, dl in a if dl == "d2") == 1, str(a))
    check("超過上限那題沒進卷", ("s4", "d4") not in a, str(a))
    check("別的檔照常出題", any(e["file"] == "b.py" for e in out["edit"]), str(out["edit"]))
    check("既有題原封不動", out["edit"][0] == gs["edit"][0] and out["labels"]["E01"] == {"N1.md": {"final": 1}},
          str(out["edit"][0]))

    # 抽題那一端也要照上限:同一支檔改了三次,上限 2 → 取兩個不同提交
    d = Path(tempfile.mkdtemp(prefix="gctl-gs-s2-"))
    try:
        _git_init_commit(d)
        p = d / "src" / "hot.py"
        p.parent.mkdir(parents=True)
        for i in range(3):
            p.write_text("".join(f"value_number_{j} = {j}\n" for j in range(i + 1)), encoding="utf-8")
            _sp.run(["git", "add", "src/hot.py"], cwd=d, capture_output=True)
            _sp.run(["git", "commit", "-qm", f"edit {i}"], cwd=d, capture_output=True)
        hot = [c for c in m.edit_cases(20, per_file=2, root=d) if c["file"] == "src/hot.py"]
        check("★抽題端:同檔取到上限 2 題★", len(hot) == 2, str(hot))
        check("★抽題端:兩題出自不同提交★", len({c["commit"] for c in hot}) == 2, str(hot))
        one = [c for c in m.edit_cases(20, root=d) if c["file"] == "src/hot.py"]
        check("不帶上限時同檔只取一題(舊行為)", len(one) == 1, str(one))
        # 抽題端的改動片段去重:同一行先加、再刪、再加回,第一次與第三次的片段相同,只能算一題
        q = d / "src" / "dup.py"
        for body in ("alpha_value_line = 1\n", "", "alpha_value_line = 1\n"):
            q.write_text(body, encoding="utf-8")
            _sp.run(["git", "add", "src/dup.py"], cwd=d, capture_output=True)
            _sp.run(["git", "commit", "-qm", "dup step"], cwd=d, capture_output=True)
        dup = [c for c in m.edit_cases(20, per_file=3, root=d) if c["file"] == "src/dup.py"]
        check("★抽題端:同檔同改動片段只出一題(刪掉那次另算一題)★", len(dup) == 2, str(dup))
        check("抽題端:留下的兩題片段不同", len({c["delta"] for c in dup}) == 2, str(dup))
    finally:
        _sh.rmtree(d, ignore_errors=True)

    # 追加流程的預先過濾:名額已滿與重複的候選,連建池(每題兩次影響查詢)都不該做
    g = Path(tempfile.mkdtemp(prefix="gctl-gs-s2run-")) / "goldset.json"
    try:
        g.write_text(_json.dumps({"edit": [{"id": "E01", "file": "a.py", "delta": "d1", "commit": "s1", "split": "train"}],
                                  "labels": {"E01": {"N1.md": {"final": 1}}}, "search": []}), encoding="utf-8")
        m.edit_cases = lambda n, per_file=1, window=400: [
            {"file": "a.py", "delta": "d1x", "commit": "s1"},   # 同提交
            {"file": "a.py", "delta": "d2", "commit": "s2"},
            {"file": "a.py", "delta": "d1", "commit": "s9"},    # 同片段
            {"file": "a.py", "delta": "d3", "commit": "s3"},
            {"file": "a.py", "delta": "d4", "commit": "s4"},    # 名額已滿
            {"file": "b.py", "delta": "e1", "commit": "s5"}]
        built = []
        m.edit_pool = lambda f, dl: built.append((f, dl)) or ["N.md"]
        rc = m._run_append(10, per_file=3, gpath=g)
        out = _json.loads(g.read_text(encoding="utf-8"))
        check("追加流程跑完 rc0", rc == 0, f"rc={rc}")
        check("★預先過濾:只替該出的題建池★", built == [("a.py", "d2"), ("a.py", "d3"), ("b.py", "e1")], str(built))
        check("寫回的題庫 a.py 剛好 3 題", sum(1 for e in out["edit"] if e["file"] == "a.py") == 3, str(out["edit"]))
    finally:
        _sh.rmtree(g.parent, ignore_errors=True)


def t_must_see_ratchet():
    """★must-see 棘輪★:必看項(標2)的個數不准比上一筆 PASS 少,少一個就紅。

    為什麼是棘輪不是門檻:定數字一定被問「為什麼 0.75 不是 0.8」,而且 held 不該反覆看。
    ★語意也對——標 2 的意思就是「必看」,掉一個就是缺陷,沒有「掉 20% 以內可接受」。★
    今天 21 個 must-see 只有 7 個坐固定席、14 個靠排序撐;棘輪正好守這個:
    排序一動把某個 must-see 擠出前 k,立刻紅。

    ★對照列要同 goldset_rev★:換尺(補標/加題→labels 變)那一刻舊個數不能拿來比,
    否則會拿舊尺的數字擋新尺,變成恆紅。
    翻紅釘:把 must_ratchet 改成恆回 (True, "") → 第 2 條翻紅。"""
    _need_src("governance/eval")
    import json as _json
    root, gs = _mk_eval_fixture()
    m = _load_retrieval_eval(root)

    rev = m.goldset_rev(gs)
    check("rev 是穩定短 hash", isinstance(rev, str) and 6 <= len(rev) <= 16, rev)
    gs2 = _json.loads(_json.dumps(gs)); gs2["labels"].setdefault("S01", {})["新節點.md"] = {"final": 2}
    check("★labels 一變 rev 就變(換尺看得出來)★", m.goldset_rev(gs2) != rev, f"{rev} vs {m.goldset_rev(gs2)}")

    hist = [{"pass": True, "goldset_rev": rev, "verdicts": {"train": {"must_in_out_count": 10}}}]
    ok, msg = m.must_ratchet(hist, rev, "train", 9)
    check("★退步一個就擋★", ok is False and "10" in msg and "9" in msg, f"ok={ok} msg={msg}")
    ok2, _ = m.must_ratchet(hist, rev, "train", 10)
    check("持平放行", ok2 is True)
    ok3, _ = m.must_ratchet(hist, rev, "train", 12)
    check("進步放行", ok3 is True)
    ok4, msg4 = m.must_ratchet(hist, "別的rev", "train", 1)
    check("★換尺後不拿舊數字比(否則恆紅)★", ok4 is True and ("基線" in msg4 or "首次" in msg4), msg4)
    ok5, msg5 = m.must_ratchet([], rev, "train", 1)
    check("★沒有歷史時放行並註明建立基線★", ok5 is True and msg5 != "", msg5)
    hist_fail = [{"pass": False, "goldset_rev": rev, "verdicts": {"train": {"must_in_out_count": 99}}}]
    ok6, _ = m.must_ratchet(hist_fail, rev, "train", 1)
    check("★只拿 PASS 的當基線(FAIL 輪的數字不算數)★", ok6 is True)


def t_build_goldset_junk_filter():
    """★出卷器不准撿垃圾★:dotfile / vendor 壓縮檔選進 edit 題 = 候選池空 = 廢題。

    2026-08-22 實測:既有 20 題裡 4 題是廢題(E01 .gitignore、E11 governance/.gitignore、
    E16 vendor/3d-force-graph.min.js、E17 vendor/marked.min.js),候選池全空、labels 無鍵、
    eval 直接跳過 → train 名義 8 實際 6、held 名義 12 實際 10。
    ★所謂「樣本太小」有一半是出卷器的 git-log 掃法撿到垃圾,不是題庫真的小。★
    翻紅釘:把 _is_junk_edit_file 改成恆回 False → 前兩條翻紅。"""
    _need_src("governance/eval")
    import importlib.util
    repo = Path(GRAPHCTL).resolve().parent.parent
    spec = importlib.util.spec_from_file_location(
        "build_goldset_fx", repo / "governance" / "eval" / "build_goldset.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    j = m._is_junk_edit_file
    check("dotfile 排除(.gitignore)", j(".gitignore") is True)
    check("巢狀 dotfile 也排除", j("governance/.gitignore") is True)
    check("vendor 壓縮檔排除", j("scripts/vendor/marked.min.js") is True)
    check("任何 vendor/ 底下都排除", j("vendor/x.js") is True)
    check("★正常 code 檔不排除★", j("scripts/lumos") is False)
    check("★正常 py 不排除★", j("governance/eval/retrieval_eval.py") is False)
    check("★.min.js 但不在 vendor 也排除(壓縮檔沒有可讀 delta)★", j("web/app.min.js") is True)
    check("★規則範例資料夾排除★", j("configs/x/samples/good/r/src/a.kt") is True)
    check("★測試資料資料夾排除★", j("tests/fixtures/a.py") is True)
    check("★檔名剛好叫 samples 不算資料夾,不排除★", j("scripts/samples") is False)

    # ★裸跑防護不准被拿掉★:全量重建會清空累積數月的人工標註(2026-08-18 立)。
    # 這條釘死「沒帶 --force-full 就非 0 退出」,免得日後有人為了方便把它拔了。
    r = subprocess.run([sys.executable, str(repo / "governance" / "eval" / "build_goldset.py")],
                       capture_output=True, text=True, cwd=str(repo))
    check("★裸跑 build_goldset 必須擋(否則會清空既有標註)★", r.returncode != 0,
          f"rc={r.returncode} out={r.stdout[:150]}")
    check("擋下時要說得出替代路徑", "refresh_labels" in (r.stdout + r.stderr), (r.stdout + r.stderr)[:200])


def t_eval_ablation_gate():
    """★消融前置閘★:有未標候選就擋,免得「尺的偏見」被讀成「改動有害」。

    2026-08-22 真的踩過:一個檢索改動讓 edit train 未標從 4→9,多出的 5 個全計 0,
    分母才 48 → -5.4%,當時被讀成「改動有害」並據此撤回;實際是尺對「改善」有系統性
    偏見(改善→浮出新節點→沒標過→計 0→被罰)。
    ★本閘維持零容忍★——「不改尺」裁定 2026-08-26 已被翻(condensed 主尺上路,詳
    Projects/評測尺翻案_計劃),但本閘是 08-22 事故的根源修補,[S3c(反轉原裁)] 明裁
    不退場:condensed 不改變「消融結論要池完整才可下」。
    翻紅釘:把 ablation_blocked 改成恆回 False → 第 1、2 條翻紅。"""
    _need_src("governance/eval")
    root, gs = _mk_eval_fixture()
    m = _load_retrieval_eval(root)

    blocked, n, msg = m.ablation_blocked(gs, "held")
    check("有未標 → 擋", blocked is True and n > 0, f"blocked={blocked} n={n}")
    check("訊息講得出補標指令", "refresh_labels.py delta" in msg, msg[:200])
    check("★訊息要說清楚為什麼不能比★", "不是改動的效果" in msg or "尺的偏見" in msg, msg[:200])

    # 把該 split 觸及集全部標掉 → 應放行
    u = m.collect_unjudged(gs, "held")
    for cid, nodes in u["per_case"].items():
        gs["labels"].setdefault(cid, {})
        for nd in nodes:
            gs["labels"][cid][nd] = {"final": 0}
    blocked2, n2, _ = m.ablation_blocked(gs, "held")
    check("★補標後放行(閘會收斂,不是恆擋)★", blocked2 is False and n2 == 0, f"blocked={blocked2} n={n2}")


def t_eval_condensed_core():
    """評測尺翻案 [S1]/[S2]/[S3b]:condensed 於已判子列表計分、題級門檻、三方未標集合同源、
    pin_noise 三態語意不變。翻紅釘:把 _condense 的剔除改回「未標=0」→ 第 2 條翻紅。"""
    _need_src("governance/eval")
    root, gs = _mk_eval_fixture()
    m = _load_retrieval_eval(root)
    # search:窗內 [未標,未標,判2,判1](spec 驗證計劃修正後的例)
    gs["search"] = [{"id": "S01", "query": "zzz", "cat": "zh_short", "split": "held"}]
    # 10 節點窗、6 判(≥ceil(10/2)=5 過題級門檻):前兩名未標——spec 例的門檻合規版
    gs["labels"]["S01"] = {"Systems/B.md": {"final": 2}, "Systems/C.md": {"final": 1},
                           "Systems/D.md": {"final": 1}, "Systems/E.md": {"final": 0},
                           "Systems/F.md": {"final": 0}, "Systems/G.md": {"final": 0}}
    order = ["Systems/U1.md", "Systems/U2.md", "Systems/B.md", "Systems/C.md", "Systems/D.md",
             "Systems/E.md", "Systems/F.md", "Systems/G.md", "Systems/U3.md", "Systems/U4.md"]
    m._search_arms = lambda q: (list(order), list(order))
    rows = m.eval_search(gs, "held", k=2)
    r = rows[0]
    check("舊尺 nDCG@2:前兩名全未標→0.0(行為不變)", r["ranked_ndcg"] == 0.0, str(r))
    check("condensed nDCG@2=1.0(已判子列表 判2判1 領頭)", r["c_ranked_ndcg"] == 1.0, str(r))
    check("condensed MRR@10=1.0(第一個已判即相關)", r["c_ranked_mrr"] == 1.0, str(r))
    check("題級覆蓋率=6/10", r["ranked_cov"] == 0.6, str(r))
    # 三方集合同源([S1]①):condensed 剔除的=collect_unjudged 該題回報的
    unj = m.collect_unjudged(gs, "held")
    lab = m._labels_of(gs, "S01")
    dropped = {n for n in order if n not in lab}
    check("condensed 剔除集==collect_unjudged 未標集(同源斷言)",
          dropped == set(unj["per_case"].get("S01", [])), f"{dropped} vs {unj['per_case']}")
    # 題級門檻([S2]①):8 節點窗只判 1 個 < ceil(SEARCH_TOUCH/2)=5 → None 不進 macro(外家 1/8 抬分反例;門檻吃配置 k=10,r2 觀察修註)
    gs["labels"]["S01"] = {"Systems/B.md": {"final": 2}}
    big = [f"Systems/X{i}.md" for i in range(7)] + ["Systems/B.md"]
    m._search_arms = lambda q: (list(big), list(big))
    rows2 = m.eval_search(gs, "held", k=2)
    check("低覆蓋題(1/8)condensed 記 None", rows2[0]["c_ranked_ndcg"] is None, str(rows2[0]))
    check("低覆蓋題不進 macro(_macro 濾 None)", m._macro(rows2, "c_ranked_ndcg") is None, "")
    check("低覆蓋題舊尺照算(雙報期 gate 仍有值)", rows2[0]["ranked_ndcg"] is not None, str(rows2[0]))
    # s1-f3 釘:門檻用「配置窗寬 k」不是「窗實際長度」——候選只回 2 篇全已判,
    # 照 spec ceil(10/2)=5 仍不足 → None(len(window) 算法會誤判有效)
    gs["labels"]["S01"] = {"Systems/B.md": {"final": 2}, "Systems/C.md": {"final": 1}}
    m._search_arms = lambda q: (["Systems/B.md", "Systems/C.md"], ["Systems/B.md", "Systems/C.md"])
    rows3 = m.eval_search(gs, "held", k=2)
    check("短候選(2 篇全判<ceil(10/2))仍記 None(門檻吃配置 k 不吃窗長)",
          rows3[0]["c_ranked_ndcg"] is None, str(rows3[0]))
    # _labels_of 已判-only + 未標 pins 的 pin_noise([S1]④/[S3b]:fixture 強制含未標 pin)
    lab2 = m._labels_of(gs, "S01")
    check("_labels_of 不含未標鍵(已判-only)", "Systems/X0.md" not in lab2 and "Systems/B.md" in lab2, str(lab2))
    fake_pins = [{"node": "Systems/B.md"}, {"node": "Systems/未標席.md"}, {"node": "Systems/判零.md"}]
    lab3 = {"Systems/B.md": 2, "Systems/判零.md": 0}
    noise = sum(1 for x in fake_pins if x["node"] not in lab3 or lab3[x["node"]] == 0)
    check("pin_noise 三態:未標席+判0 席=2 條噪音(語意不隨 condensed 動)", noise == 2, str(noise))
    print("  ✓ t_eval_condensed_core")


def t_eval_condensed_switch():
    """評測尺翻案 [S3]:sticky metric_rev/恆等斷言/棘輪雙鍵+切換輪繼承。
    翻紅釘:_ratchet_base 拿掉 inherit 分支 → 第 4 條翻紅。"""
    _need_src("governance/eval")
    root, _gs = _mk_eval_fixture()
    m = _load_retrieval_eval(root)
    check("sticky:無 metric_rev 列→None", m._history_metric_rev([{"pass": True}]) is None, "")
    check("sticky:任一列帶→condensed-v1",
          m._history_metric_rev([{"metric_rev": "condensed-v1"}, {"pass": True}]) == "condensed-v1", "")
    hist = [{"pass": True, "goldset_rev": "aaa", "verdicts": {"all": {"must_in_out_count": 5, "pin_noise": 2}}}]
    ok, msg = m.must_ratchet(hist, "aaa", "all", 4, metric_rev="condensed-v1", inherit=True)
    check("切換輪繼承舊尺基線:5→4 被擋", ok is False and "繼承" in msg, f"{ok} {msg[:80]}")
    ok2, _ = m.must_ratchet(hist, "aaa", "all", 4, metric_rev="condensed-v1", inherit=False)
    check("非切換輪不繼承:無同鍵基線→放行建基線", ok2 is True, "")
    ok3, _ = m.pin_noise_ratchet(hist, "aaa", "all", 3, metric_rev="condensed-v1", inherit=True)
    check("噪音棘輪繼承:2→3 被擋", ok3 is False, "")
    # 恆等斷言:同值過/異值列差
    # ★2026-09-15 起恆等斷言吃限縮鍵 _*_eq(限縮到新尺也認可的題),不吃全題平均 _*_raw★
    # ——後者會讓兩組不同題目的平均互比,未標歸零也永遠不等(Issues/尺切換恆等斷言反覆不過 原因一)
    v = {"_rn_eq": 0.8, "_ln_eq": 0.4, "_fp_eq": 0.75, "_bp_eq": 0.5, "_gp_eq": 0.25,
         "condensed_search": {"ndcg": 0.8, "ndcg_legacy": 0.4},
         "condensed_edit": {"p": 0.75, "bm25_p": 0.5, "graph_p": 0.25}}
    eq, diffs = m._switch_equal(v)
    check("恆等斷言:全尺同值→過", eq is True and diffs == [], str(diffs))
    v["condensed_edit"]["p"] = 0.9
    eq2, diffs2 = m._switch_equal(v)
    check("恆等斷言:有差→列名不過(切換中止)", eq2 is False and any("fusion" in d for d in diffs2), str(diffs2))
    # code-r1 折修釘:beats 模組層可呼且 None 安全(s1-f1/f2);gate 門檻唯一實作+weak 語意(arch-f1)
    check("beats 模組層+None 安全(弱證據=判 False 不炸)",
          m.beats(None, 1, 1, 1) is False and m.beats(0.8, 0.8, 0.5, 0.5) is True, "")
    check("search gate helper:weak=不轉綠", m._search_gate_ok(20.0, 0.5, weak=True) is False
          and m._search_gate_ok(20.0, 0.5) is True, "")
    check("hook gate helper:None/weak=不轉綠", m._hook_gate_ok(None) is False
          and m._hook_gate_ok(0.75, weak=True) is False and m._hook_gate_ok(0.75) is True, "")
    print("  ✓ t_eval_condensed_switch")


def t_eval_switch_equal_same_question_set():
    """尺切換恆等斷言要比對「同一組題」(Issues/尺切換恆等斷言反覆不過 原因一)。

    症狀:新尺的題級門檻把候選不足的題整題丟出分母、舊尺照算,於是兩邊拿
    ★不同題目集算出來的平均★在比相不相等,永遠不等。2026-09-15 實跑重現:
    未標=0 但五組全不等;消融掉門檻後三組立刻相等。
    ★2026-09-15 收斂 r2 起改成從同一個交集算★:原本用一個 gate_key 逐鍵限縮,
    但顯示/閘門值改成取「各臂都有效」的交集之後,兩邊又變成不同批題;現在恆等鍵與
    被驗的新尺值一律從同一個子集算,同批題是結構保證。逐鍵限縮那支輔助函式已無人用、已刪。
    翻紅釘:把兩側同時無資料的分支改回 continue → 第 4 條翻紅。"""
    _need_src("governance/eval")
    root, _gs = _mk_eval_fixture()
    m = _load_retrieval_eval(root)
    # 三題:第三題被新尺判無效(c_* 是 None),舊尺照算
    rows = [{"ranked_ndcg": 0.9, "c_ranked_ndcg": 0.9},
            {"ranked_ndcg": 0.7, "c_ranked_ndcg": 0.7},
            {"ranked_ndcg": 0.1, "c_ranked_ndcg": None}]
    check("_macro 全算(含新尺丟掉的題)", m._macro(rows, "ranked_ndcg") == 0.5667,
          str(m._macro(rows, "ranked_ndcg")))
    _al = [r for r in rows if r.get("c_ranked_ndcg") is not None]
    check("★限縮到新尺也認可的題之後才是 0.8★", m._macro(_al, "ranked_ndcg") == 0.8,
          str(m._macro(_al, "ranked_ndcg")))
    check("★逐鍵限縮那支輔助函式已刪,不留死碼★", not hasattr(m, "_macro_on"),
          "還在=沒人用卻留著,而且它的測試會製造「有覆蓋」的假象")
    # 恆等斷言吃的是限縮後的值
    v = {"_rn_eq": 0.8, "_ln_eq": 0.4, "_fp_eq": 0.75, "_bp_eq": 0.5, "_gp_eq": 0.25,
         "condensed_search": {"ndcg": 0.8, "ndcg_legacy": 0.4},
         "condensed_edit": {"p": 0.75, "bm25_p": 0.5, "graph_p": 0.25}}
    eq, diffs = m._switch_equal(v)
    check("限縮後同值→恆等過", eq is True and diffs == [], str(diffs))
    v["condensed_edit"]["bm25_p"] = 0.9
    eq2, d2 = m._switch_equal(v)
    check("限縮後仍有差→照樣不過", eq2 is False and any("bm25" in x for x in d2), str(d2))
    check("★缺限縮鍵不得靜默當相等★", m._switch_equal({"condensed_search": {"ndcg": 0.8}})[0] is False, "")
    print("  ✓ t_eval_switch_equal_same_question_set")


def t_eval_touched_edit_covers_all_arms():
    """未標檢查要涵蓋三條排法各自的前 k(Issues/尺切換恆等斷言反覆不過 原因二)。

    症狀:edit 面用綜合/只比文字/只比圖三種排法各自截前 k 算分,但未標判定
    只看綜合那一條的前 k,另外兩條視窗裡的未標永遠不會被判定為未標、補標
    流程也碰不到 → 檢查說「未標=0」而那兩條其實有未標。
    翻紅釘:把 _touched_edit 改回只取 free[:k] → 第 2、3 條翻紅。"""
    _need_src("governance/eval")
    root, _gs = _mk_eval_fixture()
    m = _load_retrieval_eval(root)
    # 綜合分數高的在前;只比文字(L)與只比圖(in_deg)各有自己的贏家
    # 只比圖那條看的是 kind/hop(直接關聯=1.0,間接照 hop 衰減),不是入度
    res = [{"node": "A.md", "score": 0.9, "L": 0.1, "kind": "indirect", "hop": 3},
           {"node": "B.md", "score": 0.8, "L": 0.2, "kind": "indirect", "hop": 3},
           {"node": "C.md", "score": 0.1, "L": 0.9, "kind": "indirect", "hop": 3},   # 只比文字的第一名
           {"node": "D.md", "score": 0.05, "L": 0.0, "kind": "direct"}]              # 只比圖的第一名
    touched = m._touched_edit(res, k=2)
    check("綜合前 2 名在", "A.md" in touched and "B.md" in touched, str(touched))
    check("★只比文字的前 2 名也要在★", "C.md" in touched, str(touched))
    check("★只比圖的前 2 名也要在★", "D.md" in touched, str(touched))
    check("不重複", len(touched) == len(set(touched)), str(touched))
    # 固定席與參考道照舊全納入
    res2 = res + [{"node": "P.md", "score": 0.0, "pinned": True},
                  {"node": "L.md", "score": 0.0, "lane": "soft-guard"}]
    t2 = m._touched_edit(res2, k=1)
    check("固定席與參考道仍全納入", "P.md" in t2 and "L.md" in t2, str(t2))
    print("  ✓ t_eval_touched_edit_covers_all_arms")


def t_eval_edit_orders_single_source():
    """edit 面三條排法只有一份實作,未標判定與算分共用(code-r1 四席獨立命中)。

    出身:r1 外家/正確性/合約圖譜/架構對齊四席各自用不同反例命中同一件事——
    _touched_edit 把排序鍵複製了一份,而且複製當下就抄錯:綜合臂沿用上游順序
    (上游是 (-score, hop, node) 三鍵、rescued 又排在 free 之後),算分卻是
    (-score, node) 兩鍵,同分不同 hop 或被救回的候選會落在計分窗內卻不在觸及集。
    架構席另指出這違反本檔自己的「唯一實作」禁令。
    ★本測試釘的是「同一份輸入,兩邊算出的前 k 必須一致」——不是比對原始碼文字★。
    翻紅釘:讓 _touched_edit 的綜合臂改回沿用上游順序 → 第 2 條翻紅。"""
    _need_src("governance/eval")
    root, _gs = _mk_eval_fixture()
    m = _load_retrieval_eval(root)
    check("★排序鍵有單一來源 _edit_orders★", hasattr(m, "_edit_orders"), "兩邊各寫一份=會無聲漂移")
    # 同分不同 hop + rescued:四席反例的共同形狀
    res = [{"node": "B.md", "score": 0.7, "L": 0.1, "kind": "direct"},
           {"node": "A.md", "score": 0.7, "L": 0.2, "kind": "indirect", "hop": 1},
           {"node": "C.md", "score": 0.66, "L": 0.9, "kind": "indirect", "hop": 3}]
    for k in (1, 2, 3):
        touched = set(m._touched_edit(res, k=k))
        for name, order in m._edit_orders(res).items():
            top = {x["node"] for x in order[:k]}
            check(f"★k={k} {name} 的計分前 k 全在觸及集裡★", top <= touched,
                  f"漏掉 {sorted(top - touched)}(觸及集 {sorted(touched)})")
    # ★缺 score 要炸,不准靜默給 0★(2026-09-15 code-r3 正確性席折入):
    # 給預設值會把上游格式漂移變成靜默走樣,而這個排序決定的是驅動不可逆切換的視窗。
    # 翻紅釘:把 fusion 那條排序鍵改回 x.get("score", 0.0) → 這條翻紅。
    _bad = [{"node": "Z.md", "L": 0.1, "kind": "direct"}]   # 自由候選但沒有 score
    try:
        m._edit_orders(_bad)
        _raised = False
    except KeyError:
        _raised = True
    check("★自由候選缺 score 時排序要直接炸,不得靜默當 0★", _raised,
          "給了預設值=上游格式漂移會悄悄走樣,而這個視窗餵的是不可逆的尺切換判定")
    print("  ✓ t_eval_edit_orders_single_source")


def t_eval_switch_equal_no_data_is_not_equal():
    """兩側同時沒有可比資料時不得判恆等(code-r1 邊界席+正確性席獨立命中)。

    出身:限縮鍵與新尺值是對同一批列取平均,分母集合完全相同,所以沒有任何一題
    通過題級門檻時★兩邊必定同時變 None★;而恆等斷言對 (None, None) 是 continue,
    等於把「完全沒有可比資料」當成「經檢驗恆等」放行切換——★比舊寫法還寬鬆★
    (舊的全題平均幾乎必為非 None,同情境會被判有 vs 無而擋下)。
    翻紅釘:把 _switch_equal 對兩側皆 None 的處理改回 continue → 第 1、3、4 條翻紅(實測 3 條)。"""
    _need_src("governance/eval")
    root, _gs = _mk_eval_fixture()
    m = _load_retrieval_eval(root)
    v_none = {"_rn_eq": None, "_ln_eq": None, "_fp_eq": None, "_bp_eq": None, "_gp_eq": None,
              "condensed_search": {"ndcg": None, "ndcg_legacy": None},
              "condensed_edit": {"p": None, "bm25_p": None, "graph_p": None}}
    eq, diffs = m._switch_equal(v_none)
    check("★五個指標全無資料→不得判恆等★", eq is False and len(diffs) >= 1, f"{eq} {diffs}")
    # 訊息要講得出「不是數值不同,是根本沒得比」——驗語意不驗特定措辭
    check("差異訊息要區分得出「沒得比」與「值不同」",
          all("vs" not in d for d in diffs) and all("資料" in d for d in diffs), str(diffs))
    check("五個指標一條都不漏", len(diffs) == 5, str(diffs))
    # 部分無資料也不行
    v_part = dict(v_none); v_part.update({"_rn_eq": 0.8, "_ln_eq": 0.4, "_fp_eq": 0.75})
    v_part["condensed_search"] = {"ndcg": 0.8, "ndcg_legacy": 0.4}
    v_part["condensed_edit"] = {"p": 0.75, "bm25_p": None, "graph_p": None}
    eq2, d2 = m._switch_equal(v_part)
    check("★部分指標無資料也不得判恆等★", eq2 is False, str(d2))
    # 有資料且相等才算過(反向對照:證明上面不是靠改到永遠 False 換來的)
    v_ok = {"_rn_eq": 0.8, "_ln_eq": 0.4, "_fp_eq": 0.75, "_bp_eq": 0.5, "_gp_eq": 0.25,
            "condensed_search": {"ndcg": 0.8, "ndcg_legacy": 0.4},
            "condensed_edit": {"p": 0.75, "bm25_p": 0.5, "graph_p": 0.25}}
    check("反向對照:有資料且相等仍要判過", m._switch_equal(v_ok)[0] is True, "")
    print("  ✓ t_eval_switch_equal_no_data_is_not_equal")


def t_eval_eq_keys_are_wired_in():
    """限縮鍵有沒有真的被接上報告流程(code-r1 測試品質席 blocker)。

    出身:變異測試證明——把 report_goldset 裡五處賦值從限縮子集改回全題平均
    (函式本體不動),★82 支評測測試全綠★:本次修的缺陷若被撤回,沒有任何測試會發現。
    原因是舊測試只驗函式本身會不會算,不驗它有沒有被接上。
    ★本測試把受控的 rows 餵進真實的 report_goldset,驗它吐出來的 verdict★——
    改回全題平均時 _rn_eq 會從 0.8 變成 0.5667,直接翻紅。
    翻紅釘:把 report_goldset 裡五處恆等鍵改回 _macro(srows/erows) → 第 2、3、4 條翻紅
    (第 4 條也會紅:舊鍵與被改壞的限縮鍵變得相等;實測 3 條)。"""
    _need_src("governance/eval")
    root, _gs = _mk_eval_fixture()
    m = _load_retrieval_eval(root)
    # 第三題被新尺判無效(c_* 是 None):限縮=前兩題平均 0.8,全題=0.5667
    srows = [{"ranked_ndcg": 0.9, "c_ranked_ndcg": 0.9, "legacy_ndcg": 0.8, "c_legacy_ndcg": 0.8,
              "ranked_mrr": 1.0, "legacy_mrr": 1.0, "ranked_r10": 1.0, "legacy_r10": 1.0, "ranked_cov": 1.0},
             {"ranked_ndcg": 0.7, "c_ranked_ndcg": 0.7, "legacy_ndcg": 0.6, "c_legacy_ndcg": 0.6,
              "ranked_mrr": 1.0, "legacy_mrr": 1.0, "ranked_r10": 1.0, "legacy_r10": 1.0, "ranked_cov": 1.0},
             {"ranked_ndcg": 0.1, "c_ranked_ndcg": None, "legacy_ndcg": 0.1, "c_legacy_ndcg": None,
              "ranked_mrr": 0.0, "legacy_mrr": 0.0, "ranked_r10": 0.0, "legacy_r10": 0.0, "ranked_cov": 0.1}]
    _orig_s, _orig_e = m.eval_search, m.eval_edit
    try:
        m.eval_search = lambda gs, split=None, k=5: srows
        m.eval_edit = lambda gs, split=None, k=8: []
        _rep = m.report_goldset({"search": [], "edit": [], "labels": {}}, split=None)
    finally:
        m.eval_search, m.eval_edit = _orig_s, _orig_e
    v = _rep.get("verdict", _rep)   # 報告回外層包裝,判定在 verdict 鍵
    check("前置:報告流程有吐出限縮鍵", "_rn_eq" in v, str(sorted(v))[:200])
    check("★_rn_eq 是限縮值 0.8,不是全題平均 0.5667★", v.get("_rn_eq") == 0.8,
          f"拿到 {v.get('_rn_eq')}(全題平均會是 {m._macro(srows, 'ranked_ndcg')})")
    check("★_ln_eq 同理是 0.7 不是 0.5★", v.get("_ln_eq") == 0.7,
          f"拿到 {v.get('_ln_eq')}(全題平均會是 {m._macro(srows, 'legacy_ndcg')})")
    check("舊鍵仍是全題平均(兩者確實不同,證明這顆資料分得出來)",
          v.get("_rn_raw") == m._macro(srows, "ranked_ndcg") and v["_rn_raw"] != v["_rn_eq"], "")
    print("  ✓ t_eval_eq_keys_are_wired_in")

def t_eval_cross_arm_same_question_set():
    """★跨臂比較前要先對齊題目集★(2026-09-15 code-收斂 r1 正確性席 major)。

    出身:題級門檻用的是★配置的視窗寬度★(搜尋面固定 10)算出來的 5,不是那一題實際
    抓回幾個候選;而舊排序沒有數量上限、新排序明確只取前 10,同一題兩邊抓回的候選數
    天生不一樣。於是一題可能★在新排序那臂有效、在舊排序那臂無效★——就算整體未標=0。
    提升率原本拿兩個各自過濾的平均相除,等於★兩批不同題目在比★,實測可灌水一倍。
    切換之後 search 提升、held-out 不倒退、綜合勝只比文字、綜合勝只比圖,共四道閘
    直接吃這些值,而恆等斷言只管同一臂內新舊尺一致,完全攔不到這種跨臂落差。

    翻紅釘:把 search 或 edit 的 condensed 聚合改回各臂各自 _macro → 第 2 或第 4 條翻紅。"""
    _need_src("governance/eval")
    root, gs = _mk_eval_fixture()
    m = _load_retrieval_eval(root)
    # 造三題:①兩臂都有效 ②只有新排序有效(舊排序候選太少) ③只有舊排序有效
    srows = [
        {"id": "S1", "split": "held", "legacy_ndcg": 0.4, "ranked_ndcg": 0.6, "legacy_mrr": 0.4, "ranked_mrr": 0.6,
         "legacy_r10": 1, "ranked_r10": 1, "ranked_cov": 1.0,
         "c_legacy_ndcg": 0.4, "c_ranked_ndcg": 0.6, "c_ranked_mrr": 0.6, "c_ranked_r10": 1},
        {"id": "S2", "split": "held", "legacy_ndcg": 0.9, "ranked_ndcg": 0.9, "legacy_mrr": 0.9, "ranked_mrr": 0.9,
         "legacy_r10": 1, "ranked_r10": 1, "ranked_cov": 1.0,
         "c_legacy_ndcg": None, "c_ranked_ndcg": 0.9, "c_ranked_mrr": 0.9, "c_ranked_r10": 1},
        {"id": "S3", "split": "held", "legacy_ndcg": 0.8, "ranked_ndcg": 0.8, "legacy_mrr": 0.8, "ranked_mrr": 0.8,
         "legacy_r10": 1, "ranked_r10": 1, "ranked_cov": 1.0,
         "c_legacy_ndcg": 0.8, "c_ranked_ndcg": None, "c_ranked_mrr": None, "c_ranked_r10": None},
    ]
    def _e(fp, bp, gp, cfp, cbp, cgp):
        return {"id": "E", "split": "held", "n_free": 8, "n_pin": 0,
                "must_total": 1, "must_in_out": 1, "must_pinned": 1, "pin_noise": 0,
                "fusion_p": fp, "bm25_p": bp, "graph_p": gp, "out_top3_must": 1.0,
                "fusion_ndcg": fp, "bm25_ndcg": bp, "graph_ndcg": gp, "fusion_cov": 1.0,
                "c_fusion_p": cfp, "c_bm25_p": cbp, "c_graph_p": cgp,
                "c_fusion_ndcg": cfp, "c_bm25_ndcg": cbp, "c_graph_ndcg": cgp}
    erows = [_e(0.5, 0.4, 0.3, 0.5, 0.4, 0.3),      # 三臂都有效
             _e(0.9, 0.1, 0.1, 0.9, None, None),    # 只有綜合臂有效
             _e(0.2, 0.9, 0.9, None, 0.9, 0.9)]     # 綜合臂無效
    m.eval_search = lambda _gs, _sp=None, **kw: srows
    m.eval_edit = lambda _gs, _sp=None, **kw: erows
    import io, contextlib
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rep = m.report_goldset(gs, None, k_edit=8)
    cs, ce = rep["verdict"]["condensed_search"], rep["verdict"]["condensed_edit"]
    check("★search:兩臂的提升率只能拿兩邊都有效的題來算★",
          cs["valid_n"] == 1 and abs(cs["lift_pct"] - 50.0) < 0.05,
          f"valid_n={cs['valid_n']} lift={cs['lift_pct']}——各自過濾會得到 2 題與 25.0%")
    check("search:兩臂的平均要出自同一題(舊 0.4 / 新 0.6)",
          cs["ndcg_legacy"] == 0.4 and cs["ndcg"] == 0.6,
          f"舊={cs['ndcg_legacy']} 新={cs['ndcg']}")
    check("★edit:三臂互比前要對齊到三臂都有效的題★",
          ce["valid_n"] == 1 and ce["p"] == 0.5 and ce["bm25_p"] == 0.4 and ce["graph_p"] == 0.3,
          f"valid_n={ce['valid_n']} 綜合={ce['p']} 只比文字={ce['bm25_p']} 只比圖={ce['graph_p']}")
    check("edit:對齊後綜合臂仍勝過另外兩臂(沒有因為對齊而翻盤)",
          rep["verdict"]["fusion_vs_bm25"] is not None, "")
    # ★恆等斷言用的那組值,要跟它要驗的那組值出自同一批題★
    # (2026-09-15 收斂 r2 資安席:r1 把顯示/閘門值改成取交集,卻沒同步改恆等鍵,
    #  於是兩邊拿不同批題目——方向偏保守(誤判不相等擋下切換),但仍是折入引進的反向錯)
    v = rep["verdict"]
    check("★search 恆等鍵與它要比的新尺值同批題★",
          v["_rn_eq"] == 0.6 and v["_ln_eq"] == 0.4,
          f"_rn_eq={v['_rn_eq']} _ln_eq={v['_ln_eq']}——單臂過濾會得到 0.75/0.6(兩題)")
    check("★edit 三條恆等鍵也同批題★",
          v["_fp_eq"] == 0.5 and v["_bp_eq"] == 0.4 and v["_gp_eq"] == 0.3,
          f"{v['_fp_eq']}/{v['_bp_eq']}/{v['_gp_eq']}——單臂過濾會混進只有該臂有效的題")
    check("恆等斷言拿這組值判定時不會因為分母不同而誤判不相等",
          m._switch_equal(v)[0] is True, f"差異:{m._switch_equal(v)[1]}")
    print("  ✓ t_eval_cross_arm_same_question_set")


def _src_of(mod, needle):
    """數 needle 在模組原始碼裡出現幾次,跳過檔頭說明段(那裡提到檔名是敘述不是路徑)。"""
    import inspect
    lines = inspect.getsource(mod).split("\n")
    body = lines[1:] if lines and lines[0].startswith('"""') else lines
    start = 0
    for i, l in enumerate(body[:40]):
        if l.strip().endswith('"""') and i > 0:
            start = i + 1
            break
    return sum(1 for l in body[start:] if needle in l)


def t_eval_unjudged_check_honours_cli_k():
    """★不可逆的尺切換閘,它的未標檢查必須跟計分用同一個視窗★(code-r3 delta 回歸席)。

    出身:計分走 report_goldset(gs, sp, k_edit=args.k),消融閘走 ablation_blocked(..., k=args.k),
    唯獨切換判定那處呼叫 collect_unjudged 時★沒把 args.k 傳下去★,永遠用預設 8。
    帶 -k 12 跑時,第 9-12 名裡的未標候選會算進分數、卻不在未標檢查的視野內,
    於是「未標=0」可能是假的,而切換★切了不回頭★——這正是本分支要堵的漏洞的鏡像版本。
    現況不會觸發(唯一的生產呼叫點不帶 -k),但那是運氣不是守衛。
    翻紅釘(條號為實測值,2026-09-15 收斂 r1 測試品質席逐條核對):
      ①把那兩處的 k=args.k 拿掉 → ★第 4 條★翻紅(觀察到的視窗出現 8);前三條照樣過
      ②把歷史帳導向拿掉 → 前置直接擋下,根本不會跑到 main。"""
    _need_src("governance/eval")
    import io, contextlib, os, json as _json
    root, gs = _mk_eval_fixture()
    m = _load_retrieval_eval(root)
    p = root / "gs-k.json"
    p.write_text(_json.dumps(gs), encoding="utf-8")
    seen = []
    _orig = m.collect_unjudged
    def _spy(g, split=None, k=8):
        seen.append(k)
        return _orig(g, split, k=k)
    m.collect_unjudged = _spy
    # ★main() 會往評測歷史帳 append,不導向 fixture 就會寫進正式那一份★
    # (2026-09-15 code-r3 正確性席 blocker:實測跑一次全套就多一筆假紀錄進受版控的檔)。
    # 這裡用 assert 硬擋而不是 check:導向沒生效就★不准跑到 main★,不然測試翻紅時
    # 正式帳已經被寫髒了,擋在事後沒有意義。
    _hist = root / "fixture-history.jsonl"
    _real_hist = Path(GRAPHCTL).resolve().parent.parent / "governance" / "eval" / "retrieval-eval-history.jsonl"
    _real_before = _real_hist.read_bytes() if _real_hist.exists() else None
    _env_old = os.environ.get("LUMOS_EVAL_HISTORY")
    _argv = sys.argv
    try:
        os.environ["LUMOS_EVAL_HISTORY"] = str(_hist)
        # ★前置要驗「模組真的會解析到 fixture」,不是驗「我剛設的值等於我剛設的值」★
        # (2026-09-15 code-收斂 r1 正確性席 minor:原本那道 assert 讀的是自己上一行剛
        #  寫進去的環境變數,套套邏輯——擋得住「測試忘了導向」,擋不住「模組改成不理會
        #  這個變數」那類回歸,而後者才是會寫髒正式帳的那種)。
        # ★用 if...raise 不用 assert★(2026-09-15 收斂 r1 資安席):Python 的最佳化模式
        # 會把 assert 整行拿掉,守衛就消失了;這道前置是擋「寫髒正式治理帳」的最後一關,
        # 不能有「某種跑法下它不存在」這種狀態。
        if m._history_path() != _hist:
            raise RuntimeError(
                f"拒跑:模組把歷史帳解析到 {m._history_path()},不是 fixture,跑下去會寫進正式帳")
        sys.argv = ["retrieval_eval", "--goldset", str(p), "-k", "12"]
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            m.main()
    finally:
        sys.argv = _argv
        if _env_old is None:
            os.environ.pop("LUMOS_EVAL_HISTORY", None)
        else:
            os.environ["LUMOS_EVAL_HISTORY"] = _env_old
    _real_after = _real_hist.read_bytes() if _real_hist.exists() else None
    check("★正式的評測歷史帳一個位元都沒被動到★", _real_after == _real_before,
          "這支測試呼叫了 main(),沒導向 fixture 就會往受版控的真帳 append 假紀錄")
    check("★歷史帳路徑只有一個解析點★(新增寫入點不得自己組路徑)",
          _src_of(m, "retrieval-eval-history.jsonl") == 1,
          "檔內不只一處自己組歷史帳路徑——曾經有一條 --auto 路徑沒吃環境變數,"
          "測試把帳導向 fixture 之後它照樣寫進正式帳")
    check("fixture 帳有被寫到(證明導向真的生效,不是 main 根本沒寫)", _hist.exists(),
          "導向了卻沒產生 fixture 帳=main 沒走到寫帳那一步,上一條斷言會變成空過")
    check("main 真的呼叫到未標判定(不然這支測試等於空過)", len(seen) >= 1, f"一次都沒呼叫到")
    check("★每一次未標判定拿到的視窗都是 CLI 給的 12,不是預設 8★",
          all(k == 12 for k in seen), f"觀察到的 k={seen}——有 8 就是沒把 args.k 傳下去")
    print("  ✓ t_eval_unjudged_check_honours_cli_k")


def t_symbol_vocab_single_source_and_reach():
    """摘要符號詞彙表:①單一來源(不得兩份寫死)②抓錯字的正則伸得到含連字號的前綴
    ③PRIOR-ART/REVISIT 收進詞彙表(兩者都是紀律文件明文要求寫的)。

    出身(2026-09-15,Projects/標籤系統精簡_計劃 S10):原本 SYMBOL_RE 與 SYMBOL_NAMES
    是★兩份各自寫死的九值★,只改一份會讓「已收編」只有一半是真的;而抓錯字的
    SYMBOLISH_RE 只認連續大寫,★含連字號的前綴從一開始就不會被比對到★——
    所以把 PRIOR-ART 加進白名單是無效動作,測試若只斷言「寫了不報錯」會永遠空過。
    翻紅釘(條號為實測值,2026-09-15 收斂 r1 測試品質席逐條核對):
      ①把 SYMBOL_NAMES 改回獨立字面集合 → 第 1 條翻紅
      ②把 SYMBOLISH_RE 改回 ^([A-Z]{2,}): → ★第 5、6 條★翻紅
        (原本寫第 3 條是錯的——那條只看詞彙表集合本身,跟這個正則無關)"""
    m = _load_lumos_inproc()
    # ① 單一來源——★驗實際辨識行為,不掃原始碼文字★(code-r1 測試品質席:文字掃描擋不住
    # 「文字上仍引用該集合、推導時偷偷排除一個值」的變異,實測那樣改 8 條斷言全綠而行為已壞)
    _missed = [n for n in m.SYMBOL_NAMES if not m.SYMBOL_RE.match(n + ":x")]
    check("★詞彙表每一個值,搜尋的符號正則都認得出來★", _missed == [],
          f"認不出來的:{sorted(_missed)}(兩份表已經漂移)")
    _extra = m.SYMBOL_RE.match("NOTASYMBOL:x")
    check("不在表裡的不得被認成符號", _extra is None or _extra.group(1) in m.SYMBOL_NAMES, "")
    check("② 詞彙表含 PRIOR-ART 與 REVISIT",
          {"PRIOR-ART", "REVISIT"} <= set(m.SYMBOL_NAMES), str(sorted(m.SYMBOL_NAMES)))
    check("② 既有九值一個都沒少",
          {"KEY", "FLOW", "DEP", "TEST", "AUTH", "FLAG", "DECISION", "VERIFY", "CORE"}
          <= set(m.SYMBOL_NAMES), str(sorted(m.SYMBOL_NAMES)))
    # 2026-09-21:紀律範本改定位後,寫筆記要用 WHY/RULE/PITFALL/FACT 分類「程式碼推不推得出來」。
    # 範本叫人寫,工具卻不認,那幾行會被 lint 唸成打錯字、也不會被當成摘要行——規範等於空轉。
    # 這是照範本實際寫一行 FACT: 時當場撞到的,不是推測。翻紅釘:從表裡拿掉任一個 → 這條紅。
    check("② 詞彙表含範本新定的四個分類前綴",
          {"WHY", "RULE", "PITFALL", "FACT"} <= set(m.SYMBOL_NAMES),
          str(sorted(m.SYMBOL_NAMES)))
    # ③ 抓錯字的正則要伸得到含連字號的前綴——★不准空過★:打錯字的變體仍要被抓
    R = m.SYMBOLISH_RE
    check("★正則伸得到含連字號的前綴★", R.match("PRIOR-ART:x") is not None, "比對不到=加白名單是無效動作")
    check("★不空過:打錯字的含連字號變體仍被抓到★",
          R.match("PRIOR-ARTT:x") is not None
          and R.match("PRIOR-ARTT:x").group(1) not in m.SYMBOL_NAMES, "")
    check("正常前綴照舊抓得到", R.match("KEYY:x") is not None
          and R.match("KEYY:x").group(1) not in m.SYMBOL_NAMES, "")
    check("合法前綴不被當錯字", R.match("KEY:x").group(1) in m.SYMBOL_NAMES
          and R.match("REVISIT:2026-12-01 x").group(1) in m.SYMBOL_NAMES, "")
    check("不是符號宣告的行不誤抓(小寫/中文開頭)",
          R.match("key:x") is None and R.match("這是中文:x") is None, "")
    print("  ✓ t_symbol_vocab_single_source_and_reach")


def t_slots_see_prefix_and_links():
    """[S14] Projects/筆記格子寫法與過期檢查_計劃:SEE 進摘要前綴表;算計劃連結的程式也讀 SEE 行。
    翻紅釘:①從 SYMBOL_NAMES 拿掉 SEE → 第 1、2 條紅 ②_plan_system_links 只認 DEP: → 第 3 條紅
    ③_ns_check_line 拿掉 SEE 那段 → 「SEE 夾句子提交時擋」紅"""
    m = _load_lumos_inproc()
    check("SEE 在詞彙表裡", "SEE" in m.SYMBOL_NAMES, str(sorted(m.SYMBOL_NAMES)))
    R = m.SYMBOLISH_RE
    check("SEE: 不被 lint 當成打錯字", R.match("SEE:[[Systems/a]]").group(1) in m.SYMBOL_NAMES, "")
    text = ("---\ntype: project\nstatus: doing\nsummary: |-\n"
            "  SEE:[[Systems/甲]]、[[Systems/乙|別名]]\n"
            "  DEP:[[Systems/丙]]\n"
            "  WHY:提到 [[Systems/丁]] 不算連到\n---\n# x\n")
    n = m._note_from_text("Projects/x_計劃.md", text, 0)
    got = m._plan_system_links(n)
    check("★SEE 行的連結算進計劃連到的節點★", got == ["Systems/甲", "Systems/乙", "Systems/丙"], str(got))
    # SEE 夾句子:提交時擋(不然換個前綴就繞過「現況描述要帶來源」;代碼審 code-筆記格子第0步 r1 正確性席 C6)
    root = _ns_repo()
    _ns_note(root, summary="KEY:x\nSEE:Redis 連線上限是 200")
    _ns_stage(root)
    rc, out = _ns(root)
    check("★SEE 夾句子提交時擋★", rc == 1 and "SEE 只放連結" in out, out[-400:])
    _ns_reset(root)
    _ns_note(root, summary="KEY:x\nSEE:見")
    _ns_stage(root)
    rc, out = _ns(root)
    check("SEE 只有分隔字沒有連結也擋(跟 lint 同一判準)", rc == 1 and "SEE 只放連結" in out, out[-400:])
    _ns_reset(root)
    _ns_note(root, summary="KEY:x\nSEE:[[Systems/甲]]、[[Systems/乙]]")
    _ns_stage(root)
    rc, out = _ns(root)
    check("SEE 只放連結照過", rc == 0 and "SEE 只放連結" not in out, out[-400:])
    print("  ✓ t_slots_see_prefix_and_links")


def _slot_need_cell(prefixes, need, req, one_of, cond, enum):
    """範本表「必有鍵」那一格 → 填進四個投影(三選一、條件式、全必有與列舉值)。"""
    import re as _re
    for part in need.split("；"):
        if "三選一" in part:
            one_of.update({pf: tuple(_re.findall(r"`\[([^:\]`]+):", part)) for pf in prefixes})
        elif "另必有" in part:
            m = _re.search(r"`\[([^:\]]+):([^\]]+)\]` 另必有 `\[([^:\]]+):", part)
            cond.update((pf, m.group(1), m.group(2), m.group(3)) for pf in prefixes)
        else:
            for k, v in _re.findall(r"`\[([^:\]`]+):([^\]`]*)\]`", part):
                for pf in prefixes:
                    req.setdefault(pf, []).append(k)
                if "|" in v:
                    enum[k] = tuple(v.split("|"))


def _slot_template_projection(root):
    """紀律範本〈寫筆記時〉那張格子表 → 結構化投影(前綴 → 全必有、三選一、條件式、列舉值)。
    範本的寫法約定:三選一寫成「`A`、`B`、`C` 三選一」,條件式寫成「`[X:值]` 另必有 `[Y:]`」,列舉寫成 `[鍵:a` 加反斜線直線再接 `b]`(表格裡的直線要跳脫)。"""
    import re as _re
    tpl = (root / "scripts" / "templates" / "graph-discipline.md").read_text(encoding="utf-8")
    sec = tpl[tpl.index("### 寫筆記時"):tpl.index("### 鐵則")]
    req, one_of, cond, enum, special = {}, {}, set(), {}, {}
    rows = [ln for ln in sec.splitlines() if ln.startswith("| ") and not ln.startswith(("| 前綴", "|---"))]
    for ln in rows:
        cells = [c.strip() for c in _re.split(r"(?<!\\)\|", ln)[1:-1]]
        prefixes = _re.findall(r"`([A-Z-]+):`", cells[0])
        if prefixes == ["SEE"] or not prefixes:
            special[prefixes[0] if prefixes else cells[0]] = cells[2]
            continue
        _slot_need_cell(prefixes, cells[2].replace("\\|", "|"), req, one_of, cond, enum)
    return req, one_of, cond, enum, special


def t_slots_single_table():
    """[S11] Projects/筆記格子寫法與過期檢查_計劃:紀律範本那張格子表與程式裡的表一致(比結構化投影,不比 markdown);
    新文法的行照新表唸、舊寫法的行照舊判準;RULE 六個鍵在新文法的行走新解析器;[防回歸:無 理由] 算有防回歸。
    翻紅釘:①程式表或範本表任一邊改一個鍵 → 第 1~4 條紅 ②context_marker_warnings 拿掉新文法分流 → ⑤⑥紅
    ③parse_rule_fields 拿掉 slot_is_new 那段 → ⑦紅(新文法 retire 值含 [[連結]] 會被截斷)"""
    m = _load_lumos_inproc()
    root = _repo_root_for_discipline()
    req, one_of, cond, enum, special = _slot_template_projection(root)
    check("① 全必有鍵:範本 = 程式", {k: tuple(v) for k, v in req.items()} == dict(m._SLOT_REQUIRED),
          f"範本 {req} / 程式 {m._SLOT_REQUIRED}")
    check("② 三選一:範本 = 程式", one_of == dict(m._SLOT_ONE_OF), f"範本 {one_of} / 程式 {m._SLOT_ONE_OF}")
    check("③ 條件式必有:範本 = 程式", cond == set(m._SLOT_CONDITIONAL), f"範本 {cond} / 程式 {m._SLOT_CONDITIONAL}")
    check("④ 列舉值:範本 = 程式", enum == dict(m._SLOT_ENUM), f"範本 {enum} / 程式 {m._SLOT_ENUM}")
    check("④ SEE 列與作廢列都在範本", "[[連結]]" in special.get("SEE", "") and
          any("[被取代:]" in v and "[status:superseded]" in v for v in special.values()), str(special))
    import re as _re
    tpl = (root / "scripts" / "templates" / "graph-discipline.md").read_text(encoding="utf-8")
    sec = tpl[tpl.index("### 寫筆記時"):tpl.index("### 鐵則")]
    _keys = set(_re.findall(r"`\[([^:\]`\[]+):", sec)) - {"被取代"} | {"被取代"}
    check("④ 範本表與例子出現的每個鍵,程式都認得(白名單沒漏)", _keys <= set(m._SLOT_KEYS),
          f"程式不認得:{sorted(_keys - set(m._SLOT_KEYS))}")
    w = m.context_marker_warnings
    check("⑤ 冒號後什麼都沒寫的骨架行 lint 不唸", w("WHY:\nRULE:\nFACT:\nPITFALL:\nSEE:") == [], str(w("WHY:\nRULE:")))
    # ⑤ 新文法的行照新表唸
    got = w("WHY:決定改逐行 [出處:2026-10-01 對話]\nPITFALL:會漏 [出處:a] [根因:b] [防回歸:無 純設定錯]\n"
            "FLOW:a→b [來源:部署]")
    check("⑤ 新文法 WHY 缺 [因:] 要唸,[防回歸:無 理由] 算有防回歸",
          any("WHY" in x and "[因:]" in x for x in got) and not any("PITFALL" in x for x in got), str(got))
    check("⑤ 只帶 [來源:] 的 FLOW 不算新文法、不被新表多唸(有新文法才有的鍵才算)",
          not any("FLOW" in x for x in got), str(got))
    # ⑥ 舊寫法的行:照舊判準、不因新表多唸
    old = w("FLOW:a→b→c\nDEP:[[X]]\nFACT:上限 [來源:部署]\nWHY:[2026-09-21 Enzo 裁]改成程式碼為主\n"
            "RULE:[since:2026-09-21][retire:等 [[Systems/新閘]] 上線就撤]舊限制")
    check("⑥ 舊 FLOW/DEP/FACT/WHY 不被新表多唸", not any("筆記格子" in x for x in old), str(old))
    check("⑥ 舊 RULE 的值被截斷照舊唸(舊行 lint 結果不變)", any("截斷" in x for x in old), str(old))
    # ⑦ 新文法 RULE 走新解析器:值裡的 [[連結]] 讀完整
    f = m.parse_rule_fields("限制 [依據:人] [since:2026-10-01] [retire:人裁] [until:2027-01-01] [被取代:無 x] "
                            "[applies:看 [[Systems/甲]] 那段]")
    check("⑦ 新文法 RULE 的欄位走新解析器,值含 [[連結]] 不截斷", f.get("applies") == "看 [[Systems/甲]] 那段", str(f))
    print("  ✓ t_slots_single_table")


def t_slots_field_parser():
    """[S8] 欄位解析(第 0 步只給 lint 用;提交時的擋在第 1 步):成對方括號、反引號包值、可重複鍵、白名單外的方括號、
    全形冒號、行內程式碼、日期格式與未來日期(只在 commit_time 查)、空前綴、撤除條件與作廢的值。
    翻紅釘:①值的括號計層拿掉 → [[連結]] 那條紅 ②_SLOT_REPEATABLE 清空 → 兩個 [test:] 那條紅
    ③commit_time 判斷拿掉 → 「推送時不查未來日期」那條紅 ④條件式/列舉/機器式/三選一/recheck/作廢/度量閘任一判斷拿掉 → 對應那條紅"""
    import datetime as _dt
    m = _load_lumos_inproc()
    P, C = m.slot_parse, m.slot_check
    p = P("取代 [被取代:[[Systems/新]]] [applies:app/[id]/page.tsx] a[0:3] 與 [RFC:9110]")
    check("成對方括號整段讀進值", dict((k, v) for k, v, _e in p["fields"]) ==
          {"被取代": "[[Systems/新]]", "applies": "app/[id]/page.tsx"}, str(p))
    check("白名單外的方括號是正文", p["core"] == "取代 a[0:3] 與 [RFC:9110]", p["core"])
    check("不成對方括號算寫錯", any("方括號要成對" in x for x in
          C("PITFALL", 'x [出處:a] [根因:b] [repro:grep -c "\\[test:" f]')), "")
    check("值用反引號包起來就不數括號", C("PITFALL", 'x [出處:a] [根因:b] [repro:`grep -c "\\[test:" f`]') == [], "")
    check("可重複的鍵寫兩次照過", C("PITFALL", "x [出處:a] [根因:b] [test:t1] [test:t2]") == [], "")
    check("其他鍵寫兩次算寫錯", any("寫了兩次" in x for x in C("WHY", "x [出處:a] [出處:b] [因:c]")), "")
    check("全形冒號與冒號後空白也認得", C("WHY", "x [出處： 2026 對話] [因: y]") == [], "")
    check("行內程式碼裡的方括號不算欄位", C("WHY", "提到 `[因:]` 的寫法 [出處:a] [因:b]") == [], "")
    check("欄位寫在句子前面照樣認得", C("RULE", "[依據:人][since:2026-09-01][retire:人裁][until:2027-01-01]要人簽") == [], "")
    check("冒號後什麼都沒寫的骨架行不查", C("FLOW", "") == [] and C("DEP", "  ") == [], "")
    check("只有欄位沒有核心一句算缺", any("核心一句" in x for x in C("WHY", "[出處:a] [因:b]")), "")
    check("日期不是 YYYY-MM-DD 算寫錯", any("YYYY-MM-DD" in x for x in
          C("FACT", "x [來源:部署] [confirmed:20261001]")), "")
    today = _dt.date(2026, 10, 1)
    fut = "x [依據:人] [since:2026-10-03] [retire:人裁] [until:2027-01-01]"
    check("提交時:晚於今天加一天算寫錯", any("晚於今天" in x for x in C("RULE", fut, today=today, commit_time=True)), "")
    check("推送與 CI 不查未來日期(CI 跑在 UTC)", C("RULE", fut, today=today) == [], "")
    check("提交時:明天的日期容忍(台灣凌晨)", C("RULE", fut.replace("10-03", "10-02"), today=today, commit_time=True) == [], "")
    check("when-symbol 不帶路徑算寫錯", any("帶路徑" in x for x in
          C("RULE", "x [依據:人] [since:2026-09-01] [retire:when-symbol:foo]")), "")
    check("度量週數超過 8 算寫錯", any("1 到 8" in x for x in
          C("RULE", "x [依據:人] [since:2026-09-01] [retire:度量 note-shape.blocked < 3 近26週]")), "")
    check("度量寫對照過", C("RULE", "x [依據:人] [since:2026-09-01] [retire:度量 note-shape.blocked < 3 近8週]") == [], "")
    check("[被取代:d3] 認不出是哪篇的", any("單寫 d3" in x for x in
          C("WHY", "x [出處:a] [因:b] [status:superseded] [被取代:d3]")), "")
    check("[被取代:節點#dN] 與 [被取代:無 理由] 照過",
          C("WHY", "x [出處:a] [因:b] [status:superseded] [被取代:Projects/甲_計劃.md#d6]") == []
          and C("WHY", "x [出處:a] [因:b] [status:superseded] [被取代:無 限制已消失]") == [], "")
    # 值判斷逐項各一案(代碼審 code-筆記格子第0步 r1 正確性席 C4:原本這幾項拿掉都不會紅)
    base = "x [依據:人] [since:2026-09-01] "
    check("條件式:[retire:人裁] 沒有 [until:] 算缺", any("[until:]" in x for x in C("RULE", base + "[retire:人裁]")), "")
    check("列舉值:[依據:] 不在可選值裡算寫錯", any("只收" in x for x in
          C("RULE", "x [依據:老闆] [since:2026-09-01] [retire:人裁] [until:2027-01-01]")), "")
    check("列舉值:[來源:] 不在可選值裡算寫錯", any("只收" in x for x in C("FACT", "x [來源:程式碼] [confirmed:2026-09-01]")), "")
    check("散文撤除條件算寫錯", any("不是機器式" in x for x in C("RULE", base + "[retire:改用新閘之後撤]")), "")
    check("PITFALL 三選一都沒有算缺", any("三選一" in x for x in C("PITFALL", "x [出處:a] [根因:b]")), "")
    check("[recheck:] 寫不成週期要唸", any("recheck" in x for x in
          C("FACT", "x [來源:部署] [confirmed:2026-09-01] [recheck:每月]")), "")
    check("作廢沒寫 [被取代:] 要唸", any("[被取代:" in x for x in
          C("WHY", "x [出處:a] [因:b] [status:superseded]")), "")
    check("度量的閘不在已知閘清單算寫錯", any("已知閘" in x for x in
          C("RULE", base + "[retire:度量 no-such-gate.blocked < 3 近8週]")), "")
    _new = {k: m.slot_is_new(f"x [{k}:v]") for k in m._SLOT_NEW_ONLY}
    check("每個新文法專屬鍵都讓一行算新文法", all(_new.values()) and len(_new) == 7, str(_new))
    check("只有舊鍵的行不算新文法", not m.slot_is_new("x [since:2026-09-01] [retire:a] [來源:部署] [test:t]"), "")
    check("SEE 只放連結與分隔字照過,夾句子算寫錯",
          C("SEE", "[[A]]、[[B]]｜[[C]]") == [] and C("SEE", "[[A]] 是付款流程") != [], "")
    print("  ✓ t_slots_field_parser")


def t_rule_efficacy_wording_single():
    """[S1] Projects/筆記標籤_過時判定與按需載入_計劃:紀律範本只有一種 RULE 效力的說法(三欄齊加半年內確認),
    程式註解跟它一致。翻紅釘:把範本任一處改回「寫齊才有挑戰程式碼的效力」(不提 confirmed/半年)→ 紅。"""
    root = _repo_root_for_discipline()
    tpl = (root / "scripts" / "templates" / "graph-discipline.md").read_text(encoding="utf-8")
    import re as _re
    sents = [x for x in _re.split(r"[。\n]", tpl) if "挑戰程式碼的效力" in x]
    bad = [x for x in sents if not ("[confirmed:]" in x and "半年" in x and "[since:]" in x and "[retire:]" in x)]
    check("範本每一句講 RULE 效力的都是同一個說法(since/retire/confirmed 齊、半年內確認)",
          sents and not bad, "\n".join(bad))
    src = (root / "scripts" / "lumos").read_text(encoding="utf-8")
    i = src.index("SINCE_REF_RE = ")
    check("程式註解跟範本一致", "confirmed" in src[i - 1200:i] and "半年" in src[i - 1200:i], "")
    print("  ✓ t_rule_efficacy_wording_single")


def t_symbol_names_retire_if():
    """[S2] Projects/筆記標籤_過時判定與按需載入_計劃:摘要前綴表認得 RETIRE-IF,寫進摘要不再被當成打錯字。
    翻紅釘:從 SYMBOL_NAMES 拿掉 RETIRE-IF → 紅。"""
    v = mkvault()
    write(v, "Projects/甲_計劃.md", "type: project\nstatus: doing\nlands_in:\n  - Systems/X\nsummary: |-\n"
          "  RETIRE-IF: 連續兩個月零觸發就撤\n", body="# 甲\n")
    r = run(v, "lint", "Projects/甲_計劃")
    check("RETIRE-IF 不被當成打錯字", "非標準符號行" not in r.stdout, r.stdout)
    print("  ✓ t_symbol_names_retire_if")


def t_rule_superseded_keep_with_replacement():
    """[S5] Projects/筆記標籤_過時判定與按需載入_計劃:lint 對帶 [status:superseded] 的 RULE 唸「留著並寫 [被取代:]」,
    不再唸「整行刪掉」;有 [被取代:] 時不唸。decision-add 印出全域編號(被取代要寫 節點路徑#dN)。
    翻紅釘:superseded 訊息改回「整行刪掉」→ 第 1 條紅;rule_lifecycle_warnings 拿掉 `if not new` 分流 → 第 2 條紅。"""
    m = _load_lumos_inproc()
    a = m.rule_lifecycle_warnings("[since:2020-01-01][retire:改用新閘之後撤][status:superseded]舊限制")
    check("作廢的 RULE 唸留著並寫 [被取代:]", any("[被取代:" in x for x in a) and not any("整行刪掉" in x for x in a), str(a))
    b = m.rule_lifecycle_warnings("[since:2020-01-01][retire:改用新閘之後撤][status:superseded][被取代:無 不再需要]舊限制")
    check("有 [被取代:] 就不唸", not any("superseded" in x for x in b), str(b))
    v = mkvault()
    write(v, "Systems/D.md", "type: system\nstatus: doing\nsummary: |-\n  WHY:x\n", body="# D\n")
    r = run(v, "decision-add", "Systems/D", "改用新判法", "--decided", "2026-10-01")
    check("decision-add 印出全域編號", "Systems/D.md#d1" in r.stdout, r.stdout + r.stderr)
    print("  ✓ t_rule_superseded_keep_with_replacement")


_TAG_HEAD = "提醒:這次提交新寫的摘要行有"


def t_rule_lifecycle_warns_at_commit():
    """[S3] Projects/筆記標籤_過時判定與按需載入_計劃:新寫的 RULE 缺 since 或 retire,提交時印提醒、回傳碼不變;
    之前就在的舊 RULE 行不提醒。翻紅釘:_note_shape_eval 拿掉 _ns_tag_hints_collect 那行 → ①紅;_ns_rule_hints 不走 slot_check → ③紅。"""
    root = _ns_repo()
    _ns_note(root, summary="KEY:x\nRULE:大額退費要人工核可")
    _ns_stage(root)
    rc, out = _ns(root)
    check("①新寫的 RULE 缺 since/retire:提交時提醒", _TAG_HEAD in out and "[since:" in out, out[-600:])
    check("①只提醒:回傳碼不變(rc0)", rc == 0, out[-300:])
    ev = [e for e in _neg_events(root, "hinted") if e.get("check") == "tag-hints"]
    check("①記一筆 hinted(check=tag-hints、規則名、行數)", len(ev) == 1 and ev[0].get("rules") == ["W4"]
          and ev[0].get("lines", 0) >= 1, str(ev))
    _nh_commit(root, "old rule")
    _ns_note(root, summary="KEY:x\nRULE:大額退費要人工核可", body="正文多一行")
    _ns_stage(root)
    rc2, out2 = _ns(root)
    check("②舊 RULE 行(之前就在)不提醒", _TAG_HEAD not in out2 and rc2 == 0, out2[-400:])
    # ③範本教的新寫法也要唸(代碼審 code-筆記格子第0步 r1 正確性席 C1:原本新寫法缺鍵一個字都不唸)
    root = _ns_repo()
    _ns_note(root, summary="KEY:x\nRULE:大額退費要人工核可 [依據:人]\n"
                           "RULE:舊限制 [依據:人] [since:2026-09-01] [retire:人裁] [until:2027-01-01] [status:superseded]")
    _ns_stage(root)
    rc3, out3 = _ns(root)
    check("③新寫法缺 since/retire:提交時提醒", _TAG_HEAD in out3 and "[since:]" in out3 and "[retire:]" in out3, out3[-600:])
    check("③格子提醒的字樣跟 lint 同一個前綴", "筆記格子『RULE:』" in out3, out3[-600:])
    check("③新寫法作廢沒寫 [被取代:]:提交時提醒", "[被取代:" in out3 and rc3 == 0, out3[-600:])
    print("  ✓ t_rule_lifecycle_warns_at_commit")


def t_note_tags_hints_switch():
    """[S4] note_shape.tag_hints:off 不出提醒、doctor 講一句;壞值照 warn 並講一句;negation=off 時本案提醒照常。
    翻紅釘:_ns_tag_hints_prepare 不看 off → ①紅;_ns_tag_hints_doctor_lines 不接進 doctor → ②紅。"""
    m = _load_lumos_inproc()
    root = _ns_repo(cfg={"note_shape": {"tag_hints": "off"}})
    _ns_note(root, summary="KEY:x\nRULE:大額退費要人工核可")
    _ns_stage(root)
    rc, out = _ns(root)
    check("①tag_hints=off:不出提醒", _TAG_HEAD not in out and rc == 0, out[-400:])
    lines = m._note_shape_doctor_lines(root, root / "docs" / "kg-knowledge", ci=True)
    check("②off 時 doctor 講一句", any("tag_hints=off" in x for x in lines), str(lines))
    root = _ns_repo(cfg={"note_shape": {"tag_hints": "block"}})
    _ns_note(root, summary="KEY:x\nRULE:大額退費要人工核可")
    _ns_stage(root)
    rc, out = _ns(root)
    check("③壞值照 warn 並講一句", _TAG_HEAD in out and "看不懂" in out and rc == 0, out[-500:])
    lines = m._note_shape_doctor_lines(root, root / "docs" / "kg-knowledge", ci=True)
    check("③壞值 doctor 也講一句", any("tag_hints" in x for x in lines), str(lines))
    root = _ns_repo(cfg={"note_shape": {"negation": "off"}})
    _ns_note(root, summary="KEY:x\nRULE:大額退費要人工核可")
    _ns_stage(root)
    rc, out = _ns(root)
    check("④negation=off 時本案提醒照常", _TAG_HEAD in out, out[-400:])
    print("  ✓ t_note_tags_hints_switch")


def t_note_tags_hints_isolated():
    """[S7] 本案的提醒出錯只印一句,不影響否定現況句提醒與回傳碼。
    翻紅釘:拿掉 _ns_tag_hints_collect 的例外防護 → 替身直接炸出測試。"""
    def _boom(*a, **k):
        raise RuntimeError("boom")
    for label, name in (("判定", "rule_lifecycle_warnings"), ("讀設定", "_note_shape_tag_hints_parse")):
        for with_viol, want_rc in ((False, 0), (True, 1)):
            root = _ns_repo()
            _ns_note(root, summary="KEY:x\nRULE:大額退費要人工核可",
                     body=("新寫 `src/a.py:5`\n" if with_viol else "") + "前端頁面還沒做")
            _ns_stage(root)
            rc, out = _neg_inproc(root, **{name: _boom})
            check(f"{label}丟例外({'有' if with_viol else '沒有'}違規):只印沒跑完、rc{want_rc}、否定現況句提醒照常",
                  rc == want_rc and "筆記前綴提醒這次沒跑完(RuntimeError)" in out and _TAG_HEAD not in out
                  and _NEG_HEAD in out, out[-600:])
    print("  ✓ t_note_tags_hints_isolated")
