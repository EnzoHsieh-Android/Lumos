severity: minor

我沒有找到會讓人照筆記做錯的 major。下面是 3 條 minor、核對過的外部來源、方向結論,和筆記對程式、筆記彼此的一致性結果。

圖譜鏡頭:派工詞尾端沒附固定席節點(「這次沒附固定席節點」),所以不逐條答圖譜規則。dispatch-lens 的 `.warming` 鎖我沒動,也沒建任何暫存檔,沒有東西要清。

## 核對過的主張(外部來源)

| # | 筆記的說法 | 我查到的原文 | 判定 |
|---|---|---|---|
| 1 | 本機測試放 `src/test`,變體放 `src/testMyFlavor` | developer.android.com/studio/test/test-in-android-studio 原文寫 `$module-name/src/testMyFlavor/java/` | 對 |
| 2 | 裝置測試變體放 `src/androidTestVariantName` | developer.android.com/studio/test/advanced-test-setup 原文寫 `src/androidTestVariantName`,例子是 `androidTestMyFlavor` | 對 |
| 3 | 建置外掛的前綴常數是 `test`、`androidTest`、`testFixtures`、`screenshotTest` | `ComponentType.kt` 的四個 `*_PREFIX`,值就是這四個字串 | 對 |
| 4 | 建置外掛禁止建置類型與產品風味名以 `test`、`androidTest` 開頭,訊息樣板是 `names cannot start with` | `AbstractVariantInputManager.kt` 的 `checkName`:`startsWith(prefix)` 加 `"%1$s names cannot start with '%2$s'"` | 對。網址指到會移動的 `studio-main` 分支,見 w1 |
| 5 | Kotlin 跨平台預設原始碼集都以 Main 或 Test 結尾 | kotlinlang.org multiplatform-discover-project:"all source sets created by default have the `Main` and `Test` suffixes"。頁面也明講自訂原始碼集不適用 | 對 |
| 6 | 新舊 Android 版面的名字對照:`androidUnitTest`、`androidInstrumentedTest`,舊版 `androidAndroidTest`;舊版 `androidTest` 指本機測試;「Kotlin 1.9 之前」 | kotlinlang.org multiplatform-android-layout 的對照表與上述一致。搜尋顯示新版面在 1.8.0 引入、1.9.0 成為預設 | 對 |
| 7 | 新 Android 跨平台外掛改叫 `androidHostTest`、`androidDeviceTest` | developer.android.com/kotlin/multiplatform/plugin 原文:`androidUnitTest` 變 `androidHostTest`,`androidInstrumentedTest` 變 `androidDeviceTest` | 對 |
| 8 | 截圖測試放 `screenshotTest`,獨立外掛已停止維護,新寫法套件名可自訂如 `uiTests` | compose-screenshot-testing 頁頂有 "no longer maintained"。with-testsuites 頁寫 `suiteName can be customized (for example, "uiTests")`,參考圖路徑是 `src/{suiteName}{Target}{Variant}/reference/`,跟〈實務隱患〉列的 `screenshotTestDefaultDemoDebug` 形狀一致 | 對 |
| 9 | Gradle 的 `testFixtures` 原始碼集;JVM 測試套件名 `integrationTest`、`functionalTest` | java_testing 頁寫 "automatically create a `testFixtures` source set"。jvm_test_suite_plugin 頁的例子用 `integrationTest`、`functionalTest`,慣用位置 `src/integrationTest/java` | 對 |
| 10 | Konsist 把名為 `konsistTest` 的原始碼集因為名字含 test(不分大小寫)當成測試 | isolate-konsist-tests 原文:"contains `test` (case-insensitive), so Konsist treats it as a test source set" | 對 |
| 11 | Kover 預設只排除 `test` 原始碼集 | kotlinx-kover 頁:"Code declarations from `test` source set are excluded by default" | 對 |
| 12 | Semgrep 內建清單只有 `test/`、`tests/`、`testsuite/`、`*_test.go` | 原文有這四條,另有 `node_modules/`、`build/` 等非測試項 | 對。舊網址已 301 轉到 docs.semgrep.dev |
| 13 | detekt 預設排除清單逐個列名字,缺 `androidDeviceTest`、`testFixtures`、`screenshotTest` 與變體名 | 現行 default-detekt-config.yml 有 `test`、`androidTest`、`commonTest`、`jvmTest`、`androidUnitTest`、`androidInstrumentedTest`、`androidHostTest`、`jsTest`、`webTest`、`iosTest`,沒有那三個與任何變體名 | 對。清單比筆記暗示的長,但「缺」的那幾項仍屬實 |
| 14 | 測試專用模組的測試碼放 `src/main` 或變體原始碼集 | advanced-test-setup 頁:`com.android.test` 模組的測試碼放 `src/main/kotlin+java` 或 `src/variant/kotlin+java` | 對 |
| 15 | 官方預設版面是 `src/<原始碼集>/java` 或 `kotlin` | 同一頁的 "kotlin+java" 記號;AGP 測試套件頁的預設路徑表也是 `kotlin/`、`java/`、`resources/`;混合套件多一層 `test/kotlin/` | 對 |

引句:「官方:本機測試在 `src/test`、可放 `src/testMyFlavor`」
引句:「Kotlin 跨平台:預設原始碼集都以 Main 或 Test 結尾」
引句:「新的 Android 跨平台外掛改名」
引句:「覆蓋率工具 Kover 預設只排除 `test` 原始碼集」
引句:「架構測試工具 Konsist 的文件舉例說名為 `konsistTest` 的原始碼集因為名字含 test(不分大小寫)被當成測試」
引句:「Semgrep 沒有忽略檔時的內建清單只有 `test/`、`tests/`、`testsuite/` 與 `*_test.go` 這幾條」

## 方向核對

用資料夾名的形狀判測試,認錯只少提問,這個做法站得住。

- 同類工具的做法落在兩端。Semgrep 與 detekt 逐個列名字,筆記實測它們漏變體名。Konsist 用「名字含 test」,比筆記的規則寬得多。Kover 只認 `test`。官方沒有「路徑形狀即測試」的保證,但給了兩個可依靠的事實:建置外掛禁止風味與建置類型用 `test`、`androidTest` 開頭,Kotlin 預設原始碼集以 `Test`、`Main` 結尾。
- 筆記把「有保證的前綴」與「慣例的字尾」分開,只讓會放鬆把關的實機驗收用前一半。這比同類工具保守。
- 官方或實證說會漏或誤判而筆記沒寫的情況:我沒有找到。筆記已列的有:字尾 `Test` 的風味(`abTest`)、自訂測試套件(`uiTests`)、`com.android.test` 模組、舊跨平台版面的 `androidTest`、AGP 新測試套件的 `{suite}{Target}{Variant}` 資料夾、非 `kotlin`、`java` 的語言資料夾。

方向:對 — 官方只保證 `test`、`androidTest` 前綴(AOSP `checkName`,以及 Android 官方的 `advanced-test-setup` 頁),字尾 `Test` 只是 Kotlin 預設慣例(kotlinlang.org 的 `multiplatform-discover-project` 頁),筆記照這個分界設計,並把認錯代價限在少提問,與 Konsist(https://docs.konsist.lemonappdev.com/advanced/isolate-konsist-tests)的寬判、detekt(https://github.com/detekt/detekt/blob/main/detekt-core/src/main/resources/default-detekt-config.yml)的列舉相比更保守、站得住。

## 筆記對程式、筆記彼此

我讀了 `scripts/lumos` 這一版的函式本體,逐句對:

- `_srcset_name_kind`、`_srcset_hit`、`_srcset_kind`、`_srcset_sure_test`、`_srcset_is_test_code` 的行為都與筆記一致:由左到右認到就停、`src` 後面至少還有兩段、`.kt`/`.java` 大小寫有別、下一段必須是 `kotlin`/`java`。
  - file: `scripts/lumos:94991-95030`
- `_SRCSET_TEST_NAME_RE` 串起來的樣式字串與筆記寫的逐字相同。
  - file: `scripts/lumos:94981-94983`
- `_scan_test_path` 的說明已寫入「選哪一種判法」的準則,以及 `_arch_alignment_hints` 為何用字面樣式。
  - file: `scripts/lumos:50230-50240`
- 九個呼叫點與筆記相符:`_scan_test_path(` 的呼叫共 9 處。直接讀 `_PITFALL_DIFF_TEST_PAT` 的恰好是四支:`_scan_test_path`、`_stack_changed_ok`、`_arch_alignment_hints`、`_arch_code_file`。
- `_e2e_default_excluded` 照筆記:舊的「任一位置的 `src/test`、`src/androidTest`」比對加 `_srcset_sure_test`。
  - file: `scripts/lumos:58145-58153`
- `_choice_is_test` 的既有條件(`Test` 結尾、`test` 開頭)加 `_srcset_name_kind`,與筆記一致。
  - file: `scripts/lumos:95460`
- `_rg_is_test_path` 認的範圍包住 `_srcset_is_test_code`,「寬判法一定也說是」這句成立。
  - file: `scripts/lumos:64939`
- 這一輪修補改的句子逐條對過,都對得上:
  - `testFixtures` 的界線句。
  - `_scan_test_path` 準則與 `abTest` 斷言。
  - S3 五筆提交那一列。
  - 同步清單的函式支數說明。
  - `abTest` 斷言已在 `scripts/test_lumos.py:22570`、`22661`。
- 內部一致:二十八條路徑、257 格、已知答錯 23 格(15+8)、「九處」「六件事」、預期值表 S5 的 28 格,都沒有矛盾。

### w1 引到會移動的分支與已搬家的網址
severity: minor
blocking: 否
引句:「建置外掛禁止建置類型與產品風味的名字以 `test`、`androidTest` 開頭」
來源:計劃筆記〈依據來源〉第二列網址 `https://android.googlesource.com/platform/tools/base/+/refs/heads/studio-main/.../AbstractVariantInputManager.kt`;Semgrep 那列網址 `https://semgrep.dev/docs/semgrepignore-v2-reference`(現在 301 轉到 `https://docs.semgrep.dev/semgrepignore-v2-reference`)。
說明:這條禁令是整個「有保證的前綴」的承重依據,但網址指向 `refs/heads/studio-main`,是會移動的分支,檔案之後可能改位置或改內容,到時讀者查不回這句。我今天(2026-12-17)查到的內容與筆記一致。建議釘一個標籤或提交編號,並補上 `ComponentType.kt` 的前綴值。不是這個做法錯,是查證性會隨時間下降。
歸因:有證據的原有漏查。這一列的網址與敘述在 b970ff0 與 fd39e07 兩版相同,我沒有在修補差異裡看到它被動過。

### w2 `gradle模組認法` 把「建置外掛保證」寫成無條件
severity: minor
blocking: 否
引句:「建置外掛保證這一半不會是產品風味或建置類型的正式碼」
來源:`docs/lumos-toolchain-knowledge/Systems/gradle模組認法.md` 的 `_srcset_sure_test` 條目。對照計劃〈依據來源〉第二列:「這條禁令不涵蓋自訂原始碼集、純 JVM 測試套件、跨平台自訂目標」。
說明:守檔筆記這句沒帶「只在 Android 模組裡」與上述三個例外,而 `_srcset_sure_test` 本身對路徑一視同仁,連非 Android 模組也會問(file: `scripts/lumos:95016`)。照這句做的人可能把這一支擴用到別的會放鬆把關的閘,以為保證到處成立。目前只有實機驗收一個呼叫點,實際風險小,所以降成 minor。建議把例外句搬進守檔筆記這一條,或加一句「保證只限 Android 模組」。
歸因:有證據的原有漏查。用 `git show` 對 b970ff0 與 fd39e07 兩版,這句都在,修補沒動它。

### w3 筆記說名字樣式「只有這一份」,程式裡其實有四條相關常數
severity: minor
blocking: 否
引句:「名字樣式本體,只有這一份」
來源:`Systems/gradle模組認法.md` 的 `_SRCSET_TEST_NAME_RE` 條目;對照 file: `scripts/lumos:94981-94985`,另有 `_SRCSET_SURE_TEST_PAT`、`_SRCSET_SURE_TEST_NAME_RE`、`_SRCSET_DEVICE_NAME_RE`、`_SRCSET_MAIN_NAME_RE`。
說明:`_SRCSET_TEST_NAME_RE` 是由 `_SRCSET_SURE_TEST_PAT` 串出來的,不是第二份獨立副本,所以「只有一份」在精神上還成立。但守檔筆記與計劃都沒提這幾條常數,尤其 `_SRCSET_SURE_TEST_NAME_RE` 是 `_srcset_sure_test` 的本體。另外驗收條款 S1 只點名 `_srcset_name_kind`、`_srcset_kind`、`_srcset_is_test_code`,沒列 `_srcset_sure_test`(它由 S3 與 `t_srcset_callers` 涵蓋)。
連帶:計劃的「白話」段說讓三道閘「改問它」,但實機驗收只問有保證的那一半(file: `scripts/lumos:58145`)。修補把〈逐個呼叫點〉改對了,這一句沒跟著改,是措辭精度問題。
歸因:有證據的原有漏查。這些句子在修補差異裡都是上下文行,兩版相同。這一輪修補新增的句子沒有因此對不上。

## 修補鏡頭小結

- 修補改過的句子(`testFixtures` 界線、準則寫入說明、`abTest` 斷言、S3 的第五筆提交、函式支數)對外部來源與程式都成立。
- 相鄰沒動的句子沒有因此矛盾,w2、w3 在修前版本就存在。
- `testFixtures` 沒有測試任務這一句與 Gradle `java-test-fixtures` 的行為相符。

相關路徑:
- `/Users/enzo/harness/lumos-toolchain-srcset/governance/review-reports/code-原始碼集分類統一判測試/r3-pack-docs.patch`
- `/Users/enzo/harness/lumos-toolchain-srcset/scripts/lumos`
