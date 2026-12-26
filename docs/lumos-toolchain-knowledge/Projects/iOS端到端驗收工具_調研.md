---
type: project
status: doing
created: 2026-12-26
updated: 2026-12-26
aliases:
  - iOS E2E 工具
  - Maestro iOS
  - XCUITest 備援
related:
  - "[[Projects/iOS平移總路線_計劃]]"
  - "[[Projects/Android端到端驗收_計劃]]"
  - "[[Projects/E2E紅燈現場與不穩帳_計劃]]"
  - "[[Projects/Maestro截圖基準比對_調研]]"
tags:
  - type/project
  - status/doing
  - scope/stack-knowledge
summary: |-
  FLAG:TECHNICAL
  WHY:建議 iOS 端到端驗收用 Maestro、只在模擬器跑,備援是 XCUITest [出處:2026-12-26 本篇調研] [因:Android 已經用 Maestro,flow、不穩帳與推送前那一道都能沿用] [不選:XCUITest 當第一選擇(流程要用 Swift 另寫一份)、Appium、Detox] [代價:實體 iPhone 驗不了]
  FACT:Maestro 到 2.14.0 還不支援實體 iPhone,2.12.0 起才能在 Xcode 27 啟動模擬器 [來源:外部] [confirmed:2026-12-26] [recheck:3月] [查:Maestro 的 CHANGELOG 與第 3855 號問題單]
  SEE:[[Projects/iOS平移總路線_計劃]] [[Projects/iOS效能檢查工具_調研]]
  PRIOR-ART:Maestro、XCUITest、Appium、idb、AXe、Detox、EarlGrey 逐一比過;借用 Maestro 與 Android 既有的驗收流程,不自建操作工具
  RETIRE-IF:〈定案前要做的最小實驗〉前兩項不過就改走 XCUITest;Maestro 停止維護 iOS 也一樣
  REVISIT:2027-02-28 看〈定案前要做的最小實驗〉跑了沒,跑了就把建議改成定案並開計劃
  REVISIT:2027-03-31 查 Maestro 3 出了沒、支不支援實體 iPhone;支援就重看「只做模擬器」
---

# iOS端到端驗收工具_調研

## 白話

Android 推送前的端到端驗收(UI 流程、截圖比對、記憶體與穩定性、毫秒類效能四塊)要平移到 iOS。這篇只選工具;定案要等〈定案前要做的最小實驗〉跑完。

**建議:第一選擇 Maestro、只在模擬器跑;備援是 Apple 自家的 XCUITest。**

## 需求原話

使用者 2026-12-26:「比照Android的E2E流程，排在後面做，調研適合的工具」。

## 查到的(2026-12-26;「查核」= 編排者自己再開來源看過)

| 說法 | 出處 | 查核 |
|---|---|---|
| Maestro 還不支援實體 iPhone;2.11.0 起會直接說不支援 | https://github.com/mobile-dev-inc/Maestro/blob/main/CHANGELOG.md | 是,README 也這樣寫 |
| 有人已做出實機支援的分支,貢獻者回覆要等 Maestro 3、現在不收 | https://github.com/mobile-dev-inc/Maestro/issues/3855 | 是(2026-12-24 的留言) |
| 2.12.0 起才能在 Xcode 27 上啟動模擬器;最新 2.14.0(2026-12-14) | 同上 CHANGELOG | 是;本機是 2.10.0,要升級 |
| 2.12.0 起截圖差異圖寫進該次產物目錄,不再放基準圖旁 | 同上 CHANGELOG | 是;自家截圖工具包要跟著驗 |
| iOS 27.2 模擬器上輸入文字偶爾弄死驅動 | https://github.com/mobile-dev-inc/Maestro/issues/3757 | 仍開著,沒重現 |
| 讀狀態列失敗會讓後面的流程全紅 | https://github.com/mobile-dev-inc/Maestro/issues/3538 | 仍開著,沒重現 |
| 驅動失敗後收診斷可能卡 10 分鐘 | https://github.com/mobile-dev-inc/Maestro/issues/3633 | 仍開著,沒重現 |
| 彈出面板還在動時點擊會落空 | https://github.com/mobile-dev-inc/Maestro/issues/3475 | 仍開著,沒重現 |
| 開關飛航模式的指令在 iOS 直接通過、沒有效果(假綠燈) | https://docs.maestro.dev/reference/commands-available/setairplanemode | 是,官方文件寫明「will pass but has no effect」 |

## 為什麼不是別的

- **XCUITest 當備援,不當第一選擇**:它能跑實機、跟 Xcode 同步更新;但流程要用 Swift 重寫,Android 與 iOS 變兩份各自漂移,而且通過的斷言不會留下逐項紀錄,要自己包。
- **Appium**:能跑實機,但要多跑一台伺服器、多一層驅動。
- **idb、AXe**:只是操作工具,斷言與逐項紀錄要自己寫。
- **Detox**:主要給 React Native,不支援實機。
- **EarlGrey**:正式版停在 2022 年,還要嵌進 App 的測試。
- 沒找到可信的跨工具速度與不穩程度量測,這裡不排名。

## Android 四塊各用什麼

Android 一次驗收跑四塊,每塊怎麼跑、怎麼判、沒過時擋不擋,以 [[Projects/Android端到端驗收_計劃]]〈一次驗收跑什麼〉為準,這裡不重抄;擋不擋也照那張表。下面只列 iOS 要換掉的工具。

| 塊 | iOS 用什麼 | 狀態 |
|---|---|---|
| UI 流程 | Maestro 跑 flow;重跑一次與不穩帳沿用 | 要做實驗 1 到 3、6 |
| 截圖比對 | Maestro 的截圖比對,接法照現有的截圖工具包 | 工具包在 iOS 要跟著驗(實驗 5) |
| 記憶體與穩定性 | 見下一張表 | 候選,一項都沒試 |
| 毫秒類效能 | [[Projects/iOS效能檢查工具_調研]] 的第一層 | 沒有實體 iPhone 時數字不能信 |

記憶體與穩定性的檢查項以 [[Projects/Android記憶體與穩定性驗收_計劃]] 為準。在模擬器上,App 是這台 Mac 的一般程序,候選工具都是 macOS 自帶的:

| Android 的檢查項 | iOS 候選 |
|---|---|
| 沒人指著的記憶體變多(native_unreachable) | `leaks` 前後各一次,比總量 |
| 物件越開越多(java_growth) | 前後兩份記憶體快照,`heap -diffFrom` 比增加量 |
| 宣告類別的實例上限(instances) | 只看後面那份快照,用 `heap` 數那個類別總共幾個;不能用差集,會漏掉一開始就在的;兩份快照都沒有這個類別時算沒判到(可能是名字拼錯),不能當成 0 個通過 |
| 記憶體尖峰(peak_vitals) | `footprint` 只能記數字;模擬器沒有裝置的上限可比,判不了 |
| 異常退出(exits) | 這台 Mac 的 DiagnosticReports,只收這次之後、那個 App 的;加上前後比程序編號有沒有變。只看得到崩潰類:因記憶體被砍在模擬器上不會發生,卡死但沒退出也看不到 |
| 畫面凍結(frozen;Android 只提醒) | `xctrace` 的 Hangs;在模擬器上量到的不代表實機 |
| 違規寫法(strictmode) | 沒找到直接對應;Xcode 的主執行緒檢查器只蓋到一部分 |

Android 對要求了卻沒判到的檢查項一律擋。所以記憶體尖峰與違規寫法這兩項,在模擬器上不能列進要求的清單,不然每次推送都會被擋;第一版不要求,但每次都要印「沒檢查」,不能當成通過。

記憶體快照的保存照 Android 已經裁過的規則:專案宣告用測試資料才錄,只放本機、留 7 天,不進版控、不上傳。

## 其他要換的零件

設定段、按功能挑著跑、查證紀錄、放行、推送前擋的規則都沿用同一套,查證紀錄的指紋也照同一種算法。已知要換或要改的(開計劃時還要再盤點一次):

| 零件 | iOS 用什麼 |
|---|---|
| 執行腳本 | 要另寫一支:Android 那支從安裝到讀雜湊都靠 adb |
| 指紋預設不算哪些檔 | 現在只認 Android 的測試資料夾名;iOS 的測試資料夾要另外認,不然只改測試也要重跑驗收 |
| 驗的是不是這一版 | 建出的、裝上的、記憶體那塊後再讀的三份雜湊要一樣,不一樣就算沒跑成;`.app` 是目錄,要把裡面所有檔排序後一起算 |
| 失敗現場 | 截圖、逐步記錄、畫面結構,加上那段時間的閃退紀錄;不錄影([[Projects/E2E紅燈現場與不穩帳_計劃]]) |
| 清資料、權限 | `simctl uninstall`、`erase`、`privacy` |
| 固定狀態列 | `simctl status_bar override`(只改狀態列,App 內的時間要 App 自己配合) |
| 紀錄裡的裝置欄 | 機型、系統組建號、Xcode 版本 |

## 定案前要做的最小實驗

1. 升級 Maestro 後,在 Xcode 27.3 的模擬器讀得到 App 畫面。
2. 一支全過、一支中間故意錯:過、錯、沒跑到三種分得出來。
3. 含中英文輸入的流程連跑 20 次,驅動不斷線。
4. 讓 App 閃退一次,收得到這一次的堆疊。
5. 同一畫面比對 10 次都過,改一個字必須紅。
6. 現有 Android 流程原樣在 iOS 跑,列出要改的行,含被靜默略過的指令。
7. 埋一個循環引用、一個開關一次就多留一份的畫面:沒人指著的記憶體與實例成長兩項各自抓得到。
8. 前兩項不過才啟用 XCUITest 那條。

## 要人決定

- 升級本機的 Maestro(2.10.0 → 2.14.0)會影響 Android 那邊正在用的流程,動手前要先說一聲。
