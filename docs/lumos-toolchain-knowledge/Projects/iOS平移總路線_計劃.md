---
type: project
status: doing
created: 2026-12-18
updated: 2026-12-26
tags:
  - type/project
  - status/doing
  - scope/guards-gates
lands_in:
  - Systems/test-profile-multiplatform
  - Systems/test-guard
  - Systems/回合結束寫法檢查
  - Systems/棧別提問表態閘
related:
  - "[[Projects/CSharp後端平移總路線_計劃]]"
  - "[[Projects/Android多模組支援總路線_計劃]]"
  - "[[Projects/iOS與Node後端補棧_計劃]]"
  - "[[Projects/iOS改動選擇點_計劃]]"
  - "[[Projects/iOS端到端驗收工具_調研]]"
  - "[[Projects/iOS效能檢查工具_調研]]"
---
# iOS平移總路線_計劃

## 白話

替 Android 加的機制(選擇點、測試防竄改、推送前真的擋的檢查、寫法型錄、資安、實機驗收、效能、多模組),平移成 iOS(Swift、Xcode、Swift 套件)版。這篇只排**總順序與每層的邊界**;每一層各自開計劃、各自過規格閘與設計審。做法比照 [[Projects/CSharp後端平移總路線_計劃]]。

## 需求原話

- 2026-12-18:「我想調研IOS的平移」
- 2026-12-18:「新工作應該會碰到IOS開發，我想接續在Android那邊的多模組之後，IOS同樣要適配多模組，然後mac是不是要先更新？」
- 2026-12-18:「你可以跟Android多模組那邊協同，讓他完成通知你，你可以先沿著基本架構補足IOS的部分，等他多模組完成，你在借鑑」
- 2026-12-18(編排者提議拿開源的真實 iOS App 當實驗場地,使用者答):「可以」
- 2026-12-22(編排者建議先把第 1 層剩下三塊做完、再做多模組,使用者答):「照建議，再做多模組」

## 為什麼

使用者 2026-12-18 原話:「我想調研IOS的平移」「新工作應該會碰到IOS開發，我想接續在Android那邊的多模組之後，IOS同樣要適配多模組」;之後再指示:「你可以跟Android多模組那邊協同，讓他完成通知你，你可以先沿著基本架構補足IOS的部分，等他多模組完成，你在借鑑」。

所以順序是:**不碰多模組的基本機制先做,多模組那一層等 [[Projects/Android多模組支援總路線_計劃]] 收尾再開**。做 Android 多模組的會談(「Android 機票預訂功能」)已答應整條路線標 done 時通知。

2026-09-08 做過一次 iOS 補棧([[Projects/iOS與Node後端補棧_計劃]]),只補了三塊:測試怎麼認、效能提問六題、寫法慣例技能;當時沒有 Xcode、沒有真專案,只用自造樣本驗。這次機器已是 macOS 27.3、Xcode 27.3、Swift 6.4.4、iOS 27.3 模擬器,可以真跑。

PRIOR-ART: 每層優先借 iOS 既有工具,不自建:ast-grep 內建的 Swift 文法(選擇點與回合結束檢查;跟 Kotlin、C# 同一個引擎)、SwiftLint 的 SARIF 輸出(新增告警閘;它自己的基準檔不用,閘已經用兩版差集做同一件事)、Xcode 自帶的結果檔讀取工具與套件管理工具的 JSON 輸出(列模組、列測試、讀測試結果)、Semgrep 與 osv-scanner 與 gitleaks(資安)、Maestro 與 XCUITest(模擬器上的端到端驗收)、XCTest 的啟動與卡頓量測加 xctrace(效能)。不採:Muter(Swift 的變異測試工具,只能指定到檔、不能只變異改到的行,也沒有常數加減一這種壞法)、mull(Swift 支援已關閉)、Periphery(開源版已封存轉商用)、CodeQL(還不支援 Swift 6.4)。出處見〈依據來源〉。

RETIRE-IF: 使用者的工作確定不碰 iOS,或某一層在真的 iOS 專案上連續兩個月零觸發,那一層就停止擴充、只維持不壞。

## 實測盤點(2026-12-18)

場地兩個,都是開源 App 的淺層複本,放在會談暫存區、不改原作者任何東西,用工具鏈主線那支工具跑:

- isowords:單一套件、124 個模組(86 個函式庫、34 個測試模組),測試以 XCTest 為主。
- IceCubesApp:13 個各自獨立的本地套件加一個 Xcode 專案,只能在 iOS 模擬器跑,測試用 Swift Testing。

**誠實地沒查的**(有印提醒,不是假裝通過):

1. **選擇點**:把正式碼的 `<` 改成 `<=`,回「改到的行 0」,並提醒「選擇點只看 Kotlin,沒看過它們」。
2. **測試防竄改**:刪掉測試裡一個斷言,候選 0 條,並提醒「作弊比對只看 Kotlin/Java,沒比過它們」。
3. **新增告警閘**:專案沒有任何檢查工具設定,整道回「刻意不查」;初始化也沒有替 Swift 專案產任何檢查設定。

**會誤判的**:

4. **「有沒有真的跑」的判法**:現行靠輸出裡的「Executed N tests」。IceCubesApp 的 Models 模組只用 Swift Testing,輸出是「Executed 0 tests」加另一行「Test run with 16 tests … passed」;照現行判法,16 支真的跑過的測試會被當成沒跑。
5. **初始化給的測試指令**只有 xcodebuild 加模擬器那一種;純套件其實可以不開模擬器直接跑(同一個小模組:不開模擬器約 15 秒、開模擬器約 27 到 33 秒,含編譯)。

**本來就能用的**:風險分級、Swift 效能提問六題、架構對齊的對照檔與慣例技能、資安盤點、改檔推筆記。

**在自造小樣本上驗過、可以當地基的**:

- 一行指令列得出每個模組、是不是測試模組、各自的檔案清單。
- ast-grep 認得 Swift 的比較運算式;手動把 `<=` 改成 `<` 後,只跑那個模組的測試會翻紅。
- 模擬器上可以只跑一個模組;結果檔能用命令列讀成 JSON(通過、失敗、跳過、預期失敗各幾支)。

## 分層順序

| 層 | 內容 | 為什麼排這裡 |
|---|---|---|
| 0 跑過才算跑過(2026-12-18 實作完成,[[Projects/iOS跑過才算跑過_計劃]]) | 「有沒有真的跑」同時認 XCTest 與 Swift Testing 兩種輸出;找測試不進編譯產物的資料夾;初始化對純套件多給一句不開模擬器的替代指令(預設指令不換:用到 iOS 專屬介面的套件不開模擬器會編譯失敗,實測);兩個場地重驗 2026-09 那次補棧的結果在 [[Verification/2026-12-18_iOS補棧在真實App重驗]] | 最小,而且是後面每一層判紅綠的地基;判錯會讓選擇點與合約測試全部失準 |
| 1 檢查閘真的擋 | SwiftLint 的 SARIF 接進新增告警閘(沒接時健檢與初始化提醒並給可貼範本,不替使用者寫宣告檔;既有告警靠閘的兩版差集濾掉);編譯器告警從結果檔取;原始碼裡就地關掉告警的寫法(SwiftLint 的停用註解、Swift 6.4 的就地關告警標記)要提醒;ast-grep 的 Swift 規則包接回合結束寫法檢查 | 每天推送都會碰到 |
| 2 選擇點(2026-12-24 實作完成,[[Projects/iOS改動選擇點_計劃]]) | 語言表加 Swift 一列、Swift 的壞法規則包、判哪支測試紅了改讀測試結果檔;解析出錯的節點跳過不挑壞法 | 引擎與 C# 那次同一條路([[Projects/CSharp選擇點回指_計劃]]),實測已證明零件齊 |
| 3 測試防竄改(第一塊 2026-12-25 實作完成,[[Projects/iOS測試防竄改_計劃]];第二塊綁到停用測試要擋 2026-12-26 實作完成,[[Projects/iOS綁到停用測試要擋_計劃]]) | 測試比對認 Swift:兩種測試框架各自的「看起來在、其實沒在擋」寫法(跳過、停用、預期失敗、已知問題、測試計劃裡的略過清單、方法名不是 test 開頭) | C# 第一版([[Projects/CSharp測試比對_計劃]])另開新機制,審了四輪收不了而作廢;第二版([[Projects/CSharp測試比對第二版_計劃]])沿用現成的比對流程、只換讀原文的前端才上線。這一層照第二版的形狀做:流程、放行與新增告警閘都不動,只多一個切 Swift 原文的前端 |
| 4 型錄與盲判 | Swift 寫法慣例技能補〈情境決策表〉與檢查型錄,接情境題表態與盲判 | 要有真專案的業務寫法當語料,排在引擎之後 |
| 5 資安與架構 | Swift 的資安靜態規則、相依套件弱點掃描、秘密掃描、隱私清單缺漏檢查;架構範本加 Swift 一棧 | 沿用 C# 第 4 層已抽好的資安證據介面 |
| 6 端到端驗收與效能 | 模擬器上的端到端驗收(功能對照表、查證紀錄沿用 Android 的形狀);效能逐層:啟動與卡頓量測(要實機,先不做)→xctrace 錄製匯出 | 最重、最依賴真 App,排最後 |
| 7 多模組 | 先支援 Swift 套件拆模組(單一套件多模組、多個本地套件兩種),再支援單一 Xcode 專案檔(含 Xcode 16 起的同步資料夾);列模組、檔案歸模組與正式碼或測試碼、依模組換測試指令 | 使用者指示等 Android 多模組收尾再借鑑;那邊 2026-12 已定案「模組資料夾對測試指令」的表,這一層直接沿用 |

第 1 層切成四塊、各開一份計劃(2026-12-18 編排者排的順序):①SwiftLint 接新增告警閘的提醒與範本([[Projects/iOS新增告警接SwiftLint_計劃]]);②Swift 的 ast-grep 規則包接回合結束檢查([[Projects/iOS規則包接回合結束檢查_計劃]]);③編譯器告警轉成報告([[Projects/iOS編譯器告警進新增告警閘_計劃]]);④就地關告警沒寫理由就擋([[Projects/iOS就地關告警要提醒_計劃]])。

四塊的切法與順序使用者 2026-12-22 確認(原話「照建議，再做多模組」):後三塊依序做完,再開第 7 層多模組,第 2 到 6 層排在多模組之後。

REVISIT:2027-01-18 第 1 層最後一塊(就地關告警的提醒)開一份計劃 [closed:2026-12-23 開成 iOS就地關告警要提醒_計劃]

第 6 層的做法(使用者 2026-12-26 指示,原話「比照Android的E2E流程，排在後面做，調研適合的工具」「還有效能檢查那一段」):端到端驗收與效能檢查兩段都比照 Android 那套流程([[Projects/Android端到端驗收_計劃]]、[[Projects/Android逐層診斷_計劃]]),排在後面;開計劃前先調研適合的工具。兩篇調研 2026-12-26 寫好:[[Projects/iOS端到端驗收工具_調研]](Maestro、只在模擬器跑操作流程與截圖)、[[Projects/iOS效能檢查工具_調研]](全用 Apple 自帶工具)。承重的最小實驗同一天跑過、工具定案。使用者同一天說沒有實體 iPhone,所以記憶體與「有沒有變慢」兩塊先不做;操作流程與截圖改在模擬器驗是跟 Android 不同的例外,使用者 2026-12-26 同意。操作流程與截圖這一塊 2026-12-27 做完([[Projects/iOS端到端驗收_計劃]],實跑見 [[Verification/2026-12-27_iOS端到端驗收在模擬器上實跑]]);效能那一塊還沒開計劃。

第 7 層分塊開計劃:①每個 Swift 套件各設一條測試指令([[Projects/iOS多模組依模組選測試指令_計劃]]);②自動填 Xcode 的「測試模組/類別/方法」完整名稱,連同補認漏掉的 Swift Testing 寫法([[Issues/Swift測試有兩成多認不出來]],計劃在 [[Projects/iOS測試照名字自動對到完整名稱_計劃]],2026-12-24 實作完成)。兩塊做完後回第 2 到第 6 層。

第 4 到 6 層凡是只靠文字判讀 Swift 寫法的地方,寫計劃時先照官方文件把「同一件事的所有寫法」列成表(每種寫法一列、標要不要認、不認的寫進「抓不到的」),第一輪代碼審就派一席上網對照那張表。依據是第 3 層代碼審跑到第五輪:等待與停用的寫法每輪補一批、每輪又露出沒列到的寫法(卷證 `governance/review-reports/code-iOS測試防竄改/cap-retro.json`)。

第 0 到 6 層在單模組假設下做,凡是「這支檔屬於哪個模組、該跑哪個指令」的地方留成一個查表點,第 7 層再接上;不在第 0 到 6 層自己發明模組認法。

## 不做

- 不支援 CocoaPods(套件來源 2026-12 起唯讀,不會再有新版)與 Bazel(查不到普及資料,指令沒驗證)。
- 不支援 iOS 實機上的端到端驗收(Maestro 不支援 iOS 實機);只做模擬器。
- 上線後的裝置回傳資料(MetricKit)不當推送前的閘。
- 這篇不寫任何一層的條款;條款寫在各層自己的計劃。
- Tuist、XcodeGen 的設定檔不另外解析;它們產出的 Xcode 專案檔與本地套件由第 7 層的兩種認法涵蓋。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 分層順序 | 本篇〈實測盤點〉在兩個開源 App 複本實跑的結果 | 實測 2026-12-18:isowords、IceCubesApp 淺層複本,結果記在本篇〈實測盤點〉 |
| 選擇點借 ast-grep 的 Swift 文法 | Swift 是 ast-grep 內建支援語言;底層解析器仍有未修的解析錯誤,所以解析出錯的節點要跳過 | https://ast-grep.github.io/reference/cli/scan.html ; https://github.com/alex-pinkus/tree-sitter-swift/issues |
| 不採 Muter 做差異式變異 | 只能用檔案清單限定範圍,沒有只變異改到那幾行的模式 | https://github.com/muter-mutation-testing/muter |
| 新增告警借 SwiftLint | 有 SARIF 與 JSON 輸出(它另有基準檔可濾掉既有告警,實作時沒採用,理由見第 1 層第一塊的計劃) | https://github.com/realm/SwiftLint |
| 就地關告警要提醒 | Swift 6.4 可在原始碼裡把某類告警標成忽略 | https://github.com/swiftlang/swift-evolution/blob/main/proposals/0522-source-warning-control.md |
| 兩種測試框架並存 | 同一個測試模組可同時有 XCTest 與 Swift Testing;已知問題標記在預期的失敗沒發生時可設成不提醒 | https://developer.apple.com/videos/play/wwdc2026/267 ; https://github.com/swiftlang/swift-testing/blob/main/Sources/Testing/Testing.docc/known-issues.md |
| 多模組先做 Swift 套件 | Apple 官方文件主推用本地套件整理程式碼;套件管理工具有 JSON 輸出可列模組 | https://developer.apple.com/documentation/xcode/organizing-your-code-with-local-packages |
| 同步資料夾的歸屬判法 | Xcode 16 起資料夾不再逐檔列在專案檔裡;例外檔的語意來自社群文章,Apple 沒有正式文件 | https://developer.apple.com/documentation/xcode/managing-files-and-folders-in-your-xcode-project ; https://community.tuist.dev/t/buildable-folders-support/354 |
| 不支援 CocoaPods | 官方公告套件來源已改唯讀 | https://blog.cocoapods.org/CocoaPods-Specs-Repo/ |
| 資安借 Semgrep、osv-scanner、gitleaks | Semgrep 正式支援 Swift;osv-scanner 讀得了套件鎖定檔 | https://docs.semgrep.dev/supported-languages ; https://github.com/google/osv-scalibr/blob/main/docs/supported_inventory_types.md |
| 端到端驗收只做模擬器 | Maestro 還不支援實體 iPhone;要等 Maestro 3 | https://github.com/mobile-dev-inc/Maestro/blob/main/CHANGELOG.md ; https://github.com/mobile-dev-inc/Maestro/issues/3855 |
| 效能第一層 | XCTest 內建啟動時間量測 | https://developer.apple.com/documentation/xctest/xctapplicationlaunchmetric |

## 實務隱患

- 已排除:金流:這篇只排順序,沒有任何程式或設定改動
- 已排除:對外送出:這篇只排順序,不寄送、不呼叫任何外部服務
- 已排除:不可逆:這篇只是一篇筆記,還原提交就回到沒有這篇
- 已排除:守衛面:這篇不改任何一道閘的程式;各層真的動到閘時,在各層自己的計劃過規格閘與設計審
- 兩個場地都是別人的開源 App,不是使用者新工作的專案;到職後看到真專案的組織方式,分層順序與第 7 層先做哪一種可能要改。
- 純套件不開模擬器跑測試比較快,但套件用到 iOS 專屬的介面時編譯失敗(2026-12-18 第 0 層實測);工具不自動判斷用不用得到,預設一律給開模擬器的指令。
- 結果檔讀取工具的 JSON 格式 Apple 不公布,Xcode 升版可能變;讀它的地方要對「讀不懂」明說沒檢查,不能當成零筆。
- 每一層改到工具的測試總檔時,都要當次的簽名;無人看顧時會停在那裡。

REVISIT:[when-status:Projects/Android多模組支援總路線_計劃=done|superseded][by:2027-02-28] Android 多模組收尾時開第 7 層的計劃,借它定案的設定形狀;到期還沒收尾就問使用者要不要先做 Swift 套件那一半 [closed:2026-12-23 已開第 7 層第一塊,沿用 Android 那張指令表]
REVISIT:2027-01-31 使用者到職後看到真的 iOS 專案怎麼組織,回頭校正分層表與第 7 層的先後
REVISIT:[when-status:Projects/CSharp測試比對_計劃=done|superseded][by:2027-03-31] C# 測試比對落地或撤回時,決定第 3 層照它的形狀做還是另起 [closed:2026-12-22 第一版作廢、第二版已上線;決定照第二版的形狀做,寫在〈分層順序〉第 3 層]

## 回退

這篇只是路線,沒有程式改動;要撤就把狀態改成 superseded 並寫明原因。各層的回退寫在各層自己的計劃。
