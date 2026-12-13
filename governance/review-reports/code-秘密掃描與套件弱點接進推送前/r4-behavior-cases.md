# 第 4 輪配對案例(待驗範圍,不是已修好的證據)

## repair:第 3 輪各組原問題與守它的新測試

| 組 | 待驗行為 | 測試 |
|---|---|---|
| G1 | 收貨紀錄甲組(補掃預篩漏掉非私鑰的跨行命中)(g1、q1、r1) | t_secret_scan_multiline_body_swapped、t_secret_scan_multiline_dedupe、t_secret_scan_multiline_real_generic_key、t_secret_scan_multiline_real_k8s_secret、t_secret_scan_multiline_real_pem_body、t_secret_scan_multiline_unit_edges |
| G2 | 收貨紀錄乙組(共用預算誤擋沒東西要掃的 ref)(b1、c2、r5、g2) | t_secret_scan_count_git_fail、t_secret_scan_push_state_shared、t_secret_scan_remote_git_fail、t_secret_scan_scope_timeout_is_timeout、t_secret_scan_too_long_not_timeout、t_secret_scan_tool_refs_share_budget、t_secret_scan_tool_state_edges、t_secret_scan_untooled_refs_free |
| G3 | 收貨紀錄乙組的文件兩條:計劃實測段與 _ss_state_save 說明改成跟兩種上限分開的新行為一致(c3) | t_secret_scan_tool_state_edges |
| G4 | 收貨紀錄丙組(區間索引的測試量不到索引層);_ss_overlaps 另刪掉碰不到的空索引判斷(k1、c1) | t_secret_scan_multiline_index_linear、t_secret_scan_spans_index_edges |
| G5 | 收貨紀錄丁組:拿掉自建的第三套近名判準 _ss_cfg_near,改用 lint 的 _levenshtein_le1(先轉小寫),不相關的鍵不再出聲(a1、g3) | t_secret_scan_config_key_hint |
| G6 | 收貨紀錄戊組:遠端名含 * ? [ \ 時 --remotes 會當樣式吃到別的遠端,改成不信追蹤分支(q2) | t_secret_scan_remote_name_glob |
| G7 | 收貨紀錄己組:合併命中的提交判重改用集合(r2) | t_secret_scan_group_many_commits |

## preserve:修補處要維持的既有行為(候選)

- 一般提交帶進秘密照擋、命中清單與指紋照舊:t_secret_scan_key_stable_and_content_bound、t_secret_scan_never_prints_secret。
- 新分支首推、同時推多個 ref、遠端已有部分提交時的範圍:t_secret_scan_push_excludes_remote_commits 與既有推送案例。
- 私鑰只換中間幾行仍被補掃抓到:t_secret_scan_multiline_body_swapped。
- 真的要叫工具的 ref 累計超過預算時,後面的照判沒掃:t_secret_scan_tool_refs_share_budget。
