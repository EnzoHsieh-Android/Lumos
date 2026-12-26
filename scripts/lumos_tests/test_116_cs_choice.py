# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_116_cs_choice:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── C# 選擇點回指第一段:測試到這裡為止 ──


# ── C# 選擇點回指第二段(文字改法:錨點、壞法樣板、字串、換行;計劃範圍 4 的接線與範圍 5,條款 S7、S9、S10、S18)──
def _cse_tables():
    """行程內載入 lumos 與真的 C# 選擇點表(真的型錄與規則包;讀表不需要語法樹工具)。"""
    m = _load_lumos_inproc()
    t, why, _miss = m._choice_lang_tables("csharp")
    assert t is not None, why
    return m, t


def _cse_apply(src, edits):
    b = src.encode("utf-8")
    for s, e, rep in sorted(edits, key=lambda x: (x[0], x[1]), reverse=True):
        b = b[:s] + rep + b[e:]
    return b.decode("utf-8")


def _cse_cands(m, tables, src, hits, ln, rel=_CS_MAIN, errors=()):
    """一行依挑法順序的全部候選 → [(列號, 樣板, 套上壞法後那一行, 套上壞法後整份)](走 _choice_file_points 與它交回的 more,同六個入口的挑法)。"""
    pts = [p for p in m._choice_file_points(rel, src, [ln], {"choice": list(hits), "arid": [], "error": list(errors)}, tables) if p["line"] == ln]
    if not pts:
        return []
    out, skip, mut = [], set(), pts[0]["mutant"]
    while mut is not None and mut["identity"] is not None and len(out) < 20:
        full = _cse_apply(src, mut["edits"])
        out.append((mut["row"], mut["template"], full.split("\n")[ln - 1].strip(), full))
        skip.add(mut["identity"]["new_sha"])
        mut = pts[0]["more"](skip=skip)
    return out


def _cse_status(m, tables, src, hits, ln, rel=_CS_MAIN, errors=()):
    """一行的狀態 → mutant、none、arid… 或 None(這一行沒有選擇點節點)。"""
    pts = [p for p in m._choice_file_points(rel, src, [ln], {"choice": list(hits), "arid": [], "error": list(errors)}, tables) if p["line"] == ln]
    return pts[0]["status"] if pts else None


def _cse_real_scan(m, src):
    """真的語法樹工具掃一份 C# 原文 → {"choice", "arid", "error"};沒裝回 None(照 _ktpack_sg 的慣例:CI 一定要有,本機沒有就印沒驗到)。"""
    if not _ktpack_sg():
        return None
    scan, _ver, bad = m._choice_scan(Path(_REPO_ROOT_FOR_CS), {"a.cs": src}, 120, lang="csharp")
    assert not bad, bad
    return scan["a.cs"]


_REPO_ROOT_FOR_CS = str(Path(__file__).resolve().parent.parent)


def _cse_real_lines(m, tables, src, want):
    """真掃一份原文,對 want 的每一行取候選 → {行號: [(列號, 樣板, 新的那一行)…]};沒裝語法樹工具回 None。"""
    scan = _cse_real_scan(m, src)
    if scan is None:
        return None
    out = {}
    for ln in want:
        out[ln] = [(r, t, new) for r, t, new, _f in _cse_cands(m, tables, src, scan["choice"], ln, errors=scan["error"])]
    return out


def t_cs_choice_edits():
    """[CSharp選擇點回指 S9] 對 C# 原始碼套壞法的文字改法:比較的第一個候選是邊界互換;空值合併換非空斷言(單一記號不包括號、不是單一記號才包);
    條件存取符原地換成 !.(隔了換行照樣換、索引形式與夾註解不產生候選);方法名與列舉成員名只換識別字;C# 換行不結束陳述所以照加括號;
    刪陳述其餘兩句不動;??= 先於 ?? 比對。判準來源:計劃預期值表 S9 十一列(輸入與預期照抄)。
    翻紅釘:方法名分支仍要求開頭是點 → First 那幾條紅;沒有條件存取符錨點 → !. 那幾條紅;?? 先於 ??= 比 → x ??= y 那條紅;非空斷言樣板只認 !! → a! 那幾條紅;
    C# 照 Kotlin 的換行免括號 → 兩行那條紅;排第一的對照表沒帶 → 五行比較那條紅。"""
    m, t = _cse_tables()
    H = _choice_hit
    body = "".join(f"        if (a{i} > b{i}) {{ }}\n" for i in range(1, 6))
    src = _cs_wrap(body)
    firsts = []
    for i in range(1, 6):
        c = _cse_cands(m, t, src, [H(src, "CS-1", f"a{i} > b{i}", mv={"A": f"a{i}", "B": f"b{i}"})], 6 + i)
        firsts.append((c[0][1], c[0][2]) if c else None)
    check("S9 `if (a > b) {`:五行各自的第一個候選都是 `if (a >= b) {`(邊界互換排第一;對照表來自語言表)",
          firsts == [("$A >= $B", f"if (a{i} >= b{i}) {{ }}") for i in range(1, 6)], str(firsts))
    src = _cs_wrap("        if (a > b) {\n            return true;\n        }\n")
    c = _cse_cands(m, t, src, [H(src, "CS-1", "a > b", mv={"A": "a", "B": "b"})], 7)
    check("S9 `if (a > b) {`:第一個候選 `if (a >= b) {`", bool(c) and c[0][2] == "if (a >= b) {", str(c)[:300])
    src = _cs_wrap("        x = a ?? b;\n")
    c = _cse_cands(m, t, src, [H(src, "CS-16", "a ?? b", mv={"A": "a", "B": "b"})], 7)
    check("S9 `x = a ?? b;`:恰好兩個候選 `x = a!;` 與 `x = b;`", sorted((x[1], x[2]) for x in c) == [("$A!", "x = a!;"), ("$B", "x = b;")], str(c)[:300])
    src = _cs_wrap("        x = F() ?? b;\n")
    c = _cse_cands(m, t, src, [H(src, "CS-16", "F() ?? b", mv={"A": "F()", "B": "b"})], 7)
    check("S9 `x = F() ?? b;` 換非空斷言:`x = F()!;`(呼叫算單一記號,不包括號)", [x[2] for x in c if x[1] == "$A!"] == ["x = F()!;"], str(c)[:300])
    src = _cs_wrap("        x = a + b ?? c;\n")
    c = _cse_cands(m, t, src, [H(src, "CS-16", "a + b ?? c", mv={"A": "a + b", "B": "c"})], 7)
    check("S9 `x = a + b ?? c;` 換非空斷言:`x = (a + b)!;`", [x[2] for x in c if x[1] == "$A!"] == ["x = (a + b)!;"], str(c)[:300])
    src = _cs_wrap("        var n = a?.M();\n")
    c = _cse_cands(m, t, src, [H(src, "CS-17", "a?.M", mv={"A": "a", "M": "M"})], 7)
    check("S9 `var n = a?.M();`:`var n = a!.M();`,其餘位元組不動(整份只差那兩個字元)",
          [(x[1], x[2]) for x in c] == [("!.", "var n = a!.M();")] and c[0][3] == src.replace("a?.M()", "a!.M()"), str(c)[:300])
    src = _cs_wrap("        var n = a\n            ?.M();\n")
    c = _cse_cands(m, t, src, [H(src, "CS-17", "a\n            ?.M", mv={"A": "a", "M": "M"})], 8)
    check("S9 兩行 `var n = a` 換行加縮排 `?.M();`:第二行變成 `!.M();`,其餘位元組不動",
          [x[2] for x in c] == ["!.M();"] and c[0][3] == src.replace("            ?.M();", "            !.M();"), str(c)[:300])
    src = _cs_wrap("        var n = a?[0];\n")
    c = _cse_cands(m, t, src, [H(src, "CS-17", "a?[0]", mv={"A": "a"})], 7)
    check("S9 `var n = a?[0];`:不產生「換成 !.」這一列的候選", c == [] and _cse_status(m, t, src, [H(src, "CS-17", "a?[0]", mv={"A": "a"})], 7) is None, str(c)[:300])
    src = _cs_wrap("        var n = a /* 註 */ ?.M();\n")
    c = _cse_cands(m, t, src, [H(src, "CS-17", "a /* 註 */ ?.M", mv={"A": "a", "M": "M"})], 7)
    check("S9 補:接收者與 ?. 之間夾註解 → 定位不到、不產生候選", c == [], str(c)[:300])
    src = _cs_wrap("        var n = a?.B?.C;\n")
    hs = [H(src, "CS-17", "a?.B?.C", mv={"A": "a?.B", "M": "C"}), H(src, "CS-17", "a?.B", mv={"A": "a", "M": "B"})]
    c = _cse_cands(m, t, src, hs, 7)
    check("S9 補:`a?.B?.C` 兩個條件存取各換各的(外層換第二個 ?.、內層換第一個)", sorted(x[2] for x in c) == ["var n = a!.B?.C;", "var n = a?.B!.C;"], str(c)[:300])
    src = _cs_wrap("        var v = xs.First();\n")
    c = _cse_cands(m, t, src, [H(src, "CS-19", "First")], 7)
    check("S9 `var v = xs.First();`:候選有 `var v = xs.FirstOrDefault();`(只換識別字,前後字元不動),另一個是 Single",
          sorted((x[1], x[2]) for x in c) == [("FirstOrDefault", "var v = xs.FirstOrDefault();"), ("Single", "var v = xs.Single();")]
          and all(x[3] == src.replace("First", x[1]) for x in c), str(c)[:300])
    src = _cs_wrap("        var w = xs?.First();\n")
    c = _cse_cands(m, t, src, [H(src, "CS-19", "First")], 7)
    check("S9 補:`xs?.First()` 的方法名照換(識別字本身,不含前面的 ?.)", ("FirstOrDefault", "var w = xs?.FirstOrDefault();") in [(x[1], x[2]) for x in c], str(c)[:300])
    src = _cs_wrap("        var e = s.Equals(t, StringComparison.Ordinal);\n")
    c = _cse_cands(m, t, src, [H(src, "CS-41", "Ordinal")], 7)
    check("S9 `s.Equals(t, StringComparison.Ordinal)`:`s.Equals(t, StringComparison.OrdinalIgnoreCase)`",
          [x[2] for x in c] == ["var e = s.Equals(t, StringComparison.OrdinalIgnoreCase);"], str(c)[:300])
    src = _cs_wrap("        var ok = a * b\n            is int;\n")
    c = _cse_cands(m, t, src, [H(src, "CS-12", "a * b", mv={"A": "a", "B": "b"})], 7)
    check("S9 兩行 `var ok = a * b` 換行 `is int;`,`*` 換成 `+`:第一行變成 `var ok = (a + b)`",
          [x[2] for x in c if x[1] == "$A + $B"] == ["var ok = (a + b)"], str(c)[:400])
    mk, kt = _choice_tables_ip()
    ksrc = _choice_wrap("        val ok = a * b\n            is Int\n")
    krow = next(r["id"] for r in kt["choice"] if r["category"] == "AOR" and "$A + $B" in r["candidates"] and "$A * $B" not in r["candidates"]
                and "$A / $B" in r["candidates"])
    kc = _cse_cands(mk, kt, ksrc, [H(ksrc, krow, "a * b", mv={"A": "a", "B": "b"})], 5, rel=_CHOICE_MAIN)
    check("S9 ★對照★ Kotlin 同樣兩行照舊不加括號(隔了換行就結束陳述;Kotlin 路徑不變)", [x[2] for x in kc if x[1] == "$A + $B"] == ["val ok = a + b"], str(kc)[:400])
    src = _cs_wrap("        { A(); B(); C(); }\n")
    c = _cse_cands(m, t, src, [H(src, "CS-15", "B();")], 7)
    check("S9 `{ A(); B(); C(); }` 刪 `B();`:`A();` 與 `C();` 原樣留著", [(x[1], x[2]) for x in c] == [("delete", "{ A();  C(); }")], str(c)[:300])
    src = _cs_wrap("        x ??= y;\n")
    c = _cse_cands(m, t, src, [H(src, "CS-18", "x ??= y", mv={"A": "x", "B": "y"})], 7)
    check("S9 補:`x ??= y;` 換成 `x = y;`(??= 先於 ?? 比對;先比 ?? 會變成 `x == y;`)", [(x[1], x[2]) for x in c] == [("$A = $B", "x = y;")], str(c)[:300])
    ksrc = _choice_wrap("        val v = xs.first()\n")
    krow = next(r["id"] for r in kt["choice"] if r["anchor"] == "方法名")
    check("S9 ★對照★ Kotlin 的方法名列命中不是從 . 或 ?. 開頭時照舊不產生候選(方法名分支只在 C# 放寬)",
          _cse_cands(mk, kt, ksrc, [H(ksrc, krow, "first")], 5, rel=_CHOICE_MAIN) == [], "")
    bb = b"x = a\n  ?.M;"
    hit = {"s": 4, "e": 12, "mv": {"A": (4, 5, "a")}}
    mod, why = m._kt_pack_check()
    check("S9 條件存取符的定位跟規則包自檢模組的定位函式同一個結果(兩邊各一份實作,這條守漂移)",
          mod is not None and m._choice_cond_access_at(bb, hit) == mod.choice_cond_access_at(bb, {"s": 4, "e": 12, "mv": {"A": (4, 5)}}) == 8
          and m._choice_cond_access_at(b"x = a?[0];", {"s": 4, "e": 9, "mv": {"A": (4, 5, "a")}}) is None
          and mod.choice_cond_access_at(b"x = a?[0];", {"s": 4, "e": 9, "mv": {"A": (4, 5)}}) is None, str(why))
    check("S9 補:條件存取符的定位——沒有 $A、或 ?. 落在命中範圍之外都定位不到",
          m._choice_cond_access_at(b"x = a?.M;", {"s": 4, "e": 8, "mv": {}}) is None
          and m._choice_cond_access_at(b"x = a?.M;", {"s": 4, "e": 5, "mv": {"A": (4, 5, "a")}}) is None
          and m._choice_cond_access_at(b"x = a?.M;", {"s": 4, "e": 8, "mv": {"A": (4, 5, "a")}}) == 5, "")
    src = _cs_wrap("        var v = xs.First();\n")
    check("S9 補:C# 方法名的列命中不是單一識別字(例:帶了前面的點)→ 不產生候選", _cse_cands(m, t, src, [H(src, "CS-19", ".First")], 7) == [], "")
    bb = b"x = a?.M;"
    check("S9 補:條件存取符那一列的樣板不是 !. → 產不出;C# 方法名的列沒有(拿掉呼叫)的編法、Kotlin 的照舊有",
          m._choice_anchor_edits(bb, {"s": 4, "e": 8, "mv": {"A": (4, 5, "a")}}, {"anchor": "條件存取符"}, (5, 7), "$A", "csharp") is None
          and m._choice_anchor_edits(bb, {"s": 4, "e": 8, "mv": {"A": (4, 5, "a")}}, {"anchor": "條件存取符"}, (5, 7), "!.", "csharp") == [(5, 7, b"!.")]
          and m._choice_anchor_edits(b"xs.First()", {"s": 3, "e": 8, "mv": {}}, {"anchor": "方法名"}, (3, 8), "drop_call", "csharp") is None
          and m._choice_anchor_edits(b"xs.first()", {"s": 2, "e": 8, "mv": {}}, {"anchor": "方法名"}, (3, 8), "drop_call", "kotlin") == [(2, 10, b"")], "")
    tl = lambda x: m._choice_top_level(x, "csharp").strip()
    check("S9 補:算頂層字時 C# 先把字串與字元字面值的內容換成空白(跳脫的引號、字元字面值裡的括號不讓配對錯位)、引號前的 $ @ 前綴不算頂層字",
          (tl('F("a\\"(") + G'), tl("'(' + G"), tl('$"a" + G'), tl('$@"a" + G')) == ("F + G", "+ G", "+ G", "+ G")
          and m._choice_atomic("F('\"')", "csharp") and not m._choice_atomic("a + b", "csharp"),
          str((tl('F("a\\"(") + G'), tl("'(' + G"), tl('$"a" + G'))))
    check("S9 ★對照★ Kotlin 算頂層字的做法不變(不剝、單引號不當引號、$ 照留)",
          m._choice_top_level("'(' + G") == m._choice_top_level("'(' + G", "kotlin") == "'" and m._choice_top_level('$"a" + G') == "$ + G", "")
    # 真的語法樹工具掃同一批輸入(命中形狀以實掃為準),預期值照表
    real_src = _cs_wrap("        if (a > b) {\n            x = a ?? b;\n            x = F() ?? b;\n            x = a + b ?? c;\n            var n = a?.M();\n"
                        "            var v = xs.First();\n            var e = s.Equals(t, StringComparison.Ordinal);\n            var ok = a * b\n                is int;\n"
                        "            { A(); B(); C(); }\n            var n2 = a\n                ?.M();\n            var n3 = a?[0];\n            x ??= y;\n        }\n")
    got = _cse_real_lines(m, t, real_src, range(7, 21))
    if got is None:
        raise _SrcOnly("沒裝 ast-grep,S9 真掃那一段沒驗到")

    def news(ln, tpl=None):
        return sorted(new for _r, tp, new in got[ln] if tpl is None or tp == tpl)
    check("S9 真掃:`if (a > b) {` 第一個候選 `if (a >= b) {`", got[7] and got[7][0][2] == "if (a >= b) {", str(got[7]))
    check("S9 真掃:`x = a ?? b;` 兩個候選", news(8) == ["x = a!;", "x = b;"], str(got[8]))
    check("S9 真掃:`x = F() ?? b;` → `x = F()!;`", news(9, "$A!") == ["x = F()!;"], str(got[9]))
    check("S9 真掃:`x = a + b ?? c;` → `x = (a + b)!;`", news(10, "$A!") == ["x = (a + b)!;"], str(got[10]))
    check("S9 真掃:`var n = a?.M();` → `var n = a!.M();`", news(11) == ["var n = a!.M();"], str(got[11]))
    check("S9 真掃:`var v = xs.First();` → `var v = xs.FirstOrDefault();`", "var v = xs.FirstOrDefault();" in news(12), str(got[12]))
    check("S9 真掃:StringComparison.Ordinal → OrdinalIgnoreCase", news(13) == ["var e = s.Equals(t, StringComparison.OrdinalIgnoreCase);"], str(got[13]))
    check("S9 真掃:兩行 `a * b` 換行 `is int;` → `var ok = (a + b)`", news(14, "$A + $B") == ["var ok = (a + b)"], str(got[14]))
    check("S9 真掃:`{ A(); B(); C(); }` 的三個刪陳述候選,刪 B 的那個其餘兩句不動",
          "{ A();  C(); }" in news(16) and len(got[16]) >= 1, str(got[16]))
    check("S9 真掃:兩行的條件存取,第二行變成 `!.M();`", news(18) == ["!.M();"] and got[17] == [], f"{got[17]} {got[18]}")
    check("S9 真掃:`var n3 = a?[0];` 沒有候選", got[19] == [], str(got[19]))
    check("S9 真掃:`x ??= y;` → `x = y;`", news(20) == ["x = y;"], str(got[20]))


def _cse_changed(m, lines):
    """把 lines 當成一支新增的 C# 檔(全部是增行),照取改動行那一步的做法(語言表的剝字串與不算改到的行首樣式)→ 算改到的行號集合。"""
    text = "\n".join(lines) + "\n"
    stripped = m._choice_strip("csharp", text).split("\n")
    hunk = ([(i, ln) for i, ln in enumerate(lines, 1)], [])
    return {ln for ln, _g in m._kt_sit_hits(hunk, stripped, m._CHOICE_ANY_RX, skip_line_re=m._CHOICE_LANGS["csharp"]["skip_line_re"])}


def t_cs_choice_changed_lines():
    """[CSharp選擇點回指 S10] C# 的字串與不算改到的行:運算元以 $"、@"、\"\"\"、$$\"\"\" 開頭時算術列不挑、字串鏈兩個 + 都不挑、字元字面值照挑;
    using 命名空間、global using、別名、namespace 行不算改到,using 陳述照算;註解、字串、內插洞裡的運算子不挑;逐字字串與字元字面值裡的引號之後
    同一行照挑;洞裡有引號的行錯位不過行;逐字字串跨行時字串裡的不挑。判準來源:計劃預期值表 S10 十八列(輸入與預期照抄)。
    翻紅釘:剝字串沿用 C 式 → 逐字字串與 '"' 那幾條紅;字串起始不去掉 $、@ → 內插與逐字的 + 那幾條紅;落在字串範圍的命中不丟 → 洞裡與註解那幾條紅;
    一般字串不在行尾收尾 → 洞裡有引號的下一行那條紅。"""
    m, t = _cse_tables()
    H = _choice_hit
    st = lambda s: m._choice_strip("csharp", s)

    def plus(line, node, a, b_, extra=()):
        src = _cs_wrap(f"        {line}\n")
        return _cse_status(m, t, src, [H(src, "CS-10", node, mv={"A": a, "B": b_}), *[H(src, *x[:2], mv=x[2]) for x in extra]], 7)
    check('S10 `var t = $"a{x}" + y;`:算術列不挑', plus('var t = $"a{x}" + y;', '$"a{x}" + y', '$"a{x}"', "y") == "none", "")
    check('S10 `var t = $"a{x}" + b + c;`:兩個 + 都不挑(字串鏈)',
          plus('var t = $"a{x}" + b + c;', '$"a{x}" + b + c', '$"a{x}" + b', "c", extra=[("CS-10", '$"a{x}" + b', {"A": '$"a{x}"', "B": "b"})]) == "none", "")
    check('S10 補:字串在鏈的中間 `var t = a + $"x{y}" + c;`:外層那個 +(兩邊直接看都不是字串)也不挑——字串鏈的頂層運算元同樣先去掉 $、@ 再看',
          plus('var t = a + $"x{y}" + c;', 'a + $"x{y}" + c', 'a + $"x{y}"', "c", extra=[("CS-10", 'a + $"x{y}"', {"A": "a", "B": '$"x{y}"'})]) == "none", "")
    check("S10 `var t = 'a' + y;`:算術列照挑", plus("var t = 'a' + y;", "'a' + y", "'a'", "y") == "mutant", "")
    check('S10 `var t = x + $$"""{{y}}""";`:算術列不挑', plus('var t = x + $$"""{{y}}""";', 'x + $$"""{{y}}"""', "x", '$$"""{{y}}"""') == "none", "")
    check('S10 `var t = @"a" + y;` 與 `var t = """a""" + y;`:算術列都不挑',
          plus('var t = @"a" + y;', '@"a" + y', '@"a"', "y") == "none" and plus('var t = """a""" + y;', '"""a""" + y', '"""a"""', "y") == "none", "")
    check('S10 補:`$@"a"`、`@$"a"`、一般字串 `"a"` 開頭的運算元也不挑',
          plus('var t = $@"a" + y;', '$@"a" + y', '$@"a"', "y") == "none" and plus('var t = @$"a" + y;', '@$"a" + y', '@$"a"', "y") == "none"
          and plus('var t = "a" + y;', '"a" + y', '"a"', "y") == "none", "")
    r11 = next(r for r in t["choice"] if r["id"] == "CS-11")
    check('S10 補:型別前提「運算元是字串」直接看運算元時也先去掉 $、@(減法列 `$"a" - y`、`@"a" - y`);Kotlin 那一列不去;字元字面值不算',
          m._choice_excluded(r11, {"mv": {"A": (0, 0, '$"a"'), "B": (0, 0, "y")}}, "csharp") and m._choice_excluded(r11, {"mv": {"A": (0, 0, "y"), "B": (0, 0, '@"a"')}}, "csharp")
          and not m._choice_excluded(r11, {"mv": {"A": (0, 0, '$"a"'), "B": (0, 0, "y")}}) and not m._choice_excluded(r11, {"mv": {"A": (0, 0, "'a'"), "B": (0, 0, "y")}}, "csharp"), "")
    lines = ["using System;", "using System.Linq;", "global using X;", "using A = B.C;", "namespace A.B;", "using static System.Math;",
             "using var s = Open();", "using (var s = Open())", "using Stream s = Open();", "var k = 1;"]
    ch = _cse_changed(m, lines)
    check("S10 改到的行 `using System;`、`using System.Linq;`、`global using X;`、`using A = B.C;`、`namespace A.B;`(另 using static):都不算改到",
          not ch & {1, 2, 3, 4, 5, 6}, str(sorted(ch)))
    check("S10 改到的行 `using var s = Open();`、`using (var s = Open())`、`using Stream s = Open();`:照算", {7, 8, 9, 10} <= ch, str(sorted(ch)))

    def cmp_status(body, ln=7, node="a > b", occ=0):
        src = _cs_wrap(body)
        return _cse_status(m, t, src, [H(src, "CS-1", node, occ=occ, mv={"A": node.split(" ")[0], "B": node.split(" ")[-1]})], ln)
    check('S10 `// a > b` 與 `var s = "a > b";`:不挑(落在註解與字串範圍的命中丟掉)',
          cmp_status("        // a > b\n") is None and cmp_status('        var s = "a > b";\n') is None and cmp_status("        /* a > b */ F();\n") is None, "")
    check('S10 `var t = $"{a > b}";`:洞裡的 > 不挑', cmp_status('        var t = $"{a > b}";\n') is None, "")
    line = r'var s = @"C:\dir\"; if (a > b) {'
    check(r'S10 `var s = @"C:\dir\"; if (a > b) {`:> 照挑(逐字字串裡反斜線不是跳脫;剝完後半行的程式碼原樣留著)',
          st(line).endswith("; if (a > b) {") and cmp_status(f"        {line} }}\n") == "mutant", repr(st(line)))
    line = "var n = (c == '\"' ? 1 : 0) + (a > b ? 1 : 0);"
    check("S10 `var n = (c == '\"' ? 1 : 0) + (a > b ? 1 : 0);`:> 照挑(字元字面值裡的引號不開字串)",
          st(line).endswith(" ? 1 : 0) + (a > b ? 1 : 0);") and cmp_status(f"        {line}\n") == "mutant", repr(st(line)))
    two = "var q = $\"{s.Replace('\"', ' ')}\";\nif (a > b) {"
    check("S10 改到兩行 `var q = $\"{s.Replace('\"', ' ')}\";` 與下一行 `if (a > b) {`:下一行的 > 照挑(一般字串與內插字串在行尾收尾,錯位不過行)",
          st(two).split("\n")[1] == "if (a > b) {"
          and cmp_status("        var q = $\"{s.Replace('\"', ' ')}\";\n        if (a > b) { }\n", ln=8) == "mutant", repr(st(two)))
    two = 'var s = @"a\nb > c";'
    check('S10 逐字字串從第一行 `var s = @"a` 開到第二行 `b > c";`:第二行的 > 不挑(逐字字串可以跨行)',
          ">" not in st(two) and len(st(two)) == len(two) and cmp_status('        var s = @"a\nb > c";\n', ln=8, node="b > c") is None, repr(st(two)))
    raw3 = 'var s = """\n  a > b "x" \n  """; if (a > b) { }'
    check('S10 補:原始字串(三個引號開頭、同數量收尾)可以跨行,裡面的運算子與落單的引號都不算;收尾後同一行的程式碼照留',
          st(raw3).count(">") == 1 and st(raw3).endswith("; if (a > b) { }") and len(st(raw3)) == len(raw3), repr(st(raw3)))
    check('S10 補:逐字字串裡的 "" 是跳脫(不收尾);$@ 與 @$ 的內插形式同樣可以跨行',
          st('var s = @"a "" > b"; x > y') == 'var s = @"' + " " * len('a "" > b') + '"; x > y' and ">" not in st('var s = $@"a\n{b > c}";') and ">" not in st('var s = @$"a\n{b > c}";'),
          repr(st('var s = @"a "" > b"; x > y')))
    check("S10 補:// 與 /* */ 註解剝掉、字串裡的 // 不算註解、剝完跟原文等長(位置一一對應)",
          st('var u = "http://x"; // a > b\nvar k = a /* > */ + b;')
          == 'var u = "' + " " * len("http://x") + '"; ' + " " * len("// a > b") + "\nvar k = a " + " " * len("/* > */") + " + b;", repr(st('var u = "http://x"; // a > b\nvar k = a /* > */ + b;')))
    check("S10 補:一般字串沒收尾時收在行尾(下一行不被吃掉);反斜線跳脫的引號不收尾",
          st('var s = "a > b\nif (c > d) {') == 'var s = "     \nif (c > d) {' and st(r'var s = "a\" > b"; c > d') == 'var s = "' + " " * len(r'a\" > b') + '"; c > d',
          repr(st('var s = "a > b\nif (c > d) {')))
    check('S10 補:原始字串收尾那一串多出來的引號算內容(最後三個才是收尾),收尾後同一行的程式碼照留',
          st('var s = """a""""; z') == 'var s = """  """; z', repr(st('var s = """a""""; z')))
    src = _cs_wrap("        /* 中中中中 */ var k = a > b; // 尾\n")
    check("S10 補:前面有非 ASCII 字時,字串與註解的範圍照位元組位移算(註解之間的 > 照挑,不被後面那段註解的範圍誤蓋)",
          _cse_status(m, t, src, [H(src, "CS-1", "a > b", mv={"A": "a", "B": "b"})], 7) == "mutant", "")
    ksrc0 = _choice_wrap('        val t = "${a > b}"\n')
    mk0, kt0 = _choice_tables_ip()
    check("S10 ★對照★ Kotlin 字串樣板洞裡的比較照舊會挑(落在字串範圍就丟只對 C# 生效)",
          _cse_status(mk0, kt0, ksrc0, [H(ksrc0, "C-1", "a > b", mv={"A": "a", "B": "b"})], 5, rel=_CHOICE_MAIN) == "mutant", "")
    check("S10 ★對照★ Kotlin 的剝法不變(同一段字,@ 開頭不當逐字字串)",
          m._choice_strip("kotlin", 'val s = "a > b" // c\n') == m._strip_c_comments('val s = "a > b" // c\n', blank_strings=True, keep_length=True, kotlin=True), "")
    ksrc = _choice_wrap('        val t = "a${x}" + y\n')
    mk, kt = _choice_tables_ip()
    krow = next(r["id"] for r in kt["choice"] if r["category"] == "AOR" and "$A - $B" in r["candidates"] and "$A + $B" not in r["candidates"])
    kpts = mk._choice_file_points(_CHOICE_MAIN, ksrc, [5], {"choice": [H(ksrc, krow, '"a${x}" + y', mv={"A": '"a${x}"', "B": "y"})], "arid": [], "error": []}, kt)
    check('S10 ★對照★ Kotlin 的字串運算元照舊不挑(字串起始的判法 Kotlin 不去掉 $、@)', len(kpts) == 1 and kpts[0]["status"] == "none", str(kpts)[:200])
    # 轉型運算元是前置一元式的整行不挑(規則包的語法錯誤規則命中、範圍內不產生選擇點)與上面幾列,用真的語法樹工具再掃一次
    body = ['var t1 = $"a{x}" + y;', 'var t2 = $"a{x}" + b + c;', "var t3 = 'a' + y;", 'var t4 = $"{a > b}";', r'var s5 = @"C:\dir\"; if (a > b) { }',
            "var n6 = (c == '\"' ? 1 : 0) + (a > b ? 1 : 0);", 'var t7 = x + $$"""{{y}}""";', "var q = $\"{s.Replace('\"', ' ')}\";", "if (a > b) { }",
            "var n8 = (int)-x + (a > b ? 1 : 0);", 'var s9 = @"a', 'b > c";', "// a > b", 'var sa = "a > b";', 'var tb = @"a" + y;', 'var tc = """a""" + y;']
    src = _cs_wrap("".join(f"        {x}\n" for x in body))
    got = _cse_real_lines(m, t, src, range(7, 7 + len(body)))
    if got is None:
        raise _SrcOnly("沒裝 ast-grep,S10 真掃那一段沒驗到")
    rows = {ln: sorted({r for r, _t, _n in got[ln]}) for ln in got}
    check("S10 真掃:內插字串加法、字串鏈、原始字串、逐字字串、三引號的 + 都沒有算術候選",
          all("CS-10" not in rows[ln] for ln in (7, 8, 13, 21, 22)), str({ln: rows[ln] for ln in (7, 8, 13, 21, 22)}))
    check("S10 真掃:`'a' + y` 有算術候選", rows[9] == ["CS-10"], str(rows[9]))
    check("S10 真掃:洞裡的 >、註解與字串裡的 >、跨行逐字字串第二行的 >:都沒有候選", rows[10] == rows[18] == rows[19] == rows[20] == [], str(rows))
    check(r'S10 真掃:`@"C:\dir\"` 之後與 `\'"\'` 之後同一行的 > 照挑', "CS-1" in rows[11] and "CS-1" in rows[12], f"{rows[11]} {rows[12]}")
    check("S10 真掃:洞裡有引號那一行的下一行 `if (a > b)` 照挑", rows[15] == ["CS-1"], f"{rows[14]} {rows[15]}")
    check("S10 真掃:`var n8 = (int)-x + (a > b ? 1 : 0);` 轉型運算元是前置一元式,整行不挑", rows[16] == [], str(rows[16]))


def _csn_gk(m, raw, ov, capture):
    """臨時 repo(prod.py 的內容是 raw 位元組、已提交)跑一次一般的破壞測試指令(cmd_guard_kill 帶臨時配方 ov)→ (判定清單, 原因清單)。
    capture 收兩樣:"mut"(壞版測試開跑時目標檔的位元組)、"rev"(還原之後目標檔的位元組)。"""
    import contextlib
    import io
    root, v = _mk_kill_env()
    try:
        (root / "prod.py").write_bytes(raw)
        _kr_git(root, "-c", "core.autocrlf=false", "add", "-A")
        _kr_git(root, "-c", "core.autocrlf=false", "commit", "-qm", "raw")
        o_run, o_rev = m._kill_run, m._kill_revert
        n = [0]

        def run(cmd, cwd, timeout, *a, **k):
            n[0] += 1
            if n[0] == 2:   # 第一次是基準、第二次是壞版
                capture["mut"] = (Path(cwd) / "prod.py").read_bytes()
            return o_run(cmd, cwd, timeout, *a, **k)

        def rev(wt, wt_real, target, mstate, *a, **k):
            got = o_rev(wt, wt_real, target, mstate, *a, **k)
            capture["rev"] = Path(target).read_bytes()
            return got
        m._kill_run, m._kill_revert = run, rev
        out = {}
        o_env = dict(_os_mod.environ)
        _os_mod.environ["LUMOS_KILL_TIMEOUT_FLOOR"] = "5"
        try:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                m.cmd_guard_kill(m.Env(v), "Systems/Limit", recipes_override=ov, result_out=out)
        finally:
            m._kill_run, m._kill_revert = o_run, o_rev
            _os_mod.environ.clear()
            _os_mod.environ.update(o_env)
        rows = out.get("rows") or []
        return [x.get("verdict") for x in rows], [str(x.get("detail")) for x in rows]
    finally:
        _ksp_sh.rmtree(root, ignore_errors=True)


def t_cs_choice_newlines():
    """[CSharp選擇點回指 S18] 寫檔保留原換行(共用寫檔,不分語言、不分選擇點或一般的破壞測試指令):整檔 CRLF 的檔套壞法後每行仍是 CRLF、只差被換掉的那一段,
    多行 old 照樣對得到,刪一句陳述後其餘各行仍是 CRLF,還原後逐位元組相同;壞法身分跟同內容 LF 檔相同;混用的檔照現況寫成全 LF、還原回原始位元組;
    LF 檔位元組跟改動前的寫法相同;逐支、合批編譯、合併快篩三條路都保留 CRLF。判準來源:計劃預期值表 S18 十列。
    翻紅釘:寫檔仍用文字模式 → CRLF 那幾條紅;混用也硬保留 → 混用那條紅;合併快篩或合批編譯沒走共用寫檔 → 各自那條紅;合批編譯的直接寫回仍寫文字 → 寫回原始位元組那條紅。"""
    import types
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-csn-"))
    try:
        p = tmp / "a.cs"
        crlf = b"int F(int a, int b) {\r\n    return a > b ? 1 : 0;\r\n}\r\n"
        p.write_bytes(crlf)
        text, raw = m._kill_src_read(str(p))
        check("S18 讀原檔:比對用的文字換行正規化成 LF、另留原始位元組", text == crlf.decode().replace("\r\n", "\n") and raw == crlf, repr(text))
        m._kill_src_write(str(p), text.replace("a > b", "a >= b"), raw)
        check("S18 原檔三行都是 CRLF,把第二行的 > 換成 >=:寫出的檔三行仍是 CRLF,只有第二行多一個字元",
              p.read_bytes() == crlf.replace(b"a > b", b"a >= b") and len(p.read_bytes()) == len(crlf) + 1, repr(p.read_bytes()))
        lf = crlf.replace(b"\r\n", b"\n")
        p.write_bytes(lf)
        text, raw = m._kill_src_read(str(p))
        m._kill_src_write(str(p), text.replace("a > b", "a >= b"), raw)
        check("S18 原檔是 LF:寫出的位元組跟改動前的寫法(整份文字照 UTF-8 寫回)相同", p.read_bytes() == text.replace("a > b", "a >= b").encode("utf-8"), repr(p.read_bytes()))
        mixed = b"int F(int a, int b) {\r\n    return a > b ? 1 : 0;\r\n}\n"
        p.write_bytes(mixed)
        text, raw = m._kill_src_read(str(p))
        m._kill_src_write(str(p), text.replace("a > b", "a >= b"), raw)
        check("S18 原檔混用(第 1、2 行 CRLF,第 3 行 LF),把第 2 行的 > 換成 >=:套上壞法後的檔全是 LF(跟改動前相同)",
              p.read_bytes() == b"int F(int a, int b) {\n    return a >= b ? 1 : 0;\n}\n", repr(p.read_bytes()))
        bom = b"\xef\xbb\xbf" + crlf
        p.write_bytes(bom)
        text, raw = m._kill_src_read(str(p))
        m._kill_src_write(str(p), text.replace("a > b", "a >= b"), raw)
        check("S18 補:開頭有位元組順序記號的 CRLF 檔,記號與 CRLF 都留著", p.read_bytes() == bom.replace(b"a > b", b"a >= b"), repr(p.read_bytes()[:20]))
        p.write_bytes(b"a\rb\r\nc")
        check("S18 補:讀原檔的正規化跟文字模式開檔相同(落單的 CR 也變成 LF)", m._kill_src_read(str(p))[0] == "a\nb\nc" == p.read_text(encoding="utf-8"), "")
        m._kill_src_write(str(p), "x\ny\n")
        check("S18 補:沒給原始位元組時照 LF 寫", p.read_bytes() == b"x\ny\n", repr(p.read_bytes()))
        check("S18 補:換行判法——整檔單一換行才保留(沒有換行、只有落單的 CR、CRLF 夾一個落單 CR 都照現況當 LF 寫)",
              [m._kill_src_nl(x) for x in (b"a\r\nb\r\n", b"a\nb\n", b"ab", b"a\r\nb\n", b"a\rb\r", b"a\r\nb\rc\r\n", b"a\r\nb")]
              == ["\r\n", "\n", "\n", "\n", "\n", "\n", "\r\n"], "")
    finally:
        _ck_cleanup(tmp)
    # 一般的破壞測試指令(guard kill):共用寫檔,不在選擇點的 C# 跑法那個開關後面
    base = "LIMIT = 5\n\ndef check(n):\n    return n <= LIMIT\n"
    ov = [{"invariant": "臨時", "test": "TestLimitFive", "file": "prod.py", "old": "LIMIT = 5", "new": "LIMIT = 99", "note": ""}]
    cap = {}
    v, d = _csn_gk(m, base.replace("\n", "\r\n").encode(), ov, cap)
    check("S18 一般的破壞測試指令,配方的目標檔整檔 CRLF:套上壞法後的檔每行仍是 CRLF(跟改動前的全 LF 不同,是修正)",
          v == ["killed"] and cap.get("mut") == base.replace("LIMIT = 5", "LIMIT = 99").replace("\n", "\r\n").encode(), f"{v} {d} {cap.get('mut')!r}")
    check("S18 同上:還原後跟原檔逐位元組相同", cap.get("rev") == base.replace("\n", "\r\n").encode(), repr(cap.get("rev")))
    cap = {}
    v, d = _csn_gk(m, base.encode(), ov, cap)
    check("S18 一般的破壞測試指令,配方的目標檔是 LF:寫出的位元組跟改動前相同", v == ["killed"] and cap.get("mut") == base.replace("LIMIT = 5", "LIMIT = 99").encode()
          and cap.get("rev") == base.encode(), f"{v} {d} {cap.get('mut')!r}")
    mixed = b"LIMIT = 5\r\n\r\ndef check(n):\n    return n <= LIMIT\n"
    cap = {}
    v, d = _csn_gk(m, mixed, ov, cap)
    check("S18 原檔混用 CRLF 與 LF:套上壞法後的檔全是 LF(跟改動前相同);還原後跟原檔逐位元組相同",
          v == ["killed"] and cap.get("mut") == base.replace("LIMIT = 5", "LIMIT = 99").encode() and cap.get("rev") == mixed, f"{v} {d} {cap.get('mut')!r} {cap.get('rev')!r}")
    dup = "LIMIT = 5\nX = 1\nY = 2\nX = 1\nZ = 3\n\ndef check(n):\n    return n <= LIMIT if X == 1 else False\n"
    ov2 = [{"invariant": "臨時", "test": "TestLimitFive", "file": "prod.py", "old": "Y = 2\nX = 1\nZ = 3", "new": "Y = 2\nX = 0\nZ = 3", "note": ""}]
    cap = {}
    v, d = _csn_gk(m, dup.replace("\n", "\r\n").encode(), ov2, cap)
    check("S18 原檔整檔 CRLF、同一行內容出現兩次(壞法的 old 帶前後行、是多行):old 命中恰好一次、不記漂移;寫出的檔每行仍是 CRLF",
          v == ["killed"] and cap.get("mut") == dup.replace("Y = 2\nX = 1\nZ = 3", "Y = 2\nX = 0\nZ = 3").replace("\n", "\r\n").encode(), f"{v} {d} {cap.get('mut')!r}")
    five = "LIMIT = 5\nX = [9]\nX.insert(0, LIMIT)\ndef check(n):\n    return n <= X[0]\n"
    ov3 = [{"invariant": "臨時", "test": "TestLimitFive", "file": "prod.py", "old": "X = [9]\nX.insert(0, LIMIT)", "new": "X = [9]", "note": ""}]
    cap = {}
    v, d = _csn_gk(m, five.replace("\n", "\r\n").encode(), ov3, cap)
    check("S18 原檔整檔 CRLF、五行,刪掉第三行的呼叫陳述(行數減少):寫出的檔其餘各行仍是 CRLF",
          v == ["killed"] and cap.get("mut") == b"LIMIT = 5\r\nX = [9]\r\ndef check(n):\r\n    return n <= X[0]\r\n", f"{v} {d} {cap.get('mut')!r}")
    # 壞法身分:同內容的 CRLF 檔與 LF 檔
    mm, t = _cse_tables()
    src = _cs_wrap("        var k = a > b;\n")
    ids = []
    for rawb in (src.encode(), src.replace("\n", "\r\n").encode(), b"\xef\xbb\xbf" + src.replace("\n", "\r\n").encode()):
        txt = mm._choice_decode("csharp", rawb)
        pts = mm._choice_file_points(_CS_MAIN, txt, [7], {"choice": [_choice_hit(txt, "CS-1", "a > b", mv={"A": "a", "B": "b"})], "arid": [], "error": []}, t)
        ids.append((pts[0]["mutant"]["identity"]["new_sha"], pts[0]["mutant"]["identity"]["old"]) if pts and pts[0]["mutant"] else None)
    check("S18 同內容的 CRLF 檔與 LF 檔(另一份帶位元組順序記號),同一個壞法:壞法身分相同、old 不帶 \\r",
          ids[0] is not None and ids[0] == ids[1] == ids[2] and "\r" not in ids[0][1], str(ids))
    # 合併快篩與合批編譯(Kotlin 平台)兩條路:整檔 CRLF 的 Kotlin 檔
    c, tmp, ksrc = _cki_site(2)
    try:
        p = tmp / _CHOICE_MAIN
        kraw = ksrc.replace("\n", "\r\n").encode("utf-8")
        p.write_bytes(kraw)
        for a in (("add", "-A"), ("commit", "-qm", "crlf")):
            subprocess.run(["git", "-c", "core.autocrlf=false", *a], cwd=tmp, capture_output=True, check=False)
        c.override, c.baselines = True, {}
        got = m._kill_merge_apply(c, {"file": _CHOICE_MAIN, "old": "a1 === b1", "new": "a1 !== b1"}, [], "ident")
        check("S18 整檔 CRLF 的 Kotlin 檔走合併快篩的套用:寫出的檔每行仍是 CRLF",
              got[1] is None and p.read_bytes() == kraw.replace(b"a1 === b1", b"a1 !== b1"), f"{got} {p.read_bytes()[:80]!r}")
        p.write_bytes(kraw)
        sig = types.SimpleNamespace(cbudget=10000.0, csecs=0.0, remaining=lambda: 10000.0, interrupted=False)
        kc = m._KillCompile(sig, c)
        seen = {}

        def compile_():
            seen["mut"] = p.read_bytes()
            return (0, "", False)
        kc.compile = compile_
        res, ranges, later = kc.apply_compile({"g": (str(p.resolve()), "a1 === b1", "a1 !== b1", {})})
        check("S18 整檔 CRLF 的 Kotlin 檔走合批編譯的套用:寫出的檔每行仍是 CRLF;還原後逐位元組相同",
              "g" in ranges and seen.get("mut") == kraw.replace(b"a1 === b1", b"a1 !== b1") and p.read_bytes() == kraw, f"{res} {ranges} {later} {seen.get('mut', b'')[:80]!r}")
        mixed_k = kraw.replace(b"\r\n", b"\n", 1)   # 第一行改成 LF:混用
        p.write_bytes(mixed_k)
        subprocess.run(["git", "-c", "core.autocrlf=false", "commit", "-qam", "mixed"], cwd=tmp, capture_output=True, check=False)
        o_rev = m._kill_revert
        m._kill_revert = lambda *a, **k: None   # git 還原失敗:走直接寫回原文那一處
        try:
            kc2 = m._KillCompile(sig, c)
            kc2.compile = lambda: (0, "", False)
            kc2.apply_compile({"g": (str(p.resolve()), "a1 === b1", "a1 !== b1", {})})
        finally:
            m._kill_revert = o_rev
        check("S18 合批編譯直接寫回原文的那一處(git 還原失敗時):寫回讀進來時留下的原始位元組,混用換行的檔還原後也逐位元組相同",
              p.read_bytes() == mixed_k, repr(p.read_bytes()[:80]))
    finally:
        _ck_cleanup(tmp)


def _css_pack_copy():
    """C# 型錄與規則包的複本(改壞用)→ (暫存根, 型錄路徑, 規則包目錄)。"""
    import shutil as _sh
    root = Path(_REPO_ROOT_FOR_CS)
    tmp = Path(tempfile.mkdtemp(prefix="gctl-css-"))
    _sh.copytree(root / "configs" / "ast-grep" / "csharp-choice", tmp / "csharp-choice")
    _sh.copy(root / "skills" / "csharp-idioms" / "checks-catalog.md", tmp / "cat.md")
    return tmp, tmp / "cat.md", tmp / "csharp-choice"


def t_cs_choice_catalog_selfcheck():
    """[CSharp選擇點回指 S7] 用真的語法樹工具掃 C# 規則包的樣本:每個標記命中的位置命中標的列號、標記不中的不中;型錄每一列有同列號的規則、規則包沒有多出的列號;
    檔頭列數等於表裡列數;比較列在「排第一」對照表有項目;需要運算元的列每個命中帶回運算元(改寫成節點種類加正則後自檢回報);剖錯的形狀命中語法錯誤規則、
    位元或那一句不命中;條件存取那一列定位得到 ?.(夾註解的樣本自檢回報);規則包樣本的排除認得 .cs。判準來源:計劃預期值表 S7 十四列。
    翻紅釘:自檢不核列號對應 → CS-9999/CS-9998 那兩條紅;不核檔頭 → 列數那條紅;對照表不要求 → CS-1 那條紅;strict 的運算元與定位兩項拿掉 → 各自那條紅;
    引擎不丟語法錯誤範圍內的命中 → 範圍內不產生選擇點那幾條紅。"""
    m, t = _cse_tables()
    row = m._CHOICE_LANGS["csharp"]
    check("S7 語言表 csharp 列的列號前綴:選擇點 CS-、乾節點 CA-", (row["row_prefix"], row["arid_prefix"]) == ("CS-", "CA-"), "")
    rx = m._RULEPACK_SAMPLE_RE
    check("S7 規則包樣本的排除:C# 規則包 samples 的 .cs 與 Kotlin 規則包 samples 的 .kt、.kts 被排除;同資料夾的 .py 照掃",
          bool(rx.match("configs/ast-grep/csharp-choice/samples/choice.cs")) and bool(rx.match("configs/ast-grep/kotlin-choice/samples/choice.kt"))
          and bool(rx.match("configs/ast-grep/kotlin-android/samples/x.kts")) and not rx.match("configs/ast-grep/csharp-choice/samples/evil.py"), "")
    mod, why = m._kt_pack_check()
    assert mod is not None, why
    kw = {"choice_prefix": "CS-", "arid_prefix": "CA-", "sample_ext": ".cs", "first_cand": dict(row["first_cand"])}
    root = Path(_REPO_ROOT_FOR_CS)
    cat, pack = root / row["catalog_rel"], root / Path(row["pack_cfg"]).parent
    tables, probs = mod.choice_pack_problems(None, cat, pack, **kw)
    check("S7 靜態那一半(不用語法樹工具):C# 型錄的每一列有同列號的規則、規則包沒有多出的列號、檔頭列數等於表裡列數、比較列在對照表有項目 → 0 個問題",
          probs == [] and len(tables["choice"]) == len(t["choice"]) > 0, str(probs)[:400])
    tmp, c2, p2 = _css_pack_copy()
    try:
        txt = c2.read_text(encoding="utf-8")
        r47 = next(ln for ln in txt.split("\n") if ln.startswith("| CS-47 |"))
        c2.write_text(txt.replace(r47, r47 + "\n" + r47.replace("| CS-47 |", "| CS-9999 |")), encoding="utf-8")
        _t, pr = mod.choice_pack_problems(None, c2, p2, **kw)
        check("S7 C# 型錄多一列 CS-9999(遠大於現有列號,不會撞到真的列)、規則包沒有這個列號:回報問題", any("CS-9999" in f"{a} {b}" for a, b in pr), str(pr)[:300])
        c2.write_text(txt, encoding="utf-8")
        api = p2 / "rules-choice" / "uoi.yml"
        more = _re_mod.sub(r"(?m)^id: CS-9$", "id: CS-9998", api.read_text(encoding="utf-8"))
        assert "id: CS-9998" in more
        api.write_text(api.read_text(encoding="utf-8").rstrip("\n") + "\n---\n" + more, encoding="utf-8")
        _t, pr = mod.choice_pack_problems(None, c2, p2, **kw)
        check("S7 規則包多一條 CS-9998(遠大於現有列號)、型錄沒有:回報問題", any("CS-9998" in f"{a} {b}" for a, b in pr), str(pr)[:300])
    finally:
        _ck_cleanup(tmp)
    tmp, c2, p2 = _css_pack_copy()
    try:
        txt = c2.read_text(encoding="utf-8")
        n = len(t["choice"])
        assert f"選擇點表:{n} 列" in txt, txt[:300]
        c2.write_text(txt.replace(f"選擇點表:{n} 列", "選擇點表:5 列", 1), encoding="utf-8")
        _t, pr = mod.choice_pack_problems(None, c2, p2, **kw)
        check("S7 型錄檔頭寫的列數(5)跟表裡實際列數不同:回報問題", any(a == "<catalog>" and "5" in b for a, b in pr), str(pr)[:300])
        c2.write_text(txt, encoding="utf-8")
        fc = {k: v for k, v in row["first_cand"].items() if k != "CS-1"}
        _t, pr = mod.choice_pack_problems(None, c2, p2, **{**kw, "first_cand": fc})
        check("S7 C# 型錄的比較列 CS-1 在「排第一」對照表裡沒有項目:讀表回報問題", any("CS-1 " in b and "沒有項目" in b for _a, b in pr), str(pr)[:300])
    finally:
        _ck_cleanup(tmp)
    sg = _ktpack_sg()
    if not sg:
        raise _SrcOnly("沒裝 ast-grep,S7 真掃樣本那一半沒驗到")
    tables, probs = mod.choice_pack_problems(sg, cat, pack, **kw)
    check("S7 真的語法樹工具掃真的 C# 規則包樣本:每個標記命中的位置命中標的列號、標記不中的不中、需要運算元的列都帶回運算元、條件存取那一列都定位得到 ?. → 0 個問題",
          probs == [], str(probs)[:600])
    tmp, c2, p2 = _css_pack_copy()
    try:
        ror = p2 / "rules-choice" / "ror.yml"
        docs = ror.read_text(encoding="utf-8").split("\n---\n")
        i = next(k for k, d in enumerate(docs) if _re_mod.search(r"(?m)^id: CS-1$", d))
        docs[i] = ("id: CS-1\nlanguage: csharp\nseverity: hint\nmessage: 比較 >\nrule:\n  kind: binary_expression\n  has: {field: operator, regex: '^>$'}\n")
        ror.write_text("\n---\n".join(docs), encoding="utf-8")
        _t, pr = mod.choice_pack_problems(sg, c2, p2, **kw)
        check("S7 把比較列的規則改寫成節點種類加正則(不帶 $A、$B):自檢回報問題(命中沒有帶回運算元)",
              any(a == "CS-1" and "沒有帶回" in b and "$A" in b for a, b in pr), str(pr)[:400])
    finally:
        _ck_cleanup(tmp)
    tmp, c2, p2 = _css_pack_copy()
    try:
        hit_ln = None
        for f in sorted((p2 / "samples").glob("*.cs")):
            lines = f.read_text(encoding="utf-8").split("\n")
            for k, ln in enumerate(lines):
                if _re_mod.search(r"//\s*HIT\b.*\bCS-17\b", ln) and _re_mod.search(r"\w\?\.\w", ln):
                    lines[k] = _re_mod.sub(r"(\w)\?\.(\w)", r"\1 /* 註 */ ?.\2", ln, count=1)
                    hit_ln = (f.name, k + 1)
                    break
            if hit_ln:
                f.write_text("\n".join(lines), encoding="utf-8")
                break
        assert hit_ln, "樣本裡找不到標 HIT CS-17 的 a?.M 形狀"
        _t, pr = mod.choice_pack_problems(sg, c2, p2, **kw)
        check("S7 條件存取那一列的樣本改成接收者與 ?. 中間夾註解:自檢回報問題(定位不到 ?.)",
              any(a == "CS-17" and "找不到 ?." in b for a, b in pr), f"{hit_ln} {str(pr)[:400]}")
    finally:
        _ck_cleanup(tmp)
    # 引擎那一側:真掃預期值表的樣本句,看 lumos 讀到的命中與挑到的選擇點
    body = ["var r1 = G(a < b > (c));", "var r2 = new List<int>();", "Func<int, bool> f = x => x > 0;", "var r4 = s!;", "var r5 = F(a < b, b > c);",
            "var r6 = (a) - b;", "var r7 = F(a < b, c > d);", "var r8 = (a) + b;", "var r9 = (a) * b;", "var ra = (a) & b;", "var rb = (a) | b;",
            "var rc = xs.Min();"]
    src = ("namespace App;\n\npublic class Vm\n{\n    public int Min { get; set; }\n    public void Load()\n    {\n" + "".join(f"        {x}\n" for x in body) + "    }\n}\n")
    scan = _cse_real_scan(m, src)
    bsrc = src.encode("utf-8")
    by = {}
    for h in scan["choice"]:
        by.setdefault(h["line"], []).append((h["rule"], bsrc[h["s"]:h["e"]].decode("utf-8")))
    err_lines = sorted({bsrc.count(b"\n", 0, s) + 1 for s, _e in scan["error"]})
    got = {ln: [r for r, _t, _n, _f in _cse_cands(m, t, src, scan["choice"], ln, errors=scan["error"])] for ln in range(5, 20)}
    check("S7 樣本 `G(a < b > (c))`、`new List<int>()`、`x => x > 0` 的 =>、`s!`:泛型與 => 與 s! 不中;`x > 0` 中比較那一列",
          by.get(8) is None and by.get(9) is None and by.get(11) is None and by.get(10) == [("CS-1", "x > 0")] and set(got[10]) == {"CS-1"}, f"{by} {got[10]}")
    check("S7 樣本 `F(a < b, b > c)`、`(a) - b`、`F(a < b, c > d)`、`(a) + b`、`(a) * b`、`(a) & b`:都命中語法錯誤規則;範圍內不產生選擇點",
          err_lines == [12, 13, 14, 15, 16, 17] and all(got[ln] == [] for ln in range(12, 18)), f"{err_lines} {got}")
    check("S7 樣本位元或那一句 `(a) | b`:不命中語法錯誤規則(被正常剖成二元運算)", 18 not in err_lines, str(err_lines))
    check("S7 樣本 `public int Min { get; set; }` 與 `xs.Min()`:前者不中;後者中 Min 那一列(候選是 Max)",
          by.get(5) is None and by.get(19) == [("CS-29", "Min")] and got[19] == ["CS-29"], f"{by.get(5)} {by.get(19)} {got[19]}")


# ── C# 型錄第二批:業務寫法選擇點(Projects/CSharp型錄與業務選擇點_計劃 範圍 1–4、6、7;條款 S1–S10、S12、S13)──
# 判準來源:計劃〈驗收條款〉與〈預期值表〉各列(輸入照抄、預期照抄);S9 的套完文字與 new_sha 照卷證 evidence/w44-out/b-<探針>-picks.jsonl。
_CSB_NEW = ("CS-48", "CS-50", "CS-51", "CS-52", "CS-53", "CS-54", "CS-55", "CS-56", "CS-58", "CS-59", "CS-60", "CS-61", "CS-62", "CS-63",
            "CS-64", "CS-65", "CS-67", "CS-68", "CS-72", "CS-73", "CS-74", "CS-75")
_CSB_GAPS = ("CS-49", "CS-57", "CS-66", "CS-69", "CS-70", "CS-71")
_CSB_MIGRATE = ("CS-49", "CS-66", "CS-69", "CS-70", "CS-71")
_CSB_ANCHORS7 = ("運算子", "陳述起始", "方法名", "條件存取符", "整個呼叫", "運算元起始", "引數")
# S5 釘值:實作第一步(2026-12-06,前半提交 cdd0f361d 的型錄與規則包)算的第一批 47 列整行 sha256 前 16 字,與 47 條規則段
# (依 `id:` 切段、整行註解不算、段尾空白與 `---` 去掉)的 (規則檔, sha256 前 16 字)。照 RETIRE-IF 改寫 CS-15、CS-43、CS-44 時同一個提交重釘。
_CSB_S5_ROWS = {
    'CS-1': '2b9042dd4f0072b0', 'CS-2': '9fbbc72b34da1d4c', 'CS-3': '4b2d12fc0d5b4ecc', 'CS-4': '8c75cadb092d5105', 'CS-5': '9a45bd3cfde2bc8a',
    'CS-6': '78d1306d825d48ff', 'CS-7': 'c1da8da3edfc2498', 'CS-8': '2caeb22db21a2b6b', 'CS-9': 'c1ff7c1ab9e3a43c', 'CS-10': '6d37cc8361ff98cc',
    'CS-11': 'e1deb206cca63427', 'CS-12': '419a1a2603b383e7', 'CS-13': '3a908a132f7a05c9', 'CS-14': 'aae19d680a91ed6e', 'CS-15': 'd47c3fe1d9b09225',
    'CS-16': '02f59f34f4b65eb7', 'CS-17': '538910d42e5b3ebc', 'CS-18': 'aba0a9ccfc68f070', 'CS-19': '00b2dd1487f92ab9', 'CS-20': 'c5b5189f222c7cd9',
    'CS-21': '0b5d4b4d3185c0a3', 'CS-22': '7b89af0b9d4c6344', 'CS-23': 'c8960d68299060f8', 'CS-24': '003b1716e3c46421', 'CS-25': 'b65d8f00b5cec3e2',
    'CS-26': 'a34c5d68f43b9887', 'CS-27': 'b6a3fadbd5fced58', 'CS-28': '3ea023a04c2d97e5', 'CS-29': '21157a34be66d2c2', 'CS-30': '2f993b9e7c2c6167',
    'CS-31': '048e7780a17cdbab', 'CS-32': '17eb5d0a5167fd95', 'CS-33': '4fa16601a003e482', 'CS-34': 'c21d040d54b13a8d', 'CS-35': '08abd718ef85ea21',
    'CS-36': 'f01e30022ce7cd84', 'CS-37': '5eb17ec162add0ed', 'CS-38': 'c2c980f522c71996', 'CS-39': '3f9defbd44397acf', 'CS-40': '4da8587623b7e9ce',
    'CS-41': '2355b4c70e208c97', 'CS-42': '2139e2098fdb46b8', 'CS-43': 'a20e868bcd7ed186', 'CS-44': '2ad7c3f319b166d2', 'CS-45': 'be430e0c4747d284',
    'CS-46': '1d97020efb5af3d3', 'CS-47': '8f5d5dccb25568fd',
}
_CSB_S5_SEGS = {
    'CS-10': ('aor.yml', 'd415adeaa40bc019'), 'CS-11': ('aor.yml', '23d88bff13fe2dc0'), 'CS-12': ('aor.yml', 'b69f972ded8c4e6d'),
    'CS-13': ('aor.yml', '474c50ca468a53c6'), 'CS-14': ('aor.yml', '41223af73ff2c65d'), 'CS-19': ('api.yml', '29be30331994c588'),
    'CS-20': ('api.yml', 'b7a61b4a993fbb6b'), 'CS-21': ('api.yml', 'bef393adbbd682a9'), 'CS-22': ('api.yml', '9a00b481e823a964'),
    'CS-23': ('api.yml', '86f2cbf51b442ebc'), 'CS-24': ('api.yml', '1afd5c9fcd14f166'), 'CS-25': ('api.yml', '19c65b14da636395'),
    'CS-26': ('api.yml', '103425292540841d'), 'CS-27': ('api.yml', '09c6d12366e44698'), 'CS-28': ('api.yml', 'e7e1173a90401395'),
    'CS-29': ('api.yml', 'a429f9e936e976d8'), 'CS-30': ('api.yml', 'b58b16afb13a7543'), 'CS-31': ('api.yml', '3f508501f133632d'),
    'CS-32': ('api.yml', '90fc1f4a2d8d7cff'), 'CS-33': ('api.yml', '719e1220832a07d6'), 'CS-34': ('api.yml', '2bbf9cb1cda32023'),
    'CS-35': ('api.yml', '4b3a81a2c192c5a0'), 'CS-36': ('api.yml', '2532d47e75c71ce2'), 'CS-37': ('api.yml', '90b4df746c2b62eb'),
    'CS-38': ('api.yml', '6ec96e45ec636760'), 'CS-39': ('api.yml', '728f9756c45e8c77'), 'CS-40': ('api.yml', 'd087a505d946d96b'),
    'CS-41': ('api.yml', '30ab1a348fc31acc'), 'CS-42': ('api.yml', '9c05dcc0f81b86b1'), 'CS-43': ('api.yml', '294f492d6ff8c6db'),
    'CS-44': ('api.yml', '3146884711fff986'), 'CS-45': ('api.yml', 'd8a30f2da8e9b7ad'), 'CS-46': ('api.yml', '9961da549b369c90'),
    'CS-47': ('api.yml', '2f1551ac99d0cafd'), 'CS-7': ('lcr.yml', '45e129a539c15f03'), 'CS-8': ('lcr.yml', '84819c1100e62f49'),
    'CS-16': ('nul.yml', 'f11cb4a4165a60ed'), 'CS-17': ('nul.yml', 'e7be79c7ddf9d9e0'), 'CS-18': ('nul.yml', 'efc56212728c7322'),
    'CS-1': ('ror.yml', '99d522788413e1c7'), 'CS-2': ('ror.yml', 'd3dcb671a28c8f4b'), 'CS-3': ('ror.yml', 'feef06f0d67b0a58'),
    'CS-4': ('ror.yml', '4c64df0baf61cfb3'), 'CS-5': ('ror.yml', '706574ce1ed9cbce'), 'CS-6': ('ror.yml', '9f6d8b0d317c29f5'),
    'CS-15': ('sbr.yml', 'b209ab0ba32c5306'), 'CS-9': ('uoi.yml', '07755fe742b32a2b'),
}
# S10「同一份 Kotlin 改動的結果跟改動前相同」的釘值:實作第一步用真的 Kotlin 型錄與規則包實掃 _CSB_KT_SRC 第 5 到 9 行 → (行, 狀態, 列, 樣板, new_sha)
_CSB_KT_BODY = ("        val a = xs.first { it > 0 }\n        val b = list.filter { it.ok }.map { it.id }\n        if (x > y && z) go()\n"
                "        val c = s?.length ?: 0\n        launch { repo.save(a) }\n")
_CSB_KT_PIN = [(5, 'mutant', 'C-1', '$A >= $B', 'f5dffca5789dfa9f'), (6, 'mutant', 'C-19', 'filterNot', '4cd98d7a18364aff'),
               (7, 'mutant', 'C-17', '!$X', 'f69d93f7df2d743c'), (8, 'mutant', 'C-33', '!!.', 'd6c681fa5c2c889a'),
               (9, 'mutant', 'C-18', 'delete', '8b6fa01313ce51af')]
# S13「〈審查鏡頭〉原句不准改」的釘值:實作第一步 skills/csharp-idioms/SKILL.md〈審查鏡頭（code-loop 用）〉一節(到下一個 ## 之前)的 sha256 前 16 字
_CSB_LENS_PIN = "b78e67dabe161cb2"   # 2026-12-08 重釘:原句沒動,後面多了個資三問(回應、請求、記錄;Projects/CSharp資安第三方掃描_計劃 範圍 5,設計審第二輪補請求端);第三輪在三問之前加一句例外(那三問沒有條號,改引小節名)

# C# 型錄第二批 S9、S3 的改動行輸入:卷證 governance/review-reports/CSharp型錄與業務選擇點/evidence/probes/<探針>.bundle 還原後的探針原檔
# (feat 分支頂端;biz 41924c7b4533、biz2 fcc9c1b3fac0、res e3fea4a9183d、auth 172fa4e777ac)逐位元組照抄。鍵是探針原路徑:行指紋含相對路徑,
# 換路徑等於重抽候選([[Projects/CSharp型錄與業務選擇點_計劃]] 範圍 1);放在 samples/ 底下會被當教材樣本整支排掉,所以內嵌成字串。
_CSB_PROBES = {
    'src/Biz/Query.cs': '''\
using Microsoft.EntityFrameworkCore;

namespace Biz;

public class Reader
{
    private readonly Db db;
    public Reader(Db db) { this.db = db; }

    public Task<Order> GetForPrint(int id) =>
        db.Orders.AsNoTracking()
            .Include(o => o.Lines)
            .ThenInclude(l => l.Product)
            .FirstAsync(o => o.Id == id);

    public Task<Order> GetForAudit(int id) =>
        db.Orders.AsNoTracking()
            .Include(o => o.Lines)
            .ThenInclude(l => l.Product)
            .ThenInclude(p => p!.Supplier)
            .FirstAsync(o => o.Id == id);

    public Task<Order> GetWithLines(int id) =>
        db.Orders.AsNoTracking()
            .Include(o => o.Lines)
            .FirstAsync(o => o.Id == id);

    public Task<Order> GetForInvoice(int id) =>
        db.Orders.AsNoTracking()
            .Include(o => o.Customer)
            .Include(o => o.Lines)
            .FirstAsync(o => o.Id == id);

    public Task<List<Order>> AdminListAll() =>
        db.Orders
            .IgnoreQueryFilters()
            .ToListAsync();

    // 找券:查無此券是正常情況
    public Task<Coupon?> FindCoupon(string code) =>
        db.Coupons.OrderBy(c => c.Seq)
            .FirstOrDefaultAsync(c => c.Code == code);

    // 找券(櫃台版)
    public Task<Coupon?> FindCouponAtDesk(string code) =>
        db.Coupons.OrderBy(c => c.Seq)
            .FirstOrDefaultAsync(c => c.Code == code);

    // 對帳碼一定唯一
    public async Task<decimal> TotalByRef(string externalRef)
    {
        var o = await db.Orders
            .SingleAsync(x => x.ExternalRef == externalRef);
        return o.Total;
    }

    // 對帳碼一定唯一(報表版)
    public async Task<decimal> TotalByRefForReport(string externalRef)
    {
        var order = await db.Orders
            .SingleAsync(x => x.ExternalRef == externalRef);
        return order.Total;
    }

    // 主鍵查詢
    public Task<Order> MustGet(int id) =>
        db.Orders
            .FirstAsync(m => m.Id == id);

    // 客人最新的一張
    public Task<Order> LatestOf(int customerId) =>
        db.Orders.OrderByDescending(o => o.Id)
            .FirstAsync(n => n.CustomerId == customerId);

    // 客人最新的一張(客服版)
    public Task<Order> LatestForSupport(int customerId) =>
        db.Orders.OrderByDescending(o => o.Id)
            .FirstAsync(n => n.CustomerId == customerId);

    public Task<Account?> FindByEmail(string email) =>
        db.Accounts
            .SingleOrDefaultAsync(a => a.Email == email);

    // 登入用
    public Task<Account?> FindForLogin(string email) =>
        db.Accounts
            .SingleOrDefaultAsync(a => a.Email == email);
}
''',
    'src/Biz/Model.cs': '''\
using Microsoft.EntityFrameworkCore;

namespace Biz;

public class Supplier { public int Id { get; set; } public string Name { get; set; } = ""; }
public class Product { public int Id { get; set; } public string Name { get; set; } = ""; public int? SupplierId { get; set; } public Supplier? Supplier { get; set; } }
public class Customer { public int Id { get; set; } public string Name { get; set; } = ""; }
public class Line { public int Id { get; set; } public int OrderId { get; set; } public int ProductId { get; set; } public Product? Product { get; set; } public int Qty { get; set; } }
public class Order
{
    public int Id { get; set; }
    public int CustomerId { get; set; }
    public Customer? Customer { get; set; }
    public string ExternalRef { get; set; } = "";
    public decimal Total { get; set; }
    public bool IsDeleted { get; set; }
    public List<Line> Lines { get; set; } = new();
}
public class Coupon { public int Id { get; set; } public string Code { get; set; } = ""; public int Seq { get; set; } }
public class Account { public int Id { get; set; } public string Email { get; set; } = ""; public string Name { get; set; } = ""; }
public class Payment { public int Id { get; set; } public string Key { get; set; } = ""; public decimal Amount { get; set; } }
public class Doc { public int Id { get; set; } public string Title { get; set; } = ""; public int Version { get; set; } }
public class Sheet { public int Id { get; set; } public string Title { get; set; } = ""; public byte[] Stamp { get; set; } = Array.Empty<byte>(); }

public class Db : DbContext
{
    public Db(DbContextOptions<Db> o) : base(o) { }
    public DbSet<Order> Orders => Set<Order>();
    public DbSet<Line> Lines => Set<Line>();
    public DbSet<Customer> Customers => Set<Customer>();
    public DbSet<Coupon> Coupons => Set<Coupon>();
    public DbSet<Account> Accounts => Set<Account>();
    public DbSet<Payment> Payments => Set<Payment>();
    public DbSet<Doc> Docs => Set<Doc>();
    public DbSet<Sheet> Sheets => Set<Sheet>();

    protected override void OnModelCreating(ModelBuilder b)
    {
        b.Entity<Order>().HasQueryFilter(o => !o.IsDeleted);
        b.Entity<Order>()
            .HasMany(o => o.Lines).WithOne().HasForeignKey(l => l.OrderId)
            .OnDelete(DeleteBehavior.Cascade);
        b.Entity<Order>()
            .HasOne(o => o.Customer).WithMany().HasForeignKey(o => o.CustomerId)
            .OnDelete(DeleteBehavior.Restrict);
        b.Entity<Payment>().HasIndex(p => p.Key)
            .IsUnique();
        b.Entity<Doc>().Property(d => d.Version)
            .IsConcurrencyToken();
        b.Entity<Sheet>().Property(s => s.Stamp)
            .IsRowVersion()
            .HasDefaultValueSql("randomblob(8)");
    }
}

public class Writer
{
    private readonly Db db;
    public Writer(Db db) { this.db = db; }

    public async Task DeleteCustomer(int id)
    {
        var c = await db.Customers.FindAsync(id);
        db.Customers.Remove(c!);
        await db.SaveChangesAsync();
    }

    public async Task DeleteOrder(int id)
    {
        var o = await db.Orders.FindAsync(id);
        db.Orders.Remove(o!);
        await db.SaveChangesAsync();
    }

    public async Task<bool> RecordOnce(string key, decimal amount)
    {
        db.Payments.Add(new Payment { Key = key, Amount = amount });
        try { await db.SaveChangesAsync(); return true; }
        catch (DbUpdateException) { return false; }
    }

    public async Task SaveTitle(Doc doc, string title)
    {
        doc.Title = title;
        doc.Version++;
        await db.SaveChangesAsync();
    }

    public async Task RenameSheet(Sheet sheet, string title)
    {
        sheet.Title = title;
        await db.SaveChangesAsync();
    }

    public async Task UpdateTitle(int id, string title, int clientVersion)
    {
        var doc = await db.Docs.FindAsync(id);
        db.Entry(doc!).Property(d => d.Version).OriginalValue = clientVersion;
        doc!.Title = title;
        doc.Version = clientVersion + 1;
        await db.SaveChangesAsync();
    }
}
''',
    'src/Biz/Money.cs': '''\
using System.Globalization;

namespace Biz;

public static class Rounding
{
    public static decimal Points(decimal amount) =>
        decimal.Round(amount / 30m, 0, MidpointRounding.ToZero);
    public static decimal Discount(decimal amount) =>
        decimal.Round(amount * 0.15m, 2, MidpointRounding.ToNegativeInfinity);
    public static decimal Fee(decimal amount) =>
        Decimal.Round(amount * 0.015m, 2, MidpointRounding.ToPositiveInfinity);

    public static decimal MPoints(decimal amount) =>
        Math.Round(amount / 30m, 0, MidpointRounding.ToZero);
    public static decimal MDiscount(decimal amount) =>
        Math.Round(amount * 0.15m, 2, MidpointRounding.ToNegativeInfinity);
    public static decimal MFee(decimal amount) =>
        Math.Round(amount * 0.015m, 2, MidpointRounding.ToPositiveInfinity);

    public static decimal Boxes(decimal units) =>
        Math.Round(units / 12m, MidpointRounding.ToZero);
    public static decimal Pages(decimal rows) =>
        decimal.Round(rows / 20m, MidpointRounding.ToPositiveInfinity);
    public static double Level(double xp) =>
        Math.Round(xp / 100.0, MidpointRounding.ToNegativeInfinity);
}

public static class Format
{
    public static string Display(decimal amount) =>
        amount.ToString("N2", CultureInfo.CurrentCulture);
    public static string Csv(decimal amount) =>
        amount.ToString("N2", CultureInfo.InvariantCulture);
    public static decimal ParseCsv(string text) =>
        decimal.Parse(text, NumberStyles.Number, CultureInfo.InvariantCulture);
}
''',
    'src/Biz/Tx.cs': '''\
using System.Transactions;

namespace Biz;

// 行程內的交易式帳本:有環境交易就登記進去,提交才落帳、回滾就丟掉;沒有環境交易直接落帳。
public class Ledger
{
    private readonly List<string> committed = new();
    private readonly Dictionary<string, Pending> pending = new();
    public IReadOnlyList<string> Rows { get { lock (committed) return committed.ToList(); } }

    public void Write(string row)
    {
        var tx = Transaction.Current;
        if (tx is null) { lock (committed) committed.Add(row); return; }
        Pending p;
        lock (pending)
        {
            var key = tx.TransactionInformation.LocalIdentifier;
            if (!pending.TryGetValue(key, out p!))
            {
                p = new Pending(this, key);
                pending[key] = p;
                tx.EnlistVolatile(p, EnlistmentOptions.None);
            }
        }
        lock (p.Rows) p.Rows.Add(row);
    }

    private sealed class Pending : IEnlistmentNotification
    {
        private readonly Ledger owner; private readonly string key;
        public readonly List<string> Rows = new();
        public Pending(Ledger owner, string key) { this.owner = owner; this.key = key; }
        public void Prepare(PreparingEnlistment e) => e.Prepared();
        public void Commit(Enlistment e) { lock (owner.committed) owner.committed.AddRange(Rows); Forget(); e.Done(); }
        public void Rollback(Enlistment e) { Forget(); e.Done(); }
        public void InDoubt(Enlistment e) { Forget(); e.Done(); }
        private void Forget() { lock (owner.pending) owner.pending.Remove(key); }
    }
}

public class OrderFlow
{
    private readonly Ledger ledger;
    public OrderFlow(Ledger ledger) { this.ledger = ledger; }

    public void PlaceWithAudit(string order, bool outOfStock)
    {
        using var outer = new TransactionScope();
        ledger.Write("order " + order);
        Audit("placing " + order);
        if (outOfStock) throw new InvalidOperationException("out of stock");
        outer.Complete();
    }

    private void Audit(string what)
    {
        using var s = new TransactionScope(
            TransactionScopeOption.RequiresNew);
        ledger.Write("audit " + what);
        s.Complete();
    }

    public void PlaceWithLines(string order, string[] skus, bool paymentDeclined)
    {
        using var outer = new TransactionScope(
            TransactionScopeOption.Required);
        ledger.Write("order " + order);
        AddLines(order, skus);
        if (paymentDeclined) throw new InvalidOperationException("declined");
        outer.Complete();
    }

    public void AddLines(string order, string[] skus)
    {
        using var inner = new TransactionScope(
            TransactionScopeOption.Required);
        foreach (var sku in skus) ledger.Write($"line {order} {sku}");
        inner.Complete();
    }

    public void PlaceWithMetric(string order, bool outOfStock)
    {
        using var outer = new TransactionScope();
        ledger.Write("order " + order);
        using (var quiet = new TransactionScope(
            TransactionScopeOption.Suppress))
        {
            ledger.Write("metric order_attempt");
            quiet.Complete();
        }
        if (outOfStock) throw new InvalidOperationException("out of stock");
        outer.Complete();
    }
}
''',
    'src/Biz/Query2.cs': '''\
using Microsoft.EntityFrameworkCore;

namespace Biz;

public class Reader2
{
    private readonly Db db;
    public Reader2(Db db) { this.db = db; }

    // 找券 ForCart
    public Task<Coupon?> CouponForCart(string code) =>
        db.Coupons.OrderBy(c => c.Seq)
            .FirstOrDefaultAsync(c => c.Code == code);

    // 找券 ForCheckout
    public Task<Coupon?> CouponForCheckout(string code) =>
        db.Coupons.OrderBy(c => c.Seq)
            .FirstOrDefaultAsync(c => c.Code == code);

    // 找券 ForGift
    public Task<Coupon?> CouponForGift(string code) =>
        db.Coupons.OrderBy(c => c.Seq)
            .FirstOrDefaultAsync(c => c.Code == code);

    // 找券 ForStaff
    public Task<Coupon?> CouponForStaff(string code) =>
        db.Coupons.OrderBy(c => c.Seq)
            .FirstOrDefaultAsync(c => c.Code == code);

    // 找券 ForApp
    public Task<Coupon?> CouponForApp(string code) =>
        db.Coupons.OrderBy(c => c.Seq)
            .FirstOrDefaultAsync(c => c.Code == code);

    // 找券 ForKiosk
    public Task<Coupon?> CouponForKiosk(string code) =>
        db.Coupons.OrderBy(c => c.Seq)
            .FirstOrDefaultAsync(c => c.Code == code);

    // 找帳號 ForCart
    public Task<Account?> AccountForCart(string email) =>
        db.Accounts
            .SingleOrDefaultAsync(a => a.Email == email);

    // 找帳號 ForCheckout
    public Task<Account?> AccountForCheckout(string email) =>
        db.Accounts
            .SingleOrDefaultAsync(a => a.Email == email);

    // 找帳號 ForGift
    public Task<Account?> AccountForGift(string email) =>
        db.Accounts
            .SingleOrDefaultAsync(a => a.Email == email);

    // 找帳號 ForStaff
    public Task<Account?> AccountForStaff(string email) =>
        db.Accounts
            .SingleOrDefaultAsync(a => a.Email == email);

    // 找帳號 ForApp
    public Task<Account?> AccountForApp(string email) =>
        db.Accounts
            .SingleOrDefaultAsync(a => a.Email == email);

    // 找帳號 ForKiosk
    public Task<Account?> AccountForKiosk(string email) =>
        db.Accounts
            .SingleOrDefaultAsync(a => a.Email == email);
}
''',
    'src/Res/Rs.cs': '''\
using System.Net;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Http.Resilience;
using Polly;
using Polly.Retry;

namespace Res;

public class StockClient
{
    private readonly HttpClient http;
    private readonly bool strict;
    private readonly Action<HttpResponseMessage> verify;
    public StockClient(HttpClient http)
    {
        this.http = http; this.strict = true;
        verify = r =>
        {
            r.EnsureSuccessStatusCode();
        };
    }

    public async Task<string> GetPriceJson(string sku, CancellationToken ct) =>
        await (await http.GetAsync("/price/" + sku, ct))
            .EnsureSuccessStatusCode()
            .Content.ReadAsStringAsync(ct);

    public async Task<string> GetStockJson(string sku, CancellationToken ct)
    {
        var resp = await http.GetAsync("/stock/" + sku, ct);
        if (strict)
        {
            resp.EnsureSuccessStatusCode();
        }
        return await resp.Content.ReadAsStringAsync(ct);
    }

    private static void Check(HttpResponseMessage response)
    {
        response.EnsureSuccessStatusCode();
    }

    public async Task<string> GetSizeJson(string sku, CancellationToken ct)
    {
        var resp = await http.GetAsync("/size/" + sku, ct);
        Check(resp);
        return await resp.Content.ReadAsStringAsync(ct);
    }

    public async Task<string> GetNameJson(string sku, CancellationToken ct)
    {
        var resp = await http.GetAsync("/name/" + sku, ct);
        verify(resp);
        return await resp.Content.ReadAsStringAsync(ct);
    }
}

public class OrderClient
{
    private readonly HttpClient http;
    public OrderClient(HttpClient http) { this.http = http; }
    public async Task<HttpStatusCode> Create(string body) => (await http.PostAsync("/orders", new StringContent(body))).StatusCode;
}
public class RefundClient
{
    private readonly HttpClient http;
    public RefundClient(HttpClient http) { this.http = http; }
    public async Task<HttpStatusCode> Create(string body) => (await http.PostAsync("/refunds", new StringContent(body))).StatusCode;
}
public class RateClient
{
    private readonly HttpClient http;
    public RateClient(HttpClient http) { this.http = http; }
    public async Task<HttpStatusCode> Get() => (await http.GetAsync("/rate")).StatusCode;
}
public class LedgerClient
{
    private readonly HttpClient http;
    public LedgerClient(HttpClient http) { this.http = http; }
    public async Task<HttpStatusCode> Get() => (await http.GetAsync("/ledger")).StatusCode;
}

public static class Wiring
{
    public static IServiceCollection AddClients(this IServiceCollection services, Func<HttpMessageHandler> primary)
    {
        services.AddHttpClient<StockClient>(c => c.BaseAddress = new Uri("http://stock.test"))
            .ConfigurePrimaryHttpMessageHandler(primary);

        services.AddHttpClient<OrderClient>(c => c.BaseAddress = new Uri("http://orders.test"))
            .ConfigurePrimaryHttpMessageHandler(primary)
            .AddStandardResilienceHandler(options =>
            {
                options.Retry.DisableForUnsafeHttpMethods();
            });

        services.AddHttpClient<RefundClient>(c => c.BaseAddress = new Uri("http://refunds.test"))
            .ConfigurePrimaryHttpMessageHandler(primary)
            .AddStandardResilienceHandler(NoRetryForWrites);

        services.AddHttpClient<RateClient>(c => c.BaseAddress = new Uri("http://rate.test"))
            .ConfigurePrimaryHttpMessageHandler(primary)
            .AddStandardResilienceHandler();

        services.AddHttpClient<LedgerClient>(c => c.BaseAddress = new Uri("http://ledger.test"))
            .ConfigurePrimaryHttpMessageHandler(primary)
            .AddStandardResilienceHandler(options =>
            {
                options.Retry.BackoffType = DelayBackoffType.Constant;
                options.Retry.MaxRetryAttempts = 3;
            });
        return services;
    }

    private static void NoRetryForWrites(HttpStandardResilienceOptions o)
    {
        o.Retry.DisableForUnsafeHttpMethods();
    }
}

public class PollyCaller
{
    private readonly ResiliencePipeline<HttpResponseMessage> pipeline;
    private readonly HttpMessageInvoker invoker;
    public PollyCaller(HttpMessageHandler handler)
    {
        invoker = new HttpMessageInvoker(handler);
        pipeline = new ResiliencePipelineBuilder<HttpResponseMessage>()
            .AddRetry(new RetryStrategyOptions<HttpResponseMessage>
            {
                ShouldHandle = new PredicateBuilder<HttpResponseMessage>().HandleResult(r => (int)r.StatusCode >= 500),
                Delay = TimeSpan.FromMilliseconds(1),
                MaxRetryAttempts = 4,
            })
            .Build();
    }
    public async Task<HttpStatusCode> Get(CancellationToken ct = default)
    {
        var resp = await pipeline.ExecuteAsync(
            async token => await invoker.SendAsync(new HttpRequestMessage(HttpMethod.Get, "http://polly.test/x"), token), ct);
        return resp.StatusCode;
    }
}
''',
    'src/AuthApp/ReportsController.cs': '''\
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;

namespace AuthApp;

[ApiController]
[Route("api/reports")]
public class ReportsController : ControllerBase
{
    [HttpGet("mine")]
    [Authorize]
    public IActionResult Mine() => Ok(new { owner = User.Identity?.Name ?? "(none)" });

    [HttpGet("all")]
    [Authorize(Roles = "Admin")]
    public IActionResult All() => Ok(Store.Orders);

    [HttpGet("audit")]
    [Authorize(Policy = "AdminOnly")]
    public IActionResult Audit() => Ok(new { rows = Store.Orders.Length });
}
''',
    'src/AuthApp/Program.cs': '''\
using System.Security.Claims;
using Microsoft.AspNetCore.Authentication.Cookies;

var builder = WebApplication.CreateBuilder(args);
builder.Services.AddControllers();
builder.Services.AddAuthentication(CookieAuthenticationDefaults.AuthenticationScheme).AddCookie();
builder.Services.AddAuthorization(o => o.AddPolicy("AdminOnly", p => p.RequireRole("Admin")));

var app = builder.Build();
app.UseAuthentication();
app.UseAuthorization();
app.MapControllers();

app.MapGet("/api/me/orders", (ClaimsPrincipal user) => Results.Ok(AuthApp.Store.Orders.Where(o => o.Owner == user.Identity?.Name)))
    .RequireAuthorization();

app.MapDelete("/api/orders/{id:int}", (int id) => Results.NoContent())
    .RequireAuthorization("AdminOnly");

app.Run();

public partial class Program { }

namespace AuthApp
{
    public record OrderRow(int Id, string Owner, decimal Total);
    public static class Store
    {
        public static readonly OrderRow[] Orders = { new(1, "alice", 100m), new(2, "bob", 50m) };
    }
}
''',
}


def _csb_num(rid):
    return int(rid.split("-", 1)[1])


def _csb_kw(m):
    row = m._CHOICE_LANGS["csharp"]
    return {"choice_prefix": "CS-", "arid_prefix": "CA-", "sample_ext": ".cs", "first_cand": dict(row["first_cand"])}


def _csb_paths():
    """→ (真的 C# 型錄, 規則包目錄, 第二批樣本 choice-batch2.cs)。"""
    root = Path(_REPO_ROOT_FOR_CS)
    pack = root / "configs" / "ast-grep" / "csharp-choice"
    return root / "skills" / "csharp-idioms" / "checks-catalog.md", pack, pack / "samples" / "choice-batch2.cs"


def _csb_cli(m, cat, pack):
    """用命令列跑自檢(check.py --choice-pack,照 check.py 檔頭 C# 的用法帶四個 --first)→ (離開碼, stdout+stderr)。"""
    chk = Path(_REPO_ROOT_FOR_CS) / "configs" / "ast-grep" / "kotlin-android" / "check.py"
    args = [sys.executable, str(chk), "--choice-pack", "--catalog", str(cat), "--rules", str(pack), "--choice-prefix", "CS-", "--arid-prefix", "CA-",
            "--sample-ext", ".cs"]
    for k, v in m._CHOICE_LANGS["csharp"]["first_cand"].items():
        args += ["--first", f"{k}={v}"]
    r = subprocess.run(args, capture_output=True, text=True, check=False, timeout=300)
    return r.returncode, r.stdout + r.stderr


def _csb_rule_edit(pack, fname, rid, fn):
    """把規則包複本 rules-choice/<fname> 裡 id 是 rid 的那一份文件交給 fn 改寫(改不動就 assert),其餘文件原樣。"""
    p = Path(pack) / "rules-choice" / fname
    docs = p.read_text(encoding="utf-8").split("\n---\n")
    i = next(k for k, d in enumerate(docs) if _re_mod.search(rf"(?m)^id: {rid}$", d))
    new = fn(docs[i])
    assert new != docs[i], f"{fname} {rid} 沒改到"
    docs[i] = new
    p.write_text("\n---\n".join(docs), encoding="utf-8")


def _csb_drop_line(text):
    """→ fn(doc):拿掉 doc 裡(去掉前後空白後)恰好等於 text 的那一行(要恰好一行)。"""
    def fn(doc):
        lines = doc.split("\n")
        idx = [k for k, ln in enumerate(lines) if ln.strip() == text]
        assert len(idx) == 1, f"{text} 出現 {len(idx)} 次"
        return "\n".join(lines[:idx[0]] + lines[idx[0] + 1:])
    return fn


def _csb_new_hits(hits, lines=None):
    """命中清單裡 CS-48 起的列 → [(列號, 起始行)];lines 給了只留起始行在裡面的。"""
    return [(h["rule"], h["line"]) for h in hits if h["rule"].startswith("CS-") and _csb_num(h["rule"]) >= 48
            and (lines is None or h["line"] in lines)]


def _csb_pick(m, t, src, scan, rel, ln):
    """一行(真掃命中)挑到的壞法 → (列號, 樣板, 套完整份, new_sha, 全部候選的列號);沒有選擇點回 None。"""
    pts = [p for p in m._choice_file_points(rel, src, [ln], scan, t) if p["line"] == ln]
    if not pts or not pts[0]["mutant"] or pts[0]["mutant"].get("identity") is None:
        return None
    mu = pts[0]["mutant"]
    rows = [r for r, _t, _n, _f in _cse_cands(m, t, src, scan["choice"], ln, rel=rel, errors=scan["error"])]
    return mu["row"], mu["template"], _cse_apply(src, mu["edits"]), mu["identity"]["new_sha"], rows


def t_cs_choice_biz_rows_wellformed():
    """[CSharp型錄與業務選擇點 S1] C# 型錄第二批的列:檔頭列數等於表裡列數(114,含第三批);CS-48 到 CS-75 除六個空號外每列有同列號的規則、規則包這一段沒有多出的列號;
    撤號行恰好寫六個空號,表的列號與規則 id 都沒有它們;22 列「為什麼行為不同」以「問」開頭、出處有網址或「實測」;全文沒有「待裁」;
    說明段有「警告當錯誤」「switch」「最左邊」、「第二批(`CS-48` 起」開頭的分段標題、錨點清單列出表裡實際用到的七種、候選種類含「(拿掉呼叫)」;
    EF Migrate 五個號任一個加回表時自檢報「已撤、列號不准重用」、命令列離開碼 1。判準來源:計劃預期值表 S1 三列與條款 S1。
    翻紅釘:撤號行少寫一個號 → 撤號行那條紅;某列「為什麼」不以問開頭 → 問開頭那條紅;說明段漏「最左邊」→ 說明段那條紅;加回 CS-49 列 → 列號集合那條紅。"""
    m, t = _cse_tables()
    mod, why = m._kt_pack_check()
    assert mod is not None, why
    cat, pack, _b2 = _csb_paths()
    text = cat.read_text(encoding="utf-8")
    rows = {r["id"]: r for r in t["choice"]}
    hm = _re_mod.search(r"選擇點表:(\d+) 列", text)
    check("S1 檔頭寫 114 列、表裡 114 列", bool(hm) and hm.group(1) == "114" and len(t["choice"]) == 114, f"{hm and hm.group(1)} {len(t['choice'])}")
    new = sorted((i for i in rows if 48 <= _csb_num(i) <= 75), key=_csb_num)
    check("S1 表裡 CS-48 到 CS-75 的列恰好是 22 個收的列號(六個空號不在)", new == list(_CSB_NEW), str(new))
    ids = mod.choice_rule_ids(pack / "rules-choice") or {}
    rnew = sorted((i for i in ids if i.startswith("CS-") and 48 <= _csb_num(i) <= 75), key=_csb_num)
    check("S1 規則包 CS-48 到 CS-75 的規則 id 恰好是這 22 個(沒有多出的列號、沒有空號)", rnew == list(_CSB_NEW), str(rnew))
    check("S1 規則檔照類別:API 列在 api.yml、SBR 列在 sbr.yml(型錄「ast-grep 規則」欄與規則包同一支)",
          all(rows[i]["rule_file"] == {"API": "api.yml", "SBR": "sbr.yml"}.get(rows[i]["category"]) == ids.get(i) for i in new) and len(new) == 22,
          str([(i, rows[i]["category"], rows[i]["rule_file"], ids.get(i)) for i in new]))
    retired = [ln for ln in text.split("\n") if "已撤列號" in ln]
    check("S1 撤號行恰好一行:已撤列號:CS-49、CS-57、CS-66、CS-69、CS-70、CS-71", retired == ["已撤列號:CS-49、CS-57、CS-66、CS-69、CS-70、CS-71"], str(retired))
    check("S1 六個空號不在表的列號、也不在規則 id", not [g for g in _CSB_GAPS if g in rows or g in ids], "")
    bad_why = [i for i in new if not rows[i]["why"].startswith("問")]
    check("S1 22 列的「為什麼行為不同」都以「問」開頭", not bad_why and len(new) == 22, str(bad_why))
    bad_src = [i for i in new if "http" not in rows[i]["source"] and "實測" not in rows[i]["source"]]
    check("S1 22 列的出處都有網址或「實測」字樣", not bad_src and len(new) == 22, str(bad_src))
    check("S1 型錄全文沒有「待裁」", "待裁" not in text, "")
    i0 = text.find("\n## 選擇點表")
    intro = text[i0:text.find("\n| 列號 |", i0)] if i0 >= 0 else ""
    check("S1 說明段含「警告當錯誤」「switch」「最左邊」", all(w in intro for w in ("警告當錯誤", "switch", "最左邊")), "")
    check("S1 說明段有「第二批(`CS-48` 起」開頭的分段標題", any(ln.startswith("第二批(`CS-48` 起") for ln in intro.split("\n")), "")
    used = sorted({r["anchor"] for r in t["choice"]})
    anc = next((ln for ln in intro.split("\n") if "錨點用" in ln), "")
    check("S1 表裡實際用到的錨點恰好七種,說明段的錨點清單(「錨點用」那一段)寫「七種」並逐一列出",
          used == sorted(_CSB_ANCHORS7) and "七種" in anc and all(f"「{a}」" in anc for a in _CSB_ANCHORS7), f"{used} {anc[:200]}")
    check("S1 說明段的候選種類含「(拿掉呼叫)」與「(刪掉)」", "「(拿掉呼叫)」" in anc and "「(刪掉)」" in anc, anc[:200])
    r50 = next((ln for ln in text.split("\n") if ln.startswith("| CS-50 |")), None)
    check("S1 型錄有 CS-50 那一列(拿來複製成空號列改壞)", r50 is not None, "")
    if r50 is None:
        return
    tmp, c2, p2 = _css_pack_copy()
    try:
        for g in _CSB_MIGRATE:
            c2.write_text(text.replace(r50, r50 + "\n" + r50.replace("| CS-50 |", f"| {g} |", 1)), encoding="utf-8")
            _tb, pr = mod.choice_pack_problems(None, c2, p2, **_csb_kw(m))
            check(f"S1 型錄副本加回 {g} 那一列:自檢報「{g} 已撤…列號不准重用」", any(a == g and "已撤" in b and "不准重用" in b for a, b in pr), str(pr)[:300])
        c2.write_text(text.replace(r50, r50 + "\n" + r50.replace("| CS-50 |", "| CS-49 |", 1)), encoding="utf-8")
        rc, out = _csb_cli(m, c2, p2)
        check("S1 加回 CS-49 那一列跑命令列自檢:離開碼 1、輸出含「已撤」", rc == 1 and "已撤" in out, f"rc={rc} {out[-300:]}")
    finally:
        _ck_cleanup(tmp)


# S2 預期值表「不該挑」各列:(樣本那一行的程式碼片段, 標 MISS 的列號)
_CSB_S2_MISS = (
    ("q.ThenInclude(l => l.Product);", "CS-48"), ("var h = await FirstOrDefaultAsync(id);", "CS-50"),
    ("var k = db.Orders.Single(o => o.Id == id);", "CS-51"), ("resp.EnsureSuccessStatusCode();", "CS-52"),
    ("if (strict) resp.EnsureSuccessStatusCode();", "CS-53"), ("o.Retry.DisableForUnsafeHttpMethods();", "CS-54"),
    ('services.AddHttpClient("quote").AddStandardResilienceHandler().Configure(o => { });', "CS-55"), ("o.Retry.MaxRetryAttempts = 1;", "CS-56"),
    ("[Authorize()]", "CS-58"), ("var a = decimal.Round(v, 2, MidpointRounding.AwayFromZero);", "CS-59"), ("CultureInfo.CurrentCulture = own;", "CS-60"),
    ("var m1 = MyFlow.RequiresNew;", "CS-61"), ("var own = f.Required;", "CS-62"),
    ("new TransactionScope(TransactionScopeAsyncFlowOption.Suppress)", "CS-63"),
    ("var c = await db.Orders.Include(o => o.Lines).ThenInclude(l => l.Product).ToListAsync(ct);", "CS-64"), ("q.IgnoreQueryFilters();", "CS-65"),
    ("var o2 = db.Orders.First(o => o.Id == id);", "CS-67"), ("var v = db.Orders.SingleOrDefault(o => o.Id == id);", "CS-68"),
    ("if (strict) db.Entry(doc).Property(d => d.Version).OriginalValue = clientVersion;", "CS-72"),
    ("var g = m.Round(v, 2, MidpointRounding.ToZero);", "CS-73"), ("var own = m.InvariantCulture;", "CS-74"),
    ("var a = Math.Round(v, 2, MidpointRounding.ToZero);", "CS-75"),
)


def _csb_marks(text):
    """樣本全文 → [(行號, 程式碼部分, HIT/MISS, [列號…])](同 check.py 的標記格式:行尾 `// HIT <列號…>`、`// MISS <列號…>`)。"""
    out = []
    for k, ln in enumerate(text.split("\n"), 1):
        mm = _re_mod.search(r"//\s*(HIT|MISS)\s+([\w -]+?)\s*$", ln)
        if mm:
            out.append((k, ln[:mm.start()].strip(), mm.group(1), mm.group(2).split()))
    return out


def t_cs_choice_biz_samples():
    """[CSharp型錄與業務選擇點 S2] 第二批樣本 choice-batch2.cs:22 列每列至少一個 HIT 標記、EF Migrate 五列與 CS-57 沒有任何標記、預期值表「不該挑」
    各行都在而且標了 MISS;真的語法樹工具掃整包:標記命中的位置命中標的列號、標記不中的不中,自檢 114 列、問題 0 個(命令列離開碼 0);
    任一列的一個命中標記改成不中 → 自檢回報那一列的問題;把 CS-60 那一行的 HIT 改成 MISS 跑命令列 → 報 1 個問題、離開碼 1。判準來源:計劃預期值表 S2 全部列。
    翻紅釘:樣本少一行 MISS → 那一列的「不該挑」紅;規則漏排除(例:CS-60 不排除指派左邊)→ 整包 0 問題那條紅;自檢不核標記 → 改標記那幾條紅。"""
    m, _t = _cse_tables()
    mod, why = m._kt_pack_check()
    assert mod is not None, why
    cat, pack, b2 = _csb_paths()
    check("S2 第二批樣本 configs/ast-grep/csharp-choice/samples/choice-batch2.cs 存在", b2.is_file(), str(b2))
    if not b2.is_file():
        return
    text = b2.read_text(encoding="utf-8")
    marks = _csb_marks(text)
    hit_rows = {r for _k, _c, kind, rs in marks if kind == "HIT" for r in rs}
    check("S2 22 列每一列在 choice-batch2.cs 至少有一個 HIT 標記", set(_CSB_NEW) <= hit_rows, str(sorted(set(_CSB_NEW) - hit_rows, key=_csb_num)))
    bad = [(k, rs) for k, _c, _kind, rs in marks if set(rs) & set(_CSB_GAPS)]
    check("S2 choice-batch2.cs 沒有標 EF Migrate 五列與 CS-57 的 HIT/MISS", not bad, str(bad))
    for snip, rid in _CSB_S2_MISS:
        check(f"S2 不該挑 {rid}:樣本有 `{snip}` 那一行、標 MISS {rid}",
              any(snip in code and kind == "MISS" and rid in rs for _k, code, kind, rs in marks), "")
    sg = _ktpack_sg()
    if not sg:
        raise _SrcOnly("沒裝 ast-grep,S2 真掃那一半沒驗到")
    tables, probs = mod.choice_pack_problems(sg, cat, pack, **_csb_kw(m))
    check("S2 真的語法樹工具掃整包樣本:每個標記對得上 → 選擇點表 114 列、問題 0 個", probs == [] and len(tables["choice"]) == 114,
          f"{len(tables['choice'])} {str(probs)[:600]}")
    rc, out = _csb_cli(m, cat, pack)
    check("S2 命令列自檢:「選擇點表 114 列,乾節點規則 3 列,問題 0 個」、離開碼 0", rc == 0 and "選擇點表 114 列,乾節點規則 3 列,問題 0 個" in out, f"rc={rc} {out[-300:]}")
    tmp, c2, p2 = _css_pack_copy()
    try:
        s2 = p2 / "samples" / "choice-batch2.cs"
        lines = s2.read_text(encoding="utf-8").split("\n")
        for rid in _CSB_NEW:
            k = next((k for k, _c, kind, rs in marks if kind == "HIT" and rs == [rid]), None)
            check(f"S2 {rid} 有一行只標 HIT {rid} 的樣本行(拿來改壞)", k is not None, "")
            if k is None:
                continue
            flipped = list(lines)
            flipped[k - 1] = _re_mod.sub(r"//\s*HIT\b", "// MISS", flipped[k - 1])
            s2.write_text("\n".join(flipped), encoding="utf-8")
            _tb, pr = mod.choice_pack_problems(sg, c2, p2, **_csb_kw(m))
            check(f"S2 choice-batch2.cs 第 {k} 行的 HIT {rid} 改成 MISS:自檢回報 {rid} 的問題", any(a == rid for a, _b in pr), str(pr)[:300])
        k60 = next(k for k, c, kind, rs in marks if kind == "HIT" and rs == ["CS-60"] and 'v.ToString("N2", CultureInfo.CurrentCulture)' in c)
        flipped = list(lines)
        flipped[k60 - 1] = flipped[k60 - 1].replace("// HIT CS-60", "// MISS CS-60")
        s2.write_text("\n".join(flipped), encoding="utf-8")
        rc, out = _csb_cli(m, c2, p2)
        check("S2 CS-60 那一行(`v.ToString(\"N2\", CultureInfo.CurrentCulture)`)的 HIT 改成 MISS 跑命令列:報 1 個問題、離開碼 1",
              rc == 1 and "問題 1 個" in out and "CS-60" in out, f"rc={rc} {out[-400:]}")
    finally:
        _ck_cleanup(tmp)


# S3 預期值表各列的輸入(九種、十個輸入;鏈式 .RequireAuthorization() 用 auth 探針 Program.cs 原檔,見下面)
_CSB_S3_INPUTS = (
    ("catch 裡裸 throw;", "        try { Save(); } catch (Exception) { throw; }\n"),
    ("JWT 驗證旗標設成 true", "        var p = new TokenValidationParameters { ValidateIssuer = true, ValidateLifetime = true };\n"),
    ("ClockSkew 指派", "        p.ClockSkew = TimeSpan.FromMinutes(5);\n"),
    ("TransactionScopeAsyncFlowOption.Enabled", "        using var s = new TransactionScope(TransactionScopeAsyncFlowOption.Enabled);\n"),
    ("引數位置的 ct", "        var r = await http.GetAsync(url, ct);\n"),
    ("DateTime.Now", "        var t = DateTime.Now;\n"),
    ("DateTime.UtcNow", "        var t = DateTime.UtcNow;\n"),
    ("if (ownerId != me) return Forbid();", "        if (ownerId != me) return Forbid();\n"),
)


def t_cs_choice_biz_excluded_shapes():
    """[CSharp型錄與業務選擇點 S3] 這一版不收或歸靜態告警的寫法(catch 裡裸 throw;、JWT 驗證旗標、ClockSkew、單獨的 [Authorize]、AsyncFlowOption.Enabled、
    鏈式 .RequireAuthorization()、引數位置的 ct、DateTime.Now、DateTime.UtcNow、不是本人就擋的 Forbid,共 10 個輸入)真掃都沒有 CS-48 起的命中;
    auth 探針 Program.cs 第 15 行沒有選擇點。對照:帶引數的 [Authorize(Roles = …)] 中 CS-58、TransactionScopeOption.Suppress 中 CS-63(證明新列有在掃)。
    判準來源:計劃預期值表 S3 十列與條款 S3。翻紅釘:CS-58 不排除空引數或認得單獨的 [Authorize] → 那條紅;把 .RequireAuthorization() 收回來 → Program.cs 那條紅。"""
    m, t = _cse_tables()
    if not _ktpack_sg():
        raise _SrcOnly("沒驗到:本機沒裝 ast-grep,S3 略過")
    for label, body in _CSB_S3_INPUTS:
        src = _cs_wrap(body)
        scan = _cse_real_scan(m, src)
        check(f"S3 {label}(`{body.strip()}`):沒有 CS-48 起的命中", _csb_new_hits(scan["choice"]) == [], str(_csb_new_hits(scan["choice"])))
    src = "namespace App;\n\n[Authorize] public class ReportsController : ControllerBase { }\n[Authorize(Roles = \"Admin\")] public class AdminController : ControllerBase { }\n"
    scan = _cse_real_scan(m, src)
    check("S3 單獨的 [Authorize](不帶引數)那一行:沒有 CS-48 起的命中", _csb_new_hits(scan["choice"], {3}) == [], str(_csb_new_hits(scan["choice"])))
    check("S3 ★對照★ 下一行帶引數的 [Authorize(Roles = \"Admin\")]:中 CS-58", ("CS-58", 4) in _csb_new_hits(scan["choice"]), str(_csb_new_hits(scan["choice"])))
    prog = _CSB_PROBES["src/AuthApp/Program.cs"]
    scan = _cse_real_scan(m, prog)
    check("S3 auth 探針 Program.cs 第 14、15 行(app.MapGet(…) 換行 .RequireAuthorization();):沒有 CS-48 起的命中",
          prog.split("\n")[14].strip() == ".RequireAuthorization();" and not [h for h in scan["choice"] if _csb_num(h["rule"]) >= 48 and h["line"] <= 15 <= h["end_line"]],
          str(_csb_new_hits(scan["choice"])))
    check("S3 同上:Program.cs 第 15 行沒有選擇點", _csb_pick(m, t, prog, scan, "src/AuthApp/Program.cs", 15) is None,
          str(_csb_pick(m, t, prog, scan, "src/AuthApp/Program.cs", 15))[:300])
    # 連兩個 ThenInclude:兩個呼叫節點都從鏈的第一行開始,樣本的行尾標記分不出來,這裡改數命中個數與命中範圍(計劃範圍 2:CS-48 排除後面緊接 ThenInclude 的)
    src = _cs_wrap("        var c = await db.Orders.Include(o => o.Lines).ThenInclude(l => l.Product).ThenInclude(p => p.Supplier).ToListAsync(ct);\n")
    scan = _cse_real_scan(m, src)
    h48 = [src[h["s"]:h["e"]] for h in scan["choice"] if h["rule"] == "CS-48"]
    check("S3 連兩個 ThenInclude 的鏈:CS-48 只中一個,是鏈尾那個(範圍以 .ThenInclude(p => p.Supplier) 結尾);後面緊接 ThenInclude 的前一個不中",
          len(h48) == 1 and h48[0].endswith(".ThenInclude(p => p.Supplier)"), str(h48))
    src = _cs_wrap("        using var s2 = new TransactionScope(TransactionScopeOption.Suppress);\n")
    scan = _cse_real_scan(m, src)
    check("S3 ★對照★ TransactionScopeOption.Suppress(不是 AsyncFlowOption):中 CS-63", ("CS-63", 7) in _csb_new_hits(scan["choice"]), str(_csb_new_hits(scan["choice"])))


def t_cs_choice_biz_no_same_node():
    """[CSharp型錄與業務選擇點 S4] 全部規則一起掃規則包全部樣本與 8 支探針原檔:CS-48 起的列跟其他列命中同一個節點(同檔、同起迄位移)0 對、新列彼此 0 對;
    大括號裡唯一一句的 `resp.EnsureSuccessStatusCode();` 只中 CS-53、不是唯一一句的只中 CS-15;三引數 decimal.Round 帶 AwayFromZero 不中 CS-59 而成員名中 CS-44、
    帶 ToZero 中 CS-59 不中 CS-75;`q.IgnoreQueryFilters();` 單獨一句不中 CS-65;`CultureInfo.CurrentCulture = own;` 不中 CS-60。判準來源:計劃預期值表 S4 兩列與條款 S4。
    翻紅釘:CS-53 不限唯一一句 → 只中 CS-15 那條紅;CS-59 收 AwayFromZero → AwayFromZero 那條紅;CS-75 不排除三引數 → ToZero 那條紅。"""
    m, _t = _cse_tables()
    if not _ktpack_sg():
        raise _SrcOnly("沒驗到:本機沒裝 ast-grep,S4 略過")
    _cat, pack, _b2 = _csb_paths()
    texts = {f"s_{p.name}": p.read_text(encoding="utf-8") for p in sorted((pack / "samples").glob("*.cs"))}
    texts.update({"p_" + k.replace("/", "_"): v for k, v in _CSB_PROBES.items()})
    scan, _v, bad = m._choice_scan(Path(_REPO_ROOT_FOR_CS), texts, 300, lang="csharp")
    check("S4 全部樣本與探針原檔掃得完", not bad, str(bad))
    nodes = {}
    for f, sc in scan.items():
        for h in sc["choice"]:
            nodes.setdefault((f, h["s"], h["e"]), set()).add(h["rule"])
    n_new = sum(1 for rs in nodes.values() for r in rs if _csb_num(r) >= 48)
    pairs = [(k, sorted(rs)) for k, rs in nodes.items() if len(rs) > 1 and any(_csb_num(r) >= 48 for r in rs)]
    check(f"S4 {len(texts)} 支 .cs 全部規則一起掃:CS-48 起的列有命中({n_new} 個節點),跟其他列或新列彼此命中同一個節點 0 對",
          n_new > 0 and pairs == [], str(pairs)[:500])
    body = ("        if (ok) { resp.EnsureSuccessStatusCode(); }\n        { Send(); resp.EnsureSuccessStatusCode(); }\n"
            "        var a = decimal.Round(v, 2, MidpointRounding.AwayFromZero);\n        var b = decimal.Round(v, 2, MidpointRounding.ToZero);\n"
            "        q.IgnoreQueryFilters();\n        CultureInfo.CurrentCulture = own;\n")
    src = _cs_wrap(body)
    sc = _cse_real_scan(m, src)
    bs = src.encode("utf-8")

    def on(ln, txt=None):
        return sorted({h["rule"] for h in sc["choice"] if h["line"] == ln and (txt is None or bs[h["s"]:h["e"]].decode("utf-8") == txt)})
    check("S4 大括號裡唯一一句 `resp.EnsureSuccessStatusCode();`:只中 CS-53", on(7, "resp.EnsureSuccessStatusCode();") == ["CS-53"], str(on(7)))
    check("S4 不是唯一一句的同一句:只中 CS-15", on(8, "resp.EnsureSuccessStatusCode();") == ["CS-15"], str(on(8)))
    check("S4 `decimal.Round(v, 2, MidpointRounding.AwayFromZero)`:不中 CS-59,成員名 AwayFromZero 中 CS-44",
          "CS-59" not in on(9) and on(9, "AwayFromZero") == ["CS-44"], str(on(9)))
    check("S4 `decimal.Round(v, 2, MidpointRounding.ToZero)`:中 CS-59、不中 CS-75", "CS-59" in on(10) and "CS-75" not in on(10), str(on(10)))
    check("S4 `q.IgnoreQueryFilters();` 單獨一句:不中 CS-65", "CS-65" not in on(11), str(on(11)))
    check("S4 `CultureInfo.CurrentCulture = own;`:不中 CS-60", "CS-60" not in on(12), str(on(12)))


def _csb_segs(pack):
    """規則包 rules-choice/ 每支 .yml 依 `id:` 切段(整行註解不算、段尾空白與 --- 去掉)→ {id: (檔名, sha256 前 16 字)}(S5 釘值同一個算法)。"""
    import hashlib
    segs = {}
    for f in sorted((Path(pack) / "rules-choice").glob("*.yml")):
        cur, buf = None, []
        for ln in f.read_text(encoding="utf-8").split("\n") + ["---"]:
            mm = _re_mod.match(r"^id:\s*(\S+)\s*$", ln)
            if mm or _re_mod.match(r"^---\s*$", ln):
                if cur:
                    segs[cur] = (f.name, hashlib.sha256("\n".join(buf).rstrip().encode("utf-8")).hexdigest()[:16])
                cur, buf = (mm.group(1), [ln]) if mm else (None, [])
                continue
            if cur is not None and not ln.lstrip().startswith("#"):
                buf.append(ln.rstrip())
    return segs


def t_cs_choice_biz_no_new_vocab():
    """[CSharp型錄與業務選擇點 S5] CS-48 到 CS-75 的 22 列類別只有 API、SBR,錨點只有方法名、整個呼叫、陳述起始、運算元起始、引數;自檢程式的錨點詞表、特殊動作表、
    類別與等級表跟改動前相同;第一批 47 列的列文(整行)與 47 條規則段(依 id 切段、整行註解不算、段尾空白與 --- 去掉)的 sha256 跟實作第一步釘下的相同。
    判準來源:計劃預期值表 S5 兩列、條款 S5、範圍 2「逐位元組相同怎麼比」。
    翻紅釘:改第一批任一列一個字 → 列文釘值那條紅;改第一批規則一個字 → 規則段那條紅;詞表加一個錨點 → 詞表那條紅;新列用「運算子」錨點 → 錨點那條紅。"""
    import hashlib
    m, t = _cse_tables()
    mod, why = m._kt_pack_check()
    assert mod is not None, why
    cat, pack, _b2 = _csb_paths()
    new = [r for r in t["choice"] if 48 <= _csb_num(r["id"]) <= 75]
    check("S5 CS-48 到 CS-75 有 22 列,類別只有 API、SBR", len(new) == 22 and {r["category"] for r in new} <= {"API", "SBR"},
          f"{len(new)} {sorted({r['category'] for r in new})}")
    check("S5 CS-48 到 CS-75 的錨點只有方法名、整個呼叫、陳述起始、運算元起始、引數",
          len(new) == 22 and {r["anchor"] for r in new} <= {"方法名", "整個呼叫", "陳述起始", "運算元起始", "引數"}, str(sorted({r["anchor"] for r in new})))
    check("S5 自檢程式的錨點詞表跟改動前相同", mod.CHOICE_ANCHORS == ("運算子", "運算元起始", "陳述起始", "方法名", "安全呼叫符", "引數", "整個呼叫")
          and mod.CHOICE_ANCHORS_MORE == ("條件存取符",), str((mod.CHOICE_ANCHORS, mod.CHOICE_ANCHORS_MORE)))
    check("S5 自檢程式的特殊動作表跟改動前相同", mod.CHOICE_SPECIALS == {"(刪掉)": "delete", "(拿掉呼叫)": "drop_call"}, str(mod.CHOICE_SPECIALS))
    check("S5 自檢程式的類別詞表與等級表只有 Kotlin 第四批加的 RET 跟改動前不同", mod.CHOICE_CATEGORIES == ("AOR", "LCR", "ROR", "UOI", "SBR", "API", "NUL", "RET")
          and mod.CHOICE_TIERS == {"API": 1, "NUL": 2, "SBR": 2, "RET": 2, "AOR": 3, "ROR": 3, "LCR": 3, "UOI": 3}, str((mod.CHOICE_CATEGORIES, mod.CHOICE_TIERS)))
    text = cat.read_text(encoding="utf-8")
    got_rows = {}
    for ln in text.split("\n"):
        mm = _re_mod.match(r"^\| (CS-(\d+)) \|", ln)
        if mm and int(mm.group(2)) <= 47:
            got_rows[mm.group(1)] = hashlib.sha256(ln.encode("utf-8")).hexdigest()[:16]
    diff = sorted((k for k in set(got_rows) | set(_CSB_S5_ROWS) if got_rows.get(k) != _CSB_S5_ROWS.get(k)), key=_csb_num)
    check("S5 第一批 CS-1 到 CS-47 的列文跟實作第一步釘下的 sha256 相同(47 列)", not diff and len(got_rows) == 47, str(diff))
    segs = {k: v for k, v in _csb_segs(pack).items() if k.startswith("CS-") and _csb_num(k) <= 47}
    diff = sorted((k for k in set(segs) | set(_CSB_S5_SEGS) if segs.get(k) != _CSB_S5_SEGS.get(k)), key=_csb_num)
    check("S5 第一批 47 條規則段(規則檔與內容)跟實作第一步釘下的 sha256 相同", not diff and len(segs) == 47, str([(k, segs.get(k), _CSB_S5_SEGS.get(k)) for k in diff])[:500])


def t_cs_choice_biz_expr_body():
    """[CSharp型錄與業務選擇點 S6] 運算式本體收窄與 CS-53 接收者收窄:大括號區塊唯一一句的 `(await http.GetAsync(u)).`、`Send().`、`x.Send().Result.`、`(await t).Resp.`
    接 EnsureSuccessStatusCode(); 不中 CS-53,`r.` 與 `x.Resp.` 中;回傳 void 的運算式本體、lambda 本體、欄位 lambda 不中 CS-52、CS-55,接收者是呼叫的運算式本體照中;
    CS-52、CS-55 各自的運算式本體與 lambda 本體排除逐道拿掉各報 1 個問題、兩條的運算式本體同時拿掉報 2 個,CS-53 的接收者限定拿掉也報問題。
    判準來源:計劃預期值表 S6 十列與條款 S6。翻紅釘:排除任一道拿掉 → 對應的「不中」與改壞那條紅;CS-53 限定少排 await → `(await t).Resp.` 那條紅。"""
    m, _t = _cse_tables()
    mod, why = m._kt_pack_check()
    assert mod is not None, why
    sg = _ktpack_sg()
    if not sg:
        raise _SrcOnly("沒驗到:本機沒裝 ast-grep,S6 略過")
    stmts = ("(await http.GetAsync(u)).EnsureSuccessStatusCode();", "Send().EnsureSuccessStatusCode();", "x.Send().Result.EnsureSuccessStatusCode();",
             "(await t).Resp.EnsureSuccessStatusCode();", "r.EnsureSuccessStatusCode();", "x.Resp.EnsureSuccessStatusCode();")
    src = _cs_wrap("".join(f"        if (ok) {{ {s} }}\n" for s in stmts))
    scan = _cse_real_scan(m, src)
    for k, s in enumerate(stmts):
        has = ("CS-53", 7 + k) in _csb_new_hits(scan["choice"])
        want = k >= 4
        check(f"S6 大括號區塊唯一一句 `{s}`:{'中' if want else '不中'} CS-53", has == want, str(_csb_new_hits(scan["choice"])))
    members = (("void Verify(HttpResponseMessage r) => r.EnsureSuccessStatusCode();", "CS-52", False),
               ("Action<HttpResponseMessage> Verifier() => r => r.EnsureSuccessStatusCode();", "CS-52", False),
               ("void AddDefaults(IHttpClientBuilder b) => b.AddStandardResilienceHandler();", "CS-55", False),
               ("Action<IHttpClientBuilder> f = b => b.AddStandardResilienceHandler();", "CS-55", False),
               ("void Check() => Send().EnsureSuccessStatusCode();", "CS-52", True),
               ("void AddPay(IServiceCollection s) => s.AddHttpClient<Pay>().AddStandardResilienceHandler();", "CS-55", True))
    src = "namespace App;\n\npublic class W\n{\n" + "".join(f"    {s}\n" for s, _r, _w in members) + "}\n"
    scan = _cse_real_scan(m, src)
    for k, (s, rid, want) in enumerate(members):
        has = (rid, 5 + k) in _csb_new_hits(scan["choice"])
        check(f"S6 `{s}`:{'中' if want else '不中'} {rid}", has == want, str(_csb_new_hits(scan["choice"])))
    _cat, _pack, _b2 = _csb_paths()
    ids = mod.choice_rule_ids(_pack / "rules-choice") or {}
    check("S6 規則包有 CS-52、CS-55(api.yml)與 CS-53(sbr.yml)", (ids.get("CS-52"), ids.get("CS-55"), ids.get("CS-53")) == ("api.yml", "api.yml", "sbr.yml"),
          str((ids.get("CS-52"), ids.get("CS-55"), ids.get("CS-53"))))
    if (ids.get("CS-52"), ids.get("CS-55"), ids.get("CS-53")) != ("api.yml", "api.yml", "sbr.yml"):
        return
    arrow, lam = "- not: {inside: {kind: arrow_expression_clause}}", "- not: {inside: {kind: lambda_expression, field: body}}"
    for label, edits, want in (("CS-52 的運算式本體排除", [("CS-52", arrow)], 1), ("CS-52 的 lambda 本體排除", [("CS-52", lam)], 1),
                               ("CS-55 的運算式本體排除", [("CS-55", arrow)], 1), ("CS-55 的 lambda 本體排除", [("CS-55", lam)], 1),
                               ("CS-52 與 CS-55 的運算式本體排除", [("CS-52", arrow), ("CS-55", arrow)], 2)):
        tmp, c2, p2 = _css_pack_copy()
        try:
            for rid, ln in edits:
                _csb_rule_edit(p2, "api.yml", rid, _csb_drop_line(ln))
            _tb, pr = mod.choice_pack_problems(sg, c2, p2, **_csb_kw(m))
            check(f"S6 拿掉{label}:自檢報 {want} 個問題(都是那幾列)", len(pr) == want and all(a in {r for r, _l in edits} for a, _b in pr), str(pr)[:400])
        finally:
            _ck_cleanup(tmp)
    tmp, c2, p2 = _css_pack_copy()
    try:
        _csb_rule_edit(p2, "sbr.yml", "CS-53", lambda d: d[:d.index("\nconstraints:")] if "\nconstraints:" in d else d)
        _tb, pr = mod.choice_pack_problems(sg, c2, p2, **_csb_kw(m))
        check("S6 拿掉 CS-53 的接收者限定(constraints 那一段):自檢報問題(不該中的被命中,都是 CS-53)", len(pr) >= 1 and all(a == "CS-53" for a, _b in pr), str(pr)[:400])
    finally:
        _ck_cleanup(tmp)


# S9 預期值表各列:(探針原路徑, 改動行, 挑到的列號, 樣板, 套完後被換掉的起始行, 換掉幾行, 換成的文字, w44 實跑的 new_sha)
# 套完的文字照卷證 evidence/w44-out/b-<探針>-picks.jsonl 那一行的 old/new(old 是原檔第 a 行起 n 行)
_CSB_S9 = (
    ("src/Biz/Query.cs", 13, "CS-48", "drop_call", 11, 4, "        db.Orders.AsNoTracking()\n            .Include(o => o.Lines)\n            .FirstAsync(o => o.Id == id);",
     "86ff79f3e0748e12"),
    ("src/Biz/Query.cs", 42, "CS-50", "FirstAsync", 40, 4,
     "    public Task<Coupon?> FindCoupon(string code) =>\n        db.Coupons.OrderBy(c => c.Seq)\n            .FirstAsync(c => c.Code == code);\n", "de9f1fd1cfb9664c"),
    ("src/Biz/Query2.cs", 13, "CS-50", "SingleOrDefaultAsync", 11, 4,
     "    public Task<Coupon?> CouponForCart(string code) =>\n        db.Coupons.OrderBy(c => c.Seq)\n            .SingleOrDefaultAsync(c => c.Code == code);\n",
     "5ff4b587117aea2a"),
    ("src/Biz/Query.cs", 53, "CS-51", "SingleOrDefaultAsync", 52, 2, "        var o = await db.Orders\n            .SingleOrDefaultAsync(x => x.ExternalRef == externalRef);",
     "6bcaf0a9e9010537"),
    ("src/Biz/Query.cs", 61, "CS-51", "FirstAsync", 60, 2, "        var order = await db.Orders\n            .FirstAsync(x => x.ExternalRef == externalRef);", "0c95265824606711"),
    ("src/Res/Rs.cs", 25, "CS-52", "drop_call", 24, 2, '        await (await http.GetAsync("/price/" + sku, ct))', "77ee350b9a453fe4"),
    ("src/Res/Rs.cs", 19, "CS-53", "delete", 19, 1, "            ", "05a8475feebbfea6"),
    ("src/Res/Rs.cs", 94, "CS-54", "delete", 94, 1, "                ", "38113c36d1f8eb35"),
    ("src/Res/Rs.cs", 103, "CS-55", "drop_call", 102, 2, "            .ConfigurePrimaryHttpMessageHandler(primary);", "6d8e81b99a02e44c"),
    ("src/Res/Rs.cs", 110, "CS-56", "1", 110, 1, "                options.Retry.MaxRetryAttempts = 1;", "ae4532af5f8d5ca7"),
    ("src/AuthApp/ReportsController.cs", 15, "CS-58", "delete", 15, 1, "    [Authorize]", "8dfbd709c520ad99"),
    ("src/Biz/Money.cs", 8, "CS-59", "decimal.Round($A, $B)", 8, 1, "        decimal.Round(amount / 30m, 0);", "dd33ce91f657b56a"),
    ("src/Biz/Money.cs", 32, "CS-60", "InvariantCulture", 32, 1, '        amount.ToString("N2", CultureInfo.InvariantCulture);', "4467c44339533e64"),
    ("src/Biz/Tx.cs", 60, "CS-61", "Required", 60, 1, "            TransactionScopeOption.Required);", "7c0729707920ffac"),
    ("src/Biz/Tx.cs", 78, "CS-62", "RequiresNew", 77, 2, "        using var inner = new TransactionScope(\n            TransactionScopeOption.RequiresNew);", "4a9cb89267b94bfc"),
    ("src/Biz/Tx.cs", 88, "CS-63", "Required", 88, 1, "            TransactionScopeOption.Required))", "e1e5d11c1d55e565"),
    ("src/Biz/Query.cs", 25, "CS-64", "drop_call", 23, 3, "    public Task<Order> GetWithLines(int id) =>\n        db.Orders.AsNoTracking()", "0848eceaa759014a"),
    ("src/Biz/Query.cs", 36, "CS-65", "drop_call", 35, 2, "        db.Orders", "c4ee77c92ce63521"),
    ("src/Biz/Query.cs", 73, "CS-67", "FirstOrDefaultAsync", 71, 4,
     "    public Task<Order> LatestOf(int customerId) =>\n        db.Orders.OrderByDescending(o => o.Id)\n            .FirstOrDefaultAsync(n => n.CustomerId == customerId);\n",
     "1c9983e4da898797"),
    ("src/Biz/Query.cs", 78, "CS-67", "SingleAsync", 76, 4,
     "    public Task<Order> LatestForSupport(int customerId) =>\n        db.Orders.OrderByDescending(o => o.Id)\n            .SingleAsync(n => n.CustomerId == customerId);\n",
     "8d1a55fe24795b2a"),
    ("src/Biz/Query.cs", 82, "CS-68", "SingleAsync", 80, 4,
     "    public Task<Account?> FindByEmail(string email) =>\n        db.Accounts\n            .SingleAsync(a => a.Email == email);\n", "54e2c18616abc033"),
    ("src/Biz/Query2.cs", 48, "CS-68", "FirstOrDefaultAsync", 46, 4,
     "    public Task<Account?> AccountForCheckout(string email) =>\n        db.Accounts\n            .FirstOrDefaultAsync(a => a.Email == email);\n", "65beb4f4fabc16ce"),
    ("src/Biz/Model.cs", 98, "CS-72", "delete", 98, 1, "        ", "8b6fa01313ce51af"),
    ("src/Biz/Money.cs", 15, "CS-73", "Math.Round($A, $B)", 15, 1, "        Math.Round(amount / 30m, 0);", "80706a1cd052b02d"),
    ("src/Biz/Money.cs", 34, "CS-74", "CurrentCulture", 34, 1, '        amount.ToString("N2", CultureInfo.CurrentCulture);', "6a949cc8f010d0b6"),
    ("src/Biz/Money.cs", 22, "CS-75", "AwayFromZero", 22, 1, "        Math.Round(units / 12m, MidpointRounding.AwayFromZero);", "618571db96d75b86"),
)


def t_cs_choice_biz_edits():
    """[CSharp型錄與業務選擇點 S9] 8 支探針原檔(測試總檔裡的字串常數、相對路徑用探針原路徑)交給對單一檔案列選擇點的那一層(_choice_file_points)與套用:
    預期值表 S9 各列挑到的列號、樣板、套完的整份文字、new_sha 跟 w44 實跑相同,22 列每列至少一個候選;換行的鏈式寫法把錨點行算在方法名那一行(鏈的第一行不挑那一列);
    呼叫自己是一整句、接收者不是另一個呼叫時那一列不產生候選。判準來源:計劃預期值表 S9 二十六列、條款 S9。
    翻紅釘:改一列的列號 → 那一列的列號那條紅;套用把整條鏈刪掉 → 套完文字那條紅;路徑換成 samples/ 底下 → 全部沒候選。"""
    m, t = _cse_tables()
    if not _ktpack_sg():
        raise _SrcOnly("沒驗到:本機沒裝 ast-grep,S9 真掃略過")
    scans = {rel: _cse_real_scan(m, src) for rel, src in _CSB_PROBES.items()}
    seen = set()
    for rel, ln, rid, tpl, a, n, new_text, sha in _CSB_S9:
        src = _CSB_PROBES[rel]
        got = _csb_pick(m, t, src, scans[rel], rel, ln)
        lines = src.split("\n")
        want_full = "\n".join(lines[:a - 1] + new_text.split("\n") + lines[a - 1 + n:])
        ok = got is not None and got[:2] == (rid, tpl) and got[2] == want_full and got[3] == sha
        if ok:
            seen.add(rid)
        check(f"S9 {rel} 第 {ln} 行(`{lines[ln - 1].strip()[:60]}`):挑 {rid}、樣板 {tpl},套完的文字與 new_sha 照 w44",
              ok, str(got[:2] + (got[3],) if got else None) + ("" if not got or got[2] == want_full else " 套完文字不同"))
    check("S9 22 列每一列至少產生一個候選", seen == set(_CSB_NEW), str(sorted(set(_CSB_NEW) - seen, key=_csb_num)))
    q = _CSB_PROBES["src/Biz/Query.cs"]
    first = _csb_pick(m, t, q, scans["src/Biz/Query.cs"], "src/Biz/Query.cs", 11)
    check("S9 換行的鏈式寫法:Query.cs 鏈的第一行(第 11 行 `db.Orders.AsNoTracking()`)不挑 CS-48(錨點行在 .ThenInclude 那一行)",
          q.split("\n")[10].strip() == "db.Orders.AsNoTracking()" and (first is None or "CS-48" not in first[4]), str(first and first[4]))
    body = ("        q.IgnoreQueryFilters();\n        q.ThenInclude(l => l.P);\n        q.Include(o => o.L);\n        b.AddStandardResilienceHandler();\n"
            "        resp.EnsureSuccessStatusCode();\n        go();\n")
    src = _cs_wrap(body)
    scan = _cse_real_scan(m, src)
    for k, rid in enumerate(("CS-65", "CS-48", "CS-64", "CS-55", "CS-52")):
        got = _csb_pick(m, t, src, scan, _CS_MAIN, 7 + k)
        check(f"S9 呼叫自己是一整句、接收者不是呼叫(`{body.split(chr(10))[k].strip()}`):不產生 {rid} 的候選",
              got is None or rid not in got[4], str(got and got[4]))


def t_cs_choice_biz_pick_stable():
    """[CSharp型錄與業務選擇點 S10] `var a = db.Orders.Include(o => o.Lines).First(o => o.Id == id);` 挑 CS-64(拿掉 Include)、不挑 CS-19;
    `var a2 = await db.Orders.OrderBy(o => o.Seq).FirstOrDefaultAsync(o => o.Id == id);` 挑 CS-27;六個入口(列出選擇點、跑壞法、推送前判定、放行、
    存活判讀材料、人裁指定選擇點)對 CS-64 那一行挑到同一個壞法;同一份 Kotlin 改動的挑法跟實作第一步釘下的相同。判準來源:計劃預期值表 S10 兩列、條款 S10。
    翻紅釘:同一級改成洗牌不比左右 → CS-64 那條可能紅;某個入口不走真表 → 六個入口那條紅;動到 Kotlin 型錄或挑法 → Kotlin 釘值那條紅。"""
    m, t = _cse_tables()
    if not _ktpack_sg():
        raise _SrcOnly("沒驗到:本機沒裝 ast-grep,S10 略過")
    src = _cs_wrap("        var a = db.Orders.Include(o => o.Lines).First(o => o.Id == id);\n"
                   "        var a2 = await db.Orders.OrderBy(o => o.Seq).FirstOrDefaultAsync(o => o.Id == id);\n")
    scan = _cse_real_scan(m, src)
    on7, on8 = sorted({h["rule"] for h in scan["choice"] if h["line"] == 7}), sorted({h["rule"] for h in scan["choice"] if h["line"] == 8})
    check("S10 兩行都有新舊兩列同時命中(第 7 行 CS-19 與 CS-64、第 8 行 CS-27 與 CS-50)", {"CS-19", "CS-64"} <= set(on7) and {"CS-27", "CS-50"} <= set(on8),
          f"{on7} {on8}")
    g7, g8 = _csb_pick(m, t, src, scan, _CS_MAIN, 7), _csb_pick(m, t, src, scan, _CS_MAIN, 8)
    check("S10 `….Include(o => o.Lines).First(…)`:挑 CS-64、拿掉 Include → `var a = db.Orders.First(o => o.Id == id);`(不挑 CS-19)",
          g7 is not None and g7[:2] == ("CS-64", "drop_call") and g7[2].split("\n")[6].strip() == "var a = db.Orders.First(o => o.Id == id);", str(g7 and g7[:2]))
    check("S10 `….OrderBy(o => o.Seq).FirstOrDefaultAsync(…)`:挑 CS-27(換成 OrderByDescending),CS-50 挑不到",
          g8 is not None and g8[:2] == ("CS-27", "OrderByDescending"), str(g8 and g8[:2]))
    roots = []
    try:
        root = _cs_repo({_CS_MAIN: src}, homes=(_CS_MAIN,))
        fake = _cs_fake_sg({src: scan["choice"]})
        roots += [root, fake]
        real = {"_kt_pack_check": m._kt_pack_check, "_choice_pack_cfg": m._choice_pack_cfg}
        env = {"LUMOS_CS_CATALOG": str(_csb_paths()[0])}
        got = []
        for name, fn in _cs_entries(root, _CS_MAIN, 7):
            (r, _o, e, _f) = _cs_run(root, fake, fn, env=env, patch=real)
            nn = _cs_entry_norm(r)
            sha = None
            if isinstance(nn, list):
                sha = next((x[3] for x in nn if x[:2] == (_CS_MAIN, 7)), None)
            elif isinstance(nn, tuple) and nn and nn[0] == "waive":
                sha = "waive:" + str(nn[3])
            got.append((name, sha, e[-200:] if sha is None else ""))
        res = _cs_run(root, fake, lambda mm: mm._choice_compute(Path(root), *_cs_rng(root), None, langs=("csharp",)), env=env, patch=real)[0]
        x7 = _choice_line(res, 7, _CS_MAIN)
        want = ((x7 or {}).get("mutant") or {}).get("identity", {}).get("new_sha")
        fp = m._choice_fp(_CS_MAIN, src.split("\n"), 7)
        shas = [s if not str(s).startswith("waive:") else (want if s == "waive:" + fp else s) for _n, s, _e in got]
        check("S10 用真的 C# 型錄:六個入口對 CS-64 那一行算出同一個壞法(new_sha 相同;放行比行指紋),而且就是 CS-64",
              want and g7 is not None and want == g7[3] and ((x7 or {}).get("mutant") or {}).get("row") == "CS-64" and len(got) == 6 and all(s == want for s in shas), f"want={want} {got}")
    finally:
        _ck_cleanup(*roots)
    mk, kt = _choice_tables_ip()
    ksrc = _choice_wrap(_CSB_KT_BODY)
    ks, _v, bad = mk._choice_scan(Path(_REPO_ROOT_FOR_CS), {"a.kt": ksrc}, 120)
    kgot = []
    for p in mk._choice_file_points(_CHOICE_MAIN, ksrc, list(range(5, 10)), ks["a.kt"], kt):
        mu = p["mutant"] or {}
        kgot.append((p["line"], p["status"], mu.get("row"), mu.get("template"), (mu.get("identity") or {}).get("new_sha")))
    check("S10 同一份 Kotlin 改動(五行)的挑法跟實作第一步釘下的相同", not bad and kgot == _CSB_KT_PIN, str(kgot))


def t_cs_situations_content_only():
    """[CSharp型錄與業務選擇點 S12] C# 型錄〈情境決策表〉:check.py 的 dt_table 讀得出 16 列、D-1 到 D-16 連號、問題 0 個;每列觸發字「(無)」、證據樣式
    「主:(無);例外:(無)」、來源含 https://、對應檢查是 —;在〈選擇點表〉之前;有「情境決策表列數:16」;SKILL.md 不含 16 種的內容;選擇點表「對應決策表」欄
    第一批都是 —、CS-48 起是 — 或存在的 D- 列號;改動只有 .cs 時情境題段落 0 段。判準來源:計劃預期值表 S12 兩列、條款 S12。
    翻紅釘:少一列或跳號 → 連號那條紅;某列觸發字寫了字 → 觸發字那條紅;SKILL.md 抄進表 → 單一來源那條紅;對應決策表指到不存在的 D- → 那條紅。"""
    m, t = _cse_tables()
    mod, why = m._kt_pack_check()
    assert mod is not None, why
    cat, _pack, _b2 = _csb_paths()
    text = cat.read_text(encoding="utf-8")
    rows, probs = mod.dt_table(text)
    ids = [r["id"] for r in rows]
    check("S12 dt_table 讀 C# 型錄:16 列、D-1 到 D-16 連號、問題 0 個", ids == [f"D-{k}" for k in range(1, 17)] and probs == [], f"{ids} {probs[:3]}")
    hdr, cells, _p = mod.section_table(text, "情境決策表", mod._DT_ROW_RE, mod._DT_HEADER, "決策表", "<決策表>")
    raw = [{name: c[i] for name, i in hdr.items()} for _d, c in cells] if hdr else []
    check("S12 每列觸發字是「(無)」、證據樣式「主:(無);例外:(無)」", len(raw) == 16 and all(r["觸發字"] == "(無)" and mod._norm(r["證據樣式"]).replace(" ", "")
                                                                        == "主:(無);例外:(無)" for r in raw), str([r.get("觸發字") for r in raw])[:200])
    check("S12 每列來源含 https://、對應檢查是 —", len(raw) == 16 and all("https://" in r["來源"] and r["對應檢查"] == "—" for r in raw), "")
    i_dt, i_ch = text.find("\n## 情境決策表"), text.find("\n## 選擇點表")
    check("S12 〈情境決策表〉在〈選擇點表〉之前,有「情境決策表列數:16」", 0 <= i_dt < i_ch and "情境決策表列數:16" in text, f"{i_dt} {i_ch}")
    skill = (cat.parent / "SKILL.md").read_text(encoding="utf-8")
    check("S12 SKILL.md 不含 16 種的內容(沒有情境決策表的表頭與 D- 資料列)", "| 列編號 |" not in skill and not _re_mod.search(r"(?m)^\|\s*D-\d+\s*\|", skill), "")
    dts = set(ids)
    bad = [(r["id"], r["dt"]) for r in t["choice"] if (_csb_num(r["id"]) <= 47 and r["dt"] != "—")
           or (_csb_num(r["id"]) >= 48 and r["dt"] != "—" and not all(x in dts for x in _re_mod.split(r"[、,，\s]+", r["dt"].strip()) if x))]
    check("S12 選擇點表「對應決策表」欄:第一批都是 —、CS-48 起是 — 或存在的 D- 列號", not bad and len(t["choice"]) == 114, str(bad)[:300])
    roots = []
    try:
        cs_src, _hits = _cs_cmp(1)
        root = _cs_repo({_CS_MAIN: cs_src}, homes=(_CS_MAIN,))
        roots.append(root)
        check("S12 改動只有一支 .cs:情境題段落 0 段", m._kt_sit_hunks(Path(root), "main..HEAD") == {}, "")
    finally:
        _ck_cleanup(*roots)
