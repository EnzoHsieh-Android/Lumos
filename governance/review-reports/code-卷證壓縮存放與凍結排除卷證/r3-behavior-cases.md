# 第 3 輪配對案例(待驗範圍,不是已修好的證據)

## repair:第 2 輪各組原問題與守它的新測試

| 組 | 待驗行為 | 測試 |
|---|---|---|
| G1 | 查下一步在原檔不在、旁邊有 .xz 時,真的解開並跟帳上指紋比,對了才講已壓縮存放;空檔、同名資料夾、指紋不符、帳上沒指紋或有兩種指紋各講各的,--json 的欄位也要對 | t_evidence_xz_loop_next_broken_xz_not_compressed |
| G2 | 回放只讀 git 物件檔頭那一步有期限,逾時或失敗都當不是 xz,不留子程序;xz 檔頭常數改名搬位置後行為不變 | t_evidence_xz_blob_is_xz_timeout、t_evidence_xz_loop_replay_xz_blob_hint |
| G3 | 資安席一步與引句檢查的已壓縮提示:該印時有印、沒壓縮時不印,兩個方向同一支測試都守 | t_evidence_xz_disposal_hint_only_when_compressed |
| 文件 | 系統筆記與計劃的回頭條件指到現在放判法的共用解壓核心;兩篇裡的凍結指令跟常數逐字相同;壓縮中提示不承諾時間 | t_code_loop_freeze_cmd_excludes_evidence_dir、t_evidence_xz_cmd_progress_hint |

## preserve:修補處要維持的既有行為(候選)

- 查下一步對沒壓縮、真的不在的材料照舊講「不在了」;原檔在時不去碰旁邊的 .xz;這一段出任何例外不拖垮整個指令:-k loop_next、t_evidence_xz_loop_next_reviewed_spec_exists。
- 回放發現快照被動時的判紅結果不變,只有提示措辭依物件是不是 xz 而不同:-k loop_replay。
- 壓縮指令本身(收與拒、寫入順序、離開碼)這輪沒改:-k t_evidence_xz_cmd。
- 讀側解壓上限與判法這輪沒改,只有常數改名:-k t_evidence_xz_decompress、t_evidence_xz_rejects_bomb_truncated_trailing。
