severity: minor

總評:出處核對下來,計劃引的外部說法幾乎都對得上。我實際打開了 Android 官方的 test-in-android-studio、advanced-test-setup、build-variants,以及 KMP 外掛頁、Kotlin 跨平台的兩頁、AGP 原始碼的 `ComponentType.kt` 與 `AbstractVariantInputManager.kt`、detekt 預設設定、Kover、Konsist、Semgrep、Gradle 文件。找到的四條都是 minor,沒有 major。

## A1 出處逐條核對

以下「讀到的原話」都是我從該頁讀到的,不是審材的引句。

- **Android 官方的變體測試資料夾,對得上。**
  - test-in-android-studio 寫「you could place some local unit tests in `$module-name/src/testMyFlavor/java/`」。
  - advanced-test-setup 寫「placed in their own source set, located at `src/androidTestVariantName`」。
  - build-variants 寫「`src/androidTestDemoDebug/`」。
  - 計劃引的 `testMyFlavor`、`androidTestVariantName` 都有出處。
- **建置外掛禁用 `test`、`androidTest` 開頭,對得上。**
  - `ComponentType.kt` 的 `UNIT_TEST_PREFIX = "test"`、`ANDROID_TEST_PREFIX = "androidTest"`、`TEST_FIXTURES_PREFIX = "testFixtures"`、`SCREENSHOT_TEST_PREFIX = "screenshotTest"`,四個常數都在。
  - `AbstractVariantInputManager.kt` 的 `checkName` 對兩個前綴各呼叫一次 `checkPrefix`,用 `name.startsWith(prefix)` 判,樣板是 `"%1$s names cannot start with '%2$s'"`。另外還禁止名字剛好叫 lint。
  - 計劃寫「建置類型與產品風味」,範圍沒有過寬。
- **KMP 預設命名,對得上。**
  - Kotlin 跨平台:「all source sets created by default have the `Main` and `Test` suffixes」。
  - KMP 新舊版面:「The new Android source set layout was introduced in Kotlin 1.8.0 and became the default in 1.9.0」。
  - 對照表是 `test` 對 `androidUnitTest`、`androidTest` 對 `androidInstrumentedTest`;舊版面是 `androidAndroidTest`。
  - 新 Android-KMP 外掛:「`androidHostTest` (`src/androidHostTest`)」「`androidDeviceTest`」。
  - 計劃引的 `androidAndroidTest`、`androidHostTest`、`androidDeviceTest` 都有出處。
- **Gradle 與截圖測試,對得上。**
  - Gradle 文件寫「A test fixture can be written in `src/testFixtures/java`」。
  - Gradle JVM Test Suite 頁的範例套件名是 `integrationTest`、`functionalTest`,提到「conventional `src/integrationTest/java`」。
  - 舊截圖外掛頁:「Modularize your tests with the new `screenshotTest` source set」,並警告該外掛不再維護。
  - 新 AGP 測試套件頁:套件名可自訂,例如 `screenshotTest`、`uiTests`、`smokeTests`;資料夾是 `src/{suiteName}/kotlin/`,參考圖放 `src/{suiteName}{Target}{Variant}/reference/`。
  - 計劃寫的 `uiTests`、`screenshotTestDefaultDemoDebug`、`screenshotTestDebug` 放參考圖,全部屬實。
- **同類工具的引述,對得上。**
  - detekt 預設設定逐個列名字,有 `androidHostTest`、`jsTest`、`webTest`、`iosTest`,沒有 `androidDeviceTest`、`testFixtures`、`screenshotTest`。
  - Kover:「Code declarations from `test` source set are excluded by default.」
  - Konsist:「The `konsistTest` source set name contains `test` (case-insensitive), so Konsist treats it as a test source set.」
  - Semgrep 預設:`test/`、`tests/`、`testsuite/`、`*_test.go`。
- **順手修的措辭,是對的。** 〈選擇點與人裁依模組換指令〉把「`kotlin.incremental=false` 每次建置都要帶」改成「用命令列帶時每次建置都要帶」。kotlinlang 頁只對 `-P` 命令列寫「The parameter should be added to each subsequent build.」,所以改得更準。

## A2 真實版面對照

| 版面 | 規則怎麼判 | 對不對 | 筆記有沒有寫 |
|---|---|---|---|
| `testFreeDebug`、`androidTestFreeDebug`、`testFixturesRelease` | 前兩個走第一條前綴規則,`testFixturesRelease` 走 `test` 加大寫開頭;其中 `androidTest` 開頭的歸裝置測試,其餘歸本機測試 | 對 | 有,預期值表 S1 逐一列出 |
| KMP 各目標 `iosTest`、`jvmTest`、`jsTest`、`wasmJsTest`、`nativeTest`、`appleTest`、`desktopTest`、`iosSimulatorArm64Test` | 都中第二條形狀,歸本機測試 | 對 | 有,S1 |
| 新 Android-KMP 的 `androidHostTest`、`androidDeviceTest` | 本機測試、裝置測試 | 對 | 有 |
| KMP 舊版面的 `androidTest` | 一律當裝置測試。官方對照表顯示舊版面 `src/androidTest/kotlin` 是本機測試、`src/androidTest/java` 是裝置測試 | 只有舊版面的 kotlin 資料夾判錯 | 有,〈不做〉與〈實務隱患〉都寫了,目前沒有閘依區別做事 |
| `androidUnitTestDebug`、`screenshotTestDebug`、`screenshotTestDefaultDemoDebug` | 認不出(None),照原本判法 | 方向是多問不少查 | 有 |
| benchmark、baselineprofile、`com.android.test` 模組 | 測試碼在 `src/main`,認成正式碼 | 漏認,方向是多問 | 有,列入「認不出來」與〈不做〉 |
| groovy、scala 資料夾 | 風險掃描那一家的提問類認不出,每支檔有家與實機驗收照舊判 | 方向是多問 | 有 |
| `res`、`assets`、`jni`、`cpp` | `_srcset_is_test_code` 回假(只認 kotlin、java 底下的 `.kt`、`.java`) | 在測試原始碼集裡,實機驗收的 `_srcset_kind` 會整個資料夾排除,正確 | 有,「不限副檔名」那一段 |
| 改過位置的原始碼資料夾 | 認不出,照原本判法 | 方向是多問;官方 build-variants 的範例就是把 `androidTest` 的根改成 `src/tests` | 有 |
| 以 `Test` 結尾的風味,如 `abTest` | 正式碼被認成本機測試 | 規則的已知盲點 | 有,〈實務隱患〉第一條,並附 REVISIT 與後一半計劃的專案宣告 |

這個版面表沒有找到筆記漏寫、會讓讀者誤信的情況。

## A3 方向結論

- **結論:對。** 在「推送前不跑 Gradle」的前提下,只看路徑名字的形狀是合理做法。
- **業界有兩種做法:**
  - 讀建置模型。Gradle Tooling API 的 `IdeaContentRoot.getTestDirectories()` 回「test source directories」,Android Lint 與 IDE 也走建置模型。這最準,但要跑 Gradle,總路線〈不做〉已經裁掉。
  - 靠名字或樣式。
    - detekt 逐個列 glob,只涵蓋幾個固定名字。
    - Konsist 用「名字含 test,不分大小寫」,比這份更寬鬆。
    - Kover 只預設排除 `test`,其餘要使用者自己寫。
    - Semgrep 只有四條固定樣式。
    - Android Lint 的測試基礎設施,Tor Norbye 說是依資料夾判,而且 `androidTest/` 一度沒被認。
  - 這份的形狀規則,比 detekt、Kover、Semgrep 的固定名單涵蓋得多,也不像 Konsist 那樣含 test 就算。
- **留一個口子:** Sonar 的 `sonar.tests` 是專案明確宣告,Maven 與 Gradle scanner 另從專案設定推導。這份計劃保留的後一半「專案宣告」就是同一條路,REVISIT 日期是 2027-01-31。
- **判不準的部分:** 只有「以 `Test` 結尾」那一半。計劃自己限制它只用於提問類、不用於風險型樣,也有撤除條件,風險已被壓住。
- 來源:
  - https://docs.gradle.org/current/javadoc/org/gradle/tooling/model/idea/IdeaContentRoot.html
  - https://docs.konsist.lemonappdev.com/advanced/isolate-konsist-tests
  - https://kotlin.github.io/kotlinx-kover/gradle-plugin/
  - https://raw.githubusercontent.com/detekt/detekt/main/detekt-core/src/main/resources/default-detekt-config.yml
  - https://docs.semgrep.dev/semgrepignore-v2-reference
  - https://groups.google.com/g/lint-dev/c/bsi5wqRvexM/m/Miia5rvBCQAJ

## 發現

### w1
severity: minor
blocking: 否
依據: rule: https://kotlinlang.org/docs/multiplatform/multiplatform-discover-project.html
引句:「小寫開頭、以 `Test` 結尾=測試原始碼集;以 `Main` 結尾=正式碼」

〈依據來源〉第四列拿 Kotlin 跨平台頁當「小寫開頭以 `Test` 結尾就是測試」的出處,但那頁只支持單向。

- 我讀到的原話:「all source sets created by default have the `Main` and `Test` suffixes」。同頁沒有講自訂原始碼集的命名慣例。
- 反向推論(凡是這個形狀都是測試或正式碼)是計劃自己的推論。
- 計劃在〈實務隱患〉第一條已誠實寫了「以 Test 結尾那一半沒有官方保證」,所以沒有誤導風險。
- 只是這一列的「依據」欄讀起來像出處支持整條規則,建議補一句「出處只支持預設原始碼集,自訂名字是推論」。
- Gradle JVM Test Suite 頁的 `integrationTest`、`functionalTest` 範例,才是自訂名字的旁證。

### w2
severity: minor
blocking: 否
依據: rule: https://developer.android.com/studio/test/advanced-test-setup
引句:「官方:測試專用模組的測試碼放 `src/main`;自訂測試套件名字任意」

官方原文比筆記寬。

- 我讀到的原話:「you can include your test code in the main or variant source set (for example, `src/main/kotlin+java` or `src/variant/kotlin+java`)」。測試專用模組的測試碼也可能在變體原始碼集。
- 後果是這類檔案同樣是「認不出,照原本判法」,方向不變,所以沒有判錯,只是筆記精度不足。
- 「自訂測試套件名字任意」另有 AGP 的 `test-suites` 頁佐證。

### w3
severity: minor
blocking: 否
依據: file: `governance/review-reports/code-原始碼集分類統一判測試/r1-pack-code.patch:22378`(repo 內 `scripts/test_lumos.py` 的 `t_android_layout_corpus`,「風險掃描」那一欄已改問 `_scan_test_path`)
引句:「是不是測試:二十七條路徑 × 七支判斷(風險掃描的測試排除樣式 `_PITFALL_DIFF_TEST_PAT`」

已完成的〈Android多模組版型語料與基線_計劃〉(status: done)正文,有幾句現在式描述已經過期。

- 這份改動只在那篇的 RETIRE-IF 後面加了一句註記。
- 過期的內容:
  - 「二十七條路徑」。語料現在是二十八條,格子總數 257(計劃〈既有測試要跟著改的〉寫的)。
  - 風險掃描那一欄不再是 `_PITFALL_DIFF_TEST_PAT`,改問 `_scan_test_path`。
  - 「各模組 `src/main` 有哪些副檔名」那句,也過期了。`_nodehome_layout` 現在記每個「正式碼名字」的原始碼集。
  - 計劃新加的第六欄「原始碼集種類」。
  - 「正式碼七支全對」那句是 2026-12-15 的探針結果,屬歷史紀錄,可以不動。
- 〈同步清單〉列這篇時只要求補 RETIRE-IF 註記,漏了這幾處。
- 讀者拿去對測試會對不上,但不影響行為。

### w4
severity: minor
blocking: 否
依據: file: `governance/review-reports/code-原始碼集分類統一判測試/r1-pack-code.patch:204`(`_e2e_default_excluded` 保留舊的「任一位置 `src/test`」比對再 `or _srcset_kind`)
引句:「正式碼裡剛好有個套件叫 `src.test` 時停在前面的 `main`」

筆記講的「認到就停」保護,對實機驗收預設排除不成立。

- `_e2e_default_excluded` 為了維持「原本的答案或新分類」的原則,保留了舊的比對:任一位置只要是 `src` 加 `test` 或 `androidTest` 就排除。
- 所以 `app/src/main/java/a/src/test/java/X.kt` 在實機驗收仍被當測試,預期值表 S5 的「第六條 全真」就是這個結果。
- 這是改動前就有的行為,真實專案裡很少見,只是 〈名字規則〉與〈gradle模組認法〉把這個保護講成共用分類的效果,卻沒說實機驗收那條路沒套到。
- 建議在〈實務隱患〉補一句,或把 S5 的「第六條 全真」旁邊註明原因是舊比對。

總結:本報告最高等級為 minor。
