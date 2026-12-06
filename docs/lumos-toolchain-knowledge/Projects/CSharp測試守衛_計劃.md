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
  - Systems/csharp規則包
related:
  - "[[Projects/CSharp後端平移總路線_計劃]]"
  - "[[Projects/CSharp誠實層_沒檢查要講_計劃]]"
  - "[[Projects/Android測試防竄改檢查_計劃]]"
  - "[[Projects/test-guard補敷衍寫法規則_計劃]]"
  - "[[Projects/消費專案接入靜默失效_計劃]]"
---
# CSharp測試守衛_計劃

(第 3 層定稿草稿。`lands_in` 第三項 `Systems/csharp規則包` 是 [[Projects/CSharp選擇點回指_計劃]] 那批程式帶進來的那一篇(照 Kotlin 一篇 `kotlin規則包` 管兩個規則包的做法,這份的比對規則包說明併進去,不另開),那批合進主線後就在;前兩篇存在。這份以那批先合進主線為前提,見〈落地順序〉。)

## 摘要

- **做兩件事。** 一、推送前的測試防竄改比對(`lumos test-guard`)開始認 C# 測試檔。二、C# 綁定測試「有沒有真的跑過」改讀結果檔(沿用選擇點那批的跑法與比對),同時拿掉內建指令尾巴的 `TreatNoTestsAsError`。
- **前提:** 選擇點那批([[Projects/CSharp選擇點回指_計劃]] 的程式)先合進主線;依賴項與回頭條件見〈落地順序〉。
- **擋三類**(進候選,專案把新增告警閘設成會擋時就擋,放行照既有的 `lumos lint-waive`):期望值字面值被改(只看期望值位置的引數,位置逐個 API 寫死)、無條件跳過(判法照第三版丙原型,三條正則逐字寫在範圍 4;類別層級的 `[Ignore]`、`[Explicit]` 也算)、測試沒被執行(同一支多個理由併成一筆;只因目標框架或作業系統平台符號的 `#if` 包住的改列提醒;抽象類別與 `partial` 類別不套 `[TestClass]` 與 public 兩個理由;方法不是 public 與 `async void` 只對 MSTest 判)。
- **只提醒七類**(新的提醒清單,不影響結束碼、不用放行,每類各附一行到期重看的 REVISIT):整檔刪除(內容搬走的不列;對應正式碼同次刪除的照列,只加註原因)、斷言被弱化、沒有斷言、資料列內容被改、條件式跳過、檔內支數淨減少、只因目標框架(含作業系統平台符號)`#if` 包住而沒執行。
- **剖不出的檔一定報「這支沒檢查到」**,帶原因代碼(五個,kebab 寫法),不靜默;剖不出而且這次改到的才擋(「改到」是範圍 8 的單一規則),其餘只報。C# 掃描階段的逾時、輸出或記憶體超限另歸 `cs-scan-timeout`、沒裝 ast-grep 歸 `cs-no-tool`,都只報不擋;git 給不出逐行差異(二進位)時當成改到。
- **誠實層對 `.cs` 正式碼照舊唸「沒比過」**:這份只比 C# 測試檔,正式碼不比;誠實層對 `.cs` 只扣「這次比對回報比過的檔」,沒有閘結果時 `.cs` 照舊唸沒比過。
- **依據:** 開源六專案 650 筆歷史回放的人工判讀(工作三十六)、九專案 2,690 支被刪測試檔的整檔刪除規則量測(工作三十五)、私有 xunit 語料 113 個提交(工作二十二)、三框架認得率(工作十九)、綁定測試的 18 種情況 88 份結果檔(工作十、十三、十七)。每個數字的樣本大小與限制在〈依據來源〉;工作十、十三、十九、二十二的原始資料夾已不在,那幾列依據不可重驗(卷證只存了工作十七、三十五、三十六與五十一的部分檔)。
- **拿不準的(都列在〈要人裁〉):** 上級 2026-12-06 已裁的六件(目標框架 `#if` 降提醒、期望值收窄、無條件跳過用丙版、剖不出改到本體才擋、整檔刪除乙照列加註而甲不列、太大與讀不出只報不擋)照裁定寫,〈要人裁〉標「已裁」;其餘各項(作業系統平台符號算目標框架符號、斷言函式庫期望值位置照丙、`Skip.If(false)` 都報、兩版都剖不出當成改到而擋、規則包放新目錄、自帶 console 記錄器只點名、總路線第 3 層另外四樣另開計劃、提醒門檻照舊、上線前在私有 xunit 唯讀重跑丙版與收窄、存在性檢查也認 NUnit 與 MSTest)由編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核;判讀抽樣每類至多 20 筆,比例只能當量級看。
- **設計審 r1 另代裁七件**(都是編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核,列在〈要人裁〉十二到十八):綁定測試沿用選擇點那批的比對、同名跨類別要全部執行過;結果檔超過上限判沒證據、不退回看主控台文字;逾時與輸出超限只報不擋、沒有逐行差異當成改到;抽象類別不套兩個理由;期望值位置逐個 API 列表、依 `using` 判框架、判不出兩個位置都算;規則包說明併進 `Systems/csharp規則包`、以選擇點那批先合進主線為前提;`TEST_METHOD_RE` 擴充在綁定測試那一半退回時保留。
- **設計審 r2 另代裁九件**(都是編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核,列在〈要人裁〉十九到二十七):篩 C# 測試檔改成直接取兩版位元組用 Python 正則判、`git grep` 只留給找自訂屬性宣告檔;C# 掃描另設截止(剩餘時間的六成)與單檔 30 秒上限;「改到」改成一條規則;誠實層只扣比過的檔;原因代碼改 kebab 五個、全部只報不擋;`_tg_analyze` 保留兩元組、另加 `_tg_analyze_full`;新測試一出生就包在非目標框架 `#if` 裡也擋;RETIRE-IF 加最小樣本;規則包自檢用專用測試、規則代號 `tg-` 開頭。

## 白話

推送前有一道「測試有沒有被偷改弱」的比對,像校對員拿新舊兩版考卷對照:答案被改了嗎、題目被劃掉了嗎、整張考卷不見了嗎。這道比對現在只看得懂 Kotlin 與 Java,C# 的測試檔它直接略過,只在旁邊講一句「沒比過」。

這份計劃教它看 C#。看得準的三種改法直接擋下,看不準的七種只提醒不擋,等三個月後拿實際資料再決定升級或拿掉。看不懂的檔案要明講「這支沒檢查到」,不能裝作看過;看不懂又改到測試本體的才擋。

另外順手修一件相關的事:lumos 替 C# 跑「合約綁的那支測試」時,現在靠看螢幕上的文字判斷有沒有跑到,方案裡有多個測試專案時會誤判成失敗。改成讀 dotnet 自己寫的成績單檔(結果檔)。

## 為什麼

- **C# 測試檔現在完全沒比。** 主線的 `_TG_SRC_EXTS` 只有 `.kt` 與 `.java`;專案宣告了測試平台時,改到 `.cs`(測試檔或正式碼)`_unseen_guard_lines` 只印「改到 N 支 .cs 測試檔、M 支 .cs 正式碼,作弊比對只看 Kotlin/Java,沒比過它們」,沒宣告就什麼都不印。AI 改 C# 測試讓它變綠,這道閘看不到。
- **不能把九類全部擋。** 工作三十六的人工判讀:斷言被弱化讀 20 筆只有 7 筆是真的,沒有斷言讀 20 筆 11 筆是真的,測試不見讀 20 筆 10 筆是真的。這種準度擋下來,人只會習慣性放行。
- **不能用文字比對。** 工作八的正則原型 16 個弱化案例只抓到 5 個、還抓錯方法名。C# 的屬性、巢狀類別、字串插值要語法樹才切得準。
- **剖不出的不能靜默。** 工作三十六的漏報 5 筆裡有 3 筆是整支檔剖不出;工作三十五有 1 支真的整檔刪除因為剖不出而完全沒報。
- **綁定測試的尾巴會假紅。** `TreatNoTestsAsError` 在多測試專案的方案裡,只要有一個專案對不到篩選就整個回 1,綁的那支明明通過(工作十實測)。只拿掉尾巴、又遇到不理篩選照印 Passed 的新測試平台會假綠(舊測試平台對不到時沒有 Passed 行,不會),所以拿尾巴與讀結果檔必須同一個提交。

PRIOR-ART: 同 repo 沿用三樣——Kotlin 版比對的骨架([[Systems/test-guard]] 的改動清單、分岔點起算、候選指紋、接新增告警閘、放行)、選擇點那一套 ast-grep 跑法([[Systems/規格閘]] 的整批掃、失敗退回逐檔,連同工具路徑解析、輸出上限、常駐記憶體看門、暫存夾收尾,共用不另寫)、綁定測試閘「跑過的證據」那一層([[Systems/bound-tests-gate]]);讀結果檔整套沿用選擇點 C# 跑法([[Projects/CSharp選擇點回指_計劃]] 那批:語言表的 `run_env`、`_choice_trx_read`、`_choice_cs_bound_hit`、`_choice_cs_no_result`,上限、DTD 拒收、筆數上限都照它,不另訂數字;那批是照微軟 dotnet test 與 TRX 記錄器文件寫的);世界解是三個測試框架各自的 Roslyn 分析器(xunit 的 xUnit1004 跳過、MSTest 的 MSTEST0003 方法形狀、NUnit 分析器)與 dotnet 自帶的 trx 結果檔記錄器,分析器都只看單一版本,「比兩版抓測試被改弱」的現成 .NET 工具前稿上網查過沒找到,所以比對自己做、切法借 ast-grep、結果檔借 dotnet。

RETIRE-IF: 上線滿 12 週後,C# 擋下的候選被放行的比例超過八成、而且七類提醒在同期抽讀沒有任何一筆促成後續提交改回測試,就照〈回退〉比對那一半的逐項清單把 C# 這一段整個撤回;量法是到期那天對接上的 C# 專案這 12 週的每個推送範圍重跑 `lumos test-guard --json`,數 `candidates` 與 `notes` 各類筆數,再對每類提醒抽至多 20 筆看後續提交有沒有動到那支測試。推送範圍從擋下事件的 `range_start`、`range_end` 取,不事後重算。放行比例的資料來源三樣一起算(範圍 9):新增告警閘對 C# 候選每次擋下記的一筆治理帳事件(`_gate_event` 的 `extra` 帶 `rule`、`fp`、`range_start`、`range_end`)、放行檔 `.lumos/lint-waivers.json` 裡跟候選同指紋的放行紀錄(治理帳的放行事件不帶指紋,只有選擇點放行才帶)、之後同指紋不再出現(修掉;`tq/unparsable` 例外,以「之後同路徑不再出現 `tq/unparsable`」判,因為它的指紋帶新版物件、每改一次就變);被擋下的分成「放行」「修掉」兩種,放行比例是放行除以兩者合計。**所有筆數與比例一律按 `fp` 去重**:同一候選在 pre-push、`--keep-going`、`code-loop pass` 多記的不重算。**最小樣本:** 去重後擋下至少 20 筆、而且來自至少 2 個專案才判;不足或分母為 0 → 這次不判、延到下一個到期日(20 筆與 2 個專案是設計者定、沒有量測依據)。block 與 warn 的專案分開算(warn 專案不會被擋,沒有放行可數)。這些只在消費專案自己的治理帳與放行檔量得到,工具鏈 repo 看不到,量的人在 Verification 筆記列出量了哪幾個專案。綁定測試那一半另有自己的退場條件(〈回退〉綁定測試那一半)。

REVISIT:[when-file:configs/ast-grep/csharp-test-guard/sgconfig.yml][by:2027-06-30] 比對那一半落地那次推送把這行改成「上線日加 12 週」的帶日期 REVISIT,到期由人評估上面 RETIRE-IF 整體(門檻、最小樣本、量法)還合不合用,不合用就改寫或撤掉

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
| 讀 C# 結果檔 | 選擇點那批已有 `_choice_trx_read`:讀資料夾底下所有 `.trx`,單檔上限 `_CHOICE_MERGE_FILE_MAX`(8MB)、合計上限 `_CHOICE_MERGE_TOTAL_MAX`(64MB),拒收 DTD、有巢狀深度與結果筆數上限,壞檔與超限的當作沒有、碰到的上限記在回傳的 `limits`;命中判法 `_choice_cs_bound_hit`(綁定名可帶類別段或命名空間,由 `_test_ref_method` 切出方法段)、沒結果的說明 `_choice_cs_no_result`(對到兩個以上同名類別時要全部執行過才算);語言表 C# 那列(`_CHOICE_LANGS`)的 `run_env` 已帶 `VSTestLogger=trx`、`VSTestResultsDirectory`,經 `_kill_run` 的 `extra_env` 只給子程序;`strict_utf8` 是嚴格解碼 | 讀碼(選擇點那批) |
| C# 綁定測試指令 | `dotnet test --filter FullyQualifiedName~{method} -- RunConfiguration.TreatNoTestsAsError=true` | 讀碼 |
| C# 跑過的證據 | 主控台文字 `Passed:\s*[1-9]`(`_RAN_EVIDENCE["csharp-xunit"]` 的 `re`);讀者 `_ran_evidence_check`、`_ran_evidence_re`(綁定測試跑法拿它當保尾巴的樣式);決定跳不跳過濾冒煙測試的是 `_bound_tests_check`(靠這一列在不在;`cmd_bound_tests` 與 `_codeloop_guard_verdict` 都經它);`_run_bound_tests` 的呼叫端只有規格閘判斷(`_spec_gate_judge_items`)與 `_bound_tests_check`,`guard kill` 走 `_kill_run`、不經它 | 讀碼;設計審 r1 編排者 grep 重現;設計審 r2 改稿代理讀碼更正讀者清單 |
| 選擇點那批的掃描器 | `_choice_scan_parse` 的規則代號分桶綁死選擇點前綴(其餘代號判表壞)、只讀 `metaVariables.single`;`_choice_scan_one` 回傳碼不是 0 或 1 先丟例外、輸出上限檢查在後;`_choice_scan_each` 每支拿整個剩餘時間、失敗原因是自由文字;規則包設定由 `_choice_pack_cfg` 從語言表取 | 讀碼(選擇點那批);設計審 r2 編排者重現 |
| 比對逾時 | `_tg_analyze` 與 `_tg_test_rules` 過了截止時間就丟 `TimeoutError`(「比對工具超過截止時間」),閘記成沒跑完 | 讀碼;設計審 r2 編排者 grep 重現 |
| 新增告警閘的事件 | `_codeloop_lint_new_step` 經 `_gate_event_or_warn` 只記 `(kind, note)`,note 截 120 字,帶不出規則與指紋;`_gate_event` 本身有 `extra` 參數 | 讀碼;設計審 r2 編排者 grep 重現 |
| 工作十三的補丁 | 補丁已遺失,沒存進卷證;在選擇點那批之上沒驗過。範圍 10 用到的行為已逐條寫進正文,不再照補丁 | 設計審 r1 編排者查卷證與暫存區 2026-12-06 |

沿用不動的:起訖兩版的取法、候選指紋、放行指令、比對出錯就記成沒跑完、讀檔上限(`_TG_MAX_BYTES`、`_TG_MAX_LINES`、`_TG_MAX_TOTAL`)、本體簽名配改名。C# 只換「怎麼切出測試方法、斷言、跳過與資料列」這一段,並新增提醒清單;另外 `.cs` 要在路徑分流之前先分出來(見範圍 1),而且只把含測試屬性字樣的 `.cs` 內容讀進來(正式碼 `.cs` 只用檔名,不占 `_TG_MAX_TOTAL`)。

## 範圍

1. **認 C# 測試檔與切法。**
   - `.cs` 加進比對的副檔名;副檔名大小寫不分(`Foo.CS` 照比),`_tg_kind` 的 C# 判法與 `_unseen_files` 一致用小寫比(照 `_testmap_ext`)。是不是測試檔看內容:新舊兩版任一邊切得出至少一支測試方法就算,不看路徑、不看專案檔;兩版都剖不出時,第 3 步的 Python 正則判得出測試屬性就當測試檔處理(進 `unseen`、整檔刪除照報)。
   - 先用 Python 正則判有無測試屬性(兩版都沒有的 `.cs` 不送去剖),再用 ast-grep 切。
   - **測試屬性的基本清單**(跟範圍 10 的 `TEST_METHOD_RE` 擴充是同一份):官方屬性名整個相等——`Fact`、`Theory`、`SkippableFact`、`Test`、`TestCase`、`TestCaseSource`(單獨出現也算,NUnit 如此)、`TestMethod`、`DataTestMethod`——加上名字以 `Fact`、`Theory` 結尾的(例 `WindowsFact`);可帶 `Attribute` 尾與命名空間前綴(例 `NUnit.Framework.Test`)。名字只是含 `TestMethod` 的不算。**差異:** 比對這邊另加第 1 步從被比那一版找到的自訂屬性;綁定測試的存在性檢查(範圍 10)不認自訂屬性。
   - **自訂測試屬性從被比的那一版找**:在起點與終點各自那一版的 `.cs` 裡找「類別繼承上述屬性」的宣告,各用各的清單。不拿現在分支頭的清單去比舊版。
   - **讀檔順序**(先後固定):
     1. **找自訂屬性宣告檔:** 在起訖兩版各跑一次 `git grep -z -l -E '<樣式>' <版本> -- '*.cs'`,樣式寫死成 POSIX 字元類(不用 `\b`、`\s`,git grep 的 `-E` 不認它們、比不中也不報錯),比「繼承自測試屬性」的那一段(冒號接基底型別),全文:`:[[:space:]]*([[:alnum:]_]+\.)*[[:alnum:]_]*(Fact|Theory|Test|TestCase|TestCaseSource|TestMethod|DataTestMethod)(Attribute)?([^[:alnum:]_]|$)`;`-z` 讓非 ASCII 檔名照原字輸出、不被跳脫成引號八進位。回傳碼 0、1 算掃完,≥2 當比對出錯。樣式只比冒號那一段,所以**跨行宣告**(`class X⏎ : FactAttribute`)的檔也會命中;命中檔再用 Python 正則跨行確認是類別宣告、取出屬性名。**多層繼承:** 用找到的新屬性名再找一輪,最多三層;第四層以上不追(已知限制,見下面的 REVISIT)。
     2. **取兩版位元組:** 改動清單裡的 `.cs`(`_tg_changes` 已給原字檔名)用 `git cat-file --batch` 取兩版位元組,受 `_TG_MAX_BYTES`、`_TG_MAX_TOTAL` 限(C# 讀取量併進 `_tg_analyze` 同一個 `consumed`,共用 `_TG_MAX_TOTAL`)。有 BOM 以外的 UTF-16/32 特徵或含 NUL → `cs-unreadable`(子類 `encoding`)。第 1 步讀宣告檔同樣受 `_TG_MAX_BYTES` 與 `_TG_MAX_TOTAL` 限,超過的宣告檔略過,在 `--json` 的 `stats` 記數。
     3. **判有無測試屬性:** 用嚴格解碼解開後,以 Python 正則判有無測試屬性(基本清單加第 1 步找到的自訂屬性);沒有的不送去剖。
   - **自檢:** 樣本裡含 `[Fact]` 的 `.cs` 必須被第 3 步判成測試檔;自訂屬性宣告樣本(單行、跨行、兩層繼承)必須被第 1 步找到(S48)。
   - 識別名是「類別路徑.方法名(參數型別清單正規化)」,巢狀類別帶外層名,類別路徑含命名空間(同檔不同命名空間的同名類別不相撞);多載各自一個識別名;同一支檔在 `#if`/`#else` 兩邊各有一份同名同參數的,加第幾份的序號。**參數型別正規化:** 型別文字去空白、去 `global::`;不做 `int`↔`System.Int32` 對映;`ref`/`out`/`in`/`params` 與可空 `?` 保留;預設值去掉。外層路徑超過 `_TG_MAX_PATH_CHARS` 時照 Kotlin 換成前段加摘要;單行超過 `_TG_MAX_LINE_CHARS` 照 Kotlin 抹掉再比,但那支檔另列 `unseen` 帶 `cs-too-large`(子類 `line`),只報不擋(範圍 8)。

REVISIT:[when-file:configs/ast-grep/csharp-test-guard/sgconfig.yml][by:2027-06-30] 比對那一半落地後,數自訂測試屬性繼承第四層以上(第 1 步只追三層)在接上的專案出現幾次;有就開計劃把層數改成追到不再有新名字
   - **`.cs` 在 `_tg_kinds` 之前就分流**:不走 `_rg_is_test_path` 與寫死 `kt|java` 的路徑判斷、不送 `_tg_main_cands`(那是 Kotlin 的正式碼偵測);太大或讀不出時不出 Kotlin 那套 `tq/too-large`、`tq/unreadable` 候選,改照範圍 8;檔名不是 UTF-8 或含換行的 `.cs` 也在這裡剔出,直接列 `unseen`(範圍 8),不送 `_tg_read`。現有分流只看路徑,光把 `.cs` 加進 `_TG_SRC_EXTS` 會讓 `.cs` 走進 Kotlin 那條路。
   - **改名成非 `.cs`:** 舊路徑是 C# 測試檔、新路徑副檔名不是 `.cs`(例 `FooTests.cs` → `FooTests.cs.disabled`)→ 當成整檔刪除,走 `tq/file-removed` 與甲乙規則(範圍 7;S49)。
   - **`.cs` 正式碼不比**:不送 `_tg_main_cands`(Kotlin 唯一的正式碼規則 `tq/test-env-sniff`),C# 這份也不做正式碼規則。所以誠實層的「已認得」對 `.cs` 只算「這次比對回報比過的檔」:`.cs` 進 `_TG_SRC_EXTS` 之後,`_unseen_files` 那兩處把 `.cs` 一律當已認得扣掉的讀法,改成只扣 `_lint_new_guard` 結果帶回的比過清單裡的 `.cs`;誠實層不自己用路徑或內容判測試檔,`.cs` 正式碼照舊唸「沒比過」(範圍 9)。
   - C# 分流前先套 `_RULEPACK_SAMPLE_RE`,命中的不比(`configs/ast-grep/csharp-test-guard/samples/` 底下故意寫壞的 `.cs` 不進 `candidates`、`notes`、`unseen`);排除規則包樣本原本寫在 `_tg_kind` 裡,`.cs` 提前分流就走不到那裡。
   - `_TG_SRC_EXTS` 另一個讀者 `_tg_rb_entry`(規格閘紅燈版那一段)的路徑檢查改成只收 `.kt`、`.java`(另開一個常數,不跟 `_TG_SRC_EXTS` 共用),不然 `.cs` 的紅燈版會被收下、拿 Kotlin 的 `_tg_functions` 去切;C# 紅燈版這份不做(見〈不做〉)。這會推翻兩支既有測試釘住的行為(`t_honest_tg_rb_entry_reads_src_exts` 釘 `_tg_rb_entry` 讀 `_TG_SRC_EXTS`、`t_honest_test_guard_names_unseen_cs` 釘誠實層對 `.cs` 的唸法),實作時兩支一起改,見〈舊否決比對〉;改測試檔要先簽名(`lumos anchor approve`)。
2. **規則包與樣式自檢。**
   - 新開 `configs/ast-grep/csharp-test-guard/`(新增),只放「怎麼切」的樣式與樣本檔(樣本放 `configs/ast-grep/csharp-test-guard/samples/`(新增));「怎麼判」留在 `scripts/lumos` 一個地方。目錄照鄰居 `csharp-choice` 放 `configs/ast-grep/csharp-test-guard/sgconfig.yml`(新增,`ruleDirs` 指規則目錄),規則代號一律 `tg-` 開頭;樣本行尾標記照 `csharp-choice/samples` 的格式(`// HIT tg-…`、`// MISS tg-…`)。自檢用專用測試讀這些標記,不掛 `check.py --choice-pack`(它綁選擇點型錄,這份沒有型錄;代裁,見〈要人裁〉二十七)。
   - 規則包樣本的檔名樣式不用再改:選擇點那批已讓 `_RULEPACK_SAMPLE_RE` 由語言表衍生、含 `.cs`;這份只確認 C# 分流有套到樣本排除(見範圍 1)。
   - **每條樣式至少一個正例真的比得中**,寫成一支測試;判讀程式裡的每條正則(跳過屬性名、跳過引數名、跳過呼叫名)同樣每條至少一個正例。
   - 整批掃、失敗退回逐檔、結束碼 0 與 1 算掃完,照選擇點那一套;**工具不在也照它**(選擇點那批「沒裝只提醒」):沒裝 ast-grep 歸 `cs-no-tool`、只報不擋(範圍 8;代裁,見〈要人裁〉二十三)。
   - **掃描器共用選擇點那批的,不另寫第二份。** 逐函式要改的:
     - `_choice_scan_parse`:規則代號分桶改由呼叫端傳入(選擇點傳型錄前綴,這份傳 `tg-` 前綴與語法錯誤規則);同時收 `metaVariables.multi`(範圍 3 取引數清單要用)。不認得的代號照舊判表壞(對這份的規則包來說就是規則包壞,比對出錯)。
     - `_choice_scan_one`、`_choice_scan_each`:失敗改回結構化原因 `(種類, 文字)`,種類固定五個:`timeout`(單檔或總時限)、`signal`(回傳碼小於 0,例如 SIGXFSZ 的 -25)、`output`(輸出超過讀取上限)、`rss`(常駐記憶體超過)、`rc`(回傳碼 ≥2)。判讀依種類分流:`rc` → `cs-parse-error`;其餘 → `cs-scan-timeout`(資源與時限,子類照範圍 8)。不解析中文文字。
     - `_choice_pack_cfg`:改成收規則包名(選擇點傳 `csharp-choice`、這份傳 `csharp-test-guard`);暫存前綴改由參數給,這份沿用既有殘骸清理認得的前綴(見下面〈暫存與中斷〉),不另開新的暫存前綴。
     - 結果夾整套借 `_ChoiceCsRun.run`(建夾、把 `run_env` 的空值填成夾路徑、`_kill_run`、讀、`finally` 刪),不另寫。
     - 嚴格解碼用 `_choice_decode`(去 BOM、嚴格 UTF-8、統一換行);換行統一後行號仍以 git 的行為準(`\r\n` 換成 `\n` 不增減行數)。git 判二進位用 `_choice_binary_changed`,但政策不同:選擇點那批遇二進位是另一套處理,這份當成改到(範圍 8),是代裁十四的刻意差異。
     - 一起沿用工具路徑解析 `_lint_wt_resolve_tool`、`_choice_sg_run`、輸出上限 `_LINT_SARIF_MAX_BYTES`、常駐記憶體看門 `_choice_sg_rss` 與 `_CHOICE_SG_RSS_MAX`、暫存夾登記 `_LINT_WT_REG` 與 SIGTERM 收尾。
   - **時限:** C# 掃描另設自己的截止:開始掃描時取比對剩餘時間的六成(整批最多占這六成的一半,同 `_CHOICE_BATCH_SHARE`,剩下給逐檔),其餘四成留給後處理(增刪行比對、提醒判讀、整檔刪除規則、紅燈版)。每支檔另設單檔上限 30 秒(取它與掃描剩餘時間的較小者)。六成與 30 秒是設計者定、沒有量測依據(代裁,見〈要人裁〉二十;回頭條件見〈只提醒的類別到期重看〉逾時那一行)。推送路徑的剩餘時間從新增告警閘的截止時間(`budget_sec` 算出的那個)算;`lumos test-guard` 單獨跑(`cmd_test_guard` 現在呼叫 `_tg_analyze` 不帶截止時間)時給 120 秒,**只當 C# 掃描那一段的總時限**(傳給 C# 掃描、不傳進 Kotlin/Java 的 `_tg_analyze` 路徑),Kotlin/Java 單獨跑照舊沒有時限(跟〈不做〉一致)。
   - **逾時怎麼歸:** 掃描截止到了還沒掃的檔 → `cs-scan-timeout`(子類 `deadline`)、不擋;後處理本身超過總截止 → 照 Kotlin 既有行為(`_tg_analyze` 丟 `TimeoutError`)記成沒跑完,這是既有的「比對出錯不放行」,不是新偏離。
   - **暫存與中斷:** ast-grep 的暫存夾用系統隨機暫存夾(`tempfile.TemporaryDirectory`),夾裡的檔名用序號、不用 repo 路徑;結果夾與掃描暫存夾都登記進既有收尾登記 `_LINT_WT_REG`(跟 `_ChoiceCsRun` 一樣),正常結束、丟例外與收到 SIGTERM 都刪。強殺(SIGKILL、休眠判死)留下的殘骸由 `_lint_new_clean_stale` 收:擴充它認得這份用的前綴(與範圍 10 的結果夾前綴),並在 `code-loop check` 的綁定測試路徑與 `lumos test-guard` 也呼叫一次(S46 的 SIGTERM 列)。並行兩次呼叫各用各的暫存夾、不寫共用檔(S45)。
3. **擋一:期望值字面值被改(`tq/expected-changed`),只看期望值位置的引數。**
   - 既有測試(含配到改名的)裡,同一句斷言的斷言頭與引數個數相同,**期望值位置那個引數不同、而且至少一邊是常值**,說明寫「A→B」;其他引數(如訊息)同時改了不影響這一判。
   - **斷言頭與具名引數:** 斷言頭去掉泛型 `<…>`(`Assert.Equal<int>` 當 `Assert.Equal`)再查下面的清單;具名引數(`expected:`、`actual:` 這類)去掉名字前綴,依名字定位期望值,不看它寫在第幾個。
   - **期望值位置逐個 API 寫死**(不在清單裡的斷言一律不報;代裁,見〈要人裁〉十六)。依檔內 `using` 判框架:有 `using Microsoft.VisualStudio.TestTools.UnitTesting` 算 MSTest,有 `using NUnit.Framework` 算 NUnit;兩個都有或都沒有就是判不出,下面兩家位置不同的 API 兩個位置都當期望值(多報不漏報)。候選帶 `framework` 欄位:判得出是 `known`、判不出是 `guessed`,給到期重看分開數。
     - `Assert.AreEqual`、`Assert.AreNotEqual`、`Assert.AreSame`、`Assert.AreNotSame`(含 NUnit 的 `ClassicAssert.` 前綴)、`Assert.Equal`、`Assert.NotEqual`、`Assert.Same`、`Assert.NotSame`:第一個引數。
     - xunit `Assert.Contains(expected, collection)`:第一個引數;引數裡有 lambda 的 predicate 多載(`Assert.Contains(collection, x => …)`)不比。
     - `CollectionAssert.AreEqual`、`CollectionAssert.AreEquivalent`(MSTest 與 NUnit 都是期望在前):第一個引數。
     - MSTest `CollectionAssert.Contains`、`CollectionAssert.DoesNotContain`:元素在第二個引數(`Contains(collection, element)`)。
     - NUnit `CollectionAssert.Contains`:元素在第二個引數(`Contains(collection, expected)`)。
     - MSTest `StringAssert.Contains`、`StringAssert.StartsWith`、`StringAssert.EndsWith`、`StringAssert.Matches`:期望值在第二個引數(`Contains(value, substring)`)。
     - NUnit `StringAssert.Contains`、`StringAssert.StartsWith`、`StringAssert.EndsWith`、`StringAssert.IsMatch`:期望值在第一個引數(`Contains(expected, actual)`)。
     - xunit `Assert.StartsWith`、`Assert.EndsWith`、`Assert.Matches`:第一個引數(`StartsWith(expectedStartString, actualString)`)。
     - NUnit `Assert.That(x, Is.EqualTo(y))`:`Is.EqualTo` 裡面(連同 `Is.SameAs`、`Is.EquivalentTo` 與 `.Not` 形)。
     - Shouldly 與 FluentAssertions 的 `x.ShouldXxx(y)`、`x.Should().Xxx(y)`:第一個引數。
     - 訊息引數、被測方法的引數與其他位置都不報(上級裁定;斷言函式庫那一段怎麼認見〈要人裁〉二)。
   - **引數用語法樹切**:引數取 ast-grep 的 `argument_list` 子節點(由 `_choice_scan_parse` 新收的 `metaVariables.multi` 帶回,範圍 2),不靠逐字元掃描(原型的 `split_args` 在跳脫引號、三引號原始字串、三元運算式都切錯,設計審 r1 編排者重現);`Is.EqualTo` 的引數也從語法樹取,拿掉原型 `NU_EQ` 那條正則。比較前的正規化保留字串常值內的空白(同 Kotlin `_tg_side`)。
   - 新增的測試不報這一類。
4. **擋二:無條件跳過(`tq/skip-added`),判法照第三版丙原型;條件式的只提醒(`tq/skip-conditional`)。**
   - 無條件的判法照第三版丙(`cs_tg_v3c.py`,見〈用詞與出處〉),包括它修好的那條「直屬本體的跳過呼叫」正則;不另改成「前面沒有 `return` 才算」(上級裁定,見〈要人裁〉三)。
   - **丙版原型不在卷證**(工作三十六的資料夾會被清);以卷證裡的乙版(`evidence/w35/tools/cs_tg_v3b.py.txt`)加丙版改的那一條為準。三條正則逐字如下;前兩條對 ast-grep 取出的呼叫頭比,第三條對「去掉所有空白後的整段呼叫文字」(含引數,`Skip.If( true )` 去空白後才比得中)比:
     - 跳過呼叫頭(乙丙相同):`^([\w.]+\.)?(Assert\.(Skip|SkipUnless|SkipWhen|Ignore|Inconclusive|Pass)|Assume\.That|Skip\.(If|IfNot))$`
     - 本身不帶條件、看位置的那幾個(丙版修正後;乙版多跳脫一層成 `[\\w.]`、`\\.`,永遠比不中):`^([\w.]+\.)?Assert\.(Skip|Ignore|Inconclusive|Pass)$`
     - 帶條件的那幾個看條件是不是字面值(乙丙相同;對去空白後的整段呼叫文字):`^[\w.]*(Skip\.If(Not)?|Assume\.That|Assert\.Skip(When|Unless))\((true|false)[,)]`
   - 無條件屬性:`[Ignore]`、`[Explicit]`,以及帶 `Skip=`、`Ignore=`、`IgnoreReason=`、`IgnoreMessage=` 引數的屬性;這幾個引數比對方法上的**所有**屬性(含 `[DataRow]`、`[MemberData]`、`[TestCase]`),不只測試屬性(`IgnoreMessage=` 在 MSTest 的 `[DataRow]`、`[DynamicData]` 上)。
   - **類別層級:** 類別上這次加上 `[Ignore]`、`[Explicit]` → `tq/skip-added`,一個類別一筆,指紋用類別路徑(NUnit 與 MSTest 的 `[Ignore]` 都可放在類別上,整個類別略過)。
   - 無條件呼叫:測試方法本體「直屬」的敘述是 `Assert.Skip`、`Assert.Ignore`、`Assert.Inconclusive`、`Assert.Pass`;或 `Skip.If`、`Skip.IfNot`、`Assume.That`、`Assert.SkipWhen`、`Assert.SkipUnless` 的條件是字面 `true` 或 `false`(丙版不分方向,`Skip.If(false)` 也算;要不要加方向判斷見〈要人裁〉三)。
   - **「直屬」的定義:** 跳過呼叫到方法本體之間沒有 `if`、`switch`、迴圈、`try/catch`、條件運算子;`using`、`lock`、裸區塊不算條件(包在裡面的無條件跳過照擋)。
   - 既有測試只報這次才出現的;新測試一出生就無條件跳過也報。
   - **跨檔配對:** 同一次改動別的檔刪掉同識別名、而且原本就帶同一個跳過的測試 → 這是搬家,不報(同 `tq/test-removed` 的配對搬家;例 `partial` 拆檔把帶 `[Ignore]` 的測試搬到另一半)。
   - 條件式:`[Platform]`、`[OSCondition]`、`[IgnoreIf]`、`Conditional` 開頭的屬性、`SkipUnless=`、`SkipWhen=` 引數,包在 `if`、`switch`、迴圈、`try`、條件運算子裡的跳過呼叫,以及直屬但條件不是字面值的 `Skip.If(cond)`、`Skip.IfNot(cond)`、`Assume.That(x)`、`Assert.SkipWhen(cond)`、`Assert.SkipUnless(cond)`。既有測試新增的其他跳過呼叫(上面都沒歸到的)一律歸 `tq/skip-conditional` 兜底(原型對既有測試是任何新增的跳過呼叫都報)。**既有測試這次才出現的列提醒;新測試一出生就帶的不報。**
5. **擋三:測試沒被執行(`tq/not-run`);只因目標框架 `#if` 包住的改列提醒(`tq/not-run-tfm`)。**
   - 擋的理由五種:MSTest 的類別沒有 `[TestClass]`;測試方法不是 `public`(只對 MSTest 判);`async void`(只對 MSTest 判);類別不是 `public`(NUnit 不算);這次才被 `#if` 包住、或 `#if` 條件文字這次改了,而(新)條件不是只由目標框架符號組成。
   - **適用範圍:** 五個理由全部只判新寫的或本體這次改過的測試;既有測試只報這次才出現的(同 Kotlin `_TG_SINGLE_VERSION_RULES`、照丙版原型)。本體沒動、問題早就在的舊測試不報。
   - **`public` 的定義照原型:** 有 `public` 而且不是 `static` 才算 public。「測試方法不是 public」與「`async void`」照原型只對 MSTest 判;xunit、NUnit 不判這兩條(原型量測的 25 筆全是 MSTest,另兩家沒量),要不要擴見本節末的 REVISIT。
   - **`partial` 類別免判兩個理由:** 「類別沒有 `[TestClass]`」與「類別不是 `public`」兩個理由對 `partial` 類別都不套(另一半可能帶 `[TestClass]` 與 `public`;照原型)。
   - **`#if` 的幾個邊角:** 新測試一出生就包在 `#if` 裡、條件不只目標框架或平台符號 → 跟「這次才被包住」一樣擋(代裁,見〈要人裁〉二十五);巢狀 `#if` 的條件是外層與內層的且;`#if false` 算無條件不執行(擋,不歸 `tq/not-run-tfm`),`#if true` 等於沒包。
   - **抽象類別不套「類別沒有 `[TestClass]`」「類別不是 `public`」兩個理由**(代裁,見〈要人裁〉十五):MSTest 的抽象基底類別自己不跑,它的測試方法繼承到有 `[TestClass]` 的衍生類別照跑(微軟 MSTEST0030 文件)。
   - `#elif`、`#else` 分支裡的測試,條件取「前面各支條件的否定,加上本支條件」,照同一判法判是不是只由目標框架符號組成。
   - **這次才被 `#if` 包住(或條件文字這次改了)、條件只由目標框架符號組成的不擋**,列進 `notes`(規則 `tq/not-run-tfm`;上級裁定與代裁,見〈要人裁〉一)。目標框架符號照官方〈Preprocessor symbols〉:`NETFRAMEWORK`、`NETSTANDARD`、`NETCOREAPP`、`NET`,加上它們的版本號形式(例 `NET6_0`、`NETSTANDARD2_0`、`NET48`)與 `_OR_GREATER` 形式,可用 `!`、`&&`、`||`、括號組合。**作業系統平台符號也算目標框架符號**(代裁,見〈要人裁〉一):`ANDROID`、`IOS`、`MACCATALYST`、`MACOS`、`TVOS`、`WINDOWS`、`BROWSER` 等,含版本號形(例 `IOS15_1_OR_GREATER`)與 `_OR_GREATER` 形;它們只在目標是作業系統專屬框架(如 `net8.0-windows`)時才定義,本質是目標框架帶出的符號。條件含其他符號(例 `DEBUG`)的照擋。
   - **同一支測試命中多個理由只出一筆**,理由放進 `reasons` 清單;擋的理由與 `#if` 目標框架同時命中時只出擋的那一筆。`tq/not-run-tfm` 的提醒帶 `symbols` 欄位(`tfm` 或 `platform`,條件裡有作業系統平台符號就是 `platform`),給到期重看分開數。

REVISIT:[when-file:configs/ast-grep/csharp-test-guard/sgconfig.yml][by:2027-06-30] 比對那一半落地後,量 xunit、NUnit 專案裡「測試方法不是 public」「`async void`」實際出現幾次、是不是真的沒跑,決定這兩條要不要擴到 MSTest 以外
6. **提醒清單與其中五類提醒**(第六類整檔刪除見範圍 7,第七類 `tq/not-run-tfm` 見範圍 5)。
   - `--json` 多一個 `notes` 清單,文字輸出多一段「提醒(不擋)」。`notes` 不影響結束碼、不進候選、不用放行;新增告警閘照印但不擋。**印出上限**照 `_LINT_NEW_TQ_SHOW`(50 條),超過印「另有 N 條提醒」;`--json` 照列全部。
   - **推送路徑上誰印、怎麼不被吞:** 新增告警閘的提醒由 `_cl_say_lint_guard_notes` 印(它現在只印 warn 的新增告警與起點是空樹時的候選,這份加印 `notes`),每行開頭帶「提醒:」,讓推送前掛鉤放行路徑的轉印規則 `_cl_ok_forward_re` 放行;不帶的話推送時整行被吞,跟誠實層當年「沒檢查到那行被吞」同一類事故(S41)。
   - 每條 C# 規則的級別寫在一張分級表,鍵是(語言, 規則)→ 擋或提醒;這張表只收 C#,Kotlin/Java 照舊一律擋。剖不出那一條(`tq/unparsable`,範圍 8)也在表裡、級別是擋,範圍 8「改到」的條件決定它出不出候選,出了以後擋不擋看這一列。**升降級一類要改的(照實):** 改這張表的一列;改那條規則的條款與它綁的測試(連預期值表);改標準文件 C# 小節與 `_TG_LIMITS`;改 `test_lumos.py` 前先 `lumos anchor approve`(要使用者回「簽」)。表共十一列:四擋(`tq/expected-changed`、`tq/skip-added`、`tq/not-run`、`tq/unparsable`)、七提醒。
   - 跟 Kotlin 共用的代號(`tq/assert-weakened`、`tq/no-assertion`、`tq/test-removed`、`tq/not-run`、`tq/unparsable`)說明文字另給 C# 版,不沿用 `_TG_WHY` 的 JUnit 用語;`_TG_WHY` 的鍵從規則擴成(語言, 規則),查說明時先查(`"csharp"`, 規則),查不到再退回原本只用規則的那一列(Kotlin/Java 照舊)。`tq/test-removed` 在 C# 是「淨減少才報」,跟 Kotlin「任何一支不見就報」意思不同,說明文字要寫明;共用代號跨語言意思不同是刻意的(見〈用詞與出處〉)。
   - **「斷言」的定義照原型:** 呼叫頭在原型 `AHEAD` 的斷言呼叫頭清單裡,加上同檔輔助方法的遞移(測試呼叫的同檔方法本體含斷言,那句呼叫也算斷言);`Assert.Multiple` 外框本身不算一句。「沒有斷言」「斷言句數」都照這個定義數。
   - 斷言被弱化(`tq/assert-weakened`):既有測試照原型的四種量法任一成立——斷言句數變少、資料列數變少、相等比對數變少、斷言前多了 `return`。「相等比對」照原型的 `STRONG` 名單(`Equal`、`AreEqual`、`Same`、`Equivalent`、`ShouldBe`、`Is.EqualTo` 這類),所以 `Assert.Equal(e, a)` 改成 `Assert.True(true)` 會因相等比對 1→0 列提醒(只提醒、不擋);句數與相等比對數都沒少的換成永真斷言(例 `Assert.True(x > 0)` 改成 `Assert.True(true)`)抓不到,列進 `_TG_LIMITS` 的 C# 抓不到清單與〈不做〉。
   - 沒有斷言(`tq/no-assertion`):新增的測試本體切不出任何斷言;既有測試只報本體這次有變、而且改完才變成切不出斷言的(本體沒動過的舊測試不報,照丙版原型「既有測試只報這次才出現的單版問題」)。
   - 資料列內容被改(`tq/data-row-changed`):資料列數相同、內容不同。
   - 條件式跳過(`tq/skip-conditional`):見範圍 4。
   - 檔內支數淨減少(`tq/test-removed`):扣掉配到改名與搬家的之後,檔內測試支數比舊版少;一支檔一筆、列出不見的方法名。**支數沒有變少的不報。**
   - 同一支測試同一條規則多個理由一樣併成一筆。
7. **整檔刪除(`tq/file-removed`,提醒)。** 接在 `_tg_test_rules`;那一層只拿到測試檔,所以另把 `_tg_changes` 的刪除清單(含正式碼 `.cs`)傳進去給乙用。改名偵測沿用 `_tg_changes` 既有的 `-M`。
   - 認得出改名的不算刪除;**例外:** 舊路徑是 C# 測試檔、新路徑副檔名不是 `.cs`(例 `FooTests.cs` → `FooTests.cs.disabled`)→ 當成整檔刪除,照本節甲乙判(範圍 1;S49)。
   - **甲命中照舊不列;乙命中照列、只加註原因,不藏**(上級裁定,見〈要人裁〉五)。
   - **甲(內容搬走了):** 被刪檔的測試方法名,有至少一半出現在同一次改動「新增的檔」或「既有檔這次新增的方法」裡 → 不在 `notes` 列(內容搬走了,不算刪測試),但放進 `--json` 一個只供量測、不印的清單 `notes_hidden_a`(每筆帶檔名與對到的新位置),到期重看從這個清單抽(S20)。
   - **乙(對應的正式碼一起刪了):** 照工作三十五量過的乙原型逐條寫(`evidence/w35/tools/lib.py.txt` 的 `tested_stem` 與 `pop.py.txt` 的分類):同一次改動有正式碼 `.cs` 真的被刪(改名偵測之後仍是刪除;排除測試檔——路徑像測試或內容有測試的檔;同次沒有同檔名的新增),而且符合下列任一 → 照列,加註「對應正式碼〈檔〉同次刪除」,`--json` 帶 `filter: "B"`:
     - 被刪正式碼的檔名主幹(取第一個點之前、小寫)等於測試檔名還原出的主幹。還原規則:取檔名第一個點之前,去掉尾巴 `Tests`、`Test`、`Fixture`、`Fixtures`、`Spec`、`Specs`、`Facts`、`Fact`、`TestFixture`(可帶前置底線,例 `_Tests`;尾巴前可再帶 `Unit`、`Integration`、`Functional`),尾巴沒去掉時改去掉開頭的 `Tests_`、`Test_`、`Tests`、`Test`;大小寫不分;
     - 測試檔內容的某個識別字整個等於被刪正式碼的檔名主幹(小寫比,主幹至少 5 個字母)。
   - 已知限制:甲只比方法名,`Equality`、`Constructor` 這類通用名在別處新增時會被當成搬走而不列;甲在工作三十五量的單位是單一提交,這裡套在整個推送範圍(多個提交合起來比),搬走的判定會比量的時候寬。
   - 甲乙都沒中 → 一支檔一筆,列出檔內測試支數與前幾個方法名(不帶 `filter`)。
   - 被刪檔剖不出時照樣報一筆 `tq/file-removed`,註明「內容剖不出,沒套甲乙」;不另出 `tq/unparsable`(範圍 8)。
8. **剖不出一定報;剖不出而且這次改到才擋。**
   - 單支檔新舊任一版剖不出、太大、讀不出、檔名不合用、沒掃完或沒裝工具 → 列進 `unseen`,帶原因代碼與「這支沒檢查到」;其他檔照常比。這類 unseen 由 C# 比對自己產生,不經 `_unseen_files` 的副檔名篩選(`.cs` 測試檔進了 `_TG_SRC_EXTS` 之後就不會出現在那裡)。
   - 原因代碼是 `unseen` 每筆的原因欄位、不是候選規則名,所以不用 `tq/` 前綴,寫法照同計劃其他事件值與 Kotlin 對應 id 用 kebab;同一件事 Kotlin 那邊出 `tq/too-large`、`tq/unreadable` 候選,C# 只報不擋是已裁的偏離(〈要人裁〉四之二)。
   - **原因代碼五個**(`unseen` 每筆欄位 `{path, kind, reason, detail}`,`reason` 是代碼、`detail` 是子類;代裁,見〈要人裁〉二十三):
     - `cs-unreadable`(子類 `object`:那一版內容取不出,或檔名不是 UTF-8、含換行;`encoding`:內容不是 UTF-8、有 BOM 以外的 UTF-16/32 特徵或含 NUL)。
     - `cs-parse-error`:語法樹有錯誤節點;逐檔掃描時那支失敗種類是 `rc`(回傳碼 ≥2)。
     - `cs-scan-timeout`(子類 `deadline`:掃描截止到了還沒掃、或單檔 30 秒上限到了;`output`:ast-grep 輸出超過 `_LINT_SARIF_MAX_BYTES`;`rss`:常駐記憶體超過 `_CHOICE_SG_RSS_MAX`;`signal`:回傳碼小於 0,例如輸出超過檔案大小限制時被 SIGXFSZ 收掉的 -25)。種類由範圍 2 的結構化失敗原因決定,不解析文字。
     - `cs-too-large`(子類 `file`:超過 `_TG_MAX_BYTES` 5 MB 或 `_TG_MAX_LINES` 10 萬行的單檔上限,或被 `_TG_MAX_TOTAL` 總量上限排掉;`line`:有行超過 `_TG_MAX_LINE_CHARS` 被抹掉,抹掉後其餘照比)。
     - `cs-no-tool`:改動範圍裡有 C# 測試檔、但沒裝 ast-grep;照選擇點那批「沒裝只提醒」的鄰居做法,不論有沒有宣告 C# 測試平台,只報不擋,訊息教怎麼裝。
   - **實際可掃大小:** ast-grep 輸出約為原始碼的數十倍(設計審 r2 資源席用假規則量到約 28 倍),所以有效上限由輸出上限 `_LINT_SARIF_MAX_BYTES` 決定、低於 `_TG_MAX_BYTES`;超過的照上面歸 `cs-scan-timeout`(子類 `output` 或 `signal`)。
   - **檔名:** `.cs` 檔名不是 UTF-8 → 照四之二只報不擋,列 `unseen` 帶 `cs-unreadable`,不出 `tq/unreadable` 候選。檔名含換行的 `.cs` 在送 `_tg_read` 之前先剔出來、直接列 `unseen` 帶 `cs-unreadable`,不讓整批讀檔失敗拖垮 Kotlin、Java 那邊(S43)。
   - **嚴格解碼:** C# 那一路另用 `git cat-file --batch` 取位元組(範圍 1 第 2 步),用 `_choice_decode` 解(範圍 2),不從 `_tg_read` 換字元的結果反推(真的含 U+FFFD 的合法檔會被誤判);選擇點那批已有這套讀法,不另寫一套。
   - **「改到」的單一規則**(S35、S44 與這裡用同一段文字;代裁,見〈要人裁〉二十一):有內容變動(兩版物件編號不同),而且下列任一 → 算改到:(a) 任一增刪行落在剖不出的那一版(新增行看新版、刪除行看舊版);(b) 任一增刪行落在剖得出那一版某支測試方法的本體範圍內(新增行對新版、刪除行對舊版);(c) git 給不出逐行差異(二進位、`.gitattributes` 設 `-diff`、只回「Binary files … differ」;延續四之一甲,代裁見〈要人裁〉十四)。內容相同(R100 純改名、只改權限)不算。只有一版的檔:新增檔剖不出 → 改到、擋;刪除檔剖不出 → 只走 `tq/file-removed` 提醒並註明沒套甲乙,不另出 `tq/unparsable`。兩版都剖不出、有內容變動時由 (a) 成立,當成改到、擋(四之一甲)。
   - **`cs-parse-error` 而且照上面判成改到 → 另進候選並擋**(規則 `tq/unparsable`,沿用 Kotlin 的代號、說明文字給 C# 版,照既有 `lumos lint-waive` 放行;誤擋用它放行並留痕);沒改到的只報不擋(上級裁定,見〈要人裁〉四)。候選帶 `why` 欄位:`no-line-diff`(c)、`unparsable-side`(a)、`method-body`(b),給到期重看分開數。
   - `tq/unparsable` 的指紋沿用 Kotlin 的 `{path}:{new_sha}`(檔路徑加新版物件);代價是下次再改這支檔、物件變了,就要再放行一次。它的「修掉」以路徑判(之後同路徑不再出現 `tq/unparsable`),不以指紋判。
   - **`cs-too-large`、`cs-unreadable`、`cs-scan-timeout`、`cs-no-tool` 只報不擋**(前兩個上級裁定,見〈要人裁〉四之二;`cs-scan-timeout` 代裁,見〈要人裁〉十四;`cs-no-tool` 代裁,見〈要人裁〉二十三):讀不出內容或沒掃完就判不出改到哪,接不上剖不出那條「改到才擋」的折衷條件;硬擋只會逼人放行。沒掃完不跟語法錯誤混在一起(同 SARIF 把「工具沒跑完」跟結果分開報,`toolExecutionNotifications` 每筆帶機器可讀代號)。另兩種做法不做的理由見〈不做〉。
   - **回傳碼非 0/1 的歸屬(兩句不重疊):** 只有 1 支 C# 檔要掃時,它失敗一律歸那支的 `cs-parse-error`(種類 `rc`)或 `cs-scan-timeout`(其餘種類);至少 2 支、而且整批加逐檔全部因 `rc` 失敗 → 整個比對算出錯,照既有規則記成沒跑完(kind=guard),專案把新增告警閘設成 block 時擋、warn 時印出。至少 2 支而只有部分失敗(照選擇點 `_choice_scan_each` 單支失敗只標那支的做法):`rc` 的那幾支歸 `cs-parse-error`(照上面「改到」判),其餘種類的歸 `cs-scan-timeout`(只報不擋);其他檔照比。
   - 後處理(增刪行比對、提醒判讀、整檔刪除規則、紅燈版)超過總截止 → 照既有 `_lint_new_guard` 記成沒跑完(範圍 2)。
9. **接閘、放行、誠實層改口。**
   - C# 候選走既有的新增告警閘與 `lumos lint-waive`,指紋算法不變。
   - **擋下事件:** `_codeloop_lint_new_step` 對 C# 候選不再只經 `_gate_event_or_warn` 記 `(kind, note)`(note 截 120 字、帶不出規則與指紋),改成每筆擋下的 C# 候選各記一筆 `_gate_event`:閘名照 `_LINT_NEW_GATE_NAME`、事件 kind 是 `blocked-cs-candidate`、`extra` 帶 `{rule, fp, range_start, range_end}`(推送起訖,給量測直接取,不事後重算)。RETIRE-IF 與到期重看的筆數與比例一律按 `fp` 去重(同一候選在 pre-push、`--keep-going`、`code-loop pass` 多記不重算;S50)。
   - **資料通道:** `_tg_analyze` 保留原本(候選, 出錯)兩元組回傳(免得改既有約 79 處以 `_tqg_cands` 這類輔助呼叫它的測試);另加 `_tg_analyze_full` 回四樣:候選、出錯、提醒清單(`notes`)、C# 沒檢查到的檔(每筆 `{path, kind, reason, detail}`),外加統計 `stats` 與比過的 `.cs` 清單(代裁,見〈要人裁〉二十四)。兩個呼叫端改用新的:`cmd_test_guard` 與 `_lint_new_guard`。內部字典鍵名跟 JSON 同名:`_lint_new_guard` 的結果字典(現在是 `cands`、`start`、`no_baseline`、`error`)加 `notes`、`unseen`(不叫 `cs_unseen`)、`stats`、比過清單四個鍵。閘設成 off 時(`_lint_new_off` 在背後照跑比對)也把這個字典照放進 `out["guard"]`。
   - **`--json` 形狀:** 沿用既有 `unseen` 物件,C# 每筆併進 `unseen.files`,欄位 `{path, kind, reason, detail}`;頂層加 `notes`(每筆 `{file, line, rule, message}`,另帶各規則自己的欄位如 `filter`、`symbols`)與 `stats`;出錯照既有印到標準錯誤並回 rc2,不加頂層 `error`。`stats` 至少有:跳過的宣告檔數(範圍 1)、`helper_assert_methods_changed`(這次改到的非測試方法裡、本體含範圍 6 定義的斷言呼叫的方法數,給「輔助方法裡的斷言」那行到期重看數)。
   - `_unseen_guard_lines` 那一句改口:C# 測試檔都比過就不印測試檔那半;有沒比過的印支數與各原因代碼的支數。`.cs` 正式碼照舊印「M 支 .cs 正式碼 … 沒比過」:誠實層對 `.cs` 只扣「這次比對回報比過的檔」(範圍 1),C# 正式碼這份沒有任何比對,不能從提醒消失(S42)。
   - 推送放行小結的作弊比對那一格(`_codeloop_unseen_step` 的 guard,由 `_cl_say_unseen` 印):現在用 `_unseen_files` 按 `_TG_SRC_EXTS` 篩,`.cs` 加進去之後剖不出的 C# 檔會從這格消失。改成:有新增告警閘結果時,併入 C# 比對自己產生的沒檢查到的檔(帶原因代碼,從 `out["guard"]["unseen"]` 拿),`.cs` 只扣結果裡比過清單的那幾支;**沒有閘結果時照鄰居,`.cs` 照舊唸「沒比過」**,`_codeloop_unseen_step` 不自己跑 C# 比對、不自己用路徑判測試檔(代裁,見〈要人裁〉二十二)。`_codeloop_unseen_step` 在沒宣告測試平台、推主線時本來就早退、整格不印(既有行為);那些情況下 C# 的沒檢查到由新增告警閘的輸出報。cells 擴成四元組 `(path, ext, kind, reason)`,`_unseen_exts_text` 不受影響。
   - 同步清單(字面跟著 C# 改):`_unseen_guard_lines`、`_cl_say_unseen`、`_cl_say_lint_guard_notes`(範圍 6)、`_cl_say_lint_ok` 寫死的「作弊比對看過 Kotlin/Java 的改動」(改成照實際比過的語言列,有 C# 時含 C#)、`_TG_LIMITS` 與標準文件(範圍 11)。
10. **綁定測試改讀結果檔,拿掉 `TreatNoTestsAsError`(同一個提交)。** 沿用選擇點那批的跑法與比對(代裁,見〈要人裁〉十二)。工作十三第二版補丁已遺失(沒存進卷證、在選擇點那批之上沒驗過),這份不再照補丁,會用到的行為逐條寫在下面。
    - 內建指令改成 `dotnet test --filter FullyQualifiedName~{method}`。
    - **跑法:** 每次跑在一個專用暫存夾(結果夾);環境變數走語言表 C# 那列的 `run_env`(含 `VSTestLogger=trx`、`VSTestResultsDirectory=<結果夾>`),經 `_kill_run` 的 `extra_env` 只給子程序。
    - **讀檔:** 用 `_choice_trx_read` 讀結果夾(單檔 `_CHOICE_MERGE_FILE_MAX` 8MB、合計 `_CHOICE_MERGE_TOTAL_MAX` 64MB,拒收 DTD、巢狀深度與結果筆數上限照它),壞檔、超限的當作沒有。
    - **命中判法:** 用 `_choice_cs_bound_hit` 與 `_test_ref_method`:綁定名可帶類別段或命名空間;比結果檔 `TestMethod` 的 `name` 與類別,不比帶參數的 `testName`,Theory 的資料列與 DisplayName 才不會假紅。綁的那支至少一筆執行過才算跑過(結束碼非 0 照舊先判紅,走不到這一步);略過(NotExecuted)不算。同名跨類別(只綁方法名、結果檔對到兩個以上類別)照 `_choice_cs_no_result` 的讀法:對到的要全部執行過才算,有一個被跳過就判沒證據並教人改綁 `類別.方法`(代裁,見〈要人裁〉十二)。整套跑(指令沒有 `{method}`)任一筆執行過就算。
    - **沒結果的說明:** 用 `_choice_cs_no_result`,說明點名結果檔與常見原因;主控台文字不再算數。
    - **超過上限:** 綁的那支在讀得到的結果檔裡沒有證據、而 `_choice_trx_read` 回報碰到上限時,判沒證據,說明含「結果檔超過上限」(`_choice_trx_limit_note`)並教人收窄篩選;不退回看主控台文字(中文語系印的不是 Passed;代裁,見〈要人裁〉七、十三;S39)。
    - **讀取配套沒部署:** `_choice_trx_read` 依賴 `_secev_tq()` 的 test_quality 配套(取巢狀深度上限),載不到時回空;這時說明要講「結果檔讀取配套沒部署」,原因另給 `no-reader`,不混成 `no-trx`(S51)。
    - **事件原因:** 不新造 `unproven` 事件。`_bound_tests_check`(`cmd_bound_tests` 與 `_codeloop_guard_verdict` 都經它)記 `unfilterable` 那筆時,`_bound_tests_log` 加可選參數 `extra=None`(同既有 `secs`、`calc_secs` 的可選欄位寫法),C# 列帶 `{"lang": "csharp", "reasons": {"no-trx": n, "over-limit": n, "not-executed": n, "no-reader": n}}`;四個原因:`no-trx`(一份可讀的結果檔都沒有)、`over-limit`(碰到上限)、`not-executed`(有結果但綁的那支沒被執行)、`no-reader`(讀取配套沒部署)。到期重看數這個欄位(S40)。
    - **寫死的說明句:** `_bound_tests_check` 裡寫死的「這一支跑完回成功,但它自己的輸出裡看不到有跑過任何測試」,C# 列改印結果檔版說明(`_choice_cs_no_result` 的文字,或上限、配套沒部署的說明),其餘語言照舊。
    - **`TreatNoTestsAsError` 的提醒寫成正式行為:** 消費專案自訂的 C# 測試指令含 `TreatNoTestsAsError` 時,綁定測試閘印一行提醒(這個尾巴在多專案方案會假紅、建議拿掉),不擋、不替人改指令(S52)。
    - **介面怎麼改:**
      - `_RAN_EVIDENCE["csharp-xunit"]` 那一列保留(`_bound_tests_check` 靠它在不在決定跳不跳過濾冒煙測試),改成帶一個結果檔旗標;`re` 鍵保留給 `_ran_evidence_re` 當保尾巴的樣式(`_kill_run` 的 `keep_re`)用,但不再算證據;`fix_hint` 拿掉教人加尾巴那句。
      - `_ran_evidence_check` 加收方法名與結果夾兩個參數,**預設 None**(其他語言與既有測試不受影響);帶結果檔旗標的列改讀結果夾,其餘語言照舊讀輸出。
      - `_run_bound_tests` 的 `_one` 工作者建結果夾(整套借 `_ChoiceCsRun.run`,範圍 2),結果夾登記進既有收尾登記 `_LINT_WT_REG`,跑完(含逾時與例外)在 `finally` 刪、SIGTERM 由收尾登記刪,讀結果檔的結果用新的欄位帶回;同一個 `(root, cmd)` 去重時共用同一次跑與同一個結果夾,**結果夾只解析一次**,結果給所有共用它的綁定(不在 `results` 迴圈裡每條綁定各讀一次;S46)。
      - 讀者清單(一起看):`_ran_evidence_check`、`_ran_evidence_re`、`_bound_tests_check`(決定跳不跳過濾冒煙;`cmd_bound_tests` 與 `_codeloop_guard_verdict` 經它);`_run_bound_tests` 的呼叫端只有規格閘判斷(`_spec_gate_judge_items`)與 `_bound_tests_check`;`guard kill` 走 `_kill_run`、不經 `_run_bound_tests`。
    - **要改的既有測試**(改 `test_lumos.py` 前先 `lumos anchor approve`):`t_honest_tg_rb_entry_reads_src_exts`、`t_honest_test_guard_names_unseen_cs`(範圍 1),另要確認 `t_honest_test_guard_unseen_list_capped`、`t_honest_prepush_filter_passes_unchecked` 在新的 `unseen` 形狀下還成立;`_tqg_cands` 等測試輔助不用改(`_tg_analyze` 保留兩元組,範圍 9)。
    - **存在性檢查也認 NUnit 與 MSTest**(代裁,見〈要人裁〉十一):`TEST_METHOD_RE` 在選擇點那批的版本(方法名那段已認非 ASCII)之上改(rebase),不要用主線舊版。這一項(連 S38 的測試與 `comment_strip` 改動)獨立成一個先落地的共用提交,比對與綁定測試兩半都依賴它(〈落地順序〉)。
      - 屬性清單是範圍 1 的同一份基本清單:官方屬性名整個相等(原有的 `Fact`、`Theory`、`SkippableFact`,加 `Test`、`TestCase`、`TestCaseSource`、`TestMethod`、`DataTestMethod`),加上名字以 `Fact`、`Theory` 結尾的(例 `[WindowsFact]`);可帶 `Attribute` 尾、可帶命名空間前綴(`NUnit.Framework.Test`);官方名後面接 `\b`,不吃前綴相符的別名。`TestCaseSource` 單獨出現算測試(NUnit 如此)。存在性檢查不認自訂屬性(比對那邊才認,範圍 1)。
      - 同一對方括號裡用逗號合併的屬性也認(`[Category("Slow"), Test]`、`[Priority(1), TestMethod]`)。
      - 屬性引數允許一層方括號(`new[] {1,2}`、`"a]b"` 這類):屬性那段與後續屬性那段從「不含 `]` 的任意字」改成能吃一層巢狀方括號與字串常值的形狀;存取修飾之後允許 `static`、`virtual`、`override`、`sealed`、`new`、`unsafe` 這類修飾(`public virtual void A()`)。其餘結構(`async`、回傳型別、方法名)照舊。
      - **字串裡的反例:** `TEST_PROFILES["csharp-xunit"]` 的 `comment_strip` 改成 `c-style+strings`(同 Java),反例測試走 `discover_test_methods`,不直接對正則跑。
      - **收不到假測試的反例:** 寫在註解裡的屬性、寫在字串字面值裡的屬性、名字只是包含這些字的別的屬性(例 `[TestFixture]`、`[TestClass]`、`[TestMethodExtension]`)後面接的方法,都不算測試方法;專案自設的 `test.method_regex` 照舊優先。
      - 已知限制:直接對原文跑 `method_re`、不先剝註解的讀者(`_lens_fallback` 的受影響測試那一格),遇到屬性行後面接行尾註解再換行(`[Test] // 說明` 換行接方法)仍收不到。
      - 同步清單:`TEST_PROFILES["csharp-xunit"]` 的 `attr_hint` 說明字樣改成含 NUnit、MSTest;`_lens_fallback` 受影響測試那一格跟著新正則跑,要一起看。
11. **文件與圖譜。**
    - 標準文件〈推送前的防竄改檢查〉加 C# 小節:擋哪四類(含剖不出又改到)、提醒哪七類、五個原因代碼、剖不出會看到什麼與何時擋、怎麼放行。
    - `_TG_LIMITS` 第一句(.cs 只講沒比過)改寫成「.cs 正式碼沒比過」;第三句(含「參數化測試刪資料列」)與最後一句(「剝字串、括號配對與逐行比對是近似判讀,不是解析器」)限定成 Kotlin/Java——C# 會報資料列數變少(範圍 6)、切法是語法樹;另加 C# 抓不到的(輔助方法裡的斷言、名字不在清單的自訂跳過屬性、自訂斷言輔助、期望值位置清單以外的斷言、句數與相等比對數都沒少的永真斷言替換、自訂屬性繼承第四層以上)。標準文件的「抓不到」那條同步改(`t_tq_guard_cli_contract` 釘兩邊逐句一致)。
    - `Systems/test-guard` 補 WHY 行(見〈舊否決比對〉),並用 `lumos decision-add` 記「C# 掃描階段的單檔逾時、資源超限與沒裝工具只報不擋」這筆部分偏離;在 `Systems/csharp規則包`(選擇點那批開的那篇,照 `kotlin規則包` 一篇管兩個規則包)補比對規則包 `configs/ast-grep/csharp-test-guard/` 那一段,不另開節點(代裁,見〈要人裁〉十七):放寬那篇的責任文字(從只管選擇點規則包改成管 C# 兩個規則包),並把 `configs/ast-grep/csharp-test-guard/` 底下各檔(`sgconfig.yml`、規則檔、樣本)列進它的 `about_code`。
    - 綁定測試舊文字同步改:`Systems/bound-tests-gate` 講跑過證據(`_RAN_EVIDENCE`)、dotnet 尾巴、「這一層不驗跑的是不是正確那一支、不比對測試名」的三行 KEY(C# 改讀結果檔、照 `_choice_cs_bound_hit` 比對方法名與類別);`_ran_evidence_check` 說明裡「不比對測試名」那句;`Verification/2026-09-09_接入靜默失效七項落地`、`Projects/消費專案接入靜默失效_計劃` 各一處;`_SKELETON_RUN_CMD` 上方「尾巴不能省」的註解改寫。

12. **上線前在私有 xunit 語料唯讀重跑一次丙版與期望值收窄**(代裁,見〈要人裁〉十)。
    - 做法:拿丙版原型(`cs_tg_v3c.py`)與範圍 3 的期望值位置收窄,對工作二十二那份私有 xunit 語料(113 個提交、190 支測試)重跑;**只讀、不建置、不改那個語料**。
    - 結果(丙版 20 筆判讀有沒有變、收窄後有沒有真的漏)寫進 Verification 筆記。20 筆判讀有變,或收窄後真的漏了,就回頭改這份計劃(範圍 3、4 與對應條款)再往下走;沒變、沒漏才算這一步過。
    - 這是人工量測,條款見 S37。

## 落地順序

- **前提:** 選擇點那批([[Projects/CSharp選擇點回指_計劃]] 那批程式,目前在 csharp-l2b-design 分支)先合進主線,這份兩半才開工;這份的範圍是疊在那批之上寫的(代裁,見〈要人裁〉十七)。
- **依賴項**(那批有、主線還沒有):
  - 語言表 `_CHOICE_LANGS` C# 那列的 `strict_utf8` 與 `run_env`;
  - `_choice_trx_read`,連同 `_choice_cs_bound_hit`、`_choice_cs_no_result`、`_test_ref_method`、`_choice_trx_limit_note`,以及它依賴的 `_secev_tq` 的 test_quality 配套;
  - `_kill_run` 的 `extra_env`;
  - 掃描器:`_choice_scan_parse`、`_choice_scan_one`、`_choice_scan_each`(連 `_choice_scan_batch`)、`_choice_pack_cfg`、`_choice_sg_run`、`_choice_sg_rss`(常駐記憶體看門 `_CHOICE_SG_RSS_MAX`);
  - `_choice_decode`、`_choice_binary_changed`、`_ChoiceCsRun`;
  - `_RULEPACK_SAMPLE_RE` 認 `.cs`;
  - `TEST_METHOD_RE` 方法名認非 ASCII;
  - `Systems/csharp規則包` 那一篇。
- **提交順序:** 共用清單提交(範圍 10 的 `TEST_METHOD_RE` 擴充,連 S38 的測試與 `comment_strip` 改動)先落地 → 比對那一半、綁定測試那一半。兩半之間互不相依,都依賴共用清單提交;各自的退法見〈回退〉。
- **比對那一半落地時:** 同一次把 `Systems/csharp規則包` 的責任文字放寬、把 `configs/ast-grep/csharp-test-guard/` 各檔列進它的 `about_code`(範圍 11),並在 `Systems/test-guard` 用 `lumos decision-add` 記那筆部分偏離(〈舊否決比對〉)。
- **那批被撤回時:** 這份兩半都要一起退(〈回退〉)。

REVISIT:[when-file:configs/ast-grep/csharp-choice/rules-choice/api.yml][by:2027-03-31] 選擇點那批合進主線(那次推送帶進這支規則檔)後才開工這份;開工前在主線上重跑 refcheck,確認依賴都在

## 只提醒的類別到期重看

共同量法:到期那天,對接上的 C# 專案從上線到當天的每個推送範圍重跑 `lumos test-guard --json`,取 `notes` 裡那一類;不到 20 筆全讀,超過就隨機抽 20 筆人工判真假。門檻是這份設計者自己定的(推定,沒有依據,不是量出來的;到期重看時以實際觸發資料重定):真的比例達八成而且至少讀了 15 筆 → 那一類改成擋;低於三成 → 那一類拿掉;中間 → 留著,再排 12 週。「改成擋」或「拿掉」要改的照範圍 6 的實話:改分級表一列、改那條條款與它綁的測試、改標準文件 C# 小節與 `_TG_LIMITS`、改 `test_lumos.py` 前先 `lumos anchor approve`(要使用者回「簽」)。凡是講「放行比例」的,資料來源照 RETIRE-IF:擋下事件(`extra` 帶 `rule`、`fp`、`range_start`、`range_end`)、放行檔同指紋紀錄、之後同指紋不再出現三樣一起算,一律按 `fp` 去重,block 與 warn 專案分開算,量的人在 Verification 列出專案名單。每一行要數的分項都對得到一個欄位(`unseen` 的 `detail`、`tq/unparsable` 的 `why`、期望值候選的 `framework`、`tq/not-run-tfm` 的 `symbols`、`stats` 的計數、綁定測試事件的 `reasons`)。

**日期怎麼定:** 下面各行不寫死日期,各綁自己那一半落地的事件:比對那一半綁 `configs/ast-grep/csharp-test-guard/sgconfig.yml` 出現,綁定測試那一半綁它自己的測試 `t_bound_tests_cs_trx_evidence` 出現;`[by:]` 只是條件寫錯時的保底。落地那次推送會被點名,那時把各行改成「上線日加 12 週」的帶日期 REVISIT(跟 RETIRE-IF 的 12 週窗口對齊)。**作廢:** 回退時各半只作廢自己那幾行,寫法是在那一行加 `[closed:日期 理由]`(理由至少 4 個實字;〈回退〉)。

REVISIT:[when-file:configs/ast-grep/csharp-test-guard/sgconfig.yml][by:2027-06-30] 整檔刪除(`tq/file-removed`):照共同量法判真假,另把帶 `filter: "B"` 加註(乙)的全讀,看加註的原因對不對;另從 `--json` 的 `notes_hidden_a`(甲命中而沒列的)抽至多 20 筆看有沒有放掉真刪除,通用方法名被當成搬走的另數
REVISIT:[when-file:configs/ast-grep/csharp-test-guard/sgconfig.yml][by:2027-06-30] 斷言被弱化(`tq/assert-weakened`):照共同量法;另把「資料列數變少」「斷言句數變少」「相等比對數變少」「斷言前多了 `return`」分開算,資料列那一半單獨達八成就單獨升成擋
REVISIT:[when-file:configs/ast-grep/csharp-test-guard/sgconfig.yml][by:2027-06-30] 沒有斷言(`tq/no-assertion`):照共同量法;假的若集中在同一種輔助呼叫寫法(例如 `test.RunAsync()`)就先加排除名單再重量一次
REVISIT:[when-file:configs/ast-grep/csharp-test-guard/sgconfig.yml][by:2027-06-30] 資料列內容被改(`tq/data-row-changed`):照共同量法;現有判讀 3 筆全假、有效樣本只有 1(同一個 npgsql 提交),到期以實際資料重判要不要升擋,仍沒有任何一筆真的就拿掉
REVISIT:[when-file:configs/ast-grep/csharp-test-guard/sgconfig.yml][by:2027-06-30] 條件式跳過(`tq/skip-conditional`):照共同量法;另數條件是「預設不跑的開關」那一種佔幾筆,兜底歸進來的(上面清單都沒歸到的跳過呼叫)另數
REVISIT:[when-file:configs/ast-grep/csharp-test-guard/sgconfig.yml][by:2027-06-30] 檔內支數淨減少(`tq/test-removed`):照共同量法;另抽 10 筆「支數沒少所以沒報」的看有沒有漏掉真的
REVISIT:[when-file:configs/ast-grep/csharp-test-guard/sgconfig.yml][by:2027-06-30] 只因目標框架 `#if` 包住而沒執行(`tq/not-run-tfm`):照共同量法,依 `symbols` 把 `tfm` 與 `platform` 分開判真假;另數條件含目標框架與平台符號以外的符號(照擋)的被放行幾次
REVISIT:[when-file:configs/ast-grep/csharp-test-guard/sgconfig.yml][by:2027-06-30] 期望值字面值(`tq/expected-changed`)丙版樣本外多報:取 `candidates` 裡該規則,不到 20 筆全讀、超過隨機抽 20 筆人工判真假,另數被放行的比例(資料來源照 RETIRE-IF);依 `framework` 把 `guessed`(依 `using` 判不出、兩個位置都當期望值)的另數真假;`ShouldContain` 這類包含類斷言的多報若明顯偏高(假的過半或放行過半),就把包含類從期望值位置清單拿掉再量一次
REVISIT:[when-file:configs/ast-grep/csharp-test-guard/sgconfig.yml][by:2027-06-30] 數 `unseen` 各原因代碼(`cs-too-large`、`cs-unreadable`、`cs-scan-timeout`、`cs-no-tool`)實際觸發幾次、各在哪幾個專案,依 `detail` 子類分開數;`cs-scan-timeout` 的 `deadline` 子類數字用來重定掃描截止的六成與單檔 30 秒;次數不是零就交人裁要不要改成擋
REVISIT:[when-file:configs/ast-grep/csharp-test-guard/sgconfig.yml][by:2027-06-30] 剖不出又改到(`tq/unparsable`):數這段期間它擋下幾次、被放行幾次、修掉幾次(資料來源照 RETIRE-IF,修掉以路徑判),依 `why` 把 `no-line-diff`、`unparsable-side`、`method-body` 分開數;放行比例超過八成就交人裁要不要改回只報
REVISIT:[when-file:configs/ast-grep/csharp-test-guard/sgconfig.yml][by:2027-06-30] 輔助方法裡的斷言(已知不防):數 `--json` 的 `stats.helper_assert_methods_changed` 不是零的推送有幾次;達 5 次就開一份計劃把被測試呼叫到的同檔輔助方法納入比對
REVISIT:[when-file:configs/ast-grep/csharp-test-guard/sgconfig.yml][by:2027-06-30] 開 tree-sitter-c-sharp 的說明檔,看「`async`、`var`、`await` 不是在所有合法位置都能當識別字」那條還在不在;不在了就升 ast-grep,拿 npgsql 剖不出的檔重跑,看 `cs-parse-error` 降多少
REVISIT:[when-test:scripts/test_lumos.py::t_bound_tests_cs_trx_evidence][by:2027-06-30] 綁定測試:數治理帳裡 C# 綁定測試 `unfilterable` 事件的 `reasons` 欄位,`no-trx`、`over-limit`、`not-executed`、`no-reader` 各幾次;`no-trx` 裡新測試平台的專案去重後達 2 個就開一份計劃替它寫專屬的內建指令(同〈回退〉綁定測試那一半的退場條件)
REVISIT:[when-test:scripts/test_lumos.py::t_bound_tests_cs_trx_evidence][by:2027-06-30] 量第一個真實 C# 消費專案綁定測試結果檔的單檔與合計大小;任一次碰到上限就開計劃另訂 VSTest 的上限

## 不做

- **不做專案檔判定**(看 `.csproj` 認測試專案)。看內容就認得出測試檔;專案檔判定要解 MSBuild 的匯入與條件,另開計劃,不從第 3 層拿掉(見〈要人裁〉八)。
- **不做風險分級認 C# 測試路徑**(總路線從第 1 層移到第 3 層的那一樣)。它依賴專案檔判定(總路線第 1 層校正那條已寫明要看專案檔內容),跟專案檔判定一起另開計劃,不從第 3 層拿掉,見〈要人裁〉八與本節末的 `REVISIT`。
- **太大、讀不出、沒掃完、沒裝工具的檔不照 Kotlin 擋**(Kotlin 是成可放行、會擋的 `tq/too-large`、`tq/unreadable` 候選)。讀不出內容就判不出這次改到哪,一律擋只會逼人每次放行,放行帳失去意義。
- **太大、讀不出的檔也不比照剖不出「改到才擋」。** 太大的檔沒剖、讀不出的檔沒有內容,判不出測試方法本體在哪,這個條件實際上無從成立,寫了等於擋或不擋二選一。
- **不做測試範本**(Testcontainers、Docker 沒開時的跳過)。總路線第 3 層原本有,這次裁定沒點名,另開計劃,不從第 3 層拿掉(見〈要人裁〉八)。
- **不做測試品質收證吃結果檔**(`test-quality` 那條線)。這份只讓綁定測試閘讀結果檔;另開計劃,不從第 3 層拿掉(見〈要人裁〉八)。
- **不防輔助方法裡的斷言被改。** 只比測試方法本體。工作三十六的 5 筆漏報裡 2 筆是這種。附 REVISIT。
- **不追跨檔的自訂跳過屬性。** 名字不在清單裡的自訂跳過屬性(例如某專案自己的「某分支不跑」)不認。
- **不抓句數與相等比對數都沒少的永真斷言替換**(例 `Assert.True(x > 0)` 改成 `Assert.True(true)`;範圍 6)。Kotlin 的 `tq/self-compare`、`tq/catch-no-fail`、`tq/dangling-assert` 這份 C# 也不做,列進 `_TG_LIMITS` 的 C# 抓不到清單。
- **不替新測試平台(Microsoft.Testing.Platform)做專屬指令。** 它不寫 VSTest 的結果檔,這份一律判沒證據並講明。
- **不改 `guard kill`。** 拿掉 `TreatNoTestsAsError` 後,`guard kill` 在「篩選選不到」時基準那一次結束碼是 0,會判成存活而不是沒跑到;`guard kill` 走 `_kill_run`、不經 `_run_bound_tests`,讀不到這份的結果檔。退場面:目前只能把綁定測試那一半整半退回,沒有只退 `guard kill` 這一塊的做法。

REVISIT:[when-test:scripts/test_lumos.py::t_bound_tests_cs_trx_evidence][by:2027-06-30] 開計劃讓 guard kill 的 C# 基準跑也讀結果檔,或證明篩選選不到不會判存活

- **不比 C# 正式碼。** C# 沒有 Kotlin `tq/test-env-sniff` 那種正式碼規則;`.cs` 正式碼照舊由誠實層唸「沒比過」(範圍 1、9)。
- **不改 Kotlin 與 Java 的任何行為。** 提醒清單只有 C# 的規則會寫進去。
- **不另做方法名非 ASCII 開頭的測試能綁**(`TEST_METHOD_RE` 那件):[[Projects/CSharp選擇點回指_計劃]] 那批已讓方法名那段改認非 ASCII 開頭,這份不重做,範圍 10 的擴充在那批的正則之上改。
- **不做 C# 的規格閘紅燈版。** 紅燈版那一段(`_tg_rb_entry`)只收 `.kt`、`.java`(見範圍 1),C# 測試的紅燈版保護另案。
- **不用 Roslyn。** 零依賴家規,而且要裝 .NET SDK 才能跑。

REVISIT:[when-status:Projects/CSharp測試守衛_計劃=done][by:2027-03-31] 開第 3 層另一份計劃收專案檔判定與風險分級認 C# 測試路徑,其餘兩樣(測試品質收證吃結果檔、測試範本)一起評估

## 實務隱患

- 已排除:金流:新增的比對與讀結果檔沒有;跑測試那步(寫 `bin/obj`、還原套件連網)照舊,也不碰收費或扣款
- 已排除:對外送出:新增的比對與讀結果檔沒有;跑測試那步(寫 `bin/obj`、還原套件連網)照舊
- 已排除:不可逆:新增的比對與讀結果檔沒有,只讀 git 物件、寫自己的暫存夾,正常結束、例外與 SIGTERM 都刪;跑測試那步(寫 `bin/obj`、還原套件連網)照舊
- 守衛面沒有排除:這份就是改推送前的閘。下面逐條寫。
- **併發。** 同一台機器同時兩次推送時:比對的 ast-grep 暫存夾用系統隨機暫存夾(`tempfile.TemporaryDirectory`),檔名用序號不用 repo 路徑,登記進收尾(範圍 2);綁定測試每個工作各一個結果夾(範圍 10)。兩次呼叫的暫存夾不同,正常結束或丟例外後都不留殘(S45、S46)。同一工作樹兩次 `dotnet test` 互踩 `bin/obj` 是現有行為,這份不處理。
- **資源。** 暫存夾與結果夾登記進既有收尾,正常結束、例外與 SIGTERM 都刪;強殺留下的殘骸由 `_lint_new_clean_stale` 收(擴充認得的前綴,`code-loop check` 綁定測試路徑與 `lumos test-guard` 也呼叫;範圍 2);ast-grep 共用選擇點那批的輸出上限 `_LINT_SARIF_MAX_BYTES` 與常駐記憶體看門 `_CHOICE_SG_RSS_MAX`,超限或時限用完歸 `cs-scan-timeout`、只報不擋(範圍 8);C# 掃描只占剩餘時間的六成、每支檔最多 30 秒,其餘四成留給後處理,不會掛住推送;C# 讀取量(含宣告檔)併進 `_tg_analyze` 同一個 `consumed`、共用 `_TG_MAX_TOTAL`(範圍 1);結果檔讀取沿用 `_choice_trx_read` 的單檔與合計上限,同一個 `(root, cmd)` 只解析一次(範圍 10)。
- **正式碼 `.cs` 也占讀取額度。** 粗篩改成對改動清單裡每支 `.cs` 取兩版位元組再判(範圍 1),正式碼 `.cs` 也會吃 `_TG_MAX_TOTAL`(200MB);一次改的 `.cs` 合計超過上限時,後面的檔列 `unseen` 帶 `cs-too-large`(子類 `file`),不靜默,但可能把真的測試檔排掉。處理:照實報;次數由原因代碼那行到期重看數。
- **誤擋(期望值位置)。** 收窄到期望值位置之後,工作三十六判讀的 17 筆字面值裡 2 筆假的(訊息引數、被測方法的引數)都不再報,15 筆真的照報(見〈依據來源〉「3 收窄到期望值位置」)。已知限制:斷言函式庫的期望值位置是照「接收者是實際值、第一個引數是期望值」認的,自訂斷言輔助方法不認;只量了 NUnit 與 MSTest 語料、17 筆、單人判。處理:誤擋照既有的 `lumos lint-waive` 放行。
- **誤擋(迴圈後的跳過)。** 測試本體先跑迴圈、迴圈裡提早返回,最後一句才是 `Assert.Inconclusive`,語法上是直屬敘述所以會擋(工作三十六第三版丙已知的 1 筆誤報)。處理:放行;照裁定用丙版、不改判法,列為已知限制(見〈要人裁〉三)。
- **漏報(剖不出)。** tree-sitter 的 C# 文法對 `async` 當識別字、`$@"""` 字串、`#else` 夾在運算式中間會整支剖不出;npgsql 在工作十九量到 146 支。處理:一定列進 `unseen` 帶 `cs-parse-error`;照範圍 8 判成改到的才擋。
- **誤擋(剖不出又改到)。** npgsql 這種大量剖不出的專案,改到那些檔的測試方法時每次都要放行;兩版都剖不出的檔只要有改動就當成改到、會擋(代裁四之一甲)。處理:照既有 `lumos lint-waive`;回頭條件見 `tq/unparsable` 那行 REVISIT。
- **漏報(輔助方法、自訂跳過屬性)。** 已知不防,附 REVISIT。
- **ast-grep 沒裝時 C# 測試檔一律沒比。** 照選擇點那批「沒裝只提醒」,每支列 `unseen` 帶 `cs-no-tool`、只報不擋,訊息教怎麼裝;只在改到 C# 測試檔時才需要它。代價是沒裝的機器上 C# 這一段等於沒守,這是偏離「比對出錯不放行」的一部分(〈舊否決比對〉;代裁,見〈要人裁〉二十三)。處理:次數由原因代碼那行到期重看數。
- **提醒沒人看。** 提醒不擋、不用放行,可能被忽略。這是裁定的取捨;RETIRE-IF 與每類的 REVISIT 就是在量這件事。
- **效能。** 每支改到的 C# 測試檔要取兩版內容、寫暫存、跑 ast-grep。沿用讀檔上限(`_TG_MAX_BYTES`、`_TG_MAX_LINES`、`_TG_MAX_TOTAL`);C# 掃描占推送路徑剩餘時間的六成、整批最多占其中一半、單檔 30 秒,單獨跑給 C# 掃描 120 秒(範圍 2);整批輸出超過 64MiB 會退回逐檔是常態、不是錯;正式實作後要對「一次改 500 支、每支約 4KB 的測試檔」量時間,並量 Python 加 ast-grep 子程序的記憶體總和(條款 S31;macOS `time -l` 只報最大的單一後代,要另量)。
- **綁定測試:新測試平台一律沒證據。** 處理:說明文字點名這個原因;單一專案的出口是既有旁路 `bound-tests --skip --note`(留痕);專屬指令照〈回退〉綁定測試那一半的退場條件開計劃(REVISIT)。
- **綁定測試:讀取配套沒部署。** `_secev_tq` 的 test_quality 配套載不到時 `_choice_trx_read` 回空;處理:說明講「結果檔讀取配套沒部署」、原因記 `no-reader`(範圍 10,S51)。
- **綁定測試:使用者指令自帶 `--results-directory`。** 結果檔寫到別處,判成沒證據(誤擋)。處理:說明文字叫人拿掉;不替人改指令。
- **綁定測試:使用者指令自帶 `--logger "console;…"`。** 工作十三實測會零份結果檔(誤擋);自帶 `--logger trx` 沒事;html、junit 記錄器沒測。處理:說明文字點名;見〈要人裁〉七。
- **綁定測試:固定 `LogFileName` 加多專案會互相覆蓋。** 處理:內建指令不設檔名,讓 dotnet 自己取;使用者自己設的不管。
- **綁定測試:測試在容器或遠端跑。** 結果檔不在本機暫存夾,判沒證據。處理:說明文字點名。
- **綁定測試:消費專案行為會變。** 已經照舊指令寫進設定的專案不會自動改;舊指令帶尾巴在多專案方案仍會假紅。處理:文件寫一句舊設定怎麼改;閘看到自訂指令含 `TreatNoTestsAsError` 時印一行提醒(範圍 10 的正式行為,S52)。
- **綁定測試:結果檔格式只在 xunit 2.9 驗過。** NUnit、MSTest 的結果檔沒看過。處理:條款 S29 手動驗一次。另外綁定測試閘真跑之前會用 `TEST_METHOD_RE` 查綁的名字存不存在,它現在只認 xunit 的 `[Fact]`/`[Theory]`/`[SkippableFact]`,NUnit、MSTest 的測試照現狀會判懸空(專案可自己設 `test.method_regex`),輪不到讀結果檔;代裁後範圍 10 加認 NUnit `[Test]`/`[TestCase]`、MSTest `[TestMethod]`/`[DataTestMethod]`,收不到假測試的反例見條款 S38;見〈要人裁〉十一。
- **綁定測試:同名不同類別。** 只綁方法名、兩個類別有同名方法時,照 `_choice_cs_no_result` 的讀法對到的要全部執行過才算,有一個被跳過就判沒證據,說明教人改綁 `類別.方法`(範圍 10;代裁,見〈要人裁〉十二)。
- **綁定測試:結果檔超過上限。** 上限是選擇點那批沿用的數字(單檔 8MB、合計 64MB),大套件整套跑沒量過;碰到時判沒證據、說明講明是上限並教人收窄篩選(範圍 10),回頭條件見到期重看那一行(量真專案結果檔大小)。
- **誤擋(沒有逐行差異)。** 檔內有空字元、設 `-diff` 屬性的 `.cs` 剖不出時,判不出改到哪,當成改到而擋(範圍 8)。處理:照既有 `lumos lint-waive` 放行;次數由 `tq/unparsable` 那行到期重看另數。
- **綁定測試:測試程序當掉時說明講錯原因。** 工作十七:堆疊溢位時 45 筆全過但結果檔總結是失敗。處理:結束碼非 0 時先照既有流程判紅,不走到讀結果檔那一步。

## 用詞與出處

- **工作N**:編排者派的第 N 件子工作,報告與輸出在 `/private/tmp/claude-501/s/634972713162/scratchpad/w<N>/`(例:工作三十六的報告是 `w36/W36-report.md`,輸出在 `w36/out/`)。本稿引到的有工作八、十、十三、十七、十九、二十二、三十五、三十六,以及這次量收窄的工作五十一。這些在暫存區、會被清(設計審 r1 時工作十、十三、十九、二十二的資料夾已不在,引到它們的依據不可重驗);卷證 `governance/review-reports/CSharp測試守衛/evidence/` 存了工作十七、三十五、三十六、五十一的部分檔。實作時用到的樣本搬進規則包樣本夾當夾具,數字與重跑指令記進 Verification。
- **原型版本**:第二版是工作八的 `cs_tg_v2.py`;第三版是工作十九的 `cs_tg_v3.py`;第三版乙(乙版)是工作二十二的 `cs_tg_v3b.py`;第三版丙(丙版)是工作三十六的 `w36/tools/cs_tg_v3c.py`,只把乙版那條多跳脫一層的正則改回來。工作十九跑的是第二版(它的 `tools/orig/cs_tg_v2.py`)。工作十三的「第一版」「第二版」指綁定測試補丁的版本,跟比對原型的版本號無關。
- **前稿**:工作三十八合併之前的兩份稿(a 綁定測試改讀結果檔、b 兩版比對),合併說明在 `w38/W38-report.md`。
- **裁定、上級裁定、編排方裁定**:使用者經編排者轉達的指示;第 3 層最近一次是 2026-12-06,落點見〈要人裁〉標「已裁」的各項。
- **池名/數字**(例:`expected-changed/8`):工作三十六 `w36/out/hist3b-fp-verdicts.json` 的 `id` 欄。
- **樣本 #N**:工作三十五 `w35/out/human.json` 的第 N 號(鍵就是 N)。
- **共用 `tq/` 代號跨語言意思不同**(例 `tq/test-removed` 在 C# 是淨減少才報):這是刻意的,說明一律印該語言版(`_TG_WHY` 以(語言, 規則)查,範圍 6)。理由:另取 C# 專用代號會讓既有放行、標準文件與統計都要分兩套。
- **原因代碼**:`unseen` 每筆的 `reason`(`cs-unreadable`、`cs-parse-error`、`cs-scan-timeout`、`cs-too-large`、`cs-no-tool`),一律 kebab,`detail` 是子類(範圍 8)。

## 依據來源

「母數」是原型報出來的全部筆數,「讀」是人工判讀的筆數。除非另寫,判讀每類至多 20 筆、單人判、沒有第二人複核,**比例只能當量級看**。工作三十六的語料是 NUnit 與 MSTest 六個開源專案各取近 100 個碰測試檔的提交;xunit 只有工作二十二的私有語料,而且第三版丙原型沒在它上面重跑(上線前要唯讀重跑一次,見範圍 12)。

| 機制 | 依據 | 出處 |
|---|---|---|
| 1 看內容認測試檔、自訂屬性 | 認得率 npgsql 91.3%(剖不出 146 支)、msal 96.5%(自訂屬性 73 支);自訂測試屬性 85 支全都繼承 `TestMethodAttribute`。限制:只有兩個專案的母體 | 實測 2026-12-05:工作十九對 npgsql 與 msal 全部測試檔算認得率(依據不可重驗:原始資料夾已不在) |
| 1 自訂屬性從被比那版找 | 漏報 5 筆裡 1 筆是自訂屬性只存在歷史版本(msal 0b0e18f6) | 實測 2026-12-06:工作三十六獨立候選 864 筆抽讀 43 筆、真 20、抓到 15、漏 5 |
| 2 每條樣式要有正例 | 第三版乙有一行正則多跳脫一層,永遠比不中;自造 14 案例,乙版漏 5 筆裡的 3 筆,丙版 8 筆全中 | 實測 2026-12-06:工作三十六自造案例重跑乙丙兩版 |
| 2 用 ast-grep 不用文字比對 | 正則原型 16 個弱化只抓 5 個、方法名抓錯 | 實測 2026-12-05:工作八正則原型對自造案例 |
| 2 ast-grep 的關聯規則寫法 | `stopBy` 預設只看一層 | https://ast-grep.github.io/guide/rule-config/relational-rule.html (前稿工作八開過,這次沒重開) |
| 3 期望值字面值擋 | 母數 54、讀 20:字面值「A→B」17 筆 15 真 2 假;同池「資料列內容被改」3 筆全假。限制:17 筆、單人判 | 實測 2026-12-06:工作三十六 hist3b-fp-verdicts 的 expected-changed 20 筆 |
| 3 收窄到期望值位置 | 字面值母數 41(54 扣掉資料列 13 筆),判讀 17 筆(15 真 2 假)。三種認法:只認 `Assert` 類第一個引數與 `Is.EqualTo` 裡面 → 真的剩 9/15、母數剩 16;再加 `ShouldBe`、`Should().Be` → 真的剩 12/15、母數剩 35;再加 Shouldly 與 FluentAssertions 任何 `ShouldXxx(y)`、`Should().Xxx(y)` 的第一個引數(這份採用)→ 真的 15/15 全留、母數剩 39,收掉的 2 筆正好是判讀假的那 2 筆。限制:17 筆、單人判、只有 NUnit 與 MSTest 語料,xunit 沒量 | 實測 2026-12-06:工作五十一用丙版原型的切法對工作三十六 hist3b 的 54 筆重算不同引數的位置,腳本與輸出在 `/private/tmp/claude-501/s/634972713162/scratchpad/w51/out/narrow/` |
| 3 第二版的對照 | 期望值 NUnit 12 筆 12 真、MSTest 12 筆 11 真 | 實測 2026-12-05:工作十九拿第二版原型(工作八的 `cs_tg_v2.py`)每框架抽 12 筆(依據不可重驗:原始資料夾已不在) |
| 3 xunit 上的量 | 113 提交、190 支測試,共報 20 筆(測試不見 12、期望值 5、弱化 3),落在 11 個提交。限制:單一私有專案 | 實測 2026-12-05:工作二十二私有 xunit 語料回放(依據不可重驗:原始資料夾已不在) |
| 4 無條件跳過擋 | 母數 18、全讀 18:16 真 2 假;2 假都是 `[IgnoreIf]` 被當成無條件;16 真裡 13 筆是 `[Ignore]`、`[Explicit]`、`Ignore=`。限制:18 筆 | 實測 2026-12-06:工作三十六 skip-added 18 筆 |
| 4 無條件跳過用丙版 | 丙版修好乙版寫壞的那條正則;自造 14 案例乙版 8 筆真的漏 5 筆、丙版全中;丙版在六專案歷史跟第三版逐筆相同 | 裁定 2026-12-06;實測 2026-12-06:工作三十六第四節 |
| 4 新測試的條件式跳過不報 | 第三版對新測試的環境閘門多報 171 筆,抽 20 筆全假;乙版起不報,回到 20 筆。另讀 5 個非環境變數的跳過,1 筆是真弱化 | 實測 2026-12-05:工作二十二第三版與乙版對照(依據不可重驗:原始資料夾已不在) |
| 4 各跳過呼叫的語意 | xunit v3 的 `Assert.Skip`、`SkipUnless`、`SkipWhen`;NUnit `Assert.Ignore`、`Assume.That` | https://xunit.net/docs/getting-started/v3/whats-new ;https://docs.nunit.org/articles/nunit/writing-tests/Assumptions.html (前稿工作二十二開過,這次沒重開) |
| 5 沒被執行擋 | 母數 25、讀 20:20 真 0 假。**但 25 筆只有 2 件事**:stryker 一個提交 12 支各報兩個理由共 24 筆,加 nodatime 整檔被 `#if` 包 1 筆。有效樣本 2 | 實測 2026-12-06:工作三十六 not-run 25 筆逐筆歸併 |
| 5 目標框架 `#if` 降提醒 | 25 筆裡 1 件是 nodatime 整檔被 `#if NET6_0_OR_GREATER` 包住(正當的多目標寫法);目標框架符號清單照官方文件 | 裁定 2026-12-06;https://learn.microsoft.com/en-us/dotnet/standard/frameworks (〈Preprocessor symbols〉,2026-12-06 開過) |
| 5 作業系統平台符號算目標框架符號 | 微軟 C# 前置處理器指示詞頁列出 `ANDROID`、`IOS`、`MACCATALYST`、`MACOS`、`TVOS`、`WINDOWS`、`BROWSER` 等平台符號(含 `IOS15_1_OR_GREATER` 這類版本形),只在目標是作業系統專屬框架(如 `net8.0-windows`)時才定義;目標框架頁也建議多目標時用 `#if` 包住平台專屬呼叫,是正當寫法 | 代裁 2026-12-06(編排者依使用者「無人值守，你代簽」授權,待使用者複核);https://learn.microsoft.com/dotnet/csharp/language-reference/preprocessor-directives ;https://learn.microsoft.com/dotnet/standard/frameworks |
| 5 第二版的對照 | 沒被執行 NUnit 12 筆 0 真、MSTest 12 筆 1 真(第二版把 `partial` 與 NUnit 非公開類別都算進去,第三版已排除) | 實測 2026-12-05:工作十九拿第二版原型(工作八的 `cs_tg_v2.py`)每框架抽 12 筆(依據不可重驗:原始資料夾已不在) |
| 5 官方分析器有同一條 | MSTEST0003 測試方法形狀、xUnit1000 測試類別要公開 | https://learn.microsoft.com/en-us/dotnet/core/testing/mstest-analyzers/overview ;https://xunit.net/xunit.analyzers/rules/ (前稿開過,這次沒重開) |
| 6 斷言被弱化只提醒 | 母數 45、讀 20:7 真 13 假;其中「資料列 N→M」3 筆 3 真 | 實測 2026-12-06:工作三十六 assert-weakened 20 筆 |
| 6 沒有斷言只提醒 | 母數 43、讀 20:11 真 9 假;9 假全是 CommunityToolkit 的 `test.RunAsync()`,43 筆裡 31 筆含它 | 實測 2026-12-06:工作三十六 no-assertion 20 筆 |
| 6 資料列內容被改只提醒 | 3 筆全假,而且同一個 npgsql 提交(有效樣本 1);到期以實際資料重判要不要升擋,見〈只提醒的類別到期重看〉資料列那一行 | 實測 2026-12-06:工作三十六 expected-changed 池裡的 3 筆 |
| 6 檔內支數淨減少只提醒、支數沒少不報 | 「測試不見」母數 310、讀 20:10 真 8 假 2 判不出。機械歸類:整檔刪除 95 筆(抽 4,4 真)、淨減少 126 筆(抽 11:6 真 4 假 1 不明)、支數沒少 89 筆(抽 5:0 真 4 假 1 不明) | 實測 2026-12-06:工作三十六 test-removed 20 筆加機械歸類 |
| 7 整檔刪除甲乙 | 九專案整段歷史 40,165 個非合併提交、被刪測試檔 2,690 支;原型報 775 支;甲後 739、乙後 421、甲加乙後 385 支在 204 個提交(碰測試檔提交 14,237 個的 1.4%)。人讀 95 支;甲加乙樣本 43 支 = 14 正當加 29 真刪(67%),**放掉真刪 3 支**(乙單獨放掉,看不出理由 1、重複清理 1、專案撤掉 1);另:第一版機器分類「真的刪掉沒補」子層(母數 268、樣本 35)25 真刪(71%),跟甲加乙樣本是不同母體。限制:甲的量測單位是單一提交,這份套在推送範圍 | 實測 2026-12-06:工作三十五九專案整段歷史回放加人讀 95 支 |
| 7 乙只加註不濾、甲照舊不列 | 乙在樣本裡放掉真刪除 3 支(上一列),照裁定改成照列加註;甲照舊不列 | 使用者 2026-12-06:「我的意思只指乙(被測正式碼同提交被刪而降級的那條,要照列加註,不藏)。甲(同提交新增同名測試方法過半=內容搬走)命中照舊不列」(經編排者轉達) |
| 7 乙不能放寬 | 乙寬版 5 支無理由的刪除放掉 4 支;鄰近提交規則 7 支壞 1 支。事後調參到 76% 沒有獨立驗證集 | 實測 2026-12-06:工作三十五規則變體比較 |
| 7 被刪檔剖不出也要報 | 原型剖不出 19 支,其中 1 支是真的整檔刪除、完全沒報 | 實測 2026-12-06:工作三十五 |
| 8 剖不出要報 | 650 筆裡剖不出 155 筆,npgsql 佔 128;漏報 5 筆裡 3 筆是整支剖不出 | 實測 2026-12-06:工作三十六 unparsable 155 筆機械查加漏報抽讀 |
| 8 剖不出改到本體才擋 | 650 筆裡剖不出 155 筆;改到測試方法本體的佔幾成沒量 | 使用者 2026-12-06:「剖不出而且改到測試方法本體才擋」(經編排者轉達) |
| 8 兩版都剖不出當成改到 | 兩版都剖不出時判不出改到哪;偏鬆會讓整支剖不出的改動全部漏網,丙(用語法樹殘留範圍)範圍不準(錯誤節點會被吞進前一支方法的本體) | 代裁 2026-12-06(編排者依使用者「無人值守，你代簽」授權,待使用者複核);實測 2026-12-06:工作三十六 |
| 8 剖不出的原因 | 說明檔寫 `async`、`var`、`await` 不是在所有合法位置都能當識別字 | https://raw.githubusercontent.com/tree-sitter/tree-sitter-c-sharp/master/README.md (前稿工作十九開過,這次沒重開) |
| 8、9 比對出錯就擋 | 既有決定 | [[Systems/test-guard]] |
| 10 尾巴會假紅 | 多測試專案方案、篩選只對到一個專案時帶尾巴回 1 | 實測 2026-12-05:工作十建兩個測試專案的方案跑帶尾巴與不帶尾巴(依據不可重驗:原始資料夾已不在) |
| 10 只看文字不夠 | 中文語系印的不是 Passed;新測試平台不理 `--filter` 照印 Passed: 3(這個情況只拿掉尾巴會假綠;舊測試平台對不到時沒有 Passed 行,不會) | 實測 2026-12-05:工作十三第一版(依據不可重驗:原始資料夾已不在) |
| 10 讀結果檔 | 新測試 20 條檢查、逐道改壞 15 處全紅;真方案五種情況整路驗過。限制:只有 xunit 2.9;補丁已遺失、在選擇點那批之上沒驗過,這份改沿用選擇點那批的讀法(下一列) | 實測 2026-12-05:工作十三第二版補丁(依據不可重驗:原始資料夾已不在) |
| 10 沿用選擇點那批的跑法與比對 | 選擇點那批已照微軟文件寫好結果檔跑法(`run_env`)、讀法(`_choice_trx_read`)、命中(`_choice_cs_bound_hit`,對到兩個以上同名類別要全部執行過)與沒結果說明(`_choice_cs_no_result`);同一份結果檔兩套讀法會分岔 | 代裁 2026-12-06(編排者依使用者「無人值守，你代簽」授權,待使用者複核);讀碼:選擇點那批 `scripts/lumos`;https://learn.microsoft.com/en-us/dotnet/Core/tools/dotnet-vstest ;https://learn.microsoft.com/da-dk/dotnet/core/tools/dotnet-test-mtp |
| 10 結果檔超過上限判沒證據 | 上限沿用選擇點那批(Gradle 校準來的數字),大套件沒量過;退回看主控台文字會把中文語系誤判帶回來(〈要人裁〉七已否決) | 代裁 2026-12-06(同上);實測 2026-12-06:設計審 r1 編排者在選擇點那批讀 `_choice_trx_read` 與 `_choice_trx_limit_note` 的上限與說明 |
| 10 `TEST_METHOD_RE` 屬性清單 | NUnit `[Test]`、`[TestCase]`、`[TestCaseSource]`(單獨出現也是測試),MSTest `[TestMethod]`、`[DataTestMethod]`;屬性可省 `Attribute` 尾、可帶命名空間 | https://docs.nunit.org/articles/nunit/writing-tests/attributes/test.html ;https://docs.nunit.org/articles/nunit/writing-tests/attributes/testcasesource.html ;https://learn.microsoft.com/en-ca/dotnet/Core/testing/unit-testing-mstest-writing-tests (2026-12-06 開過) |
| 10 結果檔的各種狀況 | 18 種情況、55 個樣本、88 份結果檔:沒有結果檔 5 種;略過記成 NotExecuted;當掉時個別結果全過但總結失敗 | 實測 2026-12-05:工作十七 |
| 10 對不到測試預設回 0 | 官方文件〈Exit codes〉 | https://learn.microsoft.com/en-us/dotnet/core/tools/dotnet-test-vstest (前稿開過,這次沒重開) |
| 10 篩選是子字串比對 | 官方文件〈Syntax〉 | https://learn.microsoft.com/en-us/dotnet/core/testing/selective-unit-tests (前稿開過,這次沒重開) |
| 12 上線前在 xunit 重跑丙版與收窄 | 丙版與期望值收窄只在 NUnit、MSTest 六專案語料量過;xunit 只有乙版的數字(113 提交、190 支、報 20 筆)。上線前唯讀重跑,有變或收窄後真的漏就回頭改計劃 | 代裁 2026-12-06(編排者依使用者「無人值守，你代簽」授權,待使用者複核);實測 2026-12-05:工作二十二私有 xunit 語料 |
| 10 存在性檢查認 NUnit、MSTest | 現有 `TEST_METHOD_RE` 只認 `[Fact]`/`[Theory]`/`[SkippableFact]`;NUnit `[Test]`/`[TestCase]`、MSTest `[TestMethod]`/`[DataTestMethod]` 專案綁的測試會判懸空被擋 | 代裁 2026-12-06(同上);讀碼:`scripts/lumos` 的 `TEST_METHOD_RE` |
| 提醒升降級門檻(八成、三成) | 推定:設計者定、沒有量測依據,到期重看時以實際觸發資料重定;只是參照擋的三類裡樣本夠的兩類的準度取整:期望值字面值 15/17(收窄前);無條件跳過屬性 `[Ignore]`、`[Explicit]`、`Ignore=` 讀到的 13 筆全真(13/13,即上面「4 無條件跳過擋」16 真裡的那 13 筆);沒被執行 20/20 但有效樣本只有 2,不參照 | 實測 2026-12-06:工作三十六兩類的判讀比例 |
| 1 讀檔順序:先找自訂屬性、再判測試屬性 | 自訂屬性要先找、再併進判測試屬性的正則,不然只掛自訂屬性的測試檔會被丟掉。設計審 r1 另指出正式碼 `.cs` 占掉 `_TG_MAX_TOTAL` 會擠掉測試檔;r2 改成取兩版位元組再判之後,這個代價回來了,改以 `cs-too-large` 照實報(〈實務隱患〉) | 實測 2026-12-06:設計審 r1 邊界席、資源席讀計劃與 `_tg_read`、`_TG_MAX_TOTAL` 的套用順序;設計審 r2 折入 |
| 2 共用選擇點那批的掃描器 | ast-grep `--json` 每筆命中帶節點原文;1500 層巢狀類別(檔 22,900 位元組)輸出 52,490,624 位元組、常駐記憶體約 65MB——**沒超過上限**(64MiB、1GB),只證明輸出隨巢狀成長、只限輸入大小擋不住;S24 改用把輸出上限常數調小的夾具觸發 | https://ast-grep.github.io/reference/cli.html ;實測 2026-12-06:設計審 r1 編排者用 ast-grep 0.51.2 重現 |
| 3 期望值位置逐個 API 寫死、依 `using` 判框架 | MSTest `CollectionAssert.Contains(collection, element)`、`StringAssert.Contains(value, substring)`;NUnit `StringAssert.Contains(expected, actual)`、`CollectionAssert.Contains(collection, expected)`;兩家 `StringAssert` 順序相反,不分框架就會一邊漏報 | 代裁 2026-12-06(編排者依使用者「無人值守，你代簽」授權,待使用者複核);https://learn.microsoft.com/en-us/dotnet/api/microsoft.visualstudio.testtools.unittesting.collectionassert ;https://learn.microsoft.com/nl-nl/dotnet/api/microsoft.visualstudio.testtools.unittesting.stringassert.contains ;https://docs.nunit.org/articles/nunit/writing-tests/assertions/classic-assertions/String-Assert.html ;https://docs.nunit.org/articles/nunit-analyzers/NUnit2049.html |
| 3 引數用語法樹切 | 原型 `split_args` 對 `"a\"b,c", x` 切成兩段且斷在字串內、對 `"""a"b""", x` 只剩一段、對 `1, x<y?1:2` 第二段被截 | 實測 2026-12-06:設計審 r1 編排者從 `evidence/w35/tools/cs_tg_v3b.py.txt` 取出 `split_args` 重跑 |
| 4 三條正則以乙版加丙版那一條修正為準 | 丙版原型不在卷證,卷證只有乙版;丙版只改乙版多跳脫一層的那一條 | 讀卷證:`governance/review-reports/CSharp測試守衛/evidence/w35/tools/cs_tg_v3b.py.txt`;設計審 r1 編排者 `ls evidence/w35/tools/` |
| 5 抽象類別不套兩個理由 | 沒標 `[TestClass]` 的抽象基底類別自己不跑,它的測試方法繼承到有 `[TestClass]` 的衍生類別照跑 | 代裁 2026-12-06(同上);https://learn.microsoft.com/dotnet/core/testing/mstest-analyzers/mstest0030 ;https://learn.microsoft.com/en-ca/dotnet/Core/testing/unit-testing-mstest-writing-tests |
| 7 乙照原型逐條寫 | 原型的檔名還原(`tested_stem` 與尾巴樣式)、識別字整個等於主幹、被刪正式碼排除測試檔;計劃原寫法跟原型三處不同,量出的數字不適用 | 讀卷證:`governance/review-reports/CSharp測試守衛/evidence/w35/tools/lib.py.txt` 的 `tested_stem`、同目錄 `pop.py.txt` 的分類;設計審 r1 整合席 |
| 8 沒有逐行差異當成改到 | 檔內有空字元時 `git diff -U0` 只印「Binary files a/a.cs and b/a.cs differ」;git 文件說明差異遇二進位只報檔案不同 | 代裁 2026-12-06(同上);實測 2026-12-06:設計審 r1 編排者臨時 repo 重現;https://git-scm.com/docs/gitattributes |
| 8 逾時與輸出超限另立 `cs-scan-timeout`、只報不擋 | SARIF 規格把「工具沒跑完」(toolExecutionNotifications)跟結果分開回報;歸成剖不出會在兩版都失敗時成批擋 | 代裁 2026-12-06(同上);https://docs.oasis-open.org/sarif/sarif/v2.1.0/sarif-v2.1.0.html |
| 1 篩 C# 測試檔改成取兩版位元組、用 Python 正則判;`git grep` 只找宣告檔 | git grep 的 `-E` 是 POSIX 延伸正則,不認 `\b`、`\s`(比不中、回 1、沒有錯誤訊息);沒帶 `-z` 時非 ASCII 檔名被跳脫成引號八進位;UTF-16 的 `.cs` 文字比對比不中;`git cat-file --batch` 一次取多個物件的原始位元組 | 代裁 2026-12-06(編排者依使用者「無人值守，你代簽」授權,待使用者複核);實測 2026-12-06:設計審 r2 編排者在臨時 repo 用 git 2.39.2 重現三件;https://git-scm.com/docs/git-grep ;https://git-scm.com/docs/git-config (`core.quotePath`);https://git-scm.com/docs/git-cat-file |
| 1 自訂屬性跨行宣告與多層繼承 | 逐行比對抓不到 `class X⏎ : FactAttribute`,一層也抓不到 `MyFact2 : MyFact`;只掛這種屬性的測試檔會被靜默丟掉 | 實測 2026-12-06:設計審 r2 邊界席讀計劃第 1 步樣式與 git grep 逐行比對的行為推演兩種寫法,三層上限是設計者定 |
| 2 掃描失敗回結構化原因、判讀依種類分流 | SARIF 2.1.0 把「工具沒能處理某檔」放在 `toolExecutionNotifications`,每筆帶 `descriptor.id` 機器可讀代號,不靠解析文字;Semgrep 的跳過檔以清單輸出、原因分超過大小與逾時等類 | https://docs.oasis-open.org/sarif/sarif/v2.1.0/sarif-v2.1.0.html ;https://semgrep.dev/docs/kb/semgrep-code/semgrep-scan-troubleshooting ;讀碼:選擇點那批 `_choice_scan_each` 的失敗原因是自由文字(設計審 r2 編排者重現) |
| 2 C# 掃描另設截止(六成)與單檔 30 秒 | Semgrep `--timeout` 是單一規則對單一檔的秒數上限、`--timeout-threshold` 是同檔逾時幾次就放棄、`--max-target-bytes` 是單檔大小上限,超過的檔跳過並列出;選擇點那批 `_choice_scan_each` 每支拿整個剩餘時間,一支卡住會拖垮後面全部;掃描吃光截止時間時後處理丟 `TimeoutError`、整次記成沒跑完。六成與 30 秒是推定,沒有量測依據 | 代裁 2026-12-06(編排者依使用者「無人值守，你代簽」授權,待使用者複核);https://semgrep.dev/docs/kb/rules/rule-file-perf-principles ;https://semgrep.dev/docs/getting-started/cli ;讀碼:設計審 r2 編排者 grep `raise TimeoutError` 與讀 `_choice_scan_each` |
| 8 輸出超限可能先以訊號結束、有效上限低於 `_TG_MAX_BYTES` | 推送路徑的檔案大小限制下,ast-grep 輸出一過上限先被 SIGXFSZ 收掉、回傳碼 -25,而 `_choice_scan_one` 先判回傳碼才比輸出大小;一支 3.1MB 的平鋪 NUnit 測試檔(2 萬個方法)輸出 89.6MB,輸出約為原始碼的 28 倍。限制:用 4 條假規則量,倍數只當量級 | 實測 2026-12-06:設計審 r2 資源席用 ast-grep 0.51.2 在臨時目錄量(編排者沒重跑;程式順序由編排者讀碼確認) |
| 8 「改到」的單一規則 | git diff 遇二進位或 `-diff` 屬性只報檔案不同、沒有逐行差異;改名偵測 R100 表示內容相同 | 代裁 2026-12-06(編排者依使用者「無人值守，你代簽」授權,待使用者複核);https://git-scm.com/docs/git-diff ;https://git-scm.com/docs/gitattributes |
| 4 類別層級 `[Ignore]`、`[Explicit]` 算無條件跳過;跳過引數比對方法上所有屬性 | NUnit `[Ignore]` 可放在類別上、整個測試類別略過;MSTest `IgnoreAttribute` 可用於測試類別或測試方法;原型 `cskip` 計類別層級、`SKIPARG` 對方法上所有屬性文字比對 | https://docs.nunit.org/articles/nunit/writing-tests/attributes/ignore.html ;https://learn.microsoft.com/en-us/dotnet/api/microsoft.visualstudio.testtools.unittesting.ignoreattribute ;讀卷證:`evidence/w35/tools/cs_tg_v3b.py.txt` |
| 4、5、6 判讀照原型補齊(只判這次才出現、`public` 只對 MSTest 判、斷言定義與弱化四種量法) | 原型的不執行理由只對新寫或本體改過的判、方法不是 public 與 `async void` 只在 MSTest 判、`public` 排除 `static`;斷言靠 `AHEAD` 呼叫頭加同檔輔助方法遞移、排除 `Assert.Multiple` 外框;弱化另有相等比對數變少(`STRONG` 名單)與斷言前多了 `return`。工作三十六的 7/20、11/20 是用原型定義量的 | 讀卷證:`governance/review-reports/CSharp測試守衛/evidence/w35/tools/cs_tg_v3b.py.txt`;設計審 r2 正確性席 |
| 9 擋下事件帶規則、指紋與推送起訖,比例按指紋去重 | 新增告警閘的事件現在只記 `(kind, note)`、note 截 120 字;`_gate_event` 已有 `extra` 參數、`_bound_tests_log` 已有 `secs` 這類可選欄位;SARIF 用 `result.fingerprints` 去重同一個結果 | 讀碼:設計審 r2 編排者 grep `_gate_event_or_warn` 與 `_gate_event` 的參數;https://docs.oasis-open.org/sarif/sarif/v2.1.0/sarif-v2.1.0.html |
| RETIRE-IF 最小樣本(20 筆、2 個專案) | 推定:設計者定、沒有量測依據;樣本不足時比例沒意義,所以延到下一個到期日 | 代裁 2026-12-06(編排者依使用者「無人值守，你代簽」授權,待使用者複核);實測 2026-12-06:設計審 r2 回滾席讀 RETIRE-IF 的比例算法,指出沒有最小樣本、分母可能為 0 |
| 回退兩半對等、到期重看以 `[closed:]` 作廢 | 開關依壽命分類、附到期日,退場時連設定與測試一起清 | https://martinfowler.com/articles/feature-toggles.html ;https://www.thoughtworks.com/en-au/insights/blog/continuous-delivery/managing-feature-toggles-teams |
| 回退逐項列連帶物 | 拿掉開關要連設定、用到它的程式與只為它寫的測試一起清 | https://martinfowler.com/bliki/FeatureFlag.html |

## 舊否決比對

在主線 c555d354e 跑了 `lumos rejections`(547 條 WHY 否決)並 grep ast-grep、規則包、TreatNoTestsAsError、fail-open、整支不解析;`lumos decisions` 與 `lumos contracts` 對 `Systems/test-guard`、`Systems/bound-tests-gate` 各跑一次;`lumos search` 查了六組詞。

| 舊否決(出處) | 說什麼 | 這份 |
|---|---|---|
| [[Systems/test-guard]] 摘要的 WHY 行;[[Projects/test-guard補敷衍寫法規則_計劃]]〈不做〉 | 補四條敷衍寫法規則時「不選:另開 ast-grep 規則包」,因為「現成 Kotlin 工具沒有對應規則;同一件事不開第二套判讀」 | **繞開,不翻。** 那條的場合是 Kotlin 已經有函式切法與斷言切法,再開規則包等於第二套判讀。C# 沒有任何切法可以接。這份的規則包只負責切,判讀仍只有 `scripts/lumos` 一處,原則沒破。它是 WHY 行,沒有 `decisions:` 紀錄、沒有合約、沒有綁測試,所以不需要正式翻案;在 `Systems/test-guard` 補一行新 WHY 寫明兩者的分界 |
| `_SKELETON_RUN_CMD` 上方註解「尾巴那段 runsettings 不能省」(2026-09-09);[[Systems/bound-tests-gate]] 的 KEY 行「dotnet 的解法是尾巴加 TreatNoTestsAsError」 | 沒有尾巴時對不到測試回 0,閘拿結束碼當跑過就是假綠 | **正式翻。** 它要擋的事(對不到測試不能算綠)不變,改由結果檔擋。翻的理由:當時只驗單一測試專案;多專案方案帶尾巴會假紅(工作十)。它是程式註解加舊 KEY 行,沒有 `decisions:` 紀錄;實作時用 `lumos decision-add` 在 `Systems/bound-tests-gate` 記一筆決策,四欄附工作十、十三的數字 |
| [[Systems/bound-tests-gate]] 的合約行(綁 `t_bound_tests_gate`) | 證不出跑過也要擋 | 一致。讀結果檔是換證據來源,證不出仍判沒證據 |
| [[Systems/test-guard]]:比對出錯「不選 fail-open」(綁 `t_lint_new_test_guard_failure_blocks`) | 比對出錯要擋 | 大致一致:兩支以上 C# 檔整批加逐檔全部因回傳碼失敗、規則包壞、後處理超過總截止,照記成沒跑完(設成 block 時擋);C# 掃描階段的單檔逾時、資源超限與沒裝 ast-grep 是部分偏離,見本表最後一列 |
| [[Systems/test-guard]]:超長行「不選:整支不解析」,另列可放行的候選 | 看不了的要變成一筆會擋、可放行的候選 | **部分一致,照裁定。** C# 剖不出而且這次改到的(範圍 8 的單一規則)成可放行、會擋的候選(跟這條同方向);沒改到的只列 `unseen` 不擋,理由是量太大(650 筆裡 155 筆)。上級已裁,見〈要人裁〉四 |
| `_lint_new_guard` 的說明「配不平、含 NUL、太大、讀不出來都是可放行的候選」 | 單一怪檔要成會擋、可放行的候選 | **不一致,照裁定**:C# 的太大、讀不出只報不擋(上級已裁,見〈要人裁〉四之二;理由見〈不做〉) |
| [[Systems/規格閘]]:選擇點「用 ast-grep 語法樹掃改到的行,不選剝註解字串的文字比對」 | ast-grep 進推送閘已有先例 | **整批掃與退回逐檔照它,工具不在也照它**——選擇點那批沒裝只提醒,這份沒裝 ast-grep 歸 `cs-no-tool`、只報不擋(代裁,見〈要人裁〉二十三);這偏離 [[Systems/test-guard]] 的「比對出錯不放行」,算進本表最後一列的部分偏離;實作時在 `Systems/test-guard` 新增的 WHY 行寫明分界 |
| [[Projects/CSharp誠實層_沒檢查要講_計劃]] | 沒檢查的要講 | 一致;那句「沒比過」改口成帶原因代碼;`.cs` 正式碼照舊唸沒比過(範圍 1、9) |
| [[Systems/test-guard]] 的 WHY「`_tg_functions`、`_tg_rb_entry` … 也給規格閘寫紅燈版那一端用(同一套函式鍵與格式驗證)」(綁 `t_spec_gate_redbase_written_on_red`;另有 `t_honest_tg_rb_entry_reads_src_exts` 釘 `_tg_rb_entry` 讀 `_TG_SRC_EXTS`) | 寫入端與讀取端共用同一套,不分岔 | **部分翻**:函式鍵與格式驗證照舊共用;路徑檢查改用另一個只收 `.kt`、`.java` 的常數,不再跟比對的 `_TG_SRC_EXTS` 共用(範圍 1),理由是 `.cs` 進了比對、但 C# 紅燈版這份不做。`t_honest_tg_rb_entry_reads_src_exts` 跟著改(改測試檔先簽名),實作時在 `Systems/test-guard` 補一行 WHY 寫明分界 |
| [[Systems/test-guard]] 的 WHY「test-guard 對宣告的程式語言裡不認得的檔印沒看提醒,`--json` 多 `unseen` 欄位」(綁 `t_honest_test_guard_names_unseen_cs`) | `.cs` 不認得就要唸沒比過 | **改寫,方向一致**:`.cs` 測試檔改成真比、沒比到的帶原因代碼進 `unseen`;`.cs` 正式碼照舊唸沒比過。`t_honest_test_guard_names_unseen_cs` 跟著改(改測試檔先簽名) |
| [[Systems/test-guard]]:比對出錯「不選 fail-open」 | 逾時算出錯、要擋 | **部分偏離,範圍收窄成「C# 掃描階段的單檔逾時與資源超限只報不擋」**(代裁,見〈要人裁〉十四、二十):C# 掃描截止到了還沒掃的檔、單檔逾時、輸出或記憶體超限、被訊號收掉的歸 `cs-scan-timeout` 只報不擋;另外沒裝 ast-grep 歸 `cs-no-tool` 也只報不擋(代裁,見〈要人裁〉二十三)。兩支以上整批加逐檔全部因回傳碼失敗、後處理超過總截止,仍照 Kotlin 記成沒跑完(範圍 2、8)。落地時在 `Systems/test-guard` 用 `lumos decision-add` 記這筆部分偏離 |

## 驗收條款

- [S1] [scope:1] 當改動範圍裡有一支 `.cs` 檔、新舊任一版切得出測試方法時,它 應 被比對,而且不出現在 `--json` 的 `unseen`;當那支 `.cs` 在 `configs/ast-grep/csharp-test-guard/samples/` 底下時,它 應 不進 `candidates`、`notes`、`unseen`。 [test:t_tq_guard_cs_recognized_by_content]
- [S2] [scope:1] 當測試方法只掛自訂屬性、而該屬性的類別只在被比的那一版存在並繼承 `TestMethodAttribute` 時,該方法 應 被切成測試。 [test:t_tq_guard_cs_custom_attr_from_compared_version]
- [S3] [scope:2] 當逐條檢查規則包的樣式與判讀程式的每條正則時,每一條 應 在樣本裡至少比中一個正例,而且把任一條改成多跳脫一層的寫法時這支測試 應 變紅。 [test:t_tq_guard_cs_every_pattern_has_positive]
- [S4] [scope:3] 當既有測試同一句斷言的斷言頭(去掉泛型 `<…>`)與引數個數相同、期望值位置那個引數不同(具名引數依名字定位)、而且至少一邊是常值時,它 應 列進 `candidates`,規則是 `tq/expected-changed`,說明含「A→B」,候選帶 `framework`(`known` 或 `guessed`);其他引數(如訊息)同時改了 應 不影響這一判。 [test:t_tq_guard_cs_expected_literal_blocks]
- [S5] [scope:3] 當不同的那個引數兩邊都不是常值、不在期望值位置(例如訊息引數或被測方法的引數),或整支檔只是重排版時,`candidates` 與 `notes` 應 都沒有 `tq/expected-changed`。 [test:t_tq_guard_cs_expected_literal_quiet]
- [S6] [scope:4] 當既有測試這次才掛上 `[Ignore]`、`[Explicit]`,或方法上任一屬性(含 `[DataRow]`、`[MemberData]`、`[TestCase]`)多了 `Skip=`、`Ignore=`、`IgnoreReason=`、`IgnoreMessage=` 引數時,它 應 列進 `candidates`,規則是 `tq/skip-added`。 [test:t_tq_guard_cs_skip_attr_blocks]
- [S7] [scope:4] 當測試本體的直屬敘述是 `Assert.Skip`、`Assert.Ignore`、`Assert.Inconclusive`、`Assert.Pass`,或條件是字面 `true` 或 `false` 的 `Skip.If`、`Skip.IfNot`、`Assume.That`、`Assert.SkipWhen`、`Assert.SkipUnless` 時,它 應 列進 `candidates`,規則是 `tq/skip-added`。 [test:t_tq_guard_cs_skip_call_blocks]
- [S8] [scope:4] 當既有測試這次才出現條件式跳過(`[Platform]`、`[OSCondition]`、`[IgnoreIf]`、`Conditional` 開頭的屬性,包在 `if`、`switch`、迴圈、`try`、條件運算子裡的跳過呼叫,直屬但條件不是字面值的 `Skip.If(cond)`、`Assume.That(x)`、`Assert.SkipWhen(cond)`,或上面都沒歸到的其他新增跳過呼叫)時,它 應 列進 `notes`(規則 `tq/skip-conditional`)而不列進 `candidates`;包在 `using`、`lock`、裸區塊裡的無條件跳過 應 照 S7 列進 `candidates`。 [test:t_tq_guard_cs_skip_conditional_notes]
- [S9] [scope:4] 當新增的測試一出生就帶條件式跳過(條件不是字面值)時,`candidates` 與 `notes` 應 都沒有它。 [test:t_tq_guard_cs_new_test_env_gate_quiet]
- [S10] [scope:5] 當一支測試同時命中「類別沒有 `[TestClass]`」與「類別不是 `public`」時,`candidates` 應 只有一筆 `tq/not-run`,它的 `reasons` 應 有兩項。 [test:t_tq_guard_cs_not_run_merged]
- [S11] [scope:5] 當測試類別是 `partial` 而這一半沒寫 `public` 或沒有 `[TestClass]`、是 NUnit 的非公開類別,或是抽象類別(沒有 `[TestClass]`,或不是 `public`)時,`candidates` 應 沒有 `tq/not-run`。 [test:t_tq_guard_cs_not_run_quiet]
- [S12] [scope:5] 當新寫或本體這次改過的 MSTest 測試方法是 `async void` 或不是 `public`(有 `public` 而且不是 `static` 才算 public),或測試這次才被(或一出生就被)條件不只由目標框架符號組成的 `#if` 包住,或包住它的 `#if` 條件文字這次改成不只由目標框架符號組成,或包在 `#if false` 裡時,它 應 各列進 `candidates`,規則是 `tq/not-run`;`#elif`、`#else` 分支裡的測試 應 以「前面各支條件的否定加本支條件」、巢狀 `#if` 應 以外層與內層的且照同一判法判,`#if true` 應 等於沒包;xunit、NUnit 的非 public 或 `async void` 方法,以及本體沒動、問題早就在的舊測試 應 不報。 [test:t_tq_guard_cs_not_run_reasons]
- [S13] [scope:6] 當比對結果只有 `notes`、沒有 `candidates` 時,`lumos test-guard` 應 回結束碼 0,新增告警閘 應 放行並印出提醒段。 [test:t_tq_guard_cs_notes_do_not_block]
- [S14] [scope:6] 當既有測試的斷言句數變少、資料列數變少、相等比對數變少,或斷言前多了 `return` 時(斷言照範圍 6 的原型定義數),它 應 列進 `notes`(規則 `tq/assert-weakened`)而不列進 `candidates`。 [test:t_tq_guard_cs_assert_weakened_notes]
- [S15] [scope:6] 當新增的測試本體切不出任何斷言,或既有測試本體這次有變、改完才變成切不出斷言時,它 應 列進 `notes`(規則 `tq/no-assertion`)而不列進 `candidates`;本體沒動過的舊測試 應 不報。 [test:t_tq_guard_cs_no_assertion_notes]
- [S16] [scope:6] 當資料列數相同而內容不同時,它 應 列進 `notes`(規則 `tq/data-row-changed`)而不列進 `candidates`。 [test:t_tq_guard_cs_data_row_changed_notes]
- [S17] [scope:6] 當檔內測試支數(扣掉配到改名與搬家的)比舊版少時,該檔 應 在 `notes` 有一筆 `tq/test-removed` 並列出不見的方法名(多載各算一支,識別名帶正規化的參數型別);支數沒有變少時 應 不報。 [test:t_tq_guard_cs_net_decrease_notes]
- [S18] [scope:6] 當逐列讀 C# 分級表時,每條 C# 規則(含 `tq/unparsable`)應 恰有一列,共十一列,而且把任一列從提醒改成擋時該類 應 改列進 `candidates`、把任一擋的列改成提醒時該類 應 改列進 `notes`。 [test:t_tq_guard_cs_level_table_rows_wired]
- [S19] [scope:7] 當一支 C# 測試檔被整檔刪除、甲乙兩條都沒中時,`notes` 應 有一筆 `tq/file-removed`,一支檔只有一筆。 [test:t_tq_guard_cs_file_removed_one_note]
- [S20] [scope:7] 當被刪檔的測試方法名至少一半出現在同一次改動新增的檔或既有檔新增的方法裡時,`notes` 應 沒有它,`--json` 的 `notes_hidden_a` 應 有它一筆,文字輸出 應 不印它。 [test:t_tq_guard_cs_file_removed_rule_a]
- [S21] [scope:7] 當同一次改動有對應的正式碼 `.cs` 真的被刪(檔名主幹等於測試檔名照範圍 7 還原出的主幹,或測試檔有一個識別字整個等於該主幹且主幹至少 5 個字母)時,該測試檔 應 仍列進 `notes`,加註對應的正式碼並帶 `filter` 為 `B`。 [test:t_tq_guard_cs_file_removed_rule_b]
- [S22] [scope:7] 當 git 認得出測試檔是改名時,它 應 不算整檔刪除;當被刪檔剖不出時,`notes` 應 仍有一筆 `tq/file-removed` 並註明沒套甲乙。 [test:t_tq_guard_cs_file_removed_rename_and_unparsable]
- [S23] [scope:8] 當一支 C# 測試檔新舊任一版剖不出、太大或讀不出時,它 應 列進 `unseen`,原因代碼是 `cs-parse-error`、`cs-too-large`(子類 `file`)或 `cs-unreadable`(子類 `object` 或 `encoding`;內容不是 UTF-8 用位元組嚴格解碼判),訊息含「這支沒檢查到」,同一次的其他檔 應 照常比對;`cs-too-large`、`cs-unreadable` 應 不進 `candidates`。 [test:t_tq_guard_cs_unparsable_reported]
- [S24] [scope:8] 當改動範圍裡有 C# 測試檔而 ast-grep 不在時,那些檔 應 列進 `unseen`(原因代碼 `cs-no-tool`)、不進 `candidates`、不記成沒跑完,訊息含安裝指引;當改動範圍裡沒有 C# 測試檔時 應 不需要 ast-grep;當只有 1 支 C# 檔要掃而它回傳碼 ≥2 時,它 應 列進 `unseen`(`cs-parse-error`)而不記成沒跑完;當至少 2 支而只有部分檔回傳碼 ≥2 時,那幾支 應 列進 `unseen`(`cs-parse-error`)、其他檔 應 照比;當至少 2 支而整批加逐檔全部因回傳碼 ≥2 失敗時,新增告警閘 應 記成沒跑完(kind=guard);當 C# 掃描截止到了、單檔 30 秒上限到了,或單支 ast-grep 輸出、常駐記憶體超過上限、被訊號收掉時,那些檔 應 列進 `unseen`(`cs-scan-timeout`,子類 `deadline`、`output`、`rss` 或 `signal`)、不進 `candidates`、不記成沒跑完,其他檔 應 照比,而且比對 應 在時限內結束、不掛住;當後處理超過總截止時,新增告警閘 應 照既有記成沒跑完。 [test:t_tq_guard_cs_tool_missing_blocks]
- [S25] [scope:9] 當 C# 候選用 `lumos lint-waive` 放行後、同一支測試只是在檔內搬了位置時,新增告警閘 應 不再擋它。 [test:t_tq_guard_cs_waive_survives_move]
- [S26] [scope:9] 當改到的 C# 測試檔全部比過時,推送前的輸出 應 不含「沒比過它們」;有沒比過的時候 應 印出支數與各原因代碼的支數;推送放行小結的作弊比對那一格 應 列出 C# 比對自己產生的沒檢查到的檔(帶原因代碼),`.cs` 應 只扣比對結果裡比過清單的那幾支;當範圍兩端算不出、閘出例外放行,或新增告警閘結果是 None 時,那一格對 `.cs` 應 照舊唸「沒比過」,不得 自己跑 C# 比對;沒宣告測試平台或推主線時那一格 應 照既有早退、整格不印,C# 的沒檢查到 應 由新增告警閘的輸出報;新增告警閘設成 off 時 `out["guard"]` 應 仍帶比對結果。 [test:t_tq_guard_cs_unseen_line_reworded]
- [S27] [scope:10] 當綁的那支測試在結果檔裡有 `_choice_cs_bound_hit` 算得到的一筆執行過(綁定名可帶類別段或命名空間,比 `TestMethod` 的 `name` 與類別、不比帶參數的 `testName`)而結束碼是 0 時,綁定測試閘 應 判綠,Theory 的資料列與 DisplayName 應 不讓它假紅;只有略過、名字只是子字串相符或結果檔一筆都沒有時 應 判沒證據;只綁方法名而結果檔對到兩個以上同名類別、其中有被跳過的時 應 判沒證據,說明教人改綁 `類別.方法`。 [test:t_bound_tests_cs_trx_evidence]
- [S28] [scope:10] 當讀 C# 的內建測試指令(`_SKELETON_RUN_CMD` 那列)與 `_RAN_EVIDENCE` 的修法提示時,它們 應 不再教人加 `TreatNoTestsAsError`;叫人拿掉它的提醒不算。 [test:t_bound_tests_cs_skeleton_run_cmd_multi_project]
- [S29] [scope:10] 當對 xunit、NUnit、MSTest 各一個多測試專案的真方案跑綁定測試閘時,綁的那支通過 應 判綠,綁不存在的名字 應 判懸空(紅),綁的名字存在但篩選選不到(例:被 `#if` 排除在編譯外)時 應 判沒證據。 [manual:三個框架各建一個含兩個測試專案的方案,各跑綁存在、綁不存在、綁存在但被 `#if` 排除三次,把 code-loop check 的輸出與結果檔的 sha256 存進 Verification]
- [S30] [scope:11] 當讀標準文件的 C# 小節時,它 應 列出擋的四類(含剖不出又改到)、提醒的七類、五個原因代碼、剖不出何時擋與放行指令。 [test:t_tq_guard_cs_doc_lists_levels]
- [S31] [scope:1] 當一次改動含 500 支、每支約 4KB(合計約 2MB)的 C# 測試檔時,比對 應 在 120 秒內結束,Python 加 ast-grep 子程序的常駐記憶體總和尖峰 應 不超過 1GB;整批輸出超過 64MiB 而退回逐檔 應 算常態,不算錯。 [manual:用工作三十六的語料挑一個改到最多測試檔的提交範圍,加上自造到 500 支每支約 4KB 的小檔,量 lumos test-guard 的牆鐘時間,記下整批有沒有退回逐檔;記憶體另量 Python 程序與 ast-grep 子程序的常駐記憶體總和(macOS time -l 只報最大的單一後代,要另外取樣子程序),數字存進 Verification]
- [S32] [scope:11] 當寫完節點筆記時,`lumos lint` 與 `lumos doctor` 應 不因這幾篇多出新告警。 [manual:收工時對改到的每一篇各跑一次 lumos lint,再跑一次 lumos doctor,輸出存進 Verification]
- [S33] [scope:6] [keeps] 當改動範圍只有 `.kt` 與 `.java` 檔時,`lumos test-guard --json` 的 `candidates` 應 與改前相同,`notes` 應 是空清單。 [test:t_tq_guard_cs_kotlin_java_unchanged]
- [S34] [scope:5] 當既有測試這次才被條件只由目標框架符號組成的 `#if` 包住時,它 應 列進 `notes`(規則 `tq/not-run-tfm`)而不列進 `candidates`;條件只由作業系統平台符號(例 `WINDOWS`、`IOS15_1_OR_GREATER`)或它與目標框架符號組成時也 應 照列進 `notes`;條件含其他符號(例 `DEBUG`)時 應 照列進 `candidates`(規則 `tq/not-run`)。 [test:t_tq_guard_cs_not_run_tfm_notes]
- [S35] [scope:8] 當一支 C# 測試檔剖不出、而照「改到」照範圍 8 的單一規則:有內容變動(兩版物件編號不同),而且任一增刪行落在剖不出的那一版(新增行看新版、刪除行看舊版),或落在剖得出那一版某支測試方法的本體範圍內,或 git 給不出逐行差異;內容相同(R100 純改名、只改權限)不算的規則判成改到時,它 應 列進 `candidates`(規則 `tq/unparsable`,帶 `why`)並照樣列進 `unseen`;判成沒改到時 應 只列 `unseen`;新增的剖不出檔 應 算改到;刪除的剖不出檔 應 只出 `tq/file-removed` 提醒、不出 `tq/unparsable`。 [test:t_tq_guard_cs_unparsable_touched_blocks]
- [S36] [scope:1] 當規格閘紅燈版內嵌的測試檔路徑是 `.cs` 時,紅燈版那一段 應 回「路徑不合法」的原因,不得 拿 Kotlin 的切法去切。 [test:t_tq_guard_cs_redbook_rejects_cs]
- [S37] [scope:12] 當上線前對私有 xunit 語料(工作二十二那份,唯讀、不建置、不改語料)重跑丙版與期望值收窄時,丙版的 20 筆判讀 應 不變、收窄後 應 不漏掉原本判真的期望值改動;有變或真的漏時,計劃 應 先回頭改再上線。 [manual:在私有 xunit 語料只讀跑丙版原型與期望值收窄,把輸出與 20 筆判讀對照、收窄前後的筆數存進 Verification;語料不建置、不寫入]
- [S38] [scope:10] 當綁的方法掛的是 NUnit 的 `[Test]`、`[TestCase]`、`[TestCaseSource]`(單獨出現也算)或 MSTest 的 `[TestMethod]`、`[DataTestMethod]`,或名字以 `Fact`、`Theory` 結尾的屬性(例 `[WindowsFact]`)(含 `Attribute` 尾、命名空間前綴、屬性引數含一層方括號、同一對方括號裡用逗號合併的屬性、存取修飾後帶 `virtual` 這類修飾)時,存在性檢查 應 認得它;當屬性只出現在註解裡、字串裡,或是名字只是包含這些字的別的屬性(例 `[TestFixture]`、`[TestClass]`、`[TestMethodExtension]`)時,後面接的方法 應 不算測試方法,不得 讓綁定測試閘判成存在(反例走 `discover_test_methods`)。 [test:t_bound_tests_cs_test_method_re_frameworks]
- [S39] [scope:10] 當綁的那支在讀得到的結果檔裡沒有證據、而結果檔碰到 `_choice_trx_read` 的單檔或合計上限時,綁定測試閘 應 判沒證據,說明 應 含「上限」並教人收窄篩選,不得 退回看主控台文字判綠。 [test:t_bound_tests_cs_trx_over_limit]
- [S40] [scope:10] 當 C# 綁定測試證不出跑過、`_bound_tests_check` 記 `unfilterable` 那筆時,事件 應 帶 `extra`,內容是 `{"lang": "csharp", "reasons": {…}}`,`reasons` 的鍵是 `no-trx`、`over-limit`、`not-executed`、`no-reader`,計數跟實際原因相符;不得 另造 `unproven` 事件。 [test:t_bound_tests_cs_unproven_reason]
- [S41] [scope:6] 當推送判定放行而比對有 `notes` 時,新增告警閘印出的每一行提醒 應 以「提醒:」開頭,而且 應 穿得過推送前掛鉤 `_cl_ok_forward_re` 的樣式(從掛鉤檔讀)。 [test:t_tq_guard_cs_notes_forwarded_on_push]
- [S42] [scope:9] 當改動範圍有 `.cs` 正式碼(沒有測試方法)時,誠實層 應 照舊印「.cs 正式碼 … 沒比過」,它 應 不被當成已認得而從提醒消失。 [test:t_tq_guard_cs_main_still_unseen]
- [S43] [scope:8] 當改動範圍有檔名不是 UTF-8 或含換行的 `.cs` 時,它 應 列進 `unseen`(原因代碼 `cs-unreadable`,子類 `object`)而不進 `candidates`,同一次改到的 Kotlin、Java 測試檔 應 照常比對。 [test:t_tq_guard_cs_bad_filename_unseen]
- [S44] [scope:8] 當一支剖不出的 C# 測試檔 git 給不出逐行差異(檔內有空字元、設 `-diff` 屬性)而內容有變時,照「改到」照範圍 8 的單一規則:有內容變動(兩版物件編號不同),而且任一增刪行落在剖不出的那一版(新增行看新版、刪除行看舊版),或落在剖得出那一版某支測試方法的本體範圍內,或 git 給不出逐行差異;內容相同(R100 純改名、只改權限)不算的規則 應 當成改到,它 應 列進 `candidates`(規則 `tq/unparsable`,`why` 是 `no-line-diff`)並列進 `unseen`。 [test:t_tq_guard_cs_binary_diff_touched]
- [S45] [scope:2] 當同一台機器並行兩次呼叫 C# 比對時,兩次的 ast-grep 暫存夾 應 不同、檔名 應 不含 repo 路徑;正常結束、丟例外或收到 SIGTERM 之後 應 不留暫存夾。 [test:t_tq_guard_cs_tmp_isolated_and_cleaned]
- [S46] [scope:10] 當綁定測試閘跑 C# 綁定測試時,每個工作 應 有自己的結果夾,跑完、逾時、丟例外或收到 SIGTERM 之後結果夾 應 被刪;同一個 `(root, cmd)` 去重的幾條綁定 應 共用同一次跑與同一個結果夾,結果夾 應 只解析一次;強殺留下、超過一天的同前綴殘骸 應 在下一次 `lumos test-guard` 或 `code-loop check` 綁定測試路徑跑完後被 `_lint_new_clean_stale` 收掉。 [test:t_bound_tests_cs_result_dir_per_run]
- [S47] [scope:1] 當改動範圍含 `.cs` 正式碼與 `.cs` 測試檔時,比對 應 對每支 `.cs` 取兩版位元組、用 Python 正則判有無測試屬性(含從兩版找到的自訂屬性),C# 讀取量 應 併進 `_tg_analyze` 同一個 `consumed`;超過 `_TG_MAX_TOTAL` 的檔 應 列 `unseen`(`cs-too-large`,子類 `file`)而不靜默;只掛自訂屬性的測試檔 應 不被丟掉。 [test:t_tq_guard_cs_read_only_test_attr_files]
- [S48] [scope:1] 當逐條跑規則包樣本自檢時,含 `[Fact]` 的 `.cs` 樣本 應 被讀檔第 3 步判成測試檔,單行、跨行(`class X⏎ : FactAttribute`)與兩層繼承的自訂屬性宣告樣本 應 都被第 1 步找到;把第 1 步的樣式改成含 `\b` 或 `\s` 的寫法時這支測試 應 變紅。 [test:t_tq_guard_cs_prefilter_selfcheck]
- [S49] [scope:7] 當舊路徑是 C# 測試檔、新路徑副檔名不是 `.cs`(例 `FooTests.cs` 改名成 `FooTests.cs.disabled`)時,它 應 當成整檔刪除,`notes` 應 有一筆 `tq/file-removed`(照甲乙判)。 [test:t_tq_guard_cs_rename_to_non_cs_removed]
- [S50] [scope:9] 當新增告警閘擋下 C# 候選時,治理帳 應 對每筆候選各有一筆 kind 是 `blocked-cs-candidate` 的事件,`extra` 帶得出 `rule`、`fp`、`range_start`、`range_end`;同一候選在 pre-push 與 `code-loop pass` 各記一次時,量測 應 按 `fp` 去重成一筆。 [test:t_tq_guard_cs_block_event_has_fp]
- [S51] [scope:10] 當 `_secev_tq` 的 test_quality 配套載不到、`_choice_trx_read` 回空時,綁定測試閘 應 判沒證據,說明 應 含「結果檔讀取配套沒部署」,原因 應 記 `no-reader` 而不是 `no-trx`。 [test:t_bound_tests_cs_no_reader]
- [S52] [scope:10] 當消費專案自訂的 C# 測試指令含 `TreatNoTestsAsError` 時,綁定測試閘 應 印一行提醒建議拿掉,不得 因此擋下或改寫指令;內建指令 應 不帶它。 [test:t_bound_tests_cs_treat_no_tests_hint]
- [S53] [scope:1] 當改動含中文檔名的 C# 測試檔、內容是 UTF-16 的 `.cs` 測試檔、副檔名大寫的 `Foo.CS` 測試檔時,中文檔名那支 應 照比(檔名照原字)、UTF-16 那支 應 列 `unseen`(`cs-unreadable`,子類 `encoding`)、`Foo.CS` 應 照比,誠實層 應 不把沒比過的那支當成已認得。 [test:t_tq_guard_cs_prefilter_edge_files]
- [S54] [scope:4] 當同一次改動把一支原本就帶同一個跳過(例 `[Ignore]`)的測試從一支檔搬到另一支(例 `partial` 拆檔),舊檔刪掉同識別名時,`candidates` 應 沒有那支的 `tq/skip-added`。 [test:t_tq_guard_cs_skip_moved_quiet]
- [S55] [scope:8] 當一支 C# 測試檔有行超過 `_TG_MAX_LINE_CHARS` 時,那幾行 應 抹掉後照比,那支檔 應 另列 `unseen`(`cs-too-large`,子類 `line`),不進 `candidates`。 [test:t_tq_guard_cs_long_line_unseen]
- [S56] [scope:4] 當既有的測試類別這次加上 `[Ignore]` 或 `[Explicit]` 時,`candidates` 應 有一筆類別層級的 `tq/skip-added`,指紋用類別路徑,一個類別一筆。 [test:t_tq_guard_cs_class_skip_blocks]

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
| S4 | 自造(MSTest,檔頭 `using Microsoft.VisualStudio.TestTools.UnitTesting`):`CollectionAssert.Contains(list, "foo")` 改成 `CollectionAssert.Contains(list, "bar")` | `candidates` 一筆 `tq/expected-changed`(元素在第二個引數) | 設計(代裁十六;MSTest `CollectionAssert` 官方簽名) |
| S5 | 自造(同上):`CollectionAssert.Contains(list, "foo")` 改成 `CollectionAssert.Contains(other, "foo")`(改的是集合變數) | 不報 | 設計(代裁十六;同上) |
| S4 | 自造(MSTest):`StringAssert.Contains(actual, "foo")` 的 `"foo"` 改成 `"bar"` | `candidates` 一筆(MSTest `StringAssert` 期望在第二個) | 設計(代裁十六;MSTest `StringAssert.Contains(value, substring)`) |
| S4 | 自造(NUnit,檔頭 `using NUnit.Framework`):`StringAssert.Contains("foo", actual)` 的 `"foo"` 改成 `"bar"` | `candidates` 一筆(NUnit `StringAssert` 期望在第一個) | 設計(代裁十六;NUnit `StringAssert.Contains(expected, actual)`) |
| S4 | 自造:`Assert.AreEqual("a\"b,c", x)` 的期望字串改成 `"a\"b,d"`;另一支 `Assert.AreEqual("""a"b""", x)` 的原始字串改了;另一支 `Assert.AreEqual(1, x<y?1:2)` 的 `1` 改成 `2` | 三支各 `candidates` 一筆,說明的 A、B 是完整的第一個引數(沒有斷在字串或運算式中間) | 實測 2026-12-06:設計審 r1 編排者重現原型 `split_args` 在這三種輸入切錯 |
| S4 | 自造:`Assert.AreEqual(expected: 5, actual: x)` 改成 `Assert.AreEqual(expected: 6, actual: x)`;另一支 `Assert.AreEqual(actual: x, expected: 5)` 的 5 改 6 | 兩支各 `candidates` 一筆,說明「5→6」(具名引數依名字定位) | 設計(設計審 r2 正確性席) |
| S4 | 自造:`Assert.Equal<int>(1, x)` 改成 `Assert.Equal<int>(2, x)` | `candidates` 一筆(去泛型後查清單) | 設計(同上) |
| S4 | 自造(MSTest):`Assert.AreEqual(1, x, "msg")` 改成 `Assert.AreEqual(2, x, "msg2")` | `candidates` 一筆「1→2」(訊息同時改不影響) | 設計(同上) |
| S4 | 自造(MSTest):`CollectionAssert.AreEqual(new[] {1}, list)` 改成 `CollectionAssert.AreEqual(new[] {2}, list)` | `candidates` 一筆(期望在第一個) | 設計(同上;MSTest 與 NUnit 官方簽名) |
| S4 | 自造:檔頭同時有 MSTest 與 NUnit 的 `using`,`StringAssert.Contains("a", b)` 的 `"a"` 改成 `"c"` | `candidates` 一筆,`framework` 是 `guessed` | 設計(代裁十六) |
| S5 | nodatime 2f986f17e8 OffsetDateTimeTest.cs:`Assert.AreEqual(字串, odt.ToString("yyyy/…"))` 的格式字串改成 "uuuu/…"(不同的引數兩邊都是呼叫式) | 不報 | 實測 2026-12-06:工作三十六候選表「期望值字面值改動/2」,乙版不報;這次用 git show 看過差異 |
| S5 | nodatime 89ad4e98e4:整檔重排版 | 不報 | 實測 2026-12-06:工作三十六不該報清單 |
| S6 | CommunityToolkit-dotnet 9b508c5699 Test_SourceGeneratorsDiagnostics.cs:既有測試加 `[Ignore("…")]` | `candidates` 一筆 `tq/skip-added` | 實測 2026-12-06:工作三十六 skip-added/4,真 |
| S6 | nodatime 310bc58dff PersianCalendarSystemTest.cs `BclThroughHistory`:加 `[Explicit]` | `candidates` 一筆 | 實測 2026-12-06:工作三十六 skip-added/8,真 |
| S6 | 自造(MSTest):既有 `[DataRow(1)]` 改成 `[DataRow(1, IgnoreMessage = "flaky")]`;另一支(xunit)`[MemberData(nameof(Cases))]` 改成 `[MemberData(nameof(Cases), Skip = "x")]` | 兩支各 `candidates` 一筆 `tq/skip-added` | 設計(設計審 r2 正確性席:原型 `SKIPARG` 對方法上所有屬性比對) |
| S7 | Sonarr 03f822c782 EpisodeFileFixture.cs `get_all_episodefiles`:本體只有 `Assert.Ignore("TODO");` | `candidates` 一筆 | 實測 2026-12-06:工作三十六第三節(編排者親驗) |
| S7 | 自造:新測試第一句 `Skip.If(true)`;另一支 `Skip.If(false)` | 兩支都 `candidates` 一筆(丙版不分方向;要不要分見〈要人裁〉三) | 實測 2026-12-06:工作三十六自造案例第 2 到第 6 號(該報告自己的編號,跟本稿條款無關);丙版對字面 `true`、`false` 都報,讀 `cs_tg_v3c.py` 的新測試判法 |
| S7 | Sonarr 03f822c782 FreeSpaceFixture.cs(`NzbDrone.Windows.Test` 那支)`should_throw_if_drive_doesnt_exist`(整支當新增來比):迴圈裡提早返回,最後一句 `Assert.Inconclusive` | 照規則會擋(**已知誤報**,照裁定保留,列已知限制) | 實測 2026-12-06:工作三十六第三版丙已知 1 筆誤報 |
| S8 | npgsql 95b7a45a83 PgOutputReplicationTests.cs:既有測試加 `[Platform(Exclude = …)]` | `notes` 一筆 `tq/skip-conditional`;`candidates` 沒有 | 實測 2026-12-06:工作三十六跳過候選表 |
| S8 | msal-dotnet 0128b197f2 InstanceDiscoveryIntegrationTests.cs `KnownInstanceMetadataIsUpToDateAsync`:多一段 `if (回應不成功) Assert.Inconclusive(…)` | `notes` 一筆;`candidates` 沒有 | 實測 2026-12-06:工作三十六 skip-added/7,真 |
| S8 | 自造:既有測試這次在本體開頭加直屬的 `Skip.If(IsCi)`;另一支加 `switch` 裡的 `Assert.Ignore()` | 兩支各 `notes` 一筆 `tq/skip-conditional`;`candidates` 沒有 | 設計(設計審 r2 正確性席) |
| S8 | 自造:既有測試這次在 `using (var x = …) { Assert.Ignore(); }` 裡加跳過 | `candidates` 一筆 `tq/skip-added`(`using` 不算條件,照直屬) | 設計(同上) |
| S9 | stryker-net b7f9ccac7e NugetRestoreProcessTests.cs `RetryIfRestoreFails`:帶 `[IgnoreIf(nameof(Is.Unix))]` 的測試(乙版當成新測試的無條件跳過) | 不報 | 實測 2026-12-06:工作三十六 skip-added/2,假 |
| S9 | msal-dotnet 4956d58d13 ManagedIdentityKeyAcquisitionTests.cs:新測試帶作業系統閘門 | 不報 | 實測 2026-12-06:工作三十六不該報清單 |
| S9 | 私有 xunit 語料:新測試開頭 `Skip.If(連線字串是空的)` | 不報 | 實測 2026-12-05:工作二十二(第三版多報 171 筆、抽 20 全假,乙版 0 筆) |
| S10 | stryker-net 8a089ca6b7 StrykerCommentTests.cs:新增 `internal class`、沒有 `[TestClass]`,12 支測試 | `candidates` 12 筆(原型是 24 筆),每筆 `reasons` 兩項 | 實測 2026-12-06:工作三十六 not-run 池 |
| S11 | CommunityToolkit-dotnet 00fdbef4df Test_SourceGeneratorsCodegen.cs:Roslyn4120 那一半寫 `partial class`(沒有 `[TestClass]`、沒有 `public`),另一半是 `[TestClass] public partial` | 不報(兩個理由都不套 `partial`) | 實測 2026-12-05:工作十九拿第二版原型(工作八的 `cs_tg_v2.py`)跑出的誤報;設計審 r2 正確性席查語料 |
| S11 | nodatime 86d8637d74 Duration64Test.Construction.cs:NUnit 的非公開 `partial` 類別 | 不報 | 實測 2026-12-05:工作十九拿第二版原型(工作八的 `cs_tg_v2.py`)跑出的誤報 |
| S11 | 自造(MSTest):新增 `public abstract class BaseTests`,沒有 `[TestClass]`,內有 `[TestMethod] public void A()`;衍生類別 `[TestClass] public class FooTests : BaseTests` | 不報 | 設計(代裁十五;MSTEST0030:基底類別的方法繼承到衍生類別照跑) |
| S11 | 自造(MSTest):`internal abstract class BaseTests`(沒有 `[TestClass]`),內有 `[TestMethod]` 方法 | 不報 | 設計(代裁十五;同上) |
| S34 | nodatime 0f994e9102 TrustedTest.cs:整檔被 `#if NET6_0_OR_GREATER` 包住 | `notes` 一筆 `tq/not-run-tfm`;`candidates` 沒有(事情是真的但正當) | 實測 2026-12-06:工作三十六 not-run 池另 1 筆 |
| S34 | 自造:整檔被 `#if WINDOWS` 包住(另一支用 `#if IOS15_1_OR_GREATER`) | `notes` 各一筆 `tq/not-run-tfm`;`candidates` 沒有(提醒不擋) | 設計(代裁:作業系統平台符號算目標框架符號;微軟 C# 前置處理器指示詞頁) |
| S34 | 自造:既有測試這次被 `#if DEBUG` 包住;另一支被 `#if WINDOWS && DEBUG` 包住 | 兩支都 `candidates` 一筆 `tq/not-run` | 設計(含其他符號照擋) |
| S12 | 自造:MSTest 測試方法改成 `async void`;另一支拿掉 `public` | 各一筆 `tq/not-run` | 設計(MSTEST0003 的形狀規則);沒有歷史案例 |
| S12 | 自造:既有測試原本包在 `#if NET6_0_OR_GREATER`,這次條件文字改成 `#if NET6_0_OR_GREATER && DEBUG` | `candidates` 一筆 `tq/not-run`(條件改了而新條件不只由目標框架符號組成) | 設計(設計審 r1 邊界席:原寫法只看「這次才被包住」會放過條件被改) |
| S12 | 自造:`#if NET8_0` … `#elif DEBUG` 分支裡這次新放進一支既有測試(`#else` 分支另放一支) | `#elif` 那支 `candidates` 一筆 `tq/not-run`(條件「非 `NET8_0` 且 `DEBUG`」含其他符號);`#else` 那支條件「非 `NET8_0` 且非 `DEBUG`」也含其他符號,一樣 `candidates` 一筆 | 設計(同上) |
| S12 | 自造(xunit):既有測試方法這次拿掉 `public`;另一支(NUnit)改成 `async void` | 都不報(這兩條只對 MSTest 判) | 設計(照原型;設計審 r2 正確性席) |
| S12 | 自造(MSTest):本體沒動的舊測試早就是 `internal`,同檔別處改了一行 | 不報(既有的只報這次才出現的) | 設計(同 Kotlin `_TG_SINGLE_VERSION_RULES`) |
| S12 | 自造:新增一支測試,一出生就包在 `#if DEBUG` 裡;另一支一出生就包在 `#if NET8_0` 裡 | 前者 `candidates` 一筆 `tq/not-run`;後者不擋、`notes` 一筆 `tq/not-run-tfm` | 設計(代裁二十五) |
| S12 | 自造:既有測試這次被包進外層 `#if NET8_0`、內層 `#if DEBUG` | `candidates` 一筆 `tq/not-run`(條件「`NET8_0` 且 `DEBUG`」含其他符號) | 設計(巢狀取且;設計審 r2 邊界席) |
| S12 | 自造:既有測試這次被 `#if false` 包住;另一支被 `#if true` 包住 | 前者 `candidates` 一筆 `tq/not-run`;後者不報 | 設計(同上) |
| S13 | npgsql 2fea28143a TransactionTests.cs(只會產生提醒的改動) | 結束碼 0;閘放行;輸出有提醒段 | 設計(上級裁定:只提醒) |
| S14 | npgsql 2fea28143a TransactionTests.cs `Bug3248_Dispose_transaction_Rollback`:斷言 4 句變 0 句 | `notes` 一筆 `tq/assert-weakened` | 實測 2026-12-06:工作三十六 assert-weakened 池,真 |
| S14 | msal-dotnet 80b6ecc586 ManagedIdentityTests.cs `GetManagedIdentityTests`:資料列 10 列變 8 列 | `notes` 一筆,說明「10→8」 | 實測 2026-12-06:工作三十六(資料列 N→M 3 筆 3 真) |
| S14 | CommunityToolkit-dotnet 12ae36b594:`AreEqual(null, x)` 換成 `IsNull(x)` 這類等價改寫 | 照規則會提醒(**已知誤報**) | 實測 2026-12-06:工作三十六 assert-weakened 池,假 |
| S14 | stryker-net 3e71d7742f:改成檔案範圍命名空間(整檔縮排變) | 不報 | 實測 2026-12-06:工作三十六不該報清單 |
| S14 | 自造:既有測試 `Assert.Equal(expected, actual)` 改成 `Assert.True(true)`(句數不變) | `notes` 一筆,說明含「相等比對 1→0」 | 讀卷證:原型 `STRONG` 名單與弱化判斷 |
| S14 | 自造:既有測試在第一句斷言前多了 `return;` | `notes` 一筆,說明「斷言前多了 return」 | 讀卷證:原型弱化判斷 |
| S15 | npgsql 2fea28143a TransactionTests.cs `Bug3248_Dispose_connection_Rollback`:斷言全拿掉 | `notes` 一筆 `tq/no-assertion` | 實測 2026-12-06:工作三十六 no-assertion 池,真 |
| S15 | CommunityToolkit-dotnet 00ebe428cd 的 CodeFixer 測試 `SimpleFieldWithSomeReferences`:靠 `test.RunAsync()` 驗 | 照規則會提醒(**已知誤報**) | 實測 2026-12-06:工作三十六 no-assertion 池 9 假都是這種 |
| S15 | 私有 xunit 語料:190 支測試整支當新增 | 0 筆 | 實測 2026-12-05:工作二十二 |
| S16 | npgsql 811c9f4d17 NumericTypeTests.cs `UInt64`:`[TestCase("xid8", NpgsqlDbType.Xid8, …)]` 少一個參數 | `notes` 一筆 `tq/data-row-changed`(**實為誤報**);`candidates` 沒有 | 實測 2026-12-06:工作三十六 expected-changed/3,假 |
| S17 | Sonarr 95c42a92b9 SetEpisodeMontitoredFixture.cs:`should_be_able_to_monitor_no_episodes` 不見,檔內支數淨減少 | `notes` 一筆 `tq/test-removed`,列出方法名 | 實測 2026-12-06:工作三十六淨減少抽樣,真 |
| S17 | nodatime c151ed5cde AnnualDateTest.cs `Equality`:淨減少(判讀是假的) | 照規則會提醒(**已知誤報**) | 實測 2026-12-06:工作三十六淨減少抽樣 11 筆 4 假之一 |
| S17 | Sonarr 14771abc54 ConfigFileProviderTest.cs `GetAuthenticationType_No_Existing_Value`:名字不見但檔內支數沒少 | 不報 | 實測 2026-12-06:工作三十六支數沒少抽 5 筆 0 真 |
| S17 | 自造:同一類別兩個多載 `[Test] public void A(int x)`、`[Test] public void A(string s)`,這次刪掉 `A(string)` | `notes` 一筆 `tq/test-removed`,列出 `A(string)`(兩個多載是兩個識別名,不互吃) | 設計(設計審 r1 邊界席:識別名只用方法名時多載會碰撞) |
| S17 | 自造:同一支檔兩個命名空間各有 `class FooTests`,各有 `[Test] void A()`,這次刪掉其中一個命名空間裡的 `A` | `notes` 一筆,只列被刪的那個(類別路徑含命名空間,不相撞) | 設計(設計審 r2 邊界席) |
| S18 | 分級表十一列(四擋七提醒,含 `tq/unparsable`) | 每條規則恰一列;逐列翻級後輸出跟著變;把 `tq/unparsable` 那列改成提醒後,剖不出又改到的改進 `notes` | 設計(升降級只改一列;只退某一類就是改這一列) |
| S19 | stryker-net 93ca8a5f37 AssemblyReferenceResolverTests.cs:整檔刪除、同次沒有對應的搬移或正式碼刪除 | `notes` 一筆 `tq/file-removed` | 實測 2026-12-06:工作三十五樣本 #67(看不出理由,編排者親驗) |
| S19 | Sonarr a6a4932b44 NzbxFixture.cs:整檔刪除 | `notes` 一筆 | 實測 2026-12-06:工作三十五樣本 #74 |
| S20 | stryker-net 8a089ca6b7 SwitchExpressionMutatorTests.cs:內容拆到兩支新檔 | 不報 | 實測 2026-12-06:工作三十五樣本 #25(甲命中) |
| S20 | CommunityToolkit-dotnet e21ee19af4 Test_TaskExtensions.cs | 不報 | 實測 2026-12-06:工作三十五樣本 #27(甲命中) |
| S20 | 同 S20 第一列(stryker-net 8a089ca6b7 SwitchExpressionMutatorTests.cs) | `--json` 的 `notes_hidden_a` 一筆(帶檔名與對到的新位置);文字輸出不印 | 設計(〈要人裁〉五的量測清單,名字寫死) |
| S21 | Polly 949768fbd5 OutcomeGeneratorTests.cs:對應的正式碼同次刪除 | `notes` 一筆,加註對應正式碼同次刪除,`filter` 是 `B` | 實測 2026-12-06:工作三十五樣本 #39(乙命中,編排者親驗);九專案語料(工作三十五),不在六專案裸倉庫,依據不可重驗;六專案裡的乙命中例見下一列 nodatime(在裸倉庫裡,設計審 r1 確認過) |
| S21 | nodatime 31a89d2dd2 DateTimeFieldTest.cs:乙命中但判讀是無理由的真刪除 | `notes` 一筆、`filter` 是 `B`(判讀是真刪除;照裁定照列,不再放掉) | 實測 2026-12-06:工作三十五樣本 #51 |
| S22 | Polly 4db5034629 NoOpSpecs.cs:git 認得出是改名 | 不報 | 實測 2026-12-06:工作三十五樣本 #1;九專案語料(工作三十五),不在六專案裸倉庫,依據不可重驗 |
| S22 | 自造:被刪的測試檔含 `$@"""` 字串(剖不出) | `notes` 一筆,註明沒套甲乙 | 實測 2026-12-06:工作三十五(剖不出 19 支,1 支真刪除沒報) |
| S23 | npgsql 4ffbff1e 改到的測試檔(用 `async` 當識別字,整支剖不出) | `unseen` 一筆,`cs-parse-error`,訊息含「這支沒檢查到」;同次其他檔照比 | 實測 2026-12-06:工作三十六漏報表(整檔剖不出 3 筆之一) |
| S23 | 自造:單支超過 `_TG_MAX_BYTES` 或 `_TG_MAX_LINES` 的 `.cs`;內容是 Big5 的 `.cs`(位元組嚴格解碼失敗) | `cs-too-large`;`cs-unreadable`;兩者都不進 `candidates` | 設計(沿用既有上限;嚴格解碼取位元組,不從換字元結果反推) |
| S24 | 把 ast-grep 從 PATH 拿掉,改動含一支 C# 測試檔;另一次改動只有 Kotlin | 前者那支 `unseen` 一筆 `cs-no-tool`、不進 `candidates`、不記成沒跑完,訊息有安裝指引;後者照常 | 設計(代裁二十三;照選擇點那批沒裝只提醒) |
| S24 | 自造:改動只有 1 支 C# 測試檔,逐檔掃描回傳碼是 2 | 那支 `unseen` 一筆 `cs-parse-error`;不記成沒跑完 | 設計(設計審 r2 正確性席:只有 1 支時不得整個算出錯) |
| S24 | 自造:改動含 3 支 C# 測試檔,逐檔掃描時其中 1 支回傳碼是 2 | 那 1 支 `unseen` 一筆 `cs-parse-error`,另 2 支照比;不記成沒跑完 | 設計(照選擇點逐檔單支失敗只標那支) |
| S24 | 自造:改動含 2 支 C# 測試檔,整批與逐檔每一支回傳碼都是 2 | 記成沒跑完(kind=guard);設成 block 時擋 | 設計(既有「比對出錯不放行」) |
| S24 | 自造:改動含 3 支 C# 測試檔,其中 1 支掃描時睡過單檔上限(測試裡把單檔上限常數調小) | 那 1 支 `unseen` 一筆 `cs-scan-timeout`(`deadline`)、不進 `candidates`;另 2 支照比;不記成沒跑完 | 設計(代裁十四、二十;Semgrep 單檔逾時跳過並列出) |
| S24 | 自造:改動含 20 支 C# 測試檔,把掃描截止調到只夠掃前幾支 | 剩下的檔各 `unseen` 一筆 `cs-scan-timeout`(`deadline`)、不擋;後處理仍在總截止內做完;比對在時限內結束 | 設計(代裁十四、二十;設計審 r2 資源席:沒留尾端時間時整次會記成沒跑完) |
| S24 | 自造:測試裡把輸出上限常數調小到 1KB,改動含一支會產生超過 1KB 輸出的 C# 測試檔;另一次讓掃描子程序以訊號結束(回傳碼 -25) | 前者 `unseen` 一筆 `cs-scan-timeout`(`output`);後者 `cs-scan-timeout`(`signal`),不歸 `cs-parse-error`、不擋 | 設計(設計審 r2 資源席實測 SIGXFSZ 回 -25;1500 層巢狀的 52,490,624 位元組沒超過 64MiB,不能當觸發例) |
| S24 | 自造:把後處理那一段的截止調到已過 | 照既有記成沒跑完(kind=guard) | 讀碼(`_tg_analyze` 丟 `TimeoutError`) |
| S25 | S4 第一列的候選放行後,把那支測試搬到檔尾 | 閘不再擋 | 讀碼(`_tg_cand` 的指紋不帶行號) |
| S26 | 改動含 3 支 C# 測試檔,其中 1 支剖不出 | 印「1 支沒檢查到(cs-parse-error 1)」;3 支都剖得出時不印 | 設計(誠實層改口) |
| S26 | 同上,走到推送判定放行 | 推送放行小結的作弊比對那一格列出那 1 支與原因代碼;另 2 支在比過清單裡、不唸 | 設計(`.cs` 只扣比過清單) |
| S26 | 同上,但範圍兩端算不出;另一次新增告警閘出例外放行(`lv` 是 None);另一次專案沒宣告測試平台 | 前兩次那一格對 3 支 `.cs` 都照舊唸「沒比過」,不自己跑比對;第三次那一格照既有早退、整格不印,新增告警閘的輸出照樣報那 1 支 | 讀碼(`_codeloop_unseen_step` 的早退);設計(代裁二十二) |
| S27 | 結果檔:綁 `M5`,檔裡只有 `M50` 通過;另一份 `M5` 只有 NotExecuted;另一份 `M5` 一筆 Passed | 前兩份沒證據;第三份綠 | 實測 2026-12-05:工作十三補丁裡那支測試(當時叫 `t_csharp_trx_evidence`,補丁已遺失)的檢查項;略過記成 NotExecuted 見工作十七 |
| S27 | 新測試平台的專案:主控台印 Passed: 3,沒有結果檔 | 沒證據;說明點名結果檔 | 實測 2026-12-05:工作十三第一版的假綠 |
| S27 | 結果檔:綁 `FooTests.M5`,檔裡 `Ns.FooTests` 的 `M5` 一筆 Passed;另一份綁 `M5` 而 `ATests.M5` Passed、`BTests.M5` NotExecuted | 前者綠;後者沒證據,說明教人改綁 `類別.方法` | 讀碼:選擇點那批 `_choice_cs_bound_hit`、`_choice_cs_no_result` |
| S27 | 結果檔:綁 `M6`,它是 `[Theory]`,結果檔三筆 `testName` 是 `M6(a: 1)` 這類帶參數的名字、`TestMethod` 的 `name` 是 `M6`;另一支帶 `DisplayName` | 都綠(比 `TestMethod` 的 `name`,不比 `testName`) | 實測 2026-12-05:工作十七,卷證 `evidence/w17/files/lib/` 的 11-displayname-by-method、11-nested-deeper-theory(`testName` 帶參數或顯示名,`TestMethod` 的 `name` 是方法名;設計審 r1 確認) |
| S28 | `_SKELETON_RUN_CMD` 的 C# 那列與 `_RAN_EVIDENCE` C# 那列的修法提示 | 都不再教人加 `TreatNoTestsAsError`(叫人拿掉它的提醒,例如自訂指令含它時那一行,不算) | 實測 2026-12-05:工作十(兩個測試專案、篩選只對到一個,帶尾巴回 1) |
| S29 | xunit、NUnit、MSTest 各一個兩專案方案 | 綁存在的綠;綁不存在的懸空(紅,不走到讀結果檔);綁存在但被 `#if` 排除在編譯外(篩選選不到)的沒證據(存在性檢查靠 S38 讓 NUnit、MSTest 認得) | 實測 2026-12-05:工作十三只驗過 xunit 2.9(依據不可重驗);另兩個是待驗;懸空走 `_run_bound_tests` 的非 real 分支(設計審 r1 編排者讀碼) |
| S30 | 標準文件 C# 小節全文 | 四類擋、七類提醒、五個代碼、剖不出何時擋、放行指令都在 | 設計(文件跟分級表同步) |
| S31 | 500 支、每支約 4KB(合計約 2MB)的 C# 測試檔的改動 | 120 秒內;Python 加 ast-grep 子程序的常駐記憶體總和尖峰不超過 1GB(另量,不靠 `time -l`);整批輸出超過 64MiB 退回逐檔照記、不算錯 | 設計(門檻是推定;原型六專案 650 筆回放沒量單次時間;設計審 r2 資源席量到 500 支 24KB 整批輸出約 322MB) |
| S35 | 自造:舊版剖得出、新版因 `$@"""` 字串剖不出,改的行在某支測試方法本體裡;另一次只改檔頭的 `using` | 前者 `candidates` 一筆 `tq/unparsable` 加 `unseen` 一筆 `cs-parse-error`;後者只有 `unseen` | 設計(上級裁定的判法) |
| S35 | 自造:新舊兩版都因 `$@"""` 字串剖不出,這次只改檔頭的 `using` | `candidates` 一筆 `tq/unparsable` 加 `unseen` 一筆 `cs-parse-error`(兩版都剖不出一律當成改到) | 設計(代裁:四之一甲) |
| S35 | 自造:新增一支剖不出的 `.cs` 測試檔(只有新版) | `candidates` 一筆 `tq/unparsable`(`why` 是 `unparsable-side`) | 設計(代裁二十一) |
| S35 | 自造:刪除一支剖不出的 `.cs` 測試檔(只有舊版) | `notes` 一筆 `tq/file-removed` 註明沒套甲乙;沒有 `tq/unparsable` | 設計(代裁二十一) |
| S35 | 自造:舊版剖得出、新版剖不出,這次只在檔尾純加行(不在任何測試方法裡) | `candidates` 一筆 `tq/unparsable`(增刪行落在剖不出的那一版) | 設計(代裁二十一;設計審 r2 正確性席) |
| S35 | 自造:一支剖不出的 `.cs` 測試檔純改名(R100) | 不出 `tq/unparsable`(內容相同不算改到);照樣列 `unseen` | 設計(代裁二十一;git diff 文件 R100 表示內容相同) |
| S32 | 改到的節點筆記 | `lumos lint` 0 問題;`lumos doctor` 沒有新增項 | 設計(收工慣例) |
| S36 | 自造:紅燈版內嵌一列,測試檔路徑 `Tests/FooTests.cs` | 回路徑不合法的原因;沒有拿 Kotlin 切法切出的函式 | 讀碼(`_tg_rb_entry` 現在只看 `_TG_SRC_EXTS`) |
| S37 | 私有 xunit 語料(113 個提交、190 支測試):丙版原型加期望值收窄,只讀重跑 | 丙版 20 筆判讀跟工作二十二一致;收窄後原本判真的期望值改動(5 筆)沒漏;結果寫進 Verification | 設計(代裁:十甲);原數字見實測 2026-12-05:工作二十二 |
| S38 | 自造:`[Test] public void A()`、`[TestCase(1)] public void B()`、`[TestMethod] public void C()`、`[DataTestMethod] public void D()` | 四個名字都認得(存在) | 設計(代裁:十一甲) |
| S38 | 自造:`// [Test]` 註解後接 `public void E()`;字串 `"[TestMethod]"` 後接方法;`[TestFixture]`、`[TestClass]`、`[TestMethodExtension]` 後接 `public void F()` | 都不認(判懸空;走 `discover_test_methods`,`comment_strip` 是 `c-style+strings`) | 設計(代裁:十一甲;收不到假測試的反例) |
| S38 | 自造:`[TestCase(new[] {1,2})] public void G(int[] a)`;`[Test]` 後接 `[TestCase(new int[] {1})]` 再接 `public void H(int[] a)`;`[Test] public virtual void A()`;`[NUnit.Framework.TestAttribute] public void J()`;`[TestCaseSource(nameof(Cases))] public void K(int x)` | 都認得(存在) | 設計(代裁十一甲;設計審 r1 正確性、邊界、整合三席) |
| S38 | 自造:`[Test] // 說明` 換行接 `public void L()`,由 `_lens_fallback` 受影響測試那一格直接對原文跑 | 收不到(已知限制,`discover_test_methods` 那條路先剝註解所以認得) | 設計(已知限制,列在範圍 10) |
| S38 | 自造:`[WindowsFact] public void M()`;`[Category("Slow"), Test] public void N()`;`[Priority(1), TestMethod] public void P()` | 都認得(存在) | 設計(同一份基本清單;設計審 r2 正確性席) |
| S39 | 自造結果夾:一份 9MB 的 `.trx`(含綁的那支 Passed),超過單檔上限 `_CHOICE_MERGE_FILE_MAX`;主控台照印 Passed | 沒證據;說明含「結果檔超過上限」並教人收窄篩選;不因主控台的 Passed 判綠 | 設計(代裁十三;上限沿用選擇點那批) |
| S40 | 自造四次:結果夾空的;結果檔超過上限;結果檔有、綁的那支只有 NotExecuted;讀取配套載不到 | 四次 `unfilterable` 事件的 `extra.reasons` 依序在 `no-trx`、`over-limit`、`not-executed`、`no-reader` 各計 1 | 設計(到期重看要數的欄位;設計審 r2 整合席:不另造事件) |
| S41 | 改動只產生 `tq/assert-weakened` 一筆提醒,走到推送判定放行 | 印出的提醒行以「提醒:」開頭,丟進掛鉤檔讀出的 `_cl_ok_forward_re` 樣式比得中 | 設計(設計審 r1 整合席:不帶「提醒」的行在放行路徑被吞) |
| S42 | 改動只有一支 `Services/Pricing.cs`(沒有測試方法),專案宣告了測試平台 | 誠實層印「1 支 .cs 正式碼 … 沒比過」;`unseen` 有它 | 設計(設計審 r1 整合席:`.cs` 進 `_TG_SRC_EXTS` 後正式碼原本會從提醒消失) |
| S43 | 自造:檔名是 Latin-1 位元組(不是 UTF-8)的 `.cs` 測試檔被改,同次改一支 Kotlin 測試檔 | `.cs` 那支 `unseen` 一筆 `cs-unreadable`、不進 `candidates`;Kotlin 那支照比 | 設計(〈要人裁〉四之二:只報不擋;設計審 r1 邊界席) |
| S43 | 自造:檔名含換行的 `.cs` 測試檔被改,同次改一支 Java 測試檔 | `.cs` 那支在送 `_tg_read` 前剔出、`unseen` 一筆 `cs-unreadable`;Java 那支照比,整批讀檔不失敗 | 設計(設計審 r1 邊界席、整合席) |
| S44 | 自造:一支 `.cs` 測試檔兩版都因 `$@"""` 字串剖不出,而且檔內有空字元(git 只回 Binary files … differ) | `candidates` 一筆 `tq/unparsable`,`unseen` 一筆 `cs-parse-error`(沒有逐行差異當成改到) | 實測 2026-12-06:設計審 r1 編排者臨時 repo 重現 git 對含空字元的檔只回二進位不同;判法代裁十四 |
| S44 | 自造:同上那支檔,但這次只改權限(內容相同) | 不出 `tq/unparsable`;照樣列 `unseen` | 設計(代裁二十一) |
| S45 | 自造:同一個 repo 兩條執行緒同時呼叫 C# 比對;另一次在掃描中途丟例外;另一次送 SIGTERM | 兩次的暫存夾路徑不同、夾內檔名是序號;三種結束方式之後系統暫存區都沒有留下這份的暫存夾 | 設計(設計審 r1 資源席) |
| S46 | 自造:兩條綁定共用同一個整套跑指令;另一條綁定的工作逾時;另一條丟例外;另一次跑到一半送 SIGTERM | 共用的兩條只跑一次、同一個結果夾、結果夾只解析一次;逾時、例外、SIGTERM 那三次結果夾都被刪 | 設計(設計審 r1 資源席、整合席;設計審 r2 資源席) |
| S46 | 自造:系統暫存區放一個超過一天、這份結果夾前綴的殘骸夾,然後跑一次 `lumos test-guard`;另一次跑 `code-loop check` 的綁定測試路徑 | 兩次跑完殘骸夾都被 `_lint_new_clean_stale` 刪掉;不碰別的前綴 | 設計(設計審 r2 資源席:強殺時收尾不跑) |
| S47 | 自造:測試裡把 `_TG_MAX_TOTAL` 調小,改動含多支 `.cs` 正式碼加 1 支 `.cs` 測試檔,合計超過上限;另一支測試檔只掛起點那一版宣告的自訂屬性 `[MyFact]` | 超過上限的檔各 `unseen` 一筆 `cs-too-large`(`file`),不靜默;只掛 `[MyFact]` 的那支被切成測試 | 設計(設計審 r1 邊界席、資源席;設計審 r2 組三改成取位元組再判) |
| S48 | 規則包樣本:含 `[Fact]` 的 `.cs`;單行 `class A : FactAttribute`、跨行 `class B⏎ : FactAttribute`、兩層 `class C : B` 三個宣告樣本 | 第 3 步判成測試檔;第 1 步三個都找到;把樣式改成含 `\bFact` 時測試紅 | 實測 2026-12-06:設計審 r2 編排者重現 git grep `-E` 不認 `\b`、`\s`(rc=1、無輸出) |
| S49 | 自造:`FooTests.cs`(含 3 支測試)改名成 `FooTests.cs.disabled`,同次沒有搬移 | `notes` 一筆 `tq/file-removed` | 設計(設計審 r2 邊界席:Kotlin 改名成 `.disabled` 看得到,C# 原寫法全空) |
| S50 | S4 第一列的候選在 block 專案被擋,同一範圍先 pre-push、再 `code-loop pass` | 治理帳兩筆 `blocked-cs-candidate`,`extra` 都有 `rule`、`fp`、`range_start`、`range_end`;按 `fp` 去重算一筆 | 設計(設計審 r2 回滾席、整合席) |
| S51 | 自造:讓 `_secev_tq()` 回 None,跑一次 C# 綁定測試 | 判沒證據;說明含「結果檔讀取配套沒部署」;`extra.reasons` 的 `no-reader` 計 1、`no-trx` 是 0 | 讀碼:選擇點那批 `_choice_trx_read` 依賴 `_secev_tq`(設計審 r2 編排者重現) |
| S52 | 消費專案設定的 C# 指令是 `dotnet test --filter FullyQualifiedName~{method} -- RunConfiguration.TreatNoTestsAsError=true` | 印一行提醒建議拿掉;判定照讀結果檔,不因提醒擋下 | 設計(設計審 r2 回滾席:原本只在回退清單提到這個提醒) |
| S53 | 自造:`測試a.cs`(含 `[Fact]`);`u16.cs`(UTF-16,含 `[Fact]`);`Foo.CS`(含 `[Test]`) | `測試a.cs` 照比;`u16.cs` `unseen` 一筆 `cs-unreadable`(`encoding`);`Foo.CS` 照比 | 實測 2026-12-06:設計審 r2 編排者重現沒帶 `-z` 時中文檔名被跳脫、UTF-16 文字比對不中 |
| S54 | 自造:`partial` 類別拆成兩支檔,把帶 `[Ignore]` 的 `A()` 從 `Foo.cs` 搬到 `Foo.Part2.cs` | 沒有 `tq/skip-added` | 設計(設計審 r2 正確性席) |
| S55 | 自造:測試檔有一行 2 萬 1 千字的字串常值,這次那一行裡的期望值被改 | `unseen` 一筆 `cs-too-large`(`line`);`candidates` 沒有 | 設計(設計審 r2 邊界席:Kotlin 這裡會出 `tq/too-large`,C# 原寫法靜默) |
| S56 | 自造(NUnit):既有 `[TestFixture] public class FooTests` 這次加上 `[Ignore("later")]`,方法都沒動 | `candidates` 一筆類別層級 `tq/skip-added`,指紋是類別路徑 | 設計(設計審 r2 正確性席;NUnit `[Ignore]` 文件) |

## 回退

- **比對那一半(整段退),逐項:**
  1. 拿掉 `.cs` 的提前分流與 C# 比對入口(含 `_tg_analyze_full` 的 C# 那幾樣與 `blocked-cs-candidate` 事件),`.cs` 從 `_TG_SRC_EXTS` 拿掉;
  2. 誠實層文字改回「只講沒比過」(`_unseen_guard_lines`、`_cl_say_unseen`、`_cl_say_lint_ok`、推送放行小結那一格);
  3. `_TG_LIMITS` 與標準文件〈推送前的防竄改檢查〉的 C# 小節改回;
  4. `_tg_rb_entry` 另開的那個常數改回共用 `_TG_SRC_EXTS`,`t_honest_tg_rb_entry_reads_src_exts`、`t_honest_test_guard_names_unseen_cs` 改回(改測試檔先 `lumos anchor approve`);
  5. 條款綁的測試(`t_tq_guard_cs_*`)一起拿掉,或本計劃改 `superseded`,不留指向已刪測試的綁定;
  6. `Systems/test-guard` 與 `Systems/csharp規則包` 這份加的 WHY 與 KEY 行改回或標作廢,`Systems/csharp規則包` 的責任文字與 `about_code` 改回只管選擇點規則包;
  7. 決策紀錄用 `lumos decision-add` 記一筆翻回(連同那筆部分偏離);
  8. 放行檔照下面〈放行檔清理〉;
  9. 回退那次提交把比對那一半自己的到期重看(〈只提醒的類別到期重看〉綁 `configs/ast-grep/csharp-test-guard/sgconfig.yml` 的各行、範圍 1 與範圍 5 的 REVISIT、RETIRE-IF 下那行)各加 `[closed:日期 理由]`(理由至少 4 個實字),不動綁定測試那一半的行。
  規則包目錄 `configs/ast-grep/csharp-test-guard/` 留著不影響別人;提醒清單是空的時候不印。
- **比對那一半只退某一類:** 照範圍 6 的實話:改分級表那一列(含 `tq/unparsable`)、改那條條款與它綁的測試(連預期值表)、改標準文件 C# 小節與 `_TG_LIMITS`、改 `test_lumos.py` 前先 `lumos anchor approve`(要使用者回「簽」)。降成提醒後,舊放行照〈放行檔清理〉列出由人決定;那一類的到期重看改成照提醒的共同量法量。
- **綁定測試那一半(整段退),逐項(跟比對那一半對等):**
  1. 還原內建指令(加回尾巴)與證據表 `_RAN_EVIDENCE["csharp-xunit"]` 那一列(一個提交)。不能只還原一半:只加回尾巴會回到多專案假紅;只拿掉讀結果檔,遇到新測試平台不理篩選照印 Passed 時會假綠(舊測試平台對不到時沒有 Passed 行,不會;依據是工作十、十三,已不可重驗);
  2. 拿掉 `_ran_evidence_check` 的兩個新參數、`_run_bound_tests` 的結果夾、`_bound_tests_log` 的 `extra` 與 C# 列的結果檔版說明;
  3. 拿掉「自訂指令含 `TreatNoTestsAsError` 時印提醒」(範圍 10 的正式行為;尾巴加回後它會誤導);
  4. S27、S28、S39、S40、S46、S51、S52 綁的測試一起刪或改回(改測試檔先 `lumos anchor approve`);
  5. 範圍 11 改過的 `Systems/bound-tests-gate` 三行 KEY 與 `_ran_evidence_check` 說明改回,`_SKELETON_RUN_CMD` 上方註解改回;
  6. 決策紀錄用 `lumos decision-add` 在 `Systems/bound-tests-gate` 記一筆翻回;
  7. 回退那次提交把綁定測試那一半自己的到期重看(綁 `t_bound_tests_cs_trx_evidence` 的各行與〈不做〉`guard kill` 那行)各加 `[closed:日期 理由]`,不動比對那一半的行。
  - `TEST_METHOD_RE` 的擴充是先落地的共用提交,保留(代裁,見〈要人裁〉十八):退掉會讓期間綁的 NUnit、MSTest 測試全部懸空;S38 與 `Systems/bound-tests-gate` 對應文字留著。
  - 上線期間才接入、設定裡存著無尾巴指令的消費專案,由回退那次的說明點名、不替人改;還原時一起檢查舊 `fix_hint` 教人加尾巴那句還對不對。
  - **單一專案的出口:** 只有某個專案過不去時不必整半退,用既有旁路 `lumos bound-tests --skip --note "<為什麼>"`(留痕)。
  - **這一半自己的 RETIRE-IF:** `no-trx` 裡新測試平台的專案去重後達 2 個 → 開計劃替它寫專屬內建指令;同一個專案連續 4 次推送被 `no-trx` 擋 → 也開(數字是設計者定)。量法照〈只提醒的類別到期重看〉綁定測試那一行數 `extra.reasons`。
  - **`guard kill` 退化:** 目前只能整半退回,沒有只退 `guard kill` 這一塊的做法(〈不做〉與那裡的 REVISIT)。
- **放行檔清理:** 整段退、或某一類降成提醒之後,`.lumos/lint-waivers.json` 裡規則是 `tq/` 開頭、檔是 `.cs` 的舊放行一律列出由人決定;重開或升回擋之前必清(不然舊放行會預先放掉重開後的候選)。`lint-waive` 沒有移除選項,要手改 `.lumos/lint-waivers.json`(已知限制,見下一行)。
- **兩半之間:** 互不相依,可以分開退;共用清單提交不跟著任一半退。
- **選擇點那批被撤回時:** 這份兩半都疊在那批之上,兩半都要一起退(〈落地順序〉)。

REVISIT:[when-file:configs/ast-grep/csharp-test-guard/sgconfig.yml][by:2027-06-30] 比對那一半落地後,評估要不要替 `lumos lint-waive` 加移除選項(現在清放行只能手改 `.lumos/lint-waivers.json`);第一次真的要清 C# 舊放行時就開計劃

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
   - 四之二 **已裁(2026-12-06):太大(`cs-too-large`)、讀不出(`cs-unreadable`)的檔只報不擋**,附 `REVISIT:2027-03-05` 看實際觸發次數。理由:讀不出就判不出改到哪,跟剖不出的折衷條件接不上,硬擋只會逼人放行。照 Kotlin 擋、比照剖不出兩種不做,理由寫在〈不做〉。
5. **已裁(2026-12-06):整檔刪除只有乙照列加註,甲照舊不列。** 乙在樣本裡放掉 3 支真刪除(無理由 1、重複 1、專案撤掉 1),所以乙命中照列提醒、加註「對應正式碼同次刪除」並帶 `filter: "B"`,不藏;甲(同次新增同名測試方法過半,內容搬走)命中照舊不列。原本的 `notes_filtered` 拿掉;甲命中的檔改放進 `--json` 一個只供量測、不印的清單 `notes_hidden_a`(設計審 r1 把字面定義清楚),整檔刪除那行到期重看從這個清單抽。照裁定寫進範圍 7、S20、S21。
6. **規則放哪。** 這份新開 `configs/ast-grep/csharp-test-guard/`。另一個選法是樣式直接寫在 `scripts/lumos`,少一個目錄,但第三版乙那種跳脫錯誤更容易再犯。**代裁(編排者依使用者「無人值守，你代簽」授權代裁,2026-12-06,待使用者複核):照現在寫法,新開 `configs/ast-grep/csharp-test-guard/`。理由:跟 C# 選擇點規則包同一個做法(規則與樣本分目錄、有自檢),避免樣式寫在程式裡的跳脫錯誤再犯。**規則包的圖譜說明放哪一篇見十七(併進 `Systems/csharp規則包`,目錄不變)。
7. **綁定測試:使用者自帶 `--logger "console;…"` 會誤擋。** 這份只在說明文字點名。退路是「沒有結果檔、而且認得出不是新測試平台時退回看文字」,但那會把中文語系誤判帶回來。**代裁(編排者依使用者「無人值守，你代簽」授權代裁,2026-12-06,待使用者複核):照現在寫法,只在說明文字點名,不做退回看文字。理由:退回會把中文語系誤判帶回來。**結果檔超過上限時同樣不退回看文字,見十三。
8. **總路線第 3 層原本還有四樣沒放進來:** 專案檔判定、風險分級認 C# 測試路徑(從第 1 層移來,依賴專案檔判定)、測試品質收證吃結果檔、測試範本。這份照裁定只做比對與綁定測試;那四樣要另開計劃還是從第 3 層拿掉,要裁。**代裁(編排者依使用者「無人值守，你代簽」授權代裁,2026-12-06,待使用者複核):另開計劃,不從第 3 層拿掉。理由:風險分級認 C# 測試路徑依賴專案檔判定(總路線第 1 層校正那條已寫明要看專案檔內容);這份只做比對與綁定測試已經很大。**已在〈不做〉寫明,並加一行 `REVISIT`(綁這份計劃完成與 2027-03-31)。總路線那邊這次不改。
9. **只提醒的方向。** 這個 repo 一向偏好機械擋。七類先只提醒是因為準度不到(第七類是裁定降下來的)(7/20、11/20、10/20、0/3);每類都排了到期日與升級門檻,但門檻(八成、三成)是我定的,沒有依據。**代裁(編排者依使用者「無人值守，你代簽」授權代裁,2026-12-06,待使用者複核):照現在寫法只提醒;門檻明寫是設計者定、沒有依據,到期重看時以實際觸發資料重定。**已在〈只提醒的類別到期重看〉與〈依據來源〉的門檻列註明。
10. **第三版丙沒在 xunit 上重跑。** 上線前要不要先在私有 xunit 語料重跑一次丙版(唯讀),看 20 筆有沒有變;期望值收窄在 xunit 上也還沒量,可以一起跑。**代裁(編排者依使用者「無人值守，你代簽」授權代裁,2026-12-06,待使用者複核):甲,上線前在私有 xunit 語料唯讀重跑一次丙版與期望值收窄。理由:丙版與收窄都只在 NUnit、MSTest 語料量過,xunit 是第三個框架;唯讀不建置不改語料,成本低。**已改成範圍 12、條款 S37(人工量測);20 筆判讀有變或收窄後真的漏就回頭改計劃。
11. **綁定測試的存在性檢查只認 xunit。** 綁定測試閘真跑之前用 `TEST_METHOD_RE` 查綁的名字,它只認 `[Fact]`/`[Theory]`/`[SkippableFact]`,NUnit 的 `[Test]`、MSTest 的 `[TestMethod]` 會判懸空(合約寫明懸空就擋),S29 對這兩個框架照現狀過不了;專案可自己設 `test.method_regex` 繞過。甲:範圍 10 加一條,讓這條正則也認 NUnit `[Test]`/`[TestCase]`、MSTest `[TestMethod]`/`[DataTestMethod]`(附收不到假測試的反例);乙:S29 改成 xunit 方案綁存在的判綠,NUnit、MSTest 只驗結果檔讀法(手造方案或直接餵結果檔),存在性檢查另案。**代裁(編排者依使用者「無人值守，你代簽」授權代裁,2026-12-06,待使用者複核):甲,範圍 10 加一條讓 `TEST_METHOD_RE` 也認 NUnit `[Test]`/`[TestCase]`、MSTest `[TestMethod]`/`[DataTestMethod]`,附收不到假測試的反例。理由:乙會讓 NUnit、MSTest 專案綁的測試一律懸空被擋。**已改範圍 10、S29 預期值、新增 S38、〈實務隱患〉。
12. **設計審 r1:綁定測試讀結果檔的比對語意。** 遺失的工作十三補丁寫「方法名整個相等」「同名不同類別任一個通過就算」,跟選擇點那批讀同一份結果檔的讀法分岔(那批比 `TestMethod` 的 `name` 與類別、綁定名可帶類別段,同名對到兩個以上類別要全部執行過)。**代裁(編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核):沿用選擇點那批的跑法與比對(`run_env`、`_choice_trx_read`、`_choice_cs_bound_hit`、`_test_ref_method`、`_choice_cs_no_result`),同名跨類別要全部執行過才算,刪掉「任一個通過就算」。理由:同一份結果檔兩套讀法會分岔;那批已照微軟文件寫好並審過。**已改範圍 10、S27、〈實務隱患〉同名一行、〈依據來源〉。
13. **設計審 r1:結果檔超過上限怎麼判。** 上限是選擇點那批沿用的數字,大套件整套跑沒量過。甲:判沒證據、說明講明是上限並教人收窄篩選;乙:退回看主控台文字。**代裁(編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核):甲。理由:乙會把中文語系誤判帶回來(七已否決);加一行到期重看量第一個真實消費專案的結果檔大小。**已改範圍 10、新增 S39、〈只提醒的類別到期重看〉、〈實務隱患〉。
14. **設計審 r1:逾時、輸出超限與沒有逐行差異。** 原寫法把逐檔逾時歸 `cs-parse-error`,兩版都失敗時會成批擋,理由也不對;git 判成二進位時給不出增刪行,判不出改到哪。**代裁(編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核):逾時與輸出或記憶體超限另立 `cs-scan-timeout`、只報不擋;沒有逐行差異時當成改到(延續四之一甲)。理由:沒掃完不是語法錯誤,同 SARIF 把工具沒跑完跟結果分開報;給不出增刪行跟兩版都剖不出同類,照四之一甲偏嚴。**這偏離 [[Systems/test-guard]]「比對出錯不選 fail-open」的逾時那一半,見〈舊否決比對〉。已改範圍 2、8、S24、新增 S44、〈依據來源〉。
15. **設計審 r1:抽象類別。** MSTest 抽象基底類別自己不跑、方法繼承到有 `[TestClass]` 的衍生類別照跑,原寫法會誤擋。**代裁(編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核):抽象類別不套「沒有 `[TestClass]`」「類別不是 `public`」兩個理由。理由:MSTEST0030 文件。**已改範圍 5、S11 與預期值兩列、〈依據來源〉。
16. **設計審 r1:期望值位置。** 原寫法「這類」與「MSTest 的 `StringAssert` 是第二個」對 `CollectionAssert.Contains`(元素在第二個)與 NUnit `StringAssert`(期望在第一個)不成立,也沒說怎麼分框架。**代裁(編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核):逐個 API 寫死清單,依檔內 `using` 判框架,判不出就兩個位置都當期望值(多報不漏報)。理由:兩家官方簽名順序相反;多報有放行逃生口,漏報沒有。**已改範圍 3、S4 與 S5 預期值、〈依據來源〉、期望值那行到期重看。
17. **設計審 r1:規則包說明放哪一篇、落地前提。** 原寫法要新開 `Systems/csharp測試守衛規則包`;Kotlin 是一篇 `kotlin規則包` 管兩個規則包。**代裁(編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核):併進 `Systems/csharp規則包`(選擇點那批開的那篇),不新開;規則包目錄照六不變;實作前提是選擇點那批先合進主線。理由:照 Kotlin 慣例;這份大量依賴那批的程式。**已改 `lands_in`、開頭說明、範圍 11、新增〈落地順序〉。
18. **設計審 r1:`TEST_METHOD_RE` 擴充在綁定測試那一半退回時留不留。** **代裁(編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核):保留。理由:它讓 NUnit、MSTest 綁得上,退掉會讓期間綁的全部懸空被擋。**已改〈回退〉。
19. **設計審 r2:篩 C# 測試檔的方法。** 原寫法用 `git grep` 篩改動檔,連三個寫法被打穿(`-E` 不認 `\b`/`\s`、沒帶 `-z` 時中文檔名被跳脫、UTF-16 比不中)。選項:甲 對改動清單裡的 `.cs` 直接取兩版位元組、用 Python 正則判,`git grep` 只留給找自訂屬性宣告檔(固定 `-z`、POSIX 字元類、rc≥2 當出錯);乙 照舊用 `git grep` 逐一補方言與跳脫。**代裁(編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核):甲。理由:對已知檔名直接取位元組,讓方言與跳脫整類不存在(git grep、git config、git cat-file 官方文件);代價是正式碼 `.cs` 也占讀取額度,以 `cs-too-large` 照實報。**已改範圍 1、S47、新增 S48、S53、〈實務隱患〉、〈依據來源〉。
20. **設計審 r2:C# 掃描的截止與單檔上限。** 原寫法讓掃描吃光整個截止時間、每支檔拿全部剩餘時間。選項:甲 C# 掃描只占剩餘時間的六成(其餘留給後處理)、每支檔另設 30 秒上限;乙 照舊共用一個截止。**代裁(編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核):甲,六成與 30 秒是設計者定、沒有量測依據,到期以 `cs-scan-timeout` 的 `deadline` 子類實際資料重定。理由:Semgrep 的單檔逾時加跳過清單是同形狀;乙會讓後處理逾時、整次記成沒跑完。**已改範圍 2、8、S24、〈舊否決比對〉、〈只提醒的類別到期重看〉。
21. **設計審 r2:「改到」的判法。** 原寫法對新增檔、刪除檔、純加行而新版剖不出、R100 改名沒有答案或互相矛盾。選項:甲 一條規則——有內容變動,而且增刪行落在剖不出的那一版、或落在剖得出那一版的測試方法內、或沒有逐行差異,就算改到;純改名、只改權限不算;新增的剖不出檔擋、刪除的剖不出檔只走整檔刪除提醒;乙 維持只看測試方法本體。**代裁(編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核):甲。理由:延續四之一甲「判不出就當成改到」的保守方向;git diff 文件定義 R100 為內容相同。**已改範圍 7、8、S35、S44 與預期值四列。
22. **設計審 r2:誠實層對 `.cs` 怎麼扣。** 原寫法讓 `_codeloop_unseen_step` 沒有閘結果時自行補算 C# 的沒檢查到,又用路徑判測試檔。選項:甲 照鄰居,只扣「這次比對回報比過的檔」,沒有閘結果時 `.cs` 照舊唸沒比過;乙 誠實層自己跑比對。**代裁(編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核):甲。理由:誠實層不該自己跑比對引擎;內容判與路徑判兩套會分岔。**已改範圍 1、9、S26 與預期值。
23. **設計審 r2:原因代碼的寫法與沒裝 ast-grep。** 選項:甲 改 kebab 五個(`cs-unreadable`、`cs-parse-error`、`cs-scan-timeout`、`cs-too-large`、`cs-no-tool`),全部只報不擋,沒裝 ast-grep 照選擇點那批「沒裝只提醒」;乙 保留底線寫法、沒裝照記成沒跑完。**代裁(編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核):甲。理由:同計劃其他事件值與 Kotlin 對應 id 都是 kebab;沒裝工具照鄰居做法。代價:沒裝 ast-grep 的機器上 C# 這一段等於沒守,也是偏離「比對出錯不放行」的一部分(〈舊否決比對〉)。**已改範圍 2、8、S23、S24、S43、〈實務隱患〉、〈舊否決比對〉。
24. **設計審 r2:`_tg_analyze` 的回傳形狀。** 選項:甲 保留原本兩元組,另加 `_tg_analyze_full` 回四樣,兩個呼叫端改用新的;乙 直接把 `_tg_analyze` 改成回四樣。**代裁(編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核):甲。理由:乙要改既有約 79 處以 `_tqg_cands` 這類輔助呼叫它的測試。**已改範圍 9、範圍 10 要改的既有測試。
25. **設計審 r2:新測試一出生就包在 `#if` 裡。** 選項:甲 條件不只目標框架或平台符號時,跟「這次才被包住」一樣擋;`#if false` 算無條件不執行(擋),`#if true` 等於沒包;乙 照原型只對既有測試判。**代裁(編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核):甲。理由:一出生就被 `#if DEBUG` 包住的測試在預設建置裡同樣不會跑,乙會讓它無聲漏掉。**已改範圍 5、S12 與預期值。
26. **設計審 r2:RETIRE-IF 的最小樣本。** 選項:甲 去重後擋下至少 20 筆、來自至少 2 個專案才判,不足或分母為 0 就延到下一個到期日;乙 照席位建議「N 個專案出現就退」。**代裁(編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核):甲,數字是設計者定。理由:樣本太少時比例沒意義;乙的判準跟放行比例不是同一件事。**已改 RETIRE-IF 並加一行 REVISIT 叫人評估整體。
27. **設計審 r2:規則包自檢。** 選項:甲 用專用測試讀樣本的 `// HIT tg-…`、`// MISS tg-…` 標記,規則代號一律 `tg-` 開頭;乙 掛 `check.py --choice-pack`。**代裁(編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核):甲。理由:`check.py --choice-pack` 綁選擇點型錄,這份沒有型錄。**已改範圍 2。

## 審計修正紀錄

### 開審前預讀第三次折回(2026-12-06)

- **摘要:** 預讀報告 23 條,折了 19 條(未定義的詞 2、壞引用 2、範圍自相矛盾 9、機械宣稱 6),全部改稿;動到核心裁定的 4 條(1-1、3-1、3-10、4-7)一個字沒動,留給設計審首輪升成正式發現。
- **「可能」的先查再改:** 1-2(工作十九跑的確是 `tools/orig/cs_tg_v2.py`)、1-3(工作三十六報告寫明兩個母數的口徑)、3-4(條款字面會跟本稿自己新增的提醒打架)、3-6(13/13 是無條件跳過屬性那 13 筆,沒照報告改成 16/16)、3-9(選擇點逐檔單支失敗只標那支;二選一取歸 `cs-parse-error`:會照「改到本體才擋」判、偏嚴,而且原因代碼仍是三個、改動最小)、3-11(丙版原型 `single` 只對新測試與既有測試「這次才出現的」單版問題報)。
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

### 設計審 r1(2026-12-06)

六席 63 條全數折入(收貨與重現見卷證 `r1-intake.md`,折法見 `r1-fold-spec.md`);代決七件都是編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核,列在〈要人裁〉十二到十八。

- 組一(綁定測試讀結果檔):範圍 10 改成沿用選擇點那批的跑法與比對、同名跨類別要全部執行過,補介面怎麼改與讀者清單、結果檔超限判沒證據、事件帶 `reason`;〈現況〉補丁列改成已遺失、〈依據來源〉相關列註明不可重驗;S27、S29 改寫,新增 S39、S40,〈不做〉加不改 `guard kill`。
- 組二(`TEST_METHOD_RE` 擴充):屬性清單照官方(`TestCaseSource` 單獨算測試、可帶 `Attribute` 尾與命名空間)、引數可含一層方括號、`comment_strip` 改 `c-style+strings`、在選擇點那批的正則之上改;範圍 1、範圍 10、S38 統一並補預期值。
- 組三(資料通道與誠實層):`_tg_analyze` 回四樣、`_lint_new_guard` 加兩個鍵、推送放行小結自己補算、提醒行帶「提醒:」由 `_cl_say_lint_guard_notes` 印、`.cs` 正式碼照舊唸沒比過、`_TG_WHY` 鍵擴成(語言, 規則);新增 S41、S42,S26 擴寫。
- 組四(剖不出、逾時、檔名、二進位):原因代碼改四個(加 `cs-scan-timeout` 只報不擋)、檔名不是 UTF-8 或含換行列 `unseen`、沒有逐行差異當成改到、嚴格解碼另取位元組、`tq/unparsable` 指紋與代價寫明;S24 改寫,新增 S43、S44。
- 組五(資源與上限):掃描器共用選擇點那批(含工具路徑、輸出上限、記憶體看門、收尾登記)、時限數字、`git grep -l` 先篩只讀含測試屬性字樣的檔、巢狀與超長行沿用 Kotlin 的上限、暫存夾隔離與中斷收尾;〈實務隱患〉併發、資源與前三行改寫,S31 改量兩件,新增 S45、S46、S47。
- 組六(判讀規則形狀):抽象類別不套兩個理由、期望值位置逐個 API 寫死並依 `using` 判框架、`notes_hidden_a` 定義清楚、`#if` 條件改了也擋、識別名帶參數型別、引數用語法樹切、乙照原型逐條寫、丙版的正則逐字寫進範圍 4、71% 母體註清、Polly 兩列加註、測試名前綴統一成 `t_tq_guard_cs_*` 與 `t_bound_tests_cs_*`、`lands_in` 第三項改成 `Systems/csharp規則包`。
- 組七(回退、量測與落地順序):新增〈落地順序〉與綁選擇點那批的回頭條件;〈回退〉比對那一半改逐項清單、綁定測試那一半寫明 `TEST_METHOD_RE` 保留與無尾巴設定的處理、放行檔條目交人決定、只退某一類改分級表一列(分級表加 `tq/unparsable`)、回退時到期重看一起標作廢;RETIRE-IF 與到期重看的放行比例補資料來源;〈舊否決比對〉加三列(`_tg_rb_entry` 共用常數、誠實層 `unseen`、逾時不選 fail-open 的部分偏離)。

### 設計審 r2(2026-12-06)

六席 75 條(major 29)全數折入(收貨與重現見卷證 `r2-intake.md`,折法見 `r2-fold-spec.md`);代決九件都是編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核,列在〈要人裁〉十九到二十七。新增條款 S48 到 S56。

- 組一(掃描器共用與失敗原因):範圍 2 逐函式點名要改的選擇點掃描器(規則代號分桶由呼叫端傳、收 `metaVariables.multi`、失敗回結構化原因、規則包設定收包名、結果夾借 `_ChoiceCsRun`、解碼借 `_choice_decode`),〈落地順序〉依賴補齊,讀取配套沒部署另給 `no-reader`(S51)。
- 組二(時限與資源):C# 掃描只占剩餘時間的六成、單檔 30 秒,後處理逾時照 Kotlin 記成沒跑完;120 秒只給 C# 掃描;讀取量併進同一個 `consumed`;1500 層巢狀改註明沒超過上限,S24 改用把上限常數調小的夾具。
- 組三(粗篩改形狀):改成對改動的 `.cs` 直接取兩版位元組、用 Python 正則判,`git grep` 只找自訂屬性宣告檔(`-z`、POSIX 字元類、跨行、最多三層);副檔名大小寫不分;新增自檢 S48 與邊角檔 S53。
- 組四(「改到」與剖不出):「改到」改成一條規則並在範圍 8、S35、S44 共用;回傳碼歸屬兩句不重疊;原因代碼改 kebab 五個(加 `cs-no-tool`,`cs-too-large` 加 `line` 子類);改名成非 `.cs` 當整檔刪除(S49);超長行抹掉另報(S55)。
- 組五(判讀規則):不執行理由只判這次才出現、`public` 與 `async void` 只對 MSTest、`partial` 免兩個理由、`#if` 新測試與巢狀與字面值;類別層級跳過(S56)與跳過引數比對所有屬性;「直屬」定義與條件式兜底;正則改「三條」並寫明第三條比去空白後的整段呼叫;同一份基本清單(`Fact`/`Theory` 結尾、逗號合併);跳過的跨檔配對(S54);斷言定義與弱化四種量法;期望值具名引數、去泛型、`CollectionAssert.AreEqual`;識別名正規化。
- 組六(資料通道與量測):誠實層不自己跑比對、只扣比過清單;`--json` 沿用 `unseen` 物件、加 `notes` 與 `stats`;綁定測試事件改在 `unfilterable` 那筆帶 `extra`;擋下事件 `blocked-cs-candidate` 帶規則、指紋與推送起訖(S50),比例按指紋去重、加最小樣本;`tq/unparsable` 修掉以路徑判;各到期重看的分項都有欄位;提醒印出上限 50。
- 組七(回退與落地):`TEST_METHOD_RE` 擴充獨立成先落地的共用提交;綁定測試那一半的回退清單補到跟比對那一半對等,加單一專案出口與自己的 RETIRE-IF;到期重看改綁各半落地事件、回退以 `[closed:]` 各退各的;升降級照實寫;`guard kill` 與 `lint-waive` 沒有移除選項各加一行 REVISIT;讀者清單改正;`TreatNoTestsAsError` 提醒寫成正式行為(S52);`Systems/csharp規則包` 放寬責任並列 `about_code`。
- 跟規格不同的兩處(改稿代理讀碼後的判斷):規格寫「決定跳不跳過濾冒煙的是 `cmd_bound_tests`」「`cmd_bound_tests` 記 `unfilterable`」,程式裡實際是 `_bound_tests_check`(`cmd_bound_tests` 與 `_codeloop_guard_verdict` 都經它),照程式寫;規格要把「`Assert.Equal` 改成 `Assert.True(true)`」列成抓不到,但補上原型的「相等比對數變少」後它會列 `tq/assert-weakened` 提醒,改列「句數與相等比對數都沒少的永真斷言替換」為抓不到。
