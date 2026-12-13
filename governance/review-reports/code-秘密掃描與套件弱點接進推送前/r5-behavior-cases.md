# 第 5 輪配對案例(待驗範圍,不是已修好的證據)

## repair:第 4 輪各組原問題與守它的新測試

| 組 | 待驗行為 | 測試 |
|---|---|---|
| G1 | 收貨紀錄甲組(補掃整檔交給工具)(r1、g2、s1) | t_secret_scan_multiline_pem_edges_real、t_secret_scan_multiline_unit_edges、t_secret_scan_multiline_window_real、t_secret_scan_touched_window_edges |
| G2 | 收貨紀錄甲組(只刪不增沒算碰到)(q1) | t_secret_scan_multiline_delete_only_real、t_secret_scan_touched_window_edges |
| G3 | 收貨紀錄乙組(新測試太慢)(b1、k1、g1) | t_secret_scan_untooled_refs_free |
| G4 | 收貨紀錄丙組(git 查詢上限不能調)(c1) | t_secret_scan_count_git_fail、t_secret_scan_git_each_follows_budget、t_secret_scan_remote_git_fail、t_secret_scan_scope_timeout_is_timeout、t_secret_scan_too_long_not_timeout |
| G5 | 收貨紀錄丁組(近名提醒漏掉常見寫法)(b2、q2) | t_secret_scan_config_key_hint |
| G6 | 收貨紀錄戊組(NUL 提醒與命中矛盾)(q4) | t_secret_scan_nul_file_reminder |

## preserve:修補處要維持的既有行為(候選)

- 一般提交帶進秘密照擋、命中清單與指紋照舊:t_secret_scan_key_stable_and_content_bound、t_secret_scan_never_prints_secret。
- 新分支首推、同時推多個 ref、遠端已有部分提交時的範圍:t_secret_scan_push_excludes_remote_commits 與既有推送案例。
- 跨行秘密只換一行仍被補掃抓到(鍵名換行接值、k8s Secret、私鑰只換中間):t_secret_scan_multiline_real_generic_key、t_secret_scan_multiline_real_k8s_secret、t_secret_scan_multiline_real_pem_body、t_secret_scan_multiline_body_swapped。
- 沒東西要掃的 ref 不吃共用預算、真的要叫工具的 ref 累計超過預算時後面的照判沒掃:t_secret_scan_untooled_refs_free、t_secret_scan_tool_refs_share_budget。
- 遠端名含萬用字元時不信追蹤分支:t_secret_scan_remote_name_glob。
- 不相關的設定鍵不出聲:t_secret_scan_config_key_hint。
