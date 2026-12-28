# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_need_quotes:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821


# ═══ 計劃骨架自帶〈需求原話〉、沒有算數的原話要提醒(Projects/沒擠進五題的照樣列出來_計劃)═══
# 判準來源:計劃〈預期值表〉S1、S2、S4、S5、S7 各列(輸入照抄、預期照抄)。
_NQ_HINT = "人說過的話一字不改放進來。\n"
_NQ_NONE = "## 需求原話 裡還沒有算數的原話"


def _nq_gate(plan):
    """這份計劃跑規格閘 → 細節出處那一行(沒印回空字串)。"""
    import shutil
    d, v = _so_repo(plan)
    try:
        r = run(v, "spec-gate", "P_計劃", "--no-run")
        return next((ln for ln in r.stdout.splitlines() if "細節出處" in ln), "")
    finally:
        shutil.rmtree(d, ignore_errors=True)


def _nq_plan(quotes=_NQ_HINT, **kw):
    """〈需求原話〉裡放 quotes 的計劃,有一條條款。"""
    return _so_plan_text(quotes=quotes, clauses=_SO_C, **kw)


# 規格閘那一行的前段與後段,2026-12-27 用改動前的程式印出來照抄(比對「一個字不變」用,不從程式算)
_NQ_COUNTS = "[spec-gate] 細節出處: 條款 人說的 0/原本就這樣 0/AI 補的 1"
_NQ_OLD = "[spec-gate] 細節出處: 條款 1 條都沒查(這份用的是舊寫法,那一節不再讀,誰定的請看原文)"      # Projects/預期結果寫是誰定的_計劃 S12:有舊的兩節就只說沒查
_NQ_TAIL = (";跟改動前那一版比,程式與測試都還沒有改動,沒有測試寫死的值可查;預期值表裡還沒有人確認的值 {n} 題(動工前先問:lumos spec-origin 'P_計劃';只提示不擋;"
            "一般專案沒人回答就停下來等(只停受影響的部分,判不出就當作受影響),標記不等於可以動工)")
_NQ_QUOTED = ";沒有具體值的決定(順序、失敗怎麼辦)還沒請 AI 列過:lumos spec-origin 'P_計劃' --decisions before;計劃還沒有 ## 用自己的話重述,動工前用自己的話寫目標與要解決的問題"


def t_new_project_quote_section():
    """[沒問到的照列 S1] 新計劃的骨架在〈為什麼〉之前有一節〈需求原話〉,讀起來 0 筆算數、0 筆不算數。
    翻紅釘:骨架拿掉那一節 → 第一條紅;提示句寫成 `- [Q1] …` 的樣子 → 第二條紅。"""
    d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "nq1")
    run(kg, "new", "project", "骨架_計劃", expect_rc=0)
    txt = read(kg / "Projects" / "骨架_計劃.md")
    heads = [ln for ln in txt.splitlines() if ln.startswith("## ")]
    check("S1 〈需求原話〉在〈為什麼〉前面,各一節", heads[:2] == ["## 需求原話", "## 為什麼"] and heads.count("## 需求原話") == 1, str(heads))
    m = _load_lumos_inproc()
    check("S1 讀起來 0 筆算數、0 筆不算數", m._so_quote_section(txt) == (True, [], []), txt)


def t_new_project_quote_section_answer():
    """[沒問到的照列 S2] 回答登記到剛建好的骨架:落在那一節,原話、題目、每個選項都讀得出來。
    翻紅釘:骨架沒有那一節(登記會另開在檔尾)→ 位置那條紅;提示句弄壞下一筆的讀法 → 讀出來那條紅。"""
    import json as _j
    d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "nq2")
    run(kg, "new", "project", "骨架_計劃", expect_rc=0)
    ask = Path(f"{d}-asked.json")
    ask.write_text(_j.dumps([{"question": "第一版要做到哪?", "options": {"A": "全做", "B": "不做"}, "now": "A"}], ensure_ascii=False), encoding="utf-8")
    try:
        run(kg, "spec-origin", "骨架_計劃", "--asked", str(ask), "--quote=A", expect_rc=0)
    finally:
        ask.unlink()
    txt = read(kg / "Projects" / "骨架_計劃.md")
    sec = txt.split("## 需求原話", 1)[1].split("## 為什麼", 1)[0]
    check("S2 落在〈需求原話〉那一節", all(w in sec for w in ("> A", "第一版要做到哪?", "全做", "不做")), txt)
    m = _load_lumos_inproc()
    _has, ok, bad = m._so_quote_section(txt)
    q = ok[0] if len(ok) == 1 else {}
    check("S2 讀得出 1 筆算數", (len(ok), bad) == (1, []) and ok[0]["text"] == "A", str((ok, bad)))
    check("S2 題目與兩個選項讀得出來,選中的是「全做」、照這樣", (q.get("asked"), q.get("opts"), (q.get("answer") or {}).get("as_is"))
          == ("第一版要做到哪?", [{"k": "A", "t": "全做"}, {"k": "B", "t": "不做"}, {"now": "A", "key": "A"}], True), str(q))


def t_spec_origin_empty_quote_reminder():
    """[沒問到的照列 S4] 有〈需求原話〉、沒有一筆算數的,也沒有舊寫法的兩節:提醒還沒放原話,後面的題數與指令一字不變。
    翻紅釘:只看標題在不在 → 每一條紅;題數那段一起換掉 → 相等的每一條紅。"""
    head = "[spec-gate] 細節出處: " + _NQ_NONE
    for nm, plan, want in (
            ("只有提示句", _nq_plan(), head + _NQ_TAIL.format(n=0)),
            ("只有提示句,表裡有一個沒人確認的值", _nq_plan(table="| S1 | 一筆 | 最多 70 題 | 使用者 |"), head + _NQ_TAIL.format(n=1)),
            ("寫了 Q1 沒有引用行", _nq_plan("- [Q1] 使用者 2026-12-01\n"), head + "(另有 1 筆不算數)" + _NQ_TAIL.format(n=0)),
            ("還有舊寫法的〈AI 提案〉", _nq_plan() + "\n## AI 提案\n\n- [P1] Claude 2026-12-01\n", _NQ_OLD + _NQ_TAIL.format(n=0)),
            ("整節寫在 HTML 註解裡", _so_plan_text(clauses=_SO_C) + "\n<!--\n## 需求原話\n\n" + _SO_Q + "-->\n", head + "(另有 1 筆不算數)" + _NQ_TAIL.format(n=0))):
        got = _nq_gate(plan)
        check(f"S4 {nm}", got == want, got)


def t_spec_origin_empty_quote_unchanged():
    """[沒問到的照列 S5] 沒有那一節、有一筆算數的原話、生效日之前的舊計劃:那一行跟改動前一字不差(對照字串是改動前印的);有舊寫法的〈出處舉證〉只說沒查。
    翻紅釘:看到〈出處舉證〉還說 AI 補的 → 舊寫法那條紅;不看生效日 → 舊計劃那條紅;有原話也提醒 → 原話那條紅。"""
    old = "2026-12-15"
    for nm, plan, want in (
            ("整節刪掉", _so_plan_text(clauses=_SO_C), "[spec-gate] 細節出處: 計劃還沒有 ## 需求原話;把人說過的話逐字放進去,再跑 lumos spec-origin 'P_計劃' 看哪些細節是 AI 補的(只提示不擋)"),
            ("一筆算數的原話", _nq_plan(_SO_Q), _NQ_COUNTS + _NQ_TAIL.format(n=0) + _NQ_QUOTED),
            ("空的一節,有舊寫法的〈出處舉證〉", _nq_plan(claims="| S1 | 原本就這樣 | x |"), _NQ_OLD + _NQ_TAIL.format(n=0)),
            ("舊計劃,空的一節", _nq_plan(created=old), _NQ_COUNTS + _NQ_TAIL.format(n=0)),
            ("舊計劃,沒有那一節", _so_plan_text(clauses=_SO_C, created=old), "")):
        got = _nq_gate(plan)
        check(f"S5 {nm}", got == want, got)


def t_spec_origin_empty_quote_report():
    """[沒問到的照列 S7] spec-origin 的報告:有那一節、裡面一筆原話都沒有,提醒把原話放進去;有算數的、有寫了不算數的照舊。
    翻紅釘:空的一節照舊什麼都不說 → 第一條紅;有原話也提醒 → 第二條紅;不算數的也講「沒有照格式寫的」→ 第三條紅。"""
    import shutil
    none = "需求原話:0 筆算數(## 需求原話 裡沒有照格式寫的原話:把人說過的話逐字放進去)"
    for nm, plan, want in (
            ("空的一節", _nq_plan(), none),
            ("空的一節,舊計劃也講(人主動跑的)", _nq_plan(created="2026-12-15"), none),
            ("空的一節,AI 提案有一筆壞的", _nq_plan() + "\n## AI 提案\n\n- [P1] Claude 2026-12-01\n", none),
            ("一筆算數", _nq_plan(_SO_Q), "需求原話:1 筆算數"),
            ("一筆不算數", _nq_plan("- [Q1] 使用者 2026-12-01\n"), "需求原話:0 筆算數"),
            ("沒有那一節,只有出處舉證", _so_plan_text(clauses=_SO_C, claims="| S1 | 原本就這樣 | x |"), "需求原話:0 筆算數"),
            ("沒有那一節", _so_plan_text(clauses=_SO_C), "需求原話:0 筆算數(計劃還沒有 ## 需求原話 這一節:把人說過的話逐字放進去)")):
        d, v = _so_repo(plan)
        try:
            r = run(v, "spec-origin", "P_計劃", expect_rc=0)
            got = next((ln for ln in r.stdout.splitlines() if ln.startswith("需求原話:")), "")
            check(f"S7 {nm}", got == want, got)
        finally:
            shutil.rmtree(d, ignore_errors=True)


def t_new_project_next_step_pointer():
    """[沒問到的照列 S8] 開計劃時一定會看到的兩處(指令印的提示、骨架正文)都寫下一步:讀哪一份的哪一段、用哪個指令登記。
    真流程有三場 AI 沒打開那份手冊,只看得到這兩處。翻紅釘:任一處拿掉讀哪一段或登記指令 → 那一處的紅。"""
    d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "nq8")
    out = run(kg, "new", "project", "骨架_計劃", expect_rc=0).stdout
    head = read(kg / "Projects" / "骨架_計劃.md").split("\n---\n", 1)[1].split("## 需求原話", 1)[0]
    for nm, txt in (("建檔提示", out), ("骨架開頭", head)):
        check(f"S8 {nm}寫讀哪一段", "lumos-project-notes" in txt and "SKILL.md〈2. 動手前〉" in txt and "新需求" in txt, txt)
        check(f"S8 {nm}寫用哪個指令登記,而且講自己先定的也要", "lumos question-add" in txt and "你自己先定的" in txt, txt)


def t_spec_gate_unregistered_questions():
    """[沒問到的照列 S9] 內文另開一節待決的事、開頭欄位一題都沒有的新計劃:規格閘提醒一行,不改回傳碼。
    翻紅釘:不提醒 → 前四條紅;不看欄位有沒有題 → 已登記那條紅;不看生效日 → 舊計劃那條紅;不管註解、不管標題寫了「已」、不管清單讀不讀得懂 → 各自那條紅;比對放寬到整行有「待」→ 待辦那條紅;提醒改成擋(提早結束)→ 其餘輸出那條紅。"""
    import shutil
    new, old = "2026-12-16", "2026-12-15"
    pq = "pending_questions:\n  - id: Q1\n    text: 要不要做\n    class: 需求\n    stage: 驗證\n    status: 待人\n"
    for nm, title, created, fm, want in (
            ("待裁決", "待裁決", new, "", True), ("待決問題", "待決問題(先放這裡)", new, "", True), ("待人裁", "待人裁", new, "", True), ("待確認,欄位是空清單", "待確認", new, "pending_questions: []\n", True),
            ("已經登記", "待決問題", new, pq, False), ("舊計劃", "待決問題", old, "", False), ("待辦不算", "待辦", new, "", False), ("內文提到、不是標題", None, new, "", False), ("標題在程式碼圍欄裡", "範例\n\n```\n## 待決問題\n```", new, "", False),
            ("標題在註解裡", "範例\n\n<!--\n## 待決問題\n-->", new, "", False), ("標題寫明已經裁完", "待人裁(2026-12-20 已裁)", new, "", False), ("清單讀不懂", "待決問題", new, "pending_questions:\n  - 隨便寫\n", False)):
        body = _so_plan_text(quotes=_SO_Q, clauses=_SO_C, created=created).replace("\n---\n# P\n", f"\n{fm}---\n# P\n", 1) + (f"\n## {title}\n\n- 退到什麼時候\n" if title else "\n待決問題:沒有\n")
        d, v = _so_repo(body)
        try:
            r = run(v, "spec-gate", "P_計劃", "--no-run")
            hit = [ln for ln in r.stdout.splitlines() if ln.startswith("[spec-gate] 待決問題: ⚠")]
            check(f"S9 {nm}:{'提醒' if want else '不提醒'}", len(hit) == int(want), r.stdout[-700:])
            check(f"S9 {nm}:規格閘真的走過待決問題那一步", ("清單無法判定" if nm == "清單讀不懂" else "[spec-gate] 條款綁定:") in r.stdout, r.stdout[-700:])
            if want:
                check(f"S9 {nm}:講出是哪一節、怎麼登記", f"「## {title}」" in "".join(hit) and "lumos question-add" in r.stdout and "SKILL.md〈2. 動手前〉" in r.stdout, r.stdout[-700:])
                base, bv = _so_repo(body.replace(f"\n## {title}\n", "\n## 其他\n"))
                try:
                    b0 = run(bv, "spec-gate", "P_計劃", "--no-run")
                    rest = [ln for ln in r.stdout.splitlines() if ln not in hit and not ln.startswith("    lumos question-add ")]
                    check(f"S9 {nm}:只提示,拿掉提醒兩行之後,輸出與回傳碼跟沒有那一節一樣", rest == b0.stdout.splitlines() and b0.returncode == r.returncode, f"{r.returncode} {b0.returncode}\n{r.stdout[-500:]}\n---\n{b0.stdout[-500:]}")
                finally:
                    shutil.rmtree(base, ignore_errors=True)
        finally:
            shutil.rmtree(d, ignore_errors=True)
