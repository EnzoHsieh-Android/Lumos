# 第 7 輪配對案例(待驗範圍,不是已修好的證據)

## repair:第 6 輪各組原問題與守它的新測試

| 組 | 待驗行為 | 測試 |
|---|---|---|
| G1 | 靠本機記的其他遠端追蹤分支排除提交時(從過期分支切新分支、推標籤、既有分支合進過期提交),掃完乾淨的那一行要接上「先抓取」的提醒(q1、s1) | t_secret_scan_stale_other_tracking_clean_note |
| G2 | 設定鍵相鄰兩個字打反(例 secert_scan)要提醒並指向正確的鍵(w1) | t_secret_scan_adjacent_swap_key_hint |
| G3 | 補掃窗口的區間在交給窗口函式前先去重,同一份內容被很多筆提交共用時不重複複製(r1) | t_secret_scan_ml_window_ranges_dedup |

## preserve:修補處要維持的既有行為(候選)

- 一般增量推送(只靠遠端舊值就排除得掉)、手動掃描、不信追蹤分支的那幾種情形,乾淨那一行不多印提醒:t_secret_scan_stale_other_tracking_clean_note 裡的對照組、t_secret_scan_stale_tracking_ref_real。
- 推送範圍的算法不變、只掃遠端沒有的提交:t_secret_scan_push_excludes_remote_commits。
- 「沒有要掃的」「只有合併提交」兩行與擋下訊息照舊帶過期提醒:t_secret_scan_untooled_refs_free 等既有案例。
- 不相關的設定鍵不出聲、頂層常見的 secret/secrets 不被當成打錯、只差一個字的照舊提醒:t_secret_scan_config_key_hint。
- 共用的「差一個字」判斷與它另一個呼叫端(筆記開頭欄位鍵的近名)行為不變。
- 跨行秘密只換一行仍被補掃抓到、補掃只交改動附近:t_secret_scan_multiline_real_generic_key、t_secret_scan_multiline_real_pem_body、t_secret_scan_multiline_long_block_real、t_secret_scan_multiline_window_real。
