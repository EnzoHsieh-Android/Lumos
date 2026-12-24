---
type: issue
status: open
created: 2026-12-24
updated: 2026-12-24
aliases:
  - 停用的測試判綠
  - XCTSkip 判綠
tags:
  - type/issue
  - status/open
  - scope/guards-gates
related:
  - "[[Systems/bound-tests-gate]]"
  - "[[Projects/iOS測試照名字自動對到完整名稱_計劃]]"
summary: |-
  PITFALL:Swift 合約綁到停用或中途跳過的測試時,合約測試閘照樣判綠 [出處:2026-12-24 實測 Xcode 27.3] [根因:停用的測試也印「Test run with 1 test」或「Executed 1 test」、結束碼 0,閘只看有沒有印出支數] [觸發:測試指令直接寫 xcodebuild 或 swift test,綁的測試標了 .disabled 或丟 XCTSkip] [不適用:測試指令用 lumos xcodebuild-test,它讀結果檔、同名的每一支都通過才回成功;例外是帶參數的測試只有部分輸入跳過,結果檔看不出來,照樣判綠] [repro:綁一支 @Test(.disabled("x")) 的測試跑 lumos bound-tests]
---
# 停用的Swift測試會被當成跑過

白話:測試被關掉了,Xcode 照樣說「跑了 1 支」。Lumos 只看這句話,就以為合約有人守著。

- 實測:`@Test(.disabled("…"))` 與丟 `XCTSkip` 的測試,結束碼都是 0,印出的支數都是 1;結果檔裡才寫著通過 0、跳過 1。
- 修的方向:跟總路線第 3 層「測試防竄改」一起做——停用標記屬於那一層要認的寫法。

REVISIT:2027-03-31 第 3 層測試防竄改的計劃動工時一起處理;還沒動工就單獨修
