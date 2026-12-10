severity: major

我用 Read/Grep 和唯讀 git 查了主線 `scripts/lumos`(l3)、選擇點那批 `cdd0f361d`(l2b)和三篇落點節點。結論:結構大致對齊,但有兩處是「第二種做法」。

**子一範圍:** 本輪沒有發現會動到 `TEST_METHOD_RE` 與 `_cs_test_attr_pattern()` 的問題。

## 四問

**1. 分層與依賴方向:大致對齊,沒有另開路。**
- 綁定測試仍走主線 `_run_bound_tests` 的 `_one`,經 `_kill_run(…, started=procs)` 和 `_BtProcs` 登記(`scripts/lumos:78684`、`78778`)。
- 判讀借選擇點那批的 `_choice_trx_read`、`_choice_cs_bound_hit`、`_choice_cs_no_result`,跟選擇點那批是同一套。
- 記帳用 `_bound_tests_log` 加 `extra=None`,逐鍵寫頂層。這跟 `_gate_event_build(…, extra=None)` 的 `ev.update(extra)` 同形(`scripts/lumos:1595`、`1618`)。
- 清殘骸沿用 `_isolated_worktree_sweep(repo, prefix)`(`scripts/lumos:29207`)加 `_FIX_CHECK_PREFIX` 那種具名前綴(`scripts/lumos:24233`),沒有擴 `_lint_new_clean_stale`,這點對。
- ⚠ 判 C# 繞過 `_ran_evidence_check` 直接叫 `_bound_cs_judge`,又在 `_ran_evidence_check` 留一個不會被走到的防呆分支。現在它的唯一呼叫端是 `scripts/lumos:78778`,所以那個分支只有測試走得到。專案裡沒有可對照的既有做法,我不硬判。
- 本問沒有編號的不對齊。「跑一次」另開一套在第 3 問的 F1 一併列。

**2. 命名與格式:大致對齊,有三處小分歧(F3、F4、F5)。**
- 對齊的有:
  - 事件欄位 `lang`、`cs_items`、`cs_reasons` 用 snake_case,同 `calc_secs`、`secs_kind`。
  - 原因碼用 kebab-case,同 `red-blocked`、`skipped-flag`。
  - 前綴常數 `_BOUND_CS_*` 同 `_BOUND_ZERO_REASONS` 的 `_BOUND_` 系列。
  - 標記 `結果檔:` 照 `_NAME_COLLISION_TAG = "撞名:"`,並在 `_spec_gate_verdict` 旁邊多認一支(`scripts/lumos:16598`、`78541`)。
  - 提醒行以「提醒:」開頭,配合 `_cl_ok_forward_re`。
  - 旗標 `read_results` 跟 `_CHOICE_LANGS` 同名(`cdd0f361d:scripts/lumos:84246` 起的表,kotlin 那列是 `False`)。
- 分歧:清單截斷、提醒承載欄位、`TreatNoTestsAsError` 提醒的偵測規則,見 F3 到 F5。

**3. 第二種做法:有兩處(F1、F2),另有 F7 是同一事實兩個來源。**
- 判定表、`_spec_gate_verdict` 前綴標記、「提醒:」行的格式,都是鄰居既有做法,不算第二套。
- 選擇點那批另有一套「跑一次」,本篇自己再寫一套,這是兩套,見 F1。
- 推送前判「環境沒跑起來」的位置,見 F2。

**4. 落點:大致合理,漏兩篇(F6)。**
- 三篇的大小與負責範圍:
  - `Systems/bound-tests-gate`:54KB,about_code 是 `.github/workflows/ci.yml`、`scripts/hooks/pre-push`、`scripts/lumos`。它是 `_RAN_EVIDENCE` 與 `_run_bound_tests` 的家,放對。
  - `Systems/guard-kill`:81KB,about_code 是 `scripts/lumos`。只補選擇點那批 WHY 行的一句,放對。
  - `Systems/測試假綠形態`:75KB,about_code 是 `scripts/test_lumos.py`,沒寫負責範圍。只把兩處改成指回 bound-tests-gate,可以。
- 漏的是 `Systems/規格閘`(160KB,about_code 是 `scripts/lumos`)和 `Systems/代碼審修正關卡`。

## 不對齊的項目

F1. 跑 C# 測試、建結果夾、填環境變數、讀結果、刪夾,在選擇點那批之外又寫了一套
severity: major
blocking: 是 — 同一個「建結果夾、照 `run_env` 填環境變數、跑、讀、刪」有兩份實作,接手的人要猜該改哪份
引句:「把「建夾、填環境變數、讀、刪」抽成兩邊共用的函式是給選擇點那批的建議,本篇不做」
- 選擇點那批 `_ChoiceCsRun.run` 做的事,跟本篇 `_one` 要做的逐項相同:
  - `mkdtemp`;
  - 用 `{k: (d if v is None else v) for k, v in row["run_env"].items()}` 填環境變數;
  - `_kill_run(…, extra_env=env)`;
  - `_choice_trx_read`;
  - `finally` 做 `rmtree(…, ignore_errors=True)`。
- 計劃的分工理由站不住。
  - 理由一是「不改選擇點那批的函式(那批還沒合進主線,改它要重審)」。但〈落地順序〉要求選擇點那批先合進主線、本篇才開工,所以實作時這個理由已經不成立。
  - 理由二是生命週期不同,這個站得住:結果夾放的位置(隔離工作樹上層或系統暫存區)、前綴、`started`、逾時與非 0 時讀不讀,確實不同。但這些都是參數,不必整支重寫。
  - 借整個 `_ChoiceCsRun` 確實不對,它要 `deadline`、`wt`。需要的是模組層級的小函式,兩邊各傳自己的參數。
- 如果編排者堅持不抽,至少要把理由改成「參數差異」,不能用「還沒合併」。
- 佐證:
  - `cdd0f361d:scripts/lumos:29791`(`_ChoiceCsRun`,`run` 在 29791 之後幾行);
  - `scripts/lumos:78727`、`78778`(主線 `_run_bound_tests` 的 `_one` 與 results 迴圈)。

F2. 「環境沒跑起來就不記逃逸」多了第二個判斷處
severity: major
blocking: 是 — 哪些說明句算環境問題,既有集合在一處,本篇又在推送前呼叫端另認兩句,接手的人得找兩處
引句:「推送前那處的判斷多認這兩句;不把它們塞進 `_ENV_MISSING_EVIDENCE` 那張表」
- 既有做法:`_ENV_MISSING_WHYS` 是 `frozenset(spec["why"] …)`,推送前用 `why not in _ENV_MISSING_WHYS` 判(`scripts/lumos:17840`、`78375`)。
- 計劃擔心的「形狀不同」是 `_ENV_MISSING_EVIDENCE` 那張表(鍵是測試格式、存輸出樣式)。判逃逸用的 `_ENV_MISSING_WHYS` 只是一組字串,把兩句 C# 常數併進去就行,例如 `frozenset(…) | {…}`。
- 這樣不必動呼叫端,也不會有兩處判「環境問題」。
- 佐證:`scripts/lumos:17840`、`78375`;`docs/lumos-toolchain-knowledge/Systems/規格閘.md:54`(那條 WHY 就是在講這個集合)。

F3. 事件裡清單的截斷方式跟既有的不一樣
severity: minor
blocking: 否 — 同概念、不同旗標名與單位,結構是對的
引句:「最多 50 條(照結果順序取前 50),超過時另帶 `cs_items_total` 記總條數」
- 既有做法是 `_gate_event_fit`:整行超過 4096 位元組就二分丟尾端,並記 `<鍵>_truncated`(`scripts/lumos:1931` 起、`1955`)。
- 本篇是「50 條 + `_total`」。
- ⚠ `_bound_tests_log` 目前直接走 `_append_governance_log`、沒經 `_gate_event_build`,所以不能直接套 `_gate_event_fit`。我只判命名與單位不一致,是否改走它交編排者裁。
- 另外一條 `cs_items` 約 100 位元組,50 條會超過 4096 的政策值。

F4. 「提醒」多開了一個承載欄位
severity: minor
blocking: 否 — 同函式已有帶提醒的回傳欄位,新增 `hints` 是平行的第二個,但結構(回傳欄位、呼叫端印)一致
引句:「`_bound_tests_check` 的回傳字典多一個 `hints` 清單帶這一行」
- 既有做法:`_bound_tests_check` 用 `not_run`、`not_run_reason`,`cmd_bound_tests` 印成「提醒:受波及合約測試另有 N 支沒跑——…」(`scripts/lumos:79074-79083`、`79125`、`79234`)。
- 本篇另加 `hints`、`cs_reason_codes`、`non_cs_unproven` 三個欄位,各呼叫端各印一遍。

F5. `TreatNoTestsAsError` 提醒:兩個常數、兩套偵測規則
severity: minor
blocking: 否 — 話術因受眾不同而分開合理,但偵測規則不一致
引句:「消費專案自訂的 C# 測試指令含 `TreatNoTestsAsError` 而且值是 true 時」
- 選擇點那批是 `"TreatNoTestsAsError" in str(run_cmd)` 子字串,配 `_CHOICE_TREAT_NO_TESTS_HINT`(`cdd0f361d:scripts/lumos:29860`、`29578`)。
- 本篇是 `=true` 加不分大小寫的規則,配另一個常數。
- 同一個詞兩套判法,`=false` 時選擇點那批會提醒、本篇不提醒。

F6. `lands_in` 漏掉實際被改到的家
severity: minor
blocking: 否 — 只是說明該寫進哪篇,不影響機制
引句:「`_spec_gate_verdict` 遇到 `unproven` 原本回固定句「弱證據:一支都沒跑到(匯入錯、檔名錯、環境缺?)」,把原因丟掉。」
- 本篇改 `_spec_gate_verdict`、推送前規格閘判逃逸、修正關卡第 4、5 項。
- 這些的家是 `Systems/規格閘`(about_code 是 `scripts/lumos`,內有 AGP 環境判定那條 WHY)與 `Systems/代碼審修正關卡`。
- 現在的 `lands_in` 只有 `bound-tests-gate`、`guard-kill`、`測試假綠形態`。

F7. 「這個 profile 讀結果檔」有兩個旗標來源,選列與 fail-closed 的判準也不同
severity: minor
blocking: 否 — 兩個表本來就各管各的,但同一事實要在兩處維護
引句:「`_RAN_EVIDENCE["csharp-xunit"]` 那一列保留(`_bound_tests_check` 靠它在不在決定跳不跳過濾冒煙測試),改成帶結果檔旗標」
- 同名旗標 `read_results` 同時存在於 `_RAN_EVIDENCE` 和 `_CHOICE_LANGS`。
- 選列用「`read_results` 為真」,fail-closed 卻看「沒有那一列或沒有 `run_env`」。
- 選擇點那批選列的判準是 `run_env` 為真加 profile(`cdd0f361d:scripts/lumos:29586`),不是 `read_results`。

不對齊共 7 條,其中 major 2 條

我只刪了自己那一層暫存目錄 `/tmp/lumos-seat-work/CSharp綁定測試讀結果檔/架構對齊-sonnet`。
