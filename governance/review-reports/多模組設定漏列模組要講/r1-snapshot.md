---
type: project
status: doing
created: 2026-12-14
updated: 2026-12-14
tags:
  - type/project
  - status/doing
  - scope/guards-gates
lands_in:
  - Systems/android-e2e-acceptance
  - Systems/pitfalls-lint-adapter
related:
  - "[[Issues/多模組專案設定只列一個模組時別的模組安靜漏掉]]"
  - "[[Issues/多模組專案只能設一條測試指令]]"
  - "[[Projects/Android端到端驗收_計劃]]"
  - "[[Projects/新增告警閘_計劃]]"
  - "[[Projects/Android流程與搶票功能_調研]]"
---
# 多模組設定漏列模組要講_計劃

白話:Android 專案拆成多個模組(各自有建置檔的資料夾)時,工具有兩份「要看哪些資料夾」的設定常常只寫 app。這次改到別的模組,實機驗收那道判「不用驗」、規則檢查那道判「乾淨」,都不講有模組沒被看。這份計劃讓兩道在「這次改到的檔落在設定沒涵蓋的模組」時明講是哪幾個模組:實機驗收擋下,規則檢查改判「有東西沒檢查」。

## 名詞

- **模組**:專案根底下、自己有 Gradle 建置檔(`build.gradle.kts` 或 `build.gradle`)的資料夾。一支檔的模組 = 從它所在資料夾往上找,最近一層有建置檔的資料夾;一路找到專案根都沒有(或只有專案根有)就不屬於任何模組。
- **實機驗收那道**:推送前判這次改動要不要有通過的實機驗收紀錄(`_e2e_gate_body`)。它靠 `.lumos/macrobench.json` 的 `e2e.app_dirs`(App 程式在哪些資料夾)算內容指紋,指紋跟分岔點一樣就判不用驗。
- **規則檢查那道**:推送前的新增告警閘(`_lint_new_verdict`)。宣告的檢查命令帶檔案清單佔位(`{LINT_FILES}` 或 `{LINT_FILES_CSV}`)才會被它執行;沒帶的整條不跑,記進「只報不擋」(`report_only`)。
- **被推送提交、分岔點、e2e 段**:被推送提交是這次推送的頭提交;分岔點是它跟主線的共同祖先(`_e2e_gate_mainline` 算出);e2e 段是 `.lumos/macrobench.json` 裡的 `e2e` 物件。
- **指紋範圍、`exclude`**:算內容指紋時看的檔 = `app_dirs` 底下的檔扣掉 `e2e.exclude`(選填的子路徑清單;沒寫時扣每個模組的 `src/test/`、`src/androidTest/`),加上驗收素材(flow、基準圖、門檻檔)。判定結果 `not-required` 是不要求驗收紀錄,`blocked` 是擋下。
- **工作樹模式**:`lumos lint-new --worktree`(回合結束時查還沒提交的改動,走 `_lint_new_wt_verdict`);另一條是推送前帶提交範圍的那條路。兩條都經 `_lint_new_run_cmds` 與 `_lint_new_classify`。
- **整專案任務**:命令字面沒有任何資料夾、由建置工具自己決定掃哪裡的寫法(例:`./gradlew detekt`)。預期值表裡的 `{LINT_SARIF_OUT}` 是既有的報告輸出檔佔位,跟檔案清單佔位無關。
- **寫死路徑的命令**:沒帶佔位、命令字面寫了要掃的資料夾(例:`detekt --input app/src/main/java`)。

## 問題與最小解

- 2026-12-11 三模組實驗專案實跑([[Issues/多模組專案設定只列一個模組時別的模組安靜漏掉]]):`app_dirs` 只列 app 時,只改金額模組的分支被判不用驗;detekt 命令寫死 app 的原始碼目錄時,別模組的壞寫法 0 條、結論乾淨。
- 規則檢查那道其實有印一句「N 條命令沒有檔案清單佔位、只報不擋」,但沒講哪些模組因此沒掃、結論照樣是乾淨;Issue 寫「也沒講有東西沒掃」不精確,這次一併更正。
- [[Projects/Android端到端驗收_計劃]]〈實務隱患〉已承認「`app_dirs` 漏列其他模組,改了不會要求重驗」,當時的補償是範本腳本開跑前讀 settings 檔印提醒。那個提醒只在真的跑驗收腳本時印、不擋,而且只認帶冒號開頭的模組名。
- 最小解的位置:兩道閘各自在判定當下看「這次改到的檔」屬於哪個模組,只對改到的模組講話。不做「列出專案所有模組逐一比設定」:沒改到的模組(效能測試模組、建置邏輯)每次都吵,會被當雜訊。
- 模組怎麼認:不解析 settings 檔。settings 檔的寫法太多(不帶冒號、跨多行、另外指定資料夾、用迴圈產生),讀錯一種就漏一個模組;而每個模組都有自己的建置檔,從檔案位置往上找最近的建置檔不必懂任何一種寫法。工具已有同一套認法(`_gradle_module_candidate`,目前在檔案系統上找、只用來寫錯誤提示),這次把「往上找最近建置檔」抽成吃「有建置檔的資料夾集合」的純函式,檔案系統與提交樹兩種來源共用;[[Issues/多模組專案只能設一條測試指令]] 之後也用它。

PRIOR-ART:Bazel 的套件歸屬就是「往上找最近一層有 BUILD 檔的資料夾」(https://bazel.build/concepts/build-ref#packages),不靠任何清單;Gradle 官方文件說模組路徑預設把冒號換成斜線對到資料夾、但可在 settings 檔用 `project(":a").projectDir = file("…")` 另外指定(https://docs.gradle.org/current/userguide/multi_project_builds.html 、https://docs.gradle.org/8.2/userguide/fine_tuning_project_layout.html),所以靜態讀 include 清單推資料夾會漏掉另外指定的;Dropbox 的 AffectedModuleDetector 把改到的檔對到模組再決定跑哪些任務(https://github.com/dropbox/AffectedModuleDetector/),它是 Gradle 外掛、拿得到 Gradle 算好的模組資料夾,本工具在推送前不跑 Gradle(慢),所以採 Bazel 式的就地認法。借用:`_gradle_module_candidate` 的認法、`_e2e_scope_hit` 的範圍判斷、`_e2e_default_excluded` 的單元測試目錄排除、新增告警閘既有的「沒檢查到」狀態(`not-checked`)。

RETIRE-IF:實機驗收那一半——連續 12 週治理帳裡這個擋下原因零觸發,而且消費專案都已把模組列齊時可以拿掉;或擋下之後被 `LUMOS_SKIP_ANDROID_E2E=1` 略過的次數多過照訊息補設定的次數(誤擋多過真擋)時改回提醒。規則檢查那一半——消費專案的宣告都改成檔案清單佔位、`report_only` 連續 12 週是空的時可以拿掉。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 從檔案位置往上找最近的建置檔認模組 | Bazel 套件歸屬同一種認法;工具既有 `_gradle_module_candidate` 同一種認法 | https://bazel.build/concepts/build-ref#packages ;`scripts/lumos`(`_gradle_module_candidate`) |
| 不解析 settings 檔的 include | Gradle 允許另外指定模組資料夾、模組名可不帶冒號,靜態讀清單推資料夾會錯 | https://docs.gradle.org/8.2/userguide/fine_tuning_project_layout.html |
| 實機驗收:改到沒涵蓋的模組就擋 | 2026-12-11 實測只列 app 時別模組的分支判不用驗;使用者 2026-12-14 裁「擋,逃生門是明寫這個模組不進 App」 | [[Issues/多模組專案設定只列一個模組時別的模組安靜漏掉]];使用者 2026-12-14:「好」(回覆「兩件都照建議嗎」,建議一是擋、逃生門是設定明寫不進 App) |
| `non_app_dirs` 不算進「驗收設定改了要重驗」 | 把模組寫進這個鍵不會讓任何原本要驗的檔變成不用驗(它本來就不在 `app_dirs`);從 `app_dirs` 搬過來時 `app_dirs` 自己變了,照舊要重驗 | [[Systems/android-e2e-acceptance]] 與 `scripts/lumos`(`_e2e_gate_fps` 的說明「只改設定也要驗」):那條規則防的是拿掉 flow、關掉記憶體這類縮小驗收的改動 |
| 規則檢查:寫死路徑的命令漏掉改到的模組時判沒檢查到 | 2026-12-11 實測寫死 app 目錄時別模組 0 條、改佔位後多抓 3 條;使用者 2026-12-14 裁「結論改成有東西沒檢查並點名模組」 | [[Issues/多模組專案設定只列一個模組時別的模組安靜漏掉]];使用者 2026-12-14:「好」(回覆「兩件都照建議嗎」,建議二是結論改成有東西沒檢查並點名模組) |
| 只在命令字面點得出至少一個模組資料夾時才判 | 整專案任務(例:`./gradlew detekt`)字面沒有資料夾,工具看不出它掃哪裡;[[Projects/新增告警閘_計劃]] S1 定了沒佔位的命令只降級那一條、不拖累整道閘,不能把所有沒佔位的命令一律改判 | [[Projects/新增告警閘_計劃]] S1 |

## 範圍

1. 共用認法:一支純函式,給「有建置檔的資料夾集合」與一支檔的相對路徑,回它的模組資料夾(沒有回 None);另一支從提交樹列出有建置檔的資料夾。`_gradle_module_candidate` 改成呼叫同一支純函式。
2. 實機驗收設定多一個選填鍵 `e2e.non_app_dirs`(字串清單):明寫「這些資料夾不進 App,改了不用驗」。格式檢查同 `app_dirs` 的路徑規則;跟 `app_dirs` 互相包住或相同就報錯。
3. 實機驗收那道:被推送提交有 `e2e` 段時,算指紋之前先看這次改到的檔(分岔點到被推送提交),有檔落在「沒被 `app_dirs` 也沒被 `non_app_dirs` 包住的模組」就擋,訊息點名模組資料夾與兩種補法。每個模組的單元測試目錄(`src/test/`、`src/androidTest/`)照既有預設不算。
4. `non_app_dirs` 不算進驗收設定的比對:只加這個鍵不觸發「設定改了要整套重驗」;按功能跑寫紀錄前「工作目錄的 e2e 段跟 HEAD 一不一樣」那個比對改走同一支 `_e2e_canon`。
5. 規則檢查那道(推送前與工作樹模式兩條路):沒帶佔位的命令,字面點得出至少一個模組資料夾、而這次它該看的檔有落在它沒點到的模組時,整道結論改成「沒檢查到」(`not-checked`),原因點名模組,推送前摘要也印出模組;其餘情況照舊。
6. 範本腳本拿掉自己讀 settings 檔印提醒的那一段(`gradle_modules`、開跑前檢查裡用它的三行,以及只給那三行用的 `apps` 那一行):推送前那道已經會擋,而且只點名改到的模組。
7. 筆記同步:Issue 更正「也沒講」那句並寫現在怎麼擋;[[Projects/Android端到端驗收_計劃]]〈實務隱患〉那條補指向;兩篇 Systems 各加一條 WHY。

## 做法

### 共用認法(範圍 1)

- `_gradle_module_of(build_dirs, rel)`:`rel` 是相對專案根、用斜線的路徑;從 `rel` 的上一層開始逐層往上,第一個在 `build_dirs` 裡的資料夾就是模組,回它的相對路徑;走到專案根(空字串)為止、不含專案根,沒有回 None。
- `_gradle_build_dirs_at(root, rev, deadline)`:一次 `git ls-tree -r --name-only -z <rev>` 列出整棵樹,留檔名是 `build.gradle.kts` 或 `build.gradle` 的,回它們所在資料夾的集合(不含專案根);git 失敗或逾時回 None。
- `_gradle_module_candidate(proot, src_abs)` 的行為不變(回 `:a:b` 或 None、有一層名字不合就不給),內部改成:沿用它現在的檔案系統查法收集「往上各層有沒有建置檔」,歸屬判斷走 `_gradle_module_of`。它的既有測試不動。
- 巢狀模組(模組裡還有模組)取最近的那一層。`buildSrc/` 與用 includeBuild 拉進來的建置邏輯資料夾也有建置檔,一樣算模組(改到它們會影響 App 怎麼建,要嘛列進 `app_dirs`、要嘛明寫不進 App)。

### 實機驗收(範圍 2、3、4)

- `_e2e_paths_err` 的路徑清單迴圈加 `non_app_dirs`(選填,規則同 `exclude`);另外查:`non_app_dirs` 的任一項跟 `app_dirs` 的任一項相同、或一個包住另一個,回錯誤「non_app_dirs 的 X 跟 app_dirs 的 Y 重疊(同一個資料夾不能又進 App 又不進)」。
- `_e2e_canon` 序列化之前拿掉頂層的 `non_app_dirs` 鍵(只在輸入是 dict 時)。推送前判定裡比對驗收設定的幾處(`_e2e_gate_need`、`_e2e_gate_fps`)都經這一支;唯一沒經它的是按功能跑寫紀錄前比「工作目錄的 e2e 段跟 HEAD 提交的」那一處(直接比兩個物件),這次改成比 `_e2e_canon` 的結果,只差 `non_app_dirs` 時不算不一樣。
- 新增 `_e2e_gate_modules(root, base, sha, e2e, deadline)`,在 `_e2e_gate_fps` 裡呼叫:被推送提交的 e2e 段過了合格檢查(`_e2e_cfg_err`)之後、算兩端指紋之前;被推送提交沒有 e2e 段時不呼叫(那幾條路照舊)。放在合格檢查之後,是因為下面的範圍判斷要讀 `app_dirs`、`flows`,設定不合格時直接讀會丟例外、被外層接成「判定內部出錯」。步驟:
  1. 列這次改到的檔:跟 `_e2e_gate_need` 同一條 `git diff --name-only -z --no-renames <分岔點> <被推送提交>`,抽成共用的小函式 `_e2e_gate_changed`(失敗照舊擋「列不出這次改了哪些檔」;檔名帶控制字元照舊在源頭擋)。
  2. 先濾掉不用看的:已在指紋範圍的(`_e2e_scope_hit` 第二格為真)、被 `app_dirs` 包住的(含被 `exclude` 扣掉的:那是設定明寫的)、被 `non_app_dirs` 包住的、單元測試目錄(`_e2e_default_excluded`)、`.lumos/` 底下的。都濾光就結束、不列樹。
  3. 還有剩才呼叫 `_gradle_build_dirs_at`(列不出來 → 擋「列不出被推送提交的檔案樹」,跟這道其他 git 失敗同一種處理);逐檔用 `_gradle_module_of` 找模組,沒有模組的略過。
  4. 有模組的收成清單(去重、排序)。非空就 `_e2e_gate_block`:原因「這次改到的檔在這幾個模組,驗收設定沒涵蓋:<模組資料夾,最多列 10 個,超過加總數>;會進 App 的加進 `.lumos/macrobench.json` 的 e2e.app_dirs(加了要重新驗收),不進 App 的(效能測試、建置邏輯)加進 e2e.non_app_dirs」,並帶 `uncovered_modules=<清單>`、`commit=<被推送提交>`。
- 既有的整道略過(`LUMOS_SKIP_ANDROID_E2E=1`、CI、這個專案不用 E2E)都在 `_e2e_gate_fps` 之前就回傳,不受影響。
- 判定的對象是被推送提交自己的 `e2e` 段(跟算指紋同一份)。分岔後主線才加的 `non_app_dirs` 這個分支看不到,照訊息把主線合進來即可。

### 規則檢查(範圍 5)

- 新增 `_lint_new_module_gaps(report_only_targets, build_dirs)`:`report_only_targets` 是 [(命令, [這條命令該看的改到的檔…])…]。對每一條:
  1. 用 `shlex.split` 切命令(切不動就略過這條);每個詞再照 `=`、`,`、`;`、`:` 切成小段,每一小段去掉開頭的 `./`、結尾的 `/` 後當成相對路徑;小段是 `.` 或去完變成空字串時當成專案根(包住所有模組)。
  2. 這條命令「點到的模組」= `build_dirs` 裡,跟任一小段相同、或包住任一小段的那些資料夾(小段在模組底下);小段包住模組(小段是模組的上層資料夾)時,底下的模組都算點到。
  3. 點到的模組是空的 → 這條看不出掃哪裡,略過(整專案任務)。
  4. 該看的檔逐支用 `_gradle_module_of` 找模組;有模組、而且不在點到的集合裡 → 記一筆。
  回 {模組資料夾: 檔數}(各命令合併)。
- `_lint_new_run_cmds` 把沒帶佔位的命令連同它的 `want_files` 記進 `out["report_only_targets"]`(`report_only` 原欄位照舊只放命令字串,既有讀它的四處——`_lint_new_classify`、`lint-new` 指令印沒跑的那段、證據包的摘要、推送前摘要——都不用改讀法)。
- `_lint_new_verdict` 在跑完命令、分類之前:`report_only_targets` 非空時,算 `build_dirs`、把 `_lint_new_module_gaps` 的結果放進 `out["module_gaps"]`。這一步寫成一支 `_lint_new_fill_module_gaps(repo_root, rev, out, deadline)`,兩條路各在呼叫 `_lint_new_classify` 之前叫一次:推送那條路 `rev` 給終點提交;工作樹模式給 `HEAD`(還沒提交的新模組建置檔看不到,那個模組這次認不出來、照舊不判,提交後推送那條路會認到)。列樹失敗時 `module_gaps` 留空、`out["warnings"]` 加一句「列不出檔案樹,沒有比對寫死路徑的命令漏了哪些模組」。
- `_lint_new_classify` 在「一條都沒跑」那一格之後、「沒被報告涵蓋」那一格之前加一格:`out.get("module_gaps")` 非空 → `status = "not-checked"`、`unchecked_kind = _LINT_WT_DELIBERATE`,原因「N 條檢查命令寫死了要掃的資料夾,這次改到的檔有 M 支在它沒掃到的模組:<模組,最多 5 個>——改成用檔案清單佔位({LINT_FILES} 或 {LINT_FILES_CSV})」。擋下(有新增告警等)與環境不可用的判定排在前面,不受影響。
- `_lint_new_out` 的骨架加 `report_only_targets`、`module_gaps` 兩個鍵(預設空)。
- 輸出:`lint-new` 指令印「沒檢查到」時已經會印 `reason`(`_lint_new_cli_unchecked`),不用改;推送前摘要(`_cl_say_lint_ok`)只印固定的標頭與括號裡的小項、不印 `reason`,所以在小項加一條「N 條寫死資料夾的命令沒掃到這次改到的模組:<模組,最多 5 個>」。

### 範本腳本(範圍 6)

- `scripts/templates/android-e2e-run.sh` 刪掉 `gradle_modules()`、`preflight()` 裡用它的三行,以及上面只給那三行用的 `apps = …` 那一行。已安裝在消費專案的舊腳本照舊印它的舊提醒,不影響判定。

## 不做

- 不解析 settings 檔、不跑 Gradle 取模組清單。
- 不列出「專案所有沒涵蓋的模組」:只講這次改到的。
- 不改沒帶佔位的命令「整條不跑、只降級那一條」的既有規則;字面點不出模組資料夾的命令照舊。
- 不處理 `.lumos/lint-project.json` 的整專案命令涵蓋清單(Kotlin 沒有涵蓋清單這件事另案)。
- 不做依模組選測試任務([[Issues/多模組專案只能設一條測試指令]] 另一份計劃;這次只把共用認法抽出來)。
- 不動 `_e2e_scope_hit` 與指紋算法:沒涵蓋的模組不進指紋,靠擋下逼人列進設定。
- 不替 Maven 或其他建置工具認模組。

## 驗收條款

- [S1] 當一支檔的上層資料夾有多層建置檔時,共用認法 應 回最近的那一層;只有專案根有建置檔、或一路都沒有時 應 回 None;`_gradle_module_candidate` 對既有輸入的回傳 應 跟改之前相同 [test:t_gradle_module_of] [scope:1]
- [S2] 當 `non_app_dirs` 不是字串清單、有一項不合路徑規則、或跟 `app_dirs` 的一項相同或互相包住時,設定檢查 應 回錯誤並點名那一項;合格的清單 應 通過 [test:t_e2e_non_app_dirs_cfg] [scope:2]
- [S3] 當被推送提交有 e2e 段、這次改到的檔落在沒被 `app_dirs` 與 `non_app_dirs` 包住的模組時,實機驗收那道 應 擋下、原因點名那個模組資料夾、結果帶 uncovered_modules;把那個模組列進 `non_app_dirs`、只改到它的 `src/test/`、改到的檔不屬於任何模組、或改到的檔都在 `app_dirs` 底下時 不應 因這一步擋下 [test:t_e2e_gate_uncovered_module] [scope:3]
- [S4] 當分岔點與被推送提交的 e2e 段只差 `non_app_dirs` 一個鍵、其餘檔都沒變時,實機驗收那道 應 判不要求(not-required);同時改了 `app_dirs` 時 應 照舊要求驗收;被推送提交的 e2e 段不合格時 應 照舊回「e2e 段不合格」、不丟例外 [test:t_e2e_gate_uncovered_module] [scope:4]
- [S5] 當一條沒帶佔位的命令字面點到 app 模組的資料夾、而它該看的改到的檔有一支在另一個模組時,新增告警閘(推送前與工作樹模式) 應 判 not-checked、原因含那個模組資料夾,推送前摘要 應 印出那個模組資料夾;命令字面沒有任何模組資料夾、改到的檔都在它點到的模組、或命令帶佔位時 應 維持原本的結論 [test:t_lint_new_module_gaps] [scope:5]
- [S6] 範本腳本 不應 再含讀 settings 檔的 `gradle_modules`;開跑前檢查的其他步驟 應 照舊 [test:t_e2e_template_no_settings_parse] [scope:6]
- [S7] 當實作完成時,Issue、端到端驗收計劃的實務隱患、兩篇 Systems 的 WHY 應 都指到這份計劃 [manual:實作後逐篇打開核對連結與說法,結果記進本計劃實作紀錄] [scope:7]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 建置檔資料夾 {`app`, `core`, `core/money`},檔 `core/money/src/main/kotlin/A.kt` | `core/money` | 巢狀取最近一層(本計劃〈共用認法〉) |
| S1 | 同上集合,檔 `core/src/main/kotlin/B.kt` | `core` | 巢狀取最近一層(本計劃〈共用認法〉) |
| S1 | 同上集合,檔 `build.gradle.kts`(專案根) | None | 專案根不算模組 |
| S1 | 同上集合,檔 `notes/readme.md`(示意) | None | 往上沒有建置檔 |
| S1 | 空集合,檔 `app/src/A.kt` | None | 沒有任何建置檔 |
| S2 | `non_app_dirs` 是 `"benchmark"`(字串不是清單) | 錯誤,訊息含 non_app_dirs | 同 `app_dirs` 的清單規則 |
| S2 | `app_dirs` 是 [`app`],`non_app_dirs` 是 [`app/internal`] | 錯誤,訊息含「重疊」與 `app/internal` | 同一資料夾不能又進又不進 |
| S2 | `app_dirs` 是 [`app/src`],`non_app_dirs` 是 [`app`] | 錯誤,訊息含「重疊」 | 本計劃〈實機驗收〉:一個包住另一個也算重疊 |
| S2 | `app_dirs` 是 [`app`],`non_app_dirs` 是 [`benchmark`] | 通過(None) | 兩個清單沒有重疊、格式合格 |
| S3 | 三模組(app、money、checkout),`app_dirs` 只列 `app`;分支只改 `money/src/main/kotlin/M.kt` | blocked;原因含 `money`;`uncovered_modules` 是 [`money`] | 2026-12-11 實測:這種分支原本被判不用驗 |
| S3 | 同上,但 `non_app_dirs` 列了 `money` | 不因這一步擋下(判 not-required) | 使用者 2026-12-14 裁:逃生門是明寫不進 App |
| S3 | 同上設定(只列 `app`),分支只改 `money/src/test/kotlin/MTest.kt` | 不因這一步擋下 | 單元測試目錄照既有預設不算 |
| S3 | 只列 `app`,分支只改專案根底下不在任何模組裡的一支說明檔 | 不因這一步擋下 | 不屬於任何模組 |
| S3 | 只列 `app`,分支同時改 `money/src/main/kotlin/M.kt` 與 `checkout/build.gradle.kts` | blocked;`uncovered_modules` 是 [`checkout`, `money`] | 去重排序、建置檔本身也算模組裡的檔 |
| S4 | 分岔點 e2e 段沒有 `non_app_dirs`,被推送提交只加 `non_app_dirs: ["money"]`,其餘檔相同 | not-required | 加這個鍵不減少任何原本要驗的範圍 |
| S4 | 被推送提交同時把 `app_dirs` 從 [`app`] 改成 [`app`, `checkout`] | 不是 not-required(照舊要求驗收) | 「只改設定也要驗」照舊 |
| S4 | 被推送提交的 e2e 段少了必填的 `flows`,分支改到 `money` 模組 | blocked;原因含「e2e 段不合格」 | 模組檢查排在合格檢查之後(前掃 2026-12-14 查到排在前面會丟例外) |
| S5 | 建置檔資料夾 {`app`, `money`};命令 `detekt --input app/src/main/java --report sarif:{LINT_SARIF_OUT}`;該看的檔 [`money/src/main/kotlin/M.kt`];另一條帶佔位的命令有跑、沒有新告警 | status 是 not-checked;原因含 `money` | 2026-12-11 實測:這種設定別模組 0 條、判乾淨 |
| S5 | 同上,該看的檔只有 `app/src/main/java/A.kt` | clean | 改到的檔在命令點到的模組,照舊([[Projects/新增告警閘_計劃]] S1) |
| S5 | 命令 `./gradlew detekt`(字面沒有模組資料夾),該看的檔在 `money` | clean | 看不出它掃哪裡,不判 |
| S5 | 命令 `detekt --input app/src/main/java,money/src/main/kotlin`,該看的檔在 `money` | clean | 逗號切開後兩個模組都點到 |
| S5 | 命令 `detekt --input .`(點到專案根),該看的檔在 `money` | clean | 小段是 `.` 當成專案根,包住所有模組 |
| S5 | 工作樹模式,同第一列的命令與模組,還沒提交的改動在 `money/src/main/kotlin/M.kt` | status 是 not-checked;原因含 `money` | 回合結束那道跟推送前同一套判法 |
| S5 | 推送前摘要收到 module_gaps 是 {`money`: 1} 的判定結果 | 印出的那一行含 `money` | 推送前摘要不印 reason,要另外帶出模組名 |
| S4 | 按功能跑寫紀錄前,工作目錄的 e2e 段比 HEAD 提交的只多 `non_app_dirs` | 不因「e2e 段不一樣」不寫紀錄 | 同一支 `_e2e_canon`,只差這個鍵不算不一樣 |
| S6 | 範本腳本原文 | 不含 `gradle_modules`、不含 `settings.gradle` | 本計劃範圍 6 |
| S7 | 實作完成後的 Issue、端到端驗收計劃〈實務隱患〉、兩篇 Systems 筆記 | 四處都有指到本計劃的連結,Issue 的「也沒講有東西沒掃」已更正 | 本計劃範圍 7:筆記同步 |

## 回退

- revert 實作提交:實機驗收那道回到「改到沒列的模組判不用驗」,規則檢查那道回到「寫死路徑的命令漏模組仍判乾淨」;已經寫了 `non_app_dirs` 的消費專案,舊版工具把它當成 e2e 段的一個不認得的鍵——動手前先確認舊版設定檢查對不認得的鍵不報錯(實作時實跑一次,結果記進實作紀錄;會報錯就在回退步驟加「先從設定拿掉這個鍵」)。
- revert 之後本計劃條款綁的 `[test:]` 會懸空,status 改 superseded 或在〈實作紀錄〉記一句「已撤回」。

## 實務隱患

- 守衛面(誤擋):有效能測試模組、`buildSrc/` 或建置邏輯資料夾的消費專案,升級後第一次改到它們會被實機驗收那道擋下,要照訊息補一次設定;補 `non_app_dirs` 不用重跑驗收,補 `app_dirs` 要。
- 守衛面(漏擋):資料夾裡沒有 `build.gradle.kts` 或 `build.gradle` 的模組(建置檔另外取名,settings 檔用 `buildFileName` 指定)認不到,改到它照舊判不用驗。規則檢查那一半只認命令字面寫出的資料夾:包在腳本檔裡、用變數組出來的路徑看不到,方向是漏判(維持今天的行為),不會多擋。
- 守衛面(可繞):把真的會進 App 的模組寫進 `non_app_dirs` 就不用驗;這個鍵的改動在差異裡看得到,交給代碼審(工具的威脅模型不防刻意偽造)。
- 列整棵樹的成本:實機驗收那道只在有檔落在設定外時才列;規則檢查那道只在有沒帶佔位的命令時才列。十萬支檔的專案一次約幾百毫秒到一兩秒,吃這道閘既有的截止時間。
- 已排除:金流:只讀 git 樹與設定,不碰金額與交易。
- 已排除:對外送出:只讀 git 樹與設定,不送出任何東西。
- 已排除:不可逆:不寫任何檔、不改任何紀錄,只改判定結果。
REVISIT:2027-03-14 看治理帳裡實機驗收因「驗收設定沒涵蓋模組」擋下的次數、之後補設定還是略過;照 RETIRE-IF 判要不要改回提醒
REVISIT:[when-status:Issues/多模組專案只能設一條測試指令=done][by:2027-03-14] 確認依模組選測試任務用的是這次抽出的共用認法,沒有另寫一套

## 實作紀錄

(實作後補)

## 審計修正紀錄

(審查後補)
