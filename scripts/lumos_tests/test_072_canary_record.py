# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_072_canary_record:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 測試名收自由字串 代碼審 r1 的修正(governance/review-reports/code-測試名收自由字串/)──

def _fs_bt_repo(profile, files, run_cmd):
    import json as _j
    root = Path(tempfile.mkdtemp(prefix="gctl-fsbt-"))
    _fs_write(root, ".lumos/config.json", _j.dumps({"test_profile": profile, "test": {"run_cmd": run_cmd}}))
    for rel, text in files.items():
        _fs_write(root, rel, text)
    return root


def t_name_collision_sees_skipped_titles():
    """[S49] 撞名要看「名稱篩選選得到的全部標題」,不只看可綁定的:it.skip、帶 ${ 的樣板、含逗號或方括號、
    沒還原的跳脫、.each 的標題,掃描不收、但 -t 照樣選得到。情境:綁的『login』被跳過、另一支含 login 的通過,
    測試工具印「1 skipped, 1 passed」——舊做法判綠。應抓到的錯:撞名集合改回 discover_test_methods → ①紅。"""
    m = _load_lumos_inproc()
    fake = "echo 'Tests:       1 skipped, 1 passed, 2 total' {method}"
    cases = {"樣板": "it(`login ${role}`, () => {})", "逗號": "it('login, admin', () => {})",
             "方括號": "it('wait [3s] login', () => {})", "跳脫": "it('login\\tab', () => {})",
             ".each": "it.each([1])('login %s', () => {})"}
    for label, other in cases.items():
        root = _fs_bt_repo("node-jest", {"src/a.test.ts": "it.skip('login', () => {})\n" + other + "\n"}, fake)
        res, err = m._run_bound_tests(root, [("S1", "node-jest", "login", "real")])
        check(f"①[{label}] 被掃描丟掉的標題也算撞名 → 證不出、不判綠", res and res[0][3] == "unproven" and "撞名" in res[0][4],
              repr(res) + str(err))
    root = _fs_bt_repo("node-jest", {"src/a.test.ts": "it('login', () => {})\nit('結帳', () => {})\n"},
                       "echo 'Tests:       1 passed, 2 total' {method}")
    res, _ = m._run_bound_tests(root, [("S1", "node-jest", "login", "real")])
    check("②沒撞名照常跑、證據對得上 → 綠", res and res[0][3] == "green", repr(res))


def t_playwright_name_filter_anchored():
    """[S50][S51] Playwright 的 -g 比對「專案名 檔名 describe 標題」整串(2026-10-15 實測 1.64.1:-g login 連 login.spec.ts
    整檔都選中)→ 名稱錨在結尾:\\s<跳脫後>(?:\\s@\\S+)*$(代碼審 r2 起容許後面接 tag);撞名只數「結尾是這個名字」的測試標題(describe、檔名不算)。
    應抓到的錯:不加錨 → ①紅;撞名改回子字串 → ③紅。"""
    m = _load_lumos_inproc()
    check("①-g 展開成錨定式", m._run_cmd_expand("npx playwright test -g {method}", "a (b) login", name_filter="regex_tail")
          == "npx playwright test -g '\\sa \\(b\\) login(?:\\s@\\S+)*$'",
          m._run_cmd_expand("npx playwright test -g {method}", "a (b) login", name_filter="regex_tail"))
    check("②playwright profile 用 regex_tail", m.TEST_PROFILES["playwright"]["name_filter"] == "regex_tail", "")
    titles = [("test", "login"), ("test", "logout works"), ("test", "relogin"), ("group", "login"), ("test", "a (b) LOGIN")]
    check("③只數結尾是這個名字、前面隔空白的測試標題(不分大小寫)",
          m._name_filter_collisions("login", titles, "regex_tail") == ["a (b) LOGIN"],
          repr(m._name_filter_collisions("login", titles, "regex_tail")))
    root = _fs_bt_repo("playwright", {"e2e/login.spec.ts": ("test.skip('login', async () => {})\n"
                                                           "test('a (b) login', async () => {})\n"
                                                           "test('logout works', async () => {})\n")},
                       "echo '  1 skipped' && echo '  1 passed (1s)' {method}")
    res, _ = m._run_bound_tests(root, [("S1", "playwright", "login", "real")])
    check("④跑之前判撞名 → 證不出", res and res[0][3] == "unproven" and "a (b) login" in res[0][4], repr(res))


def t_archive_protects_free_string_guard_name_cli():
    """[S21] 歸檔實跑:存活合約綁中文句子名,提到它的老驗證紀錄不歸檔(只測 helper 守不住歸檔那一行)。
    應抓到的錯:cmd_archive 的 guard_re 換回 ASCII \\b → ①紅。"""
    import json as _j, shutil
    root = Path(tempfile.mkdtemp(prefix="gctl-fsarc-"))
    vault = root / "docs" / "kg"
    for sub in ("Systems", "Verification", "MOC"):
        (vault / sub).mkdir(parents=True)
    (vault / "MOC" / "idx.md").write_bytes("---\ntype: moc\n---\n# idx\n".encode("utf-8"))
    _fs_write(root, ".lumos/config.json", _j.dumps({"test_profile": "node-jest"}))
    _fs_write(root, "src/a.test.ts", "it('下單後 按鈕會停用', () => {})\n")
    (vault / "Systems" / "S.md").write_bytes(
        "---\ntype: system\nstatus: done\nsummary: |-\n  KEY:★INVARIANT★ 防連點 [test:下單後 按鈕會停用]\n---\n# S\n".encode("utf-8"))
    (vault / "Verification" / "2020-01-01_g.md").write_bytes(
        "---\ntype: verification\nstatus: pass\ncreated: 2020-01-01\n---\n# g\n跑了下單後 按鈕會停用,綠。\n".encode("utf-8"))
    (vault / "Verification" / "2020-01-01_other.md").write_bytes(
        "---\ntype: verification\nstatus: pass\ncreated: 2020-01-01\n---\n# o\n無關的驗證。\n".encode("utf-8"))
    try:
        r = run(vault, "archive", "--days", "30", "--apply", expect_rc=0)
        check("①提到存活中文合約名的驗證紀錄保留", (vault / "Verification/2020-01-01_g.md").exists(), r.stdout)
        check("②無關的照常歸檔(前置:歸檔真的有跑)", not (vault / "Verification/2020-01-01_other.md").exists(), r.stdout)
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_ran_evidence_vitest_playwright():
    """[S52] 跑過的證據:vitest、playwright 兩筆樣式照 2026-10-15 實測的輸出判;對不到測試的輸出判沒跑過;
    vitest 那條在 256KB 單行、沒有 passed 的輸出上也在 1 秒內。應抓到的錯:樣式改成永遠對不到或永遠對到 → ①②紅。"""
    import time as _t
    m = _load_lumos_inproc()
    def ok(prof, out):
        return m._ran_evidence_check(prof, out)[0]
    check("①vitest:對到一支的實測輸出 → 跑過;對不到的實測輸出 → 沒跑過",
          ok("node-vitest", " Test Files  1 passed (1)\n      Tests  1 passed | 1 skipped (2)\n") is True
          and ok("node-vitest", " Test Files  1 skipped (1)\n      Tests  2 skipped (2)\n") is False, "")
    check("②playwright:對到一支的實測輸出 → 跑過;No tests found → 沒跑過",
          ok("playwright", "  ok 1 pw/c.spec.ts:3:3 > Grp > Login Case (1ms)\n\n  1 passed (263ms)\n") is True
          and ok("playwright", "Error: No tests found\n") is False, "")
    root = _fs_bt_repo("node-vitest", {"src/a.test.ts": "it('結帳', () => {})\n"},
                       "echo '      Tests  2 skipped (2)' {method}")
    res, _ = m._run_bound_tests(root, [("S1", "node-vitest", "結帳", "real")])
    check("③閘實跑:vitest 對不到測試(回 0)→ 證不出", res and res[0][3] == "unproven", repr(res))
    line = "Tests 1 " * 32768
    t0 = _t.monotonic()
    ok("node-vitest", line)
    check("④vitest 樣式在 256KB 單行上 < 1 秒", _t.monotonic() - t0 < 1.0, f"{_t.monotonic() - t0:.2f}s")


def t_test_ref_split_edges():
    """[S53] 切法邊角:「`a` and `b`」不拆殼;多平台拉丁字母加全形冒號(wbe：x)前面不是平台 → 整串歸預設、不報錯;
    處置帳 test:wbe：x 同規則,test:wbe:x(半形、長得像平台)→ 不在 platforms。
    應抓到的錯:拿掉「恰好兩個反引號」→ ①紅;拿掉「半形冒號才擋」→ ②③紅。"""
    m = _load_lumos_inproc()
    P = {"web": {}}
    check("①「`a` and `b`」不拆殼", m._unwrap_backticks("`a` and `b`") == "`a` and `b`", m._unwrap_backticks("`a` and `b`"))
    try:
        got = m.resolve_test_refs("[test:wbe：x]", P, "web")
    except ValueError as e:
        got = str(e)
    check("②wbe：x(全形冒號)→ 整串歸預設平台", got == [("web", "wbe：x")], repr(got))
    check("③處置帳 test:wbe：x → 整串", m._dispositions_split_test("test:wbe：x", P, "web") == ("web", "wbe：x"), "")
    p, why = m._dispositions_split_test("test:wbe:x", P, "web")
    check("④處置帳 test:wbe:x → 不在 platforms", p is None and "不在 platforms" in why, why)


def t_clause_hang_list_capped():
    """[S54] 懸空逐條列出最多 15 行,其餘講總數。應抓到的錯:上限拿掉 → ①紅。"""
    m = _load_lumos_inproc()
    text = "".join(f"- [S{i}] 當甲{i}時,乙應丙。[test:不存在{i}]\n" for i in range(1, 18))
    rows = _fs_clause_rows(text, set())
    _st, lines = m._clause_check(text, rows, grammar=False, tag="spec-gate")
    listed = [x for x in lines if x.startswith("    S")]
    check("①列 15 行、另一行講還有 2 條", len(listed) == 15 and any("另有 2 條懸空" in x for x in lines), "\n".join(lines))


def t_comment_strip_keeps_strings_all_c_style():
    """[S55] 剝註解認得字串,c-style 的每種語言都一樣(Kotlin、Swift、C#):字串裡的 /* 不吞掉後面的測試。
    java 的 c-style+strings(刻意清空字串)不變。應抓到的錯:c-style 改回兩段式 → ①②紅。"""
    k = _fs_discover("kotlin-junit", {"src/test/kotlin/A.kt": (
        "class A {\n  val u = \"GET /api/*\"\n  @Test fun keptTest() {}\n  val v = \"*/x\"\n}\n")})
    check("①Kotlin 字串裡的 /* 不吞掉後面的測試", "keptTest" in k, repr(k))
    s = _fs_discover("swift-xctest", {"AppTests/A.swift": (
        "class A: XCTestCase {\n  let u = \"a/*b\"\n  func testKept() {}\n  let v = \"*/\"\n}\n")})
    check("②Swift 同上", "testKept" in s, repr(s))
    m = _load_lumos_inproc()
    # csharp+strings:C# 那列走 C# 語法剝字串(Projects/CSharp測試屬性共用清單_計劃 範圍 2);只退剝法時這裡一起拿掉
    check("③剝法只剩 c-style、c-style+strings、csharp+strings、none", {p.get("comment_strip", "c-style") for p in m.TEST_PROFILES.values()}
          <= {"c-style", "c-style+strings", "csharp+strings", "none"}, "")


# ── C# 測試屬性共用清單(Projects/CSharp測試屬性共用清單_計劃)──
# 判準來源:計劃〈預期值表〉逐列的輸入與預期(簽核過的例子);屬性名清單照 NUnit 與 MSTest 官方文件(計劃〈依據來源〉)。
# expected 一律寫死字面,不呼叫被測的正則或建構函式產生。

_CS3_OFFICIAL = ("Fact", "Theory", "SkippableFact", "Test", "TestCase", "TestCaseSource", "TestMethod", "DataTestMethod")


def _cs3_repo(files, cfg=None):
    """暫存 repo:寫進 files(位元組原樣,CRLF 不被改)與設定 → 根目錄。呼叫端用完要 _cs3_rm。
    不擴充鄰居 _fs_discover 的理由:這組要讀 .lumos/config.json 的設定覆蓋(走 load_test_profile)、照位元組寫檔、用完刪暫存,
    _fs_discover 三樣都沒有(它直接拿 TEST_PROFILES 原表、不刪暫存),改它會動到既有呼叫端;前綴 _cs3_ 避開選擇點測試已用的 _cs_。"""
    import json as _j
    root = Path(tempfile.mkdtemp(prefix="gctl-cs3-"))
    for rel, text in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(text.encode("utf-8"))
    if cfg is not None:
        _fs_write(root, ".lumos/config.json", _j.dumps(cfg))
    return root


def _cs3_rm(root):
    import shutil as _sh
    _sh.rmtree(root, ignore_errors=True)


def _cs3_discover(files, cfg=None):
    """走 load_test_profile(含設定覆蓋)+ discover_test_methods 的名字集合;收尾刪暫存。"""
    m = _load_lumos_inproc()
    root = _cs3_repo(files, cfg)
    try:
        return m.discover_test_methods(root, m.load_test_profile(root))
    finally:
        _cs3_rm(root)


def _cs3_classify(files, names, cfg=None):
    """綁定狀態(real/fake/dangling),走 _platform_test_index + _classify_one(doctor Check T 與 guard list 的判法)。"""
    m = _load_lumos_inproc()
    root = _cs3_repo(files, cfg)
    try:
        _pd, sp, df, mf, hf, _lo = m._platform_test_index(root)
        return {n: m._classify_one(f"x [test:{n}]", sp, df, mf, hf) for n in names}
    finally:
        _cs3_rm(root)


def _cs3_spec_gate_push(files, tests):
    """規格閘留痕推送閘(_spec_gate_push_one,done=True 已完成計劃)對一份留痕跑一次 → (擋下原因或 None, 放行那行)。
    留痕過期判定、逃逸記帳換成不做事的替身(這裡只驗「測試找不找得到 → 真跑或只記一句」那段);測試指令是 false(一跑就紅)。"""
    m = _load_lumos_inproc()
    root = _cs3_repo(files, {"test_profile": "csharp-xunit", "test": {"run_cmd": "false {method}"}})
    saved = {k: getattr(m, k) for k in ("_spec_gate_push_stale", "_auto_escape", "_escape_auto_failed", "_git_head")}
    m._spec_gate_push_stale = lambda *a, **k: (None, {"door": "low"}, None)
    m._auto_escape = lambda *a, **k: None
    m._escape_auto_failed = lambda *a, **k: None
    m._git_head = lambda *a, **k: "0" * 40
    try:
        pdata, split, default, mf, _hf, loose = m._platform_test_index(root)
        return m._spec_gate_push_one(None, root, "Projects/甲_計劃.md", None, {"tests": list(tests)},
                                     (split, default, mf, pdata["platforms"], "", loose), done=True)
    finally:
        for k, v in saved.items():
            setattr(m, k, v)
        _cs3_rm(root)


def _cs3_names(rx, text):
    m = _load_lumos_inproc()
    return [m._test_name_of_match(mo) for mo in rx.finditer(text)]


def t_bound_tests_cs_test_method_re_frameworks():
    """[S1] 存在性檢查認 NUnit [Test]/[TestCase]/[TestCaseSource]、MSTest [TestMethod]/[DataTestMethod]、名字以 Fact/Theory 結尾的,
    含 Attribute 尾、命名空間與 global:: 前綴、引數一層方括號、逗號合併、屬性之間夾整行預處理指令(含 CRLF)、泛型方法、修飾順序任意;
    鏈 128 個屬性、本體 1000 字元、指令行 400 字元(下限);殘留索引收進所在的檔;規格閘留痕推送閘改判存在、進真跑。
    判準:計劃〈預期值表〉S1 各列(寫死字面)。應抓到的錯:TEST_METHOD_RE 只認 xunit 三個 → ①②③⑤⑥⑦⑧⑨⑩⑪紅;
    鏈上限低於 128 → ⑩紅;本體上限低於 1000 → ⑪紅;不認指令行 → ⑥⑫⑮紅;comment_strip 拿掉 csharp+strings → ⑯紅;
    _spec_gate_push_one 不經 methods_for 判存在 → ⑰紅。"""
    m = _load_lumos_inproc()

    def disc(src):
        return _cs3_discover({"Tests/T.cs": src})

    src1 = ("public class A1 {\n  [Test] public void A() {}\n  [TestCase(1)] public void B() {}\n"
            "  [TestMethod] public void C() {}\n  [DataTestMethod] public void D() {}\n}\n")
    got = disc(src1)
    check("①[Test]、[TestCase(1)]、[TestMethod]、[DataTestMethod] 四個都認得", got == {"A", "B", "C", "D"}, repr(got))
    cls = _cs3_classify({"Tests/T.cs": src1}, ["A", "B", "C", "D"])
    check("①綁定狀態都是 real(不判懸空或偽證據)", set(cls.values()) == {"real"}, repr(cls))
    got = disc("public class A2 {\n"
               "  [TestCase(new[] {1,2})] public void G(int[] a) {}\n"
               "  [Test]\n  [TestCase(new int[] {1})]\n  public void H(int[] a) {}\n"
               "  [Test] public virtual void V() {}\n"
               "  [NUnit.Framework.TestAttribute] public void J() {}\n"
               "  [TestCaseSource(nameof(Cases))] public void K(int x) {}\n}\n")
    check("②引數一層方括號、後續屬性含方括號、virtual、命名空間加 Attribute 尾、TestCaseSource 單獨出現都認得",
          got == {"G", "H", "V", "J", "K"}, repr(got))
    raw_l = "public class A3 {\n  [Test] // 說明\n  public void L() {}\n}\n"
    lens = _cs3_names(m.TEST_PROFILES["csharp-xunit"]["method_re"], raw_l)
    check("③[Test] 接行尾註解:直接對原文跑(_lens_fallback 那一格的讀法)收不到 L(已知限制);discover 先剝註解認得",
          "L" not in lens and disc(raw_l) == {"L"}, repr(lens))
    got = disc("public class A4 {\n  [WindowsFact] public void M() {}\n  [Category(\"Slow\"), Test] public void N() {}\n"
               "  [Priority(1), TestMethod] public void P() {}\n}\n")
    check("④名字以 Fact 結尾、逗號合併(測試屬性在後)都認得", got == {"M", "N", "P"}, repr(got))
    got = disc("public class A5 {\n  [TestMethod]\n#if NET_CORE\n  [Ignore]\n#endif\n  public async Task Q() {}\n}\n")
    check("⑤屬性之間夾 #if/#endif 整行指令(msal-dotnet 形狀)認得 Q", got == {"Q"}, repr(got))
    got = disc("public class A6 {\n  [Test] public async Task GetStream<T>() {}\n}\n")
    check("⑥方法名後帶泛型參數認得 GetStream", got == {"GetStream"}, repr(got))
    got = disc("public class A7 {\n  [Test] public async override Task Ov1() {}\n  [Test] public override async Task Ov2() {}\n}\n")
    check("⑦async 與 override 順序任意兩個都認得", got == {"Ov1", "Ov2"}, repr(got))
    got = disc("public class A8 {\n  [Category(\"a\"), TestCase(1, 2)] public void W(int x, int y) {}\n}\n")
    check("⑧逗號合併、前面項目帶字串引數,認得 W", got == {"W"}, repr(got))
    rows = "".join(f"  [DataRow(\"v{i}\")]\n" for i in range(128))
    got = disc("public class A9 {\n  [TestMethod]\n" + rows + "  public void LC1(string a) {}\n}\n")
    check("⑨[TestMethod] 後接 128 行 [DataRow] 認得 LC1(鏈下限 128)", got == {"LC1"}, repr(got))
    rows = "".join(f"  [InlineData({i})]\n" for i in range(128))
    got = disc("public class A10 {\n  [Theory]\n" + rows + "  public void LC2(int a) {}\n}\n")
    check("⑩[Theory] 後接 128 行 [InlineData] 認得 LC2(鏈下限 128)", got == {"LC2"}, repr(got))
    body = "TestCase(" + ("12, " * 300)[:990] + ")"
    got = disc("public class A11 {\n  [" + body + "]\n  public void LC3(string a) {}\n}\n")
    check("⑪單一 [TestCase(…)] 方括號之間 1000 字元認得 LC3(本體下限 1000)", len(body) == 1000 and got == {"LC3"}, f"{len(body)} {got!r}")
    rows = "".join(f"#if X{i}\n  [DataRow({i})]\n#endif\n" for i in range(128))
    got = disc("public class A12 {\n  [TestMethod]\n" + rows + "  public void LC4(string a) {}\n}\n")
    check("⑫128 個 [DataRow] 各包 #if/#endif(兩屬性之間 2 行指令、不占鏈名額)認得 LC4", got == {"LC4"}, repr(got))
    got = disc("public class A13 {\n  [global::NUnit.Framework.Test] public void G1() {}\n}\n")
    check("⑬global:: 加命名空間前綴認得 G1", got == {"G1"}, repr(got))
    got = disc("public class A14 {\n  [Values(new[]{1,2}), Test] public void V1() {}\n}\n")
    check("⑭逗號合併、前面項目的小括號裡含一層方括號,認得 V1", got == {"V1"}, repr(got))
    d = "#if NET_CORE && X"
    d = d + " && Y" * ((400 - len(d)) // 5)
    d = d + " " * (400 - len(d))
    crlf = "\r\n".join(["public class A15 {", "  [TestMethod]", d, "  [Ignore]", "#endif", "  public async Task CR1() {}", "}", ""])
    check("⑮CRLF:指令行 400 字元(下限)、每行 \\r\\n 結尾,直接對原文跑認得 CR1",
          len(d) == 400 and _cs3_names(m.TEST_METHOD_RE, crlf) == ["CR1"], repr(_cs3_names(m.TEST_METHOD_RE, crlf)))
    check("⑮同一份 CRLF 檔走 discover 也認得 CR1", disc(crlf) == {"CR1"}, "")
    root = _cs3_repo({"Tests/U.cs": "public class U1 {\n  [TestMethod] public void U() {}\n}\n",
                      "Tests/U2.cs": "public class U2c {\n  void Z() { var s = \"[Test] public void U2()\"; }\n}\n"})
    try:
        where = m._platform_name_files(m.load_platforms(root)["platforms"]["csharp-xunit"])
    finally:
        _cs3_rm(root)
    check("⑯殘留索引(_platform_name_files):U 對到第一支檔、字串裡的 U2 不進索引",
          {k: sorted(Path(p).name for p in v) for k, v in where.items()} == {"U": ["U.cs"]}, repr(where))
    nunit = {"Tests/N.cs": "public class N1 {\n  [Test] public void NuCase() {}\n}\n"}
    why, ok_line = _cs3_spec_gate_push(nunit, ["NuCase"])
    check("⑰規格閘留痕推送閘:已完成計劃綁 NUnit [Test] 的測試 → 判存在、進真跑,紅了就擋",
          why is not None and "留痕裡的測試沒全綠" in why and "NuCase" in why, f"{why!r} {ok_line!r}")
    why, ok_line = _cs3_spec_gate_push(nunit, ["NoSuchCase"])
    check("⑰對照:綁的名字真的不存在 → 照舊只記一句「留痕裡的測試找不到」、不擋",
          why is None and ok_line and "留痕裡的測試找不到" in ok_line, f"{why!r} {ok_line!r}")


def t_bound_tests_cs_test_method_re_negatives():
    """[S6] 註解裡、字串裡(含 @$"…"、四引號原始字串)的屬性,名字只是包含官方名的別的屬性,官方名後接 . 的屬性,官方名只出現在
    非測試屬性引數裡,後面接的方法都不算測試(走 discover_test_methods,判偽證據);多行 $@"…" 洞裡含雙引號是已知限制(會收)。
    判準:計劃〈預期值表〉S6 各列(寫死字面)。應抓到的錯:comment_strip 退回 c-style 或 c-style+strings → ①③④紅;
    名字後的邊界改回 \\b → ⑥紅;逗號合併改成「不含 ] 的任意字再找 ,名字」→ ⑤紅;清單改成「含 TestMethod 都算」→ ②紅。"""
    def disc(src):
        return _cs3_discover({"Tests/T.cs": src})

    got = disc("public class B1 {\n  // [Test]\n  public void E() {}\n  void Z() { var s = \"[Test] public void E2()\"; }\n}\n")
    check("①註解裡的 [Test]、字串裡整段屬性加方法簽章都不認", got == set(), repr(got))
    for attr in ("TestFixture", "TestClass", "TestMethodExtension"):
        got = disc("public class B2 {\n  [" + attr + "]\n  public void F() {}\n}\n")
        check(f"②[{attr}](名字只是包含官方名)後接的 F 不認", got == set(), repr(got))
    got = disc("public class B3 {\n  void Z() {\n    var s = @$\"\n[Test] public void Z(){}\n\"; }\n  [Test] public void Y(){}\n}\n")
    check("③@$\"…\" 跨行字串裡的假測試不收、字串外的 Y 照收(只得 Y)", got == {"Y"}, repr(got))
    got = disc("public class B4 {\n  void Z() {\n    var s = \"\"\"\"\n\"\"\"\n[Test] public void Z2(){}\n\"\"\"\";\n  }\n"
               "  [Test] public void Y2(){}\n}\n")
    check("④四引號原始字串裡含三引號與假測試,只得字串外的 Y2", got == {"Y2"}, repr(got))
    got = disc("public class B5 {\n  [Category(Test.Slow)] public void X() {}\n}\n")
    check("⑤[Category(Test.Slow)](官方名只在非測試屬性引數裡)後接的 X 不認", got == set(), repr(got))
    got = disc("public class B5b {\n  [Category(Slow, Test, 2)] public void X2() {}\n}\n")
    check("⑤引數裡的官方名前後剛好是逗號([Category(Slow, Test, 2)])也不認:前面項目用括號配對跳過", got == set(), repr(got))
    got = disc("public class B6 {\n  [Test.Slow] public void X1() {}\n}\n")
    check("⑥[Test.Slow](官方名後接 .)後接的 X1 不認", got == set(), repr(got))
    got = disc("public class B7 {\n  void Z() {\n    var s = $@\"\n{(a ? \"x\" : \"y\")}\n[Test] public void Fake(){}\n\";\n  }\n"
               "  [Test] public void Real(){}\n}\n")
    check("⑦已知限制:多行 $@\"…\" 洞裡含雙引號,字串裡的 Fake 也被收成存在(放過、由真跑補上)", got == {"Fake", "Real"}, repr(got))
    files = {"Tests/E.cs": "public class C1 {\n  // [Test]\n  public void E() {}\n  void Z() { var s = \"[Test] public void E2()\"; }\n}\n",
             "Tests/F.cs": "public class C2 {\n  [TestFixture]\n  public void F() {}\n}\n",
             "Tests/X.cs": "public class C3 {\n  [Category(Test.Slow)] public void X() {}\n  [Test.Slow] public void X1() {}\n}\n"}
    cls = _cs3_classify(files, ["E", "E2", "F", "X", "X1"])
    check("⑧這些名字在程式碼出現、但不是測試方法 → 綁定判偽證據(不是存在)", set(cls.values()) == {"fake"}, repr(cls))


def t_bound_tests_cs_custom_regex_keeps_strings():
    """[S3] 專案自設 test.method_regex 被採用時,C# 的剝法退回 c-style(從字串取名照升級前取得到);自設正則編不過時剝法不換;
    範圍 2 的有界量詞範例寫法被採用(沒被 _safe_user_regex 退回);推送閘的偽證據訊息帶 attr_hint(含 test.method_regex 出口)。
    判準:計劃〈預期值表〉S3 三列與範圍 2〈說明字樣〉釘死的字串。應抓到的錯:_apply_test_overrides 不換剝法 → ①紅;
    沒採用時也換 → ②紅;推送閘偽證據訊息不帶 attr_hint → ④紅。"""
    m = _load_lumos_inproc()
    got = _cs3_discover({"Tests/T.cs": "public class D1 {\n  [Fact(DisplayName = \"計算總額\")]\n  public void T(){}\n}\n"},
                        {"test": {"method_regex": r'\[Fact\(DisplayName\s*=\s*"([^"]+)"\)\]'}})
    check("①自設正則從字串取名:得 計算總額(剝法退回 c-style,字串照留)", got == {"計算總額"}, repr(got))
    got = _cs3_discover({"Tests/T.cs": "public class D2 {\n  void Z() { var s = \"[Test] public void Q9()\"; }\n  [Test] public void R9(){}\n}\n"},
                        {"test": {"method_regex": "(a+)+$"}})
    check("②自設正則沒被採用(巢狀量詞):沿用內建正則、剝法不換,字串裡的假測試不收", got == {"R9"}, repr(got))
    ex = r"\[MyTest\][^\[\]]{0,200}(?:\[[^\]]{0,200}\][\s]{0,20}){0,16}public\s{1,4}(?:async\s{1,4})?(?:void|Task)\s{1,4}(\w{1,100})\s{0,4}\("
    root = _cs3_repo({"Tests/T.cs": "public class D3 {\n  [MyTest]\n  [Category(\"a\")]\n  public void MyCase() {}\n}\n"},
                     {"test": {"method_regex": ex}})
    try:
        prof = m.load_test_profile(root)
        got = m.discover_test_methods(root, prof)
    finally:
        _cs3_rm(root)
    check("③範例寫法(帶屬性鏈、全是有界量詞)被採用、得 MyCase", prof["method_re"].pattern == ex and got == {"MyCase"}, repr(got))
    hint = ("[Fact]/[Theory]/[SkippableFact]/[Test]/[TestCase]/[TestCaseSource]/[TestMethod]/[DataTestMethod]"
            "(另認名字以 Fact、Theory 結尾的;自訂屬性請設 test.method_regex,自設正則請用有界量詞)")
    check("④attr_hint 照計劃釘死的字樣", m.TEST_PROFILES["csharp-xunit"]["attr_hint"] == hint, m.TEST_PROFILES["csharp-xunit"]["attr_hint"])
    files = {"Tests/S.cs": "public class D4 {\n  [STATestMethod]\n  public void StaCase() {}\n}\n"}
    cfg = {"test_profile": "csharp-xunit", "test": {"run_cmd": "false {method}"}}
    st = _cs3_classify(files, ["StaCase"], cfg)["StaCase"]
    root = _cs3_repo(files, cfg)
    try:
        res, err = m._run_bound_tests(root, [("S3", "csharp-xunit", "StaCase", st)])
    finally:
        _cs3_rm(root)
    check("④推送閘:自訂屬性 [STATestMethod] 判偽證據、照擋(紅),訊息帶 test.method_regex 出口",
          st == "fake" and res and res[0][3] == "red" and "偽證據" in res[0][4] and "test.method_regex" in res[0][4], f"{st} {res!r} {err}")
    # 代碼審 r1 正確性席 #1:自設正則被採用後,提示不得再列內建屬性清單(那份清單這個專案已經不認),改指向自設正則
    files = {"Tests/N.cs": "public class D5 {\n  [Test] public void NuCase() {}\n}\n"}
    cfg = {"test_profile": "csharp-xunit", "test": {"run_cmd": "false {method}", "method_regex": r"\[MyTest\]\s{0,20}public\s{1,4}void\s{1,4}(\w{1,100})"}}
    st = _cs3_classify(files, ["NuCase"], cfg)["NuCase"]
    root = _cs3_repo(files, cfg)
    try:
        prof = m.load_test_profile(root)
        res, err = m._run_bound_tests(root, [("S3", "csharp-xunit", "NuCase", st)])
    finally:
        _cs3_rm(root)
    msg = res[0][4] if res else ""
    check("⑤自設正則被採用:[Test] 判偽證據照擋,提示指向 test.method_regex、不列內建清單的 [TestCase]",
          st == "fake" and res and res[0][3] == "red" and "method_regex" in msg and "[TestCase]" not in msg
          and "[TestCase]" not in prof["attr_hint"], f"{st} {msg!r} {prof.get('attr_hint')!r} {err}")
    # 代碼審 r2 正確性席 #1:提示只在自設正則被採用時才改;其他平台、多平台的設定位置都要守
    builtin = m.TEST_PROFILES["csharp-xunit"]["attr_hint"]
    p6 = m._apply_test_overrides(dict(m.TEST_PROFILES["csharp-xunit"]), {"method_regex": "(a+)+$"}, "test")
    check("⑥自設正則沒被採用(巢狀量詞):提示維持內建清單", p6["attr_hint"] == builtin, p6["attr_hint"])
    kt_rx = r"@MyTest\s{1,4}fun\s{1,4}(\w{1,100})"
    p7 = m._apply_test_overrides(dict(m.TEST_PROFILES["kotlin-junit"]), {"method_regex": kt_rx}, "test")
    check("⑦其他平台(kotlin)自設正則被採用:提示改指 test.method_regex、不留內建 @Test 清單",
          "test.method_regex" in p7["attr_hint"] and "@ParameterizedTest" not in p7["attr_hint"], p7["attr_hint"])
    p8 = m._apply_test_overrides(dict(m.TEST_PROFILES["csharp-xunit"]), {"method_regex": kt_rx}, "platforms['web']")
    check("⑧多平台:提示指到那個平台自己的設定位置", "platforms['web'].method_regex" in p8["attr_hint"], p8["attr_hint"])
    # 代碼審 r2 架構對齊席 F1:提示帶設定檔裡的平台鍵,推送閘印出前要跳脫控制字元(同 doctor Check T 走 _kill_esc)
    pk = "we\x1b[31mb"
    files = {"Tests/E.cs": "public class D9 {\n  [Test] public void EscCase() {}\n}\n"}
    cfg = {"default_platform": pk, "platforms": {pk: {"profile": "csharp-xunit", "root": ".", "run_cmd": "false {method}",
                                                     "method_regex": r"\[MyTest\]\s{0,20}public\s{1,4}void\s{1,4}(\w{1,100})"}}}
    root = _cs3_repo(files, cfg)
    try:
        res, err = m._run_bound_tests(root, [("S3", pk, "EscCase", "fake")])
    finally:
        _cs3_rm(root)
    msg = res[0][4] if res else ""
    check("⑨推送閘偽證據訊息裡的設定值已跳脫(沒有原樣的 ESC 控制字元)、照擋",
          res and res[0][3] == "red" and "method_regex" in msg and "\x1b" not in msg, f"{msg!r} {err}")


def _cs3_cpu(rx, text):
    """單一檔比對的 CPU 時間:time.process_time()、跑三次取最小值(計劃 S4 判法)。"""
    import time as _t
    best = None
    for _ in range(3):
        t0 = _t.process_time()
        rx.findall(text)
        dt = _t.process_time() - t0
        best = dt if best is None else min(best, dt)
    return best


def t_bound_tests_cs_test_method_re_bounded():
    """[S4] TEST_METHOD_RE 對病態輸入不超線性(process_time、三次取最小值、放大 4 倍耗時少於 8 倍);上限常數落在下限與天花板之間,
    而且是正則真正的上限(剛好在上限認得、超過一格不認);最壞輸入的 tracemalloc 峰值 ≤ 64MB;pattern 沒有佔有式量詞與原子群組。
    判準:計劃〈預期值表〉S4 各列。應抓到的錯:鏈或本體改回無界、分支不互斥 → ①紅;上限常數改到範圍外 → ③紅;
    正則沒用常數(寫死別的數)→ ④紅;寫成佔有式 → ⑥紅。"""
    import tracemalloc
    m = _load_lumos_inproc()
    rx = m.TEST_METHOD_RE

    def npgsql(n):
        blk = ("    [TestCase(1.5, NpgsqlDbType.Numeric, TestName = \"Decimal\")]\n    [TestCase(2, NpgsqlDbType.Integer)]\n"
               "    [TestCase(3L, NpgsqlDbType.Bigint)]\n    public async Task Roundtrip<T>(T v) { }\n")
        return blk * n

    # 預期值表的尺寸:便宜的三種當基準(再放大 4 倍);貴的三種(每個起點都要往後掃滿鏈上限,一次就要數秒)當放大後那一份、
    # 基準取它的四分之一——兩種取法都量到了表上的尺寸,倍率判法相同。
    shapes = [
        ("[TestCase(i, \"x\")] 2000→8000 行後接解析不了的方法", 2000,
         lambda n: "".join(f"    [TestCase({i}, \"x\")]\n" for i in range(n)) + "    public void 9Bad(\n"),
        ("[Test] 5000→20000 行後面沒有方法", 5000, lambda n: "    [Test]\n" * n),
        ("[Fact( 沒收尾 20000→80000 行", 20000, lambda n: "    [Fact(\n" * n),
        ("單行 20000→80000 個 [TestCase(1)]", 20000, lambda n: "[TestCase(1)]" * n),
        ("[Test] 各接 500 個空白 2000→8000 組", 2000, lambda n: ("[Test]" + " " * 500) * n),
        ("npgsql 形狀:多個 [TestCase] 後接 Roundtrip<T> 1500→6000 組", 1500, npgsql),
    ]
    for label, n, mk in shapes:
        t1, t4 = _cs3_cpu(rx, mk(n)), _cs3_cpu(rx, mk(4 * n))
        check(f"①{label}:放大 4 倍耗時少於 8 倍", t4 < 8 * t1, f"1x={t1:.4f}s 4x={t4:.4f}s")
    got = _cs3_names(rx, npgsql(1500))
    check("②npgsql 形狀認得 Roundtrip(每組一支)", got == ["Roundtrip"] * 1500, repr(got[:3]) + f" 共 {len(got)}")
    ranges = {"_CS_RE_CHAIN_MAX": (128, 256), "_CS_RE_BODY_MAX": (1000, 2000), "_CS_RE_DIRECTIVE_MAX": (400, 800),
              "_CS_RE_NS_SEGS_MAX": (8, 16), "_CS_RE_NAME_MAX": (256, 512), "_CS_RE_WS_MAX": (200, 400),
              "_CS_RE_PIECES_MAX": (40, 80), "_CS_RE_MERGED_MAX": (8, 16)}
    for name, (lo, hi) in ranges.items():
        v = getattr(m, name, None)
        check(f"③上限常數 {name} 在 {lo}–{hi} 之間", isinstance(v, int) and lo <= v <= hi, repr(v))
    C, B, D = getattr(m, "_CS_RE_CHAIN_MAX", 0), getattr(m, "_CS_RE_BODY_MAX", 0), getattr(m, "_CS_RE_DIRECTIVE_MAX", 0)

    def chain(n):
        return "  [TestMethod]\n" + "".join(f"  [DataRow({i})]\n" for i in range(n)) + "  public void Ch() {}\n"

    def body(n):
        return "  [TestCase(" + "1" * (n - len("TestCase()")) + ")]\n  public void Bd() {}\n"

    def direc(n):
        return "  [TestMethod]\n" + "#if " + "X" * (n - 4) + "\n" + "#endif\n  public void Dr() {}\n"

    check("④常數就是正則的上限:鏈剛好 C 個認得、C+1 個不認", C and _cs3_names(rx, chain(C)) == ["Ch"] and _cs3_names(rx, chain(C + 1)) == [], f"C={C}")
    check("④本體剛好 B 字元認得、B+1 不認", B and _cs3_names(rx, body(B)) == ["Bd"] and _cs3_names(rx, body(B + 1)) == [], f"B={B}")
    check("④指令行剛好 D 字元認得、D+1 不認", D and _cs3_names(rx, direc(D)) == ["Dr"] and _cs3_names(rx, direc(D + 1)) == [], f"D={D}")
    S, N = getattr(m, "_CS_RE_NS_SEGS_MAX", 0), getattr(m, "_CS_RE_NAME_MAX", 0)
    W, P, K = getattr(m, "_CS_RE_WS_MAX", 0), getattr(m, "_CS_RE_PIECES_MAX", 0), getattr(m, "_CS_RE_MERGED_MAX", 0)

    def ns(n):
        return "[" + "".join(f"N{i}." for i in range(n)) + "Test] public void Ns() {}\n"

    def name(n):
        return "[Test] public void " + "n" * n + "() {}\n"

    def ws(n):
        return "[Test]" + " " * n + "public void Ws() {}\n"

    def pieces(n):
        return "[TestCase(" + ", ".join("\"s\"" for _ in range(n)) + ")] public void Pc() {}\n"

    def merged(n):
        return "[" + "".join(f"C{i}, " for i in range(n)) + "Test] public void Mg() {}\n"

    check("④命名空間前綴剛好 S 段認得、S+1 段不認", S and _cs3_names(rx, ns(S)) == ["Ns"] and _cs3_names(rx, ns(S + 1)) == [], f"S={S}")
    check("④方法名剛好 N 字認得、N+1 字不認", N and _cs3_names(rx, name(N)) == ["n" * N] and _cs3_names(rx, name(N + 1)) == [], f"N={N}")
    check("④一段空白剛好 W 字認得、W+1 字不認", W and _cs3_names(rx, ws(W)) == ["Ws"] and _cs3_names(rx, ws(W + 1)) == [], f"W={W}")
    check("④本體裡剛好 P 個字串認得、P+1 個不認", P and _cs3_names(rx, pieces(P)) == ["Pc"] and _cs3_names(rx, pieces(P + 1)) == [], f"P={P}")
    check("④測試屬性前面剛好 K 個逗號合併項目認得、K+1 個不認", K and _cs3_names(rx, merged(K)) == ["Mg"] and _cs3_names(rx, merged(K + 1)) == [], f"K={K}")
    inner = ", ".join("\"" + "a" * 44 + "\"" for _ in range(40))
    inner = inner + "1" * (1990 - len(inner))
    mem_body = "TestCase(" + inner + ")"
    mem = "".join("    [" + mem_body + "]\n" for _ in range(16)) + "    public void Mem1() {}\n"
    tracemalloc.start()
    try:
        got = _cs3_names(rx, mem)
        _cur, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    check("⑤記憶體:16 支本體 2000 字元、各含 40 個字串的 [TestCase] 後接 Mem1 → 認得 Mem1、tracemalloc 峰值 ≤ 64MB",
          len(mem_body) == 2000 and mem_body.count("\"") == 80 and got == ["Mem1"] and peak <= 64 * 1024 * 1024,
          f"本體 {len(mem_body)} 字 峰值 {peak / 1e6:.1f}MB {got!r}")
    # 64MB 是計劃的天花板;上限都有界,所以「每個字元一個分支、群組加量詞」的寫法在這份輸入也只到約 4MB,攔不住形狀退化。
    # 另加一條:展開式約 0.3MB(2026-12-07 實測),每字元一個分支約 4.3MB,門檻取兩者之間
    check("⑤展開式:同一份輸入峰值 < 2MB(每字元一個分支的寫法約 4MB)", peak < 2 * 1024 * 1024, f"峰值 {peak / 1e6:.2f}MB")
    check("⑥TEST_METHOD_RE.pattern 沒有佔有式量詞與原子群組(模組層要能在舊版 Python 載入)", _re_has_new_syntax(rx.pattern) is False, "")


def t_bound_tests_cs_attr_names_single_source():
    """[S5] C# 測試屬性的基本清單只有 _CS_TEST_ATTR_NAMES 一份、規則只有 _cs_test_attr_pattern() 一份,存在性檢查的 TEST_METHOD_RE
    從它們組出:恰好認常數裡的名字加 Fact/Theory 結尾、Attribute 尾、命名空間與 global:: 前綴,不認前綴相符的別名與 [Test.Slow];
    帶額外屬性名時套同一套邊界與前綴規則。(比對那份落地時在這支補它那個讀者與 git grep 基底名樣式。)
    判準:計劃〈預期值表〉S5 那列與官方屬性名清單(寫死字面)。應抓到的錯:常數少一個名字 → ①②紅;TEST_METHOD_RE 自己手寫名字、
    不從建構函式組 → ③紅;建構函式不吃額外名字或額外名字不套邊界 → ④紅。"""
    import re as _re
    m = _load_lumos_inproc()
    check("①_CS_TEST_ATTR_NAMES 就是官方八個名字", tuple(getattr(m, "_CS_TEST_ATTR_NAMES", ())) == _CS3_OFFICIAL,
          repr(getattr(m, "_CS_TEST_ATTR_NAMES", None)))
    src = "public class E1 {\n" + "".join(f"  [{n}] public void Attr_{n}() {{}}\n" for n in _CS3_OFFICIAL) + (
        "  [WindowsFact] public void Attr_WF() {}\n  [TestCaseX] public void Alias1() {}\n  [FactoryX] public void Alias2() {}\n"
        "  [TestAttribute] public void Attr_TA() {}\n  [NUnit.Framework.Test] public void Attr_NS() {}\n"
        "  [global::NUnit.Framework.Test] public void Attr_GL() {}\n  [Test.Slow] public void Alias3() {}\n}\n")
    got = _cs3_discover({"Tests/T.cs": src})
    want = {f"Attr_{n}" for n in _CS3_OFFICIAL} | {"Attr_WF", "Attr_TA", "Attr_NS", "Attr_GL"}
    check("②存在性檢查恰好認常數裡每個名字與 WindowsFact、TestAttribute、命名空間、global:: 前綴;Alias1–3 不認", got == want,
          f"多:{sorted(got - want)} 少:{sorted(want - got)}")
    build = getattr(m, "_cs_test_attr_pattern", None)
    pat = build() if build else None
    check("③TEST_METHOD_RE 從 _cs_test_attr_pattern() 組出(不另寫一份名字)、建構函式回傳非擷取", pat is not None
          and pat in m.TEST_METHOD_RE.pattern and _re.compile(pat).groups == 0, "")
    if build:
        ext = _re.compile(r"\[(?:" + build(("MyTest",)) + ")")
        base = _re.compile(r"\[(?:" + build() + ")")
        acc = ["[MyTest]", "[MyTestAttribute]", "[Ns.MyTest(1)]", "[global::Ns.MyTest]", "[Test]"]
        rej = ["[MyTestX]", "[MyTest.Slow]", "[XMyTest]"]
        check("④帶額外名字 MyTest:套同一套 Attribute 尾、前綴、邊界;不帶時不認 MyTest",
              all(ext.match(s) for s in acc) and not any(ext.match(s) for s in rej) and base.match("[MyTest]") is None,
              repr([(s, bool(ext.match(s))) for s in acc + rej]))


def t_comment_strip_big_string_memory():
    """[S56] 一個 8MB 的字串字面(內嵌 fixture)剝註解時額外記憶體 < 300MB、2 秒內(群組加星號的寫法要 1GB 以上)。
    應抓到的錯:_C_STRIP_PAT 改回群組加星號的寫法 → ①紅。Windows 沒有 resource 模組,不量。"""
    if sys.platform == "win32":
        raise _SrcOnly("Windows 沒有 resource 模組量最大常駐記憶體(這條只在 POSIX 量)")
    # 在子程序裡量最大常駐記憶體(正規式引擎的狀態堆疊 tracemalloc 看不到);同一支子程序先量「只載入不剝」當基準
    code = ("import importlib.machinery as M, importlib.util as U, resource, sys, time\n"
            "l = M.SourceFileLoader('lm', sys.argv[1]); s = U.spec_from_loader('lm', l); m = U.module_from_spec(s); l.exec_module(m)\n"
            "txt = \"it('x', () => {})\\nconst d = '\" + 'A' * (8 * 1024 * 1024) + \"'\\n\"\n"
            "r0 = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss; t0 = time.monotonic()\n"
            "m._strip_test_comments(txt, sys.argv[2])\n"
            "print(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss - r0, time.monotonic() - t0)\n")
    r = subprocess.run([sys.executable, "-c", code, GRAPHCTL, "c-style"], capture_output=True, text=True, timeout=120)
    try:
        grow, secs = r.stdout.split()
        grow = int(grow) * (1 if sys.platform == "darwin" else 1024)   # macOS 回位元組,Linux 回 KB
        secs = float(secs)
    except ValueError:
        grow, secs = None, None
    check("①額外記憶體 < 300MB、< 2 秒", grow is not None and grow < 300 * 1024 * 1024 and secs < 2.0,
          f"{(grow or 0) / 1e6:.0f}MB {secs}s {r.stderr[-300:]}")


def t_guard_kill_shares_collision_check():
    """[S57] guard kill 跟閘共用同一支撞名判定(_name_collision_reason):撞名的配方不跑、記錯誤並講撞名。
    應抓到的錯:guard kill 不查撞名 → ①紅。"""
    m = _load_lumos_inproc()
    root = _fs_bt_repo("node-jest", {"src/a.test.ts": "it('登入', () => {})\nit('登入後 看得到訂單', () => {})\n"}, "false {method}")
    pentry = {"profile": dict(m.TEST_PROFILES["node-jest"]), "root": root, "profile_name": "node-jest"}
    why = m._name_collision_reason("登入", pentry, root, {})
    check("①同一支判定回撞名原因", why and why.startswith("撞名") and "登入後 看得到訂單" in why, str(why))
    check("②沒撞名回 None", m._name_collision_reason("登入後 看得到訂單", pentry, root, {}) is None, "")
    import inspect
    src = inspect.getsource(m.cmd_guard_kill) if hasattr(m, "cmd_guard_kill") else ""
    check("③guard kill 呼叫這一支(結構檢查,補 ①②)", "_name_collision_reason(" in src, "")


def t_bind_name_problem_shared():
    """[S58] guard bind 與 guard settle 共用名稱檢查(_bind_name_problem):去頭尾空白;多平台、名稱有冒號、沒帶平台 → 擋。
    應抓到的錯:settle 不走共用檢查 → ③紅。"""
    import inspect
    m = _load_lumos_inproc()
    root, _vault = _fs_bind_vault({"default_platform": "web", "platforms": {"web": {"profile": "node-jest", "root": "web"}}})
    nm, why = m._bind_name_problem(root, " 下單後 按鈕會停用 ", None)
    check("①去頭尾空白、合法", nm == "下單後 按鈕會停用" and why is None, f"{nm!r} {why}")
    _nm2, why2 = m._bind_name_problem(root, "API: 逾時", None)
    check("②多平台冒號名沒帶平台 → 擋", why2 and "--platform" in why2, str(why2))
    check("③settle 與 bind 都呼叫它(結構檢查,補 ①②)", "_bind_name_problem(" in inspect.getsource(m.cmd_guard_settle)
          and "_bind_name_problem(" in inspect.getsource(m._cmd_guard_bind_locked), "")


def t_playwright_file_anchor_hint():
    """[S59] Playwright 改成只掃 *.spec.* / *.test.* 之後,舊綁定在不合檔名錨的檔裡 → doctor 懸空那段講原因與 file_name_match 逃生口;
    寫了 file_name_match 就掃得到。應抓到的錯:提示拿掉 → ①紅;覆蓋不收 file_name_match → ②紅。"""
    import json as _j
    root = Path(tempfile.mkdtemp(prefix="gctl-fspwmig-"))
    vault = root / "docs" / "kg"
    for sub in ("Systems", "Verification", "MOC"):
        (vault / sub).mkdir(parents=True)
    (vault / "MOC" / "idx.md").write_bytes("---\ntype: moc\n---\n# idx\n".encode("utf-8"))
    _fs_write(root, ".lumos/config.json", _j.dumps({"test_profile": "playwright"}))
    _fs_write(root, "e2e/login.e2e.ts", "test('loginWorks', async () => {})\n")
    (vault / "Systems" / "W.md").write_bytes(
        "---\ntype: system\nstatus: done\nsummary: |-\n  KEY:★INVARIANT★ 登入 [test:loginWorks]\n---\n# W\n".encode("utf-8"))
    r = run(vault, "doctor")
    check("①懸空那段講檔名錨與 file_name_match", "file_name_match" in r.stdout and "loginWorks" in r.stdout, r.stdout[-1500:])
    _fs_write(root, ".lumos/config.json", _j.dumps({"test_profile": "playwright", "test": {"file_name_match": ["*.e2e.ts"]}}))
    r2 = run(vault, "guard", "list")
    check("②寫了 file_name_match 就掃得到", "真綁 1" in r2.stdout, r2.stdout)


def t_test_in_tree_escaped_title():
    """[S60] 被推版本裡找名稱:原始碼寫 'don\\'t submit'(跳脫過),名稱是 don't submit → 找得到。
    應抓到的錯:只拿原名去 git grep → ①紅。"""
    m = _load_lumos_inproc()
    root = Path(tempfile.mkdtemp(prefix="gctl-fsgrep-"))
    _nh_git(root, "init", "-q")
    _fs_write(root, "src/a.test.ts", "it('don\\'t submit', () => {})\n")
    _nh_git(root, "add", "-A")
    _nh_git(root, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "c", "--no-verify")
    sha = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    oc, _d = m._test_in_tree(root, sha, root, m.TEST_PROFILES["node-jest"], "don't submit", 10)
    check("①跳脫過的標題找得到", oc == "found", oc)
    oc2, _d2 = m._test_in_tree(root, sha, root, m.TEST_PROFILES["node-jest"], "do submit", 10)
    check("②不存在的照舊找不到", oc2 == "notfound", oc2)


def t_clause_test_tag_keeps_inline_code():
    """[S61] 條款行 [test:] 的值裡有行內反引號(標題 uses `foo` flag works)→ 照字面綁;反引號裡的 [test:] 範例照舊不算。
    應抓到的錯:[test:] 的值也被當行內程式碼剝掉 → ①紅。"""
    m = _load_lumos_inproc()
    text = "- [S1] 當甲時,應印 `[test:範例]`。[test:uses `foo` flag works]\n"
    rows = _fs_clause_rows(text, {"uses `foo` flag works"})
    check("①值裡的行內反引號照字面 → 綁了", rows[0]["state"] == "bound", repr(rows[0]))
    items = m._spec_gate_items(text, rows, {}, "p")
    check("②規格閘只跑那一支(範例不算)", items == [("S1", "p", "uses `foo` flag works", "real")], repr(items))


def t_playwright_runtime_skip_not_collected():
    """[S62] Playwright 測試本體裡的 test.skip('原因')、test.fixme('原因') 不是宣告(宣告一定有本體那個引數)。
    應抓到的錯:Playwright 字面後面也收右括號 → ①紅。"""
    got = _fs_discover("playwright", {"e2e/a.spec.ts": (
        "test('real', async () => { test.skip('flaky on webkit'); test.fixme('later') })\n"
        "test.skip('skipped decl', async () => {})\n")})
    check("①只收 real 與 skipped decl", got == {"real", "skipped decl"}, repr(got))


def t_kill_method_name_prefix_rules():
    """[S63] 殺傷力配方 test 欄的前綴:已定義平台照剝;未定義、長得像平台、冒號後緊接名稱(android:Foo)照舊剝;
    冒號後有空白(API: 逾時 顯示重試)整串保留。應抓到的錯:未定義前綴一律不剝 → ①紅。"""
    m = _load_lumos_inproc()
    pd = {"multiplatform": True, "default_platform": "web", "platforms": {"web": {}}}
    check("①android:Foo(未定義)→ Foo", m._kill_method_name("android:Foo", pd) == "Foo", m._kill_method_name("android:Foo", pd))
    check("②API: 逾時 顯示重試 → 整串", m._kill_method_name("API: 逾時 顯示重試", pd) == "API: 逾時 顯示重試", "")
    check("③單平台不剝", m._kill_method_name("a:b", {"multiplatform": False}) == "a:b", "")


def t_test_name_ok_windows_shell_chars():
    """[S64] Windows 的 cmd.exe 不認單引號:名稱含 & | < > ^ % " ! 時判不合法(POSIX 照收,安全靠 shell 引號)。
    應抓到的錯:Windows 不額外擋 → ①紅。"""
    m = _load_lumos_inproc()
    old = m._IS_WIN
    try:
        m._IS_WIN = True
        check("①Windows:x & calc & y 不合法", not m._test_name_ok("x & calc & y") and m._test_name_ok("下單後 按鈕會停用"), "")
    finally:
        m._IS_WIN = old
    if old:
        raise _SrcOnly("這台就是 Windows,POSIX 照收那半驗不到")
    check("②POSIX:照收", m._test_name_ok("x & calc & y"), "")


# ── 測試名收自由字串 代碼審 r2 的修正 ──

def t_playwright_tail_tags_and_own():
    """[S65][S66][S67] Playwright 結尾錨定(2026-10-15 實跑 1.64.1):-g 比的字串在標題後面接 tag(test('login', {tag:'@smoke'}) 是
    「… login @smoke」),錨要容許後面的 tag;不用 | ^ <(Windows cmd.exe 會當管線、跳脫、轉向);自己那支只由「測試」佔用
    (describe 與測試同名時 describe 不搶);標題裡寫的 @tag 也算尾巴。應抓到的錯:錨改回 (?:^|\\s)…$ → ①②紅;own 不看種類 → ③紅。"""
    m = _load_lumos_inproc()
    got = m._run_cmd_expand("npx playwright test -g {method}", "login", name_filter="regex_tail")
    check("①-g 展開成 \\s<名>(?:\\s@\\S+)*$", got == "npx playwright test -g '\\slogin(?:\\s@\\S+)*$'", got)
    check("②包裝字元沒有 Windows 特殊字元與 <", not any(c in got for c in m._WIN_CMD_SPECIAL + "<"), got)
    import re as _re
    pat = _re.compile(m._name_filter_escape("login", "regex_tail"), _re.I)   # JS 與 Python 對這幾個語法同義
    check("②b 實際比對:帶 tag 的標題選得到、relogin 與檔名選不到",
          pat.search("chromium a.spec.ts login @smoke") is not None and pat.search("a.spec.ts Grp login") is not None
          and pat.search("a.spec.ts relogin") is None and pat.search("login.spec.ts other") is None, "")
    titles = [("group", "checkout"), ("test", "checkout"), ("test", "pay")]
    check("③describe 與測試同名、describe 在前 → 不算撞名", m._name_filter_collisions("checkout", titles, "regex_tail") == [], "")
    check("④標題自己寫了 @tag(login @smoke)→ 對 login 算撞名",
          m._name_filter_collisions("login", [("test", "login"), ("test", "login @smoke")], "regex_tail") == ["login @smoke"], "")
    root = _fs_bt_repo("playwright", {"e2e/a.spec.ts": ("test('login', { tag: '@smoke' }, async () => {})\n"
                                                       "test.describe('checkout', () => {\n  test('checkout', async () => {})\n})\n")},
                       "echo '  1 passed (1s)' {method}")
    res, _ = m._run_bound_tests(root, [("S1", "playwright", "login", "real"), ("S2", "playwright", "checkout", "real")])
    check("⑤帶 tag 的測試、與 describe 同名的測試 → 綠", res and [x[3] for x in res] == ["green", "green"], repr(res))


def t_name_collision_describe_plus_test():
    """[S68] describe 標題加測試標題拼起來等於另一支名字(describe('Foo'){test('Bar')} 與 test('Foo Bar'))→ 算撞名;
    Jest(regex,子字串)與 Playwright(regex_tail)都是。應抓到的錯:拼接那段拿掉 → ①②紅。"""
    m = _load_lumos_inproc()
    pw = [("group", "Foo"), ("test", "Bar"), ("test", "Foo Bar")]
    check("①Playwright:Foo Bar 撞到 Foo > Bar", m._name_filter_collisions("Foo Bar", pw, "regex_tail") == ["Foo > Bar"],
          repr(m._name_filter_collisions("Foo Bar", pw, "regex_tail")))
    check("②Jest:子字串跨 describe 與測試(oo Ba)也算", m._name_filter_collisions("Foo Bar", pw, "regex") == ["Foo > Bar"], "")
    check("③沒有可拼的 describe → 不算", m._name_filter_collisions("Foo Bar", [("test", "Bar"), ("test", "Foo Bar")], "regex_tail") == [], "")


def t_titled_names_with_edge_spaces_not_collected():
    """[S69] 標題頭尾有空白(test('trail '))只在 Playwright 不收:Playwright 不修剪標題(2026-10-15 實跑),錨在結尾收成 trail 會對不到;
    Jest、Vitest、Flutter 是子字串比對,照收修剪後的名字。應抓到的錯:頭尾空白照收 → ①紅;規則套到所有字串標題型 → ②③紅。"""
    got = _fs_discover("playwright", {"e2e/a.spec.ts": "test('trail ', async () => {})\ntest('ok', async () => {})\n"})
    check("①頭尾有空白的標題不收", got == {"ok"}, repr(got))
    got2 = _fs_discover("node-jest", {"src/a.test.ts": "it(' lead', () => {})\nit('ok', () => {})\n"})
    check("②Jest 照收修剪後的名字(-t 是子字串比對,代碼審 r3 通才席)", got2 == {"lead", "ok"}, repr(got2))
    got3 = _fs_discover("dart", {"test/a_test.dart": "void main() {\n  test('trail ', () {});\n}\n"})
    check("③Flutter 照收修剪後的名字(--plain-name 是子字串比對)", got3 == {"trail"}, repr(got3))


def t_comment_strip_multiline_strings():
    """[S70] 剝註解認得多行字串:Kotlin/Swift 的 \"\"\"、Swift 的 #\"\"\"、C# 的 @\"(跨行)、Dart 的 '''——裡面單獨一個 /* 不吃掉後面的測試。
    應抓到的錯:拿掉多行字串那幾種 → ①到④紅。"""
    k = _fs_discover("kotlin-junit", {"src/test/kotlin/A.kt": (
        "class A {\n  val s = \"\"\"\n  a /* b\n  \"\"\"\n  @Test fun after4() {}\n}\n")})
    check("①Kotlin \"\"\"", "after4" in k, repr(k))
    s = _fs_discover("swift-xctest", {"AppTests/A.swift": (
        "class A: XCTestCase {\n  let s = #\"\"\"\n  body /* open\n  \"\"\"#\n  func testAfter6() {}\n}\n")})
    check("②Swift #\"\"\"", "testAfter6" in s, repr(s))
    c = _fs_discover("csharp-xunit", {"App.Tests/A.cs": (
        "public class A {\n  string s = @\"line1\n  /* open\n  line3\";\n  [Fact]\n  public void After8() { }\n}\n")})
    check("③C# @\"", "After8" in c, repr(c))
    d = _fs_discover("dart", {"test/a_test.dart": "void main() {\n  var s = '''\n  x /* y\n  ''';\n  test('after dart', () {});\n}\n"})
    check("④Dart '''", "after dart" in d, repr(d))


def t_guard_kill_collision_cli():
    """[S71] guard kill 實跑:配方綁的名字會撞名 → 那條配方不跑、verdict error、原因講撞名(不只看原始碼有沒有呼叫)。
    應抓到的錯:guard kill 的撞名分支關掉 → ①紅。"""
    import json as _j, subprocess as sp
    root = Path(tempfile.mkdtemp(prefix="gctl-fskill-"))
    def g(*a):
        sp.run(["git", "-C", str(root), *a], capture_output=True, text=True)
    g("init", "-q")
    g("config", "user.email", "t@t.t")
    g("config", "user.name", "t")
    _fs_write(root, "prod.js", "const LIMIT = 5\n")
    _fs_write(root, "src/a.test.ts", "it('登入', () => {})\nit('登入後 看得到訂單', () => {})\n")
    _fs_write(root, ".lumos/config.json", _j.dumps({"test_profile": "node-jest", "test": {"run_cmd": "echo 'Tests: 1 passed' {method}"}}))
    v = root / "docs" / "kg-knowledge"
    (v / "Systems").mkdir(parents=True)
    (v / "MOC").mkdir()
    (v / "MOC" / "i.md").write_text("---\ntype: moc\n---\n", encoding="utf-8")
    (v / "Systems" / "Limit.md").write_text(
        "---\ntype: system\nstatus: done\nsummary: |-\n  KEY:★INVARIANT★ 上限恆為5 [test:登入]\n---\n# Limit\n", encoding="utf-8")
    g("add", "-A")
    g("commit", "-qm", "init")
    r = _kr_lum(root, v, "guard", "kill-add", "Systems/Limit", "上限恆為5", "--file", "prod.js",
                "--old", "LIMIT = 5", "--new", "LIMIT = 99", "--test", "登入")
    g("add", "-A")
    g("commit", "-qm", "recipe")
    r = _kr_lum(root, v, "guard", "kill", "Systems/Limit", "--json")
    try:
        data = _j.loads(r.stdout)
        rows = data.get("results") if isinstance(data, dict) else data
    except ValueError:
        rows = []
    check("①撞名的配方:verdict error、原因講撞名", bool(rows) and rows[0].get("verdict") == "error"
          and "撞名" in str(rows[0].get("detail")), r.stdout[-800:] + r.stderr[-400:])


def t_guard_settle_name_checks_cli():
    """[S72] guard settle 實跑:不合法的名字 rc 2、守衛紀錄不動;前後空白去掉後寫進 [test:]。
    應抓到的錯:settle 不走共用名稱檢查 → ①②紅。"""
    v = mkvault()
    write(v, "Systems/Pay.md", "type: system\nstatus: doing\nsummary: |-\n  FLOW:a", body="# Pay\n")
    write(v, "Projects/退款_計劃.md", "type: project\nstatus: doing", body="# 退款\n")
    _gp(v, "guard", "plan", "Systems/Pay", "大額退費要人工核可", "--plan", "Projects/退款_計劃", "--phase", "Phase 4",
        "--due", "2099-12-31", "--why", "下游介面還沒定案", "--owner", "enzo")
    gn = next(iter((v / "Verification").glob("*.md")))
    before = gn.read_text(encoding="utf-8")
    r = run(v, "guard", "settle", "Verification/" + gn.stem, "--test", "有 [括號]")
    check("①不合法名字 → rc 2、守衛紀錄不動", r.returncode == 2 and gn.read_text(encoding="utf-8") == before, r.stderr)
    r2 = run(v, "guard", "settle", "Verification/" + gn.stem, "--test", "  退費 要人工核可  ")
    pay = (v / "Systems" / "Pay.md").read_text(encoding="utf-8")
    check("②前後空白去掉後寫進 [test:]", r2.returncode == 0 and "[test:退費 要人工核可]" in pay, r2.stderr + pay)


def t_bind_name_problem_pass_and_fullwidth():
    """[S73] 寫入端跟讀取端同一套:多平台寫成 web:下單 停用(已定義前綴)→ 放行;全形冒號 API：逾時(讀取端整串當名稱)→ 放行;
    API: 逾時(半形、長得像平台名、未定義)→ 擋。應抓到的錯:「明寫前綴」判斷恆假 → ①紅;冒號一律擋 → ②紅。"""
    m = _load_lumos_inproc()
    root, _vault = _fs_bind_vault({"default_platform": "web", "platforms": {"web": {"profile": "node-jest", "root": "web"}}})
    check("①web:下單 停用 → 放行", m._bind_name_problem(root, "web:下單 停用", None)[1] is None, "")
    check("②API：逾時(全形)→ 放行", m._bind_name_problem(root, "API：逾時 顯示重試", None)[1] is None, "")
    check("③API: 逾時 → 擋", m._bind_name_problem(root, "API: 逾時", None)[1] is not None, "")


def t_clause_visible_linear():
    """[S74] 條款行看得見的字:4 萬字、全是沒收尾的 [test:(或反引號包住的)也在 1 秒內(舊版平方級要 4.5 秒以上)。
    應抓到的錯:每個 [test: 各自掃到行尾 → ①紅。"""
    import time as _t
    m = _load_lumos_inproc()
    for label, line in (("沒收尾", "[S1] " + "[test:x " * 5000), ("反引號", "[S1] " + "`[test:x` " * 4000)):
        t0 = _t.monotonic()
        m._clause_visible(line)
        secs = _t.monotonic() - t0
        check(f"①{label}:< 1 秒", secs < 1.0, f"{secs:.2f}s")


def t_anchor_hint_scans_once():
    """[S75] 懸空綁定的檔名錨提示:同一個平台的「名字 → 檔」對照只掃一次(原本每條懸空重掃整個 repo)。
    應抓到的錯:不快取 → ①紅。"""
    m = _load_lumos_inproc()
    root = Path(tempfile.mkdtemp(prefix="gctl-fshint-"))
    _fs_write(root, "e2e/a.e2e.ts", "test('loginWorks', async () => {})\n")
    pentry = {"profile": dict(m.TEST_PROFILES["playwright"]), "root": root, "profile_name": "playwright"}
    calls = []
    orig = m._walk_test_files
    def counting(*a, **k):
        calls.append(1)
        return orig(*a, **k)
    m._walk_test_files = counting
    try:
        m._ANCHOR_MAP_CACHE.clear()
        hints = [m._anchor_migration_hint(pentry, n) for n in ("loginWorks", "nope1", "nope2")]
    finally:
        m._walk_test_files = orig
    check("①三條懸空只掃一次", len(calls) == 1, f"{len(calls)}")
    check("②提示照舊講檔名錨", "file_name_match" in hints[0] and hints[1] == "", repr(hints))


def t_test_name_rule_text_complete():
    """[S76] 擋下訊息的白話規則收成一句,講齊 200 字與 Windows 那幾個字元。應抓到的錯:常數漏寫 → ①紅。"""
    m = _load_lumos_inproc()
    s = m._TEST_NAME_RULE_ZH
    check("①講到 200 字、Windows 與每個字元", "200" in s and "Windows" in s and all(c in s for c in m._WIN_CMD_SPECIAL), s)


# ── 測試名收自由字串 代碼審 r3 的修正 ──

def t_name_collision_across_same_file_only():
    """[S77] describe 加測試的拼名只在同一支檔裡配對:a 檔 describe('login'){test('form shows')}、b 檔 test('page loads') 與
    test('login page loads') → 綁 login page loads 不算撞名;同一支檔裡才算。用真檔案經 _raw_test_titles 跑。
    應抓到的錯:拼名不看檔 → ①紅。"""
    m = _load_lumos_inproc()
    for prof in ("playwright", "node-jest"):
        ext = "spec.ts" if prof == "playwright" else "test.ts"
        root = Path(tempfile.mkdtemp(prefix="gctl-fsacross-"))
        _fs_write(root, f"e2e/a.{ext}", "test.describe('login', () => {\n  test('form shows', async () => {})\n})\n")
        _fs_write(root, f"e2e/b.{ext}", "test('page loads', async () => {})\ntest('login page loads', async () => {})\n")
        pentry = {"profile": dict(m.TEST_PROFILES[prof]), "root": root, "profile_name": prof}
        check(f"①[{prof}] 不同檔不拼 → 不算撞名", m._name_collision_reason("login page loads", pentry, root, {}) is None, "")
        _fs_write(root, f"e2e/c.{ext}", "test.describe('login', () => {\n  test('page loads', async () => {})\n})\n")
        why = m._name_collision_reason("login page loads", pentry, root, {})
        check(f"②[{prof}] 同一支檔裡 describe 加測試拼得出 → 算撞名", bool(why) and "login > page loads" in why, str(why))


def t_name_collision_uses_real_filter():
    """[S78] 撞名一律用執行器實際會用的篩選式去比每個標題(regex_tail 就拿 \\s<跳脫後>(?:\\s@\\S+)*$ 對「 標題」search,不分大小寫),
    不先剝標題 tag 再字面比。應抓到的錯:改回先剝 tag → ①②紅;describe 結尾不看整字邊界 → ③紅。"""
    m = _load_lumos_inproc()
    f = m._name_filter_collisions
    check("①login @smoke 對 login @smoke @slow → 撞名",
          f("login @smoke", [("test", "login @smoke"), ("test", "login @smoke @slow")], "regex_tail") == ["login @smoke @slow"], "")
    check("②login @smoke 對 x login @smoke → 撞名",
          f("login @smoke", [("test", "login @smoke"), ("test", "x login @smoke")], "regex_tail") == ["x login @smoke"], "")
    check("③describe XFoo 加 test Bar 對 Foo Bar → 不算(-g 比不中 … XFoo Bar)",
          f("Foo Bar", [("group", "XFoo"), ("test", "Bar"), ("test", "Foo Bar")], "regex_tail") == [], "")
    check("④describe Foo 加 test Bar 對 Foo Bar → 算", f("Foo Bar", [("group", "Foo"), ("test", "Bar"), ("test", "Foo Bar")], "regex_tail")
          == ["Foo > Bar"], "")
    check("⑤relogin 對 login → 不算;LOGIN 對 login → 算(不分大小寫)",
          f("login", [("test", "login"), ("test", "relogin"), ("test", "a LOGIN")], "regex_tail") == ["a LOGIN"], "")


def t_name_collision_scales():
    """[S79] 撞名判定每個平台的標題預處理只做一次:1000 個綁定名走正式的快取路徑 _name_collision_reason(regex_tail、22000 個標題),
    標題索引只建 1 次、每種串接只算一次(之後每次拿回同一份);牆上時間 60 秒只當安全網(判綠紀錄限本分支 S3,原本量 15 秒在 CI 上時好時壞)。
    應抓到的錯:每個名字重建索引、或串接不快取每次重做 → 次數紅。抓不到:只慢不重做的退步(例如查詢退化成逐筆掃描),留給代碼審。"""
    import time as _t
    m = _load_lumos_inproc()
    titles = [("test", f"case {i} shows result @smoke", f"case {i} shows result @smoke", f"f{i % 50}") for i in range(20000)]
    titles += [("group", f"group {i}", f"group {i}", f"f{i % 50}") for i in range(2000)]
    real_idx, real_titles = m._TitleIndex, m._raw_test_titles
    built, joined = [], {}

    class Counting(real_idx):
        def __init__(self, ts):
            built.append(1)
            super().__init__(ts)

        def _join(self, kind, fold):
            got = super()._join(kind, fold)
            first = joined.setdefault((kind, fold), [got, 0])   # 留住第一份(物件活著,位址不會被重用),之後每次比是不是同一個物件
            if got is not first[0]:
                first[1] += 1
            return got
    prof = "playwright"
    pentry = {"profile": dict(m.TEST_PROFILES[prof], name_filter="regex_tail"), "root": "/nonexistent", "profile_name": prof}
    cache = {}
    try:
        m._TitleIndex = Counting
        m._raw_test_titles = lambda *_a, **_k: titles
        t0 = _t.monotonic()
        for i in range(1000):
            m._name_collision_reason(f"case {i} shows result", pentry, "/nonexistent", cache)
        secs = _t.monotonic() - t0
    finally:
        m._TitleIndex, m._raw_test_titles = real_idx, real_titles
    check("★前置★ 有走到撞名判定(索引至少建了一次、串接過)", built and joined, (built, joined))
    check("①標題索引只建 1 次", len(built) == 1, len(built))
    check("②每種串接只算一次:每次拿回同一份", all(v[1] == 0 for v in joined.values()), {k: v[1] for k, v in joined.items()})
    check("③安全網:60 秒內", secs < 60.0, f"{secs:.1f}s")


def t_run_cmd_windows_quoting():
    """[S80] Windows 上 {method} 跟 {python} 用同一套雙引號寫法(list2cmdline),不用 shlex 的單引號(cmd.exe 不認單引號)。
    應抓到的錯:Windows 照用 shlex.quote → ①紅。"""
    m = _load_lumos_inproc()
    old = m._IS_WIN
    try:
        m._IS_WIN = True
        got = m._run_cmd_expand("npx playwright test -g {method}", "a b", name_filter="regex_tail")
        check("①沒有單引號、整個名字包在雙引號裡", "'" not in got and got == 'npx playwright test -g "\\sa b(?:\\s@\\S+)*$"', got)
        got2 = m._run_cmd_expand("npx jest -t {method}", "x", name_filter="regex")
        check("②沒空白的名字不加引號(同 list2cmdline)", got2 == "npx jest -t x", got2)
    finally:
        m._IS_WIN = old


def t_run_cmd_method_inside_template_quotes():
    """{method} 在樣板裡已經包在引號中(init 骨架 `--tests '*{method}'`)時,測試名照那層引號的規矩跳脫、不再另包一層:
    殼層切出來的那一個參數要剛好是 `*<名字>`。含空白的 Kotlin 反引號測試名在真實專案很常見(2026-12-13 CompassKiosk 試用)。
    應抓到的錯:照舊一律 shlex.quote → 單引號互相抵消、名字落在引號外被拆成好幾段 → ①紅;單引號裡沒處理名字自帶的單引號 → ②紅;
    雙引號裡沒跳脫 $ ` \\ " → ③紅;樣板沒包引號時改壞成不加引號 → ④紅;合併指令那條路沒跟上 → ⑤紅。"""
    import shlex as _sh
    m = _load_lumos_inproc()
    old = m._IS_WIN
    try:
        m._IS_WIN = False
        names = ["兩項都有就組成 base 加店號參數", "it's ok", 'a $HOME `x` "q" \\ b', "t_plain"]
        def arg_after_tests(cmd):
            # 判準用真的 /bin/sh 切參數(shlex 在雙引號裡不照殼層處理 \$ 這類跳脫),印成 NUL 分隔
            pre = "./gradlew :app:testDebugUnitTest"
            assert cmd.startswith(pre), cmd
            out = subprocess.run(["/bin/sh", "-c", "printf '%s\\0'" + cmd[len(pre):]], capture_output=True).stdout
            parts = out.decode("utf-8").split("\0")[:-1]
            i = parts.index("--tests")
            return parts[i + 1:]
        for nm in names:
            got = m._run_cmd_expand("./gradlew :app:testDebugUnitTest --tests '*{method}'", nm)
            check(f"①②單引號樣板 {nm!r} 切成一個參數", arg_after_tests(got) == ["*" + nm], got)
            got = m._run_cmd_expand('./gradlew :app:testDebugUnitTest --tests "*{method}"', nm)
            check(f"③雙引號樣板 {nm!r} 切成一個參數", arg_after_tests(got) == ["*" + nm], got)
            got = m._run_cmd_expand("./gradlew :app:testDebugUnitTest --tests {method}", nm)
            check(f"④沒包引號的樣板 {nm!r} 切成一個參數", arg_after_tests(got) == [nm], got)
            got = m._run_cmd_expand("./gradlew :app:testDebugUnitTest --tests '*'{method}", nm)
            check(f"④星號自己包引號的樣板 {nm!r} 切成一個參數", arg_after_tests(got) == ["*" + nm], got)
        check("既有字面:沒空白的識別字名照舊", m._run_cmd_expand("x --tests '*{method}'", "aCase") == "x --tests '*aCase'", "")
        for tpl, nm, want in [("printf '%s\\0' \\{method}", "a b", "\\a b"), ("printf '%s\\0' \"\\{method}\"", '"|', '\\"|'),
                              ("printf '%s\\0' '\\{method}'", "a b", "\\a b"),
                              ("printf '%s\\0' \\' '*{method}'", "a b", None), ("printf '%s\\0' \\\" \"*{method}\"", "a b", None)]:
            got = m._run_cmd_expand(tpl, nm)
            out = subprocess.run(["/bin/sh", "-c", got], capture_output=True, text=True)
            args = out.stdout.split("\0")[:-1]
            exp = [want] if want is not None else [tpl.split()[2][1], "*" + nm]
            check(f"⑥反斜線緊接佔位符當字面反斜線、反斜線跳脫引號不改引號狀態:{tpl} / {nm!r}", args == exp, got + " → " + repr(out.stdout) + out.stderr[-120:])
        _exe = m.sys.executable
        try:
            m.sys.executable = "/opt/my py/python3"
            got = m._run_cmd_expand("printf '%s\\0' '{python}' \"{python}\" {python}", None)
        finally:
            m.sys.executable = _exe
        out = subprocess.run(["/bin/sh", "-c", got], capture_output=True, text=True)
        check("⑦{python} 在樣板引號裡也照引號狀態跳脫:含空白的路徑三種寫法都是一個參數",
              out.stdout.split("\0")[:-1] == ["/opt/my py/python3"] * 3, got + " → " + repr(out.stdout))
        tmpl = "./gradlew :app:testDebugUnitTest --tests '*{method}'"
        shape = m._choice_merge_shape(tmpl)
        check("⑤合併指令認得樣板", shape is not None, repr(shape))
        if shape is not None:
            got = m._choice_merge_cmd(tmpl, shape, ["b 兩項", "a it's"], "ident")
            parts = _sh.split(got)
            check("⑤合併指令每支名字各是一個參數", [parts[i + 1] for i, p in enumerate(parts) if p == "--tests"] == ["*a it's", "*b 兩項"], got)
    finally:
        m._IS_WIN = old


def t_comment_strip_multiline_memory():
    """[S81] 多行字串分支不推重複狀態:8MB 的三個雙引號字串裡塞滿孤立雙引號(內嵌 JSON)、C# 逐字字串塞滿兩個雙引號、
    Dart 三個單引號塞滿孤立單引號,各自額外記憶體 < 100MB(群組加星號的寫法要 350MB 以上)。Windows 沒有 resource,不量。
    應抓到的錯:多行字串分支改回群組加星號 → ①紅。"""
    if sys.platform == "win32":
        raise _SrcOnly("Windows 沒有 resource 模組量最大常駐記憶體(這條只在 POSIX 量)")
    cases = {"三個雙引號": "'val s = \"\"\"' + '{\"k\":\"v\"}\\n' * 800000",
             "C# 逐字": "'string s = @\"' + 'a\"\"b\\n' * 1600000 + '\";'",
             "三個單引號": "\"var s = '''\" + \"it's ok\\n\" * 1000000"}
    for label, expr in cases.items():
        code = ("import importlib.machinery as M, importlib.util as U, resource, sys, time\n"
                "l = M.SourceFileLoader('lm', sys.argv[1]); s = U.spec_from_loader('lm', l); m = U.module_from_spec(s); l.exec_module(m)\n"
                f"txt = {expr}\n"
                "r0 = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss; t0 = time.monotonic()\n"
                "m._strip_test_comments(txt, 'c-style')\n"
                "print(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss - r0, time.monotonic() - t0)\n")
        r = subprocess.run([sys.executable, "-c", code, GRAPHCTL], capture_output=True, text=True, timeout=120)
        try:
            grow, secs = r.stdout.split()
            grow = int(grow) * (1 if sys.platform == "darwin" else 1024)
            secs = float(secs)
        except ValueError:
            grow, secs = None, None
        check(f"①[{label}] 額外記憶體 < 100MB、< 2 秒", grow is not None and grow < 100 * 1024 * 1024 and secs < 2.0,
              f"{(grow or 0) / 1e6:.0f}MB {secs}s {r.stderr[-300:]}")


def t_name_messages_use_rule_text():
    """[S82] 規格閘與推送前合約測試閘的壞名訊息、修正關卡的 tests-exist 訊息都帶 _TEST_NAME_RULE_ZH;白話裡的 200 與 Windows 字元
    由 _TEST_NAME_MAX、_WIN_CMD_SPECIAL 組出。應抓到的錯:壞名訊息照舊只寫「不合法」→ ①紅;常數改了白話沒跟 → ②紅。"""
    import inspect
    m = _load_lumos_inproc()
    res, _ = m._run_bound_tests(Path(tempfile.mkdtemp(prefix="gctl-fsmsg-")), [("S1", "csharp-xunit", "a[b", "bad-name")])
    check("①推送前閘的壞名原因帶規則白話", res and m._TEST_NAME_RULE_ZH in res[0][4], repr(res))
    check("②白話跟常數連動", str(m._TEST_NAME_MAX) in m._TEST_NAME_RULE_ZH
          and " ".join(m._WIN_CMD_SPECIAL) in m._TEST_NAME_RULE_ZH, m._TEST_NAME_RULE_ZH)
    check("③修正關卡 tests-exist 的壞名訊息帶規則白話(結構檢查,補 ①)",
          "_TEST_NAME_RULE_ZH" in inspect.getsource(m.cmd_loop_fix_check), "")


# ── 記帳與迴圈工具小修(Projects/記帳與迴圈工具小修_計劃):輪次一條規則、集合 none、regression-set 只收代碼審、
#    表態證據型別、留痕提醒、pitfalls 分級要派誰、拆包文字、資安與順序提示 ──
def _rf_fix(prefix):
    """臨時 git 專案 + 一份已正規化的 minor 席報告。回 (root, vault, 快照, 報告)。"""
    root, v, rr, snap = _mr_project(prefix)
    rpt = _mr_files(rr, "rf", A=("minor",))["A"]
    return root, v, snap, rpt


def _rf_rec(v, lid, rpt, snap, *extra, rnd=None, auditor="正確性-sonnet", sev="minor"):
    args = ["canary", "record", "none", "--loop", lid, "--auditor", auditor, "--severity", sev,
            "--report", str(rpt), "--snapshot", str(snap)]
    if rnd:
        args += ["--round", rnd]
    return run(v, *args, *extra)


def _rf_row(root, **row):
    """直接往帳裡追加一列(造舊帳形狀用;現行寫側已產不出的形狀才這樣造)。"""
    import json as _j
    base = {"ts": "2026-10-01T12:00:00+08:00", "kind": "none", "auditor": "舊席-sonnet", "token": "T-" + _j.dumps(row)[:12], "note": ""}
    base.update(row)
    with open(root / "docs" / ".canary-log.jsonl", "a", encoding="utf-8") as f:
        f.write(_j.dumps(base, ensure_ascii=False) + "\n")


def _rf_carrier_args(fset="a1", rnd="r1"):
    return ["--round", rnd, "--findings-set", fset, "--folded-set", fset, "--accepted-set", "", "--refuted-set", "none"]


def t_canary_record_round_format_mix_needs_round():
    """[記帳與迴圈工具小修 S5] 既有都帶輪次、這筆不帶 → rc2、帳本不變,訊息講既有帶輪次與補上 --round。
    判準來源:計劃 d1(寫進去會讓迴圈混用就擋)。抓的錯:寫側不檢查,混用帳寫進去之後 loop next 與處置閘整個判不了。"""
    import shutil as _sh
    root, v, snap, rpt = _rf_fix("gctl-rf5-")
    try:
        check("S5 前置:第一筆帶輪次寫得進", _rf_rec(v, "code-rf5", rpt, snap, "--tier", "standard", rnd="r1").returncode == 0)
        n0 = _mr_ledger_n(root)
        r = _rf_rec(v, "code-rf5", rpt, snap, auditor="架構對齊-sonnet")
        check("S5 不帶 --round:rc2 且帳本不變", r.returncode == 2 and _mr_ledger_n(root) == n0, r.stderr[-400:])
        check("S5 訊息講既有 1 筆都帶輪次、這筆不帶,下一步補上 --round",
              "1 筆裡 1 筆帶輪次" in r.stderr and "這筆不帶" in r.stderr and "補上 --round" in r.stderr, r.stderr[-400:])
        r = _rf_rec(v, "code-rf5", rpt, snap, auditor="架構對齊-sonnet", rnd="r1")
        check("S5 對照:補上 --round 就寫得進", r.returncode == 0, r.stderr[-300:])
    finally:
        _sh.rmtree(root, ignore_errors=True)
    print("  ✓ t_canary_record_round_format_mix_needs_round")


def t_canary_record_round_check_runs_without_round():
    """[記帳與迴圈工具小修 S6] 輪次檢查不得依賴這筆帶 --round(「載體最後記」那段只有帶 --round 才進)。
    既有列是帶輪次的設計審、沒有定錨分級,這筆不帶 --tier 也不帶 --round → 只有輪次檢查會擋(其他守衛都放行),理由要是輪次。"""
    import shutil as _sh
    root, v, snap, rpt = _rf_fix("gctl-rf6-")
    try:
        _rf_row(root, loop="prose-rf6", round="r1", severity="minor")
        n0 = _mr_ledger_n(root)
        r = _rf_rec(v, "prose-rf6", rpt, snap)
        check("S6 不帶 --round、也不碰載體最後記:rc2 且帳本不變", r.returncode == 2 and _mr_ledger_n(root) == n0, r.stderr[-400:])
        check("S6 擋下理由是輪次混用(不是別道守衛代打)", "有的帶" in r.stderr and "--round" in r.stderr and "載體最後記" not in r.stderr, r.stderr[-400:])
    finally:
        _sh.rmtree(root, ignore_errors=True)
    print("  ✓ t_canary_record_round_check_runs_without_round")


def t_canary_record_blocks_round_format_mix_reverse():
    """[記帳與迴圈工具小修 S7] 既有都不帶輪次(舊循序)、這筆是一般席卻帶 --round → rc2,下一步「拿掉 --round」。"""
    import shutil as _sh
    root, v, snap, rpt = _rf_fix("gctl-rf7-")
    try:
        _rf_row(root, loop="code-rf7", tier="standard", severity="minor")
        n0 = _mr_ledger_n(root)
        r = _rf_rec(v, "code-rf7", rpt, snap, rnd="r1")
        check("S7 帶 --round:rc2 且帳本不變", r.returncode == 2 and _mr_ledger_n(root) == n0, r.stderr[-400:])
        check("S7 下一步是拿掉 --round", "拿掉 --round" in r.stderr and "換新編號" not in r.stderr, r.stderr[-400:])
        r = _rf_rec(v, "code-rf7", rpt, snap)
        check("S7 對照:舊循序迴圈照舊不帶輪次寫得進(S2 相容)", r.returncode == 0, r.stderr[-300:])
    finally:
        _sh.rmtree(root, ignore_errors=True)
    print("  ✓ t_canary_record_blocks_round_format_mix_reverse")


def t_canary_record_round_mix_disposal_says_renumber():
    """[記帳與迴圈工具小修 S8] 既有都不帶輪次、這筆是處置帳(必帶 --round)→ rc2,下一步換新編號,不叫人拿掉 --round(拿掉會被「處置帳必綁輪次」擋,兩邊來回)。"""
    import shutil as _sh
    root, v, snap, rpt = _rf_fix("gctl-rf8-")
    try:
        _rf_row(root, loop="code-rf8", tier="standard", severity="minor")
        n0 = _mr_ledger_n(root)
        r = _rf_rec(v, "code-rf8", rpt, snap, *_rf_carrier_args(), auditor="載體-sonnet")
        check("S8 處置帳寫進全無輪次的迴圈:rc2 且帳本不變", r.returncode == 2 and _mr_ledger_n(root) == n0, r.stderr[-400:])
        check("S8 下一步是換新編號,不叫人拿掉 --round", "換新編號" in r.stderr and "拿掉 --round" not in r.stderr, r.stderr[-400:])
    finally:
        _sh.rmtree(root, ignore_errors=True)
    print("  ✓ t_canary_record_round_mix_disposal_says_renumber")


def t_canary_record_round_check_bad_ledger_blocks():
    """[記帳與迴圈工具小修 S9] 這個編號有一列輪次不是字串(帳讀不懂)→ rc2,不照零筆處理(照零筆會把這筆當第一筆放行)。"""
    import shutil as _sh
    root, v, snap, rpt = _rf_fix("gctl-rf9-")
    try:
        _rf_row(root, loop="code-rf9", round=5, severity="minor")
        n0 = _mr_ledger_n(root)
        r = _rf_rec(v, "code-rf9", rpt, snap, "--tier", "standard", rnd="r1")
        check("S9 帳壞:rc2 且帳本不變", r.returncode == 2 and _mr_ledger_n(root) == n0, r.stderr[-400:])
        check("S9 訊息講帳讀不懂、要先修那一行", "讀不懂" in r.stderr and "修好" in r.stderr, r.stderr[-400:])
        r = _rf_rec(v, "code-rf9-ok", rpt, snap, "--tier", "standard", rnd="r1")
        check("S9 對照:別的編號不受影響", r.returncode == 0, r.stderr[-300:])
        check("S9 這個編號自己壞:訊息講這個審查編號", "這個審查編號" in _rf_rec(v, "code-rf9", rpt, snap, "--tier", "standard", rnd="r1").stderr)
        led = root / "docs" / ".canary-log.jsonl"
        with open(led, "ab") as f:
            f.write(b"\xff\xfe junk\n")
        b0 = led.read_bytes()
        r = _rf_rec(v, "code-rf9-new", rpt, snap, "--tier", "standard", rnd="r1")
        check("S9 整本帳不是 UTF-8:照擋、帳本不變", r.returncode == 2 and led.read_bytes() == b0, r.stderr[-300:])
        check("S9 整本帳壞:訊息講審查帳讀不懂(整本),不說成這個審查編號", "審查帳讀不懂" in r.stderr and "這個審查編號" not in r.stderr, r.stderr[-300:])
    finally:
        _sh.rmtree(root, ignore_errors=True)
    print("  ✓ t_canary_record_round_check_bad_ledger_blocks")


def t_canary_record_first_row_needs_round():
    """[記帳與迴圈工具小修 S10] 零筆、--tier standard 或 high 卻沒帶 --round → rc2,訊息含 --round r1 的示意指令(F23 的原始事故形狀)。"""
    import shutil as _sh
    root, v, snap, rpt = _rf_fix("gctl-rf10-")
    try:
        for t, lid in (("standard", "code-rf10s"), ("high", "code-rf10h"), ("standard", "prose-rf10")):
            n0 = _mr_ledger_n(root)
            r = _rf_rec(v, lid, rpt, snap, "--tier", t)
            check(f"S10 {lid} 第一筆 --tier {t} 不帶輪次:rc2 且帳本不變", r.returncode == 2 and _mr_ledger_n(root) == n0, r.stderr[-400:])
            check(f"S10 {lid} 訊息含 --round r1 與分級", "--round r1" in r.stderr and t in r.stderr, r.stderr[-400:])
        n0 = _mr_ledger_n(root)
        r = _rf_rec(v, "code-rf10w", rpt, snap, "--tier", "standard", rnd="  ")
        check("S10 --round 純空白當沒帶:rc2、帳本不變(代碼審 r1 邊界 4)", r.returncode == 2 and _mr_ledger_n(root) == n0 and "--round r1" in r.stderr, r.stderr[-300:])
        r = _rf_rec(v, "code-rf10\x1b[2J\nx", rpt, snap, "--tier", "standard")
        check("S10 編號帶 ESC 與換行:訊息裡的範例指令過 _esc_clean", r.returncode == 2 and "\x1b" not in r.stderr, repr(r.stderr[-200:]))
        r = _rf_rec(v, "code-rf10s", rpt, snap, "--tier", "standard", rnd="r1")
        check("S10 對照:補上 --round r1 就寫得進", r.returncode == 0, r.stderr[-300:])
    finally:
        _sh.rmtree(root, ignore_errors=True)
    print("  ✓ t_canary_record_first_row_needs_round")


def t_canary_record_light_first_row_any_format():
    """[記帳與迴圈工具小修 S11] light 不規定第一筆格式:帶不帶 --round 都寫得進(light 代碼審有發現時載體必帶輪次;待決問題 Q1)。"""
    import shutil as _sh
    root, v, snap, rpt = _rf_fix("gctl-rf11-")
    try:
        r1 = _rf_rec(v, "code-rf11a", rpt, snap, "--tier", "light")
        r2 = _rf_rec(v, "code-rf11b", rpt, snap, "--tier", "light", rnd="r1")
        check("S11 light 第一筆不帶輪次寫得進", r1.returncode == 0, r1.stderr[-300:])
        check("S11 light 第一筆帶輪次寫得進", r2.returncode == 0, r2.stderr[-300:])
    finally:
        _sh.rmtree(root, ignore_errors=True)
    print("  ✓ t_canary_record_light_first_row_any_format")


def t_canary_record_unanchored_tier_from_this_row():
    """[記帳與迴圈工具小修 S12] 既有列沒定錨(舊設計審,全無輪次無分級),這筆 --tier standard 不帶 --round → rc2(有效分級取這筆)。
    代碼審的舊循序迴圈補 --tier standard 是相容格(t_seq_code_std_anchor),不擋。"""
    import shutil as _sh
    root, v, snap, rpt = _rf_fix("gctl-rf12-")
    try:
        _rf_row(root, loop="prose-rf12", severity="minor")
        n0 = _mr_ledger_n(root)
        r = _rf_rec(v, "prose-rf12", rpt, snap, "--tier", "standard")
        check("S12 沒定錨的舊設計審補 --tier standard 不帶輪次:rc2", r.returncode == 2 and _mr_ledger_n(root) == n0, r.stderr[-400:])
        check("S12 訊息講這個編號還沒定分級", "還沒定分級" in r.stderr, r.stderr[-400:])
        check("S12 既有都不帶輪次:下一步是換新編號,不叫人補上輪次(補了會被混用擋,代碼審 r1 正確性 1)",
              "換新編號" in r.stderr and "接下來:補上輪次" not in r.stderr, r.stderr[-400:])
        _rf_row(root, loop="code-rf12", severity="minor")
        r = _rf_rec(v, "code-rf12", rpt, snap, "--tier", "standard")
        check("S12 對照:舊循序代碼審補 --tier standard 照舊寫得進", r.returncode == 0, r.stderr[-300:])
    finally:
        _sh.rmtree(root, ignore_errors=True)
    print("  ✓ t_canary_record_unanchored_tier_from_this_row")


def t_canary_record_code_first_row_without_tier():
    """[記帳與迴圈工具小修 S13] code- 第一筆沒帶 --tier 也沒帶 --round → rc2;設計審同形狀照舊寫得進(舊制 legacy,不溯及)。"""
    import shutil as _sh
    root, v, snap, rpt = _rf_fix("gctl-rf13-")
    try:
        n0 = _mr_ledger_n(root)
        r = _rf_rec(v, "code-rf13", rpt, snap)
        check("S13 code- 第一筆不帶 tier 與輪次:rc2 且帳本不變", r.returncode == 2 and _mr_ledger_n(root) == n0, r.stderr[-400:])
        check("S13 訊息講第一筆要帶 --tier 與 --round", "--tier" in r.stderr and "--round" in r.stderr and "第一筆" in r.stderr, r.stderr[-400:])
        r = _rf_rec(v, "prose-rf13", rpt, snap)
        check("S13 對照:設計審同形狀寫得進", r.returncode == 0, r.stderr[-300:])
    finally:
        _sh.rmtree(root, ignore_errors=True)
    print("  ✓ t_canary_record_code_first_row_without_tier")


def t_canary_record_outcome_exempt_round_format():
    """[記帳與迴圈工具小修 S14] 結局帳(--outcome,結構上不能帶 --round)寫進每筆帶輪次的迴圈 → 照舊寫得進。"""
    import shutil as _sh
    root, v, snap, rpt = _rf_fix("gctl-rf14-")
    try:
        check("S14 前置:帶輪次的審查席", _rf_rec(v, "code-rf14", rpt, snap, "--tier", "standard", rnd="r1").returncode == 0)
        r = run(v, "canary", "record", "none", "--loop", "code-rf14", "--auditor", "auto", "--outcome", "converged")
        check("S14 結局帳寫得進", r.returncode == 0, r.stderr[-300:])
        # 代碼審 r1 通才 1(major):結局帳寫進去之後迴圈不能卡死——讀側判混用一律不算結局帳列
        rn = run(v, "loop", "next", "code-rf14", "--spec", str(snap), "--repo", str(root))
        check("S14 結局帳之後 loop next 照常吐狀態(正向:有「現在狀態」、rc1),不判混用", rn.returncode == 1 and "現在狀態" in rn.stdout and "有的帶輪次" not in rn.stderr, rn.stdout[-200:] + rn.stderr[-300:])
        rd = run(v, "loop", "status", "code-rf14", "--disposal", "--spec", str(snap), "--repo", str(root))
        check("S14 結局帳之後處置閘照常逐步判(正向:印出 [disposal] 各步),不判混用", "[disposal]" in rd.stdout and "有的帶輪次" not in rd.stderr and "分不出哪輪" not in rd.stderr, rd.stdout[-200:] + rd.stderr[-300:])
        rp = run(v, "loop", "status", "code-rf14", "--gate", "--panel")
        check("S14 結局帳之後 --panel 不判有記錄沒帶輪次", "現在有記錄沒帶" not in rp.stderr, rp.stderr[-300:])
        r2 = _rf_rec(v, "code-rf14", rpt, snap, rnd="r2", auditor="架構對齊-sonnet")
        check("S14 結局帳之後再記 --round r2 照常寫得進", r2.returncode == 0, r2.stderr[-300:])
    finally:
        _sh.rmtree(root, ignore_errors=True)
    print("  ✓ t_canary_record_outcome_exempt_round_format")


def t_canary_record_round_ignores_outcome_rows():
    """[記帳與迴圈工具小修 S15] 既有列只有結局帳(結構上不帶輪次),這筆帶 --round → 照常寫得進:判混用一律不算結局帳列
    (代碼審 r1 通才 1 之後的裁定;原版把結局帳算成不帶輪次,寫完結局帳整個迴圈就判不了)。"""
    import shutil as _sh
    root, v, snap, rpt = _rf_fix("gctl-rf15-")
    try:
        r = run(v, "canary", "record", "none", "--loop", "code-rf15", "--auditor", "auto", "--outcome", "skipped")
        check("S15 前置:結局帳先寫進", r.returncode == 0, r.stderr[-300:])
        r = _rf_rec(v, "code-rf15", rpt, snap, "--tier", "standard", rnd="r1")
        check("S15 結局帳之後記帶輪次的帳照常寫得進", r.returncode == 0, r.stderr[-400:])
        r = _rf_rec(v, "code-rf15", rpt, snap, auditor="架構對齊-sonnet")
        check("S15 對照:之後不帶輪次的審查帳照樣被混用擋,筆數不算結局帳", r.returncode == 2 and "1 筆裡 1 筆帶輪次" in r.stderr and "結局帳" not in r.stderr, r.stderr[-300:])
    finally:
        _sh.rmtree(root, ignore_errors=True)
    print("  ✓ t_canary_record_round_ignores_outcome_rows")


def t_canary_record_round_format_blocked_event():
    """[記帳與迴圈工具小修 S16] 輪次規則擋下時,治理帳多一筆 canary blocked 事件、說明含 round-format(RETIRE-IF 數的就是它)。"""
    import shutil as _sh
    root, v, snap, rpt = _rf_fix("gctl-rf16-")
    try:
        gov = root / "docs" / ".governance-log.jsonl"
        def _n():
            return sum(1 for ln in gov.read_text(encoding="utf-8").splitlines() if '"blocked"' in ln and "round-format" in ln) if gov.exists() else 0
        before = _n()
        r = _rf_rec(v, "code-rf16", rpt, snap, "--tier", "standard")
        check("S16 前置:這筆被擋", r.returncode == 2, r.stderr[-300:])
        check("S16 治理帳多一筆 round-format 的 blocked 事件", _n() == before + 1, gov.read_text(encoding="utf-8")[-300:] if gov.exists() else "")
    finally:
        _sh.rmtree(root, ignore_errors=True)
    print("  ✓ t_canary_record_round_format_blocked_event")


def t_canary_record_set_none_is_empty():
    """[記帳與迴圈工具小修 S17] --accepted-set / --folded-set 寫 none(大小寫不拘)= 空集合,帳上是空清單(F16:原本被當成 id「none」擋)。"""
    import shutil as _sh
    root, v, snap, rpt = _rf_fix("gctl-rf17-")
    try:
        r = _rf_rec(v, "code-rf17", rpt, snap, "--tier", "standard", "--round", "r1", "--findings-set", "a1",
                    "--folded-set", "a1", "--accepted-set", "None", "--refuted-set", "none", auditor="載體-sonnet")
        check("S17 --accepted-set None 寫得進", r.returncode == 0, r.stderr[-400:])
        car = [x for x in _mr_rows(root, "code-rf17") if "findings_set" in x]
        check("S17 帳上 accepted_set 是空清單", car and car[-1].get("accepted_set") == [] and car[-1].get("folded_set") == ["a1"], str(car[-1:])[:300])
        r = _rf_rec(v, "code-rf17b", rpt, snap, "--tier", "standard", "--round", "r1", "--findings-set", "a1",
                    "--folded-set", "NONE", "--accepted-set", "a1", "--accept-reason", "a1=措辭小事不修這輪", "--refuted-set", "none", auditor="載體-sonnet")
        car = [x for x in _mr_rows(root, "code-rf17b") if "findings_set" in x]
        check("S17 --folded-set NONE 也是空清單", r.returncode == 0 and car and car[-1].get("folded_set") == [], r.stderr[-300:])
        r = _rf_rec(v, "code-rf17c", rpt, snap, "--tier", "standard", "--round", "r1", "--findings-set", "none",
                    "--folded-set", "none", "--accepted-set", "", "--refuted-set", "none", auditor="載體-sonnet")
        car = [x for x in _mr_rows(root, "code-rf17c") if "findings_set" in x]
        check("S17 對照:--findings-set 叫 none 的 id → 擋(none 是保留字,d3;代碼審 r2 G2 取代載體零引句案「照字面」的裁定)",
              r.returncode == 2 and not car and "保留字" in r.stderr, r.stderr[-300:])
    finally:
        _sh.rmtree(root, ignore_errors=True)
    print("  ✓ t_canary_record_set_none_is_empty")


def t_canary_record_set_none_mixed_rejected():
    """[記帳與迴圈工具小修 S18] none 跟其他 id 寫在同一串 → rc2、帳本不變。"""
    import shutil as _sh
    root, v, snap, rpt = _rf_fix("gctl-rf18-")
    try:
        n0 = _mr_ledger_n(root)
        r = _rf_rec(v, "code-rf18", rpt, snap, "--tier", "standard", "--round", "r1", "--findings-set", "a1",
                    "--folded-set", "a1,none", "--accepted-set", "", "--refuted-set", "none", auditor="載體-sonnet")
        check("S18 a1,none:rc2 且帳本不變、訊息講 none 不能跟其他 id 並列",
              r.returncode == 2 and _mr_ledger_n(root) == n0 and "none" in r.stderr and "--folded-set" in r.stderr, r.stderr[-400:])
    finally:
        _sh.rmtree(root, ignore_errors=True)
    print("  ✓ t_canary_record_set_none_mixed_rejected")


def t_canary_record_regression_set_code_only():
    """[記帳與迴圈工具小修 S19] 編號不是 code- 開頭(設計審、codeX)帶 --regression-set → rc2;code- 照舊收(判法同 --finding-source)。"""
    import shutil as _sh
    root, v, snap, rpt = _rf_fix("gctl-rf19-")
    try:
        for lid in ("prose-rf19", "codex19"):
            n0 = _mr_ledger_n(root)
            r = _rf_rec(v, lid, rpt, snap, "--tier", "standard", *_rf_carrier_args(), "--regression-set", "none", auditor="載體-sonnet")
            check(f"S19 {lid} 帶 --regression-set:rc2 且帳本不變", r.returncode == 2 and _mr_ledger_n(root) == n0 and "只給代碼審" in r.stderr, r.stderr[-400:])
        for bad in ("\t", " , ,\t"):
            n0 = _mr_ledger_n(root)
            r = _rf_rec(v, "code-rf19", rpt, snap, "--tier", "standard", *_rf_carrier_args(), "--regression-set", bad, auditor="載體-sonnet")
            check(f"S19 全空白 {bad!r} 照空值擋(代碼審 r1 邊界 1)", r.returncode == 2 and _mr_ledger_n(root) == n0 and "是空的" in r.stderr, r.stderr[-300:])
        r = _rf_rec(v, "code-rf19", rpt, snap, "--tier", "standard", *_rf_carrier_args(), "--regression-set", "none,", auditor="載體-sonnet")
        car = [x for x in _mr_rows(root, "code-rf19") if "findings_set" in x]
        check("S19 code- 照舊收;none 的切法跟折入放行同一支(\"none,\" 也是空清單,代碼審 r1 通才 3)",
              r.returncode == 0 and car and car[-1].get("regression_set") == [], r.stderr[-300:])
    finally:
        _sh.rmtree(root, ignore_errors=True)
    print("  ✓ t_canary_record_regression_set_code_only")


def t_dispositions_satisfied_evidence_type_error():
    """[記帳與迴圈工具小修 S20] satisfied 的 evidence 是清單/物件/數字(含空清單、空物件、0)→ rc2、講要是一個字串與實際型別,
    不說切不開、也不說沒附(F21:原本 str() 成「[…]」再切 path:line;空值被 or "" 當沒附)。"""
    import json as _j
    with tempfile.TemporaryDirectory() as d:
        _disp_repo(d)
        f = Path(d) / "disp.json"
        for label, val, tn in (("清單", ["app/Screen.kt:3", "app/Screen.kt:1"], "清單"), ("空清單", [], "清單"),
                               ("物件", {"a": 1}, "物件"), ("空物件", {}, "物件"), ("數字 0", 0, "數字")):
            f.write_text(_j.dumps({"kt-coroutines": {"status": "satisfied", "question": "x", "evidence": val}}, ensure_ascii=False), encoding="utf-8")
            r = _disp_run(["code-loop", "dispositions", str(f), "--repo", d])
            check(f"S20 evidence 是{label} → rc2、講要是一個字串與「{tn}」",
                  r.returncode == 2 and "要是一個字串" in r.stderr and f"你給的是{tn}" in r.stderr, r.stderr[-300:])
            check(f"S20 evidence 是{label} → 不說切不開、也不說要附", "切不開" not in r.stderr and "要附 evidence" not in r.stderr, r.stderr[-300:])
        f.write_text(_j.dumps({"kt-coroutines": {"status": "satisfied", "question": "x", "evidence": "app/Screen.kt:3"}}, ensure_ascii=False), encoding="utf-8")
        r = _disp_run(["code-loop", "dispositions", str(f), "--repo", d])
        check("S20 對照:字串 evidence 照收", r.returncode == 0, r.stderr[-300:])
    print("  ✓ t_dispositions_satisfied_evidence_type_error")


def t_dispositions_evidence_type_error_read_side():
    """[記帳與迴圈工具小修 S21] 讀側:marker 裡 satisfied 的 evidence 被改成清單 → code-loop check 擋下,problems 講型別錯(不信寫側形狀)。"""
    import json as _j
    with tempfile.TemporaryDirectory() as d:
        sha = _disp_repo(d)
        f = Path(d) / "disp.json"
        f.write_text(_j.dumps({"kt-coroutines": {"status": "satisfied", "question": "x", "evidence": "app/Screen.kt:3"}}, ensure_ascii=False), encoding="utf-8")
        check("S21 前置:合法表態寫得進", _disp_run(["code-loop", "dispositions", str(f), "--repo", d]).returncode == 0)
        _disp_ledger_rewrite(d, "feat/disp", lambda dd: dd["kt-coroutines"].update(evidence=["app/Screen.kt:3"]))
        r = _disp_run(["code-loop", "check", "--diff", "HEAD~1..HEAD", "--at-sha", sha, "--branch", "feat/disp", "--repo", d, "--json"])
        v = _j.loads(r.stdout.strip().splitlines()[-1])
        probs = (v.get("dispositions") or {}).get("problems") or []
        check("S21 讀側擋下、problems 講要是一個字串", r.returncode == 1 and any("要是一個字串" in p for p in probs), r.stdout[-400:])
    print("  ✓ t_dispositions_evidence_type_error_read_side")


def t_dispositions_existing_item_type_error():
    """[記帳與迴圈工具小修 S22] tension 的 existing 某一項不是字串 → rc2、講第幾項型別錯(原本 str() 後再切 path:line)。"""
    import json as _j
    with tempfile.TemporaryDirectory() as d:
        _disp_repo(d)
        f = Path(d) / "disp.json"
        f.write_text(_j.dumps({"kt-coroutines": _tension_good(existing=["app/Screen.kt:3", ["app/Screen.kt:1"]])}, ensure_ascii=False), encoding="utf-8")
        r = _disp_run(["code-loop", "dispositions", str(f), "--repo", d])
        check("S22 existing 第 2 項是清單 → rc2、講第 2 項要是一個字串",
              r.returncode == 2 and "existing 第 2 項 要是一個字串(path:line)" in r.stderr and "切不開" not in r.stderr, r.stderr[-300:])
        _ln = next((x for x in r.stderr.splitlines() if "existing 第 2 項" in x), "")
        check("S22 existing 那一句不帶 evidence 那段的 test: 與 reason 說明(格式說明由參數給,代碼審 r1 架構 2)",
              _ln and "test:<名>" not in _ln and "寫進 reason" not in _ln, _ln)
        f.write_text(_j.dumps({"kt-coroutines": _tension_good(existing=[None])}, ensure_ascii=False), encoding="utf-8")
        r = _disp_run(["code-loop", "dispositions", str(f), "--repo", d])
        check("S22 existing 第 1 項是 null → 講型別錯,不說切不開(代碼審 r1 邊界 3)",
              r.returncode == 2 and "existing 第 1 項 要是一個字串" in r.stderr and "切不開" not in r.stderr, r.stderr[-300:])
    print("  ✓ t_dispositions_existing_item_type_error")


def t_canary_record_fingerprint_reminder():
    """[記帳與迴圈工具小修 S23] 帶 --report/--snapshot/--intake 寫帳成功 → stderr 一行「指紋已經寫進帳、更正另開檔」,rc 照舊 0;
    沒帶任何留痕的(非審查席)不印。"""
    import shutil as _sh
    root, v, snap, rpt = _rf_fix("gctl-rf23-")
    try:
        intake = root / "governance" / "review-reports" / "mr" / "r1-intake.md"
        intake.write_text("preflight-4: ran\n", encoding="utf-8")
        r = _rf_rec(v, "code-rf23", rpt, snap, "--tier", "standard", "--intake", str(intake), rnd="r1")
        check("S23 寫帳成功 rc0", r.returncode == 0, r.stderr[-300:])
        check("S23 提醒點名三份留痕、講指紋已入帳與另開檔",
              "指紋已經寫進帳" in r.stderr and "另開一份檔" in r.stderr and "A.md" in r.stderr and "r1-snapshot.patch" in r.stderr and "r1-intake.md" in r.stderr, r.stderr[-400:])
        r = run(v, "canary", "record", "none", "--auditor", "x")
        check("S23 對照:沒帶留痕的不印", r.returncode == 0 and "指紋已經寫進帳" not in r.stderr, r.stderr[-300:])
    finally:
        _sh.rmtree(root, ignore_errors=True)
    print("  ✓ t_canary_record_fingerprint_reminder")


def t_pitfalls_tier_prints_review_seats():
    """[記帳與迴圈工具小修 S24] pitfalls 判 standard → 人可讀輸出在 tier 行下面印「這級仍要代碼審」與名冊必派席(單reviewer、架構對齊);
    --json 的鍵跟沒這行時一樣(不加欄位)。F25:後端代理把 standard 讀成不用審。"""
    import json as _j
    d, kg, _p = _sc_setup("sc-rf24")
    (d / "app").mkdir()
    mp = d / "app" / "main.py"
    mp.write_text("x = 1\n")
    (kg / "Systems" / "Home.md").write_text((kg / "Systems" / "Home.md").read_text(encoding="utf-8").replace("  - tests/test_x.py\n", "  - tests/test_x.py\n  - app/main.py\n"), encoding="utf-8")
    _sg_commit(d, "add app")
    mp.write_text(mp.read_text() + "y = 2\n")
    _sg_commit(d, "small code")
    rj = run(kg, "pitfalls", "--diff", "HEAD~1..HEAD", "--no-lint", "--json", "--repo", str(d))
    dd = _j.loads(rj.stdout)
    check("S24 前置:判 standard", dd["tier"] == "standard", rj.stdout[:300])
    check("S24 --json 不含新欄位", not any("review" in k and "seat" in k for k in dd) and "這級仍要代碼審" not in rj.stdout, sorted(dd)[:40])
    r = run(kg, "pitfalls", "--diff", "HEAD~1..HEAD", "--no-lint", "--repo", str(d))
    lines = r.stdout.splitlines()
    i = next((k for k, ln in enumerate(lines) if ln.startswith("tier: standard")), None)
    nxt = lines[i + 1] if i is not None and i + 1 < len(lines) else ""
    check("S24 tier 行下一行:仍要代碼審、單reviewer 與架構對齊", "這級仍要代碼審" in nxt and "單reviewer" in nxt and "架構對齊" in nxt, "\n".join(lines[-12:]))
    check("S24 附開審指令", "lumos loop next code-<編號> --tier standard" in r.stdout, r.stdout[-400:])
    print("  ✓ t_pitfalls_tier_prints_review_seats")


def t_loop_next_record_cmd_split_package_hint():
    """[記帳與迴圈工具小修 S25] loop next 的 record_cmd 與 disposal_cmd:--snapshot 與 --scope-lines 的佔位字寫明拆包審時填該席那一包(F28)。"""
    import json as _j
    v = mkvault()
    r = run(v, "loop", "next", "code-rf25", "--tier", "high", "--orchestrator", "claude", "--json")
    d = _j.loads(r.stdout.strip())
    for k in ("record_cmd", "disposal_cmd"):
        c = d.get(k, "")
        check(f"S25 {k} 的 --snapshot 與 --scope-lines 都講拆包審時填該席那一包",
              "--snapshot <這一席審的那份凍結材料(拆包審時填該席那一包)>" in c and "--scope-lines <這一席那份的行數(拆包審時填該席那一包)>" in c, c[-300:])
    print("  ✓ t_loop_next_record_cmd_split_package_hint")


def t_canary_record_scope_oversize_split_hint():
    """[記帳與迴圈工具小修 S26] --scope-lines 超過軟上限 → 照舊寫帳並標 scope_oversize,提醒多一句拆包審時填該席那一包。"""
    import shutil as _sh
    root, v, snap, rpt = _rf_fix("gctl-rf26-")
    try:
        r = _rf_rec(v, "code-rf26", rpt, snap, "--tier", "standard", "--scope-lines", "5000", rnd="r1")
        rows = _mr_rows(root, "code-rf26")
        check("S26 照舊寫帳、標 scope_oversize", r.returncode == 0 and rows and rows[-1].get("scope_oversize") is True, r.stderr[-300:])
        check("S26 提醒講拆包審時填該席那一包", "拆包審時 --scope-lines 與 --snapshot 要填這一席那一包" in r.stderr, r.stderr[-400:])
    finally:
        _sh.rmtree(root, ignore_errors=True)
    print("  ✓ t_canary_record_scope_oversize_split_hint")


def t_loop_next_high_code_security_hints():
    """[記帳與迴圈工具小修 S27] high 代碼審在 plant-canary 印兩條提示(資安包含全部改到的檔、最後修補後再派;載體帶 --finding-source 記完同輪不能補、
    補資安記下一輪);standard 代碼審不印這兩條;非 plant-canary 階段不印。"""
    import json as _j
    v = mkvault()
    r = run(v, "loop", "next", "code-rf27", "--tier", "high", "--orchestrator", "claude")
    check("S27 high:印資安包要含全部改到的檔、最後修補後再派", "提醒: 資安包要含這輪凍結 patch 改到的全部檔" in r.stdout and "最後一次修補之後" in r.stdout, r.stdout[-800:])
    check("S27 high:印載體帶 --finding-source 記完同輪不能補、補資安記下一輪", "--finding-source" in r.stdout and "補資安只能記到下一輪" in r.stdout, r.stdout[-800:])
    r = run(v, "loop", "next", "code-rf27s", "--tier", "standard", "--orchestrator", "claude")
    check("S27 standard:不印資安提示", "資安包要含" not in r.stdout, r.stdout[-400:])
    sp = v.parent / "rf27-spec.md"
    sp.write_text("# s\n", encoding="utf-8")
    for i in (1, 2, 3):
        _seq_rec(v, "code-rf27c", tier="high", rid=f"r{i}", sev="major")
    r = run(v, "loop", "next", "code-rf27c", "--spec", str(sp), "--json")
    dd = _j.loads(r.stdout.strip()) if r.stdout.strip().startswith("{") else {}
    check("S27 前置:三輪之後不是派工階段", dd.get("phase") not in (None, "plant-canary"), r.stdout[-300:] + r.stderr[-300:])
    check("S27 非派工階段不印 hints", "hints" not in dd, str(dd.get("hints")))
    print("  ✓ t_loop_next_high_code_security_hints")


def t_canary_record_carrier_last_security_hint():
    """[記帳與迴圈工具小修 S28] 同輪已有帶 --finding-source 的載體,又要記資安席 → 照舊 rc2,多一句記到下一輪(例如 r2)與 cap-decision;
    別的席被擋時不印這句。"""
    import shutil as _sh
    root, v, rr, snap = _mr_project("gctl-rf28-")
    try:
        f = _mr_files(rr, "w", A=("major", "minor"), B=("minor",), M=("minor",))
        A, B = f["A"], f["B"]
        check("S28 前置:major 席", _mr_seat(v, "code-rf28", "正確性-sonnet", "major", A, snap).returncode == 0)
        r = _mr_carrier(v, "code-rf28", B, snap, "minor", "a1,a2", folded="a1", accepted="a2", sources=(f"a1={A}#1", f"a2={A}#2"))
        check("S28 前置:帶 --finding-source 的載體寫得進", r.returncode == 0, r.stderr[-400:])
        n0 = _mr_ledger_n(root)
        r = _mr_seat(v, "code-rf28", "資安-sonnet", "minor", f["M"], snap)
        check("S28 資安席被擋 rc2、帳本不變", r.returncode == 2 and _mr_ledger_n(root) == n0, r.stderr[-400:])
        check("S28 多一句記到下一輪(例如 r2)與 cap-decision", "要補的是資安席" in r.stderr and "r2" in r.stderr and "cap-decision" in r.stderr, r.stderr[-400:])
        r = _mr_seat(v, "code-rf28", "邊界-sonnet", "minor", f["M"], snap)
        check("S28 對照:別的席被擋不印資安那句", r.returncode == 2 and "要補的是資安席" not in r.stderr, r.stderr[-400:])
    finally:
        _sh.rmtree(root, ignore_errors=True)
    print("  ✓ t_canary_record_carrier_last_security_hint")


def t_loop_next_design_first_round_freeze_order():
    """[記帳與迴圈工具小修 S29] 設計審第一輪派工印「先排乾再 spec-freeze」與前掃提醒;代碼審不印(F11)。"""
    v = mkvault()
    r = run(v, "loop", "next", "rf29-plan", "--tier", "standard", "--orchestrator", "claude")
    check("S29 設計審首輪:印先排乾再凍結", "提醒: 順序:先排乾" in r.stdout and "spec-freeze" in r.stdout, r.stdout[-800:])
    check("S29 設計審首輪:印前掃", "首輪還要先跑前掃" in r.stdout, r.stdout[-800:])
    r = run(v, "loop", "next", "code-rf29", "--tier", "standard", "--orchestrator", "claude")
    check("S29 代碼審不印這條", "先排乾" not in r.stdout and "前掃" not in r.stdout, r.stdout[-400:])
    print("  ✓ t_loop_next_design_first_round_freeze_order")


def t_loop_next_new_code_standard_emits_round():
    """[記帳與迴圈工具小修 S1] 全新 code- 編號 --tier standard:record_cmd 與 disposal_cmd 都帶 --round r1,canary_type 是 slot 形狀(F23 的禍首範本)。"""
    import json as _j
    v = mkvault()
    r = run(v, "loop", "next", "code-rf1", "--tier", "standard", "--orchestrator", "claude", "--json")
    d = _j.loads(r.stdout.strip())
    check("S1 record_cmd 帶 --round r1", " --round r1 " in d.get("record_cmd", ""), d.get("record_cmd", "")[:300])
    check("S1 disposal_cmd 帶 --round r1", " --round r1 " in d.get("disposal_cmd", ""), d.get("disposal_cmd", "")[:300])
    check("S1 canary_type 是 {slot1: …}", isinstance(d.get("canary_type"), dict) and "slot1" in d["canary_type"], str(d.get("canary_type")))
    check("S1 人數照名冊一位", d.get("width") == 1, str(d.get("width")))
    print("  ✓ t_loop_next_new_code_standard_emits_round")


def t_loop_next_text_prints_disposal_cmd():
    """[記帳與迴圈工具小修 S4] 文字輸出印 disposal_cmd(原本只在 --json 看得到,人照文字走只看到不帶處置清單的那條)。"""
    v = mkvault()
    r = run(v, "loop", "next", "code-rf4", "--tier", "standard", "--orchestrator", "claude")
    line = next((ln for ln in r.stdout.splitlines() if ln.strip().startswith("disposal_cmd:")), "")
    check("S4 文字輸出有 disposal_cmd 行、帶 --findings-set 與 --round r1", "--findings-set" in line and "--round r1" in line, r.stdout[-800:])
    print("  ✓ t_loop_next_text_prints_disposal_cmd")


def t_loop_next_code_standard_round_not_panel():
    """[記帳與迴圈工具小修 S3] 新的 standard 代碼審每筆帶輪次、第一輪一筆處置載體:loop next(退役日之後的新迴圈)不 rc2、不走退役 panel 閘。"""
    import os as _os
    import shutil as _sh
    root, v, snap, rpt = _rf_fix("gctl-rf3-")
    try:
        check("S3 前置:審查席帶輪次", _rf_rec(v, "code-rf3", rpt, snap, "--tier", "standard", "--orchestrator", "claude", rnd="r1").returncode == 0)
        r = _rf_rec(v, "code-rf3", rpt, snap, *_rf_carrier_args(), "--spec", str(snap), "--reviewed", _sha256_of(snap), auditor="載體-sonnet")
        check("S3 前置:處置載體帶輪次", r.returncode == 0, r.stderr[-300:])
        env = dict(_os.environ, LUMOS_PANEL_RETIRE_CUTOFF="2000-01-01")
        r = subprocess.run([sys.executable, GRAPHCTL, "--vault", str(v), "loop", "next", "code-rf3", "--spec", str(snap), "--repo", str(root)],
                           capture_output=True, text=True, env=env, check=False)
        check("S3 loop next 不 rc2、不提退役 panel 閘", r.returncode != 2 and "panel 閘" not in r.stderr, f"rc={r.returncode} {r.stderr[-400:]}")
    finally:
        _sh.rmtree(root, ignore_errors=True)
    print("  ✓ t_loop_next_code_standard_round_not_panel")


def t_spec_freeze_out_conflict_hint():
    """[記帳與迴圈工具小修 S30] spec-freeze --out 撞到內容不同的既有快照:照舊 rc2 拒絕,訊息多「還沒派給任何席就可以刪掉重凍」。"""
    _root, wt = _lr_repo()
    rel = "docs/kg-knowledge/Projects/戊_計劃.md"
    _lr_write(wt, {rel: "# 戊\n第二版\n"})
    out = _lr_out(wt).parent / "r1-snapshot.md"
    out.write_text("# 戊\n第一版\n", encoding="utf-8")
    r, _d = _lr_freeze(wt, rel, out)
    check("S30 照舊 rc2 拒絕", r.returncode == 2, r.stderr[-300:])
    check("S30 訊息多「還沒派給任何席就可以刪掉重凍」", "刪掉它再凍同一個檔名也可以" in (r.stdout + r.stderr), r.stdout[-300:] + r.stderr[-300:])
    print("  ✓ t_spec_freeze_out_conflict_hint")


def t_dispositions_suggested_evidence_type_error():
    """[記帳與迴圈工具小修 S32] tension 的 chosen=suggested、evidence 是清單/物件/數字 → rc2、講要是一個字串(代碼審 r1 邊界 2:拿掉這段照綠)。"""
    import json as _j
    with tempfile.TemporaryDirectory() as d:
        _disp_repo(d)
        f = Path(d) / "disp.json"
        for val, tn in ((["app/Screen.kt:3"], "清單"), ({}, "物件"), (0, "數字")):
            f.write_text(_j.dumps({"kt-coroutines": _tension_good(chosen="suggested", evidence=val)}, ensure_ascii=False), encoding="utf-8")
            r = _disp_run(["code-loop", "dispositions", str(f), "--repo", d])
            check(f"S32 suggested 的 evidence 是{tn} → rc2、講要是一個字串", r.returncode == 2 and "要是一個字串" in r.stderr and f"你給的是{tn}" in r.stderr, r.stderr[-300:])
    print("  ✓ t_dispositions_suggested_evidence_type_error")


@_cap_real_cutoff
def t_cap_retro_only_blocks_decided_loops():
    """[記帳與迴圈工具小修 S33] 跑滿回顧只擋有人裁紀錄的迴圈:A 有人裁、帳有壞列 → A 新一輪被擋(cap-ledger-bad);
    健康、沒有人裁的 B 照常寫帳、不多落 cap-ledger-bad(代碼審 r1 通才 2:原本守這條的斷言被輪次規則代打)。"""
    import json as _j
    c = _cr_repo()
    _cr_loop(c)
    _cr_loop(c, loop="crb")
    _cr_decide(c)
    with open(c["docs"] / ".canary-log.jsonl", "a", encoding="utf-8") as f:
        f.write(_j.dumps({"ts": "2026-09-20T11:00:00+08:00", "kind": "none", "loop": "crx", "round": 5, "auditor": "x", "token": "BAD"}) + "\n")
    r = _cr_record(c, "r4")
    check("S33 前置:有人裁、帳有壞列的 A 被擋並落 cap-ledger-bad", r.returncode == 2 and len(_cr_blocked(c, "cap-ledger-bad")) == 1, r.stderr[-300:])
    n0 = _cr_canary_n(c)
    r = _cr_record(c, "r4", loop="crb")
    check("S33 健康、沒有人裁的 B 照常寫帳", r.returncode == 0 and _cr_canary_n(c) == n0 + 1, r.stderr[-300:])
    check("S33 B 不多落 cap-ledger-bad", len(_cr_blocked(c, "cap-ledger-bad")) == 1, str(_cr_gov(c, "canary"))[-300:])
    print("  ✓ t_cap_retro_only_blocks_decided_loops")
