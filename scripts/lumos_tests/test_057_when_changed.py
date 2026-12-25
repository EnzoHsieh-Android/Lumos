# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_057_when_changed:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ═══ 存量漂移守衛 乙:when-changed 綁住的程式本體(Projects/教訓適用範圍與符號改動回頭_計劃)═══

def _wc_fp(text, path, name, raw=None):
    """在工作目錄模式的判定樹上算一個綁定 → 指紋字串、"MISSING"(名稱或檔不在)或 "UNK:原因"(判不了)。走真正的判定樹。"""
    m = _load_lumos_inproc()
    root = Path(tempfile.mkdtemp(prefix="gctl-wc-"))
    f = root / path
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(raw if raw is not None else text.encode("utf-8"))
    tr = m._DriftProbeTree(root, "disk", {path}, m._nodehome_layout([path]), entries=[path])
    v = f"{path}::{name}"
    tr.prefetch([("changed", v)])
    got = tr.changed_now(v)
    if got is not None:
        return got
    return ("UNK:" + tr.changed_why[v]) if v in tr.changed_why else "MISSING"


def _wc_cases(label, path, rows):
    """rows:[(說明, 改前, 改後, 名稱, 應該變不變)];改前改後各算一次指紋比。"""
    for what, a, b, name, want in rows:
        x, y = _wc_fp(a, path, name), _wc_fp(b, path, name)
        ok = (not x.startswith(("UNK", "MISSING")) and not y.startswith(("UNK", "MISSING")) and (x != y) == want)
        check(f"{label} {what}:{'變' if want else '不變'}", ok, (x, y))


def t_when_changed_grammar():
    """[S6] [when-changed:路徑::名稱@指紋] 的文法:合格的收、大寫存小寫、可以先不寫指紋;沒路徑、名稱空、指紋不是 8 個十六進位字、
    跟別的條件寫在同一行都報錯(混寫標 bad、推送不評估、提交時報條件寫錯);RULE 撤除條件不收 when-changed。
    翻紅釘:_REVISIT_PROBE_KEYS 沒加 changed → ①紅;撤除條件改吃預設鍵表 → ③紅;混寫不設 bad → ④紅。"""
    print("t_when_changed_grammar")
    m = _load_lumos_inproc()
    pr = lambda v: m._probe_parse(f"[when-changed:{v}][by:2027-06-30] x")
    for v in ("src/a.kt::f@0123abcd", "src/a.kt::f", "src/a.kt::f@0123ABCD", "@scope/x.kt::f@0123abcd"):
        check(f"①合格:{v}", not pr(v)["errs"] and not pr(v)["bad"], pr(v)["errs"])
    check("①大寫指紋存成小寫", pr("src/a.kt::f@0123ABCD")["conds"] == [("changed", "src/a.kt::f@0123abcd")], pr("src/a.kt::f@0123ABCD"))
    check("①路徑裡的 @ 不當成指紋", m._drift_cond_split("@scope/x.kt::f@0123abcd", "changed") == ("@scope/x.kt", "f")
          and m._drift_changed_fp("@scope/x.kt::f@0123abcd") == "0123abcd", "")
    check("①反斜線路徑轉斜線", pr("src\\a.kt::f")["conds"] == [("changed", "src/a.kt::f")], pr("src\\a.kt::f"))
    for v, why in (("f@0123abcd", "帶路徑"), ("src/a.kt::@0123abcd", "名稱"), ("src/a.kt::f@xyz", "指紋"),
                   ("src/a.kt::f@0123abc", "指紋"), ("../a.kt::f", "路徑"), ("src/a.kt::`f`", "名稱")):
        check(f"②寫錯:{v}", pr(v)["bad"] and any(why in e for e in pr(v)["errs"]), pr(v)["errs"])
    err = m._slot_retire_err("when-changed:src/a.kt::f@0123abcd")
    check("③撤除條件不收 when-changed", err is not None and "不認得的條件鍵" in err, err)
    rl = m._retire_lines("---\nsummary: |-\n  RULE:x [依據:人] [since:2026-12-21] [retire:when-changed:src/a.kt::f@0123abcd]\n---\n")[0]
    check("③撤除條件那條路抽到也是寫錯", rl and rl[0][2]["bad"], rl)
    mix = m._probe_parse("[when-changed:src/a.kt::f@0123abcd][when-file:x][by:2027-06-30] y")
    check("④跟別的條件混寫:bad、說要自己一行", mix["bad"] and any("要自己一行" in e for e in mix["errs"]), mix)
    v = m._ns_revisit_violations("REVISIT:[when-changed:src/a.kt::f@0123abcd][when-file:x][by:2027-06-30] y", "body", True)
    check("④提交時報條件寫錯", [r for r, _f, _x in v] == ["條件寫錯"], v)
    check("⑤合格的提交時不報", m._ns_revisit_violations("REVISIT:[when-changed:src/a.kt::f][by:2027-06-30] y", "body", True) == [], "")
    print("  ✓ t_when_changed_grammar")


def t_when_changed_fp_python():
    """[S7] Python 用語法樹:本體改一行變;改別支、改兩支之間的頂格註解、整段搬深一層不變;多行簽名改最後一行變;
    退回外層變;多行字串常數改內容變;含頂格多行字串的函式搬深一層不變;刪掉時算不在。
    翻紅釘:正規化不減定義行縮排 → 搬深一層那兩條紅;本體範圍用 lineno 到下一個定義 → 頂格註解那條紅。"""
    P = "def f():\n    return 1\n\n# c\n\ndef g():\n    return 0\n"
    H = "def h(\n    a,\n):\n    return 1\n"
    S = 'P = """\n頂格\n"""\n'
    Q = 'def q():\n    return """\n頂格\n"""\n'
    _wc_cases("Python", "src/a.py", [
        ("本體改一行", P, P.replace("return 1", "return 2"), "f", True),
        ("只改另一支", P, P.replace("return 0", "return 9"), "f", False),
        ("只改中間的頂格註解", P, P.replace("# c", "# d"), "f", False),
        ("整段搬進 if True 底下", P, "if True:\n    def f():\n        return 1\n", "f", False),
        ("多行簽名改最後一行", H, H.replace("return 1", "return 2"), "h", True),
        ("一行退回外層", "def f():\n    if x:\n        y()\n", "def f():\n    if x:\n        pass\n    y()\n", "f", True),
        ("多行字串常數改內容", S, S.replace("頂格", "改了"), "P", True),
        ("含頂格多行字串的函式搬深一層", Q, 'if True:\n    def q():\n        return """\n頂格\n"""\n', "q", False),
        ("裝飾器改了", "@a\ndef f():\n    pass\n", "@b\ndef f():\n    pass\n", "f", True),
    ])
    check("Python 刪掉被綁的函式:算不在", _wc_fp("def g():\n    pass\n", "src/a.py", "f") == "MISSING", "")
    check("Python 解析不了:判不了", _wc_fp("def f(:\n", "src/a.py", "f").startswith("UNK:Python 解析不了"), "")
    check("Python 開頭有 BOM 照判", _wc_fp("", "src/a.py", "f", raw=b"\xef\xbb\xbf" + P.encode()) == _wc_fp(P, "src/a.py", "f"), "")
    check("Python CRLF 跟 LF 同指紋", _wc_fp(P.replace("\n", "\r\n"), "src/a.py", "f") == _wc_fp(P, "src/a.py", "f"), "")
    print("  ✓ t_when_changed_fp_python")


def t_when_changed_fp_kotlin():
    """[S8] Kotlin:大括號本體、= 多行本體、= if…else{…} 本體改了變;只改別支不變;data class 後接 class 只改後者不變;
    擴充函式改本體變;= 本體後接 val 與 init 只改那兩個不變;改下一個函式的標註不變;次建構子與型別別名是自己的宣告;
    函式本體裡物件運算式的 run 不被當成宣告。
    翻紅釘:標頭表照借選擇點的(object 一律算類別層)→ 物件運算式那條紅;不收 constructor/typealias → 次建構子那條紅。"""
    K = "fun f(): Int { return 1 }\nfun h() = foo(\n  1\n).also { }\nfun k() = if (c) { 1 } else { 2 }\nfun g() { x() }\n"
    D = "data class A(val x: Int)\nclass B { val y = 1 }\n"
    C = "class A {\n fun f() = 1\n val x = 2\n init { println() }\n}\n"
    T = "fun h() = foo(1)\n\n@Test\nfun g() {}\n"
    Z = "class A {\n fun f() { one() }\n private constructor(x: Int) : this() { two() }\n internal typealias L = List<Int>\n}\n"
    R = "fun run() { prepare() }\nfun other() {\n val r = object : Runnable {\n  override fun run() { println(1) }\n }\n}\n"
    _wc_cases("Kotlin", "src/a.kt", [
        ("大括號本體", K, K.replace("return 1", "return 2"), "f", True),
        ("= 多行本體", K, K.replace("  1\n", "  2\n"), "h", True),
        ("= if…else 本體", K, K.replace("{ 2 }", "{ 3 }"), "k", True),
        ("只改 g(看 f)", K, K.replace("x()", "y()"), "f", False),
        ("只改 g(看 h)", K, K.replace("x()", "y()"), "h", False),
        ("data class 後接 class,只改 B", D, D.replace("y = 1", "y = 2"), "A", False),
        ("擴充函式", "fun String.shout(): String = this.uppercase()\n", "fun String.shout(): String = this.lowercase()\n",
         "shout", True),
        ("只改後面的 val", C, C.replace("x = 2", "x = 3"), "f", False),
        ("只改後面的 init", C, C.replace("println()", "println(1)"), "f", False),
        ("只改下一個函式的標註", T, T.replace("@Test", "@Ignore"), "h", False),
        ("次建構子本體改了(看 f)", Z, Z.replace("two()", "three()"), "f", False),
        ("物件運算式裡的 run 改了(看頂層 run)", R, R.replace("println(1)", "println(2)"), "run", False),
    ])
    check("Kotlin .kts 也認", not _wc_fp(K, "build.gradle.kts", "f").startswith(("UNK", "MISSING")), "")
    print("  ✓ t_when_changed_fp_kotlin")


def t_when_changed_fp_java():
    """[S9] Java:方法本體改了變;呼叫它的各種寫法(敘述、比較、lambda、點號呼叫、new)只改那行不變;多載改其中一個變;
    只改縮排不變、字串裡的空白改了變;本體裡同名區域變數不當宣告;多行參數的方法改本體變;同行帶參數標註取到方法名;
    跨行標註後的方法取到自己;名叫 record 的方法本體裡的呼叫不當宣告。
    翻紅釘:宣告行不限新敘述開頭 → 呼叫那幾條紅;不拿掉標註再取名 → bar 那條紅;record 照收 → 最後一條紅。"""
    J = ("class C {\n int foo(int x) { return x; }\n void bar() { foo(1); }\n boolean b = a > foo(1);\n"
         " Runnable r = () -> foo(1);\n void baz() { x.foo(1); new Foo(1); }\n}\n")
    J2 = J.replace(" void bar()", " int foo(String s) { return 0; }\n void bar()")
    S = 'class C {\n int foo() { return "a  b".length(); }\n}\n'
    N = 'class C {\n String name() { return "a"; }\n void k() {\n  String name = name();\n }\n}\n'
    M = "class C {\n void m(int a,\n       int b) { return; }\n}\n"
    A = ('class C {\n @Test(expected = Foo.class) public void bar() { }\n @RequestMapping(\n  value = "/x",\n  method = GET)\n'
         ' public String foo() { return "a"; }\n void record(Event e) { foo(); }\n}\n')
    _wc_cases("Java", "src/C.java", [
        ("本體", J, J.replace("return x;", "return x+1;"), "foo", True),
        ("只改呼叫的敘述", J, J.replace("void bar() { foo(1); }", "void bar() { foo(2); }"), "foo", False),
        ("只改比較裡的呼叫", J, J.replace("a > foo(1)", "a > foo(2)"), "foo", False),
        ("只改 lambda 裡的呼叫", J, J.replace("() -> foo(1)", "() -> foo(2)"), "foo", False),
        ("只改點號呼叫與 new", J, J.replace("x.foo(1); new Foo(1);", "x.foo(2); new Foo(2);"), "foo", False),
        ("多載改其中一個", J2, J2.replace("return 0;", "return 1;"), "foo", True),
        ("只改縮排", J, J.replace(" int foo", "     int foo"), "foo", False),
        ("字串裡兩個空白改一個", S, S.replace("a  b", "a b"), "foo", True),
        ("本體裡同名區域變數那行(看 name)", N, N.replace("name();", 'name() + "b";'), "name", False),
        ("多行參數的方法", M, M.replace("return;", "a = b;"), "m", True),
        ("跨行標註後的方法", A, A.replace('return "a"', 'return "b"'), "foo", True),
        ("同行帶參數標註的方法", A, A.replace("void bar() { }", "void bar() { x(); }"), "bar", True),
        ("名叫 record 的方法裡的呼叫(看 foo)", A, A.replace("{ foo(); }", "{ foo(); foo(); }"), "foo", False),
    ])
    print("  ✓ t_when_changed_fp_java")


def t_when_changed_fp_csharp():
    """[S10] C#:大括號與 => 本體改了變;只改別的方法、只改呼叫它的 => 本體不變;=> 本體含 lambda 大括號改後半段變;
    record 後接 class 只改後者不變;Allman 大括號;#region 前一行照認;開頭有 BOM 照判;屬性標註與泛型方法取到名稱;
    .rb 與 Big5 判不了;#if 分支各開一個大括號判不了。
    翻紅釘:#region 不換成空白 → 「只改 #region 標題」那條紅(標題行被算進 Foo 的範圍);=> 本體在第一個 } 收 → lambda 那條紅;不跳過泛型 → Get 那條紅。"""
    CS = ("class A {\n int Foo() { return 1; }\n int Bar() => Foo();\n int Sum() => xs.Select(x => { return x; }).Sum();\n"
          " void Other() { }\n}\n")
    RP = "record P(int X);\nclass Q { int z = 1; }\n"
    RG = "class A {\n#region Helpers\n    public void Foo() { }\n#endregion\n}\n"
    HG = 'class A {\n [HttpGet("x")] public IActionResult Foo() { return Ok(); }\n public T Get<T>(int id) { return default; }\n}\n'
    AL = "public class A\n{\n    public void Foo()\n    {\n        X();\n    }\n\n    public void Bar()\n    {\n    }\n}\n"
    _wc_cases("C#", "src/A.cs", [
        ("大括號本體", CS, CS.replace("return 1;", "return 2;"), "Foo", True),
        ("只改呼叫它的 => 本體(看 Foo)", CS, CS.replace("=> Foo();", "=> Foo() + 1;"), "Foo", False),
        ("=> 本體含 lambda 大括號,改後半段", CS, CS.replace(".Sum();", ".Count();"), "Sum", True),
        ("只改另一個方法", CS, CS.replace("void Other() { }", "void Other() { x(); }"), "Foo", False),
        ("record 後接 class,只改 Q", RP, RP.replace("z = 1", "z = 2"), "P", False),
        ("#region 前一行", RG, RG.replace("Foo() { }", "Foo() { Bar(); }"), "Foo", True),
        ("只改 #region 標題(看 Foo)", RG, RG.replace("#region Helpers", "#region Utils"), "Foo", False),
        ("屬性標註後的方法", HG, HG.replace("Ok()", "NotFound()"), "Foo", True),
        ("泛型方法", HG, HG.replace("return default;", "return default(T);"), "Get", True),
        ("Allman 大括號", AL, AL.replace("X();", "Y();"), "Foo", True),
        ("Allman 只改下一個方法", AL, AL.replace("    public void Bar()\n    {\n    }", "    public void Bar()\n    {\n Z();\n    }"),
         "Foo", False),
    ])
    check("C# 開頭有 BOM 照判", _wc_fp("", "src/A.cs", "Foo", raw=b"\xef\xbb\xbf" + RG.encode()) == _wc_fp(RG, "src/A.cs", "Foo"), "")
    check("C# .rb 判不了", _wc_fp("def foo; end\n", "x.rb", "foo").startswith("UNK:這種副檔名"), "")
    check("C# Big5 判不了", "UTF-8" in _wc_fp("", "src/A.cs", "Foo", raw="class A { void Foo() { var s = \"中文\"; } }\n".encode("big5")), "")
    IF = "class A {\n#if DEBUG\n void Foo() {\n#else\n void Foo() {\n#endif\n }\n}\n"
    check("C# #if 分支各開一個大括號:判不了", "不相等" in _wc_fp(IF, "src/A.cs", "Foo"), _wc_fp(IF, "src/A.cs", "Foo"))
    print("  ✓ t_when_changed_fp_csharp")


_WC_GOLDEN = {
    ("src/g.py", 'import x\n\n@deco\ndef alpha(a,\n          b):\n    """說明"""\n    return a + b\n\n\nclass Beta:\n'
                 '    def gamma(self):\n        return 1\n\nDELTA = {\n    "k": 1,\n}\n'): ("alpha", "Beta", "DELTA"),
    ("src/G.kt", "package x\n\nclass Repo(private val api: Api) {\n    fun load(id: Int): Item {\n        return api.get(id)\n    }\n\n"
                 "    fun count() = api.all()\n        .size\n    val cached = load(1)\n\n    companion object {\n        const val TAG = \"r\"\n    }\n}\n\n"
                 "fun String.shout() = uppercase()\n"): ("load", "count", "shout"),
    ("src/G.java", "package x;\n\npublic class Svc {\n    @Override\n    public String toString() {\n        return \"s\";\n    }\n\n"
                   "    private int add(int a,\n                    int b) {\n        return a + b;\n    }\n}\n"): ("toString", "add", "Svc"),
    ("src/G.cs", "namespace X;\n\npublic class Svc\n{\n    [HttpGet(\"a\")]\n    public IActionResult Get()\n    {\n        return Ok();\n"
                 "    }\n\n    public int Twice(int x) => x * 2;\n}\n"): ("Get", "Twice", "Svc"),
}
_WC_GOLDEN_FP = {
    ("src/g.py", "alpha"): "13a56342", ("src/g.py", "Beta"): "b3d4ae42", ("src/g.py", "DELTA"): "6acafb90",
    ("src/G.kt", "load"): "dfa3b033", ("src/G.kt", "count"): "407f257e", ("src/G.kt", "shout"): "216e80c7",
    ("src/G.java", "toString"): "20111263", ("src/G.java", "add"): "ec90b877", ("src/G.java", "Svc"): "a1e7f4af",
    ("src/G.cs", "Get"): "ecd6197d", ("src/G.cs", "Twice"): "772a5d37", ("src/G.cs", "Svc"): "ecc209e8",
}


def t_when_changed_fp_golden():
    """[S14] 四種語言各一份固定樣本,每個綁定名稱的指紋等於寫死的值。借來的層級判法(_kt_sit_levels)、宣告樣式(_KT_SIT_DECL_RE)、
    剝註解(_strip_c_comments)或本案的正規化被別人改了,同一段程式的指紋就會變——這支紅了就把 _CHANGED_FP_VERSION 加一
    (已寫下的指紋全部會被列一次,作者重新定錨),再更新這裡的值。
    翻紅釘:_KT_SIT_DECL_RE 拿掉 val → Kotlin 的 count 那條紅;段落分隔換掉 → 多載以外的全部照算但值變。"""
    print("t_when_changed_fp_golden")
    got = {(p, n): _wc_fp(t, p, n) for (p, t), names in _WC_GOLDEN.items() for n in names}
    bad = {k: v for k, v in got.items() if _WC_GOLDEN_FP.get(k) != v}
    check("每個綁定的指紋等於寫死的值(紅了先升 _CHANGED_FP_VERSION 再更新這裡)", not bad, bad)
    print("  ✓ t_when_changed_fp_golden")


def _wc_line_no(root, name, needle):
    p = root / "docs" / "kg-knowledge" / "Systems" / f"{name}.md"
    return next(i for i, ln in enumerate(p.read_text(encoding="utf-8").split("\n"), 1) if needle in ln)


_WC_PY = "def f():\n    return 1\n\n\ndef g():\n    return 0\n"


def t_when_changed_push_lists_not_blocks():
    """[S11] block 模式下推送改了被綁的函式本體:那一行以種類 changed 只列出、含「只提醒」與補指紋的指令,回傳 0;沒寫指紋也列、
    印出現在的指紋;被綁的檔不是 UTF-8 也只列出;同次推送另一篇 when-file 成立照擋;條件行只有 when-changed 而整段準備失敗時
    以 changed 列出、不擋。
    翻紅釘:changed 那組沒分出來(照既有流程)→ ①③回傳 1;整段準備失敗照回判不了 → ⑤紅。"""
    print("t_when_changed_push_lists_not_blocks")
    fp = _wc_fp(_WC_PY, "src/a.py", "f")
    root = _dr_repo(cfg={"drift_check": {"gate": "block"}})
    _nh_file(root, "src/a.py", _WC_PY)
    _nh_node(root, "Pay", summary="FLOW:a", body=f"REVISIT:[when-changed:src/a.py::f@{fp}][by:2027-06-30] 回頭看退款說明")
    _nh_commit(root, "base")
    b0 = _na_head(root)
    _nh_file(root, "src/a.py", _WC_PY.replace("return 1", "return 2"))
    _nh_commit(root, "改 f")
    rc, out = _dr(root, "check", "--diff", f"{b0}..HEAD")
    check("①改了 f:只列出、含只提醒與 --kind changed、rc0", rc == 0 and "when-changed:src/a.py::f" in out and "只提醒" in out
          and "--kind changed" in out, out[-800:])
    b1 = _na_head(root)
    _nh_file(root, "src/a.py", _WC_PY.replace("return 0", "return 9"))
    _nh_commit(root, "只改 g")
    rc, out = _dr(root, "check", "--diff", f"{b1}..HEAD")
    check("②只改另一支:不列", rc == 0 and "when-changed" not in out, out[-500:])
    root = _dr_repo(cfg={"drift_check": {"gate": "block"}})
    _nh_file(root, "src/a.py", _WC_PY)
    _nh_commit(root, "base")
    b0 = _na_head(root)
    _nh_node(root, "Pay", summary="FLOW:a", body="REVISIT:[when-changed:src/a.py::f][by:2027-06-30] 回頭看退款說明")
    _nh_node(root, "退款_計劃", typ="project", folder="Projects", resp=None, summary="KEY:p",
             body="REVISIT:[when-file:src/b.py][by:2027-06-30] 建了 b 就收尾")
    _nh_file(root, "src/b.py", "y = 1\n")
    _nh_commit(root, "新寫兩條")
    rc, out = _dr(root, "check", "--diff", f"{b0}..HEAD")
    check("③沒寫指紋:列出、印現在的指紋", f"現在是 {fp}" in out, out[-900:])
    check("③同次推送另一篇 when-file 成立:照擋", rc == 1 and "src/b.py" in out, out[-900:])
    root = _dr_repo(cfg={"drift_check": {"gate": "block"}})
    _nh_file(root, "src/a.py", _WC_PY)
    _nh_node(root, "Pay", summary="FLOW:a", body=f"REVISIT:[when-changed:src/a.py::f@{fp}][by:2027-06-30] 回頭看")
    _nh_commit(root, "base")
    b0 = _na_head(root)
    (root / "src" / "a.py").write_bytes("def f():\n    return '中文'\n".encode("big5"))
    _nh_commit(root, "換成 Big5")
    rc, out = _dr(root, "check", "--diff", f"{b0}..HEAD")
    check("④被綁的檔不是 UTF-8:只列出、rc0", rc == 0 and "判不了" in out and "UTF-8" in out and "只提醒" in out, out[-700:])
    m = _load_lumos_inproc()
    root = _dr_repo(cfg={"drift_check": {"gate": "block"}})
    _nh_file(root, "src/a.py", _WC_PY)
    _nh_node(root, "Pay", summary="FLOW:a", body=f"REVISIT:[when-changed:src/a.py::f@{fp}][by:2027-06-30] 回頭看")
    _nh_commit(root, "base")
    tip = _na_head(root)
    tenv = m._drift_tree_env(root, tip, "docs/kg-knowledge")
    orig = m._drift_probe_prepare
    m._drift_probe_prepare = lambda *a, **k: (None, None, "git 讀不出起點的筆記(條件式回頭條件)")
    try:
        must, listed, unknown = m._drift_probe_check(root, tip, tip, "docs/kg-knowledge", tenv)
    finally:
        m._drift_probe_prepare = orig
    check("⑤只有 when-changed 行、整段準備失敗:以 changed 列出、不算判不了", not must and not unknown and len(listed) == 1
          and listed[0]["kind"] == "changed" and "讀不出起點" in listed[0]["why"], (must, listed, unknown))
    print("  ✓ t_when_changed_push_lists_not_blocks")


def t_when_changed_scan_until_closed():
    """[S12] 成立的 when-changed 行 drift scan 照列(種類 changed、說只提醒);加 [closed:…] 後不列;drift ack --kind changed 收、
    帳提交後推送不再列。
    翻紅釘:scan 沒分兩次呼叫 → ①種類是 probe;changed 不在種類表 → ③ ack 被擋。"""
    print("t_when_changed_scan_until_closed")
    fp = _wc_fp(_WC_PY, "src/a.py", "f")
    root = _dr_repo(cfg={"drift_check": {"gate": "block"}})
    vault = root / "docs" / "kg-knowledge"
    _nh_file(root, "src/a.py", _WC_PY.replace("return 1", "return 2"))
    line = f"REVISIT:[when-changed:src/a.py::f@{fp}][by:2027-06-30] 回頭看退款說明"
    _nh_node(root, "Pay", summary="FLOW:a", body=line)
    _nh_commit(root, "base")
    got = _dr_scan(vault)
    hit = [f for f in got if isinstance(f, dict) and "when-changed" in f.get("text", "")] if isinstance(got, list) else got
    check("①scan 列出、種類 changed、說只提醒", isinstance(hit, list) and len(hit) == 1 and hit[0]["kind"] == "changed"
          and "只提醒" in hit[0]["why"], hit)
    _nh_node(root, "Pay", summary="FLOW:a", body=line + " [closed:2026-12-21 回頭看過說明還成立]")
    got = _dr_scan(vault)
    check("②加 closed 後不列", isinstance(got, list) and not [f for f in got if "when-changed" in f.get("text", "")], got)
    root = _dr_repo(cfg={"drift_check": {"gate": "block"}})
    vault = root / "docs" / "kg-knowledge"
    _nh_file(root, "src/a.py", _WC_PY)
    _nh_node(root, "Pay", summary="FLOW:a", body=line)
    _nh_commit(root, "base")
    b0 = _na_head(root)
    _nh_file(root, "src/a.py", _WC_PY.replace("return 1", "return 2"))
    no = _wc_line_no(root, "Pay", "when-changed")
    r = run(vault, "drift", "ack", "Pay", str(no), "--kind", "changed", "--reason", "回頭看過說明還成立")
    check("③drift ack --kind changed 收下", r.returncode == 0, (r.stdout + r.stderr)[-400:])
    _nh_git(root, "add", "-A")
    _nh_commit(root, "改 f 並表態")
    rc, out = _dr(root, "check", "--diff", f"{b0}..HEAD")
    check("④表態提交後推送不再列", rc == 0 and "when-changed:src/a.py::f" not in out, out[-600:])
    print("  ✓ t_when_changed_scan_until_closed")


def t_when_changed_fix():
    """[S13] drift fix --kind changed:沒寫或過期的指紋改成現值、同一行其他字不變、筆記有沒提交的改動也照做;之後 scan 不列;
    --dry-run 只印不寫;被綁的檔讀不準不寫並印原因;changed 寫的帳標 unchecked,之後同一篇有沒提交的改動時跑 c2 照樣被乾淨檢查擋。
    翻紅釘:changed 也做乾淨檢查 → ①擋下;帳不標 unchecked 或乾淨檢查照認 → ⑤c2 被放行。"""
    print("t_when_changed_fix")
    fp = _wc_fp(_WC_PY, "src/a.py", "f")
    root = _dr_repo(cfg={"drift_check": {"gate": "block"}})
    vault = root / "docs" / "kg-knowledge"
    _nh_file(root, "src/a.py", _WC_PY)
    _nh_node(root, "Pay", summary="FLOW:a", body="舊的一行")
    _nh_commit(root, "base")
    line = "REVISIT:[when-changed:src/a.py::f][by:2027-06-30] 回頭看退款說明  "
    _nh_node(root, "Pay", summary="FLOW:a", body="舊的一行\n" + line)
    no = _wc_line_no(root, "Pay", "when-changed")
    note = vault / "Systems" / "Pay.md"
    before = note.read_bytes()
    r = run(vault, "drift", "fix", "Pay", str(no), "--kind", "changed", "--dry-run")
    check("②--dry-run:印現值、不寫", r.returncode == 0 and fp in r.stdout and note.read_bytes() == before, (r.stdout + r.stderr)[-400:])
    r = run(vault, "drift", "fix", "Pay", str(no), "--kind", "changed")
    after = note.read_text(encoding="utf-8").split("\n")[no - 1]
    check("①沒提交的筆記也補上現值、其他字不變", r.returncode == 0 and after == line.replace("src/a.py::f]", f"src/a.py::f@{fp}]"),
          ((r.stdout + r.stderr)[-400:], after))
    got = _dr_scan(vault)
    check("③之後 scan 不列", isinstance(got, list) and not [f for f in got if "when-changed" in f.get("text", "")], got)
    led = [__import__("json").loads(x) for x in (root / "governance" / "drift-fixes.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    check("④帳上那筆標 unchecked", led and led[-1].get("kind") == "changed" and led[-1].get("unchecked") is True, led[-1:])
    r = run(vault, "drift", "fix", "Pay", "2", "--kind", "c2", "--close", "--status", "done", "--reason", "測試乾淨檢查")
    check("⑤changed 補過的帳不讓 c2 跳過乾淨檢查", r.returncode == 2 and "未提交" in (r.stdout + r.stderr), (r.stdout + r.stderr)[-400:])
    (root / "src" / "a.py").write_bytes("def f():\n    return '中文'\n".encode("big5"))
    _nh_node(root, "Pay", summary="FLOW:a", body="舊的一行\n" + line)
    before = note.read_bytes()
    r = run(vault, "drift", "fix", "Pay", str(no), "--kind", "changed")
    check("⑥被綁的檔讀不準:不寫、印原因", r.returncode == 2 and "UTF-8" in (r.stdout + r.stderr) and note.read_bytes() == before,
          (r.stdout + r.stderr)[-400:])
    print("  ✓ t_when_changed_fix")


# ═══ 存量漂移守衛 乙:條件式回頭條件 ═══

def t_drift_when_gone_evaluates():
    """[S1] when-gone 在指定提交的樹上判:檔在不成立、刪掉成立;資料夾、連結檔、子模組算在;帶字串時字串在不成立、拿掉或刪檔
    成立;帶字串而路徑是資料夾、含 NUL、LFS 指標、不是 UTF-8(Big5)、讀不出都判不了,原因記下來、點名時講出來。"""
    print("t_drift_when_gone_evaluates")
    m = _load_lumos_inproc()
    root = _nh_repo()
    _nh_file(root, "src/a.py", "import time\nnow = time.time()\n")
    _nh_file(root, "src/lib/x.py", "x = 1\n")
    (root / "src" / "bin.dat").write_bytes(b"abc\0def time.time()")
    (root / "src" / "lfs.bin").write_bytes(b"version https://git-lfs.github.com/spec/v1\noid sha256:abc\nsize 3\n")
    (root / "src" / "big5.txt").write_bytes("時間到了 time.time()".encode("big5"))
    import os as _os
    _os.symlink("a.py", root / "src" / "link.py")
    _nh_commit(root, "tree")
    tip = _na_head(root)
    tr = m._drift_probe_tree(root, tip)
    cases = [("src/a.py", False), ("src/none.py", True), ("src/lib", False), ("src/link.py", False),
             ("src/a.py::time.time()", False), ("src/a.py::datetime.now()", True), ("src/none.py::time.time()", True)]
    bad = [(v, tr.one("gone", v)) for v, want in cases if tr.one("gone", v) is not want]
    check("①在/消失、資料夾與連結檔算在、字串在不在", not bad, bad)
    unknown = ["src/lib::x", "src/bin.dat::time.time()", "src/lfs.bin::oid", "src/big5.txt::time.time()", "src/link.py::time"]
    got = {v: tr.one("gone", v) for v in unknown}
    check("②帶字串讀不準的一律判不了", all(x is None for x in got.values()), got)
    whys = {v: tr.gone_why.get(v, "") for v in unknown}
    check("②判不了的原因記下來", "一般檔" in whys["src/lib::x"] and "NUL" in whys["src/bin.dat::time.time()"]
          and "LFS" in whys["src/lfs.bin::oid"] and "UTF-8" in whys["src/big5.txt::time.time()"], whys)
    note = m._drift_bad_note(m._drift_row_unread((("gone", "src/big5.txt::time.time()"),), (), (tr,)))
    check("③點名講出那支檔與原因", "src/big5.txt(不是 UTF-8)" in note, note)
    sub = m._DriftProbeTree(root, tip, set(), m._nodehome_layout([]), entries=["vendor/sub"])
    check("④子模組(樹上的條目、不是一般檔)算在", sub.gone("vendor/sub") is False and sub.gone("vendor/other") is True, "")
    _nh_git(root, "rm", "-q", "src/a.py")
    _nh_commit(root, "rm")
    tr2 = m._drift_probe_tree(root, _na_head(root))
    check("⑤刪掉檔:只帶路徑與帶字串的都成立", tr2.one("gone", "src/a.py") is True and tr2.one("gone", "src/a.py::time.time()") is True, "")


def t_drift_when_gone_push():
    """[S2] 推送刪掉 when-gone 指的字串或檔:點名「這次推送讓條件成立了」、不附打錯字提示;推送沒動那支檔不列;
    新寫一條而字串本來就不在檔裡:點名已經成立;新寫一條而路徑在終點就找不到:多附「路徑在這一版就找不到」。"""
    print("t_drift_when_gone_push")
    root = _dr_repo(cfg={"drift_check": {"gate": "block"}})
    _nh_file(root, "src/a.py", "now = time.time()\n")
    _nh_file(root, "src/other.py", "x = 1\n")
    _nh_node(root, "Pay", summary="FLOW:a", body="REVISIT:[when-gone:src/a.py::time.time()][by:2099-12-31] 不再讀系統時間就拿掉警告")
    _nh_commit(root, "base")
    b0 = _na_head(root)
    _nh_file(root, "src/other.py", "x = 2\n")
    _nh_commit(root, "無關")
    rc, out = _dr(root, "check", "--diff", f"{b0}..HEAD")
    check("①推送沒動那支檔:不列", rc == 0 and "probe" not in out, out[-400:])
    b1 = _na_head(root)
    _nh_file(root, "src/a.py", "now = clock()\n")
    _nh_commit(root, "拿掉 time.time()")
    rc, out = _dr(root, "check", "--diff", f"{b1}..HEAD")
    check("②推送刪掉那段字:點名、不附打錯字提示", rc == 1 and "這次推送讓條件成立了" in out and "找不到" not in out, out[-500:])
    root = _dr_repo(cfg={"drift_check": {"gate": "block"}})
    _nh_file(root, "src/a.py", "x = 1\n")
    _nh_node(root, "Pay", summary="FLOW:a", body="REVISIT:[when-gone:src/a.py][by:2099-12-31] 檔不見就收尾")
    _nh_commit(root, "base")
    b0 = _na_head(root)
    _nh_git(root, "rm", "-q", "src/a.py")
    _nh_commit(root, "刪檔")
    rc, out = _dr(root, "check", "--diff", f"{b0}..HEAD")
    check("③推送刪掉檔:點名、不附打錯字提示", rc == 1 and "這次推送讓條件成立了" in out and "找不到" not in out, out[-500:])
    b1 = _na_head(root)
    _nh_file(root, "src/b.py", "y = 1\n")
    _nh_node(root, "Pay", summary="FLOW:a", body="REVISIT:[when-gone:src/a.py][by:2099-12-31] 檔不見就收尾\n"
             "REVISIT:[when-gone:src/b.py::not_there][by:2099-12-31] 字串本來就不在\n"
             "REVISIT:[when-gone:src/typo.py][by:2099-12-31] 打錯字的路徑")
    _nh_commit(root, "新寫兩條")
    rc, out = _dr(root, "check", "--diff", f"{b1}..HEAD")
    check("④新寫而字串本來就不在:點名已經成立", rc == 1 and "src/b.py::not_there" in out and "條件已經成立" in out, out[-700:])
    typo = [ln for ln in out.split("\n") if "typo.py" in ln]
    check("⑤新寫而路徑在終點就找不到:多附提示", typo and any("這一版就找不到" in ln for ln in out.split("\n")), out[-700:])
    # ⑥不是程式檔(沒有程式形狀改變):刪掉資料夾裡的素材也要當候選——一般條件的候選篩選只看程式檔,when-gone 看路徑本身
    #   與以它為前綴的資料夾
    for label, target, rm in (("素材檔", "assets/old.txt", ["assets/old.txt"]), ("素材資料夾", "assets/icons", ["-r", "assets/icons"])):
        root = _dr_repo(cfg={"drift_check": {"gate": "block"}})
        _nh_file(root, "assets/old.txt", "舊素材\n")
        _nh_file(root, "assets/icons/a.txt", "icon\n")
        _nh_node(root, "Pay", summary="FLOW:a", body=f"REVISIT:[when-gone:{target}][by:2099-12-31] 舊素材拿掉就收尾")
        _nh_commit(root, "base")
        b0 = _na_head(root)
        _nh_git(root, "rm", "-q", *rm)
        _nh_commit(root, "刪素材")
        rc, out = _dr(root, "check", "--diff", f"{b0}..HEAD")
        check(f"⑥刪掉{label}(不是程式檔):點名", rc == 1 and "這次推送讓條件成立了" in out, (label, out[-500:]))


def t_drift_when_gone_grammar():
    """[S3][S5] when-gone 的寫法:路徑 / 開頭、含 ..(含反斜線寫法)、字串空、標記內反引號都報條件寫錯;合格不擋;字串從第一個
    :: 切、反斜線原樣、兩端空白去掉。列舉條件鍵的訊息與文件都提到每個鍵,本 repo 的紀律區塊跟範本一致。"""
    print("t_drift_when_gone_grammar")
    import inspect
    m = _load_lumos_inproc()
    for label, ln in [("/ 開頭", "REVISIT:[when-gone:/a.py][by:2099-01-01] x"),
                      ("..", "REVISIT:[when-gone:../a.py][by:2099-01-01] x"),
                      ("反斜線 ..", "REVISIT:[when-gone:a\\..\\x.py][by:2099-01-01] x"),
                      ("字串空", "REVISIT:[when-gone:a.py::][by:2099-01-01] x"),
                      ("反引號", "REVISIT:[when-gone:a.py::`t()` x][by:2099-01-01] x")]:
        v = m._ns_revisit_violations(ln, "body", True)
        check(f"①{label}:報條件寫錯", [r for r, _f, _x in v] == ["條件寫錯"], (label, v))
    check("②合格:不報", m._ns_revisit_violations("REVISIT:[when-gone:src/a.py::time.time()][by:2099-01-01] x", "body", True) == [], "")
    pr = m._probe_parse("[when-gone:src\\a.py::  Foo::bar\\n  ][by:2099-01-01] x")
    check("③從第一個 :: 切、路徑反斜線轉斜線、字串反斜線原樣、兩端空白去掉", pr["conds"] == [("gone", "src/a.py::Foo::bar\\n")]
          and m._drift_cond_split(pr["conds"][0][1], "gone") == ("src/a.py", "Foo::bar\\n"), pr)
    msgs = [m._probe_value_err("bogus", "x"), m._slot_retire_err("亂寫")]     # 兩句訊息各自要列全
    hint = inspect.getsource(m)  # 提示那段在筆記形狀擋的否定現況句提醒裡
    i = hint.index("條件怎麼選:")
    hint = hint[i:i + 600]
    root = _repo_root_for_discipline()
    docs = [(root / "skills" / "lumos-project-notes" / "commands" / "03-寫回圖譜.md").read_text(encoding="utf-8"),
            (root / "skills" / "lumos-project-notes" / "reference.md").read_text(encoding="utf-8"),
            (root / "scripts" / "templates" / "graph-discipline.md").read_text(encoding="utf-8")]
    targets = [("值驗證訊息", msgs[0].replace("、", " when-")), ("撤除條件訊息", msgs[1]), ("提醒", hint), ("03", docs[0]),
               ("reference", docs[1]), ("範本", docs[2])]
    miss = [(k, n) for k in m._PROBE_KEYS for n, t in targets if f"when-{k}" not in t and f"只有 {k}" not in t]
    check("④列舉條件鍵的訊息、提醒、文件都提到每個鍵", not miss, miss)
    claude = (root / "CLAUDE.md").read_text(encoding="utf-8")
    check("⑤本 repo 紀律區塊跟範本一致(帶 when-gone)", "when-gone:路徑[::字串]" in claude
          and "when-gone:路徑[::字串]" in (root / "AGENTS.md").read_text(encoding="utf-8"), "")


def t_drift_when_gone_retire():
    """[S4] RULE 撤除條件 [retire:when-gone:src/a.py]:只有路徑合格;推送刪掉那支檔點名撤除條件成立;撤除條件的 when-gone
    寫 ..\\x 或標記內有反引號照 REVISIT 那條路報錯。"""
    print("t_drift_when_gone_retire")
    m = _load_lumos_inproc()
    check("①只有路徑:合格", m._slot_retire_err("when-gone:src/a.py") is None, "")
    check("②..\\x:報錯", m._slot_retire_err("when-gone:..\\x.py") is not None
          and m._slot_retire_err("when-gone:a\\..\\x.py") is not None, "")
    check("③標記內反引號:報錯", "反引號" in (m._slot_retire_err("when-gone:a.py::`t()`") or ""), "")
    rule = "RULE:要人簽 [依據:人] [since:2026-09-01] [retire:when-gone:src/old.py]"
    root = _dr_repo()
    base = _rt_push(root, [rule], files=("src/old.py",), msg="rule")
    _nh_git(root, "rm", "-q", "src/old.py")
    _nh_commit(root, "刪檔")
    rc, out = _dr(root, "check", "--diff", f"{base}..{_na_head(root)}")
    check("④推送刪掉那支檔:點名撤除條件成立", rc == 1 and "撤除條件成立" in out, out[-500:])


def t_drift_when_gone_review_r1():
    """代碼審 r1:反引號檢查只看真正的 [when-gone: 標記(說明文字提到 when-gone: 後面有行內程式碼不算);字串含 [ 報錯(會被
    第一個 ] 截斷);帶字串的大檔不整份讀進記憶體(git 與工作目錄兩種模式);讀不出判不了;工作目錄模式照樣判;預算用完判不了。"""
    print("t_drift_when_gone_review_r1")
    import time as _time
    m = _load_lumos_inproc()
    ok = "REVISIT:[when-file:src/a.py][by:2099-01-01] 寫法見 when-gone: 用 `[when-gone:路徑]` 那種"
    check("①說明文字提到 when-gone: 後面有行內程式碼:不報", m._ns_revisit_violations(ok, "body", True) == [], m._ns_revisit_violations(ok, "body", True))
    check("①前提:真正的標記內有反引號照報", m._ns_revisit_violations("REVISIT:[when-gone:a.py::`t`][by:2099-01-01] x", "body", True) != [], "")
    check("②字串含 [ 報錯(REVISIT 與撤除條件)", m._probe_check_value("gone", "a.py::x[1")[1] is not None
          and m._slot_retire_err("when-gone:a.py::x[1") is not None, "")
    root = _nh_repo()
    big = b"time.time()\n" + b"x" * (3 * 1048576)
    (root / "src").mkdir(parents=True, exist_ok=True)
    (root / "src" / "big.py").write_bytes(big)
    _nh_file(root, "src/a.py", "now = time.time()\n")
    _nh_commit(root, "big")
    tip = _na_head(root)
    for where in (tip, "disk"):
        tr = m._drift_probe_tree(root, where)
        got = tr.one("gone", "src/big.py::time.time()")
        held = tr._raw.get("src/big.py")
        check(f"③大檔({where[:6]}):判不了、沒整份讀進記憶體", got is None and not (isinstance(held, bytes) and len(held) > 2 * 1048576)
              and "MB" in tr.gone_why.get("src/big.py::time.time()", ""), (where, got, type(held), tr.gone_why))
    tr = m._drift_probe_tree(root, "disk")
    check("④工作目錄模式照樣判", tr.one("gone", "src/a.py::time.time()") is False and tr.one("gone", "src/a.py::nope") is True, "")
    tr = m._drift_probe_tree(root, tip)
    real = m._nodehome_cat_blobs_capped
    m._nodehome_cat_blobs_capped = lambda *a, **k: [None] * len(a[1])
    try:
        got = tr.one("gone", "src/a.py::time.time()")
    finally:
        m._nodehome_cat_blobs_capped = real
    check("⑤讀不出:判不了、記原因", got is None and "讀不出" in tr.gone_why.get("src/a.py::time.time()", ""), (got, tr.gone_why))
    tr = m._drift_probe_tree(root, "disk")
    tr.deadline = _time.monotonic() - 1
    check("⑥預算用完(工作目錄模式):判不了", tr.one("gone", "src/a.py::time.time()") is None, "")
    # ⑦when-file 指到資料夾的提示改用 is_dir(跟 when-gone 的「在」共用)後照舊:既有提示原本沒有測試守
    tr = m._drift_probe_tree(root, tip)
    pr = m._probe_parse("[when-file:src][by:2099-01-01] x")
    probs = m._drift_probe_row_problems(pr, m._drift_tree_env(root, tip, "docs/kg-knowledge"), tr)
    pr2 = m._probe_parse("[when-file:src/a.py][by:2099-01-01] x")
    probs2 = m._drift_probe_row_problems(pr2, m._drift_tree_env(root, tip, "docs/kg-knowledge"), tr)
    check("⑦when-file 指到資料夾照提示、指到檔不提示", any("指到資料夾" in x for x in probs) and not any("資料夾" in x for x in probs2), (probs, probs2))


def t_drift_when_gone_review_r2():
    """代碼審 r2:路徑含方括號(Next.js 的 app/[id]/page.tsx)在第一個 ] 被截斷、會對還在的檔誤判——四種帶路徑的鍵與撤除條件都報錯;
    反引號檢查跳過行內程式碼裡提到的 [when-gone:;工作目錄模式讀到一半預算用完就停;git 模式讀不出與超過上限分開講。"""
    print("t_drift_when_gone_review_r2")
    m = _load_lumos_inproc()
    for k, v in (("gone", "app/[id"), ("file", "app/[id"), ("symbol", "app/[id::f"), ("test", "app/[id::t")):
        check(f"①路徑含方括號報錯:{k}", m._probe_check_value(k, v)[1] is not None and "方括號" in (m._probe_check_value(k, v)[1] or ""),
              m._probe_check_value(k, v))
    check("①撤除條件也報", m._slot_retire_err("when-gone:app/[id") is not None and m._slot_retire_err("when-file:app/[id") is not None, "")
    v = m._ns_revisit_violations("REVISIT:[when-gone:app/[id]/page.tsx][by:2099-01-01] x", "body", True)
    check("①回頭條件行:報條件寫錯", [r for r, _f, _x in v] == ["條件寫錯"], v)
    ok = "REVISIT:[when-file:src/a.py][by:2099-01-01] 寫法是 `[when-gone:路徑` 開頭,見 [[Projects/X]]"
    check("②行內程式碼裡提到的 [when-gone: 不算標記", m._ns_revisit_violations(ok, "body", True) == [], m._ns_revisit_violations(ok, "body", True))
    check("②前提:真標記照擋", m._probe_gone_backtick_err("REVISIT:[when-gone:a.py::`t`][by:2099-01-01] x") is not None, "")
    root = _nh_repo()
    _nh_file(root, "src/a.py", "now = time.time()\n")
    _nh_file(root, "src/b.py", "x = 1\n")
    big = b"time.time()\n" + b"x" * (3 * 1048576)
    (root / "src" / "big.py").write_bytes(big)
    _nh_commit(root, "files")
    tr = m._drift_probe_tree(root, "disk")
    calls = [False, False, True]
    tr._over = lambda: calls.pop(0) if calls else True
    check("③工作目錄模式讀到一半預算用完:回 False、沒讀到的不記", tr._read_raw(["src/a.py", "src/b.py"]) is False
          and "src/b.py" not in tr._raw, tr._raw.keys())
    tr = m._drift_probe_tree(root, _na_head(root))
    tr.one("gone", "src/big.py::time.time()")
    real = m._nodehome_cat_blobs_capped
    m._nodehome_cat_blobs_capped = lambda *a, **k: [None] * len(a[1])
    try:
        tr2 = m._drift_probe_tree(root, _na_head(root))
        tr2.one("gone", "src/a.py::time.time()")
    finally:
        m._nodehome_cat_blobs_capped = real
    check("④git 模式:超過上限與讀不出分開講", "超過" in tr.gone_why.get("src/big.py::time.time()", "") and "讀不出" not in tr.gone_why.get("src/big.py::time.time()", "")
          and tr2.gone_why.get("src/a.py::time.time()", "") == "讀不出", (tr.gone_why, tr2.gone_why))


def _born_scan(root, *extra):
    """drift scan --json → ({(路徑, 原文裡的條件片段): born}, 文字輸出);born 沒有就是 None。"""
    import json as _j, subprocess as sp
    r = sp.run([sys.executable, GRAPHCTL, "drift", "scan", "--json", *extra], capture_output=True, text=True, cwd=str(root))
    try:
        fs = _j.loads(r.stdout)["findings"]
    except (ValueError, KeyError):
        return {("錯", "", r.stdout + r.stderr): None}, ""
    got = {}
    for f in fs:
        if f["kind"] in ("probe", "retire"):
            got[(f["path"], f["kind"], f["text"])] = f.get("born")
    t = sp.run([sys.executable, GRAPHCTL, "drift", "scan", *extra], capture_output=True, text=True, cwd=str(root))
    return got, t.stdout + t.stderr


def _born_of(got, path, needle, kind="probe"):
    for (p, k, t), b in got.items():
        if p == path and k == kind and needle in t:
            return b
    return "沒找到"


def t_drift_born_true_scan():
    """[S1] 寫下那一版條件就已成立的回頭條件:scan 文字在那一條底下印「寫下時就已成立」與寫下那一版的短編號、--json 的
    born.state=true、born.commit=寫下那一版;已表態的照印;寫下時不成立後來才成立的是 false、不印;RULE 撤除條件照同一套標。

    翻紅釘:在終點判(不往回找)→ 後來才成立的那條也變 true;已表態的不印 → ④紅。"""
    print("t_drift_born_true_scan")
    root = _dr_repo()
    _nh_file(root, "src/other.py", "x = 1\n")
    _nh_commit(root, "程式")
    _nh_node(root, "Pay", summary="FLOW:a\nRULE:要人簽 [依據:人] [since:2026-09-01] [retire:when-file:src/other.py]",
             body="REVISIT:[when-file:src/other.py][by:2099-12-31] 生來就成立的\n"
                  "REVISIT:[when-file:src/runner.py][by:2099-12-31] 後來才成立的")
    _nh_commit(root, "寫下")
    w1 = _na_head(root)
    _nh_file(root, "src/runner.py", "def main():\n    pass\n")
    _nh_commit(root, "加啟動程式")
    got, txt = _born_scan(root)
    b = _born_of(got, "Systems/Pay.md", "生來就成立")
    check("①生來就成立:state=true、commit=寫下那一版", isinstance(b, dict) and b.get("state") == "true"
          and b.get("commit") == w1 and b.get("date"), (b, got))
    b2 = _born_of(got, "Systems/Pay.md", "後來才成立")
    check("②後來才成立:state=false", isinstance(b2, dict) and b2.get("state") == "false", (b2, got))
    br = _born_of(got, "Systems/Pay.md", "要人簽", kind="retire")
    check("③RULE 撤除條件照同一套標", isinstance(br, dict) and br.get("state") == "true" and br.get("commit") == w1, (br, got))
    check("①文字輸出印「寫下時就已成立」與短編號,只印兩條(回頭條件、撤除條件)",
          txt.count("寫下時就已成立") == 2 and w1[:7] in txt, txt[-1500:])
    check("①訊息只講查到的:從那一版起連續出現,不講「第一次出現」(代碼審 r1 正確性席 F2)",
          f"{w1[:7]}" in txt and "起連續出現在這篇" in txt and "第一次出現" not in txt, txt[-1500:])
    import subprocess as sp
    line = next(i for i, ln in enumerate((root / "docs/kg-knowledge/Systems/Pay.md").read_text(encoding="utf-8").split("\n"), 1)
                if "生來就成立" in ln)
    r = sp.run([sys.executable, GRAPHCTL, "drift", "ack", "Systems/Pay", str(line), "--kind", "probe", "--reason", "照留觀察中"],
               capture_output=True, text=True, cwd=str(root))
    _nh_commit(root, "表態")
    got, txt = _born_scan(root)
    seg = txt[txt.find("生來就成立"):]
    check("④已表態的照印那一行", r.returncode == 0 and "(已表態)" in seg.split("\n")[0]
          and "寫下時就已成立" in "\n".join(seg.split("\n")[1:3]), (r.stdout + r.stderr, txt[-1500:]))
    check("④前提:JSON 照標 true", (_born_of(got, "Systems/Pay.md", "生來就成立") or {}).get("state") == "true", got)


def t_drift_born_identity():
    """[S2] 同一條的認法:只改待辦文字、搬位置、筆記改名仍追到最早那一版;改了條件從改的那一版算;刪掉再寫回從寫回那一版算;
    側分支寫、合併進主線以合併那一版算。

    翻紅釘:用整行文字認同一條 → ①紅;不加 --first-parent → ④拿到側分支的提交。"""
    print("t_drift_born_identity")
    root = _dr_repo()
    _nh_file(root, "src/a.py", "x = 1\n")
    _nh_file(root, "src/b.py", "x = 1\n")
    _nh_commit(root, "程式")
    _nh_node(root, "Pay", summary="FLOW:a", body="REVISIT:[when-file:src/a.py][by:2099-12-31] 原本的待辦")
    _nh_node(root, "Q", summary="FLOW:q", body="REVISIT:[when-file:src/a.py][by:2099-12-31] q 的待辦")
    _nh_node(root, "R", summary="FLOW:r", body="REVISIT:[when-file:src/b.py][by:2099-12-31] r 的待辦")
    _nh_commit(root, "寫下")
    w1 = _na_head(root)
    _nh_node(root, "Pay", summary="FLOW:a", body="新加的段落\n\n另一段\nREVISIT:[when-file:src/a.py][by:2099-12-31] 改過的待辦文字")
    _nh_node(root, "Q", summary="FLOW:q", body="REVISIT:[when-file:src/b.py][by:2099-12-31] q 的待辦")
    _nh_node(root, "R", summary="FLOW:r", body="r 刪掉了")
    _nh_commit(root, "改文字、改條件、刪掉")
    w2 = _na_head(root)
    _nh_git(root, "mv", "docs/kg-knowledge/Systems/Pay.md", "docs/kg-knowledge/Systems/Pay2.md")
    _nh_node(root, "R", summary="FLOW:r", body="REVISIT:[when-file:src/b.py][by:2099-12-31] r 寫回來")
    _nh_commit(root, "改名、寫回")
    w3 = _na_head(root)
    _nh_git(root, "checkout", "-q", "-b", "side")
    _nh_node(root, "S", summary="FLOW:s", body="REVISIT:[when-file:src/a.py][by:2099-12-31] 側分支寫的")
    _nh_commit(root, "側分支")
    side = _na_head(root)
    _nh_git(root, "checkout", "-q", "-")
    _nh_file(root, "src/c.py", "y = 2\n")
    _nh_commit(root, "主線另一個改動")
    _nh_git(root, "merge", "-q", "--no-ff", "--no-edit", "side")
    mg = _na_head(root)
    src = (root / "docs/kg-knowledge/Systems/Pay2.md").read_text(encoding="utf-8")
    (root / "docs/kg-knowledge/Systems/T.md").write_text(src.replace("# Pay", "# T"), encoding="utf-8")
    _nh_commit(root, "複製一篇")
    cp = _na_head(root)
    check("⑤前提:git 把 T 認成從 Pay2 複製來的", "C" in _nh_git(root, "log", "--follow", "--format=", "--name-status", "-1", "--",
          "docs/kg-knowledge/Systems/T.md").stdout[:2], "")
    got, _txt = _born_scan(root)
    b = _born_of(got, "Systems/Pay2.md", "改過的待辦文字")
    check("①只改待辦文字、搬位置、改名:追到最早那一版", isinstance(b, dict) and b.get("commit") == w1, (b, w1, got))
    b = _born_of(got, "Systems/Q.md", "q 的待辦")
    check("②改了條件:從改的那一版算", isinstance(b, dict) and b.get("commit") == w2, (b, w2))
    b = _born_of(got, "Systems/R.md", "r 寫回來")
    check("③刪掉再寫回:從寫回那一版算", isinstance(b, dict) and b.get("commit") == w3, (b, w3))
    b = _born_of(got, "Systems/S.md", "側分支寫的")
    check("④側分支寫、合併進主線:以合併那一版算", isinstance(b, dict) and b.get("commit") == mg and mg != side, (b, mg, side))
    b = _born_of(got, "Systems/T.md", "改過的待辦文字")
    check("⑤從別篇複製來的:以複製那一版算、不追進來源那篇", isinstance(b, dict) and b.get("commit") == cp, (b, cp, w1))
    # ⑥ 改壞(解析不到)再修好:這一世從修好那一版算(代碼審 r1 正確性席 F2;訊息只講「從那一版起連續出現」)
    _nh_node(root, "G", summary="FLOW:g", body="REVISIT:[when-file:src/z.py][by:2099-12-31] 中間壞過")
    _nh_commit(root, "寫下(z.py 不在)")
    _nh_node(root, "G", summary="FLOW:g", body="REVISIT [when-file:src/z.py][by:2099-12-31] 中間壞過")
    _nh_file(root, "src/z.py", "z = 1\n")
    _nh_commit(root, "改壞、加 z.py")
    _nh_node(root, "G", summary="FLOW:g", body="REVISIT:[when-file:src/z.py][by:2099-12-31] 中間壞過")
    _nh_commit(root, "修好")
    fix = _na_head(root)
    got, _txt = _born_scan(root)
    b = _born_of(got, "Systems/G.md", "中間壞過")
    check("⑥改壞再修好:這一世從修好那一版算", isinstance(b, dict) and b.get("commit") == fix and b.get("state") == "true", (b, fix))


def t_note_versions_stop_at_copy():
    """[S5] 共用的版本清單停在複製:git log --follow 也跟複製(關不掉),新開一篇跟舊篇很像的筆記原本會一路追進舊篇的歷史——
    狀態序列混進舊篇的狀態翻轉(doing→done 被當成新篇在範圍裡收尾)。改名照跟。

    翻紅釘:_note_versions 不停在 C → ①②紅。"""
    print("t_note_versions_stop_at_copy")
    m = _load_lumos_inproc()
    root = _nh_repo()
    _nh_node(root, "A_計劃", typ="project", folder="Projects", resp=None, status="doing", summary="KEY:一樣的摘要",
             body="很長的一樣內容\n" * 20)
    _nh_commit(root, "A doing")
    c1 = _na_head(root)
    _nh_node(root, "A_計劃", typ="project", folder="Projects", resp=None, status="done", summary="KEY:一樣的摘要",
             body="很長的一樣內容\n" * 20)
    _nh_commit(root, "A done")
    src = (root / "docs/kg-knowledge/Projects/A_計劃.md").read_text(encoding="utf-8")
    (root / "docs/kg-knowledge/Projects/B_計劃.md").write_text(src.replace("# A_計劃", "# B_計劃"), encoding="utf-8")
    _nh_commit(root, "複製成 B")
    cp = _na_head(root)
    bp = "docs/kg-knowledge/Projects/B_計劃.md"
    pre = _nh_git(root, "log", "--follow", "--format=", "--name-status", "-1", "--", bp).stdout.strip()
    check("前提:git 把 B 認成從 A 複製來(不然①②③走不到停在複製那一段)", pre.startswith("C"), pre)
    vs = m._note_versions(root, "HEAD", bp)
    check("①版本清單停在複製那一版", [s_ for s_, _q in vs] == [cp], vs)
    seq = m._note_status_seq(root, c1, "HEAD", "docs/kg-knowledge", bp, strict=True)
    check("②狀態序列不混進來源那篇的翻轉", seq == [None, "done"], seq)
    _nh_git(root, "mv", bp, "docs/kg-knowledge/Projects/C_計劃.md")
    _nh_commit(root, "改名成 C")
    vs = m._note_versions(root, "HEAD", "docs/kg-knowledge/Projects/C_計劃.md")
    check("③改名照跟、跟到複製那一版為止", [s_ for s_, _q in vs][1:] == [cp] and len(vs) == 2, vs)
    ha, hb = "a" * 40, "b" * 40
    raw = (ha + "\0\n" + hb + "\0\nR087\0old.md\0new.md\0").encode()
    check("④沒有檔案列的提交(合併提交)跳過、不把下一個提交編號當路徑;改名取新路徑",
          m._git_log_sha_status_paths(raw) == [(hb, "new.md", "R")], m._git_log_sha_status_paths(raw))
    # 代碼審 r2 正確性席 F1:本機設 log.showSignature=true 時,簽章提交的編號前面會夾 gpg 訊息。原本跳過對不上的片段、
    # 沿用上一個提交編號,簽章提交的檔案列被記到別人名下,寫下那一版追錯
    raw = (ha + "\0\nM\0a.md\0" + "gpg: Signature made\n" + hb + "\0\nM\0a.md\0").encode()
    check("⑤認不得的片段整份判不了,不沿用上一個提交編號", m._git_log_sha_status_paths(raw) is None,
          m._git_log_sha_status_paths(raw))
    seen = []
    orig_ns, orig_lens = m._ns_git, m._lens_git
    m._ns_git = lambda r_, *a: (seen.append(a), orig_ns(r_, *a))[1]
    m._lens_git = lambda r_, *a, **k: (seen.append(a), orig_lens(r_, *a, **k))[1]
    try:
        _nh_git(root, "config", "log.showSignature", "true")
        m._note_versions(root, "HEAD", "docs/kg-knowledge/Projects/C_計劃.md")
        d = m._git_commit_date(root, cp)
    finally:
        m._ns_git, m._lens_git = orig_ns, orig_lens
    logs = [a for a in seen if a and a[0] in ("log", "show")]
    check("⑥版本清單與取日期的 git 呼叫都關掉簽章顯示", {a[0] for a in logs} == {"log", "show"} and all("--no-show-signature" in a for a in logs), logs)
    import re as _re
    check("⑦取日期只回 YYYY-MM-DD", isinstance(d, str) and _re.fullmatch(r"\d{4}-\d{2}-\d{2}", d) is not None, d)
    m._lens_git = lambda *_a, **_k: subprocess.CompletedProcess([], 0, stdout="gpg: Signature made\n2026-10-03\n", stderr="")
    try:
        d = m._git_commit_date(root, cp)
    finally:
        m._lens_git = orig_lens
    check("⑧輸出夾了別的東西就不給日期", d is None, d)


def t_drift_born_unknown():
    """[S3] 判不了一律 state=unknown、why 講原因、文字只印一行彙總:同篇兩行同條件、走到的某一版不是 UTF-8、淺層 clone、
    partial clone、工作目錄裡還沒提交的行、超過 6 個不同提交;不是 git 專案照樣判不了、scan 照常列其他發現。"""
    print("t_drift_born_unknown")
    import subprocess as sp, shutil
    root = _dr_repo()
    _nh_file(root, "src/a.py", "x = 1\n")
    _nh_commit(root, "程式")
    _nh_node(root, "Dup", summary="FLOW:d", body="REVISIT:[when-file:src/a.py][by:2099-12-31] 一\n"
                                                 "REVISIT:[when-file:src/a.py][by:2099-12-31] 二")
    p = root / "docs/kg-knowledge/Systems/Bad.md"
    _nh_node(root, "Bad", summary="FLOW:b", body="REVISIT:[when-file:src/a.py][by:2099-12-31] 壞版本\n")
    p.write_bytes(p.read_bytes() + b"\xff\xfe big5 \xa7\xda\n")
    _nh_commit(root, "寫下(Bad 那一版不是 UTF-8)")
    _nh_node(root, "Bad", summary="FLOW:b", body="REVISIT:[when-file:src/a.py][by:2099-12-31] 壞版本\n修好編碼")
    _nh_commit(root, "修好編碼")
    _nh_node(root, "New", summary="FLOW:n", body="REVISIT:[when-file:src/a.py][by:2099-12-31] 還沒提交")
    got, txt = _born_scan(root)
    for path, needle, word in (("Systems/Dup.md", "一", "不只一行"), ("Systems/Bad.md", "壞版本", "UTF-8"),
                               ("Systems/New.md", "還沒提交", "還沒提交")):
        b = _born_of(got, path, needle)
        check(f"①判不了:{path} why 講出「{word}」", isinstance(b, dict) and b.get("state") == "unknown"
              and word in (b.get("why") or ""), (b, got))
    check("①文字輸出只印一行彙總、不逐條印", txt.count("查不出寫下時成不成立") == 1 and "寫下時就已成立" not in txt, txt[-1500:])
    (root / "docs/kg-knowledge/Systems/New.md").unlink()
    # 代碼審 r1 正確性席 F1:已提交一行、工作目錄加同條件第二行(未提交)——原本兩行都被標成寫下時就已成立
    _nh_node(root, "W", summary="FLOW:w", body="REVISIT:[when-file:src/a.py][by:2099-12-31] 已提交的")
    _nh_commit(root, "W 寫下")
    _nh_node(root, "W", summary="FLOW:w", body="REVISIT:[when-file:src/a.py][by:2099-12-31] 已提交的\n"
             "REVISIT:[when-file:src/a.py][by:2099-12-31] 工作目錄多一行")
    got, _txt = _born_scan(root)
    bs = [_born_of(got, "Systems/W.md", w) for w in ("已提交的", "工作目錄多一行")]
    check("①工作目錄裡同組條件兩行:兩行都判不了「不只一行」", all(isinstance(b, dict) and b.get("state") == "unknown"
          and "不只一行" in (b.get("why") or "") for b in bs), bs)
    _nh_git(root, "checkout", "--", "docs/kg-knowledge/Systems/W.md")
    sh = Path(tempfile.mkdtemp(prefix="gctl-born-shallow-")) / "c"
    sp.run(["git", "clone", "-q", "--depth", "1", f"file://{root}", str(sh)], capture_output=True)
    got, txt = _born_scan(sh)
    b = _born_of(got, "Systems/Bad.md", "壞版本")
    check("②淺層 clone:判不了、講原因", isinstance(b, dict) and b.get("state") == "unknown" and "淺層" in (b.get("why") or ""), (b, got))
    _nh_git(root, "config", "extensions.partialClone", "origin")
    got, _txt = _born_scan(root)
    b = _born_of(got, "Systems/Bad.md", "壞版本")
    check("③partial clone:判不了、講原因", isinstance(b, dict) and b.get("state") == "unknown" and "partial" in (b.get("why") or ""), (b, got))
    _nh_git(root, "config", "--unset", "extensions.partialClone")
    _nh_git(root, "config", "remote.origin.promisor", "true")   # git 2.39 的 clone --filter 只寫這兩個(判綠紀錄限本分支 r3 代碼審)
    _nh_git(root, "config", "remote.origin.partialclonefilter", "blob:none")
    got, _txt = _born_scan(root)
    b = _born_of(got, "Systems/Bad.md", "壞版本")
    check("③新式 partial clone(只寫 promisor 與 filter):判不了、講原因", isinstance(b, dict) and b.get("state") == "unknown" and "partial" in (b.get("why") or ""), (b, got))
    _nh_git(root, "config", "--unset", "remote.origin.promisor")
    _nh_git(root, "config", "--unset", "remote.origin.partialclonefilter")
    for i in range(7):
        _nh_node(root, f"N{i}", summary="FLOW:n", body=f"REVISIT:[when-file:src/a.py][by:2099-12-31] 第 {i} 條")
        _nh_commit(root, f"第 {i} 條")
    got, _txt = _born_scan(root)
    bs = [_born_of(got, f"Systems/N{i}.md", f"第 {i} 條") for i in range(7)]
    over = [b for b in bs if isinstance(b, dict) and b.get("state") == "unknown" and "上限" in (b.get("why") or "")]
    check("④超過 6 個不同提交:多的判不了「超過上限」", len(over) >= 1 and all(isinstance(b, dict) for b in bs), bs)
    ng = Path(tempfile.mkdtemp(prefix="gctl-born-nogit-"))
    shutil.copytree(root / "docs", ng / "docs")
    _nh_node(ng, "St", summary="FLOW:s", body="REVISIT:[when-status:Projects/退款_計劃=doing][by:2099-12-31] 不是 git 專案")
    got, txt = _born_scan(ng)
    b = _born_of(got, "Systems/St.md", "不是 git 專案")
    check("⑤不是 git 專案:判不了、scan 照常列", isinstance(b, dict) and b.get("state") == "unknown", (b, got, txt[-600:]))


_CT_PY = (
    "from enum import Enum, auto\n"
    "STATES = (\"a\", \"b\", \"c\")\n"
    "KINDS = [\"x\", \"y\"]\n"
    "SETS = {\"p\", \"q\", \"p\"}\n"
    "D = {\"k1\": 1, \"k2\": 2}\n"
    "FS = frozenset({\"a\", \"b\", \"c\", \"d\"})\n"
    "class Color(Enum):\n"
    "    RED = auto()\n"
    "    GREEN = auto()\n"
    "    BLUE = auto()\n"
)


def _ct_repo(body, files=None, summary="KEY:x"):
    """數量標記的測試專案:_dr_repo + src/st.py(各種具名集合)+ 一篇 Cnt 筆記;回 (root, vault)。"""
    root = _dr_repo()
    _nh_file(root, "src/st.py", _CT_PY)
    for rel, txt in (files or {}).items():
        _nh_file(root, rel, txt)
    _nh_node(root, "Cnt", body=body, summary=summary)
    _nh_commit(root, "count")
    return root, root / "docs" / "kg-knowledge"


def _ct_scan(vault, *extra):
    import json as _j
    r = run(vault, "drift", "scan", "--json", *extra)
    try:
        d = _j.loads(r.stdout)
    except ValueError:
        return None, r.stdout + r.stderr
    return d, None


def _ct_line(vault, needle):
    """Cnt 筆記裡含 needle 那一行的行號(1 起算)。"""
    lines = (vault / "Systems" / "Cnt.md").read_text(encoding="utf-8").split("\n")
    return next(i for i, ln in enumerate(lines, 1) if needle in ln)


def t_count_tag_scan():
    """[S1] [count:路徑::名稱=N] 指到元組、清單、集合、字典、frozenset(…)、列舉類別:數字對不上 drift scan 列 kind=count
    (帶 claimed/actual),吻合的不列;工作目錄與 --at 都判得出。

    翻紅釘:scan 不跑數量標記 → ①紅;集合不去重 → ①紅(SETS 會變成 3≠2);列舉數成 0 → ①紅。"""
    print("t_count_tag_scan")
    body = ("有 3 種狀態 [count:src/st.py::STATES=3]\n"
            "有 5 種類型 [count:src/st.py::KINDS=5]\n"
            "集合 2 個 [count:src/st.py::SETS=2]\n"
            "字典 3 個鍵 [count:src/st.py::D=3]\n"
            "凍結 4 個 [count:src/st.py::FS=4]\n"
            "顏色 2 種 [count:src/st.py::Color=2]\n")
    root, vault = _ct_repo(body)
    for extra in ((), ("--at", "HEAD")):
        d, err = _ct_scan(vault, *extra)
        got = sorted((f["text"].split(" [")[0], f["count"]["claimed"], f["count"]["actual"])
                     for f in (d or {}).get("findings", []) if f["kind"] == "count")
        want = [("字典 3 個鍵", 3, 2), ("有 5 種類型", 5, 2), ("顏色 2 種", 2, 3)]
        check(f"①對不上的列成 count、吻合的不列({'工作目錄' if not extra else '--at'})", got == want, str(got) + str(err or ""))
    t = run(vault, "drift", "scan").stdout
    check("②文字輸出有 [count] 那一段與寫幾、現在幾", "[count]" in t and "寫 5、現在是 2" in t, t[-1200:])


def t_count_tag_unknown():
    """[S2] 判不了的一律列成問題、講原因,不列成對不上:名稱找不到、指派不只一次、不是字面值集合、含展開、非常數成員、
    列舉別名、不是 Python、檔不在、檔案解不開、沒帶路徑、數字寫錯。

    翻紅釘:找不到名稱當成 0 → 列成對不上,①紅。"""
    print("t_count_tag_unknown")
    u = ("from enum import Enum\n"
         "X = (1,)\nX = (1, 2)\n"
         "Y = make()\n"
         "Z = (*STATES, 3)\n"
         "W = {a, b}\n"
         "class E(Enum):\n    A = 1\n    B = 1\n"
         "from enum import Flag\n"
         "class F(Flag):\n    A = 1\n    B = 2\n    C = 3\n"
         "class P(Enum):\n    _priv = 1\n    X = 2\n"
         "class G(Enum):\n    _ignore_ = ['tmp']\n    tmp = 5\n    Q = 1\n"
         "M = {'a'}\nM |= {'b'}\n"
         "L = ['a']\nL.append('b')\n"
         "import enum\n"
         "class MA(enum.Enum):\n    A = B = 1\n"
         "class TA(enum.Enum):\n    A, B = 1, 2\n"
         "class IB(enum.Enum):\n    A = 1\n    if True:\n        B = 2\n"
         "class AD(enum.IntEnum):\n    A = enum.auto()\n    B = 1\n"
         "R1 = (1, 2, 3)\ntry:\n    import nonexistent\nexcept ImportError:\n    R1 = (1,)\n"
         "R2 = (1, 2, 3)\ndef reload():\n    global R2\n    R2 = (1,)\n"
         "R3 = (1, 2, 3)\nR3, R9 = (1,), 2\n"
         "R4 = (1, 2, 3)\ndel R4\n"
         "R5 = [1, 2, 3]\nR5.__iadd__([4])\n"
         "V1 = (1, 2, 3)\ndef fv(a=(V1 := (1,))):\n    pass\n"
         "V2 = (1, 2, 3)\nclass CV((V2 := object)):\n    pass\n"
         "V3 = (1, 2, 3)\nmatch (7,):\n    case [V3]:\n        pass\n"
         "V4 = (1, 2, 3)\ntry:\n    raise ValueError\nexcept ValueError as V4:\n    pass\n")
    cases = [("[count:src/u.py::NOPE=1]", "找不到"), ("[count:src/u.py::X=2]", "不只一次"),
             ("[count:src/u.py::Y=1]", "不是字面值"), ("[count:src/u.py::Z=3]", "展開"),
             ("[count:src/u.py::W=2]", "不是常數"), ("[count:src/u.py::E=2]", "別名"),
             ("[count:src/a.js::K=1]", "Python"), ("[count:src/missing.py::K=1]", "不在"),
             ("[count:src/bad.py::K=1]", "解不開"), ("[count:K=1]", "路徑"), ("[count:src/u.py::X=abc]", "整數"),
             # 代碼審 code-數量標記檢查 r1 正確性席 F1、F4、F5:Flag 組合值、底線開頭的成員、_ignore_、定義後又被改過、數字太長
             ("[count:src/u.py::F=2]", "Flag"), ("[count:src/u.py::P=2]", "底線"), ("[count:src/u.py::G=1]", "_ignore_"),
             ("[count:src/u.py::M=2]", "改過"), ("[count:src/u.py::L=2]", "改過"),
             ("[count:src/u.py::X=" + "9" * 5000 + "]", "整數"),
             # 代碼審 code-數量標記檢查-2 r2 正確性席 F1–F3:列舉本體看不懂的語句、auto() 與明寫值混用、名稱在別處被重新綁定
             ("[count:src/u.py::MA=1]", "看不懂"), ("[count:src/u.py::TA=2]", "看不懂"), ("[count:src/u.py::IB=2]", "看不懂"),
             ("[count:src/u.py::AD=1]", "auto"), ("[count:src/u.py::R1=1]", "改過"), ("[count:src/u.py::R2=1]", "改過"),
             ("[count:src/u.py::R3=1]", "改過"), ("[count:src/u.py::R4=3]", "改過"), ("[count:src/u.py::R5=4]", "改過"),
             # 代碼審 code-數量標記檢查-2 r3 正確性席 F2、F3:函式預設值與類別基底裡的海象、match 捕捉、except as 也會重新綁定
             ("[count:src/u.py::V1=1]", "改過"), ("[count:src/u.py::V2=3]", "改過"), ("[count:src/u.py::V3=3]", "改過"),
             ("[count:src/u.py::V4=3]", "改過"),
             # code-數量標記檢查-3 r1 正確性席 F2:星號 import 可能蓋掉名稱,名稱卻不出現
             ("[count:src/s.py::S=2]", "改過")]
    body = "".join(f"第{i}條 {tag}\n" for i, (tag, _w) in enumerate(cases))
    root, vault = _ct_repo(body, files={"src/u.py": u, "src/a.js": "const K = [1];\n", "src/bad.py": "def (:\n",
                                        "src/s.py": "S = (1, 2)\nfrom os import *\n"})
    d, err = _ct_scan(vault)
    found = [f for f in (d or {}).get("findings", []) if f["kind"] == "count"]
    check("①判不了的一條都不列成對不上", d is not None and not found, str(found) + str(err or ""))
    probs = (d or {}).get("problems", [])
    for i, (tag, word) in enumerate(cases):
        hit = [p["why"] for p in probs if p["text"].startswith(f"第{i}條 ")]
        check(f"②{tag} 列成問題、原因講「{word}」", len(hit) == 1 and word in hit[0], str(hit))


def t_inline_visible_single_source():
    """_strip_inline_markup 重構後跟舊公式逐字一樣(含原文本來就有的 NUL),位置不動版本拿掉被遮的字後也一樣
    (代碼審 code-數量標記檢查-2 r3 架構對齊席 Z1 抽出唯一本體;code-數量標記檢查-3 r1 正確性席 F1:原本用 NUL 當遮罩,
    原文的 NUL 也被刪)。

    翻紅釘:改回用 NUL 遮罩再整串刪 NUL → ②紅;兩邊任一支自己算 → ①或③紅。"""
    print("t_inline_visible_single_source")
    import random
    m = _load_lumos_inproc()

    def old(line):
        t = m.INLINE_CODE_RE.sub("", m._DOUBLE_BACKTICK_RE.sub("", line))
        return (t.split("`", 1)[0], True) if "`" in t else (t, False)
    rnd = random.Random(20261004)
    alpha = ["`", "``", "```", "a", "5", " ", "[count:x.py::K=5]", "\n", "\0"]
    bad, dbl, unclosed = [], 0, 0
    for _ in range(20000):
        ln = "".join(rnd.choice(alpha) for _ in range(rnd.randint(0, 12)))
        dbl += "``" in ln
        unclosed += old(ln)[1]
        mask = m._inline_visible_mask(ln)
        if m._strip_inline_markup(ln) != old(ln) or len(mask) != len(ln):
            bad.append(ln)
    check("前提:隨機樣本裡雙反引號與未閉合反引號都夠多", dbl > 1000 and unclosed > 1000, (dbl, unclosed))
    check("①重構後跟舊公式逐字一樣、遮罩版長度不變", not bad, [repr(b) for b in bad[:3]])
    check("②原文本來就有的 NUL 照留", m._strip_inline_markup("[test:a\0b]") == ("[test:a\0b]", False))
    check("③遮罩版只遮行內程式碼", m._inline_visible_mask("a `b` c") == "a \0\0\0 c")


def t_count_tag_places():
    """[S3] 圍欄與行內程式碼裡的標籤不評估;表格行照評估;已標 [status:superseded] 的摘要行不評估。

    翻紅釘:不剝行內程式碼 → 多一筆,①紅;跳過表格行 → 少一筆,①紅。"""
    print("t_count_tag_places")
    body = ("```\n範例 [count:src/st.py::KINDS=9]\n```\n"
            "行內 `[count:src/st.py::KINDS=9]` 不算\n"
            "| 欄 | 表格裡 [count:src/st.py::KINDS=9] |\n")
    summary = "KEY:舊的 [count:src/st.py::KINDS=9] [status:superseded] [被取代:無 測試]"
    root, vault = _ct_repo(body, summary=summary)
    d, err = _ct_scan(vault)
    got = [f["text"] for f in (d or {}).get("findings", []) if f["kind"] == "count"]
    check("①只有表格行那一筆", len(got) == 1 and got[0].startswith("| 欄 |"), str(got) + str(err or ""))


def t_count_tag_doctor():
    """[S4] doctor 存量漂移段列數量標記總數與寫錯的處數;不評估數字、不影響結束碼。

    翻紅釘:Z 段不數標籤 → ①紅;doctor 去評估數字 → ③紅(會印「對不上」)。"""
    print("t_count_tag_doctor")
    root, vault = _ct_repo("無標籤\n")
    rc0 = run(vault, "doctor").returncode
    (vault / "Systems" / "Cnt.md").write_text(
        (vault / "Systems" / "Cnt.md").read_text(encoding="utf-8")
        + "有 5 種 [count:src/st.py::KINDS=5]\n寫錯 [count:K=1]\n", encoding="utf-8")
    rd = run(vault, "doctor")
    check("①Z 段列數量標記總數與寫錯的", "數量標記 2 處" in rd.stdout and "寫錯的 1 處" in rd.stdout, rd.stdout[-1500:])
    check("②不影響結束碼", rd.returncode == rc0, (rc0, rd.returncode))
    check("③doctor 不評估數字", "寫 5、現在是 2" not in rd.stdout, rd.stdout[-600:])


def t_count_tag_fix():
    """[S5] drift fix --kind count 把標籤與句子裡恰好一個的舊數字改成現值、記修復帳;句子裡的舊數字找不到或不只一個擋下不寫;
    已吻合回報不用改;drift ack --kind count 讓那一筆列在已表態。

    翻紅釘:只改標籤不改句子 → ①紅;句子有兩個舊數字也照改 → ③紅。"""
    print("t_count_tag_fix")
    body = ("有 5 種類型 [count:src/st.py::KINDS=5]\n"
            "共 5 項另有 5 個 [count:src/st.py::STATES=5]\n"
            "沒有數字的句子 [count:src/st.py::D=5]\n"
            "已經對 3 種 [count:src/st.py::FS=4]\n"
            "對的 4 個 [count:src/st.py::FS=4]\n"
            "空白版 5 種 [count:src/st.py::KINDS = 5]\n"
            "前導零 5 種 [count:src/st.py::KINDS=05]\n"
            "見 F5 說明有5種 [count:src/st.py::KINDS=5] 範例 `[count:src/st.py::KINDS=5]`\n"
            "2026-10-04 起共十種 [count:src/st.py::STATES=10]\n"
            "共 ``5`` 種 [count:src/st.py::FS=5]\n"
            "夾程式碼 5 種 [count:src/st.py::KINDS``x``=5]\n")
    root, vault = _ct_repo(body)
    p = vault / "Systems" / "Cnt.md"
    rc, out = _df_fix(vault, "Systems/Cnt", str(_ct_line(vault, "有 5 種類型")), "--kind", "count")
    txt = p.read_text(encoding="utf-8")
    check("①標籤與句子裡的數字一起改成現值", rc == 0 and "有 2 種類型 [count:src/st.py::KINDS=2]" in txt, out + txt[-400:])
    rows = _df_rows(root)
    check("②記修復帳 kind=count", rows and rows[-1].get("kind") == "count", str(rows[-1:]))
    before = p.read_bytes()
    rc, out = _df_fix(vault, "Systems/Cnt", str(_ct_line(vault, "共 5 項")), "--kind", "count")
    check("③句子裡舊數字不只一個 → 擋下不寫", rc == 2 and p.read_bytes() == before and "不只一個" in out, out)
    rc, out = _df_fix(vault, "Systems/Cnt", str(_ct_line(vault, "沒有數字的句子")), "--kind", "count")
    check("④句子裡找不到舊數字 → 擋下不寫", rc == 2 and p.read_bytes() == before and "找不到" in out, out)
    rc, out = _df_fix(vault, "Systems/Cnt", str(_ct_line(vault, "對的 4 個")), "--kind", "count")
    check("⑤已吻合 → 回報不用改、不寫", rc != 0 and p.read_bytes() == before and "不用改" in out, out)
    ln = _ct_line(vault, "共 5 項")
    r = run(vault, "drift", "ack", "Systems/Cnt", str(ln), "--kind", "count", "--reason", "這句講的是另一件事")
    d, err = _ct_scan(vault)
    acked = [f for f in (d or {}).get("findings", []) if f["kind"] == "count" and f["line"] == ln]
    check("⑥表態後那一筆列在已表態", r.returncode == 0 and acked and acked[0]["acked"] is True, r.stdout + r.stderr + str(acked))
    # 代碼審 code-數量標記檢查 r1 正確性席 F2:標籤寫成 = 5、=05 時原本只改了句子、標籤沒動,寫進去才在驗證時擋下
    for needle, want in (("空白版", "空白版 2 種 [count:src/st.py::KINDS=2]"), ("前導零", "前導零 2 種 [count:src/st.py::KINDS=2]")):
        rc, out = _df_fix(vault, "Systems/Cnt", str(_ct_line(vault, needle)), "--kind", "count")
        check(f"⑦{needle}的標籤照樣改到、整行一致", rc == 0 and want in p.read_text(encoding="utf-8"), out)
    # F3:句子裡的 F5 是識別碼不是數量;行內程式碼裡的範例標籤不能跟著改
    rc, out = _df_fix(vault, "Systems/Cnt", str(_ct_line(vault, "見 F5")), "--kind", "count")
    line = p.read_text(encoding="utf-8").split("\n")[_ct_line(vault, "見 F5") - 1]
    check("⑧識別碼 F5 與行內程式碼裡的範例不動", rc == 0 and line == "見 F5 說明有2種 [count:src/st.py::KINDS=2] 範例 `[count:src/st.py::KINDS=5]`", out + line)
    # 代碼審 code-數量標記檢查-2 r2 正確性席 F4、F5:日期裡的數字、雙反引號裡看不見的數字都不是句子數字 → 找不到、擋下不寫
    for needle in ("2026-10-04 起", "共 ``5`` 種"):
        before = p.read_bytes()
        rc, out = _df_fix(vault, "Systems/Cnt", str(_ct_line(vault, needle)), "--kind", "count")
        check(f"⑨{needle}:句子裡沒有看得見的舊數字 → 擋下不寫", rc == 2 and p.read_bytes() == before and "找不到" in out, out)
    # r3 正確性席 F1:標籤裡夾行內程式碼,原本把遮罩字元寫進筆記
    before = p.read_bytes()
    rc, out = _df_fix(vault, "Systems/Cnt", str(_ct_line(vault, "夾程式碼")), "--kind", "count")
    check("⑩標籤裡夾行內程式碼 → 擋下不寫、不寫進遮罩字元", rc == 2 and p.read_bytes() == before and b"\x00" not in p.read_bytes(), out)


def t_drift_born_reads_stop_at_boundary():
    """[S4] 一篇筆記歷史很長、這一世只在最近幾版:版本讀取碰到邊界就停,不讀完整段歷史(一次 32 版)。

    翻紅釘:一次讀完全部版本 → 讀到的版本數 = 歷史長度(80 以上)。"""
    print("t_drift_born_reads_stop_at_boundary")
    m = _load_lumos_inproc()
    root = _dr_repo()
    _nh_file(root, "src/a.py", "x = 1\n")
    for i in range(80):
        _nh_node(root, "Pay", summary="FLOW:a", body=f"第 {i} 版")
        _nh_commit(root, f"v{i}")
    _nh_node(root, "Pay", summary="FLOW:a", body="第 80 版\nREVISIT:[when-file:src/a.py][by:2099-12-31] 最近才寫")
    _nh_commit(root, "寫下")
    w = _na_head(root)
    _nh_node(root, "Pay", summary="FLOW:a", body="第 81 版\nREVISIT:[when-file:src/a.py][by:2099-12-31] 最近才寫")
    _nh_commit(root, "再改")
    head = _na_head(root)
    tenv = m._drift_tree_env(root, head, "docs/kg-knowledge")
    line = next(no for no, _t, _pr in m._probe_lines(m.env_text(tenv, "Systems/Pay.md"))[0])
    f = {"kind": "probe", "path": "Systems/Pay.md", "line": line, "text": "REVISIT:[when-file:src/a.py][by:2099-12-31] 最近才寫",
         "related": [], "why": "x"}
    real, seen = m._nodehome_cat_blobs, []

    def spy(repo_root, specs, timeout=60, pre=()):
        seen.extend(s for s in specs if s.endswith(":docs/kg-knowledge/Systems/Pay.md"))
        return real(repo_root, specs, timeout=timeout, pre=pre)
    m._nodehome_cat_blobs = spy
    try:
        m._drift_born_annotate(root, head, "docs/kg-knowledge", tenv, [f])
    finally:
        m._nodehome_cat_blobs = real
    check("①找對寫下那一版", (f.get("born") or {}).get("commit") == w, f.get("born"))
    check("①讀到的版本數不超過一段(32)", 0 < len(seen) <= 32, len(seen))
    check("②上限跟列樹快取連動:留兩格給終點(代碼審 r1 架構對齊席 Z4)",
          m._DRIFT_BORN_MAX_COMMITS == m._DRIFT_LS_CACHE_MAX - 2, getattr(m, "_DRIFT_LS_CACHE_MAX", None))


def t_drift_when_probes_evaluate_and_trigger():
    """[S9] 條件標記照文法解析、只認正文與摘要的可見行,四種鍵在指定提交的樹上判對(含路徑限定、status 任一值、
    筆記不存在算不成立、Python 帶型別的模組層指定),一行全部成立才算成立;check 以行為篩選單位,終點成立而起點沒有同一條
    或同一條還不成立的算要處理(只改待辦文字仍是同一條、新寫而已成立的也擋),起點早就成立的不列、跟條件無關的推送不擋。

    翻紅釘:check 不看起點(每次都擋成立的)→ ⑦紅;「同一條」改成比整行文字 → ⑧紅;status 不拆 | → ③紅。
    """
    print("t_drift_when_probes_evaluate_and_trigger")
    import pathlib
    m = _load_lumos_inproc()
    # ① 文法與可見行
    txt = ("---\ntype: project\nstatus: doing\nvalid_under: 前提 [when-file:a.py]\nsummary: |-\n"
           "  REVISIT:[when-file:src/a.py][by:2099-01-01] 摘要裡的\n---\n# X\n"
           "- REVISIT:[when-symbol:src/a.py::Foo][when-status:Projects/P=doing|done][by:2099-01-01] 正文列表裡的\n"
           "`REVISIT:[when-file:x.py][by:2099-01-01]` 行內程式碼裡的\n"
           "| REVISIT:[when-file:t.py][by:2099-01-01] | 表格裡的 |\n"
           "```\nREVISIT:[when-file:f.py][by:2099-01-01] 圍欄裡的\n```\n"
           "REVISIT:[when-bogus:x][by:2099-01-01] 鍵寫錯\n"
           "REVISIT:[when-file:ok.py] 沒帶期限\n")
    rows, dead = m._probe_lines(txt)
    got = [(no, pr["conds"], bool(pr["errs"]), pr["by"]) for no, _t, pr in rows]
    check("①摘要與正文列表的條件式認得;行內程式碼、表格、圍欄裡的不算",
          [g[0] for g in got] == [6, 9, 15, 16], str(got))
    check("①解析出鍵與值、期限", got[1][1] == [("symbol", "src/a.py::Foo"), ("status", "Projects/P=doing|done")]
          and got[1][3] == "2099-01-01", str(got[1]))
    check("①不認得的鍵算寫錯;沒帶期限另外看得到", got[2][2] is True and got[3][3] is None, str(got[2:]))
    check("①開頭欄位其他欄、表格行裡的條件標記列成不評估", sorted(d[0] for d in dead) == [4, 11], str(dead))
    # ② ③ 四種鍵的判定
    root = _nh_repo()
    _nh_file(root, "src/a.py", "MAX: int = 3\nclass Foo:\n    async def bar(self):\n        pass\n")
    _nh_file(root, "src/b.kt", "val quota = 1 // Quota\n")
    _nh_file(root, "tests/test_a.py", "def test_ok():\n    assert True\n")
    _nh_node(root, "P_計劃", typ="project", folder="Projects", resp=None, status="doing", summary="KEY:p")
    _nh_commit(root, "tree")
    tip = _na_head(root)
    tenv = m._drift_tree_env(root, tip, "docs/kg-knowledge")
    tr = m._drift_probe_tree(root, tip)
    cases = [(("file", "src/a.py"), True), (("file", "src/none.py"), False),
             (("symbol", "MAX"), True), (("symbol", "Foo"), True), (("symbol", "bar"), True),
             (("symbol", "src/b.kt::quota"), True), (("symbol", "src/a.py::quota"), False), (("symbol", "Nope"), False),
             (("test", "test_ok"), True), (("test", "tests/test_a.py::test_ok"), True), (("test", "MAX"), False),
             (("status", "Projects/P_計劃=done|doing"), True), (("status", "P_計劃=done"), False),
             (("status", "Projects/不存在=doing"), False)]
    bad = [(c, m._drift_probe_one(tr, tenv, *c)) for c, want in cases if m._drift_probe_one(tr, tenv, *c) is not want]
    check("②③四種鍵判對(路徑限定、Python 帶型別指定與方法、status 任一值、筆記不存在)", not bad, str(bad))
    check("②一行多個條件全部成立才算成立", m._drift_probe_line(tr, tenv, (("file", "src/a.py"), ("symbol", "Nope"))) is False
          and m._drift_probe_line(tr, tenv, (("file", "src/a.py"), ("symbol", "MAX"))) is True, "")
    # ④–⑨ 推送判定
    root = _dr_repo(cfg={"drift_check": {"gate": "block"}})
    _nh_file(root, "src/other.py", "x = 1\n")
    _nh_node(root, "Pay", summary="FLOW:a", body="REVISIT:[when-file:src/runner.py][by:2099-12-31] 有啟動程式了要補測試")
    _nh_commit(root, "base")
    b0 = _na_head(root)
    _nh_file(root, "src/other.py", "x = 2\n")
    _nh_commit(root, "無關的改動")
    rc, out = _dr(root, "check", "--diff", f"{b0}..HEAD")
    check("④跟條件無關的推送:不擋", rc == 0 and "probe" not in out, out)
    b1 = _na_head(root)
    _nh_file(root, "src/runner.py", "def main():\n    pass\n")
    _nh_commit(root, "加啟動程式")
    rc, out = _dr(root, "check", "--diff", f"{b1}..HEAD")
    check("⑤這次推送讓條件成立:擋、指到那一行", rc == 1 and "[probe" in out and "Systems/Pay.md" in out, out)
    b2 = _na_head(root)
    _nh_file(root, "src/runner.py", "def main():\n    return 1\n")
    _nh_commit(root, "改啟動程式")
    rc, out = _dr(root, "check", "--diff", f"{b2}..HEAD")
    check("⑦起點早就成立:不列", rc == 0, out)
    _nh_node(root, "Pay", summary="FLOW:a", body="REVISIT:[when-file:src/runner.py][by:2099-12-31] 換個說法的待辦")
    _nh_commit(root, "只改待辦文字")
    rc, out = _dr(root, "check", "--diff", f"{b2}..HEAD")
    check("⑧只改待辦文字仍是同一條、起點早就成立:不列", rc == 0, out)
    b3 = _na_head(root)
    _nh_node(root, "Pay", summary="FLOW:a", body="REVISIT:[when-file:src/runner.py][by:2099-12-31] 換個說法的待辦\n"
             "REVISIT:[when-file:src/other.py][by:2099-12-31] 新寫一條已經成立的")
    _nh_commit(root, "新寫一條已成立的")
    rc, out = _dr(root, "check", "--diff", f"{b3}..HEAD")
    check("⑨新寫一條終點已經成立的條件式:擋", rc == 1 and "src/other.py" in out, out)


def _rv_stage_shape(root):
    """暫存全部、跑一次提交前的筆記形狀擋 → (rc, 輸出)。"""
    import subprocess as sp
    _nh_git(root, "add", "-A")
    r = sp.run([sys.executable, GRAPHCTL, "note-shape", "--staged", "--repo", str(root)], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def t_revisit_misplaced_blocks_new():
    """[S1][S2][S4] 新寫的句中 REVISIT(句子後面、KEY: 前綴、星號、刪除線、核取方塊、表格列、開頭欄位欄名在前、
    行首已是合法 REVISIT 後面再一條)提交時擋、報「回頭條件寫在句中」;獨立一行、開頭欄位清單項的行首形狀不報;
    表格裡帶條件標記已報「條件寫在不評估的地方」的不重報;舊行尾補括號照報(整行層級不扣)。"""
    print("t_revisit_misplaced_blocks_new")
    root = _nh_repo()
    _nh_node(root, "A", body="開頭")
    _nh_commit(root, "base")
    _nh_node(root, "A", body="開頭\nREVISIT:2026-10-05 獨立一行的")
    rc, out = _rv_stage_shape(root)
    check("①前提:獨立一行不擋", rc == 0 and "回頭條件寫在句中" not in out, out[-400:])
    _nh_git(root, "reset", "-q")
    cases = [("句子後面", "這裡承認風險。REVISIT:2026-10-05 回頭看", "body"),
             ("星號", "★REVISIT:[when-file:a.py][by:2026-12-31] 回頭看★", "body"),
             ("刪除線", "~~REVISIT:2026-10-05 不用了~~", "body"),
             ("核取方塊", "- [ ] REVISIT:2026-10-05 回頭看", "body"),
             ("表格列", "| 甲 | REVISIT:2026-10-05 回頭看 |", "body"),
             ("一行兩條", "REVISIT:2026-10-05 先做 A;REVISIT:[when-file:a.py][by:2026-12-31] 再做 B", "body"),
             ("KEY 前綴", "KEY:REVISIT:2026-10-05 回頭看", "summary"),
             ("開頭欄位欄名在前", "why: 已知 REVISIT:2026-10-05 回頭看", "extra")]
    for label, ln, where in cases:
        kw = {"body": "開頭\n" + ln} if where == "body" else ({"summary": ln} if where == "summary" else {"extra": ln, "body": "開頭"})
        _nh_node(root, "A", **kw)
        rc, out = _rv_stage_shape(root)
        check(f"②{label}:擋、報回頭條件寫在句中", rc == 1 and "回頭條件寫在句中" in out, (label, out[-500:]))
        _nh_git(root, "reset", "-q")
    _nh_node(root, "A", extra="followups:\n  - REVISIT:2026-10-05 x", body="開頭")
    rc, out = _rv_stage_shape(root)
    check("③開頭欄位清單項的行首形狀:不報句中", "回頭條件寫在句中" not in out, out[-500:])
    _nh_git(root, "reset", "-q")
    _nh_node(root, "A", body="開頭\n| REVISIT:[when-file:t.py][by:2099-01-01] | 表格 |")
    rc, out = _rv_stage_shape(root)
    check("④表格裡帶條件標記:只報條件寫在不評估的地方、不重報", out.count("條件寫在不評估的地方") == 1
          and "回頭條件寫在句中" not in out, out[-500:])
    _nh_git(root, "reset", "-q")
    # S4:舊行就是句中 REVISIT,只在句尾補括號
    old = "這裡承認風險 `src/a.py:3`。REVISIT:2026-10-05 回頭看"
    root2 = _nh_repo()
    _nh_node(root2, "B", body=old)
    _nh_commit(root2, "old")
    _nh_node(root2, "B", body=old + "(更正:2026-10-03 已改 [來源:人工])")
    rc, out = _rv_stage_shape(root2)
    check("⑤舊行尾補括號:行號引用照片段扣掉(配對成立)、句中 REVISIT 照報", rc == 1 and "回頭條件寫在句中" in out
          and "程式行號引用" not in out, out[-500:])


def t_revisit_misplaced_ignores_mentions():
    """[S3] 只是提到這個字、行內程式碼裡、圍欄裡、在一對引號裡面的,不報。"""
    print("t_revisit_misplaced_ignores_mentions")
    root = _nh_repo()
    _nh_node(root, "A", body="開頭")
    _nh_commit(root, "base")
    _nh_node(root, "A", body="開頭\n寫成 REVISIT 行就會被讀\n範例 `REVISIT:2026-01-01 x` 照寫\n```\n句子 REVISIT:2026-01-01 x\n```\n"
                             "像「REVISIT:2027-01-01 x」這樣\n例如「例:REVISIT:2027-01-01 x」這樣\n他寫 “REVISIT:2027-01-01 x” 這樣")
    rc, out = _rv_stage_shape(root)
    check("①提到、行內程式碼、圍欄、引號裡:都不報", rc == 0 and "回頭條件寫在句中" not in out, out[-500:])
    m = _load_lumos_inproc()
    check("②前提:同一句拿掉引號就算句中", m._revisit_misplaced("例:REVISIT:2027-01-01 x") != [], "")


def t_revisit_misplaced_review_r1():
    """代碼審 r1:落單的引號(後面沒有收)不把後面的句中 REVISIT 算成範例;格式壞損的行同一行後面的句中 REVISIT 一次報完;
    結案文法只在正文與摘要查(開頭欄位清單項寫錯的結案標記不報,跟日期與條件文法同範圍);Z 段說「行」。"""
    print("t_revisit_misplaced_review_r1")
    m = _load_lumos_inproc()
    check("①落單的半形引號:後面的句中 REVISIT 照算", m._revisit_misplaced('長 5" 的管子。REVISIT:2026-10-05 x') != [], "")
    check("②落單的開引號:後面的句中 REVISIT 照算", m._revisit_misplaced("「沒收的引號 REVISIT:2026-10-05 x") != [], "")
    check("③前提:收好的全形引號裡照樣不算", m._revisit_misplaced("他寫 “REVISIT:2027-01-01 x” 這樣") == [], "")
    check("③b 半形引號整類不認(分不出開收,代碼審 r2 兩席):落單 5 吋後面另有一對引號照算句中",
          m._revisit_misplaced('長 5" 的管子。REVISIT:2026-10-05 x 他說 "好" 然後') != []
          and m._revisit_misplaced('他寫 "REVISIT:2027-01-01 x" 這樣') != [], "")
    v = m._ns_revisit_violations("REVISIT:2026-9-1 x;REVISIT:2026-10-05 y", "body", True)
    check("④壞損行後面的句中 REVISIT 一次報完", {r for r, _f, _x in v} == {"回頭條件格式不合", "回頭條件寫在句中"}, v)
    v = m._ns_revisit_violations("  - REVISIT:2026-10-05 x [closed:2026-13-45 好好好好]", "other", True)
    check("⑤開頭欄位清單項的結案標記不查(同日期與條件文法的範圍)", v == [], v)
    v = m._ns_revisit_violations("REVISIT:2026-10-05 x [closed:2026-13-45 好好好好]", "body", True)
    check("⑥前提:正文照查", [r for r, _f, _x in v] == ["結案標記寫錯"], v)
    root = _nh_repo()
    _nh_node(root, "A", body="開頭\n承認。REVISIT:2026-10-05 a;REVISIT:2026-10-06 b")
    _nh_commit(root, "x")
    rd = run(root / "docs" / "kg-knowledge", "doctor")
    check("⑦Z 段說「寫在句中的 REVISIT 1 行」", "寫在句中的 REVISIT 1 行" in rd.stdout, rd.stdout[-500:])


def t_revisit_misplaced_linear():
    """句中判定整行只掃一遍引號(代碼審前效能檢查:原本每一處都從行首重數,一行四萬處要 40 秒):十倍長的行耗時不到 30 倍,
    取三次最快的壓掉機器抖動;前提:每一處都真的被判成句中。"""
    print("t_revisit_misplaced_linear")
    import time
    m = _load_lumos_inproc()

    def timed(n):
        line = "文字「x」 REVISIT:2026-10-05 a " * n
        t0 = time.perf_counter()
        r = m._revisit_misplaced(line)
        return time.perf_counter() - t0, len(r)
    small, n1 = min(timed(2000) for _ in range(3))
    big, n2 = min(timed(20000) for _ in range(3))
    check("①前提:每一處都判成句中", n1 == 2000 and n2 == 20000, (n1, n2))
    check("②十倍長的行耗時不到 30 倍", big < 30 * max(small, 1e-4), (small, big))


def t_doctor_revisit_lists_misplaced():
    """[S5] 存量的句中 REVISIT:doctor Z 段第一行帶「寫在句中的 REVISIT N 處」與前 3 筆、改法;既有「寫在不評估的地方」
    的數不變;drift scan 的問題清單不變;什麼都沒有時 Z 段整段不印。"""
    print("t_doctor_revisit_lists_misplaced")
    import json as _j
    root = _nh_repo()
    _nh_node(root, "A", body="開頭")
    _nh_commit(root, "base")
    vault = root / "docs" / "kg-knowledge"
    rd0 = run(vault, "doctor")
    check("①前提:沒有任何回頭條件時 Z 段不印句中", "寫在句中的 REVISIT" not in rd0.stdout, rd0.stdout[-400:])
    s0 = _j.loads(run(vault, "drift", "scan", "--json").stdout)
    _nh_node(root, "A", body="開頭\n承認一件事。REVISIT:2026-10-05 回頭看\n| REVISIT:[when-file:t.py][by:2099-01-01] | 表格 |\n"
                             "另一句 REVISIT:2026-11-01 也回頭")
    _nh_commit(root, "存量")
    rd = run(vault, "doctor")
    z = [ln for ln in rd.stdout.split("\n") if "寫在句中的 REVISIT" in ln]
    check("②Z 段帶句中 2 行與位置、改法", len(z) == 1 and "寫在句中的 REVISIT 2 行" in z[0] and "Systems/A:" in z[0]
          and "[closed:日期 理由]" in z[0], rd.stdout[-800:])
    check("③既有「寫在不評估的地方」只算表格那 1 處", "寫在不評估的地方 1 處" in rd.stdout, rd.stdout[-800:])
    s1 = _j.loads(run(vault, "drift", "scan", "--json").stdout)
    check("④drift scan 的問題清單只多表格那一筆、不多句中的", len(s1["problems"]) == len(s0["problems"]) + 1
          and not any("句中" in x["why"] for x in s1["problems"]), s1["problems"])


def t_revisit_closed_silences():
    """[S6][S7] 合格的結案標記:日期式到期 E5 不唸、不算壞行(日期後第一個或行尾);寫錯的照唸;條件式已成立時推送判定與
    drift scan 不列、夾在條件與 [by:] 中間 [by:] 照讀;同一個範圍裡拿掉結案標記會被點名「這次新寫…已經成立」。"""
    print("t_revisit_closed_silences")
    import datetime as _dt, json as _j
    past = (_dt.datetime.now(_dt.timezone.utc).date() - _dt.timedelta(days=5)).isoformat()
    v = mkvault()
    write(v, "Projects/結案甲_計劃.md", "type: project\ntags:\n  - type/project",
          f"# 結案甲_計劃\nREVISIT:{past} 到期的沒結案\nREVISIT:{past} [closed:2026-10-03 已改用新閘道] 日期後第一個\n"
          f"REVISIT:{past} 行尾結案 [closed:2026-10-03 已改用新閘道]\nREVISIT:{past} 寫錯的 [closed:2026-10-03 好]\n")
    r = run(v, "doctor")
    e5 = r.stdout.split("[E5]")[1].split("\n[")[0] if "[E5]" in r.stdout else ""
    check("①合格結案的不唸、寫錯的照唸、沒結案的照唸", "2 件回訪到期" in e5 and "日期後第一個" not in e5 and "行尾結案" not in e5
          and "寫錯的" in e5 and "到期的沒結案" in e5 and "壞損" not in e5, e5[:600])
    root = _dr_repo(cfg={"drift_check": {"gate": "block"}})
    _nh_file(root, "src/other.py", "x = 1\n")
    _nh_node(root, "Pay", summary="FLOW:a", body="開頭")
    _nh_commit(root, "base")
    b0 = _na_head(root)
    _nh_node(root, "Pay", summary="FLOW:a", body="開頭\nREVISIT:[when-file:src/other.py][closed:2026-10-03 已改用新閘道][by:2099-12-31] 夾在中間")
    _nh_commit(root, "新寫已成立但結案")
    rc, out = _dr(root, "check", "--diff", f"{b0}..HEAD")
    check("②條件已成立、合格結案(夾在中間):推送不擋", rc == 0, out[-400:])
    m = _load_lumos_inproc()
    pr = m._probe_parse("[when-file:src/other.py][closed:2026-10-03 已改用新閘道][by:2099-12-31] 夾在中間")
    check("③夾在中間時 [by:] 照讀得到", pr["by"] == "2099-12-31" and not pr["errs"], pr)
    vault = root / "docs" / "kg-knowledge"
    d = _j.loads(run(vault, "drift", "scan", "--json").stdout)
    check("④drift scan 不列已結案的", not [f for f in d["findings"] if f["kind"] == "probe"], d["findings"])
    b1 = _na_head(root)
    _nh_node(root, "Pay", summary="FLOW:a", body="開頭\nREVISIT:[when-file:src/other.py][by:2099-12-31] 夾在中間")
    _nh_commit(root, "重新打開")
    rc, out = _dr(root, "check", "--diff", f"{b1}..HEAD")
    check("⑤拿掉結案標記(重新打開):被點名這次新寫已經成立", rc == 1 and "條件已經成立" in out, out[-400:])
    rc0, out0 = _dr(root, "check", "--diff", f"{b0}..{b1}")
    check("⑥對照:沒拿掉前同一段範圍不擋", rc0 == 0, out0[-300:])


def t_revisit_closed_grammar():
    """[S8][S11] 新寫的 REVISIT 行結案標記寫錯(日期壞、緊湊日期、理由不到 4 個實字、一行兩個)擋、報「結案標記寫錯」;
    合格(日期後第一個、行尾)不擋;結案日期在未來不擋;緊貼 REVISIT: 當第一個東西報「回頭條件格式不合」;不是 REVISIT 行的
    [closed: 不看;「已排除」行理由與結案理由用同一支實字計數。"""
    print("t_revisit_closed_grammar")
    root = _nh_repo()
    _nh_node(root, "A", body="開頭")
    _nh_commit(root, "base")
    for label, ln, want in [("日期壞", "REVISIT:2026-10-05 x [closed:2026-13-45 已改用新閘道]", "結案標記寫錯"),
                            ("緊湊日期", "REVISIT:2026-10-05 x [closed:20261003 已改用新閘道]", "結案標記寫錯"),
                            ("理由不夠", "REVISIT:2026-10-05 x [closed:2026-10-03 好!!]", "結案標記寫錯"),
                            ("一行兩個", "REVISIT:2026-10-05 [closed:2026-10-03 已改用新閘道] x [closed:2026-10-03 再寫一個理由]", "結案標記寫錯"),
                            ("緊貼開頭", "REVISIT:[closed:2026-10-03 已改用新閘道] x", "回頭條件格式不合")]:
        _nh_node(root, "A", body="開頭\n" + ln)
        rc, out = _rv_stage_shape(root)
        check(f"①{label}:擋、報{want}", rc == 1 and want in out, (label, out[-400:]))
        _nh_git(root, "reset", "-q")
    _nh_node(root, "A", body="開頭\nREVISIT:2026-10-05 [closed:2026-10-03 已改用新閘道] x\nREVISIT:2026-10-06 y [closed:2099-01-01 未來日期也收]\n"
                             "REVISIT:[when-file:a.py][by:2099-12-31] z [closed:2026-10-03 已改用新閘道]\n一般句子 [closed: #123] 不看")
    rc, out = _rv_stage_shape(root)
    check("②合格(日期後第一個、行尾、條件式行尾)、未來日期、非 REVISIT 行:不擋", rc == 0, out[-500:])
    m = _load_lumos_inproc()
    check("③實字計數共用:「已排除」行照舊", m._excluded_line("已排除:金流:只讀筆記")[2] is True
          and m._excluded_line("已排除:金流:a.b")[2] is False and m._real_chars("a,b c!d") == 4, "")
    import inspect
    check("④_excluded_line 呼叫共用的 _real_chars", "_real_chars(" in inspect.getsource(m._excluded_line), "")


def t_revisit_closed_issue_listing():
    """[S9][S10] Issue 改成結案值時列出的回頭條件不含已寫合格結案標記的那幾行,提示提到 [closed:日期 理由];
    drift ack --kind probe 指到已結案的行拒絕。"""
    print("t_revisit_closed_issue_listing")
    v = mkvault()
    (v / "Issues").mkdir()
    write(v, "Issues/I.md", "type: issue\nstatus: open",
          body="# I\nREVISIT:2099-01-01 還要回頭的\nREVISIT:2099-01-01 不用了 [closed:2026-10-03 已改用新閘道]\n")
    r = run(v, "set", "Issues/I", "status", "done")
    check("①只列沒結案的那一行、提示提到結案寫法", "還留著 1 行回頭條件" in r.stdout and "還要回頭的" in r.stdout
          and "不用了" not in r.stdout and "[closed:日期 理由]" in r.stdout, r.stdout)
    root = _nh_repo()
    _nh_node(root, "A", body="REVISIT:[when-file:a.py][by:2099-12-31] 結案的 [closed:2026-10-03 已改用新閘道]\n"
                             "REVISIT:[when-file:b.py][by:2099-12-31] 沒結案的")
    _nh_commit(root, "c")
    vault = root / "docs" / "kg-knowledge"
    lines = (vault / "Systems" / "A.md").read_text(encoding="utf-8").split("\n")
    n1 = next(i for i, ln in enumerate(lines, 1) if "結案的" in ln and "沒結案" not in ln)
    n2 = next(i for i, ln in enumerate(lines, 1) if "沒結案的" in ln)
    r = run(vault, "drift", "ack", "Systems/A", str(n1), "--kind", "probe", "--reason", "測試照留這一行")
    check("②已結案的行:拒絕表態", r.returncode == 2 and "已經寫了結案標記" in (r.stdout + r.stderr), r.stdout + r.stderr)
    r = run(vault, "drift", "ack", "Systems/A", str(n2), "--kind", "probe", "--reason", "測試照留這一行")
    check("③前提:沒結案的行照常表態", r.returncode == 0, r.stdout + r.stderr)


def t_note_shape_ledger_rules():
    """[S12] 筆記形狀擋擋下的治理帳事件在 extra 帶 rules(按規則名各幾條),整行不超過 4 KB。"""
    print("t_note_shape_ledger_rules")
    import json as _j
    root = _nh_repo()
    _nh_node(root, "A", body="開頭")
    _nh_commit(root, "base")
    _nh_node(root, "A", body="開頭\n承認。REVISIT:2026-10-05 回頭看\n又一句。REVISIT:2026-10-06 回頭看\nREVISIT:2026-10-05 x [closed:2026-10-03 好]")
    rc, _out = _rv_stage_shape(root)
    gl = root / "docs" / ".governance-log.jsonl"
    evs = [_j.loads(ln) for ln in gl.read_text(encoding="utf-8").splitlines() if ln.strip()] if gl.exists() else []
    ev = [e for e in evs if e.get("gate") == "note-shape" and e.get("kind") == "blocked"]
    e = ev[-1] if ev else {}
    check("①擋下事件帶 rules 規則別計數", rc == 1 and e.get("rules") == {"回頭條件寫在句中": 2, "結案標記寫錯": 1}, e)
    check("②整行不超過 4 KB", len((_j.dumps(e, ensure_ascii=False) + "\n").encode()) <= 4096, "")


def t_note_shape_revisit_needs_date_or_probe():
    """[S10] 新寫的 REVISIT 行第一個位置不是日期也不是條件標記、條件標記寫錯、條件式沒帶 [by:]、條件寫在不評估的地方
    (開頭欄位其他欄、表格行)時筆記形狀擋擋下;圍欄裡的與舊行不管。

    翻紅釘:拿掉 _ns_revisit_violations 的呼叫 → ①–④紅;_notelines_new 不收 other → ④開頭欄位那條紅。
    """
    print("t_note_shape_revisit_needs_date_or_probe")
    import subprocess as sp
    root = _nh_repo()
    _nh_node(root, "A", body="REVISIT:2099-01-01 舊的日期式")
    _nh_commit(root, "base")
    _nh_node(root, "A", extra="valid_under: 前提 [when-file:a.py]",
             body="REVISIT:2099-01-01 舊的日期式\nREVISIT:下次再看\nREVISIT:[when-bogus:x][by:2099-01-01] 鍵寫錯\n"
                  "REVISIT:[when-file:ok.py] 沒帶期限\n| REVISIT:[when-file:t.py][by:2099-01-01] | 表格 |\n"
                  "```\nREVISIT:圍欄裡隨便寫\n```\nREVISIT:[when-file:good.py][by:2099-01-01] 合格的")
    _nh_git(root, "add", "-A")
    r = sp.run([sys.executable, GRAPHCTL, "note-shape", "--staged", "--repo", str(root)], capture_output=True, text=True)
    out = r.stdout + r.stderr
    check("①開頭不是日期也不是條件:擋", "回頭條件格式不合" in out and "下次再看" in out, out)
    check("②條件鍵寫錯:擋", "when-bogus" in out, out)
    check("③沒帶期限:擋", "沒帶期限" in out, out)
    check("④開頭欄位其他欄與表格裡的條件:擋", out.count("條件寫在不評估的地方") == 2, out)
    check("⑤圍欄裡的、合格的、舊行:不擋", "圍欄裡隨便寫" not in out and "good.py" not in out and "舊的日期式" not in out, out)
    check("⑥有違規 rc1", r.returncode == 1, out)


def t_doctor_revisit_skips_probe_lines():
    """[S11] doctor 的 E5 不把條件式回頭條件算成格式壞損、把它的 [by:] 當日期判到期;沒到期也沒壞行時照舊整段不印。

    翻紅釘:E5 不認條件式 → ①紅(算成壞損);不看 [by:] → ②紅。
    """
    print("t_doctor_revisit_skips_probe_lines")
    v = mkvault()
    write(v, "Systems/A.md", "type: system\nstatus: doing", body="# A\nREVISIT:[when-file:x.py][by:2099-01-01] 還沒到期\n")
    r = run(v, "doctor")
    check("①條件式不算壞損、沒到期:E5 整段不印", "[E5]" not in r.stdout, r.stdout[-600:])
    write(v, "Systems/B.md", "type: system\nstatus: doing", body="# B\nREVISIT:[when-file:y.py][by:2020-01-01] 已經到期的\n")
    r = run(v, "doctor")
    check("②[by:] 到期照 E5 唸", "[E5]" in r.stdout and "已經到期的" in r.stdout and "壞損" not in r.stdout, r.stdout[-800:])


def t_note_audit_skips_conditional_revisit():
    """[S12] 筆記內容審算待審行時排除條件式回頭條件,日期式照審。

    翻紅釘:拿掉 _note_audit_items 那段排除 → ①紅。
    """
    print("t_note_audit_skips_conditional_revisit")
    m = _load_lumos_inproc()
    root, base = _na_repo()
    _na_body(root, ["REVISIT:[when-file:src/a.py][by:2099-01-01] 條件式的", "REVISIT:2099-01-01 現在沒有權限檢查,之後補"])
    _nh_commit(root, "new")
    got = m._note_audit_items(root, base, _na_head(root), _NA_VAULT)
    texts = [it["text"] for it in got[0]] if got else []
    check("①條件式回頭條件不送審", not any("條件式的" in t for t in texts), str(texts))
    check("②日期式照審", any("現在沒有權限檢查" in t for t in texts), str(texts))
