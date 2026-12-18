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
- **建置根**:照 [[Systems/gradle模組認法]]〈建置根與建置類檔名〉。一句話:直接放著 `settings.gradle.kts` 或 `settings.gradle` 的資料夾,是 Gradle 一次建置的最上層。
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
  - 總路線寫的「要先決定從提交樹推出來的建置根跟設定宣告的平台根怎麼對」:決定是不對、各管各的——判內容的地方(實機驗收判建置檔歸誰、這份的掃描)一律用設定檔在不在推出來的建置根;宣告的平台根只管「在哪裡執行指令」。兩者不一致時(例:宣告的平台根底下沒有設定檔、設定檔在它的子資料夾)執行指令那一刻會有聲失敗(找不到 `./gradlew`);要不要在健檢提早講,留給第六批(設定產生)。

## 現況

- `_android_build_texts(repo_root, max_depth=3, max_files=200, max_bytes=1 << 20)`:從掃描根 `os.walk`,資料夾層數到 `max_depth` 就不再往下;收檔名在 `_ANDROID_SCAN_NAMES`(建置檔名與設定檔名)的檔,以及相對路徑正好是 `gradle/libs.versions.toml` 的那一支;照(層數、路徑)排序取前 `max_files` 支。
- 呼叫端三處:`_lint_android_ci_advisories`(掃描根是 git 根)、`_init_android_probe`(`lumos init` 的根)、`_gradle_blocked_tasks`(平台根用預設層數;模組資料夾用 `max_depth=0`,只看那一層)。
- 實機驗收各子指令由 `_android_e2e_dispatch` 分派,`--repo` 預設 `.`,各指令只做 `Path(root).resolve()`;範本腳本 `android-e2e-run.sh` 用執行時的目前資料夾當專案根。
- 既有測試:`t_lint_android_ci_advice`、`t_lint_android_ci_corpus` 守提醒的判定(專案都把 Gradle 檔放在 git 根);推送前判定對 `android/` 版型的行為由前半的 `t_e2e_gate_build_files`、`t_e2e_gate_buildsrc` 守。

## 範圍

1. Android 偵測掃描的層數改成從最近的建置根起算,並認每個建置根(與掃描根)底下的版本目錄。
2. 上一項生效後,Android 現成檢查提醒在 Gradle 專案放子資料夾的版型下跟放 git 根時印同樣的提醒。
3. 實機驗收各子指令:給的專案根沒有設定檔、而它所在的 git 根有時,擋下並講該到哪裡跑。
4. 寫明實機驗收以 git 根為準的規則與子資料夾版型的設定寫法;筆記與說明同步(〈同步清單〉)。

## 做法

### 掃描(範圍 1、2)

改 `_android_build_texts` 一支,簽名與回傳不變:

1. 走資料夾時替每個資料夾記兩個數:**離掃描根幾層**(現在的層數)與**離最近的建置根幾層**。掃描根自己兩個數都是 0。一個資料夾直接放著設定檔(檔名在 `_GRADLE_SETTINGS_NAMES`,而且是一般檔)時,它「離最近的建置根」歸零;其餘資料夾是上一層的數加一。
2. 往下走的條件從「離掃描根不到 `max_depth` 層」改成「離最近的建置根不到 `max_depth` 層,而且離掃描根不到 `2 * max_depth` 層」。第二個條件是總深度的上限:建置根裡面還有建置根(併入的建置)時不會一路歸零走遍整棵樹。`max_depth=0`(只看一層)時兩個條件都不讓它往下,行為不變。
3. 版本目錄:資料夾名正好叫 `gradle`、它離最近的建置根正好一層、檔名正好是 `libs.versions.toml`。掃描根底下的那一份照舊符合(掃描根的數是 0);`android/gradle/libs.versions.toml` 在 `android/` 有設定檔時符合。不在建置根正下方的 `gradle` 資料夾(例:`misc/gradle/libs.versions.toml`)照舊不讀。
4. 排序改用(離最近的建置根幾層、路徑):每個建置根最上層的檔先讀,再來是離建置根一層的(版本目錄與第一層模組的建置檔同在這一層,彼此照路徑排),`max_files` 截斷時先丟的是離建置根最遠的模組。Gradle 檔都在 git 根的專案,兩個數相同,順序跟現在一樣。
5. 其餘照舊:跳過 `_stack_scan_skip` 列的資料夾與隱藏資料夾、不跟符號連結、解析後不在掃描根底下的略過、只開一般檔、每支讀前 `max_bytes`、剝註解的方式。

三個呼叫端不改;`_lint_android_ci_advisories` 因此在子資料夾版型下讀得到版本目錄與較深的模組建置檔,A1、A2 的判定式不動。

到不了的版型(寫進〈實務隱患〉):設定檔在掃描根往下第四層以後(`a/b/c/d/settings.gradle.kts`)的 Gradle 專案照舊掃不到。

### 站錯資料夾(範圍 3)

- 新增 `_e2e_wrong_root(root)`:給的資料夾底下沒有 `.lumos/macrobench.json`,而 `git -C <root> rev-parse --show-toplevel` 回得出一個不同的資料夾(兩邊都解析成實際路徑再比)、那個資料夾底下有 `.lumos/macrobench.json` → 回那個資料夾;其餘(不是 git 專案、就是 git 根、git 根也沒有設定檔、這裡自己有設定檔)回 None。git 呼叫走既有的 `_nodehome_git`(失敗回 None,當成判不出、不擋)。
- `_android_e2e_dispatch` 一開頭問它;回了資料夾就用 `_say_block` 印「這裡(<給的>)沒有 .lumos/macrobench.json,它所在的 git 根(<根>)有:實機驗收的設定、素材(.maestro)與紀錄都以 git 根為準,到那裡跑,或帶 --repo <根>」,回 2。六個子指令共用這一道。
- 推送前掛鉤與 `code-loop check` 不經過這支分派(直接叫 `_e2e_gate_evaluate`,傳的是它們自己算出的 repo 根;git 執行推送前掛鉤時目前資料夾固定在工作樹最上層),不受影響。範本腳本本來就會擋(讀不到設定),不改。

### 規則寫明(範圍 4)

寫進 [[Systems/android-e2e-acceptance]]:實機驗收的專案根就是 git 根;Gradle 專案在子資料夾時,`app_dirs`、`apk` 從 git 根寫起(`android/app`、`android/app/build/outputs/apk/debug/app-debug.apk`),`build` 自己切資料夾(`cd android && ./gradlew :app:assembleDebug`),`.maestro` 與 `.lumos` 留在 git 根。

### 同步清單(範圍 4)

- [[Systems/lint-declaration-health]]:掃描的層數與版本目錄的新規則。
- [[Systems/gradle模組認法]]:「兩者怎麼對,留給總路線第四批後半那份計劃決定」那一句改成這份的決定。
- [[Systems/android-e2e-acceptance]]:以 git 根為準、子資料夾版型的寫法、站錯資料夾那一擋。
- [[Projects/Android現成檢查接上CI與推送前_計劃]]:掃建置檔那一段的「最多三層」「`gradle/libs.versions.toml`」說法。
- [[Projects/Android多模組支援總路線_計劃]]:第四批後半那一項改成連到這份並寫做了什麼;那一行 REVISIT 拿掉;第六批補一項「`lumos init` 對多技術棧專案寫的平台根預設 `.`、宣告的平台根底下沒有設定檔時健檢要不要講」。
- `README.md`、`README.en.md` 實機驗收「怎麼接」一段:補一句子資料夾版型的寫法。
- `skills/lumos-android-evidence/SKILL.md`:同一句,加站錯資料夾被擋時怎麼辦。

## 不做

- 不讓掃描讀專案宣告的平台根(理由見〈為什麼〉)。
- 不替 `.maestro`、`.lumos/e2e-records`、門檻檔加可改位置的設定鍵;不支援把 `.lumos` 放在 git 根以外。
- 不改 `lumos init` 產生的平台根預設值、不在健檢比對宣告的平台根與建置根:留給第六批(設定產生)。
- 不改另外兩支讀版本目錄的地方:測試工具掃描(`_TestToolsScan`)在整棵提交樹裡照檔名找、不限位置;`_gradle_buildish_name` 只看檔名形狀。兩處本來就不假設 git 根。
- 不解析設定檔內容(不讀 `include`、不讀用 `from(files(...))` 另外指定的版本目錄位置);改了位置的版本目錄照舊讀不到。
- 不讓實機驗收各指令自己改用 git 根繼續跑:擋下講清楚比安靜換資料夾好(人可能真的想在別處試)。

## 驗收條款

- [S1] 當給 `_android_build_texts` 預期值表 S1 各列的資料夾時,它讀到的檔 應 跟表相同(Gradle 專案在 git 根時跟改之前一樣;在子資料夾時讀得到那個建置根底下的版本目錄與往下三層內的建置檔;總深度超過六層、不在建置根正下方的版本目錄、跳過的資料夾 不應 被讀;`max_depth=0` 只讀那一層) [test:t_android_build_texts_build_root] [scope:1]
- [S2] 當宣告有 kt 棧的專案把 Gradle 專案放在 `android/` 或 `apps/mobile/android/`、Compose 只寫在版本目錄、沒有 CI 設定也沒接 Compose 規則時,Android 現成檢查提醒 應 跟同一組檔放在 git 根時相同(A1、A2 都印) [test:t_android_build_texts_build_root] [scope:2]
- [S3] 當在預期值表 S3 各列的資料夾執行實機驗收子指令時,工具 應 照表擋下(回 2、訊息點名 git 根)或照舊執行 [test:t_e2e_wrong_root] [scope:3]
- [S4] 當既有的 Android 現成檢查提醒測試各列的專案(Gradle 檔都在 git 根)再跑一次時,印出的提醒 應 跟改之前相同 [test:t_lint_android_ci_advice] [keeps] [scope:1]
- [S5] 當把多模組實驗專案(`~/harness/lumos-android-lab-multimodule`)複製到暫存區、搬進 `android/` 子資料夾、照〈規則寫明〉寫最小 e2e 設定之後,用改之後的工具在 git 根跑設定檢查、開跑前檢查,並在 `android/` 裡跑 `lumos android-e2e check` 時,結果 應 跟預期值表 S5 相同;有接實機時另跑一次整套驗收 [manual:在實驗專案複本上實跑,結果寫進實作紀錄與一篇 Verification] [scope:3]
- [S6] 當實作完成後逐項打開〈同步清單〉列的各處時,每一處 應 有對應這份計劃的改動,或在實作紀錄寫明為什麼不用改 [manual:逐項打開同步清單核對,結果寫進實作紀錄] [scope:4]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | git 根放 `settings.gradle.kts`、`build.gradle.kts`、`app/build.gradle.kts`、`gradle/libs.versions.toml` | 讀到 4 支,含版本目錄;順序是根的 `build.gradle.kts`、`settings.gradle.kts`、`app/build.gradle.kts`、`gradle/libs.versions.toml`(跟改之前相同:後兩支同在第一層,照路徑排) | 〈掃描〉第 3、4 步 |
| S1 | 同一組檔放在 `android/` | 讀到 4 支,含 `android/gradle/libs.versions.toml` | 〈掃描〉第 1、3 步;〈為什麼〉實跑表第二列 |
| S1 | 同一組檔放在 `apps/mobile/android/` | 讀到 4 支,含版本目錄與 `apps/mobile/android/app/build.gradle.kts` | 〈掃描〉第 1、2 步;實跑表第三列 |
| S1 | `android/` 有設定檔,模組在 `android/feature/search/impl/build.gradle.kts`(離建置根三層) | 讀到那支 | 〈掃描〉第 2 步:離建置根不到三層的資料夾往下走,第三層的檔讀得到 |
| S1 | `android/` 有設定檔,模組在 `android/a/b/c/d/build.gradle.kts`(離建置根四層) | 沒讀到那支 | 〈掃描〉第 2 步 |
| S1 | 設定檔在 `a/b/c/d/settings.gradle.kts`(掃描根往下第四層) | 沒讀到(到不了) | 〈掃描〉末段 |
| S1 | 每一層都有設定檔的 `r1/r2/r3/r4/r5/r6/r7`,各放一支 `build.gradle.kts` | 讀到 `r1` 到 `r6` 的,沒讀到 `r7` 的(總深度上限六層) | 〈掃描〉第 2 步第二個條件 |
| S1 | git 根沒有設定檔,`misc/gradle/libs.versions.toml` | 沒讀到 | 〈掃描〉第 3 步 |
| S1 | `android/` 有設定檔,另有 `android/build/x/build.gradle.kts`、`android/.hidden/build.gradle.kts` | 兩支都沒讀到 | 〈掃描〉第 5 步 |
| S1 | `max_depth=0`,資料夾自己有 `build.gradle.kts` 與設定檔、底下 `sub/build.gradle.kts` | 只讀到自己那一層的兩支 | 〈掃描〉第 2 步 |
| S1 | `android/` 有設定檔與 250 支離建置根兩層的模組建置檔、`max_files=200` | 留下的 200 支裡有 `android/build.gradle.kts` 與版本目錄(兩支離建置根零層、一層,排在兩層的模組前面) | 〈掃描〉第 4 步 |
| S2 | Gradle 專案在 `android/`;App 建置檔只寫外掛別名;版本目錄寫 Compose 外掛 | A1、A2 | 〈為什麼〉實跑表;放 git 根時同樣是 A1、A2 |
| S2 | 同上,放在 `apps/mobile/android/` | A1、A2 | 〈為什麼〉實跑表 |
| S3 | git 根有設定檔,站在 `android/` 跑 `android-e2e check` | 回 2;訊息有 git 根的路徑與「--repo」;標準輸出沒有 JSON | 〈站錯資料夾〉 |
| S3 | 同上,跑 `android-e2e select --changed` | 回 2,同一句 | 〈站錯資料夾〉(六個子指令共用) |
| S3 | 在 git 根跑 `android-e2e check` | 照舊(回 0 或 1、印 JSON) | 〈站錯資料夾〉 |
| S3 | 子資料夾自己有 `.lumos/macrobench.json` | 不因這一道擋 | 〈站錯資料夾〉 |
| S3 | git 根沒有 `.lumos/macrobench.json`,站在子資料夾跑 | 不因這一道擋 | 〈站錯資料夾〉 |
| S3 | 不是 git 專案的資料夾 | 不因這一道擋 | 〈站錯資料夾〉 |
| S3 | 用符號連結走進 git 根再跑 | 不因這一道擋(兩邊解析成實際路徑相同) | 〈站錯資料夾〉 |
| S5 | 複本的 git 根:`lumos macrobench --check-config` | 合格 | 〈為什麼〉第二點實跑 |
| S5 | 複本的 git 根:`android-e2e-run.sh --preflight` | 沒接實機:擋在找裝置;有接實機:通過 | 〈為什麼〉第二點實跑 |
| S5 | 複本的 `android/` 裡:`lumos android-e2e check` | 回 2、點名 git 根 | 〈站錯資料夾〉 |
| S5 | 有接實機:複本的 git 根整套跑 | 建置、安裝、流程檔都執行到(流程本身過不過看實驗 App 的畫面,照實記) | 〈規則寫明〉 |
| S6 | 逐項打開〈同步清單〉列的每一處 | 每一處都有對應這份計劃的改動,或在實作紀錄寫明為什麼不用改 | 〈同步清單〉各項 |

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 版本目錄認建置根底下的 `gradle/libs.versions.toml` | Gradle 官方:預設的版本目錄放在建置根的 `gradle` 資料夾、自動匯入 | https://docs.gradle.org/current/userguide/version_catalogs.html |
| 層數從有設定檔的資料夾起算 | Gradle 官方:設定檔所在的資料夾是一次建置的根;工具既有做法:前半已用同一定義認建置根 | https://docs.gradle.org/current/userguide/composite_builds.html ;[[Systems/gradle模組認法]] |
| 總深度上限(兩倍層數) | 工具既有做法:這支掃描原本就用層數與檔數兩個上限控制成本;實測見〈實作紀錄〉大輸入 | [[Projects/Android現成檢查接上CI與推送前_計劃]]〈實務隱患〉 |
| 實機驗收的素材與設定留在 git 根 | Maestro 的雲端執行與 GitHub Action 預設在 repo 根找 `.maestro`;2026-12-18 實跑子資料夾版型照 git 根寫就能用 | https://docs.maestro.dev/maestro-cloud/ci-cd-integration/github-actions/advanced-configuration ;〈為什麼〉 |
| 站錯資料夾擋下、不自動換資料夾 | 2026-12-18 實跑:同一個提交在 git 根與子資料夾回不同答案;工具既有做法:範本腳本讀不到設定就擋 | 〈為什麼〉;[[Systems/android-e2e-acceptance]] |

## 回退

- 怎麼退:整個提交 revert。不改任何帳、紀錄或設定的格式。
- 升版的副作用:Gradle 專案放子資料夾的專案,健檢與規則檢查宣告可能多印 A1、A2 提醒(原本漏印);`lumos init` 在這種版型下挑到的跑測試指令骨架可能從純 JVM 的換成 Android 的(只影響新產生的設定);選指令時原本沒被認成 Android 的深層模組可能開始被擋 `test` 任務(原本是晚一步在 Gradle 執行時失敗)。站在子資料夾跑實機驗收指令從安靜變成擋下。
- 什麼時候退:Gradle 檔都在 git 根的專案印出的提醒跟改之前不同;在 git 根跑實機驗收指令被新的那一道擋。

## 實務隱患

- 設定檔在掃描根往下第四層以後的 Gradle 專案照舊掃不到(整個專案不被認成 Android、提醒不出聲)。
- REVISIT:2027-03-31 看有沒有消費專案的 Gradle 專案放在第四層以後;有就改成讓健檢從宣告的平台根再掃一次。
- 掃描多走的範圍:每個建置根往下三層、總深度六層。單一倉庫裡 Gradle 專案很多時走的資料夾變多;檔數上限照舊 200 支,大輸入的耗時見〈實作紀錄〉。
- 站錯資料夾那一道只在「這裡沒有設定檔、git 根有」時擋:把 `.lumos` 整個放在 git 根以外的專案不會被它擋,但推送前那道本來就讀不到那種設定(照舊不支援)。
- 已排除:金流:只改掃描建置檔與一道指令開頭的資料夾檢查,不碰付款或金額的程式。
- 已排除:對外送出:沒有任何對外呼叫或通知。
- 已排除:不可逆:只讀檔與印訊息,不寫任何檔。
- 守衛面:碰得到。站錯資料夾那一道是多擋,不放寬任何既有的擋;掃描讀到的檔變多,只會讓提醒多印、讓選指令多擋一種誤用,不會讓任何一道放行原本會擋的東西。

## 審計修正紀錄

## 實作紀錄
