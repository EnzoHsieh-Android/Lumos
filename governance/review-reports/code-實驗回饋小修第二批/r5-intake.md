# code-實驗回饋小修第二批 r5 收貨紀錄

第四輪(上限後加開)仍有 1 條 major,使用者 2026-12-01 裁定「加開一輪」(cap-decision extra-round),回顧已更新到 r4。這是第五輪,照第四輪起的慣例含世界鏡頭。

## 修補配對案例(派工前列,給新席當待驗範圍;不是已修好的證明)

| 組 | 角色 | 待驗行為 | 出處 | 測試或 probe |
|---|---|---|---|---|
| G1 | repair | seat-check 的 `--json`(含 vacuous 那一處)與越界帳每一行都走 `_json_text_escaped(..., indent=None)`:中文照原樣、單行、控制字元與零寬與 U+2028/U+0085 與孤立代理字元換成 `\uXXXX`、讀回值相等、帳檔 splitlines 一行一筆 | r4 A1、G1、R1 | `t_seat_check_lone_surrogate`(三個寫出點各以 ensure_ascii、不跳脫、多行三種改壞,8 處全紅) |
| G2 | repair | 文字出口 `_seat_check_line` 用 `_kill_esc(line, hidden=True, wide=True)`,韓文填充字與標籤字元席名看得到 | r4 A2 | `t_seat_check_lone_surrogate` |
| G3 | repair | 材料是 FIFO、裝置檔、目錄時當讀不到,不卡住 | r4 E1 | `t_seat_check_lone_surrogate` 的 mkfifo 列 |
| G4 | repair | 改動清單讀位元組再解碼、路徑不 strip,檔名前後空白與 `\r` 保留 | r4 E2 | `t_small_change_skips_vendored` |
| G4 | preserve | 選擇點(`_sc_changed_files` 另一個呼叫端)不受影響 | 原有 | `-k choice_points` |
| G5 | repair | roster 印派工快照檔名的兩條提醒先 `_kill_esc`;編排者欄位只收白名單值,以測試釘住帶控制字元的編排者不被認 | r4 S1 | `t_roster_flat_without_auditor_skipped` |
| 文件 | repair | `_seat_check_materials` 註解、計劃〈範圍〉1 與 2、Systems/design-loop WHY 改成新說法 | r4 G2、I1、I2 | `lumos lint` |

實作者自承一處未以改壞驗證:roster 編排者那一行不加跳脫(白名單限制使跳脫無從觀察),改以前提測試守。
