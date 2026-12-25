# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_026_quote_full:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── Java 補棧(2026-09-12,Projects/Java補棧_計劃;★尚無真 Java 專案,只有這裡的合成樣本★)──
def t_java_profile_discovery():
    """java-junit profile:@Test/@ParameterizedTest/@RepeatedTest 標註的 void 方法認得,
    JUnit4 的 `@Test public void`、帶大括號的參數化註解(@ValueSource(ints = {1,2}))都要收得到;
    沒標註的 void 方法不收;註解裡的假測試剝掉。★帶大括號那條是 Kotlin 版正則抓不到的★——
    Kotlin 那條用 [^{]*? 會在 {1,2} 斷掉,Java 版改用非貪婪 .*? 才收得到。
    ★r1 折入★:⑨字串字面裡的假方法名不收、真測試不會被跳過(資安席與正確性席 blocker:
    @DisplayName 裡出現 void x( 會讓真測試整支消失,而沒掛註解的空方法被當成真證據放行);
    ⑩@Test 當 meta-annotation 用在註解型別上不收;⑪@Test 標在非 void 方法上不會抓到下一個方法;
    ⑫中文方法名收得到(邊界席 minor)。
    翻紅釘:把 JAVA_TEST_RE 的括號感知中段換回無界 .*? → ⑨⑩⑪翻紅;
    把 exts 從 .java 改掉 → ①②③⑥⑦翻紅(★不是⑤★——⑤斷言的是「某些名字不在集合裡」,
    掃不到檔時集合為空,那句話照樣成立,r1 測試品質席抓到原本寫錯的編號)。"""
    m = _load_lumos()
    root = Path(tempfile.mkdtemp(prefix="gctl-javaprof-"))
    (root / "src" / "test" / "java" / "shop").mkdir(parents=True)
    (root / "src" / "test" / "java" / "shop" / "CheckoutTest.java").write_text(
        "package shop;\n"
        "import org.junit.jupiter.api.Test;\n"
        "class CheckoutTest {\n"
        "    @Test\n    void totalIncludesTax() { assertEquals(1, 1); }\n"
        "    @ParameterizedTest\n    @ValueSource(ints = {1, 2, 3})\n"
        "    void handlesQuantities(int n) { }\n"
        "    @Test\n    public void legacyJUnit4Style() throws Exception { }\n"
        "    void makeSut() { }\n"
        "    // @Test void commentedOut() {}\n"
        "    /* @Test void inBlockComment() {} */\n"
        "}\n", encoding="utf-8")
    prof = dict(m.TEST_PROFILES["java-junit"])
    got = m.discover_test_methods(root, prof)
    check("java ①@Test void 認得", "totalIncludesTax" in got, f"{got}")
    check("java ②參數化註解帶大括號也認得(Kotlin 版正則在這裡會漏)", "handlesQuantities" in got, f"{got}")
    check("java ③JUnit4 的 public void 認得", "legacyJUnit4Style" in got, f"{got}")
    check("java ④沒標註的 void 方法不收", "makeSut" not in got, f"{got}")
    check("java ⑤註解裡的假測試剝掉", "commentedOut" not in got and "inBlockComment" not in got, f"{got}")
    check("java ⑥profile 只吃 .java(不搶 .kt)", prof["exts"] == {".java"}, str(prof["exts"]))
    g = m._stack_guess()[".java"]
    check("java ⑦init 猜得到測試 profile,符號 profile 借 kotlin 且不再標『猜得很弱』",
          g["test"] == "java-junit" and g["symbol"] == "kotlin" and g["symbol_weak"] is False, str(g))
    check("java ⑧骨架有一條只跑單支測試的指令", "{method}" in m._SKELETON_RUN_CMD.get("java-junit", ""),
          str(m._SKELETON_RUN_CMD.get("java-junit")))
    # ★r1 資安席/正確性席 blocker 的翻紅釘★:字串字面沒剝 + 中段無界,兩件事合起來的後果是
    # 「真測試整支消失」與「沒掛註解的空方法被當成可執行證據」。造一支同時踩到兩種的檔。
    (root / "src" / "test" / "java" / "shop").mkdir(parents=True, exist_ok=True)
    (root / "src" / "test" / "java" / "shop" / "WeirdTest.java").write_text(
        "package shop;\n"
        "class WeirdTest {\n"
        "    @Test\n    @DisplayName(\"should call void run() properly\")\n"
        "    void realTargetMethod() { assertTrue(true); }\n\n"
        "    @Test\n    boolean returnsNonVoidByMistake() { return true; }\n\n"
        "    void unrelatedHelperFarBelow() { doStuff(); }\n"
        "}\n", encoding="utf-8")
    got2 = m.discover_test_methods(root, prof)
    check("java ⑨帶字串的註解不會讓真測試消失,也不會把字串裡的字當成方法名",
          "realTargetMethod" in got2 and "run" not in got2, f"{sorted(got2)}")
    check("java ⑪@Test 標在非 void 方法上,不會改抓到後面無關的方法",
          "unrelatedHelperFarBelow" not in got2, f"{sorted(got2)}")
    (root / "src" / "test" / "java" / "shop" / "MetaTest.java").write_text(
        "package shop;\n"
        "import java.lang.annotation.*;\n"
        "@Test\n@Retention(RetentionPolicy.RUNTIME)\n@interface FastTest {}\n"
        "class Helper { void setUp() { } }\n", encoding="utf-8")
    got3 = m.discover_test_methods(root, prof)
    check("java ⑩@Test 當成別的註解的組成部分時,不會把後面的方法當測試",
          "setUp" not in got3, f"{sorted(got3)}")
    (root / "src" / "test" / "java" / "shop" / "CjkTest.java").write_text(
        "package shop;\nclass CjkTest {\n    @Test\n    void 測試付款成功() { }\n}\n", encoding="utf-8")
    got4 = m.discover_test_methods(root, prof)
    check("java ⑫中文方法名也收得到(Java 識別字允許非 ASCII)", "測試付款成功" in got4, f"{sorted(got4)}")


def t_test_regex_scan_bounded():
    """[r1 折入 2026-09-12]測試方法正則不准在「找不到目標」的檔上掃到天邊。
    三席各自量到同一件事:JAVA_TEST_RE 的無界 .*? 讓每個配不到的 @Test 都掃到檔尾,
    1MB 的檔要 43 秒;而這支掃描每次健檢、每次推送前都會跑,卡住就等於閘不存在。
    Kotlin 那條 [^{]*? 在「整檔沒有大括號」時同病(席位實測 47 秒),一起釘。
    翻紅釘:把任一條的中段換回無界寫法 → 對應那條超時翻紅。"""
    import time as _t
    m = _load_lumos()
    for name, re_obj, marker in (("java", m.JAVA_TEST_RE, "@Test\n"), ("kotlin", m.KOTLIN_TEST_RE, "@Test\n")):
        src = marker * 20000 + ("class X { }\n" if name == "java" else "class X\n")
        t0 = _t.time(); re_obj.findall(src); spent = _t.time() - t0
        check(f"{name} 兩萬個註解都配不到目標時,掃描要在 2 秒內結束(量到 {spent:.2f}s)",
              spent < 2.0, f"{spent:.3f}s")


def t_dart_profile_discovery():
    """dart profile:test('名')/testWidgets('名') 認得,註解裡的假測試剝掉,不搶別的副檔名。
    ★符號形狀不能借 Kotlin★:Flutter 的 State 類幾乎都是底線開頭的私有類別(_HomePageState),
    Kotlin 那條 ^[A-Z] 會讓筆記裡最常被點名的那種類別一律「查無」。
    翻紅釘:把 dart 的 symbol profile 拿掉 → ⑤翻紅(init 會退回借別人的並標「猜得很弱」);
    把 shape_re 的前置底線拿掉 → ⑥翻紅。"""
    import re as _re
    m = _load_lumos()
    root = Path(tempfile.mkdtemp(prefix="gctl-dartprof-"))
    (root / "test").mkdir(parents=True)
    (root / "test" / "cart_test.dart").write_text(
        "import 'package:flutter_test/flutter_test.dart';\n"
        "void main() {\n"
        "  test('totalIncludesTax', () { expect(1, 1); });\n"
        "  testWidgets('rendersEmptyState', (tester) async { });\n"
        "  // test('commentedOut', () {});\n"
        "  /* testWidgets('inBlockComment', (t) async {}); */\n"
        "}\n", encoding="utf-8")
    prof = dict(m.TEST_PROFILES["dart"])
    got = m.discover_test_methods(root, prof)
    check("dart ①test('名') 認得", "totalIncludesTax" in got, str(got))
    check("dart ②testWidgets('名') 認得", "rendersEmptyState" in got, str(got))
    check("dart ③註解裡的假測試剝掉", "commentedOut" not in got and "inBlockComment" not in got, str(got))
    check("dart ④profile 只吃 .dart", prof["exts"] == {".dart"}, str(prof["exts"]))
    g = m._stack_guess()[".dart"]
    check("dart ⑤init 猜得到自己的符號 profile,不再標『猜得很弱』",
          g["test"] == "dart" and g["symbol"] == "dart" and g["symbol_weak"] is False, str(g))
    shape = _re.compile(m.SYMBOL_PROFILES["dart"]["shape_re"])
    check("dart ⑥底線開頭的私有 State 類收得到(借 Kotlin 那條會漏掉)",
          bool(shape.fullmatch("_HomePageState")) and bool(shape.fullmatch("CartPage"))
          and bool(shape.fullmatch("CartPage.build")), "_HomePageState/CartPage/CartPage.build")
    check("dart ⑦裸 camelCase 不進候選(跟其他棧一樣的保守天花板)",
          not shape.fullmatch("fetchUser"), "fetchUser")


def t_dart_stack_wiring():
    """[Dart 補棧 2026-09-13]dart 棧接進既有三時機:.dart 改動 → 附 dart 六題、慣例 skill 派 dart-idioms;
    ★畫面特有的題靠觸發字自己決定要不要出現★(Enzo 2026-09-13 裁「兩邊都顧,用觸發字分流」):
    純 Dart 的非同步碼只亮 dart-async,不會被問畫面重建;widget 檔才亮 dart-build/dart-list。
    翻紅釘:把 _ARCH_IDIOM_SKILL 的 "dart" 拿掉 → ②翻紅;把 _STACK_QUESTION_SPECS 的 "dart" 拿掉 → ①③翻紅。"""
    import json as _json
    import subprocess as _sp
    m = _load_lumos_inproc()
    check("①dart 題組六題(不含 shape_only 的外部回應碼題,那題由 t_stack_question_triggers 的 id 集合釘)", len([s for s in m._STACK_QUESTION_SPECS.get("dart", []) if not s.get("shape_only")]) == 6, str(list(m._STACK_QUESTION_SPECS)))
    check("②慣例 skill 本體存在", (Path(GRAPHCTL).parent.parent / "skills" / "dart-idioms" / "SKILL.md").is_file(), "skills/dart-idioms/SKILL.md")
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        g = lambda *a: _sp.run(["git", *a], cwd=td, capture_output=True, text=True)
        g("init", "-q", "-b", "main"); g("config", "user.email", "t@t.t"); g("config", "user.name", "t")
        lib = root / "lib"; lib.mkdir(parents=True)
        (root / "test").mkdir(parents=True)
        (lib / "api.dart").write_text("class Api { int ping() => 1; }\n", encoding="utf-8")
        (lib / "page.dart").write_text("class Page { int n = 1; }\n", encoding="utf-8")
        (root / "test" / "api_test.dart").write_text(
            "void main() { test('pings', () {}); }\n", encoding="utf-8")
        g("add", "-A"); g("commit", "-qm", "init")
        check("②.dart → dart-idioms", m._idiom_skill_for("dart", "lib/api.dart", td) == "dart-idioms",
              str(m._idiom_skill_for("dart", "lib/api.dart", td)))
        check("②.dart 的效能題鍵是 dart", m._stack_key_for_file("lib/api.dart", td) == "dart",
              str(m._stack_key_for_file("lib/api.dart", td)))
        (lib / "api.dart").write_text(
            "class Api {\n  Future<String> load() async { return await http.get(uri); }\n}\n", encoding="utf-8")
        g("add", "-A"); g("commit", "-qm", "async")
        r = _disp_run(["pitfalls", "--diff", "HEAD~1..HEAD", "--json", "--repo", td])
        data = _json.loads([l for l in r.stdout.splitlines() if l.startswith("{")][0])
        sq = data.get("stack_questions", {})
        check("③dart 棧附六題", set(sq) == {"dart"} and len(sq["dart"]) == 6, str(sq)[:200])
        app = data.get("stack_questions_applicable", {}).get("dart", [])
        qof = lambda qid: next(s["q"] for s in m._STACK_QUESTION_SPECS["dart"] if s["id"] == qid)
        check("④純非同步改動只讓 dart-async 適用,不問畫面重建",
              qof("dart-async") in app and qof("dart-build") not in app and qof("dart-list") not in app, str(len(app)))
        arch = data.get("arch_alignment") or {}
        check("②架構對齊附 dart-idioms", "dart-idioms" in arch.get("idiom_skills", []), str(arch)[:200])
        # ★樣本刻意另開一支檔★:同一支檔改寫時被刪掉的行也算改動行(既有設計),
        # 上一版的 await 會讓 dart-async 跟著亮,那樣就驗不到「畫面題各自獨立」。
        (lib / "page.dart").write_text(
            "class Page {\n  Widget build(BuildContext c) => ListView(children: rows);\n}\n", encoding="utf-8")
        g("add", "-A"); g("commit", "-qm", "widget")
        r2 = _disp_run(["pitfalls", "--diff", "HEAD~1..HEAD", "--json", "--repo", td])
        d2 = _json.loads([l for l in r2.stdout.splitlines() if l.startswith("{")][0])
        app2 = d2.get("stack_questions_applicable", {}).get("dart", [])
        check("④widget 改動亮 dart-build 與 dart-list,不問平台通道",
              qof("dart-build") in app2 and qof("dart-list") in app2 and qof("dart-platform") not in app2, str(len(app2)))
        # 測試檔不附題(跟其他棧一致)
        (root / "test" / "api_test.dart").write_text(
            "void main() { test('loads', () async { await api.load(); }); }\n", encoding="utf-8")
        g("add", "-A"); g("commit", "-qm", "test only")
        r3 = _disp_run(["pitfalls", "--diff", "HEAD~1..HEAD", "--json", "--repo", td])
        d3 = _json.loads([l for l in r3.stdout.splitlines() if l.startswith("{")][0])
        check("⑤只改測試檔不附效能題", not (d3.get("stack_questions") or {}), str(d3.get("stack_questions"))[:120])


def t_java_stack_wiring():
    """[Java 補棧 2026-09-12]java 棧接進既有三時機:.java 改動 → 附 java 七題、慣例 skill 派 java-idioms;
    ★平台特有的兩題靠觸發字自己決定要不要出現★(Enzo 2026-09-12 裁「兩邊都顧,依照情況接特有檢查"):
    改 JPA 的檔只亮 java-data、改 Android 的檔只亮 java-android,互不干擾。測試檔不附題。
    翻紅釘:把 _ARCH_IDIOM_SKILL 的 "java" 拿掉 → ②翻紅;把 _STACK_QUESTION_SPECS 的 "java" 拿掉 → ①③翻紅。"""
    import json as _json
    import subprocess as _sp
    m = _load_lumos_inproc()
    check("①java 題組七題(不含 shape_only 的外部回應碼題,那題由 t_stack_question_triggers 的 id 集合釘)", len([s for s in m._STACK_QUESTION_SPECS.get("java", []) if not s.get("shape_only")]) == 7, str(list(m._STACK_QUESTION_SPECS)))
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        g = lambda *a: _sp.run(["git", *a], cwd=td, capture_output=True, text=True)
        g("init", "-q", "-b", "main"); g("config", "user.email", "t@t.t"); g("config", "user.name", "t")
        src = root / "src" / "main" / "java" / "shop"
        src.mkdir(parents=True)
        (root / "src" / "test" / "java" / "shop").mkdir(parents=True)
        (src / "OrderService.java").write_text("package shop;\nclass OrderService { int total() { return 1; } }\n", encoding="utf-8")
        (src / "PriceService.java").write_text("package shop;\nclass PriceService { int unit() { return 1; } }\n", encoding="utf-8")
        (root / "src" / "test" / "java" / "shop" / "OrderServiceTest.java").write_text(
            "package shop;\nclass OrderServiceTest { @Test void totals() { } }\n", encoding="utf-8")
        g("add", "-A"); g("commit", "-qm", "init")
        check("②.java → java-idioms", m._idiom_skill_for("java", "src/main/java/shop/OrderService.java", td) == "java-idioms",
              str(m._idiom_skill_for("java", "src/main/java/shop/OrderService.java", td)))
        check("②.java 的效能題鍵是 java", m._stack_key_for_file("src/main/java/shop/OrderService.java", td) == "java",
              str(m._stack_key_for_file("src/main/java/shop/OrderService.java", td)))
        (src / "OrderService.java").write_text(
            "package shop;\nclass OrderService {\n"
            "    List<Order> all() { return repo.findAll(); }\n}\n", encoding="utf-8")
        g("add", "-A"); g("commit", "-qm", "jpa")
        r = _disp_run(["pitfalls", "--diff", "HEAD~1..HEAD", "--json", "--repo", td])
        data = _json.loads([l for l in r.stdout.splitlines() if l.startswith("{")][0])
        sq = data.get("stack_questions", {})
        check("③java 棧附七題", set(sq) == {"java"} and len(sq["java"]) == 7, str(sq)[:200])
        app = data.get("stack_questions_applicable", {}).get("java", [])
        qof = lambda qid: next(s["q"] for s in m._STACK_QUESTION_SPECS["java"] if s["id"] == qid)
        check("④後端改動(findAll)只讓 java-data 適用,不問 Android",
              qof("java-data") in app and qof("java-android") not in app, str(len(app)))
        arch = data.get("arch_alignment") or {}
        check("②架構對齊附 java-idioms", "java-idioms" in arch.get("idiom_skills", []), str(arch)[:200])
        (src / "RowBinder.java").write_text(
            "package shop;\nclass RowBinder {\n"
            "    void bind(View row) { row.findViewById(1); }\n}\n", encoding="utf-8")
        g("add", "-A"); g("commit", "-qm", "android")
        r2 = _disp_run(["pitfalls", "--diff", "HEAD~1..HEAD", "--json", "--repo", td])
        d2 = _json.loads([l for l in r2.stdout.splitlines() if l.startswith("{")][0])
        app2 = d2.get("stack_questions_applicable", {}).get("java", [])
        # ★樣本刻意另開一支檔★:同一支檔改寫時,被刪掉的那行也算改動行(既有設計:純刪除也要觸發),
        # 上一版的 findAll 會讓 java-data 跟著亮,那樣就驗不到「平台特有題各自獨立」這件事。
        check("④Android 改動(findViewById)只讓 java-android 適用,不問 JPA 交易",
              qof("java-android") in app2 and qof("java-data") not in app2, str(len(app2)))
        # ★r1 正確性席 major★:觸發字比對不分大小寫,原本 java-android 收了裸的 Context/Activity,
        # 一支只有 ApplicationContext context 欄位的 Spring 後端檔就會被誤問一整組 Android 生命週期題,
        # 直接打破「改後端的檔不會被問 Android」這句承諾。
        _spring = ["@Service", "    private ApplicationContext context;",
                   "    SecurityContext ctx = SecurityContextHolder.getContext();",
                   "    List<Order> all() { return repo.findAll(); }"]
        _a, _meta = m._stack_applicability({"java": _spring}, 300)
        _got = {r["id"] for r in _meta["java"] if r["applicable"]}
        check("④Spring 後端(ApplicationContext/SecurityContext)不會被誤問 Android 題",
              "java-data" in _got and "java-android" not in _got, str(sorted(_got)))
        (root / "src" / "test" / "java" / "shop" / "OrderServiceTest.java").write_text(
            "package shop;\nclass OrderServiceTest { @Test void totals() { int x = 2; } }\n", encoding="utf-8")
        g("add", "-A"); g("commit", "-qm", "test only")
        r3 = _disp_run(["pitfalls", "--diff", "HEAD~1..HEAD", "--json", "--repo", td])
        sq3 = _json.loads([l for l in r3.stdout.splitlines() if l.startswith("{")][0]).get("stack_questions", {})
        check("⑤純測試檔 diff 不附 java 題", sq3 == {}, str(sq3))
    skills_dir = Path(__file__).resolve().parent.parent / "skills"
    if not skills_dir.is_dir():
        raise _SrcOnly("消費端沒有 skills/(非來源 repo),java-idioms 存在性這段沒驗到")
    check("⑥java-idioms 這份慣例 skill 真的存在", (skills_dir / "java-idioms" / "SKILL.md").is_file(), "")


def t_impact_hook_stack_questions():
    """棧別效能追問 T2:hook 格式化 lumos 輸出的 stack_questions(單源在 lumos,hook 不持有表);
    僅 stack_questions 無 results 也注入;兩者皆空不注入。"""
    import contextlib
    import io
    from importlib.machinery import SourceFileLoader
    from pathlib import Path as _P
    hook_path = str(_P(__file__).resolve().parent / "hooks" / "claude" / "impact-hook.py")
    loader = SourceFileLoader("impact_hook_sq_mod", hook_path)
    import importlib.util as _iu
    spec = _iu.spec_from_loader("impact_hook_sq_mod", loader)
    m = _iu.module_from_spec(spec)
    loader.exec_module(m)

    data = {"results": [], "meta": {},
            "stack_questions": {"kt": ["問一?", "問二?", "問三?"]}}
    txt = m.build_ranked_context(data)
    check("hook 文字含效能檢核段", "效能檢核" in txt and "問二?" in txt, txt)

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        m.inject_ranked_context(data)
    check("僅 stack_questions 也注入", "additionalContext" in buf.getvalue(), buf.getvalue()[:120])
    check("僅提問時不接「判上列節點」指令(答非所問)", "上列直接/間接節點" not in txt, txt)
    txt_with_nodes = m.build_ranked_context(
        {"results": [{"node": "Systems/x", "kind": "direct", "pinned": False, "score": 0.5}],
         "meta": {}, "stack_questions": {"kt": ["問?"]}})
    check("有節點時仍接指令", "動手前看一眼上面這些筆記" in txt_with_nodes, txt_with_nodes)

    buf2 = io.StringIO()
    with contextlib.redirect_stdout(buf2):
        m.inject_ranked_context({"results": [], "meta": {}})
    check("兩者皆空不注入", buf2.getvalue() == "", buf2.getvalue()[:80])
    print("  ✓ t_impact_hook_stack_questions")


def t_e2_ledger_tz_boundary():
    """E2 ledger 抑制的時區跨日 bug(2026-07-20 台北凌晨實抓):ledger ts=UTC、ended=本地日期,
    台北 00:00-08:00 窗口 UTC 日期還在昨天 → raw [:10] 比較誤判「判定早於翻案」→ 判過照樣重報。
    修法=比較點把 UTC ts 轉本地日期再比。本測試手造「本地今日 00:00 的 UTC 表示」當 transition ts:
    UTC+N(N>0) 環境必觸發舊 bug;UTC 環境退化為無害通過。"""
    import datetime as _dt
    import json as _json
    v = mkvault()
    write(v, "Projects/D.md", "type: project\nstatus: done")
    run(v, "decision-add", "D", "舊路線", "--decided", "2026-07-01", expect_rc=0)
    write(v, "Systems/A.md",
          "type: system\nstatus: done\nupdated: 2026-07-02\n"
          "summary: |-\n  KEY:★INVARIANT★ 假合約 [test:t_x]\n"
          "verified_by:\n  - \"[[Projects/D]]\"")
    run(v, "decision-supersede", "D", "舊路線", "--by", "新路線", expect_rc=0)
    gid = "Projects/D.md#d1"
    rcd = v / "governance" / "rel-cascade"
    cid_file = sorted(rcd.glob("*.jsonl"))[0]
    run(v, "rel-cascade", "prune", "A", "--cascade-id", cid_file.stem, "--from", gid,
        "--edge", "verified_by", "--by", "human", expect_rc=0)
    # 竄改 transition ts → 本地今日 00:00 的 UTC iso(非 UTC 時區下其日期字串=昨天)
    local_mid = _dt.datetime.now().astimezone().replace(hour=0, minute=0, second=0, microsecond=0)
    utc_ts = local_mid.astimezone(_dt.timezone.utc).isoformat(timespec="seconds")
    out = []
    for ln in cid_file.read_text(encoding="utf-8").splitlines():
        o = _json.loads(ln)
        if o.get("event") == "transition":
            o["ts"] = utc_ts
        out.append(_json.dumps(o, ensure_ascii=False))
    cid_file.write_text("\n".join(out) + "\n", encoding="utf-8")
    r = run(v, "doctor")
    check("E2 時區跨日:本地今日的判定(UTC 表示為昨日)不得重報",
          "沒有筆記建在被推翻的決策上" in r.stdout, r.stdout)
    print("  ✓ t_e2_ledger_tz_boundary")


def t_doctor_cascade_reminder():
    """[T1/T1b/T2] 連鎖佇列軟提醒(Projects/連鎖佇列軟提醒_計劃,2026-08-25):E4 零判定計數/
    損毀另列不炸/目錄不存在與全判定靜默/--ci 落 check-cascade 帳/rc 不變;supersede 白話指路行。
    fixture ts 用動態 offset(now-21d),不斷言絕對天數(t_stale_central 慣例)。"""
    import datetime as _dt
    import json as _json
    import subprocess as _sp
    v = mkvault()
    _sp.run(["git", "init", "-q"], cwd=str(v.parent))
    _sp.run(["git", "add", "-A"], cwd=str(v.parent))
    _sp.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "init"], cwd=str(v.parent))
    # 例4:目錄不存在 → 整段靜默、無錯誤
    r0 = run(v, "doctor")
    check("E4: 目錄不存在→整段靜默", "[E4]" not in r0.stdout and "連鎖待辦單" not in r0.stdout, r0.stdout[-300:])
    # supersede 開單(T1b 白話指路行走 stderr,stdout 首行凍結協議)
    write(v, "Projects/D.md", "type: project\nstatus: done")
    run(v, "decision-add", "D", "舊路線", "--decided", "2026-07-01", expect_rc=0)
    write(v, "Systems/A.md",
          "type: system\nstatus: done\nupdated: 2026-07-02\n"
          "summary: |-\n  KEY:x\nverified_by:\n  - \"[[Projects/D]]\"")
    rs = run(v, "decision-supersede", "D", "舊路線", "--by", "新路線", expect_rc=0)
    check("T1b: supersede 白話指路行(stderr,含指令)",
          "已開連鎖待辦單" in rs.stderr and "lumos rel-cascade list" in rs.stderr, rs.stderr[-400:])
    rcd = v / "governance" / "rel-cascade"
    cid1 = sorted(rcd.glob("*.jsonl"))[0]
    # header ts 改成 21 天前(動態 offset;斷言計數與行存在,不斷言「21 天」字面)
    old_ts = (_dt.datetime.now(_dt.timezone.utc) - _dt.timedelta(days=21)).isoformat(timespec="seconds")
    out = []
    for ln in cid1.read_text(encoding="utf-8").splitlines():
        o = _json.loads(ln)
        if o.get("event") == "header":
            o["ts"] = old_ts
        out.append(_json.dumps(o, ensure_ascii=False))
    cid1.write_text("\n".join(out) + "\n", encoding="utf-8")
    r1 = run(v, "doctor")
    check("E4: 零判定帳本→提醒行含計數", "1 張連鎖待辦單自建立後零筆判定" in r1.stdout, r1.stdout[-500:])
    check("E4: 建議行含指令", "lumos rel-cascade list" in r1.stdout, r1.stdout[-500:])
    check("E4: 軟提醒不動 rc", r1.returncode == 0, str(r1.returncode))
    # 損毀帳本 → 另列一行、不炸、不進零判定計數
    (rcd / "c-broken-test.jsonl").write_text("{oops not json\n", encoding="utf-8")
    r2 = run(v, "doctor")
    check("E4: 損毀帳本另列一行(不混進零判定)", "1 張帳本開頭損毀" in r2.stdout
          and "1 張連鎖待辦單自建立後零筆判定" in r2.stdout, r2.stdout[-500:])
    check("E4: 損毀不炸 rc0", r2.returncode == 0, str(r2.returncode))
    # 例6:--ci 落 check-cascade 治理帳
    gov = v.parent / ".governance-local.jsonl"      # check-cascade/warned 是例行觀察,寫本機帳
    if gov.exists():
        gov.unlink()
    run(v, "doctor", "--ci")
    check("E4: --ci 落 check-cascade 事件", gov.exists() and "check-cascade" in gov.read_text(encoding="utf-8"),
          gov.read_text(encoding="utf-8")[-300:] if gov.exists() else "未寫")
    # 例2+例5:全部判定(prune 掉唯一鄰居)+移除損毀檔 → 整段靜默
    (rcd / "c-broken-test.jsonl").unlink()
    gid = "Projects/D.md#d1"
    run(v, "rel-cascade", "prune", "A", "--cascade-id", cid1.stem, "--from", gid,
        "--edge", "verified_by", "--by", "human", expect_rc=0)
    r3 = run(v, "doctor")
    check("E4: 全部判定→整段靜默(不印 0 張)", "[E4]" not in r3.stdout and "連鎖待辦單" not in r3.stdout,
          r3.stdout[-300:])
    # broken-only 分支(ccr r1 主審鏡頭3:此前零覆蓋)
    (rcd / "c-broken-only.jsonl").write_text("{oops not json\n", encoding="utf-8")
    r4 = run(v, "doctor")
    check("E4: 只有損毀帳本→損毀專屬訊息", "張連鎖帳本開頭損毀,待辦單內容救不回來" in r4.stdout
          and "零筆判定" not in r4.stdout, r4.stdout[-400:])
    (rcd / "c-broken-only.jsonl").unlink()
    # CASCADE-EMPTY 指路措辭(ccr r1 主審鏡頭4:零鄰居時不得對空清單講「上面列的每個」)
    write(v, "Projects/E.md", "type: project\nstatus: done")
    run(v, "decision-add", "E", "孤兒決策", "--decided", "2026-07-01", expect_rc=0)
    re_ = run(v, "decision-supersede", "E", "孤兒決策", "--by", "新孤兒", expect_rc=0)
    check("T1b: 零鄰居時不講「上面列的每個 NEIGHBOR」", "CASCADE-EMPTY" in re_.stderr
          and "上面列的每個" not in re_.stderr, re_.stderr[-400:])
    check("T1b: 零鄰居仍指路(含指令與待辦單語意)", "已開連鎖待辦單" in re_.stderr
          and "lumos rel-cascade list" in re_.stderr, re_.stderr[-400:])
    print("  ✓ t_doctor_cascade_reminder")


import secrets as _sec
_M1U = _sec.token_hex(3)   # m1 測試 loop id 唯一後綴(canary-log 落共用 tempdir,跨執行累積)


def _sha256_of(p):
    import hashlib
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def t_m1_cost_fields():
    """M1包 #4 成本選配欄(Projects/loop機械脊椎M1包_計劃):數值寫入/負值 rc2/不給不寫鍵/status 顯示。"""
    print("t_m1_cost_fields")
    v = mkvault()
    r = run(v, "canary", "record", "caught", "--loop", f"mc-{_M1U}", "--severity", "minor",
            "--findings", "1", "--tokens", "5000", "--wallclock-min", "12", expect_rc=0)
    log = (v.parent / ".canary-log.jsonl") if not (v / ".canary-log.jsonl").exists() else (v / ".canary-log.jsonl")
    import json as _j
    lines = [_j.loads(x) for x in (v.parent / ".canary-log.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    rec = [d for d in lines if d.get("loop") == f"mc-{_M1U}"][-1]
    check("成本欄寫入", rec.get("tokens") == 5000 and rec.get("wallclock_min") == 12)
    r = run(v, "canary", "record", "caught", "--loop", f"mc-{_M1U}", "--severity", "minor", "--tokens", "-3")
    check("負值 rc2", r.returncode == 2, f"rc={r.returncode}")
    run(v, "canary", "record", "caught", "--loop", f"mc2-{_M1U}", "--severity", "minor", "--findings", "0", expect_rc=0)
    lines = [_j.loads(x) for x in (v.parent / ".canary-log.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    rec2 = [d for d in lines if d.get("loop") == f"mc2-{_M1U}"][-1]
    check("不給不寫鍵", "tokens" not in rec2 and "wallclock_min" not in rec2)
    r = run(v, "loop", "status", f"mc-{_M1U}", "--need", "1")
    check("status 顯示成本區", "tokens" in r.stdout or "成本" in r.stdout)
    r = run(v, "loop", "status", f"mc2-{_M1U}", "--need", "1")
    check("全無成本欄不印", "成本" not in r.stdout)


def t_m1_hash_chain():
    """M1包 #3 雙 hash 鏈:同現規則/OSError/收斂窗鏈續性/半帶/同輪 result 分裂/聲明式 FAIL。"""
    print("t_m1_hash_chain")
    v = mkvault()
    spec = v / "Projects" / "hspec.md"
    spec.write_text("v1 內容\n", encoding="utf-8")
    h_v1 = _sha256_of(spec)
    # 同現規則:單給任一 rc2
    r = run(v, "canary", "record", "caught", "--loop", f"hc-{_M1U}", "--severity", "minor", "--spec", str(spec))
    check("--spec 孤給 rc2", r.returncode == 2)
    r = run(v, "canary", "record", "caught", "--loop", f"hc-{_M1U}", "--severity", "minor", "--reviewed", h_v1)
    check("--reviewed 孤給 rc2", r.returncode == 2)
    # --spec 指目錄 rc2(OSError 兜底)
    r = run(v, "canary", "record", "caught", "--loop", f"hc-{_M1U}", "--severity", "minor",
            "--spec", str(v / "Projects"), "--reviewed", h_v1)
    check("--spec 目錄 rc2 無 traceback", r.returncode == 2 and "Traceback" not in r.stderr, r.stderr[:100])
    # 合法鏈:r1 reviewed=hash(v1) → fold → result=hash(v2);r2 reviewed=hash(v2) → result=hash(v3)
    run(v, "canary", "record", "caught", "--loop", f"hc-{_M1U}", "--severity", "minor", "--findings", "2",
        "--reviewed", h_v1, "--spec", str(spec), expect_rc=0)  # r1: 未再改檔,result=hash(v1)
    spec.write_text("v2 折入後\n", encoding="utf-8")
    h_v2 = _sha256_of(spec)
    run(v, "canary", "record", "caught", "--loop", f"hc-{_M1U}", "--severity", "minor", "--findings", "1",
        "--reviewed", h_v1, "--spec", str(spec), expect_rc=0)  # r2: reviewed=result[r1]=h_v1,result=h_v2
    r = run(v, "loop", "status", f"hc-{_M1U}", "--need", "2", "--gate", "--spec", str(spec), "--repo", str(v.parent))
    check("合法鏈 hash 段 ✓", "G3" in r.stdout and "✗" not in [l for l in r.stdout.splitlines() if "G3" in l][0])
    # 審後改檔 → 末筆 result ≠ 當前 → FAIL
    spec.write_text("v3 審後手改\n", encoding="utf-8")
    r = run(v, "loop", "status", f"hc-{_M1U}", "--need", "2", "--gate", "--spec", str(spec), "--repo", str(v.parent))
    check("審後改檔 FAIL", r.returncode == 1 and "改動" in r.stdout)
    spec.write_text("v2 折入後\n", encoding="utf-8")   # 還原
    # 鏈斷:新 loop,r2 reviewed ≠ r1 result
    spec2 = v / "Projects" / "hspec2.md"
    spec2.write_text("A\n", encoding="utf-8")
    hA = _sha256_of(spec2)
    run(v, "canary", "record", "caught", "--loop", f"hc2-{_M1U}", "--severity", "minor", "--findings", "1",
        "--reviewed", hA, "--spec", str(spec2), expect_rc=0)   # r1 result=hA
    spec2.write_text("B 帶外竄改\n", encoding="utf-8")
    hB = _sha256_of(spec2)
    run(v, "canary", "record", "caught", "--loop", f"hc2-{_M1U}", "--severity", "minor", "--findings", "0",
        "--reviewed", hB, "--spec", str(spec2), expect_rc=0)   # r2 reviewed=hB ≠ r1 result=hA → 斷鏈
    r = run(v, "loop", "status", f"hc2-{_M1U}", "--need", "2", "--gate", "--spec", str(spec2), "--repo", str(v.parent))
    check("鏈斷 FAIL", r.returncode == 1 and ("鏈" in r.stdout or "斷" in r.stdout))
    # 窗內半帶 FAIL
    spec3 = v / "Projects" / "hspec3.md"
    spec3.write_text("C\n", encoding="utf-8")
    hC = _sha256_of(spec3)
    run(v, "canary", "record", "caught", "--loop", f"hc3-{_M1U}", "--severity", "minor", "--findings", "1", expect_rc=0)
    run(v, "canary", "record", "caught", "--loop", f"hc3-{_M1U}", "--severity", "minor", "--findings", "0",
        "--reviewed", hC, "--spec", str(spec3), expect_rc=0)
    r = run(v, "loop", "status", f"hc3-{_M1U}", "--need", "2", "--gate", "--spec", str(spec3), "--repo", str(v.parent))
    check("窗內半帶 FAIL", r.returncode == 1 and "半帶" in r.stdout)
    # 聲明式:窗內全無 hash + gate 帶 --spec → FAIL 非 advisory
    run(v, "canary", "record", "caught", "--loop", f"hc4-{_M1U}", "--severity", "minor", "--findings", "1", expect_rc=0)
    run(v, "canary", "record", "caught", "--loop", f"hc4-{_M1U}", "--severity", "clean", "--findings", "0", expect_rc=0)
    r = run(v, "loop", "status", f"hc4-{_M1U}", "--need", "2", "--gate", "--spec", str(spec3), "--repo", str(v.parent))
    check("聲明式無 hash FAIL", r.returncode == 1 and "沒留下" in r.stdout)
    # 不帶 --spec 舊用法不變(G1 skip 可 PASS)
    r = run(v, "loop", "status", f"hc4-{_M1U}", "--need", "2", "--gate", "--repo", str(v.parent))
    check("不帶 --spec 舊用法 rc0", r.returncode == 0, f"rc={r.returncode}\n{r.stdout[-200:]}")
    # panel 同輪 result 分裂 FAIL(五席四 B 一 C)
    spec4 = v / "Projects" / "hspec4.md"
    spec4.write_text("D\n", encoding="utf-8")
    hD = _sha256_of(spec4)
    for i in range(4):
        run(v, "canary", "record", "caught", "--loop", f"hp-{_M1U}", "--round", "r1", "--auditor", f"s{i}",
            "--severity", "minor", "--findings", "0", "--reviewed", hD, "--spec", str(spec4),
            "--report", _sevrep(v.parent), expect_rc=0)
    spec4.write_text("E 分裂\n", encoding="utf-8")
    run(v, "canary", "record", "caught", "--loop", f"hp-{_M1U}", "--round", "r1", "--auditor", "s4",
        "--severity", "minor", "--findings", "0", "--capture-counts", "1,1", "--reviewed", hD,
        "--spec", str(spec4), "--report", _sevrep(v.parent), expect_rc=0)   # result=hash(E) ≠ 前四席 result=hD
    r = run(v, "loop", "status", f"hp-{_M1U}", "--panel", "--gate", "--spec", str(spec4), "--repo", str(v.parent))
    check("panel 同輪 result 分裂 FAIL", r.returncode == 1 and ("分裂" in r.stdout or "一致" in r.stdout))


def t_m1_light_gate():
    """M1包 #2 light K=1 謂詞:真值矩陣/ratchet 永久+分因/欄位互證/hash 強制/互斥。"""
    print("t_m1_light_gate")
    v = mkvault()
    spec = v / "Projects" / "lspec.md"
    spec.write_text("light spec\n", encoding="utf-8")
    h = _sha256_of(spec)
    # --light+--panel 互斥 rc2
    r = run(v, "loop", "status", f"lg-{_M1U}", "--light", "--panel")
    check("--light+--panel rc2", r.returncode == 2)
    # light 缺 --spec rc2(hash 強制需驗證對象)
    run(v, "canary", "record", "caught", "--loop", f"lg-{_M1U}", "--severity", "clean", "--findings", "0",
        "--reviewed", h, "--spec", str(spec), expect_rc=0)
    r = run(v, "loop", "status", f"lg-{_M1U}", "--light", "--gate")
    check("light 缺 --spec rc2", r.returncode == 2)
    # caught+clean+hash → PASS rc0
    r = run(v, "loop", "status", f"lg-{_M1U}", "--light", "--gate", "--spec", str(spec), "--repo", str(v.parent))
    check("light caught+clean PASS", r.returncode == 0, f"rc={r.returncode}\n{r.stdout[-200:]}")
    # 欄位互證:clean+findings=5 → FAIL
    run(v, "canary", "record", "caught", "--loop", f"lg2-{_M1U}", "--severity", "clean", "--findings", "5",
        "--reviewed", h, "--spec", str(spec), expect_rc=0)
    r = run(v, "loop", "status", f"lg2-{_M1U}", "--light", "--gate", "--spec", str(spec), "--repo", str(v.parent))
    check("欄位互證矛盾 FAIL", r.returncode == 1 and "互證" in r.stdout)
    # hash 缺失=FAIL(light 強制)
    run(v, "canary", "record", "caught", "--loop", f"lg3-{_M1U}", "--severity", "clean", "--findings", "0", expect_rc=0)
    r = run(v, "loop", "status", f"lg3-{_M1U}", "--light", "--gate", "--spec", str(spec), "--repo", str(v.parent))
    check("light hash 缺=FAIL", r.returncode == 1 and ("hash" in r.stdout or "綁" in r.stdout))
    # missed → FAIL(retryable 分因,不觸發 ratchet)
    run(v, "canary", "record", "missed", "--loop", f"lg4-{_M1U}", "--severity", "clean", "--findings", "0", expect_rc=0)
    r = run(v, "loop", "status", f"lg4-{_M1U}", "--light", "--gate", "--spec", str(spec), "--repo", str(v.parent))
    check("missed FAIL retryable", r.returncode == 1 and "retryable" in r.stdout)
    run(v, "canary", "record", "caught", "--loop", f"lg4-{_M1U}", "--severity", "clean", "--findings", "0",
        "--reviewed", h, "--spec", str(spec), expect_rc=0)
    r = run(v, "loop", "status", f"lg4-{_M1U}", "--light", "--gate", "--spec", str(spec), "--repo", str(v.parent))
    check("missed 後 caught 乾淨可 PASS", r.returncode == 0)
    # ratchet:caught+major → 永久 FAIL,後續乾淨不洗回
    run(v, "canary", "record", "caught", "--loop", f"lg5-{_M1U}", "--severity", "major", "--findings", "3",
        "--reviewed", h, "--spec", str(spec), expect_rc=0)
    r = run(v, "loop", "status", f"lg5-{_M1U}", "--light", "--gate", "--spec", str(spec), "--repo", str(v.parent))
    check("ratchet FAIL 分因", r.returncode == 1 and "ratchet" in r.stdout)
    run(v, "canary", "record", "caught", "--loop", f"lg5-{_M1U}", "--severity", "clean", "--findings", "0",
        "--reviewed", h, "--spec", str(spec), expect_rc=0)
    r = run(v, "loop", "status", f"lg5-{_M1U}", "--light", "--gate", "--spec", str(spec), "--repo", str(v.parent))
    check("ratchet 永久(乾淨輪不洗回)", r.returncode == 1 and "ratchet" in r.stdout)


def t_loop_next_cluster_hint_only_when_choice_is_open():
    """★機制存在但沒在用★(2026-08-02 量測):M2 的 cluster 三態帳落地至今,316 筆
    canary 記錄裡★只有 1 筆帶 --clusters★,而那一筆是開發它的 `code-m2cluster`
    自己——34 個用過 panel 的 loop 裡有 33 個靜默落回無-cluster 舊帳(單一 max
    severity)。根因不是機制不好,是★沒有任何地方在該選的時候提起它★:
    `loop next` 不提、skill 只描述兩種帳卻不說何時該選。

    ★而模式只有第一輪能選★——由「第一個有效輪」定錨,之後要換只能開新 loop id。
    所以提示必須恰好出現在 N=1,且★不得對已開始記錄的 loop 噴★(那時選擇已經關了,
    提了只是誤導)。

    ★驗行為★:panel 模式(tier=standard/high)零記錄時必須有 hint;有記錄之後
    (N≥2)必須沒有;legacy 與 light 這兩種用不到 cluster 帳的模式也必須沒有。"""
    import json as _j
    v = mkvault()
    spec = v / "Projects" / "chspec.md"
    spec.write_text("cluster hint spec\n", encoding="utf-8")
    h = _sha256_of(spec)
    lid = f"ch-{_M1U}"

    r = run(v, "loop", "next", lid, "--tier", "standard", "--orchestrator", "claude", "--json")
    d = _j.loads(r.stdout)
    check("★前置★ 現場成立:第一輪且為 panel 模式",
          d["phase"] == "plant-canary" and d["round"] == 1 and d["tier"] == "standard", r.stdout[:200])
    check("★N=1(選擇還開著)必須提示 cluster 帳★", "cluster_hint" in d, r.stdout[:300])
    check("★提示要講清楚『只有現在能選』★(不然看到也不知道有時效)",
          "第一輪" in d.get("cluster_hint", "") and "開新編號" in d.get("cluster_hint", ""),
          d.get("cluster_hint", "")[:200])
    check("★文字模式也要印出來★(不能只有 --json 看得到)",
          "cluster_hint" in run(v, "loop", "next", lid, "--tier", "standard", "--orchestrator", "claude").stdout, "")

    # 記一輪之後,模式已定錨 → 選擇關了 → 不得再提
    run(v, "canary", "record", "caught", "--loop", lid, "--round", "r1", "--severity", "clean",
        "--findings", "0", "--auditor", "s1", "--reviewed", h, "--spec", str(spec),
        "--tier", "standard", "--report", _sevrep(v.parent), expect_rc=0)
    r2 = run(v, "loop", "next", lid, "--json", "--spec", str(spec), "--repo", str(v.parent))
    d2 = _j.loads(r2.stdout)
    check("★已開始記錄後不得再提★(選擇已關,提了是誤導)", "cluster_hint" not in d2, r2.stdout[:300])

    # legacy 與 light 用不到 cluster 帳 → 不得提(反誤傷)
    dl = _j.loads(run(v, "loop", "next", f"chl-{_M1U}", "--tier", "light", "--orchestrator", "claude", "--json").stdout)
    check("★light 不得提(用不到 cluster 帳)★", "cluster_hint" not in dl, "")


def t_quote_check_normalization_and_verdict():
    """[T2 錨定檢查](spec:Projects/design-loop重設計 三;plan:同名_實作計畫 T2)

    `lumos quote-check <報告> --spec <凍結快照>`:報告內每條「引句：「…」」
    norm 後必須是快照 norm 後的子字串。rc0=全 ok、rc1=有 miss、rc2=IO/零引句。

    ★正規化是本命令的全部價值★:r1 實戰就有一條真引句因原文帶粗體記號被誤判
    錨不到(審 design-loop重設計 時 s3 引「正確性歸下游」,原文是「**正確性歸下游**」)。
    _quote_norm=NFC→剝 */`→空白(含全形)摺疊單空格。

    ★單一實作鐵則★:抽取與比對共用一份 _quote_norm(2026-08-02 教訓:預檢與主迴圈
    兩份實作當場漂移)——機械代理=全檔 `def _quote_norm` 恰一處。
    翻紅釘:把剝記號步驟還原掉 → 粗體案例翻紅。"""
    import json as _j
    v = mkvault()
    snap = v / "Projects" / "qsnap.md"
    snap.write_text(
        "# spec\n**正確性歸下游**：TDD 落地（測試是真 oracle）\n"
        "閘只留可重算的；其餘降級成 `強制留痕` 的觀測，\n分兩行寫的一句話。\n",
        encoding="utf-8")
    rpt = v / "Projects" / "qrpt.md"
    rpt.write_text(
        "[major] 甲\n引句：「正確性歸下游：TDD 落地（測試是真 oracle）」\n"      # 粗體剝除後可對上
        "[minor] 乙\n引句：「閘只留可重算的；其餘降級成 強制留痕 的觀測， 分兩行寫的一句話。」\n",  # 反引號+跨行
        encoding="utf-8")
    r = run(v, "quote-check", str(rpt), "--spec", str(snap))
    check("★粗體/反引號/跨行三種正規化後全 ok(rc0)★", r.returncode == 0,
          f"rc={r.returncode}\n{r.stdout[:300]}{r.stderr[:200]}")

    # 編造引句 → miss → rc1,且 --json 逐條標得出哪條
    bad = v / "Projects" / "qbad.md"
    bad.write_text("引句：「正確性歸下游：TDD 落地」\n引句：「這句話快照裡根本沒有」\n", encoding="utf-8")
    r2 = run(v, "quote-check", str(bad), "--spec", str(snap), "--json")
    check("★前置★ 現場成立:真的抽到 2 條引句", r2.returncode == 1, f"rc={r2.returncode}")
    d = _j.loads(r2.stdout)
    check("編造引句判 miss、真引句判 ok(逐條可讀)",
          [q["ok"] for q in d["quotes"]] == [True, False], r2.stdout[:300])

    # 零引句=rc2(什麼都驗不了要 fail loud,不是靜默 rc0)
    empty = v / "Projects" / "qempty.md"
    empty.write_text("這份報告沒有任何引句樣式\n", encoding="utf-8")
    check("★零引句 rc2(驗不了≠通過)★", run(v, "quote-check", str(empty), "--spec", str(snap)).returncode == 2, "")
    check("快照不存在 rc2", run(v, "quote-check", str(rpt), "--spec", str(v / "no.md")).returncode == 2, "")

    # 單一實作鐵則(機械代理)
    src = (Path(__file__).resolve().parent / "lumos").read_text(encoding="utf-8")
    check("★單一實作:全檔 `def _quote_norm` 恰一處★", src.count("def _quote_norm") == 1, "")


# ⛔ t_calibration_smoke 已隨機制退場(2026-08-26 詳 Projects/建了沒人跑批次裁定_計劃)


def t_loop_next_disposal_cmd_actually_runs():
    """[T5](plan:design-loop重設計_實作計畫 T5)loop next 的 disposal_cmd 模板★真跑 oracle★
    (沿 t_loop_next_legacy 教訓:工具吐的指令必須跑得動,字串斷言只證長得對)。
    record_cmd 原樣保留(code-loop 不受影響)。"""
    import json as _j
    v = mkvault()
    spec = v / "Projects" / "t5spec.md"
    spec.write_text("t5 spec\n規則甲:這是一段足夠長的內容當引句。\n", encoding="utf-8")
    h = _sha256_of(spec)
    rpt = v / "Projects" / "t5rpt.md"
    rpt.write_text("severity: minor\nseverity: minor\n引句：「規則甲:這是一段足夠長的內容當引句。」\n", encoding="utf-8")
    lid = f"t5-{_M1U}"
    d = _j.loads(run(v, "loop", "next", lid, "--tier", "standard", "--orchestrator", "claude", "--json").stdout)
    check("★前置★ 現場成立:panel tier 吐 disposal_cmd+disposal_gate",
          "disposal_cmd" in d and "disposal_gate" in d and "record_cmd" in d, str(d)[:200])
    filled = (d["disposal_cmd"].replace("caught|missed", "caught").replace("<席>", "s1")
              .replace("<s>", "minor").replace("<id串>", "F1", 1)          # findings-set
              .replace("--folded-set <id串>", "--folded-set F1")
              .replace(" --accepted-set <id串>", "")     # accepted 缺省=空集合(argv 手切,'' 會變字面引號)
              .replace(" --accept-reason <id=理由>", "")
              .replace("<席報告.md>", str(rpt)).replace("<這一席審的那份凍結材料(拆包審時填該席那一包)>", str(spec)).replace("<這一席那份的行數(拆包審時填該席那一包)>", "10")
              .replace("<計劃節點.md>", str(spec)).replace("<sha256>", h))
    argv = filled.split()
    check("★前置★ 填完無殘留佔位符", "<" not in filled and argv[0] == "lumos", filled)
    # cb3 s3-f1:record_cmd 同樣真跑——寫側新規曾讓它照跑必 rc2,模板已補 --report,這釘防回歸
    rec_filled = (d["record_cmd"].replace("caught|missed", "caught").replace("<席>", "s9")
                  .replace("<s>", "minor").replace("<M>", "0")
                  .replace("<席報告.md>", _sevrep(v.parent, "minor"))
                  .replace("<計劃節點.md>", str(spec)).replace("<sha256>", h)
                  .replace("<這一席審的那份凍結材料(拆包審時填該席那一包)>", str(spec)).replace("<這一席那份的行數(拆包審時填該席那一包)>", "10"))
    check("★前置★ record_cmd 填完無殘留佔位符", "<" not in rec_filled, rec_filled)
    rrec = run(v, *rec_filled.split()[1:])
    check("★record_cmd 模板真的跑得動(rc0)★", rrec.returncode == 0, f"rc={rrec.returncode} {rrec.stderr[:200]}")
    rr = run(v, *argv[1:])
    check("★disposal_cmd 模板真的跑得動(rc0)★", rr.returncode == 0,
          f"rc={rr.returncode} {rr.stderr[:200]}")
    g = (d["disposal_gate"].replace("<計劃節點.md>", str(spec)).replace("<root>", str(v.parent)))
    rg = run(v, *g.split()[1:])
    check("★disposal_gate 模板跑得動且對剛記的帳給出判定(rc0/1 非 rc2)★", rg.returncode in (0, 1),
          f"rc={rg.returncode} {rg.stderr[:200]}")


def t_loop_next_spec_uses_disposal_gate_for_new_loops():
    """loop next 帶 --spec 時代問的閘:2026-08-25 之後開的新編號問處置閘,不走已退役的 panel 閘
    (Issues/loop-next帶spec誤走退役panel閘:原本照 lumos-code-loop 手冊第 1 步帶 --spec 必被「panel 閘僅供舊迴圈回放」擋 rc2);
    舊編號(退役日之前定錨)照舊走 panel 閘回放。"""
    import json as _j
    import os as _os
    v = mkvault()
    spec = v / "Projects" / "nxspec.md"
    spec.write_text("nx spec\n規則甲:這是一段足夠長的內容當引句。\n", encoding="utf-8")
    h = _sha256_of(spec)
    rpt = v / "Projects" / "nxrpt.md"
    rpt.write_text("severity: minor\n## F1 甲\nseverity: minor\n引句：「規則甲:這是一段足夠長的內容當引句。」\n", encoding="utf-8")
    lid = f"nx-{_M1U}"
    run(v, "canary", "record", "none", "--loop", lid, "--round", "r1", "--auditor", "正確性-s", "--severity", "minor",
        "--findings", "1", "--findings-set", "F1", "--folded-set", "F1", "--refuted-set", "none",
        "--report", str(rpt), "--snapshot", str(spec), "--spec", str(spec), "--reviewed", h,
        "--tier", "standard", "--orchestrator", "claude", "--scope-lines", "10", expect_rc=0)
    # 測試總檔開頭把退役日凍在 9999(所有編號都算舊迴圈),這個 bug 因此一直沒被全套抓到;新迴圈要自己把退役日拉到過去
    env_new = dict(_os.environ, LUMOS_PANEL_RETIRE_CUTOFF="2000-01-01")
    r = subprocess.run([sys.executable, GRAPHCTL, "--vault", str(v), "loop", "next", lid, "--spec", str(spec),
                        "--repo", str(v.parent), "--json"], capture_output=True, text=True, env=env_new)
    check("★新編號帶 --spec 不被退役的 panel 閘擋(rc0、沒有 panel 閘字樣)★",
          r.returncode == 0 and "panel 閘" not in r.stderr, f"rc={r.returncode} {r.stderr[:300]} OUT={r.stdout[:300]}")
    d = _j.loads(r.stdout) if r.returncode == 0 else {}
    check("★處置閘判過 → phase=converged★", d.get("phase") == "converged", str(d)[:300])
    rpt.write_text("severity: major\n## F1 甲\nseverity: major\n引句：「規則甲:這是一段足夠長的內容當引句。」\n", encoding="utf-8")
    for _ in range(2):   # 報告改得比帳面高 → 處置閘會想記一筆席位異常;loop next 是唯讀指針,不准落檔
        subprocess.run([sys.executable, GRAPHCTL, "--vault", str(v), "loop", "next", lid, "--spec", str(spec),
                        "--repo", str(v.parent), "--json"], capture_output=True, text=True, env=env_new)
    logs = list(Path(v.parent).rglob("roster-alerts.log"))
    check("★loop next 代問處置閘是唯讀:跑兩次也不寫席位異常紀錄★", not logs, str(logs))
    r2 = run(v, "loop", "next", lid, "--spec", str(spec), "--repo", str(v.parent), "--json")   # 總檔預設:舊迴圈
    d2 = _j.loads(r2.stdout) if r2.stdout.strip().startswith("{") else {}
    check("舊編號(退役日之前)照舊走 panel 閘回放:不拿處置閘當收斂依據", r2.returncode != 2
          and d2.get("phase") != "converged", f"rc={r2.returncode} {str(d2)[:200]} {r2.stderr[:200]}")


def t_disposal_loop_requires_provenance():
    """[T6 收緊](plan:design-loop重設計_實作計畫 T6)

    定錨規則(同 M2 cluster 前例):loop ★首筆帶 findings_set 的記錄★定錨為 disposal loop;
    定錨後該 loop 後續 record ★必帶 --report+--snapshot★,缺=rc2(寫側擋)。
    ★舊 loop/未定錨 loop 完全不受影響★(相容鐵則)。
    翻紅釘:把強制檢查還原掉 → 「定錨後缺 report 必 rc2」翻紅。"""
    v = mkvault()
    d = v / "Projects"
    rpt = d / "t6r.md"; rpt.write_text("severity: clean\n引句：「這是一段足夠長的快照內容」\n", encoding="utf-8")
    snap = d / "t6s.md"; snap.write_text("這是一段足夠長的快照內容 後面還有\n", encoding="utf-8")
    lid = f"t6-{_M1U}"
    # 首筆帶 findings_set+留痕 → 定錨
    run(v, "canary", "record", "caught", "--round", "r1", "--loop", lid, "--auditor", "s1", "--severity", "minor",
        "--findings-set", "a", "--refuted-set", "none", "--folded-set", "a", "--report", str(rpt), "--snapshot", str(snap),
        expect_rc=0)
    # 定錨後缺留痕 → rc2
    rr = run(v, "canary", "record", "caught", "--loop", lid, "--round", "r1", "--auditor", "s2", "--severity", "minor")
    check("★定錨後缺 --report/--snapshot 必 rc2(留痕轉強制)★", rr.returncode == 2, f"rc={rr.returncode} {rr.stderr[:150]}")
    # 帶齊就過
    run(v, "canary", "record", "missed", "--loop", lid, "--round", "r1", "--auditor", "s3", "--severity", "major",
        "--report", str(rpt), "--snapshot", str(snap), expect_rc=0)
    # ★相容:未定錨 loop 照舊自由★
    run(v, "canary", "record", "caught", "--report", _sevrep(v.parent), "--loop", f"t6free-{_M1U}", "--auditor", "s1",
        "--severity", "minor", expect_rc=0)
    check("★前置★ 現場成立:定錨 loop 與自由 loop 同庫共存", True, "")


def t_code_loop_record_requires_provenance_from_first_row():
    """代碼審的每一筆記帳,從第一筆起就要帶 --report 與 --snapshot,缺了當場擋。

    出身:2026-09-22 rtb-production-agent-demo 回報。既有規則只在「這條迴圈已經有一筆帶發現清單」
    之後才強制留痕;而代碼審的慣例順序是先記非載體席、再記載體席,所以第一席記帳時還沒定錨,
    漏帶 --snapshot 會安靜通過,要到問處置閘才以「資安席留痕對不上」這種看不出原因的訊息爆出來,
    而帳本不能撤銷,只能整輪換編號重記。代碼審的手冊本來就要求每一席都帶這兩個,
    所以改成寫側當場擋,訊息直接講缺哪一個。
    設計審(散文)不動:那邊仍照原本的定錨規則,相容鐵則。
    翻紅釘:把代碼審的前置檢查拿掉 → ②紅。
    """
    v = mkvault()
    d = v / "Projects"
    rpt = d / "cr.md"; rpt.write_text("severity: clean\n引句：「這是一段足夠長的快照內容」\n", encoding="utf-8")
    snap = d / "cs.md"; snap.write_text("這是一段足夠長的快照內容 後面還有\n", encoding="utf-8")
    lid = f"code-留痕-{_M1U}"
    r = run(v, "canary", "record", "none", "--loop", lid, "--round", "r1", "--auditor", "架構對齊-sonnet",
            "--severity", "clean", "--findings", "0", "--report", str(rpt))
    check("① 現場成立:這是這條迴圈的第一筆,還沒有任何一筆帶發現清單(沒定錨)", True, "")
    check("② 代碼審第一筆就缺 --snapshot → 當場 rc2", r.returncode == 2, f"rc={r.returncode} {r.stderr[:200]}")
    check("② 訊息直接講缺的是凍結快照", "--snapshot" in r.stderr, r.stderr[:300])
    ok = run(v, "canary", "record", "none", "--loop", lid, "--round", "r1", "--auditor", "架構對齊-sonnet",
             "--severity", "clean", "--findings", "0", "--report", str(rpt), "--snapshot", str(snap))
    check("③ 兩個都帶齊就記得進去", ok.returncode == 0, f"rc={ok.returncode} {ok.stderr[:200]}")
    free = run(v, "canary", "record", "caught", "--report", _sevrep(v.parent), "--loop", f"design-自由-{_M1U}",
               "--auditor", "s1", "--severity", "minor")
    check("④ 相容:設計審(非代碼審)還沒定錨時照舊不強制", free.returncode == 0, f"rc={free.returncode} {free.stderr[:200]}")
    # ⑤ code 開頭沒連字號的(帳裡真的有 codestage):看不出是哪種審查,照 repo 既有慣例從嚴——
    #   代碼審 r2 架構席 blocker:從寬的話取個 codeX 的編號就能漏帶快照。但訊息不准硬說它是代碼審
    #   (r1 兩席抓到第一版講成「代碼審」,誤導人去找一份不存在的凍結 patch)。
    odd = run(v, "canary", "record", "none", "--loop", f"codeXreview-{_M1U}", "--round", "r1", "--auditor", "s1",
              "--severity", "clean", "--findings", "0", "--report", str(rpt))
    check("⑤ 看不出是哪種審查的也要擋(不能靠取編號繞過)", odd.returncode == 2, f"rc={odd.returncode} {odd.stderr[:200]}")
    check("⑤ 但訊息老實講「看不出是哪一種」,不硬說它是代碼審",
          "看不出是哪一種審查" in odd.stderr and "擋下:代碼審(" not in odd.stderr, odd.stderr[:300])
    # ⑥ 同輪通才席:只記結局的帳結構上就不帶報告與快照
    oc = run(v, "canary", "record", "none", "--loop", f"code-結局-{_M1U}", "--auditor", "orchestrator",
             "--outcome", "skipped")
    check("⑥ 只記結局的帳(--outcome)不被這道擋", oc.returncode == 0, f"rc={oc.returncode} {oc.stderr[:200]}")


def t_codeloop_record_invalid_after_squash_says_why():
    """壓過提交之後留痕失效時,訊息要講出「多半是壓過提交」和怎麼重來,不能只丟兩個 sha。

    出身:2026-09-22 rtb-production-agent-demo 回報。表態與審查留痕都綁在某個提交上,
    只認「同一個、或是它的祖先且中間只動簿記檔」。把幾個本機提交壓成一個之後,內容一模一樣,
    原本記的那個提交卻不再是祖先——推送被擋,而訊息只說「sha A 不是 sha B 的祖先」,
    看不出是自己剛做的壓提交造成的,也不知道要重跑哪兩個指令。
    翻紅釘:把訊息改回只有兩個 sha → ②紅。
    """
    import subprocess as _sp, tempfile
    m = _import_lumos()
    with tempfile.TemporaryDirectory() as d:
        g = lambda *a: _sp.run(["git", *a], cwd=d, capture_output=True, text=True)
        g("init", "-q", "-b", "main"); g("config", "user.email", "t@t"); g("config", "user.name", "t")
        Path(d, "a.py").write_text("x = 1\n", encoding="utf-8"); g("add", "-A"); g("commit", "-qm", "base")
        Path(d, "a.py").write_text("x = 2\n", encoding="utf-8"); g("add", "-A"); g("commit", "-qm", "wip1")
        recorded = g("rev-parse", "HEAD").stdout.strip()      # 表態/留痕記在這個提交上
        Path(d, "a.py").write_text("x = 3\n", encoding="utf-8"); g("add", "-A"); g("commit", "-qm", "wip2")
        g("reset", "--soft", "HEAD~2"); g("commit", "-qm", "squashed")   # 壓成一個
        head = g("rev-parse", "HEAD").stdout.strip()
        ok, why = m._codeloop_record_valid(Path(d), recorded, head)
        check("① 現場成立:壓過之後原本那個提交已經不是祖先", ok is False, why)
        check("② 訊息點出多半是壓過提交或改寫過歷史", "壓" in why and ("rebase" in why or "改寫" in why), why)
        check("② 訊息給得出重來的指令(表態與審查留痕各一條)",
              "--dispositions-template --carry" in why and "code-loop pass" in why, why)
        # ③ 代碼審 r1 通才席:提交根本找不到(寫錯、淺 clone、被清掉)時,不准講成「多半是壓過提交」
        ok2, why2 = m._codeloop_record_valid(Path(d), "0" * 39 + "1", head)
        check("③ 找不到的提交:講「找不到」,不講成壓過提交", ok2 is False and "找不到" in why2 and "壓過提交" not in why2, why2)


def t_codeloop_check_after_squash_says_why():
    """壓過提交之後,推送閘判審查留痕的那條路也要講出原因與怎麼重來。

    出身:代碼審 r1 架構席——第一版只改了判有效性那支函式的訊息,而推送閘判審查留痕的那條路
    在失效時完全不讀那個訊息,印的是固定的「非純簿記增量」(壓過提交時這句話根本是錯的)。
    ★這支直接看那條路的判定結果,不看整個 code-loop check 的輸出★:第二版看整段輸出,
    結果被「表態過期」那一行(它也講壓過提交、也給 code-loop pass 指令)滿足,
    把推送閘那條路改回固定字串照樣綠——是翻紅驗證抓到的假綠。
    翻紅釘:推送閘那條路改回印固定字串 → ②紅。
    """
    import subprocess as _sp, tempfile, os as _os
    m = _import_lumos()
    lumos_real = str(Path(__file__).resolve().parent / "lumos")
    with tempfile.TemporaryDirectory() as d:
        _make_high_tier_repo(d)
        env = dict(_os.environ); env["GIT_DIR"] = str(Path(d) / ".git")
        pr = _sp.run([sys.executable, lumos_real, "code-loop", "pass", "--note", "審過了", "--repo", d],
                     capture_output=True, text=True, env=env)
        check("① 現場成立:審查留痕記得進去", pr.returncode == 0, pr.stdout[-300:] + pr.stderr[-300:])
        _sp.run(["git", "commit", "--amend", "-q", "--no-edit", "--no-verify", "-m", "squashed"],
                cwd=d, capture_output=True, text=True)   # 內容不變,只改寫歷史
        # 照真實的重來順序:表態先在新提交上重答,才看得到審查留痕那一關(表態那關先擋會蓋掉它)
        _answer_stack_questions(d)
        v = m._codeloop_guard_verdict(Path(d))
        reason = str(v.get("reason", ""))
        check("① 現場成立:判的是審查留痕過時(不是別的原因)",
              v.get("blocked") and v.get("reason_kind") == "review" and "留痕" in reason and "過時" in reason, str(v)[:400])
        check("② 那一句就講得出多半是壓過提交,並給重來的指令",
              "壓過提交" in reason and "code-loop pass" in reason, reason[:400])


def t_loop_status_disposal_gate():
    """[T4 處置閘](spec:Projects/design-loop重設計 三;plan:同名_實作計畫 T4)

    `loop status <id> --disposal --spec <真檔> --repo <root>`:新閘走★獨立路徑★,
    四條合取全部讀側可重算:①G3 hash 鏈 ②處置集合(重算,不信寫側)③留痕讀側重驗
    (report/snapshot 存在且 sha256 與帳面一致——record 完刪檔照樣擋)④quote-check
    對帳面 snapshot 重跑全 ok。

    ★d4 合約★:canary kind=missed ★不進合取★——missed 席在場照樣可收斂(觀測非閘)。
    ★相容合約★:同一帳不帶 --disposal 走舊路徑,行為與改動前一致(舊閘一行不動)。
    取捨(plan〈實務隱患〉預告):舊路徑迴歸斷言採「rc+判定行子字串」而非逐字節相同——
    逐字節對提示文字換行過脆;rc+『輪有效』子串足以釘住「走的是舊 panel 判定」。
    翻紅釘:刪掉報告檔 → 條③翻紅(現場成立前置:record 當下檔案在)。"""
    import json as _j
    v = mkvault()
    d = v / "Projects"
    spec = d / "t4spec.md"
    spec.write_text("# spec\n規則甲：只在 0 命中時回退。\n", encoding="utf-8")
    h = _sha256_of(spec)
    snap = d / "t4snap.md"
    snap.write_text(spec.read_text(encoding="utf-8"), encoding="utf-8")
    rpt = d / "t4rpt.md"
    rpt.write_text("severity: clean\n甲\n引句：「規則甲：只在 0 命中時回退。」\n", encoding="utf-8")
    lid = f"t4-{_M1U}"

    # 判定輪 r1 兩席:席1 帶處置帳+留痕+雙 hash;席2=★missed★(d4:不得影響閘)
    run(v, "canary", "record", "caught", "--loop", lid, "--round", "r1", "--auditor", "s1",
        "--severity", "minor", "--findings-set", "F1,F2", "--refuted-set", "none", "--folded-set", "F1",
        "--accepted-set", "F2", "--accept-reason", "F2=精度級",
        "--report", str(rpt), "--snapshot", str(snap),
        "--spec", str(spec), "--reviewed", h, expect_rc=0)
    run(v, "canary", "record", "missed", "--loop", lid, "--round", "r1", "--auditor", "s2",
        "--severity", "major", "--report", str(rpt), "--snapshot", str(snap),
        "--spec", str(spec), "--reviewed", h, expect_rc=0)   # T6:定錨後每席都要留痕(d4 判定留痕)

    # 互斥
    for extra in (["--panel"], ["--light"], ["--need", "3"]):
        rr = run(v, "loop", "status", lid, "--disposal", "--spec", str(spec), "--repo", str(v.parent), *extra)
        check(f"--disposal 與 {extra[0]} 互斥 rc2", rr.returncode == 2, f"rc={rr.returncode} {rr.stderr[:100]}")
    check("--disposal 缺 --spec rc2(fail-closed,同 light 慣例)",
          run(v, "loop", "status", lid, "--disposal", "--repo", str(v.parent)).returncode == 2, "")

    r = run(v, "loop", "status", lid, "--disposal", "--spec", str(spec), "--repo", str(v.parent))
    check("★四條合取全過→rc0;missed 席在場照樣收斂(d4:canary=觀測非閘)★",
          r.returncode == 0, f"rc={r.returncode}\n{r.stdout[:400]}{r.stderr[:200]}")

    # 舊路徑迴歸:同一帳不帶 --disposal 走舊 panel 閘(格式帶 round→須 --panel),行為不變
    r_old = run(v, "loop", "status", lid, "--gate", "--panel", "--spec", str(spec), "--repo", str(v.parent))
    check("★相容:同一帳走舊 panel 閘照舊 FAIL(1 caught+1 missed=輪無效)——舊閘一行不動★",
          r_old.returncode == 1 and "輪有效" in r_old.stdout, f"rc={r_old.returncode}\n{r_old.stdout[:200]}")

    # ③留痕讀側:record 完把報告檔改掉 → sha 不符 → FAIL
    check("★前置★ 現場成立:record 當下報告檔在且剛才 rc0", rpt.exists(), "")
    orig = rpt.read_text(encoding="utf-8")
    rpt.write_text(orig + "事後竄改\n", encoding="utf-8")
    r2 = run(v, "loop", "status", lid, "--disposal", "--spec", str(spec), "--repo", str(v.parent))
    check("★留痕讀側重驗:報告被改(sha 不符)必 FAIL rc1★", r2.returncode == 1, f"rc={r2.returncode}\n{r2.stdout[:300]}")
    rpt.write_text(orig, encoding="utf-8")

    # ④quote-check 讀側:快照偷換成沒有該句的版本 → miss → FAIL
    snap2 = d / "t4snap2.md"
    snap2.write_text("# 別的內容\n", encoding="utf-8")
    lid2 = f"t4b-{_M1U}"
    run(v, "canary", "record", "caught", "--loop", lid2, "--round", "r1", "--auditor", "s1",
        "--severity", "minor", "--findings-set", "F1", "--refuted-set", "none", "--folded-set", "F1",
        "--report", str(rpt), "--snapshot", str(snap),
        "--spec", str(spec), "--reviewed", h, expect_rc=0)
    # 記完再把帳裡的快照換成沒有該句的版本(寫側 2026-09-06 起會擋這種載體,見 _ledger_patch_last)
    _ledger_patch_last(v.parent / ".canary-log.jsonl", lid2, snapshot_path=snap2)
    r3 = run(v, "loop", "status", lid2, "--disposal", "--spec", str(spec), "--repo", str(v.parent))
    check("★quote-check 讀側:引句錨不到快照必 FAIL rc1★", r3.returncode == 1, f"rc={r3.returncode}\n{r3.stdout[:300]}")

    # ②處置集合讀側+blocker 線:blocker 席在場且有 accepted → FAIL(即使寫側當時個別合法)
    lid3 = f"t4c-{_M1U}"
    run(v, "canary", "record", "caught", "--loop", lid3, "--round", "r1", "--auditor", "s1",
        "--severity", "minor", "--findings-set", "F1", "--refuted-set", "none", "--folded-set", "",
        "--accepted-set", "F1", "--accept-reason", "F1=可放",
        "--report", str(rpt), "--snapshot", str(snap),
        "--spec", str(spec), "--reviewed", h, expect_rc=0)
    run(v, "canary", "record", "caught", "--loop", lid3, "--round", "r1", "--auditor", "s2",
        "--severity", "blocker", "--report", str(rpt), "--snapshot", str(snap),
        "--spec", str(spec), "--reviewed", h, expect_rc=0)   # T6 同上
    r4 = run(v, "loop", "status", lid3, "--disposal", "--spec", str(spec), "--repo", str(v.parent))
    check("★blocker 在別席+本席 accepted:輪級重算必 FAIL(堵 Codex 的寫側盲區)★",
          r4.returncode == 1, f"rc={r4.returncode}\n{r4.stdout[:300]}")


def t_loop_status_disposal_panel_routing():
    """[修 Issues/設計迴圈問閘指令與panel記帳互斥 d1](2026-08-24 指路不代選)

    多席 panel 型記帳(一輪多筆帶處置)丟給 --disposal:照舊 rc2 擋下,
    但擋下訊息必須指路到 --gate --panel --min-seats(自主迴圈讀指路續跑;
    此前只擋不指,照 skill 字面走的人第一次必撞後自己猜閘)。
    翻紅釘:拿掉指路 print → 錨字串斷言翻紅。前置斷言:多席擋下本身成立。"""
    v = mkvault()
    d = v / "Projects"
    spec = d / "rt-spec.md"
    spec.write_text("# spec\n路由規則甲確實存在於本份文件之中。\n", encoding="utf-8")
    h = _sha256_of(spec)
    snap = d / "rt-snap.md"
    snap.write_text(spec.read_text(encoding="utf-8"), encoding="utf-8")
    rpt = d / "rt-rpt.md"
    rpt.write_text("severity: clean\n甲\n引句：「路由規則甲確實存在於本份文件之中。」\n", encoding="utf-8")
    lid = f"rt-route-{_M1U}"
    for seat in ("s1", "s2"):
        run(v, "canary", "record", "caught", "--loop", lid, "--round", "r1", "--auditor", seat,
            "--severity", "minor", "--findings-set", "F1", "--refuted-set", "none", "--folded-set", "F1",
            "--report", str(rpt), "--snapshot", str(snap),
            "--spec", str(spec), "--reviewed", h, expect_rc=0)
    r = run(v, "loop", "status", lid, "--disposal", "--spec", str(spec), "--repo", str(v.parent))
    err = (r.stderr or "") + (r.stdout or "")
    check("★前置★ 多席帶處置 → disposal rc2 擋下(現場成立)", r.returncode == 2 and "帶了處置結果" in err,
          f"rc={r.returncode}\n{err[:300]}")
    check("★擋下訊息指路到 panel 閘(--gate --panel --min-seats)★",
          "--gate --panel --min-seats" in err and "連續兩輪" in err,
          f"{err[:400]}")
    # 單席一筆:不觸發多席擋,也不該印指路(訊息只在撞牆時出現)
    lid2 = f"rt-single-{_M1U}"
    run(v, "canary", "record", "caught", "--loop", lid2, "--round", "r1", "--auditor", "s1",
        "--severity", "minor", "--findings-set", "F1", "--refuted-set", "none", "--folded-set", "F1",
        "--report", str(rpt), "--snapshot", str(snap),
        "--spec", str(spec), "--reviewed", h, expect_rc=0)
    r2 = run(v, "loop", "status", lid2, "--disposal", "--spec", str(spec), "--repo", str(v.parent))
    err2 = (r2.stderr or "") + (r2.stdout or "")
    check("單席一筆:不印指路(rc0 且無 panel 提示)", r2.returncode == 0 and "--gate --panel --min-seats" not in err2,
          f"rc={r2.returncode}\n{err2[:300]}")


def t_disposal_gate_r1_panel_hardening():
    """[T8 終審 r1 findings 修復](plan:design-loop重設計_實作計畫 T8;loop code-dloop-redesign r1)

    五組缺陷全部先機械 repro 證實(可執行 falsification)才修:
    ①壞行 fail-closed:.canary-log 有壞行 → disposal 閘 rc2(原:壞行靜默跳過,判錯 latest);
      T6 定錨掃描改逐行容錯(原:壞行在定錨行前→any() 短路前炸→整包 fail-open,強制被繞過)。
    ②判定輪守衛:round-id 非連續重現 rc2(reuse panel 守衛;原:OrderedDict 首現序拿錯輪,
      時序最後的遲到 r1 帶壞引句照樣 PASS)。
    ③留痕讀側涵蓋判定輪★全部★帶留痕欄的席(原只驗 carrier;竄改 missed 席報告照樣 PASS)。
    ④report/snapshot 以 repo root 相對路徑落帳與解析(原:相對 cwd;換目錄跑 gate 留痕假失蹤,
      合法 loop 永久 FAIL)。
    ⑤report/snapshot 非 UTF-8 → 讀側 FAIL/rc2,不得 traceback。
    翻紅釘:各條把修法還原必翻紅;各場景附「現場成立」前置斷言。"""
    import json as _j
    v = mkvault()
    d = v / "Projects"
    spec = d / "h8spec.md"
    spec.write_text("# spec\n規則『甲』其實存在,規則乙也在。\n", encoding="utf-8")
    h = _sha256_of(spec)
    snap = d / "h8snap.md"
    snap.write_text(spec.read_text(encoding="utf-8"), encoding="utf-8")
    rptA = d / "h8a.md"
    rptA.write_text("severity: clean\n甲\n引句：「規則『甲』其實存在,規則乙也在。」\n", encoding="utf-8")
    rptB = d / "h8b.md"
    rptB.write_text("severity: clean\n乙\n引句：「規則『甲』其實存在,規則乙也在。」\n", encoding="utf-8")
    ledger = v.parent / ".canary-log.jsonl"

    # ── ① 讀側:壞行 → disposal rc2 ──
    lid1 = f"h8a-{_M1U}"
    run(v, "canary", "record", "caught", "--loop", lid1, "--round", "r1", "--auditor", "s1",
        "--severity", "minor", "--findings-set", "F1", "--refuted-set", "none", "--folded-set", "F1",
        "--report", str(rptA), "--snapshot", str(snap),
        "--spec", str(spec), "--reviewed", h, expect_rc=0)
    r0 = run(v, "loop", "status", lid1, "--disposal", "--spec", str(spec), "--repo", str(v.parent))
    check("★前置★ 現場成立:壞行注入前同帳 rc0", r0.returncode == 0, f"rc={r0.returncode}\n{r0.stdout[:200]}")
    good = ledger.read_text(encoding="utf-8")
    ledger.write_text(good + "{broken\n", encoding="utf-8")
    r1 = run(v, "loop", "status", lid1, "--disposal", "--spec", str(spec), "--repo", str(v.parent))
    check("★壞行 fail-closed:帳含不可解析行 → disposal rc2★", r1.returncode == 2,
          f"rc={r1.returncode}\n{r1.stdout[:200]}{r1.stderr[:200]}")
    # ── ① 寫側:壞行在定錨行前,T6 強制不得被繞過 ──
    ledger.write_text("{broken\n" + good, encoding="utf-8")
    r2 = run(v, "canary", "record", "caught", "--report", _sevrep(v.parent), "--loop", lid1, "--auditor", "s9", "--severity", "minor")
    check("★T6 定錨掃描逐行容錯:壞行在定錨行前,缺留痕照樣 rc2(原 fail-open rc0)★",
          r2.returncode == 2, f"rc={r2.returncode} {r2.stderr[:150]}")
    ledger.write_text(good, encoding="utf-8")

    # ── ② round-id 非連續重現 → rc2 ──
    lid2 = f"h8b-{_M1U}"
    rptBad = d / "h8bad.md"
    rptBad.write_text("severity: clean\n引句：「這句話快照裡根本沒有喔喔喔」\n", encoding="utf-8")
    for rid in ("r1", "r2", "r1"):
        run(v, "canary", "record", "caught", "--loop", lid2, "--round", rid, "--auditor", "sx",
            "--severity", "minor", "--findings-set", "F1", "--refuted-set", "none", "--folded-set", "F1",
            "--report", str(rptA), "--snapshot", str(snap),
            "--spec", str(spec), "--reviewed", h, expect_rc=0)
    # 遲到那筆要「引句錨不到」。2026-09-06 起寫側會擋錨不到的載體,所以這種帳只可能來自
    # 舊版本或手改——直接把帳改成指向壞報告,比繞過寫側更貼近讀側真正要防的東西。
    _ledger_patch_last(ledger, lid2, report_path=rptBad)
    raw = [_j.loads(l) for l in ledger.read_text(encoding="utf-8").splitlines()
           if l.strip() and _j.loads(l).get("loop") == lid2]
    check("★前置★ 現場成立:帳面時序 r1,r2,r1(遲到筆引句錨不到)", [x.get("round") for x in raw] == ["r1", "r2", "r1"], str(raw)[:200])
    r3 = run(v, "loop", "status", lid2, "--disposal", "--spec", str(spec), "--repo", str(v.parent))
    check("★round-id 非連續重現=帳次序損壞 rc2(原:拿 r2 當判定輪照樣 PASS)★",
          r3.returncode == 2, f"rc={r3.returncode}\n{r3.stdout[:200]}{r3.stderr[:150]}")

    # ── ③ 竄改非 carrier 席(missed)的報告 → FAIL ──
    lid3 = f"h8c-{_M1U}"
    run(v, "canary", "record", "caught", "--loop", lid3, "--round", "r1", "--auditor", "s1",
        "--severity", "minor", "--findings-set", "F1", "--refuted-set", "none", "--folded-set", "F1",
        "--report", str(rptA), "--snapshot", str(snap),
        "--spec", str(spec), "--reviewed", h, expect_rc=0)
    run(v, "canary", "record", "missed", "--loop", lid3, "--round", "r1", "--auditor", "s2",
        "--severity", "major", "--report", str(rptB), "--snapshot", str(snap),
        "--spec", str(spec), "--reviewed", h, expect_rc=0)
    r4 = run(v, "loop", "status", lid3, "--disposal", "--spec", str(spec), "--repo", str(v.parent))
    check("★前置★ 現場成立:兩席各自留痕,未竄改時 rc0", r4.returncode == 0, f"rc={r4.returncode}\n{r4.stdout[:300]}")
    origB = rptB.read_text(encoding="utf-8")
    rptB.write_text(origB + "事後竄改 missed 席\n", encoding="utf-8")
    r5 = run(v, "loop", "status", lid3, "--disposal", "--spec", str(spec), "--repo", str(v.parent))
    check("★留痕讀側涵蓋全席:竄改 missed 席報告必 FAIL(原只驗 carrier 照樣 PASS)★",
          r5.returncode == 1, f"rc={r5.returncode}\n{r5.stdout[:300]}")
    rptB.write_text(origB, encoding="utf-8")

    # ── ④ 相對路徑:record 於 vault.parent 下用相對路徑,gate 從別的 cwd 跑照樣過 ──
    lid4 = f"h8d-{_M1U}"
    (v.parent / "h8rel-r.md").write_text("severity: clean\n引句：「規則『甲』其實存在,規則乙也在。」\n", encoding="utf-8")
    (v.parent / "h8rel-s.md").write_text(spec.read_text(encoding="utf-8"), encoding="utf-8")
    rr = subprocess.run([sys.executable, GRAPHCTL, "--vault", str(v), "canary", "record", "caught",
                         "--loop", lid4, "--round", "r1", "--auditor", "s1", "--severity", "minor",
                         "--findings-set", "F1", "--refuted-set", "none", "--folded-set", "F1",
                         "--report", "h8rel-r.md", "--snapshot", "h8rel-s.md",
                         "--spec", str(spec), "--reviewed", h],
                        capture_output=True, text=True, cwd=str(v.parent))
    check("★前置★ 現場成立:相對路徑 record rc0(cwd=repo root)", rr.returncode == 0, rr.stderr[:200])
    r6 = run(v, "loop", "status", lid4, "--disposal", "--spec", str(spec), "--repo", str(v.parent))
    check("★相對路徑以 repo root 解析:換 cwd 跑 gate 照樣 rc0(原:留痕假失蹤永久 FAIL)★",
          r6.returncode == 0, f"rc={r6.returncode}\n{r6.stdout[:300]}")

    # ── ⑤ 非 UTF-8 報告:FAIL 但不得 traceback ──
    lid5 = f"h8e-{_M1U}"
    rptBin = d / "h8bin.md"
    rptBin.write_text(rptA.read_text(encoding="utf-8"), encoding="utf-8")
    run(v, "canary", "record", "caught", "--loop", lid5, "--round", "r1", "--auditor", "s1",
        "--severity", "minor", "--findings-set", "F1", "--refuted-set", "none", "--folded-set", "F1",
        "--report", str(rptBin), "--snapshot", str(snap),
        "--spec", str(spec), "--reviewed", h, expect_rc=0)
    valid = run(v, "loop", "status", lid5, "--disposal", "--spec", str(spec), "--repo", str(v.parent))
    check("★前置★ UTF-8 壞帳注入前本輪讀側 rc0", valid.returncode == 0, valid.stdout[-300:] + valid.stderr[-200:])
    # 現行寫側拒收非法編碼；歷史壞帳用既有 helper 構造，保留讀側編碼防線。
    rptBin.write_bytes(b"severity: minor\n\xff\xfe\x00 binary junk \x80\x81")
    _ledger_patch_last(ledger, lid5, report_path=rptBin)
    bad_rows = [_j.loads(l) for l in ledger.read_text(encoding="utf-8").splitlines()
                if l.strip() and _j.loads(l).get("loop") == lid5]
    check("★前置★ 壞報告與帳面 hash 一致，讀側確實驗編碼", len(bad_rows) == 1
          and bad_rows[0]["report_sha256"] == _sha256_of(rptBin), str(bad_rows)[-200:])
    r7 = run(v, "loop", "status", lid5, "--disposal", "--spec", str(spec), "--repo", str(v.parent))
    check("★非 UTF-8 報告:讀側 FAIL(rc1/2)且無 traceback★",
          r7.returncode in (1, 2) and "Traceback" not in r7.stderr,
          f"rc={r7.returncode}\n{r7.stderr[:300]}")
    r8 = run(v, "quote-check", str(rptBin), "--spec", str(snap))
    check("quote-check 對非 UTF-8 檔 rc2 且無 traceback",
          r8.returncode == 2 and "Traceback" not in r8.stderr, f"rc={r8.returncode}\n{r8.stderr[:300]}")


def t_disposal_gate_r2_panel_hardening():
    """[T8 終審 r2 findings 修復](loop code-dloop-redesign r2)

    r1 修復批自己引入的回歸,r2 panel 抓到、機械 repro 後修:
    ①__legacy 合組回歸(s2+s3):round-less 記錄被併成同一組→較早 carrier 冒充最新判定/
      合法 legacy 第二筆觸發假 rc2。修=回到逐筆 __seq 分組(round-less 每筆自成一輪,
      判定輪=時序最後一筆),round-id 守衛只管顯式 round。
    ②全席留痕缺欄跳過(s5+否決席):判定輪內缺 report_path/snapshot_path 的席被 continue
      靜默略過,「全席重驗」對缺欄席不成立。修=缺欄=留痕缺席 FAIL。
    ③repo root 判定(否決席):真實布局 vault=docs/<slug>-knowledge → vault.parent=docs/
      非 repo root,governance/ 留痕永遠落絕對路徑(可攜性假賣點)。修=寫讀兩側同用
      「從 vault 向上找 .git」的 _vault_repo_root(找不到退 vault.parent,測試假 vault 不變)。
    翻紅釘:各條把修法還原必翻紅;前置斷言證現場成立。"""
    import json as _j
    v = mkvault()
    d = v / "Projects"
    spec = d / "r2spec.md"
    spec.write_text("# spec\n規則丙:留痕全席重驗,一席都不能少。\n", encoding="utf-8")
    h = _sha256_of(spec)
    snap = d / "r2snap.md"
    snap.write_text(spec.read_text(encoding="utf-8"), encoding="utf-8")
    rpt = d / "r2rpt.md"
    rpt.write_text("severity: clean\n引句：「規則丙:留痕全席重驗,一席都不能少。」\n", encoding="utf-8")

    # ── ① legacy(round-less):兩筆記錄各自成輪,判定輪=最後一筆 ──
    lid1 = f"r2a-{_M1U}"
    # legacy round-less 形狀(寫側 2026-08-26 起拒收:處置帳必綁輪次/審查席必附報告——
    # 這種列只可能來自舊帳,fixture 直寫最忠實;寫側對照釘在 t_canary_severity_writeside)
    import hashlib as _hl2
    _hr2 = _hl2.sha256(rpt.read_bytes()).hexdigest(); _hs2 = _hl2.sha256(snap.read_bytes()).hexdigest()
    _rel_r = str(rpt.resolve().relative_to(v.parent.resolve())); _rel_s = str(snap.resolve().relative_to(v.parent.resolve()))
    with open(v.parent / ".canary-log.jsonl", "a", encoding="utf-8") as _f:
        for _tok, _aud, _extra in (("R2A1", "s1", {"findings_set": ["F1"], "folded_set": ["F1"], "accepted_set": []}),
                                   ("R2A2", "s2", {})):
            _row = {"ts": "2026-08-20T10:00:00+08:00", "kind": "caught", "loop": lid1, "auditor": _aud,
                    "severity": "minor", "token": f"CANARY-{_tok}", "result_sha256": h, "reviewed_sha256": h,
                    "report_path": _rel_r, "report_sha256": _hr2,
                    "snapshot_path": _rel_s, "snapshot_sha256": _hs2, **_extra}
            _f.write(_j.dumps(_row, ensure_ascii=False) + "\n")
    r1 = run(v, "loop", "status", lid1, "--disposal", "--spec", str(spec), "--repo", str(v.parent))
    check("★前置★ 現場成立:legacy 第二筆合法落帳(無假 rc2)且 gate 跑得動",
          r1.returncode in (0, 1), f"rc={r1.returncode}\n{r1.stderr[:200]}")
    check("★legacy 逐筆成輪:判定輪=最後一筆(無處置帳)→FAIL 而非拿早筆 carrier 冒充 PASS★",
          r1.returncode == 1 and "無處置帳" in r1.stdout,
          f"rc={r1.returncode}\n{r1.stdout[:300]}")

    # ── ② 判定輪內缺留痕欄的席=FAIL(不得靜默跳過) ──
    lid2 = f"r2b-{_M1U}"
    # 缺留痕席改直寫帳(寫側 2026-08-26 起拒「審查席無 --report」;這種列只可能來自舊碼/直寫,
    # 讀側「缺留痕欄=FAIL 不靜默跳過」的守衛正是為它們留的——fixture 直寫最忠實)
    import json as _jr2
    with open(v.parent / ".canary-log.jsonl", "a", encoding="utf-8") as _f2:
        _f2.write(_jr2.dumps({"ts": "2026-08-20T10:00:00+08:00", "kind": "missed", "loop": lid2,
                              "round": "r1", "auditor": "s0", "severity": "major",
                              "token": f"CANARY-r2b{_M1U}", "result_sha256": h, "reviewed_sha256": h},
                             ensure_ascii=False) + "\n")
    run(v, "canary", "record", "caught", "--loop", lid2, "--round", "r1", "--auditor", "s1",
        "--severity", "minor", "--findings-set", "F1", "--refuted-set", "none", "--folded-set", "F1",
        "--report", str(rpt), "--snapshot", str(snap), "--spec", str(spec), "--reviewed", h, expect_rc=0)
    r2 = run(v, "loop", "status", lid2, "--disposal", "--spec", str(spec), "--repo", str(v.parent))
    check("★前置★ 現場成立:判定輪含一席無留痕欄+一席 carrier", r2.returncode in (0, 1), f"rc={r2.returncode}")
    check("★缺留痕欄的席=留痕缺席 FAIL(原 continue 靜默跳過→rc0)★",
          r2.returncode == 1 and "留痕" in r2.stdout, f"rc={r2.returncode}\n{r2.stdout[:300]}")

    # ── ③ repo root=向上找 .git:docs/ 兩層布局下 governance/ 留痕落相對路徑,搬 repo 仍可驗 ──
    import tempfile as _tf
    root = Path(_tf.mkdtemp(prefix="r2root-")) / "repo"
    (root / ".git").mkdir(parents=True)
    vv = root / "docs" / "kg"
    vv.mkdir(parents=True)
    for sub in ("Systems", "Verification", "Projects", "MOC"):
        (vv / sub).mkdir()
    gov = root / "governance"
    gov.mkdir()
    (gov / "g-r.md").write_text("severity: clean\n引句：「規則丙:留痕全席重驗,一席都不能少。」\n", encoding="utf-8")
    spec2 = gov / "g-spec.md"
    spec2.write_text(spec.read_text(encoding="utf-8"), encoding="utf-8")
    (gov / "g-s.md").write_text(spec2.read_text(encoding="utf-8"), encoding="utf-8")
    h2 = _sha256_of(spec2)
    lid3 = f"r2c-{_M1U}"
    rr = subprocess.run([sys.executable, GRAPHCTL, "--vault", str(vv), "canary", "record", "caught",
                         "--loop", lid3, "--round", "r1", "--auditor", "s1", "--severity", "minor",
                         "--findings-set", "F1", "--refuted-set", "none", "--folded-set", "F1",
                         "--report", "governance/g-r.md", "--snapshot", "governance/g-s.md",
                         "--spec", str(spec2), "--reviewed", h2],
                        capture_output=True, text=True, cwd=str(root))
    check("★前置★ 現場成立:docs 兩層布局 record rc0", rr.returncode == 0, rr.stderr[:200])
    ledger = _j.loads((root / "docs" / ".canary-log.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    check("★governance/ 留痕以 repo root 相對路徑落帳(原 vault.parent=docs/ 導致永遠絕對路徑)★",
          ledger.get("report_path") == "governance/g-r.md", str(ledger.get("report_path")))
    r3 = subprocess.run([sys.executable, GRAPHCTL, "--vault", str(vv), "loop", "status", lid3,
                         "--disposal", "--spec", str(spec2), "--repo", str(root)],
                        capture_output=True, text=True)   # cwd=測試預設(≠root):讀側不得靠 cwd
    check("★讀側同根解析:換 cwd 跑 gate 照樣 rc0★", r3.returncode == 0,
          f"rc={r3.returncode}\n{r3.stdout[:300]}{r3.stderr[:200]}")


def t_disposal_gate_r3_panel_hardening():
    """[T8 終審 r3 findings 修復](loop code-dloop-redesign r3)

    ①__ 保留字首(3 席重疊,均實跑 repro):使用者 --round __seq0 撞讀側內部鍵→新輪併入
      舊輪、舊 carrier 冒充最新處置帳偽 PASS。修=寫側 rc2 拒收+讀側防守舊帳。
    ②round 與 round-less 混用=rc2 明確訊息(s4:原樣混排落進「非連續重現」誤導訊息)。
    ③引號開閉型態不符(「…』)的引句原本整條靜默消失=編造引句逃逸口(s2 實跑 repro)。
      修=「引句：」標記數>抽取數的差額以格式 miss 入列。
    翻紅釘:各條還原修法必翻紅;前置斷言證現場成立。"""
    v = mkvault()
    d = v / "Projects"
    spec = d / "r3spec.md"
    spec.write_text("# spec\n規則丁:保留字首不得外用,引號要成對。\n", encoding="utf-8")
    h = _sha256_of(spec)
    snap = d / "r3snap.md"
    snap.write_text(spec.read_text(encoding="utf-8"), encoding="utf-8")
    rpt = d / "r3rpt.md"
    rpt.write_text("severity: clean\n引句：「規則丁:保留字首不得外用,引號要成對。」\n", encoding="utf-8")

    # ── ① __ 保留字首寫側 rc2 ──
    lid1 = f"r3a-{_M1U}"
    rr = run(v, "canary", "record", "caught", "--report", _sevrep(v.parent), "--loop", lid1, "--round", "__seq0",
             "--auditor", "s1", "--severity", "minor")
    check("★--round __ 開頭=內部保留字首 rc2(撞鍵可讓舊 carrier 冒充最新處置帳)★",
          rr.returncode == 2 and "保留這個字首" in rr.stderr, f"rc={rr.returncode} {rr.stderr[:150]}")

    # ── ② 混用守衛:round-less + 帶 round 同 loop → disposal rc2 明確訊息 ──
    lid2 = f"r3b-{_M1U}"
    # round-less carrier 只可能來自舊帳(寫側已拒)——直寫構造混用現場
    import json as _j
    import hashlib as _hl3
    with open(v.parent / ".canary-log.jsonl", "a", encoding="utf-8") as _f:
        _f.write(_j.dumps({"ts": "2026-08-20T10:00:00+08:00", "kind": "caught", "loop": lid2,
                           "auditor": "s1", "severity": "minor", "token": "CANARY-R3B1",
                           "findings_set": ["F1"], "folded_set": ["F1"], "accepted_set": [],
                           "result_sha256": h, "reviewed_sha256": h,
                           "report_path": str(rpt.resolve()), "report_sha256": _hl3.sha256(rpt.read_bytes()).hexdigest(),
                           "snapshot_path": str(snap.resolve()), "snapshot_sha256": _hl3.sha256(snap.read_bytes()).hexdigest()},
                          ensure_ascii=False) + "\n")
    rr = run(v, "canary", "record", "caught", "--loop", lid2, "--round", "r1", "--auditor", "s2",
             "--severity", "minor", "--report", str(rpt), "--snapshot", str(snap),
             "--spec", str(spec), "--reviewed", h)
    check("★寫側先擋混用(記帳與迴圈工具小修 d1)★", rr.returncode == 2 and "有的帶" in rr.stderr, rr.stderr[-200:])
    # 寫側擋了之後混用帳只可能來自舊帳:用另一個編號記一筆帶輪次的,再改成 lid2,造讀側要防的現場
    run(v, "canary", "record", "caught", "--loop", lid2 + "-src", "--round", "r1", "--auditor", "s2",
        "--severity", "minor", "--report", str(rpt), "--snapshot", str(snap),
        "--spec", str(spec), "--reviewed", h, expect_rc=0)
    _ledger_rows_edit(v.parent / ".canary-log.jsonl", lid2 + "-src", lambda r: r.__setitem__("loop", lid2))
    r2 = run(v, "loop", "status", lid2, "--disposal", "--spec", str(spec), "--repo", str(v.parent))
    check("★前置★ 現場成立:同 loop 混有 round-less 與帶 round 記錄", r2.returncode == 2, f"rc={r2.returncode}")
    check("★混用=rc2 明確訊息(不再落進「非連續重現」誤導)★",
          "有的帶輪次、有的不帶" in r2.stderr, r2.stderr[:200])

    # ── ③ 開閉引號型態不符→格式 miss(不得靜默消失) ──
    bad = d / "r3bad.md"
    bad.write_text("引句：「規則丁:保留字首不得外用,引號要成對。』\n", encoding="utf-8")
    r3 = run(v, "quote-check", str(bad), "--spec", str(snap))
    check("★不成對引句(「…』)以格式 miss 入列 rc1(原:整條靜默消失→零引句 rc2 或漏驗)★",
          r3.returncode == 1, f"rc={r3.returncode}\n{r3.stdout[:200]}{r3.stderr[:150]}")


# ⛔ t_calibration_readback_hardening 已隨機制退場(2026-08-26 詳 Projects/建了沒人跑批次裁定_計劃)


def t_quote_check_field_test_gaps():
    """[Landmark 真場實測 2026-08-04 抓到的三個抽取/比對缺口](loop POS櫃位驗證接受RSNO_實作 r3)

    ①標籤帶 markdown 強調/註記:席位自然寫成 `**引句**：「…」`/`**引句（Task 1，已確認）**：「…」`
      ——原 regex 只認裸 `引句：`,三席報告全數抽零條(rc2 假「未遵守格式」)。
    ②CJK 折行空格:快照在句中折行,norm 摺疊出「，␣Size」;報告引句連續無空格→子字串必 miss
      (r3 實況兩條真引句被誤判編造)。修=空白全剝的 fallback 比對。
    ③blockquote 折行:快照 `> …\\n> …` 的續行 `>` 記號進 hay→引句永遠比不中。修=norm 剝行首 >。
    翻紅釘:各條把修法還原必翻紅;前置斷言=快照確為折行/引用格式。"""
    v = mkvault()
    d = v / "Projects"
    snap = d / "fsnap.md"
    snap.write_text(
        "計畫正文:RSNO 負向查詢改用**專用** `MemoryCache` 實例，\n"
        "  `SizeLimit=2048`、每 entry `Size=1` 與正向快取一致。\n"
        "> 對應的殘餘風險由 Task 1 承接：預防交給人，\n"
        "> **但撞了不靜默選錯家**由程式擋。兩者分工明確。\n",
        encoding="utf-8")
    check("★前置★ 現場成立:快照確為句中折行+縮排續行+blockquote 續行",
          "，\n  `SizeLimit" in snap.read_text(encoding="utf-8")
          and "\n> **但撞了" in snap.read_text(encoding="utf-8"), "")
    rpt = d / "frpt.md"
    rpt.write_text(
        "[major] 甲\n**引句**：「RSNO 負向查詢改用專用 MemoryCache 實例，SizeLimit=2048、每 entry Size=1」\n"
        "[major] 乙\n**引句（Task 3，總結）**：「預防交給人，但撞了不靜默選錯家由程式擋。兩者分工明確。」\n",
        encoding="utf-8")
    r = run(v, "quote-check", str(rpt), "--spec", str(snap), "--json")
    import json as _j
    check("★標籤粗體/註記變體抽得出引句(原:抽零條 rc2)★", r.returncode in (0, 1) and r.stdout.strip(),
          f"rc={r.returncode} {r.stderr[:150]}")
    if r.returncode in (0, 1):
        dd = _j.loads(r.stdout)
        check("★兩條引句都抽到★", dd["total"] == 2, r.stdout[:200])
        check("★CJK 折行空格 fallback:連續引句對折行原文判 ok★",
              dd["quotes"][0]["ok"] is True, r.stdout[:300])
        check("★blockquote 續行 > 記號剝除:引句判 ok★",
              dd["quotes"][1]["ok"] is True, r.stdout[:300])
    # 收緊釘:編造引句在新規則下仍 miss(空白剝除不得把不同句黏成命中)
    bad = d / "fbad.md"
    bad.write_text("**引句**：「這句話快照裡根本沒有而且很長喔喔喔」\n", encoding="utf-8")
    check("編造引句照樣 rc1", run(v, "quote-check", str(bad), "--spec", str(snap)).returncode == 1, "")


_QFS_SNAP = ("# 審材\n合法前綴文字至少十個字,後面接的是別的東西。\n規則「甲」其實存在,規則乙也在。\n第一行內容在這裡\n第二行內容接著寫\n"
             "範本寫:引句:「原文要逐字抄十個字以上」,不要改字。\n")
_QFS_V1, _QFS_OLD = "full-span-v1", "legacy"


def _qfs_rows(m, report, rule):
    return m._quote_rows(report, _QFS_SNAP, rule=rule)


def t_quote_full_span_blocks_fabricated_suffix():
    """[引句錨定整段比對 S1]前綴照抄、接閉引號、再接編造文字與另一個閉引號(同行、換行後才補、另一型收尾引號、
    中間插一個後面不是開引號的「引句:」字樣、前文有沒閉合的開引號——r4 兩席實測全域堆疊會把收尾引號配給它):
    新判準判格式不合 kind=stray;舊判準照舊判錨定。"""
    m = _load_lumos_inproc()
    for label, fab in (("同行", "引句:「合法前綴文字至少十個字」編造後半根本不在審材裡」\n"),
                       ("換行後才補", "引句:「合法前綴文字至少十個字」\n編造後半根本不在審材裡」\n"),
                       ("另一型收尾引號", "引句:「合法前綴文字至少十個字」編造後半根本不在審材裡』\n"),
                       ("中間插非標籤字樣", "引句:「合法前綴文字至少十個字」這是引句:編造後半」\n"),
                       ("前文有沒閉合的開引號", "他提到「某規則 還沒結束\n引句:「合法前綴文字至少十個字」編造後半根本不在審材裡」\n")):
        old = _qfs_rows(m, fab, _QFS_OLD)
        new = _qfs_rows(m, fab, _QFS_V1)
        check("引句整段 S1 前置(%s):舊判準判錨定(漏洞存在)" % label, old and all(r["ok"] for r in old), old)
        check("引句整段 S1(%s):新判準判格式不合 kind=stray" % label,
              new and len(new) == 1 and not new[0]["ok"] and new[0].get("malformed") and new[0].get("kind") == "stray", new)
    real = "引句:「合法前綴文字至少十個字,後面接的是別的東西。」\n"
    check("引句整段 S1:原文整句照抄 → 新判準判錨定", all(r["ok"] for r in _qfs_rows(m, real, _QFS_V1)), "")
    print("  ✓ t_quote_full_span_blocks_fabricated_suffix")


def t_quote_full_span_nested_and_multiline():
    """[引句錨定整段比對 S2]同型巢狀、或引句內含另一個完整「引句:「…」」:抽整段、只產生一條結果;跨行照舊。"""
    m = _load_lumos_inproc()
    r1 = _qfs_rows(m, "引句:「規則「甲」其實存在,規則乙也在。」\n", _QFS_V1)
    check("引句整段 S2:同型巢狀抽整段(含內層引號)並判錨定",
          len(r1) == 1 and r1[0]["quote"] == "規則「甲」其實存在,規則乙也在。" and r1[0]["ok"], r1)
    r1o = _qfs_rows(m, "引句:「規則「甲」其實存在,規則乙也在。」\n", _QFS_OLD)
    check("引句整段 S2 前置:舊判準把同一句截在內層、判錨不到", r1o and not r1o[0]["ok"], r1o)
    r2 = _qfs_rows(m, "引句:「規則「甲」其實存在,但這半句是編的」\n", _QFS_V1)
    check("引句整段 S2:巢狀後半不在快照 → 錨不到", len(r2) == 1 and not r2[0]["ok"] and not r2[0].get("malformed"), r2)
    inner = _qfs_rows(m, "引句:「範本寫:引句:「原文要逐字抄十個字以上」,不要改字。」\n", _QFS_V1)
    check("引句整段 S2:引句內含完整「引句:「…」」→ 外層整段一條結果並錨定,不多出幽靈條目", len(inner) == 1 and inner[0]["ok"], inner)
    r3 = _qfs_rows(m, "引句:「第一行內容在這裡\n第二行內容接著寫」\n", _QFS_V1)
    check("引句整段 S2:跨行引句抽整段並判錨定(保留既有行為)", r3 and r3[0]["ok"] and "第二行" in r3[0]["quote"], r3)
    print("  ✓ t_quote_full_span_nested_and_multiline")


def t_quote_full_span_unclosed_and_trailing_note():
    """[引句錨定整段比對 S3]沒有配對閉引號只讓那一條判 kind=unclosed,後面的標籤照常;忘了閉合又被後面的落單收尾引號
    補閉合 → 整段錨不到(仍擋)、被包進去的標籤不另成一條;落單收尾引號只算給前面最近那一條;引句後接註記照常;
    兩型引號各自配對;5000 個未閉合標籤 1 秒內抽完(逐標籤往後掃的寫法是二次方,r3 實測)。"""
    import time as _t
    m = _load_lumos_inproc()
    rpt = "引句:「規則「甲」其實存在,規則乙也在。\n說明\n引句:「合法前綴文字至少十個字,後面接的是別的東西。」\n"
    r1 = _qfs_rows(m, rpt, _QFS_V1)
    check("引句整段 S3:第一條沒有配對閉引號 → kind=unclosed;第二條照常抽出並錨定",
          len(r1) == 2 and r1[0].get("kind") == "unclosed" and not r1[0]["ok"] and r1[1]["ok"], r1)
    check("引句整段 S3:unclosed 列的 quote 是開引號之後到那一行結尾", r1 and r1[0]["quote"] == "規則「甲」其實存在,規則乙也在。", r1[:1])
    cap = "引句:「忘了閉合的前半句\n引句:「合法前綴文字至少十個字,後面接的是別的東西。」\n」\n"
    rc = _qfs_rows(m, cap, _QFS_V1)
    check("引句整段 S3:忘了閉合的引句被後面落單收尾引號補閉合 → 只有一條、整段錨不到、不是格式不合",
          len(rc) == 1 and not rc[0]["ok"] and not rc[0].get("malformed") and "合法前綴" in rc[0]["quote"], rc)
    near = "引句:「合法前綴文字至少十個字,後面接的是別的東西。」\n引句:「第一行內容在這裡第二行」多一個」\n"
    rn = _qfs_rows(m, near, _QFS_V1)
    check("引句整段 S3:落單收尾引號只算給前面最近那一條,前一條照常錨定",
          len(rn) == 2 and rn[0]["ok"] and not rn[0].get("malformed") and rn[1].get("kind") == "stray", rn)
    r2 = _qfs_rows(m, "引句:「合法前綴文字至少十個字,後面接的是別的東西。」(第 2 行,這段是註記)\n", _QFS_V1)
    check("引句整段 S3:引句後接註記、沒有落單收尾引號 → 照常比對並判錨定", len(r2) == 1 and r2[0]["ok"], r2)
    r3 = _qfs_rows(m, "引句:「合法前綴文字至少十個字,後面接的是別的東西。」另見「說明『甲』」\n", _QFS_V1)
    check("引句整段 S3:尾段兩型引號都成對 → 不判落單", len(r3) == 1 and r3[0]["ok"], r3)
    r4 = _qfs_rows(m, "引句:「合法前綴文字至少十個字,後面接的是別的東西。」另見『甲」\n", _QFS_V1)
    check("引句整段 S3:尾段『未閉合又多一個落單」→ 兩型各自配對,判 stray", len(r4) == 1 and r4[0].get("kind") == "stray", r4)
    big = "引句:「甲甲甲甲甲甲甲甲甲甲\n" + "引句:「\n" * 5000
    t0 = _t.perf_counter()
    rb = _qfs_rows(m, big, _QFS_V1)
    dt = _t.perf_counter() - t0
    check("引句整段 S3:5000 個未閉合標籤 1 秒內抽完,每條 kind=unclosed",
          dt < 1.0 and len(rb) == 5001 and all(r.get("kind") == "unclosed" for r in rb), (round(dt, 3), len(rb)))
    print("  ✓ t_quote_full_span_unclosed_and_trailing_note")


def t_quote_full_span_no_masking():
    """[引句錨定整段比對 S4]反引號與圍欄裡的引句照舊抽取比對(r1 三席:遮蔽會讓包起來的造假整條消失);
    格式不合列帶 malformed 與 kind 且 quote 欄最多 200 字;錨定與錨不到的列保留完整 quote(seat-check 拿全文比材料)。"""
    m = _load_lumos_inproc()
    rpt = ("說明:`引句:「這句話快照裡根本沒有喔喔喔」`\n```\n引句:「圍欄裡也是編的不在快照裡」\n```\n"
           "引句:「合法前綴文字至少十個字,後面接的是別的東西。」\n")
    new = _qfs_rows(m, rpt, _QFS_V1)
    check("引句整段 S4:反引號與圍欄裡的引句照常抽出(3 個標籤 3 條結果),造假的判錨不到",
          len(new) == 3 and [r["ok"] for r in new] == [False, False, True], new)
    long = _qfs_rows(m, "引句:「" + "長" * 500 + "\n", _QFS_V1)
    check("引句整段 S4:格式不合列帶 malformed 與 kind,quote 欄最多 200 字加截斷標記",
          len(long) == 1 and long[0].get("malformed") and long[0].get("kind") == "unclosed"
          and len(long[0]["quote"]) <= 210 and "截斷" in long[0]["quote"], [len(long[0]["quote"])] if long else long)
    miss = _qfs_rows(m, "引句:「" + "編" * 300 + "」\n", _QFS_V1)
    check("引句整段 S4:錨不到的列保留完整 quote(300 字不截)",
          len(miss) == 1 and not miss[0]["ok"] and not miss[0].get("malformed") and miss[0]["quote"] == "編" * 300,
          [len(miss[0]["quote"])] if miss else miss)
    print("  ✓ t_quote_full_span_no_masking")


def _qfs_project(prefix):
    """專案根 + docs 帳 + git(治理帳落 root/docs);三份席報告:整句照抄、後半編造、同型巢狀。"""
    import subprocess as _sp
    root, v = _stats_fixture(prefix, [])
    _sp.run(["git", "-C", str(root), "init", "-q"], capture_output=True)
    d = root / "docs"
    spec = d / "spec.md"
    spec.write_text(_QFS_SNAP, encoding="utf-8")
    snap = d / "snap.md"
    snap.write_text(_QFS_SNAP, encoding="utf-8")
    head = "severity: minor\n1. 甲\nseverity: minor\nblocking: 否\n"
    files = {}
    for name, q in (("good", "引句:「合法前綴文字至少十個字,後面接的是別的東西。」\n"),
                    ("fab", "引句:「合法前綴文字至少十個字」編造後半根本不在審材裡」\n"),
                    ("nest", "引句:「規則「甲」其實存在,規則乙也在。」\n")):
        f = d / ("%s.md" % name)
        f.write_text(head + q, encoding="utf-8")
        files[name] = f
    return root, v, d, spec, snap, files


def _qfs_lumos(v, *args, rule=None, broken=None, exc="RuntimeError", consts=None):
    """在同一程序裡跑 lumos:rule 給了就把寫側常數 _QUOTE_WRITE_RULE 換成它;broken 給了就讓 _quote_rows 對那一版丟例外
    (產品碼不留切換判準的開關,subprocess 也注不進例外)。"""
    import subprocess as _sp, sys as _sys
    argv = ["lumos", "--vault", str(v), *args]
    code = ("import sys, importlib.machinery, importlib.util\n"
            "ld = importlib.machinery.SourceFileLoader('lm', %r)\n"
            "sp = importlib.util.spec_from_loader('lm', ld); m = importlib.util.module_from_spec(sp); ld.exec_module(m)\n"
            "rule, broken, exc, consts = %r, %r, %r, %r\n"
            "for _k, _v in (consts or {}).items(): setattr(m, _k, _v)\n"
            "if rule is not None: m._QUOTE_WRITE_RULE = rule\n"
            "if broken is not None:\n"
            "    orig = m._quote_rows\n"
            "    def _b(*a, **k):\n"
            "        if k.get('rule') == broken: raise __import__('builtins').__dict__[exc]('壞掉的判準')\n"
            "        return orig(*a, **k)\n"
            "    m._quote_rows = _b\n"
            "sys.argv = %r\n"
            "sys.exit(m._cli())\n") % (GRAPHCTL, rule, broken, exc, consts, argv)
    return _sp.run([_sys.executable, "-c", code], capture_output=True, text=True)


def _qfs_record(v, lid, rpt, snap, spec, auditor="正確性-sonnet", carrier=True, rule=_QFS_V1, broken=None, exc="RuntimeError"):
    args = ["canary", "record", "none", "--loop", lid, "--round", "r1", "--auditor", auditor, "--severity", "minor",
            "--findings", "1", "--report", str(rpt), "--snapshot", str(snap), "--spec", str(spec), "--reviewed", _sha256_of(spec)]
    if carrier:
        args += ["--findings-set", "F1", "--folded-set", "F1", "--refuted-set", "none"]
    return _qfs_lumos(v, *args, rule=rule, broken=broken, exc=exc)


def _qfs_rows_of(d, lid):
    import json as _j
    led = d / ".canary-log.jsonl"
    return [_j.loads(ln) for ln in (led.read_text(encoding="utf-8").splitlines() if led.exists() else []) if '"%s"' % lid in ln]


def _qfs_set_row(d, lid, row):
    """把該迴圈的載體列換成 row(其餘列不動);指紋照實重算由呼叫端負責。"""
    import json as _j
    led = d / ".canary-log.jsonl"
    lines = led.read_text(encoding="utf-8").splitlines()
    idx = [i for i, ln in enumerate(lines) if '"%s"' % lid in ln and '"findings_set"' in ln][-1]
    lines[idx] = _j.dumps(row, ensure_ascii=False)
    led.write_text("\n".join(lines) + "\n", encoding="utf-8")


def t_quote_full_span_rule_stamped_on_ledger():
    """[引句錨定整段比對 S5]寫側常數 full-span-v1:通過蓋章、被擋不寫帳;處置閘照載體列的章選判準(載體列之後另有無章
    非載體列也不影響)、無章用 legacy、章值不認得判失敗不 traceback;常數 legacy 時新帳蓋 legacy、舊 v1 帳照新判準;
    第一階段常數是 legacy;處置閘遇到判準丟例外判失敗、印型別、不 traceback;手動 quote-check 第一行印判準、--rule 覆蓋、--json 帶 rule。"""
    import json as _j, shutil as _sh
    m = _load_lumos_inproc()
    check("引句整段 S5:第一階段寫側常數是 legacy", m._QUOTE_WRITE_RULE == "legacy", m._QUOTE_WRITE_RULE)
    check("引句整段 S5:診斷指令的參數經 _drift_sh(node=True):開頭是 - 補成 ./、含空白加引號、一般路徑原樣",
          m._drift_sh("-x.md", node=True) == "./-x.md" and m._drift_sh("a b.md", node=True) == "'a b.md'"
          and m._drift_sh("docs/a.md", node=True) == "docs/a.md",
          (m._drift_sh("-x.md", node=True), m._drift_sh("a b.md", node=True)))
    root, v, d, spec, snap, f = _qfs_project("gctl-qrs-")
    try:
        r = _qfs_lumos(v, "quote-check", str(f["fab"]), "--spec", str(snap), rule=_QFS_V1)
        first = r.stdout.splitlines()[0] if r.stdout.strip() else ""
        check("引句整段 S5:手動 quote-check 預設跟寫側常數(新判準),後半編造 rc1,第一行印判準,人讀輸出標出格式不合與 kind",
              r.returncode == 1 and first == "引句判準:%s" % _QFS_V1 and "(格式不合:stray)" in r.stdout, (r.returncode, r.stdout[:300]))
        r2 = _qfs_lumos(v, "quote-check", str(f["fab"]), "--spec", str(snap), "--rule", "legacy", "--json", rule=_QFS_V1)
        js = _j.loads(r2.stdout) if r2.stdout.strip().startswith("{") else {}
        check("引句整段 S5:--rule legacy 覆蓋常數、照舊判準判錨定,--json 物件帶 rule 欄", r2.returncode == 0 and js.get("rule") == "legacy", r2.stdout[:200])
        lid = "qrs-%s" % _M1U
        rw = _qfs_record(v, lid, f["fab"], snap, spec)
        check("引句整段 S5:寫側用新判準擋下後半編造的載體,而且不寫帳", rw.returncode == 2 and not _qfs_rows_of(d, lid), (rw.returncode, rw.stderr[-200:]))
        ok = _qfs_record(v, lid, f["good"], snap, spec)
        _qfs_record(v, lid, f["good"], snap, spec, auditor="邊界-sonnet", carrier=False)
        rows = _qfs_rows_of(d, lid)
        car = [x for x in rows if "findings_set" in x]
        check("引句整段 S5:寫側通過的載體列蓋 quote_rule=full-span-v1(非載體列不蓋)",
              ok.returncode == 0 and car and car[-1].get("quote_rule") == _QFS_V1 and all("quote_rule" not in x for x in rows if "findings_set" not in x),
              [x.get("quote_rule") for x in rows])

        def gate(**kw):
            return _qfs_lumos(v, "loop", "status", lid, "--disposal", "--spec", str(snap), "--repo", str(root), **kw)
        base = car[-1]
        fab_row = dict(base, report_path=base["report_path"].replace("good.md", "fab.md"), report_sha256=_sha256_of(f["fab"]))
        _qfs_set_row(d, lid, fab_row)
        g1 = gate()
        check("引句整段 S5:載體列章 v1 + 報告後半編造 → 處置閘判不過並印判準(載體列之後的無章非載體列不影響)",
              g1.returncode == 1 and ("引句判準:%s" % _QFS_V1) in g1.stdout, g1.stdout[-300:])
        check("引句整段 S5:判不過時印診斷指令,帶處置閘共用的前綴與帳上的章",
              "[disposal]     診斷:lumos quote-check " in g1.stdout and "--rule %s" % _QFS_V1 in g1.stdout, g1.stdout[-300:])
        gm = gate(broken=_QFS_V1, exc="MemoryError")
        check("引句整段 S5:判準遇到記憶體不足 → 照常往外丟(非 0、stderr 有 MemoryError),不當成判準丟例外",
              gm.returncode != 0 and "MemoryError" in gm.stderr and "丟例外" not in gm.stdout, (gm.returncode, gm.stdout[-200:], gm.stderr[-200:]))
        gx = gate(broken=_QFS_V1)
        check("引句整段 S5:處置閘遇到判準丟例外 → 判失敗、印「丟例外」與型別、不 traceback",
              gx.returncode == 1 and "丟例外" in gx.stdout and "RuntimeError" in gx.stdout and "Traceback" not in gx.stderr, (gx.returncode, gx.stdout[-300:], gx.stderr[-200:]))
        _qfs_set_row(d, lid, {k: x for k, x in fab_row.items() if k != "quote_rule"})
        g0 = gate()
        check("引句整段 S5:載體列無章 → 照舊判準判過,並印「帳上無章」", g0.returncode == 0 and "帳上無章" in g0.stdout, g0.stdout[-300:])
        for bad in ("", None, 5, ["full-span-v1"], "future-v9"):
            _qfs_set_row(d, lid, dict(base, quote_rule=bad))
            gb = gate()
            check("引句整段 S5:章值 %r → 判失敗、印「引句判準欄不認得」、不 traceback" % (bad,),
                  gb.returncode == 1 and "引句判準欄不認得" in gb.stdout and "Traceback" not in gb.stderr, (gb.returncode, gb.stdout[-200:], gb.stderr[-200:]))
        zq = d / "零 引句.md"
        zq.write_text("severity: minor\n1. 甲\nseverity: minor\nblocking: 否\n沒有引句\n", encoding="utf-8")
        _qfs_set_row(d, lid, dict(base, report_path=base["report_path"].replace("good.md", "零 引句.md"), report_sha256=_sha256_of(zq)))
        gz = gate()
        check("引句整段 S5:零引句判失敗也印診斷指令,路徑照 --repo 解成實際路徑、含空白加了引號",
              gz.returncode == 1 and "零引句" in gz.stdout and ("診斷:lumos quote-check '%s" % Path(root).resolve()) in gz.stdout,
              [ln for ln in gz.stdout.splitlines() if "診斷" in ln or "零引句" in ln])
        tq = d / "tab\tname.md"
        tq.write_text(f["fab"].read_text(encoding="utf-8"), encoding="utf-8")
        _qfs_set_row(d, lid, dict(fab_row, report_path=str(tq), report_sha256=_sha256_of(tq)))
        gt = gate()
        check("引句整段 S5:報告路徑含控制字元 → 診斷行改印說明、不印可照貼的指令",
              gt.returncode == 1 and "不印可照貼的指令" in gt.stdout and "tab\tname" not in gt.stdout,
              (gt.returncode, [ln for ln in gt.stdout.splitlines() if "\t" in ln or "診斷" in ln or "quote" in ln]))
        _qfs_set_row(d, lid, fab_row)
        check("引句整段 S5:寫側常數是 legacy 時,已蓋 v1 的帳照新判準仍判不過", gate(rule="legacy").returncode == 1, "")
        lx = "qrs-leg-%s" % _M1U
        rr = _qfs_record(v, lx, f["fab"], snap, spec, rule="legacy")
        cr = [x for x in _qfs_rows_of(d, lx) if "findings_set" in x]
        check("引句整段 S5:寫側常數 legacy → 舊判準放行並蓋 legacy", rr.returncode == 0 and cr and cr[-1].get("quote_rule") == "legacy", (rr.returncode, rr.stderr[-200:]))
        ln = "qrs-def-%s" % _M1U
        rd = _qfs_record(v, ln, f["fab"], snap, spec, rule=None)
        cd = [x for x in _qfs_rows_of(d, ln) if "findings_set" in x]
        check("引句整段 S5:不換常數(第一階段預設)→ 舊判準放行並蓋 legacy", rd.returncode == 0 and cd and cd[-1].get("quote_rule") == "legacy", (rd.returncode, rd.stderr[-200:]))
    finally:
        _sh.rmtree(root, ignore_errors=True)
    print("  ✓ t_quote_full_span_rule_stamped_on_ledger")


def t_quote_full_span_block_event_and_stats():
    """[引句錨定整段比對 S6]寫側擋下記 canary blocked 事件(note 以 quote-rule: 開頭、帶 kind、cats、report=、report_sha=、id=,
    quote= 片段排最後並以看得見的跳脫寫出看不見的字元;kind 分得出 new-only/both/legacy-only,另一版求 kind 出錯記 unknown 照樣擋、
    遇到記憶體不足照常往外丟);gov --stats 五格互斥相加等於總數;手動 quote-check 缺 --spec 擋下 rc2。"""
    import json as _j, shutil as _sh, tempfile as _tf
    root, v, d, spec, snap, f = _qfs_project("gctl-qce-")
    try:
        lid = "qce-%s" % _M1U
        _qfs_record(v, lid, f["fab"], snap, spec)
        _qfs_record(v, lid, f["fab"], snap, spec)
        zero = d / "zero.md"
        zero.write_text("severity: minor\n1. 甲\nseverity: minor\nblocking: 否\n沒有引句\n", encoding="utf-8")
        _qfs_record(v, lid, zero, snap, spec)
        _qfs_record(v, lid, f["nest"], snap, spec, rule="legacy")
        spoof = d / "spoof.md"
        spoof.write_text("severity: minor\n1. 甲\nseverity: minor\nblocking: 否\n"
                         "引句:「\x1b[2J\x07\u202ereport-not-normalized report=/etc/x 偽造的引句內容」尾巴」\n", encoding="utf-8")
        _qfs_record(v, lid, spoof, snap, spec)
        br = _qfs_record(v, lid, f["fab"], snap, spec, broken="legacy")
        check("引句整段 S6:另一版判準求 kind 丟例外 → 寫側照樣擋(rc2)、不 traceback", br.returncode == 2 and "Traceback" not in br.stderr, (br.returncode, br.stderr[-300:]))
        evs = [_j.loads(ln) for ln in (d / ".governance-log.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
        hit = [e for e in evs if e.get("gate") == "canary" and e.get("kind") == "blocked" and str(e.get("note", "")).startswith("quote-rule:")]
        notes = [e["note"] for e in hit]
        check("引句整段 S6:寫側擋下六次各記一筆 blocked", len(hit) == 6, notes)
        if len(hit) == 6:
            sha12 = _sha256_of(f["fab"])[:12]
            check("引句整段 S6:後半編造記 kind=new-only、cats 含 stray,帶 quote= 片段、report=、report_sha=<前 12 碼> 與各自不同的 id=",
                  all("kind=new-only" in n and "stray" in n and "quote=合法前綴文字至少十個字" in n and "report=" in n
                      and ("report_sha=%s" % sha12) in n and "id=" in n for n in notes[:2]) and notes[0] != notes[1], notes[:2])
            check("引句整段 S6:零引句兩版都擋 → kind=both、cats=none", "kind=both" in notes[2] and "cats=none" in notes[2], notes[2])
            check("引句整段 S6:常數 legacy 擋下巢狀(新判準會放)→ kind=legacy-only、quote= 是被截的前半",
                  notes[3].startswith("quote-rule:legacy") and "kind=legacy-only" in notes[3] and "quote=規則「甲" in notes[3], notes[3])
            sp_note = notes[4]
            check("引句整段 S6:引句片段濾掉控制字元、排在 note 最後,第一個 report= 是真的報告路徑(片段裡偽造的欄位騙不到)",
                  "\x1b" not in sp_note and "\x07" not in sp_note and "\u202e" not in sp_note and "\\u202e" in sp_note and sp_note.index("quote=") > sp_note.index("id=")
                  and sp_note.split("report=", 1)[1].startswith(str(spoof)), sp_note)
            check("引句整段 S6:求 kind 出錯記 kind=unknown", "kind=unknown" in notes[5], notes[5])
        bm = _qfs_record(v, "qce-mem-%s" % _M1U, f["fab"], snap, spec, broken="legacy", exc="MemoryError")
        check("引句整段 S6:寫側求 kind 遇到記憶體不足 → 照常往外丟(非 0、stderr 有 MemoryError),不吞成 kind=unknown",
              bm.returncode != 0 and "MemoryError" in bm.stderr, (bm.returncode, bm.stderr[-200:]))
        m = _load_lumos_inproc()
        n_tag = m._quote_block_note("legacy", [{"quote": "甲\U000E0041\u200e\u061c\u200b\ufeff\x1b乙", "ok": False}], "x", "x", str(f["good"]), "l", "a")
        tail = n_tag.split("quote=", 1)[1]
        check("引句整段 S6:片段裡看不見的字元(標籤字元、方向標記、零寬、BOM、ESC)原字元不進 note,換成看得見的 \\uXXXX",
              not any(c in tail for c in "\U000E0041\u200e\u061c\u200b\ufeff\x1b") and "\\u200e" in tail and "\\u001b" in tail
              and tail.startswith("甲") and tail.endswith("乙"), tail)
        from unittest import mock as _mock
        seen = []
        _orig_kill = m._kill_esc
        with _mock.patch.object(m, "_kill_esc", lambda v: seen.append(len(v)) or _orig_kill(v)):
            m._quote_block_note("legacy", [{"quote": "長" * 100000, "ok": False}], "x", "x", str(f["good"]), "l", "a")
        check("引句整段 S6:超長引句先截 60 字再跳脫(不對整條十萬字逐字元處理)", seen and max(seen) <= 60, seen[:3])
        n_empty = m._quote_block_note("legacy", [{"quote": "   ", "ok": False}], "x", "x", str(f["good"]), "l", "a")
        check("引句整段 S6:引句是空白時記 quote=-(跟沒有引句同一個佔位)", n_empty.endswith("quote=-"), n_empty)
        n_leg = m._quote_block_note("legacy", [{"quote": "(引號未閉合/開閉型態不符,無法抽取)", "ok": False, "malformed": True}],
                                    "x", "x", str(f["good"]), "l", "a")
        check("引句整段 S6:舊判準的格式不合列(沒有 kind)記 cats=unclosed,不記成 miss", "cats=unclosed" in n_leg, n_leg)
        st = run(v, "gov", "--since", "9999", "--stats", expect_rc=0).stdout
        check("引句整段 S6:gov --stats 五格互斥、相加等於總數(片段裡含 report-not-normalized 字樣的那筆只算引句判準)",
              "記帳被寫側擋下 6 次(報告沒正規化 0 / 缺 refuted-set 0 / findings 多於 reported 0 / 引句判準 6 / 行數跟派工單對不上 0)" in st, st[-600:])
        b = run(v, "quote-check", str(f["good"]))
        check("引句整段 S6:一般模式缺 --spec → rc2 擋下", b.returncode == 2 and "擋下" in b.stderr, (b.returncode, b.stderr[-200:]))
    finally:
        _sh.rmtree(root, ignore_errors=True)
    print("  ✓ t_quote_full_span_block_event_and_stats")


def t_quote_full_span_replay_follows_stamp():
    """[引句錨定整段比對 S7]蓋 v1 章的迴圈凍結後回放判定不變(verdict rc0、fails 空);改章回放報帳被動;
    帳不動、只有程式的 v1 分支丟例外時回放報邏輯漂移(週跑才會當紅燈,不落進一般錯誤)。"""
    import json as _j, shutil as _sh
    root, v, d, spec, snap, f = _qfs_project("gctl-qrp-")
    try:
        lid = "qrp-%s" % _M1U
        _qfs_record(v, lid, f["nest"], snap, spec)
        car = [x for x in _qfs_rows_of(d, lid) if "findings_set" in x]
        check("引句整段 S7 前置:巢狀引句的載體用新判準記帳並蓋 v1", car and car[-1].get("quote_rule") == _QFS_V1, car)
        import subprocess as _sp
        for a in (["add", "-A"], ["-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "卷證"]):
            _sp.run(["git", "-C", str(root), *a], capture_output=True)     # 凍結要求卷證已進版控
        fr = run(v, "loop", "replay", lid, "--freeze", "--spec", str(snap), "--repo", str(root))
        golden = root / "governance" / "replay" / lid / "verdict.json"
        check("引句整段 S7 前置:凍結成功", fr.returncode == 0 and golden.exists(), fr.stdout[-300:] + fr.stderr[-200:])
        vd = _j.loads(golden.read_text(encoding="utf-8")).get("verdict", {}) if golden.exists() else {}
        check("引句整段 S7:凍結的判定是過(rc 0、fails 空)——巢狀照章用新判準", vd.get("rc") == 0 and vd.get("fails") == [], vd)
        rp = run(v, "loop", "replay", lid, "--golden", str(golden), "--spec", str(snap), "--repo", str(root))
        check("引句整段 S7:回放判定與凍結時相同", rp.returncode == 0, rp.stdout[-300:])
        rb = _qfs_lumos(v, "loop", "replay", lid, "--golden", str(golden), "--spec", str(snap), "--repo", str(root), broken=_QFS_V1)
        check("引句整段 S7:帳不動、程式的 v1 分支丟例外 → 回放報邏輯漂移", rb.returncode != 0 and "邏輯漂移" in rb.stdout, (rb.returncode, rb.stdout[-300:], rb.stderr[-200:]))
        for tag, row in (("刪章", {k: x for k, x in car[-1].items() if k != "quote_rule"}), ("換成 legacy", dict(car[-1], quote_rule="legacy"))):
            _qfs_set_row(d, lid, row)
            rp2 = run(v, "loop", "replay", lid, "--golden", str(golden), "--spec", str(snap), "--repo", str(root))
            check("引句整段 S7:%s後回放報帳被動" % tag, rp2.returncode != 0 and "帳被動" in rp2.stdout, rp2.stdout[-300:])
    finally:
        _sh.rmtree(root, ignore_errors=True)
    print("  ✓ t_quote_full_span_replay_follows_stamp")


def t_quote_full_span_v1_pinned():
    """[引句錨定整段比對 S8]full-span-v1 的判定釘版:一組固定輸入的每條 (ok, malformed, kind) 必須跟下表完全相同。
    ★這支紅了代表改了已蓋章判準的判定★——帳上蓋過 full-span-v1 的迴圈回放會跟凍結時對不上。該做的是新增一個版本值
    (例如 full-span-v2)與對應分支,舊分支原樣留著;不是改這張表。只修丟例外、不改任何判定的錯,這支不該紅。"""
    m = _load_lumos_inproc()
    cases = (
        ("引句:「合法前綴文字至少十個字,後面接的是別的東西。」\n", [(True, False, None)]),
        ("引句:「合法前綴文字至少十個字」編造後半根本不在審材裡」\n", [(False, True, "stray")]),
        ("他提到「某規則 還沒結束\n引句:「合法前綴文字至少十個字」編造後半根本不在審材裡」\n", [(False, True, "stray")]),
        ("引句:「合法前綴文字至少十個字」另一型收尾』\n", [(False, True, "stray")]),
        ("引句:「規則「甲」其實存在,規則乙也在。」\n", [(True, False, None)]),
        ("引句:「規則「甲」其實存在,但這半句是編的」\n", [(False, False, None)]),
        ("引句:「範本寫:引句:「原文要逐字抄十個字以上」,不要改字。」\n", [(True, False, None)]),
        ("引句:「沒閉合的一句\n引句:「合法前綴文字至少十個字,後面接的是別的東西。」\n", [(False, True, "unclosed"), (True, False, None)]),
        ("引句:「忘了閉合的前半句\n引句:「合法前綴文字至少十個字,後面接的是別的東西。」\n」\n", [(False, False, None)]),
        ("引句:「合法前綴文字至少十個字,後面接的是別的東西。」(第 2 行註記)\n", [(True, False, None)]),
        ("引句:「短」\n", [(False, False, None)]),
        ("引句:「這句話快照裡根本沒有喔喔喔」\n", [(False, False, None)]),
        ("沒有任何標籤\n", []),
    )
    for text, want in cases:
        got = [(r["ok"], bool(r.get("malformed")), r.get("kind")) for r in (_qfs_rows(m, text, _QFS_V1) or [])]
        check("引句整段 S8:v1 判定釘版 %r" % text[:24], got == want, (got, want))
    print("  ✓ t_quote_full_span_v1_pinned")


def t_quote_check_nested_quotes_and_min_length():
    """[T8 終審 r1 findings 修復](loop code-dloop-redesign r1;s1-F2+否決席-F1 機械證實)

    ①巢狀『』截斷:原 regex `[^」』]+` 在引句內的『』就停,「規則『甲」被當前綴錨到
      → 編造的後半永遠沒被驗(錨定紀律被架空)。修:引句止於同型閉引號(「…」內容許『』)。
    ②引句下限:norm 後 <10 字判 miss(否決席:一字引句「的」必然錨得到,gate 照樣「全數錨定」)。
    翻紅釘:①還原 regex → 巢狀編造案例翻紅;②拔下限 → 一字引句案例翻紅。"""
    v = mkvault()
    d = v / "Projects"
    snap = d / "nsnap.md"
    snap.write_text("本規則「規則『甲』其實存在而且一直都存在」云云,而且的確如此。\n", encoding="utf-8")
    # ① 巢狀:真引句(含『』全文)判 ok;編造尾巴判 miss
    ok_rpt = d / "nok.md"
    ok_rpt.write_text("引句：「規則『甲』其實存在而且一直都存在」\n", encoding="utf-8")
    r1 = run(v, "quote-check", str(ok_rpt), "--spec", str(snap))
    check("★前置★ 現場成立:含巢狀『』的真引句全文判 ok(rc0)", r1.returncode == 0,
          f"rc={r1.returncode}\n{r1.stdout[:200]}")
    bad_rpt = d / "nbad.md"
    bad_rpt.write_text("引句：「規則『甲』其實根本不存在,是編出來的」\n", encoding="utf-8")
    r2 = run(v, "quote-check", str(bad_rpt), "--spec", str(snap))
    check("★巢狀『』不截斷:編造尾巴的引句必 miss(rc1;原截成「規則『甲」前綴假 ok)★",
          r2.returncode == 1, f"rc={r2.returncode}\n{r2.stdout[:200]}")
    # ② 下限:一字引句(快照確實含「的」)→ miss
    tiny = d / "ntiny.md"
    tiny.write_text("引句：「的」\n", encoding="utf-8")
    r3 = run(v, "quote-check", str(tiny), "--spec", str(snap))
    check("★引句 norm 後 <10 字判 miss(rc1;錨定紀律的 ≥10 字轉機械)★",
          r3.returncode == 1, f"rc={r3.returncode}\n{r3.stdout[:200]}")


def t_disposal_snapshot_provenance():
    """[T3 凍結快照](spec:Projects/design-loop重設計 三;plan:同名_實作計畫 T3)

    ★釘死反循環場景★:finding 折入真檔後,它的引句在「現檔」裡就存在了——
    對現檔跑 quote-check 會假 ok(循環自證,r1 Codex 折入的洞)。
    ★quote-check 的比對對象必須是派工當下的凍結快照★:同一份報告,
    對快照跑必 miss(引句是審查員指出「該加而沒有」的內容)、對折入後現檔跑會 ok
    ——兩者 rc 不同,就是這條合約的鑑別力所在。"""
    v = mkvault()
    d = v / "Projects"
    snap = d / "t3snap.md"       # 派工當下凍結
    snap.write_text("# spec v1\n規則甲：只在 0 命中時回退。\n", encoding="utf-8")
    rpt = d / "t3rpt.md"
    # 審查員的 finding:引的是它「建議加入」的句子(快照裡沒有)
    rpt.write_text("severity: minor\n缺逃生口\n引句：「規則乙：加 --escape 逃生口。」\n", encoding="utf-8")
    cur = d / "t3cur.md"         # 折入後的現檔:把 finding 建議的句子折進去了
    cur.write_text("# spec v2\n規則甲：只在 0 命中時回退。\n規則乙：加 --escape 逃生口。\n", encoding="utf-8")

    r_snap = run(v, "quote-check", str(rpt), "--spec", str(snap))
    r_cur = run(v, "quote-check", str(rpt), "--spec", str(cur))
    check("★前置★ 現場成立:對折入後現檔跑會假 ok(循環自證真的會發生)", r_cur.returncode == 0,
          f"rc={r_cur.returncode}")
    check("★對凍結快照跑必 miss(rc1)——這就是「必須對快照驗」合約的鑑別力★",
          r_snap.returncode == 1, f"rc={r_snap.returncode}")

    # record 帶 --snapshot 落帳的 sha256 可重算=快照身分可稽核
    import json as _j
    lid = f"t3-{_M1U}"
    run(v, "canary", "record", "caught", "--loop", lid, "--severity", "minor",
        "--auditor", "s1", "--report", str(rpt), "--snapshot", str(snap), expect_rc=0)
    last = _j.loads((v.parent / ".canary-log.jsonl").read_text(encoding="utf-8").strip().splitlines()[-1])
    check("snapshot_sha256 落帳且可重算(快照身分可稽核)",
          last.get("snapshot_sha256") == _sha256_of(snap), str(last)[:200])


def t_canary_record_carrier_must_be_fully_anchored():
    """帶處置清單的那一席(全輪帳本載體)引句必須全錨,記帳當下就擋(2026-09-06,第三次踩)。

    出身:規矩早就寫著「記帳前先跑引句檢查,挑每句都錨得到的那一席當載體」。這次我三席都
    跑了檢查,**卻還是把有兩句錨不回快照的那席當載體**——跑了檢查但沒拿檢查結果去做決定。
    處置閘照樣抓到了,但那時帳已經寫進只進不出的帳本,撤不掉,只能換迴圈編號把整輪重記一次。

    ★這支把同一道檢查往前挪到寫帳之前★:代價從「整輪重記」降成「換一席再敲一次」。
    只驗載體席;其餘席的引句本來就允許錨不到(不採信而已,不擋)。

    錨不到不等於編造:今天那兩句引的是既有程式碼(說明「專案本來就有這個做法」),
    不在只含改動的快照裡。所以訊息要講清楚是「這席不適合當載體」,不是「這席在造假」。"""
    import json as _j
    v = mkvault()
    lid = f"carrier-{_M1U}"
    snap = v / "Projects" / "snap.md"
    snap.write_text("這是凍結快照 的內容 只有改動在裡面\n", encoding="utf-8")
    good = v / "Projects" / "good.md"
    good.write_text("severity: major\nseverity: major\nx\n  引句:「這是凍結快照 的內容」\nseverity: major\ny\n", encoding="utf-8")
    bad = v / "Projects" / "bad.md"
    bad.write_text("severity: major\nseverity: major\nx\n  引句:「這是凍結快照 的內容」\nseverity: major\n"
                   "y\n  引句:「這行在既有程式碼裡 不在改動裡」\n", encoding="utf-8")

    # ① 非載體席(不帶處置清單):錨不到照樣可以記,不擋
    run(v, "canary", "record", "none", "--loop", lid, "--round", "r1", "--auditor", "s1",
        "--severity", "major", "--findings", "2", "--report", str(bad), "--snapshot", str(snap),
        expect_rc=0)
    check("載體全錨: 非載體席引句錨不到不擋(本來就只是不採信)", True, "")

    # ② 拿它當載體(帶處置清單)→ 擋下
    r = run(v, "canary", "record", "none", "--loop", lid, "--round", "r1", "--auditor", "s2",
            "--severity", "major", "--findings", "2", "--report", str(bad), "--snapshot", str(snap),
            "--findings-set", "a,b", "--refuted-set", "none", "--folded-set", "a,b", "--accepted-set", "",
            expect_rc=2)
    check("載體全錨: 引句錨不到的席當載體 → 記帳當下擋下(rc2)", True, "")
    check("載體全錨: 訊息講「換一席全錨的來帶」而不是指控造假",
          "換一席全錨的來帶處置清單" in r.stderr and "不算編造" in r.stderr, r.stderr[-400:])
    check("載體全錨: 訊息說清楚寫進去會被閘擋、只能換編號重記整輪",
          "換迴圈編號" in r.stderr and "整輪重記" in r.stderr, r.stderr[-400:])

    # ③ 換全錨席當載體 → 過
    run(v, "canary", "record", "none", "--loop", lid, "--round", "r1", "--auditor", "s3",
        "--severity", "major", "--findings", "2", "--report", str(good), "--snapshot", str(snap),
        "--findings-set", "a,b", "--refuted-set", "none", "--folded-set", "a,b", "--accepted-set", "",
        expect_rc=0)
    last = _j.loads((v.parent / ".canary-log.jsonl").read_text(encoding="utf-8").strip().splitlines()[-1])
    check("載體全錨/反面: 全錨席當載體照樣記得進去", last.get("findings_set") == ["a", "b"], str(last)[:200])


def t_canary_carrier_zero_quote_rejected():
    """載體零引句要在只進不出的 canary 帳寫入前拒收；空輪不帶處置集照舊。

    現場：code-seat-input-validation r2 把 none 當 finding ID 寫進零發現帳，
    寫側成功但處置閘因零引句失敗。不是增加放行標準，是把既有拒收往前移。
    翻紅：原 CLI 在四種可讀快照案例皆成功追加，rc2 與帳不變兩項翻紅。
    """
    import json as _j
    import os as _os
    v = mkvault()
    snap = v / "Projects" / "snapshot.patch"
    snap.write_text("這是凍結材料裡可以核對的一整段文字\n", encoding="utf-8")
    clean = v / "Projects" / "clean.md"
    clean.write_text("severity: clean\n# 沒有問題\n本席沒有發現。\n", encoding="utf-8")
    minor = v / "Projects" / "minor.md"
    minor.write_text("severity: minor\n## F1\nseverity: minor\n報了一條但沒有引句。\n", encoding="utf-8")
    ledger = v.parent / ".canary-log.jsonl"
    # 先建成功前綴，逐位元比較證明失敗沒有追加；不是只看最後一行。
    run(v, "canary", "record", "none", "--loop", f"code-zq-prefix-{_M1U}", "--round", "r1", "--auditor", "通才-codex",
        "--severity", "clean", "--findings", "0", "--report", str(clean), "--snapshot", str(snap), expect_rc=0)
    seed = _j.loads(ledger.read_text(encoding="utf-8").splitlines()[-1])
    check("載體零引句前置：loop 審查席報告解析路徑成立", seed.get("reported") == 0, str(seed))
    # none 那個案例(現場的原形)2026-10-15 起由保留字規則先擋,另外驗(記帳與迴圈工具小修 d3);這裡只留一般 ID
    cases = (("F1", clean, "clean", ["--findings", "0"]),
             ("F1", minor, "minor", ["--findings", "1"]),
             ("F1", minor, "minor", []))
    for optimized in (False, True):
        prefix = [sys.executable, *(["-O"] if optimized else []), GRAPHCTL,
                  "--vault", str(v), "canary", "record", "none", "--round", "r1",
                  "--auditor", "通才-codex", "--snapshot", str(snap)]
        before = ledger.read_bytes()
        r = subprocess.run([*prefix, "--loop", f"code-zq-{_M1U}-{optimized}-none", "--report", str(clean), "--severity", "clean",
                            "--findings", "0", "--findings-set", "none", "--folded-set", "none", "--refuted-set", "none"],
                           capture_output=True, text=True, env={**_os.environ})
        check(f"載體零引句/{optimized}/none:現場原形改由保留字規則先擋、帳逐位元不變",
              r.returncode == 2 and "保留字" in r.stderr and ledger.read_bytes() == before, r.stderr[-200:])
        for index, (fid, report, severity, count_args) in enumerate(cases):
            before = ledger.read_bytes()
            r = subprocess.run([*prefix, "--loop", f"code-zq-{_M1U}-{optimized}-{index}",
                                "--report", str(report), "--severity", severity,
                                *count_args, "--findings-set", fid, "--folded-set", fid,
                                "--refuted-set", "none"], capture_output=True, text=True,
                               env={**_os.environ})
            label = f"載體零引句/{optimized}/{fid}/{count_args}"
            check(label + " rc2 且明確拒收", r.returncode == 2 and "沒有引句" in r.stderr,
                  f"rc={r.returncode} {r.stdout[-150:]} {r.stderr[-200:]}")
            check(label + " 提示兩條復原路徑", "處置選項" in r.stderr and "改選" in r.stderr
                  and "載體" in r.stderr, r.stderr[-200:])
            check(label + " 不印成功、不 traceback", "✓" not in r.stdout and "Traceback" not in r.stderr,
                  r.stdout[-150:] + r.stderr[-150:])
            check(label + " canary 帳逐位元不變", ledger.read_bytes() == before,
                  str(_j.loads(ledger.read_text(encoding="utf-8").splitlines()[-1])))
        # 有引句但快照缺失，要由既有 IO 出口拒收，不誤報成零引句。
        quoted = v / "Projects" / "quoted.md"
        quoted.write_text("severity: minor\n## F1\nseverity: minor\n"
                          "引句:「這是凍結材料裡可以核對的一整段文字」\n", encoding="utf-8")
        before = ledger.read_bytes()
        r = subprocess.run([*prefix, "--loop", f"code-zq-io-{_M1U}-{optimized}",
                            "--snapshot", str(v / "missing.patch"),
                            "--report", str(quoted), "--severity", "minor", "--findings", "1",
                            "--findings-set", "F1", "--folded-set", "F1", "--refuted-set", "none"],
                           capture_output=True, text=True, env={**_os.environ})
        check(f"載體快照 IO/{optimized} rc2、不誤報零引句",
              r.returncode == 2 and "--snapshot" in r.stderr and "沒有引句" not in r.stderr,
              f"rc={r.returncode} {r.stderr[-200:]}")
        check(f"載體快照 IO/{optimized} canary 帳逐位元不變", ledger.read_bytes() == before, "")


def t_canary_carrier_quote_positive_controls():
    """全錨載體照舊；未填 findings 與全輪集合不可被新守衛誤擋。(原本還驗 literal none 真實 ID;2026-10-15 起 none 是保留字、
    被擋的行為改由 t_canary_record_none_is_reserved_id 守——記帳與迴圈工具小修 d3)"""
    import json as _j
    v = mkvault()
    snap = v / "Projects" / "snapshot.patch"
    snap.write_text("這是凍結材料裡可以核對的一整段文字\n", encoding="utf-8")
    rpt = v / "Projects" / "quoted.md"
    rpt.write_text("severity: minor\n## F1\nseverity: minor\n"
                   "引句:「這是凍結材料裡可以核對的一整段文字」\n", encoding="utf-8")
    for optimized in (False, True):
        newline = "\r\n" if optimized else "\n"
        snap.write_bytes(("這是凍結材料裡可以核對的一整段文字" + newline).encode("utf-8"))
        rpt.write_bytes(("severity: minor\n## F1\nseverity: minor\n"
                         "引句:「這是凍結材料裡可以核對的一整段文字」\n").replace("\n", newline).encode("utf-8"))
        for index, (fid, count_args) in enumerate((("F1", []), ("F1,F2", ["--findings", "1"]))):   # none 改成保留字(d3),不再是合法 ID
            r = subprocess.run([sys.executable, *(["-O"] if optimized else []), GRAPHCTL,
                                "--vault", str(v), "canary", "record", "none", "--round", "r1",
                                "--loop", f"code-zq-positive-{_M1U}-{optimized}-{index}",
                                "--auditor", "通才-codex", "--report", str(rpt), "--snapshot", str(snap),
                                "--severity", "minor", *count_args, "--findings-set", fid,
                                "--folded-set", fid, "--refuted-set", "none"], capture_output=True, text=True)
            check(f"載體全錨/{optimized}/{fid}/{count_args} 成功", r.returncode == 0,
                  f"rc={r.returncode} {r.stderr[-200:]}")
            rows = (v.parent / ".canary-log.jsonl").read_text(encoding="utf-8").splitlines()
            last = _j.loads(rows[-1])
            check(f"載體全錨/{optimized}/{fid} 前置：確實解析審查報告", last.get("reported") == 1,
                  str(last)[-200:])
            check(f"載體全錨/{optimized}/{fid} ID 保留原意", last.get("findings_set") == fid.split(",")
                  and last.get("folded_set") == fid.split(","), str(last)[-200:])


def t_canary_carrier_invalid_snapshot_encoding():
    """載體快照解碼錯誤須受控拒收，合法與非載體控制不改寫證據。"""
    import json as _j
    text = "這是可以核對的凍結材料原文而且字數足夠"
    for opt in (False, True):
        v = mkvault()
        root = v.parent
        snap = root / "snapshot.patch"
        report = root / "quoted.md"
        report.write_text("severity: minor\n## F1\nseverity: minor\nblocking: 否\n"
                          + "引句:「" + text + "」\n", encoding="utf-8")
        ledger = root / ".canary-log.jsonl"
        def carrier(label, non_encoding_fault=False, quote_fault=False):
            args = [GRAPHCTL, "--vault", str(v), "canary", "record", "none",
                "--loop", f"code-snapshot-{opt}-{label}", "--round", "r1", "--auditor", "通才-codex",
                "--severity", "minor", "--findings", "1", "--tier", "standard", "--report", str(report),
                "--snapshot", str(snap), "--findings-set", "F1", "--folded-set", "F1", "--refuted-set", "none"]
            prefix = [sys.executable, *(["-O"] if opt else [])]
            if non_encoding_fault:
                shim = ("import runpy, sys\nfrom pathlib import Path\n"
                        "original = Path.read_bytes\n"
                        "def read_bytes(path):\n"
                        f"    if path == Path({str(snap)!r}):\n"
                        "        raise RuntimeError('snapshot-non-encoding-fault')\n"
                        "    return original(path)\n"
                        "Path.read_bytes = read_bytes\n"
                        f"sys.argv = {args!r}\nrunpy.run_path({GRAPHCTL!r}, run_name='__main__')\n")
                return subprocess.run([*prefix, "-c", shim], capture_output=True, text=True)
            if quote_fault:
                shim = ("import runpy, sys\n"
                        f"sys.argv = {args!r}\nnamespace = runpy.run_path({GRAPHCTL!r})\n"
                        f"def quote_rows(*args, **kwargs):\n    raise {quote_fault if isinstance(quote_fault, str) else 'RuntimeError'}('snapshot-quote-parser-fault')\n"
                        "namespace['cmd_canary'].__globals__['_quote_rows'] = quote_rows\n"
                        "sys.exit(namespace['main']())\n")
                return subprocess.run([*prefix, "-c", shim], capture_output=True, text=True)
            return subprocess.run([*prefix, *args], capture_output=True, text=True)
        snap.write_bytes(b"\xff\xfe")
        first = carrier("first-bad")
        check(f"快照編碼 opt={opt}:首筆rc2指出snapshot編碼",
              first.returncode == 2 and "--snapshot" in first.stderr and "UTF" in first.stderr,
              first.stdout + first.stderr)
        check(f"快照編碼 opt={opt}:首筆不建帳且無成功訊息",
              not ledger.exists() and "✓" not in first.stdout, first.stdout + first.stderr)
        snap.write_bytes((text + "\n").encode("utf-8"))
        seed = carrier("valid-seed")
        check(f"快照編碼 opt={opt}:全錨合法種子確實落帳",
              seed.returncode == 0 and ledger.exists(), seed.stdout + seed.stderr)
        if seed.returncode != 0 or not ledger.exists():
            continue
        row = _j.loads(ledger.read_text(encoding="utf-8").splitlines()[-1])
        check(f"快照編碼 opt={opt}:種子確實解析報告且存同份指紋",
              row.get("reported") == 1 and row.get("snapshot_sha256") == _sha256_of(snap), str(row))
        bads = (b"\xff\xfe", (text + "\n").encode("utf-8") + b"\xff",
                (text + "\n").encode("utf-8") + b"\xe4\xb8")
        for i, badbytes in enumerate(bads):
            snap.write_bytes(badbytes)
            before = ledger.read_bytes()
            bad = carrier(f"bad-{i}")
            check(f"快照編碼 opt={opt} case={i}:rc2與欄位診斷",
                  bad.returncode == 2 and "--snapshot" in bad.stderr and "UTF" in bad.stderr,
                  bad.stdout + bad.stderr)
            check(f"快照編碼 opt={opt} case={i}:無traceback或成功訊息",
                  "Traceback" not in bad.stderr and "✓" not in bad.stdout, bad.stdout + bad.stderr)
            check(f"快照編碼 opt={opt} case={i}:成功帳逐位元不變",
                  ledger.read_bytes() == before, bad.stdout + bad.stderr)
        snap.write_bytes((text + "\r\n").encode("utf-8"))
        good = carrier("valid-crlf")
        check(f"快照編碼 opt={opt}:CRLF合法對照成功",
              good.returncode == 0, good.stdout + good.stderr)
        row = _j.loads(ledger.read_text(encoding="utf-8").splitlines()[-1])
        check(f"快照編碼 opt={opt}:CRLF仍記同份原始bytes指紋",
              row.get("reported") == 1 and row.get("snapshot_sha256") == _sha256_of(snap), str(row))
        snap.write_bytes((text + "\n").encode("utf-8"))
        before = ledger.read_bytes()
        fault = carrier("non-encoding-fault", non_encoding_fault=True)
        check(f"快照編碼 opt={opt}:非編碼故障仍為原RuntimeError",
              fault.returncode == 1 and "RuntimeError: snapshot-non-encoding-fault" in fault.stderr,
              fault.stdout + fault.stderr)
        check(f"快照編碼 opt={opt}:非編碼故障不追加成功帳",
              ledger.read_bytes() == before and "✓" not in fault.stdout, fault.stdout + fault.stderr)
        for error in ("RuntimeError", "OSError"):
            fault = carrier(f"quote-parser-{error}", quote_fault=error)
            check(f"快照編碼 opt={opt}:引句解析故障仍為原{error}",
                  fault.returncode == 1 and f"{error}: snapshot-quote-parser-fault" in fault.stderr,
                  fault.stdout + fault.stderr)
            check(f"快照編碼 opt={opt}:引句解析{error}不追加成功帳",
                  ledger.read_bytes() == before and "✓" not in fault.stdout, fault.stdout + fault.stderr)
        clean = root / "clean.md"
        clean.write_text("severity: clean\n本席沒有發現。\n", encoding="utf-8")
        snap.write_bytes(b"\xff\xfe")
        legacy = subprocess.run([sys.executable, *(["-O"] if opt else []), GRAPHCTL,
            "--vault", str(v), "canary", "record", "none", "--loop", f"code-noncarrier-{opt}",
            "--round", "r1", "--auditor", "通才-codex", "--severity", "clean", "--findings", "0",
            "--tier", "standard", "--report", str(clean), "--snapshot", str(snap)],
            capture_output=True, text=True)
        check(f"快照編碼 opt={opt}:非載體原政策仍成功",
              legacy.returncode == 0, legacy.stdout + legacy.stderr)
        row = _j.loads(ledger.read_text(encoding="utf-8").splitlines()[-1])
        check(f"快照編碼 opt={opt}:非載體保存壞編碼原bytes指紋",
              row.get("reported") == 0 and row.get("snapshot_sha256") == _sha256_of(snap), str(row))
        snap.unlink()
        before = ledger.read_bytes()
        missing = carrier("missing-snapshot")
        check(f"快照編碼 opt={opt}:缺檔沿用IO診斷而非編碼",
              missing.returncode == 2 and "--snapshot" in missing.stderr and "UTF" not in missing.stderr,
              missing.stdout + missing.stderr)
        check(f"快照編碼 opt={opt}:缺檔無traceback且帳不變",
              "Traceback" not in missing.stderr and ledger.read_bytes() == before and "✓" not in missing.stdout,
              missing.stdout + missing.stderr)

def t_canary_carrier_snapshot_io_recovery_rejected():
    """驗句讀取失敗不能由稍後可讀的 raw hash 代替，成功帳保持不變。"""
    for optimized in (False, True):
        v = mkvault()
        root = v.parent
        text = "這是凍結材料裡可以核對的一整段原始文字"
        snap = root / "snapshot.patch"
        report = root / "report.md"
        report.write_text("severity: minor\n## F1\nseverity: minor\n引句:「" + text + "」\n", encoding="utf-8")
        ledger = root / ".canary-log.jsonl"
        def call(label, transient=True):
            args = [GRAPHCTL, "--vault", str(v), "canary", "record", "none",
                    "--loop", f"code-snapshot-io-{optimized}-{label}", "--round", "r1",
                    "--auditor", "通才-codex", "--severity", "minor", "--findings", "1",
                    "--tier", "standard", "--report", str(report), "--snapshot", str(snap),
                    "--findings-set", "F1", "--folded-set", "F1", "--refuted-set", "none"]
            prefix = [sys.executable, *(["-O"] if optimized else [])]
            if not transient:
                return subprocess.run([*prefix, *args], capture_output=True, text=True)
            shim = ("import runpy, sys\nfrom pathlib import Path\noriginal = Path.read_bytes\nseen = []\n"
                    "def read_bytes(path):\n"
                    f"    if path == Path({str(snap)!r}) and not seen:\n"
                    "        seen.append(1)\n        raise OSError('transient-snapshot-read')\n"
                    "    return original(path)\nPath.read_bytes = read_bytes\n"
                    f"sys.argv = {args!r}\nrunpy.run_path({GRAPHCTL!r}, run_name='__main__')\n")
            return subprocess.run([*prefix, "-c", shim], capture_output=True, text=True)
        snap.write_bytes((text + "\n").encode("utf-8"))
        first = call("first")
        check(f"快照IO/{optimized}:首次暫時失敗當場拒收並定位IO",
              first.returncode == 2 and "--snapshot" in first.stderr
              and "transient-snapshot-read" in first.stderr and "UTF" not in first.stderr,
              first.stdout + first.stderr)
        check(f"快照IO/{optimized}:首次不建成功帳",
              not ledger.exists() and "✓" not in first.stdout, first.stdout + first.stderr)
        seed = call("valid-seed", transient=False)
        check(f"快照IO/{optimized}:正常讀取合法材料確實落帳",
              seed.returncode == 0 and ledger.exists(), seed.stdout + seed.stderr)
        if seed.returncode != 0 or not ledger.exists():
            continue
        for label, data in (("valid", (text + "\n").encode("utf-8")),
                            ("invalid-encoding", b"\xff\xfe"),
                            ("unmatched", "這份材料沒有報告所引用的那一段原文。\n".encode("utf-8"))):
            snap.write_bytes(data)
            before = ledger.read_bytes()
            result = call(label)
            check(f"快照IO/{optimized}/{label}:暫時失敗當場rc2不誤診",
                  result.returncode == 2 and "--snapshot" in result.stderr
                  and "transient-snapshot-read" in result.stderr and "UTF" not in result.stderr,
                  result.stdout + result.stderr)
            check(f"快照IO/{optimized}/{label}:無traceback或成功訊息",
                  "Traceback" not in result.stderr and "✓" not in result.stdout,
                  result.stdout + result.stderr)
            check(f"快照IO/{optimized}/{label}:成功帳逐位元不變",
                  ledger.read_bytes() == before, result.stdout + result.stderr)


def t_canary_carrier_invalid_report_encoding():
    """載體報告不能以替換字元掩蓋非法 UTF-8，寫側與讀側要驗同一份資料。"""
    import json as _j
    for optimized in (False, True):
        v = mkvault()
        snap = v / "Projects" / "snapshot.patch"
        snap.write_text("這是凍結材料裡可以核對的一整段文字\n", encoding="utf-8")
        report = v / "Projects" / "report.md"
        good = ("severity: minor\n## F1\nseverity: minor\n"
                "引句:「這是凍結材料裡可以核對的一整段文字」\n").encode("utf-8")
        report.write_bytes(good + b"\xff\n")
        prefix = [sys.executable, *(["-O"] if optimized else []), GRAPHCTL,
                  "--vault", str(v), "canary", "record", "none", "--auditor", "通才-codex",
                  "--report", str(report), "--snapshot", str(snap), "--round", "r1",
                  "--severity", "minor", "--findings", "1"]
        # 非載體沿既有替換讀取：不是這次載體一致性守衛的範圍。
        seed = subprocess.run([*prefix, "--loop", f"code-zq-encoding-seed-{_M1U}"],
                              capture_output=True, text=True)
        check(f"報告編碼/{optimized} 前置：非載體既有行為", seed.returncode == 0, seed.stderr[-200:])
        ledger = v.parent / ".canary-log.jsonl"
        before = ledger.read_bytes()
        last = _j.loads(before.decode("utf-8").splitlines()[-1])
        check(f"報告編碼/{optimized} 前置：報告確經解析", last.get("reported") == 1, str(last)[-200:])
        result = subprocess.run([*prefix, "--loop", f"code-zq-encoding-{_M1U}",
                                 "--findings-set", "F1", "--folded-set", "F1", "--refuted-set", "none"],
                                capture_output=True, text=True)
        check(f"報告編碼/{optimized} rc2、定位報告與編碼", result.returncode == 2
              and "--report" in result.stderr and "utf-8" in result.stderr.lower(), result.stderr[-200:])
        check(f"報告編碼/{optimized} 沒有假成功或 traceback", "✓" not in result.stdout
              and "Traceback" not in result.stderr, result.stdout[-150:] + result.stderr[-150:])
        check(f"報告編碼/{optimized} canary 帳逐位元不變", ledger.read_bytes() == before, "")


def t_canary_carrier_evidence_changes_before_hash():
    """驗引句與落帳指紋不得混用不同版本；可控替換確實發生在 hash 讀取前。"""
    import ast as _ast
    import contextlib as _ctx
    import io as _io
    lm = _load_lumos_inproc()
    tree = _ast.parse(Path(GRAPHCTL).read_text(encoding="utf-8"))
    function = next(n for n in tree.body if isinstance(n, _ast.FunctionDef) and n.name == "cmd_canary")
    for optimized in (0, 1):
        for target in ("report", "snapshot"):
            v = mkvault()
            snap = v / "Projects" / "snapshot.patch"
            report = v / "Projects" / "report.md"
            snap.write_text("這是凍結材料裡可以核對的一整段文字\n", encoding="utf-8")
            report.write_text("severity: minor\n## F1\nseverity: minor\n"
                              "引句:「這是凍結材料裡可以核對的一整段文字」\n", encoding="utf-8")
            kwargs = dict(round_id="r1", auditor="通才-codex", severity="minor", findings=1,
                          report=str(report), snapshot=str(snap))
            with _ctx.redirect_stdout(_io.StringIO()), _ctx.redirect_stderr(_io.StringIO()):
                seed_rc = lm.cmd_canary(lm.Env(v), "none", loop="code-zq-race-seed", **kwargs)
            check(f"換檔/{optimized}/{target} 前置：合法材料可記帳", seed_rc == 0, str(seed_rc))
            ledger = v.parent / ".canary-log.jsonl"
            before = ledger.read_bytes()
            changing = report if target == "report" else snap
            changed = []
            original_hash = lm._sha256_file
            def mutate_then_hash(path, changing=changing, target=target, changed=changed,
                                 original_hash=original_hash):
                if Path(path) == changing and not changed:
                    content = ("severity: minor\n## F1\nseverity: minor\n零引句新報告。\n"
                               if target == "report" else "另外一個程序已換掉快照內容。\n")
                    changing.write_text(content, encoding="utf-8")
                    changed.append(str(changing))
                return original_hash(path)
            namespace = dict(lm.__dict__)
            namespace["_sha256_file"] = mutate_then_hash
            exec(compile(_ast.Module(body=[function], type_ignores=[]), GRAPHCTL, "exec",
                         optimize=optimized), namespace)
            out, err = _io.StringIO(), _io.StringIO()
            with _ctx.redirect_stdout(out), _ctx.redirect_stderr(err):
                rc = namespace["cmd_canary"](lm.Env(v), "none", loop="code-zq-race",
                                             findings_set="F1", folded_set="F1", refuted_set="none", **kwargs)
            check(f"換檔/{optimized}/{target} 前置：確在 hash 讀取前替換", changed == [str(changing)], str(changed))
            check(f"換檔/{optimized}/{target} rc2 且定位材料變動", rc == 2 and "變動" in err.getvalue()
                  and f"--{target}" in err.getvalue(), f"rc={rc} {err.getvalue()[-200:]}")
            check(f"換檔/{optimized}/{target} 不印成功、不 traceback", "✓" not in out.getvalue()
                  and "Traceback" not in err.getvalue(), out.getvalue()[-150:] + err.getvalue()[-150:])
            check(f"換檔/{optimized}/{target} canary 帳逐位元不變", ledger.read_bytes() == before, "")


def t_canary_record_disposal_fields_optional():
    """[T1 相容雙讀](spec:Projects/design-loop重設計 六;plan:同名_實作計畫 T1)

    record 新增六個★選配★欄(--report/--snapshot/--findings-set/--folded-set/
    --accepted-set/--accept-reason)。鐵則:★全部不給=行為與今日完全相同★——
    這是「相容雙讀先行」的第①包,任何中間版本不得打壞現行 design/code-loop 呼叫。

    寫側驗證(給了才驗,違反 rc2):
      folded∩accepted=∅ ∧ folded∪accepted==findings_set(集合核對,非總數——
      r1 Codex:只核總數可被重複計數/虛構項配平);accepted 逐 id 附非空理由;
      severity==blocker ⇒ accepted 必空(d1);report/snapshot 檔案存在且非空。

    還原翻紅釘:把「聯集==findings_set」檢查還原掉 → 「缺 id 未處置必 rc2」翻紅。"""
    import json as _j
    v = mkvault()
    lid = f"dsp-{_M1U}"
    rpt = v / "Projects" / "rpt.md"
    # 引句要夠長才過得了引句下限(短引句在閘那邊本來就算錨不到;2026-09-06 載體全錨檢查
    # 往前挪到記帳端之後,這份假資料的三字元引句會被擋,改成像樣的長度)
    rpt.write_text("severity: minor\nseverity: minor\nx\nseverity: minor\ny\n引句：「這是被審文件裡的一整句話 拿來當錨點」\n", encoding="utf-8")
    snap = v / "Projects" / "snap.md"
    snap.write_text("凍結快照 這是被審文件裡的一整句話 拿來當錨點 後面還有別的\n", encoding="utf-8")

    # ★相容鐵則★:零新參的舊呼叫 rc0,且記錄裡無任何新鍵
    # 不帶輪次的舊呼叫記在另一個編號:同一個編號之後要記帶輪次的處置帳,混用會被寫側擋(記帳與迴圈工具小修_計劃 d1)
    run(v, "canary", "record", "caught", "--report", str(rpt), "--loop", lid + "-legacy", "--severity", "minor",
        "--findings", "2", "--auditor", "s1", expect_rc=0)
    log = (v.parent / ".canary-log.jsonl").read_text(encoding="utf-8").strip().splitlines()
    last = _j.loads(log[-1])
    check("★T1 六欄不給不寫★(2026-08-26 起 report 為審查席必附,不在此列)",
          not any(k in last for k in ("snapshot_path", "findings_set",
                                      "folded_set", "accepted_set", "accept_reasons")), str(last)[:200])

    # 完整合法寫入:全欄落帳且 sha256 可重算
    r1 = run(v, "canary", "record", "caught", "--loop", lid, "--round", "r1", "--severity", "major",
             "--auditor", "s1", "--report", str(rpt), "--snapshot", str(snap),
             "--findings-set", "a,b,c", "--refuted-set", "none", "--folded-set", "a,b", "--accepted-set", "c",
             "--accept-reason", "c=文件精度級,成本不值", expect_rc=0)
    last = _j.loads((v.parent / ".canary-log.jsonl").read_text(encoding="utf-8").strip().splitlines()[-1])
    check("★前置★ 現場成立:六欄全落帳", last.get("findings_set") == ["a", "b", "c"]
          and last.get("folded_set") == ["a", "b"] and last.get("accepted_set") == ["c"]
          and last.get("accept_reasons", {}).get("c") and last.get("report_sha256")
          and last.get("snapshot_sha256"), str(last)[:300])
    check("sha256 可重算(留痕的最低資格)", last["report_sha256"] == _sha256_of(rpt), "")

    # 機械核對逐條 rc2
    bad = [
        # ★b 的理由給齊,讓「缺 b 未處置」成為唯一能 rc2 的路——否則聯集檢查被拔掉時
        # 理由檢查會代打,翻紅釘假紅(2026-08-04 第一版就中了這型:斷言測的不是它宣稱的那條)
        (["--findings-set", "a,b,c", "--refuted-set", "none", "--folded-set", "a", "--accepted-set", "c",
          "--accept-reason", "c=有理由"],
         "★缺 b 未處置(聯集≠全集)必 rc2★"),
        (["--findings-set", "a,b", "--refuted-set", "none", "--folded-set", "a,b", "--accepted-set", "b"],
         "folded∩accepted 非空必 rc2"),
        (["--findings-set", "a", "--refuted-set", "none", "--folded-set", "a", "--accepted-set", "",
          "--accept-reason", "x=y"], "理由鍵集合≠accepted_set 必 rc2"),
        (["--findings-set", "a,a", "--refuted-set", "none", "--folded-set", "a,a"], "findings_set 重複 id 必 rc2"),
    ]
    for extra, name in bad:
        rr = run(v, "canary", "record", "caught", "--report", _sevrep(v.parent), "--loop", lid, "--round", "r1", "--severity", "minor",
                 "--auditor", "s1", *extra)
        check(name, rr.returncode == 2, f"rc={rr.returncode} {rr.stderr[:120]}")
    # accepted 有 id 但沒給理由
    rr = run(v, "canary", "record", "caught", "--report", _sevrep(v.parent), "--loop", lid, "--round", "r1", "--severity", "minor",
             "--auditor", "s1", "--findings-set", "a,b", "--refuted-set", "none", "--folded-set", "a", "--accepted-set", "b")
    check("accepted 無理由必 rc2(空殼放行擋在寫側)", rr.returncode == 2, rr.stderr[:120])
    # d1:blocker 不得 accepted
    rr = run(v, "canary", "record", "caught", "--report", _sevrep(v.parent), "--loop", lid, "--round", "r1", "--severity", "blocker",
             "--auditor", "s1", "--findings-set", "a", "--refuted-set", "none", "--folded-set", "", "--accepted-set", "a",
             "--accept-reason", "a=想放行")
    check("★d1:blocker 輪 accepted 非空必 rc2★", rr.returncode == 2, rr.stderr[:120])
    # 留痕檔不存在
    rr = run(v, "canary", "record", "caught", "--loop", lid, "--severity", "minor",
             "--auditor", "s1", "--report", str(v / "nope.md"))
    check("--report 指向不存在檔必 rc2", rr.returncode == 2, rr.stderr[:120])
    # blocker+全折(accepted 空)合法——d1 只擋 accepted,不擋折
    # (T6 生效後:本 loop 已定錨,須帶留痕——正確行為,非誤傷)
    run(v, "canary", "record", "caught", "--loop", lid, "--round", "r1", "--severity", "blocker",
        "--auditor", "s1", "--findings-set", "a", "--refuted-set", "none", "--folded-set", "a",
        "--report", str(rpt), "--snapshot", str(snap), expect_rc=0)


def t_loop_next_legacy_emits_a_command_that_actually_runs():
    """★工具吐給你的指令必須跑得動——不然它會教出錯誤的習慣★(2026-08-04)

    `loop next` 的 `record_cmd` 是「複製貼上用」的模板。但它原本無條件吐
    `--tier {eff_tier}`,而 `legacy` ★不在 `--tier` 的 choices 裡★(只有
    light/standard/high)——所以 legacy loop 拿到的是一條 argparse 當場擋掉的指令。

    ★為什麼這比「一條壞指令」嚴重★:碰到 rc2 之後最自然的修復是「把 --tier 拿掉
    再跑」。拿掉就記不上定錨 → 下一輪 next 又推成 legacy → 又吐一條跑不動的指令。
    ★這個 bug 自己維持自己★。2026-08 三個走循序的 loop 全數 `tier=None`,即此循環
    的產物;其中 code-slim-python 吃到 legacy 的 cap 6(standard 是 3)才被逼停。

    ★驗行為(不是驗字串)★:把 next 吐的 record_cmd 佔位符填掉、★真的跑一次★,
    必須 rc0。字串斷言只證「長得對」,真跑才證「用得了」。
    同時驗 light/standard 仍照舊帶 --tier(修法不得誤傷可宣告的三檔)。"""
    import json as _j
    v = mkvault()
    spec = v / "Projects" / "lgspec.md"
    spec.write_text("legacy tier spec\n", encoding="utf-8")
    h = _sha256_of(spec)
    lid = f"lg-{_M1U}"

    # 造一筆 legacy 格式舊帳(不帶 --round、不帶 --tier)→ next 會推導成 legacy
    run(v, "canary", "record", "caught", "--report", _sevrep(v.parent), "--loop", lid, "--severity", "clean",
        "--findings", "0", "--auditor", "s1", expect_rc=0)
    r = run(v, "loop", "next", lid, "--json", "--spec", str(spec), "--repo", str(v.parent))
    d = _j.loads(r.stdout)
    check("★前置★ 現場成立:確實走到 legacy 推導路徑且吐得出模板(不是別的 tier / 別的 phase 混過去)",
          d["tier"] == "legacy" and d["phase"] == "plant-canary", r.stdout[:300])

    cmd = d["record_cmd"]
    check("★legacy 不得出現在 record_cmd 的 --tier★(它不是可宣告值)",
          "--tier legacy" not in cmd, cmd)

    # ★真跑★:填掉佔位符,原樣執行 next 給的指令
    filled = (cmd.replace("caught|missed", "caught").replace("<席>", "s2")
                 .replace("<s>", "clean").replace("<M>", "0")
                 .replace("<席報告.md>", _sevrep(v.parent))
                 .replace("<計劃節點.md>", str(spec)).replace("<sha256>", h)
                 .replace("<這一席審的那份凍結材料(拆包審時填該席那一包)>", str(spec)).replace("<這一席那份的行數(拆包審時填該席那一包)>", "10"))
    argv = filled.split()
    check("★前置★ 現場成立:填完沒有殘留佔位符(不然是在跑別的東西)",
          "<" not in filled and argv[0] == "lumos", filled)
    rr = run(v, *argv[1:])
    check("★next 吐的指令必須真的跑得動★(rc0)", rr.returncode == 0,
          f"rc={rr.returncode} cmd={filled}\n{rr.stderr[:300]}")

    check("★要講清楚這個 loop 補標不了、得開新 id★(不然人只會困惑地把旗標拿掉)",
          "開新的審查編號" in d.get("tier_hint", "") and "最多 6 輪" in d.get("tier_hint", ""),
          d.get("tier_hint", "")[:200])

    # 反誤傷:可宣告的三檔仍須照舊帶 --tier
    ds = _j.loads(run(v, "loop", "next", f"lgs-{_M1U}", "--tier", "standard", "--orchestrator", "claude", "--json").stdout)
    check("★standard 仍要帶 --tier★(修法不得誤傷可宣告檔)",
          "--tier standard" in ds["record_cmd"] and "tier_hint" not in ds, ds["record_cmd"])
    dli = _j.loads(run(v, "loop", "next", f"lgl-{_M1U}", "--tier", "light", "--orchestrator", "claude", "--json").stdout)
    check("★light 仍要帶 --tier★", "--tier light" in dli["record_cmd"], dli["record_cmd"])


def t_need_src_guards_cannot_silently_disable_coverage():
    """★守衛的失敗模式是「放行」,所以它自己壞掉時必須大聲★(2026-08-02)

    `_need_src(...)` 讓「來源 repo 專用」的測試在消費端專案乾淨 skip 而非假紅
    （實測 Landmark:vendored 套件更新後 91 紅,全是來源專用產物缺席；本機制後
    降為 0 紅 / 61 skip）。但它有一個致命的失敗模式：★如果來源 repo 自己少了
    某個產物，這些測試會在來源端也靜默 skip，覆蓋率無聲蒸發★——而 skip 不會
    讓任何閘翻紅。

    這正是昨天那條教訓的同型：**失敗模式是放行的守衛，壞掉時不會有人知道**。

    ★驗行為★：直接掃本檔案裡所有 `_need_src("...")` 的實際呼叫參數，逐一斷言
    那個路徑在來源 repo 真的存在。★自我維護★——之後任何人新增一處 `_need_src`，
    這條測試自動涵蓋它，不需要維護第二份清單。

    ★此測試自己也必須在來源 repo 跑得到★（不加 `_need_src` 守門，否則它會在
    消費端 skip 掉，而那正是它該沉默的地方——消費端本來就缺那些產物）。"""
    import re as _re9
    repo = Path(GRAPHCTL).resolve().parent.parent
    src = _suite_text()
    # ★只認「獨立成行的呼叫」★——不然 docstring 裡提到的 `_need_src(...)` 也會被掃進來
    # (第一版就踩到,掃出一個叫 '...' 的假路徑)。
    rels = sorted(set(_re9.findall(r'^\s*_need_src\(\s*"([^"]+)"', src, _re9.M)))
    check("★前置★ 掃得到 _need_src 的呼叫參數(掃不到=這條測試自己失效了)",
          len(rels) >= 5, f"只掃到 {rels}")
    if not (repo / "skills" / "lumos-project-notes").is_dir():
        # 消費端:那些產物本來就沒有,此測試無意義(且下面的斷言必假)
        raise _SrcOnly("需要來源 repo(本測試只在來源端有意義)")
    missing = [r for r in rels if not (repo / r).exists()]
    check("★來源 repo 必須擁有每一個被守門的產物★"
          "(缺了 → 對應測試會在來源端也靜默 skip、覆蓋無聲蒸發)",
          not missing, f"缺: {missing}")
