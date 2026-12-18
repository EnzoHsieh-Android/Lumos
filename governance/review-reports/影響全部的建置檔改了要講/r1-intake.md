# r1 收貨紀錄(設計審:影響全部的建置檔改了要講)

preflight-4: ran

## 前掃(首輪,乾淨代理拿固定清單掃四項;2026-12-18)

結果:沒解釋的詞 5 處、壞引用 0 處、前後不一致 4 處、對現有程式的描述要補前提 5 處。全部在凍結快照之前修進計劃真檔。

語意類命中(修改前 → 修改後):

| 編號 | 修改前 | 修改後 |
|---|---|---|
| p1 | 條款 S6 說既有測試每一列不變,〈不變的幾處〉又把其中一列寫成會多擋 | 兩節改成同一個立場:既有測試每一列的答案跟改之前相同 |
| p2 | 預期值表有幾列寫「同上版型」,指的是哪一列看不出來 | 每列寫明自己的版型 |
| p3 | 模組那一段擋下訊息要不要留「主線已經列過的放不掉」那句,兩節說法不同 | 寫明模組段照舊留那一句,建置檔段不印 |
| p4 | 免除比對沒說清單項要不要先正規化 | 寫明各項先過既有的路徑正規化再比 |
| p5 | 寫預設排除的資料夾一律不算 | 補前提:只在設定沒寫 exclude 鍵時套用 |
| p6 | 寫 `android/` 版型的建置檔屬於模組 `android` | 補前提:那個資料夾直接放著建置檔才會被當成模組 |
| p7 | 寫檔名清理由新函式做 | 更正:由既有的統一輸出函式清,新函式不另清 |
| p8 | 沒寫同一支檔同時列在兩張清單怎麼辦 | 補:既有設定檢查已經不准(免除項不能在要驗的項底下),照舊 |
| p9 | 寫「在意的原因」兩類可同時印 | 補:現在是互斥分支,要改成兩段各自判 |

沒有動到「核心裁定」類的節;〈需求原話〉裡 AI 代裁的那條差別說明沒有改,原樣送進第一輪讓席位審。

## 第一輪收貨(四席:正確性、邊界、整合、架構對齊;2026-12-18)

機械收貨:

- 四份報告等全部交回才從代理逐字稿原樣存檔。整合席第一次交的報告有一句總結被格式檢查擋下(否定句裡寫了比檔級更高的等級字眼),請那一席自己重寫那一句後重存;其餘三份沒動。
- 引句對凍結快照:邊界 1 句、整合 8 句、架構對齊 2 句全部錨得到;**正確性席整份沒有照格式寫引句**(抽到 0 句),它的三條改用下面的機械重現決定採不採,報告原樣存檔。
- 引用的檔案行號:正確性 4、邊界 1、整合 22、架構對齊 21 處全部對得上。
- 席位沒有動到 repo(收貨時 `git status` 只有編排者自己的檔與工具寫的帳);四席的臨時目錄都已不在。
- 載體席選整合席(引句全錨)。

### 機械重現(2026-12-18,`python3.14 -B` 載入主程式呼叫純函式、讀被點名的行)

| 編號 | 怎麼重現 | 結果 |
|---|---|---|
| z1 | `_gradle_module_of({"buildSrc"}, "buildSrc/build.gradle.kts")` 回 `buildSrc`:不是空的、也不是上一層,原設計的 buildSrc 條不成立,落到全域建置檔條 | HIT |
| b1 | 同 z1 的輸入;另推平放的 `build-logic/`(自己有設定檔與建置檔)同一個結果 | HIT(與 z1 同根因,兩席獨立) |
| z2 | 讀 `_codeloop_e2e_step`:治理帳只記 `gate_code`,另有既有寫法「多類同時擋下另記 accept_classes」 | HIT |
| g4 | 同 z2;另讀舊計劃數 `uncovered-module` 筆數的三處 | HIT |
| z3 | 上網查:Gradle 有更新建置用 JVM 條件的工作(UpdateDaemonJvm),搜到的頁沒有逐字寫出檔名與位置;五條檔名規則對 `gradle/gradle-daemon-jvm.properties` 逐條比都不符 | HIT(檔名認不到屬實;位置沒有官方頁佐證,折成已知認不到) |
| b2 | 讀 `_e2e_gate_changed`(`--no-renames`,刪除與型別變更都列)與原設計 buildSrc 條(不查存在);`_gradle_build_dirs_at` 只收一般檔 | HIT |
| b3 | `_e2e_relpath_err("a\x1b[31m.gradle", …)` 與零寬字元版都回「不能有控制字元…」 | HIT |
| g6 | 同 b3 | HIT |
| b4 | 66 層資料夾的模組,`_gradle_module_of` 回 None(上限 64) | HIT |
| b5 | 原設計只寫「路徑裡有一段正好叫 buildSrc」,多段、最後一段、大小寫都沒寫 | HIT |
| b6 | 照原設計推 `server/`(設定檔、建置檔都有)、`non_app_dirs` 列 `server`:模組是建置根 → 全域建置檔 → 資料夾項不算 | HIT |
| g5 | 同 b6;另 `_e2e_uncovered_modules(["android/buildSrc/X.kt"], {app_dirs:[android/app], non_app_dirs:[android]}, {android, android/app, android/buildSrc})` 回 `{"android/buildSrc": …}` | HIT |
| b7 | 讀 `GRADLE_SPEC_MAX = 1000`;原設計第 1、3 步各問一次提交樹 | HIT |
| g8 | 同 b7;讀 `_gradle_build_dirs_at` 收尾 `if d and p in want` | HIT |
| b8 | 對預期值表逐項找:超過 10 支、兩類同時的欄位、結尾斜線都沒有列;`_e2e_uncovered_modules` 的簽名收不進另外算的模組 | HIT |
| g1 | 讀被點名的三處(驗收計劃講 `non_app_dirs` 的那一句、舊計劃〈不做〉那一行、函式說明) | HIT |
| g2 | 讀總路線被點名的三處 | HIT |
| g3 | 讀 `_cl_say_e2e_next` 模組那一行與 skill 那一句,括號裡都有「建置邏輯」 | HIT |
| g7 | `ls` 確認本機有多模組實驗專案;總路線第四批寫「以平台根為準」 | HIT |
| j1 | 讀三個常數:`_GRADLE_BUILD_NAMES`、`_ANDROID_SCAN_NAMES` 都從 `_KT_BUILD_FILES` 組出來,後者另寫兩個設定檔名 | HIT |
| j2 | 讀 `_CD_REG_MODES = ("100644", "100755")` 與 `_gradle_build_dirs_at` 內寫死的同兩個值 | HIT |
| j3 | 讀既有擋下句(帶 `commit=sha`)與 `E2E_UNCOVERED_SHOW = 10` | HIT |
| j4 | 原設計把「是不是建置根」寫在驗收那一組的純函式裡;認模組那一組沒有這個判法 | HIT |

沒有重現不到的發現。

### 分組(依根因)

1. **哪些建置檔算全域的判法太寬**(z1、b1、b6、g5、j4;major 2 條):原判法「模組是建置根就算」把不帶 App 的建置根(buildSrc、併入的建置、獨立專案)自己的建置檔也收進來。
2. **名單與常數各寫一份**(j1 major、j2)。
3. **邊界輸入沒寫**(b2、b3、g6、b4、b5、b8)。
4. **提交樹問兩次、大輸入沒守**(b7、g8)。
5. **帳上分不出類別**(z2、g4)。
6. **同步清單與說法**(g1、g2、g3、g7、z3、j3)。

### 先查世界(2026-12-18)

- PRIOR-ART(第 1 組):查 Gradle 官方對 buildSrc 與併入建置的定位。官方文件寫建置根底下的 buildSrc 由 Gradle 自動當成一個併入的建置,併入的建置各自是獨立的一次建置、路徑指到放著設定檔的資料夾(https://docs.gradle.org/current/userguide/sharing_build_logic_between_subprojects.html ;https://docs.gradle.org/current/userguide/composite_builds.html)。採用:把 buildSrc 併進「建置根」的定義,建置根分帶 App 與不帶 App 兩種,不帶的整個當模組;原本單獨的 buildSrc 規則拿掉。不採「只把 buildSrc 規則放寬」:解不了獨立專案與 build-logic 的建置檔要逐檔列。
- 方向(第 1 組):這一組是第一輪第一次出現,不到查方向的門檻;形狀仍是受影響模組偵測的兩張明列清單(https://github.com/dropbox/AffectedModuleDetector),沒有換方向。
- PRIOR-ART(第 2 組):工具內既有做法(建置檔名單由一個常數一路組出來),不用外查;採用。
- PRIOR-ART(第 5 組):工具內既有做法(多類同時擋下,代碼記第一類、另一欄記全部);採用同一形狀,不另創合併代碼。
- PRIOR-ART(z3):查 Gradle 鎖建置用 JVM 的檔。搜到官方有產生這組條件的工作(https://docs.gradle.org/current/userguide/gradle_daemon.html 與 API 文件的 UpdateDaemonJvm),但搜到的頁沒有逐字寫出檔名與位置。不採「加第六條檔名規則」:沒有官方頁佐證位置;改列進〈實務隱患〉已知認不到的清單,跟既有回頭日期一起看。
- 第 3、4、6 組是規格留白與文件同步,沒有要查的外部做法。

### 處置

全部 23 條折入計劃(見計劃〈審計修正紀錄〉),沒有放行、沒有駁回。

| 編號 | 等級 | 折到哪 |
|---|---|---|
| z1、b1 | major | 〈名詞〉建置根、帶 App 的建置根、全域建置檔重寫;〈推送前判定〉第 3–7 步;預期值表 S3 加 buildSrc 自己有設定檔的兩列 |
| b6、g5 | minor | 同上;預期值表 S3 加 `server/` 兩列與 `android/buildSrc` 一列;〈回退〉升版副作用補三種 |
| j4 | minor | 認建置根的函式放認模組那一組(`_gradle_build_roots`、`_gradle_root_of`) |
| j1 | major | 〈名詞〉建置類檔名:共用常數 `_GRADLE_SETTINGS_NAMES`,既有名單改從它組;條款 S1 加守衛 |
| j2 | minor | 〈推送前判定〉第 1 步:用 `_CD_REG_MODES` |
| j3 | minor | 函式改名 `_e2e_uncovered_build_files`;git 失敗句與 `commit=sha` 寫明;點名上限用 `E2E_UNCOVERED_SHOW` |
| b2 | minor | 〈推送前判定〉第 3、9 步(刪掉的 buildSrc 不算、符號連結、子資料夾刪檔照既有規則);預期值表加三列;〈不做〉 |
| b3、g6 | minor | 擋下訊息加「先改檔名再推」;〈實務隱患〉 |
| b4 | minor | 〈推送前判定〉第 1 步:超過層數上限的不判;預期值表一列 |
| b5 | minor | 〈名詞〉buildSrc 與第 3 步:不看最後一段、區分大小寫、由外到內;預期值表三列 |
| b7、g8 | minor | 提交樹併成只問一次;新函式不帶「資料夾不是空的才收」;〈效能〉重寫;預期值表大輸入一列 |
| b8 | minor | 預期值表補列;第 5、7 步寫明不帶 App 的建置根怎麼交給模組那一擋 |
| z2、g4 | minor | 結果加 `gate_classes`,治理帳照既有寫法記;同步清單補舊計劃的撤除條件 |
| z3 | minor | 〈實務隱患〉已知認不到的清單 |
| g1、g2、g3 | minor | 〈同步清單〉補列;〈需求原話〉差別說明改寫;〈擋下訊息〉第三點 |
| g7 | minor | 條款 S7(實驗專案實跑)與預期值表一列;同步清單寫明建置根跟平台根是兩回事 |
