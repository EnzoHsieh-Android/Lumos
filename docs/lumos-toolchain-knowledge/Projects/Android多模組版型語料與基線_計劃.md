---
type: project
status: done
created: 2026-12-15
updated: 2026-12-15
tags:
  - type/project
  - status/done
  - scope/guards-gates
lands_in:
  - Systems/gradle模組認法
related:
  - "[[Projects/Android多模組支援總路線_計劃]]"
---
# Android多模組版型語料與基線_計劃

白話:[[Projects/Android多模組支援總路線_計劃]] 的第零批。後面六批都在修「工具靠路徑猜東西,多模組專案一換長相就猜錯」;這一批先做量尺,不修任何判斷。量尺有兩把:一支對照測試,把公開專案實際出現的路徑長相丟給工具現有的每支判斷,記下哪些格子現在答錯;一個真的編得過的多模組實驗專案,記下 Gradle 在這些長相下實際怎麼反應。之後每一批修掉一格,就把那一格從「已知答錯」移走;移走之後再答錯,測試會紅。

## 為什麼

- 總路線盤點出七組根因,但「修好了」要對著什麼講,2026-12-15 動筆當時沒有東西可對:當時測試的假專案樹幾乎都是單一 app 模組加 `src/main`、`src/test`,換一種長相就沒有任何測試會紅。
- 同一件事(這支檔是不是測試)工具裡有七支判斷,各修各的時候沒有一張表能一眼看出哪幾支對同一條路徑答得不一樣。2026-12-15 用一次性探針跑過:二十七條路徑裡,正式碼七支全對;產品風味與跨平台的測試資料夾有四支判成正式碼;裝置測試的變體資料夾連較寬的那支也漏。
- Gradle 在多模組下的行為(測試結果放哪、跑錯模組的訊息長怎樣、新工作樹第一次編多久)官方文件只講到原則;第一批要靠結果資料夾位置與失敗訊息寫判讀,得先有實測。

PRIOR-ART:特徵化測試(characterization test,先把現有行為釘住再改)是 Michael Feathers《Working Effectively with Legacy Code》的做法,approval testing 工具(https://approvaltests.com/)把「現況快照」存成檔。這裡不採快照檔:快照只記「現在答什麼」,不分對錯;我們要的是「照官方文件該答什麼」加一份明列的已知答錯清單,所以用表加棘輪(ratchet:只准變少、不准變多的清單)。棘輪式基準檔是規則檢查工具的既有做法(detekt baseline:https://detekt.dev/docs/introduction/baseline/),工具自己的新增告警閘也是同一個形狀([[Projects/新增告警閘_計劃]])。

RETIRE-IF:已知答錯清單清空、而且第六批的驗證紀錄寫完之後,棘輪那一半(「答錯的格子要等於已知清單」)可以改成單純的「全部答對」;整支對照測試在七支判斷併成一支共用分類(第二批)之後,把「逐支判斷」那一維拿掉、只留共用那一支。(2026-12-17 註:第二批的前一半 [[Projects/原始碼集分類統一判測試_計劃]] 做完,這個條件還不成立——測試地圖、架構對齊與三支寬判法仍各自答。後一半 [[Projects/原始碼集專案宣告_計劃]] 把這幾支裁成不併、不改,所以對照測試「逐支判斷」那一維留著,這個條件不會因第二批成立。)(2026-12-19 註:第五批 [[Projects/模組種類看旁證與任務不收篩選要講_計劃]] 之後已知答錯清單留五格不修——任務名兩格、另外指定資料夾的模組一格、自家外掛名而沒有旁證的兩格,理由逐格寫在對照測試的清單註解與那份計劃〈語料與筆記〉;所以「清單清空」不會成立,棘輪那一半留著。)實驗專案在第六批驗證紀錄寫完、連續兩季沒有新的多模組 Issue 引用它時可以刪。

## 範圍

1. 對照測試 `t_android_layout_corpus`(寫在 `scripts/test_lumos.py`):五張表,每張是「輸入 → 照官方文件的預期答案」,加一份已知答錯的格子清單。
   - 是不是測試:二十七條路徑(2026-12-17 [[Projects/原始碼集分類統一判測試_計劃]] 加一條正式碼路徑成二十八條,另加「原始碼集種類」一欄;風險掃描那一欄改問 `_scan_test_path`)× 七支判斷(風險掃描的測試排除樣式 `_PITFALL_DIFF_TEST_PAT`、實機驗收的預設排除 `_e2e_default_excluded`、測試地圖 `_testmap_is_test`、每支檔有家 `_nodehome_is_test`、選擇點 `_choice_is_test`、測試防竄改 `_tg_kind`、回頭重讀 `_rg_is_test_path`)。路徑涵蓋 `src/main`、風味與建置型別的正式碼、跨平台正式碼、巢狀模組、改過資料夾的模組、子資料夾裡的 Gradle 根、`src/test` 與它的變體後綴、跨平台各測試集、截圖測試、測試夾具、`src/androidTest` 與它的變體後綴、跨平台裝置測試集。
   - 任務名:六個任務名丟給 `_gradle_unit_test_task`,預期是「這是不是在本機跑的測試任務」。
   - 模組是不是 Android:六種建置檔內容丟給 `_KT_BUILD_ANDROID`。
   - 筆記裡的路徑認不認得:六支不同開頭的路徑丟給設計審鏡頭 `_lens_spec_code_cands` 與接手視圖的反引號正規式(寫這份時是模組層的 `_HANDOFF_TICK_RE`)。(2026-12-17 起這幾格改成帶假專案根的開頭清單去探、接手視圖那邊改用 `_spec_path_res` 照那份清單編出的第三條,原本答錯的八格已答對、從已知答錯清單移走;見 [[Projects/路徑開頭與測試對應跟著模組走_計劃]]。)
   - 模組與資料夾互轉:檔 → 模組資料夾(`_gradle_module_of`)、模組路徑 → 資料夾(`_gradle_module_parts` 各段接起來)。
2. 多模組實驗專案(本機 harness 資料夾下的 lumos-android-lab-multimodule,獨立 git 專案,不在這個 repo):一個有兩種產品風味的 app 模組、一個兩層巢狀的純 Kotlin 模組、一個三層巢狀的 Android 函式庫模組、一個在設定檔另外指定資料夾的模組、一包提供自家外掛名的建置邏輯;兩個模組各有一支同名測試。跨平台模組不放(總路線決策 d1)。
3. 實跑基線:在實驗專案上跑五組指令(全部測試、單支篩選與結果資料夾位置、拿別模組的測試名去跑、從根目錄廣播篩選、Android 模組的頂層 test 任務收不收篩選),量兩件事(新工作樹第一次編譯的時間與本機建置快取的效果、把邊界比較改壞後測試會不會紅),結果寫成一篇驗證紀錄。
4. 筆記:[[Systems/gradle模組認法]] 補一行指到對照測試;總路線〈實務隱患〉講成本的那條照實測改寫。

## 做法

- 對照測試的判定:對每張表算出「現在答錯的格子」集合,跟寫死在測試裡的已知答錯集合比。兩個斷言:答錯的不在已知清單裡(新的回歸,點名那幾格)、已知清單裡的現在答對了(修好了沒移走,點名那幾格)。兩個都要過,所以修掉一格的人一定得同時改這份清單,清單才不會變成沒人看的豁免表。
- 預期答案只寫「該答什麼」,不寫「為什麼這支判斷現在答錯」;後者是各批計劃的事。
- 兩類輸入不進「是不是測試」那張表,只在這裡記現況、留給第二批裁;第三點是進了表但來源較弱的一列:
  - 測試輔助模組把測試替身放在 `src/main`(公開專案的 `core/testing`):路徑看是正式原始碼集,內容是測試用;七支裡只有選擇點那支判成測試。官方文件沒有從路徑分辨它的規則。
  - 建置邏輯(`build-logic`、`buildSrc`):六支判非測試,測試防竄改那支回「不分類」。它不是測試也不是進 App 的正式碼。
  - 共用測試資料夾 `src/sharedTest`:是社群慣例、不是官方原始碼集名,列進表裡但來源欄照實寫。
- 「每支檔有家」與「選擇點」兩支判斷另吃一份版面資訊(頂層資料夾與各模組 `src/main` 有哪些副檔名;2026-12-17 起記每個正式碼原始碼集,不只 `src/main`);對照測試用語料自己的路徑算出版面再傳進去,不傳空的,免得量到的是「沒有版面時」的答案。

## 不做

- 不改任何一支判斷的行為:這一批改了判斷,量尺與被量的東西就一起動,後面每批的前後對照失去基準。
- 不把實驗專案放進這個 repo、不讓 CI 編它:CI 沒有 Android SDK,編一次要數分鐘;它是本機實跑用的。
- 不做跨平台模組的實驗專案(總路線決策 d1);跨平台的路徑長相只進對照測試的表。

## 驗收條款

- [S1] 當五張表的每一格丟給對應的判斷時,對照測試 應 在「現在答錯的格子」與「已知答錯清單」完全相同時通過;有一格答錯卻不在清單裡時 應 失敗並點名那一格;清單裡有一格現在答對時 應 失敗並點名那一格 [test:t_android_layout_corpus] [scope:1]
- [S2] 當實驗專案建好時,它 應 含範圍 2 列的五種長相、全部單元測試跑得過、工作目錄乾淨 [manual:在實驗專案根跑全部單元測試任務看到成功,git status 無輸出,結果記進驗證紀錄] [scope:2]
- [S3] 當實跑基線做完時,五組指令的原始輸出重點(結果資料夾位置、失敗訊息原文)與兩項量測 應 寫成一篇驗證紀錄並用 plan_refs 連回本計劃 [manual:打開驗證紀錄逐項核對有指令、有輸出原文、有日期與工具版本] [scope:3]
- [S4] 當實作完成時,[[Systems/gradle模組認法]] 應 有一行指到對照測試,總路線〈實務隱患〉講成本的那條 應 改成實測數字 [manual:打開兩篇筆記核對] [scope:4]

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 預期答案加已知答錯清單(棘輪),不用現況快照 | 快照不分對錯;基準檔只准變少是規則檢查工具的既有做法,工具自己的新增告警閘同形狀 | https://detekt.dev/docs/introduction/baseline/ ;[[Projects/新增告警閘_計劃]] |
| 兩個方向都斷言(多一格、少一格都紅) | 只擋新增的基準檔會累積已修好卻沒移走的項目,清單失去「還剩多少」的意義 | https://detekt.dev/docs/introduction/baseline/ (基準檔需手動重產才會移除已修項);2026-12-15 設計時自裁 |
| 本機測試原始碼集:`test` 與變體後綴(`testDebug`、`testDemo`、`testDemoDebug`) | Android 官方:每個建置型別、產品風味、變體可有自己的測試原始碼集,命名是 test 接變體名 | https://developer.android.com/build/build-variants ;https://developer.android.com/studio/test/test-in-android-studio |
| 裝置測試原始碼集:`androidTest` 與變體後綴 | 同上,命名是 androidTest 接變體名 | https://developer.android.com/build/build-variants |
| 跨平台測試集:`commonTest`、`jvmTest`、`androidUnitTest`、`androidInstrumentedTest` | Kotlin 跨平台官方的原始碼集版型 | https://kotlinlang.org/docs/multiplatform/multiplatform-android-layout.html |
| 新外掛的 `androidHostTest`、`androidDeviceTest` | Android 的跨平台函式庫外掛改了測試集名字 | https://developer.android.com/kotlin/multiplatform/plugin |
| `screenshotTest` | Compose 預覽截圖測試的官方原始碼集 | https://developer.android.com/studio/preview/compose-screenshot-testing |
| `testFixtures` | Gradle 測試夾具外掛的原始碼集,內容是給測試用的 | https://docs.gradle.org/current/userguide/java_testing.html |
| 路徑長相取自公開專案 | 巢狀三層、模組名不等於資料夾、自家外掛名各有實例 | https://raw.githubusercontent.com/android/nowinandroid/main/settings.gradle.kts ;https://raw.githubusercontent.com/duckduckgo/Android/develop/settings.gradle ;https://raw.githubusercontent.com/android/nowinandroid/main/core/data/build.gradle.kts |
| 跨平台的本機測試任務名(`jvmTest`、`testAndroidHostTest`) | 官方列的任務名 | https://kotlinlang.org/docs/multiplatform/multiplatform-run-tests.html ;https://developer.android.com/kotlin/multiplatform/plugin |
| 實驗專案的五組指令 | 總路線調研:從根目錄廣播篩選會讓沒有那支測試的模組失敗;結果資料夾位置官方只寫相對模組建置資料夾 | https://docs.gradle.org/current/userguide/java_testing.html ;https://developer.android.com/studio/test/command-line |

## 回退

- revert 實作提交:對照測試消失,其他行為完全不變(這一批不改判斷)。驗證紀錄與實驗專案留著不影響任何閘。
- 對照測試誤擋別人的改動時(有人修了一支判斷、測試紅在「清單裡有一格現在答對」):照訊息點名的格子把它從清單移走即可,不需要回退。

## 實務隱患

- 對照測試只證明「這幾十條路徑」的答案,不證明沒列到的長相;新長相出現時要加列。它也不證明預期答案本身對:預期照官方文件寫,來源在〈依據來源〉,審查時逐列對。
- 已知答錯清單會被當成「可以答錯的許可」:靠兩個方向的斷言與 RETIRE-IF 收口;每批計劃的驗收條款要寫明移走哪幾格。
- 已排除:金流:這一批只加一支對照測試與筆記,不碰任何算錢或記點數的程式。
- 已排除:對外送出:不呼叫任何外部服務、不寄送、不推送;實驗專案只在本機編譯與跑單元測試。
- 已排除:不可逆:不寫資料庫、不改治理帳格式、不刪檔;還原提交後沒有東西要收拾。
- 已排除:守衛面:不改任何一道閘的判定與回傳碼;新增的是測試總檔裡的一支測試,只讀取既有判斷的答案。
- 實驗專案在 repo 外,別台機器沒有:驗證紀錄要寫明建法(用了哪些外掛版本、目錄樹),不能只寫「在實驗專案上跑過」。

REVISIT:[when-status:Projects/Android多模組支援總路線_計劃=done][by:2027-06-30] 已知答錯清單留著的五格(第五批裁成不修,理由在 [[Projects/模組種類看旁證與任務不收篩選要講_計劃]]〈語料與筆記〉)逐格確認理由還成立;不成立的修掉,或改預期答案並附來源。
