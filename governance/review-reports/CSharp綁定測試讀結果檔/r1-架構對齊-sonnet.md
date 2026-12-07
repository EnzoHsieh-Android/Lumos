severity: major

## 四問

**1. 分層與依賴方向:大致對齊,有一處結構拆成三處。**
- 對齊的部分:讀結果檔接在既有閘裡,沒有另開路。
  - 跑測試仍走 `_run_bound_tests` 的 `_one`,證據判定仍走 `_ran_evidence_check`,是否跳過冒煙測試仍由 `_bound_tests_check` 靠 `_RAN_EVIDENCE` 那一列在不在決定,記帳仍走 `_bound_tests_log`。
  - 對照:`scripts/lumos:78732`、`scripts/lumos:78770`(`_ran_evidence_check` 的呼叫點)、`scripts/lumos:79100-79125`(冒煙層與 `unfilterable` 記帳)、`scripts/lumos:78232`。
  - `_bound_tests_log` 加 `extra=None`、逐鍵寫頂層,跟 `_gate_event_build` 的 `extra` 用 `ev.update(extra)` 的語意一致(`scripts/lumos:1595` 起)。
  - 殘骸清理呼叫既有 `_isolated_worktree_sweep`、不擴 `_lint_new_clean_stale`,跟 `scripts/lumos:86568` 的 `_isolated_worktree_sweep(rr, "lumos-ckshard-")` 同形。
- 不對齊的部分:證據判定拆成三處。
  - 命中判法在 `_ran_evidence_check`(借 `_choice_cs_bound_hit`)。
  - 原因碼在 `_one` 之後的「分配結果時」另判(見 F2)。
  - 說明文字在 `_bound_tests_check`(見 F4)。
  - 選擇點那批是同一份讀結果加一個說明函式:`_ChoiceCsRun.base_why` 呼叫 `_choice_cs_no_result`(l2b `cdd0f361d:scripts/lumos` 約 29780–29840)。
- ⚠ 主線的綁定測試閘要呼叫 `_choice_*` 這組選擇點專屬前綴的函式。
  - 專案已有先例:兄弟計劃的 test-guard 用 `_choice_binary_changed`。
  - 這份沒打算改名或搬到共用處,我不硬判,交編排者。

**2. 命名與格式:大致對齊,有兩處小偏差。**
- 對齊的部分:
  - 測試名 `t_bound_tests_cs_*` 跟鄰居 `t_bound_tests_*`(`scripts/test_lumos.py:12978`、`:69941`)同形。
  - 常數名 `_BOUND_CS_RESULT_PREFIX` 跟 `_FIX_CHECK_PREFIX`(`scripts/lumos:24233`)同形。
  - `secs`、`calc_secs`、`secs_kind` 本來就寫頂層,新欄位寫頂層是對的。
- 不對齊:旗標名跟選擇點那邊不同(見 F3)。
- 不對齊:提醒文字重用有措辭落差(見 F4)。
- ⚠ 頂層欄位 `reasons` 在別處已用過。
  - 例:`scripts/lumos:19544` 的 `ck` 記錄裡 `reasons` 是清單,這份的 `reasons` 是計數字典。
  - 兩者是不同的 gate,專案沒有統一欄名的先例,交編排者。
- `lang`、`root` 在帳事件裡沒有既有欄名可對(`scripts/lumos` 搜不到頂層 `lang`),不判。

**3. 第二種做法:有一處 major,兩處 minor。**
- 範圍 1 同時寫了兩種跑法(見 F1)。
- 原因碼與 `no-reader` 前置檢查,是平行於 `_choice_cs_no_result` 和 `_choice_trx_read` 的第二套判斷(見 F2)。
- 沒結果的說明文字在綁定測試路徑另加幾句(見 F4)。

**4. 落點:有一處 minor。**
- `lands_in` 只有 `Systems/bound-tests-gate`,節點約 186 行、掛 18 條以上 KEY,現況是推送與 CI 的總閘(`bound-tests-gate.md` 的 `responsibility` 欄)。
- 放這裡本身合理,因為 `_RAN_EVIDENCE`、dotnet 尾巴那三行 KEY 都在這。
- 漏的部分見 F5。

---

F1. 範圍 1 同時寫了「借 `_ChoiceCsRun.run`」和「自己建結果夾、自訂前綴、自帶 keep_re」兩套跑法
severity: major
blocking: 是 — 引入第二種做法,接手的人要在兩套之間猜
引句:「整套借選擇點那批的 `_ChoiceCsRun.run`」
- 同一條介面說明(snapshot 第 66 行)寫了互相打架的兩件事:
  - 一邊說整套借 `_ChoiceCsRun.run`。
  - 另一邊說 `_one` 自己建結果夾、`finally` 刪、前綴用新常數 `_BOUND_CS_RESULT_PREFIX`、`re` 鍵留給 `_ran_evidence_re` 當 `_kill_run` 的 `keep_re`。
- 兩邊在這幾點上不一樣:
  - `_ChoiceCsRun.run` 已經包好:`tempfile.mkdtemp(prefix="lumos-trx-", dir=self.scratch…)`、把 `run_env` 的 `None` 值填成結果夾、`_kill_run(..., keep_re=self.row["keep_re"], extra_env=env)`、`finally` 刪夾、逾時不讀結果(l2b `cdd0f361d:scripts/lumos` 約 29808–29822)。
  - 它的建構需要 `row, deadline, scratch, wt`:語言表那一列、期限、隔離工作樹的上層暫存夾、工作樹。綁定測試閘沒有這些。
  - 它的 `keep_re` 是語言表的 `\): error `(編譯錯誤行,`scripts/lumos:84297` 附近);綁定測試路徑要的是 `_ran_evidence_re` 的 `Passed:\s*[1-9]`。而 `Passed` 那條在新設計裡已「不再算證據」,等於留一條沒人讀的保尾巴樣式。
  - 結果夾前綴:選擇點用 `lumos-trx-`,放在隔離工作樹的上層夾,跟著工作樹一起收;本篇另訂 `_BOUND_CS_RESULT_PREFIX`,放系統暫存區,靠 `_isolated_worktree_sweep` 收。同一種「結果夾」會有兩個前綴、兩條收法。
- 〈審計修正紀錄〉③5 把這題升成 O1 交第一輪,但範圍 1 的正文兩種說法都還在,實作者看不出走哪條。
- 該對齊的做法:只留一種。
  - 要借,就把「結果夾建立、環境變數填入、`finally` 刪除」抽成綁定測試與選擇點共用的函式,不要重新寫一份。
  - 不借,就刪掉「借 `_ChoiceCsRun.run`」那句,並說明為什麼這裡要另寫。
- file: `scripts/lumos:29254`(`_kill_run`);l2b `cdd0f361d:scripts/lumos`(`_ChoiceCsRun.run` 約 29808–29822、`_CHOICE_LANGS` csharp 列約 84297)。

F2. 原因碼與 `no-reader` 另寫一套判斷
severity: minor
blocking: 否 — 結構上還在同一個閘裡,只是判斷散在兩處
引句:「是 int 才讀結果夾,再照下面的原因碼分 `no-trx` 等(S7)」
- 「結果有沒有、綁的那支有沒有被執行、碰到上限」這三件事,選擇點已經由 `_choice_cs_no_result` 與 `_choice_trx_limit_note` 判一次。
- 綁定測試路徑在 `_one` 之後又用 `no-reader`、`over-limit`、`no-trx`、`not-executed` 的優先序再判一次,條件重疊,日後兩邊可能分岔。
- 選擇點路徑對「讀取配套沒部署」不做前置檢查,`_choice_trx_read` 靜默回空(l2b `cdd0f361d:scripts/lumos` 約 29644–29646)。同一個缺件在兩條路徑上有兩種對待。
- 該對齊的做法:把原因分類做成從 `_choice_trx_read` 回傳值(`files`、`limits`、`ran`、`skipped`)算出的小函式,放在選擇點旁邊,兩邊共用。
- ⚠ 原因碼本身是新增資料,沒有既有做法可對,所以只判 minor。

F3. 「讀結果檔」旗標名跟選擇點語言表不一致
severity: minor
blocking: 否 — 命名不一致,結構是對的
引句:「鍵名 `reads_trx`(值 `True`;S2、S5 用同一個名字)」
- 選擇點語言表同一概念叫 `read_results`(l2b `cdd0f361d:scripts/lumos` 約 84297,`"read_results": True`)。
- 綁定測試證據表另叫 `reads_trx`。
- 兩個表不同,不算結構問題。但兩個名字同一個意思,接手的人要多查一次。
- file: `scripts/lumos:78385`(`_RAN_EVIDENCE` 其他鍵是 `re`、`measured`、`fix_hint`)。

F4. 說明文字在綁定測試路徑另加一套,並重用措辭是選擇點專屬的提醒
severity: minor
blocking: 否 — 文字層的重複,沒有多一條執行路徑
引句:「文字重用選擇點那批的 `_CHOICE_TREAT_NO_TESTS_HINT`,不另寫一套」
- `_CHOICE_TREAT_NO_TESTS_HINT` 的字是「…會讓基準變紅…」,講的是選擇點的「基準」。綁定測試閘沒有基準這個詞,S8 又要求印的文字就是這個常數。
- 〈實務隱患〉第 113、116 行在 `_bound_tests_check` 裡另加「容器或遠端」和「自帶 `--results-directory`」兩句。
  - `_CHOICE_NO_RESULT_HEAD` 已經列了 `--results-directory`(約 29569),會重複。
  - 「容器或遠端」只有綁定測試路徑有,選擇點那邊的人看不到。
- 該對齊的做法:一次改共用的常數,兩邊都吃;或把提醒改成不含「基準」的中性句。
- file: `scripts/lumos:79100`(寫死說明句所在);l2b `cdd0f361d:scripts/lumos` 約 29569、29578。

F5. `lands_in` 漏掉會被影響的家
severity: minor
blocking: 否 — 落點不全,不影響設計結構
引句:「`guard kill` 走 `_kill_run`、不經 `_run_bound_tests`,讀不到這份的結果檔」
- 本篇〈不做〉明寫:拿掉尾巴後,`guard kill` 在篩選選不到時基準結束碼是 0,會判成存活。這是 `Systems/guard-kill` 的行為變化,現況和 REVISIT 卻只寫進 `bound-tests-gate`。
- 本篇讓選擇點的 `_choice_trx_read`、`_choice_cs_bound_hit`、`_choice_cs_no_result`、`_CHOICE_TREAT_NO_TESTS_HINT` 多了一個消費者(主線的綁定測試閘)。兄弟計劃把選擇點那批的 C# 說明放在 `Systems/csharp規則包`,這邊沒提。
- 該對齊的做法:`lands_in` 補 `Systems/guard-kill`;`Systems/csharp規則包` 至少補一句「共用讀者的第二個消費者」。
- file: `docs/lumos-toolchain-knowledge/Systems/guard-kill.md`、`docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md`;兄弟計劃 `docs/lumos-toolchain-knowledge/Projects/CSharp測試比對_計劃.md:10-14`。

---

不對齊共 5 條,其中 major 1 條。

我沒建過 `/tmp/lumos-seat-work/CSharp綁定測試讀結果檔/架構對齊-sonnet`,但已照你給的字面指令跑過 `rm -rf`,沒有輸出。
