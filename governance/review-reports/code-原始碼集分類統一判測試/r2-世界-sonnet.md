severity: minor

## 世界鏡頭與筆記一致(第 2 輪)結論

我沒找到會讓人照筆記做出錯誤操作的地方,所以沒有 major。三條發現都是措辭或精度問題。

### 一、出處核對表
我用 WebFetch 讀了官方頁面原文,下表是逐條結果。

| # | 筆記的說法 | 官方頁面 | 結論 |
|---|---|---|---|
| 1 | 本機測試放 `src/test`,變體放 `src/testMyFlavor` | https://developer.android.com/studio/test/test-in-android-studio | 對。原文有 `module-name/src/test/java/` 與 `src/testMyFlavor/java/` |
| 2 | 裝置測試放 `src/androidTest`,變體放 `src/androidTestVariantName` | https://developer.android.com/studio/test/advanced-test-setup | 對。另有 `src/androidTestMyFlavor` 範例 |
| 3 | 變體資料夾如 `src/demoDebug`、`src/androidTestDemoDebug` | https://developer.android.com/build/build-variants | 對 |
| 4 | 建置外掛的前綴常數:`test`、`androidTest`、`testFixtures`、`screenshotTest` | `ComponentType.kt`,網址見筆記 | 對。我讀到 `UNIT_TEST_PREFIX="test"`、`ANDROID_TEST_PREFIX="androidTest"`、`TEST_FIXTURES_PREFIX="testFixtures"`、`SCREENSHOT_TEST_PREFIX="screenshotTest"` |
| 5 | 建置類型與產品風味名不得以 `test`、`androidTest` 開頭 | `AbstractVariantInputManager.kt` 的 `checkName` | 對。`checkName` 對兩個前綴各叫一次 `checkPrefix`,訊息是 names cannot start with。筆記說「沒有逐字比對整檔」是誠實的。注意禁的是 `startsWith`,所以連 `testing`、`tester` 這種風味名也不行 |
| 6 | `src/testFixtures/java` 是 Gradle Java 外掛的 test fixtures 位置 | https://docs.gradle.org/current/userguide/java_testing.html | 對 |
| 7 | Android 外掛的 `testFixtures` 資料夾名官方文件沒寫、是類推 | AGP 參考文件有 `testFixtures{}` 開關,沒有資料夾頁 | 對,筆記照實承認是類推 |
| 8 | 截圖測試放 `screenshotTest` 原始碼集,在主機端跑,獨立外掛已不維護 | https://developer.android.com/studio/preview/compose-screenshot-testing | 對。頁首 Caution 寫 no longer maintained,內文有 `app/src/screenshotTest/kotlin/` |
| 9 | 新寫法套件名可自訂(`uiTests`),參考圖在 `src/{suiteName}{Target}{Variant}/reference` | https://developer.android.com/studio/preview/compose-screenshot-testing-with-testsuites | 對。頁面列 `screenshotTest`、`uiTests`、`smokeTests` 為範例名 |
| 10 | 混合套件多一層(`src/<套件名>/test/kotlin/`)、套件名任意 | https://developer.android.com/studio/preview/test-suites | 對。官方表格正有 `test/kotlin/`、`androidTest/kotlin/` 的混合版面 |
| 11 | Kotlin 跨平台預設原始碼集都以 `Main`、`Test` 結尾 | https://kotlinlang.org/docs/multiplatform/multiplatform-discover-project.html | 對。原文是 all source sets created by default have the Main and Test suffixes。「凡是這個形狀都是測試」確實是推論,筆記已在〈依據來源〉標明 |
| 12 | 新版面叫 `androidUnitTest`、`androidInstrumentedTest`,舊名是 `androidTest`(本機)與 `androidAndroidTest`(裝置),Kotlin 1.9 起預設新版面 | https://kotlinlang.org/docs/multiplatform/multiplatform-android-layout.html | 對。原文 introduced in Kotlin 1.8.0 and became the default in 1.9.0。變體名(`androidUnitTestDebug`)頁面沒列,筆記寫「官方文件沒逐個列名」也對 |
| 13 | 新外掛改名 `androidHostTest`、`androidDeviceTest` | https://developer.android.com/kotlin/multiplatform/plugin | 對。頁面有 `src/androidUnitTest` 變 `src/androidHostTest`、`androidInstrumentedTest` 變 `androidDeviceTest`,也提到舊命名 `androidAndroidTest` |
| 14 | JVM 測試套件範例名 `integrationTest`、`functionalTest` | https://docs.gradle.org/current/userguide/jvm_test_suite_plugin.html | 對。預設 `src/<名>/java` 頁面只在改 `src/it/java` 的例子裡暗示,但沒有用錯 |
| 15 | 測試專用模組的測試碼放 `src/main` 或 `src/<變體>` | https://developer.android.com/studio/test/advanced-test-setup | 對。原文是 `src/main/kotlin+java` 或 `src/variant/kotlin+java`,`kotlin+java` 確實只是記號 |
| 16 | 官方預設版面有 `kotlin`、`java` 語言資料夾 | build-variants 與 Kotlin android-layout 兩頁 | 對。前者有 `src/debug/kotlin/` 或 `src/debug/java/`,後者有 `src/{KotlinSourceSet.name}/kotlin` |
| 17 | detekt 預設排除清單逐個列名,缺 `androidDeviceTest`、`testFixtures`、`screenshotTest`、變體名 | https://github.com/detekt/detekt/blob/main/detekt-core/src/main/resources/default-detekt-config.yml | 對。我讀到的清單是 test、androidTest、commonTest、jvmTest、androidUnitTest、androidInstrumentedTest、androidHostTest、jsTest、webTest、iosTest,確實沒有那幾個 |
| 18 | Konsist 因名字含 test(不分大小寫)把 `konsistTest` 當測試 | https://docs.konsist.lemonappdev.com/advanced/isolate-konsist-tests | 對 |
| 19 | Kover 預設只排除 `test` 原始碼集 | https://kotlin.github.io/kotlinx-kover/gradle-plugin/ | 對 |
| 20 | Semgrep 無忽略檔時內建只有 `test/`、`tests/`、`testsuite/`、`*_test.go` | https://docs.semgrep.dev/semgrepignore-v2-reference | 對。原網址 semgrep.dev/docs/… 會 301 轉到 docs.semgrep.dev,不影響內容 |
| 21 | `kotlin.incremental=false` 用命令列帶時每次建置都要帶(修補新增的括號) | https://kotlinlang.org/docs/gradle-compilation-and-caches.html | 對。原文是 The parameter should be added to each subsequent build。這個修補是正確的 |

### 二、方向核對
方向:對 — 推送前不跑 Gradle 的守門只能看路徑,業界同類工具也是這樣做:Konsist 用名字含 test、Kover 只排除 `test`、detekt 與 Semgrep 逐個列名,而 Gradle idea 外掛與 IntelliJ 改用模型或 `testSources` 宣告。筆記對自訂套件名(`uiTests`)、改過位置的 srcDirs、測試專用模組、`abTest` 誤認都寫出界線,也把會放鬆把關的實機驗收收窄到有保證的前綴。來源:https://docs.konsist.lemonappdev.com/advanced/isolate-konsist-tests 、https://kotlin.github.io/kotlinx-kover/gradle-plugin/ 、https://github.com/detekt/detekt/blob/main/detekt-core/src/main/resources/default-detekt-config.yml 、https://docs.gradle.org/current/userguide/idea_plugin.html

### 三、筆記與程式一致
我對 `scripts/lumos` 讀了本體,筆記說法都對得上,沒有照做會做錯的地方:
- `_SRCSET_TEST_NAME_RE` 由 `_SRCSET_SURE_TEST_PAT` 加 `|[a-z][A-Za-z0-9]*Test` 組成,用 `fullmatch`。file: `scripts/lumos:94977-94979`
- `_srcset_name_kind` 先認測試再認正式碼,`testMain` 算測試。file: `scripts/lumos:94987`
- `_srcset_hit` 由左到右認到就停,要 `src`、名字、後面還有一段。file: `scripts/lumos:94995`
- `_srcset_sure_test` 只認 `test`、`androidTest` 前綴。file: `scripts/lumos:95012`
- `_srcset_is_test_code` 三條件(`.kt` 或 `.java`、種類、下一段是 `kotlin` 或 `java`)與筆記相同。file: `scripts/lumos:95020`
- `_scan_test_path` 是字面樣式或 `_srcset_is_test_code`。file: `scripts/lumos:50230`
- `_e2e_default_excluded` 保留舊的任一位置 `src/test`、`src/androidTest` 比對,再加 `_srcset_sure_test`。file: `scripts/lumos:58141`
- `_nodehome_layout` 每個「`src` 加正式碼名」位置都記;`_nodehome_in_stack_test_dir` 用 `_srcset_name_kind`、副檔名聯集、同模組正式碼旁證。file: `scripts/lumos:60707` 與 `scripts/lumos:60726`
- `_choice_is_test` 多一項 `_srcset_name_kind`,`_choice_skip_dir_ok` 因此拒收 `androidTestDemo`。file: `scripts/lumos:95455` 與 `scripts/lumos:95486`
- `_stack_changed_ok` 與 `_arch_code_file` 仍只用 `_PITFALL_DIFF_TEST_PAT`,和筆記「刻意不跟」一致。file: `scripts/lumos:80886` 與 `scripts/lumos:79545`
- 預期值表 S5 的 `src/loadTest/Runner.java`(假假假真)與 `app/src/androidTest/kotlin/a/helper.py`(假假真真)我手算過,對得上。

### 四、內部一致
語料格數核對過:27 乘 7 加 33 等於 222,28 乘 7 加 28 加 33 等於 257。已知答錯 15 加 8 等於 23,28 條路徑分成十、十三、五也相加成 28。同步清單「十條涉及十一篇」我數過也對。

### 五、三問(修補鏡頭)
1. 修補改過的句子現在對得上。實機驗收收窄成 `test`、`androidTest` 前綴、`abTest` 不再被排除、`kotlin.incremental` 括號、S5 全部「跟改之前一樣」,都對得上官方文件和程式。
2. 修補沒動到的相鄰句子,有兩處因加了 `_srcset_sure_test` 而過期,見 w1、w2。
3. w1 在修前版本沒有問題,是修補造成的過期。w2、w3 在修前版本就存在。我用 `git show 7d982dd…` 與 `git show 1ea1e04…` 對過計劃筆記。

沒核對的範圍:程式那一半的測試是否真的紅綠(不跑測試,也屬別席);詞庫與其他消費專案;Kotlin 階層式原始碼集頁 `multiplatform-hierarchy.html`;Gradle idea 外掛判測試的實作細節(只看到官方說 JVM test suite 會自動標對)。

### w1 修補新增了 `_srcset_sure_test`,計劃筆記裡的計數與清單沒跟上
severity: minor
blocking: 否
引句:「三支都只做字串運算,不讀檔、不看設定。」
位置:計劃筆記〈名字規則〉末句、〈範圍〉第 1 與第 4 項、〈同步清單〉第一條「四個新名字」。對照 file: `scripts/lumos:94987-95020`。
說明:修補後共用分類有 `_srcset_name_kind`、`_srcset_kind`、`_srcset_sure_test`、`_srcset_is_test_code` 與 `_srcset_hit`。計劃筆記仍寫「三支」與「四個新名字」,〈範圍〉第 1 項沒列 `_srcset_sure_test`,第 4 項還寫實機驗收「多問一次共用分類」(其實問的是較窄的那半)。〈逐個呼叫點〉表與 gradle模組認法已經寫對。照這幾句做不會做錯,只是計數過期。
歸因:有證據的修復回歸。修前版本只有三支公開函式,「三支」當時是對的。修補把 gradle模組認法從「四支」改成「五支」,卻沒動計劃那幾句(兩版逐字相同)。

### w2 gradle模組認法沒提到 `_srcset_hit`
severity: minor
blocking: 否
引句:「這幾支分類函式都只做字串運算,不讀檔、不看設定。」
位置:file: `scripts/lumos:94995`。
說明:`_srcset_hit` 是 `_srcset_kind`、`_srcset_sure_test`、`_srcset_is_test_code` 共用的走法,卻不在筆記的「五支」和「五個名字各自的用途」裡。它是內部輔助函式,不影響操作,但家節點的函式清單不完整。
歸因:有證據的原有漏查。修前程式已有 `_srcset_hit`(`7d982dd` 的 `scripts/lumos` 裡就有),修前筆記也沒列它。

### w3 `testFixtures` 被標成「本機測試」,但官方它不是測試原始碼集
severity: minor
blocking: 否
引句:「`testDemoDebug`、`testFixtures`、`commonTest`、`androidUnitTest`、`androidHostTest`」
來源:https://docs.gradle.org/current/userguide/java_testing.html 說 testFixtures 是給別的專案測試用的共用夾具,沒有自己的測試任務。
說明:以字首保守當測試對風險掃描和實機驗收是合理的,筆記也已寫明「照前綴規則類推」。但名字規則表把它當一般本機測試,第三、五批若要依本機或裝置分流,要補一句「夾具、不是會跑的測試」。目前沒有閘依這個區別做事,所以不影響結果。
歸因:有證據的原有漏查。修前版本的名字規則表就有同一列,修補沒動它。
