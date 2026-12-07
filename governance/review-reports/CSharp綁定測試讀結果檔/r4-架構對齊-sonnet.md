severity: minor

先講結論:第 3 版把「跑一次」收成共用的 `_cs_trx_run`、`TreatNoTestsAsError` 偵測收成一支共用判斷、「環境沒跑起來」併進 `_ENV_MISSING_WHYS`,方向都對。我沒有找到 major,但有 3 條 minor。

**1. 分層與依賴方向:對齊,另有一條 minor(見 F1)。**
- 跑測試、讀結果、判證據、記帳、說明文字,都留在綁定測試閘本來的那條路。路徑是 `_run_bound_tests` → `_bound_tests_check` → `_bound_tests_log`,規格閘、修正關卡走 `_spec_gate_judge_items`。沒有另開一條旁路(`scripts/lumos:78684`、`:79001`、`:78232`、`:16638`)。
- 讀結果檔和比對用的是選擇點那批的 `_choice_trx_read`、`_choice_cs_bound_hit`、`_choice_cs_no_result`(`scripts/lumos@cdd0f361d` 選擇點 l2b 版),跟選擇點同一套讀法。
- 原因碼走 `tails` 那種旁路字典(`reasons=None`),不改結果元組。這跟 `_spec_gate_judge_items` 既有做法(`:16638`)一致。
- 記帳加 `extra`,量長度用 `_gate_event_fit_drop` 的二分,量的是 `_append_governance_log` 實際寫的那一行。跟 `_gate_event_fit`(`:1935`、`:1959`)的政策和旗標命名 `<鍵>_truncated` 一致。

**2. 命名與格式:對齊。**
- `read_results` 這輪已不再新增到 `_RAN_EVIDENCE`。「走判定表」改只看語言表那一列(`profile` 對上、`run_env` 為真),跟 `_choice_run_row` 的判準一樣(`scripts/lumos@cdd0f361d:29581`)。
- 原因碼用 kebab-case,跟 `red-blocked`、`skipped-flag` 同風格(`:78232`)。回傳欄位 `hints`、`cs_reason_codes`、`non_cs_unproven` 用 snake_case,跟 `not_run`、`not_run_reason` 一致。
- `_BOUND_CS_RESULT_PREFIX` 跟 `_FIX_CHECK_PREFIX = "lumos-fixcheck-"` 同形(`:24233`)。
- 說明前綴標記 `結果檔:` 照 `_NAME_COLLISION_TAG`(`:78541`),`_spec_gate_verdict` 也是跟 `撞名:` 並排多認一支(`:16598`)。
- 提醒話術以「提醒:」開頭,接得上 `_cl_ok_forward_re`。
- ⚠ 鄰居沒有先例:事件裡出現 `cs_` 開頭的語言專屬欄位(`cs_items`、`cs_reasons`)和 `lang`。既有 `extra` 欄位都不分語言(`:15623`、`:15945` 一帶)。這不算不一致,只是日後 Kotlin 等語言要加同類欄位時沒有可抄的樣子。

**3. 第二種做法:大致只剩一套,有兩個小缺口。**
- **`_cs_trx_run`:**
  - 兩邊的差異是上層目錄、前綴、`started`、`read`、`read_nonzero`,確實都收成參數了。
  - 但 `keep_re` 沒收成參數(見 F2)。
  - 沒有另一份建夾、填環境變數、刪夾的程式碼。
- **`TreatNoTestsAsError`:**
  - 偵測只留一支判斷函式,選擇點那邊的子字串比對(`scripts/lumos@cdd0f361d:29859`)也改用它。
  - 兩個話術常數各自保留,理由(受眾不同、一個講「基準」)說得通,我不報。
- **`_ENV_MISSING_WHYS`:**
  - 「環境沒跑起來」的判斷仍只有 `_spec_gate_push_one` 那一處(`:17840`),集合只多兩句整句常數。
  - 不動 `_ENV_MISSING_EVIDENCE`,以免弄壞它的讀者取 `spec["re"]`(`:78360` 一帶)。
  - 注解寫「由 `_ENV_MISSING_EVIDENCE` 衍生」會變得不全面,實作時要順手改注解。
- **殘骸清理(⚠ 不報,交編排者):**
  - 既有做法是清理呼叫跟建夾放在同一處,例如 `lumos-ckshard-` 的清理在 `:86568`、建夾在 `:86583`,`_isolated_worktree` 的 `sweep_repo` 也是(`:29156`)。
  - 這份把 `_isolated_worktree_sweep` 放在 `_run_bound_tests` 開頭,建夾卻在共用的 `_cs_trx_run`。
  - 比對那份計劃又各自再呼叫一次。
  - 結構上沒有第二套機制,而且「這次有 C# 才清一次」是有意取捨,我不硬判。
- **新判定表:**
  - 原因碼表是新增,但沒有既有的同類表可對照(`_ENV_MISSING_EVIDENCE` 是以輸出樣式為鍵、形狀不同)。
  - 這個「一個函式同時產生判定、原因碼和說明」的形狀,跟 `_name_collision_reason` 回傳說明文字的做法同路。

**4. 落點:有 1 條 minor(F3)。**
- `Systems/bound-tests-gate` 186 行、`guard-kill` 197 行、`測試假綠形態` 668 行(沒寫負責範圍,但範圍 2 只動兩處)。這三篇跟範圍 2 的改動對得上。
- 規格閘 300 行、代碼審修正關卡 66 行,是這版剛補進 `lands_in` 的。

---

F1. 選列判準在這份裡有三處各寫一遍,沒有共用函式
severity: minor
blocking: 否 — 判準本身與 `_choice_run_row` 一致,結構沒有分叉,只是同一個條件散在多處、日後可能漂移
引句:「在 `_CHOICE_LANGS` 裡找 `profile` 欄等於這個平台 profile 名、而且 `run_env` 為真的那一列」
- 「語言表那一列怎麼取」這件事,既有的 `_choice_run_row` 已經有:迴圈比 `run_env` 與 `profile_name`,之後才接「專案有沒有明寫宣告」那一步。
- 這份不借它,自己再寫一次,而且要用到的地方不只一處:進工作迴圈前的 fail-closed 檢查、`results` 迴圈判走不走判定表、`_ran_evidence_check` 的防呆。
- 計劃只說「判準一致」,沒有指定一支共用的取列函式。
- 同一份計劃對「跑一次」和「偵測」都主張只留一套,這裡卻讓同一個條件在 4 處各寫一次(既有 1 處加新增 3 處)。
- 建議把 `_choice_run_row` 的迴圈拆出「只取列」那一半,四處共用。
- ⚠ 條件很小(3 行),判 minor;若編排者認為它也算第二種做法,可升級。
- file: `scripts/lumos@cdd0f361d:29581`(選擇點 l2b 版,在 `/Users/enzo/harness/lumos-csharp-l2b`)

F2. 宣稱「差異全部都是參數」,但 `keep_re` 兩邊其實不同,而且沒列在參數裡
severity: minor
blocking: 否 — 只是參數清單漏一項,結構上仍是一套,但不補的話實作者要在兩種寫法之間猜
引句:「選擇點那批的 `_ChoiceCsRun.run` 與綁定測試閘的 `_one` 兩邊的差異**全部都是參數**,沒有第二種做法」
- 選擇點那邊傳給 `_kill_run` 的是語言表那列的 `keep_re`(C# 那列是 `\): error `,保留編譯錯誤行)。
- 綁定測試閘這邊傳的是 `_ran_evidence_re` 回的 `Passed:\s*[1-9]`,在輸出太長要截斷時保住 dotnet 摘要行。
- 計劃列的參數只有語言表那列、前綴、上層目錄、`started`、`read`、`read_nonzero`,沒有 `keep_re`。
- 實作者只能二選一:
  - 讓 `_cs_trx_run` 讀語言表的 `keep_re`,綁定測試閘的截斷行為就變了。
  - 照〈跑法〉那段傳 `_ran_evidence_re`,選擇點的截斷行為就變了。
- 兩種都是計劃沒講的行為改變。建議把 `keep_re` 明列成第七個參數。
- file: `scripts/lumos@cdd0f361d:29791`(`_ChoiceCsRun.run`,傳 `self.row["keep_re"]`)、`scripts/lumos@cdd0f361d:84297`(C# 那列 `keep_re: r"\): error "`)、`scripts/lumos:78684`(`_one` 傳 `keep_re=keep`)

F3. `lands_in` 列了規格閘與代碼審修正關卡,但範圍 2 沒有任何一行說要寫什麼進去
severity: minor
blocking: 否 — 落點選對了,只是文件段落沒交代要落什麼,收工時容易漏寫
引句:「`lands_in` 補 `Systems/規格閘`(`_spec_gate_verdict`、推送前判逃逸的家)與 `Systems/代碼審修正關卡`」
- 範圍 2 的文件清單只提 `Systems/bound-tests-gate`、`測試假綠形態`、`guard-kill`,另有 `Verification/…`、`Projects/消費專案接入靜默失效_計劃`、`CHANGELOG.md`。
- 規格閘(`_spec_gate_verdict` 多認標記、推送前判逃逸併集合)和修正關卡(第 4、5 項的說明截字)沒有對應的寫回項。
- 判定表、新事件欄位(`cs_items`、`cs_reasons`)、`_cs_trx_run` 的家是哪一篇,範圍 2 也沒講。
- 規格閘那篇現有的 WHY 還在講 `_spec_gate_judge_items` 抽取的來歷(`Systems/規格閘.md:15`),照鐵則 5 該把這次新增補到那裡。
- 建議範圍 2 加一行,逐篇列出各寫什麼。
- file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:15`、`docs/lumos-toolchain-knowledge/Systems/代碼審修正關卡.md`

不對齊共 3 條,其中 major 0 條。

給編排者的子一範圍:沒有發現要交給子一的項目(`TEST_METHOD_RE` 與 `_cs_test_attr_pattern()` 在本篇用不到)。

暫存目錄 `/tmp/lumos-seat-work/CSharp綁定測試讀結果檔/架構對齊-sonnet` 已照指定的字面指令刪除。
