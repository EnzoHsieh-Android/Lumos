---
type: project
status: todo
created: 2026-12-06
updated: 2026-12-06
tags:
  - type/project
  - status/todo
  - scope/guards-gates
lands_in:
  - Systems/test-profile-multiplatform
related:
  - "[[Projects/CSharp測試守衛_計劃]]"
  - "[[Projects/CSharp測試比對_計劃]]"
  - "[[Projects/CSharp綁定測試讀結果檔_計劃]]"
  - "[[Projects/CSharp選擇點回指_計劃]]"
---
# CSharp測試屬性共用清單_計劃

(第 3 層定稿草稿,拆分自總綱 [[Projects/CSharp測試守衛_計劃]](2026-12-06)。這份以 [[Projects/CSharp選擇點回指_計劃]] 那批程式先合進主線為前提,見〈落地順序〉。)

## 摘要

- **做一件事。** 綁定測試閘的存在性檢查(`TEST_METHOD_RE`)開始認 NUnit 與 MSTest 的測試屬性,並把 C# 測試屬性的「同一份基本清單」落成一個具名常數 `_CS_TEST_ATTR_NAMES`。實際讀它的有兩個:[[Projects/CSharp測試比對_計劃]] 判有無測試屬性的 Python 正則,與這份的存在性檢查;[[Projects/CSharp綁定測試讀結果檔_計劃]] 不直接讀,是透過存在性檢查用到。
- **前提:** 選擇點那批([[Projects/CSharp選擇點回指_計劃]] 的程式)先合進主線;這份是先落地的共用清單提交,另兩份都依賴它(〈落地順序〉)。
- **代裁:** 存在性檢查也認 NUnit 與 MSTest([[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十一項)、綁定測試那份退回時這份保留(第十八項),以及 r1 設計審的六項工具內部取捨(〈審計修正紀錄〉),都是編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核。

## 白話

lumos 真的跑合約綁的那支 C# 測試之前,會先查那個測試名字在程式裡存不存在。這道查法現在只認 xunit 的寫法,NUnit、MSTest 的測試一律當成不存在而擋下。這份讓它也認另外兩家,同時把「哪些屬性算測試」寫成程式裡的一份清單:比對那份判一支檔有沒有測試、這道查法認測試名,都從同一份清單組出來,不各抄一份;綁定測試那份走這道查法,也就跟著用到。

## 為什麼

- **NUnit、MSTest 的測試綁不上。** 綁定測試閘真跑之前會用 `TEST_METHOD_RE` 查綁的名字存不存在,它現在只認 xunit 的 `[Fact]`/`[Theory]`/`[SkippableFact]`,NUnit、MSTest 的測試照現狀會判懸空(專案可自己設 `test.method_regex`),輪不到讀結果檔。
- **不另案。** 另案(S2 只驗 xunit,NUnit 與 MSTest 只驗結果檔讀法)會讓 NUnit、MSTest 專案綁的測試一律懸空被擋([[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十一項)。
- **先落地、只一份。** 比對與存在性檢查兩個讀者都要認 C# 測試屬性,各寫一份清單會分岔;獨立成先落地的共用提交、清單落成一個具名常數,兩個讀者都從它組出,另兩份計劃才能互不相依(總綱〈審計修正紀錄〉設計審 r2 組七;r1 設計審組五)。

PRIOR-ART: 同 repo 沿用五樣——選擇點那批的 `TEST_METHOD_RE`(方法名那段已認非 ASCII,在它之上改)、選擇點那批已照 C# 語法寫好的剝法 `_cs_strip_spans`(經 `_strip_c_comments(csharp=True)` 接上)、`discover_test_methods` 先剝註解再比對的讀法、`KOTLIN_TEST_RE`/`JAVA_TEST_RE` 中段加長度上限的有界寫法、`_INV_TAG_KEYS` 一個具名常數給兩個讀者共用的寫法;屬性清單照 NUnit 與 MSTest 官方文件(〈依據來源〉)。不照抄 Java 那列的 `c-style+strings`:那是一般 C 式剝法,不認 C# 的 `@$"…"`(與 `$@"…"`)和三個以上引號的原始字串,字串裡的假測試照收、字串外的真測試反被吃掉(r1 設計審邊界席,編排者重現)。世界解是各框架用 Roslyn 認測試方法,要裝 .NET SDK,零依賴家規不用(同 [[Projects/CSharp測試比對_計劃]]〈不做〉不用 Roslyn)。

RETIRE-IF: `scripts/lumos` 的 `TEST_PROFILES["csharp-xunit"]` 不再以 `TEST_METHOD_RE` 當 `method_re`(存在性檢查改用別的認法,例如改讀語法樹)時,這份的正則擴充與綁它的測試(S1、S3、S4、S6 各支)一起撤;`_CS_TEST_ATTR_NAMES` 與 S5 那支測試在比對那半還從它組正則時留著。判法是機械的:讀那一列的 `method_re` 指向誰。[[Projects/CSharp測試比對_計劃]]、[[Projects/CSharp綁定測試讀結果檔_計劃]] 任一份退回時這份不撤(〈回退〉)。

## 現況(讀選擇點那批 cdd0f361d 的 `scripts/lumos` 得到的;主線的 `TEST_METHOD_RE` 方法名那段還只認 ASCII 開頭,主線也還沒有 C# 剝法)

| 項目 | 現況 | 怎麼知道的 |
|---|---|---|
| 存在性檢查的正則 | `TEST_METHOD_RE` 只認 `[Fact]`/`[Theory]`/`[SkippableFact]`(後接 `\b`,屬性引數是「不含 `]` 的任意字」),後面可接多個屬性(數量沒有上限);屬性之間不允許夾預處理指令行;存取修飾之後只允許 `async`;方法名後直接接 `(`(不認泛型參數);方法名那段認非 ASCII 開頭(選擇點那批) | 讀碼(選擇點那批) |
| 剝註解 | `TEST_PROFILES["csharp-xunit"]` 沒設 `comment_strip`,`discover_test_methods` 取預設 `c-style`(不剝字串);Java 那列是 `c-style+strings` | 讀碼(選擇點那批) |
| C# 專用剝法 | 選擇點那批已有 `_cs_strip_spans`(認 `$`、`$$`、`$@`、`@$`、逐字字串、原始字串),由 `_strip_c_comments(csharp=True)` 接上、給選擇點的 C# 那一列用;`_strip_test_comments` 只認 `c-style` 與 `c-style+strings`,目前走不到它 | 讀碼(選擇點那批) |
| 自設正則 | `_apply_test_overrides` 採用專案自設的 `method_regex` 時只換 `method_re`,`comment_strip` 不動 | 讀碼(選擇點那批) |
| 說明字樣 | `TEST_PROFILES["csharp-xunit"]` 的 `attr_hint` 只列 `[Fact]/[Theory]/[SkippableFact]` | 讀碼(選擇點那批) |
| 其他讀者 | `_platform_name_files`(殘留索引與涵蓋報告的情境對照)先剝再比;`_lens_fallback` 受影響測試那一格對原文跑 `finditer`,時限只在檔與檔之間查,方法名要合 `_LENS_IDENT_RE`(只認 ASCII)才列;`_anchor_migration_hint` 在設定列沒有 `file_name_match` 時直接回空字串(C# 那列沒有) | 讀碼(選擇點那批) |

## 範圍

1. **同一份基本清單。**
   - C# 測試屬性的基本清單只訂這一份,落成 `scripts/lumos` 裡一個具名常數 `_CS_TEST_ATTR_NAMES`(官方屬性名清單):`Fact`、`Theory`、`SkippableFact`、`Test`、`TestCase`、`TestCaseSource`(單獨出現也算,NUnit 如此)、`TestMethod`、`DataTestMethod`。「名字以 `Fact`、`Theory` 結尾的也算(例 `WindowsFact`)」、「可帶 `Attribute` 尾與命名空間前綴(例 `NUnit.Framework.Test`)」、「名字只是含 `TestMethod` 的不算」這三條規則寫在常數旁的說明。
   - 兩個讀者都從這個常數組出自己的正則,不各抄一份名字:存在性檢查的 `TEST_METHOD_RE`(範圍 2,這份落地時做);比對那半判有無測試屬性的 Python 正則([[Projects/CSharp測試比對_計劃]] 範圍 1,那份落地時做)。比對那半第 1 步的 `git grep -E` 只當預篩,可以比清單寬、不得比清單窄。**差異:** 比對那邊另加從被比那一版找到的自訂屬性([[Projects/CSharp測試比對_計劃]] 範圍 1 第 1 步);綁定測試的存在性檢查(範圍 2)不認自訂屬性。

2. **存在性檢查也認 NUnit 與 MSTest**(代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十一項):`TEST_METHOD_RE` 在選擇點那批的版本(方法名那段已認非 ASCII)之上改(rebase),不要用主線舊版。這一項(連 S1、S3–S6 的測試與 `comment_strip`、`custom_regex_strip` 改動)獨立成一個先落地的共用提交,[[Projects/CSharp測試比對_計劃]] 與 [[Projects/CSharp綁定測試讀結果檔_計劃]] 都依賴它(〈落地順序〉)。
   - **屬性清單**從範圍 1 的 `_CS_TEST_ATTR_NAMES` 組出:官方名整個相等(原有的 `Fact`、`Theory`、`SkippableFact`,加 `Test`、`TestCase`、`TestCaseSource`、`TestMethod`、`DataTestMethod`),加上名字以 `Fact`、`Theory` 結尾的(例 `[WindowsFact]`);可帶 `Attribute` 尾、可帶命名空間前綴(`NUnit.Framework.Test`);官方名後面接 `\b`,不吃前綴相符的別名。`TestCaseSource` 單獨出現算測試(NUnit 如此)。存在性檢查不認自訂屬性(比對那邊才認,[[Projects/CSharp測試比對_計劃]] 範圍 1)。
   - **逗號合併:** 同一對方括號裡用逗號合併的屬性也認(`[Category("Slow"), Test]`、`[Priority(1), TestMethod]`、`[Category("a"), TestCase(1, 2)]`)。測試屬性前面的項目用括號配對跳過(每個項目是名字、可接一組小括號,小括號裡可含一層括號與字串),不得用「不含 `]` 的任意字再找 `,\s*名字`」——那樣 `[Category(Test.Slow)]` 這種引數裡出現官方名的非測試屬性會被收。
   - **屬性引數**允許一層方括號(`new[] {1,2}`、`"a]b"` 這類):屬性那段與後續屬性那段從「不含 `]` 的任意字」改成能吃一層巢狀方括號與字串常值的形狀。
   - **正則形狀另補四點**(r1 設計審):
     1. 屬性之間、最後一個屬性與存取修飾之間,允許整行預處理指令(該行去掉前導空白後以 `#` 開頭,例 `#if`、`#else`、`#endif`、`#region`、`#pragma`)。依據:C# 預處理指令必須獨占一行,所以「整行 `#` 開頭」是精確的形狀。
     2. 方法名後允許一段泛型參數 `<…>`(內容不含 `(`、`)`)再接 `(`。依據:NUnit 官方支援泛型測試方法。
     3. 存取修飾之後,`async` 與 `static`、`virtual`、`override`、`sealed`、`new`、`unsafe`、`partial`、`extern` 順序任意(`public async override Task`、`public override async Task` 兩種 C# 都合法)。
     4. 其餘結構(回傳型別、方法名)照舊。新增的括號一律用非擷取 `(?:…)`:`_test_name_of_match` 取第一個非空的擷取群組當方法名,`TEST_METHOD_RE.findall` 的既有測試也要求只有一個擷取群組;多一個擷取群組,方法名就會被屬性名蓋掉。
   - **效能:** 屬性本體、字串、後續屬性鏈、預處理指令行、泛型參數都用有界量詞,分支之間互斥(同一段文字只有一種吃法);上限數字由實作量測定、寫進 S4 的測試,照 `KOTLIN_TEST_RE`、`JAVA_TEST_RE` 中段加長度上限的先例。不得用佔有式量詞或原子群組:`TEST_PROFILES` 在模組載入時就引用 `TEST_METHOD_RE`,不能改成 `_lazy_re` 延後編譯,而模組層的 `re.compile` 用了那兩種寫法舊版 Python 會載入失敗。`t_lumos_module_level_regex_loads_on_old_python` 只掃字面 pattern;`TEST_METHOD_RE` 改成從常數組出後不再是字面,那支測試看不到它,所以 S4 那支測試另外用同一個 `_re_has_new_syntax` 斷言 `TEST_METHOD_RE.pattern` 沒有這兩種寫法。
   - **字串裡的反例:** `TEST_PROFILES["csharp-xunit"]` 的 `comment_strip` 設新值 `csharp+strings`:`_strip_test_comments` 認這個值,走 `_strip_c_comments(txt, blank_strings=True, csharp=True)`(選擇點那批的 `_cs_strip_spans`,認 `$`、`$$`、`$@`、`@$`、逐字字串、原始字串)。不用 Java 的 `c-style+strings`,理由見 PRIOR-ART。反例測試走 `discover_test_methods`,不直接對正則跑。
   - **自設正則的剝法:** `TEST_PROFILES["csharp-xunit"]` 另加欄位 `custom_regex_strip: "c-style"`;`_apply_test_overrides` 採用專案自設的 `method_regex` 時,若設定列有 `custom_regex_strip` 就把 `comment_strip` 換成它(自設正則編不過、沒被採用時不換)。理由:自設正則可能從字串取名(例 `[Fact(DisplayName = "…")]`、`[Scenario("…")]`),連字串一起剝會讓它全取不到(r1 設計審 C1、I1,編排者重現)。只放在 C# 那列:Java 採用自設正則時照舊剝字串,不動。所以「專案自設的 `test.method_regex` 照舊優先」的意思是:照舊優先,而且剝法退回升級前的 `c-style`。
   - **收不到假測試的反例:** 寫在註解裡的屬性、寫在字串字面值裡的屬性(含 `@$"…"` 與原始字串)、名字只是包含這些字的別的屬性(例 `[TestFixture]`、`[TestClass]`、`[TestMethodExtension]`)、官方名只出現在非測試屬性的引數裡(例 `[Category(Test.Slow)]`)後面接的方法,都不算測試方法(條款 S6)。
   - **說明字樣:** `attr_hint` 釘死成 `[Fact]/[Theory]/[SkippableFact]/[Test]/[TestCase]/[TestCaseSource]/[TestMethod]/[DataTestMethod](另認名字以 Fact、Theory 結尾的;自訂屬性請設 test.method_regex)`(懸空訊息會印它,順便點出自訂屬性的出口)。斜線列的名字以範圍 1 的清單為準。
   - **已知限制:**
     - 直接對原文跑 `method_re`、不先剝註解的讀者(`_lens_fallback` 的受影響測試那一格),遇到屬性行後面接行尾註解再換行(`[Test] // 說明` 換行接方法)仍收不到。反方向也成立:註解掉的屬性(`// [Test]` 換行接方法)與整段寫在字串裡的屬性加方法簽章,在那一格仍會被收成測試(多收)。讓 `_lens_fallback` 先剝註解會動到比對那邊的範圍,這份不處理。
     - 回傳型別含元組或含空白的泛型(`Task<(int,int)>`、`Task<Dictionary<string, int>>`)不收:MSTest 官方規定測試方法回傳 `void`、`Task`、`ValueTask`。屬性引數方括號兩層以上(`[TestCase(arr[idx[0]])]`)不收。兩者失敗方向都是懸空被擋,不會放過假測試。
   - **同步清單**(也讀 `comment_strip` 加 `method_re` 的讀者,改完要一起看):
     - `_platform_name_files`(殘留索引、pitfalls 分級、涵蓋報告的情境對照):改後 NUnit、MSTest 測試所在的檔會進索引,字串裡的假測試不再進;由 S1 正例那支測試守(預期值表有一列,拿掉這個讀者的新行為要紅)。
     - `_lens_fallback` 受影響測試那一格:跟著新正則跑;NUnit、MSTest 專案這格會從「(0)」變成列出方法,可能出現「識別度不足」;`_LENS_IDENT_RE` 只認 ASCII,非 ASCII 方法名算進未列名的數。寫成已知行為,預期值表有一列 `[manual:]`。
     - `_anchor_migration_hint`:C# 那列沒有 `file_name_match`,平常不讀;專案自設 `file_name_match` 時才讀。
     - S6 的反例只守 `discover_test_methods`。
3. **文件與圖譜。** 在 `Systems/test-profile-multiplatform` 講 `csharp-xunit`=預設(`.cs`/`[Fact]`/…)的那一行補上 NUnit、MSTest、`comment_strip` 的 `csharp+strings` 與 `custom_regex_strip`(自設正則時剝法退回 `c-style`),並新增一行 `WHY:` 記這份的決定(存在性檢查認 NUnit、MSTest、不認自訂屬性;不用 Java 剝法的理由);寫回用 `lumos summary-line` 這類指令改,不手改開頭欄位。`Systems/bound-tests-gate` 不改:它沒有講 `TEST_METHOD_RE` 的行,負責範圍也不含正則怎麼認測試。〈回退〉第 3 步退的就是這兩行。 [noclause:只改 Systems/test-profile-multiplatform 的圖譜文字,沒有程式行為可測;由 lint 與推送前的筆記讀回守]

## 落地順序

REVISIT:[when-file:configs/ast-grep/csharp-choice/rules-choice/api.yml][by:2027-03-31] 選擇點那批合進主線(那次推送帶進這支規則檔)後才開工這份;開工前在主線上重跑 refcheck,確認依賴都在

- **前提:** 選擇點那批([[Projects/CSharp選擇點回指_計劃]] 那批程式,目前在 csharp-l2b-design 分支)先合進主線,這份才開工;在那批的 `TEST_METHOD_RE` 之上改。現在只做設計,實作等選擇點那批合進主線後才動手;開工的回頭條件見本篇〈落地順序〉第一行 REVISIT。
- **依賴項**(那批有、主線還沒有):
  - `TEST_METHOD_RE` 方法名認非 ASCII;
  - `_cs_strip_spans` 與 `_strip_c_comments(csharp=True)`(`comment_strip` 的 `csharp+strings` 走它)。
- **整體順序:** 選擇點那批合進主線 → 這份(共用清單提交)→ [[Projects/CSharp測試比對_計劃]]、[[Projects/CSharp綁定測試讀結果檔_計劃]](兩者互不相依,都依賴這份)。
- **那批被撤回時:** 這份要跟著退,照〈回退〉第 1 步情境②,兄弟兩份一起處理。

## 不做

- **不另做方法名非 ASCII 開頭的測試能綁**(`TEST_METHOD_RE` 那件):[[Projects/CSharp選擇點回指_計劃]] 那批已讓方法名那段改認非 ASCII 開頭,這份不重做,範圍 2 的擴充在那批的正則之上改。
- **不認自訂測試屬性**(存在性檢查):出口是專案自設 `test.method_regex`,剝法退回 `c-style`(範圍 2)。不另開 `test.comment_strip` 覆蓋出口(多一個設定面)。
- **不放寬回傳型別與兩層以上方括號**:照 MSTest 官方規定,寫成已知限制(範圍 2)。
- **總路線第 3 層另外四樣**(專案檔判定、風險分級認 C# 測試路徑、測試範本、測試品質收證吃結果檔)這份也不做,見總綱 [[Projects/CSharp測試守衛_計劃]] 的〈不做〉。

## 實務隱患

- 已排除:金流:這份只改存在性檢查的正則、剝註解方式與說明字樣,不碰收費或扣款
- 已排除:對外送出:這份只讀工作樹裡的測試檔做比對,不對外送出任何東西
- 已排除:不可逆:只改程式裡的正則與設定列,不寫檔、不動資料,還原提交就回原樣
- 守衛面沒有排除:這份改綁定測試閘的存在性檢查。下面逐條寫。
- **存在性檢查認不認得。** 綁定測試閘真跑之前會用 `TEST_METHOD_RE` 查綁的名字存不存在,它現在只認 xunit 的 `[Fact]`/`[Theory]`/`[SkippableFact]`,NUnit、MSTest 的測試照現狀會判懸空(專案可自己設 `test.method_regex`),輪不到讀結果檔;代裁後範圍 2 加認 NUnit `[Test]`/`[TestCase]`/`[TestCaseSource]`、MSTest `[TestMethod]`/`[DataTestMethod]`,連夾預處理指令行、泛型方法、修飾順序任意都認(條款 S1);見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十一項。
- **收到假測試。** 寫在註解、字串裡的屬性,名字只是包含這些字的別的屬性,或引數裡出現官方名的非測試屬性,後面接的方法被認成測試時,綁不存在的名字會被判成存在、走到真跑才判沒證據。處理:`comment_strip` 改 C# 專用的 `csharp+strings`(認 `@$"…"` 與原始字串)、官方名後接 `\b`、逗號合併的前面項目用括號配對跳過,反例見條款 S6。
- **漏認(行尾註解)。** 直接對原文跑 `method_re`、不先剝註解的讀者(`_lens_fallback` 的受影響測試那一格),遇到屬性行後面接行尾註解再換行仍收不到;反過來註解掉或寫在字串裡的屬性在那一格仍會被收成測試。處理:列為已知限制(範圍 2;條款 S1 的預期值)。
- **自訂屬性與自設正則。** MSTest 專案常見自訂屬性繼承 `TestMethodAttribute`(例 `[STATestMethod]`、msal-dotnet 的 `[RunOn(…)]`;MSTest 官方的 MSTEST0057 規則就是寫給這類自訂屬性的),存在性檢查不認,綁它們的會懸空。處理:出口是專案自設 `test.method_regex`,`attr_hint` 在懸空訊息裡點出這個出口;自設正則被採用時剝法退回 `c-style`,從字串取名的自設正則照升級前取得到名字(條款 S3)。
- **效能。** `_lens_fallback` 對原文跑 `finditer`,時限檢查只在檔與檔之間,單支病態檔(上萬行屬性後面沒有方法、屬性沒收尾)打斷不了;正則寫成會回溯的形狀時,每次健檢與推送前都會卡住。處理:範圍 2 的有界量詞加分支互斥,條款 S4 對三種病態形狀量秒數。

## 用詞與出處

- **〈要人裁〉第 N 項、代裁N**:總綱 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第 N 項(一到二十七全文留在總綱;「代裁十六」「代裁:十一甲」這類簡寫同指那一項)。
- **設計審 r1、r2**(不帶「本篇」的):總綱 [[Projects/CSharp測試守衛_計劃]] 拆分前的兩輪設計審;收貨與折法在卷證 `governance/review-reports/CSharp測試守衛/`。
- **r1 設計審(本篇)**:這份拆出後自己的第一輪設計審;收貨與折法在卷證 `governance/review-reports/CSharp測試屬性共用清單/`。席位代號 C=正確性、B=邊界、I=整合、R=資源併發、RB=回滾、A=架構對齊,數字是該席報告裡的序號。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 1 比對與存在性共用同一份基本清單 | 原本範圍 1 與範圍 10 各寫一份清單,寫法不同會分岔;改寫成官方屬性名整個相等加 `Fact`/`Theory` 結尾,刪掉「含 TestMethod 都算」 | 讀卷證:`governance/review-reports/CSharp測試守衛/r2-fold-spec.md` 組五 C8、C10(設計審 r2 正確性席) |
| 1 清單落成具名常數、兩個讀者從它組出 | 兩個讀者(比對那半的 Python 正則、存在性檢查的 `TEST_METHOD_RE`)各寫一份正是會分岔的形狀;本 repo `_INV_TAG_KEYS` 已是一個常數給兩個讀者共用 | 讀碼 2026-12-06:`scripts/lumos` 的 `_INV_TAG_KEYS`;讀卷證:`governance/review-reports/CSharp測試屬性共用清單/r1-fold-spec.md` 組五(r1 設計審 A1、I3) |
| 2 `TEST_METHOD_RE` 屬性清單 | NUnit `[Test]`、`[TestCase]`、`[TestCaseSource]`(單獨出現也是測試),MSTest `[TestMethod]`、`[DataTestMethod]`;屬性可省 `Attribute` 尾、可帶命名空間 | https://docs.nunit.org/articles/nunit/writing-tests/attributes/test.html ;https://docs.nunit.org/articles/nunit/writing-tests/attributes/testcasesource.html ;https://learn.microsoft.com/en-ca/dotnet/Core/testing/unit-testing-mstest-writing-tests (2026-12-06 開過) |
| 2 存在性檢查認 NUnit、MSTest | 現有 `TEST_METHOD_RE` 只認 `[Fact]`/`[Theory]`/`[SkippableFact]`;NUnit `[Test]`/`[TestCase]`、MSTest `[TestMethod]`/`[DataTestMethod]` 專案綁的測試會判懸空被擋 | 代裁 2026-12-06(編排者依使用者「無人值守，你代簽」授權,待使用者複核);讀碼:`scripts/lumos` 的 `TEST_METHOD_RE` |
| 2 正則形狀:預處理指令行、泛型、修飾順序、回傳型別限制 | C# 預處理指令必須獨占一行;NUnit 支援泛型測試方法;C# 修飾順序任意;MSTest 規定測試方法回傳 `void`/`Task`/`ValueTask` | https://learn.microsoft.com/dotnet/csharp/language-reference/preprocessor-directives ;https://docs.nunit.org/articles/nunit/writing-tests/attributes/testcase.html ;https://learn.microsoft.com/dotnet/core/testing/unit-testing-mstest-writing-tests (r1 收貨紀錄〈先查世界〉組三,2026-12-06);編排者重現 `#if` 與泛型兩例現行正則取不到 |
| 2 有界量詞、不用佔有式 | CPython `re` 沒有逾時,做法是改寫正則讓分支互斥;本 repo `KOTLIN_TEST_RE`、`JAVA_TEST_RE` 中段加長度上限;模組層正則不能用佔有式量詞與原子群組 | https://discuss.python.org/t/add-an-opt-in-timeout-parameter-to-re-to-mitigate-catastrophic-backtracking/107766 ;https://rules.sonarsource.com/python/type/Security%20Hotspot/RSPEC-5852 ;https://regular-expressions.info/catastrophic.html (r1 收貨紀錄〈先查世界〉組四);讀碼:`scripts/lumos` 的 `KOTLIN_TEST_RE`,`scripts/test_lumos.py` 的 `t_lumos_module_level_regex_loads_on_old_python` |
| 2 剝字串用 C# 專用的 `csharp+strings` | C# 的 `$@`、`@$` 兩種順序都合法,原始字串用三個以上引號、結尾引號數要相同;一般 C 式剝法兩例都收假漏真,選擇點那批的 `_cs_strip_spans` 兩例都對 | https://learn.microsoft.com/dotnet/csharp/language-reference/tokens/interpolated ;https://learn.microsoft.com/dotnet/csharp/language-reference/proposals/csharp-11.0/raw-string-literal (r1 收貨紀錄〈先查世界〉組二);讀碼 2026-12-06:`scripts/lumos` 的 `_strip_test_comments`、`_strip_c_comments`、`_cs_strip_spans`(選擇點那批 cdd0f361d 版) |
| 2 自設正則時剝法退回 `c-style`、自訂屬性出口 | MSTest 官方允許自訂屬性繼承 `TestMethodAttribute`,MSTest 專案有自訂屬性是常態;自設正則從字串取名時,剝字串後全取不到(編排者重現) | https://learn.microsoft.com/dotnet/core/testing/mstest-analyzers/mstest0057 ;https://learn.microsoft.com/dotnet/core/testing/unit-testing-mstest-writing-tests-attributes (r1 收貨紀錄〈先查世界〉組一);讀碼:`scripts/lumos` 的 `_apply_test_overrides` |
| 2 獨立成先落地的共用提交 | 比對與綁定測試兩份都依賴這份清單,沒獨立出來兩份就不能互不相依 | 讀卷證:`governance/review-reports/CSharp測試守衛/r2-fold-spec.md` 組七 RB3、I9(設計審 r2 回滾席、整合席) |
| 3 寫回 `Systems/test-profile-multiplatform` | 那篇自稱 `test_profile` 機制的權威說明,有 `csharp-xunit`=預設那一行;`Systems/bound-tests-gate` 沒有講 `TEST_METHOD_RE` 的行 | [[Systems/test-profile-multiplatform]]、[[Systems/bound-tests-gate]](讀圖譜 2026-12-06;r1 設計審 A2、I4、RB2,編排者 grep 重現) |

## 驗收條款

- [S1] [scope:1] [scope:2] 當綁的方法掛的是 NUnit 的 `[Test]`、`[TestCase]`、`[TestCaseSource]`(單獨出現也算)或 MSTest 的 `[TestMethod]`、`[DataTestMethod]`,或名字以 `Fact`、`Theory` 結尾的屬性(例 `[WindowsFact]`)(含 `Attribute` 尾、命名空間前綴、屬性引數含一層方括號、同一對方括號裡用逗號合併的屬性、屬性之間夾整行預處理指令、方法名後帶泛型參數、存取修飾後的 `async` 與 `virtual`/`override` 這類修飾順序任意)時,存在性檢查 應 認得它,殘留索引(`_platform_name_files`)應 收進它所在的檔,不得 判懸空。 [test:t_bound_tests_cs_test_method_re_frameworks]
- [S2] [scope:2] 當對 xunit、NUnit、MSTest 各一個多測試專案的真方案跑綁定測試閘時,綁存在的名字 應 不判懸空,綁不存在的名字 應 判懸空(紅)。 [manual:三個框架各建一個含兩個測試專案的方案,各跑綁存在、綁不存在兩次,把 code-loop check 的輸出存進 Verification]
- [S3] [scope:2] 當專案自設 `test.method_regex` 從字串內容取名時,存在性檢查 應 照升級前取得到那個名字,不得 因剝字串而判懸空。 [test:t_bound_tests_cs_custom_regex_keeps_strings]
- [S4] [scope:2] 當輸入是病態形狀時,`TEST_METHOD_RE` 在單一檔上的比對 應 在 1 秒內結束,不得 隨輸入長度超線性成長到秒級;`TEST_METHOD_RE` 的 pattern 也不得 含佔有式量詞或原子群組。 [test:t_bound_tests_cs_test_method_re_bounded]
- [S5] [scope:1] 當基本清單 `_CS_TEST_ATTR_NAMES` 改動時,存在性檢查與比對兩個讀者 應 接受同一組屬性名,不得 一邊改了另一邊沒跟上。(這份落地時先驗 `TEST_METHOD_RE` 恰好接受常數裡的名字加 `Fact`/`Theory` 結尾規則、不接受前綴相符的別名;比對那份落地時在同一支測試補它那邊。) [test:t_bound_tests_cs_attr_names_single_source]
- [S6] [scope:2] 當屬性只出現在註解裡、字串裡(含 `@$"…"`、`$@"…"` 與三個以上引號的原始字串),或是名字只是包含這些字的別的屬性(例 `[TestFixture]`、`[TestClass]`、`[TestMethodExtension]`),或官方名只出現在非測試屬性的引數裡(例 `[Category(Test.Slow)]`)時,後面接的方法 應 不算測試方法(走 `discover_test_methods`),不得 讓綁定測試閘判成存在。 [test:t_bound_tests_cs_test_method_re_negatives]

## 預期值表

「設計」是設計者定的預期;代裁的寫法見〈用詞與出處〉。各列的方法名逐列不重複。

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 自造:`[Test] public void A()`、`[TestCase(1)] public void B()`、`[TestMethod] public void C()`、`[DataTestMethod] public void D()` | 四個名字都認得(存在) | 設計(代裁:十一甲) |
| S6 | 自造:`// [Test]` 註解後接 `public void E()`;字串常值 `var s = "[Test] public void E2()";`(整段屬性加方法簽章都在字串裡);`[TestFixture]`、`[TestClass]`、`[TestMethodExtension]` 後接 `public void F()` | 都不認(判懸空;走 `discover_test_methods`,`comment_strip` 是 `csharp+strings`) | 設計(代裁:十一甲;收不到假測試的反例) |
| S1 | 自造:`[TestCase(new[] {1,2})] public void G(int[] a)`;`[Test]` 後接 `[TestCase(new int[] {1})]` 再接 `public void H(int[] a)`;`[Test] public virtual void V()`;`[NUnit.Framework.TestAttribute] public void J()`;`[TestCaseSource(nameof(Cases))] public void K(int x)` | 都認得(存在) | 設計(代裁十一甲;設計審 r1 正確性、邊界、整合三席) |
| S1 | 自造:`[Test] // 說明` 換行接 `public void L()`,由 `_lens_fallback` 受影響測試那一格直接對原文跑 | 收不到(已知限制,`discover_test_methods` 那條路先剝註解所以認得) | 設計(已知限制,列在範圍 2) |
| S1 | 自造:`[WindowsFact] public void M()`;`[Category("Slow"), Test] public void N()`;`[Priority(1), TestMethod] public void P()` | 都認得(存在) | 設計(同一份基本清單;設計審 r2 正確性席) |
| S1 | 照 msal-dotnet ClientCredentialsTests.NetFwk.cs 的形狀自造:`[TestMethod]` 換行 `#if NET_CORE` 換行 `[Ignore]` 換行 `#endif` 換行 `public async Task Q()` | 認得 `Q` | 設計(r1 設計審 C2、B1;編排者重現現行正則取不到) |
| S1 | 自造:`[Test] public async Task GetStream<T>()` | 認得 `GetStream` | 設計(r1 設計審 C3、B1、I9;編排者重現現行正則取不到) |
| S1 | 自造:`[Test] public async override Task Ov1()`;`[Test] public override async Task Ov2()` | 兩個都認得 | 設計(r1 設計審 C4、B4) |
| S1 | 自造:`[Category("a"), TestCase(1, 2)] public void W(int x, int y)` | 認得 `W` | 設計(r1 設計審 C5) |
| S6 | 自造:`[Category(Test.Slow)] public void X()` | 不認(判懸空) | 設計(r1 設計審 C5:逗號合併的前面項目用括號配對跳過) |
| S6 | 自造:`var s = @$"` 換行 `[Test] public void Z(){}` 換行 `"; [Test] public void Y(){}` | 只得 `Y`(`c-style+strings` 會得 `Z`、漏 `Y`) | 設計(r1 設計審 B2;編排者重現) |
| S6 | 自造:四引號原始字串 `""""` 開頭,內含 `"""` 再接 `[Test] public void Z2(){}`,四引號收尾後接 `[Test] public void Y2(){}` | 只得字串外的 `Y2` | 設計(r1 設計審 B2;編排者重現) |
| S1 | 自造:測試根下一支檔含 `[TestMethod] public void U()`,另一支檔只有 `var s = "[Test] public void U2()";`,走 `_platform_name_files` | `U` 對到第一支檔;`U2` 不進索引(拿掉 `csharp+strings` 或新正則,這列要紅) | 設計(r1 設計審 I5、I6) |
| S1 | 人工:NUnit 專案改動一支被測檔,base 樹測試檔有 `[Test] public void T1()` 與 `[Test] public void 加總()` 都提到它,看 `_lens_fallback` 受影響測試那一格 | 從「(0)」變成列出 `T1`;`加總` 不列、算進未列名的數;命中比例過高時出「識別度不足」那一行(已知行為)。`[manual:對一個 NUnit 小專案跑一次 code-loop 的鏡頭退路,把那一格輸出存進 Verification]` | 設計(r1 設計審 I6;已知行為,列在範圍 2) |
| S3 | 自造:專案自設 `test.method_regex` 為 `\[Fact\(DisplayName\s*=\s*"([^"]+)"\)\]`,測試檔 `[Fact(DisplayName = "計算總額")]` 換行 `public void T(){}` | 得 `計算總額`(拿掉自設正則時退回 `c-style` 那行,得空、這列要紅) | 設計(r1 設計審 C1、I1;編排者重現兩種剝法) |
| S4 | 自造:8000 行 `[TestCase(i, "x")]` 後接一個解析不了的方法 | 1 秒內結束 | 設計(r1 設計審 R1、I2、B3) |
| S4 | 自造:20000 行 `[Test]` 後面沒有方法 | 1 秒內結束 | 設計(r1 設計審 R1、I2、B3) |
| S4 | 自造:4000 行 `[Fact(` 沒收尾 | 1 秒內結束 | 設計(r1 設計審 R1、I2、B3) |
| S4 | 照 npgsql NumericTypeTests.cs 的形狀自造:多個 `[TestCase(…)]` 後接 `public async Task Roundtrip<T>(T v)` | 認得 `Roundtrip`,且 1 秒內結束 | 設計(r1 設計審 R1) |
| S4 | 讀 `TEST_METHOD_RE.pattern` 交給 `_re_has_new_syntax` | 回假(沒有佔有式量詞與原子群組) | 設計(r1 設計審 R2:組出來的 pattern 不在模組層字面掃描範圍) |
| S5 | 自造:`_CS_TEST_ATTR_NAMES` 每個名字各配一支方法 `Attr_<名字>`,另加 `[WindowsFact] public void Attr_WF()`;前綴相符的別名 `[TestCaseX]`、`[FactoryX]` 各接 `public void Alias1()`、`public void Alias2()` | 常數裡每個名字與 `Attr_WF` 都認得;`Alias1`、`Alias2` 不認 | 設計(r1 設計審 A1、I3) |
| S2 | xunit、NUnit、MSTest 各一個兩專案方案 | 綁存在的不判懸空(NUnit、MSTest 靠 S1 認得);綁不存在的懸空(紅,不走到讀結果檔) | 設計(代裁:十一甲);懸空走 `_run_bound_tests` 的非 real 分支(設計審 r1 編排者讀碼) |

## 回退

- **保留:** `TEST_METHOD_RE` 的擴充是先落地的共用提交,保留(代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十八項):退掉會讓期間綁的 NUnit、MSTest 測試全部懸空;S1、S3–S6 與 `Systems/test-profile-multiplatform` 對應文字留著。[[Projects/CSharp測試比對_計劃]]、[[Projects/CSharp綁定測試讀結果檔_計劃]] 任一份整段退都不帶這份。
- **反方向(這份要退或改 `superseded` 之前):** 先確認 [[Projects/CSharp測試比對_計劃]] 與 [[Projects/CSharp綁定測試讀結果檔_計劃]] 已退或尚未落地;已落地的,先把它們引用這份範圍 1(`_CS_TEST_ATTR_NAMES`)與 S1 的地方改指別處(或一起退),不得留下指向作廢清單的引用。
- **這份自己的退法(要人裁定撤掉時才用),逐項:**
  1. `TEST_METHOD_RE` 分兩種情境改回:
     - ①只退這份(選擇點那批還在)→ 改回選擇點那批的版本;
     - ②選擇點那批也被撤回 → 改回主線舊版(方法名只認 ASCII 開頭),並照〈落地順序〉兄弟兩份一起處理。
     兩種情境都要:`TEST_PROFILES["csharp-xunit"]` 的 `comment_strip` 與 `custom_regex_strip` 拿掉(回到預設 `c-style`)、`attr_hint` 改回只列 xunit 三個、`_strip_test_comments` 拿掉 `csharp+strings` 那支、`_apply_test_overrides` 拿掉換剝法那幾行;`_CS_TEST_ATTR_NAMES` 在比對那半沒用到時一起拿掉(用到時照上面反方向那條先處理)。
  2. 綁的測試 `t_bound_tests_cs_test_method_re_frameworks`、`t_bound_tests_cs_custom_regex_keeps_strings`、`t_bound_tests_cs_test_method_re_bounded`、`t_bound_tests_cs_attr_names_single_source`、`t_bound_tests_cs_test_method_re_negatives` 刪掉(改測試檔先 `lumos anchor approve`),或本計劃改 `superseded`,不留指向已刪測試的綁定。
  3. `Systems/test-profile-multiplatform` 講 `csharp-xunit` 的那一行改回,刪掉這份新增的那行 `WHY:`。
  4. 期間綁了 NUnit、MSTest 測試的消費專案會變成懸空被擋:回退那次的發布說明寫明 NUnit、MSTest 綁定會變懸空,出口是專案自設 `test.method_regex`(既有出口),不替人改設定。(工具鏈看不到消費專案的帳,不點名個別專案。)
- **只退剝法時**(`comment_strip` 回 `c-style`,正則擴充保留):`custom_regex_strip` 一起拿掉(剝法已是 `c-style`,它沒有作用);反例測試 `t_bound_tests_cs_test_method_re_negatives` 刪掉或標過期(其中註解、別名、`[Category(Test.Slow)]` 那幾列不靠剝字串,要留就搬進正例那支當反向斷言);正例測試 `t_bound_tests_cs_test_method_re_frameworks` 保留,但預期值表 `_platform_name_files` 那列的「`U2` 不進索引」要改掉;`t_bound_tests_cs_custom_regex_keeps_strings` 照綠、保留。
- **選擇點那批被撤回時:** 這份疊在那批的正則與剝法之上(〈落地順序〉),要跟著退,照上面第 1 步情境②逐項。

## 原計劃條款對照

條款從 S1 重編,測試名不改。原計劃其他條款在 [[Projects/CSharp測試比對_計劃]] 與 [[Projects/CSharp綁定測試讀結果檔_計劃]]。

| 新 | ← 原 | 註 |
|---|---|---|
| S1 | S38 | 範圍標記從 10 改成 1 與 2(基本清單與 `TEST_METHOD_RE` 擴充兩項都靠它驗);r1 設計審拆成正例(S1,測試名不改)與反例(S6),正例另補預處理指令行、泛型、修飾順序、殘留索引 |
| S2 | S29 拆出的一半 | 原 S29 拆兩半:綁不存在判懸空(存在性)到這裡;綁存在判綠、篩選選不到判沒證據到 [[Projects/CSharp綁定測試讀結果檔_計劃]] S3;保留(`[manual:]` 真方案驗收) |
| S3 | — | r1 設計審新增(自設正則時剝法退回 `c-style`) |
| S4 | — | r1 設計審新增(病態輸入 1 秒內、pattern 不用佔有式) |
| S5 | — | r1 設計審新增(基本清單單一來源) |
| S6 | S38 的反例那半 | r1 設計審新增(從 S1 拆出,另補 `@$`、原始字串、`[Category(Test.Slow)]`) |

## 審計修正紀錄

拆分自總綱 [[Projects/CSharp測試守衛_計劃]](2026-12-06),之前的修正紀錄見總綱。

### r1 設計審(2026-12-06)

六席(正確性、邊界、整合、資源併發、回滾、架構對齊)共 29 條、major 11 條,全部折入;收貨與折入規格見卷證 `governance/review-reports/CSharp測試屬性共用清單/`。代決項(下面標「代決」的)是編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核。

- **組一 自設正則與剝字串、自訂屬性出口(C1、I1、C6、I8、RB5):** 範圍 2 加 `custom_regex_strip: "c-style"`,自設正則被採用時剝法退回升級前(代決:只放 C# 那列、不動 Java、不開 `test.comment_strip`);新條款 S3;〈實務隱患〉補自訂屬性與出口;`attr_hint` 釘死字串並點出 `test.method_regex`(代決);〈回退〉第 4 步改成發布說明寫明,不點名消費專案。
- **組二 C# 專用剝字串(B2):** `comment_strip` 改用新值 `csharp+strings`,走選擇點那批的 `_cs_strip_spans`(代決);〈現況〉補一列;PRIOR-ART 補不照抄 Java 的理由;預期值表補 `@$` 與四引號原始字串兩列反例。
- **組三 正則形狀(C2–C5、B1、B4、I9):** 範圍 2 補整行預處理指令、泛型參數、修飾順序任意(明列修飾)、逗號合併前面項目用括號配對跳過;已知限制補回傳型別與兩層方括號(代決:照 MSTest 規定不放寬);預期值表補五列。
- **組四 效能(R1、R2、I2、B3):** 範圍 2 加有界量詞與分支互斥、不用佔有式(代決:上限由實作量測定);〈實務隱患〉補效能;新條款 S4,預期值表補四列。另補一處:`TEST_METHOD_RE` 從常數組出後不再是字面 pattern,`t_lumos_module_level_regex_loads_on_old_python` 看不到它,改由 S4 那支測試自己斷言沒有佔有式寫法(預期值表一列)。
- **組五 共用清單單一來源(A1、I3):** 範圍 1 落成具名常數 `_CS_TEST_ATTR_NAMES`;新條款 S5;摘要與白話改成實際兩個讀者;兄弟 [[Projects/CSharp測試比對_計劃]] 範圍 1 那句改成照這個常數、`git grep -E` 只當預篩。
- **組六 落點與圖譜(A2、I4、RB2):** 範圍 3 改寫 `Systems/test-profile-multiplatform`(補一行、加一行 `WHY:`),不改 `Systems/bound-tests-gate`(代決:`lands_in` 由編排者改);〈回退〉第 3 步跟著改,不寫 `decision-add`。
- **組七 回退(RB1、RB3、RB4):** 〈回退〉加反方向一項、只退剝法一項;第 1 步分兩種情境;S1 拆成正例 S1 與反例 S6;〈原計劃條款對照〉補 S3–S6。
- **組八 同步清單與預期值表(I5、I6、R3):** 同步清單改寫 `_anchor_migration_hint`(平常不讀)、`_platform_name_files`(預期值表一列)、`_lens_fallback`(已知行為,預期值表一列 `[manual:]`);預期值表方法名逐列不重複(`virtual` 那列改名 `V`)。
