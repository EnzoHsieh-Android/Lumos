severity: minor

我對外查了原文、對了 `scripts/lumos` 的函式本體,沒發現 major。四條 minor 的內容、引句與歸因在後面。

## 核對過的主張(外部來源)

| 主張 | 出處 | 結果 |
|---|---|---|
| 建置外掛前綴常數:`test`、`androidTest`、`testFixtures`、`screenshotTest` | https://android.googlesource.com/platform/tools/base/+/refs/heads/studio-main/build-system/builder/src/main/java/com/android/builder/core/ComponentType.kt | 對得上。網址現在打得開,四個前綴常數逐一在檔裡。 |
| `checkName` 對兩個前綴各叫一次 `checkPrefix`,訊息樣板 `names cannot start with` | https://android.googlesource.com/platform/tools/base/+/refs/heads/studio-main/build-system/gradle-core/src/main/java/com/android/build/gradle/internal/variant/AbstractVariantInputManager.kt | 對得上。網址打得開,程式片段吻合。同一支函式只另外禁 `lint` 這個名字,**不禁 `Main` 結尾**(見 w3)。 |
| Semgrep 沒有忽略檔時的內建清單只有 `test/`、`tests/`、`testsuite/`、`*_test.go` | https://docs.semgrep.dev/semgrepignore-v2-reference | 對得上。新網址打得開,清單逐條吻合。 |
| 本機測試 `src/test`、變體 `src/testMyFlavor`;裝置測試 `src/androidTest` | https://developer.android.com/studio/test/test-in-android-studio | 對得上。頁面原文是 `src/testMyFlavor/java/`。 |
| Kotlin 跨平台預設原始碼集一律以 `Main`、`Test` 結尾 | https://kotlinlang.org/docs/multiplatform/multiplatform-discover-project.html | 對得上。原文:「all source sets created by default have the `Main` and `Test` suffixes」。 |
| `commonTest` 配 `commonMain` | 同上 | 對得上。原文:「`commonTest` is a counterpart for `commonMain`」。 |
| 每個目標各一對(`jvmMain` 配 `jvmTest`) | 同上 | 官方只明寫平台 `Main` 與 `commonTest`,「每個目標各一對」是從「預設都有 Main 與 Test 後綴」推出來的,沒有逐字明寫。 |
| 跨平台自訂測試套件(`integrationTest` 之類)與 `xxxMain` 的關係 | 同上 | 查不到。這頁沒講自訂編譯或自訂命名。 |
| 舊版面 `androidTest` 指本機測試;新版面 `androidUnitTest`、`androidInstrumentedTest`;Kotlin 1.9 起預設 | https://kotlinlang.org/docs/multiplatform/multiplatform-android-layout.html | 對得上,原文與計劃的說法一致。 |
| `androidHostTest`、`androidDeviceTest`;新外掛是單一變體、不支援產品風味與建置類型 | https://developer.android.com/kotlin/multiplatform/plugin | 對得上。這條也有用:新外掛的模組裡不可能出現 `abTest` 風味。 |
| 截圖測試可自訂套件名(`uiTests`、`smokeTests`)、變體資料夾 `src/{suite}{Target}{Variant}` | https://developer.android.com/studio/preview/compose-screenshot-testing-with-testsuites | 對得上。計劃的 `uiTests`、`screenshotTestDefaultDemoDebug` 都在原文裡。 |
| JVM 測試套件預設在 `src/integrationTest/java`,範例名 `integrationTest`、`functionalTest` | https://docs.gradle.org/current/userguide/jvm_test_suite_plugin.html | 對得上。套件名由使用者自取,頁面沒有明講「任意」,計劃寫「任意」是合理推論。 |
| detekt 預設清單缺 `androidDeviceTest`、`testFixtures`、`screenshotTest` | https://github.com/detekt/detekt/blob/main/detekt-core/src/main/resources/default-detekt-config.yml | 對得上。清單有 `androidHostTest`,但沒有那三個。 |
| Konsist 名稱含 test(不分大小寫)就當測試原始碼集 | https://docs.konsist.lemonappdev.com/advanced/isolate-konsist-tests | 對得上。 |
| Kover 預設只排除 `test` 原始碼集 | https://kotlin.github.io/kotlinx-kover/gradle-plugin/ | 對得上。 |
| 「這條禁令不涵蓋自訂原始碼集、純 JVM 測試套件、跨平台自訂目標」 | 同上 `AbstractVariantInputManager.kt` | 對得上。這個檢查只在 Android 外掛的建置類型與產品風味註冊時跑。 |

被審材料裡我另外錨定的兩句原文:

引句:「`_srcset_sure_test`:同一個走法,但只在第一個認得的名字是 `test` 或 `androidTest` 開頭」
引句:「函式本身不看模組種類、對每條路徑都答」

這兩句跟 `scripts/lumos` 的 `_srcset_sure_test` 本體一致。

**官方有沒有跨平台模組有 `xxxTest` 卻沒有任何 `xxxMain` 含檔的常見情況:** 官方沒有明講。實務上可預期的有三種:只有 `commonTest` 的測試輔助模組、Kotlin/JVM 單平台模組用自訂測試套件(`integrationTest`、`functionalTest`)、`com.android.test` 模組。三種照新規則都會被要求有守檔筆記(過嚴)。筆記只舉了其中一部分,見 w2。

## 方向核對

- **只看路徑的同類工具**
  - Semgrep 只認固定幾個資料夾名。
  - detekt 預設逐個列名字,漏掉 `androidDeviceTest`、`testFixtures`、`screenshotTest` 與所有變體名。
  - Kover 預設只排除 `test`。
  - Konsist 是「名字含 test」,比這份改動更寬、誤判面更大。
  這些工具都用名字啟發式,沒有一個能從路徑上證明某個資料夾是測試。
- **讀建置宣告的工具**
  - SonarQube 的 Gradle 掃描器靠建置宣告取 `sonar.tests`,預設只用一個變體(預設 debug)。
  - 這條路在推送前不跑建置的限制下走不通,計劃〈不做〉已裁定不採。
- 這份改動把有官方保證的前綴和只是慣例的字尾分開,會擋人的判定再要結構旁證。這比同類工具更保守,也把已知誤判寫進了〈實務隱患〉與 REVISIT。我沒找到官方或實證說這條路會漏、而筆記沒寫的情況。唯一沒寫透的殘留是 w3。

方向:對 — 路徑形狀加有保證的前綴,與 detekt、Konsist、Kover 等只看路徑的工具同類,會擋人的判定另要結構旁證,比它們更保守;依據 https://github.com/detekt/detekt/blob/main/detekt-core/src/main/resources/default-detekt-config.yml 與 https://docs.konsist.lemonappdev.com/advanced/isolate-konsist-tests ,讀建置宣告那條路對照 https://docs.sonarsource.com/sonarqube-server/analyzing-source-code/scanners/sonarscanner-for-gradle

## 筆記對程式、筆記彼此

筆記描述程式行為的句子,我對了這幾支函式本體,都吻合:

- `_SRCSET_*` 常數與 `_srcset_name_kind`
- `_srcset_hit`
- `_srcset_kind`
- `_srcset_sure_test`
- `_srcset_is_test_code`
- `_nodehome_layout`:第三格 `kmp_exts` 記的是「名字回正式碼、且不等於 `main`」的原始碼集,即任何 `[a-z]\w*Main`。
- `_nodehome_in_stack_test_dir`:前綴那一半用 `_SRCSET_SURE_TEST_NAME_RE.fullmatch`,否則要第三格有同副檔名。

數字也對得上:語料 28 條、格子 257、已知答錯清單 15+8+2=25(「二十三變二十五」)。三篇被改的筆記(`Systems/gradle模組認法`、`Systems/每支檔有家`、`Issues/各棧測試資料夾被當成要家`)彼此一致。

### w1 驗收條款 S2 的數字跟預期值表、實作紀錄對不上
severity: minor
blocking: 否
引句:「那張表答錯的格子 應 正好是測試地圖那一欄的十五格,新增的」
來源:
- 計劃〈驗收條款〉S2 寫「正好是測試地圖那一欄的十五格」。
- 同一份〈預期值表〉的 S2 列與〈既有測試要跟著改的〉寫的是三欄共二十五格(15+8+2)。
- 程式:`scripts/lumos` 的已知答錯清單沒有被這個條款字面約束,所以測試是綠的。

說明:S2 條款綁的就是 `t_android_layout_corpus`,字面跟它自己的預期值不一致,讀條款的人會得到錯的清單。
歸因:有證據的原有漏查。
- 修前 `fd39e07f`:條款寫十五格,表寫二十三格。
- 修後 `f6bfb1d7`:條款仍寫十五格,表改成二十五格。
- 這一輪只改了表,沒回頭改條款。

### w2 過嚴清單只舉了三個例子,實際範圍更廣
severity: minor
blocking: 否
引句:「代價是過嚴那一面:只套 Android 外掛的模組裡的」
來源:計劃〈做法〉「兩種旁證」,以及 `Systems/gradle模組認法` 的同一段。程式 `scripts/lumos:60780`,條件是前綴那一半,或第三格有同副檔名。
說明:
- 以 `Test` 結尾而沒有 `xxxMain` 含同副檔名檔的情況不只 `screenshotTest`、`sharedTest`、`integrationTest`。
- 還包括 Gradle 自訂 JVM 測試套件(官方範例 `functionalTest`,見 https://docs.gradle.org/current/userguide/jvm_test_suite_plugin.html)、只有 `commonTest` 的跨平台測試輔助模組、Android 自訂套件 `smokeTest`。
- 這些都會被要求有守檔筆記。逃生口 `node_home.ignore` 有寫,但「純 JVM 模組」被限縮成只舉 `integrationTest`,讀者會以為其他名字沒事。

歸因:有證據的修復回歸。
- 修前 `fd39e07f`:旁證是同模組任一個正式碼原始碼集,這類檔(有 `src/main` 同副檔名時)不要家,也就沒有這個過嚴面可寫。
- 修後 `f6bfb1d7`:改成要非 `main` 的正式碼原始碼集,新增這個過嚴面,但只舉三例。

### w3 風味名取成 `xxxMain` 的殘留沒寫
severity: minor
blocking: 否
引句:「還會認錯的只剩:同一個模組既有 `commonMain` 這類正式碼原始碼集、又有這種風味名。」
來源:
- AGP `AbstractVariantInputManager.checkName` 只禁 `test`、`androidTest` 前綴與 `lint`,不禁 `Main` 結尾(見上方核對表)。
- 程式 `scripts/lumos:60733-60736`:第三格記的是任何回「正式碼」的非 `main` 名字,也就是任何 `[a-z]\w*Main`。

說明:
- 筆記斷言「只套 Android 外掛的模組,正式碼只在 `src/main`,不會帶出 xxxMain」。
- 但合法的產品風味可以叫 `fooMain`,建置類型與風味目前沒有任何規則禁止這個字尾,此時 `src/fooMain/kotlin` 會被記進第三格,同模組的 `abTest` 因此免家。
- 這只是命名巧合的極少數情況,不必改程式,但「只剩」這個詞過頭了,應補一句。
- 新的 Android-KMP 外掛(`com.android.kotlin.multiplatform.library`)是單一變體、沒有風味,不受影響;舊的 `com.android.library` 加跨平台仍受影響。

歸因:有證據的修復回歸。
- 修前 `fd39e07f`:`abTest` 配 `src/main` 即免家,是已寫明的已知代價。
- 修後 `f6bfb1d7`:改寫成「只剩 commonMain 這類」,這一句是新斷言。

### w4 〈依據來源〉有一列沒跟著第三輪收窄改
severity: minor
blocking: 否
引句:「每支檔有家:旁證照留、只放寬名字與正式碼原始碼集」
來源:
- 計劃〈依據來源〉倒數第三列。
- 同份計劃〈做法〉與程式 `scripts/lumos:60749-60753` 已是「以 `Test` 結尾那一半收窄、要非 `main` 的正式碼原始碼集」。

說明:
- 該列的機制欄與出處欄仍只說「放寬」。
- 收窄(abTest 免家的反例)的依據,只在〈實作紀錄〉的敘述裡有,依據來源表沒對應列。
- 依據來源表是計劃規定要補的機制出處,這一列現在讀起來跟實際行為方向相反。

歸因:有證據的修復回歸。
- 這一列在修補差異裡完全沒動,是未更新的相鄰句。
- 修前 `fd39e07f`:說法與行為一致(只放寬)。
- 修後 `f6bfb1d7`:行為改成部分收窄,這一列沒跟上。

## 修補鏡頭小結

① 修補改過的句子對外部來源與程式成不成立?
- 三條改過的網址(兩條建置外掛原始碼、一條 Semgrep 文件)都打得開,內容對得上。
- `_srcset_sure_test` 的保證只限 Android 模組、不涵蓋自訂原始碼集等三種情況,對外部原文與程式本體都成立。
- 「以 `Test` 結尾那一半要非 `main` 的正式碼原始碼集」的描述與程式一致。
- 唯一過頭的是「只剩 commonMain 這類」,見 w3。

② 沒被改到的相鄰句子有沒有因此對不上?
- 有兩處:S2 驗收條款的十五格(w1)、〈依據來源〉那一列(w4)。
- 另外「過嚴」只舉三例(w2)是新增面的範圍寫窄。

③ 新發現的句子在修前、修後各是什麼?
- w1:修前條款十五格、表二十三格;修後條款仍十五格、表二十五格(原有漏查)。
- w2:修前沒有這個過嚴面;修後新增三例(修復回歸)。
- w3:修前 abTest 配 `src/main` 免家,是已寫明的代價;修後寫成「只剩 commonMain 這類」(修復回歸)。
- w4:修前一致;修後該列未改,與新行為方向相反(修復回歸)。

相關路徑:
- `/Users/enzo/harness/lumos-toolchain-srcset/scripts/lumos`(`_srcset_*` 約 95000–95051 行,`_nodehome_layout` 60717,`_nodehome_in_stack_test_dir` 60740)
- `/Users/enzo/harness/lumos-toolchain-srcset/governance/review-reports/code-原始碼集分類統一判測試/r4-pack-docs.patch`
- `/Users/enzo/harness/lumos-toolchain-srcset/governance/review-reports/code-原始碼集分類統一判測試/r4-repair-docs.patch`
