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
related:
  - "[[Projects/Android多模組支援總路線_計劃]]"
  - "[[Projects/Android多模組版型語料與基線_計劃]]"
---
# 原始碼集分類統一判測試_計劃

白話:工具裡有很多道檢查要先回答「這支檔是不是測試碼」,但各寫各的:有的只認 `src/test`,有的連 `src/androidTest` 都不認,有的認得跨平台與變體的測試資料夾。多模組、有產品風味或跨平台的 Android 專案因此被同一支檔問出不同答案:該跳過的測試被拿去問風險題、要求寫筆記、要求重跑實機;該被當測試的又進不了測試地圖。這份計劃加一支只看路徑的共用分類(回正式碼、本機測試、裝置測試),讓答得太窄的那幾道閘改問它。這是 [[Projects/Android多模組支援總路線_計劃]] 第二批的前一半;後一半(規則包的檔案樣式、讓專案宣告例外)另開計劃。

## 名詞

- **原始碼集**:Gradle 專案裡 `src/` 底下第一層的資料夾(`main`、`test`、`androidTest`、`commonTest`、`testDebug`…),名字決定裡面的碼是正式碼還是哪一種測試。
- **本機測試、裝置測試**:本機測試在開發機的 JVM 上跑(`src/test`);裝置測試要實機或模擬器(`src/androidTest`)。
- **變體**:建置類型(debug、release)與產品風味(demo、prod)的組合;各自可以有自己的原始碼集,名字是基本名後面接首字大寫的變體名(`testDemoDebug`、`androidTestDemo`)。
- **窄判法、寬判法**:現有判法裡,只認少數固定資料夾名的叫窄(風險掃描那一家、測試地圖、每支檔有家、實機驗收預設排除);照名字形狀認的叫寬(測試防竄改、Room 守衛、選擇點算覆蓋時跳過的資料夾)。選擇點挑行的那支介於中間。這份改的是四支窄的與中間那支;寬的三支裡只有「算覆蓋時跳過的資料夾」換成共用的名字規則(答案不變,只是不再自己留一份正規式)。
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
- 多問的後果:跨平台或有風味的專案,改測試會被出棧別題與情境題、被要求有家、被要求重跑實機。安靜少查的後果:測試地圖不把這些檔當測試,`testmap affected` 推不出它們。
- 2026-12-17 讀程式盤點:同一個問題有十幾個判斷點,答案至少五種(盤點結果見〈現況〉)。

- 舊否決對照(2026-12-17 讀 `lumos rejections`):[[Projects/選擇點存活處置提速_計劃]] 否決過「工具自己看資料夾名 `debug` 就排除」,理由是會誤排正式碼、而且除錯版資料夾本來就是正式碼的一種。這份不撞那一條:`test`、`androidTest` 開頭的名字有建置外掛的禁令保證不是正式碼;以 `Test` 結尾那一條沒有這種保證,是同一類風險,所以列進〈實務隱患〉第一條並排了後一半計劃的專案宣告。

PRIOR-ART: 最小解在工具自己這一層,名字規則借官方的組名方式與本 repo 已有的一條正規式。①Android 建置外掛的原始碼(`ComponentType.kt`)定了四個前綴:`test`、`androidTest`、`testFixtures`、`screenshotTest`,變體的原始碼集是前綴接首字大寫的變體名;同一份原始碼(`AbstractVariantInputManager.kt` 的 `checkName`)禁止建置類型與產品風味的名字以 `test` 或 `androidTest` 開頭——所以這兩個前綴開頭的資料夾不會是正式碼。②Kotlin 跨平台文件:預設原始碼集一律以 `Main` 或 `Test` 結尾(`commonTest`、`jvmTest`、`androidUnitTest`、`androidInstrumentedTest`);新的 Android 跨平台外掛改叫 `androidHostTest`、`androidDeviceTest`。③本 repo 的 `_CHOICE_COV_TEST_SRCSET_RE`(選擇點算覆蓋時跳過測試原始碼集)已經照這個形狀寫,這份把它升成共用的。④不採 detekt 預設排除清單那種逐個列名字的做法:2026-12-17 抓它的預設設定檔,清單沒有 `androidDeviceTest`、`testFixtures`、`screenshotTest` 與任何變體名(`**/test/**` 要整段等於 `test`),列舉會一直漏。⑤不採跑 Gradle 取專案模型:總路線〈不做〉已裁定推送前不跑 Gradle。來源網址在〈依據來源〉。

RETIRE-IF: 這支共用分類在治理帳與問題單裡連續出現兩筆「把正式碼認成測試」的回報(產品風味名以 Test 結尾、或自訂資料夾),而後一半計劃的專案宣告還沒上線——就把「以 Test 結尾」那條規則收成固定名單。整支分類的撤除條件:工具改成讀專案自己宣告的原始碼集清單(後一半計劃或之後)而且宣告涵蓋了這裡的每個呼叫點。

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
| `_nodehome_is_test` | 每支檔有家(含路由證據)、重讀筆記補測試檔、存量漂移的測試語料與名字查找;不帶版面資訊時給風險分級判「有沒有程式檔」 | 上一支,再加 `src/test`、`src/androidTest`(名單從測試棧對照表推;要同模組 `src/main` 有同副檔名);另有跟 Gradle 無關的兩條(頂層資料夾以 `Tests` 這類結尾的 Swift、C# 版面;副檔名不在測試地圖清單的,套同一組目錄與檔名規則),這份不動 | 窄 |
| `_e2e_default_excluded` | 實機驗收的指紋範圍、推送前判定、漏列模組檢查 | 只認 `src/test`、`src/androidTest` | 窄 |
| `_choice_is_test` | 選擇點挑行、守衛測試所在檔、沒看的檔、細節出處掃測試寫死的值(`_so_scan_new`)、`choice.skip_dirs` 的設定檢查(`_choice_skip_dir_ok`:不准把測試原始碼集列進去) | 上面第三支,再加 `src/` 下一段以 `Test` 結尾或以 `test` 開頭、路徑段 `testing`、`test-utils` | 中:漏 `androidTestDemo` 這種 |
| `_rg_is_test_path`、`_tg_kind` | Room 守衛、測試防竄改 | `src/` 下一段以 `test`、`androidTest` 開頭或以 `Test` 結尾 | 寬 |
| `_CHOICE_COV_TEST_SRCSET_RE` | 選擇點算覆蓋時跳過的資料夾 | `test`、`androidTest` 後面可接大寫開頭的字,或小寫開頭、`Test` 結尾 | 寬 |

新增告警閘有一個要小心的現況:它用第一支判法決定哪些檔不交給規則檢查工具,所以目前只有 `src/test` 不送檢(專案把 `lint_new.include_test_paths` 設成含 `kt` 才送),其他測試原始碼集照樣送檢——規則包裡「只看測試碼」的規則就是靠這個才跑得到。

## 範圍

1. 共用分類:新增 `_srcset_name_kind`(原始碼集名 → 種類)、`_srcset_kind`(路徑 → 種類)、`_srcset_is_test_code`(路徑 → 是不是放在預設版面裡的 Kotlin 或 Java 測試碼)。規則見〈做法〉的〈名字規則〉。[[Systems/gradle模組認法]]
2. 窄判法改問共用分類,一律是「原本說是測試,或共用分類說是測試」:風險掃描那一家(新函式 `_scan_test_path` 取代十處:直接用 `_PITFALL_DIFF_TEST_PAT` 的九處,加不可逆提示用別名 `_TEST_PAT` 的一處)、`_testmap_is_test`、`_e2e_default_excluded`、`_choice_is_test`;`_choice_cov_test_srcset` 的正規式換成共用的名字規則。每支檔有家經由測試地圖那一支跟著變寬。逐點的改法與效果見〈做法〉的〈逐個呼叫點〉。[[Systems/pitfalls-code-loop]]、[[Systems/每支檔有家]]、[[Systems/android-e2e-acceptance]]、[[Systems/規格閘]]
3. 新增告警閘的送檢範圍不變:`_stack_changed_ok` 多一個參數讓新增告警閘的兩個呼叫端照舊只用字面樣式。[[Systems/pitfalls-code-loop]]
4. 防再散開:測試釘住直接用 `_PITFALL_DIFF_TEST_PAT` 的地方只剩列名的幾處、兩支沒改的寬判法認的範圍包住共用分類認的;版型語料把「是不是測試」的已知答錯清單清空,另加一欄驗三分法。[[Systems/gradle模組認法]]
5. 筆記同步:上面五篇守檔筆記各補一段;總路線第二批改成前後兩半並標前一半完成;第一批後半計劃的一句措辭改準(見〈筆記同步清單〉)。
6. 實跑:在多模組實驗專案的副本上各改一支變體測試原始碼集裡的檔,跑風險分級、每支檔有家、實機驗收推送前判定,結果寫成驗證紀錄。

## 做法

### 名字規則(範圍 1)

`_srcset_name_kind(name)`:整個名字照下面順序比(大小寫有別),第一個中的就是答案,都不中回 None。

| 順序 | 種類 | 名字形狀 | 例 |
|---|---|---|---|
| 1 | 正式碼 | `main`;或小寫字母開頭、後面只有英數字、以 `Main` 結尾 | `main`、`commonMain`、`androidMain` |
| 2 | 裝置測試 | `androidTest`,後面可以接「大寫字母開頭的一串字」;或正好是 `androidInstrumentedTest`、`androidDeviceTest`、`androidAndroidTest` | `androidTest`、`androidTestDemo`、`androidDeviceTest` |
| 3 | 本機測試 | `test`,後面可以接「大寫字母開頭的一串字」;或小寫字母開頭、後面只有英數字、以 `Test` 結尾 | `test`、`testDemoDebug`、`testFixtures`、`commonTest`、`androidUnitTest`、`androidHostTest`、`screenshotTest`、`sharedTest` |

「大寫字母開頭的一串字」沿用現有正規式的寫法(一個 A 到 Z,後面接任意個字元類 `\w` 的字)。`debug`、`demo`、`demoDebug`、`latest`、`contest`、`Test`、`tests`、`testing`、`testutil` 都回 None。順序 2、3 合起來認的名字,跟現有的 `_CHOICE_COV_TEST_SRCSET_RE` 完全相同(這份只是把它分成兩種、再加正式碼那一條);截圖測試的變體資料夾(`screenshotTestDebug`)不認:官方文件說那裡放的是參考圖,建置外掛怎麼替它的程式碼組名沒查到原始碼。

`_srcset_kind(rel)`:把路徑照 `/` 切段,由左到右找「這一段是 `src`、下一段存在、再下一段也存在」的位置,把下一段交給 `_srcset_name_kind`;第一個不是 None 的答案就回。都沒有回 None。由左到右、認到就停的理由:`app/src/main/java/a/src/test/X.kt`(正式碼裡叫 `src.test` 的套件)停在 `main`;頂層資料夾就叫 `src` 的專案(`src/app/src/test/…`)第一對的 `app` 不認得、繼續往右。

`_srcset_is_test_code(rel)`:同一個走法,但只有下面四件都成立才回真——①第一個認得的種類是本機測試或裝置測試;②檔名以 `.kt` 或 `.java` 結尾(大小寫有別,跟測試防竄改的判法一致);③原始碼集名的下一段正好是 `kotlin` 或 `java`(官方預設的語言資料夾);④語言資料夾底下還有至少一段(檔在它裡面)。其他一律回假。要第三件的理由:傳統 Java 版面把 `src` 當原始碼根、頂層套件直接放底下(`src/loadTest/Runner.java` 是套件 `loadTest` 的正式碼),不看語言資料夾會認錯;專案自己改了資料夾位置的,官方文件說可以改到任何地方,從路徑本來就認不出來,回假=照原本的判法,不變差。

三支都只做字串運算,不讀檔、不看設定。

### 逐個呼叫點(範圍 2、3)

原則:每一處的新答案=「原本的答案,或共用分類說是測試」。所以原本認得的測試一支不少,只會多認。

| 呼叫點 | 改法 | 多認出來的檔,效果是 |
|---|---|---|
| 風險掃描那一家 | 新增 `_scan_test_path(rel)`:`_PITFALL_DIFF_TEST_PAT` 中,或 `_srcset_is_test_code(rel)` 為真。下面十處改叫它(九處原本直接 `.search`;不可逆提示那一處原本用別名 `_TEST_PAT`,別名拿掉):不可逆提示(`_scan_diff_for_irreversible_hints`)、`_impact_decision_rows`、`_stack_platform_excluded`、`_review_role_changed_files`、`_kt_sit_path_ok`(本體變成「不是 `_scan_test_path` 而且 `_stack_changed_ok`」)、`_arch_code_file`、`_pitfall_diff_collect` 的三處、`cmd_impact` | 不掃風險型樣、不出棧別題與情境題、不出決策列、不算角色、不做架構對齊、不提不可逆提示(跟現在 `src/test` 裡的檔同待遇) |
| `_stack_changed_ok` | 多一個參數 `srcset`(預設真):測試判定=字面樣式中,或(`srcset` 為真而且 `_srcset_is_test_code` 為真);`keep_test_ext` 照舊蓋過。新增告警閘的兩個呼叫端(`_lint_wt_pairs`、`_lint_new_tools`)傳假 | 風險掃描的改動行收集跟上一列一致;新增告警閘完全不變(範圍 3) |
| `_testmap_is_test` | 副檔名在清單裡之後,原本的判法都不中時,再問 `_srcset_is_test_code` | 測試地圖把它歸成測試;每支檔有家不要求它有家;重讀筆記把它當補進來的測試檔;存量漂移把它放進測試語料;只改這類檔的改動在風險分級算「沒有程式檔」(跟現在只改 `src/test` 同待遇) |
| `_e2e_default_excluded` | 原本的條件,或 `_srcset_kind` 回本機測試或裝置測試(不限副檔名、不要求語言資料夾:測試原始碼集裡的資源檔也不進 App) | 沒寫 `exclude` 的專案:這些檔不進實機驗收的指紋範圍,只改它們不用重跑實機;因為不要求語言資料夾,`src/loadTest/Runner.java` 這種傳統版面的路徑在這一道也會被排除(實機驗收只用在 Android 專案,那裡 `src/` 下一層就是原始碼集) |
| `_choice_is_test` | 看 `src/` 下一段的那個條件多一項:`_srcset_name_kind` 回本機測試或裝置測試 | `androidTestDemo` 這種不再被挑選擇點;守衛測試放在這種資料夾時找得到所在檔;細節出處把它當測試檔掃;`choice.skip_dirs` 裡若列了 `…/src/androidTestDemo` 這種項目,設定檢查會從接受變成拒絕(既有的處理:整個鍵這次不用、全部照挑,並印原因)——測試原始碼集本來就不該列在那裡 |
| `_choice_cov_test_srcset` | `_CHOICE_COV_TEST_SRCSET_RE` 拿掉,改問 `_srcset_name_kind` 回本機測試或裝置測試 | 沒有:認的名字跟舊正規式完全相同,只是不再自己留一份 |

`_nodehome_in_stack_test_dir` 不改:它原本那條(`src/test`、`src/androidTest` 加同模組 `src/main` 有同副檔名)留著,給沒有語言資料夾的舊版面用。

不改的(留在各自的呼叫端,理由):

- `_rg_is_test_path`、`_tg_kind`:本來就寬,而且比共用分類多認(不限副檔名、`test` 開頭不要求接大寫);測試防竄改寧可多認。範圍 4 的測試釘住「`_srcset_is_test_code` 說是測試碼的,這兩支也說是」。
- `_arch_tpl_konsist_test`:它是在模仿架構測試工具 Konsist 自己的判法,不是我們的判法。
- `_detect_test_dir`(測試骨架找資料夾):總路線排在第三批。
- `_arch_alignment_hints` 挑對照檔時只看檔名的那一處、`_so_unmarked_test`、獨立腳本的測試品質掃描:判的不是原始碼集。
- 規則包裡的檔案樣式、測試專用模組與名字撞到時的專案宣告:後一半計劃。

### 既有測試要跟著改的(範圍 2、4)

- `t_android_layout_corpus`:「風險掃描」那一欄改問 `_scan_test_path`;「是不是測試」的已知答錯清單清空(現在是六十格:風險掃描與測試地圖各十五個原始碼集名、每支檔有家與實機驗收各十四個、選擇點兩個);加「原始碼集種類」一欄,格子總數加二十七。
- `t_kt_situation_segments`:它讀主程式原始碼,斷言 `_kt_sit_path_ok` 本體那串條件的字面只出現一次;字面跟著改成新的寫法(`not _scan_test_path(rel) and _stack_changed_ok(rel, skip)`),斷言的意思不變。
- 其他直接拿 `_PITFALL_DIFF_TEST_PAT` 驗字面樣式的測試(`t_pitfalls_test_pat_js_conventions` 這一類)不動:常數本身沒改。

### 新增告警閘不變怎麼釘(範圍 3;S4)

S4 是維持既有行為,不進預期值表;測試照下面四組釘(第一、二組的答案是 2026-12-17 用改之前的程式實算的):

- `include_test_paths` 是空的;問 `_stack_changed_ok(檔, 略過集合, 設定值, srcset=False)`,檔依序是 `app/src/test/kotlin/a/T.kt`、`app/src/androidTest/kotlin/a/T.kt`、`shared/src/commonTest/kotlin/a/T.kt`、`app/src/testDebug/kotlin/a/T.kt`:假、真、真、真(字面樣式只中 `src/test` 那一條)。
- 同上但 `include_test_paths` 含 `kt`:四支都真。
- 同樣四支檔問 `_stack_changed_ok(檔)`(不帶 `srcset`,風險掃描的問法):四支都假。
- 讀主程式原始碼,`_lint_wt_pairs` 與 `_lint_new_tools` 裡呼叫 `_stack_changed_ok` 的地方都帶 `srcset=False`;其他呼叫端都沒帶。

### 效能

三支都是對路徑切段後線性掃一次;呼叫點原本就逐檔呼叫,不多開迴圈。實作後用十萬條路徑量一次 `_scan_test_path` 與 `_srcset_kind` 的總時間,記進實作紀錄(預期各在一秒內)。

### 筆記同步清單(範圍 5)

- [[Systems/gradle模組認法]]:新增一節講共用分類的名字規則、三支函式各自的用途、認不出的四種情況(見〈實務隱患〉)。
- [[Systems/pitfalls-code-loop]]:講 `_PITFALL_DIFF_TEST_PAT` 的那一段補「另外問共用分類」、新增告警閘為什麼不跟。
- [[Systems/每支檔有家]]:測試資料夾豁免那兩行補「經由測試地圖那一支多認預設版面的測試原始碼集」。
- [[Systems/android-e2e-acceptance]]:預設排除的說明改成新範圍,補「升級後指紋會變一次」。
- [[Systems/規格閘]]:選擇點測試判法補一句。
- [[Projects/Android多模組支援總路線_計劃]]:第二批拆前後兩半、前一半標完成;〈依據來源〉的原始碼集名單那一列補這份的兩個原始碼出處;第一批後半那一行的描述不用動(已寫完成)。
- [[Projects/選擇點與人裁依模組換指令_計劃]]:〈依據來源〉與回頭條件裡「每次建置都要帶」那個說法只對命令列帶法成立,改成「用命令列帶時每次建置都要帶」(那份計劃代碼審第三輪放行的那一條,兩處;只改措辭)。

## 不做

- 不讀建置檔、不跑 Gradle、不看專案設定:這一半只看路徑。
- 不處理測試專用模組(效能基準、基準設定檔模組,測試碼放在 `src/main`)與專案自己改過位置的原始碼資料夾:從路徑認不出來,後一半計劃用專案宣告處理。
- 不處理自訂名字的測試套件(名字不以 `Test` 結尾的,例如 `uiTests`):同上。
- 不改規則包的檔案樣式。
- 不改新增告警閘的送檢範圍。
- 不讓任何一道閘依「本機測試或裝置測試」分流:三分法這一半只由語料釘住,第三批(測試骨架)與第五批(任務名)才用。
- 不把舊跨平台版面的歧義分清楚:舊版面裡 `androidTest` 這個原始碼集名指的是本機測試,這裡一律當裝置測試(官方新版面從 Kotlin 1.9 起是預設);這一半沒有閘依這個區別做事,所以不影響結果。

## 驗收條款

- [S1] 當一個原始碼集名或一條路徑交給共用分類時,`_srcset_name_kind`、`_srcset_kind`、`_srcset_is_test_code` 應 照〈名字規則〉回答:預期值表 S1 各列 [test:t_srcset_kind] [scope:1]
- [S2] 當版型語料的二十七條路徑交給七支判斷時,「是不是測試」那張表 應 沒有任何格子答錯(已知答錯清單在這張表是空的),新增的「原始碼集種類」一欄 應 對每條路徑回預期的種類(語料標正式碼的回正式碼或 None) [test:t_android_layout_corpus] [scope:2,4]
- [S3] 當改動落在預設版面的變體或跨平台測試原始碼集裡的 Kotlin 檔時,風險掃描 不應 對它報風險型樣與棧別題、情境題 不應 出它的段、測試地圖 應 把它歸成測試、每支檔有家 不應 要求它有家、實機驗收(沒寫 `exclude`)不應 把它算進範圍、選擇點 不應 挑它的行、選擇點算覆蓋時 應 跳過那個資料夾:預期值表 S3 各列 [test:t_srcset_callers] [scope:2]
- [S4] 當新增告警閘決定哪些檔交給規則檢查工具時,結果 應 跟改之前相同(〈新增告警閘不變怎麼釘〉四組):`src/test` 裡的 Kotlin 檔在 `include_test_paths` 沒設時不送、設了含 `kt` 時送;`src/androidTest`、`src/commonTest`、`src/testDebug` 裡的 Kotlin 檔不管有沒有設都送 [test:t_srcset_lint_new_same] [keeps] [scope:3]
- [S5] 當路徑不是預設版面的測試原始碼集時,改過的每支判斷 應 跟改之前答得一樣(唯一的例外是預期值表 S5 第一列點名的那一格:沒有語言資料夾的路徑在實機驗收預設排除改答真):預期值表 S5 各列(正式碼裡的 `testing` 套件、檔名像測試的正式碼、名字只是含 test 的風味、測試資料夾裡別種語言的檔、沒有語言資料夾的版面、正式碼底下剛好叫 `src/test` 的套件);而且對版型語料與這些路徑,每支判斷改之前說是測試的 應 仍說是測試 [test:t_srcset_only_widens] [scope:1,2]
- [S6] 當有人在主程式新增一處直接用 `_PITFALL_DIFF_TEST_PAT` 判測試的程式時,守衛測試 應 翻紅並點名(允許的只有 `_scan_test_path`、`_stack_changed_ok`、挑對照檔只看檔名的那一處;不可逆提示裡原本的別名 `_TEST_PAT` 拿掉、改叫 `_scan_test_path`);`_CHOICE_COV_TEST_SRCSET_RE` 不應 還在;對版型語料與預期值表 S1 的每條路徑,`_srcset_is_test_code` 說是測試的,`_rg_is_test_path` 應 也說是,而且副檔名是 `.kt` 或 `.java` 時 `_tg_kind` 應 回測試 [test:t_srcset_single_source] [scope:4]
- [S7] 當實作完成時,〈筆記同步清單〉列的每一處 應 都改到 [manual:實作後逐處打開核對,結果記進本計劃實作紀錄] [scope:5]
- [S8] 當實驗專案的副本裡改了一支變體測試原始碼集的 Kotlin 檔時,風險分級的輸出 不應 列它的風險型樣與題目、每支檔有家 不應 點名它、實機驗收的推送前判定 不應 因為它要求重跑;同一個副本用改之前的工具跑,三者至少有一項會點到它 [manual:在實驗專案副本實跑新舊兩版,輸出重點寫成驗證紀錄並用 plan_refs 連回本計劃] [scope:6]

## 預期值表

這張表每改一次都要重新簽核(`lumos signoff <計劃> --expected`)。

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | `_srcset_name_kind` 收 `main`、`commonMain`、`androidMain` | 都回正式碼 | 本計劃〈名字規則〉順序 1;Kotlin 跨平台文件:預設原始碼集以 Main 或 Test 結尾 |
| S1 | `_srcset_name_kind` 收 `androidTest`、`androidTestDemo`、`androidTestDemoDebug`、`androidInstrumentedTest`、`androidDeviceTest`、`androidAndroidTest` | 都回裝置測試 | 〈名字規則〉順序 2;Android 官方:裝置測試放 `src/androidTest`、變體放 `src/androidTestVariantName`;新外掛文件的 `androidDeviceTest` |
| S1 | `_srcset_name_kind` 收 `test`、`testDebug`、`testDemoDebug`、`testFixtures`、`testFixturesDebug`、`commonTest`、`jvmTest`、`iosSimulatorArm64Test`、`androidUnitTest`、`androidHostTest`、`screenshotTest`、`sharedTest`、`integrationTest` | 都回本機測試 | 〈名字規則〉順序 3;建置外掛原始碼 `ComponentType.kt` 的四個前綴;跨平台與新外掛文件 |
| S1 | `_srcset_name_kind` 收 `debug`、`demo`、`demoDebug`、`release`、`latest`、`contest`、`Test`、`tests`、`testing`、`testutil`、`androidtest`、`androidTestdemo`、`screenshotTestDebug`、空字串 | 都回 None | 〈名字規則〉:大小寫有別;`test` 與 `androidTest` 後面只能接大寫開頭;小寫開頭、`Test` 結尾才算 |
| S1 | `_srcset_kind` 收 `app/src/testDemo/kotlin/a/T.kt`;`app/src/androidTestDemo/res/raw/x.json`;`shared/src/commonMain/kotlin/a/C.kt`;`src/commonTest/kotlin/a/T.kt` | 依序:本機測試;裝置測試;正式碼;本機測試 | 〈名字規則〉`_srcset_kind`:不限副檔名;模組就在專案根時 `src` 是第一段 |
| S1 | `_srcset_kind` 收 `app/src/main/java/a/src/test/X.kt`;`src/app/src/test/kotlin/X.kt`;`app/src/demo/kotlin/a/D.kt`;`app/src/test`;`notes/readme.md` | 依序:正式碼;本機測試;None;None;None | 〈名字規則〉:由左到右認到就停;不認得的名字往右繼續;`src` 後面要有兩段(原始碼集名、它底下至少一段) |
| S1 | `_srcset_kind` 收 `app/src/test/X.kt` | 本機測試(`src` 後面有 `test` 與 `X.kt` 兩段) | 〈名字規則〉`_srcset_kind` 的段數條件 |
| S1 | `_srcset_is_test_code` 收 `app/src/testDemo/kotlin/a/T.kt`、`shared/src/commonTest/kotlin/a/T.kt`、`app/src/androidTestDemo/java/a/T.java`、`core/money/src/testFixtures/kotlin/a/Fx.kt` | 都回真 | 〈名字規則〉四件條件 |
| S1 | `_srcset_is_test_code` 收 `app/src/test/X.kt`(沒有語言資料夾);`app/src/test/kotlin`(語言資料夾底下沒東西);`app/src/androidTest/kotlin/a/helper.py`;`app/src/androidTestDemo/res/raw/x.json`;`app/src/main/kotlin/a/ATest.kt`;`app/src/main/java/a/src/test/java/X.kt`;`src/loadTest/Runner.java`;`app/src/test/resources/a/T.kt`;`app/src/test/java/a/T.KT`;`app/src/screenshotTestDebug/kotlin/a/T.kt` | 都回假 | 〈名字規則〉四件條件;傳統 Java 版面的理由 |
| S3 | 一個提交在 `shared/src/commonTest/kotlin/a/CTest.kt` 新增一行會中風險型樣的 Kotlin(`GlobalScope.launch { }`),另在 `shared/src/commonMain/kotlin/a/C.kt` 新增同一行;跑風險掃描的收集 | 風險型樣與棧別題只指到 `commonMain` 那支;`commonTest` 那支不出現 | 〈逐個呼叫點〉風險掃描那一家 |
| S3 | `_kt_sit_path_ok` 收 `app/src/testDebug/kotlin/a/T.kt`、`app/src/androidTest/kotlin/a/T.kt`、`app/src/main/kotlin/a/A.kt` | 假、假、真 | 同上;情境題與選擇點共用這一支 |
| S3 | `_testmap_classify` 收 `app/src/androidTest/kotlin/a/UiTest.kt`、`shared/src/jvmTest/kotlin/a/J.kt`、`app/src/main/kotlin/a/A.kt` | 前兩支在測試那一堆、第三支在正式碼那一堆 | 〈逐個呼叫點〉`_testmap_is_test` |
| S3 | `_nodehome_is_test` 收 `shared/src/commonTest/kotlin/a/CTest.kt`,版面資訊給空的 | 真 | 〈逐個呼叫點〉:經由測試地圖那一支,不需要 `src/main` 的旁證 |
| S3 | 實機驗收設定 `app_dirs` 是 `app`、沒寫 `exclude`;`_e2e_scope_hit` 收 `app/src/testDemo/kotlin/a/T.kt`、`app/src/androidTestDemo/res/raw/x.json`、`app/src/demo/kotlin/a/D.kt` | 在不在範圍:否、否、是 | 〈逐個呼叫點〉`_e2e_default_excluded` |
| S3 | 同上但設定寫了 `exclude` 是空清單 | 三支都在範圍 | 既有規則:寫了 `exclude` 就不用預設排除 |
| S3 | `_choice_is_test` 收 `app/src/androidTestDemo/kotlin/a/T.kt`,版面資訊給空的 | 真 | 〈逐個呼叫點〉`_choice_is_test` |
| S3 | `_choice_skip_dir_ok` 收 `app/src/androidTestDemo`;收 `app/src/debug` | 前者回 None(不合法);後者照舊回段的清單 | 〈逐個呼叫點〉`_choice_is_test` 那一列的設定檢查 |
| S3 | `_choice_cov_test_srcset` 收上一層是 `<根>/app/src`、名字 `androidTestDemo`;同一層名字 `demo`;上一層就是根本身、名字 `test` | 真;假;假 | 〈逐個呼叫點〉;「上一層叫 src 而且不是根本身」的既有條件不變 |
| S5 | 新舊兩版各問風險掃描那一家(`_scan_test_path` 對舊的字面樣式)、測試地圖、每支檔有家、實機驗收預設排除、選擇點:`app/src/main/java/a/testing/TestHelper.kt`;`app/src/main/java/a/Contest.kt`;`app/src/latest/kotlin/a/L.kt`;`app/src/androidTest/kotlin/a/helper.py`;`src/loadTest/Runner.java`;`app/src/main/java/a/src/test/java/X.kt`;`benchmark/src/main/java/a/StartupBenchmark.kt`;每支檔有家與選擇點的版面資訊用這七條加 `app/src/main/java/a/A.kt`、`app/src/main/b.py` 算 | 五支判斷依序(風險掃描、測試地圖、每支檔有家、實機驗收預設排除、選擇點)對七條路徑的答案:第一條 假假假假真;第二、三、七條 全假;第四條 假假假真真;第五條 假假假真真;第六條 全真。除了第五條的實機驗收那一格(改之前是假,改後是真:這一格不要求語言資料夾),其餘三十四格跟 2026-12-17 用改之前的程式實算的答案相同 | 〈逐個呼叫點〉的原則;2026-12-17 實算;第五條那一格的理由見〈逐個呼叫點〉`_e2e_default_excluded` |
| S5 | 版型語料二十七條加上一列的七條,逐條比:改之前的判法(字面樣式、舊的排除條件,寫成測試裡的對照函式)說是測試的 | 新判法也說是測試 | 〈逐個呼叫點〉的原則 |
| S2 | 版型語料二十七條路徑 × 七支判斷(風險掃描那一欄改問 `_scan_test_path`);已知答錯清單 | 「是不是測試」這張表的已知答錯清單是空的(原本的六十格都移走:風險掃描與測試地圖各十五個原始碼集名、每支檔有家與實機驗收各十四個、選擇點兩個),沒有格子答錯;其他四張表(任務名、模組是不是 Android、筆記裡的路徑、模組與資料夾互轉)的已知答錯清單不變 | [[Projects/Android多模組版型語料與基線_計劃]]:修掉一格就從清單移走;那四張表歸總路線第三、五批 |
| S2 | 語料新增一欄:`_srcset_kind` 對二十七條路徑 | 語料標本機測試的十三條回本機測試、標裝置測試的五條回裝置測試;標正式碼的九條裡 `main`、`commonMain`、`androidMain` 開頭原始碼集的六條回正式碼,`demo`、`debug`、`demoDebug` 三條回 None;語料格子總數多二十七 | 〈名字規則〉;語料的預期照官方命名寫 |
| S6 | 主程式原始碼裡出現 `_PITFALL_DIFF_TEST_PAT.search(` 的函式(用語法樹找,不用字串切) | 正好是 `_scan_test_path`、`_stack_changed_ok`、`_arch_alignment_hints` 三支;`_TEST_PAT` 這個別名與 `_CHOICE_COV_TEST_SRCSET_RE` 在原始碼裡搜不到 | 〈逐個呼叫點〉列的十處改叫新函式;2026-12-17 盤點的直接使用點 |
| S6 | 把一行 `if _PITFALL_DIFF_TEST_PAT.search(x): pass` 加進主程式原始碼文字的任一支其他函式(在記憶體裡改,不寫檔),跑同一段檢查 | 檢查回報多出那支函式的名字 | 守衛要能翻紅 |
| S6 | 版型語料二十七條加預期值表 S1 的路徑,挑出 `_srcset_is_test_code` 為真的 | 每一條 `_rg_is_test_path` 都真、`_tg_kind` 都回測試 | 〈逐個呼叫點〉不改的那兩支:認的範圍包住共用分類 |
| S7 | 〈筆記同步清單〉七處 | 每一處都有對應的改動;五篇守檔筆記各自 `lumos lint` 沒有錯誤 | 〈筆記同步清單〉 |
| S8 | 實驗專案副本;在一個有產品風味的模組的 `src/testDemo/kotlin/` 底下新增一支含 `GlobalScope.launch` 的 Kotlin 測試檔並提交;新版工具跑風險分級、每支檔有家、實機驗收的推送前判定 | 風險分級不列這支檔的型樣與題目;每支檔有家不點名它;實機驗收不因它要求重跑(那個模組在 `app_dirs` 裡、沒寫 `exclude` 時) | 〈逐個呼叫點〉各列的效果 |
| S8 | 同一個副本、同一個提交,用改之前的工具(主線 1e7378ab1)跑同三件事 | 三者至少一項點到這支檔(記下是哪幾項) | 〈為什麼〉:窄判法把變體測試原始碼集當正式碼 |

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| `test`、`androidTest` 後接大寫開頭的變體名=測試原始碼集 | 官方:本機測試在 `src/test`、可放 `src/testMyFlavor`;裝置測試在 `src/androidTest`、變體放 `src/androidTestVariantName`;建置外掛原始碼的前綴常數 | https://developer.android.com/studio/test/test-in-android-studio ;https://developer.android.com/studio/test/advanced-test-setup ;https://android.googlesource.com/platform/tools/base/+/refs/heads/studio-main/build-system/builder/src/main/java/com/android/builder/core/ComponentType.kt |
| 這兩個前綴開頭的資料夾不會是正式碼 | 建置外掛禁止建置類型與產品風味的名字以 `test`、`androidTest` 開頭(`checkName` 對兩個前綴各查一次,訊息樣板 `names cannot start with`);2026-12-17 由調研代理轉述原始碼片段,沒取得整檔 | https://android.googlesource.com/platform/tools/base/+/refs/heads/studio-main/build-system/gradle-core/src/main/java/com/android/build/gradle/internal/variant/AbstractVariantInputManager.kt |
| `testFixtures`、`screenshotTest` 當本機測試 | Gradle:`src/testFixtures/java`;截圖測試在主機端跑、放 `screenshotTest` 原始碼集 | https://docs.gradle.org/current/userguide/java_testing.html ;https://developer.android.com/studio/preview/compose-screenshot-testing |
| 小寫開頭、以 `Test` 結尾=測試原始碼集;以 `Main` 結尾=正式碼 | Kotlin 跨平台:預設原始碼集都以 Main 或 Test 結尾;Android 目標新版面 `androidUnitTest`、`androidInstrumentedTest` | https://kotlinlang.org/docs/multiplatform/multiplatform-discover-project.html ;https://kotlinlang.org/docs/multiplatform/multiplatform-android-layout.html |
| `androidHostTest` 本機、`androidDeviceTest` 裝置 | 新的 Android 跨平台外掛改名 | https://developer.android.com/kotlin/multiplatform/plugin |
| 用名字形狀,不逐個列名字 | detekt 預設排除清單逐個列,2026-12-17 抓到的版本缺 `androidDeviceTest`、`testFixtures`、`screenshotTest` 與所有變體名;本 repo 既有的 `_CHOICE_COV_TEST_SRCSET_RE` 已用形狀 | https://github.com/detekt/detekt/blob/main/detekt-core/src/main/resources/default-detekt-config.yml |
| 要求語言資料夾(`kotlin`、`java`)才認成測試碼 | 官方預設版面是 `src/<原始碼集>/java` 或 `kotlin`;資料夾位置可以用 `sourceSets` 改到任何地方,所以認不出時照原本判法 | https://developer.android.com/build/build-variants |
| 測試專用模組、自訂測試套件從路徑認不出(列〈不做〉) | 官方:測試專用模組的測試碼放 `src/main`;自訂測試套件名字任意 | https://developer.android.com/studio/test/advanced-test-setup ;https://developer.android.com/studio/preview/test-suites ;https://docs.gradle.org/current/userguide/jvm_test_suite_plugin.html |
| 每個呼叫點「原本的答案或新分類」 | 2026-09-12 每支檔有家代碼審連三輪被「業務資料夾被當成測試」的反例打穿([[Systems/每支檔有家]]);只多認結構完全符合預設版面的,原本的旁證規則不動 | [[Systems/每支檔有家]] |
| 新增告警閘不跟著變寬 | 2026-12-17 讀程式:規則包裡只看測試碼的規則靠「測試原始碼集照樣送檢」才跑得到;`include_test_paths` 的註解寫明只接在這一道 | [[Systems/pitfalls-code-loop]];[[Projects/Android協程與API寫法機械檢查標準_計劃]] |

## 回退

- 怎麼退:整個提交 revert。這份不改任何帳或設定的格式,退版不用救資料。
- 退版與升版各有一次性的副作用:實機驗收的指紋範圍變了,`app_dirs` 底下有變體或跨平台測試原始碼集、而且沒寫 `exclude` 的專案,升級後第一次推送前判定會認不得舊的通過紀錄,要重跑一次實機;退版時同樣再一次。測試地圖的索引是建出來的檔,升或退之後重建一次(`lumos testmap build`)。
- 什麼時候退:任何一個「正式碼被當成測試而少查」的實例,而且路徑符合預設版面、名字以 `test` 或 `androidTest` 開頭(這表示名字規則的官方依據不成立)。名字以 `Test` 結尾的風味被認錯不算退版條件:那是〈實務隱患〉已知的限制,處置是那個專案先用各道閘自己的設定避開(實機驗收寫 `exclude`),並把後一半計劃提前。

## 實務隱患

- 會安靜少查的一種:產品風味或建置類型的名字剛好是小寫開頭、以 `Test` 結尾(例如 `abTest`),它的 `src/abTest/kotlin/…` 是正式碼,卻會被當成本機測試——風險掃描、棧別題、每支檔有家、實機驗收預設排除都會跳過它。建置外掛只禁前綴、不禁字尾,所以這種名字是合法的。現有三支寬判法(測試防竄改、Room 守衛、選擇點)本來就有同一個誤認,這份把它擴到四支窄判法。這一半沒有讓專案宣告例外的地方;實機驗收可以用 `exclude` 自己列,其餘三道沒有逃生口。
REVISIT:[when-status:Projects/Android多模組支援總路線_計劃=done][by:2027-03-31] 後一半計劃(專案宣告哪些原始碼集是正式碼、哪些模組是測試專用)上線了沒;沒有就在這裡寫卡在哪,並重估「以 Test 結尾」規則要不要收成固定名單
- 認不出來、照原本判法(多問,不少查)的四種:專案自己改過位置的原始碼資料夾;測試專用模組(測試碼在 `src/main`);名字不以 `Test` 結尾的自訂測試套件;測試原始碼集底下不是 `kotlin` 或 `java` 的語言資料夾(例如直接把檔放在原始碼集底下)。
- 舊跨平台版面:`androidTest` 這個原始碼集名在 Kotlin 1.9 之前的跨平台版面指本機測試,這裡當裝置測試;這一半沒有閘依這個區別做事。
- 實機驗收指紋會變一次(見〈回退〉):升級後第一次推送會多一次重跑,訊息是既有的「找不到這一版的通過紀錄」,不會講原因是工具升級;寫進 [[Systems/android-e2e-acceptance]]。
- 風險分級變輕的一種:只改變體或跨平台測試原始碼集的改動,現在算「有程式檔」,改後算「沒有程式檔」而可能判成 light(跟現在只改 `src/test` 的待遇一致);測試防竄改照舊看這些檔。
- 設定檢查變嚴的一處:`choice.skip_dirs` 裡列了變體裝置測試資料夾(`…/src/androidTestDemo`)的專案,升級後那個鍵會被判不合法、這次不用(全部照挑,訊息會講原因);把那一項刪掉就好。方向是多查。
- 新增告警閘刻意不一致:風險掃描把這些檔當測試,新增告警閘照舊只把 `src/test` 當測試;理由見〈現況〉,後一半計劃改規則包樣式時一起收。
- 已排除:金流:只改工具怎麼認檔,不碰金額與交易。
- 已排除:對外送出:不送出任何東西。
- 已排除:不可逆:不改資料與帳的格式;整個提交可 revert。
- 併發與資源:三支新函式是純字串運算,沒有共用狀態、不讀檔。
- 守衛面(碰得到):這份改的是好幾道閘的「哪些檔不看」;方向是多跳過測試碼,少查的風險就是上面第一條,由 S5 的對照與 S6 的守衛釘住範圍。

## 審計修正紀錄

## 實作紀錄
