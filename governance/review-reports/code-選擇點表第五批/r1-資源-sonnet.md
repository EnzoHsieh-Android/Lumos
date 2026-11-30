severity: minor

資源鏡頭的結論:這批新增的程式與測試沒有孤兒程序、暫存殘留或測試拖慢的問題。新規則讓「單行極長檔輸出平方成長」這個既有弱點多了幾個觸發點,算 minor。

**鎖檢查:** `.warming` 鎖內 PID 31339 是 `lumos dispatch-lens` 程序,我查時才跑 5 秒,還活著。我沒碰鎖。

**①子程序收尾:無新問題。**
- 掃描走既有的 `_choice_sg_run`,逾時與例外時整個程序群組都被收掉。file: `scripts/lumos:79068`
- 新測試 `t_choice_batch5_rule_output` 用 `subprocess.run(..., timeout=120)`,逾時會殺子程序。暫存放在 `tempfile.TemporaryDirectory`,結束就刪。
- 我跑完所有新測試後,`/tmp` 裡沒有殘留的 `gctl` 目錄,也沒有殘留的 `ast-grep` 程序。

**②掃描量與時間:大檔與深層巢狀都過關,另有 1 條單行長檔的風險。** 我用 ast-grep 0.51.2 對 `api.yml` 全規則實跑:

| 輸入 | 檔案大小 | 命中數 | 輸出 | 耗時 | 峰值記憶體 |
|---|---|---|---|---|---|
| 300 層 `rememberSaveable {}` | 190KB | 300 | 265KB | 0.05s | 15MB |
| 2400 層 `rememberSaveable {}` | 11.6MB | 2400 | 7.2MB | 2.3s | 55MB |
| 1000 行 `popUpTo { inclusive = true }`(單一 `popUpTo`) | 21KB | 1000 | 560KB | 0.02s | 15MB |
| 40000 行 `inclusive = true` | 840KB | 40000 | 23MB | 0.4s | 83MB |
| `popUpTo` 巢狀 2400 層 | 17MB | 2400 | 7.2MB | 6.2s | 69MB |
| `doWork` 裡 3000 行 `Result.retry()` | 113KB | 3000 | 1.7MB | 0.1s | 25MB |
| `doWork` 裡 100000 行 `Result.retry()` | 3.9MB | 100000 | 58MB | 3s | 400MB |

- 耗時與輸出量都跟檔案大小、命中數成線性,沒有二次方成長。巢狀 2400 層那列耗時變 4 倍,是檔案大小變 4 倍。
- 輸出約 570 位元組一個命中,40000 命中是 23MB,低於 64MB 的 `_LINT_SARIF_MAX_BYTES`。要看超過上限才怎麼處理,以及 S9 的 1MB 上限是否合理,得再讀 S9 條款與 `_choice_scan` 的退回邏輯,我沒做。
- 計劃 S9 合成輸入(200 層巢狀、500 行)的輸出約 0.3MB,遠低於 1MB。
- `_choice_also` 的檔頭掃描是單趟,還會剝註解:32000 行 import 約 0.13s,是線性。2 千到 3 萬行 import 的各種變形(純 import、萬用 import、帶註解、大量空行)都在 0.15s 內。

severity: minor
blocking: 否
file: `configs/ast-grep/kotlin-choice/rules-choice/api.yml`(C-57~C-59、C-64~C-69 等命中型別名後方法名的規則)
場景:ast-grep 的 JSON 每個命中都會帶「整行原文」。單行超長的檔案(例如 124KB 單行含 4000 個 `OnConflictStrategy.REPLACE;`)只有 4000 個命中,輸出卻是 498MB;檔案大小減半,輸出降到約四分之一。這是平方成長,而且是寫到磁碟。64MB 的輸出上限要等整批寫完才檢查。
- 這不是這批新增的問題。既有規則在同形狀輸入上也一樣:4000 個 `a.retryWhen { 1 };` 輸出 307MB。
- 新增的 16 條規則把會觸發它的記號多加了 `REPLACE`、`KEEP`、`true`、`false` 這類常見詞。
- 計劃 S9 只量了雙重否定的輸出,沒量單行長檔。
引句:「# C-56 rememberSaveable:命中 call_expression 第一個子節點的識別字(錨點「運算元起始」),要帶尾隨 lambda、而且引數清單裡沒有具名引數」

**③新測試成本:無問題。** 九支新測試各約 1.7 到 2.5 秒,其中約 1.6 秒是啟動時間,總共約 16 秒,相對全套約 8 分鐘可忽略。最慢的 `t_choice_batch5_rule_output`(2.5 秒)內含 4 次 ast-grep 子程序。九支都通過。

**固定席(圖譜鏡頭):** 這次沒附固定席節點,資源面我判不到會破壞哪個節點的合約。

我已用字面絕對路徑刪掉自己的實驗目錄 `/tmp/lumos-seat-work/code-選擇點表第五批/資源-sonnet`。

最嚴重 severity:minor;blocking 共 0 條
