# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_choice_batch4:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821


# ═══ 選擇點表第四批(Projects/選擇點表第四批常用語法_計劃)═══
# 判準來源:計劃〈預期值表〉S1–S7、S9、S10 各列(輸入照抄、預期照抄)。做法同第二、三、五批:S1–S4 測 lumos 這一側(錨點、編輯、選行),
# 規則文字寫在測試裡、列是合成的(不讀真型錄、不讀真規則,撤列不會讓它們紅);真規則該不該命中由 S5 讀真規則與真樣本核對。
_CB4_SKIP = "本機沒有 ast-grep,真掃描那半跳過;CI 裝了 0.51.1 會跑預期值表逐列"
_CB4_KINDS = ("additive_expression as_expression bin_literal boolean_literal call_expression character_literal check_expression comparison_expression "
              "conjunction_expression disjunction_expression elvis_expression equality_expression hex_literal if_expression indexing_expression "
              "infix_expression integer_literal long_literal multiplicative_expression navigation_expression null_literal parenthesized_expression "
              "postfix_expression prefix_expression range_expression real_literal simple_identifier string_literal this_expression try_expression "
              "unsigned_literal when_expression").split()
_CB4_FN_STOP = "{any: [{kind: function_declaration}, {kind: anonymous_function}, {kind: getter}, {kind: setter}]}"

_CB4_SETS = ("C-74", "C-75", "C-76")


def _cb4_ret_rule(rid, kind, ty, lit, makers=""):
    """回傳值換成預設值那六列的測試用規則:kind、ty 是宣告的回傳型別節點與樣式;不收的預設值寫成 lit(整段文字),
    集合那三列改給 makers(建空集合的名稱清單,括號裡沒有引數才算)。"""
    skip = (f"{{all: [{{has: {{regex: '^((java\\.util|kotlin\\.collections)\\.)?({makers})$'}}}}, {{has: {{kind: call_suffix, not: {{has: {{kind: annotated_lambda}}}}, has: {{kind: value_arguments, not: {{has: {{kind: value_argument}}}}}}}}}}]}}"
            if makers else f"{{regex: '{lit}'}}")
    kinds = ", ".join(f"{{kind: {k}}}" for k in _CB4_KINDS)
    fn = f"{{kind: function_declaration, has: {{kind: {kind}, regex: '{ty}'}}}}"
    return (f"id: {rid}\nlanguage: kotlin\nutils:\n  fn: {fn}\nrule:\n  any: [{kinds}]\n  all:\n    - not: {skip}\n    - any:\n"
            f"        - inside: {{kind: jump_expression, regex: '^return[^@\\w]', inside: {{stopBy: {_CB4_FN_STOP}, matches: fn}}}}\n"
            "        - inside: {kind: function_body, inside: {matches: fn}}\n")


def _cb4_jump_rule(rid, brace):
    """跳出兩列的測試用規則:brace 是大括號那一列。"""
    def at(what):
        up = f"inside: {{kind: control_structure_body, inside: {{matches: {what}}}}}"
        return f"inside: {{kind: statements, {up}}}" if brace else up
    loops = "{any: [{kind: for_statement}, {kind: while_statement}, {kind: do_while_statement}]}"
    return (f"id: {rid}\nlanguage: kotlin\nutils:\n  code: {{not: {{any: [{{kind: line_comment}}, {{kind: multiline_comment}}]}}}}\n"
            "  early:\n    kind: if_expression\n    inside: {kind: statements}\n    not:\n      any:\n        - has: {regex: '^else$'}\n"
            "        - has: {field: condition, regex: '\\bnull\\b|!|\\bisNullOr(Empty|Blank)\\b'}\n"
            "  last: {all: [{matches: early}, {nthChild: {position: 1, reverse: true, ofRule: {matches: code}}}]}\n"
            f"  loop: {{all: [{{matches: last}}, {{inside: {{kind: statements, inside: {{kind: control_structure_body, inside: {loops}}}}}}}]}}\n"
            "  fun: {all: [{matches: last}, {inside: {kind: statements, inside: {kind: function_body}}}]}\n"
            "  own: {kind: lambda_literal, inside: {kind: annotated_lambda, not: {has: {kind: label}}, inside: {kind: call_suffix, inside: {kind: call_expression,\n"
            "    any: [{has: {kind: simple_identifier, pattern: $L}},\n"
            "      {has: {kind: navigation_expression, has: {kind: navigation_suffix, has: {kind: simple_identifier, pattern: $L}}}}]}}}}\n"
            "  lam: {all: [{matches: last}, {inside: {kind: statements, inside: {matches: own}}}]}\n"
            f"rule:\n  kind: jump_expression\n  all:\n    - not: {{regex: '^throw'}}\n    - {at('early')}\n"
            f"    - not: {{all: [{{regex: '^continue$'}}, {{{at('loop')}}}]}}\n    - not: {{all: [{{regex: '^return$'}}, {{{at('fun')}}}]}}\n"
            f"    - not: {{all: [{{regex: '^return@\\w+$'}}, {{has: {{kind: label, pattern: $L}}}}, {{{at('lam')}}}]}}\n")


def _cb4_pat(rid, pat, extra=""):
    return f"id: {rid}\nlanguage: kotlin\nrule:\n  pattern: {{context: '{pat}', strictness: cst}}\n{extra}"


def _cb4_call(rid, name, empty):
    tail = ", has: {kind: call_suffix, regex: '^\\(\\s*\\)$'}" if empty else ""
    return (f"id: {rid}\nlanguage: kotlin\nrule:\n  kind: navigation_suffix\n  regex: '^(\\?\\.|\\.)\\s*{name}$'\n"
            f"  inside: {{kind: navigation_expression, inside: {{kind: call_expression{tail}}}}}\n")


_CB4_RULES = {
    "bool": _cb4_ret_rule("C-72", "user_type", "^Boolean$", "^(true|false)$"),
    "int": _cb4_ret_rule("C-73", "user_type", "^(Int|Long)$", "^-?0([xXbB]0+)?L?$"),
    "list": _cb4_ret_rule("C-74", "user_type", "^List\\s*<", "", "emptyList|listOf|mutableListOf|arrayListOf|ArrayList|LinkedList"),
    "set": _cb4_ret_rule("C-75", "user_type", "^Set\\s*<", "", "emptySet|setOf|mutableSetOf|hashSetOf|linkedSetOf|sortedSetOf|HashSet|LinkedHashSet|TreeSet"),
    "map": _cb4_ret_rule("C-76", "user_type", "^Map\\s*<", "", "emptyMap|mapOf|mutableMapOf|hashMapOf|linkedMapOf|sortedMapOf|HashMap|LinkedHashMap|TreeMap"),
    "nullable": _cb4_ret_rule("C-77", "nullable_type", "\\?$", "^null$"),
    "jump": _cb4_jump_rule("C-78", True),
    "jump1": _cb4_jump_rule("C-79", False),
    "assign": ("id: C-80\nlanguage: kotlin\nrule:\n  kind: assignment\n  all:\n    - inside: {kind: statements}\n"
               "    - not: {inside: {stopBy: end, any: [{kind: anonymous_initializer}, {kind: secondary_constructor}]}}\n"),
    "to": _cb4_pat("C-81", "$A..$B", "  not: {has: {any: [{kind: real_literal}, {kind: prefix_expression, has: {kind: real_literal}}]}}\n"),
    "less": _cb4_pat("C-82", "$A..<$B"),
    "until": _cb4_pat("C-83", "$A until $B", "  not: {has: {any: [{kind: infix_expression}, {kind: lambda_literal}]}}\n"),
    "in": _cb4_pat("C-84", "$A in $B"),
    "notin": _cb4_pat("C-85", "$A !in $B"),
    "whenin": "id: C-86\nlanguage: kotlin\nrule:\n  kind: range_test\n  not: {has: {regex: '^!$'}}\n",
    "takeIf": _cb4_call("C-87", "takeIf", False),
    "takeUnless": _cb4_call("C-88", "takeUnless", False),
    "trim": _cb4_call("C-89", "trim", True),
    "distinct": _cb4_call("C-90", "distinct", True),
    "sorted": _cb4_call("C-91", "sorted", True),
}
_CB4_ROWS = {
    "bool": _cb2_row("C-72", "RET", "運算元起始", ["true", "false"]),
    "int": _cb2_row("C-73", "RET", "運算元起始", ["0"]),
    "list": _cb2_row("C-74", "RET", "運算元起始", ["emptyList()"]),
    "set": _cb2_row("C-75", "RET", "運算元起始", ["emptySet()"]),
    "map": _cb2_row("C-76", "RET", "運算元起始", ["emptyMap()"]),
    "nullable": _cb2_row("C-77", "RET", "運算元起始", ["null"]),
    "jump": _cb2_row("C-78", "SBR", "陳述起始", special="delete"),
    "jump1": _cb2_row("C-79", "SBR", "陳述起始", ["Unit"]),
    "assign": _cb2_row("C-80", "SBR", "陳述起始", special="delete"),
    "to": _cb2_row("C-81", "ROR", "運算元起始", ["$A..<$B"]),
    "less": _cb2_row("C-82", "ROR", "運算元起始", ["$A..$B"]),
    "until": _cb2_row("C-83", "ROR", "運算元起始", ["$A..$B"]),
    "in": _cb2_row("C-84", "ROR", "運算元起始", ["$A !in $B"]),
    "notin": _cb2_row("C-85", "ROR", "運算元起始", ["$A in $B"]),
    "whenin": _cb2_row("C-86", "ROR", "運算元起始", ["!$X"]),
    "takeIf": _cb2_row("C-87", "API", "方法名", ["takeUnless"]),
    "takeUnless": _cb2_row("C-88", "API", "方法名", ["takeIf"]),
    "trim": _cb2_row("C-89", "API", "方法名", special="drop_call"),
    "distinct": _cb2_row("C-90", "API", "方法名", special="drop_call"),
    "sorted": _cb2_row("C-91", "API", "方法名", special="drop_call"),
}
_CB4_RET_KEYS = ("bool", "int", "list", "set", "map", "nullable")


def _cb4_ids(rows):
    """表裡還在的第四批列號(_CB4_IDS 跟表取交集)。"""
    return {r["id"] for r in rows} & _CB4_IDS


def _cb4_muts(src, keys):
    """用 keys 那幾條測試規則掃 src 的每一行 → {行號: (列號, 換掉後那一行去頭尾空白)}。"""
    n = len(src.split("\n"))
    out = {}
    for p in _cb_points(_CB4_RULES, src, list(range(1, n + 1)), [_CB4_ROWS[k] for k in keys], list(keys), skip=_CB4_SKIP):
        mu = p["mutant"] or {}
        if mu:
            out[p["line"]] = (mu["row"], (mu.get("identity") or {}).get("new", "").strip())
    return out


def _cb4_table(tag, keys, cases, pre="", post=""):
    """逐例核對:cases 是 (那一行的寫法, 想要的新寫法;None 是不產生,多個可接受的寫成 tuple)。每例各包在 pre、post 之間單獨掃。
    一次全部放進同一支檔、每例前後各隔一段,省掉逐例起一次 ast-grep。"""
    lines, at = [], []
    for code, _want in cases:
        lines += pre.split("\n")[:-1] if pre else []
        at.append(len(lines) + 1)
        lines += [code] + (post.split("\n")[:-1] if post else [])
    got = _cb4_muts("\n".join(lines) + "\n", keys)
    for ln, (code, want) in zip(at, cases):
        new = (got.get(ln) or (None, None))[1]
        ok = new is None if want is None else new in (want if isinstance(want, tuple) else (want,))
        check(f"{tag} `{code.strip()}` → {'不產生' if want is None else want}", ok, str(got.get(ln)))
    extra = sorted(set(got) - set(at))
    check(f"{tag} 包在外面的那幾行都沒有壞法", not extra, str([(i, got[i]) for i in extra])[:300])


def t_choice_points_batch4_return():
    """[第四批 S1] 宣告了回傳型別的函式,`return 運算式` 與運算式本體的那個運算式依型別換成 true/false、0、emptyList()、emptySet()、emptyMap()、null;
    本身就是那個預設值、帶標籤的 return、匿名函式與 getter 裡的、沒寫回傳型別的、throw 都不產生;擴充函式的接收者型別不算回傳型別。
    判準來源:計劃預期值表 S1 各列。翻紅釘:拿掉匿名函式的停點 → 匿名函式那條紅;回傳型別改成往下找任一層(has 加 stopBy: end)→ Boolean.toBit 那條紅;
    節點種類少了 postfix_expression 或 hex_literal → `m[1]!!`、`0xFF` 那兩條紅。"""
    _cb4_table("S1", _CB4_RET_KEYS, [
        ("fun a(xs: List<Int>): Boolean = xs.isNotEmpty()", ("fun a(xs: List<Int>): Boolean = true", "fun a(xs: List<Int>): Boolean = false")),
        ("fun b(xs: List<Int>): Boolean { return xs.any { it > 0 } }",
         ("fun b(xs: List<Int>): Boolean { return true }", "fun b(xs: List<Int>): Boolean { return false }")),
        ("fun c(): Boolean { return true }", None),
        ("fun total(xs: List<Int>): Int { return xs.sum() }", "fun total(xs: List<Int>): Int { return 0 }"),
        ("fun names(xs: List<String>): List<String> { return xs.map { it.trim() } }", "fun names(xs: List<String>): List<String> { return emptyList() }"),
        ("fun d(s: String?): String? { return s?.trim() }", "fun d(s: String?): String? { return null }"),
        ("fun e(s: String?): String? { return null }", None),
        ("fun Boolean.toBit(): Int { return if (this) 1 else 0 }", "fun Boolean.toBit(): Int { return 0 }"),
        ("fun f() = 1", None),
        ("fun ids(xs: List<Int>): Set<Int> { return xs.toSet() }", "fun ids(xs: List<Int>): Set<Int> { return emptySet() }"),
        ("fun idx(xs: List<Int>): Map<Int, Int> { return xs.associateWith { it } }", "fun idx(xs: List<Int>): Map<Int, Int> { return emptyMap() }"),
        ("fun big(): Long { return 5L }", "fun big(): Long { return 0 }"), ("fun zero(): Long { return 0L }", None),
        ("fun at(m: Map<Int, Int>): Int { return m[1]!! }", "fun at(m: Map<Int, Int>): Int { return 0 }"),
        ("fun hex(): Int { return 0xFF }", "fun hex(): Int { return 0 }"),
        ("fun flag(): Boolean? { return false }", "fun flag(): Boolean? { return null }"),
        ("fun rate(): Double? { return 1.5 }", "fun rate(): Double? { return null }"),
        ("fun mark(): Char? { return 'x' }", "fun mark(): Char? { return null }"),
        ("fun none(): List<Int> { return emptyList<Int>() }", None), ("fun none2(): List<Int> { return mutableListOf() }", None),
        ("fun none3(): Set<Int> { return mutableSetOf() }", None), ("fun none4(): Map<Int, Int> { return mutableMapOf() }", None),
        ("fun one(): List<Int> { return mutableListOf(1) }", "fun one(): List<Int> { return emptyList() }"),
        ("fun z(): Int { return 0x0 }", None),
        ("fun outer(): Int { val o = object { val s: String get() = \"a\" }; return 1 }",
         "fun outer(): Int { val o = object { val s: String get() = \"a\" }; return 0 }"),
        ("fun boom(): Boolean { throw IllegalStateException() }", None),
    ])
    src = ("fun h(xs: List<Int>): Boolean {\n    val g = fun(): Boolean { return xs.isEmpty() }\n    xs.forEach { return@forEach }\n"
           "    val k = xs.map { return@map it > 1 }\n    return check(g, k)\n}\n")
    got = _cb4_muts(src, _CB4_RET_KEYS)
    check("S1 回傳 Boolean 的函式裡:匿名函式的 return、帶標籤的 return 不產生,只有最後那個 return 產生",
          set(got) == {5} and got[5][1] in ("return true", "return false"), str(got))


def t_choice_points_batch4_jump():
    """[第四批 S2] 早退 if 裡的 break、continue、return、return@標籤、return 值:大括號裡刪掉、不帶大括號換成 Unit;條件有 null、`!` 開頭記號、
    isNullOrEmpty/isNullOrBlank、有 else、`?: return`、catch 與 when 分支裡的、throw、「跳了等於沒跳」的都不產生。
    判準來源:計劃預期值表 S2 各列。翻紅釘:拿掉條件排除 → `x == null` 那幾條紅;拿掉「跳了等於沒跳」 → save 與迴圈尾 continue 紅;
    數最後一個陳述時把註解算進去 → `// 收工` 那條紅;條件排除改看整個 if 的字 → `return null` 那條紅;不比標籤是不是指這一層 → `return@launch` 那兩條紅。"""
    keys = ("jump", "jump1")
    pre, post = "fun t(xs: List<Int>, c: Boolean, n: Int, x: Int?, s: String?): Int? {\n", "    log()\n    return n\n}\n"
    _cb4_table("S2", keys, [
        ("    for (x in xs) { count++; if (x > 10) break }", "for (x in xs) { count++; if (x > 10) Unit }"),
        ("    for (x in xs) { if (x < 0) { count--; break } }", "for (x in xs) { if (x < 0) { count--;  } }"),
        ("    if (c) { log(); return }", "if (c) { log();  }"),
        ("    if (n > 100) return 100", "if (n > 100) Unit"), ("    if (n > 100) return null", "if (n > 100) Unit"),
        ("    if (n < 0) { log(); return 0 }", "if (n < 0) { log();  }"),
        ("    for (x in xs) { if (x == null) continue; log() }", None), ("    if (s.isNullOrEmpty()) return", None),
        ("    if (s.isNullOrBlank()) return", None), ("    if (s == null) { log(); return }", None),
        ("    for (x in xs) { if (x != null) { use(x); continue }; log() }", None), ("    if (x !is Int) return", None), ("    if (!c) return", None),
        ("    if (x == 3) return else count = 1", None), ("    val v = s ?: return", None),
        ("    while (c) { step(); continue }", None), ("    s.let { log(); return@let }", None),
        ("    val d = try { load() } catch (e: Exception) { log(); return }", None), ("    when { x > 3 -> { log(); return } }", None),
        ("    if (n < 0) throw IllegalStateException()", None), ("    if (n < 0) { log(); throw IllegalStateException() }", None),
        ("    for (x in xs) { if (x > 0) { n++; continue } }", None), ("    for (x in xs) { n++; if (x > 0) continue }", None),
        ("    for (x in xs) { if (x > 0) { n++; continue }; log() }", "for (x in xs) { if (x > 0) { n++;  }; log() }"),
        ("    for (x in xs) { n++; if (x > 9) return }", "for (x in xs) { n++; if (x > 9) Unit }"),
        ("    xs.forEach { if (it == 1) { log(); return@forEach }; log() }", "xs.forEach { if (it == 1) { log();  }; log() }"),
        ("    xs.forEach { log(); if (it == 1) return@forEach }", None),
        ("    for (x in xs) { if (x > 3) continue; log() }", "for (x in xs) { if (x > 3) Unit; log() }"),
        ("    xs.forEach { if (it == 2) return@forEach; log() }", "xs.forEach { if (it == 2) Unit; log() }"),
        ("    scope.launch { xs.forEach { if (it == 3) return@launch }; log() }", "scope.launch { xs.forEach { if (it == 3) Unit }; log() }"),
        ("    scope.launch { xs.forEach { if (it == 3) { log(); return@launch } }; log() }", "scope.launch { xs.forEach { if (it == 3) { log();  } }; log() }"),
        ("    scope.launch(ctx) { if (n == 5) return@launch }", None),
    ], pre, post)
    _cb4_table("S2", keys, [
        ("fun save(bad: Boolean) { write(); if (bad) { log(); return } }", None),
        ("fun hasAny(xs: List<Int>): Boolean { return xs.isNotEmpty() }", None), ("fun last() { log(); return }", None),
    ])
    got = _cb4_muts("fun save(bad: Boolean) {\n    write()\n    if (bad) return // 收工\n    // 收工\n}\n", keys)
    check("S2 函式最後的 `if (bad) return // 收工`(後面只有註解)→ 不產生", got == {}, str(got))


def t_choice_points_batch4_range_in():
    """[第四批 S3] `0..n` ↔ `0..<n`、`0 until n` → `0..n`、`in` ↔ `!in`、when 分支 `in …` → `!in …`;浮點範圍、until 任一邊還有中綴函式或右邊是
    lambda、for 迴圈的 in 不產生。整個節點換過後不在確定安全的位置時(例:後面還有 `step`),既有編法會加括號。判準來源:計劃預期值表 S3 各列。
    翻紅釘:`$A in $B` 不用 strictness cst → `3 !in xs` 那條會被 in 那一列命中、紅。"""
    rng = ("to", "less", "until")
    pre, post = "fun t(n: Int, size: Int, xs: List<Int>) {\n", "}\n"
    _cb4_table("S3", rng, [
        ("    for (i in 0..n) { }", "for (i in 0..<n) { }"), ("    for (i in 0 until n) { }", "for (i in 0..n) { }"),
        ("    val r = 0..<n", "val r = 0..n"), ("    for (i in size shr 1 until size) { }", None), ("    await until { ready }", None),
        ("    val e = -1.0..-0.5", None), ("    val d = 0.0..1.0", None), ("    val g = -1..5", "val g = -1..<5"),
        ("    for (i in 0 until n step 2) { }", "for (i in (0..n) step 2) { }"),
    ], pre, post)
    _cb4_table("S3", ("in", "notin", "whenin"), [
        ("    val ok = 3 in 1..n", "val ok = 3 !in 1..n"), ("    val b = 3 !in xs", "val b = 3 in xs"), ("    for (x in xs) { }", None),
    ], pre, post)
    got = _cb4_muts("fun w(n: Int) {\n    when (n) {\n        in 1..3 -> a()\n        !in 5..6 -> b()\n    }\n}\n", ("in", "notin", "whenin"))
    check("S3 when 分支:只有 `in 1..3` 產生,換成 `!in 1..3`,`!in 5..6` 不產生", got == {3: ("C-86", "!in 1..3 -> a()")}, str(got))
    got = _cb4_muts("fun w(n: Int, xs: List<Int>) {\n    val b = 3 !in xs\n}\n", ("in",))
    check("S3 只有 in 那一列時,`3 !in xs` 不被它命中", got == {}, str(got))


def t_choice_points_batch4_assign_api():
    """[第四批 S4] 陳述層級的賦值刪掉;takeIf ↔ takeUnless;`.trim()`、`.distinct()`、`.sorted()` 拿掉那一段呼叫。init 與次建構子裡的賦值、
    不帶大括號的 if 本體賦值、`trim { … }` 不產生。判準來源:計劃預期值表 S4 各列。
    翻紅釘:賦值規則不限父節點是陳述清單 → `if (n > 0) count = 0` 那條紅;拿掉 init 排除 → init 那條紅;trim 不限空括號 → `trim { … }` 那條紅。"""
    pre, post = "fun t(s: String, v: Int, xs: List<Int>) {\n", "}\n"
    _cb4_table("S4", ("assign",), [
        ("    this.count = 3", ""), ("    count += 2", ""), ("    _state.value = v", ""), ("    if (n > 0) count = 0", None), ("    val y = 1", None),
        ("    if (n > 0) { count = 0 }", "if (n > 0) {  }"),
    ], pre, post)
    _cb4_table("S4", ("assign",), [
        ("    init { name = \"a\" }", None), ("    init { run { name = \"a\" } }", None), ("    constructor(x: Int) : this() { count = x }", None),
    ], "class K {\n", "}\n")
    _cb4_table("S4", ("takeIf", "takeUnless", "trim"), [
        ("    val t = s.takeIf { it.isNotBlank() }", "val t = s.takeUnless { it.isNotBlank() }"),
        ("    val t2 = s.takeUnless { it.isBlank() }", "val t2 = s.takeIf { it.isBlank() }"),
        ("    val v = s.trim()", "val v = s"), ("    val w = s.trim { it == 'x' }", None), ("    val w2 = s?.trim()", "val w2 = s"),
    ], pre, post)
    for key, want in (("distinct", "val u = xs.sorted()"), ("sorted", "val u = xs.distinct()")):
        _cb4_table(f"S4 {key}", (key,), [("    val u = xs.distinct().sorted()", want)], pre, post)


def _cb4_s5_filter(probs, have):
    """樣本核對的問題 → 只留這批的:出在 choice-batch4.kt 的、列號是表裡還在的這批列,或整份掃描跑不起來(<choice-samples>,不准被篩掉)。"""
    return [x for x in probs if "choice-batch4.kt" in x[1] or x[0] in have or x[0] == "<choice-samples>"]


def t_choice_samples_batch4():
    """[第四批 S5] 真規則對第四批樣本檔:表裡還在的每條這批規則命中該命中的、不命中不該命中的,每列至少一個 HIT;預期值表 S1–S4 的寫法都要在樣本裡。
    表裡已沒有的列號跳過、樣本檔不存在整個跳過;整份掃描失敗照樣算紅。判準來源:計劃 S5 條款與預期值表 S5。
    翻紅釘:跳出兩列拿掉「跳了等於沒跳」、賦值拿掉 init 排除、in 那一列拿掉 cst、RET-2 拿掉 0x0 排除 → 各自那條 MISS 紅。"""
    kp = _ktpack()
    smp = kp.CHOICE / "samples" / "choice-batch4.kt"
    fake = [("C-56", "樣本沒有這一列的 HIT"), ("C-72", "樣本沒有這一列的 HIT"), ("C-1", "樣本 choice-batch4.kt 第 3 行標 HIT,規則沒有節點從這一行開始"),
            ("<choice-samples>", "選擇點規則掃樣本跑不起來")]
    check("S5 篩法:別批的問題不算這批的;這批自己的、整份掃描失敗照算", _cb4_s5_filter(fake, {"C-72"}) == fake[1:], str(_cb4_s5_filter(fake, {"C-72"})))
    if not smp.is_file():
        raise _SrcOnly("第四批樣本檔不在(整批撤掉了),這段跳過")
    tables, probs = kp.choice_tables(_choice_real_cat().read_text(encoding="utf-8"))
    check("S5 真型錄讀得懂", not probs, str(probs)[:300])
    have = _cb4_ids(tables["choice"])
    lines = smp.read_text(encoding="utf-8").split("\n")
    for kind, rid, snip in _CB4_S5_MARKS:
        if rid not in have:
            continue
        ok = any(snip in ln and _re_mod.search(rf"//\s*{kind}\b[^\n]*\b{_re_mod.escape(rid)}\b", ln) for ln in lines)
        check(f"S5 樣本有 {rid} 的{'命中' if kind == 'HIT' else '不命中'}寫法 {snip!r} 並標 {kind}", ok)
    sg = _ktpack_sg()
    if not sg:
        raise _SrcOnly("本機沒有 ast-grep,樣本只核了標記;CI 裝了 0.51.1 會跑真規則")
    bad = _cb4_s5_filter(kp.choice_sample_problems(sg, tables), have)
    check("S5 第四批樣本:每個 HIT 都中、每個 MISS 都沒中,表裡還在的這批每列都有 HIT", bad == [], str(bad)[:400])


# S5 的命中與不命中:(HIT/MISS, 列號, 樣本裡要有的片段)。只核表裡還在的列;撤列時樣本標記一起拿掉、這裡跳過
_CB4_S5_MARKS = (
    ("HIT", "C-72", "= xs.isNotEmpty()"), ("MISS", "C-72", "return true"), ("MISS", "C-72", "fun(): Boolean { return xs.isEmpty() }"),
    ("MISS", "C-72", "return@forEach"), ("MISS", "C-72", "fun Boolean.toBit(): Int"), ("MISS", "C-72", "throw IllegalStateException()"),
    ("HIT", "C-73", "xs.sum()"), ("HIT", "C-73", "m[1]!!"), ("HIT", "C-73", "0xFF"), ("HIT", "C-73", "5L"), ("MISS", "C-73", "0L"), ("MISS", "C-73", "0x0"),
    ("MISS", "C-73", "fun f() = 1"), ("MISS", "C-73", "get() = \"a\""), ("HIT", "C-74", "xs.map { it.trim() }"), ("MISS", "C-74", "emptyList<Int>()"), ("MISS", "C-74", "mutableListOf()"),
    ("MISS", "C-74", "arrayListOf<Int>()"), ("HIT", "C-74", "mutableListOf(1)"), ("MISS", "C-75", "mutableSetOf()"), ("MISS", "C-75", "hashSetOf()"),
    ("MISS", "C-75", "linkedSetOf()"), ("MISS", "C-76", "mutableMapOf()"), ("MISS", "C-76", "hashMapOf()"), ("MISS", "C-76", "linkedMapOf()"),
    ("HIT", "C-75", "xs.toSet()"), ("MISS", "C-75", "setOf()"), ("HIT", "C-76", "xs.associateWith { it }"), ("MISS", "C-76", "emptyMap()"),
    ("HIT", "C-77", "s?.trim()"), ("HIT", "C-77", "return false"), ("HIT", "C-77", "1.5"), ("HIT", "C-77", "'x'"), ("MISS", "C-77", "return null"),
    ("HIT", "C-78", "{ count--; break }"), ("HIT", "C-78", "{ log(); return }"), ("HIT", "C-78", "{ log(); return 0 }"),
    ("HIT", "C-78", "{ log(); return@forEach }; log()"), ("MISS", "C-78", "if (s == null) { log(); return }"), ("MISS", "C-78", "catch (e: Exception)"),
    ("MISS", "C-78", "n > 3 -> { log(); return }"), ("MISS", "C-78", "if (bad) { log(); return }"), ("MISS", "C-78", "{ count++; continue } }"),
    ("HIT", "C-78", "{ count++; continue }; log()"), ("HIT", "C-78", "{ log(); return@launch } }; log()"),
    ("HIT", "C-79", "if (y > 3) continue; log()"), ("HIT", "C-79", "if (it == 2) return@forEach; log()"), ("HIT", "C-79", "if (c) return"),
    ("HIT", "C-79", "if (it == 3) return@launch }; log()"), ("HIT", "C-79", "return@me"), ("MISS", "C-79", "if (n == 5) return@launch"), ("MISS", "C-79", "return@let"),
    ("MISS", "C-79", "return@coroutineScope"), ("MISS", "C-78", "return@coroutineScope"), ("HIT", "C-79", "if (it == 8) return@forEach"),
    ("HIT", "C-78", "if (it == 8) { log(); return@forEach }"),
    ("HIT", "C-79", "if (y > 10) break"), ("HIT", "C-79", "if (n > 100) return 100"), ("HIT", "C-79", "if (n > 100) return null"),
    ("MISS", "C-79", "if (x == null) continue"), ("MISS", "C-79", "s.isNullOrEmpty()"), ("MISS", "C-79", "return else count = 1"), ("MISS", "C-79", "s ?: return"),
    ("MISS", "C-79", "throw IllegalStateException()"), ("MISS", "C-79", "if (bad) return"), ("MISS", "C-79", "if (n > 0) continue }"),
    ("HIT", "C-80", "this.count = 3"), ("HIT", "C-80", "count += 2"), ("HIT", "C-80", "_state.value = v"), ("MISS", "C-80", "init { name = \"a\" }"),
    ("MISS", "C-80", "constructor(x: Int)"), ("MISS", "C-80", "if (n > 0) count = 0"),
    ("HIT", "C-81", "0..n"), ("MISS", "C-81", "0.0..1.0"), ("MISS", "C-81", "-1.0..-0.5"), ("HIT", "C-82", "0..<n"), ("HIT", "C-83", "0 until n"),
    ("MISS", "C-83", "size shr 1 until size"), ("MISS", "C-83", "await until { ready }"), ("HIT", "C-84", "3 in 1..n"), ("MISS", "C-84", "3 !in xs"),
    ("MISS", "C-84", "for (x in xs)"), ("HIT", "C-85", "3 !in xs"), ("MISS", "C-85", "for (x in xs)"), ("HIT", "C-86", "in 1..3 ->"), ("MISS", "C-86", "!in 5..6 ->"),
    ("HIT", "C-87", "s.takeIf {"), ("HIT", "C-88", "s.takeUnless {"), ("HIT", "C-89", "s.trim()"), ("MISS", "C-89", "s.trim { it == 'x' }"),
    ("HIT", "C-90", "xs.distinct().sorted()"), ("HIT", "C-91", "xs.distinct().sorted()"),
    # 建構子建的空集合、帶套件名的、名稱清單外的、只有一頭是預設值的
    ("MISS", "C-74", "return ArrayList()"), ("MISS", "C-74", "java.util.LinkedList<Int>()"), ("MISS", "C-74", "kotlin.collections.emptyList()"),
    ("MISS", "C-75", "return HashSet()"), ("MISS", "C-75", "LinkedHashSet<Int>()"), ("MISS", "C-75", "java.util.TreeSet()"), ("MISS", "C-75", "sortedSetOf()"),
    ("MISS", "C-76", "return HashMap()"), ("MISS", "C-76", "LinkedHashMap<Int, Int>()"), ("MISS", "C-76", "java.util.TreeMap()"), ("MISS", "C-76", "sortedMapOf()"),
    ("HIT", "C-74", "ArrayList(xs)"), ("HIT", "C-75", "HashSet(xs)"), ("HIT", "C-76", "HashMap(m)"), ("HIT", "C-74", "repo.listOf()"), ("HIT", "C-75", "repo.setOf()"),
    ("HIT", "C-76", "repo.mapOf()"), ("HIT", "C-74", "CopyOnWriteArrayList()"), ("HIT", "C-74", "xs + listOf()"), ("HIT", "C-74", "listOf() + xs"),
    ("HIT", "C-75", "xs + setOf()"), ("HIT", "C-75", "setOf() + xs"), ("HIT", "C-76", "m + mapOf()"), ("HIT", "C-76", "mapOf() + m"), ("HIT", "C-72", "a == true"),
    ("HIT", "C-72", "true && a"), ("HIT", "C-73", "n - 0"), ("HIT", "C-73", "0 + n"), ("MISS", "C-73", "0x00"), ("HIT", "C-77", "n ?: null"), ("HIT", "C-77", "nullIf(n)"),
    # 有內容的集合後面再接帶型別參數的空括號呼叫照收;型別參數裡有括號的空集合不收
    ("HIT", "C-74", "ArrayList<Any>(xs).filterIsInstance<Int>()"), ("HIT", "C-74", "listOf<Any>(x).filterIsInstance<Int>()"),
    ("HIT", "C-75", "HashSet<Any>(xs).castTo<Set<Int>>()"), ("HIT", "C-76", "HashMap<Int, Any>(m).toSortedMap<Int, Any>()"),
    ("HIT", "C-74", "ArrayList(load())"), ("HIT", "C-75", "HashSet(load())"), ("HIT", "C-76", "HashMap(load())"),
    ("MISS", "C-74", "ArrayList<() -> Unit>()"), ("MISS", "C-75", "HashSet<() -> Unit>()"), ("MISS", "C-76", "HashMap<Int, () -> Unit>()"),
    # 括號裡的註解不是引數;帶尾端 lambda 的不是空集合
    ("HIT", "C-74", "return listOf( //"), ("HIT", "C-75", "return HashSet( //"), ("HIT", "C-76", "return HashMap( //"),
    ("MISS", "C-74", "listOf(/* none */)"), ("MISS", "C-75", "HashSet<Int>(/* none */)"), ("MISS", "C-76", "mapOf(/* none */)"),
    ("HIT", "C-74", "listOf<Int>() { load() }"), ("HIT", "C-75", "setOf<Int>() { load() }"), ("HIT", "C-76", "mapOf<Int, Int>() { load() }"),
    ("HIT", "C-74", "listOf<Int>(x) }"), ("HIT", "C-75", "setOf<Int>(x) }"), ("HIT", "C-76", "mapOf<Int, Int>(p) }"),
    ("MISS", "C-77", "(): Int? = null"),
    # 回傳型別的名字只是含有目標字樣、接收者型別、沒寫型別、別的函式或存取子自己的回傳
    ("MISS", "C-74", "): MutableList<Int>"), ("MISS", "C-75", "): MutableSet<Int>"), ("MISS", "C-76", "): MutableMap<Int, Int>"), ("MISS", "C-72", "): List<Boolean>"),
    ("MISS", "C-73", "): List<Int> { return xs.map"), ("MISS", "C-72", "): BooleanArray"), ("MISS", "C-73", "): IntArray"), ("MISS", "C-73", "): MyInt"),
    ("MISS", "C-72", "): MyBoolean"), ("MISS", "C-73", "): Int? {"), ("MISS", "C-74", "): Listing<Int>"), ("MISS", "C-77", "): List<Int?>"), ("MISS", "C-73", "fun Int.isEven()"),
    ("MISS", "C-74", "fun List<Int>.first3()"), ("MISS", "C-75", "fun Set<Int>.first1()"), ("MISS", "C-76", "fun Map<Int, Int>.first2()"), ("MISS", "C-72", "fun untyped("),
    ("MISS", "C-72", "fun inner(): Int"), ("MISS", "C-73", "get(): Int { return size() }"), ("MISS", "C-72", "set(v) { return log(v) }"), ("MISS", "C-72", "boom(\"return x\")"),
    ("MISS", "C-72", "a: Boolean = load()"),
    # 記號之間有空白
    ("HIT", "C-74", "): List <Int>"), ("HIT", "C-75", "): Set <Int>"), ("HIT", "C-76", "): Map <Int, Int>"), ("MISS", "C-74", "listOf <Int> ( )"),
    ("MISS", "C-75", "setOf <Int> ( )"), ("MISS", "C-76", "mapOf <Int, Int> ( )"),
    # 只有「這一層的最後一個陳述」才算跳了等於沒跳;條件的排除只看條件、只認整個字
    ("HIT", "C-79", "if (b > a) continue@outer"), ("HIT", "C-78", "{ log(); continue@outer }"), ("HIT", "C-79", "{ log(); if (y > 1) continue }"),
    ("HIT", "C-78", "{ log(); if (y > 1) { log(); continue } }"), ("HIT", "C-79", "1 -> { log(); if (c) continue }"), ("HIT", "C-78", "1 -> { log(); if (c) { log(); continue } }"),
    ("HIT", "C-79", "{ log(); if (n > 1) return }"), ("HIT", "C-78", "{ log(); if (n > 1) { log(); return } }"), ("HIT", "C-79", "repeat(3) { if (n == 3) return@launch }"),
    ("HIT", "C-78", "repeat(3) { if (n == 3) { log(); return@launch } }"), ("HIT", "C-79", "return@map 0"), ("HIT", "C-78", "return@map 0"),
    ("HIT", "C-79", "continue@self"), ("HIT", "C-78", "continue@self"), ("HIT", "C-79", "if (bad) return log()"), ("HIT", "C-78", "if (bad) { log(); return log() }"),
    ("HIT", "C-78", "{ use(null); return }"), ("HIT", "C-78", "{ use(!c); return }"), ("HIT", "C-79", "(elsePath)"), ("HIT", "C-78", "(elsePath)"), ("HIT", "C-79", "(orelse)"),
    ("HIT", "C-78", "(orelse)"), ("HIT", "C-79", "(nullable)"), ("HIT", "C-78", "(nullable)"), ("HIT", "C-79", "(isnull)"), ("HIT", "C-78", "(isnull)"),
    ("HIT", "C-79", "(isNullOrEmptyList(xs))"), ("HIT", "C-78", "(isNullOrEmptyList(xs))"), ("HIT", "C-79", "(theisNullOrEmpty(xs))"), ("HIT", "C-78", "(theisNullOrEmpty(xs))"),
    ("MISS", "C-78", "s.isNullOrEmpty()"), ("MISS", "C-78", "s.isNullOrBlank()"), ("MISS", "C-78", "if (c) if (n > 1) {"), ("HIT", "C-79", "bad(\"throw\")"),
    ("HIT", "C-78", "bad(\"throw\")"), ("MISS", "C-79", "for (y in xs) { step(); if (n > 0) continue }"), ("MISS", "C-78", "while (c) { step(); if (n > 0) { log(); continue } }"),
    ("MISS", "C-78", "do { step(); if (n > 0) { log(); continue } }"), ("MISS", "C-79", "return /* 後面只有註解 */"), ("MISS", "C-78", "return } /* 後面只有註解 */"),
    # 安全呼叫、記號之間有空白、同名屬性、空括號後面還接 lambda
    ("HIT", "C-86", "in 1..last!! ->"), ("HIT", "C-87", "s?.takeIf {"), ("HIT", "C-88", "s?.takeUnless {"), ("HIT", "C-89", "s?.trim()"), ("HIT", "C-90", "xs?.distinct()?.sorted()"),
    ("HIT", "C-91", "xs?.distinct()?.sorted()"), ("HIT", "C-87", "s. takeIf {"), ("HIT", "C-88", "s. takeUnless {"), ("HIT", "C-89", "s. trim( )"),
    ("HIT", "C-90", "xs. distinct( )"), ("HIT", "C-91", "sorted( )"), ("MISS", "C-87", "= rule.takeIf"), ("MISS", "C-88", "= rule.takeUnless"), ("MISS", "C-87", "use(rule.takeIf)"),
    ("MISS", "C-88", "use(rule.takeUnless)"), ("MISS", "C-89", "s.trim() { it == 'x' }"), ("MISS", "C-90", "xs.distinct() { it }"), ("MISS", "C-91", "xs.sorted() { it }"),
    ("MISS", "C-90", "distinctUntilChanged()"), ("MISS", "C-89", "xs.trimmed()"), ("MISS", "C-90", ".predistinct()"), ("MISS", "C-91", ".presorted()"),
)


def t_choice_table_batch4():
    """[第四批 S6] 真型錄讀得懂、類別 RET 認得、錨點都是既有的、〈統計〉列數等於表裡實際列數;類別、等級、提示三個共用常數各少 RET 一次 → 整張表
    判壞,訊息點名 RET 與那個常數。表裡沒有第四批列時跳過第四批那幾項、其餘照驗。判準來源:計劃 S6 條款與預期值表 S6。
    翻紅釘:三個常數任一個沒加 RET → 第一條就紅;型錄加了列、〈統計〉沒改 → 列數那條紅。"""
    kp = _ktpack()
    text = _choice_real_cat().read_text(encoding="utf-8")
    tables, probs = kp.choice_tables(text)
    check("S6 真型錄讀得懂", probs == [], str(probs)[:300])
    mstat = _re_mod.search(r"^- 選擇點表:(\d+) 列", text, _re_mod.M)
    check("S6 〈統計〉選擇點表列數等於表裡實際列數", mstat is not None and int(mstat.group(1)) == len(tables["choice"]),
          f"{mstat and mstat.group(1)} vs {len(tables['choice'])}")
    mine = {r["id"]: r for r in tables["choice"] if r["id"] in _CB4_IDS}
    want = {r["id"]: r for r in _CB4_ROWS.values()}
    diff = [(i, r["category"], r["anchor"], r["candidates"], r["special"]) for i, r in mine.items()
            if any(r[k] != want[i][k] for k in ("category", "anchor", "candidates", "special", "precondition", "import"))]
    check("S6 表裡的第四批列:類別、錨點、候選壞法、型別前提、需補的 import 跟計劃範圍 1 相同(沒有第四批列時是空的)", diff == [], str(diff)[:400])
    good = (kp.CHOICE_CATEGORIES, dict(kp.CHOICE_TIERS), dict(kp.CHOICE_KILL_HINTS))
    check("S6 RET 是第 2 級,提示是計劃範圍 4 那一句", good[1].get("RET") == 2
          and good[2].get("RET") == "斷言回傳的內容,輸入要讓正確結果不等於預設值(空清單、0、false、null)", str((good[1].get("RET"), good[2].get("RET"))))
    try:
        for name, val in (("CHOICE_TIERS", {k: v for k, v in good[1].items() if k != "RET"}),
                          ("CHOICE_KILL_HINTS", {k: v for k, v in good[2].items() if k != "RET"}),
                          ("CHOICE_CATEGORIES", tuple(c for c in good[0] if c != "RET"))):
            old = getattr(kp, name)
            setattr(kp, name, val)
            _t, probs = kp.choice_tables(text)
            setattr(kp, name, old)
            check(f"S6 {name} 少 RET → 回報問題、點名 {name} 與 RET", any(name in str(p[1]) and "RET" in str(p[1]) for p in probs), str(probs)[:300])
    finally:
        kp.CHOICE_CATEGORIES, kp.CHOICE_TIERS, kp.CHOICE_KILL_HINTS = good


# 加入第四批列之前(2026-12-25,實作第一步)跑出來的第一版六支樣本檔挑法:(檔, 行, 狀態, 列, 樣板, new_sha, 有沒有補 import);做法同第五批 S7,
# 逐筆抄成字面常數、不引用別批的釘值
_CB4_S7_PIN = (
    ('arid.kt', 6, 'arid', None, None, None, False), ('arid.kt', 7, 'arid', None, None, None, False), ('arid.kt', 8, 'arid', None, None, None, False),
    ('arid.kt', 9, 'arid', None, None, None, False), ('arid.kt', 10, 'mutant', 'C-18', 'delete', 'f284f804e6fd94bb', False),
    ('arid.kt', 11, 'mutant', 'C-18', 'delete', 'f284f804e6fd94bb', False), ('arid.kt', 15, 'arid', None, None, None, False),
    ('arid.kt', 16, 'arid', None, None, None, False), ('arid.kt', 17, 'arid', None, None, None, False),
    ('arid.kt', 18, 'mutant', 'C-18', 'delete', '903a85e27e7822be', False), ('arid.kt', 22, 'arid', None, None, None, False),
    ('arid.kt', 23, 'mutant', 'C-1', 'false', '290b1b565b4ce109', False), ('arid.kt', 24, 'mutant', 'C-17', '!$X', 'a3880b1dd21ab976', False),
    ('arid.kt', 28, 'arid', None, None, None, False), ('arid.kt', 29, 'arid', None, None, None, False),
    ('arid.kt', 30, 'mutant', 'C-18', 'delete', '14401973c90e1c6a', False), ('arid.kt', 34, 'arid', None, None, None, False),
    ('arid.kt', 35, 'arid', None, None, None, False), ('arid.kt', 36, 'mutant', 'C-18', 'delete', 'c34bb3f648063a4b', False),
    ('arid.kt', 40, 'arid', None, None, None, False), ('arid.kt', 46, 'arid', None, None, None, False),
    ('arid.kt', 48, 'arid', None, None, None, False), ('arid.kt', 50, 'none', None, None, None, False),
    ('arid.kt', 54, 'arid', None, None, None, False), ('arid.kt', 55, 'mutant', 'C-5', '$A != $B', 'a3d25a1d8259a76e', False),
    ('arid.kt', 59, 'arid', None, None, None, False), ('arid.kt', 60, 'arid', None, None, None, False),
    ('arid.kt', 61, 'mutant', 'C-1', '$A < $B', '26937e3fdd47bf66', False), ('arid.kt', 65, 'arid', None, None, None, False),
    ('arid.kt', 66, 'mutant', 'C-17', '!$X', '4b4d234e06a99dc8', False), ('arid.kt', 71, 'arid', None, None, None, False),
    ('arid.kt', 72, 'arid', None, None, None, False), ('arid.kt', 73, 'mutant', 'C-11', '$A / $B', '700773e5383193a0', False),
    ('arid.kt', 77, 'arid', None, None, None, False), ('arid.kt', 78, 'mutant', 'C-1', '$A <= $B', '3e601cde16f6024c', False),
    ('arid.kt', 82, 'arid', None, None, None, False), ('arid.kt', 83, 'arid', None, None, None, False),
    ('arid.kt', 84, 'mutant', 'C-18', 'delete', '523055d822ce9ca3', False),
    ('chain.kt', 7, 'mutant', 'C-28', 'flatMapConcat', '7038478586a7ab21', False),
    ('chain.kt', 9, 'mutant', 'C-19', 'filterNot', 'd5867e157a57f7b5', False), ('choice.kt', 6, 'mutant', 'C-17', '!$X', '1f747aed0b89030a', False),
    ('choice.kt', 7, 'mutant', 'C-2', '$A <= $B', '2e415586d7c4802d', False), ('choice.kt', 8, 'mutant', 'C-10', 'true', '1ac02f643f17725f', False),
    ('choice.kt', 9, 'mutant', 'C-4', 'true', '8930709a5adb1399', False), ('choice.kt', 10, 'mutant', 'C-5', '$A != $B', '7c33a0528f9588ab', False),
    ('choice.kt', 11, 'mutant', 'C-6', '$A == $B', '309c01a7d784e226', False),
    ('choice.kt', 12, 'mutant', 'C-7', '$A !== $B', '4b52b5d1a51d4884', False),
    ('choice.kt', 13, 'mutant', 'C-8', '$A === $B', 'ddbaeb4589148e51', False),
    ('choice.kt', 17, 'mutant', 'C-11', '$A / $B', '3e01b98fd8a6230a', False),
    ('choice.kt', 18, 'mutant', 'C-12', '$A + $B', 'bde4e328c8e68e38', False), ('choice.kt', 19, 'mutant', 'C-13', '$A', 'c4044b83522480c9', False),
    ('choice.kt', 20, 'mutant', 'C-14', '$A % $B', '01ac464470d1f6a0', False),
    ('choice.kt', 21, 'mutant', 'C-15', '$A * $B', 'ce083080c5259b87', False),
    ('choice.kt', 22, 'mutant', 'C-11', '$A - $B', 'c3f8abcf69147881', False), ('choice.kt', 26, 'mutant', 'C-16', '$B', '1e9630ca9f7a6153', False),
    ('choice.kt', 27, 'mutant', 'C-17', '!$X', '59d6d24f8fb73269', False), ('choice.kt', 28, 'mutant', 'C-17', '!$X', '90484b88ab88be7d', False),
    ('choice.kt', 35, 'mutant', 'C-18', 'delete', 'd0f42b819ace9778', False),
    ('choice.kt', 36, 'mutant', 'C-18', 'delete', 'd0f42b819ace9778', False),
    ('choice.kt', 44, 'mutant', 'C-18', 'delete', '1a0f564ddc603945', False), ('choice.kt', 47, 'mutant', 'C-17', '!$X', 'd8c1dd16e79d3ab4', False),
    ('choice.kt', 50, 'mutant', 'C-18', 'delete', '1a0f564ddc603945', False),
    ('choice.kt', 51, 'mutant', 'C-18', 'delete', '06bb2f5b47e565c3', False),
    ('choice.kt', 57, 'mutant', 'C-19', 'filterNot', '9463d4fdf56a7494', False),
    ('choice.kt', 58, 'mutant', 'C-20', 'filter', '1a467a2166c18d19', False), ('choice.kt', 59, 'mutant', 'C-21', 'none', '48c3cb5126f1ca54', False),
    ('choice.kt', 60, 'mutant', 'C-22', 'any', '4498a38cf1f22a24', False), ('choice.kt', 61, 'mutant', 'C-23', 'any', '870294ac21cc1fab', False),
    ('choice.kt', 62, 'mutant', 'C-24', 'sortedByDescending', '493460ed9077a568', False),
    ('choice.kt', 63, 'mutant', 'C-25', 'sortedBy', 'b5b0d0a748edf7bd', False),
    ('choice.kt', 64, 'mutant', 'C-26', 'maxByOrNull', 'eb2e82e89a887478', False),
    ('choice.kt', 65, 'mutant', 'C-27', 'minByOrNull', '7dddf43d4dd1417a', False),
    ('choice.kt', 66, 'mutant', 'C-28', 'flatMapConcat', 'ee1fa5757d6e3c03', False),
    ('choice.kt', 67, 'mutant', 'C-29', 'flatMapMerge', '907b2871fb37c096', False),
    ('choice.kt', 68, 'mutant', 'C-30', 'flatMapConcat', '5300051ed7a26d9f', False),
    ('choice.kt', 69, 'mutant', 'C-31', 'drop_call', '92f55a0937c495d4', False),
    ('error.kt', 5, 'mutant', 'C-1', '$A <= $B', '696f0de1909a2b27', False), ('multibyte.kt', 5, 'mutant', 'C-1', 'false', '8012e547698b0064', False),
    ('nested.kt', 5, 'mutant', 'C-11', '$B', 'ed2fae34e0fe8a6a', False), ('nested.kt', 6, 'mutant', 'C-11', '$A * $B', '4d9955c22834299a', False),
    ('nested.kt', 7, 'mutant', 'C-1', '$A <= $B', '4fbb231294aa0064', False),
    ('nested.kt', 8, 'mutant', 'C-2', '$A <= $B', '4cf02c05a3a78fca', False),
    ('nested.kt', 9, 'mutant', 'C-2', '$A >= $B', '4f83a9e7d383650a', False), ('nested.kt', 10, 'none', None, None, None, False),
)
# 第四批規則在那六支樣本檔命中的 (檔, 行, 列號):這些行的挑法可以變,其他行不准變;清單本身也釘住,不然規則誤命中舊樣本時那一行會被默默跳過
_CB4_S7_HITS = (
    ('arid.kt', 48, 'C-73'), ('arid.kt', 59, 'C-79'), ('arid.kt', 65, 'C-79'), ('arid.kt', 66, 'C-74'), ('arid.kt', 66, 'C-79'),
    ('arid.kt', 67, 'C-74'), ('choice.kt', 22, 'C-73'), ('choice.kt', 27, 'C-79'),
)


def t_choice_points_batch4_stable():
    """[第四批 S7] 第四批列加入後,第一版六支樣本檔裡第四批規則沒命中的行挑出跟加入前相同的壞法;第四批規則命中的 (檔, 行, 列號) 清單等於釘下的
    常數(撤掉的列號不算)。要跳過哪些行看規則實際命中、不用字面樣式猜。判準來源:計劃 S7 條款與預期值表 S7(論文 4.1 一行一個)。
    翻紅釘:跳出規則改成不看早退 if → 命中清單那條紅;RET 放進類別清單中間而不是尾端、又沒分級 → 釘值那條紅。"""
    m, tables = _choice_tables_ip()
    sg = _ktpack_sg()
    if not sg:
        raise _SrcOnly(_CB4_SKIP)
    root = Path(GRAPHCTL).resolve().parents[1]
    smp = root / "configs" / "ast-grep" / "kotlin-choice" / "samples"
    names = ["arid.kt", "chain.kt", "choice.kt", "error.kt", "multibyte.kt", "nested.kt"]
    texts = {n: (smp / n).read_text(encoding="utf-8") for n in names}
    scan, _v, bad = m._choice_scan(root, texts, 120)
    check("S7 既有樣本掃得完", not bad, str(bad))
    have = _cb4_ids(tables["choice"])
    hits = {(n, texts[n].encode("utf-8")[:h["s"]].count(b"\n") + 1, h["rule"]) for n in names for h in scan.get(n, {}).get("choice", []) if h["rule"] in have}
    want = {x for x in _CB4_S7_HITS if x[2] in have}
    check(f"S7 第四批規則在舊樣本命中的 (檔, 行, 列號) 等於釘下的 {len(want)} 筆", hits == want, f"多 {sorted(hits - want)[:5]} 少 {sorted(want - hits)[:5]}")
    skip = {(n, ln) for n, ln, _r in hits}

    def collect(tb):
        got = []
        for n in names:
            for ent in m._choice_file_points(n, texts[n], list(range(1, len(texts[n].split("\n")) + 1)), scan.get(n, {"choice": [], "arid": [], "error": []}), tb):
                mu = ent["mutant"] or {}
                if (n, ent["line"]) not in skip:
                    got.append((n, ent["line"], ent["status"], mu.get("row"), mu.get("template"), (mu.get("identity") or {}).get("new_sha"), bool(mu.get("also"))))
        return got
    pin = [x for x in _CB4_S7_PIN if (x[0], x[1]) not in skip]
    got, got_now = collect(dict(tables, first=None)), collect(tables)
    diff = [x for x in got if x not in pin] + [x for x in pin if x not in got]
    check(f"S7 第四批沒命中的 {len(pin)} 行:挑法跟加入前釘下的相同", not diff and len(got) == len(pin) and len(pin) > 40, str(diff)[:500])
    _crb_pin_first_check(got_now, pin, tables.get("first") or {})


def _cb4_docs():
    """真規則檔(四支)裡的第四批規則 → {列號: 規則文字}。"""
    out = {}
    for name in ("ret.yml", "sbr.yml", "ror.yml", "api.yml"):
        p = _ktpack().CHOICE / "rules-choice" / name
        for doc in _re_mod.split(r"^---\s*$", p.read_text(encoding="utf-8"), flags=_re_mod.M) if p.is_file() else ():
            m = _re_mod.search(r"^id:\s*(C-\d+)\s*$", doc, _re_mod.M)
            if m and m.group(1) in _CB4_IDS:
                out[m.group(1)] = doc.strip("\n") + "\n"
    return out


def _cb4_s9_cases():
    """S9 的合成輸入:{列號: (說明, 原始碼, 命中數)}。"""
    def ret(ty, val):
        return f"fun f(c: Int): {ty} {{\n" + "".join(f"    if (c == {i}) return {val.format(i=i)}\n" for i in range(500)) + "    return c\n}\n"

    def nest(call):
        return "fun f(xs: List<Int>) {\n" + "xs.map {\n" * 200 + "xs\n" + f"}}{call}\n" * 200 + "}\n"
    out = {rid: (f"500 行 return、回傳 {ty}", ret(ty, val), 501)
           for rid, ty, val in (("C-72", "Boolean", "c == {i}"), ("C-73", "Int", "c + {i}"), ("C-74", "List<Int>", "listOf({i})"), ("C-75", "Set<Int>", "setOf({i})"),
                                ("C-76", "Map<Int, Int>", "mapOf(c to {i})"), ("C-77", "Int?", "c + {i}"))}
    out["C-78"] = ("1000 行大括號早退", "fun f(c: Int): Boolean {\n    var n = 0\n"
                   + "".join(f"    if (c > {i}) {{ n = {i}; return c in 0..{i} }}\n" for i in range(1000)) + "    return true\n}\n", 1000)
    out["C-79"] = ("1000 行不帶大括號早退", "fun f(c: Int): Int {\n" + "".join(f"    if (c > {i}) return {i}\n" for i in range(1000)) + "    return c\n}\n", 1000)
    out["C-80"] = ("巢狀 300 層賦值", "fun f(c: Int): Int {\n    var n = 0\n" + "".join(f"if (c > {i}) {{ n = {i};\n" for i in range(300)) + "}" * 300
                   + "\n    return n\n}\n", 300)
    out.update({rid: (f"巢狀 200 層 {call}", nest(call), 200) for rid, call in (("C-89", ".trim()"), ("C-90", ".distinct()"), ("C-91", ".sorted()"))})
    return out


def t_choice_batch4_rule_output():
    """[第四批 S9] 往上超過兩層或往下找的第四批規則直接用 ast-grep 掃合成輸入:輸出各不超過 1MB、命中跟拿掉雙重否定時相同、拿掉後的輸出至少 10 倍
    (不然雙重否定沒有在守東西)。表裡沒有那一列時那一列跳過。判準來源:計劃預期值表 S9(Systems/kotlin規則包 正面關聯規則輸出爆量的 PITFALL)。
    翻紅釘:任一列拿掉雙重否定 → 那一列「有包雙重否定」與 1MB 兩條紅。"""
    import json as _j
    docs = _cb4_docs()
    tables, _p = _ktpack().choice_tables(_choice_real_cat().read_text(encoding="utf-8"))
    cases = {r: c for r, c in _cb4_s9_cases().items() if r in docs and r in _cb4_ids(tables["choice"])}
    if not cases:
        raise _SrcOnly("表裡沒有第四批的關聯規則(撤列了),這段跳過")
    sg = _ktpack_sg()
    if not sg:
        raise _SrcOnly(_CB4_SKIP)
    with tempfile.TemporaryDirectory(prefix="gctl-cb4s9-") as td:
        d = Path(td)
        for rid, (label, src, n_hit) in cases.items():
            pos = _cb3_positive(docs[rid])
            check(f"S9 {rid}:規則有包雙重否定(拿得掉才有對照組)", pos is not None, docs[rid][-300:])
            (d / "0.kt").write_text(src, encoding="utf-8")
            res = {}
            for name, rule in (("neg", docs[rid]), ("pos", pos or docs[rid])):
                (d / f"{rid}-{name}").mkdir()
                (d / f"{rid}-{name}" / "r.yml").write_text(rule, encoding="utf-8")
                (d / f"{rid}-{name}.yml").write_text(f"ruleDirs:\n  - {rid}-{name}\n", encoding="utf-8")
                r = subprocess.run([sg, "scan", "--config", str(d / f"{rid}-{name}.yml"), "--json=stream", "0.kt"], cwd=str(d), capture_output=True, text=True,
                                   timeout=120, check=False)
                hits = sorted((x["range"]["byteOffset"]["start"], x["range"]["byteOffset"]["end"]) for x in map(_j.loads, filter(None, r.stdout.splitlines())))
                res[name] = (r.returncode, len(r.stdout.encode("utf-8")), hits)
            rc, size, hits = res["neg"]
            check(f"S9 {rid} {label}:輸出不超過 1MB(實得 {size};正面寫 {res['pos'][1]})", rc in (0, 1) and size <= 1_000_000, str(res["neg"][:2]))
            check(f"S9 {rid} {label}:命中 {n_hit} 處、跟拿掉雙重否定時相同", len(hits) == n_hit and hits == res["pos"][2], f"{len(hits)} vs {len(res['pos'][2])}")
            check(f"S9 {rid} {label}:拿掉雙重否定的輸出至少是 10 倍", res["pos"][1] >= 10 * max(size, 1), f"{res['pos'][1]} vs {size}")


def t_choice_rule_shape_batch4():
    """[第四批 S10] 真規則檔的第四批規則:RET 六列、跳出兩列、賦值、拿掉呼叫三列在 `rule:` 頂層包 not: {not: …}、別處沒有;ROR 六列與 takeIf、
    takeUnless 不包。跳出兩列的 utils 要一字不差、回傳值六列除了型別與字面值也要一字不差(ast-grep 的 utils 只在同一份規則文件裡有效,只能各抄一份)。整批都沒有時跳過。
    判準來源:計劃 S10 條款與預期值表 S10。翻紅釘:任一條拿掉或多包雙重否定 → 那一條紅;只改一份 utils、種類清單或 `rule:` 段 → 最後三條紅。"""
    docs = _cb4_docs()
    if not docs:
        raise _SrcOnly("規則檔裡沒有第四批規則(整批撤掉了),這段跳過")
    for rid in sorted(docs, key=lambda r: int(r[2:])):
        need, top, other = _cb3_rule_shape(docs[rid])
        check(f"S10 {rid} {'包' if need else '不包'}雙重否定、別處沒有", top is need and not other, docs[rid][-300:])
    for lab, body in (("stopBy 寫在前面", "inside: {stopBy: end, kind: x}"), ("stopBy 寫在後面", "inside: {kind: x, stopBy: end}"),
                      ("分行寫", "inside:\n    kind: x\n    stopBy: end")):
        check(f"S10 判準本身:一路往上找({lab})判成要包", _cb3_rule_shape(f"rule:\n  kind: y\n  {body}\n") == (True, False, False), body)
    for lab, body, want in (("頂層單層排除裡又一路往上找", "not: {has: {kind: x, inside: {stopBy: end, kind: z}}}", True),
                            ("頂層單層排除只往下找", "not: {has: {stopBy: end, kind: x}}", False),
                            ("往上找但停在指定節點", "inside: {stopBy: {kind: z}, kind: x}", False)):
        check(f"S10 判準本身:{lab}判成{'要' if want else '不用'}包", _cb3_rule_shape(f"rule:\n  kind: y\n  {body}\n") == (want, False, False), body)
    if len(docs) == len(_CB4_IDS):
        check("S10 判準本身:RET 六列、跳出兩列、賦值、拿掉呼叫三列判成要包,其餘不用", {r for r in docs if _cb3_rule_shape(docs[r])[0]}
              == {f"C-{i}" for i in (*range(72, 81), 89, 90, 91)}, str(sorted(r for r in docs if _cb3_rule_shape(docs[r])[0])))
    if {"C-78", "C-79"} <= set(docs):
        a, b = (docs[r].split("\nutils:\n", 1)[1].split("\nrule:\n", 1)[0] for r in ("C-78", "C-79"))
        check("S10 跳出兩列的 utils 一字不差", a == b)
    kinds = {r: v for r, v in ((r, _cb2_util_block(docs[r], r, "value")) for r in docs) if v}
    check("S10 前置:回傳值那幾列都取得到運算式種類清單", set(kinds) == {f"C-{i}" for i in range(72, 78)} & set(docs), str(sorted(kinds)))
    check("S10 回傳值那幾列的運算式種類清單一字不差、共 32 種(計劃範圍 2)", len(set(kinds.values())) <= 1 and all(v.count("- kind: ") == 32 for v in kinds.values()),
          str({r: v.count("- kind: ") for r, v in kinds.items()}))
    # 樣本只在其中一兩列放匿名函式、getter、帶標籤 return 這些寫法;六份一字不差,那幾行才等於替六列都守住
    # 集合三列的排除整行換掉(下面另比只差名稱清單);其餘三列只換樣式字串,排除裡多塞條件會讓計數不對
    ret = {}
    for r in kinds:
        body = _re_mod.sub(r"^(?:id|message): .*\n", "", docs[r], flags=_re_mod.M)
        ret[r] = _re_mod.subn(r"(    has: \{kind: )\w+(, regex: )'[^'\n]*'(\}\n)|" + (r"        - not: \{all: .*\}\n" if r in _CB4_SETS else r"        - not: \{regex: '[^'\n]*'\}\n"),
                              lambda m: f"{m[1]}?{m[2]}?{m[3]}" if m[1] else "        - not: ?\n", body)
    head = {r: b[b.index("language: "):] for r, (b, _n) in ret.items()}
    check("S10 前置:回傳值每一列都剛好有一處型別、一處字面值", all(n == 2 for _b, n in ret.values()), str({r: n for r, (_b, n) in ret.items()}))
    check("S10 回傳值那幾列除了型別與字面值,整份規則一字不差", len(set(head.values())) <= 1, str({r: hash(b) for r, b in head.items()}))
    makers = {r: _re_mod.sub(r"[A-Za-z]+(\|[A-Za-z]+){2,}", "?", ln) for r in _CB4_SETS if r in docs
              for ln in docs[r].split("\n") if ln.startswith("        - not: {")}
    check("S10 集合三列的空集合排除只差名稱清單", len(set(makers.values())) <= 1 and all("(?)$" in v for v in makers.values()), str(makers))
