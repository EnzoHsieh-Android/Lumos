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
  - Systems/csharp規則包
  - Systems/test-quality-cli
  - Systems/pitfalls-code-loop
related:
  - "[[Projects/CSharp測試守衛_計劃]]"
  - "[[Projects/CSharp測試屬性共用清單_計劃]]"
  - "[[Projects/CSharp綁定測試讀結果檔_計劃]]"
  - "[[Projects/CSharp選擇點回指_計劃]]"
---
# CSharp測試比對_計劃

(第 3 層定稿草稿,拆分自總綱 [[Projects/CSharp測試守衛_計劃]](2026-12-06)。`lands_in` 第二項 `Systems/csharp規則包` 是 [[Projects/CSharp選擇點回指_計劃]] 那批程式帶進來的那一篇(照 Kotlin 一篇 `kotlin規則包` 管兩個規則包的做法,這份的比對規則包說明併進去,不另開),那批合進主線後就在;第一篇存在。這份以那批與 [[Projects/CSharp測試屬性共用清單_計劃]] 先合進主線為前提,見〈落地順序〉。)

## 摘要

- **做一件事。** 推送前的測試防竄改比對(`lumos test-guard`)開始認 C# 測試檔。(綁定測試改讀結果檔拆到 [[Projects/CSharp綁定測試讀結果檔_計劃]];測試屬性的同一份基本清單拆到 [[Projects/CSharp測試屬性共用清單_計劃]]。)
- **前提:** 選擇點那批([[Projects/CSharp選擇點回指_計劃]] 的程式)先合進主線、[[Projects/CSharp測試屬性共用清單_計劃]] 先落地;依賴項見〈落地順序〉。
- **擋三類**(進候選,專案把新增告警閘設成會擋時就擋,放行照既有的 `lumos lint-waive`):期望值字面值被改(只看期望值位置的引數,位置逐個 API 寫死)、無條件跳過(判法照第三版丙原型,三條正則逐字寫在範圍 4;類別層級的 `[Ignore]`、`[Explicit]` 也算)、測試沒被執行(同一支多個理由併成一筆;只因目標框架或作業系統平台符號的 `#if` 包住的改列提醒;抽象類別與 `partial` 類別不套 `[TestClass]` 與 public 兩個理由;方法不是 public 與 `async void` 只對 MSTest 判)。
- **只提醒七類**(新的提醒清單,不影響結束碼、不用放行,每類各附一行到期重看的 REVISIT):整檔刪除(內容搬走的不列;對應正式碼同次刪除的照列,只加註原因)、斷言被弱化、沒有斷言、資料列內容被改、條件式跳過、檔內支數淨減少、只因目標框架(含作業系統平台符號)`#if` 包住而沒執行。
- **剖不出的檔一定報「這支沒檢查到」**,帶原因代碼(五個,kebab 寫法),不靜默;剖不出而且這次改到的才擋(「改到」是範圍 8 的單一規則),其餘只報。C# 掃描階段的逾時、輸出或記憶體超限另歸 `cs-scan-timeout`、沒裝 ast-grep 歸 `cs-no-tool`,都只報不擋;git 給不出逐行差異(二進位)時當成改到。
- **誠實層對 `.cs` 正式碼照舊唸「沒比過」**:這份只比 C# 測試檔,正式碼不比;誠實層對 `.cs` 只扣「這次比對回報比過的檔」,沒有閘結果時 `.cs` 照舊唸沒比過。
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

RETIRE-IF: 上線滿 12 週後,C# 擋下的候選被放行的比例超過八成、而且七類提醒在同期抽讀沒有任何一筆促成後續提交改回測試,就照〈回退〉比對那一半的逐項清單把 C# 這一段整個撤回;量法是到期那天對接上的 C# 專案這 12 週的每個推送範圍重跑 `lumos test-guard --json`,數 `candidates` 與 `notes` 各類筆數,再對每類提醒抽至多 20 筆看後續提交有沒有動到那支測試。推送範圍從擋下事件的 `range_start`、`range_end` 取,不事後重算。放行比例的資料來源三樣一起算(範圍 9):新增告警閘對 C# 候選每次擋下記的一筆治理帳事件(`_gate_event` 的 `extra` 帶 `rule`、`fp`、`range_start`、`range_end`)、放行檔 `.lumos/lint-waivers.json` 裡跟候選同指紋的放行紀錄(治理帳的放行事件不帶指紋,只有選擇點放行才帶)、之後同指紋不再出現(修掉;`tq/unparsable` 例外,以「之後同路徑不再出現 `tq/unparsable`」判,因為它的指紋帶新版物件、每改一次就變);被擋下的分成「放行」「修掉」兩種,放行比例是放行除以兩者合計。**所有筆數與比例一律按 `fp` 去重**:同一候選在 pre-push、`--keep-going`、`code-loop pass` 多記的不重算。**最小樣本:** 去重後擋下至少 20 筆、而且來自至少 2 個專案才判;不足或分母為 0 → 這次不判、延到下一個到期日(20 筆與 2 個專案是設計者定、沒有量測依據)。block 與 warn 的專案分開算(warn 專案不會被擋,沒有放行可數)。這些只在消費專案自己的治理帳與放行檔量得到,工具鏈 repo 看不到,量的人在 Verification 筆記列出量了哪幾個專案。綁定測試另有自己的退場條件([[Projects/CSharp綁定測試讀結果檔_計劃]] 的 RETIRE-IF)。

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
| 選擇點那批的掃描器 | `_choice_scan_parse` 的規則代號分桶綁死選擇點前綴(其餘代號判表壞)、只讀 `metaVariables.single`;`_choice_scan_one` 回傳碼不是 0 或 1 先丟例外、輸出上限檢查在後;`_choice_scan_each` 每支拿整個剩餘時間、失敗原因是自由文字;規則包設定由 `_choice_pack_cfg` 從語言表取 | 讀碼(選擇點那批);設計審 r2 編排者重現 |
| 比對逾時 | `_tg_analyze` 與 `_tg_test_rules` 過了截止時間就丟 `TimeoutError`(「比對工具超過截止時間」),閘記成沒跑完 | 讀碼;設計審 r2 編排者 grep 重現 |
| 新增告警閘的事件 | `_codeloop_lint_new_step` 經 `_gate_event_or_warn` 只記 `(kind, note)`,note 截 120 字,帶不出規則與指紋;`_gate_event` 本身有 `extra` 參數 | 讀碼;設計審 r2 編排者 grep 重現 |

沿用不動的:起訖兩版的取法、候選指紋、放行指令、比對出錯就記成沒跑完、讀檔上限(`_TG_MAX_BYTES`、`_TG_MAX_LINES`、`_TG_MAX_TOTAL`)、本體簽名配改名。C# 只換「怎麼切出測試方法、斷言、跳過與資料列」這一段,並新增提醒清單;另外 `.cs` 要在路徑分流之前先分出來(見範圍 1),而且只有含測試屬性字樣的 `.cs` 內容計入讀取額度(正式碼 `.cs` 逐檔判完就丟,不占 `_TG_MAX_TOTAL`;範圍 1 第 2 步)。

## 範圍

1. **認 C# 測試檔與切法。**
   - `.cs` 加進比對的副檔名;副檔名大小寫不分(`Foo.CS` 照比),`_tg_kind` 的 C# 判法與 `_unseen_files` 一致用小寫比(照 `_testmap_ext`)。是不是測試檔看內容:新舊兩版任一邊切得出至少一支測試方法就算,不看路徑、不看專案檔;兩版都剖不出時,第 3 步的 Python 正則判得出測試屬性就當測試檔處理(進 `unseen`、整檔刪除照報)。
   - 先用 Python 正則判有無測試屬性(兩版都沒有的 `.cs` 不送去剖),再用 ast-grep 切。
   - **測試屬性的基本清單**照 `_CS_TEST_ATTR_NAMES` 與 `_cs_test_attr_pattern()`(定義見 [[Projects/CSharp測試屬性共用清單_計劃]] 範圍 1;名字的判法(官方名、`Fact`/`Theory` 結尾、`Attribute` 尾、命名空間與 `global::` 前綴、名字後邊界)照 [[Projects/CSharp測試屬性共用清單_計劃]] 範圍 1,不在此重述),第 3 步判有無測試屬性的 Python 正則呼叫 `_cs_test_attr_pattern()` 組出;第 1 步的 `git grep -E` 只當預篩,可以比清單寬、不得比清單窄。**差異:** 比對這邊另加第 1 步從被比那一版找到的自訂屬性;綁定測試的存在性檢查不認自訂屬性。
   - **自訂測試屬性從被比的那一版找**:在起點與終點各自那一版的 `.cs` 裡找「類別繼承上述屬性」的宣告,各用各的清單。不拿現在分支頭的清單去比舊版。
   - **讀檔順序**(先後固定):
     1. **找自訂屬性宣告檔:** 在起訖兩版各跑一次 `git grep -z -l -E '<樣式>' <版本> -- ':(icase)*.cs'`(pathspec 用 `icase`,副檔名大小寫不分,`Foo.CS` 也找得到,跟上面「副檔名大小寫不分」與 S45 一致),樣式裡的字元類一律寫成 POSIX 字元類(不用 `\b`、`\s`:在部分平台(例如 macOS 系統正則)git grep 的 `-E` 不認它們、比不中也不報錯,判法不變:一律不用),比「繼承自測試屬性」的那一段(冒號接基底型別)。這個樣式是找「繼承測試屬性的自訂屬性宣告檔」用的基底名清單,名字那一段在執行時從 `_CS_TEST_ATTR_NAMES` 組出、不在程式裡寫死(S5 在這份落地時一併驗它,見 [[Projects/CSharp測試屬性共用清單_計劃]] S5);組出後的全文:`:[[:space:]]*([[:alnum:]_]+\.)*[[:alnum:]_]*(Fact|Theory|Test|TestCase|TestCaseSource|TestMethod|DataTestMethod)(Attribute)?([^[:alnum:]_]|$)`(這個全文是基底名的超集:前面的 `[[:alnum:]_]*` 吃掉 `Fact`、`Theory` 結尾的名字,所以 `SkippableFact` 不必列名;共用清單那份 S5 對它的斷言是「常數裡每個名字都被這個樣式比中」,不窄於常數,不逐字比全文);`-z` 讓非 ASCII 檔名照原字輸出、不被跳脫成引號八進位。回傳碼 0、1 算掃完,≥2 當比對出錯。樣式只比冒號那一段,所以**跨行宣告**(`class X⏎ : FactAttribute`)的檔也會命中;命中檔再用 Python 正則跨行確認是類別宣告、取出屬性名。**取出類別名時去掉 `Attribute` 尾**(`class MyFactAttribute : FactAttribute` 取 `MyFact`),再交給 `_cs_test_attr_pattern()` 的額外名字參數(那個參數的名字套同一套 `Attribute` 尾規則,所以 `[MyFact]` 與 `[MyFactAttribute]` 兩種寫法都比得中)。**多層繼承:** 用找到的新屬性名再找一輪,最多三層;第四層以上不追(已知限制,見下面的 REVISIT)。
     2. **取兩版位元組(分類讀取逐檔串流):** 改動清單裡的 `.cs`(`_tg_changes` 已給原字檔名)用 `git cat-file --batch` 逐檔取兩版位元組,一次只拿一支檔的位元組,判完有沒有測試屬性(第 3 步),沒有的立刻丟掉;只有判成測試檔的內容才計入 `_TG_MAX_TOTAL` 的 `consumed`(併進 `_tg_analyze` 同一個)。分類用的讀取另有自己的位元組上限(與 `_TG_MAX_TOTAL` 同值),超過那個上限才把剩下的 `.cs` 列 `cs-too-large`(子類 `file`);單檔照舊受 `_TG_MAX_BYTES` 限。這樣記憶體尖峰是單檔(≤ `_TG_MAX_BYTES`),正式碼不排擠測試檔的額度(S49)。既有的批次讀取 `_nodehome_cat_blobs` 把整批輸出一次收進記憶體,做不到逐檔,要另寫逐物件先讀表頭再讀內容的串流讀法。有 BOM 以外的 UTF-16/32 特徵或嚴格 UTF-8 解碼失敗 → `cs-unreadable`(子類 `encoding`)。**含空字元(NUL)的檔不歸這裡**:NUL 是合法的 UTF-8,`_choice_decode` 只驗嚴格 UTF-8、解得開,所以照 S38 與〈實務隱患〉走 `tq/unparsable` 與 `cs-parse-error`(git 給不出逐行差異時當成改到)。**宣告檔計數另算:** 第 1 步讀宣告檔受 `_TG_MAX_BYTES` 單檔上限限制,累計另有自己的上限(與 `_TG_MAX_TOTAL` 同值,只累計宣告檔、不跟測試檔共用);宣告檔的內容**不進** `consumed`(只有判成測試檔的內容併進 `consumed`,見上),超過上限的宣告檔略過,單獨計成 `--json` `stats` 裡的一個數(跳過的宣告檔數,範圍 9)。
     3. **判有無測試屬性:** 用嚴格解碼解開後,以 Python 正則判有無測試屬性:呼叫 `_cs_test_attr_pattern()`,用它的選填參數帶入第 1 步找到的(去掉 `Attribute` 尾的)自訂屬性名,不另寫第二份正則;沒有的不送去剖。規則包 YAML 只切出全部方法與它們的屬性,**屬性名是不是測試屬性的判斷全在 Python**(YAML 呼叫不到 `_cs_test_attr_pattern()` 這個建構函式)。
   - **自檢:** 樣本裡含 `[Fact]` 的 `.cs` 必須被第 3 步判成測試檔;自訂屬性宣告樣本(單行、跨行、兩層繼承)必須被第 1 步找到(S42)。
   - 識別名是「類別路徑.方法名(參數型別清單正規化)」,巢狀類別帶外層名,類別路徑含命名空間(同檔不同命名空間的同名類別不相撞);多載各自一個識別名;同一支檔在 `#if`/`#else` 兩邊各有一份同名同參數的,加第幾份的序號。**參數型別正規化:** 型別文字去空白、去 `global::`;不做 `int`↔`System.Int32` 對映;`ref`/`out`/`in`/`params` 與可空 `?` 保留;預設值去掉。外層路徑超過 `_TG_MAX_PATH_CHARS` 時照 Kotlin 換成前段加摘要;單行超過 `_TG_MAX_LINE_CHARS` 照 Kotlin 抹掉再比,但那支檔另列 `unseen` 帶 `cs-too-large`(子類 `line`),只報不擋(範圍 8)。

REVISIT:[when-file:configs/ast-grep/csharp-test-guard/sgconfig.yml][by:2027-06-30] 比對那一半落地後,數自訂測試屬性繼承第四層以上(第 1 步只追三層)在接上的專案出現幾次;有就開計劃把層數改成追到不再有新名字
   - **`.cs` 在 `_tg_kinds` 之前就分流**:不走 `_rg_is_test_path` 與寫死 `kt|java` 的路徑判斷、不送 `_tg_main_cands`(那是 Kotlin 的正式碼偵測);太大或讀不出時不出 Kotlin 那套 `tq/too-large`、`tq/unreadable` 候選,改照範圍 8;檔名不是 UTF-8 或含換行的 `.cs` 也在這裡剔出,直接列 `unseen`(範圍 8),不送 `_tg_read`。現有分流只看路徑,光把 `.cs` 加進 `_TG_SRC_EXTS` 會讓 `.cs` 走進 Kotlin 那條路。
   - **改名成非 `.cs`:** 舊路徑是 C# 測試檔、新路徑副檔名不是 `.cs`(例 `FooTests.cs` → `FooTests.cs.disabled`)→ 當成整檔刪除,走 `tq/file-removed` 與甲乙規則(範圍 7;S43)。
   - **`.cs` 正式碼不比**:不送 `_tg_main_cands`(Kotlin 唯一的正式碼規則 `tq/test-env-sniff`),C# 這份也不做正式碼規則。所以誠實層的「已認得」對 `.cs` 只算「這次比對回報比過的檔」:`.cs` 進 `_TG_SRC_EXTS` 之後,`_unseen_files`(現在只收副檔名集合 `seen_exts`、副檔名在集合裡的檔一律扣掉)會把所有 `.cs` 當已認得扣掉。改法:**呼叫端傳的副檔名集合不含 `.cs`**(兩處呼叫端各自從 `_TG_SRC_EXTS` 拿掉 `.cs` 再傳),**另加參數 `seen_files`(比過的檔清單)**扣掉個別的 `.cs` 檔;兩處的清單來源不同:`cmd_test_guard` 那處用 `_tg_analyze_full` 帶回的比過清單,`_codeloop_unseen_step` 那處用 `_lint_new_guard` 結果帶回的比過清單;沒有清單時(沒有閘結果)不傳,`.cs` 全留、照舊唸沒比過。誠實層不自己用路徑或內容判測試檔,`.cs` 正式碼照舊唸「沒比過」(範圍 9)。
   - C# 分流前先套 `_RULEPACK_SAMPLE_RE`,命中的不比(`configs/ast-grep/csharp-test-guard/samples/` 底下故意寫壞的 `.cs` 不進 `candidates`、`notes`、`unseen`);排除規則包樣本原本寫在 `_tg_kind` 裡,`.cs` 提前分流就走不到那裡。
   - `_TG_SRC_EXTS` 另一個讀者 `_tg_rb_entry`(規格閘紅燈版那一段)的路徑檢查改成只收 `.kt`、`.java`(另開一個常數,不跟 `_TG_SRC_EXTS` 共用),不然 `.cs` 的紅燈版會被收下、拿 Kotlin 的 `_tg_functions` 去切;C# 紅燈版這份不做(見〈不做〉)。這會推翻兩支既有測試釘住的行為(`t_honest_tg_rb_entry_reads_src_exts` 釘 `_tg_rb_entry` 讀 `_TG_SRC_EXTS`、`t_honest_test_guard_names_unseen_cs` 釘誠實層對 `.cs` 的唸法),實作時兩支一起改,見〈舊否決比對〉;改測試檔要先簽名(`lumos anchor approve`)。
2. **規則包與樣式自檢。**
   - 新開 `configs/ast-grep/csharp-test-guard/`(新增),只放「怎麼切」的樣式與樣本檔(樣本放 `configs/ast-grep/csharp-test-guard/samples/`(新增));「怎麼判」留在 `scripts/lumos` 一個地方。目錄照鄰居 `csharp-choice` 放 `configs/ast-grep/csharp-test-guard/sgconfig.yml`(新增,`ruleDirs` 指規則目錄),規則代號除語法錯誤規則外一律 `tg-` 開頭(這份的語法錯誤規則沿用選擇點那批的 `syntax-error`,即 `_CHOICE_SYNTAX_RULE`,規則包 `rules-syntax/` 的 ERROR 節點規則);樣本行尾標記照 `csharp-choice/samples` 的格式(`// HIT tg-…`、`// MISS tg-…`)。自檢用專用測試讀這些標記,不掛 `check.py --choice-pack`(它綁選擇點型錄,這份沒有型錄;代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第二十七項)。
   - 規則包樣本的檔名樣式不用再改:選擇點那批已讓 `_RULEPACK_SAMPLE_RE` 由語言表衍生、含 `.cs`;這份只確認 C# 分流有套到樣本排除(見範圍 1)。
   - **每條樣式至少一個正例真的比得中**,寫成一支測試;判讀程式裡的每條正則(跳過屬性名、跳過引數名、跳過呼叫名)同樣每條至少一個正例。
   - 整批掃、失敗退回逐檔、結束碼 0 與 1 算掃完,照選擇點那一套;**工具不在也照它**(選擇點那批「沒裝只提醒」):沒裝 ast-grep 歸 `cs-no-tool`、只報不擋(範圍 8;代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第二十三項)。
   - **掃描器共用選擇點那批的,不另寫第二份。** 逐函式要改的:
     - `_choice_scan_parse`:規則代號分桶改由呼叫端傳入(選擇點傳型錄前綴,這份傳 `tg-` 前綴與語法錯誤規則);同時收 `metaVariables.multi`(範圍 3 取引數清單要用)。不認得的代號照舊判表壞(對這份的規則包來說就是規則包壞,比對出錯)。
     - `_choice_scan_one`、`_choice_scan_each`:失敗改回結構化原因 `(種類, 文字)`,種類固定五個:`timeout`(單檔或總時限)、`signal`(回傳碼小於 0,例如 SIGXFSZ 的 -25)、`output`(輸出超過讀取上限)、`rss`(常駐記憶體超過)、`rc`(回傳碼 ≥2)。判讀依種類分流:`rc` → `cs-parse-error`;其餘 → `cs-scan-timeout`(資源與時限,子類照範圍 8)。不解析中文文字。
     - `_choice_pack_cfg`:改成收規則包名(選擇點傳 `csharp-choice`、這份傳 `csharp-test-guard`);它只管設定檔路徑,不管暫存前綴。
     - `_choice_scan`(暫存前綴寫在這裡,不在 `_choice_pack_cfg`:現況是 `tempfile.TemporaryDirectory(prefix="lumos-choice-")` 寫死):要改四處。(一)暫存前綴改成參數,選擇點照舊傳 `lumos-choice-`,這份**新開一個比對專用前綴**(例如 `lumos-tg-`)由參數帶入;殘骸清理怎麼認得它見〈暫存與中斷〉。(二)暫存檔副檔名現在從語言表查 `_CHOICE_LANGS[lang]["scan_ext"]`,這份照語言表取(C# 那列)。(三)`_choice_pack_cfg(lang)` 的呼叫改成帶規則包名。(四)第三個回傳值 `bad` 現在是 `{檔: 自由文字}`,改成 `{檔: (種類, 文字)}`(同下面 `_choice_scan_one`、`_choice_scan_each` 那條的結構化原因)。
     - `_choice_scan_batch`:呼叫 `_choice_scan_parse(raw, names, texts, lang)` 的地方改成帶規則代號分桶參數(同上面 `_choice_scan_parse` 那條);整批失敗照舊回 None、退回逐檔,不分種類。
     - `_choice_sg_run`:`rss`(常駐記憶體超限)這個失敗種類是在它裡面 `raise _ChoiceUnverifiable(自由文字)` 丟出的,改成帶種類:給 `_ChoiceUnverifiable` 加 `kind` 屬性(`rss`),`_choice_scan_one` 那邊的 `timeout`、`signal`、`output`、`rc` 同樣帶 `kind`;**它不屬於「一起沿用」那一條**,要改。
     - 嚴格解碼用 `_choice_decode`(去 BOM、嚴格 UTF-8、統一換行);換行統一後行號仍以 git 的行為準(`\r\n` 換成 `\n` 不增減行數)。git 判二進位用 `_choice_binary_changed`,但政策不同:選擇點那批遇二進位是另一套處理,這份當成改到(範圍 8),是代裁十四的刻意差異。
     - 一起沿用(不改)工具路徑解析 `_lint_wt_resolve_tool`、輸出上限 `_LINT_SARIF_MAX_BYTES`、常駐記憶體看門 `_choice_sg_rss` 與 `_CHOICE_SG_RSS_MAX`、暫存夾登記 `_LINT_WT_REG` 與 SIGTERM 收尾。
   - **時限:** C# 掃描另設自己的截止:開始掃描時取比對剩餘時間的六成(整批最多占這六成的一半,同 `_CHOICE_BATCH_SHARE`,剩下給逐檔),其餘四成留給後處理(增刪行比對、提醒判讀、整檔刪除規則、紅燈版)。每支檔另設單檔上限 30 秒(取它與掃描剩餘時間的較小者)。六成與 30 秒是設計者定、沒有量測依據(代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第二十項;回頭條件見〈只提醒的類別到期重看〉逾時那一行)。推送路徑的剩餘時間從新增告警閘的截止時間(`budget_sec` 算出的那個)算;`lumos test-guard` 單獨跑(`cmd_test_guard` 現在呼叫 `_tg_analyze` 不帶截止時間)時給 120 秒,**只當 C# 掃描那一段的總時限**(傳給 C# 掃描、不傳進 Kotlin/Java 的 `_tg_analyze` 路徑),Kotlin/Java 單獨跑照舊沒有時限(跟〈不做〉一致)。
   - **逾時怎麼歸:** 掃描截止到了還沒掃的檔 → `cs-scan-timeout`(子類 `deadline`)、不擋;後處理本身超過總截止 → 照 Kotlin 既有行為(`_tg_analyze` 丟 `TimeoutError`)記成沒跑完,這是既有的「比對出錯不放行」,不是新偏離。
   - **暫存與中斷:** ast-grep 的暫存夾用系統隨機暫存夾(`tempfile.TemporaryDirectory`),夾裡的檔名用序號、不用 repo 路徑;掃描暫存夾登記進既有收尾登記 `_LINT_WT_REG` 的單槽 `work`(跟 `_choice_scan` 一樣:現況是 `_choice_scan` 自己開了工作樹模式、`_LINT_WT_REG` 原本是 None 時才設 `_LINT_WT_REG["work"]`;外層已在工作樹模式時那個槽是外層的,不覆蓋,那種情況掃描暫存夾只靠 `with` 區塊的 `finally` 收);`_ChoiceCsRun.run` 不登記(它的結果夾屬 [[Projects/CSharp綁定測試讀結果檔_計劃]],這份不借它)。`temps` 集合只刪檔(`_lint_wt_reap` 對它逐個 `os.unlink`)、刪不了目錄,所以暫存**目錄**一定要走 `work` 槽(`shutil.rmtree`),不能放進 `temps`。正常結束、丟例外與收到 SIGTERM 都刪。強殺(SIGKILL、休眠判死)留下的殘骸由 `_lint_new_clean_stale` 收:該函式現在只認系統暫存區的 `lumos-lint-*.sarif` 一般檔與專案底下的 `.lumos/lintbase-*`,不認系統暫存區的目錄,所以**擴充它加一個「系統暫存區目錄」分支**,認得上面的比對專用前綴(只刪自己的、真目錄不跟符號連結、超過 `_LINT_NEW_STALE_SEC` 的,規矩照它現有兩個分支)。**呼叫點放在 C# 掃描入口自己**(開掃描暫存夾之前呼叫 `_lint_new_clean_stale(repo_root)`;`lumos test-guard` 走同一個入口,所以也收得到,S40),不靠 `_lint_new_tools` 裡那一處呼叫:`_lint_new_tools` 在沒宣告檢查工具的專案(`no-files`、`no-config`)會在呼叫之前早退、走不到。`code-loop check` 綁定測試路徑那一處的結果夾前綴與呼叫屬 [[Projects/CSharp綁定測試讀結果檔_計劃]] 範圍 1。並行的兩個子程序各用各的暫存夾、不寫共用檔(S39)。
3. **擋一:期望值字面值被改(`tq/expected-changed`),只看期望值位置的引數。**
   - 既有測試(含配到改名的)裡,同一句斷言的斷言頭與引數個數相同,**期望值位置那個引數不同、而且至少一邊是常值**,說明寫「A→B」;其他引數(如訊息)同時改了不影響這一判。
   - **斷言頭與具名引數:** 斷言頭去掉泛型 `<…>`(`Assert.Equal<int>` 當 `Assert.Equal`)再查下面的清單;具名引數(`expected:`、`actual:` 這類)去掉名字前綴,依名字定位期望值,不看它寫在第幾個。
   - **期望值位置逐個 API 寫死**(不在清單裡的斷言一律不報;代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十六項)。依檔內 `using` 判框架:有 `using Microsoft.VisualStudio.TestTools.UnitTesting` 算 MSTest,有 `using NUnit.Framework` 算 NUnit;兩個都有或都沒有就是判不出,下面兩家位置不同的 API 兩個位置都當期望值(多報不漏報)。候選帶 `framework` 欄位:判得出是 `known`、判不出是 `guessed`,給到期重看分開數。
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
     - 訊息引數、被測方法的引數與其他位置都不報(上級裁定;斷言函式庫那一段怎麼認見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第二項)。
   - **引數用語法樹切**:引數取 ast-grep 的 `argument_list` 子節點(由 `_choice_scan_parse` 新收的 `metaVariables.multi` 帶回,範圍 2),不靠逐字元掃描(原型的 `split_args` 在跳脫引號、三引號原始字串、三元運算式都切錯,設計審 r1 編排者重現);`Is.EqualTo` 的引數也從語法樹取,拿掉原型 `NU_EQ` 那條正則。`metaVariables.multi` 只取引數節點、濾掉逗號等分隔符節點(ast-grep 的多節點變數會把分隔符也帶回來);規則包樣本加一個 HIT 核對取回的引數個數(不含逗號)。比較前的正規化保留字串常值內的空白(同 Kotlin `_tg_side`)。
   - 新增的測試不報這一類。
4. **擋二:無條件跳過(`tq/skip-added`),判法照第三版丙原型;條件式的只提醒(`tq/skip-conditional`)。**
   - 無條件的判法照第三版丙(`cs_tg_v3c.py`,見〈用詞與出處〉),包括它修好的那條「直屬本體的跳過呼叫」正則;不另改成「前面沒有 `return` 才算」(上級裁定,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第三項)。
   - **丙版原型不在卷證**(工作三十六的資料夾會被清);以卷證裡的乙版(`evidence/w35/tools/cs_tg_v3b.py.txt`)加丙版改的那一條為準。三條正則逐字如下;前兩條對 ast-grep 取出的呼叫頭比,第三條對「去掉所有空白後的整段呼叫文字」(含引數,`Skip.If( true )` 去空白後才比得中)比:
     - 跳過呼叫頭(乙丙相同):`^([\w.]+\.)?(Assert\.(Skip|SkipUnless|SkipWhen|Ignore|Inconclusive|Pass)|Assume\.That|Skip\.(If|IfNot))$`
     - 本身不帶條件、看位置的那幾個(丙版修正後;乙版多跳脫一層成 `[\\w.]`、`\\.`,永遠比不中):`^([\w.]+\.)?Assert\.(Skip|Ignore|Inconclusive|Pass)$`
     - 帶條件的那幾個看條件是不是字面值(乙丙相同;對去空白後的整段呼叫文字):`^[\w.]*(Skip\.If(Not)?|Assume\.That|Assert\.Skip(When|Unless))\((true|false)[,)]`
   - 無條件屬性:`[Ignore]`、`[Explicit]`,以及帶 `Skip=`、`Ignore=`、`IgnoreReason=`、`IgnoreMessage=` 引數的屬性;這幾個引數比對方法上的**所有**屬性(含 `[DataRow]`、`[MemberData]`、`[TestCase]`),不只測試屬性(`IgnoreMessage=` 在 MSTest 的 `[DataRow]`、`[DynamicData]` 上)。
   - **類別層級:** 類別上這次加上 `[Ignore]`、`[Explicit]` → `tq/skip-added`,一個類別一筆,指紋用類別路徑(NUnit 與 MSTest 的 `[Ignore]` 都可放在類別上,整個類別略過)。
   - 無條件呼叫:測試方法本體「直屬」的敘述是 `Assert.Skip`、`Assert.Ignore`、`Assert.Inconclusive`、`Assert.Pass`;或 `Skip.If`、`Skip.IfNot`、`Assume.That`、`Assert.SkipWhen`、`Assert.SkipUnless` 的條件是字面 `true` 或 `false`(丙版不分方向,`Skip.If(false)` 也算;要不要加方向判斷見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第三項)。
   - **「直屬」的定義:** 跳過呼叫到方法本體之間沒有 `if`、`switch`、迴圈、`try/catch`、條件運算子;`using`、`lock`、裸區塊不算條件(包在裡面的無條件跳過照擋)。
   - 既有測試只報這次才出現的;新測試一出生就無條件跳過也報。
   - **跨檔配對:** 同一次改動別的檔刪掉同識別名、而且原本就帶同一個跳過的測試 → 這是搬家,不報(同 `tq/test-removed` 的配對搬家;例 `partial` 拆檔把帶 `[Ignore]` 的測試搬到另一半)。
   - 條件式:`[Platform]`、`[OSCondition]`、`[IgnoreIf]`、`Conditional` 開頭的屬性、`SkipUnless=`、`SkipWhen=` 引數,包在 `if`、`switch`、迴圈、`try`、條件運算子裡的跳過呼叫,以及直屬但條件不是字面值的 `Skip.If(cond)`、`Skip.IfNot(cond)`、`Assume.That(x)`、`Assert.SkipWhen(cond)`、`Assert.SkipUnless(cond)`。既有測試新增的其他跳過呼叫(上面都沒歸到的)一律歸 `tq/skip-conditional` 兜底(原型對既有測試是任何新增的跳過呼叫都報)。**既有測試這次才出現的列提醒;新測試一出生就帶的不報。**
5. **擋三:測試沒被執行(`tq/not-run`);只因目標框架 `#if` 包住的改列提醒(`tq/not-run-tfm`)。**
   - 擋的理由五種:MSTest 的類別沒有 `[TestClass]`;測試方法不是 `public`(只對 MSTest 判);`async void`(只對 MSTest 判);類別不是 `public`(NUnit 不算);這次才被 `#if` 包住、或 `#if` 條件文字這次改了,而(新)條件不是只由目標框架符號組成。
   - **適用範圍:** 五個理由全部只判新寫的或本體這次改過的測試;既有測試只報這次才出現的(同 Kotlin `_TG_SINGLE_VERSION_RULES`、照丙版原型)。本體沒動、問題早就在的舊測試不報。
   - **`public` 的定義照原型:** 有 `public` 而且不是 `static` 才算 public。「測試方法不是 public」與「`async void`」照原型只對 MSTest 判;xunit、NUnit 不判這兩條(原型量測的 25 筆全是 MSTest,另兩家沒量),要不要擴見本節末的 REVISIT。
   - **`partial` 類別免判兩個理由:** 「類別沒有 `[TestClass]`」與「類別不是 `public`」兩個理由對 `partial` 類別都不套(另一半可能帶 `[TestClass]` 與 `public`;照原型)。
   - **`#if` 的幾個邊角:** 新測試一出生就包在 `#if` 裡、條件不只目標框架或平台符號 → 跟「這次才被包住」一樣擋(代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第二十五項);巢狀 `#if` 的條件是外層與內層的且;`#if false` 算無條件不執行(擋,不歸 `tq/not-run-tfm`),`#if true` 等於沒包。
   - **抽象類別不套「類別沒有 `[TestClass]`」「類別不是 `public`」兩個理由**(代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十五項):MSTest 的抽象基底類別自己不跑,它的測試方法繼承到有 `[TestClass]` 的衍生類別照跑(微軟 MSTEST0030 文件)。
   - `#elif`、`#else` 分支裡的測試,條件取「前面各支條件的否定,加上本支條件」,照同一判法判是不是只由目標框架符號組成。
   - **這次才被 `#if` 包住(或條件文字這次改了)、條件只由目標框架符號組成的不擋**,列進 `notes`(規則 `tq/not-run-tfm`;上級裁定與代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第一項)。目標框架符號照官方〈Preprocessor symbols〉:`NETFRAMEWORK`、`NETSTANDARD`、`NETCOREAPP`、`NET`,加上它們的版本號形式(例 `NET6_0`、`NETSTANDARD2_0`、`NET48`)與 `_OR_GREATER` 形式,可用 `!`、`&&`、`||`、括號組合。**作業系統平台符號也算目標框架符號**(代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第一項):`ANDROID`、`IOS`、`MACCATALYST`、`MACOS`、`TVOS`、`WINDOWS`、`BROWSER` 等,含版本號形(例 `IOS15_1_OR_GREATER`)與 `_OR_GREATER` 形;它們只在目標是作業系統專屬框架(如 `net8.0-windows`)時才定義,本質是目標框架帶出的符號。條件含其他符號(例 `DEBUG`)的照擋。
   - **同一支測試命中多個理由只出一筆**,理由放進 `reasons` 清單;擋的理由與 `#if` 目標框架同時命中時只出擋的那一筆。`tq/not-run-tfm` 的提醒帶 `symbols` 欄位(`tfm` 或 `platform`,條件裡有作業系統平台符號就是 `platform`),給到期重看分開數。

REVISIT:[when-file:configs/ast-grep/csharp-test-guard/sgconfig.yml][by:2027-06-30] 比對那一半落地後,量 xunit、NUnit 專案裡「測試方法不是 public」「`async void`」實際出現幾次、是不是真的沒跑,決定這兩條要不要擴到 MSTest 以外
6. **提醒清單與其中五類提醒**(第六類整檔刪除見範圍 7,第七類 `tq/not-run-tfm` 見範圍 5)。
   - `--json` 多一個 `notes` 清單,文字輸出多一段「提醒(不擋)」。`notes` 不影響結束碼、不進候選、不用放行;新增告警閘照印但不擋。**印出上限**照 `_LINT_NEW_TQ_SHOW`(50 條),超過印「另有 N 條提醒」;`--json` 照列全部。
   - **推送路徑上誰印、怎麼不被吞:** 新增告警閘的提醒由 `_cl_say_lint_guard_notes` 印(它現在只印 warn 的新增告警與起點是空樹時的候選,這份加印 `notes`),每行開頭帶「提醒:」,讓推送前掛鉤放行路徑的轉印規則 `_cl_ok_forward_re` 放行;不帶的話推送時整行被吞,跟誠實層當年「沒檢查到那行被吞」同一類事故(S35)。
   - 每條 C# 規則的級別寫在一張分級表,常數名 `_TG_CS_RULE_LEVELS`(名字照實作定也行,但要點名,S18 與〈回退〉都用這個名字),鍵是(語言, 規則)→ 擋或提醒;這張表只收 C#,Kotlin/Java 照舊一律擋。剖不出那一條(`tq/unparsable`,範圍 8)也在表裡、級別是擋,範圍 8「改到」的條件決定它出不出候選,出了以後擋不擋看這一列。**升降級一類要改的(照實):** 改這張表的一列;改那條規則的條款與它綁的測試(連預期值表);改標準文件 C# 小節與 `_TG_LIMITS`;改 `test_lumos.py` 前先 `lumos anchor approve`(要使用者回「簽」)。表共十一列:四擋(`tq/expected-changed`、`tq/skip-added`、`tq/not-run`、`tq/unparsable`)、七提醒。
   - 跟 Kotlin 共用的代號(`tq/assert-weakened`、`tq/no-assertion`、`tq/test-removed`、`tq/not-run`、`tq/unparsable`)說明文字另給 C# 版,不沿用 `_TG_WHY` 的 JUnit 用語;`_TG_WHY` 的鍵從規則擴成(語言, 規則),查說明時先查(`"csharp"`, 規則),查不到再退回原本只用規則的那一列(Kotlin/Java 照舊)。`tq/test-removed` 在 C# 是「淨減少才報」,跟 Kotlin「任何一支不見就報」意思不同,說明文字要寫明;共用代號跨語言意思不同是刻意的(見〈用詞與出處〉)。
   - **「斷言」的定義照原型:** 呼叫頭在原型 `AHEAD` 的斷言呼叫頭清單裡,加上同檔輔助方法的遞移(測試呼叫的同檔方法本體含斷言,那句呼叫也算斷言);`Assert.Multiple` 外框本身不算一句。「沒有斷言」「斷言句數」都照這個定義數。
   - 斷言被弱化(`tq/assert-weakened`):既有測試照原型的四種量法任一成立——斷言句數變少、資料列數變少、相等比對數變少、斷言前多了 `return`。「相等比對」照原型的 `STRONG` 名單(`Equal`、`AreEqual`、`Same`、`Equivalent`、`ShouldBe`、`Is.EqualTo` 這類),所以 `Assert.Equal(e, a)` 改成 `Assert.True(true)` 會因相等比對 1→0 列提醒(只提醒、不擋);句數與相等比對數都沒少的換成永真斷言(例 `Assert.True(x > 0)` 改成 `Assert.True(true)`)抓不到,列進 `_TG_LIMITS` 的 C# 抓不到清單與〈不做〉。
   - 沒有斷言(`tq/no-assertion`):新增的測試本體切不出任何斷言;既有測試只報本體這次有變、而且改完才變成切不出斷言的(本體沒動過的舊測試不報,照丙版原型「既有測試只報這次才出現的單版問題」)。
   - **「資料列」屬性名單**(`tq/assert-weakened` 的「資料列數」與 `tq/data-row-changed` 都照這份數;名字去 `Attribute` 尾與命名空間前綴後整個相等才算):`DataRow`、`InlineData`、`TestCase`、`TestCaseSource`、`MemberData`、`ClassData`、`DynamicData`。這是照範圍 4、6 已提到的與各框架官方文件列的,沒有逐字對過原型(原型在卷證 `evidence/w35/tools/cs_tg_v3b.py.txt`,實作時核對、有出入照原型並回頭改這一條)。**不確定的不列:** NUnit 的 `Values`、`ValueSource`、`Range`、`Random` 這類是「參數層級」的值來源、不是一列一列的資料列,不列;`TestCaseSource`、`MemberData`、`ClassData`、`DynamicData` 指向外部資料來源,數的是屬性個數、不展開來源裡的列數(已知限制)。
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
   - 單支檔新舊任一版剖不出、太大、讀不出、檔名不合用、沒掃完或沒裝工具 → 列進 `unseen`,帶原因代碼與「這支沒檢查到」;其他檔照常比。這類 unseen 由 C# 比對自己產生,不經 `_unseen_files` 的副檔名篩選(`.cs` 測試檔進了 `_TG_SRC_EXTS` 之後就不會出現在那裡)。
   - 原因代碼是 `unseen` 每筆的原因欄位、不是候選規則名,所以不用 `tq/` 前綴,寫法照同計劃其他事件值與 Kotlin 對應 id 用 kebab;同一件事 Kotlin 那邊出 `tq/too-large`、`tq/unreadable` 候選,C# 只報不擋是已裁的偏離([[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第四之二項)。
   - **原因代碼五個**(`unseen` 每筆欄位 `{path, kind, reason, detail}`,`reason` 是代碼、`detail` 是子類;代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第二十三項):
     - `cs-unreadable`(子類 `object`:那一版內容取不出,或檔名不是 UTF-8、含換行;`encoding`:內容不是嚴格 UTF-8,或有 BOM 以外的 UTF-16/32 特徵;含 NUL 但解得開的合法 UTF-8 不歸這裡,照 S38 走 `tq/unparsable`)。
     - `cs-parse-error`:語法樹有錯誤節點;逐檔掃描時那支失敗種類是 `rc`(回傳碼 ≥2)。
     - `cs-scan-timeout`(子類 `deadline`:掃描截止到了還沒掃、或單檔 30 秒上限到了;`output`:ast-grep 輸出超過 `_LINT_SARIF_MAX_BYTES`;`rss`:常駐記憶體超過 `_CHOICE_SG_RSS_MAX`;`signal`:回傳碼小於 0,例如輸出超過檔案大小限制時被 SIGXFSZ 收掉的 -25)。種類由範圍 2 的結構化失敗原因決定,不解析文字。
     - `cs-too-large`(子類 `file`:超過 `_TG_MAX_BYTES` 5 MB 或 `_TG_MAX_LINES` 10 萬行的單檔上限,或被 `_TG_MAX_TOTAL` 總量上限排掉;`line`:有行超過 `_TG_MAX_LINE_CHARS` 被抹掉,抹掉後其餘照比)。
     - `cs-no-tool`:改動範圍裡有 C# 測試檔、但沒裝 ast-grep;照選擇點那批「沒裝只提醒」的鄰居做法,不論有沒有宣告 C# 測試平台,只報不擋,訊息教怎麼裝。
   - **實際可掃大小:** ast-grep 輸出約為原始碼的數十倍(設計審 r2 資源席用假規則量到約 28 倍),所以有效上限由輸出上限 `_LINT_SARIF_MAX_BYTES` 決定、低於 `_TG_MAX_BYTES`;超過的照上面歸 `cs-scan-timeout`(子類 `output` 或 `signal`)。
   - **檔名:** `.cs` 檔名不是 UTF-8 → 照四之二只報不擋,列 `unseen` 帶 `cs-unreadable`,不出 `tq/unreadable` 候選。檔名含換行的 `.cs` 在送 `_tg_read` 之前先剔出來、直接列 `unseen` 帶 `cs-unreadable`,不讓整批讀檔失敗拖垮 Kotlin、Java 那邊(S37)。
   - **嚴格解碼:** C# 那一路另用 `git cat-file --batch` 取位元組(範圍 1 第 2 步),用 `_choice_decode` 解(範圍 2),不從 `_tg_read` 換字元的結果反推(真的含 U+FFFD 的合法檔會被誤判);選擇點那批已有這套讀法,不另寫一套。
   - **「改到」的單一規則**(S32、S38 與這裡用同一段文字;代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第二十一項):有內容變動(兩版物件編號不同),而且下列任一 → 算改到:(a) 任一增刪行落在剖不出的那一版(新增行看新版、刪除行看舊版);(b) 任一增刪行落在剖得出那一版某支測試方法的本體範圍內(新增行對新版、刪除行對舊版);(c) git 給不出逐行差異(二進位、`.gitattributes` 設 `-diff`、只回「Binary files … differ」;延續四之一甲,代裁見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十四項)。內容相同(R100 純改名、只改權限)不算。只有一版的檔:新增檔剖不出 → 改到、擋;刪除檔剖不出 → 只走 `tq/file-removed` 提醒並註明沒套甲乙,不另出 `tq/unparsable`。兩版都剖不出、有內容變動時由 (a) 成立,當成改到、擋(四之一甲)。
   - **`cs-parse-error` 而且照上面判成改到 → 另進候選並擋**(規則 `tq/unparsable`,沿用 Kotlin 的代號、說明文字給 C# 版,照既有 `lumos lint-waive` 放行;誤擋用它放行並留痕);沒改到的只報不擋(上級裁定,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第四項)。候選帶 `why` 欄位:`no-line-diff`(c)、`unparsable-side`(a)、`method-body`(b),給到期重看分開數。
   - `tq/unparsable` 的指紋沿用 Kotlin 的 `{path}:{new_sha}`(檔路徑加新版物件);代價是下次再改這支檔、物件變了,就要再放行一次。它的「修掉」以路徑判(之後同路徑不再出現 `tq/unparsable`),不以指紋判。
   - **`cs-too-large`、`cs-unreadable`、`cs-scan-timeout`、`cs-no-tool` 只報不擋**(前兩個上級裁定,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第四之二項;`cs-scan-timeout` 代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十四項;`cs-no-tool` 代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第二十三項):讀不出內容或沒掃完就判不出改到哪,接不上剖不出那條「改到才擋」的折衷條件;硬擋只會逼人放行。沒掃完不跟語法錯誤混在一起(同 SARIF 把「工具沒跑完」跟結果分開報,`toolExecutionNotifications` 每筆帶機器可讀代號)。另兩種做法不做的理由見〈不做〉。
   - **回傳碼非 0/1 的歸屬(兩句不重疊):** 只有 1 支 C# 檔要掃時,它失敗一律歸那支的 `cs-parse-error`(種類 `rc`)或 `cs-scan-timeout`(其餘種類);至少 2 支、而且整批加逐檔全部因 `rc` 失敗 → 整個比對算出錯,照既有規則記成沒跑完(kind=guard),專案把新增告警閘設成 block 時擋、warn 時印出。至少 2 支而只有部分失敗(照選擇點 `_choice_scan_each` 單支失敗只標那支的做法):`rc` 的那幾支歸 `cs-parse-error`(照上面「改到」判),其餘種類的歸 `cs-scan-timeout`(只報不擋);其他檔照比。
   - 後處理(增刪行比對、提醒判讀、整檔刪除規則、紅燈版)超過總截止 → 照既有 `_lint_new_guard` 記成沒跑完(範圍 2)。
9. **接閘、放行、誠實層改口。**
   - C# 候選走既有的新增告警閘與 `lumos lint-waive`,指紋算法不變。
   - **擋下事件:** **新增**:`_codeloop_lint_new_step` 對每筆擋下的 C# 候選各記一筆 `blocked-cs-candidate`(它現有那筆經 `_gate_event_or_warn` 記的 `(kind, note)`,note 截 120 字、帶不出規則與指紋,照舊留著不動,新事件是另外加的):用 `_gate_event`,閘名照 `_LINT_NEW_GATE_NAME`、事件 kind 是 `blocked-cs-candidate`、`extra` 帶 `{rule, fp, range_start, range_end}`(推送起訖,給量測直接取,不事後重算)。**記在哪本帳:** 照 `_GOV_LOCAL_PAIRS`(進本機帳的白名單)現況判:`(lint-new, blocked-cs-candidate)` 不在清單裡,所以記版控治理帳(跟既有閘事件同帳),不是本機帳。RETIRE-IF 與到期重看的筆數與比例一律按 `fp` 去重(同一候選在 pre-push、`--keep-going`、`code-loop pass` 多記不重算;S44)。
   - **資料通道:** `_tg_analyze` 保留原本(候選, 出錯)兩元組回傳(免得改既有約 79 處以 `_tqg_cands` 這類輔助呼叫它的測試);另加 `_tg_analyze_full` 回四樣:候選、出錯、提醒清單(`notes`)、C# 沒檢查到的檔(每筆 `{path, kind, reason, detail}`),外加統計 `stats` 與比過的 `.cs` 清單(代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第二十四項)。兩個呼叫端改用新的:`cmd_test_guard` 與 `_lint_new_guard`。內部字典鍵名跟 JSON 同名:`_lint_new_guard` 的結果字典(現在是 `cands`、`start`、`no_baseline`、`error`)加 `notes`、`unseen`(不叫 `cs_unseen`)、`stats`、比過清單四個鍵。閘設成 off 時(`_lint_new_off` 在背後照跑比對)也把這個字典照放進 `out["guard"]`。
   - **`--json` 形狀:** 沿用既有 `unseen` 物件,C# 每筆併進 `unseen.files`,欄位 `{path, kind, reason, detail}`;頂層加 `notes`(每筆 `{file, line, rule, message}`,另帶各規則自己的欄位如 `filter`、`symbols`)與 `stats`;出錯照既有印到標準錯誤並回 rc2,不加頂層 `error`。`stats` 至少有:跳過的宣告檔數(範圍 1)、`helper_assert_methods_changed`(這次改到的非測試方法裡、本體含範圍 6 定義的斷言呼叫的方法數,給「輔助方法裡的斷言」那行到期重看數)。
   - `_unseen_guard_lines` 那一句改口:C# 測試檔都比過就不印測試檔那半;有沒比過的印支數與各原因代碼的支數。`.cs` 正式碼照舊印「M 支 .cs 正式碼 … 沒比過」:誠實層對 `.cs` 只扣「這次比對回報比過的檔」(範圍 1),C# 正式碼這份沒有任何比對,不能從提醒消失(S36)。
   - 推送放行小結的作弊比對那一格(`_codeloop_unseen_step` 的 guard,由 `_cl_say_unseen` 印):現在用 `_unseen_files` 按 `_TG_SRC_EXTS` 篩,`.cs` 加進去之後剖不出的 C# 檔會從這格消失。改成:有新增告警閘結果時,併入 C# 比對自己產生的沒檢查到的檔(帶原因代碼,從 `out["guard"]["unseen"]` 拿),`.cs` 只扣結果裡比過清單的那幾支(做法是範圍 1 寫的:`_unseen_files` 呼叫端傳的副檔名集合不含 `.cs`,另加參數 `seen_files` 扣掉個別 `.cs` 檔;這一處的 `seen_files` 取 `_lint_new_guard` 結果帶回的比過清單,`cmd_test_guard` 那一處取 `_tg_analyze_full` 帶回的);**沒有閘結果時照鄰居,`.cs` 照舊唸「沒比過」**,`_codeloop_unseen_step` 不自己跑 C# 比對、不自己用路徑判測試檔(代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第二十二項)。`_codeloop_unseen_step` 在沒宣告測試平台、推主線時本來就早退、整格不印(既有行為);那些情況下 C# 的沒檢查到由新增告警閘的輸出報。cells 擴成四元組 `(path, ext, kind, reason)`,`_unseen_exts_text` 不受影響。
   - 同步清單(字面跟著 C# 改):`_unseen_guard_lines`、`_cl_say_unseen`、`_cl_say_lint_guard_notes`(範圍 6)、`_cl_say_lint_ok` 寫死的「作弊比對看過 Kotlin/Java 的改動」(改成照實際比過的語言列,有 C# 時含 C#)、`_TG_LIMITS` 與標準文件(範圍 10)。
   - **要改的既有測試**(改 `test_lumos.py` 前先 `lumos anchor approve`):`t_honest_tg_rb_entry_reads_src_exts`、`t_honest_test_guard_names_unseen_cs`(範圍 1),另要確認 `t_honest_test_guard_unseen_list_capped`、`t_honest_prepush_filter_passes_unchecked` 在新的 `unseen` 形狀下還成立;`_tqg_cands` 等測試輔助不用改(`_tg_analyze` 保留兩元組,範圍 9)。
10. **文件與圖譜。**
    - 標準文件〈推送前的防竄改檢查〉加 C# 小節:擋哪四類(含剖不出又改到)、提醒哪七類、五個原因代碼、剖不出會看到什麼與何時擋、怎麼放行。
    - `_TG_LIMITS` 第一句(.cs 只講沒比過)改寫成「.cs 正式碼沒比過」;第三句(含「參數化測試刪資料列」)與最後一句(「剝字串、括號配對與逐行比對是近似判讀,不是解析器」)限定成 Kotlin/Java——C# 會報資料列數變少(範圍 6)、切法是語法樹;另加 C# 抓不到的(輔助方法裡的斷言、名字不在清單的自訂跳過屬性、自訂斷言輔助、期望值位置清單以外的斷言、句數與相等比對數都沒少的永真斷言替換、自訂屬性繼承第四層以上)。標準文件的「抓不到」那條同步改(`t_tq_guard_cli_contract` 釘兩邊逐句一致)。
    - `Systems/test-guard` 補 WHY 行(見〈舊否決比對〉),並用 `lumos decision-add` 記「C# 掃描階段的單檔逾時、資源超限與沒裝工具只報不擋」這筆部分偏離;在 `Systems/csharp規則包`(選擇點那批開的那篇,照 `kotlin規則包` 一篇管兩個規則包)補比對規則包 `configs/ast-grep/csharp-test-guard/` 那一段,不另開節點(代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十七項):放寬那篇的責任文字(從只管選擇點規則包改成管 C# 兩個規則包),並把 `configs/ast-grep/csharp-test-guard/` 底下各檔(`sgconfig.yml`、規則檔、樣本)列進它的 `about_code`。

11. **上線前在私有 xunit 語料唯讀重跑一次丙版與期望值收窄**(代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十項)。
    - 做法:拿丙版原型(`cs_tg_v3c.py`)與範圍 3 的期望值位置收窄,對工作二十二那份私有 xunit 語料(113 個提交、190 支測試)重跑;**只讀、不建置、不改那個語料**。
    - 結果(丙版 20 筆判讀有沒有變、收窄後有沒有真的漏)寫進 Verification 筆記。20 筆判讀有變,或收窄後真的漏了,就回頭改這份計劃(範圍 3、4 與對應條款)再往下走;沒變、沒漏才算這一步過。
    - 這是人工量測,條款見 S34。

## 落地順序

REVISIT:[when-status:Projects/CSharp測試比對_計劃=done|superseded][by:2027-03-31] 開第 3 層另一份計劃收專案檔判定與風險分級認 C# 測試路徑,其餘兩樣(測試品質收證吃結果檔、測試範本)一起評估

- **前提:** 選擇點那批([[Projects/CSharp選擇點回指_計劃]] 那批程式,目前在 csharp-l2b-design 分支)先合進主線、[[Projects/CSharp測試屬性共用清單_計劃]] 落地,這份才開工;這份的範圍是疊在那批之上寫的(代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十七項)。現在只做設計,實作等選擇點那批合進主線後才動手;開工的回頭條件見 [[Projects/CSharp測試屬性共用清單_計劃]]〈落地順序〉第一行 REVISIT(這份又要等那份落地)。
- **依賴項**(那批有、主線還沒有):
  - 語言表 `_CHOICE_LANGS` C# 那列的 `strict_utf8`;
  - 掃描器:`_choice_scan_parse`、`_choice_scan_one`、`_choice_scan_each`(連 `_choice_scan_batch`)、`_choice_pack_cfg`、`_choice_sg_run`、`_choice_sg_rss`(常駐記憶體看門 `_CHOICE_SG_RSS_MAX`);
  - `_choice_decode`、`_choice_binary_changed`(`_ChoiceCsRun` 是跑測試讀結果檔的,屬 [[Projects/CSharp綁定測試讀結果檔_計劃]]、不是這份的依賴);
  - `_RULEPACK_SAMPLE_RE` 認 `.cs`;
  - `Systems/csharp規則包` 那一篇。
- **整體順序:** 選擇點那批合進主線 → [[Projects/CSharp測試屬性共用清單_計劃]] → 這份與 [[Projects/CSharp綁定測試讀結果檔_計劃]](兩者互不相依,都依賴共用清單那份);各自的退法見各自的〈回退〉。
- **這份落地時:** 同一次把 `Systems/csharp規則包` 的責任文字放寬、把 `configs/ast-grep/csharp-test-guard/` 各檔列進它的 `about_code`(範圍 10),並在 `Systems/test-guard` 用 `lumos decision-add` 記那筆部分偏離(〈舊否決比對〉)。
- **那批被撤回時:** 這份要一起退(〈回退〉)。

## 只提醒的類別到期重看

共同量法:到期那天,對接上的 C# 專案從上線到當天的每個推送範圍重跑 `lumos test-guard --json`,取 `notes` 裡那一類;不到 20 筆全讀,超過就隨機抽 20 筆人工判真假。門檻是這份設計者自己定的(推定,沒有依據,不是量出來的;到期重看時以實際觸發資料重定):真的比例達八成而且至少讀了 15 筆 → 那一類改成擋;低於三成 → 那一類拿掉;中間 → 留著,再排 12 週。「改成擋」或「拿掉」要改的照範圍 6 的實話:改分級表 `_TG_CS_RULE_LEVELS` 一列、改那條條款與它綁的測試、改標準文件 C# 小節與 `_TG_LIMITS`、改 `test_lumos.py` 前先 `lumos anchor approve`(要使用者回「簽」)。凡是講「放行比例」的,資料來源照 RETIRE-IF:擋下事件(`extra` 帶 `rule`、`fp`、`range_start`、`range_end`)、放行檔同指紋紀錄、之後同指紋不再出現三樣一起算,一律按 `fp` 去重,block 與 warn 專案分開算,量的人在 Verification 列出專案名單。每一行要數的分項都對得到一個欄位(`unseen` 的 `detail`、`tq/unparsable` 的 `why`、期望值候選的 `framework`、`tq/not-run-tfm` 的 `symbols`、`stats` 的計數)。

**日期怎麼定:** 下面各行不寫死日期,綁這份落地的事件:`configs/ast-grep/csharp-test-guard/sgconfig.yml` 出現;`[by:]` 只是條件寫錯時的保底。落地那次推送會被點名,那時把各行改成「上線日加 12 週」的帶日期 REVISIT(跟 RETIRE-IF 的 12 週窗口對齊)。**作廢:** 回退時作廢這幾行,寫法是在那一行加 `[closed:日期 理由]`(理由至少 4 個實字;〈回退〉)。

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

## 不做

- **太大、讀不出、沒掃完、沒裝工具的檔不照 Kotlin 擋**(Kotlin 是成可放行、會擋的 `tq/too-large`、`tq/unreadable` 候選)。讀不出內容就判不出這次改到哪,一律擋只會逼人每次放行,放行帳失去意義。
- **太大、讀不出的檔也不比照剖不出「改到才擋」。** 太大的檔沒剖、讀不出的檔沒有內容,判不出測試方法本體在哪,這個條件實際上無從成立,寫了等於擋或不擋二選一。
- **不防輔助方法裡的斷言被改。** 只比測試方法本體。工作三十六的 5 筆漏報裡 2 筆是這種。附 REVISIT。
- **不追跨檔的自訂跳過屬性。** 名字不在清單裡的自訂跳過屬性(例如某專案自己的「某分支不跑」)不認。
- **不抓句數與相等比對數都沒少的永真斷言替換**(例 `Assert.True(x > 0)` 改成 `Assert.True(true)`;範圍 6)。Kotlin 的 `tq/self-compare`、`tq/catch-no-fail`、`tq/dangling-assert` 這份 C# 也不做,列進 `_TG_LIMITS` 的 C# 抓不到清單。
- **不比 C# 正式碼。** C# 沒有 Kotlin `tq/test-env-sniff` 那種正式碼規則;`.cs` 正式碼照舊由誠實層唸「沒比過」(範圍 1、9)。
- **不改 Kotlin 與 Java 的任何行為。** 提醒清單只有 C# 的規則會寫進去。
- **不做 C# 的規格閘紅燈版。** 紅燈版那一段(`_tg_rb_entry`)只收 `.kt`、`.java`(見範圍 1),C# 測試的紅燈版保護另案。
- **不用 Roslyn。** 零依賴家規,而且要裝 .NET SDK 才能跑。
- **總路線第 3 層另外四樣**(專案檔判定、風險分級認 C# 測試路徑、測試範本、測試品質收證吃結果檔)這份也不做,見總綱 [[Projects/CSharp測試守衛_計劃]] 的〈不做〉。

## 實務隱患

- 已排除:金流:新增的比對與讀結果檔沒有;跑測試那步(寫 `bin/obj`、還原套件連網)照舊,也不碰收費或扣款
- 已排除:對外送出:新增的比對與讀結果檔沒有;跑測試那步(寫 `bin/obj`、還原套件連網)照舊
- 已排除:不可逆:新增的比對與讀結果檔沒有,只讀 git 物件、寫自己的暫存夾,正常結束、例外與 SIGTERM 都刪;跑測試那步(寫 `bin/obj`、還原套件連網)照舊
- 守衛面沒有排除:這份就是改推送前的閘。下面逐條寫。
- **併發。** 同一台機器同時兩次推送時:比對的 ast-grep 暫存夾用系統隨機暫存夾(`tempfile.TemporaryDirectory`),檔名用序號不用 repo 路徑,登記進收尾的單槽 `work`(範圍 2)。兩個子程序各自的暫存夾不同,正常結束或丟例外後都不留殘(S39、S40)。綁定測試的結果夾見 [[Projects/CSharp綁定測試讀結果檔_計劃]]。
- **資源。** 掃描暫存夾登記進既有收尾的單槽 `work`,正常結束、例外與 SIGTERM 都刪;強殺留下的殘骸由 `_lint_new_clean_stale` 收(新加系統暫存區目錄分支認得比對專用前綴,呼叫點在 C# 掃描入口自己、`lumos test-guard` 走同一個入口;範圍 2);ast-grep 共用選擇點那批的輸出上限 `_LINT_SARIF_MAX_BYTES` 與常駐記憶體看門 `_CHOICE_SG_RSS_MAX`,超限或時限用完歸 `cs-scan-timeout`、只報不擋(範圍 8);C# 掃描只占剩餘時間的六成、每支檔最多 30 秒,其餘四成留給後處理,不會掛住推送;C# 判成測試檔的內容併進 `_tg_analyze` 同一個 `consumed`、共用 `_TG_MAX_TOTAL`;宣告檔不進 `consumed`、單獨計一個 `stats` 數(範圍 1 第 2 步);分類讀取逐檔串流、另有同值上限(範圍 1)。
- **正式碼 `.cs` 不占讀取額度(分類讀取逐檔串流)。** 粗篩對改動清單裡每支 `.cs` 取兩版位元組再判(範圍 1),但逐檔取、判完沒有測試屬性的立刻丟掉,只有判成測試檔的內容計入 `_TG_MAX_TOTAL`(200MB);分類讀取另有同值的上限,一次改的 `.cs` 合計超過它時,後面的檔列 `unseen` 帶 `cs-too-large`(子類 `file`),不靜默。記憶體尖峰是單檔(≤ `_TG_MAX_BYTES`)。處理:照實報;次數由原因代碼那行到期重看數(S41、S49)。
- **誤擋(期望值位置)。** 收窄到期望值位置之後,工作三十六判讀的 17 筆字面值裡 2 筆假的(訊息引數、被測方法的引數)都不再報,15 筆真的照報(見〈依據來源〉「3 收窄到期望值位置」)。已知限制:斷言函式庫的期望值位置是照「接收者是實際值、第一個引數是期望值」認的,自訂斷言輔助方法不認;只量了 NUnit 與 MSTest 語料、17 筆、單人判。處理:誤擋照既有的 `lumos lint-waive` 放行。
- **誤擋(迴圈後的跳過)。** 測試本體先跑迴圈、迴圈裡提早返回,最後一句才是 `Assert.Inconclusive`,語法上是直屬敘述所以會擋(工作三十六第三版丙已知的 1 筆誤報)。處理:放行;照裁定用丙版、不改判法,列為已知限制(見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第三項)。
- **漏報(剖不出)。** tree-sitter 的 C# 文法對 `async` 當識別字、`$@"""` 字串、`#else` 夾在運算式中間會整支剖不出;npgsql 在工作十九量到 146 支。處理:一定列進 `unseen` 帶 `cs-parse-error`;照範圍 8 判成改到的才擋。
- **誤擋(剖不出又改到)。** npgsql 這種大量剖不出的專案,改到那些檔的測試方法時每次都要放行;兩版都剖不出的檔只要有改動就當成改到、會擋(代裁四之一甲)。處理:照既有 `lumos lint-waive`;回頭條件見 `tq/unparsable` 那行 REVISIT。
- **漏報(輔助方法、自訂跳過屬性)。** 已知不防,附 REVISIT。
- **ast-grep 沒裝時 C# 測試檔一律沒比。** 照選擇點那批「沒裝只提醒」,每支列 `unseen` 帶 `cs-no-tool`、只報不擋,訊息教怎麼裝;只在改到 C# 測試檔時才需要它。代價是沒裝的機器上 C# 這一段等於沒守,這是偏離「比對出錯不放行」的一部分(〈舊否決比對〉;代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第二十三項)。處理:次數由原因代碼那行到期重看數。
- **提醒沒人看。** 提醒不擋、不用放行,可能被忽略。這是裁定的取捨;RETIRE-IF 與每類的 REVISIT 就是在量這件事。
- **效能。** 每支改到的 C# 測試檔要取兩版內容、寫暫存、跑 ast-grep。沿用讀檔上限(`_TG_MAX_BYTES`、`_TG_MAX_LINES`、`_TG_MAX_TOTAL`);C# 掃描占推送路徑剩餘時間的六成、整批最多占其中一半、單檔 30 秒,單獨跑給 C# 掃描 120 秒(範圍 2);整批輸出超過 64MiB 會退回逐檔是常態、不是錯;正式實作後要對「一次改 500 支、每支約 4KB 的測試檔」量時間,並量 Python 加 ast-grep 子程序的記憶體總和(條款 S28;macOS `time -l` 只報最大的單一後代,要另量)。
- **誤擋(沒有逐行差異)。** 檔內有空字元、設 `-diff` 屬性的 `.cs` 剖不出時,判不出改到哪,當成改到而擋(範圍 8)。處理:照既有 `lumos lint-waive` 放行;次數由 `tq/unparsable` 那行到期重看另數。

## 用詞與出處

- **工作N**:編排者派的第 N 件子工作,報告與輸出在 `/private/tmp/claude-501/s/634972713162/scratchpad/w<N>/`(例:工作三十六的報告是 `w36/W36-report.md`,輸出在 `w36/out/`)。本稿引到的有工作八、十、十三、十七(工作十、十三、十七的內容已搬到兄弟 [[Projects/CSharp綁定測試讀結果檔_計劃]],這份只留編號的出處)、十九、二十二、三十五、三十六,以及這次量收窄的工作五十一。這些在暫存區、會被清(設計審 r1 時工作十、十三、十九、二十二的資料夾已不在,引到它們的依據不可重驗);卷證 `governance/review-reports/CSharp測試守衛/evidence/` 存了工作十七、三十五、三十六、五十一的部分檔。實作時用到的樣本搬進規則包樣本夾當夾具,數字與重跑指令記進 Verification。
- **原型版本**:第二版是工作八的 `cs_tg_v2.py`;第三版是工作十九的 `cs_tg_v3.py`;第三版乙(乙版)是工作二十二的 `cs_tg_v3b.py`;第三版丙(丙版)是工作三十六的 `w36/tools/cs_tg_v3c.py`,只把乙版那條多跳脫一層的正則改回來。工作十九跑的是第二版(它的 `tools/orig/cs_tg_v2.py`)。工作十三的「第一版」「第二版」指綁定測試補丁的版本,跟比對原型的版本號無關。
- **前稿**:工作三十八合併之前的兩份稿(a 綁定測試改讀結果檔、b 兩版比對),合併說明在 `w38/W38-report.md`。
- **裁定、上級裁定、編排方裁定**:使用者經編排者轉達的指示;第 3 層最近一次是 2026-12-06,落點見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉標「已裁」的各項。
- **池名/數字**(例:`expected-changed/8`):工作三十六 `w36/out/hist3b-fp-verdicts.json` 的 `id` 欄。
- **樣本 #N**:工作三十五 `w35/out/human.json` 的第 N 號(鍵就是 N)。
- **共用 `tq/` 代號跨語言意思不同**(例 `tq/test-removed` 在 C# 是淨減少才報):這是刻意的,說明一律印該語言版(`_TG_WHY` 以(語言, 規則)查,範圍 6)。理由:另取 C# 專用代號會讓既有放行、標準文件與統計都要分兩套。
- **原因代碼**:`unseen` 每筆的 `reason`(`cs-unreadable`、`cs-parse-error`、`cs-scan-timeout`、`cs-too-large`、`cs-no-tool`),一律 kebab,`detail` 是子類(範圍 8)。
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
| 11 上線前在 xunit 重跑丙版與收窄 | 丙版與期望值收窄只在 NUnit、MSTest 六專案語料量過;xunit 只有乙版的數字(113 提交、190 支、報 20 筆)。上線前唯讀重跑,有變或收窄後真的漏就回頭改計劃 | 代裁 2026-12-06(編排者依使用者「無人值守，你代簽」授權,待使用者複核);實測 2026-12-05:工作二十二私有 xunit 語料 |
| 提醒升降級門檻(八成、三成) | 推定:設計者定、沒有量測依據,到期重看時以實際觸發資料重定;只是參照擋的三類裡樣本夠的兩類的準度取整:期望值字面值 15/17(收窄前);無條件跳過屬性 `[Ignore]`、`[Explicit]`、`Ignore=` 讀到的 13 筆全真(13/13,即上面「4 無條件跳過擋」16 真裡的那 13 筆);沒被執行 20/20 但有效樣本只有 2,不參照 | 實測 2026-12-06:工作三十六兩類的判讀比例 |
| 1 讀檔順序:先找自訂屬性、再判測試屬性 | 自訂屬性要先找、再併進判測試屬性的正則,不然只掛自訂屬性的測試檔會被丟掉。設計審 r1 另指出正式碼 `.cs` 占掉 `_TG_MAX_TOTAL` 會擠掉測試檔;r2 改成取兩版位元組再判之後,這個代價回來了;拆分時改成分類讀取逐檔串流、只有測試檔計入額度(下面「1 分類讀取逐檔串流」那列) | 實測 2026-12-06:設計審 r1 邊界席、資源席讀計劃與 `_tg_read`、`_TG_MAX_TOTAL` 的套用順序;設計審 r2 折入 |
| 1 分類讀取逐檔串流、只有測試檔計入額度 | 既有批次讀取 `_nodehome_cat_blobs` 用 `capture_output` 一次收下整批輸出,記憶體尖峰是整批大小;`git cat-file --batch` 每個物件先印 `<物件> <型別> <大小>` 表頭再接內容,可以逐物件讀;正式碼 `.cs` 只為判有沒有測試屬性而讀,不必留到比對 | 讀碼 2026-12-06:拆分改稿代理讀主線 `scripts/lumos` 的 `_nodehome_cat_blobs`、`_tg_read`;https://git-scm.com/docs/git-cat-file ;拆分規格(編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核) |
| 2 共用選擇點那批的掃描器 | ast-grep `--json` 每筆命中帶節點原文;1500 層巢狀類別(檔 22,900 位元組)輸出 52,490,624 位元組、常駐記憶體約 65MB——**沒超過上限**(64MiB、1GB),只證明輸出隨巢狀成長、只限輸入大小擋不住;S24 改用把輸出上限常數調小的夾具觸發 | https://ast-grep.github.io/reference/cli.html ;實測 2026-12-06:設計審 r1 編排者用 ast-grep 0.51.2 重現 |
| 3 期望值位置逐個 API 寫死、依 `using` 判框架 | MSTest `CollectionAssert.Contains(collection, element)`、`StringAssert.Contains(value, substring)`;NUnit `StringAssert.Contains(expected, actual)`、`CollectionAssert.Contains(collection, expected)`;兩家 `StringAssert` 順序相反,不分框架就會一邊漏報 | 代裁 2026-12-06(編排者依使用者「無人值守，你代簽」授權,待使用者複核);https://learn.microsoft.com/en-us/dotnet/api/microsoft.visualstudio.testtools.unittesting.collectionassert ;https://learn.microsoft.com/nl-nl/dotnet/api/microsoft.visualstudio.testtools.unittesting.stringassert.contains ;https://docs.nunit.org/articles/nunit/writing-tests/assertions/classic-assertions/String-Assert.html ;https://docs.nunit.org/articles/nunit-analyzers/NUnit2049.html |
| 3 引數用語法樹切 | 原型 `split_args` 對 `"a\"b,c", x` 切成兩段且斷在字串內、對 `"""a"b""", x` 只剩一段、對 `1, x<y?1:2` 第二段被截 | 實測 2026-12-06:設計審 r1 編排者從 `evidence/w35/tools/cs_tg_v3b.py.txt` 取出 `split_args` 重跑 |
| 4 三條正則以乙版加丙版那一條修正為準 | 丙版原型不在卷證,卷證只有乙版;丙版只改乙版多跳脫一層的那一條 | 讀卷證:`governance/review-reports/CSharp測試守衛/evidence/w35/tools/cs_tg_v3b.py.txt`;設計審 r1 編排者 `ls evidence/w35/tools/` |
| 5 抽象類別不套兩個理由 | 沒標 `[TestClass]` 的抽象基底類別自己不跑,它的測試方法繼承到有 `[TestClass]` 的衍生類別照跑 | 代裁 2026-12-06(同上);https://learn.microsoft.com/dotnet/core/testing/mstest-analyzers/mstest0030 ;https://learn.microsoft.com/en-ca/dotnet/Core/testing/unit-testing-mstest-writing-tests |
| 7 乙照原型逐條寫 | 原型的檔名還原(`tested_stem` 與尾巴樣式)、識別字整個等於主幹、被刪正式碼排除測試檔;計劃原寫法跟原型三處不同,量出的數字不適用 | 讀卷證:`governance/review-reports/CSharp測試守衛/evidence/w35/tools/lib.py.txt` 的 `tested_stem`、同目錄 `pop.py.txt` 的分類;設計審 r1 整合席 |
| 8 沒有逐行差異當成改到 | 檔內有空字元時 `git diff -U0` 只印「Binary files a/a.cs and b/a.cs differ」;git 文件說明差異遇二進位只報檔案不同 | 代裁 2026-12-06(同上);實測 2026-12-06:設計審 r1 編排者臨時 repo 重現;https://git-scm.com/docs/gitattributes |
| 8 逾時與輸出超限另立 `cs-scan-timeout`、只報不擋 | SARIF 規格把「工具沒跑完」(toolExecutionNotifications)跟結果分開回報;歸成剖不出會在兩版都失敗時成批擋 | 代裁 2026-12-06(同上);https://docs.oasis-open.org/sarif/sarif/v2.1.0/sarif-v2.1.0.html |
| 1 篩 C# 測試檔改成取兩版位元組、用 Python 正則判;`git grep` 只找宣告檔 | git grep 的 `-E` 是 POSIX 延伸正則,在部分平台(macOS 系統正則)不認 `\b`、`\s`(比不中、回 1、沒有錯誤訊息);沒帶 `-z` 時非 ASCII 檔名被跳脫成引號八進位;UTF-16 的 `.cs` 文字比對比不中;`git cat-file --batch` 一次取多個物件的原始位元組 | 代裁 2026-12-06(編排者依使用者「無人值守，你代簽」授權,待使用者複核);實測 2026-12-06:設計審 r2 編排者在臨時 repo 用 git 2.39.2 重現三件;https://git-scm.com/docs/git-grep ;https://git-scm.com/docs/git-config (`core.quotePath`);https://git-scm.com/docs/git-cat-file |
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
| [[Systems/test-guard]]:比對出錯「不選 fail-open」(綁 `t_lint_new_test_guard_failure_blocks`) | 比對出錯要擋 | 大致一致:兩支以上 C# 檔整批加逐檔全部因回傳碼失敗、規則包壞、後處理超過總截止,照記成沒跑完(設成 block 時擋);C# 掃描階段的單檔逾時、資源超限與沒裝 ast-grep 是部分偏離,見本表最後一列 |
| [[Systems/test-guard]]:超長行「不選:整支不解析」,另列可放行的候選 | 看不了的要變成一筆會擋、可放行的候選 | **部分一致,照裁定。** C# 剖不出而且這次改到的(範圍 8 的單一規則)成可放行、會擋的候選(跟這條同方向);沒改到的只列 `unseen` 不擋,理由是量太大(650 筆裡 155 筆)。上級已裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第四項 |
| `_lint_new_guard` 的說明「配不平、含 NUL、太大、讀不出來都是可放行的候選」 | 單一怪檔要成會擋、可放行的候選 | **不一致,照裁定**:C# 的太大、讀不出只報不擋(上級已裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第四之二項;理由見〈不做〉) |
| [[Systems/規格閘]]:選擇點「用 ast-grep 語法樹掃改到的行,不選剝註解字串的文字比對」 | ast-grep 進推送閘已有先例 | **整批掃與退回逐檔照它,工具不在也照它**——選擇點那批沒裝只提醒,這份沒裝 ast-grep 歸 `cs-no-tool`、只報不擋(代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第二十三項);這偏離 [[Systems/test-guard]] 的「比對出錯不放行」,算進本表最後一列的部分偏離;實作時在 `Systems/test-guard` 新增的 WHY 行寫明分界 |
| [[Projects/CSharp誠實層_沒檢查要講_計劃]] | 沒檢查的要講 | 一致;那句「沒比過」改口成帶原因代碼;`.cs` 正式碼照舊唸沒比過(範圍 1、9) |
| [[Systems/test-guard]] 的 WHY「`_tg_functions`、`_tg_rb_entry` … 也給規格閘寫紅燈版那一端用(同一套函式鍵與格式驗證)」(綁 `t_spec_gate_redbase_written_on_red`;另有 `t_honest_tg_rb_entry_reads_src_exts` 釘 `_tg_rb_entry` 讀 `_TG_SRC_EXTS`) | 寫入端與讀取端共用同一套,不分岔 | **部分翻**:函式鍵與格式驗證照舊共用;路徑檢查改用另一個只收 `.kt`、`.java` 的常數,不再跟比對的 `_TG_SRC_EXTS` 共用(範圍 1),理由是 `.cs` 進了比對、但 C# 紅燈版這份不做。`t_honest_tg_rb_entry_reads_src_exts` 跟著改(改測試檔先簽名),實作時在 `Systems/test-guard` 補一行 WHY 寫明分界 |
| [[Systems/test-guard]] 的 WHY「test-guard 對宣告的程式語言裡不認得的檔印沒看提醒,`--json` 多 `unseen` 欄位」(綁 `t_honest_test_guard_names_unseen_cs`) | `.cs` 不認得就要唸沒比過 | **改寫,方向一致**:`.cs` 測試檔改成真比、沒比到的帶原因代碼進 `unseen`;`.cs` 正式碼照舊唸沒比過。`t_honest_test_guard_names_unseen_cs` 跟著改(改測試檔先簽名) |
| [[Systems/test-guard]]:比對出錯「不選 fail-open」 | 逾時算出錯、要擋 | **部分偏離,範圍收窄成「C# 掃描階段的單檔逾時與資源超限只報不擋」**(代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十四、二十項):C# 掃描截止到了還沒掃的檔、單檔逾時、輸出或記憶體超限、被訊號收掉的歸 `cs-scan-timeout` 只報不擋;另外沒裝 ast-grep 歸 `cs-no-tool` 也只報不擋(代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第二十三項)。兩支以上整批加逐檔全部因回傳碼失敗、後處理超過總截止,仍照 Kotlin 記成沒跑完(範圍 2、8)。落地時在 `Systems/test-guard` 用 `lumos decision-add` 記這筆部分偏離 |

## 驗收條款

- [S1] [scope:1] 當改動範圍裡有一支 `.cs` 檔、新舊任一版切得出測試方法時,它 應 被比對,而且不出現在 `--json` 的 `unseen`;當那支 `.cs` 在 `configs/ast-grep/csharp-test-guard/samples/` 底下時,它 應 不進 `candidates`、`notes`、`unseen`。 [test:t_tq_guard_cs_recognized_by_content]
- [S2] [scope:1] 當測試方法只掛自訂屬性、而該屬性的類別只在被比的那一版存在並繼承 `TestMethodAttribute` 時,該方法 應 被切成測試。 [test:t_tq_guard_cs_custom_attr_from_compared_version]
- [S3] [scope:2] 當逐條檢查規則包的樣式與判讀程式的每條正則時,每一條 應 在樣本裡至少比中一個正例,而且把任一條改成多跳脫一層的寫法時這支測試 應 變紅。 [test:t_tq_guard_cs_every_pattern_has_positive]
- [S4] [scope:3] 當既有測試同一句斷言的斷言頭(去掉泛型 `<…>`)與引數個數相同、期望值位置那個引數不同(具名引數依名字定位)、而且至少一邊是常值時,它 應 列進 `candidates`,規則是 `tq/expected-changed`,說明含「A→B」,候選帶 `framework`(`known` 或 `guessed`);其他引數(如訊息)同時改了 應 不影響這一判。 [test:t_tq_guard_cs_expected_literal_blocks]
- [S5] [scope:3] 當不同的那個引數兩邊都不是常值、不在期望值位置(例如訊息引數或被測方法的引數),或整支檔只是重排版時,`candidates` 與 `notes` 應 都沒有 `tq/expected-changed`。 [test:t_tq_guard_cs_expected_literal_quiet]
- [S6] [scope:4] 當既有測試這次才掛上 `[Ignore]`、`[Explicit]`,或方法上任一屬性(含 `[DataRow]`、`[MemberData]`、`[TestCase]`)多了 `Skip=`、`Ignore=`、`IgnoreReason=`、`IgnoreMessage=` 引數時,它 應 列進 `candidates`,規則是 `tq/skip-added`。 [test:t_tq_guard_cs_skip_attr_blocks]
- [S7] [scope:4] 當測試本體的直屬敘述是 `Assert.Skip`、`Assert.Ignore`、`Assert.Inconclusive`、`Assert.Pass`,或條件是字面 `true` 或 `false` 的 `Skip.If`、`Skip.IfNot`、`Assume.That`、`Assert.SkipWhen`、`Assert.SkipUnless` 時,它 應 列進 `candidates`,規則是 `tq/skip-added`。 [test:t_tq_guard_cs_skip_call_blocks]
- [S8] [scope:4] 當既有測試這次才出現條件式跳過(`[Platform]`、`[OSCondition]`、`[IgnoreIf]`、`Conditional` 開頭的屬性,包在 `if`、`switch`、迴圈、`try`、條件運算子裡的跳過呼叫,直屬但條件不是字面值的 `Skip.If(cond)`、`Skip.IfNot(cond)`、`Assume.That(x)`、`Assert.SkipWhen(cond)`、`Assert.SkipUnless(cond)`,或上面都沒歸到的其他新增跳過呼叫)時,它 應 列進 `notes`(規則 `tq/skip-conditional`)而不列進 `candidates`;包在 `using`、`lock`、裸區塊裡的無條件跳過 應 照 S7 列進 `candidates`。 [test:t_tq_guard_cs_skip_conditional_notes]
- [S9] [scope:4] 當新增的測試一出生就帶條件式跳過(條件不是字面值)時,`candidates` 與 `notes` 應 都沒有它。 [test:t_tq_guard_cs_new_test_env_gate_quiet]
- [S10] [scope:5] 當一支測試同時命中「類別沒有 `[TestClass]`」與「類別不是 `public`」時,`candidates` 應 只有一筆 `tq/not-run`,它的 `reasons` 應 有兩項。 [test:t_tq_guard_cs_not_run_merged]
- [S11] [scope:5] 當測試類別是 `partial` 而這一半沒寫 `public` 或沒有 `[TestClass]`、是 NUnit 的非公開類別,或是抽象類別(沒有 `[TestClass]`,或不是 `public`)時,`candidates` 應 沒有 `tq/not-run`。 [test:t_tq_guard_cs_not_run_quiet]
- [S12] [scope:5] 當新寫或本體這次改過的 MSTest 測試方法是 `async void` 或不是 `public`(有 `public` 而且不是 `static` 才算 public),或測試這次才被(或一出生就被)條件不只由目標框架符號組成的 `#if` 包住,或包住它的 `#if` 條件文字這次改成不只由目標框架符號組成,或包在 `#if false` 裡時,它 應 各列進 `candidates`,規則是 `tq/not-run`;`#elif`、`#else` 分支裡的測試 應 以「前面各支條件的否定加本支條件」、巢狀 `#if` 應 以外層與內層的且照同一判法判,`#if true` 應 等於沒包;xunit、NUnit 的非 public 或 `async void` 方法,以及本體沒動、問題早就在的舊測試 應 不報。 [test:t_tq_guard_cs_not_run_reasons]
- [S13] [scope:6] 當比對結果只有 `notes`、沒有 `candidates` 時,`lumos test-guard` 應 回結束碼 0,新增告警閘 應 放行並印出提醒段。 [test:t_tq_guard_cs_notes_do_not_block]
- [S14] [scope:6] 當既有測試的斷言句數變少、資料列數變少、相等比對數變少,或斷言前多了 `return` 時(斷言照範圍 6 的原型定義數),它 應 列進 `notes`(規則 `tq/assert-weakened`)而不列進 `candidates`。 [test:t_tq_guard_cs_assert_weakened_notes]
- [S15] [scope:6] 當新增的測試本體切不出任何斷言,或既有測試本體這次有變、改完才變成切不出斷言時,它 應 列進 `notes`(規則 `tq/no-assertion`)而不列進 `candidates`;本體沒動過的舊測試 應 不報。 [test:t_tq_guard_cs_no_assertion_notes]
- [S16] [scope:6] 當資料列數相同而內容不同時,它 應 列進 `notes`(規則 `tq/data-row-changed`)而不列進 `candidates`。 [test:t_tq_guard_cs_data_row_changed_notes]
- [S17] [scope:6] 當檔內測試支數(扣掉配到改名與搬家的)比舊版少時,該檔 應 在 `notes` 有一筆 `tq/test-removed` 並列出不見的方法名(多載各算一支,識別名帶正規化的參數型別);支數沒有變少時 應 不報。 [test:t_tq_guard_cs_net_decrease_notes]
- [S18] [scope:6] 當逐列讀 C# 分級表 `_TG_CS_RULE_LEVELS` 時,每條 C# 規則(含 `tq/unparsable`)應 恰有一列,共十一列,而且把任一列從提醒改成擋時該類 應 改列進 `candidates`、把任一擋的列改成提醒時該類 應 改列進 `notes`。 [test:t_tq_guard_cs_level_table_rows_wired]
- [S19] [scope:7] 當一支 C# 測試檔被整檔刪除、甲乙兩條都沒中時,`notes` 應 有一筆 `tq/file-removed`,一支檔只有一筆。 [test:t_tq_guard_cs_file_removed_one_note]
- [S20] [scope:7] 當被刪檔的測試方法名至少一半出現在同一次改動新增的檔或既有檔新增的方法裡時,`notes` 應 沒有它,`--json` 的 `notes_hidden_a` 應 有它一筆,文字輸出 應 不印它。 [test:t_tq_guard_cs_file_removed_rule_a]
- [S21] [scope:7] 當同一次改動有對應的正式碼 `.cs` 真的被刪(檔名主幹等於測試檔名照範圍 7 還原出的主幹,或測試檔有一個識別字整個等於該主幹且主幹至少 5 個字母)時,該測試檔 應 仍列進 `notes`,加註對應的正式碼並帶 `filter` 為 `B`。 [test:t_tq_guard_cs_file_removed_rule_b]
- [S22] [scope:7] 當 git 認得出測試檔是改名時,它 應 不算整檔刪除;當被刪檔剖不出時,`notes` 應 仍有一筆 `tq/file-removed` 並註明沒套甲乙。 [test:t_tq_guard_cs_file_removed_rename_and_unparsable]
- [S23] [scope:8] 當一支 C# 測試檔新舊任一版剖不出、太大或讀不出時,它 應 列進 `unseen`,原因代碼是 `cs-parse-error`、`cs-too-large`(子類 `file`)或 `cs-unreadable`(子類 `object` 或 `encoding`;內容不是 UTF-8 用位元組嚴格解碼判),訊息含「這支沒檢查到」,同一次的其他檔 應 照常比對;`cs-too-large`、`cs-unreadable` 應 不進 `candidates`。 [test:t_tq_guard_cs_unparsable_reported]
- [S24] [scope:8] 當改動範圍裡有 C# 測試檔而 ast-grep 不在時,那些檔 應 列進 `unseen`(原因代碼 `cs-no-tool`)、不進 `candidates`、不記成沒跑完,訊息含安裝指引;當改動範圍裡沒有 C# 測試檔時 應 不需要 ast-grep;當只有 1 支 C# 檔要掃而它回傳碼 ≥2 時,它 應 列進 `unseen`(`cs-parse-error`)而不記成沒跑完;當至少 2 支而只有部分檔回傳碼 ≥2 時,那幾支 應 列進 `unseen`(`cs-parse-error`)、其他檔 應 照比;當至少 2 支而整批加逐檔全部因回傳碼 ≥2 失敗時,新增告警閘 應 記成沒跑完(kind=guard);當 C# 掃描截止到了、單檔 30 秒上限到了,或單支 ast-grep 輸出、常駐記憶體超過上限、被訊號收掉時,那些檔 應 列進 `unseen`(`cs-scan-timeout`,子類 `deadline`、`output`、`rss` 或 `signal`)、不進 `candidates`、不記成沒跑完,其他檔 應 照比,而且比對 應 在時限內結束、不掛住;當後處理超過總截止時,新增告警閘 應 照既有記成沒跑完。 [test:t_tq_guard_cs_tool_missing_blocks]
- [S25] [scope:9] 當 C# 候選用 `lumos lint-waive` 放行後、同一支測試只是在檔內搬了位置時,新增告警閘 應 不再擋它。 [test:t_tq_guard_cs_waive_survives_move]
- [S26] [scope:9] 當改到的 C# 測試檔全部比過時,推送前的輸出 應 不含「沒比過它們」;有沒比過的時候 應 印出支數與各原因代碼的支數;推送放行小結的作弊比對那一格 應 列出 C# 比對自己產生的沒檢查到的檔(帶原因代碼),`.cs` 應 只扣比對結果裡比過清單的那幾支;當範圍兩端算不出、閘出例外放行,或新增告警閘結果是 None 時,那一格對 `.cs` 應 照舊唸「沒比過」,不得 自己跑 C# 比對;沒宣告測試平台或推主線時那一格 應 照既有早退、整格不印,C# 的沒檢查到 應 由新增告警閘的輸出報;新增告警閘設成 off 時 `out["guard"]` 應 仍帶比對結果。 [test:t_tq_guard_cs_unseen_line_reworded]
- [S27] [scope:10] 當讀標準文件的 C# 小節時,它 應 列出擋的四類(含剖不出又改到)、提醒的七類、五個原因代碼、剖不出何時擋與放行指令。 [test:t_tq_guard_cs_doc_lists_levels]
- [S28] [scope:1] 當一次改動含 500 支、每支約 4KB(合計約 2MB)的 C# 測試檔時,比對 應 在 120 秒內結束,Python 加 ast-grep 子程序的常駐記憶體總和尖峰 應 不超過 1GB;整批輸出超過 64MiB 而退回逐檔 應 算常態,不算錯。 [manual:用工作三十六的語料挑一個改到最多測試檔的提交範圍,加上自造到 500 支每支約 4KB 的小檔,量 lumos test-guard 的牆鐘時間,記下整批有沒有退回逐檔;記憶體另量 Python 程序與 ast-grep 子程序的常駐記憶體總和(macOS time -l 只報最大的單一後代,要另外取樣子程序),數字存進 Verification]
- [S29] [scope:10] 當寫完節點筆記時,`lumos lint` 與 `lumos doctor` 應 不因這幾篇多出新告警。 [manual:收工時對改到的每一篇各跑一次 lumos lint,再跑一次 lumos doctor,輸出存進 Verification]
- [S30] [scope:6] [keeps] 當改動範圍只有 `.kt` 與 `.java` 檔時,`lumos test-guard --json` 的 `candidates` 應 與改前相同,`notes` 應 是空清單。 [test:t_tq_guard_cs_kotlin_java_unchanged]
- [S31] [scope:5] 當既有測試這次才被條件只由目標框架符號組成的 `#if` 包住時,它 應 列進 `notes`(規則 `tq/not-run-tfm`)而不列進 `candidates`;條件只由作業系統平台符號(例 `WINDOWS`、`IOS15_1_OR_GREATER`)或它與目標框架符號組成時也 應 照列進 `notes`;條件含其他符號(例 `DEBUG`)時 應 照列進 `candidates`(規則 `tq/not-run`)。 [test:t_tq_guard_cs_not_run_tfm_notes]
- [S32] [scope:8] 當一支 C# 測試檔剖不出、而照「改到」照範圍 8 的單一規則:有內容變動(兩版物件編號不同),而且任一增刪行落在剖不出的那一版(新增行看新版、刪除行看舊版),或落在剖得出那一版某支測試方法的本體範圍內,或 git 給不出逐行差異;內容相同(R100 純改名、只改權限)不算的規則判成改到時,它 應 列進 `candidates`(規則 `tq/unparsable`,帶 `why`)並照樣列進 `unseen`;判成沒改到時 應 只列 `unseen`;新增的剖不出檔 應 算改到;刪除的剖不出檔 應 只出 `tq/file-removed` 提醒、不出 `tq/unparsable`。 [test:t_tq_guard_cs_unparsable_touched_blocks]
- [S33] [scope:1] 當規格閘紅燈版內嵌的測試檔路徑是 `.cs` 時,紅燈版那一段 應 回「路徑不合法」的原因,不得 拿 Kotlin 的切法去切。 [test:t_tq_guard_cs_redbook_rejects_cs]
- [S34] [scope:11] 當上線前對私有 xunit 語料(工作二十二那份,唯讀、不建置、不改語料)重跑丙版與期望值收窄時,丙版的 20 筆判讀 應 不變、收窄後 應 不漏掉原本判真的期望值改動;有變或真的漏時,計劃 應 先回頭改再上線。 [manual:在私有 xunit 語料只讀跑丙版原型與期望值收窄,把輸出與 20 筆判讀對照、收窄前後的筆數存進 Verification;語料不建置、不寫入]
- [S35] [scope:6] 當推送判定放行而比對有 `notes` 時,新增告警閘印出的每一行提醒 應 以「提醒:」開頭,而且 應 穿得過推送前掛鉤 `_cl_ok_forward_re` 的樣式(從掛鉤檔讀)。 [test:t_tq_guard_cs_notes_forwarded_on_push]
- [S36] [scope:9] 當改動範圍有 `.cs` 正式碼(沒有測試方法)時,誠實層 應 照舊印「.cs 正式碼 … 沒比過」,它 應 不被當成已認得而從提醒消失。 [test:t_tq_guard_cs_main_still_unseen]
- [S37] [scope:8] 當改動範圍有檔名不是 UTF-8 或含換行的 `.cs` 時,它 應 列進 `unseen`(原因代碼 `cs-unreadable`,子類 `object`)而不進 `candidates`,同一次改到的 Kotlin、Java 測試檔 應 照常比對。 [test:t_tq_guard_cs_bad_filename_unseen]
- [S38] [scope:8] 當一支剖不出的 C# 測試檔 git 給不出逐行差異(檔內有空字元、設 `-diff` 屬性)而內容有變時,照「改到」照範圍 8 的單一規則:有內容變動(兩版物件編號不同),而且任一增刪行落在剖不出的那一版(新增行看新版、刪除行看舊版),或落在剖得出那一版某支測試方法的本體範圍內,或 git 給不出逐行差異;內容相同(R100 純改名、只改權限)不算的規則 應 當成改到,它 應 列進 `candidates`(規則 `tq/unparsable`,`why` 是 `no-line-diff`)並列進 `unseen`。 [test:t_tq_guard_cs_binary_diff_touched]
- [S39] [scope:2] 當同一台機器上兩個子程序並行呼叫 C# 比對時(不用兩條執行緒:`_lint_wt_begin` 無條件 `signal.signal`,只能在主執行緒),兩次的 ast-grep 暫存夾 應 不同、檔名 應 不含 repo 路徑;正常結束、丟例外或收到 SIGTERM 之後 應 不留暫存夾。 [test:t_tq_guard_cs_tmp_isolated_and_cleaned]
- [S40] [scope:2] 當系統暫存區有強殺留下、超過一天的這份比對專用暫存夾前綴(目錄)殘骸時,它 應 在下一次 C# 掃描入口(含 `lumos test-guard`,專案有沒有宣告檢查工具都一樣)呼叫 `_lint_new_clean_stale` 時被收掉,不碰別的前綴(含選擇點的 `lumos-choice-`)。 [test:t_tq_guard_cs_tmp_isolated_and_cleaned]
- [S41] [scope:1] 當改動範圍含 `.cs` 正式碼與 `.cs` 測試檔時,比對 應 對每支 `.cs` 取兩版位元組、用 Python 正則判有無測試屬性(含從兩版找到的自訂屬性),只有判成測試檔的內容 應 併進 `_tg_analyze` 同一個 `consumed`,宣告檔 應 不進 `consumed`、單獨計成 `stats` 的一個數;超過分類讀取上限(與 `_TG_MAX_TOTAL` 同值)的檔 應 列 `unseen`(`cs-too-large`,子類 `file`)而不靜默;只掛自訂屬性的測試檔 應 不被丟掉。 [test:t_tq_guard_cs_read_only_test_attr_files]
- [S42] [scope:1] 當逐條跑規則包樣本自檢時,含 `[Fact]` 的 `.cs` 樣本 應 被讀檔第 3 步判成測試檔,單行、跨行(`class X⏎ : FactAttribute`)與兩層繼承的自訂屬性宣告樣本 應 都被第 1 步找到;類別名帶 `Attribute` 尾的宣告(`class MyFactAttribute : FactAttribute`)配掛 `[MyFact]` 的方法 應 被切成測試(第 1 步取名時去 `Attribute` 尾);把第 1 步的樣式改成含 `\b` 或 `\s` 的寫法時這支測試 應 變紅。 [test:t_tq_guard_cs_prefilter_selfcheck]
- [S43] [scope:7] 當舊路徑是 C# 測試檔、新路徑副檔名不是 `.cs`(例 `FooTests.cs` 改名成 `FooTests.cs.disabled`)時,它 應 當成整檔刪除,`notes` 應 有一筆 `tq/file-removed`(照甲乙判)。 [test:t_tq_guard_cs_rename_to_non_cs_removed]
- [S44] [scope:9] 當新增告警閘擋下 C# 候選時,版控治理帳(`(lint-new, blocked-cs-candidate)` 不在 `_GOV_LOCAL_PAIRS`,不進本機帳)應 對每筆候選各有一筆 kind 是 `blocked-cs-candidate` 的事件,`extra` 帶得出 `rule`、`fp`、`range_start`、`range_end`;同一候選在 pre-push 與 `code-loop pass` 各記一次時,量測 應 按 `fp` 去重成一筆。 [test:t_tq_guard_cs_block_event_has_fp]
- [S45] [scope:1] 當改動含中文檔名的 C# 測試檔、內容是 UTF-16 的 `.cs` 測試檔、副檔名大寫的 `Foo.CS` 測試檔時,中文檔名那支 應 照比(檔名照原字)、UTF-16 那支 應 列 `unseen`(`cs-unreadable`,子類 `encoding`)、`Foo.CS` 應 照比,誠實層 應 不把沒比過的那支當成已認得。 [test:t_tq_guard_cs_prefilter_edge_files]
- [S46] [scope:4] 當同一次改動把一支原本就帶同一個跳過(例 `[Ignore]`)的測試從一支檔搬到另一支(例 `partial` 拆檔),舊檔刪掉同識別名時,`candidates` 應 沒有那支的 `tq/skip-added`。 [test:t_tq_guard_cs_skip_moved_quiet]
- [S47] [scope:8] 當一支 C# 測試檔有行超過 `_TG_MAX_LINE_CHARS` 時,那幾行 應 抹掉後照比,那支檔 應 另列 `unseen`(`cs-too-large`,子類 `line`),不進 `candidates`。 [test:t_tq_guard_cs_long_line_unseen]
- [S48] [scope:4] 當既有的測試類別這次加上 `[Ignore]` 或 `[Explicit]` 時,`candidates` 應 有一筆類別層級的 `tq/skip-added`,指紋用類別路徑,一個類別一筆。 [test:t_tq_guard_cs_class_skip_blocks]
- [S49] [scope:1] 當改動含大量 `.cs` 正式碼(合計超過 `_TG_MAX_TOTAL`)與 `.cs` 測試檔、而分類讀取上限沒到時,測試檔 應 照比、不列 `cs-too-large`,正式碼的內容 應 不計入 `consumed`;分類讀取 應 逐檔取位元組(一次只拿一支檔的一版),判完沒有測試屬性的 應 立刻丟掉。 [test:t_tq_guard_cs_main_code_not_in_budget]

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
| S27 | 標準文件 C# 小節全文 | 四類擋、七類提醒、五個代碼、剖不出何時擋、放行指令都在 | 設計(文件跟分級表同步) |
| S28 | 500 支、每支約 4KB(合計約 2MB)的 C# 測試檔的改動 | 120 秒內;Python 加 ast-grep 子程序的常駐記憶體總和尖峰不超過 1GB(另量,不靠 `time -l`);整批輸出超過 64MiB 退回逐檔照記、不算錯 | 設計(門檻是推定;原型六專案 650 筆回放沒量單次時間;設計審 r2 資源席量到 500 支 24KB 整批輸出約 322MB) |
| S32 | 自造:舊版剖得出、新版因 `$@"""` 字串剖不出,改的行在某支測試方法本體裡;另一次只改檔頭的 `using` | 前者 `candidates` 一筆 `tq/unparsable` 加 `unseen` 一筆 `cs-parse-error`;後者只有 `unseen` | 設計(上級裁定的判法) |
| S32 | 自造:新舊兩版都因 `$@"""` 字串剖不出,這次只改檔頭的 `using` | `candidates` 一筆 `tq/unparsable` 加 `unseen` 一筆 `cs-parse-error`(兩版都剖不出一律當成改到) | 設計(代裁:四之一甲) |
| S32 | 自造:新增一支剖不出的 `.cs` 測試檔(只有新版) | `candidates` 一筆 `tq/unparsable`(`why` 是 `unparsable-side`) | 設計(代裁二十一) |
| S32 | 自造:刪除一支剖不出的 `.cs` 測試檔(只有舊版) | `notes` 一筆 `tq/file-removed` 註明沒套甲乙;沒有 `tq/unparsable` | 設計(代裁二十一) |
| S32 | 自造:舊版剖得出、新版剖不出,這次只在檔尾純加行(不在任何測試方法裡) | `candidates` 一筆 `tq/unparsable`(增刪行落在剖不出的那一版) | 設計(代裁二十一;設計審 r2 正確性席) |
| S32 | 自造:一支剖不出的 `.cs` 測試檔純改名(R100) | 不出 `tq/unparsable`(內容相同不算改到);照樣列 `unseen` | 設計(代裁二十一;git diff 文件 R100 表示內容相同) |
| S29 | 改到的節點筆記 | `lumos lint` 0 問題;`lumos doctor` 沒有新增項 | 設計(收工慣例) |
| S33 | 自造:紅燈版內嵌一列,測試檔路徑 `Tests/FooTests.cs` | 回路徑不合法的原因;沒有拿 Kotlin 切法切出的函式 | 讀碼(`_tg_rb_entry` 現在只看 `_TG_SRC_EXTS`) |
| S34 | 私有 xunit 語料(113 個提交、190 支測試):丙版原型加期望值收窄,只讀重跑 | 丙版 20 筆判讀跟工作二十二一致;收窄後原本判真的期望值改動(5 筆)沒漏;結果寫進 Verification | 設計(代裁:十甲);原數字見實測 2026-12-05:工作二十二 |
| S35 | 改動只產生 `tq/assert-weakened` 一筆提醒,走到推送判定放行 | 印出的提醒行以「提醒:」開頭,丟進掛鉤檔讀出的 `_cl_ok_forward_re` 樣式比得中 | 設計(設計審 r1 整合席:不帶「提醒」的行在放行路徑被吞) |
| S36 | 改動只有一支 `Services/Pricing.cs`(沒有測試方法),專案宣告了測試平台 | 誠實層印「1 支 .cs 正式碼 … 沒比過」;`unseen` 有它 | 設計(設計審 r1 整合席:`.cs` 進 `_TG_SRC_EXTS` 後正式碼原本會從提醒消失) |
| S37 | 自造:檔名是 Latin-1 位元組(不是 UTF-8)的 `.cs` 測試檔被改,同次改一支 Kotlin 測試檔 | `.cs` 那支 `unseen` 一筆 `cs-unreadable`、不進 `candidates`;Kotlin 那支照比 | 設計([[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第四之二項:只報不擋;設計審 r1 邊界席) |
| S37 | 自造:檔名含換行的 `.cs` 測試檔被改,同次改一支 Java 測試檔 | `.cs` 那支在送 `_tg_read` 前剔出、`unseen` 一筆 `cs-unreadable`;Java 那支照比,整批讀檔不失敗 | 設計(設計審 r1 邊界席、整合席) |
| S38 | 自造:一支 `.cs` 測試檔兩版都因 `$@"""` 字串剖不出,而且檔內有空字元(git 只回 Binary files … differ) | `candidates` 一筆 `tq/unparsable`,`unseen` 一筆 `cs-parse-error`(沒有逐行差異當成改到) | 實測 2026-12-06:設計審 r1 編排者臨時 repo 重現 git 對含空字元的檔只回二進位不同;判法代裁十四 |
| S38 | 自造:同上那支檔,但這次只改權限(內容相同) | 不出 `tq/unparsable`;照樣列 `unseen` | 設計(代裁二十一) |
| S39 | 自造:同一個 repo 兩個子程序並行呼叫 C# 比對(`_lint_wt_begin` 無條件 `signal.signal`,只能在主執行緒,所以不用執行緒);另一次在掃描中途丟例外;另一次送 SIGTERM | 兩次的暫存夾路徑不同、夾內檔名是序號;三種結束方式之後系統暫存區都沒有留下這份的暫存夾 | 設計(設計審 r1 資源席) |
| S40 | 自造:系統暫存區放一個超過一天、這份比對專用前綴(例如 `lumos-tg-`)的殘骸目錄,然後在沒宣告檢查工具的專案跑一次 `lumos test-guard` | 殘骸目錄被 C# 掃描入口呼叫的 `_lint_new_clean_stale`(新加的系統暫存區目錄分支)刪掉;不碰別的前綴 | 設計(設計審 r2 資源席:強殺時收尾不跑) |
| S41 | 自造:測試裡把分類讀取上限調小,改動含多支 `.cs` 正式碼加 1 支 `.cs` 測試檔,合計超過上限;另一支測試檔只掛起點那一版宣告的自訂屬性 `[MyFact]` | 超過上限的檔各 `unseen` 一筆 `cs-too-large`(`file`),不靜默;只掛 `[MyFact]` 的那支被切成測試 | 設計(設計審 r1 邊界席、資源席;設計審 r2 組三改成取位元組再判) |
| S42 | 規則包樣本:含 `[Fact]` 的 `.cs`;單行 `class A : FactAttribute`、跨行 `class B⏎ : FactAttribute`、兩層 `class C : B` 三個宣告樣本 | 第 3 步判成測試檔;第 1 步三個都找到;把樣式改成含 `\bFact` 時測試紅 | 實測 2026-12-06:設計審 r2 編排者重現 git grep `-E` 不認 `\b`、`\s`(rc=1、無輸出) |
| S42 | 規則包樣本:`class MyFactAttribute : FactAttribute` 宣告,另一支測試方法用 `[MyFact]` | 第 1 步取到 `MyFact`(去掉 `Attribute` 尾)交給 `_cs_test_attr_pattern()` 的額外名字參數;該方法被切成測試 | 設計(清單 #9;兄弟 [[Projects/CSharp測試屬性共用清單_計劃]] 的額外名字參數套同一套 `Attribute` 尾規則) |
| S43 | 自造:`FooTests.cs`(含 3 支測試)改名成 `FooTests.cs.disabled`,同次沒有搬移 | `notes` 一筆 `tq/file-removed` | 設計(設計審 r2 邊界席:Kotlin 改名成 `.disabled` 看得到,C# 原寫法全空) |
| S44 | S4 第一列的候選在 block 專案被擋,同一範圍先 pre-push、再 `code-loop pass` | 治理帳兩筆 `blocked-cs-candidate`,`extra` 都有 `rule`、`fp`、`range_start`、`range_end`;按 `fp` 去重算一筆 | 設計(設計審 r2 回滾席、整合席) |
| S45 | 自造:`測試a.cs`(含 `[Fact]`);`u16.cs`(UTF-16,含 `[Fact]`);`Foo.CS`(含 `[Test]`) | `測試a.cs` 照比;`u16.cs` `unseen` 一筆 `cs-unreadable`(`encoding`);`Foo.CS` 照比 | 實測 2026-12-06:設計審 r2 編排者重現沒帶 `-z` 時中文檔名被跳脫、UTF-16 文字比對不中 |
| S46 | 自造:`partial` 類別拆成兩支檔,把帶 `[Ignore]` 的 `A()` 從 `Foo.cs` 搬到 `Foo.Part2.cs` | 沒有 `tq/skip-added` | 設計(設計審 r2 正確性席) |
| S47 | 自造:測試檔有一行 2 萬 1 千字的字串常值,這次那一行裡的期望值被改 | `unseen` 一筆 `cs-too-large`(`line`);`candidates` 沒有 | 設計(設計審 r2 邊界席:Kotlin 這裡會出 `tq/too-large`,C# 原寫法靜默) |
| S48 | 自造(NUnit):既有 `[TestFixture] public class FooTests` 這次加上 `[Ignore("later")]`,方法都沒動 | `candidates` 一筆類別層級 `tq/skip-added`,指紋是類別路徑 | 設計(設計審 r2 正確性席;NUnit `[Ignore]` 文件) |
| S49 | 自造:測試裡把 `_TG_MAX_TOTAL` 調小到只夠 1 支測試檔的兩版,改動含多支合計超過它的 `.cs` 正式碼加 1 支 `.cs` 測試檔(分類讀取上限照預設);另記下分類讀取每次向 git 要的物件 | 測試檔照比、不列 `cs-too-large`;`consumed` 只算到測試檔那兩版(宣告檔不進 `consumed`,另計 `stats` 的宣告檔數);分類讀取一次只拿一支檔的一版 | 設計(拆分規格:正式碼 `.cs` 占讀取額度的解法) |

## 回退

- **比對那一半(整段退),逐項:**
  1. 拿掉 `.cs` 的提前分流與 C# 比對入口(含 `_tg_analyze_full` 的 C# 那幾樣、分級表 `_TG_CS_RULE_LEVELS` 與 `blocked-cs-candidate` 事件),`.cs` 從 `_TG_SRC_EXTS` 拿掉;
  2. 誠實層文字改回「只講沒比過」(`_unseen_guard_lines`、`_cl_say_unseen`、`_cl_say_lint_ok`、推送放行小結那一格);
  3. `_TG_LIMITS` 與標準文件〈推送前的防竄改檢查〉的 C# 小節改回;
  4. `_tg_rb_entry` 另開的那個常數改回共用 `_TG_SRC_EXTS`,`t_honest_tg_rb_entry_reads_src_exts`、`t_honest_test_guard_names_unseen_cs` 改回(改測試檔先 `lumos anchor approve`);
  5. 條款綁的測試(`t_tq_guard_cs_*`)一起拿掉,或本計劃改 `superseded`,不留指向已刪測試的綁定;[[Projects/CSharp測試屬性共用清單_計劃]] 的 S5 測試(`t_bound_tests_cs_attr_names_single_source`)裡比對那半的斷言(比對那半的正則與 `git grep -E` 基底名樣式)一起拿掉,S5 回到只斷言存在性檢查這一邊(共用清單那份不跟著退);
  6. `Systems/test-guard` 與 `Systems/csharp規則包` 這份加的 WHY 與 KEY 行改回或標作廢,`Systems/csharp規則包` 的責任文字與 `about_code` 改回只管選擇點規則包;
  7. 決策紀錄用 `lumos decision-add` 記一筆翻回(連同那筆部分偏離);
  8. 放行檔照下面〈放行檔清理〉;
  9. 回退那次提交把比對那一半自己的到期重看各加 `[closed:日期 理由]`(理由至少 4 個實字),不動 [[Projects/CSharp綁定測試讀結果檔_計劃]] 的行。清單:〈只提醒的類別到期重看〉綁 `configs/ast-grep/csharp-test-guard/sgconfig.yml` 的各行、範圍 1 與範圍 5 的 REVISIT、RETIRE-IF 下那行、〈落地順序〉頭一行的 REVISIT(`when-status` 那條,寫法照兄弟 [[Projects/CSharp測試屬性共用清單_計劃]],認 `done|superseded`,所以本計劃改 `superseded` 時它也會被點名)、〈回退〉尾那行 `lint-waive` 移除選項的 REVISIT。
  規則包目錄 `configs/ast-grep/csharp-test-guard/` 留著不影響別人;提醒清單是空的時候不印。
- **比對那一半只退某一類:** 照範圍 6 的實話:改分級表 `_TG_CS_RULE_LEVELS` 那一列(含 `tq/unparsable`)、改那條條款與它綁的測試(連預期值表)、改標準文件 C# 小節與 `_TG_LIMITS`、改 `test_lumos.py` 前先 `lumos anchor approve`(要使用者回「簽」)。降成提醒後,舊放行照〈放行檔清理〉列出由人決定;那一類的到期重看改成照提醒的共同量法量。
- **放行檔清理:** 整段退、或某一類降成提醒之後,`.lumos/lint-waivers.json` 裡規則是 `tq/` 開頭、檔是 `.cs` 的舊放行一律列出由人決定;重開或升回擋之前必清(不然舊放行會預先放掉重開後的候選)。`lint-waive` 沒有移除選項,要手改 `.lumos/lint-waivers.json`(已知限制,見下一行)。
- **跟 [[Projects/CSharp綁定測試讀結果檔_計劃]] 之間:** 互不相依,可以分開退;[[Projects/CSharp測試屬性共用清單_計劃]](共用清單)不跟著退。
- **選擇點那批被撤回時:** 這份疊在那批之上,要一起退(〈落地順序〉)。

REVISIT:[when-file:configs/ast-grep/csharp-test-guard/sgconfig.yml][by:2027-06-30] 比對那一半落地後,評估要不要替 `lumos lint-waive` 加移除選項(現在清放行只能手改 `.lumos/lint-waivers.json`);第一次真的要清 C# 舊放行時就開計劃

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

條款從 S1 重編,測試名不改。原 S27、S28、S39、S40、S46(結果夾那一半)、S51、S52 與 S29 的結果檔那一半在 [[Projects/CSharp綁定測試讀結果檔_計劃]];原 S38 與 S29 的存在性那一半在 [[Projects/CSharp測試屬性共用清單_計劃]];原 S32 在 [[Projects/CSharp綁定測試讀結果檔_計劃]] 另有一份(S9)。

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
| S24 | S24 |  |
| S25 | S25 |  |
| S26 | S26 |  |
| S27 | S30 |  |
| S28 | S31 |  |
| S29 | S32 |  |
| S30 | S33 |  |
| S31 | S34 |  |
| S32 | S35 |  |
| S33 | S36 |  |
| S34 | S37 |  |
| S35 | S41 |  |
| S36 | S42 |  |
| S37 | S43 |  |
| S38 | S44 |  |
| S39 | S45 |  |
| S40 | S46 拆出的一半 | 原 S46 的殘骸清理拆兩半:`lumos test-guard` 跑完收這份暫存夾前綴的到這裡(綁 S39 那支測試);結果夾與 `code-loop check` 那一半在 [[Projects/CSharp綁定測試讀結果檔_計劃]] S6 |
| S41 | S47 | 「C# 讀取量併進 consumed、超過 `_TG_MAX_TOTAL` 列 cs-too-large」改成「只有判成測試檔的內容併進、超過分類讀取上限才列」(子二未解點的解法);預期值列同步改 |
| S42 | S48 |  |
| S43 | S49 |  |
| S44 | S50 |  |
| S45 | S53 |  |
| S46 | S54 |  |
| S47 | S55 |  |
| S48 | S56 |  |
| S49 | (新增) | 子二未解點「正式碼 `.cs` 占讀取額度」的解法:分類讀取逐檔串流、只有測試檔計入額度 |

## 審計修正紀錄

拆分自總綱 [[Projects/CSharp測試守衛_計劃]](2026-12-06),之前的修正紀錄見總綱。
