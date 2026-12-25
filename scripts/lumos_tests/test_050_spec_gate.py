# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_050_spec_gate:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 雙向門放行(Projects/雙向門放行_計劃;Enzo 2026-09-17 裁「做出來在模擬測試就好」)──
_SG_EXCL_ALL = ["已排除:金流:這份計劃不碰任何收費或扣款的流程", "已排除:對外送出:不寄信不推播不呼叫外部服務",
                "已排除:不可逆:只改本機檔案,改壞了重跑一次就回來", "已排除:守衛面:不碰任何閘或掛鉤的判定"]


def _sg_plan2(kg, name, clauses, excl=_SG_EXCL_ALL, body="", fm="", rollback=_SG_ROLLBACK, hazard_h2="## 實務隱患", after_excl=""):
    """帶「實務隱患」節(四行已排除)的計劃——不命中任何硬風險高訊號就是風險低。"""
    p = kg / "Projects" / f"{name}_計劃.md"
    p.write_text("---\ntype: project\nstatus: doing\n" + ("" if "created:" in fm else _SG_CREATED) + fm + "---\n# " + name + "\n\n" + body + "\n" + "\n".join(clauses)
                 + "\n\n" + hazard_h2 + "\n" + "\n".join("- " + x for x in excl) + "\n" + after_excl + rollback, encoding="utf-8")
    return p


def _sg_commit(d, msg="p"):
    import subprocess as _sp
    _sp.run(["git", "-C", str(d), "add", "-A"])
    _sp.run(["git", "-C", str(d), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", msg, "--no-verify"])


def _sg_records(kg, kind="spec-gate"):
    import json as _j
    p = kg.parent / ".canary-log.jsonl"
    if not p.exists():
        return []
    return [_j.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip() and _j.loads(x).get("kind") == kind]


def t_spec_gate_door_signals():
    """[雙向門放行 S1] 關鍵字命中/連到帶不可逆合約或風險標籤的節點/door: one-way/自帶 risk 標籤 → 風險高並印訊號;都沒有且四行已排除齊 → 風險低。
    翻紅釘:把關鍵字掃描拿掉 → ① 翻紅;把連結節點掃描拿掉 → ② 翻紅。"""
    d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "tw1")
    _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:t_red]"], body="這段會跑 DELETE FROM 清資料。")
    r = run(kg, "spec-gate", "Projects/甲_計劃", "--no-run")
    check("① 關鍵字命中 → 風險高並印哪個字、哪一類", "風險高" in r.stdout and "DELETE FROM" in r.stdout and "不可逆" in r.stdout, r.stdout[-600:])
    _sg_system(kg, "Risky", ["KEY:★IRREVERSIBLE★ 上架後撤不回"])
    _sg_plan2(kg, "乙", ["- [S1] 系統應回 200 [test:t_red]"], fm='related:\n  - "[[Systems/Risky]]"\n')
    r = run(kg, "spec-gate", "Projects/乙_計劃", "--no-run")
    check("② 連到帶 ★IRREVERSIBLE★ 的節點 → 風險高並點名該節點", "風險高" in r.stdout and "Risky" in r.stdout, r.stdout[-600:])
    _sg_system(kg, "Tagged", ["KEY:普通的一行"])
    (kg / "Systems" / "Tagged.md").write_text("---\ntype: system\nstatus: doing\ntags:\n  - risk/金流\nsummary: |-\n  FLOW:x\n---\n# Tagged\n", encoding="utf-8")
    _sg_plan2(kg, "丙", ["- [S1] 系統應回 200 [test:t_red]"], body="細節見 [[Systems/Tagged]]。")
    r = run(kg, "spec-gate", "Projects/丙_計劃", "--no-run")
    check("③ 正文連到掛 risk/ 標籤的節點 → 風險高", "風險高" in r.stdout and "Tagged" in r.stdout, r.stdout[-600:])
    _sg_plan2(kg, "丁", ["- [S1] 系統應回 200 [test:t_red]"], fm="plan_risk: high\n")
    r = run(kg, "spec-gate", "Projects/丁_計劃", "--no-run")
    check("④ 作者寫 plan_risk: high → 風險高(訊號寫欄位)", "風險高" in r.stdout and "plan_risk" in r.stdout, r.stdout[-600:])
    _sg_plan2(kg, "戊", ["- [S1] 系統應回 200 [test:t_red]"])
    r = run(kg, "spec-gate", "Projects/戊_計劃", "--no-run")
    check("⑤ 沒訊號、四行已排除齊 → 風險低", "[spec-gate] 計劃風險: 低" in r.stdout, r.stdout[-600:])
    _sg_plan2(kg, "己", ["- [S1] 系統應回 200 [test:t_red]"], fm="plan_risk: low\n", body="會 DROP TABLE。")
    r = run(kg, "spec-gate", "Projects/己_計劃", "--no-run")
    check("⑥ 寫 door: two-way 不會比機械判定更鬆", "風險高" in r.stdout, r.stdout[-600:])


def t_spec_gate_twoway_needs_four_exclusions():
    """[雙向門放行 S2] 硬風險高沒命中、但實務隱患節缺任一類已排除行(含零行、理由太短)→ 風險高並印缺哪一類。"""
    d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "tw2")
    _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:t_red]"], excl=_SG_EXCL_ALL[:3])
    r = run(kg, "spec-gate", "Projects/甲_計劃", "--no-run")
    check("① 缺守衛面那行 → 風險高、印缺哪一類", "風險高" in r.stdout and "缺" in r.stdout and "守衛面" in r.stdout, r.stdout[-600:])
    _sg_plan2(kg, "乙", ["- [S1] 系統應回 200 [test:t_red]"], excl=[])
    r = run(kg, "spec-gate", "Projects/乙_計劃", "--no-run")
    check("② 零行 → 風險高、四類都列", all(x in r.stdout for x in ("金流", "對外送出", "不可逆", "守衛面")), r.stdout[-600:])
    _sg_plan2(kg, "丙", ["- [S1] 系統應回 200 [test:t_red]"], excl=_SG_EXCL_ALL[:3] + ["已排除:守衛面:無"])
    r = run(kg, "spec-gate", "Projects/丙_計劃", "--no-run")
    check("③ 理由不到 4 個實字 → 那類算缺", "風險高" in r.stdout and "守衛面" in r.stdout, r.stdout[-600:])
    _sg_plan2(kg, "丁", ["- [S1] 系統應回 200 [test:t_red]"], excl=_SG_EXCL_ALL[:3] + ["已排除：守衛面：不碰任何閘或掛鉤"])
    r = run(kg, "spec-gate", "Projects/丁_計劃", "--no-run")
    check("④ 全形冒號也收", "風險低" in r.stdout, r.stdout[-600:])
    _sg_plan2(kg, "戊", ["- [S1] 系統應回 200 [test:t_red]"], excl=["**已排除:金流:** 這份計劃不碰任何收費或扣款的流程", "**已排除:對外送出:** 不寄信不推播不呼叫外部服務", "**已排除:不可逆:** 只改本機檔案,改壞了重跑一次就回來", "**已排除:守衛面:** 不碰任何閘或掛鉤的判定"])
    r = run(kg, "spec-gate", "Projects/戊_計劃")
    rec = [x for x in _sg_records(kg) if x.get("loop") == "戊"]
    check("⑤ 粗體寫法也收,理由不帶星號", r.returncode == 0 and rec and all("*" not in v for v in rec[0]["exclusions"].values()), (r.stdout[-300:], rec[:1]))


def t_spec_gate_twoway_accepts_manual():
    """[雙向門放行 S3](Enzo 2026-09-17 裁「小改動不至於要綁測試」)風險低收 [manual:]:有測試的條款照跑紅綠,靠人的不判;
    一支測試都沒有 → 照樣放行,留痕標 manual_only 與小改動規則版本,並印小改動閘的條件。"""
    d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "tw3")
    _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:t_red]", "- [S2] 系統應好看 [manual:人工看一眼畫面]"])
    r = run(kg, "spec-gate", "Projects/甲_計劃")
    rec = [x for x in _sg_records(kg) if x.get("loop") == "甲"]
    check("① 混合:rc0 PASS,留痕 n_manual=1、manual_only=False", r.returncode == 0 and "PASS(風險低)" in r.stdout and rec and rec[0].get("n_manual") == 1 and rec[0].get("manual_only") is False, r.stdout[-400:])
    _sg_plan2(kg, "乙", ["- [S1] 按鈕應改成藍色 [manual:人工開畫面看]", "- [S2] 間距應加大 [manual:人工比對截圖]"])
    r = run(kg, "spec-gate", "Projects/乙_計劃")
    rec = [x for x in _sg_records(kg) if x.get("loop") == "乙"]
    check("② 全靠人:rc0 PASS、印小改動閘條件,留痕 manual_only=True 帶規則版本", r.returncode == 0 and "小改動閘" in r.stdout and rec and rec[0].get("manual_only") is True and isinstance(rec[0].get("small_change_rule"), int), r.stdout[-500:] + str(rec[:1]))
    _sg_plan2(kg, "丙", ["- [S1] 系統應回 200 [test:t_green] [keeps]"])
    r = run(kg, "spec-gate", "Projects/丙_計劃")
    check("③ 全部 keeps 仍擋", r.returncode == 1 and "至少一條" in r.stdout, r.stdout[-400:])


def _sc_setup(tag, extra_links="", home_tags="", setup_rc=0):
    """小改動閘 fixture:Home 管 tests/test_x.py;全靠人的風險低計劃落在 Home;放行、提交。
    setup_rc:落點掛風險標籤時計劃判風險高,沒附預期值表會被規格閘擋(rc 1),由呼叫端講明。"""
    d, kg = _mk_spec_gate_repo(mkvault().parent.parent / tag)
    (kg / "Systems").mkdir(exist_ok=True)
    (kg / "Systems" / "Home.md").write_text("---\ntype: system\nstatus: doing\nabout_code:\n  - tests/test_x.py\n" + home_tags + "summary: |-\n  FLOW:x\n---\n# Home\n", encoding="utf-8")
    p = kg / "Projects" / "甲_計劃.md"
    p.write_text("---\ntype: project\nstatus: doing\nlands_in:\n  - Systems/Home\n" + extra_links + "---\n# 甲\n\n- [S1] 按鈕應改成藍色 [manual:人工開畫面看]\n\n## 實務隱患\n"
                 + "\n".join("- " + x for x in _SG_EXCL_ALL) + "\n" + _SG_ROLLBACK, encoding="utf-8")
    run(kg, "spec-gate", "Projects/甲_計劃", expect_rc=setup_rc)
    _sg_commit(d, "plan")
    return d, kg, p


def t_prepush_small_change_gate():
    """[雙向門放行 S27] 全靠人驗的風險低計劃,推送時走小改動閘:擴散(檔數/目錄/落點內)、相對量、歷史(風險標籤/裁判檔/近期逃逸)、目的(修 bug)。
    翻紅釘:把 _small_change_check 的任一維度拿掉 → 對應案例翻紅。"""
    d, kg, p = _sc_setup("sc1")
    tx = d / "tests" / "test_x.py"
    tx.write_text(tx.read_text() + "\n# 小改一行\n"); _sg_commit(d, "small")
    r = run(kg, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d))
    check("① 一支檔一行、在落點內 → 過", r.returncode == 0 and "小改動閘" in r.stdout, r.stdout[-400:])
    (d / "src").mkdir(); (d / "src" / "other.py").write_text("x = 1\n"); tx.write_text(tx.read_text() + "\n# 再一行\n"); _sg_commit(d, "outside")
    r = run(kg, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d))
    check("② 同一次改動碰到落點外的檔 → 擋、說落點外(只碰落點外的提交對不回這份計劃,本來就不是它的候選)", r.returncode == 1 and "落點外" in r.stdout and "src/other.py" in r.stdout, r.stdout[-500:])
    tx.write_text(tx.read_text() + "".join(f"\n# pad {i}" for i in range(400))); _sg_commit(d, "big")
    r = run(kg, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d))
    check("③ 一支檔改 400 行(原本十幾行)→ 擋、說相對量", r.returncode == 1 and "相對量" in r.stdout, r.stdout[-500:])
    (d / "scripts").mkdir(exist_ok=True); (d / "scripts" / "hooks").mkdir(exist_ok=True); (d / "scripts" / "hooks" / "pre-push").write_text("#!/bin/sh\n"); tx.write_text(tx.read_text() + "\n# 又一行\n"); _sg_commit(d, "hook")
    r = run(kg, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d))
    check("④ 碰到 hook → 擋、說裁判檔", r.returncode == 1 and "裁判檔" in r.stdout, r.stdout[-500:])
    d2, kg2, p2 = _sc_setup("sc2", home_tags="tags:\n  - risk/守衛面\n", setup_rc=1)
    r = run(kg2, "spec-gate", "Projects/甲_計劃", "--no-run")
    check("⑤ 落點掛風險標籤 → 門本來就判單向,不會走到小改動閘", "[spec-gate] 計劃風險: 高" in r.stdout, r.stdout[-300:])
    d3, kg3, p3 = _sc_setup("sc3")
    (kg3 / "Issues").mkdir(exist_ok=True); (kg3 / "Issues" / "壞了.md").write_text("---\ntype: issue\nstatus: open\n---\n# 壞了\n", encoding="utf-8")
    p3.write_text(p3.read_text(encoding="utf-8").replace("# 甲\n", "# 甲\n\n修 [[Issues/壞了]]。\n"), encoding="utf-8")
    run(kg3, "spec-gate", "Projects/甲_計劃", expect_rc=0); _sg_commit(d3, "plan links issue")
    tx3 = d3 / "tests" / "test_x.py"; tx3.write_text(tx3.read_text() + "\n# fix\n"); _sg_commit(d3, "fix")
    r = run(kg3, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d3))
    check("⑥ 計劃連到 Issues(修 bug)→ 擋、說目的", r.returncode == 1 and "目的" in r.stdout, r.stdout[-500:])
    # 代碼審 r1 折入:改名、二進位檔、跨時區逃逸時間戳
    import subprocess as _sp, json as _j
    d4, kg4, p4 = _sc_setup("sc4")
    (kg4 / "Systems" / "Home.md").write_text((kg4 / "Systems" / "Home.md").read_text(encoding="utf-8").replace("  - tests/test_x.py\n", "  - tests/test_x.py\n  - tests/test_y.py\n"), encoding="utf-8")
    _sg_commit(d4, "home lists new name")
    _sp.run(["git", "-C", str(d4), "mv", "tests/test_x.py", "tests/test_y.py"]); (d4 / "tests" / "test_y.py").write_text((d4 / "tests" / "test_y.py").read_text() + "\n# 改名後加一行\n"); _sg_commit(d4, "rename")
    r = run(kg4, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d4))
    check("⑦ 改名+一行、新名在落點內 → 過(numstat 用 --no-renames 才不會印成 {a => b})", r.returncode == 0 and "小改動閘" in r.stdout, r.stdout[-500:])
    (d4 / "tests" / "pic.png").write_bytes(b"\x89PNG\r\n\x1a\n" + bytes(range(256)) * 4); (d4 / "tests" / "test_y.py").write_text((d4 / "tests" / "test_y.py").read_text() + "\n# 又一行\n"); _sg_commit(d4, "binary")
    (kg4 / "Systems" / "Home.md").write_text((kg4 / "Systems" / "Home.md").read_text(encoding="utf-8").replace("  - tests/test_y.py\n", "  - tests/test_y.py\n  - tests/pic.png\n"), encoding="utf-8")
    r = run(kg4, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d4))
    check("⑧ 二進位檔即使在落點內 → 算不出量、擋", r.returncode == 1 and "二進位" in r.stdout, r.stdout[-500:])
    d5, kg5, p5 = _sc_setup("sc5")
    import datetime as _dtm
    recent_utc = (_dtm.datetime.now(_dtm.timezone.utc) - _dtm.timedelta(days=3)).isoformat(timespec="seconds")
    with open(kg5.parent / ".escape-log.jsonl", "a", encoding="utf-8") as f:
        f.write(_j.dumps({"ts": recent_utc, "token": "ESC-tz", "loop": "甲", "stage": "CI", "severity": "major", "desc": "x", "plan": "Projects/甲_計劃.md", "plan_risk": "low"}, ensure_ascii=False) + "\n")
    tx5 = d5 / "tests" / "test_x.py"; tx5.write_text(tx5.read_text() + "\n# 一行\n"); _sg_commit(d5, "small")
    r = run(kg5, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d5))
    check("⑨ 逃逸帳用 UTC 寫的三天前那筆也算近期 → 擋、說歷史(時間戳換算後比,不是字串比)", r.returncode == 1 and "逃逸" in r.stdout, r.stdout[-500:])
    # r2 折入:純改名的大檔、JSON 大改動
    d6, kg6, p6 = _sc_setup("sc6")
    big = d6 / "tests" / "big.py"; big.write_text("".join(f"x{i} = {i}\n" for i in range(400))); _sg_commit(d6, "big file")
    (kg6 / "Systems" / "Home.md").write_text((kg6 / "Systems" / "Home.md").read_text(encoding="utf-8").replace("  - tests/test_x.py\n", "  - tests/test_x.py\n  - tests/big2.py\n  - tests/data.json\n"), encoding="utf-8")
    _sp.run(["git", "-C", str(d6), "mv", "tests/big.py", "tests/big2.py"]); tx6 = d6 / "tests" / "test_x.py"; tx6.write_text(tx6.read_text() + "\n# 一行\n"); _sg_commit(d6, "pure rename")
    r = run(kg6, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d6))
    check("⑩ 純改名 400 行的檔(內容不動)→ 不算改動量,過", r.returncode == 0 and "小改動閘" in r.stdout, r.stdout[-500:])
    (d6 / "tests" / "data.json").write_text("[\n" + ",\n".join(f'  {{"i": {i}}}' for i in range(2000)) + "\n]\n"); tx6.write_text(tx6.read_text() + "\n# 再一行\n"); _sg_commit(d6, "json big")
    r = run(kg6, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d6))
    check("⑪ JSON 檔(在落點內)整支新增上千元素 → 照量,新增檔沒有原本行數且 >300 行 → 擋", r.returncode == 1 and "相對量" in r.stdout and "data.json" in r.stdout, r.stdout[-500:])
    # r3 折入:搬進卷證目錄不豁免;改名+大改用舊路徑查原本行數
    d7, kg7, p7 = _sc_setup("sc7")
    (d7 / "governance" / "replay").mkdir(parents=True, exist_ok=True)
    _sp.run(["git", "-C", str(d7), "mv", "tests/run.py", "governance/replay/run.py"]); tx7 = d7 / "tests" / "test_x.py"; tx7.write_text(tx7.read_text() + "\n# 一行\n"); _sg_commit(d7, "hide into evidence dir")
    r = run(kg7, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d7))
    check("⑫ 程式檔搬進卷證目錄 → 不豁免,落點外擋", r.returncode == 1 and "落點外" in r.stdout and "governance/replay/run.py" in r.stdout, r.stdout[-500:])
    d8, kg8, p8 = _sc_setup("sc8")
    big8 = d8 / "tests" / "big.py"; big8.write_text("".join(f"x{i} = {i}\n" for i in range(2000))); _sg_commit(d8, "big")
    (kg8 / "Systems" / "Home.md").write_text((kg8 / "Systems" / "Home.md").read_text(encoding="utf-8").replace("  - tests/test_x.py\n", "  - tests/test_x.py\n  - tests/big2.py\n"), encoding="utf-8")
    _sp.run(["git", "-C", str(d8), "mv", "tests/big.py", "tests/big2.py"]); b2 = d8 / "tests" / "big2.py"; b2.write_text(b2.read_text() + "".join(f"y{i} = {i}\n" for i in range(350))); tx8 = d8 / "tests" / "test_x.py"; tx8.write_text(tx8.read_text() + "\n# 一行\n"); _sg_commit(d8, "rename + 350 lines")
    r = run(kg8, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d8))
    check("⑬ 改名+加 350 行(原本 2000 行=17.5% ≤ 20%)→ 用舊路徑查到原本行數、過", r.returncode == 0 and "小改動閘" in r.stdout, r.stdout[-500:])


def t_spec_gate_twoway_pass_each_red():
    """[雙向門放行 S4] 風險低:至少一條、測試都存在且名字互不相同、沒標 keeps 的每一條都紅 → 放行、審查帳留 kind=spec-gate。
    翻紅釘:把「每條各自紅」改成「至少一支紅」→ t_spec_gate_green_new_clause_rejected ① 翻紅。"""
    d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "tw4")
    # 「送出」在四類關鍵字表裡(對外送出),寫進條款就會被判風險高——這是「預設單向」的真實代價,條款措辭要避開
    _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:t_red]", "- [S2] 當按下儲存,系統應存檔 [test:t_red2]"])
    r = run(kg, "spec-gate", "Projects/甲_計劃")
    check("① rc0 並印 PASS(風險低)", r.returncode == 0 and "PASS(風險低)" in r.stdout and "不派審" in r.stdout, r.stdout[-800:])
    recs = _sg_records(kg)
    check("② 審查帳有一筆 kind=spec-gate、door=two-way、loop=甲、tests 兩支", len(recs) == 1 and recs[0].get("plan_risk") == "low" and recs[0].get("loop") == "甲" and sorted(recs[0].get("tests") or []) == ["t_red", "t_red2"], str(recs)[:400])


def t_spec_gate_green_new_clause_rejected():
    """[雙向門放行 S5] 風險低:沒標 keeps 的條款其測試是綠的 → 拒絕放行並說是哪一條。"""
    d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "tw5")
    _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:t_red]", "- [S2] 系統應存檔 [test:t_green]"])
    r = run(kg, "spec-gate", "Projects/甲_計劃")
    check("① rc1、點名 S2 綠", r.returncode == 1 and "S2" in r.stdout and "綠" in r.stdout and "PASS(風險低)" not in r.stdout, r.stdout[-800:])
    check("② 沒放行就沒留痕", _sg_records(kg) == [], str(_sg_records(kg)))


def t_spec_gate_twoway_unique_tests():
    """[雙向門放行 S18] 風險低:兩條綁同一支測試 → 擋下(十條全綁同一支也能過「全部存在」——r1 邊界席)。"""
    d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "tw18")
    _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:t_red]", "- [S2] 系統應存檔 [test:t_red]"])
    r = run(kg, "spec-gate", "Projects/甲_計劃", "--no-run")
    check("① rc1、說測試名要互不相同", r.returncode == 1 and "t_red" in r.stdout and ("互不相同" in r.stdout or "重複" in r.stdout), r.stdout[-600:])


def t_spec_gate_twoway_weak_blocks():
    """[雙向門放行 S19] 風險低:弱證據(0 支/多支/被跳過)不算紅 → 擋下;懸空(測試不存在)也擋。"""
    d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "tw19")
    for nm, tn in (("甲", "t_zero"), ("乙", "t_multi"), ("丙", "t_skip")):
        _sg_plan2(kg, nm, [f"- [S1] 系統應回 200 [test:{tn}]"])
        r = run(kg, "spec-gate", f"Projects/{nm}_計劃")
        check(f"① {tn} → rc1 弱證據不放行", r.returncode == 1 and "弱證據" in r.stdout and "PASS(風險低)" not in r.stdout, r.stdout[-600:])
    _sg_plan2(kg, "丁", ["- [S1] 系統應回 200 [test:t_nope]"])
    r = run(kg, "spec-gate", "Projects/丁_計劃", "--no-run")
    check("② 測試不存在 → 風險低擋下(風險高只提醒)", r.returncode == 1 and "t_nope" in r.stdout, r.stdout[-600:])


def t_spec_gate_keeps_bypass_rejected():
    """[雙向門放行 S15] 全標 keeps → 擋;計劃沒進 git 歷史 → keeps 驗不了擋;keeps 的測試在計劃建立前的樹裡不存在 → 擋;
    既存且綠 + 新條款紅 → 放行;[Keeps] 變體當沒標(綠就擋)並提示。"""
    import subprocess as _sp
    d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "tw15")
    _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:t_green] [keeps]", "- [S2] 系統應存檔 [test:t_green2] [keeps]"])
    r = run(kg, "spec-gate", "Projects/甲_計劃")
    check("① 全標 keeps → rc1、說至少一條新行為", r.returncode == 1 and "keeps" in r.stdout and "至少一條" in r.stdout, r.stdout[-600:])
    _sg_plan2(kg, "乙", ["- [S1] 系統應回 200 [test:t_green] [keeps]", "- [S2] 系統應存檔 [test:t_red]"])
    r = run(kg, "spec-gate", "Projects/乙_計劃")
    check("② 計劃還沒進 git 歷史 → rc1 說 keeps 驗不了", r.returncode == 1 and "git" in r.stdout and "keeps" in r.stdout, r.stdout[-600:])
    _sg_commit(d, "plan 乙")
    r = run(kg, "spec-gate", "Projects/乙_計劃")
    check("③ 進了歷史、t_green 在計劃建立前就存在且綠 → 放行", r.returncode == 0 and "PASS(風險低)" in r.stdout, r.stdout[-800:])
    tx = d / "tests" / "test_x.py"
    tx.write_text(tx.read_text() + "\ndef t_fresh():\n    pass\n")
    rp = d / "tests" / "run.py"
    rp.write_text(rp.read_text().replace("'t_zero':", "'t_fresh': (1, '1 passed, 0 failed', 0), 't_zero':"))
    _sg_plan2(kg, "丙", ["- [S1] 系統應回 200 [test:t_fresh] [keeps]", "- [S2] 系統應存檔 [test:t_red]"])
    _sg_commit(d, "plan 丙 + fresh test")
    r = run(kg, "spec-gate", "Projects/丙_計劃")
    check("④ keeps 的測試是跟計劃同一批才出現的 → rc1 說它在計劃建立前不存在", r.returncode == 1 and "t_fresh" in r.stdout and "建立前" in r.stdout, r.stdout[-600:])
    _sg_plan2(kg, "丁", ["- [S1] 系統應回 200 [test:t_green] [Keeps]", "- [S2] 系統應存檔 [test:t_red]"])
    _sg_commit(d, "plan 丁")
    r = run(kg, "spec-gate", "Projects/丁_計劃")
    check("⑤ [Keeps] 變體當沒標 → 綠的 S1 被擋、並提示疑似 keeps 變體", r.returncode == 1 and "S1" in r.stdout and "變體" in r.stdout, r.stdout[-600:])


def t_spec_gate_records_exclusions():
    """[雙向門放行 S7] 雙向門放行留痕帶四行已排除理由、全部測試名、條款區塊指紋、門判定規則版本(=程式常數)。"""
    d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "tw7")
    _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:t_red]"])
    run(kg, "spec-gate", "Projects/甲_計劃", expect_rc=0)
    rec = _sg_records(kg)[0]
    ex = rec.get("exclusions") or {}
    check("① 四類理由都在", sorted(ex) == ["不可逆", "守衛面", "對外送出", "金流"] and "收費" in ex["金流"], str(rec)[:500])
    check("② 測試清單、指紋、規則版本、計劃路徑", rec.get("tests") == ["t_red"] and len(str(rec.get("clause_sha", ""))) == 64 and isinstance(rec.get("door_rule"), int) and rec.get("plan", "").endswith("甲_計劃.md"), str(rec)[:500])
    r = run(kg, "spec-gate", "--door-rule")
    check("③ 留痕的 door_rule 等於程式常數", f"door_rule={rec.get('door_rule')}" in r.stdout, r.stdout)


def t_door_rule_version_pin():
    """[雙向門放行 S17] 門判定規則的輸入(四類關鍵字表、已排除行規則、合約行掃描)指紋釘死:改了任一支卻沒 bump 常數 → 這裡翻紅。
    ★改到規則要做的事★:把 _DOOR_RULE_VERSION +1,再把下面的指紋換成新的(lumos spec-gate --door-rule 印)。"""
    r = run(mkvault(), "spec-gate", "--door-rule")
    check("① 版本與輸入指紋跟釘住的一致", r.returncode == 0 and "door_rule=18 " in r.stdout and "inputs_sha=576a393171be2305e44f651c3c5838f941f7996feec2c25ea6c5ea4e89617632" in r.stdout, r.stdout)


# ── 前端知識與風險詞 做法 9(d1):「送出」的前端語境與 PAYMENT 調整參數識別字例外 ──
# 判準來源:計劃 Projects/前端知識與風險詞_計劃 做法 9 列的「照算/不算」例句(設計審 r1 正確性、邊界、整合三席的失敗情境)。

def _fe_door_classes(line):
    """一行計劃文字經門的關鍵字掃描,回命中的類中文名集合。"""
    m = _load_lumos_inproc()
    return {cls for _no, cls, _w, _v in m._door_keyword_hits(line)}


def t_door_keyword_caps_identifier_payment_exempt():
    """[前端知識與風險詞 S36] 全大寫識別字以調整參數結尾的 PAYMENT 不算金流。對照:同一行另寫「金流」照算。"""
    for s in ("ORDER_PAYMENT_TIMEOUT", "環境變數 PAYMENT_TIMEOUT 設 300", "ORDER_PAYMENT_RETRY_COUNT"):
        check(f"①「{s}」不回金流", "金流" not in _fe_door_classes(s), str(_fe_door_classes(s)))
    check("②對照:同一行寫金流照算", "金流" in _fe_door_classes("ORDER_PAYMENT_TIMEOUT 是金流逾時"), "")


def t_door_keyword_payment_api_key_still_hits():
    """[前端知識與風險詞 S37] 接金流的設定名照算(設計審 r1 三席:緊貼底線就不算會放掉這些)。"""
    for s in ("PAYMENT_API_KEY", "新增 PAYMENT_GATEWAY_URL", "PAYMENT_SECRET", "MY_PAYMENT_ENABLED", "PAYMENT_TIMEOUT_URL"):
        check(f"①「{s}」照回金流", "金流" in _fe_door_classes(s), str(_fe_door_classes(s)))


def t_door_keyword_enable_payment_still_hits():
    """[前端知識與風險詞 S38] PAYMENT 在識別字結尾(後面沒有參數尾碼)照算。"""
    for s in ("ENABLE_PAYMENT", "order_PAYMENT"):
        check(f"①「{s}」照回金流", "金流" in _fe_door_classes(s), str(_fe_door_classes(s)))


def t_door_keyword_payment_lowercase_identifier_still_hits():
    """[前端知識與風險詞 S39] 小寫、混合大小寫、單獨大寫、中文句子裡的 payment 照算——例外只認全大寫。"""
    for s in ("payment_service", "payment_timeout", "Payment_Gateway", "PAYMENT 流程", "串接 payment"):
        check(f"①「{s}」照回金流", "金流" in _fe_door_classes(s), str(_fe_door_classes(s)))


def t_pitfalls_check_shares_send_exemption():
    """[前端知識與風險詞 S40] pitfalls --check 跟門用同一張詞表:PAYMENT 參數名例外兩條路一樣;「送出」兩條路都照算
    (代碼審 r3 撤回送出的前端例外後,名字沿用、只留共用詞表這件事)。"""
    m = _load_lumos_inproc()
    check("① ORDER_PAYMENT_TIMEOUT 不含 payment、PAYMENT_API_KEY 含", "payment" not in m._pitfall_scan_classes("ORDER_PAYMENT_TIMEOUT")
          and "payment" in m._pitfall_scan_classes("PAYMENT_API_KEY"), "")
    check("② 「請求送出時刻記錄」兩條路都算對外送出", "external-send" in m._pitfall_scan_classes("請求送出時刻記錄")
          and "對外送出" in _fe_door_classes("請求送出時刻記錄"), "")


def t_spec_gate_push_stale_lists_rule_13():
    """[前端知識與風險詞 S42] 留痕記的是版本 12、現在判成風險高時,「較舊的門判定規則」訊息列出版本 13 的規則變化。"""
    import json as _j
    d, kg, p = _sg_push_setup("fe13a")
    (d / "tests" / "flip.ok").write_text("")
    led = kg.parent / ".canary-log.jsonl"
    rows = led.read_text(encoding="utf-8").splitlines()
    i = max(k for k, x in enumerate(rows) if x.strip() and _j.loads(x).get("kind") == "spec-gate")
    rows[i] = _j.dumps(dict(_j.loads(rows[i]), door_rule=12), ensure_ascii=False)
    led.write_text("\n".join(rows) + "\n", encoding="utf-8")
    p.write_text(p.read_text(encoding="utf-8") + "\n範例:`stripe` 只是舉例。\n", encoding="utf-8")
    _sg_commit(d, "inline word")
    r = _ng_push(kg, d)
    ln = next((x for x in r.stdout.splitlines() if "現在判成風險高" in x), "")
    check("① 判高、講留痕用的是較舊的門判定規則(版本 12)、列出版本 13", r.returncode == 1 and "較舊的門判定規則(版本 12)" in ln and "版本 13 起" in ln, r.stdout[-700:])


# ── 前端知識與風險詞 做法 1 到 3:前端字樣只多列提醒(需求風險面的 role 為 frontend 那幾列) ──

_FE_FACET_IDS = {"req-fe-states", "req-fe-device", "arch-fe-clock", "arch-fe-stale", "arch-fe-origin", "arch-fe-poll",
                 "impl-fe-race", "impl-fe-lifecycle", "impl-fe-idem", "perf-fe-budget"}


def _fe_plan(tag, body):
    """寫一份暫存計劃(足夠長、兩節以上,免得計劃模式回退全文時印警告),回路徑。"""
    d = Path(tempfile.mkdtemp(prefix=f"gctl-fe-{tag}-"))
    p = d / "甲_計劃.md"
    p.write_text("---\ntype: project\nstatus: todo\n---\n# 甲_計劃\n\n## 做法\n\n" + body + "\n\n"
                 + "## 驗收條款\n\n- [S1] 當輸入合法時,系統應回傳結果。[test: t_x]\n\n" + "說明文字。" * 60 + "\n", encoding="utf-8")
    return p


def _fe_pf(*args):
    return subprocess.run([sys.executable, GRAPHCTL, "pitfalls", *[str(a) for a in args]], capture_output=True, text=True)


def _fe_ids(out):
    import re
    return {i for i in re.findall(r"\[([a-z]+(?:-[a-z0-9]+)+)\]", out)}


def t_pitfalls_stage_frontend_facets_listed():
    """[前端知識與風險詞 S1] 計劃提到 .tsx → --stage 需求列 req-fe-states、req-fe-device。"""
    r = _fe_pf("--stage", "需求", _fe_plan("s1", "改 src/App.tsx 的下單按鈕。"))
    check("① 列出 req-fe-states 與 req-fe-device", r.returncode == 0 and {"req-fe-states", "req-fe-device"} <= _fe_ids(r.stdout), r.stdout[-600:])


def t_pitfalls_stage_no_frontend_facets_for_backend_plan():
    """[前端知識與風險詞 S2] 沒有任何前端字樣的後端計劃 → 不列任何 role 為 frontend 的面(每個階段都看)。"""
    p = _fe_plan("s2", "新增 GET /orders API,資料表加 status 欄位,改 OrderService.kt。")
    for st in ("需求", "架構", "實作", "驗證", "效能", "交付"):
        r = _fe_pf("--stage", st, p)
        check(f"① {st}:不列前端面", r.returncode == 0 and not (_fe_ids(r.stdout) & _FE_FACET_IDS), r.stdout[-400:])


def t_pitfalls_stage_frontend_arch_facets():
    """[前端知識與風險詞 S3] 計劃提到 React → --stage 架構列四項前端面。"""
    r = _fe_pf("--stage", "架構", _fe_plan("s3", "畫面用 React 寫。"))
    check("① 列出 arch-fe-clock/stale/origin/poll", {"arch-fe-clock", "arch-fe-stale", "arch-fe-origin", "arch-fe-poll"} <= _fe_ids(r.stdout), r.stdout[-600:])


def t_pitfalls_stage_frontend_impl_facets():
    """[前端知識與風險詞 S4] 計劃提到「前端」→ --stage 實作列三項,lifecycle 題目含 StrictMode。"""
    r = _fe_pf("--stage", "實作", _fe_plan("s4", "這次只改前端的下單頁。"))
    check("① 列出 impl-fe-race/lifecycle/idem", {"impl-fe-race", "impl-fe-lifecycle", "impl-fe-idem"} <= _fe_ids(r.stdout), r.stdout[-600:])
    ln = next((x for x in r.stdout.splitlines() if "[impl-fe-lifecycle]" in x), "")
    check("② impl-fe-lifecycle 題目含 StrictMode", "StrictMode" in ln, ln)


def t_pitfalls_stage_frontend_perf_facet():
    """[前端知識與風險詞 S5] 計劃提到 .vue → --stage 效能列 perf-fe-budget。"""
    r = _fe_pf("--stage", "效能", _fe_plan("s5", "改 Order.vue。"))
    check("① 列出 perf-fe-budget", "perf-fe-budget" in _fe_ids(r.stdout), r.stdout[-600:])


def t_pitfalls_stage_frontend_when_case_insensitive():
    """[前端知識與風險詞 S6] 全小寫的 react-query、vite.config 也算(設計審 r1 邊界 F7);「reactive」不算(詞界)。"""
    for body in ("資料層換成 react-query。", "調整 vite.config 的代理。"):
        r = _fe_pf("--stage", "需求", _fe_plan("s6", body))
        check(f"①「{body}」列出 req-fe-states", "req-fe-states" in _fe_ids(r.stdout), r.stdout[-400:])
    r = _fe_pf("--stage", "需求", _fe_plan("s6b", "後端改成 reactive streams。"))
    check("② 對照:reactive 不算前端", "req-fe-states" not in _fe_ids(r.stdout), r.stdout[-400:])


def t_pitfalls_stage_infra_facet():
    """[前端知識與風險詞 S7] 「E2E 測試腳本要起後端」(大寫 E2E)→ --stage 驗證列 verify-infra-script;docker-compose 也算;沒提到不列。"""
    for body in ("E2E 測試腳本要起後端。", "用 docker-compose 起資料庫。"):
        r = _fe_pf("--stage", "驗證", _fe_plan("s7", body))
        check(f"①「{body}」列出 verify-infra-script", "verify-infra-script" in _fe_ids(r.stdout), r.stdout[-400:])
    r = _fe_pf("--stage", "驗證", _fe_plan("s7b", "只改 API 回應格式。"))
    check("② 對照:沒提到就不列", "verify-infra-script" not in _fe_ids(r.stdout), r.stdout[-400:])


def t_pitfalls_frontend_three_entries_agree():
    """[前端知識與風險詞 S8] 前端字樣只在行內程式碼裡(`src/App.tsx`)→ --stage、計劃模式、--check 三個入口都判成有(都比全文,不是剝過的 corpus)。"""
    p = _fe_plan("s8", "改 `src/App.tsx`。\n\n## 實務隱患\n\n無。")
    a = _fe_pf("--stage", "需求", p)
    b = _fe_pf(p)
    c = _fe_pf(p, "--check")
    check("① --stage 列前端面", "req-fe-states" in _fe_ids(a.stdout), a.stdout[-300:])
    check("② 計劃模式有前端面段", "前端面" in b.stdout and "req-fe-states" in _fe_ids(b.stdout), b.stdout[-300:])
    check("③ --check 印前端提醒", "提醒:計劃提到前端字樣" in c.stdout, c.stdout[-300:])


def t_pitfalls_spec_mode_lists_frontend_facets():
    """[前端知識與風險詞 S9] 計劃模式對提到前端的計劃多一段「前端面」,列出全部十個前端題號;後端計劃沒有這段。"""
    r = _fe_pf(_fe_plan("s9", "下單頁用 React。"))
    check("① 有前端面段、十個題號都在", "前端面(" in r.stdout and _FE_FACET_IDS <= _fe_ids(r.stdout), r.stdout[-900:])
    r2 = _fe_pf(_fe_plan("s9b", "改 OrderService.kt。"))
    check("② 對照:後端計劃沒有前端面段", "前端面(" not in r2.stdout, r2.stdout[-300:])


def t_pitfalls_spec_json_frontend_facets():
    """[前端知識與風險詞 S10] 計劃模式 --json 對提到前端的計劃多 frontend_facets 鍵、整份可解析;後端計劃沒有這個鍵。--stage --json 的前端列帶 role。"""
    import json as _j
    r = _fe_pf(_fe_plan("s10", "下單頁用 React。"), "--json")
    try:
        d = _j.loads(r.stdout)
    except ValueError:
        d = None
    check("① 合法 JSON、frontend_facets 十列", isinstance(d, dict) and {f["id"] for f in d.get("frontend_facets", [])} == _FE_FACET_IDS, r.stdout[-400:])
    r2 = _fe_pf(_fe_plan("s10b", "改 OrderService.kt。"), "--json")
    check("② 對照:後端計劃沒有 frontend_facets", "frontend_facets" not in _j.loads(r2.stdout), r2.stdout[-300:])
    r3 = _fe_pf("--stage", "實作", _fe_plan("s10c", "下單頁用 React。"), "--json")
    d3 = _j.loads(r3.stdout)
    check("③ --stage --json 的前端列帶 role=frontend", any(f.get("role") == "frontend" and f["id"] == "impl-fe-race" for f in d3["facets"]), r3.stdout[-300:])


def t_pitfalls_check_frontend_hint_keeps_rc():
    """[前端知識與風險詞 S11] --check 對提到前端、有實務隱患節的計劃:多一行「提醒:」開頭的前端提醒、不寫「這份計劃是前端」、rc 0;後端計劃沒有提醒。"""
    r = _fe_pf(_fe_plan("s11", "下單頁用 React,送出訂單給客戶。\n\n## 實務隱患\n\n無。"), "--check")
    hint = [x for x in r.stdout.splitlines() if "前端" in x]
    check("① rc 0、一行以「提醒:」開頭的前端提醒", r.returncode == 0 and len(hint) == 1 and hint[0].startswith("提醒:"), r.stdout)
    check("② 提醒不說「這份計劃是前端」、指到 §7.7〈前端補充〉", "這份計劃是前端" not in r.stdout and "前端補充" in r.stdout, r.stdout)
    r2 = _fe_pf(_fe_plan("s11b", "改 OrderService.kt,送出訂單給客戶。\n\n## 實務隱患\n\n無。"), "--check")
    check("③ 對照:後端計劃 rc 0 且沒有前端提醒", r2.returncode == 0 and "前端" not in r2.stdout, r2.stdout)


def t_pitfalls_check_fail_branch_frontend_hint():
    """[前端知識與風險詞 S12] --check 的 ✗ 那條路(命中風險類卻缺實務隱患節)也印前端提醒,rc 仍是 1。"""
    r = _fe_pf(_fe_plan("s12", "下單頁用 React,送出訂單給客戶。"), "--check")
    check("① rc 1、印 ✗ 也印前端提醒", r.returncode == 1 and "✗ pitfalls --check" in r.stdout and "提醒:計劃提到前端字樣" in r.stdout, r.stdout)


# ── 前端知識與風險詞 做法 6、7:本機基礎設施腳本題組(infra)與測試基礎設施路徑 ──
# 判準來源:計劃做法 6 的兩條觸發規則(看字串的放 when_raw;詞界與指令位置)、做法 7 的路徑樣式例子,示範 order-web 的 e2e 腳本寫法。

def _infra_hits(lines):
    m = _load_lumos_inproc()
    _app, meta = m._stack_applicability({"infra": list(lines)}, 300)
    return {r["id"] for r in meta.get("infra", []) if r["applicable"]}


def _infra_repo(d, files, pkg='{"dependencies": {"react": "^18"}}', vendored=None):
    """main 一個初始提交、feat 一個提交寫進 files({相對路徑: 內容});pkg 寫在根目錄的 package.json(None=不寫)。
    vendored={相對路徑: 內容}:放在初始提交、並寫安裝指紋(原封不動的工具自帶檔)。回 feat 的 sha。"""
    import json as _j, subprocess as _sp
    m = _load_lumos_inproc()

    def g(*a):
        return _sp.run(["git", *a], cwd=d, capture_output=True, text=True)
    g("init", "-q", "-b", "main")
    g("config", "user.email", "t@t.t")
    g("config", "user.name", "t")
    P = Path(d)
    (P / "README.md").write_text("init\n", encoding="utf-8")
    if pkg is not None:
        (P / "package.json").write_text(pkg, encoding="utf-8")
    for rel, body in (vendored or {}).items():
        (P / rel).parent.mkdir(parents=True, exist_ok=True)
        (P / rel).write_text(body, encoding="utf-8")
    if vendored:
        (P / ".lumos").mkdir(exist_ok=True)
        (P / m._VENDORED_MANIFEST).write_text(_j.dumps({"files": {k: m._vendored_digest(v.encode("utf-8")) for k, v in vendored.items()}}), encoding="utf-8")
    g("add", "-A")
    g("commit", "-qm", "init")
    g("checkout", "-q", "-b", "feat/x")
    for rel, body in files.items():
        (P / rel).parent.mkdir(parents=True, exist_ok=True)
        (P / rel).write_text(body, encoding="utf-8")
    g("add", "-A")
    g("commit", "-qm", "change")
    return g("rev-parse", "HEAD").stdout.strip()


def _infra_collect(d):
    m = _load_lumos_inproc()
    m._WORKTREE_TEXT_CACHE.clear()
    return m._pitfall_diff_collect("main..HEAD", d, no_lint=True)


def t_stack_key_e2e_path_is_infra():
    """[前端知識與風險詞 S16] React 依賴的前端專案:e2e/global-setup.ts 的棧別鍵是 infra(順序接錯、先走框架分流就紅);
    scripts/e2e.sh 也是 infra;對照:src/App.tsx 不是 infra。"""
    m = _load_lumos_inproc()
    with tempfile.TemporaryDirectory() as d:
        _infra_repo(d, {"e2e/global-setup.ts": "export default async () => {}\n"})
        m._WORKTREE_TEXT_CACHE.clear()
        check("① e2e/global-setup.ts → infra", m._stack_key_for_file("e2e/global-setup.ts", d) == "infra", str(m._stack_key_for_file("e2e/global-setup.ts", d)))
        check("② scripts/e2e.sh → infra", m._stack_key_for_file("scripts/e2e.sh", d) == "infra", "")
        check("③ 對照:src/App.tsx 不是 infra", m._stack_key_for_file("src/App.tsx", d) not in ("infra", None), str(m._stack_key_for_file("src/App.tsx", d)))


def t_infra_fetch_triggers_timeout_not_signal():
    """[前端知識與風險詞 S17] e2e 程式的 await fetch(url) → infra-timeout 亮、infra-signal 不亮(await 不是 wait);
    走 pitfalls --diff:適用題有 infra、沒有 vue-reactive。"""
    h = _infra_hits(["  const r = await fetch(url)"])
    check("① 單行:infra-timeout 亮、infra-signal 不亮", "infra-timeout" in h and "infra-signal" not in h, str(h))
    with tempfile.TemporaryDirectory() as d:
        _infra_repo(d, {"e2e/global-setup.ts": "export default async () => {\n  const r = await fetch(url)\n}\n"})
        data = _infra_collect(d)
        app = data.get("stack_questions_applicable") or {}
        meta = {r["id"] for r in (data.get("stack_questions_meta") or {}).get("infra", []) if r["applicable"]}
        check("② diff:infra 適用題含 infra-timeout、沒有 vue 題組", "infra-timeout" in meta and "vue" not in app, str(app)[:300])


def t_infra_shared_quoted_tmp_path():
    """[前端知識與風險詞 S18] 寫在引號裡的 /tmp/ 與 localhost:埠 → infra-shared 亮(字串觸發放 when_raw;設計審 r1 四席)。"""
    for ln in ('LOCK="/tmp/e2e.lock"', 'curl -sf "http://localhost:5173/health"', 'docker run --name "web-$X" pg'):
        check(f"①「{ln}」→ infra-shared", "infra-shared" in _infra_hits([ln]), str(_infra_hits([ln])))


def t_infra_pid_kill_command():
    """[前端知識與風險詞 S19] kill 帶引號的 pid、pid 檔寫在引號裡 → infra-pid 亮。"""
    for ln in ('kill "$(cat "$PIDFILE")"', 'PIDFILE="/tmp/e2e.pid"', 'if kill -0 "$PID"; then'):
        check(f"①「{ln}」→ infra-pid", "infra-pid" in _infra_hits([ln]), str(_infra_hits([ln])))


def t_infra_no_trigger_on_unrelated_shell_lines():
    """[前端知識與風險詞 S20] 只改輸出文字的 .sh 行 → 不亮任何 infra 題(詞界:updated 不中 date、steps 不中 ps)。"""
    lines = ['echo "steps updated"', "echo steps updated", 'printf "%s\\n" "$MSG"', "# kill the server later", "NAME=candidate"]
    check("① 無關行零觸發", not _infra_hits(lines), str(_infra_hits(lines)))


def t_infra_word_boundary_no_false_trigger():
    """[前端知識與風險詞 S21] e2e 程式裡的 await、skill、killed 不中 wait/kill:infra-signal、infra-pid 不亮。"""
    h = _infra_hits(["const skill = await page.goto(url)", "const killed = true", "await page.waitForSelector('#ok')"])
    check("① infra-signal、infra-pid 不亮", "infra-signal" not in h and "infra-pid" not in h, str(h))


def t_pitfalls_diff_e2e_sql_not_product_claim():
    """[前端知識與風險詞 S22] scripts/e2e.sh 的 INSERT INTO 造資料:claims 不含交易包裹題、分級不因它變 high。"""
    with tempfile.TemporaryDirectory() as d:
        _infra_repo(d, {"scripts/e2e.sh": "#!/bin/sh\npsql -c \"INSERT INTO orders VALUES (1)\"\n"})
        data = _infra_collect(d)
        qs = [c["question"] for c in data["claims"]]
        check("① 沒有交易包裹題、tier 不是 high", not any("交易包裹" in q for q in qs) and data["tier"] != "high", f"{qs} {data['tier']}")


def t_pitfalls_diff_plain_shell_sql_still_claimed():
    """[前端知識與風險詞 S23] 不在測試基礎設施樣式內的 scripts/deploy.sh 的 DELETE FROM:claims 照舊含交易包裹題。"""
    with tempfile.TemporaryDirectory() as d:
        _infra_repo(d, {"scripts/deploy.sh": "#!/bin/sh\npsql -c \"DELETE FROM orders WHERE id = 1\"\n"})
        data = _infra_collect(d)
        check("① 有交易包裹題、tier high", any("交易包裹" in c["question"] for c in data["claims"]) and data["tier"] == "high", str(data["claims"]))


def t_test_infra_path_skips_e2ee_source():
    """[前端知識與風險詞 S24] 端對端加密的產品檔(src/crypto/e2e.ts、lib/e2e_encryption.py)不算測試基礎設施:棧別鍵不是 infra,claims 照掃。"""
    m = _load_lumos_inproc()
    with tempfile.TemporaryDirectory() as d:
        _infra_repo(d, {"src/crypto/e2e.ts": "export const key = 1\n",
                        "lib/e2e_encryption.py": "import requests\nr = requests.get(url)\n"})
        m._WORKTREE_TEXT_CACHE.clear()
        check("① src/crypto/e2e.ts 不是 infra", m._stack_key_for_file("src/crypto/e2e.ts", d) != "infra", "")
        check("② lib/e2e_encryption.py 是 py", m._stack_key_for_file("lib/e2e_encryption.py", d) == "py", str(m._stack_key_for_file("lib/e2e_encryption.py", d)))
        data = _infra_collect(d)
        check("③ e2e_encryption.py 的 requests.get 照樣產生 claim", any(c["file"] == "lib/e2e_encryption.py" for c in data["claims"]), str(data["claims"]))


def t_test_infra_data_files_no_stack_key():
    """[前端知識與風險詞 S25] e2e 資料夾裡的資料檔(.json)沒有棧別鍵、不出棧別題,也不產生 claims;同資料夾的程式檔(.ts)才是 infra。
    (代碼審 r1 改:seeds、fixtures 資料夾不再特別處理,見 t_test_infra_path_tightened)"""
    m = _load_lumos_inproc()
    with tempfile.TemporaryDirectory() as d:
        _infra_repo(d, {"e2e/fixtures/data.json": "{\"sql\": \"DELETE FROM orders\"}\n", "e2e/fixtures/make.ts": "export const x = 1\n"})
        m._WORKTREE_TEXT_CACHE.clear()
        check("① e2e/fixtures/data.json → None", m._stack_key_for_file("e2e/fixtures/data.json", d) is None, str(m._stack_key_for_file("e2e/fixtures/data.json", d)))
        check("② 對照:e2e/fixtures/make.ts → infra", m._stack_key_for_file("e2e/fixtures/make.ts", d) == "infra", "")
        data = _infra_collect(d)
        check("③ diff 沒有 json 題組、資料檔不產生 claims", not any(c["file"] == "e2e/fixtures/data.json" for c in data["claims"])
              and set(data.get("stack_questions") or {}) <= {"infra"}, f"{list(data.get('stack_questions') or {})} {data['claims']}")


def t_disposition_gate_covers_infra_questions():
    """[前端知識與風險詞 S26] .sh 改動命中 infra 題、分支沒有表態記錄 → 表態閘擋下(d2:infra 題進推送前表態閘)。對照:只改 README 不擋。"""
    m = _load_lumos_inproc()
    with tempfile.TemporaryDirectory() as d:
        sha = _infra_repo(d, {"scripts/e2e.sh": "#!/bin/sh\nLOCK=\"/tmp/e2e.lock\"\nkill \"$(cat \"$PIDFILE\")\"\n"}, pkg=None)
        data = _infra_collect(d)
        out = m._dispositions_verdict(d, data, sha, "feat/x", sha, data["tier"])
        check("① 有 infra 適用題、沒有表態記錄 → 擋下", "infra" in (data.get("stack_questions_applicable") or {}) and out["blocked"]
              and any("表態記錄" in p for p in out["problems"]), str(out)[:400])
    with tempfile.TemporaryDirectory() as d:
        sha = _infra_repo(d, {"README.md": "改說明\n"}, pkg=None)
        data = _infra_collect(d)
        out = m._dispositions_verdict(d, data, sha, "feat/x", sha, data["tier"])
        check("② 對照:只改 README 不擋", not out["blocked"], str(out)[:300])


def t_arch_alignment_skips_vendored_siblings():
    """[前端知識與風險詞 S27] 消費專案改 scripts/e2e.sh,同資料夾有原封不動的工具自帶檔 graph-rename.sh 與自己的 build.sh:
    對照檔只列 build.sh,不列 graph-rename.sh。對照:自帶檔被專案改過(指紋對不上)就照列。"""
    with tempfile.TemporaryDirectory() as d:
        _infra_repo(d, {"scripts/e2e.sh": "#!/bin/sh\necho e2e\n"}, pkg=None,
                    vendored={"scripts/graph-rename.sh": "#!/bin/sh\necho tool\n", "scripts/build.sh.keep": ""})
        (Path(d) / "scripts" / "build.sh").write_text("#!/bin/sh\necho build\n", encoding="utf-8")
        data = _infra_collect(d)
        sib = ((data.get("arch_alignment") or {}).get("files") or {}).get("scripts/e2e.sh", [])
        check("① 對照檔有 build.sh、沒有 graph-rename.sh", "scripts/build.sh" in sib and "scripts/graph-rename.sh" not in sib, str(sib))
    with tempfile.TemporaryDirectory() as d:
        _infra_repo(d, {"scripts/e2e.sh": "#!/bin/sh\necho e2e\n", "scripts/graph-rename.sh": "#!/bin/sh\necho changed\n"}, pkg=None,
                    vendored={"scripts/graph-rename.sh": "#!/bin/sh\necho tool\n"})
        data = _infra_collect(d)
        sib = ((data.get("arch_alignment") or {}).get("files") or {}).get("scripts/e2e.sh", [])
        check("② 對照:被改過的自帶檔照列", "scripts/graph-rename.sh" in sib, str(data.get("arch_alignment"))[:300])


# ── 代碼審 code-前端知識與風險詞 r1 修正:判準來源=七席報告的失敗輸入(正確性、邊界、資源、通才、架構對齊、資安各席的條目) ──

def t_door_keyword_payment_suffix_each():
    """[前端知識與風險詞 S48] PAYMENT 只在緊接時間或重試參數尾碼時不算金流,每個尾碼各測一次;額度、次數、窗口、中間夾別的段照算
    (代碼審 r1 安2、邊3、通3、正6)。"""
    exempt = ["PAYMENT_TIMEOUT", "PAYMENT_TTL", "PAYMENT_DELAY", "PAYMENT_INTERVAL", "PAYMENT_SECONDS", "PAYMENT_SECS", "PAYMENT_SEC",
              "PAYMENT_MS", "PAYMENT_MINUTES", "PAYMENT_MINS", "PAYMENT_RETRIES", "PAYMENT_RETRY_COUNT", "PAYMENT_MAX_RETRIES",
              "PAYMENT_TIMEOUT_MS", "PAYMENT_DELAY_SECONDS", "ORDER_PAYMENT_TIMEOUT", "ORDER_PAYMENT_RETRY_COUNT"]
    for s in exempt:
        check(f"①「{s}」不回金流", "金流" not in _fe_door_classes(s), str(_fe_door_classes(s)))
    for s in ("PAYMENT_LIMIT", "PAYMENT_AMOUNT_LIMIT", "PAYMENT_DAILY_LIMIT", "PAYMENT_COUNT", "PAYMENT_ID_COUNT", "PAYMENT_WINDOW",
              "PAYMENT_GATEWAY_TIMEOUT", "PAYMENT_CHARGE_LIMIT", "MAX_PAYMENT_AMOUNT_LIMIT", "PAYMENT_TIMEOUTX"):
        check(f"②「{s}」照回金流", "金流" in _fe_door_classes(s), str(_fe_door_classes(s)))


def t_stack_key_plain_shell_is_infra():
    """[前端知識與風險詞 S49] 檔名不含 e2e 的一般 shell 腳本(scripts/setup.sh、deploy.sh)棧別鍵也是 infra——守 `.sh` 那條規則本身
    (代碼審 r1 正1 major:原本的測試都用 scripts/e2e.sh,拿掉 .sh 規則照綠)。"""
    m = _load_lumos_inproc()
    with tempfile.TemporaryDirectory() as d:
        for f in ("scripts/setup.sh", "deploy.sh", "tools/run-backend.sh"):
            check(f"① {f} → infra", m._stack_key_for_file(f, d) == "infra", str(m._stack_key_for_file(f, d)))


def t_test_infra_path_tightened():
    """[前端知識與風險詞 S50] 測試基礎設施路徑只認 e2e 資料夾(不在 src/ lib/ 底下)、.e2e. 檔名與 e2e 字樣的 .sh;seeds、fixtures 不再特別處理,
    樣式內非 infra 副檔名照原棧(代碼審 r1 安1、通2、邊4、整4)。"""
    m = _load_lumos_inproc()
    with tempfile.TemporaryDirectory() as d:
        _infra_repo(d, {"db/seeds/prod_cleanup.sql": "DELETE FROM users WHERE 1=1;\n",
                        "scripts/seed-prod.sh": "#!/bin/sh\npsql \"$PROD_URL\" -c \"DELETE FROM users\"\n",
                        "src/e2e/cipher.py": "import requests\nr = requests.get(url)\n"})
        m._WORKTREE_TEXT_CACHE.clear()

        def k(f):
            return m._stack_key_for_file(f, d)
        check("① src/e2e/cipher.py → py(產品程式裡的 e2e 資料夾不算)", k("src/e2e/cipher.py") == "py", str(k("src/e2e/cipher.py")))
        check("② lib/e2e/keys.kt、e2e/app/Main.kt → kt(非 infra 副檔名照原棧,不變 None)", k("lib/e2e/keys.kt") == "kt" and k("e2e/app/Main.kt") == "kt", f"{k('lib/e2e/keys.kt')} {k('e2e/app/Main.kt')}")
        check("③ db/seeds/x.sql → sql", k("db/seeds/x.sql") == "sql", str(k("db/seeds/x.sql")))
        check("④ 根目錄 tests/e2e/a.ts、apps/web/e2e/x.ts → infra", k("tests/e2e/a.ts") == "infra" and k("apps/web/e2e/x.ts") == "infra", f"{k('tests/e2e/a.ts')} {k('apps/web/e2e/x.ts')}")
        data = _infra_collect(d)
        files = {c["file"] for c in data["claims"]}
        check("⑤ seeds 的 SQL、seed-prod.sh 的 DELETE、src/e2e 的 requests 都照產生 claims、tier high",
              {"db/seeds/prod_cleanup.sql", "scripts/seed-prod.sh", "src/e2e/cipher.py"} <= files and data["tier"] == "high", f"{files} {data['tier']}")


def t_infra_trigger_variants():
    """[前端知識與風險詞 S51] 常見寫法要亮:帶前綴的埠變數(E2E_PORT=、export BACKEND_PORT=)→ infra-shared;xargs kill、process.kill → infra-pid
    (代碼審 r1 正2、正3、邊5)。對照:EXPORT=1、REPORT=x 不亮 infra-shared。"""
    for ln in ("E2E_PORT=5173", "WEB_PORT=${WEB_PORT:-5173}", "export BACKEND_PORT=8080"):
        check(f"①「{ln}」→ infra-shared", "infra-shared" in _infra_hits([ln]), str(_infra_hits([ln])))
    for ln in ("lsof -ti:3000 | xargs kill", "cat pidfile | xargs kill -9", "  process.kill(pid)"):
        check(f"②「{ln}」→ infra-pid", "infra-pid" in _infra_hits([ln]), str(_infra_hits([ln])))
    for ln in ("EXPORT=1", "REPORT=x"):
        check(f"③對照:「{ln}」不亮 infra-shared", "infra-shared" not in _infra_hits([ln]), str(_infra_hits([ln])))


def t_pitfalls_stage_frontend_version_glued():
    """[前端知識與風險詞 S52] 框架名緊貼版本號(Vue3、React18、Nuxt3、Vite5)、ReactJS、nextjs、英文 frontend/front-end 也算前端字樣
    (代碼審 r1 正4、邊2)。對照:reactive 照舊不算。"""
    m = _load_lumos_inproc()
    for s in ("畫面改用 Vue3", "升級 React18", "ReactJS 元件", "Nuxt3", "Vite5", "nextjs", "the frontend team", "front-end build"):
        check(f"①「{s}」算前端字樣", m._req_frontend_hit(s) is not None, str(m._req_frontend_hit(s)))
    check("②對照:reactive streams 不算", m._req_frontend_hit("後端改成 reactive streams") is None, "")


def t_req_fe_when_covers_node_frontend_markers():
    """[前端知識與風險詞 S53] 前端框架名兩處同步的守衛(代碼審 r1 架3):_NODE_FRONTEND_MARKERS 每個套件名照散文寫法(去掉 @ 與 /core)都要被 _REQ_FE_WHEN 認得。
    翻紅:在 _NODE_FRONTEND_MARKERS 加一個新框架、沒同步 _REQ_FE_WHEN。"""
    m = _load_lumos_inproc()
    for mk in m._NODE_FRONTEND_MARKERS:
        name = {"next": "next.js"}.get(mk.lstrip("@").split("/")[0], mk.lstrip("@").split("/")[0])   # 散文寫 Next.js;單獨的 next 是英文常用字
        check(f"①「{name}」(來自 {mk})被前端字樣認得", m._req_frontend_hit(f"改用 {name} 寫") is not None, "")


# ── 代碼審 code-前端知識與風險詞 r2 修正:判準來源=r2 七席報告的失敗輸入 ──


def t_infra_kill_variants():
    """[前端知識與風險詞 S59] xargs 帶有參數的選項(-I {}、-n 1、-P 4、-L 1、-r --)與 .kill( 的各種寫法 → infra-pid 亮(代碼審 r2 通4、邊6、正5)。"""
    for ln in ("git ls | xargs -I {} kill {}", "echo $PIDS | xargs -r -n 1 kill", "xargs -P 4 kill", "xargs -L 1 kill",
               "xargs -I % kill %", "  process.kill (pid)", "  os.kill(pid, 9)", "  child.kill()"):
        check(f"①「{ln}」→ infra-pid", "infra-pid" in _infra_hits([ln]), str(_infra_hits([ln])))


def t_infra_xargs_many_spaces_linear():
    """[前端知識與風險詞 S60] 「xargs」後面接兩萬個空白:infra 觸發比對一秒內跑完(代碼審 r2 資1:原寫法 3.7 秒,二次方)。"""
    import time as _t
    ln = "xargs" + " " * 20000 + "x"
    t0 = _t.monotonic()
    _infra_hits([ln])
    dt = _t.monotonic() - t0
    check(f"① {dt:.2f}s < 1s", dt < 1.0, f"{dt:.2f}")


def t_test_infra_path_e2e_inner_lib_src():
    """[前端知識與風險詞 S61] e2e 資料夾底下自己的 lib/、src/ 還是 infra;e2e 在 src/、lib/ 底下才不算(代碼審 r2 通1、邊2、正1,三席 major 修復回歸)。
    claims 跳過與棧別鍵用同一支判斷:e2e/lib/h.ts 不產生 claims;e2e/app/Main.kt(非 infra 副檔名)照掃 claims(代碼審 r2 通3)。"""
    m = _load_lumos_inproc()
    with tempfile.TemporaryDirectory() as d:
        _infra_repo(d, {"e2e/lib/h.ts": "export async function f(db) {\n  await db.query('DELETE FROM users WHERE id = 1')\n}\n",
                        "e2e/app/Main.kt": "fun main() { db.execute(\"DELETE FROM orders WHERE id = 1\") }\n"})
        m._WORKTREE_TEXT_CACHE.clear()
        for f in ("e2e/lib/x.ts", "e2e/src/x.ts", "tests/e2e/lib/util.ts", "apps/web/e2e/support/lib/x.ts", "e2e/lib/db.py"):
            check(f"① {f} → infra", m._stack_key_for_file(f, d) == "infra", str(m._stack_key_for_file(f, d)))
        for f in ("src/e2e/cipher.py", "packages/x/lib/e2e/a.ts"):
            check(f"② 對照:{f} 不是 infra", m._stack_key_for_file(f, d) != "infra", str(m._stack_key_for_file(f, d)))
        data = _infra_collect(d)
        files = {c["file"] for c in data["claims"]}
        check("③ e2e/lib/h.ts 不產生 claims、e2e/app/Main.kt 照產生", "e2e/lib/h.ts" not in files and "e2e/app/Main.kt" in files, str(files))


def t_pitfalls_stage_frontend_sveltekit():
    """[前端知識與風險詞 S62] SvelteKit 也算前端字樣(代碼審 r2 邊7)。"""
    m = _load_lumos_inproc()
    for s in ("改用 SvelteKit", "sveltekit 路由"):
        check(f"①「{s}」算前端字樣", m._req_frontend_hit(s) is not None, "")


# ── 代碼審 code-前端知識與風險詞 r3 修正:判準來源=r3 七席報告與編排者裁定(送出前端例外撤回) ──

def t_door_keyword_send_always_hits():
    """[前端知識與風險詞 S63] 「送出」回到裸字一律算對外送出:原本的前端例外句、前端日常句、詞表外的真對外送出(Slack、Salesforce)
    門與 pitfalls --check 兩條路都命中(代碼審 r3 安1、通1、架1;編排者裁撤回)。"""
    m = _load_lumos_inproc()
    for s in ("請求送出時刻記錄", "按鈕再按也不會送出第二個請求", "當送出表單", "表單送出後把資料傳給父元件", "表單送出後顯示對應的結果",
              "表單送出到 Slack 頻道", "請求送出至 Salesforce CRM", "表單送出後，畫面顯示給使用者", "向 api.vendor.com 送出請求"):
        check(f"①「{s}」門回對外送出", "對外送出" in _fe_door_classes(s), str(_fe_door_classes(s)))
        check(f"①「{s}」pitfalls --check 含 external-send", "external-send" in m._pitfall_scan_classes(s), "")
    check("② 送出的例外常數都拿掉了", not any(hasattr(m, n) for n in ("_PITFALL_SEND_WHEN", "_PITFALL_SEND_DEST", "_PITFALL_SEND_CLAUSE", "_PITFALL_SEND_STOPS")), "")


def t_test_infra_e2e_non_code_no_claims():
    """[前端知識與風險詞 S64] e2e 樣式內的檔不掃產品型樣,唯一例外是有自己語言檢核題的程式檔(kt、java、cs、swift、dart)照掃:
    e2e/seed.sql、e2e/db/schema.sql、docker-compose.e2e.yml、e2e/helper.go、app/x.e2e.sql 不產生 claims,e2e/Helper.java 照產生(代碼審 r3 邊1 major、通3、正3)。"""
    with tempfile.TemporaryDirectory() as d:
        dele = "DELETE FROM users WHERE id = 1;\n"
        _infra_repo(d, {"e2e/seed.sql": dele, "e2e/db/schema.sql": dele, "docker-compose.e2e.yml": "x: \"DELETE FROM users\"\n",
                        "e2e/helper.go": "db.Exec(\"DELETE FROM users WHERE id = 1\")\n", "app/x.e2e.sql": dele,
                        "e2e/Helper.java": "class H { void f() { db.execute(\"DELETE FROM orders WHERE id = 1\"); } }\n"}, pkg=None)
        data = _infra_collect(d)
        files = {c["file"] for c in data["claims"]}
        check("① sql、yml、go 不產生 claims", not files & {"e2e/seed.sql", "e2e/db/schema.sql", "docker-compose.e2e.yml", "e2e/helper.go", "app/x.e2e.sql"}, str(files))
        check("② e2e/Helper.java 照產生 claims", "e2e/Helper.java" in files, str(files))


def t_infra_xargs_option_chain_linear():
    """[前端知識與風險詞 S65] 一行「xargs -a 」重複四千次:infra 觸發比對一秒內跑完(代碼審 r3 資1 major:選項加參數的重複沒上限,三十多 KB 要二十幾秒)。"""
    import time as _t
    ln = "xargs -a " * 4000 + "z"
    t0 = _t.monotonic()
    _infra_hits([ln])
    dt = _t.monotonic() - t0
    check(f"① {dt:.2f}s < 1s", dt < 1.0, f"{dt:.2f}")


def t_infra_xargs_flag_no_swallow():
    """[前端知識與風險詞 S66] 不帶參數的 xargs 旗標(-t、-r)不吞指令名:「xargs -t echo kill」「xargs -r grep -l kill」不亮 infra-pid;
    帶參數的(-I {}、-n 1、--max-args 1、-a file)照亮(代碼審 r3 邊3)。"""
    for ln in ("xargs -t echo kill", "xargs -r grep -l kill", "xargs -n1 echo kill the process", "xargs -I{} echo kill"):
        check(f"①「{ln}」不亮 infra-pid", "infra-pid" not in _infra_hits([ln]), str(_infra_hits([ln])))
    for ln in ("xargs -I {} kill {}", "xargs -n 1 kill", "xargs --max-args 1 kill", "xargs -a pids.txt kill", "xargs -r kill", "xargs -n1 -r kill -9"):
        check(f"②「{ln}」亮 infra-pid", "infra-pid" in _infra_hits([ln]), str(_infra_hits([ln])))


def t_infra_killpg():
    """[前端知識與風險詞 S67] Python 打整個程序群組的 os.killpg( 也亮 infra-pid(代碼審 r3 邊4)。"""
    check("① os.killpg(pgid, 15) → infra-pid", "infra-pid" in _infra_hits(["os.killpg(pgid, 15)"]), str(_infra_hits(["os.killpg(pgid, 15)"])))


def t_pitfalls_stage_frontend_sveltejs_kit():
    """[前端知識與風險詞 S68] 套件名 @sveltejs/kit 也算前端字樣(代碼審 r3 正4)。"""
    m = _load_lumos_inproc()
    check("① @sveltejs/kit", m._req_frontend_hit("@sveltejs/kit 路由") is not None, "")


def t_spec_gate_skips_exclusion_lines():
    """[雙向門放行 S8] 實務隱患節內合格的四類已排除行本身含類別名甚至關鍵字,不計入命中(不跳過就機制自我否決)。"""
    d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "tw8")
    ex = list(_SG_EXCL_ALL); ex[2] = "已排除:不可逆:沒有 DELETE FROM 也沒有遷移,只動本機檔"
    _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:t_red]"], excl=ex)
    r = run(kg, "spec-gate", "Projects/甲_計劃", "--no-run")
    check("① 已排除行裡的 DELETE FROM 不算命中 → 風險低", "風險低" in r.stdout, r.stdout[-600:])


def t_spec_gate_scans_unqualified_exclusion():
    """[雙向門放行 S10] 「已排除:」開頭的行不在實務隱患節、或類名不在四類 → 照掃(r2:只認字首會讓任何段落都能洗出掃描)。"""
    d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "tw10")
    _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:t_red]"], body="已排除:不可逆:這段其實在講 DELETE FROM\n")
    r = run(kg, "spec-gate", "Projects/甲_計劃", "--no-run")
    check("① 節外的已排除行照掃 → 風險高(命中「不可逆」或 DELETE FROM 都算)", "[spec-gate] 計劃風險: 高" in r.stdout and ("DELETE FROM" in r.stdout or "不可逆" in r.stdout), r.stdout[-600:])
    _sg_plan2(kg, "乙", ["- [S1] 系統應回 200 [test:t_red]"], excl=_SG_EXCL_ALL + ["已排除:效能:會跑 DROP TABLE 重建"])
    r = run(kg, "spec-gate", "Projects/乙_計劃", "--no-run")
    check("② 節內但類名不在四類的已排除行照掃 → 風險高", "風險高" in r.stdout and "DROP TABLE" in r.stdout, r.stdout[-600:])


def t_spec_gate_section_bounds():
    """[雙向門放行 S9] 實務隱患標題帶序號前綴/括號後綴、節內有三級標題 → 到下一個二級標題為止都算該節;已排除行落在下一個二級節就不算。"""
    d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "tw9")
    _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:t_red]"], hazard_h2="## (五) 實務隱患(補)\n### 細節", after_excl="")
    r = run(kg, "spec-gate", "Projects/甲_計劃", "--no-run")
    check("① 帶前綴後綴與三級標題 → 仍認得四行,風險低", "風險低" in r.stdout, r.stdout[-600:])
    _sg_plan2(kg, "乙", ["- [S1] 系統應回 200 [test:t_red]"], excl=[], after_excl="## 其他\n" + "\n".join("- " + x for x in _SG_EXCL_ALL) + "\n")
    r = run(kg, "spec-gate", "Projects/乙_計劃", "--no-run")
    check("② 四行寫在下一個二級節 → 不算,風險高缺四類", "風險高" in r.stdout and "缺" in r.stdout, r.stdout[-600:])


def t_spec_gate_oneway_keeps_halfset():
    """[雙向門放行 S20] 風險高照半套:紅綠只印不擋、回退節照擋、印「接著走 lumos loop next」;也留一筆 door=one-way 的痕(逃逸帳分門用)。"""
    d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "tw20")
    _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:t_green]"], body="會動 pre-push hook。")
    r = run(kg, "spec-gate", "Projects/甲_計劃")
    check("① 風險高、綠不擋、rc0、指路 loop next、沒有 PASS(風險低)", r.returncode == 0 and "風險高" in r.stdout and "loop next" in r.stdout and "PASS(風險低)" not in r.stdout, r.stdout[-600:])
    recs = _sg_records(kg)
    check("② 留一筆 door=one-way", len(recs) == 1 and recs[0].get("plan_risk") == "high", str(recs)[:300])
    _sg_plan2(kg, "乙", ["- [S1] 系統應回 200 [test:t_green]"], body="會動 pre-push hook。", rollback="")
    r = run(kg, "spec-gate", "Projects/乙_計劃", "--no-run")
    check("③ 風險高沒有回退節 → 照擋", r.returncode == 1 and "回退" in r.stdout, r.stdout[-600:])


def t_round_valid_ignores_spec_gate():
    """[雙向門放行 S16] 審查帳裡的 spec-gate 留痕不是審查輪:loop next / loop status 不把它當一輪、也不因它判無效或報帳序壞。"""
    d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "tw16")
    p = _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:t_red]"])
    run(kg, "spec-gate", "Projects/甲_計劃", expect_rc=0)
    r = run(kg, "loop", "next", "甲", "--tier", "standard", "--orchestrator", "claude", "--spec", str(p))
    check("① loop next 不被那筆留痕絆倒(算第 1 輪、沒有擋下;rc1 是它「還沒收斂」的常態碼)", r.returncode in (0, 1) and "第 1 輪" in r.stdout and "擋下" not in r.stderr, r.stdout[-300:] + r.stderr[-300:])
    r = run(kg, "loop", "status", "甲")
    check("② loop status 當成跑了 0 輪(rc1),不是帳壞(rc2)", r.returncode == 1 and "0 輪" in r.stdout, r.stdout[-300:] + r.stderr[-300:])


def _sg_push_setup(tag, plan_name="甲", clauses=None, fm="", body=""):
    """雙向門放行→提交計劃→回 (d, kg, plan)。條款預設綁 t_flip(有 tests/flip.ok 才綠)。"""
    d, kg = _mk_spec_gate_repo(mkvault().parent.parent / tag)
    p = _sg_plan2(kg, plan_name, clauses or ["- [S1] 系統應回 200 [test:t_flip]"], fm=fm, body=body)
    run(kg, "spec-gate", f"Projects/{plan_name}_計劃", expect_rc=0)
    _sg_commit(d, "plan")
    return d, kg, p


def t_prepush_spec_gate_tests_green():
    """[雙向門放行 S11] 推送前:範圍碰到、仍 doing、有風險低留痕的計劃,其留痕裡的測試全跑;全綠 rc0。"""
    d, kg, p = _sg_push_setup("tw11")
    (d / "tests" / "flip.ok").write_text("")
    r = run(kg, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d))
    check("① 全綠 rc0、印跑了 t_flip", r.returncode == 0 and "t_flip" in r.stdout and "綠" in r.stdout, r.stdout[-600:] + r.stderr[-300:])
    r = run(kg, "spec-gate", "--push-check", "HEAD~1..HEAD~1", "--repo", str(d))
    check("② 範圍沒碰到計劃 → 沒東西可查,rc0", r.returncode == 0 and "t_flip" not in r.stdout, r.stdout[-300:])


def t_prepush_spec_gate_red_blocks():
    """[雙向門放行 S12] 那份清單裡任一支紅 → 推送閘擋下(rc1)、印是哪一支,並自動記一筆逃逸(門 two-way、站 push-gate)。"""
    d, kg, p = _sg_push_setup("tw12")
    r = run(kg, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d))
    check("① rc1、點名 t_flip", r.returncode == 1 and "t_flip" in r.stdout and "紅" in r.stdout, r.stdout[-600:])
    esc = (kg.parent / ".escape-log.jsonl")
    check("② 逃逸帳多一筆 push-gate、door two-way", esc.exists() and '"stage": "push-gate"' in esc.read_text() and '"plan_risk": "low"' in esc.read_text(), esc.read_text()[-400:] if esc.exists() else "no log")


def t_prepush_spec_gate_stale_record():
    """[雙向門放行 S13] 留痕記的條款區塊指紋跟現況不同(改了條款/換了測試名)→ 擋下,提示重跑規格閘。"""
    d, kg, p = _sg_push_setup("tw13")
    (d / "tests" / "flip.ok").write_text("")
    p.write_text(p.read_text(encoding="utf-8").replace("系統應回 200", "系統應回 201"), encoding="utf-8")
    _sg_commit(d, "edit clause")
    r = run(kg, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d))
    check("① rc1、說留痕過期要重跑", r.returncode == 1 and "過期" in r.stdout and "spec-gate" in r.stdout, r.stdout[-600:])
    # ② 連到的節點事後補了 risk/ 標籤 → 門判定訊號 2 的輸入變了,指紋也要過期(r4 回滾席:否則門不會被重判)
    d2, kg2 = _mk_spec_gate_repo(mkvault().parent.parent / "tw13b")
    _sg_system(kg2, "Home", ["KEY:普通的一行"])
    p2 = _sg_plan2(kg2, "乙", ["- [S1] 系統應回 200 [test:t_flip]"], body="落點見 [[Systems/Home]]。")
    run(kg2, "spec-gate", "Projects/乙_計劃", expect_rc=0)
    _sg_commit(d2, "plan")
    (d2 / "tests" / "flip.ok").write_text("")
    hp = kg2 / "Systems" / "Home.md"
    hp.write_text(hp.read_text(encoding="utf-8").replace("status: doing\n", "status: doing\ntags:\n  - risk/金流\n"), encoding="utf-8")
    _sg_commit(d2, "home gets risk tag")
    r = run(kg2, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d2))
    check("② 連結節點補了 risk/ 標籤 → 留痕過期 rc1", r.returncode == 1 and "過期" in r.stdout, r.stdout[-600:])


def t_prepush_spec_gate_nonclause_edit_ok():
    """[雙向門放行 S14] 只改條款以外的內容(正文、updated 欄位)→ 留痕仍有效。"""
    d, kg, p = _sg_push_setup("tw14")
    (d / "tests" / "flip.ok").write_text("")
    p.write_text(p.read_text(encoding="utf-8").replace("status: doing", "status: doing\nupdated: 2026-09-18").replace("# 甲\n", "# 甲\n\n多寫一段說明。\n"), encoding="utf-8")
    _sg_commit(d, "edit prose")
    r = run(kg, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d))
    check("① rc0", r.returncode == 0 and "過期" not in r.stdout, r.stdout[-600:])


def t_prepush_spec_gate_lands_in():
    """[雙向門放行 S21] 範圍只碰到某篇 Systems 節點、沒碰計劃檔,但某份 doing 的風險低計劃 lands_in 指向它 → 那份計劃也要查。"""
    d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "tw21")
    _sg_system(kg, "Home", ["KEY:普通的一行"])
    p = kg / "Projects" / "甲_計劃.md"
    p.write_text("---\ntype: project\nstatus: doing\nlands_in:\n  - Systems/Home\n---\n# 甲\n\n- [S1] 系統應回 200 [test:t_flip]\n\n## 實務隱患\n"
                 + "\n".join("- " + x for x in _SG_EXCL_ALL) + "\n" + _SG_ROLLBACK, encoding="utf-8")
    run(kg, "spec-gate", "Projects/甲_計劃", expect_rc=0)
    _sg_commit(d, "plan")
    (kg / "Systems" / "Home.md").write_text((kg / "Systems" / "Home.md").read_text(encoding="utf-8") + "\n改了家。\n", encoding="utf-8")
    _sg_commit(d, "touch home")
    r = run(kg, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d))
    check("① 只碰到家 → 仍查那份計劃,t_flip 紅 rc1", r.returncode == 1 and "t_flip" in r.stdout and "甲" in r.stdout, r.stdout[-600:])


def t_prepush_spec_gate_door_rejudged():
    """[雙向門放行 S23](代碼審 r1 F1 blocker)留痕後正文塞進金流敘述、條款一字不動 → 推送前重判門成單向,擋下。翻紅釘:拿掉 push-check 裡的 _door_judge → ① 翻紅。"""
    d, kg, p = _sg_push_setup("tw23")
    (d / "tests" / "flip.ok").write_text("")
    p.write_text(p.read_text(encoding="utf-8").replace("# 甲\n", "# 甲\n\n這支功能其實會呼叫 Stripe billing 扣款退款流程。\n"), encoding="utf-8")
    _sg_commit(d, "sneak")
    r = run(kg, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d))
    check("① rc1、說現在判成風險高並點出 Stripe", r.returncode == 1 and "風險高" in r.stdout and "Stripe" in r.stdout, r.stdout[-600:])
    d2, kg2, p2 = _sg_push_setup("tw23b")
    (d2 / "tests" / "flip.ok").write_text("")
    p2.write_text(p2.read_text(encoding="utf-8").replace("已排除:金流:這份計劃不碰任何收費或扣款的流程", "已排除:金流:改口了但仍然合格的理由"), encoding="utf-8")
    _sg_commit(d2, "edit reason")
    r = run(kg2, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d2))
    check("② 只改已排除理由(門仍雙向)→ 指紋過期擋下", r.returncode == 1 and "過期" in r.stdout, r.stdout[-600:])


def t_spec_gate_exclusion_blockquote_ignored():
    """[雙向門放行 S24](代碼審 r1 F2)四行已排除放在 > 引用塊裡(等於引來的範本)→ 不算,判風險高缺四類。"""
    d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "tw24")
    _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:t_red]"], excl=[], after_excl="以下引用自範本:\n" + "\n".join("> - " + x for x in _SG_EXCL_ALL) + "\n")
    r = run(kg, "spec-gate", "Projects/甲_計劃", "--no-run")
    check("① 引用塊裡的已排除行不算 → 風險高、缺四類", "[spec-gate] 計劃風險: 高" in r.stdout and "缺" in r.stdout, r.stdout[-600:])


def t_prepush_spec_gate_code_home():
    """[雙向門放行 S25](編排者實測 E2)範圍只碰程式檔、不碰計劃也不碰 Systems 節點,但那支檔的家(about_code)被某份 doing 風險低計劃連到 → 那份計劃也要查。"""
    d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "tw25")
    (kg / "Systems").mkdir(exist_ok=True)
    (kg / "Systems" / "Home.md").write_text("---\ntype: system\nstatus: doing\nabout_code:\n  - tests/test_x.py\nsummary: |-\n  FLOW:x\n---\n# Home\n", encoding="utf-8")
    p = kg / "Projects" / "甲_計劃.md"
    p.write_text("---\ntype: project\nstatus: doing\nlands_in:\n  - Systems/Home\n---\n# 甲\n\n- [S1] 系統應回 200 [test:t_flip]\n\n## 實務隱患\n"
                 + "\n".join("- " + x for x in _SG_EXCL_ALL) + "\n" + _SG_ROLLBACK, encoding="utf-8")
    run(kg, "spec-gate", "Projects/甲_計劃", expect_rc=0)
    _sg_commit(d, "plan")
    tx = d / "tests" / "test_x.py"; tx.write_text(tx.read_text() + "\n# touched\n")
    _sg_commit(d, "touch code only")
    r = run(kg, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d))
    check("① 只碰程式檔 → 經它的家找到計劃,t_flip 紅 rc1", r.returncode == 1 and "t_flip" in r.stdout and "甲" in r.stdout, r.stdout[-600:])
    hp = kg / "Systems" / "Home.md"
    hp.write_text(hp.read_text(encoding="utf-8").replace("status: doing", "status: superseded"), encoding="utf-8")
    r = run(kg, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d))
    check("② 家已作廢(superseded)→ 不算家、不觸發(代碼審 r2 架構席:走唯一算法才有 status 過濾)", r.returncode == 0 and "t_flip" not in r.stdout, r.stdout[-600:])


def t_spec_gate_body_link_in_fence_ignored():
    """[雙向門放行 S26](代碼審 r2 F1)正文圍欄裡示範語法的 [[Systems/Risky]] 不是真連結 → 不算門判定訊號,仍是風險低;圍欄外真連結才算。"""
    d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "tw26")
    _sg_system(kg, "Risky", ["KEY:★IRREVERSIBLE★ 上架後撤不回"])
    _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:t_red]"], body="示範怎麼寫連結:\n\n```\n- [[Systems/Risky]]\n```\n\n行內程式碼 `[[Systems/Risky]]` 也不算。\n")
    r = run(kg, "spec-gate", "Projects/甲_計劃", "--no-run")
    check("① 圍欄與行內程式碼裡的連結不算 → 風險低", "[spec-gate] 計劃風險: 低" in r.stdout, r.stdout[-600:])
    _sg_plan2(kg, "乙", ["- [S1] 系統應回 200 [test:t_red]"], body="真的會碰到 [[Systems/Risky]]。\n")
    r = run(kg, "spec-gate", "Projects/乙_計劃", "--no-run")
    check("② 圍欄外的真連結照算 → 風險高", "[spec-gate] 計劃風險: 高" in r.stdout and "Risky" in r.stdout, r.stdout[-600:])


def t_spec_gate_help_says_low_risk_blocks():
    """2026-10-10 README 校正代碼審發現:spec-gate 的說明文字(子命令說明與總表那行)原寫「綁的測試真跑一次印紅綠(不擋)」,
    指令參考照抄;實際風險低時紅綠是放行條件、不符 rc1,只有風險高只印不擋。兩處說明都要把風險低、風險高分開講。
    說明文字跟 parser 與 HELP_WHEN 要,不起子行程剖 --help 排版(見 _lumos_parser_tree() 的說明;剖排版會隨終端寬度斷行)。"""
    import argparse as _ap
    m = _load_lumos_module()
    h = m.HELP_WHEN["spec-gate"]
    check("① 子命令說明講到風險低時紅綠是放行條件、風險高只印不擋", "風險低時紅綠是放行條件(不符就擋)" in h and "風險高只印不擋" in h, h)
    check("② 子命令說明不再寫「印紅綠(不擋)」", "印紅綠(不擋)" not in h, h)
    tree = _lumos_parser_tree()
    line = next((ca.help for a in tree[()]._actions if isinstance(a, _ap._SubParsersAction)
                 for ca in a._choices_actions if ca.dest == "spec-gate"), "")
    check("③ 總表那一行也分開講:風險低是放行條件、風險高只印不擋", "風險低是放行條件" in line and "風險高只印不擋" in line
          and "弱證據(不擋)" not in line, line)


def t_plan_risk_legacy_names_still_read():
    """[雙向門放行 S28](2026-09-17 改名:單向門→風險高、雙向門→風險低)舊寫法與舊帳讀得懂:開頭欄位 door: one-way 當 plan_risk: high;
    留痕/逃逸列的 door: two-way 當 plan_risk: low;新留痕只寫 plan_risk。"""
    import json as _j
    d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "tw28")
    _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:t_red]"], fm="door: one-way\n")
    r = run(kg, "spec-gate", "Projects/甲_計劃", "--no-run")
    check("① 舊寫法 door: one-way → 風險高", "[spec-gate] 計劃風險: 高" in r.stdout, r.stdout[-300:])
    r = run(kg, "lint", "Projects/甲_計劃")
    check("② lint 提醒 door 是舊寫法、改 plan_risk", "door 是舊寫法" in r.stdout, r.stdout[-300:])
    _sg_plan2(kg, "甲2", ["- [S1] 系統應回 200 [test:t_red]"], fm="door: maybe\n")
    r = run(kg, "lint", "Projects/甲2_計劃")
    check("②b door 寫了不認得的值 → 也點出來(r3)", "不認得" in r.stdout, r.stdout[-300:])
    _sg_plan2(kg, "乙", ["- [S1] 系統應回 200 [test:t_red]"])
    run(kg, "spec-gate", "Projects/乙_計劃", expect_rc=0)
    rec = [x for x in _sg_records(kg) if x.get("loop") == "乙"][0]
    check("③ 新留痕寫 plan_risk=low、不寫 door", rec.get("plan_risk") == "low" and "door" not in rec, str(rec)[:300])
    d2, kg2, p2 = _sg_push_setup("tw28b")
    log = kg2.parent / ".canary-log.jsonl"
    rows = [_j.loads(l) for l in log.read_text(encoding="utf-8").splitlines() if l.strip()]
    for x in rows:
        if x.get("kind") == "spec-gate":
            x["door"] = "two-way"; x.pop("plan_risk", None)
    log.write_text("".join(_j.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8")
    r = run(kg2, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d2))
    check("④ 舊帳 door: two-way 在推送前仍被當風險低留痕查(t_flip 紅擋)", r.returncode == 1 and "t_flip" in r.stdout, r.stdout[-400:])


def t_pitfalls_tier_light_sources():
    """[雙向門放行 S29](2026-09-18 Enzo 裁)改動風險 light 的兩個機械來源:①改動裡沒有程式檔(只有文件/圖/資料;pitfalls 自己判,vault-free)
    ②計劃風險低、全靠人驗、推送前小改動閘過(由 spec-gate --push-check 印,因為只有它有圖譜;pitfalls 只提示)。有程式檔且不符②仍 standard;閘沒過不印 light;分級與報告都不寫逃逸帳、不跑留痕裡的測試。
    沒副檔名又不是 #! 的檔(.gitignore/Makefile)不算程式檔。"""
    import json as _j
    d, kg, p = _sc_setup("sc-light")
    (d / "README.md").write_text("# hi\n"); (d / "assets").mkdir(); (d / "assets" / "a.svg").write_text("<svg/>"); (d / ".gitignore").write_text("x\n"); (d / "Makefile").write_text("all:\n\ttrue\n"); _sg_commit(d, "docs only")
    r = run(kg, "pitfalls", "--diff", "HEAD~1..HEAD", "--no-lint", "--json", "--repo", str(d))
    dd = _j.loads(r.stdout)
    check("① 只改 README/圖/.gitignore/Makefile → light、理由說沒程式檔", dd["tier"] == "light" and "沒有程式檔" in dd.get("tier_reason", ""), r.stdout[:300])
    (d / "tools").mkdir(); (d / "tools" / "run").write_text("#!/bin/sh\necho hi\n"); _sg_commit(d, "add shebang tool")
    (d / "tools" / "run").unlink(); _sg_commit(d, "delete shebang tool")
    r = run(kg, "pitfalls", "--diff", "HEAD~1..HEAD", "--no-lint", "--json", "--repo", str(d))
    dd = _j.loads(r.stdout)
    check("①b 刪掉一支無副檔名的 #! 程式檔 → 從範圍起點讀首行仍算程式檔,不給 light(代碼審 r2 blocker)", dd["tier"] != "light", r.stdout[:300])
    (d / "app").mkdir(); mp = d / "app" / "main.py"; mp.write_text("x = 1\n"); (kg / "Systems" / "Home.md").write_text((kg / "Systems" / "Home.md").read_text(encoding="utf-8").replace("  - tests/test_x.py\n", "  - tests/test_x.py\n  - app/main.py\n"), encoding="utf-8"); _sg_commit(d, "add app")
    mp.write_text(mp.read_text() + "y = 2\n"); _sg_commit(d, "small code")   # 測試檔照每支檔有家不算程式檔(r3),要碰真程式檔才有 standard
    r = run(kg, "pitfalls", "--diff", "HEAD~1..HEAD", "--no-lint", "--json", "--repo", str(d))
    dd = _j.loads(r.stdout)
    check("② pitfalls 自己不載圖譜:standard + 提示去跑 spec-gate --push-check", dd["tier"] == "standard" and "spec-gate --push-check" in dd.get("tier_reason", ""), r.stdout[:400])
    r = run(kg, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d))
    check("③ push-check:計劃風險低、全靠人驗、小改動閘過 → 印 light 與 loop next --tier light", r.returncode == 0 and "改動風險分級:light" in r.stdout and "甲" in r.stdout and "--tier light" in r.stdout, r.stdout[-400:])
    (d / "src").mkdir(); (d / "src" / "other.py").write_text("x = 1\n"); mp.write_text(mp.read_text() + "z = 3\n"); _sg_commit(d, "outside")
    r = run(kg, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d))
    check("④ 小改動閘沒過(落點外)→ 擋,不印 light", r.returncode == 1 and "改動風險分級:light" not in r.stdout, r.stdout[:300])
    d5, kg5, p5 = _sg_push_setup("sc-light-red")   # 有綁測試(紅)的風險低計劃:不是全靠人驗,不給 light;測試由 push-check 跑、擋並記逃逸(這是它的本分)
    tx5 = d5 / "tests" / "test_x.py"; tx5.write_text(tx5.read_text() + "\n# 一行\n"); p5.write_text(p5.read_text(encoding="utf-8") + "\n多寫一句。\n", encoding="utf-8"); _sg_commit(d5, "code + plan touched")
    r = run(kg5, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d5))
    check("⑤ 有綁測試的風險低計劃 → 不印 light(測試紅照擋)", r.returncode == 1 and "改動風險分級:light" not in r.stdout, r.stdout[-300:])


def t_small_change_gate_docs_files_need_no_home():
    """[雙向門放行 S30](2026-09-18 實測:改 README 被判落點外)小改動閘的「落點內」只查需要有家的程式檔;README/圖/JSON 只算檔數與改動量。"""
    d, kg, p = _sc_setup("sc-docs")
    (d / "README.md").write_text("# hi\n\n加一節。\n"); (d / "assets").mkdir(); (d / "assets" / "a.svg").write_text("<svg/>"); tx = d / "tests" / "test_x.py"; tx.write_text(tx.read_text() + "\n# 一行\n"); _sg_commit(d, "docs + code")
    r = run(kg, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d))
    check("① README 與圖沒有家也不算落點外 → 過", r.returncode == 0 and "小改動閘" in r.stdout, r.stdout[-400:])
    lines = ["x\n"] * 400
    (d / "README.md").write_text("".join(lines)); tx.write_text(tx.read_text() + "\n# 再一行\n"); _sg_commit(d, "big readme")
    r = run(kg, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d))
    check("② README 一次改 400 行(原本 3 行)→ 改動量照算,擋", r.returncode == 1 and "相對量" in r.stdout and "README.md" in r.stdout, r.stdout[-400:])


_FX2_E = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"
_FX2_TOOL = "#!/usr/bin/env python3\n" + "".join(f"x{i} = {i}\n" for i in range(400))      # 400 行:沒濾掉就會碰到相對量
_FX2_TOOL2 = "#!/usr/bin/env python3\n" + "".join(f"y{i} = {i}\n" for i in range(400))
_FX2_HOOK = "#!/bin/sh\necho hook v1\n"
_FX2_HOOK2 = "#!/bin/sh\necho hook v2\n"


def _fx2_sc_repo(commits, home_code=("app/Foo.kt",), plan_extra=""):
    """消費專案的小改動閘 fixture(不是工具鏈本體:沒有 skills/lumos-project-notes/SKILL.md):圖譜 docs/x-knowledge 有家 Systems/Home
    (about_code 列 home_code)、全靠人的風險低計劃 Projects/甲_計劃 落在 Home;commits 是依序提交的 [{路徑: 內容或 None(刪)}],
    寫 .lumos/vendored.json 的指紋清單要放在檔案表裡(_fx2_manifest 造)→ (root, [每個提交的 sha])。"""
    import subprocess as _sp
    root = Path(tempfile.mkdtemp(prefix="gctl-fx2sc-"))
    kg = root / "docs" / "x-knowledge"
    (kg / "Systems").mkdir(parents=True)
    (kg / "Projects").mkdir()
    (kg / "Systems" / "Home.md").write_text("---\ntype: system\nstatus: doing\nabout_code:\n" + "".join(f"  - {c}\n" for c in home_code)
                                          + "summary: |-\n  FLOW:x\n---\n# Home\n", encoding="utf-8")
    (kg / "Projects" / "甲_計劃.md").write_text("---\ntype: project\nstatus: doing\nlands_in:\n  - Systems/Home\n" + plan_extra
                                             + "---\n# 甲\n\n- [S1] 按鈕應改成藍色 [manual:人工開畫面看]\n", encoding="utf-8")

    def g(*a):
        return _sp.run(["git", "-C", str(root), "-c", "user.email=t@t", "-c", "user.name=t", *a], capture_output=True, text=True)
    g("init", "-q", "-b", "main")
    shas = []
    for tree in commits:
        for rel, body in tree.items():
            f = root / rel
            if body is None:
                g("rm", "-q", rel)
                continue
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(body, encoding="utf-8")
        g("add", "-A")
        g("commit", "-qm", "c", "--allow-empty", "--no-verify")
        shas.append(g("rev-parse", "HEAD").stdout.strip())
    return root, shas


def _fx2_manifest(files):
    """.lumos/vendored.json 的內容:{路徑: 內容} → 安裝時記的指紋(照工具的 _vendored_digest,只用來造夾具;預期值不靠它算)。"""
    import json as _j
    m = _load_lumos_inproc()
    return _j.dumps({"files": {k: m._vendored_digest(v.encode("utf-8")) for k, v in files.items()}})


def _fx2_sc(root, rng):
    m = _load_lumos_inproc()
    env = m.Env(root / "docs" / "x-knowledge")
    return m._small_change_check(env, root, rng, "Projects/甲_計劃.md", env.notes["Projects/甲_計劃.md"])


def t_small_change_skips_vendored():
    """[實驗回饋小修第二批 S1、S2] 消費專案的小改動閘:擴散與相對量不算原封不動的工具副本(只看新路徑);裁判檔只豁免這次才新增的
    原封不動副本(換掉、改過、刪掉、舊安裝第一次更新的 hook 與錨點檔照點名),而且裁判檔判斷在「濾完是空的」之前。
    預期值照計劃〈預期值表〉S1、S2 各列;守的錯:新專案第一次推送被工具副本撐破擴散與相對量、點名裁判檔(實驗 T9);
    反過來把改過或換掉的工具檔、改名成自己檔的程式也一起放掉。"""
    V = ".lumos/vendored.json"
    foo, foo2 = "class Foo\n", "class Foo\nval x = 1\n"
    # S1 第一列:改了原封不動的 scripts/lumos(指紋對得上終點)與 app/Foo.kt → 擴散與相對量只看 app/Foo.kt
    root, (a, b) = _fx2_sc_repo([{"app/Foo.kt": foo, "scripts/lumos": _FX2_TOOL, V: _fx2_manifest({"scripts/lumos": _FX2_TOOL})},
                                 {"app/Foo.kt": foo2, "scripts/lumos": _FX2_TOOL2, V: _fx2_manifest({"scripts/lumos": _FX2_TOOL2})}])
    bad = _fx2_sc(root, f"{a}..{b}")
    check("S1 原封不動的 scripts/lumos 不算擴散與相對量(只剩 app/Foo.kt,過)", bad == [], bad)
    # S2 第二列:同上但 scripts/lumos 多改一行(指紋對不上)→ 擴散看到兩支檔
    root, (a, b) = _fx2_sc_repo([{"app/Foo.kt": foo, "scripts/lumos": _FX2_TOOL, V: _fx2_manifest({"scripts/lumos": _FX2_TOOL})},
                                 {"app/Foo.kt": foo2, "scripts/lumos": _FX2_TOOL2 + "z = 1\n", V: _fx2_manifest({"scripts/lumos": _FX2_TOOL2})}])
    bad = _fx2_sc(root, f"{a}..{b}")
    check("S2 改過的 scripts/lumos(指紋對不上)照算:落點外與相對量都點名它", any("落點外" in x and "scripts/lumos" in x for x in bad)
          and any("相對量" in x and "scripts/lumos" in x for x in bad), bad)
    # S1 第二列:新專案第一次推送(起點空樹),帶原封不動的 hook、工具測試檔(在錨點基準線上)與 app/Foo.kt → 不點名裁判檔、擴散只看 app/Foo.kt
    vend = {"scripts/hooks/pre-push": _FX2_HOOK, "scripts/test_lumos.py": "def t_a():\n    pass\n"}
    first = {"app/Foo.kt": foo, **vend, V: _fx2_manifest(vend), "governance/anchor-baseline.json": '{"anchors": {"scripts/test_lumos.py": "x"}}'}
    root, (h,) = _fx2_sc_repo([first])
    bad = _fx2_sc(root, f"{_FX2_E}..{h}")
    check("S1 第一次推送新增的原封不動 hook 與工具測試檔 → 不點名裁判檔、擴散不超(過)", bad == [], bad)
    # 對照組(★前置★):同一份檔、hook 不是原封不動 → 這個 fixture 真的會點名裁判檔與擴散
    root, (h,) = _fx2_sc_repo([{**first, "scripts/hooks/pre-push": _FX2_HOOK + "# 手改\n"}])
    bad = _fx2_sc(root, f"{_FX2_E}..{h}")
    check("★前置★ 第一次推送手改過的 hook → 點名裁判檔", any("裁判檔" in x and "scripts/hooks/pre-push" in x for x in bad), bad)
    # S1 第三列:範圍只改了原封不動的工具副本(非 hook、非錨點檔;起點指紋清單已記新版)→ 回空清單
    root, (a, b) = _fx2_sc_repo([{"app/Foo.kt": foo, "scripts/lumos": _FX2_TOOL, V: _fx2_manifest({"scripts/lumos": _FX2_TOOL2})},
                                 {"scripts/lumos": _FX2_TOOL2}])
    bad = _fx2_sc(root, f"{a}..{b}")
    check("S1 只改原封不動的工具副本 → 空清單、不擋", bad == [], bad)
    # S1 第四列:scripts/lumos 的家掛 risk/、逃逸帳近期有它的落點 → 歷史只看 app/Foo.kt 的落點(計劃落在 Home,沒掛 risk/)
    root, (a, b) = _fx2_sc_repo([{"app/Foo.kt": foo, "scripts/lumos": _FX2_TOOL, V: _fx2_manifest({"scripts/lumos": _FX2_TOOL})},
                                 {"app/Foo.kt": foo2, "scripts/lumos": _FX2_TOOL2, V: _fx2_manifest({"scripts/lumos": _FX2_TOOL2})}])
    kg = root / "docs" / "x-knowledge"
    (kg / "Systems" / "Tool.md").write_text("---\ntype: system\nstatus: doing\ntags:\n  - risk/守衛面\nabout_code:\n  - scripts/lumos\nsummary: |-\n  FLOW:x\n---\n# Tool\n",
                                          encoding="utf-8")
    import datetime as _dtm, json as _j
    (kg / "Projects" / "乙_計劃.md").write_text("---\ntype: project\nstatus: doing\nlands_in:\n  - Systems/Tool\n---\n# 乙\n", encoding="utf-8")
    recent = (_dtm.datetime.now(_dtm.timezone.utc) - _dtm.timedelta(days=3)).isoformat(timespec="seconds")
    (kg.parent / ".escape-log.jsonl").write_text(_j.dumps({"ts": recent, "token": "ESC-x", "loop": "乙", "stage": "CI", "severity": "major",
                                                          "desc": "x", "plan": "Projects/乙_計劃.md", "plan_risk": "low"}, ensure_ascii=False) + "\n",
                                                encoding="utf-8")
    bad = _fx2_sc(root, f"{a}..{b}")
    check("S1 工具副本的家掛 risk/、逃逸帳有它的落點 → 歷史不點名(只看 app/Foo.kt 的落點)", not any("歷史" in x for x in bad), bad)
    # S2 第一列:把原封不動的 scripts/lumos 改名成 app/Bar.kt → 擴散看到 app/Bar.kt(只看新路徑)
    # 同一段範圍另更新一支原封不動的工具副本(起點清單已記新版),讓工具副本清單真的算出來(沒有工具檔名時不算)
    sh1, sh2 = "#!/bin/sh\necho v1\n", "#!/bin/sh\necho v2\n"
    root, (a,) = _fx2_sc_repo([{"app/Foo.kt": foo, "scripts/lumos": _FX2_TOOL, "scripts/fetch-notesmd.sh": sh1,
                                V: _fx2_manifest({"scripts/lumos": _FX2_TOOL, "scripts/fetch-notesmd.sh": sh2})}])
    import subprocess as _sp
    (root / "app").mkdir(exist_ok=True)
    _sp.run(["git", "-C", str(root), "mv", "scripts/lumos", "app/Bar.kt"], capture_output=True)
    (root / "scripts" / "fetch-notesmd.sh").write_text(sh2, encoding="utf-8")
    _sp.run(["git", "-C", str(root), "add", "-A"], capture_output=True)
    _sp.run(["git", "-C", str(root), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "rename", "--no-verify"], capture_output=True)
    b = _sp.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    ns = _sp.run(["git", "-C", str(root), "diff", "--numstat", f"{a}..{b}"], capture_output=True, text=True).stdout
    check("★前置★ git 把它認成改名", "=>" in ns, ns)
    bad = _fx2_sc(root, f"{a}..{b}")
    check("S2 工具副本改名成 app/Bar.kt → 擴散看到 app/Bar.kt(落點外)", any("落點外" in x and "app/Bar.kt" in x for x in bad), bad)
    # S2 第三列:更新 hook 與指紋清單(起點兩者都有)和 app/Foo.kt → 照舊點名裁判檔
    root, (a, b) = _fx2_sc_repo([{"app/Foo.kt": foo, "scripts/hooks/pre-push": _FX2_HOOK, V: _fx2_manifest({"scripts/hooks/pre-push": _FX2_HOOK})},
                                 {"app/Foo.kt": foo2, "scripts/hooks/pre-push": _FX2_HOOK2, V: _fx2_manifest({"scripts/hooks/pre-push": _FX2_HOOK2})}])
    bad = _fx2_sc(root, f"{a}..{b}")
    check("S2 換掉原封不動的 hook(起點就有)→ 照舊點名裁判檔", any("裁判檔" in x and "scripts/hooks/pre-push" in x for x in bad), bad)
    check("S2 換掉的 hook 雖點名裁判檔,擴散與相對量不算它", not any(("落點外" in x or "擴散" in x) and "pre-push" in x for x in bad), bad)
    # S2 第四列:舊安裝(起點有 hook、沒有指紋清單)第一次更新:換掉 hook 並新建清單 → 照舊點名
    root, (a, b) = _fx2_sc_repo([{"app/Foo.kt": foo, "scripts/hooks/pre-push": _FX2_HOOK},
                                 {"app/Foo.kt": foo2, "scripts/hooks/pre-push": _FX2_HOOK2, V: _fx2_manifest({"scripts/hooks/pre-push": _FX2_HOOK2})}])
    bad = _fx2_sc(root, f"{a}..{b}")
    check("S2 舊安裝第一次更新換掉 hook → 照舊點名裁判檔", any("裁判檔" in x and "scripts/hooks/pre-push" in x for x in bad), bad)
    # S2 第五列:範圍只有 git rm scripts/hooks/pre-push → 照舊點名、不回空清單
    root, (a, b) = _fx2_sc_repo([{"app/Foo.kt": foo, "scripts/hooks/pre-push": _FX2_HOOK, V: _fx2_manifest({"scripts/hooks/pre-push": _FX2_HOOK})},
                                 {"scripts/hooks/pre-push": None}])
    bad = _fx2_sc(root, f"{a}..{b}")
    check("S2 只刪掉工具 hook → 照舊點名裁判檔(裁判檔判斷在濾完是空的之前)", any("裁判檔" in x and "scripts/hooks/pre-push" in x for x in bad), bad)
    # 代碼審 r2 S2:把 hook 改名搬到別的目錄 → 舊路徑是 hook,照舊點名
    root, (a,) = _fx2_sc_repo([{"app/Foo.kt": foo, "scripts/hooks/pre-push": _FX2_HOOK, V: _fx2_manifest({"scripts/hooks/pre-push": _FX2_HOOK})}])
    (root / "tools").mkdir()
    _sp.run(["git", "-C", str(root), "mv", "scripts/hooks/pre-push", "tools/x"], capture_output=True)
    _sp.run(["git", "-C", str(root), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "mv hook", "--no-verify"], capture_output=True)
    b = _sp.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    bad = _fx2_sc(root, f"{a}..{b}")
    check("S2 git mv scripts/hooks/pre-push tools/x → 照舊點名裁判檔(看舊路徑)", any("裁判檔" in x and "scripts/hooks/pre-push" in x for x in bad), bad)
    # 代碼審 r2 E2 同類:錨點基準線是 20 萬層巢狀的 JSON → 當成讀不到(不崩)
    root, (a, b) = _fx2_sc_repo([{"app/Foo.kt": foo}, {"app/Foo.kt": foo2, "governance/anchor-baseline.json": "[" * 200000 + "]" * 200000}])
    try:
        bad = _fx2_sc(root, f"{a}..{b}")
    except RecursionError as e:
        bad = e
    check("E2 錨點基準線超深巢狀 → 小改動閘照判、不崩", bad == [], bad)
    # 代碼審 r3 E2:anchors 不是物件或不能迭代 → 當成讀不到
    for anc in ('{"anchors": 5}', '{"anchors": true}'):
        root, (a, b) = _fx2_sc_repo([{"app/Foo.kt": foo}, {"app/Foo.kt": foo2, "governance/anchor-baseline.json": anc}])
        try:
            bad = _fx2_sc(root, f"{a}..{b}")
        except TypeError as e:
            bad = e
        check(f"E2 錨點基準線 {anc} → 小改動閘照判、不丟 TypeError", bad == [], bad)
    # 代碼審 r3 E3:路徑含 TAB 的 hook(-z numstat 路徑不跳脫)→ 那一列不能丟,照點名裁判檔
    root, (a, b) = _fx2_sc_repo([{"app/Foo.kt": foo}, {"app/Foo.kt": foo2, "scripts/hooks/a\tb.py": "x = 1\n"}])
    bad = _fx2_sc(root, f"{a}..{b}")
    check("E3 新增 scripts/hooks/a<TAB>b.py → 點名裁判檔", any("裁判檔" in x and "a\tb.py" in x for x in bad), bad)
    # 代碼審 r4 E2:-z 解析不對路徑 strip、不把 \r 轉成 \n(檔名前後空白、含 \r 的檔名原樣回來)
    root, (a, b) = _fx2_sc_repo([{"app/Foo.kt": foo}, {"app/ Sp.kt ": "x\n", "app/c\rr.kt": "y\n", "app/Foo.kt": foo2}])
    files, _w = _load_lumos_inproc()._sc_changed_files(root, f"{a}..{b}", "docs/x-knowledge")
    got = sorted(f[0] for f in (files or []))
    check("E2 _sc_changed_files:檔名前後空白、含 \\r 的原樣回來", got == sorted(["app/ Sp.kt ", "app/c\rr.kt", "app/Foo.kt"]), got)


def t_small_change_vendored_state_once():
    """[實驗回饋小修第二批 代碼審 r1 R1/G3/A2] 小改動閘同一段範圍的工具副本狀態只算一次:改動碰到 hook(要判裁判檔)時,起點、終點的
    _vendored_state 各算一次(不是工具副本清單一遍、裁判檔又一遍);改動裡沒有工具檔名時一次都不算;_vendored_skip 帶改動路徑清單、
    清單裡沒有工具檔名就直接回空集合。守的錯:每支工具檔各跑一次 git show 的工作重複兩遍、捷徑寫兩份正規化不一。"""
    m = _load_lumos_inproc()
    V = ".lumos/vendored.json"
    foo, foo2 = "class Foo\n", "class Foo\nval x = 1\n"
    root, (a, b) = _fx2_sc_repo([{"app/Foo.kt": foo, "scripts/hooks/pre-push": _FX2_HOOK, V: _fx2_manifest({"scripts/hooks/pre-push": _FX2_HOOK})},
                                 {"app/Foo.kt": foo2, "scripts/hooks/pre-push": _FX2_HOOK2, V: _fx2_manifest({"scripts/hooks/pre-push": _FX2_HOOK2})}])
    calls = []
    orig = m._vendored_state
    m._vendored_state = lambda r, ref=None, **_k: (calls.append(ref), orig(r, ref))[1]
    try:
        env = m.Env(root / "docs" / "x-knowledge")
        bad = m._small_change_check(env, root, f"{a}..{b}", "Projects/甲_計劃.md", env.notes["Projects/甲_計劃.md"])
        check("★前置★ 碰到 hook 照點名裁判檔", any("裁判檔" in x for x in bad), bad)
        check("R1 碰到 hook 時同一範圍只算一次起點、一次終點", sorted(calls) == sorted([a, b]), calls)
        calls.clear()
        root2, (a2, b2) = _fx2_sc_repo([{"app/Foo.kt": foo}, {"app/Foo.kt": foo2}])
        env2 = m.Env(root2 / "docs" / "x-knowledge")
        m._small_change_check(env2, root2, f"{a2}..{b2}", "Projects/甲_計劃.md", env2.notes["Projects/甲_計劃.md"])
        check("R1 改動裡沒有工具檔名 → 一次都不算", calls == [], calls)
        calls.clear()
        got = m._vendored_skip(root, f"{a}..{b}", paths=["app/Foo.kt", "./app/x.kt"])
        check("R1 _vendored_skip 帶的路徑清單沒有工具檔名 → 直接回空集合、不算狀態", got == frozenset() and calls == [], (got, calls))
        got = m._vendored_skip(root, f"{a}..{b}", paths=["./scripts/hooks/pre-push"])
        check("R1 路徑清單照 _posix_norm 正規化後比(./scripts/hooks/pre-push 也算工具檔名)", len(calls) == 2, calls)
    finally:
        m._vendored_state = orig


def t_prepush_hook_calls_spec_gate_push_check():
    """[雙向門放行 S11 掛接] pre-push hook 真的呼叫了 spec-gate --push-check(不然上面那幾支只證明指令能用)。"""
    hook = Path(GRAPHCTL).resolve().parent / "hooks" / "pre-push"
    if not hook.is_file():
        raise _SrcOnly("找不到 pre-push(非來源 repo)")
    import re as _re
    t = hook.read_text(encoding="utf-8")
    check("① hook 有 spec-gate --push-check 且 rc1 會 exit 1", 'spec-gate --push-check' in t and _re.search(r'sg_rc"? -eq 1', t) is not None, "")


def t_doctor_escape_by_door():
    """[雙向門放行 S6] 健檢按門與階段印放行數與逃逸數;門檻分子只數 precision 不是 round 的列;印每份風險低計劃條款數/紅測試數。"""
    import json as _j
    d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "tw6")
    _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:t_red]", "- [S2] 系統應存檔 [test:t_red2]"])
    run(kg, "spec-gate", "Projects/甲_計劃", expect_rc=0)
    run(kg, "loop", "escape", "--defect-ref", "測試佐證", "甲", "--stage", "CI", "--severity", "major", "--desc", "CI 紅了一支", expect_rc=0)
    log = kg.parent / ".escape-log.jsonl"
    with open(log, "a", encoding="utf-8") as f:
        f.write(_j.dumps({"ts": "2026-09-17T10:00:00+08:00", "token": "ESC-r", "loop": "甲", "stage": "code-loop", "severity": "blocker", "desc": "輪級粗判", "auto": True, "precision": "round", "plan_risk": "low"}, ensure_ascii=False) + "\n")
    import re as _re
    r = run(kg, "doctor")
    out = r.stdout[r.stdout.find("S14"):] if "S14" in r.stdout else r.stdout
    out = out[:out.find("\n\n") + 2000] if out else out
    check("① 有風險低那一段、放行 1 份", "風險低計劃放行 1 份" in out, out[-1500:])
    check("② 按階段列出 CI 1 筆", _re.search(r"逃逸\(風險低計劃\)按階段:[^\n]*CI 1", out) is not None, out[-1500:])
    check("③ 門檻分子排掉 precision=round:blocker 級逃逸 0、major 以上 1", "blocker 級逃逸 0 份" in out and "major 以上 1 份" in out, out[-1500:])
    # 2026-10-15 起標明是規格閘當時的紅數(Projects/筆記指令健檢與規格閘小修_計劃 S26)
    check("④ 印條款數與紅測試數", _re.search(r"甲:規格閘當時 條款 2/紅 2", out) is not None, out[-1500:])
