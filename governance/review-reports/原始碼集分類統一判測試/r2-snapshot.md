---
type: project
status: doing
created: 2026-12-17
updated: 2026-12-17
tags:
  - type/project
  - status/doing
  - scope/guards-gates
lands_in:
  - Systems/gradle模組認法
  - Systems/pitfalls-code-loop
  - Systems/每支檔有家
  - Systems/android-e2e-acceptance
  - Systems/規格閘
  - Systems/doctor-irreversible-hint
  - Systems/棧別提問表態閘
related:
  - "[[Projects/Android多模組支援總路線_計劃]]"
  - "[[Projects/Android多模組版型語料與基線_計劃]]"
---
# 原始碼集分類統一判測試_計劃

白話:工具裡有很多道檢查要先回答「這支檔是不是測試碼」,但各寫各的:有的只認 `src/test`,有的連 `src/androidTest` 都不認,有的認得跨平台與變體的測試資料夾。多模組、有產品風味或跨平台的 Android 專案因此被同一支檔問出不同答案:該跳過的測試被拿去問風險題、要求寫筆記、要求重跑實機。這份計劃加一支只看路徑的共用分類(回正式碼、本機測試、裝置測試),讓答得太窄的三道(風險掃描那一家、每支檔有家、實機驗收預設排除)與選擇點改問它。這是 [[Projects/Android多模組支援總路線_計劃]] 第二批的前一半;後一半(測試地圖、規則包的檔案樣式、讓專案宣告例外)另開計劃。

## 名詞

- **原始碼集**:Gradle 專案裡 `src/` 底下第一層的資料夾(`main`、`test`、`androidTest`、`commonTest`、`testDebug`…),名字決定裡面的碼是正式碼還是哪一種測試。
- **本機測試、裝置測試**:本機測試在開發機的 JVM 上跑(`src/test`);裝置測試要實機或模擬器(`src/androidTest`)。
- **變體**:建置類型(debug、release)與產品風味(demo、prod)的組合;各自可以有自己的原始碼集,名字是基本名後面接首字大寫的變體名(`testDemoDebug`、`androidTestDemo`)。
- **窄判法、寬判法**:現有判法裡,只認少數固定資料夾名的叫窄(風險掃描那一家、測試地圖、每支檔有家、實機驗收預設排除);照名字形狀認的叫寬(測試防竄改、Room 守衛、選擇點算覆蓋時跳過的資料夾)。選擇點挑行的那支介於中間。這份改的是窄的三支(測試地圖不動)與中間那支;寬的三支裡只有「算覆蓋時跳過的資料夾」的正規式升成共用常數(同一條正規式,一個字都不改)。
- **三分法**:共用分類回的三種答案:正式碼、本機測試、裝置測試。
- **這份提到的幾道閘與機制**(都是工具既有的,這裡只講它拿「是不是測試」做什麼):
  - 風險掃描:推送前掃改動行有沒有危險寫法、算風險分級(light、standard、high 三級,決定要派多少審查);測試檔不掃。棧別題、情境題(依改到的程式語言與寫法出的檢核題)、決策列(改檔前推給 AI 看的決策提示)、角色鏡頭(審查派工時附的前後端角色卡)、架構對齊(拿同層的既有檔當對照)、不可逆提示(健檢時提醒改動裡有刪資料這類動作)都共用它的測試判法。
  - 新增告警閘:把改到的檔交給規則檢查工具(detekt、ast-grep 這類)跑,擋這次改動帶進來的新告警。規則包:工具鏈附的那一組 ast-grep 規則。
  - 測試地圖:替每支正式碼找對應的測試檔的索引。
  - 每支檔有家:每支程式檔要有一篇筆記管它;測試檔不用。
  - 實機驗收:Android 畫面改動推送前要有實機跑過的通過紀錄;紀錄綁「指紋範圍」(哪些檔的內容算進指紋),範圍內的檔一改就要重跑。
  - 選擇點:推送前對改到的每一行正式碼挑一個壞法、看測試守不守得住;測試檔的行不挑。它另有一個設定 `choice.skip_dirs` 讓專案列出只在除錯版的資料夾。
  - 測試防竄改、Room 守衛:前者比對測試檔有沒有被改弱,後者檢查資料庫結構改動有沒有配遷移與測試;兩者都要分清測試檔與正式碼。
  - 治理帳:工具記事件的帳本檔。
- **專案宣告**:讓專案在設定檔裡自己寫明「這個資料夾是正式碼/是測試」。這份不做,留給後一半計劃(還沒開)。
- **第三批、第五批、第六批**:總路線的分批。第三批改測試骨架找資料夾與筆記裡的路徑、第五批改模組種類與任務名、第六批是設定產生與文件。
- **版型語料**:第零批留下的測試 `t_android_layout_corpus`,二十七條公開專案實際出現的路徑丟給七支判斷,答錯的格子要正好等於一份已知清單([[Projects/Android多模組版型語料與基線_計劃]])。

## 為什麼

- 2026-12-15 用版型語料量到:二十七條路徑裡,十八條測試路徑有十四到十五條被四支窄判法當成正式碼;連 `src/androidTest` 都被風險掃描與測試地圖當成正式碼。
- 多問的後果:跨平台或有風味的專案,改測試會被出棧別題與情境題、被要求有家、被要求重跑實機。安靜少查的後果:測試地圖不把這些檔當測試,`testmap affected` 推不出它們(這一項留給後一半,理由見〈不做〉)。
- 2026-12-17 讀程式盤點:同一個問題有十幾個判斷點,答案至少五種(盤點結果見〈現況〉)。

- 舊否決對照(2026-12-17 讀 `lumos rejections`):[[Projects/選擇點存活處置提速_計劃]] 否決過「工具自己看資料夾名 `debug` 就排除」,理由是會誤排正式碼、而且除錯版資料夾本來就是正式碼的一種。這份不撞那一條:`test`、`androidTest` 開頭的名字有建置外掛的禁令保證不是正式碼;以 `Test` 結尾那一條沒有這種保證,是同一類風險,所以列進〈實務隱患〉第一條並排了後一半計劃的專案宣告。

PRIOR-ART: 最小解在工具自己這一層,名字規則借官方的組名方式與本 repo 已有的一條正規式。①Android 建置外掛的原始碼(`ComponentType.kt`)定了四個前綴常數:`test`、`androidTest`、`testFixtures`、`screenshotTest`;官方文件寫變體的測試原始碼集是 `src/testMyFlavor`、`src/androidTestVariantName` 這種前綴接首字大寫的變體名。同一份原始碼(`AbstractVariantInputManager.kt` 的 `checkName`)禁止 Android 的建置類型與產品風味的名字以 `test` 或 `androidTest` 開頭——所以在 Android 模組裡,這兩個前綴開頭的資料夾不會是某個建置類型或風味的正式碼(這條禁令不管自訂的原始碼集、純 JVM 的測試套件、跨平台的自訂目標;那些路徑讓正式碼取到 `test` 加大寫開頭名字的實例,設計審第一輪世界席沒查到)。②Kotlin 跨平台文件:預設原始碼集一律以 `Main` 或 `Test` 結尾(`commonTest`、`jvmTest`、`androidUnitTest`、`androidInstrumentedTest`);新的 Android 跨平台外掛改叫 `androidHostTest`、`androidDeviceTest`。③本 repo 的 `_CHOICE_COV_TEST_SRCSET_RE`(選擇點算覆蓋時跳過測試原始碼集)已經照這個形狀寫,這份把它升成共用的。④不採 detekt 預設排除清單那種逐個列名字的做法:2026-12-17 抓它的預設設定檔,清單沒有 `androidDeviceTest`、`testFixtures`、`screenshotTest` 與任何變體名(`**/test/**` 要整段等於 `test`),列舉會一直漏。⑤不採跑 Gradle 取專案模型:總路線〈不做〉已裁定推送前不跑 Gradle。來源網址在〈依據來源〉。

RETIRE-IF: 工具改成讀專案自己宣告的原始碼集清單(後一半計劃或之後)而且宣告涵蓋了這裡的每個呼叫點,就撤掉名字規則。把正式碼認成測試是安靜發生的、不會留下任何帳或訊息,所以不拿「回報幾筆」當條件;「以 Test 結尾」那條規則要不要收成固定名單,由〈實務隱患〉第一條的回頭條件到期時裁。

## 需求原話

- [Q1] 使用者 2026-12-11
  > 多模組這件事排進項目裡，大型專案應該都是多模組的架構
- [Q2] 使用者 2026-12-15
  > 無人值守，我授權你全權決定，直到這個議題搞定為止

這兩句只定了方向與授權。這份計劃的名字規則、哪些呼叫點改、哪些不改、測試名,都是 AI 照總路線第二批與官方文件定的,沒有一項是使用者逐字說的,所以不寫〈出處舉證〉表。

## 現況

2026-12-17 讀程式(每一列的函式都在工具主程式裡):

| 判斷 | 誰用 | 認什麼 | 歸類 |
|---|---|---|---|
| `_PITFALL_DIFF_TEST_PAT` | 風險掃描、棧別題、情境題、決策列、角色鏡頭、架構對齊、不可逆提示、新增告警閘的送檢範圍 | 路徑段 `test/`、`tests/`、`__tests__/` 與幾種檔名;`src/androidTest` 不認 | 窄 |
| `_testmap_is_test` | 測試地圖;也是每支檔有家的第一步 | 同上的資料夾樣式加檔名(Kotlin 只認 `Tests` 結尾) | 窄 |
| `_arch_code_file`(直接用第一支) | 架構對齊分目標;也是架構範本產生「舊檔清單」的判法([[Projects/Android目標架構開關與舊檔畢業_計劃]] 條款 S3 明訂清單要含 `androidTest`、`testFixtures` 的檔) | 同第一支 | 窄,而且是刻意的 |
| `_nodehome_is_test` | 每支檔有家(含路由證據)、重讀筆記補測試檔、存量漂移的測試語料與名字查找;不帶版面資訊時給風險分級判「有沒有程式檔」 | 上一支,再加 `src/test`、`src/androidTest`(名單從測試棧對照表推;要同模組 `src/main` 有同副檔名);另有跟 Gradle 無關的兩條(頂層資料夾以 `Tests` 這類結尾的 Swift、C# 版面;副檔名不在測試地圖清單的,套同一組目錄與檔名規則),這份不動 | 窄 |
| `_e2e_default_excluded` | 實機驗收的指紋範圍、推送前判定、漏列模組檢查 | 只認 `src/test`、`src/androidTest` | 窄 |
| `_choice_is_test` | 選擇點挑行、守衛測試所在檔、沒看的檔、細節出處掃測試寫死的值(`_so_scan_new`)、`choice.skip_dirs` 的設定檢查(`_choice_skip_dir_ok`:不准把測試原始碼集列進去) | 上面第三支,再加 `src/` 下一段以 `Test` 結尾或以 `test` 開頭、路徑段 `testing`、`test-utils` | 中:漏 `androidTestDemo` 這種 |
| `_rg_is_test_path`、`_tg_kind` | Room 守衛、測試防竄改 | `src/` 下一段以 `test`、`androidTest` 開頭或以 `Test` 結尾 | 寬 |
| `_CHOICE_COV_TEST_SRCSET_RE` | 選擇點算覆蓋時跳過的資料夾 | `test`、`androidTest` 後面可接大寫開頭的字,或小寫開頭、`Test` 結尾 | 寬 |

新增告警閘有一個要小心的現況:它用第一支判法決定哪些檔不交給規則檢查工具,所以目前只有 `src/test` 不送檢(專案把 `lint_new.include_test_paths` 設成含 `kt` 才送),其他測試原始碼集照樣送檢——規則包裡「只看測試碼」的規則就是靠這個才跑得到。

## 範圍

1. 共用分類:新增常數 `_SRCSET_TEST_NAME_RE`(就是現有的 `_CHOICE_COV_TEST_SRCSET_RE`,改名、內容一個字不改)與 `_srcset_name_kind`(原始碼集名 → 種類)、`_srcset_kind`(路徑 → 種類)、`_srcset_is_test_code`(路徑 → 是不是放在預設版面裡的 Kotlin 或 Java 測試碼)。規則見〈做法〉的〈名字規則〉。[[Systems/gradle模組認法]]
2. 風險掃描那一家改問共用分類:新增 `_scan_test_path`(字面樣式中,或 `_srcset_is_test_code` 為真),取代九處(見〈逐個呼叫點〉);`_arch_code_file` 與 `_stack_changed_ok` 不改。[[Systems/pitfalls-code-loop]]
3. 每支檔有家:`_nodehome_in_stack_test_dir` 認 `src/` 下一層測試資料夾的那一條,名字從「測試棧對照表列的兩個」放寬成「共用名字規則認的測試名」,旁證(同模組有同副檔名的正式碼原始碼集)照留、並把正式碼原始碼集從只認 `main` 放寬到名字規則認的正式碼名。測試地圖那一支不動。[[Systems/每支檔有家]]
4. 實機驗收預設排除、選擇點:`_e2e_default_excluded` 與 `_choice_is_test` 各多問一次共用分類;`_choice_cov_test_srcset` 改用共用常數。[[Systems/android-e2e-acceptance]]、[[Systems/規格閘]]
5. 防再散開:守衛測試釘住 `_PITFALL_DIFF_TEST_PAT` 這個名字只在列名的函式裡出現、測試棧對照表列的 `src/` 下資料夾名都被共用名字規則認成測試、兩支沒改的寬判法認的範圍包住 `_srcset_is_test_code`;版型語料的已知答錯清單只留測試地圖那一欄,另加一欄驗三分法。[[Systems/gradle模組認法]]
6. 筆記與程式註解同步:見〈同步清單〉。
7. 實跑:在多模組實驗專案的副本上改一支變體測試原始碼集裡的檔,新舊兩版各跑風險掃描與每支檔有家,結果寫成驗證紀錄。

## 做法

### 名字規則(範圍 1)

`_SRCSET_TEST_NAME_RE`:`(?:test|androidTest)(?:[A-Z]\w*)?|[a-z][A-Za-z0-9]*Test`,整個名字比。白話:`test` 或 `androidTest`,後面可以接「大寫字母開頭的一串字」;或小寫字母開頭、後面只有英數字、以 `Test` 結尾。

`_srcset_name_kind(name)`:整個名字照下面順序比(大小寫有別),第一個中的就是答案,都不中回 None。

| 順序 | 種類 | 名字形狀 | 例 |
|---|---|---|---|
| 1 | 裝置測試 | `androidTest`,後面可以接「大寫字母開頭的一串字」;或正好是 `androidInstrumentedTest`、`androidDeviceTest`、`androidAndroidTest` | `androidTest`、`androidTestDemo`、`androidDeviceTest` |
| 2 | 本機測試 | `_SRCSET_TEST_NAME_RE` 中的其餘名字 | `test`、`testDemoDebug`、`testFixtures`、`commonTest`、`androidUnitTest`、`androidHostTest`、`screenshotTest`、`sharedTest`、`integrationTest` |
| 3 | 正式碼 | `main`;或小寫字母開頭、後面只有英數字、以 `Main` 結尾 | `main`、`commonMain`、`androidMain` |

順序 1 的每個名字 `_SRCSET_TEST_NAME_RE` 也都中,所以「順序 1 或 2」認的名字集合就是那條正規式認的集合,一個不多一個不少(`testMain`、`androidTestDebugMain` 這種怪名字照舊算測試,因為測試排在正式碼前面)。`debug`、`demo`、`demoDebug`、`latest`、`contest`、`Test`、`tests`、`testing`、`testutil`、`screenshotTestDebug` 都回 None。

`_srcset_kind(rel)`:把路徑照 `/` 切段,由左到右找「這一段是 `src`、下一段存在、再下一段也存在」的位置,把下一段交給 `_srcset_name_kind`;第一個不是 None 的答案就回。都沒有回 None。由左到右、認到就停的理由:`app/src/main/java/a/src/test/X.kt`(正式碼裡叫 `src.test` 的套件)停在 `main`;頂層資料夾就叫 `src` 的專案(`src/app/src/test/…`)第一對的 `app` 不認得、繼續往右。

`_srcset_is_test_code(rel)`:同一個走法,但只有下面四件都成立才回真——①第一個認得的種類是本機測試或裝置測試;②檔名以 `.kt` 或 `.java` 結尾(大小寫有別,跟測試防竄改的判法一致);③原始碼集名的下一段正好是 `kotlin` 或 `java`(官方預設的語言資料夾);④語言資料夾底下還有至少一段(檔在它裡面)。其他一律回假。要第三件的理由:傳統 Java 版面把 `src` 當原始碼根、頂層套件直接放底下(`src/loadTest/Runner.java` 是套件 `loadTest` 的正式碼),不看語言資料夾會認錯;專案自己改了資料夾位置的,官方文件說可以改到任何地方,從路徑本來就認不出來,回假=照原本的判法,不變差。

三支都只做字串運算,不讀檔、不看設定。

兩種旁證:`_srcset_is_test_code` 給手上只有一條路徑的呼叫點用(風險掃描那一家),靠「語言資料夾」這個結構當旁證;每支檔有家手上有整棵樹的版面資訊,照它原本的做法用「同模組有同副檔名的正式碼」當旁證,不用語言資料夾那一條。

### 跟測試棧對照表的關係(範圍 3、5)

工具裡「`src/` 底下哪些資料夾是測試」原本只有一個來源:測試棧對照表 `TEST_PROFILES` 裡 Kotlin 與 Java 兩棧列的 `test`、`androidTest`(`_nodehome_stack_test_dirs` 從它推,不另寫清單)。對照表那兩個名字另有用途——測試骨架要寫到哪個資料夾——所以不能把變體與跨平台的名字全塞進去(骨架會不知道該選哪個)。這份的定位:

- 判「是不是測試」:以共用名字規則為準,它是對照表那兩個名字的超集。守衛測試(S6)釘住:對照表裡每個限 `src/` 底下的棧列的資料夾名,`_srcset_name_kind` 都回本機測試或裝置測試;對照表以後加了名字規則不認的名字,這支會紅,逼人二選一(改名字規則或說明為什麼不同)。
- 判「骨架寫到哪」:照舊只看對照表(第三批才動)。
- 哪些副檔名算:照舊從對照表推(限 `src/` 底下的棧的副檔名,現在是 `.kt`、`.java`);對照表加一棧,每支檔有家這一條自動跟著認。

程式裡 `_TEST_INFRA_PATH_RE` 上方有一段註解寫「認測試路徑的有四處,用途不同、不共用」(先前代碼審的裁定)。這份不翻那個裁定:四處各自的函式都留著、各自的額外條件也留著;變的是其中兩處(風險掃描那一家、每支檔有家)認 Gradle 原始碼集名時改問同一支名字規則。那段註解跟著改寫成現況(〈同步清單〉)。

### 逐個呼叫點(範圍 2、3、4)

原則:每一處的新答案=「原本的答案,或共用分類說是測試」。所以原本認得的測試一支不少,只會多認。

| 呼叫點 | 改法 | 多認出來的檔,效果是 |
|---|---|---|
| 風險掃描那一家 | 新增 `_scan_test_path(rel)`:`_PITFALL_DIFF_TEST_PAT` 中,或 `_srcset_is_test_code(rel)` 為真。九處改叫它:不可逆提示(`_scan_diff_for_irreversible_hints`,原本用別名 `_TEST_PAT`,別名拿掉)、`_impact_decision_rows`、`_stack_platform_excluded`、`_review_role_changed_files`、`_kt_sit_path_ok`(本體變成「不是 `_scan_test_path` 而且 `_stack_changed_ok`」)、`_pitfall_diff_collect` 的三處、`cmd_impact` | 不出棧別題與情境題、不出決策列、不算角色、不提不可逆提示;選擇點不挑(它先過 `_kt_sit_path_ok`) |
| `_pitfall_diff_collect` 逐行收集 | 函式開頭多一個區域函式 `scan_ok(f)`:`_stack_changed_ok(f, vend_skip)` 為真而且 `_srcset_is_test_code(f)` 為假;原本三處逐行呼叫 `_stack_changed_ok(cur_file, vend_skip)` 的改叫它 | 不掃風險型樣、不收它的改動行當棧別題的觸發行(跟現在 `src/test` 裡的檔同待遇) |
| `_nodehome_in_stack_test_dir` 的第二條 | 原本:上一段是 `src`、這一段在對照表推出的名單裡、副檔名屬於貢獻那個名字的棧、同模組 `src/main` 有同副檔名的檔。改成:上一段是 `src`、這一段 `_srcset_name_kind` 回本機測試或裝置測試、副檔名屬於對照表裡限 `src/` 底下的棧(各棧的聯集)、同模組 `src/` 底下有任一個正式碼原始碼集(名字規則回正式碼的)含同副檔名的檔。`_nodehome_layout` 的第二格跟著從「只記 `src/main`」改成「記每個名字規則回正式碼的原始碼集」(同一個模組的併在一起) | 帶版面資訊的呼叫端(每支檔有家、路由證據、重讀筆記補測試檔、存量漂移的測試語料、選擇點)把它當測試:不要求有家、當補進來的測試檔、放進測試語料 |
| `_e2e_default_excluded` | 原本的條件,或 `_srcset_kind` 回本機測試或裝置測試(不限副檔名、不要求語言資料夾:測試原始碼集裡的資源檔也不進 App) | 沒寫 `exclude` 的專案:這些檔不進實機驗收的指紋範圍,只改它們不用重跑實機;漏列模組檢查(`_e2e_gate_modules`)對 `app_dirs` 以外的這類檔也照預設排除略過 |
| `_choice_is_test` | 看 `src/` 下一段的那個條件多一項:`_srcset_name_kind` 回本機測試或裝置測試 | `androidTestDemo` 這種不再被挑選擇點;守衛測試放在這種資料夾時找得到所在檔;細節出處把它當測試檔掃;`choice.skip_dirs` 裡若列了 `…/src/androidTestDemo` 這種項目,設定檢查會從接受變成拒絕(既有的處理:整個鍵這次不用、全部照挑,並印原因)——測試原始碼集本來就不該列在那裡 |
| `_choice_cov_test_srcset` | 改用 `_SRCSET_TEST_NAME_RE`(同一條正規式改名) | 沒有 |

不帶版面資訊問 `_nodehome_is_test` 的呼叫端(`_is_code_file`:風險分級判「有沒有程式檔」、小改動閘算擴散與落點、工具鏈自己選測試範圍)答案完全不變:旁證那一條沒有版面資訊就不成立,測試地圖那一支也沒動。所以這份不影響風險分級與小改動閘。

不改的(理由):

- `_stack_changed_ok`:它另給新增告警閘決定哪些檔送檢;一個字都不改,新增告警閘的送檢範圍自然不變(S4 用測試釘住)。
- `_arch_code_file`:它同時是架構範本「舊檔清單」的判法,[[Projects/Android目標架構開關與舊檔畢業_計劃]] 條款 S3 明訂清單含 `androidTest`、`testFixtures` 的檔(那份的代碼審第一輪把「漏掉它們」判成缺陷修掉的),既有測試 `t_arch_template_android_legacy_modes` 釘著。照舊直接用字面樣式;架構對齊因此照舊會把變體測試原始碼集的檔拿去對照(多問,不少查)。
- `_testmap_is_test`:測試地圖的判定是自己一份設計審定過、導入專案實測過的規格([[Projects/檔案測試依賴地圖_計劃]]),[[Issues/各棧測試資料夾被當成要家]] 的決定與 [[Systems/每支檔有家]] 的合約行都寫明「不動測試地圖的判定」;放寬它會動到測試與正式碼的配對,也會經由 `_is_code_file` 牽動風險分級。留給後一半計劃單獨處理。
- `_rg_is_test_path`、`_tg_kind`:本來就寬,而且比共用分類多認(不限副檔名、`test` 開頭不要求接大寫);測試防竄改寧可多認。範圍 5 的測試釘住「`_srcset_is_test_code` 說是測試碼的,這兩支也說是」。
- `_arch_tpl_konsist_test`:它是在模仿架構測試工具 Konsist 自己的判法,不是我們的判法。
- `_detect_test_dir`(測試骨架找資料夾):總路線排在第三批。
- `_arch_alignment_hints` 挑對照檔時只看檔名的那一處、`_so_unmarked_test`、獨立腳本的測試品質掃描:判的不是原始碼集。
- 規則包裡的檔案樣式、測試專用模組與名字撞到時的專案宣告:後一半計劃。

### 既有測試要跟著改的(範圍 2、5)

- `t_android_layout_corpus`:「風險掃描」那一欄改問 `_scan_test_path`;語料加一條正式碼路徑 `core/money/src/main/kotlin/com/x/M.kt`(讓 `core/money/src/testFixtures/…` 有同模組的旁證;加了以後是二十八條:正式碼十、本機測試十三、裝置測試五);「是不是測試」的已知答錯清單從六十格收成十五格(只剩測試地圖那一欄的十五個原始碼集名);加「原始碼集種類」一欄;格子總數從 222 變成 257(七支判斷各多一條路徑、新欄二十八格)。
- `t_kt_situation_segments`:它讀主程式原始碼,斷言 `_kt_sit_path_ok` 本體那串條件的字面只出現一次;字面跟著改成新的寫法(`not _scan_test_path(rel) and _stack_changed_ok(rel, skip)`),斷言的意思不變。
- `t_nodehome_stack_test_dirs_not_required`:它釘「從對照表推」與幾個旁證反例。實作時逐條跑:仍成立的不動;跟新規則衝突的(若有)逐條列進實作紀錄並說明是哪一條前提變了。它用的反例 `lonely/src/androidTest/Orphan.kt`(同模組沒有正式碼)新舊都判要家,不受影響。
- 其他直接拿 `_PITFALL_DIFF_TEST_PAT` 驗字面樣式的測試(`t_pitfalls_test_pat_js_conventions` 這一類)、`t_arch_template_android_legacy_modes`、`t_choice_cov_src_pkgs_edges`:不動,而且要照綠。

### 不變的幾處怎麼釘(範圍 2;S4)

S4 是維持既有行為,不進預期值表;測試照下面幾組釘(答案是 2026-12-17 用改之前的程式實算的):

- `_stack_changed_ok(檔, 略過集合, 空集合)`,檔依序是 `app/src/test/kotlin/a/T.kt`、`app/src/androidTest/kotlin/a/T.kt`、`shared/src/commonTest/kotlin/a/T.kt`、`app/src/testDebug/kotlin/a/T.kt`:假、真、真、真。第三個參數換成含 `kt` 的集合:四支都真。
- 讀主程式原始碼(語法樹):`_stack_changed_ok` 的函式本體跟主線 `1e7378ab1` 那一版逐字相同(測試裡留那一版本體的雜湊)。
- `_arch_code_file` 對 `feature/cart/src/androidTest/java/x/B.kt`、`feature/cart/src/testFixtures/java/x/F.kt`:真、真(照舊算程式檔)。
- `_is_code_file` 的判法:`_nodehome_is_test`(不給版面資訊)對 `app/src/androidTest/kotlin/a/T.kt`、`shared/src/commonTest/kotlin/a/T.kt`、`app/src/testDemo/kotlin/a/T.kt` 都回假;對 `app/src/test/kotlin/a/T.kt` 回真。
- `_testmap_is_test` 對上一組四條路徑:假、假、假、真。

### 效能

三支新函式都是對路徑切段後線性掃一次。`_pitfall_diff_collect` 是逐「差異行」問 `scan_ok`(每行最多三次),不是逐檔;設計審第一輪兩席各自實測:四十萬次呼叫約 0.3 秒、路徑裡有兩百個 `src` 時每次約 70 微秒。實作後用「十萬行新增行、同一支檔」量一次 `_pitfall_diff_collect` 改前改後的總時間,記進實作紀錄。

### 同步清單(範圍 6)

筆記:

- [[Systems/gradle模組認法]]:負責範圍那一欄擴成含「`src/` 下一層的原始碼集名分類」;新增一節講名字規則、四個新名字各自的用途、兩種旁證、跟測試棧對照表的關係、認不出與會認錯的情況(〈實務隱患〉);開頭「管這幾支函式」的清單補上。規則只寫在這一篇,下面幾篇只放連結。
- [[Systems/pitfalls-code-loop]]:講「共用的測試檔判定(`_PITFALL_DIFF_TEST_PAT`)」的那兩段改成 `_scan_test_path`,補新增告警閘與架構對齊為什麼不跟。
- [[Systems/每支檔有家]]:測試資料夾豁免那兩行合約(「名單從對照表推」「測試地圖自己的判定不動」)——後一句不變;前一句改成「副檔名從對照表推、資料夾名照共用名字規則、旁證照留」。這兩行綁著測試,改寫後跑一次它們綁的測試。
- [[Issues/各棧測試資料夾被當成要家]]:「沒涵蓋」段裡 `commonTest`、`testFixtures` 那幾項標成已由這份計劃涵蓋(有旁證時)。
- [[Systems/android-e2e-acceptance]]:它現在沒有講預設排除範圍的句子,新增一行講新範圍與「升級後指紋會變一次」。[[Projects/Android端到端驗收_計劃]] 與 [[Projects/多模組設定漏列模組要講_計劃]] 是已完成的計劃,正文裡「預設排除 `src/test` 與 `src/androidTest`」是當時的規格,不改;在守檔筆記那一行註明範圍已由這份放寬。
- [[Systems/規格閘]]:選擇點測試判法補一句,連到 gradle模組認法。
- [[Systems/doctor-irreversible-hint]]、[[Systems/棧別提問表態閘]]:講「跳測試檔」「不是測試檔」的句子各補一句「Gradle 預設版面的測試原始碼集也算,見 gradle模組認法」。
- [[Projects/Android多模組版型語料與基線_計劃]]:它的撤除條件寫「併成一支共用分類後拿掉逐支那一維」——這份做完還沒併完(測試地圖、架構對齊、三支寬判法仍各自答),在那一行後面註明「前一半做完,條件還不成立」。
- [[Projects/Android多模組支援總路線_計劃]]:第二批拆前後兩半、前一半標完成;後一半要涵蓋的列清楚(測試地圖、規則包檔案樣式、新增告警閘與風險掃描不一致的收尾、專案宣告:測試專用模組、名字以 Test 結尾的正式碼、自訂測試套件名、舊跨平台版面);版型語料計劃留給第二批裁的「測試輔助模組、建置邏輯」兩類也歸後一半;〈依據來源〉的原始碼集名單那一列補這份的出處;決策 d1 的「一張名單」註明實際做成名字形狀與理由(連到這份的 PRIOR-ART)。
- [[Projects/選擇點與人裁依模組換指令_計劃]]:〈依據來源〉與回頭條件裡「每次建置都要帶」改成「用命令列帶時每次建置都要帶」(兩處;〈審計修正紀錄〉裡的歷史紀錄不改)。

程式裡的註解與說明文字:`_TEST_INFRA_PATH_RE` 上方「四處不共用」那段;`_e2e_default_excluded`、`_nodehome_in_stack_test_dir`、`_nodehome_stack_test_dirs`、`_nodehome_layout`、`_choice_is_test`、`_choice_cov_test_srcset` 的說明文字。

## 不做

- 不讀建置檔、不跑 Gradle、不看專案設定:這一半只看路徑。
- 不動測試地圖的判定、不動架構對齊與舊檔清單的判定、不動新增告警閘的送檢範圍(理由見〈逐個呼叫點〉不改的那一段)。
- 不處理測試專用模組(效能基準、基準設定檔模組,測試碼放在 `src/main`)與專案自己改過位置的原始碼資料夾:從路徑認不出來,後一半計劃用專案宣告處理。
- 不處理名字規則不認的測試原始碼集名(見〈實務隱患〉「認不出來」那一條的清單)。
- 不改規則包的檔案樣式。
- 不讓任何一道閘依「本機測試或裝置測試」分流:三分法這一半只由語料釘住,第三批(測試骨架)與第五批(任務名)才用。
- 不把舊跨平台版面的歧義分清楚:舊版面裡 `androidTest` 這個原始碼集名指的是本機測試,這裡一律當裝置測試(官方新版面從 Kotlin 1.9 起是預設);這一半沒有閘依這個區別做事,所以不影響結果。

## 驗收條款

- [S1] 當一個原始碼集名或一條路徑交給共用分類時,`_srcset_name_kind`、`_srcset_kind`、`_srcset_is_test_code` 應 照〈名字規則〉回答:預期值表 S1 各列 [test:t_srcset_kind] [scope:1]
- [S2] 當版型語料的二十八條路徑交給七支判斷時,「是不是測試」那張表答錯的格子 應 正好是測試地圖那一欄的十五格,新增的「原始碼集種類」一欄 應 對每條路徑回預期的種類(語料標正式碼的回正式碼或 None) [test:t_android_layout_corpus] [scope:5]
- [S3] 當改動落在預設版面的變體或跨平台測試原始碼集裡的 Kotlin 檔時,風險掃描 不應 對它收改動行與報風險型樣、情境題 不應 出它的段、每支檔有家(同模組有同副檔名的正式碼時)不應 要求它有家、實機驗收(沒寫 `exclude`)不應 把它算進範圍、選擇點 不應 挑它的行:預期值表 S3 各列 [test:t_srcset_callers] [scope:2,3,4]
- [S4] 當新增告警閘決定哪些檔送檢、架構範本產生舊檔清單、風險分級判有沒有程式檔、測試地圖分測試與正式碼時,結果 應 跟改之前相同(〈不變的幾處怎麼釘〉各組) [test:t_srcset_untouched_same] [keeps] [scope:2]
- [S5] 當路徑不是預設版面的測試原始碼集時,改過的每支判斷 應 跟改之前答得一樣(唯一的例外是預期值表 S5 點名的那一格:沒有語言資料夾的路徑在實機驗收預設排除改答真):預期值表 S5 各列;而且對版型語料與這些路徑,每支判斷改之前說是測試的 應 仍說是測試 [test:t_srcset_only_widens] [scope:1,2,3,4]
- [S6] 當有人在主程式的其他函式裡用到 `_PITFALL_DIFF_TEST_PAT` 這個名字(不管是 `.search`、`.match` 還是另起別名)時,守衛測試 應 翻紅並點名那支函式;`_TEST_PAT` 與 `_CHOICE_COV_TEST_SRCSET_RE` 這兩個名字 不應 還在;測試棧對照表裡限 `src/` 底下的棧列的每個資料夾名,`_srcset_name_kind` 應 回本機測試或裝置測試;`_SRCSET_TEST_NAME_RE` 的樣式字串 應 等於預期值表 S6 寫的那一條;對版型語料與預期值表 S1 的每條路徑,`_srcset_is_test_code` 說是測試的,`_rg_is_test_path` 應 也說是、`_tg_kind` 應 回測試 [test:t_srcset_single_source] [scope:5]
- [S7] 當實作完成時,〈同步清單〉列的每一處 應 都改到 [manual:實作後逐處打開核對,結果記進本計劃實作紀錄] [scope:6]
- [S8] 當實驗專案的副本裡新增一支變體測試原始碼集的 Kotlin 檔時,新版工具的風險掃描輸出 不應 有它的情境段與棧別題、每支檔有家 不應 點名它;同一個提交用改之前的工具跑,兩者至少有一項會點到它 [manual:照預期值表 S8 的步驟在實驗專案副本實跑新舊兩版,輸出重點寫成驗證紀錄並用 plan_refs 連回本計劃] [scope:7]

## 預期值表

這張表每改一次都要重新簽核(`lumos signoff <計劃> --expected`)。

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | `_srcset_name_kind` 收 `main`、`commonMain`、`androidMain` | 都回正式碼 | 本計劃〈名字規則〉順序 3;Kotlin 跨平台文件:預設原始碼集以 Main 或 Test 結尾 |
| S1 | `_srcset_name_kind` 收 `androidTest`、`androidTestDemo`、`androidTestDemoDebug`、`androidInstrumentedTest`、`androidDeviceTest`、`androidAndroidTest`、`androidTestDebugMain` | 都回裝置測試 | 〈名字規則〉順序 1(測試排在正式碼前面);Android 官方:裝置測試放 `src/androidTest`、變體放 `src/androidTestVariantName`;新外掛文件的 `androidDeviceTest` |
| S1 | `_srcset_name_kind` 收 `test`、`testDebug`、`testDemoDebug`、`testFixtures`、`testFixturesDebug`、`commonTest`、`jvmTest`、`iosSimulatorArm64Test`、`androidUnitTest`、`androidHostTest`、`screenshotTest`、`sharedTest`、`integrationTest`、`testMain` | 都回本機測試 | 〈名字規則〉順序 2;建置外掛原始碼 `ComponentType.kt` 的前綴常數;跨平台與新外掛文件;`testFixturesDebug` 是照前綴規則類推的名字(官方文件沒列),`testMain` 是為了跟舊正規式答案一致 |
| S1 | `_srcset_name_kind` 收 `debug`、`demo`、`demoDebug`、`release`、`latest`、`contest`、`Test`、`tests`、`testing`、`testutil`、`androidtest`、`androidTestdemo`、`screenshotTestDebug`、`androidUnitTestDebug`、`integration-test`、空字串 | 都回 None | 〈名字規則〉:大小寫有別;`test` 與 `androidTest` 後面只能接大寫開頭;小寫開頭、只有英數字、`Test` 結尾才算 |
| S1 | `_srcset_kind` 收 `app/src/testDemo/kotlin/a/T.kt`;`app/src/androidTestDemo/res/raw/x.json`;`shared/src/commonMain/kotlin/a/C.kt`;`src/commonTest/kotlin/a/T.kt`;`app/src/test/X.kt` | 依序:本機測試;裝置測試;正式碼;本機測試;本機測試 | 〈名字規則〉`_srcset_kind`:不限副檔名;模組就在專案根時 `src` 是第一段;`src` 後面有原始碼集名與至少一段就夠 |
| S1 | `_srcset_kind` 收 `app/src/main/java/a/src/test/X.kt`;`src/app/src/test/kotlin/X.kt`;`app/src/demo/kotlin/a/D.kt`;`app/src/test`;`notes/readme.md` | 依序:正式碼;本機測試;None;None;None | 〈名字規則〉:由左到右認到就停;不認得的名字往右繼續;`src` 後面要有兩段 |
| S1 | `_srcset_is_test_code` 收 `app/src/testDemo/kotlin/a/T.kt`、`shared/src/commonTest/kotlin/a/T.kt`、`app/src/androidTestDemo/java/a/T.java`、`core/money/src/testFixtures/kotlin/a/Fx.kt` | 都回真 | 〈名字規則〉四件條件 |
| S1 | `_srcset_is_test_code` 收 `app/src/test/X.kt`(沒有語言資料夾);`app/src/test/kotlin`(語言資料夾底下沒東西);`app/src/androidTest/kotlin/a/helper.py`;`app/src/androidTestDemo/res/raw/x.json`;`app/src/main/kotlin/a/ATest.kt`;`app/src/main/java/a/src/test/java/X.kt`;`src/loadTest/Runner.java`;`app/src/test/resources/a/T.kt`;`app/src/test/java/a/T.KT`;`app/src/screenshotTestDebug/kotlin/a/T.kt`;`src/integrationTest/groovy/a/T.java` | 都回假 | 〈名字規則〉四件條件;傳統 Java 版面的理由 |
| S3 | `_scan_test_path` 收 `shared/src/commonTest/kotlin/a/CTest.kt`、`app/src/testDebug/kotlin/a/T.kt`、`app/src/androidTest/kotlin/a/T.kt`、`app/src/test/kotlin/a/T.kt`;收 `shared/src/commonMain/kotlin/a/C.kt`、`app/src/androidTest/X.kt` | 前四條真;後兩條假 | 〈逐個呼叫點〉風險掃描那一家;最後一條沒有語言資料夾、字面樣式也不中 |
| S3 | `_kt_sit_path_ok` 收 `app/src/testDebug/kotlin/a/T.kt`、`app/src/androidTest/kotlin/a/T.kt`、`app/src/main/kotlin/a/A.kt` | 假、假、真 | 同上;情境題與選擇點共用這一支 |
| S3 | 一個暫存 git 專案;一個提交只在 `shared/src/commonTest/kotlin/a/CTest.kt` 新增一行 `GlobalScope.launch { }`;對這個提交跑 `_pitfall_diff_collect` | 回傳的 `situation_segments` 沒有任何一段的檔是這支;`claims` 裡沒有這支檔;`stack_questions` 是空的 | 〈逐個呼叫點〉前兩列;同一個提交用改之前的程式跑,`situation_segments` 有這支檔的段(設計審第一輪邊界席實跑:只有這一欄帶檔名) |
| S3 | 同一個暫存專案;另一個提交只在 `shared/src/commonMain/kotlin/a/C.kt` 新增同一行;跑 `_pitfall_diff_collect` | `situation_segments` 有這支檔的段、`stack_questions` 不是空的 | 對照組:正式碼照舊 |
| S3 | `_nodehome_is_test` 收 `shared/src/commonTest/kotlin/a/CTest.kt`;版面資訊用 `shared/src/commonTest/kotlin/a/CTest.kt` 加 `shared/src/commonMain/kotlin/a/C.kt` 算 | 真 | 〈逐個呼叫點〉`_nodehome_in_stack_test_dir`:同模組有正式碼原始碼集 `commonMain` 含 `.kt` |
| S3 | 同一條路徑;版面資訊只用它自己算(同模組沒有正式碼);版面資訊給空的;版面資訊用它加 `shared/src/commonMain/kotlin/a/C.java` 算(正式碼只有 `.java`) | 假、假、假 | 旁證照留:沒有同副檔名的正式碼就不豁免 |
| S3 | `_nodehome_is_test` 收 `app/src/androidTestDemo/X.kt`(沒有語言資料夾);版面資訊用它加 `app/src/main/kotlin/a/A.kt` 算 | 真 | 每支檔有家用旁證、不要求語言資料夾 |
| S3 | `_nodehome_is_test` 收 `app/src/androidTest/kotlin/a/helper.py`;版面資訊用它加 `app/src/main/b.py`、`app/src/main/kotlin/a/A.kt` 算 | 假 | 副檔名要屬於對照表裡限 `src/` 底下的棧;既有反例照舊 |
| S3 | 實機驗收設定 `app_dirs` 是 `app`、沒寫 `exclude`;`_e2e_scope_hit` 收 `app/src/testDemo/kotlin/a/T.kt`、`app/src/androidTestDemo/res/raw/x.json`、`app/src/demo/kotlin/a/D.kt` | 在不在範圍:否、否、是 | 〈逐個呼叫點〉`_e2e_default_excluded` |
| S3 | 同上但設定寫了 `exclude` 是空清單 | 三支都在範圍 | 既有規則:寫了 `exclude` 就不用預設排除 |
| S3 | `_choice_is_test` 收 `app/src/androidTestDemo/res/raw/x.json`,版面資訊給空的 | 真 | 〈逐個呼叫點〉`_choice_is_test`:這條路徑沒有語言資料夾、沒有旁證,只有它自己新增的那一項會中 |
| S3 | `_choice_skip_dir_ok` 收 `app/src/androidTestDemo`;收 `app/src/debug` | 前者回 None(不合法);後者照舊回段的清單 | 〈逐個呼叫點〉`_choice_is_test` 那一列的設定檢查 |
| S3 | `_choice_cov_test_srcset` 收上一層是 `<根>/app/src`、名字 `androidTestDemo`;同一層名字 `testMain`;同一層名字 `demo`;上一層就是根本身、名字 `test` | 真;真;假;假 | 〈逐個呼叫點〉:同一條正規式;「上一層叫 src 而且不是根本身」的既有條件不變 |
| S5 | 四支改過的判斷(風險掃描那一家用 `_scan_test_path` 對改之前的字面樣式、每支檔有家、實機驗收預設排除、選擇點)各問七條路徑:`app/src/main/java/a/testing/TestHelper.kt`;`app/src/main/java/a/Contest.kt`;`app/src/latest/kotlin/a/L.kt`;`app/src/androidTest/kotlin/a/helper.py`;`src/loadTest/Runner.java`;`app/src/main/java/a/src/test/java/X.kt`;`benchmark/src/main/java/a/StartupBenchmark.kt`;每支檔有家與選擇點的版面資訊用這七條加 `app/src/main/java/a/A.kt`、`app/src/main/b.py` 算 | 四支判斷依序(風險掃描、每支檔有家、實機驗收預設排除、選擇點)對七條路徑的答案:第一條 假假假真;第二、三、七條 全假;第四條 假假真真;第五條 假假真真;第六條 全真。除了第五條的實機驗收那一格(改之前是假,改後是真:這一格不要求語言資料夾),其餘二十七格跟 2026-12-17 用改之前的程式實算的答案相同 | 〈逐個呼叫點〉的原則;2026-12-17 實算;第五條那一格的理由見〈逐個呼叫點〉`_e2e_default_excluded` |
| S5 | 版型語料二十八條加上一列的七條,對四支改過的判斷逐格比;改之前的答案是寫死在測試裡的一張字面表(2026-12-17 用主線 `1e7378ab1` 的程式實算後抄進去,不在測試裡重寫舊判法) | 表裡是真的格子,新判法也是真 | 〈逐個呼叫點〉的原則 |
| S2 | 版型語料二十八條路徑 × 七支判斷(風險掃描那一欄改問 `_scan_test_path`);已知答錯清單 | 「是不是測試」這張表的已知答錯清單只剩測試地圖那一欄的十五個原始碼集名(十四個變體與跨平台名加 `androidTest`),沒有清單以外的格子答錯;其他四張表(任務名、模組是不是 Android、筆記裡的路徑、模組與資料夾互轉)的已知答錯清單不變 | [[Projects/Android多模組版型語料與基線_計劃]]:修掉一格就從清單移走;測試地圖歸後一半;那四張表歸總路線第三、五批 |
| S2 | 語料新增一欄:`_srcset_kind` 對二十八條路徑 | 語料標本機測試的十三條回本機測試、標裝置測試的五條回裝置測試;標正式碼的十條裡原始碼集是 `main`、`commonMain`、`androidMain` 的七條回正式碼,`demo`、`debug`、`demoDebug` 三條回 None;語料格子總數是 257 | 〈名字規則〉;語料的預期照官方命名寫 |
| S6 | 用語法樹走主程式:收集函式本體裡出現名字 `_PITFALL_DIFF_TEST_PAT` 的函式 | 正好是 `_scan_test_path`、`_stack_changed_ok`、`_arch_code_file`、`_arch_alignment_hints` 四支;`_TEST_PAT` 與 `_CHOICE_COV_TEST_SRCSET_RE` 兩個名字在原始碼裡搜不到 | 〈逐個呼叫點〉九處改叫新函式;2026-12-17 盤點的直接使用點 |
| S6 | 把 `x = _PITFALL_DIFF_TEST_PAT` 或 `_PITFALL_DIFF_TEST_PAT.match(p)` 加進主程式原始碼文字的任一支其他函式(在記憶體裡改,不寫檔),跑同一段檢查 | 兩種寫法檢查都回報多出那支函式的名字 | 守衛要能翻紅;別名與換方法名都要抓得到(設計審第一輪正確性席) |
| S6 | 測試棧對照表裡 `rglob_under` 是 `src` 的每一棧、每個 `dirs` 列的資料夾名 | `_srcset_name_kind` 都回本機測試或裝置測試(現在是 `test`、`androidTest` 兩個名字) | 〈跟測試棧對照表的關係〉 |
| S6 | `_SRCSET_TEST_NAME_RE.pattern` | 等於〈名字規則〉那一節開頭寫的那條樣式字串,逐字相同(樣式裡有直線,不在表格裡重抄) | 〈名字規則〉:跟改名前的常數逐字相同 |
| S6 | 版型語料二十八條加預期值表 S1 的路徑,挑出 `_srcset_is_test_code` 為真的 | 每一條 `_rg_is_test_path` 都真、`_tg_kind` 都回測試 | 〈逐個呼叫點〉不改的那兩支:認的範圍包住 `_srcset_is_test_code` |
| S7 | 〈同步清單〉的筆記十項、程式註解與說明文字七處 | 每一處都有對應的改動;被改的守檔筆記各自 `lumos lint` 沒有錯誤;[[Systems/每支檔有家]] 改寫的合約行綁的測試照綠 | 〈同步清單〉 |
| S8 | 第一批實跑用的實驗專案副本(已有工具設定與圖譜);在有產品風味的模組的 `src/testDemo/kotlin/` 底下新增一支含 `GlobalScope.launch { }` 的 Kotlin 檔並提交;新版工具跑 `lumos pitfalls --diff <前一個提交>..HEAD` 與每支檔有家的檢查(`lumos doctor` 裡每支檔有家那一段) | 風險掃描的輸出沒有這支檔的情境段與棧別題;每支檔有家不點名它 | 〈逐個呼叫點〉各列的效果;實機驗收不在實跑範圍(副本沒有驗收設定,那一道由 S3 的函式層測試釘) |
| S8 | 同一個副本、同一個提交,用改之前的工具(主線 `1e7378ab1`)跑同兩件事 | 兩者至少一項點到這支檔(記下是哪幾項) | 〈為什麼〉:窄判法把變體測試原始碼集當正式碼 |

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| `test`、`androidTest` 後接大寫開頭的變體名=測試原始碼集 | 官方:本機測試在 `src/test`、可放 `src/testMyFlavor`;裝置測試在 `src/androidTest`、變體放 `src/androidTestVariantName`;建置外掛原始碼的前綴常數 | https://developer.android.com/studio/test/test-in-android-studio ;https://developer.android.com/studio/test/advanced-test-setup ;https://android.googlesource.com/platform/tools/base/+/refs/heads/studio-main/build-system/builder/src/main/java/com/android/builder/core/ComponentType.kt |
| Android 模組裡這兩個前綴開頭的資料夾不會是建置類型或產品風味的正式碼 | 建置外掛禁止建置類型與產品風味的名字以 `test`、`androidTest` 開頭(`checkName` 對兩個前綴各叫一次 `checkPrefix`,訊息樣板 `names cannot start with`);2026-12-17 兩個代理各自抓原始碼解碼後讀到同樣的片段(沒有逐字比對整檔)。這條禁令不涵蓋自訂原始碼集、純 JVM 測試套件、跨平台自訂目標 | https://android.googlesource.com/platform/tools/base/+/refs/heads/studio-main/build-system/gradle-core/src/main/java/com/android/build/gradle/internal/variant/AbstractVariantInputManager.kt |
| `testFixtures`、`screenshotTest` 當本機測試 | Gradle 的 Java 外掛:`src/testFixtures/java`(Android 外掛有同名的前綴常數與開關,資料夾名官方文件沒寫,是類推);截圖測試在主機端跑、程式放 `screenshotTest` 原始碼集(這是已停止維護的獨立外掛的寫法;新的測試套件寫法名字可自訂,官方範例 `uiTests` 這種不以 Test 結尾的認不到,列在〈實務隱患〉) | https://docs.gradle.org/current/userguide/java_testing.html ;https://developer.android.com/studio/preview/compose-screenshot-testing ;https://developer.android.com/studio/preview/compose-screenshot-testing-with-testsuites ;https://developer.android.com/studio/preview/test-suites |
| 小寫開頭、以 `Test` 結尾=測試原始碼集;以 `Main` 結尾=正式碼 | Kotlin 跨平台:預設原始碼集都以 Main 或 Test 結尾;Android 目標新版面 `androidUnitTest`、`androidInstrumentedTest`;Gradle 的 JVM 測試套件範例名 `integrationTest`、`functionalTest` | https://kotlinlang.org/docs/multiplatform/multiplatform-discover-project.html ;https://kotlinlang.org/docs/multiplatform/multiplatform-android-layout.html ;https://docs.gradle.org/current/userguide/jvm_test_suite_plugin.html |
| `androidHostTest` 本機、`androidDeviceTest` 裝置 | 新的 Android 跨平台外掛改名 | https://developer.android.com/kotlin/multiplatform/plugin |
| 用名字形狀,不逐個列名字;專案宣告留到後一半 | detekt 預設排除清單逐個列,2026-12-17 抓到的版本缺 `androidDeviceTest`、`testFixtures`、`screenshotTest` 與所有變體名;架構測試工具 Konsist 也看名字、而且更寬(名字含 test、不分大小寫就算);要讀建置模型的工具(Sonar)認不出時同樣要使用者手寫;本 repo 既有的 `_CHOICE_COV_TEST_SRCSET_RE` 已用形狀。設計審第一輪世界席判「方向:對」 | https://github.com/detekt/detekt/blob/main/detekt-core/src/main/resources/default-detekt-config.yml ;https://docs.konsist.lemonappdev.com/advanced/isolate-konsist-tests |
| 要求語言資料夾(`kotlin`、`java`)才認成測試碼 | 官方預設版面是 `src/<原始碼集>/java` 或 `kotlin`(文件裡的 `kotlin+java` 只是記號);資料夾位置可以用 `sourceSets` 改到任何地方,所以認不出時照原本判法 | https://developer.android.com/build/build-variants ;https://kotlinlang.org/docs/multiplatform/multiplatform-android-layout.html |
| 測試專用模組、自訂測試套件從路徑認不出(列〈不做〉) | 官方:測試專用模組的測試碼放 `src/main`;自訂測試套件名字任意 | https://developer.android.com/studio/test/advanced-test-setup ;https://developer.android.com/studio/preview/test-suites ;https://docs.gradle.org/current/userguide/jvm_test_suite_plugin.html |
| 每支檔有家:旁證照留、只放寬名字與正式碼原始碼集 | 2026-09-12 每支檔有家代碼審連三輪被「業務資料夾被當成測試」的反例打穿,定下「要有旁證、寧可過嚴」;[[Issues/各棧測試資料夾被當成要家]] 的決定「不動測試地圖的判定」 | [[Systems/每支檔有家]];[[Issues/各棧測試資料夾被當成要家]] |
| 每個呼叫點「原本的答案或新分類」 | 同上:原本認得的不變、只多認;疊一層的做法在 `_nodehome_is_test`(先問測試地圖再疊)與 `_choice_is_test`(先問每支檔有家再疊)已有先例 | [[Systems/每支檔有家]];[[Systems/規格閘]] |
| 新增告警閘、架構對齊與舊檔清單、測試地圖不跟著變寬 | 規則包裡只看測試碼的規則靠「測試原始碼集照樣送檢」才跑得到;舊檔清單的條款明訂含 `androidTest`、`testFixtures`;測試地圖有自己的規格與「不動」的決定 | [[Systems/pitfalls-code-loop]];[[Projects/Android協程與API寫法機械檢查標準_計劃]];[[Projects/Android目標架構開關與舊檔畢業_計劃]];[[Projects/檔案測試依賴地圖_計劃]] |

## 回退

- 怎麼退:整個提交 revert。這份不改任何帳或設定的格式,退版不用救資料。
- 升版與退版各有一次性的副作用:實機驗收的指紋範圍變了,`app_dirs` 底下有變體或跨平台測試原始碼集、而且沒寫 `exclude` 的專案,升級後第一次推送前判定會認不得舊的通過紀錄,要重跑一次實機;退版時同樣再一次。
- 什麼時候退:任何一個「Android 模組裡建置類型或產品風味的正式碼被當成測試而少查」的實例,而且資料夾名以 `test` 或 `androidTest` 開頭(這表示名字規則的官方依據不成立)。名字以 `Test` 結尾的風味被認錯不算退版條件:那是〈實務隱患〉已知的限制,處置是把後一半計劃的專案宣告提前。

## 實務隱患

- 會安靜少查的一種:產品風味或建置類型的名字剛好是小寫開頭、以 `Test` 結尾(例如 `abTest`),它的 `src/abTest/kotlin/…` 是正式碼,卻會被當成本機測試。建置外掛只禁前綴、不禁字尾,所以這種名字是合法的(設計審第一輪世界席搜公開專案沒找到實例,出現頻率判不準)。現有三支寬判法(測試防竄改、Room 守衛、選擇點)本來就有同一個誤認;這份擴到下面這些,後果逐項是:
  - 風險掃描那一家:不掃它的風險型樣、不出棧別題與情境題、不出決策列、不算角色、不提不可逆提示。風險分級不會因此變成 light(分級看的「有沒有程式檔」沒改),代碼審席照派,審查席照樣看得到這支檔的差異。
  - 每支檔有家:不要求它有家(它跟 `src/main` 同模組,旁證成立)。
  - 實機驗收(沒寫 `exclude` 的專案):改它不要求重跑實機;它所在的模組沒列進 `app_dirs` 時,漏列模組檢查也略過它。
  - 這一半沒有讓專案宣告例外的地方。實機驗收可以改成自己寫 `exclude`,但那個鍵一寫,預設排除就整個不用,專案得把每個測試原始碼集資料夾逐一列進去(前綴比對,沒有萬用字元);風險掃描與每支檔有家沒有反方向的逃生口。這種誤認不會留下任何訊息或帳,只能靠下面的回頭條件。
REVISIT:[when-status:Projects/Android多模組支援總路線_計劃=done][by:2027-03-31] 後一半計劃(專案宣告哪些原始碼集是正式碼、哪些模組是測試專用)上線了沒;沒有就在這裡寫卡在哪,並裁「以 Test 結尾」規則要不要收成固定名單
- 認不出來、照原本判法(多問,不少查)的:專案自己改過位置的原始碼資料夾;測試專用模組(測試碼在 `src/main`);名字不以 `Test` 結尾或含連字號的測試套件(`uiTests`、`smokeTests`、`it`、`e2e`、`integration-test`;其中 `uiTests` 是官方新版截圖測試文件自己的範例名);混合測試套件多一層的版面(`src/<套件名>/test/kotlin/…`);跨平台 Android 目標的變體原始碼集(`androidUnitTestDebug` 這種形狀,官方文件沒逐個列名);截圖測試的變體資料夾(`screenshotTestDebug`,放參考圖);風險掃描那一家另外不認:測試原始碼集底下不是 `kotlin` 或 `java` 的語言資料夾(`groovy`、`scala`,或直接把檔放在原始碼集底下)。
- 由左到右認到就停的邊角:頂層資料夾就叫 `src`、而它底下的模組資料夾名剛好是測試名的形狀(`src/testApp/src/main/…`),`_srcset_kind` 會在第一對就回本機測試。只有實機驗收預設排除會受影響(它不要求語言資料夾),方向是少重跑;正式的風味資料夾裡有叫 `src.test` 的套件、而且套件底下又有 `kotlin` 或 `java` 資料夾(`app/src/demo/kotlin/a/src/test/kotlin/X.kt`)會被風險掃描當測試。兩種形狀都沒有在公開專案看過,不處理。
- 架構對齊刻意不跟:變體與跨平台測試原始碼集的檔照舊會被拿去做架構對齊、照舊列進舊檔清單(多問)。
- 舊跨平台版面:`androidTest` 這個原始碼集名在 Kotlin 1.9 之前的跨平台版面指本機測試,這裡當裝置測試;這一半沒有閘依這個區別做事。
- 實機驗收指紋會變一次(見〈回退〉):升級後第一次推送會多一次重跑,訊息是既有的「找不到這一版的通過紀錄」,不會講原因是工具升級;寫進 [[Systems/android-e2e-acceptance]]。
- 設定檢查變嚴的一處:`choice.skip_dirs` 裡列了變體裝置測試資料夾(`…/src/androidTestDemo`)的專案,升級後那個鍵會被判不合法、這次不用(全部照挑,訊息會講原因)。那個鍵讀的是主線那一版的設定,所以要把刪掉那一項的改動先合進主線;合進去之前每個分支的推送都是全部照挑。方向是多查。
- 新增告警閘刻意不一致:風險掃描把這些檔當測試,新增告警閘照舊只把 `src/test` 當測試;理由見〈現況〉,後一半計劃改規則包樣式時一起收(總路線的後一半清單有列)。
- 已排除:金流:只改工具怎麼認檔,不碰金額與交易。
- 已排除:對外送出:不送出任何東西。
- 已排除:不可逆:不改資料與帳的格式;整個提交可 revert。
- 併發與資源:新函式是純字串運算,沒有共用狀態、不讀檔。
- 守衛面(碰得到):這份改的是幾道閘的「哪些檔不看」;方向是多跳過測試碼,少查的風險就是上面第一條,由 S5 的對照、S4 的不變清單與 S6 的守衛釘住範圍。

## 審計修正紀錄

r1(2026-12-17,5 席):39 條/blocking 6/三個根因都指向「放寬的位置與範圍」,改了設計形狀:測試地圖、架構對齊、送檢範圍函式不動,每支檔有家在旁證那一層放寬,名字規則改成跟既有正規式逐字相同。
席報告與收貨紀錄:`governance/review-reports/原始碼集分類統一判測試/`(`r1-*.md`)。

新增機制前的最小解對照(這一輪折入沒有新增設定鍵、帳欄、指令或旗標;反而拿掉了初稿的 `srcset` 參數):
- `_pitfall_diff_collect` 裡的區域函式 `scan_ok`:不加它的最小解是替 `_stack_changed_ok` 加參數(初稿),架構對齊席指出同一支函式會有兩個預設方向相反的旗標;區域函式不動共用函式。
- `_nodehome_layout` 第二格記的原始碼集變多:不改它的最小解是旁證只認 `src/main`,那樣跨平台模組(只有 `commonMain`)永遠拿不到旁證。

## 實作紀錄
