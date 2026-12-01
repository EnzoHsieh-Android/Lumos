# code-實驗回饋小修第二批 r3 收貨紀錄

## 修補配對案例(派工前列,給新席當待驗範圍;不是已修好的證明)

| 組 | 角色 | 待驗行為 | 出處 | 測試或 probe |
|---|---|---|---|---|
| G1 | repair | seat-check 的席名、lens、round、材料路徑、unreported、unreadable、resolved、出界引句、錯誤訊息,在組進文字、`--json`、`--ledger` 前先 `_kill_esc`;含孤立代理字元或控制字元時三條路都不崩、帳檔每行是合法 JSON | r2 A1、C1、C2、G1、S1、E1 | `t_seat_check_lone_surrogate`(出界引句與 resolved 兩處沒有個別改壞驗證,請特別看) |
| G1 | preserve | 挑席、讀材料、比對引句仍用原字串;含孤立代理字元的材料路徑照收 | 舊計劃異常派工單回報輸入錯誤做法 1 | `t_s1_seat_check_surrogateescape_dispatch`、`-k seat_check` |
| G2 | repair | 只有 seats 是非空陣列才優先於頂層 auditor;空陣列、null、非陣列照主線整份算一席 | r2 G2 | `t_roster_flat_without_auditor_skipped` |
| G2 | preserve | 沒有 auditor 的扁平派工單照舊跳過;seat-check 對空 seats 照舊 vacuous | 計劃 S10、S5 | `-k roster`、`-k seat_check` |
| G3 | repair | 派工單、錨點清單是超深巢狀 JSON 時當壞檔(seat-check rc2、roster 跳過、裁判檔當讀不到) | r2 E2 | `t_seat_check_deep_json`、roster 與小改動閘補的列 |
| G4 | repair | lint-new 起點認成空樹時,縮寫或完整、兩點或三點一律改寫成完整空樹..終點 | r2 E3 | `t_lint_new_diff_accepts_empty_tree` |
| G5 | repair | 裁判檔判斷看改名前的路徑,`git mv` 搬走 hook 照點名 | r2 S2 | `t_small_change_skips_vendored` |
| G5 | preserve | 只豁免這次新增的原封不動副本;換掉、刪掉 hook 照點名 | 計劃 S1、S2 | `t_small_change_skips_vendored` |
| 文件 | repair | 規格閘、design-loop 的舊 KEY 與新 WHY 一致;兩篇 Verification 與舊計劃加註不推翻 | r2 I1–I4 | `lumos lint` |
