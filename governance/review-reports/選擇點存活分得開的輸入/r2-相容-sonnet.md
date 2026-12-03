severity: major

我讀了快照和既有程式,用 `git grep` 與讀碼確認每一點,沒有跑 `-k choice` 之類的測試,也沒有建臨時目錄做實驗,所以「會紅」都是依程式與測試寫法推的。第一輪折法裡,把觀測搬到 `run()` 之後、事件改為不寫中斷情況、`infect` 事件不接進 `_choice_ledger_index`,我照程式核對都成立,不重報。`_choice_ledger_index` 只收 `kind == "choice-kill"`,新增 `infect` 種類不會被讀成判定。

## K1 第二次 `cmd_guard_kill(prep_only=True)` 的輸出、帳本標籤、回傳碼沒定,照字面會多印一句假的「全部 killed」並可能污染殺傷力帳
severity: major
blocking: 是

失敗場景:
- 既有的 `--reach-only` 路徑呼叫 `cmd_guard_kill` 時,用 `contextlib.redirect_stdout` 收掉輸出,並帶 `source=_CHOICE_KILL_GATE`。計劃對觀測那次呼叫只寫 `...`,沒寫 stdout 收不收、`source` 帶什麼、回傳碼怎麼處理。
- `prep_only` 在 `prep.run` 後 `continue`,所以 `results` 是空的。函式尾端沒有 `survived` 也沒有 `drifted`,`as_json` 為假時會印「✓ 全部 killed(0 配方)——綁定測試咬得住」,然後回 0。實作者若照計劃字面不收 stdout,使用者會在 choice-kill 輸出裡看到這句假話。
- 若實作者沒帶 `source`,`src_tag` 會變成 `_SITUATION_RULE_SOURCE`(`recipes_override` 非空時的預設)。此時 `.kill-log.jsonl` 不再被略過:
  - 檔案會用 append 模式開啟,沒有此檔時就建一個空檔。
  - 觀測的臨時配方,invariant 是 `loc|test` 形狀。若某平台組在 `_kill_err_all` 路徑(樹建不起來、平台不在 config)產生 error 列,這些列會被當成人裁殺傷力記進殺傷力帳本,`gov` 會讀到。
- `hk` 的 `on_row` 沒帶,所以 `_kill_err_all` 的列沒有人收;回傳碼 2 也沒人看(見 K3)。
- 兩段 `print("⚠ config 同時有 platforms 與 test.run_cmd…")` 與「repo 有未提交變更」的警告各會多印一次(寫到 stdout)。

建議改法:在〈觀測怎麼跑〉寫死呼叫形狀。必須帶 `source=_CHOICE_KILL_GATE`,整個呼叫包在 `redirect_stdout` 裡,回傳碼丟棄、不當作觀測結果。補一條條款:呼叫後 `.kill-log.jsonl` 位元組不變、stdout 沒有「全部 killed」。

引句:「再呼叫一次 `cmd_guard_kill(..., recipes_override=配方, prep=_InfectPrep(...), prep_only=True)`,包在同一套 `_situation_rule_signals` 裡」

file: `scripts/lumos:29328`、`scripts/lumos:29343`、`scripts/lumos:82102`

## K2 觀測那一段的 `_situation_rule_signals` 沒設 `st.defer` 與 `on_first`,Ctrl-C 會丟掉 run 事件,或要等 600 秒才停
severity: major
blocking: 是

失敗場景:
- 既有 `run()` 在進入 `_situation_rule_signals` 之後立刻 `st.defer = True`,第一個訊號只記下、不轉成例外,並用 `on_first` 把合併或覆蓋準備物件的程序群組當場收掉。
- 計劃說 `infect()` 在 `run()` 回來之後呼叫,而 `run()` 的 `with` 區塊已經結束。觀測那次是新的 `with`,預設 `defer=False`、`on_first=None`。
- 使用者在觀測時按 Ctrl-C 的結果:
  - 第一個訊號變成 `KeyboardInterrupt`,直接穿出 `infect()` 和 `cmd_choice_kill`。
  - `_choice_kill_report` 不會跑,run 事件(`ran`、`counts`、`interrupted`)沒寫,「中斷:判定完整的壞法已記帳」那句也不印。
  - 判定事件已寫,run 事件卻沒有,和既有「中斷也留 run 那筆」的行為不同。
  - 就算 `defer=True`,`_InfectPrep` 沒有 `on_signal`,正在跑的 Gradle 程序群組不會被收,要等到時窗(最多 600 秒)用完才停。
- S9 只涵蓋「`run()` 被中斷」,沒有涵蓋「觀測期間被中斷」。計劃也沒說這種情況是否寫 `infect` 事件。

建議改法:寫明觀測那一段的 `st.defer = True` 與 `on_first` 要收掉觀測的程序群組。觀測期間被中斷時,已觀測完的不寫、其餘不寫,run 事件照寫並記 `interrupted`。補一條 S9 的對照。

引句:「這次被中斷(`self.interrupted`)、只量覆蓋(`--reach-only`)時不觀測、不寫任何 `infect` 事件」

file: `scripts/lumos:79050`、`scripts/lumos:82090`、`scripts/lumos:82096`

## K3 平台組根本沒進 `_InfectPrep.run` 時沒有結果,多平台合成規則與原因表都沒有這一格
severity: major
blocking: 是

失敗場景:`cmd_guard_kill` 的平台迴圈在 `prep.run(mctx)` 之前有幾條出口:
- 平台不在 config:`_kill_err_all` 後 `continue`。
- 隔離樹建不起來:`_kill_err_all` 後 `continue`。
- `run_dir` 算不出來:`_kill_err_all` 後 `continue`。
- 平台沒設 `run_cmd`:直接 `return 2`,連後面的平台組都不跑。

這些情況下 `on_result` 一次都沒被呼叫。既有 choice-kill 靠 `on_row` 收 `_kill_err_all` 的列,觀測那次沒有 `on_row`。結果:
- 單平台時,那批存活沒有任何結果,事件怎麼寫沒定。
- 多平台時,合成規則是「任一 `infected`……否則全部平台組都是 `unreached` 才是 `unreached`;其餘 `unobserved`」,沒涵蓋「某組根本沒回報」。若其他組回報 `unreached`,缺席的那組沒人記,就會被合成 `unreached`,印成「沒有一支求值到」這句事實。
- `_CHOICE_INFECT_WHY` 沒有對應的原因字串(隔離樹建不起來、平台不在 config、`run_cmd` 缺)。
- `return 2` 讓後面的平台組全部沒進 prep,也沒有任何標記。

建議改法:`infect()` 在呼叫結束後,對每個「可觀測的存活 × 平台」檢查有沒有收到 `on_result`,沒收到的記 `unobserved` 加新原因(例:「平台組沒進準備」,歸「套不上」)。多平台合成要求每一組都有回報才能得 `unreached`。補一條預期值表(平台組隔離樹建不起來)。

引句:「多個平台組的結果合成一個:任一 `infected` 就是 `infected`;否則任一 `same` 就是 `same`;否則全部平台組都是 `unreached` 才是 `unreached`」

file: `scripts/lumos:29140`、`scripts/lumos:29145`、`scripts/lumos:29151`、`scripts/lumos:29178`

## K4 觀測式的寫檔與還原沒說沿用既有 `mstate`(修改時間)與 `_kill_target`(路徑圍欄),編譯快取吃到舊檔會被記成「沒求值到」
severity: major
blocking: 是

失敗場景:
- 既有每條寫檔路徑(逐支、合併快篩、合批編譯)都帶 `mstate`:
  - 寫完要等新的一秒。
  - 還原後要讀回修改時間;沒錯開就把那檔放進 `mstate["unsure"]`(可能吃到舊的編譯快取),呼叫端遇到 `unsure` 非空就不下判定。
  - 寫檔路徑一律走 `_kill_target` 做圍欄(逃出工作樹、`.git` 底下都拒)。
- 計劃的〈觀測式編不過〉只寫「try/finally 還原、比對內容、對不上停這組」。沒提 `mstate`,也沒提 `_kill_target`。〈觀測怎麼跑〉說「沿用 guard kill……既有的取指令、建隔離樹」,但 `mstate` 與寫檔圍欄是配方迴圈裡才用的,`prep_only` 這條路不經過。
- 若 `_InfectPrep` 自己寫檔與還原,沒走 `_kill_wait_new_second` 與 `_kill_mtime_settle`,同一秒內「編一次、還原、再寫觀測式、再跑」時,Gradle 或 Kotlin 增量編譯可能沒看到觀測式。測試乾淨跑完、觀測檔(已先建空檔)在、沒有任何 `R` 行。這正好符合〈觀測結果〉的 `unreached` 定義,於是把「編譯快取沒更新」印成「沒有一支求值到這個運算式」,並交判讀代理當事實。這是靜默的假陰性。
- 合批編譯那條路有守衛:`mstate["unsure"]` 非空就不記無效。觀測沒有對應條款。

建議改法:寫明 `_InfectPrep` 的寫檔、還原與編譯,共用 `_kill_target`、`_kill_wait_new_second`、`_kill_revert` 與 `_kill_mtime_settle`。補一條:`mstate["unsure"]` 非空的檔,那一批全記 `unobserved`(修改時間沒錯開),不讀觀測檔;另在 `_CHOICE_INFECT_WHY` 加這個原因。

引句:「每次寫檔都在 try/finally 裡還原、還原後比對內容等於原版;對不上就停止這個平台組,剩下的記 `unobserved`(還原失敗)」

file: `scripts/lumos:30542`、`scripts/lumos:30557`、`scripts/lumos:30567`、`scripts/lumos:29261`、`scripts/lumos:30211`

## K5 `gov --stats` 接線不完整:`_gov_row` 的 `ck` 白名單、事件的 `token` 都沒列,觀測計數會恆為 0 或被去重折成一筆
severity: major
blocking: 是

失敗場景:
- `gov` 把事件轉成統計列時,`ck` 只收白名單鍵(`file`、`fp`、`killing_test`、`secs`、`reach`、`cov`、`new_sha`、`layer` 等)。計劃列了 `_GOV_FIELD_TYPES`、`_gov_choice_count_one`、關門事件分類表、`_choice_ledger_aux`,沒列這張 `ck` 白名單。`infect`、`infect_why`、`infect_secs` 不加進去,`_gov_choice_count_one` 讀到的 `ck.get("infect")` 永遠是 `None`,S12 說的「`gov --stats` 仍讀得到並印觀測計數」做不到。
- 既有每筆 choice-kill 事件都自帶 `token`。去重鍵是 `(commit, nodes, gate, kind, token, check)`,choice-kill 的 `token` 取事件自帶欄位。計劃對 `infect` 事件列出的欄位沒有 `token`。照字面實作,同一個提交底下所有 `infect` 事件都有相同的鍵(`token` 為空),在 `gov --stats` 去重後只剩一筆。
- 事件的 `infect_tests` 清單最多 20 個,但計劃沒說要走 `_gate_event_fit`(整行 4096 位元組政策)。
- 舊帳沒有 `infect` 事件時,「選擇點段印一行」要不要印沒定。既有輸出格式的測試不應被動到。

建議改法:
- 在〈範圍〉2 補:`_gov_row` 的 `ck` 白名單加 `infect`、`infect_why`、`infect_secs`。
- 補:事件要帶 `token`(`secrets.token_hex(8)`,同其他事件)與 `run_id`。
- 補:`infect_tests` 用 `list_key` 交 `_gate_event_fit`。
- 補:沒有 `infect` 事件時,`gov --stats` 的選擇點段不多印那一行。
- 補一條 S12 的對照:同提交兩個存活各一筆事件,`gov --stats` 兩筆都算到。

引句:「`_gov_choice_count_one` 加 `infect` 的計數(四種結果與三種原因各幾筆),`gov --stats` 的選擇點段印一行」

file: `scripts/lumos:19235`、`scripts/lumos:19225`、`scripts/lumos:19319`、`scripts/lumos:1884`

## K6 預設開啟的觀測會讓既有的 `cmd_choice_kill` 測試呼叫序列變了,計劃只列了 `_cks_after` 等少數要改的測試
severity: major
blocking: 是

失敗場景:
- 既有測試有兩類會走到 `cmd_choice_kill` 的收尾,而新行為預設開啟:
  - 用 `_ck_env` 加假 Gradle 跑真的 `cmd_choice_kill`。其中有 `S13 …:Gradle 呼叫數與順序跟現在相同(基準用到才量、殺掉就停組)`,斷言 `calls == now`。
  - 把 `m.cmd_guard_kill` 換成假函式的測試,其中有只期待一次呼叫的(例:`seen.append((merge.t0, merge.deadline))`)。
- 這些測試一旦有一個可觀測的存活(ROR、AOR、LCR、UOI、NUL 類,假測試用的 fixture 常有 ROR 類),`infect()` 就會多叫一次 `cmd_guard_kill` 或多跑一輪編譯與合併呼叫。
  - 假 Gradle 的呼叫日誌多出幾行,呼叫序列斷言會紅。
  - 假 `cmd_guard_kill` 會被呼叫第二次,簽名多帶 `prep_only=True` 與 `prep=_InfectPrep`。
- `_ck_env` 沒設 `LUMOS_SKIP_CHOICE_INFECT`,計劃的〈範圍〉也沒要求加。

建議改法:
- 在〈範圍〉1 或 2 列出要動的既有測試。作法之一:`_ck_env` 預設加 `LUMOS_SKIP_CHOICE_INFECT=1`,新增的觀測測試自己拿掉它。
- 另對「假 `cmd_guard_kill` 的測試」補一個對照,證明沒有可觀測存活時呼叫次數不變。
- 這條要寫進〈範圍〉,免得推送前才發現紅。

引句:「既有測試要跟著改:`_cks_after` 改成略過為什麼、怎麼殺掉它、觀測三種行再找範圍項」

file: `scripts/test_lumos.py:147489`(`_ckm_inproc`)、`scripts/test_lumos.py:148114`、`scripts/test_lumos.py:149199`、`scripts/test_lumos.py:156484`

## K7 舊帳裡「帶過去」的存活永遠拿不到觀測,也沒有補觀測的指令
severity: minor
blocking: 否

說明:觀測只收這次跑出來的存活。`cmd_choice_kill` 對「上次存活、守的測試沒變」的行是帶過去、不重跑的,這些行不在 `plan_of`,這次沒有 `infect` 事件。舊專案升級後,既有存活的第 3、4 層顯示與判讀材料都沒有觀測行,而要補只能對每一行 `--only` 重跑整個判殺掉流程。覆蓋分類當年為了同樣的存量問題做了 `--reach-only`。計劃沒說這是刻意不做。

建議改法:在〈不做〉明寫並加一條回頭條件,或加一個只對帳上存活補觀測的旗標。

引句:「觀測只收 `p["done"]` 為真、`p["verdict"]` 是 `survived` 的行」

file: `scripts/lumos:83147`

## K8 run 事件的 `secs` 與「耗時」統計會把觀測時間算進去,既有「耗時中位數」變義
severity: minor
blocking: 否

說明:`_choice_kill_report` 的 `secs = now - kr.t0` 是在 `infect()` 之後才算。新增最多 600 秒的觀測段後,`gov --stats` 讀 run 事件的 `secs` 算的「耗時中位數」會混進觀測耗時,而計劃另外記了 `infect_secs` 卻沒說要從 `secs` 扣掉。舊帳的 `secs` 是只含判殺掉的時間,新舊兩種語意混在同一統計裡。

建議改法:`secs` 在 `infect()` 之前算,或扣掉 `infect_secs`,並補一條預期值。

引句:「run 事件記 `infect`(`on`|`off`)與 `infect_secs`。」

file: `scripts/lumos:83100`、`scripts/lumos:18549`

最嚴重 severity:major;blocking 共 6 條

臨時目錄沒建,不需要刪除。
