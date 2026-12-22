# 代碼審第三輪配對案例(待驗範圍,不是作者判定已修好的證據)

修前 47285af5f595524604c8ff5963bdc480e526af0e → 修後 2451f4548e863eb5ee3f6dfbd846e2221f0e28b5;歸因界線見 r3-repair-binding.json。
修前結果:這輪的新斷言是編排者在修後版本上先把被守的程式改壞、看斷言翻紅,再改回;沒有在修前版本另跑一次,所以「修前跑紅」這部分算未判定。審查席可自己在臨時目錄 clone 後 `git -C <目錄> checkout <修前>` 重跑。

| 組 | 原問題(repair) | 保留候選(preserve) |
|---|---|---|
| 獨立知識庫判法 | 根目錄只有 Systems/ 或只有 Verification/、沒有 MOC/ 時不算知識庫,圖譜健檢與規格閘都不叫、各標「這次沒檢查(沒有知識庫)」:t_prepush_standalone_vault_runs_gates ⑤⑥ | MOC/ 加 Systems/ 或 Verification/ 的根目錄照舊兩道都叫;docs/*-knowledge 型照舊被叫;完全沒有知識庫時跳過圖譜健檢、測試閘照跑 |
| 舊命名知識庫 | 知識庫放在 docs/knowledge 時兩道都要叫:t_prepush_standalone_vault_runs_gates ⑦ | 新命名 docs/*-knowledge 照舊被叫 |
| 握手看離開碼 | lumos 印出 LUMOS-HOOK-API: 1 卻回 1 時要擋、講 lumos 跑不起來、沒有閘被叫:t_prepush_hook_api_mismatch_blocks ⑦b | 印 1 且回 0 照常放行;印 00 照舊講版本對不上 |
| 旗標反方向 | 掛鉤帶的每個旗標,真 lumos 各子指令用法段都要列著(例:doctor 不再認 --capped 要紅):t_prepush_hook_api_flags_pinned ⑤ | 原有①–④(掛鉤一律帶旗標、不再判 lumos 認不認得)照綠 |
| 刪別名函式 | 只轉呼叫的別名函式刪掉、兩個呼叫端改叫原函式 | 那兩支測試照綠 |
| 彙總拆函式(派第三輪前編排者自己做,不是席位發現) | 新增告警閘報彙總指令複雜度 11 超過 10;把「有擋下時開頭那一段」搬成獨立函式,行為不變 | 有擋下時的標題、裁判簽名提示、逐筆擋下、代碼審種類換句、多 ref 才標 ref、遺失筆數那句照舊:-k push_summary 與 -k prepush 子集 |
| 說明句 | 知識庫候選規則的說明句改成講另有兩處照抄、改這裡要一起改 | 無適用行為案例(原因:只改說明句) |
| 文件類(舊計劃補註、Issue 劃掉、計劃預期值表與依據來源) | 照計劃各處說法跟程式一致 | 無產品行為案例;核對各處說法跟程式一致 |
