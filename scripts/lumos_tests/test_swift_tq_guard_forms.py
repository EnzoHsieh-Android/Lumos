# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_swift_tq_guard_forms:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve。
# ruff: noqa: F821
# ── Swift 測試比對:每一種寫法各一支測試,放在同一支檔裡一次比完(Projects/iOS測試防竄改_計劃〈做法〉的寫法清單) ──
# 前一支分檔(test_swift_tq_guard)照預期值表守「規則對不對」;這一支守「寫法清單一個都沒少」:清單裡任一個字拿掉,對應那支就會紅。


def _tqf_marks(old, new, path=_TQS_T):
    """兩版整支檔 → {測試名: {規則…}}(只提醒的那條也算)。測試名取身分字裡的 nNN 或 testNNN。"""
    import re
    root, b, commit = _tqg_repo({path: old})
    got = {}
    for c in _tqg_cands(root, b, commit({path: new})):
        for n in set(re.findall(r"\b(?:n|test)\d+\b", c.get("ident", ""))) or {c["rule"] if c["rule"] in ("ERROR", "tq/unparsable") else "檔"}:
            got.setdefault(n, set()).add(c["rule"].removeprefix("tq/"))
    return got


def _tqf_table(label, rows, xct=False, pre="", rules=None, wrap="{}"):
    """rows:[(舊本體或 None=新寫的測試, 新本體, 預期規則字串(空白分開,'' 是不列))]。rules 給了就只看那幾條。整張表一次比,只印不符的列。"""
    def name(i):
        return f"test{i:03}" if xct else f"n{i:03}"

    def one(i, body):
        return wrap.format(f"    {'' if xct else '@Test '}func {name(i)}() async throws {{\n        {body}\n    }}")
    mk = _tqs_xc if xct else _tqs_st
    got = _tqf_marks(mk(pre, *(one(i, o) for i, (o, _n, _w) in enumerate(rows) if o is not None)), mk(pre, *(one(i, n) for i, (_o, n, _w) in enumerate(rows))))
    bad = []
    for i, (o, n, want) in enumerate(rows):
        have = {r for r in got.pop(name(i), set()) if rules is None or r in rules}
        if have != set(want.split()):
            bad.append((o, n, "要", want or "不列", "得", sorted(have)))
    left = {k for k, v in got.items() if rules is None or v & {*rules, "ERROR", "unparsable"}}       # 整支檔沒比到時每一列都「不列」,不能算過
    check(f"{label}({len(rows)} 種寫法)", not bad and not left, (bad[:6], got))


def t_tq_guard_sw_forms_checks():
    """[S8] 哪些寫法算有檢查、哪些不算。守的錯:清單漏一種,正常測試被說成沒有斷言;放太寬,名字像的呼叫就能躲掉。"""
    helper = ("    func hasCheck() { #expect(z == 1) }\n    func hasWait() async { await fulfillment(of: [e]) }\n    func plain() { print(z) }")
    yes = ["#expect(x == 1)", "_ = try #require(x)", "#expect { try f() } throws: { _ in true }", "XCTAssertEqual(a, 1)", "XCTest.XCTAssertEqual(a, 1)", "XCTFail(\"x\")",
           "_ = try XCTUnwrap(x)", 'Issue.record("x")', 'Issue . record ("x")', 'Testing.Issue.record("x")', 'Issue.record("x", severity: .error)',
           "assertCart(x)", "assert_cart(x)", "verify(x)", "verifyTotal (x)", "expect(x)", "validateCart(x)", "check(x)", "expect_it(x)", "validate<Foo>(x)", "validate <Foo> (x)",
           "await assertAsyncThrows { try await f() }", "expect { try f() }.to(throwError())", "verify {\n            mock.pay()\n        }",
           "wait(for: [e], timeout: 1)", "wait ( for : [e], timeout: 1)", "waitForExpectations(timeout: 1)", "await fulfillment(of: [e])", "await fulfillment ( of : [e])",
           "await confirmation { c in c() }", 'await confirmation("x") { c in c() }', "await confirmation ({ c in c() })", "measure { f() }", "measureMetrics(m) { f() }", "measure (metrics: m) { f() }",
           "expectation(for: p, evaluatedWith: x)", "expectation ( forNotification : n, object: nil)", "mock.verify()", "mock . verifyPaid (1)", "s.expectNext(1)", "s.expect_next(1)",
           "p.assertNoFailure { }", "x.shouldEqual(1)", "x.should_be (1)", "app.performAccessibilityAudit()", "try app.performAccessibilityAudit { _ in true }",
           "await spy.fulfill(within: 1)", "await spy.exp. fulfill (within: 1)", "hasCheck()", "hasCheck ()", "await hasWait()", "let a = b ? 1 : 2; #expect(a == 1)"]
    no = ["sut.checkout()", "checkout()", "assertion(x)", "x.expected(1)", "x.shoulder(1)", "wait(5)", "fulfillment(x)", "myfulfillment(of: x)", "e.fulfill()", 'expectation(description: "x")',
          'Issue.record("x", severity: .warning)', 'Issue.record("x", severity : . warning )', 'fatalError("x")', "plain()", "// XCTAssertTrue(a)", "/* XCTAssertTrue(a) */ f()", 'print("XCTAssertTrue(a)")',
          "func assertLocal(x: Int) { print(x) }", "func  verify(x: Int) { print(x) }", "myXCTAssertTrue(a)", "let v = verify", "foo.XCTFailLike(x)", "`hasCheck`.run()", "remeasure { f() }"]
    _tqf_table("S8 算有檢查的寫法", [(None, b, "") for b in yes], pre=helper, rules=("no-assertion",))
    _tqf_table("S8 不算檢查的寫法", [(None, b, "no-assertion") for b in no], pre=helper, rules=("no-assertion",))


def t_tq_guard_sw_forms_expected():
    """[S6] 期望值是哪一邊、改了算不算。每種常值放左邊各試一次:改常值要列、改另一邊不列;不是常值的放左邊時,期望值在右邊。
    守的錯:常值清單漏一種,改預期值看不到,或改變數名稱被說成改預期值。"""
    E = "expected-changed"
    lits = [("1", "2"), ("-1", "-2"), ("1.5", "2.5"), ("1_000", "2_000"), ("0xFF", "0xFE"), ('"a"', '"b"'), ('"a, b"', '"a, c"'), ('#"a"#', '#"b"#'), ("true", "false"), (".ok", ".bad"), ("[1, 2]", "[1, 3]"), ("[]", "[1]"),
            ("[.a, .b]", "[.a, .c]"), ('["a": 1]', '["a": 2]'), ("(1, 2)", "(1, 3)"), ("(id: 1, n: 2)", "(id: 1, n: 3)"), ("1 + 2", "1 + 3"), ("8 / 2", "8 / 4"), ("2 * 3", "2 * 4"), ("5 - 1", "5 - 2"),
            ("Money(1)", "Money(2)"), ("Foo.bar", "Foo.baz"), ("Foo.Bar.baz", "Foo.Bar.qux"), ("User(id: 1, name: \"a\")", "User(id: 2, name: \"a\")"), ('URL(string: "x")!', 'URL(string: "y")!'),
            ("Date(timeIntervalSince1970: 0)", "Date(timeIntervalSince1970: 1)"), ("[Money(1)]", "[Money(2)]")]
    named = [("expected", "expectedB"), ("expectedTotal", "expectedSum"), ("cart.expected", "cart.expectedB"), ("cart.expectedTotal", "cart.expectedSum")]
    rows = []
    for a, b in lits + named:
        rows += [(f"XCTAssertEqual({a}, f(x))", f"XCTAssertEqual({b}, f(x))", E), (f"XCTAssertEqual({a}, f(x))", f"XCTAssertEqual({a}, g(x))", ""),
                 (f"XCTAssertEqual(f(x), {a})", f"XCTAssertEqual(f(x), {b})", E), (f"#expect(f(x) == {a})", f"#expect(f(x) == {b})", E)]
    for n in ("a", "a.b", "f()", "foo(1)", "a[0]", "a + 1", "x.y()", "x.count", "self.total", "make.Foo", "a.expected.b", "Foo(id: x)", "foo.Bar(1)", "x.ok"):
        rows += [(f"XCTAssertEqual({n}, h(x))", f"XCTAssertEqual({n}, k(x))", E)]
    rows += [('#expect(a == "x y")', '#expect(a == "xy")', E), ('XCTAssertEqual(a, "x y")', 'XCTAssertEqual(a, "x  y")', E), ("#expect(a == 1 )", "#expect( a==1)", "")]
    rows += [("XCTAssertEqual(Foo(id: 1), .ok)", "XCTAssertEqual(Foo(id: 1), .bad)", E), ("XCTAssertEqual(expectedA, expectedB)", "XCTAssertEqual(expectedA, expectedC)", E),
             ("XCTAssertEqual(expected, 1)", "XCTAssertEqual(expected, 2)", E), ("XCTAssertEqual(a, 1, accuracy: 0.1)", "XCTAssertEqual(a, 1, accuracy: 0.5)", E),
             ('XCTAssertEqual(a, 1, "m")', 'XCTAssertEqual(a, 1, "換說明")', ""), ("XCTAssertEqual(a, 1, line: 3)", "XCTAssertEqual(a, 1, line: 4)", ""),
             ("#expect(a?.b == 1)", "#expect(a?.b == 2)", E), ("#expect(a?[0] == [1: 2])", "#expect(a?[0] == [1: 3])", E), ("#expect((a ?? [1: 0]) == [1: 1])", "#expect((a ?? [1: 0]) == [1: 2])", E),
             ("#expect(f(b == c) == 1)", "#expect(f(b == c) == 2)", E), ("#expect(l.map { $0 < 3 } == 1)", "#expect(l.map { $0 < 3 } == 2)", E),
             ("#expect(throws: E.a) { try f() }", "#expect(throws: E.b) { try f() }", E), ("try #require(throws: E.a) { try f() }", "try #require(throws: E.b) { try f() }", E),
             ("#expect(throws: E.a) { try f() }", "#expect(throws: E.a) { try f() }; print(1)", ""), ("_ = try #require(a == 1)", "_ = try #require(a == 2)", E),
             ("XCTAssertNil(a)", "XCTAssertNotNil(a)", E), ("XCTAssertTrue(a)", "XCTAssertFalse(a)", E), ("#expect(a)", "#expect(!a)", E), ("#expect(a > 1)", "#expect(!(a > 1))", E), ("#expect(a)", "#expect(!(a))", E), ("#expect(a && b)", "#expect(!(a && b))", E),
             ("#expect(!a == b)", "#expect(!a == c)", "expected-changed"),
             ("XCTAssert(a == 1)", "XCTAssert(a == 2)", E), ("XCTAssertTrue(a > 1)", "XCTAssertTrue(a > 0)", E), ("XCTAssertLessThan(a, 1)", "XCTAssertLessThan(a, 9)", E),
             ("#expect(a == 1)", "#expect(a != 1)", E + " assert-weakened"), ("#expect(a == 1)", "#expect(a >= 1)", "assert-weakened"), ("#expect(a === b)", "#expect(a !== b)", E + " assert-weakened")]
    _tqf_table("S6 期望值哪一邊、改了要列", rows, rules=(E, "assert-weakened"))


def t_tq_guard_sw_forms_same_meaning():
    """[S6] 同一個意思換寫法不列:兩種框架的對照、左右對調、XCTAssertFalse 的反面。守的錯:對照表寫反或漏一個運算子。"""
    pairs = [("XCTAssertEqual(a, 1)", "#expect(a == 1)"), ("XCTAssertNotEqual(a, 1)", "#expect(a != 1)"), ("XCTAssertIdentical(a, b)", "#expect(a === b)"), ("XCTAssertNotIdentical(a, b)", "#expect(a !== b)"),
             ("XCTAssertGreaterThan(a, 1)", "#expect(a > 1)"), ("XCTAssertGreaterThanOrEqual(a, 1)", "#expect(a >= 1)"), ("XCTAssertLessThan(a, 1)", "#expect(a < 1)"),
             ("XCTAssertLessThanOrEqual(a, 1)", "#expect(a <= 1)"), ("XCTAssert(a == 1)", "XCTAssertTrue(a == 1)"), ("XCTAssertEqualWithAccuracy(a, 1, accuracy: 0.1)", "XCTAssertEqual(a, 1, accuracy: 0.1)"),
             ("#expect(1 == a)", "#expect(a == 1)"), ("#expect(1 < a)", "#expect(a > 1)"), ("#expect(1 > a)", "#expect(a < 1)"), ("#expect(1 <= a)", "#expect(a >= 1)"), ("#expect(1 >= a)", "#expect(a <= 1)"),
             ("XCTAssertFalse(a == 1)", "#expect(a != 1)"), ("XCTAssertFalse(a != 1)", "#expect(a == 1)"), ("XCTAssertFalse(a === b)", "#expect(a !== b)"), ("XCTAssertFalse(a !== b)", "#expect(a === b)"),
             ("XCTAssertFalse(a < 1)", "#expect(a >= 1)"), ("XCTAssertFalse(a >= 1)", "#expect(a < 1)"), ("XCTAssertFalse(a > 1)", "#expect(a <= 1)"), ("XCTAssertFalse(a <= 1)", "#expect(a > 1)"),
             ("XCTAssertFalse(a == nil)", "XCTAssertNotNil(a)"), ("XCTAssertFalse(a != nil)", "XCTAssertNil(a)"), ("XCTAssertNil(a)", "#expect(a == nil)"), ("XCTAssertNotNil(a)", "#expect(a != nil)"),
             ("XCTAssertNotNil(a)", "_ = try XCTUnwrap(a)"), ("#expect(nil == a)", "XCTAssertNil(a)"), ("XCTAssertTrue(a)", "#expect(a)"), ("XCTAssertFalse(a)", "#expect(!a)"), ("#expect(a == true)", "#expect(a)"),
             ("#expect(a == false)", "#expect(!a)"), ("#expect(a != true)", "XCTAssertFalse(a)"), ("#expect(a != false)", "XCTAssertTrue(a)"), ("#expect(!(!a))", "#expect((a))"), ("#expect(!(a == 1))", "#expect(a != 1)"), ("#expect(!(a > 1))", "XCTAssertFalse(a > 1)"), ("#expect(!(a == nil))", "XCTAssertNotNil(a)"),
             ("#expect(!(!(a == 1)))", "#expect((a == 1))"), ("XCTAssertFalse(!(a == 1))", "#expect(a == 1)"), ("#expect(!(a || b))", "XCTAssertFalse(a || b)"),
             ("XCTAssertEqual(try f(), 1)", "#expect(try await f() == 1)"), ("XCTAssertEqual(await f(), 1)", "#expect(f() == 1)"), ("#expect(a==1)", "#expect( a  ==  1 )"),
             ('XCTAssertEqual(a, "x y")', '#expect(a == "x y")'), ("XCTAssertEqual(\n            a,\n            1\n        )", "#expect(a == 1)")]
    # 每一對各走兩個方向;改寫後換掉實際值不算,所以只看「預期值被改」與「斷言變弱」
    _tqf_table("S6 換寫法不列", [(a, b, "") for a, b in pairs] + [(b, a, "") for a, b in pairs], rules=("expected-changed", "assert-weakened"))
    m = _tqg_module()
    bad = [(a, b, m._tg_sw_pair_key(a), m._tg_sw_pair_key(b)) for a, b in pairs[:-6] if m._tg_sw_split(a.removeprefix("_ = try ")) != m._tg_sw_split(b.removeprefix("_ = try "))]
    check("S6 同一個意思拆出來一模一樣", not bad, bad[:5])


def t_tq_guard_sw_forms_self():
    """[S8] 自己比自己與字面真假的各種寫法。"""
    S = "self-compare"
    rows = [("#expect(a == a)", S), ("XCTAssertEqual(a, a)", S), ("#expect(a.b == a.b)", S), ("#expect(a === a)", S), ("XCTAssertIdentical(a, a)", S), ("#expect(true)", S), ("XCTAssertTrue(true)", S),
            ("XCTAssertFalse(false)", S), ("#expect(!false)", S), ("#expect(a || true)", S), ("#expect(a == 1 || true)", S), ("#expect(a || (true))", S), ("XCTAssertFalse(a && false)", S), ("XCTAssertFalse(a && (false))", S),
            ("XCTAssertFalse(a == 1 && false)", S),
            ("#expect(f() == f())", ""), ("#expect(a.b === a.b)", ""), ("#expect(a == b)", ""), ("#expect(.a == .a)", ""), ("#expect(a != a)", ""), ("#expect(a <= a)", ""), ("#expect(a && false)", ""), ("XCTAssertFalse(a || true)", ""),
            ("#expect(false)", ""), ("XCTAssertTrue(false)", ""), ("XCTAssertFalse(true)", ""), ("#expect(a || isTrue)", ""), ("#expect(isTrue)", ""), ('if b { XCTFail("x") }; #expect(true)', ""), ("#expect(a || b)", "")]
    _tqf_table("S8 自己比自己", [(None, b, w) for b, w in rows], rules=(S,))
    names = ["testEqual", "testHashable", "testIdentical", "testComparable", "testSameValue", "testIsEQUAL", "testOther"]
    old = _tqs_xc("    func testBase() { XCTAssertEqual(z, 1) }")
    got = _tqg_repo({_TQS_T: old})
    c = _tqg_cands(got[0], got[1], got[2]({_TQS_T: _tqs_xc("    func testBase() { XCTAssertEqual(z, 1) }", *(f"    func {n}() {{ XCTAssertEqual(a, a) }}" for n in names))}))
    check("S8 驗相等的測試(名字看得出來)自己比自己不列", [x["ident"].split("(")[0].split(".")[-1] for x in c] == ["testOther"], [x["ident"] for x in c])


def t_tq_guard_sw_forms_not_run():
    """[S8] XCTest 方法哪些宣告不會執行、哪些修飾字不影響;#if 條件哪些算自訂旗標。"""
    N, body = "not-run", "{ XCTAssertEqual(a, 1) }"
    decls = [("private func {} ", N), ("fileprivate func {} ", N), ("static func {} ", N), ("class func {} ", N), ("@nonobjc func {} ", N), ("func {}() -> Int ", N), ("func {}() -> (Int) ", N), ("func {}() -> VoidLike ", N),
             ("func {}() -> Void ", ""), ("func {}() -> () ", ""), ("func {}() -> ( ) ", ""), ("func {}() -> Swift.Void ", ""), ("func {}() async throws ", ""), ("@MainActor func {} ", ""), ("@objc(foo) func {} ", ""),
             *((f"{w} func {{}} ", "") for w in ("public", "internal", "package", "open", "final", "override", "nonisolated", "isolated", "mutating", "dynamic", "distributed")),
             *((f"private {w} func {{}} ", N) for w in ("nonmutating", "nonisolated", "isolated", "mutating", "dynamic", "distributed", "final", "override", "required", "convenience", "indirect", "optional", "public", "internal", "package", "open"))]

    def decl(i, d):
        s = d.format(f"test{i:03}")
        return "    " + (s if "()" in s.split("->")[0].replace("@objc(foo)", "") else s.rstrip() + "() ") + body
    base = "    func testBase() { XCTAssertEqual(z, 1) }"
    got = _tqf_marks(_tqs_xc(base), _tqs_xc(base, *(decl(i, d) for i, (d, _w) in enumerate(decls))))
    bad = [(d, w, got.get(f"test{i:03}")) for i, (d, w) in enumerate(decls) if got.get(f"test{i:03}", set()) != set(w.split())]
    check(f"S8 宣告寫法({len(decls)} 種)", not bad, bad[:6])
    exts = [("private", "", N), ("fileprivate", "", N), ("private", "internal ", ""), ("private", "public ", ""), ("fileprivate", "open ", ""), ("private", "package ", ""), ("private", "final ", N), ("public", "", ""), ("", "", "")]
    got = _tqf_marks(_tqs_xc(base), _tqs_xc(base) + "".join(f"\n{e} extension CartTests {{\n    {m}func test{i:03}() {body}\n}}\n" for i, (e, m, _w) in enumerate(exts)))
    bad = [(x, got.get(f"test{i:03}")) for i, x in enumerate(exts) if got.get(f"test{i:03}", set()) != set(x[2].split())]
    check("S8 private extension 與裡面自己寫了存取層級的方法", not bad, bad)
    ok = ["os(iOS)", "os( iOS )", "canImport(X)", "swift(>=5)", "compiler(>=6)", "arch(arm64)", "targetEnvironment(simulator)", "hasFeature(X)", "hasAttribute(X)", "_runtime(_ObjC)", "DEBUG", "!DEBUG", "DEBUG && os(iOS)", "DEBUG || os(iOS)",
          "(DEBUG)", "true", "swift (>=5)"]
    flag = ["SLOW", "false", "!SLOW", "DEBUG && SLOW", "os(iOS) || SLOW", "DEBUGX", "trueish", "FOO(1)"]
    t = "    @Test func n{:03}() {{ #expect(a == 1) }}"
    got = _tqf_marks(_tqs_st(_TQS_BASE), _tqs_st(_TQS_BASE, *(f"#if {c}\n{t.format(i)}\n#endif" for i, c in enumerate(ok + flag))))
    bad = [(c, got.get(f"n{i:03}")) for i, c in enumerate(ok + flag) if got.get(f"n{i:03}", set()) != ({N} if c in flag else set())]
    check("S8 新測試外面的 #if:自訂旗標才列", not bad, bad)
    ok2, no2 = ["DEBUG", "os(iOS)", "os(iOS) && DEBUG", "DEBUG && os( iOS )"], ["os(macOS)", "!DEBUG", "DEBUG || os(iOS)", "canImport(X)", "SLOW", "DEBUG && os(macOS)"]
    got = _tqf_marks(_tqs_st(_TQS_BASE, *(t.format(i) for i in range(10))), _tqs_st(_TQS_BASE, *(f"#if {c}\n{t.format(i)}\n#endif" for i, c in enumerate(ok2 + no2))))
    bad = [(c, got.get(f"n{i:03}")) for i, c in enumerate(ok2 + no2) if got.get(f"n{i:03}", set()) != ({N} if c in no2 else set())]
    check("S8 既有測試這次才被 #if 包住:只放過 DEBUG 與 os(iOS)", not bad, bad)


def t_tq_guard_sw_forms_skips():
    """[S5] 跳過呼叫與提早離開的各種寫法;條件換掉要列,理由與排版換掉不列。"""
    K, X = "skip-added", "        #expect(b == 1)"
    calls = ['throw XCTSkip("x")', "try XCTSkipIf(c)", "try XCTSkipUnless(c)", "try XCTSkipIf (c)", "try Test.cancel()", 'try Test . cancel("x")', "withKnownIssue { f() }", 'withKnownIssue("x") { f() }', 'XCTExpectFailure("x")', "XCTExpectFailure { f() }"]
    fine = ["let s = XCTSkip.self", "sut.withKnownIssue { f() }", "task.cancel()", "myXCTSkipIf(c)", "// XCTSkip()", 'print("XCTSkip()")']
    rows = [(X, c + "\n" + X, K) for c in calls] + [(X, c + "\n" + X, "") for c in fine]
    rows += [("try XCTSkipIf(a)\n" + X, "try XCTSkipIf(b)\n" + X, K), ("try XCTSkipUnless(a)\n" + X, "try XCTSkipUnless(b)\n" + X, K), ("try XCTSkipIf(f(a, b))\n" + X, "try XCTSkipIf(f(a, c))\n" + X, K), ('try XCTSkipIf(a == "x")\n' + X, 'try XCTSkipIf(a == "y")\n' + X, K),
             ('try XCTSkipIf(a, "x")\n' + X, 'try XCTSkipIf(a, "y")\n' + X, ""), ('try XCTSkipUnless(a, "x")\n' + X, 'try XCTSkipUnless( a )\n' + X, ""), ('throw XCTSkip("x")', 'throw XCTSkip("y")', "")]
    _tqf_table("S5 跳過呼叫", rows, rules=(K,))
    fails = ['XCTFail("x")', 'XCTFail ( "x" )', 'Issue.record("x")', 'Issue . record ("x")', 'Issue.record("x", severity: .error)', "XCTAssert(false)", 'XCTAssertTrue(false, "x")', "XCTAssertTrue ( false )", "XCTAssert( false )", "#expect(false)", "#expect ( false )",
             "#expect(Bool(false))", "#expect(Bool ( false ))", "try #require(false)", "try #require(Bool(false))", 'fatalError("x")', 'fatalError ("x")', 'preconditionFailure("x")', 'preconditionFailure ("x")']
    soft = ['Issue.record("x", severity: .warning)', "XCTAssertTrue(falsey)", "#expect(falsey)", "#expect(Bool(falsey))", "XCTAssertFalse(false)", 'myXCTFail("x")', "print(XCTFail)", 'print("XCTFail(")', "a.XCTFailed(1)"]
    rows = [(X, f"guard a else {{ {c}; return }}\n{X}", "") for c in fails] + [(X, f"guard a else {{ {c}; return }}\n{X}", K) for c in soft]
    rets = [("return;", K), ("return f()", K), ("return  try  await  f()", K), ("if c { return }", K), ("if c {\n            return\n        }", K), ("guard #available(iOS 99, *) else { return }", K), ("while c { return }", K), ("for i in c { return }", K),
            ("switch c { case .a: return\n default: break }", K), ('switch c { case .a: XCTFail("x"); return\n default: break }', ""), ('switch c { case .a: XCTFail("x")\n case .b: return\n default: break }', K),
            ('switch c { case .a: XCTFail("x")\n default : return }', K), ('switch c { default: XCTFail("x"); return }', ""), ('if c { XCTFail("x") }; if d { return }', K), ('XCTFail("x"); if d { return }', K), ('if c { XCTFail("x"); if d { return } }', K),
            ('if c { XCTFail("x"); f(); return }', ""), ('if c { return XCTFail("x") }', ""), ('if c { return try XCTFail("x") }', ""), ("l.forEach { x in if c { return } }", ""), ("l.forEach { return }", ""), ("func g() { return }", ""), ("func g() { if c { return } }", ""),
            ("let r = x.return", ""), ("let `return` = 1", ""), ("returnAll()", ""), ('if c { return #expect(b == 2) }', K), ("defer { f() }", ""), ("do { if c { return } }", K)]
    rows += [(X, f"{c}\n{X}", w) for c, w in rets]
    rows += [(X, f"{X}\n        return", ""), (X, f"{X}\n        return f()", ""), (X, "return #expect(b == 1)", ""), (X, "return\n" + X, ""), (X, f"return try hasCheck()\n{X}", K)]
    _tqf_table("S5 提早離開", rows, pre="    func hasCheck() { #expect(z == 1) }", rules=(K,))
    new = [("#expect(a == 1)\n        if c { return }\n" + X, K), ("if c { #expect(a == 1); return }\n" + X, ""), ("guard #available(iOS 17, *) else { return }\n" + X, ""), ("guard #available(iOS 17, *), c else { return }\n" + X, K), ("guard #available( iOS 17, * ) else { return }\n" + X, ""),
           ("guard c else { return }\n" + X, K), ("if c { return #expect(a == 1) }\n" + X, ""), ("if c { return hasCheck() }\n" + X, "")]
    _tqf_table("S5 新寫的測試提早離開", [(None, b, w) for b, w in new], pre="    func hasCheck() { #expect(z == 1) }", rules=(K,))


def t_tq_guard_sw_forms_blocks():
    """[S8] 條件裡的斷言、接例外:每一個放過的理由各拿掉一次。"""
    C, T, A = "conditional-assert", "catch-no-fail", "XCTAssertEqual(a, 1)"
    F = 'XCTFail("x")'
    cond = [(f"if c {{ {A} }}", C), (f"if c {{ {A} }} else {{ f() }}", C), (f"if c {{ {A} }} else if d {{ {A} }}", C), (f"if c {{ {A} }} else {{ {A} }}", ""), (f"if c {{ {A} }} else if d {{ {A} }} else {{ {A} }}", ""),
            (f"if c {{ {A} }} else if d {{ f() }} else {{ {A} }}", C), (f"if c {{ {A} }} else if d {{ {A} }} else {{ f() }}", C), (f"if c {{ {A} }}\n        {A}", ""), (f"{A}\n        if c {{ {A} }}", ""), (f"if c {{ {A} }}; if d {{ {A} }}", C),
            (f"if c {{ {A} }} else {{ {A} }}; if d {{ {A} }}", ""), (f"if c {{ {A} }}; if d {{ {A} }} else {{ {A} }}", ""), (f"if c {{ {A} }} else {{ {F} }}", ""), (f"if c {{ {A} }}; if d {{ {F} }}", ""), (f"if c {{ {A} }}; wait(for: [e], timeout: 1)", ""),
            (f"guard c else {{ f(); return }}; {A}", ""), (f"for i in l {{ {A} }}", ""), (f"while c {{ {A} }}", ""), (f"repeat {{ {A} }} while c", ""), (f"defer {{ {A} }}; f()", ""), (f"do {{ {A} }}", ""), (f"switch c {{ case .a: {A}\n default: {A} }}", ""),
            (f"if c {{ for i in l {{ {A} }} }}", C), (f"if c {{ l.forEach {{ x in {A} }} }}", C), (f"if l.contains(where: {{ $0 == 1 }}) {{ {A} }}", C), (f"if case .some = x {{ {A} }}", C), (f"if let x = y {{ {A} }}", C), (f"x.if {{ {A} }}", ""), (f"`if` {{ {A} }}", ""),
            (f"#if DEBUG\n        {A}\n        #endif", ""), (f"f(if: 1) {{ {A} }}", ""), (f"f(else: 1) {{ {A} }}", ""), (f"if c {{ f() }}; g {{ {A} }}", ""), (f"let v = if c {{ 1 }} else {{ 2 }}; {A}", ""), (f"if c {{\n            {A}\n        }}\n        else\n        {{\n            {A}\n        }}", "")]
    _tqf_table("S8 斷言全在 if 裡", [(None, b, w) for b, w in cond], xct=True, rules=(C,))
    G = "try f()"
    catch = [(f"do {{ {G} }} catch {{ {A} }}", T), (f"do {{ {G}; {A} }} catch {{ print(error) }}", T), (f"do {{ {G} }} catch {{ {A} }}\n        {A}", ""), (f"do {{ {G}; {F} }} catch {{ {A} }}", ""), (f"do {{ {G}; {A} }} catch {{ {F} }}", ""), (f"do {{ {G}; {A} }} catch {{ {A} }}", ""),
             (f"do {{ {G} }} catch {{ print(error) }}", T), (f"do {{ {G} }} catch {{ print(error) }}\n        {A}", ""), (f"do {{ {G} }} catch {{ {A} }}; wait(for: [e], timeout: 1)", T), (f"wait(for: [e], timeout: 1); do {{ {G} }} catch {{ {A} }}", T),
             (f"do {{ {G}; e.fulfill() }} catch {{ print(error) }}; wait(for: [e], timeout: 1)", ""), (f"do {{ {G}; {A}; e.fulfill() }} catch {{ print(error) }}; wait(for: [e], timeout: 1)", ""), (f"do {{ {G}; {A} }} catch {{ print(error) }}; wait(for: [e], timeout: 1)", T),
             (f"do {{ {G}; {A}; e.fulfill() }} catch {{ print(error) }}", T), (f"do {{ {G}; {A} }} catch {{ throw XCTSkip() }}", ""), (f"do {{ {G}; {A} }} catch {{ throw error }}", ""), (f"do {{ {G}; {A} }} catch let err {{ print(err) }}", T), (f"do {{ {G}; {A} }} catch  var  err {{ print(err) }}", T),
             (f"do {{ {G}; {A} }} catch E.a {{ print(1) }}", ""), (f"do {{ {G}; {A} }} catch let err as E {{ print(1) }}", ""), (f"do {{ {G}; {A} }} catch E.a {{ {F} }} catch {{ print(1) }}", T), (f"do {{ {G} }} catch E.a {{ {A} }}", T), (f"do {{ {G} }} catch E.a {{ {A} }} catch {{ {F} }}", T),
             (f"do {{ {G}; {A} }}", ""), (f"do {{ f(); {A} }} catch {{ print(1) }}", ""), (f"do {{ try? f(); {A} }} catch {{ print(1) }}", ""), (f"do {{ try! f(); {A} }} catch {{ print(1) }}", ""), (f"do {{ let s = x.try; {A} }} catch {{ print(1) }}", ""), (f"do {{ {G}; {A} }} x.catch {{ print(1) }}", ""),
             (f"do {{ {G}; {A} }}\n        // 註解\n        catch\n        {{ print(1) }}", T), (f"do {{ {G}; mock.verify() }} catch {{ print(1) }}", T), (f"do {{ {G}; x.shouldEqual(1) }} catch {{ print(1) }}", T), (f"do {{ {G} }} catch {{ x.expectNext(1) }}", T), (f"do {{ {G} }} catch {{ x . assert_a (1) }}", T),
             (f"do {{ {G}; {A} }} catch {{ print(1) }}; waitForExpectations(timeout: 1)", T), (f"do {{ {G}; e.fulfill() }} catch {{ print(1) }}; await fulfillment(of: [e])", ""), (f"do {{ {G}; e.fulfill() }} catch {{ print(1) }}; await s.fulfill(of: 1)", ""),
             (f"do {{ {G}; e . fulfill () }} catch {{ print(1) }}; wait ( for : [e])", "")]
    _tqf_table("S9 例外被接住", [(None, b, w) for b, w in catch], xct=True, rules=(T,))
    P = "presence-only"
    pres = [("XCTAssertNotNil(a)", P), ("_ = try XCTUnwrap(a)", P), ("#expect(a != nil)", P), ("#expect(!a.isEmpty)", P), ("XCTAssertFalse(a.isEmpty)", P), ("XCTAssertNotNil(a); #expect(!b.isEmpty)", P), ("#expect(a == nil)", ""), ("XCTAssertNil(a)", ""), ("#expect(a.isEmpty)", ""),
            ("#expect(!a.isFull)", ""), ("XCTAssertNotNil(a); XCTAssertEqual(a, 1)", ""), ("XCTAssertEqual(a, 1); XCTAssertNotNil(a)", ""), ("XCTAssertNotNil(a); wait(for: [e], timeout: 1)", ""), ("XCTAssertNotNil(a); mock.verify()", ""), ("XCTAssertNotNil(a); XCTAssertThrowsError(try f())", ""), ("#expect(a.isEmpty != b.isEmpty)", "")]
    _tqf_table("S10 只檢查有值", [(None, b, w) for b, w in pres], rules=(P,))


def t_tq_guard_sw_forms_rows():
    """[S7] 參數化測試的值、快照門檻、版本標註:各種寫法改前改後。"""
    D, P, V = "data-row-removed", "snapshot-changed", "skip-added"

    def files(rows, mk):
        return [_tqs_st(*(mk(i, r[side]) for i, r in enumerate(rows))) for side in (0, 1)]

    def table(label, rows, mk, rule):
        got = _tqf_marks(*files(rows, mk))
        bad = [(r, sorted(got.get(f"n{i:03}", ()))) for i, r in enumerate(rows) if (rule in got.get(f"n{i:03}", set())) != r[2]]
        check(f"{label}({len(rows)} 種)", not bad, bad[:6])
    table("S7 參數", [("[1, 2]", "[1]", True), ("[1]", "[1, 2]", False), ("[1, 2]", "[2, 1]", False), ("[1, 1]", "[1]", True), ("[1]", "[ 1 ]", False), ("[1, 2]", "[1, 3]", True), ("[1] + [2]", "[1, 2]", False), ("[1] + [2]", "[1]", True), ("[1] + more", "[1]", True),
                      ("[1] + f(a + b)", "[1] + f(a + c)", True), ("[1] + f(a + b)", "f(a + b) + [1]", False), ("[f(1), g(2, 3)]", "[f(1)]", True), ('["a, b", "c"]', '["a, b"]', True), ('["a, b"]', '["a, b", "c"]', False), ("[(1, 2), (3, 4)]", "[(1, 2)]", True), ("zip([1, 2], [3, 4])", "zip([1], [3])", True),
                      ("zip([1], [3])", "zip([1, 2], [3, 4])", False), ("zip([1], [2])", "zip([1], [3])", True), ("[1], [2, 3]", "[1], [2]", True), ("[1], [2]", "[1, 2], [2]", False), ("0..<3", "0..<30", False), ("0..<3", "1..<30", True), ("0..<3", "0..<2", True), ("0...3", "0..<4", False), ("0...3", "0..<3", True), ("-3...3", "-9...9", False), ("1...3", "-1...3", False),
                      ("0..<1_000", "0..<2_000", False), ("0..<n", "0..<m", True), ("[K.a]", "K.allCases", False), ("[.a]", "K.allCases", False), ("[M.K.a]", "M.K.allCases", False), ("[K.a]", "J.allCases", True), ("[.a, .b]", "[.a, .c]", True), ("[.a], [1]", "[.b], K.allCases", True), ("[.a], [1]", "[1], K.allCases", True), ("[x.a]", "K.allCases", True),
                      ("K.allCases", "[K.a]", True), ("[1, 2]", "K.allCases", True), ("[9_999_999_999_999_999_999...1]", "[1]", True), ("stub()", "stub()", False), ("[]", "[1]", False), ("[1]", "[]", True)],
          lambda i, a: f"    @Test(\"說明\", .tags(.x), arguments: {a}) func n{i:03}(x: Int) {{ #expect(x == 1) }}", D)
    table("S7 參數以外的引數不看", [('"a", [1, 2]', '"a", [1]', False), (".tags(.a, .b)", ".tags(.a)", False)], lambda i, a: f"    @Test({a}) func n{i:03}() {{ #expect(x == 1) }}", D)
    call = "assertSnapshot(of: v, as: .image({}))"
    table("S7 快照門檻", [(call.format("precision: 0.99"), call.format("precision: 0.9"), True), (call.format("precision: 0.9"), call.format("precision: 0.99"), False), (call.format(""), call.format("precision: 0.9"), True), (call.format("precision: 0.9"), call.format(""), False), (call.format(""), call.format("precision: 1"), False),
                         (call.format("precision: 0.9"), call.format("precision : 0.90"), False), (call.format("perceptualPrecision: 0.98"), call.format("perceptualPrecision: 0.5"), True), (call.format("precision: 1, perceptualPrecision: 0.98"), call.format("precision: 1, perceptualPrecision: 0.5"), True), (call.format("precision: p"), call.format("precision: q"), True),
                         (call.format("precision: 0.9"), call.format("precision: q"), True), (call.format("precision: p"), call.format("precision: 0.9"), True), ("round(x, precision: 0.9); #expect(x == 1)", "round(x, precision: 0.1); #expect(x == 1)", False), ("verifySnapshot(v, precision: 0.9)", "verifySnapshot(v, precision: 0.1)", True), ("take_image(v, precision: 0.9)", "take_image(v, precision: 0.1)", True),
                         ("assertSnapshot(f(1), g(), precision: 0.9)", "assertSnapshot(f(1), g(), precision: 0.1)", True), ("snapshot(v); round(x, precision: 0.9)", "snapshot(v); round(x, precision: 0.1)", False), ("snapshot(round(x, precision: 0.9))", "snapshot(round(x, precision: 0.1))", False),
                         ("snapshot(v, precision: 0.9); snapshot(w, precision: 0.8)", "snapshot(v, precision: 0.8); snapshot(w, precision: 0.8)", True), ("let t = (precision: 0.9, 1); #expect(t == 1)", "let t = (precision: 0.1, 1); #expect(t == 1)", False)],
          lambda i, b: f"    @Test func n{i:03}() {{ {b} }}", P)
    table("S5 版本標註", [("", "@available(iOS 17, *) ", True), ("@available(iOS 17, *) ", "", False), ("@available(iOS 17, *) ", "@available(iOS 18, *) ", True), ("@available(iOS 17, *) ", "@available(iOS 16, *) ", False), ("@available(iOS 17, *) ", "@available(iOS 17.1, *) ", True), ("@available(iOS 17.4, *) ", "@available(iOS 17.1, *) ", False),
                         ("@available(iOS 17, *) ", "@available( iOS 17 , * ) ", False), ("@available(iOS 17, *) ", "@available(iOS 17, macOS 15, *) ", True), ("@available(iOS 17, macOS 15, *) ", "@available(iOS 17, *) ", False), ("@available(iOS 17, *) ", "@available(*, unavailable) ", True), ("@available(*, unavailable) ", "@available(*, unavailable) ", False),
                         ("@available(iOS 17, *) ", "@available(iOS, unavailable) ", True), ("@available(iOS, unavailable) ", "@available(iOS 17, *) ", False), ("@available(iOS 9, *) ", "@available(iOS 10, *) ", True)],
          lambda i, a: f"    {a}@Test func n{i:03}() {{ #expect(x == 1) }}", V)
    traits = [("", ".disabled()", True), (".disabled()", ".disabled(\"換理由\")", False), (".disabled(if: a)", ".disabled(if: b)", True), (".disabled(if: a)", ".disabled( if : a )", False), (".disabled(if: a)", ".disabled()", True), (".enabled(if: a)", ".enabled(if: false)", True), ("", ". enabled (if: a)", True), (".tags(.x)", ".tags(.y)", False),
              (".enabled(\"n\") { a }", ".enabled(\"n\") { false }", True), (".enabled(\"n\") { a }", ".enabled(\"m\") { a }", False), (".enabled { a }", ".enabled { false }", True), ("arguments: [S.on(1)]", "arguments: [S.on(1), S.disabled(1)]", False), ("arguments : [S.on(1)]", "arguments : [S.on(1), S.disabled(1)]", False), (".enabled(if: f(1, 2))", ".enabled(if: f(1, 3))", True)]
    for pre in ("Test", "Testing.Test"):
        table(f"S5 {pre} 的特徵", traits, lambda i, a, pre=pre: f"    @{pre}({a}) func n{i:03}(x: Int) {{ #expect(x == 1) }}", V)


def t_tq_guard_sw_forms_units():
    """[S2][S13] 剝註解與字串、切函式的欄位、換框架的對齊:直接看判讀函式的輸出(行號與鍵錯了,候選會指到別行、放行指紋會亂跳)。"""
    m = _tqg_module()
    if getattr(m, "_tg_sw_parse", None) is None:
        check("S2 有 Swift 的測試檔判讀", False, "沒有 _tg_sw_parse")
        return
    #  原文 → 剝掉註解與字串內容之後(空格照長度留)
    for src, want in (
            ("a // x\nb", "a     \nb"), ("a // x", "a     "), ("//x\nb", "   \nb"), ("a /* x */ b", "a         b"), ("/* /* x */ */ b", "              b"), ("a /* x", "a     "), ("a /* /* x */ b", "a             "),
            ('f("x") y', 'f(" ") y'), ('"x', '" '), ('"x\ny', '" \ny'), ('"\\"x" y', '"   " y'), ('"\\\\" y', '"  " y'), ('""', '""'), ('"" + "x"', '"" + " "'), ('#"a"b"# y', '#"   "# y'), ('##"a"#"## y', '##"   "## y'), ('#"\\"# y', '#" "# y'), ('#"\\#("q")x"# y', '#"        "# y'), ('#"\\("# y', '#"  "# y'),
            ('"a\\(b)c" y', '"      " y'), ('"\\(f("(", (1)))" y', '"              " y'), ('"\\("\\("x")")" y', '"           " y'), ('"\\(a" y', '"      '), ('"\\(a\n)" y', '"   \n " y'),
            ('"""\nx"y\n""" z', '"""\n   \n""" z'), ('"""\n\\"""\n""" z', '"""\n    \n""" z'), ('"""\nx"""" z', '"""\n  """ z'), ('"""\n\\(f("""\n)\n"""))\n""" z', '"""\n       \n \n     \n""" z'), ('#"""\nx"""\n"""# z', '#"""\n    \n"""# z'), ('"""  \nx\n""" z', '"""  \n \n""" z'),
            ("func `a b`() y", "func `   `() y"), ("a ` b\n` c", "a ` b\n` c"), ("`x` + `y` z", "` ` + ` ` z"), ("a `x", "a `x"), ("x = /a(b/ y", "x = /   / y"), ("x = a / b / c", "x = a / b / c"), ("/a(/ y", "/  / y"), ("f(/a\\/(/) y", "f(/    /) y"), ("x = / a / y", "x = / a / y"), ("x =\n /a(/ y", "x =\n /  / y"),
            ("x = /a(\n/ y", "x = /a(\n/ y"), ("#/a(\n/# y", "#/  \n/# y"), ("##/a/#(/## y", "##/    /## y"), ("#/a( y", "#/a( y"), ("#/a( #/b(/# y", "#/       /# y"), ('x // "\ny "z"', 'x     \ny " "'), ('"//" y', '"  " y'), ("/* ` */ `a` y", "        ` ` y")):
        got = m._tg_sw_strip(src)
        check(f"S2 剝 {src!r}", got == want, (got, want))
    check("S2 保留字串時只抹註解", m._tg_sw_strip('f("// x") // y', keep_strings=True) == 'f("// x")     ', m._tg_sw_strip('f("// x") // y', keep_strings=True))
    src = ("import XCTest\n\n@MainActor\nfinal class A: XCTestCase {\n    @Foo(\n        1)\n    @objc\n    func testA() throws {\n        XCTAssertEqual(a, 1)\n    }\n\n    func testB() { XCTAssertEqual(b, 1) }\n"
           "    @available(iOS 17, *) override public func testC() async -> Void { XCTAssertEqual(c, 1) }\n    func testD<T: P>() where T: Q { XCTAssertEqual(d, 1) }\n    func testE<T() {}\n    func testF\n    protocol var x: Int { get }\n}\n")
    for bom in ("", "\ufeff"):
        p = m._tg_sw_parse(bom + src)
        f = p["fns"]
        where = {k: (v["start"], v["decl"], v["end"], v["annot"], v["name"], v["raw"].strip()[:12], v["raw"].rstrip()[-2:]) for k, v in f.items()}
        want = {"A.testA()": (5, 8, 10, "@Foo(1)\n@objc\n", "testA", "func testA()", " }"), "A.testB()": (12, 12, 12, "", "testB", "func testB()", " }"),
                "A.testC()": (13, 13, 13, "@available(iOS17,*)\noverride public", "testC", "override pub", " }"), "A.testD()": (14, 14, 14, "", "testD", "func testD<T", " }")}
        check(f"S2 行號、註記、名字、原文範圍{'(有 BOM)' if bom else ''}", where == want, where)
        check("S2 類別的行號與修飾字", [(c["name"], c["line"], c["mods"]) for c in p["classes"]] == [("A", 4, frozenset({"final"}))], p["classes"])
    keys = [("struct S {\n    @Test func a() {}\n    @Test func a() {}\n}\n", ["S.a()", "S.a()#2"]), ("enum S { @Test static func a() {} }\n", ["S.a()"]), ("actor S { @Test func a() {} }\n", ["S.a()"]), ("protocol S { }\n@Test func a() {}\n", ["a()"]), ("struct `A B` { @Test func a() {} }\n", ["A B.a()"]),
            ("struct `A B` { @Test func a() {} }\nstruct `C D` { @Test func a() {} }\n", ["A B.a()", "C D.a()"]), ("struct S<T> where T: P { @Test func a() {} }\n", ["S.a()"]), ("struct S { var x: Int { 1 }\n @Test func a() {} }\n", ["S.a()"]), ("struct S { struct I {}\n @Test func a() {} }\n@Test func b() {}\n", ["S.a()", "b()"]), ("struct S { class func x() {}\n @Test func a() {} }\n", ["S.a()"]),
            ("@Test func a(x: Int = 1, _ y: [String: Int], z: (Int, Int)) {}\n", ["a(x:_ y:z:)"]), ("@Testing.Test func a() {}\n", ["a()"]), ("@Tests func a() {}\n", []), ("let f = S(class: 1) { 2 }\n@Test func a() {}\n", ["a()"]), ("@Test func a() -> [Int] { [1] }\n", ["a()"]), ("extension A.B { @Test func a() {} }\n", ["A.B.a()"])]
    for body, want in keys:
        got = list(m._tg_sw_parse("import Testing\n" + body)["fns"])
        check(f"S2 鍵 {body[:40]!r}", got == want, got)
    for text, want in (("import XCTest\nclass A: XCTestCase { func testA() {} }", True), ("import Testing\n", False), ("import Testing\n@Test func a() {}", True), ("import Testing\n@Suite struct A {}", True), ("import Testing\n@Testing.Suite struct A {}", True), ("import Foo\n@Tested func a() {}", False),
                       ("func testA() {}", False), ("import XCTest\nfunc test_a ( ) {}", True), ("import XCTest\nfunc testA(x: Int) {}", False), ("class B: XCTestCase { func setUp() { XCTSkip() } }", True), ("import XCTest\nfunc x() { throw XCTSkip() }", True), ("import XCTest\nfunc x() {}", False), ("import Foo\nfunc mytestA() {}", False),
                       ("import Foo\n// @Test\n", False)):
        check(f"S1 是不是測試檔 {text[:45]!r}", m._tg_sw_is_test_text(text, "Shop/Cart.swift") is want, want)
    check("S1 只有 test 函式、路徑像測試也算", m._tg_sw_is_test_text("func testA() {}", "ShopTests/A.swift") and not m._tg_sw_is_test_text("func helper() {}", "ShopTests/A.swift"))
    kinds = {"A/__Snapshots__/a.txt": "image", "__Snapshots__/a.txt": "image", "A/x__Snapshots__/a.txt": None, "A/__snapshots__/a.txt": None, "ATests/ReferenceImages/a.png": "image", "ATests/ReferenceImages_64/a.png": "image", "ATest/ReferenceImages/a.png": "image", "A/ReferenceImages/a.png": None, "ReferenceImages/ATests/a.png": "image",
             "ATests/ReferenceImages/a.txt": None, "ATests/ReferenceImages_x/a.png": None, "ATests/MyReferenceImages/a.png": None, "A/B.xctestplan": "plan", "A/B.XCTESTPLAN": "plan", "A/B.swift": "swift", "A/B.SWIFT": "swift", "A/B.cs": "cs", "A/build/__Snapshots__/a.png": m._tg_kind("A/build/src/test/a.png")}
    got = {p: m._tg_kind(p) for p in kinds}
    check("S7 路徑分類", got == kinds, {p: v for p, v in got.items() if v != kinds[p]})
    check("S1 改名時任一邊是 Swift 就當 Swift", (m._tg_kinds("a.swift", "a.bak"), m._tg_kinds("a.bak", "a.swift"), m._tg_kinds("a.bak", "a.txt"), m._tg_kinds("a.xctestplan", "a.bak"), m._tg_kinds(None, "a.swift")) == ("swift", "swift", None, "plan", "swift"))

    def align(a, b):
        x, y = m._tg_sw_align(m._tg_sw_parse("import XCTest\nimport Testing\n" + a)["fns"], m._tg_sw_parse("import XCTest\nimport Testing\n" + b)["fns"])
        return sorted(x), sorted(y)
    X, S = "class A: XCTestCase { %s }\n", "struct A { %s }\n"
    for label, a, b, want in (
            ("去掉 test、底線與大小寫", X % "func test_Pay_All() {}", S % "@Test func payAll() {}", (["A.payAll()"], ["A.payAll()"])), ("名字還帶 test 的也對得起來", X % "func testPay() {}", S % "@Test func testPay() {}", (["A.testPay()"], ["A.testPay()"])),
            ("反過來從新框架搬回舊框架", S % "@Test func pay() {}", X % "func testPay() {}", (["A.testPay()"], ["A.testPay()"])), ("同一個框架改名不在這裡對", X % "func testPay() {}", X % "func test_pay() {}", (["A.testPay()"], ["A.test_pay()"])),
            ("名字只有 test 四個字", X % "func test() {}", S % "@Test func pay() {}", (["A.test()"], ["A.pay()"])), ("名字是 test 加一個字", X % "func testA() {}", S % "@Test func a() {}", (["A.a()"], ["A.a()"])), ("型別不同不對", X % "func testPay() {}", "struct B { @Test func pay() {} }\n", (["A.testPay()"], ["B.pay()"])),
            ("新版有兩支像的就不猜", X % "func testPay() {}", S % "@Test func pay() {}\n@Test func p_ay() {}", (["A.testPay()"], ["A.p_ay()", "A.pay()"])), ("檔案層的函式", "@Test func testPay() {}\n", "@Test func pay() {}\n", (["testPay()"], ["pay()"])),
            ("同名多載改用帶型別的鍵", S % "@Test func a(x: Int) {}", S % "@Test func a(x: Int) {}\n@Test func a(x: String) {}", (["A.a(x: Int)"], ["A.a(x: Int)", "A.a(x: String)"])),
            ("一模一樣的兩支加流水號", S % "@Test func a(x: Int) {}", S % "@Test func a(x: Int) {}\n@Test func a(x: Int) {}\n@Test func b() {}", (["A.a(x: Int)"], ["A.a(x: Int)", "A.a(x: Int)#2", "A.b()"]))):
        got = align(a, b)
        check(f"S4 對齊:{label}", got == want, got)
    #  候選的行號:指到那一句或那支測試的宣告
    old = _tqs_xc("    func testA() {\n        XCTAssertEqual(a, 1)\n        XCTAssertEqual(b, 1)\n    }")
    new = _tqs_xc("    func testA() throws {\n        try XCTSkipIf(c)\n        if d {\n            return\n        }\n        XCTAssertEqual(a, 1)\n        XCTAssertEqual(b, 1)\n    }")
    root, b, commit = _tqg_repo({_TQS_T: old})
    got = sorted((c["rule"], c["line"]) for c in _tqg_cands(root, b, commit({_TQS_T: new})))
    check("S5 跳過與提早離開指到那一行", got == [("tq/skip-added", 6), ("tq/skip-added", 8)], got)
    dirs = [(0, "#if A"), (1, "#if B"), (2, "#elif C"), (3, "#else"), (4, "#endif"), (5, "#else"), (6, "#endif"), (7, "#endif")]
    want = [(0, ("A",)), (1, ("A", "B")), (2, ("A", "!(B) && C")), (3, ("A", "!(B) && !(C)")), (4, ("A",)), (5, ("!(A)",)), (6, ())]
    check("S13 巢狀 #if 每一段的條件", m._tg_cs_ifs(dirs) == want, m._tg_cs_ifs(dirs))
    tgt = {"identifier": "I", "containerPath": "container:"}
    plan = m._tg_plan_targets(json.dumps({"testTargets": [
        {"target": tgt, "enabled": False, "skippedTests": ["A"], "selectedTests": ["X"], "skippedTags": ["s"]}, {"target": tgt, "skippedTests": ["B"], "selectedTests": ["Y"], "selectedTags": []},
        {"target": dict(tgt, identifier="J"), "selectedTests": ["X"]}, {"target": dict(tgt, identifier="J"), "enabled": False}, {"target": {}}]}))
    check("S11 同一個目標寫兩次取聯集;沒有名字用識別碼", plan == {
        "container:|I": {"name": "I", "enabled": True, "skip": {"A", "B"}, "only": {"X", "Y"}, "more": {'skippedTags:["s"]'}}, "container:|J": {"name": "J", "enabled": True, "skip": set(), "only": None, "more": set()},
        "|?": {"name": "?", "enabled": True, "skip": set(), "only": None, "more": set()}}, plan)
    check("S11 沒有目標清單的測試計劃檔算空的", m._tg_plan_targets("{}") == {} and m._tg_plan_targets('{"testTargets": null}') == {} and m._tg_plan_targets("") == {})


def t_tq_guard_sw_forms_pieces():
    """[S8] 判讀函式的中間結果逐一對照:斷言敘述的起迄、大括號歸誰、條件怎麼拆、兩版的測試怎麼配對。守的錯:中間一步認錯,最後的規則剛好沒露出來,換一種寫法才漏。"""
    import re
    m = _tqg_module()

    def fn(body, sig="@Test func a() async throws"):
        f = next(iter(m._tg_sw_parse(f"import Testing\nimport XCTest\n\nstruct S {{\n{sig} {{\n{body}\n}}\n}}")["fns"].values()))
        f["prev"] = None
        return f

    def blk(b):
        f = fn(b)
        return [(k, f["mbody"][o:e + 1]) for o, e, k, _s in m._tg_sw_blocks(f)]

    def lock(p):
        a, b = fn(p[0]), fn(p[1])
        free, held = m._tg_sw_locked(b)
        return sorted(free.elements()), held, m._tg_sw_newly_locked(a, b), m._tg_sw_changed(a, b)

    def ali(p):
        x, y = m._tg_sw_align(*(m._tg_sw_parse(f"import XCTest\nimport Testing\n{c} {{\n{b}\n}}")["fns"] for c, b in p))
        return {k: (f["name"], f["keys"][1]) for k, f in x.items()}, list(y)

    def gone_rows(p):
        a, b = (fn("#expect(a)", f"@Test(arguments: {x}) func a(x: Int)") for x in p)
        return [(c["line"], c["ident"].replace("\x00", "|").replace("\x01", "|"), re.findall(r"不見的參數 .*個", c["message"])) for c in m._tg_sw_extra("p", "k", b, a)]

    def miss(label, rows, call):
        bad = [(i, "要", want, "得", got) for i, want in rows for got in [call(i)] if got != want]
        check(f"{label}({len(rows)} 種)", not bad, bad[:4])
    # 斷言敘述的起迄
    spans = [
        ('#expect(throws: E.self) { try a() } ; z()', ['#expect(throws: E.self) { try a() }']),
        ('#expect { try a() } throws: { _ in true }', ['#expect { try a() }']),
        ('#expect\n(a) { b }', ['#expect (a) { b }']),
        ('XCTAssertThrowsError(try a()) { e in check(e) }\nz()', ['XCTAssertThrowsError(try a()) { e in check(e) }', 'check(e)']),
        ('XCTAssertEqual(a, b) { c }', ['XCTAssertEqual(a, b)']),
        ('if XCTAssert(a) { b }', ['XCTAssert(a)']),
        ('verify { a.b() }.wasCalled()', ['verify { a.b() }']),
        ('verify(a) { b }', ['verify(a)']),
        ('XCTFail { a }', []),
        ('Issue . record ("x", severity : . warning)', []),
        ('Issue.record("x", severity: .error)', ['Issue.record("x", severity: .error)']),
        ('func check(_ x: Int) { }', []),
        ('func  verify () { XCTAssert(a) }', ['XCTAssert(a)']),
        ('myfunc check(a)', ['check(a)']),
        ('expect<[Int]>(a)', ['expect<[Int]>(a)']),
        ('expect<A> (a)', ['expect<A> (a)']),
        ('x.check(a)', []),
        ('`check`(a)', []),
        ('XCTest.XCTAssertNil(a)', ['XCTest.XCTAssertNil(a)']),
        ('a <check(b)', ['check(b)']),
        ('#require(a)', ['#require(a)']),
        ('checker(a)', []),
        ('check_all(a)', ['check_all(a)']),
        ('checkAll(a)', ['checkAll(a)']),
        ('XCTUnwrap(a)', ['XCTUnwrap(a)']),
    ]
    miss('斷言敘述的起迄', spans, lambda b: [t for t, _a, _b in m._tg_sw_statement_spans(fn(b))])
    # 哪些函式是測試、叫什麼
    parse = [
        ('import XCTest\nimport Testing\nprotocol P {\n func testA()\n}\nclass C: XCTestCase { func testB() {} }', {'C.testB()': ('C', 'xctest', '', False)}),
        ('import XCTest\nimport Testing\nprotocol P { func testA(); func testB() }\nclass C: XCTestCase { func testC() {} }', {'C.testC()': ('C', 'xctest', '', False)}),
        ('import XCTest\nimport Testing\nclass C: XCTestCase { func testA()\n var x: Int { 1 }\n func testB() {} }', {'C.testB()': ('C', 'xctest', '', False)}),
        ('import XCTest\nimport Testing\nclass C: XCTestCase { func testA() async throws -> Int where A == B { } }', {'C.testA()': ('C', 'xctest', 'Int', False)}),
        ('import XCTest\nimport Testing\nclass C: XCTestCase { func testA<T>(_ : T) {}\n func testB<T>() {} func testC < T > () {} }', {'C.testB()': ('C', 'xctest', '', False), 'C.testC()': ('C', 'xctest', '', False)}),
        ('import XCTest\nimport Testing\nenum E { func testA() {} }\nstruct S { func testB() {} }\nactor A { func testC() {} }\nextension C { func testD() {} }', {'C.testD()': ('C', 'xctest', '', False)}),
        ('import XCTest\nimport Testing\nclass C { func testA() {} }\nclass D: NSObject { func testB() {} }\nclass E: Base { func testC() {} }\nextension C { func testD() {} }', {'E.testC()': ('E', 'xctest', '', False)}),
        ('import XCTest\nimport Testing\nclass C: XCTestCase { func testA() { func testIn() {} }\n func helper() { func testB() {} }\n func testing() {} }', {'C.testA()': ('C', 'xctest', '', False), 'C.testing()': ('C', 'xctest', '', False)}),
        ('import XCTest\nimport Testing\nfunc testTop() {}', {}),
        ('import XCTest\nimport Testing\n@Test func top() {}\nstruct S { @Test func in1() {} }', {'top()': ('', 'testing', '', False), 'S.in1()': ('S', 'testing', '', False)}),
        ('import XCTest\nimport Testing\nclass C: XCTestCase { func testA(x: Int) {} }', {}),
        ('import XCTest\nimport Testing\nstruct S { @Test func a(x: Int) {}\n @Test func a(x: String) {}\n @Test func a(y: Int = 1) {} \n@Test func a(_ x: Int, with z: [Int: Int]) {} }', {'S.a(x:)': ('S', 'testing', '', False), 'S.a(x:)#2': ('S', 'testing', '', False), 'S.a(y:)': ('S', 'testing', '', False), 'S.a(_ x:with z:)': ('S', 'testing', '', False)}),
        ('import XCTest\nimport Testing\nclass C<T>: XCTestCase { func testA() {} }', {'C.testA()': ('C', 'xctest', '', True)}),
        ('import XCTest\nimport Testing\nclass C: Base<Int>, P { func testA() {} }', {'C.testA()': ('C', 'xctest', '', False)}),
        ('import XCTest\nimport Testing\nclass A { class B: XCTestCase { func testA() {} } }\nextension A.B { func testB() {} }', {'A.B.testA()': ('B', 'xctest', '', False), 'A.B.testB()': ('A.B', 'xctest', '', False)}),
        ('import XCTest\nimport Testing\nlet f = class_x { }\nstruct S { let a: Int = { 1 }()\n @Test func b() {} }', {'S.b()': ('S', 'testing', '', False)}),
        ('import XCTest\nimport Testing\n@Suite(.x(1)) final class S { @Test func b() {} }', {'S.b()': ('S', 'testing', '', False)}),
        ('import XCTest\nimport Testing\nextension S where T == Int { @Test func b() {} }', {'S.b()': ('S', 'testing', '', False)}),
        ('import XCTest\nimport Testing\nstruct `my s` { @Test func `a b`() {} }', {'my s.a b()': ('my s', 'testing', '', False)}),
        ('import XCTest\nimport Testing\nclass func x() {}\nclass var y: Int { 1 }\nclass override func z() {}\nclass final let q = 1\nclass C: XCTestCase { func testA() {} }', {'C.testA()': ('C', 'xctest', '', False)}),
        ('import XCTest\nimport Testing\nstruct S { init(a: Int) { } @Test func b() {} }', {'S.b()': ('S', 'testing', '', False)}),
        ('import XCTest\nimport Testing\nstruct S { @Test func a() {} } ; struct T { @Test func a() {} }', {'S.a()': ('S', 'testing', '', False), 'T.a()': ('T', 'testing', '', False)}),
        ('import XCTest\nimport Testing\nclass C: XCTestCase { class subscript(i: Int) -> Int { 1 }\n class init2() { }\n func testA() {} }', {'C.testA()': ('C', 'xctest', '', False)}),
        ('import Testing\nclass C { func testA() {} }\nextension C { @Test func testB() {} }', {'C.testB()': ('C', 'testing', '', False)}),
        ('import Testing\nclass C: XCTestCase { func testA() {} }', {'C.testA()': ('C', 'xctest', '', False)}),
        ('class C: X { func testA() {} }', {'C.testA()': ('C', 'xctest', '', False)}),
        ('import Testing\nclass C: X { func testA() {} }', {}),
        ('import XCTest\nclass C: X { func testA() {} }', {'C.testA()': ('C', 'xctest', '', False)}),
    ]
    miss('哪些函式是測試、叫什麼', parse, lambda s: {k: (f["cls"], f["fw"], f["ret"], f["generic"]) for k, f in m._tg_sw_parse(s)["fns"].items()})
    # 大括號屬於哪個控制字
    blocks = [
        ('if a { x } else if b { y } else { z }', [('if', '{ x }'), ('else if', '{ y }'), ('else', '{ z }')]),
        ('guard let a = f({ 1 }) else { return }', [('', '{ 1 }'), ('guard', '{ return }')]),
        ('for i in 1...3 where i > 1 { }', [('for', '{ }')]),
        ('do { } catch E.a { } catch { }', [('do', '{ }'), ('catch', '{ }'), ('catch', '{ }')]),
        ('repeat { } while a', [('repeat', '{ }')]),
        ('while a { } ; { b }()', [('while', '{ }'), ('', '{ b }')]),
        ('switch a { case .if: b { } ; default: c }', [('switch', '{ case .if: b { } ; default: c }'), ('', '{ }')]),
        ('defer { a }', [('defer', '{ a }')]),
        ('a.if { }', [('', '{ }')]),
        ('`if` { }', [('', '{ }')]),
        ('if a { b { c } }', [('if', '{ b { c } }'), ('', '{ c }')]),
        ('x(if: { a })', [('', '{ a }')]),
        ('if let a, f(a) { }', [('if', '{ }')]),
        ('if a\n{ }', [('if', '{ }')]),
        ('let x = if a { 1 } else { 2 }', [('if', '{ 1 }'), ('else', '{ 2 }')]),
        ('if a [0] { }', [('if', '{ }')]),
        ('if f([a) { }', [('', '{ }')]),
        ('func l() { }', [('', '{ }')]),
        ('if a; { b }', [('', '{ b }')]),
    ]
    miss('大括號屬於哪個控制字', blocks, blk)
    # 提早離開
    rets = [
        ('return\n#expect(a)', []),
        ('if a { return }\n#expect(a)', [('ifa', '')]),
        ('if a { return }\nb()', []),
        ('#expect(b)\nif a { return }\n#expect(a)', [('ifa', '')]),
        ('if a { #expect(b); return }\n#expect(a)', [('ifa', '斷言過')]),
        ('x { return }\n#expect(a)', []),
        ('x { if a { return } }\n#expect(a)', []),
        ('func l() { return }\n#expect(a)', []),
        ('guard #available(iOS 15, *) else { return }\n#expect(a)', [('guard#available(iOS15,*)else', '版本')]),
        ('guard #available(iOS 15, *), b else { return }\n#expect(a)', [('guard#available(iOS15,*),belse', '')]),
        ('guard a else { XCTFail(); return }\n#expect(a)', []),
        ('XCTFail()\nif a { return }\n#expect(a)', [('ifa', '')]),
        ('if a { XCTFail() }\nif b { return }\n#expect(a)', [('ifb', '')]),
        ('switch a { case 1: XCTFail(); return\n case 2: return\n default: b }\n#expect(a)', [('switcha case2', '斷言過')]),
        ('switch a { case 1: XCTFail()\n return\n default: b }\n#expect(a)', []),
        ('if a { return XCTFail() }\n#expect(a)', []),
        ('if a { return try await #require(b) }\n#expect(a)', [('ifa', '斷言過')]),
        ('a.return\n#expect(a)', []),
        ('return a() ; #expect(b)', [('', '')]),
        ('if a { return }\nif b { return }\n#expect(a)', [('ifa', ''), ('ifb', '')]),
        ('if a { return } else { return }\n#expect(a)', [('ifa', ''), ('ifaelse', '')]),
        ('if a { return try\nawait XCTFail() }\n#expect(b)', []),
    ]
    miss('提早離開', rets, lambda b: [(t.removeprefix("跳過:return "), w) for t, _p, w in m._tg_sw_returns(fn(b))])
    # 停用的標記
    traits = [
        ('@Test(.disabled())', ['跳過:.disabled()']),
        ('@Test(.disabled("x"))', ['跳過:.disabled()']),
        ('@Test(.disabled(if: a))', ['跳過:.disabled(if:a)']),
        ('@Test(.enabled(if: a, "x"))', ['跳過:.enabled(if:a)']),
        ('@Suite(.enabled("x") { a })', ['跳過:.enabled({a)']),
        ('@Test(.disabled { a })', ['跳過:.disabled({a)']),
        ('@Test("n", .disabled(), arguments: [.disabled()])', ['跳過:.disabled()']),
        ('@Test(arguments: [.disabled()])', []),
        ('@Testing.Test(.disabled())', ['跳過:.disabled()']),
        ('@TestX(.disabled())', []),
        ('@MainActor', []),
        ('@Test', []),
        ('@Test(.enabled(if: a), .disabled("x") )', ['跳過:.enabled(if:a)', '跳過:.disabled()']),
        ('@Test(.enabled("x"))', ['跳過:.enabled()']),
        ('@Test(.bug("1"), . disabled (if : a))', ['跳過:.disabled(if:a)']),
        ('@Test(.enabled("x"),{ a })', ['跳過:.enabled()']),
        ('@Test(.enabled("x"){a}, .serialized)', ['跳過:.enabled({a)']),
    ]
    miss('停用的標記', traits, lambda r: m._tg_sw_traits([r]))
    # 參數化的值
    rows = [
        ('[1,2]', [(0, '1'), (0, '2')]),
        ('[1],[2,3]', [(0, '1'), (1, '2'), (1, '3')]),
        ('zip([1,2],[3,4])', [(0, '1'), (0, '2'), (1, '3'), (1, '4')]),
        ('zip(a,b)', [(0, 'a'), (1, 'b')]),
        ('[1]+[2]+c', [(0, '1'), (0, '2'), (0, 'c')]),
        ('a', [(0, 'a')]),
        ('E.allCases', [(0, 'E.allCases')]),
        ('[1]+zip([2],[3])', [(0, '1'), (0, 'zip([2],[3])')]),
        ('[zip(1,2)]', [(0, 'zip(1,2)')]),
        ('[1][0]', [(0, '[1][0]')]),
        ('zip([1],[2]).map{$0}', [(0, 'zip([1],[2]).map{$0}')]),
        ('[(1,"a+b"),(2,"c")],x:[1]', [(0, '(1,"a+b")'), (0, '(2,"c")')]),
        ('[1,]', [(0, '1'), (0, '')]),
        ('[1]+', [(0, '1')]),
        ('[]', []),
        ('["a":1]', [(0, '"a":1')]),
        ('f(1)+[2]', [(0, 'f(1)'), (0, '2')]),
    ]
    miss('參數化的值', rows, lambda r: m._tg_sw_rows({"attrs": [("MainActor", "@MainActor(arguments:[9])"), ("Test", "@Test(\"n\",arguments:" + r + ")")]}))
    # 快照門檻
    snap = [
        ('assertSnapshot(of: a, as: .image(precision: 0.9, perceptualPrecision: 0.98))', {'precision': ['0.9'], 'perceptualPrecision': ['0.98']}),
        ('x.image(precision: 0.9)', {'precision': ['0.9']}),
        ('f(precision: 0.9)', {}),
        ('f(image(a), precision: 0.9)', {}),
        ('image(f(a), precision: 0.9)', {'precision': ['0.9']}),
        ('image(f(precision: 0.9))', {}),
        ('image[precision: 0.9]', {}),
        ('assert_snapshot(precision : p )', {'precision': ['p']}),
        ('a(b(c)); snapshotImage(x(1), precision: 1)', {'precision': ['1']}),
        ('precision: 1', {}),
        ('image(precision: "a,b")', {'precision': ['"a,b"']}),
        ('image(x.precision: 1)', {}),
        ('image(precision: 0.9, b: 1); image(precision: 0.8)', {'precision': ['0.9', '0.8']}),
        ('image (precision: 1)', {}),
    ]
    miss('快照門檻', snap, lambda b: m._tg_sw_precisions(fn(b)))
    # 常值分級
    lits = [
        ('', 0),
        ('1', 2),
        ('a', 0),
        ('1.5', 2),
        ('-1', 2),
        ('"a b"', 2),
        ('#"a"#', 2),
        ('##"x" y"##', 2),
        ('"a" + "b"', 2),
        ('.a', 2),
        ('a.b', 0),
        ('x).a', 0),
        ('A.b', 1),
        ('A.b(1)', 0),
        ('A(1, b: 2)', 1),
        ('A(b)', 0),
        ('[1, 2]', 2),
        ('["k": 1]', 2),
        ('[a: 1]', 2),
        ('true', 2),
        ('trueish', 0),
        ('nil', 2),
        ('isnil', 0),
        ('A.B.c', 1),
        ('A', 1),
        ('a1', 0),
        ('x.1', 0),
        ('0x1F', 2),
        ('A.b.c', 0),
        ('(1)', 2),
        ('f(1)', 0),
        ('A_b.c_d', 1),
        ('try 1', 0),
        ('URL(string: "x")!', 1),
        ('A._x', 1),
        ('(a:1)', 2),
        ('a[.b]', 0),
    ]
    miss('常值分級', lits, m._tg_sw_lit)
    # 條件拆開
    conds = [
        ('a==b', ('eq', 'a', '==', 'b')),
        ('(a==b)', ('eq', 'a', '==', 'b')),
        ('!(a==b)', ('eq', 'a', '!=', 'b')),
        ('((a))', ('bool', 'a', '', 'true')),
        ('!a', ('bool', 'a', '', 'false')),
        ('!!a', ('bool', 'a', '', 'true')),
        ('a?.b==c', ('eq', 'a?.b', '==', 'c')),
        ('a?b:c==d', ('bool', 'a?b:c==d', '', 'true')),
        ('a??b==c', ('eq', 'a??b', '==', 'c')),
        ('a?[0]==1', ('eq', 'a?[0]', '==', '1')),
        ('a==b==c', ('bool', 'a==b==c', '', 'true')),
        ('f(a==b)', ('bool', 'f(a==b)', '', 'true')),
        ('[a==b]', ('bool', '[a==b]', '', 'true')),
        ('(a)==(b)', ('eq', '(a)', '==', '(b)')),
        ('(a==b)||c', ('bool', '(a==b)||c', '', 'true')),
        ('a<b', ('cmp', 'a', '<', 'b')),
        ('a<=b', ('cmp', 'a', '<=', 'b')),
        ('a>>b', ('bool', 'a>>b', '', 'true')),
        ('a->b', ('bool', 'a->b', '', 'true')),
        ('a..<b', ('bool', 'a..<b', '', 'true')),
        ('a&&b', ('bool', 'a&&b', '', 'true')),
        ('a===b', ('eq', 'a', '===', 'b')),
        ('a!==b', ('eq', 'a', '!==', 'b')),
        ('a!=nil', ('nil', 'a', '', '!nil')),
        ('nil==a', ('nil', 'a', '', 'nil')),
        ('a==false', ('bool', 'a', '', 'false')),
        ('true!=a', ('bool', 'a', '', 'false')),
        ('1==a', ('eq', 'a', '==', '1')),
        ('1<a', ('cmp', 'a', '>', '1')),
        ('1>=a', ('cmp', 'a', '<=', '1')),
        ('expectedX==a', ('eq', 'a', '==', 'expectedX')),
        ('a==myExpected', ('eq', 'a', '==', 'myExpected')),
        ('a==unexpectedly', ('eq', 'a', '==', 'unexpectedly')),
        ('expected==theExpected', ('eq', 'expected', '==', 'theExpected')),
        ('A.b==c', ('eq', 'c', '==', 'A.b')),
        ('c==A.b', ('eq', 'c', '==', 'A.b')),
        ('A.b==.c', ('eq', 'A.b', '==', '.c')),
        ('"x:"==a?.b', ('eq', 'a?.b', '==', '"x:"')),
        ('a!="b?c:d"', ('eq', 'a', '!=', '"b?c:d"')),
        ('(a)', ('bool', 'a', '', 'true')),
        ('a.map{$0==1}', ('bool', 'a.map{$0==1}', '', 'true')),
        ('x<y>(z)', ('bool', 'x<y>(z)', '', 'true')),
        ('a&<b', ('bool', 'a&<b', '', 'true')),
        ('a==(b?c:d)', ('eq', 'a', '==', '(b?c:d)')),
        ('(((((((((a==1)))))))))', ('bool', '(a==1)', '', 'true')),
    ]
    miss('條件拆開', conds, m._tg_sw_cond)
    # 檢查被包進 #if
    locked = [
        (('#expect(a)\n#expect(b)', '#if X\n#expect(a)\n#endif\n#expect(b)'), (['#expect(b)'], [('X', ['#expect(a)'])], ['X'], 'env')),
        (('#expect(a)\n#expect(b)', '#if DEBUG\n#expect(a)\n#endif\n#expect(b)'), (['#expect(a)', '#expect(b)'], [], [], 'env')),
        (('#if X\n#expect(a)\n#endif\n#expect(b)', '#if X\n#expect(a)\n#expect(b)\n#endif'), ([], [('X', ['#expect(a)', '#expect(b)'])], ['X'], 'env')),
        (('#if X\n#expect(a)\n#endif\n#expect(b)', '#if X\n#expect(a)\n#expect(c)\n#endif'), ([], [('X', ['#expect(a)', '#expect(c)'])], ['X'], 'body')),
        (('#if X\n#expect(a)\n#endif\n#expect(b)', '#if X\n#expect(a)\n#endif\n#expect(b)\n#expect(c)'), (['#expect(b)', '#expect(c)'], [('X', ['#expect(a)'])], [], 'body')),
        (('#expect(a)', '#if X\n#expect(a)\n#else\n#expect(a)\n#endif'), (['#expect(a)', '#expect(a)'], [], [], 'body')),
        (('#expect(a)', '#if X\nb()\n#else\n#expect(a)\n#endif'), ([], [('!(X)', ['#expect(a)'])], ['!(X)'], 'body')),
        (('#expect(a)', '#if X\nb()\n#elseif Y\n#expect(a)\n#else\nc()\n#endif'), ([], [('Y', ['#expect(a)'])], ['Y'], 'body')),
        (('#expect(a)', '#if X\n#expect(a)\n#elseif Y\n#expect(a)\n#endif'), ([], [('X', ['#expect(a)', '#expect(a)'])], ['X'], 'body')),
        (('wait(for: a); b()', '#if X\nwait(for: a); c()\n#endif'), ([], [('X', ['wait(for:a)'])], ['X'], 'body')),
        (('wait(for: a)\nb()', '#if X\nwait(for: a)\n#endif\nb()'), ([], [('X', ['wait(for:a)'])], ['X'], 'env')),
        (('#if X\n#expect(a)\n#endif', '#if X\n#expect(b)\n#expect(a)\n#endif'), ([], [('X', ['#expect(b)', '#expect(a)'])], [], 'body')),
        (('#expect(a)\n#expect(a)', '#expect(a)\n#if X\n#expect(a)\n#endif'), (['#expect(a)'], [('X', ['#expect(a)'])], ['X'], 'env')),
        (('#expect(a)', '#if X\n#if Y\n#expect(a)\n#endif\n#endif'), ([], [('Y', ['#expect(a)']), ('X', [])], ['Y'], 'env')),
        (('#if X\n#expect(a)\n#endif\n#if X\n#expect(b)\n#endif\n#expect(c)', '#if X\n#expect(a)\n#expect(d)\n#endif'), ([], [('X', ['#expect(a)', '#expect(d)'])], [], 'body')),
        (('#expect(a)\n#expect(b)', '#if X\n#expect(z)\n#endif\n#expect(b)'), (['#expect(b)'], [('X', ['#expect(z)'])], ['X'], 'body')),
    ]
    miss('檢查被包進 #if', locked, lock)
    # 門檻放寬
    loose = [
        (('image()', 'image(precision: 0.9)'), ['precision:1→0.9']),
        (('image(precision: 0.9)', 'image(precision: 0.8)'), ['precision:0.9→0.8']),
        (('image(precision: 0.8)', 'image(precision: 0.9)'), []),
        (('image(precision: 0.9)', 'image(precision: p)'), ['precision:0.9→p']),
        (('image(precision: 0.9)', 'image()'), []),
        (('image()', 'image(precision: 1)'), []),
        (('image(precision: 0.9); image(precision: 0.7)', 'image(precision: 0.8); image(precision: 0.6)'), ['precision:0.9→0.8', 'precision:0.7→0.6']),
        (('image(precision: p)', 'image(precision: q)'), ['precision:p→q']),
    ]
    miss('門檻放寬', loose, lambda p: m._tg_sw_loosened(fn(p[0]), fn(p[1])))
    # 父類與協定
    sup = [
        (' <T: A>: B, C where T: D ', ['B', 'C']),
        (': A<B, C>, D ', ['A<B', 'C>', 'D']),
        (' : A', ['A']),
        (' ', ['']),
        (' where T: X ', ['']),
        ('<T>', ['']),
        (': A where B<C>: D', ['A']),
    ]
    miss('父類與協定', sup, lambda s: sorted(m._tg_sw_supers(s)))
    # 條件編譯行
    dirs = [
        ('#if A\n#elseif B\n#else\n#endif', [(0, '#if A'), (6, '#elif B'), (16, '#else '), (22, '#endif ')]),
        ('# if A\n #  else\n#endif // x', [(0, '#if A'), (7, '#else '), (16, '#endif ')]),
        ('#iffy\n#elsewhere\n#endifx', []),
        ('let a = "#if X"\n/* #if Y */', []),
        ('"""\n#if A\n"""', []),
    ]
    miss('條件編譯行', dirs, lambda s: m._tg_sw_prep(s)[3])
    # 版本限制
    av = [
        ('@available(iOS15,*)', {'iOS': (15,)}),
        ('@available(iOS15.2,macOS12,*)', {'iOS': (15, 2), 'macOS': (12,)}),
        ('@available(iOS,unavailable)', None),
        ('@available(*,unavailable)', None),
        ('@available(*)', None),
        ('@available(iOS15.,*)', {'iOS': (15,)}),
        ('@available(swift5.9)', {'swift': (5, 9)}),
    ]
    miss('版本限制', av, lambda r: m._tg_sw_avail({"attrs": [("x", "@x"), ("available", r)]})[0][1])
    # 是不是測試檔(內容、加上路徑)
    istest = [
        ('import XCTest\nfunc testA() {}', (True, True)),
        ('import XCTest\nfunc test () {}', (True, True)),
        ('import XCTest\nfunc testA(x: Int) {}', (False, False)),
        ('import XCTest\nmyfunc testA()', (False, False)),
        ('func testA() {}', (False, True)),
        ('func a() { XCTSkip() }', (False, True)),
        ('import XCTest\nfunc a() { XCTSkip() }', (True, True)),
        ('@Test func a() {}', (True, True)),
        ('@Testing.Suite struct A {}', (True, True)),
        ('@Testable', (False, False)),
        ('// @Test', (False, False)),
        ('class C: XCTestCase { func testA( ) {} }', (True, True)),
        ('@Suite struct A {}', (True, True)),
        ('@TestX func', (False, False)),
        ('import XCTest\nfunc\ntestA()', (True, True)),
    ]
    miss('是不是測試檔(內容、加上路徑)', istest, lambda t: (m._tg_sw_is_test_text(t), m._tg_sw_is_test_text(t, "Tests/FooTests.swift")))
    # 兩版的測試對起來
    al = [
        ((('class S: XCTestCase', 'func testAdd(){}'), ('struct S', '@Test func add(){}')), ({'S.add()': ('add', 'S.testAdd()')}, ['S.add()'])),
        ((('class S: XCTestCase', 'func test(){}'), ('struct S', '@Test func test(){}')), ({'S.test()': ('test', 'S.test()')}, ['S.test()'])),
        ((('class S: XCTestCase', 'func test(){}'), ('struct S', '@Test func Test_(){}')), ({'S.Test_()': ('Test_', 'S.test()')}, ['S.Test_()'])),
        ((('class S: XCTestCase', 'func test_add_one(){}'), ('struct S', '@Test func addOne(){}')), ({'S.addOne()': ('addOne', 'S.test_add_one()')}, ['S.addOne()'])),
        ((('class S: XCTestCase', 'func testAdd(){}\nfunc test_add(){}'), ('struct S', '@Test func add(){}')), ({'S.testAdd()': ('testAdd', 'S.testAdd()'), 'S.test_add()': ('test_add', 'S.test_add()')}, ['S.add()'])),
        ((('class T: XCTestCase', 'func testAdd(){}'), ('struct S', '@Test func add(){}')), ({'T.testAdd()': ('testAdd', 'T.testAdd()')}, ['S.add()'])),
        ((('struct S', '@Test func a(x: Int){}'), ('struct S', '@Test func a(x: Int){}\n@Test func a(x: String){}')), ({'S.a(x: Int)': ('a', 'S.a(x: Int)')}, ['S.a(x: Int)', 'S.a(x: String)'])),
        ((('struct S', '@Test func a(x: Int){}\n@Test func a(x: Int){}'), ('struct S', '@Test func a(x: Int){}')), ({'S.a(x: Int)': ('a', 'S.a(x: Int)'), 'S.a(x: Int)#2': ('a', 'S.a(x: Int)')}, ['S.a(x: Int)'])),
        ((('struct S', '@Test func add(){}'), ('class S: XCTestCase', 'func testAdd(){}')), ({'S.testAdd()': ('testAdd', 'S.add()')}, ['S.testAdd()'])),
        ((('struct S', '@Test func old(){}'), ('struct S', '@Test func Old(){}')), ({'S.old()': ('old', 'S.old()')}, ['S.Old()'])),
        ((('class S: XCTestCase', 'func testtest(){}'), ('struct S', '@Test func test(){}')), ({'S.test()': ('test', 'S.testtest()')}, ['S.test()'])),
        ((('class S: XCTestCase', 'func testA(){}'), ('struct S', '@Test func b(){}')), ({'S.testA()': ('testA', 'S.testA()')}, ['S.b()'])),
    ]
    miss('兩版的測試對起來', al, ali)
    # 跳過算在誰頭上、哪一行
    hits = [
        ('import XCTest\nclass C: XCTestCase {\n override func setUp() { XCTSkipIf(a, "x") }\n func testA() { XCTSkipUnless (b) ; XCTSkip("y") ; Test . cancel() }\n func testB() { }; let z = XCTSkipIf()\n func testC() { withKnownIssue { } ; XCTExpectFailure("z") ; x.XCTSkip() ; `XCTSkip`() }\n}\n@Suite(.disabled())\nstruct S { @Test(.disabled("r")) func q() { if a {\n return }\n #expect(b) } }', [('檔:p.swift', '.disabled()', [9]), ('檔:p.swift', 'XCTSkipIf(a)', [3]), ('testA', 'XCTSkipUnless(b)', [4]), ('testA', 'XCTSkip()', [4]), ('testA', 'Test.cancel()', [4]), ('檔:p.swift', 'XCTSkipIf()', [5]), ('testC', 'withKnownIssue()', [6]), ('testC', 'XCTExpectFailure()', [6]), ('q', '.disabled()', [9]), ('q', 'return ifa', [10])]),
    ]
    miss('跳過算在誰頭上、哪一行', hits, lambda s: [(o, t.removeprefix("跳過:"), [ln for _p, ln in at]) for (_r, o, t), at in m._tg_sw_test_hits(m._tg_sw_parse(s), "p.swift").items()])
    # 參數化的值少了
    gone = [
        (('[1,2,3,4,5,6,7]', '[1]'), [(5, 'k|2|3|4|5|6|7', ['不見的參數 2、3、4、5、6,共 6 個'])]),
        (('[1,1]', '[1]'), [(5, 'k|1', ['不見的參數 1,共 1 個'])]),
        (('0..<3', '0..<9'), []),
        (('[1,2],[2]', '[1],[2]'), [(5, 'k|2', ['不見的參數 2,共 1 個'])]),
        (('[.a]', 'E.allCases'), []),
        (('[E.a]', 'E.allCases'), []),
        (('[E.a]', 'F.allCases'), [(5, 'k|E.a', ['不見的參數 E.a,共 1 個'])]),
        (('[a.b]', 'E.allCases'), [(5, 'k|a.b', ['不見的參數 a.b,共 1 個'])]),
        (('1...3', '1..<4'), []),
        (('1...3', '1..<3'), [(5, 'k|1...3', ['不見的參數 1...3,共 1 個'])]),
        (('[1,2]', '[2,1]'), []),
        (('[1,1,1],[1]', '[1],[1]'), [(5, 'k|1|1', ['不見的參數 1、1,共 2 個'])]),
        (('0..<3,0..<3', '0..<9,0..<2'), [(5, 'k|0..<3', ['不見的參數 0..<3,共 1 個'])]),
    ]
    miss('參數化的值少了', gone, gone_rows)


def t_tq_guard_sw_forms_rules():
    """[S8] 每條規則自己的判定逐一對照(不經整條流程)。守的錯:判定裡的一個條件被拿掉,整條流程剛好被別的規則蓋住而沒發現。"""
    m = _tqg_module()

    def fn(body, sig="@Test func a() async throws", wrap=("struct S {\n", "\n}")):
        f = next(iter(m._tg_sw_parse(f"import Testing\nimport XCTest\n\n{wrap[0]}{sig} {{\n{body}\n}}{wrap[1]}")["fns"].values()))
        f["prev"] = None
        return f

    def slf(b):
        f = fn(b)
        return f, False, m._tg_sw_statement_spans(f)

    def nrun(p):
        sig, old, only, wrap, owrap = p
        f = fn("XCTAssert(a)", sig, wrap)
        f.update(only_new=only, prev=fn("XCTAssert(a)", old, owrap or wrap) if old else None)
        return [r for r, _x in m._tg_sw_not_run(f, m._tg_sw_statement_spans(f))]

    def plan(p):
        got = m._tg_plan_cands("a.xctestplan" if p[0] else "", "a.xctestplan" if p[1] else "", "s", *p)
        return [(c["rule"].removeprefix("tq/"), c["line"], c["message"].rsplit("(測試目標" if "(測試目標" in c["message"] else "(", 1)[-1]) for c in got]

    def img(p):
        cands = m._tg_image_cands({p.rsplit("/", 1)[0]: [p + ":1"]})
        return m._tg_kind(p), m._tg_sw_snapshot(p), [(c["rule"], c["line"], c["message"][-22:]) for c in cands]

    def miss(label, rows, call):
        bad = [(i, "要", want, "得", got) for i, want in rows for got in [call(i)] if got != want]
        check(f"{label}({len(rows)} 種)", not bad, bad[:4])
    miss('期望值有沒有變', [
        (('#expect(a == "x y")', '#expect(a == "xy")'), True),
        (('#expect(a == b )', '#expect(a==b)'), False),
        (('check(a)', 'check(b)'), False),
        (('#expect(a)', 'check(a)'), False),
        (('check(a)', '#expect(a)'), False),
        (('#expect(a == 1)', '#expect(a == 2)'), True),
    ], lambda p: m._tg_sw_expected_changed(*p))
    miss('本體有沒有變(空白一律不算;字串裡的空白由預期值那條另外比)', [
        (('f("x y")', 'f("xy")'), None),
        (('f( a )', 'f(a)'), None),
        (('f("x")', 'f("y")'), 'body'),
    ], lambda p: m._tg_sw_changed(fn(p[0]), fn(p[1])))
    check("extension 變成 private:本體沒變也要重判", m._tg_sw_changed(*(fn("a", "func testA()", (w + "extension S {", "}")) for w in ("", "private "))) == "env")
    check("寫全名的 @Testing.Test 也讀參數", m._tg_sw_rows({"attrs": [("Testing.Test", "@Testing.Test(arguments:[1,2])")]}) == [(0, "1"), (0, "2")])
    miss('配對用的實際值', [
        ('#expect(try await a() == 1)', ('eq', 'a()')),
        ('#expect(await a() == 1)', ('eq', 'a()')),
        ('#expect(try a() == 1)', ('eq', 'a()')),
        ('#expect(a() == 1)', ('eq', 'a()')),
        ('check(a)', None),
    ], m._tg_sw_pair_key)
    miss('整句都是常值', [
        ('#expect(true)', True),
        ('#expect(1 == 1)', True),
        ('#expect(.a == .a)', False),
        ('#expect(throws: E.self) { }', False),
        ('#expect(throws: E.self) { 1 }', False),
        ('#expect(a)', False),
        ('check(1)', False),
        ('XCTAssertEqual("a", "a")', True),
        ('XCTAssertNil(nil)', True),
        ('XCTAssertEqual(E.a, E.a)', False),
    ], m._tg_sw_const_stmt)
    miss('跟自己比', [
        ('#expect(a == a)', ['#expect(a == a)']),
        ('#expect(a < a)', []),
        ('#expect(a != a)', []),
        ('#expect(true)', ['#expect(true)']),
        ('#expect(1)', []),
        ('XCTAssertNil(nil)', []),
        ('#expect(true)\nXCTFail()', []),
        ('#expect(a || true)', ['#expect(a || true)']),
        ('XCTAssertFalse(a && false)', ['XCTAssertFalse(a && false)']),
        ('#expect(f() == f())', []),
        ('#expect(.a == .a)', []),
        ('#expect(a.b === a.b)', []),
        ('#expect(a === a)', ['#expect(a === a)']),
        ('#expect(false)', []),
        ('XCTAssertFalse(false)', ['XCTAssertFalse(false)']),
        ('XCTAssertTrue(a, file: a)', []),
        ('XCTAssertEqual(a)', []),
        ('XCTAssertEqual(a, a, accuracy: 1)', []),
    ], lambda b: [t for t, _a in m._tg_sw_self_compare(*slf(b))])
    miss('只驗存在', [
        ('#expect(a != nil)', True),
        ('#expect(!a.isEmpty)', True),
        ('#expect(a.isEmpty)', False),
        ('#expect(a == nil)', False),
        ('#expect(a.isEmpty != false)', False),
        ('#expect(a.isEmpty == b)', False),
        ('XCTAssertNotNil(a)\n#expect(b)', False),
        ('b()', False),
        ('#expect(a != nil)\nwait(for: x)', False),
        ('#expect(a == "!nil")', False),
    ], lambda b: m._tg_sw_presence_only(fn(b), m._tg_sw_statement_spans(fn(b))))
    miss('例外被接住', [
        ('do { try a() } catch { #expect(b) }', True),
        ('do { try a() } catch { XCTFail() }', False),
        ('do { try a() } catch { XCTSkip() }\n#expect(b)', False),
        ('do { try a(); #expect(b) } catch { }', True),
        ('do { try a(); #expect(b) } catch { throw XCTSkip("x") }', False),
        ('do { try a(); #expect(b) } catch { try XCTSkipIf(true) }', False),
        ('do { try a() } catch { }\n#expect(b)', False),
        ('do { try a() } catch { }\nwait(timeout: 1)', False),
        ('do { try a() } catch { }', True),
        ('do { a() } catch { #expect(b) }', False),
        ('if x { try a() }\n#expect(b)', False),
        ('do { try a() }\n#expect(b)', False),
        ('do { try a(); x.verify() } catch { }', True),
        ('do { try a(); x.shouldBe(1) } catch { }', True),
        ('do { try a(); x.assert { } } catch { }', True),
        ('do { try a(); x.expectOk() } catch { }', True),
        ('do { try a(); #expect(b) } catch E.x { }', False),
        ('do { try a(); #expect(b) } catch let e { }', True),
        ('do { try a(); #expect(b) } catch let e as E { }', False),
        ('do { try a(); e.fulfill() } catch { }\nwait(for: [e])', False),
        ('wait(timeout: 1)\ndo { try a() } catch { #expect(b) }', True),
        ('do { try a(); #expect(b) } catch E.x { XCTFail() } catch { }', True),
    ], lambda b: m._tg_sw_catch_no_fail(fn(b)))
    miss('斷言全在 if 裡', [
        ('if a { #expect(b) }', True),
        ('if a { #expect(b) } else { #expect(c) }', False),
        ('if a { #expect(b) } else if c { #expect(c) }', True),
        ('if a { #expect(b) }\nif c { d() } else { e() }', True),
        ('if a { d() } else { #expect(b) }', True),
        ('if a { #expect(b) }\n#expect(c)', False),
        ('if a { if c { #expect(b) } }', True),
        ('x { #expect(b) }', False),
        ('if a { #expect(b) } else { XCTFail() }', False),
        ('if a { b() } else { c() }', False),
        ('if a { #expect(b) } else { #expect(c) }\nif d { #expect(e) }', False),
        ('if a { #expect(b) } else { if c { #expect(d) } }', False),
    ], lambda b: m._tg_sw_conditional(fn(b), m._tg_sw_statement_spans(fn(b))))
    miss('不會執行的原因(新寫法、舊寫法、只看新的、外層、舊外層)', [
        (('private func testA()', None, False, ('class S: XCTestCase {', '}'), None), ['private']),
        (('private func testA()', 'func testA()', False, ('class S: XCTestCase {', '}'), None), ['private']),
        (('private func testA()', 'private func testA()', False, ('class S: XCTestCase {', '}'), None), ['private']),
        (('private func testA()', 'private func testA()', True, ('class S: XCTestCase {', '}'), None), []),
        (('func testA()', None, False, ('class S<T>: XCTestCase {', '}'), None), []),
        (('func testA()', 'func testA()', False, ('class S<T>: XCTestCase {', '}'), ('class S: XCTestCase {', '}')), ['泛型類別']),
        (('func testA()', 'func testA()', False, ('class S<T>: XCTestCase {', '}'), None), []),
        (('func testA()', None, False, ('private extension S {', '}'), None), ['private extension']),
        (('func testA()', None, False, ('private class S: XCTestCase {', '}'), None), []),
        (('internal func testA()', None, False, ('fileprivate extension S {', '}'), None), []),
        (('func testA()', 'func testA()', False, ('class S: P {', '}'), ('class S: XCTestCase {', '}')), ['類別拿掉了 XCTestCase']),
        (('func testA()', 'func testA()', False, ('class S: BaseTests {', '}'), ('class S: XCTestCase {', '}')), []),
        (('func testA()', 'func testA()', False, ('class S: FooCase {', '}'), ('class S: XCTestCase {', '}')), []),
        (('func testA()', 'func testA()', False, ('class S: MyBase {', '}'), ('class S: XCTestCase {', '}')), []),
        (('func testA()', 'func testA()', False, ('class S: AsyncSpec {', '}'), ('class S: XCTestCase {', '}')), []),
        (('func testA()', 'func testA()', False, ('class S: P {', '}'), ('class S: Q {', '}')), []),
        (('func testA()', 'func testA()', False, ('#if X\nclass S: XCTestCase {', '}\n#endif'), ('class S: XCTestCase {', '}')), ['#if X']),
        (('func testA()', 'func testA()', False, ('#if X\nclass S: XCTestCase {', '}\n#endif'), None), []),
        (('func testA()', None, False, ('#if X\nclass S: XCTestCase {', '}\n#endif'), None), ['#if X']),
        (('func testA()', None, False, ('#if os(iOS)\nclass S: XCTestCase {', '}\n#endif'), None), []),
    ], nrun)
    miss('版本限制有沒有收緊', [
        (('', '@available(iOS 15, *)'), ['@available(iOS15,*)']),
        (('@available(iOS 15, *)', '@available(iOS 16, *)'), ['@available(iOS16,*)']),
        (('@available(iOS 16, *)', '@available(iOS 15, *)'), []),
        (('@available(iOS 15, *)', '@available(iOS 15, macOS 12, *)'), ['@available(iOS15,macOS12,*)']),
        (('@available(iOS, unavailable)', '@available(iOS, unavailable)'), []),
        (('', '@available(iOS, unavailable)'), ['@available(iOS,unavailable)']),
    ], lambda p: m._tg_sw_avail_raised(*(fn("#expect(a)", x + " @Test func a()") for x in p)))
    miss('測試計劃檔', [
        (('{"testTargets": [{"target": {"name": "T", "containerPath": "c"}}]}', '{"testTargets": [{"target": {"name": "T", "containerPath": "c"}, "skippedTests": ["A/t0()", "A/t1()", "A/t2()", "A/t3()", "A/t4()"]}]}'), [('skip-added', 0, ' T 新增略過:A/t0、A/t1、A/t2、A/t3、A/t4)')]),
        (('{"testTargets": [{"target": {"name": "T", "containerPath": "c"}}]}', '{"testTargets": [{"target": {"name": "T", "containerPath": "c"}, "skippedTests": ["A/t0()", "A/t1()", "A/t2()", "A/t3()", "A/t4()", "A/t5()"]}]}'), [('skip-added', 0, ' T 新增略過:A/t0、A/t1、A/t2、A/t3、A/t4 等 6 項)')]),
        (('{"testTargets": [{"target": {"name": "T", "containerPath": "c"}}]}', '{"testTargets": [{"target": {"name": "T", "containerPath": "c"}, "selectedTests": []}]}'), [('skip-added', 0, ' T 只跑清單:(空的))')]),
        (('{"testTargets": [{"target": {"name": "T", "containerPath": "c"}}]}', ''), [('skip-added', 0, '整份測試計劃檔被刪)')]),
        (('[1', '{"testTargets": [{"target": {"name": "T", "containerPath": "c"}}]}'), [('unparsable', 0, '這份測試計劃檔不是 JSON 物件)')]),
        (('{"testTargets": [{"target": {"name": "T", "containerPath": "c"}, "enabled": false}]}', '{"testTargets": [{"target": {"name": "T", "containerPath": "c"}, "enabled": false}]}'), []),
        (('{"testTargets": [{"target": {"name": "T", "containerPath": "c"}, "enabled": false}]}', '{"testTargets": [{"target": {"name": "T", "containerPath": "c"}, "enabled": false, "skippedTests": ["A"]}]}'), []),
        (('{"testTargets": [{"target": {"name": "T", "containerPath": "c"}}]}', '{"testTargets": [{"target": {"name": "T", "containerPath": "c"}, "enabled": false}]}'), [('skip-added', 0, ' T 目標停用)')]),
        (('{"testTargets": [{"target": {"name": "T", "containerPath": "c"}}]}', '{"testTargets": [{"target": {"name": "T", "containerPath": "c"}, "selectedTests": ["A", "B/c()"]}]}'), [('skip-added', 0, ' T 只跑清單:A、B/c)')]),
        (('', '{"testTargets": [{"target": {"name": "T", "containerPath": "c"}, "enabled": false}]}'), []),
        (('{"testTargets": [{"target": {"name": "T", "containerPath": "c"}}]}', '{"testTargets": 1}'), [('unparsable', 0, '這份測試計劃檔不是 JSON 物件)')]),
        (('{"testTargets": [{"target": {"name": "T", "containerPath": "c"}, "skippedTests": ["A/b()"]}, {"target": {"name": "T", "containerPath": "c"}, "skippedTests": ["A/b()"]}]}', '{"testTargets": [{"target": {"name": "T", "containerPath": "c"}, "skippedTests": ["A"]}, {"target": {"name": "T", "containerPath": "c"}, "enabled": false, "skippedTests": ["A"]}]}'), [('skip-added', 0, ' T 新增略過:A)')]),
    ], plan)
    miss('快照基準檔', [
        ('a/__Snapshots__/T/x.png', ('image', True, [('tq/snapshot-changed', 0, '被刪,或快照比對的門檻被放寬(1 個基準檔)')])),
        ('a/__Snapshots__/T/x.txt', ('image', True, [('tq/snapshot-changed', 0, '被刪,或快照比對的門檻被放寬(1 個基準檔)')])),
        ('FooTests/ReferenceImages/x.png', ('image', True, [('tq/snapshot-changed', 0, '被刪,或快照比對的門檻被放寬(1 個基準檔)')])),
        ('FooTests/ReferenceImages_64/x.png', ('image', True, [('tq/snapshot-changed', 0, '被刪,或快照比對的門檻被放寬(1 個基準檔)')])),
        ('App/ReferenceImages/x.png', (None, False, [('tq/snapshot-changed', 0, '被刪,或快照比對的門檻被放寬(1 個基準檔)')])),
        ('FooTests/ReferenceImages/x.txt', (None, False, [('tq/snapshot-changed', 0, '被刪,或快照比對的門檻被放寬(1 個基準檔)')])),
        ('a/src/x.png', (None, False, [('tq/snapshot-changed', 0, '截圖基準圖或比對門檻有變(1 張基準圖)')])),
        ('app/src/test/snapshots/x.png', ('image', False, [('tq/snapshot-changed', 0, '截圖基準圖或比對門檻有變(1 張基準圖)')])),
        ('a/__Snapshots__/x.swift', ('image', True, [('tq/snapshot-changed', 0, '被刪,或快照比對的門檻被放寬(1 個基準檔)')])),
        ('ReferenceImages_/x.png', (None, False, [('tq/snapshot-changed', 0, '截圖基準圖或比對門檻有變(1 張基準圖)')])),
    ], img)


def t_tq_guard_sw_compared():
    """[S9] 「比過哪些檔」只收真的比過的:刪掉的照舊名收、怪檔名與讀不出的不收;讀不到或逾時整批不收並寫原因。守的錯:沒比過的測試檔被說成比過。"""
    import time
    m = _tqg_module()
    t = _tqs_st("", "    @Test func a() { #expect(b) }")
    odd = "Tests/A\nB.swift"
    root, b, commit = _tqg_repo({"Tests/Del.swift": t, "Tests/Mod.swift": t, odd: t})
    h = commit({"Tests/Del.swift": None, "Tests/Mod.swift": t + "\n", odd: t + "\n"})
    real_read, real_ch = m._tg_read, m._tg_changes
    order = []

    def run(read=None, changes=None, left=30):
        memo = {}
        m._tg_read, m._tg_changes = read or real_read, changes or real_ch
        try:
            return m._tg_text_compared(str(root), f"{b}..{h}", time.monotonic() + left, memo), memo.get("text_compared_err")
        finally:
            m._tg_read, m._tg_changes = real_read, real_ch

    def bad_read(r, x, y, items, deadline=None, **k):
        return {q: "UNREADABLE" if q == ("head", "Tests/Mod.swift") else v for q, v in real_read(r, x, y, items, deadline, **k).items()}

    def slow_read(r, x, y, items, deadline=None, **k):
        got = real_read(r, x, y, items, deadline, **k)
        time.sleep(max(0, deadline - time.monotonic()) + 0.05)
        return got

    def seen_read(r, x, y, items, deadline=None, **k):
        order.append([n or o for o, n in items])
        return real_read(r, x, y, items, deadline, **k)
    check("刪掉的照舊名收、怪檔名不收", run() == ({"Tests/Del.swift", "Tests/Mod.swift"}, None), run())
    check("讀不出內容的不收", run(bad_read) == ({"Tests/Del.swift"}, None), run(bad_read))
    check("讀不到:整批不收、寫原因", run(lambda *a, **k: None) == (None, "git 讀不到"), run(lambda *a, **k: None))
    check("判到一半逾時:整批不收、寫原因", run(slow_read, left=3) == (None, "逾時"))
    rows = [("M", p, p, "s", ok) for p, ok in (("App/Z.swift", True), ("Tests/Mod.swift", True), ("Tests/Link.swift", False))]
    run(seen_read, lambda *a, **k: rows)
    check("像測試的先讀;不是一般檔案的不讀", order == [["Tests/Mod.swift", "App/Z.swift"]], order)
