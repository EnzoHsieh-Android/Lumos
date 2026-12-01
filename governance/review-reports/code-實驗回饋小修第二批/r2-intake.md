# code-實驗回饋小修第二批 r2 收貨紀錄

## 修補配對案例(派工前列,給新席當待驗範圍;不是已修好的證明)

| 組 | 角色 | 待驗行為 | 出處 | 測試或 probe |
|---|---|---|---|---|
| G1 | repair | roster 遇到沒有 auditor 的扁平派工單照舊跳過、印提醒並累計 skipped;卷證 code-seat-input-validation 第一輪內容的輸出與主線一字不差 | r1 C1、E1、G1 | `t_roster_flat_without_auditor_skipped` |
| G1 | preserve | 頂層同時有 auditor 與非空 seats 時數 seats 裡的席;auditor 是數字或物件的扁平派工單照舊算一席歸 unknown;seat-check 對扁平派工單照舊算一席 | 計劃範圍 2、S4 | `-k roster`、`t_seat_check_reads_seats_array` |
| G2 | repair | 同一段範圍的工具副本起點、終點狀態只算一次;改動裡沒有工具副本檔名時不算清單(收進 `_vendored_skip`) | r1 R1、G3、A2、R2 | `t_small_change_vendored_state_once` |
| G2 | preserve | 只豁免這次新增的原封不動副本、換掉或刪掉 hook 照點名、改名只看新路徑 | 計劃範圍 1、S1、S2 | `t_small_change_skips_vendored`、`t_lint_new_skips_vendored` |
| G3 | repair | 挑不到席只接專屬例外,其他程式錯誤不被印成挑不到席 | r1 G4、A1 | `t_seat_check_pick_error_only` |
| G4 | repair | 含孤立代理字元的材料、席名印出時不崩潰(JSON 用 ensure_ascii、文字改跳脫) | r1 E2 | `t_seat_check_lone_surrogate` |
| G4 | preserve | 能由 surrogateescape 編回位元組的材料路徑照收(異常派工單回報輸入錯誤_計劃的原決定) | 舊計劃做法 1 | `t_s1_seat_check_surrogateescape_dispatch` |
| G5 | repair | `minSdk` 寫在 `@Config(` 前面的行不列 | r1 C2 | `t_tq_config_sdk_not_skip` |
| G6 | repair | lint-waive 在主線與算不出起點兩條路的重跑提示通順;choice-points 的提示一字不改 | r1 C3 | `t_lint_waive_choice_with_diff_on_main` |
| G7 | repair | `lint-new --diff 4b825dc..HEAD` 起點收成完整空樹 | r1 A3 | `t_lint_new_diff_accepts_empty_tree` |
| 文件 | repair | 舊計劃與手冊跟上挑不到席 rc2、頂層陣列合法、`@Config` 兩個已知邊界例子 | r1 I1、I2、I3、E3、G2 | `lumos lint` 改到的節點 |

實作過程中編排者另裁一件(記在計劃審計修正紀錄):第 4 組原派工要求材料路徑改 UTF-8 嚴格驗證,會推翻 [[Projects/異常派工單回報輸入錯誤_計劃]] 依 Python 官方文件保留非 UTF-8 檔名的決定;改成只修印出,路徑照收。
