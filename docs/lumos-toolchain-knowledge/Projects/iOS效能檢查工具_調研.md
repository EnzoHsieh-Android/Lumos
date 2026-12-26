---
type: project
status: doing
created: 2026-12-26
updated: 2026-12-26
aliases:
  - iOS 效能工具
  - xctrace
  - XCTest 效能量測
related:
  - "[[Projects/iOS平移總路線_計劃]]"
  - "[[Projects/Android逐層診斷_計劃]]"
  - "[[Projects/Android端到端驗收_計劃]]"
  - "[[Projects/Macrobenchmark驗收門檻_計劃]]"
  - "[[Projects/Macrobenchmark退步提醒_計劃]]"
tags:
  - type/project
  - status/doing
  - scope/stack-knowledge
summary: |-
  FLAG:TECHNICAL
  WHY:iOS 效能檢查全用 Apple 自帶工具(XCUITest 效能測試、xctrace、leaks 與 heap) [出處:2026-12-26 本篇調研與最小實驗] [因:四層都有對應的命令列工具,不用加依賴] [不選:轉給 Perfetto 看、ETTrace、Tracy、MetricKit 進閘] [代價:效能基準沒有查到命令列做法,要另外把數字轉給 lumos macrobench 比]
  FACT:模擬器不發記憶體警告、也不會因記憶體被系統砍掉,在模擬器上看起來安全不代表實機安全 [來源:外部] [confirmed:2026-12-26] [recheck:12月] [查:Apple 文件 Gathering information about memory use]
  SEE:[[Projects/iOS平移總路線_計劃]] [[Projects/iOS端到端驗收工具_調研]]
  PRIOR-ART:Apple 的 XCUITest 效能測試、xctrace、leaks、heap 全借用;前後版比對沿用 lumos macrobench 的判法,不另寫比對器
  RETIRE-IF:有了實體 iPhone 後重做實驗 2,分不出在算還是在等、或指不到埋的那一行,就重選這兩層的工具
  REVISIT:2027-02-28 看 iOS 逐層查慢在哪一行的實作計劃開了沒;開的時候先把「限定主執行緒、排除閒置等訊息」的篩法做成指令試一次
  REVISIT:2027-03-31 看有沒有實體 iPhone 可用;有就重做第 1、2 個實驗並補滑動卡頓
---

# iOS效能檢查工具_調研

## 白話

Android 查效能分四層,每層問什麼、什麼條件才往下一層,以 [[Projects/Android逐層診斷_計劃]]〈四層與往下的條件〉為準,這裡不重抄。這篇只看 iOS 每一層用什麼工具。承重的最小實驗 2026-12-26 在模擬器跑過,結果在〈定案前要做的最小實驗〉。

**定案:全部用 Apple 自帶的工具,不加新依賴。沒有實體 iPhone 就不能宣稱任何「效能通過」**,模擬器只能拿來找熱點候選。

## 需求原話

使用者 2026-12-26:「還有效能檢查那一段」(接在端到端驗收那句之後)。

## 每一層用什麼

| 層 | Android | iOS 第一選擇 | 備援 |
|---|---|---|---|
| 有沒有變慢 | Macrobenchmark | Release 組建的 XCUITest 效能測試,用 `xcresulttool get test-results metrics` 讀逐輪數字,轉成 `lumos macrobench` 讀得懂的格式,退步、門檻、輪數不足都用它既有的判法 | 自己記啟動時間 |
| 在算還是在等 | Perfetto Trace | 錄 System Trace 看主執行緒在跑還是在等,用 `xctrace show` 讀;有卡住(超過 250 毫秒)才用 `xctrace triage` 當捷徑 | Time Profiler 比前後兩版的呼叫樹;預設不記在等的執行緒,要打開 `recordWaitingThreads` 才看得到等待 |
| 哪一行 | simpleperf | 錄 Time Profiler,`xctrace show --calltree … --include-source-info` 與 `--source` | `atos` 加符號檔 |
| 記憶體快照 | heapprofd、java_hprof | `leaks --outputGraph` 兩份、`heap -diffFrom` 比 | Allocations 範本 |

`xctrace triage` 只列出卡住,預設門檻 250 毫秒,慢了幾十毫秒的退步在預設下不會列,所以不能當「沒有主嫌」的依據;錄製選項可以調低門檻,調低後列不列得出來沒試。「在算還是在等」從 System Trace 讀得出來,見實驗 2。

## 查到的(2026-12-26)

| 說法 | 出處 | 查核 |
|---|---|---|
| `xctrace show` 能印檔名與行號、能輸出 JSON | 本機 Xcode 27.3 的說明 | 檔名與行號實跑過(實驗 2);JSON 只看說明、沒實跑 |
| `xctrace triage` 只分析卡住,錄製檔要同時有 Hangs 與 Time Profiler | 本機 Xcode 27.3 的說明 | 是;啟動慢一點、滑動掉幀都看不到。錄製時卡住的門檻預設 250 毫秒 |
| `xcodebuild -enablePerformanceTestsDiagnostics` 會順帶收記憶體快照 | 本機說明;https://developer.apple.com/videos/play/wwdc2021/10180/ | 選項在;實機上收不收得到沒試 |
| 建立效能基準的官方步驟只有圖形介面 | https://developer.apple.com/documentation/xcode/writing-and-running-performance-tests.md | 是,那一頁只寫了 Xcode 畫面上的步驟;所以前後版比對走 `lumos macrobench` |
| 模擬器拒錄滑動卡頓範本 | https://github.com/auto-mobile-oss/auto-mobile/pull/19441 | 有人回報,沒重現 |
| 模擬器不發記憶體警告、也不會因記憶體被砍 | https://developer.apple.com/documentation/xcode/gathering-information-about-memory-use.md | 是;所以模擬器上記憶體顯示安全不代表實機安全 |
| 模擬器上錄製可能整批卡死 | https://github.com/auto-mobile-oss/auto-mobile/issues/14102 | 舊版 Xcode 的回報;一律加外層逾時 |

## 沒有實體 iPhone 時

- **做得到**:收據、指到哪一行的流程。
- **不做**:記憶體驗收。使用者 2026-10-31 裁過只在真機跑([[Projects/模擬器自動開關與裝置分工_計劃]] d1)。
- **不能宣稱**:啟動或滑動達標、沒有卡頓、記憶體在上限內、不會被系統砍掉、耗電與發熱正常。
- 2026-12-26 查核:這台 Mac 只列得出模擬器,沒有實體 iPhone。

## 定案前要做的最小實驗

2026-12-26 在模擬器跑(Xcode 27.3、iOS 27.3、自己寫的小 App,每 0.2 秒在主執行緒慢一次 50 毫秒):

| 實驗 | 結果 |
|---|---|
| 1. 效能測試的逐輪數字轉給 `lumos macrobench` | 沒做:要有實機,數字才有意義 |
| 2a. 多算 50 毫秒 | 過:System Trace 顯示主執行緒在跑 1.09 秒,呼叫樹九成指到埋的那支函式與那一行 |
| 2b. 等鎖 50 毫秒 | 過,但要知道去哪找:系統呼叫的呼叫樹裡有等鎖的那支函式與那一行,共等 182 毫秒,只佔整棵樹 1.4% |
| 2c. `xctrace triage` 看不看得到 | 等鎖那次一筆都沒列;調低門檻再試沒做 |
| 3. 循環引用與被抓住的畫面 | 不做:記憶體只在真機驗,見〈沒有實體 iPhone 時〉 |
| 4. 實機上重做並加滑動卡頓 | 等有實機 |

讀的時候要小心:主執行緒閒著等使用者操作,狀態也記成「在等」(Blocked)。只看在等的總時間會把閒著誤認成卡住,要看它等的是哪個系統呼叫、是誰叫的。也不能拿佔比最高的那支當主嫌:這次排前面的是背景執行緒與閒置的等待,要先限定主執行緒、排除閒置等訊息的 `mach_msg`。錄製要指定模擬器編號加程序編號,不然找不到程序。

## 毫秒類數字擋不擋推送

iOS 現在不判:沒有實機,第一版不跑這一塊、也不印提醒。有了實機才接上,那時擋不擋跟著 [[Projects/Android端到端驗收_計劃]](Android 現在只提醒)。

## 記憶體快照怎麼保存

照 [[Projects/Android記憶體與穩定性驗收_計劃]] 已經裁過的規則:專案宣告用測試資料才錄,只放本機、留 7 天,不進版控、不上傳。沒有宣告就停在前一層。

## 不值得做

- 把錄製檔轉給 Perfetto 看:Apple 自己的指令已經印得出來。
- ETTrace、Tracy:要改 App 或靠外部介面。
- MetricKit 進閘:總路線已排除。Xcode Organizer 同理,它看的也是上線後的回傳資料。

## 使用者的決定

- 2026-12-26 有沒有實體 iPhone:「沒有」。

編排者由此推的:「有沒有變慢」這一層先不判,只用下面兩層找慢在哪一行。Android 規定第一層報了退步才往下查;iOS 少了第一層,改成有人指得出哪個操作慢才錄,不是每次都錄。這個入口條件開計劃時要再定案。
