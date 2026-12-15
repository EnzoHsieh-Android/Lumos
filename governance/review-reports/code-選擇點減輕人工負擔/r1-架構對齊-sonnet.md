severity: minor

整份 diff 的分層與依賴方向跟鄰居一致。新碼放在 `_choice_*` 家族區,`cmd_lint_waive` 往 choice 區呼叫的方向沿用既有的 `_choice_waive_target`。有幾處做法與鄰居不同,但都是 minor。

### 1 整條放行的收尾自己組裝,沒走 `cmd_lint_waive` 的共用尾段
severity: minor
blocking: 否
引句:「origin = _waive_origin_tty(f"整條放行 {_out_clean(name, 120)},底下 {len(rows)} 個存活;理由 {_out_clean(reason, 200)}——是你本人確認的嗎?[y/N] ")」
依據: file: `scripts/lumos`(改動前 b539475a4)`50243`、`50369`、`50410-50425`
1. 逐行放行走 `_lint_waive_prep`(理由檢查)、`_lint_waive_origin`(依鍵前綴挑提示文字)、`_lint_waivers_add`,再寫帳與印尾段。`_lint_waive_origin` 裡沒有 `choice-clause:` 的 `what` 分支。
2. 新的 `_lint_waive_clause_write` 改成:自己拼 prompt 呼叫底層的 `_waive_origin_tty`,自己組 `items`,自己呼叫 `_gate_event_or_warn`,自己印尾段。
3. 底層函式是共用的,所以不算兩套工具。但提示文字、事件欄位和尾段各寫了一份,日後改逐行放行的提示時不會連動。
4. 逐行放行在 `origin == "ai"` 時會印「推送前小結(選擇點那一行)…」,整條放行印的是另一句。兩邊文字不同,結構一樣。

### 2 `_choice_user_said` 另寫了一份「使用者 日期:原話」的判法
severity: minor
blocking: 否
引句:「return any(_plan_src_day_ok(m.group(1)) and _real_chars(m.group(2) or m.group(3) or "") >= 4 for m in _PLAN_SRC_USER_RE.finditer(str(s or "")[:_CHOICE_SAID_MAX]))」
依據: file: `scripts/lumos`(改動前)`15832-15834`
1. 原本只有一處在判這件事,在計劃來源欄檢查的函式裡內聯:`_PLAN_SRC_USER_RE`、`_plan_src_day_ok` 加 `_real_chars(quote) >= 4`。
2. 新函式把同一條判準再寫一次,外加 20000 字的上限。
3. 判準本身沒有分歧。但原處沒有抽成函式,新碼也沒去抽。日後改「實字數 4」的門檻要改兩處。
4. ⚠ 這一條要不要算「第二種做法」,留給編排者。我傾向 minor。

### 3 `_choice_clause_ok_at` 手寫了一份讀 B 版治理帳的流程
severity: minor
blocking: 否
引句:「return [_j.loads(ln.decode("utf-8")) for ln in rows] if st == "ok" else []」
依據: file: `scripts/lumos`(改動前)`97700-97720`
1. 鄰居 `_choice_push_ledger` 讀同一種帳:呼叫 `_gov_rows_at`,逐列 `json.loads`,再過 `_gov_event_types_ok(d)` 濾掉壞型別的整筆。
2. 新碼同樣呼叫 `_gov_rows_at`,但沒有 `_gov_event_types_ok` 這道。
3. 帳讀不了時,新碼一律回 `[]`,等於「沒有人裁紀錄」。這是刻意的,只會多標「找不到人確認」,不影響擋不擋。`_choice_push_ledger` 則會分出帳不在、讀不了、時限用完。
4. 就地 `json.loads` 在這個 repo 是慣例(`scripts/lumos` 97025 行的說明這樣寫),所以只在漏掉型別濾網這點上不一致。

### 4 `choice-layer` 的退回輸出改了形狀,跟情境題盲判那一族分家
severity: minor
blocking: 否
引句:「print(f"退回 {n} 筆、其餘照記了;只把這幾筆改好再交同一個指令(記過的不用刪):", file=sys.stderr)」
依據: file: `scripts/lumos`(改動前)`96314` 附近的 `_choice_layer_reject`
1. 改動前的拒收輸出刻意照情境題盲判:前綴「擋下:」、最多列 10 條、再印「另有 N 處」。原註解是 `r1 架構對齊 #2`。
2. 新版逐筆全列、不設上限,部分收錄時前綴也改了。這是需求第 4 點(格式錯只退那一題)的結果。
3. 情境題盲判那邊仍是整份拒收。同一族的兩個入口,錯誤輸出形狀現在不同。

### 5 `_choice_kill_guard` 在「沒有可守的測試」時改成印字後回 guard
severity: minor
blocking: 否
引句:「print(f"⚠ 碰到的計劃沒有可守的測試條款(條款都是 [manual:]、[keeps],或綁的測試不在 {profs} 平台)——這次的選擇點只能人驗,一個壞法都不跑;」
依據: file: `scripts/lumos`(改動前)`94003-94015`
1. 同一個函式裡,其他失敗路徑都是 `return say(...)`,回 rc 2。
2. 這一支現在是 `print(..., file=sys.stderr)` 加 `return guard`(`tests` 為空),其他路徑沒有這個形狀。
3. 回傳型別仍是「dict 或 rc」,所以結構對。但呼叫端要多記一個「dict 但 tests 為空」的情況。
4. 同類的小偏差:`_choice_push_drop_unguarded` 和 `_choice_push_watch` 把 `[spec-gate 推送前]` 寫成字面字串,鄰居函式用 `P` 變數。這是順手提一句,不另立一條。

## 三問
1. 分層與依賴方向:對齊。
   - 新碼集中在 `_choice_*` 家族區(`_choice_waive_target` 之後),`_lint_waiver_clause_open` 放在 `_lint_waiver_ai_unacked` 旁。
   - `cmd_lint_waive` 往 choice 區呼叫,沿用既有的 `_choice_waive_target` 方向(`scripts/lumos` 98109)。
   - 共用化做得乾淨:`_door_one_way_hits` 從 `_e2e_one_way` 抽出,`_choice_waive_note` 從 `_choice_waive_target` 抽出,`_lint_waivers_add_many` 從 `_lint_waivers_add` 抽出。三處的原呼叫端都改成走新函式。
   - 唯一小偏差是函式名:`_lint_waive_clause*` 放在 choice 區,不叫 `_choice_*`。
2. 命名與錯誤處理:大致對齊,有三處 minor。
   - 對齊的部分:外來字串一律過 `_kill_esc` 和 `_out_clean`,擋下用 `_situation_rule_say` 回 rc 2,寫入失敗印 `✗ lint-waive:`。
   - 不對齊的見上面第 1、4、5 條。
3. 第二種做法:沒有引入新的做法。
   - 有兩處是重寫既有邏輯而非共用:第 2 條的「使用者原話」判法,第 3 條的 B 版帳讀取。
   - 新的 `_ChoiceClauseOk` 類別跟 `_ChoiceLayerCtx`、`_ChoiceKillRun` 等同屬 class 寫法,不算新做法。
   - 治理帳讀取沿用 `_gov_vc_gate_events` 和 `_gov_rows_at`。

不對齊共 5 條,其中 major 0 條

最高等級:minor
