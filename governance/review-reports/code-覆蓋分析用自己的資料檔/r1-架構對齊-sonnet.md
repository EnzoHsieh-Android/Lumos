severity: minor

看的範圍是凍結的 diff、`scripts/lumos` 裡的鄰近寫法和兩支測試檔的改動。我沒有跑測試，也沒做改壞實驗，以下都是讀碼比對的結果。

**1. 分層與依賴方向：對齊**
- 覆蓋資料自留一份放在 `_KillCovBase.own`，寫檔走共用的原子寫入 `_write_bytes_atomic`，跟旁邊的 `store` 一樣（`scripts/lumos:38506`）。
- 暫存位置用 `self.c.scratch`，跟分析清單、分析輸出放同一處（`scripts/lumos:37587`）。
- `_analyze_read`、`_analyze_fail` 是 `_KillPrep` 的內部方法；`_choice_cov_doc` 是模組層的純函式，跟 `_choice_cov_parse` 並排。沒看到跨層直呼。

**2. 命名與錯誤處理：大致對齊**
- 命名沿用 `_choice_cov_*`、`_kill_mask_*`、`_analyze*` 這幾組。
- 警告照舊用「⚠ ＋ 組別標籤」印到標準錯誤（對照 `scripts/lumos:38387`、`38400`、`37535`）。
- 失敗仍用回傳值表示；寫不下回 `None`，跟 `store` 相同（`scripts/lumos:38507`）。
- 不一致的地方是失敗說明的組法，以及遮憑證放的位置，見 F1、F2。

**3. 第二種做法：沒有確定成立的 major，有兩處 minor**
- 我在 `scripts/` 搜過遮罩、遮憑證相關寫法，沒找到既有的文字遮憑證函式。秘密掃描的 `--redact` 是外部掃描工具的參數，用途不同，所以 `_kill_mask_creds` 不算重造。
- 新測試沿用 `_load_lumos_inproc`、`_ckc_cb_stub`、`_ck_cleanup`、`redirect_stderr`，以及用環境變數控制假工具的寫法，跟既有測試一致。
- 覆蓋資料暫存檔名的公式現在在 `own`（`scripts/lumos:38429`）和 `store`（`38504`）各寫一次。這只是同一個類別內的重複，不列為發現。

## F1 分析失敗的摘錄自己接成一行，沒走既有的失敗原因組法
severity: minor
blocking: false
file: `scripts/lumos:37630`
引句:「ex = " / ".join(x.strip() for x in ex.split("\n") if x.strip())」
依據: 既有 X：`Systems/guard-kill.md:325` 的統一規則是失敗說明由 `_kill_fail_why` 組，並寫明「不另寫一套」。它會先剝終端控制序列、用 `_KILL_WHY_SEP`（` ⏎ `）接行、逐行過 `_kill_esc`、補上輸出結尾（`scripts/lumos:34738-34767`，現成的單行版是 `_kill_fail_why_line`）。這次 Z：直接呼叫 `_kill_fail_excerpt`，改用 ` / ` 自己接行，不剝控制序列。不一致 1 處。⚠ 交編排者判：那條規則字面講的是「跑一次測試指令」判不綠，分析指令是 Gradle 分析任務、不是測試，可能不在範圍內，所以我只列 minor。

## F2 遮憑證放在新呼叫端，既有印摘錄的路徑沒有這一步
severity: minor
blocking: false
file: `scripts/lumos:37629`
引句:「ex = _kill_fail_excerpt(_kill_mask_creds(out or ""), c.wt)」
依據: 既有 X：印給人看之前的遮蔽做在摘錄函式裡面，`_kill_fail_excerpt` 與 `_kill_fail_why` 都在內部呼叫 `_kill_mask_paths`（`scripts/lumos:34662`、`34746`），呼叫端不用記得。這次 Z：遮憑證由呼叫端在外面包一層，只有分析失敗這一處有。隱患 Y：同一類 Gradle 輸出經 `_kill_res_excerpts`（`scripts/lumos:34776`）或基準不綠那條路印出時不遮憑證，之後新增摘錄的人得自己猜要不要包。不一致的是既有的摘錄呼叫端。建議編排者決定：併進摘錄函式（會連帶改到寫進帳本的摘錄內容），或寫明只有這條路要遮。

不對齊共 2 條，其中 major 0 條。
