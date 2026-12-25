# 第三輪(複看第二輪修補)的配對案例(待驗範圍,不是已修好的證據)

| 組 | 角色 | 輸入(測試檔的改動) | 要看的行為 | 出處 |
|---|---|---|---|---|
| G1 等待被拿掉 | repair | 等待改寫成 `await load()`,旁邊還有 `XCTAssertThrowsError(…) { … }`、`map`、`autoreleasepool` 這類閉包 | 不列 | 計劃〈做法〉等待整個拿掉 |
| G1 | repair | 回呼裡再包 `forEach`、`runActivity`,拿掉等待 | 列 `tq/assert-weakened` | 同上 |
| G1 | preserve | 斷言直接寫在回呼裡,拿掉等待;`confirmation` 拿掉 | 照舊列 | 同上 |
| G1 | preserve | 等待換成 `await …{ }`、`.value`、`sleep`、另一個 `wait` | 照舊不列 | 同上 |
| G2 自訂特徵 | repair | `extension Trait` 或型別寫 `ConditionTrait` 的定義,條件換掉或改成一律停用 | 列 `tq/skip-added`,寫在別支共用檔也列 | 計劃條款 S5 |
| G2 | preserve | `@Test(.disabled(…))`、`@Suite(.enabled(if:))` 直接寫的 | 跟修補前一樣,不重複算 | 計劃條款 S5 |
| G2 | preserve | 畫面程式的 `.disabled(true)`、跟特徵無關的擴充 | 不列 | 正常程式 |
| G3 文字進出 | repair | 帶位元組順序記號的 UTF-16 測試檔拿掉斷言;測試計劃檔名稱帶隱形控制字元跑 `--json` | 前者列;後者輸出沒有原樣控制字元、讀回來值不變 | 工具輸出要能讀 |
| G3 | preserve | UTF-8(含帶 BOM)的 Swift、Kotlin、C# 檔;`--json` 的欄位 | 跟修補前一樣 | 既有行為 |
