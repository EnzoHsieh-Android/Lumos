severity: major

## A1 編譯那段沒說沿用 `_KillCompile`,照字面會另寫第二套「套壞法、編、還原」
severity: major
blocking: 是

計劃把觀測式的編譯寫成「照合批編譯檢查的兩階段」,又自己重述「每次寫檔都在 try/finally 裡還原、還原後比對內容」。可是既有的這一整套(原樹對照組先編、路徑圍欄、修改時間錯開、還原比對、還原失敗中止、依錯誤行列嫌疑、單獨確認)是 `_KillCompile` 這個類別,它綁在 `_KillPrep` 上。計劃只點名最底層的幾支小函式(`_choice_compile_apply`、`_choice_compile_cmd`、`_choice_compile_suspects`),沒說 `_InfectPrep` 怎麼用到這個類別。實作者拿不到這個類別,只能整段重寫一遍,專案裡就多出第二種「寫檔、編、還原」的做法。

- 重寫時最容易漏的是 `_kill_target` 的圍欄(逃出工作樹、`.git` 底下不寫)、`mstate` 與 `_kill_wait_new_second` 的修改時間錯開、`_kill_revert` 的還原、`_KillPrepAbort`。漏了修改時間錯開,同一秒內寫完就編,可能吃到舊的編譯快取。
- `_KillCompile.one_batch` 與 `invalid` 會呼叫 `pr.on_invalid`、`pr.on_swap`,觀測式編不過不該換候選,所以這個類別不能原封不動套給 `_InfectPrep`。

建議改法:〈用詞〉觀測式編不過那段,寫明要嘛把 `_KillCompile` 抽出一個「單元來源與編不過的處置」可替換的版本,讓觀測式與壞法共用寫檔、編譯、嫌疑、還原;要嘛逐項列出 `_InfectPrep` 沿用哪幾支(`_kill_target`、`_kill_wait_new_second`、`_kill_revert`、`_KillPrepAbort`、原樹對照組),不要只講 try/finally。

引句:「每次寫檔都在 try/finally 裡還原、還原後比對內容等於原版」

既有做法在哪(佐證):
- file: `scripts/lumos:30022-30100`(`_KillCompile` 類別與它的 docstring)
- file: `scripts/lumos:30100-30140`(`one_batch` 與 `invalid`,編不過走 `on_invalid`、`on_swap`)
- file: `scripts/lumos:30567-30583`(`_kill_target`、`_kill_merge_restore`)

## A2 觀測的合併呼叫只點名 `_choice_merge_shape`,漏了合併快篩前置與每次呼叫前清結果資料夾
severity: major
blocking: 是

計劃說觀測「只用合併指令的形狀,不用合併快篩」,沿用的函式只有 `_choice_merge_shape`、`_choice_merge_cmd`、`_choice_merge_classify`。既有做法中,這幾支被呼叫之前還有三件事,計劃一件都沒寫:

1. `_kill_merge_ready` 先做名稱檢查(`_test_name_ok`、`_name_collision_reason`),再取 `_secev_tq()`、算 `_choice_merge_results_dir`、判指令過長,最後才組出帶 `rdir`、`tq` 的形狀。`_choice_merge_classify` 少了 `rdir` 與 `tq` 根本沒法呼叫。測試名會被代換進 shell 指令,名稱檢查是防注入的那一道,自己重寫容易漏。
2. 每次合併呼叫前先 `_choice_merge_clear(rdir)`。計劃只寫「每次呼叫前刪掉觀測檔」,沒說清結果資料夾。前一批留下的 `TEST-*.xml` 會被後一批的 `_choice_merge_classify` 讀到,後一批編不過或沒跑時有機會被誤判成 `pass`,接著讀到舊的觀測檔。
3. `_kill_run(..., merge=...)` 要帶一個有 `interrupted` 與 `on_signal` 的物件,第一個終止訊號才收得掉這支程序。計劃的 `_InfectPrep` 沒寫這兩個成員。

建議改法:〈用詞〉觀測怎麼跑寫明:把 `_kill_merge_ready` 裡跟 `_KillMerge` 無關的前置(名稱、`tq`、`rdir`、指令長度)抽成共用函式,`_InfectPrep` 呼叫它;每次呼叫前 `_choice_merge_clear(rdir)`;`_InfectPrep` 照 `_KillPrep` 帶 `interrupted`、`on_signal`(走 `_kill_signal_marked`)並把自己傳給 `_kill_run(merge=self)`。可觀測條件⑦也補上「名稱檢查沒過」。

引句:「`_choice_compile_cmd` 與 `_choice_merge_shape` 都推得出來」

既有做法在哪(佐證):
- file: `scripts/lumos:30460-30486`(`_kill_merge_ready`)
- file: `scripts/lumos:30645-30652`(`_choice_merge_clear` 後才 `_kill_run`,再 `_choice_merge_classify`)
- file: `scripts/lumos:29742-29749`(`_kill_signal_marked`)與 `scripts/lumos:28907-28925`(`_kill_run` 的 `merge` 參數說明)

## A3 `infect()` 呼叫 guard kill 的參數沒寫齊,平台組建樹失敗時存活會靜默消失,臨時配方也可能另起一套
severity: major
blocking: 是

計劃寫的呼叫是 `cmd_guard_kill(..., recipes_override=配方, prep=_InfectPrep(...), prep_only=True)`。既有的 choice-kill 呼叫點多帶了 `source=_CHOICE_KILL_GATE`、`on_row`,而且臨時配方由 `_ChoiceKillRun._recipes` 組出。

- `cmd_guard_kill` 在到 `prep.run` 之前會失敗的路徑(平台不在設定、`worktree add` 失敗、執行目錄算不出來),都是用 `_kill_err_all` 把 error 列塞進 `results`,再經 `on_row` 交出去。`infect()` 若沒傳 `on_row`,那個平台組的存活就拿不到任何結果。計劃的結果合成只列了「平台組有跑」的四種結果,沒有「這組根本沒進到 `_InfectPrep.run`」這一格。實作者要嘛加一個 `result_out` 的第二種讀法,要嘛漏掉。
- 沒傳 `source=_CHOICE_KILL_GATE`,`src_tag` 會變成情境規則來源,上面那些 error 列會被寫進殺傷力帳本 `.kill-log.jsonl`。choice-kill 明文不寫那本帳。
- 計劃說「組成每個存活每支觀測測試一條的臨時配方」,但 `_recipes` 才會把檔案路徑換成相對平台根的 `kfile`(`_kill_target` 靠它在隔離樹裡定位),並帶 `group`、`platform`、`invariant`。自己組一遍容易漏 `kfile` 換算,寫檔會落在錯的路徑或被圍欄擋下。

建議改法:〈用詞〉觀測怎麼跑補一句:呼叫帶 `source=_CHOICE_KILL_GATE` 與 `on_row`(比照 `run()` 那個呼叫點與 `--reach-only`),沒進到 `_InfectPrep.run` 的平台組,存活記 `unobserved`(原因「套不上」);臨時配方用既有 `_recipes` 或 `recipes_of` 取得,不另組。

引句:「再呼叫一次 `cmd_guard_kill(..., recipes_override=配方, prep=_InfectPrep(...), prep_only=True)`」

既有做法在哪(佐證):
- file: `scripts/lumos:82102-82105`(既有呼叫點帶 `source`、`stop_group_on`、`on_row`、`should_stop`、`prep`、`prep_only`)
- file: `scripts/lumos:27538-27542`(`_kill_err_all`)與 `scripts/lumos:29184-29190`(建樹失敗、執行目錄算不出就 continue)
- file: `scripts/lumos:29328-29335`(`src_tag != _CHOICE_KILL_GATE` 才寫 `.kill-log.jsonl`)
- file: `scripts/lumos:81758-81776`(`_recipes` 算 `kfile`)

## A4 觀測段中途收到終止訊號時,計劃沒寫收尾,既有做法是兩段式加 `on_first`
severity: minor
blocking: 否

計劃只寫「包在同一套 `_situation_rule_signals` 裡」,沒寫 `defer`、`on_first`、中斷時的帳。`run()` 裡是 `st.defer = True`、`on_first=self._on_first()`,第一個訊號當場收掉帶合併標記的程序,再靠 `self.interrupted` 判斷。觀測段若沿用預設 `defer=False`,第一個訊號會丟 `KeyboardInterrupt`,穿過 `infect()` 直接出 `cmd_choice_kill`,等於跳過 run 事件。〈用詞〉只管「觀測前就中斷」(S9),沒管「觀測中中斷」。

建議改法:寫明觀測中中斷時,已讀到的結果寫不寫 `infect` 事件、run 事件記什麼(建議比照 choice-kill 「沒判完不記」,整段不寫 `infect`,但 run 事件照寫並記 `infect_secs`),並補進 S9。

引句:「包在同一套 `_situation_rule_signals` 裡」

既有做法在哪(佐證):
- file: `scripts/lumos:82095-82106`(`run()` 的 `st.defer = True`、`on_first`、`self.interrupted = bool(st.got)`)
- file: `scripts/lumos:79050-79085`(`_situation_rule_signals` 的 `defer` 與 `on_first` 說明)

## 對照紀錄(不是發現)
已核對與既有做法一致,不報:
- `prep_only` 這條路:`scripts/lumos:29196-29199` 在 `prep.run(mctx)` 之後就 `continue`,`--reach-only` 已在用,計劃沿用沒有問題。
- `_InfectPrep` 由建構子注入資料與回呼:對照 `_KillPrep.__init__`(`scripts/lumos:29764-29775`)一致。r1 的 A3 折得對。
- 附帶事件讀路:`_choice_ledger_aux`(`scripts/lumos:81625-81650`)、關門事件分類表(`scripts/lumos:21737-21743`)、`_gov_choice_count_one`(`scripts/lumos:18572-18578`)都有列。`_choice_ledger_aux` 的初始字典與 `ent[kind]` 寫入那一格要多一個 `infect` 鍵,實作時看得出來,不另報。
- Kotlin 字串跳脫:`scripts/lumos:67593` 的 `SCOPE_LIST` 是 `json.dumps(..., ensure_ascii=False).replace("$", "\\$")`,計劃寫「抽成共用函式、兩處都用」,同一種做法。
- 旗標與環境變數:`--no-infect` 對 `--no-merge`(`scripts/lumos:86926`)、`LUMOS_SKIP_CHOICE_INFECT` 對 `LUMOS_SKIP_CHOICE_MERGE`(`scripts/lumos:83215`,只認 `1`)同形。
- 快照引句:「`_InfectPrep` 照 `_KillPrep` 的慣例由建構子注入資料與回呼」

最嚴重 severity:major;blocking 共 3 條
