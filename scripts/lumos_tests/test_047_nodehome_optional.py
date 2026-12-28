# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_047_nodehome_optional:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


def t_lands_in_field_format():
    """[S20] lands_in:清單欄位(lumos append 寫),每項 Systems/<名>——純字串、不帶 .md、不寫 [[連結]]、只收圖譜節點。"""
    print("t_lands_in_field_format")
    m = _load_lumos_inproc()
    check("①清單欄位白名單有 lands_in", "lands_in" in m.LIST_KEYS)
    check("②Systems/<名> 合格", m._lands_in_bad(["Systems/每支檔有家", "Systems/客人端 畫面"]) == [])
    bad = m._lands_in_bad(["[[Systems/A]]", "Systems/A.md", "Projects/B", "Systems/a/b", "", "A"])
    check("③連結寫法、帶 .md、非 Systems、多層、空的、沒前綴都算寫錯", len(bad) == 6, str(bad))
    v = mkvault()
    write(v, "Projects/P.md", "type: project\nstatus: doing", body="# P\n")
    r = run(v, "append", "P", "lands_in", "Systems/新篇")
    check("④lumos append 寫得進去", r.returncode == 0 and "Systems/新篇" in (v / "Projects" / "P.md").read_text(encoding="utf-8"), r.stderr[-300:])


def t_disposal_gate_requires_landing():
    """[S21] 處置閘多一步:設計審的計劃(Projects 底下、type: project)要有 lands_in、格式對;首筆帳在生效日之後才看、不回溯。"""
    print("t_disposal_gate_requires_landing")
    NEW = "2026-09-15T10:00:00+08:00"
    def _loop(v, lid, rel, fm, ts_override=NEW):
        spec = v / rel
        spec.parent.mkdir(parents=True, exist_ok=True)
        body = f"---\n{fm}\n---\n# spec\n規則甲：只在 0 命中時回退。\n"
        spec.write_text(body, encoding="utf-8")
        h = _sha256_of(spec)
        snap = v / f"{lid}-snap.md"; snap.write_text(body, encoding="utf-8")
        rpt = v / f"{lid}-rpt.md"; rpt.write_text("severity: minor\n甲\n引句：「規則甲：只在 0 命中時回退。」\n", encoding="utf-8")
        run(v, "canary", "record", "none", "--loop", lid, "--round", "r1", "--auditor", "s1-sonnet",
            "--severity", "minor", "--findings-set", "F1", "--refuted-set", "none", "--folded-set", "F1",
            "--report", str(rpt), "--snapshot", str(snap), "--spec", str(spec), "--reviewed", h, expect_rc=0)
        if ts_override:
            _ledger_patch_last(v.parent / ".canary-log.jsonl", lid, ts=ts_override)
        return run(v, "loop", "status", lid, "--disposal", "--spec", str(spec), "--repo", str(v.parent))
    v = mkvault()
    write(v, "Systems/A.md", "type: system\nstatus: doing\nsummary: |-\n  FLOW:x", body="# A\n")
    r = _loop(v, f"ld-a-{_M1U}", "Projects/a.md", "type: project\nstatus: doing")
    check("①沒寫 lands_in → FAIL 且理由含 落點", r.returncode == 1 and "落點: ✗" in r.stdout and "落點" in r.stdout.splitlines()[-1], r.stdout[-500:])
    r = _loop(v, f"ld-b-{_M1U}", "Projects/b.md", "type: project\nstatus: doing\nlands_in:\n  - Systems/A\n  - Systems/新篇")
    check("②寫了、格式對 → 那一步 ✓、整閘 PASS,新開的標出來", r.returncode == 0 and "落點: ✓" in r.stdout and "Systems/新篇(新開)" in r.stdout, r.stdout[-500:])
    r = _loop(v, f"ld-c-{_M1U}", "Projects/c.md", "type: project\nstatus: doing\nlands_in:\n  - \"[[Systems/A]]\"")
    check("③寫成連結 → FAIL 並點名那一項", r.returncode == 1 and "[[Systems/A]]" in r.stdout, r.stdout[-500:])
    r = _loop(v, f"ld-d-{_M1U}", "Projects/d.md", "type: project\nstatus: doing", ts_override="2026-09-11T10:00:00+08:00")
    check("④首筆帳早於生效日 → 不回溯", r.returncode == 0 and "落點: —" in r.stdout and "不回溯" in r.stdout, r.stdout[-500:])
    r = _loop(v, f"ld-e-{_M1U}", "Systems/e.md", "type: system\nstatus: doing")
    check("⑤審材不是 Projects 底下的計劃 → 不看", r.returncode == 0 and "不是這個圖譜 Projects 底下的計劃" in r.stdout, r.stdout[-500:])


def t_design_dispatch_shows_landing_sizes():
    """[S22] 設計審派工鏡頭附上落點每一篇的現況:存不存在、掛幾份計劃、幾行 KEY、幾條合約、管幾支檔、有沒有寫負責範圍。"""
    print("t_design_dispatch_shows_landing_sizes")
    import subprocess as sp
    root = _nh_repo()
    _nh_file(root, "src/a.py")
    _nh_node(root, "A", about=["src/a.py"],
             summary="FLOW:x\nKEY:★INVARIANT★ 金額不得為負 [test:t_x]\nKEY:第二行\nKEY:(2026-09-11 補)★CHECKPOINT★ 付款前先鎖單",
             extra='plan_refs:\n  - "[[Projects/舊一]]"\n  - "[[Projects/舊二]]"')
    import os as _os
    outside = Path(tempfile.mkdtemp(prefix="gctl-nh-outside-")) / "secret.md"
    outside.write_text('---\ntype: system\nplan_refs:\n  - "[[Projects/外一]]"\n  - "[[Projects/外二]]"\n  - "[[Projects/外三]]"\n---\n# 外面\n', encoding="utf-8")
    kb = root / "docs" / "kg-knowledge"
    _os.symlink(outside, kb / "Systems" / "捷徑.md")
    esc = _os.path.relpath(outside.with_suffix(""), kb)
    plan = kb / "Projects" / "新功能_計劃.md"
    plan.write_text("---\ntype: project\nstatus: doing\nlands_in:\n  - Systems/A\n  - Systems/新篇\n"
                    f"  - {esc}\n  - Systems/捷徑\n---\n# 新功能\n", encoding="utf-8")
    _nh_commit(root, "init")
    r = sp.run([sys.executable, GRAPHCTL, "dispatch-lens", "--spec", str(plan), "--repo", str(root)], capture_output=True, text=True)
    out = r.stdout + r.stderr
    check("①有落點現況段", "落點現況" in out, out[-600:])
    # 合約數用派工鏡頭既有的合約行判法(代碼審 r1 架構席:原本另寫一條正規式,KEY 後面帶括號說明的會漏算)
    check("②既有那篇:掛 2 份計劃、3 行 KEY、2 條合約(帶括號說明的也算)、管 1 支檔、有寫負責範圍",
          "‹Systems/A›:已存在;掛 2 份計劃、3 行 KEY、2 條合約、管 1 支檔、有寫負責範圍" in out, out[-600:])
    check("③還不存在的標要新開", "‹Systems/新篇›:還不存在(要新開)" in out, out[-600:])
    # 代碼審 r1 資安席:lands_in 沒驗寫法就拼路徑讀檔,能讀到圖譜外面的檔(印出它的統計)
    check("④寫法不對的(../ 跳出圖譜)不去讀、講明寫法看不懂", "寫法看不懂" in out and "掛 3 份計劃" not in out, out[-600:])
    check("⑤捷徑檔指到圖譜外面的不去讀", "‹Systems/捷徑›:指到圖譜外面" in out, out[-600:])


def t_nodehome_rules_in_hint_skill_and_discipline():
    """[S30] 每支檔有家的一句話版寫進:開新節點的提示、教寫節點的說明、節點還原 SOP(快查表與完整版)、
    注入每個專案的紀律區塊、設計審架構對齊派工範本——根因之一是規則只在私人記憶裡。"""
    print("t_nodehome_rules_in_hint_skill_and_discipline")
    import subprocess as sp
    repo = Path(GRAPHCTL).resolve().parent.parent
    places = {
        "教寫節點的說明": repo / "skills" / "lumos-project-notes" / "SKILL.md",
        "節點還原 SOP 快查表": repo / "skills" / "lumos-project-notes" / "commands" / "09-節點還原.md",
        "節點還原 SOP 完整版": repo / "skills" / "lumos-project-notes" / "reference.md",
        "紀律區塊範本": repo / "scripts" / "templates" / "graph-discipline.md",
        "架構對齊派工範本": repo / "skills" / "lumos-design-loop" / "templates.md",
    }
    if not all(p.exists() for p in places.values()):
        raise _SrcOnly("消費端沒有 skill 與範本(非來源 repo),這段沒驗到")
    for name, p in places.items():
        t = p.read_text(encoding="utf-8")
        check(f"①{name}提到每支檔有家", "每支檔有家" in t, str(p))
    for name in ("教寫節點的說明", "紀律區塊範本", "節點還原 SOP 快查表", "節點還原 SOP 完整版"):
        t = places[name].read_text(encoding="utf-8")
        check(f"②{name}給出建檔就帶 --code 與 --responsibility 的寫法", "--code" in t and "--responsibility" in t, name)
    tpl = places["架構對齊派工範本"].read_text(encoding="utf-8")
    sec = tpl.split("## 7.6", 1)[-1].split("\n## ", 1)[0]
    check("③架構對齊那一節有落點那一問", "落點合不合理" in sec, sec[:200])
    check("③b 那一節的計數字跟著改了(不再只寫三問)", "三問(設計審多第四問)" in sec and "三問(設計審四問)各一段" in sec, sec[:300])
    v = mkvault()
    r = run(v, "new", "system", "提示")
    check("④開新節點時印的提示講每支檔有家", "每支檔有家" in r.stdout and "responsibility" in r.stdout, r.stdout[-600:])


def t_nodehome_diff_shares_unchanged_notes():
    """[S38] 推送前:起點那一側只讀這段範圍裡有變動的節點,沒變的跟終點共用——不然每篇各 git show 一次,65 篇就超過 2 秒。"""
    print("t_nodehome_diff_shares_unchanged_notes")
    m = _load_lumos_inproc()
    root = _nh_repo()
    for i in range(20):
        _nh_file(root, f"src/f{i}.py")
        _nh_node(root, f"N{i}", about=[f"src/f{i}.py"], body=f"`src/f{i}.py`")
    _nh_commit(root, "base")
    base = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    _nh_file(root, "src/f3.py", "x = 9\n")
    _nh_node(root, "N3", about=["src/f3.py"], body="`src/f3.py` 改了")
    _nh_commit(root, "tip")
    tip = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    _nh_git(root, "checkout", "-qb", "other", base)
    _nh_file(root, "src/other.py")
    _nh_node(root, "Other", about=["src/other.py"], body="`src/other.py`")
    _nh_commit(root, "第三個提交")                 # 起點、終點都不是目前 checkout:兩側都得從 git 讀,才量得出有沒有共用
    calls = []
    real = m._lens_git
    def spy(repo_root, *args, **kw):
        if args and args[0] == "show":
            calls.append(args[1])
        return real(repo_root, *args, **kw)
    m._lens_git = spy
    try:
        import io, contextlib
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            rc = m.cmd_home_check(repo=str(root), diff_range=f"{base}..{tip}")
    finally:
        m._lens_git = real
    base_reads = [c for c in calls if c.startswith(base + ":docs/")]
    check("①起點那一側只讀有變動的節點(N3 一篇),其餘 19 篇跟終點共用", len(base_reads) <= 1, f"{len(base_reads)} {base_reads[:5]}")
    check("②判定照樣正確(沒有新違規)", rc == 0, str(rc))


def t_nodehome_config_and_vendored_from_snapshot():
    """[S38] 設定從被檢查的那個版本讀:工作目錄裡沒暫存的 gate=off 關不掉提交索引的檢查;推送前讀終點那個提交的設定。"""
    print("t_nodehome_config_and_vendored_from_snapshot")
    import json as _j
    root = _nh_repo({"node_home": {"gate": "on"}})
    _nh_base(root)
    _nh_file(root, "src/c.py")
    _nh_git(root, "add", "-A")
    (root / ".lumos" / "config.json").write_text(_j.dumps({"node_home": {"gate": "off"}}), encoding="utf-8")
    rc, out = _nh_check(root)
    check("①只在工作目錄把開關改成 off、沒暫存 → 照樣擋", rc == 1 and "c.py" in out, out[-400:])
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("②把 off 一起加進索引 → 才照設定跳過", rc == 0 and "關掉了" in out, out[-400:])
    _nh_git(root, "commit", "-qm", "c 沒家、開關關掉(被檢查的那個版本)", "--no-verify")
    (root / ".lumos" / "config.json").write_text(_j.dumps({"node_home": {"gate": "on"}}), encoding="utf-8")
    rc, out = _nh_check(root, "--diff", "HEAD~1..HEAD")
    check("③推送前讀終點那個提交的設定(off),不讀工作目錄(on)", rc == 0 and "關掉了" in out, out[-400:])


def t_nodehome_other_branch_rename_uses_commit_spelling():
    """[S2] 比對「家」用字面比對鍵、不讀磁碟:推送一個不是目前 checkout 的分支、裡面有大小寫改名時,不會因為磁碟拼法誤擋。"""
    print("t_nodehome_other_branch_rename_uses_commit_spelling")
    root = _nh_repo()
    _nh_file(root, "src/foo.py")
    _nh_node(root, "Foo", about=["src/foo.py"], body="`src/foo.py`")
    _nh_commit(root, "A")
    a = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    _nh_git(root, "checkout", "-qb", "feat")
    _nh_git(root, "mv", "src/foo.py", "src/tmp.py")
    _nh_git(root, "mv", "src/tmp.py", "src/Foo.py")
    _nh_node(root, "Foo", about=["src/Foo.py"], body="`src/Foo.py`")
    _nh_commit(root, "B:大小寫改名,同一個提交順手改 about_code")
    b = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    _nh_git(root, "checkout", "-q", a)
    rc, out = _nh_check(root, "--diff", f"{a}..{b}")
    check("①目前 checkout 在 A(磁碟是小寫 foo.py)推 B → 不誤擋", rc == 0, out[-500:])


def t_nodehome_new_file_awakens_foreign_ref():
    """[S9] 新增的檔喚醒沒改的節點裡原本就寫著的檔名:那篇從這次起就是別人檔的入口 → 擋。"""
    print("t_nodehome_new_file_awakens_foreign_ref")
    root = _nh_repo()
    _nh_base(root)
    _nh_node(root, "A", about=["src/a.py"], body="`src/a.py`,以後會有 `src/later.py`")
    _nh_commit(root, "A 先寫了一個還不存在的檔名")
    _nh_file(root, "src/later.py")
    _nh_node(root, "L", about=["src/later.py"], body="`src/later.py`")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("①新增 later.py(家是 L),A 沒改但從此是它的入口 → rc1、講明是被喚醒的", rc == 1 and "Systems/A" in out and "這篇沒改" in out, out[-600:])
    # 代碼審 r1 正確性席:那篇的反引號可能只是舉例、剛好同名;而且同一個提交裡改它會被寫回落點擋——訊息要指出能走的路
    check("②訊息指出要另開一個提交先改那篇,並分「原本就在講它」與「只是剛好同名」兩種改法",
          "另開一個提交" in out and "剛好同名" in out and "[[Systems/L]]" in out, out[-900:])
    _nh_node(root, "A", about=["src/a.py"], body="`src/a.py`,以後會有 later 那支檔")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("③同一個提交裡順手改 A → 還是擋(A 不是這次改動檔的家),所以才要另開提交", rc == 1 and "不是任何一支改動檔的家" in out, out[-600:])
    _nh_git(root, "reset", "-q", "--hard")
    _nh_git(root, "clean", "-qfd")
    _nh_node(root, "A", about=["src/a.py"], body="`src/a.py`,以後會有 later 那支檔")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("④照訊息先提交一個只改 A 的提交 → rc0(沒動程式的提交不查寫回落點)", rc == 0, out[-600:])
    _nh_commit(root, "先改 A")
    _nh_file(root, "src/later.py")
    _nh_node(root, "L", about=["src/later.py"], body="`src/later.py`")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("⑤再提交新檔與它的家 → rc0", rc == 0, out[-600:])
    _nh_commit(root, "later")
    rc, out = _nh_check(root, "--diff", "HEAD~2..HEAD")
    check("⑥推送前把兩個提交一起查 → rc0", rc == 0, out[-600:])


def t_nodehome_route_counts_deleted_files():
    """[S11][S13] 刪掉的需要家的檔也算改動:說明要寫進它刪之前的家,不能寫進不相干的節點。"""
    print("t_nodehome_route_counts_deleted_files")
    root = _nh_repo()
    _nh_base(root)
    _nh_git(root, "rm", "-q", "src/a.py")
    _nh_node(root, "A", about=[], body="a 已拿掉")
    _nh_node(root, "B", about=["src/b.py"], body="`src/b.py`;也寫一句 a 為什麼刪")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("①刪 a.py、說明寫進 B → rc1(B 不是 a 的家)", rc == 1 and "Systems/B" in out and "不是任何一支改動檔的家" in out, out[-600:])
    _nh_git(root, "checkout", "HEAD", "--", "docs/kg-knowledge/Systems/B.md")
    rc, out = _nh_check(root)
    check("②說明只寫進 a 刪之前的家 A → rc0", rc == 0, out[-600:])


def t_nodehome_decisions_compared_by_value():
    """[S12] 決策比解析後的值:只把 content: a 改成 content: \\"a\\" 這種等價寫法,不算內容有變。"""
    print("t_nodehome_decisions_compared_by_value")
    m = _load_lumos_inproc()
    a = m._nodehome_parse_note("---\ntype: system\nstatus: doing\ndecisions:\n  - content: a\n    id: d1\n---\n# t\n")
    b = m._nodehome_parse_note('---\ntype: system\nstatus: doing\ndecisions:\n  - content: "a"\n    id: d1\n---\n# t\n')
    c = m._nodehome_parse_note("---\ntype: system\nstatus: doing\ndecisions:\n  - content: b\n    id: d1\n---\n# t\n")
    check("①等價寫法 → 內容沒變", a["sig"] == b["sig"], f"{a['sig'][1]} vs {b['sig'][1]}")
    check("②值真的變了 → 內容有變", a["sig"] != c["sig"])


def t_nodehome_gov_event_shape():
    """[S27] 治理帳 nodes 只放程式檔路徑;別人的檔名那種違規,程式檔進 nodes、節點進 notes,配對也記。"""
    print("t_nodehome_gov_event_shape")
    import json as _j
    root = _nh_repo()
    (root / "docs" / ".governance-log.jsonl").write_text("", encoding="utf-8")
    _nh_base(root)
    _nh_node(root, "A", about=["src/a.py"], body="`src/a.py` 也寫 `src/b.py`")
    _nh_git(root, "add", "-A")
    rc, _out = _nh_check(root)
    ev = [_j.loads(l) for l in (root / "docs" / ".governance-log.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()][-1]
    check("①nodes 只有程式檔", rc == 1 and ev.get("nodes") == ["src/b.py"], str(ev)[:300])
    check("②節點另放 notes", ev.get("notes") == ["Systems/A.md"], str(ev)[:300])
    check("③配對有(檔,節點)", ["src/b.py", "Systems/A.md"] in (ev.get("pairs") or []), str(ev)[:300])


def t_nodehome_gov_shows_pairs():
    """[S27] lumos gov --full 看得到擋下事件的(檔,節點)配對——回頭條件要用它列出被逼出來的 about_code。"""
    print("t_nodehome_gov_shows_pairs")
    import subprocess as sp
    root = _nh_repo()
    (root / "docs" / ".governance-log.jsonl").write_text("", encoding="utf-8")
    _nh_base(root)
    _nh_file(root, "src/a.py", "x = 2\n")
    _nh_node(root, "B", about=["src/b.py"], body="`src/b.py` 寫 a 的事")
    _nh_git(root, "add", "-A")
    _nh_check(root)
    r = sp.run([sys.executable, GRAPHCTL, "--vault", str(root / "docs" / "kg-knowledge"), "gov", "--full"], capture_output=True, text=True)
    check("①gov --full 印出配對", "配對:src/a.py → Systems/B.md" in r.stdout, r.stdout[-600:])


def t_doctor_nodehome_bypass_split_all_sections():
    """[S39] 三段都分「守衛上線後才出現」與「上線前就在」;改名繞過的檔也算上線後。"""
    print("t_doctor_nodehome_bypass_split_all_sections")
    root = _nh_repo()
    _nh_base(root)
    _nh_node(root, "Old", about=["src/a.py"], body="`src/a.py` 舊帳寫了 `src/b.py`")
    for f in "cdef":
        _nh_file(root, f"lib/{f}.py")
    _nh_node(root, "BigOld", about=[f"lib/{f}.py" for f in "cdef"], resp=None, body="`lib/c.py`")
    _nh_file(root, "src/r.py", "r = '這支檔的內容獨一無二,改名偵測才不會配到別支同內容的新檔'\n")
    _nh_commit(root, "上線前的舊帳")
    (root / "scripts" / "hooks").mkdir(parents=True)
    (root / "scripts" / "hooks" / "pre-commit").write_text("#!/bin/bash\nlumos home check --staged\n", encoding="utf-8")
    _nh_commit(root, "裝上檢查")
    _nh_node(root, "New", about=["src/b.py"], body="`src/b.py` 繞過時寫進 `src/a.py`")
    for f in "ghij":
        _nh_file(root, f"lib2/{f}.py")
    _nh_node(root, "BigNew", about=[f"lib2/{f}.py" for f in "ghij"], resp=None, body="`lib2/g.py`")
    _nh_git(root, "mv", "src/r.py", "src/r2.py")
    _nh_commit(root, "繞過")
    rc, out = _nh_doctor(root)
    s8, s9, s10 = (out[out.find(a):out.find(b)] for a, b in (("[S8]", "[S9]"), ("[S9]", "[S10]"), ("[S10]", "[H]")))
    check("①S8:改名繞過的 r2.py 算上線後", "上線之後才新增" in s8 and "src/r2.py" in s8.split("上線前就在")[0], s8[:600])
    check("②S9:上線後才寫進的別人檔名單獨一群", "上線之後才寫進" in s9 and "Systems/New" in s9.split("舊帳")[0] and "Systems/Old" in s9.split("舊帳")[-1], s9[:600])
    check("③S10:上線後才變成管太多的單獨一群", "上線之後才變成" in s10 and "Systems/BigNew" in s10.split("(舊帳)")[0], s10[:600])


def t_doctor_nodehome_lists_non_utf8_names():
    """[S28] 檔名不是 UTF-8 的程式檔在健檢 S8 列出來(永遠當不了誰的家,建議改名或排除)。"""
    print("t_doctor_nodehome_lists_non_utf8_names")
    import subprocess as sp
    root = _nh_repo()
    _nh_base(root)
    name = b"src/\xa4\xa4\xa4\xe5.py"
    blob = sp.run(["git", "-C", str(root), "hash-object", "-w", "--stdin"], input=b"y = 1\n", capture_output=True).stdout.strip()
    sp.run([b"git", b"-C", str(root).encode(), b"update-index", b"--add", b"--cacheinfo", b"100644," + blob + b"," + name], capture_output=True)
    rc, out = _nh_doctor(root)
    s8 = out[out.find("[S8]"):out.find("[S9]")]
    check("①S8 講有檔名不是 UTF-8 的程式檔", "不是 UTF-8" in s8 and "Traceback" not in out, s8[:500])


def t_nodehome_newly_required_file_counts_as_new():
    """[S3] 這次才變成需要家的檔也算新增:捷徑檔換成真的程式檔(git 標 T)、沒副檔名的檔補上 #!——
    不能只因為路徑以前就在,就從「擋」降成「提醒」(代碼審 r1 正確性席)。"""
    print("t_nodehome_newly_required_file_counts_as_new")
    import os as _os
    root = _nh_repo()
    _nh_base(root)
    _os.symlink("a.py", root / "src" / "tool.py")
    _nh_file(root, "bin/run", "echo hi\n")
    _nh_commit(root, "捷徑檔與沒副檔名的檔,都還不需要家")
    (root / "src" / "tool.py").unlink()
    _nh_file(root, "src/tool.py", "import os\n")
    _nh_git(root, "add", "-A")
    st = _nh_git(root, "diff", "--cached", "--name-status").stdout
    rc, out = _nh_check(root)
    check("①捷徑檔換成真程式檔(git 標 T)、沒家 → rc1,當成新增", st.startswith("T") and rc == 1
          and "■ 這幾支程式檔沒有家" in out and "tool.py" in out, st + out[-600:])
    _nh_node(root, "Tool", about=["src/tool.py"])
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("②同一個提交順手建家 → rc0", rc == 0, out[-600:])
    _nh_git(root, "reset", "-q", "--hard")
    _nh_git(root, "clean", "-qfd")
    _nh_file(root, "bin/run", "#!/bin/sh\necho hi\n")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("③沒副檔名的舊檔補上 #! 變成程式、沒家 → rc1", rc == 1 and "■ 這幾支程式檔沒有家" in out and "run" in out, out[-600:])
    _nh_commit(root, "繞過提交前檢查")
    rc, out = _nh_check(root, "--diff", "HEAD~1..HEAD")
    check("④推送前也一樣擋", rc == 1 and "■ 這幾支程式檔沒有家" in out, out[-600:])


def t_nodehome_config_disk_read_skips_symlink():
    """[S37] 健檢開頭那一行直讀工作目錄的設定檔:是捷徑檔就不跟過去讀,用預設並留一句——
    跟提交前、推送前讀快照那條路一樣不認捷徑檔(代碼審 r1 資安席:設定檔被做成捷徑檔時會讀到本機任意檔)。"""
    print("t_nodehome_config_disk_read_skips_symlink")
    import os as _os
    m = _load_lumos_inproc()
    root = _nh_repo()
    outside = Path(tempfile.mkdtemp(prefix="gctl-nh-cfg-")) / "c.json"
    outside.write_text('{"node_home": {"gate": "off"}}', encoding="utf-8")
    (root / ".lumos").mkdir()
    _os.symlink(outside, root / ".lumos" / "config.json")
    cfg = m._nodehome_config(root)
    check("①設定檔是捷徑檔 → 不跟過去讀,用預設 on、留一句講明", cfg["mode"] == "on" and any("捷徑檔" in w for w in cfg["warnings"]), repr(cfg))
    (root / ".lumos" / "config.json").unlink()
    (root / ".lumos" / "config.json").write_text('{"node_home": {"gate": "off"}}', encoding="utf-8")
    check("②一般檔照讀", m._nodehome_config(root)["mode"] == "off", "")
    # 代碼審 r2 資安席、邊界席:只看 config.json 本身是不是捷徑,整個 .lumos 資料夾是捷徑時照樣讀到外面那支
    root2 = _nh_repo()
    (outside.parent / "config.json").write_text('{"node_home": {"gate": "off"}}', encoding="utf-8")
    _os.symlink(outside.parent, root2 / ".lumos")
    cfg2 = m._nodehome_config(root2)
    check("③.lumos 資料夾本身是捷徑 → 一樣不跟過去讀,用預設 on、留一句", cfg2["mode"] == "on" and any("捷徑" in w for w in cfg2["warnings"]), repr(cfg2))


def t_nodehome_cli_rejects_both_modes():
    """[S24] --staged 與 --diff 同給 → 用法錯誤 rc2,不靜默選邊。"""
    print("t_nodehome_cli_rejects_both_modes")
    import subprocess as sp
    root = _nh_repo()
    _nh_base(root)
    r = sp.run([sys.executable, GRAPHCTL, "home", "check", "--staged", "--diff", "HEAD..HEAD", "--repo", str(root)], capture_output=True, text=True)
    check("①同給 → rc2", r.returncode == 2, r.stderr[-300:])
    check("②訊息是白話中文、講明擇一(不是 argparse 的英文)", "不能一起用" in r.stderr and "not allowed" not in r.stderr, r.stderr[-300:])


def t_nodehome_planned_to_doing_requires_responsibility():
    """[S17] 這次才成為現況(planned/deferred 升成 doing/done/stale)也算出生,沒寫負責範圍 → 擋。"""
    print("t_nodehome_planned_to_doing_requires_responsibility")
    root = _nh_repo()
    _nh_base(root)
    _nh_node(root, "P", status="planned", resp=None, body="還沒做")
    _nh_commit(root, "規劃中")
    _nh_file(root, "src/x.py")
    _nh_node(root, "P", about=["src/x.py"], status="doing", resp=None, body="`src/x.py`")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("①planned → doing、管 1 支、沒寫負責範圍 → rc1", rc == 1 and "Systems/P" in out and "負責範圍" in out, out[-500:])
    _nh_node(root, "P", about=["src/x.py"], status="doing", body="`src/x.py`")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("②寫了 → rc0", rc == 0, out[-500:])


def t_disposal_landing_requires_spec_in_vault():
    """[S21] 落點那一步只認這個圖譜 Projects 底下的計劃:外面一個叫 Projects 的資料夾冒充不了。"""
    print("t_disposal_landing_requires_spec_in_vault")
    v = mkvault()
    outside = Path(tempfile.mkdtemp(prefix="gctl-fakeproj-")) / "Projects"
    outside.mkdir()
    spec = outside / "fake.md"
    body = "---\ntype: project\nstatus: doing\nlands_in:\n  - Systems/A\n---\n# spec\n規則甲：只在 0 命中時回退。\n"
    spec.write_text(body, encoding="utf-8")
    h = _sha256_of(spec)
    snap = v / "fk-snap.md"; snap.write_text(body, encoding="utf-8")
    rpt = v / "fk-rpt.md"; rpt.write_text("severity: minor\n甲\n引句：「規則甲：只在 0 命中時回退。」\n", encoding="utf-8")
    lid = f"fk-{_M1U}"
    run(v, "canary", "record", "none", "--loop", lid, "--round", "r1", "--auditor", "s1-sonnet", "--severity", "minor",
        "--findings-set", "F1", "--refuted-set", "none", "--folded-set", "F1", "--report", str(rpt), "--snapshot", str(snap),
        "--spec", str(spec), "--reviewed", h, expect_rc=0)
    _ledger_patch_last(v.parent / ".canary-log.jsonl", lid, ts="2026-09-15T10:00:00+08:00")
    r = run(v, "loop", "status", lid, "--disposal", "--spec", str(spec), "--repo", str(v.parent))
    check("①圖譜外的 Projects/fake.md 不當成計劃(不看落點,也不給 ✓)", "落點: —" in r.stdout and "不是這個圖譜" in r.stdout and "落點: ✓" not in r.stdout, r.stdout[-500:])


def t_nodehome_diff_route_per_commit():
    """[S11][S26] 推送前整段比時,規則三只看同一個提交裡也改了程式的節點:純整理節點的提交跟改程式的提交一起推,不會被混在一起誤擋。"""
    print("t_nodehome_diff_route_per_commit")
    root = _nh_repo()
    _nh_base(root)
    base = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    _nh_file(root, "src/a.py", "x = 2\n")
    _nh_node(root, "A", about=["src/a.py"], body="`src/a.py` 新行為")
    _nh_commit(root, "改程式,說明寫進它的家")
    _nh_node(root, "B", about=["src/b.py"], body="`src/b.py` 補一段整理")
    _nh_commit(root, "純整理節點")
    rc, out = _nh_check(root, "--diff", f"{base}..HEAD")
    check("①改程式的提交+純整理的提交一起推 → rc0(整理那篇不算落錯篇)", rc == 0, out[-600:])
    _nh_file(root, "src/a.py", "x = 3\n")
    _nh_node(root, "B", about=["src/b.py"], body="`src/b.py` 寫 a 的事")
    _nh_commit(root, "同一個提交改 a、說明寫進 B")
    rc, out = _nh_check(root, "--diff", f"{base}..HEAD")
    check("②同一個提交裡改程式又寫進不是家的節點 → 照擋", rc == 1 and "Systems/B" in out, out[-600:])


_NH_TAG_TESTS = ("old", "new", "keep", "drop", "more", "y", "more2", "more3", "head", "fw", "between", "line",
                 "ex", "ex2", "fence", "fence2", "in_", "in2", "alive")


def _nh_tag_repo(extra_tests=()):
    """只換測試綁定那組的測試專案:python 測試棧,tests/test_b.py 有 test_<名> 這些真測試(綁定要指得到真測試才算只換綁定)。"""
    root = _nh_repo({"test_profile": "python"})
    _nh_file(root, "tests/test_b.py", "".join(f"def test_{n}():\n    pass\n\n\n" for n in _NH_TAG_TESTS + tuple(extra_tests)))
    _nh_file(root, "src/a.py")
    _nh_file(root, "src/b.py")
    _nh_node(root, "A", about=["src/a.py"], body="實作在 `src/a.py`。")
    return root


def t_nodehome_optional_test_home_writeback():
    """已宣告的測試家可接同次寫回；不把測試免安家改成全部強制安家。"""
    import subprocess as _sp, os as _os
    cases = (("mixed", 0), ("test-only", 0), ("untouched-test", 1),
             ("unowned-test", 0), ("ignored-test", 1), ("symlink-test", 1),
             ("deleted-test", 0), ("renamed-test", 0), ("json-home", 1),
             ("new-homeless", 1), ("diff-mixed", 0), ("diff-split", 1),
             ("pure-test-other-home", 0), ("diff-middle-delete", 0),
             ("diff-middle-rename", 0), ("diff-double-rename", 0),
             ("shebang-index-positive", 0), ("shebang-index-negative", 1))
    for optimized in (False, True):
        for case, expected in cases:
            root = _nh_repo({"node_home": {"ignore": ["scripts/test_checks.py"]}}
                            if case == "ignored-test" else None)
            _nh_file(root, "src/a.py")
            test_path = "tests/check" if case.startswith("shebang-index-") else "scripts/test_checks.py"
            test = _nh_file(root, test_path)
            _nh_node(root, "Production", about=["src/a.py"], body="production context")
            home_path = "src/fixture.json" if case == "json-home" else test_path
            if case == "json-home":
                _nh_file(root, home_path, "{}\n")
            if case == "symlink-test":
                target = _nh_file(root, "fixture.txt", "test data\n")
                test.unlink()
                _os.symlink(target, test)
            home = None if case == "unowned-test" else _nh_node(
                root, "TestHome", about=[home_path], body="test context")
            _nh_commit(root, "baseline")
            base = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
            if case not in ("untouched-test", "symlink-test", "json-home", "diff-middle-delete", "diff-middle-rename", "diff-double-rename"):
                if case == "deleted-test":
                    test.unlink()
                elif case == "renamed-test":
                    new_test = root / "scripts/test_renamed.py"
                    test.rename(new_test)
                else:
                    _nh_file(root, test_path, "#!/usr/bin/env python3\nx = 2\n"
                             if case == "shebang-index-positive" else "x = 2\n")
            if case == "diff-double-rename":
                middle = root / "scripts/test_mid.py"
                test.rename(middle)
                home.write_text(home.read_text().replace(test_path, "scripts/test_mid.py"))
                _nh_commit(root, "test rename before mixed commit")
                test = middle
                _nh_file(root, "scripts/test_mid.py", "x = 2\n")
            if case == "diff-split":
                _nh_commit(root, "test change only")
            if case not in ("test-only", "pure-test-other-home"):
                _nh_file(root, "src/a.py", "x = 2\n")
            if case == "new-homeless":
                _nh_file(root, "src/new.py", "x = 2\n")
            if case == "json-home":
                _nh_file(root, home_path, '{"changed": true}\n')
            if home is None or case == "pure-test-other-home":
                home = root / "docs/kg-knowledge/Systems/Production.md"
            if case in ("diff-middle-delete", "diff-middle-rename"):
                test = _nh_file(root, "scripts/test_temp.py", "x = 2\n")
            text = home.read_text(encoding="utf-8")
            if case == "renamed-test":
                text = text.replace("scripts/test_checks.py", "scripts/test_renamed.py")
            if case in ("diff-middle-delete", "diff-middle-rename"):
                text = text.replace("scripts/test_checks.py", "scripts/test_temp.py")
            elif case == "diff-double-rename":
                text = text.replace("scripts/test_checks.py", "scripts/test_mid.py")
            home.write_text(text + "\nWHY:This test guards an independently reproduced failure.\n", encoding="utf-8")
            _nh_git(root, "add", "-A")
            if case.startswith("shebang-index-"):
                _nh_file(root, test_path, "x = 3\n" if case == "shebang-index-positive"
                         else "#!/usr/bin/env python3\nx = 3\n")
            # 前置斷言查實際索引，不讓其他錯誤恰好提供相同退出碼。
            staged_paths = set(_nh_git(root, "diff", "--cached", "--name-only").stdout.splitlines())
            intended = test.relative_to(root).as_posix()
            expected_own = ("src/a.py" if case in ("unowned-test", "pure-test-other-home") else
                            "scripts/test_renamed.py" if case == "renamed-test" else
                            home_path if case == "json-home" else intended)
            check(f"測試家現場/{optimized}/{case}:宣告歸屬成立",
                  f"  - {expected_own}\n" in home.read_text(), home.read_text())
            check(f"測試家現場/{optimized}/{case}:正式程式啟動條件成立",
                  ("src/a.py" in staged_paths) == (case not in ("test-only", "pure-test-other-home")), str(staged_paths))
            if case not in ("diff-split", "diff-middle-delete", "diff-middle-rename", "diff-double-rename"):
                check(f"測試家現場/{optimized}/{case}:測試變更條件成立",
                      (("scripts/test_renamed.py" if case == "renamed-test" else test_path) in staged_paths)
                      == (case not in ("untouched-test", "symlink-test", "json-home")), str(staged_paths))
            if case == "ignored-test":
                check(f"測試家現場/{optimized}/{case}:索引排除設定成立",
                      "scripts/test_checks.py" in _nh_git(root, "show", ":.lumos/config.json").stdout)
            if case == "symlink-test":
                check(f"測試家現場/{optimized}/{case}:索引為連結不是一般檔",
                      _nh_git(root, "ls-files", "-s", "--", test_path).stdout.startswith("120000 "))
            check(f"測試家現場/{optimized}/{case}:寫回正文已入索引",
                  home.relative_to(root).as_posix() in staged_paths, str(staged_paths))
            if case in ("diff-middle-delete", "diff-middle-rename", "diff-double-rename"):
                check(f"測試家現場/{optimized}/{case}:唯一候選是中間測試",
                      intended in staged_paths and "scripts/test_checks.py" not in staged_paths
                      and intended not in _nh_git(root, "ls-tree", "-r", "--name-only", base).stdout.splitlines(),
                      str(staged_paths))
                check(f"測試家現場/{optimized}/{case}:中間測試已宣告家",
                      f"  - {intended}\n" in home.read_text(), home.read_text())
            if case.startswith("shebang-index-"):
                indexed = _nh_git(root, "show", ":" + test_path).stdout
                check(f"測試家現場/{optimized}/{case}:索引與磁碟首行相反",
                      indexed.startswith("#!") == (case == "shebang-index-positive")
                      and test.read_text().startswith("#!") != indexed.startswith("#!"), indexed)
            mode = ["--staged"]
            if case.startswith("diff-"):
                _nh_commit(root, "production and graph change")
                if case in ("diff-middle-delete", "diff-middle-rename", "diff-double-rename"):
                    if case == "diff-middle-delete":
                        test.unlink()
                    else:
                        final = root / "scripts/test_final.py"
                        previous = test.relative_to(root).as_posix()
                        test.rename(final)
                        home.write_text(home.read_text().replace(previous, "scripts/test_final.py"))
                    _nh_commit(root, "remove intermediate test path")
                tip = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
                if case in ("diff-middle-delete", "diff-middle-rename", "diff-double-rename"):
                    check(f"測試家現場/{optimized}/{case}:候選不在終點",
                          intended not in _nh_git(root, "ls-tree", "-r", "--name-only", tip).stdout.splitlines(), tip)
                mode = ["--diff", base + ".." + tip]
            result = _sp.run([sys.executable, *(["-O"] if optimized else []), GRAPHCTL,
                              "home", "check", *mode, "--repo", str(root)],
                             capture_output=True, text=True)
            check(f"測試家寫回/{optimized}/{case}:預期rc{expected}",
                  result.returncode == expected, result.stdout + result.stderr)
            if expected == 1:
                output = result.stdout + result.stderr
                clue = "src/new.py" if case == "new-homeless" else "Systems/TestHome"
                reason = "沒有家" if case == "new-homeless" else "不是任何一支改動檔的家"
                check(f"測試家拒收理由/{optimized}/{case}:命中目標規則",
                      clue in output and reason in output, output)


def t_nodehome_optional_test_snapshot_race():
    '''讀取前才改工作目錄，不能換掉索引/提交的測試證據；普通及-O雙向。'''
    import subprocess as sp, json
    wrapper = Path(tempfile.mkdtemp(prefix="nh-read-race-")) / "reader.py"
    wrapper.write_text('''import runpy,sys,json
cli=sys.argv.pop(1);tip=sys.argv.pop(1);replacement=sys.argv.pop(1)
ns=runpy.run_path(cli,run_name="_race_");g=ns["main"].__globals__;original=g["_nodehome_reader"];fired=[]
def factory(root,where,*a,**kw):
 read=original(root,where,*a,**kw)
 def race(p):
  if str(where)==tip and p=="tests/check" and not fired:
   from pathlib import Path
   fp=Path(root)/p;before=fp.read_bytes();fp.write_bytes(bytes.fromhex(replacement));out=read(p)
   fired.append({"before":before.hex(),"after":fp.read_bytes().hex(),"read":out.hex() if out is not None else None});return out
  return read(p)
 return race
g["_nodehome_reader"]=factory;rc=ns["main"]();print("RACE:"+json.dumps(fired),file=sys.stderr);raise SystemExit(rc or 0)
''')
    for optimized in (False, True):
        for staged in (False, True):
            for valid in (False, True):
                root = _nh_repo()
                _nh_file(root, "src/a.py")
                _nh_file(root, "tests/check", "x = 0\n")
                _nh_node(root, "Production", about=["src/a.py"], body="production context")
                home = _nh_node(root, "TestHome", about=["tests/check"], body="test context")
                _nh_commit(root, "baseline")
                base = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
                committed = "#!/usr/bin/env python3\nx = 2\n" if valid else "x = 2\n"
                _nh_file(root, "tests/check", committed)
                _nh_file(root, "src/a.py", "x = 2\n")
                home.write_text(home.read_text() + "\nWHY: synthetic race reproduction.\n")
                _nh_git(root, "add", "-A")
                if staged:
                    where, mode = _nh_git(root, "write-tree").stdout.strip(), ["--staged"]
                else:
                    _nh_commit(root, "mixed writeback")
                    where = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
                    mode = ["--diff", base + ".." + where]
                spec = ":tests/check" if staged else where + ":tests/check"
                check(f"版本競態/{optimized}/{staged}/{valid}:版本種子成立",
                      _nh_git(root, "show", spec).stdout == committed, spec)
                replacement = "x = 3\n" if valid else "#!/usr/bin/env python3\nx = 3\n"
                q = sp.run([sys.executable, *(["-O"] if optimized else []), str(wrapper), GRAPHCTL,
                            where, replacement.encode().hex(), "home", "check", *mode, "--repo", str(root)],
                           text=True, capture_output=True)
                events = [json.loads(line[5:]) for line in q.stderr.splitlines() if line.startswith("RACE:")]
                fired = events[0] if events else []
                check(f"版本競態/{optimized}/{staged}/{valid}:讀取前換檔確實執行",
                      len(fired) == 1 and fired[0]["before"] == committed.encode().hex()
                      and fired[0]["after"] == replacement.encode().hex(), q.stderr)
                check(f"版本競態/{optimized}/{staged}/{valid}:仍依版本拒收或放行",
                      q.returncode == (0 if valid else 1)
                      and (valid or ("Systems/TestHome" in q.stderr and "不是任何一支改動檔的家" in q.stderr)), q.stderr)


def t_nodehome_optional_test_group_failure():
    '''逐提交清單讀不到時不能把兩個提交的測試變更合成合法證據。'''
    import subprocess as sp
    root = _nh_repo()
    _nh_file(root, "src/a.py")
    _nh_file(root, "scripts/test_checks.py")
    _nh_node(root, "Production", about=["src/a.py"], body="production context")
    home = _nh_node(root, "TestHome", about=["scripts/test_checks.py"], body="test context")
    _nh_commit(root, "baseline")
    base = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    _nh_file(root, "scripts/test_checks.py", "x = 2\n")
    _nh_commit(root, "test only")
    middle = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    _nh_file(root, "src/a.py", "x = 2\n")
    home.write_text(home.read_text() + "\nWHY: split commit regression.\n")
    _nh_commit(root, "production and wrong home")
    tip = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    check("分組失敗:測試只在前一提交變更",
          set(_nh_git(root, "diff", "--name-only", base, middle).stdout.splitlines()) == {"scripts/test_checks.py"}
          and "scripts/test_checks.py" not in _nh_git(root, "diff", "--name-only", middle, tip).stdout.splitlines())
    wrapper = Path(tempfile.mkdtemp(prefix="nh-groups-fault-")) / "fault.py"
    wrapper.write_text('''import runpy,sys
cli=sys.argv.pop(1);ns=runpy.run_path(cli,run_name="_group_fault_");g=ns["main"].__globals__
def fault(*a,**kw):
 print("GROUP-FAULT:called",file=sys.stderr);return None
g["_nodehome_commit_groups"]=fault;raise SystemExit(ns["main"]() or 0)
''')
    for optimized in (False, True):
        q = sp.run([sys.executable, *(["-O"] if optimized else []), str(wrapper), GRAPHCTL,
                    "home", "check", "--diff", base + ".." + tip, "--repo", str(root)],text=True,capture_output=True)
        check(f"分組失敗/{optimized}:故障入口確實執行", "GROUP-FAULT:called" in q.stderr, q.stderr)
        check(f"分組失敗/{optimized}:不跨提交借測試",
              q.returncode == 1 and "Systems/TestHome" in q.stderr and "不是任何一支改動檔的家" in q.stderr, q.stderr)


def t_nodehome_optional_test_cache_is_bounded():
    """清單容器保留量不隨提交數成長；量生命週期，不把它冒稱RSS。"""
    import weakref, gc
    for commits in (4, 12):
        root = _nh_repo()
        _nh_file(root, "src/a.py", "x = 0\n")
        _nh_file(root, "scripts/test_checks.py", "x = 0\n")
        _nh_node(root, "Production", about=["src/a.py"], body="production context")
        home = _nh_node(root, "TestHome", about=["scripts/test_checks.py"], body="test context")
        _nh_commit(root, "baseline")
        base = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
        for i in range(1, commits + 1):
            _nh_file(root, "src/a.py", f"x = {i}\n")
            _nh_file(root, "scripts/test_checks.py", f"x = {i}\n")
            home.write_text(home.read_text() + f"\nWHY: cache lifetime case {i}.\n")
            _nh_commit(root, "mixed cache case")
        tip = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
        m = _load_lumos_module()
        groups = m._nodehome_commit_groups(root, base, tip)
        check(f"清單快取/{commits}:每提交皆有獨立測試與程式變更",
              groups is not None and len(groups) == commits
              and all({"src/a.py", "scripts/test_checks.py"} <= g["paths"] for g in groups))
        if groups is None:
            continue
        alive, peak, count = set(), [0], [0]
        class Pair:
            def __init__(self, value):
                self.value = value
                count[0] += 1
                ident = count[0]
                alive.add(ident)
                peak[0] = max(peak[0], len(alive))
                weakref.finalize(self, alive.discard, ident)
            def __iter__(self):
                return iter(self.value)
        original = m._nodehome_list
        def meter(*a, **kw):
            value = original(*a, **kw)
            return None if value is None else Pair(value)
        m._nodehome_list = meter
        cfg = m._nodehome_config(root, b"{}", from_snapshot=True)
        marked = m._nodehome_mark_note_content(root, groups, "docs/kg-knowledge", route_cfg=cfg)
        gc.collect()
        check(f"清單快取/{commits}:所有候選仍被辨識",
              all(g["route_tests"] == {"scripts/test_checks.py"} for g in marked))
        check(f"清單快取/{commits}:存活版本有界且返回釋放",
              peak[0] <= 3 and not alive, f"peak={peak[0]},alive={len(alive)},calls={count[0]}")
        check(f"清單快取/{commits}:線性相鄰版本只讀一次",
              count[0] == commits + 1, f"calls={count[0]},expected={commits + 1}")


def t_nodehome_optional_test_index_changed():
    """檢查期間暫存區已撤回的測試不能繼續當寫回證據;穩定索引及工作樹變更對照保持。"""
    import json
    for opt in (False, True):
        for mode in ("index-change", "stable", "worktree-only"):
            root = _nh_repo()
            _nh_file(root, "src/a.py", "x = 0\n")
            _nh_file(root, "tests/check.py", "x = 0\n")
            _nh_node(root, "Production", about=["src/a.py"], body="production context")
            home = _nh_node(root, "TestHome", about=["tests/check.py"], body="test context")
            _nh_commit(root, "baseline")
            _nh_file(root, "src/a.py", "x = 2\n")
            _nh_file(root, "tests/check.py", "x = 2\n")
            home.write_text(home.read_text() + "\nWHY: synthetic staged evidence case.\n")
            _nh_git(root, "add", ".")
            before = _nh_git(root, "diff", "--cached", "--name-only").stdout.splitlines()
            check(f"索引證據/{opt}/{mode}:現場三項一起staged",
                  {"src/a.py", "tests/check.py", "docs/kg-knowledge/Systems/TestHome.md"} <= set(before))
            shim = ("import runpy,sys,json,subprocess\nfrom pathlib import Path\n"
                    f"namespace=runpy.run_path({GRAPHCTL!r});g=namespace['main'].__globals__\n"
                    "original=g['_nodehome_route_tests'];fired=[]\n"
                    "def route(root,*args,**kwargs):\n"
                    "    if not fired:\n"
                    f"        mode={mode!r}\n"
                    "        if mode=='index-change':\n"
                    "            permissions,kind,oid,path=subprocess.check_output(['git','ls-tree','HEAD','tests/check.py'],cwd=root,text=True).split()\n"
                    "            subprocess.run(['git','update-index','--cacheinfo',permissions,oid,path],cwd=root,check=True)\n"
                    "        elif mode=='worktree-only':\n"
                    "            (Path(root)/'tests/check.py').write_text('x = 99\\n')\n"
                    "        paths=subprocess.check_output(['git','diff','--cached','--name-only'],cwd=root,text=True).splitlines()\n"
                    "        fired.append({'mode':mode,'test_staged':'tests/check.py' in paths})\n"
                    "    return original(root,*args,**kwargs)\n"
                    "g['_nodehome_route_tests']=route\n"
                    f"sys.argv=[{GRAPHCTL!r},'home','check','--staged','--repo',{str(root)!r}]\n"
                    "rc=namespace['main']();print('INDEX-EVIDENCE:'+json.dumps(fired),file=sys.stderr);sys.exit(rc or 0)\n")
            q = subprocess.run([sys.executable, *(["-O"] if opt else []), "-c", shim], text=True, capture_output=True)
            marker = next((line.split("INDEX-EVIDENCE:", 1)[1] for line in q.stderr.splitlines()
                           if line.startswith("INDEX-EVIDENCE:")), "[]")
            fired = json.loads(marker)
            check(f"索引證據/{opt}/{mode}:注入確實發生且暫存區現場符合模式",
                  len(fired) == 1 and fired[0] == {"mode": mode, "test_staged": mode != "index-change"}, q.stderr)
            correct = (q.returncode == 1 and "Systems/TestHome" in q.stderr
                       and "不是任何一支改動檔的家" in q.stderr) if mode == "index-change" else q.returncode == 0
            check(f"索引證據/{opt}/{mode}:只拒收已撤回的測試證據", correct, q.stdout + q.stderr)
            after = _nh_git(root, "diff", "--cached", "--name-only").stdout.splitlines()
            check(f"索引證據/{opt}/{mode}:檢查未改寫暫存區",
                  ("tests/check.py" in after) == (mode != "index-change"), str(after))


def t_nodehome_optional_test_index_aba():
    """索引讀取途中改動再還原，也只能採信捕獲的版本；普通/-O保留合法及非法路由。"""
    import json
    for opt in (False, True):
        for valid, inject in ((False, False), (False, True), (True, True)):
            root = _nh_repo()
            _nh_file(root, "src/a.py", "x = 0\n")
            _nh_file(root, "tests/check", "x = 0\n")
            _nh_node(root, "Production", about=["src/a.py"], body="production context")
            home = _nh_node(root, "TestHome", about=["tests/check"], body="test context")
            _nh_commit(root, "baseline")
            seed = "#!/usr/bin/env python3\nx = 2\n" if valid else "x = 2\n"
            _nh_file(root, "tests/check", seed)
            _nh_file(root, "src/a.py", "x = 2\n")
            home.write_text(home.read_text() + "\nWHY: synthetic staged ABA reproduction.\n")
            _nh_git(root, "add", ".")
            label = f"索引ABA/{opt}/{valid}/{inject}"
            check(label + ":原始索引種子成立", _nh_git(root, "show", ":tests/check").stdout == seed)
            transient = "x = 99\n" if valid else "#!/usr/bin/env python3\nx = 99\n"
            shim = ("import runpy,sys,json,subprocess\n"
                    f"ns=runpy.run_path({GRAPHCTL!r});g=ns['main'].__globals__;original=g['_nodehome_route_tests'];fired=[]\n"
                    "def route(root,*args,**kwargs):\n"
                    f"    if {inject!r} and not fired:\n"
                    "        before=subprocess.check_output(['git','ls-files','-s','-z'],cwd=root)\n"
                    "        entry=subprocess.check_output(['git','ls-files','-s','tests/check'],cwd=root,text=True).split()\n"
                    f"        oid=subprocess.check_output(['git','hash-object','-w','--stdin'],cwd=root,input={transient.encode()!r}).decode().strip()\n"
                    "        subprocess.run(['git','update-index','--cacheinfo',entry[0],oid,'tests/check'],cwd=root,check=True)\n"
                    "        changed=subprocess.check_output(['git','show',':tests/check'],cwd=root,text=True)\n"
                    "        try:result=original(root,*args,**kwargs)\n"
                    "        finally:subprocess.run(['git','update-index','--cacheinfo',entry[0],entry[1],'tests/check'],cwd=root,check=True)\n"
                    "        after=subprocess.check_output(['git','ls-files','-s','-z'],cwd=root)\n"
                    "        fired.append({'restored':before==after,'transient':changed,'borrowed':'tests/check' in result});return result\n"
                    "    return original(root,*args,**kwargs)\n"
                    "g['_nodehome_route_tests']=route\n"
                    f"sys.argv=[{GRAPHCTL!r},'home','check','--staged','--repo',{str(root)!r}]\n"
                    "rc=ns['main']();print('ABA:'+json.dumps(fired),file=sys.stderr);sys.exit(rc or 0)\n")
            q = subprocess.run([sys.executable, *(["-O"] if opt else []), "-c", shim], capture_output=True, text=True)
            marker = next((line[4:] for line in q.stderr.splitlines() if line.startswith("ABA:")), "[]")
            events = json.loads(marker)
            check(label + ":真實索引注入及還原成立",
                  len(events) == (1 if inject else 0) and (not inject or
                  (events[0]["restored"] is True and events[0]["transient"] == transient)), q.stderr)
            check(label + ":只借原始版本的測試證據", not inject or
                  (len(events) == 1 and events[0]["borrowed"] is valid), q.stderr)
            check(label + ":只依原始版本判斷",
                  q.returncode == (0 if valid else 1) and (valid or ("Systems/TestHome" in q.stderr and "不是任何一支改動檔的家" in q.stderr)), q.stdout + q.stderr)
            check(label + ":檢查後索引內容不變", _nh_git(root, "show", ":tests/check").stdout == seed)


def t_nodehome_optional_test_tree_capture_failure():
    """捕獲索引樹失敗時，不借額外測試；正式程式自己的寫回退路保持。"""
    import json
    for opt in (False, True):
        for test_home_writeback in (False, True):
            root = _nh_repo()
            _nh_file(root, "src/a.py", "x = 0\n")
            _nh_file(root, "tests/check.py", "x = 0\n")
            production = _nh_node(root, "Production", about=["src/a.py"], body="production context")
            home = _nh_node(root, "TestHome", about=["tests/check.py"], body="test context")
            _nh_commit(root, "baseline")
            _nh_file(root, "src/a.py", "x = 2\n")
            _nh_file(root, "tests/check.py", "x = 2\n")
            target = home if test_home_writeback else production
            target.write_text(target.read_text() + "\nWHY: synthetic snapshot failure control.\n")
            _nh_git(root, "add", ".")
            label = f"索引捕獲失敗/{opt}/{test_home_writeback}"
            check(label + ":合法測試確實在索引", _nh_git(root, "show", ":tests/check.py").stdout == "x = 2\n")
            shim = ("import runpy,sys,json\n"
                    f"ns=runpy.run_path({GRAPHCTL!r});g=ns['main'].__globals__;original=g['_nodehome_git'];fired=[]\n"
                    "def git(root,*args,**kwargs):\n"
                    "    if 'write-tree' in args:fired.append(['write-tree']);return None\n"
                    "    return original(root,*args,**kwargs)\n"
                    "g['_nodehome_git']=git\n"
                    f"sys.argv=[{GRAPHCTL!r},'home','check','--staged','--repo',{str(root)!r}]\n"
                    "rc=ns['main']();print('CAPTURE:'+json.dumps(fired),file=sys.stderr);sys.exit(rc or 0)\n")
            q = subprocess.run([sys.executable, *(["-O"] if opt else []), "-c", shim], capture_output=True, text=True)
            marker = next((line[8:] for line in q.stderr.splitlines() if line.startswith("CAPTURE:")), "[]")
            check(label + ":捕獲失敗確實注入", json.loads(marker) == [["write-tree"]], q.stderr)
            expected = (q.returncode == 1 and "Systems/TestHome" in q.stderr and "不是任何一支改動檔的家" in q.stderr) if test_home_writeback else q.returncode == 0
            check(label + ":只撤回額外測試、不改正式程式退路", expected, q.stdout + q.stderr)
            check(label + ":索引內容不變", _nh_git(root, "show", ":tests/check.py").stdout == "x = 2\n")


def t_nodehome_optional_test_captured_owner_isolation():
    """另一篇真的測試家不能替途中偽造的本篇about_code背書。"""
    original = _nh_node
    added = []

    def node(root, name, *args, **kwargs):
        if name == "TestHome" and kwargs.get("about") == []:
            original(root, "OtherHome", about=["tests/check.py"], body="actual other owner unchanged")
            added.append(root)
        return original(root, name, *args, **kwargs)

    namespace = globals()
    namespace["_nh_node"] = node
    try:
        t_nodehome_optional_test_input_snapshots()
    finally:
        namespace["_nh_node"] = original
    check("另一個測試家:普通/-O宣告案例各確實新增", len(added) == 2, str(added))
    for root in added:
        old = _nh_git(root, "show", "HEAD:docs/kg-knowledge/Systems/OtherHome.md")
        staged = _nh_git(root, "show", ":docs/kg-knowledge/Systems/OtherHome.md")
        check("另一個測試家:起點與索引合法宣告保持原樣",
              old.returncode == staged.returncode == 0 and old.stdout == staged.stdout
              and "tests/check.py" in staged.stdout, old.stdout + staged.stdout)


def t_nodehome_optional_test_input_snapshots():
    """額外測試證據的設定、歸屬與檔案模式皆不能借用途中改動又還原的索引。"""
    import json
    for opt in (False, True):
        for mode in ("config", "declaration", "file-mode"):
            cfg = {"node_home": {"mode": "on", "ignore": ["tests/check.py"]}} if mode == "config" else None
            root = _nh_repo(cfg)
            _nh_file(root, "src/a.py", "x = 0\n")
            test = _nh_file(root, "tests/check.py", "x = 0\n")
            if mode == "file-mode":
                test.unlink(); test.symlink_to("../src/a.py")
            _nh_node(root, "Production", about=["src/a.py"], body="production context")
            home = _nh_node(root, "TestHome", about=[] if mode == "declaration" else ["tests/check.py"], body="test context")
            _nh_commit(root, "baseline")
            _nh_file(root, "src/a.py", "x = 2\n")
            if mode == "file-mode":
                test.unlink(); test.symlink_to("../src/a.py.changed")
            else:
                _nh_file(root, "tests/check.py", "x = 2\n")
            home.write_text(home.read_text() + "\nWHY: synthetic captured input case.\n")
            _nh_git(root, "add", ".")
            target = ".lumos/config.json" if mode == "config" else "docs/kg-knowledge/Systems/TestHome.md"
            if mode == "config":
                replacement = '{"node_home":{"mode":"on","ignore":[]}}'
                (root / target).write_text(replacement)   # 迫使既有 reader 走索引而非相同工作樹捷徑
            elif mode == "declaration":
                replacement = home.read_text().replace("about_code: []", "about_code:\n  - tests/check.py")
                home.write_text(replacement)
            else:
                replacement = ""
            label = f"索引輸入快照/{opt}/{mode}"
            staged = _nh_git(root, "diff", "--cached", "--name-only").stdout.splitlines()
            check(label + ":程式與測試及家一起staged", {"src/a.py", "tests/check.py", "docs/kg-knowledge/Systems/TestHome.md"} <= set(staged))
            shim = ("import runpy,sys,json,subprocess\n"
                    f"ns=runpy.run_path({GRAPHCTL!r});g=ns['main'].__globals__;fired=[];counts=[];mode={mode!r};target={target!r};replacement={replacement.encode()!r}\n"
                    "def mutate(root,read):\n"
                    "    before=subprocess.check_output(['git','ls-files','-s','-z'],cwd=root)\n"
                    "    path='tests/check.py' if mode=='file-mode' else target\n"
                    "    entry=subprocess.check_output(['git','ls-files','-s',path],cwd=root,text=True).split()\n"
                    "    oid=entry[1] if mode=='file-mode' else subprocess.check_output(['git','hash-object','-w','--stdin'],cwd=root,input=replacement).decode().strip()\n"
                    "    permissions='100644' if mode=='file-mode' else entry[0]\n"
                    "    subprocess.run(['git','update-index','--cacheinfo',permissions,oid,path],cwd=root,check=True)\n"
                    "    try:out=read()\n"
                    "    finally:subprocess.run(['git','update-index','--cacheinfo',entry[0],entry[1],path],cwd=root,check=True)\n"
                    "    after=subprocess.check_output(['git','ls-files','-s','-z'],cwd=root)\n"
                    "    seen=(out[0].get(path)=='100644') if mode=='file-mode' else out==replacement\n"
                    "    fired.append({'restored':before==after,'seen_transient':seen});return out\n"
                    "original_reader=g['_nodehome_reader'];original_list=g['_nodehome_list']\n"
                    "def factory(root,where,*a,**kw):\n"
                    "    read=original_reader(root,where,*a,**kw)\n"
                    "    def wrapped(p):\n"
                    "        if mode!='file-mode' and where=='index' and p==target and not fired:return mutate(root,lambda:read(p))\n"
                    "        return read(p)\n"
                    "    return wrapped\n"
                    "def listing(root,where,*a,**kw):\n"
                    "    if where=='index':counts.append(where)\n"
                    "    if mode=='file-mode' and where=='index' and len(counts)==2 and not fired:return mutate(root,lambda:original_list(root,where,*a,**kw))\n"
                    "    return original_list(root,where,*a,**kw)\n"
                    "g['_nodehome_reader']=factory;g['_nodehome_list']=listing\n"
                    f"sys.argv=[{GRAPHCTL!r},'home','check','--staged','--repo',{str(root)!r}]\n"
                    "rc=ns['main']();print('SNAPSHOT:'+json.dumps(fired),file=sys.stderr);sys.exit(rc or 0)\n")
            q = subprocess.run([sys.executable, *(["-O"] if opt else []), "-c", shim], capture_output=True, text=True)
            marker = next((line[9:] for line in q.stderr.splitlines() if line.startswith("SNAPSHOT:")), "[]")
            check(label + ":真實索引輸入已變動並還原", json.loads(marker) == [{"restored": True, "seen_transient": True}], q.stderr)
            check(label + ":不採信暫時輸入而誤放路由",
                  q.returncode == 1 and "Systems/TestHome" in q.stderr and "不是任何一支改動檔的家" in q.stderr, q.stdout + q.stderr)


def t_nodehome_optional_test_fixed_change_set():
    """捕獲樹後短暫出現的測試變動不能借為寫回證據；真正測試變動仍可用。"""
    import json
    for opt in (False, True):
        for changed in (False, True):
            root = _nh_repo()
            _nh_file(root, "src/a.py", "x = 0\n")
            _nh_file(root, "tests/check.py", "x = 0\n")
            _nh_node(root, "Production", about=["src/a.py"], body="production context")
            home = _nh_node(root, "TestHome", about=["tests/check.py"], body="test context")
            _nh_commit(root, "baseline")
            _nh_file(root, "src/a.py", "x = 2\n")
            if changed:
                _nh_file(root, "tests/check.py", "x = 2\n")
            home.write_text(home.read_text() + "\nWHY: fixed change-set control.\n")
            _nh_git(root, "add", ".")
            label = f"固定變更集合/{opt}/{changed}"
            seed = "x = 2\n" if changed else "x = 0\n"
            check(label + ":原始測試變動符合模式",
                  ("tests/check.py" in _nh_git(root, "diff", "--cached", "--name-only").stdout.splitlines()) == changed)
            shim = ("import runpy,sys,json,subprocess\n"
                    f"ns=runpy.run_path({GRAPHCTL!r});g=ns['main'].__globals__;original=g['_nodehome_changes'];fired=[]\n"
                    "def changes(root,base,tip):\n"
                    "    if tip=='index' and not fired:\n"
                    "        before=subprocess.check_output(['git','ls-files','-s','-z'],cwd=root)\n"
                    "        entry=subprocess.check_output(['git','ls-files','-s','tests/check.py'],cwd=root,text=True).split()\n"
                    "        oid=subprocess.check_output(['git','hash-object','-w','--stdin'],cwd=root,input=b'x = 99\\n').decode().strip()\n"
                    "        subprocess.run(['git','update-index','--cacheinfo',entry[0],oid,'tests/check.py'],cwd=root,check=True)\n"
                    "        try:result=original(root,base,tip)\n"
                    "        finally:subprocess.run(['git','update-index','--cacheinfo',entry[0],entry[1],'tests/check.py'],cwd=root,check=True)\n"
                    "        after=subprocess.check_output(['git','ls-files','-s','-z'],cwd=root)\n"
                    "        fired.append({'restored':before==after,'transient_listed':any('tests/check.py' in (old,new) for _,old,new in result)});return result\n"
                    "    return original(root,base,tip)\n"
                    "g['_nodehome_changes']=changes\n"
                    f"sys.argv=[{GRAPHCTL!r},'home','check','--staged','--repo',{str(root)!r}]\n"
                    "rc=ns['main']();print('FIXED-CHANGES:'+json.dumps(fired),file=sys.stderr);sys.exit(rc or 0)\n")
            q = subprocess.run([sys.executable, *(["-O"] if opt else []), "-c", shim], capture_output=True, text=True)
            marker = next((line[len("FIXED-CHANGES:"):] for line in q.stderr.splitlines()
                           if line.startswith("FIXED-CHANGES:")), "[]")
            check(label + ":真實變動已注入且還原",
                  json.loads(marker) == [{"restored": True, "transient_listed": True}], q.stderr)
            check(label + ":只借捕獲樹的真實變動",
                  q.returncode == (0 if changed else 1) and (changed or "Systems/TestHome" in q.stderr), q.stdout + q.stderr)
            check(label + ":測試索引未被改寫", _nh_git(root, "show", ":tests/check.py").stdout == seed)


def t_nodehome_optional_test_each_source_config():
    """刪除的測試按起點自己的設定分類，不用終點設定把兩份非法來源拼成合法。"""
    import json
    for opt in (False, True):
        for old_ignored, new_ignored in ((True, False), (False, True), (True, True)):
            root = _nh_repo({"node_home": {"mode": "on", "ignore": ["tests/check.py"] if old_ignored else []}})
            _nh_file(root, "src/a.py", "x = 0\n")
            test = _nh_file(root, "tests/check.py", "x = 0\n")
            _nh_node(root, "Production", about=["src/a.py"], body="production context")
            home = _nh_node(root, "TestHome", about=["tests/check.py"], body="test context")
            _nh_commit(root, "baseline")
            _nh_file(root, "src/a.py", "x = 2\n")
            test.unlink()
            (root / ".lumos/config.json").write_text(json.dumps({"node_home": {"mode": "on", "ignore": ["tests/check.py"] if new_ignored else []}}))
            home.write_text(home.read_text() + "\nWHY: independent source config control.\n")
            _nh_git(root, "add", ".")
            label = f"各版設定/{opt}/{old_ignored}/{new_ignored}"
            check(label + ":刪除現場成立", "D\ttests/check.py" in _nh_git(root, "diff", "--cached", "--name-status").stdout)
            check(label + ":起終設定確實不同或同為忽略",
                  json.loads(_nh_git(root, "show", "HEAD:.lumos/config.json").stdout)["node_home"]["ignore"] == (["tests/check.py"] if old_ignored else [])
                  and json.loads(_nh_git(root, "show", ":.lumos/config.json").stdout)["node_home"]["ignore"] == (["tests/check.py"] if new_ignored else []))
            q = subprocess.run([sys.executable, *(["-O"] if opt else []), GRAPHCTL,
                                "home", "check", "--staged", "--repo", str(root)], capture_output=True, text=True)
            check(label + ":各版各自合法後才聯集",
                  q.returncode == (1 if old_ignored else 0) and (not old_ignored or "Systems/TestHome" in q.stderr), q.stdout + q.stderr)


def t_nodehome_optional_test_declaration_read_limits():
    """補助路由的筆記重讀有單筆、整批與共用截止；超限只撤回新宣告證據。"""
    import json
    for opt in (False, True):
        for mode in ("normal", "single", "total", "deadline"):
            root = _nh_repo()
            _nh_file(root, "src/a.py", "x = 0\n")
            _nh_file(root, "tests/check.py", "x = 0\n")
            _nh_node(root, "Production", about=["src/a.py"], body="production context")
            homes = [_nh_node(root, "TestHome", about=[], body="test context")]
            if mode == "total":
                homes.extend(_nh_node(root, f"Other{i}", about=[], body="test context") for i in range(44))
            _nh_commit(root, "baseline")
            _nh_file(root, "src/a.py", "x = 2\n")
            _nh_file(root, "tests/check.py", "x = 2\n")
            pad = "x" * (300 * 1024 if mode == "single" else 200 * 1024 if mode == "total" else 0)
            for home in homes:
                home.write_text(home.read_text().replace("about_code: []", "about_code:\n  - tests/check.py")
                                + "\nWHY: captured declaration limit control.\n" + pad)
            _nh_git(root, "add", ".")
            label = f"宣告讀取上限/{opt}/{mode}"
            check(label + ":新增宣告確實入索引",
                  "  - tests/check.py" in _nh_git(root, "show", ":docs/kg-knowledge/Systems/TestHome.md").stdout)
            shim = ("import runpy,sys,json,time\n"
                    f"ns=runpy.run_path({GRAPHCTL!r});g=ns['main'].__globals__;original=g['_nodehome_cat_blobs_capped'];events=[]\n"
                    "def capped(root,specs,max_bytes,timeout=60,max_total_bytes=None,deadline=None):\n"
                    "    relevant=any(s.endswith('/Systems/TestHome.md') for s in specs)\n"
                    "    if not relevant:return original(root,specs,max_bytes,timeout=timeout,max_total_bytes=max_total_bytes,deadline=deadline)\n"
                    "    old_sizes=g['_nodehome_cat_sizes'];old_clock=time.monotonic;shift=[0];fired=[]\n"
                    "    def sizes(*args,**kwargs):\n"
                    "        out=old_sizes(*args,**kwargs)\n"
                    f"        if {mode!r}=='deadline':shift[0]=10;fired.append(True)\n"
                    "        return out\n"
                    "    remaining=None if deadline is None else deadline-old_clock()\n"
                    "    try:\n"
                    "        g['_nodehome_cat_sizes']=sizes;time.monotonic=lambda:old_clock()+shift[0]\n"
                    "        out=original(root,specs,max_bytes,timeout=timeout,max_total_bytes=max_total_bytes,deadline=deadline)\n"
                    "    finally:g['_nodehome_cat_sizes']=old_sizes;time.monotonic=old_clock\n"
                    "    events.append({'per_file':max_bytes,'total':max_total_bytes,'remaining':remaining,'expired':bool(fired),'read_count':0 if out is None else sum(x is not None for x in out)});return out\n"
                    "g['_nodehome_cat_blobs_capped']=capped\n"
                    f"sys.argv=[{GRAPHCTL!r},'home','check','--staged','--repo',{str(root)!r}]\n"
                    "rc=ns['main']();print('ROUTE-LIMITS:'+json.dumps(events),file=sys.stderr);sys.exit(rc or 0)\n")
            q = subprocess.run([sys.executable, *(["-O"] if opt else []), "-c", shim], capture_output=True, text=True)
            marker = next((line[len("ROUTE-LIMITS:"):] for line in q.stderr.splitlines()
                           if line.startswith("ROUTE-LIMITS:")), "[]")
            events = json.loads(marker)
            check(label + ":批次上限及共用截止實際接上",
                  len(events) == 1 and 0 < events[0]["per_file"] <= 256 * 1024
                  and 0 < (events[0]["total"] or 0) <= 8 * 1024 * 1024
                  and 0 < (events[0]["remaining"] or 0) <= 5, q.stderr)
            check(label + ":截止或大小上限確實生效", len(events) == 1 and
                  ((mode == "deadline" and events[0]["expired"] and events[0]["read_count"] == 0)
                   or (mode == "single" and events[0]["read_count"] == 0)
                   or (mode == "total" and 0 < events[0]["read_count"] < len(homes))
                   or (mode == "normal" and events[0]["read_count"] == 1)), q.stderr)
            check(label + ":只借完整可信的宣告證據",
                  q.returncode == (0 if mode == "normal" else 1) and (mode == "normal" or "不是任何一支改動檔的家" in q.stderr), q.stdout + q.stderr)


def t_nodehome_test_tag_only_edit_is_not_write_back():
    """[只換測試綁定不算寫說明 S1][S3] 同一個提交改了程式、另一篇只換測試綁定(新出現的名稱指得到真測試)→ 不算寫說明,
    寫回落點與「有寫回時改動檔要有家」都不擋。
    出身:rtb 2026-10-03 改測試名後,另一篇筆記只把 [test:] 換成新名就被擋,測試檔當不了家、沒有合法出口(rtb 第三輪提案 D2)。
    翻紅釘:內容比對不拿掉綁定 → ①②③⑨紅;新名稱不核對真測試 → ④⑥紅;test-gone 不核對上一版綁過 → ⑤紅。"""
    print("t_nodehome_test_tag_only_edit_is_not_write_back")
    root = _nh_tag_repo()
    _nh_node(root, "B", about=["src/b.py"], summary="KEY:b 的規則 [test:test_old] [test:test_keep]",
             body="實作在 `src/b.py`。\n- [S1] 當 b 收到空值時應回 0 [test:test_old]\n- [S2] 另一條 [test:test_drop]")
    _nh_commit(root, "init")

    def edit_b(summary, body):
        _nh_file(root, "src/a.py", "x = 2\n")
        _nh_node(root, "B", about=["src/b.py"], summary=summary, body=body)
        _nh_git(root, "add", "-A")
        return _nh_check(root)

    def reset():
        _nh_git(root, "reset", "-q")
        _nh_git(root, "checkout", "-q", "HEAD", "--", ".")
        _nh_git(root, "clean", "-fdq")

    rc, out = edit_b("KEY:b 的規則 [test:test_new] [test:test_keep]",
                     "實作在 `src/b.py`。\n- [S1] 當 b 收到空值時應回 0 [test:test_new]\n- [S2] 另一條 [test:test_drop]")
    check("①B 只把 [test:test_old] 換成真測試 test_new(摘要與正文)→ rc0", rc == 0, out[-800:])
    reset()
    rc, out = edit_b("KEY:b 的規則 [test:test_old] [test:test_keep] [test:test_more, test_more2]",
                     "實作在 `src/b.py`。\n- [S1] 當 b 收到空值時應回 0 [test:test_old] [ Test ：test_y ]\n- [S2] 另一條")
    check("②多加綁定(逗號清單、大寫鍵與全形冒號)、刪掉一個綁定 → rc0", rc == 0, out[-800:])
    reset()
    rc, out = edit_b("KEY:b 的規則 [test:test_old] [test:test_keep]",
                     "實作在 `src/b.py`。\n- [S1] 當 b 收到空值時應回 0 [test:test_old]\n- [S2] 另一條 [test-gone:test_drop@1a2b3c4]")
    check("③上一版綁著的 [test:x] 改成 [test-gone:x@提交] → rc0", rc == 0, out[-800:])
    reset()
    for val in ("a now retries three times then logs", "test_not_there", "`a long english test name`"):
        rc, out = edit_b("KEY:b 的規則 [test:test_old] [test:test_keep]",
                         f"實作在 `src/b.py`。\n- [S1] 當 b 收到空值時應回 0 [test:test_old] [test:{val}]\n- [S2] 另一條 [test:test_drop]")
        check(f"④新加的綁定指不到真測試({val})→ rc1、點名 B", rc == 1 and "Systems/B" in out, out[-800:])
        reset()
    rc, out = edit_b("KEY:b 的規則 [test:test_old] [test:test_keep]",
                     "實作在 `src/b.py`。\n- [S1] 當 b 收到空值時應回 0 [test:test_old] [test-gone:a now retries three times]\n- [S2] 另一條 [test:test_drop]")
    check("⑤新寫的 [test-gone:] 不是上一版綁過的名稱(一句英文)→ rc1", rc == 1 and "Systems/B" in out, out[-800:])
    reset()
    # 代碼審 r3:判定只比最後一段,「說明.真測試名」會被判存在;新名稱只收識別字形狀
    for val in ("From now on the retry count is three.test_new", "NoSuchClass.test_new", "Cls::test_new", "Cls#test_new"):
        rc, out = edit_b("KEY:b 的規則 [test:test_old] [test:test_keep]",
                         f"實作在 `src/b.py`。\n- [S1] 當 b 收到空值時應回 0 [test:test_old] [test:{val}]\n- [S2] 另一條 [test:test_drop]")
        check(f"⑤b 新名稱不是識別字形狀({val})→ rc1", rc == 1 and "Systems/B" in out, out[-800:])
        reset()
    # 代碼審 r3:test-gone 的 @ 後面要是提交編號,不是就整個標記算內容
    for val in ("test_drop@1a2b3c4 now every order needs manager approval", "test_drop@zzzzzzz"):
        rc, out = edit_b("KEY:b 的規則 [test:test_old] [test:test_keep]",
                         f"實作在 `src/b.py`。\n- [S1] 當 b 收到空值時應回 0 [test:test_old]\n- [S2] 另一條 [test-gone:{val}]")
        check(f"⑤c test-gone 的 @ 後面不是提交編號({val[:24]})→ rc1", rc == 1 and "Systems/B" in out, out[-800:])
        reset()
    for val in ("Every-order-now-needs-manager-approval:test_drop@1a2b3c4", "python:test_drop@1a2b3c4"):
        rc, out = edit_b("KEY:b 的規則 [test:test_old] [test:test_keep]",
                         f"實作在 `src/b.py`。\n- [S1] 當 b 收到空值時應回 0 [test:test_old]\n- [S2] 另一條 [test-gone:{val}]")
        check(f"⑤d test-gone 的名稱跟上一版綁的不是整串一致(前綴 {val.split(':')[0][:20]})→ rc1(前綴不核對就能夾帶說明)",
              rc == 1 and "Systems/B" in out, out[-800:])
        reset()
    for val in ("test_drop@1A2B3C4", "test_new@1a2b3c4"):
        key = "test-gone" if "drop" in val else "test"
        rc, out = edit_b("KEY:b 的規則 [test:test_old] [test:test_keep]",
                         f"實作在 `src/b.py`。\n- [S1] 當 b 收到空值時應回 0 [test:test_old]\n- [S2] 另一條 [{key}:{val}]")
        check(f"⑤e @ 規則({key}:{val})→ rc1(只認小寫十六進位、一般綁定不帶 @)", rc == 1 and "Systems/B" in out, out[-800:])
        reset()
    rc, out = edit_b("KEY:b 的規則 [test:test_new] [test:test_keep]",
                     "實作在 `src/b.py`。\n- [S1] 當 b 收到空值時應回 1 [test:test_new]\n- [S2] 另一條 [test:test_drop]")
    check("⑥換綁定同時改了一個散文字 → rc1、點名 B", rc == 1 and "Systems/B" in out, out[-800:])
    reset()
    rc, out = edit_b("KEY:b 的規則 [test:test_old] [test:test_keep]",
                     "實作在 `src/b.py`。\n- [S1] 當 b 收到空值時應回 0 [test:a 的新行為是回傳二]\n- [S2] 另一條 [test:test_drop]")
    check("⑦綁定的值是中文(藏說明)→ rc1", rc == 1 and "Systems/B" in out, out[-800:])
    reset()
    rc, out = edit_b("KEY:b 的規則 [test:test_old] [test:test_keep]",
                     "實作在 `src/b.py`。\n- [S1] 當 b 收到空值時應回 0 [test:test_old] [test:]\n- [S2] 另一條 [test:test_drop]")
    check("⑧空的綁定標記不算綁定 → rc1", rc == 1 and "Systems/B" in out, out[-800:])
    reset()
    # rtb 原情境:同一個提交把測試改名、B 換成新名(新名在這次提交的測試檔裡)
    _nh_file(root, "tests/test_b.py", (root / "tests" / "test_b.py").read_text(encoding="utf-8").replace("def test_old(", "def test_renamed("))
    rc, out = edit_b("KEY:b 的規則 [test:test_renamed] [test:test_keep]",
                     "實作在 `src/b.py`。\n- [S1] 當 b 收到空值時應回 0 [test:test_renamed]\n- [S2] 另一條 [test:test_drop]")
    check("⑨同一個提交測試改名、B 換成新名 → rc0", rc == 0, out[-800:])
    reset()
    # [S3] 改到一支原本就沒家的舊檔:B 只換綁定 → 只提醒沒家,不報「有寫回時每支改動檔都要有家」
    _nh_file(root, "ui/old.py", "y = 1\n")
    _nh_commit(root, "舊的沒家檔")
    _nh_file(root, "ui/old.py", "y = 2\n")
    rc, out = edit_b("KEY:b 的規則 [test:test_new] [test:test_keep]",
                     "實作在 `src/b.py`。\n- [S1] 當 b 收到空值時應回 0 [test:test_new]\n- [S2] 另一條 [test:test_drop]")
    check("⑩改到沒家舊檔+B 只換綁定 → rc0(只提醒)", rc == 0 and "ui/old.py" in out, out[-800:])
    reset()
    _nh_node(root, "B", about=["src/b.py"], summary="KEY:b 的規則 [test:test_old] [test:test_keep]",
             body="實作在 `src/b.py`,綁定寫成 `[test:test_old]`。\n- [S1] 當 b 收到空值時應回 0 [test:test_old]\n- [S2] 另一條 [test:test_drop]")
    _nh_commit(root, "加一行舉例")
    _nh_file(root, "ui/old.py", "y = 1\n")
    _nh_commit(root, "舊檔還原")
    rc, out = edit_b("KEY:b 的規則 [test:test_old] [test:test_keep]",
                     "實作在 `src/b.py`,綁定寫成 `[test:test_new]`。\n- [S1] 當 b 收到空值時應回 0 [test:test_old]\n- [S2] 另一條 [test:test_drop]")
    check("⑪改的是行內程式碼裡舉例的標記 → rc1", rc == 1 and "Systems/B" in out, out[-800:])


def t_nodehome_test_tag_strip_edges():
    """[只換測試綁定不算寫說明 S4] 拿掉綁定的極端寫法:逐行、跟 slot_parse 同一套邊界判法(設計審 r1 三席);
    空白不壓平,只照 _slot_strip_keys 的規則拿掉標記旁的空白(代碼審 r2 邊界席、正確性席)。
    翻紅釘:整段跨行掃 → ①②紅;不數方括號層數 → ④紅;不收「只剩清單符號」的行 → ⑤紅;整行壓空白 → ⑬⑭紅。"""
    print("t_nodehome_test_tag_strip_edges")
    root = _nh_tag_repo()
    base_body = ("實作在 `src/b.py`。\n先前提過 ` 這個字元\n舉例寫 `[test:test_ex]` 的格式\n"
                 "```\n[test:test_fence]\n\n\nx = 1\n```\n- 條款 [不選:放寬 [test:test_in_] 的豁免]\n- [test:test_line]\n"
                 "- [S1] 參數化 [test:test_x[case-1]]\n    縮排的程式碼 a = 1\n- 第一層\n  - 第二層")
    _nh_node(root, "B", about=["src/b.py"], body=base_body)
    _nh_commit(root, "init")

    def try_body(body):
        _nh_file(root, "src/a.py", "x = 2\n")
        _nh_node(root, "B", about=["src/b.py"], body=body)
        _nh_git(root, "add", "-A")
        rc, out = _nh_check(root)
        _nh_git(root, "reset", "-q")
        _nh_git(root, "checkout", "-q", "HEAD", "--", ".")
        return rc, out

    rc, out = try_body(base_body + "\n[test:This module now retries\nthree times before failing\nand logs each attempt]")
    check("①跨三行的假標記 → rc1", rc == 1 and "Systems/B" in out, out[-600:])
    rc, out = try_body(base_body.replace("`[test:test_ex]`", "`[test:test_ex2]`"))
    check("②前一行落單反引號、下一行行內程式碼裡的舉例被改 → rc1", rc == 1 and "Systems/B" in out, out[-600:])
    rc, out = try_body(base_body.replace("[test:test_fence]", "[test:test_fence2]"))
    check("③程式碼圍欄裡的標記被改 → rc1", rc == 1 and "Systems/B" in out, out[-600:])
    rc, out = try_body(base_body.replace("[test:test_in_]", "[test:test_in2]"))
    check("④寫在別的欄位值裡的標記被改 → rc1", rc == 1 and "Systems/B" in out, out[-600:])
    rc, out = try_body(base_body.replace("\n- [test:test_line]", "") + "\n* [test:test_more]\n1. [test:test_more2] [test:test_more3]")
    check("⑤單獨成行的綁定(清單符號加標記)刪一行、加兩行 → rc0", rc == 0, out[-600:])
    rc, out = try_body(base_body.replace("test_x[case-1]", "test_x[case-2]"))
    check("⑥pytest 參數化名稱(方括號,核對不了真測試)換名 → rc1", rc == 1 and "Systems/B" in out, out[-600:])
    rc, out = try_body(base_body + " [test:   ]")
    check("⑦只有空白的值 → rc1", rc == 1 and "Systems/B" in out, out[-600:])
    rc, out = try_body(base_body + " [test:`中文的測試說明`]")
    check("⑧反引號裡是中文 → rc1", rc == 1 and "Systems/B" in out, out[-600:])
    rc, out = try_body(base_body + " [test:" + "a" * 201 + "]")
    check("⑨值超過 200 字 → rc1", rc == 1 and "Systems/B" in out, out[-600:])
    rc, out = try_body(base_body + "\n說明 [test:test_unclosed 這裡沒收尾")
    check("⑩方括號沒收尾的假標記 → rc1", rc == 1 and "Systems/B" in out, out[-600:])
    for label, new in (("行首", base_body.replace("先前提過", "[test:test_head] 先前提過")),
                       ("前面是全形空白", base_body.replace("的格式", "的格式\u3000[test:test_fw]")),
                       ("前面是 tab", base_body.replace("的格式", "的格式\t[test:test_fw]")),
                       ("在縮排後面", base_body.replace("    縮排的程式碼", "    [test:test_more] 縮排的程式碼")),
                       ("後面緊接句號", base_body.replace("實作在 `src/b.py`。", "實作在 `src/b.py` [test:test_more]。")),
                       ("後面緊接全形逗號", base_body.replace("- 第一層", "- 第一 [test:test_more],層").replace("- 第一 [test:test_more],層", "- 第一 [test:test_more]，層"))):
        if label == "後面緊接全形逗號":
            _nh_node(root, "B", about=["src/b.py"], body=base_body.replace("- 第一層", "- 第一，層"))
            _nh_commit(root, "改一個標點")
        rc, out = try_body(new)
        check(f"⑫標記{label} → rc0", rc == 0, out[-600:])
        if label == "後面緊接全形逗號":
            _nh_node(root, "B", about=["src/b.py"], body=base_body)
            _nh_commit(root, "還原標點")
    rc, out = try_body(base_body.replace("先前提過", "先前 [test:test_head]提過"))
    check("⑫b 標記插在兩個字中間(前有空白、後緊接字)→ rc1(不吞原本沒有的空白)", rc == 1 and "Systems/B" in out, out[-600:])
    rc, out = try_body(base_body.replace("- 第一層", "- [ ] [test:test_more]\n- 第一層"))
    _nh_node(root, "B", about=["src/b.py"], body=base_body.replace("- 第一層", "- [ ] [test:test_more]\n- 第一層"))
    _nh_commit(root, "加一個核取方塊")
    rc, out = try_body(base_body.replace("- 第一層", "- [x] [test:test_more]\n- 第一層"))
    check("⑫c 核取方塊只剩綁定、從未勾改成勾 → rc1(勾選狀態算內容)", rc == 1 and "Systems/B" in out, out[-600:])
    _nh_node(root, "B", about=["src/b.py"], body=base_body)
    _nh_commit(root, "拿掉核取方塊")
    rc, out = try_body(base_body.replace("    縮排的程式碼 a = 1", "        縮排的程式碼 a = 1"))
    check("⑬只改縮排(縮排程式碼)→ rc1(空白不壓平)", rc == 1 and "Systems/B" in out, out[-600:])
    rc, out = try_body(base_body.replace("\n\n\nx = 1", "\n\nx = 1"))
    check("⑭圍欄裡少一個空行 → rc1(圍欄裡原樣)", rc == 1 and "Systems/B" in out, out[-600:])
    rc, out = try_body(base_body.replace("\n", "\r\n"))
    check("⑮整篇換成 CRLF → rc0(行尾空白跟 sig 一樣去掉,不新增誤擋)", rc == 0, out[-600:])
    base2 = base_body + "\n\n- [test:test_between]\n\n結尾一行"
    _nh_node(root, "B", about=["src/b.py"], body=base2)
    _nh_commit(root, "空行夾住的標記行")
    rc, out = try_body(base_body + "\n\n結尾一行")
    check("⑪空行夾住的單獨標記行整行刪掉 → rc0(只差空行)", rc == 0, out[-600:])


def _slot_parse_reference(rest, m):
    """slot_parse 抽成共用掃描之前的實作原樣(2026-10-05,只換測試綁定不算寫說明_計劃 [S5] 的對照組)。
    把舊實作抄一份當對照組在本檔是第一次(代碼審 r1 架構對齊席):重構要證明「輸出逐字不變」,只有舊實作本身能當標準答案;
    之後 slot_parse 的語意要刻意改時,這支跟著刪掉、改寫成新語意的斷言,不要回頭改這份抄本去配合。"""
    fields, core, i, n = [], [], 0, len(rest)
    while i < n:
        c = rest[i]
        if c == "`":
            j = rest.find("`", i + 1)
            if j == -1:
                core.append(rest[i:])
                break
            core.append(rest[i:j + 1])
            i = j + 1
            continue
        mm = m._SLOT_KEY_RE.match(rest, i) if c == "[" else None
        if mm and mm.group(1).lower() in m._SLOT_CANON:
            key, j = m._SLOT_CANON[mm.group(1).lower()], m._slot_value_end(rest, mm.end())
            if j >= n:
                fields.append((key, rest[mm.end():].strip(), "值裡的方括號要成對,或把值用反引號包起來"))
                break
            fields.append((key, rest[mm.end():j].strip(), None))
            i = j + 1
            continue
        core.append(c)
        i += 1
    return {"fields": fields, "core": " ".join("".join(core).split())}


def t_slot_parse_unchanged_after_scan_refactor():
    """[只換測試綁定不算寫說明 S5] slot_parse 改走共用掃描後,對本 repo 圖譜每一行的輸出跟改之前逐字一樣;另加幾行刁鑽寫法。
    翻紅釘:共用掃描對未收尾的值、落單反引號處理不同 → 紅。"""
    print("t_slot_parse_unchanged_after_scan_refactor")
    m = _load_lumos_inproc()
    kb = Path(GRAPHCTL).resolve().parent.parent / "docs" / "lumos-toolchain-knowledge"
    lines = ["KEY:a [test:x] `[test:y]` [不選:b [test:z] c] [since:2026-01-01", "x ` [test:q]", "[TEST：t] [ test : u ]",
             "[test:`a ] b`] tail", "", "[[連結]] [test:test_x[case-1]] [出處:[[X]]]"]
    for f in sorted(kb.rglob("*.md")):
        lines.extend(f.read_text(encoding="utf-8", errors="replace").split("\n"))
    bad = [ln for ln in lines if m.slot_parse(ln) != _slot_parse_reference(ln, m)]
    check(f"全 repo 筆記 {len(lines)} 行的 slot_parse 輸出跟改之前一樣", not bad, repr(bad[:3]))
    keys = tuple(m._SLOT_CANON.values())
    bad2 = [ln for ln in lines if all(e is None for _k, _v, e in m.slot_parse(ln)["fields"])
            and "".join(m._slot_strip_keys(ln, keys)[0].split()) != "".join(m.slot_parse(ln)["core"].split())]
    check("_slot_strip_keys 拿掉全部鍵後去掉空白 = slot_parse 的核心一句去掉空白(兩支走同一套掃描,邊界判法一致)",
          not bad2, repr(bad2[:3]))


def t_nodehome_tag_only_new_names_must_be_real_tests():
    """[只換測試綁定不算寫說明 S6] 新出現的綁定要指得到真測試才算只換綁定——不靠「筆記測試綁定要存在」那道補洞
    (代碼審 r2:那道對 test-gone、合約行不核對名字,跳過與降級時也不核對)。推送前逐提交也一樣;
    推送時目前簽出的不是終點(測試索引對不上被推的版本)就不豁免。
    翻紅釘:改回只比 sig_t → ①②③紅;不看 _ns_tr_guard → ⑤紅。"""
    print("t_nodehome_tag_only_new_names_must_be_real_tests")
    root = _nh_tag_repo()
    _nh_node(root, "B", about=["src/b.py"], summary="KEY:★INVARIANT★ b 不變 [test:test_alive]", body="實作在 `src/b.py`。")
    _nh_commit(root, "init")
    base = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    def switch(branch, at):
        # 每次檢查都會寫治理帳;不清掉的話下一次切分支會失敗、留在原分支上疊提交(寫這支時踩到)
        _nh_git(root, "reset", "-q", "--hard")
        _nh_git(root, "clean", "-fdq")
        r = _nh_git(root, "checkout", "-q", "-B", branch, at)
        assert r.returncode == 0, r.stderr

    for i, extra in enumerate(("[test:a now retries three times then logs]", "[test-gone:a now retries three times]",
                               "[test-gone:a now retries@abc1234]")):
        switch(f"t{i}", base)
        _nh_file(root, "src/a.py", f"x = {i + 2}\n")
        _nh_node(root, "B", about=["src/b.py"], summary=f"KEY:★INVARIANT★ b 不變 [test:test_alive] {extra}", body="實作在 `src/b.py`。")
        _nh_commit(root, "改 a、把說明包成綁定藏進 B 的合約行")
        rc, out = _nh_check(root, "--diff", f"{base}..HEAD")
        check(f"{'①②③'[i]}推送前:合約行新寫 {extra} → rc1、點名 B", rc == 1 and "Systems/B" in out, out[-600:])
    switch("ok", base)
    _nh_file(root, "src/a.py", "x = 9\n")
    _nh_node(root, "B", about=["src/b.py"], summary="KEY:★INVARIANT★ b 不變 [test:test_alive] [test:test_keep]", body="實作在 `src/b.py`。")
    _nh_commit(root, "改 a、B 只加一個真測試綁定")
    rc, out = _nh_check(root, "--diff", f"{base}..HEAD")
    check("④推送前:新綁定是真測試 → rc0", rc == 0, out[-600:])
    _nh_file(root, "tests/test_b.py", (root / "tests" / "test_b.py").read_text(encoding="utf-8") + "\n# 沒提交的改動\n")
    rc, out = _nh_check(root, "--diff", f"{base}..HEAD")
    check("④b 推送時已追蹤的測試檔有沒提交的改動(測試索引對不上被推的版本)→ 不豁免、rc1", rc == 1 and "Systems/B" in out, out[-600:])
    tip = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    _nh_git(root, "reset", "-q", "--hard")
    _nh_git(root, "clean", "-fdq")
    _nh_git(root, "checkout", "-q", base)
    rc, out = _nh_check(root, "--diff", f"{base}..{tip}")
    check("⑤推送的不是目前簽出的版本(測試索引對不上)→ 不豁免、rc1", rc == 1 and "Systems/B" in out, out[-600:])


def t_nodehome_diff_test_tag_only_edit_is_not_write_back():
    """[只換測試綁定不算寫說明 S2] 推送前逐提交:同一個提交改程式、另一篇只換測試綁定 → rc0;改了散文照擋。
    翻紅釘:推送前逐提交的內容比對不拿掉綁定標記 → ①紅。"""
    print("t_nodehome_diff_test_tag_only_edit_is_not_write_back")
    root = _nh_tag_repo()
    _nh_node(root, "B", about=["src/b.py"], body="實作在 `src/b.py`。[test:test_old]")
    _nh_commit(root, "init")
    base = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    _nh_file(root, "src/a.py", "x = 2\n")
    _nh_node(root, "B", about=["src/b.py"], body="實作在 `src/b.py`。[test:test_new]")
    _nh_commit(root, "改程式、B 只換綁定")
    rc, out = _nh_check(root, "--diff", f"{base}..HEAD")
    check("①推送前:同一個提交改程式、B 只換綁定 → rc0", rc == 0, out[-800:])
    _nh_file(root, "src/a.py", "x = 3\n")
    _nh_node(root, "B", about=["src/b.py"], body="實作在 `src/b.py`,a 也改了。[test:test_new]")
    _nh_commit(root, "改程式、B 寫散文")
    rc, out = _nh_check(root, "--diff", f"{base}..HEAD")
    check("②推送前:同一個提交改程式、B 改散文 → rc1", rc == 1 and "Systems/B" in out, out[-800:])


def t_nodehome_merge_auto_combined_not_blocked():
    """兩條分支各自改同一篇筆記的不同段、同一支程式的不同行,合併時 git 自動合在一起——推送前不該擋。

    出身:2026-09-24 rtb-production-agent-demo 回報(第三次發生)。推送前逐提交檢查對合併提交,
    原本把「跟每一個上一版都不一樣」的路徑當成合併自己改的;但兩邊都改過、git 自動合起來的檔,
    合併後也會跟兩邊都不一樣——於是另一邊配好家的筆記,被拿去跟這邊的程式湊成一對,判成
    「寫了說明卻不是改動檔的家」。實際核對那次合併:合併本身真正多改的(git 的 remerge-diff)
    是治理帳、record.py、ruff 設定,那篇筆記不在裡面。
    翻紅釘:合併提交改回用「跟每個上一版都不一樣」→ ②紅。
    """
    print("t_nodehome_merge_auto_combined_not_blocked")
    root = _nh_repo()
    _nh_file(root, "src/a.py", "x = 1\n")
    _nh_file(root, "src/b.py", "l1\nl2\nl3\nl4\nl5\nl6\n")
    _nh_node(root, "A", about=["src/a.py"], body="`src/a.py` 第一段\n\n中間不動\n\n中間不動二\n\n第四段")
    _nh_node(root, "B", about=["src/b.py"], body="實作在 `src/b.py`。")
    _nh_commit(root, "init")
    base = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    _nh_git(root, "branch", "-M", "main")
    # 主線:改 A 的最後一段 + A 的家 a.py(配對正確)+ 另外改 b.py 的最後一行
    _nh_git(root, "checkout", "-q", "-b", "feature")
    _nh_git(root, "checkout", "-q", "main")
    _nh_node(root, "A", about=["src/a.py"], body="`src/a.py` 第一段\n\n中間不動\n\n中間不動二\n\n第四段(主線改)")
    _nh_file(root, "src/a.py", "x = 2\n")
    _nh_file(root, "src/b.py", "l1\nl2\nl3\nl4\nl5\nl6 主線\n")
    _nh_commit(root, "主線:A 的說明配 a.py,另改 b.py")
    # 功能分支:改 A 的第一段 + 同樣改 a.py(兩邊一樣,合併後 a.py 跟兩邊都相同)+ 改 b.py 的第一行
    _nh_git(root, "checkout", "-q", "feature")
    _nh_node(root, "A", about=["src/a.py"], body="`src/a.py` 第一段(分支改)\n\n中間不動\n\n中間不動二\n\n第四段")
    _nh_file(root, "src/a.py", "x = 2\n")
    _nh_file(root, "src/b.py", "l1 分支\nl2\nl3\nl4\nl5\nl6\n")
    _nh_commit(root, "分支:A 的說明配 a.py,另改 b.py")
    m = _nh_git(root, "merge", "-q", "--no-ff", "--no-edit", "main")
    check("① 現場成立:合併自動完成、沒有衝突", m.returncode == 0, m.stdout + m.stderr)
    for f in ("docs/kg-knowledge/Systems/A.md", "src/b.py"):
        d1 = _nh_git(root, "diff", "--quiet", "HEAD^1", "HEAD", "--", f).returncode
        d2 = _nh_git(root, "diff", "--quiet", "HEAD^2", "HEAD", "--", f).returncode
        check(f"① 現場成立:{f} 合併後跟兩邊都不一樣(兩邊都改過、git 自動合起來)", d1 == 1 and d2 == 1, f"{d1} {d2}")
    rc, out = _nh_check(root, "--diff", f"{base}..HEAD")
    check("② 兩邊各自配好家的說明,合併自動合起來 → 不擋", rc == 0, out[-800:])
    # ③ 專案的 git 設定註冊了自訂合併驅動器:精確判法會在記憶體裡重做合併、跑那個驅動器——不准跑
    marker = root / "DRIVER_RAN"
    _nh_git(root, "config", "merge.evil.driver", f"touch {marker} && false")
    (root / ".gitattributes").write_text("* merge=evil\n", encoding="utf-8")
    rc3, out3 = _nh_check(root, "--diff", f"{base}..HEAD")
    check("③ 有自訂合併驅動器時,那個驅動器的指令完全沒被執行", not marker.exists(), out3[-400:])


def t_nodehome_merge_conflict_union_not_blocked():
    """合併時解衝突只是把兩邊都留下(每一行都能在某個上一版找到)——不算合併自己寫的,推送前不該擋;
    解衝突時真的新寫了一行,照擋。

    出身:2026-09-25 rtb-production-agent-demo 回報(remerge-diff 修法之後又一次)。只要有衝突,
    git 重做的自動合併裡就留著衝突標記,remerge-diff 會把「每一支解過衝突的檔」都列成合併自己改的——
    就算解法只是兩邊段落都留。實際核對那三個合併:被判寫錯家的三篇筆記與 task_store.py,
    解衝突後多出的每一行都在某個上一版找得到;同一個合併裡 ai_judge 這幾支才是真的新寫了行。
    翻紅釘:逐行比對改成一律當有寫 → ②[union] 與 ②[swap] 都紅。
    """
    print("t_nodehome_merge_conflict_union_not_blocked")
    def resolve_union(root, rel, extra=None, swap=False):
        p = root / rel
        lines = p.read_text(encoding="utf-8").split("\n")
        if swap:
            # 兩邊的段落換個順序留:remerge-diff 會出現「新增的行」,但每一行都在某個上一版找得到
            # (rtb 那次實際的形狀——只刪衝突標記的話根本沒有新增行,走不到逐行比對那一段)
            i, j, k = (next(n for n, ln in enumerate(lines) if ln.startswith(t)) for t in ("<<<<<<<", "=======", ">>>>>>>"))
            lines = lines[:i] + lines[j + 1:k] + lines[i + 1:j] + lines[k + 1:]
        keep = [ln for ln in lines if not ln.startswith(("<<<<<<<", "=======", ">>>>>>>"))]
        if extra:
            keep.insert(len(keep) - 1, extra)
        p.write_text("\n".join(keep), encoding="utf-8")
    for case in ("union", "swap", "new_line"):
        root = _nh_repo()
        _nh_file(root, "src/a.py", "x = 1\n")
        _nh_file(root, "src/b.py", "l1\nl2\nl3\n")
        _nh_node(root, "A", about=["src/a.py"], body="`src/a.py` 第一段\n\n末段")
        _nh_node(root, "B", about=["src/b.py"], body="實作在 `src/b.py`。")
        _nh_commit(root, "init")
        base = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
        _nh_git(root, "branch", "-M", "main")
        _nh_git(root, "checkout", "-q", "-b", "feature")
        _nh_git(root, "checkout", "-q", "main")
        _nh_node(root, "A", about=["src/a.py"], body="`src/a.py` 第一段\n\n末段(主線補的說明)")
        _nh_file(root, "src/a.py", "x = 2\n")
        _nh_file(root, "src/b.py", "l1\nl2\nl3 主線\n")
        _nh_commit(root, "主線:A 的說明配 a.py,另改 b.py")
        _nh_git(root, "checkout", "-q", "feature")
        _nh_node(root, "A", about=["src/a.py"], body="`src/a.py` 第一段\n\n末段(分支補的說明)")
        _nh_file(root, "src/a.py", "x = 2\n")
        _nh_file(root, "src/b.py", "l1\nl2\nl3 分支\n")
        _nh_commit(root, "分支:A 的說明配 a.py,另改 b.py")
        m = _nh_git(root, "merge", "-q", "--no-ff", "--no-edit", "main")
        a_md = "docs/kg-knowledge/Systems/A.md"
        check(f"①[{case}] 現場成立:A 的說明與 b.py 都衝突", m.returncode != 0 and "<<<<<<<" in (root / a_md).read_text(encoding="utf-8")
              and "<<<<<<<" in (root / "src/b.py").read_text(encoding="utf-8"), m.stdout + m.stderr)
        extra, swap = case == "new_line", case == "swap"
        resolve_union(root, a_md, "合併時新寫的一句說明" if extra else None, swap)
        resolve_union(root, "src/b.py", "l4 合併時新寫" if extra else None, swap)
        _nh_git(root, "add", "-A")
        _nh_git(root, "commit", "-q", "--no-edit")
        rm = _nh_git(root, "show", "--remerge-diff", "--format=", "--name-only", "HEAD").stdout
        check(f"①[{case}] 現場成立:remerge-diff 把 A 的說明與 b.py 都列成合併改的", a_md in rm and "src/b.py" in rm, rm)
        rc, out = _nh_check(root, "--diff", f"{base}..HEAD")
        if case == "swap":
            d = _nh_git(root, "show", "--remerge-diff", "--format=", "HEAD", "--", a_md).stdout
            check("①[swap] 現場成立:remerge-diff 裡 A 的說明真的有新增行", any(
                ln.startswith("+") and not ln.startswith("+++") and ln[1:].strip() for ln in d.splitlines()), d[-400:])
        if case in ("union", "swap"):
            check(f"②[{case}] 解衝突只是兩邊都留下(每一行都在某個上一版) → 不擋", rc == 0, out[-800:])
        else:
            check("③ 解衝突時在 A 的說明與 b.py 都新寫了一行 → 照擋(A 不是 b.py 的家)",
                  rc == 1 and "Systems/A" in out, out[-800:])


def t_nodehome_merge_rename_one_side_not_blocked():
    """一邊改檔名、另一邊改內容,合併衝突時兩邊都留(換順序)——每一行都在某個上一版找得到,不算合併自己寫的。

    出身:2026-09-25 代碼審 r1 通才席與架構對齊席各自實測重現。這種合併 remerge-diff 不會標成改名,
    只給新檔名;原本共用一個舊路徑去兩個上一版找內容,沒改名那一邊用新檔名找不到,它的內容整個
    漏掉,「從那一邊搬來的行」就被判成合併新寫的——正好跟說明寫的「不會多擋」相反。
    翻紅釘:每個上一版改回共用同一個舊路徑 → ②紅。
    """
    print("t_nodehome_merge_rename_one_side_not_blocked")
    root = _nh_repo()
    _nh_file(root, "src/a.py", "l1\nl2\nl3\nl4\nl5\nl6\nl7\nl8\n")
    _nh_file(root, "src/b.py", "x = 1\n")
    _nh_node(root, "A", about=["src/a.py", "src/a2.py"], body="`src/a.py` 說明")
    _nh_node(root, "B", about=["src/b.py"], body="`src/b.py` 第一段\n\n末段")
    _nh_commit(root, "init")
    base = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    _nh_git(root, "branch", "-M", "main")
    _nh_git(root, "checkout", "-q", "-b", "feature")
    _nh_git(root, "checkout", "-q", "main")
    _nh_git(root, "mv", "src/a.py", "src/a2.py")
    _nh_file(root, "src/a2.py", "l1\nl2 主線\nl3\nl4\nl5\nl6\nl7\nl8\n")
    _nh_node(root, "B", about=["src/b.py"], body="`src/b.py` 第一段\n\n末段(主線)")
    _nh_file(root, "src/b.py", "x = 2\n")
    _nh_commit(root, "主線:a.py 改名成 a2.py 並改一行;B 配 b.py")
    _nh_git(root, "checkout", "-q", "feature")
    _nh_file(root, "src/a.py", "l1\nl2 分支\nl3\nl4\nl5\nl6\nl7\nl8\n")
    _nh_node(root, "B", about=["src/b.py"], body="`src/b.py` 第一段\n\n末段(分支)")
    _nh_file(root, "src/b.py", "x = 2\n")
    _nh_commit(root, "分支:只改 a.py 的同一行;B 配 b.py")
    m = _nh_git(root, "merge", "-q", "--no-ff", "--no-edit", "main")
    a2 = root / "src/a2.py"
    check("① 現場成立:改名那支合併時衝突", m.returncode != 0 and a2.exists() and "<<<<<<<" in a2.read_text(encoding="utf-8"),
          m.stdout + m.stderr)
    for rel in ("src/a2.py", "docs/kg-knowledge/Systems/B.md"):
        p = root / rel
        lines = p.read_text(encoding="utf-8").split("\n")
        i, j, k = (next(n for n, ln in enumerate(lines) if ln.startswith(t)) for t in ("<<<<<<<", "=======", ">>>>>>>"))
        merged = lines[:i] + lines[j + 1:k] + lines[i + 1:j] + lines[k + 1:]
        if rel.endswith("B.md"):
            merged.insert(len(merged) - 1, "合併時補的一句說明")   # 合併真的在 B 新寫了說明(但沒改任何程式)
        p.write_text("\n".join(merged), encoding="utf-8")
    _nh_git(root, "add", "-A")
    _nh_git(root, "commit", "-q", "--no-edit")
    ns = _nh_git(root, "show", "--remerge-diff", "--format=", "--name-status", "-M", "HEAD").stdout
    check("① 現場成立:remerge-diff 把改名那支只列成新檔名、沒標改名", "src/a2.py" in ns and not ns.lstrip().startswith("R"), ns)
    rc, out = _nh_check(root, "--diff", f"{base}..HEAD")
    check("② 改名那支解衝突只是兩邊都留(換順序),合併沒改任何程式 → 合併在 B 補的說明不被判成寫給 a2.py 的 → 不擋",
          rc == 0, out[-800:])


def t_nodehome_octopus_merge_own_violation_still_blocked():
    """一次合三條以上分支的合併(章魚合併),合併提交自己順手改程式、把說明寫進不是家的節點——照擋。

    出身:代碼審 r1 通才席。git 對章魚合併不做 remerge-diff:只在標準輸出印一行警告、退出碼照樣是 0,
    被當成「這個合併什麼都沒改」——合併裡夾帶的違規整個放行。章魚合併要退回舊判法。
    翻紅釘:章魚合併也走精確判法 → ②紅。
    """
    print("t_nodehome_octopus_merge_own_violation_still_blocked")
    root = _nh_repo()
    _nh_base(root)
    base = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    _nh_git(root, "branch", "-M", "main")
    for b in ("x", "y"):
        _nh_git(root, "checkout", "-q", "-b", b, "main")
        _nh_file(root, f"src/{b}.txt", b + "\n")
        _nh_commit(root, f"分支 {b}")
    _nh_git(root, "checkout", "-q", "main")
    _nh_file(root, "src/m.txt", "m\n")
    _nh_commit(root, "主線")
    m = _nh_git(root, "merge", "-q", "--no-ff", "--no-commit", "x", "y")
    _nh_file(root, "src/a.py", "x = 2\n")
    _nh_node(root, "B", about=["src/b.py"], body="`src/b.py` 合併時順手寫了 a 的事")
    _nh_commit(root, "章魚合併,順手改 a、說明寫進 B")
    np = len(_nh_git(root, "log", "-1", "--format=%P").stdout.split())
    check("① 現場成立:合併有三個上一版", m.returncode == 0 and np == 3, f"{m.stdout}{m.stderr} parents={np}")
    rc, out = _nh_check(root, "--diff", f"{base}..HEAD")
    check("② 章魚合併自己夾帶的違規 → 照擋", rc == 1 and "Systems/B" in out, out[-600:])


def t_nodehome_diff_route_counts_content_per_commit():
    """[S11] 推送前逐提交看寫回時,「那篇內容有沒有變」也要逐提交算:前一個純整理的提交改了 B 的內容、
    後一個改程式的提交只替 B 補驗證連結(簿記欄位),不算後者把說明寫進不是家的節點。
    2026-09-11 平板 POS 第一次真的推送踩到:原本拿整段頭尾比內容,把後者誤判成寫回落錯篇。"""
    print("t_nodehome_diff_route_counts_content_per_commit")
    root = _nh_repo()
    _nh_base(root)
    base = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    _nh_node(root, "B", about=["src/b.py"], body="`src/b.py` 整理過的說明")
    _nh_commit(root, "純整理節點:改 B 的內容")
    _nh_file(root, "src/a.py", "x = 2\n")
    _nh_node(root, "A", about=["src/a.py"], body="`src/a.py` 新行為")
    _nh_node(root, "B", about=["src/b.py"], body="`src/b.py` 整理過的說明", extra='verified_by:\n  - "[[Verification/v]]"')
    _nh_commit(root, "改 a、說明寫進 A;B 只補一條驗證連結")
    rc, out = _nh_check(root, "--diff", f"{base}..HEAD")
    check("①前一個提交改 B 的內容、後一個改程式的提交只替 B 補簿記欄位 → rc0", rc == 0, out[-600:])
    _nh_file(root, "src/a.py", "x = 3\n")
    _nh_node(root, "B", about=["src/b.py"], body="`src/b.py` 整理過的說明,再寫一段 a 的事", extra='verified_by:\n  - "[[Verification/v]]"')
    _nh_commit(root, "改 a、B 的內容也跟著改")
    rc, out = _nh_check(root, "--diff", f"{base}..HEAD")
    check("②改程式的那個提交裡真的改了 B 的內容 → 照擋", rc == 1 and "Systems/B" in out, out[-600:])
    # 代碼審 r1 單reviewer:一次推送裡同一篇改名兩次——用「範圍起點的舊名」去讀中間那個提交會讀不到,讀不到又當成有變而誤擋
    root = _nh_repo()
    _nh_base(root)
    base = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    kb = "docs/kg-knowledge/Systems/"
    _nh_git(root, "mv", kb + "B.md", kb + "B2.md")
    _nh_file(root, "src/a.py", "x = 2\n")
    _nh_commit(root, "B 改名成 B2(內容不變),順手改 a")
    _nh_node(root, "B2", about=["src/b.py"], body="`src/b.py` 改名之後補的說明")
    _nh_commit(root, "只改 B2 的內容,沒動程式")
    _nh_git(root, "mv", kb + "B2.md", kb + "B3.md")
    _nh_commit(root, "B2 再改名成 B3")
    rc, out = _nh_check(root, "--diff", f"{base}..HEAD")
    check("③同一篇在一次推送裡改名兩次,內容是在沒動程式的那個提交改的 → rc0", rc == 0, out[-600:])
    # 反方向:改名之後、在改程式的同一個提交裡內容也真的變了,之後又再改名——要沿著改名認出它,照擋
    root = _nh_repo()
    _nh_base(root)
    base = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    _nh_git(root, "mv", kb + "B.md", kb + "B2.md")
    _nh_node(root, "B2", about=["src/b.py"], body="`src/b.py` 改名時順手寫了 a 的事")
    _nh_file(root, "src/a.py", "x = 2\n")
    _nh_commit(root, "B 改名成 B2 並改內容,同一個提交改 a")
    _nh_git(root, "mv", kb + "B2.md", kb + "B3.md")
    _nh_commit(root, "B2 再改名成 B3")
    rc, out = _nh_check(root, "--diff", f"{base}..HEAD")
    check("⑤改名後在改程式的那個提交裡內容也變了、之後又改名 → 照擋", rc == 1 and "Systems/B2" in out, out[-600:])
    # 代碼審 r2 單reviewer:兩條平行分支合併進來——一條把 A 改名成 A2,另一條(提交時間較晚)沒改名、在改 b 的同一個提交裡改了 A 的內容。
    # 照提交時間排成一列往回推名字會把後者對到 A2、對不上它自己的 A,違規被靜默放行;判定要在那個提交自己裡面做
    import os as _os, subprocess as _sp
    def gd(date, *a):
        env = dict(_os.environ, GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date)
        return _sp.run(["git", "-C", str(root), *a], capture_output=True, text=True, env=env)
    root = _nh_repo()
    _nh_base(root)
    base = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    _nh_git(root, "branch", "-M", "main")
    gd("2026-09-11T10:00:00", "checkout", "-q", "-b", "feature")
    _nh_git(root, "mv", kb + "A.md", kb + "A2.md")
    _nh_file(root, "src/a.py", "x = 2\n")
    _nh_git(root, "add", "-A")
    gd("2026-09-11T10:00:10", "commit", "-qm", "A 改名成 A2,順手改 a", "--no-verify")
    gd("2026-09-11T10:00:15", "checkout", "-q", "-b", "side", base)
    _nh_node(root, "A", about=["src/a.py"], body="`src/a.py` 在另一條分支上改的說明")
    _nh_file(root, "src/b.py", "y = 2\n")
    _nh_git(root, "add", "-A")
    gd("2026-09-11T10:00:20", "commit", "-qm", "沒改名,改 A 的內容,同一個提交改了不相干的 b", "--no-verify")
    gd("2026-09-11T10:00:30", "checkout", "-q", "main")
    gd("2026-09-11T10:00:30", "merge", "-q", "--no-edit", "--no-verify", "feature")
    m = gd("2026-09-11T10:00:40", "merge", "-q", "--no-edit", "--no-verify", "side")
    merged = "在另一條分支上改的說明" in (root / (kb + "A2.md")).read_text(encoding="utf-8") if (root / (kb + "A2.md")).exists() else False
    rc, out = _nh_check(root, "--diff", f"{base}..HEAD")
    check("⑥兩條分支合併進來、另一條在改不相干程式的提交裡改了 A 的內容 → 照擋(不因為另一條把它改名就放過)",
          merged and rc == 1 and "Systems/A" in out, f"merged={merged} merge_rc={m.returncode} " + out[-600:])
    # 代碼審 r3 單reviewer F5:這個提交把 B 降成 planned、順手寫 a 的說明、改 a;下一個提交只把 B 打回 doing——不能因此放過
    root = _nh_repo()
    _nh_base(root)
    base = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    _nh_node(root, "B", about=["src/b.py"], status="planned", body="`src/b.py` 順手寫一段 a 的事")
    _nh_file(root, "src/a.py", "x = 2\n")
    _nh_commit(root, "B 降成 planned、寫內容、改 a")
    _nh_node(root, "B", about=["src/b.py"], status="doing", body="`src/b.py` 順手寫一段 a 的事")
    _nh_commit(root, "只把 B 打回 doing")
    rc, out = _nh_check(root, "--diff", f"{base}..HEAD")
    check("⑦降成規劃中的同一個提交裡寫內容又改不相干的程式、下一個提交再升回來 → 照擋", rc == 1 and "Systems/B" in out, out[-600:])
    # 三步走:先單獨降格、在規劃中時寫內容加改程式、再升回來——看推送終點那一版能不能當家
    root = _nh_repo()
    _nh_base(root)
    base = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    _nh_node(root, "B", about=["src/b.py"], status="planned", body="`src/b.py`")
    _nh_commit(root, "先把 B 降成 planned")
    _nh_node(root, "B", about=["src/b.py"], status="planned", body="`src/b.py` 順手寫一段 a 的事")
    _nh_file(root, "src/a.py", "x = 2\n")
    _nh_commit(root, "規劃中時寫內容、改 a")
    _nh_node(root, "B", about=["src/b.py"], status="doing", body="`src/b.py` 順手寫一段 a 的事")
    _nh_commit(root, "再升回 doing")
    rc, out = _nh_check(root, "--diff", f"{base}..HEAD")
    check("⑧先降格、在規劃中時寫內容加改程式、再升回來(推送終點能當家)→ 照擋", rc == 1 and "Systems/B" in out, out[-600:])
    # 代碼審 r3 單reviewer F4:違規夾在合併提交自己裡面(解衝突時順手寫了說明、改了不相干的程式)——合併提交也要查
    root = _nh_repo()
    _nh_base(root)
    base = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    _nh_git(root, "branch", "-M", "main")
    _nh_git(root, "checkout", "-q", "-b", "side")
    _nh_file(root, "src/b.py", "y = 2\n")
    _nh_node(root, "B", about=["src/b.py"], body="`src/b.py` 另一條分支的說明")
    _nh_commit(root, "另一條分支:改 b、說明寫進 B")
    _nh_git(root, "checkout", "-q", "main")
    _nh_git(root, "merge", "-q", "--no-ff", "--no-commit", "side")
    _nh_node(root, "B", about=["src/b.py"], body="`src/b.py` 另一條分支的說明,合併時順手寫一段 a 的事")
    _nh_file(root, "src/a.py", "x = 9\n")
    _nh_git(root, "add", "-A")
    _nh_git(root, "commit", "-qm", "合併,順手改 a、在 B 寫 a 的事", "--no-verify")
    rc, out = _nh_check(root, "--diff", f"{base}..HEAD")
    check("⑨合併提交自己多改的:在 B 寫說明、同時改了家不是 B 的 a → 照擋", rc == 1 and "Systems/B" in out, out[-600:])
    root = _nh_repo()
    _nh_base(root)
    base = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    _nh_git(root, "branch", "-M", "main")
    _nh_git(root, "checkout", "-q", "-b", "side")
    _nh_file(root, "src/b.py", "y = 2\n")
    _nh_node(root, "B", about=["src/b.py"], body="`src/b.py` 另一條分支的說明")
    _nh_commit(root, "另一條分支:改 b、說明寫進 B")
    _nh_git(root, "checkout", "-q", "main")
    _nh_file(root, "src/a.py", "x = 3\n")
    _nh_node(root, "A", about=["src/a.py"], body="`src/a.py` 主線的說明")
    _nh_commit(root, "主線:改 a、說明寫進 A")
    _nh_git(root, "merge", "-q", "--no-ff", "--no-edit", "--no-verify", "side")
    rc, out = _nh_check(root, "--diff", f"{base}..HEAD")
    check("⑩一般的合併(兩邊各自守規矩、合併沒多改東西)→ rc0", rc == 0, out[-600:])
    # ⑪「看這個提交之前的狀態」單獨起作用:B 原本能當家,在改 a 的同一個提交裡降成 planned 又寫了 a 的事,之後一直停在 planned
    #   (b 另外還有一個家 C,免得被「原本有家的檔變沒家」那道先擋下,這裡只驗規則三)
    root = _nh_repo()
    _nh_base(root)
    _nh_node(root, "C", about=["src/b.py"], body="`src/b.py` 另一個角度")
    _nh_commit(root, "b 多一個家 C")
    base = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    _nh_node(root, "B", about=["src/b.py"], status="planned", body="`src/b.py` 順手寫一段 a 的事")
    _nh_file(root, "src/a.py", "x = 2\n")
    _nh_commit(root, "B 降成 planned、寫 a 的事、改 a")
    rc, out = _nh_check(root, "--diff", f"{base}..HEAD")
    check("⑪原本能當家的節點在改程式的提交裡降格又寫了不相干的說明(之後一直是規劃中)→ 照擋",
          rc == 1 and "不是任何一支改動檔的家" in out and "Systems/B" in out, out[-600:])
    # 代碼審 r1 架構對齊:判定那一層不碰 git——每個提交哪幾篇內容有變,由讀取那層先算好放進分組
    import ast as _ast
    src = Path(GRAPHCTL).read_text(encoding="utf-8")
    fn = next(n for n in _ast.walk(_ast.parse(src)) if isinstance(n, _ast.FunctionDef) and n.name == "_nodehome_evaluate")
    def _calls(node):
        return {c.func.id for c in _ast.walk(node) if isinstance(c, _ast.Call) and isinstance(c.func, _ast.Name)}
    io = {"_nodehome_git", "_lens_git", "_nodehome_reader"}
    defs = {n.name: n for n in _ast.walk(_ast.parse(src)) if isinstance(n, _ast.FunctionDef)}
    io |= {name for name, d in defs.items() if _calls(d) & io}      # 會自己讀 git 的函式也算(包一層還是在讀)
    hit = sorted(_calls(fn) & io)
    check("④判定函式不呼叫任何會讀 git 的函式(包一層的也算)", not hit, repr(hit))

def t_lens_recount_search_multi():
    """[推播miss量測 S3,推送後修的逃逸] 一次指令串多個 lumos search:每個搜尋各算一筆;輸出裡計數行數跟搜尋數一樣就依序配對;
    不一樣就各記判不出,但看得到的零命中計數行(不多於搜尋數時)記在第一筆的 zero_unattributed;查詢詞是變數(迴圈)
    不記假查詢詞、照樣數看得到的零命中;計數行多於搜尋數又沒有變數 → 不信、不數。週檔摘要與本機查詢檔都帶這個數。
    翻紅釘:改回「整個呼叫只記第一個查詢」→ ①翻紅;拿掉配不到查詢的零命中計數 → ②翻紅;變數查詢照字面記 → ③翻紅。"""
    _need_src("governance/eval/lens-utilization/recount.py")
    m = _lens_mod()
    Z, H = "(共 0 篇候選,照相關性排序)", "(共 3 篇候選,照相關性排序)"
    sep = 'scripts/lumos search "maestro" 2>&1 | head -40; echo "-----"; scripts/lumos search "截圖 比對" | head -30; echo "-----"; scripts/lumos search "基準圖" | head -20'
    ev = m._search_events(sep, "  1.0 Projects/a.md\n" + H + "\n-----\n" + H + "\n-----\n提醒:0 筆\n" + Z, False, "T")
    check("多搜尋①:三個搜尋三筆、計數行數對得上就依序配對", [(e["query"], e["verdict"]) for e in ev] == [("maestro", "hit"), ("截圖 比對", "hit"), ("基準圖", "zero")], str(ev))
    ev = m._search_events(sep, "  1.0 Projects/a.md\n-----\n  2.0 Projects/b.md\n-----\n提醒:0 筆\n" + Z, False, "T")
    check("多搜尋②:有命中那兩段計數行被 head 切掉 → 三筆都判不出,看得到的 1 個零命中記在第一筆", [e["verdict"] for e in ev] == ["undetermined"] * 3
          and ev[0].get("zero_unattributed") == 1 and "zero_unattributed" not in ev[1], str(ev))
    ev = m._search_events('for q in 甲乙 "丙 丁"; do lumos search "$q"; done', Z + "\n" + H, False, "T")
    check("多搜尋③:查詢詞是變數 → 不記假查詢詞、判不出,看得到的零命中照數", len(ev) == 1 and ev[0]["query"] == "" and ev[0]["verdict"] == "undetermined"
          and ev[0].get("zero_unattributed") == 1, str(ev))
    ev = m._search_events('lumos search a; lumos search b; cat old.log', Z + "\n" + Z + "\n" + Z, False, "T")
    check("多搜尋④:計數行多於搜尋數又沒有變數 → 不信、不數零命中", [e["verdict"] for e in ev] == ["undetermined"] * 2 and not any(e.get("zero_unattributed") for e in ev), str(ev))
    ev = m._search_events('lumos search "只 一個"', Z, False, "T")
    check("多搜尋⑤:只有一個搜尋照舊判", ev == [{"ts": "T", "query": "只 一個", "verdict": "zero"}], str(ev))
    arc = Path(tempfile.mkdtemp(prefix="lensmulti-"))
    import json as _j
    _w, lf = m.write_archive({"summary": {}, "budget_hit": False, "rows": [],
                              "searches": [{"ts": "T", "query": "", "verdict": "undetermined", "zero_unattributed": 2}, {"ts": "T", "query": "q1", "verdict": "zero"}]}, "2026-W37", arc)
    lq = _j.loads(lf.read_text(encoding="utf-8"))
    check("多搜尋⑥:本機查詢檔記配不到查詢的零命中數、查詢清單不收空字串", lq.get("zero_unattributed") == 2 and lq.get("zero_hit_queries") == ["q1"], str(lq))

def t_lens_recount_search_multi_r1():
    """代碼審 code-零命中量測修正 r1 折入:①計數只認工具自己輸出的行(排序/舊模式行首字樣、整行 JSON),同一次呼叫 grep 到的檔案內容
    (例如測試檔裡的 "candidates": 0 治具)不算——迴圈多算一倍的那個重現(通才 A1;架構 B1 一套判法)②xargs 逐行跑搜尋 → 查詢詞不確定、
    看得到的零命中照數(通才 A2)③單一 & 串兩個搜尋 → 兩筆、查詢詞各自乾淨;背景同時跑、輸出會交錯,不依序配對(通才 A3)
    ④單一搜尋的判定跟多搜尋的計數出自同一支(整段 JSON 美化輸出也認)。
    翻紅釘:JSON 改回不錨定行首的正規式 → ①翻紅;拿掉 xargs 判斷 → ②翻紅;拿掉單一 & 拆分 → ③翻紅。"""
    _need_src("governance/eval/lens-utilization/recount.py")
    m = _lens_mod()
    Z, H = "(共 0 篇候選,照相關性排序)", "(共 3 篇候選,照相關性排序)"
    grep_out = Z + '\n36330:            + pair("b", \'scripts/lumos search "zq 二" --json\', \'{"results": [], "candidates": 0, "hidden_superseded": 0}\')'
    ev = m._search_events('for q in "$terms"; do lumos search "$q"; done; grep -n "\\"candidates\\": 0" scripts/test_lumos.py', grep_out, False, "T")
    check("r1①:迴圈加 grep 到檔案裡的 candidates:0 → 只算真的那 1 次零命中", len(ev) == 1 and ev[0].get("zero_unattributed") == 1, str(ev))
    ev = m._search_events('printf "foo\\nbar\\n" | xargs -I{} lumos search {}', Z + "\n" + H, False, "T")
    check("r1②:xargs 逐行跑 → 查詢詞不確定、判不出、看得到的零命中照數", len(ev) == 1 and ev[0]["query"] == "" and ev[0]["verdict"] == "undetermined"
          and ev[0].get("zero_unattributed") == 1, str(ev))
    ev = m._search_events('lumos search "x" & lumos search "y"', H + "\n" + Z, False, "T")
    check("r1③:單一 & 串兩個 → 兩筆、查詢詞乾淨、不依序配對、零命中照數", [e["query"] for e in ev] == ["x", "y"] and [e["verdict"] for e in ev] == ["undetermined"] * 2
          and ev[0].get("zero_unattributed") == 1, str(ev))
    pretty = '{\n  "results": [],\n  "candidates": 0\n}'
    check("r1④:單一搜尋的判定跟計數同源(整段美化 JSON、行首字樣、只有結果行)", m._search_verdict(pretty) == "zero" and m._search_counts(pretty) == [0]
          and m._search_verdict(H) == "hit" and m._search_verdict("  11.902  Projects/x.md") == "hit" and m._search_counts("  11.902  Projects/x.md") == [], "")

def t_lens_recount_search_multi_r1_codex():
    """代碼審 code-零命中量測修正 r1 外家席折入:①位置參數 `$1`、指令替換 `$(…)` 也是變數查詢(C1)②單引號裡的 `$FOO` 是字面、不是變數(C2)
    ③帶值旗標(--path、--top)的值不併進查詢詞;哪些旗標帶值跟 `lumos search -h` 對得上(C3,防漂移)④單一搜尋但輸出裡有不只一行計數
    (同一次呼叫另外印了舊輸出)→ 判不出,不拿第一行判(C4)⑤查詢字串檔要寫進 git 工作樹裡沒被 gitignore 的位置 → 不寫、講明(C5)。
    翻紅釘:變數判斷改回只認字母開頭 → ①翻紅;拿掉單引號剝除 → ②翻紅;拿掉旗標值略過 → ③翻紅;單一搜尋改回拿第一行計數 → ④翻紅;拿掉可提交位置檢查 → ⑤翻紅。"""
    _need_src("governance/eval/lens-utilization/recount.py")
    import subprocess as _sp, json as _j
    m = _lens_mod()
    Z = '{"results": [], "candidates": 0, "hidden_superseded": 0}'
    e1 = m._search_events('f(){ python3 scripts/lumos search "$1" --json; }; f __NO_HIT__', Z, False, "T")
    e1b = m._search_events('lumos search "$(cat q.txt)"', Z, False, "T")
    check("外家①:位置參數、指令替換也是變數查詢 → 不記假查詢詞", e1[0]["query"] == "" and e1b[0]["query"] == "", f"{e1} {e1b}")
    e2 = m._search_events("python3 scripts/lumos search '$ZZZQXJ_NO_HIT' --json", Z, False, "T")
    check("外家②:單引號裡的 $FOO 是字面查詢(判零命中、照字面記)", e2 == [{"ts": "T", "query": "$ZZZQXJ_NO_HIT", "verdict": "zero"}], str(e2))
    e3 = m._search_events("python3 scripts/lumos search __NO_HIT_FLAG__ --path Systems --top 2 --json", Z, False, "T")
    import os as _os, re as _re
    helptxt = _sp.run([sys.executable, GRAPHCTL, "search", "-h"], capture_output=True, text=True).stdout   # 顏色在測試進入點已關(PYTHON_COLORS=0)
    helptxt = _re.sub(r"\x1b\[[0-9;]*m", "", helptxt)
    with_val = set(_re.findall(r"(?m)^\s+(--[a-z][a-z-]*) [A-Z_]+\s", helptxt))
    check("外家③:--path、--top 的值不併進查詢詞;帶值旗標清單跟 lumos search -h 一致", e3[0]["query"] == "__NO_HIT_FLAG__" and with_val and with_val == set(m._SEARCH_VALUE_FLAGS),
          f"{e3} help={sorted(with_val)} code={sorted(m._SEARCH_VALUE_FLAGS)}")
    e4 = m._search_events('sed -n 5572p old-raw.txt; python3 scripts/lumos search "推播 miss" --json', Z + '\n{"results": [1], "candidates": 141}', False, "T")
    check("外家④:單一搜尋但輸出有兩行計數 → 判不出,不拿第一行", e4[0]["verdict"] == "undetermined" and not e4[0].get("zero_unattributed"), str(e4))
    repo = Path(tempfile.mkdtemp(prefix="lensc5-")).resolve()
    _sp.run(["git", "init", "-q", str(repo)])
    rep = {"summary": {}, "budget_hit": False, "rows": [], "searches": [{"ts": "T", "query": "秘密查詢", "verdict": "zero"}]}
    import io as _io, contextlib as _cl
    err = _io.StringIO()
    with _cl.redirect_stderr(err):
        _w, lf = m.write_archive(rep, "2026-W37", repo / "arc")
    check("外家⑤:查詢字串檔的位置會進版控 → 不寫、stderr 講明", lf is None and not (repo / "arc" / "local" / "2026-W37-queries.json").exists()
          and "gitignore" in err.getvalue(), err.getvalue()[-200:])
    (repo / ".gitignore").write_text("arc/local/\n", encoding="utf-8")
    _w, lf2 = m.write_archive(rep, "2026-W37", repo / "arc")
    check("外家⑤:那個位置有 gitignore → 照寫", lf2 is not None and "秘密查詢" in lf2.read_text(encoding="utf-8"), str(lf2))

def t_lens_recount_search_heredoc_body():
    """代碼審 code-零命中量測修正 r1 編排者自找:heredoc 的內容是餵給別的程式的文字(例如 python 腳本裡組出來交給 subprocess 的搜尋指令),
    不是殼層指令——不算搜尋、不記查詢詞;heredoc 結束之後的指令照常算(真資料裡整段 python 程式碼被當成查詢詞)。
    翻紅釘:拿掉 heredoc 內容略過 → 翻紅。"""
    _need_src("governance/eval/lens-utilization/recount.py")
    m = _lens_mod()
    cmd = ("cd /r; python3 - <<'PY'\ncmd='python3 scripts/lumos search \"推播 miss\" & wait'\nr=subprocess.run(cmd)\nPY\n"
           "python3 scripts/lumos search \"真的 查詢\" 2>&1 | head -5\ncat > x.md <<-EOF\n\tlumos search 文件裡的例子\n\tEOF\nlumos search 最後一個")
    ev = m._search_events(cmd, None, False, "T")
    check("heredoc 內容不算搜尋、結束後的照算", [e["query"] for e in ev] == ["真的 查詢", "最後一個"], str(ev))

def t_lens_recount_search_quoted_mentions():
    """代碼審 code-零命中量測修正 r1 編排者自找:引號裡提到 lumos search(python -c 腳本、echo、提交訊息)不是真的跑了搜尋——
    判斷用殼層真正的切詞(引號內整段一個詞),不再用把引號內容拆成單字的那份(真資料裡外家席的 python -c 實驗被當成搜尋、整段程式碼記成查詢詞)。
    同時多詞查詢記成原樣一個字串,單引號裡的 $FOO 照字面記。翻紅釘:改回拆成單字的切詞 → 翻紅。"""
    _need_src("governance/eval/lens-utilization/recount.py")
    m = _lens_mod()
    for c in ['git commit -m "fix: lumos search 零命中不再少算"', "python3 -c 'cmd=\"python3 scripts/lumos search x & lumos search y\"; print(cmd)'",
              'echo "記得跑 lumos search 看看"']:
        ev = m._search_events(c, "(共 0 篇候選,照相關性排序)", False, "T")
        check(f"引號裡提到不算搜尋: {c[:30]}", ev == [], str(ev))
    ev = m._search_events("lumos search '$LITERAL' \"多 詞 查詢\"", "(共 0 篇候選,照相關性排序)", False, "T")
    check("真的搜尋照算、查詢詞照原樣(單引號 $ 是字面)", ev == [{"ts": "T", "query": "$LITERAL 多 詞 查詢", "verdict": "zero"}], str(ev))

def t_lens_recount_search_r2():
    """代碼審 code-零命中量測修正 r2 折入(外家六條、架構兩條):①引號裡的 `<<EOF` 不是 heredoc 起點,後面的真搜尋照算
    ②零命中計數跟可見的命中結果行矛盾 → 判不出(別的指令印的假 JSON 冒充)③`&` 前面緊貼數字也拆開 ④`--pa`、`--to` 這種 argparse 接受的旗標縮寫
    的值也略過 ⑤反斜線跳脫的 `\\$X` 是字面、不是變數 ⑥行尾殼層註解不進查詢詞(引號裡的 # 照留)⑦判「會不會進版控」時 git 叫不起來不當掉(架構 E1)。
    翻紅釘:heredoc 判斷不看引號 → ①翻紅;拿掉矛盾檢查 → ②翻紅;& 前的數字排除加回 → ③翻紅;只認完整旗標 → ④翻紅;拿掉反斜線剝除 → ⑤翻紅;拿掉註解剝除 → ⑥翻紅。"""
    _need_src("governance/eval/lens-utilization/recount.py")
    m = _lens_mod()
    Z = '{"results": [], "candidates": 0}'
    ev = m._search_events("printf '%s\\n' '<<EOF'\npython3 scripts/lumos search __NO_HIT_7F2A__ --json", "<<EOF\n" + Z, False, "T")
    check("r2①:引號裡的 <<EOF 不吞後面的真搜尋", ev == [{"ts": "T", "query": "__NO_HIT_7F2A__", "verdict": "zero"}], str(ev))
    ev = m._search_events("printf '%s\\n' '{\"results\": [], \"candidates\": 0}'; python3 scripts/lumos search README | head -1", Z + "\n  2.243  Systems/slim-readme.md", False, "T")
    check("r2②:零命中計數跟可見的命中行矛盾 → 判不出", len(ev) == 1 and ev[0]["verdict"] == "undetermined", str(ev))
    ev = m._search_events("python3 scripts/lumos search __NO_HIT_1&python3 scripts/lumos search __NO_HIT_2; wait", "(共 0 篇候選,照相關性排序)\n(共 0 篇候選,照相關性排序)", False, "T")
    check("r2③:& 前緊貼數字也拆開", [e["query"] for e in ev] == ["__NO_HIT_1", "__NO_HIT_2"] and ev[0].get("zero_unattributed") == 2, str(ev))
    ev = m._search_events("python3 scripts/lumos search __NO_HIT__ --pa Systems --to 3 --json", Z, False, "T")
    check("r2④:旗標縮寫的值也略過", ev[0]["query"] == "__NO_HIT__", str(ev))
    ev = m._search_events("python3 scripts/lumos search \\$LITERAL_X --json", Z, False, "T")
    check("r2⑤:反斜線跳脫的 $ 是字面", ev == [{"ts": "T", "query": "$LITERAL_X", "verdict": "zero"}], str(ev))
    ev = m._search_events('python3 scripts/lumos search __NO_HIT__ --json # verify lumos search no hit', Z, False, "T")
    ev2 = m._search_events('lumos search "#標籤" 2>&1', Z, False, "T")
    check("r2⑥:行尾註解不進查詢詞、引號裡的 # 照留", ev[0]["query"] == "__NO_HIT__" and ev2[0]["query"] == "#標籤", f"{ev} {ev2}")
    import subprocess as _sp
    real_run = m.subprocess.run
    def boom(*a, **k):
        raise FileNotFoundError("git")
    m.subprocess.run = boom
    try:
        ok = m._committable(Path(tempfile.mkdtemp()) / "local" / "x.json")
    except Exception as e:
        ok = f"炸了 {type(e).__name__}"
    finally:
        m.subprocess.run = real_run
    check("r2⑦:git 叫不起來 → 不當掉(不在工作樹就照寫)", ok is False, str(ok))

def t_lens_recount_search_nested_shell():
    """代碼審 code-零命中量測修正 r2 通才 D1:`bash -c "…"`、`zsh -lc '…'` 的字串會被另一個 shell 真的執行——裡面的 lumos search 照算
    (r1 改成引號內不拆之後漏掉,比修前退步);`echo "…lumos search…"` 這種只是字串的照舊不算。另補 r2 通才 D2 的原重現(查詢字串裡的 <<EOF)。
    翻紅釘:拿掉巢狀 shell 的遞迴 → 翻紅。"""
    _need_src("governance/eval/lens-utilization/recount.py")
    m = _lens_mod()
    check("巢狀 shell 的搜尋照算", m._search_segments('bash -c "lumos search x"') == [["x"]] and m._search_segments("zsh -lc 'lumos search \"a b\" --json'") == [["a b"]]
          and m._search_segments('echo "lumos search 不算"') == [], "")
    ev = m._search_events('lumos search "heredoc <<EOF pattern test"\nlumos search "second real query"', None, False, "T")
    check("查詢字串裡的 <<EOF 不吞下一行", [e["query"] for e in ev] == ["heredoc <<EOF pattern test", "second real query"], str(ev))

def t_lens_recount_search_r3():
    """代碼審 code-零命中量測修正 r3 折入(最後一輪;外家六條、架構一條):①巢狀 shell 裡用 & 串的搜尋不依序配對 ②shell 名稱跟 -c 中間有選項
    (`bash -o pipefail -c`)照樣遞迴 ③shell 名稱只是別的指令的參數(`printf … bash -c '…'`)不當巢狀 shell ④`;#` 這種緊貼控制運算子的註解也剝
    ⑤反斜線奇數個才是跳脫:`\\\\$HOME` 會展開(變數查詢)、`\\$X` 是字面 ⑥判不出 git 時,查詢字串檔的位置在某個 .git 底下就不寫(隱私不放行)。
    翻紅釘:巢狀 shell 照樣依序配對 → ①翻紅;只認緊接的 -c → ②翻紅;不看指令位置 → ③翻紅;只認空白後的 # → ④翻紅;不數反斜線 → ⑤翻紅;git 失敗就當不在工作樹 → ⑥翻紅。"""
    _need_src("governance/eval/lens-utilization/recount.py")
    m = _lens_mod()
    Z, H = "(共 0 篇候選,照相關性排序)", "(共 85 篇候選,照相關性排序)"
    ev = m._search_events("bash -c 'python3 scripts/lumos search README & python3 scripts/lumos search __R3_NO_HIT__; wait'", Z + "\n" + H, False, "T")
    check("r3①:巢狀 shell 裡用 & 串的不依序配對", [e["query"] for e in ev] == ["README", "__R3_NO_HIT__"] and [e["verdict"] for e in ev] == ["undetermined"] * 2
          and ev[0].get("zero_unattributed") == 1, str(ev))
    check("r3②:shell 跟 -c 中間有選項照樣遞迴", m._search_segments("bash -o pipefail -c 'python3 scripts/lumos search __OPT__'") == [["__OPT__"]]
          and m._search_segments("bash -e -x -c 'lumos search y'") == [["y"]] and m._search_segments('bash --noprofile -l -c "lumos search z"') == [["z"]]
          and m._search_events('bash -x -c "lumos search __NO_HIT_ABC__ --json"', '{"results": [], "candidates": 0}', False, "T")
          == [{"ts": "T", "query": "__NO_HIT_ABC__", "verdict": "zero"}], "")
    ev = m._search_events("printf '%s\\n' bash -c 'lumos search fake'; python3 scripts/lumos search __R3_NO_HIT__", "bash\n-c\nlumos search fake\n" + Z, False, "T")
    check("r3③:shell 名稱只是參數 → 不當巢狀 shell", ev == [{"ts": "T", "query": "__R3_NO_HIT__", "verdict": "zero"}], str(ev))
    ev = m._search_events("python3 scripts/lumos search __R3_COMMENT__;# lumos search fake", Z, False, "T")
    check("r3④:;# 緊貼的註解也剝", ev == [{"ts": "T", "query": "__R3_COMMENT__", "verdict": "zero"}], str(ev))
    e_even = m._search_events("python3 scripts/lumos search \\\\$HOME", Z, False, "T")   # 殼層看到 \\$HOME:兩個反斜線=偶數,$HOME 會展開
    e_odd = m._search_events("python3 scripts/lumos search \\$LIT", Z, False, "T")        # 殼層看到 \$LIT:一個反斜線=奇數,字面 $LIT
    check("r3⑤:偶數個反斜線後的 $ 會展開、奇數個才是字面", e_even[0]["query"] == "" and e_odd == [{"ts": "T", "query": "$LIT", "verdict": "zero"}], f"{e_even} {e_odd}")
    repo = Path(tempfile.mkdtemp(prefix="lensr3-")).resolve()
    (repo / ".git").mkdir()
    real_run = m.subprocess.run
    def boom(*a, **k):
        raise FileNotFoundError("git")
    m.subprocess.run = boom
    try:
        inside, outside = m._committable(repo / "arc" / "local" / "x.json"), m._committable(Path(tempfile.mkdtemp()) / "local" / "x.json")
    finally:
        m.subprocess.run = real_run
    check("r3⑥:判不出 git 時,位置在 .git 底下 → 當會進版控(不寫);不在任何 .git 底下 → 照寫", inside is True and outside is False, f"{inside} {outside}")
