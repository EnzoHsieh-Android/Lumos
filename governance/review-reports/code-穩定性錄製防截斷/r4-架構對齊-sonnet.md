severity: minor

## 架構對齊審查報告(第 4 輪,修補差異 1a25843f → ac08423b)

這份 diff 沒有引入第二種做法,也沒有跨層直呼。我只找到兩條不一致,結構都對,只是命名和註解對不齊。

證據只有兩類。靜態比對:對照 `android-receipt-rerun.sh`、`android-stability-native.sql` 和同檔鄰居函式。修後版本(ac08423b)的測試:
- `-k t_android_memstab_cycle_trace_prune` 40 條通過。
- `-k t_android_memstab_trace_pull_long_timeout` 15 條通過。
- `-k t_android_memstab_cycle` 74 條通過。

我沒有跑修前版本,所以下面所有發現的歸因都是「未判定」。我也跑過 `-k t_android_native`,太久,在 180 秒時被我手動停掉,沒有結果。

### 1. 分層與依賴方向:對齊
- 新碼放在收集腳本內嵌的 Python 段。`receipt_refs` 由 `prune_old_artifacts` 呼叫,後者只在 `main()` 開跑前叫一次(`scripts/templates/android-stability-collect.sh:148`、`:167`、`:744`)。
- 讀收據的方式和鄰居一樣:`.lumos/receipts/<run-id>/manifest.json`,用 `utf-8-sig` 讀,路徑是 `os.path.join(root, a["path"])`。對照 `scripts/templates/android-receipt-rerun.sh:8,15,16`。
- 差別只有一處:新碼多做了 `realpath`,因為它要拿路徑比對。
- 收集腳本和重跑腳本各自獨立複製給消費專案,不能共用函式,所以這裡的重複是結構上必然的,不算第二種做法。
- 查詢範本到收集腳本這條線沒有變:`cycle_numbers` 和 `native_query` 共用 `loss_reason`(`:331`、`:350`、`:621`)。判定條件在 SQL 裡,兩支共用同一個 Python 判定函式。這是把兩個地方收成一個,方向正確。
- 沒有發現跨層呼叫。

### 2. 命名與錯誤處理:大致對齊,有兩條小出入
- 對齊的部分:
  - 各段回 `(None, 原因)`:`cycle_numbers`、`native_query`、`stop_record` 都照這個寫法。
  - `receipt_refs` 回 `set` 或 `None`(表示判不出),跟同檔 `perfetto_alive` 回 True/False/None 是同一種三態寫法(`:365` 附近)。
  - 例外清單 `(OSError, ValueError, LookupError, TypeError)` 比 `declared_classes` 的清單寬,因為它要吃 manifest 的各種壞形狀。這是合理的,不列為發現。
  - 刪檔都先排除捷徑,跟既有 `prune_old_snapshots` 一樣。
  - 測試方面,新測試用 `_ms_` 開頭的輔助函式和 `check(...)`,函式內 `import json as _json`,全檔有 130 處同樣寫法。
- 日誌:`prune_old_artifacts` 刪檔和跳過都沒有輸出。舊的 `prune_old_snapshots` 本來就沒有輸出,所以這是延續既有做法,不是新增的不一致。我不列為發現,只提一句:現在會靜默刪 GB 級的檔。

### 3. 第二種做法:沒有
- 遺失判定只有 `loss_reason` 這一套,量測和原生兩支查詢共用它。
- 清理只有 `prune_old_artifacts` 一個函式。
- 專案原本沒有收據保留或清理的鄰居函式可對,所以沒有「鄰居已有同功能卻另外自創」的情況。
- 拉檔的 try/finally 沒有重寫既有清理,只是把原本的收尾包進去。

### 發現

**F1**
severity: minor
blocking: 否
引句:「格式與判定條件跟原生配置排行查詢(android-stability-native.sql)的 stat 列一字不差,兩支改一起」
file: `scripts/templates/android-stability-cycle.sql:11`(量測那支,以 `r4-code.patch` 的註解行為準;原生那支在 `scripts/templates/android-stability-native.sql` 檔尾)
- 既有 X:原生查詢的 stat 列是 7 欄,`select 'stat', hex(name), '', '', 0, 0, sum(value)`。補位用空字串和 0,而且沒有 `ORDER BY`。
- 這次 Z:量測查詢的 stat 列是 5 欄,`SELECT 'stat', hex(name), 0, 0, SUM(value)`。補位全是 0,多了 `ORDER BY 1`。
- 不一致處:註解寫「一字不差」,但兩支的欄數、補位值和排序都不同。「判定條件」(`WHERE` 與 `IN` 清單)確實一致,所以這是註解說過頭,不是行為錯誤。
- 兩支靠 `loss_reason(rows, width)` 的 `width` 參數接起來,所以結構是對的。
- 不一致 N:2 檔。
- 歸因:未判定。這條 SQL 的 stat 列是第三輪或更早加的,修補差異沒動它。我沒有跑兩版的 SQL 比對。
- 建議:把註解改成「判定條件一致」,或把補位值統一。

**F2**
severity: minor
blocking: 否
引句:「def stop_record(rec, run_dir, local_trace="cycle.pftrace", pull_timeout=T_LONG, file_cap=True):」
file: `scripts/templates/android-stability-collect.sh:399`
- 既有 X:`record_file_cap(max_s)` 在 `:343`,回傳的是檔案上限的位元組數。
- 這次 Z:`stop_record` 的 `file_cap` 是布林旗標,同一個詞在同一檔裡一個是數字、一個是布林。
- 另外,同檔其他函式(`driver`、`tp_rows`、`native_query`)的逾時參數都叫 `timeout`,這裡叫 `pull_timeout`。這個我認為有理由(`stop_record` 有多個逾時),不另列。
- 不一致 N:1 檔。純命名,結構對。
- 歸因:未判定。這是第三輪修補改出來的名字,但我沒有跑兩版對照。

### 不對齊共 2 條,其中 major 0 條

### 回答修補三問
1. **原問題的修復效果有何行為證據?** 靜態上是有的,運行上我只驗了修後。
   - claim:開跑時刪超過 7 天且沒有收據指著的 `cycle.pftrace`。
   - input:派工單的 G1 案例(`t_android_memstab_cycle_trace_prune`)。
   - expected:出處是計劃條款 S9。
   - case_source:`r4-behavior-cases.json` 的 G1。
   - after:`python3.14 scripts/test_lumos.py -k t_android_memstab_cycle_trace_prune` 結果 40 passed。
   - before:`git show 1a25843f:scripts/templates/android-stability-collect.sh` 只有 `prune_old_snapshots`,沒有任何處理 `cycle.pftrace` 的刪除程式(grep 結果:第 33 行只是 `ARTIFACTS` 清單,第 148 行是函式定義)。
   - comparison:修前根本沒有這條行為,所以修後的 40 條無法拿來和修前比較。
   - attribution:靜態成立,動態修前未判定。
   - G3(拉檔被中斷):修後 `-k t_android_memstab_trace_pull_long_timeout` 15 passed。案例檔記載修前為紅,我沒有獨立重跑修前。
   - G2(原因提空間):`-k t_android_memstab_cycle` 74 passed,涵蓋量測那段原因照舊提時間與檔案上限。
2. **修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?**
   - 正常路徑:修後的測試通過。
   - `heap-*.pftrace` 的 7 天規則重構成 `continue` 加分支,語意沒變。這是靜態讀碼,不是兩版執行對照。
   - 原生路徑:`stop_record(..., pull_timeout=T_SHORT, file_cap=False)` 的呼叫端明確傳參(`:668`),相鄰呼叫路徑有照顧到。其測試 `t_android_native_stop_short_pull` 沒跑成,屬未驗範圍。
3. **新發現的同一案例在修前、修後各是什麼結果?** F1 與 F2 都是命名與註解層面,兩版都未執行比對,歸因為未判定。

### 未驗範圍
- 沒有重跑修前版本的任何測試。
- 沒有跑 `t_android_native_stop_short_pull` 與 `t_android_memstab_collect_signals`。
- 沒有用真的 `trace_processor` 驗兩支 SQL 的輸出列。

我沒有建臨時目錄或 worktree,所以不需要執行 `rm -rf /tmp/lumos-seat-work/code-穩定性錄製防截斷/架構對齊-sonnet`,由編排者自行處理。
