---
type: project
status: doing
created: 2026-12-17
updated: 2026-12-17
tags:
  - type/project
  - status/doing
  - scope/guards-gates
lands_in:
  - Systems/gradle模組認法
  - Systems/pitfalls-code-loop
  - Systems/每支檔有家
  - Systems/android-e2e-acceptance
  - Systems/棧別提問表態閘
  - Systems/test-guard
related:
  - "[[Projects/Android多模組支援總路線_計劃]]"
  - "[[Projects/原始碼集分類統一判測試_計劃]]"
---
# 原始碼集專案宣告_計劃

白話:工具判斷「這支檔是測試還是正式碼」只看資料夾名字的形狀。有三種情況光看名字一定判錯:測試專用模組(效能基準這類,測試碼放在叫 `main` 的資料夾裡)、名字以 `Test` 結尾的產品風味(例如 `abTest`,其實是正式碼)、正式碼的套件資料夾剛好叫 `test`。這份計劃讓專案在自己的設定檔寫明「這個資料夾是正式碼」或「這個資料夾是測試」,每項附理由;工具讀主線那一版的宣告(分支不能靠改設定把自己排除),在前一半改接過的那幾道檢查生效。這是 [[Projects/Android多模組支援總路線_計劃]] 第二批的後一半,前一半是 [[Projects/原始碼集分類統一判測試_計劃]]。

## 名詞

- **原始碼集**:Gradle 模組裡 `src/` 底下的一層資料夾(`main`、`test`、`debug`、`commonTest`…),每個放一組程式與資源。
- **名字規則**:前一半做的、只看原始碼集名字形狀的分類,主說明在 [[Systems/gradle模組認法]]。
- **宣告**:專案設定檔 `.lumos/config.json` 裡新的 `source_sets` 清單,一項指一個資料夾、寫它是正式碼還是測試。
- **可信版本**:目前提交與主線的分叉點那一版。目標架構宣告、選擇點的略過資料夾都讀這一版(程式裡的 `_trusted_decl_ref`)。
- **提問類**:風險掃描裡只出題或提示、不改風險分級的那幾處(棧別題、情境題、決策列、角色、不可逆提示)。
- **字面樣式**:程式裡的 `_PITFALL_DIFF_TEST_PAT`,一條只看路徑文字的正規式(任何位置的 `test/`、`tests/` 資料夾、`test_` 開頭或 `_test.` 的檔名…),命中的檔整支當測試。
- **風險型樣、風險分級**:風險掃描逐行找危險寫法(刪資料、改權限這類),命中的種類決定這批改動要過哪一級代碼審(light、standard、high)。
- **測試地圖**:另一支判測試檔的函式 `_testmap_is_test`,給「改了這支檔該跑哪些測試」用;只認剛好叫 `test`、`tests` 的資料夾與幾種檔名。
- **每支檔有家**:每支程式檔要有一篇管它的筆記(守檔筆記);測試檔免。判測試用 `_nodehome_is_test`,回頭重讀與存量漂移兩道檢查也用它。
- **旁證、版面**:每支檔有家認測試資料夾時,要同一個模組裡有同副檔名的正式碼才算(旁證);這份「哪個模組有哪些正式碼」的資料叫版面(`_nodehome_layout` 算的)。
- **選擇點**:改到的 Kotlin 行逐行換一種壞寫法、看測試會不會紅的那道檢查;測試檔的行不挑。
- **實機驗收**:改到 App 的檔要有這一版在實機上跑過的紀錄;沒寫 `exclude` 時預設排除測試資料夾。要驗哪些檔算出來的指紋叫指紋範圍。
- **新增告警閘**:推送前對改到的檔跑檢查工具(detekt 這類)、擋新冒出來的告警。
- **架構對齊、舊檔清單**:審查時拿同層最像的檔當鄰居對照寫法;`_arch_code_file` 決定哪些檔要對照,同一支也決定目標架構的舊檔清單收哪些檔。
- **測試防竄改、Room 守衛**:另外兩道各有自己判測試路徑寫法的檢查(改測試期望值的偵測、資料庫遷移的守衛)。
- **有官方保證的前綴**:原始碼集名以 `test`、`androidTest` 開頭;Android 建置外掛禁止建置類型與產品風味(同一個 App 出不同版本的設定)用這兩個前綴,所以一定不是正式碼。
- **語言資料夾**:原始碼集底下的 `kotlin` 或 `java` 那一層。
- **行程層**:Python 模組層的變數,一次指令執行期間都在。
- **已知答錯清單**:版型語料測試(`t_android_layout_corpus`)裡列出「目前哪幾格判錯、刻意不修」的清單。
- **測試專用模組**:套 `com.android.test` 外掛的模組(效能基準、基準設定檔),整個模組都是測試。

## 為什麼

- 前一半的名字規則有三種認不出的情況,計劃〈實務隱患〉與回頭條件都把出口指到「後一半的專案宣告」:
  - 以 `Test` 結尾的產品風味被當成測試 → 提問類少提問,而且沒有任何訊息。
  - 測試專用模組的測試碼在 `src/main` → 被當正式碼:要求有守檔筆記、出棧別題與情境題、選擇點挑它的行、改了要重跑實機。
  - 跨平台的 `commonTest`、`androidUnitTest` 這類在實機驗收範圍裡 → 改測試也要重跑實機(前一半為了不放掉擋人的判定,刻意只認有官方保證的前綴)。
- 另有一種更早就在的:正式碼套件資料夾叫 `test`(`app/src/main/java/com/x/test/Foo.kt`)會被字面樣式整支當測試,風險型樣不掃、題目不出,同樣沒有訊息。
- 誰會用到:多模組、有產品風味、有效能基準模組或跨平台模組的 Android 專案;沒寫宣告的專案行為完全不變。

PRIOR-ART: 最小解在專案設定這一層,借工具裡已有的「略過資料夾」設定的整套形狀(每項一個資料夾加理由、任一項寫壞整個鍵不用、讀可信版本;[[Projects/選擇點存活處置提速_計劃]])。業界(2026-12-17 查):覆蓋率工具 Kover 讓使用者用原始碼集名宣告排除、預設只排 `test`(https://kotlin.github.io/kotlinx-kover/gradle-plugin/);SonarQube 用 `sonar.sources`、`sonar.tests` 兩份資料夾清單,明寫的蓋過自動推導(https://docs.sonarsource.com/sonarqube-server/2026.6/project-administration/adjusting-analysis/setting-analysis-scope/setting-initial-scope);detekt 的排除是掛在規則上的路徑樣式(https://detekt.dev/docs/introduction/configurations/);ESLint 用路徑樣式分組(https://eslint.org/docs/latest/use/configure/configuration-files)。採用:資料夾清單(SonarQube 的形狀)、宣告蓋過內建判斷。不採:路徑萬用字元(一個寫太寬的樣式會安靜吃掉整個專案;既有的略過資料夾設定也禁)、從建置檔的外掛代號自動認測試專用模組(宣告已涵蓋,而且建置檔是分支自己的內容)。設定讀哪一版:沒有找到專講「測試判定設定」的文件,通用做法是從基底分支取設定(GitHub 的 CODEOWNERS 取基底分支那一版:https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners;`pull_request_target` 在預設分支的內容上跑:https://docs.github.com/en/actions/reference/events-that-trigger-workflows#pull_request_target),本工具已有同樣做法。

RETIRE-IF: 連續六個月沒有任何消費專案的設定檔出現 `source_sets`(看各消費專案主線的設定檔),而且前一半〈實務隱患〉列的三種誤認也沒有新實例,就把這個鍵與讀它的程式撤掉。

## 需求原話

- [Q1] 使用者 2026-12-11
  > 多模組這件事排進項目裡，大型專案應該都是多模組的架構
- [Q2] 使用者 2026-12-15
  > 無人值守，我授權你全權決定，直到這個議題搞定為止

這兩句只定了方向與授權。鍵名、欄位、讀哪一版、在哪幾道生效、哪些不做,都是 AI 照總路線第二批的後一半清單、前一半留下的回頭條件與上面查到的業界做法定的,沒有一項是使用者逐字說的,所以不寫〈出處舉證〉表。

## 現況

- 共用分類(`_srcset_hit`、`_srcset_kind`、`_srcset_sure_test`、`_srcset_is_test_code`)只吃一條路徑,不知道專案。
- 會把檔整支當測試的字面樣式(`_PITFALL_DIFF_TEST_PAT`)認任何位置的 `test/`、`tests/` 資料夾,所以正式碼套件叫 `test` 的檔會被 `_stack_changed_ok` 排除在風險型樣掃描與新增告警閘的送檢之外。
- 可信版本的算法與設定檔在某一版的讀法都有現成的(`_trusted_decl_ref`、`_lumos_config_at_ref`),目標架構宣告、角色鏡頭、選擇點略過資料夾三處在用。

## 範圍

1. 設定鍵與讀法:`.lumos/config.json` 頂層新增 `source_sets`;新增 `_srcset_decl_config`(驗形狀)、`_srcset_decl_at`(讀可信版本)、`_srcset_decl_install`(指令開頭只記下專案根;第一次有判斷要用時才讀)、`_srcset_declared`(路徑 → `main`、`test` 或 None)。細節見〈設定鍵〉〈讀哪一版〉。[[Systems/gradle模組認法]]
2. 共用分類讀宣告:`_srcset_kind`、`_srcset_sure_test`、`_srcset_is_test_code`、`_scan_test_path` 先問宣告,有宣告照宣告答。[[Systems/gradle模組認法]]、[[Systems/pitfalls-code-loop]]、[[Systems/棧別提問表態閘]]
3. 每支檔有家、選擇點、實機驗收讀宣告:`_nodehome_is_test`、`_choice_is_test`、`_e2e_default_excluded`。宣告成測試的不用旁證。[[Systems/每支檔有家]]、[[Systems/android-e2e-acceptance]]、[[Systems/test-guard]]
4. 往嚴的方向多兩處:宣告成正式碼的檔,`_stack_changed_ok`(風險型樣掃描與新增告警閘的送檢範圍)與 `_is_code_file`(判「這次有沒有改到程式檔」,風險分級、小改動閘的擴散判定、推送前選測試子集三處共用)不再因為字面樣式或測試地圖把它當測試。宣告成測試在這兩處不生效。[[Systems/pitfalls-code-loop]]
5. 沒宣告時不變:沒有 `source_sets`、鍵寫壞、讀不到可信版本時,每支判斷的答案跟改之前相同。
6. 筆記、說明文件與程式註解同步:見〈同步清單〉。
7. 實跑:在多模組實驗專案的副本上寫宣告,新舊兩版各跑風險掃描與每支檔有家,結果寫成驗證紀錄。

## 做法

### 設定鍵(範圍 1)

```json
{"source_sets": [
  {"dir": "benchmark", "kind": "test", "why": "效能基準模組,套 com.android.test,整個模組都是測試"},
  {"dir": "app/src/abTest", "kind": "main", "why": "abTest 是產品風味,這裡是出貨的正式碼"}
]}
```

- 清單,最多 200 項;每項正好三個鍵。
- `dir`:從專案根算起的資料夾,至少一段。合法性先走設定檔共用的 `_config_glob_error`,再照既有的 `_choice_skip_dir_ok` 的寫法擋:空段、`.`、`..`、反斜線、控制字元、萬用字元(`*`、`?`、`[`、`]`);結尾一個 `/` 先去掉;比對前轉成 NFC。同一個 `dir` 出現兩次算寫壞。
- `kind`:只收 `main`(正式碼)與 `test`(測試)兩個值。不分本機測試與裝置測試:前一半的三分法到現在沒有任何一道在用,用到時再加。
- `kind` 是 `main` 的項,`dir` 的最後兩段不能是 `src/` 加上 `test` 或 `androidTest` 開頭的名字(`_SRCSET_SURE_TEST_NAME_RE` 認的):建置外掛保證那不是正式碼,寫了就是寫錯。
- `why`:至少 10 個實字(標點、空白不算),跟略過資料夾設定同一個下限與同一支計數。
- 任何一項不合法 → 整個鍵這次不用,印一行警告;警告只寫第幾項與固定原因,不回填專案寫的值(回傳形狀同 `_choice_skip_dirs_config`)。
- 比對:檔案路徑落在 `dir` 底下才算(逐段比,`app/src/ab` 不吃 `app/src/abTest/…`);多項同時命中時取段數最多的那一項(寫得最具體的贏)。

### 讀哪一版(範圍 1)

- 指令解析完參數後呼叫一次 `_srcset_decl_install`,它只把專案根記在行程層(不讀檔、不跑 git);第一次有判斷呼叫 `_srcset_declared` 時才真的讀,結果放在行程層的 `_SRCSET_DECL`,同一次執行不再讀第二次。用不到分類的指令因此零成本;沒經過指令入口的呼叫(測試總檔在同一個行程裡直接呼叫函式)沒有專案根,當作沒有宣告。
- 放行程層的理由:共用分類有二十多個呼叫點只拿得到一條路徑,逐處加參數要改七個入口的整條呼叫鏈;一次執行只對一個專案,行程層的值不會混。「隨專案狀態而變的行程層變數」在這支程式裡是新的形狀(既有的行程層變數如 `_TESTMAP_DIR_RE` 只是惰性建立的常數),代價寫在〈實務隱患〉。
- 專案根:目前工作目錄所在的 git 專案;指令帶了指到別的專案的 `--repo` 類參數時改用那個專案。
- **一律讀可信版本,不先看工作目錄那一份**(先看工作目錄的話,分支把宣告整段刪掉就等於撤掉主線的宣告)。可信版本:`_trusted_decl_ref`,起點給目前提交、`no_mainline_reads_base=False`(找不到主線時不讀)、說明文字用新增的常數 `_TRUSTED_REF_WHY_SRCSET`(三句:找不到主線、沒有共同祖先、git 失敗;結尾都是「這次不讀 source_sets,照名字規則判」)。再用 `_lumos_config_at_ref`(嚴格模式)讀那一版的設定檔。
- 各種讀不到怎麼辦(都當作沒有宣告、照名字規則走):
  - 那一版沒有設定檔、或有設定檔但沒有這個鍵 → 不出聲。
  - 那一版的設定檔讀不懂 → 原文有 `source_sets` 這個字才印一行提醒(同略過資料夾設定的做法)。
  - git 失敗或逾時、沒有共同祖先 → 印一行提醒。
  - 找不到主線 → 工作目錄那份設定檔的原文有 `source_sets` 才印一行提醒(沒用這個功能的專案不出聲)。
- 後果要講明:**分支上新寫、改寫或刪掉的宣告,在合進主線之前都不生效**,不管是往鬆還是往嚴。只讓往嚴的宣告即時生效要多一條讀取路徑,這份不做。
- 整個讀取設三秒上限(傳給每支 git 的 `deadline`);超過當作 git 失敗。

### 宣告在哪裡生效(範圍 2、3、4)

準則:**宣告成測試,只在前一半改接過的呼叫點生效,不改風險分級;宣告成正式碼,另外在兩處往嚴的地方生效。**

| 判斷 | 宣告成 `test` | 宣告成 `main` |
|---|---|---|
| `_srcset_kind` | 回本機測試 | 回正式碼 |
| `_srcset_sure_test` | 真 | 假 |
| `_srcset_is_test_code` | 檔名以 `.kt`、`.java` 結尾就真(不要求語言資料夾) | 假 |
| `_scan_test_path`(提問類九處) | 真(不限副檔名) | 假,連字面樣式命中也蓋掉 |
| `_nodehome_is_test`(每支檔有家、回頭重讀、存量漂移) | 真,不用旁證 | 假,排在測試地圖前面 |
| `_choice_is_test`(選擇點) | 真 | 假,排在原本較寬的字尾字首比對前面 |
| `_e2e_default_excluded`(實機驗收,沒寫 `exclude` 時) | 排除 | 不排除 |
| `_stack_changed_ok`(風險型樣掃描、新增告警閘送檢) | 不讀宣告,照舊 | 字面樣式命中也照樣放行去掃 |
| `_is_code_file`(有沒有改到程式檔:風險分級、小改動閘擴散、推送前選測試子集) | 不讀宣告,照舊 | 不再被當測試,其餘條件照舊 |

- `_is_code_file` 經由 `_nodehome_is_test` 判測試;為了讓「宣告成測試」不影響分級,`_nodehome_is_test` 加一個只有 `_is_code_file` 會給的參數 `grading`,給了就略過「宣告成測試」那一條。
- `_choice_skip_dir_ok`(驗略過資料夾設定的形狀)現在借 `_choice_is_test` 判「這是不是測試原始碼集」;為了不讓宣告改變那份設定合不合法,把 `_choice_is_test` 原本的內容搬成只看名字的內層 `_choice_is_test_by_name`,宣告只加在外層,`_choice_skip_dir_ok` 改叫內層。
- 宣告成測試在實機驗收生效,是這個鍵唯一會放掉擋人判定的地方。依據:宣告在主線上、有人寫了理由,效力比照「有官方保證的前綴」;跨平台專案改測試不用重跑實機就是靠這一條。

### 不變的幾處(範圍 5)

- 測試地圖(`_testmap_is_test`)、架構對齊與舊檔清單(`_arch_code_file`)、架構對齊找同層鄰居的檔名比對、選擇點算覆蓋的原始碼集常數、測試防竄改與 Room 守衛的寬判法:都不讀宣告。
- 略過資料夾設定的合法性(`_choice_skip_dir_ok`)不讀宣告。
- `_SRCSET_DECL` 是空的時候,範圍 2、3、4 的每支判斷都直接走原本的程式路徑。

### 效能

- 用不到分類的指令:多記一個專案根,不讀檔、不跑 git。
- 用到分類的指令:第一次判斷時多三次 git(找主線、算分叉點、讀那一版的設定檔),各幾十毫秒,一次執行只付一次;之後每條路徑對清單逐項比段,清單上限 200 項。

### 同步清單(範圍 6)

- [[Systems/gradle模組認法]]:宣告的規則、讀哪一版、生效表;「會認錯清單」各項補上「可用宣告更正」。
- [[Systems/pitfalls-code-loop]]、[[Systems/棧別提問表態閘]]、[[Systems/每支檔有家]]、[[Systems/android-e2e-acceptance]]、[[Systems/test-guard]]:各補一行宣告怎麼影響這一道。
- [[Systems/規格閘]]:小改動閘的擴散判定經由 `_is_code_file` 會看宣告成正式碼的檔,補一行。
- [[Projects/原始碼集分類統一判測試_計劃]]:〈實務隱患〉的回頭條件(2027-01-31 那一條)改寫成已上線、指到這份。
- [[Projects/Android多模組支援總路線_計劃]]:第二批後一半標完成,沒做的項目各寫去向。
- lumos-project-notes 的指令說明:加一列「名字規則認錯了怎麼辦」指到這個鍵。
- 程式註解:`_scan_test_path` 與共用分類常數上方的準則段補上宣告。

## 不做

- 不從建置檔的外掛代號自動認測試專用模組:宣告已涵蓋;建置檔是分支自己的內容,自動認等於讓分支決定自己要不要被查。
- 不讓往嚴的宣告(`main`)在分支上即時生效:要多一條讀被推那一版的路徑,先看有沒有人需要。
- 測試地圖不改:它有自己的規格與「不動」的決定([[Issues/各棧測試資料夾被當成要家]]);認不得變體測試資料夾的後果是 `testmap affected` 少建議幾支測試,不擋人。
- 架構對齊與舊檔清單不跟:舊檔清單的條款明訂含 `androidTest`、`testFixtures` 的檔;代價是多問、不少查。
- 測試原始碼集裡的風險型樣照掃(宣告成測試也照掃、照算分級):風險型樣命中是要不要過代碼審的依據,不讓設定檔改它。
- 測試防竄改、Room 守衛、選擇點算覆蓋三支寬判法不併進共用分類:它們認的範圍包住共用分類,併進去只會讓原本認得的變不認得;沒有因此出過錯。
- 規則包裡只看測試碼的規則的檔案樣式不改、新增告警閘照舊只把字面樣式當測試(唯一的例外是範圍 4:宣告成正式碼的檔字面樣式命中也照樣送檢):那些規則靠「測試原始碼集照樣送檢」才跑得到,兩邊不一致是刻意的(前一半〈實務隱患〉已寫)。
- 不分本機測試與裝置測試;舊跨平台版面的 `androidTest` 指本機測試這件事,在只分「測試、正式碼」時沒有差別。
- 不提供指令幫忙產生宣告;手寫設定檔。

## 驗收條款

- [S1] 當一份設定內容交給 `_srcset_decl_config` 時,合法的 應 回每項的資料夾段與種類;任何一項不合法(預期值表 S1 各列)應 回空清單與一行警告,警告 不應 含專案寫的值 [test:t_srcset_decl_config] [scope:1]
- [S2] 當可信版本的設定檔有宣告、而分支自己那一版改了或刪了宣告時,`_srcset_decl_at` 應 回可信版本那一份;沒有任何判斷問過宣告時 不應 呼叫任何 git、問過第二次 不應 再讀;沒有共同祖先、git 失敗、那一版讀不懂(原文有這個鍵)、找不到主線(工作目錄的設定原文有這個鍵)時 應 回空清單與一行提醒;那一版沒有設定檔或沒有這個鍵時 應 回空清單、不出聲 [test:t_srcset_decl_trusted] [scope:1]
- [S3] 當宣告裝上之後,〈宣告在哪裡生效〉表的九支判斷 應 對預期值表 S3 的每條路徑回表上的答案(含多項命中取最具體的一項、資料夾名只是前綴相同的不算命中);略過資料夾設定的合法性 應 跟沒裝宣告時相同 [test:t_srcset_decl_apply] [scope:2,3,4]
- [S4] 當沒有裝上任何宣告時,版型語料二十八條路徑交給七支判斷的答案與已知答錯清單 應 跟前一半驗收時相同(`t_android_layout_corpus` 現有的清單逐格比);測試地圖、`_arch_code_file` 在裝上預期值表 S3 的全部宣告之後,對 S3 每條路徑的答案 應 跟沒裝時相同 [test:t_srcset_decl_none_same] [keeps] [scope:5]
- [S5] 當指令帶著宣告實際跑一次時(用臨時 git 專案:主線有宣告、分支新增一支落在宣告成測試的資料夾裡的 Kotlin 檔),`pitfalls --diff` 不應 對它出棧別題;把主線的宣告拿掉重跑,應 出題 [test:t_srcset_decl_cli] [scope:1,2]
- [S6] 當實作完成時,〈同步清單〉列的每一處 應 都改到 [manual:實作後逐處打開核對,結果記進本計劃實作紀錄] [scope:6]
- [S7] 當實驗專案的副本在主線寫了宣告(把一個模組宣告成測試、把一個以 Test 結尾的風味資料夾宣告成正式碼)時,新版工具 應 照宣告回答;同一個提交用改之前的工具跑,答案 應 相反 [manual:照預期值表 S7 的步驟在實驗專案副本實跑新舊兩版,輸出重點寫成驗證紀錄並用 plan_refs 連回本計劃] [scope:7]

## 預期值表

這張表每改一次都要重新簽核(`lumos signoff <計劃> --expected`)。

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | `{"source_sets":[{"dir":"benchmark","kind":"test","why":"效能基準模組整個都是測試碼"},{"dir":"app/src/abTest/","kind":"main","why":"這是產品風味出貨的正式碼"}]}` | 兩項:(`benchmark`,test)、(`app/src/abTest`,main);沒有警告 | 〈設定鍵〉:結尾一個斜線先去掉 |
| S1 | 沒有 `source_sets` 鍵;設定內容是 None | 空清單、沒有警告 | 〈設定鍵〉;沒用這個功能的專案不出聲 |
| S1 | `source_sets` 不是清單;某項不是物件;某項多一個鍵或少一個鍵 | 空清單、一行警告 | 〈設定鍵〉:每項正好三個鍵;任一項壞整個鍵不用 |
| S1 | `dir` 是空字串、`.`、`a/../b`、`/a`、`./a`、`a//b`、`a\\b`、`app/src/*`、`a/b?`、含換行 | 各自都是空清單、一行警告 | 〈設定鍵〉`dir` 的規則;借 `_choice_skip_dir_ok` 的擋法 |
| S1 | `kind` 是 `device-test`、`Test`、空字串、數字 | 空清單、一行警告 | 〈設定鍵〉:只收 `main` 與 `test` |
| S1 | `why` 只有 9 個實字;`why` 不是字串 | 空清單、一行警告 | 〈設定鍵〉:至少 10 個實字 |
| S1 | 兩項的 `dir` 相同(其中一項結尾多一個斜線) | 空清單、一行警告 | 〈設定鍵〉:同一個資料夾出現兩次算寫壞 |
| S1 | `{"dir":"app/src/test","kind":"main",…}`;`{"dir":"app/src/androidTestDemo","kind":"main",…}` | 空清單、一行警告 | 〈設定鍵〉:建置外掛保證這兩個前綴不是正式碼 |
| S1 | `{"dir":"shared/src/androidTest","kind":"test",…}`;`{"dir":"app/src/commonTest","kind":"main",…}` | 合法 | 〈設定鍵〉:限制只針對 `main` 配有保證的前綴 |
| S1 | 201 項合法的宣告 | 空清單、一行警告 | 〈設定鍵〉:最多 200 項 |
| S1 | 警告文字(上面各列) | 不含該項的 `dir`、`why` 原文 | 〈設定鍵〉:不回填專案寫的值 |
| S2 | 主線提交的設定有一項宣告;分支提交把整個 `source_sets` 鍵刪掉(另一例:把整個設定檔刪掉);在分支上讀 | 回主線那一項 | 〈讀哪一版〉:一律讀可信版本,不先看工作目錄 |
| S2 | 主線沒有宣告;分支提交新增一項;在分支上讀 | 空清單、沒有提醒 | 〈讀哪一版〉:分支上新寫的宣告合進主線前不生效 |
| S2 | 記下專案根之後沒有任何判斷問宣告;之後連問兩條路徑 | 前者 git 一次都沒被呼叫;後者只讀一次 | 〈讀哪一版〉:第一次要用才讀、一次執行只讀一次 |
| S2 | 可信版本沒有設定檔;可信版本有設定檔但沒有這個鍵 | 空清單、沒有提醒 | 〈讀哪一版〉各種讀不到 |
| S2 | 沒有記下專案根就問宣告(同一個行程裡直接呼叫函式) | 空清單、沒有提醒、不跑 git | 〈讀哪一版〉第一條 |
| S2 | 專案沒有叫 main 或 master 的分支而工作目錄的設定原文有 `source_sets`;分支與主線沒有共同祖先;可信版本的設定檔是壞的 JSON 而原文有 `source_sets` | 各自空清單、一行提醒(提醒結尾是「這次不讀 source_sets,照名字規則判」) | 〈讀哪一版〉各種讀不到;`_TRUSTED_REF_WHY_SRCSET` |
| S2 | 專案沒有叫 main 或 master 的分支,工作目錄的設定原文沒有 `source_sets`;可信版本的設定檔是壞的 JSON 而原文沒有 `source_sets` | 各自空清單、沒有提醒 | 〈讀哪一版〉:沒用這個功能的專案不出聲 |
| S3 | 宣告 `benchmark`=test。路徑 `benchmark/src/main/kotlin/a/B.kt` | `_srcset_kind` 本機測試;`_srcset_sure_test` 真;`_srcset_is_test_code` 真;`_scan_test_path` 真;`_nodehome_is_test`(空版面)真;`_choice_is_test` 真;`_e2e_default_excluded` 真;`_stack_changed_ok` 真(照舊放行去掃);`_nodehome_is_test` 帶 `grading` 時假 | 〈宣告在哪裡生效〉表 `test` 欄 |
| S3 | 同上宣告。路徑 `benchmark/src/main/AndroidManifest.xml` | `_srcset_is_test_code` 假(不是 `.kt`、`.java`);`_scan_test_path` 真;`_e2e_default_excluded` 真 | 表:提問類與實機驗收不限副檔名 |
| S3 | 同上宣告。路徑 `benchmarks/src/main/kotlin/a/B.kt`、`app/benchmark/X.kt` | 各支的答案跟沒宣告時相同 | 〈設定鍵〉:逐段比、從專案根算起 |
| S3 | 宣告 `app/src/abTest`=main。路徑 `app/src/abTest/kotlin/a/F.kt` | `_srcset_kind` 正式碼;`_srcset_is_test_code` 假;`_scan_test_path` 假;`_nodehome_is_test`(版面含同模組 `commonMain` 的 `.kt`)假;`_choice_is_test` 假;`_e2e_default_excluded` 假 | 表 `main` 欄;沒宣告時這幾格分別是本機測試、真、真、真、真、假 |
| S3 | 宣告 `app/src/main/java/com/x/test`=main。路徑 `app/src/main/java/com/x/test/Foo.kt` | `_scan_test_path` 假;`_stack_changed_ok` 真;`_nodehome_is_test` 假(帶不帶 `grading` 都假) | 表:宣告成正式碼蓋掉字面樣式與測試地圖;沒宣告時三格是真、假、真 |
| S3 | 同上宣告。臨時資料夾裡真的有這支 `.kt` 檔,交給 `_is_code_file` | 真(沒宣告時假) | 表最後一列:宣告成正式碼的檔算程式檔 |
| S3 | 宣告 `benchmark`=test。臨時資料夾裡真的有 `benchmark/src/main/kotlin/a/B.kt`,交給 `_is_code_file` | 真(跟沒宣告時相同) | 表最後一列:宣告成測試不改「有沒有程式檔」 |
| S3 | 宣告 `app/src/abTest`=main。略過資料夾設定寫 `app/src/abTest` 一項,交給 `_choice_skip_dirs_config` | 跟沒裝宣告時相同(整個鍵不用、一行警告) | 〈宣告在哪裡生效〉:`_choice_skip_dir_ok` 叫只看名字的內層 |
| S3 | 宣告 `shared`=test 與 `shared/src/commonMain`=main。路徑 `shared/src/commonMain/kotlin/a/C.kt`、`shared/src/commonTest/kotlin/a/T.kt` | 前者照 main、後者照 test | 〈設定鍵〉:多項命中取段數最多的 |
| S3 | 宣告 `shared/src/commonTest`=test。路徑 `shared/src/commonTest/kotlin/a/T.kt` | `_e2e_default_excluded` 真(沒宣告時假) | 表;前一半留下的跨平台測試要重跑實機 |
| S5 | 臨時 git 專案:主線設定宣告 `bench`=test;分支新增 `bench/src/main/kotlin/a/B.kt`,內容含會觸發 Kotlin 棧別題的寫法 | `pitfalls --diff` 的輸出沒有棧別題;主線拿掉宣告後重跑,有 | 範圍 1、2;整條路從指令入口到提問類 |
| S6 | 〈同步清單〉六處逐處打開 | 每一處都有對應的改動 | 本計劃〈同步清單〉與範圍第 6 項 |
| S7 | 實驗專案副本:主線設定宣告一個模組=test、一個以 Test 結尾的風味資料夾=main;分支各改一支檔 | 新版:前者不出題、不要求有家,後者出題;舊版相反 | 本計劃範圍第 7 項:實驗專案實跑 |

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 用資料夾清單宣告、宣告蓋過內建判斷 | SonarQube 的 `sonar.sources`、`sonar.tests` 是資料夾清單,明寫的蓋過自動推導;Kover 用原始碼集名宣告排除 | https://docs.sonarsource.com/sonarqube-server/2026.6/project-administration/adjusting-analysis/setting-analysis-scope/setting-initial-scope ;https://kotlin.github.io/kotlinx-kover/gradle-plugin/ |
| 不收萬用字元、每項要理由、任一項壞整個鍵不用、警告不回填值 | 本工具既有的略過資料夾設定(代碼審後定的形狀) | [[Projects/選擇點存活處置提速_計劃]];程式裡 `_choice_skip_dirs_config` 的說明文字 |
| 讀可信版本、不讀分支自己那一版 | 舊否決:工具自己看資料夾名就排除會誤排正式碼,而且設定要讀主線那一版分支才不能排除自己;業界通用做法是設定取基底分支(CODEOWNERS 取基底分支那一版) | [[Projects/選擇點存活處置提速_計劃]];https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners |
| 測試專用模組要宣告、不自動認 | 官方:效能基準與基準設定檔模組是套 `com.android.test` 的獨立模組;測試碼放在哪個資料夾官方沒有明文(調研代理沒找到),實務上在 `src/main` | https://developer.android.com/macrobenchmark ;https://developer.android.com/topic/performance/baselineprofiles/create-baselineprofile |
| `main` 不能配 `test`、`androidTest` 開頭的原始碼集 | 建置外掛禁止建置類型與產品風味用這兩個前綴(前一半〈依據來源〉第二列) | [[Projects/原始碼集分類統一判測試_計劃]] |
| 宣告成測試不改風險分級、風險型樣照掃 | 前一半定的準則:會改分級的只用字面樣式;安全掃描工具預設只跳過固定幾個資料夾名(Semgrep) | [[Projects/原始碼集分類統一判測試_計劃]]〈依據來源〉 |
| 宣告成測試在實機驗收生效 | 宣告在主線上、附理由,效力比照有官方保證的前綴;跨平台預設的測試原始碼集以 Test 結尾 | https://kotlinlang.org/docs/multiplatform/multiplatform-android-layout.html ;本計劃〈宣告在哪裡生效〉 |
| 宣告放行程層、第一次要用才讀 | 共用分類的呼叫點只有路徑可用;行程層惰性建立的寫法有先例,但「隨專案狀態而變」是新的形狀(前掃代理 2026-12-17 讀程式指出:平台測試索引的快取是函式內的,不是行程層) | `scripts/lumos` 的 `_TESTMAP_DIR_RE`(`global` 加惰性建立);實測 2026-12-17:列出共用分類的呼叫點,十五處所在的函式裡有九處的參數沒有專案根 |
| 讀不到可信版本時的說明另立一份常數 | 目標架構、角色鏡頭、略過資料夾各有自己的一份(共用那份的措辭是目標架構專用,而且找不到主線時不出聲) | `scripts/lumos` 的 `_TRUSTED_REF_WHY`、`_TRUSTED_REF_WHY_ROLE`、`_TRUSTED_REF_WHY_SKIP` |

## 回退

- 怎麼退:整個提交 revert。這份不改任何帳的格式;退版後設定檔裡的 `source_sets` 會被忽略(設定檔的未知鍵本來就不報錯)。
- 升版與退版的一次性副作用:寫了宣告而且宣告落在實機驗收範圍裡的專案,宣告生效(或退版)後第一次推送前判定的指紋範圍會變,要重跑一次實機。
- 什麼時候退:出現「主線上沒有宣告、卻有檔被當成宣告過」的實例(表示讀錯版本或行程層的值混了),或沒寫宣告的專案有任何一道的答案變了。

## 實務隱患

- 宣告寫得太寬會安靜少查:把 `app` 整個宣告成測試,提問類、每支檔有家、選擇點、實機驗收對整個模組都不查。擋的只有三道:要寫理由、要先合進主線(所以過得了代碼審才生效)、風險型樣與分級不受影響。
  REVISIT:2027-03-31 看各消費專案主線的 `source_sets`:有沒有 `kind` 是 `test` 而且底下有出貨程式的項;有就把宣告成測試的 `dir` 限成至少兩段或要求底下沒有套 application 外掛的建置檔
- 分支上改宣告不即時生效,作者會以為寫了沒用。這份不加提醒(要多讀一份工作目錄的設定來比),只在指令說明與守檔筆記寫明「合進主線後才生效」。
- 直接在主線上提交(不走分支)時,可信版本是主線的上游那一版;本機 main 還沒推的宣告不生效。沒有設上游的本機 main 會讀到自己,這時宣告等於即時生效——本工具的合併一律走 PR,所以只記在這裡。
- 行程層的值在同一個行程裡對所有路徑生效,這是這支程式裡新的形狀:測試總檔在同一個行程裡跑很多案例,裝了宣告的案例一律走附帶的還原寫法(`with` 區塊:裝上、跑、離開時還原成空),不直接改那個變數。沒有守衛測試檢查這一點。
  REVISIT:[when-test:scripts/test_lumos.py::t_srcset_decl_apply][by:2027-01-31] 看測試總檔有沒有不經 with 區塊直接改 `_SRCSET_DECL` 的地方,有就補一條照語法樹比的守衛測試
- 指令用 `--repo` 類參數指到別的專案時改讀那個專案;同一次執行同時看兩個專案的指令(目前沒有)會只讀到一份。
- 資料狀態五問:新舊互讀——舊版工具忽略這個鍵,新版讀不到鍵照舊;寫一半——只讀不寫;衍生資料——實機驗收的指紋範圍會因宣告改變(見〈回退〉);時間——無;不可逆——無。
- 已排除:金流:這份只改靜態判斷讀的設定,不碰付款與金額。
- 已排除:對外送出:不寄信、不呼叫外部服務,只讀本機的 git 與設定檔。
- 已排除:不可逆:只讀不寫,不刪資料、不改帳的格式。

## 審計修正紀錄

(設計審後填)

## 實作紀錄

(實作後填)
