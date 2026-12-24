---
type: issue
status: done
created: 2026-12-23
updated: 2026-12-24
aliases:
  - 測試名找不到
  - 帶參數的 @Test 綁不上
tags:
  - type/issue
  - status/done
  - scope/guards-gates
related:
  - "[[Systems/test-profile-multiplatform]]"
  - "[[Projects/iOS多模組依模組選測試指令_計劃]]"
summary: |-
  PITFALL:(2026-12-24 已修)Swift Testing 的測試以前有兩成多認不出來,綁不了合約,會被說成不是真的測試 [出處:2026-12-23 設計審 r1 正確性、邊界席] [根因:測試樣式的標記括號裡不容許再有括號,標記與 func 之間不收 @MainActor 這類屬性,函式名首字只收英文與底線] [觸發:@Test(arguments: zip(…))、@Test("說明 (x)")、@Test @MainActor func、中文或反引號函式名] [不適用:XCTest 的 func test 開頭方法] [repro:拿 SWIFT_TEST_RE 比「@Test @MainActor func m() {}」回空]
---
# Swift測試有兩成多認不出來

白話:Lumos 靠一條文字樣式找 Swift 的測試。新式框架(Swift Testing)有幾種常見寫法不在樣式裡,那些測試在工具眼裡不存在。

- 2026-12-23 用 21 個開源 iOS 專案數:剝掉註解後約 27235 個 `@Test` 標記,樣式認得 21192 個,漏約 22%。標記總數是用單字比對數的,字串裡提到的也會算進去,所以是近似值。
- 逐一試過認不到的:`@Test(arguments: [(1,2)])`、`@Test(arguments: zip([1],[2]))`、`@Test("pay (x)")`、`@Test @MainActor func`、`@Test func 支付成功()`。
- 後果是擋下來而不是放過:綁這種測試會被判成不是真的測試,不會假綠。

修的方向:跟「自動填 Xcode 完整測試名稱」那一塊一起做——Xcode 自己列得出全部測試,可以拿來核對樣式漏了哪些。

2026-12-24 修好:新樣式在同一批 21 個專案上 27235 個標記全部認得,在那批語料上原本認得的一個沒少([[Projects/iOS測試照名字自動對到完整名稱_計劃]])。語料裡沒有的寫法(引數放多行或很長的原始字串、正規式字面值裡有單獨的引號或單邊的括號)一度變成認不得,代碼審抓到後補回,標記括號比不成時會退回舊寫法。仍不認的寫法列在那份計劃的〈不做〉。
