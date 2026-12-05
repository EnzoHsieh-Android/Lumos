severity: clean

我只做了靜態審查,沒有跑修前修後的實機或測試。逐類結論如下,攻擊路徑四件(誰、從哪、送什麼、拿到什麼)都填不出來。

**①提示注入:已看,無。**
- 修補新增的外來文字只有 `loss_reason` 把 stats 名稱從 hex 解回來。這些名稱是 trace_processor 內建統計名,而且會先被截成 300 字,再寫進 `stability.json` 的 `reason`。
- 它們不會進派工詞或 hook 附加段。
- cycle 查詢只輸出數字與 `stat` 列,不吐出 slice 或字串。原生查詢的文字欄原本就用 hex 輸出,逗號切分不受影響。
- 引句:「lost = [f"{bytes.fromhex(c[1]).decode('utf-8', 'replace')}={int(c[width - 1])}" for c in rows if c[0] == "stat" and len(c) == width]」

**②讀寫與執行越界:已看,無。**
- 新增的 `__MAX_FILE_BYTES__` 佔位來自 `record_file_cap(max_s)`,結果是 `int`。`max_s` 在 `scripts/lumos` 的設定檢查裡限制為 1 到 86400 的有限數,`collect.sh` 啟動時會先跑這道檢查,再讀 `.lumos/macrobench.json`。
- 套件名 `pkg` 來自設定檔,會先經 `MACROBENCH_PKG_RE.fullmatch` 驗證。所以佔位替換不會有 shell 或 pbtxt 插值洞,也不會有替換順序造成的二次注入。
- 新增的拉檔失敗刪半截檔邏輯是 `os.path.isfile(local) and not os.path.islink(local)` 才 `os.unlink`。路徑固定在自己建的 `run_dir` 底下,不會跟著捷徑刪到別處。
- 舊版 perfetto 重試只是把 `record.pbtxt` 換成拿掉兩個欄位的版本再開一次。裝置端檔名仍是 `lumos-stability-<run-id>.*`,`run-id` 已有白名單檢查。
- 這份差異新增的行裡沒有新的下載網址或環境變數覆蓋。我另外 grep 過密鑰與信箱,也沒有。
- 文件裡出現的外部網址只是參考文獻,沒有被程式拿去下載或執行。
- 引句:「cfg = cfg.replace("__PROCESS__", pkg).replace("__DURATION_MS__", str(int(max_s * 1000))).replace("__MAX_FILE_BYTES__", str(record_file_cap(max_s)))」

**③非刻意一步繞過守衛:已看,無。**
- 新的遺失判定(`loss_reason`)在兩段查詢共用。stat 列的 hex 或數字壞掉會丟 `ValueError`,兩個呼叫端都接住,結果是「不採用」,不會因此放行。
- 這次沒有新增 `LUMOS_SKIP_*` 或 `PYTHONPATH` 類的環境相依。啟動段的 `env -u PYTHONPATH` 與 `python3 -P` 是既有設定,不在這輪改動內。
- 引句:「return None, "量測查詢的輸出看不懂(hex 或數字格式不對)"」
- file: `/Users/enzo/harness/lumos-android-cli/scripts/templates/android-stability-collect.sh:24`(既有的 `env -u PYTHONPATH` 啟動行,只作佐證)

**三問回答(只對資安面)**
- **原問題的修復效果有何行為證據?** 資安面沒有要修的洞。功能面(遺失判定共用、檔案上限跟著時間算)我沒有自己跑修前修後,也沒有驗案例檔裡 G1、G2 的 before/after 紅綠,這部分是**未判定**。
- **修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?** 資安相關的相鄰路徑(`stop_record` 的 finally 刪裝置檔、`tp_rows` 的暫存 SQL 檔 `finally` 刪除、佔位替換)用讀碼確認無新漏洞,沒有執行驗證。
- **新發現的同一案例在修前、修後各是什麼結果?** 沒有新發現。

**未驗範圍**
- `scripts/test_lumos.py` 和 `governance/anchor-baseline.json` 的變動我只看了清單,沒有逐行審。
- 兩份筆記與驗證文件裡有一個關係表,我沒查證它引用的外部網址內容。
- 案例檔 `r2-behavior-cases.json` 我只看了前段,沒有獨立補案例。

我沒有建立臨時目錄或 worktree,所以沒有東西要刪。
