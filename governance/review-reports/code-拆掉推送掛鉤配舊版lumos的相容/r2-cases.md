# 代碼審第二輪配對案例(待驗範圍,不是作者判定已修好的證據)

修前 97bdf6598c5567f4a85cdbb14e989ad9194da0ee → 修後 47285af5f595524604c8ff5963bdc480e526af0e;歸因界線見 r2-repair-binding.json。
修前結果:新測試在修前版本跑紅是實作代理回報的,原始輸出沒有另存,這部分算未判定;審查席可自己在臨時目錄 clone 後 `git -C <目錄> checkout <修前>` 重跑。

| 組 | 原問題(repair) | 保留候選(preserve) |
|---|---|---|
| 掛鉤判知識庫 | 根目錄就是知識庫(有 MOC/ 加 Systems/ 或 Verification/)的專案推分支,圖譜健檢與規格閘都要被叫:t_prepush_standalone_vault_runs_gates | docs/*-knowledge 型照舊被叫;完全沒有知識庫時跳過圖譜健檢、測試閘照跑;只有 MOC/ 沒有 Systems/ 與 Verification/ 時不算知識庫 |
| 九道閘各自跳過 | 每道逐 ref 閘回 2 時,彙總裡那一道印「這次沒檢查」、其他閘照列:t_prepush_each_gate_skipped_line | 那一道真的擋下(回 1)時照舊擋:t_prepush_each_gate_blocks_alone |
| 彙總讀到空檔 | 擋下檔讀不到、空的、沒有四欄行而且 --count 0 時,印「沒有閘留下結果」、回 0、不記帳:t_push_summary_no_rows_says_no_result | 有四欄行而且都沒擋下時照舊印「K 道閘沒有擋下」那一行:t_prepush_summary_no_block_one_line;有擋下時照舊列逐筆與其他閘:t_prepush_summary_lists_every_gate |
| 握手 00 | 印 LUMOS-HOOK-API: 00 時擋下、講版本對不上:t_prepush_hook_api_mismatch_blocks | 印 1 照常放行;印 08 照十進位放行 |
| 多 ref 寫死預期 | 測試 ③ 寫死整串預期:t_prepush_multi_ref_blocks | 測試 ④ 只叫一次 --security-only、沒叫 --diff |
| 刪死參數 | 刪掉沒人讀的假 lumos 參數與只剩預設值的註冊參數 | 原本用到它們的秘密掃描與合約差異掛鉤測試照綠:t_prepush_secret_scan_rc_mapping、t_prepush_contract_diff_mapping |
| 探針與版本常數註解 | 只補註解,行為不變 | 無適用行為案例(原因:只改註解);握手旗標釘住測試 t_prepush_hook_api_flags_pinned 照綠 |
| 文件類(回退、條款、手冊、舊計劃補註) | 照計劃〈回退〉第一步把掛鉤與測試總檔一起退回 3e2c24da3、lumos 留新版,相關子集要綠 | 無產品行為案例;核對各處說法跟程式一致 |
