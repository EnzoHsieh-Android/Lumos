# 第二輪配對案例(待驗範圍,不是結論)

修前版本:`7d982dd642ac90f4386171251069f2d7265ba4fc`;修後(重接前):`1ea1e041d8176eb91143461e7ca70a45af1693d8`;這一輪被審的頭:`b970ff0bab0a18ee8205b600cb057e64820cc3c4`。
讀某版的檔一律 `git -C /Users/enzo/harness/lumos-toolchain-srcset show <提交>:<檔>`。

## 組 G1:實機驗收的預設排除範圍(scripts/lumos 的 `_e2e_default_excluded`)

- repair(待驗行為):Gradle 專案裡 `src/` 下一層資料夾名只是「以 Test 結尾」而不是以 `test`、`androidTest` 開頭的(例:`app/src/commonTest/kotlin/X.kt`、`app/src/iosTest/kotlin/X.kt`),改動後仍算在實機驗收範圍內(不被預設排除)。出處:計劃 `Projects/原始碼集分類統一判測試_計劃` 的條款與預期值表裡實機驗收那幾列。
- repair:以 `test`、`androidTest` 開頭的變體資料夾(例:`app/src/testDebug/java/X.kt`、`app/src/androidTestFree/kotlin/X.kt`)被預設排除。
- preserve:`app/src/test/...`、`app/src/androidTest/...` 照舊被排除;不在 `src/` 底下、只是資料夾名像測試名的檔(例:`tools/fooTest/x.kt`)照舊在範圍內;正式碼 `app/src/main/...` 照舊在範圍內。
- 既有測試入口:`t_srcset_callers`、`t_e2e*`、`t_android_layout_corpus`。

## 組 G2:改接到共用判法的各個呼叫點要有行為斷言(scripts/test_lumos.py)

- repair(待驗行為):每個改問 `_scan_test_path` 的呼叫點,把那一處改回舊判法或改成恆假時,至少有一條測試翻紅。出處:計劃的條款(各道檢查都認同一份分類)。
- preserve:刻意沒改接的幾處(計劃列的「不改」清單)行為跟改之前一樣——`t_srcset_untouched_same`;只放寬不收窄——`t_srcset_only_widens`。
- 既有測試入口:`t_srcset_callers`、`t_srcset_single_source`。

## 組 G3:筆記與計劃的說法(文件類)

- repair:計劃〈依據來源〉與相關 Systems 筆記對外部來源(Gradle、Android、Kotlin 跨平台官方文件)的引述,跟來源原文一致;實機驗收那篇的 WHY 行與程式行為一致(只認有官方保證的前綴)。
- preserve:沒被點名的筆記行沒有因修補而跟程式對不上。
- 可重放場景:拿筆記裡的每句行為敘述,對 `scripts/lumos` 這一版的函式本體核對。

## 未覆蓋範圍

- 沒有在修前版本上重跑全部 preserve 案例;修前版本的既有測試在第一輪派審前是綠的(分組跑,不是全套)。
- 效能:沒有為修補另做大輸入量測(修補沒新增掃描迴圈)。
