---
type: system
status: doing
created: 2026-12-14
updated: 2026-12-17
responsibility: 負責從檔案位置認出一支檔屬於哪個 Gradle 模組(往上找最近一層有建置檔的資料夾,檔案系統與提交樹兩種來源共用一支判斷),以及 src/ 下一層的原始碼集名分類(這個資料夾是正式碼、本機測試還是裝置測試,只看名字形狀);不負責模組該跑哪個測試任務、不解析 settings 檔,也不負責拿模組或原始碼集種類去擋什麼(實機驗收的擋在 Systems/android-e2e-acceptance,規則檢查的提醒與風險掃描在 Systems/pitfalls-code-loop,要不要有家在 Systems/每支檔有家)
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
  WHY:src/ 下一層的原始碼集是測試還是正式碼,由一支只看名字形狀的共用分類回答(test、androidTest 可接大寫開頭的變體名,或小寫開頭以 Test 結尾),不各自寫名單、不讀建置檔 [出處:[[Projects/原始碼集分類統一判測試_計劃]]] [因:同一件事原本有好幾支判斷各寫各的,變體與跨平台的測試資料夾(testDebug、androidTestDemo、commonTest)有的認有的不認;官方預設名字有固定前綴,列名單追不上變體組合] [不選:固定名單(變體名是專案自己取的,列不完);讀建置檔或跑 Gradle 問原始碼集(推送前太慢、寫法太多)] [代價:以 Test 結尾那一半沒有官方保證,產品風味叫 abTest 時它的正式碼會被當成本機測試;回頭條件在計劃的 REVISIT] [test:t_srcset_kind]
  WHY:手上只有一條路徑的檢查另要「原始碼集名的下一段是 kotlin 或 java」當旁證,手上有整棵樹的每支檔有家改用「同模組有同副檔名的正式碼」當旁證(名字只是以 Test 結尾的,另要那份正式碼在跨平台形狀的原始碼集裡,不能只有 src/main) [出處:[[Projects/原始碼集分類統一判測試_計劃]]〈名字規則〉] [因:傳統 Java 版面把 src 當原始碼根,src/loadTest/Runner.java 是套件 loadTest 的正式碼,只看名字會認錯] [代價:測試原始碼集底下不是 kotlin、java 語言資料夾的檔,風險掃描的提問類認不出、照原本判法多問] [test:t_srcset_callers]
  WHY:測試棧對照表裡 src/ 底下的資料夾名只留給「測試骨架寫到哪」與副檔名聯集用,判「是不是測試」以共用名字規則為準,守衛測試釘住名字規則是對照表那幾個名字的超集 [出處:[[Projects/原始碼集分類統一判測試_計劃]]〈跟測試棧對照表的關係〉] [因:對照表的名字另有用途,把變體與跨平台名字全塞進去,骨架會不知道該選哪個資料夾] [test:t_srcset_single_source]
verified_by:
  - "[[Verification/Android多模組實驗專案實跑基線]]"
  - "[[Verification/原始碼集分類實驗專案新舊版對照]]"
---
# gradle模組認法

管 `scripts/lumos` 裡這幾支函式:`_gradle_module_of`(歸屬判斷)、`_gradle_build_dirs_at`(從提交樹查哪些資料夾有建置檔)、`_gradle_build_dirs_fs`(在檔案系統上查同一件事)、`_gradle_has_build`(看一個資料夾裡有沒有直接放著建置檔)、`_gradle_module_candidate`(在檔案系統上查,給情境規則的錯誤提示用,回 `:a:b` 寫法);以及原始碼集名分類的幾支:`_srcset_name_kind`(一個資料夾名是哪一種)、`_srcset_hit`(幾支共用的路徑走法)、`_srcset_kind`(一條路徑落在哪一種原始碼集)、`_srcset_sure_test`(是不是有官方保證的測試原始碼集)、`_srcset_is_test_code`(是不是預設版面裡的 Kotlin、Java 測試碼)與它們共用的名字樣式 `_SRCSET_TEST_NAME_RE`。

`_gradle_build_dirs_fs` 是從 `_gradle_module_candidate` 裡抽出來的(後者改叫它,行為不變),所以檔案系統與提交樹兩邊現在各有一支「哪些資料夾有建置檔」、共用同一支歸屬判斷。它有一個選填的快取參數:給了就把每個資料夾的查詢結果記在裡面,同一次呼叫裡查很多支測試檔時不重複問檔案系統。快取的鍵帶平台根的絕對路徑——兩個平台的根可能不同,只用相對資料夾當鍵會互相拿錯答案。

用它的地方:實機驗收推送前判「改到的模組有沒有被驗收設定涵蓋」([[Systems/android-e2e-acceptance]]),新增告警閘推送摘要講「沒被檢查的檔落在哪些模組」([[Systems/pitfalls-code-loop]])。依模組選測試指令的共用查法也用這一支認模組、不另寫(拿測試檔的位置認出模組,再去查平台的模組指令表;主說明在 [[Systems/test-profile-multiplatform]],起因是 [[Issues/多模組專案只能設一條測試指令]]);模組指令表載入時檢查「鍵指的資料夾有沒有建置檔」用的也是這裡的 `_gradle_has_build`。這一篇只回答「這支檔屬於哪個模組」,不讀模組指令表,也不管模組該跑哪條指令。

## 原始碼集名分類

回答的問題:`src/` 下一層那個資料夾(Gradle 叫原始碼集)放的是正式碼、本機測試還是裝置測試。規則只寫在這一篇,用到它的筆記只放連結;設計理由、預期值與依據來源在 [[Projects/原始碼集分類統一判測試_計劃]]。這幾支分類函式都只做字串運算,不讀檔、不看設定。

名字規則(整個名字比,大小寫有別,照順序第一個中的就是答案,都不中就是「不認得」):

| 順序 | 種類 | 名字形狀 | 例 |
|---|---|---|---|
| 1 | 裝置測試 | `androidTest`,後面可以接大寫字母開頭的一串字;或正好是 `androidInstrumentedTest`、`androidDeviceTest`、`androidAndroidTest` | `androidTest`、`androidTestDemo` |
| 2 | 本機測試 | `test`,後面可以接大寫字母開頭的一串字;或小寫字母開頭、只有英數字、以 `Test` 結尾(第 1 列認走的除外) | `test`、`testDebug`、`testFixtures`、`commonTest`、`screenshotTest`、`integrationTest` |
| 3 | 正式碼 | `main`;或小寫字母開頭、只有英數字、以 `Main` 結尾 | `main`、`commonMain`、`androidMain` |

第 1、2 列合起來認的名字,正好就是 `_SRCSET_TEST_NAME_RE` 認的名字。測試排在正式碼前面,所以 `testMain` 這種怪名字算測試。`debug`、`demo`、`tests`、`testing`、`screenshotTestDebug` 都不認得。

各個名字的用途:

- `_SRCSET_TEST_NAME_RE`:認測試名的整條樣式。它由 `_SRCSET_SURE_TEST_PAT`(只含 `test`、`androidTest` 開頭那一半的字串)接上「以 `Test` 結尾」那一半串成,所以樣式的字只寫一次;`_SRCSET_SURE_TEST_NAME_RE` 是前一半編好的正規式(`_srcset_sure_test` 與每支檔有家用),`_SRCSET_DEVICE_NAME_RE`、`_SRCSET_MAIN_NAME_RE` 分別認裝置測試名與正式碼名(`_srcset_name_kind` 用)。選擇點算覆蓋時認測試資料夾直接用它([[Systems/規格閘]])。
- `_srcset_name_kind`:給已經自己切好路徑、手上拿著資料夾名的地方用——每支檔有家判測試資料夾與記正式碼版面([[Systems/每支檔有家]])、選擇點判一支檔是不是測試([[Systems/test-guard]])。
- `_srcset_kind`:給一條路徑、回它落在哪一種原始碼集。由左到右找「`src`、名字、後面至少還有一段」而且名字認得的位置,認到就停(正式碼裡剛好有個套件叫 `src.test` 時停在前面的 `main`)。不限副檔名、不要求語言資料夾。
- `_srcset_hit`:上一支與下面兩支共用的走法(回種類、切好的路徑段、認到的位置),不直接給閘用。
- `_srcset_sure_test`:同一個走法,但只在第一個認得的名字是 `test` 或 `androidTest` 開頭(後面可接大寫開頭的變體名)時回真——套了 Android 建置外掛的模組裡,外掛禁止產品風味與建置類型用這兩個前綴,所以這一半不會是它們的正式碼。這個保證只限 Android 模組,而且不涵蓋自訂原始碼集、純 JVM 的測試套件、跨平台的自訂目標;函式本身不看模組種類、對每條路徑都答,所以要拿它給別的會放鬆把關的閘用之前,先確認那道閘碰到的是不是 Android 模組。給認錯會放鬆把關的地方用:實機驗收的預設排除([[Systems/android-e2e-acceptance]])。那一道另外留著原本「任一位置的 `src/test`、`src/androidTest`」比對,所以「認到就停」的保護對它不完整:正式碼裡叫 `src.test` 的套件照舊被排除(改之前就這樣)。
- `_srcset_is_test_code`:同一個走法再加三個條件——種類是本機或裝置測試、檔名以 `.kt` 或 `.java` 結尾(大小寫有別)、名字的下一段正好是 `kotlin` 或 `java`。風險掃描的提問類經 `_scan_test_path` 用它([[Systems/pitfalls-code-loop]])。

兩種旁證(只看名字會認錯的版面靠它擋):傳統 Java 版面把 `src` 直接當原始碼根,`src/loadTest/Runner.java` 是套件 `loadTest` 的正式碼。手上只有一條路徑的檢查用「下一段是語言資料夾」當旁證(`_srcset_is_test_code`);每支檔有家手上有整棵樹,用「同一個模組的 `src/` 底下有正式碼原始碼集含同一種副檔名的檔」當旁證,不看語言資料夾;它是提交前會擋人的判定,所以再依名字是哪一半分兩種:`test`、`androidTest` 開頭的,任何正式碼原始碼集都算旁證(`main`、`commonMain`…);只是以 `Test` 結尾的(`commonTest`、`abTest`…),要名字不是 `main` 的正式碼原始碼集(`commonMain`、`androidMain` 這類,跨平台模組才有)含同一種副檔名的檔。過嚴的那一面:凡是名字只是以 `Test` 結尾、同模組又沒有名字不是 `main` 的正式碼原始碼集含同副檔名檔的,都照舊要有家:只套 Android 外掛的模組裡的 `screenshotTest`、`sharedTest` 與自訂測試套件(`smokeTest` 這類),Gradle 純 JVM 模組的自訂測試套件(`integrationTest`、`functionalTest` 這類;改之前也要家),只有 `commonTest`、沒有 `commonMain` 檔的跨平台測試輔助模組(逃生口是專案設定的 `node_home.ignore`)。

跟測試棧對照表的關係:對照表裡 Kotlin、Java 兩棧列的 `test`、`androidTest` 另有用途(測試骨架寫到哪個資料夾),所以變體與跨平台的名字不往裡塞。判「是不是測試」以這裡的名字規則為準,它是對照表那幾個名字的超集(有守衛測試釘住:對照表加了名字規則不認的名字會紅);「骨架寫到哪」與「哪些副檔名算」照舊看對照表。

刻意不問這支分類的:測試地圖、架構對齊與舊檔清單、新增告警閘與風險分級共用的送檢範圍判斷、新增告警閘的規則包樣式、端到端測試基礎設施路徑,以及風險掃描逐行掃風險型樣的那一段(測試資料夾裡的危險寫法照掃、照算風險分級;只有提問類不問)。這些歸總路線第二批的後一半([[Projects/Android多模組支援總路線_計劃]])。

會認錯的(安靜少查):

- 產品風味或建置類型的名字剛好小寫開頭、以 `Test` 結尾(例:`abTest`)時,它的正式碼會被當成本機測試。建置外掛只禁前綴、不禁字尾,所以這種名字合法。後果依用它的閘不同:風險掃描少掉提問(棧別題、情境題、決策列、角色、不可逆提示),風險型樣與分級不受影響;每支檔有家在只有 `src/main` 的模組裡照舊要求它有家,同一個模組另有名字以 `Main` 結尾的資料夾含同副檔名的檔時才會被免掉——跨平台形狀的正式碼原始碼集(`commonMain` 這類),或另一個產品風味剛好取名成 `fooMain` 這種形狀(建置外掛同樣不禁這個字尾);實機驗收不受影響(它只認有保證的前綴那一半)。目前沒有讓專案宣告例外的地方,也不留訊息;回頭條件是計劃裡那行 REVISIT。
- 傳統 Java 版面裡剛好有個套件叫 `main`、另一個套件名字是 `test` 接大寫開頭(例:`testSupport`)時,每支檔有家會把後者當測試(那條路只靠正式碼旁證,擋不到;以 `Test` 結尾的套件名如 `loadTest` 不會,那一半要跨平台形狀的正式碼)。
- 頂層資料夾就叫 `src`、它底下的模組資料夾名又剛好是測試名的形狀(`src/testApp/src/main/…`)時,共用分類在第一對就回測試,實機驗收預設排除會把整個模組排掉。沒在公開專案看過,不處理。
- 舊跨平台版面(Kotlin 1.9 之前)的 `androidTest` 指本機測試,這裡一律當裝置測試;目前沒有閘依本機與裝置的區別做事。

認不出來、照原本判法(多問,不少查)的:專案自己改過位置的原始碼資料夾;測試專用模組(測試碼放在 `src/main`);名字不以 `Test` 結尾或含連字號的測試套件(`uiTests`、`e2e`、`integration-test`);多一層的混合測試套件版面;跨平台 Android 目標與截圖測試的變體資料夾(`androidUnitTestDebug`、`screenshotTestDebug` 這種形狀);副檔名大寫的檔(`T.KT`:風險掃描不認、每支檔有家認,兩道答案不同);測試原始碼集底下不是 `kotlin`、`java` 語言資料夾的檔(只影響風險掃描的提問類)。
