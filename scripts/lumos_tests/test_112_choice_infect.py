# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_112_choice_infect:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──



# ── 選擇點存活分得開的輸入(Projects/選擇點存活分得開的輸入_計劃):類別提示與感染觀測 ──
def t_choice_kill_hints_table():
    """[分得開 S1] check.py 的 CHOICE_KILL_HINTS 少一類(NUL)、多一類(XYZ)、值是空字串(ROR)→ choice_tables 回報問題、lumos 讀表整張判壞;
    七類齊全 → 表帶 hints 七個鍵、值跟 CHOICE_KILL_HINTS 相同。判準來源:預期值表 S1 四列(〈用詞〉類別提示)。
    翻紅釘:拿掉鍵比對 → 少 NUL、多 XYZ 兩條紅;拿掉非空檢查 → 空字串那條紅;choice_tables 不輸出 hints → 對照那條紅。"""
    m = _load_lumos_inproc()
    kp = _ktpack()
    text = _choice_real_cat().read_text(encoding="utf-8")
    good = dict(kp.CHOICE_KILL_HINTS)
    tables, probs = kp.choice_tables(text)
    check("S1 ★對照★ 七類齊全 → 沒有問題、hints 七個鍵", probs == [] and sorted(tables.get("hints") or {}) == sorted(kp.CHOICE_CATEGORIES)
          and len(tables["hints"]) == 7 and tables["hints"] == good, str(probs)[:300])
    check("S1 ROR 的提示是計劃表那一句", good.get("ROR") == "用比較的邊界值附近當輸入(門檻 100 就測 100 與它兩側),不只測遠離門檻的值", str(good.get("ROR")))
    real = m._kt_pack_check
    m._kt_pack_check = lambda: (kp, None)
    try:
        for label, hints, word in (("少 NUL", {k: v for k, v in good.items() if k != "NUL"}, "NUL"), ("多一個 XYZ 類", dict(good, XYZ="測一下"), "XYZ"),
                                   ("ROR 的值是空字串", dict(good, ROR=""), "ROR"), ("ROR 的值是空白", dict(good, ROR="   "), "ROR")):
            kp.CHOICE_KILL_HINTS = hints
            _t, probs = kp.choice_tables(text)
            hit = [p for p in probs if "CHOICE_KILL_HINTS" in str(p[1]) and word in str(p[1])]
            check(f"S1 {label} → choice_tables 回報提示表的問題(指出 {word})", bool(hit), str(probs)[:300])
            t2, why, _miss = m._choice_tables(_choice_real_cat())
            check(f"S1 {label} → lumos 讀表整張判壞", t2 is None and "表壞" in str(why), str(why)[:200])
    finally:
        kp.CHOICE_KILL_HINTS = good
        m._kt_pack_check = real
    t3, why, _miss = m._choice_tables(_choice_real_cat())
    check("S1 lumos 讀表帶 hints(同讀 tiers 那條路)", t3 is not None and t3.get("hints") == good, str(why))



def _cki_muts(m, tables, body, specs, ln=5, fp="0" * 16, cs=False):
    """假命中(specs:(列號, 節點字, mv))在 body 第 ln 行(_choice_wrap 包過)上,_choice_pick_iter 依序交出的全部候選壞法(真實的壞法 dict 形狀)。
    cs=True:改用 C# 的檔(_cs_wrap 包、路徑 _CS_MAIN,本體第一行是第 7 行),壞法照 C# 的語法參數產。"""
    import bisect as _bi
    src = _cs_wrap(body) if cs else _choice_wrap(body)
    ln = 7 if cs and ln == 5 else ln
    rows = {r["id"]: r for r in tables["choice"]}
    hits = [_choice_hit(src, rid, node, mv=mv) for rid, node, mv in specs]
    bb = src.encode("utf-8")
    starts = m._choice_line_index(bb)
    for h in hits:
        h["anchor"], h["op"] = m._choice_anchor(bb, h, rows[h["rule"]])
    return list(m._choice_pick_iter(_CS_MAIN if cs else _CHOICE_MAIN, src, bb, lambda o: _bi.bisect_right(starts, o), ln, hits, rows,
                                    tables["categories"], fp))


def _cki_mut(m, tables, body, specs, tpl, ln=5, cs=False):
    """同 _cki_muts,取樣板是 tpl 的那一個候選。"""
    return next((x for x in _cki_muts(m, tables, body, specs, ln, cs=cs) if x["template"] == tpl), None)


def t_choice_kill_hint_line():
    """[分得開 S2] 存活提示:ROR 存活印「怎麼殺掉它:…」,建議輸入照原式左右位置與壞版實算、超出型別範圍的不給;為什麼欄空的時提示照印在存活行之後;
    AOR 印自己那類的提示;choice-points 的行順序是 存活 → 為什麼 → 怎麼殺掉它 → 範圍項。判準來源:預期值表 S2 十二列(〈用詞〉建議邊界值、〈範圍〉1 行的順序)。
    壞法用真的 _choice_pick_iter 從假命中挑(形狀同 choice-kill 交出的),不手造。
    翻紅釘:不照左右位置代入 → `0 < count`、`100 > total` 兩條紅;不跳超出型別範圍的值 → 2147483647 那條紅;字面值不剝底線或 L → 1__000L 那條紅;
    用 \\d 比對 → 全形數字那條紅;提示排在為什麼之前 → 順序那條紅。"""
    m, tables = _choice_tables_ip()
    hints = tables["hints"]

    def line(body, node, mv, tpl, rid="C-1"):
        mut = _cki_mut(m, tables, body, ((rid, node, mv),), tpl)
        got = m._choice_hint_lines(mut, hints) if mut else None
        return got, mut
    cases = (("`total > 100` 壞成 `>=`", "        val ok = total > 100\n", "total > 100", {"A": "total", "B": "100"}, "$A >= $B", "C-1", "建議輸入:total = 100"),
             ("`total > 100` 壞成 `<`", "        val ok = total > 100\n", "total > 100", {"A": "total", "B": "100"}, "$A < $B", "C-1", "建議輸入:total = 101"),
             ("`total > 100` 壞成 `false`", "        val ok = total > 100\n", "total > 100", {"A": "total", "B": "100"}, "false", "C-1", "建議輸入:total = 101"),
             ("`total > 100` 壞成 `true`", "        val ok = total > 100\n", "total > 100", {"A": "total", "B": "100"}, "true", "C-1", "建議輸入:total = 100"),
             ("`0 < count` 壞成 `false`", "        val ok = 0 < count\n", "0 < count", {"A": "0", "B": "count"}, "false", "C-2", "建議輸入:count = 1"),
             ("`100 > total` 壞成 `>=`", "        val ok = 100 > total\n", "100 > total", {"A": "100", "B": "total"}, "$A >= $B", "C-1", "建議輸入:total = 100"),
             ("`total > 1__000L` 壞成 `>=`", "        val ok = total > 1__000L\n", "total > 1__000L", {"A": "total", "B": "1__000L"}, "$A >= $B", "C-1",
              "建議輸入:total = 1000"),
             ("`count < 5` 壞成 `false`(只有 N-1 分得開;代碼審 r1 測試合約 T3)", "        val ok = count < 5\n", "count < 5", {"A": "count", "B": "5"}, "false", "C-2",
              "建議輸入:count = 4"),
             ("`a.b > 5` 壞成 `>=`(另一邊不是單一識別字)", "        val ok = a.b > 5\n", "a.b > 5", {"A": "a.b", "B": "5"}, "$A >= $B", "C-1", "建議輸入:讓另一邊等於 5"))
    for label, body, node, mv, tpl, rid, want in cases:
        got, mut = line(body, node, mv, tpl, rid)
        check(f"S2 {label} → 一行「怎麼殺掉它:<ROR 提示>」含「{want}」", got is not None and len(got) == 1
              and got[0].startswith("      怎麼殺掉它:" + hints["ROR"]) and want in got[0], f"{got} {mut and mut.get('template')}")
    for label, body, node, mv, tpl in (("`x > 2147483647` 壞成 `false`", "        val ok = x > 2147483647\n", "x > 2147483647", {"A": "x", "B": "2147483647"}, "false"),
                                       ("`total > ７` 全形數字", "        val ok = total > ７\n", "total > ７", {"A": "total", "B": "７"}, "$A >= $B"),
                                       ("`total > limit`", "        val ok = total > limit\n", "total > limit", {"A": "total", "B": "limit"}, "$A >= $B"),
                                       ("`1 > 2` 兩邊都是字面值", "        val ok = 1 > 2\n", "1 > 2", {"A": "1", "B": "2"}, "$A >= $B")):
        got, _mut = line(body, node, mv, tpl)
        check(f"S2 {label} → 印提示、不印建議輸入", got is not None and len(got) == 1 and got[0] == "      怎麼殺掉它:" + hints["ROR"], str(got))
    got, _mut = line("        val ok = x > 2147483646\n", "x > 2147483646", {"A": "x", "B": "2147483646"}, "false")
    check("S2 ★對照★ `x > 2147483646` 壞成 `false` → 建議 x = 2147483647(還在 Int 範圍內)", got and "建議輸入:x = 2147483647" in got[0], str(got))
    got, _mut = line("        val ok = x > 2147483647L\n", "x > 2147483647L", {"A": "x", "B": "2147483647L"}, "false")
    check("S2 ★對照★ 帶 L 的同一個數當 Long → 建議 x = 2147483648", got and "建議輸入:x = 2147483648" in got[0], str(got))
    aor = _cki_mut(m, tables, "        val t = a + b\n", (("C-11", "a + b", {"A": "a", "B": "b"}),), "$A - $B")
    got = m._choice_hint_lines(aor, hints) if aor else None
    check("S2 AOR 存活 → 印「別只用 0 或 1 這種單位元素…」", got == ["      怎麼殺掉它:別只用 0 或 1 這種單位元素,挑運算前後結果不同的數"], str(got))
    check("S2 不給 hints → 不印(舊呼叫的輸出不變)", aor is not None and m._choice_hint_lines(aor, None) == [], "")
    mut = _cki_mut(m, tables, "        val ok = total > 100\n", (("C-1", "total > 100", {"A": "total", "B": "100"}),), "$A >= $B")
    x = {"file": _CHOICE_MAIN, "line": 5, "fp": "f" * 16, "decl": "", "status": "mutant", "mutant": mut}
    st = {(x["file"], x["fp"]): "存活"}
    out = m._choice_points_lines(x, st, scope={(x["file"], x["fp"]): "範圍項:甲"}, hints=hints)
    kinds = [ln.strip().split(":")[0] for ln in out[1:]]
    check("S2 choice-points 行順序:存活 → 為什麼 → 怎麼殺掉它 → 範圍項", kinds == ["為什麼行為不同", "怎麼殺掉它", "範圍項"], str(out))
    out0 = m._choice_points_lines(x, st, scope={(x["file"], x["fp"]): "範圍項:甲"})
    check("S2 不帶新參數 → 行數照舊(存活、為什麼、範圍項)", len(out0) == 3 and not any("怎麼殺掉它" in ln for ln in out0), str(out0))
    x2 = dict(x, mutant=dict(mut, why="(無)"))
    out2 = m._choice_points_lines(x2, st, hints=hints)
    check("S2 為什麼欄是 (無) → 提示印在存活那行之後", len(out2) == 2 and out2[1].startswith("      怎麼殺掉它:"), str(out2))
    out3 = m._choice_points_lines(x, {(x["file"], x["fp"]): "殺掉 by t(S1)"}, hints=hints)
    check("S2 不是存活 → 不印提示", len(out3) == 1, str(out3))
    roots = []
    try:
        root, fake = _ck_repo(1, {})
        roots += [root, fake]
        r = _ck_run(root, fake)
        _sv, nxt, _h = _cks_after(r.stdout, _ck_loc(1))
        lines = r.stdout.splitlines()
        i = next((k for k, ln in enumerate(lines) if ln.startswith("  " + _ck_loc(1)) and "存活" in ln), None)
        # 這個假 repo 的壞法是 C-7(`===` 換成 `!==`)屬相等類,提示是相等類那句(Issues/選擇點存活提示相等類不對題而CSharp拿不到建議輸入)
        check("S2 choice-kill 判成存活那一處(一般):為什麼那行之後印怎麼殺掉它(相等類提示)", i is not None and lines[i + 1].startswith("      為什麼行為不同")
              and lines[i + 2] == "      怎麼殺掉它:" + m._CHOICE_HINT_EQ, r.stdout[-600:])
        root2, fake2 = _ckc_repo(1, {"__cov__": {"pass": {}}})
        roots += [root2, fake2]
        r2 = _ckc_run(root2, fake2)
        lines = r2.stdout.splitlines()
        i = next((k for k, ln in enumerate(lines) if ln.startswith("  " + _ck_loc(1)) and "依覆蓋判" in ln), None)
        check("S2 choice-kill 判成存活那一處(依覆蓋判):為什麼那行之後印怎麼殺掉它", i is not None and lines[i + 2] == "      怎麼殺掉它:" + m._CHOICE_HINT_EQ,
              r2.stdout[-600:])
    finally:
        _ck_cleanup(*roots)


def t_choice_kill_hint_equality_and_csharp():
    """[Issues/選擇點存活提示相等類不對題而CSharp拿不到建議輸入] 相等類(`==`、`!=`、`===`、`!==` 互換)存活時,提示講「兩邊相等、不相等各造一筆」,
    不講大小比較的「門檻兩側」;C# 的比較列(列號 CS-)跟 Kotlin 一樣算得出建議輸入。壞法用真的型錄(Kotlin、C# 各一份)與 _choice_pick_iter 從假命中挑。
    翻紅釘:相等類判斷拿掉 → 相等那幾條印成 ROR 那句;建議輸入只認 C- 列號 → C# 的建議輸入那幾條紅;相等判斷看壞版不看原式 → `true`/`false` 對照條紅。"""
    m, kt = _choice_tables_ip()
    o_env = dict(_os_mod.environ)
    try:
        _os_mod.environ.pop("LUMOS_CS_CATALOG", None)
        cs, why, _miss = m._choice_lang_tables("csharp")
    finally:
        _os_mod.environ.clear()
        _os_mod.environ.update(o_env)
    assert cs is not None, why
    ror = kt["hints"]["ROR"]

    def eq_line(got):
        return got is not None and len(got) == 1 and got[0].startswith("      怎麼殺掉它:") and ror not in got[0] \
            and "兩邊相等" in got[0] and "不相等" in got[0]
    for label, tabs, is_cs, body, rid, node, mv, tpl, want in (
            ("C# `total == 100` 壞成 `!=`(CS-5)", cs, True, "        var ok = total == 100;\n", "CS-5", "total == 100", {"A": "total", "B": "100"}, "$A != $B",
             "建議輸入:total = 100"),
            ("C# `total != 100` 壞成 `==`(CS-6)", cs, True, "        var ok = total != 100;\n", "CS-6", "total != 100", {"A": "total", "B": "100"}, "$A == $B",
             "建議輸入:total = 100"),
            ("C# `a == b` 壞成 `!=`(沒有字面值)", cs, True, "        var ok = a == b;\n", "CS-5", "a == b", {"A": "a", "B": "b"}, "$A != $B", None),
            ("Kotlin `total == 100` 壞成 `!=`(C-5,同族)", kt, False, "        val ok = total == 100\n", "C-5", "total == 100", {"A": "total", "B": "100"},
             "$A != $B", "建議輸入:total = 100"),
            ("Kotlin `a === b` 壞成 `!==`(C-7,同族)", kt, False, "        val ok = a === b\n", "C-7", "a === b", {"A": "a", "B": "b"}, "$A !== $B", None)):
        mut = _cki_mut(m, tabs, body, ((rid, node, mv),), tpl, cs=is_cs)
        got = m._choice_hint_lines(mut, tabs["hints"]) if mut else None
        check(f"相等類 {label} → 印「兩邊相等、不相等各一筆」那句,不印門檻兩側", eq_line(got), f"{got} {mut and mut.get('row')}")
        if want:
            check(f"相等類 {label} → 同一行帶「{want}」", got is not None and want in got[0], str(got))
        else:
            check(f"相等類 {label} → 沒有字面值不帶建議輸入", got is not None and "建議輸入" not in got[0], str(got))
    for label, body, rid, node, mv, tpl, want in (
            ("`total > 100` 壞成 `>=`(CS-1)", "        var ok = total > 100;\n", "CS-1", "total > 100", {"A": "total", "B": "100"}, "$A >= $B", "建議輸入:total = 100"),
            ("`count < 5` 壞成 `false`(CS-2)", "        var ok = count < 5;\n", "CS-2", "count < 5", {"A": "count", "B": "5"}, "false", "建議輸入:count = 4"),
            ("`total >= 100` 壞成 `true`(CS-3)", "        var ok = total >= 100;\n", "CS-3", "total >= 100", {"A": "total", "B": "100"}, "true", "建議輸入:total = 99"),
            ("`100 <= total` 壞成 `<`(CS-4)", "        var ok = 100 <= total;\n", "CS-4", "100 <= total", {"A": "100", "B": "total"}, "$A < $B",
             "建議輸入:total = 100")):
        mut = _cki_mut(m, cs, body, ((rid, node, mv),), tpl, cs=True)
        got = m._choice_hint_lines(mut, cs["hints"]) if mut else None
        check(f"C# 大小比較 {label} → 印 ROR 提示並帶「{want}」", got is not None and len(got) == 1 and got[0].startswith("      怎麼殺掉它:" + ror)
              and want in got[0], f"{got} {mut and (mut.get('row'), mut.get('template'))}")
    # 對照:大小比較壞成 true/false 照舊是 ROR 那句(相等判斷看原式的運算子,不看壞版)
    mut = _cki_mut(m, kt, "        val ok = total > 100\n", (("C-1", "total > 100", {"A": "total", "B": "100"}),), "false")
    got = m._choice_hint_lines(mut, kt["hints"]) if mut else None
    check("★對照★ Kotlin `total > 100` 壞成 `false` → 照舊印 ROR 那句", got is not None and got[0].startswith("      怎麼殺掉它:" + ror), str(got))
    got = m._choice_hint_lines(mut, kt["hints"], "infected") if mut else None
    check("★對照★ 觀測 infected 時照舊換成「測試已讓兩版…」那句", got == ["      怎麼殺掉它:" + m._CHOICE_HINT_INFECTED], str(got))
    mut = _cki_mut(m, kt, "        val ok = total == 100\n", (("C-5", "total == 100", {"A": "total", "B": "100"}),), "$A != $B")
    got = m._choice_hint_lines(mut, kt["hints"], "unreached") if mut else None
    check("★對照★ 相等類觀測 unreached 時照舊換成「先讓測試走到…」那句", got == ["      怎麼殺掉它:" + m._CHOICE_HINT_UNREACHED], str(got))



def t_choice_infect_node_chars():
    """[分得開 S13] 節點前面同一行有中文(`val 上限 = 3; if (n > 上限)`)→ 壞法帶的 node_s、node_e 是身分 old 裡的字元位移,切出來正好是 `n > 上限`,
    node_old 等於它、node_new 是壞版那段、operands 是 $A、$B 原文、anchor 是運算子;UOI(C-17)插在開頭的 `!` 算進 node_new、operands 取節點本身;
    C-33 插在節點前的 `!!` 落在節點外。判準來源:預期值表 S13(〈用詞〉壞法的節點資訊)。
    翻紅釘:用位元組位移切字串 → 中文那條紅;node_new 套了節點外的編輯 → C-33 那條紅。"""
    m, tables = _choice_tables_ip()
    body = "        val 上限 = 3; if (n > 上限) go()\n"
    for tpl, new in (("$A < $B", "n < 上限"), ("$A >= $B", "n >= 上限"), ("false", "false")):
        mut = _cki_mut(m, tables, body, (("C-1", "n > 上限", {"A": "n", "B": "上限"}),), tpl)
        old = (mut or {}).get("identity", {}).get("old", "")
        check(f"S13 壞成 {tpl}:node_s、node_e 對到 `n > 上限` 這段字元", mut is not None and old[mut["node_s"]:mut["node_e"]] == "n > 上限",
              f"{mut and (mut.get('node_s'), mut.get('node_e'))} {old!r}")
        check(f"S13 壞成 {tpl}:node_old、node_new、operands、anchor", mut is not None and mut.get("node_old") == "n > 上限" and mut.get("node_new") == new
              and mut.get("operands") == ["n", "上限"] and mut.get("anchor") == "運算子", str(mut and {k: mut.get(k) for k in ("node_old", "node_new", "operands", "anchor")}))
        if mut is not None:
            o = mut["identity"]["old"]
            check(f"S13 壞成 {tpl}:old 換掉節點那段後等於身分 new(節點外沒有編輯)", o[:mut["node_s"]] + mut["node_new"] + o[mut["node_e"]:] == mut["identity"]["new"],
                  mut["identity"]["new"])
    uoi = _cki_mut(m, tables, "        if (上限ok) go()\n", (("C-17", "上限ok", {}),), "!$X")
    check("S13 UOI(C-17)開頭插 `!` 算進 node_new、operands 取節點本身、anchor 運算元起始",
          uoi is not None and uoi.get("node_old") == "上限ok" and uoi.get("node_new") == "!上限ok" and uoi.get("operands") == ["上限ok"]
          and uoi.get("anchor") == "運算元起始", str(uoi and {k: uoi.get(k) for k in ("node_old", "node_new", "operands", "anchor")}))
    nul = _cki_mut(m, tables, "        val k = 甲 ?.長度\n", (("C-33", "?.長度", {}),), "!!.")
    check("S13 C-33 插在節點前(空白之前)的 `!!` 落在節點外:node_new 只套節點範圍裡的那一個編輯(?. → .)", nul is not None and nul.get("node_old") == "?.長度"
          and nul.get("node_new") == ".長度" and nul.get("anchor") == "安全呼叫符", str(nul and {k: nul.get(k) for k in ("node_old", "node_new", "anchor")}))



def _cki_ev(fp, infect, why="", commit="c1", ts="2026-12-03T10:00:00+08:00", **kw):
    """一筆 infect 事件(形狀同 _ChoiceKillRun.infect 寫的:file、fp、new_sha、tests_sha、token、run_id、infect、infect_why、infect_tests)。"""
    return {"ts": ts, "commit": commit, "gate": "choice-kill", "kind": "infect", "hard": False, "nodes": [], "note": "x", "file": _CHOICE_MAIN, "fp": fp,
            "new_sha": "n" * 16, "tests_sha": "t" * 16, "token": _os_mod.urandom(8).hex(), "run_id": "r" * 12, "infect": infect, "infect_why": why,
            "infect_tests": ["kotlin-junit:alphaCase"], **kw}


def t_choice_infect_ledger():
    """[分得開 S12] infect 事件的讀側:_choice_ledger_aux 收進那一行的 infect(同鍵取最後一筆);infect 值不在四種之內(maybe)、欄位型別不對
    (infect_tests 不是字串清單、tests_sha 是數字)略過;gov --stats:同一個提交兩個存活各一筆都算到、三類原因與觀測後被殺掉照算;帳上沒有 infect 事件不印觀測那一行。
    判準來源:預期值表 S12 三列(〈範圍〉2 帳的讀寫登記)。翻紅釘:種類白名單沒加 infect → 第一條紅;不驗四種 → maybe 那條紅;
    gov 去重不靠 token(同提交同類)→ 兩筆變一筆紅;沒有事件也印 → 最後一條紅。"""
    import json as _j
    import shutil
    m = _load_lumos_inproc()
    a, b = _cki_ev("甲", "same"), _cki_ev("甲", "infected")
    aux = m._choice_ledger_aux([a, b])
    check("S12 _choice_ledger_aux 收進 infect、同鍵取最後一筆", (aux.get((_CHOICE_MAIN, "甲")) or {}).get("infect") is b, str(aux)[:300])
    for label, ev in (("infect 值是 maybe", _cki_ev("乙", "maybe")), ("infect_tests 不是字串清單", _cki_ev("乙", "same", infect_tests=[1])),
                      ("infect_tests 是字串", _cki_ev("乙", "same", infect_tests="t")), ("tests_sha 是數字", _cki_ev("乙", "same", tests_sha=3)),
                      ("缺 token", {k: v for k, v in _cki_ev("乙", "same").items() if k != "token"})):
        aux = m._choice_ledger_aux([ev])
        check(f"S12 {label} → 略過", not (aux.get((_CHOICE_MAIN, "乙")) or {}).get("infect"), str(aux)[:200])
    aux = m._choice_ledger_aux([_cki_ev("丙", "unobserved", "時間不夠")])
    check("S12 ★對照★ 四種之一、型別都對 → 收", (aux.get((_CHOICE_MAIN, "丙")) or {}).get("infect", {}).get("infect_why") == "時間不夠", str(aux)[:200])

    def line(ev):
        return _j.dumps(ev, ensure_ascii=False) + "\n"
    kill = {"ts": "2026-12-04T10:00:00+08:00", "commit": "c2", "gate": "choice-kill", "kind": "choice-kill", "hard": False, "nodes": [], "note": "x",
            "token": _os_mod.urandom(8).hex(), "file": _CHOICE_MAIN, "fp": "甲", "row": "C-1", "attempt": 2, "via": "run", "verdict": "killed",
            "killing_test": "kotlin-junit:alphaCase"}
    rows = [line(_cki_ev("甲", "same")), line(_cki_ev("乙", "infected")), line(_cki_ev("丙", "unobserved", "時間不夠")),
            line(_cki_ev("丁", "unobserved", "觀測式編不過")), line(_cki_ev("戊", "unobserved", "這類壞法不觀測")), line(kill)]
    root, vault = _stats_fixture("gctl-cki-", rows)
    try:
        out = run(vault, "gov", "--since", "9999", "--stats", expect_rc=0).stdout
        seg = next((ln for ln in out.splitlines() if "感染觀測" in ln), "")
        check("S12 gov --stats 印觀測那一行:同一個提交五筆都算到(same 1、infected 1、unobserved 3)",
              "same 1" in seg and "infected 1" in seg and "unobserved 3" in seg and "unreached 0" in seg, out[-900:])
        check("S12 沒觀測原因分三類:資格 1、時間與環境 1、套不上 1", "資格 1" in seg and "時間與環境 1" in seg and "套不上 1" in seg, seg)
        check("S12 觀測後被殺掉:same 1/1、infected 0/1、沒觀測 0/3", "same 1/1" in seg and "infected 0/1" in seg and "沒觀測 0/3" in seg, seg)
    finally:
        shutil.rmtree(root, ignore_errors=True)
    root, vault = _stats_fixture("gctl-cki-", [line(kill)])
    try:
        out = run(vault, "gov", "--since", "9999", "--stats", expect_rc=0).stdout
        check("S12 帳上沒有 infect 事件 → 不印觀測那一行(選擇點段照印)", "感染觀測" not in out and "改動選擇點" in out, out[-600:])
    finally:
        shutil.rmtree(root, ignore_errors=True)



_CKI_SAME = "      觀測:這次跑的測試求值到了這個運算式,但沒有一次讓原版和壞版算出不同的值——可能缺分得開的輸入,也可能真的等價"
_CKI_INF = "      觀測:已讓兩版算出不同的值(或其中一版丟例外),差異沒傳到斷言,或斷言沒驗到"
_CKI_UNR = "      觀測:這次跑的測試沒有一支求值到這個運算式(可能被短路或條件擋掉)"
_CKI_STALE = "      觀測:測試或壞法已變,觀測過期(重跑 choice-kill)"
_CKI_L4 = {"infected": "觀測到兩版的值不同,放行前確認差異真的看不到",
           "same": "觀測沒有反證等價,但測試也沒給過分得開的輸入;放行前要寫得出為什麼沒有輸入能分開兩版",
           "none": "沒有觀測事實支持這個等價,只是判讀的意見"}


def _cki_append(root, fp, infect, why="", tests_sha=None, new_sha=None):
    """在工作目錄的治理帳補一筆 infect 事件:new_sha 預設取帳上那一行 choice-kill 事件的、tests_sha 預設取最後一筆 run 的(形狀同 infect() 寫的)。"""
    import json as _j
    ck = [e for e in _ck_gov(root, kind="choice-kill") if e.get("fp") == fp]
    run_ = _ck_gov(root, kind="run")
    ev = _cki_ev(fp, infect, why, new_sha=new_sha or ck[-1]["new_sha"], tests_sha=tests_sha if tests_sha is not None else run_[-1]["tests_sha"])
    with open(Path(root) / "docs" / ".governance-log.jsonl", "a", encoding="utf-8") as fh:
        fh.write(_j.dumps(ev, ensure_ascii=False) + "\n")


def _ckl_gov_drop_last(root):
    """工作目錄的治理帳拿掉最後一行(_cki_append 補的那一筆;不提交)。"""
    p = Path(root) / "docs" / ".governance-log.jsonl"
    lines = p.read_text(encoding="utf-8").splitlines()
    p.write_text("\n".join(lines[:-1]) + "\n", encoding="utf-8")


def _cki_block(out, loc, pre="  "):
    """輸出裡某個存活行與它之後縮排 6 格以上的那幾行(為什麼、怎麼殺掉它、觀測、範圍項)。"""
    lines = out.splitlines()
    i = next((k for k, ln in enumerate(lines) if ln.startswith(pre + loc + " ") or ln.startswith(pre + loc + "  ")), None)
    if i is None:
        return []
    j = i + 1
    while j < len(lines) and lines[j].startswith("    ") and not lines[j].startswith(pre + _CHOICE_MAIN):
        j += 1
    return lines[i:j]


def t_choice_infect_hint_lines():
    """[分得開 S7] 觀測結果的顯示:same、infected、unreached、unobserved、沒有事件、tests_sha 過期,choice-points、choice-kill 存活與分類清單、
    判讀材料(choice-layer --template)各多印對應那一句;infected、unreached 時提示換句、不印建議輸入;第 4 層建議等價時觀測行另加對應那一句;
    依覆蓋判的存活(choice-kill 事件 tests_sha 帶 cov: 前綴)測試沒變不印過期。判準來源:預期值表 S7 九列(〈範圍〉1、3)。
    帳上的 infect 事件照 infect() 寫的形狀補進工作目錄的帳(new_sha、tests_sha 取那次 choice-kill 記的)。
    翻紅釘:不比 tests_sha → 過期那條紅;提示不隨觀測換 → infected、unreached 兩條紅;第 4 層不另加 → 三條建議等價紅;拿 choice-kill 事件的
    tests_sha(帶 cov:)比 → 依覆蓋判那條紅。"""
    roots = []
    try:
        root, fake, lid, t, rec, _ans = _ckl_setup(7, {2: 4, 3: 4, 4: 4})
        roots += [root, fake]
        check("S7 前置:第 2 到 4 行記成第 4 層", rec is not None and rec.returncode == 0, (rec.stdout + rec.stderr)[-400:] if rec else "")
        fp = {i: _ck_fp(i, 7) for i in range(1, 8)}
        _cki_append(root, fp[2], "infected")
        _cki_append(root, fp[3], "same")
        _cki_append(root, fp[4], "unobserved", "時間不夠")
        _cki_append(root, fp[5], "unreached")
        _cki_append(root, fp[7], "same", tests_sha="0" * 16)
        cp, _rows = _ckc_points(root, fake)
        # 代碼審 r1 測試合約 T2:事件的 new_sha 跟現在的壞法不同、tests_sha 相同 → 也印觀測過期(另起一份帳,不動上面那幾行的事件)
        _cki_append(root, fp[6], "same", new_sha="0" * 16)
        cp_ns, _r = _ckc_points(root, fake)
        check("S7 事件 new_sha 跟現在的壞法不同、tests_sha 相同 → 印觀測過期", any(ln.startswith(_CKI_STALE) for ln in _cki_block(cp_ns.stdout, _ck_loc(6))),
              "\n".join(_cki_block(cp_ns.stdout, _ck_loc(6))))
        _ckl_gov_drop_last(root)
        out = cp.stdout

        def want(i, obs, kill_starts, l4=None):
            loc = _ck_loc(i)
            blk = _cki_block(out, loc)
            obs_ln = [ln for ln in blk if ln.startswith("      觀測:")]
            kill = [ln for ln in blk if ln.startswith("      怎麼殺掉它:")]
            ok = len(obs_ln) == 1 and obs_ln[0].startswith(obs) and len(kill) == 1 and kill[0].startswith(kill_starts) and "建議輸入" not in kill[0]
            if l4 is not None:
                ok = ok and obs_ln[0].endswith(l4)
            kinds = [ln.strip().split(":")[0] for ln in blk[1:]]
            return ok and kinds.index("怎麼殺掉它") < kinds.index("觀測"), "\n".join(blk) or out[-900:]
        ror = "      怎麼殺掉它:造一筆兩邊相等"   # 假 repo 的壞法是 C-7(`===` 換成 `!==`)屬相等類,印相等類那句(Issues/選擇點存活提示相等類不對題而CSharp拿不到建議輸入)
        for label, i, obs, kill, l4 in (("infected、第 4 層", 2, _CKI_INF, "      怎麼殺掉它:測試已讓兩版算出不同的值,檢查斷言有沒有看這個值", _CKI_L4["infected"]),
                                        ("same、第 4 層", 3, _CKI_SAME, ror, _CKI_L4["same"]),
                                        ("unobserved(時間不夠)、第 4 層", 4, "      觀測:沒有觀測(時間不夠)", ror, _CKI_L4["none"]),
                                        ("unreached", 5, _CKI_UNR, "      怎麼殺掉它:先讓測試走到這個運算式", None),
                                        ("沒有 infect 事件", 6, f"      觀測:還沒觀測(choice-kill --only {_ck_loc(6)} 補)", ror, None),
                                        ("tests_sha 跟現在算的不同", 7, _CKI_STALE, ror, None)):
            ok, detail = want(i, obs, kill, l4)
            check(f"S7 choice-points {label}:提示與觀測行照表、順序 怎麼殺掉它 → 觀測", ok, detail)
        blk5 = _cki_block(out, _ck_loc(5))
        check("S7 choice-points 沒有第 4 層的存活:觀測行不另加建議等價那句", blk5 and not any(any(v in ln for v in _CKI_L4.values()) for ln in blk5), "\n".join(blk5))
        r = _ck_run(root, fake)
        for label, i, obs in (("infected", 2, _CKI_INF), ("same", 3, _CKI_SAME), ("unreached", 5, _CKI_UNR), ("過期", 7, _CKI_STALE),
                              ("沒有事件", 6, "      觀測:還沒觀測")):
            blk = _cki_block(r.stdout, _ck_loc(i), pre="    ")
            check(f"S7 存活與分類清單 {label}:多印觀測那一行", any(ln.startswith(obs) for ln in blk), "\n".join(blk) or r.stdout[-900:])
        blk2 = _cki_block(r.stdout, _ck_loc(2), pre="    ")
        check("S7 存活與分類清單 infected 第 4 層:另加那一句、提示換句", any(ln.endswith(_CKI_L4["infected"]) for ln in blk2)
              and any(ln.startswith("      怎麼殺掉它:測試已讓兩版") for ln in blk2), "\n".join(blk2))
        t2 = _ckl_cmd(root, fake, "--template", "--diff", "main..HEAD")
        mat = t2.stdout
        # 材料只放事實:不帶補法與重跑的指令(t_choice_layer_template 的「材料不含處置提示」;實作回報記這一處跟計劃字面的差別)
        for label, obs in (("unreached", _CKI_UNR.strip()), ("過期", "觀測:測試或壞法已變,觀測過期\n"), ("沒有事件", "觀測:還沒觀測\n")):
            check(f"S7 判讀材料 {label}:每個存活附觀測那一行當事實", obs in mat, mat[-1500:])
        check("S7 判讀材料不帶 choice-kill 指令", "choice-kill" not in mat, mat[-1500:])
        check("S7 判讀材料:每個存活多一行怎麼殺掉它(unreached 換句)", "怎麼殺掉它:先讓測試走到這個運算式" in mat and mat.count("怎麼殺掉它:") >= 3, mat[-1200:])
        root2, fake2 = _ckc_repo(1, {"__cov__": {"pass": {}}})
        roots += [root2, fake2]
        _ckc_run(root2, fake2)
        ck = _ck_gov(root2, kind="choice-kill")
        check("S7 前置:依覆蓋判的存活(tests_sha 帶 cov: 前綴)", ck and ck[-1].get("via") == "cov" and str(ck[-1].get("tests_sha")).startswith("cov:"), str(ck)[:300])
        _cki_append(root2, _ck_fp(1, 1), "unobserved", "沒有測試經過")
        cp2, _r2 = _ckc_points(root2, fake2)
        blk = _cki_block(cp2.stdout, _ck_loc(1))
        check("S7 依覆蓋判的存活、測試沒變 → 印沒有觀測(沒有測試經過),不印過期", any(ln == "      觀測:沒有觀測(沒有測試經過)" for ln in blk), "\n".join(blk) or cp2.stdout[-600:])
    finally:
        _ck_cleanup(*roots)


class _CkiClock:
    t = 1000.0


class _CkiFake:
    """_InfectPrep 用的假執行器(換掉 _kill_run;形狀同它的回傳 (rc, 輸出, 秒, 逾時)):照指令分編譯(`…UnitTestKotlin`)與合併呼叫(`--tests '*名'`);
    假時鐘照 cfg 的 compile_secs、merge_secs 前進,超過這次的上限就當逾時(時鐘只走到上限)。編譯:樹上套了觀測式(認 `"lumos.infect.R iN"` 與 node_old 的 a<k>)
    而 k 在 cfg["bad"] 裡 → 在那一行報 Kotlin 形狀的錯誤;bad_elsewhere 的報在第 1 行(觀測式以外的行);batch_only 只在同時套兩個以上時報。
    合併呼叫:照 cfg["infect"] {測試名: {k: R|D}} 寫觀測檔(同一次呼叫每個鍵只寫一次)、cfg["junk"] 另寫的行;on_test(self, 名, 第幾次) 可以改樹或刪檔;
    fail_by_call {第幾次合併呼叫: [紅的測試名]}(不在這次名字裡的另寫一筆失敗案例)。結果檔照 Gradle 的位置寫。"""

    def __init__(self, wt, clock, cfg):
        self.wt, self.clock, self.cfg, self.calls, self.n_test = wt, clock, cfg, [], 0

    def _insts(self, src):
        import re as _re
        return _re.findall(r'java\.io\.File\(("(?:[^"\\]|\\.)*")\)\.appendText\(s\) \}; __lumosW\("lumos\.infect\.R (i\d+)".*?val __lumosO = try \{ \((.*?)\) \} catch', src)

    def __call__(self, cmd, cwd, timeout, keep_re=None, started=None, merge=None, keep_max=20):
        import json as _j
        import re as _re
        vm = _os_mod.path.join(self.wt, _CHOICE_MAIN)
        src = open(vm, encoding="utf-8").read()
        insts = self._insts(src)
        ks = {iid: _re.findall(r"a(\d+)", old)[0] for _l, iid, old in insts}
        if "UnitTestKotlin" in cmd:
            cost = self.cfg.get("compile_secs", 0)
            self.calls.append(("compile", sorted(ks.values(), key=int), timeout))
            if cost > timeout:
                self.clock.t += timeout
                return None, "", timeout, True
            self.clock.t += cost
            errs = [f"e: file://{vm}:1:1 Unresolved reference: 環境壞了"] if self.cfg.get("base_red") else []
            for no, ln in enumerate(src.split("\n"), 1):
                for iid, k in ks.items():
                    if f'"lumos.infect.R {iid}"' not in ln:
                        continue
                    if k in self.cfg.get("bad", ()):
                        errs.append(f"e: file://{vm}:{no}:9 Type mismatch: 觀測式")
                    if k in self.cfg.get("bad_elsewhere", ()):
                        errs.append(f"e: file://{vm}:1:1 Smart cast impossible")
                    if k in self.cfg.get("batch_only", ()) and len(ks) >= 2:
                        errs.append(f"e: file://{vm}:{no}:9 Type mismatch: 只在合批時")
            return (1 if errs else 0), "\n".join(errs), cost, False
        names = _re.findall(r"--tests '\*([^']+)'", cmd)
        self.n_test += 1
        cost = self.cfg.get("merge_secs", 0)
        self.calls.append(("test", names, timeout))
        if cost > timeout:
            self.clock.t += timeout
            return None, "", timeout, True
        self.clock.t += cost
        path = _j.loads(insts[0][0].replace("\\$", "$")) if insts else None
        if path:
            seen = set()
            with open(path, "a", encoding="utf-8") as fh:
                for _l, iid, _old in insts:
                    for n in names:
                        how = ((self.cfg.get("infect") or {}).get(n) or {}).get(ks[iid])
                        for tag in (("R", "D") if how == "D" else ("R",) if how == "R" else ()):
                            if (tag, iid) not in seen:
                                seen.add((tag, iid))
                                fh.write(f"{tag} {iid}\n")
                for extra in self.cfg.get("junk", ()):
                    fh.write(extra + "\n")
        if self.cfg.get("on_test"):
            self.cfg["on_test"](self, names, self.n_test)
        fails = list((self.cfg.get("fail_by_call") or {}).get(self.n_test, []))
        rdir = _os_mod.path.join(cwd, "app", "build", "test-results", "testDebugUnitTest")
        _os_mod.makedirs(rdir, exist_ok=True)
        allc = names + [f for f in fails if f not in names]
        cases = "".join('<testcase name="%s" classname="x.VmTest">%s</testcase>' % (n, '<failure message="b" type="java.lang.AssertionError">b</failure>'
                                                                                   if n in fails else "") for n in allc)
        with open(_os_mod.path.join(rdir, "TEST-x.VmTest.xml"), "w", encoding="utf-8") as fh:
            fh.write('<?xml version="1.0" encoding="UTF-8"?><testsuite name="x.VmTest" tests="%d" failures="%d" errors="0" skipped="0">%s</testsuite>'
                     % (len(allc), len(fails), cases))
        return (1 if fails else 0), "\n".join(n + (" FAILED" if n in fails else " PASSED") for n in names), cost, False


def _cki_site(n):
    """_InfectPrep 的假現場:臨時 git repo(Vm.kt 有 n 行 `val k<i> = a<i> === b<i>`,已提交)、暫存資料夾 → (SimpleNamespace 形狀同 cmd_guard_kill 交給準備物件的
    mctx, repo 路徑, 原文)。"""
    import types
    tmp = Path(tempfile.mkdtemp(prefix="gctl-cki-"))
    src = _choice_wrap(_ck_body(n))
    (tmp / _CHOICE_MAIN).parent.mkdir(parents=True, exist_ok=True)
    (tmp / _CHOICE_MAIN).write_text(src, encoding="utf-8")
    for a in (("init", "-q", "-b", "main"), ("config", "user.email", "t@t.t"), ("config", "user.name", "t"), ("add", "-A"), ("commit", "-qm", "init")):
        subprocess.run(["git", *a], cwd=tmp, capture_output=True)
    scratch = tmp / "scratch"
    scratch.mkdir()
    c = types.SimpleNamespace(plat="kotlin-junit", gkey=("kotlin-junit", None), module=None, plist=[], pentry={"root": str(tmp), "profile": {"name_filter": "ident"}, "profile_name": "kotlin-junit"},
                              run_cmd=_CKM_CMD, pdata={"platforms": {}}, run_dir=str(tmp), wt=str(tmp), wt_real=_os_mod.path.realpath(str(tmp)),
                              mstate={"w": 0, "r": 0, "unsure": set()}, floor=3.0, coll_cache={}, scratch=str(scratch), hk=None, results=[])
    return c, tmp, src


def _cki_item(i, tests=("alphaCase",)):
    """第 i 行(`val k<i> = a<i> === b<i>`)的觀測項(形狀同 infect() 交給 _InfectPrep 的)。"""
    old = f"        val k{i} = a{i} === b{i}"
    ns = old.index(f"a{i} === b{i}")
    return {"loc": _ck_loc(i), "id": f"i{i}", "file": _CHOICE_MAIN, "old": old, "node_s": ns, "node_e": ns + len(f"a{i} === b{i}"),
            "node_old": f"a{i} === b{i}", "node_new": f"a{i} !== b{i}", "tests": list(tests)}


def _cki_prep(m, items, cfg, window=600.0, n=None, calls_max=None):
    """跑一次 _InfectPrep.run(假現場、假執行器、假時鐘)→ (結果 {定位: (結果, 原因, 測試名)}, 假執行器, 現場, 還原後原文相同?, 準備物件, 花掉的假秒數)。"""
    c, tmp, src = _cki_site(n or max(int(it["id"][1:]) for it in items))
    clock = _CkiClock()
    clock.t = 1000.0
    got = {}
    prep = m._InfectPrep({("kotlin-junit", None): items}, lambda loc, _p, r, why, tests: got.__setitem__(loc, (r, why, tests)), clock.t + window,
                         **({"calls_max": calls_max} if calls_max else {}))
    fake = _CkiFake(str(tmp), clock, cfg)
    fake.c = c
    prep.runner, prep.now = fake, (lambda: clock.t)
    t0 = clock.t
    try:
        prep.run(c)
        same = (tmp / _CHOICE_MAIN).read_text(encoding="utf-8") == src
    finally:
        _ck_cleanup(tmp)
    return got, fake, c, same, prep, clock.t - t0


def t_choice_infect_classify():
    """[分得開 S4] 觀測結果:觀測檔裡甲有 D 行、乙只有 R 行、丙沒有任何行、另有一行看不懂 → infected、same、unreached,看不懂的略過;觀測檔是空的 → 全部 unreached;
    呼叫後觀測檔不見、超過上限(9MB)、紅的對不到本批名字 → 這一批全部 unobserved 並記對應原因;一支紅、對得到本批名字 → 拿掉那支重跑一次,重跑 pass 照讀、
    拿掉的不算進觀測測試。判準來源:預期值表 S4 九列(〈用詞〉觀測結果)。假執行器照觀測式真的寫觀測檔(認 `"lumos.infect.R iN"` 字樣與 node_old)。
    翻紅釘:不只算本批編號 → 看不懂那條紅;觀測檔不見當成 unreached → 不見那條紅;一有失敗就整批 unobserved → 重跑那條紅;重跑不扣掉紅的 → 觀測測試那條紅。"""
    m = _load_lumos_inproc()
    its = [_cki_item(i, ("alphaCase", "bravoCase")) for i in (1, 2, 3)]
    got, fake, _c, same, _p, _s = _cki_prep(m, its, {"infect": {"alphaCase": {"1": "D", "2": "R"}}, "junk": ["X junk", "R i9", "D"]})
    check("S4 甲 D → infected、乙只有 R → same、丙沒有行 → unreached;看不懂的行與別批編號略過",
          [got.get(_ck_loc(i), ("?",))[0] for i in (1, 2, 3)] == ["infected", "same", "unreached"], str(got))
    check("S4 觀測測試是這一批的兩支、一次合併呼叫、樹還原成原文", got.get(_ck_loc(1), ("", "", []))[2] == ["alphaCase", "bravoCase"]
          and [k for k, *_r in fake.calls].count("test") == 1 and same, f"{got} {fake.calls}")
    got, *_r = _cki_prep(m, its, {})
    check("S4 那一批全都沒求值到、檔是空的 → 全部 unreached", [got.get(_ck_loc(i), ("?",))[0] for i in (1, 2, 3)] == ["unreached"] * 3, str(got))

    def rm(fk, _names, _k):
        p = Path(fk.wt) / "scratch" / "lumos-infect.txt"
        p.unlink()

    def big(fk, _names, _k):
        with open(Path(fk.wt) / "scratch" / "lumos-infect.txt", "a", encoding="utf-8") as fh:
            fh.write("R i1\n" * (9 * 1048576 // 5 + 10))
    for label, cfg, why in (("呼叫後觀測檔不見", {"infect": {"alphaCase": {"1": "R"}}, "on_test": rm}, "觀測檔不存在"),
                            ("觀測檔 9MB", {"infect": {"alphaCase": {"1": "R"}}, "on_test": big}, "觀測檔超過上限"),
                            ("有失敗、紅的對不到本批名字", {"infect": {"alphaCase": {"1": "R"}}, "fail_by_call": {1: ["zuluCase"]}}, "觀測那一次跑不乾淨"),
                            ("兩次都紅(重跑也紅)", {"infect": {"alphaCase": {"1": "R"}}, "fail_by_call": {1: ["alphaCase"], 2: ["bravoCase"]}}, "觀測那一次跑不乾淨")):
        got, fake, _c, same, *_r = _cki_prep(m, its, cfg)
        check(f"S4 {label} → 這一批全部 unobserved({why})、樹還原", all(got.get(_ck_loc(i)) == ("unobserved", why, []) for i in (1, 2, 3)) and same,
              f"{got} {fake.calls}")
    got, fake, *_r = _cki_prep(m, its, {"infect": {"alphaCase": {"1": "D"}, "bravoCase": {"2": "R"}}, "fail_by_call": {1: ["alphaCase"]}})
    tests = [x for k, x, _t in fake.calls if k == "test"]
    check("S4 一支紅、對得到本批名字 → 拿掉那支重跑一次(第二次只帶 bravo)", tests == [["alphaCase", "bravoCase"], ["bravoCase"]], str(fake.calls))
    check("S4 重跑 pass 照讀:甲 unreached(只有 alpha 會求值到它)、乙 same;拿掉的不算進觀測測試",
          got.get(_ck_loc(1)) == ("unreached", "", ["bravoCase"]) and got.get(_ck_loc(2)) == ("same", "", ["bravoCase"]), str(got))


def t_choice_infect_compile_drop():
    """[分得開 S5] 觀測式編不過:三個觀測式一起編紅、單獨確認只有一個也紅 → 只把那一個記 unobserved(觀測式編不過)、其餘重編照跑;錯誤報在觀測式以外的行
    (同一支檔第 1 行)、單獨確認找到兇手 → 只拿掉兇手;只在合批時紅(單獨都綠)→ 重編仍紅、整個平台組 unobserved;嫌疑超過 _CHOICE_COMPILE_SOLO_MAX → 整組。
    判準來源:預期值表 S5 三列(〈用詞〉觀測式編不過、寫檔編譯與還原)。翻紅釘:單獨確認綠的也拿掉 → 其餘照跑那條紅;不重編直接跑 → 合批才紅那條紅。"""
    m = _load_lumos_inproc()
    its = [_cki_item(i) for i in (1, 2, 3)]
    inf = {"infect": {"alphaCase": {"1": "R", "2": "R", "3": "D"}}}
    for label, cfg in (("單獨確認只有 2 也紅", {"bad": {"2"}}), ("錯誤報在觀測式以外的行、兇手是 2", {"bad_elsewhere": {"2"}})):
        got, fake, _c, same, *_r = _cki_prep(m, its, dict(inf, **cfg))
        comp = [x for k, x, _t in fake.calls if k == "compile"]
        check(f"S5 {label} → 2 記觀測式編不過、1 與 3 重編後照跑(same、infected)",
              got.get(_ck_loc(2)) == ("unobserved", "觀測式編不過", []) and got.get(_ck_loc(1), ("",))[0] == "same" and got.get(_ck_loc(3), ("",))[0] == "infected"
              and same, f"{got}\n{comp}")
        check(f"S5 {label} → 編譯序列:原樹、全部、逐個單獨、其餘一起", comp[0] == [] and comp[1] == ["1", "2", "3"] and comp[-1] == ["1", "3"]
              and all(len(x) == 1 for x in comp[2:-1]), str(comp))
    got, fake, _c, same, *_r = _cki_prep(m, its, dict(inf, batch_only={"1", "3"}))
    check("S5 只在合批時紅(單獨都綠)→ 重編仍編不過 → 整個平台組 unobserved(觀測式編不過)、沒有合併呼叫",
          all(got.get(_ck_loc(i)) == ("unobserved", "觀測式編不過", []) for i in (1, 2, 3)) and not [k for k, *_r in fake.calls if k == "test"] and same,
          f"{got} {fake.calls}")
    many = [_cki_item(i) for i in range(1, m._CHOICE_COMPILE_SOLO_MAX + 2)]
    got, fake, *_r = _cki_prep(m, many, {"batch_only": {"1"}})
    check("S5 嫌疑超過 _CHOICE_COMPILE_SOLO_MAX → 整組 unobserved(嫌疑太多;代碼審 r1 邊界 B3 改原因),不逐個單獨編", all(v == ("unobserved", "嫌疑太多", []) for v in got.values())
          and len(got) == len(many) and len([k for k, *_r in fake.calls if k == "compile"]) == 2, f"{got} {fake.calls}")


def t_choice_infect_window():
    """[分得開 S6] 觀測時窗:時窗 90 秒、冷編譯(原樹對照組)被時窗砍掉 → 全記時間不夠;假執行器每次合併呼叫 400 秒 → 第二次的上限只剩時窗餘額、被砍掉記時間不夠
    (不是跑不乾淨),花掉的秒數不超過 _CHOICE_INFECT_MAX_SECS 加寬限;7 個不同觀測測試集合 → 第 7 批記呼叫次數上限;第三批跑完時窗剩 40 秒 → 後面的批記時間不夠;
    剩下總時限 30 秒 → choice-kill 不觀測、可觀測的存活全記時間不夠(e2e)。判準來源:預期值表 S6 五列(〈用詞〉觀測時窗、歸因)。
    翻紅釘:上限不取時窗餘額 → 400 秒那條紅;被砍掉記成跑不乾淨 → 同條紅;呼叫次數不設上限 → 第 7 批紅;餘額不到 60 還開跑 → 40 秒那條紅。"""
    m = _load_lumos_inproc()
    its = [_cki_item(i, ("alphaCase",)) for i in (1, 2)]
    got, fake, _c, same, *_r = _cki_prep(m, its, {"compile_secs": 100}, window=90.0)
    check("S6 時窗 90 秒、冷編譯被時窗砍掉 → 全記時間不夠、上限是時窗餘額 90", all(got.get(_ck_loc(i)) == ("unobserved", "時間不夠", []) for i in (1, 2))
          and fake.calls[0][0] == "compile" and abs(fake.calls[0][2] - 90.0) < 1e-6 and same, f"{got} {fake.calls}")
    two = [_cki_item(1, ("alphaCase",)), _cki_item(2, ("bravoCase",))]
    got, fake, _c, same, _p, spent = _cki_prep(m, two, {"merge_secs": 400, "infect": {"alphaCase": {"1": "R"}}})
    tests = [(x, t) for k, x, t in fake.calls if k == "test"]
    check("S6 每次呼叫 400 秒:第一批照讀、第二次上限只剩時窗餘額 200", len(tests) == 2 and abs(tests[0][1] - 600) < 1e-6 and abs(tests[1][1] - 200) < 1e-6
          and got.get(_ck_loc(1), ("",))[0] == "same", f"{tests} {got}")
    check("S6 第二次被時窗上限砍掉 → 記時間不夠(不是跑不乾淨);花掉的秒數不超過上限加寬限", got.get(_ck_loc(2)) == ("unobserved", "時間不夠", [])
          and spent <= m._CHOICE_INFECT_MAX_SECS + m._CHOICE_INFECT_GRACE_SECS, f"{got} spent={spent}")
    names = ("alphaCase", "bravoCase", "charlieCase", "deltaCase", "echoCase", "foxtrotCase", "golfCase")
    seven = [_cki_item(i, (names[i - 1],)) for i in range(1, 8)]
    got, fake, *_r = _cki_prep(m, seven, {"infect": {n: {str(i): "R"} for i, n in enumerate(names, 1)}})
    check("S6 7 個不同觀測測試集合 → 6 次合併呼叫、第 7 批記呼叫次數上限", len([k for k, *_r in fake.calls if k == "test"]) == 6
          and got.get(_ck_loc(7)) == ("unobserved", "呼叫次數上限", []) and all(got.get(_ck_loc(i), ("",))[0] == "same" for i in range(1, 7)), f"{got}")
    got, fake, *_r = _cki_prep(m, seven[:5], {"merge_secs": 180, "infect": {n: {str(i): "R"} for i, n in enumerate(names, 1)}}, window=580.0)
    check("S6 第三批跑完時窗剩 40 秒 → 前三批照讀、後面兩批記時間不夠", [got.get(_ck_loc(i), ("",))[0] for i in (1, 2, 3)] == ["same"] * 3
          and all(got.get(_ck_loc(i)) == ("unobserved", "時間不夠", []) for i in (4, 5)) and len([k for k, *_r in fake.calls if k == "test"]) == 3, f"{got}")
    roots = []
    try:
        root, fake2 = _ckm_repo(1, {})
        roots += [root, fake2]
        r = _ck_run(root, fake2, "--max-seconds", "40", LUMOS_SKIP_CHOICE_INFECT="")
        ev = _ck_gov(root, kind="infect")
        run_ = (_ck_gov(root, kind="run") or [{}])[-1]
        check("S6 e2e 剩下總時限不到 60 秒 → 不觀測、存活記 unobserved(時間不夠)、run 記 infect on", len(ev) == 1 and ev[0].get("infect") == "unobserved"
              and ev[0].get("infect_why") == "時間不夠" and run_.get("infect") == "on" and isinstance(run_.get("infect_secs"), int),
              f"{ev} {run_.get('infect')}\n{r.stderr[-400:]}")
    finally:
        _ck_cleanup(*roots)


def t_choice_infect_instrument_check():
    """[分得開 S15] 合併呼叫前重讀目標檔:少了某個編號的觀測字樣 → 那個存活記 unobserved(觀測式沒套上)、不讀成 unreached;mstate["unsure"] 非空 → 那個平台組
    全記 unobserved(修改時間沒錯開);同一行兩個觀測式重疊 → 後一個記跟其他觀測重疊。判準來源:預期值表 S15 三列(〈用詞〉寫檔編譯與還原、觀測式編不過)。
    翻紅釘:不重讀檔確認 → 沒套上那條變 unreached 紅;不看 unsure → 修改時間那條紅。"""
    m = _load_lumos_inproc()
    its = [_cki_item(1, ("alphaCase",)), _cki_item(2, ("bravoCase",))]

    def drop_i2(fk, _names, k):
        if k == 1:
            p = Path(fk.wt) / _CHOICE_MAIN
            p.write_text(p.read_text(encoding="utf-8").replace('"lumos.infect.R i2"', '"lumos.infect.R iX"'), encoding="utf-8")
    got, fake, _c, same, *_r = _cki_prep(m, its, {"on_test": drop_i2, "infect": {"alphaCase": {"1": "R"}, "bravoCase": {"2": "R"}}})
    check("S15 第二批前目標檔少了 i2 的觀測字樣 → i2 記 unobserved(觀測式沒套上),不讀成 unreached;第一批照讀",
          got.get(_ck_loc(2)) == ("unobserved", "觀測式沒套上", []) and got.get(_ck_loc(1), ("",))[0] == "same"
          and len([k for k, *_r in fake.calls if k == "test"]) == 1 and same, f"{got} {fake.calls}")
    def unsure(fk, _names, k):
        if k == 1:
            fk.c.mstate["unsure"].add(str(Path(fk.wt) / "Other.kt"))
    got, fake, _c, same, *_r = _cki_prep(m, its, {"on_test": unsure, "infect": {"alphaCase": {"1": "R"}, "bravoCase": {"2": "R"}}})
    check("S15 第一批跑完時 mstate[\"unsure\"] 變成非空 → 下一批不跑、記 unobserved(修改時間沒錯開);第一批照讀",
          got.get(_ck_loc(2)) == ("unobserved", "修改時間沒錯開", []) and got.get(_ck_loc(1), ("",))[0] == "same"
          and len([k for k, *_r in fake.calls if k == "test"]) == 1, f"{got} {fake.calls}")
    c, tmp, _src = _cki_site(2)
    try:
        c.mstate["unsure"].add(str(tmp / "Other.kt"))
        clock = _CkiClock()
        got = {}
        prep = m._InfectPrep({("kotlin-junit", None): its}, lambda loc, _p, r, why, tests: got.__setitem__(loc, (r, why, tests)), clock.t + 600)
        prep.runner, prep.now = _CkiFake(str(tmp), clock, {}), (lambda: clock.t)
        prep.run(c)
        check("S15 mstate[\"unsure\"] 非空 → 那個平台組全記 unobserved(修改時間沒錯開)", all(got.get(_ck_loc(i)) == ("unobserved", "修改時間沒錯開", []) for i in (1, 2)),
              str(got))
    finally:
        _ck_cleanup(tmp)
    dup = dict(_cki_item(1, ("alphaCase",)), loc=_ck_loc(1) + "#b", id="i7")
    got, fake, _c, same, *_r = _cki_prep(m, [_cki_item(1, ("alphaCase",)), dup], {"infect": {"alphaCase": {"1": "R"}}}, n=2)
    check("S15 同一行兩個觀測式重疊 → 後一個記 unobserved(跟其他觀測重疊)、前一個照讀", got.get(_ck_loc(1) + "#b") == ("unobserved", "跟其他觀測重疊", [])
          and got.get(_ck_loc(1), ("",))[0] == "same" and same, str(got))


def _cki_p(order, cov=None, rows=None):
    """_ChoiceKillRun.plan_of 裡一行的形狀(觀測只讀 order、cov、rows)。"""
    return {"order": list(order), "cov": cov or {}, "rows": rows or {}, "done": True, "verdict": "survived"}


def t_choice_infect_tests_pick():
    """[分得開 S16] 觀測測試:覆蓋分類不明(unknown)、pass 是空集合 → 取 p["order"](不是空集合);三支守衛測試一支基準不綠(abort)→ 剩兩支;
    條款經過而且是抽查照跑全部(keep 比 pass 多)→ 只留經過的;沒開覆蓋 → order 全部。判準來源:預期值表 S16 兩列(〈用詞〉觀測測試)。
    翻紅釘:一律跟 pass 取交集 → 不明那條變空集合、紅;不拿掉 abort → 兩支那條紅。"""
    m = _load_lumos_inproc()
    q = "kotlin-junit"
    order = [(q, "alphaCase"), (q, "bravoCase"), (q, "charlieCase")]
    unk = _cki_p(order, {q: {"cls": "unknown", "why": "覆蓋接不起來", "keep": {"alphaCase", "bravoCase", "charlieCase"}, "pass": set()}})
    check("S16 覆蓋不明、pass 空 → 觀測測試是 p[\"order\"]", m._choice_infect_tests(unk) == order, str(m._choice_infect_tests(unk)))
    ab = _cki_p(order, rows={(q, "bravoCase"): {"verdict": "abort", "detail": "baseline 非綠"}, (q, "alphaCase"): {"verdict": "survived"}})
    check("S16 三支守衛測試一支基準不綠 → 剩兩支", m._choice_infect_tests(ab) == [(q, "alphaCase"), (q, "charlieCase")], str(m._choice_infect_tests(ab)))
    aud = _cki_p(order, {q: {"cls": "clause", "why": "", "keep": {"alphaCase", "bravoCase", "charlieCase"}, "pass": {"bravoCase"}}})
    check("S16 條款經過、抽查照跑全部(keep 比 pass 多)→ 只留經過的", m._choice_infect_tests(aud) == [(q, "bravoCase")], str(m._choice_infect_tests(aud)))
    cl = _cki_p([(q, "bravoCase")], {q: {"cls": "clause", "why": "", "keep": {"bravoCase"}, "pass": {"bravoCase"}}})
    check("S16 ★對照★ 條款經過、照覆蓋選過(keep 等於 pass)→ order", m._choice_infect_tests(cl) == [(q, "bravoCase")], "")
    check("S16 沒開覆蓋 → order 全部", m._choice_infect_tests(_cki_p(order)) == order, "")


def t_choice_infect_eligible():
    """[分得開 S3] 可不可觀測:ROR、錨點運算子、運算元是識別字或整數字面值、觀測測試非空、平台組推得出編譯與合併指令 → 可觀測;`f() > 1`、`flags[i] > 1`、`{` → 運算元不是
    單純的名字或數字;SBR、API → 這類壞法不觀測;C-33 → 不在可觀測的錨點;C-32 右邊是 return → 原版會非局部離開;觀測測試空 → 沒有測試經過;跨兩個平台組 → 跨平台組;
    推不出編譯指令 → 平台組不能合併或編譯;測試名撞名 → 測試名不能合併;合併指令超過長度上限 → 指令太長;全部存活都不可觀測(SBR)→ 不呼叫 guard kill(對照:沒有可觀測
    存活時 cmd_guard_kill 只叫一次)。壞法照真的 _choice_pick_iter 挑。判準來源:預期值表 S3 十二列(〈用詞〉可觀測的存活、觀測怎麼跑、觀測時點)。
    翻紅釘:拿掉任一道資格 → 那一列紅;運算元只看 _choice_atomic → `f()` 那列紅(去掉括號內容後是單純名字)。"""
    m, tables = _choice_tables_ip()
    q = "kotlin-junit"
    ok_plat = lambda _q: True   # noqa: E731
    p1 = _cki_p([(q, "alphaCase")], {q: {"cls": "clause", "why": "", "keep": {"alphaCase"}, "pass": {"alphaCase"}}})

    def x_of(body, node, mv, tpl, rid):
        mut = _cki_mut(m, tables, body, ((rid, node, mv),), tpl)
        return {"file": _CHOICE_MAIN, "line": 5, "fp": "f" * 16, "mutant": mut}, mut
    x, mut = x_of("        val ok = total > 100\n", "total > 100", {"A": "total", "B": "100"}, "$A >= $B", "C-1")
    check("S3 ROR、`total > 100`、條款經過、可合併平台 → 可觀測", mut is not None and m._choice_infect_elig(x, p1, "clause", ok_plat) == "", str(mut and mut.get("anchor")))
    for label, body, node, mv, tpl, rid, want in (
            ("ROR、`f() > 1`", "        val ok = f() > 1\n", "f() > 1", {"A": "f()", "B": "1"}, "$A >= $B", "C-1", "運算元不是單純的名字或數字"),
            ("ROR、`flags[i] > 1`", "        val ok = flags[i] > 1\n", "flags[i] > 1", {"A": "flags[i]", "B": "1"}, "$A >= $B", "C-1", "運算元不是單純的名字或數字"),
            ("ROR、`-1 < n`(負號字面值)", "        val ok = -1 < n\n", "-1 < n", {"A": "-1", "B": "n"}, "$A <= $B", "C-2", "運算元不是單純的名字或數字"),
            ("SBR 存活", "        go()\n", "go()", {}, "delete", "C-18", "這類壞法不觀測"),
            ("API 存活", "        val ys = xs.filter { it }\n", ".filter", {}, "filterNot", "C-19", "這類壞法不觀測"),
            ("C-33 存活", "        val k = a ?.b\n", "?.b", {}, "!!.", "C-33", "不在可觀測的錨點"),
            ("C-32、`x ?: return`", "        val k = x ?: return\n", "x ?: return", {"A": "x", "B": "return"}, "$A!!", "C-32", "原版會非局部離開"),
            ("C-32、`x ?: break`(代碼審 r1 測試合約 T4)", "        val k = x ?: break\n", "x ?: break", {"A": "x", "B": "break"}, "$A!!", "C-32", "原版會非局部離開"),
            ("C-32、`x ?: continue`", "        val k = x ?: continue\n", "x ?: continue", {"A": "x", "B": "continue"}, "$A!!", "C-32", "原版會非局部離開")):
        x, mut = x_of(body, node, mv, tpl, rid)
        got = m._choice_infect_elig(x, p1, "clause", ok_plat) if mut else "(挑不到壞法)"
        check(f"S3 {label} → unobserved,{want}", got == want, f"{got} {mut and (mut.get('template'), mut.get('category'), mut.get('anchor'))}")
    x, mut = x_of("        val k = x ?: d\n", "x ?: d", {"A": "x", "B": "d"}, "$A!!", "C-32")
    check("S3 ★對照★ C-32、`x ?: d` → 可觀測", mut is not None and m._choice_infect_elig(x, p1, "clause", ok_plat) == "", "")
    if mut is not None:   # 手造:節點位移在 old 裡、切出來對不上 node_old(代碼審 r1 測試合約 T4)
        bad = dict(mut, node_s=mut["node_s"] - 1, node_e=mut["node_e"] - 1)   # 還在 old 裡(不是跨行),只是錯一格
        check("S3 節點位移對不上身分 old 的那段 → 節點不是運算式", m._choice_infect_elig(dict(x, mutant=bad), p1, "clause", ok_plat) == "節點不是運算式", "")
    x, _mut = x_of("        val ok = total > 100\n", "total > 100", {"A": "total", "B": "100"}, "$A >= $B", "C-1")
    check("S3 觀測測試是空集合 → 沒有測試經過", m._choice_infect_elig(x, _cki_p([]), None, ok_plat) == "沒有測試經過", "")
    check("S3 覆蓋分類 none → 沒有測試經過", m._choice_infect_elig(x, p1, "none", ok_plat) == "沒有測試經過", "")
    two = _cki_p([(q, "alphaCase"), ("lib", "kiloCase")])
    check("S3 觀測測試跨兩個平台組 → 跨平台組", m._choice_infect_elig(x, two, None, ok_plat) == "跨平台組", "")
    check("S3 平台組推不出編譯指令 → 平台組不能合併或編譯", m._choice_infect_elig(x, p1, "clause", lambda _q: False) == "平台組不能合併或編譯", "")
    for label, run_cmd, ok in (("Gradle 單元測試任務", _CKM_CMD, True), ("非 Gradle", "{python} tests/run.py {method}", False)):
        plat = (lambda rc: (lambda _q: m._choice_compile_cmd(rc) is not None and m._choice_merge_shape(rc) is not None))(run_cmd)
        check(f"S3 平台組 run_cmd {label} → {'推得出' if ok else '推不出'}", (m._choice_infect_elig(x, p1, "clause", plat) == "") == ok, "")
    # 測試名撞名、合併指令太長:要現場(結果資料夾、名稱索引)才判得出,走 _InfectPrep
    it = _cki_item(1, ("alphaCase",))
    c, tmp, _src = _cki_site(1)
    try:
        c.pentry = dict(c.pentry, profile={"name_filter": "plain"})
        c.coll_cache[(str(tmp), "kotlin-junit")] = m._TitleIndex(["alphaCase", "my alphaCase"])
        clock, got = _CkiClock(), {}
        prep = m._InfectPrep({(q, None): [it]}, lambda loc, _p, r, why, tests: got.__setitem__(loc, (r, why, tests)), clock.t + 600)
        fake = _CkiFake(str(tmp), clock, {})
        prep.runner, prep.now = fake, (lambda: clock.t)
        prep.run(c)
        check("S3 兩支觀測測試同名(名稱篩選會連帶選中)→ unobserved,測試名不能合併、不跑合併呼叫", got.get(_ck_loc(1)) == ("unobserved", "測試名不能合併", [])
              and not [k for k, *_r in fake.calls if k == "test"], f"{got} {fake.calls}")
    finally:
        _ck_cleanup(tmp)
    long_names = tuple(f"n{i:05d}" + "x" * 30 for i in range(1100))
    got, fake, *_r = _cki_prep(m, [_cki_item(1, long_names)], {})
    check("S3 合併指令超過 32768 位元組 → unobserved,指令太長", got.get(_ck_loc(1)) == ("unobserved", "指令太長", []), str(got))
    # 全部存活都是 SBR → 不呼叫 guard kill(只有判殺掉那一次);對照:有可觀測的存活 → 兩次
    roots = []
    try:
        for label, body, hit, want_calls in (("全部存活都是 SBR", "        go()\n", ("C-18", "go()", {}), 1),
                                            ("★對照★ ROR 存活", "        val k1 = a1 === b1\n", ("C-7", "a1 === b1", {"A": "a1", "B": "b1"}), 2)):
            import json as _j
            src = _choice_wrap(body)
            clauses = "".join(f"- [S{i}] 當使用者給第 {i} 種輸入,系統 應 顯示第 {i} 種結果 [test:{t}]\n" for i, t in enumerate(_CKM_TESTS, 1))
            base = {f"{_KSP_V}/Projects/選擇_計劃.md": _CK_PLAN.format(status="doing", clauses=clauses), f"{_KSP_V}/Systems/選擇.md": _KSP_HOME.format(code=_CHOICE_MAIN),
                    "tests/run.py": _CK_RUNNER, "tests/beh.json": _j.dumps({}),
                    "app/src/test/java/x/VmTest.kt": _CK_KT_TEST.replace("@@EXTRA@@", "    @Test fun charlieCase() {}\n"), _CHOICE_MAIN: _choice_wrap("        stay()\n")}
            root = _sit_repo(base, {_CHOICE_MAIN: src}, config={"test_profile": "kotlin-junit", "test": {"run_cmd": _CKM_CMD}})
            fake = _choice_fake_sg({src: [_choice_hit(src, hit[0], hit[1], mv=hit[2])]})
            (Path(fake) / "gradlew").write_text(f"#!{sys.executable}\n" + _CKM_GRADLE, encoding="utf-8")
            (Path(fake) / "gradlew").chmod(0o755)
            roots += [root, fake]
            n = []

            def fn(mm):
                orig = mm.cmd_guard_kill

                def counted(*a, **k):
                    n.append(k.get("prep_only"))
                    return orig(*a, **k)
                mm.cmd_guard_kill = counted
                try:
                    return mm.cmd_choice_kill(mm.Env(Path(root) / _KSP_V), diff="main..HEAD")
                finally:
                    mm.cmd_guard_kill = orig
            rc, out, err = _ckm_inproc(root, fake, fn, LUMOS_SKIP_CHOICE_INFECT="")
            ev = _ck_gov(root, kind="infect")
            check(f"S3 {label} → cmd_guard_kill 叫 {want_calls} 次、每個存活記一筆 infect 事件", len(n) == want_calls and len(ev) == 1
                  and (want_calls == 2 or ev[0].get("infect_why") == "這類壞法不觀測"), f"rc={rc} {n} {ev}\n{err[-500:]}")
    finally:
        _ck_cleanup(*roots)


def t_choice_infect_off():
    """[分得開 S8] 先預設跑一次(觀測開)→ 存活記一筆 infect 事件(same)、run 記 infect on;再帶 --no-infect(或設 LUMOS_SKIP_CHOICE_INFECT=1)用 --only 重跑那一行
    → 那次不觀測(沒有套了觀測式的 Gradle 呼叫)、不寫 infect 事件、run 記 infect off;choice-points 照印第一次的觀測。判準來源:預期值表 S8(〈範圍〉2 開關只管那一次)。
    翻紅釘:--no-infect 沒接上 → 第二次多一筆事件紅;開關改成寫進設定(之後都不觀測)→ choice-points 那條紅。"""
    tmp = Path(tempfile.mkdtemp(prefix="gctl-cki-"))
    roots = []
    try:
        log = tmp / "run.log"
        root, fake = _ckm_repo(1, {"__infect__": {"alphaCase": {"1": "R"}}, "__infect_log__": True})
        roots += [root, fake]
        r = _ck_run(root, fake, runlog=log, LUMOS_SKIP_CHOICE_INFECT="")
        ev = _ck_gov(root, kind="infect")
        run_ = _ck_gov(root, kind="run")
        check("S8 前置:預設跑 → 一筆 infect 事件 same、run 記 infect on、有套了觀測式的合併呼叫", len(ev) == 1 and ev[0].get("infect") == "same"
              and run_[-1].get("infect") == "on" and any(x[1:2] == ["infect"] for x in _ck_log(log)), f"{ev} {run_[-1:]}\n{r.stderr[-500:]}")
        for label, args, env in (("--no-infect", ("--no-infect",), {"LUMOS_SKIP_CHOICE_INFECT": ""}), ("LUMOS_SKIP_CHOICE_INFECT=1", (), {})):
            log.unlink(missing_ok=True)
            r2 = _ck_run(root, fake, "--only", _ck_loc(1), *args, runlog=log, **env)
            ev2 = _ck_gov(root, kind="infect")
            run2 = _ck_gov(root, kind="run")
            check(f"S8 {label} 用 --only 重跑 → 不觀測、不寫 infect 事件、run 記 infect off", len(ev2) == 1 and run2[-1].get("infect") == "off"
                  and len(run2) >= 2 and not any(x[1:2] == ["infect"] for x in _ck_log(log))
                  and len([e for e in _ck_gov(root, kind="choice-kill")]) >= 2, f"{ev2} {run2[-1:]}\n{r2.stderr[-400:]}")
        cp, _rows = _ckc_points(root, fake)
        blk = _cki_block(cp.stdout, _ck_loc(1))
        check("S8 choice-points 照印第一次的觀測(same)", any(ln.startswith(_CKI_SAME) for ln in blk), "\n".join(blk) or cp.stdout[-500:])
    finally:
        _ck_cleanup(*roots, tmp)


def t_choice_infect_halt():
    """[分得開 S9] 判殺掉時中斷 → 沒有 infect 事件、rc 2、run 事件照寫(infect interrupted);觀測途中收到第一個訊號 → 當場收掉、這次一筆 infect 事件都不寫、rc 2、
    run 事件照寫 infect interrupted;總時限到、已有兩行判成存活 → 那兩行 unobserved(時間不夠);infect() 內丟例外 → 記觀測程式例外、run 事件與 rc 照常;
    choice-kill 開始後有新提交 → 全記 HEAD 已變;還原後內容對不上 → 那個平台組剩下的 unobserved(還原失敗)。判準來源:預期值表 S9 六列(〈用詞〉觀測時點、觀測怎麼跑、觀測式編不過)。
    翻紅釘:觀測途中訊號不收程序 → 等 60 秒、秒數那條紅;中斷照寫已讀到的 → 事件那條紅;例外往外丟 → rc 與 run 事件那條紅;不比 HEAD → HEAD 那條紅。"""
    import signal as _sig
    if not hasattr(_sig, "SIGHUP") or _os_mod.name == "nt":
        raise _SrcOnly("非 POSIX,這段沒驗到")
    tmp = Path(tempfile.mkdtemp(prefix="gctl-cki-"))
    roots = []
    one = "alphaCase,bravoCase,charlieCase"

    def go(beh, sig, *args):
        log, mark = tmp / "run.log", tmp / "mark"
        log.unlink(missing_ok=True)
        mark.unlink(missing_ok=True)
        root, fake = _ckm_repo(2, beh)
        roots.extend([root, fake])
        p = subprocess.Popen([sys.executable, GRAPHCTL, "--vault", str(Path(root) / _KSP_V), "choice-kill", "--diff", "main..HEAD", *args], cwd=root,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                             env=_ck_env(fake, log, floor="60", CK_MARK=str(mark), LUMOS_SKIP_CHOICE_INFECT=""), stdin=subprocess.DEVNULL, preexec_fn=_ppc_sigint_default)
        t0 = _ckm_time.time()
        while not mark.exists() and p.poll() is None and _ckm_time.time() - t0 < 120:
            _ckm_time.sleep(0.05)
        t1 = _ckm_time.time()
        p.send_signal(sig)
        _out, err = p.communicate(timeout=120)
        return root, p.returncode, _ckm_time.time() - t1, err
    try:
        root, rc, secs, err = go({"__mark__": {"names": one, "state": "1", "sleep": 60}}, _sig.SIGTERM)
        runs = _ck_gov(root, kind="run")
        check("S9 判殺掉時中斷 → 沒有 infect 事件、rc 2、run 事件照寫(infect interrupted)", rc == 2 and not _ck_gov(root, kind="infect")
              and len(runs) == 1 and runs[0].get("infect") == "interrupted", f"rc={rc} {runs}\n{err[-300:]}")
        root, rc, secs, err = go({"__mark__": {"names": one, "state": "1", "sleep": 60, "infect": True}}, _sig.SIGTERM)
        runs = _ck_gov(root, kind="run")
        # wall-ok 逾時 正常3 壞了60:沒當場收掉會等觀測那支睡完 60 秒
        check("S9 觀測途中第一個訊號 → 當場收掉(不等 60 秒)、沒有 infect 事件、rc 2", secs < 30 and rc == 2 and not _ck_gov(root, kind="infect")
              and len(_ck_gov(root, kind="choice-kill")) == 2, f"{secs:.1f}s rc={rc}\n{err[-400:]}")
        check("S9 觀測途中中斷 → run 事件照寫、infect interrupted、interrupted 為真", len(runs) == 1 and runs[0].get("infect") == "interrupted"
              and runs[0].get("interrupted") is True, str(runs))
    finally:
        _ck_cleanup(*roots)
        roots = []
    try:
        root, fake = _ckm_repo(3, {"__msleep__": {"3": 40}})
        roots += [root, fake]
        r = _ck_run(root, fake, "--max-seconds", "15", LUMOS_SKIP_CHOICE_INFECT="")
        ev = _ck_gov(root, kind="infect")
        check("S9 總時限到、已有兩行判成存活 → 那兩行 unobserved(時間不夠)、沒判完的那行不記", len(ev) == 2
              and all(e.get("infect") == "unobserved" and e.get("infect_why") == "時間不夠" for e in ev) and _ck_fp(3, 3) not in {e.get("fp") for e in ev}
              and "沒跑" in r.stdout + r.stderr, f"{ev}\n{r.stdout[-400:]}{r.stderr[-300:]}")
        root, fake = _ckm_repo(1, {})
        roots += [root, fake]

        def boom(mm):
            orig = mm._choice_infect_elig

            def bad(*a, **k):
                raise RuntimeError("模擬觀測程式出錯")
            mm._choice_infect_elig = bad
            try:
                return mm.cmd_choice_kill(mm.Env(Path(root) / _KSP_V), diff="main..HEAD")
            finally:
                mm._choice_infect_elig = orig
        rc, out, err = _ckm_inproc(root, fake, boom, LUMOS_SKIP_CHOICE_INFECT="")
        ev = _ck_gov(root, kind="infect")
        runs = _ck_gov(root, kind="run")
        check("S9 infect() 內丟例外 → 存活記 unobserved(觀測程式例外)、run 事件照寫 infect on、rc 照常(存活 1)", rc == 1 and len(ev) == 1
              and ev[0].get("infect_why") == "觀測程式例外" and len(runs) == 1 and runs[0].get("infect") == "on", f"rc={rc} {ev} {runs}\n{err[-400:]}")
        root, fake = _ckm_repo(1, {"__infect__": {"alphaCase": {"1": "R"}}})
        roots += [root, fake]

        def moved(mm):
            orig = mm.cmd_guard_kill

            def wrap(*a, **k):
                got = orig(*a, **k)
                if not k.get("prep_only"):   # 判殺掉那一次結束後:有人提交了
                    subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", "別人的提交"], cwd=root, capture_output=True)
                return got
            mm.cmd_guard_kill = wrap
            try:
                return mm.cmd_choice_kill(mm.Env(Path(root) / _KSP_V), diff="main..HEAD")
            finally:
                mm.cmd_guard_kill = orig
        rc, out, err = _ckm_inproc(root, fake, moved, LUMOS_SKIP_CHOICE_INFECT="")
        ev = _ck_gov(root, kind="infect")
        check("S9 choice-kill 開始後有新提交 → 全記 unobserved(HEAD 已變)", len(ev) == 1 and ev[0].get("infect_why") == "HEAD 已變", f"{ev}\n{err[-400:]}")
    finally:
        _ck_cleanup(*roots, tmp)
    m = _load_lumos_inproc()
    its = [_cki_item(1, ("alphaCase",)), _cki_item(2, ("bravoCase",))]
    orig = m._choice_file_text

    def liar(path):
        return (orig(path) or "") + "// 對不上"   # 還原之後比對內容永遠對不上(git checkout 與直接寫回原文都救不回)
    m._choice_file_text = liar
    try:
        got, fake, *_r = _cki_prep(m, its, {"bad": {"2"}, "infect": {"alphaCase": {"1": "R"}, "bravoCase": {"2": "R"}}})
    finally:
        m._choice_file_text = orig
    check("S9 還原後內容對不上(兩階段途中第一次還原)→ 停止這個平台組、剩下的全記 unobserved(還原失敗)、不跑合併呼叫",
          all(got.get(_ck_loc(i)) == ("unobserved", "還原失敗", []) for i in (1, 2)) and not [k for k, *_r in fake.calls if k == "test"], f"{got} {fake.calls}")


def t_choice_infect_attribution():
    """[分得開 S11] 存活甲只由 T1(alphaCase)守、存活乙只由 T2(bravoCase)守(逐測試覆蓋選過),而 T2 也會求值到甲、還讓甲兩版不同 → 觀測分兩批呼叫,
    甲的結果只看 T1 那一批(same,不是 infected)、乙看 T2 那一批。判準來源:預期值表 S11(〈用詞〉歸因)。
    翻紅釘:全部存活一次合併呼叫 → 甲被 T2 的 D 行染成 infected、紅;讀檔不限本批編號 → 同樣紅。"""
    tmp = Path(tempfile.mkdtemp(prefix="gctl-cki-"))
    roots = []
    try:
        log = tmp / "run.log"
        root, fake = _ckc_repo(2, {"__cov__": {"pass": {"alphaCase": [1], "bravoCase": [2]}},
                                   "__infect__": {"alphaCase": {"1": "R"}, "bravoCase": {"1": "D", "2": "R"}}, "__infect_log__": True})
        roots += [root, fake]
        r = _ckc_run(root, fake, runlog=log, LUMOS_SKIP_CHOICE_INFECT="")
        ev = {e.get("fp"): e for e in _ck_gov(root, kind="infect")}
        a, b = ev.get(_ck_fp(1, 2), {}), ev.get(_ck_fp(2, 2), {})
        calls = [x[0] for x in _ck_log(log) if x[1:2] == ["infect"]]
        check("S11 兩批呼叫:一次只帶 alphaCase、一次只帶 bravoCase", sorted(calls) == ["alphaCase", "bravoCase"], f"{_ck_log(log)}\n{r.stderr[-400:]}")
        check("S11 甲的結果只看 T1 那一批:same、觀測測試 [alphaCase]", a.get("infect") == "same" and a.get("infect_tests") == ["alphaCase"], str(ev))
        check("S11 乙看 T2 那一批:same、觀測測試 [bravoCase]", b.get("infect") == "same" and b.get("infect_tests") == ["bravoCase"], str(ev))
    finally:
        _ck_cleanup(*roots, tmp)


def t_choice_infect_guard_call():
    """[分得開 S14] 觀測那次 guard kill:殺傷力帳一個位元組都不變、標準輸出不出現「全部 killed」(結尾那句收起來)、infect_tests 帶觀測測試名;
    平台組的隔離樹建不起來 → 那組的存活 unobserved(平台組沒進準備)。判準來源:預期值表 S14 兩列(〈用詞〉觀測怎麼跑)。
    翻紅釘:source 沒帶 → 殺傷力帳多一行紅;不收標準輸出 → 全部 killed 那條紅;on_row 錯誤列與沒回報的不補 → 建不起來那條變沒有事件、紅。"""
    import contextlib
    import types
    roots = []
    try:
        root, fake = _ckm_repo(1, {"__infect__": {"alphaCase": {"1": "D"}}})
        roots += [root, fake]
        kl = Path(root) / "docs" / ".kill-log.jsonl"
        kl.write_text('{"ts": "t", "verdict": "killed", "note": "原本就有的一行"}\n', encoding="utf-8")
        subprocess.run(["git", "add", "-A"], cwd=root, capture_output=True)
        subprocess.run(["git", "commit", "-qm", "殺傷力帳"], cwd=root, capture_output=True)
        before = kl.read_bytes()
        r = _ck_run(root, fake, LUMOS_SKIP_CHOICE_INFECT="")
        ev = _ck_gov(root, kind="infect")
        check("S14 前置:觀測跑到(infected、觀測測試三支)", len(ev) == 1 and ev[0].get("infect") == "infected"
              and ev[0].get("infect_tests") == ["alphaCase", "bravoCase", "charlieCase"], f"{ev}\n{r.stderr[-400:]}")
        check("S14 殺傷力帳一個位元組都不變", kl.read_bytes() == before, kl.read_text(encoding="utf-8")[-300:])
        check("S14 標準輸出不出現「全部 killed」", "全部 killed" not in r.stdout, r.stdout[-400:])
        root, fake = _ckm_repo(1, {})
        roots += [root, fake]

        def nowt(mm):
            orig = mm._isolated_worktree
            n = [0]

            def fake_iw(*a, **k):
                n[0] += 1
                if n[0] == 1:
                    return orig(*a, **k)

                @contextlib.contextmanager
                def bad():
                    yield types.SimpleNamespace(path=str(Path(root) / "nowhere"), ok=False, err="模擬建不起來", scratch=None)
                return bad()
            mm._isolated_worktree = fake_iw
            try:
                return mm.cmd_choice_kill(mm.Env(Path(root) / _KSP_V), diff="main..HEAD")
            finally:
                mm._isolated_worktree = orig
        rc, out, err = _ckm_inproc(root, fake, nowt, LUMOS_SKIP_CHOICE_INFECT="")
        ev = _ck_gov(root, kind="infect")
        check("S14 平台組的隔離樹建不起來 → 那組的存活 unobserved(平台組沒進準備)", len(ev) == 1 and ev[0].get("infect") == "unobserved"
              and ev[0].get("infect_why") == "平台組沒進準備", f"rc={rc} {ev}\n{err[-400:]}")
    finally:
        _ck_cleanup(*roots)


# ── 選擇點存活分得開的輸入 代碼審 r1 的修補(governance/review-reports/code-選擇點存活分得開的輸入/r1-*.md)──
def t_choice_infect_layer_redo_no_l4():
    """[代碼審 r1 正確性 C1、通才 G1] 判讀材料不接第 4 層那句:已記第 4 層的行用 choice-layer --template --redo 再出材料,觀測那一行只寫事實,
    不含 _CHOICE_INFECT_L4 與 _CHOICE_INFECT_L4_NONE 任何一句(材料不含已記的層與處置提示)。判準來源:計劃〈範圍〉3(判讀材料的觀測行只寫事實)。
    翻紅釘:材料路徑照傳判讀狀態 → 「放行前」那句漏進材料而紅。"""
    m = _load_lumos_inproc()
    roots = []
    try:
        root, fake, _lid, _t, rec, _ans = _ckl_setup(3, {2: 4, 3: 4})
        roots += [root, fake]
        check("r1 C1 前置:第 2、3 行記成第 4 層", rec is not None and rec.returncode == 0, (rec.stdout + rec.stderr)[-300:] if rec else "")
        _cki_append(root, _ck_fp(2, 3), "same")
        _cki_append(root, _ck_fp(3, 3), "infected")
        t2 = _ckl_cmd(root, fake, "--template", "--diff", "main..HEAD", "--redo", _ck_loc(2), "--redo", _ck_loc(3))
        mat = t2.stdout
        check("r1 C1 前置:--redo 的兩行都進了材料、帶觀測行", t2.returncode == 0 and f"{_ck_loc(2)}" in mat and "觀測:這次跑的測試求值到了" in mat
              and "觀測:已讓兩版算出不同的值" in mat, f"rc={t2.returncode}\n{t2.stderr[-300:]}\n{mat[-800:]}")
        leak = [s for s in (*m._CHOICE_INFECT_L4.values(), m._CHOICE_INFECT_L4_NONE) if s in mat]
        check("r1 C1 材料不含第 4 層建議等價旁那幾句(處置提示)", not leak, str(leak))
    finally:
        _ck_cleanup(*roots)


def t_choice_infect_apply_out_of_time():
    """[代碼審 r1 資源 R1、通才 G2] 套觀測式那一步因時窗餘額不到 60 秒沒跑(apply_compile 回 None):原樹對照組耗時 550 秒、時窗 600 秒 → 兩個存活都記
    ("unobserved", "時間不夠", []),不落到「平台組沒進準備」;一起編紅、逐個單獨確認之後重編時餘額不夠 → 還沒定案的記時間不夠。判準來源:計劃 S6 條款
    (「某次編譯被時窗餘額砍掉應記時間不夠」)。翻紅釘:先看 ranges 空就回傳 → 沒有回報、紅。"""
    m = _load_lumos_inproc()
    its = [_cki_item(1), _cki_item(2)]
    got, fake, _c, same, *_r = _cki_prep(m, its, {"compile_secs": 550})
    check("r1 R1 冷編譯吃掉 550 秒 → 兩個存活都記 unobserved(時間不夠)", all(got.get(_ck_loc(i)) == ("unobserved", "時間不夠", []) for i in (1, 2)) and same,
          f"{got} {fake.calls}")
    got, fake, _c, same, *_r = _cki_prep(m, its, {"compile_secs": 140, "bad": {"2"}})
    check("r1 R1 單獨確認後重編時餘額不到 60 秒 → 2 記觀測式編不過、1 記時間不夠", got.get(_ck_loc(2)) == ("unobserved", "觀測式編不過", [])
          and got.get(_ck_loc(1)) == ("unobserved", "時間不夠", []) and same, f"{got} {fake.calls}")


def t_choice_infect_expr_contract():
    """[代碼審 r1 測試合約 T1] 觀測式的字串合約(本機沒有 Kotlin 編譯器,S10 是人工驗收;這支直接斷言 _choice_infect_expr 的輸出形狀):
    R 先寫、壞版(node_new)在原版(node_old)之前求值、兩版用 != 比、只有一版丟例外靠 !== 哨兵判、每個鍵 putIfAbsent 只寫一次、原版的例外原樣丟回、
    路徑字面值裡的 $ 跳脫成 \\$。判準來源:計劃〈用詞〉觀測式。翻紅釘:!= 換成 == → 比較那條紅;壞版與原版換順序 → 順序那條紅。"""
    m = _load_lumos_inproc()
    e = m._choice_infect_expr("i3", "/tmp/a$b/lumos-infect.txt", "x > 1", "x >= 1")
    r = e.find('__lumosW("lumos.infect.R i3", "R i3\\n")')
    nw, od = e.find("try { (x >= 1) }"), e.find("try { (x > 1) }")
    check("r1 T1 R 先寫、再算壞版、最後算原版", 0 <= r < nw < od, e)
    check("r1 T1 壞版例外收成哨兵、原版例外原樣丟回(先記 D 再 throw)", "catch (__lumosE: Throwable) { __lumosT }" in e
          and 'catch (__lumosE: Throwable) { if (__lumosM !== __lumosT) __lumosW("lumos.infect.D i3", "D i3\\n"); throw __lumosE }' in e, e)
    check("r1 T1 兩版用 != 比、只有壞版丟例外靠 === 哨兵判", 'if (__lumosM === __lumosT) __lumosW("lumos.infect.D i3", "D i3\\n") else if (__lumosO != __lumosM) '
          '__lumosW("lumos.infect.D i3", "D i3\\n"); __lumosO }' in e, e)
    check("r1 T1 每個鍵在同一個 JVM 只寫第一次(putIfAbsent 回 null 才寫檔)", 'if (java.lang.System.getProperties().putIfAbsent(k, "1") == null) java.io.File(' in e, e)
    check("r1 T1 路徑寫成 Kotlin 字串字面值、$ 跳脫", 'java.io.File("/tmp/a\\$b/lumos-infect.txt").appendText(s)' in e, e)
    check("r1 T1 整段包在 kotlin.run 裡、回傳原版的值", e.startswith("kotlin.run { val __lumosT = Any(); ") and e.endswith("__lumosO }"), e)


def t_choice_infect_unknown_tests_stale():
    """[代碼審 r1 正確性 C2] 守的測試雜湊帶不明標記(_CHOICE_TESTS_UNKNOWN):事件那份或現在算的任一方帶它 → 觀測當過期,不當事實(跟
    _choice_kill_pick「帶不明標記一律當成變了」同一個慣例)。翻紅釘:只比字串相等 → 兩邊都是 abcd? 時被當事實、紅。"""
    m = _load_lumos_inproc()
    u = m._CHOICE_TESTS_UNKNOWN
    for label, ev_t, cur in (("兩邊都帶", "abcd" + u, "abcd" + u), ("只有事件帶", "abcd" + u, "abcd"), ("只有現在算的帶", "abcd", "abcd" + u)):
        res, ln = m._choice_infect_line({"new_sha": "n", "tests_sha": ev_t, "infect": "same", "infect_why": "", "infect_tests": []}, "n", cur, "A.kt:3")
        check(f"r1 C2 tests_sha {label}不明標記 → 觀測過期", res is None and "觀測過期" in ln, f"{res} {ln}")
    res, ln = m._choice_infect_line({"new_sha": "n", "tests_sha": "abcd", "infect": "same", "infect_why": "", "infect_tests": []}, "n", "abcd", "A.kt:3")
    check("r1 C2 ★對照★ 都不帶、相同 → 當事實(same)", res == "same", ln)


def t_choice_infect_node_multiline():
    """[代碼審 r1 邊界 B2] 運算式跨行(`a &&` 換行接 `b`):身分 old 只含運算子那一行、節點位移超出 old → 記「節點跨行」(資格類),不誤標「節點不是運算式」;
    手造節點位移在 old 裡但對不上 node_old 的壞法 → 照記節點不是運算式。判準來源:計劃〈用詞〉unobserved 的原因(節點跨行)。"""
    m, tables = _choice_tables_ip()
    q = "kotlin-junit"
    p1 = _cki_p([(q, "alphaCase")], {q: {"cls": "clause", "why": "", "keep": {"alphaCase"}, "pass": {"alphaCase"}}})
    mut = _cki_mut(m, tables, "        val ok = a &&\n            b\n", (("C-9", "a &&\n            b", {"A": "a", "B": "b"}),), "$A || $B")
    x = {"file": _CHOICE_MAIN, "line": 5, "fp": "f" * 16, "mutant": mut}
    got = m._choice_infect_elig(x, p1, "clause", lambda _q: True) if mut else "(挑不到壞法)"
    check("r1 B2 運算式跨行 → 節點跨行", got == "節點跨行", f"{got} {mut and (mut.get('node_s'), mut.get('node_e'), mut['identity']['old'])}")
    check("r1 B2 節點跨行歸「資格」類", m._CHOICE_INFECT_WHY.get("節點跨行") == "資格", "")


def t_choice_infect_too_many_suspects():
    """[代碼審 r1 邊界 B3] 一起編紅、嫌疑超過 _CHOICE_COMPILE_SOLO_MAX → 整組記「嫌疑太多」(套不上類,算進 RETIRE-IF 的分母),不逐個單獨編。
    判準來源:計劃〈用詞〉unobserved 的原因(嫌疑太多)。翻紅釘:照記觀測式編不過 → 紅。"""
    m = _load_lumos_inproc()
    many = [_cki_item(i) for i in range(1, m._CHOICE_COMPILE_SOLO_MAX + 2)]
    got, fake, *_r = _cki_prep(m, many, {"batch_only": {"1"}})
    check("r1 B3 嫌疑超過上限 → 整組 unobserved(嫌疑太多)、只編原樹與全部兩次", len(got) == len(many) and all(v == ("unobserved", "嫌疑太多", []) for v in got.values())
          and len([k for k, *_r in fake.calls if k == "compile"]) == 2, f"{got} {fake.calls}")
    check("r2 G2 嫌疑太多歸「套不上」類(觀測式本身把編譯弄壞,要算進 RETIRE-IF 的分母)", m._CHOICE_INFECT_WHY.get("嫌疑太多") == "套不上", "")


def t_kotlin_str_lit_formfeed():
    """[代碼審 r1 邊界 B4] _kotlin_str_lit:換頁字元寫成 \\u000c(Kotlin 不認 \\f);引號、反斜線、換行照 JSON 跳脫,$ 跳脫成 \\$。翻紅釘:不換 \\f → 紅。"""
    m = _load_lumos_inproc()
    check("r1 B4 換頁字元 → \\u000c", m._kotlin_str_lit("a\fb") == '"a\\u000cb"', m._kotlin_str_lit("a\fb"))
    check("r1 B4 ★對照★ 反斜線接 f(C:\\foo)不被當成換頁", m._kotlin_str_lit("C:\\foo\\\fx") == '"C:\\\\foo\\\\\\u000cx"', m._kotlin_str_lit("C:\\foo\\\fx"))
    check("r1 B4 ★對照★ 引號、反斜線、換行、$", m._kotlin_str_lit('q"\\\n$x') == '"q\\"\\\\\\n\\$x"', m._kotlin_str_lit('q"\\\n$x'))


def t_choice_infect_crlf_apply():
    """[代碼審 r2 正確性 C1、邊界 B1] CRLF 的目標檔、身分走真實管線(_choice_pick_iter 對換行正規化成 \\n 的文字取壞法,同 _kt_sit_read_many;重複行讓 old 是多行、
    以 \\n 相接):觀測式套得上、合批編譯那一側(_KillCompile)也套得上,還原後檔案位元組等於原版。r1 曾手造帶 \\r 的 old、把讀寫改成保留原換行(newline=""),
    真實的多行 old 反而對不上——這支撤回後轉綠。判準來源:代碼審 r2 C1、B1(跟 _kill_merge_apply 同一種文字模式)。
    翻紅釘:讀目標檔保留原換行 → 多行 old 套不上、記成跟其他觀測重疊而紅。"""
    import bisect as _bi
    import types
    m, tables = _choice_tables_ip()
    body = "        val x = 1\n        if (a1 === b1) go()\n        val y = 2\n        if (a1 === b1) go()\n        val z = 3\n"
    src = _choice_wrap(body)
    rows = {r["id"]: r for r in tables["choice"]}
    hit = _choice_hit(src, "C-7", "a1 === b1", occ=1, mv={"A": "a1", "B": "b1"})
    bb = src.encode("utf-8")
    starts = m._choice_line_index(bb)
    hit["anchor"], hit["op"] = m._choice_anchor(bb, hit, rows["C-7"])
    mut = next(x for x in m._choice_pick_iter(_CHOICE_MAIN, src, bb, lambda o: _bi.bisect_right(starts, o), hit["line"], [hit], rows, tables["categories"], "0" * 16))
    ident = mut["identity"]
    check("r2 C1 前置:真實管線的身分 old 是多行、以 \\n 相接、不帶 \\r", "\n" in ident["old"] and "\r" not in ident["old"], repr(ident["old"]))
    c, tmp, _src = _cki_site(1)
    try:
        p = tmp / _CHOICE_MAIN
        p.write_bytes(src.replace("\n", "\r\n").encode("utf-8"))
        for a in (("add", "-A"), ("commit", "-qm", "crlf")):
            subprocess.run(["git", "-c", "core.autocrlf=false", *a], cwd=tmp, capture_output=True)
        before = p.read_bytes()
        it = {"loc": _ck_loc(4), "id": "i1", "file": _CHOICE_MAIN, "old": ident["old"], "node_s": mut["node_s"], "node_e": mut["node_e"],
              "node_old": mut["node_old"], "node_new": mut["node_new"], "tests": ["alphaCase"]}
        clock, got = _CkiClock(), {}
        prep = m._InfectPrep({("kotlin-junit", None): [it]}, lambda loc, _p, r, why, tests: got.__setitem__(loc, (r, why, tests)), clock.t + 600)
        fake = _CkiFake(str(tmp), clock, {"infect": {"alphaCase": {"1": "D"}}})
        fake.c = c
        prep.runner, prep.now = fake, (lambda: clock.t)
        prep.run(c)
        check("r2 C1 CRLF 檔、多行 old:觀測式套得上(infected),不記成重疊", got.get(_ck_loc(4), ("",))[0] == "infected", f"{got} {fake.calls}")
        check("r2 C1 觀測還原後檔案位元組等於原版", p.read_bytes() == before, "")
        sig = types.SimpleNamespace(cbudget=10000.0, csecs=0.0, remaining=lambda: 10000.0, interrupted=False)
        kc = m._KillCompile(sig, c)
        kc.runner = _CkiFake(str(tmp), clock, {})
        res, ranges, later = kc.apply_compile({"g": (str(p.resolve()), ident["old"], ident["new"], {})})
        check("r2 C1 合批編譯那一側在 CRLF 檔、多行 old 也套得上,還原後位元組不變", "g" in ranges and not later and res is not None and p.read_bytes() == before,
              f"{res} {ranges} {later}")
    finally:
        _ck_cleanup(tmp)


def t_choice_infect_control_red():
    """[代碼審 r2 規格符合 X2] 原樹對照組(沒套觀測式的那一次編譯)紅 → 這組全記 unobserved(平台組沒進準備),不套觀測式、不跑合併呼叫。
    判準來源:計劃〈用詞〉寫檔、編譯與還原(原樹對照組紅記平台組沒進準備)。翻紅釘:對照組紅照樣往下套 → 有第二次編譯而紅。"""
    m = _load_lumos_inproc()
    got, fake, _c, same, *_r = _cki_prep(m, [_cki_item(1), _cki_item(2)], {"base_red": True})
    check("r2 X2 原樹對照組紅 → 全記 unobserved(平台組沒進準備)、只編了原樹一次", all(got.get(_ck_loc(i)) == ("unobserved", "平台組沒進準備", []) for i in (1, 2))
          and [k for k, *_r in fake.calls] == ["compile"] and same, f"{got} {fake.calls}")


def t_choice_infect_target_fence():
    """[代碼審 r2 規格符合 X3] 觀測項的檔路徑被寫檔圍欄(_kill_target)擋下(逃出工作樹)→ 那一項記 unobserved(觀測式沒套上),其餘照跑。
    判準來源:計劃〈用詞〉寫檔、編譯與還原(寫檔圍欄擋下記觀測式沒套上)。翻紅釘:圍欄擋下的照套 → 逃出工作樹那項有結果而紅。"""
    m = _load_lumos_inproc()
    out = dict(_cki_item(2), file="../outside/Vm.kt")
    got, fake, _c, same, *_r = _cki_prep(m, [_cki_item(1), out], {"infect": {"alphaCase": {"1": "R"}}})
    check("r2 X3 圍欄擋下那項 → unobserved(觀測式沒套上);另一項照跑(same)", got.get(_ck_loc(2)) == ("unobserved", "觀測式沒套上", [])
          and got.get(_ck_loc(1), ("",))[0] == "same" and same, f"{got} {fake.calls}")
