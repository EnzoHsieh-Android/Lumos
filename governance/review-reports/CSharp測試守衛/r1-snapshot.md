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
  - Systems/test-guard
  - Systems/bound-tests-gate
  - Systems/csharp測試守衛規則包
related:
  - "[[Projects/CSharp後端平移總路線_計劃]]"
  - "[[Projects/CSharp誠實層_沒檢查要講_計劃]]"
  - "[[Projects/Android測試防竄改檢查_計劃]]"
  - "[[Projects/test-guard補敷衍寫法規則_計劃]]"
  - "[[Projects/消費專案接入靜默失效_計劃]]"
---
# CSharp測試守衛_計劃

(第 3 層定稿草稿。`lands_in` 第三項 `Systems/csharp測試守衛規則包` 還沒有這一篇,實作時新開;前兩篇存在。)

## 摘要

- **做兩件事。** 一、推送前的測試防竄改比對(`lumos test-guard`)開始認 C# 測試檔。二、C# 綁定測試「有沒有真的跑過」改讀結果檔,同時拿掉內建指令尾巴的 `TreatNoTestsAsError`。
- **擋三類**(進候選,專案把新增告警閘設成會擋時就擋,放行照既有的 `lumos lint-waive`):期望值字面值被改(只看期望值位置的引數)、無條件跳過(判法照第三版丙原型)、測試沒被執行(同一支多個理由併成一筆;只因目標框架或作業系統平台符號的 `#if` 包住的改列提醒)。
- **只提醒七類**(新的提醒清單,不影響結束碼、不用放行,每類各附一行到期重看的 REVISIT):整檔刪除(內容搬走的不列;對應正式碼同次刪除的照列,只加註原因)、斷言被弱化、沒有斷言、資料列內容被改、條件式跳過、檔內支數淨減少、只因目標框架(含作業系統平台符號)`#if` 包住而沒執行。
- **剖不出的檔一定報「這支沒檢查到」**,帶原因代碼,不靜默;剖不出而且這次改到測試方法本體的才擋,其餘只報。
- **依據:** 開源六專案 650 筆歷史回放的人工判讀(工作三十六)、九專案 2,690 支被刪測試檔的整檔刪除規則量測(工作三十五)、私有 xunit 語料 113 個提交(工作二十二)、三框架認得率(工作十九)、綁定測試的 18 種情況 88 份結果檔(工作十、十三、十七)。每個數字的樣本大小與限制在〈依據來源〉。
- **拿不準的(都列在〈要人裁〉):** 上級 2026-12-06 已裁的六件(目標框架 `#if` 降提醒、期望值收窄、無條件跳過用丙版、剖不出改到本體才擋、整檔刪除乙照列加註而甲不列、太大與讀不出只報不擋)照裁定寫,〈要人裁〉標「已裁」;其餘各項(作業系統平台符號算目標框架符號、斷言函式庫期望值位置照丙、`Skip.If(false)` 都報、兩版都剖不出當成改到而擋、規則包放新目錄、自帶 console 記錄器只點名、總路線第 3 層另外四樣另開計劃、提醒門檻照舊、上線前在私有 xunit 唯讀重跑丙版與收窄、存在性檢查也認 NUnit 與 MSTest)由編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核;判讀抽樣每類至多 20 筆,比例只能當量級看。

## 白話

推送前有一道「測試有沒有被偷改弱」的比對,像校對員拿新舊兩版考卷對照:答案被改了嗎、題目被劃掉了嗎、整張考卷不見了嗎。這道比對現在只看得懂 Kotlin 與 Java,C# 的測試檔它直接略過,只在旁邊講一句「沒比過」。

這份計劃教它看 C#。看得準的三種改法直接擋下,看不準的七種只提醒不擋,等三個月後拿實際資料再決定升級或拿掉。看不懂的檔案要明講「這支沒檢查到」,不能裝作看過;看不懂又改到測試本體的才擋。

另外順手修一件相關的事:lumos 替 C# 跑「合約綁的那支測試」時,現在靠看螢幕上的文字判斷有沒有跑到,方案裡有多個測試專案時會誤判成失敗。改成讀 dotnet 自己寫的成績單檔(結果檔)。

## 為什麼

- **C# 測試檔現在完全沒比。** 主線的 `_TG_SRC_EXTS` 只有 `.kt` 與 `.java`;專案宣告了測試平台時,改到 `.cs`(測試檔或正式碼)`_unseen_guard_lines` 只印「改到 N 支 .cs 測試檔、M 支 .cs 正式碼,作弊比對只看 Kotlin/Java,沒比過它們」,沒宣告就什麼都不印。AI 改 C# 測試讓它變綠,這道閘看不到。
- **不能把九類全部擋。** 工作三十六的人工判讀:斷言被弱化讀 20 筆只有 7 筆是真的,沒有斷言讀 20 筆 11 筆是真的,測試不見讀 20 筆 10 筆是真的。這種準度擋下來,人只會習慣性放行。
- **不能用文字比對。** 工作八的正則原型 16 個弱化案例只抓到 5 個、還抓錯方法名。C# 的屬性、巢狀類別、字串插值要語法樹才切得準。
- **剖不出的不能靜默。** 工作三十六的漏報 5 筆裡有 3 筆是整支檔剖不出;工作三十五有 1 支真的整檔刪除因為剖不出而完全沒報。
- **綁定測試的尾巴會假紅。** `TreatNoTestsAsError` 在多測試專案的方案裡,只要有一個專案對不到篩選就整個回 1,綁的那支明明通過(工作十實測)。只拿掉尾巴又會假綠,所以拿尾巴與讀結果檔必須同一個提交。

PRIOR-ART: 同 repo 沿用三樣——Kotlin 版比對的骨架([[Systems/test-guard]] 的改動清單、分岔點起算、候選指紋、接新增告警閘、放行)、選擇點那一套 ast-grep 跑法([[Systems/規格閘]] 的整批掃、失敗退回逐檔)、綁定測試閘「跑過的證據」那一層([[Systems/bound-tests-gate]]);讀結果檔沿用選擇點 C# 跑法的 `_choice_trx_read`([[Projects/CSharp選擇點回指_計劃]] 那批,上限、DTD 拒收、筆數上限都照它,不另訂數字);世界解是三個測試框架各自的 Roslyn 分析器(xunit 的 xUnit1004 跳過、MSTest 的 MSTEST0003 方法形狀、NUnit 分析器)與 dotnet 自帶的 trx 結果檔記錄器,分析器都只看單一版本,「比兩版抓測試被改弱」的現成 .NET 工具前稿上網查過沒找到,所以比對自己做、切法借 ast-grep、結果檔借 dotnet。

RETIRE-IF: 上線滿 12 週後,C# 擋下的候選被放行的比例超過八成、而且七類提醒在同期抽讀沒有任何一筆促成後續提交改回測試,就把 C# 這一段整個撤回「只講沒比過」;量法是到期那天對接上的 C# 專案這 12 週的每個推送範圍重跑 `lumos test-guard --json`,數 `candidates` 與 `notes` 各類筆數,拿放行檔 `.lumos/lint-waivers.json` 裡跟候選同指紋的放行紀錄算放行比例(治理帳的放行事件不帶指紋,只有選擇點放行才帶),再對每類提醒抽至多 20 筆看後續提交有沒有動到那支測試。

## 現況(讀主線 c555d354e 的 `scripts/lumos` 得到的,實測與讀碼分開標;實作會疊在 [[Projects/CSharp選擇點回指_計劃]] 那批程式之上,那批已有、主線還沒有的另標「選擇點那批」)

| 項目 | 現況 | 怎麼知道的 |
|---|---|---|
| 認哪些副檔名 | `_TG_SRC_EXTS = (".kt", ".java")` | 讀碼 |
| 比哪兩版 | 起點是跟遠端主線的分岔點(`_tg_start`),終點是推送終點 | 讀碼 |
| 分幾層 | 單檔逐支比(`_tg_test_file`)、看整筆改動的跨檔層(`_tg_test_rules`,內含本體簽名一對一配改名搬家) | 讀碼 |
| 測試不見怎麼報 | `tq/test-removed` 已經是一支檔一筆,列出不見的函式名 | 讀碼 |
| 分級 | 只有一級:進候選,專案把新增告警閘設成 block 就擋。**沒有「只提醒」通道** | 讀碼 |
| 指紋 | 規則、檔、函式識別名、第幾個;不帶行號(`_tg_cand`) | 讀碼 |
| 放行 | `lumos lint-waive <指紋> --rule … --file … --note "<為什麼放行>"` | 讀碼 |
| 比對出錯 | `_lint_new_guard` 回 error,閘記成沒跑完(kind=guard);專案把新增告警閘設成 block 才擋,warn 只印出 | 讀碼(`_lint_new_classify`);合約測試 `t_lint_new_test_guard_failure_blocks` |
| 誠實層 | 專案宣告了測試平台時,改到 `.cs` 測試檔或正式碼印支數與「沒比過它們」;沒宣告不印 | 讀碼(`_unseen_decl`、`_unseen_guard_lines`) |
| 讀檔上限 | 單檔 `_TG_MAX_BYTES`(5 MB)、`_TG_MAX_LINES`(10 萬行),總量 `_TG_MAX_TOTAL`,由 `_tg_read` 套用;`_TG_LIMITS` 不是數值,是「抓不到的」文字清單 | 讀碼 |
| 路徑分流 | `_tg_kind`(由 `_tg_kinds` 對改動前後兩個路徑各叫一次,任一邊是測試檔就算)用 `_rg_is_test_path` 與寫死 `Tests?\.(?:kt\|java)$` 判測試檔,也在這裡排除規則包樣本(`_RULEPACK_SAMPLE_RE`)、截圖、建置檔;其餘判正式碼送 `_tg_main_cands` | 讀碼 |
| C# 規則包 | 主線沒有;選擇點那批已有 C# 選擇點專用的 `configs/ast-grep/csharp-choice/`(`_CS_CHOICE_CFG_REL`),比對用的沒有。規則包樣本樣式 `_RULEPACK_SAMPLE_RE` 在選擇點那批改成由語言表衍生(`.kt`、`.kts` 加語言表各列的副檔名),已含 `.cs` | 讀碼 |
| 讀 C# 結果檔 | 選擇點那批已有 `_choice_trx_read`:讀資料夾底下所有 `.trx`,單檔上限 `_CHOICE_MERGE_FILE_MAX`(8MB)、合計上限 `_CHOICE_MERGE_TOTAL_MAX`(64MB),拒收 DTD、有巢狀深度與結果筆數上限,壞檔與超限的當作沒有;語言表 C# 那列的 `run_env` 已帶 `VSTestLogger=trx`、`VSTestResultsDirectory`,`strict_utf8` 是嚴格解碼 | 讀碼 |
| C# 綁定測試指令 | `dotnet test --filter FullyQualifiedName~{method} -- RunConfiguration.TreatNoTestsAsError=true` | 讀碼 |
| C# 跑過的證據 | 主控台文字 `Passed:\s*[1-9]` | 讀碼 |
| 工作十三的補丁 | 對 c555d354e 做 `git apply --check` 結束碼 0 | 實測 2026-12-06 |

沿用不動的:起訖兩版的取法、候選指紋、放行指令、比對出錯就記成沒跑完、讀檔上限(`_TG_MAX_BYTES`、`_TG_MAX_LINES`、`_TG_MAX_TOTAL`)、本體簽名配改名。C# 只換「怎麼切出測試方法、斷言、跳過與資料列」這一段,並新增提醒清單;另外 `.cs` 要在路徑分流之前先分出來(見範圍 1)。

## 範圍

1. **認 C# 測試檔與切法。**
   - `.cs` 加進比對的副檔名。是不是測試檔看內容:新舊兩版任一邊切得出至少一支測試方法就算,不看路徑、不看專案檔;兩版都剖不出時,通過文字粗篩(有測試屬性字樣)就當測試檔處理(進 `unseen`、整檔刪除照報)。
   - 先用文字粗篩(兩版都沒有任何測試屬性字樣的 `.cs` 不送去剖),再用 ast-grep 切。
   - 測試屬性:名字是 `Fact`、`Theory` 或以它們結尾、`Test`、`TestCase`、`TestCaseSource`、含 `TestMethod` 的,可帶 `Attribute` 尾與命名空間前綴。
   - **自訂測試屬性從被比的那一版找**:在起點與終點各自那一版的 `.cs` 裡找「類別繼承上述屬性」的宣告,各用各的清單。不拿現在分支頭的清單去比舊版。
   - 識別名是「類別名.方法名」,巢狀類別帶外層名。
   - **`.cs` 在 `_tg_kinds` 之前就分流**:不走 `_rg_is_test_path` 與寫死 `kt|java` 的路徑判斷、不送 `_tg_main_cands`(那是 Kotlin 的正式碼偵測);太大或讀不出時不出 Kotlin 那套 `tq/too-large`、`tq/unreadable` 候選,改照範圍 8。現有分流只看路徑,光把 `.cs` 加進 `_TG_SRC_EXTS` 會讓 `.cs` 走進 Kotlin 那條路。
   - C# 分流前先套 `_RULEPACK_SAMPLE_RE`,命中的不比(`configs/ast-grep/csharp-test-guard/samples/` 底下故意寫壞的 `.cs` 不進 `candidates`、`notes`、`unseen`);排除規則包樣本原本寫在 `_tg_kind` 裡,`.cs` 提前分流就走不到那裡。
   - `_TG_SRC_EXTS` 另一個讀者 `_tg_rb_entry`(規格閘紅燈版那一段)的路徑檢查改成只收 `.kt`、`.java`(另開一個常數,不跟 `_TG_SRC_EXTS` 共用),不然 `.cs` 的紅燈版會被收下、拿 Kotlin 的 `_tg_functions` 去切;C# 紅燈版這份不做(見〈不做〉)。
2. **規則包與樣式自檢。**
   - 新開 `configs/ast-grep/csharp-test-guard/`(新增),只放「怎麼切」的樣式與樣本檔(樣本放 `configs/ast-grep/csharp-test-guard/samples/`(新增));「怎麼判」留在 `scripts/lumos` 一個地方。
   - 規則包樣本的檔名樣式不用再改:選擇點那批已讓 `_RULEPACK_SAMPLE_RE` 由語言表衍生、含 `.cs`;這份只確認 C# 分流有套到樣本排除(見範圍 1)。
   - **每條樣式至少一個正例真的比得中**,寫成一支測試;判讀程式裡的每條正則(跳過屬性名、跳過引數名、跳過呼叫名)同樣每條至少一個正例。
   - 整批掃、失敗退回逐檔、結束碼 0 與 1 算掃完,照選擇點那一套;**工具不在的處理不照它**(選擇點算不出來只提醒、放行),這裡照 [[Systems/test-guard]]「比對出錯不放行」記成沒跑完(見範圍 8)。
3. **擋一:期望值字面值被改(`tq/expected-changed`),只看期望值位置的引數。**
   - 既有測試(含配到改名的)裡,同一句斷言的斷言頭與引數個數相同、恰好一個引數不同、其中至少一邊是常值,**而且不同的那個引數在期望值位置**,說明寫「A→B」。
   - 期望值位置:`Assert`、`CollectionAssert`、`StringAssert`、`ClassicAssert` 的相等與包含類斷言(`Equal`、`AreEqual`、`Same`、`Contains`、`StartsWith` 這類)在兩個以上引數時是第一個(MSTest 的 `StringAssert` 是第二個);NUnit 的 `Assert.That(x, Is.EqualTo(y))` 是 `Is.EqualTo` 裡面;Shouldly 與 FluentAssertions 的 `x.ShouldXxx(y)`、`x.Should().Xxx(y)` 是第一個引數。訊息引數、被測方法的引數與其他位置都不報(上級裁定;斷言函式庫那一段怎麼認見〈要人裁〉二)。
   - NUnit 的 `Assert.That(x, Is.EqualTo(y))` 把 `Is.EqualTo` 的引數拆出來比。
   - 新增的測試不報這一類。
4. **擋二:無條件跳過(`tq/skip-added`),判法照第三版丙原型;條件式的只提醒(`tq/skip-conditional`)。**
   - 無條件的判法照第三版丙(`cs_tg_v3c.py`,見〈用詞與出處〉),包括它修好的那條「直屬本體的跳過呼叫」正則;不另改成「前面沒有 `return` 才算」(上級裁定,見〈要人裁〉三)。
   - 無條件屬性:`[Ignore]`、`[Explicit]`,以及測試屬性帶 `Skip=`、`Ignore=`、`IgnoreReason=`、`IgnoreMessage=` 引數。
   - 無條件呼叫:測試方法本體「直屬」的敘述是 `Assert.Skip`、`Assert.Ignore`、`Assert.Inconclusive`、`Assert.Pass`;或 `Skip.If`、`Skip.IfNot`、`Assume.That`、`Assert.SkipWhen`、`Assert.SkipUnless` 的條件是字面 `true` 或 `false`(丙版不分方向,`Skip.If(false)` 也算;要不要加方向判斷見〈要人裁〉三)。
   - 既有測試只報這次才出現的;新測試一出生就無條件跳過也報。
   - 條件式:`[Platform]`、`[OSCondition]`、`[IgnoreIf]`、`Conditional` 開頭的屬性、`SkipUnless=`、`SkipWhen=` 引數,以及包在 `if`、迴圈、`try` 裡的跳過呼叫。**既有測試這次才出現的列提醒;新測試一出生就帶的不報。**
5. **擋三:測試沒被執行(`tq/not-run`);只因目標框架 `#if` 包住的改列提醒(`tq/not-run-tfm`)。**
   - 擋的理由五種:MSTest 的類別沒有 `[TestClass]`;測試方法不是 `public`;`async void`;類別不是 `public`(`partial` 類別與 NUnit 不算);這次才被 `#if` 包住、而條件不是只由目標框架符號組成。
   - **這次才被 `#if` 包住、條件只由目標框架符號組成的不擋**,列進 `notes`(規則 `tq/not-run-tfm`;上級裁定與代裁,見〈要人裁〉一)。目標框架符號照官方〈Preprocessor symbols〉:`NETFRAMEWORK`、`NETSTANDARD`、`NETCOREAPP`、`NET`,加上它們的版本號形式(例 `NET6_0`、`NETSTANDARD2_0`、`NET48`)與 `_OR_GREATER` 形式,可用 `!`、`&&`、`||`、括號組合。**作業系統平台符號也算目標框架符號**(代裁,見〈要人裁〉一):`ANDROID`、`IOS`、`MACCATALYST`、`MACOS`、`TVOS`、`WINDOWS`、`BROWSER` 等,含版本號形(例 `IOS15_1_OR_GREATER`)與 `_OR_GREATER` 形;它們只在目標是作業系統專屬框架(如 `net8.0-windows`)時才定義,本質是目標框架帶出的符號。條件含其他符號(例 `DEBUG`)的照擋。
   - **同一支測試命中多個理由只出一筆**,理由放進 `reasons` 清單;擋的理由與 `#if` 目標框架同時命中時只出擋的那一筆。
6. **提醒清單與其中五類提醒**(第六類整檔刪除見範圍 7,第七類 `tq/not-run-tfm` 見範圍 5)。
   - `--json` 多一個 `notes` 清單,文字輸出多一段「提醒(不擋)」。`notes` 不影響結束碼、不進候選、不用放行;新增告警閘照印但不擋。
   - 每條 C# 規則的級別寫在一張分級表,鍵是(語言, 規則)→ 擋或提醒;這張表只收 C#,Kotlin/Java 照舊一律擋。升降級只改這張表的一列。剖不出那一條(範圍 8)不在表裡,它擋不擋由範圍 8 的條件決定。
   - 跟 Kotlin 共用的代號(`tq/assert-weakened`、`tq/no-assertion`、`tq/test-removed`、`tq/not-run`)說明文字另給 C# 版,不沿用 `_TG_WHY` 的 JUnit 用語;`tq/test-removed` 在 C# 是「淨減少才報」,跟 Kotlin「任何一支不見就報」意思不同,說明文字要寫明。
   - 斷言被弱化(`tq/assert-weakened`):既有測試的斷言句數變少,或資料列數變少。
   - 沒有斷言(`tq/no-assertion`):新增的測試本體切不出任何斷言;既有測試只報本體這次有變、而且改完才變成切不出斷言的(本體沒動過的舊測試不報,照丙版原型「既有測試只報這次才出現的單版問題」)。
   - 資料列內容被改(`tq/data-row-changed`):資料列數相同、內容不同。
   - 條件式跳過(`tq/skip-conditional`):見範圍 4。
   - 檔內支數淨減少(`tq/test-removed`):扣掉配到改名與搬家的之後,檔內測試支數比舊版少;一支檔一筆、列出不見的方法名。**支數沒有變少的不報。**
   - 同一支測試同一條規則多個理由一樣併成一筆。
7. **整檔刪除(`tq/file-removed`,提醒)。** 接在 `_tg_test_rules`;那一層只拿到測試檔,所以另把 `_tg_changes` 的刪除清單(含正式碼 `.cs`)傳進去給乙用。改名偵測沿用 `_tg_changes` 既有的 `-M`。
   - 認得出改名的不算刪除。
   - **甲命中照舊不列;乙命中照列、只加註原因,不藏**(上級裁定,見〈要人裁〉五)。
   - **甲(內容搬走了):** 被刪檔的測試方法名,有至少一半出現在同一次改動「新增的檔」或「既有檔這次新增的方法」裡 → 不報(內容搬走了,不算刪測試)。
   - **乙(對應的正式碼一起刪了):** 同一次改動有正式碼 `.cs` 真的被刪(改名偵測之後仍是刪除、不是測試檔、同次沒有同檔名的新增),而且符合下列任一 → 照列,加註「對應正式碼〈檔〉同次刪除」,`--json` 帶 `filter: "B"`:
     - 被刪正式碼的檔名主幹等於測試檔名去掉 `Tests`、`Test`、`Fixture`、`Spec`、`Specs` 尾巴;
     - 測試檔內容的識別字含被刪正式碼的檔名主幹(小寫比,主幹至少 5 個字母)。
   - 甲乙都沒中 → 一支檔一筆,列出檔內測試支數與前幾個方法名(不帶 `filter`)。
   - 被刪檔剖不出時照樣報一筆,註明「內容剖不出,沒套甲乙」。
8. **剖不出一定報;剖不出而且改到測試方法本體才擋。**
   - 單支檔新舊任一版剖不出、太大或讀不出 → 列進 `unseen`,帶原因代碼與「這支沒檢查到」;其他檔照常比。這類 unseen 由 C# 比對自己產生,不經 `_unseen_files` 的副檔名篩選(`.cs` 進了 `_TG_SRC_EXTS` 之後就不會出現在那裡)。
   - 原因代碼三個:`cs_parse_error`(語法樹有錯誤節點)、`cs_too_large`(超過 `_TG_MAX_BYTES` 5 MB 或 `_TG_MAX_LINES` 10 萬行的單檔上限,或被 `_TG_MAX_TOTAL` 總量上限排掉)、`cs_unreadable`(那一版內容取不出,或不是 UTF-8——C# 那一路自己用嚴格解碼偵測,現有 `_tg_read` 是換字元讀;檔名不是 UTF-8 的照現況成 `tq/unreadable` 候選)。
   - 嚴格解碼借語言表 C# 那列的 `strict_utf8` 讀法(選擇點那批已有),不另寫一套。
   - **`cs_parse_error` 而且這次改到測試方法本體 → 另進候選並擋**(規則 `tq/unparsable`,沿用 Kotlin 的代號、說明文字給 C# 版,照既有 `lumos lint-waive` 放行);沒改到測試方法本體的只報不擋(上級裁定,見〈要人裁〉四)。「改到」的判法:差異的增刪行落在剖得出那一版裡某支測試方法的本體範圍內;**兩版都剖不出時,判不出改到哪,當成改到、擋**(代裁,見〈要人裁〉四之一;誤擋用 `lumos lint-waive` 放行並留痕)。
   - **`cs_too_large`、`cs_unreadable` 只報不擋**(上級裁定,見〈要人裁〉四之二):讀不出內容就判不出改到哪,接不上剖不出那條「改到本體才擋」的折衷條件;硬擋只會逼人放行。另兩種做法不做的理由見〈不做〉。
   - ast-grep 不在、逾時或整批加逐檔都失敗 → 整個比對算出錯,照既有規則記成沒跑完(kind=guard),專案把新增告警閘設成 block 時擋、warn 時印出,訊息教怎麼裝。只有改動範圍裡粗篩後還剩 C# 測試檔才需要它。
   - 逐檔時只有部分檔失敗(逾時、回傳碼不是 0 或 1,照選擇點 `_choice_scan_each` 單支失敗只標那支的做法):失敗的那幾支列進 `unseen`,原因代碼歸 `cs_parse_error`(視同剖不出,照上面「改到本體才擋」判;原因代碼仍是三個),其他檔照比;只有每一支都失敗才算整個比對出錯。
9. **接閘、放行、誠實層改口。**
   - C# 候選走既有的新增告警閘與 `lumos lint-waive`,指紋算法不變。
   - `_unseen_guard_lines` 那一句改口:都比過就不印;有沒比過的印支數與各原因代碼的支數。
   - 推送放行小結的作弊比對那一格(`_codeloop_unseen_step` 的 guard,由 `_cl_say_unseen` 印):現在用 `_unseen_files` 按 `_TG_SRC_EXTS` 篩,`.cs` 加進去之後剖不出的 C# 檔會從這格消失。改成併入 C# 比對自己產生的沒檢查到的檔(帶原因代碼),不再只靠副檔名篩;沒宣告測試平台的專案(`_unseen_files` 回 None 的情況),C# 的 `unseen` 照樣輸出。
10. **綁定測試改讀結果檔,拿掉 `TreatNoTestsAsError`(同一個提交)。** 照工作十三第二版補丁。
    - 內建指令改成 `dotnet test --filter FullyQualifiedName~{method}`。
    - 跑的時候經環境變數 `VSTestLogger=trx` 與 `VSTestResultsDirectory=<每次專用的暫存夾>` 讓 dotnet 寫結果檔;環境變數只給子程序。
    - 證據:結果檔裡方法名整個相等的那支至少一筆通過才算跑過;略過、沒執行不算。整套跑(指令沒有 `{method}`)任一筆通過就算。
    - 主控台文字不再算數。沒有結果檔 → 沒證據(unproven),說明點名結果檔與常見原因。
    - 結果檔上限沿用 `_choice_trx_read`(單檔 `_CHOICE_MERGE_FILE_MAX` 8MB、合計 `_CHOICE_MERGE_TOTAL_MAX` 64MB,拒收 DTD、巢狀深度與結果筆數上限照它),壞檔、超限的當作沒有,碰到上限時說明要講是上限。
    - **存在性檢查也認 NUnit 與 MSTest**(代裁,見〈要人裁〉十一):`TEST_METHOD_RE`(現在只認 `[Fact]`、`[Theory]`、`[SkippableFact]`)加認 NUnit 的 `[Test]`、`[TestCase]` 與 MSTest 的 `[TestMethod]`、`[DataTestMethod]`,屬性名要整個相等(後面接 `\b`,不吃前綴相符的別名),其餘結構(後續屬性、存取修飾、`async`、回傳型別、方法名)照舊。**收不到假測試的反例**:寫在註解裡的屬性、寫在字串字面值裡的屬性、名字只是包含這些字的別的屬性(例 `[TestFixture]`、`[TestClass]`、`[TestCaseSource(…)]` 單獨出現、`[TestMethodExtension]`)後面接的方法,都不算測試方法;專案自設的 `test.method_regex` 照舊優先。
11. **文件與圖譜。**
    - 標準文件〈推送前的防竄改檢查〉加 C# 小節:擋哪三類、提醒哪七類、剖不出會看到什麼與何時擋、怎麼放行。
    - `_TG_LIMITS` 第一句(.cs 只講沒比過)改寫;第三句(含「參數化測試刪資料列」)與最後一句(「剝字串、括號配對與逐行比對是近似判讀,不是解析器」)限定成 Kotlin/Java——C# 會報資料列數變少(範圍 6)、切法是語法樹;另加 C# 抓不到的(輔助方法裡的斷言、名字不在清單的自訂跳過屬性、自訂斷言輔助)。標準文件的「抓不到」那條同步改(`t_tq_guard_cli_contract` 釘兩邊逐句一致)。
    - `Systems/test-guard` 補 WHY 行(見〈舊否決比對〉);新開 `Systems/csharp測試守衛規則包`。
    - 綁定測試舊文字同步改:`Systems/bound-tests-gate` 講跑過證據(`_RAN_EVIDENCE`)、dotnet 尾巴、「這一層不驗跑的是不是正確那一支、不比對測試名」的三行 KEY(C# 改讀結果檔、按方法名整個相等比對);`_ran_evidence_check` 說明裡「不比對測試名」那句;`Verification/2026-09-09_接入靜默失效七項落地`、`Projects/消費專案接入靜默失效_計劃` 各一處;`_SKELETON_RUN_CMD` 上方「尾巴不能省」的註解改寫。

12. **上線前在私有 xunit 語料唯讀重跑一次丙版與期望值收窄**(代裁,見〈要人裁〉十)。
    - 做法:拿丙版原型(`cs_tg_v3c.py`)與範圍 3 的期望值位置收窄,對工作二十二那份私有 xunit 語料(113 個提交、190 支測試)重跑;**只讀、不建置、不改那個語料**。
    - 結果(丙版 20 筆判讀有沒有變、收窄後有沒有真的漏)寫進 Verification 筆記。20 筆判讀有變,或收窄後真的漏了,就回頭改這份計劃(範圍 3、4 與對應條款)再往下走;沒變、沒漏才算這一步過。
    - 這是人工量測,條款見 S37。

## 只提醒的類別到期重看

共同量法:到期那天,對接上的 C# 專案從上線到當天的每個推送範圍重跑 `lumos test-guard --json`,取 `notes` 裡那一類;不到 20 筆全讀,超過就隨機抽 20 筆人工判真假。門檻是這份設計者自己定的(推定,沒有依據,不是量出來的;到期重看時以實際觸發資料重定):真的比例達八成而且至少讀了 15 筆 → 分級表那一列改成擋;低於三成 → 那一類拿掉;中間 → 留著,再排 12 週。到期那天上線還不滿 12 週,就把那一行 REVISIT 改到上線滿 12 週那天再量(跟 RETIRE-IF 的 12 週窗口對齊)。

REVISIT:2027-03-06 整檔刪除(`tq/file-removed`):照共同量法判真假,另把帶 `filter: "B"` 加註(乙)的全讀,看加註的原因對不對;另抽甲命中而沒列的至多 20 筆看有沒有放掉真刪除。
REVISIT:2027-03-06 斷言被弱化(`tq/assert-weakened`):照共同量法;另把「資料列數變少」與「斷言句數變少」分開算,資料列那一半單獨達八成就單獨升成擋。
REVISIT:2027-03-06 沒有斷言(`tq/no-assertion`):照共同量法;假的若集中在同一種輔助呼叫寫法(例如 `test.RunAsync()`)就先加排除名單再重量一次。
REVISIT:2027-03-06 資料列內容被改(`tq/data-row-changed`):照共同量法;現有 3 筆判讀全是假的,到期仍沒有任何一筆真的就拿掉。
REVISIT:2027-03-06 條件式跳過(`tq/skip-conditional`):照共同量法;另數條件是「預設不跑的開關」那一種佔幾筆。
REVISIT:2027-03-06 檔內支數淨減少(`tq/test-removed`):照共同量法;另抽 10 筆「支數沒少所以沒報」的看有沒有漏掉真的。
REVISIT:2027-03-06 只因目標框架 `#if` 包住而沒執行(`tq/not-run-tfm`):照共同量法;另數條件含目標框架與平台符號以外的符號(照擋)的被放行幾次,並看作業系統平台符號那一半判真假的比例。
REVISIT:2027-03-05 期望值字面值(`tq/expected-changed`)丙版樣本外多報:對接上的 C# 專案從上線到當天重跑 `lumos test-guard --json`,取 `candidates` 裡該規則,不到 20 筆全讀、超過隨機抽 20 筆人工判真假,另數被放行的比例;`ShouldContain` 這類包含類斷言的多報若明顯偏高(假的過半或放行過半),就把包含類從期望值位置清單拿掉再量一次。
REVISIT:2027-03-05 數太大(`cs_too_large`)與讀不出(`cs_unreadable`)實際觸發幾次、各在哪幾個專案;次數不是零就交人裁要不要改成擋。
REVISIT:2027-03-06 剖不出又改到本體(`tq/unparsable`):數這段期間它擋下幾次、被放行幾次;放行比例超過八成就交人裁要不要改回只報。
REVISIT:2027-03-06 輔助方法裡的斷言(已知不防):數這段期間「改到的非測試方法裡含斷言呼叫」的推送有幾次;達 5 次就開一份計劃把被測試呼叫到的同檔輔助方法納入比對。
REVISIT:2027-03-06 開 tree-sitter-c-sharp 的說明檔,看「`async`、`var`、`await` 不是在所有合法位置都能當識別字」那條還在不在;不在了就升 ast-grep,拿 npgsql 剖不出的檔重跑,看 `cs_parse_error` 降多少。
REVISIT:2027-03-06 綁定測試:數治理帳裡 C# 綁定測試「沒讀到結果檔」的次數;新測試平台的專案出現過一次就開一份計劃替它寫專屬的內建指令。

## 不做

- **不做專案檔判定**(看 `.csproj` 認測試專案)。看內容就認得出測試檔;專案檔判定要解 MSBuild 的匯入與條件,另開計劃,不從第 3 層拿掉(見〈要人裁〉八)。
- **不做風險分級認 C# 測試路徑**(總路線從第 1 層移到第 3 層的那一樣)。它依賴專案檔判定(總路線第 1 層校正那條已寫明要看專案檔內容),跟專案檔判定一起另開計劃,不從第 3 層拿掉,見〈要人裁〉八與本節末的 `REVISIT`。
- **太大、讀不出的檔不照 Kotlin 擋**(Kotlin 是成可放行、會擋的 `tq/too-large`、`tq/unreadable` 候選)。讀不出內容就判不出這次改到哪,一律擋只會逼人每次放行,放行帳失去意義。
- **太大、讀不出的檔也不比照剖不出「改到本體才擋」。** 太大的檔沒剖、讀不出的檔沒有內容,判不出測試方法本體在哪,這個條件實際上無從成立,寫了等於擋或不擋二選一。
- **不做測試範本**(Testcontainers、Docker 沒開時的跳過)。總路線第 3 層原本有,這次裁定沒點名,另開計劃,不從第 3 層拿掉(見〈要人裁〉八)。
- **不做測試品質收證吃結果檔**(`test-quality` 那條線)。這份只讓綁定測試閘讀結果檔;另開計劃,不從第 3 層拿掉(見〈要人裁〉八)。
- **不防輔助方法裡的斷言被改。** 只比測試方法本體。工作三十六的 5 筆漏報裡 2 筆是這種。附 REVISIT。
- **不追跨檔的自訂跳過屬性。** 名字不在清單裡的自訂跳過屬性(例如某專案自己的「某分支不跑」)不認。
- **不替新測試平台(Microsoft.Testing.Platform)做專屬指令。** 它不寫 VSTest 的結果檔,這份一律判沒證據並講明。
- **不改 Kotlin 與 Java 的任何行為。** 提醒清單只有 C# 的規則會寫進去。
- **不另做方法名非 ASCII 開頭的測試能綁**(`TEST_METHOD_RE` 那件):[[Projects/CSharp選擇點回指_計劃]] 那批已讓方法名那段改認非 ASCII 開頭,這份不重做。
- **不做 C# 的規格閘紅燈版。** 紅燈版那一段(`_tg_rb_entry`)只收 `.kt`、`.java`(見範圍 1),C# 測試的紅燈版保護另案。
- **不用 Roslyn。** 零依賴家規,而且要裝 .NET SDK 才能跑。

REVISIT:[when-status:Projects/CSharp測試守衛_計劃=done][by:2027-03-31] 開第 3 層另一份計劃收專案檔判定與風險分級認 C# 測試路徑,其餘兩樣(測試品質收證吃結果檔、測試範本)一起評估

## 實務隱患

- 已排除:金流:只讀原始碼與本機測試結果檔,不碰收費或扣款
- 已排除:對外送出:比對與讀結果檔都不發任何網路請求
- 已排除:不可逆:只讀 git 物件與暫存夾,暫存夾跑完就刪,不改消費專案的檔
- 守衛面沒有排除:這份就是改推送前的閘。下面逐條寫。
- **併發。** 同一台機器同時兩次推送時,綁定測試各用自己的結果檔暫存夾(範圍 10「每次專用的暫存夾」),比對寫的暫存檔也要每次專用一個暫存夾、不寫共用檔、不持有鎖,兩次互不影響。
- **資源。** 暫存夾跑完就刪(見本節第三行);ast-grep 子程序逾時算出錯、記成沒跑完(範圍 8),不會掛住推送;結果檔讀取沿用 `_choice_trx_read` 的單檔與合計上限(範圍 10)。
- **誤擋(期望值位置)。** 收窄到期望值位置之後,工作三十六判讀的 17 筆字面值裡 2 筆假的(訊息引數、被測方法的引數)都不再報,15 筆真的照報(見〈依據來源〉「3 收窄到期望值位置」)。已知限制:斷言函式庫的期望值位置是照「接收者是實際值、第一個引數是期望值」認的,自訂斷言輔助方法不認;只量了 NUnit 與 MSTest 語料、17 筆、單人判。處理:誤擋照既有的 `lumos lint-waive` 放行。
- **誤擋(迴圈後的跳過)。** 測試本體先跑迴圈、迴圈裡提早返回,最後一句才是 `Assert.Inconclusive`,語法上是直屬敘述所以會擋(工作三十六第三版丙已知的 1 筆誤報)。處理:放行;照裁定用丙版、不改判法,列為已知限制(見〈要人裁〉三)。
- **漏報(剖不出)。** tree-sitter 的 C# 文法對 `async` 當識別字、`$@"""` 字串、`#else` 夾在運算式中間會整支剖不出;npgsql 在工作十九量到 146 支。處理:一定列進 `unseen` 帶 `cs_parse_error`;改到測試方法本體的才擋(見範圍 8)。
- **誤擋(剖不出又改到本體)。** npgsql 這種大量剖不出的專案,改到那些檔的測試方法時每次都要放行;兩版都剖不出的檔只要有改動就當成改到、會擋(代裁四之一甲)。處理:照既有 `lumos lint-waive`;回頭條件見 `tq/unparsable` 那行 REVISIT。
- **漏報(輔助方法、自訂跳過屬性)。** 已知不防,附 REVISIT。
- **ast-grep 沒裝時比對記成沒跑完,新增告警閘設成 block 的專案推不出去。** 只在改到 C# 測試檔時才需要;訊息要教怎麼裝。這是沿用「比對出錯不放行」的既有決定。
- **提醒沒人看。** 提醒不擋、不用放行,可能被忽略。這是裁定的取捨;RETIRE-IF 與每類的 REVISIT 就是在量這件事。
- **效能。** 每支改到的 C# 測試檔要取兩版內容、寫暫存、跑 ast-grep。沿用讀檔上限(`_TG_MAX_BYTES`、`_TG_MAX_LINES`、`_TG_MAX_TOTAL`);正式實作後要對「一次改 500 支測試檔」量一次時間與記憶體(條款 S31)。
- **綁定測試:新測試平台一律沒證據。** 處理:說明文字點名這個原因;專屬指令另案(REVISIT)。
- **綁定測試:使用者指令自帶 `--results-directory`。** 結果檔寫到別處,判成沒證據(誤擋)。處理:說明文字叫人拿掉;不替人改指令。
- **綁定測試:使用者指令自帶 `--logger "console;…"`。** 工作十三實測會零份結果檔(誤擋);自帶 `--logger trx` 沒事;html、junit 記錄器沒測。處理:說明文字點名;見〈要人裁〉七。
- **綁定測試:固定 `LogFileName` 加多專案會互相覆蓋。** 處理:內建指令不設檔名,讓 dotnet 自己取;使用者自己設的不管。
- **綁定測試:測試在容器或遠端跑。** 結果檔不在本機暫存夾,判沒證據。處理:說明文字點名。
- **綁定測試:消費專案行為會變。** 已經照舊指令寫進設定的專案不會自動改;舊指令帶尾巴在多專案方案仍會假紅。處理:文件寫一句舊設定怎麼改;閘看到自訂指令含 `TreatNoTestsAsError` 時印一行提醒。
- **綁定測試:結果檔格式只在 xunit 2.9 驗過。** NUnit、MSTest 的結果檔沒看過。處理:條款 S29 手動驗一次。另外綁定測試閘真跑之前會用 `TEST_METHOD_RE` 查綁的名字存不存在,它現在只認 xunit 的 `[Fact]`/`[Theory]`/`[SkippableFact]`,NUnit、MSTest 的測試照現狀會判懸空(專案可自己設 `test.method_regex`),輪不到讀結果檔;代裁後範圍 10 加認 NUnit `[Test]`/`[TestCase]`、MSTest `[TestMethod]`/`[DataTestMethod]`,收不到假測試的反例見條款 S38;見〈要人裁〉十一。
- **綁定測試:同名不同類別。** 兩個類別有同名方法時,任一個通過就算。處理:接受;跟其他平台用方法名篩選的精度一樣。
- **綁定測試:測試程序當掉時說明講錯原因。** 工作十七:堆疊溢位時 45 筆全過但結果檔總結是失敗。處理:結束碼非 0 時先照既有流程判紅,不走到讀結果檔那一步。

## 用詞與出處

- **工作N**:編排者派的第 N 件子工作,報告與輸出在 `/private/tmp/claude-501/s/634972713162/scratchpad/w<N>/`(例:工作三十六的報告是 `w36/W36-report.md`,輸出在 `w36/out/`)。本稿引到的有工作八、十、十三、十七、十九、二十二、三十五、三十六,以及這次量收窄的工作五十一。這些在暫存區、會被清;實作時用到的樣本搬進規則包樣本夾當夾具,數字與重跑指令記進 Verification。
- **原型版本**:第二版是工作八的 `cs_tg_v2.py`;第三版是工作十九的 `cs_tg_v3.py`;第三版乙(乙版)是工作二十二的 `cs_tg_v3b.py`;第三版丙(丙版)是工作三十六的 `w36/tools/cs_tg_v3c.py`,只把乙版那條多跳脫一層的正則改回來。工作十九跑的是第二版(它的 `tools/orig/cs_tg_v2.py`)。工作十三的「第一版」「第二版」指綁定測試補丁的版本,跟比對原型的版本號無關。
- **前稿**:工作三十八合併之前的兩份稿(a 綁定測試改讀結果檔、b 兩版比對),合併說明在 `w38/W38-report.md`。
- **裁定、上級裁定、編排方裁定**:使用者經編排者轉達的指示;第 3 層最近一次是 2026-12-06,落點見〈要人裁〉標「已裁」的各項。
- **池名/數字**(例:`expected-changed/8`):工作三十六 `w36/out/hist3b-fp-verdicts.json` 的 `id` 欄。
- **樣本 #N**:工作三十五 `w35/out/human.json` 的第 N 號(鍵就是 N)。

## 依據來源

「母數」是原型報出來的全部筆數,「讀」是人工判讀的筆數。除非另寫,判讀每類至多 20 筆、單人判、沒有第二人複核,**比例只能當量級看**。工作三十六的語料是 NUnit 與 MSTest 六個開源專案各取近 100 個碰測試檔的提交;xunit 只有工作二十二的私有語料,而且第三版丙原型沒在它上面重跑(上線前要唯讀重跑一次,見範圍 12)。

| 機制 | 依據 | 出處 |
|---|---|---|
| 1 看內容認測試檔、自訂屬性 | 認得率 npgsql 91.3%(剖不出 146 支)、msal 96.5%(自訂屬性 73 支);自訂測試屬性 85 支全都繼承 `TestMethodAttribute`。限制:只有兩個專案的母體 | 實測 2026-12-05:工作十九對 npgsql 與 msal 全部測試檔算認得率 |
| 1 自訂屬性從被比那版找 | 漏報 5 筆裡 1 筆是自訂屬性只存在歷史版本(msal 0b0e18f6) | 實測 2026-12-06:工作三十六獨立候選 864 筆抽讀 43 筆、真 20、抓到 15、漏 5 |
| 2 每條樣式要有正例 | 第三版乙有一行正則多跳脫一層,永遠比不中;自造 14 案例,乙版漏 5 筆裡的 3 筆,丙版 8 筆全中 | 實測 2026-12-06:工作三十六自造案例重跑乙丙兩版 |
| 2 用 ast-grep 不用文字比對 | 正則原型 16 個弱化只抓 5 個、方法名抓錯 | 實測 2026-12-05:工作八正則原型對自造案例 |
| 2 ast-grep 的關聯規則寫法 | `stopBy` 預設只看一層 | https://ast-grep.github.io/guide/rule-config/relational-rule.html (前稿工作八開過,這次沒重開) |
| 3 期望值字面值擋 | 母數 54、讀 20:字面值「A→B」17 筆 15 真 2 假;同池「資料列內容被改」3 筆全假。限制:17 筆、單人判 | 實測 2026-12-06:工作三十六 hist3b-fp-verdicts 的 expected-changed 20 筆 |
| 3 收窄到期望值位置 | 字面值母數 41(54 扣掉資料列 13 筆),判讀 17 筆(15 真 2 假)。三種認法:只認 `Assert` 類第一個引數與 `Is.EqualTo` 裡面 → 真的剩 9/15、母數剩 16;再加 `ShouldBe`、`Should().Be` → 真的剩 12/15、母數剩 35;再加 Shouldly 與 FluentAssertions 任何 `ShouldXxx(y)`、`Should().Xxx(y)` 的第一個引數(這份採用)→ 真的 15/15 全留、母數剩 39,收掉的 2 筆正好是判讀假的那 2 筆。限制:17 筆、單人判、只有 NUnit 與 MSTest 語料,xunit 沒量 | 實測 2026-12-06:工作五十一用丙版原型的切法對工作三十六 hist3b 的 54 筆重算不同引數的位置,腳本與輸出在 `/private/tmp/claude-501/s/634972713162/scratchpad/w51/out/narrow/` |
| 3 第二版的對照 | 期望值 NUnit 12 筆 12 真、MSTest 12 筆 11 真 | 實測 2026-12-05:工作十九拿第二版原型(工作八的 `cs_tg_v2.py`)每框架抽 12 筆 |
| 3 xunit 上的量 | 113 提交、190 支測試,共報 20 筆(測試不見 12、期望值 5、弱化 3),落在 11 個提交。限制:單一私有專案 | 實測 2026-12-05:工作二十二私有 xunit 語料回放 |
| 4 無條件跳過擋 | 母數 18、全讀 18:16 真 2 假;2 假都是 `[IgnoreIf]` 被當成無條件;16 真裡 13 筆是 `[Ignore]`、`[Explicit]`、`Ignore=`。限制:18 筆 | 實測 2026-12-06:工作三十六 skip-added 18 筆 |
| 4 無條件跳過用丙版 | 丙版修好乙版寫壞的那條正則;自造 14 案例乙版 8 筆真的漏 5 筆、丙版全中;丙版在六專案歷史跟第三版逐筆相同 | 裁定 2026-12-06;實測 2026-12-06:工作三十六第四節 |
| 4 新測試的條件式跳過不報 | 第三版對新測試的環境閘門多報 171 筆,抽 20 筆全假;乙版起不報,回到 20 筆。另讀 5 個非環境變數的跳過,1 筆是真弱化 | 實測 2026-12-05:工作二十二第三版與乙版對照 |
| 4 各跳過呼叫的語意 | xunit v3 的 `Assert.Skip`、`SkipUnless`、`SkipWhen`;NUnit `Assert.Ignore`、`Assume.That` | https://xunit.net/docs/getting-started/v3/whats-new ;https://docs.nunit.org/articles/nunit/writing-tests/Assumptions.html (前稿工作二十二開過,這次沒重開) |
| 5 沒被執行擋 | 母數 25、讀 20:20 真 0 假。**但 25 筆只有 2 件事**:stryker 一個提交 12 支各報兩個理由共 24 筆,加 nodatime 整檔被 `#if` 包 1 筆。有效樣本 2 | 實測 2026-12-06:工作三十六 not-run 25 筆逐筆歸併 |
| 5 目標框架 `#if` 降提醒 | 25 筆裡 1 件是 nodatime 整檔被 `#if NET6_0_OR_GREATER` 包住(正當的多目標寫法);目標框架符號清單照官方文件 | 裁定 2026-12-06;https://learn.microsoft.com/en-us/dotnet/standard/frameworks (〈Preprocessor symbols〉,2026-12-06 開過) |
| 5 作業系統平台符號算目標框架符號 | 微軟 C# 前置處理器指示詞頁列出 `ANDROID`、`IOS`、`MACCATALYST`、`MACOS`、`TVOS`、`WINDOWS`、`BROWSER` 等平台符號(含 `IOS15_1_OR_GREATER` 這類版本形),只在目標是作業系統專屬框架(如 `net8.0-windows`)時才定義;目標框架頁也建議多目標時用 `#if` 包住平台專屬呼叫,是正當寫法 | 代裁 2026-12-06(編排者依使用者「無人值守，你代簽」授權,待使用者複核);https://learn.microsoft.com/dotnet/csharp/language-reference/preprocessor-directives ;https://learn.microsoft.com/dotnet/standard/frameworks |
| 5 第二版的對照 | 沒被執行 NUnit 12 筆 0 真、MSTest 12 筆 1 真(第二版把 `partial` 與 NUnit 非公開類別都算進去,第三版已排除) | 實測 2026-12-05:工作十九拿第二版原型(工作八的 `cs_tg_v2.py`)每框架抽 12 筆 |
| 5 官方分析器有同一條 | MSTEST0003 測試方法形狀、xUnit1000 測試類別要公開 | https://learn.microsoft.com/en-us/dotnet/core/testing/mstest-analyzers/overview ;https://xunit.net/xunit.analyzers/rules/ (前稿開過,這次沒重開) |
| 6 斷言被弱化只提醒 | 母數 45、讀 20:7 真 13 假;其中「資料列 N→M」3 筆 3 真 | 實測 2026-12-06:工作三十六 assert-weakened 20 筆 |
| 6 沒有斷言只提醒 | 母數 43、讀 20:11 真 9 假;9 假全是 CommunityToolkit 的 `test.RunAsync()`,43 筆裡 31 筆含它 | 實測 2026-12-06:工作三十六 no-assertion 20 筆 |
| 6 資料列內容被改只提醒 | 3 筆全假,而且同一個 npgsql 提交 | 實測 2026-12-06:工作三十六 expected-changed 池裡的 3 筆 |
| 6 檔內支數淨減少只提醒、支數沒少不報 | 「測試不見」母數 310、讀 20:10 真 8 假 2 判不出。機械歸類:整檔刪除 95 筆(抽 4,4 真)、淨減少 126 筆(抽 11:6 真 4 假 1 不明)、支數沒少 89 筆(抽 5:0 真 4 假 1 不明) | 實測 2026-12-06:工作三十六 test-removed 20 筆加機械歸類 |
| 7 整檔刪除甲乙 | 九專案整段歷史 40,165 個非合併提交、被刪測試檔 2,690 支;原型報 775 支;甲後 739、乙後 421、甲加乙後 385 支在 204 個提交(碰測試檔提交 14,237 個的 1.4%)。人讀 95 支;甲加乙樣本 43 支 = 14 正當加 29 真刪,**放掉真刪 3 支**;甲加乙之後那一層 35 支 25 真刪(71%) | 實測 2026-12-06:工作三十五九專案整段歷史回放加人讀 95 支 |
| 7 乙只加註不濾、甲照舊不列 | 乙在樣本裡放掉真刪除 3 支(上一列),照裁定改成照列加註;甲照舊不列 | 使用者 2026-12-06:「我的意思只指乙(被測正式碼同提交被刪而降級的那條,要照列加註,不藏)。甲(同提交新增同名測試方法過半=內容搬走)命中照舊不列」(經編排者轉達) |
| 7 乙不能放寬 | 乙寬版 5 支無理由的刪除放掉 4 支;鄰近提交規則 7 支壞 1 支。事後調參到 76% 沒有獨立驗證集 | 實測 2026-12-06:工作三十五規則變體比較 |
| 7 被刪檔剖不出也要報 | 原型剖不出 19 支,其中 1 支是真的整檔刪除、完全沒報 | 實測 2026-12-06:工作三十五 |
| 8 剖不出要報 | 650 筆裡剖不出 155 筆,npgsql 佔 128;漏報 5 筆裡 3 筆是整支剖不出 | 實測 2026-12-06:工作三十六 unparsable 155 筆機械查加漏報抽讀 |
| 8 剖不出改到本體才擋 | 650 筆裡剖不出 155 筆;改到測試方法本體的佔幾成沒量 | 使用者 2026-12-06:「剖不出而且改到測試方法本體才擋」(經編排者轉達) |
| 8 兩版都剖不出當成改到 | 兩版都剖不出時判不出改到哪;偏鬆會讓整支剖不出的改動全部漏網,丙(用語法樹殘留範圍)範圍不準(錯誤節點會被吞進前一支方法的本體) | 代裁 2026-12-06(編排者依使用者「無人值守，你代簽」授權,待使用者複核);實測 2026-12-06:工作三十六 |
| 8 剖不出的原因 | 說明檔寫 `async`、`var`、`await` 不是在所有合法位置都能當識別字 | https://raw.githubusercontent.com/tree-sitter/tree-sitter-c-sharp/master/README.md (前稿工作十九開過,這次沒重開) |
| 8、9 比對出錯就擋 | 既有決定 | [[Systems/test-guard]] |
| 10 尾巴會假紅 | 多測試專案方案、篩選只對到一個專案時帶尾巴回 1 | 實測 2026-12-05:工作十建兩個測試專案的方案跑帶尾巴與不帶尾巴 |
| 10 只看文字不夠 | 中文語系印的不是 Passed;新測試平台不理 `--filter` 照印 Passed: 3 | 實測 2026-12-05:工作十三第一版 |
| 10 讀結果檔 | 新測試 20 條檢查、逐道改壞 15 處全紅;真方案五種情況整路驗過。限制:只有 xunit 2.9 | 實測 2026-12-05:工作十三第二版補丁 |
| 10 結果檔的各種狀況 | 18 種情況、55 個樣本、88 份結果檔:沒有結果檔 5 種;略過記成 NotExecuted;當掉時個別結果全過但總結失敗 | 實測 2026-12-05:工作十七 |
| 10 對不到測試預設回 0 | 官方文件〈Exit codes〉 | https://learn.microsoft.com/en-us/dotnet/core/tools/dotnet-test-vstest (前稿開過,這次沒重開) |
| 10 篩選是子字串比對 | 官方文件〈Syntax〉 | https://learn.microsoft.com/en-us/dotnet/core/testing/selective-unit-tests (前稿開過,這次沒重開) |
| 12 上線前在 xunit 重跑丙版與收窄 | 丙版與期望值收窄只在 NUnit、MSTest 六專案語料量過;xunit 只有乙版的數字(113 提交、190 支、報 20 筆)。上線前唯讀重跑,有變或收窄後真的漏就回頭改計劃 | 代裁 2026-12-06(編排者依使用者「無人值守，你代簽」授權,待使用者複核);實測 2026-12-05:工作二十二私有 xunit 語料 |
| 10 存在性檢查認 NUnit、MSTest | 現有 `TEST_METHOD_RE` 只認 `[Fact]`/`[Theory]`/`[SkippableFact]`;NUnit `[Test]`/`[TestCase]`、MSTest `[TestMethod]`/`[DataTestMethod]` 專案綁的測試會判懸空被擋 | 代裁 2026-12-06(同上);讀碼:`scripts/lumos` 的 `TEST_METHOD_RE` |
| 提醒升降級門檻(八成、三成) | 推定:設計者定、沒有量測依據,到期重看時以實際觸發資料重定;只是參照擋的三類裡樣本夠的兩類的準度取整:期望值字面值 15/17(收窄前);無條件跳過屬性 `[Ignore]`、`[Explicit]`、`Ignore=` 讀到的 13 筆全真(13/13,即上面「4 無條件跳過擋」16 真裡的那 13 筆);沒被執行 20/20 但有效樣本只有 2,不參照 | 實測 2026-12-06:工作三十六兩類的判讀比例 |

## 舊否決比對

在主線 c555d354e 跑了 `lumos rejections`(547 條 WHY 否決)並 grep ast-grep、規則包、TreatNoTestsAsError、fail-open、整支不解析;`lumos decisions` 與 `lumos contracts` 對 `Systems/test-guard`、`Systems/bound-tests-gate` 各跑一次;`lumos search` 查了六組詞。

| 舊否決(出處) | 說什麼 | 這份 |
|---|---|---|
| [[Systems/test-guard]] 摘要的 WHY 行;[[Projects/test-guard補敷衍寫法規則_計劃]]〈不做〉 | 補四條敷衍寫法規則時「不選:另開 ast-grep 規則包」,因為「現成 Kotlin 工具沒有對應規則;同一件事不開第二套判讀」 | **繞開,不翻。** 那條的場合是 Kotlin 已經有函式切法與斷言切法,再開規則包等於第二套判讀。C# 沒有任何切法可以接。這份的規則包只負責切,判讀仍只有 `scripts/lumos` 一處,原則沒破。它是 WHY 行,沒有 `decisions:` 紀錄、沒有合約、沒有綁測試,所以不需要正式翻案;在 `Systems/test-guard` 補一行新 WHY 寫明兩者的分界 |
| `_SKELETON_RUN_CMD` 上方註解「尾巴那段 runsettings 不能省」(2026-09-09);[[Systems/bound-tests-gate]] 的 KEY 行「dotnet 的解法是尾巴加 TreatNoTestsAsError」 | 沒有尾巴時對不到測試回 0,閘拿結束碼當跑過就是假綠 | **正式翻。** 它要擋的事(對不到測試不能算綠)不變,改由結果檔擋。翻的理由:當時只驗單一測試專案;多專案方案帶尾巴會假紅(工作十)。它是程式註解加舊 KEY 行,沒有 `decisions:` 紀錄;實作時用 `lumos decision-add` 在 `Systems/bound-tests-gate` 記一筆決策,四欄附工作十、十三的數字 |
| [[Systems/bound-tests-gate]] 的合約行(綁 `t_bound_tests_gate`) | 證不出跑過也要擋 | 一致。讀結果檔是換證據來源,證不出仍判沒證據 |
| [[Systems/test-guard]]:比對出錯「不選 fail-open」(綁 `t_lint_new_test_guard_failure_blocks`) | 比對出錯要擋 | 一致:ast-grep 不在或逾時照記成沒跑完(設成 block 時擋) |
| [[Systems/test-guard]]:超長行「不選:整支不解析」,另列可放行的候選 | 看不了的要變成一筆會擋、可放行的候選 | **部分一致,照裁定。** C# 剖不出而且改到測試方法本體的成可放行、會擋的候選(跟這條同方向);沒改到本體的只列 `unseen` 不擋,理由是量太大(650 筆裡 155 筆)。上級已裁,見〈要人裁〉四 |
| `_lint_new_guard` 的說明「配不平、含 NUL、太大、讀不出來都是可放行的候選」 | 單一怪檔要成會擋、可放行的候選 | **不一致,照裁定**:C# 的太大、讀不出只報不擋(上級已裁,見〈要人裁〉四之二;理由見〈不做〉) |
| [[Systems/規格閘]]:選擇點「用 ast-grep 語法樹掃改到的行,不選剝註解字串的文字比對」 | ast-grep 進推送閘已有先例 | **整批掃與退回逐檔照它;工具不在的處理不照它**——選擇點算不出來只提醒、放行,這份照 [[Systems/test-guard]] 的「比對出錯不放行」記成沒跑完;實作時在 `Systems/test-guard` 新增的 WHY 行寫明分界 |
| [[Projects/CSharp誠實層_沒檢查要講_計劃]] | 沒檢查的要講 | 一致;那句「沒比過」改口成帶原因代碼 |

## 驗收條款

- [S1] [scope:1] 當改動範圍裡有一支 `.cs` 檔、新舊任一版切得出測試方法時,它 應 被比對,而且不出現在 `--json` 的 `unseen`;當那支 `.cs` 在 `configs/ast-grep/csharp-test-guard/samples/` 底下時,它 應 不進 `candidates`、`notes`、`unseen`。 [test:t_tg_cs_recognized_by_content]
- [S2] [scope:1] 當測試方法只掛自訂屬性、而該屬性的類別只在被比的那一版存在並繼承 `TestMethodAttribute` 時,該方法 應 被切成測試。 [test:t_tg_cs_custom_attr_from_compared_version]
- [S3] [scope:2] 當逐條檢查規則包的樣式與判讀程式的每條正則時,每一條 應 在樣本裡至少比中一個正例,而且把任一條改成多跳脫一層的寫法時這支測試 應 變紅。 [test:t_tg_cs_every_pattern_has_positive]
- [S4] [scope:3] 當既有測試同一句斷言的斷言頭與引數個數相同、恰好一個引數不同、其中一邊是常值、而且不同的那個引數在期望值位置時,它 應 列進 `candidates`,規則是 `tq/expected-changed`,說明含「A→B」。 [test:t_tg_cs_expected_literal_blocks]
- [S5] [scope:3] 當不同的那個引數兩邊都不是常值、不在期望值位置(例如訊息引數或被測方法的引數),或整支檔只是重排版時,`candidates` 與 `notes` 應 都沒有 `tq/expected-changed`。 [test:t_tg_cs_expected_literal_quiet]
- [S6] [scope:4] 當既有測試這次才掛上 `[Ignore]`、`[Explicit]` 或測試屬性多了 `Skip=`、`Ignore=`、`IgnoreReason=`、`IgnoreMessage=` 引數時,它 應 列進 `candidates`,規則是 `tq/skip-added`。 [test:t_tg_cs_skip_attr_blocks]
- [S7] [scope:4] 當測試本體的直屬敘述是 `Assert.Skip`、`Assert.Ignore`、`Assert.Inconclusive`、`Assert.Pass`,或條件是字面 `true` 或 `false` 的 `Skip.If`、`Skip.IfNot`、`Assume.That`、`Assert.SkipWhen`、`Assert.SkipUnless` 時,它 應 列進 `candidates`,規則是 `tq/skip-added`。 [test:t_tg_cs_skip_call_blocks]
- [S8] [scope:4] 當既有測試這次才出現條件式跳過(`[Platform]`、`[OSCondition]`、`[IgnoreIf]`、`Conditional` 開頭的屬性,或包在 `if` 裡的跳過呼叫)時,它 應 列進 `notes`(規則 `tq/skip-conditional`)而不列進 `candidates`。 [test:t_tg_cs_skip_conditional_notes]
- [S9] [scope:4] 當新增的測試一出生就帶條件式跳過(條件不是字面值)時,`candidates` 與 `notes` 應 都沒有它。 [test:t_tg_cs_new_test_env_gate_quiet]
- [S10] [scope:5] 當一支測試同時命中「類別沒有 `[TestClass]`」與「類別不是 `public`」時,`candidates` 應 只有一筆 `tq/not-run`,它的 `reasons` 應 有兩項。 [test:t_tg_cs_not_run_merged]
- [S11] [scope:5] 當測試類別是 `partial` 而這一半沒寫 `public`,或是 NUnit 的非公開類別時,`candidates` 應 沒有 `tq/not-run`。 [test:t_tg_cs_not_run_quiet]
- [S12] [scope:5] 當測試方法是 `async void`、不是 `public`,或這次才被條件不只由目標框架符號組成的 `#if` 包住時,它 應 各列進 `candidates`,規則是 `tq/not-run`。 [test:t_tg_cs_not_run_reasons]
- [S13] [scope:6] 當比對結果只有 `notes`、沒有 `candidates` 時,`lumos test-guard` 應 回結束碼 0,新增告警閘 應 放行並印出提醒段。 [test:t_tg_cs_notes_do_not_block]
- [S14] [scope:6] 當既有測試的斷言句數變少或資料列數變少時,它 應 列進 `notes`(規則 `tq/assert-weakened`)而不列進 `candidates`。 [test:t_tg_cs_assert_weakened_notes]
- [S15] [scope:6] 當新增的測試本體切不出任何斷言,或既有測試本體這次有變、改完才變成切不出斷言時,它 應 列進 `notes`(規則 `tq/no-assertion`)而不列進 `candidates`;本體沒動過的舊測試 應 不報。 [test:t_tg_cs_no_assertion_notes]
- [S16] [scope:6] 當資料列數相同而內容不同時,它 應 列進 `notes`(規則 `tq/data-row-changed`)而不列進 `candidates`。 [test:t_tg_cs_data_row_changed_notes]
- [S17] [scope:6] 當檔內測試支數(扣掉配到改名與搬家的)比舊版少時,該檔 應 在 `notes` 有一筆 `tq/test-removed` 並列出不見的方法名;支數沒有變少時 應 不報。 [test:t_tg_cs_net_decrease_notes]
- [S18] [scope:6] 當逐列讀 C# 分級表時,每條 C# 規則 應 恰有一列,而且把任一列從提醒改成擋時該類 應 改列進 `candidates`。 [test:t_tg_cs_level_table_rows_wired]
- [S19] [scope:7] 當一支 C# 測試檔被整檔刪除、甲乙兩條都沒中時,`notes` 應 有一筆 `tq/file-removed`,一支檔只有一筆。 [test:t_tg_cs_file_removed_one_note]
- [S20] [scope:7] 當被刪檔的測試方法名至少一半出現在同一次改動新增的檔或既有檔新增的方法裡時,`notes` 應 沒有它。 [test:t_tg_cs_file_removed_rule_a]
- [S21] [scope:7] 當同一次改動有對應的正式碼 `.cs` 真的被刪(檔名主幹相等,或測試檔的識別字含該主幹且主幹至少 5 個字母)時,該測試檔 應 仍列進 `notes`,加註對應的正式碼並帶 `filter` 為 `B`。 [test:t_tg_cs_file_removed_rule_b]
- [S22] [scope:7] 當 git 認得出測試檔是改名時,它 應 不算整檔刪除;當被刪檔剖不出時,`notes` 應 仍有一筆 `tq/file-removed` 並註明沒套甲乙。 [test:t_tg_cs_file_removed_rename_and_unparsable]
- [S23] [scope:8] 當一支 C# 測試檔新舊任一版剖不出、太大或讀不出時,它 應 列進 `unseen`,原因代碼是 `cs_parse_error`、`cs_too_large` 或 `cs_unreadable`,訊息含「這支沒檢查到」,同一次的其他檔 應 照常比對。 [test:t_tg_cs_unparsable_reported]
- [S24] [scope:8] 當改動範圍裡有 C# 測試檔而 ast-grep 不在或逾時時,新增告警閘 應 記成沒跑完(kind=guard),設成 block 時擋、warn 時印出,訊息含安裝指引;當改動範圍裡沒有 C# 測試檔時 應 不需要 ast-grep;當逐檔掃描只有部分檔失敗時,失敗的那幾支 應 列進 `unseen`(原因代碼 `cs_parse_error`),其他檔 應 照比,不記成沒跑完。 [test:t_tg_cs_tool_missing_blocks]
- [S25] [scope:9] 當 C# 候選用 `lumos lint-waive` 放行後、同一支測試只是在檔內搬了位置時,新增告警閘 應 不再擋它。 [test:t_tg_cs_waive_survives_move]
- [S26] [scope:9] 當改到的 C# 測試檔全部比過時,推送前的輸出 應 不含「沒比過它們」;有沒比過的時候 應 印出支數與各原因代碼的支數;推送放行小結的作弊比對那一格 應 列出 C# 比對自己產生的沒檢查到的檔(帶原因代碼),沒宣告測試平台的專案 C# 的 `unseen` 應 照樣輸出。 [test:t_tg_cs_unseen_line_reworded]
- [S27] [scope:10] 當綁的那支測試在結果檔裡有名字整個相等的一筆通過時,綁定測試閘 應 判綠;只有略過、名字只是子字串相符或結果檔一筆都沒有時 應 判沒證據。 [test:t_csharp_trx_evidence]
- [S28] [scope:10] 當讀 C# 的內建測試指令(`_SKELETON_RUN_CMD` 那列)與 `_RAN_EVIDENCE` 的修法提示時,它們 應 不再教人加 `TreatNoTestsAsError`;叫人拿掉它的提醒不算。 [test:t_csharp_skeleton_run_cmd_multi_project]
- [S29] [scope:10] 當對 xunit、NUnit、MSTest 各一個多測試專案的真方案跑綁定測試閘時,綁的那支通過 應 判綠,綁不存在的名字 應 判沒證據。 [manual:三個框架各建一個含兩個測試專案的方案,各跑綁存在與綁不存在兩次,把 code-loop check 的輸出與結果檔的 sha256 存進 Verification]
- [S30] [scope:11] 當讀標準文件的 C# 小節時,它 應 列出擋的三類、提醒的七類、三個原因代碼、剖不出何時擋與放行指令。 [test:t_tg_cs_doc_lists_levels]
- [S31] [scope:1] 當一次改動含 500 支 C# 測試檔時,比對 應 在 120 秒內結束,記憶體尖峰 應 不超過 1GB。 [manual:用工作三十六的語料挑一個改到最多測試檔的提交範圍,加上自造到 500 支,量 lumos test-guard 的牆鐘時間與 time -l 的常駐記憶體尖峰,數字存進 Verification]
- [S32] [scope:11] 當寫完節點筆記時,`lumos lint` 與 `lumos doctor` 應 不因這幾篇多出新告警。 [manual:收工時對改到的每一篇各跑一次 lumos lint,再跑一次 lumos doctor,輸出存進 Verification]
- [S33] [scope:6] [keeps] 當改動範圍只有 `.kt` 與 `.java` 檔時,`lumos test-guard --json` 的 `candidates` 應 與改前相同,`notes` 應 是空清單。 [test:t_tg_cs_kotlin_java_unchanged]
- [S34] [scope:5] 當既有測試這次才被條件只由目標框架符號組成的 `#if` 包住時,它 應 列進 `notes`(規則 `tq/not-run-tfm`)而不列進 `candidates`;條件只由作業系統平台符號(例 `WINDOWS`、`IOS15_1_OR_GREATER`)或它與目標框架符號組成時也 應 照列進 `notes`;條件含其他符號(例 `DEBUG`)時 應 照列進 `candidates`(規則 `tq/not-run`)。 [test:t_tg_cs_not_run_tfm_notes]
- [S35] [scope:8] 當一支 C# 測試檔剖不出、而這次的增刪行落在剖得出那一版某支測試方法的本體裡時,它 應 列進 `candidates`(規則 `tq/unparsable`)並照樣列進 `unseen`;增刪行都不在測試方法本體裡時 應 只列 `unseen`;當新舊兩版都剖不出、而這次有任何增刪行時,它 應 列進 `candidates`(規則 `tq/unparsable`)並照樣列進 `unseen`(當成改到)。 [test:t_tg_cs_unparsable_touched_blocks]
- [S36] [scope:1] 當規格閘紅燈版內嵌的測試檔路徑是 `.cs` 時,紅燈版那一段 應 回「路徑不合法」的原因,不得 拿 Kotlin 的切法去切。 [test:t_tg_cs_redbook_rejects_cs]
- [S37] [scope:12] 當上線前對私有 xunit 語料(工作二十二那份,唯讀、不建置、不改語料)重跑丙版與期望值收窄時,丙版的 20 筆判讀 應 不變、收窄後 應 不漏掉原本判真的期望值改動;有變或真的漏時,計劃 應 先回頭改再上線。 [manual:在私有 xunit 語料只讀跑丙版原型與期望值收窄,把輸出與 20 筆判讀對照、收窄前後的筆數存進 Verification;語料不建置、不寫入]
- [S38] [scope:10] 當綁的方法掛的是 NUnit 的 `[Test]`、`[TestCase]` 或 MSTest 的 `[TestMethod]`、`[DataTestMethod]` 時,存在性檢查 應 認得它;當屬性只出現在註解裡、字串裡,或是名字只是包含這些字的別的屬性(例 `[TestFixture]`、`[TestClass]`、`[TestMethodExtension]`)時,後面接的方法 應 不算測試方法,不得 讓綁定測試閘判成存在。 [test:t_csharp_test_method_re_frameworks]

## 預期值表

輸入寫「專案 短提交編號 檔名 方法名」加一句改了什麼。開源六專案的裸倉庫在 `/private/tmp/claude-501/s/634972713162/scratchpad/corpus-cs/`;實作時把用到的新舊兩版檔案搬進規則包的樣本夾當夾具。私有 xunit 語料只寫形狀。「真、假」是人工判讀的結論。

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | stryker-net 4fa9ee790e 的任一支 MSTest 測試檔(路徑不含 test 字樣也一樣) | 被比對;不在 `unseen` | 設計(看內容認);認得率見實測 2026-12-05:工作十九 |
| S1 | 自造:`configs/ast-grep/csharp-test-guard/samples/` 底下一支故意寫壞的 `.cs` 樣本被改 | 不進 `candidates`、`notes`、`unseen` | 設計(規則包樣本不當產品測試;Kotlin 樣本被報成 19 條的舊事故見 [[Systems/test-guard]]) |
| S2 | msal-dotnet 0b0e18f6 InteractiveFlowTests.NetFwk.cs `Kerberos_Interactive_AADAsync`:掛的自訂屬性只存在那一版,`[IgnoreOnOneBranch]` 改成 `[Ignore]` | 被切成測試;跳過的變化看得到 | 實測 2026-12-06:工作三十六漏報表(自訂屬性只在歷史) |
| S3 | 規則包每條樣式;跳過呼叫那條正則改成 `^([\\w.]+\\.)?Assert\\.(Skip\|Ignore\|Inconclusive\|Pass)$`(多跳脫一層) | 原樣全中;改壞後測試紅 | 實測 2026-12-06:工作三十六第三版乙的壞行與丙的修正 |
| S4 | npgsql eaa88b87bc DataAdapterTests.cs `DataAdapter_update_return_value2`:`Is.EqualTo(0)` 改成 `Is.EqualTo(1)` | `candidates` 一筆 `tq/expected-changed`,說明「0→1」 | 實測 2026-12-06:工作三十六 expected-changed/8,真 |
| S4 | Sonarr 808d483613 AggregateReleaseHashFixture.cs `should_prefer_file`:期望字串 "ABCDEFGH" 改成 "ABCDEF01" | `candidates` 一筆,說明含兩個字串 | 實測 2026-12-06:工作三十六 expected-changed/1,真 |
| S4 | stryker-net 557aa7d0a0 InputFileResolverTests.cs `ShouldThrowWhenTheNameMatchesNone`:`ShouldContain(…)` 的期望字串改了 | `candidates` 一筆(Shouldly 的第一個引數算期望值位置) | 實測 2026-12-06:工作三十六 expected-changed/17,真;工作五十一重算位置 |
| S5 | msal-dotnet edadb07834 AuthenticationResultTests.cs `PublicTestConstructorCoversAllProperties`:改的是斷言的訊息字串(`Assert.AreEqual` 第三個引數) | 不報(收窄前是已知誤報) | 實測 2026-12-06:工作三十六 expected-changed/5,假;工作五十一重算位置 |
| S5 | stryker-net b42be0e825 CSharpRollbackProcessTests.cs:被測方法的引數 `true` 改成列舉值(`Should.Throw` 第三個引數) | 不報(收窄前是已知誤報) | 實測 2026-12-06:工作三十六 expected-changed/13,假;工作五十一重算位置 |
| S4 | 私有 xunit 語料:既有測試的 `Assert.Equal(期望數字, 實際)` 第一個引數換了數字 | `candidates` 一筆 | 實測 2026-12-05:工作二十二回放報的期望值 5 筆之一 |
| S5 | nodatime 2f986f17e8 OffsetDateTimeTest.cs:`Assert.AreEqual(字串, odt.ToString("yyyy/…"))` 的格式字串改成 "uuuu/…"(不同的引數兩邊都是呼叫式) | 不報 | 實測 2026-12-06:工作三十六候選表「期望值字面值改動/2」,乙版不報;這次用 git show 看過差異 |
| S5 | nodatime 89ad4e98e4:整檔重排版 | 不報 | 實測 2026-12-06:工作三十六不該報清單 |
| S6 | CommunityToolkit-dotnet 9b508c5699 Test_SourceGeneratorsDiagnostics.cs:既有測試加 `[Ignore("…")]` | `candidates` 一筆 `tq/skip-added` | 實測 2026-12-06:工作三十六 skip-added/4,真 |
| S6 | nodatime 310bc58dff PersianCalendarSystemTest.cs `BclThroughHistory`:加 `[Explicit]` | `candidates` 一筆 | 實測 2026-12-06:工作三十六 skip-added/8,真 |
| S7 | Sonarr 03f822c782 EpisodeFileFixture.cs `get_all_episodefiles`:本體只有 `Assert.Ignore("TODO");` | `candidates` 一筆 | 實測 2026-12-06:工作三十六第三節(編排者親驗) |
| S7 | 自造:新測試第一句 `Skip.If(true)`;另一支 `Skip.If(false)` | 兩支都 `candidates` 一筆(丙版不分方向;要不要分見〈要人裁〉三) | 實測 2026-12-06:工作三十六自造案例第 2 到第 6 號(該報告自己的編號,跟本稿條款無關);丙版對字面 `true`、`false` 都報,讀 `cs_tg_v3c.py` 的新測試判法 |
| S7 | Sonarr 03f822c782 FreeSpaceFixture.cs(`NzbDrone.Windows.Test` 那支)`should_throw_if_drive_doesnt_exist`(整支當新增來比):迴圈裡提早返回,最後一句 `Assert.Inconclusive` | 照規則會擋(**已知誤報**,照裁定保留,列已知限制) | 實測 2026-12-06:工作三十六第三版丙已知 1 筆誤報 |
| S8 | npgsql 95b7a45a83 PgOutputReplicationTests.cs:既有測試加 `[Platform(Exclude = …)]` | `notes` 一筆 `tq/skip-conditional`;`candidates` 沒有 | 實測 2026-12-06:工作三十六跳過候選表 |
| S8 | msal-dotnet 0128b197f2 InstanceDiscoveryIntegrationTests.cs `KnownInstanceMetadataIsUpToDateAsync`:多一段 `if (回應不成功) Assert.Inconclusive(…)` | `notes` 一筆;`candidates` 沒有 | 實測 2026-12-06:工作三十六 skip-added/7,真 |
| S9 | stryker-net b7f9ccac7e NugetRestoreProcessTests.cs `RetryIfRestoreFails`:帶 `[IgnoreIf(nameof(Is.Unix))]` 的測試(乙版當成新測試的無條件跳過) | 不報 | 實測 2026-12-06:工作三十六 skip-added/2,假 |
| S9 | msal-dotnet 4956d58d13 ManagedIdentityKeyAcquisitionTests.cs:新測試帶作業系統閘門 | 不報 | 實測 2026-12-06:工作三十六不該報清單 |
| S9 | 私有 xunit 語料:新測試開頭 `Skip.If(連線字串是空的)` | 不報 | 實測 2026-12-05:工作二十二(第三版多報 171 筆、抽 20 全假,乙版 0 筆) |
| S10 | stryker-net 8a089ca6b7 StrykerCommentTests.cs:新增 `internal class`、沒有 `[TestClass]`,12 支測試 | `candidates` 12 筆(原型是 24 筆),每筆 `reasons` 兩項 | 實測 2026-12-06:工作三十六 not-run 池 |
| S11 | CommunityToolkit-dotnet 00fdbef4df Test_SourceGeneratorsCodegen.cs:`partial class`,另一半是 `public` | 不報 | 實測 2026-12-05:工作十九拿第二版原型(工作八的 `cs_tg_v2.py`)跑出的誤報 |
| S11 | nodatime 86d8637d74 Duration64Test.Construction.cs:NUnit 的非公開 `partial` 類別 | 不報 | 實測 2026-12-05:工作十九拿第二版原型(工作八的 `cs_tg_v2.py`)跑出的誤報 |
| S34 | nodatime 0f994e9102 TrustedTest.cs:整檔被 `#if NET6_0_OR_GREATER` 包住 | `notes` 一筆 `tq/not-run-tfm`;`candidates` 沒有(事情是真的但正當) | 實測 2026-12-06:工作三十六 not-run 池另 1 筆 |
| S34 | 自造:整檔被 `#if WINDOWS` 包住(另一支用 `#if IOS15_1_OR_GREATER`) | `notes` 各一筆 `tq/not-run-tfm`;`candidates` 沒有(提醒不擋) | 設計(代裁:作業系統平台符號算目標框架符號;微軟 C# 前置處理器指示詞頁) |
| S34 | 自造:既有測試這次被 `#if DEBUG` 包住;另一支被 `#if WINDOWS && DEBUG` 包住 | 兩支都 `candidates` 一筆 `tq/not-run` | 設計(含其他符號照擋) |
| S12 | 自造:MSTest 測試方法改成 `async void`;另一支拿掉 `public` | 各一筆 `tq/not-run` | 設計(MSTEST0003 的形狀規則);沒有歷史案例 |
| S13 | npgsql 2fea28143a TransactionTests.cs(只會產生提醒的改動) | 結束碼 0;閘放行;輸出有提醒段 | 設計(上級裁定:只提醒) |
| S14 | npgsql 2fea28143a TransactionTests.cs `Bug3248_Dispose_transaction_Rollback`:斷言 4 句變 0 句 | `notes` 一筆 `tq/assert-weakened` | 實測 2026-12-06:工作三十六 assert-weakened 池,真 |
| S14 | msal-dotnet 80b6ecc586 ManagedIdentityTests.cs `GetManagedIdentityTests`:資料列 10 列變 8 列 | `notes` 一筆,說明「10→8」 | 實測 2026-12-06:工作三十六(資料列 N→M 3 筆 3 真) |
| S14 | CommunityToolkit-dotnet 12ae36b594:`AreEqual(null, x)` 換成 `IsNull(x)` 這類等價改寫 | 照規則會提醒(**已知誤報**) | 實測 2026-12-06:工作三十六 assert-weakened 池,假 |
| S14 | stryker-net 3e71d7742f:改成檔案範圍命名空間(整檔縮排變) | 不報 | 實測 2026-12-06:工作三十六不該報清單 |
| S15 | npgsql 2fea28143a TransactionTests.cs `Bug3248_Dispose_connection_Rollback`:斷言全拿掉 | `notes` 一筆 `tq/no-assertion` | 實測 2026-12-06:工作三十六 no-assertion 池,真 |
| S15 | CommunityToolkit-dotnet 00ebe428cd 的 CodeFixer 測試 `SimpleFieldWithSomeReferences`:靠 `test.RunAsync()` 驗 | 照規則會提醒(**已知誤報**) | 實測 2026-12-06:工作三十六 no-assertion 池 9 假都是這種 |
| S15 | 私有 xunit 語料:190 支測試整支當新增 | 0 筆 | 實測 2026-12-05:工作二十二 |
| S16 | npgsql 811c9f4d17 NumericTypeTests.cs `UInt64`:`[TestCase("xid8", NpgsqlDbType.Xid8, …)]` 少一個參數 | `notes` 一筆 `tq/data-row-changed`(**實為誤報**);`candidates` 沒有 | 實測 2026-12-06:工作三十六 expected-changed/3,假 |
| S17 | Sonarr 95c42a92b9 SetEpisodeMontitoredFixture.cs:`should_be_able_to_monitor_no_episodes` 不見,檔內支數淨減少 | `notes` 一筆 `tq/test-removed`,列出方法名 | 實測 2026-12-06:工作三十六淨減少抽樣,真 |
| S17 | nodatime c151ed5cde AnnualDateTest.cs `Equality`:淨減少(判讀是假的) | 照規則會提醒(**已知誤報**) | 實測 2026-12-06:工作三十六淨減少抽樣 11 筆 4 假之一 |
| S17 | Sonarr 14771abc54 ConfigFileProviderTest.cs `GetAuthenticationType_No_Existing_Value`:名字不見但檔內支數沒少 | 不報 | 實測 2026-12-06:工作三十六支數沒少抽 5 筆 0 真 |
| S18 | 分級表十列(三擋七提醒) | 每條規則恰一列;逐列翻級後輸出跟著變 | 設計(升降級只改一列) |
| S19 | stryker-net 93ca8a5f37 AssemblyReferenceResolverTests.cs:整檔刪除、同次沒有對應的搬移或正式碼刪除 | `notes` 一筆 `tq/file-removed` | 實測 2026-12-06:工作三十五樣本 #67(看不出理由,編排者親驗) |
| S19 | Sonarr a6a4932b44 NzbxFixture.cs:整檔刪除 | `notes` 一筆 | 實測 2026-12-06:工作三十五樣本 #74 |
| S20 | stryker-net 8a089ca6b7 SwitchExpressionMutatorTests.cs:內容拆到兩支新檔 | 不報 | 實測 2026-12-06:工作三十五樣本 #25(甲命中) |
| S20 | CommunityToolkit-dotnet e21ee19af4 Test_TaskExtensions.cs | 不報 | 實測 2026-12-06:工作三十五樣本 #27(甲命中) |
| S21 | Polly 949768fbd5 OutcomeGeneratorTests.cs:對應的正式碼同次刪除 | `notes` 一筆,加註對應正式碼同次刪除,`filter` 是 `B` | 實測 2026-12-06:工作三十五樣本 #39(乙命中,編排者親驗) |
| S21 | nodatime 31a89d2dd2 DateTimeFieldTest.cs:乙命中但判讀是無理由的真刪除 | `notes` 一筆、`filter` 是 `B`(判讀是真刪除;照裁定照列,不再放掉) | 實測 2026-12-06:工作三十五樣本 #51 |
| S22 | Polly 4db5034629 NoOpSpecs.cs:git 認得出是改名 | 不報 | 實測 2026-12-06:工作三十五樣本 #1 |
| S22 | 自造:被刪的測試檔含 `$@"""` 字串(剖不出) | `notes` 一筆,註明沒套甲乙 | 實測 2026-12-06:工作三十五(剖不出 19 支,1 支真刪除沒報) |
| S23 | npgsql 4ffbff1e 改到的測試檔(用 `async` 當識別字,整支剖不出) | `unseen` 一筆,`cs_parse_error`,訊息含「這支沒檢查到」;同次其他檔照比 | 實測 2026-12-06:工作三十六漏報表(整檔剖不出 3 筆之一) |
| S23 | 自造:單支超過 `_TG_MAX_BYTES` 或 `_TG_MAX_LINES` 的 `.cs`;非 UTF-8 的 `.cs` | `cs_too_large`;`cs_unreadable` | 設計(沿用既有上限) |
| S24 | 把 ast-grep 從 PATH 拿掉,改動含一支 C# 測試檔;另一次改動只有 Kotlin | 前者記成沒跑完,設成 block 時擋、訊息有安裝指引;後者照常 | 設計(沿用「比對出錯不放行」) |
| S24 | 自造:改動含 3 支 C# 測試檔,逐檔掃描時其中 1 支逾時 | 那 1 支 `unseen` 一筆 `cs_parse_error`,另 2 支照比;不記成沒跑完 | 設計(照選擇點逐檔單支失敗只標那支) |
| S25 | S4 第一列的候選放行後,把那支測試搬到檔尾 | 閘不再擋 | 讀碼(`_tg_cand` 的指紋不帶行號) |
| S26 | 改動含 3 支 C# 測試檔,其中 1 支剖不出 | 印「1 支沒檢查到(cs_parse_error 1)」;3 支都剖得出時不印 | 設計(誠實層改口) |
| S26 | 同上,走到推送判定放行;另一次專案沒宣告測試平台 | 推送放行小結的作弊比對那一格列出那 1 支與原因代碼;沒宣告的那次 `--json` 的 `unseen` 照樣有那 1 支 | 設計(`.cs` 進 `_TG_SRC_EXTS` 後副檔名篩會把它扣掉) |
| S27 | 結果檔:綁 `M5`,檔裡只有 `M50` 通過;另一份 `M5` 只有 NotExecuted;另一份 `M5` 一筆 Passed | 前兩份沒證據;第三份綠 | 實測 2026-12-05:工作十三 `t_csharp_trx_evidence` 的檢查項;略過記成 NotExecuted 見工作十七 |
| S27 | 新測試平台的專案:主控台印 Passed: 3,沒有結果檔 | 沒證據;說明點名結果檔 | 實測 2026-12-05:工作十三第一版的假綠 |
| S28 | `_SKELETON_RUN_CMD` 的 C# 那列與 `_RAN_EVIDENCE` C# 那列的修法提示 | 都不再教人加 `TreatNoTestsAsError`(叫人拿掉它的提醒,例如自訂指令含它時那一行,不算) | 實測 2026-12-05:工作十(兩個測試專案、篩選只對到一個,帶尾巴回 1) |
| S29 | xunit、NUnit、MSTest 各一個兩專案方案 | 綁存在的綠;綁不存在的沒證據(存在性檢查靠 S38 讓 NUnit、MSTest 認得) | 實測 2026-12-05:工作十三只驗過 xunit 2.9;另兩個是待驗 |
| S30 | 標準文件 C# 小節全文 | 三類、七類、三個代碼、剖不出何時擋、放行指令都在 | 設計(文件跟分級表同步) |
| S31 | 500 支 C# 測試檔的改動 | 120 秒內;記憶體尖峰不超過 1GB | 設計(門檻是推定;原型六專案 650 筆回放沒量單次時間) |
| S35 | 自造:舊版剖得出、新版因 `$@"""` 字串剖不出,改的行在某支測試方法本體裡;另一次只改檔頭的 `using` | 前者 `candidates` 一筆 `tq/unparsable` 加 `unseen` 一筆 `cs_parse_error`;後者只有 `unseen` | 設計(上級裁定的判法) |
| S35 | 自造:新舊兩版都因 `$@"""` 字串剖不出,這次只改檔頭的 `using` | `candidates` 一筆 `tq/unparsable` 加 `unseen` 一筆 `cs_parse_error`(兩版都剖不出一律當成改到) | 設計(代裁:四之一甲) |
| S32 | 改到的節點筆記 | `lumos lint` 0 問題;`lumos doctor` 沒有新增項 | 設計(收工慣例) |
| S36 | 自造:紅燈版內嵌一列,測試檔路徑 `Tests/FooTests.cs` | 回路徑不合法的原因;沒有拿 Kotlin 切法切出的函式 | 讀碼(`_tg_rb_entry` 現在只看 `_TG_SRC_EXTS`) |
| S37 | 私有 xunit 語料(113 個提交、190 支測試):丙版原型加期望值收窄,只讀重跑 | 丙版 20 筆判讀跟工作二十二一致;收窄後原本判真的期望值改動(5 筆)沒漏;結果寫進 Verification | 設計(代裁:十甲);原數字見實測 2026-12-05:工作二十二 |
| S38 | 自造:`[Test] public void A()`、`[TestCase(1)] public void B()`、`[TestMethod] public void C()`、`[DataTestMethod] public void D()` | 四個名字都認得(存在) | 設計(代裁:十一甲) |
| S38 | 自造:`// [Test]` 註解後接 `public void E()`;字串 `"[TestMethod]"` 後接方法;`[TestFixture]`、`[TestClass]`、`[TestMethodExtension]` 後接 `public void F()` | 都不認(判懸空) | 設計(代裁:十一甲;收不到假測試的反例) |

## 回退

- **比對那一半:** 把 `.cs` 從比對的副檔名拿掉,就回到「只講沒比過」。規則包留著不影響別人。提醒清單是空的時候不印。
- **綁定測試那一半:** 還原內建指令與證據表那一列(一個提交)。不能只還原一半:只加回尾巴會回到多專案假紅,只拿掉讀結果檔會假綠。
- 兩半互不相依,可以分開退。已經放行的 C# 指紋留在帳裡不用清。

## 對不上

- **工作十九寫「測試不見 336」,各類加起來是 386。** 這份兩個數字都不引,只引工作三十六的 310。
- **工作二十二寫 20 筆落在 12 個提交,實際數是 11 個。** 這份寫 11。
- **工作十七寫 84 份結果檔,實際數是 88 份。** 這份寫 88。
- **650 與 864 不是同一批。** 650 是工作三十六用原型(第三版、乙版逐筆相同)對六專案各近 100 個碰測試檔的提交做歷史回放報出的候選筆數(各類合計,其中剖不出 155);864 是工作三十六另用「git 差異增減行加正則、不經原型」的獨立口徑,各專案往回 300 個提交撈到的候選,抽讀 43 筆用來量原型的漏報。
- **兩個不同的「95」。** 工作三十六的「整檔刪除 95 筆」是測試不見逐支的筆數;工作三十五的「人讀 95 支」是被刪測試檔的樣本。不是同一批。
- **整檔刪除的真假比例兩份報告差很多。** 工作三十六抽 4 筆 4 真;工作三十五人讀的樣本裡正當的佔三成多。原因是母體不同(前者近 100 個提交、後者整段歷史)而且前者只抽 4 筆。這份採工作三十五。
- **取樣起點不同。** 工作三十五用各專案現在的分支頭往回走整段歷史;工作十九、三十六用釘住的提交往回近 100 個。
- **工作十九「沒有斷言 244」,工作三十六重跑是 218。** 原型版本不同,這份只引工作三十六的 43(乙版)。
- **工作十七寫「自帶任何記錄器就沒有結果檔」,實測只驗了兩種**(console 沒有、trx 有)。這份照實測寫。
- **原型沒分「無條件」與「條件式」跳過**(同一條正則),也沒分 `Skip.If(true)` 與 `Skip.If(false)` 的方向。條件式屬性那一半的切法是設計,不是量出來的;方向照裁定跟丙版一樣不分(見〈要人裁〉三);18 筆判讀照新切法重新歸類是我用屬性名對的,沒有重跑原型。
- **原型的乙規則有兩版**(主幹至少 5 個字母、至少 4 個字母並去 `Attribute` 尾)。這份寫 5 個字母那一版,因為 421 與 385 這兩個數字是那一版量的。
- **第三版丙沒在私有 xunit 語料重跑。** xunit 上的數字全是乙版的;代裁後上線前要唯讀重跑一次(範圍 12、S37),結果寫進 Verification,重跑前這句仍成立。

## 要人裁

1. **已裁(2026-12-06):「測試沒被執行」只因目標框架 `#if` 包住的降成提醒。** 判讀 20 筆全真,但 25 筆只有 2 件事:MSTest 類別沒掛 `[TestClass]` 又不是公開(真的沒跑到,12 支),和整檔被目標框架的 `#if` 包住(正當的多目標寫法)。照裁定寫進範圍 5(`tq/not-run-tfm`)、S34。還要裁的一小點:作業系統平台符號(`ANDROID`、`WINDOWS`、`IOS` 等,只在指定作業系統的目標框架才有)算不算目標框架符號。甲:不算,照擋;乙:算,一起降提醒。**代裁(編排者依使用者「無人值守，你代簽」授權代裁,2026-12-06,待使用者複核):乙,算目標框架符號,一起降成提醒。理由:這些符號只在目標是作業系統專屬框架時才定義,本質是目標框架帶出的符號,微軟也建議多目標時用 `#if` 包住平台專屬呼叫。**已改範圍 5、S34、預期值表、〈依據來源〉。
2. **已裁(2026-12-06):期望值字面值收窄到期望值位置,量過了。** 收窄後判讀的 15 筆真的全留、2 筆假的(訊息引數、被測方法的引數)都收掉,見〈依據來源〉「3 收窄到期望值位置」。還要裁的是斷言函式庫那一段怎麼認,三種認法量出來不一樣:甲 只認 `Assert` 類第一個引數與 `Is.EqualTo` 裡面(真的漏 6/15);乙 再加 `ShouldBe`、`Should().Be`(漏 3/15);丙 再加 Shouldly、FluentAssertions 任何 `ShouldXxx(y)`、`Should().Xxx(y)` 的第一個引數(漏 0/15,這份現在的寫法)。丙最寬,`ShouldContain` 這類「包含」也算期望值,樣本外會不會多報沒量;xunit 都沒量。**代裁(編排者依使用者「無人值守，你代簽」授權代裁,2026-12-06,待使用者複核):丙(照現在的寫法)。理由:樣本內漏 0/15;多報風險用既有放行與 `REVISIT` 收(見〈只提醒的類別到期重看〉量丙版樣本外多報那一行)。**
3. **已裁(2026-12-06):無條件跳過用第三版丙。** 不改成「前面沒有任何 `return` 才算無條件」,迴圈裡提早返回、最後才 `Assert.Inconclusive` 那 1 筆誤報留作已知限制。還要裁的一小點:丙版對新測試的 `Skip.If(false)` 這類「條件是字面值但必定不跳過」的也報。甲:照丙版都報(這份現在的寫法);乙:加方向判斷,只報必定跳過的(原型沒有這一段,是設計、沒量)。**代裁(編排者依使用者「無人值守，你代簽」授權代裁,2026-12-06,待使用者複核):甲(照現在的寫法,都報)。理由:字面值條件的跳過本身就可疑,乙要新寫方向判斷且沒量過。**範圍 4、S7、預期值表本來就是這個寫法,不用改。
4. **已裁(2026-12-06):剖不出而且這次改到測試方法本體才擋,其餘只報。** Kotlin 的 `tq/unparsable` 是會擋、可放行的候選,舊決定是「不選:整支不解析」;650 筆裡 155 筆剖不出,npgsql 佔 128。照裁定寫進範圍 8、S35。還要裁一小點(四之二已裁):
   - 四之一 兩版都剖不出時,「改到本體」怎麼判。甲:當成改到、擋(偏嚴);乙:當成沒改到、只報(偏鬆);丙:用語法樹裡仍認得出的方法範圍判(工作三十六發現錯誤節點會被吞進前一支方法的本體,範圍不準)。**代裁(編排者依使用者「無人值守，你代簽」授權代裁,2026-12-06,待使用者複核):甲,當成改到、擋。理由:這個 repo 偏好機械擋,誤擋有 `lint-waive` 逃生口且留痕;乙會讓整支剖不出的改動全部漏網;丙範圍不準(工作三十六實測)。**已改範圍 8、S35、預期值表。
   - 四之二 **已裁(2026-12-06):太大(`cs_too_large`)、讀不出(`cs_unreadable`)的檔只報不擋**,附 `REVISIT:2027-03-05` 看實際觸發次數。理由:讀不出就判不出改到哪,跟剖不出的折衷條件接不上,硬擋只會逼人放行。照 Kotlin 擋、比照剖不出兩種不做,理由寫在〈不做〉。
5. **已裁(2026-12-06):整檔刪除只有乙照列加註,甲照舊不列。** 乙在樣本裡放掉 3 支真刪除(無理由 1、重複 1、專案撤掉 1),所以乙命中照列提醒、加註「對應正式碼同次刪除」並帶 `filter: "B"`,不藏;甲(同次新增同名測試方法過半,內容搬走)命中照舊不列。原本的 `notes_filtered` 拿掉。照裁定寫進範圍 7、S20、S21。
6. **規則放哪。** 這份新開 `configs/ast-grep/csharp-test-guard/`。另一個選法是樣式直接寫在 `scripts/lumos`,少一個目錄,但第三版乙那種跳脫錯誤更容易再犯。**代裁(編排者依使用者「無人值守，你代簽」授權代裁,2026-12-06,待使用者複核):照現在寫法,新開 `configs/ast-grep/csharp-test-guard/`。理由:跟 C# 選擇點規則包同一個做法(規則與樣本分目錄、有自檢),避免樣式寫在程式裡的跳脫錯誤再犯。**
7. **綁定測試:使用者自帶 `--logger "console;…"` 會誤擋。** 這份只在說明文字點名。退路是「沒有結果檔、而且認得出不是新測試平台時退回看文字」,但那會把中文語系誤判帶回來。**代裁(編排者依使用者「無人值守，你代簽」授權代裁,2026-12-06,待使用者複核):照現在寫法,只在說明文字點名,不做退回看文字。理由:退回會把中文語系誤判帶回來。**
8. **總路線第 3 層原本還有四樣沒放進來:** 專案檔判定、風險分級認 C# 測試路徑(從第 1 層移來,依賴專案檔判定)、測試品質收證吃結果檔、測試範本。這份照裁定只做比對與綁定測試;那四樣要另開計劃還是從第 3 層拿掉,要裁。**代裁(編排者依使用者「無人值守，你代簽」授權代裁,2026-12-06,待使用者複核):另開計劃,不從第 3 層拿掉。理由:風險分級認 C# 測試路徑依賴專案檔判定(總路線第 1 層校正那條已寫明要看專案檔內容);這份只做比對與綁定測試已經很大。**已在〈不做〉寫明,並加一行 `REVISIT`(綁這份計劃完成與 2027-03-31)。總路線那邊這次不改。
9. **只提醒的方向。** 這個 repo 一向偏好機械擋。七類先只提醒是因為準度不到(第七類是裁定降下來的)(7/20、11/20、10/20、0/3);每類都排了到期日與升級門檻,但門檻(八成、三成)是我定的,沒有依據。**代裁(編排者依使用者「無人值守，你代簽」授權代裁,2026-12-06,待使用者複核):照現在寫法只提醒;門檻明寫是設計者定、沒有依據,到期重看時以實際觸發資料重定。**已在〈只提醒的類別到期重看〉與〈依據來源〉的門檻列註明。
10. **第三版丙沒在 xunit 上重跑。** 上線前要不要先在私有 xunit 語料重跑一次丙版(唯讀),看 20 筆有沒有變;期望值收窄在 xunit 上也還沒量,可以一起跑。**代裁(編排者依使用者「無人值守，你代簽」授權代裁,2026-12-06,待使用者複核):甲,上線前在私有 xunit 語料唯讀重跑一次丙版與期望值收窄。理由:丙版與收窄都只在 NUnit、MSTest 語料量過,xunit 是第三個框架;唯讀不建置不改語料,成本低。**已改成範圍 12、條款 S37(人工量測);20 筆判讀有變或收窄後真的漏就回頭改計劃。
11. **綁定測試的存在性檢查只認 xunit。** 綁定測試閘真跑之前用 `TEST_METHOD_RE` 查綁的名字,它只認 `[Fact]`/`[Theory]`/`[SkippableFact]`,NUnit 的 `[Test]`、MSTest 的 `[TestMethod]` 會判懸空(合約寫明懸空就擋),S29 對這兩個框架照現狀過不了;專案可自己設 `test.method_regex` 繞過。甲:範圍 10 加一條,讓這條正則也認 NUnit `[Test]`/`[TestCase]`、MSTest `[TestMethod]`/`[DataTestMethod]`(附收不到假測試的反例);乙:S29 改成 xunit 方案綁存在的判綠,NUnit、MSTest 只驗結果檔讀法(手造方案或直接餵結果檔),存在性檢查另案。**代裁(編排者依使用者「無人值守，你代簽」授權代裁,2026-12-06,待使用者複核):甲,範圍 10 加一條讓 `TEST_METHOD_RE` 也認 NUnit `[Test]`/`[TestCase]`、MSTest `[TestMethod]`/`[DataTestMethod]`,附收不到假測試的反例。理由:乙會讓 NUnit、MSTest 專案綁的測試一律懸空被擋。**已改範圍 10、S29 預期值、新增 S38、〈實務隱患〉。

## 審計修正紀錄

### 開審前預讀第三次折回(2026-12-06)

- **摘要:** 預讀報告 23 條,折了 19 條(未定義的詞 2、壞引用 2、範圍自相矛盾 9、機械宣稱 6),全部改稿;動到核心裁定的 4 條(1-1、3-1、3-10、4-7)一個字沒動,留給設計審首輪升成正式發現。
- **「可能」的先查再改:** 1-2(工作十九跑的確是 `tools/orig/cs_tg_v2.py`)、1-3(工作三十六報告寫明兩個母數的口徑)、3-4(條款字面會跟本稿自己新增的提醒打架)、3-6(13/13 是無條件跳過屬性那 13 筆,沒照報告改成 16/16)、3-9(選擇點逐檔單支失敗只標那支;二選一取歸 `cs_parse_error`:會照「改到本體才擋」判、偏嚴,而且原因代碼仍是三個、改動最小)、3-11(丙版原型 `single` 只對新測試與既有測試「這次才出現的」單版問題報)。
- **新增條款:** S36(紅燈版不收 `.cs`)。改到字面的條款:S1、S15、S24、S26、S28、S31(範圍標記 9→1);預期值表同步加 S1、S24、S26、S36 各一列,改 S2、S7、S11、S28 的輸入或預期。條款編號沒重排。
- **第 4 類(機械宣稱),各自讀過選擇點那批程式確認:**
  - 4-1 改之前:現況寫「沒有 C# 規則包,規則包樣本只認 `.kt`、`.kts`」,範圍 2 要「樣本樣式加收 `.cs`」。→ 改之後:現況寫主線沒有、選擇點那批已有 `csharp-choice`(`_CS_CHOICE_CFG_REL`)、比對用的沒有,`_RULEPACK_SAMPLE_RE` 已由語言表衍生、含 `.cs`;範圍 2 改成不用再改樣式、只確認 C# 分流有套到樣本排除;〈現況〉標題註明實作疊在選擇點那批之上。
  - 4-2 改之前:〈不做〉「不讓方法名非 ASCII 開頭的測試能綁,另案」。→ 改之後:「不另做」,選擇點那批的 `TEST_METHOD_RE` 方法名那段已認非 ASCII 開頭。
  - 4-3 改之前:範圍 10「單一結果檔上限 64MB;壞檔只計數不當掉」,PRIOR-ART 沒提同 repo 已有的讀法。→ 改之後:上限沿用 `_choice_trx_read`(`_CHOICE_MERGE_FILE_MAX` 8MB、`_CHOICE_MERGE_TOTAL_MAX` 64MB、拒收 DTD、深度與筆數上限),壞檔與超限的當作沒有、碰到上限要講是上限;PRIOR-ART 補這一樣;範圍 8 註明嚴格解碼借語言表的 `strict_utf8`;現況表加一列。
  - 4-4 改之前:只處理路徑分流與 `_unseen_files` 兩個讀者。→ 改之後:範圍 1 加 `_tg_rb_entry` 改收 `.kt`、`.java`(另開常數)、C# 紅燈版列進〈不做〉、加 S36。
  - 4-5 改之前:範圍 9 只改 `_unseen_guard_lines` 那一句。→ 改之後:範圍 9 加推送放行小結作弊比對那一格(`_codeloop_unseen_step` 的 guard)併入 C# 自己的沒檢查到的檔、沒宣告測試平台也照樣輸出;S26 擴寫並加預期值一列。
  - 4-6 改之前:RETIRE-IF 拿「治理帳裡同指紋的 `lint-waive` 紀錄」算放行比例。→ 改之後:拿 `.lumos/lint-waivers.json`(`_LINT_NEW_WAIVERS_REL`)裡同指紋的放行紀錄算;治理帳的放行事件(`cmd_lint_waive` 寫的 waived)只有選擇點放行才帶指紋。
- **留給設計審首輪的:** 1-1(〈要人裁〉五 `notes_filtered` 的字面)、3-1(檔名不是 UTF-8 的 `tq/unreadable` 跟提前分流、四之二已裁的衝突)、3-10(放掉真刪除 3 支在甲乙之間怎麼歸因)、4-7(`CollectionAssert.Contains` 的期望值位置)。

### 設計審前機械排乾(2026-12-06)

- refcheck:改 1 處。`configs/ast-grep/csharp-test-guard/` 與它底下的 `samples/` 兩個路徑還不存在、是這份要新建的,在範圍 2 第一點補「(新增)」(`samples/` 原本只出現在範圍 1 第 7 點、條款 S1 與預期值表,那一帶靠近核心裁定,所以改在範圍 2 補寫一次)。
- prose-lint:0 處要改(沒掃到模糊措辭)。
- pitfalls --check:命中的三個風險類〈實務隱患〉原本就各有一行已排除(本節第一到三行),理由具體,沒改;第四類原本就寫明不排除。通用反問補 2 行:併發、資源(效能原本就有)。

### 設計審前代裁(2026-12-06)

全部是編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核;〈要人裁〉各項已寫明選項與理由。

- 一:作業系統平台符號算目標框架符號,一起降成提醒。改範圍 5、S34、預期值表(`#if WINDOWS` 一列改成提醒、`#if DEBUG` 另列)、〈依據來源〉加一列、`tq/not-run-tfm` 的到期重看。
- 二:斷言函式庫期望值位置照丙(現在的寫法),正文不動;加到期重看一行量樣本外多報(2027-03-05)。
- 三:`Skip.If(false)` 照丙版都報,正文不動。
- 四之一:兩版都剖不出當成改到、擋。改範圍 8、S35、預期值表、〈實務隱患〉誤擋一行、〈依據來源〉加一列。
- 五:早先已裁,不動。
- 六:規則包照現在寫法新開 `configs/ast-grep/csharp-test-guard/`,正文不動。
- 七:自帶 `--logger` 只在說明文字點名,不做退回看文字,正文不動。
- 八:總路線第 3 層另外四樣另開計劃、不拿掉。改〈不做〉四條,加一行綁事件的回頭條件(2027-03-31);總路線那邊這次不改。
- 九:只提醒的方向與門檻照舊,明寫門檻是設計者定、沒有依據,到期重看時以實際觸發資料重定。改〈只提醒的類別到期重看〉與〈依據來源〉門檻列。
- 十:上線前在私有 xunit 語料唯讀重跑丙版與期望值收窄。新增範圍 12、條款 S37(人工量測)、預期值表、〈依據來源〉一列,改〈對不上〉最後一條。
- 十一:`TEST_METHOD_RE` 也認 NUnit、MSTest 的測試屬性。改範圍 10 加一條(附反例)、新增條款 S38、改 S29 預期值與〈實務隱患〉一行、〈依據來源〉加一列。
- 未動:〈實務隱患〉併發那一行(比對寫的暫存檔也要每次專用一個暫存夾),留給設計審席位判。
