# 第五輪(複看第四輪修補)的配對案例(待驗範圍,不是已修好的證據)

| 組 | 角色 | 輸入(測試檔的改動) | 要看的行為 | 出處 |
|---|---|---|---|---|
| G1 等待的種類 | repair | 接續(`withCheckedContinuation` 等四個)、號誌與群組的 `.wait()`、`await …{` 裡有回呼斷言,拿掉等待 | 列 `tq/assert-weakened` | 計劃〈做法〉等待整個拿掉 |
| G1 | preserve | XCTest 的 `wait(for:)`、`fulfillment(of:)`、`confirmation` 拿掉 | 照舊列 | 同上 |
| G1 | preserve | 等待換成另一種等待、整段改寫成 `await`;只靠 `sleep`、`RunLoop` 等 | 不列 | 同上 |
| G2 停用條件 | repair | 特徵定義裡 `if !enabled {`、`&&`、`\|\|`、`switch`、`guard` 後面的布林值 | 不當成停用條件 | 計劃條款 S5 |
| G2 | repair | 條件閉包寫在括號裡 `.enabled("說明", { 條件 })`,換條件 | 列 `tq/skip-added` | 同上 |
| G2 | preserve | 省略點的 `disabled()`、尾隨閉包的條件 | 照舊認得 | 同上 |
| G3 跳過的條件 | repair | `if 條件 { throw XCTSkip() }` 改成一律跳過、`guard` 條件換掉、`switch` 的 `case` 換掉 | 列 `tq/skip-added` 或提早離開 | 計劃條款 S5 |
| G3 | preserve | 條件只換行或改空白、外面多包一層不是條件的呼叫 | 不列 | 同上 |
