# 第 6 輪配對案例(待驗範圍,不是已修好的證據)

## repair:第 5 輪各組原問題與守它的新測試

| 組 | 待驗行為 | 測試 |
|---|---|---|
| G1 | 收貨紀錄甲組(補掃窗口太小);q2 是同組的文件條(b1、s1) | t_secret_scan_multiline_long_block_real、t_secret_scan_multiline_pem_edges_real |
| G2 | 收貨紀錄乙組(另一套開程序與重寫的既有邏輯)(a1、a2) | t_lint_new_worktree_sigterm、t_secret_scan_scope_full_sha_timeout、t_secret_scan_touched_spawn_and_kill |
| G3 | 收貨紀錄乙組(碰到的位置的記憶體與分段測試)(r1、b2) | t_secret_scan_touched_chunk_seams、t_secret_scan_touched_only_wanted_pairs、t_secret_scan_touched_window_edges |
| G4 | 收貨紀錄丙組(追蹤分支過期;原有漏查)(q1) | t_secret_scan_stale_tracking_ref_real |
| G5 | 收貨紀錄丁組(訊息與近名提醒)(g1、g2、b3) | t_secret_scan_config_key_hint、t_secret_scan_git_gone_outlet |

## preserve:修補處要維持的既有行為(候選)

- 一般提交帶進秘密照擋、命中清單與指紋照舊:t_secret_scan_key_stable_and_content_bound、t_secret_scan_never_prints_secret。
- 新分支首推(遠端舊值全零、本機沒有同名追蹤分支)照舊信其他追蹤分支、只掃遠端沒有的提交、不多印提醒:t_secret_scan_push_excludes_remote_commits、t_secret_scan_stale_tracking_ref_real 裡標那一列。
- 跨行秘密只換一行仍被補掃抓到(鍵名換行接值、k8s Secret、私鑰只換中間、只刪不增):t_secret_scan_multiline_real_generic_key、t_secret_scan_multiline_real_k8s_secret、t_secret_scan_multiline_real_pem_body、t_secret_scan_multiline_delete_only_real。
- 補掃只交改動附近、帶大量既有命中的大檔不會被擋成沒掃:t_secret_scan_multiline_window_real。
- 新增告警閘開子程序、收到中止訊號的收尾照舊(共用的開程序函式被抽出兩支小函式):t_lint_new_worktree_sigterm。
- 遠端名含萬用字元時不信追蹤分支:t_secret_scan_remote_name_glob。
- 不相關的設定鍵不出聲、頂層常見的 secret/secrets 不被當成打錯:t_secret_scan_config_key_hint。
