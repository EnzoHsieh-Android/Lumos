# 第 3 輪配對案例(待驗範圍,不是已修好的證據)

## repair:第 2 輪各組原問題與守它的新測試

| 組 | 待驗行為 | 測試 |
|---|---|---|
| G1 | 收貨紀錄甲組(範圍參數長度)(r1、c1、b1、q3、g3、k3) | t_secret_scan_extra_exclusions_capped、t_secret_scan_too_long_not_timeout、t_secret_scan_tracking_refs_constant_args |
| G2 | 收貨紀錄甲組(遠端名互為前綴)(s1、q2) | t_secret_scan_remote_name_with_slash |
| G3 | 收貨紀錄丙組:讀不到內容的檔照實講,屬誠實回報類(同第 1 輪 G1、G2)(q1、g1、b3) | t_secret_scan_unread_files_said |
| G4 | 收貨紀錄丁組(補掃效能與總時間)(r2、b2、r3、r5、r4) | t_secret_scan_multiline_index_linear、t_secret_scan_multiline_prefilter_dedupe、t_secret_scan_multiline_write_deadline、t_secret_scan_split_released、t_secret_scan_state_counts_every_ref |
| G5 | 收貨紀錄戊組(守衛拿掉測試照綠)(g2、k1、k2) | t_secret_scan_multiline_report_paths、t_secret_scan_tool_memory_cap |
| G6 | 收貨紀錄己組 a1:改用專案共用的差異釘法常數、重用既有的區塊解析(a1) | t_secret_scan_multiline_hunk_pins |
| G7 | 收貨紀錄己組 c2:補掃在暫存根目錄用相對路徑叫工具(c2) | t_secret_scan_multiline_report_paths |
| G8 | 收貨紀錄己組 c3(c3) | t_secret_scan_fingerprint_batch_read |
| G9 | 收貨紀錄己組 s2:設定鍵寫錯時印一行提醒、不擋(s2) | t_secret_scan_config_key_hint |

## preserve:修補處要維持的既有行為(候選)

- 一般提交帶進秘密照擋、命中清單與指紋照舊:t_secret_scan_key_stable_and_content_bound、t_secret_scan_never_prints_secret。
- 新分支首推、同時推多個 ref、遠端已有部分提交時的範圍:t_secret_scan_push_excludes_remote_commits 與既有推送案例。
- 多行私鑰補掃照舊抓得到單行與多行 PEM:t_secret_scan_pem_single_line_extended、t_secret_scan_multiline_body_swapped。
