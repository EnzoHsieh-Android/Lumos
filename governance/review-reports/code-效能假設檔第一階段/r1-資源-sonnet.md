severity: major

圖譜鏡頭:派工詞尾端沒有附固定席筆記(鏡頭計算超時)。我也沒去讀 lens.txt,所以這一項沒有逐條判定。

### F1 長欄位名在 correlated_with 的每個未回指項目裡被整串重新清理,時間隨「名字長度 × 項目數」成長
severity: major
blocking: 是
引句:「add("error", "correlation-unpaired", csubj, f"宣告跟 {_pa_name(other)} 相關,但 {_pa_name(other)} "」
file: `scripts/lumos:49650`(依該行前後程式推算,我沒有重新數行號)

`_pa_validate` 在 `for other in corr:` 迴圈裡,每遇到一個沒回指的項目,就在訊息尾端呼叫 `_pa_name(cname)`,也就是同一段訊息裡寫「相關要成對宣告:…」的那一處。`_pa_name` 會走 `_out_clean`,而 `_esc_clean` 會先對整個字串逐字元處理,再截到 120 字。所以每個項目都要把完整的欄位名再掃一遍。`cname` 沒有先截短,也沒有在迴圈外算好一次。

重現:
- 假設檔結構是 `tables.t.columns` 底下一個名字為 1,000,000 個 `c` 的欄位,`correlated_with` 放 N 個不存在的欄位名。其餘欄位都合法。
- 指令:`python3.14 scripts/lumos perf-assume check --repo <dir>`
- 檔案約 1.0 MB。實測 N=1 為 1.0 秒、N=10 為 2.6 秒、N=100 為 15.4 秒,每項約 0.15 秒,線性成長。
- 4 MiB 上限內放 3 MiB 的名字加約 10 萬個項目,估計是數小時。這是外推,沒有真的跑。
- `profile`、`budget` 的開場(`_pa_need`)也會呼叫 `_pa_validate`,所以三個子指令都會被拖住。
- 這段沒有 try 擋住,也沒有逾時,看起來就像程式卡死。

這份假設檔是專案自己寫的,屬於偶發的壞檔,不是惡意輸入。但規則要求的是 4 MiB 內最壞形狀,所以我判 major。

### F2 假設檔或結果檔路徑是具名管道時,指令永遠卡住
severity: major
blocking: 是
引句:「with open(path, "rb") as fh:」
file: `scripts/lumos:49494`(依該行前後程式推算)

`_pa_open` 用 `os.path.lexists` 確認路徑存在後,直接交給 `_pa_load` 做 `open(path,"rb")`。`_pa_budget_cmd` 的 `--results` 是直接交給 `_pa_load`,連 `lexists` 都沒有。兩處都沒有 `S_ISREG` 之類的檢查,所以 4 MiB 上限擋不到管道。對沒有寫端的 FIFO 做 `open` 會一直阻塞。

重現:
- 指令:`mkfifo r2/.lumos/perf-assumptions.json; python3.14 scripts/lumos perf-assume check --repo r2`
- 6 秒後該程序仍是睡眠態,是我手動 kill 掉的。
- `perf-assume budget --results <fifo> --repo r1`:5 秒後也還卡著。

平常操作不太會碰到,因為專案測試寫的是一般檔案。不過 `--results /dev/stdin` 或行程替換(例 `<(...)`)是合理用法,而且本專案其他指令有擋下訊息的慣例,這裡卻是無聲卡住。

### F3 correlated_with 放大輸出,2.5 MB 的輸入產出約 49.5 MB
severity: minor
blocking: 否
引句:「add("error", "correlation-unpaired", csubj, f"宣告跟 {_pa_name(other)} 相關,但 {_pa_name(other)} "」
file: `scripts/lumos:49650`(依該行前後程式推算)

一個欄位的 `correlated_with` 放 500,000 個 `"x"`,檔案 2.5 MB,`check` 在 3.9 秒內輸出 49.5 MB。每個項目一筆訊息,每筆約 100 字。放大約 20 倍,最大駐留記憶體 594 MB。findings 全部先累積成 list 才印,沒有串流,也沒有筆數上限。時間在 2 到 10 秒之間,所以只算 minor。

我量過下列形狀,都不構成問題(都在 4 MiB 內,扣掉約 1 秒啟動):
- 650 欄位互相宣告相關:2.6 秒,正常的成對宣告沒有輸出。
- 約 25,000 張表:1.2 秒。
- 約 20,000 個端點:1.3 秒。
- 3,000,000 位小數(`0.000…1`)加 `1e-999999`、`1.000…0` 一百萬位:check 與 profile 都在約 1 秒內完成。`1e999999` 被 `_pa_num` 的上限擋成「格式錯」,沒有溢位。
- budget 結果檔 3.2 MB、5 萬列:1.4 秒,輸出 8 萬行、5 MB(每個端點一到兩行,屬預期內)。

### 第 2 項:`_pa_load` 的 open()
判誤報。`open` 寫成 `with open(path, "rb") as fh:`,離開區塊時一定會關,錯誤路徑上也一樣。`raw` 讀完後 handle 就已關閉,後續的 decode 與解析例外都不會漏掉 handle。

### 其他查證
- ② 上限靠 `fh.read(cap+1)` 擋,一般檔案、稀疏檔、符號連結都不會超讀。唯一繞得過的是 F2 的管道與裝置檔,因為 `open` 在讀之前就卡住。
- ③ 十進位運算:`_pa_num` 先把值擋在 ≤1e15,後面的乘法與加總不會溢位。`_perf_assume_dispatch` 另外接了 `ArithmeticError`。實測沒有逃掉的例外。
- ⑤ 錯誤路徑上沒有漏關的檔。
- `_pa_route_unsafe` 的正規式 `\{[^{}]*\}` 遇到大量未配對的 `{` 是線性的,沒有二次方。

共 3 條,最高等級 major。
