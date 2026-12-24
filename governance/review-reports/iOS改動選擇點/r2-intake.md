# r2 收貨紀錄

preflight-4: ran(r1 前掃;這輪只驗 r1 的修補)

四席到齊後才存檔;引句全數對得回凍結材料。重複的合併成 8 條(blocking 2)。

| id | 來源 | 重現 | 處置 |
|---|---|---|---|
| b1 共用判法先跑,額外判法收不回 | 正確性 F1、邊界 F1、架構對齊 F1 | HIT:載入現行程式對 21 個專案跑 `_choice_is_test`,`RunTests.swift` 判成測試 | 折:改成只照路徑判,預期改掉 |
| b2 看內容的判法沒有落點 | 架構對齊 F2、邊界 F2 | HIT(讀碼):`test_extra` 只收路徑,找守的測試那側只有檔名 | 折:拿掉看內容 |
| b3 匯入怎麼認沒指定 | 邊界 F3 | HIT(讀碼):同上 | 折:拿掉看內容後不存在 |
| b4 基準不受總時限管 | 正確性 F2 | HIT(讀碼):基準時限寫死 600 秒起跳 | 折:改說明 |
| b5 模擬器裡掛住的 App 收不到 | 資源 F1 | 採信(沒開模擬器,實跑時看) | 折:寫進隱患與說明 |
| b6 修正關卡逾時不連子孫收 | 資源 F2 | HIT(讀碼):`_run_bound_tests` 沒帶 `tree` | 折:一起帶 |
| b7 共用整條樣式會改轉接指令離開碼 | 架構對齊 F3 | HIT(讀碼):`_XCT_COMPILE_RE` 不限副檔名 | 折:只共用後半段 |
| b8 修正關卡沒有傳環境變數的入口 | 架構對齊 F4 | HIT(讀碼):`_run_bound_tests` 沒有 `extra_env` | 折:加選填參數 |

## 先查世界

- PRIOR-ART: 測試檔怎麼認。Muter 比對路徑裡的 Test 字樣,Sonar 的 Swift 設定用 `*Tests/` 路徑樣式,都不看內容;採用只看路徑,字尾照自己的量測訂。
  方向:對 — 照路徑判是業界做法,r1 加的看內容是走偏,退掉 https://github.com/muter-mutation-testing/muter https://community.sonarsource.com/t/swift-code-coverage-with-sonarcloud/23330
- 其餘各條是把既有機制接對,沒有上網查。
