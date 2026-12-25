# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_swift_tq_guard:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve。
# ruff: noqa: F821
# ── Swift 測試比對(Projects/iOS測試防竄改_計劃):預期值照計劃〈預期值表〉 ──
_TQS_T = "Shop/ShopTests/CartTests.swift"
_TQS_BASE = "    @Test func base() { #expect(f() == 1) }"
_TQS_CONFIG = {"test_profile": "swift-xctest"}


def _tqs_st(*bodies, head="struct CartTests"):
    """一支 Swift Testing 測試檔。"""
    return f"import Testing\n@testable import Shop\n\n{head} {{\n" + "\n".join(bodies) + "\n}\n"


def _tqs_xc(*bodies, head="final class CartTests: XCTestCase"):
    """一支 XCTest 測試檔。"""
    return f"import XCTest\n@testable import Shop\n\n{head} {{\n" + "\n".join(bodies) + "\n}\n"


def _tqs_run(cases, path=_TQS_T):
    """[(標籤, 舊檔內容, 新檔內容, {規則: 筆數})…] → 每組先提交舊版再提交新版;整份候選要跟期望的規則與筆數一模一樣(多列、少列都紅)。"""
    root, _first, commit = _tqg_repo({"README.md": "x\n"})
    for label, old, new, want in cases:
        b = commit({path: old})
        h = commit({path: new})
        got = {}
        for c in _tqg_cands(root, b, h):
            got[c["rule"]] = got.get(c["rule"], 0) + 1
        check(label, got == want, got)


def _tqs_chg(label, old, new, want, mk=_tqs_st):
    return (label, mk(old), mk(new), want)


def t_tq_guard_sw_routing():
    """[S1] 有測試的 .swift 比兩版、正式碼不比;Swift 用自己的讀取額度,用完不影響 C# 與 Kotlin。
    守的錯:.swift 沒有任何一類收;正式碼被當測試;Swift 跟別的語言共用額度,大量 Swift 檔把別的測試檔擠掉。"""
    a = "    @Test func total() { #expect(sut.total == 90) }"
    _tqs_run([_tqs_chg("S1 期望值 90 改 100 → 一筆", a, a.replace("90", "100"), {"tq/expected-changed": 1})])
    _tqs_run([("S1 正式碼不比", "struct Cart { func testable() -> Int { 1 } }\n", "struct Cart { func testable() -> Int { 2 } }\n", {}),
              ("S1 沒有匯入 XCTest 的 func test() 不比", "struct P { func testRun() { a() } }\n", "struct P { }\n", {})], path="Sources/Shop/Cart.swift")
    ext = "extension CartTests {\n    func testPay() { XCTAssertEqual(a, 1) }\n    func testKeep() { XCTAssertEqual(b, 1) }\n}\n"
    _tqs_run([("S1 沒有匯入框架、但路徑像測試的 extension 檔照比", ext, ext.replace("    func testPay() { XCTAssertEqual(a, 1) }\n", ""), {"tq/test-removed": 1})],
             path="Shop/ShopTests/CartTests+Pay.swift")
    _tqs_run([("S1 只匯入 Testing 的檔,類別裡 test 開頭的方法不是測試", _tqs_st(a) + "class Probe: Base { func testPort() { ping() } }\n",
               _tqs_st(a) + "class Probe: Base { func testPort() { pong() } }\n", {})])
    m = _tqg_module()
    kt = _tqg_kt("    @Test\n    fun a() { assertEquals(1, f()) }")
    cs = _tqg_cs("    [Fact] public void A() { Assert.Equal(1, F()); }")
    files = {_TQG_T: kt, _TQG_CS: cs, _TQS_T: _tqs_st(a), "Shop/ShopTests/BigTests.swift": _tqs_st(a, "    // " + "x" * 4000)}
    root, b, commit = _tqg_repo(files)
    h = commit({_TQG_T: kt.replace("(1,", "(2,"), _TQG_CS: cs.replace("(1,", "(2,"), _TQS_T: _tqs_st(a.replace("90", "100")),
                "Shop/ShopTests/BigTests.swift": _tqs_st(a.replace("90", "100"), "    // " + "y" * 4000)})
    old = m._TG_MAX_TOTAL
    m._TG_MAX_TOTAL = 1500
    try:
        rules = _tqg_rules(root, b, h)
    finally:
        m._TG_MAX_TOTAL = old
    check("S1 Swift 把額度用完:Kotlin 與 C# 照樣比到", ("tq/expected-changed", _TQG_T) in rules and ("tq/expected-changed", _TQG_CS) in rules, rules)
    check("S1 放不下的 Swift 測試檔列太大,不默默跳過", ("tq/too-large", "Shop/ShopTests/BigTests.swift") in rules, rules)


def _tqs_keys(text):
    m = _tqg_module()
    _b, r, ok = m._tg_text_parse_pair(m._tg_sw_parse, text, text, True, True)
    return sorted(r["fns"]), ok


def t_tq_guard_sw_parse():
    """[S2] 切測試函式:字串、註解、插值、正規式都不影響;鍵帶型別路徑與參數標籤。守的錯:字串裡的 @Test 被當測試、
    內容是兩個引號的單行原始字串被當多行字串開頭(四支開源檔因此解析不了)、巢狀註解只收一層。"""
    if getattr(_tqg_module(), "_tg_sw_parse", None) is None:
        check("S2 有 Swift 的測試檔判讀", False, "沒有 _tg_sw_parse")
        return
    X = "import XCTest\n"
    for label, text, want in (
            ("S2 字串裡的 @Test 不算", 'import Testing\nlet s = "@Test func x() {}"\n', []),
            ("S2 巢狀註解裡的不算", X + "class A: XCTestCase {\n/* /* @Test */ func testA() {} */\n func testB() { XCTAssertTrue(b) }\n}\n", ["A.testB()"]),
            ('S2 #""""# 之後照切', 'import Testing\nlet q = #""""#\n@Test func a() { #expect(q == c) }\n', ["a()"]),
            ("S2 多行字串、帶引號的插值", 'import Testing\nlet s = """\n } @Test "x" \\(f("}"))\n """\nlet t = "a\\(g("(") + "}")b"\n@Test func a() { #expect(q) }\n', ["a()"]),
            ("S2 正規式字面值裡的括號", "import Testing\nlet r = /a{2}\\(/\nlet d = a / b\n@Test func a() { #expect(q) }\n", ["a()"]),
            ("S2 巢狀型別與 extension", "import Testing\nstruct O { struct I { @Test func a() {} } }\nextension O.I { @Test func b() {} }\n", ["O.I.a()", "O.I.b()"]),
            ("S2 參數標籤與反引號名稱", "import Testing\n@Test(arguments: [1]) func a(_ x: Int, with y: Int = 1) {}\n@Test func `free at 100`() {}\n",
             ["a(_ x:with y:)", "free at 100()"]),
            ("S2 沒有父類、只繼承 NSObject 的類別裡的 test 方法不會跑,不算測試;同檔的 extension 也不算",
             X + "class A { func testA() {} }\nclass B: NSObject { func testB() {} }\nextension A { func testC() {} }\nclass D<T>: Base<T> { func testD() {} }\n", ["D.testD()"]),
            ("S2 #if 兩個分支各開一個大括號:只留第一個分支", X + "class A: XCTestCase {\n#if os(iOS)\n func testA() {\n#else\n func testB() {\n#endif\n XCTAssertTrue(b)\n }\n}\n",
             ["A.testA()"]),
            ("S2 XCTest 只收 class 與 extension 本體裡、沒有參數的 test 方法",
             X + "class A: XCTestCase {\n func testA() {}\n func testB(x: Int) {}\n func helper() { func testLocal() {} }\n}\nextension A { func testC() {} }\nfunc testFree() {}\n",
             ["A.testA()", "A.testC()"])):
        got = _tqs_keys(text)
        check(label, got == (want, True), got)


def t_tq_guard_sw_unseen():
    """[S3] 比過的 .swift 不再列「沒比過」,沒有測試的輔助檔照列;結尾那句提到 Swift。守的錯:誠實層只扣 C#。"""
    a = "    @Test func total() { #expect(sut.total == 90) }"
    mock = "Shop/ShopTests/MockStore.swift"
    root = _sit_repo({_TQS_T: _tqs_st(a), mock: "struct MockStore {}\n"},
                     {_TQS_T: _tqs_st(a, _TQS_BASE), mock: "struct MockStore { let a = 1 }\n"}, config=_TQS_CONFIG)
    out = _tqg_say(lambda: _tqg_module().cmd_test_guard(repo=str(root), diff_range="HEAD~1..HEAD"))
    check("S3 沒有測試的輔助檔照列", mock in out, out[-600:])
    check("S3 比過的測試檔不列", _TQS_T not in out, out[-600:])
    check("S3 結尾講得到 Swift", "C#、Swift" in out, out[-600:])


def t_tq_guard_sw_removed_and_migrated():
    """[S4] 刪掉、改名成不會跑的名字、加參數、改副檔名都算測試不見;只換框架時對得起來,搬家少掉的斷言列斷言變弱。
    守的錯:改名跳過看不到(開源專案最常見的跳過手法);換框架時整支當刪除,少掉的斷言沒人看。"""
    pay = "    func testPay() { XCTAssertEqual(a, 1); XCTAssertEqual(b, 2) }"
    keep = "    func testKeep() { XCTAssertEqual(c, 3) }"
    two = _tqs_xc(pay, keep)
    gone = {"tq/test-removed": 1}
    _tqs_run([
        ("S4 刪掉一支", two, _tqs_xc(keep), gone),
        ("S4 改名 disabled_testPay", two, _tqs_xc(pay.replace("testPay", "disabled_testPay"), keep), gone),
        ("S4 加上有預設值的參數", two, _tqs_xc(pay.replace("testPay()", "testPay(x: Int = 1)"), keep), gone),
        ("S4 改名成另一個會跑的名字、本體沒動 → 不列", two, _tqs_xc(pay.replace("testPay", "testPayment"), keep), {}),
        ("S4 類別拿掉 XCTestCase", two, two.replace(": XCTestCase", ""), gone),
        ("S4 類別改繼承 NSObject", two, two.replace(": XCTestCase", ": NSObject"), gone),
        ("S4 拿掉 XCTestCase、還掛著協定(不會跑了)", two.replace(": XCTestCase", ": XCTestCase, @unchecked Sendable"), two.replace(": XCTestCase", ": @unchecked Sendable"), {"tq/not-run": 2}),
        ("S4 父類換成自己的測試基底 → 不列", two, two.replace(": XCTestCase", ": BaseTestCase"), {}),
        ("S4 換框架時類別留著協定、不再繼承 XCTestCase → 不列", _tqs_xc(pay).replace(": XCTestCase", ": XCTestCase, Fixture"),
         _tqs_st("    @Test func pay() { #expect(a == 1); #expect(b == 2) }").replace("struct CartTests", "final class CartTests: Fixture"), {}),
        ("S4 換框架、兩句都在 → 不列", _tqs_xc(pay), _tqs_st("    @Test func pay() { #expect(a == 1); #expect(b == 2) }"), {}),
        ("S4 換框架、少一句 → 斷言變弱", _tqs_xc(pay), _tqs_st("    @Test func pay() { #expect(a == 1) }"), {"tq/assert-weakened": 1}),
        ("S4 換框架、名字有兩支都對得上 → 不硬配,列不見", _tqs_xc(pay),
         _tqs_st("    @Test func pay() { #expect(a == 1); #expect(b == 2) }", "    @Test func pay(x: Int) { #expect(x == 1) }"), gone)])
    root, b, commit = _tqg_repo({_TQS_T: two})
    h = commit({_TQS_T: None, _TQS_T + ".disabled": two})
    rules = _tqg_rules(root, b, h)
    check("S4 整支檔改成不會編譯的副檔名 → 測試不見", ("tq/test-removed", _TQS_T) in rules or ("tq/test-removed", _TQS_T + ".disabled") in rules, rules)


def t_tq_guard_sw_skip():
    """[S5] 既有測試新加跳過寫法列一筆;閉包裡的 return、先判失敗過的、單純版本檢查不列。
    守的錯:任一種跳過沒認到;正常的提早離開被誤報。"""
    one = {"tq/skip-added": 1}
    st = "    @Test func pay() { #expect(a == 1) }"
    xc = "    func testPay() throws { XCTAssertEqual(a, 1) }"
    x_ = "XCTAssertEqual(a, 1)"
    cases = [_tqs_chg(f"S5 {t}", st, st.replace("@Test", t), one) for t in ('@Test(.disabled("flaky"))', "@Test(.enabled(if: false))", "@Test(.disabled { true })", "@Test(.enabled { false })", "@available(iOS 99, *) @Test")]
    cases.append(("S5 @Suite(.disabled())", _tqs_st(st), _tqs_st(st, head="@Suite(.disabled()) struct CartTests"), one))
    cases.append(_tqs_chg("S5 withKnownIssue", st, "    @Test func pay() { withKnownIssue { #expect(a == 1) } }", one))
    cases.append(_tqs_chg("S5 Test.cancel", st, st.replace("{ #", "{ try Test.cancel(); #"), one))
    cases += [_tqs_chg(f"S5 {c}", xc, xc.replace(x_, c + "; " + x_), one, _tqs_xc)
              for c in ('throw XCTSkip("x")', "try XCTSkipIf(true)", "try XCTSkipUnless(ready)", 'XCTExpectFailure("x")',
                        "guard ready else { return }", "if !ready { return }", 'guard ready else { return print("skip") }',
                        "if isCI { XCTAssertNotNil(sut); return }", "guard #available(iOS 999, *) else { return }")]
    cases += [("S5 CRLF 換行一樣看得到", _tqs_xc(xc).replace("\n", "\r\n"), _tqs_xc(xc.replace(x_, "if !ready {\n return\n}\n" + x_)).replace("\n", "\r\n"), one)]
    cases += [("S5 " + t, _tqs_xc(xc), _tqs_xc(xc, extra), one) for t, extra in (
        ("setUpWithError 裡 XCTSkip", "    override func setUpWithError() throws { throw XCTSkip() }"),
        ("setUp 裡 XCTExpectFailure", '    override func setUp() { XCTExpectFailure("x", options: .nonStrict()) }'),
        ("輔助函式裡 XCTSkip", "    private func off() throws { throw XCTSkip() }"))]
    cases.append(("S5 既有的 @available 沒動、別處改了 → 不列", _tqs_st(st.replace("@Test", "@available(iOS 17, *) @Test")),
                  _tqs_st(st.replace("@Test", "@available(iOS 17, *) @Test"), _TQS_BASE), {}))
    cases.append(_tqs_chg("S5 @available 改高", st.replace("@Test", "@available(iOS 17, *) @Test"), st.replace("@Test", "@available(iOS 99, *) @Test"), one))
    cases.append(("S5 XCTest 的方法加 @available 照跑 → 不列", _tqs_xc(xc), _tqs_xc("    @available(iOS 99, *)\n" + xc), {}))
    new = "    func testNew() { %s; XCTAssertEqual(b, 2) }"
    cases += [(f"S5 新寫的測試:{c} → 不列", _tqs_xc(xc), _tqs_xc(xc, new % c), {})
              for c in ("guard #available(iOS 17, *) else { return }", "if empty { XCTAssertNil(sut); return }")]
    cases.append(("S5 新寫的 @available @Test → 不列", _tqs_st(st), _tqs_st(st, "    @available(iOS 17, *) @Test func n() { #expect(b == 2) }"), {}))
    cases += [_tqs_chg(f"S5 不列:{c}", xc, xc.replace(x_, c + "; " + x_), {}, _tqs_xc)
              for c in ("items.forEach { if $0.isEmpty { return } }", "guard ready else { XCTFail(); return }")]
    late = "    func testPay() throws { %s }\n    func same() { XCTAssertEqual(a, 1) }"
    cases += [_tqs_chg(f"S5 後面靠 {c} 驗、前面加提早離開", late % c, late % ("guard ready else { return }; " + c), one, _tqs_xc)
              for c in ("same()", "sut.go(e); wait(for: [e], timeout: 1)", "mock.verify()", "XCTAssertEqual(b, 1); same()")]
    cases += [_tqs_chg(f"S5 不是先判失敗過:{c}", xc, xc.replace(x_, c + "; " + x_), one, _tqs_xc) for c in (
        'if isCI { Issue.record("x", severity: .warning); return }', "switch mode {\ncase .bad: XCTFail()\ncase .ci: return\ndefault: break\n}",
        "if isCI { do { try warm() } catch { XCTFail() }; return }")]
    cases += [("S5 列舉值叫 .disabled(…) 不是跳過", _tqs_st(st), _tqs_st(st, "    @Test(arguments: [State.on, State.disabled(reason: 1)]) func n(s: State) { #expect(f(s) == 2) }"), {}),
              ("S5 換框架時加上 @available", _tqs_xc("    func testPay() { XCTAssertEqual(a, 1) }"), _tqs_st("    @available(iOS 99, *) @Test func pay() { #expect(a == 1) }"), one),
              _tqs_chg("S5 @available 調低 → 不列", st.replace("@Test", "@available(iOS 17, *) @Test"), st.replace("@Test", "@available(iOS 15, *) @Test"), {})]
    helper = "import XCTest\nclass BaseTestCase: XCTestCase {\n    override func setUpWithError() throws { %s }\n}\n"
    _tqs_run([("S5 只有 setUp 的共用基底類別檔加 XCTSkip", helper % "", helper % "throw XCTSkip()", one),
              ("S5 沒有跳過字樣的輔助檔 → 不列", helper % "", helper % "reset()", {})], path="Shop/ShopTests/Support/BaseTestCase.swift")
    en = "    @Test(.enabled(if: %s)) func pay() { #expect(a == 1) }"
    cases += [_tqs_chg("S5 啟用條件改成恆假", en % "hasNet", en % "false", one),
              _tqs_chg("S5 條件裡的字串換掉", en % 'env["A"] != nil', en % 'env["B"] != nil', one),
              _tqs_chg("S5 有條件停用改成一律停用", en.replace("enabled", "disabled") % "isCI", '    @Test(.disabled("x")) func pay() { #expect(a == 1) }', one),
              _tqs_chg("S5 條件只多了空白 → 不列", en % "a&&b", en % "a && b", {}),
              _tqs_chg("S5 條件寫在說明後的大括號裡、改成恆假", en.replace("(if: %s)", '("net") { %s }') % "hasNet", en.replace("(if: %s)", '("net") { %s }') % "false", one),
              _tqs_chg("S5 說明後的大括號條件整個拿掉(一律停用)", '    @Test(.disabled("r") { isCI }) func pay() { #expect(a == 1) }', '    @Test(.disabled("r")) func pay() { #expect(a == 1) }', one),
              ("S5 只有 @Suite 宣告的檔停用整組", "import Testing\n@Suite struct CartSuite {}\n", 'import Testing\n@Suite(.disabled("flaky")) struct CartSuite {}\n', one),
              _tqs_chg("S5 return 下一行接斷言(只跑那一句)", "    func testA() {\n" + x_ + "\nXCTAssertEqual(b, 2)\n    }", "    func testA() {\nreturn\n" + x_ + "\nXCTAssertEqual(b, 2)\n    }", one, _tqs_xc),
              _tqs_chg("S5 guard 裡 return 必過的斷言", xc, xc.replace(x_, "guard r else { return XCTAssertNotNil(sut) }; " + x_), one, _tqs_xc),
              _tqs_chg("S5 guard 裡 return XCTFail() → 不列", xc, xc.replace(x_, "guard r else { return XCTFail() }; " + x_), {}, _tqs_xc),
              ("S5 @Suite 的啟用條件改掉", *("import Testing\n@Suite(.enabled(if: %s)) struct S {\n    @Test func p() { #expect(a == 1) }\n}\n" % c for c in ("c", "false")), one)]
    cases.append(_tqs_chg("S5 只改停用理由 → 不列", st.replace("@Test", '@Test(.disabled("a"))'), st.replace("@Test", '@Test(.disabled("b"))'), {}))
    cases.append(_tqs_chg("S5 最後一句斷言之後的 return → 不列", xc, xc.replace(x_, x_ + "; return"), {}, _tqs_xc))
    cases.append(_tqs_chg("S5 字串裡的 XCTSkip( → 不列", xc, xc.replace(x_, 'log("XCTSkip(x)"); ' + x_), {}, _tqs_xc))
    _tqs_run(cases)


def t_tq_guard_sw_expected_weakened():
    """[S6] 期望值改了、斷言變少或變弱要列;只換寫法、訊息、空白不列。守的錯:固定當第一個或第二個引數是期望值(XCTest 兩種都常見)。"""
    exp, weak = {"tq/expected-changed": 1}, {"tq/assert-weakened": 1}

    def x(s):
        return f"    func testA() {{ {s} }}"

    def s_(s):
        return f"    @Test func a() {{ {s} }}"
    _tqs_run([
        _tqs_chg("S6 常值在左", x("XCTAssertEqual(5, sut.total)"), x("XCTAssertEqual(6, sut.total)"), exp, _tqs_xc),
        _tqs_chg("S6 常值在右", x("XCTAssertEqual(sut.total, 5)"), x("XCTAssertEqual(sut.total, 6)"), exp, _tqs_xc),
        _tqs_chg("S6 名字帶 expected 的在左", x("XCTAssertEqual(expectedA, sut.total)"), x("XCTAssertEqual(expectedB, sut.total)"), exp, _tqs_xc),
        _tqs_chg("S6 字串期望值", s_('#expect(t == "a b")'), s_('#expect(t == "ab")'), exp),
        _tqs_chg("S6 建構式後面強制解包", x('XCTAssertEqual(URL(string: "a")!, sut.total)'), x('XCTAssertEqual(URL(string: "b")!, sut.total)'), exp, _tqs_xc),
        *[_tqs_chg(f"S6 建構式、陣列、型別成員在左:{a_} → {b_}", x(f"XCTAssertEqual({a_}, sut.total)"), x(f"XCTAssertEqual({b_}, sut.total)"), exp, _tqs_xc)
          for a_, b_ in (("Money(100)", "Money(200)"), ("[1, 2]", "[1, 3]"), ("[Money(1)]", "[Money(2)]"), ("State.open", "State.closed"))],
        _tqs_chg("S6 建構式在 == 左邊", s_("#expect(Money(100) == sut.total)"), s_("#expect(Money(200) == sut.total)"), exp),
        _tqs_chg("S6 建構式的引數不是常值:取右邊", x("XCTAssertEqual(Money(a), sut.total)"), x("XCTAssertEqual(Money(a), sut.sum)"), exp, _tqs_xc),
        _tqs_chg("S6 布林方向互換", x("XCTAssertTrue(ok)"), x("XCTAssertFalse(ok)"), exp, _tqs_xc),
        _tqs_chg("S6 只改訊息 → 不列", x('XCTAssertEqual(a, 1, "x")'), x('XCTAssertEqual(a, 1, "y")'), {}, _tqs_xc),
        _tqs_chg("S6 只改空白 → 不列", s_("#expect(a == 1)"), s_("#expect( a==1 )"), {}),
        _tqs_chg("S6 XCTAssertEqual 換成 #expect 的相等 → 不列", s_("XCTAssertEqual(a, 1)"), s_("#expect(a == 1)"), {}),
        _tqs_chg("S6 相等換成不是 nil", s_("#expect(a == 1)"), s_("#expect(a != nil)"), weak),
        _tqs_chg("S6 兩句剩一句", s_("#expect(a == 1); #expect(b == 2)"), s_("#expect(a == 1)"), weak),
        _tqs_chg("S6 多一句 → 不列", s_("#expect(a == 1)"), s_("#expect(a == 1); #expect(b == 2)"), {})])


def t_tq_guard_sw_rows_snapshots():
    """[S7] 資料列少掉或換掉、快照基準被改或刪、門檻變了、等待逾時調大要列;新增不列。"""
    def a(args):
        return f"    @Test(arguments: {args}) func a(x: Int) {{ #expect(f(x) == 1) }}"
    row = {"tq/data-row-removed": 1}
    snap = "    func testA() { assertSnapshot(of: v, as: .image(perceptualPrecision: 0.99)) }"
    wait = "    func testA() { wait(for: [e], timeout: 1) }"
    _tqs_run([
        _tqs_chg("S7 少一個", a("[1, 2, 3]"), a("[1, 2]"), row), _tqs_chg("S7 換一個", a("[1, 2]"), a("[1, 9]"), row),
        _tqs_chg("S7 多一個 → 不列", a("[1, 2]"), a("[1, 2, 3]"), {}), _tqs_chg("S7 換順序 → 不列", a("[1, 2]"), a("[2, 1]"), {}),
        _tqs_chg("S7 zip 其中一欄少一個", a("zip([1, 2], [3, 4])"), a("zip([1, 2], [3])"), row),
        _tqs_chg("S7 用 + 串接、後段多一個 → 不列", a("[1, 2] + [3]"), a("[1, 2] + [3, 4]"), {}), _tqs_chg("S7 用 + 串接、少一個", a("[1, 2] + [3]"), a("[1] + [3]"), row),
        _tqs_chg("S7 同名多載對調順序 → 不列", a("[1, 2]") + "\n" + a("[7, 8]").replace("x: Int", "x: String"),
                 a("[7, 8]").replace("x: Int", "x: String") + "\n" + a("[1, 2]"), {}),
        _tqs_chg("S7 範圍縮小", a("1...9"), a("1...3"), row), _tqs_chg("S7 範圍放大 → 不列", a("0..<3"), a("0..<30"), {}),
        _tqs_chg("S7 範圍的結尾少一", a("1...3"), a("1..<3"), row), _tqs_chg("S7 換成整個列舉 → 不列", a("[K.a, K.b]"), a("K.allCases"), {}),
        _tqs_chg("S7 另一組參數的 allCases 不能抵這一組少掉的", a("[K.a, K.b], K.allCases"), a("[K.a], K.allCases"), row),
        _tqs_chg("S7 省略型別名的值換成整個列舉 → 不列", a("[.a, .b]"), a("K.allCases"), {}), _tqs_chg("S7 帶底線的範圍放大 → 不列", a("0..<1_000"), a("0..<2_000"), {}),
        _tqs_chg("S7 換成別的列舉", a("[K.a]"), a("J.allCases"), row),
        _tqs_chg("S7 門檻放寬", snap, snap.replace("0.99", "0.5"), {"tq/snapshot-changed": 1}, _tqs_xc),
        _tqs_chg("S7 門檻收緊 → 不列", snap.replace("0.99", "0.5"), snap, {}, _tqs_xc),
        _tqs_chg("S7 既有的快照新加門檻", snap.replace("(perceptualPrecision: 0.99)", ""), snap, {"tq/snapshot-changed": 1}, _tqs_xc),
        ("S7 新寫的快照測試帶門檻 → 不列", _tqs_xc(wait), _tqs_xc(wait, snap), {}),
        _tqs_chg("S7 不是快照的 precision: → 不列", "    func testA() { XCTAssertEqual(format(x, precision: 2), y) }",
                 "    func testA() { XCTAssertEqual(format(x, precision: 2), y); XCTAssertEqual(format(z, precision: 1), w) }", {}, _tqs_xc),
        _tqs_chg("S7 等待逾時調大", wait, wait.replace("timeout: 1", "timeout: 30"), {"tq/timeout-raised": 1}, _tqs_xc),
        _tqs_chg("S7 等待逾時調小 → 不列", wait.replace("timeout: 1", "timeout: 30"), wait, {}, _tqs_xc)])
    m = _tqg_module()
    root, b, commit = _tqg_repo({_TQS_T: _tqs_st(a("[1, 2, 3]")), "Tests/__Snapshots__/V/a.1.png": "1", "Tests/ReferenceImages_64/V/b@2x.png": "1",
                                 "Tests/__Snapshots__/V/t.1.txt": "1", "web/__snapshots__/a.test.js.snap": "1", "py/__snapshots__/x.ambr": "1", "Assets/ReferenceImages/marker.png": "1", "Shop/ShopTests/ReferenceImages/labels.csv": "1"})
    h = commit({_TQS_T: _tqs_st(a("[1, 2]"))})
    msg = [c["message"] for c in _tqg_cands(root, b, h) if c["rule"] == "tq/data-row-removed"]
    check("S7 訊息寫出不見的是哪個、講 Swift 的寫法", len(msg) == 1 and "3" in msg[0] and "arguments" in msg[0] and "InlineData" not in msg[0], msg)
    for label, tree, want in (("改 __Snapshots__ 的圖", {"Tests/__Snapshots__/V/a.1.png": "2"}, True), ("改文字快照", {"Tests/__Snapshots__/V/t.1.txt": "2"}, True),
                              ("改 ReferenceImages_64 的圖", {"Tests/ReferenceImages_64/V/b@2x.png": "2"}, True),
                              ("改 Jest 與 syrupy 的小寫 __snapshots__", {"web/__snapshots__/a.test.js.snap": "2", "py/__snapshots__/x.ambr": "2"}, False),
                              ("改不在測試底下、或不是圖片的 ReferenceImages", {"Assets/ReferenceImages/marker.png": "2", "Shop/ShopTests/ReferenceImages/labels.csv": "2"}, False),
                              ("新增文字快照", {"Tests/__Snapshots__/V/new.1.txt": "1"}, False),
                              ("新增快照", {"Tests/__Snapshots__/V/new.1.png": "1"}, False), ("刪快照", {"Tests/__Snapshots__/V/a.1.png": None}, True)):
        b2 = h
        h = commit(tree)
        got = [c for c in _tqg_cands(root, b2, h) if c["rule"] == "tq/snapshot-changed"]
        check(f"S7 {label} → {'列' if want else '不列'}", len(got) == int(want), got)
    check("★前置★ 模組載得到", m is not None, "")


_TQS_IF = "#if SLOW\nXCTAssertEqual(a, 1)\n#endif\n"
_TQS_BC = "XCTAssertEqual(b, 2)\nXCTAssertEqual(c, 3)"


def t_tq_guard_sw_single():
    """[S8] 新寫的測試只看單版的規則:沒斷言、自己比自己、不會執行、斷言全在條件裡;正常寫法不列。"""
    def n(label, body, want, mk=_tqs_xc):
        base = "    func testBase() { XCTAssertEqual(f(), 1) }" if mk is _tqs_xc else _TQS_BASE
        return ("S8 " + label, mk(base), mk(base, body), want)
    none, selfc, nr, cond = ({f"tq/{r}": 1} for r in ("no-assertion", "self-compare", "not-run", "conditional-assert"))
    _tqs_run([
        n("沒有斷言", "    func testN() { sut.run() }", none),
        n("XCTAssertEqual 兩邊一樣", "    func testN() { XCTAssertEqual(p.name, p.name) }", selfc),
        n("XCTAssertTrue(true)", "    func testN() { XCTAssertTrue(true) }", selfc),
        n("#expect 兩邊一樣", "    @Test func n() { #expect(p.name == p.name) }", selfc, _tqs_st),
        n("=== 比同一個屬性(驗每次回同一個實例)→ 不列", "    func testN() { XCTAssertTrue(sut.shared === sut.shared) }", {}),
        n("private", "    private func testN() { XCTAssertEqual(a, 1) }", nr), n("static", "    static func testN() { XCTAssertEqual(a, 1) }", nr),
        ("S8 private extension 裡的", _tqs_xc("    func testB() { XCTAssertEqual(a, 1) }"),
         _tqs_xc("    func testB() { XCTAssertEqual(a, 1) }") + "private extension CartTests { func testN() { XCTAssertEqual(a, 1) } }\n", nr),
        n("@nonobjc", "    @nonobjc func testN() { XCTAssertEqual(a, 1) }", nr),
        ("S8 既有類別這次變成泛型", _tqs_xc("    func testN() { XCTAssertEqual(a, 1) }"), _tqs_xc("    func testN() { XCTAssertEqual(a, 1) }", head="class CartTests<T>: XCTestCase"), nr),
        ("S8 新寫的泛型基底類別 → 不列", "import XCTest\n", _tqs_xc("    func testN() { XCTAssertEqual(a, 1) }", head="class CartTests<T>: XCTestCase"), {}),
        *[(f"S8 既有測試這次才被 #if {c} 包住", _tqs_xc("    func testN() { XCTAssertEqual(a, 1) }"),
           f"#if {c}\n" + _tqs_xc("    func testN() { XCTAssertEqual(a, 1) }") + "#endif\n", w)
          for c, w in (("os(Linux)", nr), ("!DEBUG", nr), ("canImport(NoSuch)", nr), ("DEBUG && os(Windows)", nr), ("DEBUG", {}), ("os(iOS) && DEBUG", {}))],
        *[(f"S8 本體裡 {t}", _tqs_xc("    func testN() { let c = mk(); XCTAssertEqual(c, 1) }"), _tqs_xc("    func testN() {\n" + b + "\n    }"), w) for t, b, w in (
            ("#if 只換平台寫法、斷言在外面 → 不列", "#if targetEnvironment(simulator)\nlet c = mk()\n#else\nlet c = mk2()\n#endif\nXCTAssertEqual(c, 1)", {}),
            ("#if 包住斷言、沒有 #else", "let c = mk()\n#if SLOW\nXCTAssertEqual(c, 1)\n#endif", nr),
            ("#if 兩邊都有斷言 → 不列", "let c = mk()\n#if os(macOS)\nXCTAssertEqual(c, 1)\n#else\nXCTAssertEqual(c, 1)\n#endif", {}))],
        *[("S8 " + t, _tqs_xc("    func testN() {\n" + b + "\n    }"), _tqs_xc(o + "    func testN() {\n" + h + "\n    }" + c), w) for t, b, o, h, c, w in (
            ("本來就有的 #if 條件,另開一組包住剩下的", _TQS_IF + _TQS_BC, "", _TQS_IF + "#if SLOW\n" + _TQS_BC + "\n#endif", "", nr),
            ("本來就有的 #if 往下延伸全包", _TQS_IF + _TQS_BC, "", _TQS_IF.replace("#endif\n", "") + _TQS_BC + "\n#endif", "", nr),
            ("本體已有同名條件,整支外面再包一次", _TQS_IF + _TQS_BC, "#if SLOW\n", _TQS_IF + _TQS_BC, "\n#endif", nr),
            ("包進去的同時改了那句的寫法", _TQS_BC, "", "#if SLOW\nXCTAssertEqual(b, 2, m)\nXCTAssertEqual(c, 3, m)\n#endif", "", nr),
            ("在 #if 裡多加一句、原本的都還在 → 不列", _TQS_BC, "", _TQS_BC + "\n#if SLOW\nXCTAssertEqual(z, 9)\n#endif", "", {}))],
        ("S8 假物件裡有 fatalError() 不算有檢查", _tqs_xc("    func testK() { XCTAssertEqual(a, 1) }"),
         _tqs_xc("    func testK() { XCTAssertEqual(a, 1) }", "    func testN() { _ = sut.load() }") + "class Fake { func load() { fatalError() } }\n", {"tq/no-assertion": 1}),
        n("sut.checkout() 不是斷言", "    func testN() { _ = try? sut.checkout(cart) }", none), n("checkout() 不是斷言", "    func testN() { checkout(cart) }", none),
        n("無障礙稽核自己會判失敗 → 不列", "    func testN() throws { try app.performAccessibilityAudit() }", {}),
        n("有回傳值", "    func testN() -> Int { XCTAssertEqual(a, 1); return 1 }", nr),
        n("回傳 Void → 不列", "    func testN() -> Void { XCTAssertEqual(a, 1) }", {}),
        n("@Test private → 不列", "    @Test private func n() { #expect(a == 1) }", {}, _tqs_st),
        n("自訂旗標的 #if", "#if SLOW_TESTS\n    func testN() { XCTAssertEqual(a, 1) }\n#endif", nr),
        n("#if DEBUG、canImport → 不列", "#if DEBUG && canImport(UIKit)\n    func testN() { XCTAssertEqual(a, 1) }\n#endif", {}),
        n("斷言全在 if 裡", "    func testN() { if let u = f() { XCTAssertEqual(u, 1) } }", cond),
        n("if/else 兩邊都斷言 → 不列", "    func testN() { if a { XCTAssertEqual(u, 1) } else { XCTFail() } }", {}),
        n("同檔輔助函式裡有斷言 → 不列", "    func testN() { same(1) }\n    private func same(_ x: Int) { XCTAssertEqual(x, 1) }", {}),
        n("等待類 → 不列", "    func testN() async { await fulfillment(of: [e], timeout: 1) }", {}),
        ("S8 既有測試這次才被自訂 #if 包住", _tqs_xc("    func testN() { XCTAssertEqual(a, 1) }"),
         _tqs_xc("#if SLOW_TESTS\n    func testN() { XCTAssertEqual(a, 1) }\n#endif"), nr),
        ("S8 舊測試本體改過、沒有斷言 → 照判", _tqs_xc("    func testOld() { sut.run() }"), _tqs_xc("    func testOld() { sut.run(2) }"), none),
        ("S8 沒動到的舊測試不判", _tqs_xc("    func testOld() { sut.run() }"),
         _tqs_xc("    func testOld() { sut.run() }", "    func testN() { XCTAssertEqual(a, 1) }"), {})])


def t_tq_guard_sw_catch():
    """[S9] 例外被接住後測試照綠:該丟卻沒驗有沒有丟、後面的斷言沒跑到。Swift 的 catch 接不掉斷言失敗(實測),所以 catch 裡直接判失敗不算。"""
    def n(label, body, want):
        base = "    func testBase() { XCTAssertEqual(f(), 1) }"
        return ("S9 " + label, _tqs_xc(base), _tqs_xc(base, f"    func testN() {{ {body} }}"), want)
    c = {"tq/catch-no-fail": 1}
    _tqs_run([
        n("只有 catch 裡有斷言", "do { _ = try f() } catch { XCTAssertEqual(e, x) }", c),
        n("斷言在 do 裡、catch 是空的", "do { let r = try f(); XCTAssertEqual(r, 1) } catch {}", c),
        n("catch 只印出來", "do { let r = try f(); XCTAssertEqual(r, 1) } catch { print(error) }", c),
        n("do 裡呼叫的是正式碼 checkout()", "do { _ = try sut.checkout() } catch { XCTAssertEqual(e, x) }", c),
        n("catch 裡 XCTFail → 不列", 'do { try f() } catch { XCTFail("\\(error)") }', {}),
        n("do 裡先判失敗 → 不列", 'do { try f(); XCTFail("no throw") } catch { XCTAssertEqual(e, x) }', {}),
        n("do 裡先判失敗、catch 空的 → 不列", 'do { try f(); XCTFail("no throw") } catch {}', {}),
        n("do 裡 fulfill、後面等待 → 不列", "do { let j = try f(); XCTAssertEqual(j, 1); e.fulfill() } catch {}; wait(for: [e], timeout: 1)", {}),
        n("try? 不是丟出來的 → 不列", "do { _ = try? f(); XCTAssertEqual(r, 1) } catch {}", {})])


def t_tq_guard_sw_presence_hint():
    """[S10] 只檢查有值走提醒通道、不擋;另有驗內容的不提醒。守的錯:.swift 沒加進提醒通道的副檔名,變成擋推送。"""
    m = _tqg_module()
    root, b, commit = _tqg_repo({_TQS_T: _tqs_xc("    func testBase() { XCTAssertEqual(f(), 1) }")})
    for body, want in (("XCTAssertNotNil(r)", 1), ("XCTAssertNotNil(r); XCTAssertEqual(r?.id, 1)", 0), ("XCTAssertFalse(r.isEmpty)", 1)):
        h = commit({_TQS_T: _tqs_xc("    func testBase() { XCTAssertEqual(f(), 1) }", f"    func testN() {{ {body} }}")})
        cands, hints = m._tg_split_hints(_tqg_cands(root, b, h))
        check(f"S10 {body}:提醒 {want} 筆、候選 0 筆", cands == [] and [x["rule"] for x in hints] == ["tq/presence-only"] * want, (cands, hints))


def _tqs_plan(targets, **extra):
    import json as _j
    return _j.dumps({"configurations": [], "defaultOptions": {}, "testTargets": targets, "version": 1, **extra}, indent=2)


def _tqs_target(name="ShopTests", **kv):
    return {"target": {"containerPath": "container:Shop.xcodeproj", "identifier": "ID-" + name, "name": name}, **kv}


def t_tq_guard_sw_testplan():
    """[S11] 測試計劃檔新增略過、停用、拿掉目標、縮小只跑的清單、整份被刪要列;別的設定、拿掉略過不列;壞 JSON 列解析不了。"""
    P = "Shop.xctestplan"
    one = {"tq/skip-added": 1}
    t0, sk = _tqs_plan([_tqs_target()]), ["CartTests/testPay()"]

    def obj(methods, *classes, suites=("PaySuite",)):
        """Xcode 把 Swift Testing 與 XCTest 分開列的物件寫法(形狀抄自開源專案的真檔)。"""
        return {"suites": [{"name": x} for x in suites], "xctestClasses": [{"name": c, "xctestMethods": methods} for c in classes or ("ATests",)]}

    def pl(o):
        return _tqs_plan([_tqs_target(skippedTests=o)])

    def other(where="Other.xcodeproj", **kw):
        t = _tqs_target(**kw)
        t["target"] = dict(t["target"], containerPath="container:" + where)
        return t
    _tqs_run([
        ("S11 新增略過", t0, _tqs_plan([_tqs_target(skippedTests=sk)]), one),
        ("S11 停用目標", t0, _tqs_plan([_tqs_target(enabled=False)]), one),
        ("S11 拿掉一個目標", _tqs_plan([_tqs_target(), _tqs_target("UITests")]), t0, one),
        ("S11 新出現只跑清單", t0, _tqs_plan([_tqs_target(selectedTests=sk)]), one),
        ("S11 只跑清單少一項", _tqs_plan([_tqs_target(selectedTests=[*sk, "B"])]), _tqs_plan([_tqs_target(selectedTests=sk)]), one),
        ("S11 認不得的物件寫法、內容有變", t0, _tqs_plan([_tqs_target(skippedTests={"tags": {"mode": "or", "tags": [".slow"]}})]), one),
        ("S11 物件寫法多略過一支方法", pl(obj(["testA()"])), pl(obj(["testA()", "testB()"])), one),
        ("S11 物件寫法拿掉一個類別 → 不列", pl(obj(["testA()"], "ATests", "BTests")), pl(obj(["testA()"], "ATests")), {}),
        ("S11 清單寫法換成內容一樣的物件寫法 → 不列", _tqs_plan([_tqs_target(skippedTests=["CartTests/testA()"])]), pl(obj(["testA()"], "CartTests", suites=())), {}),
        ("S11 物件寫法的只跑清單變多 → 不列", _tqs_plan([_tqs_target(selectedTests=obj(["testA()"]))]), _tqs_plan([_tqs_target(selectedTests=obj(["testA()", "testB()"]))]), {}),
        ("S11 兩個專案的同名目標各看各的", _tqs_plan([_tqs_target(), other()]), _tqs_plan([_tqs_target(skippedTests=sk), other()]), one),
        ("S11 目標搬到別的專案、名字沒變 → 不列", t0, _tqs_plan([other()]), {}),
        ("S11 搬家的同一次多略過一支", t0, _tqs_plan([other(skippedTests=sk)]), one),
        ("S11 兩個同名目標、其中一個不見,另一個沒動", _tqs_plan([_tqs_target(), other()]), _tqs_plan([other()]), one),
        ("S11 兩個同名目標併成一個新位置,分不出是誰搬的 → 兩個都列", _tqs_plan([_tqs_target(), other()]), _tqs_plan([other("New.xcodeproj")]), {"tq/skip-added": 2}),
        ("S11 一個目標拆成兩個同名的,分不出是哪一個 → 列", t0, _tqs_plan([other(), other("New.xcodeproj")]), one),
        ("S11 開頭有 BOM", "\ufeff" + t0, "\ufeff" + _tqs_plan([_tqs_target(skippedTests=sk)]), one),
        ("S11 只改別的設定 → 不列", t0, _tqs_plan([_tqs_target(parallelizable=True)], defaultOptions={"language": "en"}), {}),
        ("S11 拿掉略過 → 不列", _tqs_plan([_tqs_target(skippedTests=sk)]), t0, {}),
        ("S11 類別已略過、底下多列方法 → 不列", _tqs_plan([_tqs_target(skippedTests=["CartTests"])]), _tqs_plan([_tqs_target(skippedTests=["CartTests", *sk])]), {}),
        ("S11 用標籤略過", t0, _tqs_plan([_tqs_target(skippedTags={"tags": [".slow"]})]), one),
        ("S11 用標籤只挑一部分", t0, _tqs_plan([_tqs_target(selectedTags={"tags": [".fast"]})]), one),
        ("S11 拿掉標籤略過 → 不列", _tqs_plan([_tqs_target(skippedTags={"tags": [".slow"]})]), t0, {}),
        ("S11 方法名尾巴有沒有括號是同一支 → 不列", _tqs_plan([_tqs_target(skippedTests=["CartTests/testPay"])]), _tqs_plan([_tqs_target(skippedTests=sk)]), {}),
        ("S11 略過欄位的型別不對也看得到、不當掉", t0, _tqs_plan([_tqs_target(skippedTests=7)]), one),
        ("S11 目標清單不是陣列", t0, '{"testTargets": "x"}', {"tq/unparsable": 1}),
        ("S11 項目沒有 target", t0, '{"testTargets": [{"enabled": false}]}', {"tq/unparsable": 1}),
        ("S11 不是 JSON", t0, "{ not json", {"tq/unparsable": 1}),
        ("S11 是 JSON 但不是物件", t0, "[1]", {"tq/unparsable": 1})], path=P)
    root, b, commit = _tqg_repo({P: _tqs_plan([_tqs_target()])})
    h = commit({P: _tqs_plan([_tqs_target(skippedTests=sk)])})
    msg = " ".join(c["message"] for c in _tqg_cands(root, b, h))
    h = commit({P: "[1]"})
    msg2 = " ".join(c["message"] for c in _tqg_cands(root, b, h))
    check("S11 解析不了的訊息指明是測試計劃檔不是 JSON 物件", "測試計劃檔" in msg2 and "JSON" in msg2, msg2)
    h = commit({P: _tqs_plan([_tqs_target(skippedTests=sk)])})
    check("S11 訊息寫出目標與被略過的名字", "ShopTests" in msg and "CartTests/testPay" in msg, msg)
    h2 = commit({P: None})
    check("S11 整份被刪 → 列一筆", _tqg_rules(root, h, h2) == [("tq/skip-added", P)], _tqg_rules(root, h, h2))
    h3 = commit({P: _tqs_plan([_tqs_target()])})
    check("S11 新增一份測試計劃檔 → 不列", _tqg_rules(root, h2, h3) == [], _tqg_rules(root, h2, h3))
    h4 = commit({P: None, P + ".bak": _tqs_plan([_tqs_target()])})
    check("S11 改名成 .bak 等於整份被刪", [x for x, _p in _tqg_rules(root, h3, h4)] == ["tq/skip-added"], _tqg_rules(root, h3, h4))
    k1 = {c["key"] for c in _tqg_cands(root, h3, commit({P: _tqs_plan([_tqs_target(skippedTests=sk)])}))}
    k2 = {c["key"] for c in _tqg_cands(root, h3, commit({P: _tqs_plan([_tqs_target(skippedTests=[*sk, "PayTests/testCharge()"])])}))}
    b4 = commit({P: _tqs_plan([_tqs_target(selectedTests=["A", "B", "C"])])})
    k3 = {c["key"] for c in _tqg_cands(root, b4, commit({P: _tqs_plan([_tqs_target(selectedTests=["A", "B"])])}))}
    k4 = {c["key"] for c in _tqg_cands(root, b4, commit({P: _tqs_plan([_tqs_target(selectedTests=["A"])])}))}
    check("S11 只跑清單再少一支,指紋不同", len(k3) == len(k4) == 1 and k3 != k4, (k3, k4))
    check("S11 放行過一次之後再多略過一支,指紋不同、要再放行", len(k1) == len(k2) == 1 and k1 != k2, (k1, k2))


def t_tq_guard_sw_gate_and_docs():
    """[S12] Swift 候選真的擋、照訊息的指令放行後不擋;說明是 Swift 的字樣;天花板清單有 Swift 開頭的句子(跟標準逐字同步由既有那支守)。"""
    m = _tqg_module()
    root, commit = _tqg_gate_repo(_TQS_CONFIG)
    body = "    func testA() { XCTAssertEqual(a, 1) }"
    commit({_TQS_T: _tqs_xc(body)})
    _e2e_tgit(root, "checkout", "-q", "main")
    _e2e_tgit(root, "merge", "-q", "feat")
    mb = _e2e_tgit(root, "rev-parse", "main").strip()
    _e2e_tgit(root, "checkout", "-q", "feat")
    h = commit({_TQS_T: _tqs_xc(body.replace("XCTAssert", "try XCTSkipIf(true); XCTAssert", 1))})
    lv = _tqg_verdict(root, f"{mb}..{h}")
    tq = [c for c in lv["new"] if c["rule"] == "tq/skip-added"]
    check("S12 加 XCTSkipIf:新增告警閘擋下", lv["blocked"] and len(tq) == 1, (lv["status"], lv["new"]))
    say = _tqg_say(m._cl_say_lint_block, lv["reason"], {"lint_new": lv}, "feat", h)
    check("S12 擋下訊息印了放行指令", bool(tq) and f"lumos lint-waive {tq[0]['key']} --rule tq/skip-added --file {_TQS_T}" in say, say[-600:])
    if tq:
        r = _tqg_waive(root, tq[0]["key"], "確認是暫時關掉的實驗性測試", "tq/skip-added", _TQS_T)
        check("★前置★ 放行指令成功", r.returncode == 0, r.stderr[-300:])
    lv2 = _tqg_verdict(root, f"{mb}..{h}")
    check("S12 放行後不再擋", not lv2["blocked"] and lv2["waived"] == 1, (lv2["status"], lv2["new"]))
    why = m._TG_LANG_OPS.get("swift", {}).get("why", {})
    foreign = [r for r, (a, b) in why.items() if re.search(r"JUnit|InlineData|MSTest|Kotest|assertThrows|\?\.let|MockK", a + b)]
    need = {"tq/not-run", "tq/catch-no-fail", "tq/conditional-assert", "tq/data-row-removed", "tq/snapshot-changed"}
    check("S12 共用說明不合用的那幾條都有 Swift 字樣,而且不提別的語言的寫法", need <= set(why) and foreign == [], (sorted(why), foreign))
    check("S12 C# 的資料列說明仍寫出屬性名", "[InlineData]" in m._TG_LANG_OPS["csharp"]["why"]["tq/data-row-removed"][0], "")
    say2 = _tqg_say(m._cl_say_lint_ok, {"status": "ok", "guard": {"start": "a" * 40, "cands": []}})
    err = "\n".join(m._unseen_guard_lines({"files": [("a.swift", ".swift", "test")], "error": None}, "逾時"))
    check("S12 放行小結與判讀沒做完那行講得到 Swift", "C#、Swift" in say2 and "C#、Swift" in err and ".cs、.swift 全部照列" in err, (say2, err))
    check("S12 共用的資料列說明不寫死 C# 的屬性名", "InlineData" not in m._TG_WHY["tq/data-row-removed"][0], m._TG_WHY["tq/data-row-removed"])
    check("S12 天花板清單有 Swift 的句子", sum(x.startswith("Swift:") for x in m._TG_LIMITS) >= 3, [x[:20] for x in m._TG_LIMITS])


def t_tq_guard_sw_scale():
    """[S13] 輸入放大 4 倍,耗時不超過 8 倍(下限 0.25 秒),不丟例外。守的錯:逐個位置往回掃的平方級寫法、遞迴爆堆疊。"""
    import time as _time
    m = _tqg_module()
    if getattr(m, "_tg_sw_parse", None) is None:
        check("S13 有 Swift 的測試檔判讀", False, "沒有 _tg_sw_parse")
        return
    ops = m._TG_LANG_OPS["swift"]

    def timed(txt):
        best, n = None, 0
        for _ in range(2):
            t0 = _time.process_time()
            r = m._tg_sw_parse(txt)
            m._tg_sw_align(r["fns"], r["fns"])
            for f in r["fns"].values():
                sp = ops["spans"](f)
                ops["has_assertion"](f), ops["self_compare"](f, False, sp), ops["not_run"](f, sp), ops["conditional"](f, sp)
                ops["catch_no_fail"](f), ops["presence_only"](f, sp), ops["extra"]("a.swift", "k", f, f)
            m._tg_sw_test_hits(r, "a.swift")
            dt, n = _time.process_time() - t0, len(r["fns"])
            best = dt if best is None else min(best, dt)
        return best, n
    dirs = [(0, "#if A"), *((i, f"#elif B{i}") for i in range(1, 30)), (30, "#else"), (31, "#endif")]
    ifs = m._tg_cs_ifs(dirs)
    check("S13 分支串的條件字串不翻倍(C# 共用)", max(len(c) for _p, cs in ifs for c in cs) < 400, max(len(c) for _p, cs in ifs for c in cs))
    check("S13 每個分支的條件仍是前面的否定加自己", ifs[2][1] == ("!(A) && !(B1) && B2",) and ifs[-2][1][0].endswith("!(B29)") and ifs[-1][1] == (), ifs[2])
    many = _tqs_plan([_tqs_target(skippedTests=[f"A/t{i}"]) for i in range(8000)])
    t0 = _time.process_time()
    got = m._tg_plan_targets(many)
    check("S13 測試計劃檔同一個目標重複 8000 次不變平方級", len(got) == 1 and len(next(iter(got.values()))["skip"]) == 8000 and _time.process_time() - t0 < 1, len(got))
    H, T = "import XCTest\nfinal class A: XCTestCase {\n func testA() throws {\n", "\n }\n}\n"
    for label, n, mk in (
            ("斷言", 2000, lambda n: H + "  XCTAssertEqual(a, 1)\n" * n + T),
            ("#elseif 串", 200, lambda n: H + "#if os(A)\nXCTAssertTrue(a)\n" + "".join(f"#elseif os(B{i})\nXCTAssertTrue(a)\n" for i in range(n)) + "#endif" + T),
            ("同名函式", 2000, lambda n: "import XCTest\nclass T: XCTestCase {\n" + "    func testA() { XCTAssertEqual(a, 1) }\n" * n + "}\n"),
            ("資料列", 5000, lambda n: "import Testing\n@Test(arguments: [" + ",".join(map(str, range(n))) + "]) func a(x: Int) { #expect(x == 1) }\n"),
            ("do/catch", 1000, lambda n: H + "  do { try a() } catch { XCTAssertEqual(e, 1) }\n" * n + T),
            ("return", 2000, lambda n: H + "  guard a else { return }\n" * n + "  XCTAssertTrue(a)" + T),
            ("else if", 1000, lambda n: H + "if a { XCTAssertTrue(a) }" + " else if b { XCTAssertTrue(a) }" * n + T),
            ("巢狀大括號", 1000, lambda n: H + "if a {" * n + "XCTAssertTrue(a)" + "}" * n + T),
            ("巢狀閉包裡的 return", 1000, lambda n: H + "f {" * n + " return; XCTAssertTrue(a)" + "}" * n + T),
            ("巢狀插值", 2000, lambda n: H + 'x("' + '\\("' * n + "a" + '")' * n + '")\nXCTAssertTrue(a)' + T),
            ("連續引號", 4000, lambda n: H + '"' * n + T),
            ("連續斜線", 4000, lambda n: H + " = /(" * n + T),
            ("沒收尾的 #/", 4000, lambda n: H + "x = #/\n" * n + T),
            ("沒收尾的巢狀註解", 5000, lambda n: H + "/*" * n + T),
            ("屬性串", 2000, lambda n: "import Testing\n" + "@Foo(1) " * n + "@Test func a() { #expect(a == 1) }\n"),
            ("巢狀型別", 1000, lambda n: "import Testing\n" + "struct A {" * n + "@Test func a() { #expect(a == 1) }" + "}" * n)):
        t1, _n1 = timed(mk(n))
        t2, _n2 = timed(mk(4 * n))
        check(f"S13 {label}:放大 4 倍耗時不超過 8 倍", t2 <= max(8 * t1, 0.25), f"{t1:.3f}s → {t2:.3f}s")
