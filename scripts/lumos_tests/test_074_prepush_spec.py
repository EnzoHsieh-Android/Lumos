# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_074_prepush_spec:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 代碼審 code-筆記指令健檢與規格閘小修 r1 修正 ──

def _sga_done_first(tag, clauses=None, body=""):
    """風險低計劃留痕、再另一個提交把狀態改成 done(之後的推送範圍起點就已經是 done)→ (d, kg, p)。"""
    d, kg, p = _sg_push_setup(tag, clauses=clauses, body=body)
    p.write_text(p.read_text(encoding="utf-8").replace("status: doing", "status: done"), encoding="utf-8")
    _sg_commit(d, "done")
    return d, kg, p


def t_prepush_spec_gate_done_stale_only_reminds():
    """[代碼審 r1 正1] 推送前就已完成的計劃,只有條款改過讓留痕對不上、測試照綠 → 只提醒放行。
    現在判成風險高的不在寬待裡,照擋(t_prepush_old_nonempty_nogo_record_blocks、t_prepush_spec_gate_done_in_range)。"""
    d, kg, p = _sga_done_first("cr1b")
    (d / "tests" / "flip.ok").write_text("")
    p.write_text(p.read_text(encoding="utf-8").replace("系統應回 200", "系統應回 201"), encoding="utf-8")
    _sg_commit(d, "edit clause")
    r = _ng_push(kg, d)
    check("① 過期、測試綠:只提醒放行", r.returncode == 0 and "已完成" in r.stdout, r.stdout[-500:])
    p.write_text(p.read_text(encoding="utf-8") + "\n- 不做退款\n", encoding="utf-8")
    _sg_commit(d, "danger")
    r = _ng_push(kg, d)
    check("② 完成後補了危險詞、現在判成風險高:擋", r.returncode == 1 and _ng_high_reason(r), r.stdout[-700:])


def t_prepush_spec_gate_done_gone_still_runs_rest():
    """[代碼審 r1 正2] 推送前就已完成的計劃:一支留痕測試找不到(改名)、另一支照樣紅 → 跑找得到的那支、紅了擋。
    (找得到的都綠時只提醒放行,由 t_prepush_spec_gate_done_in_range ④ 守;只剩找不到的由同支 ⑤ 守。)"""
    d, kg, p = _sga_done_first("cr2", clauses=["- [S1] 系統應回 200 [test:t_flip]", "- [S2] 系統應回 404 [test:t_red2]"])
    tf = d / "tests" / "test_x.py"
    tf.write_text(tf.read_text(encoding="utf-8").replace("def t_flip():", "def t_flip_renamed():"), encoding="utf-8")
    p.write_text(p.read_text(encoding="utf-8").replace("# 甲\n", "# 甲\n\n補一句說明。\n"), encoding="utf-8")
    _sg_commit(d, "rename + prose")
    r = run(kg, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d))
    check("①一支找不到、另一支紅:擋並點名紅的那支", r.returncode == 1 and "t_red2" in r.stdout, r.stdout[-600:])


def t_prepush_spec_gate_done_this_push_is_strict():
    """[代碼審 r1 安1] 同一次推送才把 doing 改成 done:不算「推送前就已完成」,留痕過期照擋、測試找不到照擋(不能拿改狀態繞過)。"""
    d, kg, p = _sg_push_setup("cr3")
    (d / "tests" / "flip.ok").write_text("")
    p.write_text(p.read_text(encoding="utf-8").replace("status: doing", "status: done").replace("系統應回 200", "系統應回 201"), encoding="utf-8")
    _sg_commit(d, "done + edit clause")
    r = run(kg, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d))
    check("①這次才改 done、留痕過期:擋", r.returncode == 1 and "過期" in r.stdout, r.stdout[-500:])
    d2, kg2, p2 = _sg_push_setup("cr3b")
    tf = d2 / "tests" / "test_x.py"
    tf.write_text(tf.read_text(encoding="utf-8").replace("def t_flip():", "def t_flip_renamed():"), encoding="utf-8")
    p2.write_text(p2.read_text(encoding="utf-8").replace("status: doing", "status: done"), encoding="utf-8")
    _sg_commit(d2, "rename + done")
    r = run(kg2, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d2))
    check("②這次才改 done、測試找不到:擋", r.returncode == 1, r.stdout[-500:])


def t_summary_write_follows_gate_and_nongit():
    """[代碼審 r1 正3、邊2] 摘要寫前檢查照 note_shape 總開關:gate=off 兩支都不擋、gate=warn 寫入並印提醒;
    不是 git 專案時 summary-line 照改動前的行為寫入(不跑檢查),summary-add 擋下講要在 git 專案裡用。"""
    bad = "FACT:付款服務回 200 [confirmed:2026-10-15]"
    for mode, want_rc in (("off", 0), ("warn", 0)):
        root = _nh_repo(cfg={"note_shape": {"gate": mode}})
        p = _nh_node(root, "Pay", summary="KEY:甲")
        _nh_commit(root, "init")
        r = run(root / "docs" / "kg-knowledge", "summary-add", "Systems/Pay", bad)
        check(f"①gate={mode}:summary-add 寫入", r.returncode == want_rc and bad in _sl_summary(p), (r.stdout + r.stderr, _sl_summary(p)))
        if mode == "warn":
            check("②gate=warn:印提醒", "提醒" in r.stderr, r.stderr)
        r = run(root / "docs" / "kg-knowledge", "summary-line", "Systems/Pay", "KEY:甲", bad.replace("200", "201"))
        check(f"③gate={mode}:summary-line 寫入", r.returncode == 0, r.stdout + r.stderr)
    v = mkvault()
    write(v, "Systems/Pay.md", "type: system\nstatus: doing\nupdated: 2026-01-01\nsummary: |-\n  KEY:甲", "# Pay\n")
    p = v / "Systems" / "Pay.md"
    r = run(v, "summary-line", "Systems/Pay", "KEY:甲", "KEY:甲甲")
    check("④不是 git:summary-line 照舊寫入", r.returncode == 0 and "KEY:甲甲" in p.read_text(encoding="utf-8"), r.stdout + r.stderr)
    r = run(v, "summary-add", "Systems/Pay", "KEY:乙")
    check("⑤不是 git:summary-add 擋下、講要在 git 專案裡用", r.returncode == 2 and "git" in r.stderr and "KEY:乙" not in p.read_text(encoding="utf-8"), r.stdout + r.stderr)


def t_ref_path_spaced_dir_not_cut():
    """[代碼審 r1 邊1] 帶空白的路徑(後面不是旗標)照整串核對:不存在就報 missing、不被截成存在的前綴;
    「路徑加旗標」(第一個詞之後有 - 開頭的詞)才只核對第一個詞。doctor P 段同一支判法。"""
    root = _rp_repo()
    _nh_file(root, "src/app/m.py")
    md = root / "plan.md"
    md.write_text("`src/app v2/gone.py`、`src/中文 目錄/不存在.py`、`scripts/e2e.sh --cleanup`、`src/a.py extra words`\n", encoding="utf-8")
    rc, st, d = _rp_refcheck(root, md)
    check("①帶空白的不存在路徑:整串報 missing", st.get("src/app v2/gone.py") == "missing" and st.get("src/中文 目錄/不存在.py") == "missing", str(st))
    check("②沒有被截成存在的前綴", "src/app" not in st and "src/中文" not in st, str(st))
    check("③路徑加旗標:只核對第一個詞", st.get("scripts/e2e.sh") == "ok", str(st))
    check("④rc1(有缺檔)", rc == 1, str(rc))
    _nh_node(root, "S", body="\n`src/app v2/gone.py` 與 `scripts/e2e.sh --cleanup`\n")
    _nh_commit(root, "s")
    p = _rp_doctor_p(root)
    check("⑤doctor P 段:帶空白的缺檔整串列出、帶旗標的不列", "src/app v2/gone.py(已不存在)" in p and "e2e.sh" not in p, p)


def t_lint_excluded_line_many_spaces_fast():
    """[代碼審 r1 資1] 已排除行冒號後接幾千個空白、沒有第二個冒號:lint 照樣唸「冒號沒寫對」,而且不會因為正則回溯變慢
    (舊判法 1600 個空白要 7 秒、3000 個推算 50 秒)。"""
    import time as _t
    m = _load_lumos_inproc()
    text = "---\ntype: project\n---\n# 甲\n\n## 實務隱患\n\n- 已排除：" + " " * 3000 + "x\n"
    n = type("N", (), {"fields": {"type": "project"}})()
    t0 = _t.monotonic()
    out = m._lint_excluded_lines(n, text)
    dt = _t.monotonic() - t0
    check("①照樣唸冒號沒寫對", len(out) == 1 and "冒號沒寫對" in out[0], str(out)[:200])
    check("②一秒內跑完", dt < 1.0, f"{dt:.2f}s")


def t_refcheck_planned_many_paths_linear():
    """[代碼審 r1 資2] 一份文件 8000 條標了新增的路徑加 8000 條不存在的路徑:refcheck 在 4 秒內跑完(標了新增的集合只算一次;
    舊寫法每個缺檔重算一次集合,8000 條實測 9 秒)。量的是子程序實際用掉的 CPU 時間、不是牆鐘時間:2026-11-08 主線 CI 16 份切片
    同時跑,牆鐘量到 8.27 秒判紅,本機同一版連跑三次都在 4 秒內(機器忙時排隊的時間不算程式慢)。"""
    import resource as _rs
    root = _rp_repo()
    md = root / "plan.md"
    md.write_text("".join(f"`src/new_{i}.py`(新增)\n`src/gone_{i}.py`\n" for i in range(8000)), encoding="utf-8")
    r0 = _rs.getrusage(_rs.RUSAGE_CHILDREN)
    rc, st, d = _rp_refcheck(root, md)
    r1 = _rs.getrusage(_rs.RUSAGE_CHILDREN)
    dt = (r1.ru_utime - r0.ru_utime) + (r1.ru_stime - r0.ru_stime)
    check("①計數對", d.get("planned") == 8000 and d.get("missing") == 8000, str({k: d.get(k) for k in ("planned", "missing")}))
    check("②子程序 CPU 時間 4 秒內", dt < 4.0, f"{dt:.2f}s")


def t_spec_gate_pick_bad_ts():
    """[代碼審 r1 正4] 兩本帳的留痕有一筆 ts 讀不懂:不崩,讀得懂的那筆勝;兩筆都讀不懂取先列的(同時間取先列,代碼審 r2 G7)。"""
    m = _load_lumos_inproc()
    good = {"token": "A", "ts": "2026-10-15T10:00:00+08:00"}
    bad = {"token": "B", "ts": "2026-10-15T11:00:00"}
    check("①讀不懂的排最前、讀得懂的勝(兩種來源)", m._spec_gate_pick(good, [bad]) is good and m._spec_gate_pick(bad, [good]) is good, "")
    b2 = {"token": "C", "ts": "壞"}
    check("②兩筆都讀不懂:不崩、本機那筆優先(同時間規則,代碼審 r3 G2)", m._spec_gate_pick(bad, [b2]) is bad, "")


def t_ref_path_ignored_dir_trailing_slash():
    """[代碼審 r1 正5] .gitignore 寫 scripts/runtime/(只認目錄)、筆記寫 `scripts/runtime/`:refcheck 列成 ignored,不報 missing;
    問 git 時保留結尾斜線(拿掉斜線 git 不知道它是目錄、回不忽略)。"""
    root = _rp_repo()
    (root / ".gitignore").write_text("scripts/runtime/\n", encoding="utf-8")
    _nh_commit(root, "ignore dir")
    md = root / "plan.md"
    md.write_text("`scripts/runtime/` 與 `scripts/runtime/state.json`\n", encoding="utf-8")
    rc, st, d = _rp_refcheck(root, md)
    check("①目錄寫法:ignored", st.get("scripts/runtime/") == "ignored", str(st))
    check("②目錄底下的檔:ignored、rc0", st.get("scripts/runtime/state.json") == "ignored" and rc == 0, str((rc, st)))


def t_summary_add_nth_needs_after():
    """[代碼審 r1 邊6] summary-add 帶 --nth 卻沒帶 --after:rc2 不寫(原本靜默忽略)。"""
    _root, v, p = _sl_vault("KEY:甲")
    before = p.read_text(encoding="utf-8")
    r = run(v, "summary-add", "Systems/Pay", "KEY:乙", "--nth", "2")
    check("①rc2、檔不動、講要配 --after", r.returncode == 2 and p.read_text(encoding="utf-8") == before and "--after" in r.stderr, r.stdout + r.stderr)


def t_spec_gate_manual_red_checks_uncommitted():
    """[代碼審 r1 安3] 規格閘教「實作後補跑紅」時先看前置條件:工作目錄有還沒提交的改動 → 先警告「先提交,不然換回去會丟掉實作」;
    乾淨時不印這句。換回來的那一步用 --source=HEAD。"""
    d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "cr9")
    (d / "tests" / "flip.ok").write_text("")
    _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:t_flip]"])
    _sg_commit(d, "impl + plan")
    r = run(kg, "spec-gate", "Projects/甲_計劃")
    check("①乾淨:不印還沒提交的警告、換回步驟用 --source=HEAD", r.returncode == 1 and "還沒提交的改動" not in r.stdout
          and "git restore --source=HEAD" in r.stdout, r.stdout[-800:])
    (d / "tests" / "run.py").write_text((d / "tests" / "run.py").read_text(encoding="utf-8") + "# wip\n", encoding="utf-8")
    r = run(kg, "spec-gate", "Projects/甲_計劃")
    check("②有還沒提交的改動:先警告", r.returncode == 1 and "還沒提交的改動" in r.stdout, r.stdout[-800:])


# ── 代碼審 code-筆記指令健檢與規格閘小修 r2 修正 ──

def t_ref_path_command_without_flag():
    """[代碼審 r2 G1:正1、邊1、整2、通1] 第一個詞是存在的檔、第二個詞不像路徑(沒有 / 也沒有副檔名)→ 當一行指令,只核對第一個詞;
    帶旗標、帶子命令、後面接中文說明都一樣。第二個詞像路徑(有 / 或副檔名)、或第一個詞不存在 → 照整串核對(帶空白的缺檔照報 missing)。
    doctor P 段同一支判法。"""
    root = _rp_repo()
    _nh_file(root, "src/app/m.py")
    md = root / "plan.md"
    md.write_text("`scripts/e2e.sh doctor`、`scripts/e2e.sh search 詞 詞`、`src/a.py 的某函式`、`scripts/e2e.sh dispatch --spec x/y.md`、"
                  "`src/app v2/gone.py`、`src/app v2.py`、`src/中文 目錄/不存在.py`\n", encoding="utf-8")
    rc, st, d = _rp_refcheck(root, md)
    check("①子命令、中文說明、後面帶路徑參數的指令:只核對第一個詞、ok",
          st.get("scripts/e2e.sh") == "ok" and st.get("src/a.py") == "ok" and not any(k.startswith("scripts/e2e.sh ") for k in st), str(st))
    check("②第二個詞像路徑:照整串報 missing", st.get("src/app v2/gone.py") == "missing" and st.get("src/app v2.py") == "missing", str(st))
    check("③第一個詞不存在:照整串報 missing", st.get("src/中文 目錄/不存在.py") == "missing", str(st))
    _nh_node(root, "S", body="\n跑 `scripts/e2e.sh doctor`;缺的 `src/app v2/gone.py`\n")
    _nh_commit(root, "s")
    p = _rp_doctor_p(root)
    check("④doctor P 段:子命令不列、帶空白的缺檔照列", "e2e.sh" not in p and "src/app v2/gone.py(已不存在)" in p, p)


def t_prepush_spec_gate_done_stale_red_blocks():
    """[代碼審 r2 G3:通2] 推送前就已完成的計劃、留痕過期、留痕裡的測試紅 → 擋(寬待只寬待過期本身,真紅照擋)。"""
    d, kg, p = _sga_done_first("cr2a")
    p.write_text(p.read_text(encoding="utf-8").replace("系統應回 200", "系統應回 201"), encoding="utf-8")
    _sg_commit(d, "edit clause, test still red")
    r = run(kg, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d))
    check("①過期+測試紅:擋並點名", r.returncode == 1 and "t_flip" in r.stdout, r.stdout[-500:])


def t_prepush_spec_gate_done_three_dot_base():
    """[代碼審 r2 G4:架1] 三點範圍 X...HEAD 的起點是 merge-base:merge-base 那一版計劃已 done → 照「推送前就已完成」寬待;
    舊寫法拿左端點 X(那條分支上計劃被改回 doing)當起點,會誤判成這次才改 done、照嚴的擋。"""
    import subprocess as sp
    d, kg, p = _sga_done_first("cr2b")
    sp.run(["git", "-C", str(d), "checkout", "-q", "-b", "other"], capture_output=True)
    p.write_text(p.read_text(encoding="utf-8").replace("status: done", "status: doing"), encoding="utf-8")
    _sg_commit(d, "other: back to doing")
    sp.run(["git", "-C", str(d), "checkout", "-q", "-"], capture_output=True)
    (d / "tests" / "flip.ok").write_text("")
    p.write_text(p.read_text(encoding="utf-8").replace("系統應回 200", "系統應回 201"), encoding="utf-8")
    _sg_commit(d, "main: edit clause")
    r = run(kg, "spec-gate", "--push-check", "other...HEAD", "--repo", str(d))
    check("①三點範圍:起點取 merge-base(已 done)、只提醒放行", r.returncode == 0 and "已完成" in r.stdout, r.stdout[-500:])


def t_note_shape_negation_clause_punct_unicode():
    """[代碼審 r2 G5:邊2、通4] 「時」「前」後面接任何 Unicode 標點都算子句記號(半形句點、引號、方括號、書名號…),
    只扣斜線、連字號類、底線(並列詞);「只要…就」「等到…才」這種配對才算條件開頭(只要求、等到期照舊算現況)。"""
    m = _load_lumos_inproc()
    quiet = ("資料還沒回來時.", "資料還沒回來時\"載入中\"", "還沒登入時[顯示]", "還沒登入時“顯示”", "還沒回來時】x", "還沒回來時〈x〉",
             "只要尚未登入就導到登入頁", "等到檔案還沒鎖住才寫入")
    loud = ("尚未登入時/顯示登入", "尚未部署前-測", "尚未上線前_備註", "只要求尚未上線", "等到期尚未付款")
    for s in quiet:
        check(f"①子句不唸:{s}", m._ns_negation_hits(s)[1] == [], str(m._ns_negation_hits(s)))
    for s in loud:
        check(f"②現況句照唸:{s}", m._ns_negation_hits(s)[1] != [], str(m._ns_negation_hits(s)))


def t_spec_gate_manual_red_ignores_bookkeeping():
    """[代碼審 r2 G6:正3、邊3、通9] 補跑紅前的「還沒提交」警告:只有簿記檔(治理帳、審查帳…)髒時不印;
    沒被追蹤的新實作檔也算(第 3 步換空殼會覆寫它)。"""
    d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "cr2c")
    (d / "tests" / "flip.ok").write_text("")
    _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:t_flip]"])
    gl = d / "docs" / ".governance-log.jsonl"
    gl.write_text('{"x": 1}\n', encoding="utf-8")
    _sg_commit(d, "impl + plan + ledger")
    gl.write_text(gl.read_text(encoding="utf-8") + '{"x": 2}\n', encoding="utf-8")
    r = run(kg, "spec-gate", "Projects/甲_計劃")
    check("①只有簿記檔髒:不警告", r.returncode == 1 and "還沒提交的改動" not in r.stdout, r.stdout[-600:])
    (d / "src_new.py").write_text("x = 1\n", encoding="utf-8")
    r = run(kg, "spec-gate", "Projects/甲_計劃")
    check("②沒被追蹤的新實作檔:警告", r.returncode == 1 and "還沒提交的改動" in r.stdout, r.stdout[-600:])


def t_spec_gate_pick_same_second_keeps_local():
    """[代碼審 r2 G7:正2、通3] 先依 token 去重再比時間;同一秒時取先列的(呼叫端把本機審查帳那筆放最前):
    (本機 B, 治理帳 A, 治理帳 B)三筆同秒 → B。ts 讀不懂的照樣排最前。"""
    m = _load_lumos_inproc()
    ts = "2026-10-15T10:00:00+08:00"
    a, b = {"token": "A", "ts": ts}, {"token": "B", "ts": ts}
    check("①(B,A,B) 同秒 → B", m._spec_gate_pick(b, [a, dict(b)]) is b, "")
    later = {"token": "C", "ts": "2026-10-15T10:00:01+08:00"}
    check("②較晚的照樣勝", m._spec_gate_pick(b, [a, later]) is later, "")


def t_door_exclusions_many_spaces_fast():
    """[代碼審 r2 G8:資1、架3] 冒號前置檢查搬進 _excluded_line 本身:規格閘判門走的 _door_exclusions 也不會被長空白行卡住。"""
    import time as _t
    m = _load_lumos_inproc()
    text = "# 甲\n\n## 實務隱患\n\n- 已排除：" + " " * 3000 + "x\n- 已排除:金流:這份計劃不碰收費流程\n"
    t0 = _t.monotonic()
    found, _nos = m._door_exclusions(text)
    dt = _t.monotonic() - t0
    check("①合格的那行照認", found.get("金流") == "這份計劃不碰收費流程", str(found))
    check("②一秒內跑完", dt < 1.0, f"{dt:.2f}s")


def t_summary_line_git_broken_still_checks():
    """[代碼審 r2 安1] summary-line 只在「確定不是 git 專案」時跳過寫前檢查;git 跑不起來(逾時、壞掉)時擋下,不當成非 git 放過。"""
    m = _load_lumos_inproc()
    _root, v, p = _sl_vault("KEY:付款")
    env = m.Env(v)
    orig = m._is_git_worktree
    m._is_git_worktree = lambda root: None
    try:
        rc = m.cmd_summary_line(env, "Systems/Pay", "KEY:付款", "FACT:付款服務回 200 [confirmed:2026-10-15]")
    finally:
        m._is_git_worktree = orig
    check("①git 判不了:擋(rc2)", rc == 2, str(rc))


def t_cochange_empty_diff_is_error():
    """[代碼審 r2 架2] cochange check 跟 home check、note-shape 同一條:沒帶範圍照 --staged;--diff 給空字串是範圍寫錯,rc2,不悄悄改查暫存區。"""
    import subprocess as sp
    root = _nh_repo()
    _nh_commit(root, "init")
    r = sp.run([sys.executable, GRAPHCTL, "cochange", "check", "--diff", "", "--repo", str(root)], capture_output=True, text=True)
    check("①--diff \"\":rc2", r.returncode == 2 and "照 --staged" not in r.stderr, r.stderr[-300:])


def t_doctor_s8_worktree_symlink_node_not_home():
    """[代碼審 r2 通5] 工作目錄裡未追蹤的節點是捷徑檔(指到 repo 外)→ 不跟、不當家:那支檔照列沒家。"""
    import subprocess as sp
    root = _nh_repo()
    _nh_file(root, "src/app.py")
    _nh_commit(root, "init")
    outside = Path(tempfile.mkdtemp(prefix="gctl-symnode-")) / "x.md"
    outside.write_text("---\ntype: system\nstatus: doing\nabout_code:\n  - src/app.py\nsummary: |-\n  KEY:x\n---\n# x\n", encoding="utf-8")
    (root / "docs" / "kg-knowledge" / "Systems" / "連結.md").symlink_to(outside)
    out = sp.run([sys.executable, GRAPHCTL, "--vault", str(root / "docs" / "kg-knowledge"), "doctor"], capture_output=True, text=True).stdout
    s8 = out[out.find("[S8]"):out.find("[S9]")]
    check("①捷徑檔節點不當家:src/app.py 照列、不算家還沒提交", "src/app.py" in s8 and "還沒提交" not in s8, s8)


def t_doctor_s14_reads_governance_only():
    """[代碼審 r2 通6] 本機審查帳不在(乾淨 clone)、只有治理帳有規格閘留痕 → doctor S14 段照樣列出那份計劃。"""
    import subprocess as sp
    d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "cr2d")
    _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:t_flip]"])
    run(kg, "spec-gate", "Projects/甲_計劃", expect_rc=0)
    (kg.parent / ".canary-log.jsonl").unlink()
    out = sp.run([sys.executable, GRAPHCTL, "--vault", str(kg), "doctor"], capture_output=True, text=True).stdout
    s14 = out[out.find("[S14]"):out.find("[S15]")]
    check("①只有治理帳:S14 段照列", "甲" in s14 and "規格閘當時" in s14, s14)


def t_drift_fix_shape_follows_gate():
    """[代碼審 r2 架5] 寫入前形狀檢查(drift fix 與摘要寫入共用)照 note_shape 總開關:off 不擋、warn 只提醒(印一句)、預設擋。"""
    import io, contextlib
    m = _load_lumos_inproc()
    bad = [("FACT:付款服務回 200 [confirmed:2026-10-15]", "summary")]
    for mode, want_err in ((None, True), ("warn", False), ("off", False)):
        root = _nh_repo(cfg={"note_shape": {"gate": mode}} if mode else None)
        _nh_commit(root, "init")
        buf = io.StringIO()
        with contextlib.redirect_stderr(buf):
            err = m._drift_fix_shape_err(root, bad)
        check(f"①gate={mode or '預設'}:{'擋' if want_err else '不擋'}", bool(err) == want_err, str(err))
        if mode == "warn":
            check("②warn 印提醒", "提醒" in buf.getvalue(), buf.getvalue())


# ── 代碼審 code-筆記指令健檢與規格閘小修 r3 修正(上限輪) ──

def _sga3_done_then(tag, mutate):
    """推送前就已完成的風險低計劃(留痕測試綠),再提交一次 mutate(d, kg, p) 的改動 → push-check HEAD~1..HEAD 的結果。"""
    d, kg, p = _sga_done_first(tag)
    (d / "tests" / "flip.ok").write_text("")
    _sg_commit(d, "impl green")
    mutate(d, kg, p)
    _sg_commit(d, "mutate")
    return run(kg, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d))


def t_prepush_spec_gate_done_fingerprint_only_reminds():
    """[代碼審 r3 G1] 推送前就已完成的計劃,條款指紋對不上(改了條款)、測試綠 → 只提醒放行(寬待的兩種之一)。"""
    r = _sga3_done_then("rr3a", lambda d, kg, p: p.write_text(p.read_text(encoding="utf-8").replace("系統應回 200", "系統應回 201"), encoding="utf-8"))
    check("①指紋對不上:提醒放行", r.returncode == 0 and "已完成" in r.stdout, r.stdout[-500:])


def t_prepush_spec_gate_done_door_high_blocks():
    """[代碼審 r3 G1:整1] 推送前就已完成的計劃,正文新加金流詞、門現在判成風險高 → 照 doing 擋(不在寬待範圍),即使舊測試綠。"""
    r = _sga3_done_then("rr3b", lambda d, kg, p: p.write_text(p.read_text(encoding="utf-8").replace("# 甲\n", "# 甲\n\n這份會處理退款扣款金流。\n"), encoding="utf-8"))
    check("①門判高:擋", r.returncode == 1 and "風險高" in r.stdout, r.stdout[-600:])


def t_prepush_spec_gate_done_unreadable_blocks():
    """[代碼審 r3 G1] 推送前就已完成的計劃讀不成文字(不是 UTF-8)→ 照擋(fail-closed),不當成寬待的過期。"""
    r = _sga3_done_then("rr3c", lambda d, kg, p: p.write_bytes(p.read_bytes() + b"\n\xff\xfe\n"))
    check("①讀不成文字:擋", r.returncode == 1 and "讀不成文字" in r.stdout, r.stdout[-600:])


def t_prepush_spec_gate_platform_config_unreadable_passes():
    """[撤掉不做清單不算風險 代碼審 r1 測試席] 進行中的風險低計劃,測試設定讀不動(平台的 profile 不存在)→ 印原因、測試不跑、放行。
    前置:設定好的時候同一份計劃的測試是紅的、會擋,所以放行只可能是因為設定讀不動。"""
    import json as _j
    d, kg, p = _sg_push_setup("rrcfg")
    p.write_text(p.read_text(encoding="utf-8").replace("# 甲\n", "# 甲\n\n補一句。\n"), encoding="utf-8")
    _sg_commit(d, "note")
    r = run(kg, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d))
    check("⓪ 前置:設定讀得動時測試紅、擋", r.returncode == 1 and "t_flip" in r.stdout, r.stdout[-500:])
    f = d / ".lumos" / "config.json"
    cfg = _j.loads(f.read_text(encoding="utf-8"))
    cfg["platforms"] = {"py": {"profile": "沒有這個", "root": "."}}
    f.write_text(_j.dumps(cfg), encoding="utf-8")
    r = run(kg, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d))
    check("① 印原因、放行", r.returncode == 0 and "平台設定讀不動" in r.stdout and "放行" in r.stdout, (r.returncode, r.stdout[-500:], r.stderr[-300:]))


def t_prepush_spec_gate_done_index_fail_blocks():
    """[代碼審 r3 G1] 推送前就已完成的計劃,測試索引建不起來(條款寫了設定裡沒有的平台前綴)→ 照擋,不當成寬待的過期。"""
    def mut(d, kg, p):
        import json as _j
        cfg = _j.loads((d / ".lumos" / "config.json").read_text(encoding="utf-8"))
        cfg["platforms"] = {"py": {"profile": "沒有這個", "root": "."}}
        (d / ".lumos" / "config.json").write_text(_j.dumps(cfg), encoding="utf-8")
        p.write_text(p.read_text(encoding="utf-8").replace("# 甲\n", "# 甲\n\n補一句。\n"), encoding="utf-8")
    r = _sga3_done_then("rr3d", mut)
    check("①測試索引建不起來:不放行(擋或判不了照擋)", r.returncode != 0 or "已完成" not in r.stdout, r.stdout[-600:])
    check("②沒有被當成「已完成、只提醒」", "其餘找得到" not in r.stdout and "提醒:甲_計劃 已完成" not in r.stdout, r.stdout[-600:])


def t_spec_gate_pick_local_and_ledger_order():
    """[代碼審 r3 G2:正1、通1、通2] 比較鍵是(時間、是不是本機、帳內序號):同一秒時本機那筆優先;同一本治理帳內同秒時後寫的優先。
    (None, old, new) → new;(B, [A, B]) → B;本機較舊、治理帳較新 → 治理帳那筆。"""
    m = _load_lumos_inproc()
    ts = "2026-10-15T10:00:00+08:00"
    old, new = {"token": "O", "ts": ts}, {"token": "N", "ts": ts}
    check("①只有治理帳、同秒:取帳內後寫的", m._spec_gate_pick(None, [old, new]) is new, "")
    a, b = {"token": "A", "ts": ts}, {"token": "B", "ts": ts}
    check("②本機 B、治理帳 A,B 同秒:本機 B", m._spec_gate_pick(b, [a, dict(b)]) is b, "")
    later = {"token": "L", "ts": "2026-10-15T10:00:01+08:00"}
    check("③治理帳較晚:治理帳那筆", m._spec_gate_pick(b, [a, later]) is later, "")
    bad = {"token": "X", "ts": "壞"}
    check("④本機 ts 讀不懂、治理帳讀得懂:治理帳", m._spec_gate_pick(bad, [a]) is a, "")


def t_note_shape_negation_paired_across_comma():
    """[代碼審 r3 G3:正2、邊1、通4] 「只要/等到」的配對字往後找到句末(句號、分號、驚嘆、問號或行尾),逗號、括號不切斷;
    「等到期後還沒有人處理」這類現況句照唸。"""
    m = _load_lumos_inproc()
    quiet = ("只要還沒登入,就不能下單", "只要尚未回應,就重試", "只要還沒登入(或逾時)就擋", "等到還沒回來的那筆補上,才顯示", "- 只要還沒有登入,就擋")
    loud = ("等到期後還沒有人處理", "只要求尚未上線", "只要還沒登入。就這樣", "等到期尚未付款,先記下")
    for s in quiet:
        check(f"①條件句不唸:{s}", m._ns_negation_hits(s)[1] == [], str(m._ns_negation_hits(s)))
    for s in loud:
        check(f"②現況句照唸:{s}", m._ns_negation_hits(s)[1] != [], str(m._ns_negation_hits(s)))


def t_ref_path_dir_first_word_is_path():
    """[代碼審 r3 G4:正3、邊2] 第一個詞是資料夾(不是檔案)→ 整串當路徑核對(`src/app notes` 缺檔照報 missing);
    `Env.run` 這種大寫開頭的限定名不算副檔名路徑(`scripts/e2e.sh Env.run` 只核對第一個詞);全大寫的 README.md 照算檔名。"""
    root = _rp_repo()
    _nh_file(root, "src/app/m.py")
    md = root / "plan.md"
    md.write_text("`src/app notes`、`scripts/e2e.sh Env.run`、`scripts/e2e.sh README.md`\n", encoding="utf-8")
    rc, st, d = _rp_refcheck(root, md)
    check("①資料夾加不像路徑的詞:整串 missing", st.get("src/app notes") == "missing" and "src/app" not in st, str(st))
    check("②限定名:只核對第一個詞", st.get("scripts/e2e.sh") == "ok" and "scripts/e2e.sh Env.run" not in st, str(st))
    check("③README.md 照算檔名:整串核對", st.get("scripts/e2e.sh README.md") == "missing", str(st))


def t_dirty_non_bookkeeping_rename_with_space():
    """[代碼審 r3 G5:邊3、架1] 改名條目(新舊路徑帶空白)照 git status -z 的格式解析:舊路徑不被截掉前三個字;
    簿記檔照扣。"""
    m = _load_lumos_inproc()
    root = _nh_repo()
    _nh_file(root, "ab c.py")
    _nh_commit(root, "init")
    _nh_git(root, "mv", "ab c.py", "xy z.py")
    (root / "docs" / ".governance-log.jsonl").write_text("{}\n", encoding="utf-8")
    got = m._dirty_non_bookkeeping(root, untracked=True)
    check("①改名條目照格式解析:新路徑完整、舊路徑不被截成「c.py」這種殘字", "xy z.py" in got and "c.py" not in got, str(got))
    check("②簿記檔照扣", "docs/.governance-log.jsonl" not in got, str(got))


def t_note_shape_uses_git_worktree_helper():
    """[代碼審 r3 G6:架2] note-shape 判「這裡是不是 git 專案」走共用的 _is_git_worktree(判不了的 None 照它原本的語意:當成不是、跳過)。"""
    import io, contextlib
    m = _load_lumos_inproc()
    root = _nh_repo()
    _nh_commit(root, "init")
    orig = m._is_git_worktree
    for fake in (False, None):
        m._is_git_worktree = lambda r, _f=fake: _f
        buf = io.StringIO()
        try:
            with contextlib.redirect_stderr(buf):
                rc = m.cmd_note_shape(repo=str(root), staged=True)
        finally:
            m._is_git_worktree = orig
        check(f"①helper 回 {fake}:跳過、rc0", rc == 0 and "不是 git" in buf.getvalue(), buf.getvalue())


def t_summary_write_warns_via_return_list():
    """[代碼審 r3 G7:架3、架4] gate=warn 時形狀提醒跟格子提醒一樣進回傳清單、由呼叫端印;擋下訊息由來源帶好完整形狀。"""
    import io, contextlib
    m = _load_lumos_inproc()
    root = _nh_repo(cfg={"note_shape": {"gate": "warn"}})
    _nh_node(root, "Pay", summary="KEY:甲")
    _nh_commit(root, "init")
    env = m.Env(root / "docs" / "kg-knowledge")
    buf = io.StringIO()
    with contextlib.redirect_stderr(buf):
        err, warns = m._summary_write_shape_check(env, "Systems/Pay.md", "FACT:付款服務回 200 [confirmed:2026-10-15]")
    check("①warn:不擋、提醒在回傳清單、沒有自己印", err is None and any("來源" in w for w in warns) and buf.getvalue() == "", (err, warns, buf.getvalue()))
    root2 = _nh_repo()
    _nh_node(root2, "Pay", summary="KEY:甲")
    _nh_commit(root2, "init")
    err, warns = m._summary_write_shape_check(m.Env(root2 / "docs" / "kg-knowledge"), "Systems/Pay.md", "FACT:付款服務回 200 [confirmed:2026-10-15]")
    check("②預設:擋下訊息開頭就是「擋下:」(只出現一次)", err and err.startswith("擋下:") and err.count("擋下:") == 1, err)


def t_prepush_spec_gate_status_only_for_live_done():
    """[代碼審 r3 G8:資1] 推送閘只對這次推送改到的 done 候選算起點狀態;同一範圍的 merge-base 只算一次。"""
    m = _load_lumos_inproc()
    d, kg, p = _sga_done_first("rr3e")
    q = _sg_plan2(kg, "乙", ["- [S1] 系統應回 200 [test:t_flip]"])
    run(kg, "spec-gate", "Projects/乙_計劃", expect_rc=0)
    q.write_text(q.read_text(encoding="utf-8").replace("status: doing", "status: done"), encoding="utf-8")
    _sg_commit(d, "乙 done")
    (d / "tests" / "flip.ok").write_text("")
    p.write_text(p.read_text(encoding="utf-8").replace("# 甲\n", "# 甲\n\n補一句。\n"), encoding="utf-8")
    q.write_text(q.read_text(encoding="utf-8").replace("# 乙\n", "# 乙\n\n補一句。\n"), encoding="utf-8")
    _sg_commit(d, "both touched")
    (d / "README.md").write_text("r\n", encoding="utf-8")
    _sg_commit(d, "unrelated")
    calls = {"status": [], "base": 0}
    o_st, o_rb = m._spec_gate_status_at, m._range_base
    def st(*a, **k):
        calls["status"].append(a[3] if len(a) > 3 else k.get("prel"))
        return o_st(*a, **k)
    def rb(*a, **k):
        import inspect as _ins
        if _ins.stack()[1].function == "_spec_gate_status_at":    # 只數起點狀態那條路(_pq_push_remind 另有自己的呼叫)
            calls["base"] += 1
        return o_rb(*a, **k)
    m._spec_gate_status_at, m._range_base = st, rb
    import io, contextlib
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            m._spec_gate_push_check(m.Env(kg), "HEAD~1...HEAD", repo=str(d))
        n_unrelated = len(calls["status"])
        calls["status"].clear(); calls["base"] = 0
        with contextlib.redirect_stdout(io.StringIO()):
            m._spec_gate_push_check(m.Env(kg), "HEAD~2...HEAD", repo=str(d))
    finally:
        m._spec_gate_status_at, m._range_base = o_st, o_rb
    check("①範圍沒改到 done 計劃:不算起點狀態", n_unrelated == 0, str(n_unrelated))
    check("②兩份改到的 done 計劃:merge-base 只算一次", calls["base"] <= 1 and len(calls["status"]) == 2, str(calls))


def t_note_shape_negation_many_hits_fast():
    """[代碼審 r3 G9:資2] 一行 16000 個否定字眼:兩秒內判完(切段與條件判斷先算一次再查),判定跟少量時一樣。"""
    import time as _t
    m = _load_lumos_inproc()
    line = "尚無," * 16000
    t0 = _t.monotonic()
    hits = m._ns_negation_hits(line)[1]
    dt = _t.monotonic() - t0
    check("①每個都判出來", len(hits) == 16000, str(len(hits)))
    check("②兩秒內", dt < 2.0, f"{dt:.2f}s")
    line2 = "只要尚無就好," * 4000
    t0 = _t.monotonic()
    h2 = m._ns_negation_hits(line2)[1]
    dt2 = _t.monotonic() - t0
    check("③配對條件句大量:不唸、兩秒內", h2 == [] and dt2 < 2.0, f"{len(h2)} {dt2:.2f}s")


def t_spec_gate_manual_red_git_status_unknown():
    """[代碼審 r3 G10:資3] 補跑紅前查不到工作目錄狀態(git 逾時、跑不起來)→ 印一行「沒辦法確認有沒有未提交改動」,不靜默。"""
    import io, contextlib
    m = _load_lumos_inproc()
    d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "rr3f")
    (d / "tests" / "flip.ok").write_text("")
    _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:t_flip]"])
    _sg_commit(d, "impl + plan")
    orig = m._dirty_non_bookkeeping
    m._dirty_non_bookkeeping = lambda rr, untracked=False: None
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            rc = m.cmd_spec_gate(m.Env(kg), "Projects/甲_計劃")
    finally:
        m._dirty_non_bookkeeping = orig
    check("①印沒辦法確認", rc == 1 and "沒辦法確認有沒有未提交改動" in buf.getvalue(), buf.getvalue()[-500:])


# ── React 補棧(2026-10-15,Projects/前端框架從vue分出_計劃;★只在 order-web 一個專案取材★)──
def _react_repo(deps, files, extra=None):
    """臨時 git repo:根 package.json 的 dependencies=deps;先提交一版空殼,再寫 files 提交成 HEAD。回 root。"""
    import json as _j, subprocess as _sp
    root = Path(tempfile.mkdtemp(prefix="gctl-react-"))
    def g(*a):
        return _sp.run(["git", *a], cwd=root, capture_output=True, text=True)
    g("init", "-q", "-b", "main")
    g("config", "user.email", "t@t.t")
    g("config", "user.name", "t")
    (root / "package.json").write_text(_j.dumps({"name": "x", "dependencies": deps}), encoding="utf-8")
    for rel, txt in (extra or {}).items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(txt, encoding="utf-8")
    (root / "README.txt").write_text("x\n", encoding="utf-8")
    g("add", "-A")
    g("commit", "-qm", "init")
    for rel, txt in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(txt, encoding="utf-8")
    g("add", "-A")
    g("commit", "-qm", "change")
    return root


def _pitfalls_json(root):
    import json as _j
    r = _disp_run(["pitfalls", "--diff", "HEAD~1..HEAD", "--json", "--repo", str(root)])
    return _j.loads(next(ln for ln in r.stdout.splitlines() if ln.startswith("{")))


def t_react_stack_key_from_package_json():
    """[S12]依賴只有 react 家族(react/next/preact)的 .tsx/.ts/.jsx → react 棧鍵。
    判準來源:計劃〈做法〉F2——只有 react 家族、沒有其他前端框架才判 react。翻紅:_node_flavor_of 拿掉 react 分支 → 全回 vue。"""
    m = _load_lumos_inproc()
    for deps in ('{"dependencies": {"react": "^19"}}', '{"devDependencies": {"next": "15"}}', '{"peerDependencies": {"preact": "10"}}'):
        rd = {"web/package.json": deps}.get
        got = [m._stack_key_for_file(f"web/src/{n}", "/nonexistent", reader=rd) for n in ("App.tsx", "api.ts", "Old.jsx")]
        check(f"S12:{deps} 底下 .tsx/.ts/.jsx 都是 react", got == ["react"] * 3, str(got))


def t_vue_stack_key_kept():
    """[S13]依賴有 vue 或 nuxt → 照舊 vue;.vue 檔本來就是 vue。"""
    m = _load_lumos_inproc()
    for deps in ('{"dependencies": {"vue": "^3"}}', '{"dependencies": {"nuxt": "3"}}'):
        rd = {"web/package.json": deps}.get
        check(f"S13:{deps} 的 .ts 照舊 vue", m._stack_key_for_file("web/a.ts", "/nonexistent", reader=rd) == "vue", "")
    check("S13:.vue 檔是 vue", m._stack_key_for_file("web/A.vue", "/nonexistent") == "vue", "")


def t_other_frontend_frameworks_stay_vue():
    """[S14]只有 svelte、@angular/core、solid-js → 照舊 vue(使用者 2026-10-15 裁:之後有專案再各自補)。"""
    m = _load_lumos_inproc()
    for dep in ("svelte", "@angular/core", "solid-js"):
        rd = {"package.json": '{"dependencies": {"%s": "1"}}' % dep}.get
        check(f"S14:只有 {dep} → vue", m._stack_key_for_file("src/a.ts", "/nonexistent", reader=rd) == "vue", "")
    rd = {"package.json": '{"dependencies": {"fastify": "5"}}'}.get
    check("S14 對照:沒前端框架 → node", m._stack_key_for_file("src/a.ts", "/nonexistent", reader=rd) == "node", "")


def t_mixed_react_other_framework_stays_vue():
    """[S38]react 跟其他前端框架並存 → 照舊 vue,不猜成 react。翻紅:把 _node_flavor_of 先判 react → 這條紅。"""
    m = _load_lumos_inproc()
    for dep in ("svelte", "@angular/core", "solid-js", "vue"):
        rd = {"package.json": '{"dependencies": {"react": "19"}, "devDependencies": {"%s": "1"}}' % dep}.get
        check(f"S38:react + {dep} → vue", m._stack_key_for_file("src/a.ts", "/nonexistent", reader=rd) == "vue", "")


def t_react_stack_wiring():
    """[S15]pitfalls --diff 改 React 專案的非測試 .tsx:stack_questions 只有 react 鍵、meta 沒有任何 vue- 題;
    只改測試檔不附題;react 整組題數 = 八題扣掉 shape_only 的外部回應碼題 = 7。"""
    m = _load_lumos_inproc()
    check("S15:react 題組八題(六專屬+parallel+extcode)", [s["id"] for s in m._STACK_QUESTION_SPECS["react"]] ==
          ["react-effect", "react-race", "react-render", "react-key", "react-strict", "react-bundle", "react-parallel", "react-extcode"],
          str([s["id"] for s in m._STACK_QUESTION_SPECS.get("react", [])]))
    root = _react_repo({"react": "^19"}, {"src/App.tsx": "export function App() {\n  const [n, setN] = useState(0)\n  return <div/>\n}\n"})
    data = _pitfalls_json(root)
    sq = data.get("stack_questions") or {}
    meta_ids = [r["id"] for v in (data.get("stack_questions_meta") or {}).values() for r in v]
    check("S15:stack_questions 只有 react、整組 7 題", set(sq) == {"react"} and len(sq["react"]) == 7, str({k: len(v) for k, v in sq.items()}))
    check("S15:meta 沒有任何 vue- 題、useState 讓 react-render 適用",
          not [i for i in meta_ids if i.startswith("vue-")] and m._STACK_QUESTION_SPECS["react"][2]["q"] in (data.get("stack_questions_applicable") or {}).get("react", []),
          str(meta_ids))
    root2 = _react_repo({"react": "^19"}, {"src/App.spec.tsx": "it('x', () => { useState(0) })\n"})
    check("S15:純測試檔 diff 不附 react 題", (_pitfalls_json(root2).get("stack_questions") or {}) == {}, "")


def t_react_idiom_skill_mapping():
    """[S16]React 專案的 .ts/.tsx → react-idioms;Node 後端 .ts → node-idioms;找不到 package.json → vue-idioms(現況);
    skills/react-idioms/SKILL.md 存在。翻紅:_ARCH_IDIOM_SKILL 拿掉 "react" 列 → 前兩條紅。"""
    m = _load_lumos_inproc()
    d = Path(tempfile.mkdtemp(prefix="gctl-reactidiom-"))
    (d / "web").mkdir()
    (d / "web" / "package.json").write_text('{"dependencies": {"react": "19"}}', encoding="utf-8")
    (d / "api").mkdir()
    (d / "api" / "package.json").write_text('{"dependencies": {"fastify": "5"}}', encoding="utf-8")
    m._WORKTREE_TEXT_CACHE.clear()
    check("S16:React 的 .tsx → react-idioms", m._idiom_skill_for("tsx", "web/src/App.tsx", str(d)) == "react-idioms", str(m._idiom_skill_for("tsx", "web/src/App.tsx", str(d))))
    check("S16:React 的 .ts → react-idioms", m._idiom_skill_for("ts", "web/src/api.ts", str(d)) == "react-idioms", "")
    check("S16:Node 後端 .ts → node-idioms", m._idiom_skill_for("ts", "api/a.ts", str(d)) == "node-idioms", "")
    check("S16:找不到 package.json → vue-idioms(現況)", m._idiom_skill_for("ts", "lone.ts", str(d)) == "vue-idioms", "")
    skills_dir = Path(__file__).resolve().parent.parent / "skills"
    if not skills_dir.is_dir():
        raise _SrcOnly("消費端沒有 skills/(非來源 repo),react-idioms 存在性這段沒驗到")
    check("S16:skills/react-idioms/SKILL.md 存在", (skills_dir / "react-idioms" / "SKILL.md").is_file(), "")


def t_review_role_react_ts_frontend():
    """[S18]React 專案的 .ts(沒有 .tsx 副檔名兜底)判前端;Node 後端 .ts 照舊判後端。翻紅:_ROLE_FRONT_KEYS 拿掉 react → 第一條紅(判不出)。"""
    m = _load_lumos_inproc()
    rd = {"web/package.json": '{"dependencies": {"react": "19"}}', "api/package.json": '{"dependencies": {"fastify": "5"}}'}.get
    check("S18:React 的 .ts → frontend", m._review_role_for("web/src/api.ts", "/nonexistent", reader=rd) == "frontend", "")
    check("S18 對照:Node 的 .ts → backend", m._review_role_for("api/a.ts", "/nonexistent", reader=rd) == "backend", "")


def t_impact_stack_questions_react():
    """[S19]改檔前推播(impact --file --json --stdin-payload)替 React 的 .tsx 附 react 題組;delta 有 useEffect → react-effect 適用。"""
    import json as _j, subprocess as _sp
    root = _react_repo({"react": "19"}, {"src/App.tsx": "export const App = () => null\n"},
                       extra={"docs/x-knowledge/MOC/index.md": "---\ntype: moc\n---\n# i\n"})
    r = _sp.run([sys.executable, GRAPHCTL, "impact", "--file", str(root / "src" / "App.tsx"), "--repo", str(root), "--ranked", "--stdin-payload", "--json"],
                input=_j.dumps({"query": "useEffect", "prospective": {}, "delta_text": "useEffect(() => { const t = setInterval(tick, 1000) }, [])\n", "delta_truncated": False}),
                capture_output=True, text=True)
    out = _j.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else {}
    ids = [x["id"] for x in (out.get("stack_questions_meta") or {}).get("react", []) if x["applicable"]]
    check("S19:附 react 全表、react-effect 適用、沒有 vue 鍵", set(out.get("stack_questions") or {}) == {"react"} and "react-effect" in ids, str(list(out.get("stack_questions") or {})) + str(ids) + r.stderr[-300:])


def t_react_parallel_two_awaits_trigger():
    """[S40]兩行賦值式 await → react-parallel 亮(min_lines=2)。來源:react-idioms ①串聯等待的壞例。"""
    m = _load_lumos_inproc()
    _a, meta = m._stack_applicability({"react": ["const user = await fetchUser()", "  const prices = await fetchPrices()"]}, 300)
    check("S40:兩行賦值式 await → react-parallel 適用", any(r["id"] == "react-parallel" and r["applicable"] for r in meta["react"]), str(meta["react"][-2]))


def t_react_parallel_single_await_quiet():
    """[S41]只有一行賦值式 await、其他行沒有 react-parallel 的觸發詞 → 不亮。翻紅:拿掉 min_lines 判斷 → 這條紅。"""
    m = _load_lumos_inproc()
    _a, meta = m._stack_applicability({"react": ["const user = await fetchUser()", "return user.name"]}, 300)
    row = next(r for r in meta["react"] if r["id"] == "react-parallel")
    check("S41:單一 await 不亮 react-parallel", not row["applicable"] and row["triggered_by"] == [], str(row))
    _a2, meta2 = m._stack_applicability({"react": ["await fetchUser()"]}, 300)
    check("S41:裸 await 不算 react-parallel 的觸發寫法", not next(r for r in meta2["react"] if r["id"] == "react-parallel")["applicable"], "")


def t_stack_min_lines_default_unchanged():
    """[S42]沒帶 min_lines 的題一行命中就亮(既有行為);超過整組門檻時 react-parallel 照整組規則亮。"""
    m = _load_lumos_inproc()
    check("S42:全表只有 react-parallel 帶 min_lines", [s["id"] for v in m._STACK_QUESTION_SPECS.values() for s in v if "min_lines" in s] == ["react-parallel"], "")
    _a, meta = m._stack_applicability({"react": ["useEffect(() => {}, [])"]}, 300)
    check("S42:react-effect 一行命中就亮", next(r for r in meta["react"] if r["id"] == "react-effect")["applicable"], "")
    _a2, meta2 = m._stack_applicability({"react": ["const a = 1"] * 301}, 300)
    check("S42:超過門檻 react-parallel 照整組亮", next(r for r in meta2["react"] if r["id"] == "react-parallel")["applicable"], "")


def t_react_idioms_rule_names_known():
    """[S29]react-idioms 寫到的 eslint 規則代號只能是固定名單裡的(已實跑兩條、未實跑兩條),而且未實跑的那兩條要標「未實跑」。
    判準來源:2026-10-15 在 order-web 用 eslint 9.39.5 + eslint-plugin-react-hooks 5.2.0 對違規樣本實跑,只報 rules-of-hooks 與 exhaustive-deps。
    翻紅:skill 裡寫一個名單外的代號(例如 react-hooks/no-deps)→ 紅。"""
    import re
    p = Path(__file__).resolve().parent.parent / "skills" / "react-idioms" / "SKILL.md"
    if not p.is_file():
        raise _SrcOnly("消費端沒有 skills/,react-idioms 機檢代號這段沒驗到")
    txt = p.read_text(encoding="utf-8")
    got = set(re.findall(r"\b(react(?:-hooks)?/[a-z][a-z-]*)", txt))
    ran = {"react-hooks/rules-of-hooks", "react-hooks/exhaustive-deps"}
    unran = {"react/jsx-key", "react/no-array-index-key"}
    check("S29:skill 裡的規則代號都在固定名單內", got and got <= ran | unran, str(sorted(got - (ran | unran))))
    for name in unran & got:
        lines = [ln for ln in txt.splitlines() if name in ln]
        check(f"S29:{name} 出現的地方標了未實跑", all("未實跑" in ln for ln in lines), str(lines)[:300])


# ── vitest 骨架與跑過證據(2026-10-15,Projects/前端框架從vue分出_計劃 F1;吸收逾期清單第 10 節)──
# 判準來源:vitest 5.0.4 在 order-web 實跑的原始輸出(governance/review-reports/前端框架從vue分出/r1-intake.md 附錄),
# jest 29 摘要沿用 _RAN_EVIDENCE 既有 measured 欄的實測字樣。
_VITEST_ONE = (" RUN  v5.0.4 /x\n\n\n Test Files  1 passed | 8 skipped (9)\n      Tests  1 passed | 33 skipped (34)\n"
               "   Start at  17:06:22\n   Duration  760ms (environment 78%, setup 14%)\n")
_VITEST_ZERO = (" RUN  v5.0.4 /x\n\n\n Test Files  9 skipped (9)\n      Tests  34 skipped (34)\n"
                "   Start at  17:06:23\n   Duration  650ms (environment 81%, setup 14%)\n")


def _init_skel(files):
    import json as _j
    d = Path(tempfile.mkdtemp(prefix="gctl-vitest-"))
    for rel, txt in files.items():
        p = d / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(txt, encoding="utf-8")
    m = _load_lumos_inproc()
    m._init_config_skeleton(d)
    return _j.loads((d / ".lumos" / "config.json").read_text(encoding="utf-8"))


def t_init_skeleton_vitest_from_vite_config():
    """[S1]根目錄有 vite.config.ts 的 TS 專案:骨架寫 node-vitest、run_cmd 是 vitest 那條;多平台骨架的 node 平台同樣換。
    翻紅:拿掉 _init_config_skeleton 的 vitest 判定 → 寫回 node-jest。"""
    files = {f"src/C{n}.tsx": "export const C = 1\n" for n in range(4)}
    files["vite.config.ts"] = "export default {}\n"
    data = _init_skel(files)
    check("S1:test_profile=node-vitest", data.get("test_profile") == "node-vitest", str(data))
    check("S1:run_cmd=npx vitest run -t {method}", (data.get("test") or {}).get("run_cmd") == "npx vitest run -t {method}", str(data.get("test")))
    check("S1:推測說明講了看到 vite/vitest", "vitest" in data.get("_推測", ""), data.get("_推測", ""))
    multi = {f"src/C{n}.tsx": "x\n" for n in range(4)}
    multi.update({f"app/M{n}.swift": "x\n" for n in range(4)})
    multi["vite.config.mts"] = "export default {}\n"
    dm = _init_skel(multi)
    node = (dm.get("platforms") or {}).get("node") or {}
    check("S1:多平台的 node 平台也換成 vitest", node.get("profile") == "node-vitest" and node.get("run_cmd") == "npx vitest run -t {method}", str(dm.get("platforms")))


def t_init_skeleton_vitest_from_package_dep():
    """[S2]沒有 vite 設定、根 package.json 的 devDependencies 有 vitest → vitest 那條。"""
    files = {f"src/u{n}.ts": "x\n" for n in range(4)}
    files["package.json"] = '{"devDependencies": {"vitest": "^5.0.4"}}'
    data = _init_skel(files)
    check("S2:run_cmd=vitest", (data.get("test") or {}).get("run_cmd") == "npx vitest run -t {method}", str(data))


def t_init_skeleton_jest_default_kept():
    """[S3]沒有任何 vite 或 vitest 跡象 → 照舊 node-jest 與 jest 指令(子目錄的 vite.config 不算,只看根)。"""
    files = {f"src/u{n}.ts": "x\n" for n in range(4)}
    files["package.json"] = '{"devDependencies": {"jest": "29"}}'
    files["tools/vite.config.ts"] = "export default {}\n"
    data = _init_skel(files)
    check("S3:test_profile=node-jest、jest 指令", data.get("test_profile") == "node-jest" and (data.get("test") or {}).get("run_cmd") == "npx jest -t {method}", str(data))


def t_ran_evidence_vitest_one_passed():
    """[S4]vitest 跑到 1 支的摘要判跑過(node-vitest 有自己的樣式,不再退回冒煙探針)。翻紅:node-vitest 不進 _RAN_EVIDENCE → (None, "")。"""
    m = _load_lumos_inproc()
    check("S4:vitest 1 passed → 跑過", m._ran_evidence_check("node-vitest", _VITEST_ONE) == (True, ""), str(m._ran_evidence_check("node-vitest", _VITEST_ONE)))
    colored = _VITEST_ONE.replace("1 passed | 33", "\x1b[32m1 passed\x1b[39m | 33")
    check("S4:帶色碼也認得", m._ran_evidence_check("node-vitest", colored)[0] is True, "")


def t_ran_evidence_vitest_all_skipped():
    """[S5]vitest 全部被跳過的摘要判沒跑過,並回修法提示(不能把沒跑的當跑過=假綠)。"""
    m = _load_lumos_inproc()
    ok, hint = m._ran_evidence_check("node-vitest", _VITEST_ZERO)
    check("S5:全部被跳過的摘要 → 沒跑過、有修法提示", ok is False and "vitest" in hint, f"{ok} {hint}")


def t_ran_evidence_node_jest_accepts_vitest():
    """[S6]設定寫 node-jest、實際用 vitest 跑(order-web 現況)也認得 vitest 摘要。翻紅:樣式留著 jest 的冒號 → 紅。"""
    m = _load_lumos_inproc()
    check("S6:node-jest + vitest 摘要 → 跑過", m._ran_evidence_check("node-jest", _VITEST_ONE)[0] is True, "")
    check("S6:node-jest + vitest 全部被跳過 → 沒跑過", m._ran_evidence_check("node-jest", _VITEST_ZERO)[0] is False, "")


def t_ran_evidence_jest_summary_kept():
    """[S7]jest 29 的摘要照舊:1 passed 判跑過、-t 對不到的 1 skipped 判沒跑過(既有 measured 欄的實測字樣)。"""
    m = _load_lumos_inproc()
    one = "Test Suites: 1 passed, 1 total\nTests:       1 passed, 1 total\nSnapshots:   0 total\n"
    zero = "Test Suites: 1 skipped, 0 of 1 total\nTests:       1 skipped, 1 total\nSnapshots:   0 total\n"
    check("S7:jest 1 passed → 跑過", m._ran_evidence_check("node-jest", one)[0] is True, "")
    check("S7:jest -t 對不到的摘要 → 沒跑過", m._ran_evidence_check("node-jest", zero)[0] is False, "")
    check("S7:Test Files / Test Suites 那行不會被當成 Tests", m._ran_evidence_check("node-jest", " Test Files  1 passed (1)\n")[0] is False, "")


def t_ran_evidence_long_line_fast():
    """[S35]一行 `Tests:` 開頭接 8 萬個數字:3 秒內回沒跑過(最初的樣式中段不限長,8 萬字實測約 45 秒);逐行讀者 _kill_cap 同一條樣式也要快。"""
    import re, time as _t
    m = _load_lumos_inproc()
    big = "Tests: " + "9" * 80000 + "\n"   # 舊樣式在 8 萬字約 44 秒;門檻 3 秒跟負載無關(r1 fix-check)
    t0 = _t.monotonic()
    ok, _h = m._ran_evidence_check("node-jest", big)
    dt = _t.monotonic() - t0
    check("S35:8 萬字長行 3 秒內回沒跑過", ok is False and dt < 3.0, f"{ok} {dt:.2f}s")
    t1 = _t.monotonic()
    for ln in big.splitlines():
        re.search(m._ran_evidence_re("node-jest"), ln)
    dt2 = _t.monotonic() - t1
    check("S35:逐行套同一條樣式也在 3 秒內", dt2 < 3.0, f"{dt2:.2f}s")


def t_init_skeleton_jsx_symbol_profile():
    """[S28]只有 .jsx 的專案:symbol_profile 猜成 typescript(以前沒有 profile 收 .jsx,留空)。翻紅:typescript 的 code_exts 拿掉 .jsx。"""
    data = _init_skel({f"src/C{n}.jsx": "export const C = 1\n" for n in range(4)})
    check("S28:.jsx 專案 symbol_profile=typescript", data.get("symbol_profile") == "typescript", str(data))


# ── init 與 doctor 認得 eslint 設定(2026-10-15,Projects/前端框架從vue分出_計劃 W7)──
def _lint_hint_repo(files):
    """repo/docs/proj-knowledge 佈局(同 t_doctor_lint_declaration 的 Landmark 形狀),根目錄放 files。回 (repo_root, vault)。"""
    import shutil as _sh
    src = mkvault()
    repo_root = Path(tempfile.mkdtemp(prefix="gctl-eslinthint-")) / "repo"
    vault = repo_root / "docs" / "proj-knowledge"
    vault.parent.mkdir(parents=True)
    _sh.copytree(src, vault)
    (repo_root / ".git").mkdir()
    for rel, txt in files.items():
        p = repo_root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(txt, encoding="utf-8")
    return repo_root, vault


def _doctor_f_section(vault):
    r = run(vault, "doctor", "--ci")
    out = r.stdout
    i = out.rfind("[F]")
    return r, (out[i:] if i >= 0 else "")


def t_doctor_lint_detects_eslint_flat_config():
    """[S8]根目錄有 eslint.config.js、沒有 lint.json:[F] 段寫出檔名與可貼範本(含 @microsoft/sarif 與兩個佔位符),
    不再說「沒有接 linter」;仍只提醒不擋。翻紅:[F] 段不查偵測表 → 照舊印沒有接 linter。"""
    _root, vault = _lint_hint_repo({"eslint.config.js": "export default []\n"})
    r, f = _doctor_f_section(vault)
    check("S8:[F] 指出 eslint.config.js", "eslint.config.js" in f, f[:400])
    check("S8:[F] 印可貼的 lint.json 範本", "@microsoft/sarif" in f and "{LINT_SARIF_OUT}" in f and "{LINT_FILES}" in f and '"tsx"' in f, f[:600])
    check("S8:[F] 不再說沒有接 linter", "沒有接 linter" not in f, f[:300])
    check("S8:仍只提醒不擋(rc0)", r.returncode == 0, f"rc={r.returncode}")


def t_doctor_lint_detects_eslintrc():
    """[S9]根目錄只有舊式 .eslintrc.json:[F] 段同樣認得。"""
    _root, vault = _lint_hint_repo({".eslintrc.json": "{}\n"})
    _r, f = _doctor_f_section(vault)
    check("S9:[F] 指出 .eslintrc.json", ".eslintrc.json" in f and "沒有接 linter" not in f, f[:400])


def t_doctor_lint_eslintrc_template_legacy_flag():
    """[S36]只有舊式設定時範本指令帶 ESLINT_USE_FLAT_CONFIG=false(eslint 9 不設就不讀舊式設定);兩種都有時列全部、給新式那份。"""
    _root, vault = _lint_hint_repo({".eslintrc.cjs": "module.exports = {}\n"})
    _r, f = _doctor_f_section(vault)
    check("S36:只有 .eslintrc → 範本帶 ESLINT_USE_FLAT_CONFIG=false", "ESLINT_USE_FLAT_CONFIG=false" in f, f[:600])
    _root2, vault2 = _lint_hint_repo({".eslintrc.json": "{}\n", "eslint.config.mjs": "export default []\n"})
    _r2, f2 = _doctor_f_section(vault2)
    check("S36:兩種都有 → 列出兩個檔名、範本不帶舊式旗標", ".eslintrc.json" in f2 and "eslint.config.mjs" in f2 and "ESLINT_USE_FLAT_CONFIG=false" not in f2, f2[:600])


def t_doctor_lint_no_config_message_kept():
    """[S10]根目錄沒有 eslint 設定、也沒有 lint.json:照舊說沒有接 linter;子目錄的 eslint.config.js 不算(只看根)。"""
    _root, vault = _lint_hint_repo({"tools/eslint.config.js": "export default []\n"})
    _r, f = _doctor_f_section(vault)
    check("S10:照舊說沒有接 linter", "沒有接 linter" in f, f[:300])


def t_init_mentions_eslint_without_writing_lint_json():
    """[S11]init 在根目錄有 eslint 設定的專案:印 ⚠ 一行指出檔名、下一行獨立印 lumos doctor;不建立 .lumos/lint.json。"""
    import contextlib, io
    m = _load_lumos_inproc()
    d = Path(tempfile.mkdtemp(prefix="gctl-initeslint-"))
    (d / "eslint.config.js").write_text("export default []\n", encoding="utf-8")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        m._init_lint_hint(d)
    out = buf.getvalue().splitlines()
    check("S11:印 ⚠ 行指出 eslint.config.js", any(ln.strip().startswith("⚠") and "eslint.config.js" in ln for ln in out), str(out))
    check("S11:指令獨立一行", any(ln.strip() == "lumos doctor" for ln in out), str(out))
    check("S11:不建立 .lumos/lint.json", not (d / ".lumos" / "lint.json").exists(), "")


def t_init_eslint_hint_skipped_when_declared():
    """[S37]已有 .lumos/lint.json:init 不再印 eslint 提醒。"""
    import contextlib, io
    m = _load_lumos_inproc()
    d = Path(tempfile.mkdtemp(prefix="gctl-initeslint2-"))
    (d / "eslint.config.js").write_text("export default []\n", encoding="utf-8")
    (d / ".lumos").mkdir()
    (d / ".lumos" / "lint.json").write_text('{"ts": ["x {LINT_SARIF_OUT}"]}', encoding="utf-8")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        m._init_lint_hint(d)
    check("S37:已宣告 → 不印", "eslint" not in buf.getvalue(), buf.getvalue())


_KT_HINT = "Kotlin 規則包與 detekt 沒接"


def _init_skeleton(prefix, files, extra=None):
    """臨時專案骨架(git init、鋪檔):init 提醒那幾支測試共用。files、extra:{相對路徑: 內容},extra 蓋過 files。"""
    import subprocess as _sp
    d = Path(tempfile.mkdtemp(prefix=prefix))
    _sp.run(["git", "init", "-q", str(d)], check=True)
    for rel, txt in {**files, **(extra or {})}.items():
        p = d / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(txt, encoding="utf-8")
    return d


def _kt_skeleton(extra=None, kt=True):
    """臨時 Kotlin/Android 骨架(build.gradle.kts、一支 .kt);kt=False 換成只有一支 .py 的對照組。"""
    files = {"build.gradle.kts": 'plugins { id("com.android.application") }\n',
             "app/src/main/java/com/demo/MainActivity.kt": "package com.demo\n\nclass MainActivity\n"} if kt else {"main.py": "print(1)\n"}
    return _init_skeleton("gctl-ktinit-", files, extra)


def t_init_kotlin_lint_hint():
    """[[Issues/新Android專案init不講Kotlin規則沒接]]:在 Kotlin 骨架上真跑 lumos init,結尾明講 Kotlin 規則包與 detekt 沒接、
    給樣板位置(linter精選目錄),下一行獨立印 lumos doctor;不寫 .lumos/lint.json。對照:非 Kotlin 專案不印;
    lint.json 或 lint-project.json 已有 kt 宣告不印;lint.json 只宣告別的棧照印;任一支宣告檔壞掉不印(健檢另一則會講)。
    翻紅:init 不叫 _init_kt_lint_hint → 前三條與只宣告 py 那條紅;_kt_lint_unwired 不看 kt 鍵 → 已接那兩條紅、只看 lint.json → lint-project 那條紅;
    不排壞宣告 → 對應那支壞掉的那條紅;不看有沒有 .kt → 非 Kotlin 那條紅(2026-12-06 在複本上逐一改壞驗過)。"""
    import subprocess as _sp

    def init(d):
        r = _sp.run([sys.executable, GRAPHCTL, "init", "--name", "demo", "--no-hooks"], cwd=str(d), capture_output=True, text=True)
        return r.stdout + r.stderr

    d = _kt_skeleton()
    out = init(d)
    lines = out.splitlines()
    i = next((n for n, ln in enumerate(lines) if _KT_HINT in ln), -1)
    check("Kotlin 骨架:init 印 Kotlin 規則包與 detekt 沒接", i >= 0 and lines[i].strip().startswith("⚠"), out[-1500:])
    check("Kotlin 骨架:給樣板位置(linter精選目錄)", i >= 0 and "linter精選目錄" in lines[i], lines[i] if i >= 0 else out[-800:])
    check("Kotlin 骨架:下一行獨立印 lumos doctor", 0 <= i < len(lines) - 1 and lines[i + 1].strip() == "lumos doctor", str(lines[i:i + 2]))
    check("Kotlin 骨架:不寫 .lumos/lint.json", not (d / ".lumos" / "lint.json").exists(), "")
    check("對照:非 Kotlin 專案不印", _KT_HINT not in init(_kt_skeleton(kt=False)), "")
    kt_decl = '{"kt": ["ast-grep scan {LINT_FILES} > {LINT_SARIF_OUT}"]}'
    check("對照:lint.json 已有 kt 宣告不印", _KT_HINT not in init(_kt_skeleton({".lumos/lint.json": kt_decl})), "")
    check("對照:lint-project.json 已有 kt 宣告不印",
          _KT_HINT not in init(_kt_skeleton({".lumos/lint-project.json": '{"kt": ["./gradlew detekt --report {LINT_SARIF_DIR}"]}'})), "")
    check("lint.json 只宣告 py:照印(沒有 Kotlin 宣告)",
          _KT_HINT in init(_kt_skeleton({".lumos/lint.json": '{"py": ["ruff {LINT_FILES} > {LINT_SARIF_OUT}"]}'})), "")
    check("lint.json 壞掉:不印(健檢另一則講)", _KT_HINT not in init(_kt_skeleton({".lumos/lint.json": "{not json"})), "")
    check("lint-project.json 壞掉:不印", _KT_HINT not in init(_kt_skeleton({".lumos/lint-project.json": "{not json"})), "")


def t_doctor_lint_kotlin_hint():
    """[[Issues/新Android專案init不講Kotlin規則沒接]]:Kotlin 專案沒有 lint 宣告時,健檢 F 段不印通用的「沒有接 linter」,
    改講 Kotlin 規則包與 detekt 沒接、印可貼範本(ast-grep 規則包與 detekt 兩條、kt 鍵);宣告只有 py 時另起一則同一句;
    工具鏈本體(有 skills/lumos-project-notes/SKILL.md,kt 檔是規則包樣本)、lint-project.json 已宣告 kt、任一支宣告檔壞掉都不印。仍只提醒不擋(rc0)。
    翻紅:doctor 不叫 Kotlin 判斷 → 前兩條紅;宣告過的那支不判 → py 那條紅;不排工具鏈本體 → 工具鏈那條紅;
    只看 lint.json → lint-project 那條紅;不排壞宣告 → 壞掉那兩條紅。範本內容照抄能不能用由 t_doctor_lint_templates_pass_lint_check 守。"""
    kt = {"app/src/main/java/com/demo/Main.kt": "fun main() {}\n"}
    _root, vault = _lint_hint_repo(kt)
    r, f = _doctor_f_section(vault)
    check("Kotlin 無宣告:F 段講 Kotlin 規則包與 detekt 沒接", _KT_HINT in f and "沒有接 linter" not in f, f[:800])
    check("Kotlin 無宣告:印可貼範本(kt 鍵、ast-grep 規則包、detekt)",
          '"kt"' in f and "configs/ast-grep/kotlin-android/sgconfig.yml" in f and "{LINT_FILES_CSV}" in f and "configs/detekt/android.yml" in f, f[:1500])
    check("Kotlin 無宣告:仍只提醒不擋(rc0)", r.returncode == 0, f"rc={r.returncode}")
    _root2, vault2 = _lint_hint_repo({**kt, ".lumos/lint.json": '{"py": ["ruff {LINT_FILES} > {LINT_SARIF_OUT}"]}'})
    _r2, f2 = _doctor_f_section(vault2)
    check("Kotlin 只宣告 py:F 段照講 Kotlin 沒接", _KT_HINT in f2, f2[:800])
    _root3, vault3 = _lint_hint_repo({**kt, ".lumos/lint.json": '{"kt": ["ast-grep scan {LINT_FILES} > {LINT_SARIF_OUT}"]}'})
    _r3, f3 = _doctor_f_section(vault3)
    check("對照:Kotlin 已宣告 kt 不印", _KT_HINT not in f3, f3[:800])
    _root4, vault4 = _lint_hint_repo({**kt, "skills/lumos-project-notes/SKILL.md": "x\n",
                                      ".lumos/lint.json": '{"py": ["ruff {LINT_FILES} > {LINT_SARIF_OUT}"]}'})
    _r4, f4 = _doctor_f_section(vault4)
    check("對照:工具鏈本體不印", _KT_HINT not in f4, f4[:800])
    _root5, vault5 = _lint_hint_repo({**kt, ".lumos/lint-project.json": '{"kt": ["./gradlew detekt --report {LINT_SARIF_DIR}"]}'})
    _r5, f5 = _doctor_f_section(vault5)
    check("對照:lint-project.json 已宣告 kt 不印", _KT_HINT not in f5, f5[:800])
    for bad in (".lumos/lint.json", ".lumos/lint-project.json"):
        _rb, vb = _lint_hint_repo({**kt, bad: "{not json"})
        _r6, f6 = _doctor_f_section(vb)
        check(f"對照:{bad} 壞掉不印 Kotlin 那則(壞 JSON 那則講)", _KT_HINT not in f6 and "不是合法 JSON" in f6, f6[:800])


def _printed_lint_templates(text):
    """健檢輸出裡每一份「範本:」後面接的 JSON 範本,照印出來的字解析回物件(印壞了就丟例外,讓呼叫端的 check 紅)。"""
    import json as _j
    dec, out, i = _j.JSONDecoder(), [], text.find("範本:")
    while i >= 0:
        j = text.index("{", i)
        out.append(dec.raw_decode(text, j)[0])
        i = text.find("範本:", j)
    return out


def t_doctor_lint_templates_pass_lint_check():
    """[S10] 健檢 F 段印給人照抄的每一份 lint.json 範本(Kotlin 規則包與 detekt、eslint 新式與舊式設定),照印出來的字解析成 JSON 後
    要過 lint-check 同一支格式校驗(_lintcheck_validate 零問題),而且每條命令都帶檔案佔位符(推送前新增告警閘才會真的跑);
    Swift 印兩份:第一份(SwiftLint)是整專案宣告,過整專案那支校驗、帶報告資料夾佔位符;第二份(規則包)是逐檔宣告,跟其他棧一樣驗;
    Kotlin 加 eslint 的 repo 兩份都要印(init 收尾對兩者都說健檢會印範本)。
    翻紅:範本拿掉 {LINT_SARIF_OUT} 或 {LINT_FILES}/{LINT_FILES_CSV} → 對應那份紅;Kotlin 那則放回 eslint 之後的 elif → 共存那條紅。"""
    m = _load_lumos_module()
    cases = {"Kotlin": {"app/src/main/java/com/demo/Main.kt": "fun main() {}\n"},
             "eslint 新式": {"eslint.config.js": "export default []\n"},
             "eslint 舊式": {".eslintrc.json": "{}\n"},
             "Swift": {"Sources/App/App.swift": "struct App {}\n"}}
    for name, files in cases.items():
        _root, vault = _lint_hint_repo(files)
        _r, f = _doctor_f_section(vault)
        try:
            tpls = _printed_lint_templates(f)
        except ValueError as e:
            tpls, f = [], f"{f[:1200]}\n解析失敗:{e}"
        check(f"{name}:印出恰{'兩' if name == 'Swift' else '一'}份範本", len(tpls) == (2 if name == "Swift" else 1), f[:1200])
        for n, t in enumerate(tpls):
            validate, tokens = ((m._lintproject_validate, ("{LINT_SARIF_DIR}",)) if name == "Swift" and n == 0
                                else (m._lintcheck_validate, ("{LINT_FILES}", "{LINT_FILES_CSV}")))
            check(f"{name}:範本過 lint-check 格式校驗", validate(t) == [], str(validate(t)))
            cmds = [c for v in t.values() for c in v]
            check(f"{name}:每條命令都帶那種宣告要的佔位符", bool(cmds) and all(any(k in c for k in tokens) for c in cmds), str(cmds))
    _root, vault = _lint_hint_repo({**cases["Kotlin"], **cases["eslint 新式"]})
    _r, f = _doctor_f_section(vault)
    tpls = _printed_lint_templates(f)
    check("Kotlin 加 eslint:兩份範本都印(kt 與 eslint)", _KT_HINT in f and any("kt" in t for t in tpls) and any("tsx" in t for t in tpls), f[:1500])


# ── Swift 專案沒接 SwiftLint 的提醒與範本(Projects/iOS新增告警接SwiftLint_計劃)──
_SWIFT_HINT = "SwiftLint 沒接"
_SWIFT_SRC = {"Sources/App/App.swift": "struct App {\n    func value() -> Int {\n        return 1\n    }\n}\n"}


def _swift_skeleton(extra=None, swift=True):
    """臨時 Swift 骨架(一支 .swift);swift=False 換成只有一支 .py 的對照組。"""
    return _init_skeleton("gctl-swiftinit-", _SWIFT_SRC if swift else {"main.py": "print(1)\n"}, extra)


def t_swift_lint_unwired_hint():
    """[S1][S3][S8] 健檢 F 段:Swift 專案兩支宣告檔都沒有 swift 鍵時講 SwiftLint 沒接、印含 swift 鍵的可貼範本、只提醒不擋。
    對照:只宣告別的棧照印;任一支宣告檔已有 swift 鍵、沒有 .swift 檔、工具鏈本體、任一支宣告檔壞掉都不印。
    翻紅:不看 swift 鍵 → ⑥⑦紅;不看有沒有 .swift → ④紅;不排工具鏈本體或壞宣告 → ⑧⑨紅;接在 eslint 或 Kotlin 之後的 elif → ⑩⑪紅;
    有 swift 鍵就當接了、或不看命令有沒有 swiftlint → ⑫紅([[Projects/iOS規則包接回合結束檢查_計劃]] S8)。"""
    py_decl = '{"py": ["ruff {LINT_FILES} > {LINT_SARIF_OUT}"]}'
    sw_decl = '{"swift": ["swiftlint lint --reporter sarif --output {LINT_SARIF_OUT} {LINT_FILES}"]}'
    sw_proj = '{"swift": ["swiftlint lint --reporter sarif --output {LINT_SARIF_DIR}/swiftlint.sarif"]}'
    _root, vault = _lint_hint_repo(_SWIFT_SRC)
    r, f = _doctor_f_section(vault)
    check("①健檢:Swift 無宣告講 SwiftLint 沒接,不另印通用的沒有接 linter", _SWIFT_HINT in f and "沒有接 linter" not in f, f[:800])
    check("②健檢:印可貼範本(swift 鍵、swiftlint、sarif)", '"swift"' in f and "swiftlint lint" in f and "--reporter sarif" in f, f[:1500])
    check("③健檢:只提醒、不計入問題數(健檢帶 --ci 跑,計入問題數結束碼就不是 0)", r.returncode == 0, f"rc={r.returncode}")
    _r0, f0 = _doctor_f_section(_lint_hint_repo({"main.py": "print(1)\n"})[1])
    check("④健檢對照:沒有 .swift 檔不印", _SWIFT_HINT not in f0, f0[:800])
    _r2, f2 = _doctor_f_section(_lint_hint_repo({**_SWIFT_SRC, ".lumos/lint.json": py_decl})[1])
    check("⑤健檢:只宣告 py 照講 SwiftLint 沒接", _SWIFT_HINT in f2, f2[:800])
    _r3, f3 = _doctor_f_section(_lint_hint_repo({**_SWIFT_SRC, ".lumos/lint.json": sw_decl})[1])
    check("⑥健檢對照:lint.json 已有 swift 鍵不印", _SWIFT_HINT not in f3, f3[:800])
    _r4, f4 = _doctor_f_section(_lint_hint_repo({**_SWIFT_SRC, ".lumos/lint-project.json": sw_proj})[1])
    check("⑦健檢對照:lint-project.json 已有 swift 鍵不印", _SWIFT_HINT not in f4, f4[:800])
    _r5, f5 = _doctor_f_section(_lint_hint_repo({**_SWIFT_SRC, "skills/lumos-project-notes/SKILL.md": "x\n", ".lumos/lint.json": py_decl})[1])
    check("⑧健檢對照:工具鏈本體不印", _SWIFT_HINT not in f5, f5[:800])
    for bad in (".lumos/lint.json", ".lumos/lint-project.json"):
        _r6, f6 = _doctor_f_section(_lint_hint_repo({**_SWIFT_SRC, bad: "{not json"})[1])
        check(f"⑨健檢對照:{bad} 壞掉不印 Swift 那則(壞 JSON 那則講)", _SWIFT_HINT not in f6 and "不是合法 JSON" in f6, f6[:800])
    _r7, f7 = _doctor_f_section(_lint_hint_repo({**_SWIFT_SRC, "eslint.config.js": "export default []\n"})[1])
    check("⑩[S8]健檢:根目錄另有 eslint 設定檔,Swift 那則照印、Swift 範本也印",
          _SWIFT_HINT in f7 and any("swift" in t for t in _printed_lint_templates(f7)), f7[:1500])
    _r8, f8 = _doctor_f_section(_lint_hint_repo({**_SWIFT_SRC, "app/src/main/java/com/demo/Main.kt": "fun main() {}\n"})[1])
    tp8 = _printed_lint_templates(f8)
    check("⑪[S8]健檢:同時有 .kt 且兩種都沒接,兩則都講、兩份範本都印",
          _SWIFT_HINT in f8 and _KT_HINT in f8 and any("swift" in t for t in tp8) and any("kt" in t for t in tp8), f8[:1500])
    pack = "ast-grep scan --config /x/configs/ast-grep/swift/sgconfig.yml --format sarif {LINT_FILES} > {LINT_SARIF_OUT}"
    lint_cmd = "swiftlint lint --reporter sarif --output {LINT_SARIF_OUT} {LINT_FILES}"
    for what, cmds, want in (("只有規則包那一條", [pack], True), ("規則包加一條 swiftlint", [pack, lint_cmd], False), ("同一條命令裡兩個都跑", [pack + " && " + lint_cmd], False),
                             ("規則包加一條別的工具", [pack, "periphery {LINT_FILES} > {LINT_SARIF_OUT}"], False), ("空清單", [], False), ("值是數字", 1, False)):
        r9, f9 = _doctor_f_section(_lint_hint_repo({**_SWIFT_SRC, ".lumos/lint.json": json.dumps({"swift": cmds})})[1])
        check(f"⑫健檢:lint.json 的 swift 是{what} → {'照講' if want else '不講'} SwiftLint 沒接、健檢沒當掉",
              (_SWIFT_HINT in f9) is want and "Traceback" not in r9.stdout + r9.stderr, f9[:800])
        if want:
            check("⑫理由講的是 SwiftLint 的告警看不到,不說 Swift 告警全看不到", "看不到 SwiftLint 的告警" in f9 and "看不到 Swift 告警" not in f9, f9[:800])


def t_swift_pack_unwired_hint():
    """[[Projects/iOS規則包接回合結束檢查_計劃]] S7:健檢 F 段在 lint.json 沒接 Swift 規則包時講出來、印可貼範本,只提醒不擋。
    沒接 = 沒有 swift 鍵,或 swift 清單非空而沒有任何一條命令指到這一包;整專案宣告有沒有不影響。
    翻紅:只看有沒有鍵 → 只有 swiftlint 那條紅;連整專案宣告一起看 → ②紅;空清單或非清單沒防 → 那兩條紅;不排工具鏈本體、壞宣告、沒有 .swift → ⑤⑥⑦紅。"""
    hint = "Swift 規則包沒接"
    m = _load_lumos_module()
    r, f = _doctor_f_section(_lint_hint_repo(_SWIFT_SRC)[1])
    tpls = [t for t in _printed_lint_templates(f) if "ast-grep" in str(t)]
    check("①兩支宣告檔都沒有:講規則包沒接、只提醒(rc0)", hint in f and r.returncode == 0, f"rc={r.returncode} {f[:800]}")
    check("①範本:swift 鍵恰一條 ast-grep 命令,指到 swift/sgconfig.yml、輸出 sarif", len(tpls) == 1 and list(tpls[0]) == ["swift"] and len(tpls[0]["swift"]) == 1
          and "/configs/ast-grep/swift/sgconfig.yml " in tpls[0]["swift"][0] and "--format sarif" in tpls[0]["swift"][0], str(tpls))
    check("①範本過逐檔宣告的格式校驗、也過自動執行白名單", bool(tpls) and m._lintcheck_validate(tpls[0]) == []
          and m._lint_wt_allow(tpls[0]["swift"][0], Path(GRAPHCTL).resolve().parents[1])[0] is not None, str(tpls))
    check("①驗接法的第③步要避開 Tests 資料夾(閘整支略過,在那裡驗會以為沒接上)", "不在 Tests 資料夾、檔名也不像測試檔" in f, f[:2500])
    check("①建議文字講存進逐檔宣告、已有 swift 鍵的加進清單", "把下面這份存成 .lumos/lint.json" in f and "加進它的清單" in f, f[:2500])
    pack = "ast-grep scan --config /x/configs/ast-grep/swift/sgconfig.yml --format sarif {LINT_FILES} > {LINT_SARIF_OUT}"
    lint_cmd = "swiftlint lint --reporter sarif --output {LINT_SARIF_OUT} {LINT_FILES}"
    cases = (("②只有整專案宣告接了 SwiftLint", {".lumos/lint-project.json": json.dumps({"swift": ["swiftlint lint --output {LINT_SARIF_DIR}/s.sarif"]})}, True),
             ("③lint.json 的 swift 只有 swiftlint", {".lumos/lint.json": json.dumps({"swift": [lint_cmd]})}, True),
             ("③lint.json 只宣告 py", {".lumos/lint.json": json.dumps({"py": ["ruff {LINT_FILES} > {LINT_SARIF_OUT}"]})}, True),
             ("④lint.json 已有這一包", {".lumos/lint.json": json.dumps({"swift": [lint_cmd, pack]})}, False),
             ("④swift 是空清單", {".lumos/lint.json": '{"swift": []}'}, False),
             ("④swift 是數字", {".lumos/lint.json": '{"swift": 1}'}, False),
             ("④swift 是字串", {".lumos/lint.json": '{"swift": "x"}'}, False),
             ("⑤工具鏈本體", {"skills/lumos-project-notes/SKILL.md": "x\n"}, False),
             ("⑥lint.json 壞掉", {".lumos/lint.json": "{not json"}, False),
             ("⑥lint-project.json 壞掉", {".lumos/lint-project.json": "{not json"}, False))
    for what, extra, want in cases:
        rr, ff = _doctor_f_section(_lint_hint_repo({**_SWIFT_SRC, **extra})[1])
        check(f"{what} → {'講' if want else '不講'}規則包沒接、健檢沒當掉", (hint in ff) is want and "Traceback" not in rr.stdout + rr.stderr, ff[:800])
    _r, f0 = _doctor_f_section(_lint_hint_repo({"main.py": "print(1)\n"})[1])
    check("⑦沒有 .swift 檔不講", hint not in f0, f0[:800])


def t_init_swift_lint_hint():
    """[S2][S3] 真跑 lumos init:Swift 骨架收尾印 SwiftLint 沒接、下一行獨立印 lumos doctor、不寫任何宣告檔;
    lint.json 或 lint-project.json 已有 swift 宣告不印;只宣告別的棧照印;任一支宣告檔壞掉不印。
    翻紅:init 不叫 Swift 判斷 → ①②⑦紅;判斷不看 swift 鍵 → ⑤⑥紅;不看有沒有 .swift → ④紅。"""
    import subprocess as _sp
    py_decl = '{"py": ["ruff {LINT_FILES} > {LINT_SARIF_OUT}"]}'
    sw_decl = '{"swift": ["swiftlint lint --reporter sarif --output {LINT_SARIF_OUT} {LINT_FILES}"]}'
    sw_proj = '{"swift": ["swiftlint lint --reporter sarif --output {LINT_SARIF_DIR}/swiftlint.sarif"]}'

    def init(d):
        r = _sp.run([sys.executable, GRAPHCTL, "init", "--name", "demo", "--no-hooks"], cwd=str(d), capture_output=True, text=True)
        return r.stdout + r.stderr

    d = _swift_skeleton()
    out = init(d)
    lines = out.splitlines()
    i = next((n for n, ln in enumerate(lines) if _SWIFT_HINT in ln), -1)
    check("①init:Swift 骨架印 SwiftLint 沒接", i >= 0 and lines[i].strip().startswith("⚠"), out[-1500:])
    check("②init:下一行獨立印 lumos doctor", 0 <= i < len(lines) - 1 and lines[i + 1].strip() == "lumos doctor", str(lines[i:i + 2]))
    check("③init:不寫兩支宣告檔", not (d / ".lumos" / "lint.json").exists() and not (d / ".lumos" / "lint-project.json").exists(), "")
    check("④init 對照:非 Swift 專案不印", _SWIFT_HINT not in init(_swift_skeleton(swift=False)), "")
    check("⑤init 對照:lint.json 已有 swift 鍵不印", _SWIFT_HINT not in init(_swift_skeleton({".lumos/lint.json": sw_decl})), "")
    check("⑥init 對照:lint-project.json 已有 swift 鍵不印", _SWIFT_HINT not in init(_swift_skeleton({".lumos/lint-project.json": sw_proj})), "")
    check("⑦init:lint.json 只宣告 py 照印", _SWIFT_HINT in init(_swift_skeleton({".lumos/lint.json": py_decl})), "")
    check("⑧init 對照:lint.json 壞掉不印", _SWIFT_HINT not in init(_swift_skeleton({".lumos/lint.json": "{not json"})), "")
    check("⑨init 對照:lint-project.json 壞掉不印", _SWIFT_HINT not in init(_swift_skeleton({".lumos/lint-project.json": "{not json"})), "")


def t_swift_lint_template_valid():
    """[S4] 健檢印的 SwiftLint 範本照印出來的字解析成 JSON:兩樣都沒接時印兩份、SwiftLint 在前,只有 swift 鍵、過整專案宣告那支格式校驗、
    就是程式裡那個具名常數(另一份是規則包,由 t_swift_pack_unwired_hint 守);
    建議文字講存進整專案宣告檔;指路講的節名在技能文件裡真的有,技能文件不另存一份命令;驗接法那一步不叫人提交再退回去
    (宣告檔會跟著不見),兩處都先講更新內附的工具、都講要驗到引用的那份設定。
    翻紅:範本拿掉 {LINT_SARIF_DIR} 或改回檔案清單 → ②紅;健檢印的不是常數那條命令 → ③紅;建議文字寫成 lint.json → ④紅;
    技能文件改了節名或又貼一份命令 → ⑤⑥紅;依技術棧指路那句的節名寫錯 → ⑤紅;驗法改回提交再退回、把「不要提交」改掉、更新工具那句拿掉或挪到後面、第 3 步拿掉引用設定那點 → ⑦紅;
    第 3 步那張比對表的方向寫反、少一列,或建議文字退回只叫人加一個 try!、沒講設定檔要先提交 → ⑦紅;表上的方向跟真的 SwiftLint 合不合由
    t_lint_new_swiftlint_real_outside_config 守。設定的鍵寫錯、測試位置的說法寫反、或閘改認 Xcode 的測試資料夾而文件沒跟上 → ⑧紅。"""
    m = _load_lumos_module()
    _root, vault = _lint_hint_repo(_SWIFT_SRC)
    _r, f = _doctor_f_section(vault)
    try:
        tpls = _printed_lint_templates(f)
    except ValueError as e:
        tpls, f = [], f"{f[:1200]}\n解析失敗:{e}"
    check("①印出兩份範本,都只有 swift 鍵", len(tpls) == 2 and all(list(t) == ["swift"] for t in tpls), f[:1200])
    tpls = tpls[:1]
    check("②範本過整專案宣告的格式校驗", bool(tpls) and all(m._lintproject_validate(t) == [] for t in tpls), str([m._lintproject_validate(t) for t in tpls]))
    cmds = [c for t in tpls for v in t.values() for c in v]
    check("③印的就是程式裡那個具名常數", cmds == [getattr(m, "_SWIFT_LINT_TEMPLATE_CMD", None)], str(cmds))
    check("④建議文字講存成整專案宣告檔", "把下面這份存成 .lumos/lint-project.json" in f, f[:1500])
    _need_src("skills/swift-idioms/gates.md")
    skill = (Path(GRAPHCTL).resolve().parent.parent / "skills" / "swift-idioms" / "gates.md").read_text(encoding="utf-8")
    home = str(getattr(m, "_SWIFT_LINT_TEMPLATE_HOME", ""))
    check("⑤指路常數講的節名在技能文件裡真的有", "gates.md〈檢查閘接法〉" in home and "\n## 檢查閘接法" in skill and home in f, home)
    check("⑤依技術棧指路那句講的是同一個節名", "gates.md〈回合結束檢查〉〈檢查閘接法〉" in m._LINT_STACK_ADVICE["swift"], m._LINT_STACK_ADVICE["swift"])
    check("⑥技能文件不另存一份命令,只指到健檢印的範本",
          "swiftlint lint " not in skill and "swiftlint --reporter sarif" not in skill and "lumos doctor" in skill.split("\n## 檢查閘接法", 1)[-1][:3000], "")
    sect = skill.split("\n## 檢查閘接法", 1)[-1]
    step3 = sect.split("\n3. 驗：", 1)[-1].split("**範本為什麼長這樣**", 1)[0]      # 只看第 3 步:後面幾節也提到引用的設定,整段比會放過
    advice = m._swift_lint_advice()
    for where, order, how in (("建議文字", advice, advice), ("技能文件", sect, step3)):
        check(f"⑦{where}:驗接法不用提交、也不叫人退回提交",
              'lumos lint-new --diff "HEAD..$(git stash create)"' in how and "不要提交" in how and "HEAD~1" not in how and "reset --hard" not in how, how[:1500])
        check(f"⑦{where}:先講更新內附的工具、再講存範本與驗", -1 < order.find("lumos update") < order.find("lint-project.json") < order.find("git stash create"), order[:1500])
        check(f"⑦{where}:驗的步驟講到設定檔引用的那一份也要驗(閘讀不到它時不會提醒)", "引用別份設定" in how, how[:1500])
    rows = [[c.strip() for c in ln.strip().strip("|").split("|")] for ln in step3.splitlines() if ln.strip().startswith("|")][2:]
    check("⑦技能文件第 3 步的比對表:打開與停用兩個方向都在、直接跑與閘的結果沒寫反",
          [(r[0][:2], *r[2:]) for r in rows] == [("打開", "會報", "要擋"), ("停用", "不報", "不該擋")], str(rows))
    check("⑦建議文字:加的是直接跑會報的寫法,try! 只是例子(專案可能停用那條規則)", "直接跑 swiftlint 會報" in advice, advice)
    check("⑦建議文字:驗之前先講設定檔要提交", -1 < advice.find(".swiftlint.yml 的先提交") < advice.find("git stash create"), advice)
    check("⑦技能文件第 3 步:內附工具的專案用推送前那一份驗", "python3.14 scripts/lumos" in step3, step3[:1500])
    import json as _json
    cfgs = [_json.loads(b.split("```", 1)[0]) for b in sect.split("```json\n")[1:] if "include_test_paths" in b.split("```", 1)[0]]
    check("⑧技能文件教的「測試位置也擋」設定真的有效", len(cfgs) == 1
          and m._lint_new_config(".", _json.dumps(cfgs[0]).encode(), from_snapshot=True)["include_test_paths"] == frozenset({"swift"}), str(cfgs))
    pat = m._PITFALL_DIFF_TEST_PAT
    where = [ln for ln in sect.splitlines() if "MyAppTests/FooTests.swift" in ln]
    check("⑧技能文件講的測試位置跟閘認的一致:Tests/ 算、MyAppTests/ 不算、照擋",
          len(where) == 1 and "照擋" in where[0] and "不在內" in where[0] and not pat.search("MyAppTests/FooTests.swift") and bool(pat.search("Tests/AppTests/T.swift")), "")


_SWIFT_CLEAN = "import Foundation\n\nstruct {name} {{\n    func value() -> Int {{\n        return {n}\n    }}\n}}\n"
_SWIFT_TRY = ("import Foundation\n\nstruct {name} {{\n    func value() -> Int {{\n"
              "        let data = try! JSONSerialization.data(withJSONObject: [{n}])\n        return data.count\n    }}\n}}\n")


def _swiftlint_real(prefix, base, head, direct=None):
    """真的 SwiftLint 照範本那條命令宣告、兩個提交,跑新增告警閘 → 判定;本機沒裝 SwiftLint 回 None(只驗到靜態那半:執行器沒有
    「跳過」這個狀態,見計劃的回頭條件)。base、head:{相對路徑: 內容}。專案根故意不換成真實路徑(macOS 暫存區經過捷徑)。
    direct 給清單時,另外在專案根直接跑一次,把報的規則名放進去。"""
    import shutil as _sh
    m = _lng_module()
    cmd = getattr(m, "_SWIFT_LINT_TEMPLATE_CMD", None)
    check("靜態那半:範本命令是具名常數、開頭是 swiftlint", isinstance(cmd, str) and cmd.startswith("swiftlint lint "), str(cmd))
    if not isinstance(cmd, str):
        return None
    if not _sh.which("swiftlint"):
        print("    (本機沒有 swiftlint,略過真跑)")
        return None
    root, git = _lng_repo(prefix)
    _csg_declare(root, [cmd], ext="swift")
    shas = []
    for files in (base, head):
        for rel, txt in files.items():
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_text(txt, encoding="utf-8")
        git("add", "-A")
        git("commit", "-m", f"第 {len(shas) + 1} 版")
        shas.append(git("rev-parse", "HEAD").stdout.strip())
    if direct is not None:
        import json as _json
        r = subprocess.run(["swiftlint", "lint", "--quiet", "--no-cache", "--reporter", "json"], cwd=str(root), capture_output=True, text=True, timeout=120)
        direct.extend(x["rule_id"] for x in _json.loads(r.stdout or "[]"))
    v = m._lint_new_verdict(root, f"{shas[0]}..{shas[1]}")
    check("真 SwiftLint 有跑(沒有拒跑、沒有自動放行)", v["ran"] == [cmd] and not v["autopass"], f"{v['status']} {v.get('autopass_reason')} {v.get('undone')}")
    return v


def t_lint_new_swiftlint_real_blocks_new():
    """[S6] 第二個提交在一支檔新加一個強制 try(SwiftLint 預設規則 force_try 會報):新增告警閘擋下那一條、指到那支檔;
    同一個提交也改到、但沒有新告警的另一支檔,與沒改到、原本就有同一種違規的第三支檔,都不算進去。
    翻紅:範本的規則命令或報告位置寫錯 → 沒跑到那條紅;位置對不回專案的檔 → 檔名那條紅。"""
    v = _swiftlint_real("gctl-lnswiftreal-",
                        {"Sources/App/Alpha.swift": _SWIFT_CLEAN.format(name="Alpha", n=1),
                         "Sources/App/Beta.swift": _SWIFT_CLEAN.format(name="Beta", n=2),
                         "Sources/App/Old.swift": _SWIFT_TRY.format(name="Old", n=3)},
                        {"Sources/App/Alpha.swift": _SWIFT_CLEAN.format(name="Alpha", n=4),
                         "Sources/App/Beta.swift": _SWIFT_TRY.format(name="Beta", n=5)})
    if v is not None:
        check("S6 恰擋下 Beta.swift 新增的強制 try", v["blocked"] is True and [(c["file"], c["rule"]) for c in v["new"]] == [("Sources/App/Beta.swift", "force_try")], str(v["new"]))


def t_lint_new_swiftlint_real_excluded():
    """[S7] 設定檔排除的寫法不用為這道閘改:不帶萬用字元的 Pods、帶一個星號的 */Generated(只排除一層底下的)、只納入 Sources 與 Generated 與 App,
    在閘裡都跟直接在專案根跑一致。同一個提交在五個位置各新加一個強制 try,只擋直接跑也會報的那兩支。
    翻紅:範本改回逐檔宣告點名快照路徑 → Pods 被擋、頂層 Generated 被安靜漏掉(計劃〈實測〉)。"""
    names = {"Sources/Alpha.swift": "Alpha", "Pods/Vendor/Beta.swift": "Beta", "App/Generated/Gamma.swift": "Gamma",
             "Generated/Delta.swift": "Delta", "Other/Epsilon.swift": "Epsilon"}
    cfg = 'included:\n  - Sources\n  - Pods\n  - App\n  - Generated\nexcluded:\n  - Pods\n  - "*/Generated"\n'
    v = _swiftlint_real("gctl-lnswiftexcl-",
                        {".swiftlint.yml": cfg, **{r: _SWIFT_CLEAN.format(name=n, n=1) for r, n in names.items()}},
                        {r: _SWIFT_TRY.format(name=n, n=1) for r, n in names.items()})
    if v is not None:
        check("S7 只擋沒被排除、也在納入清單裡的兩支", v["blocked"] is True and sorted(c["file"] for c in v["new"]) == ["Generated/Delta.swift", "Sources/Alpha.swift"], str(v["new"]))


def t_lint_new_swiftlint_real_rule_tightened():
    """[S11] 同一個提交把停用的規則打開、又改了一支沒有違規的檔:沒改到的檔原本就有的違規不擋。
    翻紅:範本拿掉 --lenient → SwiftLint 的 error 級被閘當成連帶的編譯錯誤,Old.swift 被擋。"""
    v = _swiftlint_real("gctl-lnswifttight-",
                        {".swiftlint.yml": "disabled_rules:\n  - force_try\n", "Sources/Old.swift": _SWIFT_TRY.format(name="Old", n=1),
                         "Sources/Alpha.swift": _SWIFT_CLEAN.format(name="Alpha", n=1)},
                        {".swiftlint.yml": "disabled_rules: []\n", "Sources/Alpha.swift": _SWIFT_CLEAN.format(name="Alpha", n=2)})
    if v is not None:
        check("S11 沒改到的檔的舊違規不擋", v["blocked"] is False and v["new"] == [] and v["status"] == "clean", f"{v['status']} {v['new']}")


def t_lint_new_swiftlint_real_outside_config():
    """技能文件〈檢查閘接法〉第 3 步那張比對表靠的事實:引用的設定用相對路徑放在 repo 外時,閘讀不到它、也不提醒,
    而且兩個方向都跟直接跑不一致,所以照表比就看得出來;同一份設定提交進 repo 就一致。
    紅了代表 SwiftLint 或閘的行為變了(例如找不到引用的設定改成報錯):去改那一節與計劃〈不做〉,不是改這支測試的預期。"""
    outside = Path(tempfile.mkdtemp(prefix="gctl-lnswiftshared-"))
    clean = _SWIFT_CLEAN.format(name="Alpha", n=1)
    cases = (("停用", "disabled_rules:\n  - force_try\n", _SWIFT_TRY.format(name="Alpha", n=1), "force_try", False),
             ("打開", "opt_in_rules:\n  - force_unwrapping\n", clean.replace("return 1", 'return Int("1")!'), "force_unwrapping", True))
    for kind, shared, bad, rule, reported in cases:
        (outside / "shared.yml").write_text(shared, encoding="utf-8")
        for place, ref, extra in (("repo 外", f"../{outside.name}/shared.yml", {}), ("repo 裡", "shared.yml", {"shared.yml": shared})):
            direct = []
            v = _swiftlint_real("gctl-lnswiftout-", {".swiftlint.yml": f"parent_config: {ref}\n", **extra, "Sources/Alpha.swift": clean},
                                {"Sources/Alpha.swift": bad}, direct)
            if v is None:
                continue
            gate = rule in [c["rule"] for c in v["new"]]
            check(f"{kind}規則、設定放{place}:直接跑{'會報' if reported else '不報'}", (rule in direct) is reported, str(direct))
            check(f"{kind}規則、設定放{place}:閘跟直接跑{'一致' if extra else '不一致'}", (gate == reported) is bool(extra), f"{v['status']} {v['new']}")
