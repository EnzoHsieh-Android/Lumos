severity: blocker

## F1 雲端只跑 `gradlew test`,鎖定檔過期時建置照綠,新加的有洞套件不會被掃到

severity: blocker
blocking: 是 — 這道閘主要的保證落空,而且沒有任何提示。
引句:「不核對鎖定檔與建置是否一致:加了套件沒重寫,建置自己會紅」

**問題**:嚴格鎖定只在那個組態真的被解析時才檢查。雲端範本的 Kotlin 步驟只跑 `bash ./gradlew test`,本機推送不建置。

**失敗情境(JVM `application` 模組,屬於要鎖的類型)**:鎖好之後加一個有洞的 `implementation` 套件,不重寫鎖定檔就推。`test` 只解析編譯與測試路徑,雲端是綠的。閘掃的是舊鎖定檔,回報通過,有洞的套件隨程式出貨。

**實跑**:Gradle 9.3.1,`application` 外掛,只對 `runtimeClasspath` 開嚴格鎖定,用本地假套件庫。先寫鎖定檔(只有 `x:lib:1`),再加 `implementation 'x:lib2:1'`:

- `gradle test` 得到 `BUILD SUCCESSFUL`。
- `gradle assemble` 得到 `Resolved 'x:lib2:1' which is not part of the dependency lock state`。

**Android 的同一個洞(推論,未實跑)**:[AGP 9.0 發行說明](https://developer.android.com/build/releases/agp-9-0-0-release-notes)寫明 `android.onlyEnableUnitTestForTheTestedBuildType` 預設改成 `true`,只建 debug 的單元測試。這時用 `releaseImplementation` 加的套件,`test` 不會解析 `releaseRuntimeClasspath`。要實跑的話,用樣本 App 鎖好後加一個 `releaseImplementation`,跑 `./gradlew test`。

**佐證**:file: `configs/new-project/ci/kotlin.yml:14`,只有 `./gradlew test`。預期值表與 S13 只驗建置會紅,沒指明哪個指令。

**建議**:雲端加一步,逐模組解析每個鎖定中的組態(或對出貨模組跑 `assemble`),讓嚴格鎖定一定被觸發。S13 要寫明用雲端實際跑的那個指令驗。只解析最外層專案的指令不算。

## F2 `debugRuntimeClasspath` 被當成正式執行路徑,只在除錯版的套件會擋住乾淨的 App

severity: major
blocking: 是 — 正式版沒有任何洞的專案推不出去,跟「只擋隨 App 出去的」矛盾。
引句:「也就是組態名結尾是 RuntimeClasspath、而且名字不是測試用的(不以 test 開頭、也不含 Test)」

**問題**:`debugRuntimeClasspath` 結尾是 RuntimeClasspath,也不含 Test,所以算正式路徑。

**失敗情境**:鎖定檔有 `g:debug-only-tool:1.0=debugRuntimeClasspath`(用 `debugImplementation` 加的除錯工具,例如 LeakCanary、Chucker 一類,或它帶進來的舊函式庫),而且有公告。閘回離開碼 1,但這個套件不在 release 版裡。

**佐證**:〈為什麼〉用「只看 App 執行時用的,剩 4 個,4 個都真的隨 App 出去」支持這條規則。S2 與預期值表只舉了 `debugUnitTestRuntimeClasspath`,沒有 debug 專用套件這一列。

**建議**:定義改成排除 debug 這個建置型別(含帶產品風味的 `xxxDebugRuntimeClasspath`)。若刻意要擋,就寫明理由並加一列預期值。

## F3 名字含 Test 的產品風味,出貨套件被當成測試用而放過

severity: major
blocking: 是 — 有洞的套件隨 App 出去,閘只講「只在編譯或測試用」。
引句:「名字不是測試用的(不以 test 開頭、也不含 Test)」

**失敗情境**:產品風味叫 `abTest`(或 `betaTest`、`internalTesting`),鎖定檔寫 `org.apache.logging.log4j:log4j-core:2.14.1=abTestReleaseRuntimeClasspath`。名字含 Test,離開碼 0。如果鎖定腳本用同一條判法,這個組態連鎖都不會鎖。

**佐證**:file: `scripts/lumos:55048` 起的說明已寫明產品風味可能叫 abTest,而且認錯會放掉擋人判定的地方不能只靠名字。file: `scripts/lumos:65488` 也是同一立場。

**建議**:只認 Gradle 與 AGP 固定的測試組態形狀,例如以 `UnitTestRuntimeClasspath`、`AndroidTestRuntimeClasspath` 結尾,或整個名字是 `testRuntimeClasspath`。`testFixtures` 類另列。補一列 `abTestReleaseRuntimeClasspath` 應擋。

## F4 `testFixtures` 也以 test 開頭,裝置測試用的無障礙輔助函式會被擋

severity: major
blocking: 是 — 正確的寫法會被會擋的那一級攔下,訊息給的出路也不對。
引句:「原始碼集名稱以 test 開頭的(`src/test`、`src/testDebug`)裡呼叫」

**失敗情境**:模組開了 `testFixtures`,在 `src/testFixtures/kotlin/A11y.kt` 寫 `fun ComposeTestRule.enableA11y() { enableAccessibilityChecks() }`,只給 `src/androidTest` 用,實際在裝置上跑、檢查有效。`testFixtures` 照字面以 test 開頭,推送會被擋。

**佐證**:`testFixtures` 是電腦與裝置測試都能用的原始碼集。file: `configs/ast-grep/kotlin-android/rules/testing.yml:5` 把它和 `src/test*` 分開列,但 `**/src/test*/**` 本身就會命中它。spec 又說共用原始碼集「看不到」,兩句互相矛盾。它也不被預設的測試路徑樣式排除,所以新增告警閘現在就掃得到。

**建議**:規則明確排除 `src/testFixtures`,好例樣本加這個路徑。

## F5 跨平台專案的電腦端測試(`androidUnitTest`、`androidHostTest`、`jvmTest`)漏掉

severity: major
blocking: 是 — 需求 Q1 要擋的情況在一種常見專案形狀下安靜通過。
引句:「只認名字:包在自己寫的函式裡、放在電腦與裝置共用的原始碼集時看不到」

**失敗情境**:在 `src/androidUnitTest/kotlin/FooTest.kt` 呼叫 `enableAccessibilityChecks()`。它在電腦上跑,什麼都沒檢查;名字不以 test 開頭,規則不響,推送通過。`src/androidHostTest`、`src/jvmTest` 相同。

**佐證**:既有測試規則用 `**/src/*Test/**` 涵蓋這類資料夾(`testing.yml:5`)。`scripts/lumos:65488` 也點名 `androidUnitTest`。spec 列的天花板沒有這一項。

**建議**:明列電腦端原始碼集(`test*` 扣掉 `testFixtures`,加上 `androidUnitTest*`、`androidHostTest*`、`jvmTest`、`desktopTest`),各補樣本。

## F6 同一個公告編號的放行會跨 .NET 與 Gradle 生效

severity: minor
blocking: 否 — 範圍窄,放行清單畫面上看得到。
引句:「同一個公告只列一筆,兩邊的檔都寫在上面」

**失敗情境**:混合專案原本為 .NET 端的 `MPXJ.Net` 放行某個 GHSA,理由是「.NET 端用不到」。之後接上鎖定檔,Maven 端的 `net.sf.mpxj:mpxj` 中同一編號,被舊放行直接蓋掉。

**佐證**:實跑離線 Maven 資料庫,有 41 則 GHSA 同時列了 NuGet 套件,例如 `GHSA-5vvx-3h34-f3gj`(mpxj),另有 webjars 的 jquery、bootstrap。放行只用編號比對(`scripts/lumos:76582`)。

**建議**:一筆放行同時蓋到兩個技術棧時,畫面明講,並寫進手冊。

## F7 沒有上層設定檔的範例或測試資料專案,會讓雲端一直紅

severity: minor
blocking: 否 — 有訊息,也有手動放檔的出路。
引句:「有 Gradle 設定檔(`settings.gradle`、`settings.gradle.kts`)、而且往上沒有別的設定檔的資料夾」

**失敗情境**:已開漏洞閘的 .NET repo 裡有 `samples/android/settings.gradle.kts`,最外層沒有 Gradle 設定檔。它被列為必須有鎖定檔,帶 `--ci` 離開碼 1,即使它從不出貨。本 repo 的 `governance/eval/design-check-compare-2026-12/android/settings.gradle.kts` 就是這個形狀。

**建議**:提供「這個根不出貨」的宣告方式,或在手冊寫明 `empty=` 占位檔也適用於範例專案。

## 各節結果

- **已讀,無 finding**:白話、需求原話、目標、PRIOR-ART/RETIRE-IF、範圍、§3 初始化與雲端、§5 Android Lint、不做(F1 那句除外)、依據來源、回退。
- **§1 查核**:實跑 osv-scanner 2.5.1,鎖定檔混入亂行與衝突標記時,讀得懂的套件仍列出並回離開碼 1。「同一份裡讀得懂的照擋」成立。
- **§4 測試檔過濾**:`include_test_paths` 只加掃原本排除的檔,`test_path_rules` 只限縮這些檔,沒看到現在擋得到的東西被放掉。

## 實務隱患

| 風險類 | 判斷 |
|---|---|
| 併發 | 多個工作樹共用資料庫快取;寫壞時算沒查到,雲端紅,不會誤放。未實測同時下載。 |
| 效能 | 沒發現問題;兩種技術棧共用時間上限,超時算沒查到。 |
| 資源釋放 | 沿用既有隔離工作樹收尾,無 finding。 |
| 回滾 | 還原提交後鎖定檔照常能用,關閘要上主線才算數,已寫明。 |
| 安全與資料外送 | 離線旗標加空設定檔,只讀文字,無 finding。 |
| 相容 | 既有開閘專案的變紅已寫明;範例專案的情況見 F7。 |
| 金流、個資、使用者介面 | 不涉及。 |

## 相關節點

- **套件漏洞閘**:放行與離開碼沿用;放行的影響範圍變大(F6)。
- **專案檢查總表**:分開記兩邊的帳,設計上不破壞現有列。
- **kotlin規則包**:新增會擋的規則會套到所有用這包規則的專案(含既有專案);路徑範圍見 F4、F5。
- **pitfalls-code-loop**:過濾只接在新增告警閘,不改 `_stack_changed_ok` 給其他呼叫端的行為,判不影響。
- **gradle模組認法**:這道閘另定認根規則,不改既有認法,判不影響。
- **linter精選目錄**:只改文件,判不影響。

臨時目錄已刪。

最嚴重等級 blocker;blocking 5 條(F1–F5),不 blocking 2 條(F6、F7)。
