severity: minor

方向:對 — 名字形狀加結構旁證的路線,跟 detekt(逐名列舉,而且已經漏名)、Konsist(名字含 test)、Kover(預設只排 `test`、其餘靠使用者宣告)的做法一致。官方也沒有可以只看路徑就判斷的規則,所以先上線再補專案宣告合理。
來源:https://github.com/detekt/detekt/blob/main/detekt-core/src/main/resources/default-detekt-config.yml(原頁打開了)
來源:https://docs.konsist.lemonappdev.com/advanced/isolate-konsist-tests(原頁打開了)
來源:https://kotlin.github.io/kotlinx-kover/gradle-plugin/(原頁打開了)

我沒有找到「先上線再補宣告」或「因安靜誤認出過事」的公開實例。這不改變方向,留在「已核對無誤」說明。

## Findings

### 2sj1 Konsist 的措辭比來源說得寬
引句:要讀建置模型的工具(Sonar)認不出時同樣要使用者手寫;本 repo 既有的 `_CHOICE_COV_TEST_SRCSET_RE` 已用形狀。
來源:https://docs.konsist.lemonappdev.com/advanced/isolate-konsist-tests 只有一句:"The `konsistTest` source set name contains `test` (case-insensitive), so Konsist treats it as a test source set."
- 該頁是針對 `konsistTest` 這個例子寫的,沒有說這是 Konsist 認測試的通則,也沒有列它認得的名字。
- spec 〈依據來源〉第六列寫成「Konsist 也看名字、而且更寬(名字含 test、不分大小寫就算)」,把一個例子寫成通則,措辭說過頭。
- 不影響方向,也不影響實作行為。

severity: minor
blocking: 否 — 只是出處措辭精度,實作者照字面做不會做錯決定。

### 2sj2 Sonar「要使用者手寫」沒有給網址
來源:我只看到搜尋結果摘要,沒有開到官方頁。內容是 SonarQube 社群討論串,使用者自己設 `sonar.tests` 為 `src/test, src/androidTest`,例如 https://community.sonarsource.com/t/set-up-sonarqube-for-android-project-without-building-androidtests/78214 。
- 〈依據來源〉那一列只給了 detekt 與 Konsist 兩個網址,Sonar 這句沒有出處。
- 我找到的是使用者經驗,不是官方文件。
- 同一列另一句「detekt 清單缺 `androidDeviceTest`、`testFixtures`、`screenshotTest`」我核對屬實。detekt 預設清單是 `test`、`androidTest`、`commonTest`、`jvmTest`、`androidUnitTest`、`androidInstrumentedTest`、`androidHostTest`、`jsTest`、`webTest`、`iosTest`。

severity: minor
blocking: 否 — 屬出處缺口,不改也不會讓實作出錯。

### 2sj3 截圖測試新寫法的變體資料夾名,〈實務隱患〉沒列
來源:https://developer.android.com/studio/preview/compose-screenshot-testing-with-testsuites 原文:"`{module}/src/{suiteName}{Target}{Variant}/reference/`",例如 `screenshotTestDefaultDemoDebug`。
- 新寫法的參考圖資料夾名是套件名接目標再接變體,舊外掛才是 `screenshotTestDebug`。
- spec 〈實務隱患〉只列了 `screenshotTestDebug`。
- 套用 `_srcset_name_kind` 的順序規則,`screenshotTestDefaultDemoDebug` 以 `Debug` 結尾,回 None,行為跟舊名一樣,是「照舊多問」。
- 另外,該頁說套件名可自訂:"suiteName can be customized (for example, "uiTests")"。這跟 spec 說的 `uiTests` 認不到一致。
- 缺的只是清單少列一個名字形狀。

severity: minor
blocking: 否 — 判定結果不變,只是清單少一個例子。

## 已核對無誤(不帶 severity)

**〈依據來源〉十一列與你點名的措辭**
- **第 1 列(ComponentType.kt)**:我解碼原始碼確認有四個前綴常數,`UNIT_TEST_PREFIX="test"`、`ANDROID_TEST_PREFIX="androidTest"`、`TEST_FIXTURES_PREFIX="testFixtures"`、`SCREENSHOT_TEST_PREFIX="screenshotTest"`。
  - 官方頁原文:`src/testMyFlavor/java/`(https://developer.android.com/studio/test/test-in-android-studio)、"`src/androidTestVariantName`"(https://developer.android.com/studio/test/advanced-test-setup)。
- **第 2 列(AbstractVariantInputManager.kt)**:`checkName` 只對 `ANDROID_TEST_PREFIX` 與 `UNIT_TEST_PREFIX` 各呼叫一次 `checkPrefix`。
  - 訊息樣板是 "%1$s names cannot start with '%2$s'"。
  - `addBuildType` 與 `addProductFlavor` 都會呼叫 `checkName`。
  - 「這兩個前綴開頭的資料夾不會是建置類型或風味的正式碼」對 Android 模組成立。
  - 「這條禁令不涵蓋自訂原始碼集、純 JVM、跨平台自訂目標」沒說過頭。
  - 該函式只擋前綴,不擋字尾,所以 `abTest` 這種風味確實合法,spec 的承認屬實。
- **第 3 列(截圖測試)**:https://developer.android.com/studio/preview/compose-screenshot-testing 原文:"The standalone `com.android.compose.screenshot` plugin described on this page is no longer maintained."
  - 「已停止維護的獨立外掛」措辭準確。
  - 新寫法頁面原文:"suiteName can be customized (for example, "uiTests")",並說可建立 `screenshotTest`、`uiTests`、`smokeTests`。
  - 「新的測試套件寫法名字可自訂」屬實。
  - Gradle 頁原文:"A test fixture can be written in `src/testFixtures/java`"。
  - 我沒有找到 Android 官方頁寫出 `src/testFixtures`(搜尋沒有結果),所以「官方文件沒寫,是類推」的自我標註成立。
  - AGP 7.2 發行說明有 test fixtures 功能,但我沒開到頁面,只看到搜尋摘要。
- **第 4 列(Kotlin 跨平台)**:官方頁原文 "all source sets created by default have the `Main` and `Test` suffixes"。
  - 「Android 目標新版面從 Kotlin 1.9 起是預設」的原文是 "The new Android source set layout was introduced in Kotlin 1.8.0 and became the default in 1.9.0."。
  - 舊版面的對照也對:`test` 對應舊名 `androidTest`、新名 `androidUnitTest`,`androidTest` 對應舊名 `androidAndroidTest`、新名 `androidInstrumentedTest`。
  - Gradle JVM 測試套件頁的範例名是 `integrationTest`、`functionalTest`。
  - `java_testing` 頁範例名是 `intTest`,同頁也示範改成 `src/it/java`,認不到,spec 已承認。
- **第 5 列**:https://developer.android.com/kotlin/multiplatform/plugin 原文:"`androidHostTest`"、"`androidDeviceTest`",也寫了 `src/androidUnitTest` 變成 `src/androidHostTest`、`src/androidInstrumentedTest` 變成 `src/androidDeviceTest`。
- **第 7 列(`kotlin+java` 只是記號)**:https://developer.android.com/studio/test/advanced-test-setup 的表格寫 `src/main/kotlin+java/Example.kt` 對應 `src/androidTest/java/AndroidExampleTest.kt`,確實是記號。
  - 同頁也說 `com.android.test` 模組的測試碼放 `src/main`,第 8 列「測試專用模組從路徑認不出」屬實。
  - 我沒有逐字核對 build-variants 頁有沒有寫 `src/<原始碼集>/kotlin`。
- **各列網址**:我打開了 ComponentType.kt、AbstractVariantInputManager.kt、`java_testing`、`compose-screenshot-testing`、`compose-screenshot-testing-with-testsuites`、`test-suites`、`multiplatform-android-layout`、`multiplatform-discover-project`、`plugin`、`advanced-test-setup`、`test-in-android-studio`、`jvm_test_suite_plugin`、detekt 設定檔、Konsist 頁,都打得開。
- **還沒核對的列**:第 6 列(`https://developer.android.com/build/build-variants`)與 `https://developer.android.com/studio/preview/test-suites` 有打開,但 build-variants 只讀到部分內容。第 9、10、11 列是本 repo 內部連結,我不讀。

**〈名字規則〉**
- **Kotlin 預設階層**:官方 API 頁的樹是 common、native、web、apple、linux、mingw、androidNative、js、wasmJs、macos、ios、tvos、watchos,實際原始碼集都帶 `Main`/`Test` 後綴。
  - 中介原始碼集 `nativeMain`、`appleMain`、`iosMain` 對正式碼,`nativeTest`、`appleTest`、`iosTest` 對本機測試,都落在對的類別。
  - `iosX64Test`、`iosSimulatorArm64Test`、`linuxArm64Test`、`wasmJsTest` 都符合小寫開頭、英數字、`Test` 結尾。
  - 我沒有找到「以 `Main` 結尾卻不是正式碼」的官方或常見名字。
- **detekt 清單與 spec 的取捨一致**:清單含 `webTest`、`iosTest`、`androidHostTest`,不含 `androidDeviceTest`、`testFixtures`、`screenshotTest`、任何變體名,印證 spec 不逐名列舉的理由。
- **風味名撞到 `Test` 結尾**:我用搜尋工具找 `uiTest`、`e2eTest`、`internalTest`、`loadTest`、`abTest` 當風味或建置類型的公開專案,沒有結果。
  - 這個工具沒有程式碼搜尋,所以⚠ 頻率判不準,跟 spec 自己承認的一樣。
  - 官方 AGP 測試套件頁有警告 "Don't reuse built-in source set, flavor, build type, or variant names such as `main`, `androidTest`, or `debug` as a suite name.",但沒有擋 `Test` 字尾。
  - 套件名任意,正是 spec 列為認不出的 `uiTests`、`smokeTests` 這類。

**新增判法:同模組要有正式碼旁證**
- 官方 AGP 測試套件頁寫:"Test suites aren't supported in `com.android.kotlin.multiplatform.library` or `com.android.test` modules."
- 所以測試專用模組與新跨平台 Android 外掛模組不會有 `src/<套件>/` 這種自訂套件版面。這兩類本來就在 spec 的「認不出、照舊要求有家」裡,方向是多問,spec 已承認。
- 只有 commonTest 沒有 commonMain 的跨平台模組、Java 正式碼加 Kotlin 測試的模組,官方文件都沒說它們有多常見。這兩種 spec 都以「同副檔名」與「照舊要求有家」處理,方向是多要求不漏,我無法證明有害。

**語言資料夾條件**
- AGP 自訂測試套件的混合套件版面是 `src/{suiteName}/test/kotlin/`、`src/{suiteName}/androidTest/kotlin/`,多一層,spec 〈實務隱患〉已列。
- 單一來源套件是 `src/{suiteName}/kotlin/`、`java/`、`resources/`,符合。
- 官方預設版面下 Kotlin 或 Java 原始檔只放 `kotlin` 或 `java`。Gradle JVM 測試套件頁只示範 `src/integrationTest/java`;Groovy 與 Scala 資料夾 spec 已列為認不出。
- 我沒有找到會讓常見專案整批認不到的其他語言資料夾。

**方向的反例**
- Kover 預設只排除 `test`:"Code declarations from `test` source set are excluded by default.",其他要靠使用者寫 `excludedSourceSets`。這是「名字加使用者宣告」的同類做法,印證 spec 的順序,不是反例。
- 我沒有找到業界「先上線再補宣告」或「因安靜誤認出事」的公開實例,標 ⚠ 判不準。

最嚴重的 severity:minor;blocking 共 0 條。
