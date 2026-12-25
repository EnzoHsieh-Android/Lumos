# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_031_summary_line:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 改摘要單行的指令(Projects/改摘要單行的指令_計劃)─────────────────────────────────────────────
def _sl_vault(summary):
    """一篇 Systems/Pay,摘要給定 → (root, vault, 筆記路徑)。"""
    root = _nh_repo()
    p = _nh_node(root, "Pay", summary=summary)
    _nh_commit(root, "init")
    return root, root / "docs" / "kg-knowledge", p


def _sl_summary(p):
    lines = p.read_text(encoding="utf-8").split("\n")
    i = next(k for k, ln in enumerate(lines) if ln.startswith("summary:"))
    out = []
    for ln in lines[i + 1:]:
        if ln.startswith("  "):
            out.append(ln[2:])
        else:
            break
    return out


def _sl_today():
    import datetime as _dt
    return _dt.datetime.now(_dt.timezone.utc).astimezone().date().isoformat()


def t_summary_line_replace():
    """[改摘要單行 S1] 舊片段恰好出現一次 → 換成新片段、updated 改今天、印改前改後、其他行不動。
    翻紅釘:不改 updated → ②紅;換了第一個以外的行 → ①紅。"""
    print("t_summary_line_replace")
    _root, v, p = _sl_vault("WHY:用 A 方案 [出處:x] [因:y]\nKEY:第二條不動\nWHY:另一條 [出處:z] [因:w]")
    before = p.read_text(encoding="utf-8")
    r = run(v, "summary-line", "Systems/Pay", "用 A 方案", "改用 B 方案")
    s = _sl_summary(p)
    check("①換掉那一段、其他行不動", r.returncode == 0 and s == ["WHY:改用 B 方案 [出處:x] [因:y]", "KEY:第二條不動",
                                                          "WHY:另一條 [出處:z] [因:w]"], (r.stdout + r.stderr, s))
    check("②updated 改成今天", f"updated: {_sl_today()}" in p.read_text(encoding="utf-8"), p.read_text(encoding="utf-8")[:300])
    check("③印改前改後", "WHY:用 A 方案" in r.stdout and "WHY:改用 B 方案" in r.stdout, r.stdout)
    body_old = before.split("\n---\n", 1)[1]
    # ⑤新的那一行剛好跟另一行一模一樣:自驗照算對(代碼審 r1 正確性席 F4)
    _root2, v2, p2 = _sl_vault("KEY:甲\nKEY:乙")
    r2 = run(v2, "summary-line", "Systems/Pay", "乙", "甲")
    check("⑤新行跟另一行一樣:照改", r2.returncode == 0 and _sl_summary(p2) == ["KEY:甲", "KEY:甲"], (r2.stdout + r2.stderr, _sl_summary(p2)))
    check("④正文一字不動", p.read_text(encoding="utf-8").split("\n---\n", 1)[1] == body_old, "")
    print("  ✓ t_summary_line_replace")


def t_summary_line_ambiguous():
    """[改摘要單行 S2] 舊片段出現兩行以上或同一行兩次 → rc2 不寫、列候選行號與前 40 字;--nth 2 改第二個出現處。
    翻紅釘:對到多個時改第一個 → ①紅;--nth 數錯 → ③紅。"""
    print("t_summary_line_ambiguous")
    _root, v, p = _sl_vault("RULE:甲 [依據:人] [since:2026-01-01] [retire:人裁] [until:2027-01-01]\n"
                           "RULE:乙 [依據:人] [since:2026-01-01] [retire:人裁] [until:2027-01-01]")
    before = p.read_text(encoding="utf-8")
    r = run(v, "summary-line", "Systems/Pay", "[依據:人]", "[依據:外部]")
    out = r.stdout + r.stderr
    check("①對到兩行:rc2、檔不動、列出兩個候選", r.returncode == 2 and p.read_text(encoding="utf-8") == before
          and "RULE:甲" in out and "RULE:乙" in out and "--nth" in out, out)
    _root, v, p = _sl_vault("KEY:同一行 xx 兩次 xx")
    before = p.read_text(encoding="utf-8")
    r = run(v, "summary-line", "Systems/Pay", "xx", "yy")
    check("②同一行出現兩次:rc2、檔不動", r.returncode == 2 and p.read_text(encoding="utf-8") == before, r.stdout + r.stderr)
    r = run(v, "summary-line", "Systems/Pay", "xx", "yy", "--nth", "2")
    check("③--nth 2:換第二個出現處", r.returncode == 0 and _sl_summary(p) == ["KEY:同一行 xx 兩次 yy"], (r.stdout + r.stderr, _sl_summary(p)))
    r = run(v, "summary-line", "Systems/Pay", "yy", "zz", "--nth", "3")
    check("④--nth 超出範圍:rc2", r.returncode == 2, r.stdout + r.stderr)
    print("  ✓ t_summary_line_ambiguous")


def t_summary_line_rejects():
    """[改摘要單行 S3] 找不到、舊片段空或含換行、新片段含換行、節點不存在 → rc2 不寫。翻紅釘:不擋空的舊片段 → ①-④紅。"""
    print("t_summary_line_rejects")
    _root, v, p = _sl_vault("KEY:一條 [x]\nKEY:另一條")
    before = p.read_text(encoding="utf-8")
    for args, why, say in ((("找不到的字", "新"), "找不到", "摘要裡找不到"), (("", "新"), "舊片段空", "不能是空的"),
                           (("一條\nKEY", "新"), "舊片段含換行", "不能含換行"), (("一條", "新\n行"), "新片段含換行", "不能含換行")):
        r = run(v, "summary-line", "Systems/Pay", *args)
        check(f"①-④{why}:rc2、檔不動、講原因", r.returncode == 2 and p.read_text(encoding="utf-8") == before
              and say in r.stdout + r.stderr, r.stdout + r.stderr)
    r = run(v, "summary-line", "Systems/不存在", "a", "b")
    check("⑤節點不存在:rc2、講找不到那篇(共用的近名候選訊息)", r.returncode == 2
          and "找不到叫「Systems/不存在」的筆記" in r.stdout + r.stderr, r.stdout + r.stderr)
    for bad in ("\r", "\x85", "\u2028", "\x0b"):
        r = run(v, "summary-line", "Systems/Pay", "一條", f"新{bad}行")
        check(f"⑥新片段含換行類字元 {bad!r}:rc2、檔不動", r.returncode == 2 and p.read_text(encoding="utf-8") == before
              and "不能含換行" in r.stdout + r.stderr, r.stdout + r.stderr)
    r = run(v, "summary-line", "Systems/Pay", "一條", "一條")
    check("⑦新舊片段相同:rc2、講沒有要改的", r.returncode == 2 and p.read_text(encoding="utf-8") == before
          and "沒有要改的" in r.stdout + r.stderr, r.stdout + r.stderr)
    print("  ✓ t_summary_line_rejects")


def t_summary_line_continuation():
    """[改摘要單行 S5] 目標行屬於跨多個實體行的條目(第一行或續行)→ rc2、檔不動、講不支援續行。翻紅釘:不擋續行 → ①紅。"""
    print("t_summary_line_continuation")
    _root, v, p = _sl_vault("RULE:要人簽 [依據:人] [since:2026-09-01]\n  [retire:when-file:src/a.py]\nKEY:別條")
    before = p.read_text(encoding="utf-8")
    for frag in ("要人簽", "src/a.py"):
        r = run(v, "summary-line", "Systems/Pay", frag, "改")
        check(f"①續行條目({frag}):rc2、檔不動、講續行", r.returncode == 2 and p.read_text(encoding="utf-8") == before
              and "續行" in r.stdout + r.stderr, r.stdout + r.stderr)
    r = run(v, "summary-line", "Systems/Pay", "KEY:別條", "KEY:別條改過")
    check("②同一篇單行的條目照改", r.returncode == 0 and "KEY:別條改過" in _sl_summary(p), r.stdout + r.stderr)
    print("  ✓ t_summary_line_continuation")


def t_summary_line_delete():
    """[改摘要單行 S4] 換完只剩空白 → 拿掉那一行;摘要因此變空 → rc2 不寫。翻紅釘:留下空行 → ①紅。"""
    print("t_summary_line_delete")
    _root, v, p = _sl_vault("KEY:留著\nKEY:要刪的這一條")
    r = run(v, "summary-line", "Systems/Pay", "KEY:要刪的這一條", "")
    check("①整行刪光:拿掉那一行", r.returncode == 0 and _sl_summary(p) == ["KEY:留著"], (r.stdout + r.stderr, _sl_summary(p)))
    before = p.read_text(encoding="utf-8")
    r = run(v, "summary-line", "Systems/Pay", "KEY:留著", "")
    check("②刪完摘要會空:rc2、檔不動", r.returncode == 2 and p.read_text(encoding="utf-8") == before, r.stdout + r.stderr)
    print("  ✓ t_summary_line_delete")


def t_summary_line_verify():
    """[改摘要單行 S6] 寫入自驗失敗 → rc2、原檔不動;--dry-run 只印不寫;成功後提示 lint 那一篇。
    翻紅釘:不走 atomic_write_verify(直接寫)→ ①紅。"""
    print("t_summary_line_verify")
    import io, contextlib
    m = _load_lumos_inproc()
    _root, v, p = _sl_vault("KEY:正常的一條\nKEY:別條")
    before = p.read_text(encoding="utf-8")
    orig = m.atomic_write_verify

    def _boom(*a, **k):
        raise m.WriteBlocked("測試:自驗失敗")
    m.atomic_write_verify = _boom
    buf, old_argv = io.StringIO(), sys.argv
    sys.argv = ["lumos", "--vault", str(v), "summary-line", "Systems/Pay", "正常的一條", "改過的一條"]
    try:
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            rc = m._cli()
    finally:
        m.atomic_write_verify, sys.argv = orig, old_argv
    check("①寫入自驗失敗:rc2、原檔不動", rc == 2 and p.read_text(encoding="utf-8") == before, buf.getvalue())
    r = run(v, "summary-line", "Systems/Pay", "正常的一條", "改過的一條", "--dry-run")
    check("②--dry-run:印改後、檔不動", r.returncode == 0 and "改過的一條" in r.stdout and p.read_text(encoding="utf-8") == before,
          r.stdout + r.stderr)
    r = run(v, "summary-line", "Systems/Pay", "正常的一條", "改過的一條")
    check("③成功後提示 lint 那一篇", r.returncode == 0 and "lumos lint Systems/Pay" in r.stdout, r.stdout)
    print("  ✓ t_summary_line_verify")


# ── 筆記 updated 落後:健檢列出加一鍵修(Projects/提交時自動更新筆記日期_計劃)────────────────────────
def _us_today():
    import datetime as _dt
    return _dt.datetime.now(_dt.timezone.utc).astimezone().date().isoformat()


def _us_repo():
    """兩篇筆記都寫 updated 2026-09-11、今天提交(→ 落後);一篇沒有 updated 欄。→ (root, vault)。"""
    root = _nh_repo()
    _nh_node(root, "Pay", summary="KEY:a")
    _nh_node(root, "Ship", summary="KEY:b")
    nou = root / "docs" / "kg-knowledge" / "Systems" / "NoDate.md"
    nou.write_text("---\ntype: system\nstatus: doing\nsummary: |-\n  KEY:c\n---\n# NoDate\n", encoding="utf-8")
    _nh_commit(root, "init")
    return root, root / "docs" / "kg-knowledge"


def _us_updated(vault, rel):
    import re as _re
    m = _re.search(r"^updated: (\S+)$", (vault / rel).read_text(encoding="utf-8"), _re.M)
    return m.group(1) if m else None


def t_doctor_updated_stale():
    """[updated 落後 S1] updated 早於 git 上最後一次提交日期 → doctor 印筆數與那幾篇、附 lumos updated-sync --stale;
    都沒落後 → 不印。翻紅釘:doctor 不接 _updated_stale_notes → ①紅。"""
    print("t_doctor_updated_stale")
    root, v = _us_repo()
    r = run(v, "doctor")
    out = r.stdout + r.stderr
    check("①兩篇落後:印筆數、例子、指令", "updated 落後" in out and "2 篇" in out and "Systems/Pay" in out
          and "lumos updated-sync --stale" in out, out[-1200:])
    for n in ("Pay", "Ship"):
        p = v / "Systems" / f"{n}.md"
        p.write_text(p.read_text(encoding="utf-8").replace("updated: 2026-09-11", f"updated: {_us_today()}"), encoding="utf-8")
    _nh_commit(root, "bump")
    r = run(v, "doctor")
    check("②都改成今天後:不印", "updated 落後" not in r.stdout + r.stderr, (r.stdout + r.stderr)[-800:])
    # ③淺複製(只有最近一個提交):日期表全變同一天、判不準 → 不印(代碼審 r1 正確性席 F1)
    import subprocess as _sp
    root, v = _us_repo()
    (root / "README.md").write_text("x\n")
    _nh_commit(root, "later")
    sh = Path(tempfile.mkdtemp(prefix="gctl-us-shallow-")) / "c"
    _sp.run(["git", "clone", "-q", "--depth", "1", f"file://{root}", str(sh)], capture_output=True)
    r = run(sh / "docs" / "kg-knowledge", "doctor")
    check("③淺複製:不印 updated 落後", "updated 落後" not in r.stdout + r.stderr, (r.stdout + r.stderr)[-600:])
    r = run(sh / "docs" / "kg-knowledge", "updated-sync", "--stale", "--dry-run")
    check("③淺複製:--stale 沒有要改的", "會改" not in r.stdout, r.stdout + r.stderr)
    # ④只落後一天(跨午夜才提交):不算(代碼審 r1 正確性席 F3)
    import datetime as _dt, os as _os
    root, v = _us_repo()
    y = (_dt.date.fromisoformat(_us_today()) - _dt.timedelta(days=1)).isoformat()
    for n in ("Pay", "Ship"):
        q = v / "Systems" / f"{n}.md"
        q.write_text(q.read_text(encoding="utf-8").replace("updated: 2026-09-11", f"updated: {y}"), encoding="utf-8")
    _nh_git(root, "add", "-A")
    _sp.run(["git", "-C", str(root), "commit", "-qm", "y"], capture_output=True, env=dict(_os.environ, GIT_COMMITTER_DATE=f"{_us_today()}T12:00:00"))
    r = run(v, "doctor")
    check("④updated 只比 git 日期早一天:不算落後", "updated 落後" not in r.stdout + r.stderr, (r.stdout + r.stderr)[-600:])
    print("  ✓ t_doctor_updated_stale")


def t_updated_sync_stale():
    """[updated 落後 S2] updated-sync --stale → 落後的每篇改成今天、其他欄位與正文不動;沒有 updated 欄的不加;已是今天的跳過。
    翻紅釘:改成 git 日期而非今天 → ①紅;沒有 updated 也加 → ③紅。"""
    print("t_updated_sync_stale")
    _root, v = _us_repo()
    before = (v / "Systems" / "Pay.md").read_text(encoding="utf-8")
    r = run(v, "updated-sync", "--stale")
    check("①兩篇改成今天", r.returncode == 0 and _us_updated(v, "Systems/Pay.md") == _us_today()
          and _us_updated(v, "Systems/Ship.md") == _us_today(), r.stdout + r.stderr)
    after = (v / "Systems" / "Pay.md").read_text(encoding="utf-8")
    check("②只動 updated 那一行", [ln for ln in before.split("\n") if not ln.startswith("updated:")]
          == [ln for ln in after.split("\n") if not ln.startswith("updated:")], after[:300])
    check("③沒有 updated 欄的不加(--stale 本來就不挑它)", _us_updated(v, "Systems/NoDate.md") is None,
          (v / "Systems" / "NoDate.md").read_text())
    r = run(v, "updated-sync", "Systems/NoDate")
    check("③b直接指定沒有 updated 欄的那篇:跳過、不加", r.returncode == 0 and "沒有 updated 欄或是空的" in r.stdout
          and _us_updated(v, "Systems/NoDate.md") is None, r.stdout + r.stderr)
    r = run(v, "updated-sync", "--stale")
    check("④再跑一次(都已是今天、但還沒提交):照樣改成今天、不報錯", r.returncode == 0, r.stdout + r.stderr)
    print("  ✓ t_updated_sync_stale")


def t_updated_sync_nodes():
    """[updated 落後 S3] 指定節點只改那一篇;找不到的走近名候選、rc 非 0、其他照改;--dry-run 只印不寫。
    翻紅釘:找不到就整批停 → ②紅;--dry-run 照寫 → ③紅。"""
    print("t_updated_sync_nodes")
    _root, v = _us_repo()
    r = run(v, "updated-sync", "Systems/Pay")
    check("①只改指定那篇", r.returncode == 0 and _us_updated(v, "Systems/Pay.md") == _us_today()
          and _us_updated(v, "Systems/Ship.md") == "2026-09-11", r.stdout + r.stderr)
    r = run(v, "updated-sync", "Systems/不存在", "Systems/Ship")
    check("②找不到的走近名候選、rc 非 0、其他照改", r.returncode != 0 and "找不到叫「Systems/不存在」的筆記" in r.stdout + r.stderr
          and _us_updated(v, "Systems/Ship.md") == _us_today(), r.stdout + r.stderr)
    _root, v = _us_repo()
    r = run(v, "updated-sync", "--stale", "--dry-run")
    check("③--dry-run:印會改哪幾篇、不寫", r.returncode == 0 and "Systems/Pay" in r.stdout
          and _us_updated(v, "Systems/Pay.md") == "2026-09-11", r.stdout + r.stderr)
    r = run(v, "updated-sync")
    check("④沒給節點也沒給 --stale:rc2", r.returncode == 2, r.stdout + r.stderr)
    # ⑤一篇寫入時丟例外:其他照改、rc 非 0(代碼審 r2 回歸席 F1)
    m = _load_lumos_inproc()
    import io, contextlib
    _root2, v2 = _us_repo()
    orig = m.cmd_set

    def _boom(env, rel, key, value):
        if rel.endswith("Pay.md"):
            raise RuntimeError("測試:寫入失敗")
        return orig(env, rel, key, value)
    m.cmd_set = _boom
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            rc = m.cmd_updated_sync(m.Env(v2), ["Systems/Pay", "Systems/Ship"])
    finally:
        m.cmd_set = orig
    check("⑤一篇丟例外:其他照改、rc 非 0、講原因", rc != 0 and _us_updated(v2, "Systems/Ship.md") == _us_today()
          and "測試:寫入失敗" in buf.getvalue(), buf.getvalue())
    # ⑥updated 是不存在的日期:當成落後列出(代碼審 r2 回歸席 F2)
    _root3, v3 = _us_repo()
    q = v3 / "Systems" / "Pay.md"
    q.write_text(q.read_text(encoding="utf-8").replace("updated: 2026-09-11", "updated: 2026-02-30"), encoding="utf-8")
    _nh_commit(_root3, "bad date")
    r = run(v3, "updated-sync", "--stale", "--dry-run")
    check("⑥updated 是不存在的日期:列成要改", "會改 Systems/Pay" in r.stdout, r.stdout + r.stderr)
    print("  ✓ t_updated_sync_nodes")


def _rt_events(root):
    return [e for e in _ns_gov(root) if e.get("gate") == "drift-check" and e.get("check") == "retire"]


def _rt_inproc(m, root, base, tip, **patch):
    """行程內跑 cmd_drift_check,暫換模組常數 → (rc, 輸出)。"""
    import io, contextlib
    old = {k: getattr(m, k) for k in patch}
    for k, v in patch.items():
        setattr(m, k, v)
    buf = io.StringIO()
    try:
        with contextlib.redirect_stderr(buf), contextlib.redirect_stdout(buf):
            rc = m.cmd_drift_check(repo=str(root), diff_range=f"{base}..{tip}")
    finally:
        for k, v in old.items():
            setattr(m, k, v)
    return rc, buf.getvalue()


def t_slots_retire_followups():
    """撤除條件第 2 步代碼審 r1、r2 的修正:欄位寫在續行的 RULE 表態記整條(改續行條件舊表態失效、續行不同的兩條不互相放行);
    自己一個截止時間;沒寫 retire 照總開關;doctor 講比總開關鬆的設定;有事才記帳、放行不寫。
    翻紅釘:_drift_ack_text 只記實體行 → ①b①c紅;_retire_lines 給實體行 → ①紅;_drift_retire_config 預設寫死 block → ③③b紅;
    撤除條件改回吃核心剩下的時間 → ②b紅;_drift_gate_doctor_lines 不接 _drift_retire_doctor_lines → ④紅;
    記帳改成每次都記 → ⑤紅;rt_mode 不看 gate=off → ③c紅;推送不印 rt_warns → ③b紅;逾時訊息不分 kind → ②c紅。"""
    import json as _j
    m = _load_lumos_inproc()
    head = "RULE:要人簽 [依據:人] [since:2026-09-01]"
    ca, cb = "  [retire:when-file:src/a.py]", "  [retire:when-file:src/b.py]"
    # ①欄位寫在續行:擋 → 表態整條 → 放行
    root = _dr_repo()
    base = _rt_push(root, [head, ca], msg="rule")
    tip = _rt_push(root, [head, ca], files=("src/a.py",), msg="add file")
    rc, out = _dr(root, "check", "--diff", f"{base}..{tip}")
    check("①續行 RULE 先擋、帶表態段的指令", rc == 1 and head in out and "不改就留著並表態" in out
          and "lumos drift ack <節點> <行號> --kind retire" in out, out[-700:])
    arc, tip2 = _rt_ack(root, _rt_line(root, head))
    rc, out = _dr(root, "check", "--diff", f"{base}..{tip2}")
    check("①表態之後放行", arc == 0 and rc == 0 and "撤除條件成立" not in out, out[-500:])
    # ①b表態後把續行條件改成另一個已成立的:舊表態失效、照擋
    _nh_file(root, "src/c.py", "x = 1\n")
    tip3 = _rt_push(root, [head, "  [retire:when-file:src/c.py]"], msg="change cond")
    rc, out = _dr(root, "check", "--diff", f"{base}..{tip3}")
    check("①b改了續行條件,舊表態不算數", rc == 1 and "撤除條件成立" in out, out[-500:])
    # ①c第一行相同、續行條件不同的兩條:表態一條,另一條照擋
    root = _dr_repo()
    base = _rt_push(root, [head, ca, head, cb], msg="rules")
    tip = _rt_push(root, [head, ca, head, cb], files=("src/a.py", "src/b.py"), msg="add files")
    _arc, tip2 = _rt_ack(root, _rt_line(root, head, 1))
    rc, out = _dr(root, "check", "--diff", f"{base}..{tip2}")
    check("①c表態一條,第一行相同的另一條照擋", rc == 1 and out.count("[retire RULE") == 1, out[-600:])
    # ②預算用完:只列出不擋;②b核心用光時間,撤除條件照樣判得出(自己一個截止時間)
    rule = head + " [retire:when-file:src/new.py]"
    root = _dr_repo()
    base = _rt_push(root, [rule], msg="rule")
    tip = _rt_push(root, [rule], files=("src/new.py",), msg="add file")
    rc, out = _rt_inproc(m, root, base, tip, _DRIFT_RETIRE_BUDGET_SEC=-1)
    check("②預算用完只列出不擋", rc == 0 and "判不了(只列出,不擋)" in out and "撤除條件成立了" not in out, out[-600:])
    _rc, out = _rt_inproc(m, root, base, tip, _DRIFT_BUDGET_SEC=-1)
    check("②b核心用光時間,撤除條件照樣判出成立", "撤除條件成立了" in out, out[-600:])
    # ②c逾時訊息寫撤除條件、不寫回頭條件
    vr = "docs/kg-knowledge"
    tenv = m._drift_tree_env(root, tip, vr)
    _must, _l, unk = m._drift_probe_check(root, base, tip, vr, tenv, deadline=0, extract=m._retire_lines, kind="retire")
    check("②c逾時訊息寫 RULE 撤除條件", unk and all("RULE 撤除條件" in u and "回頭條件" not in u for u in unk), str(unk))
    # ③總開關 warn、retire 沒寫:跟著 warn;③b retire 寫壞:照總開關 warn、推送時印提醒;③c gate=off、retire=block:不跑
    for cfg, want_rc, want_hit, want_warn, tag in (
            ({"drift_check": {"gate": "warn"}}, 0, True, False, "③gate=warn、retire 沒寫:只提醒不擋"),
            ({"drift_check": {"gate": "warn", "retire": "nope"}}, 0, True, True, "③b retire 寫壞:照總開關 warn、印提醒"),
            ({"drift_check": {"gate": "off", "retire": "block"}}, 0, False, False, "③c gate=off:retire=block 也不跑")):
        root = _dr_repo(cfg=cfg)
        base = _rt_push(root, [rule], msg="rule")
        tip = _rt_push(root, [rule], files=("src/new.py",), msg="add file")
        rc, out = _dr(root, "check", "--diff", f"{base}..{tip}")
        check(tag, rc == want_rc and ("撤除條件成立" in out) == want_hit
              and (("提醒:drift_check.retire" in out) == want_warn), out[-500:])
    # ④doctor:比總開關鬆、寫錯值才講
    for cfg, want in (({"drift_check": {"retire": "off"}}, "是 off"), ({"drift_check": {"retire": "warn"}}, "是 warn"),
                      ({"drift_check": {"retire": "nope"}}, "沒讀懂"), ({"drift_check": {"gate": "warn", "retire": "warn"}}, None),
                      ({"drift_check": {"gate": "off", "retire": "off"}}, None), ({}, None)):
        d = Path(tempfile.mkdtemp(prefix="gctl-rt-doc-"))
        (d / ".lumos").mkdir()
        (d / ".lumos" / "config.json").write_text(_j.dumps(cfg))
        hit = [x for x in m._drift_gate_doctor_lines(d) if "RULE 撤除條件" in x]
        check(f"④doctor {cfg}:" + (f"講「{want}」" if want else "不講撤除條件"),
              (want is None and not hit) or (want is not None and any(want in x for x in hit)), str(hit))
    # ⑤放行不寫帳;成立時一筆、帶條數與頂端、起點
    root = _dr_repo()
    base = _rt_push(root, [rule], msg="rule")
    tip = _rt_push(root, [rule, "WHY:無關 [出處:a] [因:b]"], msg="same")
    rc, _out = _dr(root, "check", "--diff", f"{base}..{tip}")
    check("⑤沒成立、沒判不了:不寫帳", rc == 0 and not _rt_events(root), str(_rt_events(root))[-300:])
    tip = _rt_push(root, [rule], files=("src/new.py",), msg="add file")
    rc, _out = _dr(root, "check", "--diff", f"{base}..{tip}")
    ev = _rt_events(root)
    check("⑤成立:一筆 blocked、帶 handle/listed、頂端與起點", rc == 1 and len(ev) == 1 and ev[0].get("kind") == "blocked"
          and ev[0].get("handle") == 1 and ev[0].get("listed") == 0 and ev[0].get("head_sha") == tip
          and ev[0].get("base_sha") == base, str(ev)[-500:])
    print("  ✓ t_slots_retire_followups")


def t_slots_doctor_reminders():
    """[S13] doctor 的格子過期提醒:[被取代:] 一跳(S17)、度量(S18)、FACT 確認週期(S19)提醒且不計入問題數;已作廢的行不提醒;
    --ci 不跑一跳與度量;drift scan 列出撤除條件現在已成立、不列已作廢、已表態的不算要處理。
    翻紅釘:_slot_replacement_dead 不查決策 valid → ①紅;_doctor_metric_lines 拿掉暖機那道 → ③紅、拿掉閘 off 那道 → ③紅;
    _doctor_fact_recheck_lines 不跳過作廢 → ⑤紅;run_doctor 的 S17 不看 ci → ⑥紅;cmd_drift_scan 不跑 retire → ⑦紅。"""
    import json as _j, datetime as _dt
    m = _load_lumos_inproc()
    # ①[被取代:] 一跳
    v = mkvault()
    write(v, "Systems/Live.md", "type: system\nstatus: doing\ndecisions:\n  - id: d1\n    content: 現行\n    valid: true\n"
          "  - id: d2\n    content: 翻案了\n    valid: false\nsummary: |-\n  KEY:x", body="# L\n")
    write(v, "Systems/Old.md", "type: system\nstatus: superseded\nsummary: |-\n  KEY:x", body="# O\n")
    sup = " [status:superseded]"
    write(v, "Systems/R.md", "type: system\nstatus: doing\nsummary: |-\n"
          f"  WHY:甲指不存在 [出處:a] [因:b]{sup} [被取代:[[Systems/Nope]]]\n"
          f"  WHY:乙指作廢節點 [出處:a] [因:b]{sup} [被取代:[[Systems/Old]]]\n"
          f"  WHY:丙指沒有的決策 [出處:a] [因:b]{sup} [被取代:Systems/Live.md#d9]\n"
          f"  WHY:丁指翻案決策 [出處:a] [因:b]{sup} [被取代:Systems/Live#d2]\n"
          f"  WHY:戊指現行決策 [出處:a] [因:b]{sup} [被取代:Systems/Live.md#d1]\n"
          f"  WHY:己指現行節點 [出處:a] [因:b]{sup} [被取代:[[Systems/Live]]]\n"
          f"  WHY:庚無接手 [出處:a] [因:b]{sup} [被取代:無 限制自然消失]", body="# R\n")
    env = m.Env(v)
    lines = m._doctor_replacement_lines(env)
    txt = "\n".join(lines)
    check("①指不存在、作廢節點、沒有的決策、翻案決策各列一條", len(lines) == 4 and "Nope" in txt and "Old" in txt
          and "d9" in txt and "d2" in txt, txt)
    check("①指現行決策、現行節點、無接手的不列", all(x not in txt for x in ("#d1]", "[[Systems/Live]]", "無 限制")), txt)
    # ②S17 接進 doctor、不計入問題數;--ci 不跑
    r = run(v, "doctor", "--verbose")
    seg = r.stdout.split("[S17]")[1].split("\n[")[0] if "[S17]" in r.stdout else ""
    check("②doctor S17 列出", "4 處 [被取代:]" in seg, seg[-400:])
    v0 = mkvault()
    write(v0, "Systems/R.md", "type: system\nstatus: doing\nsummary: |-\n  WHY:x [出處:a] [因:b]", body="# R\n")
    r0 = run(v0, "doctor")
    check("②不計入問題數(rc 跟沒有這些行時一樣)", r.returncode == r0.returncode, f"{r.returncode} vs {r0.returncode}")
    rc = run(v, "doctor", "--ci")
    seg = rc.stdout.split("[S17]")[1].split("\n[")[0] if "[S17]" in rc.stdout else ""
    check("⑥--ci 不跑 S17", "--ci 不跑" in seg and "處 [被取代:]" not in seg, seg[-300:])
    # ③度量:成立才列;暖機、since 不滿、閘 off、作廢、不成立都不列
    now = _dt.datetime(2026, 10, 2, 12, 0, tzinfo=_dt.timezone.utc)

    def gl(vault, evs):
        (vault.parent / ".governance-log.jsonl").write_text(
            "".join(_j.dumps({"ts": t, "gate": g, "kind": k}) + "\n" for t, g, k in evs), encoding="utf-8")
    old = [("2026-07-01T00:00:00+00:00", "note-shape", "blocked"), ("2026-07-02T00:00:00+00:00", "doctor-run", "ran")]   # 暖機要兩筆舊紀錄
    recent = [(f"2026-09-{d:02d}T00:00:00+00:00", "note-shape", "blocked") for d in range(20, 26)]
    rules = ("  RULE:甲該撤 [依據:人] [since:2026-06-01] [retire:度量 note-shape.blocked >= 5 近4週]\n"
             "  RULE:乙沒到 [依據:人] [since:2026-06-01] [retire:度量 note-shape.blocked >= 50 近4週]\n"
             "  RULE:丙太新 [依據:人] [since:2026-09-25] [retire:度量 note-shape.blocked >= 5 近4週]\n"
             "  RULE:丁作廢 [依據:人] [since:2026-06-01] [retire:度量 note-shape.blocked >= 5 近4週] [status:superseded] [被取代:無 x]\n")
    v = mkvault()
    write(v, "Systems/M.md", "type: system\nstatus: doing\nsummary: |-\n" + rules, body="# M\n")
    gl(v, old + recent)
    got = m._doctor_metric_lines(m.Env(v), v.parent, now=now)
    check("③成立的列出(6 筆 >= 5),沒到、since 不滿 4 週、作廢的不列", len(got) == 1 and "甲該撤" in got[0] and "6 筆" in got[0],
          str(got))
    gl(v, recent)
    check("③暖機:帳裡最舊一筆不早於 4 週前,不判", m._doctor_metric_lines(m.Env(v), v.parent, now=now) == [], "")
    gl(v, old + recent)
    (v.parent / ".lumos").mkdir(exist_ok=True)
    (v.parent / ".lumos" / "config.json").write_text(_j.dumps({"note_shape": {"gate": "off"}}))
    check("③閘目前是 off,不判", m._doctor_metric_lines(m.Env(v), v.parent, now=now) == [], "")
    # ④⑤FACT 確認週期
    facts = ("  FACT:甲逾期 [來源:生產] [confirmed:2026-08-01] [recheck:30天]\n"
             "  FACT:乙照來源預設逾期 [來源:人工] [confirmed:2026-01-01]\n"
             "  FLOW:丙還在週期內 [來源:部署] [confirmed:2026-09-20]\n"
             "  FACT:丁沒寫確認 [來源:生產]\n"
             "  FACT:戊作廢 [來源:生產] [confirmed:2020-01-01] [status:superseded] [被取代:無 x]\n"
             "  DEP:己週期寫錯 [來源:外部] [confirmed:2026-09-30] [recheck:兩週]\n")
    v = mkvault()
    write(v, "Systems/F.md", "type: system\nstatus: doing\nsummary: |-\n" + facts, body="# F\n")
    got = m._doctor_fact_recheck_lines(m.Env(v), _dt.date(2026, 10, 2))
    txt = "\n".join(got)
    check("④逾期(recheck 與來源預設)列出、週期內與沒寫確認的不列", "甲逾期" in txt and "乙照來源預設逾期" in txt
          and "丙" not in txt and "丁" not in txt, txt)
    check("④週期寫錯提醒一次、照來源預設", "[recheck:兩週] 寫不成週期" in txt and "90 天" in txt, txt)
    check("⑤作廢的不判", "戊" not in txt, txt)
    r = run(v, "doctor", "--ci")
    check("④S19 在 --ci 也跑", "[S19]" in r.stdout and "條現況句超過確認週期" in r.stdout, r.stdout[-600:])
    # ⑦drift scan 列出撤除條件現在已成立;已作廢不列;已表態的不算要處理
    root = _dr_repo()
    rule = "RULE:要人簽 [依據:人] [since:2026-09-01] [retire:when-file:src/new.py]"
    rule2 = "RULE:另一條 [依據:人] [since:2026-09-01] [retire:when-file:src/new.py]"
    dead = rule.replace("要人簽", "已作廢") + " [status:superseded] [被取代:無 x]"
    _rt_push(root, [rule, rule2, dead], files=("src/new.py",), msg="rules")
    _arc, _tip = _rt_ack(root, _rt_line(root, rule2))
    vault = root / "docs" / "kg-knowledge"
    r = _dr_scan(vault)
    fs = [f for f in r if isinstance(f, dict) and f.get("kind") == "retire"] if isinstance(r, list) else []
    check("⑦scan 列出撤除條件已成立的 RULE,已作廢的不列", any("要人簽" in f["text"] and not f["acked"] for f in fs)
          and not any("已作廢" in f["text"] for f in fs), str(fs)[-500:])
    check("⑦已表態的標已表態", any("另一條" in f["text"] and f["acked"] for f in fs), str(fs)[-500:])
    print("  ✓ t_slots_doctor_reminders")


def t_slots_doctor_reminders_edges():
    """筆記格子第 3 步代碼審 r1 折入的邊角:S17 只看作廢行、[[X#dN]] 也查決策;S18 重驗寫法(超大週數、拼錯閘名列成提醒、不崩)、
    五種比較、naive 時間、出界時間只跳那一行、lint-new 關掉認得、--ci 不跑;S19 週與月;輸出清控制字元;檔尾截斷;S16 接回續行。
    翻紅釘:_doctor_replacement_lines 不看作廢 → ①紅;_doctor_metric_lines 不重驗 → ②紅(崩);_metric_gate_off 取 gate 鍵 → ④紅;
    _gov_metric_events 的 astimezone 拿出 try → ⑤紅;週改成 1 天 → ⑦紅;拿掉 _esc_clean → ⑧紅;_gov_tail_bytes 不丟頭一行 → ⑨紅;
    S16 不接續行 → ⑩紅。"""
    import json as _j, datetime as _dt
    m = _load_lumos_inproc()
    sup = " [status:superseded]"
    # ①S17 只看作廢行;[[X#dN]] 也查決策
    v = mkvault()
    write(v, "Systems/Live.md", "type: system\nstatus: doing\ndecisions:\n  - id: d1\n    content: 現行\n    valid: true\n"
          "  - id: d2\n    content: 翻案了\n    valid: false\nsummary: |-\n  KEY:x", body="# L\n")
    write(v, "Systems/R.md", "type: system\nstatus: doing\nsummary: |-\n"
          "  WHY:說明 [被取代:] 這個鍵怎麼用 [出處:a] [因:b]\n"
          "  WHY:舉例沒作廢 [被取代:[[Systems/Nope]]] 只是寫法示範 [出處:a] [因:b]\n"
          f"  WHY:連結帶翻案決策 [出處:a] [因:b]{sup} [被取代:[[Systems/Live#d2]]]\n"
          f"  WHY:連結帶現行決策 [出處:a] [因:b]{sup} [被取代:[[Systems/Live#d1|看這裡]]]", body="# R\n")
    lines = m._doctor_replacement_lines(m.Env(v))
    check("①沒標作廢的散文提到鍵名不列;[[X#d2]] 翻案列出、[[X#d1|別名]] 不列", len(lines) == 1 and "d2" in lines[0], str(lines))
    # ②S18 重驗寫法:超大週數與拼錯閘名列成提醒、不崩;③五種比較
    now = _dt.datetime(2026, 10, 2, 12, 0, tzinfo=_dt.timezone.utc)
    v = mkvault()
    rules = ("  RULE:甲超大 [依據:人] [since:2026-06-01] [retire:度量 note-shape.blocked < 1 近99999999999週]\n"
             "  RULE:乙拼錯 [依據:人] [since:2026-06-01] [retire:度量 nosuchgate.blocked == 0 近4週]\n"
             "  RULE:丙小於等於 [依據:人] [since:2026-06-01] [retire:度量 note-shape.blocked <= 6 近4週]\n"
             "  RULE:丁等於 [依據:人] [since:2026-06-01] [retire:度量 note-shape.blocked == 6 近4週]\n"
             "  RULE:戊大於 [依據:人] [since:2026-06-01] [retire:度量 note-shape.blocked > 6 近4週]\n"
             "  RULE:己小於 [依據:人] [since:2026-06-01] [retire:度量 note-shape.blocked < 6 近4週]\n")
    write(v, "Systems/M.md", "type: system\nstatus: doing\nsummary: |-\n" + rules, body="# M\n")
    evs = ["2026-07-01T00:00:00+00:00"] + [f"2026-09-{d:02d}T00:00:00" for d in range(20, 26)]   # 近 6 筆不帶時區
    bad = ['{"ts": "9999-12-31T23:59:59", "gate": "note-shape", "kind": "blocked"}', "not json",
           '{"ts": "2026-07-02T00:00:00+00:00", "gate": "doctor-run", "kind": "ran"}']   # 最後一筆:暖機要兩筆舊紀錄
    (v.parent / ".governance-log.jsonl").write_text(
        "".join(_j.dumps({"ts": t, "gate": "note-shape", "kind": "blocked"}) + "\n" for t in evs) + "\n".join(bad) + "\n",
        encoding="utf-8")
    got = m._doctor_metric_lines(m.Env(v), v.parent, now=now)
    txt = "\n".join(got)
    check("②超大週數、拼錯閘名列成寫法不合、不崩", "甲超大" not in txt.split("寫法不合")[0] and txt.count("寫法不合") == 2, txt)
    check("③<= 與 == 成立、> 與 < 不成立(6 筆)", "丙小於等於" in txt and "丁等於" in txt and "戊大於" not in txt
          and "己小於" not in txt, txt)
    check("⑤沒帶時區的照本機時間算進去、9999 年那筆只跳那一行", "6 筆" in txt, txt)
    r = run(v, "doctor", "--verbose")
    seg = r.stdout.split("[S18]")[1].split("\n[")[0] if "[S18]" in r.stdout else ""
    check("②doctor 跑完 S18 不崩、列出寫法不合", "寫法不合" in seg and "Traceback" not in r.stdout + r.stderr, seg[-400:])
    check("⑤帳增速那段遇到 9999 年那筆不整段跳過", "治理帳成長觀測跳過" not in r.stdout, r.stdout[-300:])
    rc = run(v, "doctor", "--ci")
    seg = rc.stdout.split("[S18]")[1].split("\n[")[0] if "[S18]" in rc.stdout else ""
    check("⑥--ci 不跑 S18", "--ci 不跑" in seg and "寫法不合" not in seg, seg[-300:])
    # ④lint-new 關掉認得
    root = Path(tempfile.mkdtemp(prefix="gctl-mg-"))
    (root / ".lumos").mkdir()
    (root / ".lumos" / "config.json").write_text(_j.dumps({"lint_new": {"gate": "off"}}))
    check("④lint-new 關掉時判得出 off", m._metric_gate_off(root, "lint-new", m._doctor_cfg_bytes(root)) is True, "")
    # ⑦S19 週與月
    facts = ("  FACT:甲兩週逾期 [來源:生產] [confirmed:2026-09-15] [recheck:2週]\n"
             "  FACT:乙一月未到 [來源:生產] [confirmed:2026-09-05] [recheck:1月]\n"
             "  FACT:丙一月逾期 [來源:生產] [confirmed:2026-08-31] [recheck:1月]\n"
             "  FACT:戊三週未到 [來源:生產] [confirmed:2026-09-15] [recheck:3週]\n"
             "  FACT:丁控制字元\x1b[2J [來源:生產] [confirmed:2020-01-01]\n")
    v = mkvault()
    write(v, "Systems/F.md", "type: system\nstatus: doing\nsummary: |-\n" + facts, body="# F\n")
    txt = "\n".join(m._doctor_fact_recheck_lines(m.Env(v), _dt.date(2026, 10, 2)))
    check("⑦週=7 天、月=30 天", "甲兩週逾期" in txt and "乙一月未到" not in txt and "丙一月逾期" in txt
          and "戊三週未到" not in txt, txt)
    check("⑧印出前清控制字元", "\x1b" not in txt and "丁控制字元" in txt, repr(txt[-200:]))
    # ⑨檔尾截斷丟掉切一半的頭一行
    gp = Path(tempfile.mkdtemp(prefix="gctl-tail-")) / "g.jsonl"
    gp.write_bytes(b'{"a": 1}\n{"b": 2}\n{"c": 3}\n')
    raw, start = m._gov_tail_bytes(gp, cap=12)
    check("⑨只讀檔尾、切一半的頭一行丟掉", start > 0 and raw == b'{"c": 3}\n', repr(raw))
    # ⑩S16 接回續行:[confirmed:] 寫在續行的不算沒寫
    notes = {"Systems/S.md": m._note_from_text("Systems/S.md", "---\ntype: system\nstatus: doing\nsummary: |-\n"
                                                "  RULE:甲 [依據:人] [since:2026-01-01] [retire:人裁] [until:2027-01-01]\n"
                                                "    [confirmed:2026-09-30]\n---\n# S\n", 0)}
    lines, _st = m._doctor_stale_rules(notes, _dt.date(2026, 10, 2))
    check("⑩S16 欄位寫在續行照讀到", lines == [], str(lines))
    print("  ✓ t_slots_doctor_reminders_edges")


def t_slots_doctor_reminders_r2():
    """筆記格子第 3 步代碼審 r2 折入:單行 summary 也判(S16、S19)、S17 與 S18 也清控制字元、[[X#d2|別名]] 照查決策、
    S18 算不出來 fail-open 不讓 doctor 中斷、讀設定檔捷徑不跟、lint-new 用已讀好的設定。
    翻紅釘:_note_summary_entries 不補單行 → ①紅;S17 拿掉 _esc_clean → ②紅;別名不切 → ③紅;S18 拿掉 try → ④紅(doctor 中斷);
    _doctor_cfg_bytes 拿掉捷徑檢查 → ⑤紅;_lint_new_config 不吃 text → ⑥紅。"""
    import io, contextlib, os as _o, json as _j, datetime as _dt
    m = _load_lumos_inproc()
    # ①單行 summary(含引號)
    notes = {"Systems/A.md": m._note_from_text("Systems/A.md", "---\ntype: system\nstatus: doing\n"
                                                "summary: RULE:甲單行 [依據:人] [since:2026-01-01] [retire:人裁] [until:2027-01-01]\n---\n# A\n", 0),
             "Systems/B.md": m._note_from_text("Systems/B.md", "---\ntype: system\nstatus: doing\n"
                                                'summary: "RULE:乙引號 [依據:人] [since:2026-01-01] [retire:人裁] [until:2027-01-01]"\n---\n# B\n', 0)}
    lines, _st = m._doctor_stale_rules(notes, _dt.date(2026, 10, 2))
    check("①S16 單行 summary 照判(含引號)", len(lines) == 2 and any("甲單行" in x for x in lines)
          and any("乙引號" in x for x in lines), str(lines))
    v = mkvault()
    write(v, "Systems/F.md", "type: system\nstatus: doing\nsummary: FACT:丙單行逾期 [來源:生產] [confirmed:2020-01-01]", body="# F\n")
    got = m._doctor_fact_recheck_lines(m.Env(v), _dt.date(2026, 10, 2))
    check("①S19 單行 summary 照判", len(got) == 1 and "丙單行逾期" in got[0] and ":4:" in got[0], str(got))
    # ②S17、S18 清控制字元;③[[X#d2|別名]] 照查決策
    v = mkvault()
    write(v, "Systems/Live.md", "type: system\nstatus: doing\ndecisions:\n  - id: d2\n    content: 翻案了\n    valid: false\n"
          "summary: |-\n  KEY:x", body="# L\n")
    write(v, "Systems/R.md", "type: system\nstatus: doing\nsummary: |-\n"
          "  WHY:甲 [出處:a] [因:b] [status:superseded] [被取代:[[Systems/No\x07pe]]]\n"
          "  WHY:乙 [出處:a] [因:b] [status:superseded] [被取代:[[Systems/Live#d2|別名]]]\n"
          "  RULE:丙\x1b]0;x\x07 [依據:人] [since:2026-01-01] [retire:度量 nosuch.blocked == 0 近4週]", body="# R\n")
    env = m.Env(v)
    l17 = m._doctor_replacement_lines(env)
    check("②S17 清控制字元", any("Systems/No" in x for x in l17) and not any("\x07" in x for x in l17), repr(l17))
    check("③[[X#d2|別名]] 照查決策、判翻案", any("d2" in x and "翻案" in x for x in l17), str(l17))
    l18 = m._doctor_metric_lines(env, v.parent)
    check("②S18 清控制字元", l18 and not any("\x1b" in x or "\x07" in x for x in l18), repr(l18))
    # ④S18 算不出來:fail-open,doctor 照跑完
    orig = m._doctor_metric_lines

    def boom(*a, **k):
        raise RuntimeError("壞了")
    m._doctor_metric_lines = boom
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
            m.run_doctor(env, False, False)
    finally:
        m._doctor_metric_lines = orig
    out = buf.getvalue()
    check("④S18 算不出來只講一句、doctor 跑到 S19 之後", "度量式撤除條件觀測跳過" in out and "[S19]" in out, out[-400:])
    # ⑤讀設定檔:檔案或 .lumos 資料夾是捷徑都不跟
    root = Path(tempfile.mkdtemp(prefix="gctl-cfg-"))
    outside = Path(tempfile.mkdtemp(prefix="gctl-cfgout-")) / "c.json"
    outside.write_text(_j.dumps({"lint_new": {"gate": "off"}}))
    (root / ".lumos").mkdir()
    _o.symlink(outside, root / ".lumos" / "config.json")
    check("⑤config.json 是捷徑:不讀", m._doctor_cfg_bytes(root) is None, "")
    root2 = Path(tempfile.mkdtemp(prefix="gctl-cfg2-"))
    (outside.parent / "config.json").write_text(_j.dumps({"lint_new": {"gate": "off"}}))
    _o.symlink(outside.parent, root2 / ".lumos")
    check("⑤.lumos 資料夾是捷徑:不讀", m._doctor_cfg_bytes(root2) is None, "")
    # ⑥lint-new 用呼叫端讀好的設定(捷徑那份不讀,所以不算關)
    check("⑥lint-new 吃已讀好的設定:捷徑指到的 off 不算", m._metric_gate_off(root, "lint-new", m._doctor_cfg_bytes(root)) is False, "")
    check("⑥lint-new 吃已讀好的設定:給 off 就是 off",
          m._lint_new_config(root, text=b'{"lint_new": {"gate": "off"}}', from_snapshot=True)["mode"] == "off", "")
    print("  ✓ t_slots_doctor_reminders_r2")


def t_slots_retire_issue_followups():
    """撤除條件末輪遺留四項(Issues/撤除條件檢查末輪遺留四項):①續行行號下 --kind retire 擋下;②印出途中出錯不改判定、只記一筆;
    ③判定途中出錯記一筆沒判(條數 null、帶 error);④只判不了時記 warned、成立擋下時 hard 與 nodes、起點不是字串記空字串。
    翻紅釘:cmd_drift_ack 拿掉條目第一行檢查 → ①紅;_drift_retire_report 不包印出 → ②紅;兜底條數記 0 → ③紅。"""
    m = _load_lumos_inproc()
    head = "RULE:要人簽 [依據:人] [since:2026-09-01]"
    # ①續行行號
    root = _dr_repo()
    _rt_push(root, [head, "  [retire:when-file:src/a.py]"], files=("src/a.py",), msg="rule")
    import subprocess as sp
    r = sp.run([sys.executable, GRAPHCTL, "drift", "ack", "Systems/Pay", str(_rt_line(root, head) + 1), "--kind", "retire",
                "--reason", "這條還在用照留"], capture_output=True, text=True, cwd=str(root))
    check("①續行行號:擋下、講要用第一行", r.returncode == 2 and "不是摘要裡一條的第一行" in r.stderr, r.stderr[-300:])
    arc, _t = _rt_ack(root, _rt_line(root, head))
    check("①第一行照收", arc == 0, "")
    rule = head + " [retire:when-file:src/new.py]"
    # ②印出途中出錯:判定照舊(rc1)、只記一筆
    root = _dr_repo()
    base = _rt_push(root, [rule], msg="rule")
    tip = _rt_push(root, [rule], files=("src/new.py",), msg="add file")

    def boom(*a, **k):
        raise RuntimeError("x")
    rc, out = _rt_inproc(m, root, base, tip, _drift_print_findings=boom)
    ev = _rt_events(root)
    check("②印出出錯:照擋、講一句、只記一筆", rc == 1 and "印到一半出錯" in out and len(ev) == 1
          and ev[0].get("kind") == "blocked", str(ev)[-300:] + out[-300:])
    check("④成立擋下:hard、nodes、條數、起點", ev and ev[0].get("hard") is True and ev[0].get("nodes") == ["Systems/Pay"]
          and ev[0].get("handle") == 1 and ev[0].get("listed") == 0 and ev[0].get("base_sha") == base, str(ev)[-400:])
    # ②b記帳拋 OSError 以外的例外:不往外冒、判定照舊(代碼審 code-筆記格子第3步 r1 併發資源席)
    rc, out = _rt_inproc(m, root, base, tip, _drift_retire_ledger=boom)
    check("②b記帳出錯:照擋、講一句、不冒出去", rc == 1 and "這一筆帳沒寫進去" in out, out[-300:])
    # ③判定途中出錯:不擋、記一筆沒判
    root = _dr_repo()
    base = _rt_push(root, [rule], msg="rule")
    tip = _rt_push(root, [rule], files=("src/new.py",), msg="add file")
    orig = m._drift_probe_check

    def judge_boom(*a, **k):
        if k.get("kind") == "retire":
            raise RuntimeError("x")
        return orig(*a, **k)
    rc, out = _rt_inproc(m, root, base, tip, _drift_probe_check=judge_boom)
    ev = _rt_events(root)
    check("③判定出錯:不擋、記一筆條數 null 帶 error", rc == 0 and len(ev) == 1 and ev[0].get("handle") is None
          and ev[0].get("listed") is None and ev[0].get("error") == "RuntimeError", str(ev)[-300:])
    # ④只判不了:記 warned、不 hard
    root = _dr_repo()
    base = _rt_push(root, [rule], msg="rule")
    tip = _rt_push(root, [rule], files=("src/new.py",), msg="add file")
    rc, out = _rt_inproc(m, root, base, tip, _DRIFT_RETIRE_BUDGET_SEC=-1)
    ev = _rt_events(root)
    check("④只判不了:一筆 warned、handle 0、listed ≥1、不 hard", rc == 0 and len(ev) == 1 and ev[0].get("kind") == "warned"
          and ev[0].get("handle") == 0 and ev[0].get("listed", 0) >= 1 and ev[0].get("hard") is False, str(ev)[-300:])
    # ④起點不是字串記空字串
    import io, contextlib
    root = _dr_repo()
    with contextlib.redirect_stderr(io.StringIO()):
        m._drift_retire_ledger(root, "warned", "x", False, ("bad", "起點算不出來"), "abc", [], {"handle": 0, "listed": 1})
    ev = _rt_events(root)
    check("④起點不是字串記空字串", ev and ev[-1].get("base_sha") == "", str(ev)[-200:])
    print("  ✓ t_slots_retire_issue_followups")


def t_slots_doctor_bypass_scan():
    """doctor 事後掃描:格子上線後已推上遠端卻缺格子的新增行要列出(多半是 --no-verify 繞過)。
    翻紅釘:_note_shape_doctor_lines 的 sv 改成 [] → 紅(代碼審 code-筆記格子第1步 r1 通才席:原本拿掉沒測試會紅)。"""
    import subprocess as sp
    root, _g = _slot_golive_repo()
    _ns_note(root, summary="KEY:x\nWHY:繞過推上去的缺格子句")
    _nh_commit(root, "bypass")
    bare = Path(tempfile.mkdtemp(prefix="gctl-slot-doc-")) / "r.git"
    sp.run(["git", "init", "-q", "--bare", str(bare)], capture_output=True)
    _nh_git(root, "remote", "add", "origin", str(bare))
    br = _nh_git(root, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    _nh_git(root, "push", "-q", "--no-verify", "origin", br)
    _nh_git(root, "fetch", "-q", "origin")
    m = _load_lumos_inproc()
    lines = m._note_shape_doctor_lines(root, root / "docs" / "kg-knowledge", ci=False)
    check("已推上遠端卻有格子缺漏的新增行要列出", any("筆記格子缺漏的新增行" in x and "A.md" in x for x in lines), str(lines))
    print("  ✓ t_slots_doctor_bypass_scan")


def t_slots_exempt():
    """[S10] 合約行、表外前綴、guard 預告句(含轉正後)不套格子。"""
    rc, out, _r = _slot_try("KEY:★INVARIANT★ 自動型只派V [test:t_x]\nTEST:12/12 通過\nDECISION:[2026-09-01]改用逐行(valid)\n"
                            "WHY:[2026-10-01]預告這條合約但還沒做:改用逐行\n"
                            "WHY:[2026-10-01]預告這條合約但還沒做:改用整篇(2026-10-02 已轉正)")
    check("合約行、其他前綴、guard 預告句都不擋", rc == 0 and _SLOT_HEAD not in out, out[-600:])
    print("  ✓ t_slots_exempt")


def t_slots_ledger_fields():
    """[S15] 擋下事件帶 slots_lines/slots_missing、路徑在 nodes;提交時單次跳過也帶;跳過前算格子出錯照樣放行、只記不帶格子欄位的跳過。
    翻紅釘:_note_shape_report 不帶 extra → ①紅;_ns_skip_slot_extra 拿掉例外防護 → ③替身炸出測試。"""
    rc, out, root = _slot_try("WHY:缺格子的一句")
    ev = _neg_events(root, "blocked")
    check("①擋下事件帶格子欄位(check=slots)", ev and ev[-1].get("check") == "slots" and ev[-1].get("slots_lines") == 1
          and ev[-1].get("slots_missing", {}).get("出處") == 1 and any("A" in n for n in ev[-1].get("nodes", [])), str(ev))
    check("①只因格子擋時不印筆記形狀擋的收尾句", "推得出來的一寫進去就會過期" not in out, out[-500:])
    rc, out, root = _slot_try("PITFALL:空清單靜默成功 [出處:a] [根因:b]")
    ev = _neg_events(root, "blocked")
    check("①三選一的缺漏也算進各格缺漏(結構化,不從字樣反推)",
          ev and ev[-1].get("slots_missing", {}).get("test/repro/防回歸") == 1, str(ev))
    root = _ns_repo()
    _ns_note(root, summary="KEY:x\nWHY:缺格子的一句")
    _ns_stage(root)
    rc, _out = _ns(root, "--staged", "--slots", env={"LUMOS_SKIP_NOTE_SHAPE": "1"})
    ev = _neg_events(root, "skipped-env")
    check("②單次跳過(提交時、帶 --slots)也帶格子欄位", rc == 0 and ev and ev[-1].get("slots_lines") == 1, str(ev))
    import os as _o
    root = _ns_repo()
    _ns_note(root, summary="KEY:x\nWHY:缺格子的一句")
    _ns_stage(root)
    _o.environ["LUMOS_SKIP_NOTE_SHAPE"] = "1"
    try:
        def _boom(*a, **k):
            raise RuntimeError("boom")
        m = _load_lumos_inproc()
        orig = m._ns_slots_violations
        m._ns_slots_violations = _boom
        import io, contextlib
        buf = io.StringIO()
        with contextlib.redirect_stderr(buf), contextlib.redirect_stdout(buf):
            rc = m.cmd_note_shape(repo=str(root), staged=True, slots_flag=True)
    finally:
        m._ns_slots_violations = orig
        _o.environ.pop("LUMOS_SKIP_NOTE_SHAPE", None)
    ev = _neg_events(root, "skipped-env")
    check("③跳過前算格子出錯:照樣放行、跳過事件不帶格子欄位", rc == 0 and ev and "slots_lines" not in ev[-1], str(ev))
    print("  ✓ t_slots_ledger_fields")


def t_refresh_delta():
    """T3:refresh_labels delta——已判不重出/未標全出/orphan 列出/file-gone skip/卷頭註記/rc 合約。"""
    _need_src("governance/eval")
    import json as _json
    repo = Path(GRAPHCTL).resolve().parent.parent
    root, gs = _mk_eval_fixture()
    gs["labels"]["S01"]["Projects/Old.md"] = {"final": 1}   # orphan:標過但語料無此檔
    gpath = root / "goldset.json"
    gpath.write_text(_json.dumps(gs, ensure_ascii=False), encoding="utf-8")
    out = root / "delta"
    r = subprocess.run([sys.executable, str(repo / "governance" / "eval" / "refresh_labels.py"),
                        "delta", "--goldset", str(gpath), "--repo", str(root),
                        "--json", "--out", str(out)], capture_output=True, text=True)
    check("delta rc0", r.returncode == 0, r.stderr[-300:])
    d = _json.loads((Path(str(out) + ".json")).read_text(encoding="utf-8"))
    s01 = next((c["unjudged"] for c in d["cases"] if c["id"] == "S01"), [])
    check("未標全出(Gamma 在)", "Projects/Gamma.md" in s01, str(d["cases"]))
    check("已判不重出(Beta 不在)", "Systems/Beta.md" not in s01, str(s01))
    e01 = next((c["unjudged"] for c in d["cases"] if c["id"] == "E01"), [])
    check("已判0 不重出(Alpha 不在)", "Systems/Alpha.md" not in e01, str(e01))
    check("orphan 列出", any("Projects/Old.md" in o for o in d["orphans"]), str(d["orphans"]))
    check("file-gone 進 skipped", any(x.startswith("E02") for x in d["skipped"]), str(d["skipped"]))
    check("count/denom/rate 齊", all(k in d for k in ("count", "denom", "rate")), str(d)[:200])
    sheet = Path(str(out) + "-sheet.md").read_text(encoding="utf-8")
    check("卷頭註明 delta 片段", "delta 片段" in sheet and "不連號屬正常" in sheet, sheet[:200])
    check("sheet 僅未標列(Beta 不在)", "Systems/Beta.md" not in sheet, sheet[:400])
    r2 = subprocess.run([sys.executable, str(repo / "governance" / "eval" / "refresh_labels.py"),
                         "delta", "--goldset", str(root / "沒有.json"), "--repo", str(root)],
                        capture_output=True, text=True)
    check("goldset 缺=rc2", r2.returncode == 2, str(r2.returncode))


def t_delta_sheet_is_shuffled():
    """[S8] 未標清單端給標註者之前要洗牌(Projects/評測尺修復_計劃)。

    出身:建題庫那支腳本早就在洗(`rnd.shuffle(pool)` 兩處),但增量補標這支
    ★原樣沿用未標判定回傳的有序清單★——而那個順序就是現行排序的名次。
    把「系統認為誰該排前面」先告訴標註者,標出來的答案就不再獨立於被它驗證的排序,
    而那些答案正是不可逆尺切換的依據(2026-09-15 代碼審資安席獨立再撞到一次)。

    ★洗牌要可重現★:同一份題庫跑兩次順序必須一樣,否則標註結果回溯不到當初看的是什麼。

    翻紅釘(條號為實測值,2026-09-15 測試品質席逐條核對):把 cmd_delta 的洗牌整段拆光
    → ★第 1、4 條★翻紅(「順序不是名次序」與「上游被打亂時輸出仍一樣」);
    「同一份題庫跑兩次一樣」那條仍是綠的,因為不洗牌本來就穩定。
    ★原本寫第 1、2 條是錯的★——這種「憑推想寫翻紅釘」的錯,同一批工作已經犯第三次。"""
    _need_src("governance/eval")
    import json as _json
    repo = Path(GRAPHCTL).resolve().parent.parent
    root, gs = _mk_eval_fixture()
    # 造一題有 12 個未標候選,名次序就是 N00..N11;候選夠多才看得出洗牌
    kg = root / "docs" / "kg-knowledge" / "Systems"
    names = [f"N{i:02d}.md" for i in range(12)]
    for n in names:
        (kg / n).write_text("---\ntype: system\nstatus: done\n---\n# " + n[:-3]
                            + "\nzebrafish 測試節點。\n", encoding="utf-8")
    gs["labels"].setdefault("S01", {})
    gpath = root / "goldset-shuffle.json"
    gpath.write_text(_json.dumps(gs, ensure_ascii=False), encoding="utf-8")
    _rlpath = repo / "governance" / "eval" / "refresh_labels.py"
    def _run(out):
        r = subprocess.run([sys.executable, str(_rlpath),
                            "delta", "--goldset", str(gpath), "--repo", str(root),
                            "--json", "--out", str(out)], capture_output=True, text=True)
        assert r.returncode == 0, f"delta 沒跑起來:{r.stderr[-300:]}"
        d = _json.loads((Path(str(out) + ".json")).read_text(encoding="utf-8"))
        return {c["id"]: c["unjudged"] for c in d["cases"]}
    first = _run(root / "d1")
    second = _run(root / "d2")
    # 找一個候選數 ≥4 的案例來比對(太少的話洗不洗都可能同序)
    cid = next((k for k, v in first.items() if len(v) >= 4), None)
    check("★前置★ 有候選數夠多的案例可驗(不然這支測試等於空過)", cid is not None,
          f"各案例候選數:{ {k: len(v) for k, v in first.items()} }")
    if cid is None:
        print("  ✓ t_delta_sheet_is_shuffled")
        return
    _m = _load_retrieval_eval(root)   # 本檔既有的共用夾具輔助,不自己重寫載入樣板
    ranked = _m.collect_unjudged(gs)["per_case"].get(cid, [])
    check("★端出去的順序不是名次序★(名次序=先告訴標註者系統認為誰該排前面)",
          list(first[cid]) != list(ranked) or len(ranked) < 4,
          f"洗過:{first[cid][:5]}\n名次:{list(ranked)[:5]}")
    check("★同一份題庫跑兩次順序一樣★(不可重現的話標註結果回溯不到當初看的是什麼)",
          first[cid] == second[cid], f"第一次:{first[cid][:5]}\n第二次:{second[cid][:5]}")
    check("洗牌不得增減候選(只換順序)", sorted(first[cid]) == sorted(ranked),
          f"洗過 {len(first[cid])} 個、名次 {len(ranked)} 個")
    # ★上游順序不穩定時也要洗得出同一個結果★(2026-09-15 真實資料上實測踩到:
    #  同一份題庫同一份語料連跑三次,有四題的候選順序跑出不同排法;直接洗不穩定的輸入
    #  等於同種子也洗不出同結果,「可重現」是假的)。夾具的順序是穩的,所以這條要
    #  ★自己把輸入打亂再餵★,不然測試會在夾具上空過、真實資料上才爆。
    # ★驗產品真的先正規化再洗,不是測試自己算一遍★(前一版就是這樣空過的:
    #  把產品端的 sorted 拿掉,測試照樣全綠)。做法=匯入那支腳本、換掉它拿未標清單的入口,
    #  讓上游回傳「同一批候選但順序被打亂」,再跑一次真的 delta,看吐出來的表一不一樣。
    import importlib.util as _iu, random as _rnd
    _spec = _iu.spec_from_file_location("_rl_probe", _rlpath)
    _rl = _iu.module_from_spec(_spec); _spec.loader.exec_module(_rl)
    _orig_load = _rl._load_re
    def _load_shuffled():
        _mm = _orig_load()
        _oc = _mm.collect_unjudged
        def _spy(_gs, split=None, k=8):
            _u = _oc(_gs, split, k=k)
            for _c in _u["per_case"]:
                _l = list(_u["per_case"][_c]); _rnd.Random(99).shuffle(_l)
                _u["per_case"][_c] = _l
            return _u
        _mm.collect_unjudged = _spy
        return _mm
    # ★為什麼一定要到這一層★(2026-09-15 架構對齊席指出這比既有白箱前例深一層):
    # 要驗的行為是「產品拿到★順序不穩定★的上游時,吐出來的表仍然一樣」,
    # 所以非得讓上游回傳打亂過的順序不可;而上游是子行程內部才載入的,
    # 走 CLI 注入不進去。既有前例(t_refresh_atomic_and_lock)同樣是匯入模組換掉裡面的東西,
    # 形狀一致——差別只在那支換的是私有小函式、這支換的是模組級輔助。
    # ★照前例補上 finally 還原★,不讓替身洩漏到同一行程的其他測試。
    _rl._load_re = _load_shuffled
    import types as _types   # 用本檔既有慣例造 args(參數解析包在 main 裡,沒有獨立入口可借)
    _args = _types.SimpleNamespace(goldset=str(gpath), repo=str(root), snapshot=None,
                                   split=None, json=True, out=str(root / "d3"))
    import io as _io, contextlib as _cl
    try:
        with _cl.redirect_stdout(_io.StringIO()), _cl.redirect_stderr(_io.StringIO()):
            _rc = _rl.cmd_delta(_args)
    finally:
        _rl._load_re = _orig_load
    check("★前置★ 上游被換掉之後 delta 仍跑得起來(跑不起來=下一條驗不到)", _rc == 0, f"rc={_rc}")
    _p3 = Path(str(root / "d3") + ".json")
    check("★前置★ 探針有產出檔", _p3.exists(), str(_p3))
    if _rc == 0 and _p3.exists():
        third = {c["id"]: c["unjudged"] for c in _json.loads(_p3.read_text(encoding="utf-8"))["cases"]}
        check("★上游順序被打亂時吐出來的表仍要一樣★(產品端要先正規化再洗,不是直接洗)",
              third.get(cid) == first[cid],
              f"原本:{first[cid][:3]}\n上游打亂後:{third.get(cid, [])[:3]}")
    print("  ✓ t_delta_sheet_is_shuffled")


def t_rater_material_has_no_labels():
    """[S13] 評審拿到的材料不得含既有答案(Projects/評測尺修復_計劃;實跑逃逸 2026-09-15)。

    出身:派工詞叫評審去讀題庫檔取查詢字串,★但那個檔裡同時就存著既有標註答案★——
    某席實跑時自陳「初讀題庫時意外顯示部分既有 labels」,治理帳已記一筆逃逸。
    這跟 [S8] 的名次洩漏是★兩條不同的錨定路徑★,補了一條不等於補了另一條。

    修法=產一份只含題目、不含任何標註的材料檔給評審讀。
    翻紅釘:讓材料檔改成直接複製整份題庫 → 第 2、3 條翻紅(答案跟著跑進去)。"""
    _need_src("governance/eval")
    import json as _json
    repo = Path(GRAPHCTL).resolve().parent.parent
    root, gs = _mk_eval_fixture()
    # 夾具的答案要夠特別,才驗得出「有沒有漏進材料」
    gs["labels"]["S01"]["Systems/Beta.md"] = {"final": 2, "claude": 2, "codex": 1}
    gpath = root / "goldset-mat.json"
    gpath.write_text(_json.dumps(gs, ensure_ascii=False), encoding="utf-8")
    out = root / "material.md"
    r = subprocess.run([sys.executable, str(repo / "governance" / "eval" / "refresh_labels.py"),
                        "material", "--goldset", str(gpath), "--out", str(out)],
                       capture_output=True, text=True)
    check("material 子命令跑得起來", r.returncode == 0, r.stderr[-400:])
    if r.returncode != 0:
        print("  ✓ t_rater_material_has_no_labels")
        return
    txt = out.read_text(encoding="utf-8")
    check("★材料裡找不到任何標註欄位名★(final/claude/codex 都是答案欄)",
          not any(w in txt for w in ("final", '"claude"', '"codex"', "labels")),
          txt[:400])
    check("★材料裡找不到既有答案的節點路徑★(有答案的節點名本身就是提示)",
          "Systems/Beta.md" not in txt, txt[:400])
    check("題目本身要在(不然材料沒用)", "zebrafish" in txt and "S01" in txt, txt[:300])
    check("編輯題的檔名也要在", "src/app.py" in txt, txt[:400])
    # ★答案也可能從編輯題的「改動片段」流進來★(2026-09-15 外家席 blocker):
    # 那個欄位是★原封不動抄來的程式片段★,而這個 repo 的註解到處寫節點路徑;
    # 現況題庫剛好零命中,但那是運氣不是守衛——防線要擋在輸出端。
    gs2 = _json.loads(gpath.read_text(encoding="utf-8"))
    gs2["edit"][0]["delta"] = "# 見 Systems/Beta.md 的說明;另參 Projects/Gamma.md"
    gpath.write_text(_json.dumps(gs2, ensure_ascii=False), encoding="utf-8")
    out2 = root / "material2.md"
    r2 = subprocess.run([sys.executable, str(repo / "governance" / "eval" / "refresh_labels.py"),
                         "material", "--goldset", str(gpath), "--out", str(out2)],
                        capture_output=True, text=True)
    check("改動片段帶節點路徑時 material 仍跑得起來", r2.returncode == 0, r2.stderr[-300:])
    txt2 = out2.read_text(encoding="utf-8") if out2.exists() else ""
    check("★改動片段裡的節點路徑不得原樣印出★(有答案的節點名本身就是提示)",
          "Systems/Beta.md" not in txt2 and "Projects/Gamma.md" not in txt2, txt2[:400])
    check("擋掉路徑之後,那一題本身還在(不是整題消失)",
          "E01" in txt2, txt2[:300])
    print("  ✓ t_rater_material_has_no_labels")


def t_refresh_repin():
    """T4:repin 機械閘——未標>0 rc1 且 goldset 逐位元不變;全判後 rc0 僅 snapshot_commit 變;壞輸入 rc2。"""
    _need_src("governance/eval")
    import json as _json
    repo = Path(GRAPHCTL).resolve().parent.parent
    script = repo / "governance" / "eval" / "refresh_labels.py"
    root, gs = _mk_eval_fixture()
    gpath = root / "goldset.json"
    gpath.write_text(_json.dumps(gs, ensure_ascii=False), encoding="utf-8")
    before = gpath.read_bytes()
    r = subprocess.run([sys.executable, str(script), "repin", "--goldset", str(gpath),
                        "--repo", str(root)], capture_output=True, text=True)
    check("未標>0 → rc1 硬擋", r.returncode == 1, f"rc={r.returncode}\n{r.stderr[-300:]}")
    # ★2026-09-15 翻掉這條舊斷言★(外家席指出這是第三條洩漏路徑):原本要求失敗訊息
    # ★逐筆印出候選★,而那順序就是現行排序的名次——只要標註者看得到這段診斷輸出,
    # 待標清單洗牌就前功盡棄。現在改成「給數量與去哪拿洗過的清單,但不列候選」。
    check("★rc1 不得逐筆印出候選★(那順序就是名次,等於繞過洗牌)",
          "Projects/Gamma.md" not in r.stderr, r.stderr[-400:])
    check("rc1 仍要講得出還差幾筆(不能只說失敗)", "未標" in r.stderr, r.stderr[-400:])
    check("rc1 要指路去拿洗過順序的清單", "delta" in r.stderr, r.stderr[-400:])
    check("rc1 時 goldset 逐位元不變", gpath.read_bytes() == before, "")
    # 補齊全部未標(用 delta --json 取清單,照單全判 0)
    out = root / "d2"
    subprocess.run([sys.executable, str(script), "delta", "--goldset", str(gpath),
                    "--repo", str(root), "--json", "--out", str(out)],
                   capture_output=True, text=True)
    d = _json.loads(Path(str(out) + ".json").read_text(encoding="utf-8"))
    gs2 = _json.loads(gpath.read_text(encoding="utf-8"))
    for c in d["cases"]:
        for n in c["unjudged"]:
            gs2["labels"].setdefault(c["id"], {})[n] = {"final": 0}
    gpath.write_text(_json.dumps(gs2, ensure_ascii=False), encoding="utf-8")
    head = subprocess.run(["git", "-C", str(root), "rev-parse", "--short", "HEAD"],
                          capture_output=True, text=True).stdout.strip()
    r2 = subprocess.run([sys.executable, str(script), "repin", "--goldset", str(gpath),
                         "--repo", str(root), "--target", head],
                        capture_output=True, text=True)
    check("全判後 rc0", r2.returncode == 0, r2.stderr[-300:] + r2.stdout[-200:])
    gs3 = _json.loads(gpath.read_text(encoding="utf-8"))
    check("snapshot_commit 更新為 target", gs3["snapshot_commit"] == head, gs3["snapshot_commit"])
    gs2["snapshot_commit"] = head
    check("其餘鍵零變動(labels 原樣)", gs3 == gs2, "")
    r3 = subprocess.run([sys.executable, str(script), "repin", "--goldset", str(root / "無.json"),
                         "--repo", str(root)], capture_output=True, text=True)
    check("壞輸入 rc2", r3.returncode == 2, str(r3.returncode))


def t_eval_history_record_fields():
    """T5:_history_record 純函式——goldset_snapshot/unjudged_count/unjudged_rate 三欄;
    --snapshot 覆寫 → mode=goldset-transition(mode 為既有欄位)。"""
    _need_src("governance/eval")
    import types
    root, gs = _mk_eval_fixture()
    m = _load_retrieval_eval(root)
    unj = {"count": 3, "denom": 30, "rate": 0.1, "per_case": {}, "skipped": []}
    args = types.SimpleNamespace(k=8, snapshot=None)
    rec = m._history_record(args, gates={"g": True}, ok=True,
                            reports=[{"split": "held", "verdict": {"v": 1}}],
                            unj=unj, pinned_sha="285d429")
    check("mode 預設 goldset", rec["mode"] == "goldset", str(rec))
    check("goldset_snapshot 欄=實際釘定 sha", rec["goldset_snapshot"] == "285d429", str(rec))
    check("unjudged 兩欄在", rec["unjudged_count"] == 3 and rec["unjudged_rate"] == 0.1, str(rec))
    check("condensed_preview 巢狀欄在(一輪一筆;評測尺翻案 [S3]②)",
          "condensed_preview" in rec and isinstance(rec["condensed_preview"], dict), str(list(rec.keys())))
    check("verdicts 不重複塞 condensed(留 preview 單一出口)",
          all(not k.startswith("condensed_") for v in rec["verdicts"].values() for k in (v or {})), "")
    check("既有欄位仍在(ts/gates/pass/verdicts)",
          all(k in rec for k in ("ts", "gates", "pass", "verdicts")), str(rec))
    args2 = types.SimpleNamespace(k=8, snapshot="ab91051")
    rec2 = m._history_record(args2, gates={}, ok=False, reports=[], unj=None, pinned_sha="ab91051")
    check("--snapshot 覆寫 → mode=goldset-transition", rec2["mode"] == "goldset-transition", str(rec2))
    check("unj=None 時兩欄為 None(欄位仍在)",
          "unjudged_count" in rec2 and rec2["unjudged_count"] is None, str(rec2))


def t_eval_output_top3_must():
    """★指標乙案(2026-08-24 Enzo 裁):輸出前 3 名必看命中率——量人打開 hook 先看到的三行,不限固定席★。
    甲案版(pin_top3_must,只量固定席)實測是死表:必看 15/69 坐固定席、事故恆最前,前 3 席組成幾乎不變。
    分母 min(3, 標 2 總數);沒標 2 → None 不進平均;接線照 fusion_p(row→_macro→verdict→history,不進 gate)。
    history 舊 key pin_top3_must 不追改(語意不同,新 key 免混讀)。
    翻紅釘:把母體改回只取 pinned → 「free 也算」那條翻紅。"""
    _need_src("governance/eval")
    root, gs = _mk_eval_fixture()
    m = _load_retrieval_eval(root)
    P = lambda n: {"node": n, "pinned": True, "score": 1.0}
    F = lambda n: {"node": n, "pinned": False, "score": 0.5}
    check("前 3(含 free)全必看 → 1.0", m.output_top3_must([P("a"), F("b"), F("c")], {"a": 2, "b": 2, "c": 2}) == 1.0, "")
    check("★free 排第 2 的必看也算(乙案核心:不限固定席)★", m.output_top3_must([P("x"), F("a")], {"a": 2, "x": 0}) == 1.0, "")
    check("2 必看只 1 個進前 3 → 0.5", m.output_top3_must([P("a"), P("x"), P("y"), F("b")], {"a": 2, "b": 2}) == 0.5, "")
    check("5 必看前 3 全中 → 1.0(分母 min(3,5))", m.output_top3_must([F(c) for c in "abcde"], {c: 2 for c in "abcde"}) == 1.0, "")
    check("沒標 2 → None", m.output_top3_must([P("a")], {"a": 1}) is None, "")
    check("第 4 名以後不算", m.output_top3_must([F("x"), F("y"), F("z"), F("a")], {"a": 2}) == 0.0, "")
    canned = [P("Systems/Alpha.md"), P("Systems/Hub.md"), F("Projects/Gamma.md")]
    gs["labels"]["E01"] = {"Systems/Alpha.md": {"final": 2, "claude": 2, "codex": 2}, "Systems/Hub.md": {"final": 1, "claude": 1, "codex": 1}}
    m.edit_universe = lambda case: canned
    rows = m.eval_edit(gs)
    check("eval_edit row 有 out_top3_must", rows and all("out_top3_must" in r for r in rows), str(rows)[:200])
    check("row 不再有舊 key pin_top3_must", all("pin_top3_must" not in r for r in rows), "")
    rep = m.report_goldset(gs)
    check("★verdict 有 out_top3_must(接到 history)★", "out_top3_must" in rep["verdict"], str(rep["verdict"])[:300])
    src = open(m.__file__, encoding="utf-8").read()
    gates_src = src[src.find("gates = {"):src.find("gates = {") + 600]
    check("不進 gates", "top3" not in gates_src, gates_src[:200])


def t_eval_lane_buckets():
    """★pin-denoise-a-v4 eval 側:split_buckets 唯一分流+lane 口徑四釘★——
    ⑨cap 內 lane 計入 must_in_out 但不計 P@8 ⑮output_top3_must 母體不含 lane
    ⑪rescued 仍在 P@8 母體(誠實計噪護欄回歸)⑭觸及集 lane 視同 pins。
    翻紅釘:split_buckets 把 lane 併回 free → ⑨⑮ 翻紅。"""
    _need_src("governance/eval")
    root, gs = _mk_eval_fixture()
    m = _load_retrieval_eval(root)
    P = lambda n: {"node": n, "pinned": True, "score": 1.0}
    F = lambda n, s=0.5: {"node": n, "pinned": False, "score": s}
    RS = lambda n: {"node": n, "pinned": False, "rescued": True, "score": 0.3}
    LN = lambda n: {"node": n, "pinned": False, "lane": "soft-guard", "kind": "indirect", "score": 0.4}
    res = [P("p1"), F("f1"), RS("r1"), LN("l1")]
    pins, free, lane = m.split_buckets(res)
    check("分桶:pins/free(含 rescued)/lane", [x["node"] for x in pins] == ["p1"] and [x["node"] for x in free] == ["f1", "r1"] and [x["node"] for x in lane] == ["l1"], str((pins, free, lane)))
    check("★⑪rescued 在 free=P@8 母體(勿排,護欄回歸)★", any(x.get("rescued") for x in free), "")
    check("★⑭觸及集:lane 視同 pins★", "l1" in m._touched_edit(res) , str(m._touched_edit(res)))
    check("★⑮output_top3_must 母體不含 lane★", m.output_top3_must([LN("a"), F("b"), F("c"), F("d")], {"a": 2, "b": 2}) == 0.5, str(m.output_top3_must([LN("a"), F("b"), F("c"), F("d")], {"a": 2, "b": 2})))
    # ⑨:lane 計入 must_in_out、不計 P@8——走 eval_edit 全鏈
    gs["labels"]["E01"] = {"Systems/Alpha.md": {"final": 2, "claude": 2, "codex": 2}, "Systems/Lane.md": {"final": 2, "claude": 2, "codex": 2}}
    m.edit_universe = lambda case: [P("Systems/Alpha.md"), F("Systems/Free.md"), LN("Systems/Lane.md")]
    rows = m.eval_edit(gs)
    row = rows[0]
    check("★⑨lane 計入 must_in_out★", row["must_in_out"] == 2, str(row))
    check("⑨lane 不計 free 母體(n_free 只算真 free)", row["n_free"] == 1, str(row))
    # edit_pool 含 lane(⑬)
    import json as _json
    repo = Path(GRAPHCTL).resolve().parent.parent
    import importlib.util
    spec = importlib.util.spec_from_file_location("bg", str(repo / "governance" / "eval" / "build_goldset.py"))
    bg = importlib.util.module_from_spec(spec); spec.loader.exec_module(bg)
    bg.lum_json = lambda *a, **kw: ({"results": [{"node": "A.md"}], "lane": [{"node": "L.md", "lane": "soft-guard"}]} if "--ranked" in a else {"direct": [], "indirect": []})
    pool = bg.edit_pool("src/x.py", "delta")
    check("★⑬edit_pool 含 lane 候選★", "L.md" in pool and "A.md" in pool, str(pool))


def t_pin_noise_ratchet():
    """★固定席噪音棘輪(v4 #4b)★:同 rev PASS 基線、只准降不准升;無基線建基線;換 rev 不比。
    翻紅釘:方向反了(count<base 才擋)→ 第 2 條翻紅。"""
    _need_src("governance/eval")
    root, gs = _mk_eval_fixture()
    m = _load_retrieval_eval(root)
    H = [{"pass": True, "goldset_rev": "aaa", "verdicts": {"held": {"pin_noise": 40}}}]
    ok, msg = m.pin_noise_ratchet(H, "aaa", "held", 39)
    check("降了 → 過", ok is True, msg)
    ok2, msg2 = m.pin_noise_ratchet(H, "aaa", "held", 41)
    check("★漲了 → 擋★", ok2 is False and "漲" in msg2, msg2)
    ok3, msg3 = m.pin_noise_ratchet(H, "bbb", "held", 99)
    check("換 rev → 建基線放行", ok3 is True and "基線" in msg3, msg3)
    ok4, _ = m.pin_noise_ratchet([{"pass": False, "goldset_rev": "aaa", "verdicts": {"held": {"pin_noise": 1}}}], "aaa", "held", 99)
    check("FAIL 輪不當基線", ok4 is True, "")


def t_refresh_merge_apply():
    """T6:merge(一致=同值/1v2 人裁/B 缺 degraded)+apply(人放行寫入;缺人裁 rc1 不寫;atomic;既有零變動)。"""
    _need_src("governance/eval")
    import json as _json
    repo = Path(GRAPHCTL).resolve().parent.parent
    script = repo / "governance" / "eval" / "refresh_labels.py"
    root, gs = _mk_eval_fixture()
    gpath = root / "goldset.json"
    gpath.write_text(_json.dumps(gs, ensure_ascii=False), encoding="utf-8")
    a = {"S01": {"Projects/Gamma.md": 2, "Systems/Hub.md": 1}}
    b = {"S01": {"Projects/Gamma.md": 2, "Systems/Hub.md": 2}}
    (root / "a.json").write_text(_json.dumps(a), encoding="utf-8")
    (root / "b.json").write_text(_json.dumps(b), encoding="utf-8")
    r = subprocess.run([sys.executable, str(script), "merge", "--a", str(root / "a.json"),
                        "--b", str(root / "b.json"), "--out", str(root / "m.json"), "--json"],
                       capture_output=True, text=True)
    check("merge rc0", r.returncode == 0, r.stderr[-200:])
    m = _json.loads((root / "m.json").read_text(encoding="utf-8"))
    check("同值→agreed(Gamma=2)", m["agreed"].get("S01", {}).get("Projects/Gamma.md") == 2, str(m))
    check("1v2→disputed(Hub)", "Systems/Hub.md" in m["disputed"].get("S01", {}), str(m))
    check("非 degraded", m["degraded"] is False, str(m))
    r2 = subprocess.run([sys.executable, str(script), "merge", "--a", str(root / "a.json"),
                         "--b", str(root / "沒有.json"), "--out", str(root / "m2.json")],
                        capture_output=True, text=True)
    m2 = _json.loads((root / "m2.json").read_text(encoding="utf-8"))
    check("B 缺→degraded 且全 disputed", m2["degraded"] is True and not m2["agreed"]
          and "Projects/Gamma.md" in m2["disputed"].get("S01", {}), str(m2))
    # apply:缺人裁 → rc1 不寫
    before = gpath.read_bytes()
    r3 = subprocess.run([sys.executable, str(script), "apply", "--merge", str(root / "m.json"),
                         "--goldset", str(gpath)], capture_output=True, text=True)
    check("apply 缺人裁 rc1", r3.returncode == 1, str(r3.returncode) + r3.stderr[-200:])
    check("rc1 不寫(goldset 位元不變)", gpath.read_bytes() == before, "")
    adj = {"S01": {"Systems/Hub.md": {"final": 1, "by": "user", "why": "字面碰到而已"}}}
    (root / "adj.json").write_text(_json.dumps(adj, ensure_ascii=False), encoding="utf-8")
    r4 = subprocess.run([sys.executable, str(script), "apply", "--merge", str(root / "m.json"),
                         "--goldset", str(gpath), "--adjudication", str(root / "adj.json"),
                         "--note", "test 放行"], capture_output=True, text=True)
    check("apply 齊備 rc0", r4.returncode == 0, r4.stderr[-200:])
    gs2 = _json.loads(gpath.read_text(encoding="utf-8"))
    g = gs2["labels"]["S01"]["Projects/Gamma.md"]
    check("agreed 寫入 final/claude/gemini/labeled_at",
          g["final"] == 2 and g["claude"] == 2 and g["gemini"] == 2 and "labeled_at" in g, str(g))
    h = gs2["labels"]["S01"]["Systems/Hub.md"]
    check("disputed 寫入含 by/why 與兩席原值",
          h["final"] == 1 and h["by"] == "user" and h["why"] == "字面碰到而已"
          and h["claude"] == 1 and h["gemini"] == 2, str(h))
    check("既有已判鍵零變動(Beta 原樣)",
          gs2["labels"]["S01"]["Systems/Beta.md"] == {"final": 1, "claude": 1, "codex": 1}, str(gs2["labels"]["S01"]))


def t_refresh_signal():
    """T7:signal——讀 history 最後一筆考卷輪的 unjudged_rate;無欄=NA;超線 over=yes;恆 rc0。"""
    _need_src("governance/eval")
    import json as _json
    repo = Path(GRAPHCTL).resolve().parent.parent
    script = repo / "governance" / "eval" / "refresh_labels.py"
    d = Path(tempfile.mkdtemp(prefix="gctl-signal-"))
    def _run(lines):
        h = d / f"h{len(lines)}.jsonl"
        h.write_text("\n".join(_json.dumps(x) for x in lines) + "\n", encoding="utf-8")
        return subprocess.run([sys.executable, str(script), "signal", "--history", str(h)],
                              capture_output=True, text=True)
    r1 = _run([{"mode": "goldset", "ts": "2026-08-01"}])
    check("無欄=NA 且 rc0", r1.returncode == 0 and "unjudged_rate=NA" in r1.stdout, r1.stdout)
    r2 = _run([{"mode": "goldset", "unjudged_rate": 0.04, "unjudged_count": 3},
               {"mode": "auto-cochange", "unjudged_rate": 0.99}])
    check("取最後一筆考卷輪(auto 列不算)、未超線 over=no",
          "unjudged_rate=0.04" in r2.stdout and "over=no" in r2.stdout, r2.stdout)
    r3 = _run([{"mode": "goldset", "unjudged_rate": 0.04},
               {"mode": "goldset-transition", "unjudged_rate": 0.12, "unjudged_count": 9}])
    check("transition 輪也算考卷輪、超線 over=yes",
          "unjudged_rate=0.12" in r3.stdout and "over=yes" in r3.stdout, r3.stdout)
    r4 = subprocess.run([sys.executable, str(script), "signal", "--history", str(d / "無.jsonl")],
                        capture_output=True, text=True)
    check("history 缺=rc2", r4.returncode == 2, str(r4.returncode))


def t_eval_touched_universe_bounds():
    """T8 落地後發現修正:評測母體=「計分觸及集」——search 兩臂各取前 10、
    edit=★三條排法各自前 k 的聯集★+全部 pins(2026-09-15 起;原本只有綜合那條)。
    全母體口徑實測連原快照都 54% 未標(金標只批過出卷小池)→ repin 永不可過,母體必須收斂到
    「未標了會實際影響分數」的位置。純函式直測邊界。"""
    _need_src("governance/eval")
    root, _ = _mk_eval_fixture()
    m = _load_retrieval_eval(root)
    legacy = [f"L{i}.md" for i in range(15)]
    ranked = [f"R{i}.md" for i in range(15)] + ["L3.md"]
    t = m._touched_search(legacy, ranked)
    check("search 觸及=兩臂各前10 去重", set(t) == set(legacy[:10]) | set(ranked[:10]), str(t))
    check("legacy 第11名起不入(L12 不在)", "L12.md" not in t, str(t))
    # ★2026-09-15 合約擴張(Issues/尺切換恆等斷言反覆不過 原因二)★:edit 面用三條排法
    # 各自截前 k 算分,而 bm25_p/graph_p 各自驅動一道 gate——那兩條窗裡的未標★會實際
    # 影響分數★,正是本測試 docstring 自己講的收斂判準所要求納入的。舊合約只含綜合窗,
    # 相對於它自己宣告的原則是★漏收★,不是本次改動把母體放寬。
    # ★候選數要遠超上界,上界斷言才分得出來★(code-r1:原本 12 個候選斷言 ≤24,恆真、
    # 對「改回單臂」或「改成五臂」都無鑑別力;實測把實作改回單臂,該測試 7 條全綠)
    res = ([{"node": f"F{i:02d}.md", "pinned": False, "score": 1.0 - i / 100,
             "L": i / 100, "kind": "indirect", "hop": 1 + i % 3} for i in range(40)]
           + [{"node": f"P{i}.md", "pinned": True} for i in range(20)])
    te = m._touched_edit(res, k=8)
    check("全部 pins 仍全入", {f"P{i}.md" for i in range(20)} <= set(te), str(te))
    check("不重複", len(te) == len(set(te)), str(te))
    _fcount = len([x for x in te if x.startswith("F")])
    check("★上界:free 側至多 3 條窗×k★", _fcount <= 3 * 8, f"{_fcount} 個")
    check("★下界:三臂各取前 8、彼此不同 → free 側必多於單臂的 8 個★", _fcount > 8,
          f"只有 {_fcount} 個,等於退化回單臂")
    # 三臂的前 k 全要在觸及集裡(與 _edit_orders 對帳,不靠固定案例猜)
    for name, order in m._edit_orders([x for x in res if not x.get("pinned")]).items():
        check(f"{name} 的前 8 全在觸及集", {x["node"] for x in order[:8]} <= set(te), name)


def _mk_eval_fixture2():
    """雙 commit fixture:c1=基礎三節點;c2=+Delta.md(也講 zebrafish)。回 (root, gs, c1, c2)。"""
    import os
    root, gs = _mk_eval_fixture()
    c1 = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=root,
                        capture_output=True, text=True).stdout.strip()
    (root / "docs" / "kg-knowledge" / "Systems" / "Delta.md").write_text(
        "---\ntype: system\nstatus: done\n---\n# Delta\nzebrafish 新規則,關聯 `src/app.py`。\n",
        encoding="utf-8")
    env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t.t",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t.t"}
    subprocess.run(["git", "add", "-A"], cwd=root, env=env, capture_output=True)
    subprocess.run(["git", "commit", "-qm", "add delta"], cwd=root, env=env, capture_output=True)
    c2 = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=root,
                        capture_output=True, text=True).stdout.strip()
    return root, gs, c1, c2


def t_refresh_snapshot_pinning():
    """code-r1 修:歷史快照釘定路徑真覆蓋——--snapshot c1 看不到 c2 才加的節點(釘定壞掉=翻紅);
    假 ref rc2;釘到無 vault 的 commit 不留 stale worktree;repin 對捏造 target rc2。"""
    _need_src("governance/eval")
    import json as _json
    repo = Path(GRAPHCTL).resolve().parent.parent
    script = repo / "governance" / "eval" / "refresh_labels.py"
    root, gs, c1, c2 = _mk_eval_fixture2()
    gpath = root / "goldset.json"
    gpath.write_text(_json.dumps(gs, ensure_ascii=False), encoding="utf-8")
    r_now = subprocess.run([sys.executable, str(script), "delta", "--goldset", str(gpath),
                            "--repo", str(root), "--json", "--out", str(root / "dn")],
                           capture_output=True, text=True)
    d_now = _json.loads((root / "dn.json").read_text(encoding="utf-8"))
    all_now = [n for c in d_now["cases"] for n in c["unjudged"]]
    check("現況 delta 看得到 c2 節點 Delta", any("Delta.md" in n for n in all_now), str(all_now))
    r_c1 = subprocess.run([sys.executable, str(script), "delta", "--goldset", str(gpath),
                           "--repo", str(root), "--snapshot", c1, "--json", "--out", str(root / "d1")],
                          capture_output=True, text=True)
    check("--snapshot c1 rc0", r_c1.returncode == 0, r_c1.stderr[-300:])
    d_c1 = _json.loads((root / "d1.json").read_text(encoding="utf-8"))
    all_c1 = [n for c in d_c1["cases"] for n in c["unjudged"]]
    check("★釘定生效:c1 看不到 Delta(釘定壞掉此條翻紅)★",
          not any("Delta.md" in n for n in all_c1), str(all_c1))
    r_bad = subprocess.run([sys.executable, str(script), "delta", "--goldset", str(gpath),
                            "--repo", str(root), "--snapshot", "beefdead0bad"],
                           capture_output=True, text=True)
    check("假 ref 釘定失敗=rc2(硬性,非退回現況)", r_bad.returncode == 2, str(r_bad.returncode))
    # 釘到「有 commit 但無 docs vault」→ False 且不留 stale worktree 登記
    novault = Path(tempfile.mkdtemp(prefix="gctl-novault-")) / "r"
    (novault / "x").mkdir(parents=True)
    (novault / "x" / "f.txt").write_text("1", encoding="utf-8")
    import os
    env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t.t",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t.t"}
    for cmd in (["git", "init", "-q"], ["git", "add", "-A"], ["git", "commit", "-qm", "c"]):
        subprocess.run(cmd, cwd=novault, env=env, capture_output=True)
    nv1 = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=novault,
                         capture_output=True, text=True).stdout.strip()
    (novault / "docs" / "kg-knowledge").mkdir(parents=True)
    (novault / "docs" / "kg-knowledge" / "N.md").write_text("---\ntype: system\nstatus: done\n---\n# N\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=novault, env=env, capture_output=True)
    subprocess.run(["git", "commit", "-qm", "c2"], cwd=novault, env=env, capture_output=True)
    m = _load_retrieval_eval(novault)
    ok = m.pin_snapshot(nv1)   # c1 無 docs vault
    wl = subprocess.run(["git", "worktree", "list"], cwd=novault, capture_output=True, text=True).stdout
    check("無 vault commit 釘定回 False", ok is False, str(ok))
    check("★不留 stale worktree(登記清乾淨)★", "lumos-eval-snap" not in wl, wl)
    # repin:target 為捏造 sha → rc2(驗證存在性,不寫)
    before = gpath.read_bytes()
    r_fk = subprocess.run([sys.executable, str(script), "repin", "--goldset", str(gpath),
                           "--repo", str(root), "--target", "beefdead0bad"],
                          capture_output=True, text=True)
    check("repin 捏造 target=rc2 且不寫", r_fk.returncode == 2 and gpath.read_bytes() == before,
          f"rc={r_fk.returncode}")
    # repin:非 git repo → rc2(head 解析失敗不得靜默通過)
    ng = Path(tempfile.mkdtemp(prefix="gctl-nogit-")) / "r"
    (ng / "docs" / "kg-knowledge").mkdir(parents=True)
    r_ng = subprocess.run([sys.executable, str(script), "repin", "--goldset", str(gpath),
                           "--repo", str(ng), "--target", "abc1234"],
                         capture_output=True, text=True)
    check("非 git repo repin=rc2", r_ng.returncode == 2, str(r_ng.returncode))


def t_refresh_atomic_and_lock():
    """code-r1 修:①原子寫鑑別測試——攔截 os.replace 令其炸,原檔必須完好(裸寫實作此條翻紅);
    ②寫入鎖——鎖被持有時 apply 快速失敗不寫。"""
    _need_src("governance/eval")
    import json as _json, importlib.util
    repo = Path(GRAPHCTL).resolve().parent.parent
    spec = importlib.util.spec_from_file_location("refresh_labels_t", repo / "governance" / "eval" / "refresh_labels.py")
    rl = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rl)
    d = Path(tempfile.mkdtemp(prefix="gctl-atomic-"))
    tgt = d / "g.json"
    tgt.write_text('{"orig": true}', encoding="utf-8")
    orig_replace = rl.os.replace
    def boom(*a, **k):
        raise OSError("simulated crash at replace")
    rl.os.replace = boom
    try:
        try:
            rl._atomic_write_json(tgt, {"new": 1})
        except OSError:
            pass
        check("★replace 炸掉時原檔完好(裸寫實作此條翻紅)★",
              _json.loads(tgt.read_text(encoding="utf-8")) == {"orig": True}, tgt.read_text(encoding="utf-8"))
    finally:
        rl.os.replace = orig_replace
    # ② 鎖:持鎖時 apply 不寫、非零退出、訊息講清楚
    import fcntl
    root, gs = _mk_eval_fixture()
    gpath = root / "goldset.json"
    gpath.write_text(_json.dumps(gs, ensure_ascii=False), encoding="utf-8")
    (root / "m.json").write_text(_json.dumps({"agreed": {"S01": {"Projects/Gamma.md": 2}}, "disputed": {}, "degraded": False}), encoding="utf-8")
    lock = open(str(gpath) + ".lock", "w")
    fcntl.flock(lock, fcntl.LOCK_EX)
    before = gpath.read_bytes()
    r = subprocess.run([sys.executable, str(repo / "governance" / "eval" / "refresh_labels.py"),
                        "apply", "--merge", str(root / "m.json"), "--goldset", str(gpath)],
                       capture_output=True, text=True)
    fcntl.flock(lock, fcntl.LOCK_UN); lock.close()
    check("持鎖時 apply 非零退出", r.returncode != 0, str(r.returncode))
    check("持鎖時 goldset 不寫", gpath.read_bytes() == before, "")
    check("鎖衝突訊息講清楚", "鎖" in r.stderr or "lock" in r.stderr.lower(), r.stderr[-200:])


def t_refresh_full_chain_and_eval_e2e():
    """code-r1 修:①S2 端到端鏈——delta 真輸出→雙評審→merge→apply(含 degraded 半鏈)→repin 綠;
    ②retrieval_eval main() CLI 真跑——stdout 未標行+history 三新欄+--snapshot=transition。"""
    _need_src("governance/eval")
    import json as _json, os
    repo = Path(GRAPHCTL).resolve().parent.parent
    script = repo / "governance" / "eval" / "refresh_labels.py"
    root, gs, c1, c2 = _mk_eval_fixture2()
    gpath = root / "goldset.json"
    gpath.write_text(_json.dumps(gs, ensure_ascii=False), encoding="utf-8")
    # ① 鏈:delta 輸出當 rater 底稿
    subprocess.run([sys.executable, str(script), "delta", "--goldset", str(gpath),
                    "--repo", str(root), "--json", "--out", str(root / "dc")],
                   capture_output=True, text=True)
    d = _json.loads((root / "dc.json").read_text(encoding="utf-8"))
    a = {c["id"]: {n: 0 for n in c["unjudged"]} for c in d["cases"]}
    b = _json.loads(_json.dumps(a))
    first_cid = d["cases"][0]["id"]; first_node = d["cases"][0]["unjudged"][0]
    b[first_cid][first_node] = 1   # 製造一筆 1v0 不一致
    (root / "ra.json").write_text(_json.dumps(a), encoding="utf-8")
    (root / "rb.json").write_text(_json.dumps(b), encoding="utf-8")
    subprocess.run([sys.executable, str(script), "merge", "--a", str(root / "ra.json"),
                    "--b", str(root / "rb.json"), "--out", str(root / "mc.json")],
                   capture_output=True, text=True)
    adj = {first_cid: {first_node: {"final": 0, "by": "user", "why": "chain 測試"}}}
    (root / "adjc.json").write_text(_json.dumps(adj, ensure_ascii=False), encoding="utf-8")
    r_apply = subprocess.run([sys.executable, str(script), "apply", "--merge", str(root / "mc.json"),
                              "--goldset", str(gpath), "--adjudication", str(root / "adjc.json")],
                             capture_output=True, text=True)
    check("鏈:apply rc0", r_apply.returncode == 0, r_apply.stderr[-300:])
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=root,
                          capture_output=True, text=True).stdout.strip()
    r_repin = subprocess.run([sys.executable, str(script), "repin", "--goldset", str(gpath),
                              "--repo", str(root), "--target", head],
                             capture_output=True, text=True)
    check("鏈:補標後 repin 綠", r_repin.returncode == 0, r_repin.stderr[-400:])
    gs_after = _json.loads(gpath.read_text(encoding="utf-8"))
    check("鏈:goldset 解析無損且既有標註零變動",
          gs_after["labels"]["S01"]["Systems/Beta.md"] == {"final": 1, "claude": 1, "codex": 1}, "")
    # ①b degraded 半鏈:B 缺 → merge degraded → apply(全人裁)→ gemini 欄=None
    root2, gs2 = _mk_eval_fixture()
    g2 = root2 / "goldset.json"
    g2.write_text(_json.dumps(gs2, ensure_ascii=False), encoding="utf-8")
    (root2 / "ra.json").write_text(_json.dumps({"S01": {"Projects/Gamma.md": 1}}), encoding="utf-8")
    subprocess.run([sys.executable, str(script), "merge", "--a", str(root2 / "ra.json"),
                    "--out", str(root2 / "m2.json")], capture_output=True, text=True)
    (root2 / "adj2.json").write_text(_json.dumps({"S01": {"Projects/Gamma.md": {"final": 1, "by": "user"}}}), encoding="utf-8")
    subprocess.run([sys.executable, str(script), "apply", "--merge", str(root2 / "m2.json"),
                    "--goldset", str(g2), "--adjudication", str(root2 / "adj2.json")],
                   capture_output=True, text=True)
    lab = _json.loads(g2.read_text(encoding="utf-8"))["labels"]["S01"]["Projects/Gamma.md"]
    check("degraded 半鏈:gemini 欄落地為 None", lab.get("gemini") is None and lab["final"] == 1, str(lab))
    # ② eval CLI e2e(history 寫入導向 fixture,避免污染真帳)
    hist = root / "hist.jsonl"
    env = {**os.environ, "LUMOS_EVAL_HISTORY": str(hist)}
    r_ev = subprocess.run([sys.executable, str(repo / "governance" / "eval" / "retrieval_eval.py"),
                           "--goldset", str(gpath), "--split", "held", "--live-vault"],
                          capture_output=True, text=True, env=env, cwd=root)
    check("eval CLI e2e:stdout 有未標行", "unjudged(held 評測母體)" in r_ev.stdout, r_ev.stdout[-400:])
    rec = _json.loads(hist.read_text(encoding="utf-8").splitlines()[-1])
    check("eval CLI e2e:history 三新欄落帳", all(k in rec for k in ("goldset_snapshot", "unjudged_count", "unjudged_rate")), str(rec)[:300])
    check("★--live-vault 未釘定時 goldset_snapshot 必須誠實記 None★", rec["goldset_snapshot"] is None, str(rec.get("goldset_snapshot")))
    env_tr = {**env, "LUMOS_EVAL_ROOT": str(root)}
    r_tr = subprocess.run([sys.executable, str(repo / "governance" / "eval" / "retrieval_eval.py"),
                           "--goldset", str(gpath), "--split", "held", "--snapshot", c1],
                          capture_output=True, text=True, env=env_tr, cwd=root)
    rec2 = _json.loads(hist.read_text(encoding="utf-8").splitlines()[-1])
    check("--snapshot 輪:mode=goldset-transition 且 goldset_snapshot=c1",
          rec2["mode"] == "goldset-transition" and rec2["goldset_snapshot"] == c1, str(rec2)[:300])


def t_eval_scoring_llm_free_guard():
    """spec 合約候選④守衛:計分腳本不得出現 LLM 呼叫痕跡(靜態 drift guard,粗但有牙)。"""
    _need_src("governance/eval")
    repo = Path(GRAPHCTL).resolve().parent.parent
    src = (repo / "governance" / "eval" / "retrieval_eval.py").read_text(encoding="utf-8")
    for tok in ("generativelanguage", "anthropic", "openai", "gemini -m", "claude -p"):
        check(f"計分路徑無 LLM 痕跡:{tok}", tok not in src, tok)
