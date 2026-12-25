---
type: issue
status: open
created: 2026-12-26
updated: 2026-12-26
aliases:
  - Swift 測試比對漏看的六種改法
tags:
  - type/issue
  - status/open
  - scope/guards-gates
related:
  - "[[Systems/test-guard]]"
  - "[[Projects/iOS測試防竄改_計劃]]"
summary: |-
  PITFALL:Swift 測試原本直接寫 try await,這次把整段連同斷言包進 Task,測試不等它就結束,推送前的測試比對卻一條都不列 [出處:2026-12-26 代碼審第五輪資安席,改動前後兩版實跑比對工具] [根因:「等待被拿掉」只在舊版有 XCTest 等待、confirmation、接續、號誌這類回呼式等待時才判,直接 await 不算在內] [觸發:為了消掉「同步函式裡不能 await」的編譯錯誤,順手加 Task 並拿掉 async] [不適用:測試最後還有等那個 Task 的 value 或 result;真的把等待拿掉就是測試失效,該改測試、不是放行] [repro:改動前 func testA() async throws { let v = try await sut.load(); XCTAssertEqual(v, 1) },改動後把本體包進 Task { … },跑 lumos test-guard]
---
# Swift測試包進Task後斷言沒人等看不到

白話:測試裡把「等結果再檢查」整段丟到背景去跑,測試本身馬上就結束,檢查對不對都不會讓它變紅。推送前的測試比對看不出這種改法。

這是代碼審最後一輪找到的,一開始就有,不是修補弄壞的。使用者先前的裁定是最後一輪找到這類的記成問題單、不再加輪,所以先寫進工具印的「抓不到的」。沒有實際跑 XCTest 證明它會綠,只確認了工具不列。

## 可能的修法(沒審過)

- 原本不在非同步閉包裡的斷言,這次落進 `Task`、`Task.detached`、`asyncAfter` 這類閉包,而新版沒有任何等待,就列 `tq/assert-weakened`;不要求舊版有回呼式等待。動手前要先拿開源專案的提交量誤報。

## 同一輪找到、一樣先記著的漏看(都少見)

- `switch` 的 `case` 只取到第一個冒號:`.run(mode: .ci)` 換成 `.run(mode: _)`,跳過變多也不列。找冒號時跳過括號裡面的就能修。
- `switch` 的 `default` 裡的跳過:前面的 `case` 換掉、落到 `default` 的情況變多,不列。`else` 有連同前面幾段,`default` 沒有。
- 等待是自訂包裝(`await waitUntil { done in … }`)的,整個拿掉不列。
- `withKnownIssue` 的 `when:`、`matching:` 條件改成一律成立,不列。
- 參數化測試的參數表抽成常數後,在常數裡刪一列不列。

REVISIT:2027-01-31 開第 3 層第二塊計劃時,一起決定 Task 那一種要不要修、量過誤報再動手
