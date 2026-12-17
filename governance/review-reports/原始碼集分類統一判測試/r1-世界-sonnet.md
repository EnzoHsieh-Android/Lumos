severity: minor

方向:對 — 用「名字形狀,宣告留待後續」這條路和業界同類工具一致。Konsist 也用名字判斷(https://docs.konsist.lemonappdev.com/advanced/isolate-konsist-tests),detekt 用名單加使用者設定(https://github.com/detekt/detekt/blob/main/detekt-core/src/main/resources/default-detekt-config.yml)。Sonar 這類要讀 Gradle 專案模型的工具,在測試目錄認不出時也要使用者手寫 `sonar.tests`(https://docs.sonarsource.com/sonarqube-server/10.4/analyzing-source-code/scanners/sonarscanner-for-gradle,只看到搜尋摘要,沒開原頁)。本次沒查到任何依據會讓順序(先形狀後宣告)變成錯的。

查證範圍:除 `checkName` 外,依據來源表開得到的列,說法都對得上。`ComponentType.kt` 與 `AbstractVariantInputManager.kt` 兩份原始碼是我用 WebFetch 讀到的 base64 內容,由工具解碼後轉述,我沒有看到 base64 原文,只有解碼後的轉述,引句是從轉述來的。

**sj1 `checkName` 只能保證 Android 的建置類型與產品風味,推不到所有原始碼集資料夾**
severity: minor
blocking: 否。結論「`test`、`androidTest` 開頭的 Android 變體資料夾不是正式碼」成立,推廣到非 Android 的 Gradle 專案時只是過度宣稱,照字面實作不會做錯決定。
- `ComponentType.kt` 的四個前綴對得上。來源:https://android.googlesource.com/platform/tools/base/+/refs/heads/studio-main/build-system/builder/src/main/java/com/android/builder/core/ComponentType.kt ,解碼後原文:`const val ANDROID_TEST_PREFIX = "androidTest"`、`UNIT_TEST_PREFIX = "test"`、`TEST_FIXTURES_PREFIX = "testFixtures"`、`SCREENSHOT_TEST_PREFIX = "screenshotTest"`。
- `checkName` 對得上。來源:https://android.googlesource.com/platform/tools/base/+/refs/heads/studio-main/build-system/gradle-core/src/main/java/com/android/build/gradle/internal/variant/AbstractVariantInputManager.kt ,解碼後有 `checkPrefix(name, displayName, ComponentType.ANDROID_TEST_PREFIX)` 與 `checkPrefix(..., ComponentType.UNIT_TEST_PREFIX)`,訊息樣板 `"%1$s names cannot start with '%2$s'"`。另外還禁 `lint` 這個名字。
- 這個禁令只套在建置類型與產品風味名。Gradle 的 JVM 測試套件、Java feature variants、Kotlin 跨平台的自訂目標或編譯、`android.sourceSets` 都不經過它。這些路徑讓正式碼的原始碼集名以 `test` 加大寫開頭的實例,我沒查到。
- 〈依據來源〉第二列與〈回退〉裡「官方依據不成立」的措辭,應限定成「Android 建置類型與產品風味」。
- 實際風險是:非 Android 的 JVM 或跨平台模組裡,小寫開頭、以 `Test` 結尾的原始碼集,多半真的是測試(如 `integrationTest`、`jvmIntegrationTest`)。

**sj2 截圖測試:引用的是已停止維護的舊外掛,新寫法的名字也有一部分認不到**
severity: minor
blocking: 否。舊外掛的 `screenshotTest` 被正確認成測試;認不到的是改名後的套件目錄,spec 的〈不做〉已寫明並附回頭條件。
- 〈依據來源〉第三列引的 https://developer.android.com/studio/preview/compose-screenshot-testing 現在頂端有警告:「The standalone `com.android.compose.screenshot` plugin described on this page is no longer maintained」,並建議改用 AGP 測試套件。
- 同一頁確認舊寫法:`app/src/screenshotTest/kotlin/…` 放程式,`{module}/src/screenshotTest{Variant}/reference` 放參考圖。spec 把 `screenshotTestDebug` 回 None 的判斷是對的。
- 新寫法(https://developer.android.com/studio/preview/compose-screenshot-testing-with-testsuites)寫:`screenshotTests.create("screenshotTest") { // suiteName can be customized (for example, "uiTests")`,程式放 `{module}/src/{suiteName}/kotlin/`,參考圖放 `src/{suiteName}{Target}{Variant}/reference`。
- 官方範例名 `uiTests`、`smokeTests`(複數)不以 `Test` 結尾,spec 認不到。〈不做〉已承認,但只舉 `uiTests`,沒提這是官方文件自己的範例。
- 混合套件的版面是 `src/{suiteName}/test/kotlin` 這種多一層(https://developer.android.com/studio/preview/test-suites ,「Mixed suite」欄)。spec 的 `_srcset_kind` 認到第一個 `src` 後第一段就看名字,第二層認不到。
- 這套件功能標了 Experimental(AGP 9.5 以上)。建議在〈依據來源〉補上新寫法的網址。

**sj3 `testFixturesDebug` 是否真的存在,官方沒文件**
severity: minor
blocking: 否。`testFixturesDebug` 屬於 `test` 加大寫的形狀,不論存不存在都會回本機測試,答案不變。
- 我找不到官方頁面寫出 `testFixturesDebug` 或 `src/testFixtures/kotlin`。AGP 有 `TestFixtures` 的 DSL(https://developer.android.com/reference/tools/gradle-api/com/android/build/api/dsl/TestFixtures ,「Flag to enable test fixtures」),`ComponentType` 也有 `TEST_FIXTURES_PREFIX`。
- 〈依據來源〉第三列引的 https://docs.gradle.org/current/userguide/java_testing.html 確實有這句:「A test fixture can be written in `src/testFixtures/java`:」。但那是 Java 外掛,不是 AGP。
- 預期值表 S1 把 `testFixturesDebug` 當成已知的官方名字。這只是依前綴常數類推,應標成「推測」。

**sj4 其餘名字規則對照,沒有發現會讓常見測試名漏掉或常見正式碼名被誤認的情況**
severity: minor
blocking: 否。沒有會讓實作者做錯決定的問題,只有可補的出處與已知漏洞。
- Kotlin 跨平台:https://kotlinlang.org/docs/multiplatform/multiplatform-discover-project.html 寫「all source sets created by default have the `Main` and `Test` suffixes」。預設階層範本裡的 `*Test` 中介原始碼集,文字頁沒列,只在圖裡。detekt 的排除清單有 `iosTest`、`jsTest`、`webTest`、`commonTest`、`jvmTest`。這些全以 `Test` 結尾,spec 的形狀規則都涵蓋。
- 新 Android 跨平台外掛:https://developer.android.com/kotlin/multiplatform/plugin 寫 `androidHostTest`、`androidDeviceTest`,且 `src/androidHostTest`、`src/androidDeviceTest` 要自己 opt-in 才有,這與 spec 吻合。同頁說新外掛是單一變體、不支援建置類型與產品風味,所以新外掛下沒有變體測試資料夾。
- 舊的 `androidAndroidTest`、`androidInstrumentedTest`、`androidUnitTest` 對得上 https://kotlinlang.org/docs/multiplatform/multiplatform-android-layout.html 的對照表。
- Gradle 的 JVM 測試套件:https://docs.gradle.org/current/userguide/jvm_test_suite_plugin.html 範例名是 `integrationTest`、`functionalTest`,都以 `Test` 結尾。`intTest` 同形狀。`it`、`e2e`、`smoke`、`benchmark` 這類名字認不到,屬已知〈不做〉。
- 效能基準與基準設定檔模組:官方說測試專用模組的程式碼放 `src/main`(https://developer.android.com/studio/test/advanced-test-setup ,「you can include your test code in the main or variant source set (for example, `src/main/kotlin+java`...)」)。spec 已列入〈不做〉。
- 產品風味名以 `Test` 結尾的公開實例,搜尋沒找到。這類名字出現頻率我判不準 ⚠。另外 AGP 禁 `test` 前綴,所以 `testnet` 這類風味根本建不出來。
- Konsist 的規則比 spec 寬:「The `konsistTest` source set name contains `test` (case-insensitive), so Konsist treats it as a test source set.」。Konsist 把「名字含 test」都當測試,spec 比它窄,因此誤判較少。

**sj5 語言資料夾條件(`kotlin`、`java`)不會讓常見專案整批認不到**
severity: minor
blocking: 否。官方預設版面一律是 `kotlin` 或 `java`,spec 條件符合官方,找不到常見版面被整批漏掉。
- https://developer.android.com/build/build-variants 寫:「`src/debug/kotlin/` or `src/debug/java/`」。
- Kotlin 跨平台版面表(https://kotlinlang.org/docs/multiplatform/multiplatform-android-layout.html)有 `src/test/kotlin`、`src/test/java`、`src/androidTest/kotlin`、`src/androidTest/java`。Android 跨平台外掛下是 `androidMain/kotlin` 加 `java`(https://developer.android.com/kotlin/multiplatform/plugin ,要 `withJava()`)。
- `kotlin+java` 只是文件記號,不是真資料夾。https://developer.android.com/studio/test/advanced-test-setup 的表寫 `src/main/kotlin+java/Example.kt`,但實際版面頁寫的是 `kotlin` 或 `java` 兩種。spec 沒把它當資料夾,正確。
- `groovy`、`scala` 資料夾在 Gradle 的 Groovy、Scala 外掛才會出現,裡面是 `.groovy`、`.scala` 檔,不是 `.kt` 或 `.java`,本來就不在 spec 條件的範圍內。這兩者我沒開官方頁確認,是依 Gradle 外掛的慣例推的 ⚠。

**sj6 舊跨平台版面的 `androidTest` 歧義:現行版本已很少見**
severity: minor
blocking: 否。兩種答案都是「測試」,spec 一律當裝置測試,差別只在本機與裝置的分類,〈不做〉已寫明現在沒有閘依這點做事。
- 來源:https://kotlinlang.org/docs/multiplatform/multiplatform-android-layout.html ,「The new Android source set layout was introduced in Kotlin 1.8.0 and became the default in 1.9.0.」
- 舊版面的 `src/androidTest/kotlin` 是本機測試,新版面同一路徑是裝置測試。目前新版面是預設,舊版面只剩沒升級的專案,屬少數。

**sj7 同類工具的做法對照(支持 spec 方向)**
severity: minor
blocking: 否。這是對照結論,沒有要求 spec 改動。
- detekt:逐個列名的 glob 清單。我抓到的 `excludes` 有 `**/test/**`、`**/androidTest/**`、`**/commonTest/**`、`**/jvmTest/**`、`**/androidUnitTest/**`、`**/androidInstrumentedTest/**`、`**/androidHostTest/**`、`**/jsTest/**`、`**/webTest/**`、`**/iosTest/**`。spec 說「缺 `androidDeviceTest`、`testFixtures`、`screenshotTest` 與變體名」是對的。該清單有 `androidHostTest`,spec 沒提到,但不影響論點。
- Konsist:看名字。
- Android Lint、Sonar、Kover:靠 Gradle 模型或使用者設定。Lint 的 `checkTestSources`、`ignoreTestSources` 是旗標(https://developer.android.google.cn/reference/tools/gradle-api/com/android/build/api/dsl/LintOptions);Kover 對 Android 每個建置變體各建任務(https://kotlin.github.io/kotlinx-kover/gradle-plugin)。這兩條只看到搜尋摘要,沒開原頁。
- ktlint、Spotless、JaCoCo、Danger 這幾個我沒查到可引的官方依據,不下結論。
- 「讀建置模型」會被 spec 的總路線排除(推送前不跑 Gradle),所以名字形狀加之後補宣告,是這個前提下唯一能走的路。

最嚴重的 severity:minor;blocking 共 0 條。
