# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_062_drift_fix:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ═══ 存量漂移改法(Projects/存量漂移改法_計劃):drift fix、settle 對 pass、E5 標記、結案列回頭條件、表態綁關係 ═══

_DF_PAY = ("KEY:★INVARIANT★ 大額退費要人工核可 [test:t_refund]\nKEY:★INVARIANT★ 合約乙 [test:t_b]\n"
           "KEY:★INVARIANT★ 合約丙 [test:t_c]\nKEY:★INVARIANT★ 合約丁 [test:t_d]\nKEY:★INVARIANT★ 合約戊 [test:t_e]\n"
           "KEY:★INVARIANT★ 合約己 [test:t_f]\nKEY:★INVARIANT★ 合約庚 [test:t_g]")


def _df_commit(root, msg="c", date=None):
    """提交(可指定作者與提交者日期,c1 推轉正日期用)。"""
    import subprocess as sp, os as _os
    e = dict(_os.environ)
    if date:
        e["GIT_AUTHOR_DATE"] = e["GIT_COMMITTER_DATE"] = date + "T12:00:00"
    sp.run(["git", "-C", str(root), "add", "-A"], capture_output=True, env=e)
    sp.run(["git", "-C", str(root), "commit", "-qm", msg, "--no-verify"], capture_output=True, env=e)


def _df_fix(vault, *args, env=None):
    import subprocess as sp, os as _os
    e = dict(_os.environ)
    e.pop("LUMOS_DRIFT_FIX_FAULT", None)
    if env:
        e.update(env)
    r = sp.run([sys.executable, GRAPHCTL, "--vault", str(vault), "drift", "fix", *args], capture_output=True, text=True, env=e)
    return r.returncode, r.stdout + r.stderr


def _df_rows(root, name="drift-fixes.jsonl"):
    import json as _j
    p = root / "governance" / name
    return [_j.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.is_file() else []


def _df_find(vault, kind, path):
    fs = _dr_scan(vault)
    return [f for f in fs if f["kind"] == kind and f["path"] == path] if isinstance(fs, list) else fs


def _df_repo():
    """存量漂移改法的測試專案:_dr_repo + 家筆記 Pay 有好幾條綁了測試的正式合約行 + 已收尾的計劃 Done_計劃。"""
    root = _dr_repo()
    _nh_node(root, "Pay", summary=_DF_PAY)
    _nh_node(root, "Done_計劃", typ="project", folder="Projects", resp=None, status="done", summary="KEY:d")
    _df_commit(root, "df base", "2026-08-01")
    return root


def t_drift_fix_refuses_wrong_kind():
    """[S1] drift fix 指定的行不是那一種、參數與種類不合、--kind 不是 c1–c5、同名好幾篇、沒被追蹤、有不是工具留下的改動、
    帶 BOM 或 CRLF → 回 2、不寫任何檔;drift fix 走自己的分派,不被當成 ack。

    翻紅釘:_drift_fix_load 拿掉 _drift_current_finding 的判定 → ②紅(c3 的改法會套上去);_drift_fix_args_err 拿掉
    「不收」那段 → ③紅;_drift_fix_target 改回 env.find → ⑤紅(取第一篇);乾淨檢查拿掉 → ⑥⑦紅;
    main 的 drift 分派改回「不是 scan 就當 ack」→ ⑨紅(寫出表態檔)。
    """
    print("t_drift_fix_refuses_wrong_kind")
    root = _df_repo()
    v = root / _DR_VAULT
    _nh_file(root, f"{_DR_VAULT}/Issues/I.md", "---\ntype: issue\nstatus: open\n---\n# I\n[[Projects/Done_計劃]]\n")
    (v / "Verification" / "G.md").write_text(_dr_guard_text("pass"), encoding="utf-8")
    _nh_file(root, f"{_DR_VAULT}/Systems/Dup.md", "---\ntype: issue\nstatus: open\n---\n# D\n[[Projects/Done_計劃]]\n")
    _nh_file(root, f"{_DR_VAULT}/Issues/Dup.md", "---\ntype: issue\nstatus: open\n---\n# D\n[[Projects/Done_計劃]]\n")
    (v / "Issues" / "Bom.md").write_bytes(b"\xef\xbb\xbf---\ntype: issue\nstatus: open\n---\n# B\n[[Projects/Done_\xe8\xa8\x88\xe5\x8a\x83]]\n")
    (v / "Issues" / "Crlf.md").write_bytes("---\r\ntype: issue\r\nstatus: open\r\n---\r\n# C\r\n[[Projects/Done_計劃]]\r\n".encode("utf-8"))
    _df_commit(root, "cases")
    fs = _dr_scan(v)
    check("①前置:I 第 3 行是 c2、G 有 c1、BOM 與 CRLF 那兩篇也被列成 c2", isinstance(fs, list)
          and ("Issues/I.md", 3) in [(f["path"], f["line"]) for f in fs if f["kind"] == "c2"]
          and any(f["kind"] == "c1" and f["path"] == "Verification/G.md" for f in fs)
          and {"Issues/Bom.md", "Issues/Crlf.md"} <= {f["path"] for f in fs if f["kind"] == "c2"}, str(fs)[:500])
    before = _nh_git(root, "status", "--porcelain").stdout
    rc, out = _df_fix(v, "Issues/I", "3", "--kind", "c3", "--status", "pass")
    check("②那一行不是這一種(c2 那行指定 c3):回 2、說明現在不是", rc == 2 and "現在不是 c3" in out, out)
    rc, out = _df_fix(v, "Verification/G", "20", "--kind", "c1", "--status", "pass")
    check("③參數與種類不合(c1 帶 --status):回 2", rc == 2 and "不收 --status" in out, out)
    rc, out = _df_fix(v, "Issues/I", "3", "--kind", "probe")
    check("④--kind probe:回 2、指到把待辦做掉或 drift ack", rc == 2 and "drift ack" in out and "沒有工具改法" in out, out)
    rc, out = _df_fix(v, "Issues/I", "3", "--kind", "c9")
    check("④--kind 不是 c1–c5:回 2", rc == 2 and "c1/c2/c3/c4/c5" in out, out)
    rc, out = _df_fix(v, "Dup", "3", "--kind", "c2", "--close", "--status", "done", "--reason", "已經修好了")
    check("⑤節點同名好幾篇:回 2、要完整路徑(不猜第一篇)", rc == 2 and "同名筆記有 2 篇" in out, out)
    _nh_file(root, f"{_DR_VAULT}/Issues/New.md", "---\ntype: issue\nstatus: open\n---\n# N\n[[Projects/Done_計劃]]\n")
    check("⑥前置:New 沒被追蹤、但確實是 c2", "Issues/New.md" in _nh_git(root, "status", "--porcelain", "-uall").stdout
          and _df_find(v, "c2", "Issues/New.md"), "")
    rc, out = _df_fix(v, "Issues/New", "3", "--kind", "c2", "--close", "--status", "done", "--reason", "已經修好了")
    check("⑥沒被追蹤:回 2(改壞了退不回來)", rc == 2 and "沒被 git 追蹤" in out, out)
    (v / "Issues" / "New.md").unlink()
    ip = v / "Issues" / "I.md"
    ip.write_text(ip.read_text(encoding="utf-8") + "\n別人寫到一半\n", encoding="utf-8")
    check("⑦前置:I 有別人的未提交改動", " M " in _nh_git(root, "status", "--porcelain").stdout, "")
    rc, out = _df_fix(v, "Issues/I", "3", "--kind", "c2", "--close", "--status", "done", "--reason", "已經修好了")
    check("⑦有不是工具自己留下的未提交改動:回 2、別人的改動還在", rc == 2 and "未提交的改動" in out
          and "別人寫到一半" in ip.read_text(encoding="utf-8"), out)
    _nh_git(root, "checkout", "--", f"{_DR_VAULT}/Issues/I.md")
    for name in ("Bom", "Crlf"):
        raw = (v / "Issues" / f"{name}.md").read_bytes()
        rc, out = _df_fix(v, f"Issues/{name}", "3", "--kind", "c2", "--close", "--status", "done", "--reason", "已經修好了")
        check(f"⑧{name}:回 2、講明原因、檔案一個位元組都沒動", rc == 2 and {"Bom": "BOM", "Crlf": "CRLF"}[name] in out
              and (v / "Issues" / f"{name}.md").read_bytes() == raw, out)
        rc, out = _df_fix(v, f"Issues/{name}", "3", "--kind", "c2", "--close", "--status", "done", "--reason", "已經修好了",
                          "--dry-run")
        check(f"⑧{name}:--dry-run 也回 2(預覽跟實寫一致)", rc == 2, out)
    check("②–⑧全部擋下後:工作目錄跟擋之前一樣、沒寫表態檔與修復帳",
          _nh_git(root, "status", "--porcelain").stdout == before
          and not (root / "governance" / "drift-acks.jsonl").exists() and not (root / "governance" / "drift-fixes.jsonl").exists(),
          _nh_git(root, "status", "--porcelain").stdout)
    rc, out = _df_fix(v, "Issues/I", "3", "--kind", "c2", "--close", "--status", "done", "--reason", "已經修好了", "--dry-run")
    check("⑨drift fix 走自己的分派:dry-run 印預覽、不寫表態檔", rc == 0 and "預覽" in out
          and not (root / "governance" / "drift-acks.jsonl").exists(), out)


def t_drift_fix_c1_rewrites_with_commit_date():
    """[S2] c1 修已 pass 的守衛紀錄:改寫四種預告句,日期依序取 --date、那篇已寫的轉正日期、守衛紀錄第一次變成 pass 的提交
    日期(那一筆若也是檔案第一次出現就不算);推不出、shallow、已寫的兩個日期不同時擋下、不用今天;家節點沒有綁測試的正式行擋下;
    下一個非空行是手補的「已轉正」時刪掉 settle 句那一行、不疊。

    翻紅釘:_guard_pass_commit_date 改成拿今天 → ②紅;拿掉「那一筆也是第一次出現」→ ⑦紅;_guard_settled_date 先查 git 再看
    已寫日期 → ⑤紅;拿掉兩處日期不同的檢查 → ⑥紅;_guard_pass_home 拿掉 → ⑧紅(家節點沒有正式行也改);
    _guard_settle_rewrite 的 settle-del 拿掉 → ⑨紅(疊出兩行已轉正);shallow 檢查拿掉 → ⑩紅。
    """
    print("t_drift_fix_c1_rewrites_with_commit_date")
    import hashlib, subprocess as sp, tempfile as _tf, datetime
    today = datetime.date.today().isoformat()
    root = _df_repo()
    v = root / _DR_VAULT
    V = v / "Verification"
    specs = {"G": "大額退費要人工核可", "G2": "合約乙", "G3": "合約丙", "G4": "合約丁", "G6": "沒轉正的合約", "G7": "合約己"}
    for name, claim in specs.items():
        (V / f"{name}.md").write_text(_dr_guard_text("pending", claim=claim), encoding="utf-8")
    _df_commit(root, "plan", "2026-09-01")
    for name in specs:
        t = (V / f"{name}.md").read_text(encoding="utf-8").replace("status: pending", "status: pass").replace(
            "status/pending", "status/pass")
        if name == "G3":
            t = t.replace("還沒定案\n  TEST", "還沒定案(2026-09-15 已轉正)\n  TEST")
        if name == "G4":
            t = t.replace("還沒定案\n  TEST", "還沒定案(2026-09-15 已轉正)\n  TEST").replace(
                "不要手改狀態。\n", "不要手改狀態。\n\n2026-09-16 已轉正:手補的\n")
        if name == "G7":
            t = t.replace("不要手改狀態。\n", "不要手改狀態。\n\n2026-09-18 已轉正:人手補的說明\n")
        (V / f"{name}.md").write_text(t, encoding="utf-8")
    _df_commit(root, "舊版 settle 轉正", "2026-09-20")
    (V / "G5.md").write_text(_dr_guard_text("pass", claim="合約戊"), encoding="utf-8")
    _df_commit(root, "整批匯入", "2026-09-22")
    fs = _dr_scan(v)
    g1 = sorted(f["line"] for f in fs if f["kind"] == "c1" and f["path"] == "Verification/G.md")
    check("①前置:G 有四筆 c1、轉正那次提交的日期是 2026-09-20", len(g1) == 4 and "2026-09-20" in _nh_git(
        root, "log", "--format=%as", "--", f"{_DR_VAULT}/Verification/G.md").stdout, str(g1))
    rc, out = _df_fix(v, "Verification/G", str(g1[0]), "--kind", "c1")
    t = (V / "G.md").read_text(encoding="utf-8")
    check("②沒給日期:用守衛紀錄第一次變成 pass 的提交日期(不是今天)", rc == 0
          and "TEST:[2026-09-20] 預告已轉正,合約改由 [[Systems/Pay]] 的正式合約行守" in t
          and "還沒定案(2026-09-20 已轉正)" in t and "\n預告當時為什麼還不做:" in t and "\n(2026-09-20 已轉正)\n" in t
          and (today == "2026-09-20" or today not in t), out + t)
    check("②c1 整篇消失", not _df_find(v, "c1", "Verification/G.md"), "")
    rows = _df_rows(root)
    check("③修復帳一筆:種類、路徑、改後指紋等於磁碟", len(rows) == 1 and rows[0]["kind"] == "c1"
          and rows[0]["path"] == f"{_DR_VAULT}/Verification/G.md"
          and rows[0]["after_sha256"] == hashlib.sha256((V / "G.md").read_bytes()).hexdigest() and rows[0]["changed"], str(rows))
    ln = lambda n: str(min(f["line"] for f in _df_find(v, "c1", f"Verification/{n}.md")))
    rc, out = _df_fix(v, "Verification/G2", ln("G2"), "--kind", "c1", "--date", "2026-09-05")
    check("④--date 優先", rc == 0 and "TEST:[2026-09-05]" in (V / "G2.md").read_text(encoding="utf-8"), out)
    rc, out = _df_fix(v, "Verification/G3", ln("G3"), "--kind", "c1")
    check("⑤那篇已寫的轉正日期(WHY 行尾)優先於提交日期", rc == 0 and "TEST:[2026-09-15]" in (V / "G3.md").read_text(encoding="utf-8"),
          out)
    raw4 = (V / "G4.md").read_bytes()
    rc, out = _df_fix(v, "Verification/G4", ln("G4"), "--kind", "c1")
    check("⑥已寫的兩個日期不同:回 2、不寫", rc == 2 and "不一致" in out and (V / "G4.md").read_bytes() == raw4, out)
    raw5 = (V / "G5.md").read_bytes()
    rc, out = _df_fix(v, "Verification/G5", ln("G5"), "--kind", "c1")
    check("⑦第一次是 pass 的那筆也是檔案第一次出現(匯入):回 2、要 --date", rc == 2 and "第一次出現" in out
          and (V / "G5.md").read_bytes() == raw5, out)
    rc, out = _df_fix(v, "Verification/G5", ln("G5"), "--kind", "c1", "--date", "2026-09-10")
    check("⑦給了 --date 就改", rc == 0 and "TEST:[2026-09-10]" in (V / "G5.md").read_text(encoding="utf-8"), out)
    raw6 = (V / "G6.md").read_bytes()
    rc, out = _df_fix(v, "Verification/G6", ln("G6"), "--kind", "c1", "--date", "2026-09-10")
    check("⑧家節點沒有綁測試的正式行:回 2、講兩條出路", rc == 2 and "pending" in out and "drift ack" in out
          and (V / "G6.md").read_bytes() == raw6, out)
    rc, out = _df_fix(v, "Verification/G7", ln("G7"), "--kind", "c1")
    t7 = (V / "G7.md").read_text(encoding="utf-8")
    check("⑨下一個非空行是手補的已轉正:刪掉 settle 句、不疊一行,日期取手補那天", rc == 0 and "做完之後跑" not in t7
          and t7.count("已轉正:人手補的說明") == 1 and "\n(2026-09-18 已轉正)\n" not in t7 and "TEST:[2026-09-18]" in t7
          and "預告當時為什麼還不做:下游介面還沒定案\n\n2026-09-18 已轉正" in t7, out + t7)
    # ⑩ shallow:淺複製的 repo 查不到完整歷史
    (V / "G8.md").write_text(_dr_guard_text("pending", claim="合約庚"), encoding="utf-8")
    _df_commit(root, "g8 plan", "2026-09-01")
    t8 = (V / "G8.md").read_text(encoding="utf-8").replace("status: pending", "status: pass").replace("status/pending", "status/pass")
    (V / "G8.md").write_text(t8, encoding="utf-8")
    _df_commit(root, "g8 pass", "2026-09-21")
    sh = Path(_tf.mkdtemp(prefix="gctl-shallow-")) / "r"
    sp.run(["git", "clone", "-q", "--depth", "1", "file://" + str(root), str(sh)], capture_output=True)
    sv = sh / _DR_VAULT
    check("⑩前置:淺複製成功、G8 有 c1", (sh / ".git" / "shallow").exists() and _df_find(sv, "c1", "Verification/G8.md"), "")
    rc, out = _df_fix(sv, "Verification/G8", str(min(f["line"] for f in _df_find(sv, "c1", "Verification/G8.md"))), "--kind", "c1")
    check("⑩shallow:回 2、要 --date", rc == 2 and "shallow" in out and "--date" in out, out)


def t_guard_settle_pass_completes_prose():
    """[S3] guard settle 遇到 pass 但還留著預告句:用 guard 區段同一支補改、不需要 --test、接受 --date;沒有預告句照舊回 0 印已轉正;
    前提不符回 2;pending 沒給 --test 或給了 --date 擋下。pending 轉正遇到手補的已轉正段也刪 settle 句(同一支)。

    翻紅釘:_guard_settle_pass 改回一律「已轉正,不用再做」→ ①紅;--test 改回必填 → ①紅(argparse 擋);
    pending 分支拿掉 --date 檢查 → ④紅;_guard_pass_home 拿掉 → ③紅;pending 轉正的 _guard_settle_rewrite 拿掉 settle-del → ⑥紅。
    """
    print("t_guard_settle_pass_completes_prose")
    import datetime
    today = datetime.date.today().isoformat()
    root = _df_repo()
    v = root / _DR_VAULT
    V = v / "Verification"
    (V / "P1.md").write_text(_dr_guard_text("pass"), encoding="utf-8")
    (V / "P2.md").write_text(_dr_guard_text("pass", prose=False), encoding="utf-8")
    (V / "P3.md").write_text(_dr_guard_text("pass", claim="沒轉正的合約"), encoding="utf-8")
    (V / "P5.md").write_text(_dr_guard_text("pending", claim="合約乙"), encoding="utf-8")
    _df_commit(root, "plan", "2026-09-01")
    t5 = (V / "P5.md").read_text(encoding="utf-8").replace("status: pending", "status: pass").replace("status/pending", "status/pass")
    (V / "P5.md").write_text(t5, encoding="utf-8")
    _df_commit(root, "old settle", "2026-09-19")
    check("①前置:P1 是 pass 而且有 c1", _df_find(v, "c1", "Verification/P1.md"), "")
    r = run(v, "guard", "settle", "Verification/P1", "--date", "2026-09-12")
    t1 = (V / "P1.md").read_text(encoding="utf-8")
    check("①pass 還有預告句:不用 --test、照 --date 補改、成功訊息不印 [test:]", r.returncode == 0
          and "TEST:[2026-09-12]" in t1 and "做完之後跑" not in t1 and "[test:" not in r.stdout, r.stdout + r.stderr + t1)
    check("①補改後 c1 消失", not _df_find(v, "c1", "Verification/P1.md"), "")
    r = run(v, "guard", "settle", "Verification/P2")
    check("②pass 沒有預告句:照舊回 0 印已轉正", r.returncode == 0 and "已轉正,不用再做" in r.stdout, r.stdout + r.stderr)
    raw3 = (V / "P3.md").read_bytes()
    r = run(v, "guard", "settle", "Verification/P3", "--date", "2026-09-12")
    check("③前提不符(家節點沒有正式行):回 2、講兩條出路、不寫", r.returncode == 2 and "pending" in r.stderr
          and "drift ack" in r.stderr and (V / "P3.md").read_bytes() == raw3, r.stdout + r.stderr)
    _gp(v, "guard", "plan", "Systems/Pay", "新預告的合約", "--plan", "Projects/退款_計劃", "--phase", "P1", "--due", "2099-12-31",
        "--why", "還沒定", "--owner", "enzo", "--name", "新預告")
    g4 = [x for x in V.glob("*.md") if "新預告" in x.stem][0]
    raw4 = g4.read_bytes()
    r = run(v, "guard", "settle", "Verification/" + g4.stem)
    check("④pending 沒給 --test:回 2", r.returncode == 2 and "--test" in r.stderr and g4.read_bytes() == raw4, r.stdout + r.stderr)
    r = run(v, "guard", "settle", "Verification/" + g4.stem, "--test", "t_new", "--date", "2026-09-12")
    check("④pending 給了 --date:回 2", r.returncode == 2 and "--date" in r.stderr and g4.read_bytes() == raw4, r.stdout + r.stderr)
    r = run(v, "guard", "settle", "Verification/P5")
    check("⑤沒給 --date:推出守衛紀錄變成 pass 那次提交的日期", r.returncode == 0
          and "TEST:[2026-09-19]" in (V / "P5.md").read_text(encoding="utf-8"), r.stdout + r.stderr)
    g4.write_text(g4.read_text(encoding="utf-8").replace("不要手改狀態。\n", "不要手改狀態。\n\n2026-09-18 已轉正:人手補的\n"),
                  encoding="utf-8")
    check("⑥前置:pending 那篇 settle 句後面有手補段", "2026-09-18 已轉正:人手補的" in g4.read_text(encoding="utf-8")
          and "做完之後跑" in g4.read_text(encoding="utf-8"), "")
    r = run(v, "guard", "settle", "Verification/" + g4.stem, "--test", "t_new")
    t4 = g4.read_text(encoding="utf-8")
    check("⑥pending 轉正也走同一支:刪掉 settle 句、不疊一行「(今天 已轉正)」", r.returncode == 0 and "做完之後跑" not in t4
          and f"\n({today} 已轉正)\n" not in t4 and t4.count("已轉正:人手補的") == 1, r.stdout + r.stderr + t4)


def t_drift_fix_c3_sets_status_and_note():
    """[S4] c3:只收驗證紀錄扣掉 pending 的合法值;改 status 並同步標籤、正文最後加一行依狀態措辭的說明;--by 找不到或猜不準擋下,
    寫進去的是完整路徑的連結;正文最後停在沒閉合的圍欄擋下;原本的正文不改。

    翻紅釘:_DRIFT_C3_STATUSES 放進 pending → ②紅;_drift_fix_by 改成取第一篇 → ③紅;措辭不分狀態 → ⑥紅;
    _drift_append_note 拿掉圍欄檢查 → ⑦紅;加行位置改成直接接在檔尾 → ④「隔一個空行、原正文不動」紅。
    """
    print("t_drift_fix_c3_sets_status_and_note")
    import datetime
    today = datetime.date.today().isoformat()
    root = _df_repo()
    v = root / _DR_VAULT
    V = v / "Verification"
    ref = 'plan_refs:\n  - "[[Projects/Done_計劃]]"\ntags:\n  - type/verification\n  - status/pending'
    body = "# V\n\n原本的正文第一段。\n\n原本的第二段。\n\n\n"
    write(v, "Verification/V.md", "type: verification\nstatus: pending\n" + ref, body=body)
    write(v, "Verification/V2.md", "type: verification\nstatus: pending\n" + ref, body="# V2\n內容\n")
    write(v, "Verification/V3.md", "type: verification\nstatus: pending\n" + ref, body="# V3\n```\n沒關的圍欄\n")
    write(v, "Verification/V4.md", "type: verification\nstatus: pending\n" + ref, body="")
    _nh_file(root, f"{_DR_VAULT}/Systems/Dup.md", "---\ntype: system\n---\n# D\n")
    _nh_file(root, f"{_DR_VAULT}/Issues/Dup.md", "---\ntype: issue\nstatus: open\n---\n# D\n")
    _df_commit(root, "c3 cases")
    check("①前置:V 第 3 行是 c3", [f["line"] for f in _df_find(v, "c3", "Verification/V.md")] == [3], "")
    raw = (V / "V.md").read_bytes()
    for bad in ("pending", "done"):
        rc, out = _df_fix(v, "Verification/V", "3", "--kind", "c3", "--status", bad)
        check(f"②--status {bad} 不合法:回 2、列出合法值", rc == 2 and "abandoned/pass/stale/superseded" in out, out)
    for by, why in (("Dup", "同名好幾篇"), ("不存在的", "找不到")):
        rc, out = _df_fix(v, "Verification/V", "3", "--kind", "c3", "--status", "pass", "--by", by)
        check(f"③--by {by}:{why} → 回 2", rc == 2 and why in out, out)
    check("②③擋下都沒動檔", (V / "V.md").read_bytes() == raw, "")
    rc, out = _df_fix(v, "Verification/V", "3", "--kind", "c3", "--status", "pass", "--by", "Done_計劃")
    t = (V / "V.md").read_text(encoding="utf-8")
    want = f"{today} 狀態改為 pass(存量漂移 c3),由 [[Projects/Done_計劃]] 解決"
    check("④status、標籤改成 pass;短名解成完整路徑的連結(不加反引號)", rc == 0 and "status: pass" in t and "status/pass" in t
          and "status/pending" not in t and f"[[Projects/Done_計劃]]" in t and "`[[" not in t, out + t)
    check("④加在正文最後一個非空行之後、隔一個空行,檔尾一個換行;原本的正文一字不動",
          t.endswith("原本的第二段。\n\n" + want + "\n") and "# V\n\n原本的正文第一段。\n\n原本的第二段。\n" in t, repr(t[-200:]))
    check("④c3 消失", not _df_find(v, "c3", "Verification/V.md"), "")
    rc, out = _df_fix(v, "Verification/V2", "3", "--kind", "c3", "--status", "stale", "--by", "Systems/Pay")
    t2 = (V / "V2.md").read_text(encoding="utf-8")
    check("⑥stale 的措辭是「參考」", rc == 0 and f"{today} 狀態改為 stale(存量漂移 c3),參考 [[Systems/Pay]]" in t2, out + t2)
    raw3 = (V / "V3.md").read_bytes()
    rc, out = _df_fix(v, "Verification/V3", "3", "--kind", "c3", "--status", "abandoned")
    check("⑦正文最後停在沒閉合的圍欄:回 2、不寫", rc == 2 and "圍欄" in out and (V / "V3.md").read_bytes() == raw3, out)
    rc, out = _df_fix(v, "Verification/V4", "3", "--kind", "c3", "--status", "superseded")
    t4 = (V / "V4.md").read_text(encoding="utf-8")
    check("⑧正文是空的:放在開頭欄位結束那行之後", rc == 0 and t4.endswith(f"---\n{today} 狀態改為 superseded(存量漂移 c3)\n"),
          out + repr(t4[-120:]))


def t_drift_fix_c4_evidence_then_replace():
    """[S5] c4 只列證據、範本與一條預填好的 lumos set 整欄指令,不寫檔、不做乾淨檢查、不寫修復帳;不收 --old/--new。
    ★c4 不自己寫開頭欄位★(Enzo 2026-09-30 裁,代碼審四輪:自己寫原始文字每輪都漏一種 YAML 形狀):改用既有的 lumos set 整欄重寫;
    指令裡要改的那項放佔位字,原封不動照貼會被 set 擋下;填好整句照貼就改好、c4 消失。
    漂移修法補強(2026-09-30)後:範本句的卷證一律是 <卷證>(不自動填),卷證目錄列在清單裡、標來源(細節見
    t_drift_c4_reports_from_first_commit)。

    翻紅釘:證據頁不標要改的那項或指令各項跟讀到的不一致 → ②紅;c4 也做乾淨檢查 → ③紅;set 拿掉佔位字檢查 → ④紅;
    範本改回自動填卷證目錄 → ②範本紅。
    """
    print("t_drift_fix_c4_evidence_then_replace")
    import shlex as _shlex
    root = _df_repo()
    v = root / _DR_VAULT
    E = v / "Verification" / "E.md"
    (root / "governance" / "review-reports" / "code-done").mkdir(parents=True)
    (root / "governance" / "review-reports" / "code-done" / "r1.md").write_text("x\n", encoding="utf-8")
    E.write_text("---\ntype: verification\nstatus: pass\nvalid_under:\n  - 本工作樹(未提交、未過代碼審);全套測試\n"
                 "  - 另一項 還沒提交 的前提\n  - 釘在提交 abc 的乾淨工作樹\nplan_refs:\n  - \"[[Projects/Done_計劃]]\"\n---\n# E\n",
                 encoding="utf-8")
    _df_commit(root, "c4 cases")
    first = _nh_git(root, "log", "--diff-filter=A", "--format=%H", "--", f"{_DR_VAULT}/Verification/E.md").stdout.split()[-1]
    fs = _df_find(v, "c4", "Verification/E.md")
    check("①前置:E 的 c4 指到第 5 行", [f["line"] for f in fs] == [5], str(fs))
    raw = E.read_bytes()
    rc, out = _df_fix(v, "Verification/E", "5", "--kind", "c4")
    tpl = f"提交 {first[:12]};代碼審見 <卷證>"
    cmd = [ln.strip() for ln in out.splitlines() if ln.strip().startswith("lumos set ")]
    check("②列第一次提交、卷證目錄(標來源)、範本(卷證放佔位字),回 0、不寫檔不寫帳", rc == 0 and first[:12] in out
          and "governance/review-reports/code-done(兩者)" in out and tpl in out and E.read_bytes() == raw and not _df_rows(root), out)
    check("②列出各項、標出要改的兩項", out.count("← 要改的這項") == 2 and "釘在提交 abc 的乾淨工作樹" in out, out)
    check("②預填的 lumos set 指令:要改的兩項放佔位字、其他照抄", cmd and _shlex.split(cmd[0]) == [
        "lumos", "set", "Verification/E", "valid_under", "<整項新內容>", "<整項新內容>", "釘在提交 abc 的乾淨工作樹"], str(cmd))
    rc, out = _df_fix(v, "Verification/E", "5", "--kind", "c4", "--old", "未提交", "--new", "x")
    check("②不收 --old/--new", rc == 2 and E.read_bytes() == raw, out)
    E.write_text(E.read_text(encoding="utf-8") + "未提交的一行\n", encoding="utf-8")
    rc, out = _df_fix(v, "Verification/E", "5", "--kind", "c4")
    check("③筆記有未提交改動也照列(只看不寫,不做乾淨檢查)", rc == 0 and "只列出、不寫檔" in out, out)
    E.write_bytes(raw)
    a = _shlex.split(cmd[0])
    r = run(v, *a[1:])
    check("④原封不動照貼:set 擋下佔位字、沒動檔", r.returncode == 2 and "<整項新內容>" in r.stderr and E.read_bytes() == raw,
          r.stdout + r.stderr)
    filled = tpl.replace("<卷證>", "governance/review-reports/code-done") + ";全套測試"
    r = run(v, "set", "Verification/E", "valid_under", filled, "已在 main 的前提", "釘在提交 abc 的乾淨工作樹")
    check("⑤填好整句照貼:改好、c4 消失", r.returncode == 0 and not _df_find(v, "c4", "Verification/E.md")
          and filled in E.read_text(encoding="utf-8"), r.stdout + r.stderr)


# ═══ 漂移修法補強(Projects/漂移修法補強_計劃):c4 卷證目錄兩種來源、set 擋範本佔位字、c1/settle 訊息、c3 理由、刪除守衛跳過工具自裝檔 ═══


def t_drift_c4_reports_from_first_commit():
    """[S1] c4 證據頁列卷證目錄:這篇第一次被提交的那個提交加進來(含改名進來)的 governance/review-reports/<目錄>,
    跟計劃名比對到的都列出、標來源(兩者/同提交/計劃名),排序兩者 → code- 開頭 → 其他、同級照字母;只列現在還在的目錄;
    同提交超過 3 個時先印「可能含別的計劃的卷證」;中文目錄名照原樣;範本句的卷證一律是 <卷證>;git 查不到時寫明。

    翻紅釘:--diff-filter=AR 改成 A → ②moved-in 紅;拿掉「只留還存在的」→ ③gone 紅;範本改回自動填目錄 → ④紅;
    排序改成只照字母 → ②順序紅;查不到時不寫明 → ⑤紅。
    """
    print("t_drift_c4_reports_from_first_commit")
    root = _df_repo()
    v = root / _DR_VAULT
    RR = "governance/review-reports"
    _nh_file(root, f"{RR}/done-old-plan/r1.md", "舊的\n")                  # 早一個提交就在:只有計劃名對得上
    _nh_file(root, "tmp/moved.md", "要改名進卷證目錄的內容\n")
    _df_commit(root, "earlier")
    E = v / "Verification" / "E.md"
    E.write_text("---\ntype: verification\nstatus: pass\nvalid_under:\n  - 本工作樹(未提交);全套測試\nplan_refs:\n"
                 "  - \"[[Projects/Done_計劃]]\"\n---\n# E\n", encoding="utf-8")
    for d in ("code-done", "code-xyz", "zeta", "審查卷證甲", "gone", "aaa", "zz-done"):
        _nh_file(root, f"{RR}/{d}/r1.md", f"{d} 的報告\n")
    (root / RR / "moved-in").mkdir(parents=True)
    _nh_git(root, "mv", "tmp/moved.md", f"{RR}/moved-in/r1.md")
    _df_commit(root, "feature with reports")
    first = _nh_git(root, "log", "--diff-filter=A", "--format=%H", "--", f"{_DR_VAULT}/Verification/E.md").stdout.split()[-1]
    shown = _nh_git(root, "-c", "core.quotePath=false", "show", "--name-status", "--format=", first).stdout
    check("①前置:E 第一次提交就是加卷證那一個;moved-in 是改名進來(R)、中文目錄同提交加進來",
          f"{RR}/審查卷證甲/r1.md" in shown and any(ln.startswith("R") and f"{RR}/moved-in/r1.md" in ln for ln in shown.splitlines())
          and [f["line"] for f in _df_find(v, "c4", "Verification/E.md")] == [5], shown)
    import shutil as _sh
    _sh.rmtree(root / RR / "gone")          # 同一個提交加進來、後來刪掉的目錄不列
    rc, out = _df_fix(v, "Verification/E", "5", "--kind", "c4")
    rows = [ln.strip() for ln in out.splitlines() if ln.strip().startswith(f"{RR}/")]
    want = [f"{RR}/code-done(兩者)", f"{RR}/zz-done(兩者)", f"{RR}/code-xyz(同提交)", f"{RR}/aaa(同提交)",
            f"{RR}/done-old-plan(計劃名)", f"{RR}/moved-in(同提交)", f"{RR}/zeta(同提交)", f"{RR}/審查卷證甲(同提交)"]
    check("②兩種來源都列、標來源、排序兩者 → code- → 其他(同級照字母),改名進來的也算,中文目錄照原樣", rc == 0 and rows == want,
          out)
    check("③已經刪掉的目錄不列", "gone" not in out, out)
    check("④範本句的卷證一律是 <卷證>(不自動填),提交照填", f"③範本句:提交 {first[:12]};代碼審見 <卷證>" in out, out)
    check("④同提交超過 3 個:先印可能含別的計劃的卷證", "可能含別的計劃的卷證(整批匯入或壓成一個的提交)" in out
          and out.index("可能含別的計劃的卷證") < out.index(want[0]), out)
    check("④最後提醒先提交再跑別的 drift fix", "用 lumos set 改完先提交" in out.splitlines()[-1], out)
    # ⑤git 查不到(這篇還沒提交):寫明查不到,計劃名那一份照列,範本的提交也放佔位字
    E2 = v / "Verification" / "E2.md"
    E2.write_text(E.read_text(encoding="utf-8"), encoding="utf-8")
    check("⑤前置:E2 還沒提交、也是 c4", "E2.md" in _nh_git(root, "status", "--porcelain", "-uall").stdout
          and [f["line"] for f in _df_find(v, "c4", "Verification/E2.md")] == [5], "")
    rc, out = _df_fix(v, "Verification/E2", "5", "--kind", "c4")
    rows = [ln.strip() for ln in out.splitlines() if ln.strip().startswith(f"{RR}/")]
    check("⑤git 查不到:寫明「同提交:查不到」,計劃名的照列,範本是 <sha> 與 <卷證>", rc == 0
          and "同提交:查不到(git 失敗或沒有)" in out
          and rows == [f"{RR}/code-done(計劃名)", f"{RR}/done-old-plan(計劃名)", f"{RR}/zz-done(計劃名)"]
          and "③範本句:提交 <sha>;代碼審見 <卷證>" in out, out)


def t_drift_c4_code_review_r1():
    """[S1] 代碼審 r1(2026-09-30)折入:
    - 同提交清單照目錄去重(一個卷證目錄通常有好幾支檔);剛好 3 個不印「可能含別的計劃的卷證」,超過才印(正確性 F1、spec 對照 F3)。
    - 「code- 開頭排在其他前面」對計劃名來源也適用(spec 對照 F3)。
    - ★NFC 只當比對鍵,印的是原名★:NFD 寫法的目錄照原樣印(外家否決 F2、正確性 F2、邊界 F2);第二輪起印的一律是磁碟上現存的名字
      (t_drift_c4_code_review_r2)。
    - 證據頁範本的佔位字(_SET_COND_SLOTS 後兩個)跟 --reason 那側的 _DRIFT_PLACEHOLDER_RE 認得的一致(架構對齊 F1)。
    - drift fix 的一行說明寫現況:c3 可帶 --reason、c4 只列證據不寫檔(合約圖譜 F1)。

    翻紅釘:拿掉去重 → ②紅;門檻 > 3 改 >= 3 或 > 0 → ②紅;code- 只算同提交來源 → ③紅;印 NFC 名 → ④紅;
    同提交改回印 git 裡的名字 → ⑤紅;_DRIFT_PLACEHOLDER_RE 少認一個 → ⑥紅;說明改回舊句 → ⑦紅。
    """
    print("t_drift_c4_code_review_r1")
    import os as _os, unicodedata as _ud
    root = _df_repo()
    v = root / _DR_VAULT
    RR = "governance/review-reports"
    nfd = "done-Café"
    _nh_file(root, f"{RR}/code-old-done/r1.md", "舊的\n")      # 早一個提交:只有計劃名對得上、code- 開頭
    _nh_file(root, f"{RR}/{nfd}/r1.md", "舊的\n")              # 早一個提交:只有計劃名對得上、NFD 寫法
    _nh_file(root, f"{RR}/zz-other/r1.md", "無關\n")
    _df_commit(root, "earlier")
    E = v / "Verification" / "E.md"
    E.write_text("---\ntype: verification\nstatus: pass\nvalid_under:\n  - 本工作樹(未提交);全套測試\nplan_refs:\n"
                 "  - \"[[Projects/Done_計劃]]\"\n---\n# E\n", encoding="utf-8")
    for d in ("aaa", "bbb", "ccc"):
        for f in ("r1.md", "r2.md", "snapshot.patch"):
            _nh_file(root, f"{RR}/{d}/{f}", f"{d} {f}\n")
    _df_commit(root, "feature with reports")
    first = _nh_git(root, "log", "--diff-filter=A", "--format=%H", "--", f"{_DR_VAULT}/Verification/E.md").stdout.split()[-1]
    shown = _nh_git(root, "show", "--name-only", "--format=", first).stdout
    check("①前置:E 第一次提交加了 3 個卷證目錄、每個 3 支檔(9 支);NFD 目錄在磁碟上照 NFD 存著",
          sum(1 for ln in shown.splitlines() if ln.startswith(f"{RR}/")) == 9
          and nfd in _os.listdir(root / RR) and not _ud.is_normalized("NFC", nfd), shown)
    rc, out = _df_fix(v, "Verification/E", "5", "--kind", "c4")
    rows = [ln.strip() for ln in out.splitlines() if ln.strip().startswith(f"{RR}/")]
    check("②同提交照目錄去重、剛好 3 個不印「可能含別的計劃的卷證」", rc == 0 and "可能含別的計劃的卷證" not in out
          and sum(1 for r in rows if r.endswith("(同提交)")) == 3, out)
    want = [f"{RR}/code-old-done(計劃名)", f"{RR}/aaa(同提交)", f"{RR}/bbb(同提交)", f"{RR}/ccc(同提交)", f"{RR}/{nfd}(計劃名)"]
    check("③code- 開頭對計劃名來源也排在其他前面", rows == want, "\n".join(map(ascii, rows)))
    check("④NFD 寫法的目錄照原名印(不換成 NFC)", f"{RR}/{nfd}(計劃名)" in rows
          and f"{RR}/{_ud.normalize('NFC', nfd)}(計劃名)" not in rows, "\n".join(map(ascii, rows)))
    m = _load_lumos_inproc()
    a, b = "code-Café", "code-Café"
    fake = "".join(f"{RR}/{x}/{f}\0" for x, f in ((a, "r1.md"), (b, "r1.md"), (b, "r2.md"), ("gone", "r1.md"))).encode()
    orig = m._nodehome_git
    m._nodehome_git = lambda _root, *_a: fake
    try:
        got = m._drift_c4_same_commit(str(root), "abc123", {b})
    finally:
        m._nodehome_git = orig
    check("⑤同提交:git 回兩種 NFC 等價的名字、磁碟上只有一個 → 只列磁碟上那一個(代碼審第二輪改裁,見 t_drift_c4_code_review_r2);不在的不列",
          got == [b], ascii(got))
    check("⑥證據頁範本的佔位字(<卷證>、<sha>)--reason 那側也認得", all(m._drift_placeholder_err(s, "x")
                                                                    for s in m._SET_COND_SLOTS[1:]), str(m._SET_COND_SLOTS))
    h = m.HELP_WHEN["drift fix"]
    check("⑦drift fix 的一行說明是現況:c3 可帶 --reason、c4 只列證據不寫檔", "--reason" in h and "c4 只列證據" in h
          and "不寫檔" in h and "換掉還沒提交的前提" not in h, h)


def t_drift_c4_code_review_r2():
    """[S1] 代碼審第二輪折入:c4 證據頁印的一律是現在真的存在的那個目錄名(磁碟上的實際名字);git 裡的名字只拿 NFC 鍵
    去對應現存目錄。一個現存目錄一行,兩種來源都有就標「兩者」;NFC 鍵對到多個現存目錄才每個都列(正確性 F2、外家否決 F3、
    邊界 F1)。目錄名裡的 Unicode 格式字元(方向控制、零寬)換成看得見的 \\uXXXX(資安 F3,只在這一處)。

    翻紅釘:同提交印 git 裡的名字 → ②⑤紅;兩種來源照原名對、不照現存目錄合併 → ②紅(macOS)、⑤紅;
    格式字元不換 → ③紅;NFC 鍵只取一個現存目錄 → ⑥紅。
    """
    print("t_drift_c4_code_review_r2")
    import os as _os, unicodedata as _ud
    root = _df_repo()
    v = root / _DR_VAULT
    RR = "governance/review-reports"
    nfd = "done-Café"
    cf = "done-\u202egnp​x"
    E = v / "Verification" / "E.md"
    E.write_text("---\ntype: verification\nstatus: pass\nvalid_under:\n  - 本工作樹(未提交);全套測試\nplan_refs:\n"
                 "  - \"[[Projects/Done_計劃]]\"\n---\n# E\n", encoding="utf-8")
    for d in (nfd, cf, "zzz"):
        _nh_file(root, f"{RR}/{d}/r1.md", "報告\n")
    _df_commit(root, "feature with reports")
    first = _nh_git(root, "log", "--diff-filter=A", "--format=%H", "--", f"{_DR_VAULT}/Verification/E.md").stdout.split()[-1]
    check("①前置:NFD 目錄與含格式字元的目錄在磁碟上照原樣存著、跟 E 同一個提交加進來", nfd in _os.listdir(root / RR)
          and cf in _os.listdir(root / RR) and not _ud.is_normalized("NFC", nfd)
          and _nh_git(root, "show", "--name-only", "--format=", first).stdout.count(f"{RR}/") >= 3, "")
    rc, out = _df_fix(v, "Verification/E", "5", "--kind", "c4")
    rows = [ln.strip() for ln in out.splitlines() if ln.strip().startswith(f"{RR}/")]
    names = [r[len(RR) + 1:r.rindex("(")] for r in rows]
    shown_cf = "done-\\u202egnp\\u200bx"
    check("②一個現存目錄一行:NFD 目錄兩種來源都有 → 一行「兩者」,印磁碟上的名字;每一條印出的路徑都精確存在(格式字元那條除外)",
          rc == 0 and rows.count(f"{RR}/{nfd}(兩者)") == 1 and len(rows) == 3
          and all(n in _os.listdir(root / RR) for n in names if n != shown_cf), "\n".join(map(ascii, rows)))
    check("③目錄名裡的方向控制、零寬字元換成看得見的 \\uXXXX,原字元不進終端", f"{RR}/{shown_cf}(兩者)" in rows
          and "\u202e" not in out and "​" not in out, "\n".join(map(ascii, rows)))
    m = _load_lumos_inproc()
    a, b = "code-Café", "code-Café"
    orig = m._nodehome_git
    try:
        m._nodehome_git = lambda _root, *_a: "".join(f"{RR}/{x}/{f}\0" for x, f in
                                                     ((a, "r1.md"), (b, "r1.md"), (b, "r2.md"), ("gone", "r1.md"))).encode()
        got = m._drift_c4_same_commit(str(root), "abc123", {b})
        m._nodehome_git = lambda _root, *_a: f"{RR}/{a}/r1.md\0".encode()
        got2 = m._drift_c4_same_commit(str(root), "abc123", {a, b, "other"})
    finally:
        m._nodehome_git = orig
    check("⑤git 裡是 NFC、磁碟上只有 NFD:列的是磁碟上那一個、只列一次;不在的不列", got == [b], ascii(got))
    check("⑥NFC 鍵對到兩個現存目錄(分正規化的檔案系統):兩個都列", sorted(got2) == sorted([a, b]), ascii(got2))


def t_drift_fix_c1_missing_tail_once():
    """[S3] 代碼審 r1(spec 對照 F2)折入:c1 一次找不到好幾種預告句時,名稱用「、」接,說明尾巴只印一次;
    settle 照舊逐句提醒(兩處仍走同一支 _guard_settle_missing_say)。

    翻紅釘:c1 改回每個名稱各接一整句 → ②紅;合併句的字樣跟單句不同 → ①紅。
    """
    print("t_drift_fix_c1_missing_tail_once")
    m = _load_lumos_inproc()
    tail = "——可能已經是轉正後的說法(不用改),或被手改過(看一下)"
    one = m._guard_settle_missing_say("X.md", ["test", "why"], say=False, one=True)
    check("①合併成一句:名稱照 _GUARD_PROSE_NAMES 用「、」接、尾巴一次;只缺一種時跟 settle 那句一字不差",
          one == [f"找不到摘要的 TEST 預告句、摘要的 WHY 預告句{tail}"]
          and m._guard_settle_missing_say("X.md", ["test"], say=False, one=True)
          == m._guard_settle_missing_say("X.md", ["test"], say=False)
          and m._guard_settle_missing_say("X.md", [], say=False, one=True) == [], str(one))
    root = _df_repo()
    v = root / _DR_VAULT
    V = v / "Verification"
    (V / "C.md").write_text(_dr_guard_text("pass", claim="大額退費要人工核可")
                            .replace("TEST:還沒有測試在守這條", "TEST:[2026-09-15] 預告已轉正,自己先改好的")
                            .replace("WHY:[2026-09-01]預告這條合約但還沒做:", "WHY:[2026-09-15]已轉正,原因是:"), encoding="utf-8")
    _df_commit(root, "cases", "2026-09-20")
    c1 = _df_find(v, "c1", "Verification/C.md")
    t = (V / "C.md").read_text(encoding="utf-8")
    check("②前置:C 是 c1、TEST 與 WHY 預告句都已經不在", c1 and "TEST:還沒有測試" not in t and "預告這條合約但還沒做" not in t, str(c1))
    rc, out = _df_fix(v, "Verification/C", str(min(f["line"] for f in c1)), "--kind", "c1", "--date", "2026-09-15")
    check("②c1:兩種都找不到時,結果訊息只接一次說明尾巴、兩個名稱都點到", rc == 0 and out.count(tail) == 1
          and "摘要的 TEST 預告句" in out and "摘要的 WHY 預告句" in out, out)


def t_set_conditions_blocks_placeholder_variants():
    """[S2] 代碼審 r1(邊界 F1)折入、第二輪改裁:lumos set 整欄改 valid_under/revalidate_when 時,佔位字的打錯變體也擋——
    只擋兩邊都有角括號的:全形角括號(＜卷證＞)、括號內多空白(< 卷證 >)、sha 大小寫(<SHA>)。少一邊角括號的
    (<卷證、卷證>20個、git-sha>)第二輪起不擋(外家否決 F2、正確性 F4、邊界 F4、資安 F2:正常內容被誤擋);
    佔位字後面還接別的字的(<卷證 目錄>、<sha 1>、<git-sha>)、一般角括號文字(Map<K,V>、<SHA-1>、List<sha256>)照收。

    翻紅釘:拿掉變體檢查 → ②紅;變體不要求閉括號 → ③紅;sha 不分大小寫拿掉 → ②<SHA> 紅;加回只剩閉括號那一支 → ③紅。
    """
    print("t_set_conditions_blocks_placeholder_variants")
    v = mkvault()
    write(v, "Verification/V.md", "type: verification\nstatus: pass\nvalid_under: 原本的前提\nrevalidate_when: 原本的回頭條件")
    p = v / "Verification" / "V.md"
    raw = p.read_bytes()
    bad = (("代碼審見 ＜卷證＞", "<卷證>"), ("代碼審見 < 卷證 >", "<卷證>"), ("代碼審見 <卷證＞", "<卷證>"),
           ("代碼審見 <\u3000卷證\u3000>", "<卷證>"), ("提交 <SHA>;代碼審見 x", "<sha>"), ("提交 <Sha >;x", "<sha>"),
           ("提交 ＜sha＞", "<sha>"), ("改成 ＜整項新內容>", "<整項新內容>"), ("改成 < 整項新內容 >", "<整項新內容>"))
    r0 = run(v, "set", "Verification/V", "valid_under", "好的一條")
    check("①前置:同一篇正常的值寫得進去(擋下不是因為別的原因)", r0.returncode == 0, r0.stdout + r0.stderr)
    write(v, "Verification/V.md", "type: verification\nstatus: pass\nvalid_under: 原本的前提\nrevalidate_when: 原本的回頭條件")
    raw = p.read_bytes()
    for key in ("valid_under", "revalidate_when"):
        for val, slot in bad:
            r = run(v, "set", "Verification/V", key, "好的一條", val)
            check(f"②{key} 值 {val!r}:佔位字的變體 → 回 2、點名是哪個佔位字、檔案不動", r.returncode == 2
                  and slot in r.stderr and "佔位字" in r.stderr and p.read_bytes() == raw, r.stdout + r.stderr)
            p.write_bytes(raw)   # 沒擋住時還原,免得一條紅牽連後面每一條
    ok = ("Map<K,V> 與 <src/lib> 照收;提交 <SHA-1> 與 List<sha256>、<shape>、<卷證目錄> 都不是佔位字;a < b 且 c > d;"
          "代碼審見 governance/review-reports/code-x 的卷證;sha 值 > 3;commitsha> 這種黏在英文字後面的;"
          "若卷證>20個就重驗;輸出 git-sha> 時重驗;提交 <git-sha> 之後;<卷證 目錄> 與 <sha 1>;a < sha;見 <卷證 那一段;<整項新內容")
    r = run(v, "set", "Verification/V", "valid_under", ok)
    check("③正文裡合法的角括號字樣照樣寫得進去", r.returncode == 0 and ok in p.read_text(encoding="utf-8"), r.stdout + r.stderr)


def t_drift_c4_lists_all_dirs():
    """[S1] 代碼審第三輪撤回第一輪加的「超過 20 個只列前 20 個 + 補充指令」:三輪長出四個新缺陷(指令少列加引號的目錄名、
    沒照現存名稱與格式字元處理、數量說法對不上、散檔那條測不到);長清單罕見,證據頁是人主動叫出來看的——回到全部列出。

    翻紅釘:加回上限 → ②紅;加回「另有 N 個」或補充指令 → ②紅。
    """
    print("t_drift_c4_lists_all_dirs")
    root = _df_repo()
    v = root / _DR_VAULT
    RR = "governance/review-reports"
    E = v / "Verification" / "E.md"
    E.write_text("---\ntype: verification\nstatus: pass\nvalid_under:\n  - 本工作樹(未提交);全套測試\nplan_refs:\n"
                 "  - \"[[Projects/Done_計劃]]\"\n---\n# E\n", encoding="utf-8")
    names = [f"bulk-{i:02d}" for i in range(23)]
    for d in names:
        _nh_file(root, f"{RR}/{d}/r1.md", f"{d}\n")
    _df_commit(root, "bulk import")
    check("①前置:E 第一次提交一起加了 23 個卷證目錄", len([d for d in (root / RR).iterdir() if d.is_dir()]) == 23
          and [f["line"] for f in _df_find(v, "c4", "Verification/E.md")] == [5], "")
    rc, out = _df_fix(v, "Verification/E", "5", "--kind", "c4")
    rows = [ln.strip() for ln in out.splitlines() if ln.strip().startswith(f"{RR}/")]
    check("②23 個全部列出(照原本的排序)、沒有「另有 N 個」也沒有補充指令", rc == 0
          and rows == [f"{RR}/{d}(同提交)" for d in names] and "另有" not in out and "git --literal-pathspecs" not in out, out)


def t_drift_c4_code_review_r3():
    """[S1] 代碼審第三輪折入:
    - git 裡的目錄名對現存目錄的比對鍵是 NFC 再 casefold:不分大小寫的檔案系統上磁碟名只差大小寫也對得上,印磁碟上的名字;
      鍵對到好幾個現存目錄(分大小寫的檔案系統)就都列(外家否決 F1、邊界 F2)。
    - 補分支測試(spec 對照 F4):有提交但 git 讀不到 → 回 None、證據頁印「同提交:查不到(git 失敗或沒有)」;
      git 成功但那個提交沒加卷證目錄 → 回空清單、不印那句。

    翻紅釘:比對鍵拿掉 casefold → ①②紅;git 失敗改回空清單 → ③紅;空清單也印查不到 → ④紅。
    """
    print("t_drift_c4_code_review_r3")
    import io, contextlib
    m = _load_lumos_inproc()
    RR = "governance/review-reports"
    orig = m._nodehome_git
    try:
        m._nodehome_git = lambda _root, *_a: f"{RR}/Code-Review/r1.md\0".encode()
        got = m._drift_c4_same_commit(".", "abc123", {"code-review", "other"})
        m._nodehome_git = lambda _root, *_a: f"{RR}/CODE-FOO/r1.md\0".encode()
        got2 = m._drift_c4_same_commit(".", "abc123", {"Code-Foo", "code-foo", "bar"})
        m._nodehome_git = lambda _root, *_a: None
        got3 = m._drift_c4_same_commit(".", "abc123", {"code-review"})
        m._nodehome_git = lambda _root, *_a: b"src/x.py\0"
        got4 = m._drift_c4_same_commit(".", "abc123", {"code-review"})
    finally:
        m._nodehome_git = orig
    check("①git 裡是 Code-Review、磁碟上是 code-review:對得上,印磁碟上的名字", got == ["code-review"], str(got))
    check("②鍵對到兩個現存目錄(分大小寫的檔案系統):兩個都列", sorted(got2) == ["Code-Foo", "code-foo"], str(got2))
    outs = []
    for same in (got3, got4):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            m._drift_c4_print_dirs({"reports": [], "same": same})
        outs.append(buf.getvalue())
    check("③有提交但 git 讀不到:回 None、證據頁寫「同提交:查不到(git 失敗或沒有)」", got3 is None
          and "同提交:查不到(git 失敗或沒有)" in outs[0], str(got3) + outs[0])
    check("④git 成功但那個提交沒加卷證目錄:回空清單、不印「同提交:查不到」", got4 == [] and "同提交:查不到" not in outs[1],
          str(got4) + outs[1])


def t_set_conditions_blocks_drift_placeholders():
    """[S2] lumos set 整欄改 valid_under/revalidate_when,值裡有 <整項新內容>、<卷證> 或 <sha> 任一個 → 擋下、點名是哪一個、
    檔案不動;其他輸入(空值、多行、合法的角括號字樣)的行為與訊息跟改前一樣。

    翻紅釘:_SET_COND_SLOTS 改回只有 <整項新內容> → ②<卷證>、<sha> 紅;訊息不點名 → ②紅;<整項新內容> 的訊息改了 → ③紅。
    """
    print("t_set_conditions_blocks_drift_placeholders")
    v = mkvault()
    write(v, "Verification/V.md", "type: verification\nstatus: pass\nvalid_under: 原本的前提\nrevalidate_when: 原本的回頭條件")
    p = v / "Verification" / "V.md"
    raw = p.read_bytes()
    m = _load_lumos_inproc()
    check("①前置:三個佔位字都在同一份常數、預填指令用的是第一個", tuple(m._SET_COND_SLOTS) == ("<整項新內容>", "<卷證>", "<sha>")
          and m._SET_COND_SLOT == "<整項新內容>", str(getattr(m, "_SET_COND_SLOTS", None)))
    for key in ("valid_under", "revalidate_when"):
        for slot in ("<整項新內容>", "<卷證>", "<sha>"):
            r = run(v, "set", "Verification/V", key, "好的一條", f"提交 abc;代碼審見 {slot}")
            check(f"②{key} 值裡留著 {slot}:回 2、點名、檔案不動", r.returncode == 2 and f"還留著 {slot}(" in r.stderr
                  and p.read_bytes() == raw, r.stdout + r.stderr)
    r = run(v, "set", "Verification/V", "valid_under", "<整項新內容>")
    check("③<整項新內容> 的訊息跟改前一字不差", r.returncode == 2 and r.stderr.strip()
          == "擋下:值裡還留著 <整項新內容>(drift fix 證據頁的佔位字)——換成那一項改寫後的整句,檔案沒動", r.stderr)
    r = run(v, "set", "Verification/V", "valid_under", "提交 <sha>;代碼審見 <卷證>")
    check("③兩個一起留著:兩個都點名", r.returncode == 2 and "還留著 <卷證>、<sha>(" in r.stderr and p.read_bytes() == raw, r.stderr)
    r = run(v, "set", "Verification/V", "valid_under", "")
    check("④空值:照舊擋、訊息不變", r.returncode == 2 and "的每一條都不能是空的" in r.stderr and p.read_bytes() == raw, r.stderr)
    r = run(v, "set", "Verification/V", "valid_under", "第一行\n第二行")
    check("④多行:照舊擋、訊息不變", r.returncode == 2 and "一條條件只能一行" in r.stderr and p.read_bytes() == raw, r.stderr)
    r = run(v, "set", "Verification/V", "valid_under", "Map<K,V> 與 <src/lib> 照收;提交 <SHA-1> 大寫不是佔位字")
    check("⑤合法的角括號字樣照收", r.returncode == 0 and "Map<K,V> 與 <src/lib>" in p.read_text(encoding="utf-8"),
          r.stdout + r.stderr)


def t_drift_fix_c1_missing_message():
    """[S3] c1 與 guard settle 找不到某種預告句時,訊息講明「可能已經是轉正後的說法(不用改),或被手改過」;
    兩處走同一支 _guard_settle_missing_say、字樣相同、名稱不疊字。

    翻紅釘:c1 改回自己的「找不到…,沒改」→ ③紅;settle 改回舊提醒 → ②紅;字樣裡再疊一次「預告句」→ ①紅。
    """
    print("t_drift_fix_c1_missing_message")
    m = _load_lumos_inproc()
    tail = "——可能已經是轉正後的說法(不用改),或被手改過(看一下)"
    say = m._guard_settle_missing_say("X.md", list(m._GUARD_PROSE_NAMES), say=False)
    check("①每一種名稱:找不到<名稱>+同一句說明,名稱照 _GUARD_PROSE_NAMES、不疊字",
          say == [f"找不到{n}{tail}" for n in m._GUARD_PROSE_NAMES.values()]
          and not any("預告句預告句" in x or "預告句」預告句" in x for x in say), str(say))
    want = f"找不到摘要的 TEST 預告句{tail}"
    # ② settle:pending 轉正時 TEST 句被改過
    root = _df_repo()
    v = root / _DR_VAULT
    V = v / "Verification"
    (V / "S.md").write_text(_dr_guard_text("pending", claim="合約乙").replace(
        "TEST:還沒有測試在守這條", "TEST:[2026-09-15] 預告已轉正,自己先改好的"), encoding="utf-8")
    # ③ c1:已 pass、TEST 句早就是轉正後的說法,其他三句還在
    (V / "C.md").write_text(_dr_guard_text("pass", claim="大額退費要人工核可").replace(
        "TEST:還沒有測試在守這條", "TEST:[2026-09-15] 預告已轉正,自己先改好的"), encoding="utf-8")
    _df_commit(root, "cases", "2026-09-20")
    c1 = _df_find(v, "c1", "Verification/C.md")
    check("②③前置:S 沒有 TEST 預告句、C 是 c1", "TEST:還沒有測試" not in (V / "S.md").read_text(encoding="utf-8") and c1, str(c1))
    r = run(v, "guard", "settle", "Verification/S", "--test", "t_b")
    check("②settle:提醒用同一句", r.returncode == 0 and f"提醒:Verification/S.md 裡{want}" in r.stdout, r.stdout + r.stderr)
    rc, out = _df_fix(v, "Verification/C", str(min(f["line"] for f in c1)), "--kind", "c1", "--date", "2026-09-15")
    check("③c1:結果訊息接同一句(不再是「找不到…,沒改」)", rc == 0 and f";{want}" in out and "沒改" not in out, out)


def t_drift_fix_c3_reason():
    """[S4] drift fix --kind c3 帶 --reason:補的那一行最後接「;理由:<去頭尾空白的理由>」,三種寫法(pass+--by、其他+--by、
    沒 --by)都一樣;沒給照舊。理由的長度、單行、佔位字規則跟 c2 相同;改法提示帶 [--reason "…"]。

    翻紅釘:_DRIFT_FIX_ALLOWED["c3"] 拿掉 reason → ②紅(不收 --reason);理由長度上限拿掉 → ③超過 200 字紅;_drift_fix_c3_args 拿掉佔位字檢查 → ③佔位字紅;
    理由不去空白 → ②紅;只在其中一種寫法接 → ②另兩種紅。
    """
    print("t_drift_fix_c3_reason")
    import datetime
    today = datetime.date.today().isoformat()
    root = _df_repo()
    v = root / _DR_VAULT
    V = v / "Verification"
    ref = 'plan_refs:\n  - "[[Projects/Done_計劃]]"\ntags:\n  - type/verification\n  - status/pending'
    for n in ("A", "B", "C", "D"):
        write(v, f"Verification/{n}.md", "type: verification\nstatus: pending\n" + ref, body=f"# {n}\n內容\n")
    _df_commit(root, "c3 reason cases")
    check("①前置:四篇第 3 行都是 c3", all([f["line"] for f in _df_find(v, "c3", f"Verification/{n}.md")] == [3]
                                       for n in "ABCD"), "")
    raw = (V / "A.md").read_bytes()
    for bad, why in (("abc", "4 到 200"), ("第一行\n第二行", "4 到 200"), ("<為什麼算解決,附提交或測試>", "佔位字"),
                     ("見 <卷證> 那份", "佔位字"), ("長" * 201, "4 到 200")):
        rc, out = _df_fix(v, "Verification/A", "3", "--kind", "c3", "--status", "pass", "--reason", bad)
        check(f"③理由 {bad!r} 不合規:回 2({why})、不寫", rc == 2 and why in out and (V / "A.md").read_bytes() == raw, out)
    cases = (("A", ["--status", "pass", "--by", "Done_計劃"], "pass", ",由 [[Projects/Done_計劃]] 解決"),
             ("B", ["--status", "stale", "--by", "Systems/Pay"], "stale", ",參考 [[Systems/Pay]]"),
             ("C", ["--status", "abandoned"], "abandoned", ""))
    for n, args, st, mid in cases:
        rc, out = _df_fix(v, f"Verification/{n}", "3", "--kind", "c3", *args, "--reason", "  主線上已驗過,見 [[不存在的筆記]]  ")
        t = (V / f"{n}.md").read_text(encoding="utf-8")
        check(f"②{n}({st}):行尾接「;理由:<去空白的理由>」、理由裡的連結不驗", rc == 0
              and t.endswith(f"{today} 狀態改為 {st}(存量漂移 c3){mid};理由:主線上已驗過,見 [[不存在的筆記]]\n"), out + repr(t[-160:]))
    rc, out = _df_fix(v, "Verification/D", "3", "--kind", "c3", "--status", "superseded")
    check("④沒給理由照舊", rc == 0 and (V / "D.md").read_text(encoding="utf-8").endswith(
        f"{today} 狀態改為 superseded(存量漂移 c3)\n"), out)
    m = _load_lumos_inproc()
    check("⑤改法提示帶 [--reason \"…\"]", m._drift_fix_hint("c3", "Verification/V.md", 3)[0].endswith('[--reason "…"]'),
          m._drift_fix_hint("c3", "Verification/V.md", 3)[0])


def t_delguard_scans_vendored_files_in_consumer():
    """漂移修法補強 第 5 節已撤(代碼審第三輪,同一類第三次整類拿掉):刪除守衛不再跳過任何工具自裝檔——消費專案提交時
    scripts/lumos 刪掉的名稱照抽,治理事件 note 不帶 vendored-skip=。原因與可能的正確判法見
    Issues/刪除守衛在消費專案把工具更新刪掉的名稱當成專案的。

    翻紅釘:cmd_delguard_check 又傳跳過集合(不管哪一種判法)→ ②紅;note 又帶 vendored-skip= → ③紅。
    """
    print("t_delguard_scans_vendored_files_in_consumer")
    import subprocess as _sp, tempfile as _tf, json as _j
    m = _load_lumos_inproc()
    root = Path(_tf.mkdtemp(prefix="gctl-dgvend-"))
    (root / "docs" / "x-knowledge" / "Systems").mkdir(parents=True)
    (root / "docs" / "x-knowledge" / "Systems" / "a.md").write_text("---\nname: a\n---\n# a\n呼叫 zzVendoredOnlyFn。\n",
                                                                   encoding="utf-8")
    body = "def zzVendoredOnlyFn():\n    return 1\n"
    _nh_file(root, "scripts/lumos", body)
    _nh_file(root, ".lumos/vendored.json", _j.dumps({"version": 1, "files": {"scripts/lumos": m._vendored_digest(body.encode())}}))
    _nh_git(root, "init", "-q")
    _nh_git(root, "add", "-A")
    _nh_git(root, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "i")
    _nh_file(root, "scripts/lumos", "x = 1\n")                   # 像 lumos update:工具檔與安裝清單一起換成新版
    _nh_file(root, ".lumos/vendored.json", _j.dumps({"version": 1, "files": {"scripts/lumos": m._vendored_digest(b"x = 1\n")}}))
    _nh_git(root, "add", "-A")
    diff = _nh_git(root, "diff", "--cached").stdout
    check("①前置:消費專案(不是工具鏈本身)、這次提交從原封不動的 scripts/lumos 刪掉 zzVendoredOnlyFn",
          "-def zzVendoredOnlyFn" in diff and not m._is_toolchain_repo(str(root)) and "scripts/lumos" in m._VENDORED_ALL, diff[:300])
    r = _sp.run([sys.executable, GRAPHCTL, "delguard", "--staged", "--json"], cwd=str(root), capture_output=True, text=True,
                timeout=120)
    try:
        out = _j.loads(r.stdout.strip().splitlines()[-1])
    except Exception:
        out = {}
    toks = {t for h in out.get("hits", []) for t in h["tokens"]}
    check("②工具檔刪掉的名稱照抽(不跳過工具自裝檔)", "zzVendoredOnlyFn" in toks, r.stdout + r.stderr)
    rows = [x for x in _gov_events_all(root / "docs") if x.get("gate") == "delguard"]   # ok 寫本機帳
    check("③治理事件 note 不帶 vendored-skip=", rows and "vendored-skip" not in rows[-1].get("note", ""), str(rows))


def t_doctor_revisit_marks_closed_issues():
    """[S6] doctor E5 列出到期回頭條件時,來源是狀態為 Issue 結案值的 Issue,那一行標「這篇 Issue 已結案」,照樣列、照樣計數;
    其他類型、Issue 用了非結案值時不標;E5 與結案列出用同一支判定(_revisit_lines)。

    翻紅釘:拿掉 E5 的 _closed5 → ①紅;_closed5 不看類型 → ②計劃那行紅;改成看 QUERY_CLOSED_STATUSES 以外的字 → ②紅;
    E5 改回自己的逐行迴圈、不走 _revisit_lines → ③紅。
    """
    print("t_doctor_revisit_marks_closed_issues")
    import contextlib, io
    v = mkvault()
    (v / "Issues").mkdir()
    write(v, "Issues/已結案甲.md", "type: issue\nstatus: done", body="# 甲\nREVISIT:2020-01-01 最老的一條\n")
    write(v, "Issues/還開著乙.md", "type: issue\nstatus: open", body="# 乙\nREVISIT:2020-01-02 開著的\n")
    write(v, "Projects/收尾丙_計劃.md", "type: project\nstatus: done", body="# 丙\nREVISIT:2020-01-03 計劃留的撤除條件\n")
    write(v, "Issues/怪值丁.md", "type: issue\nstatus: fixed", body="# 丁\nREVISIT:2020-01-04 非結案值\n")
    r = run(v, "doctor", "--verbose")
    e5 = r.stdout.split("[E5]")[1].split("\n[")[0] if "[E5]" in r.stdout else ""
    row = lambda s: next((x for x in e5.split("\n") if s in x), "")
    check("①已結案的 Issue:那一行標「這篇 Issue 已結案」,照樣列", "(這篇 Issue 已結案)" in row("最老的一條"), e5)
    check("②開著的 Issue、已收尾的計劃、非結案值的 Issue 不標", row("開著的") and "已結案" not in row("開著的")
          and row("計劃留的撤除條件") and "已結案" not in row("計劃留的撤除條件")
          and row("非結案值") and "已結案" not in row("非結案值"), e5)
    check("②照樣計數(四件都算)", "4 件回訪到期" in r.stdout, e5)
    m = _load_lumos_inproc()
    seen = []
    orig = m._revisit_lines

    def spy(text):
        seen.append(text)
        return orig(text)
    m._revisit_lines = spy
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            m.run_doctor(m.Env(v), False, False)
        n_doc = len(seen)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            m._closing_revisits(m.Env(v), "Issues/已結案甲.md", "done")
    finally:
        m._revisit_lines = orig
    check("③E5 與結案列出用同一支判定(_revisit_lines)", n_doc >= 4 and len(seen) == n_doc + 1 and "最老的一條" in buf.getvalue(),
          f"{n_doc} {len(seen)} {buf.getvalue()}")


def _rvb_vault(src_body):
    v = mkvault()
    write(v, "Verification/X.md", "type: verification\nstatus: pass\nrevalidate_when: 產圖腳本改變時", body="# X\n")
    write(v, "Projects/P.md", "type: project\nstatus: doing", body="# P\n" + src_body + "\n")
    write(v, "Projects/Q.md", "type: project\nstatus: doing", body="# Q\n無關\n")
    return v


def t_set_revalidate_when_lists_backrefs():
    """[B5 S1] lumos set 改了某篇的 revalidate_when:列出連到它、同一句講到 revalidate_when 的句子
    (來源篇、行號、原句)與改完之後的事件清單;沒有這種句子不多印;不擋、不改別篇(rtb 第三次比對回傳第 10 項)。
    翻紅釘:拿掉 main 裡 set 之後的呼叫 → ①紅;印改之前的值 → ②紅。append/remove 本來就不收 revalidate_when(只能 set 整欄換)。"""
    print("t_set_revalidate_when_lists_backrefs")
    src = "Phase 12 頁面上主線時由 [[Verification/X]] 的 revalidate_when 觸發重驗。"
    v = _rvb_vault(src)
    before = (v / "Projects" / "P.md").read_text(encoding="utf-8")
    r = run(v, "set", "Verification/X", "revalidate_when", "字型改變時")
    lines = before.split("\n")
    no = next(i + 1 for i, ln in enumerate(lines) if "觸發重驗" in ln)
    check("①set 之後列出引用它的句子(來源篇與行號、原句)", r.returncode == 0 and f"Projects/P.md:{no}" in r.stdout and "觸發重驗" in r.stdout, r.stdout + r.stderr)
    check("②印出改完之後的事件清單", "字型改變時" in r.stdout and r.stdout.find("字型改變時") >= 0, r.stdout)
    check("①不改別篇", (v / "Projects" / "P.md").read_text(encoding="utf-8") == before, "")
    r = run(v, "set", "Verification/X", "revalidate_when", "README 文案改變時", "字型改變時")
    check("③整欄換成多個值也列,並印出多個事件", r.returncode == 0 and "Projects/P.md:" in r.stdout and "README 文案改變時" in r.stdout, r.stdout + r.stderr)
    # 代碼審 r1 正確性席 F1:同一行兩句都指向同一篇,兩句都要列(原本每行取到一句就停)
    v3 = _rvb_vault("甲 [[Verification/X]] 的 revalidate_when 第一;乙 [[Verification/X]] 的 revalidate_when 第二。")
    r = run(v3, "set", "Verification/X", "revalidate_when", "字型改變時")
    check("⑥同一行兩句指向同一篇:兩句都列", r.returncode == 0 and "第一" in r.stdout and "第二" in r.stdout and "有 2 句" in r.stdout, r.stdout)
    # 代碼審 r2 正確性席 F1:同一句裡兩組完整配對,這一句只列一次(r1 拿掉取到就停之後會列兩次、把句數灌水)
    v5 = _rvb_vault("[[Verification/X]] 的 revalidate_when 與 [[Verification/X]] 的 revalidate_when 同一句。")
    r = run(v5, "set", "Verification/X", "revalidate_when", "字型改變時")
    check("⑨同一句兩組配對:只列一次", r.returncode == 0 and r.stdout.count("Projects/P.md:") == 1 and "有 1 句" in r.stdout, r.stdout)
    # 代碼審 r1 架構對齊席 A1:同 _drift_print_backrefs 最多列 20 句,其餘說還有幾句
    v4 = _rvb_vault("\n".join(f"第{i}行由 [[Verification/X]] 的 revalidate_when 觸發。" for i in range(25)))
    r = run(v4, "set", "Verification/X", "revalidate_when", "字型改變時")
    check("⑦超過 20 句只列 20 句,其餘說還有 5 句", r.returncode == 0 and r.stdout.count("Projects/P.md:") == 20 and "還有 5 句" in r.stdout, r.stdout[-300:])
    # 代碼審 r1 架構對齊席 A2:列出出錯不改回傳碼,stderr 說寫入照樣完成(同 _drift_print_backrefs 的 fail-open)
    m = _load_lumos_inproc()
    import io as _io2
    from unittest.mock import patch as _patch2
    err = _io2.StringIO()
    with _patch2.object(m, "_revalidate_backref_lines", side_effect=ValueError("壞掉")), _patch2.object(m.sys, "stderr", err):
        raised = None
        try:
            m._print_revalidate_backrefs(None, "Verification/X.md")
        except Exception as e:     # noqa: BLE001 — 要的就是「不丟例外」
            raised = e
    check("⑧列出出錯不丟例外,stderr 說寫入照樣完成", raised is None and "寫入照樣完成" in err.getvalue(), repr(raised) + err.getvalue())
    v2 = _rvb_vault("沒有引用")
    r = run(v2, "set", "Verification/X", "revalidate_when", "字型改變時")
    check("⑤沒有引用句:不多印", r.returncode == 0 and "句連到這篇" not in r.stdout, r.stdout)


def t_set_revalidate_when_backrefs_excluded():
    """[B5 S2] 不列的情形:連結包在行內程式碼裡、整句在程式碼區裡、連到別篇、revalidate_when 跟連結隔著句尾、改的是別的欄位。
    每一格都在同一篇另放一句對照句(沒有排除情形),對照句要列——證明「不列」不是因為根本什麼都沒印。"""
    print("t_set_revalidate_when_backrefs_excluded")
    ctl = "\n對照:由 [[Verification/X]] 的 revalidate_when 觸發。"
    for desc, body in (("①連結在行內程式碼裡", "例如 `[[Verification/X]]` 的 revalidate_when 觸發。"),
                       ("②整句在程式碼區裡", "```\n由 [[Verification/X]] 的 revalidate_when 觸發\n```"),
                       ("③連到別篇", "由 [[Projects/Q]] 的 revalidate_when 觸發。"),
                       ("④隔著句尾", "見 [[Verification/X]]。另外 revalidate_when 要寫清楚。")):
        v = _rvb_vault(body + ctl)
        lines = (v / "Projects" / "P.md").read_text(encoding="utf-8").split("\n")
        bad = [i + 1 for i, ln in enumerate(lines) if "對照" not in ln and ("revalidate_when" in ln or "[[" in ln)]
        ok_no = next(i + 1 for i, ln in enumerate(lines) if "對照" in ln)
        r = run(v, "set", "Verification/X", "revalidate_when", "字型改變時")
        check(f"{desc}:不列,對照句照列", r.returncode == 0 and f"Projects/P.md:{ok_no}" in r.stdout
              and not any(f"Projects/P.md:{n} " in r.stdout or f"Projects/P.md:{n}\n" in r.stdout for n in bad), r.stdout)
    v = _rvb_vault("由 [[Verification/X]] 的 revalidate_when 觸發。")
    r = run(v, "set", "Verification/X", "status", "pass")
    check("⑤改的是別的欄位:不列", r.returncode == 0 and "Projects/P.md:" not in r.stdout, r.stdout)


def t_set_issue_closed_lists_revisits():
    """[S7] lumos set 或 drift fix --kind c2 --close 把 Issue 改成結案值:列出它全部的回頭條件行(程式碼區與行內程式碼裡的不算),
    不擋不改;行號用寫完之後的內容算。

    翻紅釘:拿掉 main 裡 set 之後的 _closing_revisits → ①紅;只列到期的 → ①未來那條紅;不剝程式碼區 → ②紅;
    不看類型 → ③紅;c2 --close 不呼叫 → ④紅;行號用改之前的內容算 → ④行號紅。
    """
    print("t_set_issue_closed_lists_revisits")
    v = mkvault()
    (v / "Issues").mkdir()
    body = ("# I\nREVISIT:2099-01-01 未來的\n- REVISIT:2020-01-01 過期的\n```\nREVISIT:2020-01-01 碼區裡的\n```\n"
            "`REVISIT:2020-01-01 行內程式碼`\nREVISIT:[when-file:src/x.py][by:2099-01-01] 條件式\n")
    write(v, "Issues/I.md", "type: issue\nstatus: open", body=body)
    write(v, "Projects/P.md", "type: project\nstatus: doing", body="# P\nREVISIT:2099-01-01 計劃的\n")
    raw = (v / "Issues" / "I.md").read_text(encoding="utf-8")
    r = run(v, "set", "Issues/I", "status", "doing")
    check("①前置:改成非結案值不列", r.returncode == 0 and "回頭條件" not in r.stdout, r.stdout)
    r = run(v, "set", "Issues/I", "status", "done")
    lines = (v / "Issues" / "I.md").read_text(encoding="utf-8").split("\n")
    want = [i + 1 for i, l in enumerate(lines) if ("未來的" in l or "過期的" in l or "條件式" in l)]
    check("①改成結案值:列出全部回頭條件(含未到期、條件式),行號對", r.returncode == 0 and "還留著 3 行回頭條件" in r.stdout
          and all(f"Issues/I.md:{n}" in r.stdout for n in want), r.stdout)
    check("②程式碼區與行內程式碼裡的不算", "碼區裡的" not in r.stdout and "行內程式碼" not in r.stdout, r.stdout)
    check("①不擋不改:除了 status 其他一字不動", (v / "Issues" / "I.md").read_text(encoding="utf-8")
          == raw.replace("status: open", "status: done"), "")
    r = run(v, "set", "Projects/P", "status", "done")
    check("③不是 Issue 不列", r.returncode == 0 and "還留著" not in r.stdout, r.stdout)
    root = _df_repo()
    dv = root / _DR_VAULT
    _nh_file(root, f"{_DR_VAULT}/Issues/C.md", "---\ntype: issue\nstatus: open\n---\n# C\n第一段 [[Projects/Done_計劃]]\n"
             "REVISIT:2099-01-01 結案後要改的\n")
    _df_commit(root, "c")
    rc, out = _df_fix(dv, "Issues/C", "3", "--kind", "c2", "--close", "--status", "done", "--reason", "修好了,提交 abc",
                      "--keep-revisits", "結案後還要回頭確認一次")
    cl = (dv / "Issues" / "C.md").read_text(encoding="utf-8").split("\n")
    n = next(i + 1 for i, l in enumerate(cl) if "結案後要改的" in l)
    check("④drift fix c2 --close 也列,行號是加了橫幅之後的", rc == 0 and f"Issues/C.md:{n}" in out and n == 10, out)


def _c6_ln(path, marker):
    """那篇裡第一個含 marker 的行號(1 起算);找不到回 0。"""
    for i, l in enumerate(path.read_text(encoding="utf-8").split("\n"), 1):
        if marker in l:
            return i
    return 0


def t_drift_c6_detects_pending_clause_to_settled_note():
    """[S1] 未收尾的筆記有一行在同一子句裡寫了待定詞、又連到已收尾的筆記 → c6(related 是那篇);
    被 。或 —— 隔開、已有「(已裁定:」、在程式碼圍欄裡、來源本身已收尾、只寫「待辦」、連到未收尾的 → 不列。

    翻紅釘:不切子句 → 乙丙紅;詞表收「待辦」→ 戊紅;不剝程式碼圍欄 → 庚紅;不看來源狀態 → Old 紅;
    剝行內程式碼 → 辛([todo] 在行內程式碼裡)紅;不看 summary → 摘要那行紅;切點漏全形分號 → 子紅(代碼審 r1 正確性席);
    單行 summary 略過 → ④紅;doctor 漂移段不列 c6 → ⑤紅;全形引號裡只是在提這個詞也算 → 丑紅(上線自用時抓到的誤報)。
    """
    print("t_drift_c6_detects_pending_clause_to_settled_note")
    root = _df_repo()
    v = root / _DR_VAULT
    _nh_file(root, f"{_DR_VAULT}/Issues/Res.md", "---\ntype: issue\nstatus: resolved\n---\n# Res\n已修\n")
    _nh_file(root, f"{_DR_VAULT}/Projects/Open_計劃.md", "---\ntype: project\nstatus: doing\n---\n# Open\nx\n")
    live = _nh_file(root, f"{_DR_VAULT}/Projects/Live_計劃.md",
                    "---\ntype: project\nstatus: doing\nsummary: |-\n  KEY:摘要那行,等 [[Projects/Done_計劃]] 待裁定\n---\n# Live\n"
                    "甲 排隊中,等 [[Projects/Done_計劃]] 落地後才執行\n"
                    "乙 [[Projects/Done_計劃]] 已上線。這邊還沒做\n"
                    "丙 等 [[Projects/Done_計劃]]——之後再排隊中\n"
                    "丁 待裁定 [[Projects/Done_計劃]](已裁定:2026-10-01 好,見 [[Projects/Done_計劃]])\n"
                    "戊 連鎖待辦單 [[Projects/Done_計劃]]\n"
                    "己 還沒修 [[Issues/Res]]\n"
                    "壬 待裁定 [[Projects/Open_計劃]]\n"
                    "```\n庚 待裁定 [[Projects/Done_計劃]]\n```\n"
                    "- [[Projects/Done_計劃]] `[todo]` — 辛 等評測尺\n"
                    "子 [[Projects/Done_計劃]] 已上線；這邊還沒做\n"
                    "丑 這個檢查認「待裁定」『排隊中』這類詞,見 [[Projects/Done_計劃]]\n")
    _nh_file(root, f"{_DR_VAULT}/Projects/Old_計劃.md", "---\ntype: project\nstatus: done\n---\n# Old\n待裁定 [[Projects/Done_計劃]]\n")
    one = _nh_file(root, f"{_DR_VAULT}/Projects/One_計劃.md", "---\ntype: project\nstatus: doing\n"
                   "summary: KEY:單行摘要,等 [[Projects/Done_計劃]] 待裁定\n---\n# One\nx\n")
    _nh_file(root, f"{_DR_VAULT}/Projects/Cm_計劃.md", "---\ntype: project\nstatus: doing\n"
             "summary: # 只是註解 待裁定 [[Projects/Done_計劃]]\n---\n# Cm\nx\n")
    _df_commit(root, "c6 cases")
    fs = _df_find(v, "c6", "Projects/Live_計劃.md")
    got = sorted(f["line"] for f in fs) if isinstance(fs, list) else fs
    want = sorted(_c6_ln(live, m) for m in ("摘要那行", "甲 ", "己 ", "辛 "))
    check("①同一子句有待定詞+連到已收尾的:摘要、甲、己、辛列出,乙丙丁戊庚壬子丑不列(子是全形分號隔開、丑是引號裡在提這個詞)", got == want,
          f"got={got} want={want}")
    check("④summary 只有註解那一行不算", _df_find(v, "c6", "Projects/Cm_計劃.md") == [], str(_df_find(v, "c6", "Projects/Cm_計劃.md")))
    check("④summary 寫成單行值:那一行也看", [f["line"] for f in _df_find(v, "c6", "Projects/One_計劃.md")] == [_c6_ln(one, "單行摘要")],
          str(_df_find(v, "c6", "Projects/One_計劃.md")))
    r = run(v, "doctor", "--verbose")
    check("⑤doctor 的漂移段列 c6", "[c6]" in r.stdout, r.stdout[-1500:])
    rel = {f["line"]: f.get("related") for f in fs} if isinstance(fs, list) else {}
    check("②related 是那一行命中的已收尾目標", rel.get(_c6_ln(live, "己 ")) == ["Issues/Res.md"]
          and rel.get(_c6_ln(live, "甲 ")) == ["Projects/Done_計劃.md"], str(rel))
    check("③來源本身已收尾的不列", _df_find(v, "c6", "Projects/Old_計劃.md") == [], "")


def t_drift_c6_ignores_link_title_words():
    """[c6 不看連結標題 S1] 連到標題含待定詞(「還沒做」)的已收尾筆記、連結外沒寫待定詞 → 不列;連結外寫了 → 照列;
    別名裡的待定詞也不算(2026-10-06 rtb 盤點 1-1 的兩條誤報)。翻紅釘:判待定詞不遮連結 → ①③紅。"""
    print("t_drift_c6_ignores_link_title_words")
    root = _df_repo()
    v = root / _DR_VAULT
    _nh_file(root, f"{_DR_VAULT}/Issues/收據還沒做.md", "---\ntype: issue\nstatus: resolved\n---\n# 收據還沒做\n不做了\n")
    live = _nh_file(root, f"{_DR_VAULT}/Projects/Moc_計劃.md",
                    "---\ntype: project\nstatus: doing\n---\n# Moc\n"
                    "寅 收據不做、已結案,見 [[Issues/收據還沒做]]\n"
                    "卯 收據這邊還沒做,見 [[Issues/收據還沒做]]\n"
                    "辰 見 [[Issues/收據還沒做|那件還沒做的事]]\n")
    _df_commit(root, "c6 link title")
    fs = _df_find(v, "c6", "Projects/Moc_計劃.md")
    got = sorted(f["line"] for f in fs) if isinstance(fs, list) else fs
    check("①連結標題裡的「還沒做」不算:寅不列", isinstance(got, list) and _c6_ln(live, "寅 ") not in got, str(fs))
    check("②連結外真的寫了「還沒做」:卯照列", isinstance(got, list) and _c6_ln(live, "卯 ") in got, str(fs))
    check("③別名裡的「還沒做」也不算:辰不列", isinstance(got, list) and _c6_ln(live, "辰 ") not in got, str(fs))


def t_drift_fix_c6_appends_settled_bracket():
    """[S2] drift fix --kind c6 --settled:待定子句結尾補「(已裁定:日期 結論,見 [[目標]])」、那行不再被列、修復帳 kind=c6;
    兩個連結沒給 --by 回 2;表格行、沒有待定子句的行回 2;擋下都不寫檔。

    翻紅釘:不要求 --by → ②紅;不擋表格行 → ③紅;括號沒帶連結 → ①紅;不寫修復帳 → ①帳那格紅;一律補在行尾 → ⑤紅;
    已裁定括號整行算處理 → ⑥紅;切點漏全形分號 → ⑦紅(代碼審 r1 正確性席);括號內容參與子句判斷 → ⑧紅;
    同目標兩個子句照補 → ⑨卡在「沒處理到」;不驗結論括號配對 → ⑩紅;單行 summary 照補 → ⑪紅(代碼審 r2 正確性席);
    補進行內程式碼中間不擋 → ⑫紅(代碼審 r3 正確性席;⑩原本對已補過的行下指令,拿掉配對檢查也綠,改成對一行還是 c6 的)。
    """
    print("t_drift_fix_c6_appends_settled_bracket")
    import datetime
    today = datetime.date.today().isoformat()
    root = _df_repo()
    v = root / _DR_VAULT
    _nh_file(root, f"{_DR_VAULT}/Issues/Res.md", "---\ntype: issue\nstatus: resolved\n---\n# Res\n已修\n")
    p = _nh_file(root, f"{_DR_VAULT}/Projects/Live_計劃.md",
                 "---\ntype: project\nstatus: doing\n---\n# Live\n"
                 "甲 排隊中,等 [[Projects/Done_計劃]] 落地\n"
                 "乙 待裁定 [[Projects/Done_計劃]] 與 [[Issues/Res]]\n"
                 "| 丙 待裁定 | [[Projects/Done_計劃]] |\n"
                 "丁 普通的一行 [[Projects/Done_計劃]]\n"
                 "戊 排隊中,等 [[Projects/Done_計劃]] 落地後才執行(之前裁的)——後面還有很長的說明\n"
                 "己 待裁定 [[Projects/Done_計劃]];還沒做 [[Issues/Res]]\n"
                 "庚 排隊中,等 [[Projects/Done_計劃]] 落地；後面是別的事\n"
                 "辛 待裁定 [[Projects/Done_計劃]] 落地;還沒做 [[Issues/Res]]\n"
                 "壬 待裁定 [[Projects/Done_計劃]];還沒做 [[Projects/Done_計劃]] 的另一半\n"
                 "癸 待裁定 [[Projects/Done_計劃]] 見 `a；b` 後\n"
                 "子 待裁定 [[Projects/Done_計劃]]\n")
    one = _nh_file(root, f"{_DR_VAULT}/Projects/One_計劃.md", "---\ntype: project\nstatus: doing\n"
                   "summary: \"KEY:單行 待裁定 [[Projects/Done_計劃]]\"\n---\n# One\nx\n")
    _df_commit(root, "c6 fix cases")
    la, lb, lc, ld, le, lf, lg, lh, li, lj, lk = (_c6_ln(p, m) for m in ("甲 ", "乙 ", "丙 ", "丁 ", "戊 ", "己 ", "庚 ", "辛 ", "壬 ",
                                                                         "癸 ", "子 "))
    raw = p.read_bytes()
    rc, out = _df_fix(v, "Projects/Live_計劃", str(lb), "--kind", "c6", "--settled", "兩邊都做完了")
    check("②兩個連結沒給 --by:回 2、列出候選、不寫檔", rc == 2 and "--by" in out and p.read_bytes() == raw, out)
    rc, out = _df_fix(v, "Projects/Live_計劃", str(lc), "--kind", "c6", "--settled", "這邊已經做完了")
    check("③表格行:回 2、不寫檔", rc == 2 and "表格" in out and p.read_bytes() == raw, out)
    rc, out = _df_fix(v, "Projects/Live_計劃", str(ld), "--kind", "c6", "--settled", "這邊已經做完了")
    check("③沒有待定子句的行:回 2、不寫檔", rc == 2 and "不是 c6" in out and p.read_bytes() == raw, out)
    rc, out = _df_fix(v, "Projects/Live_計劃", str(la), "--kind", "c6", "--settled", "已落地,開始執行")
    line = p.read_text(encoding="utf-8").split("\n")[la - 1]
    check("①待定子句在行尾:括號補在行尾(帶連結)", rc == 0 and line == f"甲 排隊中,等 [[Projects/Done_計劃]] 落地"
          f"(已裁定:{today} 已落地,開始執行,見 [[Projects/Done_計劃]])", out + line)
    check("①那一行不再被列成 c6", la not in [f["line"] for f in _df_find(v, "c6", "Projects/Live_計劃.md")], "")
    rows = _df_rows(root)
    check("①修復帳多一行 kind=c6", rows and rows[-1]["kind"] == "c6" and rows[-1]["path"].endswith("Projects/Live_計劃.md"), str(rows[-1:]))
    rc, out = _df_fix(v, "Projects/Live_計劃", str(lb), "--kind", "c6", "--settled", "上游已經修好", "--by", "Issues/Res",
                      "--date", "2026-10-01")
    line = p.read_text(encoding="utf-8").split("\n")[lb - 1]
    check("④給了 --by 與 --date:括號用那篇與那天", rc == 0 and line.endswith("(已裁定:2026-10-01 上游已經修好,見 [[Issues/Res]])"), out + line)
    rc, out = _df_fix(v, "Projects/Live_計劃", str(le), "--kind", "c6", "--settled", "已經落地了", "--date", "2026-10-02")
    line = p.read_text(encoding="utf-8").split("\n")[le - 1]
    check("⑤待定子句後面還有 —— 接的說明:括號補在 —— 之前,不跑到行尾", rc == 0 and line == "戊 排隊中,等 [[Projects/Done_計劃]] 落地後才執行(之前裁的)"
          "(已裁定:2026-10-02 已經落地了,見 [[Projects/Done_計劃]])——後面還有很長的說明", out + line)
    rc, out = _df_fix(v, "Projects/Live_計劃", str(lf), "--kind", "c6", "--settled", "已經決定好了", "--by", "Projects/Done_計劃")
    left = [f for f in _df_find(v, "c6", "Projects/Live_計劃.md") if f["line"] == lf]
    check("⑥同一行兩個待定子句:補了一個,另一個(連到 Res)照樣列", rc == 0 and len(left) == 1
          and left[0].get("related") == ["Issues/Res.md"], out + str(left))
    rc, out = _df_fix(v, "Projects/Live_計劃", str(lg), "--kind", "c6", "--settled", "已經落地了", "--date", "2026-10-03")
    line = p.read_text(encoding="utf-8").split("\n")[lg - 1]
    check("⑦全形分號也是子句切點:括號補在「；」之前", rc == 0 and line == "庚 排隊中,等 [[Projects/Done_計劃]] 落地"
          "(已裁定:2026-10-03 已經落地了,見 [[Projects/Done_計劃]])；後面是別的事", out + line)
    rc, out = _df_fix(v, "Projects/Live_計劃", str(lh), "--kind", "c6", "--settled", "先做A(該案裁定 d2)——其餘；還沒做",
                      "--by", "Projects/Done_計劃")
    left = [f for f in _df_find(v, "c6", "Projects/Live_計劃.md") if f["line"] == lh]
    check("⑧結論裡有分號、——、待定詞與巢狀括號:括號整塊不參與判斷,修法成功、後面那個待定子句照列",
          rc == 0 and len(left) == 1 and left[0].get("related") == ["Issues/Res.md"], out + str(left))
    raw = p.read_bytes()
    rc, out = _df_fix(v, "Projects/Live_計劃", str(li), "--kind", "c6", "--settled", "兩半都做完了")
    check("⑨同一行兩個待定子句連到同一篇:回 2、不寫檔,請人手改", rc == 2 and "手動改" in out and p.read_bytes() == raw, out)
    rc, out = _df_fix(v, "Projects/Live_計劃", str(lk), "--kind", "c6", "--settled", "括號(沒有收尾")
    check("⑩結論括號沒配對(那一行本身是 c6):回 2、講要成對", rc == 2 and "要成對" in out and p.read_bytes() == raw, out)
    rc, out = _df_fix(v, "Projects/Live_計劃", str(lj), "--kind", "c6", "--settled", "已經決定好了")
    check("⑫補的位置落在行內程式碼裡:回 2、不寫檔,請人手改", rc == 2 and "行內程式碼" in out and p.read_bytes() == raw, out)
    oraw = one.read_bytes()
    rc, out = _df_fix(v, "Projects/One_計劃", str(_c6_ln(one, "單行")), "--kind", "c6", "--settled", "已經好了呢")
    check("⑪單行 summary(可能有引號):回 2、不寫檔,請人手改", rc == 2 and "手動改" in out and one.read_bytes() == oraw, out)


def t_drift_check_lists_c6_and_ack_binds_related():
    """[S3] 推送讓 c6 的連結目標收尾 → drift check 只列出、不因 c6 擋;表態後又有另一個目標收尾 → 重新列出。

    翻紅釘:c6 進 must → ①rc 紅;c6 不在綁清單的種類 → ③紅(舊表態永久豁免)。
    """
    print("t_drift_check_lists_c6_and_ack_binds_related")
    root = _dr_repo(cfg={"drift_check": {"gate": "block"}})
    v = root / _DR_VAULT
    _nh_node(root, "Other_計劃", typ="project", folder="Projects", resp=None, summary="KEY:o")
    live = _nh_file(root, f"{_DR_VAULT}/Projects/Live_計劃.md", "---\ntype: project\nstatus: doing\n---\n# Live\n"
                    "待裁定 [[Projects/退款_計劃]] 與 [[Projects/Other_計劃]]\n")
    _nh_commit(root, "base")
    base = _na_head(root)
    for name in ("退款_計劃",):
        q = v / "Projects" / f"{name}.md"
        q.write_text(q.read_text(encoding="utf-8").replace("status: doing", "status: done").replace("status/doing", "status/done"),
                     encoding="utf-8")
    _nh_commit(root, "收尾退款")
    rc, out = _dr(root, "check", "--diff", f"{base}..HEAD")
    check("①c6 只列出、不擋", rc == 0 and "只列出" in out and "Projects/Live_計劃.md" in out and "c6" in out, out)
    ln = _c6_ln(live, "待裁定")
    r = run(v, "drift", "ack", "Projects/Live_計劃", str(ln), "--kind", "c6", "--reason", "這句是當時的紀錄,照留")
    _nh_commit(root, "ack")
    left = [f for f in _df_find(v, "c6", "Projects/Live_計劃.md") if not f.get("acked")]
    check("②表態之後 scan 不再列成要處理", r.returncode == 0 and left == [], r.stdout + r.stderr + str(left))
    q = v / "Projects" / "Other_計劃.md"
    q.write_text(q.read_text(encoding="utf-8").replace("status: doing", "status: done").replace("status/doing", "status/done"),
                 encoding="utf-8")
    _nh_commit(root, "收尾 Other")
    fs = [f for f in _df_find(v, "c6", "Projects/Live_計劃.md") if not f.get("acked")]
    check("③又有一個目標收尾:重新列出,related 兩篇", len(fs) == 1
          and fs[0].get("related") == ["Projects/Other_計劃.md", "Projects/退款_計劃.md"], str(fs))


def t_settle_backrefs_listed_after_close_and_decisions():
    """[S4] set 收尾、drift fix c2 --close、decision-add、decision-supersede 成功後,列出連到那篇、同一子句有待定詞的行
    與 c6 修法範本;回傳碼照舊、不改其他檔。

    翻紅釘:main 拿掉 set 之後的列出 → ①紅;fix close 不呼叫 → ②紅;decision-add / supersede 不呼叫 → ③④紅;
    列出時要求目標已收尾 → ③④紅(加決策不改狀態)。
    """
    print("t_settle_backrefs_listed_after_close_and_decisions")
    root = _df_repo()
    v = root / _DR_VAULT
    _nh_node(root, "P_計劃", typ="project", folder="Projects", resp=None, summary="KEY:p")
    _nh_file(root, f"{_DR_VAULT}/Issues/C.md", "---\ntype: issue\nstatus: open\n---\n# C\n第一段 [[Projects/Done_計劃]]\n")
    ref = _nh_file(root, f"{_DR_VAULT}/Projects/Ref_計劃.md", "---\ntype: project\nstatus: doing\n---\n# Ref\n"
                   "甲 待裁定 [[Projects/P_計劃]]\n乙 還沒做 [[Issues/C]]\n丙 未裁定 [[Systems/Pay]]\n")
    _df_commit(root, "backref cases")
    raw = ref.read_bytes()
    r = run(v, "set", "Projects/P_計劃", "status", "done")
    check("①set 收尾:列出 Ref 甲那行與 c6 修法範本", r.returncode == 0 and f"Projects/Ref_計劃.md:{_c6_ln(ref, '甲 ')}" in r.stdout
          and "--kind c6" in r.stdout, r.stdout)
    _df_commit(root, "P done")
    rc, out = _df_fix(v, "Issues/C", "3", "--kind", "c2", "--close", "--status", "done", "--reason", "修好了,提交 abc")
    check("②drift fix c2 --close:列出 Ref 乙那行", rc == 0 and f"Projects/Ref_計劃.md:{_c6_ln(ref, '乙 ')}" in out, out)
    _df_commit(root, "C closed")
    r = run(v, "decision-add", "Systems/Pay", "改用新做法", "--decided", "2026-10-05")
    check("③decision-add:列出 Ref 丙那行(Pay 沒收尾也列)", r.returncode == 0
          and f"Projects/Ref_計劃.md:{_c6_ln(ref, '丙 ')}" in r.stdout, r.stdout + r.stderr)
    r = run(v, "decision-supersede", "Systems/Pay", "改用新做法", "--by", "再換一個")
    check("④decision-supersede:列出 Ref 丙那行", r.returncode == 0
          and f"Projects/Ref_計劃.md:{_c6_ln(ref, '丙 ')}" in r.stdout, r.stdout + r.stderr)
    check("⑤只列出:Ref 一個位元組都沒動", ref.read_bytes() == raw, "")


def t_drift_close_requires_decision_for_pending_line():
    """[S5] c2 --close:摘要有含待定詞的 DECISION: 行又沒給 --decision → 回 2 不寫;給了就換成「DECISION:[今天] 新句」;
    兩行以上待定、或沒有待定行卻給了 --decision → 回 2 不寫。

    翻紅釘:不檢查 DECISION 行 → ①紅;--decision 不加日期 → ④紅;多行時換第一行 → ②紅;沒待定行也收 → ③紅。
    """
    print("t_drift_close_requires_decision_for_pending_line")
    import datetime
    today = datetime.date.today().isoformat()
    root = _df_repo()
    v = root / _DR_VAULT
    def issue(name, decisions):
        s = "".join(f"  DECISION:{d}\n" for d in decisions)
        return _nh_file(root, f"{_DR_VAULT}/Issues/{name}.md", f"---\ntype: issue\nstatus: open\nsummary: |-\n  FLAG:TECHNICAL\n{s}---\n"
                        f"# {name}\n第一段 [[Projects/Done_計劃]]\n")
    i = issue("I", ["(未裁)要不要修另開計劃"])
    j = issue("J", ["未裁——方向一", "還沒修,等上游"])
    k = issue("K", ["[2026-09-01] 已決定照做"])
    _df_commit(root, "decision cases")
    args = ("--kind", "c2", "--close", "--status", "resolved", "--reason", "修好了,提交 abc")
    raw = i.read_bytes()
    rc, out = _df_fix(v, "Issues/I", "3", *args)
    check("①待定決策行沒給 --decision:回 2、列出那行、不寫檔", rc == 2 and "(未裁)要不要修" in out and "--decision" in out
          and i.read_bytes() == raw, out)
    jraw = j.read_bytes()
    rc, out = _df_fix(v, "Issues/J", "3", *args, "--decision", "決定不修了")
    check("②兩行待定:回 2、不寫檔", rc == 2 and "一次只換一行" in out and j.read_bytes() == jraw, out)
    kraw = k.read_bytes()
    rc, out = _df_fix(v, "Issues/K", "3", *args, "--decision", "多給的一句結論")
    check("③沒有待定行卻給了 --decision:回 2、不寫檔", rc == 2 and "不用 --decision" in out and k.read_bytes() == kraw, out)
    rc, out = _df_fix(v, "Issues/I", "3", *args, "--decision", "還沒做,另開計劃")
    check("⑤換上的新句還寫待定:回 2、不寫檔(代碼審 r1 正確性席)", rc == 2 and "待定" in out and i.read_bytes() == raw, out)
    rc, out = _df_fix(v, "Issues/I", "3", *args, "--decision", "不修,改走設計審")
    t = i.read_text(encoding="utf-8")
    check("④給了 --decision:那一行換成帶今天日期的新句、照常結案", rc == 0 and f"  DECISION:[{today}] 不修,改走設計審\n" in t
          and "(未裁)" not in t and "status: resolved" in t, out + t)


def t_drift_close_blocks_live_revisits():
    """[S6] c2 --close:還有沒結案的回頭條件又沒給 --keep-revisits → 回 2、列出每行、不寫;合格 [closed:] 的不算;
    給了 --keep-revisits 照常結案、修復帳記理由與行號;沒有活的卻給了 → 回 2。

    翻紅釘:不檢查回頭條件 → ①紅;[closed:] 的也算 → ②紅;不記理由 → ④帳那格紅;沒有活的也收 → ③紅。
    """
    print("t_drift_close_blocks_live_revisits")
    root = _df_repo()
    v = root / _DR_VAULT
    def issue(name, extra):
        return _nh_file(root, f"{_DR_VAULT}/Issues/{name}.md", f"---\ntype: issue\nstatus: open\n---\n# {name}\n"
                        f"第一段 [[Projects/Done_計劃]]\n{extra}")
    r_ = issue("R", "REVISIT:2099-01-01 未來的\nREVISIT:2020-01-01 已處理的 [closed:2026-09-01 早就處理完了]\n")
    s_ = issue("S", "REVISIT:2020-01-01 已處理的 [closed:2026-09-01 早就處理完了]\n")
    t_ = issue("T", "")
    _df_commit(root, "revisit cases")
    args = ("--kind", "c2", "--close", "--status", "done", "--reason", "修好了,提交 abc")
    raw = r_.read_bytes()
    rc, out = _df_fix(v, "Issues/R", "3", *args)
    check("①有活的回頭條件沒給 --keep-revisits:回 2、列出那行、不寫檔", rc == 2 and "未來的" in out and "--keep-revisits" in out
          and r_.read_bytes() == raw, out)
    check("②已寫合格 [closed:] 的不列", "已處理的" not in out, out)
    rc, out = _df_fix(v, "Issues/S", "3", *args)
    check("②只有已結案的回頭條件:照常結案", rc == 0 and "status: done" in s_.read_text(encoding="utf-8"), out)
    traw = t_.read_bytes()
    rc, out = _df_fix(v, "Issues/T", "3", *args, "--keep-revisits", "上線後要回頭量")
    check("③沒有活的卻給了 --keep-revisits:回 2、不寫檔", rc == 2 and "不用 --keep-revisits" in out and t_.read_bytes() == traw, out)
    rc, out = _df_fix(v, "Issues/R", "3", *args, "--keep-revisits", "上線後要回頭量")
    n = _c6_ln(r_, "未來的")
    row = (_df_rows(root) or [{}])[-1]
    check("④給了 --keep-revisits:照常結案、修復帳記理由與留下的行號", rc == 0 and "status: done" in r_.read_text(encoding="utf-8")
          and row.get("keep_revisits") == {"reason": "上線後要回頭量", "lines": [n]}, out + str(row))


def t_superseded_note_revisits_listed_and_marked():
    """[S7] set 把任何類型改成 superseded → 列出全部沒結案的回頭條件;doctor E5 在作廢筆記那行標「(這篇已作廢)」;
    計劃改成 done 不列不標。

    翻紅釘:_closing_revisits 只認 Issue → ①紅;E5 不標作廢 → ③紅;done 計劃也列 → ②紅。
    """
    print("t_superseded_note_revisits_listed_and_marked")
    v = mkvault()
    sp = write(v, "Projects/S.md", "type: project\nstatus: doing", body="# S\nREVISIT:2020-01-01 過期的作廢\nREVISIT:2099-01-01 未來的作廢\n")
    write(v, "Projects/D.md", "type: project\nstatus: doing", body="# D\nREVISIT:2020-01-02 過期的收尾\n")
    yp = write(v, "Systems/Y.md", "type: system\nstatus: doing", body="# Y\nREVISIT:2099-01-01 系統未來的\n")
    r = run(v, "set", "Projects/S", "status", "superseded")
    check("①計劃改成 superseded:列出兩行", r.returncode == 0 and "作廢" in r.stdout
          and f"Projects/S.md:{_c6_ln(sp, '過期的作廢')}" in r.stdout and f"Projects/S.md:{_c6_ln(sp, '未來的作廢')}" in r.stdout, r.stdout)
    r = run(v, "set", "Systems/Y", "status", "superseded")
    check("①系統筆記改成 superseded 也列", r.returncode == 0 and f"Systems/Y.md:{_c6_ln(yp, '系統未來的')}" in r.stdout, r.stdout)
    r = run(v, "set", "Projects/D", "status", "done")
    check("②計劃改成 done:不列", r.returncode == 0 and "還留著" not in r.stdout, r.stdout)
    r = run(v, "doctor")
    out = r.stdout + r.stderr
    sl = [l for l in out.split("\n") if "過期的作廢" in l]
    dl = [l for l in out.split("\n") if "過期的收尾" in l]
    check("③E5:作廢筆記那行標「(這篇已作廢)」、done 計劃那行不標", sl and all("(這篇已作廢)" in l for l in sl)
          and dl and not any("已作廢" in l for l in dl), "\n".join(sl + dl) or out[-1500:])


def t_set_issue_close_lists_pending_decision():
    """[S8] set 把 Issue 改成結案值、摘要還有含待定詞的 DECISION: 行 → 列出那幾行,回 0、不改那幾行。

    翻紅釘:_closing_revisits 不列待定決策行 → ①紅;列的時候改了檔 → ②紅。
    """
    print("t_set_issue_close_lists_pending_decision")
    v = mkvault()
    p = write(v, "Issues/I.md", "type: issue\nstatus: open\nsummary: |-\n  FLAG:TECHNICAL\n  DECISION:(未裁)要不要修另開計劃",
              body="# I\n第一段\n")
    raw = p.read_text(encoding="utf-8")
    r = run(v, "set", "Issues/I", "status", "resolved")
    check("①列出待定決策行", r.returncode == 0 and "(未裁)要不要修" in r.stdout and "DECISION" in r.stdout, r.stdout)
    check("②只列出:除了 status 一字不動", p.read_text(encoding="utf-8") == raw.replace("status: open", "status: resolved"), "")


def t_drift_ack_binds_related_plans():
    """[S8] c2/c3 表態確認那一行當下是那一種發現,記當時的已收尾計劃清單與遞增序號;比對只看記了清單的、取序號最大的那幾筆,
    全部涵蓋現在的清單才算;沒記清單的舊表態不再算數;同一篇行號移位不影響。

    翻紅釘:cmd_drift_ack 拿掉 c2/c3 的 _drift_current_finding → ①紅;_drift_split_acked 對 c2 改回任一筆對得上 → ③⑤紅;
    同號改成任一筆涵蓋就算 → ⑥紅;不檢查 related 是字串清單 → ⑦「清單裡混了數字」紅(nfc 對數字丟例外,scan 整支倒);
    比對綁行號 → ⑧紅;seq 不是正整數的也算數 → ⑪紅。
    (⑦ 原本只有 related 是一整個字串那格:拿掉檢查後字串被拆成單字集合、照樣「沒涵蓋」,那格走不到被測分支——代碼審 r1 正確性席。)
    """
    print("t_drift_ack_binds_related_plans")
    import json as _j
    root = _df_repo()
    v = root / _DR_VAULT
    _nh_node(root, "Two_計劃", typ="project", folder="Projects", resp=None, status="doing", summary="KEY:t")
    _nh_file(root, f"{_DR_VAULT}/Issues/I.md", "---\ntype: issue\nstatus: open\n---\n# I\n[[Projects/Done_計劃]] [[Projects/Two_計劃]]\n")
    for n in ("I2", "I3", "I4", "I5", "I6"):
        _nh_file(root, f"{_DR_VAULT}/Issues/{n}.md", f"---\ntype: issue\nstatus: open\n---\n# {n}\n[[Projects/Done_計劃]]\n")
    write(v, "Verification/V.md", 'type: verification\nstatus: pending\nplan_refs:\n  - "[[Projects/Done_計劃]]"', body="# V\n")
    _df_commit(root, "c")
    acks = root / "governance" / "drift-acks.jsonl"
    r = run(v, "drift", "ack", "Issues/I", "1", "--kind", "c2", "--reason", "還在排查中照留")
    check("①那一行當下不是 c2:回 2、不寫", r.returncode == 2 and "現在不是 c2" in r.stderr and not acks.exists(), r.stdout + r.stderr)
    r = run(v, "drift", "ack", "Issues/I", "3", "--kind", "c2", "--reason", "還在排查中照留")
    rows = _df_rows(root, "drift-acks.jsonl")
    check("②記下當時的已收尾計劃與序號", r.returncode == 0 and rows[-1]["related"] == ["Projects/Done_計劃.md"]
          and rows[-1]["seq"] == 1, str(rows))
    ack = lambda p, k="c2": [f["acked"] for f in (_j.loads(run(v, "drift", "scan", "--json").stdout)["findings"])
                             if f["path"] == p and f["kind"] == k]
    check("②scan 算已表態", ack("Issues/I.md") == [True], "")
    two = v / "Projects" / "Two_計劃.md"
    two.write_text(two.read_text(encoding="utf-8").replace("status: doing", "status: done"), encoding="utf-8")
    check("③多了新的收尾計劃:重新列出", ack("Issues/I.md") == [False], "")
    r = run(v, "drift", "scan")
    check("③說明以前表態過、現在多了哪篇、最近一次理由", "這篇以前表態過" in r.stdout and "現在多了 Projects/Two_計劃" in r.stdout
          and "還在排查中照留" in r.stdout, r.stdout)
    run(v, "drift", "ack", "Issues/I", "3", "--kind", "c2", "--reason", "兩份都收尾了照留")
    rows = _df_rows(root, "drift-acks.jsonl")
    check("④重新表態:序號遞增、清單兩篇、算已表態", rows[-1]["seq"] == 2 and len(rows[-1]["related"]) == 2
          and ack("Issues/I.md") == [True], str(rows[-1]))
    base = {"path": f"{_DR_VAULT}/Issues/I2.md", "text": "status: open", "kind": "c2", "reason": "舊版表態"}
    with open(acks, "a", encoding="utf-8") as fh:
        fh.write(_j.dumps(dict(base, id="DACK-old1"), ensure_ascii=False) + "\n")
        fh.write(_j.dumps(dict(base, id="DACK-s1", path=f"{_DR_VAULT}/Issues/I3.md", seq=9,
                               related=["Projects/Done_計劃.md"]), ensure_ascii=False) + "\n")
        fh.write(_j.dumps(dict(base, id="DACK-s2", path=f"{_DR_VAULT}/Issues/I3.md", seq=9, related=[]), ensure_ascii=False) + "\n")
        fh.write(_j.dumps(dict(base, id="DACK-b1", path=f"{_DR_VAULT}/Issues/I4.md", seq=1,
                               related=["Projects/Done_計劃.md"]), ensure_ascii=False) + "\n")
        fh.write(_j.dumps(dict(base, id="DACK-b2", path=f"{_DR_VAULT}/Issues/I4.md", seq=10,
                               related="Projects/Done_計劃.md"), ensure_ascii=False) + "\n")
        fh.write(_j.dumps(dict(base, id="DACK-m1", path=f"{_DR_VAULT}/Issues/I5.md", seq=3,
                               related=["Projects/Done_計劃.md", 1]), ensure_ascii=False) + "\n")
        fh.write(_j.dumps(dict(base, id="DACK-q1", path=f"{_DR_VAULT}/Issues/I6.md", seq="壞掉",
                               related=["Projects/Done_計劃.md"]), ensure_ascii=False) + "\n")
    check("⑤沒記清單的舊表態不再算數", ack("Issues/I2.md") == [False], "")
    check("⑥同號兩筆、有一筆沒涵蓋:保守,重新列出", ack("Issues/I3.md") == [False], "")
    check("⑦序號最大那筆的 related 不是字串清單:當成沒涵蓋", ack("Issues/I4.md") == [False], "")
    r7 = run(v, "drift", "scan", "--json")
    check("⑦清單裡混了數字:scan 照跑、當成沒涵蓋", r7.returncode in (0, 1) and ack("Issues/I5.md") == [False], r7.stderr[-400:])
    check("⑪seq 不是正整數的綁定表態不算數", ack("Issues/I6.md") == [False], "")
    ip = v / "Issues" / "I.md"
    ip.write_text(ip.read_text(encoding="utf-8").replace("---\ntype: issue\n", "---\ntype: issue\naliases: []\nowner: enzo\n"),
                  encoding="utf-8")
    fs = [f for f in _j.loads(run(v, "drift", "scan", "--json").stdout)["findings"] if f["path"] == "Issues/I.md"]
    check("⑧同一篇上面插兩行:發現的行號變了、表態照樣對得上", [f["line"] for f in fs] == [5] and [f["acked"] for f in fs] == [True],
          str(fs))
    r = run(v, "drift", "ack", "Verification/V", "3", "--kind", "c3", "--reason", "驗證還沒做照留")
    rows = _df_rows(root, "drift-acks.jsonl")
    check("⑨c3 表態也記清單", r.returncode == 0 and rows[-1]["kind"] == "c3" and rows[-1]["related"] == ["Projects/Done_計劃.md"]
          and ack("Verification/V.md", "c3") == [True], str(rows[-1]))
    (v / "Verification" / "G.md").write_text(_dr_guard_text("pass"), encoding="utf-8")
    ln = min(f["line"] for f in _df_find(v, "c1", "Verification/G.md"))
    r = run(v, "drift", "ack", "Verification/G", str(ln), "--kind", "c1", "--reason", "歷史紀錄照留")
    rows = _df_rows(root, "drift-acks.jsonl")
    check("⑩其他種類照舊(不記清單)、也記序號", r.returncode == 0 and "related" not in rows[-1]
          and rows[-1]["seq"] == max(x["seq"] for x in rows[:-1] if type(x.get("seq")) is int) + 1, str(rows[-1]))


def t_drift_fix_dry_run_lock_and_ledger():
    """[S9] fix 在鎖內比指紋才寫、寫完確認磁碟內容等於算出的內容且已處理才寫修復帳;驗證失敗或帳寫不進去回 2 指到 git、不自動還原;
    --dry-run 不拿鎖、不寫檔不寫帳但做完判定;修復帳在簿記檔名單、帳檔或 repo 內上層目錄是符號連結時擋下;自由文字過不了形狀擋時擋下。

    翻紅釘:_drift_fix_write 拿掉指紋比對 → ③紅(蓋掉別人的改動);atomic_write_verify 移到鎖外 → ②紅;
    驗證失敗時自動還原 → ④「筆記留著改動」紅;dry-run 也拿鎖 → ①紅;_BOOKKEEPING_FILES 拿掉帳檔 → ⑦紅;
    _drift_ledger_path_err 拿掉逐層連結檢查 → ⑧紅;拿掉 _drift_fix_shape_err → ⑨紅。
    """
    print("t_drift_fix_dry_run_lock_and_ledger")
    import contextlib, io, hashlib, os as _os, tempfile as _tf
    root = _df_repo()
    v = root / _DR_VAULT
    ref = 'plan_refs:\n  - "[[Projects/Done_計劃]]"'
    for n in ("V", "W", "X"):
        write(v, f"Verification/{n}.md", "type: verification\nstatus: pending\n" + ref, body=f"# {n}\n")
    _nh_file(root, "scripts/app.py", "".join(f"x{i} = {i}\n" for i in range(30)))
    _nh_file(root, f"{_DR_VAULT}/Issues/I.md", "---\ntype: issue\nstatus: open\n---\n# I\n[[Projects/Done_計劃]]\n")
    _df_commit(root, "c")
    m = _load_lumos_inproc()
    O = lambda **k: dict({"dry_run": False, "date": None, "close": False, "keep": False, "status": None, "reason": None,
                          "by": None, "old": None, "new": None}, **k)
    V = v / "Verification" / "V.md"
    raw = V.read_bytes()
    locks = []
    orig_lock = m._vault_write_lock
    m._vault_write_lock = lambda vault: (locks.append(1), orig_lock(vault))[1]
    try:
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            rc = m.cmd_drift_fix(m.Env(v), "Verification/V", 3, "c3", O(dry_run=True, status="pass"))
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            rc_bad = m.cmd_drift_fix(m.Env(v), "Verification/V", 1, "c3", O(dry_run=True, status="pass"))
    finally:
        m._vault_write_lock = orig_lock
    check("①--dry-run:印改前改後、回 0、不拿鎖、不寫檔不寫帳", rc == 0 and "- 第 3 行:status: pending" in out.getvalue()
          and "狀態改為 pass" in out.getvalue() and not locks and V.read_bytes() == raw and not _df_rows(root), out.getvalue())
    check("①--dry-run 也做判定(那一行不是 c3 回 2)", rc_bad == 2, "")
    held = []
    orig_w = m.atomic_write_verify

    def spy_w(path, *a, **k):
        held.append(bool(m._VAULT_LOCK_HELD))
        return orig_w(path, *a, **k)
    m.atomic_write_verify = spy_w
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            rc = m.cmd_drift_fix(m.Env(v), "Verification/V", 3, "c3", O(status="pass"))
    finally:
        m.atomic_write_verify = orig_w
    check("②寫入時拿著鎖", rc == 0 and held == [True], f"{rc} {held}")
    rows = _df_rows(root)
    check("②修復帳一筆:DFIX- 編號、序號、repo 相對路徑、改前行號、插入行記 null、改後指紋等於磁碟",
          len(rows) == 1 and rows[0]["id"].startswith("DFIX-") and rows[0]["seq"] == 1
          and rows[0]["path"] == f"{_DR_VAULT}/Verification/V.md" and rows[0]["line"] == 3
          and {"line": 3, "before": "status: pending", "after": "status: pass"} in rows[0]["changed"]
          and any(c["line"] is None and c["before"] is None and "狀態改為 pass" in (c["after"] or "") for c in rows[0]["changed"])
          and rows[0]["after_sha256"] == hashlib.sha256(V.read_bytes()).hexdigest(), str(rows))
    W = v / "Verification" / "W.md"
    orig_sh = m._drift_fix_shape_err

    def meddle(root_, texts):
        W.write_text(W.read_text(encoding="utf-8") + "別的會談剛寫的\n", encoding="utf-8")
        return orig_sh(root_, texts)
    m._drift_fix_shape_err = meddle
    err = io.StringIO()
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            rc = m.cmd_drift_fix(m.Env(v), "Verification/W", 3, "c3", O(status="pass"))
    finally:
        m._drift_fix_shape_err = orig_sh
    check("③判定之後那一篇被改過:鎖內比指紋不符、回 2、不蓋掉對方", rc == 2 and "被改過" in err.getvalue()
          and "別的會談剛寫的" in W.read_text(encoding="utf-8") and "status: pending" in W.read_text(encoding="utf-8"), err.getvalue())
    _nh_git(root, "checkout", "--", f"{_DR_VAULT}/Verification/W.md")
    rc, out = _df_fix(v, "Verification/W", "3", "--kind", "c3", "--status", "pass", env={"LUMOS_DRIFT_FIX_FAULT": "verify"})
    check("④驗證失敗:回 2、指到 git checkout、不自動還原、不寫帳", rc == 2 and "checkout --" in out
          and "status: pass" in W.read_text(encoding="utf-8") and len(_df_rows(root)) == 1, out)
    rc, out = _df_fix(v, "Verification/W", "3", "--kind", "c3", "--status", "pass")
    check("④照指示還原前:工具不在不乾淨的筆記上動手", rc == 2 and "未提交" in out, out)
    _nh_git(root, "checkout", "--", f"{_DR_VAULT}/Verification/W.md")
    rc, out = _df_fix(v, "Verification/W", "3", "--kind", "c3", "--status", "pass", env={"LUMOS_DRIFT_FIX_FAULT": "ledger"})
    check("⑤帳寫不進去:回 2、筆記已改好、帳沒多", rc == 2 and "修復帳沒記到" in out and "status: pass" in W.read_text(encoding="utf-8")
          and len(_df_rows(root)) == 1, out)
    _nh_git(root, "checkout", "--", f"{_DR_VAULT}/Verification/W.md")
    rc, out = _df_fix(v, "Verification/W", "3", "--kind", "c3", "--status", "pass", env={"LUMOS_DRIFT_FIX_FAULT": "bogus"})
    check("⑥故障注入只認 verify|ledger:其他值照常成功、提示跟筆記一起提交", rc == 0 and len(_df_rows(root)) == 2
          and "add governance/drift-fixes.jsonl" in out, out)
    check("⑦修復帳在簿記檔名單裡", "governance/drift-fixes.jsonl" in m._BOOKKEEPING_FILES, "")
    fx = root / "governance" / "drift-fixes.jsonl"
    outside = Path(_tf.mkdtemp(prefix="gctl-outside-")) / "x.jsonl"
    outside.write_text("", encoding="utf-8")
    keep = fx.read_bytes()
    fx.unlink()
    _os.symlink(outside, fx)
    rc, out = _df_fix(v, "Verification/X", "3", "--kind", "c3", "--status", "pass")
    check("⑧帳檔是符號連結:回 2、外面的檔沒被寫", rc == 2 and "符號連結" in out and outside.read_text(encoding="utf-8") == "", out)
    fx.unlink()
    fx.write_bytes(keep)
    real = Path(_tf.mkdtemp(prefix="gctl-realdir-"))
    _os.symlink(real, root / "govlink")
    check("⑧repo 內上層目錄是符號連結也擋", "符號連結" in (m._drift_ledger_path_err(root, "govlink/a.jsonl") or ""), "")
    _os.link(fx, root / "hard.jsonl")
    check("⑧帳檔有別的硬連結也擋", "硬連結" in (m._drift_ledger_path_err(root, "governance/drift-fixes.jsonl") or ""), "")
    (root / "hard.jsonl").unlink()
    (root / "govlink").unlink()
    _nh_git(root, "checkout", "--", f"{_DR_VAULT}/Verification/X.md")
    ip = v / "Issues" / "I.md"
    iraw = ip.read_bytes()
    rc, out = _df_fix(v, "Issues/I", "3", "--kind", "c2", "--close", "--status", "done", "--reason", "修好了,見 scripts/app.py:12")
    check("⑨自由文字過不了筆記形狀擋(程式行號引用):回 2、不寫", rc == 2 and "筆記形狀擋" in out and ip.read_bytes() == iraw, out)


def t_drift_hints_point_to_fix():
    """[S10] drift check 擋下與只列出、drift scan、doctor Z 段、計劃收尾列出 c1–c5 時,訊息由同一支函式產生、指到 lumos drift fix
    (c1 每篇一條),不再教人手改。

    翻紅釘:check 擋下改回「把預告句手改」→ ①紅;scan 不印改法 → ②紅;Z 段、計劃收尾的連帶待辦不呼叫 _drift_fix_hint →
    ③④紅;任一處自己寫死指令文字 → ⑤同一支那格紅。
    """
    print("t_drift_hints_point_to_fix")
    import contextlib, io
    root = _dr_repo(cfg={"drift_check": {"gate": "block"}})
    v = root / _DR_VAULT
    _nh_node(root, "Pay", summary=_DF_PAY)
    (v / "Verification" / "G.md").write_text(_dr_guard_text("pending"), encoding="utf-8")
    _nh_file(root, f"{_DR_VAULT}/Issues/I.md", "---\ntype: issue\nstatus: open\n---\n# I\n[[Projects/退款_計劃]]\n")
    write(v, "Verification/V.md", 'type: verification\nstatus: pending\nplan_refs:\n  - "[[Projects/退款_計劃]]"', body="# V\n")
    _nh_commit(root, "base")
    base = _na_head(root)
    g = v / "Verification" / "G.md"
    g.write_text(g.read_text(encoding="utf-8").replace("status: pending", "status: pass").replace("status/pending", "status/pass"),
                 encoding="utf-8")
    r = run(v, "set", "Projects/退款_計劃", "status", "done")
    check("④計劃收尾的連帶待辦:c3 那一項給 drift fix 指令", "lumos drift fix Verification/V 3 --kind c3 --status <" in r.stdout,
          r.stdout)
    _nh_commit(root, "轉正、收尾")
    rc, out = _dr(root, "check", "--diff", f"{base}..HEAD")
    check("①check 擋下:c1 一篇一條 drift fix 指令、不再教人手改", rc == 1
          and out.count("lumos drift fix Verification/G ") == 1 and "--kind c1" in out and "把預告句手改" not in out, out)
    check("①check 只列出的那條路也指到 drift fix(c2 兩條)", "lumos drift fix Issues/I 3 --kind c2 --close" in out
          and "lumos drift fix Issues/I 3 --kind c2 --keep" in out, out)
    r = run(v, "drift", "scan")
    check("②scan:每篇印一次、c3 帶 --status 佔位、c2 印兩條", r.stdout.count("lumos drift fix Verification/G ") == 1
          and "lumos drift fix Verification/V 3 --kind c3 --status <" in r.stdout
          and "--kind c2 --close" in r.stdout and "--kind c2 --keep" in r.stdout, r.stdout)
    rd = run(v, "doctor")
    z = rd.stdout.split("[Z]")[1] if "[Z]" in rd.stdout else ""
    check("③doctor Z 段指到 drift fix", "lumos drift fix" in z, z[:600])
    m = _load_lumos_inproc()
    orig = m._drift_fix_hint
    m._drift_fix_hint = lambda k, p, ln, names=None: [f"HINT-{k}"]
    try:
        so, se = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(so), contextlib.redirect_stderr(se):
            m.cmd_drift_scan(m.Env(v))
            zl = m._drift_doctor_lines(m.Env(v))
            m.cmd_drift_check(repo=str(root), diff_range=f"{base}..HEAD")
            p = v / "Projects" / "退款_計劃.md"
            p.write_text(p.read_text(encoding="utf-8").replace("status: done", "status: doing"), encoding="utf-8")
            m._drift_print_followups(m.Env(v), "Projects/退款_計劃.md", "done")
    finally:
        m._drift_fix_hint = orig
    check("⑤同一支函式產生:scan、Z 段、check、計劃收尾都用 _drift_fix_hint", "HINT-c1" in so.getvalue()
          and any("HINT-c1" in x for x in zl) and "HINT-c1" in se.getvalue() and "HINT-c2" in se.getvalue()
          and so.getvalue().count("HINT-c3") >= 2, so.getvalue()[-800:] + se.getvalue()[-400:] + str(zl))


def t_drift_fix_c2_close_or_keep():
    """[S11] c2 --close 只收 Issue 的結案值、改 status、正文標題之後加結案橫幅(已有就不加)並列回頭條件;--keep 等同帶清單的 c2 表態;
    兩者都沒給或都給、--reason 超過一行或不在 4 到 200 字時擋下。

    翻紅釘:結案值改用 QUERY_CLOSED_STATUSES → ①「pass」那格紅;_drift_close_banner 改成加在檔尾 → ②位置紅;
    拿掉「已有橫幅不加」→ ③紅;--keep 改成也做乾淨檢查 → ④有改動時紅;--keep 不記 related → ④紅。
    """
    print("t_drift_fix_c2_close_or_keep")
    import datetime
    today = datetime.date.today().isoformat()
    root = _df_repo()
    v = root / _DR_VAULT
    I = v / "Issues" / "I.md"
    _nh_file(root, f"{_DR_VAULT}/Issues/I.md", "---\ntype: issue\nstatus: open\ntags:\n  - type/issue\n  - status/open\n---\n"
             "# I\n第一段排查紀錄 [[Projects/Done_計劃]]\n")
    _nh_file(root, f"{_DR_VAULT}/Issues/B.md", "---\ntype: issue\nstatus: doing\n---\n# B\n\n> 已結案(2026-09-01,done):舊的橫幅。\n\n"
             "[[Projects/Done_計劃]]\n")
    _nh_file(root, f"{_DR_VAULT}/Issues/K.md", "---\ntype: issue\nstatus: open\n---\n# K\n[[Projects/Done_計劃]]\n")
    _df_commit(root, "c2 cases")
    check("①前置:I 第 3 行是 c2", [f["line"] for f in _df_find(v, "c2", "Issues/I.md")] == [3], "")
    raw = I.read_bytes()
    bad = [((), "二擇一"), (("--close", "--keep", "--status", "done", "--reason", "修好了喔"), "二擇一"),
           (("--close", "--reason", "修好了喔"), "結案值"), (("--close", "--status", "open", "--reason", "修好了喔"), "結案值"),
           (("--close", "--status", "pass", "--reason", "修好了喔"), "結案值"), (("--close", "--status", "done", "--reason", "短"), "4 到 200"),
           (("--close", "--status", "done", "--reason", "字" * 201), "4 到 200"),
           (("--close", "--status", "done", "--reason", "第一行\n第二行"), "一行"), (("--keep", "--reason", "還沒好喔", "--status", "done"), "不收")]
    for args, why in bad:
        rc, out = _df_fix(v, "Issues/I", "3", "--kind", "c2", *args)
        check(f"①{args[:3]}…:回 2({why})", rc == 2 and why in out, out)
    check("①擋下都沒動檔", I.read_bytes() == raw, "")
    rc, out = _df_fix(v, "Issues/I", "3", "--kind", "c2", "--close", "--status", "resolved", "--reason", "修好了,提交 abc123 的測試 t_x")
    t = I.read_text(encoding="utf-8")
    check("②status 改成 resolved、標籤同步", rc == 0 and "status: resolved" in t and "status/resolved" in t and "status/open" not in t,
          out + t)
    check("②結案橫幅在標題之後、第一段之前", f"# I\n\n> 已結案({today},resolved):修好了,提交 abc123 的測試 t_x。"
          "以下是當時的排查紀錄,不是現況。\n\n第一段排查紀錄" in t, t)
    check("②c2 消失", not _df_find(v, "c2", "Issues/I.md"), "")
    braw = (v / "Issues" / "B.md").read_text(encoding="utf-8")
    rc, out = _df_fix(v, "Issues/B", "3", "--kind", "c2", "--close", "--status", "done", "--reason", "這次真的修好了")
    tb = (v / "Issues" / "B.md").read_text(encoding="utf-8")
    check("③第一段已經是已結案橫幅:不再加、訊息講出來", rc == 0 and tb.count("已結案(") == 1 and "沒再加" in out
          and tb == braw.replace("status: doing", "status: done"), out + tb)
    K = v / "Issues" / "K.md"
    K.write_text(K.read_text(encoding="utf-8") + "未提交的筆記\n", encoding="utf-8")
    kraw = K.read_bytes()
    rc, out = _df_fix(v, "Issues/K", "3", "--kind", "c2", "--keep", "--reason", "還沒解決,等上游")
    rows = _df_rows(root, "drift-acks.jsonl")
    check("④--keep 等同帶清單的 c2 表態:不做乾淨檢查、不改筆記、不寫修復帳", rc == 0 and K.read_bytes() == kraw
          and rows and rows[-1]["kind"] == "c2" and rows[-1]["related"] == ["Projects/Done_計劃.md"]
          and not any(x["path"].endswith("Issues/K.md") for x in _df_rows(root)), out + str(rows))


def t_drift_fix_review_r1_edges():
    """代碼審 r1 折入的邊角(存量漂移改法):--keep --dry-run 只預覽;提示的佔位字照抄進來擋下;印給人照貼的指令參數加引號;
    c4 換完在標準 YAML 讀得一樣;結案橫幅只認橫幅形狀、標題不在圍欄裡找;帳檔只在 \\n 切行;帳檔路徑壞掉時寫筆記之前就擋;
    被修的筆記是符號連結擋下;驗證之後、記帳之前被改就不記帳;c4 只列證據不做乾淨檢查;家節點有正式行但沒綁測試擋下。

    翻紅釘:--keep 不看 dry_run → ①紅;拿掉 _drift_placeholder_err → ②紅;_drift_sh 改成原樣 → ③紅;
    橫幅判定改回「開頭是已結案」→ ⑤假橫幅紅;標題不看圍欄 → ⑤圍欄紅;_drift_jsonl_parse 改回 splitlines → ⑥紅;
    帳檔路徑檢查移回寫筆記之後 → ⑦「筆記沒動」紅;拿掉筆記連結檢查 → ⑧紅;記帳前不再比磁碟 → ⑨紅;
    c4 只列證據也做乾淨檢查 → ⑩紅;_guard_pass_home 不要求綁測試 → ⑪紅;--reason 只擋 \\n → ⑫紅;鎖內不比家節點 → ⑬紅;_phys_path 拿掉逐層找 → ⑭紅(只在分 NFC/NFD 的檔案系統上跑得到,例如 Linux CI;macOS 上前置斷言不成立就跳過並印出來)。
    """
    print("t_drift_fix_review_r1_edges")
    import os as _os
    m = _load_lumos_module()
    root = _df_repo()
    v = root / _DR_VAULT
    _nh_file(root, f"{_DR_VAULT}/Issues/K.md", "---\ntype: issue\nstatus: open\n---\n# K\n[[Projects/Done_計劃]]\n")
    _nh_file(root, f"{_DR_VAULT}/Issues/F.md", "---\ntype: issue\nstatus: open\n---\n已結案通知功能仍會重複寄信\n\n"
             "[[Projects/Done_計劃]]\n")
    _nh_file(root, f"{_DR_VAULT}/Issues/C.md", "---\ntype: issue\nstatus: open\n---\n```\n# comment\n```\n\n"
             "[[Projects/Done_計劃]]\n")
    V = v / "Verification"
    (V / "Q.md").write_text("---\ntype: verification\nstatus: pass\nvalid_under:\n  - \"本工作樹(未提交)\"\n  - 甲(未提交)\n"
                            "  - 乙(未提交)\n---\n# Q\n", encoding="utf-8")
    write(v, "Verification/W.md", 'type: verification\nstatus: pending\nplan_refs:\n  - "[[Projects/Done_計劃]]"', body="# W\n")
    write(v, "Verification/X.md", 'type: verification\nstatus: pending\nplan_refs:\n  - "[[Projects/Done_計劃]]"', body="# X\n")
    _df_commit(root, "r1 edges")
    acks = root / "governance" / "drift-acks.jsonl"
    K = v / "Issues" / "K.md"
    kraw = K.read_bytes()
    rc, out = _df_fix(v, "Issues/K", "3", "--kind", "c2", "--keep", "--reason", "還沒解決等上游", "--dry-run")
    check("①--keep --dry-run:回 0、印預覽、不寫表態檔", rc == 0 and "預覽(沒寫)" in out and not acks.exists()
          and K.read_bytes() == kraw, out)
    for args in (("--close", "--status", "done", "--reason", "<為什麼算解決,附提交或測試>"),
                 ("--keep", "--reason", "<為什麼還沒解決>")):
        rc, out = _df_fix(v, "Issues/K", "3", "--kind", "c2", *args)
        check(f"②{args[0]} 照抄提示的佔位字:回 2", rc == 2 and "佔位字" in out and K.read_bytes() == kraw and not acks.exists(), out)
    r = run(v, "drift", "ack", "Issues/K", "3", "--kind", "c2", "--reason", "<為什麼照留>")
    check("②drift ack 照抄佔位字:回 2", r.returncode == 2 and "佔位字" in r.stderr and not acks.exists(), r.stdout + r.stderr)
    h = m._drift_fix_hint("c2", "Issues/a$(touch pwned).md", 3)[0]
    h2 = m._drift_fix_hint("c3", "Issues/有 空白.md", 3)[0]
    h3 = m._drift_fix_hint("c2", "Issues/linter-gap實務隱患.md", 3)[0]
    import shlex as _shlex
    check("③檔名帶 $(…)、空白:印出的指令照貼切得回同一個節點", _shlex.split(h)[3] == "Issues/a$(touch pwned)"
          and _shlex.split(h2)[3] == "Issues/有 空白", h + " | " + h2)
    check("③一般中文檔名不加引號", h3.startswith("lumos drift fix Issues/linter-gap實務隱患 3 "), h3)
    rc, out = _df_fix(v, "Issues/F", "3", "--kind", "c2", "--close", "--status", "done", "--reason", "這次真的修好了")
    tf = (v / "Issues" / "F.md").read_text(encoding="utf-8")
    check("⑤正文開頭是「已結案…」的一般句子:照樣加橫幅", rc == 0 and "> 已結案(" in tf
          and tf.index("> 已結案(") < tf.index("已結案通知功能"), out + tf)
    rc, out = _df_fix(v, "Issues/C", "3", "--kind", "c2", "--close", "--status", "done", "--reason", "這次真的修好了")
    tc = (v / "Issues" / "C.md").read_text(encoding="utf-8")
    check("⑤沒有標題、圍欄裡有 # comment:橫幅不插進圍欄", rc == 0 and "```\n# comment\n```" in tc
          and tc.index("> 已結案(") < tc.index("```"), out + tc)
    rows = m._drift_jsonl_parse('{"a": "x\u2028y"}\n{"b": 1}\n壞行\n'.encode("utf-8"))
    check("⑥帳檔一筆含 U+2028:讀得回來", len(rows) == 2 and rows[0]["a"] == "x\u2028y", str(rows))
    gov = root / "governance"
    gov.mkdir(exist_ok=True)
    real = root.parent / (root.name + "-gov-real")
    real.mkdir()
    (real / "drift-fixes.jsonl").write_text("", encoding="utf-8")
    fx = gov / "drift-fixes.jsonl"
    if fx.exists():
        fx.unlink()
    _os.symlink(real / "drift-fixes.jsonl", fx)
    W = V / "W.md"
    wraw = W.read_bytes()
    rc, out = _df_fix(v, "Verification/W", "3", "--kind", "c3", "--status", "pass")
    check("⑦修復帳是符號連結:寫筆記之前就擋、筆記沒動", rc == 2 and "符號連結" in out and W.read_bytes() == wraw, out)
    fx.unlink()
    (v / "Issues" / "Real.md").write_text("---\ntype: issue\nstatus: open\n---\n# R\n[[Projects/Done_計劃]]\n", encoding="utf-8")
    _os.symlink("Real.md", v / "Issues" / "Lnk.md")
    _df_commit(root, "link")
    rc, out = _df_fix(v, "Issues/Lnk", "3", "--kind", "c2", "--close", "--status", "done", "--reason", "已經修好了喔")
    check("⑧被修的筆記是符號連結:回 2、連結還在", rc == 2 and "符號連結" in out and (v / "Issues" / "Lnk.md").is_symlink(), out)
    rc, out = _df_fix(v, "Verification/W", "3", "--kind", "c3", "--status", "pass", env={"LUMOS_DRIFT_FIX_FAULT": "moved"})
    check("⑨驗證之後、記帳之前被改:回 2、不記帳", rc == 2 and "又被別人改了" in out
          and not any(x["path"].endswith("Verification/W.md") for x in _df_rows(root)), out)
    _df_commit(root, "after moved")
    (V / "Q.md").write_text((V / "Q.md").read_text(encoding="utf-8") + "未提交的一行\n", encoding="utf-8")
    rc, out = _df_fix(v, "Verification/Q", "5", "--kind", "c4")
    check("⑩c4 只列證據:筆記有未提交改動也照列、回 0", rc == 0 and "只列出、不寫檔" in out, out)
    r2 = _dr_repo()
    _nh_node(r2, "Pay", summary=_DF_PAY + "\nKEY:★INVARIANT★ 合約辛沒綁測試")
    _nh_node(r2, "Done_計劃", typ="project", folder="Projects", resp=None, status="done", summary="KEY:d")
    v2 = r2 / _DR_VAULT
    (v2 / "Verification" / "G8.md").write_text(_dr_guard_text("pass", claim="合約辛沒綁測試"), encoding="utf-8")
    _df_commit(r2, "g8", "2026-09-20")
    g8 = [f["line"] for f in _df_find(v2, "c1", "Verification/G8.md")]
    graw = (v2 / "Verification" / "G8.md").read_bytes()
    rc, out = _df_fix(v2, "Verification/G8", str(min(g8)), "--kind", "c1", "--date", "2026-09-10")
    check("⑪家節點有這條合約的正式行、但沒綁測試:回 2、不寫", g8 and rc == 2 and "綁了測試的正式行" in out
          and (v2 / "Verification" / "G8.md").read_bytes() == graw, out)
    rc, out = _df_fix(v, "Issues/K", "3", "--kind", "c2", "--close", "--status", "done", "--reason", "修好了\u2028提交 abc")
    check("⑫fix --reason 含 U+2028:回 2、不寫", rc == 2 and K.read_bytes() == kraw, out)
    r = run(v, "drift", "ack", "Issues/K", "3", "--kind", "c2", "--reason", "還沒解決\u2028等上游")
    check("⑫drift ack --reason 含 U+2028:回 2", r.returncode == 2 and not acks.exists(), r.stdout + r.stderr)
    import types as _ty, tempfile as _tf
    td = Path(_tf.mkdtemp())
    A, B = td / "A.md", td / "B.md"
    A.write_text("---\nstatus: pending\n---\n", encoding="utf-8")
    B.write_text("家節點改過了\n", encoding="utf-8")
    cx = {"path": A, "raw": A.read_bytes()}
    res = {"new": ["---", "status: pass", "---", ""], "key": "status", "check": lambda f: True, "deps": [(B, "判定當時\n".encode())]}
    err = m._drift_fix_write(_ty.SimpleNamespace(vault=td), cx, res)
    check("⑬判定依賴的家節點在寫入前被改過:不寫", err and "被改過" in err and "status: pending" in A.read_text(encoding="utf-8"), str(err))
    import unicodedata as _ud
    (td / "Issues").mkdir()
    nfd = _ud.normalize("NFD", "café.md")
    (td / "Issues" / nfd).write_text("內容\n", encoding="utf-8")
    nfc_rel = "Issues/" + _ud.normalize("NFC", "café.md")
    if (td / nfc_rel).exists():
        print("  ⚠ ⑭跳過:這個檔案系統不分 NFC/NFD(macOS),逐層找的那段走不到;Linux CI 上才驗得到")
    else:
        got = m._phys_path(td, nfc_rel)
        check("⑭索引鍵是 NFC、磁碟上是 NFD:找得到實際的檔", got.read_text(encoding="utf-8") == "內容\n", str(got))
    rc, out = _df_fix(v, "Verification/X", "3", "--kind", "c3", "--status", "pass", env={"LUMOS_DRIFT_FIX_FAULT": "verify"})
    check("⑮驗證失敗:回 2,講明 git checkout 會連同這篇之前沒提交的工具修改一起退掉", rc == 2 and "一起退掉" in out
          and "checkout --" in out, out)


def t_drift_fix_review_r2_edges():
    """代碼審 r2 折入(存量漂移改法):c4 只看換完的結果——--old 連引號一起框、行內清單、換完成了 YAML 標記都擋;
    計劃收尾「看:」那行也加引號;認得本專案真實的結案橫幅寫法;佔位字只認提示真的印過的那幾種;c1、c5 把家節點放進寫入前的比對;
    - 開頭的節點提示印成 ./ 開頭而且 drift fix 認得;git 指令用 git 裡的原樣路徑。

    翻紅釘:「看:」那行拿掉 _drift_sh → ②紅;橫幅正則改回只認 > 與 ** → ③紅;
    佔位字正則改回任意 <…> → ④紅;_drift_fix_c1 或 _drift_fix_c5 的 deps 改成空的 → ⑤紅;_drift_sh 拿掉 node 的 ./ → ⑥紅;
    _drift_fix_target 不認 ./ → ⑥fix 那格紅;_drift_git_cmd 改回索引鍵 → ⑦紅。
    """
    print("t_drift_fix_review_r2_edges")
    import shlex as _shlex, contextlib, io
    root = _df_repo()
    v = root / _DR_VAULT
    V = v / "Verification"
    (V / "Q2.md").write_text('---\ntype: verification\nstatus: pass\nvalid_under:\n  - "本工作樹(未提交)"\n  - 甲(未提交)\n---\n# Q2\n',
                             encoding="utf-8")
    (V / "Q3.md").write_text("---\ntype: verification\nstatus: pass\nvalid_under:\n  - '本工作樹(未提交)'\n---\n# Q3\n", encoding="utf-8")
    (V / "Q4.md").write_text("---\ntype: verification\nstatus: pass\nvalid_under: [本工作樹(未提交), 乙]\n---\n# Q4\n", encoding="utf-8")
    for n, first in (("B1", "> ## ✅ 已結案(2026-08-22)— 舊橫幅"), ("B2", "> ✅ **已結案(2026-09-21)**:舊橫幅"),
                     ("B3", "**★已結案(2026-09-01)★** 舊橫幅")):
        _nh_file(root, f"{_DR_VAULT}/Issues/{n}.md", f"---\ntype: issue\nstatus: open\n---\n# {n}\n\n{first}\n\n[[Projects/Done_計劃]]\n")
    _nh_file(root, f"{_DR_VAULT}/Issues/K.md", "---\ntype: issue\nstatus: open\n---\n# K\n[[Projects/Done_計劃]]\n")
    _nh_file(root, f"{_DR_VAULT}/-x.md", "---\ntype: issue\nstatus: open\n---\n# X\n[[Projects/Done_計劃]]\n")
    _nh_node(root, "Open_計劃", typ="project", folder="Projects", resp=None, status="doing", summary="KEY:o")
    _nh_file(root, f"{_DR_VAULT}/Issues/a$(touch PWNED).md", "---\ntype: issue\nstatus: open\n---\n# A\n[[Projects/Open_計劃]]\n")
    (V / "G.md").write_text(_dr_guard_text("pass"), encoding="utf-8")
    _df_commit(root, "r2 edges", "2026-09-20")
    r = run(v, "set", "Projects/Open_計劃", "status", "done")
    look = [ln.split("看:", 1)[1] for ln in r.stdout.splitlines() if "看:" in ln and "touch PWNED" in ln]
    check("②計劃收尾「看:」那行加了引號:照貼切得回同一個節點", look and _shlex.split(look[0])[2] == "Issues/a$(touch PWNED)",
          r.stdout[-600:])
    for n in ("B1", "B2", "B3"):
        rc, out = _df_fix(v, f"Issues/{n}", "3", "--kind", "c2", "--close", "--status", "done", "--reason", "這次真的修好了")
        t = (v / "Issues" / f"{n}.md").read_text(encoding="utf-8")
        check(f"③{n} 已有本專案寫法的結案橫幅:不再疊一個", rc == 0 and t.count("已結案") == 1 and "沒再加" in out, out + t)
    r = run(v, "drift", "ack", "Issues/K", "3", "--kind", "c2", "--reason", "等 Map<K,V> 泛型那支修好再結案")
    check("④理由裡有 Map<K,V> 這種真的角括號:照收", r.returncode == 0, r.stdout + r.stderr)
    m = _load_lumos_inproc()
    seen = []
    orig = m._drift_fix_write
    m._drift_fix_write = lambda env, cx, res: (seen.append([p.name for p, _b in res.get("deps", [])]), orig(env, cx, res))[1]
    try:
        buf = io.StringIO()
        ln = min(f["line"] for f in _df_find(v, "c1", "Verification/G.md"))
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            rc = m.cmd_drift_fix(m.Env(v), "Verification/G", ln, "c1",
                                 {"dry_run": False, "date": "2026-09-10", "close": False, "keep": False, "status": None,
                                  "reason": None, "by": None, "old": None, "new": None})
    finally:
        m._drift_fix_write = orig
    check("⑤c1 寫入前的比對含家節點 Pay", rc == 0 and seen and "Pay.md" in seen[0], buf.getvalue() + str(seen))
    h = m._drift_fix_hint("c2", "-x.md", 3)[0]
    check("⑥- 開頭的節點:提示印成 ./-x", _shlex.split(h)[3] == "./-x", h)
    rc, out = _df_fix(v, "./-x", "3", "--kind", "c2", "--close", "--status", "done", "--reason", "這次真的修好了")
    check("⑥drift fix 認得 ./-x", rc == 0 and "status: done" in (v / "-x.md").read_text(encoding="utf-8"), out)
    orig_g = m._git_paths_nfc
    m._git_paths_nfc = lambda r, p: ["docs/x/Issues/cafe\u0301.md"]
    try:
        g = m._drift_git_cmd({"root": str(root), "repo_rel": "docs/x/Issues/caf\u00e9.md"}, "checkout --")
    finally:
        m._git_paths_nfc = orig_g
    check("⑦git 指令用 git 裡的原樣拼法(NFD)", _shlex.split(g)[-1] == "docs/x/Issues/cafe\u0301.md", repr(g))


def t_drift_fix_review_r3_edges():
    """代碼審 r3 折入(存量漂移改法):c4 整項換掉的邊界(帶行尾註解、值跨行、冒號後沒空白的單行值);git 指令不截斷、
    加 --literal-pathspecs、路徑含控制字元不印可照貼的指令、三處印指令的接線都走原樣路徑;同名兩種 Unicode 拼法並存不動手;
    ./ 開頭一律當明確路徑、一般查找也認得;計劃收尾「看:」對 - 開頭補 ./;<src/lib> 這種真理由照收。

    翻紅釘:_drift_git_cmd 截斷或拿掉 --literal-pathspecs → ②紅;
    成功訊息改回用索引鍵 → ②接線那格紅;拿掉控制字元判斷 → ②控制字元那格紅;拿掉兩種拼法的檢查 → ③紅;
    _drift_fix_target 的 ./ 改回用檔名猜 → ④紅;Env.find 不剝 ./ → ④ context 那格紅;「看:」不帶 node=True → ⑤紅;
    佔位字正則加回「小寫/小寫」→ ⑥紅。
    """
    print("t_drift_fix_review_r3_edges")
    import shlex as _shlex, contextlib, io
    root = _df_repo()
    v = root / _DR_VAULT
    V = v / "Verification"
    (V / "C1.md").write_text('---\ntype: verification\nstatus: pass\nvalid_under:\n  - "本工作樹(未提交)" # 註解\n---\n# C1\n',
                             encoding="utf-8")
    (V / "C2.md").write_text("---\ntype: verification\nstatus: pass\nvalid_under:\n  - 本工作樹(未提交)\n    接續的一行\n---\n# C2\n",
                             encoding="utf-8")
    (V / "C3.md").write_text("---\ntype: verification\nstatus: pass\nvalid_under: a 本工作樹(未提交)\n---\n# C3\n", encoding="utf-8")
    write(v, "Verification/W2.md", 'type: verification\nstatus: pending\nplan_refs:\n  - "[[Projects/Done_計劃]]"', body="# W2\n")
    for p in ("-x.md", "Issues/-x.md"):
        _nh_file(root, f"{_DR_VAULT}/{p}", "---\ntype: issue\nstatus: open\n---\n# X\n[[Projects/Done_計劃]]\n")
    _nh_node(root, "Open_計劃", typ="project", folder="Projects", resp=None, status="doing", summary="KEY:o")
    _nh_file(root, f"{_DR_VAULT}/-y.md", "---\ntype: issue\nstatus: open\n---\n# Y\n[[Projects/Open_計劃]]\n")
    _nh_file(root, f"{_DR_VAULT}/Issues/K.md", "---\ntype: issue\nstatus: open\n---\n# K\n[[Projects/Done_計劃]]\n")
    for p in ("-d/z.md", "Issues/z.md"):
        _nh_file(root, f"{_DR_VAULT}/{p}", f"---\ntype: issue\nstatus: open\n---\n# {p}\n")
    _df_commit(root, "r3 edges")
    m = _load_lumos_inproc()
    long = "docs/" + "a" * 145 + "/" + "b" * 145 + " x.md"
    orig_p = m._git_paths_nfc
    try:
        m._git_paths_nfc = lambda r, p: [long]
        g = m._drift_git_cmd({"root": str(root), "repo_rel": "x"}, "checkout --")
        check("②長路徑不截斷、加 --literal-pathspecs", _shlex.split(g) == ["git", "--literal-pathspecs", "checkout", "--", long], g)
        m._git_paths_nfc = lambda r, p: ["docs/a\x1bb.md"]
        check("②路徑含控制字元:不印可照貼的指令", m._drift_git_cmd({"root": str(root), "repo_rel": "x"}, "checkout --") is None
              and "控制字元" in m._drift_git_hint({"root": str(root), "repo_rel": "x"}, "checkout --"), "")
        m._git_paths_nfc = lambda r, p: [f"{_DR_VAULT}/Verification/W2\u0301.md"]
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            rc = m.cmd_drift_fix(m.Env(v), "Verification/W2", 3, "c3",
                                 {"dry_run": False, "date": None, "close": False, "keep": False, "status": "pass",
                                  "reason": None, "by": None, "old": None, "new": None})
        check("②成功訊息的 git add 走 git 原樣路徑", rc == 0 and "W2\u0301.md" in buf.getvalue()
              and "git --literal-pathspecs add governance/drift-fixes.jsonl" in buf.getvalue(), buf.getvalue())
        m._git_paths_nfc = lambda r, p: ["docs/k/Issues/caf\u00e9.md", "docs/k/Issues/cafe\u0301.md"]
        err = m._drift_fix_clean_err(str(root), "docs/k/Issues/caf\u00e9.md", b"x")
        check("③同名兩種 Unicode 拼法並存:乾淨檢查擋下", err and "Unicode 拼法" in err, str(err))
    finally:
        m._git_paths_nfc = orig_p
    rc, out = _df_fix(v, "./-x", "3", "--kind", "c2", "--close", "--status", "done", "--reason", "這次真的修好了")
    check("④./-x 就是根目錄那篇,不因為 Issues/-x 同名被擋", rc == 0 and "status: done" in (v / "-x.md").read_text(encoding="utf-8")
          and "status: open" in (v / "Issues" / "-x.md").read_text(encoding="utf-8"), out)
    r = run(v, "context", "./-d/z", "--brief")
    check("④一般查找也認得 ./ 開頭:./-d/z 就是那一篇,不退回用檔名猜(沒有同名警告)", r.returncode == 0
          and "同名筆記" not in r.stderr and "-d/z" in r.stdout, r.stdout[-300:] + r.stderr[-300:])
    r = run(v, "set", "Projects/Open_計劃", "status", "done")
    look = [ln.split("看:", 1)[1] for ln in r.stdout.splitlines() if "看:" in ln and "-y" in ln]
    check("⑤計劃收尾「看:」對 - 開頭的節點補 ./", look and _shlex.split(look[0])[2] == "./-y", r.stdout[-600:])
    r = run(v, "drift", "ack", "Issues/K", "3", "--kind", "c2", "--reason", "改用 <src/lib> 的新寫法,見提交 abc123")
    check("⑥理由裡有 <src/lib> 這種路徑:照收", r.returncode == 0, r.stdout + r.stderr)


def t_drift_fix_review_r4_edges():
    """代碼審 r4 折入(存量漂移改法):./ 開頭在一般查找找不到就是找不到、不退回用檔名猜(不會寫到別篇);乾淨檢查的 git diff
    不把檔名當萬用字元;合併衝突中 git ls-files 同一路徑列好幾次算一筆;列 git 原樣路徑收成一支(guard 與 drift 共用)。

    翻紅釘:Env.find 的 explicit 找不到改回退用檔名猜 → ①紅;乾淨檢查拿掉 --literal-pathspecs → ②紅;_git_paths_nfc 不去重 → ③紅;
    _guard_raw_git_path 改回自己掃 → ④紅。
    """
    print("t_drift_fix_review_r4_edges")
    root = _df_repo()
    v = root / _DR_VAULT
    _nh_file(root, f"{_DR_VAULT}/A/z.md", "---\ntype: issue\nstatus: open\n---\n# z\n")
    _nh_file(root, f"{_DR_VAULT}/Issues/q*.md", "---\ntype: issue\nstatus: open\n---\n# Q\n[[Projects/Done_計劃]]\n")
    _nh_file(root, f"{_DR_VAULT}/Issues/qz.md", "---\ntype: issue\nstatus: open\n---\n# QZ\n")
    _df_commit(root, "r4 edges")
    az = (v / "A" / "z.md").read_bytes()
    r = run(v, "set", "./z", "status", "done")
    check("①./z 在根目錄不存在:不退回用檔名猜、A/z 沒被改", r.returncode != 0 and (v / "A" / "z.md").read_bytes() == az,
          r.stdout + r.stderr)
    qz = v / "Issues" / "qz.md"
    qz.write_text(qz.read_text(encoding="utf-8") + "別篇沒提交的改動\n", encoding="utf-8")
    rc, out = _df_fix(v, "Issues/q*", "3", "--kind", "c2", "--close", "--status", "done", "--reason", "這次真的修好了")
    check("②檔名帶 *:乾淨檢查只看這一篇,別篇沒提交的改動不會害它被擋", rc == 0
          and "status: done" in (v / "Issues" / "q*.md").read_text(encoding="utf-8"), out)
    m = _load_lumos_inproc()
    orig = m._nodehome_git
    try:
        m._nodehome_git = lambda r, *a: b"docs/k/Issues/a.md\0docs/k/Issues/a.md\0docs/k/Issues/a.md\0"
        check("③合併衝突中同一路徑列三次:算一筆", m._git_paths_nfc("x", "docs/k/Issues/a.md") == ["docs/k/Issues/a.md"], "")
        check("④guard 那支走同一個共用函式", m._guard_raw_git_path("x", "docs/k/Issues/a.md") == "docs/k/Issues/a.md", "")
        seen = []
        orig_p = m._git_paths_nfc
        m._git_paths_nfc = lambda r, p: (seen.append(p), ["docs/k/x.md"])[1]
        m._guard_raw_git_path("x", "docs/k/x.md")
        check("④_guard_raw_git_path 呼叫 _git_paths_nfc", seen == ["docs/k/x.md"], str(seen))
        m._git_paths_nfc = orig_p
    finally:
        m._nodehome_git = orig


def t_drift_fix_c5_completes_settle():
    """[S12] c5:從家節點正式行讀出測試名、只改守衛紀錄轉成 pass(跟 settle 第二步同一支算內容),不需要人給 --test;
    家節點還留著重複預告行時擋下。

    翻紅釘:c5 不走 _guard_settle_record_lines → ④紅;測試名改成要人給 → ②「取第一支」紅;拿掉家節點預告行的檢查 → ③紅;
    c5 順手改了家節點 → ②「家節點沒動」紅;_drift_fix_c5 的 deps 改成空的 → ②「比對含家節點」紅。
    """
    print("t_drift_fix_c5_completes_settle")
    import datetime
    today = datetime.date.today().isoformat()
    root = _df_repo()
    v = root / _DR_VAULT
    V = v / "Verification"
    _nh_node(root, "Pay", summary="KEY:★INVARIANT★ 大額退費要人工核可 [test:t_refund,t_extra]\n"
             "KEY:★INVARIANT★ 合約乙 [test:t_b]\nKEY:★INVARIANT-PLANNED★ 合約乙 [watch:Verification/G2] [due:2099-12-31]")
    (V / "G.md").write_text(_dr_guard_text("pending"), encoding="utf-8")
    (V / "G2.md").write_text(_dr_guard_text("pending", claim="合約乙"), encoding="utf-8")
    _df_commit(root, "c5 cases")
    pay = (v / "Systems" / "Pay.md").read_bytes()
    fs = _df_find(v, "c5", "Verification/G.md")
    check("①前置:G 是 c5(家節點已是正式行、守衛紀錄還 pending)", len(fs) == 1, str(fs))
    rc, out = _df_fix(v, "Verification/G", str(fs[0]["line"]), "--kind", "c5", "--status", "pass")
    check("①c5 不收參數", rc == 2 and "不收" in out, out)
    m = _load_lumos_inproc()
    calls, deps = [], []
    orig = m._guard_settle_record_lines
    m._guard_settle_record_lines = lambda *a, **k: (calls.append(a), orig(*a, **k))[1]
    orig_w = m._drift_fix_write
    m._drift_fix_write = lambda env, cx, res: (deps.append([p.name for p, _b in res.get("deps", [])]), orig_w(env, cx, res))[1]
    try:
        import contextlib, io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            rc = m.cmd_drift_fix(m.Env(v), "Verification/G", fs[0]["line"], "c5",
                                 {"dry_run": False, "date": None, "close": False, "keep": False, "status": None,
                                  "reason": None, "by": None, "old": None, "new": None})
    finally:
        m._guard_settle_record_lines = orig
        m._drift_fix_write = orig_w
    check("②寫入前的比對含家節點 Pay(代碼審 r2:原本拿掉這條接線測試照樣綠)", deps and "Pay.md" in deps[0], str(deps))
    t = (V / "G.md").read_text(encoding="utf-8")
    check("②轉成 pass、標籤同步、預告句改成歷史說法(日期今天)", rc == 0 and "status: pass" in t and "status/pass" in t
          and f"TEST:[{today}] 預告已轉正" in t and "做完之後跑" not in t, buf.getvalue() + t)
    check("②測試名從家節點正式行讀、好幾支取第一支並寫出來;家節點沒動", "t_refund" in buf.getvalue() and "取第一支" in buf.getvalue()
          and (v / "Systems" / "Pay.md").read_bytes() == pay, buf.getvalue())
    rows = _df_rows(root)
    check("②修復帳記下用了哪一支測試", rows and rows[-1]["kind"] == "c5" and rows[-1]["test"] == "t_refund", str(rows))
    check("②c5、c1 都消失", not _df_find(v, "c5", "Verification/G.md") and not _df_find(v, "c1", "Verification/G.md"), "")
    fs2 = _df_find(v, "c5", "Verification/G2.md")
    raw2 = (V / "G2.md").read_bytes()
    rc, out = _df_fix(v, "Verification/G2", str(fs2[0]["line"]) if fs2 else "3", "--kind", "c5")
    check("③家節點同時有預告行與正式行:回 2、說先手動刪預告行", fs2 and rc == 2 and "先手動刪掉預告行" in out
          and (V / "G2.md").read_bytes() == raw2 and (v / "Systems" / "Pay.md").read_bytes() == pay, out)
    check("④跟 settle 第二步同一支算內容(_guard_settle_record_lines)", len(calls) == 1, str(len(calls)))
