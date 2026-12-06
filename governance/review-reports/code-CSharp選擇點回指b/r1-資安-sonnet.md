severity: minor

這份 diff 沒有可直接利用的洞(沒有 blocker 或 major)。下面只有一條縱深防禦類的 minor,已看完三類,並逐項核對了本案特別要想的四點。我只讀了 patch 的 `scripts/lumos` 部分和相關文件,沒有跑任何程式。

**1. trx 結果資料夾用 `rglob` 且 `is_file()` 會跟隨捷徑**
- 攻擊路徑:
  - 誰:被審專案裡的測試碼。使用者打開陌生 repo 並由 lumos 跑 `dotnet test`,測試碼能在 `VSTestResultsDirectory` 底下放東西。
  - 從哪:`_choice_trx_read` 讀這個資料夾。
  - 送什麼:放一個名為 `x.trx` 的符號連結,指向 repo 外的任意檔。
  - 拿到什麼:lumos 會把那個檔當 XML 讀進來(大小在上限內時)。內容只被解析,不會印出或寫進帳,解析失敗的例外也被吞掉,所以沒有外洩管道。
- 能做到的只剩讀取越界,而且測試碼本來就能在使用者電腦上執行任意碼,這條沒有新增攻擊能力。
- 因為寫不出「拿到什麼」的具體損害,標推論。

severity: minor

blocking: 否

引句:「files = sorted(q for q in Path(rdir).rglob("*.trx") if q.is_file())」

file: `scripts/lumos`(patch 第 8465 行附近,函式 `_choice_trx_read`)

**已看,無(逐項結論)**
- **XXE(讀 trx 時被誘導讀外部實體)**:無。解析用 stdlib `XMLParser(target=_TrxStream)`,`doctype()` 一出現 DTD 就丟例外,所以內部實體和外部實體都不會展開。stdlib 本來就不載入外部實體。
- **控制字元消毒**:無漏。trx 來的類別名、方法名、錯誤行,在說明字串裡都先過 `_kill_esc`,錯誤行還經 `_kill_mask_paths`。我沒找到未消毒就印出或寫帳的路徑。
- **run_cmd 與 `{method}` 的 shell 插值**:無新增。`run_cmd` 本來就是 `shell=True`,diff 沒改這點。新增的 `extra_env` 全來自語言表的常數,另有一個每次新建的暫存資料夾。測試名取自 trx、不進指令。`{method}` 展開是既有邏輯,本 diff 只在展開前對原始字串做檢查。
- **套壞法寫回的路徑**:無新洞。三處寫檔都走 `_kill_target`(雙邊 realpath 圍欄、不寫進 `.git`),新增的 `_kill_src_write` 只是改成位元組寫入並保留換行。
- **型錄覆寫環境變數 `LUMOS_CS_CATALOG`**:無。它沿用 Kotlin 那套,只在測試執行器裡生效,規則包設定路徑限定在工具鏈 `configs/ast-grep/` 底下,`ast-grep` 用參數清單呼叫、不開 shell。
- **下載網址與密鑰**:無。diff 裡的網址全是文件引用,沒有安裝腳本下載來源,也沒有新寫進去的密鑰或信箱。

**三類結論**
- ① 提示注入:已看,無。外來文字進到說明字串前都已跳脫,這份 diff 沒有新增進入派工詞或 hook 附加段的路徑。
- ② 讀寫與執行越界:已看,只有上面第 1 條的 minor。沒有新增 hook 執行或 shell 插值。
- ③ 非刻意、一步就能繞過的守衛:已看,無。新增的環境變數 `LUMOS_SKIP_CHOICE_MERGE` 與 `LUMOS_SKIP_CHOICE_INFECT` 只認 `1`,屬既有的明文逃生口,不是非刻意的繞過。

最高嚴重度:minor
