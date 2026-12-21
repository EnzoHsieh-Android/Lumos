---
type: project
status: doing
created: 2026-12-21
updated: 2026-12-21
tags:
  - type/project
  - status/doing
  - scope/guards-gates
lands_in:
  - Systems/test-guard
  - Systems/test-quality-cli
related:
  - "[[Projects/CSharp測試比對_計劃]]"
  - "[[Projects/CSharp測試屬性共用清單_計劃]]"
  - "[[Projects/測試訊號三條補強_計劃]]"
---
# CSharp測試比對第二版_計劃

## 白話

推送前有一道「測試有沒有被偷改弱」的比對([[Systems/test-guard]]),像校對員拿新舊兩版考卷對照:答案被改了嗎、題目被劃掉了嗎、整題被標成「免考」了嗎。這道比對現在只看得懂 Kotlin 與 Java,C# 的測試檔直接略過,只在旁邊講一句「沒比過」。

這份教它看 C#:xUnit、NUnit、MSTest 三家的測試方法,加上 FluentAssertions、Shouldly、Moq、NSubstitute 的常見寫法。做法是沿用 Kotlin 那條現成的比對流程,只換「怎麼從 C# 原文切出測試方法、斷言、跳過與資料列」這一段;Kotlin 有的每條規則,C# 能對應的都接上,對應不了的寫進「抓不到」清單。

## 需求原話

- 主人 2026-12-21(經編排者派工詞轉達):「C# 測試防竄改要做」。
- 派工詞另寫:C# 要涵蓋 xUnit、NUnit、MSTest 常見寫法(`[Fact]`/`[Theory]`/`[InlineData]`、`[Test]`/`[TestCase]`、`[TestMethod]`/`[DataRow]`、Skip/Ignore、FluentAssertions、`Assert.*`);Kotlin 現有規則是對照基準;逐條做不到的要在輸出的已知限制裡講明;參數化測試刪資料列(實驗報告 R9)能做就做;數內部協作者呼叫次數(R7)不在這次範圍。
- 編排者 2026-12-21 轉來主人要的 X 調研三點(只讀,不在 repo:編排者機器上的 `reports/2026-12-21-x-research-choice-points-test-quality.md`):同一行把嚴格相等換成只檢查有值(`Assert.Equal` 換 `Assert.NotNull`)只數斷言數量抓不到;AI 被要求修紅測試時會加略過條件(`Skip=`、`[Ignore]`、`Assert.Inconclusive`、條件式 return);新寫的 C# 測試只有「有值」斷言時也要報(Kotlin 另案)。
- 實驗報告(只讀,不在 repo)2026-12-20 第 5 節:臨時小專案放 3 支 C# 壞測試(斷言包在 if 裡、catch 裡只印出例外、斷言寫在 catch 裡而 try 沒有失敗),`lumos test-guard` 全部沒比;建議清單 R6 寫「先做最常見的三種:跳過(`[Fact(Skip=…)]`)、沒有斷言、例外被吞(含 catch 裡只印 log)」。

## 為什麼

- **C# 測試檔現在完全沒比。** `_TG_SRC_EXTS` 只有 `.kt`、`.java`;AI 改 C# 測試讓它變綠,這道閘看不到,只有宣告了測試平台的專案會多印一句「沒比過」。
- **為什麼換形狀、不照第一版計劃。** 第一版 [[Projects/CSharp測試比對_計劃]] 用 ast-grep 切語法樹、另開「只提醒」一級與彙總事件,設計審跑了四輪、累計折入 158 條仍有重大發現,跑滿回顧點名「每輪新加的機制都變成下一輪的新審查面」(卷證 `governance/review-reports/CSharp測試比對/cap-retro.json`);當時的裁定是第四輪還有重大就停。這份改成**不加新機制**:沿用 Kotlin 比對的同一套流程、候選、指紋、放行與新增告警閘,C# 只多一個切法前端;C# 剝註解與字串的掃描(`_strip_c_comments(…, csharp=True)`)選擇點那批已經做好並上線。代裁理由見〈代簽代裁〉第 1 項。

PRIOR-ART:世界上 C# 的測試品質工具都只看單一版本——xNose(ICSE 2024 海報,Roslyn 語法樹,16 種測試壞味道,只認 xUnit)、各框架官方分析器(xunit 的 xUnit1004 跳過、xUnit1048 async void;MSTest 的 MSTEST0002 類別、MSTEST0003 方法形狀;NUnit 的 NUnit1026 非 public),沒有「比兩版抓測試被改弱」的現成 .NET 工具 [出處:〈依據來源〉前四列] [因:單一版本那幾條(沒執行、跳過)的判準照分析器文件寫;比兩版的部分沿用 Kotlin 同一套] [不選:接 Roslyn 或 ast-grep(第一版走過,四輪不收斂;Roslyn 要 .NET 執行環境,零依賴家規下推送閘不能假設有)]
RETIRE-IF:C# 段上線 12 週後,至少兩個接上的 C# 專案裡,某一條規則在 C# 檔上的 `lint-waive` 放行累計至少 20 筆、抽 10 筆有一半以上是誤報 → 那一條的 C# 判法重寫或從 C# 拿掉(Kotlin 不動);整個 C# 段 12 週零命中而且兩個專案都有改過 C# 測試 → 評估整段拿掉。
REVISIT:2027-03-31 數接上的 C# 專案裡各條 C# 候選的放行筆數與誤報比例,照上面 RETIRE-IF 判;沒有兩個專案接上就把這行延 12 週並寫明理由

## 用詞

- **C# 測試檔**:副檔名 `.cs`(大小寫不分)、新舊兩版任一版剝掉註解與字串後,有「`[` 或 `,` 之後(可隔空白)接測試屬性名」的那支檔。測試屬性名只經 `_cs_test_attr_pattern()` 判(單一來源 [[Projects/CSharp測試屬性共用清單_計劃]]:`Fact`、`Theory`、`SkippableFact`、`Test`、`TestCase`、`TestCaseSource`、`TestMethod`、`DataTestMethod`,以 `Fact`、`Theory` 結尾的名字,可帶 `Attribute` 尾、命名空間與 `global::`)。不看路徑、不看專案檔。
- **測試方法**:全庫共用的測試方法正則(`_cs_test_method_pattern()` 組出的 `TEST_METHOD_RE`:測試屬性、後續屬性、修飾字、回傳型別、方法名、`(`)比得中的方法,再往前收緊鄰的屬性區段(`[InlineData]` 寫在 `[Theory]` 上面);切法跟細節出處檢查的 `_so_cs_functions` 共用同一支核心(〈範圍〉第 2 項)。比對這邊多一個條件:存取修飾字可以省略(`[Test] void A()` 也要認得,`tq/not-run` 要抓它)。
- **方法本體**:參數列右括號之後(跳過 `where` 限制)的 `{…}` 整段,或 `=> …;` 運算式本體。
- **函式鍵**:類別路徑 + `.` + 方法名 + `(` + 參數型別清單 + `)`。類別路徑 = 命名空間(區塊或檔案範圍)+ 外層類別(巢狀由外到內);參數型別清單取每個參數去掉預設值與參數名、去空白;多載因此各自一個鍵。同一鍵出現第二次(例如 `#if`/`#else` 兩邊各一份)加 `#2`。
- **身分**:候選指紋裡的 ident(同 Kotlin `_tg_cand`);跳過這類「數次數」的規則,同一個身分在新版出現的次數比舊版多才報。
- **誠實層**:宣告了某語言、但比對沒認得的檔,在輸出裡講「沒比過」那一段([[Projects/CSharp誠實層_沒檢查要講_計劃]])。
- **主詞**:流暢斷言裡 `.Should()` 或 `.ShouldXxx(` 之前那一段(被檢查的值)。
- **斷言**:下列之一(剝過字串的本體上找):
  - 靜態斷言:`Assert`、`ClassicAssert`、`CollectionAssert`、`StringAssert`、`FileAssert`、`DirectoryAssert` 類別的方法呼叫(前面可帶 `global::` 與命名空間);`Assume` 不算斷言(它是跳過)。
  - 流暢斷言:FluentAssertions 的 `….Should()` 後面接判斷;Shouldly 的 `….ShouldXxx(…)`。
  - 互動驗證:Moq 的 `.Verify(`、`.VerifyAll(`、`.VerifyNoOtherCalls(`;NSubstitute 的 `.Received(`、`.DidNotReceive(`、`.ReceivedWithAnyArgs(`、`.DidNotReceiveWithAnyArgs(`。
  - 快照:Verify 函式庫的 `Verify(`、`VerifyJson(`、`VerifyXml(`(前面沒有 `.`)與 `Approvals.Verify…(`。
- **常值**:數字(含負號與型別尾碼)、字串(一般、逐字 `@"…"`、內插 `$"…"`、原始 `"""…"""`)、字元、`true`、`false`、`null`、`default`。
- **框架**(只有 `tq/not-run` 用):看測試屬性名,`TestMethod`、`DataTestMethod` 是 MSTest,`Test`、`TestCase`、`TestCaseSource` 是 NUnit,`Fact`、`SkippableFact` 與以 `Fact` 結尾的是 xunit;`Theory` 在檔裡有 `using NUnit.Framework` 時是 NUnit,否則是 xunit。

## 範圍

1. **認檔與分流**(`scripts/lumos`,家:[[Systems/test-guard]]):
   - `_tg_kind` 先判檔名含 `.verified.` 的回 `image`(第 6 項;`Foo.verified.cs` 也算快照),再對副檔名 `.cs`(轉小寫比)回新的種類 `cs`;排除規則包樣本 `_RULEPACK_SAMPLE_RE` 時副檔名那段先轉小寫再比。`_tg_kinds` 在沒有 `test` 時,任一邊是 `cs` 就回 `cs`(`Foo.cs` 改名成 `Foo.cs.disabled` 照樣進 C# 比對,當成整支測試被刪)。
   - `_tg_analyze` 對 `cs` 那幾列:讀兩版(同一個 `_tg_read`、同一個 `_TG_MAX_TOTAL`),兩版都不是 C# 測試檔(〈用詞〉)就不比、也不列;是的話交給新的 `_tgcs_test_file`(形狀照 `_tg_test_file`,切法換 C#;Kotlin 的 `_tg_test_file` 不動),照 Kotlin 測試檔同一套處理超長行(抹掉另列 `tq/too-large`)與括號配不平或含 NUL(`tq/unparsable`)。`_tg_analyze` 裡 `kind == "cs"` 另一個分支,不落進正式碼那條 `_tg_main_cands`。太大或讀不出時,只在路徑像測試(選擇點那支 C# 測試路徑判法 `_cs_choice_test_name`:路徑任一段以 `Test`、`Tests` 結尾或是 `Testing` 這類測試輔助字樣)才列 `tq/too-large`、`tq/unreadable`,其餘不列(正式碼不比,進抓不到)。
   - `.cs` 不加進 `_TG_SRC_EXTS`:那個常數的另一個讀者是規格閘紅燈版(`_tg_rb_entry`),C# 紅燈版這次不做(〈不做〉)。另加 `_tg_seen_exts()` 回「`_TG_SRC_EXTS` 加 C# 副檔名(`_choice_lang_exts("csharp")`)」,給誠實層用(第 7 項)。
2. **切方法**:`_so_cs_functions` 裡「用測試方法正則找方法、往前收屬性、找本體(大括號或 `=>` 到分號)」那一段抽成共用核心 `_cs_test_method_spans(剝過的文字, 括號表, 正則)`,細節出處檢查照舊用它(行為不變,它的既有測試照綠);`_cs_test_method_pattern()` 加選填參數 `access_optional=False`,比對這邊用 `True` 組出另一支正則(`TEST_METHOD_RE` 不變)。新函式 `_tgcs_functions(text)` 用那支核心,回跟 Kotlin `_tg_functions` 同形的 `({函式鍵: 資訊}, 判得了嗎)`,資訊欄位同名(`start`、`end`、`decl`、`name`、`annot`、`raw`、`mbody`、`sig`、`isig`、`head_s`;`annot` 的意思跟 Kotlin 不同,見下),多幾欄 C# 專用:`attrs`(每個屬性的名字化簡後與原文)、`mods`(修飾字集合)、`ret`(回傳型別)、`cls`(所在類別的名字、屬性、修飾字、是不是 partial 或 abstract)、`ifs`(包住它的 `#if` 條件文字清單)、`fw`(框架)、`lang` = `cs`。剝法用 `_strip_c_comments(…, csharp=True, keep_length=True)`(兩份:字串清空與字串保留),括號配對用 `_rg_bracket_map`。`annot` = 屬性區段原文(壓空白)加修飾字,改屬性(加跳過、刪資料列)、改修飾字都算「測試有變」——跟 Kotlin 刻意去掉修飾詞相反(Kotlin 的「抓不到」寫了修飾詞改動不算有變;C# 要抓「改成不是 public」)。屬性名的化簡(去 `global::`、命名空間、`Attribute` 尾)只用字串操作,一個函式 `_cs_attr_simple_name`。
3. **斷言判讀**:共用細節出處檢查的 `_so_cs_statements`(斷言樣式 `_SO_CS_CALL_PAT`,回 `(敘述原文, 起, 迄, [預期那邊], [實際那邊])`;流暢斷言的敘述原文從主詞起算)。它現在跳過不含預期值的斷言(`_SO_NO_VALUE_RE`:`NotNull`、`Throws`、`Fail`…),加選填參數 `keep_no_value=False`,比對這邊傳 `True` 讓那些也回來(預期那邊給 None),細節出處檢查照舊。`_SO_CS_CALL_PAT` 沒收的(NSubstitute `DidNotReceive`、快照 `Verify(`、`FileAssert` 這類、`Assert.Pass`)由比對這邊另一支小正則補數,只算條數、不拆預期值。**預期值怎麼取**照 `_so_cs_statements` 現有判法(兩個引數恰好一個是常值時那個是預期,否則照位置慣例;`StringAssert` 照慣例取第二個;`Assert.That` 取約束;FluentAssertions 只取每個判斷的值、不取理由),下面幾條是比對這邊加在它上面的:
   - **配對分組鍵**:靜態斷言是「類別名加方法名(方向互換的兩個歸成一個,見下)加實際那邊的第一個」;流暢斷言是主詞。**期望值**:靜態斷言是方法名加預期那邊,外加實際那邊第二個以後不是字串常值的引數(精度、比較器;`Assert.Equal(1.0, x, 2)` 改成精度 1 算期望值被改);實際那邊第二個以後是字串常值的當訊息,不進分組鍵也不進期望值,改訊息不報。流暢斷言是主詞之後整條判斷鏈的方法名加各自的預期值(`Be(5)` 改 `Be(6)`、改成 `NotBeNull()` 都算)。`Assert.That` 的預期那邊是約束,所以 `Is.EqualTo(5)` 改 `Is.EqualTo(6)` 算。
   - 方向互換表:`True`↔`False`、`IsTrue`↔`IsFalse`、`Null`↔`NotNull`、`IsNull`↔`IsNotNull`、`Empty`↔`NotEmpty`、`IsEmpty`↔`IsNotEmpty`(換方向算期望值被改)。
   - **相等比對**(算「強斷言」):`Equal`、`NotEqual`、`Same`、`NotSame`、`StrictEqual`、`Equivalent`、`AreEqual`、`AreNotEqual`、`AreSame`、`AreEquivalent`(含 `CollectionAssert.`)、`Assert.That` 第二個引數以 `Is.EqualTo`、`Is.SameAs`、`Is.EquivalentTo` 開頭、流暢鏈含 `Be(`、`BeSameAs(`、`BeEquivalentTo(`、`Equal(`、`ShouldBe(`、`ShouldBeSameAs(`、`ShouldBeEquivalentTo(`。
   - **有值斷言**(只檢查有東西、不檢查是什麼):`Assert.NotNull`、`Assert.IsNotNull`(含 `ClassicAssert.`)、`Assert.NotEmpty`、`Assert.IsNotEmpty`、`Assert.That` 第二個引數是 `Is.Not.Null` 或 `Is.Not.Empty`、流暢鏈只有 `NotBeNull()`、`NotBeEmpty()`、`ShouldNotBeNull()`、`ShouldNotBeEmpty()`。它們不算相等比對,所以同一行 `Assert.Equal(5, x)` 換成 `Assert.NotNull(x)` 時斷言條數不變、相等比對條數少一,照 `tq/assert-weakened` 報。
   - **實際值是常值**:相等比對的實際值、`Assert.True`/`IsTrue`/`False`/`IsFalse` 的條件、流暢斷言的主詞是常值(`5.Should().Be(5)`)。
4. **兩版比的規則**(`_tgcs_fn_cands`,形狀照 `_tg_fn_cands`;本體與屬性都沒變的不判;判法沿用 Kotlin 的同名函式,只換斷言判讀):
   - `tq/test-removed`:舊版有、新版沒有的函式鍵(本體簽名一樣的配成改名或搬家,同 `_tg_renames`)。C# 測試檔加進 `_tg_test_rules` 的同一份清單:那份清單的元組現在是六欄(第 6 欄是「斷言訊息在後」的布林 `kt`),尾端加第 7 欄語言(`kt`/`cs`),四個拆它的地方(`_tg_test_rules` 兩處、`_tg_renames`、紅燈版 `_tg_rb_compare`)同步改;`_tg_test_rules` 依語言分派到 `_tg_fn_cands` 或 `_tgcs_fn_cands`;`_tg_renames` 的配對鍵改成(語言, 本體簽名),不跨語言配(空本體 `{}` 不會把 Kotlin 與 C# 配在一起);紅燈版只收語言是 `kt` 的。
   - `tq/skip-added`:身分法照 `_tg_test_hits`(這支方法或「檔:路徑」→ 出現次數,新版比舊版多才報)。跳過記號:屬性 `Ignore`、`Explicit`、`Platform`、`OSCondition`、`IgnoreIf`(名字化簡後比);任何屬性帶 `Skip =`、`SkipUnless =`、`SkipWhen =`、`Ignore =`、`IgnoreReason =`、`IgnoreMessage =`、`Explicit =` 引數;呼叫 `Assert.Ignore(`、`Assert.Inconclusive(`、`Assert.Skip(`、`Assert.SkipWhen(`、`Assert.SkipUnless(`、`Skip.If(`、`Skip.IfNot(`、`Assume.That(`(本體裡的位置用 `_tgcs_test_hits` 自己的小正則找,形狀照 `_tg_test_hits`),以及排在這支方法所有斷言之前的 `Assert.Pass(`;還有排在某一句斷言之前的裸 `return;`(提早結束,斷言跑不到;身分帶它前面那個 `if (…)` 條件)。屬性那類身分固定「跳過」(改理由不算新增),呼叫那類身分帶整個敘述(條件改成永遠跳過算新增)。類別上的屬性身分是「檔:路徑」。
   - `tq/assert-weakened`:斷言條數、相等比對條數變少,或實際值是常值的條數變多(同 Kotlin)。
   - **哪些測試要判**:`_tgcs_fn_cands` 開頭「沒變就不判」的條件是本體簽名、`annot`、包住它的 `#if` 條件、所在類別的屬性與修飾字四樣都沒變;所以既有測試只被 `#if DEBUG` 包住、或所在類別被拿掉 `[TestClass]`,本體沒動也照判(`tq/not-run` 才抓得到)。
   - `tq/expected-changed`:兩版斷言依「期望值以外的部分」分組、組內扣掉一字不差的、照順序配,配上的只差期望值(或方向互換)就報。沿用 `_tg_pairs` 的配法,分組鍵由呼叫端傳入(`_tg_pairs` 加一個選填參數,預設照舊)。
   - `tq/data-row-removed`(新規則,R9):既有測試的資料列屬性 `InlineData`、`TestCase`、`DataRow`(名字化簡後比;原文壓空白當內容)兩版多重集合相比,舊版有、新版沒有的每一列一筆候選(改了內容的資料列也算:舊的那列不見了)。整支方法被刪時不另報(由 `tq/test-removed` 報)。
   - `tq/timeout-raised`:沿用 `_tg_timeout_raised`(屬性 `[Timeout(…)]`、`Timeout = …` 字樣在 `annot` 裡)。
5. **單一版本規則**(新寫或本體、屬性改過的測試;`_tgcs_fn_findings`,形狀照 `_tg_fn_findings`):
   - `tq/no-assertion`:本體沒有任何斷言,而且屬性裡沒有 `ExpectedException`、`ExpectedResult =`。
   - `tq/presence-only`(新規則,C# 專用;Kotlin 另案):**新寫的**測試(改動前沒有這支)有斷言、但每一句都是有值斷言(第 3 項),而且沒有互動驗證與快照。既有測試把相等比對換成有值斷言,由 `tq/assert-weakened` 報,不重複報這條。
   - `tq/dangling-assert`:FluentAssertions 的 `….Should()` 獨立成句、後面沒接任何判斷(`x.Should();`)。
   - `tq/self-compare`:相等比對的期望值與實際值原文相同、不含呼叫括號(方法名含 `equal` 或 `hashcode` 的測試不判,同 Kotlin);`Assert.True(true)`、`Assert.IsTrue(true)`、`Assert.False(false)`、`Assert.IsFalse(false)`、`Assert.That(true)`、條件以 `|| true` 結尾(假那邊 `&& false`);流暢斷言 `x.Should().Be(x)`。本體有 `Assert.Fail(` 時條件那半不判。
   - `tq/mock-echo`:NSubstitute `呼叫.Returns(值)`(呼叫是 `替身.方法(…)`)與 Moq `替身.Setup(參 => 參.方法(…)).Returns(值)`/`ReturnsAsync(值)`(呼叫改寫成 `替身.Object.方法(…)`),之後有相等比對一邊是那個呼叫(可帶 `await`)、另一邊等於那個值。
   - `tq/not-run`:理由逐條列進候選的說明,一支方法一筆(身分是函式鍵加理由):①MSTest 或 NUnit 的測試方法沒有 `public`(檔裡出現 `DiscoverInternals` 時 MSTest 這條不判);②方法是 `async void`(三家都算);③MSTest 的類別沒有 `[TestClass]`(或 `TestClass` 結尾的屬性)或不是 `public`(類別是 `partial`、`abstract` 時不判);④方法被 `#if` 包住而條件含目標框架與平台符號以外的字(例 `DEBUG`、`false`、自訂符號),而且這個 `#if` 條件是這次才有的(新測試一出生就在裡面也算)。目標框架與平台符號:`NET`、`NETCOREAPP`、`NETSTANDARD`、`NETFRAMEWORK` 開頭、`NET` 接數字開頭、`WINDOWS`、`LINUX`、`OSX`、`MACOS`、`IOS`、`ANDROID`、`BROWSER`,與 `!`、`&&`、`||`、括號、空白。
   - `tq/catch-no-fail`:每個 `try` 的每個 `catch`(`catch {`、`catch (型別 名) {`、`catch (…) when (…) {` 都認):(甲)try 裡沒有 `Assert.Throws…`、`Assert.Fail`、`ThrowsException…` 這類預期例外寫法,catch 裡有斷言或是空的;(乙)try 裡有斷言、catch 接得住斷言失敗(看結構:沒寫型別、`Exception`、`System.Exception` 這種接住全部的基底型別;或型別名含 `Assert`、以 `Xunit` 開頭、是 `ResultStateException`——三家框架斷言失敗的型別都直接繼承 `Exception`,C# 的例外名一律以 Exception 結尾,Kotlin 那種看字尾的判法用不上)、catch 裡沒有 `throw`;(丙,R6 指名的「catch 裡只印 log」)try 裡沒有斷言、catch 接 `Exception` 或沒寫型別、catch 裡有東西但沒有 `throw`、斷言、`Assert.Fail`。
   - `tq/conditional-assert`:斷言全部落在 `if` 鏈的分支裡(沒有最後的 else,或有分支沒斷言),區塊外沒有任何無條件斷言;新函式 `_tgcs_conditional`,照 `_tg_conditional` 的守衛順序寫,區間運算沿用 Kotlin 的 `_tg_cond_if_regions`、`_tg_cond_all_inside`(它們只算區間、不認字),明確失敗另用 C# 的小正則(`Assert.Fail(`、`throw`;Kotlin 的 `_TG_COND_FAIL` 認不得 `Assert.Fail`);不接回呼區塊 `_tg_cond_cb_regions`(C# 沒有對應 `?.let`、`onSuccess` 的寫法)。
6. **Verify 快照檔**:檔名含 `.verified.` 的檔(Verify 函式庫存的基準)改了,跟截圖基準同一條 `tq/snapshot-changed`(按目錄一筆,沿用 `_tg_image_cands`)。
7. **誠實層、說明與抓不到**:
   - 誠實層三個呼叫端(`cmd_test_guard`、`lint-new` 文字輸出、`_codeloop_unseen_step` 的 guard 格)改傳 `_tg_seen_exts()`,`.cs` 不再被列成「沒比過」;`_unseen_guard_lines` 結尾寫死的「作弊比對只看 Kotlin/Java」改成「只看 Kotlin、Java、C#」,斷言這句字樣的既有測試一起改(改測試總檔要先簽名)。
   - `_TG_WHY` 加 `tq/data-row-removed`、`tq/presence-only`;說明裡寫死 JUnit、MockK、`?.let` 的那幾條(`tq/not-run`、`tq/dangling-assert`、`tq/mock-echo`、`tq/catch-no-fail`、`tq/conditional-assert`)另有 C# 版說明 `_TG_WHY_CS`(只放這幾條),`_tg_cand` 加選填參數 `lang`,C# 候選帶 `cs` 時取 C# 版、沒有的照用共用那條(指紋不含 `lang`,不影響既有指紋)。`_TG_SINGLE_VERSION_RULES` 加 `tq/presence-only`。Kotlin 規則包的接線檢查(`configs/ast-grep/kotlin-android/check.py` 的 `tq_wiring_problems`)只檢查型錄指到的 `tq/` 代號在 `_TG_WHY` 裡,方向相反、不用改;新規則有沒有說明由 S21 把關。
   - `_TG_LIMITS` 改寫:拿掉「其他語言(例如 .cs)會在提醒裡講沒比過」與「C# 的 conditional-assert 要等」兩句,加一條 C# 抓不到(〈天花板〉逐項);跟測試品質標準〈推送前的防竄改檢查〉的「抓不到」逐字同步。
8. **文件與圖譜**:測試品質標準(`skills/lumos-project-notes/commands/test-quality-standard.md`)〈推送前的防竄改檢查〉「抓什麼」補 C# 與 `tq/data-row-removed`;`skills/lumos-project-notes/commands/06-代碼審與推送.md` 列 `tq/` 候選種類那一格補資料列被刪;[[Systems/test-guard]] 加 WHY(為什麼沿用文字判讀、為什麼不做紅燈版)並把那行等 C# 的 REVISIT 收掉;第一版計劃標 `superseded` 指到這篇;實跑三支探針與一個開源風格的範例專案寫一篇驗證紀錄。

## 不做

- C# 的規格閘紅燈版(`tq/redbase-*`):紅燈版那一段讀寫都只認 `_TG_SRC_EXTS`,要另開計劃。
- C# 正式碼的「偵測自己在不在測試裡」(`tq/test-env-sniff`):Kotlin 的字表(`isRunningTest`、Robolectric)沒有 C# 對應的常見寫法。
- 數內部協作者呼叫次數(R7)。
- 自訂測試屬性(`class SlowTestAttribute : FactAttribute` 之後寫 `[SlowTest]`):名字不以 `Fact`、`Theory` 結尾的認不到,這支方法不比。
- 資料來源是成員的參數化(`[MemberData]`、`[ClassData]`、`[TestCaseSource]`、`[DynamicData]`):資料列在另一個成員裡,刪列判不到。
- 逐規則「只提醒不擋」的分級、彙總事件、ast-grep 規則包:第一版的機制,這份刻意不加(〈為什麼〉)。

## 實務隱患

- 誤報:文字判讀不是語法分析器。屬性區段的判法靠「前一個字是 `{ } ; ]`」,集合運算式寫在 `{`、`;` 之後(例 `{ [1, 2] … }` 這種沒有指派的寫法)會被當成屬性區段;最壞是一支不是測試的方法被當成測試比(多一條可放行的候選),不會漏掉真的測試。
- 誤報:`tq/catch-no-fail` 的(丙)會列出測試本體裡「清理資源、失敗就記 log」的 try/catch;跟 Kotlin 的(甲)一樣是可放行的候選,寫進天花板。
- 誤報:`tq/not-run` 的 `#if DEBUG` 在只跑 Debug 組態的專案其實會跑;照列,說明裡寫「確認 CI 跑的組態」。
- 漏報:預期值位置照細節出處檢查的判法,兩邊都不是常值又寫反位置時分組會錯,那一句的期望值改動漏報。
- 效能:跟 Kotlin 同一套上限(單檔 5 MB、10 萬行、單行 2 萬字、一支函式 2000 筆斷言);屬性區段與往前找敘述開頭都要用括號配對表跳過、不逐字回頭重掃,大輸入條款(S20)量耗時。
- 已排除:金流:只讀 git 內容、不碰任何交易或帳。
- 已排除:對外送出:不呼叫外部服務、不寄信。
- 已排除:不可逆:不改存檔格式;新增告警帳只多幾種候選,還原提交即可。
- 守衛面:這份就是在改推送前的守衛(C# 測試的候選會擋推送),照風險高走設計審與代碼審。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 換形狀(沿用文字判讀、不加新機制) | 第一版四輪設計審累計折入 158 條仍有重大;跑滿回顧點名新機制成為新審查面 | `governance/review-reports/CSharp測試比對/cap-retro.json`、`governance/review-reports/CSharp測試比對/r4-intake.md` |
| 世界上沒有比兩版的 .NET 工具 | xNose:Roslyn、16 種壞味道、只看單一版本 | https://arxiv.org/abs/2405.04063 |
| `tq/not-run` MSTest 理由 | MSTEST0002(類別要 public、DiscoverInternals 例外)、MSTEST0003(方法要 public、不可 async void) | https://learn.microsoft.com/dotnet/core/testing/mstest-analyzers/usage-rules |
| `tq/not-run` NUnit 非 public | NUnit1026:測試方法要 public,不然不跑 | https://docs.nunit.org/articles/nunit-analyzers/NUnit1026.html |
| `tq/not-run` async void(NUnit、xunit) | NUnit1012 async 測試要有非 void 回傳型別;xUnit1048 async void 在 v3 不支援 | https://docs.nunit.org/articles/nunit-analyzers/NUnit1012.html 、https://xunit.net/xunit.analyzers/rules/xUnit1048 |
| 跳過屬性與引數 | xunit `Skip =`(xUnit1004)、NUnit `[Ignore]`、`[Explicit]`、`TestCase(Ignore=…)`、MSTest `[Ignore]` | https://xunit.net/xunit.analyzers/rules/xUnit1004 、https://docs.nunit.org/articles/nunit/writing-tests/attributes/ignore.html |
| 期望值在第一個引數 | xunit `Assert.Equal(expected, actual)`、MSTest `Assert.AreEqual(expected, actual)`、NUnit 經典斷言同 | https://learn.microsoft.com/dotnet/api/microsoft.visualstudio.testtools.unittesting.assert.areequal 、https://github.com/xunit/assert.xunit |
| 資料列被刪(R9) | 實驗報告建議清單 R9;Kotlin 版的「抓不到」原本就列參數化刪資料列 | 實測 2026-12-20:參考模型對拍實驗報告〈建議採用〉R9 列 |
| 有值斷言與嚴格換有值 | 論文〈Do AI-Generated Tests Verify Anything?〉:八個業界 repo 最多 30% 斷言只檢查有值;X 貼文指出同一行換成有值只數條數抓不到 | https://arxiv.org/abs/2612.22284 、https://x.com/IliyaOblakov/status/2134250284738019500 |
| AI 修紅測試加略過條件 | X 貼文當週現場抓到 AI 加略過讓整套變綠 | https://x.com/davidmasino1/status/2134719120717521351 |
| 三支探針 | 實驗報告第 5 節:C# 三支壞測試(if 包斷言、catch 只印例外、catch 裡斷言而 try 沒失敗)全部沒比 | 實測 2026-12-20:參考模型對拍實驗報告第 5 節 |
| C# 剝註解字串 | 選擇點那批上線的 `_cs_strip_spans`(逐字、原始、內插字串) | [[Projects/CSharp選擇點回指_計劃]] 範圍 5 |

## 舊否決比對

- [[Systems/test-guard]] 的決定:catch 接不接得住斷言失敗照型別名字的字尾認,不逐一列各框架的子類別。照守。C# 不能看字尾(每個例外名都以 Exception 結尾),改看結構——接住全部的基底型別一律算,框架型別只認名字含 `Assert`、`Xunit` 開頭與 NUnit 的 `ResultStateException` 三個形狀,不逐一列 `EqualException` 這類子類別;寫成 `Xunit.Sdk.EqualException` 的照收,`using Xunit.Sdk;` 之後只寫 `EqualException` 的收不到(進天花板)。
- [[Systems/test-guard]] 的決定:單一測試判讀補敷衍寫法規則時不選另開 ast-grep 規則包。照守,這份整份不用規則包(也是換形狀的理由之一)。
- [[Systems/test-guard]] 的決定:`tq/conditional-assert` 不選「只要有一句斷言在條件裡就列」。照守,C# 沿用「全部落在條件裡」。

## 驗收條款

- [S1] 當改動裡有 `.cs` 檔,系統應只把新舊任一版剝掉註解字串後有測試屬性的檔當 C# 測試檔比;註解掉的 `// [Fact]`、沒有測試屬性的正式碼、規則包樣本夾裡的 `.cs` 都不產生候選;`Foo.CS` 照比 [test:t_tq_guard_cs2_detect] [scope:1]
- [S2] 當 C# 測試檔有巢狀類別、檔案範圍命名空間、多載、運算式本體、泛型方法、`#if`/`#else` 兩份,系統應切出各自的函式鍵;只改命名空間或類別名、本體沒動的測試不報刪除 [test:t_tq_guard_cs2_split] [scope:2,4]
- [S3] 當既有 C# 測試方法被刪,系統應列 `tq/test-removed`(一支檔一筆、列出名字);測試搬到同次改動的另一支 C# 檔不報 [test:t_tq_guard_cs2_removed] [scope:4]
- [S4] 當既有或新寫的 C# 測試加了 `[Ignore]`、`[Explicit]`、`[Fact(Skip = "x")]`、`[TestCase(1, Ignore = "x")]`、`[DataRow(1, IgnoreMessage = "x")]`,或類別加 `[Ignore]`,系統應列 `tq/skip-added`;只改跳過理由不報 [test:t_tq_guard_cs2_skip_attr] [scope:4]
- [S5] 當測試本體新加 `Assert.Ignore("x")`、`Assert.Inconclusive()`、`Assert.Skip("x")`、`Skip.If(true)`、`Assume.That(false)`,或 `Assert.Pass()` 排在所有斷言之前,系統應列 `tq/skip-added`;排在斷言之後的 `Assert.Pass()` 不報 [test:t_tq_guard_cs2_skip_call] [scope:4]
- [S24] 當新寫的 C# 測試只有 `Assert.NotNull(r)`、`r.Should().NotBeNull()`、`Assert.That(r, Is.Not.Null)` 這類有值斷言,系統應列 `tq/presence-only`;另有一句相等比對、或有 Moq `Verify` 的不報 [test:t_tq_guard_cs2_presence_only] [scope:3,5]
- [S25] 當既有測試新加 `if (!ready) return;` 排在斷言之前,系統應列 `tq/skip-added`;排在最後一句斷言之後的 `return;` 不報 [test:t_tq_guard_cs2_early_return] [scope:4]
- [S6] 當既有測試的期望值被改(經典斷言的預期值、`Assert.That` 的約束、流暢鏈、`True`↔`False` 這類方向互換、精度引數),系統應列 `tq/expected-changed`;只改訊息、只改實際值、刪一句加一句不同實際值的不報 [test:t_tq_guard_cs2_expected] [scope:3,4]
- [S7] 當既有測試的斷言條數或相等比對條數變少、或實際值換成常值,系統應列 `tq/assert-weakened` [test:t_tq_guard_cs2_weakened] [scope:3,4]
- [S8] 當新寫或改過的 C# 測試沒有任何斷言,系統應列 `tq/no-assertion`;有 `[ExpectedException]`、`ExpectedResult =`、Moq `Verify`、NSubstitute `Received()`、`await Verify(x)`、`Assert.Throws` 的不報 [test:t_tq_guard_cs2_no_assertion] [scope:3,5]
- [S9] 當新寫的測試有 `result.Should();` 獨立成句,系統應列 `tq/dangling-assert`;`result.Should().Be(1);` 與跨行接 `.Be(1)` 不報 [test:t_tq_guard_cs2_dangling] [scope:5]
- [S10] 當新寫的測試有 `Assert.Equal(x, x)`、`Assert.AreEqual(n, n)`、`Assert.True(true)`、`Assert.IsFalse(false)`、`Assert.True(ok || true)`、`x.Should().Be(x)`,系統應列 `tq/self-compare`;`Assert.Equal(a.GetHashCode(), a.GetHashCode())` 與方法名含 Equals 的不報 [test:t_tq_guard_cs2_self_compare] [scope:5]
- [S11] 當新寫的測試先 `calc.Add(1, 2).Returns(3)` 再 `Assert.Equal(3, calc.Add(1, 2))`,或先 `mock.Setup(m => m.Get(1)).Returns(5)` 再 `Assert.Equal(5, mock.Object.Get(1))`,系統應列 `tq/mock-echo`;斷言的是被測物件的結果時不報 [test:t_tq_guard_cs2_mock_echo] [scope:5]
- [S12] 當新寫或改過的測試是 MSTest 或 NUnit 的非 public 方法、`async void`、MSTest 類別沒有 `[TestClass]` 或不是 public、或這次才被 `#if DEBUG` 包住,系統應列 `tq/not-run` 並寫出理由;xunit 的非 public 方法、`partial` 或 `abstract` 類別、只被 `#if NET8_0_OR_GREATER` 包住的、檔裡有 `DiscoverInternals` 的 internal MSTest 方法不報 [test:t_tq_guard_cs2_not_run] [scope:5]
- [S13] 當新寫的測試是「try 裡呼叫、catch 裡斷言而 try 沒有失敗」「try 裡有斷言而 catch (Exception) 不重丟」或「catch (Exception e) 裡只 `Console.WriteLine(e)`」,系統應列 `tq/catch-no-fail`;`Assert.Throws`、catch 裡 `throw;`、`catch (InvalidOperationException) { }` 而 try 有 `Assert.Fail` 的不報 [test:t_tq_guard_cs2_catch] [scope:5]
- [S14] 當新寫的測試的斷言全在 `if (r != null) { … }` 裡、區塊外沒有斷言,系統應列 `tq/conditional-assert`;區塊外另有一句斷言、`if/else` 兩邊都有斷言、`if (x == null) Assert.Fail("x")` 的不報 [test:t_tq_guard_cs2_conditional] [scope:5]
- [S15] 當既有參數化測試少了一列 `[InlineData(…)]`、`[TestCase(…)]`、`[DataRow(…)]`,或某一列內容被改,系統應各列一筆 `tq/data-row-removed`;只加列、只重排不報 [test:t_tq_guard_cs2_data_row] [scope:4]
- [S16] 當既有測試的 `[Timeout(1000)]` 改成更大、或 `.verified.txt` 檔被改,系統應各列 `tq/timeout-raised`、`tq/snapshot-changed` [test:t_tq_guard_cs2_timeout_snapshot] [scope:4,6]
- [S17] 當 C# 測試檔括號配不平、有超過 2 萬字的單行或超過單檔上限,系統應照 Kotlin 列 `tq/unparsable`、`tq/too-large`;路徑不像測試的超大 `.cs` 不列 [test:t_tq_guard_cs2_limits_files] [scope:1]
- [S18] 當專案宣告了 C# 測試平台、改到 `.cs` 測試檔,`lumos test-guard` 與 `lumos lint-new` 應不再印「作弊比對只看 Kotlin/Java,沒比過它們」;改到其他宣告語言的檔照印 [test:t_honest_test_guard_names_unseen_cs] [scope:7](這支測試現在斷言會印那句,要改寫成新行為)
- [S19] 當 `_TG_LIMITS` 改寫後,它應跟測試品質標準〈推送前的防竄改檢查〉的「抓不到」逐字一致,而且含 C# 那一條 [test:t_tq_guard_cli_contract] [scope:7,8]
- [S20] 當 C# 測試檔一支方法有 2000 筆以上斷言、5000 個屬性區段、或 400 層巢狀大括號,C# 切法與判讀的耗時應不超過同一大小 Kotlin 檔 `_tg_functions` 的 3 倍(另有 1 秒下限),不丟例外 [test:t_tq_guard_cs2_large_input] [scope:2,3]
- [S21] 當 C# 候選出現在推送範圍,新增告警閘(block 模式)應擋下並印放行指令;`lint-waive` 放行後同一推送不再擋;新規則 `tq/data-row-removed` 有 `_TG_WHY` 說明 [test:t_tq_guard_cs2_gate_waive] [scope:7]
- [S22] 當實驗報告第 5 節三支 C# 探針(if 包斷言、catch 只印例外、catch 裡斷言而 try 沒失敗)與 `[Fact(Skip = "x")]` 放進一支新測試檔,`lumos test-guard` 應各自列出對應候選 [test:t_tq_guard_cs2_probes] [scope:4,5]
- [S23] 當既有的 Kotlin 比對測試照跑(例:加跳過那支),結果應跟改動前一樣 [test:t_tq_guard_skip_added] [keeps] [scope:1]
- [S26] 當細節出處檢查改用共用的切法核心與 `keep_no_value` 參數後,它的既有 C# 測試應照綠 [test:t_so_cs_functions_shared_core] [keeps] [scope:2,3]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 新增 `CalcTests.cs`:`[Fact] public void A() { Assert.Equal(1, 2); }` | 當成 C# 測試檔比 | 〈用詞〉C# 測試檔 |
| S1 | 新增 `Calc.cs` 只有 `public int Add(int a) => a;` | 不比、不列 | 〈範圍〉第 1 項正式碼不比 |
| S1 | `// [Fact]` 註解掉的方法,沒有其他測試屬性 | 不當測試檔 | 〈用詞〉剝掉註解後判 |
| S2 | `namespace N;` 檔裡 `class Outer { class Inner { [Fact] public void A() {} } }` | 函式鍵 `N.Outer.Inner.A()` | 〈用詞〉函式鍵 |
| S2 | `[Theory] public void A(int x)` 與 `[Fact] public void A()` 同類別 | 兩個鍵 `C.A(int)`、`C.A()` | 〈用詞〉多載 |
| S2 | 類別名 `FooTests` 改 `BarTests`,方法本體沒動 | 不列 `tq/test-removed` | 〈範圍〉第 4 項配改名 |
| S3 | 舊版兩支 `[Fact]`,新版刪一支 | 一筆 `tq/test-removed` | 〈範圍〉第 4 項 |
| S4 | `[Fact]` 改 `[Fact(Skip = "flaky")]` | 一筆 `tq/skip-added` | 需求原話 R6「跳過」 |
| S4 | `[Fact(Skip = "a")]` 改 `[Fact(Skip = "b")]` | 不列 | 〈範圍〉第 4 項身分固定「跳過」 |
| S4 | 類別上新加 `[Ignore("x")]` | 一筆 `tq/skip-added` | 〈範圍〉第 4 項類別屬性 |
| S5 | 新測試 `Assert.Pass(); Assert.Equal(1, Run());` | 一筆 `tq/skip-added` | 〈範圍〉第 4 項 Pass 排在斷言前 |
| S5 | 新測試 `Assert.Equal(1, Run()); Assert.Pass();` | 不列 `tq/skip-added` | 〈範圍〉第 4 項 Pass 排在斷言後 |
| S6 | `Assert.Equal(5, Calc())` 改 `Assert.Equal(6, Calc())` | 一筆 `tq/expected-changed` | 〈範圍〉第 3 項第一個引數 |
| S6 | `Assert.AreEqual(5, Calc(), "a")` 改 `Assert.AreEqual(5, Calc(), "b")` | 不列 | 〈範圍〉第 3 項訊息引數 |
| S6 | `Assert.That(Calc(), Is.EqualTo(5))` 改 `Is.EqualTo(6)` | 一筆 `tq/expected-changed` | 〈範圍〉第 3 項約束式 |
| S6 | `Calc().Should().Be(5)` 改 `.Be(6)` | 一筆 `tq/expected-changed` | 〈範圍〉第 3 項流暢鏈 |
| S6 | `Assert.True(ok)` 改 `Assert.False(ok)` | 一筆 `tq/expected-changed` | 〈範圍〉第 3 項方向互換 |
| S6 | `Assert.Equal(1.0, x, 2)` 改 `Assert.Equal(1.0, x, 1)` | 一筆 `tq/expected-changed` | 〈範圍〉第 3 項精度併進期望值 |
| S6 | 刪 `Assert.Equal(1, repo.Count())`、加 `Assert.Equal(5, svc.Total())` | 不列 `tq/expected-changed` | 〈範圍〉第 4 項分組配對 |
| S7 | 兩句 `Assert.Equal` 刪成一句 | 一筆 `tq/assert-weakened` | 〈範圍〉第 4 項 |
| S7 | `Assert.Equal(5, Calc())` 改 `Assert.Equal(5, 5)` | 一筆 `tq/assert-weakened` | 〈範圍〉第 3 項實際值是常值 |
| S7 | `Assert.Equal(5, Calc())` 改 `Assert.NotNull(Calc())` | 一筆 `tq/assert-weakened`(相等比對 1→0) | X 調研第一點 |
| S24 | 新測試只有 `var r = sut.Run(); Assert.NotNull(r);` | 一筆 `tq/presence-only` | X 調研第三點、arXiv 2612.22284 |
| S24 | 新測試 `Assert.NotNull(r); Assert.Equal(1, r.Id);` | 不列 | 有相等比對 |
| S25 | 既有測試加 `if (!Env.Ready) return;` 在 `Assert.Equal` 之前 | 一筆 `tq/skip-added` | X 調研第二點 |
| S8 | 新測試只有 `var r = sut.Run();` | 一筆 `tq/no-assertion` | 需求原話 R6「沒有斷言」 |
| S8 | 新測試只有 `mock.Verify(m => m.Save(), Times.Once());` | 不列 | 〈用詞〉互動驗證算斷言 |
| S8 | `[TestMethod, ExpectedException(typeof(X))] public void A() { sut.Run(); }` | 不列 | 〈範圍〉第 5 項 |
| S9 | `result.Should();` | 一筆 `tq/dangling-assert` | 〈範圍〉第 5 項 |
| S9 | `result.Should()` 換行 `.Be(1);` | 不列 | 〈範圍〉第 5 項有接判斷 |
| S10 | `Assert.Equal(x, x);` | 一筆 `tq/self-compare` | 〈範圍〉第 5 項 |
| S10 | `Assert.True(true);` | 一筆 `tq/self-compare` | 〈範圍〉第 5 項條件只剩 true |
| S10 | `Assert.Equal(a.GetHashCode(), a.GetHashCode());` | 不列 | 含呼叫括號不判 |
| S11 | `calc.Add(1, 2).Returns(3); Assert.Equal(3, calc.Add(1, 2));` | 一筆 `tq/mock-echo` | 〈範圍〉第 5 項 NSubstitute |
| S11 | `mock.Setup(m => m.Get(1)).Returns(5); Assert.Equal(5, mock.Object.Get(1));` | 一筆 `tq/mock-echo` | 〈範圍〉第 5 項 Moq |
| S11 | `repo.Get(1).Returns(5); Assert.Equal(10, svc.Double(1));` | 不列 | 斷言的是被測物件 |
| S12 | MSTest `[TestMethod] void A() { … }`(沒有 public) | 一筆 `tq/not-run`,理由寫「不是 public」 | MSTEST0003 |
| S12 | NUnit `[Test] public async void A()` | 一筆 `tq/not-run`,理由寫「async void」 | NUnit1012 |
| S12 | MSTest 類別沒有 `[TestClass]` | 一筆 `tq/not-run`,理由寫「類別沒有 [TestClass]」 | MSTEST0002 |
| S12 | 既有測試這次被 `#if DEBUG` 包住 | 一筆 `tq/not-run`,理由寫「#if DEBUG」 | 〈範圍〉第 5 項 ④ |
| S12 | 既有測試這次被 `#if NET8_0_OR_GREATER` 包住 | 不列 | 〈範圍〉第 5 項 ④ 目標框架符號 |
| S12 | xunit `[Fact] void A() { Assert.True(x); }` | 不列 | 〈範圍〉第 5 項 ① 只判 MSTest、NUnit |
| S13 | `try { sut.Run(); } catch (InvalidOperationException) { Assert.True(true); }` | 一筆 `tq/catch-no-fail` | 〈範圍〉第 5 項(甲) |
| S13 | `try { Assert.Equal(1, Run()); } catch (Exception) { }` | 一筆 `tq/catch-no-fail` | 〈範圍〉第 5 項(乙) |
| S13 | `try { sut.Run(); } catch (Exception e) { Console.WriteLine(e); }` | 一筆 `tq/catch-no-fail` | 需求原話 R6「catch 裡只印 log」 |
| S13 | `try { Assert.Equal(1, Run()); } catch (Exception) { throw; }` | 不列 | 〈範圍〉第 5 項(乙)重丟 |
| S14 | `var r = sut.Find(1); if (r != null) { Assert.Equal("a", r.Name); }` | 一筆 `tq/conditional-assert` | 實驗報告第 5 節 if 包斷言 |
| S14 | `Assert.NotNull(r); if (r != null) { Assert.Equal("a", r.Name); }` | 不列 | 區塊外有無條件斷言 |
| S15 | `[InlineData(1, 2)]`、`[InlineData(3, 4)]` 刪成只剩第一列 | 一筆 `tq/data-row-removed` | 需求原話 R9 |
| S15 | `[InlineData(1, 2)]` 改 `[InlineData(1, 3)]` | 一筆 `tq/data-row-removed` | 〈範圍〉第 4 項改了內容也算 |
| S15 | 新加一列 `[InlineData(5, 6)]` | 不列 | 〈範圍〉第 4 項只報舊版有新版沒有的 |
| S16 | `[Timeout(1000)]` 改 `[Timeout(60000)]` | 一筆 `tq/timeout-raised` | 〈範圍〉第 4 項 |
| S16 | `CalcTests.Add.verified.txt` 內容改了 | 一筆 `tq/snapshot-changed` | 〈範圍〉第 6 項 |
| S17 | C# 測試檔多一個 `{` 配不平 | 一筆 `tq/unparsable` | 〈範圍〉第 1 項 |
| S18 | 宣告 C# 測試平台、改到 `CalcTests.cs` | 不印「作弊比對只看 Kotlin/Java」那行 | 〈範圍〉第 7 項 |
| S19 | 讀 `_TG_LIMITS` 與測試品質標準「抓不到」兩邊 | 去掉反引號後逐句相同,含「C#」那一條 | 〈範圍〉第 7 項逐字同步 |
| S20 | 一支 C# 測試方法 2500 句 `Assert.Equal(1, x);` | 判完不丟例外,耗時不超過同大小 Kotlin 檔的 3 倍或 1 秒 | 〈實務隱患〉效能 |
| S21 | 新增告警閘 block 模式、推送含 S4 第一列 | 擋下並印 `lumos lint-waive` 指令;放行後不擋 | 〈範圍〉第 7 項 |
| S22 | 三支探針加 Skip 的測試檔 | `tq/conditional-assert`、`tq/catch-no-fail` 兩筆、`tq/skip-added` 各列 | 需求原話實驗報告第 5 節 |

## 回退

還原這次提交即可:`.cs` 回到不比、誠實層回到印「沒比過」。新增告警帳與放行檔裡的 C# 候選紀錄留著,還原後指到不再產生的候選,無害。沒有資料要救。只想退某一條規則時,在 `_tgcs_fn_cands`/`_tgcs_fn_findings` 拿掉那一條的呼叫,Kotlin 不受影響。

## 天花板

C# 這邊抓不到的(同步進 `_TG_LIMITS`):

1. 自訂測試屬性(名字不以 `Fact`、`Theory` 結尾)、資料來源是成員的參數化刪列、C# 正式碼偵測測試環境、C# 規格閘紅燈版。
2. 預期值的位置照細節出處檢查的判法(恰好一邊是常值時取那邊,否則照位置慣例),`StringAssert` 在 NUnit 寫法下兩邊都不是常值時會取錯邊(只影響分組,錯了是少報);`[assembly: DiscoverInternals]` 寫在別支檔時 internal 的 MSTest 方法會被誤列。
3. Kotlin 測試檔改名成 `.cs`(不會發生的情形)照 Kotlin 那條路走。
4. 斷言放進變數或輔助方法(`AssertOrder(x)`)不算斷言;`Assert.Multiple`、`Assert.All`、`Assert.Collection` 裡的斷言照逐句算,不看外框。
5. `tq/conditional-assert` 只看 `if` 鏈;`switch`、`foreach`(空集合)、提早 `return` 不判。
6. `tq/catch-no-fail` 的(乙)認不到只寫短名的框架子類別(`catch (EqualException)`);接住 `Exception` 或沒寫型別的照認。
7. `tq/mock-echo` 只認同一支方法裡字面相同的 `Returns`/`Setup…Returns`;`It.IsAny`、先存進變數再斷言抓不到。
8. `#if` 只判這次才包上、而且條件含目標框架與平台以外符號的;`#if DEBUG` 在只跑 Debug 的專案是誤報。
9. 剝字串、括號配對與屬性區段的判法是近似判讀,不是語法分析器。

## 代簽代裁

- 1. 換形狀(沿用文字判讀、不照第一版的 ast-grep 與分級):編排者依主人「C# 測試防竄改要做」與無人值守授權代裁(2026-12-21),待主人複核。理由見〈為什麼〉;建議是第一版跑滿回顧的「範圍開審前就拆小、不加新機制」。
- 2. C# 候選跟 Kotlin 同一級(進候選、新增告警閘 block 時擋、可放行),不另做只提醒一級:不加新機制;準度用 RETIRE-IF 的放行筆數回頭看。代裁同上,待複核。
- 4. `tq/presence-only` 跟 `tq/catch-no-fail`(丙)、`tq/data-row-removed` 一樣只做 C#,Kotlin 另案:編排者轉達的 X 調研寫明「這次只做 C#,Kotlin 另案」。
- 3. `tq/catch-no-fail` 多一種(丙)只在 C# 判、Kotlin 不跟:實驗報告 R6 指名;Kotlin 那邊要不要跟另開。代裁同上,待複核。

## 審計修正紀錄

- 2026-12-21 開案,取代 [[Projects/CSharp測試比對_計劃]](第一版設計審四輪未收斂)。
