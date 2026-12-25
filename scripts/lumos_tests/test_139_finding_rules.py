# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_139_finding_rules:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 選項代號回答與沒答的題(Projects/選項代號回答與沒答的題_計劃)──

def _sa_q(i, now="A", opts="ABC", **kw):
    """題目檔裡的一題。"""
    return {"question": f"第 {i} 件事怎麼處理?", "options": {k: f"做法{i}{k}" for k in opts}, "now": now, **kw}


def _sa_ask(d, v, qs, reply, *extra, rc=0):
    """登記一次回答:題目檔放 repo 外面。"""
    import json as _j
    p = Path(f"{d}-asked.json")
    p.write_text(qs if isinstance(qs, str) else _j.dumps(qs, ensure_ascii=False), encoding="utf-8")
    try:
        return run(v, "spec-origin", "P_計劃", "--asked", str(p), f"--quote={reply}", *extra, expect_rc=rc)
    finally:
        p.unlink()


def t_spec_asked_codes():
    """[選項代號 S2] 代號怎麼拆:只有字母、或題號加字母;其他一律說不清楚。預期值照計劃〈預期值表〉S1、S2 與〈AI 自己補的決定〉第 4、5 點手寫。
    翻紅釘:字數不同照樣對前幾題 → 「bba」那條紅;題號重複取後面 → 「1A 1B」那條紅;吃掉看不懂的字 → 「第三題」那條紅。"""
    m = _load_lumos_inproc()
    ok = lambda s, n: m._sa_codes(s, n)
    for s, n, want in (("bbaaa", 5, {1: "B", 2: "B", 3: "A", 4: "A", 5: "A"}), ("1A 2B", 3, {1: "A", 2: "B"}), ("2b1a", 2, {1: "A", 2: "B"}), ("\uff22\uff22\uff21", 3, {1: "B", 2: "B", 3: "A"}),
                       (" b, b、a ", 3, {1: "B", 2: "B", 3: "A"}), ("1. A\n2) b", 2, {1: "A", 2: "B"}), ("1:A;3:C。", 3, {1: "A", 3: "C"}), ("b", 1, {1: "B"}), ("10A", 10, {10: "A"})):
        check(f"選項代號 S2 拆得開:{s!r}", ok(s, n) == (want, None), str(ok(s, n)))
    for s, n, why in (("bbaa", 5, "5 題"), ("bbaaaa", 5, "6 個"), ("1A 1B", 3, "第 1 題寫了兩次"), ("4A", 3, "沒有第 4 題"), ("12A", 3, "沒有第 12 題"), ("0A", 3, "沒有第 0 題"), ("bbaaa,第三題要小心", 5, "別的字"), ("1 2A", 12, "看不出"), ("1 2", 2, "看不出"), ("A1 B2", 2, "看不出"),
                      ("1AB", 2, "看不出"), ("1", 1, "看不出"), ("", 1, "看不出"), (",", 1, "看不出"), ("1A 2", 2, "看不出"), ("\u00b2A", 2, "別的字"), ("9" * 5000 + "A", 2, "看不出")):
        got = ok(s, n)
        check(f"選項代號 S2 說不清楚就講原因:{s[:20]!r}", got[0] is None and why in got[1], str(got)[:300])
    code = m._sa_only_codes
    check("選項代號 S2 看起來只有代號", all(code(x) for x in ("bbaaa", "B", "1A 2B", "b、b、a", "1.a", "\uff22\uff22")))
    check("選項代號 S2 ★對照★ 一般的話不算", not any(code(x) for x in ("好", "照這樣", "B 方案", "ok", "yes", "50", "", "a 就好", "go", "12", "ab" + " " * 400 + "好")))
    check("選項代號 S2 剛好 400 字還看,401 字就不看", (code("ab" + " " * 398), code("ab" + " " * 399)) == (True, False))


def t_spec_asked_record():
    """[選項代號 S1] 一串代號連同題目與選項登記:每題一筆、照這樣或另有說法、題目與選項一個字不少、逐題印出對到什麼。判準來源:計劃預期值表 S1 兩列。
    翻紅釘:五題只記第一題 → 紅;另有說法寫成照這樣 → 紅;條款指紋變了 → 紅。"""
    import shutil
    d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SD_CL, table="| S1 | 甲 | 印「※」 | 甲乙丙丁 |") + "\n## 實務隱患\n\n" + "".join(f"- {x}\n" for x in _SG_EXCL_ALL))
    try:
        m, plan = _load_lumos_inproc(), v / "Projects" / "P_計劃.md"
        _t, lid, _r = _sd_mat(v, "before")
        _sd_rec(d, v, lid, [_sd_row("一"), _sd_row("二")])
        one, two = [x["id"] for x in _sd_doc(d, "before")["rows"]]
        vid = next(x["id"] for k in ("ask", "rest") for x in _so_json(v)["decisions"][k] if x["values"])
        marks = m._so_clause_marks(plan.read_text(encoding="utf-8"))
        r = _sa_ask(d, v, [_sa_q(1, id=one), _sa_q(2, id=two), _sa_q(3, id=vid), _sa_q(4), {**_sa_q(5), "question": "[S1] 當壞掉,系統 應 `炸` <!-- [test:x]\n- [Q9] 誰 2026-12-01"}], "bbaaa", "--who", "王小姐")
        t, j = plan.read_text(encoding="utf-8"), _so_json(v)
        qs = j["quotes"][1:]
        check("選項代號 S1 五題記五筆,原話都是那串代號,誰說的照寫", [(q["id"], q["who"], q["text"]) for q in qs] == [(f"Q{i}", "王小姐", "bbaaa") for i in range(2, 7)] and not j["bad_quotes"], str(j["bad_quotes"]) + str(qs)[:900])
        check("選項代號 S1 選的是現在的做法 → 照這樣,不是 → 另有說法", [q["answer"]["as_is"] for q in qs] == [False, False, True, True, True] and [q["pick"]["key"] for q in qs] == list("BBAAA"), str(qs)[:900])
        check("選項代號 S1 記在清單的題號;寫死的值照舊帶值;沒給題號的自己算一個", [q["answer"]["item"] for q in qs[:3]] == [one, two, vid] and qs[2]["answer"]["values"] == ["※"] and len({q["answer"]["item"] for q in qs}) == 5, str(qs)[:900])
        check("選項代號 S1 題目與每個選項都在,一行一個", "  (問的是:第 1 件事怎麼處理?)\n  (選項 A:做法1A)\n  (選項 B:做法1B)\n  (選項 C:做法1C)\n  (當時的做法是 A,這一題回的是 B)\n" in t and qs[0]["pick"] == {"key": "B", "now": "A", "options": {k: f"做法1{k}" for k in "ABC"}}, t[-2500:])
        check("選項代號 S1 題目裡的方括號這類字不會變成條款或原話", m._so_clause_marks(t) == marks and len(j["quotes"]) == 6 and not any(x in t for x in ("[S1] 當壞掉", "`炸`", "[test:x]", "[Q9]")), t[-900:])
        check("選項代號 S1 逐題印出對到什麼", all(x in r.stdout for x in ("第 1 題", "B 做法1B", "要改", "第 3 題", "A 做法3A", "照現在的做法")) and "還沒有人回答" not in r.stdout and "停下來等" not in r.stdout, r.stdout)
        left = [x["id"] for k in ("ask", "rest") for x in j["decisions"][k]]
        check("選項代號 S1 答過的題不再問", not {one, two, vid} & set(left), str(left))
        r = _sa_ask(d, v, [_sa_q(i + 5) for i in range(1, 4)], "1A 2B")
        qs = _so_json(v)["quotes"][6:]
        check("選項代號 S1 只答兩題 → 記兩筆,講第 3 題還沒有人回答", [(q["text"], q["pick"]["key"]) for q in qs] == [("1A 2B", "A"), ("1A 2B", "B")] and "第 3 題還沒有人回答" in r.stdout and "一般專案沒人回答就停下來等" in r.stdout, r.stdout)
        check("選項代號 S1 沒答的題先前答過 → 講記在哪一筆,不說還沒有人回答", "第 2 題這次沒答,先前記在 Q8" in _sa_ask(d, v, [_sa_q(i + 5) for i in range(1, 4)], "1A").stdout)
        o = _sa_ask(d, v, [_sa_q(6), _sa_q(7)], "1A").stdout
        check("選項代號 S1 漏的題先前全答過 → 不提醒停下來等", "先前記在" in o and "停下來等" not in o, o)
        for i, nm in ((one, "決定"), (vid, "寫死的值")):      # 兩題都已經不在「要問的題」裡:答過就不列了
            _sa_ask(d, v, [_sa_q(1, id=i)], "a")
            _sa_ask(d, v, [_sa_q(1, id=i)], "c")
            q = _so_json(v)["quotes"][-1]
            check(f"選項代號 S1 選過照現在的做法、後來改口({nm})→ 用原本的題號再登記一筆", (q["answer"]["item"], q["answer"]["as_is"], q["pick"]["key"]) == (i, False, "C") and q["answer"]["values"] == (["※"] if i == vid else []), str(q))
        run(v, "spec-origin", "P_計劃", "--answer", two, "--quote=照這樣就好", "--as-is", expect_rc=0)
        run(v, "spec-origin", "P_計劃", "--answer", two, "--quote=改主意了,不要", expect_rc=0)
        check("選項代號 S1 用 --answer 改口也一樣,當時問的題目照抄", plan.read_text(encoding="utf-8").count("  (問的是:二;當時的做法:顯示空白)\n") == 2 and _so_json(v)["quotes"][-1]["answer"]["as_is"] is False, plan.read_text(encoding="utf-8")[-900:])
        _sa_ask(d, v, [_sa_q(9, now="")], "c")
        q = _so_json(v)["quotes"][-1]
        check("選項代號 S1 現在的做法不在選項裡 → 另有說法", q["answer"]["as_is"] is False and q["pick"]["now"] == "" and "當時的做法不在選項裡,這一題回的是 C" in plan.read_text(encoding="utf-8"), str(q))
        r = _sa_ask(d, v, [{"question": "舊的訂單怎麼處理?", "options": {"A": "留著", "B": "扣款、刪除資料庫 DROP TABLE"}, "now": "A"}], "b")
        check("選項代號 S1 選項裡有高風險的字 → 講計劃的風險變高了", "從風險低變成風險高" in r.stdout and "選項或題目" in r.stdout, r.stdout)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_spec_asked_refuse():
    """[選項代號 S2] 對不起來、題目檔不對、沒登記的代號:回 2、講原因、計劃不動。判準來源:計劃預期值表 S2 兩列、S3。
    翻紅釘:先寫對得上的幾題 → 計劃不動那條紅;--answer 照收代號 → 最後幾條紅。"""
    import contextlib
    import io
    import json as _j
    import shutil
    d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SD_CL))
    try:
        plan = v / "Projects" / "P_計劃.md"
        _t, lid, _r = _sd_mat(v, "before")
        _sd_rec(d, v, lid, [_sd_row("一")])
        one = _sd_doc(d, "before")["rows"][0]["id"]
        t0, five = plan.read_text(encoding="utf-8"), [_sa_q(i) for i in range(1, 6)]
        bad = [("對不起來", five, "bbaa", "5 題"), ("題號重複", five[:3], "1A 1B", "第 1 題寫了兩次"), ("沒有那一題", five[:3], "4A", "沒有第 4 題"), ("沒有那個選項", [_sa_q(1), _sa_q(2, opts="AB")], "ac", "第 2 題沒有 C"),
               ("夾了別的字", five, "bbaaa,第三題要小心", "別的字"), ("缺 now", [{k: x for k, x in _sa_q(1).items() if k != "now"}], "a", "第 1 題"), ("只有一個選項", [_sa_q(1), _sa_q(2, opts="A")], "aa", "第 2 題"),
               ("now 不在選項裡", [_sa_q(1, now="D")], "a", "第 1 題"), ("題號不在清單裡", [_sa_q(1, id="d-00000000")], "a", "不在這次的清單裡"), ("題號重複登記", [_sa_q(1, id=one), _sa_q(2, id=one)], "aa", "同一題"), ("題目一樣", [_sa_q(1), _sa_q(1)], "aa", "同一題"),
               ("不是陣列", "{}", "a", "JSON 陣列"), ("空陣列", [], "a", "1 到 20 題"), ("太多題", [_sa_q(i) for i in range(21)], "a" * 21, "1 到 20 題"), ("不是物件", ["x"], "a", "第 1 題"), ("題目空白", [{**_sa_q(1), "question": " "}], "a", "第 1 題"),
               ("選項太長", [{**_sa_q(1), "options": {"A": "字" * 401, "B": "乙"}}], "a", "第 1 題"), ("選項不是字串", [{**_sa_q(1), "options": {"A": 1, "B": "乙"}}], "a", "第 1 題"), ("選項鍵不對", [{**_sa_q(1), "options": {"A": "甲", "I": "乙"}}], "a", "鍵是 A 到 H"),
               ("兩個選項一樣", [{**_sa_q(1), "options": {"A": "甲", "B": " 甲 "}}], "a", "第 1 題"), ("題號不是字串", [_sa_q(1, id=3)], "a", "id 有寫就要是"), ("半個表情符號", [{**_sa_q(1), "question": "x\ud800 怎麼辦"}], "a", "第 1 題")]
        m, f = _load_lumos_inproc(), Path(f"{d}-asked.json")
        env = m.Env(v)
        for nm, qs, reply, why in bad:      # 同一個程序裡叫,不每條都另開一次指令
            f.write_text(qs if isinstance(qs, str) else _j.dumps(qs), encoding="utf-8")
            o, e = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(o), contextlib.redirect_stderr(e):
                rc = m.cmd_spec_origin(env, "P_計劃", asked=str(f), quote=reply)
            check(f"選項代號 S2 {nm} → 擋下講原因、計劃不動", rc == 2 and why in e.getvalue() and not o.getvalue() and plan.read_text(encoding="utf-8") == t0, e.getvalue()[-400:])
        f.unlink()
        check("選項代號 S2 ★邊界★ 20 題、一個選項 400 字照收", all(m._sa_match({}, qs, "a" * len(qs))[1] is None for qs in ([_sa_q(i) for i in range(20)], [{**_sa_q(1), "options": {"A": "字" * 400, "B": "乙"}}])))
        check("選項代號 S2 回覆超過 400 字 → 不當成代號", "太長" in (m._sa_match({}, [_sa_q(1)], "a" + "," * 400)[1] or ""))
        r = run(v, "spec-origin", "P_計劃", "--asked", str(f), "--quote=a", expect_rc=2)
        check("選項代號 S2 題目檔不存在 → 擋下", "JSON 陣列" in r.stderr and plan.read_text(encoding="utf-8") == t0, r.stderr)
        r = _sa_ask(d, v, five, "bbaaa", "--who", "Claude", rc=2)
        check("選項代號 S2 AI 不能當回答的人", "像 AI" in r.stderr and plan.read_text(encoding="utf-8") == t0, r.stderr)
        for a in (["--asked", "x.json"], ["--asked", "x.json", "--quote=a", "--as-is"], ["--asked", "x.json", "--quote=a", "--answer", one], ["--asked", "x.json", "--quote=a", "--json"], ["--all", "--decisions", "before"]):
            r = run(v, "spec-origin", "P_計劃", *a, expect_rc=2)
            check(f"選項代號 S2 參數湊不起來就擋:{' '.join(a[2:]) or a[0]}", r.stderr.startswith("擋下:") and "題目檔" not in r.stderr and plan.read_text(encoding="utf-8") == t0, r.stderr)
        for reply in ("bbaaa", "B"):
            r = run(v, "spec-origin", "P_計劃", "--answer", one, f"--quote={reply}", expect_rc=2)
            check(f"選項代號 S2 --answer 只給代號({reply})→ 擋下、指到 --asked", "--asked" in r.stderr and plan.read_text(encoding="utf-8") == t0, r.stderr)
        plan.write_text(t0.replace("\n## 驗收條款", "- [Q2] 使用者 2026-12-02\n  > bbaaa\n\n## 驗收條款"), encoding="utf-8")
        j = _so_json(v)
        r = run(v, "spec-origin", "P_計劃", "--answer", one, "--quote=cache", expect_rc=2)
        check("選項代號 S2 cache 這種字也分不出是不是代號 → 擋下時講可以手寫", "手寫" in r.stderr, r.stderr)
        check("選項代號 S2 手寫的代號照算原話,但講沒有題目與選項", [q["id"] for q in j["quotes"]] == ["Q1", "Q2"] and [b["id"] for b in j["bad_quotes"]] == ["Q2"] and "--asked" in j["bad_quotes"][0]["why"], str(j["bad_quotes"]))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_spec_asked_material():
    """[選項代號 S3] 再出材料時附題目、選項與選了哪個;同一題改口以後面那次為準;手改壞的那幾行不當成登記過。判準來源:計劃預期值表 S3。
    翻紅釘:材料只附「> b」→ 紅;已問過的題不寫選了哪個 → 紅。"""
    import shutil
    d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SD_CL), base={_SD_KT: _SD_KT_OLD}, new={_SD_KT: _SD_KT_NEW})
    try:
        plan = v / "Projects" / "P_計劃.md"
        _t, lid, _r = _sd_mat(v, "before")
        _sd_rec(d, v, lid, [_sd_row("一")])
        one = _sd_doc(d, "before")["rows"][0]["id"]
        _sa_ask(d, v, [_sa_q(1, id=one, opts="AB")], "b")
        t = _sd_mat(v, "after")[0]
        check("選項代號 S3 那一筆原話底下附題目、選項、回的是哪個", "\n> b\n(回的是選項代號。當時問:第 1 件事怎麼處理?)\n(選項 A:做法1A)\n(選項 B:做法1B)\n(當時的做法是 A,這一題回的是 B)\n" in t, t[:1500])
        tail = t.split("\n## 已經問過的題\n", 1)[-1]
        check("選項代號 S3 已問過的題講選了哪個、當時的做法是哪個", f"- {one} 第 1 件事怎麼處理?;人回答:選了 B「做法1B」,當時的做法是 A「做法1A」(原話見 Q2)" in tail, tail)
        check("選項代號 S3 講已經改成他選的那個就不要列", "現在已經改成那個人選的" in tail, tail)
        _sa_ask(d, v, [_sa_q(1, opts="AB"), _sa_q(2, opts="AB", now="")], "aa")
        tail = _sd_mat(v, "after")[0].split("\n## 已經問過的題\n", 1)[-1]
        check("選項代號 S3 選現在的做法寫照這樣;現在的做法不在選項裡就不寫是哪個", "人回答:照這樣,選了 A「做法1A」(原話見 Q3)" in tail and "人回答:選了 A「做法2A」(原話見 Q4)" in tail, tail)
        t = plan.read_text(encoding="utf-8")
        for nm, a, b in (("選了沒有的選項", "這一題回的是 B)", "這一題回的是 D)"), ("當時的做法不在選項裡卻寫了代號", "當時的做法是 A,這一題回的是 B)", "當時的做法是 E,這一題回的是 B)"),
                         ("同一個選項寫兩行", "  (選項 A:做法1A)\n", "  (選項 A:別的)\n  (選項 A:做法1A)\n"), ("選項那行後面多了字", "  (選項 B:做法1B)\n", "  (選項 B:做法1B)了\n"), ("標頭寫另有說法、選的卻是當時的做法", "當時的做法是 A,這一題回的是 B)", "當時的做法是 B,這一題回的是 B)")):
            plan.write_text(t.replace(a, b, 1), encoding="utf-8")
            j = _so_json(v)
            check(f"選項代號 S3 手改壞({nm})→ 不當成登記過,講出來", b in t.replace(a, b, 1) and "pick" not in next(q for q in j["quotes"] if q["id"] == "Q2") and any(x["id"] == "Q2" for x in j["bad_quotes"]), str(j["bad_quotes"]))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_spec_asked_claims():
    """[選項代號 S4] 選中的選項可以當「AI 提案、人同意」的依據;沒選的、標成人說的都不算;改選之後以後面那次為準。判準來源:計劃預期值表 S4。
    翻紅釘:整題所有選項都算同意 → 15 分鐘那條紅;算成人說的 → 人說的那條紅。"""
    import shutil
    cl = "- [S1] 當下單,系統 應 保留 30 分鐘 [test:a]\n- [S2] 當付款,系統 應 保留 15 分鐘 [test:b]\n- [S3] 當退單,系統 應 保留 30 分鐘 [test:c]\n"
    claims = "| S1 | AI 提案、人同意 | Q2「保留 30 分鐘」 |\n| S2 | AI 提案、人同意 | Q2「保留 15 分鐘」 |\n| S3 | 人說的 | Q2「保留 30 分鐘」 |"
    d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=cl, claims=claims, table="| S1 | 甲 | 等「30」分鐘 | 甲乙丙丁 |\n| S2 | 甲 | 等「15」分鐘 | 甲乙丙丁 |"))
    try:
        q = {"question": "沒付款的訂單留多久?", "options": {"A": "保留 15 分鐘", "B": "保留 30 分鐘"}, "now": "A"}
        _sa_ask(d, v, [q], "b")
        j = _so_json(v)
        check("選項代號 S4 引選中的 → AI 提案、人同意,依據把人的回覆一起留", j["claims"]["S1"]["state"] == "agreed" and j["claims"]["S1"]["basis"] == ["Q2「保留 30 分鐘」", "Q2「b」"], str(j["claims"]["S1"]))
        check("選項代號 S4 引沒選的 → AI 補的", j["claims"]["S2"]["state"] == "ai" and "原文裡" in j["claims"]["S2"]["why"], str(j["claims"]["S2"]))
        check("選項代號 S4 標成人說的 → AI 補的(字是 AI 寫的)", j["claims"]["S3"]["state"] == "ai", str(j["claims"]["S3"]))
        check("選項代號 S4 選中的值不再問,沒選的照問", "30" in j["from_agreed"] and "30" not in _so_vals([*j["ask"], *j["rest"]]) and "15" in _so_vals([*j["ask"], *j["rest"]]), str(j["ask"]))
        out = run(v, "spec-origin", "P_計劃", expect_rc=0).stdout
        check("選項代號 S4 人讀版也標", "S1 AI 提案、人同意 — Q2「保留 30 分鐘」" in out, out)
        _sa_ask(d, v, [q], "a")
        j = _so_json(v)
        check("選項代號 S4 改選之後,前一次選的不再算", j["claims"]["S1"]["state"] == "ai" and "30" in _so_vals([*j["ask"], *j["rest"]]) and "15" not in _so_vals([*j["ask"], *j["rest"]]), str(j["claims"]["S1"]))
        m = _load_lumos_inproc()
        pick = lambda text: [m._so_quotes("## 需求原話\n\n- [Q1] 使用者 2026-12-01 答 d-11111111 照這樣\n  > 1:A;2:A\n  (問的是:怎麼辦?)\n  (選項 A:" + text + ")\n  (選項 B:不要)\n  (當時的做法是 A,這一題回的是 A)\n")[1]]
        check("選項代號 S4 代號裡的 1、2 是題號,不算人說過的值", not m._so_human_source(pick("照舊")[0]).has("num", "2"))
        said = lambda text: m._so_quotes(f"## 需求原話\n\n- [Q1] 使用者 2026-12-01\n  > {text}\n")[1]
        check("選項代號 S4 手寫的 cache 照算人說過的字", m._so_human_source(said("cache")).has("word", "cache"))
        got = m._so_claims(_so_plan_text(clauses="- [S1] 當下單,系統 應 印 2 次 [test:a]\n", claims="| S1 | AI 提案、人同意 | Q1「2 B」 |"), pick("2 B")[0], None, m._so_deadline())["claims"]["S1"]
        check("選項代號 S4 選中的選項本身長得像代號,照樣可以引", got["state"] == "agreed", str(got))
        num = lambda text: m._so_claims(_so_plan_text(clauses="- [S1] 當下單,系統 應 印 2 次 [test:a]\n", claims="| S1 | 人說的 | Q1「2 B」 |"), said(text), None, m._so_deadline())["claims"]["S1"]
        check("選項代號 S4 題號當不了舉證的值;★對照★ 一般的話裡的 2 可以", (num("1 A, 2 B")["state"], num("要 2 B 鉛筆")["state"]) == ("ai", "human"), str(num("1 A, 2 B")))
        check("選項代號 S4 代號後面還有別的話,超過 400 字也照算人說過的值", m._so_human_source(said("1A" + " " * 400 + "最多 77 次")).has("num", "77"))
        _sa_ask(d, v, [{**q, "question": f"第 {i} 件?"} for i in (1, 2)], "ab")
        _has, qs, _bad = m._so_quotes((v / "Projects" / "P_計劃.md").read_text(encoding="utf-8"))
        check("選項代號 S4 登記過的「ab」是代號,不算人說過 AB", not m._so_human_source(qs).has("word", "AB"), str(qs[-1]))
        for c in ("系統 應 顯示「AB」", "系統 應 再問一次"):
            got = m._so_claims(_so_plan_text(clauses=f"- [S1] 當下單,{c} [test:a]\n", claims=f"| S1 | 人說的 | {qs[-1]['id']}「ab」 |"), qs, None, m._so_deadline())["claims"]["S1"]
            check(f"選項代號 S4 登記過的代號不能當「人說的」舉證:{c}", got["state"] == "ai" and "AI 提案、人同意" in got["why"], str(got))
        asv = lambda way, act="印「※」", val="「※」", get="state": m._so_claims(_so_plan_text(clauses=f"- [S1] 當下單,系統 應 {act} [test:a]\n", claims="| S1 | 人說的 | Q1「bb」 |"), m._so_quotes(f"## 需求原話\n\n- [Q1] 使用者 2026-12-01 答 v-11111111 {way}{val}\n  > bb\n  (問的是:印 ※ 嗎?)\n  (選項 A:印別的)\n  (選項 B:印 ※)\n  (當時的做法是 {'B' if way == '照這樣' else 'A'},這一題回的是 B)\n")[1], None, m._so_deadline())["claims"]["S1"][get]
        check("選項代號 S4 問的就是那個值:選照這樣 → 那個值算說過;選別的 → 不算", (asv("照這樣"), asv("另有說法")) == ("human", "ai"), str((asv("照這樣"), asv("另有說法"))))
        check("選項代號 S4 條款沒有值可對時,選了別的、或那一題沒有問值,都不能當「人說的」", (asv("另有說法", "再問一次"), asv("照這樣", "再問一次", "")) == ("ai", "ai"), str((asv("另有說法", "再問一次"), asv("照這樣", "再問一次", ""))))
        check("選項代號 S4 兩種都講得出下一步:改寫「AI 提案、人同意」", all("AI 提案、人同意" in x for x in (asv("另有說法", get="why"), asv("照這樣", "再問一次", "", "why"))))
        row = lambda n, key, way: f"- [Q{n}] 使用者 2026-12-0{n} 答 v-11111111 {way}「※」\n  > {key}{key}\n  (問的是:印 ※ 嗎?)\n  (選項 A:印別的)\n  (選項 B:印 ※)\n  (當時的做法是 B,這一題回的是 {key.upper()})\n"
        two = lambda cite, act, text: m._so_claims(_so_plan_text(clauses=f"- [S1] 當下單,系統 應 {act} [test:a]\n", claims=f"| S1 | 人說的 | {cite} |"), m._so_quotes("## 需求原話\n\n" + text)[1], None, m._so_deadline())["claims"]["S1"]["state"]
        check("選項代號 S4 選照這樣只讓問的那個值算說過,代號的字面(BB)還是不算", [two("Q1「bb」", x, row(1, "b", "照這樣")) for x in ("印「※」", "顯示「BB」")] == ["human", "ai"], str([two("Q1「bb」", x, row(1, "b", "照這樣")) for x in ("印「※」", "顯示「BB」")]))
        flip = row(1, "a", "另有說法") + row(2, "b", "照這樣")
        check("選項代號 S4 先說不要、後來說照這樣:引後面那筆才算,引他說不要的那筆不算", (two("Q1「aa」", "印「※」", flip), two("Q2「bb」", "印「※」", flip)) == ("ai", "human"), str((two("Q1「aa」", "印「※」", flip), two("Q2「bb」", "印「※」", flip))))
        plan2 = _so_plan_text(quotes="- [Q1] 使用者 2026-12-02 同意 P1\n  > 照建議做\n", clauses="- [S1] 當下單,系統 應 印 2 次 [test:a]\n", claims="| S1 | AI 提案、人同意 | P1「2 B」 |") + "\n## AI 提案\n\n- [P1] Claude 2026-12-01\n  > 2 B\n"
        check("選項代號 S4 ★對照★ 提案的字長得像代號,照舊算提案", m._so_claims(plan2, m._so_quotes(plan2)[1], None, m._so_deadline())["claims"]["S1"]["state"] == "agreed")
        got = {n: m._so_claims(_so_plan_text(clauses=f"- [S1] 當下單,系統 應 印 {n} 次 [test:a]\n", claims="| S1 | AI 提案、人同意 | Q1「印一次、共 2 次」 |"), pick("印一次、共 2 次")[0], None, m._so_deadline())["claims"]["S1"] for n in (1, 2)}
        check("選項代號 S4 選項是 AI 寫的字,照提案的讀法:「一次」不當成說過 1", [got[n]["state"] for n in (1, 2)] == ["ai", "agreed"], str(got))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_spec_decisions_unconfirmed():
    """[選項代號 S5] 動工前問過、沒人回答、寫完後沒再列的題另外列出,不占五題;填了題號或有人回答就不再列。判準來源:計劃預期值表 S5。
    翻紅釘:寫完後只看那一份 → 另外列出那條紅;混進先問的五題 → 先問的那條紅。"""
    import shutil
    d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SD_CL), base={_SD_KT: _SD_KT_OLD}, new={_SD_KT: _SD_KT_NEW})
    try:
        _t, lid, _r = _sd_mat(v, "before")
        _sd_rec(d, v, lid, [_sd_row(f"早{i}") for i in range(1, 7)])
        ids = [x["id"] for x in _sd_doc(d, "before")["rows"]]
        run(v, "spec-origin", "P_計劃", "--answer", ids[0], "--quote=照這樣就好", "--as-is", expect_rc=0)
        check("選項代號 S5 ★對照★ 動工前再列一次的材料不附這一段(會重新問)", "還沒有人回答的題" not in _sd_mat(v, "before")[0])
        left = lambda: [g["id"] for g in _so_json(v)["decisions"]["unconfirmed"]]
        check("選項代號 S5 ★前置★ 還沒列寫完後那份 → 題目本來就在,沒有這一段", left() == [] and "寫完後沒再列出" not in run(v, "spec-origin", "P_計劃", expect_rc=0).stdout)
        t, lid, _r = _sd_mat(v, "after")
        sec = t.split("\n## 動工前問過、還沒有人回答的題\n", 1)[-1]
        check("選項代號 S5 材料最後附沒人回答的那幾題與題號,講不用為它多列", all(f"- {i} 早{n};當時的做法:顯示空白" in sec for n, i in enumerate(ids[1:5], 2)) and ids[5] not in t and ids[0] not in sec and "不用為了" in sec and "same_as" in sec, sec)
        w = {"file": _SD_KT, "quote": "return name.uppercase()"}
        _sd_rec(d, v, lid, [_sd_row("新1", **w)])
        out = run(v, "spec-origin", "P_計劃", expect_rc=0).stdout
        seg = out.split("動工前問過、寫完後沒再列出", 1)[-1].split("\n", 1)
        check("選項代號 S5 第 2 到 5 個另外列出、標還沒有人確認;第 6 個沒問過,不提", left() == ids[1:5] and "4 題" in seg[0] and "還沒有人確認" in seg[0] and all(f"{i} 早{n}" in seg[1] for n, i in enumerate(ids[1:5], 2)) and ids[5] not in out, out)
        check("選項代號 S5 只提示:離開碼 0、先問的還是新的那一題", [g["decisions"][0]["situation"] for g in _so_json(v)["decisions"]["ask"]] == ["新1"])
        _so_git(d, "add", "-A")
        _so_git(d, "commit", "-qm", "x", "--no-verify")
        p = run(v, "spec-gate", "--push-check", "main..HEAD", "--repo", str(d))
        line = [ln for ln in p.stdout.splitlines() if "動工前問過" in ln]
        check("選項代號 S5 推送前也提醒一行,講只提示", len(line) == 1 and "4 題" in line[0] and "還沒有人確認" in line[0] and "只提示" in line[0], p.stdout)
        _t, lid, _r = _sd_mat(v, "after")
        _sd_rec(d, v, lid, [_sd_row("新1", **w), _sd_row("晚2", same=ids[1], **w)])
        j = _so_json(v)["decisions"]
        check("選項代號 S5 那一題再列出來了 → 不在那一段,照它列的順序問", left() == ids[2:5] and [g["id"] for g in j["ask"]][1] == ids[1], str(j))
        run(v, "spec-origin", "P_計劃", "--answer", ids[2], "--quote=不要,改成說明", expect_rc=0)
        check("選項代號 S5 在那一段的題直接用 --answer 回答,答了就不再列", left() == ids[3:5] and f"答 {ids[2]} 另有說法" in (v / "Projects/P_計劃.md").read_text(encoding="utf-8"))
        _sa_ask(d, v, [_sa_q(1, id=ids[3])], "a")
        check("選項代號 S5 用代號登記也一樣", left() == ids[4:5])
        _t, lid, _r = _sd_mat(v, "after")
        _sd_rec(d, v, lid, [_sd_row(f"新{i}", **w) for i in range(1, 7)])
        j = _so_json(v)["decisions"]
        check("選項代號 S5 先問的仍是寫完後前五個;沒答的另外列、不占名額", [g["decisions"][0]["situation"] for g in j["ask"]] == [f"新{i}" for i in range(1, 6)] and left() == [ids[1], ids[4]], str(j)[:1200])
        _t, lid, _r = _sd_mat(v, "after")
        _sd_rec(d, v, lid, [])
        out = run(v, "spec-origin", "P_計劃", expect_rc=0).stdout
        check("選項代號 S5 交空清單也不會讓它們不見,照樣講怎麼記回答", left() == [ids[1], ids[4]] and f"--answer {ids[1]} --quote=" in out, out)
        run(v, "spec-origin", "P_計劃", "--answer", ids[1], "--quote=照這樣就好", "--as-is", expect_rc=0)
        run(v, "spec-origin", "P_計劃", "--answer", ids[4], "--quote=照這樣就好", "--as-is", expect_rc=0)
        p = run(v, "spec-gate", "--push-check", "main..HEAD", "--repo", str(d))
        _t, lid, _r = _sd_mat(v, "before")
        _sd_rec(d, v, lid, [_sd_row("又列", same=ids[0]), *(_sd_row(f"再{i}") for i in range(1, 7))])
        check("選項代號 S5 動工前重列時,答過又被列出的那一題不占問過的五題", [g["decisions"][0]["situation"] for g in _so_json(v)["decisions"]["unconfirmed"]] == [f"再{i}" for i in range(1, 6)], str(left()))
        _sd_rec(d, v, _sd_mat(v, "before")[1], [])
        check("選項代號 S5 ★對照★ 全答完 → 兩邊都沒有這一段", left() == [] and "動工前問過" not in run(v, "spec-origin", "P_計劃", expect_rc=0).stdout + p.stdout, p.stdout)
    finally:
        shutil.rmtree(d, ignore_errors=True)


_SDC_CATS = ("異常輸入", "權限", "舊資料相容", "失敗路徑", "惡意輸入", "邊界值含不含")


def _sdc(sit, cat=None, **kw):
    """新格式的一筆:_sd_row 多一個 category(None 就不寫這個鍵)。"""
    return {**_sd_row(sit, **kw), **({"category": cat} if cat is not None else {})}


def _sdc_scan(v):
    """spec-origin --json 的六類狀態 → {類名: 狀態字}。"""
    return {x["category"]: x["state"] for x in _so_json(v)["decisions"]["scan"]}


def t_sd_category_prompt():
    """[決定分類與等價證據與有值斷言 S1] 動工前與寫完後兩份材料的開頭提示都點名六類、要求每筆給 category、掃過沒有的放 none、只輸出物件。
    判準來源:計劃〈預期值表〉S1。翻紅釘:提示少一類、沒提 none 或 category → 紅。"""
    import shutil
    d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SD_CL), base={_SD_KT: _SD_KT_OLD}, new={_SD_KT: _SD_KT_NEW})
    try:
        for kind in ("before", "after"):
            head = _sd_mat(v, kind)[0].split("\n", 1)[0]
            check(f"S1 {kind} 提示點名六類", all(c in head for c in _SDC_CATS), head)
            check(f"S1 {kind} 提示要每筆 category、掃過沒有的放 none、輸出物件",
                  '"category"' in head and '"none"' in head and '"items"' in head and "其他" in head, head)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_sd_category_record():
    """[決定分類與等價證據與有值斷言 S2] 新格式答案收件:存每筆類別與這次的 none;類別或 none 寫錯、最外層多鍵或沒 items 整份不收、原本的清單不動;
    category 沒寫或 null 當其他;頭尾空白(含全形)去掉再比;none 跟題目同類照「有」算並印一行講明。判準來源:計劃〈預期值表〉S2 各列。
    翻紅釘:寫錯的類別照收、null 被當寫錯、不去全形空白、none 允許其他、多鍵照收、none 跟題目衝突時判這類沒有 → 紅。"""
    import shutil
    d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SD_CL))
    try:
        _t, lid, _r = _sd_mat(v, "before")
        r = _sd_rec(d, v, lid, {"items": [_sdc("甲", "權限")], "none": ["惡意輸入"]})
        doc = _sd_doc(d, "before")
        check("S2 新格式收下:類別是權限、scans 一筆是惡意輸入", r.returncode == 0 and [x.get("category") for x in doc["rows"]] == ["權限"] and doc.get("scans") == [{"part": 1, "none": ["惡意輸入"]}],
              (r.stdout + r.stderr, doc))
        keep = (d / "governance/spec-decisions/P_計劃.before.json").read_bytes()
        for name, ans, word in (("類別寫錯字", {"items": [_sdc("乙", "權線")]}, "第 1 筆"), ("類別其它", {"items": [_sdc("乙", "其它")]}, "第 1 筆"),
                                ("類別空字串", {"items": [_sdc("乙", "")]}, "第 1 筆"), ("類別是數字", {"items": [_sdc("乙", 3)]}, "第 1 筆"),
                                ("none 不存在的類", {"items": [], "none": ["不存在的類"]}, "none"), ("none 放其他", {"items": [], "none": ["其他"]}, "none"),
                                ("none 不是清單", {"items": [], "none": "權限"}, "none"), ("最外層多一個鍵", {"items": [], "note": "x"}, "note"),
                                ("沒有 items", {"none": []}, "items")):
            r = _sd_rec(d, v, lid, ans, rc=2)
            check(f"S2 {name} → 整份不收、講原因、原本的清單不動", word in r.stderr and (d / "governance/spec-decisions/P_計劃.before.json").read_bytes() == keep,
                  r.stdout + r.stderr)
        _sd_rec(d, v, lid, {"items": [_sdc("丙"), _sdc("丁", None, now="另一種"), {**_sd_row("戊"), "category": None}, _sdc("己", "\u3000權限 ")]})
        cats = {x["situation"]: x.get("category") for x in _sd_doc(d, "before")["rows"]}
        check("S2 沒寫與 null 當其他、全形空白去掉", cats == {"丙": "其他", "丁": "其他", "戊": "其他", "己": "權限"}, cats)
        r = _sd_rec(d, v, lid, {"items": [_sdc("庚", "權限")], "none": ["權限"]})
        check("S2 none 列了權限又有權限題:收下、印一行講明", r.returncode == 0 and "權限" in r.stdout and "照「有」算" in r.stdout, r.stdout)
        check("S2 那一類照有題算", _sdc_scan(v).get("權限") == "有 1 題", _sdc_scan(v))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_sd_category_legacy():
    """[決定分類與等價證據與有值斷言 S3] 舊格式陣列照收、六類都印沒掃;12-17 格式的清單檔(列沒有 category、檔沒有 scans)照讀、不印讀不懂。
    判準來源:計劃〈預期值表〉S3。翻紅釘:舊陣列退件、讀檔時要求 category 或 scans → 紅。"""
    import json as _j
    import shutil
    d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SD_CL))
    try:
        _t, lid, _r = _sd_mat(v, "before")
        r = _sd_rec(d, v, lid, [_sd_row("甲"), _sd_row("乙")])
        check("S3 舊陣列收下", r.returncode == 0 and len(_sd_doc(d, "before")["rows"]) == 2, r.stdout + r.stderr)
        check("S3 舊陣列六類都是沒掃", _sdc_scan(v) == {c: "沒掃" for c in _SDC_CATS}, _sdc_scan(v))
        check("S3 舊陣列那幾筆存成沒有類別(null),人讀版不標〔其他〕", [x["category"] for x in _sd_doc(d, "before")["rows"]] == [None, None]
              and "〔" not in run(v, "spec-origin", "P_計劃", expect_rc=0).stdout, str(_sd_doc(d, "before")["rows"]))
        p = d / "governance/spec-decisions/P_計劃.before.json"
        doc = _j.loads(p.read_text(encoding="utf-8"))
        doc.pop("scans", None)
        for x in doc["rows"]:
            x.pop("category", None)
        p.write_text(_j.dumps(doc, ensure_ascii=False), encoding="utf-8")
        out = run(v, "spec-origin", "P_計劃", expect_rc=0)
        check("S3 12-17 格式的清單檔照讀、不印讀不懂,六類沒掃", "讀不懂" not in out.stdout + out.stderr and "先問人這 2 題" in out.stdout
              and _sdc_scan(v) == {c: "沒掃" for c in _SDC_CATS}, out.stdout + out.stderr)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_sd_category_order():
    """[決定分類與等價證據與有值斷言 S4、S14] 先問五題讓有題的類別(最多五類)各先佔一題,五題內與其餘照 AI 原順序;人讀版標〔類別〕與六類狀態;
    --json 有 scan 與每筆 category;一組併題的類別取最前面那一列;答過的題不佔名額。判準來源:計劃〈預期值表〉S4、S14。
    翻紅釘:照類別順序印、其餘把沒進前五的類別往前排、類別佔名額時算進其他、併題取最後一列的類別、答過的還佔名額 → 紅。"""
    import shutil
    m = _tqg_module()
    d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SD_CL))
    names = lambda gs: [x["decisions"][0]["situation"] for x in gs]
    try:
        _t, lid, _r = _sd_mat(v, "before")
        _sd_rec(d, v, lid, {"items": [_sdc("A", "其他"), _sdc("B", "異常輸入"), _sdc("C", "其他"), _sdc("D", "權限"), _sdc("E", "異常輸入"), _sdc("F", "其他"),
                                      _sdc("G", "失敗路徑")], "none": ["惡意輸入"]})
        j = _so_json(v)["decisions"]
        check("S4 先問五題是 A B C D G,其餘 E F", names(j["ask"]) == list("ABCDG") and names(j["rest"]) == list("EF"), (names(j["ask"]), names(j["rest"])))
        check("S14 --json 每筆有 category", [x["decisions"][0]["category"] for x in j["ask"]] == ["其他", "異常輸入", "其他", "權限", "失敗路徑"], j["ask"])
        check("S4/S14 六類狀態", _sdc_scan(v) == {"異常輸入": "有 2 題", "權限": "有 1 題", "舊資料相容": "沒掃", "失敗路徑": "有 1 題", "惡意輸入": "這類沒有",
                                               "邊界值含不含": "沒掃"}, _sdc_scan(v))
        out = run(v, "spec-origin", "P_計劃", expect_rc=0).stdout
        check("S4 人讀版每題前標類別、標題下一行六類狀態", "〔權限〕D" in out and "〔其他〕A" in out and "惡意輸入 這類沒有" in out and "舊資料相容 沒掃" in out
              and "異常輸入 有 2 題" in out, out)
        _sd_rec(d, v, lid, {"items": [_sdc("Z", "其他"), *(_sdc(c, c) for c in ("權限", "異常輸入", "失敗路徑", "惡意輸入", "舊資料相容", "邊界值含不含"))]})
        j = _so_json(v)["decisions"]
        check("S4 有題的類別超過五個:前五類各一題,其餘照 AI 原順序(Z 在邊界值前面)",
              names(j["ask"]) == ["權限", "異常輸入", "失敗路徑", "惡意輸入", "舊資料相容"] and names(j["rest"]) == ["Z", "邊界值含不含"], (names(j["ask"]), names(j["rest"])))
        g = lambda i, *cats: {"id": i, "rows": [{"category": c, "n": n} for n, c in enumerate(cats)], "val": None}
        ask, rest = m._sd_pick([g("x1", "其他"), g("x2", "權限", "失敗路徑"), g("x3", "其他"), g("x4", "其他"), g("x5", "其他"), g("x6", "失敗路徑")])
        check("S4 併題的類別取組裡最前面那一列:失敗路徑那題靠自己佔名額", [x["id"] for x in ask] == ["x1", "x2", "x3", "x4", "x6"] and [x["id"] for x in rest] == ["x5"],
              ([x["id"] for x in ask], [x["id"] for x in rest]))
        ids = [x["id"] for x in _so_json(v)["decisions"]["ask"]]
        run(v, "spec-origin", "P_計劃", "--answer", ids[0], "--quote=照這樣就好", "--as-is", expect_rc=0)
        j = _so_json(v)["decisions"]
        check("S4 權限那題答過了:不佔名額,下一題補上", names(j["ask"]) == ["異常輸入", "失敗路徑", "惡意輸入", "舊資料相容", "邊界值含不含"], names(j["ask"]))
        check("S4 權限那題答過了:六類狀態照樣算它(有 1 題,不變成沒掃)", _sdc_scan(v).get("權限") == "有 1 題", _sdc_scan(v))
        row = {"id": "d-00000001", "n": 1, "situation": "沒登入就按結帳", "now": "照樣結帳", "alt": "先擋下", "at": "S1", "quote": "", "found": False,
               "same_as": None, "category": "權限"}
        qs, _head = m._sd_merge_asks([], [{"plan": "Projects/P_計劃.md", "g": {"id": "d-00000001", "rows": [row], "val": None}, "rep": {}, "cover": set(), "said": None}])
        check("S14 併進 choice-points 的題目字樣帶〔權限〕", len(qs) == 1 and "〔權限〕沒登入就按結帳" in qs[0]["question"], qs)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_sd_category_parts():
    """[決定分類與等價證據與有值斷言 S5] 分份交時「這類沒有」要交件數夠、每次都講才算;交件不夠印沒掃齊;舊陣列那次算沒講;單份整份換掉。
    判準來源:計劃〈預期值表〉S5 各列。翻紅釘:只看最後一次、交件數不看份數、舊陣列不算沒講、單份重交也取交集 → 紅。"""
    import shutil

    def body(n, tag):
        return "".join(f"val {tag}{i} = \"{'b' * 80}\"\n" for i in range(n))

    def repo(nfiles):
        return _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SD_CL), new={f"a/F{i}.kt": body(520, f"f{i}x") for i in range(nfiles)})
    one = lambda f: _sdc("決定", "異常輸入", file=f)
    for name, nfiles, subs, want in (("兩份、兩次都講權限沒有", 3, [(1, ["權限"]), (2, ["權限"])], "這類沒有"),
                                     ("兩份、第二次沒講", 3, [(1, ["權限"]), (2, [])], "沒掃"),
                                     ("三份只交一份", 5, [(1, ["權限"])], "沒掃齊(收到 1 份答案,材料共 3 份)"),
                                     ("兩份、同一份交兩次", 3, [(1, ["權限"]), (1, ["權限"])], "沒掃齊(收到 1 份答案,材料共 2 份)"),
                                     ("兩份、第一份重交改口", 3, [(1, ["權限"]), (2, ["權限"]), (1, [])], "沒掃"),
                                     ("兩份、第一份重交補上", 3, [(1, []), (2, ["權限"]), (1, ["權限"])], "這類沒有"),
                                     ("兩份、先交舊陣列", 3, [(None, None), (2, ["權限"])], "沒掃")):
        d, v = repo(nfiles)
        try:
            _t, lid, r = _sd_mat(v, "after")
            for part, sub in subs:
                _sd_rec(d, v, lid, [one("a/F0.kt")] if sub is None else {"items": [one("a/F0.kt")], "none": sub, "part": part})
            got = _sdc_scan(v).get("權限")
            check(f"S5 {name} → 權限 {want}", got == want, (got, r.stderr[-200:]))
        finally:
            shutil.rmtree(d, ignore_errors=True)
    d, v = repo(3)
    try:
        _t, lid, _r = _sd_mat(v, "after")
        r = _sd_rec(d, v, lid, {"items": [one("a/F0.kt")], "none": ["權限"]}, rc=2)
        check("S5 材料分份、新格式答案沒寫第幾份 → 整份不收、講要補 part", "part" in r.stdout + r.stderr and "第幾份" in r.stdout + r.stderr, r.stdout + r.stderr)
        for bad in (0, 3, "1", True):
            r = _sd_rec(d, v, lid, {"items": [one("a/F0.kt")], "none": ["權限"], "part": bad}, rc=2)
            check(f"S5 份號 {bad!r} 不在 1 到 2 → 整份不收", "part" in r.stdout + r.stderr, r.stdout + r.stderr)
        check("S5 退件都沒動清單(清單檔沒建起來)", "decisions" not in _so_json(v), _so_json(v).get("decisions"))
    finally:
        shutil.rmtree(d, ignore_errors=True)
    d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SD_CL))
    try:
        _t, lid, _r = _sd_mat(v, "before")
        _sd_rec(d, v, lid, {"items": [_sdc("甲", "異常輸入")], "none": ["權限"]})
        _sd_rec(d, v, lid, {"items": [_sdc("甲", "異常輸入")], "none": ["權限", "惡意輸入"]})
        sc = _sdc_scan(v)
        check("S5 單份材料重交整份換掉:權限、惡意輸入都是這類沒有", sc.get("權限") == "這類沒有" and sc.get("惡意輸入") == "這類沒有", sc)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_sd_category_asked():
    """[決定分類與等價證據與有值斷言 S15] 寫完後判「動工前問過」照出材料那一刻的挑法(不扣已回答的):第 6 題權限佔了名額、第 5 題沒問過。
    判準來源:計劃〈預期值表〉S15。翻紅釘:照 AI 順序取前五個(第 5 題被當成問過)、扣掉已回答的再挑(第 5 題遞補)→ 紅。"""
    import shutil
    d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SD_CL), base={_SD_KT: _SD_KT_OLD}, new={_SD_KT: _SD_KT_NEW})
    try:
        _t, lid, _r = _sd_mat(v, "before")
        _sd_rec(d, v, lid, {"items": [_sdc(f"早{i}", "權限" if i == 6 else "其他") for i in range(1, 8)]})
        ids = [x["id"] for x in sorted(_sd_doc(d, "before")["rows"], key=lambda r: r["n"])]
        run(v, "spec-origin", "P_計劃", "--answer", ids[0], "--quote=照這樣就好", "--as-is", expect_rc=0)
        _t, lid, _r = _sd_mat(v, "after")
        _sd_rec(d, v, lid, [_sd_row("新1", file=_SD_KT, quote="return name.uppercase()")])
        left = [g["id"] for g in _so_json(v)["decisions"]["unconfirmed"]]
        check("S15 問過的是第 1、2、3、4、6 題;第 1 題答過 → 還沒人確認的是 2、3、4、6", left == [ids[1], ids[2], ids[3], ids[5]], (left, ids))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_spec_decisions_tool_update():
    """[選項代號 S6] 更新 lumos 工具組帶來的檔不算這次的程式改動;改過內容的工具檔照樣算;工具鏈自己的 repo 照舊全部算。判準來源:計劃預期值表 S6。
    翻紅釘:不看指紋只看檔名 → 改過一行那條紅;連工具鏈自己也跳 → 最後一條紅。"""
    import shutil
    m = _load_lumos_inproc()
    tool, hook, man = "scripts/lumos", "scripts/hooks/pre-push", ".lumos/vendored.json"
    py = "scripts/test_quality.py"
    d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SD_CL), base={_SD_KT: _SD_KT_OLD, tool: "舊工具\n", py: "old = 1\n", man: "{}\n"})
    try:
        for rel, t in ((tool, "新工具\n"), (hook, "#!/bin/sh\n"), (py, "new = 2\n")):
            (d / rel).parent.mkdir(parents=True, exist_ok=True)
            (d / rel).write_text(t, encoding="utf-8")
        m._vendored_manifest_write(d)
        _so_git(d, "add", "-A")
        _so_git(d, "commit", "-qm", "chore: 更新工具", "--no-verify")
        r = run(v, "spec-origin", "P_計劃", "--decisions", "after", expect_rc=2)
        check("選項代號 S6 只更新過工具 → 講程式還沒有改動", "程式還沒有改動" in r.stderr and not r.stdout, r.stderr)
        (d / _SD_KT).write_text(_SD_KT_NEW, encoding="utf-8")
        t, lid, r = _sd_mat(v, "after")
        body = t.split("## 這次的程式改動", 1)[-1]
        check("選項代號 S6 材料只有功能的檔", f"### {_SD_KT}" in body and not any(x in body for x in (tool, hook, py, man)), body)
        check("選項代號 S6 講有幾支工具檔沒算進去", "更新 lumos 工具組帶來的 4 支檔沒算進去" in r.stderr, r.stderr)
        _sd_rec(d, v, lid, [_sd_row(file=_SD_KT, quote="return name.uppercase()")])
        _so_git(d, "add", "-A")
        _so_git(d, "commit", "-qm", "feat", "--no-verify")
        (d / py).write_text("new = 3\n", encoding="utf-8")
        m._vendored_manifest_write(d)
        check("選項代號 S6 列完之後又更新工具 → 不說成程式改過", _so_json(v)["decisions"]["stale"] == "")
        check("選項代號 S6 指到某個提交比的時候也一樣", m._sd_changes(d, "main", "docs/x-knowledge/", m._so_deadline(), "HEAD")["sha"] == _sd_doc(d, "after")["sha"])
        _so_git(d, "commit", "-qam", "chore: 又更新工具", "--no-verify")
        (d / py).write_text("new = 3\nmine = 4\n", encoding="utf-8")
        check("選項代號 S6 指到某個提交比:看那個提交裡的內容,不看工作目錄還沒提交的", m._sd_changes(d, "main", "docs/x-knowledge/", m._so_deadline(), "HEAD")["sha"] == _sd_doc(d, "after")["sha"])
        t, _lid, r = _sd_mat(v, "after")
        check("選項代號 S6 自己改過內容的工具檔照樣列", f"### {py}" in t and "+mine = 4" in t and "3 支檔沒算進去" in r.stderr, r.stderr)
        (d / "skills/lumos-project-notes").mkdir(parents=True)
        (d / "skills/lumos-project-notes/SKILL.md").write_text("x\n", encoding="utf-8")
        (d / py).write_text("new = 3\n", encoding="utf-8")
        t, _lid, r = _sd_mat(v, "after")
        check("選項代號 S6 ★對照★ 工具鏈自己的 repo:那裡它就是產品,照算", f"### {py}" in t and "沒算進去" not in r.stderr, r.stderr)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_spec_decisions_rest():
    """[選項代號 S7] 其餘的題預設只印題數與怎麼展開;--all 才逐題印;機器讀的那份不變。判準來源:計劃預期值表 S7。翻紅釘:照舊逐題印 → 紅。"""
    import shutil
    table = "\n".join(f"| S2 | 甲 | 印「{x}」 | 甲乙丙丁 |" for x in "※◎◆★▲△")
    d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SD_CL, table=table))
    try:
        show = lambda *a: run(v, "spec-origin", "P_計劃", *a, expect_rc=0).stdout
        more = "lumos spec-origin 'P_計劃' --all"
        last = _so_json(v)["rest"][0]["id"]
        check("選項代號 S7 沒收過清單:第 6 題只給題數與指令", "其餘 1 題(AI 補的,還沒有人確認)" in show() and more in show() and last not in show(), show())
        check("沒收過清單:其餘那一行講這批答完再問下一批,--all 也講", all("其餘 1 題(AI 補的,還沒有人確認):這批答完再問下一批;會影響程式的都答完,才寫受影響的部分" in show(*a) for a in ((), ("--all",))), show())
        check("選項代號 S7 沒收過清單:--all 逐題印、不再叫人展開", last in show("--all") and more not in show("--all"), show("--all"))
        _t, lid, _r = _sd_mat(v, "before")
        _sd_rec(d, v, lid, [_sd_row(f"情況{i}") for i in range(1, 8)])
        a, b = show(), show("--all")
        check("選項代號 S7 收過清單:其餘 8 題只給題數與指令,先問的五題照印", "其餘 8 題(AI 補的,還沒有人確認)" in a and more in a and "情況5" in a and "情況6" not in a and last not in a, a)
        check("選項代號 S7 收過清單:--all 逐題印", "情況6" in b and "情況7" in b and last in b and more not in b, b)
        check("選項代號 S7 --json 照舊全部都有", len(_so_json(v)["decisions"]["rest"]) == 8)
        import contextlib
        import io
        old, m = {"degraded": [{"id": "v-00000001", "values": [{"kind": "sym", "value": "#"}], "spots": [], "clause": "S1", "where": "甲"}]}, _load_lumos_inproc()
        o = io.StringIO()
        with contextlib.redirect_stdout(o):
            m._so_print_degraded(old, "P_計劃", False)
        check("選項代號 S7 改動前出現過的符號也只給題數與指令", "1 題" in o.getvalue() and more in o.getvalue() and "v-00000001" not in o.getvalue(), o.getvalue())
    finally:
        shutil.rmtree(d, ignore_errors=True)


# ── 選擇點存活草擬補條款與補測試(Projects/選擇點存活草擬補條款與補測試_計劃 範圍 1 到 6)──
# 判準來源:計劃〈預期值表〉S1 到 S8 各列(輸入照抄、預期照抄)。單元測試直接餵存活與判讀狀態,不開 git;S8 另跑一次真的 choice-points。
_CDR_PLAN = "Projects/選擇_計劃.md"
_CDR_TEXT = ("---\ntype: project\nstatus: doing\n---\n# 選擇_計劃\n\n## 驗收條款\n\n"
             "- [S1] 當使用者開啟頁面,系統 應 顯示輸入框 [test:alphaCase] [scope:1]\n"
             "- [S2] 當沒有結果,系統 應 顯示空狀態 [test:bravoCase] [scope:2]\n"
             "- [S3] 當人工檢查畫面,系統 應 顯示標題 [manual:看畫面確認標題] [scope:2]\n"
             "\n## 需求原話\n\n- [Q1] 使用者 2026-12-01\n  > 系統 應 只認同一個實例\n"
             "\n## 範圍\n\n1. 比較用全等。\n2. 空清單時顯示提示文字。\n")
_CDR_KT = "app/src/main/java/x/Vm.kt"
_CDR_CS = "src/App/Vm.cs"


class _CdrCtx:
    """草稿只讀計劃全文、範圍項與條款的範圍回指:給一份計劃文字就夠,不建測試索引。"""
    def __init__(self, m, text=_CDR_TEXT):
        self.m, self.text = m, text

    def text_of(self, plan):
        return self.text if plan == _CDR_PLAN else None

    def scope_items(self, plan):
        return self.m._scope_items(self.text)["items"] if plan == _CDR_PLAN else []

    def view(self, plan):
        if plan != _CDR_PLAN:
            return None
        rows = [r for r in self.m._clause_rows_noindex(self.text) if r.get("state") not in ("duplicate", "shadowed")]
        return {"clauses": {r["id"]: "" for r in rows}, "scope": {r["id"]: [int(n) for n in r.get("scope") or []] for r in rows},
                "bound": {r["id"] for r in rows if r.get("refs")}, "manual": {r["id"] for r in rows if r.get("state") == "manual"}}


def _cdr_x(file=_CDR_KT, line=5, fp="f1", old="k < 10", new="k <= 10"):
    """一個存活行:比較運算 `k < 10` 壞成 `k <= 10`(建議輸入算得出 k = 10)。"""
    return {"file": file, "line": line, "fp": fp, "status": "mutant",
            "mutant": {"category": "ROR", "row": "C-1", "operands": ["k", "10"], "node_old": old, "template": "$A <= $B",
                       "identity": {"old": old, "new": new, "new_sha": "n" + fp}}}


def _cdr_st(layer=2, quote="系統 應 把同一個實例才算相同", where="〈範圍〉", plan=_CDR_PLAN, plans=(_CDR_PLAN,), pending=False, **kw):
    d = {"layer": layer, "plans": list(plans), "basis": [{"plan": plan, "where": where, "quote": quote}], "cite": 0,
         "before": "同一個實例才算相同", "after": "內容一樣就算相同", "question": "", "reason": "", **kw}
    return {"layer": layer, "pending": pending, "doc": d}


def _cdr_reach(*cids):
    return {"reach": "clause", "reach_clauses": [f"Projects/選擇_計劃#{c}" for c in cids], "reach_n": len(cids)}


def _cdr_run(m, rows, segs=None, ok=lambda p, c: False, text=_CDR_TEXT, guard=None):
    class _Ok:
        def ok(self, p, c):
            return ok(p, c)
    return m._choice_draft_lines(rows, _CdrCtx(m, text), segs or {}, hints={"ROR": "測門檻兩側的值"}, infect={}, guard=guard, okc=_Ok())


def t_choice_draft_body_kotlin():
    """[S1、S4] 第 2 層、引句合句式、Kotlin 覆蓋回指只經過 S1:草稿那一行縮在 S1 底下、號碼是最大號加一、帶測試名與 S1 的範圍回指;寫回指令帶 --parent S1;
    骨架是 JUnit、本體 TODO、註解有引句、建議輸入與改壞前後。判準:計劃預期值表 S1、S4 第一列。
    翻紅釘:不縮排或縮錯欄 → 那一行比對紅;scope 不照抄父條款 → 紅;沒有 --parent → 紅;骨架不先紅(拿掉 TODO)→ 紅。"""
    m = _load_lumos_inproc()
    x = _cdr_x()
    out = _cdr_run(m, [(x, _cdr_st())], {(x["file"], x["fp"]): (None, _cdr_reach("S1"), True)})
    text = "\n".join(out)
    check("S1 有〈AI 草擬〉段頭", bool(out) and out[0].startswith("AI 草擬"), text)
    check("S1 可貼那一行縮在 S1 底下、號碼 S4、帶測試名與 [scope:1]",
          any(ln.endswith("  - [S4] 系統 應 把同一個實例才算相同 [test:vmLine5Boundary] [scope:1]") and ln[:-len("  - [S4] 系統 應 把同一個實例才算相同 [test:vmLine5Boundary] [scope:1]")].strip() == "" for ln in out), text)
    check("S1 寫回指令帶 --point、--plan、--test 與 --parent S1",
          any("lumos situation-rule --point app/src/main/java/x/Vm.kt:5" in ln and "--plan 'Projects/選擇_計劃'" in ln and "--test vmLine5Boundary" in ln and "--parent S1" in ln for ln in out), text)
    check("S1 標 AI 草擬與依據分類(引句出自〈範圍〉→ AI 定的)", "依據分類:AI 定的" in text and "還沒有人確認" in text, text)
    check("S4 Kotlin 骨架:@Test、fun 名、TODO、建議輸入、改壞前後", all(s in text for s in ("@Test", "fun vmLine5Boundary() {", 'TODO("', "建議輸入:k = 10", "同一個實例才算相同", "k <= 10", "內容一樣就算相同")), text)
    check("S4 Kotlin 骨架不出現 C# 寫法", "[Fact]" not in text and "NotImplementedException" not in text, text)
    clause = "系統 應 把同一個實例才算相同"
    t1, c1, _w = m._situation_rule_insert(_CDR_TEXT, clause, "vmLine5Boundary", parent="S1")
    w1 = next(ln for ln in t1.splitlines() if "[S4]" in ln)
    check("S1 可貼那一行就是寫回指令試插出來的那一行(獨立判準:寫回指令自己的插入結果)", c1 == "S4" and m._CHOICE_DRAFT_PAD + w1 in out, f"{w1!r}\n{text}")
    check("S6 收尾數到可貼的子條款 1 份", out[-1].startswith("  草稿:可貼的子條款 1 份"), out[-1])
    y = _cdr_x(line=9, fp="f9")
    two = _cdr_run(m, [(x, _cdr_st()), (y, _cdr_st())], {(x["file"], x["fp"]): (None, _cdr_reach("S1"), True), (y["file"], y["fp"]): (None, _cdr_reach("S1"), True)})
    t2, c2, _w = m._situation_rule_insert(t1, clause, "vmLine9Boundary", parent="S1")
    w2 = next(ln for ln in t2.splitlines() if "[S5]" in ln)
    check("S1 同一次兩份寫同一份計劃:第二份接著第一份試插,號碼 S5、那一行同寫回指令", c2 == "S5" and m._CHOICE_DRAFT_PAD + w1 in two and m._CHOICE_DRAFT_PAD + w2 in two,
          "\n".join(two))
    tab = _CDR_TEXT.replace("- [S1] 當使用者", "\t- [S1] 當使用者")
    bad = "\n".join(_cdr_run(m, [(x, _cdr_st())], {(x["file"], x["fp"]): (None, _cdr_reach("S1"), True)}, text=tab))
    check("S1 父條款那一行縮排是 Tab:照實講寫回會擋的原因、不印可貼那一行", "寫回指令會擋" in bad and "縮排不是半形空白" in bad and "- [S4]" not in bad, bad)
    check("S6 寫回會擋的那一份不算進可貼的子條款", "可貼的子條款 0 份" in bad, bad)
    print("  ✓ t_choice_draft_body_kotlin")


def t_choice_draft_clause_shell():
    """[S2] 引句合句式照原句;不合句式套「系統 應 符合〈段〉這一句:「引句」」外殼、外殼以外不多字;外殼也不合格(反引號外有 |、換行)→ 不給、講原因。
    判準:計劃預期值表 S2 兩列。翻紅釘:改寫引句(加觸發子句或改字)→ 第一、二條紅;不合格照給 → 第三條紅。"""
    m = _load_lumos_inproc()
    f = m._choice_draft_clause_text
    check("S2 合句式的引句照原句", f("系統 應 把同一個實例才算相同", "〈範圍〉", "") == ("系統 應 把同一個實例才算相同", None))
    q = "兩個物件內容一樣但不是同一個實例時,要判成不同"
    check("S2 不合句式 → 套外殼", f(q, "〈範圍〉", "") == (f"系統 應 符合〈範圍〉這一句:「{q}」", None), str(f(q, "〈範圍〉", "")))
    check("S2 旁證 → 外殼帶出處的節點名", f(q, "〈合約行〉", "Systems/選擇")[0] == f"系統 應 符合Systems/選擇〈合約行〉這一句:「{q}」")
    for bad in ("選 a | b 之一", "第一句\n第二句", "要 [test:x] 綁"):
        got = f(bad, "〈範圍〉", "")
        check(f"S2 外殼也不合格 → 不給、講原因:{bad!r}", got[0] is None and bool(got[1]), str(got))
    m2 = _load_lumos_inproc()
    x = _cdr_x()
    out = "\n".join(_cdr_run(m2, [(x, _cdr_st(quote="選 a | b 之一"))]))
    check("S2 不合格時輸出講「引句放不進條款」、沒有可貼那一行", "引句放不進條款" in out and "- [S4]" not in out, out)
    check("S2 不合格的那份不算進可貼的子條款", "可貼的子條款 0 份" in out, out)
    for ch in ("\t", "\x1b", "\u202e", "\u2028"):
        tq = f"系統 應 顯示{ch}輸入框的內容"
        tout = "\n".join(_cdr_run(m2, [(x, _cdr_st(quote=tq))]))
        check(f"S2 引句含控制或隱形字元 {ch!r} → 不給可貼那一行(印出來會多出跳脫碼,不是原句)、講原因", "引句放不進條款" in tout and "- [S4]" not in tout
              and "可貼的子條款 0 份" in tout, tout)
    import shlex
    q2 = "兩個物件內容一樣但不是同一個實例時,要判成不同 $HOME ; rm x"
    lines = _cdr_run(m2, [(x, _cdr_st(quote=q2))])
    cmd = next((ln.split("寫回:", 1)[1] for ln in lines if "寫回:" in ln), "")
    argv = shlex.split(cmd) if cmd else []
    want = f"系統 應 符合〈範圍〉這一句:「{q2}」"
    check("S2 寫回指令照 shell 拆回來,--clause 後面一字不差(獨立判準:shlex.split 是引號的反函數)",
          "--clause" in argv and argv[argv.index("--clause") + 1] == want, cmd)
    print("  ✓ t_choice_draft_clause_shell")


def t_choice_draft_parent_cands():
    """[S3] 父條款候選兩條(S1、S2)或零條 → 寫成頂層那一行、列候選;候選兩條而範圍提示恰好一項才帶 [scope:N]。
    判準:計劃預期值表 S3 兩列。翻紅釘:多條時挑第一條當父條款 → 頂層那條紅;範圍多項也帶 → scope 那條紅。"""
    m = _load_lumos_inproc()
    x = _cdr_x()
    k = (x["file"], x["fp"])
    two = "\n".join(_cdr_run(m, [(x, _cdr_st())], {k: (None, _cdr_reach("S1", "S2"), True)}))
    check("S3 兩條候選 → 頂層那一行(行首就是 - [S4]),寫回指令帶 --parent none、不帶 S<n> 佔位(貼進 shell 會被當重導向)",
          any(ln.strip().startswith("- [S4]") and ln.lstrip(" ") == ln.strip() for ln in two.splitlines())
          and "--parent none" in two and "S<n>" not in two.split("寫回:", 1)[-1].splitlines()[0] and "--parent S1" not in two, two)
    check("S3 兩條候選列出來", "父條款候選" in two and "S1" in two and "S2" in two, two)
    check("S3 範圍提示兩項(S1 在第 1 項、S2 在第 2 項)→ 不帶 [scope:]", "[test:vmLine5Boundary] [scope:" not in two, two)
    both2 = "\n".join(_cdr_run(m, [(x, _cdr_st())], {k: (None, _cdr_reach("S2", "S3"), True)}))
    check("S3 兩條候選、範圍提示恰好第 2 項 → 頂層、帶 [scope:2]", "- [S4] 系統 應 把同一個實例才算相同 [test:vmLine5Boundary] [scope:2]" in both2 and "--parent S1" not in both2, both2)
    check("S3 頂層帶 [scope:] 時講明寫回指令不會寫它", "寫回指令寫成頂層時不帶 [scope:2]" in both2, both2)
    other = "\n".join(_cdr_run(m, [(x, _cdr_st())], {k: (None, {"reach": "clause", "reach_clauses": ["Projects/別_計劃#S1"], "reach_n": 1}, True)}))
    check("S3 經過的條款都在別份計劃 → 講清楚原因、不印狀態代碼殘句", "都不在這份計劃" in other and "(ok)" not in other, other)
    none = "\n".join(_cdr_run(m, [(x, _cdr_st())], {}))
    check("S3 沒有覆蓋回指 → 零條候選:頂層、講沒有候選、叫人用 --parent 指定或 none", "沒有父條款候選" in none and "--parent none" in none
          and "[test:vmLine5Boundary]" in none, none)
    print("  ✓ t_choice_draft_parent_cands")


def t_choice_draft_csharp():
    """[S4、S5] C#:第 2 層骨架是 xUnit [Fact]、本體丟 NotImplementedException、名字 Vm_Line5_Boundary;父條款候選走計劃範圍那一支(唯一時帶 --parent);
    第 3 層骨架名 Vm_S1_Boundary。判準:計劃預期值表 S4 第二列、S5。翻紅釘:C# 也走覆蓋回指 → 範圍候選那條紅;骨架用 Kotlin 寫法 → 紅。"""
    m = _load_lumos_inproc()
    x = _cdr_x(file=_CDR_CS)
    seen = []

    def fake_scope(env, file, text):
        seen.append(file)
        return "ok", [("S1", 1)], ""
    with _sd_swap(m, _situation_rule_cands_scope=fake_scope):
        out = "\n".join(_cdr_run(m, [(x, _cdr_st())], {(x["file"], x["fp"]): (None, _cdr_reach("S2"), True)}, guard={"tenv": object(), "live": [_CDR_PLAN]}))
    check("S4 C# 父條款候選走計劃範圍(不看覆蓋回指的 S2)", seen == [_CDR_CS] and "--parent S1" in out and "  - [S4] 系統 應 把同一個實例才算相同 [test:Vm_Line5_Boundary] [scope:1]" in out, out)
    check("S4 C# 骨架:[Fact]、public void、丟 NotImplementedException、建議輸入", all(s in out for s in ("[Fact]", "public void Vm_Line5_Boundary()", "throw new NotImplementedException(", "建議輸入:k = 10")), out)
    check("S4 C# 骨架不出現 Kotlin 寫法", "@Test" not in out and 'TODO("' not in out, out)
    print("  ✓ t_choice_draft_csharp")


def t_choice_draft_skeletons():
    """[S4] 第 2 層骨架照那一行的語言:Kotlin 是 JUnit @Test fun、本體 TODO;C# 是 xUnit [Fact]、本體丟 NotImplementedException;註解都有引句、建議輸入、改壞前後。
    判準:計劃預期值表 S4 兩列。翻紅釘:兩個語言共用一種寫法 → 對方那條紅;骨架不先紅 → TODO/throw 那條紅;不給建議輸入 → 紅。"""
    m = _load_lumos_inproc()
    kt, cs = _cdr_x(), _cdr_x(file=_CDR_CS, fp="f2")
    a = "\n".join(_cdr_run(m, [(kt, _cdr_st())]))
    b = "\n".join(_cdr_run(m, [(cs, _cdr_st())]))
    for name, s, want, deny in (("Kotlin", a, ("@Test", "fun vmLine5Boundary() {", 'TODO("'), ("[Fact]", "NotImplementedException")),
                                ("C#", b, ("[Fact]", "public void Vm_Line5_Boundary()", "throw new NotImplementedException("), ("@Test", 'TODO("'))):
        check(f"S4 {name} 骨架寫法對、本體先紅", all(w in s for w in want) and not any(d in s for d in deny), s)
        check(f"S4 {name} 註解有引句、建議輸入、改壞前後", all(w in s for w in ("系統 應 把同一個實例才算相同", "建議輸入:k = 10", "同一個實例才算相同", "k <= 10", "內容一樣就算相同")), s)
    evil = _cdr_st(before="原本\n}\n// 跳出\x1b[31m紅\u2028字", after="改後\r\x85尾")
    st3 = _cdr_st(layer=3, quote="當使用者開啟頁面,系統 應 顯示輸入框", where="S1", before="原本\n}\x1b[0m", after="改後\x07")
    for label, rows in (("第 2 層", [(kt, evil)]), ("第 3 層", [(kt, st3)])):
        lines = _cdr_run(m, rows)
        check(f"S4 {label} 外來的改壞前後含換行與控制字元:每一行都不帶換行、ESC、BEL 與行分隔字元(骨架的 // 註解不會被打斷)",
              all(not any(c in ln for c in "\n\r\x1b\x07\u2028\x85") for ln in lines) and any("原本" in ln for ln in lines), repr(lines))
    for f, lang in (("app/2fa.kt", "Kotlin"), ("src/404.cs", "C#")):
        s = "\n".join(_cdr_run(m, [(_cdr_x(file=f, fp="z"), _cdr_st())]))
        nm = re.search(r"(?:fun|public void) (\S+)\(\)", s)
        check(f"S4 {lang} 檔名數字開頭 → 建議的測試名仍是合法識別字", bool(nm) and re.fullmatch(r"[A-Za-z_]\w*", nm.group(1)) is not None, s)
    dup = "\n".join(_cdr_run(m, [(_cdr_x(file="a/Vm.kt", fp="d1"), _cdr_st()), (_cdr_x(file="b/Vm.kt", fp="d2"), _cdr_st())]))
    names = re.findall(r"fun (\S+)\(\)", dup)
    check("S4 兩支不同目錄的同名檔同一行 → 建議的測試名不撞", len(names) == 2 and len(set(names)) == 2, dup)
    st1 = _cdr_st(layer=3, quote="當使用者開啟頁面,系統 應 顯示輸入框", where="S1")
    two = {(_CDR_PLAN, "S1"): [(_cdr_x(fp="p1"), st1)], ("Projects/別_計劃.md", "S1"): [(_cdr_x(fp="p2"), st1)]}
    got = "\n".join(m._choice_draft_clause_all(two, _CdrCtx(m), None, {}, {}, set()))
    n3 = re.findall(r"fun (\S+)\(\)", got)
    check("S4 第 3 層兩份計劃都引 S1、同一支檔 → 建議的測試名不撞", len(n3) == 2 and len(set(n3)) == 2, got)
    bound = _CDR_TEXT.replace("[test:alphaCase]", "[test:vmLine5Boundary]").replace("[test:bravoCase]", "[test:vmS1Boundary]")
    taken = "\n".join(_cdr_run(m, [(kt, _cdr_st())], text=bound))
    check("S4 計劃裡已綁的測試名不再建議(第 2 層)", "fun vmLine5Boundary2() {" in taken and "fun vmLine5Boundary() {" not in taken, taken)
    st1b = _cdr_st(layer=3, quote="當使用者開啟頁面,系統 應 顯示輸入框", where="S1")
    taken3 = "\n".join(_cdr_run(m, [(kt, st1b)], text=bound))
    check("S4 計劃裡已綁的測試名不再建議(第 3 層)", "fun vmS1Boundary2() {" in taken3 and "fun vmS1Boundary() {" not in taken3, taken3)
    print("  ✓ t_choice_draft_skeletons")


def t_choice_draft_layer3():
    """[S5] 兩個 Kotlin 存活都引 S1(有綁測試)→ 一支骨架 vmS1Boundary,註解兩個位置;S3(人工驗)另一支,多講只標人工驗。
    判準:計劃預期值表 S5。翻紅釘:一個存活一支骨架 → 支數那條紅;不寫綁哪一條 → 紅。"""
    m = _load_lumos_inproc()
    st1 = _cdr_st(layer=3, quote="當使用者開啟頁面,系統 應 顯示輸入框", where="S1")
    st3 = _cdr_st(layer=3, quote="當人工檢查畫面,系統 應 顯示標題", where="S3")
    rows = [(_cdr_x(line=5, fp="a"), st1), (_cdr_x(line=6, fp="b"), st1), (_cdr_x(line=7, fp="c"), st3)]
    out = "\n".join(_cdr_run(m, rows))
    check("S5 S1 一支骨架、兩個位置都在註解裡", out.count("fun vmS1Boundary() {") == 1 and f"{_CDR_KT}:5" in out and f"{_CDR_KT}:6" in out, out)
    check("S5 寫明綁到 S1 的測試標記", "S1 那一行加上 [test:vmS1Boundary]" in out, out)
    check("S5 S3 另一支、講這條現在只標人工驗", out.count("fun vmS3Boundary() {") == 1 and "只標人工驗" in out, out)
    check("S5 第 3 層不出子條款那一行", "- [S4]" not in out, out)
    y = _cdr_x(file=_CDR_CS, fp="f2")
    out3 = "\n".join(_cdr_run(m, [(y, st1)]))
    check("S5 C# 第 3 層骨架名 Vm_S1_Boundary、寫明綁到 S1", "public void Vm_S1_Boundary()" in out3 and "[test:Vm_S1_Boundary]" in out3 and "[Fact]" in out3, out3)
    mixed = "\n".join(_cdr_run(m, [(_cdr_x(fp="k"), st1), (y, st1)]))
    check("S5 同一條條款兩種語言各一支", mixed.count("fun vmS1Boundary() {") == 1 and mixed.count("public void Vm_S1_Boundary()") == 1, mixed)
    print("  ✓ t_choice_draft_layer3")


def t_choice_draft_verify_hint():
    """[S9] 每份草稿附驗法:原程式綠、套上壞法紅、還原後綠;指令是既有的只重跑那幾行壞法(choice-kill --only),第 3 層一次帶那條條款底下全部存活。
    判準:計劃預期值表 S9。翻紅釘:拿掉驗法行 → 兩條都紅;第 3 層只帶第一個存活 → 第二條紅。"""
    m = _load_lumos_inproc()
    x = _cdr_x()
    out = _cdr_run(m, [(x, _cdr_st())])
    text = "\n".join(out)
    check("S9 第 2 層附驗法:原程式要綠、套上壞法要紅、指令只重跑這一行", "原程式" in text and "要綠" in text and "要紅" in text
          and any(ln.strip().endswith("lumos choice-kill --only app/src/main/java/x/Vm.kt:5") for ln in out), text)
    st1 = _cdr_st(layer=3, quote="當使用者開啟頁面,系統 應 顯示輸入框", where="S1")
    st3 = _cdr_st(layer=3, quote="當人工檢查畫面,系統 應 顯示標題", where="S3")
    o3 = "\n".join(_cdr_run(m, [(_cdr_x(line=5, fp="a"), st1), (_cdr_x(line=6, fp="b"), st1), (_cdr_x(line=7, fp="c"), st3)]))
    check("S9 第 3 層每條條款附驗法,一次重跑底下全部存活", f"lumos choice-kill --only {_CDR_KT}:5 --only {_CDR_KT}:6" in o3
          and f"lumos choice-kill --only {_CDR_KT}:7" in o3 and o3.count("驗法:") == 2, o3)
    print("  ✓ t_choice_draft_verify_hint")


def t_choice_draft_skips():
    """[S6] 第 1 層、第 4 層、沒判讀、待複核的第 2 層、弱依據的第 2 層、引的條款讀不到的第 3 層:都不產草稿,最後一行數到各 1。
    判準:計劃預期值表 S6。翻紅釘:待複核也產 → 骨架那條紅;弱依據也產 → 紅;漏數一類 → 最後一行那條紅。"""
    m = _load_lumos_inproc()
    weak = _cdr_st(plan="commit:" + "0" * 40)
    rows = [(_cdr_x(fp="1"), _cdr_st(layer=1, basis=[], question="要不要?")), (_cdr_x(fp="2"), _cdr_st(layer=4, reason="等價")), (_cdr_x(fp="3"), None),
            (_cdr_x(fp="4"), _cdr_st(pending=True)), (_cdr_x(fp="5"), weak), (_cdr_x(fp="6"), _cdr_st(layer=3, where="S9"))]
    out = _cdr_run(m, rows)
    text = "\n".join(out)
    check("S6 一份草稿都沒產", "@Test" not in text and "- [S" not in text and "[Fact]" not in text, text)
    last = out[-1] if out else ""
    check("S6 最後一行數到六類各 1", all(f"{n} 1" in last for n in ("還沒判讀", "待複核", "第 1 層(照舊問人)", "第 2 層弱依據(照舊問人)", "第 4 層(等人放行)", "引句或條款讀不到")), last)
    check("S6 沒有存活 → 整段不印", _cdr_run(m, []) == [])
    print("  ✓ t_choice_draft_skips")


def t_choice_draft_origin_label():
    """[S7] 依據分類:引句出自〈需求原話〉→ 人說的;出自家節點旁證 → 原本就這樣;出自計劃其他段 → AI 定的;第 3 層條款有人確認過 → 人說的,沒有 → AI 定的。
    判準:計劃預期值表 S7。翻紅釘:一律標 AI 定的 → 前兩條紅;第 3 層不看確認紀錄 → 後兩條紅。"""
    m = _load_lumos_inproc()
    x = _cdr_x()

    def lab(st, ok=lambda p, c: False):
        return "\n".join(_cdr_run(m, [(x, st)], ok=ok))
    a = lab(_cdr_st(quote="系統 應 只認同一個實例", where="〈需求原話〉"))
    check("S7 〈需求原話〉→ 人說的、不印還沒有人確認", "依據分類:人說的" in a and "還沒有人確認" not in a, a)
    ai_q = _CDR_TEXT.replace("\n## 範圍", "- [Q2] AI 2026-12-01\n  > 系統 應 只認相同的引用\n\n## 範圍")

    def lab_t(st, text):
        return "\n".join(_cdr_run(m, [(x, st)], text=text))
    a2 = lab_t(_cdr_st(quote="系統 應 只認相同的引用", where="〈需求原話〉"), ai_q)
    check("S7 〈需求原話〉裡 AI 署名的那一筆 → AI 定的、印還沒有人確認(獨立判準:出處舉證不算 AI 署名的原話)",
          "依據分類:AI 定的" in a2 and "還沒有人確認" in a2, a2)
    a3 = lab_t(_cdr_st(quote="系統 應 支援匯出成試算表", where="〈需求原話〉"), _CDR_TEXT)
    check("S7 段名寫〈需求原話〉但引句不在任何一筆人說的原話裡 → AI 定的", "依據分類:AI 定的" in a3, a3)
    b = lab(_cdr_st(plan="Systems/選擇.md", where="〈合約行〉", quote="系統 應 只認同一個實例"))
    check("S7 家節點旁證 → 原本就這樣", "依據分類:原本就這樣" in b, b)
    c = lab(_cdr_st())
    check("S7 計劃其他段 → AI 定的", "依據分類:AI 定的" in c, c)
    st3 = _cdr_st(layer=3, quote="當使用者開啟頁面,系統 應 顯示輸入框", where="S1")
    check("S7 第 3 層有人確認過 → 人說的", "依據分類:人說的" in lab(st3, ok=lambda p, cid: cid == "S1"))
    check("S7 第 3 層沒有確認紀錄 → AI 定的", "依據分類:AI 定的" in lab(st3))
    print("  ✓ t_choice_draft_origin_label")


def t_choice_draft_readonly_cap():
    """[S8] 真跑 choice-points:七個第 2 層存活 → 印前 5 份子條款草稿、其餘 2 個列位置;跑完計劃、測試檔、治理帳、工作目錄都沒變;
    〈要人處理的〉那一段跟沒有草稿時一樣(_choice_human_lines 原樣)。判準:計劃預期值表 S8。
    翻紅釘:不設上限 → 份數那條紅;草稿寫進計劃 → 檔沒變那條紅。"""
    import shutil
    roots = []
    try:
        root, fake, _lid, _t, _r = _cpl_repo([_CKL_ANS[2]] * 7)
        roots += [root, fake]
        before = subprocess.run(["git", "-C", str(root), "status", "--porcelain", "--untracked-files=all"], capture_output=True, text=True).stdout
        snap = {p: p.read_bytes() for p in Path(root).rglob("*") if p.is_file() and ".git" not in p.parts}
        cp, _at = _cpl_points(root, fake)
        out = cp.stdout
        sec = _cpl_sec(out, "AI 草擬")
        check("S8 choice-points rc 0、有〈AI 草擬〉", cp.returncode == 0 and bool(sec), f"{cp.stderr[-600:]}\n{out[-1500:]}")
        body = "\n".join(sec)
        check("S8 子條款草稿只印 5 份", body.count("子條款草稿 ") == 5, body)
        check("S8 其餘 2 個列位置", "其餘 2 個" in body and _ck_loc(6) in body.split("其餘 2 個", 1)[-1] and _ck_loc(7) in body.split("其餘 2 個", 1)[-1], body)
        check("S8 外殼引〈範圍〉那一句、標 AI 草擬", "系統 應 符合〈範圍〉這一句:「兩個物件內容一樣但不是同一個實例時,要判成不同」" in body and "AI 草擬" in body, body)
        after = subprocess.run(["git", "-C", str(root), "status", "--porcelain", "--untracked-files=all"], capture_output=True, text=True).stdout
        snap2 = {p: p.read_bytes() for p in Path(root).rglob("*") if p.is_file() and ".git" not in p.parts}
        check("S8 跑完工作目錄、計劃、治理帳逐位元組不變", before == after and snap == snap2, f"{before}\n---\n{after}")
        hum = _cpl_sec(out, "要人處理的")
        check("S8 〈要人處理的〉裡沒有草稿字樣", bool(hum) and not any("AI 草擬" in ln or "@Test" in ln for ln in hum), "\n".join(hum))
    finally:
        for r in roots:
            shutil.rmtree(r, ignore_errors=True)
    print("  ✓ t_choice_draft_readonly_cap")


# ── 審查發現收成檢查規則(Projects/審查發現收成檢查規則_計劃)──────────────────
def _fr_mod():
    return _load_lumos_inproc()


def _fr_call(fn, *a, **kw):
    """呼叫 cmd_finding_rules_* 並收 stdout/stderr;回 (rc, out, err)。"""
    import io
    import contextlib
    o, e = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(o), contextlib.redirect_stderr(e):
        rc = fn(*a, **kw)
    return rc, o.getvalue(), e.getvalue()


def _fr_repo():
    root = Path(tempfile.mkdtemp(prefix="gctl-fr-"))
    (root / ".git").mkdir()
    return root


def _fr_report(root, loop, name, body):
    d = root / "governance" / "review-reports" / loop
    d.mkdir(parents=True, exist_ok=True)
    p = d / name
    p.write_text(body, encoding="utf-8")
    return p


def _fr_seat(items, head="major"):
    """items: [(編號, 標題, 等級)] → 正規化席報告文字。"""
    parts = [f"severity: {head}", ""]
    for fid, title, sev in items:
        parts += [f"## {fid} {title}", "", f"severity: {sev}", "", "引句:「某段原文在這裡」", ""]
    return "\n".join(parts) + "\n"


def t_finding_rules_classes():
    """[S15] 類別表每類各一個會中、一個不會中的標題;表恰 29 類、id 不重複、對照欄屬於修補根因分類。
    判準:計劃預期值表 S15。翻紅釘:path-boundary 的樣式拿掉「前綴比」→ 第一條紅;多加一類 → 數量那條紅。"""
    m = _fr_mod()
    hit = {
        "spec-undefined": "邊界情況沒定義", "silent-failure": "讀不到時靜默略過",
        "stale-text": "docstring 沒同步", "ledger-binding": "指紋沒綁版本",
        "test-gap": "這條路徑沒有測試", "dup-impl": "另寫了一套判法、沒走既有函式",
        "compat-legacy": "舊格式的帳讀不回來", "regex-anchor": "正規式少了詞界",
        "crash-uncaught": "遇到空檔丟 KeyError", "lock-race": "兩個程序同時寫會競態",
        "shell-quote": "路徑含空白時指令會壞", "count-mismatch": "分母少算一筆",
        "perf": "每次都重讀整份帳,很慢", "name-collision": "兩支同名檔撞名",
        "unicode-norm": "NFD 檔名比不中", "git-range": "淺層 clone 找不到 merge-base",
        "msg-misleading": "提示印錯指令", "exit-code": "失敗時結束碼仍是 0",
        "path-boundary": "路徑前綴比對沒加分隔符", "control-char": "標題裡的控制字元原樣印出",
        "subprocess-timeout": "外呼沒有逾時會卡住", "atomic-write": "寫到一半被殺會留半檔",
        "crlf-bom": "CRLF 行尾讀錯", "decode-error": "非 UTF-8 檔丟 UnicodeDecodeError",
        "type-shape": "設定值不是字串時", "substring-match": "子字串誤命中",
        "json-text-parity": "--json 跟文字輸出不一致", "time-tz": "時區用錯跨日",
        "lint-basic": "ruff 報未使用的匯入",
    }
    ids = [c[0] for c in m._FR_CLASSES]
    check("S15 類別表恰 29 類", len(ids) == 29, str(len(ids)))
    check("S15 類別 id 不重複", len(set(ids)) == len(ids), str(ids))
    check("S15 每類都有一個測試標題", set(ids) == set(hit), str(set(ids) ^ set(hit)))
    for cid, title in hit.items():
        got = m._fr_classify(title)
        check(f"S15 {cid} 命中「{title}」", cid in got, str(got))
        check(f"S15 {cid} 不命中「錯字」", cid not in m._fr_classify("錯字"), "")
    bad = [c[0] for c in m._FR_CLASSES if c[6] and c[6] not in m._FIX_CHECK_CATEGORIES]
    check("S15 對照欄是空或屬於修補根因分類", not bad, str(bad))
    check("S15 版本字串", m._FR_TAX_VERSION == "fr-tax-2", m._FR_TAX_VERSION)
    # 英文詞前後不接英文字母(代碼審 r1 正確性、通才席:真實卷證裡 Traceback 被算成併發、csharp 被算成留痕)
    for title, cid in [("讀到空檔噴 Traceback", "lock-race"), ("CSharp 掃描漏掉 shared 設定", "ledger-binding"),
                       ("shape 檢查漏掉", "ledger-binding"), ("outcome 帳漏列", "time-tz"),
                       ("transient 錯誤重試", "control-char"), ("fork bomb 防護", "crlf-bom"),
                       ("多印一行 trace 記錄", "lock-race"), ("rehash 太慢", "ledger-binding")]:   # 只有前面那半詞界擋得住
        check(f"S15 英文詞界:「{title}」不算 {cid}", cid not in m._fr_classify(title), str(m._fr_classify(title)))
    for title, cid in [("race 條件下兩邊都寫", "lock-race"), ("sha 對不上", "ledger-binding"), ("兩個 hashes 不一致", "ledger-binding"),
                       ("UTC時間跨日", "time-tz"), ("含ANSI跳脫", "control-char"), ("Traceback 沒接", "crash-uncaught"),
                       ("--get-regexp 漏讀一個鍵", "regex-anchor"), ("surrogateescape 解回的字原樣印出", "control-char")]:   # 長詞後面不加詞界(r2 通才席)
        check(f"S15 英文詞界:「{title}」照算 {cid}", cid in m._fr_classify(title), str(m._fr_classify(title)))


def t_finding_rules_read_findings():
    """[S1] 首行不是 severity 宣告也不是標題的整份不收(標題開頭的舊格式另見 t_finding_rules_legacy_reports);段內要有宣告才算發現;圍欄裡的不算。
    判準:計劃預期值表 S1。翻紅釘:不檢查首行 → 同名舊檔被收;不去圍欄 → 圍欄裡的 F9 標題把 F2 那段切斷、F2 的宣告被算給 F9;
    不要求段內宣告 → MD5 被收。"""
    import shutil
    m = _fr_mod()
    root = _fr_repo()
    try:
        body = ("severity: major\n\n## F1 路徑前綴比對沒加分隔符\n\nseverity: major\n\n"
                "### F2 這條路徑沒有測試\n\n引句:「x」\n```\n## F9 圍欄裡的示範\n```\nseverity: minor\n\n## MD5 雜湊\n\n一般小標\n\n"
                "```\n## F8 圍欄裡的另一段\nseverity: blocker\n```\n")
        _fr_report(root, "code-abc", "r1-邊界-sonnet.md", body)
        _fr_report(root, "code-abc", "r2-邊界-sonnet.md", "原始輸出,首行不是標題\n\n## F1 路徑前綴\n\nseverity: major\n")
        _fr_report(root, "code-abc", "r1-intake.md", "severity: major\n\n## F1 x\n\nseverity: major\n")
        fs = m._fr_findings(root)
        got = sorted((f["round"], f["id"], f["sev"]) for f in fs)
        check("S1 恰好抽出 F1 與 F2、嚴重度照段內宣告", got == [("r1", "F1", "major"), ("r1", "F2", "minor")], str(got))
        f1 = [f for f in fs if f["id"] == "F1"][0]
        check("S1 記迴圈、代碼審、席、標題", f1["loop"] == "code-abc" and f1["code"] is True and f1["seat"] == "邊界-sonnet"
              and f1["title"].startswith("路徑前綴"), str(f1))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_finding_rules_intake_tags():
    """[S2] 明確標記 `機檢:<類別> <席名>#<編號>` 對回那一條;對不到的逐筆列出、不算進任何類。
    判準:計劃預期值表 S2。翻紅釘:不驗席名 → 正確性那筆被算進去;表外類別當成對不到 → not-a-class 那條紅。"""
    import shutil
    import json as _j
    m = _fr_mod()
    root = _fr_repo()
    try:
        _fr_report(root, "code-tag", "r1-邊界-sonnet.md", _fr_seat([("F2", "某個說不清的問題", "major")]))
        _fr_report(root, "code-tag", "r1-正確性-sonnet.md", _fr_seat([("F1", "另一個說不清的問題", "minor")]))
        _fr_report(root, "code-tag", "r1-intake.md",
                   "# 收貨\n\n- 機檢:path-boundary 邊界-sonnet#F2\n- 機檢:path-boundary 正確性-sonnet#F7\n- 機檢:not-a-class 邊界-sonnet#F2\n")
        rc, out, err = _fr_call(m.cmd_finding_rules_stats, repo=str(root), as_json=True)
        d = _j.loads(out)
        pb = d["classes"].get("path-boundary", {})
        check("S2 標記對到的那條算進 path-boundary", rc == 0 and pb.get("findings") == 1, f"{rc} {pb} {err}")
        bad = d["bad_tags"]
        txt = _j.dumps(bad, ensure_ascii=False)
        check("S2 不存在的編號列在對不到的標記", "正確性-sonnet#F7" in txt, txt)
        check("S2 不在表裡的類別列在暫定名稱、不算對不到", "not-a-class" not in txt
              and [x["name"] for x in d["provisional_tags"]] == ["not-a-class"], txt)
        check("S2 對不到的不算進任何類", sum(v.get("findings", 0) for k, v in d["classes"].items()) == 1, str(d["classes"]))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def _fr_spread(root, cls_title, code_loops, design_loops, tag="x"):
    """同一個標題撒進 code_loops 個代碼審迴圈與 design_loops 個設計審迴圈;tag 區分不同組,免得檔名撞在一起互相蓋掉。"""
    for i in range(code_loops):
        _fr_report(root, f"code-{tag}{i}", "r1-邊界-sonnet.md", _fr_seat([("F1", cls_title, "major")]))
    for i in range(design_loops):
        _fr_report(root, f"design-{tag}{i}", "r1-邊界-sonnet.md", _fr_seat([("F1", cls_title, "major")]))


def t_finding_rules_cand_threshold_basic():
    """[S3] 只算代碼審迴圈;可機械類別出現在至少 N 個不同代碼審迴圈才列;不可機械的不列。
    判準:計劃預期值表 S3。翻紅釘:把設計審也算進去 → 「2 代碼審+5 設計審不列」紅;不看可機械欄 → spec-undefined 被列。"""
    import shutil
    import json as _j
    m = _fr_mod()
    root = _fr_repo()
    try:
        _fr_spread(root, "路徑前綴比對沒加分隔符", 3, 0, tag="pb")
        _fr_spread(root, "這條測試缺案例", 2, 5, tag="tg")
        _fr_spread(root, "邊界情況沒定義", 4, 0, tag="su")
        rc, out, err = _fr_call(m.cmd_finding_rules_candidates, repo=str(root), as_json=True)
        d = _j.loads(out)
        cands = {c["class"]: c for c in d["candidates"]}
        pb = cands.get("path-boundary", {})
        check("S3 3 個代碼審迴圈的可機械類別列出", rc == 0 and pb.get("loops") == 3, f"{rc} {out[:400]} {err}")
        check("S3 附出處與建議層", pb.get("layer") and pb.get("sources") and "code-pb" in pb["sources"][0]["loop"], str(pb))
        check("S3 2 個代碼審迴圈(另 5 個設計審)不列", "test-gap" not in cands, str(list(cands)))
        check("S3 不可機械的類別不列", "spec-undefined" not in cands, str(list(cands)))
        rc2, out2, _ = _fr_call(m.cmd_finding_rules_candidates, repo=str(root), min_loops=2, as_json=True)
        c2 = {c["class"] for c in _j.loads(out2)["candidates"]}
        check("S3 --min-loops 2 時 2 個代碼審迴圈的也列", "test-gap" in c2, str(c2))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_finding_rules_decision_ledger():
    """[S4][S5] 拒過的不再列、--all 才列並標理由;接受後改列在已接受段;壞行照讀其餘;不合格的 rc 2 不寫帳。
    判準:計劃預期值表 S4、S5。翻紅釘:candidates 不讀決策帳 → 拒過那條紅;decide 不驗規則 id → fr/not-exist 那條紅。"""
    import shutil
    import json as _j
    m = _fr_mod()
    root = _fr_repo()
    try:
        _fr_spread(root, "路徑前綴比對沒加分隔符", 3, 0)
        log = root / "docs" / ".finding-rules-log.jsonl"
        rc, out, err = _fr_call(m.cmd_finding_rules_decide, "path-boundary", reject=True, note="誤報太多先不做",
                                by="AI 代簽(主人無人值守,待複核)", repo=str(root))
        check("S4 decide --reject 寫帳", rc == 0 and log.exists(), f"{rc} {err}")
        with log.open("a", encoding="utf-8") as f:
            f.write("{壞行\n" + _j.dumps({"class": "path-boundary", "decision": "maybe"}) + "\n")
        _, out1, _ = _fr_call(m.cmd_finding_rules_candidates, repo=str(root), as_json=True)
        d1 = _j.loads(out1)
        check("S4 拒過的不再列(壞行照讀其餘)", not any(c["class"] == "path-boundary" for c in d1["candidates"]), out1[:400])
        _, out2, _ = _fr_call(m.cmd_finding_rules_candidates, repo=str(root), show_all=True)
        check("S4 --all 才列並標已拒與理由", "已拒" in out2 and "誤報太多先不做" in out2, out2[:600])
        rc3, _, err3 = _fr_call(m.cmd_finding_rules_decide, "path-boundary", accept=True, rule="fr/path-prefix-startswith",
                                note="接進代碼審前置", by="AI 代簽(主人無人值守,待複核)", repo=str(root))
        _, out3, _ = _fr_call(m.cmd_finding_rules_candidates, repo=str(root), as_json=True)
        d3 = _j.loads(out3)
        check("S4 接受後改列在已接受段", rc3 == 0 and any(a["class"] == "path-boundary" and a["rule"] == "fr/path-prefix-startswith"
                                                    for a in d3["accepted"]), f"{rc3} {err3} {out3[:400]}")
        before = log.read_bytes()
        for label, args, kw in [
            ("類別不在表裡", ("not-a-class",), dict(reject=True, note="理由寫得夠長", by="x")),
            ("理由少於 4 個實字", ("path-boundary",), dict(reject=True, note="短 !!", by="x")),
            ("沒給 --by", ("path-boundary",), dict(reject=True, note="理由寫得夠長", by=None)),
            ("規則 id 不存在", ("path-boundary",), dict(accept=True, rule="fr/not-exist", note="理由寫得夠長", by="x")),
        ]:
            rcb, _, errb = _fr_call(m.cmd_finding_rules_decide, *args, repo=str(root), **kw)
            check(f"S5 {label} → rc 2", rcb == 2 and errb.strip(), f"{rcb} {errb}")
        check("S5 擋下時不寫帳", log.read_bytes() == before, "")
    finally:
        shutil.rmtree(root, ignore_errors=True)


def _fr_hits(m, src, helpers=None):
    hits, skipped = m._fr_check_source(src, "x.py", helpers or [])
    return hits, skipped


def _fr_rules_of(hits):
    return [h["rule"] for h in hits]


_FR_HELPERS = [{"raw": "shlex.quote", "helper": "_sh_quote", "why": "印給人貼的指令"}]


def t_finding_rules_raw_api():
    """[S6][S7] 原始 API 已有共用函式時報;共用函式本體、參數同名、沒設定時不報;設定壞掉不丟例外。
    判準:計劃預期值表 S6、S7。翻紅釘:不看作用域 → 參數叫 quote 的那條紅;不豁免共用函式本體 → _sh_quote 那條紅。"""
    import shutil
    m = _fr_mod()
    R = "fr/raw-api-has-helper"
    a = "import shlex as _shlex\n\ndef f(x):\n    return _shlex.quote(x)\n"
    check("S6 別名 _shlex.quote 在一般函式 → 報", R in _fr_rules_of(_fr_hits(m, a, _FR_HELPERS)[0]))
    b = "def g(x):\n    from shlex import quote\n    return quote(x)\n"
    check("S6 函式內 from shlex import quote → 報", R in _fr_rules_of(_fr_hits(m, b, _FR_HELPERS)[0]))
    c = "import shlex\n\ndef _sh_quote(x):\n    return shlex.quote(x)\n"
    check("S6 寫在 _sh_quote 本體裡 → 不報", R not in _fr_rules_of(_fr_hits(m, c, _FR_HELPERS)[0]))
    d = "def h(x, quote):\n    return quote(x)\n"
    check("S6 沒有 import、參數叫 quote → 不報", R not in _fr_rules_of(_fr_hits(m, d, _FR_HELPERS)[0]))
    check("S6 沒有設定 → 不報", R not in _fr_rules_of(_fr_hits(m, a, [])[0]))
    e = "from shlex import quote\n\ndef k(x):\n    quote = str\n    return quote(x)\n"
    check("S6 函式裡指派過同名 → 不報", R not in _fr_rules_of(_fr_hits(m, e, _FR_HELPERS)[0]))
    root = _fr_repo()
    try:
        src = root / "a.py"
        src.write_text(a + "\ndef p(src, root):\n    return src.startswith(root)\n", encoding="utf-8")
        cfg = root / ".lumos" / "config.json"
        cfg.parent.mkdir(parents=True, exist_ok=True)
        import json as _j
        for label, val in [("設定檔不是物件", "[1, 2]"),
                           ("helpers 是字串", _j.dumps({"finding_rules": {"helpers": "shlex.quote"}})),
                           ("某項是字串", _j.dumps({"finding_rules": {"helpers": ["shlex.quote"]}})),
                           ("raw 是數字", _j.dumps({"finding_rules": {"helpers": [{"raw": 3, "helper": "_sh_quote"}]}})),
                           ("raw 沒有點", _j.dumps({"finding_rules": {"helpers": [{"raw": "quote", "helper": "_sh_quote"}]}})),
                           ("設定檔不是 JSON", "{壞")]:
            cfg.write_text(val, encoding="utf-8")
            try:
                rc, out, err = _fr_call(m.cmd_finding_rules_check, paths=[str(src)], repo=str(root), as_json=True)
                d = _j.loads(out)
                rules = [h["rule"] for h in d["hits"]]
                check(f"S7 {label}:不丟例外、印一句提醒、另兩條照跑", rc == 0 and len(d["warnings"]) == 1 and "fr/path-prefix-startswith" in rules
                      and R not in rules, f"{rc} {out[:300]} {err[:300]}")
            except Exception as ex:   # noqa: BLE001 —— 要的就是「不丟例外」
                check(f"S7 {label}:不丟例外", False, repr(ex))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_finding_rules_json_shape():
    """[S8] JSON 讀進來沒驗形狀就取值、走訪或直接回傳時報;有 isinstance、取值在有接例外的 try 裡、只拿去比較時不報。
    判準:計劃預期值表 S8。翻紅釘:return 也豁免 → try 裡 return 那條紅;isinstance 不分作用域 → 巢狀函式那條紅;直接取值不看 try → 包在 try 裡那條紅。"""
    m = _fr_mod()
    R = "fr/json-shape-unchecked"
    pos = {
        "指派後 .get": "import json\n\ndef f(s):\n    x = json.loads(s)\n    return x.get('k')\n",
        "for 走訪": "import json\n\ndef f(s):\n    for p in json.loads(s):\n        print(p)\n",
        "別名直接 return": "import json as _j\n\ndef f(r):\n    return _j.loads(r.stdout or '[]')\n",
        "try 裡直接 return": "import json as _j\n\ndef f(r):\n    try:\n        return _j.loads(r.stdout or '[]')\n    except Exception:\n        return []\n",
        "直接取值": "import json\n\ndef f(s):\n    return json.loads(s)['k']\n",
        "模組層": "import json\nC = json.load(open('c.json'))\nV = C['k']\n",
        "外層 isinstance 不算數": "import json\n\ndef f(s):\n    x = json.loads(s)\n    isinstance(x, dict)\n    def g():\n        y = json.loads(s)\n        return y['k']\n    return g\n",
    }
    for label, src in pos.items():
        check(f"S8 {label} → 報", R in _fr_rules_of(_fr_hits(m, src)[0]), src)
    neg = {
        "同函式有 isinstance": "import json\n\ndef f(s):\n    x = json.loads(s)\n    if not isinstance(x, dict):\n        return None\n    return x.get('k')\n",
        "取值在接 Exception 的 try 裡": "import json\n\ndef f(s):\n    x = json.loads(s)\n    try:\n        return x['k']\n    except Exception:\n        return None\n",
        "直接取值包在接 Exception 的 try 裡": "import json\n\ndef f(s):\n    try:\n        return json.loads(s)['k']\n    except Exception:\n        return None\n",
        "只拿去比較": "import json\n\ndef f(s):\n    return json.loads(s) == {'a': 1}\n",
        "不是 json 模組": "def f(cfg):\n    x = cfg.loads('s')\n    return x['k']\n",
    }
    for label, src in neg.items():
        check(f"S8 {label} → 不報", R not in _fr_rules_of(_fr_hits(m, src)[0]), src)


def t_finding_rules_prefix_startswith_cases():
    """[S9] 路徑字串用 startswith 比前綴、沒補分隔符時報;補了分隔符、常數前綴、一般名字不報。
    判準:計劃預期值表 S9。翻紅釘:不認 os.sep → root + os.sep 那條紅;不追一層指派 → pre 那條紅;名字不切最後一段 → repo_root 那條紅。"""
    m = _fr_mod()
    R = "fr/path-prefix-startswith"

    def wrap(expr, pre=""):
        return f"import os\nfrom pathlib import Path\n\ndef f(p, root, src, a, repo_root, d, base, k, name, prefix, s):\n{pre}    return {expr}\n"
    pos = ["str(p.resolve()).startswith(str(root.resolve()))", "src.startswith(root)",
           "os.path.realpath(a).startswith(repo_root)", "k.startswith(repo_root)"]
    for e in pos:
        check(f"S9 `{e}` → 報", R in _fr_rules_of(_fr_hits(m, wrap(e))[0]), e)
    msg = _fr_hits(m, wrap(pos[1]))[0][0]["message"]
    check("S9 建議 is_relative_to 時講要先 resolve(它只比字面、不處理 ..)", "resolve" in msg and "is_relative_to" in msg, msg)
    neg = [("d.startswith(root + os.sep)", ""), ("p.startswith(base + os.path.sep)", ""), ('p.startswith(f"{root}/")', ""),
           ("str(p.resolve()).startswith(pre)", "    pre = str(root) + os.sep\n"), ('k.startswith("LUMOS_")', ""),
           ("name.startswith(prefix)", ""), ('s.startswith(("a", "b"))', ""), ('src.startswith(os.path.join(root, ""))', "")]
    for e, pre in neg:
        check(f"S9 `{e}` → 不報", R not in _fr_rules_of(_fr_hits(m, wrap(e, pre))[0]), e)
    const = 'RB_DIR = "governance/rb"\nKEEP = ("a/", "b/")\n\ndef f(path):\n    return path.startswith(RB_DIR) or path.startswith(KEEP)\n'
    check("S9 名字綁模組層字串常數或常數組(固定前綴)→ 不報", R not in _fr_rules_of(_fr_hits(m, const)[0]), const)
    shadow = 'RB_DIR = "governance/rb"\n\ndef f(path, RB_DIR):\n    return path.startswith(RB_DIR)\n'
    check("S9 參數遮住同名模組常數 → 照報", R in _fr_rules_of(_fr_hits(m, shadow)[0]), shadow)


def t_finding_rules_real_counterexamples():
    """[S10] 帳上三則真實發現的寫法要被對應規則抓到,換成修好的寫法要不報。
    出處:code-update預覽 r1 架構對齊 F2(shlex 原始呼叫)、code-lumos事件帳 r1 邊界輸入 F1(JSON 沒驗形狀直接回)、
    Claude-mod第二批 r2 正確性 F2(設計審發現的重現步驟:路徑前綴切壞兄弟 worktree)。
    翻紅釘:三條規則各拿掉一條 → 對應那條紅。"""
    import shutil
    import json as _j
    m = _fr_mod()
    bad = {
        "fr/raw-api-has-helper": "import shlex as _shlex\nfrom pathlib import Path\n\ndef preview(src):\n    q = _shlex.quote(str(Path(src).resolve()))\n    return q\n",
        "fr/json-shape-unchecked": "import json as _j\n\ndef events(r):\n    return _j.loads(r.stdout or \"[]\")\n",
        "fr/path-prefix-startswith": "def inside(src, root):\n    return src.startswith(root)\n",
    }
    good = {
        "fr/raw-api-has-helper": "from pathlib import Path\n\ndef preview(src):\n    q = _sh_quote(str(Path(src).resolve()))\n    return q\n",
        "fr/json-shape-unchecked": "import json as _j\n\ndef events(r):\n    d = _j.loads(r.stdout or \"[]\")\n    return d if isinstance(d, list) else []\n",
        "fr/path-prefix-startswith": "import os\n\ndef inside(src, root):\n    return src == root or src.startswith(root + os.sep)\n",
    }
    root = _fr_repo()
    try:
        cfg = root / ".lumos" / "config.json"
        cfg.parent.mkdir(parents=True, exist_ok=True)
        cfg.write_text(_j.dumps({"finding_rules": {"helpers": _FR_HELPERS}}), encoding="utf-8")
        for rule in bad:
            for kind, src, want in (("壞寫法", bad[rule], True), ("修好的寫法", good[rule], False)):
                f = root / "sample.py"
                f.write_text(src, encoding="utf-8")
                rc, out, err = _fr_call(m.cmd_finding_rules_check, paths=[str(f)], repo=str(root), as_json=True)
                rules = [h["rule"] for h in _j.loads(out)["hits"]] if rc == 0 else []
                check(f"S10 {rule} {kind} → {'報' if want else '不報'}", rc == 0 and ((rule in rules) == want), f"{rc} {out[:300]} {err[:200]}")
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_finding_rules_range_changed_lines():
    """[S11] --diff 只報範圍右端那一版改到的行;沒副檔名的 python 檔、中文檔名照認;語法錯的列沒檢查、rc 0;壞範圍 rc 2。
    判準:計劃預期值表 S11。翻紅釘:讀工作樹 → 工作樹那條紅;不認 shebang → 沒副檔名那條紅;不過濾改到的行 → 範圍前就有的那行被報。"""
    import shutil
    import json as _j
    m = _fr_mod()
    root = Path(tempfile.mkdtemp(prefix="gctl-fr-diff-"))
    try:
        def git(*a):
            return subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True, check=True).stdout
        git("init", "-q")
        git("config", "user.email", "t@example.com")
        git("config", "user.name", "t")
        (root / "scripts").mkdir()
        tool = root / "scripts" / "工具"
        keep = "\n\ndef c(z, root):\n    return z.startswith(root)\n"   # 範圍前就有、沒改到的同類寫法:不該報
        tool.write_text("#!/usr/bin/env python3\n\ndef a(x, root):\n    return x == root\n" + keep, encoding="utf-8")
        git("add", "-A")
        git("commit", "-qm", "base")
        base = git("rev-parse", "HEAD").strip()
        tool.write_text("#!/usr/bin/env python3\n\ndef a(x, root):\n    return x.startswith(root)\n\ndef b(y, root):\n    return y == root\n" + keep, encoding="utf-8")
        (root / "壞.py").write_text("def (:\n", encoding="utf-8")
        git("add", "-A")
        git("commit", "-qm", "change")
        tool.write_text(tool.read_text(encoding="utf-8").replace("return y == root", "return y.startswith(root)"), encoding="utf-8")
        rc, out, err = _fr_call(m.cmd_finding_rules_check, diff=f"{base}..HEAD", repo=str(root), as_json=True)
        d = _j.loads(out) if rc == 0 else {}
        hits = [(h["file"], h["line"]) for h in d.get("hits", [])]
        check("S11 只報右端那一版改到的那一行(沒副檔名、中文檔名)", rc == 0 and hits == [("scripts/工具", 4)], f"{rc} {hits} {err[:300]}")
        check("S11 語法錯的檔列在沒檢查、rc 0", rc == 0 and any(s["file"] == "壞.py" for s in d.get("skipped", [])), str(d.get("skipped")))
        for bad_range in ("-x", "nope..HEAD"):
            rcb, _, errb = _fr_call(m.cmd_finding_rules_check, diff=bad_range, repo=str(root))
            check(f"S11 --diff {bad_range} → rc 2", rcb == 2 and errb.strip(), f"{rcb} {errb}")
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_finding_rules_large_and_bad_input():
    """[S12] 大卷證 30 秒內跑完;超過 2MB 只讀前 2MB;非 UTF-8 照讀;極長運算式與深巢狀不丟例外。
    判準:計劃預期值表 S12。翻紅釘:整份讀進來 → 截掉那條被收;不接 SyntaxError → 深巢狀那條紅(3.14 的剖析器對 400 層括號丟 SyntaxError)。"""
    import shutil
    import time
    import json as _j
    m = _fr_mod()
    root = _fr_repo()
    try:
        items = [(f"F{i}", "路徑前綴比對沒加分隔符" if i % 2 else "這條路徑沒有測試", "minor") for i in range(1, 21)]
        text = _fr_seat(items)
        for i in range(400):
            for seat in ("正確性-sonnet", "邊界-sonnet", "整合-sonnet"):
                _fr_report(root, f"code-big{i}", f"r1-{seat}.md", text)
        big = _fr_seat([("F1", "路徑前綴比對沒加分隔符", "major")]) + ("填充一行文字\n" * 300000) + "## F2 被截掉的\n\nseverity: major\n"
        _fr_report(root, "code-huge", "r1-邊界-sonnet.md", big)
        (root / "governance" / "review-reports" / "code-latin" / "r1-邊界-sonnet.md").parent.mkdir(parents=True, exist_ok=True)
        (root / "governance" / "review-reports" / "code-latin" / "r1-邊界-sonnet.md").write_bytes(
            b"severity: major\n\n## F1 \xff\xfe path startswith \xe9\n\nseverity: major\n")
        t0 = time.monotonic()
        rc1, out1, err1 = _fr_call(m.cmd_finding_rules_stats, repo=str(root), as_json=True)
        rc2, out2, err2 = _fr_call(m.cmd_finding_rules_candidates, repo=str(root), as_json=True)
        dt = time.monotonic() - t0
        check("S12 stats 與 candidates 在 30 秒內跑完", rc1 == 0 and rc2 == 0 and dt < 30, f"{rc1} {rc2} {dt:.1f}s {err1[:200]} {err2[:200]}")
        fs = m._fr_findings(root)
        huge = [f["id"] for f in fs if f["loop"] == "code-huge"]
        check("S12 超過 2MB 只讀前 2MB(截掉那條不算)", huge == ["F1"], str(huge))
        check("S12 非 UTF-8 報告照讀", any(f["loop"] == "code-latin" for f in fs), "")
        hits, skipped = m._fr_check_source("#" * (m._FR_MAX_SRC_BYTES + 1), "huge.py", [])
        check("S12 原始碼超過上限不解析、列進沒檢查", not hits and skipped and f"超過 {m._FR_MAX_SRC_BYTES // (1024 * 1024)}MB" in skipped[0]["why"], str(skipped))
        long_expr = "def f(a):\n    return " + "+".join(["a"] * 600) + "\n"
        deep = "x = " + "(" * 400 + "1" + ")" * 400 + "\n"
        for label, src in (("600 項的 a+a+…", long_expr), ("400 層巢狀括號", deep)):
            try:
                hits, skipped = m._fr_check_source(src, "x.py", [])
                check(f"S12 {label} 不丟例外", True)
            except Exception as ex:   # noqa: BLE001 —— 要的就是「不丟例外」
                check(f"S12 {label} 不丟例外", False, repr(ex))
    finally:
        shutil.rmtree(root, ignore_errors=True)
