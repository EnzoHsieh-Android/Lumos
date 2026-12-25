# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_swift_tq_guard_syntax:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve。
# ruff: noqa: F821
# ── Swift 測試比對:語法上容易看錯的寫法、看不到就會放過作弊的寫法、大輸入(Projects/iOS測試防竄改_計劃) ──
# 預期照 Swift 語法與 S5–S13 的條款寫:比較運算子不能連寫,所以一個條件的最外層只會有一個;! 只管緊接著的那個值。


def t_tq_guard_sw_syntax_conditions():
    """[S6] 條件最外層只有一個比較就要拆出預期值,不管旁邊還有什麼記號。守的錯:try?、as?、泛型的尖括號、括號裡的 && 讓整句看不懂,改預期值就看不到。"""
    E, W = "expected-changed", "assert-weakened"
    lefts = ["(try? load(id: 1))", "try? decode(from: data)", "error as? E", "(v as? Foo)?.name(of: 1)", "Set<String>(f().map(\\.id))", "Set<Int>([1]).count", "Array<UInt8>(data)", "Box<Int, String>.make(id: 1)", "Dictionary<String, [Int]>()", "x as Array<Int>",
             "Pair<A?, B.C>(x).left", "Box<A & B>(x)", "!a", "!a.b(1)", "f(a && b)", "l.filter { $0 > 1 && $0 < 9 }", "(b ? c : d)", "(a || b)", "f(c: 1 < 2)", "x[a ? 1 : 2]", "l.map { b ? $0 : 1 }", "Result<Int, any Error>.success(1).value"]
    rows = []
    for a in lefts:
        rows += [(f"#expect({a} == 1)", f"#expect({a} == 2)", E), (f"XCTAssertTrue({a} == 1)", f"XCTAssertTrue({a} == 2)", E), (f"#expect({a} == 1)", f"#expect(!({a} != 1))", "")]
    rows += [("#expect(error as? E == .status(code: 404))", "#expect(error as? E == .status(code: 500))", E), ("#expect(try? decode(from: d) == nil)", "#expect(try? decode(from: d) != nil)", E),
             ("#expect(!ready == false)", "#expect(!ready == true)", E), ("#expect(!a == b)", "#expect(!a == c)", E), ("#expect(!ready == false)", "#expect(ready)", ""), ("#expect(!!ready == true)", "#expect(ready)", ""), ("#expect(!ready == false)", "#expect(!ready)", E),
             ("#expect(!(a && b))", "#expect(a && b)", E), ("#expect(!a)", "#expect(a)", E), ("XCTAssertEqual(!a, true)", "XCTAssertEqual(!a, false)", E), ("XCTAssertEqual(!a && b, true)", "XCTAssertEqual(!a && b, false)", E),
             ("#expect(a < b)", "#expect(a < c)", E), ("#expect(a > b)", "#expect(a > c)", E), ("#expect(1 < f(x > 2))", "#expect(3 < f(x > 2))", E), ("#expect(a<b)", "#expect(a<c)", E)]
    _tqf_table("S6 最外層只有一個比較", rows, rules=(E, W))
    m = _tqg_module()
    # 整句才是一個條件的:&&、||、三元、?? 在最外層時不拆,! 也不當成整句的反面
    for x in ("!a && b", "!a || b", "!a ?? b", "a == 1 && b", "a == 1 ? b : c", "!a ? b : c", "a || b == 1"):
        got = m._tg_sw_split(f"#expect({x})")
        check(f"S6 {x} 整句當一個條件", got == ("bool", x.replace(" ", ""), "", "true"), got)


def t_tq_guard_sw_syntax_throws():
    """[S6] 「要丟例外」跟「不可丟例外」互換要列;兩種框架寫的是同一件事時對得起來。"""
    E = "expected-changed"
    A, N, X = "XCTAssertThrowsError(try f(1))", "XCTAssertNoThrow(try f(1))", "#expect(throws: {}) {{ try f(1) }}"
    rows = [(A, N, E), (N, A, E), (A, X.format("Never.self"), E), (N, X.format("Never.self"), ""), (X.format("Never.self"), N, ""), (A, X.format("(any Error).self"), ""), (A, X.format("any Error.self"), ""), (X.format("(any Error).self"), A, ""),
            (A, X.format("E.self"), ""), (A, X.format("E.a"), ""), (X.format("E.a"), A, E), (X.format("E.self"), X.format("(any Error).self"), E), (N, X.format("E.self"), E), (X.format("E.self"), X.format("Never.self"), E),
            (A, 'XCTAssertThrowsError(try f(1), "說明")', ""), ("XCTAssertThrowsError(try await f(1))", A, "")]
    _tqf_table("S6 丟例外的預期", rows, rules=(E,))


def t_tq_guard_sw_syntax_constant():
    """[S8] Bool(true) 就是字面 true:Swift Testing 常這樣寫來避開「永遠成立」的警告。#expect(false == x) 是一般比較,不是直接判失敗。"""
    S = "self-compare"
    rows = [("#expect(Bool(true))", S), ("XCTAssertTrue(Bool(true))", S), ("XCTAssertFalse(Bool(false))", S), ("#expect(!Bool(false))", S), ("#expect((Bool(true)))", S), ("#expect(a || Bool(true))", S), ("#expect(Bool( true ))", S),
            ("#expect(Bool(false))", ""), ("#expect(isBool(true))", ""), ("#expect(x.Bool(true))", ""), ('#expect(a == "Bool(true)")', ""), ("#expect(Bool(a))", "")]
    _tqf_table("S8 Bool(true)", [(None, b, w) for b, w in rows], rules=(S,))
    _tqf_table("S6 換成恆真", [("XCTAssertTrue(isValid())", "XCTAssertTrue(Bool(true))", "assert-weakened self-compare"), ('#expect(a == "true")', '#expect(a == "Bool(true)")', "expected-changed")], rules=("assert-weakened", S, "expected-changed"))
    T = "\n        let z = g()\n        XCTAssertEqual(x, 1)"
    V = "skip-added"
    _tqf_table("S5 常值寫左邊的比較之後提早離開", [(T, f"{c}\n        return{T}", w) for c, w in (
        ("#expect(false == x)", V), ("XCTAssert(false == x)", V), ("XCTAssertTrue(false != x)", V), ("#expect(false)", ""), ('#expect(false, "壞了")', ""), ("XCTAssert(false )", ""), ('XCTAssertTrue(false, "壞了")', ""), ("#expect(Bool(false))", ""))], xct=True, rules=(V,))


def t_tq_guard_sw_syntax_waits():
    """[S6] 等待全部拿掉、斷言還留在閉包裡:測試結束時閉包可能還沒跑,斷言等於沒有。改成 await 的不列。"""
    W = "assert-weakened"
    A, w = "XCTAssertEqual($0, 3)", "wait(for: [e], timeout: 1)"
    old = f"load {{ {A}; e.fulfill() }}; {w}"
    rows = [(old, f"load {{ {A} }}", W), (old, f"load {{ {A}; e.fulfill() }}", W), (f"load {{ {A}; e.fulfill() }}; waitForExpectations(timeout: 1)", f"load {{ {A} }}", W), (f"load {{ {A}; e.fulfill() }}; await fulfillment(of: [e])", f"load {{ {A} }}", W),
            (f"await confirmation {{ c in load {{ {A}; c() }} }}", f"load {{ {A} }}", W), (f"load {{ {A}; e.fulfill() }}; await s.fulfill(of: 1)", f"load {{ {A} }}", W),
            (old, f"load {{ {A}; e.fulfill() }}; await fulfillment(of: [e])", ""), (old, "let r = await load(); XCTAssertEqual(r, 3)", ""), (old, f"await confirmation {{ c in load {{ {A}; c() }} }}", ""), (old, f"await withCheckedContinuation {{ k in load {{ {A}; k.resume() }} }}", ""),
            (old, f"await MainActor.run {{ {A} }}", ""), (old, f"await run(id: 1) {{ {A} }}", ""), (old, f"load {{ {A}; s.signal() }}; s.wait()", ""), (old, f"let t = Task {{ {A} }}; await t.value", ""),
            (f"{old}; wait(for: [g], timeout: 1)", old, ""), (f"load {{ {A} }}", f"load {{ {A} }}; print(1)", ""), (f"{w}; XCTAssertEqual(a, 1)", "XCTAssertEqual(a, 1)", ""), (f"load {{ {A} }}; mock.verify()", f"load {{ {A} }}", "")]
    _tqf_table("S6 等待被拿掉", rows, xct=True, rules=(W,))


def t_tq_guard_sw_syntax_blocks():
    """[S9][S5] 接例外時,跟它無關的等待不能當理由放過;repeat … while 尾端的 while 沒有自己的大括號。"""
    A, T, V = "XCTAssertEqual(a, 1)", "catch-no-fail", "skip-added"
    _tqf_table("S9 前後有無關的等待", [(None, b, T) for b in (
        f"wait(for: [z], timeout: 1); do {{ try f() }} catch {{ {A} }}", f"do {{ try f() }} catch {{ {A} }}; wait(for: [z], timeout: 1)", f"await fulfillment(of: [z]); do {{ try f() }} catch {{ {A} }}")]
        + [(None, f"do {{ try f(); e.fulfill() }} catch {{ {A} }}; wait(for: [e], timeout: 1)", "")], xct=True, rules=(T,))
    tail = f"\n        {A}"
    each = "\n        l.forEach { i in if i.isEmpty { return } }"
    _tqf_table("S5 repeat 之後的閉包", [(tail, f"repeat {{ n += 1 }} while n < 3{each}{tail}", ""), (tail, f"repeat {{ n += 1 }} while l.has {{ $0 > n }}{each}{tail}", ""), (tail, f"repeat {{ if n > 3 {{ return }} }} while n < 3{tail}", V), (tail, f"while n < 3 {{ return }}{tail}", V),
                                        (tail, f"repeat {{ n += 1 }} while n < 3\n        while n < 5 {{ return }}{tail}", V)], xct=True, rules=(V,))


def t_tq_guard_sw_syntax_declarations():
    """[S2][S5] 宣告上的寫法:整組停用的特徵帶大括號、where 帶 ==、關鍵字後面的正規式、原本就停用的版本標註。"""
    body = "    @Test func pay() { #expect(a == 1) }"
    one, V = {"tq/skip-added": 1}, "skip-added"

    def st(attr):
        return _tqs_st(body, head=f"{attr}struct CartTests")
    _tqs_run([(f"S5 整組停用 {b!r}(原本 {a!r})", st(a), st(b), one) for a, b in (
        ("", "@Suite(.disabled { true }) "), ("", '@Suite(.enabled("n") { false }) '), ('@Suite(.enabled("n") { net }) ', '@Suite(.enabled("n") { false }) '), ("@Suite(.tags(.x)) ", "@Suite(.disabled { true }, .serialized) "),
        ('@Suite(.enabled(if: env.contains { $0 == "A" })) ', '@Suite(.enabled(if: env.contains { $0 == "Z" })) '), ("", "@Suite(.disabled { true })\n@MainActor\npublic final "))]
        + [("S5 整組的特徵沒變 → 不列", st('@Suite(.enabled("n") { net }) '), st('@Suite( .enabled("m") { net } ) '), {})])
    gen = "    @Test func one<T: P>(v: T) where T == Int { #expect(v == 2) }"
    helper = "    func ok<T>(_ a: T) where T == Int { #expect(a == 1) }"
    _tqs_run([("S2 where 帶 == 的測試切得出來:刪掉要列", _tqs_st(body, gen), _tqs_st(body), {"tq/test-removed": 1}),
              ("S8 where 帶 == 的輔助函式算有斷言", _tqs_st(body, helper), _tqs_st(body, helper, "    @Test func b() { ok(f()) }"), {}),
              *((f"S2 {w} 後面的正規式裡有括號 → 照比", _tqs_st(body, src), _tqs_st(body.replace("1", "2"), src), {"tq/expected-changed": 1}) for w, src in (
                  ("return", "    func g() -> Regex<Substring> { return /a\\(/ }"), ("in", "    let h = f { x in /a\\(/ }"), ("try", "    let h = try /a\\(/.firstMatch(in: s)")))])
    m = _tqg_module()
    check("S2 一般的除法不當正規式", m._tg_sw_strip("x.return / a( / b") == "x.return / a( / b" and m._tg_sw_strip("total / a(1) / b") == "total / a(1) / b")

    def old_new(a, b):
        return tuple(_tqs_st(f"    {x}@Test func n000() {{ #expect(a == 1) }}") for x in (a, b))
    for a, b, want in (("@available(iOS, unavailable) ", "@available(iOS 17, *) ", {}), ("@available(*, unavailable) ", "@available(iOS 17, *) ", {}), ("@available(macOS, unavailable) ", "@available(iOS 17, *) ", one),
                       ("@available(iOS, unavailable) ", "@available(iOS, unavailable) @available(macOS 14, *) ", one)):
        got = _tqf_marks(*old_new(a, b)).get("n000", set())
        check(f"S5 版本標註 {a}→ {b}", got == ({V} if want else set()), got)


def t_tq_guard_sw_syntax_files():
    """[S2][S7][S11] 整支檔層級:括號配不平要列(不能默默放過)、快照資料夾裡的 .swift 是基準不是程式、測試計劃檔的怪內容。"""
    body = "    @Test func pay() { #expect(a == 1) }"
    good = _tqs_st(body)
    deep = "import Testing\n" + "#if A\n" * 101 + "@Test func a() { #expect(x == 1) }\n" + "#endif\n" * 101
    _tqs_run([("S2 新版少一個右大括號 → 列判讀不了", good, good.rstrip().removesuffix("}"), {"tq/unparsable": 1}), ("S2 舊版配不平也列", good.replace("== 1)", "== 1"), good, {"tq/unparsable": 1}),
              ("S13 #if 疊了一百多層 → 列判讀不了", good, deep, {"tq/unparsable": 1}), ("S13 #if 疊九十層照比", good, "import Testing\n" + "#if A\n" * 90 + "struct CartTests {\n" + body + "\n}\n" + "#endif\n" * 90, {"tq/not-run": 1})])
    _tqs_run([("S7 快照資料夾裡的 .swift 基準被改", "let a = 1\n", "let a = 2\n", {"tq/snapshot-changed": 1})], path="Shop/ShopTests/__Snapshots__/GenTests/testGen.1.swift")
    one = {"tq/skip-added": 1}
    on, off = _tqs_target(), _tqs_target(enabled=False)
    _tqs_run([("S11 拿掉原本就停用的目標 → 不列", _tqs_plan([on, dict(off, target=dict(off["target"], name="B", identifier="B"))]), _tqs_plan([on]), {}),
              ("S11 不成對的代理字元不當掉", _tqs_plan([on]), _tqs_plan([_tqs_target(skippedTests=["A/test\ud800"])]), one)], path="Shop.xctestplan")


def t_tq_guard_sw_syntax_surrogate_json():
    """[S11] 測試計劃檔裡有不成對的代理字元時,JSON 輸出印得出來(以前會在印的時候當掉、整道檢查沒結果)。"""
    root, b, commit = _tqg_repo({"Shop.xctestplan": _tqs_plan([_tqs_target()])})
    h = commit({"Shop.xctestplan": _tqs_plan([_tqs_target(skippedTests=["A/test\ud800"])])})
    r = subprocess.run([sys.executable, GRAPHCTL, "test-guard", "--diff", f"{b}..{h}", "--repo", str(root), "--json"], capture_output=True, text=True, encoding="utf-8")
    check("S11 不成對的代理字元:JSON 輸出印得出來", r.returncode == 1 and "tq/skip-added" in r.stdout, (r.returncode, r.stderr[-300:]))


def t_tq_guard_sw_syntax_messages():
    """[S12] 候選實際印出的說明是 Swift 的字樣;[S1] 別的語言先把額度用掉大半時,Swift 測試檔照樣比。"""
    A = "XCTAssertEqual(a, 1)"
    want = {"tq/not-run": "XCTest 的方法是 private", "tq/conditional-assert": "斷言全部寫在 if 裡", "tq/catch-no-fail": "例外被 catch 接住", "tq/self-compare": "只剩字面 true/false"}
    root, b, commit = _tqg_repo({_TQS_T: _tqs_xc(f"    func testBase() {{ {A} }}")})
    cands = _tqg_cands(root, b, commit({_TQS_T: _tqs_xc(f"    func testBase() {{ {A} }}", f"    private func testP() {{ {A} }}", f"    func testC() {{ if c {{ {A} }} }}", f"    func testD() {{ do {{ try f() }} catch {{ {A} }} }}", "    func testE() { XCTAssertTrue(true) }")}))
    got = {c["rule"]: c["message"] + c["verify"] for c in cands}
    check("S12 四條說明都是 Swift 的", set(got) == set(want) and all(want[r] in got[r] for r in want), got)
    check("S12 沒有別的語言的寫法", not [r for r, t in got.items() if re.search(r"\?\.let|assertNotNull|Assert\.|onSuccess|JUnit", t)], got)
    m = _tqg_module()
    a = "    @Test func total() { #expect(sut.total == 90) }"
    kt = _tqg_kt("    @Test\n    fun a() { assertEquals(1, f()) }") + "// " + "x" * 700 + "\n"
    root, b, commit = _tqg_repo({_TQG_T: kt, _TQS_T: _tqs_st(a)})
    h = commit({_TQG_T: kt.replace("(1,", "(2,"), _TQS_T: _tqs_st(a.replace("90", "100"))})
    old = m._TG_MAX_TOTAL
    m._TG_MAX_TOTAL = len(kt.encode()) * 2 + 50
    try:
        rules = _tqg_rules(root, b, h)
    finally:
        m._TG_MAX_TOTAL = old
    check("S1 Kotlin 用掉大半額度:Swift 照樣比到", ("tq/expected-changed", _TQS_T) in rules and ("tq/expected-changed", _TQG_T) in rules, rules)


def t_tq_guard_sw_syntax_scale():
    """[S13] 長度加倍、時間約加倍:每一種輸入量小與大四倍兩次,只看比值(平方級會是十六倍)。守的錯:一支怪檔讓推送前的檢查跑好幾分鐘。"""
    import time
    m = _tqg_module()
    xc = "import XCTest\nfinal class A: XCTestCase {\n%s}\n"

    def rows(text):
        files = []
        m._tg_text_rows_cands(m._TG_TEXT_LANGS["swift"], [("swift", "T/A.swift", "T/A.swift", "x")], {("base", "T/A.swift"): "", ("head", "T/A.swift"): text}, files, {}, {})
        m._tg_test_rules(files, {}, {})

    def locked(text):
        for f in m._tg_sw_parse(text)["fns"].values():
            m._tg_sw_locked(f)

    def gone(old, new):
        prev, f = (next(iter(m._tg_sw_parse(xc % ("func testA() {\n" + b + "\n}\n"))["fns"].values())) for b in (old + "\nwait(for: [e], timeout: 1)", new))
        return m._tg_sw_wait_gone(prev, f)

    def defs(text):
        p = m._tg_sw_parse("import Testing\n" + text)
        return m._tg_sw_trait_defs(p["blank"], p["keep"], p["bmap"])
    cases = {
        "很多並排的回呼": (lambda n: gone("a { XCTAssert(x); e.fulfill() }\n" * n, "b { XCTAssert(x) }\n" * n), 1_000),
        "回呼一層包一層": (lambda n: gone("a {" * n + "XCTAssert(x); e.fulfill()" + "}" * n, "b {" * n + "XCTAssert(x)" + "}" * n), 1_000),
        "一個呼叫很多尾隨閉包": (lambda n: gone("a { e.fulfill() }" + " on: { x }" * n, "b { }" + " on: { XCTAssert(x) }" * n), 2_000),
        "閉包一層包一層、每層收完都有斷言": (lambda n: gone("a {" * n + "XCTAssert(x); e.fulfill() }" * n, "b {" * n + "XCTAssert(x) }" * n), 1_000),
        "通知外面包很多層": (lambda n: gone("forEach {" * n + "e.fulfill();" * n + "}" * n, "b { XCTAssert(x) }"), 1_000),
        "定義後面很多空行": (lambda n: defs("let a: ConditionTrait\n" + "\n" * n + "let b: ConditionTrait\n" * n), 6_000),
        "一個定義跨很多行": (lambda n: defs("let a: ConditionTrait = c\n" + "? .enabled { on }\n" * n), 3_000),
        "跳過外面包很多層條件": (lambda n: m._tg_sw_test_hits(m._tg_sw_parse(xc % ("func testA() { " + "if a {" * n + "throw XCTSkip();" * n + "}" * n + " }\n")), "T/A.swift"), 1_000),
        "很長的 else if 鏈每段都跳過": (lambda n: m._tg_sw_test_hits(m._tg_sw_parse(xc % ("func testA() { if a { }" + " else if b { throw XCTSkip() }" * n + " }\n")), "T/A.swift"), 2_000),
        "很長的條件裡很多跳過": (lambda n: m._tg_sw_test_hits(m._tg_sw_parse(xc % ("func testA() { if a" + " && b" * n + " { " + "throw XCTSkip();" * n + " } }\n")), "T/A.swift"), 3_000),
        "switch 很多 case 都跳過": (lambda n: m._tg_sw_test_hits(m._tg_sw_parse(xc % ("func testA() { switch s { " + "case .a: throw XCTSkip()\n" * n + " } }\n")), "T/A.swift"), 3_000),
        "省略點的停用寫在很多參數裡": (lambda n: defs("let a: ConditionTrait = make(b" + ", enabled { on }" * n + ")"), 3_000),
        "省略點的停用包很多層括號": (lambda n: defs("let a: ConditionTrait = " + "(" * n + "enabled { on }" + ")" * n), 6_000),
        "很多自訂特徵定義": (lambda n: defs("let a: ConditionTrait = .disabled()\n" * n), 3_000),
        "沒有大括號的特徵擴充": (lambda n: defs("extension Trait " * n), 6_000),
        "冒號後面一長串空白": (lambda n: m._TG_SW_TRAIT_DEF.search(":" + " " * n), 60_000),
        "#if 條件一長串底線": (lambda n: m._tg_sw_if_reasons(["_" * n]), 30_000),
        "插值裡一串 #": (lambda n: m._tg_sw_is_test_text('let a = "\\(\n' + "#" * n), 30_000),
        "常值裡一串 #": (lambda n: m._tg_sw_lit.__wrapped__("#" * n), 30_000),
        "同一行很多反引號名": (lambda n: m._tg_sw_strip("`a` " * n), 60_000),
        "很多沒收尾的反引號": (lambda n: m._tg_sw_strip("`\n" * n), 60_000),
        "巢狀的 XCTSkipIf": (lambda n: m._tg_sw_test_hits(m._tg_sw_parse(xc % ("func testA() { " + "XCTSkipIf(" * n + "a" + ")" * n + " }\n")), "T/A.swift"), 2_000),
        "巢狀的 .disabled(if:)": (lambda n: m._tg_sw_traits(["@Test(" + ".disabled(if:" * n + "a" + ")" * n + ")"]), 2_000),
        "巢狀的斷言": (lambda n: rows(xc % ("func testA() {\n" + "XCTAssert(\n" * n + "a" + ")" * n + "\n}\n")), 1_000),
        "巢狀的區域函式": (lambda n: m._tg_sw_parse(xc % ("func testA() {}\n" + "func h() {\n" * n + "}" * n + "\n")), 2_000),
        "同一行很多 verify": (lambda n: locked(xc % ("func testA() {\n" + "a.verify() " * n + "\n}\n")), 2_000),
        "很長的 if 配很多 return": (lambda n: rows(xc % ("func testA() {\nif a" + "\n&& b" * n + " {\n" + "return\n" * n + "}\nXCTAssert(a)\n}\n")), 3_000),
        "測試名全是斜線": (lambda n: m._tg_plan_why({"enabled": True, "skip": set(), "more": set(), "only": None}, {"enabled": True, "skip": {"/" * n}, "more": set(), "only": None}), 60_000),
    }
    for label, (fn, n) in cases.items():
        took = []
        for k in (n, n * 4):
            best = 9e9
            for _ in range(2):
                t = time.process_time()
                fn(k)
                best = min(best, time.process_time() - t)
            took.append(best)
        check(f"S13 {label}:大四倍不到十倍時間", took[1] < 10 * max(took[0], 0.01), [round(x, 3) for x in took])
    check("S13 很長的條件換了尾巴,身分還是不同", m._tg_sw_traits(["@Test(.disabled(if:" + "a" * 5000 + "b))"]) != m._tg_sw_traits(["@Test(.disabled(if:" + "a" * 5000 + "c))"]))


def t_tq_guard_sw_syntax_units():
    """[S2][S5][S6][S13] 中間結果逐格對:關鍵字後面的正規式、條件最外層抹完剩什麼、巢狀的跳過、拆丟例外、超過額度的長斷言。"""
    m = _tqg_module()
    words = ("return", "in", "try", "await", "case", "throw", "where", "if", "while", "guard", "else", "is")
    bad = [w for w in words if m._tg_sw_strip(f"{w} /a\\(b/") != f"{w} /{' ' * 4}/"]
    bad += [x for x in ("x.return /a(b/c", "`in` /a(b/c", "begin /a(b/c", "a /b(c/d", "_in /a(b/c") if m._tg_sw_strip(x).replace(" ", "")[-6:] != x.replace(" ", "")[-6:]]
    check("S2 十二個關鍵字後面是正規式,名字像的不是", not bad, bad)
    rows = {"Set<A>(x)==y": "      ( )==y", "f<(A)->B>(x)==y": "f<( )->B>(x)==y".replace("<( )->B>", " " * 8).replace("(x)", "( )"), "a<b": "a<b", "a_<A>(x)>b": "a_   ( )>b", "B<A&C>(x)<b": "B     ( )<b", "a<b&&c>d": "a<b&&c>d", "a<b||c>d": "a<b||c>d",
            "0..<n>1": "0..<n>1", "a<b?c>d:e": "a<b?c>d:e", "a<b?_c>d:e": "a<b?_c>d:e", "B<A?>(x)>y": "B    ( )>y", "B<A<C>>(x)<y": "B      ( )<y", "<A>": "<A>", "a<b+c>d": "a<b+c>d", "x[a<b]>y": "x[   ]>y", "a<b-c>d": "a<b-c>d"}
    rows["Set<A>(x)==y"] = "Set   ( )==y"
    got = {x: m._tg_sw_top(x, m._rg_bracket_map(x)) for x in rows}
    check("S6 最外層抹完剩下的", got == rows, {x: got[x] for x in rows if got[x] != rows[x]})
    any_err = "(anyError).self"
    want = {"XCTAssertThrowsError()": None, "XCTAssertNoThrow(f())": ("throws", "f()", "", "Never.self"), "#expect(throws: E.self, performing: { f() })": ("throws", "f()", "", "E.self"), "#expect(throws: E.self, performing: g)": ("throws", "g", "", "E.self"),
            **{f"#expect(throws: {e}.self) {{ f() }}": ("throws", "f()", "", any_err) for e in ("Error", "any Error", "(any Error)", "(Error)", "Swift.Error", "(any Swift.Error)")}, "#expect(throws: MyError.self) { f() }": ("throws", "f()", "", "MyError.self")}
    got = {x: m._tg_sw_split(x) for x in want}
    check("S6 丟例外拆成四格", got == want, {x: got[x] for x in want if got[x] != want[x]})

    def skips(body):
        hits = m._tg_sw_test_hits(m._tg_sw_parse(_tqs_xc(f"    func testA() throws {{ {body} }}")), "T/A.swift")
        return sorted((t.split(":", 1)[1], len(v)) for (_r, _o, t), v in hits.items())
    got = [m._tg_sw_traits([x])[0] for x in ('@Test(.enabled("n", { a }))', '@Test(.enabled("n", { b }))', '@Test(.disabled("n", { a }))', '@Test(.enabled("n") { a })')]
    check("S5 條件閉包寫在括號裡", got == ["跳過:.enabled({a})", "跳過:.enabled({b})", "跳過:.disabled({a})", "跳過:.enabled({a)"], got)
    want = {"try XCTSkipIf(a); try XCTSkipIf(b)": [("XCTSkipIf(a)", 1), ("XCTSkipIf(b)", 1)], "try XCTSkipUnless(a); try XCTSkip()": [("XCTSkip()", 1), ("XCTSkipUnless(a)", 1)], "try XCTSkipIf(XCTSkipIf(a))": [("XCTSkipIf(XCTSkipIf(a))", 1)],
            "try XCTSkipUnless(XCTSkipIf(a))": [("XCTSkipUnless(XCTSkipIf(a))", 1)], "withKnownIssue { try XCTSkipIf(a) }": [("XCTSkipIf(a)", 1), ("withKnownIssue()", 1)], "withKnownIssue({ try XCTSkipIf(a) })": [("XCTSkipIf(a)", 1), ("withKnownIssue()", 1)]}
    got = {x: skips(x) for x in want}
    check("S5 跳過寫在另一個跳過的條件裡只算一次,其他都各算", got == want, got)
    want = {"@Test(.disabled(if: a), .enabled(if: b))": 2, "@Test(.disabled(if: .disabled(if: a)))": 1, "@Test(.disabled(\"x\"), .enabled(if: b))": 2, "@Test([.disabled(if: a), .enabled(if: b)])": 2, "@Test([.disabled(), .enabled(if: b)])": 2}
    got = {x: len(m._tg_sw_traits([x])) for x in want}
    check("S5 每個停用特徵各一個", got == want, got)

    def ident(tail, times, limit=None):
        body = "\n".join(["XCTAssertEqual(f(" + "a + " * 700 + tail + "), 1)"] * times)
        f = m._tg_sw_parse(_tqs_xc(f"    func testA() {{\n{body}\n    }}"))["fns"]
        old = m._TG_SW_MAX_TEXT
        m._TG_SW_MAX_TEXT = limit or old
        try:
            return m._tg_sw_statements(next(iter(f.values())))
        finally:
            m._TG_SW_MAX_TEXT = old
    a, b, c = ident("x", 3, 6000), ident("y", 3, 6000), ident("x", 3)
    check("S13 額度內逐字、超過才用摘要,尾巴變了身分照樣變", [len(x) > 2500 for x in a] == [True, True, False] and a[2] != b[2] and len(a[2]) < 2100 and len(set(c)) == 1, [len(x) for x in a + c])
    check("S13 短的斷言不管額度都逐字", m._tg_sw_statements(next(iter(m._tg_sw_parse(_tqs_xc("    func testA() { XCTAssertEqual(a, 1) }"))["fns"].values()))) == ["XCTAssertEqual(a, 1)"])
    ok = [m._tg_sw_parse("import Testing\n" + "#if A\n" * n + "@Test func a() { #expect(x == 1) }\n" + "#endif\n" * n)["ok"] for n in (100, 101)]
    side = m._tg_sw_parse("import Testing\n" + "#if A\n#else\n#endif\n" * 150 + "@Test func a() { #expect(x == 1) }\n")["ok"]
    check("S13 #if 疊 100 層可以、101 層不行;並排 150 組可以", ok == [True, False] and side, (ok, side))
    kinds = {p: m._tg_kind(p) for p in ("a/ShopTests/__Snapshots__/x.swift", "docs/__Snapshots__/x.swift", "a/ShopTests/x.swift")}
    check("S7 說明文件底下的不是快照基準", list(kinds.values()) == ["image", "swift", "swift"], kinds)
    W, A = "assert-weakened", "XCTAssertEqual($0, 3)"
    old = f"load {{ {A}; e.fulfill() }}; wait(for: [e], timeout: 1)"
    _tqf_table("S6 等待換成別的寫法", [(old, n, w) for n, w in (
        (f"load {{ {A} }}; RunLoop.main.run(until: d)", ""), (f"load {{ {A} }}; RunLoop.main.run(mode: .default, before: d)", ""), (f"load {{ {A} }}; sleep(1)", ""), (f"load {{ {A} }}; usleep(10)", ""), (f"load {{ {A} }}; g . wait ()", ""),
        (f"l.forEach {{ {A} }}", ""), (f"l.forEach({{ {A} }})", ""), (f"XCTContext.runActivity(named: n) {{ _ in {A} }}", ""), (f"load {{ x in l.forEach {{ {A} }} }}", W), (f"load {{ {A} }}; app.run()", W), (f"load {{ {A} }}; t.asleep(1)", W),
        (f"await go()\n        load {{ {A} }}", W), (f"await go(); load {{ {A} }}", W), (f"if c {{ {A} }}", ""), (f"l.forEach {{ x in load {{ {A} }} }}", W))], xct=True, rules=(W,))
    _tqf_table("S5 repeat 尾端與一般 while", [("\n        XCTAssertEqual(a, 1)", f"{b}\n        XCTAssertEqual(a, 1)", w) for b, w in (
        ("repeat { n += 1 }\n        while l.has({ i in return i }) { return }", ""), ("if c { n += 1 }\n        while n < 5 { return }", "skip-added"), ("repeat { n += 1 } while n < 3 ; l.map { return }", ""))], xct=True, rules=("skip-added",))


def t_tq_guard_sw_syntax_callbacks():
    """[S6] 等待拿掉時,只看原本負責通知「做完了」的那個回呼:斷言還留在裡面(隔幾層都算)就列。
    守的錯:改成 await 的正常改寫,因為旁邊有驗例外、map 這類當場跑完的閉包而被擋;或回呼裡多包一層 forEach 就看不到。"""
    W, A = "assert-weakened", "XCTAssertEqual($0, 3)"
    e, w = "e.fulfill()", "; wait(for: [e], timeout: 1)"
    sync = ["XCTAssertThrowsError(try sut.check(-1)) { err in XCTAssertEqual(err as? E, .bad) }", "XCTAssertNoThrow(try withExtendedLifetime(x) { XCTAssertEqual(x, 1) })", "DispatchQueue.main.sync { XCTAssertEqual(n, 1) }",
            "r.map { XCTAssertEqual($0, 1) }", "autoreleasepool { XCTAssertEqual(n, 1) }", "ctx.performAndWait { XCTAssertEqual(n, 1) }", "let v = { XCTAssertEqual(n, 1); return 1 }()", "custom(1) { XCTAssertEqual(n, 1) }"]
    rows = [(f"sut.load {{ {A}; {e} }}{w}; {x}", f"let r = await sut.load(); XCTAssertEqual(r, 3); {x}", "") for x in sync]
    rows += [(f"autoreleasepool {{ load {{ {A}; {e} }} }}{w}", f"let r = await load(); autoreleasepool {{ {A} }}", ""), (f"l.forEach {{ {A}; {e} }}{w}", f"l.forEach {{ {A} }}", ""), (f"let v = {{ {A}; {e} }}(){w}", f"let v = {{ {A} }}()", "")]
    # 同一個回呼的各種寫法:拿掉等待與通知,斷言還在裡面
    shapes = ["sut.load {{ {0} }}", "sut.load(id: 1) {{ r in {0} }}", "sut.load(id: f(1), done: {{ r in {0} }})", "sut.load({{ {0} }})", "sut.load(1, {{ {0} }})", "sut.onDone = {{ r in {0} }}; sut.go()", "let done: (Int) -> Void = {{ r in {0} }}; sut.go(done)",
              "func done(_ r: Int) {{ {0} }}; sut.go(done)", "sut.load {{ p() }} onError: {{ {0} }}", "sut.load<Int> {{ {0} }}", "sut.load ( id : 1 ) {{ {0} }}", "sut?.load? {{ {0} }}", "Task {{ {0} }}", "DispatchQueue.main.async {{ {0} }}", "sut.`load` {{ {0} }}"]
    inside = [A, f"r.forEach {{ {A} }}", f"XCTContext.runActivity(named: n) {{ _ in {A} }}", f"if ok {{ {A} }}", f"r.map {{ x in x.forEach {{ {A} }} }}", f"XCTAssertNoThrow(try g {{ {A} }})"]
    rows += [(x.format(f"{y}; {e}") + w, x.format(y), W) for x in shapes for y in inside]
    rows += [(f"p.sink(receiveCompletion: {{ _ in {e} }}, receiveValue: {{ {A} }}){w}", f"p.sink(receiveCompletion: {{ _ in }}, receiveValue: {{ {A} }})", W), (f"p.sink {{ _ in {e} }} receiveValue: {{ {A} }}{w}", f"p.sink {{ _ in }} receiveValue: {{ {A} }}", W),
             (f"s.onValue = {{ {A} }}; s.load {{ {e} }}{w}", f"s.onValue = {{ {A} }}; s.load {{ }}", W), (f"load {{ {A}; {e} }}{w}", f"Task {{ {A} }}", W), (f"load {{ {A}; {e} }}{w}", f"q.asyncAfter(deadline: t) {{ {A} }}", W),
             (f"await confirmation {{ c in l.forEach {{ x in load {{ {A}; c() }} }} }}", f"l.forEach {{ x in load {{ {A} }} }}", W), (f"await confirmation {{ c in l.forEach {{ {A}; c() }} }}", f"l.forEach {{ {A} }}", "")]
    # 專案自己的非同步方法也會叫 sync、map:通知寫在裡面、外面又沒有別的回呼時,它就是那個回呼
    rows += [(f"sut.{x} {{ {A}; {e} }}{w}", f"sut.{x} {{ {A} }}", W) for x in ("sync", "map", "compactMap", "filter", "allSatisfy", "sync(id: 1)")]
    rows += [(f"load {{ r in r.{x} {{ {A}; {e} }} }}{w}", f"let r = await load(); r.{x} {{ {A} }}", "") for x in ("sync", "map", "filter")]
    rows += [(f"load {{ r in r.map {{ {A}; {e} }} }}{w}", f"load {{ r in r.map {{ {A} }} }}", W), (f"s.map = {{ {A}; {e} }}; s.go(){w}", f"s.map = {{ {A} }}; s.go()", W), (f"load {{ Task {{ {A}; {e} }} }}{w}", f"load {{ {A} }}", W)]
    # 通知不在寫斷言的那個回呼裡
    rows += [(f"let done = {{ {e} }}; load {{ {A}; done() }}{w}", f"let done = {{ }}; load {{ {A}; done() }}", W), (f"func done() {{ {e} }}; load {{ {A}; done() }}{w}", f"func done() {{ }}; load {{ {A}; done() }}", W),
             (f"sut.load(onValue: {{ {A} }}, onDone: e.fulfill){w}", f"sut.load(onValue: {{ {A} }}, onDone: {{}})", W), (f"p.done {{ {A} }}.ensure {{ {e} }}{w}", f"p.done {{ {A} }}", W),
             (f"p.handleEvents(receiveOutput: {{ _ in {e} }}).sink {{ {A} }}{w}", f"p.sink {{ {A} }}", W), (f"s.onFinish = {{ {e} }}; s.load {{ {A} }}{w}", f"s.load {{ {A} }}", W)]
    rows += [(o + "; XCTAssertEqual(n, 1)", c + "; XCTAssertEqual(n, 1)", W) for o, c, _w in rows[-6:]]             # 回呼外面另有斷言也一樣
    rows += [(f"load {{ x = $0; {e} }}{w}; custom {{ {A} }}", f"x = await load(); custom {{ {A} }}", "")]
    rows += [(f"load {{ {A}; save {{ {A}; {e} }} }}{w}", f"load {{ {A}; {A} }}", W), (f"load {{ {A}; save {{ {e} }} }}{w}", f"load {{ {A} }}", W),
             (f"withDeps {{ $0.a = b }} operation: {{ load {{ {A}; {e} }} }}{w}", f"await withDeps {{ $0.a = b }} operation: {{ x = await load(); {A} }}", "")]
    rows += [(f"s.sync {{ r in r.map {{ {A}; {e} }} }}{w}", f"s.sync {{ r in {A} }}", W), (f"s.sync {{ r in r.map {{ {A}; {e} }} }}{w}", f"let r = await s.sync(); r.map {{ {A} }}", ""), (f"s.withLock = {{ {A}; {e} }}; s.go(){w}", f"s.withLock = {{ {A} }}; s.go()", W),
             (f"load {{ {A}; await {e} }}{w}", f"load {{ {A} }}", W), (f"load {{ custom {{ {A} }}; {e} }}{w}", f"let r = await load(); custom {{ {A} }}", ""), (f"load {{ run([{{ {A}; {e} }}]) }}{w}", f"let r = await load(); run([{{ {A} }}])", "")]
    # 斷言本來就寫在等完之後的,改成 await 之後留在別種閉包裡不列
    rows += [(f"load {{ x = $0; {e} }}{w}; XCTAssertEqual(x, 3)", f"x = await load(); custom {{ {A} }}", ""), (f"load {{ x = $0; {e} }}{w}; x.map {{ {A} }}", f"x = await load(); x.map {{ {A} }}", ""),
             (f"withDeps {{ $0.a = b }} operation: {{ load {{ x = $0; {e} }}{w}; {A} }}", f"withDeps {{ $0.a = b }} operation: {{ x = await load(); {A} }}", ""), (f"withDeps {{ $0.a = b }} operation: {{ load {{ {A}; {e} }}{w} }}", f"withDeps {{ $0.a = b }} operation: {{ x = await load(); {A} }}", ""),
             (f"withDeps {{ $0.a = b }} operation: {{ load {{ {A}; {e} }}{w} }}", f"withDeps {{ $0.a = b }} operation: {{ load {{ {A} }} }}", W), (f"load {{ MainActor.assumeIsolated {{ {A}; {e} }} }}{w}", f"let r = await load(); MainActor.assumeIsolated {{ {A} }}", ""),
             (f"await confirmation {{ c in r.map {{ {A} }}; load {{ {A}; c() }} }}", f"let r = await load(); r.map {{ {A} }}; {A}", ""), (f"await confirmation {{ c in s.sync {{ {A}; c() }} }}", f"s.sync {{ {A} }}", W)]
    rows += [(f"load {{ {A}; {e} }}", f"load {{ {A} }}", ""), (f"load {{ {A}; {e} }}{w}", "load { }; XCTAssertEqual(a, 1)", ""), (f"load {{ {A}; {e} }}{w}", f"load {{ {A} }}; wait(for: [g], timeout: 1)", "")]
    _tqf_table("S6 等待拿掉時看哪個閉包", rows, xct=True, rules=(W,))


def t_tq_guard_sw_syntax_custom_traits():
    """[S5] 停用條件可以先取名字再掛到很多支測試上(extension Trait 裡的靜態成員、ConditionTrait 型別的變數):改定義就能停掉一整批,要列。
    守的錯:只看 @Test、@Suite 上寫的字樣。真實專案這樣寫(WordPress iOS 的 enabledOnCI)。"""
    X = "import Testing\n\n"
    ext = X + "extension Trait where Self == ConditionTrait {\n    static var needsServer: Self { BODY }\n}\n"
    on = ext.replace("BODY", ".enabled(if: Server.isUp)")
    V = {"tq/skip-added": 1}
    P = "Shared/Traits.swift"
    _tqs_run([("S5 定義改成一律停用", on, ext.replace("BODY", ".disabled()"), V), ("S5 條件換掉", on, on.replace("Server.isUp", "false"), V), ("S5 說明換字不列", on.replace("isUp", 'isUp, "a"'), on.replace("isUp", 'isUp, "b"'), {}),
              ("S5 沒改", on, on + "// x\n", {}), ("S5 新的定義檔", None, on, V), ("S5 拿掉停用不列", ext.replace("BODY", ".disabled()"), ext.replace("BODY", "Self()"), {}),
              ("S5 public、寫型別全名", X + "public extension Testing.TestTrait {\n    static func f() -> Self { Self() }\n}\n", X + "public extension Testing.TestTrait {\n    static func f() -> Self { .disabled(\"x\") }\n}\n", V),
              ("S5 變數帶型別", X + "let slow: ConditionTrait = .enabled(if: a)\n", X + "let slow: ConditionTrait = .disabled()\n", V), ("S5 函式回傳", X + "func slow() -> ConditionTrait {\n    .enabled(if: a)\n}\n", X + "func slow() -> any TestTrait {\n    .enabled(if: b)\n}\n", V),
              ("S5 型別名直接叫", X + "let slow = ConditionTrait.enabled(if: a)\n", X + "let slow = ConditionTrait.disabled()\n", V), ("S5 回傳帶特徵的陣列", X + "var all: [any TestTrait] { [.enabled(if: a)] }\n", X + "var all: [any TestTrait] { [.enabled(if: a), .disabled()] }\n", V),
              ("S5 同檔別的 .disabled 不列", on + "func v() -> V { V().padding() }\n", on + "func v() -> V { V().disabled(true) }\n", {}), ("S5 別的型別的擴充不列", X + "extension View {\n    func f() { }\n}\n", X + "extension View {\n    func f() { x.disabled(true) }\n}\n", {}),
              ("S5 大括號換行寫", X + "extension Trait\n    where Self == ConditionTrait\n{\n    static var a: Self { Self() }\n}\n", X + "extension Trait\n    where Self == ConditionTrait\n{\n    static var a: Self { .disabled() }\n}\n", V),
              ("S5 等號後面換行", X + "let slow: ConditionTrait =\n    .enabled(if: a)\n", X + "let slow: ConditionTrait =\n    .disabled()\n", V), ("S5 變數定義的下一行不算", X + "let slow: ConditionTrait = a\nlet v = b\n", X + "let slow: ConditionTrait = a\nlet v = b.disabled(true)\n", {}),
              ("S5 特徵寫在別種型別的名字裡不算", X + "extension TraitView {\n    var a: V { b }\n}\n", X + "extension TraitView {\n    var a: V { b.disabled(true) }\n}\n", {}),
              ("S5 註解與字串不算", ext.replace("BODY", "Self()"), ext.replace("BODY", 'Self(".disabled()") /* .disabled() */'), {})], path=P)
    self_call = [("S5 省略開頭的點", on.replace(".enabled", "enabled"), ext.replace("BODY", "disabled()"), V), ("S5 省略點、換條件", on.replace(".enabled", "enabled"), ext.replace("BODY", "enabled(if: false)"), V), ("S5 只是拿掉點不列", on, on.replace(".enabled", "enabled"), {}),
                 ("S5 大括號放下一行", X + "func slow() -> ConditionTrait\n{\n    .enabled(if: a)\n}\n", X + "func slow() -> ConditionTrait\n{\n    .enabled(if: false)\n}\n", V),
                 ("S5 條件只是換行不列", on, on.replace("(if: Server.isUp)", "(\n        if: Server\n            .isUp)"), {}),
                 ("S5 三元分行寫", X + "let slow: ConditionTrait = onCI\n    ? .enabled(if: a)\n    : .enabled(if: true)\n", X + "let slow: ConditionTrait = onCI\n    ? .enabled(if: a)\n    : .enabled(if: false)\n", V)]
    _tqs_run(self_call, path=P)
    _tqs_run([("S5 沒匯入 Testing 的不比", "extension Trait {\n    var a: Self { b }\n}\n", "extension Trait {\n    var a: Self { b.disabled() }\n}\n", {})], path="Sources/App/Trait.swift")
    T = "    @Test func total() { #expect(sum() == 3) }"
    D = "extension Trait where Self == ConditionTrait { static var flaky: Self { .disabled(\"flaky\") } }\n"
    _tqs_run([("S5 同一支測試檔裡新增定義並掛上", _tqs_st(T), _tqs_st(T.replace("@Test", "@Test(.flaky)")) + D, V), ("S5 屬性上的停用不重複算", _tqs_st(T) + D, _tqs_st(T.replace("@Test", '@Test(.disabled("x"))')) + D, V),
              ("S5 屬性上寫型別全名也只算一次", _tqs_st(T) + D, _tqs_st(T.replace("@Test", '@Test(ConditionTrait.disabled("x"))')) + D, V), ("S5 屬性上型別全名換條件", _tqs_st(T.replace("@Test", "@Test(ConditionTrait.enabled(if: a))")), _tqs_st(T.replace("@Test", "@Test(ConditionTrait.enabled(if: b))")), V)])


def t_tq_guard_sw_syntax_encodings():
    """[S13] UTF-16 帶 BOM 的測試檔編譯器收,比對也要讀得懂,不能一條都不列;[S11] JSON 輸出裡的外來字不帶原樣的隱形控制字元。"""
    a = _tqs_xc("    func testA() { XCTAssertEqual(total(), 3) }")
    for enc in ("utf-16-le", "utf-16-be"):
        bom = "\ufeff".encode(enc)
        root, b, commit = _tqg_repo({_TQS_T: "x\n"})
        (root / _TQS_T).write_bytes(bom + a.encode(enc))
        b = commit({"n.txt": "1"})
        (root / _TQS_T).write_bytes(bom + a.replace("XCTAssertEqual(total(), 3)", "total()").encode(enc))
        rules = _tqg_rules(root, b, commit({"n.txt": "2"}))
        check(f"S13 {enc} 的測試檔拿掉斷言要列", ("tq/assert-weakened", _TQS_T) in rules, rules)
    bad = "A\u202e\u2028\u009b"
    root, b, commit = _tqg_repo({"Shop.xctestplan": _tqs_plan([_tqs_target()])})
    h = commit({"Shop.xctestplan": _tqs_plan([_tqs_target(skippedTests=[bad + "/test()"])])})
    r = subprocess.run([sys.executable, GRAPHCTL, "test-guard", "--diff", f"{b}..{h}", "--repo", str(root), "--json"], capture_output=True, text=True, encoding="utf-8")
    d = json.loads(r.stdout)
    check("S11 JSON 裡沒有原樣的隱形控制字元,讀回來值不變", not set(bad[1:]) & set(r.stdout) and bad in d["candidates"][0]["ident"], (r.stdout[:300], r.stderr[-200:]))


def t_tq_guard_sw_syntax_callees():
    """[S6] 一個大括號交給誰,逐格對。"""
    m = _tqg_module()
    want = {"a { x }": [("a", False)], "s.a(1) { x }": [("a", False)], "s.a(f(1), do: { x })": [("a", False)], "a({ x })": [("a", False)], "a(1, { x })": [("a", False)], "s.b = { x }": [("b", True)], "let b: (Int) -> Void = { x }": [("b", True)], "let b = { x }": [("b", True)],
            "a { x } on: { y } off: { z }": [("a", False)] * 3, "a(1) { x } on: { y }": [("a", False)] * 2, "a { b { x } }": [("a", False), ("b", False)], "a<Int> { x }": [("a", False)], "a? { x }": [("a", False)], "let v = { x }()": [], "[{ x }]": [("", False)], "a(b: [{ x }])": [("", False)],
            "func g(_ n: Int) { x }": [("g", False)], "if c { x }": [], "x == { y }": [("", False)], "s . a ( 1 ) { x }": [("a", False)], "a() { x }": [("a", False)], "b(1); { x }": [("", False)], "a! { x }": [("a", False)], "s.`in` = { x }": [("`  `", True)], "let b: Int; c = { x }": [("c", True)],
            "a<B<C>> { x }": [("", False)], "a  =  { x }": [("a", True)], "a { x }on:{ y }": [("a", False)] * 2}
    got = {}
    for src in want:
        f = next(iter(m._tg_sw_parse(_tqs_xc(f"    func testA() {{ {src} }}"))["fns"].values()))
        got[src] = [(nm, st) for _o, _e, nm, st in m._tg_sw_closures(f)]
    check("S6 大括號交給誰", got == want, {x: got[x] for x in want if got[x] != want[x]})


def t_tq_guard_sw_syntax_trait_defs():
    """[S5] 哪些寫法算自訂特徵的定義、範圍到哪裡,逐格對。"""
    m = _tqg_module()
    D, B = ".disabled()", ".disabled(if:b)"
    want = {}
    for head in ("extension Trait", "extension TestTrait", "extension SuiteTrait", "extension ConditionTrait", "extension  Testing . Trait", "public extension Trait where Self == ConditionTrait"):
        want[head + " { static var a: Self { .disabled() } }"] = [D]
    for ty in ("ConditionTrait", "TestTrait", "SuiteTrait", "any TestTrait", "some SuiteTrait", "Testing.ConditionTrait", "[any TestTrait]", "[ ConditionTrait]"):
        want[f"let a: {ty} = .disabled()"] = want[f"func a() -> {ty} {{ .disabled() }}"] = [D]
        want[f"let a:{ty} = b"] = []
    want.update({"let a = ConditionTrait.disabled()": [D], "let a = ConditionTrait . disabled()": [D], "extension Trait { var a: ConditionTrait { .disabled() }; var b: ConditionTrait { .disabled(if: b) } }": [D, B],
                 "extension MyTrait { var a: Self { .disabled() } }": [], "extension Traits { var a: Self { .disabled() } }": [], "let a: MyConditionTrait = .disabled()": [], "let a: TestTraits = .disabled()": [], "let a = MyConditionTrait.disabled()": [], "myextension Trait { x.disabled() }": [],
                 "let a: ConditionTrait = b\nx.disabled()": [], "let a: ConditionTrait =\n.disabled()\nx.disabled(if: b)": [D], "let a: ConditionTrait\nfunc f() { x.disabled() }": [], "extension Trait\n{\nvar a: Self { .disabled() }\n}\nfunc f() { x.disabled(if: b) }": [D],
                 "let a: ConditionTrait = .enabled(\"n\") { on }": [".enabled({on)"], "let a: ConditionTrait = .disabled(if: x.enabled(if: y))": [".disabled(if:x.enabled(if:y))"], "let a: ConditionTrait = .disabled()": [D], "extension Trait": [], "let a: ConditionTrait =\nc ? b : .disabled()\nx.disabled(if: b)": [D], "let a: ConditionTrait = c ?\nb : .disabled()\nx.disabled(if: b)": [D], "let a: ConditionTrait = c ? b :\nd ?? .disabled()\nx.disabled(if: b)": [D],
                 "let a: ConditionTrait\nwhereabouts.disabled()": [], "extension Trait { static func a() -> Self { guard enabled { b }; while disabled { c } } }": [],
                 "extension Trait { static var a: Self { disabled() } }": [D], "extension Trait { static func a() -> Self { return disabled(if: b) } }": [B], "extension Trait { static var a: Self { enabled { on } } }": [".enabled({on)"], "extension Trait { static func a(_ enabled: Bool) -> Self { if enabled { b } } }": [],
                 "extension Trait { static func disabled(_ n: Int) -> Self { .enabled(if: b) } }": [".enabled(if:b)"], "extension Trait { static func  enabled(n: Int) -> Self { b } }": [], "extension Trait { static var a: Self { isdisabled() } }": [], **{f"func a(_ enabled: Bool) -> ConditionTrait {{ {h} {{ b }}; return c }}": [] for h in ("if !enabled", "if b && enabled", "if b, enabled", "if b || disabled", "switch enabled", "if b == enabled", "guard b, enabled else { d }; if enabled")},
                 "extension Trait { static var a: Self { return enabled { on } } }": [".enabled({on)"], "let a: ConditionTrait = enabled { on }": [".enabled({on)"], "extension Trait { static var a: Self {\nenabled { on }\n} }": [".enabled({on)"], "let a: ConditionTrait = b.isEnabled ? c : d": [],
                 "func a() -> ConditionTrait\n{\n.disabled()\n}\nx.disabled(if: b)": [D], "func a() -> ConditionTrait\n\n{\n.disabled()\n}": [D], "func a<T>(_ t: T) -> ConditionTrait\nwhere T: P\n{\n.disabled()\n}": [D], "let a: ConditionTrait = c\n? .disabled()\n: .disabled(if: b)\nx.disabled()": [D, B],
                 "let a: ConditionTrait = c ?\n.disabled() :\n.disabled(if: b)\nx.disabled()": [D, B], "let a: ConditionTrait = c ? .enabled { on } : .disabled()": [".enabled({on)", D], "let a: ConditionTrait = c ? .enabled {\non\n} : .disabled()\nx.disabled(if: b)": [".enabled({on)", D],
                 "let a: ConditionTrait?\nx.disabled()": [], "let a: ConditionTrait = ConditionTrait\n.disabled()": [D], "@Test(ConditionTrait.disabled()) func a() {}": [], "@Suite(\"n\", ConditionTrait.disabled()) struct A {}": [], "@Testing.Test(ConditionTrait.disabled()) func a() {}": [], "@Test func a() { b(ConditionTrait.disabled()) }": [D],
                 "@Test(ConditionTrait.disabled()) func a() {}\nlet b: ConditionTrait = .disabled(if: b)": [B], "@Test(": [], "extension Trait { static var a: Self { disabled(if: b)": [B]})
    # 省略點又接大括號:寫在小括號、中括號裡,或 case、標籤、閉包的 in 後面的,一定是呼叫;條件裡逗號後面的、for … in 後面的是一般的值
    E = ["{on"]
    want.update({"extension Trait { static var a: Self { " + body + " } }": w for body, w in {
        "make(enabled { on })": E, "make(b, enabled { on })": E, "make(n: enabled { on })": E, "[enabled { on }]": E, "[.tags(.a), enabled { on }]": E, "switch e { case .ci: enabled { on } }": E, "switch e { default: enabled { on } }": E,
        "make { _ in enabled { on } }": E, "c ? enabled { on } : b": E, "if a, enabled { b }": [], "if f(a), enabled { b }": [], "if [a].isEmpty, enabled { b }": [], "for x in enabled { b }": [], "make { for x in enabled { b } }": [], "for (i, x) in enabled { b }": [],
        "make(b); if a, enabled { b }": [], "make({ if enabled { b } })": [], "make(f { b }, enabled { on })": E, "make { _ in b && enabled { on } }": [], "make { x in f(x) || enabled { on } }": [], "b; enabled { on }": E,
        "for x in y { }; make { _ in enabled { on } }": E, "if b != enabled { c }": [], "if b <= enabled { c }": [], "if b >= enabled { c }": [], "if b == enabled { c }": [], "make(disabled { on })": [".disabled({on)"], "if make { b }, enabled { c }": []}.items()})
    want = {k: [".enabled(" + x + ")" if x[0] == "{" else x for x in v] for k, v in want.items()}
    got = {}
    for src in want:
        p = m._tg_sw_parse("import Testing\n" + src)
        got[src] = [x.split(":", 1)[1] for x, _p in m._tg_sw_trait_defs(p["blank"], p["keep"], p["bmap"])]
    check("S5 自訂特徵的定義", got == want, {x: got[x] for x in want if got[x] != want[x]})


def t_tq_guard_sw_syntax_skip_context():
    """[S5] 跳過外面包著的條件也算在內:把「在雲端才跳過」改成一律跳過要列。
    守的錯:只數跳過呼叫有幾個,外面的 if、guard、case、#if 拿掉或換成恆成立時個數沒變、什麼都不列。"""
    K, A = "skip-added", "XCTAssertEqual(total(), 90)"
    calls = ["throw XCTSkip()", 'throw XCTSkip("x")', "XCTExpectFailure()", "try Test.cancel()", "try XCTSkipIf(b)", "return"]
    rows = []
    for c in calls:
        c += ";" * (c == "return")                          # 不加分號的話,下一行那句會跟著 return 跑
        rows += [(f"if isCI {{ {c} }}; {A}", f"{c}; {A}", K), (f"guard hasNet else {{ {c} }}; {A}", f"guard false else {{ {c} }}; {A}", K), (f"if isCI {{ {c} }}; {A}", f"if true {{ {c} }}; {A}", K),
                 (f"if a {{ if b {{ {c} }} }}; {A}", f"if b {{ {c} }}; {A}", K), (f"if a {{ p() }} else {{ {c} }}; {A}", f"if b {{ p() }} else {{ {c} }}; {A}", K), (f"if a {{ p() }} else if b {{ q() }} else {{ {c} }}; {A}", f"if c {{ p() }} else if b {{ q() }} else {{ {c} }}; {A}", K),
                 (f"switch s {{ case .a: {c}\n case .b: p() }}; {A}", f"switch s {{ case .a, .b: {c} }}; {A}", K), (f"switch s {{ case .a: {c}\n default: p() }}; {A}", f"switch t {{ case .a: {c}\n default: p() }}; {A}", K),
                 (f"\n#if targetEnvironment(simulator)\n{c}\n#endif\n{A}", f"\n{c}\n{A}", K), (f"\n#if A\np()\n#else\n{c}\n#endif\n{A}", f"\n#if B\np()\n#else\n{c}\n#endif\n{A}", K),
                 # 條件沒變:排版、別的敘述、包一層一定會跑的區塊都不算
                 (f"if isCI {{ {c} }}; {A}", f"if   isCI\n{{\n log(1)\n {c}\n}}; {A}", ""), (f"if isCI {{ {c} }}; {A}", f"do {{ if isCI {{ {c} }} }}; {A}", ""), (f"if a {{ p() }} else {{ {c} }}; {A}", f"if a {{ q() }}\n else {{ {c} }}; {A}", ""),
                 (f"switch s {{ case .a: p(); case .b: {c} }}; {A}", f"switch s {{ case .a: q(); case .b: {c} }}; {A}", ""), (f"if a {{ p() }}; if b {{ {c} }}; {A}", f"if c {{ p() }}; if b {{ {c} }}; {A}", "")]
    k = "throw XCTSkip()"
    rows += [(f"{h} {{ {k} }}; {A}", f"{k}; {A}", K) for h in ("for x in xs", "while a", "do { try f() } catch")] + [(f"do {{ try f() }} catch is A {{ {k} }}; {A}", f"do {{ try f() }} catch {{ {k} }}; {A}", K), (f"if a {{ p() }} else if b {{ {k} }}; {A}", f"if c {{ p() }} else if b {{ {k} }}; {A}", K)]
    # switch 裡面的 if case、for case 不是它的分支
    rows += [(f"switch s {{ case .a: if case .b = t {{ p() }}; {c}\n default: p() }}; {A}", f"switch s {{ case .a: if case .b = t {{ q() }}; {c}\n default: p() }}; {A}", "") for c in (k, "return;")]
    rows += [(f"switch s {{ case .a: for {h} case .b in t {{ p() }}; {k}\n default: p() }}; {A}", f"switch s {{ case .a: for {h} case .b in t {{ q() }}; {k}\n default: p() }}; {A}", "") for h in ("await", "try", "try await")]
    rows += [(f"switch s {{ case .a: guard let u, case .b = u else {{ p() }}; {k}\n default: p() }}; {A}", f"switch s {{ case .a: guard let u, case .b = u else {{ q() }}; {k}\n default: p() }}; {A}", ""),
             (f"switch s {{ case .a: XCTFail(); if case .b = t {{ p() }}; return\n default: p() }}; {A}", f"switch s {{ case .a: XCTFail(); if case .b = t {{ p() }}; q(); return\n default: p() }}; {A}", ""), (f"switch s {{ case .a: {A}\n default: p() }}; {A}", f"switch s {{ case .a: XCTFail(); if case .b = t {{ p() }}; return\n default: p() }}; {A}; {A}", "")]
    _tqf_table("S5 跳過外面的條件", rows, xct=True, rules=(K,))
    V = {"tq/skip-added": 1}
    T = "    func testA() { XCTAssertEqual(sum(), 3) }"
    up = "    override func setUpWithError() throws { BODY }"
    f = lambda body, pre="": _tqs_xc(pre, up.replace("BODY", body), T)
    guarded = "\n#if targetEnvironment(simulator)\n        throw XCTSkip()\n#endif\n    "
    _tqs_run([("S5 setUp 裡的條件拿掉", f("if isCI { throw XCTSkip() }"), f("throw XCTSkip()"), V), ("S5 setUp 裡的 #if 拿掉", f(guarded), f("throw XCTSkip()"), V), ("S5 setUp 裡條件沒變", f("if isCI { throw XCTSkip() }"), f("p(); if isCI { throw XCTSkip() }"), {}),
              *((f"S5 {h} 外面多包一層 #if,跳過本身沒變", _tqs_xc(f"    {h} {{ XCTSkip() }}", T), _tqs_xc(f"#if DEBUG\n    {h} {{ XCTSkip() }}\n#endif", T), {}) for h in ("init()", "func off()", "deinit")),
              ("S5 整支檔外面多包一層 #if,跳過本身沒變", f("throw XCTSkip()"), "#if canImport(UIKit)\n" + f("throw XCTSkip()") + "#endif\n", {"tq/not-run": 1})])
    m = _tqg_module()
    long = "a" * 5000
    tags = [sorted(k[2] for k in m._tg_sw_test_hits(m._tg_sw_parse(_tqs_xc(f"    func testA() throws {{ if {long}{x} {{ throw XCTSkip() }} }}")), "T/A.swift")) for x in "bc"]
    check("S5 很長的條件換了尾巴,身分還是不同,而且不會整段照印", tags[0] != tags[1] and len(tags[0][0]) < 500, [len(t[0]) for t in tags])


def t_tq_guard_sw_syntax_other_waits():
    """[S6] 不是 XCTest 的等待:接續(continuation)、號誌、群組。官方遷移指南教的寫法;拿掉之後回呼裡的斷言一樣沒人等。"""
    W, A = "assert-weakened", "#expect(r == 3)"
    rows = [(f"await {n} {{ k in load {{ r in {A}; k.resume() }} }}", f"load {{ r in {A} }}", W) for n in ("withCheckedContinuation", "withUnsafeContinuation")]
    rows += [(f"try await {n} {{ (k: CheckedContinuation<Void, Error>) in load {{ r in {A}; k.resume() }} }}", f"load {{ r in {A} }}", W) for n in ("withCheckedThrowingContinuation", "withUnsafeThrowingContinuation")]
    rows += [(f"await withCheckedContinuation({{ k in load {{ r in {A}; k.resume() }} }})", f"load {{ r in {A} }}", W), (f"let s = S(value: 0); load {{ r in {A}; s.signal() }}; s.wait()", f"load {{ r in {A} }}", W), (f"g.enter(); load {{ r in {A}; g.leave() }}; g.wait()", f"load {{ r in {A} }}", W),
             (f"load {{ r in {A}; s.signal() }}; _ = s.wait(timeout: .now() + 1)", f"load {{ r in {A} }}", W), (f"await Task {{ {A} }}.value", f"Task {{ {A} }}", W),
             (f"let t = Task {{ {A} }}; _ = await t.result", f"Task {{ {A} }}", W), (f"let t = Task {{ {A} }}; _ = await t.value", f"let t = Task {{ {A} }}; _ = await t.result", ""),
             # 正常改寫
             (f"await withCheckedContinuation {{ k in load {{ r in {A}; k.resume() }} }}", f"let r = await load(); {A}", ""), (f"let r = await withCheckedContinuation {{ k in load {{ k.resume(returning: $0) }} }}; r.map {{ r in {A} }}", f"let r = await load(); r.map {{ r in {A} }}", ""),
             (f"load {{ r in {A}; s.signal() }}; s.wait()", f"let r = await load(); custom {{ {A} }}", ""), (f"load {{ r in {A}; s.signal() }}; s.wait()", f"load {{ r in {A}; e.fulfill() }}; await fulfillment(of: [e])", ""), (f"load {{ x = $0; s.signal() }}; s.wait(); custom {{ {A} }}", f"x = await load(); custom {{ {A} }}", ""),
             # 回呼裡自己另外等一個群組,外面的等待才是等它的
             (f"load {{ r in {A}; g.wait(); e.fulfill() }}; wait(for: [e], timeout: 1)", f"load {{ r in {A} }}", W),
             # 固定睡一下不算等待:拿掉它多半是好的改寫
             (f"custom {{ {A} }}; sleep(1)", f"custom {{ {A} }}", "")]
    _tqf_table("S6 接續、號誌、群組的等待", rows, rules=(W,))
