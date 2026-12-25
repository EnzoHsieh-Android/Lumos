# r2 收貨紀錄

preflight-4: ran

這一輪沒有另派前掃:材料是第一輪折入後的版本,改動只有折入的那些,由四席直接複看。

## 收貨與重現

四席到齊後才存檔;引句全部對得回凍結材料。席位共報 22 條(blocking 9),兩組是不同席報同一件事,合併後 20 條(blocking 7)。「修前、修後」是同一段輸入分別用審查當下的原型與折入後的正式程式草稿各跑一次。

| id | 來源 | 重現 | 處置 |
|---|---|---|---|
| a1 只靠輔助函式、等待、`.verify()` 的測試提早離開 | 正確性 F1、邊界 F2 | HIT:三種修前都 0 筆,修後各 1 筆 | 折 |
| a2 共用基底類別檔裡的跳過 | 正確性 F2、整合 F1 | HIT:修前那支檔不算測試檔、根本沒比,修後 1 筆 | 折 |
| a3 本體裡的 `#if` | 正確性 F3 | HIT:只換平台寫法修前 2 筆,修後 0 筆 | 折 |
| a4 不是快照的 `precision:` | 正確性 F4 | HIT:修前 1 筆,修後 0 筆 | 折 |
| a5 只記警告就離開 | 正確性 F5 | HIT:修前 0 筆,修後 1 筆 | 折 |
| a6 參數值叫 `.disabled` | 正確性 F6、邊界 F8 後段 | HIT:修前 1 筆,修後 0 筆 | 折 |
| a7 左邊的期望值帶 `!` | 正確性 F7 | HIT:修前 0 筆,修後 1 筆 | 折 |
| a8 「本體沒動只看外層」寫得太窄 | 正確性 F8 | HIT(讀計劃):跟預期值表矛盾 | 折 |
| a9 `@available` 換框架與調低 | 正確性 F9 | HIT:換框架時加上,修前 0 筆、修後 1 筆;調低,修前 1 筆、修後 0 筆 | 折 |
| b1 測試計劃檔用標籤略過 | 邊界 F1 | HIT(讀碼):目標層只讀四個鍵;官方說明寫明可以用標籤挑,欄位名照席位給的第三方回報 | 折 |
| b2 啟用條件改成恆假 | 邊界 F3 | HIT:兩種改法修前都 0 筆,修後各 1 筆 | 折 |
| b3 拿掉 `XCTestCase` 還掛協定 | 邊界 F4 | HIT:修前 0 筆,修後 1 筆 | 折 |
| b4 欄位型別不對、括號尾巴 | 邊界 F5 | HIT(讀碼):目標不是物件時會被默默跳過 | 折 |
| b5 排序後的項目是哪一批 | 邊界 F6 | HIT(讀計劃) | 折 |
| b6 同名函式平方級 | 邊界 F7 | HIT:8000 支修前 8.33 秒,修後 0.02 秒 | 折 |
| b7 範圍放大、換成整個列舉 | 邊界 F8 前兩段 | HIT:修前各 1 筆,修後 0 筆 | 折 |
| c1 `ReferenceImages` 吃到別種專案 | 整合 F2 | HIT(讀計劃):辨識圖資料夾也叫這個名字 | 折 |
| c2 幾個改動沒有測試守 | 整合 F3 | HIT(讀測試檔) | 折 |
| c3 四處筆記會過期 | 整合 F4 | HIT(讀筆記) | 折 |
| d1 小表的副檔名欄沒指名來源 | 架構對齊 F1 | HIT(讀計劃) | 折 |

## 先查世界

- PRIOR-ART: 跳過寫在別的地方、換掉啟用條件(a2、b2)。ESLint 的 `jest/no-disabled-tests` 只看字面,文件寫明先存成別名就抓不到;官方寫明 `XCTSkip` 讓當下那支停下並標成略過,`setUp` 每支測試前都跑。採用:有跳過呼叫的測試支援檔也納入比對。別名與跨檔呼叫排除,寫進天花板。https://raw.githubusercontent.com/jest-community/eslint-plugin-jest/HEAD/docs/rules/no-disabled-tests.md
  方向:對 — 兩版比字樣放在推送前,抓得到「這次新加的」;真的有沒有跑要看執行結果,那是第二塊的事(結果檔有獨立的「略過」狀態)。https://developer.apple.com/documentation/xctest/methods-for-skipping-tests.md 、https://developer.apple.com/videos/play/wwdc2020/10164
- PRIOR-ART: 提早離開(a1、a5)。`jest/no-conditional-expect` 的理由一樣:只有丟錯才算失敗,條件裡的斷言可能沒跑到。沒有找到專門抓提早 `return` 的規則。採用:檢查的定義跟「沒有斷言」共用一份。https://raw.githubusercontent.com/jest-community/eslint-plugin-jest/HEAD/docs/rules/no-conditional-expect.md
  方向:對 — 維持只看語法、列出來給人裁,不改成執行期量覆蓋;EvilGenie 也是「測試檔被動過」加人工複看。https://arxiv.org/abs/2511.21654 、https://raw.githubusercontent.com/jest-community/eslint-plugin-jest/HEAD/docs/rules/no-conditional-expect.md
- PRIOR-ART: 本體裡的 `#if`(a3)。沒有查到現成規則(查過 SwiftLint 規則表)。https://realm.github.io/SwiftLint/rule-directory.html
  方向:對 — 判的是「檢查還在不在編譯範圍」,只看有沒有包住檢查,比看條件名字穩;條件恆假有沒有真的不跑,同樣留給第二塊看結果。https://realm.github.io/SwiftLint/rule-directory.html 、https://developer.apple.com/documentation/xctest/methods-for-skipping-tests.md
- PRIOR-ART: 快照(a4、c1)。兩個門檻參數的預設都是 1,社群文章說調低會讓差異藏進雜訊。採用:只看快照呼叫、只列放寬。https://paramount.tech/blog/2025/01/24/snapshot-tests-precision.html
  方向:對 — 快照的防線就是基準檔與門檻兩個面,不必真的比圖。https://github.com/pointfreeco/swift-snapshot-testing/pull/571 、https://paramount.tech/blog/2025/01/24/snapshot-tests-precision.html
- PRIOR-ART: 測試計劃檔(b1、b4、b5)。官方說明寫 Xcode 16 起可以填要包含與排除的標籤;沒有公開檔案裡的欄位名。採用:目標底下名字以 skip、select 開頭的欄位有變就列。https://developer.apple.com/documentation/xcode/organizing-tests-to-improve-feedback.md
  方向:對 — 直接讀設定檔兩版,是推送前唯一不用跑 Xcode 就看得到的地方;認不得的欄位寧可多列。https://developer.apple.com/documentation/xcode/organizing-tests-to-improve-feedback.md 、https://github.com/tuist/tuist/issues/14315
- 其餘(資料列、期望值、同名函式、字面、筆記同步)是自己的寫法問題,沒有上網查;判準用上表的前後對照與語料重量。
