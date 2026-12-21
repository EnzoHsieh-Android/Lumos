---
type: project
status: superseded
created: 2026-12-06
updated: 2026-12-06
tags:
  - type/project
  - status/superseded
  - scope/guards-gates
lands_in:
  - Systems/test-guard
  - Systems/csharp規則包
  - Systems/test-quality-cli
  - Systems/pitfalls-code-loop
  - Systems/pitfalls-lint-adapter
  - Systems/規格閘
related:
  - "[[Projects/CSharp測試守衛_計劃]]"
  - "[[Projects/CSharp測試屬性共用清單_計劃]]"
  - "[[Projects/CSharp綁定測試讀結果檔_計劃]]"
  - "[[Projects/CSharp選擇點回指_計劃]]"
---
# CSharp測試比對_計劃

> **★已被取代(2026-12-21)★**:設計審四輪不收斂,改走沒有新機制的第二版;C# 測試比對現在以 [[Projects/CSharp測試比對第二版_計劃]] 為準,本篇只留作設計審歷史。下面的〈做法〉〈條款〉不再是要做的事。

(第 3 層定稿草稿,拆分自總綱 [[Projects/CSharp測試守衛_計劃]](2026-12-06)。`lands_in` 第二項 `Systems/csharp規則包` 是 [[Projects/CSharp選擇點回指_計劃]] 那批程式帶進來的那一篇(照 Kotlin 一篇 `kotlin規則包` 管兩個規則包的做法,這份的比對規則包說明併進去,不另開),那批合進主線後就在;第一篇存在。這份以那批與 [[Projects/CSharp測試屬性共用清單_計劃]] 先合進主線為前提,見〈落地順序〉。)

## 摘要

- **做一件事。** 推送前的測試防竄改比對(`lumos test-guard`)開始認 C# 測試檔。(綁定測試改讀結果檔拆到 [[Projects/CSharp綁定測試讀結果檔_計劃]];測試屬性的同一份基本清單拆到 [[Projects/CSharp測試屬性共用清單_計劃]]。)
- **前提:** 選擇點那批([[Projects/CSharp選擇點回指_計劃]] 的程式)先合進主線、[[Projects/CSharp測試屬性共用清單_計劃]] 先落地;依賴項見〈落地順序〉。
- **擋三類**(進候選,專案把新增告警閘設成會擋時就擋,放行照既有的 `lumos lint-waive`):期望值字面值被改(只看期望值位置的引數,位置逐個 API 寫死;同頭斷言照範圍 3 的分組鍵一對一配;NUnit 約束式 `Assert.That(x, Is.EqualTo(y))` 不判期望值、列進抓不到清單,另開 [[Projects/CSharp測試約束式判讀_計劃]] 排隊)、無條件跳過(判法照第三版丙原型,三條正則逐字寫在範圍 4;類別層級的 `[Ignore]`、`[Explicit]` 也算,`Explicit=` 引數也算)、測試沒被執行(同一支多個理由併成一筆;只因目標框架或作業系統平台符號的 `#if` 包住的改列提醒;抽象類別與 `partial` 類別不套 `[TestClass]` 與 public 兩個理由;方法不是 public 與 `async void` 只對 MSTest 判)。屬性名一律先過名字化簡函式再比(範圍 1)。
- **只提醒七類**(新的提醒清單,不影響結束碼、不用放行,每類各附一行到期重看的 REVISIT):整檔刪除(內容搬走的不列;對應正式碼同次刪除的照列,只加註原因)、斷言被弱化、沒有斷言、資料列內容被改、條件式跳過、檔內支數淨減少、只因目標框架(含作業系統平台符號)`#if` 包住而沒執行。
- **剖不出的檔一定報「這支沒檢查到」**,帶原因代碼(五個,kebab 寫法),不靜默;剖不出而且這次改到的才擋(「改到」是範圍 8 的單一規則),其餘只報。C# 段的逾時、輸出或記憶體超限另歸 `cs-scan-timeout`、沒裝 ast-grep 或 ast-grep 回傳碼 ≥2(工具、版本或規則包壞)歸 `cs-no-tool`,都只報不擋;「剖不出」只由語法樹的 ERROR 節點判;git 給不出逐行差異(二進位)時當成改到。
- **C# 的沒檢查到只有一個出口**:`.cs` 不進 `_TG_SRC_EXTS`(C# 副檔名取 `_choice_lang_exts("csharp")`,不手寫);推送路徑由新增告警閘那段(`_cl_say_lint_guard_notes`,擋下時經 `_cl_say_lint_block` 呼叫同一段)印,單跑 `lumos test-guard` 由它自己的比對結果印(文字與 `--json`);兩條都不經 `_unseen_files`、不看專案有沒有宣告測試平台。誠實層那格(`_unseen_guard_lines`、`_codeloop_unseen_step`)對 `.cs` 一律不印:兩處呼叫 `_unseen_files` 時一律傳 `_TG_SRC_EXTS` 加 C# 副檔名的聯集,有沒有 C# 結果都一樣(範圍 1、6、9 同一條規則)。沒有測試屬性的 `.cs`(正式碼、輔助檔)不逐檔列,只在抓不到清單 `_TG_LIMITS` 留一句「.cs 正式碼不比」。
- **依據:** 開源六專案 650 筆歷史回放的人工判讀(工作三十六)、九專案 2,690 支被刪測試檔的整檔刪除規則量測(工作三十五)、私有 xunit 語料 113 個提交(工作二十二)、三框架認得率(工作十九)。每個數字的樣本大小與限制在〈依據來源〉;工作十九、二十二的原始資料夾已不在,那幾列依據不可重驗(卷證只存了工作三十五、三十六與五十一的部分檔)。
- **拿不準的與代裁的:** 一律列在總綱 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉(一到二十七,含上級已裁的與編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06)、待使用者複核的);本篇引到時寫「〈要人裁〉第 N 項」或簡寫「代裁N」。判讀抽樣每類至多 20 筆,比例只能當量級看。

## 白話

推送前有一道「測試有沒有被偷改弱」的比對,像校對員拿新舊兩版考卷對照:答案被改了嗎、題目被劃掉了嗎、整張考卷不見了嗎。這道比對現在只看得懂 Kotlin 與 Java,C# 的測試檔它直接略過,只在旁邊講一句「沒比過」。

這份計劃教它看 C#。看得準的三種改法直接擋下,看不準的七種只提醒不擋,等三個月後拿實際資料再決定升級或拿掉。看不懂的檔案要明講「這支沒檢查到」,不能裝作看過;看不懂又改到測試本體的才擋。

## 為什麼

- **C# 測試檔現在完全沒比。** 主線的 `_TG_SRC_EXTS` 只有 `.kt` 與 `.java`;專案宣告了測試平台時,改到 `.cs`(測試檔或正式碼)`_unseen_guard_lines` 只印「改到 N 支 .cs 測試檔、M 支 .cs 正式碼,作弊比對只看 Kotlin/Java,沒比過它們」,沒宣告就什麼都不印。AI 改 C# 測試讓它變綠,這道閘看不到。
- **不能把九類全部擋。** 工作三十六的人工判讀:斷言被弱化讀 20 筆只有 7 筆是真的,沒有斷言讀 20 筆 11 筆是真的,測試不見讀 20 筆 10 筆是真的。這種準度擋下來,人只會習慣性放行。
- **不能用文字比對。** 工作八的正則原型 16 個弱化案例只抓到 5 個、還抓錯方法名。C# 的屬性、巢狀類別、字串插值要語法樹才切得準。
- **剖不出的不能靜默。** 工作三十六的漏報 5 筆裡有 3 筆是整支檔剖不出;工作三十五有 1 支真的整檔刪除因為剖不出而完全沒報。

PRIOR-ART: 同 repo 沿用兩樣——Kotlin 版比對的骨架([[Systems/test-guard]] 的改動清單、分岔點起算、候選指紋、接新增告警閘、放行)、選擇點那一套 ast-grep 跑法([[Systems/規格閘]] 的整批掃、失敗退回逐檔,連同工具路徑解析、輸出上限、常駐記憶體看門、暫存夾收尾,共用不另寫);世界解是三個測試框架各自的 Roslyn 分析器(xunit 的 xUnit1004 跳過、MSTest 的 MSTEST0003 方法形狀、NUnit 分析器),分析器都只看單一版本,「比兩版抓測試被改弱」的現成 .NET 工具前稿上網查過沒找到,所以比對自己做、切法借 ast-grep。

RETIRE-IF: 上線滿 12 週後,逐規則算 C# 擋下的**放行率**;一條規則「達標」= 那一條過了下面的最小樣本、而且放行率超過八成。**先看整段撤回:** `tq/expected-changed`、`tq/skip-added`、`tq/not-run` 三條同時達標 → 照〈回退〉比對那一半的逐項清單把 C# 這一段整個撤回(整段撤回優先,不再逐條降級);三條沒有同時達標時,單一條達標的 → 照〈回退〉「比對那一半只退某一類」把那一類降成提醒。單條降級過的規則之後不再有擋下事件,之後到期時整段撤回的判斷改成「三條都已降級或達標」。`tq/unparsable` 另算、不併進撤回判斷(它走自己那行 REVISIT)。**八成門檻**是設計者定、沒有量測依據;Tricorder 引的是一成,而且它的分子是人點「沒用」(見〈依據來源〉),這份的分子是人確認過的放行,兩者不同尺,所以不照抄一成;重定門檻見下面帶日期那行 REVISIT。**放行率** = 分子 ÷ 分母,逐規則算。**分母**是被擋下過的不重複指紋數。**分子只算人確認過的放行:** 分母集合裡、放行檔 `.lumos/lint-waivers.json` 有那個指紋的紀錄,而且那一筆 `origin` 不是 `ai`(缺 `origin` 欄的舊紀錄照主線 `_lint_waiver_ai_unacked` 當人放的),或 `acked` 是 true;AI 自己放、還沒人看過的不算(量的人在 Verification 另列這類筆數,不併入撤除判斷);不在分母集合裡的指紋(沒被擋下就先放行的)也不算。只算新增告警閘模式是擋(block)的專案(warn 專案不會被擋,沒有放行可數);不追「後來修掉沒有」(Tricorder 以「沒用」點擊率、CACM 2018 以「看了沒採取正面行動」當有效誤報,都是人明示的負面回饋除以顯示次數,見〈依據來源〉)。**分母讀事件、不重跑:** 讀接上的 C# 專案整本版控治理帳裡新增告警閘的擋下事件(範圍 9 的 `blocked`,`extra.scope` 是 `csharp`、`mode` 是 `block`),取事件裡放行後真的擋下的候選清單的 `rule`+`fp`,按 `fp` 去重(同一候選在 pre-push、`--keep-going`、`code-loop pass` 多記的不重算);不重跑 `lumos test-guard`;讀整本帳、不用只讀檔尾的度量讀取器 `_gov_metric_events`(它只讀檔尾 `_GOV_TAIL_CAP` 那一段,12 週的事件可能已被擠出檔尾)。治理帳的放行事件不帶指紋(只有選擇點放行才帶),所以分子只看放行檔。**截斷:** 事件的候選清單被 `_gate_event_fit` 截斷時,截掉的筆數 = 事件帶的該規則**放行後**候選筆數減清單長度;同一個 `range_start`、`range_end` 的幾筆事件(pre-push、`--keep-going`、`code-loop pass` 對同一範圍各記一次)截掉的筆數取最大值、不累加;截掉的筆數計入分母、不去重(同一候選在別次沒被截時會重算,分母偏大、放行率偏低;照實寫進 Verification),但**不計入最小樣本**(最小樣本只數去重後看得到的指紋)。**最小樣本(逐規則):** 那一條規則去重後擋下至少 20 個指紋、而且來自至少 2 個專案,才判那一條;不足或分母為 0 → 那一條這次不判、延到下一個到期日(**到期日加 12 週**:那行帶日期的 REVISIT 改成原日期加 12 週;20 筆與 2 個專案是設計者定、沒有量測依據)。這些只在消費專案自己的治理帳與放行檔量得到,工具鏈 repo 看不到,量的人在 Verification 筆記列出量了哪幾個專案。七類提醒的去留走〈只提醒的類別到期重看〉各行,不併進這裡。回退時這一行標 `[status:superseded]` 並寫 `[被取代:]`(〈回退〉第 9 步)。綁定測試另有自己的退場條件([[Projects/CSharp綁定測試讀結果檔_計劃]] 的 RETIRE-IF)。

REVISIT:[when-file:configs/ast-grep/csharp-test-guard/sgconfig.yml][by:2027-06-30] 比對那一半落地那次推送把這行改成「上線日加 12 週」的帶日期 REVISIT,到期由人評估上面 RETIRE-IF 整體(門檻、最小樣本、量法)還合不合用,不合用就改寫或撤掉 [closed:2026-12-21 第一版作廢改走第二版]
REVISIT:2027-06-30 第一次到期判讀後,依實際放行率分布(逐規則、人確認過的放行)重定八成門檻;到期時比對還沒落地或還沒做過第一次判讀,就把這行延 12 週並註明理由 [closed:2026-12-21 第一版作廢改走第二版]

## 現況(讀主線 c555d354e 的 `scripts/lumos` 得到的,實測與讀碼分開標;實作會疊在 [[Projects/CSharp選擇點回指_計劃]] 那批程式之上,那批已有、主線還沒有的另標「選擇點那批」)

| 項目 | 現況 | 怎麼知道的 |
|---|---|---|
| 認哪些副檔名 | `_TG_SRC_EXTS = (".kt", ".java")` | 讀碼 |
| 比哪兩版 | 起點是跟遠端主線的分岔點(`_tg_start`),終點是推送終點 | 讀碼 |
| 分幾層 | 單檔逐支比(`_tg_test_file`)、看整筆改動的跨檔層(`_tg_test_rules`,內含本體簽名一對一配改名搬家) | 讀碼 |
| 測試不見怎麼報 | `tq/test-removed` 已經是一支檔一筆,列出不見的函式名 | 讀碼 |
| 分級 | 每條規則只有一級:進候選。專案層級已有兩條只印不擋:新增告警閘設成 warn(候選照印、不擋),與起點是空樹找不到主線時候選只列不擋(`_cl_say_lint_guard_notes` 印)。**沒有「逐規則決定擋或提醒」的通道**,這份新增的是這個(`notes` 的每筆形狀照 `_tg_cand`,另帶級別欄,範圍 6) | 讀碼 |
| 指紋 | 規則、檔、函式識別名、第幾個;不帶行號(`_tg_cand`) | 讀碼 |
| 放行 | `lumos lint-waive <指紋> --rule … --file … --note "<為什麼放行>"` | 讀碼 |
| 比對出錯 | `_lint_new_guard` 回 error,閘記成沒跑完(kind=guard);專案把新增告警閘設成 block 才擋,warn 只印出 | 讀碼(`_lint_new_classify`);合約測試 `t_lint_new_test_guard_failure_blocks` |
| 誠實層 | 專案宣告了測試平台時,改到 `.cs` 測試檔或正式碼印支數與「沒比過它們」;沒宣告不印 | 讀碼(`_unseen_decl`、`_unseen_guard_lines`) |
| 讀檔上限 | 單檔 `_TG_MAX_BYTES`(5 MB)、`_TG_MAX_LINES`(10 萬行),總量 `_TG_MAX_TOTAL`,由 `_tg_read` 套用;`_TG_LIMITS` 不是數值,是「抓不到的」文字清單 | 讀碼 |
| 路徑分流 | `_tg_kind`(由 `_tg_kinds` 對改動前後兩個路徑各叫一次,任一邊是測試檔就算)用 `_rg_is_test_path` 與寫死 `Tests?\.(?:kt\|java)$` 判測試檔,也在這裡排除規則包樣本(`_RULEPACK_SAMPLE_RE`)、截圖、建置檔;其餘判正式碼送 `_tg_main_cands` | 讀碼 |
| C# 規則包 | 主線沒有;選擇點那批已有 C# 選擇點專用的 `configs/ast-grep/csharp-choice/`(`_CS_CHOICE_CFG_REL`),比對用的沒有。規則包樣本樣式 `_RULEPACK_SAMPLE_RE` 在選擇點那批改成由語言表衍生(`.kt`、`.kts` 加語言表各列的副檔名),已含 `.cs` | 讀碼 |
| 選擇點那批的掃描器 | `_choice_scan_parse` 的規則代號分桶綁死選擇點前綴(其餘代號判表壞)、只讀 `metaVariables.single`;`_choice_scan_one` 回傳碼不是 0 或 1 先丟例外、輸出上限檢查在後;`_choice_scan_each` 每支拿整個剩餘時間、失敗原因是自由文字;規則包設定由 `_choice_pack_cfg` 從語言表取 | 讀碼(選擇點那批);設計審 r2 編排者重現 |
| 比對逾時 | `_tg_analyze` 與 `_tg_test_rules` 過了截止時間就丟 `TimeoutError`(「比對工具超過截止時間」),閘記成沒跑完 | 讀碼;設計審 r2 編排者 grep 重現 |
| 新增告警閘的事件 | `_codeloop_lint_new_step` 經 `_gate_event_or_warn` 只記 `(kind, note)`,note 截 120 字,帶不出規則與指紋;`_gate_event` 本身有 `extra` 參數 | 讀碼;設計審 r2 編排者 grep 重現 |

沿用不動的:起訖兩版的取法、候選指紋、放行指令、比對出錯就記成沒跑完、讀檔上限(`_TG_MAX_BYTES`、`_TG_MAX_LINES`、`_TG_MAX_TOTAL`)、本體簽名配改名。C# 只換「怎麼切出測試方法、斷言、跳過與資料列」這一段,並新增提醒清單;另外 `.cs` 要在路徑分流之前先分出來(見範圍 1),而且只有判成測試檔的 `.cs` 內容留到比對(正式碼 `.cs` 分小批讀、判完那一批就丟,不長期占 `_TG_MAX_TOTAL`;範圍 1 第 2 步)。

## 範圍

1. **認 C# 測試檔與切法。**
   - **`.cs` 不進 `_TG_SRC_EXTS`**:C# 的副檔名一律取語言表那列衍生的 `_choice_lang_exts("csharp")`(選擇點那批已有,由測試平台表 `csharp-xunit` 的 `exts` 衍生),不手寫字面值、不另立常數;`_TG_SRC_EXTS` 照舊只有 `.kt`、`.java`,它的註解補一句「C# 另有一份:`_choice_lang_exts("csharp")`」。所以它的另一個讀者 `_tg_rb_entry`(規格閘紅燈版)不用改;誠實層兩處呼叫端一律傳 `_TG_SRC_EXTS` 加 C# 副檔名的聯集,`.cs` 不從 `_unseen_files` 出來(範圍 9)。副檔名大小寫不分(`Foo.CS` 照比),C# 判法與 `_unseen_files` 一致用小寫比(照 `_testmap_ext`)。是不是測試檔看內容:新舊兩版任一邊切得出至少一支測試方法就算,不看路徑、不看專案檔;兩版都剖不出時,第 3 步的 Python 正則判得出測試屬性就當測試檔處理(進 `unseen`、整檔刪除照報)。
   - 先用 Python 正則判有無測試屬性(兩版都沒有的 `.cs` 不送去剖),再用 ast-grep 切。改動清單裡沒有 `.cs` 時,下面讀檔順序的兩輪 `git grep` 都不跑;起點是空樹(`_tg_start` 回 `_EMPTY_TREE_SHA`、找不到主線)時 C# 比對整段跳過、不讀整個 repo,C# 結果帶 `no_baseline: true`(`--json` 頂層也帶),由範圍 6 的單一出口印一行「提醒:」開頭的「起點是空樹,C# 測試檔這次沒比」(S51)。
   - **測試屬性的基本清單**照 `_CS_TEST_ATTR_NAMES` 與 `_cs_test_attr_pattern()`(定義見 [[Projects/CSharp測試屬性共用清單_計劃]] 範圍 1;名字的判法(官方名、`Fact`/`Theory` 結尾、`Attribute` 尾、命名空間與 `global::` 前綴、名字後邊界)照 [[Projects/CSharp測試屬性共用清單_計劃]] 範圍 1,不在此重述),第 3 步判有無測試屬性的 Python 正則呼叫 `_cs_test_attr_pattern()` 組出;第 1 步的 `git grep -F -f <樣式檔>` 只當預篩,可以比清單寬、不得比清單窄。**差異:** 比對這邊另加第 1 步從被比那一版找到的自訂屬性;綁定測試的存在性檢查不認自訂屬性。
   - **名字化簡函式**(名字由實作定,例如 `_cs_attr_simple_name`;只用字串操作,不是正則):去 `global::` 前綴、去命名空間前綴(取最後一個 `.` 之後)、去 `Attribute` 尾(`Microsoft.VisualStudio.TestTools.UnitTesting.IgnoreAttribute` → `Ignore`)。範圍 4 的跳過屬性名(`Ignore`、`Explicit`、`Platform`、`OSCondition`、`IgnoreIf`、`Conditional` 開頭)、範圍 5 的 `[TestClass]`、範圍 6 的資料列名單,都先過它再比。**它不是測試屬性名的第二份樣式**:判「是不是測試屬性」只經 `_cs_test_attr_pattern()`(下一條與第 1 步的確認都走它),化簡函式只拿來比這份自己列的那幾個非測試屬性名(含 `TestClass`)。
   - **逐方法判「這個屬性是不是測試屬性」**:對 ast-grep 取回的每個屬性名(屬性節點的名字那一段原文,不含引數),用 `re.match(_cs_test_attr_pattern(extra), 名字 + "]")`,而且要比到名字結尾(`m` 不是 None 且 `m.end() == len(名字)`;後面那個 `]` 只是給樣式的名字後邊界用);`extra` 是第 1 步從被比那一版找到的自訂屬性名。範圍 1 第 3 步(整檔有沒有測試屬性)以外,範圍 3–6 要判「這支方法是不是測試」的地方都走這一條,不另寫比法。
   - **自訂測試屬性從被比的那一版找**:在起點與終點各自那一版的 `.cs` 裡找「類別繼承上述屬性」的宣告,各用各的清單。不拿現在分支頭的清單去比舊版。
   - **讀檔順序**(先後固定):
     1. **找自訂屬性宣告檔:** 在起訖兩版各跑一次 `git grep -z -l -F -f <樣式檔> <版本> -- ':(icase)*.cs'`(pathspec 用 `icase`,副檔名大小寫不分,`Foo.CS` 也找得到,跟上面「副檔名大小寫不分」與 S45 一致)。**樣式檔**每行一個固定字串,在執行時組出、不在程式裡寫死:`_CS_TEST_ATTR_NAMES` 每個名字加 `Attribute` 尾,加上 `TestClassAttribute`(收 `TestClass` 是為了範圍 5,見下);第二輪起再加前幾輪已收的自訂類別名(原樣,見下面「多層繼承」)。樣式檔放在 C# 入口自己開的一個暫存目錄裡(`tempfile.TemporaryDirectory`,前綴用這份的具名常數 `_TG_CS_TMP_PREFIX`),收尾政策跟掃描暫存夾同一套(〈暫存與中斷〉):正常結束與例外由 `with` 收,SIGTERM 或強殺留下的由下一次 C# 入口呼叫的 `_isolated_worktree_sweep(repo, _TG_CS_TMP_PREFIX)` 一天後收。固定字串是子字串比對,`SkippableFactAttribute`、`MyFactAttribute` 照樣被 `FactAttribute` 比中,所以預篩仍是基底名的超集,`Fact`、`Theory` 結尾的名字不必列名;不用正則,也就沒有部分平台(例如 macOS 系統正則)的 `-E` 不認 `\b`、`\s` 的問題。**預篩不依賴冒號同行**:只比基底名那一段,冒號、換行、註解都交給下面的 Python 跨行確認(`class C :⏎ FactAttribute` 冒號在行尾、`class H : /* c */ FactAttribute` 中間夾註解的,逐行比對都比不中冒號那一段,所以不比冒號)。宣告端的基底寫的是型別名本身(C# 規格只在**使用**屬性時可省略 `Attribute` 尾,繼承時寫的是型別名),所以第一輪只放加尾的名字。共用清單那份([[Projects/CSharp測試屬性共用清單_計劃]])的 S5 條款現在寫「常數裡每個名字都被這個樣式比中」,它的回頭條件寫明這份落地時把比對那半的斷言改成「常數裡每個名字加 `Attribute` 尾都被比中」;樣式檔裡每個加尾名字就是一行,這句照樣成立。`-z` 讓非 ASCII 檔名照原字輸出、不被跳脫成引號八進位;`git grep -z -l <版本>` 輸出的每筆帶 `<版本>:` 前綴,取路徑前要剝掉。回傳碼 0、1 算掃完,≥2 當比對出錯。**跨行確認:** 命中檔讀出內容(讀法同第 2 步、受同一個讀取額度),先用選擇點那批的 C# 剝法剝註解與字串(`_strip_c_comments(…, csharp=True, blank_strings=True, keep_length=True)`,掃描本體 `_cs_strip_spans`),再用 Python 正則跨行找類別宣告,**只收**「第一個基底型別去 `Attribute` 尾後,交給 `_cs_test_attr_pattern(extra)`(`extra` 帶前幾輪已收的自訂名;比法同下面「逐方法判」那條,比到名字結尾)判成測試屬性名」的;不另看宣告的類別名有沒有 `Attribute` 尾,也不在函式外另寫一份「常數裡的名字、`Fact`/`Theory` 結尾」的判法。`class InitialFixture : CoreTest<X>` 這類測試基底類別,基底 `CoreTest<X>` 判不成測試屬性名,不收。同一次確認另收「基底型別過名字化簡函式後是 `TestClass`(或已收的 `TestClass` 衍生名)」的類別名,放進另一份清單給範圍 5 判 `[TestClass]` 用(例 stryker-net 的 `TestClassWithIgnoreIfSupportAttribute : TestClassAttribute`)。**取出類別名時:** 有 `Attribute` 尾就去掉再交 `_cs_test_attr_pattern()` 的額外名字參數(`class MyFactAttribute : FactAttribute` 交 `MyFact`),沒有尾的原樣交(`class SlowTest : TestAttribute` 交 `SlowTest`);那個參數的名字套同一套 `Attribute` 尾規則,所以 `[MyFact]` 與 `[MyFactAttribute]` 兩種寫法都比得中。**多層繼承:** 下一輪預篩的樣式檔加找到的類別名**原樣**(宣告端的基底寫的是型別名本身:`class C2Attribute : MyFactAttribute` 的基底是 `MyFactAttribute`、`class C3 : SlowTest` 的基底是 `SlowTest`),再找一輪,最多三層;第四層以上不追(已知限制,見下面的 REVISIT)。**上限:** 收到的自訂名字數設具名常數(例如 `_TG_CS_CUSTOM_MAX`;值由實作定);超過時不再往下找,改動清單裡還沒判的 `.cs` 那批記 `unseen`(原因代碼 `cs-scan-timeout`、子類 `limit`,範圍 8),不記比對出錯。樣式從檔讀、不放命令列,沒有命令列長度的天花板,所以不設樣式長度上限。**UTF-16 的宣告檔**:`git grep` 比不中、跨行確認也不讀,只掛那種自訂屬性的測試檔會判不出(已知限制,列進 `_TG_LIMITS`)。
     2. **取兩版位元組(分類讀取分小批):** 改動清單裡的 `.cs`(`_tg_changes` 已給原字檔名)用既有的 `_nodehome_cat_blobs_capped` 分小批取兩版位元組(每批**限位元組**:用已問到的大小累加,一批的總大小不超過具名常數 `_TG_CS_READ_BATCH_BYTES`(例如 32MB,名字照實作定);單支就超過它的那支自成一批;不另寫逐物件串流讀法):它先用 `_nodehome_cat_sizes` 問大小、超過 `_TG_MAX_BYTES` 的不讀(回 None),再一次讀進那一批。呼叫前自己先問一次大小、經 `sizes` 參數帶進去,好分辨「那一版沒有這支檔」(大小是 None)與「太大沒讀」;每批呼叫都把 C# 段的截止時間經 `deadline` 參數傳進去(不傳時每次 git 呼叫用預設的 60 秒,會超過 C# 段的總截止)。**讀取額度只有一個 `_TG_MAX_TOTAL`**(分類、宣告檔確認與測試檔共用,併進 `_tg_analyze` 同一個 `consumed`):每批呼叫時 `max_total_bytes` 帶 `_TG_MAX_TOTAL` 減掉已保留的(`consumed`);一批判完有沒有測試屬性(第 3 步),沒有的立刻丟掉、不計入 `consumed`,只有判成測試檔的內容留下並計入。單檔超過 `_TG_MAX_BYTES`、或被這一批的總量排掉的那支列 `cs-too-large`(子類 `file`)。這樣**記憶體尖峰約是兩倍批量加已保留的測試檔內容**(`_nodehome_cat_blobs` 先把整批輸出收進記憶體、再切出每支的副本,同一時間兩份;已保留的測試檔內容上限 `_TG_MAX_TOTAL`;寬鬆解碼那一份字串另計);正式碼讀完那一批就丟,不排擠測試檔的額度(S49)。第 1 步讀宣告檔走同一個讀法與同一個額度,讀完就丟、不計入 `consumed`;因額度或單檔上限略過的宣告檔單獨計成 `--json` `stats` 裡的一個數(跳過的宣告檔數,範圍 9),不另開位元組上限。**解碼順序:** 分類先用寬鬆解碼判有無測試屬性(屬性名都是 ASCII):開頭有 UTF-16/32 的 BOM 就照那個編碼解(解不開的換成替代字元;**先判 UTF-32 再判 UTF-16**:UTF-32 LE 的 BOM `FF FE 00 00` 前兩個位元組就是 UTF-16 LE 的 BOM,先判 UTF-16 會解錯),其餘用 latin-1(每個位元組都解得開);判成測試檔才用 `_choice_decode` 嚴格解碼,有 BOM 以外的 UTF-16/32 特徵或嚴格 UTF-8 解碼失敗才 → `cs-unreadable`(子類 `encoding`)。舊編碼(例 Big5)的非測試 `.cs` 判不到測試屬性,不列。**UTF-16 沒有 BOM、內容全是 ASCII 字元的檔**:寬鬆解碼後屬性名中間夾著空字元,判不到測試屬性,不列(已知限制,列進 `_TG_LIMITS`);帶 BOM 的 UTF-16 測試檔由 S45 涵蓋。**含空字元(NUL)的 UTF-8 檔不歸 `cs-unreadable`**:NUL 是合法的 UTF-8,`_choice_decode` 只驗嚴格 UTF-8、解得開,所以照 S38 與〈實務隱患〉走 `tq/unparsable` 與 `cs-parse-error`(git 給不出逐行差異時當成改到)。
     3. **判有無測試屬性:** 對第 2 步寬鬆解碼的文字,先用選擇點那批的 C# 剝法剝註解與字串(同第 1 步的跨行確認;與 [[Projects/CSharp測試屬性共用清單_計劃]] 存在性檢查先剝再比同向,註解掉的 `// [Fact]` 不算),再以 Python 正則判有無測試屬性:呼叫 `_cs_test_attr_pattern()`,用它的選填參數帶入第 1 步找到的自訂屬性名(有 `Attribute` 尾的去尾、沒有的原樣),不另寫第二份正則;它回傳的是「屬性名」那一段,呼叫端只在前面接「`[` 或 `,` 之後(可隔空白)」,所以屬性清單裡任何位置的名字都算(`[Trait("Category","Unit"), Fact]` 的 `Fact` 在逗號後面,照算;S41);沒有的不送去剖。規則包 YAML 只切出全部方法與它們的屬性,**屬性名是不是測試屬性的判斷全在 Python**(YAML 呼叫不到 `_cs_test_attr_pattern()` 這個建構函式;逐方法的判法見上面「逐方法判」那條)。
   - **自檢:** 樣本裡含 `[Fact]` 的 `.cs` 必須被第 3 步判成測試檔;自訂屬性宣告樣本(單行、跨行(冒號在行首與冒號在行尾兩種)、兩層繼承、類別名沒有 `Attribute` 尾的 `class SlowTest : TestAttribute`)必須被第 1 步找到,測試基底類別(`class InitialFixture : CoreTest<X>`)不得被收成自訂屬性(S42)。
   - 識別名是「類別路徑.方法名(參數型別清單正規化)」,多載各自一個識別名;方法名後加方法型別參數個數(寫法同下面類別名的反引號慣例,例 `` M`1(int) ``),`M(int)` 與 `M<T>(int)` 不相撞;同一支檔在 `#if`/`#else` 兩邊各有一份同名同參數的,加第幾份的序號。**配改名(本體簽名):** 舊版有、新版沒有的識別名,跟新版有、舊版沒有的,用**方法本體正規化後的簽名**一對一配(照原型 `bsig`:方法本體原文去掉註解、再去掉所有空白;配過的消耗掉);配上的視為既有測試、拿舊版那支來比(範圍 4、5、6 的「既有測試」都含它;只改命名空間或類別名、本體沒動的測試因此不當成「刪一支加一支」)。**類別路徑** = 檔案範圍命名空間(`namespace A.B;` 套全檔;它的語法樹節點只涵蓋那一行、不包住後面的類別,所以不能用「節點範圍包含」推,要另外記下來套到全檔)+ 外層命名空間區塊(由外到內)+ 外層類別(巢狀類別帶外層名);同檔不同命名空間的同名類別因此不相撞。泛型類別名後加型別參數個數(例 `` Outer`1 ``,寫法照 .NET 型別名的反引號慣例),`Foo<T>` 與 `Foo` 不相撞。**參數型別正規化:** 參數清單只取參數節點、濾掉逗號等分隔符(同範圍 3 引數那句);參數上的屬性(`[CallerMemberName]` 這類)去掉;`this`、`scoped` 修飾去掉;型別文字照語法樹節點文字去空白(元組 `(int a, string b)` 與帶逗號的泛型 `Dictionary<int, string>` 也是取整個型別節點的文字再去空白,不靠逗號切)、去 `global::`;不做 `int`↔`System.Int32` 對映;`ref`/`out`/`in`/`params` 與可空 `?` 保留;預設值去掉。外層路徑超過 `_TG_MAX_PATH_CHARS` 時照 Kotlin 換成前段加摘要;單行超過 `_TG_MAX_LINE_CHARS` 照 Kotlin 抹掉再比,但那支檔另列 `unseen` 帶 `cs-too-large`(子類 `line`),只報不擋(範圍 8)。

REVISIT:[when-file:configs/ast-grep/csharp-test-guard/sgconfig.yml][by:2027-06-30] 比對那一半落地後,數自訂測試屬性繼承第四層以上(第 1 步只追三層)在接上的專案出現幾次;有就開計劃把層數改成追到不再有新名字 [closed:2026-12-21 第一版作廢改走第二版]
   - **`.cs` 在 `_tg_kinds` 之前就分流**:依 C# 副檔名(`_choice_lang_exts("csharp")`,大小寫不分)分出來,不走 `_rg_is_test_path` 與寫死 `kt|java` 的路徑判斷、不送 `_tg_main_cands`(那是 Kotlin 的正式碼偵測);太大或讀不出時不出 Kotlin 那套 `tq/too-large`、`tq/unreadable` 候選,改照範圍 8;檔名不是 UTF-8 或含換行的 `.cs` 也在這裡剔出,直接列 `unseen`(範圍 8),不送 `_tg_read`。提前分流是為了把它交給 C# 比對入口。`_tg_kind` 本身不加 `.cs` 的分支:`.cs` 不在 `_TG_SRC_EXTS`,`_tg_kind` 對它回 None,Kotlin 那條路根本讀不到它(S37)。
   - **C# 回報的路徑一律 `nfc()`**:`unseen`、`notes`、候選與彙總事件裡的路徑都先過既有的 `nfc()` 再回報(`_tg_changes` 回原字、`_sc_changed_files` 與 `_unseen_files` 那一路是 NFC,不統一會讓非 ASCII 檔名在誠實層對不上)。
   - **改名成非 `.cs`:** 舊路徑是 C# 測試檔、新路徑副檔名不是 `.cs`(例 `FooTests.cs` → `FooTests.cs.disabled`)→ 當成整檔刪除,走 `tq/file-removed` 與甲乙規則(範圍 7;S43)。**反方向(重新啟用):** 舊路徑副檔名不是 `.cs`、新路徑是 `.cs`(例 `FooTests.cs.disabled` → `FooTests.cs`)→ 照讀舊版位元組、兩版照比(不把整支當新增;不然原本就帶 `[Ignore]` 的每支都會被當成「新測試一出生就無條件跳過」擋下)。分流條件因此是「新舊兩個路徑任一邊副檔名是 `.cs`」。
   - **`.cs` 正式碼不比**:不送 `_tg_main_cands`(Kotlin 唯一的正式碼規則 `tq/test-env-sniff`),C# 這份也不做正式碼規則;沒有測試屬性的 `.cs`(正式碼、輔助檔)不逐檔列進 `unseen`,只在 `_TG_LIMITS` 留一句「.cs 正式碼不比」(範圍 10)。C# 的沒檢查到只由 C# 比對自己的結果輸出(推送路徑經新增告警閘那段、單跑經 `lumos test-guard` 自己;範圍 6、9),不經 `_unseen_files`,誠實層那格對 `.cs` 一律不印,所以同一支檔只會出現一次。
   - **規則包樣本:** C# 分流前先套 `_RULEPACK_SAMPLE_RE`(`configs/ast-grep/csharp-test-guard/samples/` 底下故意寫壞的 `.cs` 不進 `candidates`、`notes`、`unseen`);排除規則包樣本原本寫在 `_tg_kind` 裡,`.cs` 提前分流就走不到那裡。新舊兩個路徑各套一次,照 `_tg_kinds` 對 Kotlin 的做法:**兩邊都在樣本夾才不比,一邊在就照比**(測試檔搬進樣本夾、或從樣本夾搬出來,照整檔刪除或新增判,不整支消失)。
   - `_TG_SRC_EXTS` 的另一個讀者 `_tg_rb_entry`(規格閘紅燈版那一段)不用改:`.cs` 不在 `_TG_SRC_EXTS`,`.cs` 的紅燈版照舊回路徑不合法、不會拿 Kotlin 的 `_tg_functions` 去切;C# 紅燈版這份不做(見〈不做〉)。既有測試 `t_honest_tg_rb_entry_reads_src_exts`(釘 `_tg_rb_entry` 讀 `_TG_SRC_EXTS`)因此照舊成立;`t_honest_test_guard_names_unseen_cs`(釘誠實層對 `.cs` 的唸法)要跟著改,見〈舊否決比對〉;改測試檔要先簽名(`lumos anchor approve`)。
2. **規則包與樣式自檢。**
   - 新開 `configs/ast-grep/csharp-test-guard/`(新增),只放「怎麼切」的樣式與樣本檔(樣本放 `configs/ast-grep/csharp-test-guard/samples/`(新增));「怎麼判」留在 `scripts/lumos` 一個地方。目錄照鄰居 `csharp-choice` 放 `configs/ast-grep/csharp-test-guard/sgconfig.yml`(新增,`ruleDirs` 指規則目錄),規則代號除語法錯誤規則外一律 `tg-` 開頭。**語法錯誤規則:** 規則 id 照選擇點那批叫 `syntax-error`(即 `_CHOICE_SYNTAX_RULE`,`_choice_scan_parse` 靠這個 id 歸到語法錯誤桶),但規則檔是這份自己的 `rules-syntax/`,**只放 `kind: ERROR`**,不沿用選擇點那批 `csharp-choice` 規則包裡的語法錯誤規則檔(rules-syntax 目錄下的 error.yml;那份除了 ERROR 節點另有宣告運算式、指派、二元、轉型四種猜測形狀,實測把合法的 `(count) - 1`、`(a) + b`、`a < b, c > d` 判成語法錯誤;選擇點拿它找「剖錯的地方」可以寬,這份拿它判剖不出會誤擋)。規則包樣本加一支含 `(count) - 1` 的合法方法,標 `// MISS syntax-error`。樣本行尾標記照 `csharp-choice/samples` 的格式(`// HIT tg-…`、`// MISS tg-…`)。自檢用專用測試,不掛 `check.py --choice-pack`(`choice_sample_problems` 綁選擇點型錄,這份沒有型錄;代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第二十七項);**讀標記重用選擇點那批 `configs/ast-grep/kotlin-android/check.py` 的 `_choice_sample_marks(samples_dir, ext)`**(傳這份的 `samples/` 與 `.cs`;它的標記正則 `[\w -]+?` 認得 `tg-…` 與 `syntax-error` 這種規則 id;設計審 r3 改稿代理在 csharp-l2b 那批 cdd0f361d 讀過它存在),不另寫一份解析 `// HIT`、`// MISS` 的程式。
   - **規則清單**(每條只切、不判;帶回的變數由 `_choice_scan_parse` 收進命中的 `mv`,多節點的走 `metaVariables.multi`):

     | 規則 id | 切出的節點種類 | 帶回的變數 |
     |---|---|---|
     | `tg-type` | 類別、struct、record(`class_declaration`、`struct_declaration`、`record_declaration`) | 名字、型別參數清單、基底清單、本體(`{…}` 那一段的範圍) |
     | `tg-ns-block` | 命名空間區塊(`namespace_declaration`) | 名字 |
     | `tg-ns-file` | 檔案範圍命名空間(`file_scoped_namespace_declaration`;節點只涵蓋那一行,判讀端套全檔,範圍 1) | 名字 |
     | `tg-method` | 方法(`method_declaration`) | 名字、型別參數清單、參數清單(多,只取參數節點)、回傳型別、本體(區塊本體或運算式本體 `=> …`) |
     | `tg-mod` | 修飾字(`modifier`,一個修飾字一筆) | 修飾字文字 |
     | `tg-attr` | 屬性(`attribute`,一個屬性一筆) | 名字、引數清單(多,只取引數節點) |
     | `tg-call` | 呼叫頭是斷言頭或跳過呼叫頭的呼叫(`invocation_expression`;用 ast-grep `constraints` 對呼叫頭的 meta 變數加正則,正則由斷言頭清單組出,見下面〈`tg-call` 只收斷言頭〉;不看父節點種類,宣告、指派、lambda 本體裡的斷言照收) | 呼叫頭、引數清單(多,只取引數節點) |
     | `tg-if` | `#if`/`#elif`/`#else` 分支(`preproc_if`、`preproc_elif`、`preproc_else`) | 條件文字 |
     | `syntax-error` | 語法錯誤(`kind: ERROR`) | — |

     節點種類名照 tree-sitter-c-sharp 的文法,實作時以規則包樣本核對(每條至少一個 HIT,S3);表上的名字與變數名可照實作調,但每一列要有一條規則、帶回的變數要齊。**修飾字與屬性各自一條規則,不掛在方法或型別規則上:** 一條規則的單節點變數只帶得回一個節點(設計審 r2 編排者實測:`kind: method_declaration` 加 `has: {kind: modifier, pattern: $MOD}` 對 `public static async void M1()` 只回 `public`),所以修飾字、屬性逐個各一筆,由判讀端用**位元組範圍歸屬**:一筆修飾字或屬性只歸給包住它的**最內層**方法(或型別)宣告,而且位置要在那個宣告的本體開始之前;落在參數上的屬性(`[CallerMemberName]`)、本地函式(`local_function_statement`)的修飾字與屬性不歸給外層方法。屬性清單被 `#if` 切開時照實測歸:tree-sitter 把方法的範圍從 `#if` 那一行起算,切開的屬性照樣落在「方法範圍內、本體之前」(範圍 4)。規則包樣本補這幾種:多個修飾字(`public static async void`)、參數上的屬性、本地函式帶屬性、屬性清單被 `#if` 切開。**`tg-call` 只收斷言頭:** 規則照原型 `cs_tg_v3b.py.txt` 的 `A_INV`/`as` 兩條的做法,看「呼叫的是誰」、不看「呼叫在哪」:`kind: invocation_expression`,呼叫頭(function 那一段)綁一個 meta 變數,`constraints` 對它加正則,只回呼叫頭比得中的呼叫。**正則由斷言頭清單組出:** 清單是 `scripts/lumos` 的一個具名常數(例如 `_TG_CS_CALL_HEADS`,名字照實作定),內容是原型 `AHEAD` 的斷言頭樣式加範圍 4 跳過呼叫頭那條正則(跳過呼叫也要收來判跳過),錨點照原型原樣(原型就是拿 `AHEAD` 當 ast-grep `regex` 用);前面另容 `global::` 與命名空間前綴(範圍 3〈斷言頭的比法〉)。規則包是靜態 YAML、讀不到 Python 常數,所以組出的正則寫進 `tg-call` 的規則檔,S3 那支樣式自檢測試另斷言規則檔裡的正則跟常數組出的一字不差(改了清單沒重組規則檔就紅)。**巢狀扣除在 Python 端做:** 收回來的斷言呼叫裡,位元組範圍落在另一筆斷言呼叫之內的扣掉不另算(照原型 `as` 的 `not inside` 條件);例外照原型的 `Assert.Multiple` 外框再加 `Assert.All`:外框類(`Assert.Multiple`、`Assert.MultipleAsync`、`Assert.All`)本身不算一句、也不吞內層,所以 `Assert.All(xs, x => Assert.Equal(1, x))` 算一句 `Assert.Equal`、外層不另算(範圍 6;原型的 `as` 只對 `Assert.Multiple` 開例外,`Assert.All` 那一半是這份新增,工作三十六的準度數字不涵蓋)。**輸出量:** ast-grep 只輸出比得中的呼叫,輸出量是各筆斷言呼叫原文長度的總和,跟斷言呼叫數成正比;長流暢串裡的非斷言呼叫不收(第二輪擔心的 `a.B().C().D()…` 平方輸出不再成立,r2 資源席實測全收時 63KB 的串輸出 299MB)。剩下的極端情形是同一串接很多斷言(FluentAssertions `.Should().Be(1).And.BeGreaterThan(0).And…`,每一節斷言的原文都含前面整串),輸出對串內斷言節數仍是平方,由輸出上限擋、歸 `cs-scan-timeout` 子類 `output`(只報不擋,〈實務隱患〉效能條)。**同檔輔助方法的呼叫不從 `tg-call` 取:** 範圍 6 的「輔助方法遞移」要的是呼叫了哪些同檔方法,照原型 `calls_any` 從方法本體原文(先用選擇點那批的 C# 剝法剝註解與字串)以正則取呼叫名,不靠規則包。
   - 規則包樣本的檔名樣式不用再改:選擇點那批已讓 `_RULEPACK_SAMPLE_RE` 由語言表衍生、含 `.cs`;這份只確認 C# 分流有套到樣本排除(見範圍 1)。
   - **每條樣式至少一個正例真的比得中**,寫成一支測試;判讀程式裡的每條正則(跳過屬性名、跳過引數名、跳過呼叫名)同樣每條至少一個正例。
   - 整批掃、失敗退回逐檔、結束碼 0 與 1 算掃完,照選擇點那一套;**工具不在也照它**(選擇點那批「沒裝只提醒」):沒裝 ast-grep 歸 `cs-no-tool`、只報不擋(範圍 8;代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第二十三項)。**剖不出只由 ERROR 節點命中判**(`syntax-error` 命中 → `cs-parse-error`);ast-grep 的回傳碼不是剖不出的訊號:語法錯誤的檔照樣回 0,回傳碼非 0 只來自 `error` 等級規則命中或工具本身失敗(實測規則 YAML 打錯回 8、語法錯誤檔回 0;ast-grep 文件〈severity〉)。所以**回傳碼 ≥2 一律當成工具、版本或規則包問題,歸 `cs-no-tool`(子類 `rc`)**,只報不擋,不分 1 支或多支(範圍 8)。
   - **掃描器共用選擇點那批的,不另寫第二份。** 逐函式要改的:
     - `_choice_scan_parse`:規則代號分桶改由呼叫端傳入(選擇點傳型錄前綴,這份傳 `tg-` 前綴與語法錯誤規則);同時收 `metaVariables.multi`(範圍 3 取引數清單要用)。不認得的代號照舊判表壞(對這份的規則包來說就是規則包壞,比對出錯)。
     - `_choice_scan_one`、`_choice_scan_each`:失敗帶機器可讀的種類,種類固定五個:`timeout`(單檔或總時限)、`signal`(回傳碼小於 0,例如 SIGXFSZ 的 -25)、`output`(輸出超過讀取上限)、`rss`(常駐記憶體超過)、`rc`(回傳碼 ≥2)。種類掛在 `_ChoiceUnverifiable` 新加的 `kind` 屬性上(預設 None,選擇點既有的丟法不用改),文字照舊。判讀依種類分流:`rc` → `cs-no-tool`(子類 `rc`);其餘 → `cs-scan-timeout`(資源與時限,子類照範圍 8)。不解析中文文字。**單檔上限**加在 `_choice_scan_each` 的新選填參數(例如 `per_file`,預設 None;None 時每支照舊拿整個剩餘時間,選擇點行為不變),這份傳 `_TG_CS_FILE_TIMEOUT`,每支取它與剩餘時間的較小者。
     - `_choice_pack_cfg`:規則包路徑只有一個決定處——語言表 `_CHOICE_LANGS` 那一列。那一列現在只有一個 `pack_cfg` 欄,改成加一個規則包對照(例如 `pack_cfgs`,鍵是規則包名、值是設定檔相對路徑;C# 那列有 `csharp-choice` 與 `csharp-test-guard` 兩鍵,`pack_cfg` 照留或改成從 `pack_cfgs` 取選擇點那一鍵,由實作定,但路徑字面只寫一次),`_choice_pack_cfg` 改成收語言與規則包名、從表取(選填,不給規則包名時照舊取選擇點那一個);不在呼叫端另起路徑字串。它只管設定檔路徑,不管暫存前綴。
     - `_choice_scan`(暫存前綴寫在這裡,不在 `_choice_pack_cfg`:現況是 `tempfile.TemporaryDirectory(prefix="lumos-choice-")` 寫死):要改四處,全部是選填參數、預設照舊。(一)暫存前綴改成參數,選擇點照舊用 `lumos-choice-`,這份**新開一個比對專用前綴**,給具名常數 `_TG_CS_TMP_PREFIX`(值例如 `lumos-tg-`,照鄰居 `_FIX_CHECK_PREFIX` 的寫法)由參數帶入,範圍 1 第 1 步的樣式檔暫存目錄也用它;殘骸清理怎麼收它見〈暫存與中斷〉。(二)暫存檔副檔名現在從語言表查 `_CHOICE_LANGS[lang]["scan_ext"]`,這份照語言表取(C# 那列)。(三)`_choice_pack_cfg(lang)` 的呼叫改成帶規則包名(從語言表取,上一條)。(四)**第三個回傳值 `bad` 不改形狀**(仍是 `{檔: 文字}`;選擇點的 `_choice_compute` 把它當文字併進 `unverified`),種類另由新的選填參數帶回:呼叫端傳一個 dict(例如 `kinds={}`),掃描把每支失敗檔的種類填進去(`{檔: 種類}`);沒傳就不填。選擇點呼叫端 `_choice_compute` 與它的測試不動。另外,這份把新舊兩版一起餵進同一次 `_choice_scan`,`texts` 的鍵要分版而且**新舊交錯**(例如 `<路徑序號>/new`、`<路徑序號>/old`,序號補零到同寬),不用 `old/`、`new/` 前綴:`_choice_scan` 照鍵排序寫檔、逐檔時照這個順序掃(`enumerate(sorted(texts.items()))`),用前綴時所有新版排在所有舊版前面,截止到了被丟的全是舊版;交錯後同一支的兩版相鄰。結果與 `bad`、`kinds` 照鍵拆回兩版。**兩版都有結果才分析:** 一支檔只要有一版的鍵在 `bad` 裡,整支記 `unseen`(原因照那一版在 `kinds` 裡的種類,範圍 8)、不進候選,不拿有結果的那一版單邊判(S24)。
     - `_choice_scan_batch`:呼叫 `_choice_scan_parse(raw, names, texts, lang)` 的地方改成帶規則代號分桶參數(同上面 `_choice_scan_parse` 那條);整批失敗照舊回 None、退回逐檔,不分種類。
     - `_choice_sg_run`:`rss`(常駐記憶體超限)這個失敗種類是在它裡面 `raise _ChoiceUnverifiable(自由文字)` 丟出的,改成帶 `kind="rss"`;`_choice_scan_one` 那邊的 `timeout`、`signal`、`output`、`rc` 同樣帶 `kind`;**它不屬於「一起沿用」那一條**,要改。
     - 輸出裡出現分桶以外的規則代號(`_choice_scan_parse` 判表壞):那是工具鏈自己的規則包與程式不同步,不是 ast-grep 拒跑,照舊算比對出錯(跟回傳碼 ≥2 不同)。
     - 嚴格解碼用 `_choice_decode`(去 BOM、嚴格 UTF-8、統一換行);換行統一後行號仍以 git 的行為準(`\r\n` 換成 `\n` 不增減行數)。git 判二進位用 `_choice_binary_changed`,但政策不同:選擇點那批遇二進位是另一套處理,這份當成改到(範圍 8),是代裁十四的刻意差異。
     - **大小寫不分:** 沿用的 `_choice_binary_changed` 內部用 `f[0].endswith(exts)` 比副檔名(分大小寫,`Foo.CS` 會漏),它不是呼叫端先 casefold 就能繞過的,所以加一個選填參數(例如 `icase=False`,預設照舊)讓它比副檔名前先轉小寫,這份傳 True;`_RULEPACK_SAMPLE_RE`(`\.cs$` 分大小寫)由這份的呼叫端把路徑的副檔名那段轉小寫再比。增刪行的取法見範圍 8〈增刪行怎麼取〉(`_ns_diff` 取、`_notelines_parse_hunks` 解析,pathspec 只放判成測試檔的字面路徑)。
     - 一起沿用(不改)工具路徑解析 `_lint_wt_resolve_tool`、版本查詢 `_choice_sg_version`、沒裝工具的例外 `_ChoiceNoTool`(→ `cs-no-tool` 子類 `missing`)、整批占比 `_CHOICE_BATCH_SHARE`、輸出上限 `_LINT_SARIF_MAX_BYTES`、常駐記憶體看門 `_choice_sg_rss` 與 `_CHOICE_SG_RSS_MAX`、暫存夾登記 `_LINT_WT_REG` 與 SIGTERM 收尾(收尾的範圍見〈暫存與中斷〉)。
   - **時限(三個具名常數,值不變):** `_TG_CS_SHARE`(0.6)、`_TG_CS_FILE_TIMEOUT`(30 秒)、`_TG_CS_CLI_TIMEOUT`(120 秒);名字照實作定也行,但要點名,S24 調小的就是這三個。**C# 段的總截止從 C# 入口起算**:進入 C# 比對時取比對剩餘時間的 `_TG_CS_SHARE`,涵蓋兩輪 `git grep`(範圍 1 第 1 步)、分類讀取(第 2 步)與掃描;掃描的整批最多占掃描開始時剩餘時間的一半(同 `_CHOICE_BATCH_SHARE`,剩下給逐檔);其餘四成留給後處理(增刪行比對、提醒判讀、整檔刪除規則、紅燈版)。每支檔另設單檔上限 `_TG_CS_FILE_TIMEOUT`(經 `_choice_scan_each` 的新選填參數,取它與剩餘時間的較小者)。六成與 30 秒是設計者定、沒有量測依據(代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第二十項;回頭條件見〈只提醒的類別到期重看〉逾時那一行)。推送路徑的剩餘時間從新增告警閘的截止時間(`budget_sec` 算出的那個)算;`lumos test-guard` 單獨跑(`cmd_test_guard` 現在呼叫 `_tg_analyze` 不帶截止時間)、或程式化呼叫 `_lint_new_verdict`、`_lint_new_guard` 不帶截止時間(`deadline` 是 None;測試裡常見)時,都給 `_TG_CS_CLI_TIMEOUT`,**只當 C# 段的總時限**(傳給 C# 入口、不傳進 Kotlin/Java 的 `_tg_analyze` 路徑),Kotlin/Java 單獨跑照舊沒有時限(跟〈不做〉一致)。掃描量是兩版:N 支 C# 測試檔送進掃描的是 2×N 份文字(新增檔、刪除檔只有一版)。
   - **逾時怎麼歸:** C# 段截止到了還沒做完的檔(還沒判測試屬性、還沒讀或還沒掃)→ `cs-scan-timeout`(子類 `deadline`)、不擋;兩輪 `git grep` 自己逾時也一樣,改動清單裡還沒判的 `.cs` 全記這一條。後處理本身超過總截止 → 照 Kotlin 既有行為(`_tg_analyze` 丟 `TimeoutError`)記成沒跑完,這是既有的「比對出錯不放行」,不是新偏離。
   - **暫存與中斷:** ast-grep 的暫存夾用系統隨機暫存夾(`tempfile.TemporaryDirectory`),夾裡的檔名用序號、不用 repo 路徑;掃描暫存夾登記進既有收尾登記 `_LINT_WT_REG` 的單槽 `work`(跟 `_choice_scan` 一樣:現況是 `_choice_scan` 自己開了工作樹模式、`_LINT_WT_REG` 原本是 None 時才設 `_LINT_WT_REG["work"]`;外層已在工作樹模式時那個槽是外層的,不覆蓋,那種情況掃描暫存夾只靠 `with` 區塊的 `finally` 收);`_ChoiceCsRun.run` 不登記(它的結果夾屬 [[Projects/CSharp綁定測試讀結果檔_計劃]],這份不借它)。`temps` 集合只刪檔(`_lint_wt_reap` 對它逐個 `os.unlink`)、刪不了目錄,所以暫存**目錄**一定要走 `work` 槽(`shutil.rmtree`),不能放進 `temps`。正常結束與丟例外都刪(`with` 區塊收)。**SIGTERM 只有自己開工作樹模式時保證刪**:`_lint_wt_on_term` 只收登記的槽、最後 `os._exit(3)`,不跑任何 `finally`;外層已在工作樹模式時這份的暫存夾沒佔 `work` 槽,遇 SIGTERM 會留下,由下面的殘骸清理一天後收(現況 `lint-new --worktree` 與選擇點的子程序模式都不跑作弊比對,所以還不是現成的失敗場景)。**殘骸清理呼叫既有的 `_isolated_worktree_sweep(repo, _TG_CS_TMP_PREFIX)`,不擴 `_lint_new_clean_stale`、不開前綴元組:** 主線已有這個函式,清系統暫存區裡同前綴、修改時間超過 `_ISOLATED_WT_STALE_SEC`(就是 `_LINT_NEW_STALE_SEC`,一天)的目錄,有保留標記的不動,規則本來就借 `_lint_new_clean_stale`;它不看專案底下有沒有 `.lumos`,所以沒有「`.lumos` 早退收不到」的問題。強殺(SIGKILL、休眠判死)與上面 SIGTERM 留下的殘骸都由它收。**同一入口開的兩個暫存目錄(範圍 1 第 1 步的樣式檔、這裡的掃描暫存夾)收尾政策一致:** 同一個前綴 `_TG_CS_TMP_PREFIX`;正常結束與例外都由 `with` 刪;SIGTERM 與強殺都不保證當下刪,一律由下一次入口的 `_isolated_worktree_sweep` 一天後收。掃描暫存夾在自己開工作樹模式時多一層 `work` 槽登記、SIGTERM 當下就刪,那是 `_choice_scan` 既有的行為、沿用不改,是多一層保險、不是另一套政策。**呼叫點放在 C# 比對入口自己**(開第一個暫存目錄之前呼叫;`lumos test-guard` 走同一個入口,所以也收得到,S40),不靠 `_lint_new_tools` 裡那一處 `_lint_new_clean_stale` 呼叫:`_lint_new_tools` 在沒宣告檢查工具的專案(`no-files`、`no-config`)會在呼叫之前早退、走不到。**跟 [[Projects/CSharp綁定測試讀結果檔_計劃]] 的關係:** 各自呼叫同一個 `_isolated_worktree_sweep`、各帶自己的前綴常數,程式上互不相依;那份的結果夾前綴與 `code-loop check` 綁定測試路徑那一處呼叫屬它的範圍 1(那份現在仍寫擴充 `_lint_new_clean_stale`,要不要跟著改成呼叫同一個函式由那份自己決定,見〈落地順序〉)。並行的兩個子程序各用各的暫存夾、不寫共用檔(S39)。
3. **擋一:期望值字面值被改(`tq/expected-changed`),只看期望值位置的引數。**
   - 既有測試(含用本體簽名配到改名的,範圍 1「配改名」:配上的視為既有、拿舊版比)裡,同一句斷言的斷言頭與引數個數相同,**期望值位置那個引數不同、而且至少一邊是常值**,說明寫「A→B」;其他引數(如訊息)同時改了不影響這一判。
   - **「同一句斷言」怎麼配:** 新舊兩版同一支測試的斷言各自分組,**分組鍵**是斷言頭(去泛型)加「期望值位置與訊息位置以外的引數」的正規化文字(期望值位置與訊息引數位置照下面的逐 API 表寫死,訊息位置例:MSTest `Assert.AreEqual` 的第三個引數、xunit 沒有訊息引數);組內先扣掉兩版一字不差的,剩下的照出現順序一對一配、配過的消耗掉,配上的才比期望值。刪掉一句 `Assert.AreEqual(1, repo.Count())`、另加一句 `Assert.AreEqual(5, svc.Total())`:實際值引數不同、分組鍵不同,配不上,不報(S5)。
   - **哪些呼叫算斷言句:** 範圍 2 `tg-call` 收回、在 Python 端扣掉巢狀之後的每一筆;所以宣告與指派裡的(`var ex = Assert.Throws<ArgumentException>(…)`)、lambda 引數裡的(`Assert.All(xs, x => Assert.Equal(1, x))` 的內層 `Assert.Equal`)都照比,外框類(`Assert.Multiple`、`Assert.MultipleAsync`、`Assert.All`)本身不算一句、不另比。
   - **「常值」的定義**(照原型 `LIT`,工作三十六的準度數字是用它量的;判讀時照語法樹節點種類認,不看文字長相):數字常值(含一元負號接數字 `-1` 與型別尾碼)、字串常值(含逐字字串 `@"…"`、原始字串 `"""…"""`,以及**內插字串 `$"…"`、`$@"…"`**:原型 `LIT` 的 `@?\$?"…"` 收它)、字元常值、`true`/`false`/`null`、`default`(含 `default(T)`);另加**元素全是常值的集合建立**(`new[] {1, 2}`、`new int[] {1}`、集合初始設定 `new List<int> {1}`、集合運算式 `[1, 2]`;元素照同一定義判,巢狀照遞迴)。列舉成員(`Color.Red`)、`nameof(…)`、`typeof(…)` 不算常值。所以 S4 的 `CollectionAssert.AreEqual(new[] {1}, list)` 改成 `new[] {2}` 照報。
   - **斷言頭的比法與具名引數:** 斷言頭先正規化再查下面的清單:去掉泛型 `<…>`(`Assert.Equal<int>` 當 `Assert.Equal`)、去 `global::`、去斷言類別名之前的命名空間前綴(`NUnit.Framework.Assert.That` 當 `Assert.That`、`global::Xunit.Assert.Equal` 當 `Assert.Equal`;斷言類別名指清單裡的 `Assert`、`ClassicAssert`、`CollectionAssert`、`StringAssert`,Shouldly、FluentAssertions 那種接在實際值後面的頭不去前綴)。範圍 2 `tg-call` 的收法、範圍 4 的跳過呼叫頭、範圍 6 的斷言計數都用這同一個正規化。具名引數(`expected:`、`actual:` 這類)去掉名字前綴,依名字定位期望值,不看它寫在第幾個。
   - **期望值位置逐個 API 寫死**(不在清單裡的斷言一律不報;代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十六項)。依檔內 `using` 判框架:有 `using Microsoft.VisualStudio.TestTools.UnitTesting` 算 MSTest,有 `using NUnit.Framework` 算 NUnit;兩個都有或都沒有就是判不出,下面兩家位置不同的 API 兩個位置都當期望值(多報不漏報)。候選帶 `framework` 欄位:判得出是 `known`、判不出是 `guessed`,給到期重看分開數。
     - `Assert.AreEqual`、`Assert.AreNotEqual`、`Assert.AreSame`、`Assert.AreNotSame`(含 NUnit 的 `ClassicAssert.` 前綴)、`Assert.Equal`、`Assert.NotEqual`、`Assert.Same`、`Assert.NotSame`:第一個引數。
     - xunit `Assert.Contains(expected, collection)`:第一個引數;引數裡有 lambda 的 predicate 多載(`Assert.Contains(collection, x => …)`)不比。
     - `CollectionAssert.AreEqual`、`CollectionAssert.AreEquivalent`(MSTest 與 NUnit 都是期望在前):第一個引數。
     - MSTest `CollectionAssert.Contains`、`CollectionAssert.DoesNotContain`:元素在第二個引數(`Contains(collection, element)`)。
     - NUnit `CollectionAssert.Contains`:元素在第二個引數(`Contains(collection, expected)`)。
     - MSTest `StringAssert.Contains`、`StringAssert.StartsWith`、`StringAssert.EndsWith`、`StringAssert.Matches`:期望值在第二個引數(`Contains(value, substring)`)。
     - NUnit `StringAssert.Contains`、`StringAssert.StartsWith`、`StringAssert.EndsWith`、`StringAssert.IsMatch`:期望值在第一個引數(`Contains(expected, actual)`)。
     - xunit `Assert.StartsWith`、`Assert.EndsWith`、`Assert.Matches`:第一個引數(`StartsWith(expectedStartString, actualString)`)。
     - NUnit 約束式 `Assert.That(x, Is.EqualTo(y))`(含 `Assume.That`):**不判期望值**,不在這張清單裡,期望值被改不報;列進 `_TG_LIMITS` 的 C# 抓不到清單(範圍 10)。理由:約束式要從鏈裡取出約束頭、期望值、修飾鏈三樣,收法本身要一份小設計(第三輪設計審量到收任意深度輸出對鏈長平方、只收最外層時 `Is.EqualTo(5).Within(0.01)` 取到 `0.01`),另開計劃排隊。`Assert.That` 照舊算一句斷言(範圍 6 的斷言計數與相等比對數照數)。
SEE: [[Projects/CSharp測試約束式判讀_計劃]]
     - Shouldly 與 FluentAssertions 的 `x.ShouldXxx(y)`、`x.Should().Xxx(y)`:第一個引數。
     - **訊息引數的位置**(配對分組鍵要排除它,同一張表寫死):MSTest 與 NUnit 經典斷言(上面 `Assert.AreEqual` 那一類、`CollectionAssert.*`、`StringAssert.*`)是期望值與實際值兩個引數之後的那一個,**而且只有它是字串常值或內插字串時才當訊息**;是別的(精度 `Assert.AreEqual(1.0, x, 0.01)`、`ignoreCase` 的 `true`、比較器)就當一般引數,改了算改動、進分組鍵(這兩家都有「第三個引數是精度或比較器」的多載);NUnit 約束式不判期望值(上一條),不用排訊息位置;xunit `Assert.*` 沒有訊息引數(`Assert.Equal` 的第三個引數是比較器或精度,照一般引數算);Shouldly `x.ShouldXxx(y, 訊息)` 是第二個;FluentAssertions `x.Should().Xxx(y, because, …)` 是第二個起全部。具名引數(`message:`、`because:`)依名字認。
     - 訊息引數、被測方法的引數與其他位置都不報(上級裁定;斷言函式庫那一段怎麼認見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第二項)。
   - **引數用語法樹切**:引數取 ast-grep 的 `argument_list` 子節點(由 `_choice_scan_parse` 新收的 `metaVariables.multi` 帶回,範圍 2),不靠逐字元掃描(原型的 `split_args` 在跳脫引號、三引號原始字串、三元運算式都切錯,設計審 r1 編排者重現);NUnit 約束式不判期望值(上面),原型取 `Is.EqualTo` 引數的 `NU_EQ` 那條正則不沿用。`metaVariables.multi` 只取引數節點、濾掉逗號等分隔符節點(ast-grep 的多節點變數會把分隔符也帶回來);規則包樣本加一個 HIT 核對取回的引數個數(不含逗號)。比較前的正規化保留字串常值內的空白(同 Kotlin `_tg_side`)。
   - 新增的測試不報這一類。
4. **擋二:無條件跳過(`tq/skip-added`),判法照第三版丙原型;條件式的只提醒(`tq/skip-conditional`)。**
   - 無條件的判法照第三版丙(`cs_tg_v3c.py`,見〈用詞與出處〉),包括它修好的那條「直屬本體的跳過呼叫」正則;不另改成「前面沒有 `return` 才算」(上級裁定,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第三項)。
   - **丙版原型不在卷證**(工作三十六的資料夾會被清);以卷證裡的乙版(`evidence/w35/tools/cs_tg_v3b.py.txt`)加丙版改的那一條為準。三條正則逐字如下;前兩條對 ast-grep 取出的呼叫頭比,第三條對「去掉所有空白後的整段呼叫文字」(含引數,`Skip.If( true )` 去空白後才比得中)比:
     - 跳過呼叫頭(乙丙相同):`^([\w.]+\.)?(Assert\.(Skip|SkipUnless|SkipWhen|Ignore|Inconclusive|Pass)|Assume\.That|Skip\.(If|IfNot))$`
     - 本身不帶條件、看位置的那幾個(丙版修正後;乙版多跳脫一層成 `[\\w.]`、`\\.`,永遠比不中):`^([\w.]+\.)?Assert\.(Skip|Ignore|Inconclusive|Pass)$`
     - 帶條件的那幾個看條件是不是字面值(乙丙相同;對去空白後的整段呼叫文字):`^[\w.]*(Skip\.If(Not)?|Assume\.That|Assert\.Skip(When|Unless))\((true|false)[,)]`
   - 無條件屬性:`[Ignore]`、`[Explicit]`(屬性名先過範圍 1 的名字化簡函式,`[global::NUnit.Framework.Ignore]`、`[IgnoreAttribute]` 都算),以及帶 `Skip=`、`Ignore=`、`IgnoreReason=`、`IgnoreMessage=`、`Explicit=` 引數的屬性;這幾個引數比對方法上的**所有**屬性(含 `[DataRow]`、`[MemberData]`、`[TestCase]`),不只測試屬性(`IgnoreMessage=` 在 MSTest 的 `[DataRow]`、`[DynamicData]` 上;`Explicit=` 在 xunit v3 的 `[Fact]`、`[Theory]` 與 NUnit 的 `[TestCase]` 上,原型 `SKIPARG` 也含它)。
   - **屬性清單被 `#if` 切開:** 方法的屬性清單被 `#if`/`#else` 切開時(tree-sitter 把方法範圍從指令行開始算,屬性分在兩支裡),那個方法屬性上的 `Skip=` 這類跳過引數判成條件式(`tq/skip-conditional`,提醒),不擋。類別標頭(屬性或基底清單)被 `#if` 切開的會剖不出,走範圍 8(已知限制,列進 `_TG_LIMITS`)。
   - **類別層級:** 類別上這次加上 `[Ignore]`、`[Explicit]`,或類別的任一屬性這次多了跳過引數(同方法那組:`Skip=`、`Ignore=`、`IgnoreReason=`、`IgnoreMessage=`、`Explicit=`;例 `[TestFixture(Ignore = "x")]`、`[TestFixture(Explicit = true)]`)→ `tq/skip-added`,一個類別一筆,指紋用類別路徑(NUnit 與 MSTest 的 `[Ignore]` 都可放在類別上,整個類別略過;NUnit `TestFixtureAttribute` 有 `Ignore`、`IgnoreReason`、`Explicit` 屬性;原型 `cskip` 對類別屬性另比 `SKIPARG`)。
   - 無條件呼叫:測試方法本體「直屬」的敘述是 `Assert.Skip`、`Assert.Ignore`、`Assert.Inconclusive`、`Assert.Pass`;或 `Skip.If`、`Skip.IfNot`、`Assume.That`、`Assert.SkipWhen`、`Assert.SkipUnless` 的條件是字面 `true` 或 `false`(丙版不分方向,`Skip.If(false)` 也算;要不要加方向判斷見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第三項)。
   - **`Assert.Pass` 看位置:** `Assert.Pass` 是「到這裡就算通過」,排在斷言之後只是提早收尾、不跳過任何檢查,所以只在它排在該方法所有斷言之前(依位元組位置比;方法沒有斷言也算)時才當無條件跳過;排在任一句斷言之後(例如最後一句)的不報,`tq/skip-added` 與兜底的 `tq/skip-conditional` 都不出。這比丙版原型窄(原型直屬的 `Assert.Pass` 一律算),是設計審 r3 正確性席、邊界席指出的誤擋;工作三十六無條件跳過的 18 筆判讀沒照這個位置條件重歸類,準度數字是原型口徑。
   - **「直屬」的定義:** 跳過呼叫到方法本體之間沒有 `if`、`switch`、迴圈、`try/catch`、條件運算子;`using`、`lock`、裸區塊不算條件(包在裡面的無條件跳過照擋)。**運算式本體**(`public void A() => Assert.Skip("x");`)的那個運算式當成直屬敘述,照同一判法(範圍 6 的斷言計數也數它)。**這比原型寬:** 原型的直屬只認方法本體最外層那幾句,`using`、`lock`、裸區塊裡的跳過照擋是這份新增的行為,工作三十六的準度數字(18 筆 16 真)不涵蓋這一部分(〈用詞與出處〉「直屬比原型寬」)。
   - 既有測試只報這次才出現的;新測試一出生就無條件跳過也報。用本體簽名配到改名的(範圍 1「配改名」)算既有、拿舊版比:只改命名空間或類別名、原本就帶 `[Ignore]` 的測試不報。
   - **跨檔配對:** 同一次改動別的檔刪掉同識別名、而且原本就帶同一個跳過的測試 → 這是搬家,不報(同 `tq/test-removed` 的配對搬家;例 `partial` 拆檔把帶 `[Ignore]` 的測試搬到另一半)。
   - 條件式:`[Platform]`、`[OSCondition]`、`[IgnoreIf]`、`Conditional` 開頭的屬性、`SkipUnless=`、`SkipWhen=` 引數,包在 `if`、`switch`、迴圈、`try`、條件運算子裡的跳過呼叫,以及直屬但條件不是字面值的 `Skip.If(cond)`、`Skip.IfNot(cond)`、`Assume.That(x)`、`Assert.SkipWhen(cond)`、`Assert.SkipUnless(cond)`。既有測試新增的其他跳過呼叫(上面都沒歸到的)一律歸 `tq/skip-conditional` 兜底(原型對既有測試是任何新增的跳過呼叫都報)。**既有測試這次才出現的列提醒;新測試一出生就帶的不報。**
5. **擋三:測試沒被執行(`tq/not-run`);只因目標框架 `#if` 包住的改列提醒(`tq/not-run-tfm`)。**
   - 擋的理由五種:MSTest 的類別沒有 `[TestClass]`;測試方法不是 `public`(只對 MSTest 判);`async void`(只對 MSTest 判);類別不是 `public`(NUnit 不算);這次才被 `#if` 包住、或 `#if` 條件文字這次改了,而(新)條件不是只由目標框架符號組成。
   - **適用範圍:** 五個理由全部只判新寫的或這次**改過**的測試;既有測試只報這次才出現的(同 Kotlin `_TG_SINGLE_VERSION_RULES`、照丙版原型)。**「改過」= 下列任一項兩版不同**:方法本體、方法的屬性、方法的修飾字、所在類別的屬性與修飾字、包住它的 `#if` 條件(照原型 `diff` 的略過條件:本體、屬性、`public`、類別 `public`、類別 `[TestClass]`、`#if`、`async void` 全都相同才略過)。所以既有類別拿掉 `[TestClass]`、既有方法改成 `internal`、既有測試被 `#if` 包住,本體沒動也算改過、照判。全部都沒變、問題早就在的舊測試不報。用本體簽名配到改名的(範圍 1「配改名」)算既有、拿舊版比上面幾項。
   - **`[TestClass]` 怎麼認:** 類別屬性名過範圍 1 的名字化簡函式後是 `TestClass`,或是範圍 1 第 1 步從被比那一版收到的 `TestClass` 衍生屬性名(例 `[TestClassWithIgnoreIfSupport]`)。
   - **`public` 的定義照原型:** 有 `public` 而且不是 `static` 才算 public。「測試方法不是 public」與「`async void`」照原型只對 MSTest 判;xunit、NUnit 不判這兩條(原型量測的 25 筆全是 MSTest,另兩家沒量),要不要擴見本節末的 REVISIT。**「MSTest 的測試方法」怎麼認:** 方法上的測試屬性過名字化簡函式後是 `TestMethod` 或 `DataTestMethod`,或是範圍 1 第 1 步收到、繼承鏈最後落在這兩個之一的自訂屬性(第 1 步收名時記下它化簡後的基底名)。
   - **MSTest `[assembly: DiscoverInternals]`:** 掛了它的專案,`internal` 測試類別也會被找到、照跑;這份不讀組件層屬性,照樣報「類別不是 `public`」,是已知誤擋,放行即可(列進 `_TG_LIMITS`,範圍 10)。
   - **`partial` 類別免判兩個理由:** 「類別沒有 `[TestClass]`」與「類別不是 `public`」兩個理由對 `partial` 類別都不套(另一半可能帶 `[TestClass]` 與 `public`;照原型)。
   - **`#if` 的幾個邊角:** 新測試一出生就包在 `#if` 裡、條件不只目標框架或平台符號 → 跟「這次才被包住」一樣擋(代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第二十五項);巢狀 `#if` 的條件是外層與內層的且;`#if false` 算無條件不執行(擋,不歸 `tq/not-run-tfm`),`#if true` 等於沒包。
   - **抽象類別不套「類別沒有 `[TestClass]`」「類別不是 `public`」兩個理由**(代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十五項):MSTest 的抽象基底類別自己不跑,它的測試方法繼承到有 `[TestClass]` 的衍生類別照跑(微軟 MSTEST0030 文件)。
   - `#elif`、`#else` 分支裡的測試,條件取「前面各支條件的否定,加上本支條件」,照同一判法判是不是只由目標框架符號組成。**不是把祖先鏈的條件 AND 起來:** tree-sitter 的語法樹裡 `preproc_elif` 巢狀在 `preproc_if` 之內、`preproc_else` 又巢狀在 `preproc_elif` 之內,照祖先鏈直接且起來,`#if !WINDOWS … #elif DEBUG` 的 `#elif` 會被算成「`!WINDOWS` 且 `DEBUG`」(應該是「`WINDOWS` 且 `DEBUG`」);要依同一組 `#if` 的各支依序推。巢狀的 `#if`(另一組)才是外層與內層取且。
   - **這次才被 `#if` 包住(或條件文字這次改了)、條件只由目標框架符號組成的不擋**,列進 `notes`(規則 `tq/not-run-tfm`;上級裁定與代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第一項)。目標框架符號照官方〈Preprocessor symbols〉:`NETFRAMEWORK`、`NETSTANDARD`、`NETCOREAPP`、`NET`,加上它們的版本號形式(例 `NET6_0`、`NETSTANDARD2_0`、`NET48`)與 `_OR_GREATER` 形式,可用 `!`、`&&`、`||`、括號組合。**作業系統平台符號也算目標框架符號**(代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第一項):`ANDROID`、`IOS`、`MACCATALYST`、`MACOS`、`TVOS`、`WINDOWS`、`BROWSER` 等,含版本號形(例 `IOS15_1_OR_GREATER`)與 `_OR_GREATER` 形;它們只在目標是作業系統專屬框架(如 `net8.0-windows`)時才定義,本質是目標框架帶出的符號。條件含其他符號(例 `DEBUG`)的照擋。
   - **同一支測試命中多個理由只出一筆**,理由放進 `reasons` 清單;擋的理由與 `#if` 目標框架同時命中時只出擋的那一筆。`tq/not-run-tfm` 的提醒帶 `symbols` 欄位(`tfm` 或 `platform`,條件裡有作業系統平台符號就是 `platform`),給到期重看分開數。

REVISIT:[when-file:configs/ast-grep/csharp-test-guard/sgconfig.yml][by:2027-06-30] 比對那一半落地後,量 xunit、NUnit 專案裡「測試方法不是 public」「`async void`」實際出現幾次、是不是真的沒跑,決定這兩條要不要擴到 MSTest 以外 [closed:2026-12-21 第一版作廢改走第二版]
6. **提醒清單與其中五類提醒**(第六類整檔刪除見範圍 7,第七類 `tq/not-run-tfm` 見範圍 5)。
   - `--json` 多一個 `notes` 清單,文字輸出多一段「提醒(不擋)」。`notes` 每筆的記錄形狀跟 `candidates` 一致(照 `_tg_cand` 產生:`rule`、`file`、`line`、`side`、`key`(指紋)、`ident`、`message`、`verify`),另帶級別欄 `level: "note"`(候選那邊是 `"block"`)與各規則自己的欄位(`filter`、`symbols` 這類)。`notes` 不影響結束碼、不進候選、不用放行;新增告警閘照印但不擋。**印出上限**照 `_LINT_NEW_TQ_SHOW`(50 條),超過印「另有 N 條提醒」;`--json` 照列全部。
   - **C# 的沒檢查到只有一個出口(推送路徑):** 新增告警閘的 C# `notes`、C# 的 `unseen`(沒檢查到的檔與原因代碼,含 `cs-no-tool` 的安裝指引)與起點是空樹那一行(`no_baseline`,範圍 1)只由 `_cl_say_lint_guard_notes` 印(它現在只印 warn 的新增告警、比對沒跑完與起點是空樹時的候選,這份加印這三樣);誠實層那格(`_unseen_guard_lines`、`_codeloop_unseen_step`)對 `.cs` 一律不印(範圍 9)。單跑 `lumos test-guard` 時由它自己的比對結果印(範圍 9)。這三樣每行開頭帶「提醒:」,讓推送前掛鉤放行路徑的轉印規則 `_cl_ok_forward_re` 放行;不帶的話推送時整行被吞,跟誠實層當年「沒檢查到那行被吞」同一類事故(S35)。**擋下路徑也印:** `_cl_say_lint_block` 在印完擋下原因後呼叫同一段(抽成一個共用的小函式,兩處都叫它),擋下時提醒與沒檢查到的檔不會消失。**不依賴 `_codeloop_unseen_step`:** 那一格在推主線、或專案沒宣告測試平台時早退、整格不印(既有行為),C# 的沒檢查到若只靠它就會在這兩種情況靜默;由新增告警閘自己印,所以 `cs-no-tool` 的安裝指引與 `cs-parse-error` 那句一定印得出來(S26)。閘設成 off 時這段對 C# 什麼都不印(範圍 9 off 模式)。**`lumos lint-new --diff` 是刻意的例外:** 它跑同一個判定,C# 候選照擋下一樣印,但 `notes` 與 `unseen` 不印(跟 Kotlin 在那條指令上一致;那是看新增告警的手動入口,不是推送路徑)。
   - 每條 C# 規則的級別寫在一張分級表,常數名 `_TG_CS_RULE_LEVELS`(名字照實作定也行,但要點名,S18 與〈回退〉都用這個名字),鍵是(語言, 規則)→ 擋或提醒;這張表只收 C#,Kotlin/Java 照舊一律擋。剖不出那一條(`tq/unparsable`,範圍 8)也在表裡、級別是擋,範圍 8「改到」的條件決定它出不出候選,出了以後擋不擋看這一列。**升降級一類要改的(照實):** 改這張表的一列;改那條規則的條款與它綁的測試(連預期值表);改標準文件 C# 小節與 `_TG_LIMITS`;改 `test_lumos.py` 前先 `lumos anchor approve`(要使用者回「簽」)。表共十一列:四擋(`tq/expected-changed`、`tq/skip-added`、`tq/not-run`、`tq/unparsable`)、七提醒。
   - **C# 的說明併進 `_TG_WHY` 這一張表,不另開第二張**(r3 設計審推翻 r2 代決 8):`_TG_WHY` 的鍵照舊是規則字串、值照舊是(說明, 修法)兩元組。四條 C# 專用規則(`tq/skip-conditional`、`tq/not-run-tfm`、`tq/data-row-changed`、`tq/file-removed`)直接加成 `_TG_WHY` 的新列(主線 `_tg_cand` 第一行直接 `_TG_WHY[rule]`,不加會 KeyError)。跟 Kotlin 共用代號的規則(`tq/expected-changed`、`tq/skip-added`、`tq/assert-weakened`、`tq/no-assertion`、`tq/test-removed`、`tq/not-run`、`tq/unparsable`)的 C# 版說明(不沿用 `_TG_WHY` 的 JUnit 用語)由**一個依語言取說明的查法函式**給(名字照實作定,例如 `_tg_why(rule, lang)`;C# 版文字寫在這個函式裡,不放模組層的第二張表,沒有別的讀者;不是 C# 或該規則沒有 C# 版時回 `_TG_WHY[rule]`);`_tg_cand` 加一個選填的語言參數(預設 None,Kotlin/Java 呼叫端不用改)、改成經它取說明。`_TG_WHY` 的另一個讀者——規則包型錄檢查 `configs/ast-grep/kotlin-android/check.py` 的 `tq_wiring_problems`(驗型錄通電批次寫的 `tq/` 規則 id 在不在說明表裡)——照舊只看 `_TG_WHY` 一張表,所有規則 id(含四條 C# 專用的)都是它的鍵,所以不用改,綁它的 `t_tq_catalog_rows_wired` 也不用改。`tq/test-removed` 在 C# 是「淨減少才報」,跟 Kotlin「任何一支不見就報」意思不同,說明文字要寫明;共用代號跨語言意思不同是刻意的(見〈用詞與出處〉)。
   - **「斷言」的定義照原型:** 呼叫頭在原型 `AHEAD` 的斷言呼叫頭清單裡(由範圍 2 的 `tg-call` 收回,收法與規則表一致:只收呼叫頭是斷言頭的呼叫、不看父節點種類,被另一筆斷言包住的在 Python 端扣掉;斷言頭比法照範圍 3,去泛型、容命名空間前綴),加上同檔輔助方法的遞移(測試呼叫的同檔方法本體含斷言,那句呼叫也算斷言;呼叫名照原型 `calls_any` 從本體原文取,範圍 2);外框類(`Assert.Multiple`、`Assert.MultipleAsync`、`Assert.All`)本身不算一句、也不吞內層(原型只對 `Assert.Multiple` 開這個例外,`Assert.All` 是這份新增);宣告裡的 `var ex = Assert.Throws<…>(…)` 算一句;**跳過呼叫不算斷言**(範圍 4 跳過呼叫頭那條正則比中的:`Assert.Ignore`、`Assert.Inconclusive`、`Assert.Skip`、`Assert.Pass` 這些,`AHEAD` 會比中它們,照原型排除);**NUnit 的 `ExpectedResult`**(資料列或測試屬性帶 `ExpectedResult =`)算一條斷言(照原型)。運算式本體(`=> Assert.Equal(1, x)`)的那個運算式照直屬敘述數。「沒有斷言」「斷言句數」都照這個定義數。
   - 斷言被弱化(`tq/assert-weakened`):既有測試照原型的四種量法任一成立——斷言句數變少、資料列數變少、相等比對數變少、斷言前多了 `return`。「相等比對」照原型的 `STRONG` 名單(`Equal`、`AreEqual`、`Same`、`Equivalent`、`ShouldBe`、`Is.EqualTo` 這類),所以 `Assert.Equal(e, a)` 改成 `Assert.True(true)` 會因相等比對 1→0 列提醒(只提醒、不擋);句數與相等比對數都沒少的換成永真斷言(例 `Assert.True(x > 0)` 改成 `Assert.True(true)`)抓不到,列進 `_TG_LIMITS` 的 C# 抓不到清單與〈不做〉。
   - 沒有斷言(`tq/no-assertion`):新增的測試本體切不出任何斷言;既有測試只報本體這次有變、而且改完才變成切不出斷言的(本體沒動過的舊測試不報,照丙版原型「既有測試只報這次才出現的單版問題」)。
   - **「資料列」屬性名單**(`tq/assert-weakened` 的「資料列數」與 `tq/data-row-changed` 都照這份數;名字先過範圍 1 的名字化簡函式(去 `global::`、命名空間前綴、`Attribute` 尾)後整個相等才算):照原型 `DATA` 那十個(卷證 `evidence/w35/tools/cs_tg_v3b.py.txt`;「資料列 N→M 3 筆 3 真」是用這份名單量的):`InlineData`、`MemberData`、`ClassData`、`TestCase`、`TestCaseSource`、`DataRow`、`DynamicData`、`Values`、`ValueSource`、`Range`。NUnit 的 `Values`、`ValueSource`、`Range` 掛在參數上,照原型一樣數(數的是屬性個數):範圍 2 的位元組歸屬把參數上的屬性排除在方法的屬性之外(不拿來判測試屬性與跳過),資料列計數另把落在該方法參數清單範圍內的這三個加進來;`TestCaseSource`、`MemberData`、`ClassData`、`DynamicData`、`ValueSource` 指向外部資料來源,數的是屬性個數、不展開來源裡的列數(已知限制)。
   - 資料列內容被改(`tq/data-row-changed`):資料列數相同、內容不同。
   - 條件式跳過(`tq/skip-conditional`):見範圍 4。
   - 檔內支數淨減少(`tq/test-removed`):扣掉配到改名與搬家的之後,檔內測試支數比舊版少;一支檔一筆、列出不見的方法名。**支數沒有變少的不報。**
   - 同一支測試同一條規則多個理由一樣併成一筆。
7. **整檔刪除(`tq/file-removed`,提醒)。** 接在 `_tg_test_rules`;那一層只拿到測試檔,所以另把 `_tg_changes` 的刪除清單(含正式碼 `.cs`)傳進去給乙用。改名偵測沿用 `_tg_changes` 既有的 `-M`。
   - 認得出改名的不算刪除;**例外:** 舊路徑是 C# 測試檔、新路徑副檔名不是 `.cs`(例 `FooTests.cs` → `FooTests.cs.disabled`)→ 當成整檔刪除,照本節甲乙判(範圍 1;S43)。
   - **甲命中照舊不列;乙命中照列、只加註原因,不藏**(上級裁定,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第五項)。
   - **甲(內容搬走了):** 被刪檔的測試方法名,有至少一半出現在同一次改動「新增的檔」或「既有檔這次新增的方法」裡 → 不在 `notes` 列(內容搬走了,不算刪測試),但放進 `--json` 一個只供量測、不印的清單 `notes_hidden_a`(每筆帶檔名與對到的新位置),到期重看從這個清單抽(S20)。
   - **乙(對應的正式碼一起刪了):** 照工作三十五量過的乙原型逐條寫(`evidence/w35/tools/lib.py.txt` 的 `tested_stem` 與 `pop.py.txt` 的分類):同一次改動有正式碼 `.cs` 真的被刪(改名偵測之後仍是刪除;排除測試檔——直接取範圍 1 第 2 步已算出的「是否測試檔」結果,不另判路徑或內容(原型是路徑像測試或內容有測試,這份改用同一套判法、不分兩套);同次沒有同檔名的新增),而且符合下列任一 → 照列,加註「對應正式碼〈檔〉同次刪除」,`--json` 帶 `filter: "B"`:
     - 被刪正式碼的檔名主幹(取第一個點之前、小寫)等於測試檔名還原出的主幹。還原規則:取檔名第一個點之前,去掉尾巴 `Tests`、`Test`、`Fixture`、`Fixtures`、`Spec`、`Specs`、`Facts`、`Fact`、`TestFixture`(可帶前置底線,例 `_Tests`;尾巴前可再帶 `Unit`、`Integration`、`Functional`),尾巴沒去掉時改去掉開頭的 `Tests_`、`Test_`、`Tests`、`Test`;大小寫不分;
     - 測試檔內容的某個識別字整個等於被刪正式碼的檔名主幹(小寫比,主幹至少 5 個字母)。
   - 已知限制:甲只比方法名,`Equality`、`Constructor` 這類通用名在別處新增時會被當成搬走而不列;甲在工作三十五量的單位是單一提交,這裡套在整個推送範圍(多個提交合起來比),搬走的判定會比量的時候寬。
   - 甲乙都沒中 → 一支檔一筆,列出檔內測試支數與前幾個方法名(不帶 `filter`)。
   - 被刪檔剖不出時照樣報一筆 `tq/file-removed`,註明「內容剖不出,沒套甲乙」;不另出 `tq/unparsable`(範圍 8)。
8. **剖不出一定報;剖不出而且這次改到才擋。**
   - 單支檔新舊任一版剖不出、太大、讀不出、檔名不合用、沒掃完或沒裝工具 → 列進 `unseen`,帶原因代碼與「這支沒檢查到」;其他檔照常比。**兩版都有掃描結果才分析**:任一版在 `_choice_scan` 的 `bad` 裡,整支記 `unseen`(原因照那一版的種類)、不進候選,不拿單邊結果判(範圍 2)。這類 unseen 由 C# 比對自己產生、只由範圍 6 的單一出口印,不經 `_unseen_files`(範圍 1、9),同一支檔只出現一次。每筆的 `kind` 用比對的內容判法:判成測試檔的是 `test`;內容根本沒讀到、判不了的(檔名不合用、被讀取額度排掉、C# 段截止前還沒判、上限截斷)是 `unknown`,照列不靜默。判得出沒有測試屬性的 `.cs`(正式碼、輔助檔)不列。
   - 原因代碼是 `unseen` 每筆的原因欄位、不是候選規則名,所以不用 `tq/` 前綴,寫法照同計劃其他事件值與 Kotlin 對應 id 用 kebab;同一件事 Kotlin 那邊出 `tq/too-large`、`tq/unreadable` 候選,C# 只報不擋是已裁的偏離([[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第四之二項)。
   - **原因代碼五個**(`unseen` 每筆欄位 `{path, kind, reason, detail}`,`reason` 是代碼、`detail` 是子類;代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第二十三項):
     - `cs-unreadable`(子類 `object`:那一版內容取不出,或檔名不是 UTF-8、含換行;`encoding`:內容不是嚴格 UTF-8,或有 BOM 以外的 UTF-16/32 特徵;含 NUL 但解得開的合法 UTF-8 不歸這裡,照 S38 走 `tq/unparsable`)。
     - `cs-parse-error`:語法樹有錯誤節點(`syntax-error` 規則,只有 `kind: ERROR`,命中);回傳碼不歸這裡。
     - `cs-scan-timeout`(子類 `deadline`:C# 段截止到了還沒做完、或單檔 `_TG_CS_FILE_TIMEOUT` 上限到了;`output`:ast-grep 輸出超過 `_LINT_SARIF_MAX_BYTES`;`rss`:常駐記憶體超過 `_CHOICE_SG_RSS_MAX`;`signal`:回傳碼小於 0,例如輸出超過檔案大小限制時被 SIGXFSZ 收掉的 -25;`limit`:範圍 1 第 1 步的自訂名字數或 `git grep` 樣式長度超過上限,還沒判的那批)。種類由範圍 2 的 `_ChoiceUnverifiable.kind` 經 `_choice_scan` 的種類參數帶回,不解析文字。
     - `cs-too-large`(子類 `file`:超過 `_TG_MAX_BYTES` 5 MB 或 `_TG_MAX_LINES` 10 萬行的單檔上限,或被 `_TG_MAX_TOTAL` 總量上限排掉;`line`:有行超過 `_TG_MAX_LINE_CHARS` 被抹掉,抹掉後其餘照比;抹掉之後剖不出的(例如抹掉的是逐字字串的一段),只記這一筆 `cs-too-large`(`line`),不另出 `cs-parse-error` 與 `tq/unparsable`(剖不出是抹掉造成的,不是原檔的問題;S47))。
     - `cs-no-tool`(子類 `missing`:改動範圍裡有 C# 測試檔、但沒裝 ast-grep;`rc`:ast-grep 回傳碼 ≥2,工具、版本或規則包壞):照選擇點那批「沒裝只提醒」的鄰居做法,不論有沒有宣告 C# 測試平台,只報不擋,訊息教怎麼裝(`rc` 子類另印回傳碼與 ast-grep 版本)。
   - **實際可掃大小:** ast-grep 輸出約為原始碼的數十倍(設計審 r2 資源席用假規則量到約 28 倍),所以有效上限由輸出上限 `_LINT_SARIF_MAX_BYTES` 決定、低於 `_TG_MAX_BYTES`;超過的照上面歸 `cs-scan-timeout`(子類 `output` 或 `signal`)。
   - **檔名:** `.cs` 檔名不是 UTF-8 → 照四之二只報不擋,列 `unseen` 帶 `cs-unreadable`,不出 `tq/unreadable` 候選。檔名含換行的 `.cs` 在送 `_tg_read` 之前先剔出來、直接列 `unseen` 帶 `cs-unreadable`,不讓整批讀檔失敗拖垮 Kotlin、Java 那邊(S37)。
   - **嚴格解碼:** C# 那一路另用既有的 `_nodehome_cat_blobs_capped`(底下是 `git cat-file --batch`)分小批取位元組(範圍 1 第 2 步),判成測試檔的才用 `_choice_decode` 嚴格解(範圍 2),不從 `_tg_read` 換字元的結果反推(真的含 U+FFFD 的合法檔會被誤判);選擇點那批已有這套讀法,不另寫一套。
   - **「改到」的單一規則**(S32、S38 與這裡用同一段文字;代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第二十一項):有內容變動(兩版物件編號不同),而且下列任一 → 算改到:(a) 任一增刪行落在剖不出的那一版(新增行看新版、刪除行看舊版);(b) 任一增刪行落在剖得出那一版某支測試方法的本體範圍內(新增行對新版、刪除行對舊版);(c) git 給不出逐行差異(二進位、`.gitattributes` 設 `-diff`、只回「Binary files … differ」;延續四之一甲,代裁見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十四項)。內容相同(R100 純改名、只改權限)不算。只有一版的檔:新增檔剖不出 → 改到、擋;刪除檔剖不出 → 只走 `tq/file-removed` 提醒並註明沒套甲乙,不另出 `tq/unparsable`。兩版都剖不出、有內容變動時由 (a) 成立,當成改到、擋(四之一甲)。
   - **增刪行怎麼取:** 用筆記閘共用的 `_ns_diff` 取(它經 `_ns_git` 釘住 `core.quotePath=false`,另釘 `a/` `b/` 前綴、`_DIFF_PIN_HUNK_ARGS` 的 hunk 參數、`--no-ext-diff`、`--no-textconv`、`-M`;本機的 `diff.interHunkContext`、`diff.algorithm`、`diff.noprefix` 改不了形狀),再用 `_notelines_parse_hunks` 解析(它帶舊版行號,(a)(b) 要用;不用只收 `*.kt` 的 `_kt_sit_hunks`)。pathspec **只放範圍 1 第 2 步判成測試檔的路徑**,一律寫成字面 pathspec(`:(literal)<路徑>`),不用 `*.cs` 這類萬用 pathspec;改名的兩個路徑都放(含一邊不是 `.cs` 的,範圍 1 的兩個方向),不然 git 先篩路徑再認改名,會把它當成新增或刪除。**有增刪行卻解析不出路徑時**(檔名含換行、引號、定位字元,git 照樣替它加引號),照 `_kt_sit_hunks` 的做法丟例外,整個 C# 段的測試檔記 `unseen`(原因代碼 `cs-unreadable`、子類 `object`:檔名不合用),不記比對出錯(S45)。
   - **`cs-parse-error` 而且照上面判成改到 → 另進候選並擋**(規則 `tq/unparsable`,沿用 Kotlin 的代號、說明文字給 C# 版,照既有 `lumos lint-waive` 放行;誤擋用它放行並留痕);沒改到的只報不擋(上級裁定,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第四項)。候選帶 `why` 欄位:`no-line-diff`(c)、`unparsable-side`(a)、`method-body`(b),給到期重看分開數。
   - `tq/unparsable` 的指紋沿用 Kotlin 的 `{path}:{new_sha}`(檔路徑加新版物件);代價是下次再改這支檔、物件變了,就要再放行一次。它的放行率照 RETIRE-IF 的算法(按指紋),同一支檔改幾次就是幾個指紋。
   - **`cs-too-large`、`cs-unreadable`、`cs-scan-timeout`、`cs-no-tool`(含子類 `rc`)只報不擋**(前兩個上級裁定,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第四之二項;`cs-scan-timeout` 代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十四項;`cs-no-tool` 代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第二十三項):讀不出內容或沒掃完就判不出改到哪,接不上剖不出那條「改到才擋」的折衷條件;硬擋只會逼人放行。沒掃完不跟語法錯誤混在一起(同 SARIF 把「工具沒跑完」跟結果分開報,`toolExecutionNotifications` 每筆帶機器可讀代號)。另兩種做法不做的理由見〈不做〉。
   - **回傳碼非 0/1 的歸屬:** 回傳碼 ≥2 的那支(整批失敗退回逐檔後仍 ≥2 的每一支)一律歸 `cs-no-tool`(子類 `rc`),只報不擋,不分 1 支或多支、不分部分或全部,也不記成沒跑完;回傳碼小於 0 歸 `cs-scan-timeout`(`signal`)。其他檔照比。理由:語法錯誤的檔 ast-grep 照樣回 0,回傳碼 ≥2 只會是工具、版本或規則包的問題(範圍 2),不是這支檔的內容判不出;歸成剖不出會在工具壞掉時成批擋、而且「1 支擋成剖不出、2 支以上擋成沒跑完」語意不一。
   - 後處理(增刪行比對、提醒判讀、整檔刪除規則、紅燈版)超過總截止 → 照既有 `_lint_new_guard` 記成沒跑完(範圍 2)。
9. **接閘、放行、誠實層改口。**
   - C# 候選走既有的新增告警閘與 `lumos lint-waive`。**指紋公式不變**(`_tg_cand`:規則、檔、`ident`、第幾個,不帶行號),C# 各規則的 `ident` 如下(照 Kotlin 帶改動內容的做法:同一支測試出現不同的改動,指紋就不同,放行不會預先放掉後來的改動;業界 SARIF `partialFingerprints` 也是規則加位置內容判同一條):

     | 規則 | `ident` |
     |---|---|
     | `tq/expected-changed` | 識別名 + 改後那句斷言的正規化文字 |
     | `tq/not-run` | 識別名 + 理由代碼(多個理由排序後串起來) |
     | `tq/skip-added` | 識別名(類別層級用類別路徑)+ 跳過形式(化簡後的屬性名、引數名或呼叫頭) |
     | `tq/unparsable` | `{path}:{new_sha}`(既有,同 Kotlin) |
     | `tq/not-run-tfm` | 識別名 + 新的 `#if` 條件文字(去空白) |
     | `tq/skip-conditional` | 識別名 + 跳過形式 |
     | `tq/assert-weakened` | 識別名 + 命中的量法(句數、資料列數、相等比對數、`return`) |
     | `tq/no-assertion` | 識別名 |
     | `tq/data-row-changed` | 識別名 + 改後資料列的正規化文字 |
     | `tq/test-removed` | 不見的識別名排序後串起來 |
     | `tq/file-removed` | 被刪檔的舊路徑 |

     提醒類不用放行,`ident` 只給事件去重用,原則同上:同一件事同一個指紋、內容變了指紋就變。C# 候選擋下訊息印的放行指令一律帶 `--rule`、`--file`(照既有 `_lint_waive_cmd` 組,C# 不另寫);放行檔因此每筆都有規則與檔名兩欄,回退時照這兩欄篩(〈回退〉〈放行檔清理〉)。
   - **彙總事件(量測用;說明寫進 [[Systems/test-guard]],它的負責範圍含關閘留帳):** 新增告警閘每跑一次而比對有 C# 結果(有 C# 候選、提醒或 `unseen` 任一筆,或 C# 起點是空樹),`_codeloop_lint_new_step` 就記**一筆** C# 彙總事件(它現有那筆經 `_gate_event_or_warn` 記的 `(kind, note)`,note 截 120 字、帶不出規則與指紋,照舊留著不動,新事件是另外加的)。**每跑一次至多一筆**,跟候選多寡無關;pre-push、`--keep-going`、`code-loop pass` 各跑一次時同一候選會多記,量測一律按 `fp` 去重(S44)。閘名照 `_LINT_NEW_GATE_NAME`;事件分兩種,記在不同的帳:
     - **這次有 C# 候選被擋下**(模式是 block、而且照 `_lint_new_guard_new` 扣掉放行後 C# 候選非空):kind `blocked`,記**版控治理帳**(`hard=True`;`(lint-new, blocked)` 不加進 `_GOV_LOCAL_PAIRS`)。理由:擋人的決定跟既有擋下事件同帳(`_GOV_LOCAL_PAIRS` 上方的分流政策:擋人、略過、繞道、放行的紀錄照舊進版控帳)。RETIRE-IF 的分母只讀這一種。
     - **只有提醒或沒檢查到**(模式 warn、C# 候選全被放行、只有 `notes` 或 `unseen`、或起點是空樹只列不擋):kind `noted`,記**本機帳**(把 `(lint-new, noted)` 加進 `_GOV_LOCAL_PAIRS`,`hard=False`)。理由:這是檢查自動跑出來的例行觀察,照治理帳分流政策,例行推送後版控檔一個位元組都不動。**限制:** 本機帳只看得到跑推送那台機器的帳(CI 的本機帳隨工作區丟掉),到期重看提醒類時讀得到的只有量的人能拿到的那幾台機器的本機帳(〈只提醒的類別到期重看〉)。
     - **off 模式不記任何 C# 事件**(下一條)。沒有 `docs/` 的專案(沒跑過 `lumos init`)`_gate_event` 本來就不寫帳,這種專案不進量測。
     - **kind 的名字:** 照 `lint-new` 這道閘既有種類的形狀——不帶前綴、描述「這次發生什麼」的過去式單詞(`warned`、`skipped`、`waived`;帶連字號的 `no-baseline`、`relax-deferred` 也是描述狀況、不帶前綴)。語言不寫進 kind,由 `extra.scope` 標(r2 已定)。`blocked` 跟其他閘(選擇點、`code-loop`、`anchor`)「這次動作被擋」同字、照它們一律 `hard=True`;治理報告「閘的動作」那段本來就按 `kind == "blocked"` 跨閘數擋下,C# 擋下因此會出現在那裡(新的讀者,意思一致;Kotlin 的擋下這份不加事件)。`noted` 取「只留紀錄、沒擋」;不加進 `_LINT_NEW_COUNTED_KINDS`(那張數的是「這道閘有東西沒判」,`noted` 是判過了只是不擋)。
     - **跟既有 `warned` 的分工:** 既有那筆照舊由 `_lint_new_verdict` 在 warn 而有作弊候選時記 `warned`(版控帳,note 只有筆數、不分語言、不帶指紋),起點是空樹時照舊記 `no-baseline`;C# 的事件是另外加的那一筆,只帶 C# 的分項與指紋。所以同一次推送:block 而有 C# 候選擋下 → 只有 C# 的 `blocked` 一筆(既有那邊沒有擋下事件);warn 而有 C# 候選 → 版控帳 `warned` 一筆(全語言筆數)加本機帳 C# 的 `noted` 一筆(C# 指紋);起點是空樹 → 版控帳 `no-baseline` 一筆加本機帳 C# 的 `noted` 一筆。量 C# 只讀 C# 的事件,不拿 `warned`、`no-baseline` 的筆數來算。
     - **放行檔讀不了、比對出錯時(照主線 `_lint_new_guard_new` 現況判):** 放行檔讀不了而有候選時,`_lint_new_guard_new` 回空清單、另記 `waiver_err`,推送照擋,但「扣掉放行後」的清單算不出;這時記 C# 的 `noted`(本機帳)一筆,`extra` 帶 `waiver_err: true`、候選清單照放行前列,**不記 `blocked`**,所以不進 RETIRE-IF 的分母(分母只收算得出放行後清單的擋下)。比對本身出錯(`g["error"]`)時照既有記成沒跑完(`undone` 的 kind=guard),C# 結果不完整,**不記任何 C# 彙總事件**;這種推送的痕跡在既有的沒跑完那條路。所以「每次擋下都有一筆 C# `blocked`」不成立,只有「扣掉放行後真的有 C# 候選擋下」的那幾次有。

     `extra` 的欄位(兩種同形):`scope: "csharp"`、`mode`(`block` 或 `warn`)、`range_start`、`range_end`(取 `_lint_new_guard` 實際比的分岔點 `start` 與終點,不事後重算);三份清單——**候選清單取放行後**(真的擋下的;RETIRE-IF 的分母就是它)與提醒清單,每筆 `rule`、`fp`(`_tg_cand` 的 `key`)、`path`;另加整檔刪除甲命中而沒列的清單(`notes_hidden_a`,每筆路徑,給整檔刪除那行到期重看抽);**各子類筆數**:各規則的候選筆數(取放行後,跟候選清單同一口徑,截掉的筆數才算得對)與提醒筆數、`unseen` 各原因代碼與子類的筆數、`tq/unparsable` 各 `why` 的筆數、`tq/expected-changed` 各 `framework` 的筆數、`tq/not-run-tfm` 各 `symbols` 的筆數、`stats` 的計數——到期重看要數的分項都在事件裡。寫帳時 `ref=` 帶這次推送的參照(`_gate_event` 已支援),`head_sha` 先算好傳入(不讓每筆各開一次 `git rev-parse`)。到期重看要抽樣時用事件裡的路徑,不靠重跑(範圍兩端的提交到時可能已不可達)。**長度:** 寫帳前走 `_gate_event_fit`(量 `_gate_event_build` 組出的整行,超過 4096 位元組就從清單尾端丟,用二分找最多留幾筆;`list_key` 給三個鍵,先丟 `notes_hidden_a`、再丟提醒清單、最後丟候選清單),丟過的那份記 `<鍵>_truncated` 旗標;程式只記旗標、不記丟了幾筆,丟掉的筆數由各規則筆數(純數字、不被截)減清單長度算出。截斷的事件怎麼計入 RETIRE-IF 的分母見 RETIRE-IF(同一範圍取最大值、不累加,不計入最小樣本)。
   - **資料通道:** `_tg_analyze` 保留原本(候選, 出錯)兩元組回傳(免得改既有約 79 處以 `_tqg_cands` 這類輔助呼叫它的測試);另加 `_tg_analyze_full` 回四樣:候選、出錯、提醒清單(`notes`)、C# 沒檢查到的檔(每筆 `{path, kind, reason, detail}`),外加統計 `stats`(代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第二十四項;r1 寫的「比過的 `.cs` 清單」在誠實層改成一律傳聯集之後沒有讀者,r2 設計審刪掉);`_tg_analyze` 留成 `_tg_analyze_full` 的薄包裝(只取前兩樣)。兩個呼叫端改用新的:`cmd_test_guard` 與 `_lint_new_guard`(`_lint_new_guard` 改呼叫 `_tg_analyze_full`)。內部字典鍵名跟 JSON 同名:`_lint_new_guard` 的結果字典(現在是 `cands`、`start`、`no_baseline`、`error`)加 `notes`、`unseen`(不叫 `cs_unseen`)、`stats` 三個鍵;C# 起點是空樹時沿用既有的 `no_baseline`(範圍 1)。**off 模式:`_lint_new_off` 不改。** 它照舊在背後呼叫 `_lint_new_guard`(C# 段照跑)、照舊只在有候選(含 C# 候選)或比對出錯時記既有那筆 `skipped`/`skipped-env`,不把結果放進 `out["guard"]`;所以 off 模式下 C# 的 `notes`、`unseen` 不印、不記 C# 彙總事件(上一條;`_codeloop_lint_new_step` 只對帶 `out["guard"]` 的結果記)。這照 [[Systems/test-guard]] 的 WHY「off 只在有候選或比對出錯時寫帳」(〈舊否決比對〉)。
   - **`--json` 形狀(`lumos test-guard --json`):** 沿用既有 `unseen` 物件,C# 每筆併進 `unseen.files`,欄位 `{path, kind, reason, detail}`;`_unseen_files` 回 None(專案沒宣告測試平台)時,有 C# 沒檢查到的照樣給 `{"files": [C# 那幾筆], "error": null}`,不是 null;頂層加 `notes`(每筆形狀同 `candidates`,另帶 `level` 與各規則自己的欄位如 `filter`、`symbols`;範圍 6)、`stats` 與 `no_baseline`(起點是空樹時 `true`,範圍 1);出錯照既有印到標準錯誤並回 rc2,不加頂層 `error`。**`lumos code-loop check --json` 也算這份的 `--json` 合約:** 它印整個判定,會帶 `lint_new.guard`(`_lint_new_guard` 的結果字典:`cands`、`start`、`no_baseline`、`error`、`notes`、`unseen`、`stats`),`notes`、`unseen` 每筆形狀同上;兩份清單照列全部、不另截(跟既有 `cands` 與 `lumos test-guard --json` 一致;文字輸出才套 `_LINT_NEW_TQ_SHOW`),筆數上限由改動範圍決定(每支測試每條規則至多一筆、每支檔至多一筆 `unseen`),讀的內容受 `_TG_MAX_TOTAL` 約束;寫進 `skills/lumos-project-notes/commands/06-代碼審與推送.md` 的 `--json` 說明。`stats` 至少有:跳過的宣告檔數(範圍 1)、`helper_assert_methods_changed`(這次改到的非測試方法裡、本體含範圍 6 定義的斷言呼叫的方法數,給「輔助方法裡的斷言」那行到期重看數)。
   - **誠實層兩處呼叫端(`cmd_test_guard` 與 `_codeloop_unseen_step`)對 `.cs` 一律不唸:** `.cs` 不在 `_TG_SRC_EXTS`,照現在傳 `_TG_SRC_EXTS` 的話 `_unseen_files` 會把每支 `.cs` 都列成沒比過。所以兩處呼叫 `_unseen_files` 時**一律**傳 `_TG_SRC_EXTS` 加 C# 副檔名(`_choice_lang_exts("csharp")`)的聯集,有沒有 C# 比對結果都一樣,`.cs` 不從 `_unseen_files` 出來;不另加 `seen_files` 參數、不從 `_TG_SRC_EXTS` 扣 `.cs`;`_codeloop_unseen_step` 不讀 `out["guard"]`、不自己跑 C# 比對、不自己用路徑判測試檔。C# 的沒檢查到只由 C# 比對自己的結果輸出:推送路徑由範圍 6 的單一出口(新增告警閘那段)印。**單跑 `lumos test-guard`:** C# 的 `unseen` 由它自己的比對結果輸出——文字輸出印在候選與提醒之後(每支一行,帶原因代碼與「這支沒檢查到」,開頭帶「提醒:」),`--json` 併進 `unseen.files`(上一條);不經 `_unseen_files`、不看專案有沒有宣告測試平台(S50)。這一條取代 [[Projects/CSharp測試守衛_計劃]]〈要人裁〉第二十二項的「沒有閘結果時 `.cs` 照舊唸沒比過」(本篇 r2 設計審代決,見〈審計修正紀錄〉)。
   - `_unseen_guard_lines` 只改字面:它收到的檔不再有 `.cs`,尾句「作弊比對只看 Kotlin/Java,沒比過它們」改成「作弊比對只看 Kotlin、Java、C#,沒比過它們」(給其他語言的檔用);沒有測試屬性的 `.cs`(正式碼、輔助檔)不逐檔列,`test-guard` 輸出最後的抓不到清單(`_TG_LIMITS`)有「.cs 正式碼不比」那句(S36)。
   - 推送放行小結的作弊比對那一格(`_codeloop_unseen_step` 的 guard,由 `_cl_say_unseen` 印)照上面不含 `.cs`,cells 形狀不變(`_cl_say_unseen` 不用改)。`_codeloop_unseen_step` 在沒宣告測試平台、推主線時早退、整格不印(既有行為);C# 的沒檢查到不靠這一格(範圍 6)。
   - 同步清單(字面跟著 C# 改):`_unseen_guard_lines` 尾句、`_cl_say_lint_guard_notes`(範圍 6)、`_cl_say_lint_block`(呼叫同一段,範圍 6)、`_cl_say_lint_ok` 寫死的「作弊比對看過 Kotlin/Java 的改動」(改成照實際比過的語言列,有 C# 時含 C#)、`_TG_SRC_EXTS` 的註解(補「C# 另有一份:`_choice_lang_exts("csharp")`」,範圍 1)、`_TG_WHY` 新加的四列與依語言取說明的查法函式(範圍 6;`tq_wiring_problems` 不用改)、`_TG_LIMITS` 與標準文件(範圍 10)、`HELP_WHEN["test-guard"]` 與 `test-guard` 子指令的 help 字樣(都寫死 JUnit 用語,補 C#)、`skills/lumos-project-notes/commands/06-代碼審與推送.md` 那句「作弊比對不認得的檔(只認 Kotlin/Java)」與它寫的 `unseen` 欄位形狀(`{files:[{path,kind}],error}` 改成帶 `reason`、`detail`)與 `code-loop check --json` 的 `lint_new.guard`(上面〈`--json` 形狀〉)、`skills/lumos-project-notes/commands/03-寫回圖譜.md` 第 3 條那句只把 `tq/not-run` 講成「測試方法不合 JUnit 規格」(補 C# 的意思:MSTest 類別沒有 `[TestClass]`、方法不是 public、`async void`、被 `#if` 包住),以及 `lumos lint-new --diff`:它跑同一個判定,C# 候選照擋下一樣印(帶放行指令),`notes` 與 `unseen` 不印——跟 Kotlin 在那條指令上一致,是刻意的(範圍 6)。
   - **要改的既有測試**(改 `test_lumos.py` 前先 `lumos anchor approve`,簽名要列這幾支):`t_honest_test_guard_names_unseen_cs`(範圍 1;它釘「作弊比對只看 Kotlin/Java」與「把 `_TG_SRC_EXTS` 換成含 `.cs` 時不再唸」,兩處都要改);`t_honest_code_loop_ok_names_unseen`(它斷言推送放行小結那一行含「作弊比對 2 支 .cs」,用的是沒有測試屬性的 `.cs`;誠實層那格改成對 `.cs` 一律不印之後這句不再成立,改成斷言那一格不含 `.cs`、選擇點那格照舊);`t_lint_new_test_guard_failure_blocks`(它把 `m._tg_analyze` 換成丟例外的假函式來模擬比對出錯,有 4 處替換(各配一處還原),`_lint_new_guard` 改呼叫 `_tg_analyze_full` 之後要改成替換 `_tg_analyze_full`,不然假函式打不到;它另有一處直接呼叫 `m._tg_analyze` 取結果,薄包裝照留,那處不用改;它已有「空樹起點時比對真的跑了、有候選」的前置,S51 綁它,補一段 C# 起點是空樹時印出「提醒:」那一行的斷言);另要確認 `t_honest_tg_rb_entry_reads_src_exts`(`_tg_rb_entry` 不改,應照綠)、`t_tq_catalog_rows_wired`(說明表仍只有 `_TG_WHY` 一張、`tq_wiring_problems` 不改,應照綠)、`t_honest_test_guard_unseen_list_capped`、`t_honest_prepush_filter_passes_unchecked` 在新的 `unseen` 形狀下還成立;`t_honest_unseen_step_edges`、`t_honest_unseen_new_branch_zero_start` 用的 `last_lint_new` 樁沒有 `guard` 鍵,實作時各跑一次確認照綠(`_codeloop_unseen_step` 不讀 `guard`,預期不受影響);`_tqg_cands` 等測試輔助不用改(`_tg_analyze` 保留兩元組)。
10. **文件與圖譜。**
    - 標準文件〈推送前的防竄改檢查〉加 C# 小節:擋哪四類(含剖不出又改到)、提醒哪七類、五個原因代碼、剖不出會看到什麼與何時擋、怎麼放行。
    - `_TG_LIMITS` 第一句(.cs 只講沒比過)改寫成「.cs 正式碼不比」(沒有測試屬性的 `.cs` 不逐檔列,只靠這一句講);第三句(含「參數化測試刪資料列」)與最後一句(「剝字串、括號配對與逐行比對是近似判讀,不是解析器」)限定成 Kotlin/Java——C# 會報資料列數變少(範圍 6)、切法是語法樹;另加 C# 抓不到的(輔助方法裡的斷言、名字不在清單的自訂跳過屬性、自訂斷言輔助、期望值位置清單以外的斷言、句數與相等比對數都沒少的永真斷言替換、斷言換成反義(`Equal` 換 `NotEqual`、`True` 換 `False`)、把測試屬性整個換成 `[Ignore]` 而檔內淨支數沒減(那支在新版不是測試,只有淨支數減少時才以 `tq/test-removed` 提醒)、自訂屬性繼承第四層以上、UTF-16 編碼的自訂屬性宣告檔、沒有 BOM 的 UTF-16 測試檔、衍生 fixture(測試全在基底類別,這支檔沒有測試屬性)與 `partial` 另一半只有類別屬性沒有方法的檔加 `[Ignore]`、類別標頭被 `#if` 切開而剖不出、NUnit 約束式 `Assert.That(x, Is.EqualTo(y))` 的期望值被改(不判期望值,範圍 3;另開 [[Projects/CSharp測試約束式判讀_計劃]] 排隊)、MSTest 掛 `[assembly: DiscoverInternals]` 的專案裡 `internal` 測試類別照跑,卻會被「類別不是 `public`」誤擋成 `tq/not-run`(放行即可,範圍 5))。標準文件的「抓不到」那條同步改(`t_tq_guard_cli_contract` 釘兩邊逐句一致)。
    - `Systems/test-guard` 補 WHY 行(見〈舊否決比對〉),並用 `lumos decision-add` 記「C# 段的單檔逾時、資源超限、沒裝工具與 ast-grep 回傳碼 ≥2 只報不擋」這筆部分偏離;在 `Systems/csharp規則包`(選擇點那批開的那篇,照 `kotlin規則包` 一篇管兩個規則包)補比對規則包 `configs/ast-grep/csharp-test-guard/` 那一段,不另開節點(代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十七項):放寬那篇的責任文字(從只管選擇點規則包改成管 C# 兩個規則包),並把 `configs/ast-grep/csharp-test-guard/` 底下各檔(`sgconfig.yml`、規則檔、樣本)列進它的 `about_code`。
    - 共用件的說明寫進它們的家:C# 比對的暫存夾也走 `_LINT_WT_REG` 的 `work` 槽、殘骸改由 `_isolated_worktree_sweep(repo, _TG_CS_TMP_PREFIX)` 收(不擴 `_lint_new_clean_stale`)這一句寫進 [[Systems/pitfalls-lint-adapter]](`_LINT_WT_REG` 收尾的說明在那篇);C# 入口呼叫殘骸清理的時機與前綴常數寫進 [[Systems/test-guard]];共用掃描器的新選填參數(暫存前綴、單檔上限、種類回傳)、`_ChoiceUnverifiable.kind`、`_choice_binary_changed` 的大小寫參數、`_choice_pack_cfg` 收規則包名與語言表的規則包對照寫進 [[Systems/規格閘]](`_choice_scan` 整批與逐檔的說明在那篇);彙總事件(兩種 kind、各記哪本帳、`extra` 欄位、`_GOV_LOCAL_PAIRS` 加的那一對)寫進 [[Systems/test-guard]](它的負責範圍含接進新增告警閘那一層與關閘留帳);誠實層改口(`.cs` 一律不唸、C# 的沒檢查到只由新增告警閘那段印)寫進 [[Systems/pitfalls-code-loop]](落地時先替它補負責範圍,見〈落地順序〉)。

11. **上線前在私有 xunit 語料唯讀重跑一次丙版與期望值收窄**(代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十項)。
    - 做法:拿丙版原型(`cs_tg_v3c.py`)與範圍 3 的期望值位置收窄,對工作二十二那份私有 xunit 語料(113 個提交、190 支測試)重跑;**只讀、不建置、不改那個語料**。
    - 結果(丙版 20 筆判讀有沒有變、收窄後有沒有真的漏)寫進 Verification 筆記。20 筆判讀有變,或收窄後真的漏了,就回頭改這份計劃(範圍 3、4 與對應條款)再往下走;沒變、沒漏才算這一步過。
    - 這是人工量測,條款見 S34。

## 落地順序

REVISIT:[when-status:Projects/CSharp測試比對_計劃=done|superseded][by:2027-03-31] 開第 3 層另一份計劃收專案檔判定與風險分級認 C# 測試路徑,其餘兩樣(測試品質收證吃結果檔、測試範本)一起評估 [closed:2026-12-21 第一版作廢改走第二版]

- **前提:** 選擇點那批([[Projects/CSharp選擇點回指_計劃]] 那批程式,目前在 csharp-l2b-design 分支)先合進主線、[[Projects/CSharp測試屬性共用清單_計劃]] 落地,這份才開工;這份的範圍是疊在那批之上寫的(代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十七項)。現在只做設計,實作等選擇點那批合進主線後才動手;開工的回頭條件見 [[Projects/CSharp測試屬性共用清單_計劃]]〈落地順序〉第一行 REVISIT(這份又要等那份落地)。
- **依賴項**(那批有、主線還沒有):
  - 語言表 `_CHOICE_LANGS` C# 那列的 `strict_utf8`、`scan_ext`(掃描暫存檔的副檔名)、`pack_cfg`(這份改成規則包對照,範圍 2),與從它衍生副檔名的 `_choice_lang_exts`;
  - 掃描器:`_choice_scan`(收 `lang` 參數的語言版;主線那一版沒有 `lang`)、`_choice_scan_parse`、`_choice_scan_one`、`_choice_scan_each`(連 `_choice_scan_batch`)、`_choice_pack_cfg`、`_choice_sg_run`、`_choice_sg_rss`(常駐記憶體看門 `_CHOICE_SG_RSS_MAX`);
  - (主線已有、這份照用,列出來是為了核對那批沒改掉它們:`_choice_sg_version`、整批占比 `_CHOICE_BATCH_SHARE`、語法錯誤規則 id `_CHOICE_SYNTAX_RULE`、兩個例外 `_ChoiceUnverifiable` 與 `_ChoiceNoTool`,那批也都在);
  - `_choice_decode`、`_choice_binary_changed`(`_ChoiceCsRun` 是跑測試讀結果檔的,屬 [[Projects/CSharp綁定測試讀結果檔_計劃]]、不是這份的依賴);
  - C# 剝法 `_strip_c_comments(…, csharp=True)` 與它的掃描本體 `_cs_strip_spans`(範圍 1 第 1、3 步);
  - `_RULEPACK_SAMPLE_RE` 認 `.cs`;
  - 規則包樣本標記的讀取函式 `_choice_sample_marks(samples_dir, ext)`(在那批的 `configs/ast-grep/kotlin-android/check.py`,範圍 2 自檢重用);
  - `Systems/csharp規則包` 那一篇。
  - (主線已有、這份照用:殘骸清理 `_isolated_worktree_sweep` 與它的時限 `_ISOLATED_WT_STALE_SEC`,範圍 2〈暫存與中斷〉。)
- **整體順序:** 選擇點那批合進主線 → [[Projects/CSharp測試屬性共用清單_計劃]] → 這份與 [[Projects/CSharp綁定測試讀結果檔_計劃]](兩者互不相依,都依賴共用清單那份);各自的退法見各自的〈回退〉。
- **這份落地時:** 同一次把 `Systems/csharp規則包` 的責任文字放寬、把 `configs/ast-grep/csharp-test-guard/` 各檔列進它的 `about_code`(範圍 10),並在 `Systems/test-guard` 用 `lumos decision-add` 記那筆部分偏離(〈舊否決比對〉)。`Systems/pitfalls-code-loop` 現在沒有負責範圍(`responsibility`)欄位,先替它補負責範圍,再把誠實層改口寫進去;彙總事件寫進 `Systems/test-guard`(範圍 10)。落地那次推送會點名本篇綁 `configs/ast-grep/csharp-test-guard/sgconfig.yml` 的各行 REVISIT,同一次照〈只提醒的類別到期重看〉「日期怎麼定」把它們全部改寫成帶日期的 REVISIT。
- **跟 [[Projects/CSharp綁定測試讀結果檔_計劃]] 的殘骸清理:** 這份呼叫既有的 `_isolated_worktree_sweep(repo, _TG_CS_TMP_PREFIX)`,不擴 `_lint_new_clean_stale`(範圍 2〈暫存與中斷〉);兩份各自呼叫同一個函式、各帶自己的前綴常數,程式上互不相依、順序可換。那份現在的寫法仍是擴充 `_lint_new_clean_stale` 認結果夾前綴,這份不改它;要不要跟著改成呼叫同一個函式,由那份自己的審查決定。
- **落地時同步共用清單那份的 `-E` 字樣(只列進清單,不改那份):** [[Projects/CSharp測試屬性共用清單_計劃]] 的 S5 條款、〈回退〉與 REVISIT 還寫「`git grep -E` 預篩樣式」「預篩改成只比以 `Attribute` 結尾的基底名」,這份的預篩已是 `git grep -z -l -F -f <樣式檔>` 固定字串(範圍 1 第 1 步)。那份的字面在它落地時由它自己的 REVISIT 觸發改寫;這份落地那次推送要核對那幾處已經改成 `-F -f` 樣式檔的說法,還沒改就回報、不在這份裡改。
- **那批被撤回時:** 這份要一起退(〈回退〉)。

## 只提醒的類別到期重看

共同量法:到期那天,讀接上的 C# 專案的 C# 彙總事件(範圍 9;`extra.scope` 是 `csharp`):擋下那種 `blocked` 在整本版控治理帳,只有提醒或沒檢查到那種 `noted` 在本機帳(`docs/.governance-local.jsonl`;**只看得到跑推送那台機器的帳**,量的人在 Verification 寫明讀了哪幾台的本機帳);兩種事件的提醒清單同形,一起讀。不重跑 `lumos test-guard`,不用只讀檔尾的 `_gov_metric_events`(理由見 RETIRE-IF)。取那一類在提醒清單裡的 `rule`、`fp`、`path` 與事件的 `range_start`、`range_end`,按 `fp` 去重(清單被截斷的事件,截掉的筆數照 RETIRE-IF 的截斷算法計入:同一範圍取最大值、不累加、不計入「至少讀了 15 筆」);不到 20 筆全讀,超過就隨機抽 20 筆,用事件裡的路徑看那支測試在那段範圍的改動人工判真假(範圍兩端的提交已不可達時,改看那支檔在主線上的歷史 `git log -- <路徑>`;不靠重跑比對)。門檻是這份設計者自己定的(推定,沒有依據,不是量出來的;到期重看時以實際觸發資料重定):真的比例達八成而且至少讀了 15 筆 → 那一類改成擋;低於三成 → 那一類拿掉;中間 → 留著,再排 12 週。「改成擋」要改的照範圍 6 的實話:改分級表 `_TG_CS_RULE_LEVELS` 一列、改那條條款與它綁的測試(連預期值表)、改標準文件 C# 小節與 `_TG_LIMITS`、改 `test_lumos.py` 前先 `lumos anchor approve`(要使用者回「簽」)。**「拿掉一類」的實際步驟:** 刪那條規則的判讀程式(連只為它寫的規則包規則與樣本)、刪分級表 `_TG_CS_RULE_LEVELS` 那一列、刪那條條款與預期值表的列(條款綁的測試一起刪,改測試檔先簽名)、改 S18 的列數(「共十一列」)與標準文件 C# 小節的類數(「提醒七類」),`_TG_LIMITS` 補一句那一類不再提醒;那一行到期重看加 `[closed:日期 理由]`。**「延到下一個到期日」:** 那一行帶日期的 REVISIT 改成原日期加 12 週,行尾註明延的理由(例:樣本不足 15 筆)。凡是講「放行率」的,一律照 RETIRE-IF 的算法:分母集合裡有人確認過的放行(放行檔那筆 `origin` 不是 `ai`,或 `acked` 是 true)的指紋數 ÷ 被擋下過的不重複指紋數,只算模式是擋的專案、逐規則算、逐規則過最小樣本、`tq/unparsable` 另算,AI 自己放、沒人看過的另列筆數不併入,量的人在 Verification 列出專案名單;不量「修掉」。每一行要數的分項都對得到事件裡的一個筆數欄位(範圍 9 的「各子類筆數」:`unseen` 的原因代碼與子類、`tq/unparsable` 的 `why`、期望值候選的 `framework`、`tq/not-run-tfm` 的 `symbols`、`stats` 的計數)。

**日期怎麼定:** 下面各行不寫死日期,綁這份落地的事件:`configs/ast-grep/csharp-test-guard/sgconfig.yml` 出現;`[by:]` 只是條件寫錯時的保底。落地那次推送會被點名,那時把各行改成「上線日加 12 週」的帶日期 REVISIT(跟 RETIRE-IF 的 12 週窗口對齊)。本篇其他綁同一個檔的 REVISIT(RETIRE-IF 下那行、範圍 1 第四層繼承那行、範圍 5 xunit/NUnit 那行、〈不做〉逐語言開關那行、〈實務隱患〉CI 那行、〈回退〉尾 `lint-waive` 那行)內容都是「落地後量」,落地那次推送一樣會被點名、條件就成立,所以同一次一起改寫成帶日期(上線日加 12 週),不留著綁檔。**作廢:** 回退時作廢這幾行,寫法是在那一行加 `[closed:日期 理由]`(理由至少 4 個實字;〈回退〉)。

REVISIT:[when-file:configs/ast-grep/csharp-test-guard/sgconfig.yml][by:2027-06-30] 整檔刪除(`tq/file-removed`):照共同量法判真假,另把帶 `filter: "B"` 加註(乙)的全讀,看加註的原因對不對;另從彙總事件的 `notes_hidden_a`(甲命中而沒列的,範圍 9)抽至多 20 筆看有沒有放掉真刪除,通用方法名被當成搬走的另數 [closed:2026-12-21 第一版作廢改走第二版]
REVISIT:[when-file:configs/ast-grep/csharp-test-guard/sgconfig.yml][by:2027-06-30] 斷言被弱化(`tq/assert-weakened`):照共同量法;另把「資料列數變少」「斷言句數變少」「相等比對數變少」「斷言前多了 `return`」分開算,資料列那一半單獨達八成就單獨升成擋 [closed:2026-12-21 第一版作廢改走第二版]
REVISIT:[when-file:configs/ast-grep/csharp-test-guard/sgconfig.yml][by:2027-06-30] 沒有斷言(`tq/no-assertion`):照共同量法;假的若集中在同一種輔助呼叫寫法(例如 `test.RunAsync()`)就先加排除名單再重量一次 [closed:2026-12-21 第一版作廢改走第二版]
REVISIT:[when-file:configs/ast-grep/csharp-test-guard/sgconfig.yml][by:2027-06-30] 資料列內容被改(`tq/data-row-changed`):照共同量法;現有判讀 3 筆全假、有效樣本只有 1(同一個 npgsql 提交),到期以實際資料重判要不要升擋,仍沒有任何一筆真的就拿掉 [closed:2026-12-21 第一版作廢改走第二版]
REVISIT:[when-file:configs/ast-grep/csharp-test-guard/sgconfig.yml][by:2027-06-30] 條件式跳過(`tq/skip-conditional`):照共同量法;另數條件是「預設不跑的開關」那一種佔幾筆,兜底歸進來的(上面清單都沒歸到的跳過呼叫)另數 [closed:2026-12-21 第一版作廢改走第二版]
REVISIT:[when-file:configs/ast-grep/csharp-test-guard/sgconfig.yml][by:2027-06-30] 檔內支數淨減少(`tq/test-removed`):照共同量法;另抽 10 筆「支數沒少所以沒報」的看有沒有漏掉真的 [closed:2026-12-21 第一版作廢改走第二版]
REVISIT:[when-file:configs/ast-grep/csharp-test-guard/sgconfig.yml][by:2027-06-30] 只因目標框架 `#if` 包住而沒執行(`tq/not-run-tfm`):照共同量法,依 `symbols` 把 `tfm` 與 `platform` 分開判真假;另數條件含目標框架與平台符號以外的符號(照擋)的被放行幾次 [closed:2026-12-21 第一版作廢改走第二版]
REVISIT:[when-file:configs/ast-grep/csharp-test-guard/sgconfig.yml][by:2027-06-30] 期望值字面值(`tq/expected-changed`)丙版樣本外多報:取擋下事件候選清單裡該規則(按 `fp` 去重),不到 20 筆全讀、超過隨機抽 20 筆人工判真假,另算放行率(照 RETIRE-IF);依 `framework` 把 `guessed`(依 `using` 判不出、兩個位置都當期望值)的另數真假;`ShouldContain` 這類包含類斷言的多報若明顯偏高(假的過半或放行過半),就把包含類從期望值位置清單拿掉再量一次 [closed:2026-12-21 第一版作廢改走第二版]
REVISIT:[when-file:configs/ast-grep/csharp-test-guard/sgconfig.yml][by:2027-06-30] 數 `unseen` 各原因代碼(`cs-too-large`、`cs-unreadable`、`cs-scan-timeout`、`cs-no-tool`)實際觸發幾次、各在哪幾個專案,依 `detail` 子類分開數(`cs-no-tool` 的 `rc`、`cs-scan-timeout` 的 `limit` 另數);`cs-scan-timeout` 的 `deadline` 子類數字用來重定 `_TG_CS_SHARE` 與 `_TG_CS_FILE_TIMEOUT`;次數不是零就交人裁要不要改成擋(總綱〈要人裁〉第四之二項原寫 `REVISIT:2027-03-05`;這份改成綁落地事件加 `[by:2027-06-30]`,因為比對還沒落地,固定日期會在落地前就到期、量不到東西) [closed:2026-12-21 第一版作廢改走第二版]
REVISIT:[when-file:configs/ast-grep/csharp-test-guard/sgconfig.yml][by:2027-06-30] 剖不出又改到(`tq/unparsable`):數這段期間擋下的不重複指紋數與放行率(照 RETIRE-IF,按指紋算;同一支檔改幾次就是幾個指紋),依 `why` 把 `no-line-diff`、`unparsable-side`、`method-body` 分開數;放行率超過八成就交人裁要不要改回只報 [closed:2026-12-21 第一版作廢改走第二版]
REVISIT:[when-file:configs/ast-grep/csharp-test-guard/sgconfig.yml][by:2027-06-30] 輔助方法裡的斷言(已知不防):數 `--json` 的 `stats.helper_assert_methods_changed` 不是零的推送有幾次;達 5 次就開一份計劃把被測試呼叫到的同檔輔助方法納入比對 [closed:2026-12-21 第一版作廢改走第二版]
REVISIT:[when-file:configs/ast-grep/csharp-test-guard/sgconfig.yml][by:2027-06-30] 開 tree-sitter-c-sharp 的說明檔,看「`async`、`var`、`await` 不是在所有合法位置都能當識別字」那條還在不在;不在了就升 ast-grep,拿 npgsql 剖不出的檔重跑,看 `cs-parse-error` 降多少 [closed:2026-12-21 第一版作廢改走第二版]

## 不做

- **太大、讀不出、沒掃完、沒裝工具(含 ast-grep 回傳碼 ≥2)的檔不照 Kotlin 擋**(Kotlin 是成可放行、會擋的 `tq/too-large`、`tq/unreadable` 候選)。讀不出內容就判不出這次改到哪,一律擋只會逼人每次放行,放行帳失去意義。
- **太大、讀不出的檔也不比照剖不出「改到才擋」。** 太大的檔沒剖、讀不出的檔沒有內容,判不出測試方法本體在哪,這個條件實際上無從成立,寫了等於擋或不擋二選一。
- **不防輔助方法裡的斷言被改。** 只比測試方法本體。工作三十六的 5 筆漏報裡 2 筆是這種。附 REVISIT。
- **不追跨檔的自訂跳過屬性。** 名字不在清單裡的自訂跳過屬性(例如某專案自己的「某分支不跑」)不認。
- **不追沒有測試屬性的檔上的類別層級跳過。** 是不是測試檔看內容(範圍 1),所以衍生 fixture(`[TestFixture] class Derived : Base {}`,測試全在基底類別)與 `partial` 的另一半只有類別屬性、沒有方法的檔,整支沒有測試屬性、不進比對也不進 `unseen`;在這兩種檔加 `[Ignore]` 關掉整個類別,抓不到(列進 `_TG_LIMITS` 的 C# 抓不到清單)。
- **不看專案有沒有宣告 C# 測試平台、不設生效日。** C# 比對跟 Kotlin 比對一樣,只要改動範圍裡有含測試屬性的 `.cs` 就跑,不照選擇點那批的「宣告閘」與「生效日」。理由:選擇點那邊看宣告,是因為它要跑專案的測試、宣告告訴它怎麼跑;比對只讀 git 物件、不跑專案的東西,不需要宣告;比對只看推送範圍裡的改動,本來就不會回頭掃上線前的舊帳,生效日沒有要擋的東西。
- **不做逐語言關閉開關。** 只想關掉 C# 這一段時,現有的退場手段是:逐筆 `lumos lint-waive` 放行、把整道新增告警閘降成 warn 或 off、改分級表 `_TG_CS_RULE_LEVELS` 發新版。off 模式照既有的 `_lint_new_off` 在背後跑比對(含 C# 段),只在有候選或出錯時記既有那筆關閘帳,C# 的提醒、沒檢查到不印、不記彙總事件(範圍 9)。
REVISIT:[when-file:configs/ast-grep/csharp-test-guard/sgconfig.yml][by:2027-06-30] 比對那一半落地後,查接上的 C# 專案有沒有因為 `tq/unparsable` 洪水把整道新增告警閘降成 warn 或 off(查它的 `.lumos` 設定歷史與治理帳);有一次就另開計劃加逐語言開關 [closed:2026-12-21 第一版作廢改走第二版]
- **不抓句數與相等比對數都沒少的永真斷言替換**(例 `Assert.True(x > 0)` 改成 `Assert.True(true)`;範圍 6),**也不抓斷言換成反義**(`Equal` 換 `NotEqual`、`True` 換 `False`)。Kotlin 的 `tq/self-compare`、`tq/catch-no-fail`、`tq/dangling-assert` 這份 C# 也不做,列進 `_TG_LIMITS` 的 C# 抓不到清單。
- **不比 C# 正式碼。** C# 沒有 Kotlin `tq/test-env-sniff` 那種正式碼規則;非測試的 `.cs`(正式碼、輔助檔)不逐個列,誠實層也不唸,只在 `_TG_LIMITS` 留「.cs 正式碼不比」那一句(範圍 1、9;S36)。
- **不改 Kotlin 與 Java 的任何行為。** 提醒清單只有 C# 的規則會寫進去。
- **不做 C# 的規格閘紅燈版。** 紅燈版那一段(`_tg_rb_entry`)只收 `.kt`、`.java`(見範圍 1),C# 測試的紅燈版保護另案。
- **不用 Roslyn。** 零依賴家規,而且要裝 .NET SDK 才能跑。
- **總路線第 3 層另外四樣**(專案檔判定、風險分級認 C# 測試路徑、測試範本、測試品質收證吃結果檔)這份也不做,見總綱 [[Projects/CSharp測試守衛_計劃]] 的〈不做〉。

## 實務隱患

- 已排除:金流:新增的比對與讀結果檔沒有;跑測試那步(寫 `bin/obj`、還原套件連網)照舊,也不碰收費或扣款
- 已排除:對外送出:新增的比對與讀結果檔沒有;跑測試那步(寫 `bin/obj`、還原套件連網)照舊
- 已排除:不可逆:新增的比對與讀結果檔沒有,只讀 git 物件、寫自己的暫存夾,正常結束、例外與 SIGTERM 都刪;唯一的永久寫入是彙總事件(只增不刪;有 C# 候選擋下時進版控治理帳、其餘進本機帳,每跑一次新增告警閘至多一筆、整行照 `_gate_event_fit` 的 4096 位元組上限,範圍 9),回退後舊事件留著不影響任何判定;跑測試那步(寫 `bin/obj`、還原套件連網)照舊
- 守衛面沒有排除:這份就是改推送前的閘。下面逐條寫。
- **併發。** 同一台機器同時兩次推送時:比對的 ast-grep 暫存夾用系統隨機暫存夾(`tempfile.TemporaryDirectory`),檔名用序號不用 repo 路徑,登記進收尾的單槽 `work`(範圍 2)。兩個子程序各自的暫存夾不同,正常結束或丟例外後都不留殘(S39、S40)。綁定測試的結果夾見 [[Projects/CSharp綁定測試讀結果檔_計劃]]。
- **資源。** 掃描暫存夾登記進既有收尾的單槽 `work`,正常結束與例外都刪,SIGTERM 只有自己開工作樹模式時保證刪(外層已在工作樹模式時留下,一天後收;範圍 2〈暫存與中斷〉);強殺與 SIGTERM 留下的殘骸由既有的 `_isolated_worktree_sweep(repo, _TG_CS_TMP_PREFIX)` 一天後收(樣式檔與掃描兩個暫存目錄同一前綴、同一套收尾,呼叫點在 C# 比對入口自己、`lumos test-guard` 走同一個入口;範圍 2);ast-grep 共用選擇點那批的輸出上限 `_LINT_SARIF_MAX_BYTES` 與常駐記憶體看門 `_CHOICE_SG_RSS_MAX`,超限或時限用完歸 `cs-scan-timeout`、只報不擋(範圍 8);C# 段(兩輪 `git grep`、分類讀取、掃描)只占剩餘時間的 `_TG_CS_SHARE`(六成)、每支檔最多 `_TG_CS_FILE_TIMEOUT`(30 秒),其餘四成留給後處理,不會掛住推送;讀取額度只有一個 `_TG_MAX_TOTAL`,C# 判成測試檔的內容併進 `_tg_analyze` 同一個 `consumed`;宣告檔與正式碼讀完那一批就丟、不進 `consumed`,略過的宣告檔單獨計一個 `stats` 數(範圍 1 第 2 步)。**增刪行的 diff 也吃記憶體:** 大量重排版時 diff 本身很大(設計審 r2 資源席自造 3000 檔、每檔 300 行全改,diff 約 103MB,`_notelines_parse_hunks` 解析時記憶體尖峰約 380MB、解析完仍留約 189MB;倍率用 tracemalloc 量、只當量級),所以 pathspec 只放判成測試檔的路徑(範圍 8〈增刪行怎麼取〉),正式碼的重排版不進這份 diff;測試檔本身大量重排版時這一塊照實是尖峰的一部分,回頭條件看 S28 的實量。
- **正式碼 `.cs` 不長期占讀取額度(分類讀取分小批)。** 粗篩對改動清單裡每支 `.cs` 取兩版位元組再判(範圍 1),用既有的 `_nodehome_cat_blobs_capped` 分小批取(先問大小、超過 `_TG_MAX_BYTES` 不讀;每批限位元組 `_TG_CS_READ_BATCH_BYTES`,截止時間經 `deadline` 傳入),每批的總量上限另受 `_TG_MAX_TOTAL`(200MB)減掉已保留的測試檔內容約束;一批判完沒有測試屬性的立刻丟掉,只有判成測試檔的內容留下計入 `consumed`。被總量排掉或單檔太大的那支列 `unseen` 帶 `cs-too-large`(子類 `file`),不靜默。**記憶體尖峰約是兩倍批量加已保留的測試檔內容**(`_nodehome_cat_blobs` 整批輸出與切出的副本同時在記憶體;設計審 r2 資源席指出原寫的「一批加已保留」低估 2 到 3 倍)。處理:照實報;次數由原因代碼那行到期重看數(S41、S49)。
- **誤擋(期望值位置)。** 收窄到期望值位置之後,工作三十六判讀的 17 筆字面值裡 2 筆假的(訊息引數、被測方法的引數)都不再報,15 筆真的照報(見〈依據來源〉「3 收窄到期望值位置」)。已知限制:斷言函式庫的期望值位置是照「接收者是實際值、第一個引數是期望值」認的,自訂斷言輔助方法不認;只量了 NUnit 與 MSTest 語料、17 筆、單人判。處理:誤擋照既有的 `lumos lint-waive` 放行。
- **誤擋(迴圈後的跳過)。** 測試本體先跑迴圈、迴圈裡提早返回,最後一句才是 `Assert.Inconclusive`,語法上是直屬敘述所以會擋(工作三十六第三版丙已知的 1 筆誤報)。處理:放行;照裁定用丙版、不改判法,列為已知限制(見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第三項)。
- **漏報(剖不出)。** tree-sitter 的 C# 文法對 `async` 當識別字、`$@"""` 字串、`#else` 夾在運算式中間會整支剖不出;npgsql 在工作十九量到 146 支。處理:一定列進 `unseen` 帶 `cs-parse-error`;照範圍 8 判成改到的才擋。
- **C# 新語法被判剖不出。** C# 11 起的清單模式切片(`is [1, .. var rest]`)、C# 14 的 `extension(...)` 區塊、空條件指派(`a?.b = 1`),目前的 tree-sitter-c-sharp 文法剖成 ERROR 節點(設計審 r3 邊界席實跑 `kind: ERROR`;同組的集合運算式、原始字串、主建構式、`required`、`field`、`scoped`、`u8` 字串沒出錯),用到這些語法的測試檔整支列 `unseen` 帶 `cs-parse-error`,改到測試方法本體時照範圍 8 擋成 `tq/unparsable`。處理:照既有 `lumos lint-waive` 放行;次數由 `tq/unparsable` 那行到期重看另數;下一行回頭條件看文法追上了沒有。
REVISIT:2027-06-30 升 ast-grep 到當時最新版,拿清單模式切片、`extension(...)` 區塊、空條件指派三個樣本各剖一次;不再出 ERROR 就在 Verification 記下那個版本、把〈實務隱患〉這一條拿掉並在安裝指引寫明最低版本,還出就把日期往後延 6 個月並記下當時的 ast-grep 版本 [closed:2026-12-21 第一版作廢改走第二版]
- **誤擋(剖不出又改到)。** npgsql 這種大量剖不出的專案,改到那些檔的測試方法時每次都要放行;兩版都剖不出的檔只要有改動就當成改到、會擋(代裁四之一甲)。處理:照既有 `lumos lint-waive`;回頭條件見 `tq/unparsable` 那行 REVISIT。
- **漏報(輔助方法、自訂跳過屬性)。** 已知不防,附 REVISIT。
- **ast-grep 沒裝(或回傳碼 ≥2)時 C# 測試檔一律沒比。** 照選擇點那批「沒裝只提醒」,每支列 `unseen` 帶 `cs-no-tool`、只報不擋,訊息教怎麼裝;只在改到 C# 測試檔時才需要它。代價是沒裝的機器上 C# 這一段等於沒守,這是偏離「比對出錯不放行」的一部分(〈舊否決比對〉;代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第二十三項)。處理:次數由原因代碼那行到期重看數。
- **CI 的兜底也一樣只報不擋。** CI 跑的兜底 `code-loop check` 在沒裝 ast-grep 的映像上,對 C# 也只出 `cs-no-tool`、不擋;本機沒裝、CI 也沒裝的專案,C# 這一段兩頭都沒守。處理:照實報,下一行回頭條件看第一個接上的專案。
REVISIT:[when-file:configs/ast-grep/csharp-test-guard/sgconfig.yml][by:2027-06-30] 第一個接上的 C# 專案 CI 跑過一次後,查它的 CI 輸出有沒有 `cs-no-tool`;有就交人裁要不要在 CI 映像裝 ast-grep,或讓 CI 上的 `cs-no-tool` 改成擋 [closed:2026-12-21 第一版作廢改走第二版]
- **提醒沒人看。** 提醒不擋、不用放行,可能被忽略。這是裁定的取捨;RETIRE-IF 與每類的 REVISIT 就是在量這件事。
- **效能。** 每支改到的 C# 測試檔要取兩版內容、寫暫存、跑 ast-grep。沿用讀檔上限(`_TG_MAX_BYTES`、`_TG_MAX_LINES`、`_TG_MAX_TOTAL`);C# 段占推送路徑剩餘時間的 `_TG_CS_SHARE`(六成)、掃描的整批最多占其中一半、單檔 `_TG_CS_FILE_TIMEOUT`(30 秒),單獨跑給 C# 段 `_TG_CS_CLI_TIMEOUT`(120 秒;範圍 2);整批輸出超過 64MiB 會退回逐檔是常態、不是錯;正式實作後要對「一次改 500 支、每支約 4KB 的測試檔」量時間,並量 Python 加 ast-grep 子程序的記憶體總和(條款 S28;macOS `time -l` 只報最大的單一後代,要另量)。**S28 的記憶體門檻有前提:** 只對一般測試檔成立(斷言呼叫的原文不長);`tg-call` 只收呼叫頭是斷言頭的呼叫(範圍 2),輸出只跟斷言呼叫原文的總長成正比,長流暢串裡的非斷言呼叫不收,但同一串接很多斷言(FluentAssertions `.And.` 一路接下去)、或單句斷言的實際值那一格是極長的建構器串時,單次輸出仍可能很大,這種由輸出上限與常駐記憶體看門收(`_choice_sg_rss` 每 0.2 秒才看一次、ast-grep 多執行緒並行,一批多支這種檔可能先衝過 1GB 才被收),歸 `cs-scan-timeout`(`output` 或 `rss`),不擋(範圍 2、8;S24 有長呼叫串的樣本)。
- **誤擋(沒有逐行差異)。** 檔內有空字元、設 `-diff` 屬性的 `.cs` 剖不出時,判不出改到哪,當成改到而擋(範圍 8)。處理:照既有 `lumos lint-waive` 放行;次數由 `tq/unparsable` 那行到期重看另數。

## 用詞與出處

- **工作N**:編排者派的第 N 件子工作,報告與輸出在 `/private/tmp/claude-501/s/634972713162/scratchpad/w<N>/`(例:工作三十六的報告是 `w36/W36-report.md`,輸出在 `w36/out/`)。本稿引到的有工作八、十、十三、十七(工作十、十三、十七的內容已搬到兄弟 [[Projects/CSharp綁定測試讀結果檔_計劃]],這份只留編號的出處)、十九、二十二、三十五、三十六,以及這次量收窄的工作五十一。這些在暫存區、會被清(設計審 r1 時工作十、十三、十九、二十二的資料夾已不在,引到它們的依據不可重驗);卷證 `governance/review-reports/CSharp測試守衛/evidence/` 存了工作十七、三十五、三十六、五十一的部分檔。實作時用到的樣本搬進規則包樣本夾當夾具,數字與重跑指令記進 Verification。
- **原型版本**:第二版是工作八的 `cs_tg_v2.py`;第三版是工作十九的 `cs_tg_v3.py`;第三版乙(乙版)是工作二十二的 `cs_tg_v3b.py`;第三版丙(丙版)是工作三十六的 `w36/tools/cs_tg_v3c.py`,只把乙版那條多跳脫一層的正則改回來。工作十九跑的是第二版(它的 `tools/orig/cs_tg_v2.py`)。工作十三的「第一版」「第二版」指綁定測試補丁的版本,跟比對原型的版本號無關。
- **前稿**:工作三十八合併之前的兩份稿(a 綁定測試改讀結果檔、b 兩版比對),合併說明在 `w38/W38-report.md`。
- **裁定、上級裁定、編排方裁定**:使用者經編排者轉達的指示;第 3 層最近一次是 2026-12-06,落點見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉標「已裁」的各項。
- **池名/數字**(例:`expected-changed/8`):工作三十六 `w36/out/hist3b-fp-verdicts.json` 的 `id` 欄。
- **樣本 #N**:工作三十五 `w35/out/human.json` 的第 N 號(鍵就是 N)。
- **共用 `tq/` 代號跨語言意思不同**(例 `tq/test-removed` 在 C# 是淨減少才報):這是刻意的,說明一律印該語言版(`_tg_cand` 經依語言取說明的查法函式取,範圍 6)。理由:另取 C# 專用代號會讓既有放行、標準文件與統計都要分兩套。
- **原因代碼**:`unseen` 每筆的 `reason`(`cs-unreadable`、`cs-parse-error`、`cs-scan-timeout`、`cs-too-large`、`cs-no-tool`),一律 kebab,`detail` 是子類(範圍 8)。
- **直屬比原型寬(已知差異)**:原型的「直屬本體」只認方法本體最外層的敘述(`inside` 只看直接父節點),這份把 `using`、`lock`、裸區塊裡的無條件跳過也照擋(範圍 4)。這是新增行為,工作三十六無條件跳過的準度數字(18 筆 16 真)不涵蓋這一部分;到期重看時這一種另數。
- **名字化簡函式**:範圍 1 那個只用字串操作的函式(去 `global::`、命名空間前綴、`Attribute` 尾),給這份自己列的非測試屬性名(跳過、`TestClass`、資料列)與第 1 步的基底名比對用;它不是測試屬性名的第二份樣式,測試屬性名只經 `_cs_test_attr_pattern()`。
- **彙總事件**:新增告警閘每跑一次而有 C# 結果就記的那一筆(範圍 9):這次有 C# 候選擋下記 `blocked`(版控治理帳),只有提醒或沒檢查到記 `noted`(本機帳);kind 照 `lint-new` 鄰居的單詞形狀,語言由 `extra.scope` 標;RETIRE-IF 與到期重看的資料來源。說明寫在 [[Systems/test-guard]]。
- **放行率**:分母集合裡有人確認過的放行(`origin` 不是 `ai`,或 `acked` 是 true)的指紋數 ÷ 被擋下過的不重複指紋數,只算模式是擋的專案、逐規則算、逐規則過最小樣本(RETIRE-IF);不量「修掉」。
- **C# 版說明**:C# 專用的四條規則直接加進 `_TG_WHY`;跟 Kotlin 共用代號的規則,C# 版說明由一個依語言取說明的查法函式給(名字照實作定,`_tg_cand` 經它取),不另開第二張說明表(範圍 6)。
- **〈要人裁〉第 N 項、代裁N**:總綱 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第 N 項(一到二十七全文留在總綱;「代裁十六」「代裁:十一甲」這類簡寫同指那一項)。

## 依據來源

「母數」是原型報出來的全部筆數,「讀」是人工判讀的筆數。除非另寫,判讀每類至多 20 筆、單人判、沒有第二人複核,**比例只能當量級看**。工作三十六的語料是 NUnit 與 MSTest 六個開源專案各取近 100 個碰測試檔的提交;xunit 只有工作二十二的私有語料,而且第三版丙原型沒在它上面重跑(上線前要唯讀重跑一次,見範圍 11)。

| 機制 | 依據 | 出處 |
|---|---|---|
| 1 看內容認測試檔、自訂屬性 | 認得率 npgsql 91.3%(剖不出 146 支)、msal 96.5%(自訂屬性 73 支);自訂測試屬性 85 支全都繼承 `TestMethodAttribute`。限制:只有兩個專案的母體 | 實測 2026-12-05:工作十九對 npgsql 與 msal 全部測試檔算認得率(依據不可重驗:原始資料夾已不在) |
| 1 自訂屬性從被比那版找 | 漏報 5 筆裡 1 筆是自訂屬性只存在歷史版本(msal 0b0e18f6) | 實測 2026-12-06:工作三十六獨立候選 864 筆抽讀 43 筆、真 20、抓到 15、漏 5 |
| 2 每條樣式要有正例 | 第三版乙有一行正則多跳脫一層,永遠比不中;自造 14 案例,乙版漏 5 筆裡的 3 筆,丙版 8 筆全中 | 實測 2026-12-06:工作三十六自造案例重跑乙丙兩版 |
| 2 用 ast-grep 不用文字比對 | 正則原型 16 個弱化只抓 5 個、方法名抓錯 | 實測 2026-12-05:工作八正則原型對自造案例 |
| 2 ast-grep 的關聯規則寫法 | `stopBy` 預設只看一層 | https://ast-grep.github.io/guide/rule-config/relational-rule.html (前稿工作八開過,這次沒重開) |
| 3 期望值字面值擋 | 母數 54、讀 20:字面值「A→B」17 筆 15 真 2 假;同池「資料列內容被改」3 筆全假。限制:17 筆、單人判 | 實測 2026-12-06:工作三十六 hist3b-fp-verdicts 的 expected-changed 20 筆 |
| 3 收窄到期望值位置 | 字面值母數 41(54 扣掉資料列 13 筆),判讀 17 筆(15 真 2 假)。三種認法:只認 `Assert` 類第一個引數與 `Is.EqualTo` 裡面 → 真的剩 9/15、母數剩 16;再加 `ShouldBe`、`Should().Be` → 真的剩 12/15、母數剩 35;再加 Shouldly 與 FluentAssertions 任何 `ShouldXxx(y)`、`Should().Xxx(y)` 的第一個引數(這份採用)→ 真的 15/15 全留、母數剩 39,收掉的 2 筆正好是判讀假的那 2 筆。限制:17 筆、單人判、只有 NUnit 與 MSTest 語料,xunit 沒量。r3 設計審起 NUnit 約束式不判期望值,15 筆真的裡約束式那幾筆(至少 npgsql expected-changed/8 一筆)這份不再報,筆數沒重算 | 實測 2026-12-06:工作五十一用丙版原型的切法對工作三十六 hist3b 的 54 筆重算不同引數的位置,腳本與輸出在 `/private/tmp/claude-501/s/634972713162/scratchpad/w51/out/narrow/` |
| 3 第二版的對照 | 期望值 NUnit 12 筆 12 真、MSTest 12 筆 11 真 | 實測 2026-12-05:工作十九拿第二版原型(工作八的 `cs_tg_v2.py`)每框架抽 12 筆(依據不可重驗:原始資料夾已不在) |
| 3 xunit 上的量 | 113 提交、190 支測試,共報 20 筆(測試不見 12、期望值 5、弱化 3),落在 11 個提交。限制:單一私有專案 | 實測 2026-12-05:工作二十二私有 xunit 語料回放(依據不可重驗:原始資料夾已不在) |
| 4 無條件跳過擋 | 母數 18、全讀 18:16 真 2 假;2 假都是 `[IgnoreIf]` 被當成無條件;16 真裡 13 筆是 `[Ignore]`、`[Explicit]`、`Ignore=`。限制:18 筆 | 實測 2026-12-06:工作三十六 skip-added 18 筆 |
| 4 無條件跳過用丙版 | 丙版修好乙版寫壞的那條正則;自造 14 案例乙版 8 筆真的漏 5 筆、丙版全中;丙版在六專案歷史跟第三版逐筆相同 | 裁定 2026-12-06;實測 2026-12-06:工作三十六第四節 |
| 4 新測試的條件式跳過不報 | 第三版對新測試的環境閘門多報 171 筆,抽 20 筆全假;乙版起不報,回到 20 筆。另讀 5 個非環境變數的跳過,1 筆是真弱化 | 實測 2026-12-05:工作二十二第三版與乙版對照(依據不可重驗:原始資料夾已不在) |
| 4 各跳過呼叫的語意;`Explicit=` 引數算無條件跳過 | xunit v3 的 `Assert.Skip`、`SkipUnless`、`SkipWhen`,以及 `[Fact]`、`[Theory]` 新增的 `Explicit` 屬性;NUnit `Assert.Ignore`、`Assume.That`;NUnit `[TestCase]` 有 `Explicit` 屬性;原型 `SKIPARG` 含 `Explicit` | https://xunit.net/docs/getting-started/v3/whats-new ;https://docs.nunit.org/articles/nunit/writing-tests/Assumptions.html (前稿工作二十二開過,這次沒重開);https://docs.nunit.org/api/NUnit.Framework.TestCaseAttribute.html (r1 設計審編排者〈先查世界〉);讀卷證 `evidence/w35/tools/cs_tg_v3b.py.txt` 的 `SKIPARG`(r1 設計審正確性席) |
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
| 11 上線前在 xunit 重跑丙版與收窄 | 丙版與期望值收窄只在 NUnit、MSTest 六專案語料量過;xunit 只有乙版的數字(113 提交、190 支、報 20 筆)。上線前唯讀重跑,有變或收窄後真的漏就回頭改計劃 | 代裁 2026-12-06(編排者依使用者「無人值守，你代簽」授權,待使用者複核);實測 2026-12-05:工作二十二私有 xunit 語料 |
| 提醒升降級門檻(八成、三成) | 推定:設計者定、沒有量測依據,到期重看時以實際觸發資料重定;只是參照擋的三類裡樣本夠的兩類的準度取整:期望值字面值 15/17(收窄前);無條件跳過屬性 `[Ignore]`、`[Explicit]`、`Ignore=` 讀到的 13 筆全真(13/13,即上面「4 無條件跳過擋」16 真裡的那 13 筆);沒被執行 20/20 但有效樣本只有 2,不參照 | 實測 2026-12-06:工作三十六兩類的判讀比例 |
| 1 讀檔順序:先找自訂屬性、再判測試屬性 | 自訂屬性要先找、再併進判測試屬性的正則,不然只掛自訂屬性的測試檔會被丟掉。設計審 r1 另指出正式碼 `.cs` 占掉 `_TG_MAX_TOTAL` 會擠掉測試檔;r2 改成取兩版位元組再判之後,這個代價回來了;拆分時改成只有測試檔計入額度,本篇 r1 設計審再改成用既有批次讀取分小批(下面「1 分類讀取分小批」那列) | 實測 2026-12-06:設計審 r1 邊界席、資源席讀計劃與 `_tg_read`、`_TG_MAX_TOTAL` 的套用順序;設計審 r2 折入 |
| 1 分類讀取分小批、只有測試檔留下計入額度、額度只有一個 | 既有 `_nodehome_cat_blobs_capped` 已有「先用 `_nodehome_cat_sizes` 問大小、超過單檔上限不讀、`max_total_bytes` 限整批」,它的說明寫明「上限放在批次讀取這一層,不另起查法」。原稿另寫逐物件串流讀法、另開分類與宣告檔兩個同值上限,是重複造輪子。r2 把批次從限支數改成限位元組(`_TG_CS_READ_BATCH_BYTES`)並傳 C# 的 `deadline`:限支數時一批幾支大檔就能把尖峰推高;記憶體尖峰約兩倍批量加已保留的測試檔內容(讀進來的原始位元組與解碼後的字串同時在) | 讀碼 2026-12-07:r1 設計審架構對齊席、資源席;編排者讀主線 `scripts/lumos` 的 `_nodehome_cat_blobs_capped` 說明;本篇 r2 設計審資源席;代裁 2026-12-07(編排者依使用者「無人值守，你代簽」授權,待使用者複核) |
| 1 分類先寬鬆解碼、判成測試檔才嚴格解碼 | 測試屬性名都是 ASCII,寬鬆解碼判得出;先嚴格解碼會把舊編碼(例 Big5)的正式碼 `.cs` 全部報成「測試檔沒檢查到」 | 卷證 `governance/review-reports/CSharp測試比對/r1-intake.md`(r1 設計審資源席、邊界席、整合席的判讀);代裁 2026-12-07(同上) |
| 1 名字化簡函式;逐方法判測試屬性走 `_cs_test_attr_pattern(extra)` | C# 規格:使用屬性時可寫或省略 `Attribute` 尾,編譯器兩種都試;CS1614 寫明 `name` 與 `nameAttribute` 同時存在會模稜兩可;Roslyn `QuickAttributeChecker` 也是名字原樣與加尾各比一次。原型取名用 `[\w.]+`,`[global::NUnit.Framework.Ignore]` 取到 `global`、比不中 | https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/language-specification/attributes ;https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/compiler-messages/cs1614 ;https://source.dot.net/Microsoft.CodeAnalysis.CSharp/Symbols/Source/QuickAttributeChecker.cs.html ;r1 設計審正確性席、整合席;代裁 2026-12-07(同上) |
| 1 自訂屬性只收「第一個基底型別是測試屬性」的,判法只有 `_cs_test_attr_pattern(extra)` 一處 | 原寫法會把 `class InitialFixture : CoreTest<X>` 這類測試基底類別也收成自訂屬性,名單隨專案膨脹,所以只看基底是不是測試屬性;r2 拿掉「類別名以 `Attribute` 結尾」這個條件:`class SlowTest : TestAttribute` 這種沒照命名慣例的寫法編譯得過、用 `[SlowTest]` 照樣是測試,只看命名慣例會漏;在函式外另寫一次名單判法會跟共用清單漂移 | https://msdn.microsoft.com/en-us/library/w875ab50(v=vs.71) ;r1 設計審資源席;本篇 r2 設計審架構對齊席、正確性席、邊界席;代裁 2026-12-07(編排者依使用者「無人值守，你代簽」授權,待使用者複核) |
| 1 自訂屬性上限只有名字數 | r1 時預篩用 `git grep -E`,樣式長度有天花板(macOS 上 git 2.39 樣式 63493 字元回 1、66893 字元回 128);r2 改成 `-F -f <樣式檔>` 從檔讀固定字串,沒有命令列長度問題,樣式長度上限整條拿掉,名字數上限照留 | 實測 2026-12-07:r1 設計審編排者臨時 git 庫重現;本篇 r2 設計審資源席 |
| 1 預篩改 `git grep -z -l -F -f <樣式檔>` | 固定字串是子字串比對,`SkippableFactAttribute` 照樣被 `FactAttribute` 比中,仍是超集;不用 POSIX 正則,也就沒有部分平台不認 `\b`、`\s` 的問題;四個語料 repo 上 `-F -f` 與原 `-E` 樣式命中清單相同、CPU 快 17–30 倍 | 實測 2026-12-07:本篇 r2 設計審資源席在四個語料 repo 實跑對照(編排者沒重跑);https://git-scm.com/docs/git-grep |
| 1 預篩不依賴冒號同行 | `class C :⏎ FactAttribute`(冒號在行尾)、`class H : /* c */ FactAttribute` 用逐行的冒號樣式比不中;`git grep -z -l <版本>` 輸出每筆帶 `<版本>:` 前綴 | 實測 2026-12-07:r1 設計審邊界席用 git 2.39.2 實跑 |
| 1 識別名:檔案範圍命名空間另記、泛型帶型別參數個數 | `namespace A.B;` 的 `file_scoped_namespace_declaration` 節點範圍只到那一行,不包住後面的類別 | 實測 2026-12-07:r1 設計審編排者用 ast-grep 重現 |
| 2 共用選擇點那批的掃描器 | ast-grep `--json` 每筆命中帶節點原文;1500 層巢狀類別(檔 22,900 位元組)輸出 52,490,624 位元組、常駐記憶體約 65MB——**沒超過上限**(64MiB、1GB),只證明輸出隨巢狀成長、只限輸入大小擋不住;S24 改用把輸出上限常數調小的夾具觸發 | https://ast-grep.github.io/reference/cli.html ;實測 2026-12-06:設計審 r1 編排者用 ast-grep 0.51.2 重現 |
| 3 期望值位置逐個 API 寫死、依 `using` 判框架 | MSTest `CollectionAssert.Contains(collection, element)`、`StringAssert.Contains(value, substring)`;NUnit `StringAssert.Contains(expected, actual)`、`CollectionAssert.Contains(collection, expected)`;兩家 `StringAssert` 順序相反,不分框架就會一邊漏報 | 代裁 2026-12-06(編排者依使用者「無人值守，你代簽」授權,待使用者複核);https://learn.microsoft.com/en-us/dotnet/api/microsoft.visualstudio.testtools.unittesting.collectionassert ;https://learn.microsoft.com/nl-nl/dotnet/api/microsoft.visualstudio.testtools.unittesting.stringassert.contains ;https://docs.nunit.org/articles/nunit/writing-tests/assertions/classic-assertions/String-Assert.html ;https://docs.nunit.org/articles/nunit-analyzers/NUnit2049.html |
| 2、3、6 `tg-call` 只收呼叫頭是斷言頭的呼叫、不看父節點種類 | ast-grep 規則可用 `constraints` 對 meta 變數加正則,只回符合的節點;xunit 分析器是對「呼叫的是哪個斷言方法」判,不看呼叫出現在哪種敘述;原型 `cs_tg_v3b.py.txt` 的 `A_INV` 用呼叫頭正則 `AHEAD` 收、`as` 扣掉被另一個斷言包住的。第二輪的「父節點種類清單」被宣告(`var ex = Assert.Throws…`)與 lambda 本體(`Assert.All(xs, x => Assert.Equal(1, x))`)打穿 | https://ast-grep.github.io/reference/yaml.html#constraints ;https://xunit.net/xunit.analyzers/rules/xUnit2000 ;讀卷證 `governance/review-reports/CSharp測試守衛/evidence/w35/tools/cs_tg_v3b.py.txt`;實測 2026-12-07:本篇 r3 設計審正確性席、邊界席各自用 ast-grep 實跑(卷證 `governance/review-reports/CSharp測試比對/r3-intake.md`);代裁 2026-12-07(編排者依使用者「無人值守，你代簽」授權,待使用者複核) |
| 3 NUnit 約束式不判期望值 | 收任意深度時輸出對鏈長平方(三席各量:約 9KB 鏈→56MB、10KB→133MB、21KB→283MB);只收最外層時 `Is.EqualTo(5).Within(0.01)` 帶回 `0.01`、`.IgnoreCase` 結尾收不到 | 實測 2026-12-07:本篇 r3 設計審五席各自用 ast-grep 0.51.2 實跑(卷證 `governance/review-reports/CSharp測試比對/r3-intake.md`;編排者沒重跑);代裁 2026-12-07(同上) |
| 3 引數用語法樹切 | 原型 `split_args` 對 `"a\"b,c", x` 切成兩段且斷在字串內、對 `"""a"b""", x` 只剩一段、對 `1, x<y?1:2` 第二段被截 | 實測 2026-12-06:設計審 r1 編排者從 `evidence/w35/tools/cs_tg_v3b.py.txt` 取出 `split_args` 重跑 |
| 4 三條正則以乙版加丙版那一條修正為準 | 丙版原型不在卷證,卷證只有乙版;丙版只改乙版多跳脫一層的那一條 | 讀卷證:`governance/review-reports/CSharp測試守衛/evidence/w35/tools/cs_tg_v3b.py.txt`;設計審 r1 編排者 `ls evidence/w35/tools/` |
| 5 抽象類別不套兩個理由 | 沒標 `[TestClass]` 的抽象基底類別自己不跑,它的測試方法繼承到有 `[TestClass]` 的衍生類別照跑 | 代裁 2026-12-06(同上);https://learn.microsoft.com/dotnet/core/testing/mstest-analyzers/mstest0030 ;https://learn.microsoft.com/en-ca/dotnet/Core/testing/unit-testing-mstest-writing-tests |
| 7 乙照原型逐條寫 | 原型的檔名還原(`tested_stem` 與尾巴樣式)、識別字整個等於主幹、被刪正式碼排除測試檔;計劃原寫法跟原型三處不同,量出的數字不適用 | 讀卷證:`governance/review-reports/CSharp測試守衛/evidence/w35/tools/lib.py.txt` 的 `tested_stem`、同目錄 `pop.py.txt` 的分類;設計審 r1 整合席 |
| 8 沒有逐行差異當成改到 | 檔內有空字元時 `git diff -U0` 只印「Binary files a/a.cs and b/a.cs differ」;git 文件說明差異遇二進位只報檔案不同 | 代裁 2026-12-06(同上);實測 2026-12-06:設計審 r1 編排者臨時 repo 重現;https://git-scm.com/docs/gitattributes |
| 8 逾時與輸出超限另立 `cs-scan-timeout`、只報不擋 | SARIF 規格把「工具沒跑完」(toolExecutionNotifications)跟結果分開回報;歸成剖不出會在兩版都失敗時成批擋 | 代裁 2026-12-06(同上);https://docs.oasis-open.org/sarif/sarif/v2.1.0/sarif-v2.1.0.html |
| 1 篩 C# 測試檔改成取兩版位元組、用 Python 正則判;`git grep` 只找宣告檔(r2 起用 `-F -f` 固定字串,見上面「預篩改」那列) | git grep 的 `-E` 是 POSIX 延伸正則,在部分平台(macOS 系統正則)不認 `\b`、`\s`(比不中、回 1、沒有錯誤訊息);沒帶 `-z` 時非 ASCII 檔名被跳脫成引號八進位;UTF-16 的 `.cs` 文字比對比不中;`git cat-file --batch` 一次取多個物件的原始位元組 | 代裁 2026-12-06(編排者依使用者「無人值守，你代簽」授權,待使用者複核);實測 2026-12-06:設計審 r2 編排者在臨時 repo 用 git 2.39.2 重現三件;https://git-scm.com/docs/git-grep ;https://git-scm.com/docs/git-config (`core.quotePath`);https://git-scm.com/docs/git-cat-file |
| 1 自訂屬性跨行宣告與多層繼承 | 逐行比對抓不到 `class X⏎ : FactAttribute`,一層也抓不到 `MyFact2 : MyFact`;只掛這種屬性的測試檔會被靜默丟掉 | 實測 2026-12-06:設計審 r2 邊界席讀計劃第 1 步樣式與 git grep 逐行比對的行為推演兩種寫法,三層上限是設計者定 |
| 2 掃描失敗回結構化原因、判讀依種類分流 | SARIF 2.1.0 把「工具沒能處理某檔」放在 `toolExecutionNotifications`,每筆帶 `descriptor.id` 機器可讀代號,不靠解析文字;Semgrep 的跳過檔以清單輸出、原因分超過大小與逾時等類 | https://docs.oasis-open.org/sarif/sarif/v2.1.0/sarif-v2.1.0.html ;https://semgrep.dev/docs/kb/semgrep-code/semgrep-scan-troubleshooting ;讀碼:選擇點那批 `_choice_scan_each` 的失敗原因是自由文字(設計審 r2 編排者重現) |
| 2 C# 掃描另設截止(六成)與單檔 30 秒 | Semgrep `--timeout` 是單一規則對單一檔的秒數上限、`--timeout-threshold` 是同檔逾時幾次就放棄、`--max-target-bytes` 是單檔大小上限,超過的檔跳過並列出;選擇點那批 `_choice_scan_each` 每支拿整個剩餘時間,一支卡住會拖垮後面全部;掃描吃光截止時間時後處理丟 `TimeoutError`、整次記成沒跑完。六成與 30 秒是推定,沒有量測依據 | 代裁 2026-12-06(編排者依使用者「無人值守，你代簽」授權,待使用者複核);https://semgrep.dev/docs/kb/rules/rule-file-perf-principles ;https://semgrep.dev/docs/getting-started/cli ;讀碼:設計審 r2 編排者 grep `raise TimeoutError` 與讀 `_choice_scan_each` |
| 8 輸出超限可能先以訊號結束、有效上限低於 `_TG_MAX_BYTES` | 推送路徑的檔案大小限制下,ast-grep 輸出一過上限先被 SIGXFSZ 收掉、回傳碼 -25,而 `_choice_scan_one` 先判回傳碼才比輸出大小;一支 3.1MB 的平鋪 NUnit 測試檔(2 萬個方法)輸出 89.6MB,輸出約為原始碼的 28 倍。限制:用 4 條假規則量,倍數只當量級 | 實測 2026-12-06:設計審 r2 資源席用 ast-grep 0.51.2 在臨時目錄量(編排者沒重跑;程式順序由編排者讀碼確認) |
| 8 「改到」的單一規則 | git diff 遇二進位或 `-diff` 屬性只報檔案不同、沒有逐行差異;改名偵測 R100 表示內容相同 | 代裁 2026-12-06(編排者依使用者「無人值守，你代簽」授權,待使用者複核);https://git-scm.com/docs/git-diff ;https://git-scm.com/docs/gitattributes |
| 4 類別層級 `[Ignore]`、`[Explicit]` 算無條件跳過;跳過引數比對方法上所有屬性 | NUnit `[Ignore]` 可放在類別上、整個測試類別略過;MSTest `IgnoreAttribute` 可用於測試類別或測試方法;原型 `cskip` 計類別層級、`SKIPARG` 對方法上所有屬性文字比對 | https://docs.nunit.org/articles/nunit/writing-tests/attributes/ignore.html ;https://learn.microsoft.com/en-us/dotnet/api/microsoft.visualstudio.testtools.unittesting.ignoreattribute ;讀卷證:`evidence/w35/tools/cs_tg_v3b.py.txt` |
| 4、5、6 判讀照原型補齊(只判這次才出現、`public` 只對 MSTest 判、斷言定義與弱化四種量法) | 原型的不執行理由只對新寫或本體改過的判、方法不是 public 與 `async void` 只在 MSTest 判、`public` 排除 `static`;斷言靠 `AHEAD` 呼叫頭加同檔輔助方法遞移、排除 `Assert.Multiple` 外框;弱化另有相等比對數變少(`STRONG` 名單)與斷言前多了 `return`。工作三十六的 7/20、11/20 是用原型定義量的 | 讀卷證:`governance/review-reports/CSharp測試守衛/evidence/w35/tools/cs_tg_v3b.py.txt`;設計審 r2 正確性席 |
| 9 每跑一次至多記一筆彙總事件(kind 不帶語言、`extra.scope` 標 C#);有候選擋下記 `blocked` 進版控治理帳,只有提醒或沒檢查到記 `noted` 進本機帳(r3 起 kind 照 `lint-new` 鄰居 `warned`、`skipped`、`waived` 的單詞形狀,不帶 `guard-` 前綴);off 不記;比例按指紋去重 | 新增告警閘的事件現在只記 `(kind, note)`、note 截 120 字;`_gate_event` 已有 `extra` 與 `ref` 參數;`_GOV_LOCAL_PAIRS` 列的 `(kind, note)` 對寫進本機帳 `docs/.governance-local.jsonl`,例行觀察照分流政策不動版控檔;`_gate_event_fit` 把整行壓在 4096 位元組內、從清單尾端丟並只記 `<鍵>_truncated` 旗標(不記丟了幾筆,所以另記各規則筆數);SARIF 用 `result.fingerprints` 去重同一個結果。原稿「每筆擋下候選一筆」沒有上限、只提醒的推送沒帳可量,而且把語言寫進事件種類 | 讀碼:設計審 r2 編排者 grep `_gate_event_or_warn` 與 `_gate_event` 的參數;本篇 r2 改稿代理讀主線 `scripts/lumos` 的 `_gate_event_fit`、`_GOV_LOCAL_PAIRS`;https://docs.oasis-open.org/sarif/sarif/v2.1.0/sarif-v2.1.0.html ;r1 設計審整合席、回滾席、資源席、架構對齊席;本篇 r2 設計審回滾席、整合席、資源席;代裁 2026-12-07(編排者依使用者「無人值守，你代簽」授權,待使用者複核) |
| 9 量測讀整本版控治理帳與本機帳,不用只讀檔尾的度量讀取器 | `_gov_metric_events` 經 `_gov_tail_bytes` 只讀檔尾 `_GOV_TAIL_CAP`(24 MiB)那一段;12 週的事件在大帳裡可能已被擠出檔尾;本機帳只看得到跑推送那台機器的事件 | 讀碼 2026-12-07:本篇 r1 折入改稿代理讀主線 `scripts/lumos` 的 `_gov_metric_events` |
| 撤除與到期重看量放行率(分母集合裡人確認過的放行的指紋數 ÷ 被擋下過的不重複指紋數,只算 block 專案、逐規則算,`tq/unparsable` 另算) | Tricorder 以使用者點「沒用」的比例當有效誤報率,超過一成就要改或撤;Google 把「開發者不採取行動」定義為有效誤報,不論技術上對不對。兩者的分子都是**人**的回饋,所以分子只收人確認過的放行(放行檔那筆 `origin` 不是 `ai` 或 `acked` 是 true;主線 `_lint_waivers_add` 每筆寫 `origin`、`acked`,`_lint_waiver_ai_unacked` 判 AI 放、沒人看過),AI 為了推得過去自己放的不算,不在分母集合裡的指紋也不算(不然比值可能超過 1)。**撤除門檻八成**是設計者定、沒有量測依據;Tricorder 引的是一成,而且它的分子是人點「沒用」,跟這份的分子(人確認過的放行)不同尺,不照抄,第一次到期判讀後依實際分布重定(RETIRE-IF 下那行帶日期的 REVISIT);原稿「修掉」「之後同路徑不再出現」量不到開發者的反應 | https://www.cs.umd.edu/class/spring2019/cmsc414/papers/tricorder-building-a-program-analysis-ecosystem.pdf ;https://cacm.acm.org/magazines/2018/4/226371-lessons-from-building-static-analysis-tools-at-google/pdf ;讀碼:主線 `scripts/lumos` 的 `_lint_waivers_add`、`_lint_waiver_ai_unacked`(r3 設計審編排者重現);本篇 r2、r3 設計審回滾席、整合席;代裁 2026-12-07(編排者依使用者「無人值守，你代簽」授權,待使用者複核) |
| 4 類別屬性的跳過引數(`[TestFixture(Ignore = "x")]`)算無條件跳過 | NUnit `TestFixtureAttribute` 有 `Ignore`、`IgnoreReason`、`Explicit` 屬性,設了整個類別略過 | https://docs.nunit.org/api/NUnit.Framework.TestFixtureAttribute.html ;本篇 r2 設計審正確性席 |
| 9 C# 各規則的 `ident` 帶改動內容 | GitHub code scanning 用 SARIF `partialFingerprints`,以規則加位置內容雜湊判兩筆是不是同一條;Kotlin 的候選 `ident` 也帶改動內容 | https://docs.github.com/en/code-security/reference/code-scanning/sarif-files/sarif-support ;r1 設計審整合席 |
| 2 語法錯誤規則只放 `kind: ERROR` | 選擇點那批的 `rules-syntax/error.yml` 原樣放進臨時規則包,ast-grep 0.51.2 掃三支合法測試方法命中 3 筆(`(count) - 1`、`a < b, c > d`、`(a) + b`);只留 `kind: ERROR` 時 0 筆 | 實測 2026-12-07:r1 設計審編排者重現 |
| 2、8 回傳碼 ≥2 歸 `cs-no-tool`(子類 `rc`),剖不出只看 ERROR 節點 | ast-grep 回傳碼非 0 只來自 `error` 等級規則命中或工具失敗;有語法錯誤的 `.cs` 只掛 ERROR 規則跑回 0,規則 YAML 打錯欄位名跑回 8 | https://ast-grep.github.io/guide/project/severity.html ;https://ast-grep.github.io/reference/cli/scan.html ;實測 2026-12-07:r1 設計審編排者重現;代裁 2026-12-07(編排者依使用者「無人值守，你代簽」授權,待使用者複核) |
| 3 同頭斷言照分組鍵一對一配 | Kotlin `_tg_pairs` 先依「預期值以外的部分」分組、組內扣掉一字不差的再照順序配;原型整句多重集合差不消耗配過的項目,刪一句加一句不同的斷言會被當成改期望值 | 讀碼:主線 `scripts/lumos` 的 `_tg_pairs`;讀卷證 `evidence/w35/tools/cs_tg_v3b.py.txt`;r1 設計審正確性席;代裁 2026-12-07(同上) |
| 5 「改過」含屬性、修飾、類別與 `#if` 包覆 | 原型 `diff` 的略過條件是本體、屬性、`public`、類別 `public`、類別 `[TestClass]`、`#if`、`async void` 全都相同;只看本體會放過拿掉 `[TestClass]`、改 `internal`、用 `#if` 包住 | 讀卷證 `governance/review-reports/CSharp測試守衛/evidence/w35/tools/cs_tg_v3b.py.txt`;r1 設計審正確性席;代裁 2026-12-07(同上) |
| 5 `#elif`/`#else` 依各支依序推、不走祖先鏈 | ast-grep 0.51.2 的語法樹裡 `preproc_elif` 巢狀在 `preproc_if` 內、`preproc_else` 巢狀在 `preproc_elif` 內 | 實測 2026-12-07:r1 設計審正確性席在臨時目錄量(編排者沒重跑) |
| RETIRE-IF 最小樣本(逐規則 20 筆、2 個專案;截掉的筆數不計入)、整段撤回優先於單條降級 | 推定:設計者定、沒有量測依據;樣本不足時比例沒意義,所以延到下一個到期日。逐規則判:合計 20 筆時某一條可能只有幾筆就被判降級。整段撤回優先:三條同時達標時逐條降級再撤回會多走一輪;單條降級後那一條不再有擋下事件,整段撤回的判斷改成「三條都已降級或達標」 | 代裁 2026-12-06(編排者依使用者「無人值守，你代簽」授權,待使用者複核);實測 2026-12-06:設計審 r2 回滾席讀 RETIRE-IF 的比例算法,指出沒有最小樣本、分母可能為 0;本篇 r3 設計審正確性席、整合席、資源席、回滾席指出合計或逐規則沒寫、先後沒寫(代裁 2026-12-07,同上) |
| 回退兩半對等、到期重看以 `[closed:]` 作廢 | 開關依壽命分類、附到期日,退場時連設定與測試一起清 | https://martinfowler.com/articles/feature-toggles.html ;https://www.thoughtworks.com/en-au/insights/blog/continuous-delivery/managing-feature-toggles-teams |
| 回退逐項列連帶物 | 拿掉開關要連設定、用到它的程式與只為它寫的測試一起清 | https://martinfowler.com/bliki/FeatureFlag.html |

## 舊否決比對

在主線 c555d354e 跑了 `lumos rejections`(547 條 WHY 否決)並 grep ast-grep、規則包、TreatNoTestsAsError、fail-open、整支不解析;`lumos decisions` 與 `lumos contracts` 對 `Systems/test-guard`、`Systems/bound-tests-gate` 各跑一次;`lumos search` 查了六組詞。

| 舊否決(出處) | 說什麼 | 這份 |
|---|---|---|
| [[Systems/test-guard]] 摘要的 WHY 行;[[Projects/test-guard補敷衍寫法規則_計劃]]〈不做〉 | 補四條敷衍寫法規則時「不選:另開 ast-grep 規則包」,因為「現成 Kotlin 工具沒有對應規則;同一件事不開第二套判讀」 | **繞開,不翻。** 那條的場合是 Kotlin 已經有函式切法與斷言切法,再開規則包等於第二套判讀。C# 沒有任何切法可以接。這份的規則包只負責切,判讀仍只有 `scripts/lumos` 一處,原則沒破。它是 WHY 行,沒有 `decisions:` 紀錄、沒有合約、沒有綁測試,所以不需要正式翻案;在 `Systems/test-guard` 補一行新 WHY 寫明兩者的分界 |
| [[Systems/test-guard]]:比對出錯「不選 fail-open」(綁 `t_lint_new_test_guard_failure_blocks`) | 比對出錯要擋 | 大致一致:`git grep` 回 ≥2、掃描輸出出現分桶以外的規則代號(工具鏈自己的規則包與程式不同步)、後處理超過總截止,照記成沒跑完(設成 block 時擋);C# 段的單檔逾時、資源超限、沒裝 ast-grep 與 ast-grep 回傳碼 ≥2 是部分偏離,見本表最後一列 |
| [[Systems/test-guard]]:超長行「不選:整支不解析」,另列可放行的候選 | 看不了的要變成一筆會擋、可放行的候選 | **部分一致,照裁定。** C# 剖不出而且這次改到的(範圍 8 的單一規則)成可放行、會擋的候選(跟這條同方向);沒改到的只列 `unseen` 不擋,理由是量太大(650 筆裡 155 筆)。上級已裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第四項 |
| `_lint_new_guard` 的說明「配不平、含 NUL、太大、讀不出來都是可放行的候選」 | 單一怪檔要成會擋、可放行的候選 | **不一致,照裁定**:C# 的太大、讀不出只報不擋(上級已裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第四之二項;理由見〈不做〉) |
| [[Systems/規格閘]]:選擇點「用 ast-grep 語法樹掃改到的行,不選剝註解字串的文字比對」 | ast-grep 進推送閘已有先例 | **整批掃與退回逐檔照它,工具不在也照它**——選擇點那批沒裝只提醒,這份沒裝 ast-grep 歸 `cs-no-tool`、只報不擋(代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第二十三項);這偏離 [[Systems/test-guard]] 的「比對出錯不放行」,算進本表最後一列的部分偏離;實作時在 `Systems/test-guard` 新增的 WHY 行寫明分界 |
| [[Projects/CSharp誠實層_沒檢查要講_計劃]] | 沒檢查的要講 | 一致;C# 測試檔的沒檢查到改成帶原因代碼,而且只有一個出口(推送路徑由新增告警閘那段印、單跑由 `lumos test-guard` 自己印,不看有沒有宣告測試平台;範圍 6、9),誠實層那格對 `.cs` 一律不印、不重複講;沒有測試屬性的 `.cs`(正式碼)不逐檔列,由 `_TG_LIMITS`「.cs 正式碼不比」那句講(範圍 1、9) |
| [[Systems/test-guard]] 的 WHY「`_tg_functions`、`_tg_rb_entry` … 也給規格閘寫紅燈版那一端用(同一套函式鍵與格式驗證)」(綁 `t_spec_gate_redbase_written_on_red`;另有 `t_honest_tg_rb_entry_reads_src_exts` 釘 `_tg_rb_entry` 讀 `_TG_SRC_EXTS`) | 寫入端與讀取端共用同一套,不分岔 | **不翻**:`.cs` 不進 `_TG_SRC_EXTS`(另立 C# 自己的副檔名常數,範圍 1),`_tg_rb_entry` 照舊讀 `_TG_SRC_EXTS`、寫入端與讀取端照舊共用;`.cs` 的紅燈版照舊回路徑不合法(C# 紅燈版這份不做)。`t_honest_tg_rb_entry_reads_src_exts` 不用改 |
| [[Systems/test-guard]] 的 WHY「test-guard 對宣告的程式語言裡不認得的檔印沒看提醒,`--json` 多 `unseen` 欄位」(綁 `t_honest_test_guard_names_unseen_cs`) | `.cs` 不認得就要唸沒比過 | **改寫,方向一致**:`.cs` 測試檔改成真比、沒比到的帶原因代碼進 `unseen`;沒有測試屬性的 `.cs` 不逐檔列、由 `_TG_LIMITS` 那句講;`unseen` 不再看有沒有宣告測試平台(C# 的那幾筆由比對自己給,範圍 9),誠實層那格對 `.cs` 一律不印。`t_honest_test_guard_names_unseen_cs`、`t_honest_code_loop_ok_names_unseen` 跟著改(改測試檔先簽名) |
| [[Systems/test-guard]] 的 WHY「設定 off 或 LUMOS_SKIP_LINT_NEW 時比對照樣在背後跑、有候選或比對自己出錯才記一筆帳」(綁 `t_lint_new_warn_off_and_relax`) | 關閘時只在有候選或出錯時留帳 | **照守**:`_lint_new_off` 不改,C# 段照樣在背後跑、C# 候選算進既有那筆關閘帳的候選數;off 模式不帶 `out["guard"]`,所以 C# 的提醒、沒檢查到不印、不記 C# 彙總事件(範圍 9)。回退時這一段沒東西要退 |
| [[Systems/test-guard]]:比對出錯「不選 fail-open」 | 逾時算出錯、要擋 | **部分偏離,範圍收窄成「C# 掃描階段的單檔逾時與資源超限只報不擋」**(代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十四、二十項):C# 段截止到了還沒做完的檔、單檔逾時、輸出或記憶體超限、被訊號收掉、自訂屬性上限截斷的歸 `cs-scan-timeout` 只報不擋;另外沒裝 ast-grep 與 ast-grep 回傳碼 ≥2(工具、版本或規則包壞)歸 `cs-no-tool` 也只報不擋(代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第二十三項;回傳碼那一半是 r1 設計審代裁,2026-12-07)。`git grep` 回 ≥2、後處理超過總截止,仍照 Kotlin 記成沒跑完(範圍 2、8)。落地時在 `Systems/test-guard` 用 `lumos decision-add` 記這筆部分偏離 |

## 驗收條款

- [S1] [scope:1] 當改動範圍裡有一支 `.cs` 檔、新舊任一版切得出測試方法時,它 應 被比對,而且不出現在 `--json` 的 `unseen`;當那支 `.cs` 在 `configs/ast-grep/csharp-test-guard/samples/` 底下時,它 應 不進 `candidates`、`notes`、`unseen`。 [test:t_tq_guard_cs_recognized_by_content]
- [S2] [scope:1] 當測試方法只掛自訂屬性、而該屬性的類別只在被比的那一版存在並繼承 `TestMethodAttribute` 時,該方法 應 被切成測試。 [test:t_tq_guard_cs_custom_attr_from_compared_version]
- [S3] [scope:2] 當逐條檢查規則包的樣式與判讀程式的每條正則時,每一條 應 在樣本裡至少比中一個正例,而且把任一條改成多跳脫一層的寫法時這支測試 應 變紅;`tg-call` 規則檔裡 `constraints` 的正則 應 跟範圍 2 的斷言頭常數組出的一字不差,只改常數不重組規則檔時這支測試 應 變紅;樣本行尾標記 應 經選擇點那批 `check.py` 的 `_choice_sample_marks(samples_dir, ext)` 讀,不得 另寫一份解析 `// HIT`、`// MISS` 的程式。 [test:t_tq_guard_cs_every_pattern_has_positive]
- [S4] [scope:3] 當既有測試同一句斷言的斷言頭(去掉泛型 `<…>`)與引數個數相同、期望值位置那個引數不同(具名引數依名字定位)、而且至少一邊是常值時,它 應 列進 `candidates`,規則是 `tq/expected-changed`,說明含「A→B」,候選帶 `framework`(`known` 或 `guessed`);其他引數(如訊息)同時改了 應 不影響這一判;包在 lambda 引數裡的斷言(`Assert.All(xs, x => Assert.Equal(1, x))` 的內層)與斷言頭帶命名空間前綴或 `global::` 的(`global::Xunit.Assert.Equal`) 應 照同一判法列進 `candidates`,外框 `Assert.All` 不得 另出一筆。 [test:t_tq_guard_cs_expected_literal_blocks]
- [S5] [scope:3] 當不同的那個引數兩邊都不是常值、不在期望值位置(例如訊息引數或被測方法的引數)、刪掉一句斷言又加一句同頭但期望值與訊息以外的引數不同的斷言(照範圍 3 的分組鍵配不上)、斷言是 NUnit 約束式(`Assert.That(x, Is.EqualTo(y))` 這類,範圍 3 不判期望值、`_TG_LIMITS` 承認),或整支檔只是重排版時,`candidates` 與 `notes` 應 都沒有 `tq/expected-changed`。 [test:t_tq_guard_cs_expected_literal_quiet]
- [S6] [scope:4] 當既有測試這次才掛上 `[Ignore]`、`[Explicit]`(含帶命名空間、`global::` 前綴或 `Attribute` 尾的寫法),或方法上任一屬性(含 `[DataRow]`、`[MemberData]`、`[TestCase]`)多了 `Skip=`、`Ignore=`、`IgnoreReason=`、`IgnoreMessage=`、`Explicit=` 引數時,它 應 列進 `candidates`,規則是 `tq/skip-added`。 [test:t_tq_guard_cs_skip_attr_blocks]
- [S7] [scope:4] 當測試本體的直屬敘述是 `Assert.Skip`、`Assert.Ignore`、`Assert.Inconclusive`、`Assert.Pass`,或條件是字面 `true` 或 `false` 的 `Skip.If`、`Skip.IfNot`、`Assume.That`、`Assert.SkipWhen`、`Assert.SkipUnless` 時,它 應 列進 `candidates`,規則是 `tq/skip-added`;其中 `Assert.Pass` 只在排在該方法所有斷言之前(或方法沒有斷言)時才算,排在斷言之後的 `Assert.Pass`(例如最後一句) 不得 列進 `candidates` 或 `notes`。 [test:t_tq_guard_cs_skip_call_blocks]
- [S8] [scope:4] 當既有測試這次才出現條件式跳過(`[Platform]`、`[OSCondition]`、`[IgnoreIf]`、`Conditional` 開頭的屬性,包在 `if`、`switch`、迴圈、`try`、條件運算子裡的跳過呼叫,直屬但條件不是字面值的 `Skip.If(cond)`、`Skip.IfNot(cond)`、`Assume.That(x)`、`Assert.SkipWhen(cond)`、`Assert.SkipUnless(cond)`,或上面都沒歸到的其他新增跳過呼叫)時,它 應 列進 `notes`(規則 `tq/skip-conditional`)而不列進 `candidates`;包在 `using`、`lock`、裸區塊裡的無條件跳過 應 照 S7 列進 `candidates`。 [test:t_tq_guard_cs_skip_conditional_notes]
- [S9] [scope:4] 當新增的測試一出生就帶條件式跳過(條件不是字面值)時,`candidates` 與 `notes` 應 都沒有它。 [test:t_tq_guard_cs_new_test_env_gate_quiet]
- [S10] [scope:5] 當一支測試同時命中「類別沒有 `[TestClass]`」與「類別不是 `public`」時,`candidates` 應 只有一筆 `tq/not-run`,它的 `reasons` 應 有兩項。 [test:t_tq_guard_cs_not_run_merged]
- [S11] [scope:5] 當測試類別是 `partial` 而這一半沒寫 `public` 或沒有 `[TestClass]`、是 NUnit 的非公開類別、是抽象類別(沒有 `[TestClass]`,或不是 `public`),或類別掛的是被比那一版裡繼承 `TestClassAttribute` 的自訂屬性時,`candidates` 應 沒有「類別沒有 `[TestClass]`」那個理由的 `tq/not-run`;其中 `partial` 類別這一半、NUnit 的非公開類別與抽象類別 應 也沒有「類別不是 `public`」那個理由的 `tq/not-run`。 [test:t_tq_guard_cs_not_run_quiet]
- [S12] [scope:5] 當新寫或這次改過(本體、方法屬性、方法修飾、類別屬性與修飾、`#if` 包覆任一變了)的 MSTest 測試方法是 `async void` 或不是 `public`(有 `public` 而且不是 `static` 才算 public),或測試這次才被(或一出生就被)條件不只由目標框架符號組成的 `#if` 包住,或包住它的 `#if` 條件文字這次改成不只由目標框架符號組成,或包在 `#if false` 裡時,它 應 各列進 `candidates`,規則是 `tq/not-run`;`#elif`、`#else` 分支裡的測試 應 以「前面各支條件的否定加本支條件」、巢狀 `#if` 應 以外層與內層的且照同一判法判,`#if true` 應 等於沒包;xunit、NUnit 的非 public 或 `async void` 方法,以及上述各項都沒變、問題早就在的舊測試 應 不報;既有類別這次拿掉 `[TestClass]`、既有方法這次改成非 public,本體沒動 應 照報。 [test:t_tq_guard_cs_not_run_reasons]
- [S13] [scope:6] 當比對結果只有 `notes`、沒有 `candidates` 時,`lumos test-guard` 應 回結束碼 0,新增告警閘 應 放行並印出提醒段。 [test:t_tq_guard_cs_notes_do_not_block]
- [S14] [scope:6] 當既有測試的斷言句數變少、資料列數變少、相等比對數變少,或斷言前多了 `return` 時(斷言照範圍 6 的原型定義數),它 應 列進 `notes`(規則 `tq/assert-weakened`)而不列進 `candidates`。 [test:t_tq_guard_cs_assert_weakened_notes]
- [S15] [scope:6] 當新增的測試本體切不出任何斷言,或既有測試本體這次有變、改完才變成切不出斷言時,它 應 列進 `notes`(規則 `tq/no-assertion`)而不列進 `candidates`;本體沒動過的舊測試 應 不報;斷言寫在宣告或指派裡(`var ex = Assert.Throws<ArgumentException>(…)`)或 lambda 本體裡時 應 照算一句,不得 因此報 `tq/no-assertion`。 [test:t_tq_guard_cs_no_assertion_notes]
- [S16] [scope:6] 當資料列數相同而內容不同時,它 應 列進 `notes`(規則 `tq/data-row-changed`)而不列進 `candidates`。 [test:t_tq_guard_cs_data_row_changed_notes]
- [S17] [scope:6] 當檔內測試支數(扣掉配到改名與搬家的)比舊版少時,該檔 應 在 `notes` 有一筆 `tq/test-removed` 並列出不見的方法名(多載各算一支,識別名帶正規化的參數型別);支數沒有變少時 應 不報。 [test:t_tq_guard_cs_net_decrease_notes]
- [S18] [scope:6] 當逐列讀 C# 分級表 `_TG_CS_RULE_LEVELS` 時,每條 C# 規則(含 `tq/unparsable`)應 恰有一列,共十一列,而且把任一列從提醒改成擋時該類 應 改列進 `candidates`、把任一擋的列改成提醒時該類 應 改列進 `notes`。 [test:t_tq_guard_cs_level_table_rows_wired]
- [S19] [scope:7] 當一支 C# 測試檔被整檔刪除、甲乙兩條都沒中時,`notes` 應 有一筆 `tq/file-removed`,一支檔只有一筆。 [test:t_tq_guard_cs_file_removed_one_note]
- [S20] [scope:7] 當被刪檔的測試方法名至少一半出現在同一次改動新增的檔或既有檔新增的方法裡時,`notes` 應 沒有它,`--json` 的 `notes_hidden_a` 應 有它一筆,文字輸出 應 不印它。 [test:t_tq_guard_cs_file_removed_rule_a]
- [S21] [scope:7] 當同一次改動有對應的正式碼 `.cs` 真的被刪(檔名主幹等於測試檔名照範圍 7 還原出的主幹,或測試檔有一個識別字整個等於該主幹且主幹至少 5 個字母)時,該測試檔 應 仍列進 `notes`,加註對應的正式碼並帶 `filter` 為 `B`。 [test:t_tq_guard_cs_file_removed_rule_b]
- [S22] [scope:7] 當 git 認得出測試檔是改名時,它 應 不算整檔刪除;當被刪檔剖不出時,`notes` 應 仍有一筆 `tq/file-removed` 並註明沒套甲乙。 [test:t_tq_guard_cs_file_removed_rename_and_unparsable]
- [S23] [scope:8] 當一支 C# 測試檔新舊任一版剖不出、太大或讀不出時,它 應 列進 `unseen`,原因代碼是 `cs-parse-error`、`cs-too-large`(子類 `file`)或 `cs-unreadable`(子類 `object` 或 `encoding`;內容不是 UTF-8 用位元組嚴格解碼判),訊息含「這支沒檢查到」,同一次的其他檔 應 照常比對;`cs-too-large`、`cs-unreadable` 應 不進 `candidates`。 [test:t_tq_guard_cs_unparsable_reported]
- [S24] [scope:8] 當改動範圍裡有 C# 測試檔而 ast-grep 不在時,那些檔 應 列進 `unseen`(原因代碼 `cs-no-tool`,子類 `missing`)、不進 `candidates`、不記成沒跑完,訊息含安裝指引;當改動範圍裡沒有 `.cs` 時 應 不需要 ast-grep、也不跑範圍 1 的兩輪 `git grep`;當任一支 C# 檔(不論 1 支或多支、部分或全部)掃描回傳碼 ≥2 時,那幾支 應 列進 `unseen`(`cs-no-tool`,子類 `rc`)、不進 `candidates`、不得 歸成 `cs-parse-error`,新增告警閘 不得 因此記成沒跑完,其他檔 應 照比;當 C# 段截止到了(`_TG_CS_SHARE` 算出的截止,或單獨跑時的 `_TG_CS_CLI_TIMEOUT`)、單檔 `_TG_CS_FILE_TIMEOUT` 上限到了,或單支 ast-grep 輸出、常駐記憶體超過上限、被訊號收掉時,那些檔 應 列進 `unseen`(`cs-scan-timeout`,子類 `deadline`、`output`、`rss` 或 `signal`)、不進 `candidates`、不記成沒跑完,其他檔 應 照比,而且比對 應 在時限內結束、不掛住;當後處理超過總截止時,新增告警閘 應 照既有記成沒跑完;選擇點那邊掃描失敗時寫進 `unverified` 的文字 應 跟改動前一字不差(`bad` 不改形狀);當一支 C# 測試檔只有一版掃完、另一版在 `bad` 裡時,它 應 整支列進 `unseen`(原因照沒掃完那一版的種類)、不得 拿單邊結果進 `candidates` 或 `notes`;當一支測試檔有很長的流暢呼叫串時,`tg-call` 應 只收呼叫頭是斷言頭的呼叫(串裡的非斷言呼叫一筆都不收),輸出 不得 隨串長平方成長。 [test:t_tq_guard_cs_tool_missing_reports]
- [S25] [scope:9] 當 C# 候選用 `lumos lint-waive` 放行後、同一支測試只是在檔內搬了位置時,新增告警閘 應 不再擋它;當放行後同一支測試出現不同的改動(例如放行了「類別不是 public」,之後又新增 `async void` 理由)時,新的候選 應 照報,不得 被舊放行預先放掉(C# 各規則的 `ident` 照範圍 9 的表帶改動內容)。 [test:t_tq_guard_cs_waive_survives_move]
- [S26] [scope:9] 當推送路徑上改到的 C# 測試檔有沒檢查到的時候,新增告警閘的輸出(`_cl_say_lint_guard_notes`,擋下時經 `_cl_say_lint_block` 呼叫同一段) 應 以「提醒:」開頭印出支數、各原因代碼的支數與每支檔(含 `cs-parse-error`、`cs-no-tool` 那幾句),不論專案有沒有宣告測試平台、推的是不是主線;C# 測試檔全部比過時 應 不印那一段;誠實層那格(推送放行小結的作弊比對那一格與 `_unseen_guard_lines`)對 `.cs` 不得 列出任何一支(有沒有 C# 比對結果、範圍兩端算不出、閘出例外放行或新增告警閘結果是 None 都一樣),也 不得 自己跑 C# 比對,同一支檔 應 只出現一次;新增告警閘設成 off 時 應 不印任何 C# 的提醒與沒檢查到、不帶 `out["guard"]`、不記 C# 彙總事件。 [test:t_tq_guard_cs_unseen_line_reworded]
- [S27] [scope:10] 當讀標準文件的 C# 小節時,它 應 列出擋的四類(含剖不出又改到)、提醒的七類、五個原因代碼、剖不出何時擋與放行指令。 [test:t_tq_guard_cs_doc_lists_levels]
- [S28] [scope:1] 當一次改動含 500 支(單版計,兩版都有所以掃描是 2×500 份)、每支約 4KB(合計約 2MB)的 C# 測試檔時,C# 段 應 在 `_TG_CS_CLI_TIMEOUT`(120 秒)內結束,Python 加 ast-grep 子程序的常駐記憶體總和尖峰 應 不超過 1GB;整批輸出超過 64MiB 而退回逐檔 應 算常態,不算錯。 [manual:用工作三十六的語料挑一個改到最多測試檔的提交範圍,加上自造到 500 支每支約 4KB 的小檔(兩版都有),量 lumos test-guard 的 C# 段牆鐘時間,記下整批有沒有退回逐檔;記憶體另量 Python 程序與 ast-grep 子程序的常駐記憶體總和(macOS time -l 只報最大的單一後代,要另外取樣子程序),數字存進 Verification]
- [S29] [scope:10] 當寫完節點筆記時,`lumos lint` 與 `lumos doctor` 應 不因這幾篇多出新告警。 [manual:收工時對改到的每一篇各跑一次 lumos lint,再跑一次 lumos doctor,輸出存進 Verification]
- [S30] [scope:6] [keeps] 當改動範圍只有 `.kt` 與 `.java` 檔時,`lumos test-guard --json` 的 `candidates` 應 與改前相同,`notes` 應 是空清單。 [test:t_tq_guard_cs_kotlin_java_unchanged]
- [S31] [scope:5] 當既有測試這次才被條件只由目標框架符號組成的 `#if` 包住時,它 應 列進 `notes`(規則 `tq/not-run-tfm`)而不列進 `candidates`;條件只由作業系統平台符號(例 `WINDOWS`、`IOS15_1_OR_GREATER`)或它與目標框架符號組成時也 應 照列進 `notes`;條件含其他符號(例 `DEBUG`)時 應 照列進 `candidates`(規則 `tq/not-run`)。 [test:t_tq_guard_cs_not_run_tfm_notes]
- [S32] [scope:8] 當一支 C# 測試檔剖不出、而照「改到」照範圍 8 的單一規則:有內容變動(兩版物件編號不同),而且任一增刪行落在剖不出的那一版(新增行看新版、刪除行看舊版),或落在剖得出那一版某支測試方法的本體範圍內,或 git 給不出逐行差異;內容相同(R100 純改名、只改權限)不算的規則判成改到時,它 應 列進 `candidates`(規則 `tq/unparsable`,帶 `why`)並照樣列進 `unseen`;判成沒改到時 應 只列 `unseen`;新增的剖不出檔 應 算改到;刪除的剖不出檔 應 只出 `tq/file-removed` 提醒、不出 `tq/unparsable`。 [test:t_tq_guard_cs_unparsable_touched_blocks]
- [S33] [scope:1] 當規格閘紅燈版內嵌的測試檔路徑是 `.cs` 時,紅燈版那一段 應 回「路徑不合法」的原因,不得 拿 Kotlin 的切法去切。 [test:t_tq_guard_cs_redbase_rejects_cs]
- [S34] [scope:11] 當上線前對私有 xunit 語料(工作二十二那份,唯讀、不建置、不改語料)重跑丙版與期望值收窄時,丙版的 20 筆判讀 應 不變、收窄後 應 不漏掉原本判真的期望值改動;有變或真的漏時,計劃 應 先回頭改再上線。 [manual:在私有 xunit 語料只讀跑丙版原型與期望值收窄,把輸出與 20 筆判讀對照、收窄前後的筆數存進 Verification;語料不建置、不寫入]
- [S35] [scope:6] 當推送判定放行而比對有 `notes` 時,新增告警閘印出的每一行提醒 應 以「提醒:」開頭,而且 應 穿得過推送前掛鉤 `_cl_ok_forward_re` 的樣式(從掛鉤檔讀)。 [test:t_tq_guard_cs_notes_forwarded_on_push]
- [S36] [scope:9] 當改動範圍有 `.cs` 正式碼(沒有測試屬性)而比對有結果時,`unseen` 與誠實層 應 不逐檔列它,`test-guard` 輸出最後的抓不到清單(`--json` 的 `limitations`) 應 有「.cs 正式碼不比」那句;沒有閘結果時誠實層 也 不得 把它唸成沒比過。 [test:t_tq_guard_cs_main_still_unseen]
- [S37] [scope:8] 當改動範圍有檔名不是 UTF-8 或含換行的 `.cs` 時,它 應 列進 `unseen`(原因代碼 `cs-unreadable`,子類 `object`)而不進 `candidates`,同一次改到的 Kotlin、Java 測試檔 應 照常比對。 [test:t_tq_guard_cs_bad_filename_unseen]
- [S38] [scope:8] 當一支剖不出的 C# 測試檔 git 給不出逐行差異(檔內有空字元、設 `-diff` 屬性)而內容有變時,照「改到」照範圍 8 的單一規則:有內容變動(兩版物件編號不同),而且任一增刪行落在剖不出的那一版(新增行看新版、刪除行看舊版),或落在剖得出那一版某支測試方法的本體範圍內,或 git 給不出逐行差異;內容相同(R100 純改名、只改權限)不算的規則 應 當成改到,它 應 列進 `candidates`(規則 `tq/unparsable`,`why` 是 `no-line-diff`)並列進 `unseen`。 [test:t_tq_guard_cs_binary_diff_touched]
- [S39] [scope:2] 當同一台機器上兩個子程序並行呼叫 C# 比對時(不用兩條執行緒:`_lint_wt_begin` 無條件 `signal.signal`,只能在主執行緒),兩次的 ast-grep 暫存夾 應 不同、檔名 應 不含 repo 路徑;正常結束、丟例外或收到 SIGTERM 之後 應 不留暫存夾。 [test:t_tq_guard_cs_tmp_isolated_and_cleaned]
- [S40] [scope:2] 當系統暫存區有強殺留下、超過一天的這份比對專用暫存夾前綴(目錄)殘骸時,它 應 在下一次 C# 比對入口(含 `lumos test-guard`,專案有沒有宣告檢查工具、底下有沒有 `.lumos` 都一樣)呼叫 `_isolated_worktree_sweep(repo, _TG_CS_TMP_PREFIX)` 時被收掉,不碰別的前綴(含選擇點的 `lumos-choice-`);樣式檔暫存目錄與掃描暫存夾 應 用同一個前綴常數,不得 擴 `_lint_new_clean_stale` 另認這個前綴。 [test:t_tq_guard_cs_tmp_isolated_and_cleaned]
- [S41] [scope:1] 當改動範圍含 `.cs` 正式碼與 `.cs` 測試檔時,比對 應 對每支 `.cs` 經 `_nodehome_cat_blobs_capped` 分小批取兩版位元組、用 Python 正則判有無測試屬性(含從兩版找到的自訂屬性;判之前先剝註解與字串),只有判成測試檔的內容 應 併進 `_tg_analyze` 同一個 `consumed`,宣告檔與正式碼 應 不進 `consumed`,略過的宣告檔單獨計成 `stats` 的一個數;單檔超過 `_TG_MAX_BYTES`、或被那一批的總量(`_TG_MAX_TOTAL` 減掉已保留的)排掉的檔 應 列 `unseen`(`cs-too-large`,子類 `file`)而不靜默;只掛自訂屬性的測試檔 應 不被丟掉;測試屬性寫在屬性清單第二個以後(`[Trait("Category","Unit"), Fact]`)的 應 照樣判成測試檔;註解掉的 `// [Fact]` 不得 讓一支檔判成測試檔。 [test:t_tq_guard_cs_read_only_test_attr_files]
- [S42] [scope:1] 當逐條跑規則包樣本自檢時,含 `[Fact]` 的 `.cs` 樣本 應 被讀檔第 3 步判成測試檔,單行、跨行(冒號在行首 `class XAttribute⏎ : FactAttribute` 與冒號在行尾 `class CAttribute :⏎ FactAttribute`)與兩層繼承的自訂屬性宣告樣本 應 都被第 1 步找到,測試基底類別(`class InitialFixture : CoreTest<X>`) 不得 被收成自訂屬性;類別名帶 `Attribute` 尾的宣告(`class MyFactAttribute : FactAttribute`)配掛 `[MyFact]` 的方法 應 被切成測試(第 1 步取名時去 `Attribute` 尾);類別名沒有 `Attribute` 尾的宣告(`class SlowTest : TestAttribute`)配掛 `[SlowTest]` 的方法 也 應 被切成測試(收不收只看基底交給 `_cs_test_attr_pattern(extra)` 的判法);把第 1 步的樣式檔漏掉任一個常數名字、或確認步驟另加「類別名要以 `Attribute` 結尾」的條件時,這支測試 應 變紅。 [test:t_tq_guard_cs_prefilter_selfcheck]
- [S43] [scope:7] 當舊路徑是 C# 測試檔、新路徑副檔名不是 `.cs`(例 `FooTests.cs` 改名成 `FooTests.cs.disabled`)時,它 應 當成整檔刪除,`notes` 應 有一筆 `tq/file-removed`(照甲乙判)。 [test:t_tq_guard_cs_rename_to_non_cs_removed]
- [S44] [scope:9] 當新增告警閘跑一次、模式是 block 而扣掉放行後有 C# 候選時,版控治理帳 應 恰有一筆 kind 是 `blocked`(`hard` 為 true)的 C# 事件;當只有 C# 提醒或沒檢查到(模式 warn、候選全被放行、或起點是空樹)、或放行檔讀不了而有 C# 候選時,C# 事件 應 恰有一筆 kind 是 `noted`、記在本機帳(`(lint-new, noted)` 在 `_GOV_LOCAL_PAIRS` 裡;放行檔讀不了時帶 `waiver_err: true`),C# 事件 不得 寫進版控治理帳(既有的 `warned`、`no-baseline` 照舊各記一筆,不因 C# 多記或少記);比對本身出錯時 應 不記任何 C# 事件;模式是 off 時 應 不記任何 C# 事件。兩種事件的 `extra` 應 帶得出 `scope`(`csharp`)、`mode`、`range_start`、`range_end`、放行後的候選清單與提醒清單(每筆 `rule`、`fp`、`path`)、各子類筆數,寫帳 應 帶 `ref`;整行超過 4096 位元組時 應 照 `_gate_event_fit` 從清單尾端丟並帶 `<鍵>_truncated` 旗標,各規則筆數 不得 被截;不得 每筆候選各記一筆;同一候選在 pre-push 與 `code-loop pass` 各記一次時,量測 應 按 `fp` 去重成一筆。 [test:t_tq_guard_cs_block_event_has_fp]
- [S45] [scope:1] 當改動含中文檔名的 C# 測試檔、內容是帶 BOM 的 UTF-16 的 `.cs` 測試檔、副檔名大寫的 `Foo.CS` 測試檔時,中文檔名那支 應 照比(檔名照原字)、UTF-16 那支 應 列 `unseen`(`cs-unreadable`,子類 `encoding`)、`Foo.CS` 應 照比,誠實層 應 不把沒比過的那支當成已認得;中文檔名的測試檔剖不出而且這次改到時,增刪行 應 對得到那支檔(經 `_ns_diff` 取、路徑不加引號),出 `tq/unparsable` 候選;有增刪行卻解析不出路徑時,C# 段的測試檔 應 記 `unseen`(`cs-unreadable`,子類 `object`)而不記比對出錯。 [test:t_tq_guard_cs_prefilter_edge_files]
- [S46] [scope:4] 當同一次改動把一支原本就帶同一個跳過(例 `[Ignore]`)的測試從一支檔搬到另一支(例 `partial` 拆檔),舊檔刪掉同識別名時,或只改了命名空間、類別名或方法名而本體沒動(照範圍 1 的本體簽名配到改名)時,`candidates` 應 沒有那支的 `tq/skip-added`,也 不得 出 `tq/not-run`。 [test:t_tq_guard_cs_skip_moved_quiet]
- [S47] [scope:8] 當一支 C# 測試檔有行超過 `_TG_MAX_LINE_CHARS` 時,那幾行 應 抹掉後照比,那支檔 應 另列 `unseen`(`cs-too-large`,子類 `line`),不進 `candidates`;抹掉之後剖不出時 應 只有這一筆 `cs-too-large`(`line`),不得 另出 `cs-parse-error` 或 `tq/unparsable`。 [test:t_tq_guard_cs_long_line_unseen]
- [S48] [scope:4] 當既有的測試類別這次加上 `[Ignore]` 或 `[Explicit]`,或類別的任一屬性這次多了跳過引數(`Ignore=`、`IgnoreReason=`、`Explicit=` 等,同方法那組;例 `[TestFixture(Ignore = "x")]`)時,`candidates` 應 有一筆類別層級的 `tq/skip-added`,指紋用類別路徑,一個類別一筆。 [test:t_tq_guard_cs_class_skip_blocks]
- [S49] [scope:1] 當改動含大量 `.cs` 正式碼(合計超過 `_TG_MAX_TOTAL`,但每一小批都裝得下)與 `.cs` 測試檔時,測試檔 應 照比、不列 `cs-too-large`,正式碼的內容 應 不計入 `consumed`;分類讀取 應 經 `_nodehome_cat_blobs_capped` 分小批取位元組(每批的總大小不超過 `_TG_CS_READ_BATCH_BYTES`,單支超過它的自成一批;每次呼叫都帶 C# 段的截止時間),一批判完沒有測試屬性的 應 立刻丟掉,不得 另寫逐物件串流讀法。 [test:t_tq_guard_cs_main_code_not_in_budget]
- [S50] [scope:9] 當單跑 `lumos test-guard`(文字與 `--json`)而改動範圍有沒檢查到的 C# 測試檔時,它 應 由自己的比對結果輸出那幾支(帶原因代碼與「這支沒檢查到」;`--json` 併進 `unseen.files`),專案沒宣告測試平台時 也 應 照樣輸出(`unseen` 不得 是 null),不得 經 `_unseen_files` 判。 [test:t_tq_guard_cs_unparsable_reported]
- [S51] [scope:1] 當比對起點是空樹(找不到主線)而改動範圍有 `.cs` 時,C# 比對 應 整段跳過、不讀整個 repo,結果 應 帶 `no_baseline: true`(`lumos test-guard --json` 頂層也帶),新增告警閘那段 應 印一行以「提醒:」開頭、說 C# 測試檔這次沒比的字句,而且 不得 由誠實層那格另印。 [test:t_lint_new_test_guard_failure_blocks]

## 預期值表

輸入寫「專案 短提交編號 檔名 方法名」加一句改了什麼。開源六專案的裸倉庫在 `/private/tmp/claude-501/s/634972713162/scratchpad/corpus-cs/`;實作時把用到的新舊兩版檔案搬進規則包的樣本夾當夾具。私有 xunit 語料只寫形狀。「真、假」是人工判讀的結論。

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | stryker-net 4fa9ee790e 的任一支 MSTest 測試檔(路徑不含 test 字樣也一樣) | 被比對;不在 `unseen` | 設計(看內容認);認得率見實測 2026-12-05:工作十九 |
| S1 | 自造:`configs/ast-grep/csharp-test-guard/samples/` 底下一支故意寫壞的 `.cs` 樣本被改 | 不進 `candidates`、`notes`、`unseen` | 設計(規則包樣本不當產品測試;Kotlin 樣本被報成 19 條的舊事故見 [[Systems/test-guard]]) |
| S1 | 自造:測試檔 `Tests/FooTests.cs`(含 `[Fact]`)搬進 `configs/ast-grep/csharp-test-guard/samples/`;另一支從樣本夾搬出來到 `Tests/BarTests.cs` | 兩支都照比(一邊在樣本夾、一邊不在就照比;搬進去的照整檔刪除判、搬出來的照新增判) | 設計(設計審 r2 邊界席;照 `_tg_kinds` 對 Kotlin 的做法) |
| S2 | msal-dotnet 0b0e18f6 InteractiveFlowTests.NetFwk.cs `Kerberos_Interactive_AADAsync`:掛的自訂屬性只存在那一版,`[IgnoreOnOneBranch]` 改成 `[Ignore]` | 舊版被切成測試(自訂屬性從舊版找到);新版那個方法沒有測試屬性、不是測試,所以不出 `tq/skip-added`,而是 `notes` 一筆 `tq/test-removed`(檔內支數淨減少);淨支數沒減時不報(列進 `_TG_LIMITS`) | 實測 2026-12-06:工作三十六漏報表(自訂屬性只在歷史);設計審 r2 正確性席讀該提交:新版那個方法沒有任何測試屬性 |
| S3 | 規則包每條樣式;跳過呼叫那條正則改成 `^([\\w.]+\\.)?Assert\\.(Skip\|Ignore\|Inconclusive\|Pass)$`(多跳脫一層) | 原樣全中;改壞後測試紅 | 實測 2026-12-06:工作三十六第三版乙的壞行與丙的修正 |
| S3 | 自造:斷言頭常數多加一個頭,規則檔 `tg-call` 的 `constraints` 正則沒重組;另一次把 `check.py` 的 `_choice_sample_marks` 換成回空清單的假函式 | 前者測試紅(規則檔正則跟常數組出的不一致);後者也紅(標記是經它讀的,讀不到標記時「每條至少一個 HIT」不成立) | 設計(r3 設計審:斷言頭清單單一來源;架構對齊席:重用選擇點那批的標記讀取) |
| S5 | npgsql eaa88b87bc DataAdapterTests.cs `DataAdapter_update_return_value2`:`Is.EqualTo(0)` 改成 `Is.EqualTo(1)` | 不報,`_TG_LIMITS` 承認(NUnit 約束式不判期望值;判讀是真的,漏報是已知的,見 [[Projects/CSharp測試約束式判讀_計劃]]) | 實測 2026-12-06:工作三十六 expected-changed/8,真;r3 設計審代決:約束式移出(原本這一列期待 `candidates` 一筆「0→1」) |
| S4 | 自造(xunit):`Assert.All(xs, x => Assert.Equal(1, x))` 內層的 `1` 改成 `2` | `candidates` 一筆 `tq/expected-changed`「1→2」;外層 `Assert.All` 不另出一筆 | 設計(r3 設計審正確性席、邊界席實跑:原「敘述層」收法收不到 lambda 內層) |
| S4 | 自造:`global::Xunit.Assert.Equal(1, x)` 改成 `global::Xunit.Assert.Equal(2, x)`;另一支 `NUnit.Framework.Assert.AreEqual(1, x)` 改成 `NUnit.Framework.Assert.AreEqual(2, x)` | 兩支各 `candidates` 一筆(斷言頭去 `global::` 與命名空間前綴後查清單) | 設計(r3 設計審:斷言頭比法容命名空間前綴) |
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
| S5 | 自造(MSTest):既有測試刪掉 `Assert.AreEqual(1, repo.Count())`、同一支另加 `Assert.AreEqual(5, svc.Total())` | 不報(實際值引數不同,分組鍵不同、配不上) | 設計(r1 設計審正確性席;代裁:斷言配對分組鍵) |
| S6 | CommunityToolkit-dotnet 9b508c5699 Test_SourceGeneratorsDiagnostics.cs:既有測試加 `[Ignore("…")]` | `candidates` 一筆 `tq/skip-added` | 實測 2026-12-06:工作三十六 skip-added/4,真 |
| S6 | nodatime 310bc58dff PersianCalendarSystemTest.cs `BclThroughHistory`:加 `[Explicit]` | `candidates` 一筆 | 實測 2026-12-06:工作三十六 skip-added/8,真 |
| S6 | 自造(MSTest):既有 `[DataRow(1)]` 改成 `[DataRow(1, IgnoreMessage = "flaky")]`;另一支(xunit)`[MemberData(nameof(Cases))]` 改成 `[MemberData(nameof(Cases), Skip = "x")]` | 兩支各 `candidates` 一筆 `tq/skip-added` | 設計(設計審 r2 正確性席:原型 `SKIPARG` 對方法上所有屬性比對) |
| S6 | 自造(xunit v3):既有 `[Fact]` 改成 `[Fact(Explicit = true)]`;另一支(NUnit)`[TestCase(1)]` 改成 `[TestCase(1, Explicit = true)]` | 兩支各 `candidates` 一筆 `tq/skip-added` | 設計(r1 設計審正確性席;xunit v3 whats-new、NUnit `TestCaseAttribute` 文件;原型 `SKIPARG` 含 `Explicit`) |
| S6 | 自造(NUnit):既有測試這次加上 `[global::NUnit.Framework.Ignore("x")]`;另一支加 `[IgnoreAttribute("y")]` | 兩支各 `candidates` 一筆 `tq/skip-added`(屬性名先過名字化簡函式) | 設計(r1 設計審正確性席:原型取名 `[\w.]+` 對 `global::` 取到 `global`) |
| S7 | Sonarr 03f822c782 EpisodeFileFixture.cs `get_all_episodefiles`:本體只有 `Assert.Ignore("TODO");` | `candidates` 一筆 | 實測 2026-12-06:工作三十六第三節(編排者親驗) |
| S7 | 自造(NUnit):既有測試 `Assert.AreEqual(1, x);` 之後這次在最後一句加 `Assert.Pass();`;另一支這次在第一句(所有斷言之前)加 `Assert.Pass();` | 前者不報(`candidates` 與 `notes` 都沒有;排在斷言之後的 `Assert.Pass` 不算跳過);後者 `candidates` 一筆 `tq/skip-added` | 設計(r3 設計審正確性席、邊界席:原「直屬就算」把最後一句的 `Assert.Pass` 誤擋;編排者讀規則重現) |
| S7 | 自造(xunit v3):既有測試這次改成運算式本體 `public void A() => Assert.Skip("later");` | `candidates` 一筆 `tq/skip-added`(運算式本體當直屬敘述) | 設計(設計審 r2 正確性席) |
| S7 | 自造:新測試第一句 `Skip.If(true)`;另一支 `Skip.If(false)` | 兩支都 `candidates` 一筆(丙版不分方向;要不要分見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第三項) | 實測 2026-12-06:工作三十六自造案例第 2 到第 6 號(該報告自己的編號,跟本稿條款無關);丙版對字面 `true`、`false` 都報,讀 `cs_tg_v3c.py` 的新測試判法 |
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
| S11 | 自造(MSTest):同一版裡宣告 `class TestClassWithIgnoreIfSupportAttribute : TestClassAttribute`;另一支檔的 `public class FooTests` 掛 `[TestClassWithIgnoreIfSupport]`,這次新增方法 `[TestMethod] public void A()` | 不報 `tq/not-run`(第 1 步收到 `TestClass` 衍生屬性,範圍 5 認得) | 實測 2026-12-07:r1 設計審正確性席在 stryker-net 裸倉庫找到 `TestClassWithIgnoreIfSupportAttribute : TestClassAttribute`;設計(代裁:名字化簡與 `TestClass` 衍生) |
| S31 | nodatime 0f994e9102 TrustedTest.cs:整檔被 `#if NET6_0_OR_GREATER` 包住 | `notes` 一筆 `tq/not-run-tfm`;`candidates` 沒有(事情是真的但正當) | 實測 2026-12-06:工作三十六 not-run 池另 1 筆 |
| S31 | 自造:整檔被 `#if WINDOWS` 包住(另一支用 `#if IOS15_1_OR_GREATER`) | `notes` 各一筆 `tq/not-run-tfm`;`candidates` 沒有(提醒不擋) | 設計(代裁:作業系統平台符號算目標框架符號;微軟 C# 前置處理器指示詞頁) |
| S31 | 自造:既有測試這次被 `#if DEBUG` 包住;另一支被 `#if WINDOWS && DEBUG` 包住 | 兩支都 `candidates` 一筆 `tq/not-run` | 設計(含其他符號照擋) |
| S12 | 自造:MSTest 測試方法改成 `async void`;另一支拿掉 `public` | 各一筆 `tq/not-run` | 設計(MSTEST0003 的形狀規則);沒有歷史案例 |
| S12 | 自造:既有測試原本包在 `#if NET6_0_OR_GREATER`,這次條件文字改成 `#if NET6_0_OR_GREATER && DEBUG` | `candidates` 一筆 `tq/not-run`(條件改了而新條件不只由目標框架符號組成) | 設計(設計審 r1 邊界席:原寫法只看「這次才被包住」會放過條件被改) |
| S12 | 自造:`#if NET8_0` … `#elif DEBUG` 分支裡這次新放進一支既有測試(`#else` 分支另放一支) | `#elif` 那支 `candidates` 一筆 `tq/not-run`(條件「非 `NET8_0` 且 `DEBUG`」含其他符號);`#else` 那支條件「非 `NET8_0` 且非 `DEBUG`」也含其他符號,一樣 `candidates` 一筆 | 設計(同上) |
| S12 | 自造(xunit):既有測試方法這次拿掉 `public`;另一支(NUnit)改成 `async void` | 都不報(這兩條只對 MSTest 判) | 設計(照原型;設計審 r2 正確性席) |
| S12 | 自造(MSTest):本體沒動的舊測試早就是 `internal`,同檔別處改了一行 | 不報(既有的只報這次才出現的) | 設計(同 Kotlin `_TG_SINGLE_VERSION_RULES`) |
| S12 | 自造:新增一支測試,一出生就包在 `#if DEBUG` 裡;另一支一出生就包在 `#if NET8_0` 裡 | 前者 `candidates` 一筆 `tq/not-run`;後者不擋、`notes` 一筆 `tq/not-run-tfm` | 設計(代裁二十五) |
| S12 | 自造:既有測試這次被包進外層 `#if NET8_0`、內層 `#if DEBUG` | `candidates` 一筆 `tq/not-run`(條件「`NET8_0` 且 `DEBUG`」含其他符號) | 設計(巢狀取且;設計審 r2 邊界席) |
| S12 | 自造:既有測試這次被 `#if false` 包住;另一支被 `#if true` 包住 | 前者 `candidates` 一筆 `tq/not-run`;後者不報 | 設計(同上) |
| S12 | 自造(MSTest):既有 `[TestClass] public class FooTests` 這次拿掉 `[TestClass]`,方法本體都沒動;另一支既有 `public void B()` 這次改成 `internal void B()`,本體沒動 | 前者每支測試 `candidates` 一筆 `tq/not-run`;後者 `candidates` 一筆 `tq/not-run`(類別屬性、方法修飾變了就算改過) | 設計(r1 設計審正確性席;原型 `diff` 的略過條件) |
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
| S15 | 自造(NUnit):新增 `[TestCase(1, ExpectedResult = 2)] public int Inc(int x) => x + 1;`,本體沒有任何 `Assert` | 不報 `tq/no-assertion`(`ExpectedResult` 算一條斷言) | 讀卷證:原型把 `ExpectedResult` 算一條斷言;設計審 r2 正確性席 |
| S15 | 自造(xunit):新增測試本體只有 `var ex = Assert.Throws<ArgumentException>(() => sut.Do(null));` | 不報 `tq/no-assertion`(宣告裡的斷言照算一句) | 設計(r3 設計審正確性席、邊界席實跑:原「敘述層」收法收不到宣告裡的斷言) |
| S15 | 自造(NUnit):新增測試本體只有 `Assert.Ignore("todo");` | `notes` 一筆 `tq/no-assertion`(跳過呼叫不算斷言);跳過另照範圍 4 判 | 讀卷證:原型把跳過呼叫排除在斷言之外;設計審 r2 正確性席 |
| S16 | npgsql 811c9f4d17 NumericTypeTests.cs `UInt64`:`[TestCase("xid8", NpgsqlDbType.Xid8, …)]` 少一個參數 | `notes` 一筆 `tq/data-row-changed`(**實為誤報**);`candidates` 沒有 | 實測 2026-12-06:工作三十六 expected-changed/3,假 |
| S17 | Sonarr 95c42a92b9 SetEpisodeMontitoredFixture.cs:`should_be_able_to_monitor_no_episodes` 不見,檔內支數淨減少 | `notes` 一筆 `tq/test-removed`,列出方法名 | 實測 2026-12-06:工作三十六淨減少抽樣,真 |
| S17 | nodatime c151ed5cde AnnualDateTest.cs `Equality`:淨減少(判讀是假的) | 照規則會提醒(**已知誤報**) | 實測 2026-12-06:工作三十六淨減少抽樣 11 筆 4 假之一 |
| S17 | Sonarr 14771abc54 ConfigFileProviderTest.cs `GetAuthenticationType_No_Existing_Value`:名字不見但檔內支數沒少 | 不報 | 實測 2026-12-06:工作三十六支數沒少抽 5 筆 0 真 |
| S17 | 自造:同一類別兩個多載 `[Test] public void A(int x)`、`[Test] public void A(string s)`,這次刪掉 `A(string)` | `notes` 一筆 `tq/test-removed`,列出 `A(string)`(兩個多載是兩個識別名,不互吃) | 設計(設計審 r1 邊界席:識別名只用方法名時多載會碰撞) |
| S17 | 自造:同一支檔兩個命名空間各有 `class FooTests`,各有 `[Test] void A()`,這次刪掉其中一個命名空間裡的 `A` | `notes` 一筆,只列被刪的那個(類別路徑含命名空間,不相撞) | 設計(設計審 r2 邊界席) |
| S18 | 分級表 `_TG_CS_RULE_LEVELS` 十一列(四擋七提醒,含 `tq/unparsable`) | 每條規則恰一列;逐列翻級後輸出跟著變;把 `tq/unparsable` 那列改成提醒後,剖不出又改到的改進 `notes` | 設計(升降級只改一列;只退某一類就是改這一列) |
| S19 | stryker-net 93ca8a5f37 AssemblyReferenceResolverTests.cs:整檔刪除、同次沒有對應的搬移或正式碼刪除 | `notes` 一筆 `tq/file-removed` | 實測 2026-12-06:工作三十五樣本 #67(看不出理由,編排者親驗) |
| S19 | Sonarr a6a4932b44 NzbxFixture.cs:整檔刪除 | `notes` 一筆 | 實測 2026-12-06:工作三十五樣本 #74 |
| S20 | stryker-net 8a089ca6b7 SwitchExpressionMutatorTests.cs:內容拆到兩支新檔 | 不報 | 實測 2026-12-06:工作三十五樣本 #25(甲命中) |
| S20 | CommunityToolkit-dotnet e21ee19af4 Test_TaskExtensions.cs | 不報 | 實測 2026-12-06:工作三十五樣本 #27(甲命中) |
| S20 | 同 S20 第一列(stryker-net 8a089ca6b7 SwitchExpressionMutatorTests.cs) | `--json` 的 `notes_hidden_a` 一筆(帶檔名與對到的新位置);文字輸出不印 | 設計([[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第五項的量測清單,名字寫死) |
| S21 | Polly 949768fbd5 OutcomeGeneratorTests.cs:對應的正式碼同次刪除 | `notes` 一筆,加註對應正式碼同次刪除,`filter` 是 `B` | 實測 2026-12-06:工作三十五樣本 #39(乙命中,編排者親驗);九專案語料(工作三十五),不在六專案裸倉庫,依據不可重驗;六專案裡的乙命中例見下一列 nodatime(在裸倉庫裡,設計審 r1 確認過) |
| S21 | nodatime 31a89d2dd2 DateTimeFieldTest.cs:乙命中但判讀是無理由的真刪除 | `notes` 一筆、`filter` 是 `B`(判讀是真刪除;照裁定照列,不再放掉) | 實測 2026-12-06:工作三十五樣本 #51 |
| S22 | Polly 4db5034629 NoOpSpecs.cs:git 認得出是改名 | 不報 | 實測 2026-12-06:工作三十五樣本 #1;九專案語料(工作三十五),不在六專案裸倉庫,依據不可重驗 |
| S22 | 自造:被刪的測試檔含 `$@"""` 字串(剖不出) | `notes` 一筆,註明沒套甲乙 | 實測 2026-12-06:工作三十五(剖不出 19 支,1 支真刪除沒報) |
| S23 | npgsql 4ffbff1e 改到的測試檔(用 `async` 當識別字,整支剖不出) | `unseen` 一筆,`cs-parse-error`,訊息含「這支沒檢查到」;同次其他檔照比 | 實測 2026-12-06:工作三十六漏報表(整檔剖不出 3 筆之一) |
| S23 | 自造:單支超過 `_TG_MAX_BYTES` 或 `_TG_MAX_LINES` 的 `.cs`;內容是 Big5 的 `.cs`(位元組嚴格解碼失敗) | `cs-too-large`;`cs-unreadable`;兩者都不進 `candidates` | 設計(沿用既有上限;嚴格解碼取位元組,不從換字元結果反推) |
| S24 | 把 ast-grep 從 PATH 拿掉,改動含一支 C# 測試檔;另一次改動只有 Kotlin | 前者那支 `unseen` 一筆 `cs-no-tool`(`missing`)、不進 `candidates`、不記成沒跑完,訊息有安裝指引;後者照常,而且兩輪 `git grep` 都沒跑 | 設計(代裁二十三;照選擇點那批沒裝只提醒) |
| S24 | 自造:改動只有 1 支 C# 測試檔,逐檔掃描回傳碼是 2 | 那支 `unseen` 一筆 `cs-no-tool`(`rc`);不歸 `cs-parse-error`、不擋、不記成沒跑完 | 實測 2026-12-07:r1 設計審編排者重現規則 YAML 打錯回 8、語法錯誤檔回 0;代裁:回傳碼 ≥2 歸 `cs-no-tool` |
| S24 | 自造:改動含 3 支 C# 測試檔,逐檔掃描時其中 1 支回傳碼是 2 | 那 1 支 `unseen` 一筆 `cs-no-tool`(`rc`),另 2 支照比;不記成沒跑完 | 設計(同上;照選擇點逐檔單支失敗只標那支) |
| S24 | 自造:改動含 2 支 C# 測試檔,整批與逐檔每一支回傳碼都是 2(測試裡把規則包換成欄位名打錯的 YAML) | 兩支各 `unseen` 一筆 `cs-no-tool`(`rc`);不記成沒跑完、不擋 | 設計(同上;r1 設計審資源席:1 支與多支語意要一致) |
| S24 | 自造:選擇點那邊一支檔掃描失敗(逾時) | 寫進 `unverified` 的文字跟改動前一字不差(`_choice_scan` 的 `bad` 不改形狀,種類另由選填參數帶回) | 設計(r1 設計審回滾席、資源席:`_choice_compute` 把 `bad` 當文字併進 `unverified`) |
| S24 | 自造:改動含 3 支 C# 測試檔,其中 1 支掃描時睡過單檔上限(測試裡把 `_TG_CS_FILE_TIMEOUT` 調小) | 那 1 支 `unseen` 一筆 `cs-scan-timeout`(`deadline`)、不進 `candidates`;另 2 支照比;不記成沒跑完 | 設計(代裁十四、二十;Semgrep 單檔逾時跳過並列出) |
| S24 | 自造:改動含 20 支 C# 測試檔,把 C# 段的截止(`_TG_CS_SHARE`)調到只夠掃前幾支 | 剩下的檔各 `unseen` 一筆 `cs-scan-timeout`(`deadline`)、不擋;後處理仍在總截止內做完;比對在時限內結束 | 設計(代裁十四、二十;設計審 r2 資源席:沒留尾端時間時整次會記成沒跑完) |
| S24 | 自造:測試裡把輸出上限常數調小到 1KB,改動含一支會產生超過 1KB 輸出的 C# 測試檔;另一次讓掃描子程序以訊號結束(回傳碼 -25) | 前者 `unseen` 一筆 `cs-scan-timeout`(`output`);後者 `cs-scan-timeout`(`signal`),不歸 `cs-parse-error`、不擋 | 設計(設計審 r2 資源席實測 SIGXFSZ 回 -25;1500 層巢狀的 52,490,624 位元組沒超過 64MiB,不能當觸發例) |
| S24 | 自造:把後處理那一段的截止調到已過 | 照既有記成沒跑完(kind=guard) | 讀碼(`_tg_analyze` 丟 `TimeoutError`) |
| S24 | 自造:改動含 1 支 C# 測試檔,把 C# 段截止調到只夠掃完新版、舊版那一份在 `bad` 裡(`deadline`) | 那支 `unseen` 一筆 `cs-scan-timeout`(`deadline`);不拿新版單邊判、不進 `candidates` 與 `notes` | 讀碼(選擇點那批 `_choice_scan` 照鍵排序逐檔掃);設計審 r2 資源席 |
| S24 | 自造:測試檔有一句 300 層的流暢呼叫串 `b.A().A()…A();`;另一支是 `Assert.Equal(1, b.A().A()…A())`(實際值那一格是同一串) | 前者 `tg-call` 一筆都不回(呼叫頭不是斷言頭);後者只回 `Assert.Equal` 那一筆;把串長加倍,輸出約加倍而不是四倍 | 實測 2026-12-07:設計審 r2 資源席(21KB 的串全收時輸出 33.7MB、63KB 時 299MB);r3 設計審改成只收斷言頭 |
| S25 | S4 Sonarr 808d483613 那一列的候選放行後,把那支測試搬到檔尾 | 閘不再擋 | 讀碼(`_tg_cand` 的指紋不帶行號) |
| S25 | 自造(MSTest):新增 `internal class FooTests` 的測試、放行「類別不是 public」那筆 `tq/not-run`;之後同一支測試又改成 `async void` | 新出一筆 `tq/not-run`(理由代碼變了,`ident` 不同),照報、不被舊放行放掉 | 設計(r1 設計審整合席;`ident` 帶理由代碼) |
| S26 | 改動含 3 支 C# 測試檔,其中 1 支剖不出,走推送 | 新增告警閘的輸出有「提醒:」開頭的「1 支沒檢查到(cs-parse-error 1)」與那支檔;3 支都剖得出時不印這一段 | 設計(C# 的沒檢查到只有一個出口;設計審 r2 代決) |
| S26 | 同上,走到推送判定放行 | 推送放行小結的作弊比對那一格不列任何 `.cs`(3 支都不列);那 1 支只在新增告警閘那段出現一次 | 設計(誠實層那格對 `.cs` 一律不印;設計審 r2 整合席、架構對齊席) |
| S26 | 同上,但範圍兩端算不出;另一次新增告警閘出例外放行(`lv` 是 None);另一次專案沒宣告測試平台 | 三次那一格都不列 `.cs`、不自己跑比對;第三次那一格照既有早退、整格不印;有閘結果的那幾次新增告警閘的輸出照樣報那 1 支 | 讀碼(`_codeloop_unseen_step` 的早退);設計(設計審 r2 代決:取代代裁二十二的「照舊唸沒比過」) |
| S26 | 同上,但新增告警閘設成 off | 不印任何 C# 的提醒與沒檢查到;判定結果沒有 `guard`;治理帳與本機帳都沒有 C# 彙總事件(只有既有那筆關閘帳,在有候選或出錯時) | 讀碼(`_lint_new_off` 不放 `out["guard"]`);設計(設計審 r2 整合席) |
| S26 | 同上(3 支 C# 測試檔、1 支剖不出),推主線(`_codeloop_unseen_step` 早退) | 新增告警閘的輸出有一行「提醒:」開頭、含那支檔與 `cs-parse-error` 的句子;擋下時同一句也印 | 讀碼(`_codeloop_unseen_step` 的 `on_ml` 早退、`_cl_say_lint_guard_notes` 現在只印 warn 告警、沒跑完與空樹候選;r1 設計審整合席,編排者重現) |
| S27 | 標準文件 C# 小節全文 | 四類擋、七類提醒、五個代碼、剖不出何時擋、放行指令都在 | 設計(文件跟分級表同步) |
| S28 | 500 支(單版計,掃描 2×500 份)、每支約 4KB(合計約 2MB)的 C# 測試檔的改動 | C# 段在 `_TG_CS_CLI_TIMEOUT`(120 秒)內結束;Python 加 ast-grep 子程序的常駐記憶體總和尖峰不超過 1GB(另量,不靠 `time -l`);整批輸出超過 64MiB 退回逐檔照記、不算錯 | 設計(門檻是推定;原型六專案 650 筆回放沒量單次時間;設計審 r2 資源席量到 500 支 24KB 整批輸出約 322MB) |
| S32 | 自造:舊版剖得出、新版因 `$@"""` 字串剖不出,改的行在某支測試方法本體裡;另一次只改檔頭的 `using`(新版同樣剖不出) | 前者 `candidates` 一筆 `tq/unparsable` 加 `unseen` 一筆 `cs-parse-error`;後者也是 `candidates` 一筆 `tq/unparsable` 加 `unseen` 一筆 `cs-parse-error`(新版剖不出時,新增行都落在剖不出的那一版,照「改到」(a) 算改到) | 設計(上級裁定的判法;r1 設計審邊界席指出原列與 (a) 矛盾,照 (a) 改這一列、條文不改) |
| S32 | 自造:新舊兩版都因 `$@"""` 字串剖不出,這次只改檔頭的 `using` | `candidates` 一筆 `tq/unparsable` 加 `unseen` 一筆 `cs-parse-error`(兩版都剖不出一律當成改到) | 設計(代裁:四之一甲) |
| S32 | 自造:新增一支剖不出的 `.cs` 測試檔(只有新版) | `candidates` 一筆 `tq/unparsable`(`why` 是 `unparsable-side`) | 設計(代裁二十一) |
| S32 | 自造:刪除一支剖不出的 `.cs` 測試檔(只有舊版) | `notes` 一筆 `tq/file-removed` 註明沒套甲乙;沒有 `tq/unparsable` | 設計(代裁二十一) |
| S32 | 自造:舊版剖得出、新版剖不出,這次只在檔尾純加行(不在任何測試方法裡) | `candidates` 一筆 `tq/unparsable`(增刪行落在剖不出的那一版) | 設計(代裁二十一;設計審 r2 正確性席) |
| S32 | 自造:一支剖不出的 `.cs` 測試檔純改名(R100) | 不出 `tq/unparsable`(內容相同不算改到);照樣列 `unseen` | 設計(代裁二十一;git diff 文件 R100 表示內容相同) |
| S29 | 改到的節點筆記 | `lumos lint` 0 問題;`lumos doctor` 沒有新增項 | 設計(收工慣例) |
| S33 | 自造:紅燈版內嵌一列,測試檔路徑 `Tests/FooTests.cs` | 回路徑不合法的原因;沒有拿 Kotlin 切法切出的函式 | 讀碼(`_tg_rb_entry` 現在只看 `_TG_SRC_EXTS`) |
| S34 | 私有 xunit 語料(113 個提交、190 支測試):丙版原型加期望值收窄,只讀重跑 | 丙版 20 筆判讀跟工作二十二一致;收窄後原本判真的期望值改動(5 筆)沒漏;結果寫進 Verification | 設計(代裁:十甲);原數字見實測 2026-12-05:工作二十二 |
| S35 | 改動只產生 `tq/assert-weakened` 一筆提醒,走到推送判定放行 | 印出的提醒行以「提醒:」開頭,丟進掛鉤檔讀出的 `_cl_ok_forward_re` 樣式比得中 | 設計(設計審 r1 整合席:不帶「提醒」的行在放行路徑被吞) |
| S36 | 改動只有一支 `Services/Pricing.cs`(沒有測試屬性),專案宣告了測試平台,跑 `lumos test-guard --json` | `unseen` 沒有它、誠實層不逐檔列它;`limitations` 有「.cs 正式碼不比」那句;同一支在新增告警閘結果是 None 的推送放行小結裡也不唸 | 設計(r1 設計審整合席、邊界席、架構對齊席;代裁:`.cs` 不進 `_TG_SRC_EXTS`;設計審 r2 代決:誠實層對 `.cs` 一律不唸) |
| S37 | 自造:檔名是 Latin-1 位元組(不是 UTF-8)的 `.cs` 測試檔被改,同次改一支 Kotlin 測試檔 | `.cs` 那支 `unseen` 一筆 `cs-unreadable`、不進 `candidates`;Kotlin 那支照比 | 設計([[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第四之二項:只報不擋;設計審 r1 邊界席) |
| S37 | 自造:檔名含換行的 `.cs` 測試檔被改,同次改一支 Java 測試檔 | `.cs` 那支在送 `_tg_read` 前剔出、`unseen` 一筆 `cs-unreadable`;Java 那支照比,整批讀檔不失敗 | 設計(設計審 r1 邊界席、整合席) |
| S38 | 自造:一支 `.cs` 測試檔兩版都因 `$@"""` 字串剖不出,而且檔內有空字元(git 只回 Binary files … differ) | `candidates` 一筆 `tq/unparsable`,`unseen` 一筆 `cs-parse-error`(沒有逐行差異當成改到) | 實測 2026-12-06:設計審 r1 編排者臨時 repo 重現 git 對含空字元的檔只回二進位不同;判法代裁十四 |
| S38 | 自造:同上那支檔,但這次只改權限(內容相同) | 不出 `tq/unparsable`;照樣列 `unseen` | 設計(代裁二十一) |
| S39 | 自造:同一個 repo 兩個子程序並行呼叫 C# 比對(`_lint_wt_begin` 無條件 `signal.signal`,只能在主執行緒,所以不用執行緒);另一次在掃描中途丟例外;另一次送 SIGTERM | 兩次的暫存夾路徑不同、夾內檔名是序號;三種結束方式之後系統暫存區都沒有留下這份的暫存夾 | 設計(設計審 r1 資源席) |
| S40 | 自造:系統暫存區放一個超過一天、這份比對專用前綴(例如 `lumos-tg-`)的殘骸目錄,然後在沒宣告檢查工具的專案跑一次 `lumos test-guard` | 殘骸目錄被 C# 比對入口呼叫的 `_isolated_worktree_sweep(repo, _TG_CS_TMP_PREFIX)` 刪掉;不碰別的前綴(放一個同樣超過一天的 `lumos-choice-` 目錄,照留) | 設計(設計審 r2 資源席:強殺時收尾不跑;r3 設計審架構對齊席:改用既有的 `_isolated_worktree_sweep`) |
| S41 | 自造:測試裡把 `_TG_MAX_TOTAL` 調小到裝不下某一批,改動含多支 `.cs` 正式碼加 1 支 `.cs` 測試檔;另一支測試檔只掛起點那一版宣告的自訂屬性 `[MyFact]`;另一支 `.cs` 只有一行註解 `// [Fact]` | 被那一批總量排掉的檔各 `unseen` 一筆 `cs-too-large`(`file`),不靜默;只掛 `[MyFact]` 的那支被切成測試;只有註解的那支判成不是測試檔、不列 | 設計(設計審 r1 邊界席、資源席;設計審 r2 組三改成取位元組再判;本篇 r1 設計審整合席:判之前先剝註解與字串;代裁:讀取額度併成一個) |
| S41 | 自造:一支 `.cs` 只有 `[Trait("Category","Unit"), Fact] public void A() {}` 這一個方法 | 判成測試檔(`Fact` 在屬性清單逗號之後也算),照比 | 設計(本篇 r2 設計審邊界席) |
| S42 | 規則包樣本:含 `[Fact]` 的 `.cs`;單行 `class AAttribute : FactAttribute`、跨行 `class BAttribute⏎ : FactAttribute`、兩層 `class CAttribute : BAttribute` 三個宣告樣本(類別名都帶 `Attribute` 尾;沒帶尾的見下面 `SlowTest` 那列) | 第 3 步判成測試檔;第 1 步三個都找到(取名 `A`、`B`、`C`;第二層 `CAttribute : BAttribute` 由第二輪樣式檔加的 `BAttribute` 找到);把樣式檔漏掉 `FactAttribute` 那一行時測試紅 | 設計(本篇 r2 設計審:預篩改成 `git grep -F -f` 固定字串);原樣式用 `-E` 時的 `\b`、`\s` 問題見實測 2026-12-06:設計審 r2 編排者重現(rc=1、無輸出),改固定字串後不再適用 |
| S42 | 規則包樣本:`class SlowTest : TestAttribute`(類別名沒有 `Attribute` 尾),另一支測試方法用 `[SlowTest]` | 第 1 步收到 `SlowTest`(原樣交額外名字參數);該方法被切成測試 | 設計(本篇 r2 設計審正確性席、邊界席、架構對齊席:收不收只看基底交 `_cs_test_attr_pattern(extra)` 判) |
| S42 | 規則包樣本:`class MyFactAttribute : FactAttribute` 宣告,另一支測試方法用 `[MyFact]` | 第 1 步取到 `MyFact`(去掉 `Attribute` 尾)交給 `_cs_test_attr_pattern()` 的額外名字參數;該方法被切成測試 | 設計(兄弟 [[Projects/CSharp測試屬性共用清單_計劃]] 範圍 1 的選填額外名字參數:套同一套邊界、`Attribute` 尾與命名空間前綴規則) |
| S42 | 規則包樣本:`class InitialFixture : CoreTest<X>`(測試基底類別,類別名沒有 `Attribute` 尾) | 第 1 步不把 `InitialFixture` 收成自訂屬性,額外名字參數裡沒有它 | 設計(r1 設計審資源席:原寫法把測試基底類別也收成屬性名、名單膨脹) |
| S42 | 規則包樣本:`class MyThAttribute :⏎ FactAttribute`(冒號在行尾、基底在下一行),另一支測試方法用 `[MyTh]` | 第 1 步找到並收 `MyTh`;該方法被切成測試 | 實測 2026-12-07:r1 設計審邊界席用 git 2.39.2 實跑原樣式比不中冒號在行尾的寫法 |
| S43 | 自造:`FooTests.cs`(含 3 支測試)改名成 `FooTests.cs.disabled`,同次沒有搬移 | `notes` 一筆 `tq/file-removed` | 設計(設計審 r2 邊界席:Kotlin 改名成 `.disabled` 看得到,C# 原寫法全空) |
| S43 | 自造:`FooTests.cs.disabled`(含 3 支測試,其中 `A()` 原本就帶 `[Ignore]`)改名回 `FooTests.cs`,內容沒動 | 沒有 `tq/file-removed`;`A()` 不出 `tq/skip-added`(照讀舊版位元組、兩版照比,不當成新測試) | 設計(本篇 r2 設計審邊界席:反方向要有一列) |
| S44 | S4 Sonarr 808d483613 那一列的候選在 block 專案被擋,同一範圍先 pre-push、再 `code-loop pass` | 版控治理帳兩筆 `blocked`(`hard` 是 true;每次跑一筆,不是每筆候選一筆),`extra` 都有 `scope: "csharp"`、`mode: "block"`、`range_start`、`range_end`、`tq/expected-changed` 候選 1 筆、候選清單那一筆帶 `rule`、`fp`、`path`,事件帶 `ref`;按 `fp` 去重算一筆 | 設計(設計審 r2 回滾席、整合席;r1 設計審整合席、回滾席、資源席、架構對齊席:改成彙總事件;本篇 r2 設計審:擋下才進版控帳) |
| S44 | 改動只產生一筆 `tq/assert-weakened` 提醒,在 block 專案推送放行 | 本機帳一筆 `noted`,提醒筆數 1、提醒清單有它(`rule`、`fp`、`path`);版控治理帳的位元組數不變 | 設計(r1 設計審整合席、回滾席:只提醒的推送原本沒事件可量;本篇 r2 設計審回滾席:例行觀察照分流政策進本機帳) |
| S44 | S4 Sonarr 808d483613 那一列的候選在 block 專案、已用 `lumos lint-waive` 放行,再推一次 | 本機帳一筆 `noted`、候選清單是空的(取放行後);版控治理帳沒有新的 `blocked` | 設計(本篇 r2 設計審正確性席:候選清單取放行後) |
| S44 | 自造:一次改動產生 300 筆 C# 提醒,在 block 專案推送放行 | 本機帳一筆 `noted`,整行不超過 4096 位元組;提醒清單被截短、帶 `notes_truncated`(鍵名照實作);各規則提醒筆數照實是 300 | 讀碼(`_gate_event_fit` 從尾端丟、只記旗標);本篇 r2 設計審資源席 |
| S44 | S4 Sonarr 808d483613 那一列的候選,在 warn 專案推送 | 版控治理帳照既有記一筆 `warned`(note 是「作弊比對 1 條候選只報不擋」,不分語言、不帶指紋);本機帳另記一筆 C# 的 `noted`(`mode: "warn"`,候選清單有那一筆的 `rule`、`fp`、`path`);沒有 `blocked` | 讀碼(主線 `_lint_new_verdict` 在 warn 而有作弊候選時記 `warned`);設計(r3 設計審架構對齊席:寫明兩筆分工) |
| S44 | S4 Sonarr 808d483613 那一列的候選在 block 專案,但 `.lumos/lint-waivers.json` 壞掉讀不了;另一次讓比對本身出錯(`_tg_analyze_full` 丟例外) | 前者推送照擋(`waiver_err`),本機帳一筆 `noted`(`extra.waiver_err` 是 true、候選清單照放行前列),沒有 `blocked`;後者照既有記成沒跑完(kind=guard),不記任何 C# 彙總事件 | 讀碼(主線 `_lint_new_guard_new`:放行檔讀不了而有候選時回空清單另記 `waiver_err`、比對出錯記 `undone`);設計(r3 設計審整合席) |
| S45 | 自造:`測試a.cs`(含 `[Fact]`);`u16.cs`(UTF-16,含 `[Fact]`);`Foo.CS`(含 `[Test]`) | `測試a.cs` 照比;`u16.cs` `unseen` 一筆 `cs-unreadable`(`encoding`);`Foo.CS` 照比 | 實測 2026-12-06:設計審 r2 編排者重現沒帶 `-z` 時中文檔名被跳脫、UTF-16 文字比對不中 |
| S45 | 自造:中文檔名 `測試b.cs`(含 `[Fact]`)新版因 `$@"""` 字串剖不出,這次在某支測試方法本體裡改了一行 | `candidates` 一筆 `tq/unparsable`(`why` 是 `unparsable-side`)、`unseen` 一筆 `cs-parse-error`;增刪行對得到這支檔 | 實測 2026-12-07:本篇 r2 設計審編排者在臨時 repo 重現預設設定下 `git diff -U0` 的檔頭把中文檔名寫成 `"a/\346…"`;改走 `_ns_diff`(釘 `core.quotePath=false`) |
| S46 | 自造:`partial` 類別拆成兩支檔,把帶 `[Ignore]` 的 `A()` 從 `Foo.cs` 搬到 `Foo.Part2.cs` | 沒有 `tq/skip-added` | 設計(設計審 r2 正確性席) |
| S46 | 自造(NUnit):帶 `[Test, Ignore("x")]` 的既有測試 `A()`,這次只把檔案的命名空間從 `Foo.Tests` 改成 `Foo.UnitTests`,本體沒動 | 不報(本體簽名配到改名,算既有、拿舊版比:跳過原本就在) | 設計(本篇 r2 設計審正確性席;原型 `bsig` 配改名) |
| S47 | 自造:測試檔有一行 2 萬 1 千字的字串常值,這次那一行裡的期望值被改 | `unseen` 一筆 `cs-too-large`(`line`);`candidates` 沒有 | 設計(設計審 r2 邊界席:Kotlin 這裡會出 `tq/too-large`,C# 原寫法靜默) |
| S47 | 自造:測試檔有一行 2 萬 1 千字的逐字字串 `@"…"`,抹掉那一行後語法樹出現錯誤節點 | 只有 `unseen` 一筆 `cs-too-large`(`line`);沒有 `cs-parse-error`、沒有 `tq/unparsable` | 設計(本篇 r2 設計審邊界席:抹掉造成的剖不出不算原檔剖不出) |
| S48 | 自造(NUnit):既有 `[TestFixture] public class FooTests` 這次加上 `[Ignore("later")]`,方法都沒動 | `candidates` 一筆類別層級 `tq/skip-added`,指紋是類別路徑 | 設計(設計審 r2 正確性席;NUnit `[Ignore]` 文件) |
| S48 | 自造(NUnit):既有 `[TestFixture] public class BarTests` 這次改成 `[TestFixture(Ignore = "x")]`,方法都沒動 | `candidates` 一筆類別層級 `tq/skip-added` | 讀卷證:原型 `cskip` 對類別屬性比 `SKIPARG`;NUnit `TestFixtureAttribute` 文件;本篇 r2 設計審正確性席 |
| S49 | 自造:測試裡把 `_TG_MAX_TOTAL` 調小到只夠 1 支測試檔的兩版加一小批正式碼,改動含多支合計超過它的 `.cs` 正式碼加 1 支 `.cs` 測試檔;另記下分類讀取每次呼叫 `_nodehome_cat_blobs_capped` 要的物件總大小與有沒有帶 `deadline` | 測試檔照比、不列 `cs-too-large`;`consumed` 只算到測試檔那兩版(宣告檔、正式碼不進 `consumed`);每次呼叫要的物件總大小不超過 `_TG_CS_READ_BATCH_BYTES`(單支就超過的那支自成一批),每次都帶 `deadline` | 設計(拆分規格:正式碼 `.cs` 占讀取額度的解法;r1 設計審架構對齊席:改用既有批次讀取分小批;本篇 r2 設計審資源席:批次限位元組、傳截止時間) |
| S50 | 自造:專案沒宣告測試平台,改動含 1 支剖不出的 `.cs` 測試檔,單跑 `lumos test-guard --diff <範圍>` 與 `--json` | 文字輸出有那支檔與 `cs-parse-error`、「這支沒檢查到」;`--json` 的 `unseen` 是 `{"files": [那一筆], "error": null}`,不是 null | 讀碼(主線 `_unseen_files` 在沒宣告時回 None);本篇 r2 設計審整合席,編排者重現 |
| S51 | 自造:沒有遠端主線的新 repo(起點算成空樹),改動含 1 支 `.cs` 測試檔,走推送 | C# 段沒讀檔、沒掃描;結果 `no_baseline` 是 true;新增告警閘的輸出有一行「提醒:」開頭、說 C# 測試檔這次沒比;推送放行小結那一格沒有 `.cs` | 設計(本篇 r2 設計審邊界席、整合席:原寫的提醒句沒有載體) |

## 回退

- **比對那一半(整段退),逐項:**
  1. 拿掉 `.cs` 的提前分流與 C# 比對入口(含 `_tg_analyze_full` 的 C# 那幾樣、分級表 `_TG_CS_RULE_LEVELS`、`_TG_WHY` 裡四條 C# 專用規則那四列與依語言取說明的查法函式、名字化簡函式、斷言頭常數與暫存前綴常數 `_TG_CS_TMP_PREFIX`、C# 入口對 `_isolated_worktree_sweep` 的那一處呼叫、時限與上限常數、`blocked` 與 `noted` 兩種 C# 彙總事件的寫入),並把 `(lint-new, noted)` 從 `_GOV_LOCAL_PAIRS` 拿掉;C# 副檔名取的是選擇點那批的 `_choice_lang_exts("csharp")`,這份沒另立常數,不用退;`_TG_SRC_EXTS` 本身沒動,只把註解補的那句「C# 另有一份」拿掉;已寫進版控治理帳的 `blocked`(`extra.scope` 是 `csharp`)與本機帳的 `noted` 舊事件留著(只增不刪的帳;版控帳那幾筆 `blocked` 之後照樣被治理報告「閘的動作」那段數到,是真的發生過的擋下,不影響任何判定);
  2. 誠實層文字改回「只講沒比過」(`_unseen_guard_lines`、`_cl_say_lint_ok`、推送放行小結那一格;`_cl_say_unseen` 這份沒改,不用退),兩處呼叫端(`cmd_test_guard`、`_codeloop_unseen_step`)改回只傳 `_TG_SRC_EXTS`;
  3. `_TG_LIMITS` 與標準文件〈推送前的防竄改檢查〉的 C# 小節改回;`HELP_WHEN["test-guard"]`、`test-guard` 子指令的 help、`skills/lumos-project-notes/commands/06-代碼審與推送.md` 那句、`skills/lumos-project-notes/commands/03-寫回圖譜.md` 那句 `tq/not-run` 的說法與 `unseen` 形狀改回;
  4. `t_honest_test_guard_names_unseen_cs`、`t_honest_code_loop_ok_names_unseen`、`t_lint_new_test_guard_failure_blocks` 改回(改測試檔先 `lumos anchor approve`);`_lint_new_guard` 的呼叫從 `_tg_analyze_full` 改回 `_tg_analyze`(`t_lint_new_test_guard_failure_blocks` 替換的就是 `_tg_analyze`,兩邊要一起退);`tq_wiring_problems`(在 `configs/ast-grep/kotlin-android/check.py`)與 `t_tq_catalog_rows_wired` 這份沒改(說明仍只有 `_TG_WHY` 一張表),不用退;`_tg_rb_entry` 與 `t_honest_tg_rb_entry_reads_src_exts` 這份沒動,不用退;`_lint_new_off` 這份沒改(本來就不帶 `guard`),不用退;
  5. 條款綁的測試(`t_tq_guard_cs_*`,S30 那支除外,見下面共用件去留表後那句)一起拿掉,或本計劃改 `superseded`,不留指向已刪測試的綁定;[[Projects/CSharp測試屬性共用清單_計劃]] 的 S5 測試(`t_bound_tests_cs_attr_names_single_source`)裡比對那半的斷言(比對那半的正則與 `git grep -F` 樣式檔的名字清單)一起拿掉,S5 回到只斷言存在性檢查這一邊(共用清單那份不跟著退);
  6. `Systems/test-guard` 與 `Systems/csharp規則包` 這份加的 WHY 行改回或標作廢(這份沒有新增 KEY 行),`Systems/csharp規則包` 的責任文字與 `about_code` 改回只管選擇點規則包;`Systems/pitfalls-lint-adapter`、`Systems/規格閘`、`Systems/pitfalls-code-loop` 這份補的段落照下面共用件去留表改;
  7. 決策紀錄用 `lumos decision-add` 記一筆翻回(連同那筆部分偏離);
  8. 放行檔照下面〈放行檔清理〉;
  9. 回退那次提交把比對那一半自己的到期重看各加 `[closed:日期 理由]`(理由至少 4 個實字),不動 [[Projects/CSharp綁定測試讀結果檔_計劃]] 的行。**照落地後的實際寫法列**(落地那次推送已把綁 `sgconfig.yml` 的各行改寫成帶日期,〈只提醒的類別到期重看〉「日期怎麼定」):(甲)落地時從綁檔改寫成帶日期的 13 行——〈只提醒的類別到期重看〉的 12 行與 RETIRE-IF 下那行;(乙)同樣在落地時改寫成帶日期、內容是「落地後量」的另外幾行——範圍 1 第四層繼承那行、範圍 5 xunit/NUnit 那行、〈回退〉尾 `lint-waive` 那行,以及 r1 設計審新增的〈不做〉逐語言開關那行、〈實務隱患〉CI 那行;(丙)沒綁檔的:〈落地順序〉頭一行的 REVISIT(`when-status` 那條,寫法照兄弟 [[Projects/CSharp測試屬性共用清單_計劃]],認 `done|superseded`,所以本計劃改 `superseded` 時它也會被點名),以及 r3 設計審新增的兩行帶日期 REVISIT(RETIRE-IF 下重定八成門檻那行、〈實務隱患〉C# 新語法那行)。同一次提交把 RETIRE-IF 那行標 `[status:superseded]` 並寫 `[被取代:<回退那次的決策紀錄或接手的節點>]`(寫法照 lumos-project-notes 的作廢寫法),不直接刪掉。
  10. **規則包目錄一起刪:** `configs/ast-grep/csharp-test-guard/`(`sgconfig.yml`、規則檔、樣本)整個刪掉,同一次把它從 `Systems/csharp規則包` 的 `about_code` 拿掉(第 6 步),不留沒有家的檔。
  提醒清單是空的時候不印。
- **共用件去留表**(整段退時逐項):

  | 共用件 | 退或留 | 理由 |
  |---|---|---|
  | 掃描器 `_choice_scan` 的暫存前綴參數 | 留 | 選填、預設照舊;選擇點不受影響,拿掉要動選擇點那批的測試 |
  | `_choice_scan_each` 的單檔上限參數 | 留 | 選填、預設 None 時行為不變 |
  | `_choice_scan` 的種類回傳參數 | 留 | 選填、不傳就不填;`bad` 形狀本來就沒改 |
  | `_choice_pack_cfg` 收語言與規則包名、語言表那列的規則包對照 `pack_cfgs` | 留;只拿掉 `pack_cfgs` 裡比對那半的那一筆 | 選擇點傳自己的包名,行為不變;規則包路徑只有語言表一個決定處 |
  | `_ChoiceUnverifiable.kind` | 留 | 預設 None,選擇點的丟法與讀法都不看它 |
  | `_choice_binary_changed` 的大小寫參數 | 留 | 選填、預設照舊 |
  | `_TG_WHY` 新加的四列(四條 C# 專用規則)、依語言取說明的查法函式、`_tg_cand` 的語言參數 | 退;`_tg_cand` 改回直接取 `_TG_WHY[rule]` | 只有 C# 用;`_TG_WHY` 其餘各列與值的形狀這份沒改,`tq_wiring_problems` 照舊只看這一張表 |
  | `_GOV_LOCAL_PAIRS` 裡的 `(lint-new, noted)` | 退 | 只有 C# 記這種事件 |
  | `_lint_new_guard` 呼叫 `_tg_analyze_full` | 退回呼叫 `_tg_analyze` | `t_lint_new_test_guard_failure_blocks` 替換的是 `_tg_analyze`,兩邊一起退 |
  | `_isolated_worktree_sweep` | 留(這份沒改它);只拿掉 C# 入口那一處呼叫與 `_TG_CS_TMP_PREFIX` | 函式是主線既有的共用件,兄弟 [[Projects/CSharp綁定測試讀結果檔_計劃]] 若也呼叫它,各退各的呼叫與前綴常數 |
  | `_lint_new_guard` 結果的新鍵 `notes`、`unseen`、`stats` | 退 | 只有 C# 填它們 |
  | `_lint_new_guard` 結果的 `no_baseline` 鍵 | **不退** | 主線 `_lint_new_guard` 本來就建它(`{cands, start, no_baseline, error}`),Kotlin 路徑在讀(`_lint_new_guard_new` 空樹起點只記帳不擋、`_cl_say_lint_ok`、`_cl_say_lint_guard_notes`);這份只是讓 C# 起點是空樹時沿用它。退掉會讓 `_lint_new_guard_new` 讀 `g["no_baseline"]` 時 KeyError、新增告警閘出錯 |
  | `lumos test-guard --json` 頂層的 `no_baseline` | 留 | 主線 `cmd_test_guard` 的 `--json` 原本沒有這個鍵,這份加上後不分語言一律帶(起點是空樹時 true,否則 false),Kotlin 的改動也看得到;拿掉會讓 Kotlin 的形狀在回退時再變一次(同下面 `notes`、`stats` 那列的理由) |
  | `_cl_say_lint_guard_notes` 加印的 C# `notes` 與 `unseen`、`_cl_say_lint_block` 呼叫同一段 | 退 | 沒有 C# 結果就沒東西印 |
  | `--json` 頂層 `notes`(空清單)與 `stats` | 留 | 上線後 Kotlin 的 `--json` 也帶空的 `notes` 與 `stats`;拿掉會讓 Kotlin 的形狀在回退時再變一次 |
  | `unseen.files` 每筆的 `reason`、`detail` 欄位 | 退 | 只有 C# 那幾筆帶;Kotlin 那幾筆照舊是 `{path, kind}` |

  **回退後 Kotlin 的 `--json` 形狀與回退前一致**:由 S30(`t_tq_guard_cs_kotlin_java_unchanged`)釘——只有 `.kt`、`.java` 的改動時,`candidates` 與改前相同、`notes` 是空清單;回退時這支測試照留、照綠(它不依賴任何 C# 程式),就是回退沒動到 Kotlin 形狀的證據。
- **比對那一半只退某一類:** 照範圍 6 的實話:改分級表 `_TG_CS_RULE_LEVELS` 那一列(含 `tq/unparsable`)、改那條條款與它綁的測試(連預期值表)、改標準文件 C# 小節與 `_TG_LIMITS`、改 `test_lumos.py` 前先 `lumos anchor approve`(要使用者回「簽」)。降成提醒後,舊放行照〈放行檔清理〉列出由人決定,**只篩被降級的那一條 `rule`**(其他還在擋的規則的放行不動);那一類的到期重看改成照提醒的共同量法量。
- **放行檔清理:** 整段退、或某一類降成提醒之後,`.lumos/lint-waivers.json` 裡規則是 `tq/` 開頭、檔是 `.cs` 的舊放行一律列出由人決定;重開或升回擋之前必清(不然舊放行會預先放掉重開後的候選)。放行檔在各消費專案裡,工具鏈的回退提交碰不到,所以**每個消費專案各自一個提交**。具體步驟:(一)在該專案 `lumos lint-waive --list` 列出全部放行,照 `rule` 欄篩(整段退:`tq/` 開頭;只退某一類:只篩被降級的那一條 `rule`)、`file` 欄副檔名是 `.cs`(大小寫不分)的那幾筆,貼給人看;缺 `rule` 或 `file` 欄、判不出是不是 C# 的條目另列一段給人看,不自動歸類;(二)人決定要清的,手改 `.lumos/lint-waivers.json` 刪掉那幾筆(`lint-waive` 沒有移除選項);AI 放的、還沒人看過的放行(`lumos doctor` 在「新增告警閘的放行狀況」那段會提醒)照那條提醒處理:先給人看過(`lumos lint-waive --ack` 只有人在互動終端答 y 才算),不因回退由 AI 直接刪;(三)改完跑 `python3 -m json.tool .lumos/lint-waivers.json` 確認還是合法 JSON,再跑一次 `lumos lint-waive --list` 確認那幾筆不見、其他筆還在;(四)這個檔要進該專案的版本控制,一個專案一個提交。
- **跟 [[Projects/CSharp綁定測試讀結果檔_計劃]] 之間:** 互不相依,可以分開退;殘骸清理各自呼叫既有的 `_isolated_worktree_sweep`、各帶自己的前綴常數,各退各的呼叫(上面共用件去留表),沒有共用的元組或分支要協調;[[Projects/CSharp測試屬性共用清單_計劃]](共用清單)不跟著退。
- **選擇點那批被撤回時:** 這份疊在那批之上,要一起退(〈落地順序〉)。

REVISIT:[when-file:configs/ast-grep/csharp-test-guard/sgconfig.yml][by:2027-06-30] 比對那一半落地後,評估要不要替 `lumos lint-waive` 加「依規則前綴與副檔名移除」的選項(現在清放行只能照〈放行檔清理〉手改 `.lumos/lint-waivers.json`);第一次真的要清 C# 舊放行、或手改後 `json.tool` 驗不過一次,就開計劃 [closed:2026-12-21 第一版作廢改走第二版]

## 對不上

- **工作十九寫「測試不見 336」,各類加起來是 386。** 這份兩個數字都不引,只引工作三十六的 310。
- **工作二十二寫 20 筆落在 12 個提交,實際數是 11 個。** 這份寫 11。
- **650 與 864 不是同一批。** 650 是工作三十六用原型(第三版、乙版逐筆相同)對六專案各近 100 個碰測試檔的提交做歷史回放報出的候選筆數(各類合計,其中剖不出 155);864 是工作三十六另用「git 差異增減行加正則、不經原型」的獨立口徑,各專案往回 300 個提交撈到的候選,抽讀 43 筆用來量原型的漏報。
- **兩個不同的「95」。** 工作三十六的「整檔刪除 95 筆」是測試不見逐支的筆數;工作三十五的「人讀 95 支」是被刪測試檔的樣本。不是同一批。
- **整檔刪除的真假比例兩份報告差很多。** 工作三十六抽 4 筆 4 真;工作三十五人讀的樣本裡正當的佔三成多。原因是母體不同(前者近 100 個提交、後者整段歷史)而且前者只抽 4 筆。這份採工作三十五。
- **取樣起點不同。** 工作三十五用各專案現在的分支頭往回走整段歷史;工作十九、三十六用釘住的提交往回近 100 個。
- **工作十九「沒有斷言 244」,工作三十六重跑是 218。** 原型版本不同,這份只引工作三十六的 43(乙版)。
- **原型沒分「無條件」與「條件式」跳過**(同一條正則),也沒分 `Skip.If(true)` 與 `Skip.If(false)` 的方向。條件式屬性那一半的切法是設計,不是量出來的;方向照裁定跟丙版一樣不分(見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第三項);18 筆判讀照新切法重新歸類是我用屬性名對的,沒有重跑原型。
- **原型的乙規則有兩版**(主幹至少 5 個字母、至少 4 個字母並去 `Attribute` 尾)。這份寫 5 個字母那一版,因為 421 與 385 這兩個數字是那一版量的。
- **第三版丙沒在私有 xunit 語料重跑。** xunit 上的數字全是乙版的;代裁後上線前要唯讀重跑一次(範圍 11、S34),結果寫進 Verification,重跑前這句仍成立。

## 原計劃條款對照

條款從 S1 重編,測試名不改(r2 設計審改了兩支名字,見 S24、S33 那兩列的註)。原 S27、S28、S39、S40、S46(結果夾那一半)、S51、S52 與 S29 的結果檔那一半在 [[Projects/CSharp綁定測試讀結果檔_計劃]];原 S38 與 S29 的存在性那一半在 [[Projects/CSharp測試屬性共用清單_計劃]];原 S32 在 [[Projects/CSharp綁定測試讀結果檔_計劃]] 另有一份(S9)。

| 新 | ← 原 | 註 |
|---|---|---|
| S1 | S1 |  |
| S2 | S2 |  |
| S3 | S3 |  |
| S4 | S4 |  |
| S5 | S5 |  |
| S6 | S6 |  |
| S7 | S7 |  |
| S8 | S8 |  |
| S9 | S9 |  |
| S10 | S10 |  |
| S11 | S11 |  |
| S12 | S12 |  |
| S13 | S13 |  |
| S14 | S14 |  |
| S15 | S15 |  |
| S16 | S16 |  |
| S17 | S17 |  |
| S18 | S18 |  |
| S19 | S19 |  |
| S20 | S20 |  |
| S21 | S21 |  |
| S22 | S22 |  |
| S23 | S23 |  |
| S24 | S24 | r2 設計審:測試名 `t_tq_guard_cs_tool_missing_blocks` 改成 `t_tq_guard_cs_tool_missing_reports`(沒裝工具只報不擋,名字不再寫擋) |
| S25 | S25 |  |
| S26 | S26 |  |
| S27 | S30 |  |
| S28 | S31 |  |
| S29 | S32 |  |
| S30 | S33 |  |
| S31 | S34 |  |
| S32 | S35 |  |
| S33 | S36 | r2 設計審:測試名 `t_tq_guard_cs_redbook_rejects_cs` 改成 `t_tq_guard_cs_redbase_rejects_cs` |
| S34 | S37 |  |
| S35 | S41 |  |
| S36 | S42 |  |
| S37 | S43 |  |
| S38 | S44 |  |
| S39 | S45 |  |
| S40 | S46 拆出的一半 | 原 S46 的殘骸清理拆兩半:`lumos test-guard` 跑完收這份暫存夾前綴的到這裡(綁 S39 那支測試);結果夾與 `code-loop check` 那一半在 [[Projects/CSharp綁定測試讀結果檔_計劃]] S6 |
| S41 | S47 | 「C# 讀取量併進 consumed、超過 `_TG_MAX_TOTAL` 列 cs-too-large」改成「只有判成測試檔的內容併進、超過分類讀取上限才列」(子二未解點的解法);r1 設計審再改成用 `_nodehome_cat_blobs_capped` 分小批、額度只有一個 `_TG_MAX_TOTAL`;預期值列同步改 |
| S42 | S48 |  |
| S43 | S49 |  |
| S44 | S50 | r1 設計審把「每筆擋下候選一筆 `blocked-cs-candidate`」改成「每次比對一筆 `guard-run` 彙總事件」;r2 設計審再拆成兩種 kind:擋下記 `guard-blocked`(版控治理帳)、只提醒或沒檢查到記 `guard-run`(本機帳),off 不記;r3 設計審把兩個 kind 改名成 `blocked`、`noted`(照 `lint-new` 鄰居的單詞形狀)並寫明跟既有 `warned` 的分工;測試名不改 |
| S45 | S53 |  |
| S46 | S54 |  |
| S47 | S55 |  |
| S48 | S56 |  |
| S49 | (新增) | 子二未解點「正式碼 `.cs` 占讀取額度」的解法:只有測試檔計入額度;r1 設計審把「分類讀取逐檔串流」改成「用既有批次讀取分小批」;r2 設計審把批次改成限位元組、傳 `deadline` |
| S50 | (新增) | r2 設計審:單跑 `lumos test-guard` 時 C# 的 `unseen` 由它自己的比對結果輸出,不看專案有沒有宣告測試平台 |
| S51 | (新增) | r2 設計審:起點是空樹時 C# 結果帶 `no_baseline`,由新增告警閘那段印一行「提醒:」 |

## 審計修正紀錄

拆分自總綱 [[Projects/CSharp測試守衛_計劃]](2026-12-06),之前的修正紀錄見總綱。

### r1 設計審(2026-12-07)

六席(正確性、邊界、整合、資源併發、回滾、架構對齊)共 64 條、major 20;折 60 條、放行 4 條(A5、A9、A10、A12,理由在卷證 `governance/review-reports/CSharp測試比對/r1-intake.md`〈處置〉)。前提照舊:比對那半只透過 `_cs_test_attr_pattern()` 取用測試屬性名的正則,共用清單那份不改。下面標「代決」的,是編排者依使用者「無人值守，你代簽」授權代裁(2026-12-07),待使用者複核。

- **組一 屬性名化簡與自訂屬性(C3、I3、R1、B6、I11):** 範圍 1 新增名字化簡函式(只用字串操作,去 `global::`、命名空間前綴、`Attribute` 尾),範圍 4 的跳過屬性、範圍 5 的 `[TestClass]`、範圍 6 的資料列名單、第 1 步確認步驟都先過它;逐方法判測試屬性走 `re.match(_cs_test_attr_pattern(extra), 名字 + "]")` 且比到名字結尾(代決 1)。第 1 步只收「類別名以 `Attribute` 結尾、基底化簡後是已知測試屬性名」的宣告,測試基底類別不收;同一次另收 `TestClassAttribute` 衍生名給範圍 5;名字數與樣式長度設具名上限,超過記 `unseen`(`cs-scan-timeout`,新子類 `limit`)(代決 2)。預篩不依賴冒號同行,只比以 `Attribute` 結尾的基底名,冒號、換行、註解交給剝過註解的 Python 跨行確認;`git grep -z -l` 輸出要剝 `<版本>:` 前綴;UTF-16 宣告檔列已知限制。第 3 步判測試屬性前先剝註解與字串。預期值表 S42 加三列(測試基底類別不收、冒號在行尾照收、`MyFact` 那列改來源),S6 加 `global::` 那列,S11 加 `TestClass` 衍生那列(規格原寫「S16/範圍 5」,S16 是資料列條款,改放範圍 5 的 S11)。
- **組二 規則包與掃描(B2、B3、R2、R3、R4、B9、A1、A4、A8):** 語法規則只放 `kind: ERROR`,不沿用選擇點那批的 `error.yml`,規則 id 照舊 `syntax-error`,樣本加 `(count) - 1` 的 MISS(代決 4)。回傳碼 ≥2 一律歸 `cs-no-tool`(子類 `rc`),只報不擋、不分 1 支或多支,刪掉「1 支歸 `cs-parse-error`、2 支以上全 rc 記沒跑完」(代決 3)。範圍 2 加規則清單表;識別名補檔案範圍命名空間、泛型個數與參數正規化細節。分類讀取改用 `_nodehome_cat_blobs_capped` 分小批,額度併成一個 `_TG_MAX_TOTAL`,刪掉另開的分類與宣告檔上限(代決 9)。時限三個常數點名;C# 段總時限從入口起算,涵蓋兩輪 `git grep`;單檔上限是 `_choice_scan_each` 的新選填參數;新舊兩版餵掃描時 `texts` 的鍵分版;沒有 `.cs` 不跑 `git grep`;起點是空樹整段跳過。
- **組三 判讀規則(C1、C2、C4、C5、C6、C7、B1、B11、B12、I4):** 範圍 3 寫明斷言配對分組鍵與訊息引數位置(代決 10)、常值的語法樹節點;範圍 5「改過」包含屬性、修飾、類別與 `#if` 包覆(代決 11),MSTest 認法寫明,`#elif`/`#else` 不走祖先鏈;範圍 4 補 `Explicit=`、屬性清單被 `#if` 切開的判法、直屬比原型寬的已知差異;S32 預期值表第一列後半改成算改到(代決 5);類別層級漏網補進〈不做〉與 `_TG_LIMITS`;範圍 9 改成逐規則 `ident` 表,S25 加一列。
- **組四 誠實層與測試檔判法(I1、I2、A2、A3、B4、B5、R7、B10、A11):** `.cs` 不進 `_TG_SRC_EXTS`、另立 C# 副檔名常數,`_tg_rb_entry` 不改(代決 6);誠實層的 `.cs` 全由 C# 比對回報,沒有測試屬性的 `.cs` 不逐檔列;分類先寬鬆解碼、判成測試檔才嚴格解碼;路徑一律 `nfc()`;C# 的 `notes` 與 `unseen` 由 `_cl_say_lint_guard_notes` 印、擋下路徑同一段,不依賴 `_codeloop_unseen_step`;現況表「只有一級」改精確,`notes` 形狀照 `_tg_cand`。S36 條款與預期值列改寫,S26 加一列。
- **組五 量測、事件與回退(I5、RB1、RB2、RB3、R5、RB4、RB5、RB6、I8、RB7、RB8、RB9、RB10、RB11、R6、A6、RB12、RB13、A7):** 每候選一筆的 `blocked-cs-candidate` 改成每次一筆的 `guard-run` 彙總事件,擋下與只提醒都記(代決 7);RETIRE-IF 與到期重看改讀事件、逐規則算、`tq/unparsable` 另算,「修掉」「延期」「拿掉一類」寫成步驟。`_choice_scan` 的 `bad` 不改形狀,種類用選填參數帶回(代決 8)。〈回退〉加共用件去留表、規則包目錄一起刪、放行檔清理寫成步驟、第 6 步只寫 WHY 行、第 9 步照落地後寫法分三組列;`_lint_new_clean_stale` 改前綴元組、放在 `.lumos` 早退之前。〈不做〉補逐語言開關(附 REVISIT)與不看宣告閘的理由(代決 12、13);cs 原因代碼那行註明與總綱日期的差異。
- **組六 文件同步與其他(I6、I7、I9、I10、A13、B7、B8、R8):** 範圍 9 寫明 `_lint_new_guard` 改呼叫 `_tg_analyze_full`、`t_lint_new_test_guard_failure_blocks` 要改;〈實務隱患〉補 CI 兜底只報不擋(附 REVISIT);同步清單補 skill 文件、`HELP_WHEN` 與子指令 help;S42 來源改指共用清單範圍 1;`lands_in` 加 `Systems/pitfalls-lint-adapter`、`Systems/規格閘`,〈落地順序〉補先替 `Systems/pitfalls-code-loop` 補負責範圍;範圍 1 補反方向改名與樣本夾兩邊判法;範圍 2 補大小寫不分的做法與增刪行用 `_notelines_parse_hunks`。
- **照程式核對後改寫的地方:** `t_lint_new_test_guard_failure_blocks` 替換 `m._tg_analyze` 的是 4 處(各配一處還原,另有 1 處直接呼叫),不是 6 處;`_choice_binary_changed` 在函式裡面比副檔名,呼叫端先 casefold 繞不過,改成加選填參數;C# 剝法的入口是 `_strip_c_comments(…, csharp=True)`,`_cs_strip_spans` 是它的掃描本體;`_tg_cand` 的指紋欄位叫 `key`,事件的 `fp` 取它;誠實層呼叫端不是「不用扣 `.cs`」就好,`.cs` 不在 `_TG_SRC_EXTS` 時 `_unseen_files` 會把 `.cs` 全列出,所以有結果時改傳聯集;帶 BOM 的 UTF-16 用 latin-1 寬鬆解碼判不到屬性名,寬鬆解碼改成有 BOM 先照 BOM 解。
- **跟兄弟對不上、留待決定:** 第 1 步預篩改成只比以 `Attribute` 結尾的基底名之後,[[Projects/CSharp測試屬性共用清單_計劃]] S5 條款與預期值表寫的「常數裡每個名字都被這個樣式比中」字面上不再成立(光是 `Test` 不帶尾巴比不中);本篇把比對那半的斷言寫成「常數裡每個名字加 `Attribute` 尾都被比中」,共用清單那份依前提不改,它的字面要不要跟著改由編排者決定。

### r2 設計審(2026-12-07)

六席(正確性、邊界、整合、資源併發、回滾、架構對齊,全部 sonnet、全新席)共 59 條、major 16,全折(判讀與代決全文在卷證 `governance/review-reports/CSharp測試比對/r2-intake.md`)。前提照舊:比對那半只透過 `_cs_test_attr_pattern()` 取用測試屬性名的正則,共用清單那份不改。下面標「代決」的,是編排者依使用者「無人值守，你代簽」授權代裁(2026-12-07),待使用者複核。

- **組一 彙總事件與量測(I1、R2、RB1、RB2、RB3、R3、C14、I6、RB6):** RETIRE-IF 與〈只提醒的類別到期重看〉的量法改成放行率(有放行紀錄的指紋數 ÷ 被擋下過的不重複指紋數,只算 block 專案、逐規則算,`tq/unparsable` 另算),刪掉「修掉」「之後同路徑不再出現」的量法,門檻不改(代決 1);依據加 Tricorder 與 CACM 2018 一列。撤回觸發:單一規則超過只退那一類,三條擋規則都超過才整段撤回,回退時 RETIRE-IF 標作廢、列進〈回退〉第 9 步(代決 3)。事件拆兩種:有候選擋下記 `guard-blocked` 進版控治理帳,只有提醒或沒檢查到記 `guard-run` 進本機帳(`(lint-new, guard-run)` 加進 `_GOV_LOCAL_PAIRS`),off 不記(代決 2);`extra` 帶 `scope`、`mode`、範圍兩端、放行後的候選清單、提醒清單、`notes_hidden_a` 與各子類筆數,寫帳帶 `ref`;長度走 `_gate_event_fit`,截斷的事件以筆數計入分母、不去重;「一次推送至多 3 筆」改成每跑一次至多一筆;沒有 `docs/` 的專案不進量測。事件說明改寫進 `Systems/test-guard`(代決 11)。S44 條款重寫、預期值表 S44 兩列改寫並新增兩列(放行後再推、300 筆提醒截斷)。
- **組二 自訂屬性的單一判法(A1、C10、B4):** 第 1 步拿掉「類別名以 `Attribute` 結尾」的收法,只留基底去尾後交 `_cs_test_attr_pattern(extra)` 判;有尾去尾、沒尾原樣交;刪掉在函式外重寫名單的說法(代決 4)。S42 條款補 `SlowTest`,預期值表 S42 加一列;〈依據來源〉那列改寫。
- **組三 沒檢查到的單一出口(A2、I2、I4、B5、B7、C15、I7):** 推送路徑只由 `_cl_say_lint_guard_notes` 印 C# 的 `notes` 與 `unseen`,誠實層兩處呼叫端一律傳 `_TG_SRC_EXTS` 加 C# 副檔名的聯集、對 `.cs` 一律不唸;單跑 `lumos test-guard` 由它自己的比對結果輸出,不經 `_unseen_files`、不看有沒有宣告測試平台(代決 5);摘要、範圍 1、6、9、〈不做〉統一成同一種說法;起點是空樹時結果帶 `no_baseline`,由同一出口印「提醒:」;刪掉「比過的 `.cs` 清單」(資料通道、S26、共用件去留表)。新增條款 S50(綁 `t_tq_guard_cs_unparsable_reported`)、S51(綁 `t_lint_new_test_guard_failure_blocks`),各加預期值列;S26 重寫、預期值表 S26 四列;S36 預期值列改成一律不唸。
- **組四 增刪行取法(B1、R5):** 範圍 8 寫明增刪行用 `_ns_diff` 取、`_notelines_parse_hunks` 解析,pathspec 只放判成測試檔的字面路徑(`:(literal)`);有增刪行卻解析不出路徑時整個 C# 段記沒檢查到(`cs-unreadable`,子類 `object`)。預期值表 S45 加中文檔名剖不出又改到一列;〈實務隱患〉資源條補 diff 的記憶體與只取測試檔路徑的理由。
- **組五 判讀規則(C1–C9、C11–C13、C16、B2、B3、B6、B8–B10):** 範圍 4、5、6 寫明用本體正規化簽名配改名(照原型 `bsig`)、配上的用舊版比,預期值表 S46 加只改命名空間一列;類別屬性也比跳過引數,S48 加 `[TestFixture(Ignore = "x")]` 一列、依據加 NUnit 文件;常值照原型 `LIT` 加元素全是常值的集合建立(代決 6);規則表改成方法、屬性、修飾字各一條、用位元組範圍歸屬;NUnit 約束式分組鍵與期望值位置寫明;經典斷言第三個引數只有字串時才當訊息;`_TG_LIMITS` 與範圍 10 加反義斷言、加「整個換成 `[Ignore]`、淨支數沒減不報」;斷言計數排除跳過呼叫、`ExpectedResult` 算一條、運算式本體算直屬敘述(S15 加兩列、S7 加一列);資料列名單照原型十個(代決 7);C# 說明表另開 `_TG_WHY_CS`(代決 8);S2 改成 `notes` 一筆 `tq/test-removed`;S11 補「不是 public」;抹掉超長行後剖不出只記 `cs-too-large`(S47 加一列);屬性清單任何位置都算(S41 加一列);刪掉 `_tg_kind` 提前分流那句;識別名加方法型別參數個數;BOM 判讀 UTF-32 先於 UTF-16;S43 加反方向改名一列、S1 加樣本夾一邊在一邊不在一列。
- **組六 掃描資源(R1、R4、R6–R9):** 兩版都有結果才分析、任一邊在 `bad` 就整檔記 `unseen`,送進 `_choice_scan` 的鍵改成新舊交錯(範圍 2、8、S24,預期值表 S24 加兩列);預篩改 `git grep -z -l -F -f <樣式檔>`,刪掉 POSIX 字元類樣式與樣式長度上限,名字數上限照留(代決 9;依據加資源席四個語料 repo 實測一列,S42 第一列改成樣式檔漏名字時紅);分類讀取批次改成限位元組 `_TG_CS_READ_BATCH_BYTES`、傳 `deadline`,記憶體尖峰改寫(S49 預期值列改寫);〈暫存與中斷〉改成只有自己開工作樹時保證 SIGTERM 刪,外層已在工作樹模式時由 `_lint_new_clean_stale` 一天後收;`deadline` 是 None 時用 `_TG_CS_CLI_TIMEOUT`;`tg-call` 只收敘述層呼叫(代決 10),S28 的記憶體宣稱寫明前提。
- **組七 回退、同步與文件(RB4、RB5、I3、I5、I8–I13):** 〈回退〉加 `_lint_new_guard` 改回呼叫 `_tg_analyze`;擋下訊息的放行指令帶 `--rule`、`--file`;放行檔清理改成各消費專案各自一個提交、照 `rule`、`file` 欄篩、缺欄位的另列給人看、AI 未看過的放行照 doctor 那條提醒處理;〈要改的既有測試〉加 `t_honest_code_loop_ok_names_unseen`、`t_tq_catalog_rows_wired`,另列兩支實作時跑一次;off 模式不帶 `guard`、不印、不記,〈舊否決比對〉補 `Systems/test-guard` 那條 off WHY 並說明照守,〈回退〉註明 `_lint_new_off` 沒改;範圍 1 引共用清單 S5 那句照實寫;〈落地順序〉依賴項補齊;`_TG_WHY_CS` 進 `tq_wiring_problems` 檢查與同步清單;`--json` 合約加 `code-loop check --json` 的 `lint_new.guard` 形狀;同步清單加 `lumos lint-new --diff`(`notes`、`unseen` 不印是刻意的)與 `03-寫回圖譜.md` 那句;共用件去留表同步(`_TG_WHY_CS` 整張退、`pack_cfgs` 留、`_GOV_LOCAL_PAIRS` 那一對退、`tq_wiring_problems` 那段退、`_lint_new_guard` 呼叫退)。
- **組八 架構對齊(A3–A5):** C# 副檔名一律取 `_choice_lang_exts("csharp")`,不另立常數,`_TG_SRC_EXTS` 註解補一句;規則包路徑只由語言表的 `pack_cfgs` 決定,`_choice_pack_cfg` 收語言與規則包名;測試改名 `t_tq_guard_cs_tool_missing_blocks` → `t_tq_guard_cs_tool_missing_reports`、`t_tq_guard_cs_redbook_rejects_cs` → `t_tq_guard_cs_redbase_rejects_cs`,計劃內所有出處與〈原計劃條款對照〉一起改。
- **架構對齊席交編排者的另兩件:** 共用 `tq/` 代號跨語言意思不同、兩種「是不是測試檔」判法,維持 r1 已寫的理由不改;`lumos-choice-` 殘骸照 r1 放行 A5 的理由,不在這份範圍(代決 12)。
- **照程式核對後改寫的地方:** (一)`_gate_event_fit` 截斷時只記 `<鍵>_truncated` 旗標、不記丟了幾筆,規格寫的「帶截斷數」改成由各規則筆數(不被截)減清單長度算出;(二)規格寫「四條擋規則都超過 → 整段撤回」又寫「`tq/unparsable` 不併進撤回判斷」,兩句相抵,改成 `tq/expected-changed`、`tq/skip-added`、`tq/not-run` 三條都超過才整段撤回;(三)`_ChoiceNoTool`、`_ChoiceUnverifiable`、`_choice_sg_version`、`_CHOICE_BATCH_SHARE`、`_CHOICE_SYNTAX_RULE` 主線已有,只有帶語言的 `_choice_scan`、`_choice_lang_exts`、`scan_ext` 是選擇點那批才有,〈落地順序〉分兩行列;(四)約束式在 `Assert.That` 引數裡,跟「`tg-call` 只收敘述層」相衝,另加 `tg-constraint` 規則收 `Assert.That`/`Assume.That` 引數裡的呼叫;(五)`_lint_new_off` 現在本來就不放 `out["guard"]`,不用改;(六)`tq_wiring_problems` 在 `configs/ast-grep/kotlin-android/check.py`,不在 `scripts/lumos`;(七)`_lint_waive_cmd` 本來就帶 `--rule` 與 `--file`,只是寫明 C# 照用;(八)本機帳是 `docs/.governance-local.jsonl`;(九)`_ns_diff` 經 `_ns_git` 才釘住 `core.quotePath=false`;(十)RETIRE-IF 原本「七類提醒沒促成改回」那半句拿掉,提醒類改走各自的 REVISIT;(十一)`code-loop check --json` 帶的兩份清單沒另設上限,跟既有 `cands` 一致。

### r3 設計審(2026-12-07)

六席(正確性、邊界、整合、資源併發、回滾、架構對齊,全部 sonnet、全新席,只審 r2 折入差異)共 39 條、major 11,全折(判讀與代決全文在卷證 `governance/review-reports/CSharp測試比對/r3-intake.md`)。前提照舊:比對那半只透過 `_cs_test_attr_pattern()` 取用測試屬性名的正則,共用清單那份不改。下面標「代決」的,是編排者依使用者「無人值守，你代簽」授權代裁(2026-12-07),待使用者複核。

- **組一 `tg-constraint` 整條移出(C1、I1、I2、I3、I4、B2、R1、R2、R3、RB6):** 規則表刪掉 `tg-constraint` 那列;範圍 3 的 NUnit 約束式改成不判期望值、留一行 SEE 指 [[Projects/CSharp測試約束式判讀_計劃]](新開、排隊 `todo`),範圍 10 `_TG_LIMITS` 加約束式那句;拿掉原型 `NU_EQ` 與約束式的訊息位置;摘要、〈實務隱患〉效能條、〈依據來源〉(收窄那列加註、新增約束式不判一列)同步(代決 1)。預期值表:npgsql eaa88b87bc `Is.EqualTo(0)→(1)` 那列從 S4「`candidates` 一筆」改到 S5「不報,`_TG_LIMITS` 承認」;S5 條款加約束式;原本引「S4 第一列」的 S25、S44 三列改指 S4 Sonarr 808d483613 那列。
- **組二 `tg-call` 收法換形狀(C2、B1):** 規則表 `tg-call` 改成只收呼叫頭是斷言頭或跳過呼叫頭的 `invocation_expression`(ast-grep `constraints` 對呼叫頭 meta 變數加正則,正則由 `scripts/lumos` 的斷言頭常數組出、寫進規則檔,S3 自檢斷言兩邊一字不差),不再列父節點種類,巢狀扣除在 Python 端照原型 `as`;寫明輸出只跟斷言呼叫原文總長成正比、同一串接多節斷言的極端情形由輸出上限收(代決 2)。範圍 3 寫明斷言頭比法(去泛型、去 `global::` 與命名空間前綴)與「哪些呼叫算斷言句」;範圍 6 斷言定義與規則表一致。條款 S3、S4、S15、S24 改寫;預期值表新增 S4 兩列(`Assert.All` 內層、`global::`/命名空間前綴)、S15 一列(`var ex = Assert.Throws…`)、S3 一列(常數與規則檔不一致、標記讀取),改寫 S24 長串那列;〈依據來源〉加 ast-grep `constraints` 與 xunit 分析器一列。
- **組三 放行率(B3、I5、RB3;C5、I6、R4、RB2;C6、R5、B4;I7、R6、RB4;RB5;I8):** 分子只算人確認過的放行(`origin` 不是 `ai` 或 `acked` 是 true)、只算也在分母集合裡的指紋,AI 自己放沒人看過的另列不併入;最小樣本逐規則;三條同時達標時整段撤回優先,單條降級後改判「三條都已降級或達標」;八成標設計者定、跟 Tricorder 一成不同尺,加一行 `REVISIT:2027-06-30` 重定門檻;截斷筆數用放行後筆數、同一範圍取最大值不累加、不計入最小樣本(事件的各規則候選筆數因此改成放行後口徑);部分回退的放行檔清理只篩被降級的那條 `rule`;放行檔讀不了時記 `noted` 帶 `waiver_err`、不記 `blocked`,比對出錯不記 C# 事件(代決 3)。RETIRE-IF、〈只提醒的類別到期重看〉共同量法、〈用詞與出處〉、〈依據來源〉兩列、〈回退〉同步;S44 條款加兩種情況,預期值表 S44 加兩列(warn 的分工、放行檔讀不了與比對出錯)。
- **組四 回退(RB1):** 共用件去留表把 `no_baseline` 拆出來、**不退**(主線 `_lint_new_guard` 本來就建它,Kotlin 路徑在讀),只退 `notes`、`unseen`、`stats`;`lumos test-guard --json` 頂層 `no_baseline` 另一列、留(不分語言一律帶,理由同 `notes`、`stats`)(代決 4)。
- **組五 架構對齊(A1–A4):** A1 殘骸清理改呼叫既有 `_isolated_worktree_sweep(repo, _TG_CS_TMP_PREFIX)`,不擴 `_lint_new_clean_stale`、刪掉前綴元組;前綴給具名常數 `_TG_CS_TMP_PREFIX`;樣式檔與掃描兩個暫存目錄同一前綴、同一套收尾;跟兄弟 [[Projects/CSharp綁定測試讀結果檔_計劃]] 改寫成各自呼叫同一個函式;範圍 1 第 1 步、範圍 2〈暫存與中斷〉、範圍 10、〈落地順序〉、〈實務隱患〉、S40 條款與預期值列、〈回退〉同步(代決 5)。A2 推翻 r2 代決 8:不另開 C# 說明表,四條 C# 專用規則加進 `_TG_WHY`,共用規則的 C# 版由依語言取說明的查法函式給、`_tg_cand` 經它取,`tq_wiring_problems` 與 `t_tq_catalog_rows_wired` 不用改(從〈要改的既有測試〉移到「確認照綠」)(代決 5)。A3 事件 kind 改名 `blocked`(版控帳、`hard=True`)與 `noted`(本機帳),寫明命名理由與跟既有 `warned`、`no-baseline` 的分工。A4 樣本自檢讀標記重用選擇點那批 `check.py` 的 `_choice_sample_marks(samples_dir, ext)`,〈落地順序〉依賴項補它與 `_isolated_worktree_sweep`。
- **組六 其他 minor(C3、B7、C4、B6、I9、RB7):** `Assert.Pass` 只在排在所有斷言之前時才算跳過(範圍 4、S7,預期值表 S7 加一列);MSTest `[assembly: DiscoverInternals]` 的 internal 測試類別寫進範圍 5 與 `_TG_LIMITS`;C# 新語法被判剖不出寫進〈實務隱患〉並加一行帶日期的 REVISIT;〈落地順序〉加一條「落地時核對共用清單那份 S5、〈回退〉與 REVISIT 的 `-E` 字樣」(只列清單,不改那份)。〈回退〉第 9 步(丙)補這輪新增的兩行帶日期 REVISIT。
- **照程式核對後改寫的地方:** (一)規格要 `tg-call`「照原型 `as` 扣掉被另一個斷言包住的」,又要 `Assert.All(xs, x => Assert.Equal(1, x))` 的內層照比、外層不另算;原型 `as` 只對 `Assert.Multiple` 開例外,照原樣會扣掉內層留外層,兩句相抵,所以把例外擴成外框類(`Assert.Multiple`、`Assert.MultipleAsync`、`Assert.All`)本身不算一句、不吞內層,並寫明這是比原型新增的;(二)只收斷言頭之後,範圍 6「同檔輔助方法的遞移」要的呼叫名收不到了,改照原型 `calls_any` 從方法本體原文取,不靠規則包;(三)AHEAD 對 FluentAssertions `.And.` 串的每一節都比得中,所以「輸出只跟斷言呼叫數成正比」照實寫成「跟斷言呼叫原文總長成正比」,同一串接多節斷言仍是平方,歸輸出上限;(四)`_tg_cand` 現在沒有語言參數,查法函式要語言,所以加一個選填參數;(五)`lint-new` 既有種類裡 `no-baseline`、`relax-deferred` 也帶連字號,規格說「不帶連字號」與鄰居實況不符,改照「不帶前綴、描述發生什麼的單詞」選 `blocked`、`noted`;`blocked` 是其他閘共用的「這次動作被擋」字,照它們一律 `hard=True`(r2 寫的是 `hard=False`),治理報告「閘的動作」那段會開始數到 C# 擋下;(六)warn 模式有作弊候選時主線已記 `warned` 進版控帳,原 S44 條款寫「只有提醒或沒檢查到時版控治理帳不得多一個位元組」跟既有行為衝突,改成「C# 事件不得寫進版控帳,既有 `warned`、`no-baseline` 照舊」;(七)`_isolated_worktree_sweep` 不看 `.lumos`、清的是目錄,原寫的「放在 `.lumos` 早退之前」與「真目錄不跟符號連結」兩句是 `_lint_new_clean_stale` 擴充版的規矩,一起拿掉,改寫成那個函式現有的規矩(同前綴、超過 `_ISOLATED_WT_STALE_SEC`、有保留標記的不動)。
- **跟兄弟對不上、留待決定:** [[Projects/CSharp綁定測試讀結果檔_計劃]] 仍寫擴充 `_lint_new_clean_stale` 認結果夾前綴;本篇改成各自呼叫 `_isolated_worktree_sweep`,那份要不要跟著改由編排者決定(本篇〈落地順序〉已寫明不相依)。
