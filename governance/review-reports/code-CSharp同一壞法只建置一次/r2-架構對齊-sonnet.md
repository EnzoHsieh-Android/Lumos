severity: clean

## 五問

1. **開關放法**:不算引入新做法,理由也成立。同族的 `LUMOS_KILL_TIMEOUT_FLOOR` 本來就在執行核心 `cmd_guard_kill` 開頭直接讀(`/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:35003`)。`LUMOS_SKIP_CHOICE_MERGE` 與 `LUMOS_SKIP_CHOICE_INFECT` 在 `_choice_kill_body`(約 102250)讀,是因為它們另有指令旗標。這個開關沒有指令旗標,放在執行核心符合 FLOOR 這一型。修補後建構子只收 `reuse` 參數,環境變數改在建物件那一行(35111 到 35112)讀,「只認 1」的寫法也和 `!= "1"` 的既有風格一致。`_ChoiceCsRun(` 在正式程式裡只有這一個建構點,沒有漏傳開關的呼叫端。測試裡的其餘呼叫端都吃預設開,而這些測試要測的就是預設行為,不會造成行為差異。
2. **回七格與物件屬性**:是既有做法的延伸。`_ChoiceCsRun` 本來就用 `warm`、`info` 把前一步的值放在物件上給後一步讀。`mut_timeout` 與 `built` 屬同一型。`run_mut` 多回格數的做法,和 `run` 回五格、`baseline` 回四格是同一路數。迴圈用 `m_cut`、`m_res` 接收,同樣是照位置解包。沒有出現第二種機制。
3. **`dotnet test` 樣式**:組合方式有先例。`_RREF_AFTER_DATE_RE = re.compile(... + _RREF_DATE_RE.pattern + ...)`(5030)就是用 `.pattern` 接字串。我搜過全檔,沒有現成的「找 `dotnet test`」函式。既有的 `_dotnet_cmd_hit`(34219)只判有沒有叫到 dotnet,不認 test 子指令,所以沒有重寫既有工具。後界自己寫,是因為 `_CHOICE_CS_OPT_R` 是給選項名用的,語意不同。後界的理由已寫在註解裡(判錯只會少省,不會多省),成立。`--no-build` 字面抽成 `_CHOICE_CS_NO_BUILD`,讓開跑前檢查與沿用共用同一個常數,這是收斂,不是另造一份。
4. **迴圈初值**:一致。`m_halt = False` 放在 `if cr is None` 之前,和 `m_cut`、`m_res` 在非 C# 路徑給初值的寫法同型。C# 路徑由 `run_mut` 回傳 `m_cut`、`m_halt`,再由 `m_timeout = cr.mut_timeout` 取秒數。舊的 `m_timeout, m_cut = _choice_cs_mut_timeout(...)` 搬進了 `_mut_once`,迴圈沒有留重複的呼叫。收尾判斷 `(m_to and m_cut) or m_halt` 在非 C# 路徑也安全:`m_halt` 是 False,`m_cut` 是 False。
5. **測試輔助**:是同一種寫法。`_csrb_repo` 直接包 `_csr_repo(2, ..., dotnet=True)`,`_csrb_recipes` 包 `_csr_recipes`,`_csrb_gk` 包 `_csr_gk` 並只多帶兩個環境變數。沒有重造既有輔助。假 dotnet 沿用唯一的 `_CSR_DOTNET`(185869)與 `_CSR_RUNNER`(185796),只加 `CSR_BUILD_STATE` 這個要環境變數開才生效的鍵,沒有第二支假 dotnet。`_csrb_mt_stub`、`_csrb_seq`、`_CSRB_HEAD` 是新增的專用小工具,同區沒有等價物。

**修補有沒有帶來新問題**:沒有發現。
- 說明筆記改寫的那句,與 `run_mut` 的文件字串逐項對得上:沿用逾時就不重跑;沒結果才重跑一次;重跑前要求停下或時限用完就不重跑,並回第七格由迴圈在還原之後走 `_choice_cs_halt`。
- 新補的兩條測試(換另一支檔時不沿用;`reuse=False` 連跑兩次都不帶旗標)分別對應 `prev == mark` 與 `self.reuse` 這兩個判斷,拿掉任一個都會變紅。
- 這次沒有執行測試,也沒有做變異實驗。

**圖譜鏡頭**:派工詞沒附固定席節點,這一項略過。

臨時目錄沒有建過,不用刪。
