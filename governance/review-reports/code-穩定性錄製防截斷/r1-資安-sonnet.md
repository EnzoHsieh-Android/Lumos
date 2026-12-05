severity: clean

這份 diff 沒有可利用的洞,也沒有攻擊路徑四件填得出來的發現。

**逐類結論**
- ①提示注入:已看,無。`stat:<統計名>` 只組進 `cycle_numbers` 回傳的錯誤字串,再寫進 `stability.json` 的失敗原因。統計名來自 trace_processor 的 `stats` 表,是固定識別名,不是 App 或作者可控的自由文字。這串字沒有進派工詞、hook 附加段或指令。
引句:「return None, "錄製檔掉了資料,這份數字不採用:" + "、".join(lost)」
file: `scripts/templates/android-stability-collect.sh`
- ②讀寫與執行越界:已看,無。
  - 新增的 `adb pull` 只加了 `timeout=T_LONG`,沒有改路徑或指令拼接。
  - `kill -TERM {pid}` 和 `rm -f {remote_cfg} {remote_trace}` 是舊有的 shell 插值。pid 來自 `ps`,遠端檔名來自腳本自己的前綴加 run-id,這次 diff 沒有新增外來插值點。
  - `.pbtxt` 的 `__PROCESS__` 替換沿用既有行為。這次只多了靜態設定 `write_into_file`、`max_file_size_bytes`、`sys_stats`、`ftrace_events`,沒有新的外來輸入。
  - SQL 只新增對 `stats` 表的唯讀查詢,沒有新的檔案讀寫。
  - 測試用的 `tp_cycle_loss` 是 `tempdir` 內的假檔,沒有真憑證,沒有網址,沒有環境變數覆蓋下載來源。
引句:「rc = adb("pull", remote_trace, local, timeout=T_LONG)[0]」
file: `scripts/templates/android-stability-collect.sh`
- ③非刻意、一步就能繞過的守衛:已看,無。新增的「錄製檔掉資料就不採用」是變嚴,不是放鬆。`lost` 判斷在 `rc != 0 or not rows` 之後,所以 trace_processor 失敗時走原本的拒絕路徑。`stat:` 列的過濾在 `cells[0] == "cycle"` 之前先取走,不會干擾 cycle 列。環境變數或無線偵錯逾時的情況沒有讓守衛靜默通過的路徑。
引句:「lost = [f"{cells[0][5:]}={cells[1] if len(cells) > 1 else '?'}" for cells in rows if cells[0].startswith("stat:")]」
file: `scripts/templates/android-stability-collect.sh`

**附帶觀察,不報**
- 錄製上限檔案 1GiB 屬資源面,歸資源席。
- 本機絕對路徑屬既有慣例。
