# 第 2 輪配對案例(待驗範圍,不是已修好的證據)

## repair:第 1 輪各組原問題與守它的新測試

| 組 | 待驗行為 | 測試 |
|---|---|---|
| G1 | 畫面說乾淨卻沒交代合併提交沒掃,屬誠實回報類缺陷 | t_secret_scan_merge_commits_said |
| G2 | 含 NUL 的檔沒提醒,同 G1 的誠實回報類 | t_secret_scan_nul_file_reminder |
| G3 | boundary | t_secret_scan_multiline_body_swapped |
| G4 | boundary | t_secret_scan_pem_single_line_extended |
| G5 | name-collision | t_secret_scan_remote_name_with_slash |
| G6 | perf-memory | t_secret_scan_fingerprint_linear |
| G7 | perf-memory | t_secret_scan_state_counts_tool_refs_only |
| G8 | boundary | t_secret_scan_scope_timeout_is_timeout |
| G9 | 不是逾時的沒掃卻叫人調高時間上限,訊息指錯方向 | t_secret_scan_budget_hint_only_when_slow |
| G10 | boundary | t_secret_scan_budget_sec_upper_bound |
| G11 | perf-memory | t_secret_scan_tool_memory_cap |
| G12 | test-gap | t_prepush_secret_scan_old_lumos |
| G13 | test-gap | t_secret_scan_interrupt_kills_tool |
| G14 | test-gap | t_secret_scan_sighup_restored |
| G15 | test-gap | t_secret_scan_line_out_of_range_no_key |
| G16 | 狀態檔改用專案既有的原子寫入函式,架構重用 | t_secret_scan_push_state_shared |
| G17 | 記帳拿掉多包一層的例外吞掉,架構重用 | t_gov_split_pairs_drift |
| G18 | 擋下訊息補放行檔會進版控的提醒,文件與訊息 | t_secret_scan_pem_single_line_extended |
| G19 | 標籤指到非提交物件時訊息講清楚種類與出路 | t_secret_scan_bad_tip_is_not_scanned |

## preserve:修補處要維持的既有行為(候選)

- 一般提交帶進秘密照擋、命中清單與指紋照舊:`t_secret_scan_*` 裡第 1 輪前就有的命中、指紋、放行案例(例 t_secret_scan_key_stable_and_content_bound、t_secret_scan_never_prints_secret)。
- 新分支首推、同時推多個 ref、遠端已有部分提交時的範圍:t_secret_scan_push_excludes_remote_commits 與既有推送案例。
- 逾時、中斷、SIGTERM 收尾:t_secret_scan_sigterm_cleans_up。
- 沒開閘、工具沒裝照講沒檢查、不擋:既有 unchecked 類案例。
- 未覆蓋:遠端追蹤分支上千條時參數長度(實作者自報沒實測)。
