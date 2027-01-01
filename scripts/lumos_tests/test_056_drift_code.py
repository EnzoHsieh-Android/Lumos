# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_056_drift_code:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


def t_ci_drift_start_shapes():
    """CI 那步與健檢範本(兩段 shell 真的跑、lumos 是真的)的起點(推送閘接漂移檢查代碼審 r2 正確性席 F1、外家否決席 F2、
    邊界席 F2、架構席 F2):before 原樣交、帶 --push-remote origin --pushed-ref $GITHUB_REF,由 lumos 算——
    ①功能分支合過主線再推,before 找得到 → 不把主線上別人的轉正算進來;②新分支首推、頂端是合主線的合併提交 → 不擋;
    ③新分支首推一次帶多個提交、轉正在第一個 → 擋;④推主線本身(origin/main 已等於頂端)→ 候選都是被推的那條、跳過,
    用 before,轉正照擋、不會變成「沒有新東西」;⑤before 找不到、主線也找不到 → 退到頂端的父提交(沒有父從空樹),說明照實講。
    ①②③各先證明舊的 shell 補法在同一個輸入會算錯。

    翻紅釘:CI/範本改回 shell 補法 → ①②③紅;拿掉「跳過被推的那條」→ ④紅。
    """
    print("t_ci_drift_start_shapes")
    _need_src(".github/workflows/ci.yml")
    z = "0" * 40
    root, _bare, g = _dr_push_repo(guards=("G", "G2", "G3"))
    g("checkout", "-q", "-b", "feat")
    _nh_file(root, "notes/a.txt", "a\n")
    _nh_commit(root, "feat 無關")
    f1 = _na_head(root)
    g("push", "-q", "--no-verify", "origin", "feat")
    g("checkout", "-q", "main")
    _dr_settle(root, "G")
    _nh_commit(root, "M1 別人轉正")
    m1 = _na_head(root)
    g("push", "-q", "--no-verify", "origin", "main")
    g("checkout", "-q", "feat")
    g("merge", "-q", "--no-edit", "--no-verify", "main")
    f2 = _na_head(root)
    g("push", "-q", "--no-verify", "origin", "feat")
    g("checkout", "-q", "-b", "x", "main")
    _dr_settle(root, "G2")
    _nh_commit(root, "X1 自己轉正,預告句留著")
    _nh_file(root, "notes/x.txt", "x\n")
    _nh_commit(root, "X2 無關")
    x2 = _na_head(root)
    g("push", "-q", "--no-verify", "origin", "x")
    g("checkout", "-q", "main")
    bodies = _dr_ci_bodies()
    check("前置:ci.yml 與範本兩段都抽得出來,而且都帶推送參數", len(bodies) == 2 and all(
        '--push-remote origin --pushed-ref "$GITHUB_REF"' in b for _n, b in bodies), str(bodies))
    old = _dr_ci_run(root, _DR_OLD_CI_FALLBACK, f1, f2, "refs/heads/feat")[0]
    check("①前置:舊的 shell 補法在「合過主線、before 找得到」會擋", old == 1, f"rc={old}")
    old = _dr_ci_run(root, _DR_OLD_CI_FALLBACK, z, f2, "refs/heads/feat")[0]
    check("②前置:舊的 shell 補法在「新分支首推、頂端是合主線的合併提交」會擋", old == 1, f"rc={old}")
    old = _dr_ci_run(root, _DR_OLD_CI_FALLBACK, z, x2, "refs/heads/x")[0]
    check("③前置:舊的 shell 補法在「新分支首推多個提交、轉正在第一個」放行(只查最後一個提交)", old == 0, f"rc={old}")
    for name, body in bodies:
        rc, out = _dr_ci_run(root, body, f1, f2, "refs/heads/feat")
        check(f"①{name}:合過主線再推,從分岔點 M1 算,不擋", rc == 0 and m1[:12] in out, f"rc={rc} {out[-500:]}")
        rc, out = _dr_ci_run(root, body, z, f2, "refs/heads/feat")
        check(f"②{name}:新分支首推、頂端是合主線的合併提交,不擋", rc == 0 and m1[:12] in out, f"rc={rc} {out[-500:]}")
        rc, out = _dr_ci_run(root, body, "", x2, "refs/heads/x")
        check(f"③{name}:新分支首推(before 空的)一次帶多個提交、轉正在第一個 → 擋", rc == 1 and m1[:12] in out,
              f"rc={rc} {out[-500:]}")
    _dr_settle(root, "G3")
    _nh_commit(root, "M2 主線本身的轉正")
    m2 = _na_head(root)
    g("push", "-q", "--no-verify", "origin", "main")
    check("④前置:origin/main 已等於頂端,而且 M1..M2 有轉正(直接交給 lumos 會擋)",
          _nh_git(root, "rev-parse", "origin/main").stdout.strip() == m2 and _dr(root, "check", "--diff", f"{m1}..{m2}")[0] == 1, "")
    for name, body in bodies:
        rc, out = _dr_ci_run(root, body, m1, m2, "refs/heads/main")
        check(f"④{name}:推主線本身,用 before,轉正照擋(不會變成「沒有新東西」)", rc == 1 and "沒有新東西" not in out,
              f"rc={rc} {out[-500:]}")
    m = _load_lumos_inproc()
    empty = m._EMPTY_TREE_SHA
    first = _nh_git(root, "rev-list", "--max-parents=0", "HEAD").stdout.split()[0]
    s, why = m._push_range_start(root, "de" * 20, m2, "origin", "refs/heads/main")
    check("⑤before 找不到、主線也找不到 → 頂端的第一個父提交,說明寫「只查最後一個提交」", s == m1 and "只查最後一個提交" in why,
          f"{s} {why}")
    s, why = m._push_range_start(root, "de" * 20, first, "origin", "refs/heads/main")
    check("⑤頂端沒有父提交 → 空樹", s == empty and "空樹" in why, f"{s} {why}")
    s, why = m._push_range_start(root, z, first, "origin", "refs/heads/main")
    check("⑤全 0、主線找不到 → 空樹", s == empty and "空樹" in why, f"{s} {why}")
    s, why = m._push_range_start(root, z, m1, "origin", "refs/heads/x")
    check("⑤頂端已在主線上 → 沒有新東西(None)", s is None and "沒有新東西" in why, f"{s} {why}")


def t_drift_unknown_blocks_check_not_scan():
    """[S2] check 判不了(git 算不出範圍事件)→ 算要處理、印原因(block 模式 rc1)。

    乙那一半:條件指到的程式檔讀不出來 → check 擋、scan 列判不了且不寫帳。

    翻紅釘:判不了改成放行 → ①②紅;scan 把判不了當不成立 → ③紅。
    """
    print("t_drift_unknown_blocks_check_not_scan")
    import contextlib, io
    m = _load_lumos_inproc()
    root = _dr_repo(cfg={"drift_check": {"gate": "block"}})
    base = _na_head(root)
    _nh_node(root, "Pay", summary="FLOW:b")
    _nh_commit(root, "c")
    orig = m._drift_range_events
    m._drift_range_events = lambda *a, **k: None
    err = io.StringIO()
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            rc = m.cmd_drift_check(repo=str(root), diff_range=f"{base}..HEAD")
    finally:
        m._drift_range_events = orig
    check("①判不了:算要處理、rc1、印原因", rc == 1 and "判不了" in err.getvalue(), err.getvalue())
    # 乙那一半(圖譜一致 F3:原本只測甲的路徑):讀不出條件指到的程式檔 → check 擋、scan 列判不了且不寫帳
    root = _dr_repo(cfg={"drift_check": {"gate": "block"}})
    base = _na_head(root)
    _nh_file(root, "src/runner.py", "def start_up():\n    pass\n")
    _nh_node(root, "Pay", summary="FLOW:a", body="REVISIT:[when-symbol:src/runner.py::start_up][by:2099-12-31] 補測試")
    _nh_commit(root, "c")
    tip = _na_head(root)
    orig_cat, orig_ev = m._nodehome_cat_blobs, m._gate_event_or_warn
    events = []
    # 讀程式檔改用內容編號(乙代碼審 r3),所以認的是 runner.py 的內容編號,不是路徑
    runner = _nh_git(root, "rev-parse", "HEAD:src/runner.py").stdout.strip()
    m._nodehome_cat_blobs = lambda r, specs, **k: None if any(x == runner or "runner.py" in x for x in specs) \
        else orig_cat(r, specs, **k)
    m._gate_event_or_warn = lambda *a, **k: events.append(a)
    err, out = io.StringIO(), io.StringIO()
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            rc = m.cmd_drift_check(repo=str(root), diff_range=f"{base}..HEAD")
        n_check = len(events)
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            rs = m.cmd_drift_scan(m.Env(root / "docs" / "kg-knowledge"), at=tip, as_json=True)
    finally:
        m._nodehome_cat_blobs, m._gate_event_or_warn = orig_cat, orig_ev
    check("②乙的條件判不了:check 算要處理、rc1、指到那一行", rc == 1 and "判不了" in err.getvalue()
          and "Systems/Pay.md" in err.getvalue(), err.getvalue())
    import json as _j
    probs = [x["why"] for x in _j.loads(out.getvalue() or "{}").get("problems", [])]
    check("③乙的條件判不了:scan 列成判不了、rc0、不寫帳", rs == 0 and any("判不了" in w for w in probs)
          and len(events) == n_check, str(probs) + str(events))


def t_drift_exam_scores():
    """[S13](甲的部分)exam 依考法算擋到/點到/漏/誤列,status_replay 照 status_targets 改狀態,用 note_at_event 比對,
    略過機制①並印幾題、不認得的考法回 2,不寫任何帳或檔。

    翻紅釘:status_replay 不套 status_targets → ②E 題漏;note_at_event 不用 → ①A 題漏。
    """
    print("t_drift_exam_scores")
    import json as _j
    root = _dr_repo()
    vault = root / _DR_VAULT
    (vault / "Issues").mkdir(exist_ok=True)
    (vault / "Verification" / "長檔名守衛.md").write_text(_dr_guard_text("pending"), encoding="utf-8")
    _nh_file(root, f"{_DR_VAULT}/Issues/I.md", "---\ntype: issue\nstatus: open\n---\n# I\n[[Projects/退款_計劃]]\n")
    _nh_file(root, f"{_DR_VAULT}/Issues/OK.md", "---\ntype: issue\nstatus: open\n---\n# OK\n")
    _nh_commit(root, "base")
    g = vault / "Verification" / "長檔名守衛.md"
    g.write_text(g.read_text(encoding="utf-8").replace("status: pending", "status: pass"), encoding="utf-8")
    _nh_commit(root, "轉正")
    ev_commit = _na_head(root)
    tline = [i + 1 for i, l in enumerate(g.read_text(encoding="utf-8").split("\n")) if "TEST:還沒有" in l][0]
    _nh_git(root, "mv", f"{_DR_VAULT}/Verification/長檔名守衛.md", f"{_DR_VAULT}/Verification/短名.md")
    _nh_commit(root, "改短名")
    p = vault / "Projects" / "退款_計劃.md"
    p.write_text(p.read_text(encoding="utf-8").replace("status: doing", "status: done"), encoding="utf-8")
    _nh_commit(root, "收尾")
    close_commit = _na_head(root)
    gov = vault.parent / ".governance-log.jsonl"
    gov_before = gov.read_text(encoding="utf-8") if gov.exists() else ""
    exam = [
        {"id": "A", "exam_event": "commit", "note": "Verification/短名.md", "note_at_event": "Verification/長檔名守衛.md",
         "line": tline, "invalidating_commits": [ev_commit]},
        {"id": "E", "exam_event": "status_replay", "note": "Issues/I.md", "line": 3,
         "invalidating_commits": [close_commit], "status_targets": ["Projects/退款_計劃"]},
        # 只有記憶體重放抓得到:這個提交本身沒收尾計劃,真實範圍的 check 列不到 I(翻紅釘:不套 status_targets → 漏)
        {"id": "E2", "exam_event": "status_replay", "note": "Issues/I.md", "line": 3,
         "invalidating_commits": [ev_commit], "status_targets": ["Projects/退款_計劃"]},
        {"id": "N", "exam_event": "current_state", "note": "Issues/OK.md", "line": 3},
        {"id": "M", "exam_event": "mechanism1_experiment", "note": "x", "line": 1},
    ]
    ef = root / "exam.json"
    ef.write_text(_j.dumps(exam, ensure_ascii=False), encoding="utf-8")
    import subprocess as sp
    r = sp.run([sys.executable, GRAPHCTL, "drift", "exam", str(ef), "--repo", str(root), "--json"], capture_output=True, text=True)
    try:
        d = _j.loads(r.stdout)
    except ValueError:
        d = {}
    res = {x["id"]: x["result"] for x in d.get("rows", [])}
    check("①commit 題用 note_at_event 比對:擋到", res.get("A") == "擋到", r.stdout + r.stderr)
    check("②status_replay 照 status_targets:點到(含只有重放才抓得到的那題)",
          res.get("E") == "點到" and res.get("E2") == "點到", str(res))
    check("③current_state 非漂移題:沒誤列", res.get("N") == "沒誤列", str(res))
    check("④機制①略過並計數", d.get("skipped_mechanism1") == 1 and "M" not in res, str(d)[:300])
    check("⑤不寫治理帳", (gov.read_text(encoding="utf-8") if gov.exists() else "") == gov_before, "")
    ef.write_text(_j.dumps(exam + [{"id": "X", "exam_event": "亂寫", "note": "x", "line": 1}], ensure_ascii=False), encoding="utf-8")
    r2 = sp.run([sys.executable, GRAPHCTL, "drift", "exam", str(ef), "--repo", str(root)], capture_output=True, text=True)
    check("⑥不認得的考法回 2", r2.returncode == 2, r2.stdout + r2.stderr)


def t_doctor_drift_section():
    """[S14](甲的部分)doctor 開一段 Z 列 c1–c5 的筆數與前幾筆;沒有發現時整段不印(全靜默)。

    翻紅釘:拿掉 run_doctor 裡 Z 段 → ①紅;沒發現也印 → ②紅。
    """
    print("t_doctor_drift_section")
    v = mkvault()
    (v / "Issues").mkdir()
    r0 = run(v, "doctor")
    check("②沒有發現:沒有 [Z]", "[Z]" not in r0.stdout, r0.stdout[-500:])
    write(v, "Projects/Done_計劃.md", "type: project\nstatus: done", body="# D\n")
    write(v, "Issues/I.md", "type: issue\nstatus: open", body="# I\n[[Projects/Done_計劃]]\n")
    r = run(v, "doctor")
    check("①有 c2:印 [Z] 段與筆數、前幾筆", "[Z]" in r.stdout and "[c2]" in r.stdout and "Issues/I:" in r.stdout, r.stdout[-800:])


def t_drift_code_review_r1_regressions():
    """存量漂移守衛代碼審 r1 的回歸釘(每條先在舊碼上紅)。

    ①合約原文帶方括號標籤時做到一半的 settle 認得正式行 ②只認摘要裡的正式行 ③正式行與預告行同時在:拿掉預告行
    ④guards 欄在但是空的不算 c3 ⑤同名筆記時連帶待辦不猜第一篇、改看明確連結 ⑥scan --at 用那個提交自己的圖譜位置
    ⑦考卷形狀不對或缺欄位不崩 ⑧解不開的守衛紀錄算判不了 ⑨欄位發現用那一行的實際文字(引號寫法也表態得到)
    ⑩舊理由不借給另一篇還在的筆記 ⑪樹上的排序跟磁碟一致 ⑫考試誤報只排除同一篇同一種 ⑬只有判不了時訊息講判不了
    """
    print("t_drift_code_review_r1_regressions")
    import json as _j, pathlib, contextlib, io, subprocess as sp
    m = _load_lumos_inproc()
    Vp = pathlib.Path("docs/kg-knowledge")
    # ① 方括號標籤
    ls = ["---", "summary: |-", "  KEY:★INVARIANT★ 錯誤帶 [status:manual] 時要人工核可 [test:t_manual] [audit:opus/2026-09-20]", "---"]
    check("①合約原文帶方括號標籤:認得正式行", m._guard_formal_line(ls, 3, "錯誤帶 [status:manual] 時要人工核可", "t_manual") is not None, "")
    check("①別的測試名不算", m._guard_formal_line(ls, 3, "錯誤帶 [status:manual] 時要人工核可", "t_other") is None, "")
    # ② 只看摘要
    ls = ["---", "summary: |-", "  KEY:★INVARIANT-PLANNED★ 大額退費 [watch:Verification/G] [due:2099-12-31]",
          "valid_under: |-", "  KEY:★INVARIANT★ 大額退費 [test:t_refund]", "---"]
    check("②摘要以外的欄位裡的正式行不算", m._guard_formal_line(ls, 5, "大額退費", "t_refund") is None, "")
    # ③ 正式行與預告行同時在
    v = mkvault()
    write(v, "Systems/Pay.md", "type: system\nstatus: doing\nsummary: |-\n  KEY:★INVARIANT★ 大額退費要人工核可 [test:t_refund]",
          body="# Pay\n")
    write(v, "Projects/退款_計劃.md", "type: project\nstatus: doing", body="# 退款\n")
    _gp(v, "guard", "plan", "Systems/Pay", "大額退費要人工核可", "--plan", "Projects/退款_計劃", "--phase", "P1",
        "--due", "2099-12-31", "--why", "還沒定", "--owner", "enzo", "--name", "大額退費")
    g = list((v / "Verification").glob("*.md"))[0]
    r = run(v, "guard", "settle", "Verification/" + g.stem, "--test", "t_refund")
    pay = (v / "Systems" / "Pay.md").read_text(encoding="utf-8")
    check("③正式行已在時也要把預告行拿掉、不留兩條", r.returncode == 0 and "★INVARIANT-PLANNED★" not in pay
          and pay.count("★INVARIANT★ 大額退費要人工核可") == 1, r.stdout + r.stderr + pay)
    # ④ 空 guards
    T = {"Projects/P.md": "---\ntype: project\nstatus: done\n---\n# P\n",
         "Verification/V.md": "---\ntype: verification\nstatus: pending\nguards: []\nplan_refs:\n  - \"[[Projects/P]]\"\n---\n# V\n"}
    e = m.Env.from_texts(Vp, T)
    check("④guards 欄在但是空的:不算 c3", not [f for f in m._drift_state_findings(e) if f["kind"] == "c3"], "")
    # ⑤ 同名筆記
    T = {"Projects/退款.md": "---\ntype: project\nstatus: doing\n---\n# P\n",
         "Issues/退款.md": "---\ntype: issue\nstatus: open\n---\n# I\n",
         "Verification/V1.md": "---\ntype: verification\nstatus: pending\nplan_refs:\n  - \"[[Projects/退款]]\"\n---\n# V\n",
         "Verification/V2.md": "---\ntype: verification\nstatus: pending\nplan_refs:\n  - \"[[退款]]\"\n---\n# V\n"}
    e = m.Env.from_texts(Vp, T)
    fu = m._drift_plan_followups(e, "Projects/退款.md", "done")
    check("⑤明確寫路徑的照列;只寫檔名、同名猜不準的另列並註明猜不準(不靜默猜第一篇)",
          [p for _k, p, _w in fu] == ["Verification/V1.md", "Verification/V2.md"] and "猜不準" in fu[1][2], str(fu))
    # ⑥ scan --at 用那個提交自己的圖譜位置
    root = _nh_repo()
    _nh_node(root, "退款_計劃", typ="project", folder="Projects", resp=None, status="done", summary="KEY:p")
    _nh_file(root, "docs/kg-knowledge/Issues/I.md", "---\ntype: issue\nstatus: open\n---\n# I\n[[Projects/退款_計劃]]\n")
    _nh_commit(root, "old vault")
    old = _na_head(root)
    _nh_git(root, "mv", "docs/kg-knowledge", "docs/new-knowledge")
    _nh_commit(root, "rename vault")
    r = run(root / "docs" / "new-knowledge", "drift", "scan", "--json", "--at", old)
    try:
        got = [f["kind"] for f in _j.loads(r.stdout)["findings"]]
    except ValueError:
        got = r.stdout + r.stderr
    check("⑥scan --at 讀舊提交時用它自己的圖譜位置", got == ["c2"], str(got))
    # ⑦ 考卷形狀
    ef = root / "exam.json"
    for bad in ("42", '["a", "b"]', '[{"id": "X", "exam_event": "current_state", "line": 3}]'):
        ef.write_text(bad, encoding="utf-8")
        rr = sp.run([sys.executable, GRAPHCTL, "drift", "exam", str(ef), "--repo", str(root)], capture_output=True, text=True)
        check(f"⑦考卷 {bad[:30]}:不崩(擋下或略過,沒有 Traceback)", "Traceback" not in rr.stderr, rr.stderr[-300:])
    # ⑧ 解不開的守衛紀錄
    root2 = _dr_repo(cfg={"drift_check": {"gate": "block"}})
    gp = root2 / _DR_VAULT / "Verification" / "G.md"
    gp.write_text(_dr_guard_text("pending"), encoding="utf-8")
    _nh_commit(root2, "base")
    b2 = _na_head(root2)
    gp.write_bytes(_dr_guard_text("pass").encode("utf-8") + b"\n\xff\xfe\n")
    _nh_commit(root2, "非 UTF-8 的轉正")
    rc, out = _dr(root2, "check", "--diff", f"{b2}..HEAD")
    check("⑧解不開的守衛紀錄:判不了、擋", rc == 1 and "判不了" in out, out)
    check("⑬只有判不了時訊息講判不了,不說有 0 處要處理", "有 0 處要處理" not in out, out)
    # ⑨ 欄位發現用實際文字
    T = {"Projects/P.md": "---\ntype: project\nstatus: done\n---\n# P\n",
         "Issues/I.md": "---\ntype: issue\nstatus: \"open\"\n---\n# I\n[[Projects/P]]\n",
         "Verification/E.md": "---\ntype: verification\nstatus: pass\nvalid_under:\n  - 釘在提交 abc\n  - 本工作樹(未提交)\n---\n# E\n"}
    e = m.Env.from_texts(Vp, T)
    fs = {f["kind"]: f for f in m._drift_state_findings(e)}
    check("⑨c2 的原文是那一行實際的字", fs.get("c2", {}).get("text") == 'status: "open"', str(fs.get("c2")))
    check("⑨c4 指到真的含未提交的那一行", fs.get("c4", {}).get("line") == 6 and "未提交" in fs.get("c4", {}).get("text", ""),
          str(fs.get("c4")))
    # ⑩ 舊理由
    f = {"kind": "c1", "path": "Verification/B.md", "text": "TEST:還沒有測試在守這條;x", "line": 3}
    acks = [{"path": "docs/kg-knowledge/Verification/A.md", "text": "TEST:還沒有測試在守這條;x", "kind": "c1", "reason": "A 照留"}]
    check("⑩另一篇還在:不借它的舊理由", m._drift_old_reason(f, acks, alive={"docs/kg-knowledge/Verification/A.md"}) is None, "")
    check("⑩原本那篇不見了(改名):印舊理由", m._drift_old_reason(f, acks, alive=set()) == "A 照留", "")
    # ⑪ 排序
    T = {"Projects/X.md": "---\ntype: project\n---\n", "Projects-old/X.md": "---\ntype: project\n---\n"}
    e = m.Env.from_texts(Vp, T)
    check("⑪樹上的同名排序跟磁碟一致(逐層比)", e.by_stem["x"][0] == "Projects/X.md", str(e.by_stem["x"]))
    # ⑫ 考試誤報
    must = [{"kind": "c1", "path": "N.md", "line": 3}, {"kind": "c1", "path": "N.md", "line": 4},
            {"kind": "c4", "path": "N.md", "line": 9}, {"kind": "c1", "path": "O.md", "line": 3}]
    oth = m._drift_exam_others(must, "N.md", 3, "c1")
    check("⑫同一篇同一種的兄弟句不算誤報,同篇別種與別篇算", sorted((x["path"], x["line"]) for x in oth) == [("N.md", 9), ("O.md", 3)],
          str(oth))


def t_drift_code_review_r2_regressions():
    """存量漂移守衛代碼審 r2 的回歸釘(修正本身帶進來的與沒修乾淨的)。

    ①行尾只認工具接上去的標記(test/audit/kill),合約原文結尾的 [鍵:值] 是原文 ②已有正式行綁別的測試:擋,不寫第二條
    ③正式行在、預告行重複兩條:擋,不當成做到一半 ④批次讀失敗不當成沒有狀態翻轉 ⑤狀態歷史的批次讀接上預算
    ⑥plan_refs 同一份計劃兩種寫法照樣算 c3 ⑦猜不準那一項不列守衛紀錄 ⑧status_replay 用上一版自己的圖譜位置
    ⑨scan 列出解不開的筆記 ⑩status_replay 點到的那筆不同時算誤報 ⑪Z 段只剩已表態時不開段
    """
    print("t_drift_code_review_r2_regressions")
    import pathlib, types, contextlib, io, json as _j
    m = _load_lumos_inproc()
    Vp = pathlib.Path("docs/kg-knowledge")
    # ①
    ls = ["---", "summary: |-", "  KEY:★INVARIANT★ 大額退費要人工核可 [scope:企業戶] [test:t_refund]", "---"]
    check("①原文結尾的 [scope:…] 是原文,不算這句的正式行", m._guard_formal_line(ls, 3, "大額退費要人工核可", "t_refund") is None, "")
    ls = ["---", "summary: |-", "  KEY:★INVARIANT★ 大額退費要人工核可 [test:t_refund] [audit:opus/2026-09-20] [kill:recipes]", "---"]
    check("①工具接的 test/audit/kill 照樣剝", m._guard_formal_line(ls, 3, "大額退費要人工核可", "t_refund") is not None, "")
    # ② ③:走真指令
    for label, extra_formal, dup in (("②", "[test:t_old]", False), ("③", "[test:t_refund]", True)):
        v = mkvault()
        write(v, "Systems/Pay.md", "type: system\nstatus: doing\nsummary: |-\n  KEY:★INVARIANT★ 大額退費要人工核可 " + extra_formal,
              body="# Pay\n")
        write(v, "Projects/退款_計劃.md", "type: project\nstatus: doing", body="# 退款\n")
        _gp(v, "guard", "plan", "Systems/Pay", "大額退費要人工核可", "--plan", "Projects/退款_計劃", "--phase", "P1",
            "--due", "2099-12-31", "--why", "還沒定", "--owner", "enzo", "--name", "大額退費")
        pay = v / "Systems" / "Pay.md"
        if dup:
            t = pay.read_text(encoding="utf-8")
            pl = [x for x in t.split("\n") if "★INVARIANT-PLANNED★" in x][0]
            pay.write_text(t.replace(pl, pl + "\n" + pl), encoding="utf-8")
        before = pay.read_text(encoding="utf-8")
        g = list((v / "Verification").glob("*.md"))[0]
        r = run(v, "guard", "settle", "Verification/" + g.stem, "--test", "t_refund")
        check(f"{label}擋下、家筆記不動、守衛紀錄還是 pending",
              r.returncode == 2 and pay.read_text(encoding="utf-8") == before and "status: pending" in g.read_text(encoding="utf-8"),
              r.stdout + r.stderr)
    # ④ ⑤
    f = m._note_status_seq
    g_ = f.__globals__
    saved = {k: g_[k] for k in ("_ns_git", "_nodehome_cat_blobs")}
    p = "docs/kg-knowledge/Verification/G.md"
    a = "a" * 40
    calls = []
    try:
        g_["_ns_git"] = lambda root, *args: ((a + "\0\nM\0" + p + "\0").encode() if "--follow" in args else b"")
        # 只讓「歷史那一批」讀失敗、起點那一版讀得到(兩批都失敗時起點那道會先接住,分不出這一處有沒有修)
        g_["_nodehome_cat_blobs"] = lambda root, specs, **kw: (None if specs[0].startswith(a) else
                                                                [b"---\nstatus: pending\n---\n" for _ in specs])
        # r3 起只有存量漂移那條路嚴格(strict=True);筆記內容審照舊把讀不到當成沒有翻轉,見 r3 回歸釘 ④
        check("④歷史那一批讀失敗:回 None(判不了),不回只有起點的序列",
              f(".", "BASE", "TIP", "docs/kg-knowledge", p, strict=True) is None, "")
        g_["_nodehome_cat_blobs"] = lambda root, specs, **kw: (calls.append(kw) or [b"---\nstatus: pass\n---\n" for _ in specs])
        import time as _t
        f(".", "BASE", "TIP", "docs/kg-knowledge", p, deadline=_t.monotonic() + 30)
        check("⑤狀態歷史的批次讀接上剩下的預算", calls and all("timeout" in kw and kw["timeout"] <= 30 for kw in calls), str(calls))
    finally:
        g_.update(saved)
    # ⑥ ⑦
    T = {"Projects/P.md": "---\ntype: project\nstatus: done\n---\n# P\n",
         "Verification/V.md": "---\ntype: verification\nstatus: pending\nplan_refs:\n  - \"[[Projects/P]]\"\n  - \"[[P]]\"\n---\n# V\n"}
    e = m.Env.from_texts(Vp, T)
    check("⑥同一份計劃兩種寫法:照樣算 c3", [x["kind"] for x in m._drift_state_findings(e)] == ["c3"], "")
    T = {"Projects/P.md": "---\ntype: project\nstatus: doing\n---\n# P\n", "Issues/P.md": "---\ntype: issue\nstatus: open\n---\n# I\n",
         "Verification/G.md": "---\ntype: verification\nstatus: pending\nguards:\n  - Systems/X\nplan_refs:\n  - \"[[P]]\"\n---\n# G\n"}
    e = m.Env.from_texts(Vp, T)
    check("⑦猜不準那一項不列守衛紀錄", not m._drift_plan_followups(e, "Projects/P.md", "done"), "")
    # ⑧ ⑩
    fone = m._drift_exam_one
    g2 = fone.__globals__
    saved = {k: g2[k] for k in ("_lens_full_sha", "_drift_vault_rel", "_drift_check_core", "_drift_tree_env")}
    plan = "---\ntype: project\nstatus: doing\n---\n# P\n[[Issues/I]]\n"
    issue = "---\ntype: issue\nstatus: open\n---\n# I\n\n第 7 行講等計劃做完\n"
    seen = []
    try:
        g2["_lens_full_sha"] = lambda root, ref, **_k: {"x": "C", "x^": "P"}.get(ref)
        g2["_drift_vault_rel"] = lambda root, w: "docs/new-knowledge" if w == "C" else "docs/old-knowledge"
        g2["_drift_check_core"] = lambda *a_, **k: ([], [{"kind": "c2", "path": "Issues/I.md", "line": 3, "text": "status: open"}], [])

        def _tree(root, w, v, override=None, timeout=60):
            seen.append(v)
            base = {"Projects/P.md": plan, "Issues/I.md": issue} if v == "docs/old-knowledge" else {}
            return m.Env.from_texts(pathlib.Path(v), {**base, **(override or {})})
        g2["_drift_tree_env"] = _tree
        q = {"exam_event": "status_replay", "note": "Issues/I.md", "line": 7, "invalidating_commits": ["x"],
             "status_targets": ["Projects/P"]}
        res = fone(".", "docs/new-knowledge", q, "C")
        check("⑧status_replay 用上一版自己的圖譜位置", "docs/old-knowledge" in seen and res[0] == "點到", f"{seen} {res}")
        check("⑩讓這題點到的那筆,不同時算成誤報", res[2] == 0, str(res))
    finally:
        g2.update(saved)
    # ⑨
    root = _nh_repo()
    (root / "docs" / "kg-knowledge" / "Verification" / "Bad.md").write_bytes(b"---\ntype: verification\nstatus: pass\n---\n\xff\n")
    _nh_commit(root, "bad")
    r = run(root / "docs" / "kg-knowledge", "drift", "scan", "--at", "HEAD")
    check("⑨scan 列出解不開的筆記(判不了)", "判不了" in r.stdout + r.stderr and "Bad.md" in r.stdout + r.stderr, r.stdout + r.stderr)
    # ⑪
    v = mkvault()
    (v / "Issues").mkdir()
    write(v, "Projects/Done_計劃.md", "type: project\nstatus: done", body="# D\n")
    write(v, "Issues/I.md", "type: issue\nstatus: open", body="# I\n[[Projects/Done_計劃]]\n")
    run(v, "drift", "ack", "Issues/I", "3", "--kind", "c2", "--reason", "確定照留的理由")
    rd = run(v, "doctor")
    check("⑪只剩已表態:Z 段不開(全靜默)", "[Z]" not in rd.stdout, rd.stdout[-600:])


def t_drift_code_review_r3_regressions():
    """存量漂移守衛代碼審 r3 的回歸釘(第三輪換形狀:比對改用既有的 INV_TAG_RE 與 invariant_test_refs;
    筆記內容審的行為退回原本,只讓存量漂移那條路嚴格)。

    ①正式行綁好幾支測試、其中一支就是這支:認得 ②行尾帶 [src:]/[git:] 證據指針:認得 ③做到一半又多綁一支:照樣補完
    ④筆記內容審:某份計劃的歷史讀失敗,不拖累其他新寫的行(照舊只少那份完成審)
    ⑤存量漂移那條路:改名對照讀失敗算判不了 ⑥預算:過期之後最多再跑一次 git 呼叫
    ⑦scan 不寫治理帳 ⑧plan_refs .md 與不帶 .md 混寫照算 c3、再加一條解不出的就不算
    ⑨樹上解不開的筆記跟磁碟讀檔失敗走同一個管道
    """
    print("t_drift_code_review_r3_regressions")
    import pathlib, time as _t
    m = _load_lumos_inproc()
    Vp = pathlib.Path("docs/kg-knowledge")
    ls = ["---", "summary: |-", "  KEY:★INVARIANT★ 大額退費要人工核可 [test:t_a,t_refund]", "---"]
    check("①綁好幾支、其中一支就是這支:認得", m._guard_formal_line(ls, 3, "大額退費要人工核可", "t_refund") is not None, "")
    ls = ["---", "summary: |-", "  KEY:★INVARIANT★ 大額退費要人工核可 [test:t_refund] [src:committed] [git:abcd123]", "---"]
    check("②行尾帶 [src:]/[git:]:認得", m._guard_formal_line(ls, 3, "大額退費要人工核可", "t_refund") is not None, "")
    # ③ 做到一半又多綁一支
    v = mkvault()
    write(v, "Systems/Pay.md", "type: system\nstatus: doing\nsummary: |-\n  FLOW:a", body="# Pay\n")
    write(v, "Projects/退款_計劃.md", "type: project\nstatus: doing", body="# 退款\n")
    _gp(v, "guard", "plan", "Systems/Pay", "大額退費要人工核可", "--plan", "Projects/退款_計劃", "--phase", "P1",
        "--due", "2099-12-31", "--why", "還沒定", "--owner", "enzo", "--name", "大額退費")
    pay = v / "Systems" / "Pay.md"
    import re as _re
    pay.write_text(_re.sub(r"  KEY:★INVARIANT-PLANNED★ 大額退費要人工核可.*",
                           "  KEY:★INVARIANT★ 大額退費要人工核可 [test:t_refund,t_extra]", pay.read_text(encoding="utf-8")),
                   encoding="utf-8")
    g = list((v / "Verification").glob("*.md"))[0]
    r = run(v, "guard", "settle", "Verification/" + g.stem, "--test", "t_refund")
    check("③做到一半又多綁一支:照樣只補守衛紀錄", r.returncode == 0 and "status: pass" in g.read_text(encoding="utf-8"),
          r.stdout + r.stderr)
    # ④ 筆記內容審不被拖累
    f = m._notes_status_flipped
    g_ = f.__globals__
    saved = {k: g_[k] for k in ("_ns_git", "_nodehome_cat_blobs")}
    p = "docs/kg-knowledge/Projects/P.md"
    a = "a" * 40
    try:
        g_["_ns_git"] = lambda root, *args: ((a + "\0\nM\0" + p + "\0").encode() if "--follow" in args else
                                             (p + "\0").encode() if "log" in args else b"")
        g_["_nodehome_cat_blobs"] = lambda root, specs, **kw: None
        blob = b"---\ntype: project\nstatus: done\n---\n"
        got = f(".", "BASE", "TIP", "docs/kg-knowledge", lambda q: blob, lambda ty, st: ty == "project" and st == "done",
                lambda x, y: x != "done" and y == "done")
        check("④筆記內容審(不嚴格):批次讀失敗照舊不算翻轉,不整支回 None", got == [], str(got))
        got = f(".", "BASE", "TIP", "docs/kg-knowledge", lambda q: blob, lambda ty, st: ty == "project" and st == "done",
                lambda x, y: x != "done" and y == "done", strict=True)
        check("④存量漂移(嚴格):批次讀失敗算判不了", got is None, str(got))
        # ⑤ 改名對照讀失敗
        g_["_nodehome_cat_blobs"] = lambda root, specs, **kw: [b"---\nstatus: pass\n---\n" for _ in specs]
        g_["_ns_git"] = lambda root, *args: ((a + "\0\nM\0" + p + "\0").encode() if "--follow" in args else
                                             None if "--name-status" in args else b"")
        check("⑤嚴格:改名對照讀失敗算判不了", m._note_status_seq(".", "BASE", "TIP", "docs/kg-knowledge", p, strict=True) is None, "")
        # ⑥ 預算
        calls = []

        def slow(root, *args):
            calls.append(_t.monotonic())
            _t.sleep(0.2)
            return (a + "\0\nM\0" + p + "\0").encode() if "--follow" in args else b""
        g_["_ns_git"] = slow
        dl = _t.monotonic() + 0.05
        m._note_status_seq(".", "BASE", "TIP", "docs/kg-knowledge", p, deadline=dl, strict=True)
        check("⑥預算過了之後最多再開始一次 git 呼叫", sum(1 for c in calls if c > dl) <= 1, str([round(c - dl, 2) for c in calls]))
        calls.clear()
        m._note_status_seq(".", "BASE", "TIP", "docs/kg-knowledge", p, deadline=_t.monotonic() - 1, strict=True)
        check("⑥預算早就過了:一次 git 呼叫都不開始", calls == [], str(calls))
    finally:
        g_.update(saved)
    # ⑦ scan 不寫帳
    root = _nh_repo()
    (root / "docs" / "kg-knowledge" / "Verification" / "Bad.md").write_bytes(b"---\ntype: verification\nstatus: pass\n---\n\xff\n")
    _nh_commit(root, "bad")
    gov = root / "docs" / ".governance-log.jsonl"
    r = run(root / "docs" / "kg-knowledge", "drift", "scan", "--at", "HEAD")
    check("⑦scan 照列判不了、但不寫治理帳", "判不了" in r.stdout and not gov.exists(), r.stdout + (gov.read_text(encoding="utf-8") if gov.exists() else ""))
    r = run(root / "docs" / "kg-knowledge", "drift", "scan")
    check("⑨磁碟讀檔失敗也列成判不了(同一個管道)", "判不了" in r.stdout and "Bad.md" in r.stdout, r.stdout)
    # ⑧ c3 寫法
    base = {"Projects/P.md": "---\ntype: project\nstatus: done\n---\n# P\n"}
    T = dict(base, **{"Verification/V.md": "---\ntype: verification\nstatus: pending\nplan_refs:\n  - \"[[Projects/P.md]]\"\n"
                                           "  - \"[[Projects/P]]\"\n---\n# V\n"})
    e = m.Env.from_texts(Vp, T)
    check("⑧.md 與不帶 .md 混寫:照算 c3", [x["kind"] for x in m._drift_state_findings(e)] == ["c3"], "")
    T = dict(base, **{"Verification/V.md": "---\ntype: verification\nstatus: pending\nplan_refs:\n  - \"[[Projects/P.md]]\"\n"
                                           "  - \"[[Projects/P]]\"\n  - \"[[Projects/Ghost]]\"\n---\n# V\n"})
    e = m.Env.from_texts(Vp, T)
    check("⑧再加一條解不出的:不算(講不準就不列)", not [x for x in m._drift_state_findings(e) if x["kind"] == "c3"], "")
    # ⑩ doctor 開頭的開關提醒:沒寫設定也沒接線不唸(預設 warn 是過渡);自己寫了 warn/off 就唸
    root = _nh_repo()
    r0 = run(root / "docs" / "kg-knowledge", "doctor")
    check("⑩沒寫設定、沒接線:不唸開關", "存量漂移檢查是" not in r0.stdout, r0.stdout[:400])
    root = _nh_repo(cfg={"drift_check": {"gate": "off"}})
    r1 = run(root / "docs" / "kg-knowledge", "doctor")
    check("⑩自己寫了 off:唸出來", "存量漂移檢查是 off" in r1.stdout, r1.stdout[:400])


def t_drift_code_review_r4_regressions():
    """存量漂移守衛代碼審 r4 的回歸釘。

    ①筆記內容審(不嚴格):一篇的 git log --follow 失敗只丟那一篇,別篇照算 ②樹的批次讀逾時扣掉列路徑花掉的時間
    ③測試名只認完全相同,不猜平台前綴 ④開關「有沒有自己寫」從 _drift_config 同一次解析來,格式寫錯也算寫了
    ⑤嚴格:歷史裡有一版解不開就判不了 ⑥空連結不算有落點 ⑦嚴格:頂端那一版逐篇讀失敗判不了
    ⑧考試重放碰到讀不出來的計劃不崩 ⑨沒寫設定但已接線時不唸(2026-09-30 起預設 block;原本唸「是預設的 warn」),自己寫了 warn 照唸
    """
    print("t_drift_code_review_r4_regressions")
    import pathlib, time as _t
    m = _load_lumos_inproc()
    Vp = pathlib.Path("docs/kg-knowledge")
    f = m._notes_status_flipped
    g_ = f.__globals__
    saved = {k: g_[k] for k in ("_ns_git", "_nodehome_cat_blobs", "_nodehome_list")}
    a, b = "a" * 40, "b" * 40
    p1, p2 = "docs/kg-knowledge/Projects/P1.md", "docs/kg-knowledge/Projects/P2.md"
    done = b"---\ntype: project\nstatus: done\n---\n"
    doing = b"---\ntype: project\nstatus: doing\n---\n"
    try:
        def git1(root, *args):
            if "--follow" in args:
                return None if args[-1] == p1 else (a + "\0\nM\0" + p2 + "\0").encode()
            if "--name-status" in args:
                return b""
            return (p1 + "\0" + p2 + "\0").encode()
        g_["_ns_git"] = git1
        g_["_nodehome_cat_blobs"] = lambda root, specs, **kw: [doing if s.startswith("BASE") else done for s in specs]
        got = f(".", "BASE", "TIP", "docs/kg-knowledge", lambda q: done, lambda ty, st: ty == "project" and st == "done",
                lambda x, y: x != "done" and y == "done")
        check("①不嚴格:P1 的歷史讀失敗只丟 P1、P2 照算", got == [p2], str(got))
        got = f(".", "BASE", "TIP", "docs/kg-knowledge", lambda q: done, lambda ty, st: ty == "project" and st == "done",
                lambda x, y: x != "done" and y == "done", strict=True)
        check("①嚴格:同一情況判不了", got is None, str(got))
        # ⑤ 歷史裡一版解不開
        g_["_ns_git"] = lambda root, *args: ((a + "\0\nM\0" + p1 + "\0" + b + "\0\nM\0" + p1 + "\0").encode() if "--follow" in args else b"")
        g_["_nodehome_cat_blobs"] = lambda root, specs, **kw: ([b"---\nstatus: pass\n---\n", bytes([255])] if len(specs) == 2
                                                               else [b"---\nstatus: pending\n---\n"])
        check("⑤嚴格:歷史裡有一版解不開就判不了",
              m._note_status_seq(".", "BASE", "TIP", "docs/kg-knowledge", p1, strict=True) is None, "")
        # ⑦ 頂端那一版逐篇讀失敗
        g_["_ns_git"] = lambda root, *args: (p1 + "\0").encode() if "log" in args and "--follow" not in args else b""
        got = f(".", "BASE", "TIP", "docs/kg-knowledge", lambda q: None, lambda ty, st: True, lambda x, y: True, strict=True)
        check("⑦嚴格:頂端那一版讀失敗判不了", got is None, str(got))
        # ② 樹的批次讀逾時
        seen = {}

        def slow_list(root, where):
            _t.sleep(0.5)
            return ({"docs/kg-knowledge/A.md": "100644"}, ["docs/kg-knowledge/A.md"])
        g_["_nodehome_list"] = slow_list
        g_["_nodehome_cat_blobs"] = lambda root, specs, **kw: (seen.setdefault("t", kw.get("timeout")) and [b"---\n---\n"])
        m._drift_tree_env(".", "TIP", "docs/kg-knowledge", deadline=_t.monotonic() + 3)
        check("②樹的批次讀逾時扣掉列路徑已花的時間", seen.get("t") is not None and seen["t"] <= 2.6, str(seen))
    finally:
        g_.update(saved)
    # ③
    ls = ["---", "summary: |-", "  KEY:★INVARIANT★ 大額退費要人工核可 [test:oops:refund_test]", "---"]
    check("③平台前綴不猜:不算綁了這支", m._guard_formal_line(ls, 3, "大額退費要人工核可", "refund_test") is None, "")
    # ④
    check("④格式寫錯也算自己寫了開關", m._drift_config(b'{"drift_check": "block"}')[2] is True, "")
    check("④沒寫就不算", m._drift_config(b'{"note_audit": {"gate": "warn"}}')[2] is False, "")
    # ⑥
    T = {"Projects/P.md": "---\ntype: project\nstatus: done\n---\n# P\n",
         "Verification/V.md": "---\ntype: verification\nstatus: pending\nplan_refs:\n  - \"[[Projects/P]]\"\n  - \"[[ ]]\"\n---\n# V\n"}
    e = m.Env.from_texts(Vp, T)
    check("⑥空連結不算有落點:不列 c3", not [x for x in m._drift_state_findings(e) if x["kind"] == "c3"], "")
    # ⑧
    fr = m._drift_exam_replay
    g2 = fr.__globals__
    sv = g2["_drift_tree_env"]
    try:
        g2["_drift_tree_env"] = lambda root, w, v, override=None, **k: m.Env.from_texts(
            pathlib.Path(v), dict(override or {}), unreadable=[] if override else ["Projects/壞.md"])
        got = fr(".", "PAR", "docs/kg-knowledge", ["[[Projects/壞]]"])
        # r5 起碰到讀不出來的計劃回 "unreadable"(那題記成略過,見 r5 回歸釘 ④);這裡只釘「不崩」
        check("⑧考試重放碰到讀不出來的計劃:不崩", isinstance(got, set) or got == "unreadable", str(got))
    except Exception as ex:           # noqa: BLE001 — 崩了就記紅
        check("⑧考試重放碰到讀不出來的計劃:不崩", False, repr(ex))
    finally:
        g2["_drift_tree_env"] = sv
    # ⑨
    root = _nh_repo()
    _nh_file(root, "scripts/hooks/pre-push", "#!/bin/bash\n# lumos drift check\n")
    _nh_commit(root, "wired")
    r = run(root / "docs" / "kg-knowledge", "doctor")
    check("⑨已接線、沒寫設定:預設 block,開關那行不唸", "存量漂移檢查是" not in r.stdout
          and "存量漂移檢查的設定" not in r.stdout, r.stdout[:500])
    (root / ".lumos").mkdir(exist_ok=True)
    (root / ".lumos" / "config.json").write_text('{"drift_check": {"gate": "warn"}}', encoding="utf-8")
    r = run(root / "docs" / "kg-knowledge", "doctor")
    check("⑨自己寫了 warn:照唸「是 warn」", "存量漂移檢查是 warn" in r.stdout, r.stdout[:500])


def t_drift_code_review_r5_regressions():
    """存量漂移守衛代碼審 r5 的回歸釘。

    ①嚴格:起點那一版解不開也判不了 ②多平台專案:正式行綁 [test:ios:t_x](ios 有定義)算綁了 t_x,settle 只補紀錄;
    前綴沒定義的照樣不猜 ③doctor 開關提醒:設定檔寫壞、drift_check 空物件、gate 寫 null 都算自己寫了,說明照實講
    ④考試重放碰到讀不出來的計劃:記成略過,不記成漏
    """
    print("t_drift_code_review_r5_regressions")
    import pathlib, json as _j
    m = _load_lumos_inproc()
    f = m._note_status_seq
    g_ = f.__globals__
    saved = {k: g_[k] for k in ("_ns_git", "_nodehome_cat_blobs")}
    p = "docs/kg-knowledge/Verification/G.md"
    a = "a" * 40
    try:
        g_["_ns_git"] = lambda root, *args: ((a + "\0\nM\0" + p + "\0").encode() if "--follow" in args else b"")
        g_["_nodehome_cat_blobs"] = lambda root, specs, **kw: ([b"---\nstatus: pass\n---\n"] if specs[0].startswith(a)
                                                               else [b"---\nstatus: pending\n---\n\xff"])
        check("①嚴格:起點那一版解不開判不了", f(".", "BASE", "TIP", "docs/kg-knowledge", p, strict=True) is None, "")
        check("①不嚴格:照舊當成讀到的狀態(不整支判不了)", f(".", "BASE", "TIP", "docs/kg-knowledge", p) is not None, "")
    finally:
        g_.update(saved)
    # ②
    ls = ["---", "summary: |-", "  KEY:★INVARIANT★ 大額退費要人工核可 [test:ios:t_refund]", "---"]
    check("②ios 有定義:算綁了 t_refund", m._guard_formal_line(ls, 3, "大額退費要人工核可", "t_refund",
                                                     plat=({"ios": {}, "android": {}}, "android")) is not None, "")
    check("②前綴沒定義:不猜", m._guard_formal_line(ls, 3, "大額退費要人工核可", "t_refund",
                                              plat=({"android": {}}, "android")) is None, "")
    check("②單平台(不切前綴):不算", m._guard_formal_line(ls, 3, "大額退費要人工核可", "t_refund", plat=({}, "x")) is None, "")
    # ③
    for label, txt in (("設定檔寫壞", b'{"drift_check": {"gate": "block"},}'), ("drift_check 空物件", b'{"drift_check": {}}'),
                       ("gate 寫 null", b'{"drift_check": {"gate": null}}')):
        mode, warns, explicit, _osm = m._drift_config(txt)
        check(f"③{label}:算自己寫了", explicit is True, str((mode, warns, explicit)))
    root = _nh_repo()
    _nh_file(root, "scripts/hooks/pre-push", "#!/bin/bash\n# lumos drift check\n")
    (root / ".lumos").mkdir()
    (root / ".lumos" / "config.json").write_text('{"drift_check": {"gate": "blokc"}}', encoding="utf-8")
    _nh_commit(root, "wired")
    r = run(root / "docs" / "kg-knowledge", "doctor")
    check("③gate 拼錯:提醒講出寫錯的值", "blokc" in r.stdout, r.stdout[:600])
    # ④
    fone = m._drift_exam_one
    g2 = fone.__globals__
    sv = {k: g2[k] for k in ("_lens_full_sha", "_drift_vault_rel", "_drift_check_core", "_drift_tree_env")}
    try:
        g2["_lens_full_sha"] = lambda root, ref, **_k: {"x": "C", "x^": "P"}.get(ref)
        g2["_drift_vault_rel"] = lambda root, w: "docs/kg-knowledge"
        g2["_drift_check_core"] = lambda *a_, **k: ([], [], [])
        g2["_drift_tree_env"] = lambda root, w, v, override=None, **k: m.Env.from_texts(
            pathlib.Path(v), {"Issues/I.md": "---\ntype: issue\nstatus: open\n---\n# I\n", **(override or {})},
            unreadable=["Projects/壞.md"])
        q = {"exam_event": "status_replay", "note": "Issues/I.md", "line": 3, "invalidating_commits": ["x"],
             "status_targets": ["Projects/壞"]}
        res = fone(".", "docs/kg-knowledge", q, "C")
        check("④讀不出來的計劃:記成略過", res[0].startswith("略過"), str(res))
    finally:
        g2.update(sv)


def _py314_fake_env(tmp, entries, extra=None):
    """造一個只看得到 tmp/bin 的環境:entries={名字: "good"|"old"|"sleep"|"fail"}。
    good = 指到跑這支測試的 3.14 直譯器;old = 印舊版號回 1 的假直譯器;sleep = 卡住;fail = 一執行就失敗。"""
    import os as _os
    b = tmp / "bin"
    b.mkdir(parents=True, exist_ok=True)
    for name, kind in entries.items():
        p = b / name
        if kind == "good":
            _os.symlink(sys.executable, p)
            continue
        body = {"old": "echo 'OLD 3.9.6'\nexit 1\n", "sleep": "exec /bin/sleep 30\n", "fail": "exit 9\n"}[kind]
        p.write_text("#!/bin/sh\n" + body, encoding="utf-8")
        p.chmod(0o755)
    env = {"PATH": str(b) + _os.pathsep + "/bin" + _os.pathsep + "/usr/bin" if extra == "sys" else str(b),
           "HOME": str(tmp), "LUMOS_PYTHON_SEARCH_DIRS": str(tmp / "nowhere")}
    return env


def t_python_resolver_order_and_floor():
    """[S1] 找 3.14:固定順序、找到就停、只收實際印出 ≥3.14 的、改用它印的絕對路徑;LUMOS_PYTHON 有設就只認它
    (不是絕對路徑或不合格都停下報錯);uv 帶 --no-python-downloads;LUMOS_PYTHON_SEARCH_DIRS 換掉固定位置;
    驗法隔開標準輸入、單一候選有逾時(Projects/最低Python版本改3.14_計劃 做法第 1 點)。

    翻紅釘:順序改掉 → ①紅;找到不停 → ②紅;LUMOS_PYTHON 不合格往下找 → ③④紅;uv 沒帶旗標 → ⑤紅;
    逾時拿掉 → ⑥卡住;python-path 不經 LUMOS_PYTHON → ⑦紅;說明丟掉不存在的候選 → ⑤紅;Windows 收目前目錄的檔 → ⑤b紅;
    擋整棵子樹或收相對路徑項 → ⑤c紅;uv 逾時說成找不到 → ⑤d紅;uv 出錯說成找不到 → ⑤e紅;
    位置用解析後的路徑比 → ⑤f紅。
    """
    print("t_python_resolver_order_and_floor")
    import os as _os, tempfile as _tf, time as _time, subprocess as _sp
    m = _load_lumos_inproc()
    saved = dict(_os.environ)
    tmp = Path(_tf.mkdtemp(prefix="gctl-py314-"))
    try:
        for k in ("LUMOS_PYTHON", "LUMOS_REEXEC_PYTHON"):
            _os.environ.pop(k, None)
        _os.environ["LUMOS_PYTHON_SEARCH_DIRS"] = str(tmp / "fixed")
        (tmp / "fixed").mkdir()
        names = [d for d, _a in m._py_candidates()]
        want = ["python3.14", "python3.15", "python3.16", str(tmp / "fixed" / "python3.14"), str(tmp / "fixed" / "python3.15"),
                str(tmp / "fixed" / "python3.16"), str(tmp / "fixed" / "python3")]
        check("①候選順序:版本號名稱 → 固定位置(可換) → uv → python3、python 最後",
              names[:7] == want and names[-3:] == ["uv python find", "python3", "python"], str(names))
        env = _py314_fake_env(tmp / "a", {"python3.14": "old", "python3.15": "good", "python3": "good"})
        _os.environ.update(env)
        path, tried = m._py_resolve()
        # 候選是指到本機 3.14 的符號連結;它回報的 sys.executable 在 macOS 會解到真實路徑、在 Linux 就是連結本身(CI 實測),
        # 兩邊都解開再比
        check("②找到第一個合格的就停,回它印出的絕對路徑", bool(path) and _os.path.isabs(path)
              and _os.path.realpath(path) == _os.path.realpath(sys.executable), f"{path} {tried}")
        check("②跳過的舊版有寫出版本、合格之後的不再試", tried[0][0] == "python3.14" and "3.9.6" in tried[0][1]
              and not any(d == "python3" for d, _w in tried), str(tried))
        _os.environ["LUMOS_PYTHON"] = "bin/python3.15"
        path, tried = m._py_resolve()
        check("③LUMOS_PYTHON 不是絕對路徑:停下報錯,不往下找", path is None and len(tried) == 1 and "絕對路徑" in tried[0][1], str(tried))
        _os.environ["LUMOS_PYTHON"] = str(tmp / "a" / "bin" / "python3.14")
        path, tried = m._py_resolve()
        check("④LUMOS_PYTHON 指到舊版:停下報錯,不往下找", path is None and len(tried) == 1, str(tried))
        _os.environ.pop("LUMOS_PYTHON")
        env = _py314_fake_env(tmp / "b", {"python3": "old"})
        uvlog = tmp / "b" / "uv-args"
        (tmp / "b" / "bin" / "uv").write_text("#!/bin/sh\necho \"$@\" > %s\n"
                                              "echo 'error: No interpreter found for Python >=3.14 in managed installations or search path' >&2\n"
                                              "exit 2\n" % uvlog, encoding="utf-8")
        (tmp / "b" / "bin" / "uv").chmod(0o755)
        _os.environ.update(env)
        path, tried = m._py_resolve()
        args = uvlog.read_text(encoding="utf-8") if uvlog.exists() else ""
        check("⑤uv 探測帶 --system --no-python-downloads,找不到算這格不合格", path is None and "--no-python-downloads" in args
              and "--system" in args, args + str(tried))
        msg = m._py_floor_message(tried)
        check("⑤找不到時說明列出每個候選的結果:存在但不合格的逐條、不存在的併成一行、uv 在但找不到另列",
              "python3:版本 3.9.6" in msg and "uv python find:uv 找不到 3.14" in msg
              and "不存在或沒有這個指令:python3.14、python3.15、python3.16" in msg, msg)
        cb = tmp / "cwdbin"
        cb.mkdir()
        (cb / "python3.14").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        (cb / "python3.14").chmod(0o755)
        _os.environ["PATH"] = str(cb)
        here = _os.getcwd()
        _os.chdir(cb)
        try:
            plain = m._py_which("python3.14")
            real_name = m.os.name
            m.os.name = "nt"
            try:
                win = m._py_which("python3.14")
            finally:
                m.os.name = real_name
        finally:
            _os.chdir(here)
        check("⑤b Windows 上落在目前目錄裡的同名檔不收(陌生 repo 放一支 python3.14.exe 不會被執行);其他平台照常找到",
              plain is not None and _os.path.isabs(plain) and win is None, f"plain={plain} win={win}")
        _os.chdir(tmp)
        try:
            m.os.name = "nt"
            try:
                parent_ok = m._py_which("python3.14")
            finally:
                m.os.name = real_name
            _os.environ["PATH"] = "cwdbin"
            rel = m._py_which("python3.14")
        finally:
            _os.chdir(here)
        check("⑤c 目前目錄是安裝位置的上層(家目錄、磁碟根)時照常收;PATH 裡的相對路徑項找到的不收",
              parent_ok is not None and rel is None, f"parent_ok={parent_ok} rel={rel}")
        env = _py314_fake_env(tmp / "u", {"python3": "old", "uv": "sleep"})
        _os.environ.update(env)
        orig_to = m._PY_PROBE_TIMEOUT
        m._PY_PROBE_TIMEOUT = 1
        try:
            path, tried = m._py_resolve()
        finally:
            m._PY_PROBE_TIMEOUT = orig_to
        check("⑤d uv 卡住:記成逾時,不說成「uv 找不到 3.14」", dict(tried).get("uv python find", "").startswith("逾時"), str(tried))
        env = _py314_fake_env(tmp / "e", {"python3": "old"})
        # 照真的 uv 0.11 在壞 uv.toml 旁邊印的形狀:檔名在第一行、原因在最後一行
        lines = ["error: Failed to parse: `uv.toml`", "  Caused by: TOML parse error at line 1, column 7", "  |",
                 "1 | garbage[[", "  |       ^", "key with no value, expected `=`"]
        (tmp / "e" / "bin" / "uv").write_text("#!/bin/sh\n" + "".join("echo '%s' >&2\n" % x for x in lines) + "exit 2\n",
                                              encoding="utf-8")
        (tmp / "e" / "bin" / "uv").chmod(0o755)
        _os.environ.update(env)
        path, tried = m._py_resolve()
        why = dict(tried).get("uv python find", "")
        check("⑤e uv 自己出錯(設定檔壞掉)跟沒找到回傳碼一樣是 2:記成執行失敗並帶它的錯誤訊息", why.startswith("執行失敗")
              and "uv.toml" in why and "expected" in why, str(tried))
        sub = cb / "tools"
        sub.mkdir()
        (sub / "evil").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        (sub / "evil").chmod(0o755)
        (cb / "python3.14").unlink()
        _os.symlink(sub / "evil", cb / "python3.14")
        _os.environ["PATH"] = str(cb)
        _os.chdir(cb)
        try:
            m.os.name = "nt"
            try:
                linked = m._py_which("python3.14")
            finally:
                m.os.name = real_name
        finally:
            _os.chdir(here)
        check("⑤f 目前目錄裡的符號連結指進子目錄:照樣不收(看檔案放在哪,不看連結指到哪)", linked is None, str(linked))
        env = _py314_fake_env(tmp / "c", {"python3.14": "sleep", "python3.15": "good"})
        _os.environ.update(env)
        orig = m._PY_PROBE_TIMEOUT
        m._PY_PROBE_TIMEOUT = 1
        t0 = _time.monotonic()
        try:
            path, tried = m._py_resolve()
        finally:
            m._PY_PROBE_TIMEOUT = orig
        # wall-ok 逾時 正常2 壞了30:卡住的候選睡 30 秒
        check("⑥卡住的候選逾時算不合格,接著試下一個", path is not None and "逾時" in tried[0][1] and _time.monotonic() - t0 < 15,
              f"{tried} {_time.monotonic() - t0:.1f}s")
    finally:
        _os.environ.clear()
        _os.environ.update(saved)
    base = {k: v for k, v in _os.environ.items() if k not in ("LUMOS_PYTHON", "LUMOS_REEXEC_PYTHON")}
    r = _sp.run([sys.executable, GRAPHCTL, "python-path"], capture_output=True, text=True, env=base)
    check("⑦python-path:已經是 3.14 時印自己的絕對路徑", r.returncode == 0 and r.stdout.strip() == sys.executable,
          r.stdout + r.stderr[-200:])
    old = tmp / "d"
    _py314_fake_env(old, {"python3": "old"})
    r = _sp.run([sys.executable, GRAPHCTL, "python-path"], capture_output=True, text=True,
                env=dict(base, LUMOS_PYTHON=str(old / "bin" / "python3")))
    check("⑦python-path:LUMOS_PYTHON 不合格就回 2 印說明,不改用自己", r.returncode == 2 and "LUMOS_PYTHON" in r.stderr
          and "Traceback" not in r.stderr, r.stdout + r.stderr[-300:])


def _py314_old_interpreter():
    """找一支真的 3.14 以前的直譯器(macOS 的 /usr/bin/python3 通常是 3.9);找不到回 None。
    GitHub 的 Ubuntu 26 執行機內建 python3 已是 3.14,另看它預裝在 /opt/hostedtoolcache 的 3.10 到 3.13(2026-11-09 主線 CI)。"""
    import subprocess as _sp, os as _os, glob as _gl
    for alt in ("/usr/bin/python3", "/usr/local/bin/python3", "/usr/bin/python3.9", "/usr/bin/python3.12",
                *sorted(_gl.glob("/opt/hostedtoolcache/Python/3.1[0-3].*/x64/bin/python3"))):
        if not _os.path.exists(alt):
            continue
        r = _sp.run([alt, "-c", "import sys;print(sys.version_info >= (3, 14))"], capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.strip() == "False":
            return alt
    return None


def t_lumos_old_python_reexec_or_explain():
    """[S2] lumos 被 3.14 以前的 Python 以主程式身分啟動:找到 3.14 就改用它跑同一組參數、回它的回傳碼;找不到印說明回 2、
    不印追蹤;LUMOS_REEXEC_PYTHON 等於自己又仍是舊版就報錯;子孫繼承到別的值照常重跑;版本夠時不因 LUMOS_PYTHON 重跑;
    被 import 不觸發。找不到真的舊版直譯器時明說沒驗到,不默默算綠。

    翻紅釘:檢查拿掉 → ①紅(舊版照跑);找不到時丟例外 → ②紅;防重跑變數不比路徑 → ④紅;被 import 也觸發 → ⑤紅。
    """
    print("t_lumos_old_python_reexec_or_explain")
    import os as _os, tempfile as _tf, subprocess as _sp
    old = _py314_old_interpreter()
    base = {k: v for k, v in _os.environ.items() if k not in ("LUMOS_PYTHON", "LUMOS_REEXEC_PYTHON")}
    r = _sp.run([sys.executable, GRAPHCTL, "--version"], capture_output=True, text=True,
                env=dict(base, LUMOS_PYTHON="/nonexistent/python3"))
    check("③版本已是 3.14:不因 LUMOS_PYTHON 找或重跑", r.returncode == 0 and "LUMOS_PYTHON" not in r.stderr, r.stderr[-200:])
    if old is None:
        print("  (沒驗到:這台機器找不到 3.14 以前的直譯器,①②④⑤ 這幾格沒有真的在舊版上跑)")
        return
    tmp = Path(_tf.mkdtemp(prefix="gctl-py314r-"))
    good = _py314_fake_env(tmp / "g", {"python3.14": "good"})
    r = _sp.run([old, GRAPHCTL, "python-path"], capture_output=True, text=True, env=dict(base, **good), timeout=120)
    check("①舊版啟動:找到 3.14 就改用它跑同一組參數(python-path 印出的是 3.14 那支)",
          r.returncode == 0 and _os.path.realpath(r.stdout.strip()) == _os.path.realpath(sys.executable),
          r.stdout[-200:] + r.stderr[-300:])
    none = _py314_fake_env(tmp / "n", {"python3": "old"})
    r = _sp.run([old, GRAPHCTL, "--version"], capture_output=True, text=True, env=dict(base, **none), timeout=120)
    check("②舊版啟動、找不到 3.14:印說明(需要版本、現在版本、找過的候選、安裝指令)回 2,不印追蹤",
          r.returncode == 2 and "需要 Python 3.14" in r.stderr and "找過的候選" in r.stderr and "brew install python@3.14" in r.stderr
          and "Traceback" not in r.stderr, r.stderr[-400:])
    # macOS 的 /usr/bin/python3 是一層轉接,真正在跑的是開發工具底下那支;要用它自己回報的 sys.executable 比
    real_old = _sp.run([old, "-c", "import sys;print(sys.executable)"], capture_output=True, text=True).stdout.strip()
    r = _sp.run([old, GRAPHCTL, "--version"], capture_output=True, text=True, timeout=120,
                env=dict(base, **good, LUMOS_REEXEC_PYTHON=real_old))
    check("④LUMOS_REEXEC_PYTHON 等於自己又仍是舊版:直接報錯", r.returncode == 2 and "重跑" in r.stderr, r.stderr[-300:])
    r = _sp.run([old, GRAPHCTL, "python-path"], capture_output=True, text=True, timeout=120,
                env=dict(base, **good, LUMOS_REEXEC_PYTHON="/some/other/python3.14"))
    check("④子孫繼承到別的值:照常重跑", r.returncode == 0
          and _os.path.realpath(r.stdout.strip()) == _os.path.realpath(sys.executable), r.stdout + r.stderr[-300:])
    r = _sp.run([old, "-c", "import runpy,sys; runpy.run_path(sys.argv[1], run_name='lm'); print('LOADED')", GRAPHCTL],
                capture_output=True, text=True, env=dict(base, **none), timeout=120)
    check("⑤被 import 載入時不觸發檢查", r.returncode == 0 and "LOADED" in r.stdout, r.stderr[-300:])


def _re_has_new_syntax(pattern):
    """這支 pattern 剖出來有沒有 3.11 才有的節點(佔有式量詞、原子群組);剖不動回 None。"""
    from re import _parser as _sp, _constants as _sc
    try:
        stack = [_sp.parse(pattern)]
    except Exception:
        return None
    bad = {_sc.POSSESSIVE_REPEAT, _sc.ATOMIC_GROUP}
    while stack:
        cur = stack.pop()
        if isinstance(cur, _sp.SubPattern):
            for op, av in cur:
                if op in bad:
                    return True
                stack.append(av)
        elif isinstance(cur, (list, tuple)):
            stack.extend(cur)
    return False


def _module_level_re_compiles(tree):
    """模組載入時就會跑的 re.compile(字面 pattern)→ [(行號, pattern)];函式與 lambda 本體不算(呼叫時才跑)。"""
    import ast as _ast
    out, stack = [], [tree]
    while stack:
        node = stack.pop()
        if isinstance(node, (_ast.FunctionDef, _ast.AsyncFunctionDef, _ast.Lambda)):
            continue
        f = getattr(node, "func", None)
        if (isinstance(node, _ast.Call) and isinstance(f, _ast.Attribute) and f.attr == "compile"
                and isinstance(f.value, _ast.Name) and f.value.id == "re" and node.args
                and isinstance(node.args[0], _ast.Constant) and isinstance(node.args[0].value, (str, bytes))):
            out.append((node.lineno, node.args[0].value))
        stack.extend(_ast.iter_child_nodes(node))
    return out


def t_lumos_module_level_regex_loads_on_old_python():
    """[最低 Python 3.14 S2 的前提] 舊版 Python 要能把 scripts/lumos 載入到印出「請改用 3.14」那一步,所以模組載入時就會執行的
    re.compile 不能用 3.11 才有的寫法(佔有式量詞 *+ ++ ?+ {m,n}+、原子群組 (?>…));那種正規式要等第一次用到才編(_lazy_re)。
    這條不靠機器上有沒有舊版直譯器(t_lumos_old_python_reexec_or_explain 在沒有舊版的機器與 CI 上驗不到):直接解析原始碼,
    把模組層(函式本體以外)每一支字面 re.compile 的 pattern 交給正規式剖析器,看裡面有沒有那兩種節點。
    應抓到的錯:模組層直接 re.compile 一支佔有式量詞的 pattern(2026-10-20 _C_STRIP_RE、_RAW_TITLE_RE 就是)→ ①紅;pattern 用 + 拼出來(2026-12-16 _SO_TOK_RE 就是,① 看不到)→ ②紅;直接編在 TEST_PROFILES 裡 → ③紅;
    位元組型的 pattern(rb"…",2026-12-25 選擇點看 Swift 那支就是,原本只看文字型所以漏掉)→ ①②紅。"""
    import ast as _ast
    # 剖析器真的認得出新寫法(不然 ① 永遠綠);字元類裡的 *+ 不算
    check("⓪剖析器認得佔有式量詞與原子群組", _re_has_new_syntax(r"a*+") and _re_has_new_syntax(r"(?>a)")
          and _re_has_new_syntax(r"(?:x|[^y]++)z") and _re_has_new_syntax(r"(a{1,3}+)") is True
          and _re_has_new_syntax(r"^[-*+]\s+(a|b)*") is False
          and _re_has_new_syntax(rb"a*+") is True, "")
    found = _module_level_re_compiles(_ast.parse(Path(GRAPHCTL).read_text(encoding="utf-8")))
    offenders = [f"第 {ln} 行" for ln, pat in found if _re_has_new_syntax(pat)]
    check("①模組層的 re.compile 沒有 3.11 才有的寫法", len(found) > 50 and not offenders, f"掃到 {len(found)} 支;違規:{offenders}")
    # ① 只看得到直接寫死的 pattern;用 + 或變數拼出來的要看載入之後的成品
    made = {n: v.pattern for n, v in vars(_load_lumos_inproc()).items() if isinstance(v, re.Pattern)}
    joined = sorted(n for n, pat in made.items() if _re_has_new_syntax(pat))
    check("②拼接出來的模組層正規式也沒有 3.11 才有的寫法", len(made) > 50 and not joined, f"看了 {len(made)} 支;違規:{joined}")
    # 直接編在測試設定對照表裡的,② 看不到(不是模組層的名字)
    profs = {n: p["method_re"] for n, p in _load_lumos_inproc().TEST_PROFILES.items()}
    bad = sorted(n for n, v in profs.items() if isinstance(v, re.Pattern) and _re_has_new_syntax(v.pattern))
    check("③測試設定對照表裡編好的正規式也沒有", len(profs) > 5 and not bad, f"看了 {len(profs)} 份;違規:{bad}")


def _py314_sysbin(tmp, keep_python=False):
    """把 /usr/bin 與 /bin 的工具逐一連結進 tmp/sysbin,略過名字是 python 開頭的(keep_python=True 就不略過)。
    掛鉤要用的 git、sed、tail… 都在,python 卻看不到——造「這台機器沒有 python」。"""
    import os as _os
    d = tmp / ("sysbin-py" if keep_python else "sysbin")
    d.mkdir(parents=True, exist_ok=True)
    for base in ("/usr/bin", "/bin"):
        if not _os.path.isdir(base):
            continue
        for name in _os.listdir(base):
            if (not keep_python and name.startswith("py")) or (d / name).exists():
                continue
            src = _os.path.join(base, name)
            if _os.path.isfile(src) and _os.access(src, _os.X_OK):
                _os.symlink(src, d / name)
    return d


def _py314_hook_repo(tmp, with_lumos=True):
    import subprocess as _sp, shutil as _sh
    root = tmp / "repo"
    _sp.run(["git", "init", "-q", str(root)], check=True, capture_output=True)
    _sp.run(["git", "-C", str(root), "config", "user.email", "t@t"], capture_output=True)
    _sp.run(["git", "-C", str(root), "config", "user.name", "t"], capture_output=True)
    (root / "docs" / "x-knowledge").mkdir(parents=True)
    (root / "docs" / "x-knowledge" / "notes.txt").write_text("x\n", encoding="utf-8")
    if with_lumos:
        (root / "scripts").mkdir()
        _sh.copy2(GRAPHCTL, root / "scripts" / "lumos")
    _sp.run(["git", "-C", str(root), "add", "-A"], capture_output=True)
    _sp.run(["git", "-C", str(root), "commit", "-qm", "base", "--no-verify"], capture_output=True)   # 先有一版:掛鉤只看這次改的
    (root / "docs" / "x-knowledge" / "staged.txt").write_text("y\n", encoding="utf-8")
    _sp.run(["git", "-C", str(root), "add", "-A"], capture_output=True)
    return root


def t_hooks_block_without_python314():
    """[S3] pre-commit/pre-push 確定要叫 lumos、卻找不到 3.14(只找得到舊版或完全沒 python)→ 擋下印說明,不退回舊版;
    沒有 scripts/lumos、staged 為空照舊放行;post-commit 在完全沒有 python 的機器照樣寫跳過帳;
    內嵌段在 set -euo pipefail 下不中途結束(Projects/最低Python版本改3.14_計劃 做法第 3 點)。

    翻紅釘:Gate PY 拿掉 → ①紅(會退回舊版跑或整段跳過);pre-push 改回沒 3.14 放行 → ③紅;
    post-commit 改回要 python 才寫帳 → ⑤紅;launcher 在 set -e 下直接失敗 → ⑥紅;launcher 不認 LUMOS_PYTHON → ⑦紅;
    只看能不能執行、不驗絕對路徑與是不是 python → ⑦b紅;不驗 python-path 回的路徑 → ①b紅;
    略過 LUMOS_PYTHON 改用別支時不講 → ⑦c紅;
    驗 3.14 時要求整段輸出等於記號 → ②b紅。
    """
    print("t_hooks_block_without_python314")
    import os as _os, tempfile as _tf, subprocess as _sp
    if not hasattr(_os, "setsid"):
        raise _SrcOnly("非 POSIX,這段沒驗到")
    hooks = Path(GRAPHCTL).resolve().parent / "hooks"
    tmp = Path(_tf.mkdtemp(prefix="gctl-py314h-"))
    nopy = _py314_sysbin(tmp)
    good = tmp / "goodbin"
    good.mkdir()
    _os.symlink(sys.executable, good / "python3.14")
    base = {k: v for k, v in _os.environ.items() if k not in ("LUMOS_PYTHON", "LUMOS_REEXEC_PYTHON", "GIT_DIR")}
    base.update(HOME=str(tmp), LUMOS_PYTHON_SEARCH_DIRS=str(tmp / "nowhere"))

    def hook(name, root, path, stdin="", **extra):
        return _sp.run(["/bin/bash", str(hooks / name)], cwd=str(root), capture_output=True, text=True, input=stdin,
                       env=dict(base, PATH=path, **extra), timeout=300)
    # 「只找得到舊版」要一支真的 3.14 以前的直譯器:系統的 python3 不一定是舊版(GitHub 的 Ubuntu 26 執行機內建就是 3.14),
    # 用 _py314_old_interpreter 挑一支,放進只有它的目錄,接在沒有 python 的工具目錄後面
    old_exe = _py314_old_interpreter()
    if old_exe:
        withpy = tmp / "oldpy"
        withpy.mkdir()
        _os.symlink(old_exe, withpy / "python3")
        withpy = str(withpy) + _os.pathsep + str(nopy)
    old_py = old_exe is not None
    root = _py314_hook_repo(tmp / "a")
    if old_py:
        r = hook("pre-commit", root, str(withpy))
        check("①pre-commit 只找得到舊版 python:擋下印說明,不退回舊版", r.returncode == 1 and "要用 Python 3.14" in r.stderr
              and "Traceback" not in r.stderr, r.stdout[-200:] + r.stderr[-500:])
    else:
        print("  (沒驗到①:這台機器找不到 3.14 以前的直譯器)")
    r = hook("pre-commit", root, str(nopy))
    check("①pre-commit 完全沒有 python:擋下並印安裝指令", r.returncode == 1 and "找不到任何 python" in r.stderr
          and "brew install python@3.14" in r.stderr, r.stderr[-400:])
    fake = tmp / "fakebin"
    fake.mkdir()
    (fake / "python3.14").write_text("#!/bin/sh\necho /usr/bin/true\n", encoding="utf-8")
    (fake / "python3.14").chmod(0o755)
    r = hook("pre-commit", root, str(fake) + _os.pathsep + str(nopy))
    check("①b PATH 上的 python3.14 是假的、回一支 /usr/bin/true:不拿它跑閘,擋下並講明", r.returncode == 1
          and "不是 3.14 以上的 python" in r.stderr, r.stderr[-400:])
    r = hook("pre-commit", root, str(good) + _os.pathsep + str(nopy))
    site = tmp / "site"
    site.mkdir()
    (site / "sitecustomize.py").write_text('print("site hello")\n', encoding="utf-8")
    r2 = hook("pre-commit", root, str(good) + _os.pathsep + str(nopy), PYTHONPATH=str(site))
    check("②b 直譯器啟動時多印一行(sitecustomize):掛鉤驗 3.14 只看最後一行,跟 lumos 的探針一致,不誤擋",
          "不是 3.14 以上的 python" not in r2.stderr, r2.stderr[-400:])
    check("②pre-commit 有 3.14:不因版本擋下", r.returncode == 0 and "要用 Python 3.14" not in r.stderr, r.stderr[-400:])
    r = hook("pre-push", root, str(nopy))
    check("③pre-push 有 lumos 卻找不到 3.14:擋下", r.returncode == 1 and "要用 Python 3.14" in r.stderr, r.stderr[-400:])
    bare = _py314_hook_repo(tmp / "b", with_lumos=False)
    r = hook("pre-commit", bare, str(nopy))
    check("④沒有 scripts/lumos:pre-commit 照舊放行", r.returncode == 0, r.stderr[-300:])
    r = hook("pre-push", bare, str(nopy))
    check("④沒有 scripts/lumos:pre-push 照舊放行", r.returncode == 0 and "沒有 scripts/lumos" in r.stderr, r.stderr[-300:])
    _sp.run(["git", "-C", str(bare), "reset", "-q"], capture_output=True)
    r = hook("pre-commit", bare, str(nopy))
    check("④staged 為空:照舊放行", r.returncode == 0, r.stderr[-300:])
    pc = _py314_hook_repo(tmp / "c", with_lumos=False)
    (pc / "app.py").write_text("x = 1\n", encoding="utf-8")
    _sp.run(["git", "-C", str(pc), "add", "app.py"], capture_output=True)
    _sp.run(["git", "-C", str(pc), "commit", "-qm", "code only", "--no-verify"], capture_output=True)
    r = hook("post-commit", pc, str(nopy))
    log = pc / "docs" / ".bypass-log.jsonl"
    check("⑤post-commit 完全沒有 python 的機器:跳過帳照樣寫入", log.exists() and "code only" in log.read_text(encoding="utf-8"),
          r.stderr[-300:])
    src = (hooks / "pre-commit").read_text(encoding="utf-8")
    blk = src[src.index("# ── python-launcher begin"):src.index("# ── python-launcher end ──")]
    r = _sp.run(["/bin/bash", "-c", "set -euo pipefail\n" + blk + "\n_lumos_any_python || echo NONE\necho AFTER"],
                capture_output=True, text=True, env=dict(base, PATH=str(nopy)))
    check("⑥內嵌段在 set -euo pipefail、沒有 python 時不中途結束", "NONE" in r.stdout and "AFTER" in r.stdout,
          r.stdout + r.stderr[-200:])
    r = _sp.run(["/bin/bash", "-c", "set -euo pipefail\n" + blk + '\n_lumos_any_python && echo "EXE=$_LUMOS_ANY_EXE"'],
                capture_output=True, text=True, env=dict(base, PATH=str(nopy), LUMOS_PYTHON=sys.executable))
    check("⑦PATH 上沒有任何 python、只設了 LUMOS_PYTHON:第一步就用它(找不到時的說明叫人設它,不能不認)",
          f"EXE={sys.executable}" in r.stdout, r.stdout + r.stderr[-200:])
    r = _sp.run(["/bin/bash", "-c", "set -euo pipefail\n" + blk + '\n_lumos_any_python && echo "EXE=$_LUMOS_ANY_EXE"'],
                capture_output=True, text=True, env=dict(base, PATH=str(good) + _os.pathsep + str(nopy), LUMOS_PYTHON="/usr/bin/true"))
    check("⑦c LUMOS_PYTHON 不合格但找到別支:照樣用別支,並當場講原因與後果(之後的檢查會因這個值擋下)",
          f"EXE={good / 'python3.14'}" in r.stdout and "LUMOS_PYTHON=/usr/bin/true" in r.stderr and "擋下" in r.stderr,
          r.stdout + r.stderr[-300:])
    for bad, why in (("/usr/bin/true", "不是 python"), ("scripts/lumos", "不是絕對路徑")):
        r = _sp.run(["/bin/bash", "-c", "set -euo pipefail\n" + blk
                     + '\nif _lumos_any_python; then echo "EXE=$_LUMOS_ANY_EXE"; else printf "%s\\n" "$_LUMOS_NO_PY_MSG"; fi'],
                    capture_output=True, text=True, env=dict(base, PATH=str(nopy), LUMOS_PYTHON=bad))
        check(f"⑦b LUMOS_PYTHON={bad}({why}):不收,找不到時的說明講出它被略過的原因",
              "EXE=" not in r.stdout and f"LUMOS_PYTHON={bad}" in r.stdout and "找不到任何 python" in r.stdout,
              r.stdout + r.stderr[-200:])


def t_python_launcher_blocks_agree():
    """三支 git 掛鉤與四支安裝腳本內嵌的「找任何 python」段逐字一致;pre-commit 與 pre-push 的「問 lumos 要 3.14」段一致;
    shell 那份的版本號名稱、預設固定目錄、最後兩個名字,跟 lumos 內部清單(_py_candidates、_py_fixed_candidates)逐項相同
    (Projects/最低Python版本改3.14_計劃 做法第 1、3、5 點)。
    翻紅釘:改 lumos 的版本號名稱順序或固定目錄 → ⑧紅(代碼審 r1:第一版只互比 shell 七份,沒讀 lumos 那份)。"""
    print("t_python_launcher_blocks_agree")
    repo = Path(GRAPHCTL).resolve().parent.parent
    files = ["scripts/hooks/pre-commit", "scripts/hooks/pre-push", "scripts/hooks/post-checkout", "install.sh", "get.sh",
             "scripts/install-hooks.sh", "scripts/install-graph-toolchain.sh"]

    def block(rel, begin, end):
        s = (repo / rel).read_text(encoding="utf-8")
        return s[s.index(begin):s.index(end)] if begin in s and end in s else None
    blks = {f: block(f, "# ── python-launcher begin", "# ── python-launcher end ──") for f in files}
    check("七支腳本都有內嵌段", all(v is not None for v in blks.values()), str([f for f, v in blks.items() if v is None]))
    ref = blks["scripts/hooks/pre-commit"]
    check("七份內嵌段逐字一致", all(v == ref for v in blks.values() if v is not None),
          str([f for f, v in blks.items() if v is not None and v != ref]))
    r1 = block("scripts/hooks/pre-commit", "# ── python-314 begin", "# ── python-314 end ──")
    r2 = block("scripts/hooks/pre-push", "# ── python-314 begin", "# ── python-314 end ──")
    check("pre-commit 與 pre-push 的「問 lumos 要 3.14」段一致", r1 is not None and r1 == r2, "")
    ref = ref or ""
    order = [ref.find(t) for t in ("python3.14 python3.15 python3.16", "/opt/homebrew/bin", "python3 python", "command -v py ")]
    check("內嵌段的順序:版本號名稱 → 固定位置 → python3、python → py", all(x >= 0 for x in order) and order == sorted(order),
          str(order))
    import os as _os, re as _re
    m = _load_lumos_inproc()
    saved = {k: _os.environ.get(k) for k in ("LUMOS_PYTHON_SEARCH_DIRS", "HOME")}
    try:
        _os.environ.pop("LUMOS_PYTHON_SEARCH_DIRS", None)
        _os.environ["HOME"] = "/lumos-home"
        cands = [d for d, _a in m._py_candidates()]
        fixed = m._py_fixed_candidates()
    finally:
        for k, v in saved.items():
            if v is None:
                _os.environ.pop(k, None)
            else:
                _os.environ[k] = v
    loops = _re.findall(r"for _c in ([^;]+); do", ref)
    dflt = _re.search(r'_dirs="([^"]+)"\n  fi', ref)
    sh_dirs = dflt.group(1).replace("${HOME:-/nonexistent}", "/lumos-home").split(":") if dflt else []
    lm_names = cands[:3]
    lm_dirs = [p.rsplit("/", 1)[0] for p in fixed[:3]]
    lm_tail = [c for c in cands if "/" not in c and c not in lm_names and c != "uv python find"]
    check("⑧shell 那份跟 lumos 內部清單逐項相同(版本號名稱、預設固定目錄、最後兩個名字)",
          len(loops) >= 2 and loops[0].split() == lm_names and sh_dirs == lm_dirs
          and loops[1].split() == lm_tail and all(p.endswith("/python3.14") for p in fixed[:3]),
          f"sh={loops} {sh_dirs} lumos={lm_names} {lm_dirs} {lm_tail}")
    for f in files:
        s = (repo / f).read_text(encoding="utf-8")
        check(f"{f} 不再寫死 python3 叫 lumos", "exec python3 " not in s and 'python3 "$LUMOS_HOME' not in s
              and 'command -v python3 || command -v python' not in s, "")


def t_hook_cmd_uses_running_python():
    """[S5] 註冊 Claude/Codex 掛鉤時寫入正在執行的那支直譯器、POSIX 加引號(路徑含空白照樣可執行);
    merge-claude-settings.py 被 3.14 以前的 Python 執行時改用 3.14 重跑自己,找不到報錯回 2、不寫設定
    (Projects/最低Python版本改3.14_計劃 做法第 4 點)。
    翻紅釘:改回 which("python3") → ①紅;引號拿掉 → ②紅;開頭檢查拿掉 → ③④紅。"""
    print("t_hook_cmd_uses_running_python")
    import os as _os, json as _j, shlex as _sx, tempfile as _tf, subprocess as _sp
    merge = Path(GRAPHCTL).resolve().parent / "merge-claude-settings.py"
    base = {k: v for k, v in _os.environ.items() if k not in ("LUMOS_PYTHON", "LUMOS_REEXEC_PYTHON")}

    def cmds(home):
        f = Path(home) / ".claude" / "settings.json"
        if not f.exists():
            return []
        d = _j.loads(f.read_text(encoding="utf-8"))
        return [h["command"] for evs in d.get("hooks", {}).values() for e in evs for h in e.get("hooks", [])]
    h1 = Path(_tf.mkdtemp(prefix="gctl-s5a-"))
    _put_hooks(h1 / ".claude")
    r = _sp.run([sys.executable, str(merge)], capture_output=True, text=True, env=dict(base, HOME=str(h1)))
    c = cmds(h1)
    check("①寫入的是正在執行的那支直譯器", r.returncode == 0 and c and all(_sx.split(x)[0] == sys.executable for x in c),
          (c[:1] if c else []) + [r.stderr[-200:]])
    h2 = Path(_tf.mkdtemp(prefix="gctl-s5b-"))
    _put_hooks(h2 / ".claude")
    # 符號連結會被 Homebrew 的 Python 解析成真實路徑;venv 會保留自己的路徑,拿它造「sys.executable 含空白」
    venv = h2 / "my py" / "venv"
    _sp.run([sys.executable, "-m", "venv", "--without-pip", str(venv)], capture_output=True, check=True)
    spaced = venv / "bin" / "python3"
    r = _sp.run([str(spaced), str(merge)], capture_output=True, text=True, env=dict(base, HOME=str(h2)))
    c = cmds(h2)
    exe = _sx.split(c[0])[0] if c else ""
    run = _sp.run(["/bin/sh", "-c", c[0].split(" \"")[0] + " -c 'print(456)'"], capture_output=True, text=True) if c else None
    check("②路徑含空白:註冊的命令照樣可執行", " " in exe and run is not None and "456" in run.stdout,
          (c[:1] if c else []) + [r.stderr[-200:]])
    old = _py314_old_interpreter()
    if old is None:
        print("  (沒驗到③④:這台機器找不到 3.14 以前的直譯器)")
        return
    tmp = Path(_tf.mkdtemp(prefix="gctl-s5c-"))
    good = _py314_fake_env(tmp / "g", {"python3.14": "good"})
    h3 = tmp / "home3"
    h3.mkdir()
    _put_hooks(h3 / ".claude")
    r = _sp.run([old, str(merge)], capture_output=True, text=True, env=dict(dict(base, **good), HOME=str(h3)), timeout=180)
    c = cmds(h3)
    check("③舊版執行、找得到 3.14:改用 3.14 重跑,註冊寫成 3.14", r.returncode == 0 and c
          and all(_os.path.realpath(_sx.split(x)[0]) == _os.path.realpath(sys.executable) for x in c), r.stderr[-300:])
    none = _py314_fake_env(tmp / "n", {"python3": "old"})
    h4 = tmp / "home4"
    h4.mkdir()
    _put_hooks(h4 / ".claude")
    r = _sp.run([old, str(merge)], capture_output=True, text=True, env=dict(dict(base, **none), HOME=str(h4)), timeout=180)
    check("④舊版執行、找不到 3.14:回 2、不寫設定", r.returncode == 2 and not cmds(h4) and "沒寫任何設定" in r.stderr,
          r.stderr[-300:])


def t_installers_require_python314():
    """[S4] 安裝入口在只有 python3.14、沒有任何 python 的機器;Windows 包裝挑「實際執行成功」的啟動指令
    (Projects/最低Python版本改3.14_計劃 做法第 5 點)。
    翻紅釘:安裝腳本改回寫死 python3 → ①紅;沒 python 時不印安裝指令 → ②紅;包裝改回只看名字 → ③紅。"""
    print("t_installers_require_python314")
    import os as _os, tempfile as _tf, subprocess as _sp
    if not hasattr(_os, "setsid"):
        raise _SrcOnly("非 POSIX,這段沒驗到")
    repo = Path(GRAPHCTL).resolve().parent.parent
    tmp = Path(_tf.mkdtemp(prefix="gctl-s4-"))
    nopy = _py314_sysbin(tmp)
    good = tmp / "goodbin"
    good.mkdir()
    _os.symlink(sys.executable, good / "python3.14")
    base = {k: v for k, v in _os.environ.items() if k not in ("LUMOS_PYTHON", "LUMOS_REEXEC_PYTHON")}
    base.update(HOME=str(tmp), LUMOS_PYTHON_SEARCH_DIRS=str(tmp / "nowhere"))
    r = _sp.run(["/bin/bash", str(repo / "scripts" / "install-hooks.sh"), "--help"], capture_output=True, text=True,
                env=dict(base, PATH=str(good) + _os.pathsep + str(nopy)), cwd=str(tmp), timeout=120)
    check("①只有 python3.14 的機器:安裝入口照樣把 lumos 叫起來", r.returncode == 0 and "usage" in r.stdout.lower(),
          r.stdout[-200:] + r.stderr[-300:])
    for script in ("install.sh", "scripts/install-hooks.sh", "scripts/install-graph-toolchain.sh"):
        r = _sp.run(["/bin/bash", str(repo / script)], capture_output=True, text=True, env=dict(base, PATH=str(nopy)),
                    cwd=str(tmp), timeout=60)
        check(f"②沒有任何 python:{script} 印安裝指令回 2、不替人裝", r.returncode == 2 and "brew install python@3.14" in r.stderr
              and "winget install Python.Python.3.14" in r.stderr, r.stderr[-300:])
    m = _load_lumos_inproc()
    fb = tmp / "winbin"
    fb.mkdir()
    (fb / "py").write_text("#!/bin/sh\nexit 9\n", encoding="utf-8")          # 啟動器壞掉
    (fb / "python").write_text("#!/bin/sh\nexit 9009\n", encoding="utf-8")   # 商店替身:找得到、執行失敗
    for f in ("py", "python"):
        (fb / f).chmod(0o755)
    _os.symlink(sys.executable, fb / "python3")
    saved = _os.environ.get("PATH", "")
    try:
        _os.environ["PATH"] = str(fb)
        got = m._pick_windows_launcher()
        (fb / "python3").unlink()
        got2 = m._pick_windows_launcher()
    finally:
        _os.environ["PATH"] = saved
    check("③Windows 包裝:跳過跑不起來的 py 與商店替身,挑實際執行成功的", got == "python3", got)
    check("③都跑不起來時退回 python", got2 == "python", got2)


def t_test_run_cmd_uses_running_python():
    """[S8] 讀 run_cmd 的三處(guard kill、合約測試閘本體、過濾探針)都經同一支代入函式;{python} 代入執行中的直譯器並依平台
    加引號(路徑含空白照樣可執行);本 repo 的 run_cmd 用 {python}(Projects/最低Python版本改3.14_計劃 做法第 6 點)。
    翻紅釘:某處改回自己 replace → ①紅;引號拿掉 → ②紅;config 改回 python3 → ③紅。"""
    print("t_test_run_cmd_uses_running_python")
    import os as _os, json as _j, tempfile as _tf, subprocess as _sp
    repo = Path(GRAPHCTL).resolve().parent.parent
    src = Path(GRAPHCTL).read_text(encoding="utf-8")
    body = src[src.index("def _run_cmd_expand"):]
    body = body[:body.index("\ndef ", 10)]
    outside = src.replace(body, "")
    check("①只有代入函式自己代換 {method};三處都呼叫它", '.replace("{method}"' not in outside
          and outside.count("_run_cmd_expand(run_cmd") == 3, str(outside.count("_run_cmd_expand(run_cmd")))
    m = _load_lumos_inproc()
    tmp = Path(_tf.mkdtemp(prefix="gctl-s8-"))
    venv = tmp / "my py" / "venv"
    _sp.run([sys.executable, "-m", "venv", "--without-pip", str(venv)], capture_output=True, check=True)
    saved = m.sys.executable
    try:
        m.sys.executable = str(venv / "bin" / "python3")
        cmd = m._run_cmd_expand("{python} -c 'import sys; print(sys.argv[1])' {method}", "t_x")
    finally:
        m.sys.executable = saved
    r = _sp.run(cmd, shell=True, capture_output=True, text=True)
    check("②直譯器路徑含空白:展開後照樣可執行,測試名照樣帶到", r.returncode == 0 and r.stdout.strip() == "t_x", cmd + r.stderr[-200:])
    cfg = _j.loads((repo / ".lumos" / "config.json").read_text(encoding="utf-8"))
    check("③本 repo 的測試指令用 {python},不吃 PATH 上的 python3",
          str((cfg.get("test") or {}).get("run_cmd", "")).startswith("{python} "), str(cfg.get("test")))


# 拆成多個工作之前(2026-10-06,CI加速_計劃 [S1])後盾每一步 run/if/continue-on-error/env 的指紋——拆分只准搬家、不准改指令
# (env 裡讀前一步輸出的 steps.suite.outputs 換成 needs.prep.outputs 是唯一准許的改動,比對前換回來;行尾註解不算)
_DR_CI_GATE_STEP_FP = {
    "自主迴圈測試": "70b4cb1b0437f13e",
    "Graph doctor (strict)": "2dedc7be727156cd",
    # 2026-10-20 紅燈訊息補「安全證據不合格」(Projects/安全主張驗收閘_計劃〈四〉要跟著改的地方),指令本身沒改
    # 2026-11-02 錯誤提示改成 pass --loop <編號>(Projects/留痕驗過審查_計劃);2026-12-19 叫 code-loop check 前先補本機 main,
    # 敏感路徑清單才讀得到跟本機推送前同一版(Projects/人工指定高風險路徑_計劃〈做法〉2,S44 守那一句)
    # 2026-12-26 四道後盾拿掉「只在推送跑」、範圍改從算範圍那步拿,這道加 --strict、紅燈那句只指回上面(Projects/合併前查審查留痕_計劃)
    "code-loop gate (push 後盾;體檢 #5)": "c311f6c5bcf0c188",
    "note-shape gate (筆記形狀擋;--no-verify 後盾)": "84f090909428cc45",
    "drift check (存量漂移檢查;--no-verify 後盾)": "67105c7720b99ce9",
    "note reread reminder (回頭重讀守檔筆記;只提醒、不擋)": "1873b1097c1556ac",
    # 2026-12-24 驗簽帶推送前的舊頂端(--base),簽章連檔一起刪、又隔了提交才推時才比得出來(Projects/拆測試總檔_計劃 範圍 5)
    "Anchor verify (baseline 缺失必紅)": "b138fb104e3c0129",
}


def _dr_ci_step_fp(block):
    """一個步驟 → run、if、continue-on-error、env 四種行的指紋(縮排照 ci.yml:步驟 6 格、鍵 8 格、內容 10 格)。"""
    import re as _re
    import hashlib as _h
    keep, inrun, inenv = [], False, False
    for ln in block.split("\n"):
        if _re.match(r"^        (if|continue-on-error):", ln):
            keep.append(ln)
            inrun = inenv = False
            continue
        if _re.match(r"^        env:\s*$", ln):
            keep.append(ln)
            inrun, inenv = False, True
            continue
        if _re.match(r"^        run:", ln):
            keep.append(ln)
            inrun, inenv = True, False
            continue
        if inenv and _re.match(r"^          \S", ln) and not ln.strip().startswith("#"):
            keep.append(_re.sub(r"\s+#.*$", "", ln).replace("needs.prep.outputs.", "steps.suite.outputs."))
            continue
        if inrun and (ln.startswith("          ") or not ln.strip()):
            keep.append(ln)
            continue
        if _re.match(r"^        \S", ln):
            inrun = inenv = False
    return _h.sha256("\n".join(keep).rstrip().encode()).hexdigest()[:16]


_CI_TEST_TOOL_STEPS = ("裝釘版本的 ast-grep", "裝釘版本的 detekt", "裝釘版本的 compose-rules detekt 外掛", "裝釘版本的 gitleaks", "裝釘版本的 oasdiff")


def _ci_job_steps(ci):
    """ci.yml 文字 → {工作名: {步驟名: 步驟原文(不含 # 註解行)}, 工作名 + "#order": [步驟名…]}(照 t_ci_yml_matrix_and_gates_shape 的切法)。"""
    import re as _re
    body = ci[ci.index("\njobs:\n") + len("\njobs:\n"):]
    parts = _re.split(r"(?m)^  ([A-Za-z0-9_-]+):\s*$", body)
    out = {}
    for k in range(1, len(parts) - 1, 2):
        steps, order = {}, []
        for blk in _re.split(r"\n(?=      - )", parts[k + 1]):
            m = _re.match(r"      - name: (.+)", blk)
            if m:
                name = m.group(1).strip()
                order.append(name)
                steps[name] = "\n".join(ln for ln in blk.splitlines() if not ln.lstrip().startswith("#")).rstrip()
        out[parts[k]], out[parts[k] + "#order"] = steps, order
    return out


def _ci_test_tools_steps():
    """裝測試工具的共用動作(.github/actions/test-tools)→ (原文, {步驟名: 步驟原文}, [步驟名…]);切法跟 ci.yml 的工作步驟同一支。"""
    text = (Path(GRAPHCTL).resolve().parent.parent / ".github" / "actions" / "test-tools" / "action.yml").read_text(encoding="utf-8")
    return text, *_ci_split_action(text)


def _ci_split_action(text):
    body = "\n".join("  " + ln if ln.strip() else ln for ln in text[text.index("\n  steps:\n") + len("\n  steps:\n"):].split("\n"))
    jobs = _ci_job_steps("\njobs:\n  tools:\n" + body)
    return jobs["tools"], jobs["tools#order"]


def _ci_test_tools_problems(ci, action):
    """prep、shards、gates(秘密掃描)都用同一份共用動作裝五支工具、沒有誰自己另抄一份 → 問題清單(空=全過)。"""
    out, name, use = [], "裝測試要用的外部工具", "        uses: ./.github/actions/test-tools"
    jobs = _ci_job_steps(ci)
    want = {"prep": (f"      - name: {name}\n        if: steps.suite.outputs.suite == 'docs'\n{use}", "純文件推送的文件子集"),
            "shards": (f"      - name: {name}\n{use}", "全套的這幾份(${{ matrix.shards }} / 共 ${{ env.SHARD_TOTAL }} 份)"),
            "gates": (f"      - name: {name}\n{use}\n        with:\n          only: gitleaks", "secret scan (合進主線的提交不准帶金鑰)")}
    for job, (step, runs) in want.items():
        order = jobs[job + "#order"]
        if jobs[job].get(name) != step:
            out.append(f"{job} 沒有用共用動作裝工具,或條件不對:{jobs[job].get(name)}")
        elif runs not in order or order.index(name) > order.index(runs):
            out.append(f"{job} 的工具沒裝在要用的那一步之前")
    if "gh release download" in ci or "ast-grep-cli" in ci:
        out.append("ci.yml 又自己抄了一份工具安裝")
    real, order = "C# 新專案起點用真的 .NET 跑", jobs["gates#order"]      # 全套裡這四支只驗不靠 .NET 的那一半,這一步不見了就沒有地方真的跑
    before = ["裝齊外部工具", "裝 .NET", real]
    if any(w not in jobs["gates"].get(real, "") for w in ('LUMOS_CSHARP_STARTER_DOTNET: "1"', "t_starter_first_push_green", "t_guard_tests_catch", "t_banned_raw_sql", "t_dotnet_gates_real")) \
            or [n for n in order if n in before] != before or use not in jobs["gates"].get(before[0], ""):
        out.append("gates 沒有用真的 .NET 跑 C# 新專案起點那四支,或工具沒裝在它之前")
    for step in (real, "Kotlin 鎖定設定用真的 Gradle 跑"):      # 條件寫反、關掉、紅了也算過,都等於沒有這一步
        body = jobs["gates"].get(step, "").split("\n")
        if [ln.strip() for ln in body if re.match(r"        (if|continue-on-error):", ln)] != ["if: needs.prep.outputs.suite != 'docs'"]:
            out.append(f"gates 的「{step}」不是「不是純文件就跑、紅了就擋」")
    if any(w not in jobs["gates"].get("Kotlin 鎖定設定用真的 Gradle 跑", "") for w in ('LUMOS_KOTLIN_STARTER_GRADLE: "1"', "t_newproj_locking_real_gradle")):
        out.append("gates 沒有用真的 Gradle 跑鎖定設定")
    steps, order = _ci_split_action(action)
    if order != list(_CI_TEST_TOOL_STEPS):
        out.append(f"共用動作的步驟不是那五支:{order}")
    out += [f"{n} 沒寫 shell: bash(共用動作規定要寫)" for n, b in steps.items() if "        shell: bash" not in b.split("\n")]
    return out


def t_ci_yml_test_tools_in_sync():
    """[[Systems/bound-tests-gate]] 純文件推送時 CI 只在 prep 工作跑文件子集,裡面有要外部工具的測試;prep 沒裝就紅(2026-11-08 #178 合併後主線紅 3 支)。
    2026-12-25 起五支工具的安裝只寫在共用動作一份,守:prep(只在 docs 時)、shards 與 gates 都用它、都排在要用的那一步之前、ci.yml 沒有另抄一份、動作裡五支都在。
    翻紅釘:prep 或 shards 不用它、prep 改錯 if、搬到跑測試之後、又在 ci.yml 抄一份、動作少一支或少寫 shell → 紅。"""
    print("t_ci_yml_test_tools_in_sync")
    _need_src(".github/workflows/ci.yml", ".github/actions/test-tools/action.yml")
    ci = (Path(GRAPHCTL).resolve().parent.parent / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    action, _steps, _order = _ci_test_tools_steps()
    probs = _ci_test_tools_problems(ci, action)
    check("真的檔沒問題", not probs, "\n".join(probs))
    use = "        uses: ./.github/actions/test-tools\n"
    a, b, c, d = ci.split(use, 3)
    step = "      - name: 裝測試要用的外部工具\n        if: steps.suite.outputs.suite == 'docs'\n" + use
    cut = action.index("    - name: 裝釘版本的 oasdiff")
    gradle_if = "      - name: Kotlin 鎖定設定用真的 Gradle 跑\n        if: needs.prep.outputs.suite != 'docs'\n"
    for label, bad_ci, bad_action in (
        ("prep 不用共用動作", a + "        run: true\n" + b + use + c + use + d, action),
        ("shards 不用共用動作", a + use + b + "        run: true\n" + c + use + d, action),
        ("gates 不用共用動作", a + use + b + use + c + "        run: true\n" + d, action),
        ("prep 的 if 改錯", ci.replace(step, step.replace("'docs'", "'full'")), action),
        ("prep 裝在跑測試之後", ci.replace(step, "").replace("  shards:\n    needs: prep", step + "  shards:\n    needs: prep"), action),
        ("真的 .NET 那步少一支", ci.replace(" t_guard_tests_catch", ""), action),
        ("真的 .NET 那步沒帶開關", ci.replace('LUMOS_CSHARP_STARTER_DOTNET: "1"', 'X: "1"'), action),
        ("真的 Gradle 那步沒帶開關", ci.replace('LUMOS_KOTLIN_STARTER_GRADLE: "1"', 'X: "1"'), action),
        ("真的 Gradle 那步關掉", ci.replace(gradle_if, gradle_if.replace("needs.prep.outputs.suite != 'docs'", "false")), action),
        ("真的 Gradle 那步條件寫反", ci.replace(gradle_if, gradle_if.replace("!=", "==")), action),
        ("真的 Gradle 那步紅了也算過", ci.replace(gradle_if, gradle_if + "        continue-on-error: true\n"), action),
        ("ci.yml 又抄一份", ci.replace(step, step + "      - name: 裝釘版本的 ast-grep\n        run: python -m pip install --quiet ast-grep-cli==0.51.1\n"), action),
        ("動作少一支", ci, action[:cut]),
        ("動作少寫 shell", ci, action.replace("      shell: bash\n", "", 1)),
    ):
        check(f"★前置★ 改壞「{label}」有套上", (bad_ci, bad_action) != (ci, action), "")
        check(f"★改壞★ {label} 要抓到", bool(_ci_test_tools_problems(bad_ci, bad_action)), label)
    print("  ✓ t_ci_yml_test_tools_in_sync")


def _ci_release_download_problems(jobs):
    """ci.yml 的工作步驟 → 問題清單(空=全過):發布檔不准用未驗證身分的網址直接抓,用 gh release download 的步驟要帶 GH_TOKEN、要有重試。"""
    out = []
    for job, steps in jobs.items():
        if job.endswith("#order"):
            continue
        for name, blk in steps.items():
            if "releases/download/" in blk:
                out.append(f"{job}/{name}:直接抓 releases/download 網址(未驗證身分,GitHub 故障時會 504)")
            if "gh release download" in blk:
                if "GH_TOKEN: ${{ github.token }}" not in blk:
                    out.append(f"{job}/{name}:gh release download 沒在同一步驟帶 GH_TOKEN")
                if "for i in 1 2 3 4 5; do" not in blk:
                    out.append(f"{job}/{name}:gh release download 沒包重試")
    return out


def t_ci_yml_release_downloads_authenticated():
    """[[Systems/bound-tests-gate]] 2026-11-08:#182 合併後主線連紅四次,都是 CI 用 curl 未驗證身分抓 detekt 與 compose-rules 外掛的發布檔,
    碰上 GitHub「未驗證使用者逾時增加」事件 504 或斷線。守:ci.yml 與裝工具的共用動作沒有直接抓 releases/download 的網址;用 gh release download 的步驟
    同一步驟帶 GH_TOKEN、包 5 次重試;共用動作有 4 個這樣的步驟(detekt、compose-rules 外掛、gitleaks、oasdiff)。判準來源:這次事故與 githubstatus 事件說明。
    翻紅釘:任一步改回 curl 網址、拿掉 GH_TOKEN、拿掉重試迴圈 → 紅。"""
    print("t_ci_yml_release_downloads_authenticated")
    _need_src(".github/workflows/ci.yml", ".github/actions/test-tools/action.yml")
    ci = (Path(GRAPHCTL).resolve().parent.parent / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    action, steps, _order = _ci_test_tools_steps()
    n = sum("gh release download" in b for b in steps.values())
    check("★前置★ 共用動作有 4 個用 gh release download 的步驟", n == 4, str(n))
    probs = _ci_release_download_problems({**_ci_job_steps(ci), "test-tools": steps})
    check("① 發布檔都帶 token 下載、有重試", not probs, "\n".join(probs))
    step = "    - name: 裝釘版本的 detekt"
    for label, a, b in (
        ("改回 curl 網址", 'gh release download "v${DETEKT_VERSION}"', 'curl -sSfL -o x "https://github.com/detekt/detekt/releases/download/v${DETEKT_VERSION}/x.zip"; gh release download "v${DETEKT_VERSION}"'),
        ("拿掉 GH_TOKEN", "        GH_TOKEN: ${{ github.token }}\n", ""),
        ("拿掉重試", "for i in 1 2 3 4 5; do", "for i in 1; do"),
    ):
        i = action.index(step)
        j = action.index(a, i)
        mut = action[:j] + b + action[j + len(a):]
        check(f"★前置★ 改壞「{label}」有套上", mut != action, "")
        check(f"★改壞★ {label} 要抓到", bool(_ci_release_download_problems({"test-tools": _ci_split_action(mut)[0]})), label)
    print("  ✓ t_ci_yml_release_downloads_authenticated")


def t_ci_yml_matrix_and_gates_shape():
    """[CI加速 S1] CI 拆成 prep/shards/gates:全套在 matrix 工作、份數編號 1..N 各一次、fail-fast 關、只在 suite=full 跑;
    後盾七步全在 gates、指令與環境變數跟拆分前逐字相同、順序相同;三個工作都抓全部提交、都有逾時上限。
    翻紅釘:漏搬一道後盾、改了後盾指令或環境變數、漏一份或重複一份、拿掉 fetch-depth 或 timeout → 紅。"""
    print("t_ci_yml_matrix_and_gates_shape")
    import re as _re
    _need_src(".github/workflows/ci.yml")
    ci = (Path(GRAPHCTL).resolve().parent.parent / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    body = ci[ci.index("\njobs:\n") + len("\njobs:\n"):]
    parts = _re.split(r"(?m)^  ([A-Za-z0-9_-]+):\s*$", body)
    jobs = {parts[k]: parts[k + 1] for k in range(1, len(parts) - 1, 2)}
    check("①三個工作 prep、shards、gates 都在", {"prep", "shards", "gates"} <= set(jobs), str(sorted(jobs)))
    # 不共用 scripts/lumos 的 _ci_has_full_history:它不認「fetch-depth: 0  # 行尾註解」(本檔 ci.yml 就是這樣寫),
    # 另立 Issues/CI完整歷史判斷不認行尾註解 追蹤(代碼審 code-ci-speedup r1 架構對齊席)
    for name in ("prep", "shards", "gates"):
        b = jobs.get(name, "")
        check(f"②{name} 抓全部提交、有逾時上限",
              _re.search(r"(?m)^ +fetch-depth: 0\b", b) is not None and _re.search(r"(?m)^    timeout-minutes: \d+", b) is not None, name)
    sh = jobs.get("shards", "")
    m = _re.search(r"(?m)^ +shards: \[(.*)\]\s*$", sh)
    total = _re.search(r'(?m)^ +SHARD_TOTAL: "?(\d+)"?\s*$', sh)
    nums = sorted(int(x) for g in _re.findall(r'"([0-9 ]+)"', m.group(1)) for x in g.split()) if m else []
    n = int(total.group(1)) if total else -1
    check("③matrix 清單的份數編號合起來剛好是 1..N 各一次", n > 1 and nums == list(range(1, n + 1)), f"N={n} nums={nums}")
    check("④fail-fast 關掉、只在 suite=full 跑、需要 prep",
          "fail-fast: false" in sh and "needs.prep.outputs.suite == 'full'" in sh and _re.search(r"(?m)^    needs: \[?prep", sh) is not None, "")
    check("④b 每台用 --shard 跑自己那幾份、總份數取 SHARD_TOTAL", '--shard "$i/$SHARD_TOTAL"' in sh, "")
    gb = jobs.get("gates", "")
    blocks = _re.split(r"\n(?=      - )", gb)
    order = []
    for name, fp in _DR_CI_GATE_STEP_FP.items():
        hit = [b for b in blocks if b.startswith(f"      - name: {name}")]
        check(f"⑤後盾「{name}」在 gates 且指令跟拆分前逐字相同", len(hit) == 1 and _dr_ci_step_fp(hit[0]) == fp,
              _dr_ci_step_fp(hit[0]) if hit else "不在 gates")
        order.append(gb.find(f"      - name: {name}"))
    check("⑥後盾順序跟拆分前一樣", all(x >= 0 for x in order) and order == sorted(order), str(order))
    for name in _DR_CI_GATE_STEP_FP:
        check(f"⑦「{name}」只出現在 gates(沒有兩份)", ci.count(f"      - name: {name}") == 1, "")


def t_ci_runs_python314_and_old_syntax_check():
    """[S6] CI 在 3.14 上跑,並以釘版本的 ruff(py39)檢查三類必須 3.9 能解析的檔;doctor 印給消費專案的 CI 步驟提示講明要 3.14
    (Projects/最低Python版本改3.14_計劃 做法第 7 點)。
    翻紅釘:CI 版本改回 → ①紅;ruff 步驟拿掉或沒釘版本 → ②紅;提示拿掉 → ③紅。"""
    print("t_ci_runs_python314_and_old_syntax_check")
    repo = Path(GRAPHCTL).resolve().parent.parent
    ci = (repo / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    check("①CI 用 3.14", 'python-version: "3.14"' in ci, "")
    check("②CI 裝釘版本的 ruff、以 py39 查三類檔的語法錯誤", "ruff==" in ci and "--target-version py39 --select E9" in ci
          and all(f in ci for f in ("scripts/lumos", "scripts/merge-claude-settings.py", "scripts/hooks/claude/*.py")), "")
    src = Path(GRAPHCTL).read_text(encoding="utf-8")
    # 存量漂移那處把這句寫成範本裡的 YAML 註解(推送閘接漂移檢查代碼審 r2 外家否決席:貼進 workflow 要能解析),不接共用那句
    drift_tpl = src[src.index("_DRIFT_CI_STEP = "):][:1500]
    check("③doctor 三處 CI 步驟提示都講明「要在 3.14 上跑」(兩處接共用那句、漂移那處寫在範本的註解裡)",
          src.count("+ _CI_PY314_NOTE") == 2 and "3.14" in src[src.index("_CI_PY314_NOTE = "):][:200]
          and '# 這一步要在 Python 3.14 上跑' in drift_tpl, str(src.count("+ _CI_PY314_NOTE")))


def t_lumos_parses_under_old_grammar():
    """[S7] scripts/lumos、merge-claude-settings.py、scripts/hooks/claude/*.py 仍要能被 3.9 語法解析:ruff(py39)查語法錯誤、
    先用一行 3.12 才合法的樣本證明 ruff 真的會報;找得到真的舊版直譯器就實際編譯;兩者都沒有就明說沒驗到。
    另外守版本檢查之前的 import 只用 3.9 就有的模組(翻紅釘:檔頭加 import tomllib → 最後一格紅)。"""
    print("t_lumos_parses_under_old_grammar")
    import shutil as _sh, subprocess as _sp, tempfile as _tf, glob as _g
    repo = Path(GRAPHCTL).resolve().parent.parent
    files = [str(repo / "scripts" / "lumos"), str(repo / "scripts" / "merge-claude-settings.py")] + \
        sorted(_g.glob(str(repo / "scripts" / "hooks" / "claude" / "*.py")))
    verified = False
    ruff = _sh.which("ruff")
    if ruff:
        tmp = Path(_tf.mkdtemp(prefix="gctl-s7-"))
        sample = tmp / "pep701.py"
        sample.write_text('d = {"a": 1}\nx = f"{d["a"]}"\n', encoding="utf-8")
        r0 = _sp.run([ruff, "check", "--isolated", "--target-version", "py39", "--select", "E9", str(sample)],
                     capture_output=True, text=True)
        check("ruff 對 3.12 才合法的 f-string 樣本真的會報(守衛不是空的)", r0.returncode != 0, r0.stdout[-200:])
        r = _sp.run([ruff, "check", "--isolated", "--target-version", "py39", "--select", "E9", *files],
                    capture_output=True, text=True)
        check("ruff(py39):三類檔沒有 3.9 解析不了的語法", r.returncode == 0, r.stdout[-400:])
        verified = True
    old = _py314_old_interpreter()
    if old:
        ver = _sp.run([old, "-c", "import sys;print(sys.version_info[:2] < (3, 12))"], capture_output=True, text=True).stdout.strip()
        r = _sp.run([old, "-c", "import sys\nfor f in sys.argv[1:]:\n    compile(open(f, encoding='utf-8').read(), f, 'exec')\nprint('OK')",
                     *files], capture_output=True, text=True)
        check("真的舊版直譯器編譯三類檔", r.returncode == 0 and "OK" in r.stdout, r.stderr[-400:])
        verified = verified or ver == "True"
    if not verified:
        print("  (沒驗到:這台機器沒有 ruff、也沒有 3.12 以前的直譯器,3.9 能不能解析這一格沒有真的查)")
    # 語法之外的另一半:版本檢查之前會執行到的 import 只准用 3.9 就有的標準庫模組。ruff 只查語法,
    # 在檔頭多 import 一個 3.11 才有的 tomllib,ruff 照綠、3.9 啟動卻在印出「需要 3.14」之前就炸(代碼審 r1)。
    # 要加新模組:確認 3.9 標準庫有它,再加進下面的清單。
    import ast as _ast
    ok39 = {"__future__", "argparse", "bisect", "collections", "functools", "glob", "itertools", "json", "os", "pathlib", "re", "shlex", "shutil", "subprocess",
            "sys", "time", "unicodedata", "uuid"}
    for rel, end in (("scripts/lumos", "# ── python-floor gate end ──"), ("scripts/merge-claude-settings.py", "    _py_floor_gate()")):
        text = (repo / rel).read_text(encoding="utf-8")
        head = text[:text.index(end) + len(end)] if end in text else None
        mods = set()
        if head is not None:
            for n in _ast.walk(_ast.parse(head)):
                if isinstance(n, _ast.Import):
                    mods |= {a.name.split(".")[0] for a in n.names}
                elif isinstance(n, _ast.ImportFrom):
                    mods.add((n.module or "").split(".")[0])
        check(f"{rel}:版本檢查之前只 import 3.9 就有的標準庫模組", head is not None and mods <= ok39,
              f"找不到版本檢查的位置" if head is None else f"清單外:{sorted(mods - ok39)}")


def t_doctor_flags_stale_hook_python():
    """[S10] Claude/Codex 設定裡註冊的直譯器不存在或低於 3.14 → doctor 印軟提醒(不計 issues、--ci 不跑)叫人重跑安裝;
    enforcement 的 python 列列出註冊的直譯器與結果(Projects/最低Python版本改3.14_計劃 做法第 9 點)。
    只看 lumos 自己註冊的那幾條:別的工具的掛鉤不列、不執行(代碼審 r1:第一版把任何含 hooks/ 的命令都拿去跑 -c 探針)。
    翻紅釘:Q 段拿掉 → ②紅;計進 issues → ③紅;enforcement 不讀註冊 → ⑤紅;不篩自家掛鉤 → ⑥紅;
    正規式不收結尾 t 或不看目錄 → ⑦⑧紅;enforcement 多一個名單外的檔名 → ⑨紅;
    Codex 那一家的目錄判斷拿掉、或合併程式改了命令形狀 → ⑩紅。"""
    print("t_doctor_flags_stale_hook_python")
    import os as _os, json as _j, tempfile as _tf, subprocess as _sp
    m = _load_lumos_inproc()
    tmp = Path(_tf.mkdtemp(prefix="gctl-s10-"))
    old = tmp / "python3.9"
    old.write_text("#!/bin/sh\necho 'OLD 3.9.6'\nexit 1\n", encoding="utf-8")
    old.chmod(0o755)

    def settings(home, exes):
        d = home / ".claude"
        d.mkdir(parents=True, exist_ok=True)
        names = ("lumos-entry-hook.py", "impact-hook.py", "ci-status-hook.py")
        hooks = {"SessionStart": [{"hooks": [{"type": "command", "command": f'{e} "${{HOME}}/.claude/hooks/{names[i]}"'}
                                             for i, e in enumerate(exes)]}]}
        (d / "settings.json").write_text(_j.dumps({"hooks": hooks}), encoding="utf-8")
    bad = tmp / "bad"
    settings(bad, ["/nonexistent/python3.14", str(old)])
    fine = tmp / "fine"
    settings(fine, [sys.executable])
    seen, probs = m._hook_python_problems(bad)
    check("①不存在的路徑與舊版都列成問題", len(probs) == 2 and any("不存在" in p for p in probs) and any("3.9.6" in p for p in probs),
          str(probs))
    check("①註冊的是 3.14 時沒有問題", m._hook_python_problems(fine)[1] == [], str(m._hook_python_problems(fine)))
    v = mkvault()
    base = {k: val for k, val in _os.environ.items() if k not in ("CODEX_HOME",)}
    r_bad = _sp.run([sys.executable, GRAPHCTL, "--vault", str(v), "doctor"], capture_output=True, text=True,
                    env=dict(base, HOME=str(bad)))
    r_fine = _sp.run([sys.executable, GRAPHCTL, "--vault", str(v), "doctor"], capture_output=True, text=True,
                     env=dict(base, HOME=str(fine)))
    out = r_bad.stdout + r_bad.stderr
    check("②doctor 印軟提醒叫人重跑安裝", "掛鉤註冊的直譯器不見了或低於 3.14" in out and "lumos install" in out, out[-500:])
    import re as _re

    def n_issues(r):
        mm = _re.search(r"發現 (\d+) 個 issue|— (\d+) issues", r.stdout)
        return int(mm.group(1) or mm.group(2)) if mm else None
    check("③軟提醒不計 issues(收尾那行的問題數跟沒問題時一樣;doctor 不加 --strict 時回傳碼恆為 0,比回傳碼驗不到)",
          n_issues(r_bad) is not None and n_issues(r_bad) == n_issues(r_fine), f"bad={n_issues(r_bad)} fine={n_issues(r_fine)}")
    r_ci = _sp.run([sys.executable, GRAPHCTL, "--vault", str(v), "doctor", "--ci"], capture_output=True, text=True,
                   env=dict(base, HOME=str(bad)))
    check("④doctor --ci 不跑這段", "掛鉤註冊的直譯器不見了" not in r_ci.stdout + r_ci.stderr, "")
    rows = m.enforcement_status(root=tmp, home=bad)
    py = [x for x in rows if x["layer"] == "python"]
    check("⑤enforcement 的 python 列列出註冊的直譯器與問題(狀態維持 active,不動既有的分母;提醒交給 doctor Q 段)",
          py and py[0]["status"] == "active" and "/nonexistent/python3.14" in py[0]["detail"] and "重跑 lumos install" in py[0]["detail"],
          str(py))
    other = tmp / "other"
    (other / ".claude" / "hooks").mkdir(parents=True)
    side = tmp / "side-effect.log"
    notify = other / ".claude" / "hooks" / "notify.sh"
    notify.write_text(f'#!/bin/sh\necho "RAN $1" >> "{side}"\n', encoding="utf-8")
    notify.chmod(0o755)
    third = [str(notify), f'bash "{notify}"', 'if [ -f "$HOME/.orca/agent-hooks/x.sh" ]; then bash x; fi',
             f'{notify} "${{HOME}}/.claude/hooks/lumos-entry-hook.py"']
    (other / ".claude" / "settings.json").write_text(_j.dumps({"hooks": {"Stop": [{"hooks": [
        {"type": "command", "command": c} for c in third]}]}}), encoding="utf-8")
    seen, probs = m._hook_python_problems(other)
    check("⑥別的工具的掛鉤(直接寫腳本、bash 包一層、shell 條件式、第一段不是 python)不列、不執行",
          seen == [] and probs == [] and not side.exists(), f"{seen} {probs} side={side.exists()}")
    mix = tmp / "mix"
    (mix / ".claude").mkdir(parents=True)
    (mix / ".claude" / "settings.json").write_text(_j.dumps({"hooks": {"Stop": [{"hooks": [
        {"type": "command", "command": '/nonexistent/python3.14t "${HOME}/.claude/hooks/impact-hook.py"'},
        {"type": "command", "command": '/nonexistent/python3.13 /opt/other/lumos-entry-hook.py'},
        {"type": "command", "command": '/nonexistent/python3.12 /tmp/foreign/.claude/hooks/ci-status-hook.py'}]}]}}), encoding="utf-8")
    seen, probs = m._hook_python_problems(mix)
    check("⑦free-threaded 的 python3.14t 註冊也認得;⑧別的目錄(含別人家目錄底下的 .claude/hooks)裡同名的檔不算自家掛鉤",
          [e for _f, e, _w in seen] == ["/nonexistent/python3.14t"], str(seen))
    import re as _re2
    src = Path(GRAPHCTL).read_text(encoding="utf-8")
    body = src[src.index("def enforcement_status("):]
    body = body[:body.index("\ndef ", 10)]
    needles = set(_re2.findall(r'\("[\w-]+", "([\w.-]+\.py)"\)', body))
    check("⑨enforcement 各列找的掛鉤檔名都在自家掛鉤名單裡(名單只有一份)",
          len(needles) >= 5 and needles <= m._own_hook_scripts(), f"{sorted(needles)} vs {sorted(m._own_hook_scripts())}")
    merge = Path(GRAPHCTL).resolve().parent / "merge-claude-settings.py"
    real = tmp / "real"
    real.mkdir()
    _put_hooks(real / ".claude")
    _put_hooks(real / ".codex")
    menv = dict(base, HOME=str(real), CODEX_HOME=str(real / ".codex"))
    menv.pop("LUMOS_PYTHON", None)
    rc = [_sp.run([sys.executable, str(merge), *t], capture_output=True, text=True, env=menv).returncode
          for t in ([], ["--target", "codex"])]
    saved_ch = _os.environ.pop("CODEX_HOME", None)
    try:
        seen, probs = m._hook_python_problems(real)
    finally:
        if saved_ch is not None:
            _os.environ["CODEX_HOME"] = saved_ch
    fams = {f for f, _e, _w in seen}
    check("⑩拿合併程式真的寫出的兩家設定來餵:Claude 與 Codex 的註冊都認得、都判合格(安裝端改了命令形狀就會紅)",
          rc == [0, 0] and fams == {"claude", "codex"} and probs == [] and all(w == "合格" for _f, _e, w in seen),
          f"rc={rc} seen={seen} probs={probs}")


def t_update_prints_python314_notice_and_slim_strips_floor():
    """[S9] 新版 lumos 執行 update、消費專案的 pre-commit 還是舊的(沒有 python-path)→ 印一段升級注意,之後再更新不印;
    CI 裡找不到 3.14 時,說明多一行 setup-python 怎麼設;精簡版生成器的產物不含開頭那三行版本檢查
    (Projects/最低Python版本改3.14_計劃 做法第 8、10 點)。
    ★前提講明★:①② 直接呼叫新版的 _vendor_toolchain,等於「執行 update 的已經是新程式」——同一台機器第二個專案起才是這樣。
    第一個專案的 update 由拉新之前就載進記憶體的舊程式執行,印不出升級注意(代碼審 r1);那一段靠 ④:失敗現場自己講清楚。
    翻紅釘:升級注意拿掉 → ①紅;不看舊 pre-commit 一律印 → ②紅;生成器不剝 → ③紅;CI 那行拿掉 → ④紅。"""
    print("t_update_prints_python314_notice_and_slim_strips_floor")
    import os as _os, io as _io, contextlib as _cl, tempfile as _tf, subprocess as _sp
    tmp = Path(_tf.mkdtemp(prefix="gctl-s9-"))
    src = tmp / "src"
    (src / "scripts" / "hooks").mkdir(parents=True)
    (src / "scripts" / "install-graph-toolchain.sh").write_text("#!/bin/sh\n", encoding="utf-8")
    (src / "scripts" / "hooks" / "pre-commit").write_text("#!/bin/bash\n# 新版:問 lumos python-path\n", encoding="utf-8")
    (src / "scripts" / "templates").mkdir()
    (src / "scripts" / "templates" / "graph-discipline.md").write_text("紀律:{{KG}}", encoding="utf-8")
    _sp.run(["git", "-C", str(src), "init", "-q"], capture_output=True)
    root = tmp / "consumer"
    (root / "scripts" / "hooks").mkdir(parents=True)
    (root / "scripts" / "hooks" / "pre-commit").write_text("#!/bin/bash\nCC_PY=\"$(command -v python3)\"\n", encoding="utf-8")
    _sp.run(["git", "-C", str(root), "init", "-q"], capture_output=True)
    saved = {k: _os.environ.get(k) for k in ("HOME", "LUMOS_HOME", "CODEX_HOME")}
    outs = []
    try:
        _os.environ.update(HOME=str(tmp / "home"), LUMOS_HOME=str(src), CODEX_HOME=str(tmp / "home" / ".codex"))
        (tmp / "home").mkdir()
        for _ in range(2):
            mod = _load_lumos_mod("lumos_s9")
            buf = _io.StringIO()
            with _cl.redirect_stdout(buf), _cl.redirect_stderr(_io.StringIO()):
                mod._vendor_toolchain(src, root, "consumer", no_pull=True)
            outs.append(buf.getvalue())
    finally:
        for k, v in saved.items():
            if v is None:
                _os.environ.pop(k, None)
            else:
                _os.environ[k] = v
    check("①從舊版更新上來:印升級注意(要 3.14、CI、LUMOS_PYTHON、重跑 install)", "升級注意" in outs[0] and "3.14" in outs[0]
          and "LUMOS_PYTHON" in outs[0] and "lumos install" in outs[0], outs[0][-500:])
    check("②已經是新版再更新:不印", "升級注意" not in outs[1], outs[1][-300:])
    repo = Path(GRAPHCTL).resolve().parent.parent
    dist = tmp / "dist-lumos"
    r = _sp.run([sys.executable, str(repo / "scripts" / "slim-gen.py"), "--outfile", str(dist)], capture_output=True, text=True)
    body = dist.read_text(encoding="utf-8") if dist.exists() else ""
    check("③精簡版產物不含開頭版本檢查的呼叫", r.returncode == 0 and bool(body)
          and 'if __name__ == "__main__":\n    _py_floor_gate()' not in body, r.stderr[-300:])
    m = _load_lumos_inproc()
    saved = {k: _os.environ.get(k) for k in ("CI", "GITHUB_ACTIONS")}
    try:
        for k in saved:
            _os.environ.pop(k, None)
        local = m._py_floor_message([("python3", "版本 3.9.6,低於 3.14")])
        _os.environ["GITHUB_ACTIONS"] = "true"
        ci = m._py_floor_message([("python3", "版本 3.9.6,低於 3.14")])
    finally:
        for k, v in saved.items():
            if v is None:
                _os.environ.pop(k, None)
            else:
                _os.environ[k] = v
    check("④CI 裡找不到 3.14:說明多一行 setup-python 設 3.14;本機不印這行", "setup-python" in ci and '"3.14"' in ci
          and "setup-python" not in local, ci[-300:])
