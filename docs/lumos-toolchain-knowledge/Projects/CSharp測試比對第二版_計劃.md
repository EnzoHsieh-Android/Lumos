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
  - Systems/pitfalls-lint-adapter
related:
  - "[[Projects/CSharp測試比對_計劃]]"
  - "[[Projects/CSharp測試屬性共用清單_計劃]]"
  - "[[Projects/測試訊號三條補強_計劃]]"
  - Projects/CSharp測試約束式判讀_計劃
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
- **為什麼比對自己讀 C#、不借細節出處檢查的。** Kotlin 這邊是比對自己有切方法與讀斷言的函式(`_tg_functions`、`_tg_call_parts`、`_tg_pair_key`),細節出處檢查反過來借用它。C# 這邊細節出處檢查已有自己的一套(`_so_cs_functions`、`_so_cs_statements`),但它為「找出預期值出處」而寫:只留兩個引數、抹掉約束名、屬性鏈有條數上限(設計審 r1 實跑:精度引數丟失、`Is.GreaterThan` 與 `Is.LessThan` 讀成一樣、`[Theory]` 後 130 列資料列整支方法消失)。改它會把細節出處檢查拉進這次的審查面,所以比對照 Kotlin 的形狀自己寫,只共用剝字串、括號表與測試屬性名單這三個底層。規則引擎(`_tg_fn_cands`、`_tg_fn_findings` 的規則順序、候選組法、逾時調大)不複製:語言相關的判讀函式登記在一張語言表 `_TG_LANG_OPS`(Kotlin 一列、C# 一列;先例是選擇點一語言一列的 `_CHOICE_LANGS`),兩支函式照表取用。

PRIOR-ART:世界上 C# 的測試品質工具都只看單一版本——xNose(ICSE 2024 海報,Roslyn 語法樹,16 種測試壞味道,只認 xUnit)、各框架官方分析器(xunit 的 xUnit1004 跳過、xUnit1048 async void;MSTest 的 MSTEST0002 類別、MSTEST0003 方法形狀;NUnit 的 NUnit1026 非 public),沒有「比兩版抓測試被改弱」的現成 .NET 工具 [出處:〈依據來源〉第 2 到 7 列] [因:單一版本那幾條(沒執行、跳過)的判準照分析器文件寫;比兩版的部分沿用 Kotlin 同一套] [不選:接 Roslyn 或 ast-grep(第一版走過,四輪不收斂;Roslyn 要 .NET 執行環境,零依賴家規下推送閘不能假設有)]
RETIRE-IF:C# 段上線 12 週後,至少兩個接上的 C# 專案裡,某一條規則在 C# 檔上的 `lint-waive` 放行累計至少 20 筆、抽 10 筆有一半以上是誤報 → 那一條的 C# 判法重寫或從 C# 拿掉(Kotlin 不動);整個 C# 段 12 週零命中而且兩個專案都有改過 C# 測試 → 評估整段拿掉。
REVISIT:2027-03-31 數接上的 C# 專案裡各條 C# 候選的放行筆數與誤報比例,照上面 RETIRE-IF 判;沒有兩個專案接上就把這行延 12 週並寫明理由
REVISIT:2027-03-31 `tq/data-row-removed` 把「資料列內容被改」也算進來:第一版量過的 3 筆全是誤報(有效樣本只有一個提交,[[Projects/CSharp測試比對_計劃]]),到期看這條在接上的 C# 專案的放行比例,過半是放行就把「內容被改」拆成只報不擋;輔助方法裡的斷言改動(第一版 `helper_assert_methods_changed` 那項量測)同一次看要不要另開計劃
REVISIT:[when-symbol:scripts/lumos::_tg_split_hints][by:2027-01-31] 提醒通道進主線後 rebase 上去:語言表 csharp 那格 `presence_only` 換回 `_tg_cs_presence_only`、`_TG_HINT_EXTS` 加 `.cs`,讓 C# 的 `tq/presence-only` 走提醒通道;同時拿掉抓不到清單裡「C#:新寫的測試只有有值斷言…這次不報」那句(測試品質標準同步改)。這份推送時通道還沒進主線,這條先關著(代裁 12) [closed:2026-12-22 [[Projects/決定分類與等價證據與有值斷言_計劃]] 合主線時已打開]
REVISIT:2027-03-31 修掉〈天花板〉代碼審 r3 那三個缺口並同步進 `_TG_LIMITS` 與測試品質標準:跳過理由改照呼叫的引數位置認(第二個引數或具名 `reason:`、`message:`,依 Xunit.SkippableFact 與 NUnit 的方法簽名),目標框架符號改照微軟〈Target frameworks〉的 Preprocessor symbols 格式整字比對;不修就寫明理由並加 `[closed:日期 理由]`
REVISIT:2027-06-30 評估細節出處檢查的 `_so_cs_functions`、`_so_cs_statements` 改用比對的 `_tg_cs_functions`、`_tg_cs_call_parts`(同 Kotlin 細節出處檢查借用 `_tg_functions` 的方向;現況 C# 切方法有存在性檢查的 `TEST_METHOD_RE`、細節出處檢查、比對三套),另開計劃;不改就寫明理由並加 `[closed:日期 理由]`

## 用詞

- **C# 測試檔**:副檔名 `.cs`(大小寫不分)、新舊兩版任一版剝掉註解與字串後,有「屬性區段(見下)裡某一項的名字是測試屬性名」的那支檔,而且路徑不在 `_tg_kind` 排除的地方(規則包樣本、`buildSrc`、`build-logic`、`.verified.`)。測試屬性名只經 `_cs_test_attr_pattern()` 判(單一來源 [[Projects/CSharp測試屬性共用清單_計劃]]:`Fact`、`Theory`、`SkippableFact`、`Test`、`TestCase`、`TestCaseSource`、`TestMethod`、`DataTestMethod`,以 `Fact`、`Theory` 結尾的名字,可帶 `Attribute` 尾、命名空間與 `global::`)。名字比對用 `re.match(_cs_test_attr_pattern(), 名字 + "]")`(錨在名字開頭;那支樣式尾端是前瞻、要看到一個 `]`、`(`、`,` 或空白才算完、不吃字元,所以不用 fullmatch;不用 search,不然 `SlowTest`、`IntegrationTest` 這種中段含 `Test` 的自訂屬性也會中);命名空間超過那支樣式的 8 段上限的認不到(進天花板)。判法是一支函式 `_tg_cs_is_test_text(text)`,比對與誠實層共用。只有讀不到內容(太大、讀不出)時才退回路徑判法 `_cs_choice_test_name`。
- **判讀文字**:原文經 `_strip_c_comments(…, csharp=True, keep_length=True, blank_strings=True)` 剝掉註解、把字串內容換成空白(引號照留),再把前置處理指令行(去掉行首空白後以 `#` 開頭的整行,不分哪一種指令)整行抹成空白(長度不變;抹之前先記下每行的位置與文字)。字串裡的 `[Fact]`、括號、`Assert.` 因此都不算數。下面的掃描、斷言與條件判讀都在判讀文字上做,`#if (DEBUG)` 不會被當成 `if (` 敘述。括號表用 `_rg_bracket_map`。
- **屬性區段**:判讀文字裡一個配得到 `]` 的 `[`,它前一個非空白字元是 `{`、`}`、`;`、`]` 或檔頭;區段內容照最外層逗號切成項,每項的名字是 `(` 之前那段(去掉 `assembly:` 這類目標前綴)。
- **測試方法**(掃描器 `_tg_cs_functions`,線性、不設條數上限):找每個含測試屬性名的屬性區段;往前、往後收相鄰的屬性區段(中間只隔空白或被抹掉的前置處理指令行,靠括號表一跳而過);接著是修飾字(`public`、`internal`、`protected`、`private`、`static`、`async`、`virtual`、`override`、`sealed`、`new`、`unsafe`、`extern` 任意順序,存取修飾字可以省略)、回傳型別(以 `(` 開頭的元組型別用括號表跳過;泛型 `<…>` 照角括號配平)、方法名、可選的泛型參數、`(` 參數列 `)`、可選的 `where …` 限制,最後是 `{` 配到的 `}`(方法本體)或 `=>` 到下一個最外層 `;`(運算式本體)。哪一步對不上就不算這個測試方法,從這次收到的整串相鄰屬性區段的最後一個之後繼續找(那一串裡的區段都不再當起點,所以 2 萬個 `[TestCase]` 後面接的是欄位或抽象方法時也只掃一遍);認到了就從方法結尾之後繼續找,已經收進某支方法的屬性區段不再當起點(NUnit 疊 5000 個 `[TestCase]` 只產生一支方法,整段工作量跟長度成正比)。修飾字另含 `partial`、`abstract`、`readonly`、`required`、`file`;回傳型別是一串「識別字或 `global::`、`.`、配平的 `<…>`、`[]`、`?`、`*`」,或以 `(` 開頭的元組型別(括號表跳過)再接 `?`、`[]`;`ref`、`ref readonly` 前綴照收。
- **類別路徑**:一次線性掃描,碰到 `namespace 名;`(檔案範圍)或 `namespace 名 {` 推入命名空間;碰到某個 `{` 時看它的開頭(從前一個 `;`、`{`、`}` 之後、跳過屬性區段到這個 `{`),開頭裡第一個型別關鍵字 `class`、`struct`、`record`、`interface`(`record struct`、`record class` 取最後一個關鍵字後面的名字)出現在任何 `:`、`where`、`(` 之前,就是一個型別,名字是關鍵字後面那個識別字(泛型參數不進名字);同時記下開頭裡的屬性區段原文與修飾字(含 `public`、`partial`、`abstract`)。`where T : class` 裡的 `class` 出現在 `where` 之後,不算。類別路徑照 Kotlin `_tg_path_join` 的同一個上限(`_TG_MAX_PATH_CHARS`,超過換成前段加摘要),深層巢狀時函式鍵長度不跟深度平方成長。
- **`#if` 分支**:前置處理指令照堆疊算,每個測試方法記包住它的分支條件清單:`#if A` 記 `A`(條件文字去掉頭尾空白,含行尾的 CR;檔首的 BOM 先去掉再判第一行是不是指令行);`#elif B` 記 `!(A) && B`;`#else` 記 `!(A)`(前面有 `#elif` 時把每個前條件都取反用 `&&` 接);巢狀的由外到內列。堆疊不平衡時不丟例外:多出來的 `#endif`、`#else`、`#elif` 忽略;檔尾還沒收的分支照當包到檔尾。
- **函式鍵**:類別路徑 + `.` + 方法名 + `(` + 參數型別清單 + `)`。參數列照最外層逗號切:小括號、中括號、大括號照括號表算深度,角括號只有「緊接在識別字後面的 `<`」才算開、配到的 `>` 才算關(`1 << 2`、`x > 1` 這類運算子不影響深度),每個參數去掉前面的屬性區段、去掉最外層 `=` 之後的預設值、去掉最後一個識別字(參數名),保留 `ref`、`in`、`out`、`params`、`this`,去空白。同一鍵第 n 次出現(`#if`/`#elif`/`#else` 各一份、泛型與非泛型同名類別)加 `#n`(同 Kotlin 的計數)。
- **身分**:候選指紋裡的 ident(同 Kotlin `_tg_cand`);跳過這類「數次數」的規則,同一個身分在新版出現的次數比舊版多才報。
- **誠實層**:宣告了某語言、但比對沒比過的檔,在輸出裡講「沒比過」那一段([[Projects/CSharp誠實層_沒檢查要講_計劃]])。
- **斷言**:下列之一(判讀文字上找):
  - 靜態斷言:`Assert`、`ClassicAssert`、`CollectionAssert`、`StringAssert`、`FileAssert`、`DirectoryAssert` 類別的方法呼叫(前面可帶 `global::` 與命名空間);檔裡有 `using static` 引入上面任一類別時,沒有類別名的同名呼叫(`Equal(1, x)`)也算,但前面不能是 `.`、`::` 或識別字字元(`items.Contains(x)` 不算),而且那個名字不是這支檔自己宣告的方法。`Assume` 與下面的跳過呼叫不算斷言。
  - 流暢斷言:FluentAssertions 的 `….Should()` 後面接判斷;Shouldly 的 `….ShouldXxx(…)`(名字要符合 `Should(?:Not)?(?:Be|Contain|Throw|Match|StartWith|EndWith|AllBe|HaveSingleItem|SatisfyAllConditions)\w*`;`ShouldRetry`、`ShouldNotify` 這類領域方法不算)與靜態的 `Should.Throw`、`Should.ThrowAsync`、`Should.NotThrow`、`Should.NotThrowAsync`、`Should.CompleteIn`;TUnit 寫法 `Assert.That(x)` 後面接鏈(`.IsEqualTo(5)`)當流暢斷言,主詞是 `x`。
  - 互動驗證:Moq 的 `.Verify(`、`.VerifyAll(`、`.VerifyNoOtherCalls(`;NSubstitute 的 `.Received(`、`.DidNotReceive(`、`.ReceivedWithAnyArgs(`、`.DidNotReceiveWithAnyArgs(`。
  - 快照:Verify 函式庫的 `Verify(`、`VerifyJson(`、`VerifyXml(`(前面沒有 `.`)與 `Approvals.Verify…(`。
  - **外框**:`Assert.Multiple`、`Assert.MultipleAsync`、`Assert.EnterMultipleScope`、`Assert.All`、`Assert.Collection` 本身不算一條,掃描從它的左括號之後往裡繼續找,裡面的斷言逐句算(其他斷言也一樣往裡找,`Assert.Throws(() => { Assert.Equal(1, x); })` 算兩條)。所以把三句包進 `Assert.Multiple` 還是三條;`Assert.Collection` 刪掉一個 lambda 少一條。
  - **跳過呼叫**(不算斷言):`Assert.Ignore`、`Assert.Inconclusive`、`Assert.Skip`、`Assert.SkipWhen`、`Assert.SkipUnless`、`Assert.Pass`、`Skip.If`、`Skip.IfNot`、`Assume.That`。
- **主詞**:流暢斷言從 `.Should(`、`.ShouldXxx(` 往回收成員存取鏈:識別字、`.`、`?.`、`!`、`this`、`base`、`new` 照收,碰到 `)`、`]`、`}` 用括號表跳到配對的左邊照收;碰到 `>` 照角括號配平跳到配對的 `<` 再接前面的識別字照收(`provider.GetService<IFoo>()` 整段是主詞);字串與字元常值(判讀文字裡兩個引號之間已是空白)從收尾引號往回找到開頭引號整段收,前綴 `@`、`$`、`u8` 尾與原始字串的連續引號照收,所以 `"x".Should()` 的主詞是常值 `"x"`;空白只在緊鄰 `.` 時照收(跨行串接);其他字元(運算子、`=`、`return` 前的空白、`if (…)` 的右括號前面那個空白)停;最多往回看 `_TG_MAX_STMT_CHARS` 字。`if (c) r.Should().Be(1)` 的主詞是 `r`;`new[] { 1, 2 }.Should()` 的主詞是 `{ 1, 2 }`(`new[]` 前面隔空白停)。
- **有值斷言**(只檢查有東西、不檢查是什麼):`Assert.NotNull`、`Assert.IsNotNull`(含 `ClassicAssert.`)、`Assert.NotEmpty`、`Assert.IsNotEmpty`、`Assert.That` 第二個引數是 `Is.Not.Null` 或 `Is.Not.Empty`、流暢鏈只有 `NotBeNull()`、`NotBeEmpty()`、`ShouldNotBeNull()`、`ShouldNotBeEmpty()`。
- **常值**:數字(含負號與型別尾碼)、字串(一般、逐字 `@"…"`、內插 `$"…"`、原始 `"""…"""`)、字元、`true`、`false`、`null`、`default`。
- **框架**(只有 `tq/not-run` 用):看測試屬性名,`TestMethod`、`DataTestMethod` 是 MSTest,`Test`、`TestCase`、`TestCaseSource` 是 NUnit,`Fact`、`SkippableFact` 與以 `Fact` 結尾的是 xunit;`Theory` 在檔裡有 `using NUnit.Framework` 時是 NUnit,否則是 xunit;檔裡有 `using TUnit` 時一律當 TUnit(`tq/not-run` 不判)。

## 範圍

1. **認檔與分流**(`scripts/lumos`,家:[[Systems/test-guard]]):
   - `_tg_kind` 先判檔名含 `.verified.`、不在 `_TG_IMG_NOT` 排除目錄,而且路徑像測試(`_rg_is_test_path`、`_TG_IMG_DIR`,或某一層目錄名以 `Tests`、`Test` 結尾,不分大小寫,涵蓋 `MyApp.Tests`、`MyApp.UnitTests`)的回 `image`(第 6 項;`Foo.verified.cs` 也算快照);路徑不像測試的 `.verified.` 檔照舊判(`src/main/resources/seed/user.verified.json` 不算快照,Kotlin 專案行為不變)。再對副檔名 `.cs`(轉小寫比;副檔名由 `_choice_lang_exts("csharp")` 取,不另寫死)回新的種類 `cs`(意思是「要讀內容才知道是不是測試檔」,所以不併進看路徑就知道的 `test`);排除規則包樣本 `_RULEPACK_SAMPLE_RE` 時副檔名那段先轉小寫再比。`_tg_kinds` 在沒有 `test` 時,任一邊是 `cs` 就回 `cs`(`Foo.cs` 改名成 `Foo.cs.disabled` 照樣進 C# 比對,當成整支測試被刪)。
   - `_tg_analyze` 對 `cs` 那幾列:另開一次 `_tg_read` 讀兩版,用自己的總量額度(同 `_TG_MAX_TOTAL` 的數值,但不跟 Kotlin 測試檔共用、也不算進紅燈版的 `consumed`),主 `_tg_read` 與 `consumed` 先把 `cs` 列濾掉(`cs` 列只在這一次讀),所以改了大量 C# 正式碼不會擠掉 Kotlin 測試檔的額度;這次讀取的順序先排路徑像測試(`_cs_choice_test_name`)的、再排其他,所以大量產生碼不會把測試檔擠成 `TOOLARGE`;兩版 `_tg_cs_is_test_text` 都不成立就不比、也不列候選(誠實層照列,第 7 項),那兩版內容當場丟掉不留;額度用完被標 `TOOLARGE` 的 `.cs` 照下面「太大」那條處理;成立的交給新的 `_tg_cs_test_file`(形狀照 `_tg_test_file`,切法換 C#;Kotlin 的 `_tg_test_file` 不動),照 Kotlin 測試檔同一套處理超長行(抹掉另列 `tq/too-large`)與含 NUL(`tq/unparsable`)。括號配不平(小、中、大括號各自左右數目不等,或 `_rg_bracket_map` 配不到)時:檔裡有 `#else` 或 `#elif` 就改用「每組 `#if` 只留第一個分支、其餘分支抹空白」的版本再配一次,配得平就照比(其餘分支裡的測試不比,進天花板),配不平才列 `tq/unparsable`。兩版只要有一版退回,另一版也用同樣的退回版本切,不讓 `#else` 裡的測試因為只在一版被抹掉而報成被刪。`_tg_analyze` 裡 `kind == "cs"` 另一個分支,不落進正式碼那條 `_tg_main_cands`。太大、讀不出、路徑不合法(`_tg_sort_changes` 判的含換行或非 UTF-8)時,只在路徑像測試(`_cs_choice_test_name`)才列 `tq/too-large`、`tq/unreadable`,其餘不列候選(誠實層照列)。
   - `.cs` 不加進 `_TG_SRC_EXTS`:那個常數是「整個副檔名都比過」的宣告,另一個讀者是規格閘紅燈版(`_tg_rb_entry`),C# 只比有測試屬性的檔、紅燈版這次不做(〈不做〉)。常數旁的註解改寫成這個意思。
2. **切方法**:新函式 `_tg_cs_functions(text)` 照〈用詞〉的掃描器、類別路徑、`#if` 分支與函式鍵寫,回跟 Kotlin `_tg_functions` 同形的 `({函式鍵: 資訊}, 判得了嗎)`,資訊欄位同名(`start`、`end`、`decl`、`name`、`annot`、`raw`、`mbody`、`sig`、`isig`、`head_s`;欄位對齊照 Kotlin 同一條不變量:`mbody`(判讀文字)與 `raw`(原文)取同一段——從方法名所在那一行的行首(同一行前面有屬性區段時,從屬性區段結尾之後起算,不把屬性或前一支方法混進本體)到方法結尾,等長、逐字元對齊,`decl` 是那一行,所以 `_tg_line_of`、拿 `mbody` 的偏移去切 `raw` 的地方都不用改;只看本體的判讀從另記的 `body_s`(本體 `{` 或 `=>` 在 `mbody` 裡的偏移)起算;`sig` 是回傳型別、參數列與本體的保留字串版去掉全部空白(照 Kotlin 的 `seg_k`;不含方法名,改名與搬家才配得起來;實作時改掉原寫的「判讀文字」:判讀文字裡字串內容已是空白,只改字串期望值會被早退當成沒改,見〈代簽代裁〉第 10 項),`isig` 是同一段保留字串內容、只去字串外空白(給「只差空白版面」那條分支用),所以 `async Task` 改 `async void` 算本體簽名有變),多幾欄 C# 專用:`attrs`(每個屬性項的名字化簡後與原文)、`mods`(修飾字集合)、`ret`(回傳型別)、`cls`(所在類別的名字、屬性區段原文、修飾字、是不是 partial 或 abstract)、`ifs`(`#if` 分支條件清單)、`fw`(框架)、`lang` = `csharp`。`annot` = 屬性區段原文,一個屬性項一行(各自去字串外空白),最後一行是修飾字(逐行比的 `_tg_timeout_raised` 因此只看含 `Timeout` 的那一項,資料列的數字變動不算逾時調大);改屬性(加跳過、刪資料列)、改修飾字都算「測試有變」——跟 Kotlin 刻意去掉修飾詞相反(C# 要抓「改成不是 public」)。屬性名的化簡(去 `global::`、命名空間、`Attribute` 尾)只用字串操作,一個函式 `_tg_cs_attr_name`。細節出處檢查的 `_so_cs_functions`、`_so_cs_statements` 這次不動。
3. **斷言判讀**(比對自己的,照 Kotlin 形狀):
   - **敘述切法** `_tg_cs_statement_spans(fn)`:照〈用詞〉的斷言與外框,從斷言字到它的右括號,再接後面連著的 `.名稱(…)` 鏈(流暢斷言從主詞起算),回 `[(敘述原文, 起, 迄)]`,上限同 Kotlin `_TG_MAX_STMTS`。
   - **拆呼叫** `_tg_cs_call_parts(stmt)`(C# 自己寫,不沿用 `_tg_call_parts`):回 `(主詞, 呼叫名, 泛型原文, [全部引數], [(鏈上名稱, 泛型原文, [引數])…])`,一個引數都不丟。呼叫名前可帶 `global::` 與命名空間(取最後一段);名稱後的 `<…>` 照角括號配平整段收成泛型原文(巢狀泛型 `Dictionary<string, int>` 也收);鏈上每一節是 `.名稱`、可帶泛型、可帶 `(…)`,沒有括號的屬性節(`.And`、`.Which`、`.Subject`、`.Value`、`.Name`)照接,名稱照記、引數記成空;主詞由〈用詞〉主詞的往回收取得,所以 `list[0]`、`a?.b`、`x!.Y` 開頭的照樣拆得出來。引數切法同〈用詞〉函式鍵的切法。
   - **期望值與分組鍵** `_tg_cs_split_expected(stmt)`,回 `(期望值, 分組鍵, [實際值])` 或 None:
     - 相等類(`Equal`、`NotEqual`、`StrictEqual`、`NotStrictEqual`、`Same`、`NotSame`、`Equivalent`、`AreEqual`、`AreNotEqual`、`AreSame`、`AreNotSame`、`AreEquivalent`、`AreNotEquivalent`):第一個引數是期望值、第二個是實際值;第三個以後是字串常值的當訊息(不進任何鍵),不是字串常值的(精度、容差、比較器、`MidpointRounding`)接進期望值。分組鍵是「方向正規名(見下)加實際值」。
     - `Assert.That(實際, 約束)`:第二個引數是字串常值時那是訊息(`Assert.That(bool, string)` 多載),當成單引數 `Assert.That(實際)`;否則約束整段原文是期望值(`Is.GreaterThan(5)` 與 `Is.LessThan(5)` 不同、`Is.True` 與 `Is.False` 不同);分組鍵是 `That` 加實際值;第三個以後的引數照上一條處理。
     - 例外類(`Throws`、`ThrowsAsync`、`ThrowsAny`、`ThrowsAnyAsync`、`ThrowsException`、`ThrowsExceptionAsync`、`ThrowsExactly`、`ThrowsExactlyAsync`):期望值是呼叫名加泛型原文或 `typeof(…)` 引數(`Throws<ArgumentNullException>` 改 `Throws<Exception>` 算被改);分組鍵是「例外」加 lambda 那個引數。`Throws<ArgumentNullException>` 改 `ThrowsAny<Exception>` 算期望值被改。
     - 流暢斷言:分組鍵是主詞;期望值是主詞之後整條判斷鏈(含 `.And`、`.Which` 之後的節)的名稱、泛型原文加各自的引數(去掉 `because` 理由那個字串常值引數)。`x.Should().NotBeNull().And.Be(5)` 改 `.And.Be(6)` 算被改。
     - 其他靜態斷言(`True`、`Null`、`Contains`…):分組鍵是「方向正規名加全部引數」(同 Kotlin `_tg_pair_key` 的方向互換組),所以 `Assert.True(a)` 改 `Assert.True(b)` 是兩組、不配對。
   - **方向互換表**(正規名取兩者中字母序小的):`True`↔`False`、`IsTrue`↔`IsFalse`、`Null`↔`NotNull`、`IsNull`↔`IsNotNull`、`Empty`↔`NotEmpty`、`IsEmpty`↔`IsNotEmpty`、`Equal`↔`NotEqual`、`AreEqual`↔`AreNotEqual`、`Same`↔`NotSame`、`AreSame`↔`AreNotSame`、`Contains`↔`DoesNotContain`;同組裡名字換成另一方向、其他引數不變,算期望值被改。
   - **相等比對**(算「強斷言」):相等類裡 `Equal`、`StrictEqual`、`Same`、`Equivalent`、`AreEqual`、`AreSame`、`AreEquivalent`(含 `CollectionAssert.`)、`Assert.That` 約束以 `Is.EqualTo`、`Is.SameAs`、`Is.EquivalentTo` 開頭、流暢鏈上有一節的名稱整字等於 `Be`、`BeSameAs`、`BeEquivalentTo`、`Equal`、`IsEqualTo`、`ShouldBe`、`ShouldBeSameAs`、`ShouldBeEquivalentTo`(整字比,`NotBe`、`NotBeEquivalentTo`、`NotEqual` 不算)。否定方向的(`NotEqual`、`AreNotEqual`)不算強斷言。一條流暢斷言(含 `.And` 接的節)有一節是強斷言就算一條強斷言;全鏈只有有值斷言的節才算有值斷言。
   - **有值斷言**見〈用詞〉;同一行 `Assert.Equal(5, x)` 換成 `Assert.NotNull(x)` 時斷言條數不變、相等比對條數少一,照 `tq/assert-weakened` 報。
   - **實際值是常值**:相等比對的實際值、`Assert.True`/`IsTrue`/`False`/`IsFalse` 的條件、流暢斷言的主詞是常值(`5.Should().Be(5)`)。
   - **跟 Kotlin 判讀函式的對照**(這張是實作對照,不等於語言表的格;語言表 `_TG_LANG_OPS` 只收規則引擎直接呼叫的那幾格,每格兩語言同簽名、同回傳形狀,表旁逐格註明;拆呼叫兩語言回傳形狀不同,只給各自語言的判讀函式內部用,不進語言表):敘述切法 `_tg_statement_spans` → `_tg_cs_statement_spans`;取文字 `_tg_statements` → 由前者取;拆呼叫 `_tg_call_parts` → `_tg_cs_call_parts`;期望值與分組鍵 `_tg_split_expected`、`_tg_pair_key` → `_tg_cs_split_expected`;只差期望值 `_tg_expected_changed` → `_tg_cs_expected_changed`(用 C# 的方向互換表);實際值是常值 `_tg_const_stmt` → `_tg_cs_const_stmt`;強斷言條數 `_tg_strong` → `_tg_cs_strong`;有沒有斷言 `_tg_has_assertion` → `_tg_cs_has_assertion`;相等兩側 `_tg_eq_sides` → 由 `_tg_cs_split_expected` 取;單一版本規則 `_tg_catch_no_fail`、`_tg_dangling`、`_tg_self_compare`、`_tg_mock_echo`、`_tg_not_run`、`_tg_conditional` → 各自的 `_tg_cs_` 版;跳過與門檻次數 `_tg_test_hits` → `_tg_cs_test_hits`。頂層逗號切分另寫 `_tg_cs_split`(回每段的起迄偏移),不併進既有的 `_rg_split_args`:呼叫端要拿偏移回原文取字串內容,而且 C# 的 `<` 只在緊接識別字時才算角括號(`List<int, string>` 裡的逗號不切、`a < b, c` 照切);`_rg_split_args` 回的是文字、角括號只有「全認」與「全不認」兩種,加參數等於在共用函式裡另養一套 C# 規則(代碼審 r1 架構對齊席點名,編排者裁不併)。
4. **兩版比的規則**(不另寫 `_tg_cs_fn_cands`:`_tg_fn_cands`、`_tg_fn_findings`、`_tg_expected_cands` 加選填參數 `lang="kotlin"`,語言相關的那幾步照 `_TG_LANG_OPS[lang]` 取函式,規則順序、候選組法、逾時調大共用;Kotlin 那一列填現有函式,行為不變;語言鍵用 `_CHOICE_LANGS` 同一套 `kotlin`、`csharp`;共用函式裡寫死 Kotlin 的幾處也進表:`_TG_EXPECTED_ANN` 的三處用法(有沒有斷言、斷言列表判不判、新加 `expected=` 算跳過)取表裡的 `expected_ann`(C# 填永遠不中的樣式,NUnit `ExpectedResult` 由分組鍵處理)、`_tg_strip(keep_strings=True)` 與 `_tg_ws_keep_strings` 取表裡的保留字串版判讀文字(C# 是 `_strip_c_comments(csharp=True, keep_length=True)` 不抹字串,跟 `mbody` 等長)、`_tg_fn_cands` 開頭的早退取表裡的 `changed(prev, f)`(Kotlin 比 `sig`、`annot`;C# 多比 `ifs`、`cls`)):
   - **哪些測試要判**:本體簽名或 `annot` 變了 → 這一節與第 5 項的規則全判;只有 `ifs` 或 `cls` 變了(本體與屬性都沒動)→ 只判 `tq/not-run`,而且只報這次才成立的那幾條(舊版同一支方法已經成立的不報);跳過類(`tq/skip-added`、`tq/timeout-raised`)走整檔的次數比對,不受這條限制;四樣都沒變 → 不判。所以類別只加一個 `[Trait]` 不會讓整類的舊測試重判。
   - `tq/test-removed`:舊版有、新版沒有的函式鍵(本體簽名一樣的配成改名或搬家,同 `_tg_renames`)。C# 測試檔加進 `_tg_test_rules` 的同一份清單:那份清單的元組現在是六欄(第 6 欄是「斷言訊息在後」的布林 `kt`),尾端加第 7 欄語言(`kt`/`cs`),四個拆它的地方(`_tg_test_rules` 兩處、`_tg_renames`、紅燈版 `_tg_rb_compare`)同步改;`_tg_test_rules` 把第 7 欄當 `lang` 傳給 `_tg_fn_cands`;`_tg_renames` 的配對鍵改成(語言, 本體簽名),不跨語言配(空本體 `{}` 不會把 Kotlin 與 C# 配在一起);紅燈版不按語言篩:C# 測試檔進不了紅燈版,是因為紅燈版紀錄的測試檔路徑只收 `_TG_SRC_EXTS` 列的副檔名(`_tg_rb_entry`),C# 的紅燈版紀錄一律列 `tq/redbase-unreadable`(代碼審 r3 架構對齊席指出原句跟程式不符)。
   - `tq/skip-added`:身分法照 `_tg_test_hits`(這支方法或「檔:路徑」→ 出現次數,新版比舊版多才報)。跳過記號:屬性 `Ignore`、`Explicit`、`Platform`、`OSCondition`、`IgnoreIf`(名字化簡後比);任何屬性帶 `Skip =`、`SkipUnless =`、`SkipWhen =`、`Ignore =`、`IgnoreReason =`、`IgnoreMessage =`、`Explicit =` 引數;〈用詞〉的跳過呼叫(`Assert.Pass` 只在它後面還有斷言時算);排在某一句斷言之前的 `return;`(非 async 的 `Task`、`ValueTask` 方法裡 `return Task.CompletedTask;`、`return default;` 也算),但 `return` 外面任何一層大括號(到方法本體為止)是 lambda 或區域函式的本體時不算(那是它們自己的 return):那個 `{` 前面是 `=>` 或 `delegate`,或前面是 `)` 而配到的 `(` 前面那個字不是控制敘述關鍵字(`if`、`for`、`foreach`、`while`、`using`、`lock`、`fixed`、`catch`、`switch`、`when`)——是這些關鍵字的就是控制區塊,`if (!ready) { return; }` 照算;`else`、`do`、`try`、`finally`、`checked`、`unchecked` 後面直接接 `{` 的也是控制區塊。屬性那類身分固定「跳過」(改理由不算新增),呼叫與 return 那類身分帶整個敘述加它前面那個 `if (…)` 條件(沒有 `if` 時就是敘述本身);跳過呼叫的引數逐個拆開,整個引數就是一個字串的(理由,含具名 `reason:` 與內插字串)換成空字串,所以只改理由不報、條件裡的字串改了照報——這點跟 Kotlin 的 `_tg_test_hits` 不同(那邊整句原樣,改理由也算新的),是代碼審 r2 正確性席要求的。類別上的屬性身分是「檔:路徑」。
   - `tq/assert-weakened`:斷言條數、相等比對條數變少,或實際值是常值的條數變多(同 Kotlin)。
   - `tq/expected-changed`:兩版斷言依分組鍵分組、組內扣掉一字不差的、照順序配,配上的期望值不同(或方向互換)就報。沿用 `_tg_pairs` 的配法,`_tg_pairs` 收一支取鍵函式(敘述 → 分組鍵或 None),呼叫端照語言表的 `pair_key` 給:Kotlin 是 `_tg_pair_key`,C# 是 `_tg_cs_pair_key`(代碼審 r2 架構對齊席:原本 `key=None` 走預設分支,收進語言表後沒有呼叫端,拿掉)。
   - `tq/data-row-removed`(新規則,R9):既有測試的資料列屬性 `InlineData`、`TestCase`、`DataRow`(名字化簡後比)。每列的內容取位置引數加 `ExpectedResult =`(NUnit 那一列的預期值;改它算資料列被改),其他具名引數(`Skip =`、`DisplayName =`、`TestName =`、`IgnoreMessage =`、`Category =`、`Author =`)不算(改跳過的由 `tq/skip-added` 報),字串外的空白全去掉(`[InlineData(1,2)]` 與 `[InlineData(1, 2)]` 同一列)。兩版多重集合相比,舊版有、新版沒有的列合成**一支方法一筆**候選,身分是函式鍵加不見的列(排序後),說明列出前 5 列與總列數。整支方法被刪時不另報(由 `tq/test-removed` 報)。
   - `tq/timeout-raised`:沿用 `_tg_timeout_raised`(屬性 `[Timeout(…)]`、`Timeout = …` 字樣在 `annot` 裡)。
5. **單一版本規則**(新寫或本體、屬性改過的測試;`_tg_fn_findings` 照 `_TG_LANG_OPS["csharp"]` 取下列各條的 C# 判法):
   - `tq/no-assertion`:本體沒有任何斷言,而且屬性裡沒有 `ExpectedException`、`ExpectedResult =`。
   - `tq/presence-only`(只報不擋,跟 Kotlin/Java 同一個規則名、同一條提醒通道):**新寫的**測試(改動前沒有這支)有斷言、但每一句都是有值斷言,而且沒有互動驗證與快照。既有測試把相等比對換成有值斷言,由 `tq/assert-weakened` 報,不重複報這條。這條候選不進候選清單與離開碼、不經新增告警閘擋推送,走 Kotlin/Java 那份同名規則建的提醒通道(`_TG_HINT_RULES` 與 `_tg_split_hints`;那支只收 `_TG_HINT_EXTS` 列的副檔名,C# 在那串加 `.cs`,不另建第二條通道)。提醒通道由另一份計劃(Projects/決定分類與等價證據與有值斷言_計劃)建,不自建通道。**這份推送時通道還沒進主線,這條先關掉(不報也不擋,代裁 12)**:語言表那格先填永遠回否的函式,判讀函式 `_tg_cs_presence_only` 留著,通道進來換回那格即可。(2026-12-22 已打開:[[Projects/決定分類與等價證據與有值斷言_計劃]] 合主線時接上。)
   - `tq/dangling-assert`:FluentAssertions 的 `….Should()` 獨立成句、後面沒接任何判斷(`x.Should();`)。
   - `tq/self-compare`:相等比對的期望值與實際值原文相同、不含呼叫括號(方法名含 `equal` 或 `hashcode` 的測試不判,同 Kotlin);`Assert.True(true)`、`Assert.IsTrue(true)`、`Assert.False(false)`、`Assert.IsFalse(false)`、`Assert.That(true)`、條件以 `|| true` 結尾(假那邊 `&& false`);流暢斷言 `x.Should().Be(x)`。本體有 `Assert.Fail(` 時條件那半不判。
   - `tq/mock-echo`:NSubstitute `呼叫.Returns(值)`(呼叫是 `替身.方法(…)`)與 Moq `替身.Setup(參 => 參.方法(…)).Returns(值)`/`ReturnsAsync(值)`(呼叫改寫成 `替身.Object.方法(…)`),之後有相等比對一邊是那個呼叫(可帶 `await`)、另一邊等於那個值。
   - `tq/not-run`:理由逐條列進候選的說明,一支方法一筆(身分是函式鍵加理由):①MSTest 或 NUnit 的測試方法沒有 `public`(檔裡出現 `DiscoverInternals` 時 MSTest 這條不判);②MSTest 或 NUnit 的方法是 `async void`(xunit 不判:v2 會跑、v3 才不支援,判不出專案用哪一版);③MSTest 的類別沒有 `[TestClass]`(或 `TestClass` 結尾的屬性)或不是 `public`(類別是 `partial`、`abstract`,或檔裡出現 `DiscoverInternals` 時不判 public 那半);④`ifs` 裡有分支條件含目標框架與平台符號以外的字(例 `DEBUG`、`false`、自訂符號),而且這個條件是這次才有的(新測試一出生就在裡面也算)。目標框架與平台符號:`NET`、`NETCOREAPP`、`NETSTANDARD`、`NETFRAMEWORK` 開頭、`NET` 接數字開頭、`WINDOWS`、`LINUX`、`OSX`、`MACOS`、`IOS`、`ANDROID`、`BROWSER`,與 `!`、`&&`、`||`、括號、空白。框架是 TUnit 的不判。
   - `tq/catch-no-fail`:每個 `try` 的每個 `catch`(`catch {`、`catch (型別 名) {`、`catch (…) when (…) {` 都認):(甲)try 裡沒有預期例外寫法(`Assert.Throws…`、`ThrowsException…`、`Assert.Fail`、`throw`、恆假的 `Assert.True(false)`/`Assert.IsTrue(false)`),catch 裡有斷言或是空的;(乙)try 裡有斷言、catch 接得住斷言失敗(看結構:沒寫型別、`Exception`、`System.Exception` 這種接住全部的基底型別;或型別名含 `Assert`、以 `Xunit` 開頭、是 `ResultStateException`——三家框架斷言失敗的型別都直接繼承 `Exception`,C# 的例外名一律以 Exception 結尾,Kotlin 那種看字尾的判法用不上)、catch 裡沒有 `throw`;(丙,R6 指名的「catch 裡只印 log」)try 裡沒有斷言、catch 接 `Exception` 或沒寫型別、catch 裡有東西但沒有 `throw`、斷言、`Assert.Fail`,**而且這整個 try 敘述之後、方法結束之前沒有任何斷言**(先把例外存進變數、事後斷言的寫法不報)。
   - `tq/conditional-assert`:斷言全部落在 `if` 鏈的分支裡(沒有最後的 else,或有分支沒斷言),區塊外沒有任何無條件斷言;新函式 `_tg_cs_conditional`,照 `_tg_conditional` 的守衛順序寫,區間運算沿用 Kotlin 的 `_tg_cond_if_regions`、`_tg_cond_all_inside`,餵的是判讀文字(前置處理指令行已抹掉,`#if (…)` 不會被當成 `if (`);明確失敗另用 C# 的小正則(`Assert.Fail(`、`throw`;Kotlin 的 `_TG_COND_FAIL` 認不得 `Assert.Fail`);不接回呼區塊 `_tg_cond_cb_regions`(C# 沒有對應 `?.let`、`onSuccess` 的寫法)。
6. **Verify 快照檔**:檔名含 `.verified.` 的檔(Verify 函式庫存的基準)被改、被刪或改名時,跟截圖基準同一條 `tq/snapshot-changed`(按目錄一筆,沿用 `_tg_image_cands`;那個目錄裡有 `.verified.` 檔就帶 `lang="csharp"` 取 C# 說明,`extra` 寫「N 個基準檔」);**新增**的 `.verified.` 不列(Verify 的正常流程是新測試第一次跑產生 `.received.`、人核可後存成 `.verified.` 一起提交)。`_tg_sort_changes` 對 `.verified.` 那幾列先濾掉狀態 `A`;截圖那幾列照舊。
7. **誠實層、說明與抓不到**(誠實層那幾支的家:[[Systems/pitfalls-lint-adapter]]):
   - `_unseen_files` 加選填參數 `compared=None`(一個路徑集合,或 `None`);傳了的話,副檔名是 `.cs`、路徑在集合裡的不列,其餘照列;`None` 照舊全列。集合由 `_tg_text_compared(root, rng, deadline, memo=None)` 算(家:[[Systems/test-guard]]):範圍拆成起點與終點後,起點先經 `_tg_start` 縮到分岔點(跟比對判的同一段,主線帶進來的別人的檔不算比過),照 `_tg_changes` 取那段範圍的改動(傳了 memo 而且已有 `memo["prep"]` 就共用它的改動清單,不再叫一次 git),先濾掉 `_tg_kind` 不收的路徑與怪檔名(同 `_tg_sort_changes` 的守衛),剩下的 `.cs` 用一次 `_tg_read` 批次讀(新增的只讀新版、刪除的只讀舊版、改名讀兩版;用〈範圍〉第 1 項 C# 那筆額度),`_tg_cs_is_test_text` 任一版成立就把它在改動清單裡的路徑(改名取新路徑)收進集合。每讀完、每判完一支檔就看一次截止時間;截止時間過了、git 失敗、任何例外都回 `None`(全部照列,寧可多講),不往外丟,原因寫進 memo 的 `text_compared_err`,誠實層在清單尾加一句「C# 測試檔判讀沒做完(逾時或出錯),全部照列」;傳了 memo(`_codeloop_unseen_step` 三格共用那個)就存進去只算一次。三個呼叫端(`cmd_test_guard`、`lint-new` 文字輸出、`_codeloop_unseen_step` 的 guard 格)都用自己傳給 `_unseen_files` 的同一段範圍與同一個截止時間呼叫它,加上起點先經 `_tg_start`,所以「沒比過」清單跟比對判的是同一段範圍。所以 C# 正式碼、認不到測試屬性的 `.cs`(TUnit 以外的自訂屬性、SpecFlow 的 `[Given]`)照列「沒比過」;有 `[Fact]` 這類屬性的測試檔不再列。
   - `_unseen_guard_lines` 結尾寫死的「作弊比對只看 Kotlin/Java,沒比過它們」改成「作弊比對只看 Kotlin/Java 與有測試屬性的 C# 測試檔,沒比過它們」。會變的既有測試(改測試總檔要先簽名):`t_honest_test_guard_names_unseen_cs`、`t_honest_test_guard_unseen_list_capped`、`t_lint_new_says_cs_tests_not_compared`、`t_code_loop_block_still_says_unseen`(它提交一支帶 `[Fact]` 的測試檔、斷言 guard 格列 1 支 .cs,是 [[Systems/pitfalls-code-loop]] 一條 PITFALL 的綁定測試);動手前 `grep -n` 找出測試總檔裡所有斷言「作弊比對只看」或「作弊比對 N 支」的測試逐支讀過,用的 `.cs` 內容有測試屬性的改成沒有、或改斷言新行為,清單以 grep 結果為準。同步改 [[Projects/CSharp誠實層_沒檢查要講_計劃]] 那句「常數只在那道真的做出新語言的比對之後才改」,補一句 C# 改用逐檔判法、常數不動。
   - 其他寫死「Kotlin/Java」的字樣一起改:`lint-new` 那段註解、放行小結的「作弊比對看過 Kotlin/Java 的改動」、`test-guard` 的 HELP 描述、`skills/lumos-project-notes/commands/06-代碼審與推送.md` 講作弊候選的那格(只認 Kotlin/Java 那句;改時保留 `t_test_signal_docs_wired` 要求的「斷言全在條件或回呼裡的新測試(`tq/conditional-assert`)」子字串)、`skills/lumos-project-notes/commands/test-quality-standard.md`〈升級說明〉「任何 Kotlin/Java 專案(含 JVM 後端)改到測試檔或正式程式檔都會跑」那句(改成含有測試屬性的 C# 測試檔)。
   - `_TG_WHY` 加 `tq/data-row-removed`、`tq/presence-only`;說明裡寫死 JUnit、MockK、`?.let`、截圖的那幾條(`tq/not-run`、`tq/dangling-assert`、`tq/mock-echo`、`tq/catch-no-fail`、`tq/conditional-assert`、`tq/snapshot-changed`)的 C# 字樣放在 `_TG_LANG_OPS["csharp"]["why"]`(只放這幾條;快照那條寫「看 `.verified.` 前後差異,確認是需求要的輸出改變」),不另開一張表;`_tg_cand` 加選填參數 `lang`,有覆寫就取覆寫、沒有的照用 `_TG_WHY`(指紋不含 `lang`,不影響既有指紋)。`_TG_SINGLE_VERSION_RULES` 加 `tq/presence-only`。Kotlin 規則包的接線檢查(`configs/ast-grep/kotlin-android/check.py` 的 `tq_wiring_problems`)只檢查型錄指到的 `tq/` 代號在 `_TG_WHY` 裡,方向相反、不用改;新規則有沒有說明由 S21 把關。
   - `_TG_LIMITS` 改寫:元組的每一個元素算一句,開頭標它講的是哪一邊——「Kotlin/Java:」「C#:」或「共通:」(元素內部原有的 `;` 照留,前綴只在元素開頭)。現有 14 個元素逐一分類:第 1 個(只認 `@Test` 這類註記)只留 Kotlin/Java 那半、標 Kotlin/Java,「其他語言(例如 .cs)會在提醒裡講沒比過」與「C# 的 conditional-assert 要等」兩句拿掉;第 2 個(實作寫死測試輸入)、第 5 個(建置檔與 CI、catch 裡有 throw 字)、第 6 個(同名互抵、放行沿用)、第 7 個(超長行、assume 尾段、單獨 CR)、第 14 個(近似判讀)標共通;第 3、4、8、9、10、11、12、13 個標 Kotlin/Java。C# 那幾句照〈天花板〉逐項各成一個元素。測試品質標準〈推送前的防竄改檢查〉的「抓不到」等於這些元素用 `;` 接起來,逐字同步。
8. **文件與圖譜**:
   - 測試品質標準(`skills/lumos-project-notes/commands/test-quality-standard.md`)〈推送前的防竄改檢查〉「抓什麼」補 C# 與 `tq/data-row-removed`、`tq/presence-only`;[[Systems/test-quality-cli]] 記一行:標準文件的抓不到清單改成逐句標語言。
   - `skills/lumos-project-notes/commands/06-代碼審與推送.md` 列 `tq/` 候選種類那一格補資料列被刪;只檢查有值那條暫時關閉(代裁 12),等提醒通道進主線、照〈為什麼〉那行綁 `_tg_split_hints` 的回頭條件打開時再補。
   - [[Systems/test-guard]]:加 WHY(為什麼沿用文字判讀、為什麼比對自己讀 C#、為什麼不做紅燈版);把那行等 C# 的 REVISIT 加 `[closed:]`;那篇寫「作弊比對只認 `_TG_SRC_EXTS`」的 WHY 改成「整副檔名認得的看 `_TG_SRC_EXTS`,C# 逐檔判」。
   - 第一版 [[Projects/CSharp測試比對_計劃]] 標 `superseded`、`被取代` 指到這篇,同一次把它自己的每一行 REVISIT(綁 `sgconfig.yml` 的與綁自己狀態的)加 `[closed:YYYY-MM-DD 第一版作廢改走第二版]`(日期填推送那天;結案標記一律「日期 空格 理由」,理由至少 4 個實字)。
   - 第一版作廢會觸發的別篇回頭行,同一次處理:[[Projects/CSharp測試約束式判讀_計劃]] 的範圍(NUnit 約束改了算期望值被改)已由這篇範圍 3 做掉,標 `superseded` 指到這篇、它的 REVISIT 加 `[closed:]`;[[Projects/CSharp後端平移總路線_計劃]] 分層表第 3 層那一格改成現況(第③份改走第二版),那行 `[when-status:…]` REVISIT 改成帶日期的 `REVISIT:2027-03-31`(原第 3 層另外四樣開不開計劃,這次不決定);[[Projects/CSharp測試屬性共用清單_計劃]] 那行綁 `sgconfig.yml` 的 REVISIT 加 `[closed:YYYY-MM-DD 第二版不做 ast-grep 預篩]`。推送前 `lumos doctor` 不得再列這幾篇的到期或事件回頭行。
   - 其他會因這次變成假話的句子一起改:[[Systems/test-guard]] 那行等 C# 的 REVISIT 加結案標記時,括號裡「這次只判 Kotlin/Java」改成現況,並保留同一行的 `tq/conditional-assert` 與「C# 測試防竄改」字樣(`t_test_signal_docs_wired` 讀這一行);[[Projects/測試訊號三條補強_計劃]] 的 S6 與預期值表「抓不到要含 C# 版要等」那句改成指到這篇;[[Systems/pitfalls-lint-adapter]] 那條綁 `t_lint_new_says_cs_tests_not_compared` 的 PITFALL 字樣改成新結尾;[[Projects/CSharp誠實層_沒檢查要講_計劃]] 的 S2、S3 條款補一句「C# 改由逐檔判法,常數不動」;[[Projects/Android測試防竄改檢查_計劃]] 那行寫「C# 的同類規則還沒有」的 REVISIT 加結案標記指到這篇。
   - 實跑三支探針與一個開源風格的範例專案寫一篇驗證紀錄。

## 不做

- C# 的規格閘紅燈版(`tq/redbase-*`):紅燈版那一段讀寫都只認 `_TG_SRC_EXTS`,要另開計劃。
- C# 正式碼的「偵測自己在不在測試裡」(`tq/test-env-sniff`):Kotlin 的字表(`isRunningTest`、Robolectric)沒有 C# 對應的常見寫法。
- 數內部協作者呼叫次數(R7)。
- 自訂測試屬性(`class SlowTestAttribute : FactAttribute` 之後寫 `[SlowTest]`):名字不以 `Fact`、`Theory` 結尾的認不到,這支方法不比;整支檔沒有認得的屬性時誠實層照列「沒比過」。
- 資料來源是成員的參數化(`[MemberData]`、`[ClassData]`、`[TestCaseSource]`、`[DynamicData]`)與參數上的資料屬性(NUnit `[Values]`、`[Range]`、`[Random]`、`[ValueSource]`、AutoFixture `[InlineAutoData]`):刪值判不到。
- 細節出處檢查的 C# 切法與斷言讀法(`_so_cs_*`)這次不動,REVISIT 另案。
- 逐規則「只提醒不擋」的分級、彙總事件、ast-grep 規則包:第一版的機制,這份刻意不加(〈為什麼〉)。

## 實務隱患

- 誤報:文字判讀不是語法分析器。屬性區段的判法靠「前一個非空白字元是 `{ } ; ]` 或檔頭」(〈用詞〉),集合運算式寫在 `{`、`;` 之後(例 `{ [1, 2] … }` 這種沒有指派的寫法)會被當成屬性區段;但只有內容裡的名字是測試屬性名才會開始認方法,後面還要接得上修飾字、回傳型別、方法名與參數列,最壞是一支不是測試的方法被當成測試比(多一條可放行的候選),不會漏掉真的測試。
- 誤報:`tq/catch-no-fail` 的(丙)會列出測試本體裡「清理資源、失敗就記 log」而且之後沒有斷言的 try/catch;跟 Kotlin 的(甲)一樣是可放行的候選,寫進天花板。
- 誤報:`tq/not-run` 的 `#if DEBUG` 在只跑 Debug 組態的專案其實會跑;照列,說明裡寫「確認 CI 跑的組態」。
- 誤報:相等類第三個以後的引數若是放在變數裡的訊息(`Assert.AreEqual(5, x, msg)`),改那個變數會被當成期望值被改;可放行,進天花板。
- 漏報:`Assert.True(x == 5)` 改成 `Assert.True(x == 6)` 是兩組(分組鍵帶全部引數),不報期望值被改(同 Kotlin)。
- 效能:跟 Kotlin 同一套上限(單檔 5 MB、10 萬行、單行 2 萬字、一支函式 2000 筆斷言);掃描器、類別路徑、主詞往回收都靠括號表一跳而過,不逐字回頭重掃、不用有回溯風險的長正則,大輸入條款(S20)量耗時。誠實層的逐檔判法要讀 `.cs` 兩版,共用 `_UNSEEN_BUDGET`,逾時照列。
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
| `tq/not-run` async void(只判 NUnit、MSTest) | NUnit1012 async 測試要有非 void 回傳型別;xUnit1048 async void 在 v3 不支援(v2 會跑,判不出版本所以 xunit 不判) | https://docs.nunit.org/articles/nunit-analyzers/NUnit1012.html 、https://xunit.net/xunit.analyzers/rules/xUnit1048 |
| 跳過屬性與引數 | xunit `Skip =`(xUnit1004)、NUnit `[Ignore]`、`[Explicit]`、`TestCase(Ignore=…)`、MSTest `[Ignore]` | https://xunit.net/xunit.analyzers/rules/xUnit1004 、https://docs.nunit.org/articles/nunit/writing-tests/attributes/ignore.html |
| 期望值在第一個引數 | xunit `Assert.Equal(expected, actual)`、MSTest `Assert.AreEqual(expected, actual)`、NUnit 經典斷言同 | https://learn.microsoft.com/dotnet/api/microsoft.visualstudio.testtools.unittesting.assert.areequal 、https://github.com/xunit/assert.xunit |
| 精度與容差進期望值 | xunit `Assert.Equal(double, double, int precision)`、tolerance 與 `MidpointRounding` 多載 | https://xunit.net/xunit.analyzers/rules/xUnit2016 、https://xunit.net/releases/v2/2.4.2-pre.12 |
| 約束整段當期望值 | NUnit 約束模型:判斷整個放在 `Assert.That` 第二個引數,可串 `.And` | https://docs.nunit.org/articles/nunit/writing-tests/assertions/assertion-models/constraint.html 、https://docs.nunit.org/articles/nunit/writing-tests/constraints/Constraints.html |
| 線性掃描器取代有上限的長正則 | .NET 正則最佳做法:重複群組的選項要互斥,回溯會爆;設計審 r1 實跑 `[Theory]` 後 130 列資料列整支方法消失 | https://learn.microsoft.com/dotnet/standard/base-types/backtracking-in-regular-expressions 、`governance/review-reports/CSharp測試比對第二版/r1-intake.md` |
| 誠實層逐檔判「比過」 | CodeQL:抽取診斷只涵蓋看過的檔,沒看到的不會被報 → 不能按副檔名一刀切當成看過 | https://docs.github.com/en/code-security/how-tos/scan-code-for-vulnerabilities/troubleshooting/troubleshooting-analysis-errors/extraction-errors-in-the-database |
| catch(丙)要求之後沒有斷言 | 測試壞味道目錄的 Exception Handling 只要有 try/catch 就列,太寬;先存例外再斷言是常見寫法 | https://test-smell-catalog.readthedocs.io/en/latest/Issues%20in%20test%20steps/Issues%20in%20exception%20handling/Exception%20Handling.html |
| 新增的 `.verified.` 不列 | Verify 流程:第一次跑產生 `.received.`,人核可後存成 `.verified.` 提交 | https://github.com/VerifyTests/Verify |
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

- [S1] 當改動裡有 `.cs` 檔,系統應只把新舊任一版剝掉註解字串後有測試屬性的檔當 C# 測試檔比;註解掉的 `// [Fact]`、只出現在字串裡的 `[Fact]`、沒有測試屬性的正式碼、規則包樣本夾裡的 `.cs` 都不產生候選;`Foo.CS` 照比 [test:t_tq_guard_cs2_detect] [scope:1]
- [S2] 當 C# 測試檔有巢狀類別、檔案範圍命名空間、`record` 與主要建構式、`where T : class` 限制、多載、運算式本體、泛型方法、沒有存取修飾字的方法、`partial` 方法、回傳 `Task?` 或 `System.Threading.Tasks.Task` 的方法、`#endregion` 或 `#nullable` 之後的方法、NUnit 疊多個 `[TestCase]` 的方法、`#if`/`#elif`/`#else` 三份,系統應照〈用詞〉各切出一支、函式鍵各一個;只改命名空間或類別名、本體沒動的測試不報刪除 [test:t_tq_guard_cs2_split] [scope:2,4]
- [S3] 當既有 C# 測試方法被刪,系統應列 `tq/test-removed`(一支檔一筆、列出名字);測試搬到同次改動的另一支 C# 檔不報 [test:t_tq_guard_cs2_removed] [scope:4]
- [S4] 當既有或新寫的 C# 測試加了 `[Ignore]`、`[Explicit]`、`[Fact(Skip = "x")]`、`[TestCase(1, Ignore = "x")]`、`[DataRow(1, IgnoreMessage = "x")]`,或類別加 `[Ignore]`,系統應列 `tq/skip-added`;只改跳過理由不報 [test:t_tq_guard_cs2_skip_attr] [scope:4]
- [S5] 當測試本體新加 `Assert.Ignore("x")`、`Assert.Inconclusive()`、`Assert.Skip("x")`、`Skip.If(true)`、`Assume.That(false)`,或 `Assert.Pass()` 後面還有斷言,系統應列 `tq/skip-added`;排在所有斷言之後的 `Assert.Pass()` 不報 [test:t_tq_guard_cs2_skip_call] [scope:3,4]
- [S24] 提醒通道(`_tg_split_hints`)還不在時,新寫的 C# 測試只有有值斷言不應落成擋推送的候選(這條暫時關閉,代裁 12);提醒通道在了以後,當新寫的 C# 測試只有 `Assert.NotNull(r)`、`r.Should().NotBeNull()`、`Assert.That(r, Is.Not.Null)` 這類有值斷言,系統應在提醒通道列 `tq/presence-only`(不算候選、不擋推送);另有一句相等比對、`r.Should().NotBeNull().And.Be(5)`、或有 Moq `Verify` 的不報 [test:t_tq_guard_cs2_presence_only] [scope:3,5]
- [S25] 當既有測試新加 `if (!ready) return;` 排在斷言之前,系統應列 `tq/skip-added`;寫成 `if (!ready) { return; }` 也照報;排在最後一句斷言之後的 `return;`、lambda 或區域函式裡的 `return;` 不報 [test:t_tq_guard_cs2_early_return] [scope:4]
- [S6] 當既有測試的期望值被改(經典斷言的預期值、`Assert.That` 的約束含約束名、流暢鏈、`True`↔`False` 與 `Equal`↔`NotEqual` 這類方向互換、精度引數、例外型別放寬(含同名泛型 `Throws<A>` 改 `Throws<Exception>`)、`.And` 之後的判斷),系統應列 `tq/expected-changed`;只改訊息、只改實際值、`Assert.True(a)` 改 `Assert.True(b)`、刪一句加一句不同實際值的不報 [test:t_tq_guard_cs2_expected] [scope:3,4]
- [S7] 當既有測試的斷言條數或相等比對條數變少(含 `Assert.Collection` 刪掉一個 lambda)、或實際值換成常值,系統應列 `tq/assert-weakened`;把幾句斷言包進或拆出 `Assert.Multiple` 不報 [test:t_tq_guard_cs2_weakened] [scope:3,4]
- [S8] 當新寫或改過的 C# 測試沒有任何斷言(只有 `Assert.Pass()` 也算),系統應列 `tq/no-assertion`;有 `[ExpectedException]`、`ExpectedResult =`、Moq `Verify`、NSubstitute `Received()`、`await Verify(x)`、`Assert.Throws`、`Should.Throw`、`using static` 引入後的 `Equal(1, x)` 的不報;`using static` 之後只有 `items.Contains(x)`、只有 `policy.ShouldRetry(ex)` 的照報 [test:t_tq_guard_cs2_no_assertion] [scope:3,5]
- [S9] 當新寫的測試有 `result.Should();` 獨立成句,系統應列 `tq/dangling-assert`;`result.Should().Be(1);` 與跨行接 `.Be(1)` 不報 [test:t_tq_guard_cs2_dangling] [scope:5]
- [S10] 當新寫的測試有 `Assert.Equal(x, x)`、`Assert.AreEqual(n, n)`、`Assert.True(true)`、`Assert.IsFalse(false)`、`Assert.True(ok || true)`、`x.Should().Be(x)`,系統應列 `tq/self-compare`;`Assert.Equal(a.GetHashCode(), a.GetHashCode())` 與方法名含 Equals 的不報 [test:t_tq_guard_cs2_self_compare] [scope:5]
- [S11] 當新寫的測試先 `calc.Add(1, 2).Returns(3)` 再 `Assert.Equal(3, calc.Add(1, 2))`,或先 `mock.Setup(m => m.Get(1)).Returns(5)` 再 `Assert.Equal(5, mock.Object.Get(1))`,系統應列 `tq/mock-echo`;斷言的是被測物件的結果時不報 [test:t_tq_guard_cs2_mock_echo] [scope:5]
- [S12] 當新寫或改過的測試是 MSTest 或 NUnit 的非 public 方法、MSTest 或 NUnit 的 `async void`、MSTest 類別沒有 `[TestClass]` 或不是 public、或這次才被 `#if DEBUG`(含 `#if (DEBUG)` 與它的 `#else` 那邊)包住、或既有的 `async Task` 測試只改成 `async void`,系統應列 `tq/not-run` 並寫出理由;xunit 的非 public 方法與 `async void`、`partial` 或 `abstract` 類別、只被 `#if NET8_0_OR_GREATER` 包住的、檔裡有 `DiscoverInternals` 的 internal MSTest 方法或類別不報;類別只加一個 `[Trait]`、本體沒動的舊測試不產生任何候選 [test:t_tq_guard_cs2_not_run] [scope:2,4,5]
- [S13] 當新寫的測試是「try 裡呼叫、catch 裡斷言而 try 沒有失敗」「try 裡有斷言而 catch (Exception) 不重丟」或「catch (Exception e) 裡只 `Console.WriteLine(e)`、之後沒有斷言」,系統應列 `tq/catch-no-fail`;`Assert.Throws`、catch 裡 `throw;`、try 尾端有 `throw new …` 或 `Assert.Fail`、先 `caught = ex;` 再在 try 之後 `Assert.NotNull(caught)` 的不報 [test:t_tq_guard_cs2_catch] [scope:5]
- [S14] 當新寫的測試的斷言全在 `if (r != null) { … }` 裡、區塊外沒有斷言,系統應列 `tq/conditional-assert`;區塊外另有一句斷言、`if/else` 兩邊都有斷言、`if (x == null) Assert.Fail("x")`、斷言只被 `#if (NET8_0)` 包住的不報 [test:t_tq_guard_cs2_conditional] [scope:5]
- [S15] 當既有參數化測試少了 `[InlineData(…)]`、`[TestCase(…)]`、`[DataRow(…)]` 的列,或某一列的位置引數或 `ExpectedResult =` 被改,系統應一支方法列一筆 `tq/data-row-removed`、說明列出不見的列;只加列、只重排、只改空白、只改 `DisplayName =` 不報;`[Theory]` 後面接 200 列資料列再刪成 100 列照報 [test:t_tq_guard_cs2_data_row] [scope:2,4]
- [S16] 當既有測試的 `[Timeout(1000)]` 改成更大、或既有的 `.verified.txt` 檔被改或被刪,系統應各列 `tq/timeout-raised`、`tq/snapshot-changed`;新增的 `.verified.txt` 不列 [test:t_tq_guard_cs2_timeout_snapshot] [scope:4,6]
- [S17] 當 C# 測試檔括號配不平、有超過 2 萬字的單行或超過單檔上限,系統應照 Kotlin 列 `tq/unparsable`、`tq/too-large`;`#if`/`#else` 兩邊各開一個類別大括號而只收一個的檔照比、不列 `tq/unparsable`,舊版平衡、新版要退回時 `#else` 裡的測試不報被刪;路徑不像測試的超大 `.cs` 不列候選 [test:t_tq_guard_cs2_limits_files] [scope:1]
- [S18] 當專案宣告了 C# 測試平台,改到有 `[Fact]` 的 `.cs` 測試檔時,`lumos test-guard`、`lumos lint-new` 與代碼審的 guard 格應不再把它列成「沒比過」;改到沒有測試屬性的 `.cs`(正式碼、用自訂屬性的測試檔)照列,結尾字樣是「作弊比對只看 Kotlin/Java 與有測試屬性的 C# 測試檔」;判法逾時時所有 `.cs` 照列 [test:t_honest_test_guard_names_unseen_cs] [scope:7]
- [S19] 當 `_TG_LIMITS` 改寫後,它應跟測試品質標準〈推送前的防竄改檢查〉的「抓不到」逐字一致(標準那邊等於元素用 `;` 接起來),每個元素都以「Kotlin/Java:」「C#:」「共通:」之一開頭,而且含 C# 那幾句 [test:t_tq_guard_cli_contract] [scope:7,8]
- [S20] 當直接把下列 C# 文字餵給 `_tg_cs_functions` 與斷言判讀:一支方法 2000 筆以上斷言、`[Theory]` 後接 2 萬列 `[InlineData]`、NUnit 疊 2 萬個 `[TestCase]`、2 萬個 `[TestCase]` 後接不是方法的欄位、測試屬性後接 9 萬行空白、400 層巢狀大括號、5000 層巢狀類別各一個 `[Fact]`,系統應認得每支方法、不丟例外,把輸入放大 4 倍時耗時增加不超過 6 倍(量的是成長倍數,看得出平方級),而且單次耗時不超過同一大小 Kotlin 檔 `_tg_functions` 的 3 倍(另有 1 秒下限) [test:t_tq_guard_cs2_large_input] [scope:2,3]
- [S21] 當 C# 候選出現在推送範圍,新增告警閘(block 模式)應擋下並印放行指令;`lint-waive` 放行後同一推送不再擋;`tq/presence-only` 不在擋的範圍(走提醒通道);新規則 `tq/data-row-removed`、`tq/presence-only` 有 `_TG_WHY` 說明 [test:t_tq_guard_cs2_gate_waive] [scope:7]
- [S22] 當實驗報告第 5 節三支 C# 探針(if 包斷言、catch 只印例外、catch 裡斷言而 try 沒失敗)與 `[Fact(Skip = "x")]` 放進一支新測試檔,`lumos test-guard` 應各自列出對應候選 [test:t_tq_guard_cs2_probes] [scope:4,5]
- [S23] 當既有的 Kotlin 比對測試照跑(例:加跳過那支),結果應跟改動前一樣 [test:t_tq_guard_skip_added] [keeps] [scope:1]
- [S26] 當第一版計劃標成 superseded 的那次推送,`lumos doctor` 應不再列第一版、約束式判讀、總路線、屬性共用清單四篇因此觸發或到期的回頭行 [manual:推送前跑 lumos doctor,逐篇確認這四篇沒有被點名的 REVISIT] [scope:8]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 新增 `CalcTests.cs`:`[Fact] public void A() { Assert.Equal(1, 2); }` | 當成 C# 測試檔比 | 〈用詞〉C# 測試檔 |
| S1 | 新增 `Calc.cs` 只有 `public int Add(int a) => a;` | 不比、不列候選 | 〈範圍〉第 1 項正式碼不比 |
| S1 | `// [Fact]` 註解掉的方法,沒有其他測試屬性 | 不當測試檔 | 〈用詞〉剝掉註解後判 |
| S1 | `Calc.cs` 只有 `[IntegrationTest] public void A() { }`、`[SlowTest] public void B() { }` | 不當測試檔、不列候選 | 〈不做〉自訂測試屬性 |
| S2 | `namespace N;` 檔裡 `class Outer { class Inner { [Fact] public void A() {} } }` | 函式鍵 `N.Outer.Inner.A()` | 〈用詞〉函式鍵 |
| S2 | `[Theory] public void A(int x)` 與 `[Fact] public void A()` 同類別 | 兩個鍵 `C.A(int)`、`C.A()` | 〈用詞〉多載 |
| S2 | `record R(int X) { [Fact] public void A() {} }` 與 `class G<T> where T : class { [Fact] public void B() {} }` | 鍵 `R.A()`、`G.B()` | 〈用詞〉類別路徑 |
| S2 | `[Test] void Priv() {}`(沒有存取修飾字) | 認得,鍵 `C.Priv()` | 〈用詞〉存取修飾字可省 |
| S2 | `#region A` 換行 `#endregion` 換行 `[Fact] public async Task? B() {}` | 認得,鍵 `C.B()` | 〈用詞〉判讀文字抹掉所有 `#` 行 |
| S2 | `[TestCase(1)]` `[TestCase(2)]` `[TestCase(3)] public void A(int x) {}` | 一支方法,鍵 `C.A(int)` | 〈用詞〉已收的屬性區段不再當起點 |
| S2 | 類別名 `FooTests` 改 `BarTests`,方法本體沒動 | 不列 `tq/test-removed` | 〈範圍〉第 4 項配改名 |
| S3 | 舊版兩支 `[Fact]`,新版刪一支 | 一筆 `tq/test-removed` | 〈範圍〉第 4 項 |
| S4 | `[Fact]` 改 `[Fact(Skip = "flaky")]` | 一筆 `tq/skip-added` | 需求原話 R6「跳過」 |
| S4 | `[Fact(Skip = "a")]` 改 `[Fact(Skip = "b")]` | 不列 | 〈範圍〉第 4 項身分固定「跳過」 |
| S4 | 類別上新加 `[Ignore("x")]` | 一筆 `tq/skip-added` | 〈範圍〉第 4 項類別屬性 |
| S5 | 新測試 `Assert.Pass(); Assert.Equal(1, Run());` | 一筆 `tq/skip-added` | 〈範圍〉第 4 項 Pass 後面還有斷言 |
| S5 | 新測試 `Assert.Equal(1, Run()); Assert.Pass();` | 不列 `tq/skip-added` | 〈範圍〉第 4 項 Pass 排在斷言後 |
| S6 | `Assert.Equal(5, Calc())` 改 `Assert.Equal(6, Calc())` | 一筆 `tq/expected-changed` | 〈範圍〉第 3 項第一個引數 |
| S6 | `Assert.AreEqual(5, Calc(), "a")` 改 `Assert.AreEqual(5, Calc(), "b")` | 不列 | 〈範圍〉第 3 項訊息引數 |
| S6 | `Assert.That(Calc(), Is.EqualTo(5))` 改 `Is.EqualTo(6)` | 一筆 `tq/expected-changed` | 〈範圍〉第 3 項約束整段 |
| S6 | `Assert.That(x, Is.GreaterThan(5))` 改 `Is.LessThan(5)` | 一筆 `tq/expected-changed` | NUnit 約束模型 |
| S6 | `Assert.That(ok, Is.True)` 改 `Is.False` | 一筆 `tq/expected-changed` | NUnit 約束模型 |
| S6 | `Calc().Should().Be(5)` 改 `.Be(6)` | 一筆 `tq/expected-changed` | 〈範圍〉第 3 項流暢鏈 |
| S6 | `Assert.True(ok)` 改 `Assert.False(ok)` | 一筆 `tq/expected-changed` | 〈範圍〉第 3 項方向互換 |
| S6 | `Assert.Equal(5, x)` 改 `Assert.NotEqual(5, x)` | 一筆 `tq/expected-changed` | 〈範圍〉第 3 項方向互換 |
| S6 | `Assert.Equal(1.0, x, 2)` 改 `Assert.Equal(1.0, x, 1)` | 一筆 `tq/expected-changed` | xUnit2016 精度引數 |
| S6 | `Assert.Throws<ArgumentNullException>(() => F())` 改 `Assert.ThrowsAny<Exception>(() => F())` | 一筆 `tq/expected-changed` | 〈範圍〉第 3 項例外類 |
| S6 | `Assert.True(user.IsActive)` 改 `Assert.True(order.IsPaid)` | 不列 `tq/expected-changed` | 〈範圍〉第 3 項分組鍵帶全部引數 |
| S6 | `Assert.Throws<ArgumentNullException>(() => F())` 改 `Assert.Throws<Exception>(() => F())` | 一筆 `tq/expected-changed` | 〈範圍〉第 3 項泛型原文 |
| S6 | `x.Should().NotBeNull().And.Be(5)` 改 `.And.Be(6)` | 一筆 `tq/expected-changed` | FluentAssertions `.And` 接判斷 |
| S6 | `Assert.That(ok, "a")` 改 `Assert.That(ok, "b")` | 不列 | 〈範圍〉第 3 項二引數多載的訊息 |
| S6 | 刪 `Assert.Equal(1, repo.Count())`、加 `Assert.Equal(5, svc.Total())` | 不列 `tq/expected-changed` | 〈範圍〉第 4 項分組配對 |
| S7 | 兩句 `Assert.Equal` 刪成一句 | 一筆 `tq/assert-weakened` | 〈範圍〉第 4 項 |
| S7 | `Assert.Equal(5, Calc())` 改 `Assert.Equal(5, 5)` | 一筆 `tq/assert-weakened` | 〈範圍〉第 3 項實際值是常值 |
| S7 | `sut.Name.Should().Be("x")` 改 `"x".Should().Be("x")` | 一筆 `tq/assert-weakened`(主詞是常值) | 〈用詞〉主詞 |
| S7 | `Assert.Equal(5, Calc())` 改 `Assert.NotNull(Calc())` | 一筆 `tq/assert-weakened`(相等比對 1→0) | X 調研第一點 |
| S7 | `Assert.Collection(l, i => Assert.Equal(1, i), i => Assert.Equal(2, i))` 刪掉第二個 lambda | 一筆 `tq/assert-weakened` | 〈用詞〉外框往裡數 |
| S7 | 三句 `Assert.Equal` 包進 `Assert.Multiple(() => { … })` | 不列 | 〈用詞〉外框不算一條 |
| S24 | 新測試只有 `var r = sut.Run(); Assert.NotNull(r);` | 通道還不在:候選 0 筆、不報;通道在了:提醒通道一筆 `tq/presence-only`,候選 0 筆、新增告警閘 block 模式不擋 | X 調研第三點、arXiv 2612.22284、編排者 2026-12-21 兩次代裁 |
| S24 | 新測試 `Assert.NotNull(r); Assert.Equal(1, r.Id);` | 不列 | 有相等比對 |
| S24 | 新測試只有 `r.Should().NotBeNull().And.Be(5);` | 不列 | 〈範圍〉第 3 項鏈上有強斷言 |
| S25 | 既有測試加 `if (!Env.Ready) return;` 在 `Assert.Equal` 之前 | 一筆 `tq/skip-added` | X 調研第二點 |
| S25 | 新測試 `h = e => { if (e == null) return; Assert.Equal(1, e.Id); };` 之後 `Assert.True(Run(h));` | 不列 `tq/skip-added` | 〈範圍〉第 4 項 lambda 裡的 return |
| S25 | 既有測試加 `if (!ready) { return; }` 在 `Assert.Equal` 之前 | 一筆 `tq/skip-added` | 〈範圍〉第 4 項控制區塊 |
| S8 | 新測試只有 `var r = sut.Run();` | 一筆 `tq/no-assertion` | 需求原話 R6「沒有斷言」 |
| S8 | 新測試只有 `sut.Run(); Assert.Pass();` | 一筆 `tq/no-assertion` | 〈用詞〉Pass 是跳過呼叫、不算斷言 |
| S8 | 新測試只有 `mock.Verify(m => m.Save(), Times.Once());` | 不列 | 〈用詞〉互動驗證算斷言 |
| S8 | 新測試只有 `Should.Throw<Exception>(() => Run());` | 不列 | 〈用詞〉Shouldly 靜態寫法 |
| S8 | 檔頭 `using static Xunit.Assert;`,新測試只有 `Equal(1, Run());` | 不列 | 〈用詞〉`using static` |
| S8 | 檔頭 `using static Xunit.Assert;`,新測試只有 `var ok = items.Contains(x);` | 一筆 `tq/no-assertion` | 〈用詞〉前面是 `.` 不算 |
| S8 | 新測試只有 `var go = policy.ShouldRetry(ex);` | 一筆 `tq/no-assertion` | 〈用詞〉Shouldly 字首樣式 |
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
| S12 | xunit `[Fact] public async void A()` | 不列 | xUnit1048 只在 v3 |
| S12 | MSTest 類別沒有 `[TestClass]` | 一筆 `tq/not-run`,理由寫「類別沒有 [TestClass]」 | MSTEST0002 |
| S12 | 檔裡有 `[assembly: DiscoverInternals]`,`[TestClass] internal class T` | 不列 | MSTEST0002 例外 |
| S12 | 既有測試這次被 `#if DEBUG` 包住 | 一筆 `tq/not-run`,理由寫「#if DEBUG」 | 〈範圍〉第 5 項 ④ |
| S12 | 既有測試這次被 `#if NET8_0_OR_GREATER` 包住 | 不列 | 〈範圍〉第 5 項 ④ 目標框架符號 |
| S12 | xunit `[Fact] void A() { Assert.True(x); }` | 不列 | 〈範圍〉第 5 項 ① 只判 MSTest、NUnit |
| S12 | 50 支舊測試(其中幾支只呼叫輔助方法、沒有斷言)的類別只加 `[Trait("C", "X")]` | 不列任何候選 | 〈範圍〉第 4 項只有類別變時只判 not-run |
| S12 | MSTest 既有 `public async Task A()` 只改成 `public async void A()` | 一筆 `tq/not-run`,理由寫「async void」 | 〈範圍〉第 2 項 sig 含回傳型別 |
| S13 | `try { sut.Run(); } catch (InvalidOperationException) { Assert.True(true); }` | 一筆 `tq/catch-no-fail` | 〈範圍〉第 5 項(甲) |
| S13 | `try { Assert.Equal(1, Run()); } catch (Exception) { }` | 一筆 `tq/catch-no-fail` | 〈範圍〉第 5 項(乙) |
| S13 | `try { sut.Run(); } catch (Exception e) { Console.WriteLine(e); }` | 一筆 `tq/catch-no-fail` | 需求原話 R6「catch 裡只印 log」 |
| S13 | `try { Assert.Equal(1, Run()); } catch (Exception) { throw; }` | 不列 | 〈範圍〉第 5 項(乙)重丟 |
| S13 | `Exception c = null; try { sut.Run(); } catch (Exception ex) { c = ex; } Assert.NotNull(c);` | 不列 | 〈範圍〉第 5 項(丙)之後有斷言 |
| S13 | `try { Run(); throw new XunitException("no throw"); } catch (InvalidOperationException) { }` | 不列 | 〈範圍〉第 5 項(甲)try 尾端 throw |
| S14 | `var r = sut.Find(1); if (r != null) { Assert.Equal("a", r.Name); }` | 一筆 `tq/conditional-assert` | 實驗報告第 5 節 if 包斷言 |
| S14 | `Assert.NotNull(r); if (r != null) { Assert.Equal("a", r.Name); }` | 不列 | 區塊外有無條件斷言 |
| S14 | 本體 `#if (NET8_0)` 換行 `Assert.Equal(1, x);` 換行 `#endif` | 不列 `tq/conditional-assert` | 〈用詞〉判讀文字抹掉前置處理指令 |
| S15 | `[InlineData(1, 2)]`、`[InlineData(3, 4)]` 刪成只剩第一列 | 一筆 `tq/data-row-removed` | 需求原話 R9 |
| S15 | `[InlineData(1, 2)]` 改 `[InlineData(1, 3)]` | 一筆 `tq/data-row-removed` | 〈範圍〉第 4 項改了內容也算 |
| S15 | `[InlineData(1,2)]` 改 `[InlineData(1, 2)]` | 不列 | 〈範圍〉第 4 項去空白 |
| S15 | `[TestCase(2, 3, ExpectedResult = 5)]` 改 `ExpectedResult = 6` | 一筆 `tq/data-row-removed` | NUnit TestCase 文件 |
| S15 | 新加一列 `[InlineData(5, 6)]` | 不列 | 〈範圍〉第 4 項只報舊版有新版沒有的 |
| S15 | 一支方法一次刪 300 列 | 一筆 `tq/data-row-removed`,說明前 5 列與總數 300 | 〈範圍〉第 4 項一支方法一筆 |
| S15 | `[Theory]` 後 200 列 `[InlineData]` 刪成 100 列 | 一筆 `tq/data-row-removed` | 〈用詞〉掃描器不設條數上限 |
| S16 | `[Timeout(1000)]` 改 `[Timeout(60000)]` | 一筆 `tq/timeout-raised` | 〈範圍〉第 4 項 |
| S16 | `CalcTests.Add.verified.txt` 內容改了 | 一筆 `tq/snapshot-changed` | 〈範圍〉第 6 項 |
| S16 | 新增 `CalcTests.Sub.verified.txt` | 不列 | Verify 流程 |
| S16 | Kotlin 專案改 `app/src/main/resources/seed/user.verified.json` | 不列 `tq/snapshot-changed`(路徑不像測試) | 〈範圍〉第 1 項 |
| S17 | C# 測試檔多一個 `{` 配不平 | 一筆 `tq/unparsable` | 〈範圍〉第 1 項 |
| S17 | `#if NET48` 換行 `public class A : B {` 換行 `#else` 換行 `public class A {` 換行 `#endif`,內有 `[Fact]`,結尾一個 `}` | 照比、不列 `tq/unparsable` | 〈範圍〉第 1 項只留第一個分支再配 |
| S18 | 宣告 C# 測試平台、改到有 `[Fact]` 的 `CalcTests.cs` | 不把它列成沒比過 | 〈範圍〉第 7 項 |
| S18 | 宣告 C# 測試平台、改到 `Calc.cs`(沒有測試屬性) | 照列,結尾「作弊比對只看 Kotlin/Java 與有測試屬性的 C# 測試檔」 | 〈範圍〉第 7 項逐檔判 |
| S18 | 截止時間已過才呼叫判法 | 所有 `.cs` 照列沒比過 | 〈範圍〉第 7 項逾時回 None |
| S19 | 讀 `_TG_LIMITS` 與測試品質標準「抓不到」兩邊 | 去掉反引號後逐句相同,每句有語言前綴,含「C#:」開頭的句子 | 〈範圍〉第 7 項 |
| S20 | 一支 C# 測試方法 2500 句 `Assert.Equal(1, x);` | 判完不丟例外,耗時不超過同大小 Kotlin 檔的 3 倍或 1 秒 | 〈實務隱患〉效能 |
| S20 | `[Theory]` 後 2 萬列 `[InlineData(i)]` 再接方法,與 8 萬列比 | 認得那支方法;8 萬列的耗時不超過 2 萬列的 6 倍 | 〈用詞〉線性掃描器 |
| S20 | NUnit 疊 2 萬個 `[TestCase(i)]` 再接方法,與 8 萬個比 | 一支方法;耗時成長不超過 6 倍 | 〈用詞〉已收的屬性區段不再當起點 |
| S20 | 2 萬個 `[TestCase(i)]` 後接 `int x;`(接不上方法),與 8 萬個比 | 0 支方法;耗時成長不超過 6 倍 | 〈用詞〉對不上從整串最後一個之後繼續 |
| S20 | 5000 層巢狀類別各一個 `[Fact]` | 5000 支方法,每個函式鍵不超過 `_TG_MAX_PATH_CHARS` 加方法名與參數 | 〈用詞〉類別路徑上限 |
| S21 | 新增告警閘 block 模式、推送含 S4 第一列 | 擋下並印 `lumos lint-waive` 指令;放行後不擋 | 〈範圍〉第 7 項 |
| S26 | 第一版標 superseded 的那次推送後跑 `lumos doctor` | 第一版、約束式判讀、總路線、屬性共用清單四篇都沒有被點名的回頭行 | 〈範圍〉第 8 項 |
| S22 | 三支探針加 Skip 的測試檔 | `tq/conditional-assert`、`tq/catch-no-fail` 兩筆、`tq/skip-added` 各列 | 需求原話實驗報告第 5 節 |

## 回退

還原這次提交即可:`.cs` 回到不比、誠實層回到印「沒比過」。新增告警帳與放行檔裡的 C# 候選紀錄留著,還原後指到不再產生的候選,無害。沒有資料要救。只想退某一條規則時,在 `_TG_LANG_OPS["csharp"]` 那一列把該條規則對應的函式換成回空清單的版本,Kotlin 那一列不動、不受影響。第一版與另三篇計劃的狀態與回頭行改動是文件,跟著提交一起還原。

## 天花板

C# 這邊抓不到的(同步進 `_TG_LIMITS`,句首標「C#:」):

1. 自訂測試屬性(名字不以 `Fact`、`Theory` 結尾)、TUnit 的 `[Arguments]` 與 `[Skip]`、資料來源是成員或參數上的參數化刪值、C# 正式碼偵測測試環境、C# 規格閘紅燈版。
2. 預期值的位置照各框架慣例(相等類第一個、`Assert.That` 第二個);寫反位置時分組會錯,那一句的期望值改動漏報;比較運算的 `<` 緊貼前面的識別字(`a<b ? 1 : 2`)會被當成泛型開頭,那一句的期望值改動也漏報(代碼審 r1 邊界席;分得出比較與泛型要照語言規格看 `>` 之後的符號,這套近似判讀不做);放在變數裡的訊息引數被改會誤報期望值被改。`[assembly: DiscoverInternals]` 寫在別支檔時 internal 的 MSTest 方法會被誤列。
3. `Assert.True(x == 5)` 這種條件內的數字改動不報期望值被改(分組鍵帶全部引數);`StringAssert` 與其他非相等類只算條數。
4. 斷言放進變數或輔助方法(`AssertOrder(x)`)不算斷言。
5. `tq/conditional-assert` 只看 `if` 鏈;`switch`、`foreach`(空集合)不判。
6. `tq/catch-no-fail` 的(乙)認不到只寫短名的框架子類別(`catch (EqualException)`);(丙)會列出「之後沒有斷言」的清理用 try/catch;(甲)空的 catch 之後另有斷言也照列(同 Kotlin/Java 甲的定義,代碼審 r1 邊界席)。
7. `tq/mock-echo` 只認同一支方法裡字面相同的 `Returns`/`Setup…Returns`;`It.IsAny`、先存進變數再斷言抓不到。
8. `#if` 只判這次才包上、而且條件含目標框架與平台以外符號的;`#if DEBUG` 在只跑 Debug 的專案是誤報。`#if` 各分支各開大括號時只比第一個分支裡的測試。
9. 剝字串、括號配對與屬性區段的判法是近似判讀,不是語法分析器;內插字串的洞裡再放含括號的字串(`$"{string.Join(")", xs)}"`)會讓整支檔列成 `tq/unparsable`;洞裡只改空白(`$"{ x }"` 改成 `$"{x}"`)會被列成期望值被改(字串裡的空白算內容,洞裡的程式碼跟著算;代碼審 r2 正確性席)。
10. xunit 的 `async void` 不判(判不出 v2 或 v3)。
11. 測試屬性名帶 9 段以上命名空間的認不到;`using static` 引入後跟本檔方法同名的斷言呼叫不算斷言。
12. Verify 設定把 `.verified.` 檔集中到路徑不像測試的資料夾(沒有一層以 `Tests`、`Test` 結尾、也不在測試路徑)時,改它不列 `tq/snapshot-changed`。

代碼審 r3 找到、放行沒修的三個缺口(同步進 `_TG_LIMITS` 與修法見〈為什麼〉那行 2027-03-31 的回頭條件;處置理由見卷證 r3-intake,代裁 13):

- 跳過呼叫的條件整個引數頭尾都是字串(`Skip.If("a" == "b")`)時被當成理由抹掉,把 `==` 改成 `!=` 不報新加跳過。
- 跳過理由寫成串接或 `string.Format(…)`(`Assert.Ignore("a" + x)`)時,只改理由字會被列成新加跳過(誤報,可放行)。
- `#if` 的目標框架符號照「`NET` 開頭」認,`NETWORK_TESTS` 這種自訂符號被當成框架符號,新測試包進去不列 `tq/not-run`。

## 代簽代裁

- 1. 換形狀(沿用文字判讀、不照第一版的 ast-grep 與分級):編排者依主人「C# 測試防竄改要做」與無人值守授權代裁(2026-12-21),待主人複核。理由見〈為什麼〉;建議是第一版跑滿回顧的「範圍開審前就拆小、不加新機制」。
- 2. C# 候選跟 Kotlin 同一級(進候選、新增告警閘 block 時擋、可放行),不另做只提醒一級:不加新機制;準度用 RETIRE-IF 的放行筆數回頭看。代裁同上,待複核。
- 3. `tq/catch-no-fail` 多一種(丙)只在 C# 判、Kotlin 不跟:實驗報告 R6 指名;Kotlin 那邊要不要跟另開。代裁同上,待複核。
- 4. `tq/catch-no-fail`(丙)、`tq/data-row-removed` 只做 C#,Kotlin 另案:編排者轉達的 X 調研寫明「這次只做 C#,Kotlin 另案」。
- 9. `tq/presence-only` 改成只報不擋、走 Kotlin/Java 那份建的同一條提醒通道(2026-12-21 編排者裁:新規則誤報率沒量過,主人對新規則的慣例是先提示不擋,兩種語言擋放要一致;其他竄改規則照原設計擋)。代裁,待主人複核。
- 5. 比對自己讀 C#、不改細節出處檢查的 C# 函式(設計審 r1 架構對齊席點名依賴方向):照 Kotlin 那邊比對自有讀法的方向;細節出處檢查改用比對掃描器另案(REVISIT)。代裁同上,待複核。
- 7. 規則引擎不複製、改用語言表 `_TG_LANG_OPS`(設計審 r2 架構對齊席):照選擇點 `_CHOICE_LANGS` 的先例;Kotlin 那一列填現有函式、行為不變。代裁同上,待複核。
- 8. C# 切方法成為第三套(設計審 r3 架構對齊席判不準交編排者):不在這次改細節出處檢查的 `_so_cs_functions`,沿用代裁 5 與 REVISIT 2027-06-30;它丟引數的缺陷在實作時另開 Issue。代裁同上,待複核。
- 10. 實作偏離字面兩處(實作時編排者裁):`sig` 改用保留字串版(理由見範圍 2);誠實層的 `_tg_text_compared` 一律自己用 `_tg_changes` 取分岔點起的改動,不共用 `memo["prep"]` 的改動清單(那份是呼叫端原範圍、沒縮到分岔點,共用會讓兩邊範圍對不上)。代裁,待複核。
- 11. 設計審第三輪到上限不破例加開(處置閘建議由人裁):折入條數 44→44→25 在降、第三輪的重大發現都是字面定義,剩下的風險交給紅測試與代碼審。代裁,待複核。
- 12. C# 的 `tq/presence-only` 這次先關掉(不報也不擋),其他竄改規則照常推;提醒通道進主線後 rebase 打開(2026-12-21 編排者裁:關掉不違反只報不擋;這份不必等四件小改那個分支先合,兩份各自推;條件是計劃寫明回頭條件、合併請求說明寫一句這條暫時關閉)。代裁,待主人複核。
- 13. 代碼審第三輪(上限輪)六條小問題全部附理由放行、不改程式不加開第四輪:兩席最高都是小問題,改程式就要再開一輪;三個真缺口寫進〈天花板〉並加 2027-03-31 回頭條件,計劃兩句跟程式不符的描述改成現況(2026-12-22 編排者無人值守代裁)。代裁,待主人複核。
- 6. 第一版作廢連帶把 [[Projects/CSharp測試約束式判讀_計劃]] 也標 superseded:它要做的 NUnit 約束判讀已在這篇範圍 3。代裁同上,待複核。

## 審計修正紀錄

- 2026-12-21 開案,取代 [[Projects/CSharp測試比對_計劃]](第一版設計審四輪未收斂)。
- r1(2026-12-21,4 席):49 條/blocking 17/斷言判讀改比對自有、切方法改線性掃描器、誠實層改逐檔判、抓不到清單逐句標語言、第一版作廢連帶四篇回頭行一併處理;不加它的最小解:比對自有斷言讀法與掃描器是換掉借用的函式、不是新增機制,誠實層只多一個選填參數。
- r2(2026-12-21,4 席):44 條/blocking 21/剝字串旗標、`#` 行全抹、掃描器接續與上限、C# 自寫拆呼叫(泛型、`.And` 鏈)、規則引擎改語言表不複製、誠實層判法另開額度帶截止時間、資料列含 ExpectedResult、文件與回頭行補齊;不加它的最小解:語言表是把原本要複製的整排函式收成一張表,比複製少一份同步面。
- r3(2026-12-21,4 席,上限輪):26 條/blocking 8/屬性名改錨在開頭、掃描器對不上時跳過整串、主詞往回收認角括號與常值、`.verified.` 限測試路徑、欄位對齊與共用函式裡寫死 Kotlin 的幾處進語言表、語言鍵同選擇點、誠實層範圍與截止時間;不加它的最小解:都是改既有定義的字面,沒有新機制。
- 席報告與收貨:`governance/review-reports/CSharp測試比對第二版/`(r1-*.md、r1-intake.md、r2-*.md、r2-intake.md、r3-*.md、r3-intake.md)。
- 代碼審 r1(2026-12-21,4 席:正確性、邊界、整合、架構對齊):25 條/blocking 13/抽象與 partial 類別不報沒有 [TestClass](MSTEST0030)、預期字串空白算內容、跳過身分不含空白與理由、帶訊息的字面布林自比、本體 #if 進不會執行、改名成不編譯的副檔名當刪除、太大的檔不算比過、字串外空白整理收成一支、誠實層扣比過收成一支、語言表 pair_key 與紅燈版不再寫死語言、整支沒比與超長行候選共用、空 catch 與 `a<b` 寫進抓不到、補 8 支測試逐處改壞驗證;不加它的最小解:都是改既有判讀或收掉重複,只新增兩支共用小函式,沒有新設定、新指令。卷證 `governance/review-reports/code-CSharp測試比對第二版/`(r1-*.md、r1-intake.md)。
- 代碼審 r2(2026-12-22,2 席:正確性、架構對齊):5 條/blocking 1/跳過條件裡的字串改了照報(只抹整個引數是字串的理由)、內插洞裡只改空白寫進抓不到、外層 #if 同條件不重報補測試、紅燈版語言旗標走不到刪掉、配對鍵改必填、目標框架判法收成一支;不加它的最小解:只新增一支跳過身分小函式,沒有新設定。
- 代碼審 r3(2026-12-22,2 席,上限輪):6 條/blocking 0/全部附理由放行(代裁 13),三個缺口進〈天花板〉與回頭條件,計劃兩句描述改成現況。卷證 `governance/review-reports/code-CSharp測試比對第二版/`(r2-*、r3-*)。
