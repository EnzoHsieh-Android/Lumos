severity: minor

我讀完整份 diff,對 `scripts/lumos` 核對了 init 骨架與 doctor S23 段,並在假專案上實跑。假專案是 `android/` 底下兩個模組、Kotlin 檔 4 支,沒有 `.lumos/config.json`。

核對結果:
- **init**:骨架的欄位與終端行都跟文件一致。輸出是 `platforms.kotlin.root: "android"`、`_module_cmds_骨架` 的鍵是 `app` 和 `lib`、說明欄寫了 `platforms.kotlin.module_cmds`、終端印了「多模組:找到 2 個模組資料夾」。
- **doctor**:印出 `[S23] Android 測試設定(提醒,不擋)`,出現佔位字與沒有 gradlew 兩行,位置在 S22 後、S8 前,與計劃和 07 手冊相符。
- **多平台寫法問題單的繞法**:最上層補 `"test_profile": "kotlin-junit"` 後,`load_platforms` 結果不變,也沒有警告,繞法可用。
- **設定鍵名**:`choice.skip_dirs` 不收萬用字元、`macrobench.json` 的 `results_dirs`、`compose-metrics.json` 的 `modules` 三個欄位,都跟程式一致。
- **整專案命令範例**:`{"kt": [...]}` 通過 `_lintproject_validate`,`{LINT_SARIF_DIR}/detekt.sarif` 沒被引號單獨包住,合規。
- **detekt 外部事實**:官方原始碼 v1.23.8 的 `DetektExtension` 裡 `basePath` 是 `String?`,文件寫的 `basePath = rootProject.projectDir.absolutePath` 正確。`detekt.dev` 網頁的 `basePath.set(...)` 與原始碼不符,不影響文件。官方報告頁現在顯示 2.x 的 `dev.detekt.gradle.report.ReportMergeTask`,文件明講 1.23.x 用 `io.gitlab.arturbosch.detekt.report.ReportMergeTask`,這個寫法與文件自己標的版本一致。這一點我只靠官方頁面與版本標註判斷,沒另外在 1.23.8 原始碼確認類別路徑。
- **Android Lint**:`checkDependencies`、`sarifReport` 的說法沒發現問題。

### F1 根層共用基準檔的寫法跟同檔先前實測的變體命名可能衝突
severity: minor
blocking: 否
依據: file: `docs/lumos-toolchain-knowledge/Systems/linter精選目錄.md:171` 與 `:247` 起的新增節
引句:「根層共用一份:每個模組的 `detekt { baseline = file("$rootDir/config/detekt/baseline.xml") }`,另寫一個根層任務重產」

- 同檔既有的 `linter精選目錄.md:171` 寫著實測結果(detekt 1.23.8):變體任務會在 `baseline` 設的檔名後面自動加變體名,設成 `config/detekt/baseline.xml` 會變成 `baseline-debug.xml`,`detektDebug` 也讀那支。
- 新增節同時要求 Android 模組用帶變體的任務(`detekt<變體>`),又教每個模組都指向同一個 `baseline.xml`。
- 這樣帶變體的任務可能讀不到共用的 `baseline.xml`,等於基準檔沒生效,CI 會因舊告警變紅。
- 新增節標了「這一種沒實跑」,所以我沒能用 Gradle 實跑重現,從 major 降為 minor。
- ⚠ 交編排者:要不要在該段補一句「共用一份時只適用不帶變體的任務;帶變體的任務檔名會加後綴」,或實跑確認。`kotlin-idioms/SKILL.md` 的「每個模組都指到根層同一份」也受同一點影響。

### F2 驗證紀錄的列數跟計劃與預期值表對不上
severity: minor
blocking: 否
依據: file: `docs/lumos-toolchain-knowledge/Verification/2026-12-19_初始化列出模組與多模組設定實驗專案實跑.md:14`(約在新增檔第 14 行)
引句:「一句話結論:預期值表 S10 的七列,六列跟表相同」

- 預期值表 S10 只有六列;驗證紀錄的第七列是「四篇問題單對帳」,結果欄寫「—」。
- 紀錄裡「後三列(整套推送、detekt、Android Lint)」也不對:表裡沒有 Android Lint 列,Android Lint 是另一節。
- 計劃〈實作紀錄〉寫的是「六列跟表相同」。數字不一致,接手的人會對不上。

### 圖譜鏡頭
派工附的固定席筆記沒有附上(鏡頭計算超時),所以我只依 diff 內容與程式現況判斷:

- **gradle模組認法、lumos-cli-lifecycle、lumos-cli-read、test-profile-multiplatform、lint-declaration-health**:新增的 WHY 與節都與程式一致,不影響既有合約。各 WHY 指向的測試名(`t_gradle_layout_fs`、`t_init_android_module_skeleton`、`t_doctor_android_setup`)是計劃新增的測試,我沒核對這些測試是否存在。
- **模組指令表罕見檔案系統狀態的問題單**:新增的「逐點決定」段與兩條 REVISIT 的結案標記一致。上方「現況(2026-12-16)」那段仍寫著舊的待決清單,屬歷史描述,新段已接在後面,不矛盾。
- **多模組實跑問題單**:其中第 11 點與模組指令表問題單的第 10 點互相指向,內容一致。

總結:全份最高 minor
