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
  WHY:iOS 端到端驗收用 Maestro、只在模擬器跑操作流程與截圖,備援是 XCUITest [出處:2026-12-26 本篇調研與最小實驗] [因:Android 已經用 Maestro,flow、不穩帳與推送前那一道都能沿用] [不選:XCUITest 當第一選擇(流程要用 Swift 另寫一份)、Appium、Detox] [代價:實體 iPhone 驗不了;在模擬器跑是跟 Android 裁定不同的例外,使用者 2026-12-26 同意]
  FACT:Maestro 到 2.14.0 還不支援實體 iPhone,2.12.0 起才能在 Xcode 27 啟動模擬器 [來源:外部] [confirmed:2026-12-26] [recheck:3月] [查:Maestro 的 CHANGELOG 與第 3855 號問題單]
  SEE:[[Projects/iOS平移總路線_計劃]] [[Projects/iOS效能檢查工具_調研]]
  PRIOR-ART:Maestro、XCUITest、Appium、idb、AXe、Detox、EarlGrey 逐一比過;借用 Maestro 與 Android 既有的驗收流程,不自建操作工具
  RETIRE-IF:Maestro 停止維護 iOS,或新的 Xcode 正式版出來三個月後它仍啟動不了模擬器,就改走 XCUITest
  REVISIT:2027-02-28 看 iOS 端到端驗收的實作計劃開了沒
  REVISIT:2027-03-31 查 Maestro 3 出了沒、支不支援實體 iPhone;支援就重看「只做模擬器」
---

# iOS端到端驗收工具_調研

## 白話

Android 推送前的端到端驗收(UI 流程、截圖比對、記憶體與穩定性、毫秒類效能四塊)要平移到 iOS。承重的最小實驗 2026-12-26 跑過,結果在〈定案前要做的最小實驗〉。

**定案:用 Maestro、只在模擬器跑操作流程與截圖兩塊;備援是 Apple 自家的 XCUITest。**

## 需求原話

使用者 2026-12-26:「比照Android的E2E流程，排在後面做，調研適合的工具」。

## 查到的(2026-12-26;「查核」= 編排者自己再開來源看過)

| 說法 | 出處 | 查核 |
|---|---|---|
| Maestro 還不支援實體 iPhone;2.11.0 起會直接說不支援 | https://github.com/mobile-dev-inc/Maestro/blob/main/CHANGELOG.md | 是,README 也這樣寫 |
| 有人已做出實機支援的分支,貢獻者回覆要等 Maestro 3、現在不收 | https://github.com/mobile-dev-inc/Maestro/issues/3855 | 是(2026-12-24 的留言) |
| 2.12.0 起才能在 Xcode 27 上啟動模擬器;最新 2.14.0(2026-12-14) | 同上 CHANGELOG | 是;本機 2026-12-26 升到 2.14.0 |
| 2.12.0 起截圖差異圖寫進該次產物目錄,不再放基準圖旁 | 同上 CHANGELOG | 是;自家截圖工具包 2026-12-26 已跟著修好並驗過(maestro-visual-toolkit 提交 5782228,同日推上 GitHub) |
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
| UI 流程 | Maestro 跑 flow;重跑一次與不穩帳沿用 | 實驗 1 到 4 過 |
| 截圖比對 | Maestro 的截圖比對,接法照現有的截圖工具包 | 擋得住版面大改,預設門檻看不到改一個字,見下 |
| 記憶體與穩定性 | 不驗 | 要有實體 iPhone,見下 |
| 毫秒類效能 | [[Projects/iOS效能檢查工具_調研]] 的第一層 | 不判:沒有實體 iPhone,數字不能信 |

**截圖比對不能當成「字有沒有錯」的檢查。** 工具包預設門檻 99.5%,一個標題字換掉仍算相符。要守的文字在流程裡用 Maestro 的文字斷言寫明;不要靠調高門檻解決:工具包量過 iPad 上同一個畫面重拍只有 99.913% 相符,門檻設 99.99% 會誤擋;而且門檻是整個專案一個值,會套到每個畫面。這次 99.99% 沒誤報,只是因為畫面是一個靜態小畫面。門檻怎麼定照 [[Projects/Maestro截圖基準比對_調研]]。

**記憶體與穩定性:沒有實體 iPhone 就不驗。** 使用者 2026-10-31 裁過這一塊只在真機跑、不另設模擬器替代([[Projects/模擬器自動開關與裝置分工_計劃]] d1),iOS 照辦;2026-12-26 使用者說沒有實體 iPhone,所以第一版不收這一塊的設定,寫了就擋下並說原因,不能默默略過。

**操作流程與截圖在模擬器跑,是跟 Android 不同的地方。** Android 這兩塊使用者裁過要在實機跑(同一篇 d2);iOS 沒有實機,只剩模擬器。這個例外使用者 2026-12-26 同意(見〈使用者的決定〉),只適用 iOS,Android 照舊一律實機。查證紀錄要標明是模擬器,有了實機就回頭照 d2。

## 其他要換的零件

設定段、按功能挑著跑、查證紀錄、放行、推送前擋的規則都沿用同一套,查證紀錄的指紋也照同一種算法。已知要換或要改的(開計劃時還要再盤點一次):

| 零件 | iOS 用什麼 |
|---|---|
| 執行腳本 | 要另寫一支:Android 那支從安裝到讀雜湊都靠 adb |
| 指紋預設不算哪些檔 | 現在只認 Android 的測試資料夾名;iOS 的測試資料夾要另外認,不然只改測試也要重跑驗收 |
| 驗的是不是這一版 | 建出的、裝上的、跑完後再讀的三份雜湊要一樣,不一樣就算沒跑成;`.app` 是目錄,要把裡面所有檔排序後一起算 |
| 失敗現場 | 截圖、逐步記錄、畫面結構,加上那段時間的閃退紀錄;不錄影([[Projects/E2E紅燈現場與不穩帳_計劃]]) |
| 清資料、權限 | `simctl uninstall`、`erase`、`privacy` |
| 固定狀態列 | `simctl status_bar override`(只改狀態列,App 內的時間要 App 自己配合) |
| 紀錄裡的裝置欄 | 機型、系統組建號、Xcode 版本 |

## 定案前要做的最小實驗

2026-12-26 在這台 Mac 跑:Maestro 2.14.0、Xcode 27.3、iOS 27.3 的 iPhone 17 模擬器;實驗 1、2 對系統的「設定」跑,3 到 5 對自己寫的小 App 跑。

| 實驗 | 結果 |
|---|---|
| 1. 讀得到 App 畫面 | 過 |
| 2. 過、錯、沒跑到分得出來 | 過;工具鏈現有的逐步紀錄讀法不用改就讀得懂,只數到跑過的那一句 |
| 3. 中英文輸入連跑 20 次 | 20 次全過,每次 19 到 45 秒;跑的時候帶了不重裝驅動的選項,預設每次重裝的情況沒連跑過 |
| 4. 閃退收得到堆疊 | 過;DiagnosticReports 有一份,Maestro 也自己在產物裡附 `crash-report.txt` |
| 5. 同一畫面比對 10 次都過、改一個字必須紅 | 一半過:沒改的畫面在門檻 99.5% 連過 10 次;**改一個字沒有紅**(相符率 99.97%)。門檻提到 99.99% 就會紅,沒改的畫面在這個門檻也連過 11 次 |
| 6. 現有 Android 流程原樣在 iOS 跑,列出要改的行 | 沒做:要有同一個 App 的兩個平台版本 |
| 7. 前兩項不過才啟用 XCUITest | 不用啟用 |

同一天 Android 那邊用 Android 14 模擬器對照 2.10.0 與 2.14.0:流程過與不過、逐步紀錄、測試報告、截圖比對的判定都一樣;沒有在實體 Android 機上跑。差別只有截圖沒過時的差異圖位置,見 [[Systems/android-e2e-acceptance]]。

## 使用者的決定

- 2026-12-26 升級 Maestro:「可以升」。已從 2.10.0 換成 2.14.0,舊版備份在 `~/.maestro-2.10.0-backup`。
- 2026-12-26 有沒有實體 iPhone:「沒有」。
- 2026-12-26 問 iOS 的操作流程與截圖能不能在模擬器上驗:「IOS ok」。
