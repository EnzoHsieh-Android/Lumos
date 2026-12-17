# r1 收貨紀錄(原始碼集分類統一判測試)

preflight-4: ran

## 首輪前掃(2026-12-17,一席 sonnet,唯讀)

存在類與矛盾類命中直接修進計劃真檔;語意類逐條留痕如下(修改前 → 修改後)。沒有動到核心裁定的。

| 類 | 位置 | 修改前 | 修改後 |
|---|---|---|---|
| ①未定義的詞 | 〈名詞〉 | 沒解釋棧別題、情境題、決策列、角色鏡頭、架構對齊、不可逆提示、選擇點、指紋範圍、風險分級、規則包、新增告警閘、治理帳、專案宣告、三分法、第三/五/六批 | 〈名詞〉補「三分法」「這份提到的幾道閘與機制」「專案宣告」「第三批、第五批、第六批」 |
| ①定義對不上 | 〈名詞〉窄判法、寬判法 | 範圍 2 說窄判法改問共用分類,卻含被歸成寬的「算覆蓋時跳過的資料夾」 | 〈名詞〉補一句:寬的三支裡只有這一支換成共用名字規則、答案不變 |
| ②話放錯篇 | 〈筆記同步清單〉末項 | 寫「每次建置都要帶」在總路線 | 改成在選擇點與人裁那份計劃(兩處),另列一項 |
| ③條款與表打架 | S5 | 條款句寫每支判斷跟改之前答得一樣,表卻有一格改之前假、改後真 | 條款句補唯一的例外(沒有語言資料夾的路徑在實機驗收預設排除改答真) |
| ③數字 | 〈為什麼〉 | 二十條測試路徑 | 十八條(十三條本機、五條裝置) |
| ③數字 | 預期值表 S2 | 十四個原始碼集名 × 四支窄判法 | 六十格:風險掃描與測試地圖各十五、每支檔有家與實機驗收各十四、選擇點兩個 |
| ③數字 | 範圍 2、〈逐個呼叫點〉、S6 | 九處 | 十處(九處直接寫,加不可逆提示用別名的一處) |
| ③④保證不成立 | S6 第三列、〈不改的〉 | 寬判法認的包住共用分類認的 | 名字規則拿掉 `screenshotTest` 接變體那一條(查不到組名的官方原始碼,而且 `_rg_is_test_path` 不認);`_srcset_is_test_code` 的副檔名改成大小寫有別(跟 `_tg_kind` 一致);S1 兩列跟著改 |
| ④現況漏列 | 〈現況〉`_choice_is_test` 誰用 | 三個呼叫端 | 補 `_so_scan_new`、`_choice_skip_dir_ok`;〈逐個呼叫點〉與〈實務隱患〉補「skip_dirs 列了變體裝置測試資料夾會從接受變拒絕」;預期值表 S3 加一列 |
| ④現況不完整 | 〈現況〉`_nodehome_is_test` | 只寫 src/test、src/androidTest | 補名單來源、另外兩條跟 Gradle 無關的分支、漏列的呼叫端 |
| ④漏列會紅的既有測試 | 〈做法〉 | 沒提 | 新增〈既有測試要跟著改的〉:`t_android_layout_corpus`、`t_kt_situation_segments` |

前掃驗過屬實的現況宣稱:`_PITFALL_DIFF_TEST_PAT` 樣式、`_testmap_is_test`、`_e2e_default_excluded` 與它的兩個呼叫端、`_choice_is_test`、`_rg_is_test_path`、`_tg_kind`、`_choice_cov_test_srcset` 只有一個呼叫端、`_stack_changed_ok` 傳 `keep_test_ext` 的只有兩處、〈新增告警閘不變怎麼釘〉前兩組、版型語料的 27 條 × 7 支與已知答錯清單。

## 席報告收貨(2026-12-17,五席全部交回後才一次存檔)

- 五份席報告從逐字稿原樣存檔;`report-normalize` 對四席是純格式搬移(架構對齊席搬了 5 處等級行),沒改等級與引句。
- `quote-check`(對 `r1-snapshot.md`):正確性、邊界可執行、整合知識同步、架構對齊四席引句全數錨定;世界席只有網路來源、沒有引句行,不當載體。
- `refcheck`:五席引的檔與行號全部對得上(missing 0、out_of_range 0)。`seat-check`:每席各有一份派工材料在報告裡沒被點名(只觀測)。
- 共 39 條:major 6(zq1、bj1、zh1、zh2、jg3、jg4),其餘 minor;沒有 blocker。

## 編排者機械重現

| id | 重現的指令或讀的地方 | 結果 |
|---|---|---|
| zq1、zh1 | 載入主程式算 `_arch_code_file("feature/cart/src/androidTest/java/x/B.kt")`、`…/testFixtures/java/x/F.kt`;讀 `_arch_tpl_legacy_file` 與 `t_arch_template_android_legacy_modes` | HIT:現況都回真、舊檔清單靠它;照初稿改會把這兩支從清單拿掉 |
| zh2、jg4、jg1 | 讀 `_nodehome_in_stack_test_dir` 的說明文字與 [[Systems/每支檔有家]] 的兩行合約、[[Issues/各棧測試資料夾被當成要家]] 的決定 | HIT:寫明「要旁證」「不動測試地圖判定」;初稿經測試地圖放寬會繞過旁證 |
| jg3 | 讀 `_nodehome_stack_test_dirs`(從 `TEST_PROFILES` 推)與 `_TEST_INFRA_PATH_RE` 上方註解 | HIT:名單單一來源是對照表;初稿另立名字規則沒交代關係 |
| bj1、zh4 | 讀 `_is_code_file` 的三個消費者(小改動閘、風險分級判 light、推送前測試範圍) | HIT:初稿改 `_testmap_is_test` 會經 `_is_code_file` 牽動三處 |
| zq2、zh7、bj5 | 拿初稿的名字規則順序(正式碼先)與 `_CHOICE_COV_TEST_SRCSET_RE` 比 `testMain` | HIT:正規式認成測試、初稿認成正式碼 |
| zq5 | 讀初稿 S6 的守衛寫法(只查 `.search(`) | HIT:`.match` 與別名賦值不在檢查範圍 |
| bj4 | 讀 `_pitfall_diff_collect` 的回傳:`claims` 以風險型樣為主、棧別題以棧為鍵 | HIT:初稿 S3 第一列的斷言欄位帶不出檔名 |
| bj9 | 讀 `_pitfall_diff_collect`:`_stack_changed_ok(cur_file, vend_skip)` 在逐行迴圈裡 | HIT:是逐差異行呼叫;席位實測量級無虞,採信 |
| S5 表 | 載入主程式,對七條路徑算四支判斷改之前的答案;S4 各組同法 | HIT:跟計劃寫的逐格相同(只有 `src/loadTest/Runner.java` 的實機驗收那格會由假變真) |
| sj1 | 世界席附的 `AbstractVariantInputManager.kt` 片段(`checkName` 對兩個前綴各叫一次 `checkPrefix`) | 採信:範圍只涵蓋建置類型與產品風味 |

沒有重現不到的發現(`--refuted-set none`)。

## 判讀與去向(依根因分組)

G1 放寬的位置不對(zh2、jg4、jg1、jg3、bj1、zh4、bj10):
- 改形狀:測試地圖判定不動;每支檔有家改在旁證那一條放寬(名字照共用規則、正式碼原始碼集照共用規則、旁證照留);風險分級因此不受影響;對照表與名字規則的關係寫成一節並加守衛。全部折入。

G2 架構對齊的判法同時管舊檔清單(zq1、zh1):
- `_arch_code_file` 不改,列進不改清單與 S4。折入。

G3 誤認的後果、逃生口與撤除條件(bj1、bj2、bj3、bj6):
- 後果逐項列全;撤除條件換成觸發得了的;`exclude` 的代價與 `skip_dirs` 讀主線版寫明;回頭條件留 REVISIT。折入。

G4 名字規則與守衛的精度(zq2、zh7、bj5、zq3、zq5、bj11、zh10、bj4、bj8、jg2):
- 測試排在正式碼前面、正規式升共用常數;守衛改查語法樹的名字;認不出清單補齊;條款與預期值表改成寫得出紅綠的輸入;拿掉 `srcset` 參數(`_stack_changed_ok` 完全不改)。折入。

G5 筆記與落點(zh3、zh5、zh6、zh8、zh9、zh11、jg5、bj7、bj9):
- 同步清單補齊;落點留在 gradle模組認法並擴寫負責範圍(zh8 建議另開一篇,架構對齊席 jg5 判擴寫即可,採 jg5;zh8 點到的兩篇守檔筆記補進 lands_in);總路線寫明後一半涵蓋什麼;實跑改用有工具設定的副本;效能段改寫。折入。

G6 世界席(sj1、sj2、sj3、sj7 折入;sj4、sj5、sj6 放行):
- sj1 措辭收窄、sj2 補新寫法出處與認不到的名字、sj3 標類推、sj7 寫進依據來源。
- sj4、sj5、sj6 是席位查完「沒有發現問題」的確認紀錄,沒有要改的地方,放行。

放行(附理由):
- zq4:頂層資料夾就叫 `src` 加模組名像測試名、以及風味正式碼裡有 `src.test` 套件又帶語言資料夾,兩種形狀都沒在公開專案看過;要擋得住得讀建置檔,超出這一半「只看路徑」的範圍。已記進〈實務隱患〉。
- sj4、sj5、sj6:確認性質,無需改動。

## 先查世界

PRIOR-ART: G1 — 查「靜態分析工具怎麼分測試與正式碼」。detekt 用逐個列名的排除清單(會漏新名字,2026-12-17 抓到的版本缺 `androidDeviceTest`、`testFixtures`、`screenshotTest`);Konsist 用「名字含 test」(更寬、會誤認);Sonar 讀建置模型、認不出時要使用者手寫。採用:名字形狀加旁證(手上有整棵樹的地方用同模組正式碼當旁證,只有路徑的地方用語言資料夾當旁證);不採讀建置模型(零依賴、不跑 Gradle)。來源:https://github.com/detekt/detekt/blob/main/detekt-core/src/main/resources/default-detekt-config.yml ;https://docs.konsist.lemonappdev.com/advanced/isolate-konsist-tests
方向:對 — 世界席獨立查的結論(名字形狀、宣告留後續,跟同類工具一致);這一組不是連兩輪出現,方向行照世界席原文記。
PRIOR-ART: G2 — 不需要外部做法:是本 repo 既有條款(舊檔清單含測試原始碼集)的相容問題,照既有條款不動。查的是 [[Projects/Android目標架構開關與舊檔畢業_計劃]] 條款 S3 與它的代碼審第一輪決定。
PRIOR-ART: G3 — 查 Android 建置外掛對名字的限制:`checkName` 只禁建置類型與產品風味以 `test`、`androidTest` 開頭,不禁字尾。所以「以 Test 結尾」沒有官方保證,只能照實列後果、留專案宣告。來源:https://android.googlesource.com/platform/tools/base/+/refs/heads/studio-main/build-system/gradle-core/src/main/java/com/android/build/gradle/internal/variant/AbstractVariantInputManager.kt
PRIOR-ART: G4 — 查測試原始碼集的官方命名:Kotlin 跨平台預設以 Main 或 Test 結尾;Gradle 測試套件名任意。採用既有正規式(已在選擇點覆蓋用了一段時間),不另寫第二套。來源:https://kotlinlang.org/docs/multiplatform/multiplatform-discover-project.html ;https://docs.gradle.org/current/userguide/jvm_test_suite_plugin.html
PRIOR-ART: G6 — 截圖測試新寫法(測試套件,名字可自訂)。採用:補出處、把官方範例名 `uiTests` 列進認不出清單。來源:https://developer.android.com/studio/preview/compose-screenshot-testing-with-testsuites ;https://developer.android.com/studio/preview/test-suites
G5 是筆記同步,不涉及外部做法。
