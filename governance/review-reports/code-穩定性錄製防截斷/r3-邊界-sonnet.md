severity: minor

我只找到一條 finding(F1,minor)。manifest 四條都是誤報,圖譜鏡頭判不影響。我跑了 `python3.14 scripts/test_lumos.py -k android_memstab`,結果 514 passed、0 failed。檢查的程式碼版本是 `1a25843f6`。

**F1**
severity: minor
blocking: 否
引句:「        if os.path.isfile(local) and not os.path.islink(local):   # 拉到一半逾時或斷線:半截檔不留(量測那段可能近 GB)」
file: `scripts/templates/android-stability-collect.sh:stop_record`(snapshot 裡的 hunk 在 `@@ -296,79 +299,107 @@` 之內)
- 失敗場景:拉追蹤檔時按 Ctrl-C 或收到 SIGTERM,`run()` 的 `except BaseException` 只殺整組子程序再往上丟。例外直接跳過 `unlink`,只有 `finally` 裡的裝置端 `rm -f` 會跑,`cleanup()` 也不處理本機檔。本機留下近 GB 的半截 `cycle.pftrace`,而它在 `ARTIFACTS` 裡,註明「不自動刪」。
- 這次的改動讓這個窗口變長:拉檔逾時從 120 秒變成 `T_LONG`(預設 1800 秒),檔案也從約 64MB 變成近 GB。
- 歸因:有證據的原有漏查。修前版本拉檔失敗時完全不清半截檔,這次只補了逾時與回傳非 0 的路徑,中斷路徑沒補。我是讀碼得出這個結論,沒有實跑中斷,也沒有跑修前版,所以這個歸因屬於讀碼判斷。

**manifest 4 條**
- `android-stability-collect.sh:347` 的 `open(`:誤報。那行是 `open(os.path.join(here, template), encoding="utf-8").read()`,讀完由垃圾回收關掉;下面寫檔的 `open(local, "w")` 也沒有 with。這個寫法在改動前就有,資源風險極小。
- `android-stability-cycle.sql:55` 與 `:57`、`android-stability-native.sql:94`:都是誤報。這三處是 SQL 裡的單趟聚合與 UNION ALL,不在迴圈裡,沒有 N+1。

**邊界輸入逐項走過**
以下各項,真實輸入都用 trace_processor v58.3 加 traceconv 造出追蹤檔跑過。我的跑法是把 `traced_buf_chunks_overwritten` 在 idx 0 設 4、在 idx 1 設 3,放進 `trace_stats` 封包,用 `traceconv binary` 轉成二進位再跑兩支查詢。
- **兩支查詢的 stat 列**:真實輸出是 `"stat","7472...",0,0,7`(cycle 版,5 欄)與 `"stat","7472...","","",0,0,7`(native 版,7 欄)。hex 名稱沒有逗號與引號問題,`ORDER BY 1` 讓 'cycle' 排在 'stat' 之前。
- **同名跨 idx**:已加總。上面造的追蹤檔 `stats` 裡有 idx 0 值 4、idx 1 值 3,輸出是 7。
- **`ftrace_cpu_overrun_delta`**:這個名稱在 v58.3 二進位裡存在,等級是 info,未在真實追蹤檔上實測。
- **統計表空、負數、NULL**:空追蹤檔(0 byte)跑 `stats` 查詢回 0 列,不當掉。`value != 0` 會濾掉 NULL。負數會被當成遺失並印出負值,但我想不到真實會出現負值的 stat。
- **只有 stat 沒有 cycle 列、cycle 列欄位數不對**:`cycle_numbers` 用 `any(cells[0]=="cycle")` 擋掉前者,判「算不了」。後者欄位數不對時,`loss_reason` 的 `len(c)==width` 條件會略過該列。
- **max_record_s 的界線**:`lumos` 在 `scripts/lumos:48024` 限定它在 1 到 86400 之間。`record_file_cap` 在 1 秒時是 1GiB,在 86400 秒時是 338GiB(`max_file_size_bytes` 能裝下)。
- **舊錄製檔與收據重跑腳本**:`android-receipt-rerun.sh` 以第一欄等於 `key` 挑列,多出來的 stat 列被忽略。`cycle.sql` 只有最後一行以分號結尾,重跑腳本的查詢結尾判斷不受影響。
- **heapprofd 設定檔**:結尾恰好一個換行,`old == cfg`,所以原生那段只試一次。

**測試假資料形狀**
fake trace_processor 輸出的 `"stat","HEX",0,0,N` 與真實輸出形狀一致,第一欄、hex 名稱、最後一欄值的位置都對。

**圖譜鏡頭**
沒收到固定席節點,所以我只憑 diff 判斷。這次改動不改查詢的回傳列格式(`cycle` 列照舊,只多 stat 列)、也不改收據重跑腳本的合約,因此判不影響。未驗範圍:沒有讀圖譜裡各節點的原文。

**三問**
1. 原問題(錄製前段被蓋掉)的修復效果:查詢側已用真實 trace_processor 驗證。含 `traced_buf_chunks_overwritten` 的追蹤檔會輸出 stat 列,收集腳本判 cycle_trace failed。實機錄製的截斷改善我無法驗證,是未判定。
2. 修補處的正常、錯誤與相鄰路徑:`cycle_numbers` 的正常路徑(沒有 stat 列)、`start_record` 的逾時與非 0 分流、`stop_record` 的拉檔失敗與捷徑情況,都由已通過的 514 個測試涵蓋。中斷路徑沒有案例,見 F1。
3. F1 同一案例的修前與修後:兩版都留下半截檔,我只讀碼確認,沒有用命令分別實跑。

**未驗範圍**
- 真實實機錄製下,`traced_buf_chunks_overwritten` 在 write_into_file 模式下是否會非 0 而誤判,沒有證據。
- 新增的 ftrace 事件下,error 級統計(如 `sorter_push_event_out_of_order`)是否在正常追蹤檔裡誤報,沒有證據。
- `config_write_into_file_no_flush` 的真實等級我沒能查到,假資料用 error,真實等級不明。

臨時目錄 `/tmp/lumos-seat-work/code-穩定性錄製防截斷/邊界-sonnet` 已刪。
