severity: major

我讀了 r3-repair-code.patch 與 r3-repair-tests.patch,並對照修後版本 2451f454 的 scripts/lumos 與 scripts/test_lumos.py。沒有跑任何測試,也沒有另外 clone 修前版本。

**第 1 問:分層與依賴方向。對齊。**
- `_push_summary_blocked_lines` 是純函式,只回傳文字行清單。呼叫端 `cmd_push_summary` 負責印出與記帳(`_gate_event_or_warn`)。
- 這跟鄰居 `_push_summary_other_lines(others)` 的做法相同:`_push_summary_other_lines` 在 scripts/lumos 的 `def _push_summary_other_lines` 處,回傳 `say` 清單,由呼叫端 `say.extend(...)`。
- 掛鉤沒有組 lumos 才該知道的句子,lumos 也沒有去讀掛鉤原始碼。
- `_vault_in` 的說明句只講「另有兩處照抄」,沒有新增依賴。

**第 2 問:命名與錯誤處理。對齊。**
- `_push_summary_blocked_lines` 沿用 `_push_summary_*_lines` 的前綴,語意也同層。
- 擋下句型、`_esc_clean` 的截斷長度(40、200)與 `_CL_KIND_SAY` 換句,都是從原內聯碼逐字搬出,行為不變。
- 刪掉只轉呼叫的 `_cd_ppc_repo`、兩個呼叫端改叫 `_ss_ppc_repo`,是在減少重複。

**第 3 問:第二種做法。有一條不對齊。**

測試總檔有一份寫明的「唯一真值來源」。
- 對照:test_lumos.py 的 `_lumos_parser_tree` docstring 白紙黑字寫著 lumos 有哪些指令、哪些旗標以它為唯一真值。
- 它也寫了為什麼不各自跑 `lumos <指令> --help` 再剖字串:那樣是 96 次子行程、約 18 秒,而且剖的是給人看的排版。
- 同一份 docstring 記載,代碼審 r1 架構席曾因為「同一個檔案裡兩套真值來源」判 blocking,折入時把舊的兩支改接過來。
- 旗標用 `_parser_flags`(test_lumos.py 的 `def _parser_flags`)取,子指令用 `_lumos_subcommands` 取。

新增的 `_hook_flags_missing_in_lumos` 重新引入了被明文否決的那條路:
- 每支子指令各開一個子程序跑 `--help`,再用正則剖用法段:`r = sp.run([sys.executable, "-B", lumos, *sub, "--help"], capture_output=True, text=True, timeout=120)`。
- 為了壓住耗時,它還加了 `ThreadPoolExecutor`(docstring 自己寫「一支一支跑約 27 秒」)。
- `_lumos_parser_tree` 同一個問題只要約 0.04 秒。
- 做法應該是:`tree = _lumos_parser_tree()`,取 `tree[sub]`,再用 `_parser_flags(...)` 比對。
- 改接後也不需要「只看用法段到第一個空行」這個特判,以及 `ThreadPoolExecutor` 與 120 秒逾時。
- 新斷言「⑤」是反方向守衛(掛鉤帶的旗標,真 lumos 都得認得),意圖本身合理,問題只在實作路徑。

### 不對齊 finding

**F1.** 測試新增了一套自己的「lumos 有哪些旗標」取法(子程序跑 `--help` 加正則),沒有使用專案既有的唯一真值 `_lumos_parser_tree`、`_parser_flags`。
引句:「r = sp.run([sys.executable, "-B", lumos, *sub, "--help"], capture_output=True, text=True, timeout=120)」
對照:test_lumos.py 的 `_lumos_parser_tree` docstring、`_parser_flags`、`_lumos_subcommands`。
- 歸因:有證據的修復回歸。
  - 檢查方式:查 r3-repair-tests.patch 第 116 到 140 行,這段是 `+` 新增。
  - 檢查結果:`_hook_flags_missing_in_lumos` 不在修前版本,是第二輪修補才加進來的。
  - 查證限制:我沒有另外 clone 修前版本重跑。以上是讀 diff 與修後版本得到的,不是修前修後的行為對照。
severity: major
blocking: 是

**補充(未列為 finding)。** `_vault_in` 的說明句坦承候選規則有三處照抄(`_vault_in`、`find_vaults`、掛鉤的 `have_vault`),並以 t_prepush_standalone_vault_runs_gates 守著。`find_vaults` 的照抄是既有做法,掛鉤那份不在這輪 diff 內。這輪沒有新增,也沒有取消這個「兩套規則」,所以不算這份 diff 引入。

另外確認了:
- 沒有新的暫存檔格式。
- 沒有新的握手機制。⑦b 只是在既有 `hook-api` 握手上補看離開碼。
- 「版本」概念沒有新增。

不對齊共 1 條,其中 major 1 條

severity: major
