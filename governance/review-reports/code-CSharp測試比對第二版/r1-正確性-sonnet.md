severity: major

我讀完整份甲包,並用真代碼和臨時 repo 走過路徑。找到 1 條會出錯的行為。Kotlin 行為沒變,走過的路徑都對得上。

### F1 誠實層把「比對丟掉的 C# 檔」算成比過,檔名不像測試時沒候選也沒提醒
severity: major
blocking: 是
依據: repro: 在臨時 repo 建 `src/Foo.cs`(含 `[Fact]` 和 `Assert.Equal(1, Calc())`),head 改成 `Assert.True(true)` 並補到 100050 行,再用 `_tg_analyze` 與 `_tg_cs_compared` 各跑一次(輸出如下)
```
compared: {'src/Foo.cs'} {'cs_compared': {'src/Foo.cs'}, 'cs_compared_err': None}
cands: [] None
```
引句:「if "TOOLARGE" in (b, h) or "UNREADABLE" in (b, h):」
file: `scripts/lumos:69831`(`_tg_cs_rows_cands`,diff 第 232–237 行)與 `scripts/lumos:69826`(`_tg_cs_compared`,diff 第 249–284 行)

失敗場景:
1. 輸入:`.cs` 檔名不像測試(`Foo.cs`,`_cs_choice_test_name` 為假),任一版超過 `_TG_MAX_LINES` 或 `_TG_MAX_BYTES`;或同一次推送總量超過 `_TG_MAX_TOTAL`,後面幾支被 `_tg_read` 標成 TOOLARGE。
2. `_tg_cs_rows_cands` 遇到 TOOLARGE 或 UNREADABLE 時,只有路徑像測試才列 `tq/too-large`。檔名不像測試就直接 `continue`,沒讀斷言、沒列候選。
3. `_tg_cs_compared` 判「比過」的條件是兩版任一版有測試屬性,而且只排除掉那一版 TOOLARGE 的文字。另一版還在、含 `[Fact]` 就 `got.add(n or o)`。
4. 兩邊對同一支檔的處理不一致。比對根本沒比,誠實層卻把它從「沒比過」清單扣掉。test-guard、lint-new、`_codeloop_unseen_step` 三處都接同一個 `compared`,都會被騙。
5. 結果:`[Fact]` 的 `Assert.Equal` 被換成 `Assert.True(true)`,test-guard 回 0 條候選,也沒有「沒比過」提醒。派審的人會以為這支 C# 測試檔查過了。
6. 這也違反 `_tg_cs_compared` 自己 docstring 的「寧可多講」。
7. 測試缺口:`scripts/test_lumos.py` 對 `_tg_cs_compared` 只測「截止時間已過」(約第 194255 行),沒有 TOOLARGE 或 UNREADABLE 的案例。這種改壞測試照綠。

修法方向:`_tg_cs_compared` 遇到任一版是 TOOLARGE 或 UNREADABLE 就別加進 `got`,讓它照列沒比過;或讓 `_tg_cs_rows_cands` 不論檔名都列 `tq/too-large`。

### 其他檢查結果(未發現問題)
- **Kotlin 行為不變**:
  - `_tg_fn_findings`、`_tg_fn_cands`、`_tg_expected_cands` 逐行對舊版(`37caa77bf`)看過,語言表 kotlin 那列填的就是原函式。
  - `_tg_cand` 指紋不含 lang,語言覆寫的說明只對 csharp 生效,所以舊放行紀錄(lint-waive 指紋)照認。
  - `_tg_pairs(key=None)` 走回原本的 `_tg_pair_key`。
- **`test_files` 七欄**:`_tg_test_rules`、`_tg_renames`、`_tg_rb_compare` 三處解包都對上。紅燈版只收 `lang == "kotlin"`。
- **同名同簽名不串語言**:改名配對鍵是 `(lang, sig)`,`fns_base` 以 `(path, k)` 為鍵,C# 與 Kotlin 不會互配。
- **`tq/presence-only`**:產出點只有一處(`scripts/lumos:70482`),csharp 與 kotlin 兩格都回 False,沒有別的路徑會產出。
- **三個呼叫端都接上**:`cmd_test_guard`、`cmd_lint_new`、`_codeloop_unseen_step` 都傳 `compared`。`lint` 與 `choice` 兩格沒傳,這是對的。
- **比對出錯的處理**:`_tg_cs_compared` 在逾時、git 失敗、例外時回 None,`_unseen_files` 就全列 .cs。
- **效能**:對 `_tg_cs_is_test_text` 餵 10 萬級的巢狀 `[`、`[a]` 序列、字串、大括號等病態輸入,每種都在 0.4 秒內。
- **圖譜鏡頭**:這次沒附固定席節點(LUMOS-LENS 鏡頭超時)。就這份 diff 能判的,改動沒有破壞既有放行與指紋合約。

總結 max severity: major
