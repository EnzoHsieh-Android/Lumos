---
type: project
status: doing
created: 2026-12-06
updated: 2026-12-06
tags:
  - type/project
  - status/doing
  - scope/guards-gates
lands_in:
  - Systems/規格閘
  - Systems/kotlin規則包
  - Systems/每支檔有家
related:
  - "[[Issues/新專案骨架提交與首推沒有正規路]]"
  - "[[Projects/改動選擇點都要有需求守住_計劃]]"
  - "[[Projects/每支檔有家_計劃]]"
---
# 新專案骨架首推正規路_計劃

## 白話

2026-12-03 拿一個新的 Android 小專案從頭走一次全流程,第一個提交(Android Studio 產的骨架)和第一次推送卡了三處,議題 [[Issues/新專案骨架提交與首推沒有正規路]] 記了症狀。這份計劃把三處各修出一條正規路:

1. 手冊教「第一次推送被選擇點擋下時,逐行放行」,照做了照擋——因為推送閘先判「沒有計劃」就擋,還沒輪到看放行紀錄。
2. 骨架裡 `super.onCreate(...)`、`setContent { }` 這種 Android 規定一定要寫的呼叫,被當成「刪掉它算不算需求改變」的選擇點,要人逐行交代。
3. 骨架提交要替 gradlew、三支 .kts 建置腳本各找家;擋下訊息依資料夾分組,建議開好幾篇節點。

好比新房子交屋:①屋主簽了「這面牆不用驗」,驗收員卻先說「沒有設計圖不驗」就退件,簽名根本沒被看到;②驗收單把「大門要裝門框」也列成要屋主決定的項目;③水電管線每一段都要求各開一張保固卡,其實一張「水電系統」保固卡就夠。

## 既有刻意決定(先列出,改法不默默翻案)

| 決定 | 出處 | 這份怎麼處理 |
|---|---|---|
| 推送範圍有選擇點、沒碰到任何進行中計劃 → 擋「無規格」 | [[Projects/改動選擇點都要有需求守住_計劃]] S17(使用者 2026-11-13 裁:沒規格就照擋) | **不翻**:沒放行的行照擋無規格;只把「人已逐行判過不是需求/等價/不適用」的行先扣掉,扣完還有行照擋 |
| 判「不是需求」的放行不自動推廣到同形狀,要一行一行放 | `skills/lumos-project-notes/commands/06-代碼審與推送.md` 選擇點存活那列;同上計劃〈不做〉 | **不翻**:範圍 1 只讓已存在的逐行放行被讀到,不新增按形狀放行 |
| 乾節點與不可刪的陳述由人照回饋增補(論文 3.1、3.2.5),`gov --stats` 列候選給人決定 | `skills/kotlin-idioms/checks-catalog.md`〈乾節點規則〉說明段 | **照走**:範圍 2 就是人決定增補的那一次,這份計劃是決定紀錄;新增的是刪陳述規則 C-18 的不刪清單,不是新乾節點列(理由見範圍 2) |
| 每支程式檔要有家;建置夾、測試檔、`node_home.ignore` 之外不豁免 | [[Projects/每支檔有家_計劃]] 決策 d2 與 [[Systems/每支檔有家]] KEY「需要家的檔」 | **不翻**:建置腳本照樣要家,只把擋下訊息改成一條指令開一篇 |

## 範圍

1. 推送前選擇點那一道(推送與 `code-loop pass` 預判共用)在範圍沒碰到任何進行中計劃、要擋「無規格」的那一刻,先讀被推版本的放行檔,放行過的行不算;全部都放行過 → 這一道放行;還有沒放行的 → 照擋無規格,行數只算沒放行的。其他判定路徑不變。
2. Kotlin 選擇點規則包的刪陳述規則 C-18 不再對 Android 框架規定一定要呼叫的陳述產生壞法:覆寫函式裡 `super.on<大寫開頭>(…)` 的呼叫陳述、沒有接收者的 `setContent`、`setContentView`、`enableEdgeToEdge` 呼叫陳述;這些呼叫的引數與尾隨 lambda 裡面的程式照舊產生壞法。
3. 每支檔有家的擋下訊息把沒家的 Gradle 建置腳本(檔名 `gradlew`,或檔名以 `.gradle.kts` 結尾)合成一組、印一條開一篇的指令(預填節點名與負責範圍);快照裡已有別的建置腳本的家時,候選家列那篇並給加進它的指令。判定(哪些檔要家、什麼算違規)不變。
4. 手冊與議題:`06-代碼審與推送.md` 那一列補一句「範圍沒碰到計劃時,放行過的行不算無規格」;議題〈根因〉照程式更正兩處、〈進度〉指向本計劃。

## 根因(以程式碼為準,讀過的函式寫在括號)

1. **放行檔讀不到——跟議題相符**。`_choice_push_round` 的順序是:範圍(`_choice_push_range`)→ 掃描(`_choice_push_scan`,為了跳過集合在這一步已讀好被推版本的治理帳)→ `_choice_needs_disposition` → 碰到的計劃(`_choice_guard`,算不出來只提醒放行)→ `guard["live"]` 是空的就記 blocked、回「無規格 N 行」→ `guard["tests"]` 是空的印「只能人驗」放行 → 之後才 `_choice_push_read` 讀放行檔(`_choice_push_waivers`;帳用掃描那步讀好的)→ `_choice_push_verdict`/`_choice_push_judge` 才扣掉放行過的行。新專案第一次推送沒有任何進行中計劃,每次都在第五步回頭,放行檔永遠讀不到。N 是掃描結果裡狀態為 mutant 或 not_unique 的行數,也沒扣放行。
2. **框架樣板產生選擇點——議題的根因要更正**。議題寫「乾節點規則沒收 `super.onXxx` 與 `setContent`」;實際產生壞法的是刪陳述規則 C-18(`configs/ast-grep/kotlin-choice/rules-choice/sbr.yml`):它對陳述清單的直接子節點、而且是呼叫的節點產生「刪掉」壞法,不刪的只有論文附錄 A.1.12 那幾種(lambda 最後一個陳述、當值用的區塊最後一個陳述、只有一個陳述的函式本體)。`onCreate` 有兩個以上陳述,`super.onCreate(…)` 與 `setContent { }` 都是可刪的呼叫陳述。乾節點範圍判法(`_choice_file_points` 用 `_choice_iv_cover`)是「壞法的整個節點落在某個乾節點範圍裡」,所以如果改加乾節點列,要蓋住 `setContent { … }` 這個刪陳述壞法,乾節點範圍就得是整個呼叫,連帶把 lambda 裡整棵畫面程式都判乾(見範圍 2〈不選〉)。
3. **建置腳本逐檔找家——議題說「一視同仁」相符,但「逐檔建節點」要更正**。需要家的判定(`_nodehome_code_kind`:`.kts` 在 `_NODEHOME_CODE_EXTS`、`gradlew` 沒副檔名看首行 `#!`)對建置腳本跟產品程式一樣;擋下訊息(`_nodehome_render`)其實已給一條「`lumos new system <名>` 帶多個 `--code`」的指令,但依資料夾分組(根目錄一組、`app/` 一組),骨架會被建議開兩篇建置節點,名稱與負責範圍要自己想;候選家(`_nodehome_candidates`)只看同資料夾其他檔的家,或全文寫出這支檔路徑、反引號寫出它檔名的節點;建置腳本分在各模組資料夾,根目錄那篇建置節點沒寫出 `build.gradle.kts` 字樣時,`app/build.gradle.kts` 看不到它;候選家旁的指令也只印 `lumos append <節點> about_code <第一支檔>`,沒填真的節點名。
4. **效能檢核表態另擋 3 題——不同根因,列不做**。那 3 題是棧別提問表態(`_STACK_QUESTION_SPECS["kt"]` 依改動內容的觸發詞:`@Composable`→kt-compose、`\bActivity\b`/`Context`→kt-leaks、`onCreate\(`→kt-startup),跟選擇點無關;正規路已存在:`code-loop dispositions` 答 `na` 附理由。
5. **「首推到空遠端表態要帶 `--branch main`、擋下訊息沒講」——現行程式已講,列不做**。`_dispositions_verdict` 缺表態紀錄時的訊息是「分支 'main' 還沒有表態記錄(推 HEAD:別名 時表態要帶 --branch main …)」,已含逃生路;實驗用的版本可能較舊,實驗私有目錄不在這次可讀範圍,重現不了當時的訊息。

## 做法

### 範圍 1:判無規格時先扣掉放行過的行

- 只改 `_choice_push_round` 裡 `guard["live"]` 是空的那一支(現在直接擋無規格的地方),其他路徑(計劃算不出來、沒有可守的測試、有計劃時的判定)不動、也不提早讀放行檔:
  - 在那一支裡呼叫 `_choice_push_waivers(rr, at_sha)` 讀被推版本的放行檔。回 unverified(時限用完)→ 走現行 `_choice_push_unverified` 只提醒、記 unverified;回 block(放行檔讀不了)→ 擋「放行檔讀不了」(訊息與事件照 `_choice_push_read` 現行那一句)。
  - 拿到放行集合後,把掃描結果裡狀態為 mutant 或 not_unique、而且 `(檔, 行指紋)` 不在放行集合裡的行數當 N;N 是 0 → 印一行「選擇點 M 行都已逐行放行(範圍沒碰到進行中計劃),這一道放行」並回空清單,不記事件(M 是放行掉的行數;跟現在「沒有要處置的行」同樣靜默放行,多那一行是讓人看到放行生效)。
  - N 不是 0 → 照現行擋無規格,行數用 N。
- `code-loop pass` 預判(site="pass")走同一支,行為一起改;放行檔照現行從被推版本(預判是頂端提交)讀,沒提交的放行不算。
- `lint-waive choice:` 讀 HEAD 版算那一行,所以順序是:程式先提交 → 放行 → 放行檔再提交(第二個提交或併進前一個)→ 推。手冊已是這個順序。

### 範圍 2:刪陳述規則不刪框架必要呼叫

- `sbr.yml`(C-18)的 `not: any:` 加兩支:
  - 呼叫的被呼叫部分是 `super` 開頭的 navigation_expression、方法名符合 `on[A-Z]\w*`,而且這個呼叫在某個帶 `override` 修飾的 function_declaration 裡(ast-grep `inside` 加 `stopBy: end`)。
  - 呼叫的直接子節點是 simple_identifier 而且是 `setContent`、`setContentView`、`enableEdgeToEdge` 其中之一(沒有接收者;`view.setContent {}` 的直接子節點是 navigation_expression,不排除)。
- 只動 C-18;其他規則(ROR、LCR、API 列…)照舊掃這些呼叫的引數與 lambda 內部。乾節點範圍判法不動。
- 型錄 `checks-catalog.md`〈選擇點表〉C-18 那列最後一欄補「Android 框架必要呼叫不刪」與依據;〈乾節點規則〉說明段補一句「框架必要呼叫放在 C-18 的不刪清單,不是乾節點列,因為乾節點範圍會連 lambda 內部一起判乾」。
- 樣本:新增 `configs/ast-grep/kotlin-choice/samples/android-boilerplate.kt`(新增),不改既有樣本(既有樣本的行號被挑法釘值測試 `_CB2_S7_PIN` 釘住,插行會移位)。樣本每行標 HIT/MISS(行尾 `// HIT C-18` 代表有 C-18 的節點從這一行開始,`// MISS C-18` 代表沒有,格式同既有樣本檔頭):覆寫 `onCreate` 裡 `super.onCreate(savedInstanceState)` MISS C-18、`enableEdgeToEdge()` MISS C-18、`setContent {` MISS C-18、`setContent` lambda 裡的 `if (count > limit) save(count)` 照命中比較運算子那列(HIT,列號照現有挑法實跑填)、lambda 裡的非最後陳述 `save(count)` HIT C-18;不是覆寫的函式裡 `super.onCreate(null)` HIT C-18、覆寫函式裡 `super.save()` HIT C-18、`view.setContent(x)` HIT C-18。
- 前置實驗(2026-12-06,ast-grep 0.51.2,在會談的暫存區試作):照上面兩支改的 sbr.yml 掃一支骨架 `MainActivity`,原本命中的 `super.onCreate`、`enableEdgeToEdge()`、`setContent {` 三行不再命中;同檔非覆寫函式裡的 `super.onCreate(null)` 與 `save(1)` 照命中。

**不選**:
- 加乾節點列(A-15):乾節點範圍是整個命中節點,`setContent { … }` 要判乾就得整個呼叫判乾,lambda 裡整棵畫面程式(條件、清單、事件處理)全部不產生壞法——真分支被誤排除的量最大。`super.onXxx(…)` 單獨做乾節點列可以,但兩種樣板分兩處放,查的人要看兩個地方。
- 只用名稱、不看覆寫:`super.onSave()` 這類自家基底類別的呼叫刪掉可能就是業務改變;要求在 `override` 函式裡、方法名 `on` 加大寫開頭,把範圍收在框架回呼慣例。
- 判斷父類別是不是 Activity/Fragment:ast-grep 沒有型別資訊,只看得到宣告寫的父類名稱(`BaseActivity` 這種自家基底類別判不準),不採。

**誤排除真分支怎麼守**:①只排除陳述本身的刪除壞法,引數與 lambda 內部照掃(樣本 HIT 行釘住);②覆寫加名稱兩個條件同時成立才排除(樣本 MISS/HIT 對照行釘住);③剩下的誤排除(自家基底類別剛好叫 `onXxx` 且刪掉 super 呼叫是業務改變)寫進〈實務隱患〉並綁回頭條件。

### 範圍 3:建置腳本一條指令開一篇

- 新常數 `_NODEHOME_BUILD_SCRIPT_RE`(單一來源):檔名(路徑最後一段)等於 `gradlew`,或以 `.gradle.kts` 結尾。
- `_nodehome_render` 印「這幾支程式檔沒有家」時,先把符合的檔挑出來成一組「Gradle 建置腳本」,排在資料夾分組前面:
  - 快照(被檢查那一版的檔案樹與節點:提交前是提交索引、推送前是被推提交,`_NodehomeSide`)裡有任何建置腳本已經有家 → 候選家列那幾篇(最多 3 篇,同 `_nodehome_candidates` 上限),每支檔一行 `lumos append <那篇真名> about_code <檔>`。
  - 沒有 → 印一條 `lumos new system 建置設定 --code <檔1> --code <檔2> … --responsibility "負責 Gradle 建置腳本(模組清單、相依版本、SDK 與編譯設定、gradlew);不負責產品程式與測試"`。檔數超過訊息上限 `_NODEHOME_MSG_CAP` 時指令只帶前 10 支、另印還有幾支(跟現行截斷同一句)。
  - 其餘沒家的檔照現行依資料夾分組;兩邊合計仍受同一個 10 支上限。
- 不改 `_nodehome_evaluate` 等判定:哪些檔要家、什麼算違規、擋不擋都照舊;新開的節點不論管幾支檔都要負責範圍(`_nodehome_evaluate` 的 new-node-resp),所以指令一定帶 `--responsibility`(至少 10 字有實字就合格,`_nodehome_resp_ok`)。候選家那條路:加進既有那篇後它管的檔超過 `node_home.max_files`(預設 3)而那篇還沒有負責範圍,會被 over-limit-resp 擋;所以這時候候選家下面多印一行 `lumos set <那篇> responsibility "<負責什麼、不負責什麼>"`(那篇已有合格負責範圍就不印)。

**不選**:
- 每支檔有家豁免建置腳本:翻 d2;建置腳本裡有 minSdk、相依版本這類決策,改它時推不出筆記就少了脈絡;而且會悄悄改變所有既有專案的判定(新加的建置腳本從此不必有家)。不想管的專案已有 `node_home.ignore` 可自己設。
- `lumos init` 建一篇建置設定節點:只蓋得到 init 當下已存在的檔,骨架常在 init 之後才提交或之後才加模組;還要判既有專案重跑 init 時別多建一篇。擋下訊息在任何時間點都會出現,一條指令就夠。
- 擋下訊息只改成「全部沒家的檔合成一條指令」:會把產品程式和建置腳本塞進同一篇,違反每支檔有家想防的「一篇包全部」。

**對既有專案的影響**:只改擋下訊息的排版與候選家,不改判定;已經替建置腳本建好家的專案下一次加建置腳本時,候選家會指到那篇(比現在只看同資料夾多認得一種)。不回溯、不追改既有節點。

### 範圍 4:手冊與議題

- `06-代碼審與推送.md` 選擇點存活那列(「在主線上(新專案第一次推送)加 `--diff`」那句後)補:「範圍沒碰到任何進行中計劃時,放行過的行不算無規格,全部放行就放行」。
- 議題〈根因〉第二條改寫成「刪陳述規則 C-18 沒排除框架必要呼叫」;第三條補「擋下訊息依資料夾分組」;〈症狀〉表態 3 題與 `--branch main` 兩句各註明歸屬(見根因 4、5);〈進度〉加一句指向本計劃。

## 不做

- 效能檢核表態那 3 題(根因 4):不同根因,正規路是 `code-loop dispositions` 答 `na` 附理由;觸發詞要不要分 Application 與 Activity 的 `onCreate`,另看 [[Systems/棧別提問表態閘]] 的回頭條件,不在這份。
- 擋下訊息補 `--branch main`(根因 5):現行訊息已含。
- 按形狀放行、讓「不是需求」自動推廣:照既有刻意決定不做。
- 其他棧的建置腳本(`vite.config.ts`、`Package.swift`…):這次只有 Android 骨架的實證。範圍 2 的 `super.on…` 排除不看父類別,Service、Application、Fragment 的覆寫函式一律適用;但不為它們另寫樣本、驗收與型錄說明。
- `lumos init` 產生建置設定節點(理由見範圍 3〈不選〉)。

## 驗收條款

- [S1] [scope:1] 當新專案在主線上(程式一個提交、放行檔另一個提交)、Kotlin 改動有 2 行選擇點、兩行都用 `lumos lint-waive choice:<檔>:<行> --diff 4b825dc..HEAD` 放行並提交放行檔、推到空的遠端時,推送前選擇點那一道應回空的擋下清單、印「都已逐行放行」那一行、不記 blocked 事件 [test:t_skelpush_first_push_all_waived_passes]
- [S2] [scope:1] 當同樣情境只放行其中 1 行時,應擋無規格、行數寫 1,blocked 事件的 reasons 應是 `[{"reason": "無規格", "lines": 1}]` [test:t_skelpush_first_push_partial_waive_counts_rest]
- [S3] [scope:1] 當被推版本的放行檔格式壞掉、範圍沒碰到計劃時,應擋「放行檔讀不了」而不是無規格;範圍碰到計劃、但條款都是 [manual:](沒有可守的測試)時,放行檔壞掉應照舊印「只能人驗」放行 [test:t_skelpush_waiver_unreadable_before_no_plan]
- [S4] [scope:1] 當 `code-loop pass` 預判遇到 S1 的情境時,應同樣放行、不記 site=pass 的 blocked 事件 [test:t_skelpush_pass_site_reads_waivers_first]
- [S5] [scope:1] [keeps] 當推送範圍有選擇點、沒放行、沒碰到任何進行中計劃時,應照舊擋無規格並記 blocked [test:t_spec_gate_push_choice_no_plan]
- [S6] [scope:2] 當掃描 `samples/android-boilerplate.kt` 時,每個 HIT 行應有 C-18 或標的那列的節點從那一行開始、每個 MISS 行應沒有 [test:t_skelpush_sbr_framework_calls_sample]
- [S7] [scope:2] 當新專案的 Android Studio 空白 Activity 骨架(覆寫 `onCreate` 裡 `super.onCreate`、`enableEdgeToEdge()`、`setContent { 主題 { Greeting(…) } }`)整支是新增時,`lumos choice-points` 應沒有任何狀態為 mutant 或 not_unique 的行 [test:t_skelpush_empty_activity_no_choice_points]
- [S8] [scope:2] [keeps] 當既有樣本照挑法掃描時,`_CB2_S7_PIN` 釘的每一行的狀態、列號、樣板與 new_sha 應照舊 [test:t_choice_points_batch2_stable]
- [S9] [scope:2] 當讀型錄時,〈選擇點表〉C-18 那列應含「框架必要呼叫」與 `setContent`,〈乾節點規則〉說明段應含「不是乾節點列」那一句 [test:t_skelpush_catalog_mentions_framework_calls]
- [S10] [scope:3] 當提交一個沒有任何 Systems 節點的 Android 骨架(`gradlew` 首行 `#!`、`build.gradle.kts`、`settings.gradle.kts`、`app/build.gradle.kts`、`app/src/main/java/x/MainActivity.kt`)時,每支檔有家應擋下,訊息應恰好一行 `lumos new system 建置設定` 而且帶齊四支建置腳本的 `--code` 與 `--responsibility`,`MainActivity.kt` 應在另一個資料夾分組裡 [test:t_skelpush_nodehome_build_scripts_one_command]
- [S11] [scope:3] 當照 S10 印的建置設定指令建節點、另替 `MainActivity.kt` 建一篇節點後再檢查時,每支檔有家應放行 [test:t_skelpush_nodehome_printed_command_passes]
- [S12] [scope:3] 當快照裡根目錄 `build.gradle.kts` 已有家 `Systems/建置`、這次新增 `feature/build.gradle.kts` 時,訊息的候選家應列 `建置` 並給 `lumos append Systems/建置 about_code feature/build.gradle.kts` [test:t_skelpush_nodehome_build_script_candidate_home]
- [S13] [scope:3] [keeps] 當新增沒家的一般程式檔時,訊息應照舊依資料夾分組、附候選家與指令樣板、最多列 10 支 [test:t_nodehome_check_message_groups_and_truncates]
- [S14] [scope:4] 當讀手冊 `06-代碼審與推送.md` 時,選擇點存活那列應含「放行過的行不算無規格」 [test:t_skelpush_manual_waive_not_no_plan]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 主線第一個提交 `Calc.kt` 新增 `if (a > b) save(a)` 與 `notify()` 兩行選擇點;兩行都 lint-waive `不是需求:…` 帶 `--diff 4b825dc..HEAD`,第二個提交放行檔;遠端是空的 bare repo;沒有任何計劃 | `_choice_push_round` 回 `[]`;stdout 含「都已逐行放行」;治理帳沒有新的 choice-kill blocked | 議題〈什麼條件算修好〉「照手冊逐行放行之後首推放行(有測試從空遠端首推跑到放行)」 |
| S2 | 同 S1 但只放行 `if (a > b)` 那行 | 擋下一條,文字含「無規格 1 行」;blocked 事件 reasons=`[{"reason":"無規格","lines":1}]` | [[Projects/改動選擇點都要有需求守住_計劃]] S17:沒規格照擋(使用者 2026-11-13 裁) |
| S3 | 同 S1 但被推版本的 `.lumos/lint-waivers.json` 內容是 `{` | 擋下文字含「放行檔讀不了」,不含「無規格」 | `_choice_push_waivers` 的既有約定:讀不了不可以當成沒有放行(AI 自定順序,2026-12-06) |
| S3 | 範圍碰到一份條款全是 [manual:] 的進行中計劃,被推版本的放行檔內容是 `{` | 印「只能人驗」、回 `[]`,不含「放行檔讀不了」 | 本計劃範圍 1:只改無規格那一支,其他路徑不變(前掃 2026-12-06 指出提早讀會改到這條) |
| S4 | S1 的 repo,在頂端跑 `code-loop pass` 走到選擇點預判 | 預判回 `[]`;治理帳沒有 site=pass 的 choice-kill blocked | 推送與 pass 預判共用同一支判定([[Projects/改動選擇點都要有需求守住_計劃]] 代碼審通過前自動跑選擇點那段) |
| S9 | 讀 `skills/kotlin-idioms/checks-catalog.md` | C-18 列含「框架必要呼叫」與 `setContent`;〈乾節點規則〉說明段含「不是乾節點列」 | 本計劃範圍 2:型錄是規則的單一來源([[Systems/kotlin規則包]] WHY) |
| S11 | S10 的 repo,照印出的建置設定指令建節點、`lumos new system 主畫面 --code app/src/main/java/x/MainActivity.kt --responsibility …` 後重新暫存 | `home check --staged` rc 0 | 議題〈什麼條件算修好〉:印出的路要走得通 |
| S14 | 讀 `skills/lumos-project-notes/commands/06-代碼審與推送.md` | 選擇點存活那列含「放行過的行不算無規格」 | 議題〈症狀〉:照手冊做照擋,手冊要講清楚 |
| S7 | `MainActivity.kt` 內容為 Android Studio 空白 Activity 範本(含 `enableEdgeToEdge()`) | choice-points 的 mutant 與 not_unique 行數都是 0 | 議題〈什麼條件算修好〉「框架樣板不產生選擇點」;`enableEdgeToEdge` 依 Android 官方空白 Activity 範本(AI 自定納入,2026-12-06) |
| S6 | 樣本裡非覆寫函式的 `super.onCreate(null)` | C-18 命中 | 本計劃範圍 2:要覆寫才排除(AI 自定,2026-12-06) |
| S6 | 樣本裡 `setContent { … }` lambda 內非最後陳述 `save(count)` | C-18 命中 | 本計劃範圍 2:lambda 內部照掃 |
| S10 | 上述五支檔、沒有 Systems 節點,`lumos home check --staged` | rc 1;恰好一行含 `lumos new system 建置設定`,同一行有 `--code gradlew`、`--code build.gradle.kts`、`--code settings.gradle.kts`、`--code app/build.gradle.kts` 與 `--responsibility` | 議題〈什麼條件算修好〉「骨架提交有一條不必逐檔建節點的路」 |
| S12 | `Systems/建置` 管 `build.gradle.kts`,新增 `feature/build.gradle.kts` | 訊息含「候選家:建置」與 `lumos append Systems/建置 about_code feature/build.gradle.kts` | 本計劃範圍 3(AI 自定,2026-12-06) |

## 實務隱患

- 範圍 1 只在要擋無規格的那一刻讀放行檔:那條路上放行檔讀失敗,擋下原因從「無規格」變成「放行檔讀不了」(S3 釘);計劃算不出來、沒有可守的測試這兩條既有放行路徑不讀放行檔、行為不變(S3 第二段釘)。讀檔走既有時限 `_CHOICE_GOV_BUDGET`。
- 範圍 1 讓「全部放行」在沒計劃時放行:放行本身要人逐行寫理由(至少 10 實字、標等價/不是需求/不適用),沒有互動終端時記成 AI 放的,推送前小結與健檢會一直列到人在終端 `--ack --all`(既有機制),所以 AI 自己放行繞過無規格看得到。
- 範圍 2 的殘留誤排除:自家基底類別的覆寫函式裡 `super.onXxx()`,刪掉它若是業務改變,現在不再產生壞法。
REVISIT:2027-03-31 看 `lumos loop escape --list` 與 `gov --stats` 的「乾節點候選」,有沒有一筆漏網是自家基底類別的 `super.on…` 被刪;有就把 C-18 的 super 排除改成只認框架類別名單
- 範圍 2 的樣本只在有 ast-grep 的機器上真跑(本機沒有時只核標記,CI 裝了照跑);新樣本放新檔,不移動既有樣本行號。
- 範圍 3 的建置腳本判定只看檔名;有人把非建置用途的檔取名 `xxx.gradle.kts` 會被歸進建置組(只影響訊息排版,不影響判定)。
- 範圍 3 的指令預填節點名「建置設定」:專案已有同名節點時 `lumos new system` 會拒建,訊息照現行由 new 自己講;不另判。
- 超大輸入:範圍 3 只在擋下訊息多一次檔名比對,範圍 1 多一次集合扣除,都是線性。

已排除:金流:只改推送前檢查、規則包與擋下訊息,不碰付款或帳務
已排除:對外送出:全部本機執行,不發對外請求
已排除:不可逆:程式、規則與筆記都能 git revert;不新增治理帳欄位
守衛面:範圍 1 改推送前選擇點閘的放行條件、範圍 3 改提交前檢查的訊息,這一類不排除

## 落點

- [[Systems/規格閘]]:推送前選擇點那一道先讀放行檔(範圍 1),寫回一行 WHY(先讀放行再判無規格,不翻 S17)。
- [[Systems/kotlin規則包]]:C-18 不刪清單、新樣本、型錄兩處(範圍 2),寫回 WHY(框架必要呼叫放 C-18 不放乾節點的理由)。
- [[Systems/每支檔有家]]:擋下訊息建置腳本合組(範圍 3),寫回 WHY(不豁免、只改訊息)。
- `skills/lumos-project-notes/commands/06-代碼審與推送.md` 與議題(範圍 4);.md 不需要家。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 框架必要呼叫不當選擇點 | Google 差異式變異測試:不產生沒人要補測試的壞法,不可刪的節點照附錄 A.1.12;啟發式會同時壓掉相關節點,是已知取捨 | https://arxiv.org/pdf/2102.11378 |
| 框架必要呼叫不當選擇點 | PIT 的 `avoidCallsTo`:列出的方法所在那一行不產生壞法,是變異測試工具排除框架呼叫的既有做法 | https://groups.google.com/g/pitusers/c/TpfMvwYUZb4 |
| `super.onXxx` 一定要呼叫 | Android 覆寫生命週期不呼叫 super 會在執行時丟 `SuperNotCalledException`;`@CallSuper` 標記與 lint 的 MissingSuperCall 檢查 | https://stkent.github.io/2020/06/21/two-ways-to-avoid-skipping-super.html 、https://errorprone.info/bugpattern/MissingSuperCall |
| 建置腳本一篇管、不豁免 | CODEOWNERS 用預設擁有者加路徑規則,讓每支檔(含根目錄建置檔)都有擁有者;沒擁有者的路徑任何人都能改 | https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners |
| 建置腳本一篇管、不豁免 | monorepo 治理範例對根目錄 `package.json` 這類建置設定另立擁有者 | https://vercel.com/academy/production-monorepos/code-governance |
| 先讀放行再判 | 放行檔讀不了不當成沒放行也不當成全放行(`_choice_push_waivers` 的說明) | `scripts/lumos` |

PRIOR-ART:(範圍 2)PIT 的 `avoidCallsTo` 與 Google 論文的不可刪節點清單:排除「呼叫本身」的刪除壞法,不排除整段範圍;我們放在刪陳述規則的不刪清單,跟附錄 A.1.12 同一處
RETIRE-IF:(範圍 2)Kotlin 選擇點改成有型別資訊的分析(能判父類別是框架類別),或 C-18 的框架排除被記到一筆逃逸 → 改成框架類別名單或撤掉這兩支
PRIOR-ART:(範圍 3)CODEOWNERS 的預設擁有者加路徑規則:每支檔都要有擁有者,建置檔集中給一個擁有者;不採豁免
RETIRE-IF:(範圍 3)每支檔有家改成依檔案種類自動歸家,或連續 120 天沒有一次擋下訊息印出建置設定那組 → 拆掉合組、回到純資料夾分組
PRIOR-ART:(範圍 1)本 repo 選擇點閘既有的「放行過的行不算」判定(`_choice_push_judge`),只把它提早到判無規格之前;沒查到需要另立形狀的外部做法
RETIRE-IF:(範圍 1)無規格改成可按形狀放行或撤掉無規格這條擋 → 這個提早讀檔不再需要

## 回退

- 範圍 1:還原提交即可;沒有新帳欄位。
- 範圍 2:還原 `sbr.yml`、型錄與新樣本;已記的 choice-kill 帳照留(行指紋不變,還原後那幾行重新要處置)。
- 範圍 3、4:只改訊息與文字,還原提交即可。
- 推送前掛鉤沒有改到,不用重簽;消費專案要 `lumos update` 才拿到新版或還原版。

## 審計修正紀錄
