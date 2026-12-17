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
  - Systems/規格閘
related:
  - "[[Projects/Android多模組支援總路線_計劃]]"
  - "[[Projects/原始碼集分類統一判測試_計劃]]"
---
# 原始碼集專案宣告_計劃

白話:工具判斷「這支檔是測試還是正式碼」只看資料夾名字的形狀。有幾種情況光看名字一定判錯:測試專用模組(效能基準這類,測試碼放在叫 `main` 的資料夾裡)、名字以 `Test` 結尾的產品風味(例如 `abTest`,其實是正式碼)、名字任意的自訂測試套件。這份計劃讓專案在自己的設定檔寫明「這個資料夾是正式碼」或「這個資料夾是測試」,每項附理由;工具讀主線那一版的宣告(分支不能靠改設定把自己排除),在三道檢查生效:風險掃描要不要出題、每支檔有家、選擇點。這是 [[Projects/Android多模組支援總路線_計劃]] 第二批的後一半,前一半是 [[Projects/原始碼集分類統一判測試_計劃]]。

## 名詞

- **原始碼集**:Gradle 模組裡 `src/` 底下的一層資料夾(`main`、`test`、`debug`、`commonTest`…),每個放一組程式與資源。
- **名字規則**:前一半做的、只看原始碼集名字形狀的分類,主說明在 [[Systems/gradle模組認法]]。
- **宣告**:專案設定檔 `.lumos/config.json` 裡新的 `source_sets` 清單,一項指一個資料夾、寫它是正式碼還是測試。
- **可信版本**:這次檢查的範圍起點與主線的分叉點那一版(起點本來就在主線上時就是起點自己)。目標架構宣告、選擇點的略過資料夾都讀這一版(程式裡的 `_trusted_decl_ref`)。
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

- 前一半的名字規則有幾種認不出的情況,計劃〈實務隱患〉與回頭條件都把出口指到「後一半的專案宣告」:
  - 以 `Test` 結尾的產品風味被當成測試 → 提問類少提問、選擇點不挑它的行,而且沒有任何訊息。
  - 測試專用模組的測試碼在 `src/main` → 被當正式碼:要求有守檔筆記、出棧別題與情境題、選擇點挑它的行。
  - 自訂測試套件(名字不以 `Test` 結尾,例如 `uiTests`、`e2e`)、名字以 `Test` 結尾但同模組沒有跨平台正式碼的測試資料夾(`screenshotTest`、`integrationTest`)→ 照舊被要求有守檔筆記。
- 誰會用到:多模組、有產品風味、有效能基準模組或跨平台模組的 Android 專案;沒寫宣告的專案行為完全不變。

PRIOR-ART: 最小解在專案設定這一層,借工具裡已有的「略過資料夾」設定的整套形狀(每項一個資料夾加理由、任一項寫壞整個鍵不用、讀可信版本;[[Projects/選擇點存活處置提速_計劃]])。業界(2026-12-17 查):覆蓋率工具 Kover 讓使用者用原始碼集名宣告排除、預設只排 `test`(https://kotlin.github.io/kotlinx-kover/gradle-plugin/);SonarQube 用 `sonar.sources`、`sonar.tests` 兩份資料夾清單,明寫的蓋過自動推導(https://docs.sonarsource.com/sonarqube-server/2026.6/project-administration/adjusting-analysis/setting-analysis-scope/setting-initial-scope);detekt 的排除是掛在規則上的路徑樣式(https://detekt.dev/docs/introduction/configurations/);ESLint 用路徑樣式分組(https://eslint.org/docs/latest/use/configure/configuration-files)。採用:資料夾清單(SonarQube 的形狀)、宣告蓋過內建判斷。不採:路徑萬用字元(一個寫太寬的樣式會安靜吃掉整個專案;既有的略過資料夾設定也禁)、從建置檔的外掛代號自動認測試專用模組(宣告已涵蓋,而且建置檔是分支自己的內容)、既有的 `node_home.ignore`(它只讓檔免家,不影響出題與選擇點,而且讀的是被檢查那一版的設定)。宣告怎麼送到判斷函式:入口讀一次、當參數往下傳,不用行程層變數(設計審第一輪四席都打到行程層那一版;業界對全域可變狀態的共識是改成明寫的參數,因為會藏依賴、測試之間互相干擾:https://doc.nette.org/en/dependency-injection/global-state ;https://blog.ploeh.dk/2019/01/21/some-thoughts-on-anti-patterns/)。設定讀哪一版:沒有找到專講「測試判定設定」的文件,通用做法是從基底分支取設定(GitHub 的 CODEOWNERS 取基底分支那一版:https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners;`pull_request_target` 在預設分支的內容上跑:https://docs.github.com/en/actions/reference/events-that-trigger-workflows#pull_request_target),本工具已有同樣做法。

RETIRE-IF: 連續六個月沒有任何消費專案的設定檔出現 `source_sets`(看各消費專案主線的設定檔),而且前一半〈實務隱患〉列的三種誤認也沒有新實例,就把這個鍵與讀它的程式撤掉。

## 需求原話

- [Q1] 使用者 2026-12-11
  > 多模組這件事排進項目裡，大型專案應該都是多模組的架構
- [Q2] 使用者 2026-12-15
  > 無人值守，我授權你全權決定，直到這個議題搞定為止

這兩句只定了方向與授權。鍵名、欄位、讀哪一版、在哪幾道生效、哪些不做,都是 AI 照總路線第二批的後一半清單、前一半留下的回頭條件與上面查到的業界做法定的,沒有一項是使用者逐字說的,所以不寫〈出處舉證〉表。

## 現況

- 共用分類(`_srcset_hit`、`_srcset_kind`、`_srcset_sure_test`、`_srcset_is_test_code`)與 `_scan_test_path` 只吃一條路徑,只做字串運算。
- 每支檔有家與選擇點的測試判法(`_nodehome_is_test`、`_choice_is_test`)另外吃一份版面;版面是三格的 tuple,由 `_nodehome_layout` 算,只有 `_nodehome_in_stack_test_dir` 一處把它拆開、而且已經寫成能吃比較短的舊形狀。
- 既有三種「專案設定裡的宣告」(目標架構、角色鏡頭、選擇點的略過資料夾)都是同一個形狀:手上有專案根與範圍的入口用 `_diff_range_ends` 取範圍起點、`_trusted_decl_ref` 算可信版本、`_lumos_config_at_ref` 讀那一版的設定檔,讀到的宣告當參數往下傳;讀取函式回(宣告, 警告),警告由呼叫端印到標準錯誤或併進輸出。

## 範圍

1. 設定鍵與讀法:`.lumos/config.json` 頂層新增 `source_sets`;新增 `_srcset_decl_config`(驗形狀)、`_srcset_decl_from`(專案根加起點提交 → 宣告與警告)、`_srcset_decl_at`(專案根加範圍 → 同上)、`_srcset_declared`(路徑加宣告 → `main`、`test` 或 None);資料夾寫法的通用檢查從 `_choice_skip_dir_ok` 抽成 `_config_dir_segs`,兩邊共用。細節見〈設定鍵〉〈讀哪一版〉。[[Systems/gradle模組認法]]
2. 風險掃描的提問類讀宣告:`_scan_test_path` 加選填參數 `decl`;四個手上有專案根與範圍的入口讀宣告後傳進去(見〈逐個入口〉)。[[Systems/pitfalls-code-loop]]、[[Systems/棧別提問表態閘]]
3. 每支檔有家與選擇點讀宣告:版面加第四格放宣告,`_nodehome_is_test`、`_choice_is_test` 從版面讀;三個入口讀宣告後放進版面(見〈逐個入口〉)。[[Systems/每支檔有家]]、[[Systems/test-guard]]
4. 沒宣告時不變:沒有 `source_sets`、鍵寫壞、讀不到可信版本、或呼叫點沒接到宣告時,每支判斷的答案跟改之前相同。
5. 筆記、說明文件與程式註解同步:見〈同步清單〉。
6. 實跑:在多模組實驗專案的副本上寫宣告,新舊兩版各跑風險掃描與每支檔有家,結果寫成驗證紀錄。

## 做法

### 設定鍵(範圍 1)

```json
{"source_sets": [
  {"dir": "benchmark", "kind": "test", "why": "效能基準模組,套 com.android.test,整個模組都是測試"},
  {"dir": "app/src/abTest", "kind": "main", "why": "abTest 是產品風味,這裡是出貨的正式碼"}
]}
```

- 清單,最多 50 項;每項正好三個鍵。空清單、`null` 等同沒寫(不出聲)。
- `dir`:從專案根算起的資料夾,至少一段。通用檢查用 `_config_dir_segs`(從 `_choice_skip_dir_ok` 原封抽出、兩邊共用):先走 `_config_glob_error`,再擋控制與隱形字元(`_path_special_chars`)、萬用字元(`*`、`?`、`[`、`]`),結尾一個 `/` 先去掉,切段後不能有空段、`.`、`..`,每段轉成 NFC。這個鍵另外加兩條:任何一段的頭尾有空白算寫壞;轉成 NFC 之後同一個 `dir` 出現兩次算寫壞。
- 大小寫有別、不檢查資料夾存不存在:`App/src/x` 對不到 `app/src/x`(git 的路徑大小寫有別);指到不存在的資料夾只是永遠不命中。這兩種寫錯不會有訊息,寫在說明文件裡。
- `kind`:只收 `main`(正式碼)與 `test`(測試)兩個值。不分本機測試與裝置測試:前一半的三分法到現在沒有任何一道在用,用到時再加。
- `kind` 是 `main` 的項,`dir` 裡任何一個 `src` 段的下一段不能是 `test` 或 `androidTest` 開頭的名字(`_SRCSET_SURE_TEST_NAME_RE` 認的):建置外掛保證那不是正式碼,寫了就是寫錯。
- `why`:字串,至少 10 個實字(`_real_chars` 計數,標點、空白不算),跟略過資料夾設定同一個下限。
- 任何一項不合法 → 整個鍵這次不用,回一行警告;警告只寫第幾項與固定原因,不回填專案寫的值(回傳形狀同 `_choice_skip_dirs_config`)。
- 比對(`_srcset_declared`):檔案路徑轉 NFC 後,對每一項用既有的 `_glob_first_match` 比 `<dir>/**`(跟 `_choice_skip_hit` 同一種比法:`app/src/ab` 不吃 `app/src/abTest/…`,路徑剛好等於 `dir` 不算命中);多項命中時取段數最多的那一項。
  - 跟目標架構宣告的「第一條命中算數」不同,是刻意的:這個鍵常見的寫法是「整個模組是測試、其中一個資料夾是正式碼」,答案不該看兩項誰寫在前面。段數相同的兩項不可能同時命中同一條路徑(都是它的前綴、段數又相同,就是同一個 `dir`,已被重複檢查擋掉)。
  - **`main` 的宣告對有官方保證的測試原始碼集無效**:路徑的 `_srcset_sure_test` 為真時(`app/src/test/…`、`app/src/androidTestDemo/…`),命中的 `main` 項當作沒命中(往上找下一個段數較少的 `test` 項也不用找,直接回 None、照名字規則)。所以把 `app` 整個宣告成 `main` 不會把 `app/src/test` 變成正式碼。

### 讀哪一版(範圍 1)

- 跟略過資料夾設定同一套:`_srcset_decl_at(root, rng, deadline=None)` 用 `_diff_range_ends` 取範圍起點,交給 `_srcset_decl_from(root, base, deadline=None)`;後者呼叫 `_trusted_decl_ref(root, base, no_mainline_reads_base=False, why_text=_TRUSTED_REF_WHY_SRCSET, deadline=deadline)` 算可信版本,再用 `_lumos_config_at_ref`(嚴格模式)讀那一版的設定檔。兩支都回(宣告, 警告)。只有起點提交、沒有範圍的入口(提交前的每支檔有家,起點是目前提交)直接叫 `_srcset_decl_from`。
- **一律讀可信版本,不先看工作目錄那一份**(先看工作目錄的話,分支把宣告整段刪掉就等於撤掉主線的宣告;既有的 `_unseen_prep` 對略過資料夾就是先看工作目錄,這裡不照抄)。
- 各種讀不到怎麼辦(都回空的宣告、照名字規則走):
  - 起點是空的、全零或空樹(新分支首推)→ 不出聲。
  - 那一版沒有設定檔、或有設定檔但沒有這個鍵 → 不出聲。
  - 那一版的設定檔讀不懂 → 原文有 `source_sets` 這個字才回一行警告。
  - 找不到主線、沒有共同祖先、git 失敗或逾時 → 工作目錄那份設定檔的原文有 `source_sets` 才回一行警告(新增 `_srcset_decl_in_worktree`,同 `_choice_skip_dirs_in_worktree` 的寫法;沒用這個功能的專案一律不出聲)。說明文字用新增的常數 `_TRUSTED_REF_WHY_SRCSET`(三句,結尾都是「這次不讀 source_sets,照名字規則判」)。
- 警告由呼叫端印到標準錯誤,前綴「提醒:」(同 `_choice_changed` 的寫法);同一次執行裡同一句只印一次,用模組層的集合 `_SRCSET_DECL_WARNED` 記(同 `_MODULE_CMDS_WARNED` 的寫法)。標準輸出不動(有指令的標準輸出是給機器讀的 JSON)。
- 逾時:入口自己有時間上限的把它傳進來;沒有的不另設。
- 後果要講明:**分支上新寫、改寫或刪掉的宣告,在合進主線之前都不生效**;合進主線那一次推送的雲端檢查用的範圍起點是合併前的主線,所以那一次也還沒生效,下一批改動才生效。

### 宣告怎麼答(範圍 2、3)

| 判斷 | 宣告成 `test` | 宣告成 `main` |
|---|---|---|
| `_scan_test_path(rel, decl)` | 真(不限副檔名) | 假,連字面樣式命中也蓋掉 |
| `_nodehome_is_test(path, layout)`,版面第四格有宣告 | 真,不用旁證 | 假,排在測試地圖前面 |
| `_choice_is_test(rel, layout, extra)`,版面第四格有宣告 | 真 | 假,排在原本較寬的字尾字首比對與 `extra` 前面 |

- `_scan_test_path` 的 `decl` 預設空;空的時候走原本那一行。
- 版面:`_nodehome_layout(all_paths, decl=())` 回四格,第四格是宣告;`_nodehome_is_test` 與 `_choice_is_test` 用 `layout[3] if len(layout) > 3 else ()` 取(同第三格既有的取法),所以兩格、三格的舊版面照舊能用。
- 共用分類那四支(`_srcset_hit`、`_srcset_kind`、`_srcset_sure_test`、`_srcset_is_test_code`)不改、不讀宣告,照舊只做字串運算。
- 宣告成測試會放掉兩道會擋人的判定:每支檔有家不再要求那些檔有守檔筆記、選擇點不再挑它們的行。依據:宣告在主線上、有人寫了理由;風險型樣與風險分級不受影響(見〈不變的幾處〉)。

### 逐個入口(範圍 2、3)

讀宣告的入口都是「本身就有專案根與範圍(或起點提交)」的函式;每個入口讀一次(三次 git),不跨入口快取。

| 入口 | 起點 | 宣告送到哪 |
|---|---|---|
| `_pitfall_diff_collect(diff_range, repo_root)` | 範圍起點(在逐檔迴圈之前讀) | 三處 `_scan_test_path`;`_stack_platform_excluded` 加選填參數 `decl` 轉傳 |
| `_kt_situation_segments(repo_root, diff_range, at_sha)` | 範圍起點 | `_kt_sit_path_ok` 加選填參數 `decl` 轉傳給 `_scan_test_path` |
| `_review_role_changed_files(root, base, head)` | `base` | `_scan_test_path` |
| `_choice_changed(repo_root, rng, at_sha)` | 範圍起點 | 版面第四格(給 `_choice_is_test`);`_kt_sit_path_ok` 的 `decl` |
| `_unseen_prep(rr, rng)` | 範圍起點 | 版面第四格(`_unseen_files` 把沒被看的檔分成測試與正式碼) |
| `cmd_home_check`(推送前) | 算好的 `base`(空樹時不讀) | 放進既有的 `cfg` 字典的 `source_sets` 鍵;`_nodehome_required` 與 `_nodehome_route_tests` 建版面時從 `cfg` 取 |
| `cmd_home_check`(提交前) | 目前提交 | 同上;`_nodehome_staged_route_tests` 的兩份版面也帶 |

沒接到宣告、照舊走名字規則的呼叫點(刻意不接,或手上沒有範圍):

- `_lens_changed_lines`(派工鏡頭的外部碼表補選)、`cmd_impact` 與它用的 `_impact_decision_rows`、`_scan_diff_for_irreversible_hints`(健檢的不可逆提示):只影響提示,沒有範圍或只有單檔。
- `_choice_test_blobs`(算守的測試所在檔的雜湊):不接,所以宣告不會讓選擇點帳上的測試雜湊改變、不會因此重跑。
- `_note_reread_scan`(回頭重讀)、`_drift_probe_tree`(存量漂移)、`_nodehome_ledger`(健檢的舊帳):不接;宣告成測試的檔在這三處照舊當程式檔(多看,不少看)。
- `_is_code_file`(有沒有改到程式檔:風險分級、小改動閘擴散、推送前選測試子集):它沒傳版面,所以不受影響。
- `_so_scan_new`、`_choice_skip_dir_ok`:寫死空版面,不受影響(略過資料夾設定合不合法不會因宣告改變)。

### 不變的幾處(範圍 4)

- 風險型樣掃描與風險分級(`_stack_changed_ok`、`_is_code_file`、`_pitfall_tier`)、新增告警閘的送檢範圍、實機驗收(`_e2e_default_excluded`、`_e2e_scope_hit`、`_e2e_gate_modules`)、測試地圖(`_testmap_is_test`)、架構對齊與舊檔清單(`_arch_code_file`)、測試防竄改與 Room 守衛的寬判法、共用分類四支:都不讀宣告。
- 宣告是空的時候,範圍 2、3 的每支判斷都直接走原本的程式路徑。

### 效能

- 每個入口多三次 git(找主線、算分叉點、讀那一版的設定檔);2026-12-17 設計審正確性席實測一次讀取約 78 毫秒。一次推送前檢查會經過五到六個入口,合計不到半秒。
- 有宣告時每條路徑對清單逐項比一次樣式;2026-12-17 設計審邊界席實測 200 項對兩萬條路徑約 1.9 秒(每條約 95 微秒),所以上限定 50 項(同樣兩萬條約半秒)。每支檔有家對整棵樹的每支檔問一次,是最重的呼叫端。

### 同步清單(範圍 5)

- [[Systems/gradle模組認法]]:新增一節寫宣告的規則、讀哪一版、怎麼答、哪些入口接了;「會認錯清單」各項補上「可用宣告更正」或「宣告也蓋不到」;「刻意不問這支分類的」那一段不用改(那幾處照舊不問、也不讀宣告),但補一句宣告不影響它們。分類函式「只做字串運算、不讀檔、不看設定」那句照舊成立(宣告是參數傳進來的)。
- [[Systems/pitfalls-code-loop]]:提問類的說明補宣告;「規則包樣式…後一半改樣式時一起收」那句改成不收、指到這份〈不做〉。
- [[Systems/棧別提問表態閘]]:「測試檔含 Gradle 預設版面的測試原始碼集」那句補「與主線宣告成測試的資料夾」。
- [[Systems/每支檔有家]]:補宣告;`_is_code_file` 跟每支檔有家「同一套」那句補一個例外(宣告成測試的檔每支檔有家不要求有家,`_is_code_file` 照舊算程式檔)。[[Systems/規格閘]] 同一句同樣補。程式裡 `_is_code_file` 的說明文字同步。
- [[Systems/test-guard]]:補一行「宣告成測試的檔,測試防竄改照舊不當測試」。
- [[Projects/原始碼集分類統一判測試_計劃]]:〈實務隱患〉指到後一半的幾句(回頭條件、「這一半沒有讓專案宣告例外的地方」、「等後一半的專案宣告」、新增告警閘「後一半一起收」)改寫成現況;那條回頭條件要裁的「以 Test 結尾的規則要不要收成固定名單」在這裡裁:不收,留著(宣告能更正認錯的那幾種);撤除條件那一行補「名字規則保留,宣告只是蓋在上面」。
- [[Projects/Android多模組支援總路線_計劃]]:第二批後一半標完成,沒做的項目照這份〈不做〉逐項寫去向。
- 說明文件:lumos-project-notes 的 `commands/06-代碼審與推送.md` 加一列(跟略過資料夾、角色鏡頭、目標架構那三列放一起);`docs/指令參考.md` 的「專案開關」表加一列。兩處都寫明:合進主線後才生效、大小寫有別、指到不存在的資料夾不會有訊息、實機驗收不讀這個鍵(用它自己的 `exclude`)。
- 程式註解:`_scan_test_path` 與共用分類常數上方的準則段補上宣告。

## 不做

- 實機驗收不讀宣告:它的指紋照舊決定用被推送那一版的設定選檔(用主線版選檔的話,主線每合進一次宣告,開著的分支已驗過的紀錄就全部對不上;[[Projects/Android端到端驗收_計劃]] 的決定寫明不選「兩邊都用主線版」)。跨平台專案不想因為改測試重跑實機,用實機驗收自己的 `exclude` 設定。
- 風險型樣掃描與風險分級不讀宣告(往鬆往嚴都不讀):命中風險型樣是要不要過代碼審的依據,不讓設定檔改它。
- 「正式碼的套件資料夾剛好叫 `test`,被字面樣式整支當測試」這個更早就在的問題不在這份修:要動 `_stack_changed_ok` 與 `_is_code_file`,會改分級,另立 Issue。
- 回頭重讀、存量漂移、健檢舊帳、派工鏡頭的外部碼表、`lumos impact` 的單檔查詢、健檢的不可逆提示不接宣告(見〈逐個入口〉),後果都是多看或多提示。
- 不從建置檔的外掛代號自動認測試專用模組:宣告已涵蓋;建置檔是分支自己的內容。
- 不讓往嚴的宣告(`main`)在分支上即時生效:要多一條讀被推那一版的路徑,先看有沒有人需要。
- 測試地圖不改:它有自己的規格與「不動」的決定([[Issues/各棧測試資料夾被當成要家]]);後果是 `testmap affected` 少建議幾支測試,不擋人。
- 架構對齊與舊檔清單不跟:舊檔清單的條款明訂含 `androidTest`、`testFixtures` 的檔;代價是多問、不少查。
- 測試防竄改、Room 守衛、選擇點算覆蓋三支寬判法不併進共用分類,選擇點挑行、略過資料夾設定兩處並排的較寬比對也不收:拿掉任何一處都會讓原本認得的變不認得,沒有因此出過錯。宣告成測試的檔(例如測試專用模組的 `src/main`)測試防竄改照舊不當測試,所以保護不到它們。
- 規則包裡只看測試碼的規則的檔案樣式不改、新增告警閘照舊只把字面樣式當測試。
- 版面資訊統一成固定格數(前一半代碼審放行的那一條):這份再加一格、照舊用長度相容,不統一。
- 版型語料留給第二批裁的「測試輔助模組、建置邏輯」兩類:測試輔助模組(`testing`、`test-utils` 這類放共用假物件的模組)可以用宣告寫成 `test`;建置邏輯(`buildSrc`、`build-logic`)不是測試也不出貨,這個鍵沒有對應的種類,照舊當正式碼(要求有守檔筆記、會出題),不處理。
- 不分本機測試與裝置測試;舊跨平台版面的 `androidTest` 指本機測試這件事,在只分「測試、正式碼」時沒有差別。
- 不提供指令幫忙產生宣告;手寫設定檔。

## 驗收條款

- [S1] 當一份設定內容交給 `_srcset_decl_config` 時,合法的 應 回每項的資料夾段與種類;任何一項不合法(預期值表 S1 各列)應 回空的宣告與一行警告,警告 不應 含專案寫的值;`_choice_skip_dir_ok` 對預期值表 S1 最後一列的輸入 應 跟抽出共用檢查之前答案相同 [test:t_srcset_decl_config] [scope:1]
- [S2] 當可信版本的設定檔有宣告、而分支自己那一版改了或刪了宣告(或整個設定檔)時,`_srcset_decl_at` 應 回可信版本那一份;起點是空的、全零、空樹,或那一版沒有設定檔、沒有這個鍵時 應 回空的宣告、沒有警告;那一版讀不懂而原文有這個鍵、或讀不到可信版本而工作目錄的設定原文有這個鍵時 應 回空的宣告與一行警告,工作目錄原文沒有這個鍵時 不應 有警告 [test:t_srcset_decl_trusted] [scope:1]
- [S3] 當宣告交給 `_srcset_declared`、`_scan_test_path`,或放進版面交給 `_nodehome_is_test`、`_choice_is_test` 時,答案 應 跟預期值表 S3 逐列相同(含多項命中取段數最多的、資料夾名只是前綴相同的不算、`main` 的宣告對有官方保證的測試原始碼集無效) [test:t_srcset_decl_apply] [scope:2,3]
- [S4] 當宣告是空的、或呼叫點沒接到宣告時,版型語料二十八條路徑交給七支判斷的答案與已知答錯清單 應 跟前一半驗收時相同(`t_android_layout_corpus` 現有的清單逐格比);兩格、三格的舊版面交給 `_nodehome_is_test` 與 `_choice_is_test` 應 跟改之前答案相同;〈不變的幾處〉列的判斷(`_stack_changed_ok`、`_is_code_file`、`_e2e_default_excluded`、`_testmap_is_test`、`_arch_code_file`、共用分類四支、`_choice_skip_dir_ok`)對預期值表 S3 的每條路徑 應 沒有辦法收到宣告(簽名裡沒有宣告參數,而且寫死空版面的呼叫點照舊) [test:t_srcset_decl_none_same] [keeps] [scope:4]
- [S5] 當指令帶著宣告實際跑時(臨時 git 專案,步驟照預期值表 S5),`pitfalls --diff` 與 `home check --diff` 應 照可信版本的宣告回答,分支自己加的宣告 不應 生效 [test:t_srcset_decl_cli] [scope:1,2,3]
- [S6] 當實作完成時,〈同步清單〉列的每一處 應 都改到 [manual:實作後逐處打開核對,結果記進本計劃實作紀錄] [scope:5]
- [S7] 當實驗專案的副本在主線寫了宣告(把一個模組宣告成測試、把一個以 Test 結尾的風味資料夾宣告成正式碼)、再從主線開分支各改一支檔時,新版工具 應 照宣告回答;同一個提交用改之前的工具跑,答案 應 相反 [manual:照預期值表 S7 的步驟在實驗專案副本實跑新舊兩版,輸出重點寫成驗證紀錄並用 plan_refs 連回本計劃] [scope:6]

## 預期值表

這張表每改一次都要重新簽核(`lumos signoff <計劃> --expected`)。

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | `{"source_sets":[{"dir":"benchmark","kind":"test","why":"效能基準模組整個都是測試碼"},{"dir":"app/src/abTest/","kind":"main","why":"這是產品風味出貨的正式碼"}]}` | 兩項:(`benchmark`,test)、(`app/src/abTest`,main);沒有警告 | 〈設定鍵〉:結尾一個斜線先去掉 |
| S1 | 沒有 `source_sets` 鍵;設定內容是 None;`source_sets` 是 `[]`;`source_sets` 是 `null` | 空的宣告、沒有警告 | 〈設定鍵〉:空清單、null 等同沒寫 |
| S1 | `source_sets` 是字串或物件;某項不是物件;某項多一個鍵或少一個鍵 | 空的宣告、一行警告 | 〈設定鍵〉:每項正好三個鍵;任一項壞整個鍵不用 |
| S1 | `dir` 是空字串、`.`、`a/../b`、`/a`、`./a`、`a//b`、`a\\b`、`app/src/*`、`a/b?`、含換行、不是字串 | 各自都是空的宣告、一行警告 | 〈設定鍵〉`dir` 的通用檢查 |
| S1 | `dir` 是 ` app/src/x`(開頭空白)、`benchmark `(結尾空白)、`a/ b` | 各自都是空的宣告、一行警告 | 〈設定鍵〉:任何一段的頭尾有空白算寫壞 |
| S1 | `kind` 是 `device-test`、`Test`、空字串、數字 | 空的宣告、一行警告 | 〈設定鍵〉:只收 `main` 與 `test` |
| S1 | `why` 只有 9 個實字;`why` 全是標點;`why` 不是字串 | 空的宣告、一行警告 | 〈設定鍵〉:至少 10 個實字 |
| S1 | `why` 剛好 10 個實字 | 合法 | 〈設定鍵〉下限 |
| S1 | 兩項的 `dir` 相同(其中一項結尾多一個斜線);兩項的 `dir` 一個是 NFC、一個是 NFD 寫法的同一個名字 | 空的宣告、一行警告 | 〈設定鍵〉:轉成 NFC 之後同一個資料夾出現兩次算寫壞 |
| S1 | `kind` 是 `main` 而 `dir` 是 `app/src/test`、`app/src/androidTestDemo`、`app/src/test/java/com/x`、`app/src/testFixtures` | 各自都是空的宣告、一行警告 | 〈設定鍵〉:`dir` 裡任何一個 `src` 段的下一段是有保證的前綴 |
| S1 | `{"dir":"shared/src/androidTest","kind":"test",…}`;`{"dir":"app/src/commonTest","kind":"main",…}`;`{"dir":"app","kind":"main",…}` | 合法 | 〈設定鍵〉:限制只針對 `main` 配有保證的前綴;上層資料夾可以宣告 |
| S1 | 50 項合法的宣告;51 項合法的宣告 | 前者合法;後者空的宣告、一行警告 | 〈設定鍵〉:最多 50 項 |
| S1 | 警告文字(上面各列) | 不含該項的 `dir`、`why` 原文 | 〈設定鍵〉:不回填專案寫的值 |
| S1 | `_choice_skip_dir_ok` 收 `app/src/debug`、`app/src/debug/`、`app/src/main`、`app/src/commonMain`、`app/src/test`、`app/src/abTest`、`app/src`、`app`、`app//src/debug`、`app/src/*`、`./app/src/debug`、NFD 寫法的 `é/src/debug` | 依序:(`app`,`src`,`debug`)、同前、None、None、None、None、None、None、None、None、None、NFC 的三段 | 範圍 1:通用檢查抽出後行為不變;2026-12-17 對現有程式實測這十二個輸入的答案 |
| S2 | 主線提交的設定有一項宣告;分支提交把整個 `source_sets` 鍵刪掉(另一例:把整個設定檔刪掉);範圍是主線頂端到分支頂端 | 回主線那一項 | 〈讀哪一版〉:一律讀可信版本,不先看工作目錄 |
| S2 | 主線沒有宣告;分支提交新增一項;範圍同上 | 空的宣告、沒有警告 | 〈讀哪一版〉:分支上新寫的宣告合進主線前不生效 |
| S2 | 主線依序有甲(沒有宣告)、乙(加了宣告)兩個提交;範圍是甲到乙 | 空的宣告 | 〈讀哪一版〉:合進主線那一次推送用合併前的主線 |
| S2 | 範圍起點是空樹;是四十個零;範圍字串解不出起點 | 空的宣告、沒有警告 | 〈讀哪一版〉各種讀不到第一條 |
| S2 | 可信版本沒有設定檔;可信版本有設定檔但沒有這個鍵 | 空的宣告、沒有警告 | 〈讀哪一版〉各種讀不到第二條 |
| S2 | 可信版本的設定檔是壞的 JSON,原文有 `source_sets`;同樣壞但原文沒有 | 前者空的宣告、一行警告;後者沒有警告 | 〈讀哪一版〉各種讀不到第三條 |
| S2 | 專案沒有叫 main 或 master 的分支;起點與主線沒有共同祖先。各分成工作目錄的設定原文有、沒有 `source_sets` 兩種 | 有的:空的宣告、一行警告,警告結尾是「這次不讀 source_sets,照名字規則判」;沒有的:沒有警告 | 〈讀哪一版〉各種讀不到第四條;`_TRUSTED_REF_WHY_SRCSET` |
| S2 | `_srcset_decl_from` 收專案根與分支頂端的提交(主線有宣告、分支沒改) | 回主線那一項 | 〈讀哪一版〉:只有起點提交的入口 |
| S3 | 宣告 `benchmark`=test。`_srcset_declared` 收 `benchmark/src/main/kotlin/a/B.kt`、`benchmark/src/main/AndroidManifest.xml`、`benchmarks/src/main/kotlin/a/B.kt`、`app/benchmark/X.kt`、`benchmark` | 依序:test、test、None、None、None | 〈設定鍵〉比對:從專案根算起、名字只是前綴相同不算、路徑剛好等於 `dir` 不算 |
| S3 | 同上宣告。路徑 `benchmark/src/main/kotlin/a/B.kt` | `_scan_test_path` 帶宣告:真;`_nodehome_is_test` 帶四格版面(前三格空):真;`_choice_is_test` 帶同一份版面:真 | 〈宣告怎麼答〉表 `test` 欄;沒宣告時三格都是假 |
| S3 | 宣告 `app/src/abTest`=main。路徑 `app/src/abTest/kotlin/a/F.kt` | `_scan_test_path` 帶宣告:假;`_nodehome_is_test`(版面前三格含同模組 `commonMain` 的 `.kt`,第四格是宣告):假;`_choice_is_test` 帶同一份版面:假 | 表 `main` 欄;沒宣告時三格都是真 |
| S3 | 宣告 `app/src/main/java/com/x/test`=main。路徑 `app/src/main/java/com/x/test/Foo.kt` | `_scan_test_path` 帶宣告:假;`_nodehome_is_test` 帶宣告:假 | 表:`main` 蓋掉字面樣式、排在測試地圖前面;沒宣告時兩格都是真 |
| S3 | 宣告 `shared`=test 與 `shared/src/commonMain`=main(兩種先後順序各一次)。路徑 `shared/src/commonMain/kotlin/a/C.kt`、`shared/src/commonTest/kotlin/a/T.kt` | 前者 main、後者 test;兩種順序答案相同 | 〈設定鍵〉:多項命中取段數最多的,不看順序 |
| S3 | 宣告 `app`=main。路徑 `app/src/test/kotlin/a/T.kt`、`app/src/androidTestDemo/kotlin/a/T.kt`、`app/src/commonTest/kotlin/a/T.kt`、`app/src/main/kotlin/a/M.kt` | `_srcset_declared` 依序:None、None、main、main | 〈設定鍵〉:`main` 的宣告對有官方保證的測試原始碼集無效;以 Test 結尾的沒有保證,照宣告 |
| S3 | 宣告 `app`=main 與 `app/src`=test。路徑 `app/src/test/kotlin/a/T.kt` | `_srcset_declared` 回 test | 〈設定鍵〉:最具體的一項是 `test`,直接用 |
| S3 | 宣告 `App/src/x`=test。路徑 `app/src/x/A.kt` | `_srcset_declared` 回 None | 〈設定鍵〉:大小寫有別 |
| S5 | 臨時 git 專案:主線設定宣告 `bench`=test;從主線開分支,新增 `bench/src/main/kotlin/a/B.kt`(內容含會觸發 Kotlin 棧別題的寫法);跑 `pitfalls --diff <主線>..<分支>` 與 `home check --diff <主線>..<分支>` | 沒有棧別題;每支檔有家不點名那支檔 | 範圍 1、2、3 |
| S5 | 另一個臨時專案:主線沒有宣告;分支同一個提交加宣告又新增那支檔;跑同樣兩道 | 有棧別題;每支檔有家點名那支檔 | 〈讀哪一版〉:分支自己加的宣告不生效 |
| S6 | 〈同步清單〉各處逐處打開 | 每一處都有對應的改動 | 本計劃〈同步清單〉與範圍第 5 項 |
| S7 | 實驗專案副本:主線設定宣告一個模組=test、一個以 Test 結尾的風味資料夾=main;從主線開分支各改一支檔 | 新版:前者不出題、不要求有家,後者出題;舊版相反 | 本計劃範圍第 6 項:實驗專案實跑 |

S4 是維持既有行為的條款,不列進上表;它的測試比這三件事:
- 宣告是空的;版型語料二十八條路徑 × 七支判斷 → 跟 `t_android_layout_corpus` 現有的已知答錯清單逐格相同(依據:範圍 4)
- 兩格版面 `({}, {})`、三格版面(第三格有跨平台副檔名);路徑取前一半 `t_srcset_callers` 每支檔有家那一組的輸入 → `_nodehome_is_test`、`_choice_is_test` 的答案跟那一組現有的斷言相同(依據:〈宣告怎麼答〉:舊版面照舊能用)
- `_stack_changed_ok`、`_is_code_file`、`_e2e_default_excluded`、`_testmap_is_test`、`_arch_code_file`、`_srcset_hit`、`_srcset_kind`、`_srcset_sure_test`、`_srcset_is_test_code`、`_choice_skip_dir_ok` 的簽名 → 都沒有名叫 `decl` 或 `layout` 的參數(`_is_code_file` 呼叫 `_nodehome_is_test` 時只傳路徑;`_choice_skip_dir_ok` 傳的是寫死的空版面)(依據:〈不變的幾處〉)

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 用資料夾清單宣告、宣告蓋過內建判斷 | SonarQube 的 `sonar.sources`、`sonar.tests` 是資料夾清單,明寫的蓋過自動推導;Kover 用原始碼集名宣告排除 | https://docs.sonarsource.com/sonarqube-server/2026.6/project-administration/adjusting-analysis/setting-analysis-scope/setting-initial-scope ;https://kotlin.github.io/kotlinx-kover/gradle-plugin/ |
| 不收萬用字元、每項要理由、任一項壞整個鍵不用、警告不回填值;資料夾寫法的通用檢查兩邊共用 | 本工具既有的略過資料夾設定(代碼審後定的形狀);設計審第一輪架構對齊席:照抄一份會各自漂 | [[Projects/選擇點存活處置提速_計劃]];`scripts/lumos` 的 `_choice_skip_dir_ok`、`_choice_skip_dirs_config` |
| 讀範圍起點與主線的分叉點那一版、不讀分支自己那一版;一律讀、不先看工作目錄 | 舊否決:設定要讀主線那一版分支才不能排除自己;既有三種宣告都用範圍起點(設計審第一輪正確性席:用目前提交的話,合進主線那一次的雲端檢查會讀到剛合進來的宣告);業界通用做法是設定取基底分支 | [[Projects/選擇點存活處置提速_計劃]];`scripts/lumos` 的 `_choice_skip_dirs_at`、`_lens_trusted_ref`;https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners |
| 入口讀一次、當參數往下傳;每支檔有家與選擇點借版面當載體 | 既有三種宣告都是入口讀、參數傳;版面已經是這兩支判斷共用的參數、只有一處拆開;全域可變狀態會藏依賴、讓測試互相干擾(設計審第一輪四席都打到行程層那一版) | `scripts/lumos` 的 `_choice_changed`、`_nodehome_in_stack_test_dir`;https://doc.nette.org/en/dependency-injection/global-state ;https://blog.ploeh.dk/2019/01/21/some-thoughts-on-anti-patterns/ |
| 讀不到可信版本時的說明另立一份常數;警告由呼叫端印、同一句只印一次 | 目標架構、角色鏡頭、略過資料夾各有自己的一份;既有「講過一次」的集合寫法 | `scripts/lumos` 的 `_TRUSTED_REF_WHY_SKIP`、`_MODULE_CMDS_WARNED` |
| 多項命中取段數最多的 | 常見寫法是「整個模組是測試、其中一個資料夾是正式碼」;ESLint 的設定也是越具體(後面)的蓋過前面的,這裡改用段數免得看順序 | https://eslint.org/docs/latest/use/configure/configuration-files ;本計劃〈設定鍵〉 |
| 測試專用模組要宣告、不自動認 | 官方:效能基準與基準設定檔模組是套 `com.android.test` 的獨立模組;測試碼放在哪個資料夾官方沒有明文(調研代理沒找到),實務上在 `src/main` | https://developer.android.com/macrobenchmark ;https://developer.android.com/topic/performance/baselineprofiles/create-baselineprofile |
| `main` 的宣告碰不到 `test`、`androidTest` 開頭的原始碼集 | 建置外掛禁止建置類型與產品風味用這兩個前綴(前一半〈依據來源〉第二列) | [[Projects/原始碼集分類統一判測試_計劃]] |
| 風險型樣與分級不讀宣告 | 前一半定的準則:會改分級的只用字面樣式;安全掃描工具預設只跳過固定幾個資料夾名(Semgrep) | [[Projects/原始碼集分類統一判測試_計劃]]〈依據來源〉 |
| 實機驗收不讀宣告 | 舊決定:指紋用被推送提交自己的設定選檔,不選「兩邊都用主線版」 | [[Projects/Android端到端驗收_計劃]];[[Systems/android-e2e-acceptance]] |
| 上限 50 項 | 每條路徑要對清單逐項比樣式,項數直接乘進每支檔有家掃整棵樹的時間 | 實測 2026-12-17:設計審邊界席用現有的 `_glob_first_match` 量 200 項對兩萬條路徑約 1.9 秒(席報告在本計劃的審查卷證資料夾) |

## 回退

- 怎麼退:整個提交 revert。這份不改任何帳的格式;退版後設定檔裡的 `source_sets` 會被忽略(設定檔頂層的未知鍵本來就不報錯)。
- 升版與退版的副作用:寫了宣告的專案,宣告成測試的檔在退版後又會被要求有守檔筆記、被選擇點挑行;沒有要救的資料。新舊版工具混用時(團隊裡有人還沒升級),同一份宣告在兩台機器答案不同,以推送前檢查與雲端檢查用的那一版為準。
- 什麼時候退:出現「可信版本沒有宣告、卻有檔被當成宣告過」的實例,或沒寫宣告的專案有任何一道的答案變了。

## 實務隱患

- 宣告寫得太寬會安靜少查:把 `app` 整個宣告成測試,提問類、每支檔有家、選擇點對整個模組都不查。擋的只有三道:要寫理由、要先合進主線(所以過得了代碼審才生效)、風險型樣與分級不受影響。
  REVISIT:2027-03-31 看各消費專案主線的 `source_sets`:有沒有 `kind` 是 `test` 而且底下有出貨程式的項;有就把宣告成測試的 `dir` 限成至少兩段或要求底下沒有套 application 外掛的建置檔
- 分支上改宣告不即時生效,作者會以為寫了沒用。這份不加提醒,只在說明文件與守檔筆記寫明「合進主線後才生效」。
- 寫錯大小寫、指到不存在的資料夾,宣告安靜不命中。只在說明文件寫明;要加檢查得讀檔案樹,先不做。
- 可信版本靠「主線」:本機 main 設了上游時用上游那一版;沒設上游的本機 main 會讀到自己,這時直接在 main 上提交的宣告等於即時生效。回頭重讀那一道為了同一個顧慮不收本機主線([[Systems/test-guard]] 記的決定);這份沿用既有三種宣告共用的 `_mainline_ref`、不另做一套,代價是沒設上游又直接在 main 上工作的專案少了「先合進主線」那一道。
- 各道檢查對同一支檔的答案會不一致:宣告成測試的檔,每支檔有家與選擇點當它是測試,回頭重讀、存量漂移、風險分級、測試防竄改、實機驗收照舊當它是程式檔。方向都是多看;寫在守檔筆記。
- 同一句警告只印一次用的是模組層的集合:同一個行程裡跑很多案例的測試總檔,後面的案例可能因為前面印過而不印。守警告的測試要自己先清掉那個集合。
- 資料狀態五問:新舊互讀——舊版工具忽略這個鍵,新版讀不到鍵照舊;寫一半——只讀不寫;衍生資料——選擇點帳上的測試雜湊不受影響(算它的那一支不接宣告),實機驗收指紋不受影響(不讀宣告);時間——宣告跟著範圍起點那一版走,同一個範圍重跑答案相同;不可逆——無。
- 併發:只讀 git 與設定檔,沒有共用的寫入。效能:見〈效能〉。資源:不開長駐程序、不留暫存檔。
- 已排除:金流:這份只改靜態判斷讀的設定,不碰付款與金額。
- 已排除:對外送出:不寄信、不呼叫外部服務,只讀本機的 git 與設定檔。
- 已排除:不可逆:只讀不寫,不刪資料、不改帳的格式。

## 審計修正紀錄

r1(2026-12-17,四席):34 條/blocking 12/換形狀:宣告改成入口讀、參數傳,起點改用範圍起點;實機驗收與風險分級不讀宣告。
席報告與收貨紀錄在 `governance/review-reports/原始碼集專案宣告/`(`r1-intake.md` 有逐條處置與先查世界)。

- 不加「行程層記專案根、第一次用才讀」這個機制的最小解為什麼夠:既有三種宣告的入口都已經有專案根與範圍,照同樣寫法讀、傳參數就到得了三道主要檢查;到不了的呼叫點只影響提示,照舊走名字規則。
- 新增的機制只有:設定鍵、三支讀取函式與一支比對函式、版面第四格、兩個選填參數(`_scan_test_path`、`_kt_sit_path_ok`、`_stack_platform_excluded` 的 `decl`)、一份說明常數、一個「講過一次」的集合。抽出共用的 `_config_dir_segs` 是把既有檢查搬家,不是新機制。

## 實作紀錄

(實作後填)
