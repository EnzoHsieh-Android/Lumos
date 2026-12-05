severity: minor

審查範圍:只讀了 diff 與 repo,並拿 trace_processor v58.3 實跑。stability-cycle.sql 在空追蹤檔上輸出正確的 cycle 列,沒有 stat 列。實測沒出現任何 blocker 或 major。

**F1**
severity: minor
blocking: 否
引句:「max_file_size_bytes: 1073741824」
file: `scripts/templates/android-stability-record.pbtxt`(檔尾 `max_file_size_bytes`)
file: `scripts/templates/android-stability-collect.sh:510`(`st.get("max_record_s", 600)`)
- 失敗場景:`max_record_s` 預設 600 秒,設定允許最大 86400 秒;完整錄約每分鐘 200MB。
- 照驗證筆記連續滑動情境約 5 分鐘就撞 1GiB,錄製自己結束。
- `stop_record` 的 `alive is False` 分支判 failed,所以量測超過約 5 到 10 分鐘的專案,`cycle_trace` 會一律不採用。
- 舊版這種情況還有一份被截斷的數字,新版連數字都沒有。
- 驗證筆記自承「沒在實機上跑」。上限與預設時長沒有對齊。
- 不會算錯數字,只是不採用,訊息也有提檔案上限。
- ⚠ 嚴重度依 N 輪實際耗時而定,我沒有實機數據。

**F2**
severity: minor
blocking: 否
引句:「max_file_size_bytes: 1073741824」
file: `scripts/templates/android-stability-collect.sh:159`
- 失敗場景:`cycle.pftrace` 現在最大可到 1GiB(原先上限約 64MB),拉回後留在 `run_dir`。
- `prune_old_snapshots` 只清 `heap-*.pftrace`,`cycle.pftrace` 永遠不會被清。
- 每跑一次收集,本機就多留 200MB 到 1GiB,沒有任何回收。

**F3 ⚠**
severity: minor
blocking: 否
引句:「WHERE value != 0 AND (severity IN ('error', 'data_loss')」
file: `scripts/templates/android-stability-cycle.sql:54-59`
- 失敗場景:查詢沒限定 `source`,也沒限定與 App 相關。
- 我在 v58.3 的 stats 表實際列出 error 級的有:`sorter_push_event_out_of_order`、`invalid_clock_snapshots`、`trace_sorter_negative_timestamp_dropped`、`deobfuscate_location_parse_error`、`extra_parsing_descriptors_error`。
- 這幾個是分析端或排序層的錯誤計數,不一定是錄製遺失。任何一個非 0,整份 `cycle_trace` 就被判不採用。
- 驗證筆記只拿 13 份追蹤檔證明沒誤擋,我沒找到會誤擋的真實檔,所以標 ⚠。
- 失敗方向是保守(不採用),不會算錯。

**其餘邊界,逐項走過,判無問題**
- **cycle 列欄位數與解析**:`cycle_numbers` 的 stat 列處理用 `len(cells) > 1` 保護,欄位數不足不會例外。
- **只有 stat 列沒有 cycle 列**:走「算不了」訊息,不會丟例外。
- **值的型別**:NULL 被 `value != 0` 濾掉;負數會被輸出,屬保守;stats.value 是整數,不會出現浮點。
- **統計名稱**:v58.3 的統計名沒有逗號或引號。
- **排序與引號**:`stat:` 排在 `cycle` 後面;CSV 輸出的值帶引號,`strip('"')` 後比對正確。
- **三個 info 級名稱**:我用 `strings` 在三版 trace_processor 裡確認這三個名稱都存在(`ftrace_cpu_overrun_end`、`traced_buf_chunks_overwritten`、`traced_buf_chunks_discarded`)。
- **收據重跑腳本**:`scripts/templates/android-receipt-rerun.sh` 的查詢結尾判定是找第一個以分號結尾的行,新 SQL 只有最後一行 `ORDER BY 1;` 以分號結尾,不被截斷。它用鍵 `cycle` 取列,多出來的 stat 列被忽略,表示不會誤判。
- **舊收據的 expect**:不受影響。
- **測試變異檢查**:逐項設想了拿掉 `value != 0`、`SUM` 改 `MAX`、拿掉任一 info 名稱、拿掉 `T_LONG`,測試都會紅。
- **假資料形狀**:`tp_cycle_loss` 假輸出的 stat 列形狀與真實 `"stat:...",N,0,0,0` 一致。

**pitfalls manifest 3 條**
- `lint:ruff` RUF059(`scripts/test_lumos.py:18990`,`d` 未使用):屬實但無害。專案沒有 ruff 設定檔,RUF059 不在預設規則內,同檔另有 4531 條既有告警。判誤報(不構成阻擋)。
- `android-stability-cycle.sql:54` 的 N+1:該查詢是單次執行的 UNION ALL 與 GROUP BY,不在迴圈裡呼叫。誤報。
- `android-stability-cycle.sql:56` 的 N+1:同上。誤報。

**圖譜鏡頭**
- 派工附的固定席節點為空(鏡頭超時),我沒有自行補算。
- diff 只動了收集腳本、查詢範本、錄製設定與自己的計劃與驗證筆記。
- 我沒有看到會與既有合約衝突的行為變更:`cycle_trace` 的失敗路徑是既有的「不採用」機制,沒有新增狀態值,`stability.json` 的讀法沒變。
- 沒有殘留決策要逐條答。
