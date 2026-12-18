severity: minor

## 五問

1. **開關:設計的傳法是既有做法,沒有第二種形狀。**
   - `--no-merge` 的路:`_choice_kill_body` 在 `merge = not no_merge and os.environ.get("LUMOS_SKIP_CHOICE_MERGE") != "1"` 讀一次(`/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:102075`)。這個值進 `_ChoiceKillRun(merge=…)`,再以 `merge=` 傳給 `cmd_guard_kill`(`:99546`)。
   - 分片子程序靠兩處:`opts` 字典(`:102071`)和 `_choice_shard_cmd` 裡那串 `("--no-merge", opts.get("no_merge"))…`(`:101684`)。
   - `--no-infect` 同樣在 `:102077` 讀一次。它掛在 `kr.infect_on` 上,分片也走 `opts`。
   - `merge`、`prep`、`hooks` 帶的是 choice-kill 專用的物件,不是給 C# 跑法用的。給 C# 跑法的選用參數是 `choice_run` 和 `deadline`(`:34842`),在 `cmd_guard_kill` 裡才建 `_ChoiceCsRun`(`:35022`)。
   - 設計說「參數往下傳到 `cmd_guard_kill` 再交給 `_ChoiceCsRun`」,等於替 `choice_run`、`deadline` 那一組再加一個同族選用參數。這跟既有一致,不算新形狀。
   - 旗標命名 `--no-reuse-build` 與 `--no-merge`、`--no-cov`、`--no-compile-check`、`--no-infect` 一致。環境變數 `LUMOS_SKIP_CHOICE_*` 恰好是 1 的規矩也一致。
   - 手動人裁那一處(`:95059`,只傳 `choice_run=True`)沒被設計提到,見 a2。

2. **留痕:同一種做法,但漏列幾個必改的點(見 a1)。**
   - 既有路徑:`res["_ran_solo"]`(`:35148`) → `_KillHooks.flush` 轉成 on_row 的 `ran_solo` 鍵(`:35316`) → `_ChoiceKillRun.on_row` 的 `p["single_runs"]` 累加(`:99497`) → `_choice_kill_event(single_runs=…)`(`:98234`、`:98251`、`:99298`) → 欄位白名單 `"single_runs": (int,)`(`:23200`) → 舊帳讀回補 0(`:23349`)。
   - 底線開頭的內部標記要在 `--json` 輸出前濾掉(`:35220` 那串元組)。
   - 設計說「照 `single_runs` 同一種做法」,方向對。

3. **認 `dotnet test` 與插旗標:不衝突,小重構順理成章。**
   - `_choice_cs_cmd_problem` 現在把 `--no-build` 寫成字串字面,出現在 `has("--no-build")` 與提示文字(`:34798`、`:34799`),不是常數。抽成常數是小改,不衝突。
   - 同一區已有 `_CHOICE_CS_BLAME_CRASH`、`_CHOICE_CS_BLAME_HANG` 這類具名常數(`:34777`、`:34778`),寫法一致。
   - `_DOTNET_CMD_RE`(`:34175`)後界是 `(?![\w.\-/])`,後面接空白與 `test` 可行。`dotnet.exe`、帶路徑的寫法前後界都認得,`mydotnet` 被前界擋掉。`_CHOICE_CS_OPT_R` 會擋 `testx` 和 `test-foo`。S10 的七條輸入判得對。
   - 新函式放 `_choice_cs_*` 一族,慣例吻合。

4. **停下那條路:重用既有的「停」,但「沒逾時卻要停」的訊號形狀設計沒寫(見 a3)。**
   - `_choice_cs_halt(hk)`(`:34702`)先叫 `should_stop`、再丟 `_KillHalt`。重用沒問題:`should_stop` 回真(`:99547` 的 `lambda: self.stop(st)`)會記時限到或被中斷。
   - 迴圈裡觸發條件是 `if m_to and m_cut:`(`:35128`),`m_cut` 來自 `_choice_cs_mut_timeout` 回傳的 `(上限, 是否被期限壓小)`(`:35115`)。這是既有的「值加旗標」回傳慣例,可以照著做。
   - 沿用失敗而要停的情況沒逾時,現行判斷接不住。必須新增一條訊號,設計沒寫。
   - 設計「還原之後才停」的時序是對的,因為還原在 `:35120` 附近、停在 `:35128`。

5. **測試:四樣東西都在,用途與設計說的一致,直接呼叫的先例也有。**
   - `_CSR_DOTNET`(`/Users/enzo/harness/lumos-cs-build-once/scripts/test_lumos.py:185534`):假 dotnet 包裝腳本,記參數到 `CSR_DOTNET_LOG`,取 `FullyQualifiedName~` 的測試名再交給 `tests/run.py`。
   - `tests/run.py`(`:185485` 起):假專案裡的執行器。
   - `CSR_STATE`(`:185492`):現在只存基準呼叫次數。
   - `beh.json`(`:185490`,可被 `CSR_BEH` 換位置):每支測試的行為設定,支援 `sleep`、`notrx`、`rc`、`trx` 等鍵。
   - 設計說的「帶 `--no-build` 時存下來的版本」要新增的就是 `CSR_STATE` 裡新存一份原始檔,以及 `beh.json` 的新鍵。
   - 直接呼叫的先例:`m._choice_cs_cmd_problem`(`:182287`、`:182905`、`:186240` 的 `t_cs_choice_run_cmd_guards`)和 `m._choice_cs_judge`(`:182076`、`:185658`、`:187288`)。S10 的做法有先例。

## a1 留痕要碰的點設計沒列全,內部標記漏濾會洩到 JSON
severity: minor
blocking: 否 實作時照 `single_runs` 逐點抄就會發現,設計方向對,不用重審。
- spec 段落:範圍 3 的留痕那一條
引句:「每處壞法的 choice-kill 事件多一格整數 `reused_builds`,數這處壞法有幾次是沿用建置跑出判定的」
- 既有做法在哪:`res["_ran_solo"]` 在 `/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:35148` 設。on_row 的鍵在 `:35316`,累加在 `:99497`,事件參數在 `:98234`,白名單在 `:23200`,舊帳讀回補 0 在 `:23349`。`:35220` 的元組負責把底線開頭的內部標記濾出 `--json` 輸出。
- 這份設計哪裡不一樣:只說「照同一種做法」,沒點名要新增的內部標記要加進 `:35220` 那串元組。依據來源表也沒列出白名單與舊帳讀回兩處。
- 建議:在範圍 3 列出這幾處。內部標記命名照底線開頭慣例,並加進 `:35220` 的濾除元組,不要改成沒有底線的鍵。S11 可順手加一條 `--json` 輸出不含這個標記的斷言。

## a2 新開關的預設與沒傳的呼叫端沒寫
severity: minor
blocking: 否 只是預設值要講清楚,不影響架構。
- spec 段落:範圍 2 的關閉寫法那一條
引句:「在 `_choice_kill_body` 讀合併快篩開關的同一處讀一次,當參數往下傳到 `cmd_guard_kill` 再交給 `_ChoiceCsRun`」
- 既有做法在哪:`cmd_guard_kill` 的選用參數都是「不傳時行為與輸出完全不變」(`/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:34842` 起的 docstring)。`choice_run=True` 另有一個呼叫端(`:95059`,人裁殺傷力那一處),不是 choice-kill。
- 這份設計哪裡不一樣:沒說新參數的預設,以及人裁那一處是否沿用。S8 只說「沒開選擇點的 C# 跑法」不帶旗標,沒覆蓋「開了選擇點但不是 choice-kill」的人裁路徑。
- 建議:寫明預設是關(不傳等於不沿用),只有 `_ChoiceKillRun` 傳開。這樣人裁那一處不用改,也不會因為沿用而變行為。

## a3 沿用失敗而要停下時的訊號形狀要寫清楚
severity: minor
blocking: 否 既有 `m_cut` 慣例可照用,不是引入第二種做法。
- spec 段落:範圍 3,沿用的那一次跑完之後
引句:「有人要求停下(`should_stop` 回真);剩下的總時限已經用完(小於等於 0)。」
- 既有做法在哪:`/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:35115` 的 `_choice_cs_mut_timeout` 回 `(上限, 是否被期限壓小)`。`:35128` 的 `if m_to and m_cut:` 接著叫 `_choice_cs_halt`。
- 這份設計哪裡不一樣:「沒逾時但要停」目前沒有對應的回傳。實作必須在 `cr.run` 的新入口回一個額外旗標,或在 `_ChoiceCsRun` 上留一個「該停」的屬性,供迴圈在還原之後接去 `_choice_cs_halt`。設計沒說用哪一種。
- 建議:寫明用「入口多回一個旗標,迴圈在 `:35128` 旁邊另加一條判斷」的形狀,跟 `m_cut` 並列。不要用把 `m_to` 偽裝成真的方式,否則會誤記逾時的弱證據。
