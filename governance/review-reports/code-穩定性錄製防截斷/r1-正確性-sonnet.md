severity: minor

我逐 hunk 看完了,沒找到會直接做出錯誤行為或損壞資料的洞。查到兩個邊界,都只到 minor。這次沒有真實 trace 檔可以重跑(機器上的 `/Users/enzo/.local/bin/trace_processor` 是裝著的,但找不到任何 `cycle.pftrace`),所以以下都是靜態追路徑的結果,不是實測。

**F1 預設 600 秒上限比 1GiB 檔案上限晚到,長量測會整份不採用**
severity: minor
blocking: 否
引句:「錄製在 N 輪跑完前就自己結束了:到了時間上限(stability.max_record_s)或錄製設定的檔案上限(max_file_size_bytes)」
file:line `scripts/templates/android-stability-collect.sh:364`,預設值在 `:510`,檔案上限在 `scripts/templates/android-stability-record.pbtxt`
- 失敗場景:驗證筆記實測新設定約每分鐘 200MB,1GiB 約 5.1 分鐘就滿,而 `max_record_s` 預設是 600 秒。
  - 輸入:重度捲動、N 輪量測超過約 5 分鐘。
  - 路徑:perfetto 先到 `max_file_size_bytes` 自己結束,`stop_record` 的 `alive` 為 False,走到 `:364` 回 None,`cycle_trace` 判 failed。
  - 壞在哪:舊設定同樣情境會產出一份被截斷的數字,現在改成整份不採用。這是誠實失敗,不是錯數字。但預設值彼此不一致,使用者要自己把 `max_record_s` 降到 300 秒以內才拿得到數字。
- 筆記已承認這條「沒在實機跑到」。我只把「預設 600 與 1GiB 衝突」這件事點出來,供編排者判斷要不要處置。
- 同一個函式也服務原生配置排行那段(`:605`),那份 pbtxt 沒有 `max_file_size_bytes`,所以這句訊息對那條路徑有點誤導,屬措辭問題。

**F2 收據重跑腳本不會把掉資料的追蹤檔判成不符**
severity: minor
blocking: 否
file: `scripts/templates/android-receipt-rerun.sh:67`
- 輸入:收據裡的 `expect=cycle:frozen_frames=…` 對上一份有 `stat:` 列的追蹤檔。
- 路徑:腳本只挑 key 為 `cycle` 的那一列,`stat:*` 列被忽略,所以掉了資料的檔仍然 OK。
- 影響:收集腳本會擋這種檔,但事後重跑不會。重跑只比對收據寫下的數字,所以不會讓錯數字進收據,只是少了第二道。
- 新舊互讀:
  - 舊收集腳本讀新 SQL 時,`cells[0]=="cycle"` 的過濾會忽略 `stat:` 列,行為和以前相同。
  - 新收集腳本讀舊 SQL 時,沒有 `stat:` 列,不採用的判定不會觸發,也沒有壞掉。
  - 消費專案只抄其中一支範本時不會出錯,只是少了這道防護。

**逐點檢查後判為沒問題的**
- **ORDER BY 1**:`'cycle'` 排在 `'stat:…'` 前面。就算順序反過來,`cycle_numbers` 也是先用 `startswith("stat:")` 取遺失列,再用 `== "cycle"` 過濾,不依賴順序。
- **切欄**:統計名只含英數字與底線,值是 SUM 整數,`cells[1]` 取得到。5 欄的數量與第一個 SELECT 一致。`cells[0][5:]` 正好去掉 `stat:`。
- **只有 stat 列、沒有 cycle 列**:會先走到「算不了追蹤檔」那個分支,可接受。
- **停錄路徑**:`kill -TERM` 後有最終 flush,驗證筆記的端到端有確認檔案完整寫出(`cycle_trace` 為 ok、涵蓋 13.9 秒)。
- **Perfetto 欄位語意**:`write_into_file` 搭 RING_BUFFER 符合官方用法,`flush_period_ms` 缺少時會報 `config_write_into_file_no_flush`,範本已補上。時間上限與檔案上限哪個先到都會讓錄製自己結束,`alive is False` 同時涵蓋兩者。
- **誤擋與漏判**:`error`/`data_loss` 加三個 info 級計數,筆記說另外 12 份舊錄製檔和 2 份乾淨檔都沒被誤擋。沒有失敗場景,所以我不標。
- **資源清理**:`finally` 內 `rm -f` 遠端設定檔與追蹤檔,錯誤路徑與提早 return 都經過它。拉檔改 `T_LONG`(1800 秒)有效,`adb()` 的簽名接受 `timeout` 參數。
- **測試**:
  - 單元測試用 Python 的 sqlite 真的跑 SQL,涵蓋跨 idx 加總、值為 0 不輸出、error/data_loss/info 三類,拿掉 `OR name IN` 或 `value != 0` 都會紅。
  - 收集腳本那頭用假 trace_processor 驗證 failed 與 ok 兩條路。
  - 錄製設定範本測試是對設定文字做正規表達式比對,屬結構檢查,但需求本來就是設定內容,可接受。
  - 逾時測試用假 adb 記下 `pull` 的 timeout,拿掉 `timeout=T_LONG` 會紅。
- **manifest**:
  - 兩條 pitfalls-builtin(`android-stability-cycle.sql` 第 54、56 行,N+1)判誤報。那是 UNION ALL 的單次聚合,不在迴圈內。
  - `lint:ruff` RUF059(`scripts/test_lumos.py` 第 18990 行)是未使用的解包變數,屬風格,不影響行為。
- **角色卡**:`be-api-compat` 與 `be-authz` 不適用。沒有對外 API 或授權端點,CSV 欄位是新增列,不是改名或刪欄。
- **圖譜鏡頭**:這次沒有附固定席節點,不需要逐條答。
