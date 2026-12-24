---
type: issue
status: open
created: 2026-12-23
updated: 2026-12-23
aliases:
  - 測試名找不到
  - 帶參數的 @Test 綁不上
tags:
  - type/issue
  - status/open
  - scope/guards-gates
related:
  - "[[Systems/test-profile-multiplatform]]"
  - "[[Projects/iOS多模組依模組選測試指令_計劃]]"
summary: |-
  PITFALL:Swift Testing 的測試有兩成多認不出來,綁不了合約,會被說成不是真的測試 [出處:2026-12-23 設計審 r1 正確性、邊界席] [根因:測試樣式的標記括號裡不容許再有括號,標記與 func 之間不收 @MainActor 這類屬性,函式名首字只收英文與底線] [觸發:@Test(arguments: zip(…))、@Test("說明 (x)")、@Test @MainActor func、中文或反引號函式名] [不適用:XCTest 的 func test 開頭方法] [repro:拿 SWIFT_TEST_RE 比「@Test @MainActor func m() {}」回空]
---
# Swift測試有兩成多認不出來

白話:Lumos 靠一條文字樣式找 Swift 的測試。新式框架(Swift Testing)有幾種常見寫法不在樣式裡,那些測試在工具眼裡不存在。

- 2026-12-23 用 21 個開源 iOS 專案數:剝掉註解後約 27235 個 `@Test` 標記,樣式認得 21192 個,漏約 22%。標記總數是用單字比對數的,字串裡提到的也會算進去,所以是近似值。
- 逐一試過認不到的:`@Test(arguments: [(1,2)])`、`@Test(arguments: zip([1],[2]))`、`@Test("pay (x)")`、`@Test @MainActor func`、`@Test func 支付成功()`。
- 後果是擋下來而不是放過:綁這種測試會被判成不是真的測試,不會假綠。

修的方向:跟「自動填 Xcode 完整測試名稱」那一塊一起做——Xcode 自己列得出全部測試,可以拿來核對樣式漏了哪些。

REVISIT:2027-01-31 自動填完整測試名稱的計劃動工時一起修樣式
