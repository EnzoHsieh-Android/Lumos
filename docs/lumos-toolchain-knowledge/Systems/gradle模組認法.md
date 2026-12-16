---
type: system
status: doing
created: 2026-12-14
updated: 2026-12-16
responsibility: 負責從檔案位置認出一支檔屬於哪個 Gradle 模組(往上找最近一層有建置檔的資料夾,檔案系統與提交樹兩種來源共用一支判斷);不負責模組該跑哪個測試任務、不解析 settings 檔,也不負責拿模組去擋什麼(實機驗收的擋在 Systems/android-e2e-acceptance,規則檢查的提醒在 Systems/pitfalls-code-loop)
aliases: []
about_code:
  - scripts/lumos
tags:
  - type/system
  - status/doing
  - scope/stack-knowledge
summary: |-
  WHY:模組從檔案位置往上找最近一層有建置檔的資料夾來認,不解析 settings 檔的 include [出處:[[Projects/多模組設定漏列模組要講_計劃]]] [因:settings 檔的寫法太多(不帶冒號、跨行、另外指定資料夾、迴圈產生),讀錯一種就漏一個模組;每個模組都有自己的建置檔] [不選:讀 settings 檔的 include 清單;跑 Gradle 取模組清單(推送前太慢)] [代價:凡有建置檔的資料夾都算模組,含 buildSrc、範例專案、放在子資料夾的 Gradle 專案的根;建置檔另外取名的資料夾不算模組,它的檔會被歸到上層最近一個有預設檔名建置檔的資料夾(寫了模組指令表時的後果與出口見 [[Systems/test-profile-multiplatform]])] [test:t_gradle_module_of]
  WHY:檔案系統與提交樹兩種來源共用同一支歸屬判斷,各自只負責回答「哪些資料夾有建置檔」 [出處:[[Projects/多模組設定漏列模組要講_計劃]] 設計審 r1 架構對齊席] [因:推送前判定只能讀被推送提交的樹,情境規則的錯誤提示讀工作目錄;判斷寫兩份會各自漂] [test:t_gradle_module_of]
  WHY:從提交樹查建置檔時只查候選路徑(改到的檔的上層資料夾配建置檔名),候選是空的不問 git,候選超過 1000 個或總長超過 100000 位元組才列整棵樹 [出處:[[Projects/多模組設定漏列模組要講_計劃]] 設計審 r2 正確性、邊界席] [因:空清單交給列樹函式會列整棵樹;候選太長命令列參數放不下] [test:t_gradle_module_of]
  SEE:[[Systems/android-e2e-acceptance]] [[Systems/pitfalls-code-loop]]
  WHY:多模組各種長相(巢狀、另外指定資料夾、風味與跨平台的測試資料夾、自家外掛名)下每支路徑判斷該答什麼,用一支對照測試加已知答錯清單釘住,修掉一格就得從清單移走一格 [出處:[[Projects/Android多模組版型語料與基線_計劃]]] [因:既有測試的假專案樹幾乎都是單一 app 模組,換長相沒有測試會紅;同一件事有七支判斷,各修各的沒有一張表看得出誰答得不一樣] [不選:現況快照檔(只記現在答什麼、不分對錯)] [test:t_android_layout_corpus]
  WHY:在檔案系統上查「哪些資料夾有建置檔」抽成獨立一支並帶選填的快取,快取的鍵是平台根的絕對路徑加相對資料夾兩格 [出處:[[Projects/多模組依模組選測試指令_計劃]]〈共用查法〉] [因:依模組選測試指令要對很多支測試檔認模組,原本那段內嵌在給情境規則用的函式裡、拿不出來用;兩個平台的根可能不同,鍵少了根會互相拿錯答案] [不選:共用查法自己另寫一套找建置檔的程式] [test:t_module_cmd_targets]
verified_by:
  - "[[Verification/Android多模組實驗專案實跑基線]]"
---
# gradle模組認法

管 `scripts/lumos` 裡這幾支函式:`_gradle_module_of`(歸屬判斷)、`_gradle_build_dirs_at`(從提交樹查哪些資料夾有建置檔)、`_gradle_build_dirs_fs`(在檔案系統上查同一件事)、`_gradle_has_build`(看一個資料夾裡有沒有直接放著建置檔)、`_gradle_module_candidate`(在檔案系統上查,給情境規則的錯誤提示用,回 `:a:b` 寫法)。

`_gradle_build_dirs_fs` 是從 `_gradle_module_candidate` 裡抽出來的(後者改叫它,行為不變),所以檔案系統與提交樹兩邊現在各有一支「哪些資料夾有建置檔」、共用同一支歸屬判斷。它有一個選填的快取參數:給了就把每個資料夾的查詢結果記在裡面,同一次呼叫裡查很多支測試檔時不重複問檔案系統。快取的鍵帶平台根的絕對路徑——兩個平台的根可能不同,只用相對資料夾當鍵會互相拿錯答案。

用它的地方:實機驗收推送前判「改到的模組有沒有被驗收設定涵蓋」([[Systems/android-e2e-acceptance]]),新增告警閘推送摘要講「沒被檢查的檔落在哪些模組」([[Systems/pitfalls-code-loop]])。依模組選測試指令的共用查法也用這一支認模組、不另寫(拿測試檔的位置認出模組,再去查平台的模組指令表;主說明在 [[Systems/test-profile-multiplatform]],起因是 [[Issues/多模組專案只能設一條測試指令]]);模組指令表載入時檢查「鍵指的資料夾有沒有建置檔」用的也是這裡的 `_gradle_has_build`。這一篇只回答「這支檔屬於哪個模組」,不讀模組指令表,也不管模組該跑哪條指令。
