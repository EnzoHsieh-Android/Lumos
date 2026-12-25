# r3 收貨紀錄

preflight-4: ran

這一輪沒有另派前掃:材料是第二輪折入後的版本,由四席直接複看,席位可以跑照計劃寫好的草稿。

## 收貨與重現

四席到齊後才存檔;引句全部對得回凍結材料。席位共報 14 條(blocking 6),「條件寫在大括號裡」兩席都報,合併後 13 條(blocking 5)。重現方法:把折入後的測試檔拿去跑席位當時用的那份草稿,再跑折入後的草稿;下面寫的是那支測試在折入前紅、折入後綠。

| id | 來源 | 重現 | 處置 |
|---|---|---|---|
| a1 沿用本來就有的 `#if` 多包幾句 | 正確性 F1 | HIT:三種改法折入前都 0 筆,折入後各 1 筆;順帶「只在裡面多加一句」折入前誤列 1 筆、折入後 0 筆 | 折 |
| a2 只有 `@Suite` 宣告的檔 | 正確性 F2 | HIT:折入前 0 筆,折入後 1 筆 | 折 |
| a3 條件寫在說明後的大括號 | 正確性 F3、邊界 F1 | HIT:兩種改法折入前都 0 筆,折入後各 1 筆 | 折 |
| a4 `return` 接一句斷言 | 正確性 F4 | HIT:兩種改法折入前都 0 筆,折入後各 1 筆;`return XCTFail()` 仍 0 筆 | 折 |
| a5 `fatalError` 被當成檢查 | 正確性 F5 | HIT:折入前 0 筆,折入後 1 筆 | 折 |
| a6 斷言寫在前面的回呼裡 | 正確性 F6 | HIT(讀碼):最後一個檢查照文字位置算 | 折(寫進天花板清單) |
| a7 另一組參數的 `allCases` 抵掉 | 正確性 F7 | HIT:折入前 0 筆,折入後 1 筆 | 折 |
| b1 `#elseif` 串翻倍 | 邊界 F2 | HIT:20 個分支最長條件字串折入前 4456953 字,折入後 182 字 | 折(改 C# 也在用的共用函式,C# 測試全過) |
| b2 省略型別名、帶底線的範圍 | 邊界 F3 | HIT:折入前各 1 筆,折入後 0 筆 | 折 |
| c1 「C# 的訊息不變」不準、既有斷言少列一句 | 整合 F1 | HIT:跑既有測試,那一句確實紅 | 折 |
| c2 筆記少點名幾條 | 整合 F2 | HIT(讀筆記) | 折 |
| d1 語言顯示名另寫一份 | 架構對齊 F1 | HIT(讀碼) | 折(改讀既有語言表) |
| d2 兩版判斷放進鍵對齊 | 架構對齊 F2 | HIT(讀碼) | 折(搬到判斷不會執行的地方) |

折完重量(1400 個真實提交,正式程式草稿):有候選的仍是 156 個,跳過、斷言變弱、預期值、測試不見、資料列、逾時、條件、例外被接住各規則筆數跟第一輪折入後一樣;快照門檻 6 → 0,逐筆看過全是新寫的測試或不是快照的 `precision:`。重量時另抓到自己修補造成的 30 筆誤報(搬到 Swift Testing 時被說成不會執行),已修並補測試。21 個專案單版:自己比自己 87 → 70、不會執行 219 → 203,少掉的逐條列出看過,是「走錯分支直接判失敗」與 `#if`、`#else` 兩邊都有檢查的正常寫法。

## 先查世界

- PRIOR-ART: 條件特徵(a2、a3)。官方索引列了五個寫法,其中 `disabled(_:sourceLocation:_:)` 的條件就是最後的閉包;論壇寫明這個特徵會傳給底下的測試。採用:三種寫法的條件都帶進身分,`@Suite` 宣告也比。https://developer.apple.com/documentation/testing/traits.md
  方向:對 — 官方的跳過寫法是固定幾種,照官方列表補齊就到頂;執行期有沒有真的略過由第二塊看結果。https://developer.apple.com/documentation/testing/traits.md 、https://forums.swift.org/t/how-do-you-mark-a-test-as-pending/79829
- PRIOR-ART: 提早離開(a4、a6)。Swift 把 `return` 下一行的運算式當成回傳值,編譯器只警告。採用:接斷言的照列,接直接判失敗的不列。https://forums.swift.org/t/ambiguous-parsing-of-return/2893
  方向:對 — 仍是看語法列候選;規則改成「return 之後還有沒有檢查沒跑到」,不再看 return 前後的字樣,比較不會被換寫法躲過。https://forums.swift.org/t/ambiguous-parsing-of-return/2893 、https://raw.githubusercontent.com/jest-community/eslint-plugin-jest/HEAD/docs/rules/no-conditional-expect.md
- PRIOR-ART: `#if`(a1、b1)。分析條件編譯的研究(TypeChef、SuperC)是替每段程式記「在什麼條件下存在」,再比存在條件,不比條件的字串;也點名組合條件會指數爆開。採用同一個想法的簡化版:比「檢查有沒有從一定存在變成有條件存在」;條件字串改成線性組。完整的條件求解排除(要解算器)。https://www.pl.informatik.uni-mainz.de/files/2019/04/oopsla11_typechef.pdf
  方向:要換 — 已在這一輪換:從比條件字串改成比檢查落在哪裡。改動只在這條規則裡面,使用者看到的結果與放行方式不變,所以沒有停下來問人。https://www.pl.informatik.uni-mainz.de/files/2019/04/oopsla11_typechef.pdf 、https://cs.nyu.edu/media/publications/TR2011-939.pdf
- 其餘(資料列、`fatalError`、字樣、筆記、落點)是自己的寫法問題,沒有上網查。
