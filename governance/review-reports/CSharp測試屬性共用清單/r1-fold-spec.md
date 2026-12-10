# r1 折入規格(CSharp測試屬性共用清單)

主要改 `docs/lumos-toolchain-knowledge/Projects/CSharp測試屬性共用清單_計劃.md`(開頭 frontmatter 不動;`lands_in` 由編排者另改)。另准改 `docs/lumos-toolchain-knowledge/Projects/CSharp測試比對_計劃.md` 範圍 1 講基本清單的那一句(組五),其他兄弟與總綱內容不動。每組改完,計劃裡同一件事的其他出處(摘要、白話、〈現況〉、範圍、〈不做〉、〈實務隱患〉、驗收條款、〈預期值表〉、〈回退〉、〈落地順序〉、RETIRE-IF、〈依據來源〉、〈原計劃條款對照〉)一起改到一致。〈審計修正紀錄〉加一段「r1 設計審(2026-12-06)」,條列每組改了什麼,寫明代決項「編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核」。新條款照既有句式 `當…時…應…不得…` 加 `[test:]`;新測試名一律 `t_bound_tests_cs_` 開頭、不得與既有重複。

## 組一 自設正則與剝字串、自訂屬性出口(C1、I1、C6、I8、RB5)

- 範圍 2:`TEST_PROFILES["csharp-xunit"]` 加一個欄位 `custom_regex_strip: "c-style"`;`_apply_test_overrides` 採用自設 `method_regex` 時,若 profile 有 `custom_regex_strip` 就把 `comment_strip` 換成它。寫明理由:自設正則可能從字串取名(例:`[Fact(DisplayName = "…")]`、`[Scenario("…")]`),連字串一起剝會讓它全取不到;只放在 C# 那列,Java 採用自設正則時照舊剝字串,不動。
- 「專案自設的 `test.method_regex` 照舊優先」改寫成:照舊優先,而且剝法退回升級前的 `c-style`。
- 新條款(S3):當專案自設 `test.method_regex` 從字串內容取名時,存在性檢查應照升級前取得到那個名字,不得因剝字串而判懸空。綁 `t_bound_tests_cs_custom_regex_keeps_strings`;預期值表加一列(上面 `DisplayName` 例,得 `計算總額`;拿掉退回那行會紅)。
- 〈實務隱患〉守衛面補第四條:MSTest 專案常見自訂屬性繼承 `TestMethodAttribute`(例 `[STATestMethod]`、msal-dotnet 的 `[RunOn(…)]`),存在性檢查不認,綁它們的會懸空;出口是自設 `test.method_regex`;官方依據引 MSTEST0057 頁(網址見 r1-intake〈先查世界〉組一)。
- `attr_hint` 釘死字串:`[Fact]/[Theory]/[SkippableFact]/[Test]/[TestCase]/[TestCaseSource]/[TestMethod]/[DataTestMethod](另認名字以 Fact、Theory 結尾的;自訂屬性請設 test.method_regex)`。若基本清單的官方名與這裡不同,以範圍 1 的清單為準、照它列,不自創。
- 〈回退〉第 4 步拿掉「回退那次的說明點名」受影響消費專案(工具鏈看不到消費專案的帳),改成:回退那次的發布說明寫明 NUnit、MSTest 綁定會變懸空與出口 `test.method_regex`。

## 組二 C# 專用剝字串(B2)

- `comment_strip` 不用 Java 的 `c-style+strings`,改用新值 `csharp+strings`:`_strip_test_comments` 認這個值,走 `_strip_c_comments(txt, blank_strings=True, csharp=True)`(同一批已有的 `_cs_strip_spans`,認 `$`、`$$`、`$@`、`@$`、原始字串)。〈現況〉補一列:選擇點那批已有 `_cs_strip_spans` 並由 `_strip_c_comments(csharp=True)` 接上,`_strip_test_comments` 目前走不到它。
- PRIOR-ART 那行補:為什麼不照抄 Java 的值(一般 C 式剝法不認 C# 的 `@$"…"` 與四引號原始字串)。
- 預期值表加兩列反例(都綁組七拆出的反例測試):`var s = @$"⏎[Test] public void Z(){}⏎"; [Test] public void A(){}` → 只得 `A`;四引號原始字串內含 `"""` 再接假測試 → 只得字串外的真測試。
- 所有寫 `c-style+strings` 指 C# 那列的地方改成 `csharp+strings`(講 Java 的照舊)。

## 組三 正則形狀(C2–C5、B1、B4、I9)

- 範圍 2 正則形狀補四點(新括號照舊一律非擷取):
  1. 屬性之間、最後一個屬性與存取修飾之間,允許整行預處理指令(該行去掉前導空白後以 `#` 開頭,例 `#if`、`#else`、`#endif`、`#region`、`#pragma`)。依據:C# 預處理指令必須獨占一行。
  2. 方法名後允許一段泛型參數 `<…>`(內容不含 `(`、`)`)再接 `(`。依據:NUnit 官方支援泛型測試方法。
  3. 存取修飾之後,`async` 與 `static`、`virtual`、`override`、`sealed`、`new`、`unsafe`、`partial`、`extern` 順序任意(C# 兩種順序都合法);「這類」改成明列。
  4. 逗號合併屬性的「前面項目」用括號配對跳過(項目可含一層括號與字串),不得用「不含 `]` 的任意字再找 `,\s*名字`」,避免 `[Category(Test.Slow)]` 這種引數裡出現官方名的非測試屬性被收。
- 已知限制補:回傳型別含元組或含空白的泛型(`Task<(int,int)>`、`Task<Dictionary<string, int>>`)不收,依據 MSTest 官方規定測試方法回傳 `void`/`Task`/`ValueTask`;方括號兩層以上(`[TestCase(arr[idx[0]])]`)不收。兩者失敗方向都是懸空被擋,不會放過假測試。
- 預期值表加列(都綁 S1 正例測試,名字逐列不重複):夾 `#if`/`#endif` 的 MSTest 方法(取 msal-dotnet `ClientCredentialsTests.NetFwk.cs` 的形狀)→ 認得;`[Test] public async Task GetStream<T>(` → 認得 `GetStream`;`public async override Task` 與 `public override async Task` 各一 → 都認得;`[Category("a"), TestCase(1, 2)]` → 認得;反例 `[Category(Test.Slow)] public void X()` → 不認(綁反例測試)。

## 組四 效能(R1、R2、I2、B3)

- 範圍 2 加一點:屬性本體、字串、後續屬性鏈、泛型參數都用有界量詞,分支互斥;上限數字由實作量測定,照 `KOTLIN_TEST_RE` 中段加長度上限的先例。不得用佔有式量詞或原子群組:`TEST_PROFILES` 在模組載入時就引用 `TEST_METHOD_RE`,`t_lumos_module_level_regex_loads_on_old_python` 會擋(寫明是這支測試)。
- 〈實務隱患〉守衛面補一條效能:`_lens_fallback` 對原文跑 `finditer`,時限檢查只在檔與檔之間,單支病態檔打斷不了。
- 新條款(S4):當輸入是病態形狀時,`TEST_METHOD_RE` 在單一檔上的比對應在 1 秒內結束,不得隨輸入長度超線性成長到秒級。綁 `t_bound_tests_cs_test_method_re_bounded`;預期值表加三列:8000 行 `[TestCase(i, "x")]` 後接解析不了的方法;20000 行 `[Test]` 後面沒有方法;4000 行 `[Fact(` 沒收尾。每列寫「1 秒內結束」;另加一列真實語料形狀(npgsql `NumericTypeTests.cs` 那種多個 `[TestCase]` 後接泛型方法)→ 認得且 1 秒內。
- RETIRE-IF 或回頭條件不用改。

## 組五 共用清單單一來源(A1、I3)

- 範圍 1:基本清單落成一個具名常數 `_CS_TEST_ATTR_NAMES`(官方屬性名清單;`Fact`、`Theory` 結尾規則寫在常數旁的說明),`TEST_METHOD_RE` 從它組出;比對那半的 Python 正則也從它組出(那份落地時做)。
- 新條款(S5):當基本清單改動時,存在性檢查與比對兩個讀者應接受同一組屬性名,不得一邊改了另一邊沒跟上。綁 `t_bound_tests_cs_attr_names_single_source`(這份落地時先驗 `TEST_METHOD_RE` 恰好接受常數裡的名字加結尾規則、不接受前綴相符的別名;比對那份落地時在同一支測試補它那邊)。
- 摘要與白話裡的「三份共用」改成實際讀者:比對那半與存在性檢查兩個讀者(綁定讀結果檔那份透過存在性檢查用到)。
- 兄弟 `CSharp測試比對_計劃.md` 範圍 1 那句改成:基本清單照 `_CS_TEST_ATTR_NAMES`(定義見 [[Projects/CSharp測試屬性共用清單_計劃]] 範圍 1),判有無測試屬性的 Python 正則從它組出;第 1 步 `git grep -E` 只當預篩,可以比清單寬、不得比清單窄。只改這一句與它直接相關的半句,不動那份其他內容。

## 組六 落點與圖譜(A2、I4、RB2)

- 範圍 3 改成:在 `Systems/test-profile-multiplatform` 講 `csharp-xunit`=預設(`.cs`/`[Fact]`/…)那一行補 NUnit、MSTest 與 `csharp+strings`、`custom_regex_strip`,並新增一行 `WHY:` 記這份的決定;`Systems/bound-tests-gate` 不改(它沒有講 `TEST_METHOD_RE` 的行,負責範圍也不含正則怎麼認測試)。`[noclause:]` 理由照改。
- 〈回退〉第 3 步改成:把 `Systems/test-profile-multiplatform` 那一行改回、刪掉新增的那行 `WHY:`;不寫「`decision-add` 記一筆翻回」(落地沒有記決策)。
- 全篇講 lands_in、範圍 3 的地方改指 `Systems/test-profile-multiplatform`。

## 組七 回退(RB1、RB3、RB4、RB5 見組一)

- 〈回退〉加反方向一項:這份要退(或改 `superseded`)之前,先確認 [[Projects/CSharp測試比對_計劃]] 與 [[Projects/CSharp綁定測試讀結果檔_計劃]] 已退或尚未落地;已落地的,先把它們引用這份範圍 1 與 S1 的地方改指別處(或一起退),不得留下指向作廢清單的引用。
- S1 拆成兩條:S1 正例(NUnit、MSTest、修飾、泛型、`#if`、逗號合併認得)綁既有 `t_bound_tests_cs_test_method_re_frameworks`;反例另立新條款(編號接在組一、組四、組五新條款之後,即 S6;既有 S1、S2 編號不動)(字串、註解、`@$`、原始字串、`[Category(Test.Slow)]` 不認)綁新測試 `t_bound_tests_cs_test_method_re_negatives`。〈回退〉加:只退剝法(`comment_strip` 回 `c-style`)時,刪反例測試或標過期,正例測試保留。〈原計劃條款對照〉補新條款(S3–S6 標「r1 設計審新增」);原 S2(`[manual:]` 真方案驗收)保留。
- 〈回退〉第 1 步分兩種情境寫:①只退這份 → `TEST_METHOD_RE` 改回選擇點那批的版本;②選擇點那批也被撤回 → 改回主線舊版(方法名只認 ASCII 開頭),並照〈落地順序〉兄弟兩份一起處理。

## 組八 同步清單與預期值表(I5、I6、R3)

- 範圍 2 同步清單:`_anchor_migration_hint` 改寫成「C# 那列沒有 `file_name_match`,平常不讀;專案自設 `file_name_match` 時才讀」;寫明 S1 的反例只守 `discover_test_methods`。
- `_platform_name_files`(殘留索引、pitfalls 分級):寫明改後 NUnit、MSTest 測試檔會進索引、字串假測試不再進;預期值表加一列並綁 S1 正例測試(或另一支,名字照命名規則),拿掉那個讀者的新行為要紅。
- `_lens_fallback` 那一格:寫明 NUnit、MSTest 專案這格會從「(0)」變成列方法、可能出現「識別度不足」;`_LENS_IDENT_RE` 只認 ASCII,非 ASCII 名算進未列名數;寫成已知行為,預期值表加一列 `[manual:]`。
- 預期值表所有列的方法名逐列不重複(`[Test] public virtual void A()` 那列改名 `V`,其他列一起檢查)。

## 交回前自查

- `python3.14 scripts/lumos lint Projects/CSharp測試屬性共用清單_計劃`、`python3.14 scripts/lumos spec-gate Projects/CSharp測試屬性共用清單_計劃`、`python3.14 scripts/lumos lint Projects/CSharp測試比對_計劃`、`python3.14 scripts/lumos refcheck docs/lumos-toolchain-knowledge/Projects/CSharp測試屬性共用清單_計劃.md --repo .` 都要乾淨(spec-gate rc0)。
- 交回時列:每組改了哪幾處、新條款與測試名、任何照程式現況做不到而改寫的地方與理由。
