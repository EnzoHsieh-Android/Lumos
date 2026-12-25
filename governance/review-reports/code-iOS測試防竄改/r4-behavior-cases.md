# 第四輪(複看第三輪修補)的配對案例(待驗範圍,不是已修好的證據)

| 組 | 角色 | 輸入(測試檔的改動) | 要看的行為 | 出處 |
|---|---|---|---|---|
| G1 等待被拿掉 | repair | 通知寫在 `syncService.sync { … }`、`sut.map { … }` 這類同名方法的回呼裡,拿掉等待 | 列 `tq/assert-weakened` | 計劃〈做法〉等待整個拿掉 |
| G1 | repair | 通知寫在別處:`let done = { e.fulfill() }`、`onDone: e.fulfill`、`.done { 斷言 }.ensure { 通知 }`、`sut.onFinish = { 通知 }` | 列 | 同上 |
| G1 | preserve | 等待改寫成 `await load()`,旁邊還有 `XCTAssertThrowsError(…) { … }`、`map`、`autoreleasepool`、`withDependencies` 這類閉包 | 不列 | 同上 |
| G1 | preserve | 斷言直接寫在回呼裡、回呼裡再包 `forEach`;`confirmation` 拿掉 | 照舊列 | 同上 |
| G2 自訂特徵 | repair | 定義裡省略開頭的點、大括號放下一行、三元分行 | 條件換掉要列 `tq/skip-added` | 計劃條款 S5 |
| G2 | repair | `@Test(ConditionTrait.disabled())` 直接寫的 | 只列一次 | 計劃條款 S5 |
| G2 | preserve | 一行寫完的定義、`extension Trait { … }`、別的型別的 `.disabled(true)` | 跟修補前一樣 | 計劃條款 S5 |
