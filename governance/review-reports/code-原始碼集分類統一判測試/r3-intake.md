# 第三輪收貨紀錄(2026-12-17)

preflight-4: ran

被審版本:頭 `fd39e07f983942631b26c702291966dc14abefa5`,基底 `19c545887f0d67e6e793a7fefa785d1c3455d9f1`;整份快照 `r3-snapshot.patch`(3160 行,排除卷證資料夾)。拆兩包:程式(`r3-pack-code.patch`,1113 行)給正確性與架構對齊,筆記(`r3-pack-docs.patch`,1093 行)給世界。三席都是沒看過前兩輪的新代理,不給前兩輪的席報告與收貨紀錄。

修補鏡頭的兩端與歸因界線在 `r3-repair-binding.json`;配對案例在 `r3-behavior-cases.md`。修前 `b970ff0bab0a18ee8205b600cb057e64820cc3c4`,修後(壓提交前)`d65d352c7a6644c6cd7c4e9c665f526c7fc23635`,樹與被審的頭相同。

這一輪是分級上限的最後一輪,而且是判定輪:第二輪記帳時把各席的審材填成各自那一包,同輪指紋分裂(見 `r2-記帳更正.md`),所以這一輪三席記帳一律填整份快照。

## 派工前的機械檢查

- 新增告警(`lint-new`):乾淨。
- 回頭重讀(第二輪折入後):八篇守檔筆記全部沒有失效的行;`reread-check --gate` 過。
- 第二輪修正關卡在壓提交後的版本重跑:全部通過(修正前 b970ff0b → 修正後 fd39e07f)。殺傷力配方 `259cf76bb8ae` 在第二輪折入後重跑:killed。
- 圖譜鏡頭:「這次新增的殘留」那一段照舊算不出來(鏡頭逾時的老問題);正確性席與世界席的派工沒附到固定席節點與角色卡內容,席位在報告裡照實寫了。

## 機械收貨

- 三份席報告從子代理逐字稿原樣存檔。
- `report-normalize`:三份都已是正規格式,沒改。
- `quote-check`:正確性 5 句、架構對齊 8 句對程式那一包全數錨定;世界 3 句對筆記那一包全數錨定。
- `refcheck`:三份引的檔與行號都存在。

## 機械重現

| id | 怎麼重現 | 結果 |
|---|---|---|
| z1 | 載入被審版本的主程式,問 `_nodehome_is_test("app/src/abTest/kotlin/a/Pay.kt", 版面=[它, "app/src/main/kotlin/a/A.kt"])`;另問 `svc/src/integrationTest/java/a/IT.java` 配 `svc/src/main/java/a/S.java` | HIT:兩條都回真(免家)。席位量到的現象屬實 |
| j1 | 問 `_arch_code_file("shared/src/commonTest/kotlin/a/CTest.kt")` 與 `_scan_test_path` 同一條路徑 | HIT:前者回真(當程式檔拿去對照)、後者也回真(提問類當測試);說明裡「只看檔名、不看路徑」那句對不上——入口吃的是整條路徑 |
| j2 | 讀 `_choice_is_test` 本體 | HIT:原本的行內條件與新加的共用規則並存 |
| j3 | 讀 `_srcset_scan_results` | HIT:快取字典邊建邊填,最後一步丟例外時字典裡留著前面幾格 |
| w1 | 在計劃〈依據來源〉搜 `studio-main` 與 `semgrep.dev/docs` | HIT:兩條建置外掛原始碼網址指向分支;Semgrep 那條是搬家前的網址 |
| w2 | 讀 `Systems/gradle模組認法` 的 `_srcset_sure_test` 條目 | HIT:沒寫「只限 Android 模組」與三種不涵蓋的情況 |
| w3 | 在同一篇搜「只有這一份」;讀計劃「白話」段與 S1 | HIT:三處都如席位所述 |

## 判讀:觀察與判準分開

z1 觀察對、判準也對:每支檔有家提交前會擋人,不屬於「認錯只少提問」。席位建議「換成只認有保證的前綴」——這一半我沒有照收:那樣跨平台模組的 `commonTest` 又會被要求有家,等於撤掉這份計劃對每支檔有家的整個目的。自己重想的判準是「以 `Test` 結尾的名字要有另一個結構上的旁證」:跨平台模組的測試原始碼集名一定配著同前綴的正式碼原始碼集(`commonTest` 配 `commonMain`),而只套 Android 外掛的模組裡正式碼只在 `src/main`,產品風味的資料夾不會帶出 `xxxMain`。所以拿「同模組有名字不是 `main` 的正式碼原始碼集、而且含同副檔名的檔」當旁證。

j1 觀察對(說明那句錯)。席位另一半判準是「架構對齊應該跟著問共用規則」——沒有照收:`_arch_code_file` 同時是舊檔清單的判法,那邊的條款明訂清單含 `androidTest`、`testFixtures` 的檔,改它會動到另一份合約;而且認錯方向是多問不少查。處置是把說明改成真正的理由,並把「同一支檔在提問類算測試、在架構對齊算程式檔」寫明是刻意的、留給後一半。

j3 第二輪同一條裡提過、當時以「第一支測試已經紅了、不會漏報」放行;這一輪席位指出下一支測試會拿半份字典當完整結果、紅的原因會誤導。成本很低,這輪改掉。

## 分組(依根因)

- G1(判法強度:以 `Test` 結尾沒有官方保證,哪一處該用哪一種判法):z1、j1。同一個根因連三輪出現(第一輪實機驗收、第二輪提問類的準則、這一輪每支檔有家與架構對齊的說明)。
- G2(測試輔助的寫法):j3。
- G3(筆記的出處與措辭精度):w1、w2、w3。
- 不成組:j2(選擇點原本就有的寬條件)。

### 出處清單(動手前列)

- G1:`_nodehome_in_stack_test_dir`、`_nodehome_layout`(主程式);`_nodehome_layout` 的全部呼叫端(每支檔有家、路由證據、重讀筆記補測試檔、存量漂移的測試語料、選擇點——都只把結果原樣傳給 `_nodehome_is_test`,沒有人自己拆格子,所以多回一格不用逐處改;只給兩格的舊形狀照吃);`_scan_test_path` 的說明;`t_srcset_callers` 每支檔有家那一組、`t_android_layout_corpus` 的已知答錯清單;計劃〈名字規則〉兩種旁證、〈逐個呼叫點〉那一列、驗收條款 S3、預期值表、〈實務隱患〉;`Systems/gradle模組認法`(兩種旁證、會認錯的清單)、`Systems/每支檔有家`(測試資料夾豁免那一行)、`Issues/各棧測試資料夾被當成要家`(兩處註記)。這一組用 grep 掃過名字規則的全部呼叫點(`_srcset_name_kind`、`_SRCSET_TEST_NAME_RE`、`_srcset_kind`、`_srcset_is_test_code`、`_srcset_sure_test`),其餘「會擋人」的有:實機驗收預設排除(第一輪已收窄);選擇點的略過資料夾設定檢查(名字被認成測試時整份設定不採用,是從嚴方向);算覆蓋時跳過測試資料夾(同一條正規式,改之前就是這個範圍);選擇點挑行(`_choice_is_test`:認成測試的檔不挑行、推送前就不會因它擋——但「以 `Test` 結尾就算」是它改之前就有的行內條件,這份沒有放寬它對這類名字的答案,也沒收窄;就是放行的 j2,準則裡點名留給後一半)。這份改動新放寬、又會擋人的,只有實機驗收與每支檔有家兩處,兩處現在都不只憑以 `Test` 結尾。版面資訊的使用端另用 grep 確認:除了 `_nodehome_in_stack_test_dir` 沒有人取它的格子。
- G2:`_srcset_scan_results`。
- G3:計劃〈依據來源〉三列、「白話」段、〈範圍〉第 5 項;`Systems/gradle模組認法` 的 `_SRCSET_TEST_NAME_RE` 與 `_srcset_sure_test` 兩個條目。

## 先查世界

PRIOR-ART:G1 — 怎麼分辨「名字像測試的正式碼」。業界的正解是讀建置模型:SonarSource 社群討論 Gradle 測試套件支援時,主張不要把「`main` 以外的原始碼集都當測試」,改讀建置宣告的測試套件加 `testFixtures`;Gradle 論壇的同題討論同一個結論(資料夾名不代表角色,宣告才是)。我們是推送前只看路徑的工具,不跑建置,拿不到宣告;所以採次一級的結構訊號——Kotlin 跨平台外掛一定建 `commonMain`、`commonTest`,每個目標各一對 `xxxMain`、`xxxTest`(官方專案結構頁),測試名配著同模組的 `xxxMain` 出現;只套 Android 外掛的模組沒有 `xxxMain`。不採逐個列名(detekt 的做法,自訂目標名會漏)、不採「名字含 test」(Konsist,比現在還寬)。讓專案自己宣告例外留給總路線後一半。來源:https://community.sonarsource.com/t/support-for-gradle-testing-suites/182876 ;https://discuss.gradle.org/t/determining-if-a-compile-task-and-or-source-set-is-for-test/33263 ;https://kotlinlang.org/docs/multiplatform-discover-project.html ;https://kotlinlang.org/docs/multiplatform-android-layout.html ;https://developer.android.com/studio/test/advanced-test-setup
方向:對 — 同一個根因連三輪出現、這一輪有重大,所以查了方向。世界上的做法分兩層:能跑建置的讀宣告(Sonar、IDE),不能跑的看路徑(Semgrep、detekt、Konsist、Kover)。我們屬於後者,而且比同類保守(把有保證的前綴與只是慣例的字尾分開)。這一輪世界席獨立核對也給「方向:對」。要換的不是方向而是修法的形狀:前兩輪逐處收窄,這一輪改成一條準則「會擋人的判定不能只憑以 Test 結尾」並把剩下的呼叫點掃完(見出處清單),每支檔有家用結構旁證而不是再加名字表。來源:https://community.sonarsource.com/t/support-for-gradle-testing-suites/182876 ;https://kotlinlang.org/docs/multiplatform-discover-project.html ;https://docs.konsist.lemonappdev.com/advanced/isolate-konsist-tests ;https://github.com/detekt/detekt/blob/main/detekt-core/src/main/resources/default-detekt-config.yml
PRIOR-ART:G2 — 快取「全部建完才發布」是一般做法(先建到區域變數、成功才指派);沒有另外查外部。
PRIOR-ART:G3 — 引用原始碼的慣例是釘標籤或提交編號。這兩條網址的檔在建置外掛的主分支上,沒有查到對應的穩定標籤網址,所以改成註明分支會移動與查證日期;Semgrep 的網址換成轉址後的 https://docs.semgrep.dev/semgrepignore-v2-reference 。

## 處置

| id | 席 | 原報 | 處置 | 說明 |
|---|---|---|---|---|
| z1 | 正確性-sonnet | major | 折入 | 每支檔有家對只是以 `Test` 結尾的名字,另要名字不是 `main` 的正式碼原始碼集含同副檔名的檔;版面資訊多回第三格 |
| j1 | 架構對齊-sonnet | major | 折入 | `_scan_test_path` 的說明改成真正的理由(刻意不跟、代價是多問、留後一半),準則末段改寫 |
| j2 | 架構對齊-sonnet | minor | 放行 | 那幾個行內條件是改之前就有的寬判法,這份計劃的條款是「只放寬不收窄」;要不要把選擇點等三支寬判法併進共用分類已列在總路線後一半(第二輪同一條同樣處置) |
| j3 | 架構對齊-sonnet | minor | 折入 | 快取改成全部建完才放入 |
| w1 | 世界-sonnet | minor | 折入 | 兩條網址註明分支會移動與查證日期;Semgrep 網址換新 |
| w2 | 世界-sonnet | minor | 折入 | 守檔筆記那一條補上「只限 Android 模組」與三種不涵蓋的情況 |
| w3 | 世界-sonnet | minor | 折入 | 守檔筆記寫明幾條常數各是什麼;計劃「白話」段與〈範圍〉第 5 項改成現況;S1 不加列(理由寫進計劃〈實作紀錄〉) |

## 歸因(哪些是第二輪修補造成的)

| id | 席位寫的 | 核對 | 進不進回歸清單 |
|---|---|---|---|
| z1 | 原有漏查 | 席位三版實跑:修後真、修前真、基底假;第二輪修補沒碰這支函式 | 不進 |
| j1 | 修復回歸(只限那句說明) | 那句說明是第二輪修補新增的(`r3-repair-code.patch` 裡是新增行);行為本身兩版相同 | 進 |
| j2 | 原有漏查 | 第二輪修補沒碰 `_choice_is_test` | 不進 |
| j3 | 未判定 | 自己核對:邊建邊填的寫法在第一輪被審版本就有(`r1-snapshot.patch` 的新增行),引句那一行是第一輪修補加的(`r2-repair-code.patch` 的新增行);第二輪修補(`r3-repair-code.patch`)裡這幾行都是上下文行 | 不進(不是上一輪修補造成的) |
| w1 | 原有漏查 | 兩版逐字相同 | 不進 |
| w2 | 原有漏查 | 兩版逐字相同 | 不進 |
| w3 | 原有漏查 | 兩版逐字相同 | 不進 |

三問裡沒判定的:架構對齊席對 j3 沒有在兩個版本各跑一次,歸因由編排者照三份修補差異核對(上表)。

## 改壞驗證(這一輪折入之後)

新斷言在改之前先跑:3 條紅(`abTest` 要家、`integrationTest` 要家、兩格版面)。折入後 `t_srcset_callers` 80 條全綠。

把新判斷逐道改壞,各跑一次 `t_srcset_callers`(每次清掉位元組碼快取;跑完還原,主程式指紋與折入版一致):

| 改壞法 | 結果 |
|---|---|
| 拿掉「`test`、`androidTest` 開頭」那一半 | 3 紅(`androidTestDemo` 不要求語言資料夾、`testDebug` 只要 `src/main`、兩格版面) |
| 拿掉跨平台旁證那一半 | 2 紅(`commonTest` 配 `commonMain`、`androidUnitTest` 配 `commonMain`) |
| 第三格連 `main` 也記 | 3 紅(`abTest` 要家、`integrationTest` 要家、跨平台那份只有別種副檔名) |
| 一律認(回到修前) | 4 紅 |
| 兩格的舊版面當成有第三格 | 1 紅(兩格版面) |
| 跨平台旁證不比副檔名 | 1 紅——第一次在副本上試時這一道照綠,補了「同模組 `src/main` 有同副檔名、跨平台正式碼只有別種副檔名」那條斷言之後才紅 |

折入後的相關子集:`t_srcset` 142/0、`t_android_layout_corpus` 3/0(已知答錯清單多 `screenshotTest`、`sharedTest` 兩格)、`t_nodehome` 705/0、`t_choice_cov` 154/0、`t_choice_skip` 5/0、`t_choice_points_scan` 19/0、`t_cs_choice_scan_scope` 23/0、`t_drift` 873/0、`t_e2e` 54/0、`t_arch_template` 1487/0、`t_reread` 482/0。
