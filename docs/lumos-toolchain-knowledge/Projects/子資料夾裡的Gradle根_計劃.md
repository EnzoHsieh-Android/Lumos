---
type: project
status: doing
created: 2026-12-18
updated: 2026-12-18
tags:
  - type/project
  - status/doing
  - scope/guards-gates
lands_in:
  - Systems/lint-declaration-health
  - Systems/android-e2e-acceptance
  - Systems/gradle模組認法
related:
  - "[[Projects/Android多模組支援總路線_計劃]]"
  - "[[Projects/影響全部的建置檔改了要講_計劃]]"
  - "[[Projects/Android現成檢查接上CI與推送前_計劃]]"
---
# 子資料夾裡的Gradle根_計劃

白話:有些專案的 Android(Gradle)專案不放在 git 根,而是放在子資料夾(React Native 官方版型的 `android/`、單一倉庫多個 App 的 `apps/mobile/android/`)。工具有兩處把「Gradle 專案根就是 git 根」當成理所當然,在這種版型下安靜出錯:判「這是不是 Android 專案、有沒有用 Compose」的掃描讀不到子資料夾裡的版本目錄,放得再深一點整個專案就不被認成 Android;人站在子資料夾裡跑實機驗收的指令時,工具安靜回「沒有要驗的」。這份計劃修這兩處,並把「實機驗收的設定、素材、紀錄一律以 git 根為準」寫明。這是 [[Projects/Android多模組支援總路線_計劃]] 第四批的後半(根因七)。

## 名詞

- **實機驗收**:把 App 建置出來、裝到接在電腦上的 Android 裝置或模擬器、照畫面流程檔(Maestro 的 flow)實際操作一遍,通過才留一筆紀錄;推送前有一道檢查會看改到的功能有沒有這種紀錄。指令是 `lumos android-e2e` 底下六個子指令(`select`、`history`、`waive`、`check`、`coverage`、`judge`),實際開跑用範本腳本。**整套驗收**是把設定裡列的流程檔全部跑一遍。
- **範本腳本**:工具附的 `android-e2e-run.sh`,專案複製到自己的 repo 裡用;它讀設定、找裝置、建置、安裝、跑流程檔。帶 `--preflight` 只做**開跑前檢查**(設定讀不讀得到、工具裝了沒、找不找得到裝置),不建置也不跑。
- **設定檢查**:`lumos macrobench --check-config`,只看 `.lumos/macrobench.json` 的格式與必填鍵對不對。
- **`e2e` 段的鍵**:`.lumos/macrobench.json` 裡 `e2e` 這一段。`app_dirs` 是 App 模組的資料夾清單、`build` 是建置指令、`apk` 是建置出來的安裝檔路徑、`flows` 是流程檔清單。
- **健檢**:`lumos doctor`,收工時跑的整體檢查;其中一段會印 Android 現成檢查提醒。**規則檢查宣告**指 `.lumos/config.json` 裡各技術棧宣告用哪些檢查工具的那一段;**宣告有 kt 棧**是那一段有 `kt`(Kotlin)這個鍵。
- **選指令**:工具替一支改到的檔決定要跑哪一道測試指令的那一步(多模組專案會換成 `:<模組>:test…` 這種任務名)。
- **前半、第六批**:總路線把第四批拆成兩半。前半([[Projects/影響全部的建置檔改了要講_計劃]],已上線)處理「改到影響全部模組的建置檔時,推送前要擋下、要人歸類」,其中認建置根的定義這份沿用;第六批是總路線最後一批,處理 `lumos init` 產生設定與文件範本。
- **建置根**:照 [[Systems/gradle模組認法]]〈建置根與建置類檔名〉。一句話:直接放著 `settings.gradle.kts` 或 `settings.gradle` 的資料夾,是 Gradle 一次建置的最上層。那篇另外把 git 根與 `buildSrc` 也算建置根(判建置檔歸誰用);這份的掃描只用「設定檔所在的資料夾」這一種:沒有自己設定檔的 `buildSrc` 不另外起算,當成上一層建置根底下的一個資料夾(它沒有自己的版本目錄,只差在往下能走幾層)。設定檔要是一般檔、不是符號連結,跟那篇從提交樹認的一致。
- **平台根**:專案在 `.lumos/config.json` 的 `platforms.<平台>.root` 寫的資料夾,工具在那裡執行跑測試的指令;沒寫就是 git 根。人寫的。
- **版本目錄**:`gradle/libs.versions.toml`,Gradle 集中寫相依與外掛版本的檔;官方預設位置是建置根底下的 `gradle` 資料夾。
- **Android 偵測掃描**:`_android_build_texts`。從給它的資料夾往下讀建置檔、設定檔與版本目錄的文字(剝掉註解),給三處用:健檢與規則檢查宣告的 Android 現成檢查提醒(A1 沒接 Android Lint、A2 用了 Compose 卻沒接 Compose 規則、A3 外掛檔不在)、`lumos init` 挑跑測試指令的骨架、選指令時擋 Android 模組誤用純 JVM 的 test 任務。
- **掃描根**:呼叫掃描時給的那個資料夾(健檢給 git 根;選指令給平台根或模組資料夾)。
- **實機驗收的專案根**:實機驗收各指令的 `--repo`(預設目前資料夾)。設定 `.lumos/macrobench.json`、素材資料夾 `.maestro`、紀錄 `.lumos/e2e-records` 都接在它底下;推送前那道讀被推送提交時一律從 git 根算。

## 為什麼

- 2026-12-18 實跑(主線 ee6916a6b 的工具;三個臨時專案,同一組檔各放在 git 根、`android/`、`apps/mobile/android/`;App 模組的建置檔只寫外掛別名,Compose 外掛與相依只寫在版本目錄):

  | Gradle 專案位置 | 掃描讀到幾支 | 讀到版本目錄 | 判成 Android | 提醒 |
  |---|---|---|---|---|
  | git 根 | 4 | 有 | 是 | A1、A2 |
  | `android/` | 3 | 沒有 | 是 | 只有 A1(漏 A2) |
  | `apps/mobile/android/` | 2 | 沒有 | 否 | 都沒有(漏 A1、A2) |

  兩個原因:版本目錄只認「掃描根底下的 `gradle/libs.versions.toml`」這一個路徑;往下只走三層、從掃描根起算,Gradle 專案放在第三層時模組的建置檔已經在第四層。
- 同一天實跑實機驗收(多模組實驗專案搬進 `android/` 的複本,設定的路徑都從 git 根寫起、`.maestro` 放 git 根):在 git 根跑,設定檢查合格、開跑前檢查一路走到找裝置那一步;站在 `android/` 裡跑,範本腳本直接擋下說讀不到設定(有聲),但 `lumos android-e2e check` 安靜回 `{"status": "none"}`(在 git 根跑同一個提交回的是另一個答案)——人會以為這個專案不用驗。
- PRIOR-ART:Gradle 官方把版本目錄的預設位置定在建置根的 `gradle` 資料夾、自動匯入(https://docs.gradle.org/current/userguide/version_catalogs.html);設定檔所在的資料夾是一次建置的根(https://docs.gradle.org/current/userguide/composite_builds.html)——所以「跟著設定檔找版本目錄」是照官方的定義,不是自創規則,工具前半已經用同一個定義認建置根。React Native 官方版型把 Gradle 專案固定放在 `android/`(出處在總路線〈依據來源〉)。Maestro 的雲端執行與 GitHub Action 預設在 repo 根找 `.maestro` 資料夾(https://docs.maestro.dev/maestro-cloud/ci-cd-integration/github-actions/advanced-configuration)——素材資料夾留在 git 根跟它的預設一致,不必為子資料夾版型另開一個設定鍵。採用:掃描改成「層數從最近的建置根起算、版本目錄認每個建置根底下那一份」;實機驗收的根不動,只把站錯資料夾變成有聲。不採:讓掃描讀專案宣告的平台根(三個呼叫端有兩個手上沒有平台設定;宣告是給選指令用的,人可能沒寫或寫的是 `.`——`lumos init` 對多技術棧專案寫的預設值就是 `.`);不採:替 `.maestro` 加一個可改位置的設定鍵(沒有人要求,實跑確認照 git 根寫就能用)。
- RETIRE-IF:Gradle 改掉版本目錄的預設位置或設定檔的檔名;或工具改成一律讀專案宣告的 Gradle 根(那時掃描直接從宣告的根開始,不用再靠設定檔找)。站錯資料夾那一擋:實機驗收各指令改成自己找 git 根時撤掉。

## 需求原話

- 使用者 2026-12-15:「多模組這件事排進項目裡，大型專案應該都是多模組的架構」。
- 總路線第四批(使用者裁:照建議):「驗收素材、截圖基準、Android 偵測、版本目錄改成以平台根為準」。
- 跟原話的差別(AI 依授權代裁,授權原話:「無人值守，我授權你全權決定，直到這個議題搞定為止」):
  - Android 偵測與版本目錄不是以「宣告的平台根」為準,而是以「掃描時看到的建置根(有設定檔的資料夾)」為準。理由在上面 PRIOR-ART 的第一個不採:宣告可能沒寫,而且三個呼叫端有兩個讀不到它。效果相同的部分:Gradle 專案在子資料夾時讀得到它的版本目錄與模組建置檔。
  - 驗收素材與截圖基準不動,照舊以 git 根為準。實跑確認子資料夾版型下把路徑從 git 根寫起就能用,Maestro 自己的預設也是 repo 根;改成跟著平台根會讓已經在 git 根放 `.maestro` 的專案全部要搬。這一項的「做」是寫明規則與把站錯資料夾變成有聲。
  - 新掃法只給 Android 現成檢查提醒用;`lumos init` 挑骨架與選指令擋 `test` 任務這兩處維持原本的掃法(設計審第一輪折入)。理由:選指令那一處問的是「在平台根執行 `./gradlew test` 會不會踩到 Android」,Gradle 在一個建置根執行任務時不會自動去跑另一個獨立建置根的任務,所以跟著別的建置根往下讀反而會把隔壁的 Android 專案算進來、擋掉純 JVM 專案合法的 `test`;`lumos init` 挑到 Android 骨架時指令寫的是 `./gradlew …`,平台根預設又是 `.`,在子資料夾版型下挑對骨架也跑不起來,要跟「平台根預設值」一起在第六批解。
  - 總路線寫的「要先決定從提交樹推出來的建置根跟設定宣告的平台根怎麼對」:決定是不對、各管各的——判內容的地方(實機驗收判建置檔歸誰、這份的掃描)一律用設定檔在不在推出來的建置根;宣告的平台根只管「在哪裡執行指令」。兩者不一致時(例:宣告的平台根底下沒有設定檔、設定檔在它的子資料夾)執行指令那一刻會有聲失敗(找不到 `./gradlew`);要不要在健檢提早講,留給第六批(設定產生)。

## 現況

- `_android_build_texts(repo_root, max_depth=3, max_files=200, max_bytes=1 << 20)`:從掃描根 `os.walk`,資料夾層數到 `max_depth` 就不再往下;收檔名在 `_ANDROID_SCAN_NAMES`(建置檔名與設定檔名)的檔,以及相對路徑正好是 `gradle/libs.versions.toml` 的那一支;照(層數、路徑)排序取前 `max_files` 支。
- 呼叫端三處:`_lint_android_ci_advisories`(掃描根是 git 根)、`_init_android_probe`(`lumos init` 的根)、`_gradle_blocked_tasks`(平台根用預設層數;模組資料夾用 `max_depth=0`,只看那一層)。
- 實機驗收各子指令由 `_android_e2e_dispatch` 分派,`--repo` 預設 `.`,各指令只做 `Path(root).resolve()`;範本腳本 `android-e2e-run.sh` 用執行時的目前資料夾當專案根。
- 既有測試:`t_lint_android_ci_advice`、`t_lint_android_ci_corpus` 守提醒的判定(專案都把 Gradle 檔放在 git 根);推送前判定對 `android/` 版型的行為由前半的 `t_e2e_gate_build_files`、`t_e2e_gate_buildsrc` 守。

## 範圍

1. Android 偵測掃描加一個「跟著建置根」的模式:層數從最近的建置根起算,並認每個建置根(與掃描根)底下的版本目錄。預設不開,不開時行為跟現在完全相同。
2. Android 現成檢查提醒改用這個模式:Gradle 專案放子資料夾的版型下跟放 git 根時印同樣的提醒。
3. 實機驗收六個子指令:給的專案根沒有設定檔、而它所在的 git 根有時,擋下並講該到哪裡跑。
4. 寫明實機驗收以 git 根為準的規則與子資料夾版型的設定寫法;筆記與說明同步(〈同步清單〉)。

## 做法

### 掃描(範圍 1、2)

改 `_android_build_texts` 一支:多一個關鍵字參數 `nested_roots=False`,回傳不變。不開時走現在的規則(層數從掃描根起算、只認掃描根底下的版本目錄、照(層數、路徑)排序),一個字都不動。開了之後:

1. 走資料夾時替每個資料夾記兩個數:**離掃描根幾層**(現在的層數)與**離最近的建置根幾層**。掃描根自己兩個數都是 0。一個資料夾直接放著設定檔(檔名在 `_GRADLE_SETTINGS_NAMES`,是一般檔而且不是符號連結)時,它的「離最近的建置根」歸零;其餘資料夾是上一層的數加一。
2. 往下走的條件是「離最近的建置根不到 `max_depth` 層,而且離掃描根不到 `2 * max_depth` 層」。第二個條件是總深度的上限:建置根裡面還有建置根(併入的建置)時不會一路歸零走遍整棵樹。`max_depth=0`(只看一層)時兩個條件都不讓它往下。
3. 版本目錄:資料夾名正好叫 `gradle`、它的上一層是建置根或掃描根、檔名正好是 `libs.versions.toml`。掃描根底下的那一份照舊符合;`android/gradle/libs.versions.toml` 在 `android/` 有設定檔時符合。不在建置根正下方的 `gradle` 資料夾(例:`misc/gradle/libs.versions.toml`)不讀。
4. 排序用(離最近的建置根幾層、路徑):每個建置根最上層的檔先讀,再來是離建置根一層的(版本目錄與第一層模組的建置檔同在這一層,彼此照路徑排),`max_files` 截斷時先丟的是離建置根最遠的模組。
5. 其餘跟不開時相同:跳過 `_stack_scan_skip` 列的資料夾與隱藏資料夾、不跟符號連結的資料夾、解析後不在掃描根底下的略過、只開一般檔、每支讀前 `max_bytes`、剝註解的方式。

跟不開時比:開了之後往下走到的資料夾是不開時的超集(不開時走得到的資料夾離掃描根不到三層,離最近的建置根只會更近),所以沒被 `max_files` 截斷時,讀到的檔是不開時的全部再加上新讀到的。Gradle 檔都在 git 根、整個 repo 只有一支設定檔的專案,兩個數相同,讀到的檔與順序跟不開時一樣;git 根底下另有帶設定檔的資料夾(`build-logic/settings.gradle.kts` 這種併入的建置)時,那個資料夾底下會多讀三層、它的檔在排序裡往前(離它自己的建置根近)。

呼叫端:只有 `_lint_android_ci_advisories` 改成帶 `nested_roots=True`;A1、A2 的判定式不動。`_init_android_probe` 與 `_gradle_blocked_tasks` 不帶、行為不變(理由見〈需求原話〉)。

到不了的版型(寫進〈實務隱患〉):設定檔在掃描根往下第四層以後(`a/b/c/d/settings.gradle.kts`)的 Gradle 專案照舊掃不到。

### 站錯資料夾(範圍 3)

- 新增 `_e2e_wrong_root(root)`:給的資料夾底下的 `.lumos/macrobench.json` 不是一般檔(不存在、或是資料夾),而 `git -C <root> rev-parse --show-toplevel` 回得出一個不同的資料夾(輸出用 `os.fsdecode` 解碼、去掉結尾換行;兩邊都解析成實際路徑再比)、那個資料夾底下的 `.lumos/macrobench.json` 是一般檔 → 回那個資料夾;其餘(不是 git 專案、就是 git 根、git 根也沒有設定檔、這裡自己有設定檔、給的路徑不存在)回 None。git 呼叫走 `_nodehome_git`(實機驗收這一帶問 git 都走它;失敗回 None,當成判不出、不擋)。
- 新增 `_e2e_wrong_root_blocked(root)`:問上面那支;回了資料夾就用 `_say_block` 印「這裡(<給的>)沒有 .lumos/macrobench.json,它所在的 git 根(<根>)有:實機驗收的設定、素材(.maestro)與紀錄都以 git 根為準,到那裡跑,或帶 --repo <根>」並回 True,否則回 False。
- 六個子指令各自的函式(`_e2e_select_cmd`、`_e2e_history_cmd`、`_e2e_waive_cmd`、`_e2e_check_cmd`、`_e2e_coverage_cmd`、`_e2e_judge_cmd`)開頭各加一行:`_e2e_wrong_root_blocked(root)` 回 True 就回 2。不放進 `_android_e2e_dispatch`:這一帶的做法是各指令函式自己驗前提、自己擋,分派那支只拆參數(它的說明寫明沒有共用的接法);六處漏接任何一處由測試逐個子指令守。
- 推送前掛鉤與不帶 `--repo` 的 `code-loop check` 不經過這六支裡的 `check` 以外的路(直接叫 `_e2e_gate_evaluate`),傳的是它們自己算出的 repo 根(掛鉤:git 執行推送前掛鉤時目前資料夾固定在工作樹最上層;`code-loop check` 不帶 `--repo` 時自己往上找 `.git`),不受影響。`code-loop check --repo <子資料夾>` 見〈不做〉。範本腳本本來就會擋(讀設定那一步失敗),不改。
- 在 git 掛鉤裡(git 設了 `GIT_DIR`)執行這六個子指令時,`rev-parse --show-toplevel` 可能回目前資料夾而不是工作樹最上層;那時兩邊相同、這一道不擋,行為退回現在的樣子。

### 規則寫明(範圍 4)

寫進 [[Systems/android-e2e-acceptance]]:實機驗收的專案根就是 git 根;Gradle 專案在子資料夾(以 `android/` 為例)時:

- `app_dirs`、`apk`、`results_dirs` 從 git 根寫起(`android/app`、`android/app/build/outputs/apk/debug/app-debug.apk`)。
- `build`、`macrobench_cmd` 是在 git 根執行的殼層指令,自己切資料夾(`cd android && ./gradlew :app:assembleDebug`)。
- `flows` 與 `.maestro`、`.lumos` 留在 git 根。
- `android/` 是帶 App 的建置根,它底下影響全部模組的建置檔(`android/settings.gradle.kts`、`android/build.gradle.kts`、`android/gradle.properties`、`android/gradle/libs.versions.toml`、`android/gradle/wrapper/gradle-wrapper.properties` 這些)要逐檔列進 `app_dirs` 或 `non_app_dirs`,不然下一次改到它們時推送前會擋下要人歸類(前半的規則,[[Projects/影響全部的建置檔改了要講_計劃]])。

### 同步清單(範圍 4)

- [[Systems/lint-declaration-health]]:提醒用的掃描改成跟著建置根、層數與版本目錄的新規則;另外兩個呼叫端維持原樣與理由。
  - 註記(2026-12-19):兩個維持原樣的呼叫端裡,`lumos init` 那一半後來由 [[Projects/初始化列出模組與多模組設定寫法_計劃]] 處理(Gradle 專案在子資料夾時平台根指過去、Android 判斷改看平台根);選指令擋 `test` 任務那一處照舊不動。
- [[Systems/gradle模組認法]]:「兩者怎麼對,留給總路線第四批後半那份計劃決定」那一句改成這份的決定;同一篇講「Android 偵測讀版本目錄的寫死路徑」的那條 WHY 改成現況(提醒那一處已跟著建置根;另兩處照舊)。
- [[Systems/android-e2e-acceptance]]:以 git 根為準、子資料夾版型的寫法、站錯資料夾那一擋。
- [[Projects/Android現成檢查接上CI與推送前_計劃]]:掃建置檔那一段的「最多三層」「`gradle/libs.versions.toml`」說法。
- [[Projects/Android多模組支援總路線_計劃]]:根因表與根因七的現況描述(「只往下探三層、版本目錄只讀根目錄那一份」)標上已由這份處理的部分;第四批總述的「以平台根為準」改成實際做法(以建置根為準、素材留 git 根);第四批後半那一項改成連到這份並寫做了什麼;那一行 REVISIT 拿掉;第六批補兩項:「`lumos init` 對多技術棧專案寫的平台根預設 `.`、挑到 Android 骨架時指令與平台根對不上、宣告的平台根底下沒有設定檔時健檢要不要講」「`lumos init` 與選指令的 Android 偵測在子資料夾版型下要不要也跟著建置根」。
- [[Projects/人裁殺傷力在真實Android專案跑得起來_計劃]]:它寫的「建置檔深過三層判不到」講的是選指令那一處,這份沒改;打開確認那兩句仍然成立,不成立才改。
- `README.md`、`README.en.md` 實機驗收「怎麼接」一段:補子資料夾版型的寫法(含建置檔要逐檔列)。
- `skills/lumos-android-evidence/SKILL.md`:同上,加站錯資料夾被擋時怎麼辦。
- 開一篇 Issue:`code-loop check --repo <子資料夾>` 與 `macrobench --check-config` 在子資料夾的行為(〈不做〉最後兩條)。

## 不做

- 不讓掃描讀專案宣告的平台根(理由見〈為什麼〉)。
- 不替 `.maestro`、`.lumos/e2e-records`、門檻檔加可改位置的設定鍵;不支援把 `.lumos` 放在 git 根以外。
- 不改 `lumos init` 產生的平台根預設值、不在健檢比對宣告的平台根與建置根:留給第六批(設定產生)。
- 不改另外兩支讀版本目錄的地方:測試工具掃描(`_TestToolsScan`)在整棵提交樹裡照檔名找、不限位置;`_gradle_buildish_name` 只看檔名形狀。兩處本來就不假設 git 根。
- 不解析設定檔內容(不讀 `include`、不讀用 `from(files(...))` 另外指定的版本目錄位置);改了位置的版本目錄照舊讀不到。
- 不讓實機驗收各指令自己改用 git 根繼續跑:擋下講清楚比安靜換資料夾好(人可能真的想在別處試)。
- 不改 `lumos init` 與選指令那兩處的掃法(理由見〈需求原話〉),留給第六批。
- 不處理 `lumos code-loop check --repo <子資料夾>`:帶了 `--repo` 時它把給的資料夾原樣當 repo 根,站錯資料夾時不只實機驗收那一道,每一道算的範圍都不對;那是這支指令 `--repo` 的問題,不在實機驗收這一道補。開 Issue 記。
- 不處理 `lumos macrobench --check-config` 在子資料夾回「這個專案沒有 .lumos/macrobench.json;門檻檔合格」:它有講出沒有設定檔,不是安靜;範本腳本接下來讀設定那一步會擋。跟上一條記在同一篇 Issue。

## 驗收條款

- [S1] 當帶 `nested_roots=True` 給 `_android_build_texts` 預期值表 S1 各列的資料夾時,它讀到的檔 應 跟表相同(在子資料夾時讀得到那個建置根底下的版本目錄與往下三層內的建置檔;總深度超過六層、不在建置根正下方的版本目錄、跳過的資料夾、設定檔是符號連結的資料夾底下的版本目錄 不應 被讀;`max_depth=0` 只讀那一層) [test:t_android_build_texts_build_root] [scope:1]
- [S2] 當宣告有 kt 棧的專案把 Gradle 專案放在 `android/` 或 `apps/mobile/android/`、Compose 只寫在版本目錄、沒有 CI 設定也沒接 Compose 規則時,Android 現成檢查提醒 應 跟同一組檔放在 git 根時相同(A1、A2 都印) [test:t_android_build_texts_build_root] [scope:2]
- [S3] 當在預期值表 S3 各列的資料夾執行實機驗收子指令時,工具 應 照表擋下(回 2、訊息點名 git 根)或照舊執行 [test:t_e2e_wrong_root] [scope:3]
- [S4] 當既有的 Android 現成檢查提醒測試各列的專案(Gradle 檔都在 git 根)再跑一次時,印出的提醒 應 跟改之前相同 [test:t_lint_android_ci_advice] [keeps] [scope:1]
- [S5] 當照預期值表 S5 的準備步驟備好實驗專案複本、用改之後的工具照表各列執行時,結果 應 跟表相同;有接實機時另跑一次整套驗收 [manual:照預期值表 S5 的準備步驟與各列在實驗專案複本上實跑,結果寫進實作紀錄與一篇 Verification] [scope:3]
- [S6] 當實作完成後逐項打開〈同步清單〉列的各處時,每一處 應 有對應這份計劃的改動,或在實作紀錄寫明為什麼不用改 [manual:逐項打開同步清單核對,結果寫進實作紀錄] [scope:4]
- [S7] 當不帶 `nested_roots` 呼叫 `_android_build_texts`、以及平台根底下另有獨立的 Android 建置根時問 `_gradle_blocked_tasks`,結果 應 跟改之前相同(預期值表 S7 各列) [test:t_android_build_texts_build_root] [scope:1]
- [S8] 當對預期值表 S8 那棵大樹帶 `nested_roots=True` 掃描時,耗時 應 在 5 秒內,並把開與不開各走了幾個資料夾、各花幾秒寫進實作紀錄 [manual:在暫存區造預期值表 S8 那棵樹量一次,數字寫進實作紀錄] [scope:1]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | git 根放 `settings.gradle.kts`、`build.gradle.kts`、`app/build.gradle.kts`、`gradle/libs.versions.toml` | 讀到 4 支,含版本目錄;順序是根的 `build.gradle.kts`、`settings.gradle.kts`、`app/build.gradle.kts`、`gradle/libs.versions.toml`(跟不開時相同:後兩支同在第一層,照路徑排) | 〈掃描〉第 3、4 步與「跟不開時比」 |
| S1 | 同一組檔放在 `android/` | 讀到 4 支,含 `android/gradle/libs.versions.toml` | 〈掃描〉第 1、3 步;〈為什麼〉實跑表第二列 |
| S1 | 同一組檔放在 `apps/mobile/android/` | 讀到 4 支,含版本目錄與 `apps/mobile/android/app/build.gradle.kts` | 〈掃描〉第 1、2 步;實跑表第三列 |
| S1 | `android/` 有設定檔,模組在 `android/feature/search/impl/build.gradle.kts`(離建置根三層) | 讀到那支 | 〈掃描〉第 2 步:離建置根不到三層的資料夾往下走,第三層的檔讀得到 |
| S1 | `android/` 有設定檔,模組在 `android/a/b/c/d/build.gradle.kts`(離建置根四層) | 沒讀到那支 | 〈掃描〉第 2 步 |
| S1 | 設定檔在 `a/b/c/d/settings.gradle.kts`(掃描根往下第四層) | 沒讀到(到不了) | 〈掃描〉末段 |
| S1 | 每一層都有設定檔的 `r1/r2/r3/r4/r5/r6/r7`,各放一支 `build.gradle.kts` | 讀到 `r1` 到 `r6` 的,沒讀到 `r7` 的(總深度上限六層) | 〈掃描〉第 2 步第二個條件 |
| S1 | git 根沒有設定檔,`misc/gradle/libs.versions.toml` | 沒讀到 | 〈掃描〉第 3 步 |
| S1 | `android/` 有設定檔,另有 `android/build/x/build.gradle.kts`、`android/.hidden/build.gradle.kts` | 兩支都沒讀到 | 〈掃描〉第 5 步 |
| S1 | `max_depth=0`,資料夾自己有 `build.gradle.kts` 與設定檔、底下 `sub/build.gradle.kts` | 只讀到自己那一層的兩支 | 〈掃描〉第 2 步 |
| S1 | `android/` 有 `settings.gradle.kts`、`build.gradle.kts`、`gradle/libs.versions.toml`,另有 250 支離建置根兩層的模組建置檔(`android/g/m001/build.gradle.kts` 到 `m250`);`max_files=200` | 留下的 200 支裡有 `android/build.gradle.kts`、`android/settings.gradle.kts` 與版本目錄(離建置根零層、一層,排在兩層的模組前面) | 〈掃描〉第 4 步 |
| S1 | git 根有 `settings.gradle.kts`、`build.gradle.kts`,另有 `build-logic/settings.gradle.kts`、`build-logic/convention/build.gradle.kts`、`build-logic/a/b/c/build.gradle.kts`(離 git 根四層、離 `build-logic` 三層) | 不開時讀到的檔全部讀到,另多讀到 `build-logic/a/b/c/build.gradle.kts`;最前面三支是 `build-logic/settings.gradle.kts`、`build.gradle.kts`、`settings.gradle.kts`(都離自己的建置根零層,照路徑排) | 〈掃描〉「跟不開時比」;第 4 步 |
| S1 | `android/` 有設定檔,`android/buildSrc/build.gradle.kts`(`buildSrc` 沒有自己的設定檔)與 `android/buildSrc/a/b/build.gradle.kts` | 前一支讀到(離 `android` 一層的資料夾裡);後一支讀到(資料夾 `android/buildSrc/a/b` 離 `android` 三層) | 〈名詞〉建置根:沒有設定檔的 `buildSrc` 不另外起算;〈掃描〉第 1、2 步 |
| S1 | `android/settings.gradle.kts` 是指到別處一般檔的符號連結,另有 `android/gradle/libs.versions.toml` | 沒讀到那份版本目錄(`android/` 不算建置根) | 〈掃描〉第 1 步:設定檔要是一般檔而且不是符號連結 |
| S2 | Gradle 專案在 `android/`;App 建置檔只寫外掛別名;版本目錄寫 Compose 外掛 | A1、A2 | 〈為什麼〉實跑表;放 git 根時同樣是 A1、A2 |
| S2 | 同上,放在 `apps/mobile/android/` | A1、A2 | 〈為什麼〉實跑表 |
| S3 | git 根有設定檔(一般檔),站在 `android/` 跑 `android-e2e check` | 回 2;訊息有 git 根的路徑與「--repo」;標準輸出沒有 JSON | 〈站錯資料夾〉 |
| S3 | 同上,六個子指令(`select --changed`、`history`、`waive --list`、`check`、`coverage`、不帶子指令的 judge)各跑一次 | 六次都回 2、同一句 | 〈站錯資料夾〉第三點:六處各接一行 |
| S3 | 在 git 根跑 `android-e2e check` | 照舊(回 0 或 1、印 JSON) | 〈站錯資料夾〉 |
| S3 | 子資料夾自己有 `.lumos/macrobench.json`(一般檔) | 不因這一道擋 | 〈站錯資料夾〉 |
| S3 | git 根沒有 `.lumos/macrobench.json`,站在子資料夾跑 | 不因這一道擋 | 〈站錯資料夾〉 |
| S3 | git 根的 `.lumos/macrobench.json` 是資料夾,站在子資料夾跑 | 不因這一道擋(git 根的不是一般檔) | 〈站錯資料夾〉第一點 |
| S3 | 子資料夾的 `.lumos/macrobench.json` 是資料夾、git 根的是一般檔 | 回 2(子資料夾的不是一般檔,當成沒有) | 〈站錯資料夾〉第一點 |
| S3 | 不是 git 專案的資料夾;`--repo` 給不存在的路徑 | 都不因這一道擋 | 〈站錯資料夾〉第一點 |
| S3 | repo 外有一個符號連結指到 git 根,經那個連結站在 git 根跑 | 不因這一道擋(兩邊解析成實際路徑相同) | 〈站錯資料夾〉第一點 |
| S3 | repo 外有一個符號連結指到 repo 裡的 `android/`,`--repo` 給那個連結 | 回 2;訊息點名的 git 根是實際路徑 | 〈站錯資料夾〉第一點 |
| S3 | git 根的路徑含空白與中文,站在 `android/` 跑 | 回 2;訊息裡的 git 根路徑完整 | 〈站錯資料夾〉第一點:`os.fsdecode` 解碼 |
| S5 | 準備:把 `~/harness/lumos-android-lab-multimodule`(這台機器上的多模組實驗專案;沒有就用任何一個建得起來的多模組 Android 專案)用 `git archive` 匯出到暫存區的 `android/` 底下;在暫存區根補 `.maestro/smoke.yaml`(一支只啟動 App 的流程檔)、`.gitignore`、`.lumos/macrobench.json`(`e2e` 段照〈規則寫明〉:`app_dirs`、`build`、`apk`、`package`、`flows`,並把 `android/` 底下影響全部的建置檔列進 `non_app_dirs`);`git init` 後全部提交 | 準備完成(這一列沒有工具輸出要比) | 〈規則寫明〉;設計審第一輪邊界席:原本的步驟缺流程檔與提交 |
| S5 | 複本的 git 根:`lumos macrobench --check-config` | 合格 | 〈為什麼〉第二點實跑 |
| S5 | 複本的 git 根:`android-e2e-run.sh --preflight` | 沒接實機:擋在找裝置;有接實機:通過 | 〈為什麼〉第二點實跑 |
| S5 | 複本的 `android/` 裡:`lumos android-e2e check` | 回 2、點名 git 根 | 〈站錯資料夾〉 |
| S5 | 複本再提交一次只改 `android/settings.gradle.kts` 的改動,在 git 根跑 `lumos android-e2e check --range-start <前一個提交>` | 不因「建置檔沒歸類」擋下(已照〈規則寫明〉列進 `non_app_dirs`) | 〈規則寫明〉第四點 |
| S5 | 複本的 git 根:`lumos lint-check`(宣告補一個 kt 棧) | 印得出 Android 現成檢查提醒(這個實驗專案帶 `build-logic` 併入的建置,走得到歸零那條規則) | 〈掃描〉;範圍 2 |
| S5 | 有接實機:複本的 git 根整套跑 | 建置、安裝、流程檔都執行到(流程本身過不過看實驗 App 的畫面,照實記) | 〈規則寫明〉 |
| S6 | 逐項打開〈同步清單〉列的每一處 | 每一處都有對應這份計劃的改動,或在實作紀錄寫明為什麼不用改 | 〈同步清單〉各項 |
| S7 | 不帶 `nested_roots`:同一組檔放在 `android/` | 讀到 3 支、沒有版本目錄(跟改之前相同) | 〈掃描〉開頭:不開時走現在的規則;〈為什麼〉實跑表第二列 |
| S7 | 不帶 `nested_roots`:同一組檔放在 `apps/mobile/android/` | 讀到 2 支(跟改之前相同) | 〈為什麼〉實跑表第三列 |
| S7 | 平台根是 git 根,git 根是純 JVM 的建置根(`settings.gradle.kts`、`build.gradle.kts` 套 `java-library`),另有獨立的 `apps/mobile/android/`(自己的設定檔;Android 外掛只寫在它的版本目錄);問 `_gradle_blocked_tasks(["test"], <git 根>)` | 空清單(不擋;跟改之前相同) | 〈需求原話〉代裁第三項;設計審第一輪正確性席與整合席 |
| S8 | 300 個各有 `settings.gradle.kts` 的資料夾,每個底下三層、每層五個資料夾、最底層各一支 `build.gradle.kts` | 帶 `nested_roots=True` 掃完在 5 秒內(設計審第一輪邊界席用原型量到約 1.6 秒、走的資料夾約是不開時的五倍) | 〈實務隱患〉掃描多走的範圍 |

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 版本目錄認建置根底下的 `gradle/libs.versions.toml` | Gradle 官方:預設的版本目錄放在建置根的 `gradle` 資料夾、自動匯入 | https://docs.gradle.org/current/userguide/version_catalogs.html |
| 層數從有設定檔的資料夾起算 | Gradle 官方:設定檔所在的資料夾是一次建置的根;工具既有做法:前半已用同一定義認建置根 | https://docs.gradle.org/current/userguide/composite_builds.html ;[[Systems/gradle模組認法]] |
| 新掃法只給提醒用,另兩處維持原樣 | Gradle 官方:併入的建置(composite build)是各自獨立的建置;社群回報在一個建置根執行 `build`、`test` 不會自動執行併入建置的同名任務 | https://docs.gradle.org/current/userguide/composite_builds.html ;https://discuss.gradle.org/t/gradlew-build-does-not-run-tests-of-downstream-composite-projects/40748 |
| 站錯資料夾的檢查放在各子指令函式、不放分派 | 工具既有做法:實機驗收各指令函式自己驗前提、自己擋,分派那支只拆參數 | [[Systems/android-e2e-acceptance]] |
| 總深度上限(兩倍層數) | 工具既有做法:這支掃描原本就用層數與檔數兩個上限控制成本;實測見〈實作紀錄〉大輸入 | [[Projects/Android現成檢查接上CI與推送前_計劃]]〈實務隱患〉 |
| 實機驗收的素材與設定留在 git 根 | Maestro 的雲端執行與 GitHub Action 預設在 repo 根找 `.maestro`;2026-12-18 實跑子資料夾版型照 git 根寫就能用 | https://docs.maestro.dev/maestro-cloud/ci-cd-integration/github-actions/advanced-configuration ;〈為什麼〉 |
| 站錯資料夾擋下、不自動換資料夾 | 2026-12-18 實跑:同一個提交在 git 根與子資料夾回不同答案;工具既有做法:範本腳本讀不到設定就擋 | 〈為什麼〉;[[Systems/android-e2e-acceptance]] |

## 回退

- 怎麼退:整個提交 revert。不改任何帳、紀錄或設定的格式。
- 升版的副作用:健檢與規則檢查宣告的 Android 現成檢查提醒,在 Gradle 專案放子資料夾的專案可能多印 A1、A2(原本漏印);git 根底下另有帶設定檔資料夾的專案,提醒也可能因為多讀到較深的建置檔而變(多讀到 Compose 會多印 A2,多讀到已接的 Compose 規則會少印 A2)——兩種都是讀得更全之後的結果。`lumos init` 與選指令不變。站在子資料夾跑實機驗收六個子指令從安靜變成擋下。
- 什麼時候退:整個 repo 只有一支設定檔、Gradle 檔都在 git 根的專案印出的提醒跟改之前不同;在 git 根跑實機驗收指令被新的那一道擋;`lumos init` 或選指令的結果跟改之前不同。

## 實務隱患

- 設定檔在掃描根往下第四層以後的 Gradle 專案照舊掃不到(整個專案不被認成 Android、提醒不出聲)。
- REVISIT:2027-03-31 看有沒有消費專案的 Gradle 專案放在第四層以後;有就改成讓健檢從宣告的平台根再掃一次。
- 掃描多走的範圍(只有提醒那一處):每個建置根往下三層、總深度六層。單一倉庫裡 Gradle 專案很多時走的資料夾變多(設計審第一輪用原型量:300 個建置根時約五倍、1.6 秒);檔數上限照舊 200 支,但上限是走完才截,不限制走的資料夾數。提醒只在健檢與規則檢查宣告時算一次,不在推送前的熱路徑;實測數字由 S8 寫進〈實作紀錄〉。
- 站錯資料夾那一道只在「這裡沒有設定檔、git 根有」時擋:把 `.lumos` 整個放在 git 根以外的專案不會被它擋,但推送前那道本來就讀不到那種設定(照舊不支援)。
- 已排除:金流:只改掃描建置檔與一道指令開頭的資料夾檢查,不碰付款或金額的程式。
- 已排除:對外送出:沒有任何對外呼叫或通知。
- 已排除:不可逆:只讀檔與印訊息,不寫任何檔。
- 守衛面:碰得到。站錯資料夾那一道是多擋,不放寬任何既有的擋;新掃法只接在提醒上(提醒只印、不擋、不改退出碼),選指令那一道擋的範圍不變。
- 站錯資料夾那一道在 git 掛鉤裡(git 設了 `GIT_DIR`)可能問不出工作樹最上層,那時不擋、退回現在的行為。

## 審計修正紀錄

- r1(2026-12-18,4 席):18 條/blocking 1/一條重大(站錯資料夾的檢查放進分派那支,跟這一帶各指令自己驗前提的做法不同)改成六個子指令函式各接一行;兩席各自點到掃描變寬後選指令會把隔壁建置根的 Android 專案算進來,改成新掃法只給提醒用、另兩處維持原樣;其餘是規則寫明與預期值表的補齊。15 條折入、3 條(講的是兩件事)附理由放行(`code-loop check --repo <子資料夾>`、`macrobench --check-config` 在子資料夾,都列進〈不做〉並開 Issue)。
- 席報告與逐條重現在卷證 `governance/review-reports/子資料夾裡的Gradle根/`(`r1-intake.md`)。
- 新增機制(一個關鍵字參數 `nested_roots`)不加的最小解為什麼不夠:不加參數就是三個呼叫端一起換掃法,選指令那一處會誤擋純 JVM 專案合法的 `test`(預期值表 S7 第三列)。

## 實作紀錄

- 2026-12-18 實作。掃描加 `nested_roots` 參數、提醒那一處帶上;實機驗收加 `_e2e_wrong_root`、`_e2e_wrong_root_blocked`,六個子指令函式各接一行。
- 跟設計的兩處差別:
  - `_e2e_wrong_root` 沒有另外比「git 根是不是另一個資料夾」:這裡沒有設定檔、那裡有,就一定是另一個資料夾;逐處改壞時那個比較拿掉測試照綠(碰不到),所以刪掉。行為跟設計相同。
  - 掃描改成先排序、再照順序驗檔到湊滿上限(原本是每支候選先驗再排序截斷);結果相同,大樹上不用每支候選都解析一次路徑。不開新模式時也走這個順序。有一條測試守「排在前面的檔不合格時後面遞補」。
  - 掃描的後半(排序、驗檔、讀檔剝註解)拆成 `_android_build_read`,涵蓋報告的文字版拆成 `_e2e_coverage_print`:加了這次的判斷之後兩支函式超過複雜度門檻,新增告警那道檢查會擋;只是搬動,行為不變。
- 測試:`t_android_build_texts_build_root`(35 條檢查)、`t_e2e_wrong_root`(36 條檢查)先紅後綠。
- 逐處改壞(最終版程式,在複本上):38 處,37 處被測試抓到。沒抓到的 1 處是等價的:不開新模式時把「往下走」的條件換成新模式的寫法,那時兩個層數相同,條件算出來一樣。第一次跑時另有 4 處沒抓到,處置:補斷言 3 處(版本目錄不看資料夾名、訊息結尾不點名 git 根、先截斷再驗檔),刪掉碰不到的比較 1 處。
- S8 大輸入(300 個各有設定檔的資料夾、每個底下三層各五個資料夾、共 37500 支建置檔;機器同時在跑別的測試):不開新模式走 9301 個資料夾、約 0.4 秒;開了走 46801 個、約 2.3 秒(改成先排序再驗檔之前是 4.8 秒)。在 5 秒內。
- S5 實機實跑:[[Verification/2026-12-18_子資料夾Gradle根_實機實跑]]。整套在一台平板上通過。
- S6 同步清單逐項:
  - [[Systems/lint-declaration-health]]:加一條 WHY(提醒的掃描跟著建置根、另兩處維持原樣)。
  - [[Systems/gradle模組認法]]:「兩者怎麼對」那一句改成決定;講版本目錄寫死路徑的那條 WHY 改成現況。
  - [[Systems/android-e2e-acceptance]]:〈怎麼跑〉加以 git 根為準、子資料夾版型寫法、站錯資料夾那一擋;加一條 WHY。
  - [[Projects/Android現成檢查接上CI與推送前_計劃]]:兩處「最多三層」旁標上現在的規則。
  - [[Projects/Android多模組支援總路線_計劃]]:根因表、根因七、第四批總述、後半那一項、第六批補兩項;REVISIT 那行拿掉。
  - [[Projects/人裁殺傷力在真實Android專案跑得起來_計劃]]:沒改。它寫的「建置檔深過三層判不到」講的是選指令那一處,這份沒動那一處,兩句仍然成立。
  - `README.md`、`README.en.md`、`skills/lumos-android-evidence/SKILL.md`:補子資料夾版型的寫法與被擋時怎麼辦。
  - Issue:[[Issues/站錯資料夾時code-loop_check與設定檢查不出聲]]。
- 代碼審第一輪(2026-12-19,2 席):3 條,全部折入。席報告與逐條重現在卷證 `governance/review-reports/code-子資料夾裡的Gradle根/`(`r1-intake.md`)。
  - 取 git 根的路徑改走專案統一的 `_git_line`(只去 git 自己加的那一個換行);原本自己去尾,資料夾名以換行結尾的 git 根會認錯,而且專案守這條規則的結構測試會紅。
  - 歷史那個子指令改成先把路徑解析成實際路徑再檢查,跟另外五支同一個順序;擋下訊息的「這裡」印實際路徑,不是照抄預設的 `.`。
  - 在檔案系統上認建置根抽成 `_gradle_has_settings` 一支,放在認模組那一帶;行為不變。
  - 測試各補一條先紅後綠的檢查;新抽的函式逐處改壞 6 處,5 處被抓到,沒抓到的「設定檔要是一般檔」補了具名管道與資料夾的檢查後抓到。
