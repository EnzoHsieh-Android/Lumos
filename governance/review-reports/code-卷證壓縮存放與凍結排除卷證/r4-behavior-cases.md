# 第 4 輪配對案例(待驗範圍,不是已修好的證據)

## repair:第 3 輪各組原問題與守它的新測試

| 組 | 待驗行為 | 測試 |
|---|---|---|
| G1 | 查下一步講「上次審的材料在不在」時不再自己解壓比對,走共用的快照純讀;共用那支多一個只要狀態、不留內容的用法,判定與留內容的用法一致 | t_evidence_xz_loop_next_uses_snapshot_read、t_evidence_xz_snapshot_read_keep_false |
| G1 | 帳上快照指紋欄是清單、數字、空字串、null、缺欄位時當沒記(旁邊的 .xz 讀得出來就講沒驗內容,讀不出來照舊講讀不出來);同一路徑另一列正常時照正常那列驗 | t_evidence_xz_loop_next_ledger_sha_shapes |
| G2 | 旁邊的 .xz 是具名管道時,查下一步(文字與 --json)、快照純讀、處置閘讀快照、壓縮指令驗既有 .xz 都在幾秒內回來並當讀不出來;管道裡有合法內容也一樣;不外洩檔案描述元 | t_evidence_xz_fifo_not_hang |

## preserve:修補處要維持的既有行為(候選)

- 快照純讀原本兩個呼叫端(處置閘留痕重算讀快照、回放完整性檢查)的回傳與判定不變;沒壓過的卷證(原檔在)讀法不變:-k snapshot_read、-k prov、-k loop_replay。
- 查下一步對沒壓縮、真的不在的材料照舊講「不在了」;原檔在時不去碰旁邊的 .xz;0 位元組、同名資料夾、截斷、指紋不符各講各的;這一段出任何例外不拖垮整個指令:-k loop_next、t_evidence_xz_loop_next_broken_xz_not_compressed。
- 指到一般 .xz 的符號連結照常讀得到;壓縮指令本身(收與拒、寫入順序、離開碼)不變:-k t_evidence_xz_cmd、t_evidence_xz_fifo_not_hang 裡的符號連結案例。
- 解壓上限與判法(輸出上限、解碼器記憶體上限、截斷與檔尾多餘資料)這輪沒改:-k t_evidence_xz_decompress、t_evidence_xz_rejects_bomb_truncated_trailing。
