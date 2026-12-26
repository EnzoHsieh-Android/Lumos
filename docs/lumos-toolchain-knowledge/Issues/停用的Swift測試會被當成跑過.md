---
type: issue
status: resolved
created: 2026-12-24
updated: 2026-12-26
aliases:
  - 停用的測試判綠
  - XCTSkip 判綠
tags:
  - type/issue
  - status/resolved
  - scope/guards-gates
related:
  - "[[Systems/bound-tests-gate]]"
  - "[[Projects/iOS測試照名字自動對到完整名稱_計劃]]"
summary: |-
  PITFALL:Swift 合約綁到停用或中途跳過的測試時,合約測試閘照樣判綠 [出處:2026-12-24 實測 Xcode 27.3] [根因:停用的測試也印「Test run with 1 test」或「Executed 1 test」、結束碼 0,閘只看有沒有印出支數] [修法:2026-12-26 起另看綁的那支自己的逐支結果行] [觸發:測試指令直接寫 xcodebuild 或 swift test,綁的測試標了 .disabled 或丟 XCTSkip] [不適用:測試指令用 lumos xcodebuild-test,它讀結果檔、同名的每一支都通過才回成功] [test:t_swift_bound_skipped_unproven]
---
# 停用的Swift測試會被當成跑過

白話:測試被關掉了,Xcode 照樣說「跑了 1 支」。Lumos 只看這句話,就以為合約有人守著。

- 實測:`@Test(.disabled("…"))` 與丟 `XCTSkip` 的測試,結束碼都是 0,印出的支數都是 1;結果檔裡才寫著通過 0、跳過 1。
- 第 3 層第一塊([[Projects/iOS測試防竄改_計劃]])只抓「這次改動新加的停用或跳過」。合約綁到早就停用的測試,閘照樣判綠,由第二塊修([[Projects/iOS綁到停用測試要擋_計劃]])。
- 修法不是讀結果檔:`swift test` 的結果檔不寫哪支 XCTest 被跳過。改看輸出裡每支測試自己那一行。還看不到的幾種在 [[Systems/bound-tests-gate]] 有回頭條件。

REVISIT:2027-03-31 第 3 層第二塊(合約綁到停用測試)有沒有開計劃;沒開就單獨修 [closed:2026-12-26 開成 iOS綁到停用測試要擋_計劃 並修好]
