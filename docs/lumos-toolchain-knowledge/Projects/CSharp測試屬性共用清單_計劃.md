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
  - Systems/bound-tests-gate
related:
  - "[[Projects/CSharp測試守衛_計劃]]"
  - "[[Projects/CSharp測試比對_計劃]]"
  - "[[Projects/CSharp綁定測試讀結果檔_計劃]]"
  - "[[Projects/CSharp選擇點回指_計劃]]"
---
# CSharp測試屬性共用清單_計劃

(第 3 層定稿草稿,拆分自總綱 [[Projects/CSharp測試守衛_計劃]](2026-12-06)。這份以 [[Projects/CSharp選擇點回指_計劃]] 那批程式先合進主線為前提,見〈落地順序〉。)

## 摘要

- **做一件事。** 綁定測試閘的存在性檢查(`TEST_METHOD_RE`)開始認 NUnit 與 MSTest 的測試屬性,並訂出 C# 測試屬性的「同一份基本清單」,給 [[Projects/CSharp測試比對_計劃]](比對認測試檔)與 [[Projects/CSharp綁定測試讀結果檔_計劃]](綁定測試)共用。
- **前提:** 選擇點那批([[Projects/CSharp選擇點回指_計劃]] 的程式)先合進主線;這份是先落地的共用清單提交,另兩份都依賴它(〈落地順序〉)。
- **代裁:** 存在性檢查也認 NUnit 與 MSTest([[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十一項)、綁定測試那份退回時這份保留(第十八項),都是編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核。

## 白話

lumos 真的跑合約綁的那支 C# 測試之前,會先查那個測試名字在程式裡存不存在。這道查法現在只認 xunit 的寫法,NUnit、MSTest 的測試一律當成不存在而擋下。這份讓它也認另外兩家,同時把「哪些屬性算測試」寫成一份清單,比對那份與綁定測試那份都照它。

## 為什麼

- **NUnit、MSTest 的測試綁不上。** 綁定測試閘真跑之前會用 `TEST_METHOD_RE` 查綁的名字存不存在,它現在只認 xunit 的 `[Fact]`/`[Theory]`/`[SkippableFact]`,NUnit、MSTest 的測試照現狀會判懸空(專案可自己設 `test.method_regex`),輪不到讀結果檔。
- **不另案。** 另案(S2 只驗 xunit,NUnit 與 MSTest 只驗結果檔讀法)會讓 NUnit、MSTest 專案綁的測試一律懸空被擋([[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十一項)。
- **先落地、只一份。** 比對與綁定測試兩份都要認 C# 測試屬性,各寫一份清單會分岔;獨立成先落地的共用提交,另兩份才能互不相依(總綱〈審計修正紀錄〉設計審 r2 組七)。

PRIOR-ART: 同 repo 沿用三樣——選擇點那批的 `TEST_METHOD_RE`(方法名那段已認非 ASCII,在它之上改)、Java 那列已用的 `comment_strip` `c-style+strings`、`discover_test_methods` 先剝註解再比對的讀法;屬性清單照 NUnit 與 MSTest 官方文件(〈依據來源〉)。世界解是各框架用 Roslyn 認測試方法,要裝 .NET SDK,零依賴家規不用(同 [[Projects/CSharp測試比對_計劃]]〈不做〉不用 Roslyn)。

RETIRE-IF: `scripts/lumos` 的 `TEST_PROFILES["csharp-xunit"]` 不再以 `TEST_METHOD_RE` 當 `method_re`(存在性檢查改用別的認法,例如改讀語法樹)時,這份的正則擴充與綁它的測試 `t_bound_tests_cs_test_method_re_frameworks` 一起撤;判法是機械的:讀那一列的 `method_re` 指向誰。[[Projects/CSharp測試比對_計劃]]、[[Projects/CSharp綁定測試讀結果檔_計劃]] 任一份退回時這份不撤(〈回退〉)。

## 現況(讀選擇點那批 cdd0f361d 的 `scripts/lumos` 得到的;主線的 `TEST_METHOD_RE` 方法名那段還只認 ASCII 開頭)

| 項目 | 現況 | 怎麼知道的 |
|---|---|---|
| 存在性檢查的正則 | `TEST_METHOD_RE` 只認 `[Fact]`/`[Theory]`/`[SkippableFact]`(後接 `\b`,屬性引數是「不含 `]` 的任意字」),後面可接多個屬性;存取修飾之後只允許 `async`;方法名那段認非 ASCII 開頭(選擇點那批) | 讀碼(選擇點那批) |
| 剝註解 | `TEST_PROFILES["csharp-xunit"]` 沒設 `comment_strip`,`discover_test_methods` 取預設 `c-style`(不剝字串);Java 那列是 `c-style+strings` | 讀碼(選擇點那批) |
| 說明字樣 | `TEST_PROFILES["csharp-xunit"]` 的 `attr_hint` 只列 `[Fact]/[Theory]/[SkippableFact]` | 讀碼(選擇點那批) |

## 範圍

1. **同一份基本清單。**
   - C# 測試屬性的基本清單只訂這一份,比對([[Projects/CSharp測試比對_計劃]] 範圍 1)與綁定測試的存在性檢查(範圍 2 的 `TEST_METHOD_RE`)都照它:官方屬性名整個相等——`Fact`、`Theory`、`SkippableFact`、`Test`、`TestCase`、`TestCaseSource`(單獨出現也算,NUnit 如此)、`TestMethod`、`DataTestMethod`——加上名字以 `Fact`、`Theory` 結尾的(例 `WindowsFact`);可帶 `Attribute` 尾與命名空間前綴(例 `NUnit.Framework.Test`)。名字只是含 `TestMethod` 的不算。**差異:** 比對那邊另加從被比那一版找到的自訂屬性([[Projects/CSharp測試比對_計劃]] 範圍 1 第 1 步);綁定測試的存在性檢查(範圍 2)不認自訂屬性。

2. **存在性檢查也認 NUnit 與 MSTest**(代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十一項):`TEST_METHOD_RE` 在選擇點那批的版本(方法名那段已認非 ASCII)之上改(rebase),不要用主線舊版。這一項(連 S1 的測試與 `comment_strip` 改動)獨立成一個先落地的共用提交,[[Projects/CSharp測試比對_計劃]] 與 [[Projects/CSharp綁定測試讀結果檔_計劃]] 都依賴它(〈落地順序〉)。
   - 屬性清單是範圍 1 的同一份基本清單:官方屬性名整個相等(原有的 `Fact`、`Theory`、`SkippableFact`,加 `Test`、`TestCase`、`TestCaseSource`、`TestMethod`、`DataTestMethod`),加上名字以 `Fact`、`Theory` 結尾的(例 `[WindowsFact]`);可帶 `Attribute` 尾、可帶命名空間前綴(`NUnit.Framework.Test`);官方名後面接 `\b`,不吃前綴相符的別名。`TestCaseSource` 單獨出現算測試(NUnit 如此)。存在性檢查不認自訂屬性(比對那邊才認,[[Projects/CSharp測試比對_計劃]] 範圍 1)。
   - 同一對方括號裡用逗號合併的屬性也認(`[Category("Slow"), Test]`、`[Priority(1), TestMethod]`)。
   - 屬性引數允許一層方括號(`new[] {1,2}`、`"a]b"` 這類):屬性那段與後續屬性那段從「不含 `]` 的任意字」改成能吃一層巢狀方括號與字串常值的形狀;存取修飾之後允許 `static`、`virtual`、`override`、`sealed`、`new`、`unsafe` 這類修飾(`public virtual void A()`)。其餘結構(`async`、回傳型別、方法名)照舊。新增的括號一律用非擷取 `(?:…)`:`_test_name_of_match` 取第一個非空的擷取群組當方法名,`TEST_METHOD_RE.findall` 的既有測試也要求只有一個擷取群組;多一個擷取群組,方法名就會被屬性名蓋掉。
   - **字串裡的反例:** `TEST_PROFILES["csharp-xunit"]` 的 `comment_strip` 改成 `c-style+strings`(同 Java),反例測試走 `discover_test_methods`,不直接對正則跑。
   - **收不到假測試的反例:** 寫在註解裡的屬性、寫在字串字面值裡的屬性、名字只是包含這些字的別的屬性(例 `[TestFixture]`、`[TestClass]`、`[TestMethodExtension]`)後面接的方法,都不算測試方法;專案自設的 `test.method_regex` 照舊優先。
   - 已知限制:直接對原文跑 `method_re`、不先剝註解的讀者(`_lens_fallback` 的受影響測試那一格),遇到屬性行後面接行尾註解再換行(`[Test] // 說明` 換行接方法)仍收不到。反方向也成立:註解掉的屬性(`// [Test]` 換行接方法)與整段寫在字串裡的屬性加方法簽章,在那一格仍會被收成測試(多收)。讓 `_lens_fallback` 先剝註解會動到比對那邊的範圍,這份不處理。
   - 同步清單:`TEST_PROFILES["csharp-xunit"]` 的 `attr_hint` 說明字樣改成含 NUnit、MSTest;`_lens_fallback` 受影響測試那一格跟著新正則跑,要一起看;`_anchor_migration_hint` 用的錨點對照表與 `_platform_name_files`(殘留索引與涵蓋報告的情境對照)也讀 `comment_strip` 加 `method_re`,改 `comment_strip` 之後它們不再收字串裡的假測試,由 S1 的反例那一列守(反例改成整段在字串裡的形式)。
3. **文件與圖譜。** `Systems/bound-tests-gate` 裡講 `TEST_METHOD_RE` 只認 xunit 那幾行改成講同一份基本清單(認 NUnit、MSTest、`Fact`/`Theory` 結尾),並寫明存在性檢查不認自訂屬性;寫回用 `lumos summary-line` 這類指令改,不手改開頭欄位。〈回退〉第 3 步退的就是這幾行。 [noclause:只改圖譜文字,沒有程式行為可測;由 lint 與推送前的筆記讀回守]

## 落地順序

REVISIT:[when-file:configs/ast-grep/csharp-choice/rules-choice/api.yml][by:2027-03-31] 選擇點那批合進主線(那次推送帶進這支規則檔)後才開工這份;開工前在主線上重跑 refcheck,確認依賴都在

- **前提:** 選擇點那批([[Projects/CSharp選擇點回指_計劃]] 那批程式,目前在 csharp-l2b-design 分支)先合進主線,這份才開工;在那批的 `TEST_METHOD_RE` 之上改。現在只做設計,實作等選擇點那批合進主線後才動手;開工的回頭條件見本篇〈落地順序〉第一行 REVISIT。
- **依賴項**(那批有、主線還沒有):
  - `TEST_METHOD_RE` 方法名認非 ASCII;
- **整體順序:** 選擇點那批合進主線 → 這份(共用清單提交)→ [[Projects/CSharp測試比對_計劃]]、[[Projects/CSharp綁定測試讀結果檔_計劃]](兩者互不相依,都依賴這份)。
- **那批被撤回時:** 這份要跟著退(〈回退〉)。

## 不做

- **不另做方法名非 ASCII 開頭的測試能綁**(`TEST_METHOD_RE` 那件):[[Projects/CSharp選擇點回指_計劃]] 那批已讓方法名那段改認非 ASCII 開頭,這份不重做,範圍 2 的擴充在那批的正則之上改。
- **總路線第 3 層另外四樣**(專案檔判定、風險分級認 C# 測試路徑、測試範本、測試品質收證吃結果檔)這份也不做,見總綱 [[Projects/CSharp測試守衛_計劃]] 的〈不做〉。

## 實務隱患

- 已排除:金流:這份只改存在性檢查的正則、剝註解方式與說明字樣,不碰收費或扣款
- 已排除:對外送出:這份只讀工作樹裡的測試檔做比對,不對外送出任何東西
- 已排除:不可逆:只改程式裡的正則與設定列,不寫檔、不動資料,還原提交就回原樣
- 守衛面沒有排除:這份改綁定測試閘的存在性檢查。下面逐條寫。
- **存在性檢查認不認得。** 綁定測試閘真跑之前會用 `TEST_METHOD_RE` 查綁的名字存不存在,它現在只認 xunit 的 `[Fact]`/`[Theory]`/`[SkippableFact]`,NUnit、MSTest 的測試照現狀會判懸空(專案可自己設 `test.method_regex`),輪不到讀結果檔;代裁後範圍 2 加認 NUnit `[Test]`/`[TestCase]`、MSTest `[TestMethod]`/`[DataTestMethod]`,收不到假測試的反例見條款 S1;見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十一項。
- **收到假測試。** 寫在註解、字串裡的屬性,或名字只是包含這些字的別的屬性後面接的方法,被認成測試時,綁不存在的名字會被判成存在、走到真跑才判沒證據。處理:`comment_strip` 改 `c-style+strings`、官方名後接 `\b`,反例見條款 S1。
- **漏認(行尾註解)。** 直接對原文跑 `method_re`、不先剝註解的讀者(`_lens_fallback` 的受影響測試那一格),遇到屬性行後面接行尾註解再換行仍收不到;反過來註解掉或寫在字串裡的屬性在那一格仍會被收成測試。處理:列為已知限制(範圍 2;條款 S1 的預期值)。

## 用詞與出處

- **〈要人裁〉第 N 項、代裁N**:總綱 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第 N 項(一到二十七全文留在總綱;「代裁十六」「代裁:十一甲」這類簡寫同指那一項)。
- **設計審 r1、r2**:總綱 [[Projects/CSharp測試守衛_計劃]] 拆分前的兩輪設計審;收貨與折法在卷證 `governance/review-reports/CSharp測試守衛/`。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 1 比對與存在性共用同一份基本清單 | 原本範圍 1 與範圍 10 各寫一份清單,寫法不同會分岔;改寫成官方屬性名整個相等加 `Fact`/`Theory` 結尾,刪掉「含 TestMethod 都算」 | 讀卷證:`governance/review-reports/CSharp測試守衛/r2-fold-spec.md` 組五 C8、C10(設計審 r2 正確性席) |
| 2 `TEST_METHOD_RE` 屬性清單 | NUnit `[Test]`、`[TestCase]`、`[TestCaseSource]`(單獨出現也是測試),MSTest `[TestMethod]`、`[DataTestMethod]`;屬性可省 `Attribute` 尾、可帶命名空間 | https://docs.nunit.org/articles/nunit/writing-tests/attributes/test.html ;https://docs.nunit.org/articles/nunit/writing-tests/attributes/testcasesource.html ;https://learn.microsoft.com/en-ca/dotnet/Core/testing/unit-testing-mstest-writing-tests (2026-12-06 開過) |
| 2 存在性檢查認 NUnit、MSTest | 現有 `TEST_METHOD_RE` 只認 `[Fact]`/`[Theory]`/`[SkippableFact]`;NUnit `[Test]`/`[TestCase]`、MSTest `[TestMethod]`/`[DataTestMethod]` 專案綁的測試會判懸空被擋 | 代裁 2026-12-06(編排者依使用者「無人值守，你代簽」授權,待使用者複核);讀碼:`scripts/lumos` 的 `TEST_METHOD_RE` |
| 2 剝字串用 `c-style+strings` | Java 那列已用 `c-style+strings`;`discover_test_methods` 照設定列的 `comment_strip` 剝 | 讀碼 2026-12-06:`scripts/lumos` 的 `TEST_PROFILES`、`discover_test_methods`(選擇點那批 cdd0f361d 版) |
| 2 獨立成先落地的共用提交 | 比對與綁定測試兩份都依賴這份清單,沒獨立出來兩份就不能互不相依 | 讀卷證:`governance/review-reports/CSharp測試守衛/r2-fold-spec.md` 組七 RB3、I9(設計審 r2 回滾席、整合席) |

## 驗收條款

- [S1] [scope:1] [scope:2] 當綁的方法掛的是 NUnit 的 `[Test]`、`[TestCase]`、`[TestCaseSource]`(單獨出現也算)或 MSTest 的 `[TestMethod]`、`[DataTestMethod]`,或名字以 `Fact`、`Theory` 結尾的屬性(例 `[WindowsFact]`)(含 `Attribute` 尾、命名空間前綴、屬性引數含一層方括號、同一對方括號裡用逗號合併的屬性、存取修飾後帶 `virtual` 這類修飾)時,存在性檢查 應 認得它;當屬性只出現在註解裡、字串裡,或是名字只是包含這些字的別的屬性(例 `[TestFixture]`、`[TestClass]`、`[TestMethodExtension]`)時,後面接的方法 應 不算測試方法,不得 讓綁定測試閘判成存在(反例走 `discover_test_methods`)。 [test:t_bound_tests_cs_test_method_re_frameworks]
- [S2] [scope:2] 當對 xunit、NUnit、MSTest 各一個多測試專案的真方案跑綁定測試閘時,綁存在的名字 應 不判懸空,綁不存在的名字 應 判懸空(紅)。 [manual:三個框架各建一個含兩個測試專案的方案,各跑綁存在、綁不存在兩次,把 code-loop check 的輸出存進 Verification]

## 預期值表

「設計」是設計者定的預期;代裁的寫法見〈用詞與出處〉。

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 自造:`[Test] public void A()`、`[TestCase(1)] public void B()`、`[TestMethod] public void C()`、`[DataTestMethod] public void D()` | 四個名字都認得(存在) | 設計(代裁:十一甲) |
| S1 | 自造:`// [Test]` 註解後接 `public void E()`;字串常值 `var s = "[Test] public void E2()";`(整段屬性加方法簽章都在字串裡);`[TestFixture]`、`[TestClass]`、`[TestMethodExtension]` 後接 `public void F()` | 都不認(判懸空;走 `discover_test_methods`,`comment_strip` 是 `c-style+strings`) | 設計(代裁:十一甲;收不到假測試的反例) |
| S1 | 自造:`[TestCase(new[] {1,2})] public void G(int[] a)`;`[Test]` 後接 `[TestCase(new int[] {1})]` 再接 `public void H(int[] a)`;`[Test] public virtual void A()`;`[NUnit.Framework.TestAttribute] public void J()`;`[TestCaseSource(nameof(Cases))] public void K(int x)` | 都認得(存在) | 設計(代裁十一甲;設計審 r1 正確性、邊界、整合三席) |
| S1 | 自造:`[Test] // 說明` 換行接 `public void L()`,由 `_lens_fallback` 受影響測試那一格直接對原文跑 | 收不到(已知限制,`discover_test_methods` 那條路先剝註解所以認得) | 設計(已知限制,列在範圍 2) |
| S1 | 自造:`[WindowsFact] public void M()`;`[Category("Slow"), Test] public void N()`;`[Priority(1), TestMethod] public void P()` | 都認得(存在) | 設計(同一份基本清單;設計審 r2 正確性席) |
| S2 | xunit、NUnit、MSTest 各一個兩專案方案 | 綁存在的不判懸空(NUnit、MSTest 靠 S1 認得);綁不存在的懸空(紅,不走到讀結果檔) | 設計(代裁:十一甲);懸空走 `_run_bound_tests` 的非 real 分支(設計審 r1 編排者讀碼) |

## 回退

- **保留:** `TEST_METHOD_RE` 的擴充是先落地的共用提交,保留(代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十八項):退掉會讓期間綁的 NUnit、MSTest 測試全部懸空;S1 與 `Systems/bound-tests-gate` 對應文字留著。[[Projects/CSharp測試比對_計劃]]、[[Projects/CSharp綁定測試讀結果檔_計劃]] 任一份整段退都不帶這份。
- **這份自己的退法(要人裁定撤掉時才用),逐項:**
  1. `TEST_METHOD_RE` 改回選擇點那批的版本;`TEST_PROFILES["csharp-xunit"]` 的 `comment_strip` 拿掉(回到預設 `c-style`)、`attr_hint` 改回只列 xunit 三個;
  2. S1 綁的測試 `t_bound_tests_cs_test_method_re_frameworks` 刪掉(改測試檔先 `lumos anchor approve`),或本計劃改 `superseded`,不留指向已刪測試的綁定;
  3. `Systems/bound-tests-gate` 這份加的文字改回或標作廢,決策紀錄用 `lumos decision-add` 記一筆翻回;
  4. 期間綁了 NUnit、MSTest 測試的消費專案會變成懸空被擋:回退那次的說明點名,教它們自設 `test.method_regex`(既有出口),不替人改設定。
- **選擇點那批被撤回時:** 這份疊在那批的正則之上(〈落地順序〉),要跟著退,照上面逐項。

## 原計劃條款對照

條款從 S1 重編,測試名不改。原計劃其他條款在 [[Projects/CSharp測試比對_計劃]] 與 [[Projects/CSharp綁定測試讀結果檔_計劃]]。

| 新 | ← 原 | 註 |
|---|---|---|
| S1 | S38 | 範圍標記從 10 改成 1 與 2(基本清單與 `TEST_METHOD_RE` 擴充兩項都靠它驗) |
| S2 | S29 拆出的一半 | 原 S29 拆兩半:綁不存在判懸空(存在性)到這裡;綁存在判綠、篩選選不到判沒證據到 [[Projects/CSharp綁定測試讀結果檔_計劃]] S3 |

## 審計修正紀錄

拆分自總綱 [[Projects/CSharp測試守衛_計劃]](2026-12-06),之前的修正紀錄見總綱。
