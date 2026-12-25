# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_084_tq_guard:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── C# 測試比對(Projects/CSharp測試比對第二版_計劃):C# 測試檔也比兩版 ──
# 預期值照計劃〈預期值表〉逐列;每支測試在同一個臨時 repo 連續提交多組新舊版本(每組一個起點、一個終點)。
_TQG_CS = "tests/Calc.Tests/CalcTests.cs"
_TQG_CS_BASE = "    [Fact] public void Base() { Assert.Equal(1, F()); }"


def _tqg_cs(*bodies, using="using Xunit;", cls="public class CalcTests"):
    return f"{using}\nnamespace Calc.Tests;\n{cls}\n{{\n" + "\n".join(bodies) + "\n}\n"


def _tqg_cs_run(cases, path=_TQG_CS):
    """[(標籤, 舊檔內容或 None, 新檔內容, 規則, 要不要列)…] → 每組在同一個 repo 先提交舊版、再提交新版,判那條規則有沒有列在這支檔。"""
    root, _first, commit = _tqg_repo({"README.md": "x\n"})
    for label, old, new, rule, want in cases:
        b = commit({path: old})
        h = commit({path: new})
        rules = _tqg_rules(root, b, h)
        check(label, ((rule, path) in rules) is want, rules)


def _tqg_cs_new(label, body, rule, want, using="using Xunit;", cls="public class CalcTests"):
    """新寫一支測試(檔裡原本有一支 Base)。"""
    return (label, _tqg_cs(_TQG_CS_BASE, using=using, cls=cls), _tqg_cs(_TQG_CS_BASE, body, using=using, cls=cls), rule, want)


def _tqg_cs_chg(label, old, new, rule, want, using="using Xunit;", cls="public class CalcTests"):
    """既有測試 old 改成 new。"""
    return (label, _tqg_cs(_TQG_CS_BASE, old, using=using, cls=cls), _tqg_cs(_TQG_CS_BASE, new, using=using, cls=cls), rule, want)


def t_tq_guard_cs2_detect():
    """[S1] 只有剝掉註解與字串後有測試屬性的 .cs 才當 C# 測試檔比;正式碼、註解掉的、字串裡的、自訂屬性名(SlowTest、IntegrationTest)
    不比;副檔名大寫照比。守的錯:.cs 全部當測試比(正式碼誤報)、屬性名比對沒錨在開頭、副檔名大小寫漏掉。"""
    root, _f, commit = _tqg_repo({"README.md": "x\n"})
    noas = "    [Fact] public void A() { var r = F(); }"
    for label, path, body, want in (
            ("S1 新增有 [Fact] 的測試檔 → 照比(沒斷言要列)", _TQG_CS, _tqg_cs(noas), True),
            ("S1 副檔名 .CS 照比", "tests/Calc.Tests/Upper.CS", _tqg_cs(noas), True),
            ("S1 沒有測試屬性的正式碼不比", "src/Calc/Calc.cs", "namespace Calc;\npublic class Calc {\n    public int Add(int a) => a;\n    public void A() { var r = 1; }\n}\n", False),
            ("S1 註解掉的 // [Fact] 不當測試檔", "tests/Calc.Tests/Cmt.cs", _tqg_cs("    // [Fact]\n    public void A() { var r = F(); }"), False),
            ("S1 字串裡的 [Fact] 不當測試檔", "tests/Calc.Tests/Str.cs", _tqg_cs('    public void A() { var s = "[Fact] x"; var r = F(); }'), False),
            ("S1 自訂屬性 [IntegrationTest]、[SlowTest] 不當測試檔", "tests/Calc.Tests/Custom.cs",
             _tqg_cs("    [IntegrationTest] public void A() { }", "    [SlowTest] public void B() { }"), False)):
        h = commit({path: body})
        rules = _tqg_rules(root, _f, h)
        check(label, any(f == path for _r, f in rules) is want, rules)
    m = _tqg_module()
    for txt, want in (("[Fact]", True), ("[Xunit.Fact]", True), ("[global::Xunit.FactAttribute]", True), ("[SlowTest]", False),
                      ("[IntegrationTest]", False), ("[MyTestCase]", False), ("[TestCase(1)]", True), ("[TestMethod]", True)):
        check(f"S1 屬性 {txt} 是不是測試屬性", m._tg_cs_is_test_text(f"class C {{ {txt} public void A() {{}} }}") is want, txt)


def t_tq_guard_cs2_split():
    """[S2] C# 掃描器照〈用詞〉切方法、函式鍵各一個;只改類別名、本體沒動的不報刪除。守的錯:巢狀類別路徑錯、多載撞鍵、
    record 主要建構式或 where T : class 被當類別、沒有存取修飾字或 #region 之後的方法認不到、疊 [TestCase] 切成多支。"""
    m = _tqg_module()

    def keys(txt):
        fns, ok = m._tg_cs_functions(txt)
        return sorted(fns), ok
    for label, txt, want in (
            ("S2 檔案範圍命名空間+巢狀類別", "namespace N;\nclass Outer { class Inner { [Fact] public void A() {} } }\n", ["N.Outer.Inner.A()"]),
            ("S2 多載各一個鍵", "class C {\n [Theory] public void A(int x) {}\n [Fact] public void A() {}\n}\n", ["C.A()", "C.A(int)"]),
            ("S2 record 主要建構式、where T : class", "record R(int X) { [Fact] public void A() {} }\nclass G<T> where T : class { [Fact] public void B() {} }\n",
             ["G.B()", "R.A()"]),
            ("S2 沒有存取修飾字", "class C {\n [Test] void Priv() {}\n}\n", ["C.Priv()"]),
            ("S2 #region 之後、回傳 Task?", "class C {\n#region A\n#endregion\n [Fact] public async Task? B() {}\n}\n", ["C.B()"]),
            ("S2 疊三個 [TestCase] 只一支", "class C {\n [TestCase(1)]\n [TestCase(2)]\n [TestCase(3)] public void A(int x) {}\n}\n", ["C.A(int)"]),
            ("S2 運算式本體與泛型方法", "class C {\n [Fact] public void A() => Assert.True(F());\n [Fact] public void B<T>() where T : new() { }\n}\n",
             ["C.A()", "C.B()"]),
            ("S2 #nullable 之後、partial 方法、回傳 System.Threading.Tasks.Task",
             "#nullable enable\nclass C {\n [Fact] public partial void A() {}\n [Fact] public async System.Threading.Tasks.Task B() {}\n}\n", ["C.A()", "C.B()"]),
            ("S2 #if/#elif/#else 三份各一個鍵", "class C {\n#if A\n [Fact] public void X() {}\n#elif B\n [Fact] public void X() {}\n#else\n [Fact] public void X() {}\n#endif\n}\n",
             ["C.X()", "C.X()#2", "C.X()#3"]),
            ("S2 namespace 大括號寫法", "namespace N {\n class C { [Fact] public void A() {} }\n}\n", ["N.C.A()"])):
        got, ok = keys(txt)
        check(label, ok and got == sorted(want), (got, ok))
    _tqg_cs_run([
        ("S2 類別名 CalcTests 改 BarTests、本體沒動 → 不列刪除", _tqg_cs(_TQG_CS_BASE), _tqg_cs(_TQG_CS_BASE, cls="public class BarTests"),
         "tq/test-removed", False)])


def t_tq_guard_cs2_removed():
    """[S3] 既有 C# 測試被刪要列 tq/test-removed;搬到同次改動的另一支 C# 檔不列。守的錯:C# 測試檔沒進 _tg_test_rules 的清單、
    改名配對跨語言或不認 C#。"""
    two = _tqg_cs(_TQG_CS_BASE, "    [Fact] public void Other() { Assert.Equal(2, G()); }")
    _tqg_cs_run([("S3 兩支刪成一支 → 列", two, _tqg_cs(_TQG_CS_BASE), "tq/test-removed", True)])
    root, b, commit = _tqg_repo({_TQG_CS: two})
    O = "tests/Calc.Tests/OtherTests.cs"
    h = commit({_TQG_CS: _tqg_cs(_TQG_CS_BASE),
                O: _tqg_cs("    [Fact] public void Other() { Assert.Equal(2, G()); }", cls="public class OtherTests")})
    check("S3 搬到另一支 C# 檔 → 不列", ("tq/test-removed", _TQG_CS) not in _tqg_rules(root, b, h), _tqg_rules(root, b, h))


def t_tq_guard_cs2_skip_attr():
    """[S4] 加跳過屬性或跳過引數要列 tq/skip-added,只改理由不列;類別加 [Ignore] 也列。守的錯:Skip= 這類具名引數認不到、
    身分帶理由(改理由誤報)、類別層級的屬性沒算。"""
    a = "    [Fact] public void A() { Assert.Equal(1, F()); }"
    _tqg_cs_run([
        _tqg_cs_chg("S4 [Fact] 改 [Fact(Skip = \"flaky\")] → 列", a, a.replace("[Fact]", '[Fact(Skip = "flaky")]'), "tq/skip-added", True),
        _tqg_cs_chg("S4 只改跳過理由 → 不列", a.replace("[Fact]", '[Fact(Skip = "a")]'), a.replace("[Fact]", '[Fact(Skip = "b")]'),
                    "tq/skip-added", False),
        _tqg_cs_chg("S4 加 [Ignore] → 列", a, "    [Ignore]\n" + a, "tq/skip-added", True),
        _tqg_cs_chg("S4 加 [Explicit] → 列", a, "    [Explicit]\n" + a, "tq/skip-added", True),
        _tqg_cs_chg("S4 [TestCase(1)] 改 [TestCase(1, Ignore = \"x\")] → 列", "    [TestCase(1)] public void T(int x) { Assert.Equal(1, x); }",
                    '    [TestCase(1, Ignore = "x")] public void T(int x) { Assert.Equal(1, x); }', "tq/skip-added", True),
        _tqg_cs_chg("S4 [DataRow(1)] 加 IgnoreMessage → 列", "    [DataTestMethod][DataRow(1)] public void T(int x) { Assert.AreEqual(1, x); }",
                    '    [DataTestMethod][DataRow(1, IgnoreMessage = "x")] public void T(int x) { Assert.AreEqual(1, x); }', "tq/skip-added", True),
        ("S4 類別上新加 [Ignore(\"x\")] → 列", _tqg_cs(_TQG_CS_BASE, a), _tqg_cs(_TQG_CS_BASE, a, cls='[Ignore("x")]\npublic class CalcTests'),
         "tq/skip-added", True)])


def t_tq_guard_cs2_skip_call():
    """[S5] 本體新加跳過呼叫要列 tq/skip-added;Assert.Pass 只在後面還有斷言時算。守的錯:跳過呼叫沒認、Pass 一律算或一律不算。"""
    cases = [_tqg_cs_chg(f"S5 加 {c} → 列", "    [Test] public void A() { Assert.That(F(), Is.EqualTo(1)); }",
                         "    [Test] public void A() { " + c + " Assert.That(F(), Is.EqualTo(1)); }", "tq/skip-added", True)
             for c in ('Assert.Ignore("x");', "Assert.Inconclusive();", 'Assert.Skip("x");', "Skip.If(true);", "Assume.That(false);")]
    cases += [_tqg_cs_new("S5 新測試 Pass 後面還有斷言 → 列", "    [Test] public void N() { Assert.Pass(); Assert.AreEqual(1, Run()); }", "tq/skip-added", True),
              _tqg_cs_new("S5 新測試 Pass 排在斷言後 → 不列", "    [Test] public void N() { Assert.AreEqual(1, Run()); Assert.Pass(); }", "tq/skip-added", False)]
    _tqg_cs_run(cases)


def t_tq_guard_cs2_early_return():
    """[S25] 排在斷言之前新加的 return; 算跳過;lambda 或區域函式裡的 return、排在最後一句斷言之後的不算。
    守的錯:return 一律算(lambda 誤報)、控制區塊裡的 return 認不到。"""
    a = "    [Fact] public void A() { Assert.Equal(1, F()); }"
    _tqg_cs_run([
        _tqg_cs_chg("S25 加 if (!Env.Ready) return; 在斷言前 → 列", a, "    [Fact] public void A() { if (!Env.Ready) return; Assert.Equal(1, F()); }",
                    "tq/skip-added", True),
        _tqg_cs_chg("S25 加 if (!ready) { return; } 在斷言前 → 列", a, "    [Fact] public void A() { if (!ready) { return; } Assert.Equal(1, F()); }",
                    "tq/skip-added", True),
        _tqg_cs_chg("S25 return 排在最後一句斷言之後 → 不列", a, "    [Fact] public void A() { Assert.Equal(1, F()); if (x) return; }",
                    "tq/skip-added", False),
        _tqg_cs_new("S25 lambda 裡的 return → 不列",
                    "    [Fact] public void N() { Action<E> h = e => { if (e == null) return; Assert.Equal(1, e.Id); }; Assert.True(Run(h)); }",
                    "tq/skip-added", False),
        _tqg_cs_new("S25 區域函式裡的 return → 不列",
                    "    [Fact] public void N() { int Go(int v) { if (v < 0) { return 0; } return v; } Assert.Equal(1, Go(1)); }",
                    "tq/skip-added", False)])


def t_tq_guard_cs2_expected():
    """[S6] 期望值被改要列 tq/expected-changed;只改訊息、改實際值、Assert.True(a) 改 Assert.True(b)、刪一句加一句不同實際值的不列。
    守的錯:期望值位置錯、約束名被抹掉、泛型原文丟失、.And 之後截斷、方向互換沒認、二引數多載的訊息當期望值。"""
    def t(old, new):
        return (f"    [Fact] public void A() {{ {old} }}", f"    [Fact] public void A() {{ {new} }}")
    rows = [("Assert.Equal(5, Calc());", "Assert.Equal(6, Calc());", True),
            ('Assert.AreEqual(5, Calc(), "a");', 'Assert.AreEqual(5, Calc(), "b");', False),
            ("Assert.That(Calc(), Is.EqualTo(5));", "Assert.That(Calc(), Is.EqualTo(6));", True),
            ("Assert.That(x, Is.GreaterThan(5));", "Assert.That(x, Is.LessThan(5));", True),
            ("Assert.That(ok, Is.True);", "Assert.That(ok, Is.False);", True),
            ("Calc().Should().Be(5);", "Calc().Should().Be(6);", True),
            ("Assert.True(ok);", "Assert.False(ok);", True),
            ("Assert.Equal(5, x);", "Assert.NotEqual(5, x);", True),
            ("Assert.Equal(1.0, x, 2);", "Assert.Equal(1.0, x, 1);", True),
            ("Assert.Throws<ArgumentNullException>(() => F());", "Assert.ThrowsAny<Exception>(() => F());", True),
            ("Assert.True(user.IsActive);", "Assert.True(order.IsPaid);", False),
            ("Assert.Throws<ArgumentNullException>(() => F());", "Assert.Throws<Exception>(() => F());", True),
            ("x.Should().NotBeNull().And.Be(5);", "x.Should().NotBeNull().And.Be(6);", True),
            ('Assert.That(ok, "a");', 'Assert.That(ok, "b");', False),
            ("Assert.Equal(1, repo.Count());", "Assert.Equal(5, svc.Total());", False),
            ("Assert.Equal(5, Calc());", "Assert.Equal(5, Calc2());", False)]
    _tqg_cs_run([_tqg_cs_chg(f"S6 {o} → {n} {'列' if w else '不列'}", *t(o, n), "tq/expected-changed", w) for o, n, w in rows])


def t_tq_guard_cs2_weakened():
    """[S7] 斷言條數、相等比對條數變少或實際值換成常值要列 tq/assert-weakened;包進 Assert.Multiple 不列。
    守的錯:外框算一條、Assert.Collection 的 lambda 沒往裡數、嚴格換有值(條數不變)抓不到、常值主詞沒認。"""
    def t(old, new):
        return (f"    [Fact] public void A() {{ {old} }}", f"    [Fact] public void A() {{ {new} }}")
    rows = [("Assert.Equal(1, F()); Assert.Equal(2, G());", "Assert.Equal(1, F());", True),
            ("Assert.Equal(5, Calc());", "Assert.Equal(5, 5);", True),
            ('sut.Name.Should().Be("x");', '"x".Should().Be("x");', True),
            ("Assert.Equal(5, Calc());", "Assert.NotNull(Calc());", True),
            ("r.Should().Be(5);", "r.Should().NotBeNull();", True),
            ("Assert.Collection(l, i => Assert.Equal(1, i), i => Assert.Equal(2, i));", "Assert.Collection(l, i => Assert.Equal(1, i));", True),
            ("Assert.Equal(1, a); Assert.Equal(2, b); Assert.Equal(3, c);",
             "Assert.Multiple(() => { Assert.Equal(1, a); Assert.Equal(2, b); Assert.Equal(3, c); });", False)]
    _tqg_cs_run([_tqg_cs_chg(f"S7 {o} → {n} {'列' if w else '不列'}", *t(o, n), "tq/assert-weakened", w) for o, n, w in rows])


def t_tq_guard_cs2_presence_only():
    """[S24] 新寫的 C# 測試只有有值斷言 → 提醒通道列 tq/presence-only(不算候選、不擋推送);有相等比對、鏈上有 Be、有 Verify 的不列。
    守的錯:有值斷言名單漏、鏈上強斷言沒看、C# 的這條混進擋推送的候選。"""
    m = _tqg_module()
    root, _f, commit = _tqg_repo({"README.md": "x\n"})
    for body, want in (("var r = sut.Run(); Assert.NotNull(r);", True), ("var r = sut.Run(); r.Should().NotBeNull();", True),
                       ("var r = sut.Run(); Assert.That(r, Is.Not.Null);", True), ("Assert.NotNull(r); Assert.Equal(1, r.Id);", False),
                       ("r.Should().NotBeNull().And.Be(5);", False), ("Assert.NotNull(r); mock.Verify(m => m.Save());", False)):
        b = commit({_TQG_CS: _tqg_cs(_TQG_CS_BASE)})
        h = commit({_TQG_CS: _tqg_cs(_TQG_CS_BASE, f"    [Fact] public void N() {{ {body} }}")})
        cands, hints = m._tg_split_hints(_tqg_cands(root, b, h))
        check(f"S24 {body} → 提醒{'要' if want else '不'}列", any(c["rule"] == "tq/presence-only" for c in hints) is want, hints)
        check(f"S24 {body} → 候選不含 presence-only", not any(c["rule"] == "tq/presence-only" for c in cands), cands)


def t_tq_guard_cs2_no_assertion():
    """[S8] 新寫或改過的 C# 測試沒有斷言要列 tq/no-assertion;互動驗證、快照、例外斷言、Shouldly 靜態、using static 引入的不列;
    前面是 . 的 Contains、ShouldRetry 這類領域方法不算斷言。守的錯:斷言字表漏一家、using static 的同名方法一律算。"""
    rows = [("var r = sut.Run();", True, "using Xunit;"), ("sut.Run(); Assert.Pass();", True, "using NUnit.Framework;"),
            ("mock.Verify(m => m.Save(), Times.Once());", False, "using Xunit;"), ("sub.Received(1).Save();", False, "using Xunit;"),
            ("await Verify(x);", False, "using Xunit;"), ("Assert.Throws<Exception>(() => Run());", False, "using Xunit;"),
            ("Should.Throw<Exception>(() => Run());", False, "using Xunit;"),
            ("Equal(1, Run());", False, "using Xunit;\nusing static Xunit.Assert;"),
            ("var ok = items.Contains(x);", True, "using Xunit;\nusing static Xunit.Assert;"),
            ("var go = policy.ShouldRetry(ex);", True, "using Xunit;")]
    cases = [_tqg_cs_new(f"S8 新測試只有 {b} → {'列' if w else '不列'}", f"    [Fact] public void N() {{ {b} }}", "tq/no-assertion", w, using=u)
             for b, w, u in rows]
    cases.append(_tqg_cs_new("S8 [ExpectedException] → 不列", "    [TestMethod, ExpectedException(typeof(X))] public void N() { sut.Run(); }",
                             "tq/no-assertion", False, using="using Microsoft.VisualStudio.TestTools.UnitTesting;",
                             cls="[TestClass]\npublic class CalcTests"))
    _tqg_cs_run(cases)


def t_tq_guard_cs2_dangling():
    """[S9] 新測試有 x.Should(); 獨立成句要列 tq/dangling-assert;接了判斷(含跨行)不列。"""
    _tqg_cs_run([_tqg_cs_new("S9 result.Should(); → 列", "    [Fact] public void N() { var result = F(); result.Should(); }", "tq/dangling-assert", True),
                 _tqg_cs_new("S9 跨行接 .Be(1) → 不列", "    [Fact] public void N() {\n        var result = F();\n        result.Should()\n            .Be(1);\n    }",
                             "tq/dangling-assert", False)])


def t_tq_guard_cs2_self_compare():
    """[S10] 新測試拿值跟自己比或條件只剩字面 true 要列 tq/self-compare;含呼叫括號、方法名含 Equals 的不列。"""
    rows = [("Assert.Equal(x, x);", "N", True), ("Assert.AreEqual(n, n);", "N", True), ("Assert.True(true);", "N", True),
            ("Assert.IsFalse(false);", "N", True), ("Assert.True(ok || true);", "N", True), ("x.Should().Be(x);", "N", True),
            ("Assert.Equal(a.GetHashCode(), a.GetHashCode());", "N", False), ("Assert.Equal(x, x);", "EqualsIsReflexive", False)]
    _tqg_cs_run([_tqg_cs_new(f"S10 {b} in {n} → {'列' if w else '不列'}", f"    [Fact] public void {n}() {{ var x = F(); {b} }}", "tq/self-compare", w)
                 for b, n, w in rows])


def t_tq_guard_cs2_mock_echo():
    """[S11] 新測試斷言的是替身自己設定的回傳值要列 tq/mock-echo;斷言被測物件的結果不列。"""
    _tqg_cs_run([
        _tqg_cs_new("S11 NSubstitute Returns 後斷言同一呼叫 → 列", "    [Fact] public void N() { calc.Add(1, 2).Returns(3); Assert.Equal(3, calc.Add(1, 2)); }",
                    "tq/mock-echo", True),
        _tqg_cs_new("S11 Moq Setup.Returns 後斷言 Object 呼叫 → 列",
                    "    [Fact] public void N() { mock.Setup(m => m.Get(1)).Returns(5); Assert.Equal(5, mock.Object.Get(1)); }", "tq/mock-echo", True),
        _tqg_cs_new("S11 斷言被測物件 → 不列", "    [Fact] public void N() { repo.Get(1).Returns(5); Assert.Equal(10, svc.Double(1)); }",
                    "tq/mock-echo", False)])


def t_tq_guard_cs2_not_run():
    """[S12] 不會被執行的 C# 測試要列 tq/not-run 並寫理由;xunit 的非 public、async void、只被目標框架符號包住、DiscoverInternals 不列;
    類別只加 [Trait] 的舊測試不產生候選。守的錯:框架判錯、#if 條件一律算、類別層變動讓整類舊測試重判。"""
    ms = "using Microsoft.VisualStudio.TestTools.UnitTesting;"
    nu = "using NUnit.Framework;"
    tc = "[TestClass]\npublic class CalcTests"
    mbase = "    [TestMethod] public void Base() { Assert.AreEqual(1, F()); }"

    def ms_new(label, body, want, cls=tc, using=ms):
        return (label, _tqg_cs(mbase, using=using, cls=cls), _tqg_cs(mbase, body, using=using, cls=cls), "tq/not-run", want)
    old_ms = _tqg_cs(mbase, "    [TestMethod] public void A() { Assert.AreEqual(2, G()); }", using=ms, cls=tc)
    cases = [
        ms_new("S12 MSTest 沒有 public → 列", "    [TestMethod] void A() { Assert.AreEqual(1, F()); }", True),
        ("S12 NUnit async void → 列", _tqg_cs("    [Test] public void Base() { Assert.AreEqual(1, F()); }", using=nu),
         _tqg_cs("    [Test] public void Base() { Assert.AreEqual(1, F()); }", "    [Test] public async void A() { Assert.AreEqual(1, await F()); }", using=nu),
         "tq/not-run", True),
        _tqg_cs_new("S12 xunit async void → 不列", "    [Fact] public async void A() { Assert.Equal(1, await F()); }", "tq/not-run", False),
        _tqg_cs_new("S12 xunit 非 public → 不列", "    [Fact] void A() { Assert.True(x); }", "tq/not-run", False),
        ("S12 MSTest 類別沒有 [TestClass] → 列", _tqg_cs(mbase, using=ms, cls="public class CalcTests"),
         _tqg_cs(mbase, "    [TestMethod] public void A() { Assert.AreEqual(1, F()); }", using=ms, cls="public class CalcTests"), "tq/not-run", True),
        ("S12 DiscoverInternals 下的 internal 類別 → 不列", _tqg_cs(mbase, using=ms + "\n[assembly: DiscoverInternals]", cls="[TestClass]\ninternal class CalcTests"),
         _tqg_cs(mbase, "    [TestMethod] public void A() { Assert.AreEqual(1, F()); }", using=ms + "\n[assembly: DiscoverInternals]",
                 cls="[TestClass]\ninternal class CalcTests"), "tq/not-run", False),
        ("S12 既有測試這次被 #if DEBUG 包住 → 列", old_ms,
         _tqg_cs(mbase, "#if DEBUG\n    [TestMethod] public void A() { Assert.AreEqual(2, G()); }\n#endif", using=ms, cls=tc), "tq/not-run", True),
        ("S12 既有測試這次被 #if NET8_0_OR_GREATER 包住 → 不列", old_ms,
         _tqg_cs(mbase, "#if NET8_0_OR_GREATER\n    [TestMethod] public void A() { Assert.AreEqual(2, G()); }\n#endif", using=ms, cls=tc),
         "tq/not-run", False),
        ("S12 MSTest async Task 只改 async void → 列", _tqg_cs(mbase, "    [TestMethod] public async Task A() { Assert.AreEqual(1, await F()); }", using=ms, cls=tc),
         _tqg_cs(mbase, "    [TestMethod] public async void A() { Assert.AreEqual(1, await F()); }", using=ms, cls=tc), "tq/not-run", True),
        ("S12 類別本來就沒有 [TestClass]、這次只加 [TestCategory] → 不重報舊理由", _tqg_cs(mbase, using=ms, cls="public class CalcTests"),
         _tqg_cs(mbase, using=ms, cls='[TestCategory("x")]\npublic class CalcTests'), "tq/not-run", False)]
    _tqg_cs_run(cases)
    olds = "\n".join(f"    [Fact] public void T{i}() {{ {'Helper();' if i % 5 == 0 else 'Assert.Equal(1, F());'} }}" for i in range(50))
    root, b, commit = _tqg_repo({_TQG_CS: _tqg_cs(olds)})
    h = commit({_TQG_CS: _tqg_cs(olds, cls='[Trait("C", "X")]\npublic class CalcTests')})
    check("S12 50 支舊測試的類別只加 [Trait] → 不列任何候選", _tqg_rules(root, b, h) == [], _tqg_rules(root, b, h))


def t_tq_guard_cs2_catch():
    """[S13] 例外被接住、測試照樣綠的三種寫法要列 tq/catch-no-fail;Assert.Throws、重丟、try 尾端 throw、先存例外事後斷言的不列。"""
    rows = [("try { sut.Run(); } catch (InvalidOperationException) { Assert.True(true); }", True),
            ("try { Assert.Equal(1, Run()); } catch (Exception) { }", True),
            ("try { sut.Run(); } catch (Exception e) { Console.WriteLine(e); }", True),
            ("try { Assert.Equal(1, Run()); } catch (Exception) { throw; }", False),
            ("Exception c = null; try { sut.Run(); } catch (Exception ex) { c = ex; } Assert.NotNull(c);", False),
            ('try { Run(); throw new XunitException("no throw"); } catch (InvalidOperationException) { }', False),
            ("Assert.Throws<InvalidOperationException>(() => sut.Run());", False)]
    _tqg_cs_run([_tqg_cs_new(f"S13 {b} → {'列' if w else '不列'}", f"    [Fact] public void N() {{ {b} }}", "tq/catch-no-fail", w) for b, w in rows])


def t_tq_guard_cs2_conditional():
    """[S14] 新測試的斷言全在 if 裡、區塊外沒有斷言要列 tq/conditional-assert;區塊外有斷言、if/else 兩邊都有、明確失敗、
    只被 #if (NET8_0) 包住的不列(前置處理指令不是 if 敘述)。"""
    rows = [("var r = sut.Find(1); if (r != null) { Assert.Equal(\"a\", r.Name); }", True),
            ("var r = sut.Find(1); Assert.NotNull(r); if (r != null) { Assert.Equal(\"a\", r.Name); }", False),
            ("var r = sut.Find(1); if (r != null) { Assert.Equal(1, r.Id); } else { Assert.Equal(0, F()); }", False),
            ("var r = sut.Find(1); if (r == null) Assert.Fail(\"x\"); if (r != null) { Assert.Equal(1, r.Id); }", False),
            ("var x = F();\n#if (NET8_0)\n        Assert.Equal(1, x);\n#endif\n", False)]
    _tqg_cs_run([_tqg_cs_new(f"S14 {b[:40]} → {'列' if w else '不列'}", f"    [Fact] public void N() {{\n        {b}\n    }}", "tq/conditional-assert", w)
                 for b, w in rows])


def t_tq_guard_cs2_data_row():
    """[S15] 參數化測試少了資料列或某列內容被改要一支方法列一筆 tq/data-row-removed;只加列、只重排、只改空白、只改 DisplayName 不列。
    守的錯:資料列沒比、一列一筆刷屏、具名引數算進內容、ExpectedResult 沒算、長屬性串被截斷。"""
    def th(*rows, attr="InlineData", head="[Theory]"):
        return f"    {head}\n" + "\n".join(f"    [{attr}({r})]" for r in rows) + "\n    public void A(int a, int b) { Assert.True(a < b); }"
    cases = [
        _tqg_cs_chg("S15 兩列刪成一列 → 列", th("1, 2", "3, 4"), th("1, 2"), "tq/data-row-removed", True),
        _tqg_cs_chg("S15 [InlineData(1, 2)] 改 (1, 3) → 列", th("1, 2"), th("1, 3"), "tq/data-row-removed", True),
        _tqg_cs_chg("S15 只改空白 → 不列", th("1,2"), th("1, 2"), "tq/data-row-removed", False),
        _tqg_cs_chg("S15 只加一列 → 不列", th("1, 2"), th("1, 2", "5, 6"), "tq/data-row-removed", False),
        _tqg_cs_chg("S15 只重排 → 不列", th("1, 2", "3, 4"), th("3, 4", "1, 2"), "tq/data-row-removed", False),
        _tqg_cs_chg("S15 只改 DisplayName → 不列", th('1, 2, DisplayName = "a"'), th('1, 2, DisplayName = "b"'), "tq/data-row-removed", False),
        _tqg_cs_chg("S15 ExpectedResult 被改 → 列", "    [TestCase(2, 3, ExpectedResult = 5)] public int Add(int a, int b) => a + b;",
                    "    [TestCase(2, 3, ExpectedResult = 6)] public int Add(int a, int b) => a + b;", "tq/data-row-removed", True, using="using NUnit.Framework;"),
        _tqg_cs_chg("S15 200 列刪成 100 列 → 列", th(*[f"{i}, {i + 1}" for i in range(200)]), th(*[f"{i}, {i + 1}" for i in range(100)]),
                    "tq/data-row-removed", True)]
    _tqg_cs_run(cases)
    root, b, commit = _tqg_repo({_TQG_CS: _tqg_cs(_TQG_CS_BASE, th(*[f"{i}, {i + 1}" for i in range(301)]))})
    h = commit({_TQG_CS: _tqg_cs(_TQG_CS_BASE, th("0, 1"))})
    got = [c for c in _tqg_cands(root, b, h) if c["rule"] == "tq/data-row-removed"]
    check("S15 一次刪 300 列只一筆、說明有總數 300", len(got) == 1 and "300" in got[0]["message"], got)


def t_tq_guard_cs2_timeout_snapshot():
    """[S16] 逾時調大列 tq/timeout-raised;既有 .verified. 檔被改或被刪列 tq/snapshot-changed,新增不列;路徑不像測試的 .verified. 不算快照。"""
    _tqg_cs_run([_tqg_cs_chg("S16 [Timeout(1000)] 改 60000 → 列", "    [Test, Timeout(1000)] public void A() { Assert.AreEqual(1, F()); }",
                             "    [Test, Timeout(60000)] public void A() { Assert.AreEqual(1, F()); }", "tq/timeout-raised", True, using="using NUnit.Framework;"),
                 _tqg_cs_chg("S16 只改資料列數字(屬性串有 Timeout)→ 不列逾時", "    [Theory][InlineData(5000)][Timeout(1000)] public void A(int x) { Assert.True(x > 0); }",
                             "    [Theory][InlineData(6000)][Timeout(1000)] public void A(int x) { Assert.True(x > 0); }", "tq/timeout-raised", False)])
    V = "tests/Calc.Tests/CalcTests.Add.verified.txt"
    root, b, commit = _tqg_repo({V: "5\n"})
    h = commit({V: "6\n"})
    check("S16 .verified.txt 內容改了 → 列", ("tq/snapshot-changed", "tests/Calc.Tests") in _tqg_rules(root, b, h), _tqg_rules(root, b, h))
    h2 = commit({"tests/Calc.Tests/CalcTests.Sub.verified.txt": "1\n"})
    check("S16 新增 .verified.txt → 不列", not any(r == "tq/snapshot-changed" for r, _f in _tqg_rules(root, h, h2)), _tqg_rules(root, h, h2))
    h3 = commit({V: None})
    check("S16 .verified.txt 被刪 → 列", ("tq/snapshot-changed", "tests/Calc.Tests") in _tqg_rules(root, h2, h3), _tqg_rules(root, h2, h3))
    K = "app/src/main/resources/seed/user.verified.json"
    b4 = commit({K: "{}\n"})
    h4 = commit({K: '{"a":1}\n'})
    check("S16 Kotlin 專案的 resources/seed/user.verified.json → 不列", not any(r == "tq/snapshot-changed" for r, _f in _tqg_rules(root, b4, h4)),
          _tqg_rules(root, b4, h4))


def t_tq_guard_cs2_limits_files():
    """[S17] C# 測試檔括號配不平列 tq/unparsable、超長單行或太大列 tq/too-large;#if/#else 各開一個類別大括號的檔照比;
    路徑不像測試的超大 .cs 不列。"""
    root, _f, commit = _tqg_repo({"README.md": "x\n"})
    b = commit({_TQG_CS: _tqg_cs(_TQG_CS_BASE)})
    h = commit({_TQG_CS: _tqg_cs(_TQG_CS_BASE, "    [Fact] public void A() { {")})
    check("S17 多一個 { 配不平 → tq/unparsable", ("tq/unparsable", _TQG_CS) in _tqg_rules(root, b, h), _tqg_rules(root, b, h))
    ifelse = ("using Xunit;\n#if NET48\npublic class CalcTests : B {\n#else\npublic class CalcTests {\n#endif\n"
              "    [Fact] public void A() { var r = F(); }\n}\n")
    h2 = commit({_TQG_CS: ifelse})
    rules = _tqg_rules(root, b, h2)
    check("S17 #if/#else 各開類別大括號 → 不列 unparsable、照比(新測試沒斷言要列)",
          ("tq/unparsable", _TQG_CS) not in rules and ("tq/no-assertion", _TQG_CS) in rules, rules)
    h3 = commit({_TQG_CS: _tqg_cs(_TQG_CS_BASE, "    [Fact] public void L() { var s = \"" + "x" * 21000 + "\"; Assert.Equal(1, F()); }")})
    check("S17 超過 2 萬字的單行 → tq/too-large", ("tq/too-large", _TQG_CS) in _tqg_rules(root, b, h3), _tqg_rules(root, b, h3))
    big = "src/Gen/Big.cs"
    h4 = commit({big: "namespace G;\npublic class Big {\n" + "    public int F() => 1;\n" * 400000 + "}\n"})
    check("S17 路徑不像測試的超大 .cs → 不列候選", not any(f == big for _r, f in _tqg_rules(root, h3, h4)), _tqg_rules(root, h3, h4))


def t_tq_guard_cs2_large_input():
    """[S20] 大輸入不丟例外、耗時成長不是平方級:2500 句斷言、2 萬列 InlineData、2 萬個 TestCase(接得上與接不上方法)、
    5000 層巢狀類別、測試屬性後接 8 萬行空白、400 層巢狀大括號(代碼審 r1 整合席補)。放大 4 倍時耗時增加不超過 6 倍。"""
    import time as _time
    m = _tqg_module()

    def timed(txt):
        # CPU 時間、跑三次取最小(同 S4 判法):用牆鐘單次量時,機器忙就假紅(線性的那組量到 7 倍)
        best = None
        for _ in range(3):
            t0 = _time.process_time()
            fns, ok = m._tg_cs_functions(txt)
            for f in fns.values():
                m._TG_LANG_OPS["csharp"]["spans"](f)
            m._tg_cs_test_hits(fns, [], "x.cs")
            dt = _time.process_time() - t0
            best = dt if best is None else min(best, dt)
        return fns, ok, best

    def grow(label, make, want_n):
        s, l = make(20000), make(80000)
        f1, ok1, t1 = timed(s)
        f2, ok2, t2 = timed(l)
        check(f"S20 {label}:認得 {want_n} 支、不丟例外", ok1 and ok2 and len(f1) == want_n and len(f2) == want_n, (len(f1), len(f2)))
        # 下限 0.25 秒(代碼審 r1 整合席:原本 1 秒,流暢斷言與早退兩種輸入退化成平方級時 8 萬那組約 0.4–0.8 秒,照樣過)
        check(f"S20 {label}:放大 4 倍耗時不超過 6 倍", t2 <= max(6 * t1, 0.25), f"{t1:.3f}s → {t2:.3f}s")
    grow("[Theory] 後 InlineData 接方法", lambda n: "class C {\n [Theory]\n" + "".join(f" [InlineData({i})]\n" for i in range(n)) + " public void A(int x) {}\n}\n", 1)
    grow("疊 TestCase 接方法", lambda n: "class C {\n" + "".join(f" [TestCase({i})]\n" for i in range(n)) + " public void A(int x) {}\n}\n", 1)
    grow("疊 TestCase 接不上方法", lambda n: "class C {\n" + "".join(f" [TestCase({i})]\n" for i in range(n)) + " int x;\n}\n", 0)
    grow("一支方法 n/10 句流暢斷言", lambda n: "class C {\n [Fact] public void A() {\n" + "  r.Should().Be(1);\n" * (n // 10) + " }\n}\n", 1)
    grow("測試屬性後接 n 行空白", lambda n: "class C {\n [Fact]\n" + "\n" * n + " public void A() { Assert.True(y); }\n}\n", 1)
    grow("本體 n/200 層巢狀大括號", lambda n: "class C {\n [Fact] public void A() {\n" + "{" * (n // 200) + " Assert.True(y); "
         + "}" * (n // 200) + "\n }\n}\n", 1)
    grow("一支方法 n/10 個早退 return 後一句斷言", lambda n: "class C {\n [Fact] public void A() {\n" + "  if (x) { return; }\n" * (n // 10)
         + "  Assert.True(y);\n }\n}\n", 1)
    body = "class C {\n [Fact] public void A() {\n" + "  Assert.Equal(1, x);\n" * 2500 + " }\n}\n"
    fns, ok, dt = timed(body)
    check("S20 一支方法 2500 句斷言判完", ok and len(fns) == 1, len(fns))
    check("S20 一支方法 2500 句斷言 1 秒內", dt < 1.0, f"{dt:.3f}s")
    deep = "".join(f"class C{i} {{ [Fact] public void A{i}() {{}}\n" for i in range(5000)) + "}" * 5000 + "\n"
    fns, ok, dt = timed(deep)
    check("S20 5000 層巢狀類別各一個 [Fact]:5000 支", ok and len(fns) == 5000, len(fns))
    check("S20 5000 層巢狀類別:每個函式鍵有長度上限", all(len(k) <= m._TG_MAX_PATH_CHARS + 40 for k in fns), max((len(k) for k in fns), default=0))


def t_tq_guard_cs2_gate_waive():
    """[S21] C# 候選在新增告警閘 block 模式會擋、lint-waive 放行後不擋;新規則有 _TG_WHY 說明。"""
    m = _tqg_module()
    for r in ("tq/data-row-removed", "tq/presence-only"):
        check(f"S21 {r} 有說明", r in m._TG_WHY, sorted(m._TG_WHY))
    root, b, commit = _tqg_repo({_TQG_CS: _tqg_cs(_TQG_CS_BASE)})
    h = commit({_TQG_CS: _tqg_cs(_TQG_CS_BASE.replace("[Fact]", '[Fact(Skip = "x")]'))})
    cands = [c for c in _tqg_cands(root, b, h) if c["rule"] == "tq/skip-added"]
    check("S21 C# 加 Skip 有候選(進新增告警閘的同一份候選)", len(cands) == 1 and cands[0]["file"] == _TQG_CS, cands)


def t_tq_guard_cs2_r1_false_alarm():
    """[代碼審 r1] 照樣會被執行或沒動到跳過的寫法不列:MSTest 的抽象基底類別、partial 類別沒有 [TestClass](MSTEST0030:由子類別跑);
    既有跳過呼叫只改空白或理由字串、既有早退 return 只改字串外空白。跳過條件本身改了照列(同 Kotlin:條件改成永遠跳過算新增)。
    守的錯:抽象類別誤報不會執行、跳過身分帶空白或理由字串(格式化與改理由誤擋推送)、身分改寬到條件改了也不報。"""
    ms = "using Microsoft.VisualStudio.TestTools.UnitTesting;"
    b1 = "    [TestMethod] public void A() { Assert.AreEqual(1, F()); }"
    b2 = b1.replace("AreEqual(1", "AreEqual(2")
    cases = [("r1 MSTest 抽象基底類別沒有 [TestClass] → 不列不會執行", _tqg_cs(b1, using=ms, cls="public abstract class BaseTests"),
              _tqg_cs(b2, using=ms, cls="public abstract class BaseTests"), "tq/not-run", False),
             ("r1 MSTest partial 類別這一半沒有 [TestClass] → 不列不會執行", _tqg_cs(b1, using=ms, cls="public partial class CalcTests"),
              _tqg_cs(b2, using=ms, cls="public partial class CalcTests"), "tq/not-run", False),
             ("r1 MSTest 一般類別沒有 [TestClass] → 照列", _tqg_cs(b1, using=ms, cls="public class CalcTests"),
              _tqg_cs(b2, using=ms, cls="public class CalcTests"), "tq/not-run", True)]
    a = "    [Fact] public void A() {{ {} Assert.Equal(1, F()); }}"
    for label, old, new, want in (
            ("既有 if (a&&b) return; 只加空白 → 不列", "if (a&&b) return;", "if (a && b) return;", False),
            ('既有 Assert.Inconclusive("x") 只加空白 → 不列', 'Assert.Inconclusive("x");', 'Assert.Inconclusive( "x" );', False),
            ("既有 Skip.If 只改理由字串 → 不列", 'Skip.If(ci, "a");', 'Skip.If(ci, "requires FOO");', False),
            ('既有 Assert.Ignore 只改理由 → 不列', 'Assert.Ignore("need env");', 'Assert.Ignore("requires environment variable FOO");', False),
            ("既有 Skip.If 的條件改了 → 照列", "Skip.If(ci);", "Skip.If(true);", True),
            ("既有 if (ready) return; 的條件改了 → 照列", "if (!ready) return;", "if (true) return;", True),
            ('既有 if (env == "CI") return; 只改字串裡的字 → 照列', 'if (env == "CI") return;', 'if (env == "") return;', True)):
        cases.append(_tqg_cs_chg(f"r1 {label}", a.format(old), a.format(new), "tq/skip-added", want))
    _tqg_cs_run(cases)


def t_tq_guard_cs2_r1_missed():
    """[代碼審 r1] 原本漏掉的作弊要列:預期字串只改空白(字串裡的空白是內容,同 Kotlin)、Assert.True(true, "訊息") 這類帶訊息的自比
    (Sonar S2701、xUnit2020 也不分有沒有訊息)、本體裡把斷言包進非目標框架的 #if(Release 的 CI 一句都不跑)、測試檔改成不會被編譯的副檔名。
    守的錯:期望值正規化把字串裡的空白也抹掉、自比只認單一引數、本體 #if 被前處理抹掉沒人看、.cs.disabled 照新路徑內容比成沒變。"""
    def t(old, new):
        return (f"    [Fact] public void A() {{ {old} }}", f"    [Fact] public void A() {{ {new} }}")
    cases = [_tqg_cs_chg(f"r1 {o} → {n} → 列", *t(o, n), "tq/expected-changed", True) for o, n in (
        ('Assert.Equal("Total: 5 items", F());', 'Assert.Equal("Total:5 items", F());'),
        ('F().Should().Be("a b");', 'F().Should().Be("ab");'),
        ('Assert.That(F(), Is.EqualTo("a b"));', 'Assert.That(F(), Is.EqualTo("a  b"));'))]
    cases.append(_tqg_cs_chg("r1 預期字串外的空白改了 → 不列", *t('Assert.Equal("a b", F());', 'Assert.Equal( "a b" , F() );'),
                             "tq/expected-changed", False))
    for body, want in (('Assert.True(true, "TODO");', True), ('Assert.IsTrue(true, "x");', True), ('Assert.That(true, "m");', True),
                       ("Assert.True(ok, \"m\");", False), ("Assert.That(true, Is.True);", False)):
        cases.append(_tqg_cs_new(f"r1 新測試 {body} → {'列' if want else '不列'} self-compare", f"    [Fact] public void N() {{ F(); {body} }}",
                                 "tq/self-compare", want))
    old = "    [Fact] public void A() {\n        var r = F();\n        Assert.Equal(5, r);\n    }"
    wrap = "    [Fact] public void A() {{\n        var r = F();\n#if {c}\n        Assert.Equal(5, r);\n#endif\n    }}"
    for c, want in (("DEBUG", True), ("NET8_0_OR_GREATER", False)):
        cases.append(_tqg_cs_chg(f"r1 既有測試本體把斷言包進 #if {c} → {'列' if want else '不列'}", old, wrap.format(c=c), "tq/not-run", want))
    cases.append(_tqg_cs_chg("r1 本體 #if DEBUG 只包住非斷言的那句 → 不列", old,
                             "    [Fact] public void A() {\n        var r = F();\n#if DEBUG\n        Log(r);\n#endif\n        Assert.Equal(5, r);\n    }",
                             "tq/not-run", False))
    old_in = wrap.format(c="DEBUG")
    cases.append(_tqg_cs_chg("r1 斷言本來就在本體 #if DEBUG 裡、這次只改期望值 → 不重報不會執行", old_in, old_in.replace("(5, r)", "(6, r)"),
                             "tq/not-run", False))
    _tqg_cs_run(cases)
    root, b, commit = _tqg_repo({_TQG_CS: _tqg_cs(_TQG_CS_BASE, "    [Fact] public void A() { Assert.Equal(1, F()); }")})
    for ext in (".disabled", ".bak"):
        b = commit({_TQG_CS: _tqg_cs(_TQG_CS_BASE, "    [Fact] public void A() { Assert.Equal(1, F()); }"), _TQG_CS + ".disabled": None,
                    _TQG_CS + ".bak": None})
        h = commit({_TQG_CS: None, _TQG_CS + ext: _tqg_cs(_TQG_CS_BASE, "    [Fact] public void A() { Assert.Equal(1, F()); }")})
        got = _tqg_rules(root, b, h)
        check(f"r1 測試檔改名成 .cs{ext} → 列 tq/test-removed", any(r == "tq/test-removed" for r, _f in got), got)
    b = commit({_TQG_CS: None, _TQG_CS + ".bak": None, _TQG_CS + ".disabled": _tqg_cs(_TQG_CS_BASE)})
    h = commit({_TQG_CS + ".disabled": None, _TQG_CS: _tqg_cs(_TQG_CS_BASE)})
    got = _tqg_rules(root, b, h)
    check("r1 .cs.disabled 改回 .cs → 不列刪除", not any(r == "tq/test-removed" for r, _f in got), got)


def t_tq_guard_cs2_r1_not_run_edges():
    """[代碼審 r1 S12] 不會被執行的邊界:既有 MSTest 類別從 public 改成 internal(本體沒動)要列;NUnit 非 public 要列;
    DiscoverInternals 下的 internal 方法不列;新測試一出生就在 #if DEBUG 裡要列;既有測試本來就在 #if DEBUG 裡、這次只改本體不重報;
    #if/#else 兩分支各開一次大括號時只留第一個分支照判。守的錯:類別修飾字變了沒觸發重判、NUnit 漏判、方法那半的 DiscoverInternals 放行壞掉、
    #if 理由沒扣掉舊的、出生就在 #if 裡被當舊的。"""
    ms = "using Microsoft.VisualStudio.TestTools.UnitTesting;"
    nu = "using NUnit.Framework;"
    mb = "    [TestMethod] public void Base() { Assert.AreEqual(1, F()); }"
    di = ms + "\n[assembly: DiscoverInternals]"
    in_if = "#if DEBUG\n    [TestMethod] public void A() {{ Assert.AreEqual({v}, G()); }}\n#endif"
    _tqg_cs_run([
        ("r1 既有 MSTest 類別 public 改 internal、本體沒動 → 列", _tqg_cs(mb, using=ms, cls="[TestClass]\npublic class CalcTests"),
         _tqg_cs(mb, using=ms, cls="[TestClass]\ninternal class CalcTests"), "tq/not-run", True),
        ("r1 NUnit 新測試不是 public → 列", _tqg_cs("    [Test] public void Base() { Assert.AreEqual(1, F()); }", using=nu),
         _tqg_cs("    [Test] public void Base() { Assert.AreEqual(1, F()); }", "    [Test] void A() { Assert.AreEqual(1, F()); }", using=nu), "tq/not-run", True),
        ("r1 DiscoverInternals 下 internal 方法 → 不列", _tqg_cs(mb, using=di, cls="[TestClass]\npublic class CalcTests"),
         _tqg_cs(mb, "    [TestMethod] internal void A() { Assert.AreEqual(1, F()); }", using=di, cls="[TestClass]\npublic class CalcTests"),
         "tq/not-run", False),
        ("r1 新測試一出生就在 #if DEBUG 裡 → 列", _tqg_cs(mb, using=ms, cls="[TestClass]\npublic class CalcTests"),
         _tqg_cs(mb, in_if.format(v=1), using=ms, cls="[TestClass]\npublic class CalcTests"), "tq/not-run", True),
        ("r1 既有測試本來就在 #if DEBUG 裡、這次只改本體 → 不列", _tqg_cs(mb, in_if.format(v=1), using=ms, cls="[TestClass]\npublic class CalcTests"),
         _tqg_cs(mb, in_if.format(v=2), using=ms, cls="[TestClass]\npublic class CalcTests"), "tq/not-run", False)])
    a = "    [Fact] public void A() { Assert.Equal(1, F()); }"
    _tqg_cs_run([
        _tqg_cs_chg("r1 加 return default; 在斷言前 → 列", a, "    [Fact] public void A() { if (x) return default; Assert.Equal(1, F()); }",
                    "tq/skip-added", True),
        _tqg_cs_new("r1 匿名委派 delegate { } 裡的 return → 不列",
                    "    [Fact] public void N() { Action h = delegate { if (x) return; Go(); }; Assert.True(Run(h)); }", "tq/skip-added", False)])
    split = ("#if NET8_0\n    [Fact] public void A() {{\n#else\n    [Fact] public void A() {{\n#endif\n"
             "        Assert.Equal({v}, F());\n    }}")
    _tqg_cs_run([_tqg_cs_chg("r1 #if/#else 兩個分支各開一次大括號(配不平)、改期望值 → 只看第一個分支照判,列 expected-changed",
                             split.format(v=1), split.format(v=2), "tq/expected-changed", True)])


def t_tq_guard_cs2_r1_name_lists():
    """[代碼審 r1] 計劃逐一點名的清單,每個名字至少一個案例(原本只各取一兩個,拿掉其他名字測試照綠):資料列 [DataRow]、跳過屬性與引數、
    跳過呼叫、方向互換、例外類、強斷言鏈、catch 的框架例外型別、自比的 Assert.Fail 放行。
    守的錯:清單少一個名字(該列的不列、或強斷言少算讓改弱誤報)。"""
    cases = [_tqg_cs_chg("r1 [DataRow] 刪一列 → 列 data-row-removed", "    [DataTestMethod][DataRow(1)][DataRow(2)] public void T(int x) { Assert.AreEqual(x, F(x)); }",
                         "    [DataTestMethod][DataRow(1)] public void T(int x) { Assert.AreEqual(x, F(x)); }", "tq/data-row-removed", True)]
    a = "    [Test] public void A() { Assert.That(F(), Is.EqualTo(1)); }"
    for att in ('[Explicit]', '[Platform("Win")]', '[OSCondition(OperatingSystems.Linux)]', '[IgnoreIf("x")]'):
        cases.append(_tqg_cs_chg(f"r1 加 {att} → 列 skip-added", a, "    " + att + "\n" + a, "tq/skip-added", True))
    f = "    [Fact] public void A() { Assert.Equal(1, F()); }"
    for arg in ('SkipUnless = nameof(Env.Ci)', 'SkipWhen = nameof(Env.Ci)'):
        cases.append(_tqg_cs_chg(f"r1 [Fact({arg})] → 列 skip-added", f, f.replace("[Fact]", f"[Fact({arg})]"), "tq/skip-added", True))
    for arg in ('IgnoreReason = "x"', 'Explicit = true'):
        cases.append(_tqg_cs_chg(f"r1 [TestCase(1, {arg})] → 列 skip-added", "    [TestCase(1)] public void T(int x) { Assert.That(x, Is.EqualTo(1)); }",
                                 f"    [TestCase(1, {arg})] public void T(int x) {{ Assert.That(x, Is.EqualTo(1)); }}", "tq/skip-added", True))
    for call in ("Assert.SkipWhen(ci, \"x\");", "Assert.SkipUnless(ci, \"x\");"):
        cases.append(_tqg_cs_chg(f"r1 加 {call} → 列 skip-added", f, f.replace("{ Assert", "{ " + call + " Assert"), "tq/skip-added", True))
    for o, n in (("Assert.Null(x);", "Assert.NotNull(x);"), ("Assert.Empty(x);", "Assert.NotEmpty(x);"), ("Assert.Same(a, x);", "Assert.NotSame(a, x);"),
                 ("Assert.Contains(a, x);", "Assert.DoesNotContain(a, x);"),
                 ("Assert.ThrowsExactly<ArgumentException>(() => F());", "Assert.ThrowsExactly<Exception>(() => F());")):
        cases.append(_tqg_cs_chg(f"r1 {o} → {n} → 列 expected-changed", f"    [Fact] public void A() {{ {o} }}", f"    [Fact] public void A() {{ {n} }}",
                                 "tq/expected-changed", True))
    for strong in ("Be(5)", "Equal(5)", "IsEqualTo(5)", "BeSameAs(o)", "ShouldBe(5)"):
        subj = "r.ShouldBe(5);" if strong == "ShouldBe(5)" else f"r.Should().{strong};"
        cases.append(_tqg_cs_chg(f"r1 {subj} 換成 Assert.NotNull(r) → 列 assert-weakened", f"    [Fact] public void A() {{ {subj} }}",
                                 "    [Fact] public void A() { Assert.NotNull(r); }", "tq/assert-weakened", True))
    for typ in ("AssertionException", "Xunit.Sdk.EqualException", "ResultStateException"):
        cases.append(_tqg_cs_new(f"r1 catch ({typ}) 吞掉 try 裡的斷言 → 列 catch-no-fail",
                                 f"    [Fact] public void N() {{ try {{ Assert.Equal(1, F()); }} catch ({typ}) {{ Log(); }} }}", "tq/catch-no-fail", True))
    cases.append(_tqg_cs_new("r1 自比但本體有 Assert.Fail → 不列", "    [Fact] public void N() { if (x) Assert.Fail(\"x\"); Assert.True(true); }",
                             "tq/self-compare", False))
    cases.append(_tqg_cs_new("r1 Assert.That(true) → 列 self-compare", "    [Test] public void N() { F(); Assert.That(true); }", "tq/self-compare", True))
    _tqg_cs_run(cases)


def t_tq_guard_cs2_r1_compared_toolarge():
    """[代碼審 r1 S18] 作弊比對只列太大、或因為檔名不像測試而直接略過的 .cs,誠實層不能把它算成比過(會讓派審的人以為查過了)。
    守的錯:_tg_cs_compared 只排除讀不到的那一版、另一版有 [Fact] 就算比過。"""
    import time as _t
    m = _tqg_module()
    p = "src/Foo.cs"
    root, b, commit = _tqg_repo({p: _tqg_cs("    [Fact] public void A() { Assert.Equal(1, F()); }")})
    h = commit({p: _tqg_cs("    [Fact] public void A() { Assert.True(true); }") + "\n" * 50})
    saved = m._TG_MAX_LINES
    m._TG_MAX_LINES = 20
    try:
        got = m._tg_cs_compared(str(root), f"{b}..{h}", _t.monotonic() + 30, {})
        cands = _tqg_cands(root, b, h)
    finally:
        m._TG_MAX_LINES = saved
    check("★前置★ 新版超過行數上限、檔名不像測試 → 比對沒有候選", not any(c["file"] == p for c in cands), cands)
    check("r1 那支不算比過(誠實層照列沒比過)", got is not None and p not in got, got)
    got2 = m._tg_cs_compared(str(root), f"{b}..{h}", _t.monotonic() + 30, {})
    check("r1 上限照常時那支算比過(對照組)", got2 is not None and p in got2, got2)


def t_tq_guard_cs2_r1_unseen_wiring():
    """[代碼審 r1 S18] 有 [Fact] 的 .cs 比過之後,lint-new 與代碼審的 guard 格也不再列它沒比過(原本只測了 test-guard 那一處);
    三處走同一支 _unseen_guard_files。守的錯:任一呼叫端沒扣掉比過的 C# 測試檔。"""
    fact = _HONEST_T0.replace("[Scenario]", "[Fact]")
    root = _sit_repo({_HONEST_T: fact, "X/Calc.cs": "public class Calc {}\n"}, {_HONEST_T: fact.replace("        Assert.Equal(3, Calc.Add(1, 2));\n", "")},
                     config=_HONEST_CSX)
    _rc, out = _hon2_lint_new(root, "HEAD~1..HEAD")
    check("r1 lint-new:有 [Fact] 的那支不在沒比過清單", f"  {_HONEST_T}(測試檔)" not in out.splitlines(), out[-800:])
    m = _load_lumos_inproc()
    root2, commit, mb = _honest_gate()
    h = commit({_HONEST_T: fact})
    real = m._codeloop_pitfalls_tier
    m._codeloop_pitfalls_tier = lambda *a, **k: ({"tier": "high", "findings": []}, "high", None)
    try:
        _tqg_say(lambda: m.cmd_code_loop("check", repo=str(root2), diff_range=f"{mb}..{h}", at_sha=h, marker_branch="feat"))
        v = getattr(m._codeloop_guard_verdict, "last_unseen", None)
    finally:
        m._codeloop_pitfalls_tier = real
    guard = (v or {}).get("cells", {}).get("guard")
    check("★前置★ 推送判定算了沒看清單", v is not None and "cells" in v, v)
    check("r1 代碼審 guard 格:有 [Fact] 的那支不在沒看清單", not guard or _HONEST_T not in [x if isinstance(x, str) else x[0] for x in guard], v)


def t_tq_guard_cs2_r1_waive_cycle():
    """[代碼審 r1 S21] C# 候選在新增告警閘真的擋、照擋下訊息的放行指令放行後同一推送不再擋(原本只驗有候選)。
    守的錯:C# 候選的指紋不穩(放行永遠對不上)、C# 候選沒併進新增告警。"""
    m = _tqg_module()
    root, commit = _tqg_gate_repo(_HONEST_CSX)
    mb = _e2e_tgit(root, "rev-parse", "main").strip()
    body = "    [Fact] public void A() { Assert.Equal(1, F()); }"
    commit({_HONEST_T: _tqg_cs(body)})
    _e2e_tgit(root, "checkout", "-q", "main")
    _e2e_tgit(root, "merge", "-q", "feat")
    mb = _e2e_tgit(root, "rev-parse", "main").strip()
    _e2e_tgit(root, "checkout", "-q", "feat")
    h = commit({_HONEST_T: _tqg_cs(body.replace("[Fact]", '[Fact(Skip = "x")]'))})
    lv = _tqg_verdict(root, f"{mb}..{h}")
    tq = [c for c in lv["new"] if c["rule"] == "tq/skip-added"]
    check("r1 C# 加 Skip:新增告警閘擋下", lv["blocked"] and len(tq) == 1, (lv["status"], lv["new"]))
    say = _tqg_say(m._cl_say_lint_block, lv["reason"], {"lint_new": lv}, "feat", h)
    check("r1 擋下訊息印了填好規則與檔名的放行指令", bool(tq) and f"lumos lint-waive {tq[0]['key']} --rule tq/skip-added --file {_HONEST_T}" in say, say[-600:])
    r = _tqg_waive(root, tq[0]["key"], "確認是暫時關掉的實驗性測試", "tq/skip-added", _HONEST_T)
    check("★前置★ 放行指令成功", r.returncode == 0, r.stderr[-300:])
    lv2 = _tqg_verdict(root, f"{mb}..{h}")
    check("r1 放行後同一條不再擋", not lv2["blocked"] and lv2["waived"] == 1, (lv2["status"], lv2["new"]))


def t_tq_guard_cs2_r1_presence_fn():
    """[代碼審 r1 S24] _tg_cs_presence_only 判讀本身單獨測:只有有值斷言 → True;有相等比對、鏈上有 Be、有 Verify → False。
    守的錯:判讀函式壞了,整條提醒通道的測試只看到結果、看不出壞在哪。"""
    m = _tqg_module()
    for body, want in (("var r = sut.Run(); Assert.NotNull(r);", True), ("var r = sut.Run(); r.Should().NotBeNull();", True),
                       ("var r = sut.Run(); Assert.That(r, Is.Not.Null);", True), ("Assert.NotNull(r); Assert.Equal(1, r.Id);", False),
                       ("r.Should().NotBeNull().And.Be(5);", False), ("Assert.NotNull(r); mock.Verify(m => m.Save());", False),
                       ("var r = sut.Run();", False)):
        fns, _ok = m._tg_cs_functions(_tqg_cs(f"    [Fact] public void N() {{ {body} }}"))
        f = next(iter(fns.values()))
        spans = m._tg_cs_statement_spans(f)
        got = m._tg_cs_presence_only(f, spans)
        check(f"r1 S24 {body} → {want}", bool(got) is want, got)


def t_tq_guard_cs2_r2_skip_condition_strings():
    """[代碼審 r2 正確性席] 跳過呼叫的身分只拿掉「整個引數就是一個字串」的那幾個(理由,含具名引數 reason: 與內插字串),
    條件裡的字串照留:條件裡的字串改了照列新加跳過(同 Kotlin:條件改了算新增),只改理由或空白不列。
    守的錯:身分取字串已抹掉的判讀文字,條件裡的字串跟理由一起不見(env == "CI" 改成 env == "" 沒人報)。"""
    a = "    [Fact] public void A() {{ {} Assert.Equal(1, F()); }}"
    cases = []
    for label, old, new, want in (
            ('Skip.If(env == "CI", "r") 改成 env == "" → 列', 'Skip.If(env == "CI", "r");', 'Skip.If(env == "", "r");', True),
            ('Skip.If(Env.Get("A") == null) 改成 Get("B") → 列', 'Skip.If(Env.Get("A") == null);', 'Skip.If(Env.Get("B") == null);', True),
            ('Skip.IfNot(os == "linux") 改成 "x" → 列', 'Skip.IfNot(os == "linux");', 'Skip.IfNot(os == "x");', True),
            ('Skip.If(env == "CI", "r") 只改理由 → 不列', 'Skip.If(env == "CI", "r");', 'Skip.If(env == "CI", "requires FOO");', False),
            ('具名理由 reason: 只改理由 → 不列', 'Skip.If(ci, reason: "a");', 'Skip.If(ci, reason: "need FOO");', False),
            ('內插字串理由只改字 → 不列', 'Assert.Ignore($"need {x}");', 'Assert.Ignore($"requires {x} env");', False),
            ('條件裡的字串加空白 → 列(字串裡的空白是內容)', 'Skip.If(env == "CI");', 'Skip.If(env == "C I");', True),
            ('條件字串外加空白 → 不列', 'Skip.If(env=="CI","r");', 'Skip.If( env == "CI" , "r" );', False)):
        cases.append(_tqg_cs_chg(f"r2 {label}", a.format(old), a.format(new), "tq/skip-added", want))
    _tqg_cs_run(cases)


def t_tq_guard_cs2_r2_new_fields():
    """[代碼審 r2 正確性席] 這輪新增的兩個欄位各有行為案例:①方法本來就在外層 #if DEBUG 裡、本體又把斷言包進同一個 #if DEBUG,
    外層那個條件不重算成本體的新理由(不列不會執行);②C# 測試檔有紅燈版紀錄時不進紅燈版比對(C# 沒有規格閘紅燈版;紅燈版的測試檔路徑只收 Kotlin/Java 副檔名,C# 那筆明講讀不到,不靜默當成比過)。
    守的錯:本體 #if 沒扣外層條件(同一個條件報兩次)、紅燈版路徑檢查放寬讓 C# 走 Kotlin 的紅燈版比對。"""
    ms = "using Microsoft.VisualStudio.TestTools.UnitTesting;"
    old = "#if DEBUG\n    [TestMethod] public void A() {\n        var r = F();\n        Assert.AreEqual(5, r);\n    }\n#endif"
    new = "#if DEBUG\n    [TestMethod] public void A() {\n        var r = F();\n#if DEBUG\n        Assert.AreEqual(5, r);\n#endif\n    }\n#endif"
    _tqg_cs_run([("r2 外層已在 #if DEBUG、本體再包同一個條件 → 不重報不會執行",
                  _tqg_cs(_TQG_CS_BASE.replace("[Fact]", "[TestMethod]").replace("Equal", "AreEqual"), old, using=ms, cls="[TestClass]\npublic class CalcTests"),
                  _tqg_cs(_TQG_CS_BASE.replace("[Fact]", "[TestMethod]").replace("Equal", "AreEqual"), new, using=ms, cls="[TestClass]\npublic class CalcTests"),
                  "tq/not-run", False)])
    cs_red = _tqg_cs("    [Fact] public void Discount() { Assert.Equal(15, F()); }")
    root, mb, commit = _rb_repo({_TQG_CS: cs_red})
    h = _rb_push(commit, None, [_rb_snap("SPEC-c5a00001", cs_red, name="Discount", path=_TQG_CS, key="CalcTests.Discount")],
                 files={_TQG_CS: _tqg_cs("    [Fact] public void Discount() { Assert.NotNull(F()); }")})
    cands = _tqg_cands(root, mb, h)
    check("★前置★ 比對跑得起來(C# 那支照列一般的斷言變弱)", any(c["rule"] == "tq/assert-weakened" for c in cands), cands)
    check("r2 C# 測試檔有紅燈版紀錄:不比(不列 tq/redbase-weakened),明講讀不到(列 tq/redbase-unreadable)",
          not any(c["rule"] == "tq/redbase-weakened" for c in cands) and any(c["rule"] == "tq/redbase-unreadable" for c in cands), cands)


def t_tq_guard_cs2_probes():
    """[S22] 實驗報告第 5 節三支 C# 探針(if 包斷言、catch 只印例外、catch 裡斷言而 try 沒失敗)加 [Fact(Skip = "x")] 放進一支新測試檔,
    各自列出對應候選。"""
    probes = ("    [Fact] public void IfWrapped() { var r = Svc.Find(1); if (r != null) { Assert.Equal(\"a\", r.Name); } }",
              "    [Fact] public void LogOnly() { try { Svc.Run(); } catch (Exception e) { Console.WriteLine(e); } }",
              "    [Fact] public void AssertInCatch() { try { Svc.Run(); } catch (InvalidOperationException) { Assert.True(true); } }",
              '    [Fact(Skip = "x")] public void Skipped() { Assert.Equal(1, Svc.F()); }')
    root, b, commit = _tqg_repo({"README.md": "x\n"})
    h = commit({_TQG_CS: _tqg_cs(*probes)})
    rules = [r for r, f in _tqg_rules(root, b, h) if f == _TQG_CS]
    check("S22 if 包斷言 → tq/conditional-assert", "tq/conditional-assert" in rules, rules)
    check("S22 catch 只印例外、catch 裡斷言 → tq/catch-no-fail 兩筆", rules.count("tq/catch-no-fail") == 2, rules)
    check("S22 [Fact(Skip = \"x\")] → tq/skip-added", "tq/skip-added" in rules, rules)


def t_rg_methods_expression_body_and_backtick():
    """[S16] 擴充過的 Room 守衛切法:運算式本體配到右大括號、反引號名找得到並從原文取名、5 萬個註記行 5 秒內;
    Room 的 DAO 擷取只有 withTransaction 那種運算式本體變成整個區塊;_rg_split_args 預設把 <> 當括號;_strip_c_comments 既有輸出不變。
    翻紅釘:_rg_expr_end 改回只到行尾、宣告比對不限長、反引號宣告拿掉、angle 預設改 False → 紅。"""
    import time as _time
    m = _tqg_module()
    kt = ("class T {\n"
          "    @Test fun a() = runTest(UnconfinedTestDispatcher()) {\n        assertEquals(1, f())\n    }\n"
          "    @Test fun b() =\n        runTest {\n            assertEquals(2, g())\n        }\n"
          "    @Test fun `回傳 (3) 個`() { assertEquals(3, h()) }\n"
          "    @Test fun d() { }\n}\n")
    got = m._rg_methods(m._rg_strip(kt), False, kinds=frozenset(("Test",)))
    check("S16 四支測試都找到", len(got) == 4, got)
    if len(got) == 4:
        check("S16 = runTest(d) { … } 配到右大括號", got[0][1:3] == (2, 4), got[0])
        check("S16 = 換行接 runTest { 配到右大括號", got[1][1:3] == (5, 8), got[1])
        check("S16 反引號名的那支找得到(剝過字串後名稱回空字串)", got[2][0] == "" and got[2][1] == 9, got[2])
    fns, _ok = m._tg_functions(kt, False)
    check("S16 反引號名從原文取得完整名稱", any("回傳 (3) 個" in k for k in fns), list(fns))
    s = "class A {\n" + "@A\nval x = 1\n" * 50000 + "}\n"
    t0 = _time.monotonic()
    m._rg_methods(m._rg_strip(s), False, kinds=frozenset(("Test",)))
    check("S16 「@A 換行 val x = 1」重複 5 萬次 5 秒內切完", _time.monotonic() - t0 < 5, _time.monotonic() - t0)
    room = ('@Dao\ninterface D {\n    @Query("SELECT 1")\n    fun get(a: Int): List<T>\n    @Transaction\n'
            '    open fun x() = db.withTransaction {\n        put(1)\n    }\n    @Insert\n    suspend fun put(t: T)\n}')
    check("S16 Room DAO 擷取:只有 withTransaction 運算式本體變成整個區塊",
          m._rg_methods(m._rg_strip(room), False) == [("get", 3, 4, False), ("x", 5, 8, True), ("put", 9, 10, False)],
          m._rg_methods(m._rg_strip(room), False))
    check("S16 _rg_split_args 預設把 <> 當括號", m._rg_split_args("Map<A, B>, c") == ["Map<A, B>", "c"], m._rg_split_args("Map<A, B>, c"))
    check("S16 angle=False 不把 <> 當括號", m._rg_split_args("a > b, c < d", angle=False) == ["a > b", "c < d"],
          m._rg_split_args("a > b, c < d", angle=False))
    src = 'val a = "x // y" // 註解\n/* 多\n行 */ val b = 1\n'
    check("S16 _strip_c_comments 預設輸出不變", m._strip_c_comments(src) == 'val a = "x // y" \n val b = 1\n', repr(m._strip_c_comments(src)))
    check("S16 _strip_c_comments 清空字串與保留換行不變",
          m._strip_c_comments(src, blank_strings=True, keep_newlines=True) == 'val a = "" \n\n val b = 1\n',
          repr(m._strip_c_comments(src, blank_strings=True, keep_newlines=True)))
    kl = m._strip_c_comments(src, blank_strings=True, keep_length=True)
    check("S16 keep_length 位置跟原文一一對應", len(kl) == len(src) and kl.count("\n") == src.count("\n") and kl.index("val b") == src.index("val b"),
          repr(kl))
    # 代碼審 r2:類別本體判斷認 @Inject constructor 與巢狀泛型;括號兩支實作在隨機輸入上給一樣的配對
    for label, src2 in (("@Inject constructor", "class FooTest @Inject constructor(private val a: A) {\n    @Test fun t() { assertEquals(1, f()) }\n}\n"),
                        ("巢狀泛型", "class FooTest<T : List<String>>(val x: T) {\n    @Test fun t() { assertEquals(1, f()) }\n}\n")):
        keys = list(m._tg_functions(src2, False)[0])
        check(f"S16 r2 {label} 的類別路徑還在", keys == ["FooTest.t"], keys)
    # 代碼審 r3:父型別寫在下一行(Kotlin 的 `:`、Java 的 extends)、建構子參數跨行,類別路徑照樣在
    for label, src3 in (("父型別換行", "class FooTest\n    : BaseTest() {\n    @Test fun t() { assertEquals(1, f()) }\n}\n"),
                        ("建構子跨行再接父型別", "class FooTest(\n    val a: A,\n)\n    : Base() {\n    @Test fun t() { assertEquals(1, f()) }\n}\n"),
                        ("Java extends 換行", "public class FooTest\n    extends Base {\n    @Test public void t() { assertEquals(1, f()); }\n}\n")):
        keys = list(m._tg_functions(src3, "Java" in label)[0])
        check(f"S16 r3 {label} 的類別路徑還在", keys == ["FooTest.t"], keys)
    import random as _rnd
    rng = _rnd.Random(7)
    bad = []
    for _k in range(300):
        txt = "".join(rng.choice("({[]})ab ") for _ in range(rng.randint(1, 60)))
        bm = m._rg_bracket_map(txt)
        for i, ch in enumerate(txt):
            if ch in "([{" and i in bm and m._rg_balanced(txt, i) != bm[i]:
                bad.append((txt, i))
    check("S16 r2 _rg_bracket_map 與 _rg_balanced 在 300 組隨機字串上配對一致", not bad, bad[:3])

    # 代碼審 r4:父型別一行接一行(行尾逗號)也接著看
    src4 = "class FooTest : Base(),\n    Other {\n    @Test fun t() { assertEquals(1, f()) }\n}\n"
    keys4 = list(m._tg_functions(src4, False)[0])
    check("S16 r4 父型別行尾逗號換行的類別路徑還在", keys4 == ["FooTest.t"], keys4)

    # 代碼審 r5:行尾逗號或冒號後面接長註解、行尾空白、空行、註解行,CRLF 換行,類別路徑都還在
    shapes = {
        "長註解": "class FooTest : Base(),   // " + "說明" * 40 + "\n    Other {\n",
        "行尾空白": "class FooTest : Base()," + " " * 80 + "\n    Other {\n",
        "冒號換行": "class FooTest :\n    Base() {\n",
        "冒號接空行與註解行": "class FooTest :\n\n    // legacy\n    Base() {\n",
        "CRLF 空行": "class FooTest\r\n\r\n{\r\n",
        "CRLF 冒號": "class FooTest :\r\n    Base() {\r\n",
    }
    for nm, head in shapes.items():
        k5 = list(m._tg_functions(head + "    @Test fun t() { assertEquals(1, f()) }\n}\n", False)[0])
        check(f"S16 r5 {nm}:類別路徑還在", k5 == ["FooTest.t"], k5)
    # 代碼審 r5:buildSrc、build-logic 底下的測試仍是測試檔(只有它們的正式程式與建置腳本不歸類)
    for pth in ("buildSrc/src/test/kotlin/FooTest.kt", "build-logic/convention/src/test/kotlin/FooTest.kt"):
        check(f"S16 r5 {pth} 是測試檔", m._tg_kind(pth) == "test", m._tg_kind(pth))

    # 代碼審 r6:行尾逗號後是 FF、VT、全形空白也算空白;測試宣告的泛型巢狀(fun <T : List<Int>> t())也找得到名字
    for nm, ws in (("FF", "\f"), ("VT", "\v"), ("全形空白", "　")):
        k6 = list(m._tg_functions("class FooTest : Base()," + ws + "\n    Other {\n    @Test fun t() { assertEquals(1, f()) }\n}\n", False)[0])
        check(f"S16 r6 行尾逗號後接 {nm}:類別路徑還在", k6 == ["FooTest.t"], k6)
    k7 = list(m._tg_functions("class A {\n    @Test fun <T : List<Int>> t() { assertEquals(1, f()) }\n}\n", False)[0])
    check("S16 r6 泛型巢狀的測試宣告找得到名字", k7 == ["A.t"], k7)

    # 代碼審 r7:換行後第一個非空白字也認全部空白字(全形空白、FF 在下一行開頭)
    for nm, ws in (("全形空白", "　"), ("FF", "\f")):
        k8 = list(m._tg_functions("class FooTest\n" + ws + "{\n    @Test fun t() { assertEquals(1, f()) }\n}\n", False)[0])
        check(f"S16 r7 換行後是 {nm} 再接大括號:類別路徑還在", k8 == ["FooTest.t"], k8)


# ── 作弊比對接進新增告警閘(Projects/Android測試防竄改檢查_計劃 S12–S15)──────────────────────────
def _tqg_gate_repo(config=None):
    """推送前判定用的暫存專案:main 上有一支測試、docs/t-knowledge(治理帳才寫得進去),切到 feat 還沒改 → (root, commit 函式)。"""
    import json as _j
    root = Path(tempfile.mkdtemp(prefix="gctl-tqgg-"))
    _e2e_tgit(root, "init", "-q")
    files = {_TQG_T: _tqg_kt("    @Test\n    fun a() { assertEquals(1, f()) }\n", "    @Test\n    fun b() { assertEquals(2, g()) }\n"),
             "docs/t-knowledge/.keep": ""}
    if config is not None:
        files[".lumos/config.json"] = _j.dumps(config)

    def commit(tree):
        for p, body in tree.items():
            f = root / p
            if body is None:
                if f.exists():
                    f.unlink()
                continue
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(body, encoding="utf-8")
        _e2e_tgit(root, "add", "-A")
        _e2e_tgit(root, "commit", "-qm", "c", "--allow-empty")
        return _e2e_tgit(root, "rev-parse", "HEAD").strip()
    commit(files)
    _e2e_tgit(root, "branch", "-M", "main")
    _e2e_tgit(root, "checkout", "-qb", "feat")
    return root, commit



def _tqg_ignore(root, commit, n=1):
    """在測試檔替前 n 支測試加 @Ignore 並提交 → 新提交。"""
    names = "ab"[:n]
    body = [("    @Ignore\n" if x in names else "") + f"    @Test\n    fun {x}() {{ assertEquals({i + 1}, f()) }}\n" for i, x in enumerate("ab")]
    return commit({_TQG_T: _tqg_kt(*body)})


def _tqg_ledger(root, kind=None):
    import json as _j
    p = root / "docs" / ".governance-log.jsonl"
    rows = [_j.loads(ln) for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip().startswith("{")] if p.is_file() else []
    return [r for r in rows if r.get("gate") == "lint-new" and (kind is None or r.get("kind") == kind)]


def _tqg_verdict(root, rng, env=None):
    """在同一個程序裡跑判定(環境變數暫時改、跑完還原)→ out。"""
    import os
    m = _tqg_module()
    saved = {k: os.environ.get(k) for k in ("LUMOS_SKIP_LINT_NEW", *(env or {}))}
    os.environ.pop("LUMOS_SKIP_LINT_NEW", None)
    os.environ.update(env or {})
    try:
        return m._lint_new_verdict(root, rng)
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def _tqg_step(root, rng, env=None):
    """跑代碼審檢查那一步(會寫帳)→ (擋下 dict 或 None, 那一步存下的判定)。"""
    import os
    m = _tqg_module()
    saved = {k: os.environ.get(k) for k in ("LUMOS_SKIP_LINT_NEW", *(env or {}))}
    os.environ.pop("LUMOS_SKIP_LINT_NEW", None)
    os.environ.update(env or {})
    try:
        blk = m._codeloop_lint_new_step(root, rng, "standard")
        return blk, m._codeloop_guard_verdict.last_lint_new
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def _tqg_say(fn, *a):
    """抓某支印訊息函式的 stdout+stderr。"""
    import contextlib
    import io
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        fn(*a)
    return buf.getvalue()


def t_lint_new_includes_test_guard():
    """[S12] 作弊候選算進新增告警並擋下(沒宣告檢查工具也一樣);放行後不再擋;沒碰到五類檔不跑;最多印 50 條;放行檔壞掉擋下不給放行指令。
    翻紅釘:guard_new 沒併進 new、no-config 早退先於比對、放行檔壞掉照舊自動放行、印法照舊 8 條 → 紅。"""
    import json as _j
    m = _tqg_module()
    root, commit = _tqg_gate_repo()
    mb = _e2e_tgit(root, "rev-parse", "main").strip()
    check("★前置★ 專案沒宣告任何檢查工具", not (root / ".lumos" / "lint.json").exists() and not (root / ".lumos" / "lint-deps.json").exists(), "")
    # 沒碰到五類檔:比對不讀任何檔內容(放在分支最前面:比對從跟主線的分岔點起算,後面的改動會算進來)
    h0 = commit({"README.md": "x\n"})
    called = []
    real = m._tg_read
    m._tg_read = lambda *a, **k: called.append(a[3]) or real(*a, **k)
    try:
        lv0 = _tqg_verdict(root, f"{mb}..{h0}")
    finally:
        m._tg_read = real
    check("★前置★ 讀檔那支真的有被換掉", called, called)
    check("S12 改動沒碰到五類檔時不跑比對(不讀任何檔)", all(not x for x in called) and not lv0["blocked"], (called, lv0["status"]))
    h = _tqg_ignore(root, commit)
    lv = _tqg_verdict(root, f"{mb}..{h}")
    tq = [c for c in lv["new"] if c["rule"].startswith("tq/")]
    check("S12 作弊候選算進新增告警並擋下", lv["blocked"] and [c["rule"] for c in tq] == ["tq/skip-added"], (lv["status"], lv["reason"], lv["new"]))
    say = _tqg_say(m._cl_say_lint_block, lv["reason"], {"lint_new": lv}, "feat", h)
    check("S12 擋下訊息印規則、該確認什麼與填好規則和檔名的放行指令",
          "tq/skip-added" in say and "該確認:" in say and f"lumos lint-waive {tq[0]['key']} --rule tq/skip-added --file {_TQG_T}" in say, say[-600:])
    r = _tqg_waive(root, tq[0]["key"], "確認是暫時關掉的實驗性測試", "tq/skip-added", _TQG_T)
    check("★前置★ 放行指令成功", r.returncode == 0, r.stderr[-300:])
    lv2 = _tqg_verdict(root, f"{mb}..{h}")
    check("S12 放行後同一條不再擋", not lv2["blocked"] and lv2["waived"] == 1, (lv2["status"], lv2["new"]))
    # 60 條候選:擋下訊息最多印 50 條,超過寫列出全部的指令
    many = {f"app/src/test/java/x/M{i}Test.kt": "package x\nclass M%dTest {\n    @Test fun a() { assertEquals(1, f()) }\n}\n" % i for i in range(60)}
    b4 = commit(many)
    h4 = commit({k: v.replace("    @Test", "    @Ignore\n    @Test") for k, v in many.items()})
    lv4 = _tqg_verdict(root, f"{b4}..{h4}")
    say = _tqg_say(m._cl_say_lint_block, lv4["reason"], {"lint_new": lv4}, "feat", h4)
    check("★前置★ 60 條候選都算進來", len(lv4["new"]) == 60, len(lv4["new"]))
    check("S12 擋下訊息最多印 50 條候選", say.count("該確認:") == 50 and say.count("lumos lint-waive ") == 50, say.count("該確認:"))
    check("S12 超過 50 條印另有幾條與列出全部的指令", "另有 10 條" in say and f"lumos test-guard --diff {b4}..{h4} --json" in say, say[-400:])
    # 放行檔讀不了而有候選:擋下、說先修放行檔、不印放行指令、不記自動放行
    (root / ".lumos").mkdir(exist_ok=True)
    (root / ".lumos" / "lint-waivers.json").write_text("{壞掉", encoding="utf-8")
    h5 = _tqg_ignore(root, commit, n=2)
    blk, lv5 = _tqg_step(root, f"{mb}..{h5}")
    say = _tqg_say(m._cl_say_lint_block, lv5["reason"], {"lint_new": lv5}, "feat", h5)
    check("S12 放行檔讀不了而有候選時擋下", blk is not None and lv5["blocked"] and "先修好" in lv5["reason"], (lv5["status"], lv5["reason"]))
    check("S12 那時不印放行指令", "lumos lint-waive " not in say and "先修好它" in say, say[-400:])
    check("S12 那時不記自動放行", not lv5["autopass"] and not _tqg_ledger(root, "fail-open"), _tqg_ledger(root))
    # 宣告了檢查工具時,檢查工具那一半讀到壞掉的放行檔會走自動放行;有作弊候選時要改成擋下、不記自動放行
    r2, c2 = _tqg_gate_repo()
    helper = Path(tempfile.mkdtemp(prefix="gctl-tqgg-lint-"))
    _lng_declare(r2, [_lng_fake_linter(helper, "fake.py", [["NEVER_MATCHES", "R1", "x"]])], ext="kt")
    A = "app/src/main/java/x/A.kt"
    c2({".lumos/lint.json": (r2 / ".lumos" / "lint.json").read_text(encoding="utf-8"), A: "package x\nfun a() = 1\n"})
    mb2 = _e2e_tgit(r2, "rev-parse", "HEAD").strip()
    (r2 / ".lumos" / "lint-waivers.json").write_text("{壞掉", encoding="utf-8")
    h6 = c2({A: "package x\nfun a() = 2\n"})
    lv6 = _tqg_verdict(r2, f"{mb2}..{h6}")
    check("★前置★ 宣告了檢查工具、沒有作弊候選時,壞掉的放行檔照舊走自動放行", lv6["autopass"] and not lv6["blocked"], (lv6["status"], lv6["reason"]))
    h7 = _tqg_ignore(r2, c2)
    lv7 = _tqg_verdict(r2, f"{mb2}..{h7}")
    check("S12 宣告了檢查工具、有作弊候選而放行檔壞掉時擋下且不記自動放行", lv7["blocked"] and not lv7["autopass"], (lv7["status"], lv7["autopass"]))

    # 代碼審 r1:比對花掉的時間不算進檢查命令的預算(調小預算的專案不會因此被判「時間預算沒跑到」)
    import json as _j2
    import time as _t2
    r3, c3 = _tqg_gate_repo({"lint_new": {"budget_sec": 32, "per_cmd_floor_sec": 30}})
    helper3 = Path(tempfile.mkdtemp(prefix="gctl-tqgg-lint3-"))
    _lng_declare(r3, [_lng_fake_linter(helper3, "fake.py", [["NEVER_MATCHES", "R1", "x"]])], ext="kt")
    A3 = "app/src/main/java/x/A.kt"
    c3({".lumos/lint.json": (r3 / ".lumos" / "lint.json").read_text(encoding="utf-8"), A3: "package x\nfun a() = 1\n"})
    mb3 = _e2e_tgit(r3, "rev-parse", "HEAD").strip()
    h3 = c3({A3: "package x\nfun a() = 2\n"})
    real_guard = m._lint_new_guard
    m._lint_new_guard = lambda *a, **k: (_t2.sleep(3), real_guard(*a, **k))[1]
    try:
        blk, lv8 = _tqg_step(r3, f"{mb3}..{h3}")
    finally:
        m._lint_new_guard = real_guard
    check("★前置★ 檢查命令真的有跑到(不是早退)", lv8.get("tools_ran") is True, lv8.get("status"))
    check("S12 r1 比對花的時間不讓檢查命令被判成時間預算沒跑到", blk is None and lv8["ran"], (lv8["status"], lv8["reason"], lv8["undone"]))

    # 放行檔壞掉時「接下來」給一條獨立的檢查指令
    say5 = _tqg_say(m._cl_say_lint_block, lv5["reason"], {"lint_new": lv5}, "feat", h5)
    check("S12 r1 放行檔壞掉時印一條獨立的檢查指令", "\n    python3 -m json.tool .lumos/lint-waivers.json" in say5, say5[-300:])


def _tqg_waive(root, key, note, rule, file_rel, tty="/nonexistent-tty", answer=None):
    """跑 lumos lint-waive(標準輸入接 /dev/null;tty 給虛擬終端時先餵 answer)。"""
    import subprocess as sp
    return sp.run([sys.executable, GRAPHCTL, "lint-waive", key, "--note", note, "--rule", rule, "--file", file_rel, "--repo", str(root)],
                  capture_output=True, text=True, cwd=str(root), stdin=sp.DEVNULL, env=_e2e_isolated_env(_e2eg_env({"LUMOS_TTY": tty})))


def t_lint_new_test_guard_failure_blocks():
    """[S13] 比對工具出例外或逾時記成沒跑完並擋(不走 fail-open)、訊息寫作弊比對沒跑完並印單次出口;warn 時比對出錯照樣印;
    空樹起點又找不到主線只印不擋並記 no-baseline;沒宣告檢查工具時範圍算不出來不算自動放行;自動放行帳與放行小結寫的是檢查工具
    跑不動的原因(不是擋下理由);環境變數跳過時比對出錯也記一筆 skipped-env;帳由 _codeloop_lint_new_step 寫,判定函式只回傳。
    翻紅釘:_lint_new_guard 不包例外、no_baseline 照擋、判定函式自己寫帳、自動放行原因換回 reason、關閘時出錯不記帳 → 紅。"""
    m = _tqg_module()
    root, commit = _tqg_gate_repo()
    mb = _e2e_tgit(root, "rev-parse", "main").strip()
    h = commit({"README.md": "x\n"})
    real = m._tg_analyze
    for label, exc in (("例外", RuntimeError("壞了")), ("逾時", TimeoutError("超過"))):
        def boom(*a, **k):
            raise exc
        m._tg_analyze = boom
        try:
            blk, lv = _tqg_step(root, f"{mb}..{h}")
        finally:
            m._tg_analyze = real
        check(f"S13 比對{label}時記成沒跑完並擋", blk is not None and lv["blocked"] and any(u["kind"] == "guard" for u in lv["undone"]),
              (lv["status"], lv["reason"]))
        say = _tqg_say(m._cl_say_lint_block, lv["reason"], {"lint_new": lv}, "feat", h)
        check(f"S13 {label}的擋下訊息寫作弊比對沒跑完、不寫時間預算", "作弊比對沒跑完" in say and "時間預算" not in say, say[-300:])
        check(f"S13 {label}不走 fail-open", not _tqg_ledger(root, "fail-open"), _tqg_ledger(root))
        if label == "逾時":
            check("S13 逾時的擋下理由講超過截止時間,不說成比對工具出錯", "超過截止時間" in lv["reason"] and "出錯" not in lv["reason"], lv["reason"])
    # 空樹起點又找不到主線:只印不擋、記 no-baseline
    r2 = Path(tempfile.mkdtemp(prefix="gctl-tqgg-nb-"))
    _e2e_tgit(r2, "init", "-q")
    (r2 / "docs" / "t-knowledge").mkdir(parents=True)
    (r2 / "docs" / "t-knowledge" / ".keep").write_text("", encoding="utf-8")
    (r2 / "app/src/test/java/x").mkdir(parents=True)
    (r2 / _TQG_T).write_text(_tqg_kt("    @Ignore\n    @Test\n    fun a() { assertEquals(1, f()) }\n"), encoding="utf-8")
    _e2e_tgit(r2, "add", "-A")
    _e2e_tgit(r2, "commit", "-qm", "first")
    _e2e_tgit(r2, "branch", "-M", "work")
    tip = _e2e_tgit(r2, "rev-parse", "HEAD").strip()
    rng = f"{m._EMPTY_TREE_SHA}..{tip}"
    lv = _tqg_verdict(r2, rng)
    check("★前置★ 空樹起點時比對真的跑了、有候選", lv["guard"] and lv["guard"]["no_baseline"] and lv["guard"]["cands"], lv["guard"])
    check("S13 空樹起點找不到主線:不擋", not lv["blocked"], (lv["status"], lv["reason"]))
    check("S13 判定函式只回傳、不自己寫帳", not _tqg_ledger(r2) and ("no-baseline" in [k for k, _n in lv["events"]]), lv["events"])
    blk, lv = _tqg_step(r2, rng)
    check("S13 no-baseline 帳由代碼審檢查那一步寫", blk is None and len(_tqg_ledger(r2, "no-baseline")) == 1, _tqg_ledger(r2))
    m._codeloop_guard_verdict.last_lint_new = lv
    say = _tqg_say(m._cl_say_ok_extras, None)
    check("S13 只印不擋的候選每行以「提醒:」開頭", "提醒:作弊比對找不到主線分岔點" in say and f"提醒:{_TQG_T}:" in say, say[-400:])

    # 代碼審 r1:擋下訊息印單次出口;warn 時比對出錯也要看得到;沒宣告檢查工具時範圍算不出來不算自動放行;擋下時的自動放行帳寫真正的原因
    m._tg_analyze = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("壞了"))
    try:
        blk, lv = _tqg_step(root, f"{mb}..{h}")
        say = _tqg_say(m._cl_say_lint_block, lv["reason"], {"lint_new": lv}, "feat", h)
        check("S13 r1 比對壞了時印單次出口", "LUMOS_SKIP_LINT_NEW=1 git push" in say, say[-300:])
        rw, cw = _tqg_gate_repo({"lint_new": {"gate": "warn"}})
        mbw = _e2e_tgit(rw, "rev-parse", "main").strip()
        hw = cw({"README.md": "x\n"})
        blk, lvw = _tqg_step(rw, f"{mbw}..{hw}")
        m._codeloop_guard_verdict.last_lint_new = lvw
        sayw = _tqg_say(m._cl_say_ok_extras, None)
        check("S13 r1 warn 時比對出錯印「提醒:作弊比對沒跑完」", "提醒:作弊比對沒跑完" in sayw, sayw[-300:])
    finally:
        m._tg_analyze = real
    rn, cn = _tqg_gate_repo()
    hn = cn({"README.md": "x\n"})
    lvn = _tqg_verdict(rn, "a" * 40 + f"..{hn}")
    check("S13 r1 沒宣告檢查工具、範圍起點本機沒有:不算自動放行", not lvn["autopass"] and lvn["status"] == "no-config", (lvn["status"], lvn["autopass"]))
    rd, cd = _tqg_gate_repo()
    (rd / ".lumos").mkdir(exist_ok=True)
    (rd / ".lumos" / "lint.json").write_text('{"kt": ["true {LINT_FILES} {LINT_SARIF_OUT}"]}', encoding="utf-8")
    (rd / ".lumos" / "lint-deps.json").write_text("{壞", encoding="utf-8")
    cd({".lumos/lint.json": (rd / ".lumos" / "lint.json").read_text(encoding="utf-8"), ".lumos/lint-deps.json": "{壞"})
    mbd = _e2e_tgit(rd, "rev-parse", "HEAD").strip()
    _tqg_ignore(rd, cd)
    hd = cd({"app/src/main/java/x/A.kt": "package x\nfun a() = 1\n"})   # 正式程式檔也改,檢查工具那一半才走得到讀依賴宣告那一步
    blk, lvd = _tqg_step(rd, f"{mbd}..{hd}")
    fo = _tqg_ledger(rd, "fail-open")
    check("★前置★ 這個樣本既擋下又走自動放行", blk is not None and fo, (lvd["status"], fo))
    check("S13 r1 自動放行帳寫的是檢查工具跑不動的原因,不是擋下理由", fo and "作弊候選" not in str(fo[-1].get("note")), fo)

    # 代碼審 r2:環境變數跳過時比對出錯也留一筆帳
    m._tg_analyze = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("壞了"))
    try:
        lvs = _tqg_verdict(root, f"{mb}..{h}", env={"LUMOS_SKIP_LINT_NEW": "1"})
    finally:
        m._tg_analyze = real
    check("S13 r2 環境變數跳過、比對出錯:也記一筆 skipped-env", [k for k, _n in lvs["events"]] == ["skipped-env"], lvs["events"])
    # 放行小結印自動放行的真正原因
    m._codeloop_guard_verdict.last_lint_new = dict(lvd, status="env-unavailable", blocked=False)
    sayd = _tqg_say(m._cl_say_ok_extras, None)
    check("S13 r2 放行小結印的是檢查工具跑不動的原因", "自動放行並記帳(" in sayd and "作弊候選" not in sayd.split("自動放行並記帳(")[1].split(")")[0], sayd[-300:])

    # 代碼審 r3:設定 off 時比對出錯也留帳;環境變數只認 1(設成 0 或 false 不關閘);git 讀不出內容記成沒跑完,不是可放行的「讀不出來」
    ro, co = _tqg_gate_repo({"lint_new": {"gate": "off"}})
    mbo = _e2e_tgit(ro, "rev-parse", "main").strip()
    ho = co({"README.md": "x\n"})
    m._tg_analyze = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("壞了"))
    try:
        lvo = _tqg_verdict(ro, f"{mbo}..{ho}")
    finally:
        m._tg_analyze = real
    check("S13 r3 設定 off、比對出錯:也記一筆 skipped", [k for k, _n in lvo["events"]] == ["skipped"], lvo["events"])
    h0 = _tqg_ignore(root, commit)
    for val in ("0", "false"):
        lv0 = _tqg_verdict(root, f"{mb}..{h0}", env={"LUMOS_SKIP_LINT_NEW": val})
        check(f"S13 r3 LUMOS_SKIP_LINT_NEW={val} 不關閘", lv0["status"] != "off" and lv0["blocked"], (lv0["status"], lv0["blocked"]))
    real_blobs = m._nodehome_cat_blobs_capped
    m._nodehome_cat_blobs_capped = lambda *a, **k: None       # 批次讀內容那一步逾時或 git 失敗
    try:
        c5, e5 = m._tg_analyze(root, mb, h0)
    finally:
        m._nodehome_cat_blobs_capped = real_blobs
    check("S13 r3 git 讀不出內容:回錯誤(記成沒跑完),不列成可放行的 tq/unreadable", c5 is None and e5, (c5, e5))
    # 自動放行的原因跟說明是同一句(範圍算不出來、專案有宣告檢查工具)
    ra, ca = _tqg_gate_repo()
    (ra / ".lumos").mkdir(exist_ok=True)
    (ra / ".lumos" / "lint.json").write_text('{"kt": ["true {LINT_FILES} {LINT_SARIF_OUT}"]}', encoding="utf-8")
    ha = ca({".lumos/lint.json": (ra / ".lumos" / "lint.json").read_text(encoding="utf-8")})
    lva = _tqg_verdict(ra, "a" * 40 + f"..{ha}")
    check("★前置★ 這個樣本走自動放行", lva["status"] == "env-unavailable" and lva["autopass"], (lva["status"], lva["autopass"]))
    check("S13 r3 自動放行的原因有寫、跟說明是同一句", lva["autopass_reason"] and lva["autopass_reason"] == lva["reason"], (lva["autopass_reason"], lva["reason"]))
    # 代碼審 r4:另外三個自動放行出口也各寫原因(依賴宣告壞掉、放行檔壞掉、git 算不出改動清單)
    check("S13 r4 依賴宣告壞掉:自動放行的原因寫依賴宣告", "lint-deps" in (lvd.get("autopass_reason") or ""), lvd.get("autopass_reason"))
    rw2, cw2 = _tqg_gate_repo()
    (rw2 / ".lumos").mkdir(exist_ok=True)
    (rw2 / ".lumos" / "lint.json").write_text('{"kt": ["true {LINT_FILES} {LINT_SARIF_OUT}"]}', encoding="utf-8")
    mbw2 = cw2({".lumos/lint.json": (rw2 / ".lumos" / "lint.json").read_text(encoding="utf-8")})
    (rw2 / ".lumos" / "lint-waivers.json").write_text("{壞", encoding="utf-8")
    hw2 = cw2({".lumos/lint-waivers.json": "{壞", "app/src/main/java/x/A.kt": "package x\nfun a() = 1\n"})
    lvw2 = _tqg_verdict(rw2, f"{mbw2}..{hw2}")
    check("S13 r4 放行檔壞掉、沒有作弊候選:自動放行的原因寫放行檔", lvw2["autopass"] and "放行檔" in (lvw2.get("autopass_reason") or ""),
          (lvw2["status"], lvw2.get("autopass_reason")))
    real_cf = m._lint_new_changed_files
    m._lint_new_changed_files = lambda *a, **k: ([], "git 算不出改動清單(測試注入)")
    try:
        lvc = _tqg_verdict(rw2, f"{mbw2}..{hw2}")
    finally:
        m._lint_new_changed_files = real_cf
    check("S13 r4 git 算不出改動清單:自動放行的原因寫那一句", lvc.get("autopass_reason") == "git 算不出改動清單(測試注入)", (lvc["status"], lvc.get("autopass_reason")))


def t_lint_new_warn_off_and_relax():
    """[S14] warn 逐條「提醒:」印、有候選記 warned;off 與環境變數跳過時比對照跑、有候選(或比對出錯,見 S13)才記帳;推送範圍本身放寬
    照起點判、記 relax-deferred(新分支首推的空樹起點改用主線分岔點那一版);沒有主線的新 repo 第一次推送照工作目錄判;
    只在工作目錄改照工作目錄。翻紅釘:off 早退不跑比對、放寬偵測拿掉、空樹起點不換分岔點、warn 小結不印逐條 → 紅。"""
    import json as _j
    m = _tqg_module()
    # warn
    root, commit = _tqg_gate_repo({"lint_new": {"gate": "warn"}})
    mb = _e2e_tgit(root, "rev-parse", "main").strip()
    h = _tqg_ignore(root, commit)
    blk, lv = _tqg_step(root, f"{mb}..{h}")
    check("S14 warn 不擋", blk is None and lv["status"] == "warn" and lv["new"], (lv["status"], lv["reason"]))
    say = _tqg_say(m._cl_say_ok_extras, None)
    check("S14 warn 逐條以「提醒:」開頭印出", f"  提醒:{_TQG_T}:" in say and "[tq/skip-added]" in say, say[-400:])
    check("S14 warn 小結寫只報不擋、不說跑了 0 條檢查命令", "提醒:新增告警閘只報不擋,有 1 條" in say and "跑了 0 條" not in say, say[-400:])
    check("S14 warn 有比對候選記一筆 warned", len(_tqg_ledger(root, "warned")) == 1, _tqg_ledger(root))
    # off:比對照跑,有候選才記
    root, commit = _tqg_gate_repo({"lint_new": {"gate": "off"}})
    mb = _e2e_tgit(root, "rev-parse", "main").strip()
    h0 = commit({"README.md": "x\n"})
    blk, lv = _tqg_step(root, f"{mb}..{h0}")
    check("S14 off 沒候選不寫帳", blk is None and lv["status"] == "off" and not _tqg_ledger(root), _tqg_ledger(root))
    h = _tqg_ignore(root, commit)
    blk, lv = _tqg_step(root, f"{mb}..{h}")
    check("S14 off 時比對照樣在背後跑、有候選記一筆 skipped", blk is None and len(_tqg_ledger(root, "skipped")) == 1,
          (lv["events"], _tqg_ledger(root)))
    # 環境變數跳過
    root, commit = _tqg_gate_repo()
    mb = _e2e_tgit(root, "rev-parse", "main").strip()
    h = _tqg_ignore(root, commit)
    blk, lv = _tqg_step(root, f"{mb}..{h}", env={"LUMOS_SKIP_LINT_NEW": "1"})
    check("S14 LUMOS_SKIP_LINT_NEW 時比對照跑、有候選記一筆 skipped-env",
          blk is None and lv["status"] == "off" and len(_tqg_ledger(root, "skipped-env")) == 1, _tqg_ledger(root))
    # 推送範圍本身放寬:照起點判
    root, commit = _tqg_gate_repo()
    mb = _e2e_tgit(root, "rev-parse", "main").strip()
    commit({".lumos/config.json": _j.dumps({"lint_new": {"gate": "warn"}})})
    h = _tqg_ignore(root, commit)
    check("★前置★ 工作目錄的設定已經是 warn", m._lint_new_config(root)["mode"] == "warn", "")
    blk, lv = _tqg_step(root, f"{mb}..{h}")
    check("S14 範圍把閘放寬時照起點的值判(擋)", blk is not None and lv["mode"] == "block", (lv["mode"], lv["status"]))
    check("S14 放寬時印提醒、記一筆 relax-deferred",
          any("放寬" in w for w in lv["warnings"]) and len(_tqg_ledger(root, "relax-deferred")) == 1, (lv["warnings"], _tqg_ledger(root)))
    # 只在工作目錄改:照工作目錄
    root, commit = _tqg_gate_repo()
    mb = _e2e_tgit(root, "rev-parse", "main").strip()
    h = _tqg_ignore(root, commit)
    (root / ".lumos").mkdir(exist_ok=True)
    (root / ".lumos" / "config.json").write_text(_j.dumps({"lint_new": {"gate": "warn"}}), encoding="utf-8")
    blk, lv = _tqg_step(root, f"{mb}..{h}")
    check("S14 只在工作目錄改、沒提交時照工作目錄的值", blk is None and lv["status"] == "warn" and not _tqg_ledger(root, "relax-deferred"),
          (lv["status"], _tqg_ledger(root)))
    # 範圍把閘放寬、但工作目錄已經改回 block:照工作目錄判,不記放寬帳
    root, commit = _tqg_gate_repo()
    mb = _e2e_tgit(root, "rev-parse", "main").strip()
    commit({".lumos/config.json": _j.dumps({"lint_new": {"gate": "off"}})})
    h = _tqg_ignore(root, commit)
    (root / ".lumos" / "config.json").write_text(_j.dumps({"lint_new": {"gate": "block"}}), encoding="utf-8")
    blk, lv = _tqg_step(root, f"{mb}..{h}")
    check("S14 範圍放寬但工作目錄已經是 block:照 block 擋、不記放寬帳", blk is not None and not _tqg_ledger(root, "relax-deferred"),
          (lv["mode"], _tqg_ledger(root)))
    # 健檢的計數:這幾種新帳各自數得出來
    led = root / "docs" / ".governance-log.jsonl"
    import time as _time
    now = _time.strftime("%Y-%m-%dT%H:%M:%S+08:00")
    led.write_text("".join(_j.dumps({"ts": now, "gate": "lint-new", "kind": k, "hard": False}) + "\n"
                           for k in ("skipped", "skipped-env", "skipped-env", "warned", "relax-deferred", "no-baseline", "waived")),
                   encoding="utf-8")
    check("S14 健檢把 skipped、skipped-env、warned、relax-deferred、no-baseline 各自數出來(waived 不算)",
          m._lint_new_kind_counts(root) == {"skipped": 1, "skipped-env": 2, "warned": 1, "relax-deferred": 1, "no-baseline": 1},
          m._lint_new_kind_counts(root))

    # 代碼審 r1:新分支首推(起點是空樹)時也看得出這次推送放寬了閘;沒有主線的新 repo 照工作目錄判、不記放寬帳
    root, commit = _tqg_gate_repo()
    commit({".lumos/config.json": _j.dumps({"lint_new": {"gate": "off"}})})
    h = _tqg_ignore(root, commit)
    blk, lv = _tqg_step(root, f"{m._EMPTY_TREE_SHA}..{h}")
    check("S14 r1 新分支首推把閘關掉:照主線分岔點那版判(擋)、記 relax-deferred",
          blk is not None and len(_tqg_ledger(root, "relax-deferred")) == 1, (lv["mode"], lv["status"], _tqg_ledger(root)))
    r2 = Path(tempfile.mkdtemp(prefix="gctl-tqgg-new-"))
    _e2e_tgit(r2, "init", "-q")
    (r2 / "docs" / "t-knowledge").mkdir(parents=True)
    (r2 / "docs" / "t-knowledge" / ".keep").write_text("", encoding="utf-8")
    (r2 / ".lumos").mkdir()
    (r2 / ".lumos" / "config.json").write_text(_j.dumps({"lint_new": {"gate": "warn"}}), encoding="utf-8")
    _e2e_tgit(r2, "add", "-A")
    _e2e_tgit(r2, "commit", "-qm", "first")
    _e2e_tgit(r2, "branch", "-M", "work")
    tip2 = _e2e_tgit(r2, "rev-parse", "HEAD").strip()
    blk, lv = _tqg_step(r2, f"{m._EMPTY_TREE_SHA}..{tip2}")
    check("S14 r1 沒有主線的新 repo 第一次推送照工作目錄的 warn 判、不記放寬帳",
          lv["mode"] == "warn" and not _tqg_ledger(r2, "relax-deferred"), (lv["mode"], _tqg_ledger(r2)))


def t_lint_waive_ai_marking():
    """[S15] lint-waive 理由門檻、終端答 y 記 human、答 n 不放、沒終端記 ai;--list 與健檢列出 AI 放的;--ack --all 只在終端確認後標;舊紀錄當人放的。
    翻紅釘:理由門檻改回非空、origin 一律 human、--ack 沒終端也標、舊紀錄沒 origin 當 ai → 紅。"""
    import json as _j
    import os
    import subprocess as sp
    if not hasattr(os, "openpty"):
        raise _SrcOnly("非 POSIX(要 os.openpty 模擬終端機),這段沒驗到")
    root, commit = _tqg_gate_repo()
    wf = root / ".lumos" / "lint-waivers.json"

    def recs():
        return {w["key"]: w for w in _j.loads(wf.read_text(encoding="utf-8"))["waivers"]} if wf.is_file() else {}

    def lw(*a, tty="/nonexistent-tty"):
        return sp.run([sys.executable, GRAPHCTL, "lint-waive", *a, "--repo", str(root)], capture_output=True, text=True, cwd=str(root),
                      stdin=sp.DEVNULL, env=_e2e_isolated_env(_e2eg_env({"LUMOS_TTY": tty})))

    def with_pty(answer, *a):
        master, slave = os.openpty()
        try:
            os.write(master, answer)
            return lw(*a, tty=os.ttyname(slave))
        finally:
            os.close(master)
            os.close(slave)
    check("S15 理由少於 10 個字被拒", lw("k0", "--note", "誤報 誤報").returncode == 2 and not recs(), "")
    check("S15 理由沒有實字被拒", lw("k0", "--note", "。。。。。。。。。。。。").returncode == 2 and not recs(), "")
    r = with_pty(b"n\n", "k1", "--note", "規則誤判了測試夾具的寫法")
    check("S15 終端答 n 不放行、回 1", r.returncode == 1 and "k1" not in recs(), (r.stdout + r.stderr)[-300:])
    r = with_pty(b"y\n", "k1", "--note", "規則誤判了測試夾具的寫法")
    check("S15 終端答 y 記 origin: human", r.returncode == 0 and recs().get("k1", {}).get("origin") == "human", (r.stderr[-300:], recs()))
    r = lw("k2", "--note", "規則誤判了測試夾具的寫法")
    who = os.environ.get("USER") or os.environ.get("USERNAME") or "unknown"
    check("S15 沒有互動終端記 origin: ai、by 照舊記帳號", r.returncode == 0 and recs()["k2"]["origin"] == "ai" and recs()["k2"]["by"] == who,
          recs().get("k2"))
    cur = _j.loads(wf.read_text(encoding="utf-8"))
    cur["waivers"].append({"key": "k3", "rule": "r", "file": "f", "reason": "舊紀錄", "by": "ai", "ts": "2026-01-01T00:00:00"})
    wf.write_text(_j.dumps(cur), encoding="utf-8")
    out = lw("--list").stdout
    check("S15 --list 標出 AI 放的、還沒人看過", "k2" in out and out.count("AI 放的,還沒人看過") == 1, out)
    check("S15 沒有 origin 欄的舊紀錄(by 寫 ai)當人放的", "k3" in out and "k3  f [r] — 舊紀錄\n" in out, out)
    commit({".lumos/lint-waivers.json": wf.read_text(encoding="utf-8")})
    d = _e2e_run(root, "doctor", env=_e2eg_env()).stdout
    check("S15 健檢列出還沒人看過的 AI 放行", "1 條是 AI 放的、還沒人看過" in d, d[-600:])
    m = _tqg_module()
    m._codeloop_guard_verdict.last_lint_new = {"ai_pending": m._lint_waivers_ai_pending(root)}
    say = _tqg_say(m._cl_say_lint_waive_notes)
    check("S15 推送前小結列出還沒人看過的 AI 放行", "提醒:新增告警閘有 1 筆 AI 放行還沒人看過" in say, say)
    r = lw("--ack", "--all")
    check("S15 --ack --all 沒有互動終端拒絕", r.returncode == 1 and recs()["k2"].get("acked") is not True, (r.stderr[-200:], recs()["k2"]))
    r = with_pty(b"y\n", "--ack", "--all")
    check("S15 --ack --all 終端確認後標成看過", r.returncode == 0 and recs()["k2"].get("acked") is True and recs()["k2"].get("acked_by"),
          (r.stdout + r.stderr, recs()["k2"]))
    check("S15 標過之後 --list 不再列", "AI 放的,還沒人看過" not in lw("--list").stdout, "")

    # 代碼審 r1:9 字拒、10 字收;終端在但沒人答(逾時)記 ai;--ack <指紋> 只標那一條;問人時印規則與檔案;健檢列出關閘跳過的次數
    check("S15 r1 去掉空白 9 個字被拒", lw("k5", "--note", "一二三四五六七八九").returncode == 2 and "k5" not in recs(), "")
    check("S15 r1 去掉空白 10 個字收", lw("k5", "--note", "一二三四五六七八九十").returncode == 0 and "k5" in recs(), recs().get("k5"))
    master, slave = os.openpty()
    try:
        r = sp.run([sys.executable, GRAPHCTL, "lint-waive", "k6", "--note", "規則誤判了測試夾具的寫法", "--rule", "tq/skip-added",
                    "--file", "app/src/test/X.kt", "--repo", str(root)], capture_output=True, text=True, cwd=str(root), stdin=sp.DEVNULL,
                   env=_e2e_isolated_env(_e2eg_env({"LUMOS_TTY": os.ttyname(slave), "LUMOS_TTY_TIMEOUT": "1"})))
        import select as _sel
        shown = b""
        while _sel.select([master], [], [], 0.2)[0]:
            shown += os.read(master, 4096)
    finally:
        os.close(master)
        os.close(slave)
    check("S15 r1 終端在但沒人答(逾時)記 origin: ai", r.returncode == 0 and recs().get("k6", {}).get("origin") == "ai", (r.stderr[-200:], recs().get("k6")))
    check("S15 r1 問人時印出規則與檔案", "tq/skip-added" in shown.decode("utf-8", "replace") and "app/src/test/X.kt" in shown.decode("utf-8", "replace"),
          shown[-300:])
    lw("k7", "--note", "規則誤判了測試夾具的寫法")
    r = with_pty(b"y\n", "k7", "--ack")
    check("S15 r1 --ack <指紋> 只標那一條", r.returncode == 0 and recs()["k7"].get("acked") is True and recs()["k6"].get("acked") is not True,
          (r.stderr[-200:], recs()["k6"], recs()["k7"]))
    import time as _tt
    led = root / "docs" / ".governance-log.jsonl"
    led.write_text(led.read_text(encoding="utf-8") if led.is_file() else "", encoding="utf-8")
    with open(led, "a", encoding="utf-8") as fh:
        fh.write(_j.dumps({"ts": _tt.strftime("%Y-%m-%dT%H:%M:%S+08:00"), "gate": "lint-new", "kind": "skipped", "hard": False}) + "\n")
    d = _e2e_run(root, "doctor", "--verbose", env=_e2eg_env()).stdout
    check("S15 r1 健檢列出關閘時作弊比對沒判的次數(有候選或比對出錯)", "設定關掉時作弊比對沒判(有候選或比對出錯) 1 次" in d, d[-600:])

    # 代碼審 r2:問人提示標明規則與檔案是放行指令帶入、未核對;放行時間帶時區
    check("S15 r2 問人提示標明規則與檔案未核對", "未核對" in shown.decode("utf-8", "replace"), shown[-300:])
    import re as _re2
    check("S15 r2 放行紀錄的時間帶時區", _re2.search(r"[+-]\d\d:\d\d$", recs()["k6"].get("ts", "")) is not None, recs()["k6"].get("ts"))

    # 代碼審 r3:--list 印外來文字前清控制字元(理由裡的換行與 ESC 不能偽造一行放行或藏掉「AI 放的」標記)
    lw("k8", "--note", "真的是大型測試資料不是作弊\x1b[8m", "--rule", "tq/skip-added", "--file", "X.kt")
    lw("k9", "--note", "真的是大型測試資料不是作弊\n  cccc3333dddd4444  Other.kt [tq/x] — 假的一筆", "--rule", "tq/skip-added", "--file", "X.kt")
    out = lw("--list").stdout
    check("S15 r3 --list 不帶 ESC、理由裡的換行不切出新的一行", "\x1b" not in out and not any(x.startswith("  cccc3333dddd4444") for x in out.split("\n")), out[-400:])

    # 代碼審 r4:--list 的檔名、規則欄也清控制字元(不只理由)
    lw("k10", "--note", "規則誤判了測試夾具的寫法", "--rule", "tq/skip-added\x1b[8m", "--file", "X.kt\x1b[8m")
    out10 = lw("--list").stdout
    check("S15 r4 --list 的檔名與規則欄不帶 ESC", "\x1b" not in out10, out10[-300:])
