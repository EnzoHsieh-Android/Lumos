# code-實驗回饋小修第二批 r4 收貨紀錄

第三輪到上限仍有 major,編排者依使用者 2026-12-01 無人值守授權裁定加開一輪(cap-decision extra-round),跑滿回顧已記(cap-retro.json,查方向結論 change-direction;換方向由編排者依同一授權確認,改的是在哪一層編碼,不改功能範圍)。第四輪起照慣例多派一席世界鏡頭。

## 修補配對案例(派工前列,給新席當待驗範圍;不是已修好的證明)

| 組 | 角色 | 待驗行為 | 出處 | 測試或 probe |
|---|---|---|---|---|
| G1 | repair | seat-check 的值原樣放進輸出物件,只在寫出點統一編碼:`--json` 與 `--ledger` 用 `json.dumps` 預設 ensure_ascii、文字輸出經 `_seat_check_line` 整行 `_kill_esc`;陣列或物件裡的孤立代理字元、U+2028、控制字元在三條路都不崩、帳檔一行一筆 | r3 I1、G1、E1、S1、G2、C2、C3 | `t_seat_check_lone_surrogate`(編排者交代每一處寫出點都個別改壞驗證,實作回報 11 處全紅) |
| G1 | preserve | JSON 與帳讀回來的值與原值相等;含孤立代理字元的材料路徑照收 | 舊計劃異常派工單回報輸入錯誤做法 1 | `t_s1_seat_check_surrogateescape_dispatch` |
| G2 | repair | 共用形狀函式只依形狀切;seats 不是陣列時 seat-check 回 rc2(不論頂層有沒有 auditor) | r3 C1、A1 | `t_seat_check_seats_unmatched_rc2` |
| G2 | preserve | roster 對頂層 auditor 加空或非陣列 seats 整份算一席;沒有 auditor 的扁平派工單照舊跳過 | 計劃 S10 | `t_roster_flat_without_auditor_skipped` |
| G3 | repair | 錨點清單的 anchors 是數字或布林時當讀不到 | r3 E2 | `t_small_change_skips_vendored` |
| G4 | repair | 改動清單收得下檔名含 TAB 的檔,新增 `scripts/hooks/a<TAB>b.py` 照點名裁判檔 | r3 E3 | `t_small_change_skips_vendored` |
| G4 | preserve | 選擇點(`_sc_changed_files` 的另一個呼叫端)行為不變 | 原有 | `-k choice_points` |
| G5 | repair | roster 印席名的四行先 `_kill_esc` | r3 E4 | `t_roster_flat_without_auditor_skipped` |
