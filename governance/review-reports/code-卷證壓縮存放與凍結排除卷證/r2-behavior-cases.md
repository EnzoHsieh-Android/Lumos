# 第 2 輪配對案例(待驗範圍,不是已修好的證據)

## repair:第 1 輪各組原問題與守它的新測試

| 組 | 待驗行為 | 測試 |
|---|---|---|
| G1 | 壓縮成功記的事件種類要在「算不算關門」兩張歸類表之一;程式原文裡每個記審查迴圈事件的種類字串都要被歸類;治理統計的結案方式不把只有壓縮事件的編號算進分母 | t_loop_close_kinds_source_literals、t_gov_stats_loop_close_skips_evidence_xz |
| G2 | 查下一步時,上次審的材料原檔不在而旁邊有 .xz,不講成「不在了」 | t_evidence_xz_loop_next_reviewed_spec_exists |
| G3 | 資安席一步與引句檢查讀不到快照而旁邊有 .xz 時多講一句已壓縮;回放發現被動而記的是壓縮檔時講清楚要解壓;已動手但失敗的訊息開頭跟拒絕分得開 | t_evidence_xz_disposal_hint_only_when_compressed、t_evidence_xz_loop_replay_archived_verdict_hint、t_evidence_xz_loop_replay_xz_blob_hint、t_evidence_xz_cmd_rc1_message_prefix |
| G4 | 「原檔不在、旁邊 .xz 在」的判法、判定檔帳列解析、排除卷證的凍結指令各只有一個來源 | t_evidence_xz_replay_freeze_report_no_xz_fallback、t_evidence_xz_golden_rows_parse_shared、t_code_loop_freeze_cmd_excludes_evidence_dir |
| G5 | 壓縮時記憶體裡不同時留原檔、壓縮結果、解回的三份;逐塊壓縮片段要放掉;大檔先印壓縮中 | t_evidence_xz_cmd_memory_not_three_copies、t_evidence_xz_cmd_compressed_pieces_released、t_evidence_xz_cmd_progress_hint、t_evidence_xz_sha256_same_rules_as_reader |
| G6 | 旁邊本來就有 .xz 時,落盤或讀回失敗不刪它 | t_evidence_xz_cmd_existing_xz_kept_on_failure |

## preserve:修補處要維持的既有行為(候選)

- 壓縮指令的收與拒(最新一輪、判定輪、報告、收貨紀錄、只被材料欄引用的檔一律拒)、離開碼 0/1/2、多檔混合時的總離開碼:-k t_evidence_xz_cmd 一族。
- 寫入順序不變:記憶體驗(現在是邊解邊算指紋)→ 原子寫入 → 落盤 → 磁碟讀回驗 → 刪原檔 → 記事件;任何一步失敗原檔都在:t_evidence_xz_cmd_keeps_raw_on_failure。
- 解壓的輸出上限、解碼器記憶體上限、截斷、檔尾多餘資料、多串流一律當讀不到:-k t_evidence_xz_decompress 一族。
- 讀側:原檔在就只信原檔;原檔不在才讀 .xz 並照帳上指紋驗;報告與收貨紀錄不後援:-k t_evidence_xz_prov、t_evidence_xz_disposal_same_verdict_as_raw。
- 回放凍結與比對對壓縮前後判定相同:-k loop_replay。
- 既有的不算關門事件(例如重凍)在治理統計裡的算法不變:-k gov_stats。
- 查下一步對沒壓縮、真的不在的材料照舊講「不在了」:-k loop_next。
