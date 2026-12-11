# 第 5 輪配對案例(待驗範圍,不是已修好的證據)

## repair:第 4 輪原問題與守它的新測試

| 組 | 待驗行為 | 測試 |
|---|---|---|
| G1 | 開壓縮檔來讀的函式改走既有的安全開檔函式(不查擁有者、跟著符號連結走),自己不再開檔與判型別;把既有那支換成替身時,讀取結果要跟著變;唯讀的 .xz 讀得到;重複讀不多佔檔案代號;包成檔物件失敗時代號有關掉 | t_evidence_xz_open_uses_regular_own_fd |
| 文件 | 計劃〈不做〉清單不再把查下一步列為不認壓縮檔;計劃與系統筆記講開檔的句子跟程式一致 | (文件,人讀) |

## preserve:修補處要維持的既有行為(候選)

- 旁邊的 .xz 是具名管道、裝置、資料夾、斷掉的符號連結、權限 0 時照舊幾秒內當讀不出來;指到一般 .xz 的符號連結照常讀得到;管道裡有合法內容也當讀不出來:t_evidence_xz_fifo_not_hang。
- 快照純讀兩種用法(留內容、只要狀態)對正常、截斷、檔尾多餘資料、多串流、指紋不符的判定不變:-k snapshot_read、t_evidence_xz_snapshot_read_keep_false、t_evidence_xz_rejects_bomb_truncated_trailing。
- 壓縮指令驗既有 .xz(已壓過、原檔與 .xz 並存、落盤後讀回)的收與拒、離開碼不變:-k t_evidence_xz_cmd。
- 查下一步、處置閘讀快照、回放完整性檢查的結果不變:-k loop_next、-k prov、-k loop_replay。
- 既有安全開檔函式的其他呼叫端沒被動到:-k regular_own_fd。
