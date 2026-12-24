---
type: project
status: done
created: 2026-12-18
updated: 2026-12-18
tags:
  - type/project
  - status/done
  - scope/guards-gates
lands_in:
  - Systems/bound-tests-gate
  - Systems/test-profile-multiplatform
  - Systems/lumos-cli-lifecycle
---
# iOS跑過才算跑過_計劃

## 白話

[[Projects/iOS平移總路線_計劃]] 的第 0 層。合約測試閘、規格閘、之後的選擇點,都靠「測試有沒有真的跑」判紅綠;這一層把 Swift 專案上這個判斷修準,四件事:認得 Apple 新測試框架(Swift Testing)印的總結行、找測試時不進編譯產物的資料夾、初始化時純套件多給一條不開模擬器的替代指令當提示、把在兩個真實 App 上重驗 2026-09 那次補棧的結果寫成驗證紀錄。

## 需求原話

- 2026-12-18:「你可以跟Android多模組那邊協同，讓他完成通知你，你可以先沿著基本架構補足IOS的部分，等他多模組完成，你在借鑑」
- 2026-12-18(編排者報告總路線分層並說接下來做第 0 層,使用者答):「好」

## 為什麼

2026-12-18 在 Xcode 27.3、Swift 6.4.4 實測:

- 只用 Swift Testing 的測試,跑 1 支時 XCTest 那行固定印「Executed 0 tests」,Swift Testing 另印一行「Test run with 1 test in 0 suites passed」。現行樣式只認前者,真的跑過的測試會被判成沒證據。
- Swift 套件跑過測試後,編譯資料夾裡會產生一支測試進入點的檔,裡面有 8 個名字以 test 開頭的函式;找測試的走訪沒略過那個資料夾,自造樣本實際 5 支、工具找到 13 支。合約綁到這種假名字會被當成真的存在。
- 初始化只給 xcodebuild 加模擬器那一種指令;不用 iOS 專屬介面的純套件不開模擬器跑同一個小模組約 15 秒,開模擬器約 27 到 33 秒。但套件用到 iOS 專屬介面(例如 UIKit)時,不開模擬器的跑法在這台 Mac 上直接編譯失敗(實測:宣告只支援 iOS、原始碼 import UIKit 的套件,錯誤是 unable to resolve module dependency: 'UIKit'),所以不能把預設指令換掉,只能當替代提示。

PRIOR-ART: 兩種測試框架各自的總結行都是工具自己印的固定字樣,照既有做法(以測試格式為鍵的「跑過的證據」樣式表,jest 與 vitest 已是一條樣式吃兩家)加一個分支,不另建機制。Xcode 另有結果檔可讀成 JSON(C# 就是改讀結果檔),這一版不採:純套件不開模擬器的跑法不產結果檔,兩種跑法要兩套讀法;等選擇點那一層需要逐支判紅時再評估。

RETIRE-IF: Swift 的合約測試與選擇點都改讀結果檔之後,這條主控台樣式只剩保尾巴用途,屆時比照 C# 那一列降成非證據。

## 範圍

1. 「跑過的證據」的 Swift 樣式加 Swift Testing 總結行:樣式字串另立具名常數 _RAN_EVIDENCE_SWIFT_RE(放在 jest 那條樣式常數旁邊),是「XCTest 的 Executed 行」與「Swift Testing 總結行」兩個分支;Swift Testing 分支錨在行首,行首到「Test run with」之間只准出現色碼、非文字的符號、同一行的空白,合計最多 12 個,不借用 jest 那段行首前綴(那段會吃「字加冒號」的前綴,記錄行就擋不住)。這條字串有兩個讀者——去色後對整段找的那個、輸出太長要截斷時逐行找而且不去色的那個——兩個都要認得帶色碼的總結行。同一列的實測說明與修法提示一起改:修法提示要同時講 xcodebuild 的 -quiet 與兩種測試框架。落在 [[Systems/bound-tests-gate]]。
2. 找測試與掃程式碼共用的略過目錄清單加 Swift 套件的編譯資料夾與 Xcode 的衍生資料夾;落在 [[Systems/test-profile-multiplatform]],並在那篇留一行講這張清單有九個讀者。
3. 初始化:Swift 專案根目錄是純套件時(本篇的「純套件」=根目錄有 Package.swift,而且根目錄沒有任何名字以 .xcodeproj 或 .xcworkspace 結尾的項目;只看根目錄這一層),測試指令照舊給 xcodebuild 那一條,另在「請先確認」那段說明後面多一句替代指令提示,單一語言的骨架與多平台骨架都一樣。替代指令的字面存成常數 _SWIFT_PKG_SKELETON_RUN_CMD,內容固定是 `swift test --filter '[./]{method}(\(\)|$)'`(篩選放在單引號裡;2026-12-23 起改成 `(\(|$)`,因為要求左右括號相連時帶參數的測試跑 0 支,見 [[Projects/iOS多模組依模組選測試指令_計劃]]);提示要講明只適用於不用 iOS 專屬介面的套件。探測照既有 Android、C# 那兩個探測的寫法(第一次用到才掃、之後沿用)。落在 [[Systems/lumos-cli-lifecycle]]。
4. 落地後會變成過時說法的地方一起改:骨架指令表上方「Executed 那行是唯一證據」的註解、[[Systems/測試假綠形態]] 講怎麼接住 iOS 假綠的那一段、[[Issues/多平台設定下測試指令被默默略過]] 講 iOS 那道閘看什麼的那一句、[[Systems/test-profile-multiplatform]] 寫「尚無真專案跑過」的那一行。 [noclause:只改註解與筆記的說法,沒有行為]
5. 重驗 2026-09 那次補棧:把 2026-12-18 在 isowords 與 IceCubesApp 兩個開源 App 複本上跑的結果(找到幾支測試、跟 Xcode 實際跑的支數對不對得上、初始化猜的技術棧、各道檢查的反應)寫成一篇驗證紀錄,掛到 [[Projects/iOS與Node後端補棧_計劃]] 與本篇。 [noclause:寫驗證紀錄,沒有程式行為]

## 驗收條款

- [S1] 當測試輸出有一行是 Swift Testing 的總結行(行首只有符號與空白,接「Test run with N test(s)」)且 N 至少是 1,不論通過或失敗,系統應判定有跑過的證據 [scope:1] [test:t_swift_ran_evidence_two_frameworks]
- [S2] 當測試輸出的 XCTest 行是 0 支,而且沒有 N 至少是 1 的 Swift Testing 總結行(篩選對不到、只有「No matching test cases were run」警告、總結行寫 0 支、帶 -quiet 沒有任何一行),系統應判定沒有證據並給修法提示(提示同時講到 xcodebuild 的 -quiet 與兩種測試框架) [scope:1] [test:t_swift_ran_evidence_two_frameworks]
- [S3] 當「Test run with N tests」字樣出現在行的中間(前面有文字,例如測試自己印的訊息或記錄行),系統應不把它當成證據 [scope:1] [test:t_swift_ran_evidence_two_frameworks]
- [S4] 當測試輸出有 XCTest 的「Executed N tests」且 N 至少是 1,系統應照舊判定有跑過的證據 [scope:1] [keeps] [test:t_swift_ran_evidence_two_frameworks]
- [S5] 當專案的測試檔所在位置底下有 Swift 套件的編譯資料夾(.build)或 Xcode 的衍生資料夾(DerivedData),系統應不把裡面的檔算進找到的測試 [scope:2] [test:t_swift_discovery_skips_build_dirs]
- [S6] 當初始化判定是 Swift 專案、而且根目錄是純套件,系統應在骨架的「請先確認」說明裡多寫一句替代指令提示,內含 _SWIFT_PKG_SKELETON_RUN_CMD 的字面與「只適用於不用 iOS 專屬介面的套件」這個條件(單一語言的骨架與多平台骨架都適用) [scope:3] [test:t_swift_init_run_cmd_package_vs_xcode]
- [S7] 當初始化判定是 Swift 專案,不論根目錄是不是純套件,系統應照舊把測試指令給成 xcodebuild 那一條;根目錄不是純套件(有 Xcode 專案檔或工作區、Package.swift 只在子資料夾、不是 Swift 專案)時不寫那句提示 [scope:3] [keeps] [test:t_swift_init_run_cmd_package_vs_xcode]
- [S8] 當同一段輸出交給截斷用的逐行讀者(不去色碼),而總結行的符號前後帶色碼,系統應照樣認得那一行是證據行 [scope:1] [test:t_swift_ran_evidence_two_frameworks]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 「Executed 0 tests」那行,加一行「✔ Test run with 1 test in 0 suites passed after 0.021 seconds.」 | 有證據 | 實測 2026-12-18:xcodebuild 加 -only-testing 只跑一支 Swift Testing 測試的輸出 |
| S1 | 一行「✘ Test run with 1 test in 0 suites failed after 0.001 seconds with 1 issue.」 | 有證據(有跑過;紅綠由結束碼判,實測結束碼 1) | 實測 2026-12-18:把被測函式改壞後跑同一支 |
| S2 | 「Executed 0 tests」那行加「** TEST SUCCEEDED **」,沒有 Swift Testing 總結行 | 沒證據,附修法提示 | 實測 2026-12-18:xcodebuild 加 -only-testing 指到不存在的測試,結束碼 0 |
| S2 | 只有一行「warning: No matching test cases were run」 | 沒證據 | 實測 2026-12-18:swift test 的篩選對不到,結束碼 0 |
| S2 | 總結行寫「Test run with 0 tests」 | 沒證據 | 編排者推定:沒實測到這個輸出;比照 XCTest 那行 0 支不算 |
| S3 | 一行開頭是別的文字,後面才出現「Test run with 5 tests in 1 suite passed」 | 沒證據 | 編排者推定:比照既有 jest 樣式「開頭錨在行首」的規矩,測試標題或記錄行裡剛好有這串字不算 |
| S5 | 測試檔在 Tests 底下一支,另在 .build 與 DerivedData 底下各放一支含 test 開頭函式的檔 | 只找到 Tests 底下那支的測試 | 實測 2026-12-18:自造套件實際 5 支測試、工具找到 13 支,多的 8 支都來自 .build 底下的 test_entry_point.swift |
| S1 | 一行「━ Test run with 5 tests in 1 suite passed after 0.001 seconds with 1 known issue.」 | 有證據(行首符號不是勾也不是叉) | 實測 2026-12-18:設計審邊界席在 Swift 6.4.4 跑帶已知問題標記的測試抄下的總結行 |
| S6 | 根目錄有 Package.swift 與四支 .swift,沒有 Xcode 專案檔或工作區 | 測試指令仍是 xcodebuild 那一條;「請先確認」多一句,內含 `swift test --filter '[./]{method}(\(\)\|$)'` 與「不用 iOS 專屬介面」字樣 | 實測 2026-12-18:這條篩選對 Swift Testing 的「模組.函式()」、套在 Suite 裡的「模組.Suite/函式()」、XCTest 的「模組.類別/方法」各對到剛好一支,名字更長的不會連到;結尾寫成只收行尾或「()」加行尾的寫法對 Swift Testing 全部對不到(編排者與設計審兩席各自實測)。不換預設指令是因為 iOS 專用套件不開模擬器會編譯失敗(編排者與兩席各自實測) |
| S8 | 一行「色碼 ✔ 色碼 Test run with 2 tests in 1 suite passed after 0.001 seconds.」逐行、不去色碼比對 | 認得 | 編排者推定:沒實測到 swift test 在什麼情況下會對總結行上色;比照 jest 那條樣式兩個讀者都要吃得到色碼的既有規矩 |

## 不做

- 不讀 Xcode 的結果檔(理由見 PRIOR-ART)。
- 不自動判斷套件用不用得到 iOS 專屬介面(看套件宣告的平台或原始碼的 import 都只是字面,條件編譯與相依套件會讓它判錯),所以預設指令一律不換,替代指令只當提示。
- 不替 Swift 做「測試指令自己沒跑起來」與「測試失敗」的區分:Swift 的編譯失敗照舊被當成紅(C# 與 Python 已有這個區分);等選擇點那一層要逐支判紅時一起做。
- 不處理多套件專案根目錄找不到測試目錄的問題(IceCubesApp 整個專案根目錄實測找不到單元測試目錄);那是總路線第 7 層多模組的事。
- 使用者自訂路徑的衍生資料夾(例如用參數指到別的名字)認不出來,照舊會被掃到。
- 帶參數的 Swift Testing 測試(名字後面有參數標籤),提示裡的篩選寫法對不到;篩選左邊只錨「點或斜線」,不同模組或類別裡同名的測試會一起被選到。要使用者自己改指令。
- 相依套件原始碼的其他落腳處(Pods、Carthage 的 Checkouts、不在衍生資料夾底下的 SourcePackages)這一版不加進略過清單。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| Swift Testing 總結行字樣 | 實測七種跑法的輸出:swift test 與 xcodebuild 各自篩到 Swift Testing 1 支、XCTest 1 支、對不到、失敗、帶 -quiet | 實測 2026-12-18:在 Xcode 27.3、Swift 6.4.4 的自造兩模組套件上跑七種跑法(swift test 篩到 Swift Testing 一支、對不到、篩到 XCTest 一支;xcodebuild 篩到 Swift Testing 一支、對不到、篩到 XCTest 一支、帶 -quiet),另加把被測函式改壞後的失敗輸出,逐一抄下輸出行(樣本原樣放進綁定測試) |
| 兩種框架可並存於同一測試模組 | Apple 官方講兩種框架怎麼並存的場次 | https://developer.apple.com/videos/play/wwdc2026/267 |
| 編譯資料夾裡的測試進入點檔 | 實測:套件跑過 swift test 後 .build 底下出現 test_entry_point.swift,含 testCase、testSuite 等 8 個函式 | 實測 2026-12-18:同一個自造套件跑 swift test 之後列出 .build 底下的 .swift 檔 |
| 替代指令的單支篩選寫法 | 實測:篩選是正規式;字面 `[./]{method}(\(\)\|$)` 對 Swift Testing 的自由函式、Suite 裡的函式、XCTest 的方法各對到剛好一支,不連到名字更長的測試;只收行尾、或「()」加行尾的寫法對 Swift Testing 全部對不到 | 實測 2026-12-18:編排者在自造套件試十種篩選寫法,設計審正確性席與邊界席各自另造套件重跑,三邊結果一致 |
| 純套件不換預設指令 | swift test 只在主機上建置,套件用到 UIKit 就編不過;通行做法是在套件目錄用 xcodebuild 加模擬器 | https://forums.swift.org/t/unable-to-run-unit-tests-with-swift-test-when-building-for-ios/64212 ; https://www.jessesquires.com/blog/2021/11/03/swift-package-ios-tests/ ; 實測 2026-12-18:自造只支援 iOS、import UIKit 的套件跑 swift test,編譯失敗 |

## 實務隱患

- 已排除:金流:只改測試輸出的判讀、找測試時略過的資料夾、初始化給的指令字串
- 已排除:對外送出:不寄送、不呼叫外部服務
- 已排除:不可逆:沒有資料寫入;還原提交就回到原行為
- 略過目錄清單是多處共用的:健檢數程式檔、符號檢查掃程式碼、找測試檔、測試目錄偵測(含原始碼集候選)、派工鏡頭備援、計劃裡路徑開頭的判斷、選擇點覆蓋掃描,共九個讀者;加兩個名字會讓它們不再進 .build 與 DerivedData(選擇點覆蓋掃描例外:它對共用清單的名字只在 src 以外才略過,而且只掃 Kotlin 與 Java,對 Swift 沒有實際影響),別的語言的專案裡剛好叫這兩個名字的資料夾也一樣。刻意改共用清單而不是只在找測試那一處略過:這兩個資料夾裡除了測試進入點檔,還有相依套件的整份原始碼(實測一個真實 App 的模組,衍生資料夾裡的相依套件有 286 支 .swift),別的讀者掃進去同樣是錯的;猜技術棧用的另一張略過表本來就有這兩個名字。這兩個名字是建置工具的固定產物名,判斷不會有人把自己的原始碼放在裡面。
- 守衛面碰得到:第 1 項改的是合約測試閘判「有沒有真的跑」的樣式,放寬錯了會讓沒跑的測試被當成跑過,所以走完整設計審。
- 總結行前面的符號隨終端機與版本不同(實測有勾號、叉號,帶已知問題時是一條橫線),樣式只要求「行首是非文字符號、色碼、空白」,不列舉符號;測試自己在行首印一模一樣的字樣騙得過,這跟既有各家樣式同一個天花板(不防刻意偽造)。
- 被停用或條件不成立而跳過的 Swift Testing 測試,總結行照樣寫「1 test … passed」(設計審兩席實測),所以綁到被停用的測試會被判成有跑過;XCTest 被跳過的測試也算進 Executed 的支數,是同一個天花板。
- 升級後,原本綁到編譯資料夾裡假測試名(例如 testCase、testSuite)的合約,會從「測試存在」變成「懸空」而被擋;這是預期行為,出口是改綁真的測試。

## 審計修正紀錄

- r1(2026-12-18,四席):9 條/blocking 2/預設指令不換只給提示、篩選字面寫死,另七條小的全折。
- 席報告與收貨紀錄在 governance/review-reports/iOS跑過才算跑過/ 底下的 r1 各檔。

## 回退

出事故時用 git revert 還原這一個功能提交,回到只認 XCTest 總結行、略過清單不含那兩個資料夾、初始化只給 xcodebuild 指令的原行為;沒有寫入任何資料,不用救資料。初始化的預設指令這一版沒有換,已經產出的設定不受影響。還原後只用 Swift Testing 的測試會回到被判成沒證據(原本的誤判),綁了這類測試的合約會被擋,要一併知道。

REVISIT:[when-status:Projects/iOS平移總路線_計劃=done|superseded][by:2027-06-30] 總路線收尾時回頭看「跳過的測試也算跑過」與「編譯失敗被當成紅」兩條有沒有在選擇點或測試防竄改那一層收掉;沒有就各開一篇問題單
