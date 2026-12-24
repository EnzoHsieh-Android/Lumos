---
type: project
status: done
created: 2026-12-23
updated: 2026-12-23
tags:
  - type/project
  - status/done
  - scope/guards-gates
lands_in:
  - Systems/test-profile-multiplatform
  - Systems/gradle模組認法
  - Systems/lumos-cli-lifecycle
related:
  - "[[Projects/iOS平移總路線_計劃]]"
  - "[[Projects/Android多模組支援總路線_計劃]]"
  - "[[Projects/多模組依模組選測試指令_計劃]]"
---
# iOS多模組依模組選測試指令_計劃

## 白話

[[Projects/iOS平移總路線_計劃]] 第 7 層的第一塊。真實的 iOS App 多半是「一個 Xcode 專案加好幾個本地 Swift 套件」,測試兩邊都有,而 Lumos 一個平台只有一條測試指令,指到 App 的指令跑不到套件裡的測試。Android 已經有一張「哪個模組資料夾用哪條指令」的表([[Projects/多模組依模組選測試指令_計劃]]),這一塊把同一張表開放給 Swift:一個套件(直接放著 `Package.swift` 的資料夾)當一個模組。

指令要填 Xcode 的「測試模組/類別/方法」完整名稱是另一個問題,留給下一份計劃(見〈不做〉)。

## 名詞

- **套件**:直接放著 `Package.swift` 的資料夾。一支檔屬於往上最近的那一個;平台根本身不算(跟 Android 同一條規則)。
- **模組指令表**:平台設定的選填鍵 `module_cmds`,鍵是相對平台根的資料夾、值是測試指令。
- **共用查法**:回答「這支測試要用哪條指令跑」的那一支函式(`_module_cmd_targets`,本體 `_module_cmd_items`)。
- **平台格式**:設定裡 `profile` 填的名字(`swift-xctest`、`kotlin-junit`…),對應程式裡 `TEST_PROFILES` 的一列。
- **合約測試閘、規格閘**:推送前真的跑綁定測試的那一道;設計寫完、動手前跑綁定測試看紅綠的那一道。
- **殺傷力驗證**:把正式碼改壞一處,看綁定的測試會不會紅(`lumos guard kill`)。
- **判證不出**:沒有可信結果,推送前不當成綠。

## 需求原話

- 2026-12-18:「IOS同樣要適配多模組」
- 2026-12-22:「照建議，再做多模組」
- 2026-12-23:「我要授權你做這些決定」

## 實測(2026-12-23,Xcode 27.3、Swift 6.4.4)

**21 個開源 iOS App 的組織方式**(數測試檔在不在某個 Package.swift 底下):

- 13 個有套件、而且套件裡有測試模組;其中 10 個套件外也有測試檔(例:kickstarter 內 229、外 210;woo 內 812、外 877;wikipedia 內 163、外 134)。
- 套件數最多的 ddg 88 個;有 3 個把 Package.swift 放在最上層,下面還有別的套件。
- Package.swift 常用迴圈產生目標、常自訂 path,所以讀它的內容認模組不可靠;「檔案往上找最近的 Package.swift」不受影響。

**Xcode 的單支測試篩選**(自造兩個套件,XCTest 與 Swift Testing 混用):

- 要「測試模組/類別/方法」一字不差;Swift Testing 要帶括號與參數標籤,巢狀 Suite 每層都要。差一點就跑 0 支、結束碼 0。合約測試閘與規格閘會看輸出裡「跑過幾支」,判證不出、不會假綠;殺傷力驗證不看這個,基準會被當成綠、壞法判成沒抓到(會誤報「測試沒守住」,不會誤報「抓到了」)。
- 現行設定只換方法名,類別與測試模組要寫死在指令裡,所以一條指令只跑得到一個類別的測試。
- Xcode 內建列出測試(`-enumerate-tests`,輸出 JSON)直接給出完整名稱;8 種寫法(含擴充裡的測試、巢狀 Suite、帶參數的)列出的名稱原樣餵回去,每個都恰好跑 1 支。已編譯過時列一次約 5 秒。

**套件工具**:`swift test --package-path <套件資料夾> --filter …` 可以從平台根跑指定套件(路徑相對平台根,因為測試指令在平台根執行),同名測試只跑那個套件的。

**只支援 iOS 的套件**(自造一個 `import UIKit` 的套件,上層另放一個 `.xcodeproj` 資料夾):`swift test` 編譯失敗;`cd Packages/Ui && xcodebuild test -scheme Ui -destination 'platform=iOS Simulator,name=iPhone 17e' -only-testing:UiTests/UiX/testHalf` 在模擬器跑 1 支、通過。方法名換成不存在的,跑 0 支、結束碼 0。

**測試檔走訪會掃進下載回來的相依套件**(在自造專案上直接叫走訪函式):

- 套件工具的 `.build` 已經略過;放在專案裡的 `SourcePackages/checkouts/…` 沒有略過,裡面的 `testPay` 跟自己的 `testPay` 被當成同名的兩支。
- 開了表之後,這會變成「一半表內、一半表外」,那支測試判證不出,使用者卻沒寫錯任何東西。真實專案有這樣放的:kickstarter 的線上檢查用 `-clonedSourcePackagesDirPath SourcePackages`。

**下載資料夾認得出來,不用靠名字**:套件工具與 `xcodebuild -clonedSourcePackagesDirPath` 各指到自取的名字(`.spmA`、`.spmB`)實跑,裡面都是 `checkouts` 旁邊放著 `workspace-state.json`。

**正式碼裡有 `func test…` 的一般函式**(例:`testConnection`,「測試連線」按鈕用的):Swift 的測試樣式不要求標記,會把它們當成測試。用 21 個開源專案量「有測試樣式命中」的檔:

| 檔案裡有沒有 import XCTest 或 Testing | 路徑或檔名像測試 | 支數 |
|---|---|---|
| 有 | 是 | 11108 |
| 有 | 否 | 6 |
| 沒有 | 是 | 56(不少是真測試,例:kickstarter、firefox 的畫面測試) |
| 沒有 | 否 | 37(逐支看過函式名與位置,全部不是測試) |

「路徑或檔名像測試」用的是專案既有的 C# 判法 `_cs_choice_test_name`,路徑相對平台根(量的時候平台根就是專案根)。

所以只看 import 會漏掉真測試;兩樣都沒有才排除,在這批專案裡沒有誤殺。

**建議給人用的套件指令**:`swift test --package-path <套件> --filter '[./]{method}(\(|$)'`。自造套件裡 `testPay`(旁邊有 `testPayLater`)、`freeOne`(旁邊有 `freeOneMore`)、帶參數的 `arg` 各只跑 1 支;不存在的名字印「No matching test cases were run」、結束碼 0。

**初始化現在教人用的那條篩選漏掉帶參數的測試**:字面是 `[./]{method}(\(\)|$)`,要求左右括號相連;帶參數的 `arg(n:)` 跑 0 支、結束碼 0。改成 `[./]{method}(\(|$)` 後,`arg`、`freeOne`、`testPay` 各跑 1 支。

PRIOR-ART:Tuist 的選擇性測試與 XcodeSelectiveTesting 都以模組或套件為單位決定跑什麼(https://tuist.dev/en/docs/guides/features/selective-testing ;https://github.com/mikeger/XcodeSelectiveTesting )。它們解的是「跑哪些」,這裡要的是「一支綁定的測試用哪條指令跑」,所以只借「以套件為單位」,機制用本工具既有的模組指令表。

RETIRE-IF:Xcode 或套件工具提供「給測試名就自己找到所在套件、找不到時結束碼非 0」的單一指令;或已知的 iOS 消費專案到 2027-12-31 沒有一個在設定裡寫 `module_cmds`。

## 範圍

1. 模組指令表收 `swift-xctest` 平台,建置檔認 `Package.swift`;錯誤訊息照語言講對建置檔的名字。
2. 依模組選指令的共用查法對 Swift 平台用 `Package.swift` 認模組;同一個根底下同時有 Gradle 平台與 Swift 平台時,兩邊的查詢結果不互相拿錯。
3. Swift 平台走訪測試檔時,不算進兩種檔:套件工具下載回來的相依套件;既沒有 import 測試框架、路徑與檔名也不像測試的正式碼。
4. 初始化印給 Swift 純套件的替代指令,篩選改成帶參數的測試也跑得到的寫法。
5. 說明文件與筆記補上 Swift 的寫法。 [noclause:只改文件,由 S6 人工核對]

## 做法

- 一張「平台格式 → 建置檔名」的對照表取代現在只列 Gradle 格式的常數:`kotlin-junit`、`java-junit` 對原本那兩個名字,`swift-xctest` 對 `Package.swift`。能不能寫表,就看在不在這張對照表。
- 抽一支底層函式收「資料夾、檔名清單」,回答有沒有直接放著其中一支。`_gradle_has_build` 改成呼叫它、簽名不變;Swift 的認模組與檢查鍵也呼叫它。「看一層有沒有建置檔」仍只有一份寫法。
- `_gradle_build_dirs_fs` 多一個選填參數收建置檔名:沒給就照舊叫 `_gradle_has_build(資料夾)`,給了才帶檔名叫底層那支。它的另一個呼叫端(情境規則推模組候選)不給,行為不變。
- `_gradle_has_build` 不加參數的理由:既有測試有三處把它換成只收一個參數的替身,那些測試要一字不改地通過才證得出「Gradle 沒變」。
- `_gradle_*` 這幾支保留舊名(改名會動到十幾個呼叫端與測試),在函式說明與 [[Systems/gradle模組認法]] 寫明 Swift 也用;模組指令表那一區寫「只看 Gradle 建置檔」的註解、`_module_cmd_targets` 的說明、`_ModuleCmdCache` 的快取鍵說明一起改。
- 查詢快取的鍵現在是「平台根、資料夾」兩格;給了建置檔名時多一格檔名,沒給時照舊兩格。不加的話,跨平台專案(同一個根有 Kotlin 與 Swift)先查的那一邊會把答案留給另一邊。
- `_gradle_module_of` 只看資料夾集合,不用改。
- 檢查鍵的那幾支(`_module_cmds_check`、`_module_cmds_key_issue`、`_module_cmds_dir_probe`)照平台格式取建置檔名;「含冒號」那句對 Swift 不提 Gradle。Gradle 平台的每一句逐字不變。
- 「這個格式不能寫表」那一句要改字,因為現在寫「只有 Gradle 的 profile 能用」:改成列出三種能用的格式,說明認模組看的是 Gradle 建置檔或 `Package.swift`。
- 初始化骨架也叫檢查鍵的那一支(只對 Gradle),走預設參數。
- 不算測試的檔寫在 `swift-xctest` 的格式定義裡(三個選填格,跟既有的 `file_must_match` 同一種加法):前兩格管哪些檔不算,由 `_walk_test_files` 套用;第三格是印給人看的條件。所以判「測試存不存在」與認模組看到同一批檔。
  - 下載資料夾:名字是 `checkouts` 或 `registry`(從套件登錄處下載的放這裡)、而且同一層有 `workspace-state.json` 才不進去。看同層檔案才跳是既有做法(`_dotnet_output_dir` 對 .NET 的 `obj`、`bin`)。
  - 像不像測試檔:兩樣有一樣就算,兩樣都沒有才不算。
    - 內容有一句 import XCTest 或 Testing:在行首或分號後面,前面可以有空格與 tab(條件編譯區塊裡會縮排)、檔頭標記(BOM)、屬性(`@preconcurrency`)與存取修飾詞(`public`),模組名前可以有種類字(`import class XCTest.XCTestCase`),模組名後要斷字(`import TestingSupport` 不算)。
    - 路徑:拿相對平台根的路徑問既有的 `_cs_choice_test_name`(有一段以 `Test`、`Tests` 結尾,或是 `TestUtilities` 這類輔助字樣;分大小寫),不另寫一套。函式保留舊名,說明補一句 Swift 走訪也用。
    - 平台根自己與更上層的名字都不看:單平台時那是 clone 或工作樹的資料夾名,不是專案內容;看了的話,同一個提交在主目錄、殺傷力驗證的暫存工作樹、線上檢查會有不同答案。代價:平台根直接指到 `AppTests` 時,裡面沒有 import、檔名也不像測試的檔不收。
    - 不用另外兩支既有判法的理由:測試地圖那支(`_testmap_is_test`)不認 `AppUITests/` 這種資料夾,同一批專案裡會多丟 4 支有 `Test`、`Tests` 字尾的檔;測試資料夾免家那支(`_nodehome_in_stack_test_dir`)只看最上層資料夾,還要旁邊有同名的程式資料夾,套件裡的測試認不到(同一批專案裡沒有 import 的檔會排除 85 支)。
  - 被排除時要看得出原因:`swift-xctest` 的寫法提示(`attr_hint`)補一句「檔案要有 import XCTest 或 Testing,或路徑有一段以 Test、Tests 結尾;下載的相依套件不算」。合約測試閘與健檢判「不是真的測試方法」時本來就會印這個提示,不用新的訊息管道。專案自設 `method_regex` 時提示會整句換掉,而檔案篩選照樣套用,所以那一句也要接上去(寫成格式定義的一個選填格,兩處共用)。
  - 不動共用名單 `CODE_SKIP_DIRS`(約十處共用)。
- 既有測試 `t_swift_discovery_skips_build_dirs` 的兩支假檔沒有 import、路徑也不像測試,會先被新規則排除,之後略過清單壞了也照綠。給那兩支假檔加上 import,斷言不動,並各拿掉一次略過項確認會紅。
- 初始化的替代指令改常數 `_SWIFT_PKG_SKELETON_RUN_CMD` 與它上面那段註解;既有測試 `t_swift_init_run_cmd_package_vs_xcode` 逐字釘住舊寫法,跟著改那一個預期值(理由:實測舊寫法漏掉帶參數的測試,不是為了讓測試變綠),並新增拿正規式比預期值表 S8 那幾個名稱的斷言,不能只比字面。
- 之後的合約測試閘、規格閘、修正關卡、一般殺傷力驗證都經共用查法拿指令,不用另外改。Swift 不走過濾探針(它靠輸出裡「跑過幾支」的證據),這點不變。

## 不做

- **自動填 Xcode 的完整測試名稱**。現在用 `xcodebuild -only-testing` 的表列仍要把測試模組與類別寫死,一列只跑得到一個類別,其他類別的測試判證不出(不會假綠)。Apple 的說明寫明,用列出測試的旗標產生的扁平清單可以原樣餵給篩選旗標(本機 `man xcodebuild` 的 `-test-enumeration-style`),下一份計劃照這個做。
- 初始化時列出套件、健檢提醒漏列的套件:等這一塊上線再做,先看人會不會自己寫表。
- 單一 Xcode 專案檔裡的多個目標:沒有 `Package.swift`,照舊用平台的 `run_cmd`。
- 不讀 `Package.swift` 的內容,也不認只有 `Package@swift-6.0.swift` 這種帶版本檔名的資料夾。

- 認不出的 Swift Testing 寫法:標記的括號裡再有括號、標記後面接 `@MainActor`、中文或反引號的函式名,現有樣式都認不到,綁不了合約;範圍 4 只修篩選寫法,不代表這些已經支援。這是既有限制,記在 [[Issues/Swift測試有兩成多認不出來]]。
- Carthage 的 `Carthage/Checkouts`:21 個專案沒有一個用 Carthage,不加規則;真的碰到時,同名測試會判證不出,出口是把其中一支改名。

REVISIT:2027-01-31 自動填 Xcode 完整測試名稱的計劃開了沒;沒開就在總路線寫明為什麼 [closed:2026-12-24 已開,見 iOS測試照名字自動對到完整名稱_計劃]

## 驗收條款

- [S1] 當 `swift-xctest` 平台寫了鍵都指到套件資料夾的 `module_cmds` 時,`load_platforms` 應 把表放進平台資料並造出模組平台資料、不記錯誤;鍵的資料夾沒有 `Package.swift`(含只有 `build.gradle.kts` 的)時 應 記一句點名那個鍵與 `Package.swift` 的錯誤;不在對照表裡的格式 應 記錯誤並列出能用的格式 [test:t_swift_module_cmds_config] [scope:1]
- [S2] 當 Swift 平台有表時,共用查法 應 依測試檔往上最近的 `Package.swift` 回指令:在表內的套件回表裡那條;巢狀套件自己沒列、平台根的套件、不在任何套件裡的測試 應 回 `run_cmd`;同名測試一半表內一半表外 應 回錯誤 [test:t_swift_module_cmd_targets] [scope:2]
- [S3] 當同一個根同時有 Kotlin 與 Swift 平台、共用同一份快取時,兩邊 應 各認各的建置檔,而且先查哪一邊不影響答案 [test:t_swift_module_cmd_targets] [scope:2]
- [S4] 當平台是 `swift-xctest` 時,走訪測試檔 應 不進同一層有 `workspace-state.json` 的 `checkouts` 與 `registry`,也不收「沒有 import 測試框架、相對平台根的路徑與檔名也不像測試」的檔,而且答案不隨平台根的資料夾名改變;其他同名資料夾與只符合其中一樣的檔 應 照收;其他平台格式 應 跟改之前相同 [test:t_swift_walk_test_files_only] [scope:3]
- [S9] 當 Swift 合約綁的名字只出現在被排除的檔裡時,合約測試閘的說明 應 寫出檔案要符合的條件(import 或路徑),專案自設 `method_regex` 時也一樣 [test:t_swift_walk_test_files_only] [scope:3]
- [S8] 當初始化替 Swift 純套件印替代指令時,那條篩選 應 對到無參數與帶參數的 Swift Testing 測試與 XCTest 方法,不應 對到名字更長的測試 [test:t_swift_init_run_cmd_package_vs_xcode] [scope:4]
- [S5] 當平台是 Gradle 格式時,模組指令表的錯誤訊息、認模組與依模組選指令 應 跟改之前相同 [test:t_module_cmds_config] [test:t_module_cmd_targets] [keeps] [scope:1]
- [S6] 當實作完成時,下列每一處 應 都改到 [manual:逐處打開核對,設定例用 JSON 解析一次,結果記進實作紀錄] [scope:5]
  - `skills/lumos-project-notes/reference.md`:
    - 〈多模組專案依模組選測試指令〉整節逐條改,凡是把模組講成只有 Gradle 的都要補 Swift(只有 Gradle 能寫表、鍵的資料夾要放 Gradle 建置檔、建置檔要用預設檔名)。
    - 〈多平台〉那段講同一平台底下多個 Gradle 模組的引言、〈測試棧 profile〉的 `swift-xctest` 那句(哪些檔不收)、`guard kill` 段講 `module_cmds` 的那句。
    - Swift 的設定例(JSON 裡反斜線要寫兩個):一列 `swift test`、一列只支援 iOS 的套件用 `cd … && xcodebuild`(照〈實測〉那條)。
    - 講明:鍵與指令裡的路徑都相對平台根、`xcodebuild` 一列只跑得到一個類別、已照舊提示設好的專案要自己把篩選換成新寫法。
  - [[Systems/test-profile-multiplatform]]:表收哪些格式、哪些檔不算 Swift 測試檔。
  - [[Systems/gradle模組認法]]:責任欄與「Swift 套件共用同一支歸屬判斷」。
  - [[Systems/lumos-cli-lifecycle]]:替代指令的篩選為什麼改。
  - [[Projects/iOS跑過才算跑過_計劃]] 與 [[Projects/多模組依模組選測試指令_計劃]]:各加一行,指到本計劃改掉的那一句。
- [S7] 當真的 Swift 專案(App 加兩個套件)寫好表時,合約測試閘 應 對兩個套件各一支綁定測試判綠,把其中一支改壞後 應 判紅 [manual:在自造專案(其中一個套件只支援 iOS)與一個開源 App 的套件上實跑,輸出重點寫成驗證紀錄] [scope:2]

## 預期值表

名稱對照:`App/` 是 App 專案,其餘是套件。例樹:`App/`(沒有建置檔)、`Packages/Pay/Package.swift`、`Packages/Pay/Inner/Package.swift`、`Packages/Ui/Package.swift`;`run_cmd` 是 `RUN app {method}`,表是 {`Packages/Pay`: `RUN pay {method}`}。

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 例樹與例表 | 沒有 `module_cmds_error`;模組平台資料的 `run_cmd` 是 `RUN pay {method}`、`module` 是 `Packages/Pay` | 2026-12-18「IOS同樣要適配多模組」;形狀照 Android 定案 |
| S1 | 鍵是 `Packages`(在、沒有 `Package.swift`) | 有錯誤,含 `Packages` 與 `Package.swift`,不含 `build.gradle` | 寫錯不能安靜落回 `run_cmd`(Android 同條) |
| S1 | 鍵指到只有 `build.gradle.kts` 的資料夾 | 同上 | 跨平台專案最可能的誤寫 |
| S1 | 鍵是 `Packages/Pay:x` | 有錯誤,含「冒號」,不含「Gradle」 | 對 iOS 開發者講 Gradle 沒有意義 |
| S1 | 平台格式是 `python`、寫了表 | 有錯誤,列出 `kotlin-junit`、`java-junit`、`swift-xctest`,仍含「Gradle」與「Package.swift」 | 沒有認模組規則的語言,表永遠對不到 |
| S2 | 測試在 `Packages/Pay/Tests/PayTests/A.swift` | 一項:`Packages/Pay`、`RUN pay {method}`、在表裡 | 需求本身 |
| S2 | 測試在 `Packages/Pay/Inner/Tests/…` | 一項:`RUN app {method}`、不在表裡 | 巢狀套件是另一個套件,往上歸會用錯指令 |
| S2 | 測試在 `Packages/Ui/Tests/…`(沒列) | 一項:`RUN app {method}`、不在表裡 | 沒列到的用預設指令 |
| S2 | 測試在 `AppTests/B.swift`;平台根另有 `Package.swift` 時同一支 | 兩次都是一項:`RUN app {method}`、模組是空 | 實測:21 個專案裡 3 個把 `Package.swift` 放最上層 |
| S2 | 同名測試在 `Packages/Pay` 與 `AppTests` 各一支 | 沒有指令,錯誤列出兩邊 | Android 同條:分不出就不猜 |
| S3 | `mix/` 只有 `build.gradle.kts`、`mix/ios/` 只有 `Package.swift`;同一份快取先查 Kotlin 再查 Swift | `mix/ios` 下的 Kotlin 測試檔歸 `mix`、Swift 測試檔歸 `mix/ios` | 快取鍵少一格就會拿錯 |
| S3 | 同上,順序相反 | 答案相同 | 理由同上一列 |
| S4 | `.deps/checkouts/Dep/Tests/D.swift` 有 `testPay`,`.deps/` 有 `workspace-state.json` | `testPay` 只對到自己那支檔 | 實測:下載資料夾可以自己取名 |
| S4 | `Tools/checkouts/Tests/E.swift` 有 `testE`,同一層沒有 `workspace-state.json` | 找得到 `testE` | 只看名字會丟掉專案自己的測試 |
| S4 | `App/Settings.swift` 有一般函式 `testConnection`、沒有 import 測試框架;`Packages/Pay/Tests/PayTests/A.swift` 有真測試 `testConnection` | 只對到後者;共用查法回 `RUN pay {method}` 一項 | 設計審 r1 正確性席;開源專案有 37 支這種檔 |
| S4 | `AppUITests/Login.swift` 沒有 import、有 `testLogin` | 找得到 | 實測:56 支這種檔裡不少是真測試 |
| S4 | `Runner/Shots.swift` 有 import XCTest、有 `testShots` | 找得到 | 實測:6 支路徑不像測試 |
| S4 | `.deps/registry/downloads/a/b/1.0.0/Tests/F.swift` 有 `testF`,`.deps/` 有 `workspace-state.json` | 找不到 `testF` | 套件工具原始碼:登錄處的下載位置 |
| S4 | 同一棵樹放在 `/…/SpeedTest`、`/…/wt`、`/…/MyTests/app` 三種平台根,`App/Net.swift` 有一般函式 `testNet`、沒有 import | 三次都找不到 `testNet` | 設計審 r2:資料夾名是使用者 clone 時取的,答案不能跟著變 |
| S4 | 平台根用相對路徑 `.` 傳入,`AppTests/B.swift` 有 `testB`、沒有 import | 找得到 `testB` | 單平台的根可能是相對路徑 |
| S4 | `Runner/` 下三支檔:縮排的 `import Testing` 包在 `#if canImport(Testing)` 裡;檔頭有 BOM、第一行就是 `import XCTest`;`import Foundation; import XCTest` 同一行 | 三支裡的測試都找得到 | 設計審 r2 邊界席實跑:三種都是合法寫法,測試照常執行 |
| S9 | 合約綁 `testLogin`,只在 `Verify/LoginChecks.swift`(`import AppTestSupport`)裡 | 判不是真的測試,說明含 `import XCTest` 與 `Tests` | 說明只講 `func test*` 時,使用者寫的正是那樣,查不到原因 |
| S9 | 同上,專案另設 `method_regex` | 說明同時含 `method_regex` 與上面那句條件 | 自設寫法只換函式的比法,檔案篩選照套 |
| S4 | `Src/C.swift` 只有 `import TestingSupport` 與 `testC`;`Src/D.swift` 是 `@preconcurrency import XCTest` 與 `testD` | 找不到 `testC`、找得到 `testD` | 名字相近的模組不是測試框架 |
| S4 | `python` 平台在 `checkouts/test_a.py` 有 `test_x`,同一層有 `workspace-state.json` | 照舊找得到 | 只影響 Swift |
| S8 | 篩選的正規式比 `PayTests.arg(n:)`、`PayTests.S/arg(n:)`、`PayTests.freeOne()`、`PayTests.PayX/testPay` | 填對應的方法名時各自對到 | 實測 2026-12-23 列出的名稱形狀 |
| S8 | 填 `freeOne` 比 `PayTests.freeOneMore()`;填 `testPay` 比 `PayTests.PayX/testPayLater` | 都對不到 | 名字更長的不能連帶選中 |
| S6 | 照 S6 清單逐處打開 | reference 四處(依模組選指令整節、〈多平台〉引言、〈測試棧 profile〉、`guard kill` 段)都講到 Swift;設定例兩列(`swift test`、只支援 iOS 的 `cd … && xcodebuild`)能用 JSON 解析、篩選寫法帶邊界;講明路徑相對平台根、`xcodebuild` 一列只跑得到一個類別、舊設定要自己換;其餘五篇各有清單指定的那一句 | 限制寫在〈不做〉,使用者要看得到 |
| S7 | App 加兩個套件(其中一個只支援 iOS),各綁一支測試,表列兩個套件 | 兩支都綠;把其中一支的正式碼改壞,那支變紅、另一支仍綠 | 2026-12-18「IOS同樣要適配多模組」 |

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 以 `Package.swift` 所在資料夾當模組 | 21 個開源 App 裡 13 個有套件測試;清單檔內容常用迴圈與自訂路徑,讀內容不可靠 | 實測 2026-12-23:數 21 個開源 App 的測試檔在不在 `Package.swift` 底下,細節在〈實測〉 |
| 沿用模組指令表的形狀 | 同一個問題在 Android 已定案並上線;另立一套是第二種做法 | [[Projects/多模組依模組選測試指令_計劃]] |
| 平台根的套件不算模組 | 根的測試本來就由 `run_cmd` 負責 | [[Systems/gradle模組認法]];本計劃〈實測〉 |
| 指令用套件資料夾參數指到套件 | 從平台根實跑,只跑那個套件;`swift test --help` 寫明 `--package-path` 指定要操作的套件、`--filter` 收正規式 | 實測 2026-12-23:Swift 6.4.4 自造套件實跑四個名字 |
| 篩選寫法改成左括號或行尾 | 舊寫法對帶參數的測試跑 0 支,新寫法三種各跑 1 支 | 實測 2026-12-23:Swift 6.4.4 自造套件,兩種寫法各跑三個名字 |
| 下載資料夾看 `checkouts` 加 `workspace-state.json` | 套件工具的原始碼把這兩個名字寫死在同一個資料夾;Xcode 自取名字的下載資料夾也是同樣內容;真實專案把套件下載在專案根 | https://github.com/swiftlang/swift-package-manager/blob/main/Sources/Workspace/Workspace%2BConfiguration.swift ;https://github.com/kickstarter/ios-oss/blob/main/.circleci/config.yml ;實測 2026-12-23:兩種工具各指到自取的名字 |
| 正式碼的 `func test…` 不算測試 | 蘋果的語言服務認測試也不只看函式名,還看外層類別有沒有繼承;這裡不解析語法,用 import 加路徑近似 | https://github.com/swiftlang/sourcekit-lsp/blob/main/Sources/SwiftLanguageService/SyntacticSwiftXCTestScanner.swift ;實測 2026-12-23:21 個開源專案 11207 支檔的分布 |
| 路徑像不像測試沿用 `_cs_choice_test_name` | 專案已有三套判法。沒有 import 又被判不像測試的,這一套 37 支(逐支看過全部不是測試)、測試地圖那支 42 支、測試資料夾免家那支 85 支;不再加第四套 | 實測 2026-12-23:21 個開源專案各用三套判法重跑一次 |
| 只支援 iOS 的套件先進套件資料夾再叫 `xcodebuild` | 沒有專案檔的套件資料夾可以直接用 scheme 測試 | https://www.jessesquires.com/blog/2021/11/03/swift-package-ios-tests/ ;實測 2026-12-23:Xcode 27.3 自造套件在模擬器跑 1 支 |
| 完整測試名稱留給下一份 | 列出的扁平清單可以交給篩選旗標 | 實測 2026-12-23:讀 Xcode 27.3 的 `man xcodebuild`,並把 8 種寫法列出的名稱餵回去各跑 1 支 |

## 實務隱患

- **併發**:已排除——沒有新的共用狀態,快取是同一次執行自己的。
- **效能**:只有寫了表的平台多讀檔案系統,成本跟 Android 相同;略過下載資料夾會讓走訪變少。
- **安全**:表裡的指令跟 `run_cmd` 一樣來自專案設定,信任程度不變。訊息裡的外來文字照舊截短消毒。
- **相容**:Swift 平台少算兩種檔——綁到正式碼函式或下載套件測試的合約,走工作目錄的檢查會判成不是真的測試(那本來就守不住東西);真測試被誤排除時(例:只繼承自家基底類別、自己沒有 import,路徑也不像測試),把檔名或資料夾取成 `Tests` 結尾就會收,說明會印這個條件。被排除的那支若跟別處的真測試同名,就只剩別處那支、不會有任何提示:`E2E/LoginFlow.swift` 的 `testLogin` 被排除、套件裡也有 `testLogin` 時,合約只跑套件那支,綠了就算綠(改之前是判證不出);21 個專案裡沒有這種檔。讀提交樹判「名字在不在」的那幾道(表態、筆記綁定)不套這條:綁到正式碼函式、或進了版控的相依套件測試時,兩邊會不一致(那幾道說找得到,走工作目錄的說不是測試)。名字像測試的正式碼(`SpeedTest.swift`、`ABTest/`)仍會被當成測試檔,跟改之前一樣。
- **資料與外部呼叫**:已排除——不寫資料、不連網。
- **使用者容易踩的**:只支援 iOS 的套件不能用 `swift test`(它在 Mac 上編譯),要先進套件資料夾再叫 `xcodebuild`(寫法見〈實測〉),而那會碰到〈不做〉第一項;說明文件要講。

## 回退

還原這個提交即可,沒有資料格式變動。已照新提示換過篩選的設定檔,舊版照樣能用。退版後留著 `module_cmds` 的 Swift 平台會回到「只有 Gradle 能用」的錯誤,綁定測試全部判證不出、高風險推送被擋,要把表從設定拿掉。

## 審計修正紀錄

- r1(2026-12-23,四席):17 條/blocking 3/全部折入。兩個 blocking 同一個根因(把不該算的檔當成自己的測試,或反過來丟掉自己的),從比資料夾名字換成看結構;第三個是建置檔的判斷寫成兩份。席報告在 `governance/review-reports/iOS多模組依模組選測試指令/`。
  - 折入後另派一席只看差異核對鏡像,五點再折:登錄處的下載位置、import 怎麼比、平台根自己的名字、不一致的範圍、既有測試會空轉。
  - 不加新規則的最小解為什麼不夠:不略過下載資料夾與正式碼函式,使用者沒寫錯任何東西也會被判證不出,而且訊息叫他去改相依套件或正式碼。
- r2(2026-12-23,四席):14 條/blocking 3/全部折入。三條 blocking 是兩個根因加一個做法問題:路徑判法看了平台根的名字,答案跟著資料夾名變(改成只看相對路徑);被排除時說明指錯方向(寫法提示補條件);又寫了一套路徑判法(改用既有的 C# 那支)。
  - 不加提示格的最小解為什麼不夠:只改 `attr_hint` 的話,專案自設 `method_regex` 時整句會被換掉,那些專案還是看不到原因。
