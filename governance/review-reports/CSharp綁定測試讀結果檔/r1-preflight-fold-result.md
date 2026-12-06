# r1 前掃折入結果(改稿代理交回原文)

計劃改好了，交回前自查全部通過，spec-gate rc0。O1 那句「整套借選擇點那批的 `_ChoiceCsRun.run`」原文沒動，全文只出現 1 次。檔案沒 add、沒 commit，也沒用暫存夾。

**交回前自查**
- `lint`：0 問題。
- `spec-gate`：rc0。風險判「高」，因為守衛面沒有「已排除」行，這是本篇本來的性質。7 條測試綁定標成懸空，因為那些測試要等實作時才寫，前掃之前就是這樣。相依回歸 `t_bound_tests_gate` 跑綠。
- `refcheck`：引到的 3 個路徑都在，0 missing。
- `prose-lint`：沒掃到模糊措辭。
- 全文搜 `_LINT_WT_REG`、`extra.reasons`、`strict_utf8`：0 處，〈審計修正紀錄〉裡也沒留，改用文字描述。

**存在類（直接修）**
- ①3：旗標定名 `reads_trx`（值 `True`），寫進範圍 1 介面、S2 條款與預期值表、S5 條款。
- ①6：`extra` 的鍵逐個寫進頂層，跟 `secs` 一樣。範圍 1、S5、預期值表、〈到期重看〉、RETIRE-IF、〈回退〉都改成頂層 `reasons`。
- ②2：摘要改成「七、十二、十三、十七、十八」。
- ②3：工作編號改成十、十三、十七，加上前稿三十八，並註明三十六只是舉例。卷證只列 `evidence/w17/`。全文核對過，只引到這幾件。
- ③2：〈回退〉第 2 項補上拿掉 `_BOUND_CS_RESULT_PREFIX` 和 `_run_bound_tests` 開頭那一處清理呼叫。順手補了結果元組第 7 欄和頂層三欄。
- ③4：讀者清單（範圍 1 和〈現況〉那列）補上修正關卡 `cmd_loop_fix_check`，它在隔離工作樹裡跑。也補上 `_ran_count`：我開檔核對過，它只讀 `count_re`，C# 那列沒有這個鍵，不受影響。
- ②7：兩個網址都改成 `en-us/dotnet/core/tools/...`。

**語意類（改前 → 改後）**
- **①1**
  - 改前：配套載不到時 `_choice_trx_read` 回空，記 `no-reader`。但回空的結果跟沒結果檔一樣，分不出來。
  - 改後：先看 `getattr(_secev_tq(), "JUNIT_MAX_DEPTH", None)` 是不是 int。不是才記 `no-reader`，而且不讀結果夾；是才讀結果夾。S7 條款和預期值表照這個寫。
- **①2**
  - 改前：原因碼怎麼產生、怎麼傳、誰先、怎麼數都沒寫。
  - 改後：介面那段新增「原因碼」一條。在 `_one` 讀完結果後產生；`(node, plat, method, verdict, detail, secs)` 最後加第 7 欄 `reason`；優先序 `no-reader` > `over-limit` > `no-trx` > `not-executed`；按綁定條數計數。
- **①4**
  - 改前：〈現況〉讀 C# 結果檔那列提到嚴格解碼欄位。
  - 改後：刪掉那句。
- **①5**
  - 改前：「新測試平台的專案去重達 2 個」「同專案連續 4 次推送」，帳上量不到。
  - 改後：事件帶頂層 `root`。條件改成「帶 `no-trx` 的事件依 `root` 去重達 2 個，且人工確認是新測試平台」，以及「同一 `root` 在 4 個不同日期都有 `no-trx` 事件」。
- **②1**
  - 改前：結果夾登記進 lint 收尾登記，SIGTERM 時由它刪。
  - 改後：正常結束、逾時、例外都在 `finally` 刪；SIGTERM 或 SIGKILL 留下的，由一天後的 `_isolated_worktree_sweep` 收。S6 條款和預期值表改成「中斷留下的殘骸，一天後由下一次清理收掉」。
- **②4**
  - 改前：「已排除」三條沿用比對計劃的「新增的比對…只讀 git 物件」。
  - 改後：改成本篇自己的事實：不比對、不讀 git 物件，新增的是讀結果檔和寫自己的結果夾；SIGTERM 那句照 ②1。
- **③1**
  - 改前：`_ran_evidence_check` 收結果夾路徑。
  - 改後：收已解析的結果（`_choice_trx_read` 的回傳）。`_one` 在刪夾前讀一次，`results` 迴圈不再讀檔。S6 改成可驗的斷言：`_choice_trx_read` 呼叫次數等於不重複的 `(root, cmd)` 數。
- **③3**
  - 改前：只在 `code-loop check` 的綁定測試路徑清一次。
  - 改後：在 `_run_bound_tests` 開頭清，而且這次有 C# 綁定要跑才清，三條路徑都經過這裡；`mech_only`、`--skip` 不清，殘骸等下次有跑時收。〈審計修正紀錄〉開審前排乾那段補了一句註明位置改了，〈原計劃條款對照〉S6 的註也跟著改。
- **④1**
  - 改前：容器或遠端、自帶 `--results-directory` 兩條都寫「說明文字點名或叫人拿掉」。
  - 改後：寫明 `_CHOICE_NO_RESULT_HEAD` 沒有「容器或遠端」，對 `--results-directory` 也只列為可能原因。這兩句是本篇在 `_choice_cs_no_result` 的文字之外另加的，加在 `_bound_tests_check` 裡 C# 列的結果檔版說明。
- **④2**
  - 改前：〈現況〉和範圍 1 只寫了 `run_env` 的兩個變數。
  - 改後：五個都寫出來。〈實務隱患〉新增「建置變慢可能先撞逾時」一條，處理方式是五個照帶、逾時照既有判法記沒跑完。
- **④3**：PRIOR-ART、範圍 1、S8 條款和預期值表都寫明重用 `_CHOICE_TREAT_NO_TESTS_HINT`，〈落地順序〉依賴項也補上它。
- **④4**：〈不做〉`guard kill` 那條補上受影響範圍：只有用內建骨架、或照 S2 拿掉尾巴的專案；自訂指令還帶尾巴的不受影響。

**預期值表**
- 新增 2 列：
  - S5：只有一份 9MB 的單檔，沒有別的結果檔 → `over-limit` 計 1、`no-trx` 是 0（規格要的那列）。
  - S5：兩條綁定共用同一次跑、結果夾空的 → `no-trx` 計 2。這列是我加的，用來驗證按綁定條數計數。
- 改了 6 列：
  - S2：加上 `reads_trx: True`。
  - S5 原來那列：欄位改頂層，並驗證沒有 `extra` 這一欄。
  - S6 兩列：第一列拿掉 SIGTERM，改成數呼叫次數；第二列改成 `_run_bound_tests` 開頭清，沒有 C# 綁定時不呼叫。
  - S7：判定改看 `JUNIT_MAX_DEPTH`，而且不讀結果夾。
  - S8：提醒文字是 `_CHOICE_TREAT_NO_TESTS_HINT`。

**照程式做不到或與規格有出入的地方**
- **①5 的 `root`**：主線 `_bound_tests_check` 每次檢查只記一筆 `unfilterable`，一筆裡可能有好幾個 C# 平台根。所以我把 `root` 寫成「有多個平台根時是排好序的清單，量的時候逐個攤開」。規格只寫了單值。
- **④2 的 180 秒**：沒有對應的常數，它是 `_run_bound_tests` 裡環境變數 `LUMOS_TEST_TIMEOUT` 的預設值，我照這樣寫。600 秒是常數 `_BOUND_TESTS_WHOLE_SUITE_TIMEOUT`。
- 規格和前掃報告沒有衝突。

**其他**
- frontmatter 的 `updated` 用 `lumos set` 改成 2026-12-07。
- 工作樹裡 `docs/.canary-log.jsonl`、`docs/.governance-log.jsonl` 在我開工前就是已修改狀態，我沒去碰。

**統計**：計劃 256 行，條款 9 條（S1–S9），預期值表 15 列。

改的檔：`/Users/enzo/harness/lumos-csharp-l3/docs/lumos-toolchain-knowledge/Projects/CSharp綁定測試讀結果檔_計劃.md`
