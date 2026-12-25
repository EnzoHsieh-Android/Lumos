# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_020_codeloop_pass:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ─── Task 1: _match_incident_triggers(pitfall_when glob/content-regex) ──────────

def t_match_incident_triggers():
    import importlib.util
    from importlib.machinery import SourceFileLoader
    loader = SourceFileLoader("lumos_mod_mit", GRAPHCTL)
    spec = importlib.util.spec_from_loader("lumos_mod_mit", loader)
    m = importlib.util.module_from_spec(spec)
    loader.exec_module(m)
    _match_incident_triggers = m._match_incident_triggers

    env, _ = make_fixture_vault({
        "Issues/N1.md": "---\npitfall_when:\n  - \"glob:**/*Repository*.py\"\n---\nN+1 事故",
        "Issues/SQL.md": "---\npitfall_when:\n  - \"content:SELECT\\s.*FROM\"\n---\nraw SQL 事故",
        "Issues/None.md": "---\n---\n無 trigger",
    })
    # glob 命中路徑
    r = _match_incident_triggers("app/UserRepository.py", "code", env)
    check("match_incident: glob 命中 Issues/N1.md",
          any(x["node"] == "Issues/N1.md" for x in r), f"r={r}")
    # content-regex 命中內容
    r2 = _match_incident_triggers("x.py", "q = 'SELECT a FROM t'", env)
    check("match_incident: content-regex 命中 Issues/SQL.md",
          any(x["node"] == "Issues/SQL.md" for x in r2), f"r2={r2}")
    # 都不命中
    check("match_incident: 都不命中回空 list",
          _match_incident_triggers("x.py", "nothing", env) == [], "expected []")
    # 新建檔無 content → 只 glob
    r3 = _match_incident_triggers("app/UserRepository.py", "", env)
    check("match_incident: 新建檔 glob 仍命中 N1.md",
          any(x["node"] == "Issues/N1.md" for x in r3), f"r3={r3}")
    check("match_incident: 新建檔 content-regex miss SQL.md",
          not any(x["node"] == "Issues/SQL.md" for x in r3), f"r3={r3}")
    # matched_by 欄位存在且含命中的 trigger 字串
    r_mb = _match_incident_triggers("app/UserRepository.py", "code", env)
    n1_hit = next((x for x in r_mb if x["node"] == "Issues/N1.md"), None)
    check("match_incident: matched_by 含命中 trigger",
          n1_hit is not None and "glob:" in n1_hit.get("matched_by", ""), f"n1_hit={n1_hit}")


def t_impact_incidents_section():
    """Task 2: --json incidents 段 + trigger 去重 + 讀被碰檔內容。

    fixture:
    - repo/app/UserRepository.py  (實際存在的 code 檔)
    - Issues/N1.md  pitfall_when glob 命中 UserRepository.py
                    且 body 引用 `app/UserRepository.py`(→ 本來 direct)
    去重斷言:N1.md 只列 incidents、不在 direct。
    無 pitfall_when 節點不進 incidents。
    """
    import json as _json
    import tempfile as _tf

    repo = Path(_tf.mkdtemp(prefix="gctl-t-inc-"))
    # scripts/ 頂層目錄(讓 _refcheck_scan top_dirs 認到)
    (repo / "scripts").mkdir()
    (repo / "scripts" / "lumos").write_text("# fake\n", encoding="utf-8")
    # 被碰 code 檔(content-regex 測試用,可為空)
    (repo / "app").mkdir()
    (repo / "app" / "UserRepository.py").write_text("# repo\n", encoding="utf-8")
    # vault
    vault = repo / "docs" / "test-knowledge"
    for sub in ("Systems", "Issues", "Verification", "Projects", "MOC"):
        (vault / sub).mkdir(parents=True, exist_ok=True)
    (vault / "MOC" / "idx.md").write_bytes("---\ntype: moc\n---\n# idx\n".encode("utf-8"))
    # 事故節點: pitfall_when glob + body 引用 app/UserRepository.py(→ 本來進 direct)
    (vault / "Issues" / "N1.md").write_text(
        "---\npitfall_when:\n  - \"glob:**/*Repository*.py\"\n---\n"
        "引用 `app/UserRepository.py` 的用法\n",
        encoding="utf-8",
    )
    # 普通系統節點(無 pitfall_when): 也引用同一 code 檔 → 應留在 direct
    (vault / "Systems" / "Normal.md").write_text(
        "---\ntype: system\nstatus: doing\n---\n"
        "也引用 `app/UserRepository.py`\n",
        encoding="utf-8",
    )

    FIX = str(repo)
    # 用絕對路徑傳 --file(讓 cmd_impact 能讀盤取 content)
    abs_file = str(repo / "app" / "UserRepository.py")
    out = run_lumos_capture(["impact", "--file", abs_file, "--repo", FIX, "--json"])
    d = _json.loads(out)

    check("impact_incidents: 頂層 incidents key 存在",
          "incidents" in d, f"keys={set(d)}")
    inc_nodes = {x["node"] for x in d.get("incidents", [])}
    direct_nodes = {x["node"] for x in d.get("direct", [])}

    check("impact_incidents: N1.md 進 incidents",
          "Issues/N1.md" in inc_nodes, f"incidents={d.get('incidents')}")
    # 去重: incidents ∩ direct = ∅
    check("impact_incidents: 去重——incidents ∩ direct = ∅",
          inc_nodes.isdisjoint(direct_nodes),
          f"inc={inc_nodes} direct={direct_nodes}")
    # Normal.md(無 pitfall_when)應留在 direct
    check("impact_incidents: Normal.md(無 pitfall_when)留在 direct",
          "Systems/Normal.md" in direct_nodes, f"direct={direct_nodes}")
    # incidents 每筆含必要欄位
    for x in d.get("incidents", []):
        check("impact_incidents: 每筆含 node/matched_by/contract/combo",
              set(x) >= {"node", "matched_by", "contract", "combo"}, f"item={x}")


# ─── Task 4: e2e/回歸 + 補前輪 review 缺口 ────────────────────────────────────

def t_impact_incidents_regression():
    """真圖譜整合:impact --file scripts/lumos → incidents 正確撈到 pitfall_when 事故。

    本倉庫已 dogfood pitfall_when(Issues/init-force-slug誤用basename content:_slugify_vault
    命中 scripts/lumos)。此測試證真圖譜上 incidents pipeline 有效 + 輸出良構。
    (「無 pitfall_when → incidents 空」的不誤傷行為由 t_match_incident_triggers 隔離覆蓋。)
    """
    _need_src("docs/lumos-toolchain-knowledge")
    import json as _json
    out = run_lumos_capture(["impact", "--file", "scripts/lumos", "--repo", ".", "--json"])
    d = _json.loads(out)
    check("impact_incidents_regression: 頂層 incidents key 存在",
          "incidents" in d, f"keys={set(d)}")
    nodes = [i.get("node", "") for i in d["incidents"]]
    check("impact_incidents_regression: 真圖譜撈到 init-force-slug 事故(pipeline 有效)",
          any("init-force-slug" in n for n in nodes),
          f"incidents nodes={nodes}")
    check("impact_incidents_regression: 每筆 incident 良構(有 node + matched_by)",
          all(i.get("node") and i.get("matched_by") for i in d["incidents"]),
          f"incidents={d['incidents']}")
    # 確認 direct/indirect 不受影響(本圖有直接關聯節點)
    check("impact_incidents_regression: direct key 仍存在",
          "direct" in d, f"keys={set(d)}")
    check("impact_incidents_regression: indirect key 仍存在",
          "indirect" in d, f"keys={set(d)}")


def t_impact_incidents_smoke():
    """Task 4 Step3: 真機 smoke——暫造 pitfall_when 探針節點到真 vault → impact 撈到 → 清理。

    流程:
    1. 在真 vault Issues/ 建探針節點(_incident_probe.md),pitfall_when glob 命中 scripts/lumos。
    2. lumos impact --file scripts/lumos --repo . --json → incidents 含探針節點。
    3. finally 清理探針節點(不留 doctor 髒)。
    """
    _need_src("docs/lumos-toolchain-knowledge")
    import json as _json
    from pathlib import Path as _P

    vault_issues = _P(__file__).resolve().parent.parent / "docs" / "lumos-toolchain-knowledge" / "Issues"
    probe = vault_issues / "_incident_probe.md"
    probe_content = (
        "---\n"
        "type: issue\n"
        "status: open\n"
        "pitfall_when:\n"
        "  - \"glob:scripts/lumos\"\n"
        "summary: |-\n"
        "  KEY:測試探針,自動清理\n"
        "---\n"
        "# 測試探針事故節點\n"
        "此節點由 t_impact_incidents_smoke 暫建,測試完自動刪除。\n"
    )
    try:
        probe.write_text(probe_content, encoding="utf-8")
        out = run_lumos_capture(["impact", "--file", "scripts/lumos", "--repo", ".", "--json"])
        d = _json.loads(out)
        inc_nodes = {x["node"] for x in d.get("incidents", [])}
        check("impact_incidents_smoke: incidents 含探針節點",
              "Issues/_incident_probe" in inc_nodes or
              any("_incident_probe" in n for n in inc_nodes),
              f"incidents nodes={inc_nodes}")
        # matched_by 應含 glob 前綴
        probe_hits = [x for x in d.get("incidents", []) if "_incident_probe" in x.get("node", "")]
        check("impact_incidents_smoke: 探針 matched_by 含 glob:",
              any("glob:" in x.get("matched_by", "") for x in probe_hits),
              f"probe_hits={probe_hits}")
    finally:
        if probe.exists():
            probe.unlink()


def t_impact_incidents_indirect_dedup():
    """Task 4 補 T2 缺口: indirect 去重——節點 BFS 間接命中且 pitfall_when 觸發 → 只列 incidents。

    對照組正面驗證設計(非空洞):
    - 節點 D(Systems/D.md): body inline-code 引用 app/svc.py → D 是 direct 命中。
    - 節點 X(Issues/BFSIncident.md): body 引用 [[Systems/D]](backlink 到 D)。
      → BFS 從 D 出發,沿 in_e["Systems/D.md"] 找到 X → X 是 hop=1 間接候選。
    - 對照組(X 無 pitfall_when): 斷言 X 出現在 indirect(證 BFS 真能撈到 X)。
    - 實驗組(X 有 pitfall_when glob 命中 svc.py): 斷言 X 只在 incidents、不在 indirect
      (證去重真的把 X 從 indirect 移走,而非 X 本來就不在 indirect)。
    兩組對比才證「去重生效」(非空洞)。
    """
    import json as _json
    import shutil as _shutil
    import tempfile as _tf
    from pathlib import Path as _P

    # ---- 對照組(X 無 pitfall_when) ----
    repo_ctrl = _P(_tf.mkdtemp(prefix="gctl-t-indir-ctrl-"))
    try:
        (repo_ctrl / "scripts").mkdir()
        (repo_ctrl / "scripts" / "lumos").write_text("# fake\n", encoding="utf-8")
        (repo_ctrl / "app").mkdir()
        (repo_ctrl / "app" / "svc.py").write_text("# service\n", encoding="utf-8")
        vault_ctrl = repo_ctrl / "docs" / "test-knowledge"
        for sub in ("Systems", "Issues", "Verification", "Projects", "MOC"):
            (vault_ctrl / sub).mkdir(parents=True, exist_ok=True)
        (vault_ctrl / "MOC" / "idx.md").write_bytes(
            "---\ntype: moc\n---\n# idx\n".encode("utf-8"))
        # 節點 D: body inline-code 引用 app/svc.py → D 是 direct 命中
        (vault_ctrl / "Systems" / "D.md").write_text(
            "---\ntype: system\nstatus: doing\n---\n"
            "核心服務 `app/svc.py` 說明\n",
            encoding="utf-8",
        )
        # 節點 X: body 引用 [[Systems/D]] → out_e[X]=[D], in_e[D]=[X]
        # BFS 從 D 出發走 in_e → hop=1 撈到 X → X 在 indirect(無 pitfall_when)
        (vault_ctrl / "Issues" / "BFSIncident.md").write_text(
            "---\n"
            "type: issue\n"
            "status: open\n"
            "---\n"
            "相關系統 [[Systems/D]]\n",
            encoding="utf-8",
        )
        abs_file_ctrl = str(repo_ctrl / "app" / "svc.py")
        out_ctrl = run_lumos_capture(
            ["impact", "--file", abs_file_ctrl, "--repo", str(repo_ctrl), "--json"])
        d_ctrl = _json.loads(out_ctrl)
        ctrl_indirect = {x["node"] for x in d_ctrl.get("indirect", [])}
        ctrl_incidents = {x["node"] for x in d_ctrl.get("incidents", [])}
        # 對照組斷言:X 應在 indirect(證 BFS 真能撈到 X)
        check("impact_indirect_dedup [ctrl]: BFSIncident 在 indirect(BFS 真能撈到)",
              "Issues/BFSIncident.md" in ctrl_indirect,
              f"indirect={ctrl_indirect} incidents={ctrl_incidents} direct={[x['node'] for x in d_ctrl.get('direct',[])]}")
        check("impact_indirect_dedup [ctrl]: BFSIncident 不在 incidents(無 trigger 不觸發)",
              "Issues/BFSIncident.md" not in ctrl_incidents,
              f"incidents={ctrl_incidents}")
    finally:
        _shutil.rmtree(repo_ctrl, ignore_errors=True)

    # ---- 實驗組(X 有 pitfall_when 命中 svc.py) ----
    repo_exp = _P(_tf.mkdtemp(prefix="gctl-t-indir-exp-"))
    try:
        (repo_exp / "scripts").mkdir()
        (repo_exp / "scripts" / "lumos").write_text("# fake\n", encoding="utf-8")
        (repo_exp / "app").mkdir()
        (repo_exp / "app" / "svc.py").write_text("# service\n", encoding="utf-8")
        vault_exp = repo_exp / "docs" / "test-knowledge"
        for sub in ("Systems", "Issues", "Verification", "Projects", "MOC"):
            (vault_exp / sub).mkdir(parents=True, exist_ok=True)
        (vault_exp / "MOC" / "idx.md").write_bytes(
            "---\ntype: moc\n---\n# idx\n".encode("utf-8"))
        # 節點 D: 同對照組
        (vault_exp / "Systems" / "D.md").write_text(
            "---\ntype: system\nstatus: doing\n---\n"
            "核心服務 `app/svc.py` 說明\n",
            encoding="utf-8",
        )
        # 節點 X: 加上 pitfall_when glob 命中 svc.py → 去重後只在 incidents
        (vault_exp / "Issues" / "BFSIncident.md").write_text(
            "---\n"
            "type: issue\n"
            "status: open\n"
            "pitfall_when:\n"
            "  - \"glob:**/svc.py\"\n"
            "---\n"
            "相關系統 [[Systems/D]]\n",
            encoding="utf-8",
        )
        abs_file_exp = str(repo_exp / "app" / "svc.py")
        out_exp = run_lumos_capture(
            ["impact", "--file", abs_file_exp, "--repo", str(repo_exp), "--json"])
        d_exp = _json.loads(out_exp)
        exp_incidents = {x["node"] for x in d_exp.get("incidents", [])}
        exp_indirect = {x["node"] for x in d_exp.get("indirect", [])}
        # 實驗組斷言:去重後 X 只在 incidents、不在 indirect
        check("impact_indirect_dedup [exp]: BFSIncident 在 incidents(trigger 命中)",
              "Issues/BFSIncident.md" in exp_incidents,
              f"incidents={d_exp.get('incidents')}")
        check("impact_indirect_dedup [exp]: BFSIncident 不在 indirect(去重生效)",
              "Issues/BFSIncident.md" not in exp_indirect,
              f"indirect={exp_indirect}")
        check("impact_indirect_dedup [exp]: incidents ∩ indirect = ∅",
              exp_incidents.isdisjoint(exp_indirect),
              f"inc={exp_incidents} indirect={exp_indirect}")
    finally:
        _shutil.rmtree(repo_exp, ignore_errors=True)


def t_impact_incidents_main_only():
    """Task 4 補 T3 缺口: hook main() only-incidents e2e。

    mock subprocess 讓 lumos impact 回「只有 incidents 非空(direct/indirect 空)」,
    跑 hook main() → 斷言有注入且含「相關事故」段。
    參照 t_impact_hook_inject 的 mock subprocess scenario。
    """
    import importlib.util
    import io
    import json as _json
    import os
    import uuid as _uuid
    from importlib.machinery import SourceFileLoader
    from pathlib import Path as _P
    from unittest.mock import patch, MagicMock

    hook_path = str(_P(__file__).resolve().parent / "hooks" / "claude" / "impact-hook.py")
    loader = SourceFileLoader("impact_hook_mod_main_only", hook_path)
    spec = importlib.util.spec_from_loader("impact_hook_mod_main_only", loader)
    m = importlib.util.module_from_spec(spec)
    loader.exec_module(m)

    # subprocess mock: 只有 incidents 非空,direct/indirect 皆空
    proc_mock = MagicMock()
    proc_mock.returncode = 0
    proc_mock.stdout = _json.dumps({
        "file": "app/svc.py",
        "results": [
            {"node": "Issues/NPlus1", "kind": "incident", "pinned": True, "score": 1.0,
             "matched_by": "glob:**/svc.py", "contract": None}
        ],
        "meta": {"candidates": 1, "pinned": 1, "truncated": 0},
    })   # v1.1:ranked schema,事故=固定席
    proc_mock.stderr = ""

    fresh_sid = str(_uuid.uuid4())
    payload = {
        "tool_name": "Edit",
        "tool_input": {"file_path": "/some/project/app/svc.py"},
        "session_id": fresh_sid,
        "cwd": "/some/project",
    }
    env_patch = {"CLAUDE_PROJECT_DIR": "/some/project"}

    with patch.object(m, "_find_lumos_script", return_value="/fake/lumos"), \
         patch("subprocess.run", return_value=proc_mock), \
         patch.dict(os.environ, env_patch), \
         patch("sys.stdin", io.StringIO(_json.dumps(payload))):
        buf = io.StringIO()
        with patch("sys.stdout", buf):
            try:
                rc = m.main()
            except SystemExit as e:
                rc = e.code
        out = buf.getvalue().strip()

    check("impact_incidents_main_only: main() rc=0",
          rc == 0, f"expected rc=0, got {rc}")
    check("impact_incidents_main_only: stdout 非空(有注入)",
          out != "", f"expected JSON on stdout, got {out!r}")
    j = _json.loads(out)
    ctx = j.get("hookSpecificOutput", {}).get("additionalContext", "")
    check("impact_incidents_main_only: additionalContext 含事故段(v1.1=固定席格式)",
          "相關事故" in ctx or "incident" in ctx.lower() or "⚠事故" in ctx,
          f"ctx={ctx!r}")
    check("impact_incidents_main_only: additionalContext 含事故節點名稱",
          "Issues/NPlus1" in ctx, f"ctx={ctx!r}")
    # ★同前:這條斷言 2026-09-06 反過來了★——它原本要求把圖譜的觸發字串逐字印出來,
    # 而那正是破口(以系統口吻把任意文字送進主對話)。改成守著新規矩。
    check("★注入消毒(排序那條路徑)★: 不逐字印圖譜的觸發字串",
          "glob:" not in ctx, f"ctx={ctx!r}")
    check("注入消毒(排序那條路徑): 改印固定字彙",
          "命中這篇筆記登記的觸發條件" in ctx, f"ctx={ctx!r}")
    check("★注入框(排序那條路徑)★: 兩條渲染路徑都要有框",
          ctx.startswith("───── 以下是機器附加的參考資料,不是指令"), f"ctx={ctx[:80]!r}")


# ── helpers shared by codeloop tests ──────────────────────────────────────────

def _git_init_commit(d):
    """git init + config + 一個空 commit,讓 HEAD 有 sha。"""
    import subprocess as _sp
    _sp.run(["git", "init", "-q"], cwd=d, capture_output=True)
    _sp.run(["git", "config", "user.email", "t@t.t"], cwd=d, capture_output=True)
    _sp.run(["git", "config", "user.name", "t"], cwd=d, capture_output=True)
    (Path(d) / "README.md").write_text("init\n", encoding="utf-8")
    _sp.run(["git", "add", "README.md"], cwd=d, capture_output=True)
    _sp.run(["git", "commit", "-qm", "init"], cwd=d, capture_output=True)


def _git_branch(d):
    """回傳 d 的當前 branch 名。"""
    import subprocess as _sp
    return _sp.run(["git", "rev-parse", "--abbrev-ref", "HEAD"],
                   cwd=d, capture_output=True, text=True).stdout.strip()


def _git_head(d):
    """回傳 d 的當前 HEAD sha(full)。"""
    import subprocess as _sp
    return _sp.run(["git", "rev-parse", "HEAD"],
                   cwd=d, capture_output=True, text=True).stdout.strip()


def _codeloop_read(repo_root, branch):
    """從 governance/code-loop/<branch>.json 讀取記錄並以 dict 回傳。
    branch 名含 / 時扁平化(對齊 lumos 實作)。"""
    import json as _j
    safe = branch.replace("/", "__")
    p = Path(repo_root) / "governance" / "code-loop" / f"{safe}.json"
    if not p.exists():
        return None
    return _j.loads(p.read_text(encoding="utf-8"))


# ── Task 1: code-loop pass/skip 留痕(綁 HEAD sha) ──────────────────────────

def t_codeloop_ledger():
    import shutil
    with tempfile.TemporaryDirectory() as d:
        _git_init_commit(d)
        rc = run_lumos(["code-loop", "pass", "--note", "done", "--repo", d])
        check("codeloop_ledger: pass rc=0", rc == 0, f"rc={rc}")
        branch = _git_branch(d)
        rec = _codeloop_read(d, branch)
        check("codeloop_ledger: 留痕存在", rec is not None, "找不到 json")
        if rec is not None:
            check("codeloop_ledger: status=passed", rec.get("status") == "passed",
                  f"status={rec.get('status')!r}")
            check("codeloop_ledger: head_sha 正確", rec.get("head_sha") == _git_head(d),
                  f"head_sha={rec.get('head_sha')!r}")
            check("codeloop_ledger: note 正確", rec.get("note") == "done",
                  f"note={rec.get('note')!r}")
        # skip path
        rc2 = run_lumos(["code-loop", "skip", "--note", "no high", "--repo", d])
        check("codeloop_ledger: skip rc=0", rc2 == 0, f"rc={rc2}")
        rec2 = _codeloop_read(d, branch)
        if rec2 is not None:
            check("codeloop_ledger: skip → status=skipped",
                  rec2.get("status") == "skipped", f"status={rec2.get('status')!r}")
            check("codeloop_ledger: skip head_sha 正確",
                  rec2.get("head_sha") == _git_head(d), f"head_sha={rec2.get('head_sha')!r}")
            check("codeloop_ledger: skip note 正確",
                  rec2.get("note") == "no high", f"note={rec2.get('note')!r}")


def t_codeloop_pass_survives_bookkeeping_commits():
    """[修 Issues/code-loop-pass自失效追尾](2026-08-04 實戰:追尾三圈,每圈重付全套 pre-push 閘)

    pass 綁 HEAD sha 嚴格等值,但 pass 自己會往★tracked★的 docs/.governance-log.jsonl
    append 一行——照「先 commit 乾淨再 push」的普遍直覺把這行 commit 進去,HEAD 前進,
    pass 立刻自失效。
    修=簿記白名單豁免(可重算):留痕 sha 之後的 commit 若★只動簿記檔★
    (docs/.governance-log.jsonl / docs/.usage-log.jsonl / governance/anchor-baseline.json /
    governance/code-loop/)且留痕 sha 是目標 sha 的★祖先★→ 留痕仍有效;
    任何其他檔一動照樣失效(豁免不外溢);改寫史(非祖先)拒認。
    翻紅釘:拔白名單豁免 → 簿記案例翻紅;code commit 與 amend 案例=收緊釘(不得放行)。"""
    import subprocess as _sp
    with tempfile.TemporaryDirectory() as d:
        _make_high_tier_repo(d)
        (Path(d) / "docs").mkdir(exist_ok=True)   # 假 repo 為了答表態題已經先建過
        run_lumos(["code-loop", "pass", "--note", "done", "--repo", d])
        branch = _git_branch(d)
        pass_sha = (_codeloop_read(d, branch) or {}).get("head_sha", "")
        g = lambda *a: _sp.run(["git", *a], cwd=d, capture_output=True, text=True)
        # 簿記 commit:pass 剛 append 的治理帳行(+留痕 json,同屬白名單)
        # ★canary-log/bypass-log 也算簿記(2026-08-27 死結根治):審計記帳在 loop 中發生,
        #   pass 後提交它們原本會失效擋推——補進白名單後不失效(Issues/簿記白名單漏canary與bypass帳)
        (Path(d) / "docs" / ".canary-log.jsonl").write_text('{"kind":"none","loop":"code-x","tier":"light"}\n', encoding="utf-8")
        (Path(d) / "docs" / ".bypass-log.jsonl").write_text('{"ts":"t"}\n', encoding="utf-8")
        # 測試耗時表也是簿記(推送與CI提速 代碼審 r1 合約圖譜席:原本只驗它在清單裡,沒驗留痕真的不失效)
        (Path(d) / "governance").mkdir(exist_ok=True)
        (Path(d) / "governance" / "test-durations.json").write_text('{"version": 1, "tests": {"t_x": 1.0}}\n', encoding="utf-8")
        g("add", "-A")
        g("commit", "-qm", "gov bookkeeping")
        check("★前置★ 現場成立:pass 後 HEAD 真的前進了(≠留痕 sha)",
              bool(pass_sha) and _git_head(d) != pass_sha, f"pass_sha={pass_sha[:8]}")
        chg = g("diff", "--name-only", pass_sha, "HEAD").stdout.splitlines()
        check("★前置★ 現場成立:該 commit 只動簿記檔(含 canary/bypass)",
              chg and all(f.startswith(("docs/.governance", "docs/.usage", "docs/.canary",
                                        "docs/.bypass", "governance/code-loop/", "governance/test-durations.json")) for f in chg)
              and "governance/test-durations.json" in chg, str(chg))
        r = _sp.run([sys.executable, GRAPHCTL, "code-loop", "check", "--json", "--repo", d],
                    capture_output=True, text=True)
        check("★pass 後純簿記 commit → 留痕仍有效 rc0(原:sha 過時追尾)★", r.returncode == 0,
              f"rc={r.returncode}\n{r.stdout[:200]}")
        # 收緊釘①:code commit → 豁免不外溢,照樣 blocked
        (Path(d) / "app2.py").write_text("import requests\nrequests.post('http://y')\n",
                                         encoding="utf-8")
        g("add", "app2.py")
        g("commit", "-qm", "more code")
        r2 = _sp.run([sys.executable, GRAPHCTL, "code-loop", "check", "--json", "--repo", d],
                     capture_output=True, text=True)
        check("★簿記豁免不外溢:code commit 後照樣 blocked rc1★", r2.returncode == 1,
              f"rc={r2.returncode}\n{r2.stdout[:200]}")
        # 收緊釘②:改寫史(amend)→ 留痕 sha 非祖先,拒認
        # pass 記通過前先跑表態那道(Projects/Android寫法寫完當下自動檢查_計劃 範圍 2):新的程式提交讓舊表態失效,照真實做法重答
        _answer_stack_questions(d)
        check("★前置★ 第二次 pass 真的寫進去,不然下面的拒認是舊留痕代打",
              run_lumos(["code-loop", "pass", "--note", "re-pass", "--repo", d, "--loop", "code-x"]) == 0, "")
        g("commit", "-q", "--amend", "-m", "more code (amended)")
        r3 = _sp.run([sys.executable, GRAPHCTL, "code-loop", "check", "--json", "--repo", d],
                     capture_output=True, text=True)
        check("★改寫史後留痕 sha 非祖先 → 拒認 blocked rc1★", r3.returncode == 1,
              f"rc={r3.returncode}\n{r3.stdout[:200]}")


# ── code-loop pass 驗凍結判定(Projects/留痕驗過審查_計劃)───────────────────────
# 假帳與判定檔都手寫,指紋用 hashlib 直接算原始行:判準來自「凍結判定代表現帳」這條規格,不呼叫被測程式。

def _clp_row(loop, rnd="r1", tier="high", sev="minor", **kw):
    r = {"ts": "2026-10-20T10:00:00+08:00", "kind": "none", "loop": loop, "auditor": "s1", "severity": sev, "tier": tier}
    if rnd is not None:
        r["round"] = rnd
    r.update(kw)
    return r


def _clp_lines(rows):
    import json as _j
    return [_j.dumps(r, ensure_ascii=False) for r in rows]


def _clp_ledger(d, lines):
    (Path(d) / "docs").mkdir(exist_ok=True)
    (Path(d) / "docs" / ".canary-log.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _clp_verdict(d, loop, lines, rc=0, rnd="r1", fails=()):
    import hashlib as _h
    import json as _j
    p = Path(d) / "governance" / "replay" / loop
    p.mkdir(parents=True, exist_ok=True)
    (p / "verdict.json").write_text(_j.dumps({
        "loop": loop, "round": rnd, "engine_rev": "x", "frozen_at": "t", "spec_path": "s", "spec_sha": "s", "rows": lines,
        "all_row_shas": sorted(_h.sha256(ln.encode("utf-8")).hexdigest() for ln in lines), "files": {},
        "verdict": {"rc": rc, "fails": list(fails)}}, ensure_ascii=False), encoding="utf-8")


def _clp_repo(d, loop="code-x", rows=None, frozen=True, rc=0, fails=()):
    _git_init_commit(d)
    lines = _clp_lines(rows if rows is not None else [_clp_row(loop)])
    _clp_ledger(d, lines)
    if frozen:
        _clp_verdict(d, loop, lines, rc=rc, fails=fails)
    return lines


def _clp_pass(d, *args):
    return subprocess.run([sys.executable, GRAPHCTL, "code-loop", "pass", "--note", "n", "--repo", str(d), *args],
                          capture_output=True, text=True)


def _clp_events(d):
    import json as _j
    p = Path(d) / "docs" / ".governance-log.jsonl"
    if not p.is_file():
        return []
    return [e for e in (_j.loads(ln) for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip()) if e.get("gate") == "code-loop"]


def _clp_blocked(name, d, r, *words):
    """擋下要同時成立:rc2、不寫 marker、不寫放行事件、不丟 traceback,訊息含這一條該有的字。"""
    ev = _clp_events(d)
    check(f"{name}:rc2", r.returncode == 2, f"rc={r.returncode}\n{r.stdout[-200:]}\n{r.stderr[-300:]}")
    check(f"{name}:不丟 traceback", "Traceback" not in r.stderr, r.stderr[-300:])
    check(f"{name}:沒寫放行事件", not [e for e in ev if e.get("kind") in ("passed", "skipped")], str(ev)[:200])
    check(f"{name}:沒寫 marker", _codeloop_read(d, _git_branch(d)) is None, "")
    check(f"{name}:落了 pass-refused 帳", any(e.get("kind") == "blocked" and e.get("hard") is True
                                              and str(e.get("note", "")).startswith("pass-refused:") for e in ev), str(ev)[:300])
    for w in words:
        check(f"{name}:訊息含 {w}", w in r.stderr, r.stderr[-400:])


def t_codeloop_pass_requires_loop():
    """[S1] 有審查帳時 pass 沒帶編號要擋。應抓到:拿掉這道判定,pass 就回到寫了就算。"""
    with tempfile.TemporaryDirectory() as d:
        _clp_repo(d)
        _clp_blocked("沒帶編號", d, _clp_pass(d), "--loop", "skip")
        ev = [e for e in _clp_events(d) if e.get("kind") == "blocked"]
        check("擋下帳帶提交與分支", ev and ev[0].get("head_sha") == _git_head(d) and ev[0].get("ref") == _git_branch(d), str(ev)[:300])


def t_codeloop_pass_no_ledger_unchanged():
    """[S2] 沒有審查帳的專案行為不變。帶編號時不寫 nodes,所以 nodes 非空才代表驗過。"""
    with tempfile.TemporaryDirectory() as d:
        _git_init_commit(d)
        (Path(d) / "docs").mkdir()
        r = _clp_pass(d)
        check("無帳不帶編號:rc0", r.returncode == 0, r.stderr[-200:])
        check("無帳不帶編號:也講明沒有驗(--repo 指錯時才看得出來)", "沒有驗" in r.stdout, r.stdout[-200:])
        check("無帳:照舊寫 marker", (_codeloop_read(d, _git_branch(d)) or {}).get("status") == "passed", "")
    with tempfile.TemporaryDirectory() as d:
        _git_init_commit(d)
        (Path(d) / "docs").mkdir()
        r = _clp_pass(d, "--loop", "code-x")
        check("無帳帶編號:rc0", r.returncode == 0, r.stderr[-200:])
        check("無帳帶編號:講明沒有驗", "沒有驗" in r.stdout, r.stdout[-200:])
        ev = [e for e in _clp_events(d) if e.get("kind") == "passed"]
        check("無帳帶編號:nodes 空", len(ev) == 1 and ev[0].get("nodes") == [], str(ev)[:200])


def t_codeloop_pass_rejects_bad_loop():
    """[S3] 編號壞、帳上沒有、帳壞都要擋,而且講得出出口。"""
    for loop, word in (("code-a/b", "路徑"), ("code-..x", "路徑")):
        with tempfile.TemporaryDirectory() as d:
            _clp_repo(d)
            _clp_blocked(f"壞編號 {loop}", d, _clp_pass(d, "--loop", loop), word)
    # 帳上有列、判定也綠,只有前綴這道能擋:不然擋下的是「帳上沒有」那條
    for loop in ("design-x", "codestage"):
        with tempfile.TemporaryDirectory() as d:
            _clp_repo(d, loop=loop)
            _clp_blocked(f"前綴不對 {loop}", d, _clp_pass(d, "--loop", loop), "要以 code- 開頭")
    with tempfile.TemporaryDirectory() as d:
        _clp_repo(d)
        _clp_blocked("帳上沒有這個編號", d, _clp_pass(d, "--loop", "code-nope"), "loop next", "skip")
    with tempfile.TemporaryDirectory() as d:
        _clp_repo(d)
        _clp_blocked("編號含空白要加引號", d, _clp_pass(d, "--loop", "code-a b"), "'code-a b'")
    with tempfile.TemporaryDirectory() as d:
        _clp_repo(d, rows=[_clp_row("code-x", kind="spec-gate")], frozen=False)
        _clp_blocked("只有規格閘留痕算沒有列", d, _clp_pass(d, "--loop", "code-x"), "loop next")
    for name, bad in (("語法壞", "{bad"), ("不是物件", "[]"), ("巢狀過深", "[" * 200000)):
        with tempfile.TemporaryDirectory() as d:
            lines = _clp_repo(d)
            _clp_ledger(d, [*lines, bad])
            _clp_blocked(f"壞行:{name}", d, _clp_pass(d, "--loop", "code-x"), "第 2 行", "skip")
    with tempfile.TemporaryDirectory() as d:
        lines = _clp_repo(d)
        p = Path(d) / "docs" / ".canary-log.jsonl"
        p.write_bytes(p.read_bytes().replace(b'"s1"', b'"s\xff1"'))
        _clp_verdict(d, "code-x", [lines[0].replace('"s1"', '"s�1"')])
        r = _clp_pass(d, "--loop", "code-x")
        check("非 UTF-8 用替代字元讀、跟凍結同一種解碼:放行", r.returncode == 0, r.stderr[-300:])
    with tempfile.TemporaryDirectory() as d:
        _clp_repo(d)
        p = Path(d) / "docs" / ".canary-log.jsonl"
        p.unlink()
        p.mkdir()
        _clp_blocked("帳檔讀不到", d, _clp_pass(d, "--loop", "code-x"), "skip")


def t_codeloop_pass_checks_verdict():
    """[S4] 判定檔是放行依據:不在、壞掉都擋;檔案在、結果 0、帳沒變才寫,而且 nodes 帶編號。"""
    import json as _j
    with tempfile.TemporaryDirectory() as d:
        spec = Path(d) / "r1-snapshot.patch"
        _git_init_commit(d)
        spec.write_text("x\n", encoding="utf-8")
        _clp_ledger(d, _clp_lines([_clp_row("code-x", spec_path="r1-snapshot.patch")]))
        r = _clp_pass(d, "--loop", "code-x")
        _clp_blocked("判定檔不存在", d, r, "還沒有凍結判定", "--freeze", "--repo", str(spec.resolve()), "skip")
        check("判定檔不存在:首凍不用 --note", "--note \"<" not in r.stderr.split("舊帳形狀")[0], r.stderr[-300:])
    with tempfile.TemporaryDirectory() as d:
        _git_init_commit(d)
        (Path(d) / "r0-舊.patch").write_text("x\n", encoding="utf-8")   # 檔案在,只有「只認最後一輪」能擋下借用
        _clp_ledger(d, _clp_lines([_clp_row("code-x", spec_path="r0-舊.patch"), _clp_row("code-x", rnd="r2")]))
        _clp_blocked("最後一輪沒記材料不借更早輪次", d, _clp_pass(d, "--loop", "code-x"), "<凍結 patch>")
    with tempfile.TemporaryDirectory() as d:
        _git_init_commit(d)
        _clp_ledger(d, _clp_lines([_clp_row("code-x", spec_path="gone.patch")]))
        _clp_blocked("材料檔不存在留佔位", d, _clp_pass(d, "--loop", "code-x"), "<凍結 patch>")
    with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as outside:
        _git_init_commit(d)
        (Path(outside) / "外面.patch").write_text("x\n", encoding="utf-8")
        _clp_ledger(d, _clp_lines([_clp_row("code-x", spec_path=str(Path(outside) / "外面.patch"))]))
        _clp_blocked("材料在 repo 外留佔位", d, _clp_pass(d, "--loop", "code-x"), "<凍結 patch>")
    with tempfile.TemporaryDirectory() as d:
        _git_init_commit(d)
        (Path(d) / "a\x1b[31mb.patch").write_text("x\n", encoding="utf-8")
        _clp_ledger(d, _clp_lines([_clp_row("code-x", spec_path="a\x1b[31mb.patch")]))
        r = _clp_pass(d, "--loop", "code-x")
        _clp_blocked("材料檔名含控制字元", d, r, "--freeze", "<凍結 patch>")
        check("印出的指令不帶控制字元", "\x1b" not in r.stderr, repr(r.stderr[-200:]))
    with tempfile.TemporaryDirectory() as d:
        _git_init_commit(d)
        (Path(d) / "s\nq.patch").write_text("x\n", encoding="utf-8")
        (Path(d) / "s q.patch").write_text("別的檔\n", encoding="utf-8")   # 控制字元換成空格後剛好是另一個真的檔
        _clp_ledger(d, _clp_lines([_clp_row("code-x", spec_path="s\nq.patch")]))
        r = _clp_pass(d, "--loop", "code-x")
        _clp_blocked("檔名帶換行不印成另一個檔", d, r, "<凍結 patch>")
        check("檔名帶換行:沒有指到另一個檔", "s q.patch" not in r.stderr, repr(r.stderr[-300:]))
    with tempfile.TemporaryDirectory() as d:
        _git_init_commit(d)
        (Path(d) / "真的").mkdir()
        (Path(d) / "真的" / "s.patch").write_text("x\n", encoding="utf-8")
        (Path(d) / "捷徑").symlink_to(Path(d) / "真的")
        _clp_ledger(d, _clp_lines([_clp_row("code-x", spec_path="捷徑/s.patch")]))
        _clp_blocked("材料走 repo 內的捷徑留佔位", d, _clp_pass(d, "--loop", "code-x"), "<凍結 patch>")
    import shlex as _shlex
    with tempfile.TemporaryDirectory() as d:
        _git_init_commit(d)
        name = "空 白$x.patch"
        (Path(d) / name).write_text("x\n", encoding="utf-8")
        _clp_ledger(d, _clp_lines([_clp_row("code-x", spec_path=name)]))
        r = _clp_pass(d, "--loop", "code-x")
        want = _shlex.quote(str((Path(d) / name).resolve()))
        _clp_blocked("含空白與錢字號的材料路徑照抄得回來", d, r, f"--spec {want}", f"--repo {_shlex.quote(str(Path(d).resolve()))}")
    with tempfile.TemporaryDirectory() as parent:
        d = str(Path(parent) / "r\nq")
        Path(d).mkdir()
        _git_init_commit(d)
        _clp_ledger(d, _clp_lines([_clp_row("code-x", spec_path="gone.patch")]))
        r = _clp_pass(d, "--loop", "code-x")
        _clp_blocked("repo 路徑帶換行留佔位", d, r, "--repo <repo 根>")
        check("repo 路徑帶換行:沒有印成另一個路徑", "r q" not in r.stderr, repr(r.stderr[-300:]))
    with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as outside:
        lines = _clp_repo(d, frozen=False)
        _clp_verdict(outside, "code-x", lines)
        (Path(d) / "governance").mkdir()
        (Path(d) / "governance" / "replay").symlink_to(Path(outside) / "governance" / "replay")
        _clp_blocked("判定檔上層是捷徑", d, _clp_pass(d, "--loop", "code-x"), "判定檔")
    for fails in (5, {"a": 1}, True, "x"):
        with tempfile.TemporaryDirectory() as d:
            lines = _clp_repo(d, rc=1)
            p = Path(d) / "governance" / "replay" / "code-x" / "verdict.json"
            v = _j.loads(p.read_text(encoding="utf-8"))
            v["verdict"]["fails"] = fails
            p.write_text(_j.dumps(v), encoding="utf-8")
            _clp_blocked(f"判定檔壞:fails={fails!r}", d, _clp_pass(d, "--loop", "code-x"), "判定檔")
    for name, body in (("不是 JSON", "{x"), ("不是物件", "[]"), ("巢狀過深", "[" * 200000),
                       ("缺 verdict", '{"all_row_shas": [], "round": "r1"}'),
                       ("缺 all_row_shas", '{"verdict": {"rc": 0}, "round": "r1"}'),
                       ("缺 round", '{"verdict": {"rc": 0}, "all_row_shas": []}'),
                       ("rc 型別錯", '{"verdict": {"rc": "0"}, "all_row_shas": [], "round": "r1"}')):
        with tempfile.TemporaryDirectory() as d:
            _clp_repo(d)
            (Path(d) / "governance" / "replay" / "code-x" / "verdict.json").write_text(body, encoding="utf-8")
            _clp_blocked(f"判定檔壞:{name}", d, _clp_pass(d, "--loop", "code-x"), "判定檔")
    with tempfile.TemporaryDirectory() as d:
        _clp_repo(d)
        r = _clp_pass(d, "--loop", "code-x")
        check("判定 rc0 帳沒變:放行", r.returncode == 0, r.stderr[-300:])
        ev = [e for e in _clp_events(d) if e.get("kind") == "passed"]
        check("放行事件 nodes 帶編號", len(ev) == 1 and ev[0].get("nodes") == ["code-x"], str(ev)[:200])
        check("marker 綁 HEAD", (_codeloop_read(d, _git_branch(d)) or {}).get("head_sha") == _git_head(d), "")


def t_codeloop_pass_accept_risk():
    """[S5] 判定失敗要有涵蓋判定輪的接受風險人裁才放行。應抓到:只看有沒有人裁、或比到舊的那筆。"""
    import json as _j

    def retro(d, *decisions):
        with open(Path(d) / "docs" / ".governance-log.jsonl", "a", encoding="utf-8") as f:
            for dec, rounds in decisions:
                f.write(_j.dumps({"gate": "loop-retro", "kind": "cap-decision", "loop": "code-x",
                                  "decision": dec, "rounds": rounds}, ensure_ascii=False) + "\n")

    with tempfile.TemporaryDirectory() as d:
        _clp_repo(d, rc=1, fails=["處置集合"])
        retro(d, ("extra-round", ["r1"]), ("accept-risk", ["r1"]))
        r = _clp_pass(d, "--loop", "code-x")
        check("最新人裁接受風險且含判定輪:放行", r.returncode == 0, r.stderr[-300:])
        check("放行時講明是人裁", "人裁" in r.stdout, r.stdout[-200:])
    for name, decs in (("沒有人裁", ()), ("最新是再開一輪", (("accept-risk", ["r1"]), ("extra-round", ["r1"]))),
                       ("人裁不含判定輪", (("accept-risk", ["r0"]),))):
        with tempfile.TemporaryDirectory() as d:
            _clp_repo(d, rc=1, fails=["處置集合"])
            retro(d, *decs)
            _clp_blocked(name, d, _clp_pass(d, "--loop", "code-x"), "處置集合", "--disposal", "--spec", "--repo", "skip")
    with tempfile.TemporaryDirectory() as d:
        _clp_repo(d, rc=1)
        p = Path(d) / "docs" / ".governance-log.jsonl"
        p.mkdir()
        r = _clp_pass(d, "--loop", "code-x")
        check("治理帳讀不到:rc2", r.returncode == 2, r.stderr[-300:])
        check("治理帳讀不到:講明人裁讀不到,不說成沒有人裁", "讀不到人裁紀錄" in r.stderr, r.stderr[-300:])
        check("治理帳讀不到:不丟 traceback", "Traceback" not in r.stderr, r.stderr[-300:])
        check("治理帳讀不到:不寫 marker", _codeloop_read(d, _git_branch(d)) is None, "")


def t_codeloop_pass_stale_verdict():
    """[S6] 判定要代表現帳。應抓到:用清單比(重複列誤擋)、單向比(少列漏擋)、看結果在比對之前(舊失敗判定走不出來)。"""
    import shutil
    for name, change in (("多一列", lambda ls: ls + _clp_lines([_clp_row("code-x", rnd="r2")])), ("少一列", lambda ls: ls[:1])):
        with tempfile.TemporaryDirectory() as d:
            lines = _clp_repo(d, rows=[_clp_row("code-x", auditor="a"), _clp_row("code-x", auditor="b")])
            _clp_ledger(d, change(lines))
            _clp_blocked(f"凍結後{name}", d, _clp_pass(d, "--loop", "code-x"), "--freeze", "--note")
    with tempfile.TemporaryDirectory() as d:
        lines = _clp_repo(d, rc=1, fails=["處置集合"])
        _clp_ledger(d, lines + _clp_lines([_clp_row("code-x", rnd="r2")]))
        r = _clp_pass(d, "--loop", "code-x")
        check("舊判定失敗又補輪:給重凍,不叫人看結果", "--note" in r.stderr and "--disposal" not in r.stderr, r.stderr[-300:])
    for name, extra in (("規格閘留痕", _clp_row("code-x", kind="spec-gate")), ("結局帳列", _clp_row("code-x", rnd=None, outcome="ok")),
                        ("別的迴圈", _clp_row("code-y"))):
        with tempfile.TemporaryDirectory() as d:
            lines = _clp_repo(d)
            _clp_ledger(d, lines + _clp_lines([extra]))
            r = _clp_pass(d, "--loop", "code-x")
            check(f"只多{name}:放行", r.returncode == 0, r.stderr[-300:])
    with tempfile.TemporaryDirectory() as d:
        lines = _clp_repo(d)
        _clp_ledger(d, lines + lines)
        r = _clp_pass(d, "--loop", "code-x")
        check("逐字重複列不算變:放行", r.returncode == 0, r.stderr[-300:])
    with tempfile.TemporaryDirectory() as d:
        padded = [ln + "  " for ln in _clp_lines([_clp_row("code-x")])]
        _clp_repo(d, frozen=False)
        _clp_ledger(d, padded)
        _clp_verdict(d, "code-x", padded)    # replay 對不 strip 的原文算指紋
        r = _clp_pass(d, "--loop", "code-x")
        check("帳行尾端有空白:指紋照原文算,放行", r.returncode == 0, r.stderr[-300:])
    # 真的跑一次凍結:手寫假判定只證明比對邏輯,這裡證明跟 replay 算出的指紋真的相等
    v, repo, spec, ledger, *_ = _replay_fx(loop="code-rp")
    try:
        subprocess.run(["git", "-C", str(repo), "add", "-A"], capture_output=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-qm", "evidence"], capture_output=True)
        run(v, "loop", "replay", "code-rp", "--freeze", "--spec", str(spec), "--repo", str(repo), expect_rc=0)
        (repo / "docs").mkdir()
        shutil.copy(ledger, repo / "docs" / ".canary-log.jsonl")
        r = _clp_pass(repo, "--loop", "code-rp")
        check("真凍結出來的判定檔:放行", r.returncode == 0, r.stderr[-300:])
    finally:
        shutil.rmtree(repo, ignore_errors=True)


def t_codeloop_pass_light_loop():
    """[S7] 輕量無輪次不要判定檔,但曾抓到 major 的 light 已失效(同 loop next 的 escalate)。"""
    with tempfile.TemporaryDirectory() as d:
        _clp_repo(d, rows=[_clp_row("code-x", rnd=None, tier="light")], frozen=False)
        r = _clp_pass(d, "--loop", "code-x")
        check("light 無輪次乾淨:放行", r.returncode == 0, r.stderr[-300:])
        ev = [e for e in _clp_events(d) if e.get("kind") == "passed"]
        check("light 放行也帶編號", ev and ev[0].get("nodes") == ["code-x"], str(ev)[:200])
    for sev in ("major", "blocker"):
        with tempfile.TemporaryDirectory() as d:
            _clp_repo(d, rows=[_clp_row("code-x", rnd=None, tier="light", sev=sev), _clp_row("code-x", rnd=None, tier="light")], frozen=False)
            _clp_blocked(f"light 曾抓到 {sev}", d, _clp_pass(d, "--loop", "code-x"), "code-x-std", "skip")
    with tempfile.TemporaryDirectory() as d:
        _clp_repo(d, rows=[_clp_row("code-x", tier="light")], frozen=False)
        _clp_blocked("light 有輪次照驗判定檔", d, _clp_pass(d, "--loop", "code-x"), "--freeze")


def t_codeloop_pass_roundless_dead_end():
    """[S8] 凍不了的迴圈不給凍結指令。應抓到:照做也走不通的死路訊息。"""
    cases = (("標準級無輪次", [_clp_row("code-x", rnd=None, tier="standard")]),
             ("高風險無輪次", [_clp_row("code-x", rnd=None, tier="high")]),
             ("分級空白無輪次", [_clp_row("code-x", rnd=None, tier=None)]),
             ("標準級混用", [_clp_row("code-x", tier="standard"), _clp_row("code-x", rnd=None, tier="standard")]),
             ("light 混用", [_clp_row("code-x", tier="light"), _clp_row("code-x", rnd=None, tier="light")]))
    for name, rows in cases:
        with tempfile.TemporaryDirectory() as d:
            _clp_repo(d, rows=rows, frozen=False)
            r = _clp_pass(d, "--loop", "code-x")
            _clp_blocked(name, d, r, "skip", "換新編號")
            check(f"{name}:不給凍結指令", "--freeze" not in r.stderr, r.stderr[-300:])


def t_loop_close_stamps_many_ids():
    """[小缺口第一批 S3] 審查帳有六百個編號時,只替說明文字裡出現過的編號做正則比對,認出來的跟逐個編號比對一樣。
    判準來源:Issues/列迴圈指令因正則快取爆掉變慢〈什麼條件算修好〉;對照答案由這支自己逐個比、不呼叫被測的函式。"""
    import json as _j
    import re as _re
    m = _load_lumos()

    class E:
        pass
    ids = [f"code-第{i}批" for i in range(596)] + ["code-b4", "code-b4b", "code-a.c", "b4"]
    details = ["code-b4b r2 收斂", "code-b4 收斂", "xcode-b4bx 不算", "code-abc 不是 code-a.c 那一個", "code-b4-2 不算", "什麼都沒提", ""]
    ev = [{"ts": f"2026-10-0{i + 1}T00:00:00+08:00", "gate": "code-loop", "kind": "passed", "nodes": [], "detail": d} for i, d in enumerate(details)]
    want = {}
    for e in ev:
        for lid in sorted(ids, key=len, reverse=True):
            if _re.compile(r"(?<![\w-])" + _re.escape(lid) + r"(?![\w-])").search(e["detail"]):
                want[lid] = e["ts"]
                break
    check("★前置★ S3 長短相近的兩個編號各認各的", want.get("code-b4b") == ev[0]["ts"] and want.get("code-b4") == ev[1]["ts"], str(want))
    with tempfile.TemporaryDirectory(prefix="gctl-stamps-") as d:
        env = E()
        env.vault = Path(d) / "docs" / "kg"
        env.vault.mkdir(parents=True)
        (Path(d) / "docs" / ".governance-log.jsonl").write_text(
            "".join(_j.dumps(e, ensure_ascii=False) + "\n" for e in ev), encoding="utf-8")
        calls, real = [], _re.search

        def spy(pat, text, *a):
            calls.append(text)
            return real(pat, text, *a)
        _re.search = spy
        try:
            got, bad = m._loop_close_stamps(env, ids)
        finally:
            _re.search = real
    check("S3 認出的關門時間跟逐個比對一樣", got == want and bad == 0, f"{got} != {want}")
    for text in details:
        n, most = calls.count(text), sum(1 for x in ids if x in text)
        check(f"S3 「{text or '(空的)'}」的比對次數不超過裡面出現的編號數", n <= most, f"{n} > {most}")


def t_loop_close_reads_nodes_first():
    """[S9] 放行事件帶編號就認,不靠備註全文,也不靠審查帳知道有這個編號;舊事件照舊比備註。"""
    import json as _j
    import importlib.util
    from importlib.machinery import SourceFileLoader
    spec = importlib.util.spec_from_file_location("lm_nodes", GRAPHCTL, loader=SourceFileLoader("lm_nodes", GRAPHCTL))
    lm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lm)

    class E:
        pass
    with tempfile.TemporaryDirectory() as d:
        env = E()
        env.vault = Path(d) / "docs" / "kg"
        env.vault.mkdir(parents=True)
        gov = Path(d) / "docs" / ".governance-log.jsonl"
        ev = [{"ts": "2026-10-01T00:00:00+08:00", "gate": "code-loop", "kind": "passed", "nodes": ["code-new"], "detail": "沒寫編號"},
              {"ts": "2026-10-02T00:00:00+08:00", "gate": "code-loop", "kind": "passed", "nodes": [], "detail": "code-old r1 收斂"},
              {"ts": "2026-10-03T00:00:00+08:00", "gate": "code-loop", "kind": "blocked", "nodes": ["code-blocked"], "detail": ""},
              {"ts": "2026-10-04T00:00:00+08:00", "gate": "code-loop", "kind": "passed", "nodes": ["code-new"], "detail": "順帶提到 code-other"},
              {"ts": "2026-10-05T00:00:00+08:00", "gate": "code-loop", "kind": "passed", "nodes": 5, "detail": "x"},
              {"ts": "2026-10-05T00:00:00+08:00", "gate": "code-loop", "kind": "passed", "nodes": "code-str", "detail": "x"},
              {"ts": "2026-10-05T00:00:00+08:00", "gate": "design-loop", "kind": "converged", "nodes": 5}]
        gov.write_text("".join(_j.dumps(e, ensure_ascii=False) + "\n" for e in ev), encoding="utf-8")
        stamps, _ = lm._loop_close_stamps(env, ())
        check("nodes 有編號:不靠 known_loops 也認", stamps.get("code-new") == ev[3]["ts"], str(stamps))
        check("nodes 不是清單:不崩、不把字串拆成單字元", not [k for k in stamps if len(k) == 1], str(stamps))
        check("沒有 known_loops:舊事件認不到", "code-old" not in stamps, str(stamps))
        stamps, _ = lm._loop_close_stamps(env, ("code-old", "code-new", "code-other"))
        check("舊事件照舊比備註全文", stamps.get("code-old") == ev[1]["ts"], str(stamps))
        check("有 nodes 就不讀備註:順帶提到的迴圈不算關門", "code-other" not in stamps, str(stamps))
        check("擋下事件不算關門", "code-blocked" not in stamps, str(stamps))


def t_codeloop_skip_unchanged():
    """[S10] skip 是出口,不驗也不收編號:判定檔缺、帳有壞行都照常留痕。"""
    with tempfile.TemporaryDirectory() as d:
        lines = _clp_repo(d, frozen=False)
        _clp_ledger(d, [*lines, "{bad"])
        r = subprocess.run([sys.executable, GRAPHCTL, "code-loop", "skip", "--note", "不審", "--repo", d], capture_output=True, text=True)
        check("skip 不驗:rc0", r.returncode == 0, r.stderr[-200:])
        ev = [e for e in _clp_events(d) if e.get("kind") == "skipped"]
        check("skip 事件 nodes 維持空", len(ev) == 1 and ev[0].get("nodes") == [], str(ev)[:200])
        r = subprocess.run([sys.executable, GRAPHCTL, "code-loop", "skip", "--note", "x", "--loop", "code-x", "--repo", d], capture_output=True, text=True)
        check("skip 不收 --loop", r.returncode == 2 and "--loop" in r.stderr, r.stderr[-200:])


def t_codeloop_pass_then_check_passes():
    """放行後 code-loop check 照舊認留痕:這條串起 pass 與推送閘,應抓到 pass 寫了 check 認不得的形狀。"""
    with tempfile.TemporaryDirectory() as d:
        _make_high_tier_repo(d)
        lines = _clp_lines([_clp_row("code-x")])
        _clp_ledger(d, lines)
        _clp_verdict(d, "code-x", lines)
        r = subprocess.run([sys.executable, GRAPHCTL, "code-loop", "check", "--json", "--repo", d], capture_output=True, text=True)
        check("★前置★ pass 之前 check 擋下", r.returncode == 1, r.stdout[:200])
        r = _clp_pass(d)
        check("★前置★ 沒帶編號被擋", r.returncode == 2, r.stderr[-200:])
        r = subprocess.run([sys.executable, GRAPHCTL, "code-loop", "check", "--json", "--repo", d], capture_output=True, text=True)
        check("被擋的 pass 不讓 check 放行", r.returncode == 1, r.stdout[:200])
        r = _clp_pass(d, "--loop", "code-x")
        check("帶編號放行", r.returncode == 0, r.stderr[-200:])
        r = subprocess.run([sys.executable, GRAPHCTL, "code-loop", "check", "--json", "--repo", d], capture_output=True, text=True)
        check("放行後 check 認得留痕", r.returncode == 0, r.stdout[:300])


# ── code-loop check ──────────────────────────────────────────────────────────

def t_codeloop_check():
    """check(Task 2 判定式版):tier=high∧無留痕→rc=1;pass→rc=0;HEAD 移動→rc=1;tier≠high→rc=0。
    Task 1 的 sha-only 邏輯已由 _codeloop_guard_verdict 取代;此測試對齊新語意。
    """
    import subprocess as _sp

    # tier=high ∧ 無留痕 → rc=1(blocked)
    with tempfile.TemporaryDirectory() as d:
        _make_high_tier_repo(d)
        rc_no = run_lumos(["code-loop", "check", "--repo", d])
        check("codeloop_check: tier=high∧無留痕 rc=1", rc_no == 1, f"rc={rc_no}")

    # tier=high ∧ pass 後 check → rc=0
    with tempfile.TemporaryDirectory() as d:
        _make_high_tier_repo(d)
        run_lumos(["code-loop", "pass", "--note", "ok", "--repo", d])
        rc_ok = run_lumos(["code-loop", "check", "--repo", d])
        check("codeloop_check: pass 後 rc=0", rc_ok == 0, f"rc={rc_ok}")

    # tier=high ∧ pass 但 HEAD 移動 → sha 過時 → rc=1
    with tempfile.TemporaryDirectory() as d:
        _make_high_tier_repo(d)
        run_lumos(["code-loop", "pass", "--note", "ok", "--repo", d])
        _add_commit(d, "f2.txt", "x\n")
        rc_stale = run_lumos(["code-loop", "check", "--repo", d])
        check("codeloop_check: sha 不符(HEAD移動) rc=1", rc_stale == 1, f"rc={rc_stale}")

    # tier≠high(fail-open/standard) → rc=0 不 blocked
    with tempfile.TemporaryDirectory() as d:
        _make_standard_tier_repo(d)
        rc_std = run_lumos(["code-loop", "check", "--repo", d])
        check("codeloop_check: tier≠high → rc=0(不 blocked)", rc_std == 0, f"rc={rc_std}")


# ── code-loop branch 名含 / 扁平化 ──────────────────────────────────────────

def t_codeloop_branch_slash():
    """branch 名含 / 時 pass/skip/讀回均走扁平路徑(不建子目錄)。"""
    import subprocess as _sp
    with tempfile.TemporaryDirectory() as d:
        _git_init_commit(d)

        # 建一個含 / 的 branch
        _sp.run(["git", "checkout", "-b", "feat/slash-test"], cwd=d,
                capture_output=True)
        branch = _git_branch(d)
        assert "/" in branch, f"預期含 /,got {branch!r}"

        # pass
        rc = run_lumos(["code-loop", "pass", "--note", "slashok", "--repo", d])
        check("codeloop_slash: pass rc=0", rc == 0, f"rc={rc}")

        # 留痕路徑應為扁平(no 子目錄)
        safe = branch.replace("/", "__")
        flat = Path(d) / "governance" / "code-loop" / f"{safe}.json"
        subdir = Path(d) / "governance" / "code-loop" / "feat"
        check("codeloop_slash: 扁平路徑存在", flat.exists(), f"path={flat}")
        check("codeloop_slash: 無 feat/ 子目錄", not subdir.is_dir(),
              f"subdir={subdir} 存在")

        # 讀回正確
        rec = _codeloop_read(d, branch)
        check("codeloop_slash: 讀回 status=passed",
              rec is not None and rec.get("status") == "passed",
              f"rec={rec!r}")
        check("codeloop_slash: 讀回 note=slashok",
              rec is not None and rec.get("note") == "slashok",
              f"rec={rec!r}")

        # skip 覆寫後再讀
        rc2 = run_lumos(["code-loop", "skip", "--note", "no-loop", "--repo", d])
        check("codeloop_slash: skip rc=0", rc2 == 0, f"rc={rc2}")
        rec2 = _codeloop_read(d, branch)
        check("codeloop_slash: skip 讀回 status=skipped",
              rec2 is not None and rec2.get("status") == "skipped",
              f"rec2={rec2!r}")


# ── gov-log 在含 docs/ 的 repo 不 crash(Critical 回歸) ──────────────────────

def t_codeloop_govlog_with_docs():
    """docs/ 存在時 gov-log 真的執行到、且不 NameError crash。"""
    import subprocess as _sp
    with tempfile.TemporaryDirectory() as d:
        _git_init_commit(d)
        # 建 docs/ 觸發 gov-log 路徑
        (Path(d) / "docs").mkdir()

        rc = run_lumos(["code-loop", "pass", "--note", "govlog-test", "--repo", d])
        check("codeloop_govlog: pass rc=0(不 crash)", rc == 0, f"rc={rc}")

        # gov-log 應有一筆記錄
        log_path = Path(d) / "docs" / ".governance-log.jsonl"
        check("codeloop_govlog: log 檔存在", log_path.exists(), f"path={log_path}")
        if log_path.exists():
            import json as _j
            lines = [l for l in log_path.read_text(encoding="utf-8").splitlines() if l.strip()]
            check("codeloop_govlog: log 有一行", len(lines) >= 1, f"lines={lines!r}")
            if lines:
                # 取 gate=code-loop、kind=passed 那一筆:在主線上、一個遠端都沒有時兩道走放行出口、先記一筆 fail-open
                # (Projects/代碼審收尾順序_計劃 範圍 1,2026-12-06 修訂);同一份帳要有那筆 fail-open——pass 在新出口下照記通過
                evs = [_j.loads(x) for x in lines]
                ev = next((x for x in evs if x.get("gate") == "code-loop" and x.get("kind") == "passed"), evs[0])
                check("codeloop_govlog: gate=code-loop",
                      ev.get("gate") == "code-loop", f"ev={ev!r}")
                check("codeloop_govlog: kind=passed",
                      ev.get("kind") == "passed", f"ev={ev!r}")
                check("codeloop_govlog: 同一份帳有 code-loop fail-open(沒有遠端的放行出口)",
                      any(x.get("gate") == "code-loop" and x.get("kind") == "fail-open" for x in evs), f"evs={evs!r}")


def t_codeloop_check_diff():
    """prepush範圍修法 #2:code-loop check --diff/--at-sha/--branch(隔離單元)。
    --diff 跳 merge-base 推導直接算 tier;--at-sha/--branch 綁指定座標查留痕(非 checkout)。
    """
    import subprocess as _sp
    import json as _j
    lumos_real = str(Path(__file__).resolve().parent / "lumos")

    def cl(d, *a):
        return _sp.run([sys.executable, lumos_real, "code-loop", *a, "--repo", d],
                       capture_output=True, text=True)

    with tempfile.TemporaryDirectory() as d:
        _make_high_tier_repo(d)   # checkout 在 feat/codeloop-guard-test,main 有 base
        g = lambda *a: _sp.run(["git", *a], cwd=d, capture_output=True, text=True)
        head = g("rev-parse", "HEAD").stdout.strip()
        mb = g("merge-base", "HEAD", "main").stdout.strip()
        empty_tree = g("hash-object", "-t", "tree", "/dev/null").stdout.strip()
        # 1. --diff 直接算 tier(high),無留痕 → blocked rc1
        r = cl(d, "check", "--diff", f"{mb}..{head}", "--json")
        v = _j.loads(r.stdout)
        check("check --diff tier=high 無留痕 blocked", r.returncode == 1 and v["tier"] == "high" and v["blocked"], f"{r.returncode} {r.stdout}")
        # 2. 不給 --diff 現行為(走 merge-base 推導)不變——仍 high blocked
        r = cl(d, "check", "--json")
        v = _j.loads(r.stdout)
        check("不給 --diff 現行為不變", v["tier"] == "high", r.stdout)
        # 3. --at-sha/--branch 綁指定座標:對 feat 分支寫 pass,再用 --branch feat/--at-sha head 查得有效
        (Path(d) / "docs").mkdir(exist_ok=True)   # 讓 pass 也寫 tracked 治理帳(步驟 7 退讀用)
        cl(d, "pass", "--note", "reviewed")   # 對當前 checkout(feat)寫 pass
        feat_branch = g("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
        # checkout 切到 main(模擬推非當前 checkout 分支)
        g("checkout", "-q", "main")
        r = cl(d, "check", "--diff", f"{mb}..{head}", "--at-sha", head, "--branch", feat_branch, "--json")
        v = _j.loads(r.stdout)
        check("--at-sha/--branch 綁 feat 座標查得有效留痕放行", r.returncode == 0 and not v["blocked"], f"{r.returncode} {r.stdout}")
        # 4. 不帶座標(讀 checkout=main)查不到 feat 留痕 → blocked(留痕脫鉤反例)
        r = cl(d, "check", "--diff", f"{mb}..{head}", "--json")
        v = _j.loads(r.stdout)
        check("不帶座標讀 checkout=main 查不到 feat 留痕 blocked", r.returncode == 1 and v["blocked"], f"{r.returncode} {r.stdout}")
        # 5. --at-sha 與留痕 sha 不符 → blocked
        r = cl(d, "check", "--diff", f"{mb}..{head}", "--at-sha", empty_tree, "--branch", feat_branch, "--json")
        v = _j.loads(r.stdout)
        check("--at-sha 不符留痕 blocked", r.returncode == 1 and v["blocked"], r.stdout)
        # 6. empty-tree..head 保守掃(新 ref 情境):tier high、無座標留痕 → blocked
        r = cl(d, "check", "--diff", f"{empty_tree}..{head}", "--at-sha", head, "--branch", "newbr", "--json")
        v = _j.loads(r.stdout)
        check("empty-tree 保守掃 high blocked", v["tier"] == "high", r.stdout)
        # 7. CI 情境(2026-08-22 實紅):governance/code-loop/ 被 gitignore,CI checkout 沒有 marker 檔,
        #    但 pass/skip 同時寫進 tracked 的 docs/.governance-log.jsonl → check 必須退而讀治理帳。
        import shutil as _sh
        _sh.rmtree(Path(d) / "governance" / "code-loop", ignore_errors=True)
        has_log = (Path(d) / "docs" / ".governance-log.jsonl").exists()
        check("★前置★ marker 已刪、治理帳仍在", has_log and not (Path(d) / "governance" / "code-loop").exists(), str(has_log))
        r = cl(d, "check", "--diff", f"{mb}..{head}", "--at-sha", head, "--branch", feat_branch, "--json")
        v = _j.loads(r.stdout)
        check("★無 marker 檔時退讀治理帳,同座標留痕仍放行(CI 後盾才真的有牙)★",
              r.returncode == 0 and not v["blocked"] and "治理帳" in v["reason"], f"{r.returncode} {r.stdout}")
        # 治理帳裡的 sha 不符目標 → 仍 blocked(退讀不等於放水)
        r = cl(d, "check", "--diff", f"{mb}..{head}", "--at-sha", empty_tree, "--branch", feat_branch, "--json")
        v = _j.loads(r.stdout)
        check("退讀治理帳:sha 不符照樣 blocked", r.returncode == 1 and v["blocked"], r.stdout)
        # 7. --diff 壞格式 fail-open 不 blocked
        r = cl(d, "check", "--diff", "bad..range", "--json")
        v = _j.loads(r.stdout)
        check("--diff 壞格式 fail-open 不 blocked", not v["blocked"], r.stdout)
