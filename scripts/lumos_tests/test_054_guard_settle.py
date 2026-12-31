# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_054_guard_settle:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ═══ 存量漂移守衛(Projects/存量漂移防線_計劃)甲:狀態指令連帶處理 ═══

_DR_VAULT = "docs/kg-knowledge"


def _dr_guard_text(status="pending", home="Systems/Pay", claim="大額退費要人工核可", why="下游介面還沒定案",
                   plan="Projects/退款_計劃", prose=True, settled_why=False):
    """一篇 guard plan 樣板長相的守衛紀錄(直接寫檔,不經指令——用來造「舊版 settle 轉正後留著預告句」的現場)。"""
    wline = f"  WHY:[2026-09-01]預告這條合約但還沒做:{why}" + ("(2026-09-20 已轉正)" if settled_why else "")
    summ = [wline, "  TEST:還沒有測試在守這條;最遲 2099-12-31 要做完,負責人 enzo"] if prose else ["  KEY:x"]
    body = [f"預告的合約:{claim}", ""]
    if prose:
        body += [f"為什麼還不做:{why}", "", "做完之後跑 `lumos guard settle` 轉正,不要手改狀態。"]
    return ("---\ntype: verification\nstatus: " + status + "\ncreated: 2026-09-01\nupdated: 2026-09-01\n"
            "due: 2099-12-31\nowner: enzo\nguards:\n  - " + home + "\nphases:\n  - P1\nplan_refs:\n"
            f"  - \"[[{plan}]]\"\ntags:\n  - type/verification\n  - status/{status}\nsummary: |-\n"
            + "\n".join(summ) + "\n---\n# G\n\n" + "\n".join(body) + "\n")


def _dr_repo(cfg=None, golive=True):
    """存量漂移的測試專案:每支檔有家那個骨架 + 含 drift check 上線標記的推送前掛鉤 + 家筆記 Pay 與計劃。"""
    root = _nh_repo(cfg)
    if golive:
        _nh_file(root, "scripts/hooks/pre-push", "#!/bin/bash\n# lumos drift check\n")
    _nh_node(root, "Pay", summary="FLOW:a")
    _nh_node(root, "退款_計劃", typ="project", folder="Projects", resp=None, summary="KEY:p")
    _nh_commit(root, "init")
    return root


def _dr(root, *args, env=None):
    import subprocess as sp, os as _os
    e = dict(_os.environ)
    e.pop("LUMOS_SKIP_DRIFT_CHECK", None)
    if env:
        e.update(env)
    r = sp.run([sys.executable, GRAPHCTL, "drift", *args, "--repo", str(root)], capture_output=True, timeout=150, text=True, env=e)
    return r.returncode, r.stdout + r.stderr


def _dr_scan(vault, *extra):
    import json as _j
    r = run(vault, "drift", "scan", "--json", *extra)
    return _j.loads(r.stdout)["findings"] if r.returncode == 0 else r.stdout + r.stderr


def t_guard_settle_rewrites_planned_prose():
    """[S4] settle 轉正把 guard plan 寫的四種預告句改成歷史說法、其他行不動、status 同一次寫入;
    新版轉正後的推送不被自己的 c1 擋;找不到句型時提醒但照樣成功。

    翻紅釘:拿掉 _guard_settle_rewrite 的呼叫 → ②③紅;第四句前綴拿掉反引號 → ② 第四句紅;
    c1 改成子字串比對(不從行首)→ ⑤ 被「預告當時為什麼還不做」擋紅。
    """
    print("t_guard_settle_rewrites_planned_prose")
    import datetime
    today = datetime.date.today().isoformat()
    root = _dr_repo(cfg={"drift_check": {"gate": "block"}})
    vault = root / _DR_VAULT
    base = _na_head(root)
    _gp(vault, "guard", "plan", "Systems/Pay", "大額退費要人工核可", "--plan", "Projects/退款_計劃",
        "--phase", "P1", "--due", "2099-12-31", "--why", "下游介面還沒定案", "--owner", "enzo", "--name", "大額退費")
    g = [x for x in (vault / "Verification").glob("*.md")][0]
    before = g.read_text(encoding="utf-8")
    check("①前置:樣板真的寫了四種預告句", all(x in before for x in (
        "TEST:還沒有測試在守這條", "]預告這條合約但還沒做:", "\n為什麼還不做:", "做完之後跑 `lumos guard settle` 轉正")), before)
    _nh_commit(root, "plan")
    r = run(vault, "guard", "settle", "Verification/" + g.stem, "--test", "t_refund_manual")
    after = g.read_text(encoding="utf-8")
    check("①settle 成功", r.returncode == 0, r.stdout + r.stderr)
    check("②TEST 句改成哪天轉正、由家筆記的正式行守,不寫測試名",
          f"TEST:[{today}] 預告已轉正,合約改由 [[Systems/Pay]] 的正式合約行守" in after and "t_refund_manual" not in after, after)
    check("②WHY 句行尾加已轉正", f"預告這條合約但還沒做:下游介面還沒定案({today} 已轉正)" in after, after)
    check("②正文「為什麼還不做」改成預告當時", "\n預告當時為什麼還不做:下游介面還沒定案" in after and "\n為什麼還不做:" not in after, after)
    check("②第四句整行換成已轉正", f"\n({today} 已轉正)\n" in after and "做完之後跑" not in after, after)
    check("③status 與標籤同一次改成 pass", "status: pass" in after and "status/pass" in after and "status/pending" not in after, after)
    check("③其他行一字不動", "預告的合約:大額退費要人工核可" in after and "due: 2099-12-31" in after, after)
    fs = _dr_scan(vault)
    check("④新版轉正後 scan 沒有 c1", isinstance(fs, list) and not [f for f in fs if f["kind"] == "c1"], str(fs))
    _nh_commit(root, "settle")
    rc, out = _dr(root, "check", "--diff", f"{base}..HEAD")
    check("⑤轉正後緊接的推送不被自己的 c1 擋", rc == 0 and "c1" not in out, out)
    # 找不到句型:手改掉 TEST 句 → 提醒、照樣成功
    _gp(vault, "guard", "plan", "Systems/Pay", "另一條合約", "--plan", "Projects/退款_計劃",
        "--phase", "P1", "--due", "2099-12-31", "--why", "還沒定", "--owner", "enzo", "--name", "另一條")
    g2 = [x for x in (vault / "Verification").glob("*.md") if "另一條" in x.stem][0]
    g2.write_text(g2.read_text(encoding="utf-8").replace("TEST:還沒有測試在守這條", "TEST:作者自己改寫過"), encoding="utf-8")
    r2 = run(vault, "guard", "settle", "Verification/" + g2.stem, "--test", "t_other")
    check("⑥找不到句型:照樣成功並提醒那一句", r2.returncode == 0 and "找不到摘要的 TEST 預告句" in r2.stdout,
          r2.stdout + r2.stderr)
    check("⑥手改過的那句不動", "TEST:作者自己改寫過" in g2.read_text(encoding="utf-8"), g2.read_text(encoding="utf-8"))


def t_guard_settle_recovers_half_done():
    """[S5] 家筆記已經是正式行(其他標記不影響)而守衛紀錄還是 pending:只補第二步;已經 pass 而且預告句都改過了:印已轉正、回 0
    (pass 還留著預告句時會補改,見 t_guard_settle_pass_completes_prose;存量漂移改法 [S3])。

    翻紅釘:拿掉 _guard_formal_line 那個分支 → ①紅(找不到預告行擋下);拿掉 _guard_settle_pass 裡「沒有預告句就回 0」→ ③紅。
    """
    print("t_guard_settle_recovers_half_done")
    v = mkvault()
    write(v, "Systems/Pay.md", "type: system\nstatus: doing\nsummary: |-\n  FLOW:a", body="# Pay\n")
    write(v, "Projects/退款_計劃.md", "type: project\nstatus: doing", body="# 退款\n")
    _gp(v, "guard", "plan", "Systems/Pay", "大額退費要人工核可", "--plan", "Projects/退款_計劃",
        "--phase", "P1", "--due", "2099-12-31", "--why", "還沒定", "--owner", "enzo", "--name", "大額退費")
    g = list((v / "Verification").glob("*.md"))[0]
    pay = v / "Systems" / "Pay.md"
    t = pay.read_text(encoding="utf-8")
    import re as _re
    t2 = _re.sub(r"  KEY:★INVARIANT-PLANNED★ 大額退費要人工核可.*",
                 "  KEY:★INVARIANT★ 大額退費要人工核可 [test:t_refund] [audit:opus/2026-09-20]", t)
    pay.write_text(t2, encoding="utf-8")
    check("①前置:家筆記已是正式行、守衛紀錄還是 pending", "★INVARIANT-PLANNED★" not in t2
          and "status: pending" in g.read_text(encoding="utf-8"), t2)
    r = run(v, "guard", "settle", "Verification/" + g.stem, "--test", "t_refund")
    check("①做到一半:只補守衛紀錄、成功", r.returncode == 0 and "只補守衛紀錄" in r.stdout, r.stdout + r.stderr)
    check("②守衛紀錄轉成 pass、預告句改寫", "status: pass" in g.read_text(encoding="utf-8")
          and "還沒有測試在守" not in g.read_text(encoding="utf-8"), g.read_text(encoding="utf-8"))
    check("②家筆記那行沒被再動", pay.read_text(encoding="utf-8") == t2, pay.read_text(encoding="utf-8"))
    r2 = run(v, "guard", "settle", "Verification/" + g.stem, "--test", "t_refund")
    check("③已經 pass、預告句都改過了:印已轉正、回 0", r2.returncode == 0 and "已轉正,不用再做" in r2.stdout, r2.stdout + r2.stderr)
    g.write_text(g.read_text(encoding="utf-8").replace("status: pass", "status: abandoned"), encoding="utf-8")
    r3 = run(v, "guard", "settle", "Verification/" + g.stem, "--test", "t_refund")
    check("④墓碑照舊擋", r3.returncode == 2, r3.stdout + r3.stderr)


def t_guard_commands_hold_vault_lock():
    """[S19] guard plan/settle/abandon 讀家筆記時已經拿著寫入鎖(從讀到寫整段在鎖裡,另一個程序才蓋不掉)。

    翻紅釘:把任一支的 `with _vault_write_lock` 拿掉 → 對應那條紅。
    """
    print("t_guard_commands_hold_vault_lock")
    m = _load_lumos_inproc()
    v = mkvault()
    write(v, "Systems/Pay.md", "type: system\nstatus: doing\nsummary: |-\n  FLOW:a", body="# Pay\n")
    write(v, "Projects/退款_計劃.md", "type: project\nstatus: doing", body="# 退款\n")
    seen = []
    orig = m.load_raw_for_edit

    def spy(path, *a, **kw):
        if Path(path).name == "Pay.md":
            seen.append(bool(m._VAULT_LOCK_HELD))
        return orig(path, *a, **kw)
    import contextlib, io
    m.load_raw_for_edit = spy
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            rc = m.cmd_guard_plan(m.Env(v), "Systems/Pay", "合約甲", "Projects/退款_計劃", "P1", "2099-12-31",
                                  "還沒定", "enzo", name="合約甲")
        check("①plan 讀家筆記時拿著鎖", rc == 0 and seen and all(seen), f"rc={rc} {seen}")
        g = [x for x in (v / "Verification").glob("*.md")][0]
        seen.clear()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            rc = m.cmd_guard_settle(m.Env(v), "Verification/" + g.stem, "t_a")
        check("②settle 讀家筆記時拿著鎖", rc == 0 and seen and all(seen), f"rc={rc} {seen}")
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            m.cmd_guard_plan(m.Env(v), "Systems/Pay", "合約乙", "Projects/退款_計劃", "P1", "2099-12-31",
                             "還沒定", "enzo", name="合約乙")
        g2 = [x for x in (v / "Verification").glob("*.md") if "合約乙" in x.stem][0]
        run(v, "signoff", "Verification/" + g2.stem, "--note", "確認不做了", "--ref", "Verification/" + g2.stem)
        seen.clear()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            rc = m.cmd_guard_abandon(m.Env(v), "Verification/" + g2.stem, "決定不做")
        check("③abandon 讀家筆記時拿著鎖", rc == 0 and seen and all(seen), f"rc={rc} {seen}")
    finally:
        m.load_raw_for_edit = orig
    check("④鎖用完放掉", not m._VAULT_LOCK_HELD, str(m._VAULT_LOCK_HELD))


def t_set_plan_closed_lists_followups():
    """[S6] lumos set 把計劃改成 done/superseded 時列連帶待辦:有連結的開著的 Issue(寫方向)、跟 c3 同一個集合的
    pending 驗證紀錄,每項附檢視指令;其他狀態、非計劃不多印;改狀態本身照舊成功。

    翻紅釘:拿掉 set 那段 _drift_print_followups → ①紅;_drift_c3_hit 的 override 拿掉 → ③V1 紅。
    """
    print("t_set_plan_closed_lists_followups")
    v = mkvault()
    (v / "Issues").mkdir()
    write(v, "Projects/P_計劃.md", "type: project\nstatus: doing", body="# P\n見 [[Issues/I3]]\n")
    write(v, "Projects/Q_計劃.md", "type: project\nstatus: doing", body="# Q\n")
    write(v, "Issues/I1.md", "type: issue\nstatus: open", body="# I1\n跟 [[Projects/P_計劃]] 有關\n")
    write(v, "Issues/I2.md", "type: issue\nstatus: done", body="# I2\n跟 [[Projects/P_計劃]] 有關\n")
    write(v, "Issues/I3.md", "type: issue\nstatus: doing", body="# I3\n")
    write(v, "Verification/V1.md", 'type: verification\nstatus: pending\nplan_refs:\n  - "[[Projects/P_計劃]]"', body="# V1\n")
    write(v, "Verification/V2.md", 'type: verification\nstatus: pending\nplan_refs:\n  - "[[Projects/P_計劃]]"\n'
          '  - "[[Projects/Q_計劃]]"', body="# V2\n")
    write(v, "Verification/V3.md", 'type: verification\nstatus: pending\nguards:\n  - Systems/X\nplan_refs:\n'
          '  - "[[Projects/P_計劃]]"', body="# V3\n")
    r = run(v, "set", "Projects/P_計劃", "status", "done")
    out = r.stdout
    check("①改狀態成功並列連帶待辦", r.returncode == 0 and "連帶待辦" in out, out + r.stderr)
    check("②開著的 Issue 列出並寫方向", "Issues/I1(open,它連到計劃)" in out and "Issues/I3(doing,計劃連到它)" in out, out)
    check("②已結案的 Issue 不列", "Issues/I2" not in out, out)
    check("③跟 c3 同一個集合:V1 列、另一份計劃還開著的 V2 不列、守衛紀錄 V3 不列",
          "Verification/V1" in out and "Verification/V2" not in out and "Verification/V3" not in out, out)
    check("③每項附檢視指令、不給改狀態的指令", "lumos context Issues/I1" in out and "lumos set Issues" not in out, out)
    r2 = run(v, "set", "Projects/Q_計劃", "status", "doing")
    check("④不是收尾狀態不多印", r2.returncode == 0 and "連帶待辦" not in r2.stdout, r2.stdout)
    r3 = run(v, "set", "Issues/I3", "status", "done")
    check("④不是計劃不多印", r3.returncode == 0 and "連帶待辦" not in r3.stdout, r3.stdout)


def t_drift_state_consistency_checks():
    """[S7] c1–c5 各自成立與不成立判對、每筆回報所在行(c1 一句一筆);c3 排除空的/壞的/非計劃的 plan_refs 與守衛紀錄;
    c4 同一句有「未提交」與「工作樹」照樣成立、「釘在某提交的乾淨工作樹」不成立。

    翻紅釘:c4 加回「含工作樹就排除」→ ⑤E3 那種寫法紅;c1 改成一篇一筆 → ②紅;c3 拿掉「全都是計劃」→ ④紅。
    """
    print("t_drift_state_consistency_checks")
    v = mkvault()
    (v / "Issues").mkdir()
    write(v, "Systems/Pay.md", "type: system\nstatus: doing\nsummary: |-\n"
          "  KEY:★INVARIANT★ 半套的合約 [test:t_x] [audit:opus/2026-09-01]", body="# Pay\n")
    write(v, "Projects/Done_計劃.md", "type: project\nstatus: done", body="# D\n")
    write(v, "Projects/Open_計劃.md", "type: project\nstatus: doing", body="# O\n")
    (v / "Verification" / "G1.md").write_text(_dr_guard_text("pass"), encoding="utf-8")
    (v / "Verification" / "G2.md").write_text(_dr_guard_text("pass", prose=False), encoding="utf-8")
    (v / "Verification" / "G3.md").write_text(_dr_guard_text("pass", settled_why=True).replace(
        "  TEST:還沒有測試在守這條;最遲 2099-12-31 要做完,負責人 enzo\n", "").replace("為什麼還不做:", "預告當時為什麼還不做:")
        .replace("做完之後跑 `lumos guard settle` 轉正,不要手改狀態。", "(2026-09-20 已轉正)"), encoding="utf-8")
    (v / "Verification" / "G4.md").write_text(_dr_guard_text("pending", claim="半套的合約"), encoding="utf-8")
    write(v, "Issues/I.md", "type: issue\nstatus: open", body="# I\n[[Projects/Done_計劃]]\n")
    write(v, "Verification/V_ok.md", 'type: verification\nstatus: pending\nplan_refs:\n  - "[[Projects/Done_計劃]]"', body="# v\n")
    write(v, "Verification/V_empty.md", "type: verification\nstatus: pending\nplan_refs: []", body="# v\n")
    write(v, "Verification/V_ghost.md", 'type: verification\nstatus: pending\nplan_refs:\n  - "[[Projects/不存在]]"', body="# v\n")
    write(v, "Verification/V_issue.md", 'type: verification\nstatus: pending\nplan_refs:\n  - "[[Issues/I]]"', body="# v\n")
    write(v, "Verification/V_mixed.md", 'type: verification\nstatus: pending\nplan_refs:\n  - "[[Projects/Done_計劃]]"\n'
          '  - "[[Projects/Open_計劃]]"', body="# v\n")
    write(v, "Verification/E3.md", "type: verification\nstatus: pass\nvalid_under: 僅本工作樹(未提交、未過代碼審);全套測試", body="# e\n")
    write(v, "Verification/Clean.md", "type: verification\nstatus: pass\nvalid_under: 釘在提交 abc123 的乾淨工作樹", body="# c\n")
    fs = _dr_scan(v)
    check("①scan 跑得起來", isinstance(fs, list), str(fs))
    if not isinstance(fs, list):
        return
    by = lambda k: sorted((f["path"], f["line"]) for f in fs if f["kind"] == k)
    g1 = (v / "Verification" / "G1.md").read_text(encoding="utf-8").split("\n")
    want = sorted(("Verification/G1.md", i + 1) for i, l in enumerate(g1)
                  if l.strip().startswith(("WHY:[", "TEST:還沒有", "為什麼還不做:", "做完之後跑")))
    check("②c1 一句一筆、四句都在、行號對", by("c1") == want and len(want) == 4, f"{by('c1')} vs {want}")
    check("②c1 不列沒有預告句的、也不列已改成歷史說法的", not any(p in ("Verification/G2.md", "Verification/G3.md")
                                                   for p, _l in by("c1")), str(by("c1")))
    check("③c2:開著的 Issue 連到收尾計劃,回報 status 那行", by("c2") == [("Issues/I.md", 3)], str(by("c2")))
    check("④c3 只列 plan_refs 全是已收尾計劃的那篇", [p for p, _l in by("c3")] == ["Verification/V_ok.md"], str(by("c3")))
    check("⑤c4:同一句有未提交與工作樹照樣成立;乾淨工作樹不成立", [p for p, _l in by("c4")] == ["Verification/E3.md"], str(by("c4")))
    check("⑥c5:pending 但家筆記已是正式行(audit 標記不影響)", [p for p, _l in by("c5")] == ["Verification/G4.md"], str(by("c5")))


def t_drift_check_state_events_in_range():
    """[S8][S1][S3] 推送範圍裡有守衛紀錄 pending→pass 且留著預告句 → 擋那一篇的 c1;c2–c5 只列出;範圍外的不擋、scan 照列;
    三態開關、略過只認 1、上線點之前的不查;表態要提交才算、改那行就失效並印舊理由、理由太短拒絕。

    翻紅釘:c1 不看「範圍裡轉正」→ ⑤範圍外那篇紅;表態讀工作目錄 → ⑧紅;略過改成有設就跳 → ③紅。
    """
    print("t_drift_check_state_events_in_range")
    import json as _j
    root = _dr_repo(cfg={"drift_check": {"gate": "block"}})
    vault = root / _DR_VAULT
    (vault / "Issues").mkdir(exist_ok=True)
    (vault / "Verification" / "Old.md").write_text(_dr_guard_text("pass", claim="早就轉正的"), encoding="utf-8")
    (vault / "Verification" / "G.md").write_text(_dr_guard_text("pending"), encoding="utf-8")
    _nh_file(root, f"{_DR_VAULT}/Issues/I.md", "---\ntype: issue\nstatus: open\n---\n# I\n[[Projects/退款_計劃]]\n")
    _nh_commit(root, "base")
    base = _na_head(root)
    g = vault / "Verification" / "G.md"
    g.write_text(g.read_text(encoding="utf-8").replace("status: pending", "status: pass").replace("status/pending", "status/pass"),
                 encoding="utf-8")
    p = vault / "Projects" / "退款_計劃.md"
    p.write_text(p.read_text(encoding="utf-8").replace("status: doing", "status: done").replace("status/doing", "status/done"),
                 encoding="utf-8")
    _nh_commit(root, "舊版 settle 的轉正,順手收尾計劃")
    rng = f"{base}..HEAD"
    rc, out = _dr(root, "check", "--diff", rng)
    check("①block:範圍裡轉正還留著預告句 → rc1", rc == 1 and "Verification/G.md" in out, out)
    check("②c1 一句一筆都列出", out.count("[c1 ") == 4, out)
    check("②c2 只列出(計劃在範圍裡收尾、連著開著的 Issue)", "只列出" in out and "Issues/I.md" in out, out)
    check("⑤範圍外早就轉正的那篇不擋", "Old.md" not in out, out)
    fs = _dr_scan(vault)
    check("⑤但 scan 照列範圍外那篇", any(f["path"] == "Verification/Old.md" and f["kind"] == "c1" for f in fs), str(fs)[:300])
    rc, out = _dr(root, "check", "--diff", rng, env={"LUMOS_SKIP_DRIFT_CHECK": "1"})
    check("③略過設成 1:放行並記 skipped-env", rc == 0 and "skipped-env" in (vault.parent / ".governance-log.jsonl").read_text(
        encoding="utf-8"), out)
    rc, out = _dr(root, "check", "--diff", rng, env={"LUMOS_SKIP_DRIFT_CHECK": "0"})
    check("③設成別的值不算略過", rc == 1, out)
    (root / ".lumos" / "config.json").write_text(_j.dumps({"drift_check": {"gate": "warn"}}), encoding="utf-8")
    _nh_commit(root, "warn")
    rc, out = _dr(root, "check", "--diff", rng)
    check("④warn:只印、rc0、記 warned", rc == 0 and "提醒(drift_check.gate=warn" in out and "\"warned\"" in (
        vault.parent / ".governance-log.jsonl").read_text(encoding="utf-8"), out)
    (root / ".lumos" / "config.json").write_text(_j.dumps({"drift_check": {"gate": "off"}}), encoding="utf-8")
    _nh_commit(root, "off")
    rc, out = _dr(root, "check", "--diff", rng)
    check("④off:放行", rc == 0 and "關掉" in out, out)
    (root / ".lumos" / "config.json").write_text(_j.dumps({"drift_check": {"gate": "block"}}), encoding="utf-8")
    _nh_commit(root, "block again")
    # 表態
    lines = g.read_text(encoding="utf-8").split("\n")
    nums = [i + 1 for i, l in enumerate(lines) if l.strip().startswith(("WHY:[", "TEST:還沒有", "為什麼還不做:", "做完之後跑"))]
    r = run(vault, "drift", "ack", "Verification/G", str(nums[0]), "--kind", "c1", "--reason", "短")
    check("⑦理由少於 4 個字拒絕", r.returncode == 2, r.stdout + r.stderr)
    for n in nums:
        r = run(vault, "drift", "ack", "Verification/G", str(n), "--kind", "c1", "--reason", "歷史紀錄照留,不改")
    check("⑦表態寫進表態檔並記 acked", r.returncode == 0 and (root / "governance" / "drift-acks.jsonl").is_file()
          and "\"acked\"" in (vault.parent / ".governance-log.jsonl").read_text(encoding="utf-8"), r.stdout + r.stderr)
    rc, out = _dr(root, "check", "--diff", rng)
    check("⑧表態還沒提交:照擋(只認被推送頂端提交裡的表態檔)", rc == 1, out)
    _nh_commit(root, "acks")
    rc, out = _dr(root, "check", "--diff", f"{base}..HEAD")
    check("⑧表態提交後:不再擋", rc == 0, out)
    g.write_text(g.read_text(encoding="utf-8").replace("為什麼還不做:下游介面還沒定案", "為什麼還不做:下游介面還沒定案,改了一個字"),
                 encoding="utf-8")
    _nh_commit(root, "edit line")
    rc, out = _dr(root, "check", "--diff", f"{base}..HEAD")
    check("⑨改了那一行:表態失效照擋", rc == 1 and "為什麼還不做" in out, out)
    # 上線點:標記在範圍中段才出現,之前的轉正不查
    root2 = _dr_repo(cfg={"drift_check": {"gate": "block"}}, golive=False)
    v2 = root2 / _DR_VAULT
    (v2 / "Verification" / "G.md").write_text(_dr_guard_text("pending"), encoding="utf-8")
    _nh_commit(root2, "base")
    b2 = _na_head(root2)
    gg = v2 / "Verification" / "G.md"
    gg.write_text(gg.read_text(encoding="utf-8").replace("status: pending", "status: pass"), encoding="utf-8")
    _nh_commit(root2, "舊轉正")
    _nh_file(root2, "scripts/hooks/pre-push", "#!/bin/bash\n# lumos drift check\n")
    _nh_commit(root2, "上線")
    rc, out = _dr(root2, "check", "--diff", f"{b2}..HEAD")
    check("⑩上線點之前的轉正不查(起點截到推送前掛鉤出現標記的提交)", rc == 0, out)


def t_drift_check_default_gate_blocks():
    """沒寫設定時預設 block(Enzo 2026-09-30 裁定,三條門檻見 Projects/存量漂移防線_計劃〈做法〉第 4 節第 4 點):
    專案沒寫 drift_check → 轉正後留著預告句的推送回 1、印「擋下」;寫了 warn 的照舊只印、回 0。
    ①前置:同一個範圍寫 warn 時確實有一筆要處理(只印),證明後面的 rc1 是預設值造成的、不是場景本身壞了
    ②整份設定沒有(沒有 .lumos/config.json)→ block ③設定檔在、沒寫 drift_check → block ④設定解析:三種「沒寫」都回 block

    翻紅釘:_DRIFT_DEFAULT_GATE 改回 "warn" → ②③④紅。
    """
    print("t_drift_check_default_gate_blocks")
    import json as _j
    m = _load_lumos_inproc()
    for label, txt in (("沒有設定檔", None), ("空物件", b"{}"), ("只寫別的閘", b'{"note_audit": {"gate": "warn"}}')):
        mode, warns, explicit, osm = m._drift_config(txt)
        check(f"④{label}:預設 block、不算自己寫了;舊句檢查沒寫就照總開關(這裡是 block)",
              mode == "block" and warns == [] and explicit is False and osm == "block", str((mode, warns, explicit, osm)))
    root = _dr_repo(cfg={"drift_check": {"gate": "warn"}})
    vault = root / _DR_VAULT
    (vault / "Verification" / "G.md").write_text(_dr_guard_text("pending"), encoding="utf-8")
    _nh_commit(root, "base")
    base = _na_head(root)
    _dr_settle(root)
    _nh_commit(root, "舊版 settle 的轉正,預告句還留著")
    rc, out = _dr(root, "check", "--diff", f"{base}..HEAD")
    check("①前置:寫了 warn → 有要處理、只印、rc0", rc == 0 and "提醒(drift_check.gate=warn" in out
          and "Verification/G.md" in out, out[-600:])
    (root / ".lumos" / "config.json").unlink()
    _nh_commit(root, "拿掉設定檔")
    rc, out = _dr(root, "check", "--diff", f"{base}..HEAD")
    check("②沒有設定檔 → 預設 block:擋下、rc1", rc == 1 and out.count("擋下") >= 1 and "提醒(drift_check.gate=warn" not in out
          and "Verification/G.md" in out, out[-600:])
    (root / ".lumos" / "config.json").write_text(_j.dumps({"note_lint": {"gate": "on"}}), encoding="utf-8")
    _nh_commit(root, "設定檔在、沒寫 drift_check")
    rc, out = _dr(root, "check", "--diff", f"{base}..HEAD")
    check("③設定檔在、沒寫 drift_check → 預設 block:擋下、rc1", rc == 1 and "擋下" in out, out[-600:])


# ── 假 lumos 共用的握手回應(Projects/拆掉推送掛鉤配舊版lumos的相容_計劃〈範圍〉9)──
# 推送前掛鉤一開始叫 lumos hook-api 握手,版本不對整次擋下;所以每段會被掛鉤叫到的假 lumos(會回 python-path 的)都接這一段,
# 不各自寫一份(t_hook_fakes_answer_hook_api 掃測試總檔守)。自帶 import,接在假 lumos 的哪裡都行。
# FAKE_HOOK_API 沒設 → 印第 1 版、回 0;old → 照真的舊 lumos:標準輸出空、標準錯誤印「沒有這個指令」、回 2;
# broken → 回 1、什麼都不印(lumos 跑壞);int → 被 SIGINT 殺掉(回 130);其他值 → 原樣印那個值(可帶 \r)、回 0。
_HOOK_API_FAKE = (
    "import os as _ha_os, sys as _ha_sys, signal as _ha_sig\n"
    "if _ha_sys.argv[1:2] == ['hook-api']:\n"
    "    _ha = _ha_os.environ.get('FAKE_HOOK_API', '')\n"
    "    if _ha == 'old':\n"
    "        print('擋下:沒有「hook-api」這個指令。', file=_ha_sys.stderr); _ha_sys.exit(2)\n"
    "    if _ha == 'broken':\n"
    "        _ha_sys.exit(1)\n"
    "    if _ha == 'okrc1':\n"
    "        print('LUMOS-HOOK-API: 5'); _ha_sys.exit(1)\n"
    "    if _ha == 'int':\n"
    "        _ha_sig.signal(_ha_sig.SIGINT, _ha_sig.SIG_DFL); _ha_os.kill(_ha_os.getpid(), _ha_sig.SIGINT)\n"
    "    _ha_sys.stdout.write((_ha or 'LUMOS-HOOK-API: 5') + '\\n'); _ha_sys.exit(0)\n"
)


def _dr_hook_fakes(root):
    """推送前掛鉤的測試現場:假 lumos(記下每次被叫的參數;drift 子命令轉給真的 lumos)、假全套測試(跑了記一筆 SUITE)。
    放在工作目錄、不提交——drift check 讀的是被推送頂端提交的樹,跟它們無關;所以要在最後一個提交之後才放。
    FAKE_DRIFT_RC=<n>:drift 不轉給真的,印舊版工具那句「擋下:沒有 drift 這個指令」回 n;FAKE_DRIFT_SIG=1:drift 被 SIGTERM 殺掉;
    FAKE_SIG_CMD=<子命令>:那個子命令(home、note-shape、spec-gate、code-loop…)被 SIGTERM 殺掉;
    FAKE_INT_CMD=<子命令>:那個子命令被 SIGINT 殺掉(等同 Ctrl-C,回傳碼 130);
    FAKE_RC_CMD=<子命令>:<n>:那個子命令在標準錯誤印一句擋下原因、回 n(回頭重讀擋下回 1、舊版工具不認得 --gate 回 2)。"""
    import os as _os
    real = Path(GRAPHCTL).resolve()
    log = root / "argv.log"
    (root / "scripts" / "lumos").write_text(
        "#!/usr/bin/env python3\nimport sys, json, pathlib, os, subprocess, signal\n"
        f"pathlib.Path({str(log)!r}).open('a').write(' '.join(sys.argv[1:]) + '\\n')\n"
        "c = sys.argv[1] if len(sys.argv) > 1 else ''\n"
        "if c == 'python-path':\n    print(sys.executable); sys.exit(0)\n"
        + _HOOK_API_FAKE +
        "if c == 'drift' and os.environ.get('FAKE_DRIFT_SIG'):\n    os.kill(os.getpid(), signal.SIGTERM)\n"
        "if c and c == os.environ.get('FAKE_SIG_CMD'):\n    os.kill(os.getpid(), signal.SIGTERM)\n"
        "if c and c == os.environ.get('FAKE_INT_CMD'):\n    signal.signal(signal.SIGINT, signal.SIG_DFL); os.kill(os.getpid(), signal.SIGINT)\n"
        "if c and os.environ.get('FAKE_RC_CMD', '').startswith(c + ':'):\n"
        "    print('擋下:假的擋下原因', file=sys.stderr); sys.exit(int(os.environ['FAKE_RC_CMD'].split(':', 1)[1]))\n"
        "if c == 'drift' and os.environ.get('FAKE_DRIFT_RC'):\n"
        "    print('擋下:沒有「drift」這個指令。', file=sys.stderr); sys.exit(int(os.environ['FAKE_DRIFT_RC']))\n"
        f"if c == 'drift':\n    sys.exit(subprocess.run([sys.executable, {str(real)!r}, *sys.argv[1:]]).returncode)\n"
        "if c == 'impact' and '--json' in sys.argv:\n"
        "    print(json.dumps({'range': 'x', 'files': [], 'results': [], 'sync': {'touched_nodes': [], 'missing': []}, 'meta': {}}))\n"
        "elif c == 'pitfalls' and '--json' in sys.argv:\n"
        "    print(json.dumps({'tier': 'standard'}))\n"
        "sys.exit(0)\n", encoding="utf-8")
    _os.chmod(root / "scripts" / "lumos", 0o755)
    (root / "skills" / "lumos-project-notes").mkdir(parents=True, exist_ok=True)
    (root / "scripts" / "test_lumos.py").write_text(
        f"import pathlib\npathlib.Path({str(log)!r}).open('a').write('SUITE\\n')\nprint('1 passed, 0 failed')\n",
        encoding="utf-8")
    return log


def _dr_hook_run(root, stdin, args=(), hook=None, **env):
    """真的跑工具鏈的推送前掛鉤 → (rc, 假 lumos 的呼叫紀錄, 輸出)。args 是 git 給掛鉤的參數(遠端名、網址);
    hook 給了就跑那一支(測試造的改動版),不給跑工具鏈自己的。"""
    import subprocess as sp, os as _os
    hook = hook or Path(GRAPHCTL).resolve().parent / "hooks" / "pre-push"
    log = root / "argv.log"
    log.unlink(missing_ok=True)
    e = dict(_os.environ, GIT_DIR=str(root / ".git"), LUMOS_TEST_SHARDS="1")
    for k in ("LUMOS_SKIP_DRIFT_CHECK", "FAKE_DRIFT_RC", "FAKE_DRIFT_SIG", "FAKE_SIG_CMD", "FAKE_INT_CMD", "FAKE_RC_CMD"):
        e.pop(k, None)
    e.update(env)
    r = sp.run(["bash", str(hook), *args], cwd=str(root), input=stdin, capture_output=True, text=True, env=e, timeout=300)
    lines = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
    return r.returncode, lines, r.stdout + r.stderr


def _clkg_repo():
    """code-loop check 判定函式的現場:一個有一個提交的 git 專案、docs/ 在(治理帳寫得進去)。"""
    import subprocess as sp
    root = Path(tempfile.mkdtemp(prefix="gctl-clkg-"))
    sp.run(["git", "init", "-q", "-b", "feat", str(root)], capture_output=True)
    for k, v in (("user.email", "t@t.t"), ("user.name", "t"), ("commit.gpgsign", "false")):
        sp.run(["git", "-C", str(root), "config", k, v], capture_output=True)
    (root / "docs").mkdir()
    (root / "a.py").write_text("x = 1\n", encoding="utf-8")
    sp.run(["git", "-C", str(root), "add", "-A"], capture_output=True)
    sp.run(["git", "-C", str(root), "commit", "-qm", "init", "--no-verify"], capture_output=True)
    return root


class _ClkgFakes:
    """_clkg_run 換掉的那幾支(判定函式「問別人」的地方);照情境回固定答案,呼叫記進 calls。"""

    def __init__(self, head, sc):
        import subprocess as _sp
        self.head, self.sc, self.calls, self.real_run = head, sc, [], _sp.run

    def bt(self, repo_root, diff_range, skip=False, skip_note="", payload=None, advisory=False):
        self.calls.append(("bound", advisory))
        if self.sc["bt"] == "red":
            return {"status": "red", "reason": "受波及合約的測試沒過:t_fake_contract(1 支紅)"}
        return {"status": "green", "reason": "受波及合約的測試全綠(1 支)"}

    def disp(self, repo_root, pf_data, marker_sha, marker_branch, at_sha, t, deadline=None, merge_side=None,
             diff_range=None, merge_ledger=None):   # 跟 _dispositions_verdict 同簽名(情境題加了 diff_range、merge_ledger)
        self.calls.append(("disp", t))
        if self.sc["disp"]:
            return {"blocked": True, "gate_mode": "all", "applicable": 2, "checked": 0,
                    "problems": ["kt-fake-a:沒有表態", "kt-fake-b:沒有表態"]}
        return {"blocked": False, "gate_mode": "all", "applicable": 0, "checked": 0, "problems": []}

    def lint(self, repo_root, diff_range, deadline=None):
        self.calls.append(("lint",))
        if self.sc["lint"]:
            return {"blocked": True, "status": "blocked", "reason": "1 條新增的告警",
                    "new": [{"file": "a.py", "line": 1, "rule": "E999", "message": "假的告警", "key": "fp1"}], "ran": ["x"]}
        return {"blocked": False, "status": "clean", "ran": ["x"]}

    def read(self, repo_root, branch):
        return {"same": {"head_sha": self.head, "status": "passed"},
                "stale": {"head_sha": "1" * 40, "status": "passed"}}.get(self.sc["marker"])

    def merge(self, repo_root, marker_sha, raw_range, cache, t):
        if self.sc["merge_pass"]:
            return {"blocked": False, "tier": t, "reason": "有效留痕(合併提交:假的)"}, None
        return None, None

    def run(self, cmd, *a, **kw):
        import subprocess as _sp, json as _j
        if not (isinstance(cmd, (list, tuple)) and "pitfalls" in cmd):
            return self.real_run(cmd, *a, **kw)
        self.calls.append(("pitfalls",))
        out = {"fail": (2, "", "假的 pitfalls 失敗"), "nojson": (0, "沒有 JSON\n", ""), "exc": (0, "{壞掉的 JSON\n", "")}.get(
            self.sc["pf"], (0, _j.dumps({"tier": self.sc["tier"], "stack_questions_applicable": {}}) + "\n", ""))
        return _sp.CompletedProcess(cmd, *out)


def _clkg_run(root, *, keep_going, bt="green", tier="standard", disp=False, lint=False, pf="ok", marker=None,
              exempt=False, merge_pass=False, env_skip=False, advisory=False, as_json=False):
    """在行程內跑 code-loop check(把判定函式依賴的幾支換成假的,其餘照真的跑)→ (rc, stdout, stderr, 呼叫紀錄)。
    bt:受波及合約測試 green/red;tier:pitfalls 算出的分級;disp/lint:表態、新增告警閘擋不擋;
    pf:ok / fail(pitfalls 回非零)/ nojson / exc(吐壞掉的 JSON,解析時丟例外);marker:None / "same"(留痕 sha 相符)/ "stale";
    exempt:留痕過時但屬簿記豁免;merge_pass:合併提交認得到合進來那一側的留痕;env_skip:LUMOS_SKIP_CODE_LOOP=1。
    換掉的都是判定函式「問別人」的那幾支,判定函式自己與印訊息那段照真的跑。"""
    import io, contextlib, subprocess as _sp, os as _os
    m = _load_lumos_inproc()
    head = _na_head(root)
    fk = _ClkgFakes(head, {"bt": bt, "tier": tier, "disp": disp, "lint": lint, "pf": pf, "marker": marker, "merge_pass": merge_pass})
    swaps = {"_bound_tests_check": fk.bt, "_dispositions_verdict": fk.disp, "_lint_new_verdict": fk.lint,
             "_lint_new_config": lambda repo_root, **k: {"budget_sec": 5, "mode": "block"},
             "_codeloop_read": fk.read, "_codeloop_merge_side_pass": fk.merge,
             "_codeloop_record_valid": lambda r, a, b: (True, "中間只動簿記檔") if exempt else (False, "非純簿記增量"),
             "_mainline_ref": lambda repo_root, remote_only=False, **_k: None, "_arch_target_check_lines": lambda r, d, g: []}
    saved = {k: getattr(m, k) for k in swaps}
    old_env = _os.environ.pop("LUMOS_SKIP_CODE_LOOP", None)
    if env_skip:
        _os.environ["LUMOS_SKIP_CODE_LOOP"] = "1"
    out, err = io.StringIO(), io.StringIO()
    try:
        for k, v in swaps.items():
            setattr(m, k, v)
        _sp.run = fk.run
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = m.cmd_code_loop("check", repo=str(root), as_json=as_json, diff_range=f"{head}..{head}", at_sha=head,
                                 marker_branch="feat", bound_advisory=advisory, **({"keep_going": True} if keep_going else {}))
    finally:
        _sp.run = fk.real_run
        for k, v in saved.items():
            setattr(m, k, v)
        _os.environ.pop("LUMOS_SKIP_CODE_LOOP", None)
        if old_env is not None:
            _os.environ["LUMOS_SKIP_CODE_LOOP"] = old_env

    def norm(t):
        return t.replace(head, "<SHA>").replace(head[:8], "<SHA8>")
    return rc, norm(out.getvalue()), norm(err.getvalue()), fk.calls

# ── 推送前一次列出全部擋下原因(Projects/推送前一次列出全部擋下原因_計劃)──────────────────────────────────
# 掛鉤這邊的測試共用一支假 lumos:照子命令與環境變數決定回傳碼與輸出(計劃〈驗收條款〉的「測試怎麼搭」)。
# 現場:每支檔有家的骨架(有真提交、推送行指得到真 sha,逐 ref 那幾道才走得到)+ 已提交的簽名檔。
_PPC_FAKE = r'''#!/usr/bin/env python3
import sys, json, pathlib, os, subprocess, signal, glob, shutil, time
LOG, REAL = __LOG__, __REAL__
a = sys.argv[1:]
pathlib.Path(LOG).open('a').write(' '.join(a) + '\n')
c = a[0] if a else ''
rcs = {}
for part in filter(None, os.environ.get('FAKE_RCS', '').split(',')):
    k, _, v = part.partition(':')
    rcs[k] = int(v)
if c == 'python-path':
    print(os.environ.get('FAKE_PY_PATH') or sys.executable); sys.exit(0)
key = c + ('-help' if '--help' in a else '')
if c and key == os.environ.get('FAKE_SIG_CMD'):
    os.kill(os.getpid(), signal.SIGTERM)
if c and c == os.environ.get('FAKE_INT_CMD'):
    signal.signal(signal.SIGINT, signal.SIG_DFL); os.kill(os.getpid(), signal.SIGINT)
if c and c == os.environ.get('FAKE_HOOK_SIG_CMD'):
    os.kill(os.getppid(), getattr(signal, os.environ.get('FAKE_HOOK_SIG', 'SIGTERM')))
    time.sleep(0.5)
if c and c == os.environ.get('FAKE_RM_TMP_CMD'):
    for p in glob.glob(os.path.join(os.environ.get('TMPDIR', '/nonexistent'), 'lumos-prepush-*')):
        if os.path.isdir(p):
            shutil.rmtree(p, ignore_errors=True)
''' + _HOOK_API_FAKE + r'''if c and os.environ.get('FAKE_SAY'):
    # FAKE_SAY 指到一份 {子命令: 文字}:那個子命令照印到錯誤輸出、回 0(看真的那句話經過掛鉤還在不在)
    _say = json.loads(pathlib.Path(os.environ['FAKE_SAY']).read_text(encoding='utf-8')).get(c)
    if _say is not None:
        print(_say, file=sys.stderr); sys.exit(0)
if c == 'push-range' and os.environ.get('FAKE_PUSH_RANGE'):
    print(os.environ['FAKE_PUSH_RANGE']); sys.exit(0)
if c and c not in rcs and c in os.environ.get('FAKE_REAL_CMDS', '').split(','):
    # 測試點名的子命令交給真的 lumos 跑(例:沒開的專案真跑 contract-diff,看它在掛鉤裡是不是一個字都不印)
    sys.exit(subprocess.run([sys.executable, REAL, *a]).returncode)
if c == 'push-summary':
    if c in rcs:
        sys.exit(rcs[c])
    sys.exit(subprocess.run([sys.executable, REAL, *a]).returncode)
if c in rcs:
    print('擋下:假的 ' + c + ' 擋下原因', file=sys.stderr)
    if c == 'code-loop' and os.environ.get('FAKE_CL_TEXT'):
        print(os.environ['FAKE_CL_TEXT'], file=sys.stderr)
    if c == 'code-loop':
        line = os.environ.get('FAKE_CL_LINE', 'LUMOS-BLOCKS: review')
        if line != 'NONE':
            print(line)
    sys.exit(rcs[c])
if c == 'impact' and '--json' in a:
    print(json.dumps({'range': 'x', 'files': [], 'results': [], 'sync': {'touched_nodes': [], 'missing': []}, 'meta': {}}))
elif c == 'pitfalls' and '--json' in a:
    print(os.environ.get('FAKE_PITFALLS_JSON') or json.dumps({'tier': 'standard'}))
sys.exit(0)
'''

_PPC_SUITE = r'''import pathlib, os, subprocess, signal, time, sys
LOG = __LOG__
pathlib.Path(LOG).open('a').write('SUITE\n')
_sig = os.environ.get('FAKE_SUITE_SIG')
if _sig:
    # 先記下自己的 pid(測試拿它查「掛鉤結束後這一片還活著沒」),再送訊號:
    # 1/TERM:只對掛鉤送 TERM(被砍);HUP:只對掛鉤送 SIGHUP(掛斷);INT:對掛鉤所在的行程群組送 SIGINT(Ctrl-C 的樣子:
    # 終端機只送給前景群組,也就是掛鉤那一組;測試把掛鉤開在自己的群組裡);SUBHUP:只對跑測試的子殼(這一片的父行程)送 SIGHUP。
    # 送之前先起一個孫行程(片自己的子行程,像測試裡的 git、子行程),記下 pid,測試查它有沒有跟著被收掉(代碼審 r3 併發席 2)
    kid = subprocess.Popen(['sleep', str(float(os.environ.get('FAKE_SUITE_LINGER', '30')))])
    pathlib.Path(LOG).open('a').write('SUITE-PID %d\nSUITE-KID %d\n' % (os.getpid(), kid.pid))
    if os.environ.get('FAKE_SUITE_LATE_KID'):
        # 收到 TERM 的那一刻再起一個孫行程才結束:模擬「整組送 TERM 時群組成員正在 fork」,剛生出來的孩子沒收到那一發(代碼審 r4 併發席 1)
        def _late(_n, _f):
            late = subprocess.Popen(['sleep', str(float(os.environ.get('FAKE_SUITE_LINGER', '30')))])
            pathlib.Path(LOG).open('a').write('SUITE-LATE %d\n' % late.pid)
            os._exit(143)
        signal.signal(signal.SIGTERM, _late)
    gp = int(subprocess.run(['ps', '-o', 'ppid=', '-p', str(os.getppid())], capture_output=True, text=True).stdout.strip())
    if _sig == 'INT':
        os.killpg(os.getpgid(gp), signal.SIGINT)
    elif _sig == 'SUBHUP':
        os.kill(os.getppid(), signal.SIGHUP)
    else:
        os.kill(gp, signal.SIGHUP if _sig == 'HUP' else signal.SIGTERM)
    # 沒被收掉的話會在這裡睡很久(遠長於測試等它消失的時限),孤兒一定抓得到;測試收尾會把它砍掉
    time.sleep(float(os.environ.get('FAKE_SUITE_LINGER', '30')))
    pathlib.Path(LOG).open('a').write('SUITE-END\n')
if os.environ.get('FAKE_SUITE_RED'):
    print('  ✗ t_fake_red_case')
    print('  ✗ FAILED t_fake_red_case(1 條斷言)')   # 照真執行器的格式:紅的測試另印一行 ✗ FAILED <名字>
    print('0 passed, 1 failed')
    sys.exit(1)
print('1 passed, 0 failed')
'''

# 自主迴圈那支測試的假身:FAKE_AUTOLOOP_RED 有值時紅(只在測試把它放進現場時才會被叫)
_PPC_AUTOLOOP = r'''import os, sys
if os.environ.get('FAKE_AUTOLOOP_RED'):
    print('FAIL: t_fake_autoloop_case')
    print('Ran 3 tests in 0.1s')
    sys.exit(1)
print('Ran 3 tests in 0.1s')
'''


def _ppc_repo():
    """→ (root, 遠端舊值, 本地頂端)。假 lumos、假全套測試放工作目錄、不提交(跟 _dr_hook_fakes 同一個理由)。"""
    import os as _os
    root = _dr_repo()
    base = _na_head(root)
    _nh_node(root, "Pay", summary="FLOW:b")
    _nh_file(root, "governance/anchor-baseline.json", "{}\n")
    _nh_commit(root, "c")
    head = _na_head(root)
    log = root / "argv.log"
    (root / "scripts" / "lumos").write_text(
        _PPC_FAKE.replace("__LOG__", repr(str(log))).replace("__REAL__", repr(str(Path(GRAPHCTL).resolve()))), encoding="utf-8")
    _os.chmod(root / "scripts" / "lumos", 0o755)
    (root / "skills" / "lumos-project-notes").mkdir(parents=True, exist_ok=True)
    (root / "scripts" / "test_lumos.py").write_text(_PPC_SUITE.replace("__LOG__", repr(str(log))), encoding="utf-8")
    return root, base, head


def _ppc_env(root, env):
    import os as _os
    tmp = root.with_name(root.name + "-tmp")
    tmp.mkdir(exist_ok=True)
    e = {k: v for k, v in _os.environ.items() if not k.startswith("FAKE_") and k not in (
        "LUMOS_SKIP_DRIFT_CHECK", "LUMOS_SKIP_REREAD_CHECK", "LUMOS_SKIP_CODE_LOOP", "LUMOS_PUSH_ATTEMPT", "GIT_DIR")}
    e.update(GIT_DIR=str(root / ".git"), LUMOS_TEST_SHARDS="1", TMPDIR=str(tmp))
    e.update(env)
    return e


def _ppc_sigint_default():
    """起掛鉤前把 SIGINT 裝回預設:掛鉤平常由前景的 git 叫起;測試若跑在背景(推送前閘的分片),繼承來的「忽略 SIGINT」
    會讓 bash 的 INT 陷阱裝不上(進場就忽略的訊號不能再接),測 Ctrl-C 的斷言在分片裡假紅(2026-10-14 分片實測)。"""
    import signal
    signal.signal(signal.SIGINT, signal.SIG_DFL)


def _ppc_run(root, stdin, hook=None, hook_argv=(), **env):
    """用 /bin/bash(macOS 上是 3.2)真的跑推送前掛鉤 → (rc, 假 lumos 的呼叫紀錄, 輸出)。hook_argv=git 傳給掛鉤的參數(遠端名、網址)。"""
    import subprocess as sp
    hook = hook or Path(GRAPHCTL).resolve().parent / "hooks" / "pre-push"
    log = root / "argv.log"
    log.unlink(missing_ok=True)
    r = sp.run(["/bin/bash", str(hook), *hook_argv], cwd=str(root), input=stdin, capture_output=True, text=True,
               env=_ppc_env(root, env), timeout=300, preexec_fn=_ppc_sigint_default)
    lines = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
    return r.returncode, lines, r.stdout + r.stderr


def _ppc_rows(out):
    """彙總段裡逐筆那幾行 → [(閘名, ref 或 ""), …];沒有彙總段回 None。"""
    import re
    i = out.rfind("這次推送共有")
    if i < 0:
        return None
    rows = []
    for ln in out[i:].splitlines()[1:]:
        mm = re.match(r"^\s+\d+\. (\S+?)(?: \[([^\]]*)\])?:", ln)
        if mm:
            rows.append((mm.group(1), mm.group(2) or ""))
    return rows


def _ppc_rows_full(out):
    """彙總段裡逐筆那幾行 → [(閘名, ref 或 "", 原因), …];沒有彙總段回 None。"""
    import re
    i = out.rfind("這次推送共有")
    if i < 0:
        return None
    rows = []
    for ln in out[i:].splitlines()[1:]:
        mm = re.match(r"^\s+\d+\. (\S+?)(?: \[([^\]]*)\])?:(.*)$", ln)
        if mm:
            rows.append((mm.group(1), mm.group(2) or "", mm.group(3)))
    return rows


def _ppc_header(out):
    import re
    mm = re.search(r"這次推送共有 (\d+) 筆擋下\((\d+) 道閘\)", out)
    return (int(mm.group(1)), int(mm.group(2))) if mm else None


def _ppc_cleanup(root):
    import shutil
    shutil.rmtree(root, ignore_errors=True)
    shutil.rmtree(root.with_name(root.name + "-tmp"), ignore_errors=True)


_PPC_GATES = (("anchor", {"FAKE_RCS": "anchor:1"}), ("anchor-baseline", None), ("doctor", {"FAKE_RCS": "doctor:1"}),
              ("home", {"FAKE_RCS": "home:1"}), ("note-shape", {"FAKE_RCS": "note-shape:1"}),
              ("spec-gate", {"FAKE_RCS": "spec-gate:1"}), ("code-loop", {"FAKE_RCS": "code-loop:1"}),
              ("drift", {"FAKE_RCS": "drift:1"}), ("reread", {"FAKE_RCS": "note-audit:1"}))


def t_prepush_each_gate_blocks_alone():
    """[S6] 全套之前的 9 道閘逐道各讓它單獨擋一次:掛鉤每次都回 1、全套沒被跑到、彙總列出那一道(1 筆、1 道閘),
    而且排在它後面的閘照樣被叫(收集,不是遇錯就停)。
    ①前置:沒有任何一道擋時,9 道都真的被叫到、跑到全套、rc0——不然「擋下時全套沒跑」可能只是假全套根本不會被叫。
    翻紅釘:任一道的 pp_record_block 拿掉(擋下變成什麼都不記)→ 那一道 rc0、全套照跑而紅;
    任一道改回 exit 1 → 那一道「後面的閘照樣被叫」紅;判斷點拿掉 → 全部「全套沒跑」紅。"""
    print("t_prepush_each_gate_blocks_alone")
    _need_src("scripts/hooks/pre-push")
    root, base, head = _ppc_repo()
    try:
        stdin = f"refs/heads/main {head} refs/heads/main {base}\n"
        rc, lines, out = _ppc_run(root, stdin)
        called = {g: any(ln.startswith(p) for ln in lines) for g, p in (
            ("anchor", "anchor verify"), ("doctor", "doctor --ci"), ("home", "home check"), ("note-shape", "note-shape"),
            ("spec-gate", "spec-gate --push-check"), ("code-loop", "code-loop check --diff"), ("drift", "drift check"),
            ("reread", "note-audit reread-check"))}
        check("①前置:沒有一道擋 → 9 道(簽名檔那道是 git)都被叫到、跑到全套、rc0、不印彙總",
              rc == 0 and all(called.values()) and "SUITE" in lines and _ppc_header(out) is None,
              f"rc={rc} {called} {out[-400:]}")
        bl = root / "governance" / "anchor-baseline.json"
        for gate, env in _PPC_GATES:
            if env is None:
                bl.write_text("{}\n\n", encoding="utf-8")
                rc, lines, out = _ppc_run(root, stdin)
                _nh_git(root, "checkout", "--", "governance/anchor-baseline.json")
            else:
                rc, lines, out = _ppc_run(root, stdin, **env)
            rows = _ppc_rows(out)
            check(f"②{gate} 單獨擋:回 1、全套沒跑、彙總 1 筆 1 道閘、列出 {gate}",
                  rc == 1 and "SUITE" not in lines and _ppc_header(out) == (1, 1) and rows == [(gate, "")],
                  f"rc={rc} rows={rows} head={_ppc_header(out)} {out[-500:]}")
            check(f"③{gate} 擋下之後,排在最後的回頭重讀照樣被叫(收集)", any(ln.startswith("note-audit reread-check") for ln in lines),
                  str(lines[-4:]))
    finally:
        _ppc_cleanup(root)


def t_prepush_multi_ref_blocks():
    """[S14] 一次推兩個分支 ref、兩個都被每支檔有家擋:彙總兩筆(ref 欄有值)、閘數 1;推刪除照舊跳過、推 tag 照舊不跑代碼審判定,
    不多記也不漏記。
    翻紅釘:彙總不分 ref(同一道只記一筆)→ ①紅;ref 欄在多 ref 時不印 → ①紅;刪除不跳過 → ③多一筆紅;tag 跑了代碼審 → ④紅。"""
    print("t_prepush_multi_ref_blocks")
    _need_src("scripts/hooks/pre-push")
    root, base, head = _ppc_repo()
    try:
        two = f"refs/heads/main {head} refs/heads/main {base}\nrefs/heads/main {head} refs/heads/feat {base}\n"
        rc, lines, out = _ppc_run(root, two, FAKE_RCS="home:1")
        rows = _ppc_rows(out)
        check("①兩個 ref 都被同一道擋 → 彙總 2 筆 1 道閘,ref 欄分別是兩個 ref",
              rc == 1 and _ppc_header(out) == (2, 1) and rows == [("home", "refs/heads/main"), ("home", "refs/heads/feat")]
              and "SUITE" not in lines, f"rc={rc} {rows} {out[-500:]}")
        z = "0" * 40
        dt = f"(delete) {z} refs/heads/old {base}\nrefs/tags/v1 {head} refs/tags/v1 {base}\n"
        rc, lines, out = _ppc_run(root, dt, FAKE_RCS="home:1,code-loop:1")
        rows = _ppc_rows(out)
        homes = [ln for ln in lines if ln.startswith("home check")]
        check("②刪除+tag:每支檔有家只對 tag 那一行跑一次(刪除跳過)", len(homes) == 1, str(lines))
        # 推 tag 一律跑安全證據那一支(code-loop:1 讓它也擋,記成 code-loop 一筆;舊 lumos 的探針已拆,
        # Projects/拆掉推送掛鉤配舊版lumos的相容_計劃),這裡只看每支檔有家那一道刪除不記
        # 預期值寫死(不拿 rows 算出來的東西比 rows):推送行只有 tag 那一行(刪除不算),所以 ref 欄不印;
        # 擋下兩筆、兩道閘:每支檔有家一筆、代碼審判定(安全證據那一道,tag 專用)一筆,順序照閘名表(每支檔有家在前)
        check("③彙總恰好兩筆:每支檔有家(只有 tag 那一筆,刪除不記)與代碼審判定(安全證據),表頭 2 筆 2 道閘",
              rc == 1 and rows == [("home", ""), ("code-loop", "")] and _ppc_header(out) == (2, 2), f"rc={rc} {rows} {out[-400:]}")
        # ④ 的邏輯:推 tag 只跑安全證據那一道(--security-only),不跑分支用的 code-loop check --diff;
        # 上面 ③ 的 code-loop 那一筆因此一定來自 --security-only 那一次,不是分支路徑
        cl_calls = [ln for ln in lines if ln.startswith("code-loop check")]
        check("④推 tag 照舊不跑代碼審判定(分支用的 --diff 那一次沒被叫),只叫一次 --security-only",
              len(cl_calls) == 1 and "--security-only" in cl_calls[0] and "--diff" not in cl_calls[0], str(cl_calls))
    finally:
        _ppc_cleanup(root)


def t_prepush_block_survives_lost_record():
    """[S15] code-loop check 回 1 但輸出沒有 LUMOS-BLOCKS: 行、那一行是空的、或 reason_kind 不在對照表 → 掛鉤照樣回 1、記一筆 code-loop;
    擋下之後暫存檔寫不進去(暫存目錄在那一道跑的時候被刪掉)→ 掛鉤照樣回 1,彙總講明有幾筆原因沒寫進暫存檔。
    翻紅釘:掛鉤只照 LUMOS-BLOCKS 解析出的筆數記(解析不到就不記)→ ①②紅;判斷點改看暫存檔有沒有內容 → ④紅;
    寫暫存檔的 2>/dev/null 放回 >> 後面(開檔失敗的訊息擋不住)→ ④雜訊那條紅(代碼審 r1 邊界席 2)。"""
    print("t_prepush_block_survives_lost_record")
    _need_src("scripts/hooks/pre-push")
    root, base, head = _ppc_repo()
    try:
        stdin = f"refs/heads/main {head} refs/heads/main {base}\n"
        for label, line in (("沒有那一行", "NONE"), ("那一行是空的", "LUMOS-BLOCKS: "), ("reason_kind 不在對照表", "LUMOS-BLOCKS: weird_kind")):
            rc, lines, out = _ppc_run(root, stdin, FAKE_RCS="code-loop:1", FAKE_CL_LINE=line)
            rows = _ppc_rows(out)
            check(f"①code-loop 回 1、{label} → 掛鉤回 1、記一筆 code-loop、全套沒跑",
                  rc == 1 and rows == [("code-loop", "")] and "SUITE" not in lines, f"rc={rc} {rows} {out[-400:]}")
        rc, lines, out = _ppc_run(root, stdin, FAKE_RCS="code-loop:1", FAKE_CL_LINE="LUMOS-BLOCKS: weird_kind")
        check("②對照表查不到的用通用句", "代碼審判定擋下(細節在上面)" in out, out[-400:])
        check("③機讀那一行不印給人看", "LUMOS-BLOCKS:" not in out, out[-400:])
        rc, lines, out = _ppc_run(root, stdin, FAKE_RCS="home:1", FAKE_RM_TMP_CMD="home")
        check("④擋下那一道跑的時候暫存目錄被刪(暫存檔寫不進去)→ 照樣回 1、全套沒跑",
              rc == 1 and "SUITE" not in lines, f"rc={rc} {lines[-3:]} {out[-500:]}")
        check("④彙總講明有幾筆原因沒寫進暫存檔", "其中有 1 筆的原因沒寫進暫存檔" in out, out[-500:])
        check("④暫存目錄被刪之後,掛鉤寫暫存檔失敗不印雜訊(沒有「No such file or directory」)",
              "No such file or directory" not in out, out[-800:])
    finally:
        _ppc_cleanup(root)


def t_prepush_touched_file_write_fails_quietly():
    """「這次推送改到哪些檔」那支(pp_touched_file)建好清單檔之後,暫存目錄被刪(追加寫入開檔失敗)→ 不印開檔雜訊
    (沒有「No such file or directory」),照樣不交清單(圖譜健檢照舊全擋)、後面的擋下照記。跟 pp_record_block 同一族:
    重導向要包成一組,2>/dev/null 寫在 >> 後面時,開檔失敗的訊息在 stderr 被導走之前就印出來了(代碼審 r2 架構對齊席 3)。
    現場:新分支首推(遠端舊值是 40 個 0)時清單檔建好後會先叫 push-range 算起點,假 lumos 在那一刻把暫存目錄刪掉。
    翻紅釘:把 pp_touched_file 的追加寫入改回 `>> "$_f" 2>/dev/null` → ②④紅;同檔別處寫成那種形狀 → ④紅。
    掃描器翻紅釘(代碼審 r4,2026-10-14 實測):不切 ;、不切 ()、單引號不當引號、不掃 $(…) 裡面、雙引號裡的 $(…) 不另外處理、
    不認 &> → 各自對應的 ④前置紅;&& 與單一 & 都不切 → ④前置紅(只拿掉 && 那個選項不會紅:單一 & 與 | 本來就會切開 && 與 ||);
    掛鉤加 here-doc、帶 \\' 的 $'…'、$(…) 裡沒包組的寫檔 → ④紅。"""
    print("t_prepush_touched_file_write_fails_quietly")
    _need_src("scripts/hooks/pre-push")
    root, base, head = _ppc_repo()
    try:
        z = "0" * 40
        stdin = f"refs/heads/main {head} refs/heads/feat {z}\n"
        rc, lines, out = _ppc_run(root, stdin, FAKE_RCS="home:1", FAKE_RM_TMP_CMD="push-range")
        pr = [i for i, ln in enumerate(lines) if ln.startswith("push-range ")]
        dr = [i for i, ln in enumerate(lines) if ln.startswith("doctor ")]
        check("①前置:清單那支的 push-range 在圖譜健檢之前跑(暫存目錄就是在那一刻被刪的)、圖譜健檢沒拿到清單",
              bool(pr) and bool(dr) and pr[0] < dr[0] and "--touched-from" not in lines[dr[0]], str(lines))
        check("②追加寫入失敗不印開檔雜訊", "No such file or directory" not in out, out[-800:])
        check("③後面的擋下照算(暫存目錄沒了,彙總只能講筆數)、掛鉤回 1、全套沒跑",
              rc == 1 and "SUITE" not in lines and "這次推送共有 1 筆擋下" in out, f"rc={rc} {out[-400:]}")
    finally:
        _ppc_cleanup(root)
    # 同族一次掃完:掛鉤裡「寫進檔案、丟掉 stderr」的重導向一律包成一組(不是只修被點名的那一處)
    # 掃描器本身先用手寫的例子驗(預期值是人判的,不是掃描器算的):代碼審 r3 邊界席列的漏抓三種、誤擋一種,加兩個不該抓的對照
    for src, want, what in (
            ('printf x >> $_f 2>/dev/null\n', [1], "路徑沒加引號"),
            ('printf x >> "$_f"  2>/dev/null\n', [1], "中間兩個空格"),
            ('true\nprintf x >> "$_f" \\\n    2>/dev/null\n', [2], "2>/dev/null 寫在 \\ 續行之後"),
            ('echo "# 不是註解" >> $_f 2>/dev/null\n', [1], "引號裡的 # 不是註解"),
            ('cmd   # a > "x" 2>/dev/null\n', [], "行尾註解裡的字樣"),
            ('{ printf x >> $_f; } 2>/dev/null\n', [], "包成一組"),
            ('grep -q x "$f" >/dev/null 2>/dev/null\n', [], "寫的是 /dev/null"),
            # 代碼審 r4 邊界席 3:切段與引號規則各釘一條(掃描器的那條規則壞掉時這裡會紅)
            ('printf x >> $_f && true 2>/dev/null\n', [], "&& 後面是另一個命令"),
            ('printf x >> $_f; true 2>/dev/null\n', [], "; 後面是另一個命令"),
            ('( printf x >> $_f ) 2>/dev/null\n', [], "包成子殼"),
            ("echo 'a >> b 2>/dev/null'\n", [], "單引號裡的字樣"),
            # 代碼審 r4 邊界席 2、合約席 3:$(…) 裡的寫檔、&> 與 &>> 寫檔
            ('v=$(printf x >> "$_f" 2>/dev/null)\n', [1], "$(…) 裡的寫檔"),
            ('v="$(printf x >> "$_f" 2>/dev/null)"\n', [1], "雙引號裡 $(…) 的寫檔"),
            ('v="$( { printf x >> "$_f"; } 2>/dev/null)"\n', [], "$(…) 裡包成一組"),
            ('printf x > "$(dirname "$_f")/a" 2>/dev/null\n', [1], "寫檔目標裡有 $(…)"),
            ('printf x &> $_f 2>/dev/null\n', [1], "&> 寫檔"),
            ('printf x &>> $_f 2>/dev/null\n', [1], "&>> 寫檔")):
        got = _ppc_loose_quiet_writes(src)
        check(f"④前置:掃描器 {what} → {want}", got == want, f"{got} ← {src!r}")
    hook_txt = (Path(GRAPHCTL).resolve().parent / "hooks" / "pre-push").read_text(encoding="utf-8")
    # 掃描器不讀 here-doc 本文、也不認 $'…' 裡的 \'(代碼審 r4 邊界席 1):不把它補成完整的 bash 解析器,改守住「掛鉤裡沒有這兩種寫法」這個前提
    import re as _re
    heredoc = [i for i, ln in enumerate(hook_txt.splitlines(), 1) if _re.search(r"(?<!<)<<(?!<)[ \t]*[-A-Za-z0-9_'\"\\]", ln)]
    # $'…' 照 bash 的規則找全(裡面的 \ 跳脫任何字);掃描器把它當一般單引號,遇到第一個 ' 就收尾,
    # 所以只有裡面帶 \' 時兩邊收尾的位置才不同。掛鉤現有的 $'\t'、$'\t\n' 不帶,照放。
    ansi_c = [i for i, ln in enumerate(hook_txt.splitlines(), 1)
              for mm in _re.finditer(r"\$'((?:[^'\\]|\\.)*)'", ln) if "\\'" in mm.group(1)]
    check("④前置:掛鉤裡沒有 here-doc(<< 後接字或 -;<<< 不算)也沒有帶 \\' 的 $'…'——出現的話要先擴充 _ppc_bash_logical_lines 認得它,"
          "不然 here-doc 本文會被當程式碼掃(誤擋)、本文裡落單的 ' 或 $'…' 裡的 \\' 會讓後面整段被當成引號內容(漏抓)",
          not heredoc and not ansi_c, f"here-doc 行:{heredoc} 帶 \\' 的 $'…' 行:{ansi_c}")
    loose = _ppc_loose_quiet_writes(hook_txt)
    check("④掛鉤裡沒有「> 檔 2>/dev/null」沒包組的寫法(開檔失敗的訊息會漏出來)", not loose, f"行:{loose}")


def _ppc_bash_logical_lines(text):
    """bash 原始碼 → [(起始行號, 邏輯行)]:去掉註解(不在引號裡、出現在字首的 #)、接起 \\ 續行;
    引號裡的內容換成 x(引號本身留著),免得引號裡的 #、>、; 被當成語法;但雙引號裡的 $(…) 照程式碼留著(裡面也會寫檔,代碼審 r4)。
    不處理 here-doc 本文與 $'…' 裡的 \\'(掛鉤沒有這兩種寫法,t_prepush_touched_file_write_fails_quietly 守這個前提)。"""
    out, buf, start, ln, q, i, n = [], [], None, 1, None, 0, len(text)
    subs = []   # 雙引號裡進了 $(…) 的層:[括號深度];收尾的 ) 回到雙引號裡
    while i < n:
        c = text[i]
        if start is None:
            start = ln
        if c == "\n":
            ln += 1
        if q == '"' and c == "$" and text[i + 1:i + 2] == "(":
            buf.append("$(")
            subs.append(0)
            q = None
            i += 2
            continue
        if q:   # 引號裡:找收尾的引號;雙引號裡的 \\ 跳脫下一個字
            if c == q:
                q = None
                buf.append(c)
            elif q == '"' and c == "\\" and i + 1 < n:
                buf.append("xx")
                ln += text[i + 1] == "\n"
                i += 1
            else:
                buf.append(" " if c == "\n" else "x")
            i += 1
            continue
        if c == "\\" and i + 1 < n:
            if text[i + 1] == "\n":   # 續行:兩個字都吃掉,邏輯行繼續
                ln += 1
            else:
                buf.append("xx")
            i += 2
            continue
        if subs and c in "()":
            buf.append(c)
            if c == "(":
                subs[-1] += 1
            elif subs[-1]:
                subs[-1] -= 1
            else:
                subs.pop()
                q = '"'
        elif c in "'\"":
            q = c
            buf.append(c)
        elif c == "#" and (not buf or buf[-1] in " \t;&|()<>"):
            while i < n and text[i] != "\n":
                i += 1
            continue
        elif c == "\n" and subs:   # 雙引號裡的 $(…) 跨行:換行在裡面是命令分隔
            buf.append(";")
        elif c == "\n":
            out.append((start, "".join(buf)))
            buf, start = [], None
        else:
            buf.append(c)
        i += 1
    if buf:
        out.append((start, "".join(buf)))
    return out


def _ppc_loose_quiet_writes(text):
    """bash 原始碼裡「寫進檔案(> 或 >>,目標不是 /dev/null)、同一個命令後面再 2>/dev/null」沒包組的地方 → 起始行號清單。
    包成一組({ …; } 2>/dev/null)時 2>/dev/null 在 } 後面、屬於另一段,不算。先去註解、接續行(_ppc_bash_logical_lines)。"""
    import re
    bad = []
    for start, line in _ppc_bash_logical_lines(text):
        prev, inner = None, []
        while prev != line:   # ${…}、$(…) 先收成一個字,免得下面按 {}() 切段時把它們切開;$(…) 裡面另外當一行掃(代碼審 r4)
            prev, line = line, re.sub(r"\$\{[^{}]*\}", "$x", line)
            inner += [mm.group(1) for mm in re.finditer(r"\$\(([^()]*)\)", line)]
            line = re.sub(r"\$\([^()]*\)", "$x", line)
        for seg in [s for ln_ in [line] + inner for s in re.split(r"&&|\|\||(?<![>&0-9])&(?!>)|[;|(){}]", ln_)]:
            # 寫檔:> >>(前面不是 fd 數字或別的重導向)、1> 1>>、&> &>>(stdout 與 stderr 一起寫進檔案,代碼審 r4)
            for mm in re.finditer(r"(?:(?<![0-9&<>])1?|(?<![>&])&)>{1,2}(?!&)[ \t]*([^ \t]+)", seg):
                if mm.group(1) != "/dev/null" and re.search(r"(?<![0-9])2>[ \t]*/dev/null", seg[mm.end():]):
                    bad.append(start)
                    break
            else:
                continue
            break
    return bad


def t_prepush_mixed_versions():
    """[S7 改] 兩個方向的混用(Projects/拆掉推送掛鉤配舊版lumos的相容_計劃〈為什麼〉):
    新掛鉤配舊 lumos(沒有 hook-api 子指令)→ 握手擋下、不跑任何閘、不叫彙總;
    舊掛鉤配新 lumos → 新 lumos 照收舊掛鉤寫的三欄擋下檔、句子原樣印、不印「其他閘」(舊掛鉤叫 push-summary 的參數照舊)。
    翻紅釘:握手沒過照樣往下跑 → ①紅;push-summary 不收三欄 → ②紅;三欄也印其他閘 → ②紅。"""
    print("t_prepush_mixed_versions")
    import shutil
    _need_src("scripts/hooks/pre-push")
    root, base, head = _ppc_repo()
    try:
        stdin = f"refs/heads/main {head} refs/heads/main {base}\n"
        rc, lines, out = _ppc_run(root, stdin, FAKE_HOOK_API="old", FAKE_RCS="code-loop:1")
        check("①新掛鉤配舊 lumos、代碼審會擋 → 掛鉤回 1、講版本對不上、沒有任何閘被叫、沒叫 push-summary、全套沒跑",
              rc == 1 and "版本對不上" in out and set(lines) <= {"python-path", "hook-api"} and "SUITE" not in lines,
              f"rc={rc} {lines} {out[-400:]}")
    finally:
        _ppc_cleanup(root)
    d = _clkg_repo()
    try:
        # 舊掛鉤寫的檔:一行三欄(閘名、ref、翻好的句子),叫法 push-summary --blocks-file --count --refs --repo
        rc, err = _ps_direct(d, "home\t-\t有程式檔沒有家\ncode-loop\t-\t高風險改動沒有有效的代碼審留痕\nanchor\t-\t沒簽名\n", 3)
        check("②舊掛鉤的三欄檔 → 3 筆擋下、句子原樣、照判裁判檔沒簽名的提示、不印其他閘",
              rc == 0 and _ppc_header(err) == (3, 3) and _ppc_rows_full(err) == [
                  ("home", "", "有程式檔沒有家"), ("code-loop", "", "高風險改動沒有有效的代碼審留痕"), ("anchor", "", "沒簽名")]
              and _PPC_ANCHOR_NOTE in err and "其他閘" not in err, err[-600:])
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_prepush_no_lumos_probes():
    """[S4] 推送前掛鉤叫 lumos 時一律帶新旗標:原始碼裡沒有讀 $GRAPHCTL 找字樣的探針,測試執行器的三個探針(--shard、--suite、--graph)還在;
    假 lumos 原始碼裡沒有任何舊探針字樣時,掛鉤照樣帶 --keep-going、--push-old、--capped、--push-remote/--pushed-ref;推標籤照叫 --security-only。
    預期值表 S4 三列。翻紅釘:留著任一個讀 $GRAPHCTL 的 grep → ①紅;旗標改回「找到字樣才帶」→ ②③紅;推標籤改回探 --security-only → ④紅。"""
    print("t_prepush_no_lumos_probes")
    import re
    _need_src("scripts/hooks/pre-push")
    txt = (Path(GRAPHCTL).resolve().parent / "hooks" / "pre-push").read_text(encoding="utf-8")
    code = [ln for ln in txt.splitlines() if not ln.lstrip().startswith("#")]
    probes = [ln for ln in code if re.search(r"\bgrep\b", ln) and "$GRAPHCTL" in ln]
    check("①沒有任何以 grep 讀 $GRAPHCTL 的行", not probes, "\n".join(probes))
    for flag in ('"--shard"', '"--suite"', '"--graph"'):
        check(f"①測試執行器的探針 {flag} 還在(讀 scripts/test_lumos.py 找字樣)",
              any(flag in ln and "grep" in ln and "test_lumos.py" in ln for ln in code), flag)
    root, base, head = _ppc_repo()
    try:
        src = (root / "scripts" / "lumos").read_text(encoding="utf-8")
        check("★前置★ 假 lumos 原始碼裡沒有任何舊探針字樣(掛鉤要是還在探,旗標一定帶不上)",
              not any(s in src for s in _OLD_HOOK_PROBE_STRINGS), "")
        rc, lines, out = _ppc_run(root, f"refs/heads/main {head} refs/heads/main {base}\n")
        cl = [ln for ln in lines if ln.startswith("code-loop check --diff")]
        dc = [ln for ln in lines if ln.startswith("doctor ")]
        sg = [ln for ln in lines if ln.startswith("spec-gate --push-check")]
        check("②code-loop check 帶 --keep-going 與 --push-old", len(cl) == 1 and "--keep-going" in cl[0] and "--push-old" in cl[0], str(cl))
        check("②doctor 帶 --capped", len(dc) == 1 and "--capped" in dc[0], str(dc))
        check("②spec-gate --push-check 帶 --push-remote 與 --pushed-ref", len(sg) == 1 and "--push-remote" in sg[0] and "--pushed-ref" in sg[0],
              str(sg))
        pf = [ln for ln in lines if ln.startswith("pitfalls ") and "--json" in ln]
        check("②pitfalls --json 帶 --pushed-ref", len(pf) == 1 and "--pushed-ref refs/heads/main" in pf[0], str(pf))
        rc, lines, out = _ppc_run(root, f"refs/tags/v1 {head} refs/tags/v1 {'0' * 40}\n")
        sec = [ln for ln in lines if ln.startswith("code-loop check") and "--security-only" in ln]
        check("④推標籤 → code-loop check 那次帶 --security-only、沒有「lumos 太舊」", len(sec) == 1 and "太舊" not in out, f"{lines} {out[-300:]}")
    finally:
        _ppc_cleanup(root)


def t_prepush_hook_api_mismatch_blocks():
    """[S5] 推送一開始問 lumos 的掛鉤介面版本:不認得這支子指令(回 2)、格式不對、版本比掛鉤要的小 → 不跑任何閘就擋下,講版本對不上與怎麼修;
    lumos 跑壞(其他非零)→ 擋下但講「lumos 跑不起來」;被訊號殺掉 → 以那個碼停下;版本夠(含 Windows 的 \\r)→ 照常跑。預期值表 S5 各列。
    另驗掛鉤寫死的最低版本等於 lumos hook-api 印的值(改了一邊沒改另一邊就紅)。
    翻紅釘:回 2 當放行 → ①紅;只認回傳碼不看格式 → ③紅;版本比較用字串或拿掉 → ②紅;不去 \\r → ⑥紅;跑壞也講版本對不上 → ⑦紅;只看第一行格式不看離開碼 → ⑦b紅;
    拿掉只看第一行 → ⑪紅;不去控制字元或不截長度 → ⑫紅;版本號不限位數 → ⑬紅;
    握手不接 pp_stop_if_signaled → ⑤紅;hook-api 印的值改了沒改掛鉤 → ⑧紅。"""
    print("t_prepush_hook_api_mismatch_blocks")
    import re
    import subprocess as sp
    _need_src("scripts/hooks/pre-push")
    r = sp.run([sys.executable, GRAPHCTL, "hook-api"], capture_output=True, text=True)
    check("⑨實跑 lumos hook-api → 標準輸出恰好一行 LUMOS-HOOK-API: 5、回 0", r.returncode == 0 and r.stdout == "LUMOS-HOOK-API: 5\n",
          repr(r.stdout) + r.stderr[-200:])
    txt = (Path(GRAPHCTL).resolve().parent / "hooks" / "pre-push").read_text(encoding="utf-8")
    mm = re.search(r"^_PP_HOOK_API_MIN=(\d+)$", txt, flags=re.M)
    check("⑧掛鉤寫死的最低版本等於 lumos hook-api 印的值", mm is not None and r.stdout.strip() == f"LUMOS-HOOK-API: {mm.group(1)}",
          f"{mm and mm.group(1)} {r.stdout!r}")
    root, base, head = _ppc_repo()
    gates = ("anchor", "doctor", "home", "note-shape", "spec-gate", "code-loop", "drift", "room-guard", "secret-scan", "contract-diff",
             "ef-guard", "vuln-scan", "dotnet-checks", "evidence", "note-audit", "push-summary")

    def no_gate(lines):
        return set(lines) <= {"python-path", "hook-api"} and not any(ln.split(" ")[0] in gates for ln in lines)
    try:
        stdin = f"refs/heads/main {head} refs/heads/main {base}\n"
        rc, lines, out = _ppc_run(root, stdin, FAKE_HOOK_API="old")
        check("①舊 lumos(標準輸出空、回 2)→ 掛鉤回 1、講版本對不上、離開碼 2、沒有輸出、合上最新主線、lumos update",
              rc == 1 and all(w in out for w in ("版本對不上", "離開碼 2", "沒有輸出", "合上最新主線", "lumos update")), f"rc={rc} {out[-500:]}")
        check("①沒有任何閘被叫、沒叫 push-summary、全套沒跑", no_gate(lines) and "SUITE" not in lines and "hook-api" in lines, str(lines))
        rc, lines, out = _ppc_run(root, stdin, FAKE_HOOK_API="LUMOS-HOOK-API: 0")
        check("②印 LUMOS-HOOK-API: 0 → 一樣擋下、標準錯誤含「輸出:LUMOS-HOOK-API: 0」、沒有閘被叫",
              rc == 1 and "版本對不上" in out and "輸出:LUMOS-HOOK-API: 0" in out and no_gate(lines), f"rc={rc} {lines} {out[-400:]}")
        rc, lines, out = _ppc_run(root, stdin, FAKE_HOOK_API="LUMOS-HOOK-API: 00")
        check("②b印 LUMOS-HOOK-API: 00(前面補零的 0,字串比較會當成比 1 大而放行)→ 一樣擋下、講版本對不上、沒有閘被叫",
              rc == 1 and "版本對不上" in out and "輸出:LUMOS-HOOK-API: 00" in out and no_gate(lines), f"rc={rc} {lines} {out[-400:]}")
        rc, lines, out = _ppc_run(root, stdin, FAKE_HOOK_API="hello")
        check("③印 hello、回 0(格式不對)→ 一樣擋下、沒有閘被叫", rc == 1 and "版本對不上" in out and "輸出:hello" in out and no_gate(lines),
              f"rc={rc} {lines} {out[-400:]}")
        rc, lines, out = _ppc_run(root, stdin, FAKE_HOOK_API="LUMOS-HOOK-API: 6")
        check("④印 LUMOS-HOOK-API: 6(比最低版本大)→ 照常往下跑各道閘、全套照跑",
              rc == 0 and any(ln.startswith("anchor verify") for ln in lines) and "SUITE" in lines and "版本對不上" not in out, f"rc={rc} {out[-300:]}")
        rc, lines, out = _ppc_run(root, stdin, FAKE_HOOK_API="int")
        check("⑤hook-api 被訊號殺掉(130)→ 掛鉤以 130 停下、印「被中斷」、沒有閘被叫",
              rc == 130 and "被中斷" in out and no_gate(lines), f"rc={rc} {lines} {out[-300:]}")
        rc, lines, out = _ppc_run(root, stdin, FAKE_HOOK_API="LUMOS-HOOK-API: 08")
        check("⑥b印 LUMOS-HOOK-API: 08(前面補零、八進位會算錯的數)→ 照十進位 8 比、夠新 → 照常往下跑", rc == 0 and "SUITE" in lines and "版本對不上" not in out,
              f"rc={rc} {out[-300:]}")
        rc, lines, out = _ppc_run(root, stdin, FAKE_HOOK_API="LUMOS-HOOK-API: 5\r")
        check("⑥印 LUMOS-HOOK-API: 5\\r(Windows 換行)→ 照常往下跑", rc == 0 and "SUITE" in lines and "版本對不上" not in out, f"rc={rc} {out[-300:]}")
        rc, lines, out = _ppc_run(root, stdin, FAKE_HOOK_API="broken")
        check("⑦hook-api 回 1、標準輸出空(lumos 跑壞)→ 掛鉤回 1、講 lumos 跑不起來與離開碼 1、不講版本對不上、沒有閘被叫",
              rc == 1 and "lumos 跑不起來" in out and "離開碼 1" in out and "版本對不上" not in out and no_gate(lines), f"rc={rc} {lines} {out[-300:]}")
        rc, lines, out = _ppc_run(root, stdin, FAKE_HOOK_API="okrc1")
        check("⑦b hook-api 印出合格的 LUMOS-HOOK-API: 5、卻回 1 → 不算握手過:掛鉤回 1、講 lumos 跑不起來、沒有閘被叫(判握手要同時看離開碼)",
              rc == 1 and "lumos 跑不起來" in out and no_gate(lines), f"rc={rc} {lines} {out[-300:]}")
        rc, lines, out = _ppc_run(root, stdin, FAKE_HOOK_API="LUMOS-HOOK-API: 5\nextra")
        check("⑪版本行後面多一行 → 只看第一行、照常往下跑", rc == 0 and "SUITE" in lines and "版本對不上" not in out, f"rc={rc} {out[-300:]}")
        rc, lines, out = _ppc_run(root, stdin, FAKE_HOOK_API="\x1b[31m" + "x" * 200)
        check("⑫輸出帶控制字元又很長 → 擋下,印出來的去掉控制字元、截到 120 字",
              rc == 1 and f"輸出:[31m{'x' * 116})" in out and "\x1b" not in out and no_gate(lines), f"rc={rc} {out[-500:]!r}")
        rc, lines, out = _ppc_run(root, stdin, FAKE_HOOK_API="LUMOS-HOOK-API: 9999999999")
        check("⑬版本號十位數(超過樣式收的九位)→ 當成格式不對,擋下、沒有閘被叫", rc == 1 and "版本對不上" in out and no_gate(lines),
              f"rc={rc} {lines} {out[-300:]}")
        rc, lines, out = _ppc_run(root, stdin, FAKE_RCS="secret-scan:3")
        check("⑩握手過、secret-scan 回 3 → 不擋、秘密掃描標這次沒檢查",
              rc == 0 and "SUITE" in lines and any(x.startswith("全套測試之前") and "秘密掃描" in x for x in out.splitlines()), f"rc={rc} {out[-300:]}")
    finally:
        _ppc_cleanup(root)


def _hook_lumos_calls(txt):
    """掛鉤原文 → 叫 lumos 的每一支呼叫 ["子指令 旗標…"](旗標排序、去重;整份再排序去重)。
    只看不是註解的行、接起 \\ 續行;每一行裡 "$GRAPHCTL" 之後緊接的小寫字是子指令,那一行之後的 --旗標 都算它的;
    那一行用到的陣列(${名[@]}、${名+…})在掛鉤裡的指派(名=(…)、名+=(…))裡的旗標與開頭的小寫字也算進去。"""
    import re
    logical, buf = [], ""
    for ln in txt.splitlines():
        if not buf and ln.lstrip().startswith("#"):
            continue
        if ln.endswith("\\"):
            buf += ln[:-1] + " "
            continue
        logical.append(buf + ln)
        buf = ""
    arrays = {}
    for ln in logical:
        for mm in re.finditer(r"\b([A-Za-z_][A-Za-z0-9_]*)\+?=\(([^()]*)\)", ln):
            arrays.setdefault(mm.group(1), []).extend(mm.group(2).split())
    calls = set()
    for ln in logical:
        for mm in re.finditer(r'"\$GRAPHCTL"((?:\s+[a-z][a-z0-9-]*(?=\s|$|\)))*)', ln):
            sub = mm.group(1).split()
            rest = ln[mm.end():]
            flags = set(re.findall(r"(?<![\w-])--[a-z][a-z0-9-]*", rest))
            for name in re.findall(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?:\[@\]|\+)", rest):
                toks = arrays.get(name, [])
                if not sub:
                    for tk in toks:
                        if re.fullmatch(r"[a-z][a-z0-9-]*", tk):
                            sub.append(tk)
                        else:
                            break
                flags.update(tk for tk in toks if re.fullmatch(r"--[a-z][a-z0-9-]*", tk))
            calls.add(" ".join(sub + sorted(flags)))
    return sorted(calls)


def _hook_lumos_fingerprint(txt):
    import hashlib
    return hashlib.sha256("\n".join(_hook_lumos_calls(txt)).encode("utf-8")).hexdigest()[:16]


def _hook_api_pin_ok(ver, txt, pin):
    """(介面版本, 掛鉤原文算出的指紋)跟釘的一不一樣。"""
    return (ver, _hook_lumos_fingerprint(txt)) == pin


# (掛鉤介面版本, 掛鉤叫 lumos 的子指令與旗標的指紋)。掛鉤多帶或少帶一個旗標、多叫一支子指令時指紋會變:
# 同一個提交把 lumos 的 _HOOK_API_VERSION 與掛鉤的 _PP_HOOK_API_MIN 加一,再把這裡兩個值一起改(Projects/拆掉推送掛鉤配舊版lumos的相容_計劃〈範圍〉5)
_HOOK_API_PIN = (5, "1e495ad4e4edd770")


def t_prepush_hook_api_flags_pinned():
    """[S10] 掛鉤叫 lumos 時帶的子指令與旗標有增減、而掛鉤介面版本沒加一 → 紅(兩邊都忘了加正是會讓擋下變放行的唯一路徑)。
    做法:從掛鉤原文抽出每支呼叫的子指令與旗標,排序後算指紋,跟 _HOOK_API_PIN 釘的(介面版本, 指紋)比;介面版本取自實跑 lumos hook-api。
    預期值表 S10 兩列:掛鉤叫 drift check 多帶 --new-flag、版本沒改 → 紅(③前置);版本與釘的指紋一起改 → 綠(④)。
    翻紅釘:掛鉤任何一支 lumos 呼叫多一個或少一個旗標 → ①紅;抽取只看第一行不接續行 → ②前置紅;
    lumos 把掛鉤在用的旗標改名或拿掉(例:doctor 不再認 --capped)→ ⑤紅。"""
    print("t_prepush_hook_api_flags_pinned")
    import re
    import subprocess as sp
    _need_src("scripts/hooks/pre-push")
    txt = (Path(GRAPHCTL).resolve().parent / "hooks" / "pre-push").read_text(encoding="utf-8")
    calls = _hook_lumos_calls(txt)
    r = sp.run([sys.executable, GRAPHCTL, "hook-api"], capture_output=True, text=True)
    mm = re.fullmatch(r"LUMOS-HOOK-API: (\d+)\n", r.stdout)
    ver = int(mm.group(1)) if mm else None
    fp = _hook_lumos_fingerprint(txt)
    check("①(介面版本, 指紋)跟釘的一樣——不一樣就是掛鉤帶的旗標變了:版本加一、改釘的兩個值(要同一個提交)",
          _hook_api_pin_ok(ver, txt, _HOOK_API_PIN), f"現在 {(ver, fp)} 釘的 {_HOOK_API_PIN}\n" + "\n".join(calls))
    cl = [c for c in calls if c.startswith("code-loop check ") and "--security-only" not in c and "--choice-only" not in c]
    check("②前置:抽得到 15 支以上的呼叫;代碼審判定那支(跨續行)有 --keep-going、--push-old、--repo;doctor 有 --capped;握手 hook-api 在",
          len(calls) >= 15 and len(cl) == 1 and all(f in cl[0] for f in ("--keep-going", "--push-old", "--repo"))
          and any(c.startswith("doctor ") and "--capped" in c for c in calls) and "hook-api" in calls, "\n".join(calls))
    bad = txt.replace('"$GRAPHCTL" drift check --diff', '"$GRAPHCTL" drift check --new-flag --diff', 1)
    check("③前置:掛鉤叫 drift check 多帶 --new-flag、版本沒改 → 對不上(這支會紅)",
          bad != txt and not _hook_api_pin_ok(ver, bad, _HOOK_API_PIN), "")
    nv = (ver or 0) + 1
    check("④前置:同上,介面版本加一、釘的指紋一起改 → 對得上(這支會綠);只改版本不改指紋 → 對不上",
          _hook_api_pin_ok(nv, bad, (nv, _hook_lumos_fingerprint(bad))) and not _hook_api_pin_ok(nv, bad, (nv, fp)), "")
    # ⑤反方向:掛鉤每支呼叫帶的每個旗標,真 lumos 那支子指令都還認得。上面①只守「掛鉤多帶或少帶」;lumos 這邊把掛鉤在用的旗標
    # 改名或拿掉、又沒加介面版本時,握手照過,那道閘會回 2 被記成這次沒檢查——原本會擋的變成放行(代碼審 r2 資安席)。
    miss = _hook_flags_missing_in_lumos(calls)
    check("⑤掛鉤帶的每個旗標,真 lumos 對應的子指令都認得(lumos 拿掉掛鉤在用的旗標就紅)", not miss, "\n".join(miss))
    # ⑥⑦前置:餵假結構證明⑤的檢查器真的會報——--capped 被拿掉、只剩 --ci 的說明文字提到它,不能算認得
    import argparse
    lacks, has = argparse.ArgumentParser(), argparse.ArgumentParser()
    lacks.add_argument("--ci", action="store_true", help="除非帶 --capped")
    has.add_argument("--ci", action="store_true")
    has.add_argument("--capped", action="store_true")
    fake_calls = ["doctor --ci --capped", "drift check --diff"]
    got = _hook_flags_missing_in_lumos(fake_calls, {("doctor",): lacks})
    check("⑥前置:旗標只剩說明文字提到、子指令整支不見 → 兩項都報出來",
          got == ["doctor: --capped", "drift check: 沒有這支子指令"], str(got))
    got = _hook_flags_missing_in_lumos(fake_calls[:1], {("doctor",): has})
    check("⑦前置:旗標都在 → 不報", got == [], str(got))


def _hook_flags_missing_in_lumos(calls, tree=None):
    """掛鉤的 lumos 呼叫清單(_hook_lumos_calls 的輸出)→ lumos 不認得的項目清單「子指令: 旗標…」(子指令本身不存在也算)。
    旗標取自 _lumos_parser_tree 與 _parser_flags(這個檔案唯一的真值來源),說明文字裡順口提到的旗標不算認得。
    tree:給前置斷言餵假結構用,不給就拿真 lumos 的。"""
    tree = _lumos_parser_tree() if tree is None else tree
    want = {}
    for c in calls:
        toks = c.split()
        sub = tuple(x for x in toks if not x.startswith("--"))
        want.setdefault(sub, set()).update(x for x in toks if x.startswith("--"))
    out = []
    for sub in sorted(want):
        name = " ".join(sub) or "(頂層)"
        if sub not in tree:
            out.append(f"{name}: 沒有這支子指令")
            continue
        gone = sorted(want[sub] - _parser_flags(tree[sub]))
        if gone:
            out.append(f"{name}: {' '.join(gone)}")
    return out


def _hook_fakes_missing(src):
    """測試總檔原始碼 → 會回 python-path、卻沒接共用握手片段(_HOOK_API_FAKE)的假 lumos 所在行號清單,與找到的假 lumos 總數。
    「會回 python-path 的假 lumos」:字串常數的內容裡有帶引號的 python-path(假 lumos 的程式在比對子指令);
    「接了」:那個字串所在的那一句(最內層的簡單敘述)原始碼裡有 _HOOK_API_FAKE。"""
    import ast
    import re
    tree = ast.parse(src)
    lines = src.split("\n")  # 不用 splitlines:總檔裡有 U+2028 這類字元,splitlines 會多切、行號跟 ast 對不上
    pat = re.compile(r"""['"]python-path['"]""")
    bad, n = [], 0
    for st in ast.walk(tree):
        if not isinstance(st, ast.stmt) or hasattr(st, "body"):
            continue
        hit = any(isinstance(x, ast.Constant) and isinstance(x.value, str) and pat.search(x.value) for x in ast.walk(st))
        if not hit:
            continue
        n += 1
        seg = "\n".join(lines[st.lineno - 1:st.end_lineno])
        if "_HOOK_API_FAKE" not in seg:
            bad.append(st.lineno)
    return bad, n


def t_hook_fakes_answer_hook_api():
    """[S11] 測試總檔裡每段會被掛鉤叫到的假 lumos(會回 python-path 的)都接共用握手片段 _HOOK_API_FAKE——不逐支列舉,掃原始碼找;
    以後新寫的假 lumos 沒接也抓得到。預期值表 S11:新加一段會回 python-path 的假 lumos、沒接共用片段 → 紅(①前置)。
    翻紅釘:任一段假 lumos 拿掉 + _HOOK_API_FAKE + → ③紅;掃描只看某幾個函式 → ①前置紅。"""
    print("t_hook_fakes_answer_hook_api")
    q = "'"
    pp = "python" + "-path"
    fake_bad = ("def t_x():\n    w(\"import sys\\nif sys.argv[1] == " + q + pp + q + ":\\n    print(1)\\n\")\n")
    fake_ok = ("def t_x():\n    w(\"import sys\\nif sys.argv[1] == " + q + pp + q + ":\\n    print(1)\\n\" + _HOOK_API_FAKE)\n")
    check("①前置:新加一段會回 python-path 的假 lumos、沒接共用片段 → 掃得出來", _hook_fakes_missing(fake_bad) == ([2], 1),
          str(_hook_fakes_missing(fake_bad)))
    check("②前置:接了共用片段 → 不報", _hook_fakes_missing(fake_ok) == ([], 1), str(_hook_fakes_missing(fake_ok)))
    bad, n = _hook_fakes_missing(_suite_text())
    check("③測試總檔裡每段會回 python-path 的假 lumos 都接了 _HOOK_API_FAKE(至少找到 6 段)", not bad and n >= 6, f"沒接的行:{bad} 共 {n} 段")


# 舊掛鉤(這份計劃之前那一版)讀 lumos 原文找這九串字樣決定帶不帶旗標、叫不叫那道閘;主目錄落後時這條路常走
_OLD_HOOK_PROBE_STRINGS = ('"--capped"', '"--keep-going"', 'dest="pf_pushed_ref"', 'dest="sg_push_remote"', 'dest="sg_pushed_ref"',
                           'dest="cl_push_old"', '"--security-only"', 'add_parser("secret-scan"', 'add_parser("contract-diff"')


def t_lumos_keeps_old_hook_probe_strings():
    """[S12] 真的 scripts/lumos 原文保留舊掛鉤探測用的九串字樣:改名或重構掉一串,舊掛鉤會靜默少帶旗標、甚至整道不叫。
    預期值表 S12:把 lumos 原文的 dest="cl_push_old" 改名 → 紅(②前置)。回頭條件見計劃的 REVISIT(主目錄掛鉤都換成握手版之後撤)。"""
    print("t_lumos_keeps_old_hook_probe_strings")
    src = Path(GRAPHCTL).read_text(encoding="utf-8")
    missing = [s for s in _OLD_HOOK_PROBE_STRINGS if s not in src]
    check("①九串都在 scripts/lumos 原文裡", len(_OLD_HOOK_PROBE_STRINGS) == 9 and not missing, f"缺:{missing}")
    mut = src.replace('dest="cl_push_old"', 'dest="cl_push_old_renamed"')
    check("②前置:dest=\"cl_push_old\" 改名 → 抓得到缺一串", mut != src and [s for s in _OLD_HOOK_PROBE_STRINGS if s not in mut] == ['dest="cl_push_old"'],
          "")


# 代碼審擋下種類每句的預期值:照計劃 Projects/拆掉推送掛鉤配舊版lumos的相容_計劃 預期值表 S3 與原掛鉤 pp_cl_reason 那六句逐字寫
# (不從 scripts/lumos 的 _CL_KIND_SAY 讀,拿被測的表比它自己永遠綠;要改句子先改計劃,再改 _CL_KIND_SAY 與這裡)
_PPC_KIND_SENTENCES = {"bound_tests": "受波及合約的測試沒過(或證不出跑過)", "dispositions": "棧別檢核題表態不完整",
                       "lint_new": "這次改動帶進了新的告警", "review": "高風險改動沒有有效的代碼審留痕",
                       "security_evidence": "資安護欄的證據不合格(或判不清)", "android_e2e": "端到端驗收沒過、沒紀錄(或判不清)"}
_PPC_ANCHOR_NOTE = "裁判檔沒簽名:代碼審與雙向門放行這次跑的測試用的是沒簽名的測試檔,它們的綠燈不算數;簽名後重推會重跑"


def t_prepush_block_kinds_each_recorded():
    """代碼審判定一次擋兩個以上原因時,掛鉤照 LUMOS-BLOCKS: 行每個種類各記一筆、閘數只算一道,原因用對照表那一句;
    那一行有兩行時只取最後一行;逗號後的空白、空元素略過。(代碼審 r1 邊界席 3、合約席 2)
    判準:計劃〈做法〉5「每個 reason_kind 各記一筆、M 只算一道、有多行時取最後一行」;預期句子是 _PPC_KIND_SENTENCES 逐字寫的。
    翻紅釘:記帳迴圈只記第一個種類 → ①②紅;對照表兩句對調 → ②紅;取第一行而不是最後一行 → ④紅;空元素也記 → ③紅。"""
    print("t_prepush_block_kinds_each_recorded")
    _need_src("scripts/hooks/pre-push")
    root, base, head = _ppc_repo()
    try:
        stdin = f"refs/heads/main {head} refs/heads/main {base}\n"
        S = _PPC_KIND_SENTENCES
        rc, lines, out = _ppc_run(root, stdin, FAKE_RCS="code-loop:1", FAKE_CL_LINE="LUMOS-BLOCKS: bound_tests, review")
        rows = _ppc_rows_full(out)
        check("①兩個種類(逗號後帶空白)→ 彙總 2 筆 1 道閘,各一句對照表原因,全套沒跑",
              rc == 1 and _ppc_header(out) == (2, 1) and "SUITE" not in lines
              and rows == [("code-loop", "", S["bound_tests"]), ("code-loop", "", S["review"])], f"rc={rc} {rows} {out[-500:]}")
        rc, lines, out = _ppc_run(root, stdin, FAKE_RCS="code-loop:1",
                                  FAKE_CL_LINE="LUMOS-BLOCKS: bound_tests,dispositions,lint_new,review")
        rows = _ppc_rows_full(out)
        check("②四種都在 → 4 筆 1 道閘,照順序各是對照表那一句",
              rc == 1 and _ppc_header(out) == (4, 1)
              and rows == [("code-loop", "", S[k]) for k in ("bound_tests", "dispositions", "lint_new", "review")], f"{rows} {out[-600:]}")
        rc, lines, out = _ppc_run(root, stdin, FAKE_RCS="code-loop:1", FAKE_CL_LINE="LUMOS-BLOCKS: lint_new,,dispositions")
        rows = _ppc_rows_full(out)
        check("③空元素略過 → 2 筆", rc == 1 and _ppc_header(out) == (2, 1)
              and rows == [("code-loop", "", S["lint_new"]), ("code-loop", "", S["dispositions"])], f"{rows} {out[-500:]}")
        rc, lines, out = _ppc_run(root, stdin, FAKE_RCS="code-loop:1",
                                  FAKE_CL_LINE="LUMOS-BLOCKS: review\nLUMOS-BLOCKS: lint_new,dispositions")
        rows = _ppc_rows_full(out)
        check("④兩行 LUMOS-BLOCKS: → 只取最後一行(2 筆:新增告警、表態),兩行都不印給人看",
              rc == 1 and _ppc_header(out) == (2, 1) and "LUMOS-BLOCKS:" not in out
              and rows == [("code-loop", "", S["lint_new"]), ("code-loop", "", S["dispositions"])], f"{rows} {out[-500:]}")
    finally:
        _ppc_cleanup(root)


def t_push_summary_anchor_note_and_separators():
    """lumos push-summary 直接跑:①有 anchor 那筆時印「裁判檔沒簽名」提示句(逐字)、沒有時不印;
    ②暫存檔只照換行字元切:ref 名帶 U+2028、U+2029、U+0085 這類 Python splitlines 也會斷的字元時,那一筆不能被切掉
    (git 允許 ref 名帶這三種,git 2.39.2 的 check-ref-format 實測可過;掛鉤寫擋下檔時照換行寫,兩邊要一致)。(代碼審 r1 合約席 1、邊界席 1)
    跳頁與 0x1c–0x1e 是控制字元,git 拒絕,推不出來,所以不測(代碼審 r2 合約席 1:原本那組測的是 git 推不出來的輸入)。
    翻紅釘:提示句改字 → ①紅;改回 splitlines → ②紅(筆數或閘數少、多出「沒寫進暫存檔」)。"""
    print("t_push_summary_anchor_note_and_separators")
    import subprocess as sp
    d = Path(tempfile.mkdtemp(prefix="gctl-pssum-"))
    try:
        bf = d / "blocks"
        bf.write_text("anchor\t-\t裁判檔沒簽名那筆\nhome\trefs/heads/x\t沒家\n", encoding="utf-8")
        r = sp.run([sys.executable, GRAPHCTL, "push-summary", "--blocks-file", str(bf), "--count", "2", "--refs", "1",
                    "--repo", str(d)], capture_output=True, text=True)
        check("①有 anchor 那筆 → 印提示句", r.returncode == 0 and _PPC_ANCHOR_NOTE in r.stderr, r.stderr[-400:])
        bf.write_text("home\trefs/heads/x\t沒家\n", encoding="utf-8")
        r = sp.run([sys.executable, GRAPHCTL, "push-summary", "--blocks-file", str(bf), "--count", "1", "--refs", "1",
                    "--repo", str(d)], capture_output=True, text=True)
        check("①沒有 anchor 那筆 → 不印提示句", r.returncode == 0 and "裁判檔沒簽名" not in r.stderr, r.stderr[-400:])
        # 行程內呼叫也回 0(不是 None):sys.exit(None) 也是 0,只看離開碼抓不到函式結尾的 return 被吃掉(推送與CI提速 代碼審 r1 通才席)
        rv = _load_lumos_module().cmd_push_summary(str(d), str(bf), 1, 1)
        check("①行程內呼叫 cmd_push_summary 回 0", rv == 0, repr(rv))
        # 四欄(這一版掛鉤寫的):提示句只看狀態是 blocked 的 anchor(Projects/拆掉推送掛鉤配舊版lumos的相容_計劃〈範圍〉3)
        bf.write_text("blocked\tanchor\t-\t裁判檔沒簽名那筆\nblocked\thome\trefs/heads/x\t沒家\n", encoding="utf-8")
        r = sp.run([sys.executable, GRAPHCTL, "push-summary", "--blocks-file", str(bf), "--count", "2", "--refs", "1",
                    "--repo", str(d)], capture_output=True, text=True)
        check("③四欄、anchor 是 blocked → 印提示句、2 筆 2 道閘",
              r.returncode == 0 and _PPC_ANCHOR_NOTE in r.stderr and _ppc_header(r.stderr) == (2, 2), r.stderr[-400:])
        bf.write_text("passed\tanchor\t-\t離開碼 0\nblocked\thome\trefs/heads/x\t沒家\n", encoding="utf-8")
        r = sp.run([sys.executable, GRAPHCTL, "push-summary", "--blocks-file", str(bf), "--count", "1", "--refs", "1",
                    "--repo", str(d)], capture_output=True, text=True)
        check("③四欄、anchor 是 passed → 不印提示句、1 筆 1 道閘",
              r.returncode == 0 and "裁判檔沒簽名" not in r.stderr and _ppc_header(r.stderr) == (1, 1), r.stderr[-400:])
        for name, ch in (("U+2028", " "), ("U+2029", " "), ("U+0085", "\x85")):
            bf.write_bytes(f"home\trefs/heads/a{ch}b\t沒家\ndoctor\t-\t健檢\n".encode("utf-8"))
            r = sp.run([sys.executable, GRAPHCTL, "push-summary", "--blocks-file", str(bf), "--count", "2", "--refs", "2",
                        "--repo", str(d)], capture_output=True, text=True)
            # 只照 \n 切輸出(印出的 ref 名裡那個字元原樣留著,用 splitlines 讀輸出會把這一列自己切斷)
            import re as _re
            rows = [mm.group(1) for mm in (_re.match(r"^\s+\d+\. (\S+?)(?: \[|:)", ln) for ln in r.stderr.split("\n")) if mm]
            check(f"②ref 名帶 {name} → 2 筆 2 道閘、兩列都在、沒有「沒寫進暫存檔」",
                  r.returncode == 0 and _ppc_header(r.stderr) == (2, 2) and rows == ["home", "doctor"]
                  and "沒寫進暫存檔" not in r.stderr, f"{rows} {r.stderr[-400:]!r}")
            bf.write_bytes(f"blocked\thome\trefs/heads/a{ch}b\t沒家\nblocked\tdoctor\t-\t健檢\n".encode("utf-8"))
            r = sp.run([sys.executable, GRAPHCTL, "push-summary", "--blocks-file", str(bf), "--count", "2", "--refs", "2",
                        "--repo", str(d)], capture_output=True, text=True)
            rows = [mm.group(1) for mm in (_re.match(r"^\s+\d+\. (\S+?)(?: \[|:)", ln) for ln in r.stderr.split("\n")) if mm]
            check(f"②四欄、ref 名帶 {name} → 2 筆 2 道閘、兩列都在、沒有「沒寫進暫存檔」",
                  r.returncode == 0 and _ppc_header(r.stderr) == (2, 2) and rows == ["home", "doctor"]
                  and "沒寫進暫存檔" not in r.stderr, f"{rows} {r.stderr[-400:]!r}")
    finally:
        import shutil as _sh
        _sh.rmtree(d, ignore_errors=True)


def t_push_summary_repo_root_like_push_range():
    """push-summary 找 repo 根的寫法跟 push-range 同一支(_note_audit_root):沒帶 --repo 時從子資料夾跑,帳寫進 repo 根的
    docs/.governance-log.jsonl;不在 git 專案裡又沒帶 --repo → rc2 講明(push-range 同樣)。(代碼審 r1 架構對齊席 2)
    翻紅釘:改回 Path(repo) if repo else Path.cwd() → ①紅(帳沒寫進 repo 根)、②紅(回 0)。"""
    print("t_push_summary_repo_root_like_push_range")
    import subprocess as sp, json as _j, os
    root = _clkg_repo()
    plain = Path(tempfile.mkdtemp(prefix="gctl-psnogit-"))
    try:
        sub = root / "sub"
        sub.mkdir()
        bf = plain / "blocks"
        bf.write_text("home\t-\t沒家\n", encoding="utf-8")
        led = root / "docs" / ".governance-log.jsonl"
        r = sp.run([sys.executable, GRAPHCTL, "push-summary", "--blocks-file", str(bf), "--count", "1", "--refs", "1"],
                   cwd=str(sub), capture_output=True, text=True)
        evs = [_j.loads(x) for x in (led.read_text(encoding="utf-8").splitlines() if led.exists() else []) if x.strip()]
        check("①子資料夾、沒帶 --repo → 帳寫進 repo 根(多一筆 prepush-summary)",
              r.returncode == 0 and [e.get("gate") for e in evs] == ["prepush-summary"], f"rc={r.returncode} {evs} {r.stderr[-300:]}")
        # 四欄(這一版掛鉤寫的):筆數只算 blocked,帳的 extra 多 skipped(Projects/拆掉推送掛鉤配舊版lumos的相容_計劃〈範圍〉3)
        bf.write_text("blocked\thome\t-\t沒家\nskipped\tsecret-scan\t-\t離開碼 3\npassed\tdoctor\t-\t離開碼 0\n", encoding="utf-8")
        r = sp.run([sys.executable, GRAPHCTL, "push-summary", "--blocks-file", str(bf), "--count", "1", "--refs", "1"],
                   cwd=str(sub), capture_output=True, text=True)
        evs = [_j.loads(x) for x in (led.read_text(encoding="utf-8").splitlines() if led.exists() else []) if x.strip()]
        ex = evs[-1] if len(evs) == 2 else {}
        ex = ex.get("extra", ex) if isinstance(ex.get("extra"), dict) else ex
        check("③四欄、子資料夾、沒帶 --repo → 帳寫進 repo 根(第二筆)、筆數只算 blocked、skipped 列秘密掃描",
              r.returncode == 0 and len(evs) == 2 and ex.get("blocks") == 1 and ex.get("gates") == ["home"]
              and ex.get("skipped") == ["secret-scan"], f"rc={r.returncode} {evs} {r.stderr[-300:]}")
        env = {k: v for k, v in os.environ.items() if k not in ("GIT_DIR", "GIT_WORK_TREE")}
        env["GIT_CEILING_DIRECTORIES"] = str(plain.parent)
        r = sp.run([sys.executable, GRAPHCTL, "push-summary", "--blocks-file", str(bf), "--count", "1", "--refs", "1"],
                   cwd=str(plain), capture_output=True, text=True, env=env)
        r2 = sp.run([sys.executable, GRAPHCTL, "push-range", "--diff", "a..b", "--push-remote", "", "--pushed-ref", ""],
                    cwd=str(plain), capture_output=True, text=True, env=env)
        check("②不在 git 專案、沒帶 --repo → rc2 講明,跟 push-range 一樣",
              r.returncode == 2 and r2.returncode == 2 and "不是 git 專案" in r.stderr and "不是 git 專案" in r2.stderr,
              f"rc={r.returncode}/{r2.returncode} {r.stderr[-200:]} {r2.stderr[-200:]}")
    finally:
        import shutil as _sh
        _sh.rmtree(root, ignore_errors=True)
        _sh.rmtree(plain, ignore_errors=True)


def t_prepush_escape_records_once():
    """收集模式下代碼審判定一次印出「受波及合約的測試沒過」與「tier=high 且…缺留痕」兩句時,逃逸自動記帳只記一筆
    (合約測試紅那筆,--stage push-gate);只有其中一句時照舊記那一句的那一筆。(代碼審 r1 通才席 2:原本遇錯就停時只印第一句)
    翻紅釘:兩句各記一筆(兩個獨立 if)→ ①紅;缺留痕那句優先 → ①紅;只有缺留痕那句時不記 → ③紅。"""
    print("t_prepush_escape_records_once")
    _need_src("scripts/hooks/pre-push")
    root, base, head = _ppc_repo()
    try:
        stdin = f"refs/heads/main {head} refs/heads/main {base}\n"
        bt = "擋下:受波及合約的測試沒過:t_fake_contract(1 支紅)(tier=high)"
        rv = "擋下:tier=high 且無留痕(尚未跑 code-loop pass/skip)"

        def esc(lines):
            return [ln.split("--stage ")[1].split()[0] for ln in lines if ln.startswith("loop escape --auto")]
        rc, lines, out = _ppc_run(root, stdin, FAKE_RCS="code-loop:1", FAKE_CL_TEXT=bt + "\n" + rv,
                                  FAKE_CL_LINE="LUMOS-BLOCKS: bound_tests,review")
        check("①兩句都在 → 逃逸只記一筆、是合約測試紅那筆", rc == 1 and esc(lines) == ["push-gate"], f"rc={rc} {esc(lines)}")
        rc, lines, out = _ppc_run(root, stdin, FAKE_RCS="code-loop:1", FAKE_CL_TEXT=bt,
                                  FAKE_CL_LINE="LUMOS-BLOCKS: bound_tests")
        check("②只有合約測試紅 → 記 push-gate 一筆", rc == 1 and esc(lines) == ["push-gate"], str(esc(lines)))
        rc, lines, out = _ppc_run(root, stdin, FAKE_RCS="code-loop:1", FAKE_CL_TEXT=rv,
                                  FAKE_CL_LINE="LUMOS-BLOCKS: review")
        check("③只有缺留痕 → 記 push-gate-unreviewed 一筆", rc == 1 and esc(lines) == ["push-gate-unreviewed"], str(esc(lines)))
    finally:
        _ppc_cleanup(root)


def t_prepush_test_logs_inside_tmp():
    """全套測試與自主迴圈那支的 log 放在掛鉤的暫存資料夾裡(離開時整個清):全綠時 TMPDIR 底下不留任何 lumos-prepush 開頭的東西;
    紅的時候,訊息指給人看的那份先搬到暫存資料夾外、再印它的路徑——路徑指得到檔、檔裡有紅的那支。(代碼審 r1 併發席 2)
    翻紅釘:log 照舊在暫存資料夾外 mktemp → ①紅(全綠也留兩個檔);紅時印的是暫存資料夾裡那份 → ②③紅(印出的路徑已被刪)。"""
    print("t_prepush_test_logs_inside_tmp")
    import re
    _need_src("scripts/hooks/pre-push")
    root, base, head = _ppc_repo()
    tmp = root.with_name(root.name + "-tmp")
    try:
        (root / "scripts" / "test_autonomous_loop.py").write_text(_PPC_AUTOLOOP, encoding="utf-8")
        stdin = f"refs/heads/main {head} refs/heads/main {base}\n"

        def left():
            return sorted(p.name for p in tmp.glob("lumos-prepush*"))
        rc, lines, out = _ppc_run(root, stdin)
        check("①全綠 → rc0、TMPDIR 底下不留 lumos-prepush 開頭的檔或資料夾", rc == 0 and "SUITE" in lines and left() == [],
              f"rc={rc} {left()} {out[-300:]}")
        for label, env, red in (("全套測試", {"FAKE_SUITE_RED": "1"}, "t_fake_red_case"),
                                ("自主迴圈那支", {"FAKE_AUTOLOOP_RED": "1"}, "t_fake_autoloop_case")):
            for p in tmp.glob("lumos-prepush*"):
                p.unlink()
            rc, lines, out = _ppc_run(root, stdin, **env)
            mm = re.search(r"在這裡:\n\s+(\S+)", out)
            kept = Path(mm.group(1)) if mm else None
            check(f"②{label}紅 → 回 1、印出的 log 路徑在掛鉤結束後還在、裡面有紅的那支",
                  rc == 1 and kept is not None and kept.is_file() and red in kept.read_text(encoding="utf-8", errors="replace"),
                  f"rc={rc} kept={kept} {out[-500:]}")
            check(f"③{label}紅 → TMPDIR 底下只留那一份 log(暫存資料夾整個清掉)",
                  kept is not None and left() == [kept.name] and kept.parent == tmp, f"{left()} {kept}")
    finally:
        _ppc_cleanup(root)


def _ppc_last_line(text):
    """輸出裡最後一個非空行(去頭尾空白);全空回空字串。"""
    rows = [ln.strip() for ln in text.split("\n") if ln.strip()]
    return rows[-1] if rows else ""


_PPC_NEXT_DROP = ("--repo", "--from-json", "--touched-from", "--push-state")   # 只是工作目錄與這次推送的暫存檔,照抄重跑時不存在,重查指令刻意不帶


def _ppc_call_tokens(tokens):
    """呼叫的參數去掉 _PPC_NEXT_DROP 與它的值、也去掉空字串(假 lumos 用空白接起來記,空參數記不下來)。"""
    out, skip = [], False
    for x in tokens:
        if skip:
            skip = False
        elif x in _PPC_NEXT_DROP:
            skip = True
        elif x:
            out.append(x)
    return out


def _ppc_next_matches_call(last, lines):
    """最後一行的 lumos 指令,是不是假 lumos 收到的某一筆真實呼叫 → (argv, 對到的呼叫或 None)。"""
    import shlex
    argv = shlex.split(last.split(":", 1)[-1])[1:]
    want = _ppc_call_tokens(argv)
    return argv, next((ln for ln in lines if _ppc_call_tokens(ln.split(" ")) == want), None)


def t_prepush_next_step_is_the_call_the_gate_ran():
    """真跑掛鉤、每道閘各擋一次:掛鉤輸出的最後一行,要跟那道閘剛才實際收到的呼叫一字不差(只差 --repo 與暫存檔旗標)。
    判準是假 lumos 記下的真實呼叫,不是掛鉤自己的字串,所以各閘範圍不同的形狀都驗得到:①一般推送、一次推兩個 ref 指第一個;
    ②新分支首推(三套範圍互不相同);③帶 shell 特殊字元與中文的分支名、遠端名,整行貼進 shell 參數不走樣;④推標籤的安全證據;
    ⑤代碼審沒給 LUMOS-BLOCKS 行;⑥push-summary 回 2(只印一行推送彙總沒印出來)也有下一步;⑦每條印出來的 lumos 指令交給真的 lumos 解析一次。
    翻紅釘:任一道改用共用範圍或別道的範圍 → ②紅;拿掉分支名、ref 名或遠端名的引號 → ③紅;推標籤那道漏 --security-only → ④紅;
    push-summary 失敗那條路不印 → ⑥紅;某閘的旗標打錯 → ⑦紅。真的 git push 在掛鉤之後還會印自己的 failed to push,那行這裡驗不到也改不了。"""
    print("t_prepush_next_step_is_the_call_the_gate_ran")
    _need_src("scripts/hooks/pre-push")
    import shlex
    import subprocess as sp
    root, base, head = _ss_ppc_repo()
    gates = (*_PPC_GATES, ("room-guard", {"FAKE_RCS": "room-guard:1"}), ("secret-scan", {"FAKE_RCS": "secret-scan:1"}),
             ("contract-diff", {"FAKE_RCS": "contract-diff:1"}), ("ef-guard", {"FAKE_RCS": "ef-guard:1"}), ("vuln-scan", {"FAKE_RCS": "vuln-scan:1"}),
             ("dotnet-checks", {"FAKE_RCS": "dotnet-checks:1"}), ("evidence-size", {"FAKE_RCS": "evidence:1"}))
    printed = {}
    pbin = root.with_name(root.name + "-tmp") / "bin"
    pbin.mkdir(parents=True)
    got = pbin / "argv.txt"
    (pbin / "lumos").write_text(f'#!/bin/sh\nprintf "%s\\n" "$@" > {shlex.quote(str(got))}\n', encoding="utf-8")
    (pbin / "lumos").chmod(0o755)

    def pasted(last):
        """把最後一行冒號後整段貼進真的 shell 跑,回 lumos 收到的參數(Python 斷詞不會在分號斷開,要真的跑才驗得到引號)。"""
        got.unlink(missing_ok=True)
        sp.run(["/bin/bash", "-c", last.split(":", 1)[-1]], env={"PATH": f"{pbin}:/usr/bin:/bin"}, capture_output=True, text=True)
        return got.read_text(encoding="utf-8").splitlines() if got.exists() else None

    def expect(label, stdin, **env):
        rc, lines, out = _ppc_run(root, stdin, **env)
        last = _ppc_last_line(out)
        ok = rc == 1 and last.startswith("下一步:lumos ") and "--no-verify" not in last
        argv, call = _ppc_next_matches_call(last, lines) if ok else ([], None)
        check(f"{label}:最後一行就是閘收到的那筆呼叫", call is not None, f"{last}\n{lines}\n{out[-400:]}")
        return last, argv
    try:
        stdin = f"refs/heads/main {head} refs/heads/main {base}\n"
        bl = root / "governance" / "anchor-baseline.json"
        for gate, env in gates:
            if env is None:
                bl.write_text("{}\n\n", encoding="utf-8")
                rc, _lines, out = _ppc_run(root, stdin)
                _nh_git(root, "checkout", "--", "governance/anchor-baseline.json")
                last = _ppc_last_line(out)
                check("①anchor-baseline:最後一行是把簽名檔提交", rc == 1 and last.startswith("下一步:git add governance/anchor-baseline.json && git commit"), last)
            else:
                _last, printed[gate] = expect(f"①{gate}", stdin, **env)
        rc, _lines, out = _ppc_run(root, stdin, FAKE_RCS="home:1,drift:1")
        check("①兩道都擋 → 指第一筆", rc == 1 and "home check" in _ppc_last_line(out), _ppc_last_line(out))
        last, argv = expect("①一次推兩個 ref", f"refs/heads/a {head} refs/heads/a {base}\nrefs/heads/b {head} refs/heads/b {base}\n", FAKE_RCS="code-loop:1")
        check("①兩個 ref 都擋 → 指第一個", argv[argv.index("--branch") + 1] == "a", last)
        _nh_git(root, "update-ref", "refs/remotes/Lumos/main", base)   # 遠端已知 base:home 的起點才不會退回空樹
        zero = "0" * 40
        first = f"refs/heads/feat {head} refs/heads/feat {zero}\n"
        hrange, brange = f"{base}..{head}", f"{head}..{head}"   # push-range 的答案故意跟 home 那條不同,三套範圍才分得開
        for gate in ("home", "note-shape", "spec-gate", "code-loop", "drift", "room-guard"):
            last, argv = expect(f"②新分支首推 {gate}", first, FAKE_RCS=f"{gate}:1", FAKE_PUSH_RANGE=brange)
            if gate in ("drift", "room-guard"):
                check(f"②{gate} 原樣帶全零舊值與遠端 ref", f"{zero}..{head}" in argv and "refs/heads/feat" in argv, last)
            else:
                check(f"②{gate} 用自己那一套範圍", (hrange if gate in ("home", "note-shape") else brange) in argv, last)
        oddref = "refs/heads/feat;'中x"
        odd = f"{oddref} {head} {oddref} {base}\n"
        for gate in ("code-loop", "drift"):
            last, argv = expect(f"③分支名帶分號、單引號與中文 {gate}", odd, FAKE_RCS=f"{gate}:1")
            check(f"③{gate}:中文照原樣印,整行貼進 shell 參數不走樣", "中x" in last and pasted(last) == argv, f"{last}\n{pasted(last)}")
        remote = "https://example.test/r?a=1&b=2"
        last, argv = expect("③遠端名是帶 & 的網址 drift", stdin, hook_argv=(remote,), FAKE_RCS="drift:1")
        check("③遠端名整行貼進 shell 不走樣", remote in argv and pasted(last) == argv, f"{last}\n{pasted(last)}")
        last, argv = expect("④推標籤的安全證據", f"refs/tags/v1 {head} refs/tags/v1 {zero}\n", FAKE_RCS="code-loop:1")
        check("④指令是安全證據那一道", "--security-only" in argv and "--diff" not in argv, last)
        expect("⑤代碼審沒給種類行", stdin, FAKE_RCS="code-loop:1", FAKE_CL_LINE="NONE")
        rc, _lines, out = _ppc_run(root, stdin, FAKE_RCS="home:1,push-summary:2")
        check("⑥push-summary 回 2:「推送彙總沒印出來」之後最後一行照樣是下一步",
              rc == 1 and "推送彙總沒印出來" in out and _ppc_last_line(out).startswith("下一步:lumos home check --diff "), out[-400:])
        for gate, argv in printed.items():
            # 不帶 --help:help 一讀到就結束,後面的旗標寫錯不會被抓到。指令在假 repo 裡可能回非零,這裡只看參數解析(訊息是 lumos 自己的中文版)
            p = sp.run([sys.executable, GRAPHCTL, *[x for x in argv if x]], capture_output=True, text=True, cwd=str(root))
            check(f"⑦{gate}:真的 lumos 認得這行指令", not any(x in p.stderr for x in ("這個指令", "不認得這幾個參數", "少了必須要給的", "這個值")), p.stderr[-300:])
    finally:
        _ppc_cleanup(root)


def t_prepush_blocked_last_line_is_next_step():
    """全套測試紅與自主迴圈那支紅(這兩條路不經彙總)→ 最後一行是重跑指令,不是 git push --no-verify。
    純文件推送時自主迴圈只跑 -k real_claude_md,重跑指令要照實帶上;直譯器路徑有空白時照抄不會斷。
    翻紅釘:全套紅的段落拿掉下一步 → 紅;自主迴圈那段拿掉 → 紅;漏實際的 -k → ②紅;直譯器不加引號 → ③紅。"""
    print("t_prepush_blocked_last_line_is_next_step")
    _need_src("scripts/hooks/pre-push")
    import shlex
    root, base, head = _ppc_repo()
    try:
        (root / "scripts" / "test_autonomous_loop.py").write_text(_PPC_AUTOLOOP, encoding="utf-8")
        stdin = f"refs/heads/main {head} refs/heads/main {base}\n"
        for label, env, want in (("全套測試", {"FAKE_SUITE_RED": "1"}, "scripts/test_lumos.py -k t_fake_red_case"),
                                 ("自主迴圈那支", {"FAKE_AUTOLOOP_RED": "1"}, "scripts/test_autonomous_loop.py")):
            rc, _lines, out = _ppc_run(root, stdin, **env)
            last = _ppc_last_line(out)
            check(f"{label}紅 → 最後一行是重跑指令", rc == 1 and last.startswith("下一步:") and want in last and "--no-verify" not in last, last)
        rc, _lines, out = _ppc_run(root, stdin, FAKE_AUTOLOOP_RED="1", FAKE_PITFALLS_JSON='{"tier": "standard", "suite": "docs"}')
        last = _ppc_last_line(out)
        check("②純文件推送:重跑指令帶實際跑的 -k", rc == 1 and last.endswith("scripts/test_autonomous_loop.py -k real_claude_md"), last)
        spaced = root.with_name(root.name + "-tmp") / "有 空白" / "python"
        spaced.parent.mkdir(parents=True)
        spaced.symlink_to(sys.executable)
        for label, env in (("全套測試", {"FAKE_SUITE_RED": "1"}), ("自主迴圈那支", {"FAKE_AUTOLOOP_RED": "1"})):
            rc, _lines, out = _ppc_run(root, stdin, FAKE_PY_PATH=str(spaced), **env)
            last = _ppc_last_line(out)
            check(f"③{label}:直譯器路徑有空白,照抄不會斷", shlex.split(last.split(":", 1)[-1])[0] == str(spaced), last)
    finally:
        _ppc_cleanup(root)


def t_superseded_contract_not_sent():
    """標了 [status:superseded] 的合約行不再送出:派工鏡頭兩條路、規格閘的相依回歸、改檔推播的合約徽章都不算它;
    還生效的行照舊,句子裡只是提到作廢字樣的也照舊。翻紅釘:_contract_key_matches 不濾 → ①②紅;_impact_contract 不濾 → ③紅。"""
    print("t_superseded_contract_not_sent")
    import types
    m = _load_lumos_module()
    live = "KEY:★INVARIANT★ 還生效 [test:t_a]"
    prose = "KEY:★INVARIANT★ 別寫 status:superseded 這幾個字以外的作廢法 [test:t_b]"
    text = "\n".join([
        live, prose,
        "KEY:★INVARIANT★ 舊的 [test:t_c] [status:superseded] [被取代:Systems/新]",
        "KEY:★IRREVERSIBLE★ 舊的 [status:SUPERSEDED] [被取代:無 不用了]",
        "KEY:★CHECKPOINT★ 舊的 [status:superseded] [被取代:無 不用了]",
    ])
    check("①掃描只留還生效的兩行", [s for s, _m in m._contract_key_matches(text)] == [live, prose], m._contract_key_matches(text))
    check("①帶種類的回傳同樣濾", [k for _s, _m, k in m._contract_key_matches(text, with_kind=True)] == ["INVARIANT", "INVARIANT"])
    check("②派工鏡頭印的行", m._lens_contract_lines(text) == [live, prose], m._lens_contract_lines(text))
    check("②派工鏡頭分類用的列", [s for _k, s in m._lens_contract_rows(text)] == [live, prose])
    check("②規格閘相依回歸的合約文字", len(m._contract_texts(text)) == 2 and all("舊的" not in x for x in m._contract_texts(text)))

    def note_with(summary_text):
        n = m.Note()
        n.fields = {"type": "system", "status": "doing", "summary": summary_text}
        return n
    check("③只剩作廢的 INVARIANT → 沒有合約徽章", m._impact_contract(note_with("KEY:★INVARIANT★ x [status:superseded]"))[0] is None)
    check("③作廢的 COMBO 不算", m._impact_contract(note_with("KEY:★INVARIANT★ ★COMBO★ x [status:superseded]"))[1] is False)
    check("③只剩作廢的 IRREVERSIBLE → 沒有合約徽章", m._impact_contract(note_with("KEY:★IRREVERSIBLE★ x [status:superseded]"))[0] is None)
    check("③還生效的 INVARIANT 不受影響", m._impact_contract(note_with("KEY:★INVARIANT★ x\nKEY:★IRREVERSIBLE★ y [status:superseded]"))[0] == "INVARIANT")

    def door(summary_text):
        plan = m.Note()
        plan.fields = {"type": "project", "status": "doing"}
        return m._door_linked_signals(types.SimpleNamespace(notes={"Systems/A.md": note_with(summary_text)}), plan, "看 [[Systems/A]]")
    check("④計劃連到的節點只有作廢的 ★IRREVERSIBLE★ → 不算風險訊號", door("KEY:★IRREVERSIBLE★ x [status:superseded]") == [], door("KEY:★IRREVERSIBLE★ x [status:superseded]"))
    check("④還生效的 ★IRREVERSIBLE★ 照算", [w for _n, w in door("KEY:★IRREVERSIBLE★ x")] == ["★IRREVERSIBLE★"], door("KEY:★IRREVERSIBLE★ x"))


def t_prepush_summary_records_event():
    """[S12] 有擋下時版控治理帳多一筆 prepush-summary(kind blocked、hard、帶這次推送的識別碼、extra 帶筆數、閘數、閘名清單、推送行數);
    push-summary 失敗時掛鉤仍回 1、只印一行「推送彙總沒印出來」(不再有簡版彙總,Projects/拆掉推送掛鉤配舊版lumos的相容_計劃〈範圍〉6)。
    用真的 lumos 寫帳(假 lumos 把 push-summary 轉給真的)。
    翻紅釘:push-summary 不寫帳 → ①紅;_KNOWN_GATES 沒登記 prepush-summary → ①紅(寫入器拒寫);掛鉤看 push-summary 的回傳碼決定擋不擋 → ③紅。"""
    print("t_prepush_summary_records_event")
    import json as _j
    _need_src("scripts/hooks/pre-push")
    root, base, head = _ppc_repo()
    try:
        stdin = f"refs/heads/main {head} refs/heads/main {base}\nrefs/heads/main {head} refs/heads/feat {base}\n"
        led = root / "docs" / ".governance-log.jsonl"
        before = led.read_text(encoding="utf-8").splitlines() if led.exists() else []
        rc, lines, out = _ppc_run(root, stdin, FAKE_RCS="home:1,drift:1")
        after = led.read_text(encoding="utf-8").splitlines() if led.exists() else []
        evs = [_j.loads(x) for x in after[len(before):] if x.strip()]
        ps = [e for e in evs if e.get("gate") == "prepush-summary"]
        e = ps[0] if len(ps) == 1 else {}
        check("①多一筆 prepush-summary:blocked、hard、帶推送識別碼", len(ps) == 1 and e.get("kind") == "blocked" and e.get("hard") is True
              and str(e.get("attempt_id", "")).count("-") >= 1, f"{ps} {out[-400:]}")
        check("②extra:4 筆、2 道閘、閘名清單、2 行推送", e.get("blocks") == 4 and e.get("gates_n") == 2
              and sorted(e.get("gates") or []) == ["drift", "home"] and e.get("refs") == 2, str(e))
        rc, lines, out = _ppc_run(root, stdin, FAKE_RCS="home:1,push-summary:2")
        check("③push-summary 失敗 → 掛鉤仍回 1、印「推送彙總沒印出來」、沒有簡版彙總、全套沒跑",
              rc == 1 and "推送彙總沒印出來" in out and "簡版彙總" not in out and "SUITE" not in lines,
              f"rc={rc} {out[-400:]}")
    finally:
        _ppc_cleanup(root)
