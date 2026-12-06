severity: clean

零 finding。以下是三類的結論、三問的回答,以及每條已驗主張的兩版證據。

## 三類已看

**①提示注入:已看,無。**
- 來自 trx 的類別名、方法名、錯誤行,進說明前都經 `_kill_esc`。它把 C0/C1、雙向覆寫、零寬字元換成 `\uXXXX`。
- `_choice_cs_judge` 的錯誤行、類別名、失敗名單、`bound` 都有過 `_kill_esc`,並截長度。
- 修補沒有新增任何未消毒的外來文字輸出點。新增的 `--blame-hang-dump-type` 引號訊息是固定字串。

**②讀寫與執行越界:已看,無。**
- trx 解析:
  - 用 `XMLParser(target=_TrxStream)`。
  - `doctype` 回呼直接丟例外,所以有 DTD 宣告就拒收,XXE 進不來。
  - expat 本身不解析外部實體。
  - 巢狀深度、筆數、檔案大小都有上限。
- 讀檔越界(G7,下面有兩版證據):修補加了 `not q.is_symlink()`,指向資料夾外的檔案符號連結不再被讀。我另外驗了資料夾符號連結:Python 3.14 的 `rglob` 預設不進符號連結資料夾。我只驗了 `rglob` 的行為,沒驗 `_choice_trx_read` 整支。
- 套壞法寫回:
  - 路徑仍走 `_kill_target(wt, wt_real, file)` 的 realpath 圍欄。
  - `_kill_src_write` 只換行尾,不碰路徑。
- `{method}` 展開:
  - 經 `_name_filter_escape` 加 `_cmd_arg_quote`。
  - 修補沒有動它。
  - `run_cmd` 本來就是專案設定、由使用者控制,屬既有設計。
- 修補差異裡沒有新寫的密鑰、信箱或下載網址(grep 為空)。

**③非刻意繞過守衛:已看,無。**
- G4 的 `_choice_cs_stop_check` 只會多一個停止點,不會漏停。
- G1 把帶引號的 `--blame-hang-dump-type "none"` 判成擋,方向是多擋,不是放行。
- G8 把讀非 UTF-8 檔的處理改成查語言表。C# 記 drifted,其他語言照舊丟例外。這是縮小守衛的例外,不是放寬。

## 三問

**①原問題的修復效果有行為證據嗎?** 我只驗了跟資安相關的 G7(trx 符號連結)。G2、G3 因為順手能跑,也驗了。其餘組沒跑,見最後的未驗範圍。

**②修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?**
- 子資料夾裡的一般 trx 仍被讀到。
- G2 的各種 C# 字串,修前修後剝除結果逐字相同。
- G3 的 `MyApp.Testimonials/X.cs`、`src/Shop/Order.cs` 仍判成非測試檔。
- `MyApp.Tests/X.cs` 仍判成測試檔。

**③新發現的同一案例在修前、修後各是什麼結果?** 沒有新發現,不適用。

## 已驗主張的兩版證據

兩版各取自 `git show <sha>:scripts/lumos`,用 `python3.14` 載入模組比對。修前是 07e659930c41401d089db4528c7f85a337d8e7b4,修後是 beffb40f62228b8a3ee05b8ea4165bbcfa82e26f。

**G7 repair**
- claim:指向結果資料夾外檔案的符號連結 trx 不被讀。
- input:`rd/x.trx` 連到 `out/real.trx`,`rd/sub/y.trx` 同樣是符號連結,`rd/dirlink` 連到 `out` 資料夾,另有真檔 `rd/sub/ok.trx`。
- expected:只列出 `ok.trx`。
- case_source:本席自造,內容是 `rglob("*.trx")` 加兩版的篩選條件,不是整支 `_choice_trx_read`。
- before(只用 `is_file`):`['rd/sub/ok.trx','rd/sub/y.trx','rd/x.trx']`,兩個符號連結都被讀。
- after(加 `not is_symlink()`):`['rd/sub/ok.trx']`,資料夾連結也沒被進入。
- attribution:有證據的修復。差別只在篩選條件。

**G7 preserve**
- 子資料夾的真檔 `rd/sub/ok.trx` 修前修後都列出。
- attribution:修前行為不變。

**G2 repair**(順帶驗)
- input:`_cs_strip_spans("@"*20000)`。
- before:0.77 秒,平方增長。
- after:0.0 秒。

**G2 preserve**
- input:兩段含逐字、內插、`$$"""`、`'"'`、註解的 C# 樣本。
- before 與 after 的 `_cs_strip_spans` 輸出逐字相同。
- 我另用 5 個字串逐一比對 `_CS_CODE_STOP` 的 `finditer` 結果,修前修後位置與內容也相同。
- 只驗了這幾個案例。作者說的 3019 份字串對照我沒重跑。

**G3 repair**
- input:`src/MyApp.Tests.Common/B.cs`、`MyApp.TestUtilities/F.cs`。
- before:兩個都是 False。
- after:兩個都是 True。

**G3 preserve**
- `MyApp.Testimonials/X.cs` 與 `src/Shop/Order.cs` 修前修後都是 False。
- `MyApp.Tests/X.cs` 修前修後都是 True。

## 未驗範圍(未判定)

這些組我沒跑修前修後比對:
- G1:引號的 `--blame-hang-dump-type` 檢查,我只讀了程式差異。
- G4:停止旗標。
- G5:Serilog 規則。
- G6:具名 `out` 引數規則。
- G8:語言表查表,我只讀了程式差異。
- G9:CRLF 共用寫檔。我讀了 `_kill_src_nl`、`_kill_src_write`,邏輯與註解一致,但沒跑兩版。
- G10:規則包樣本只剩一份定義。
- G11:掃描那行的寫死語言分支已拿掉。
- 文件類 i1–i6。

這些組不屬於 trx、shell 插值、控制字元或寫回路徑的利用面,所以我沒花時間跑。這不是整體無回歸的保證。

我已用整行字面指令清掉自己的 `/tmp/lumos-seat-work/code-CSharp選擇點回指b/資安-sonnet`。

最高嚴重度:clean
