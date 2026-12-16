severity: major

以下查證都對照 `/Users/enzo/harness/lumos-toolchain-module-cmds/scripts/lumos`。

先答你列的(1)、(2)、(4)裡查得乾淨的部分,下面各 finding 才是有問題的。

- **`.kill-log.jsonl` 的 `module` 欄,舊版讀不會崩。** `_backing_kill_rows` 只檢查 `test`、`platform`、`verdict`、`head_sha`、`recipe_id`、`weak` 這幾個欄位的型別。doctor 的治理帳載入也只用 `d.get(...)` 取欄位。多一欄沒有影響。
- **新版讀舊帳本列沒有 `module` 欄,不會崩。** 讀者都只用 `platform` 加 `test` 比對。判錯的風險見 F5。
- **治理帳的 gate=bound-tests 不存說明文字。** `_bound_tests_log` 只寫 `"N 綠"` 或 `"N 紅/M"` 加節點清單,「模組 core/money」這類句子不會被存下來再被別的程式解析。這也讓 RETIRE-IF 沒東西可量(F6)。
- **過濾探針快取不會讓舊版出事。** 快取鍵是 `realpath(root)|run_cmd|schema`,舊版不會查到模組指令的鍵。殘留檔 14 天後過期,無害,回退節沒提。
- **「舊版忽略 `module_cmds`」這句成立。** `load_platforms` 與 `_apply_test_overrides` 只讀固定幾個鍵,沒有鍵名檢查。我也沒找到會對不認得的鍵報錯的設定讀取程式。`lumos init` 只在沒有設定檔時寫骨架。
- **skill 文字不用擔心。** `~/.claude/skills/lumos-project-notes` 是指向 repo 的 symlink,revert 後自動跟著回去。

## F1 只寫表不寫 `run_cmd` 的設定,退版後合約測試閘靜默放行
severity: major
blocking: 是——退版後閘變成沒跑卻放行,而〈回退〉節說的是另一種結果。
- **位置:** 〈設定與載入〉、〈合約測試閘〉、〈回退〉。
- **問題:**
  - spec 允許只寫表、不寫 `run_cmd`。
  - 〈回退〉節卻只講「回到別模組的測試找不到」,那是 `run_cmd` 指向別的模組時才會有的結果。
  - 舊版 `_run_bound_tests` 遇到沒有 `run_cmd` 的平台,記成 `no-cmd` 並 `continue`。
  - `_bound_tests_check` 把 `no-cmd` 算進 `_not_run`,結果仍是 green,只在輸出附一句「另有 N 支沒跑」。
  - 所以舊版對這種專案不判紅。合約測試閘整道沒跑,推送照放行。
  - 規格閘開跑前也會因 `"{method}" not in ""` 而整批略過。
  - 唯一會擋的是修正關卡(`fail("bound-tests", "有平台沒設 run_cmd…")`)。
- **重現:** 設定 `platforms.android` 只有 `module_cmds`、沒有 `run_cmd`,退版後推一個碰到合約的改動,閘回 green、`ran=0`。
- **佐證:** bound-tests-gate 節點的 INVARIANT 本來就寫「沒 run_cmd … 不擋」,和上面的程式行為一致。
- **要補的:** 〈回退〉必須列出這個情形,並說退版前要先把 `run_cmd` 補回。
- 引句:「設定裡留著的 `module_cmds` 會被舊版忽略(舊版對不認得的鍵不報錯)」
- 引句:「平台只寫了表、沒寫 `run_cmd` 而測試落在沒列的模組時」
- file: `scripts/lumos:87706-87711`(`_run_bound_tests` 的 `no-cmd` 分支)。
- file: `scripts/lumos:88103-88112`(`_nocmd`/`_not_run`)。
- file: `scripts/lumos:88171-88175`(`_bound_tests_check` 回 green 並帶 `not_run`)。
- file: `scripts/lumos:17261`(`_spec_gate_runnable`)。

## F2 規格閘留痕在退版後被舊版重跑:紅燈擋推送並寫出假逃逸紀錄
severity: major
blocking: 是——進行中計劃的分支被卡住,而且重寫留痕要走特別步驟,〈回退〉沒講。
- **位置:** 〈範圍 3〉〈範圍 4〉〈回退〉。
- **問題:**
  - 新版在規格閘跑出的 `spec-gate-record` 是寫進版控治理帳的,內含 `tests`(「平台:名字」)。
  - 推送前 `_spec_gate_push_one` 會讀這份留痕,再經 `_spec_gate_judge_items` → `_run_bound_tests` 逐支重跑。
  - 退版後,落在表內模組的測試改用平台的 `run_cmd` 跑。
  - Gradle 回 `No tests found`,結果判 weak 或 red,`reds` 非空且 `real` 為真。
  - 於是推送被擋,同時 `_auto_escape(... "major" ... source="spec-gate-push")` 在逃逸帳寫一筆「推送閘擋下」的 major 紀錄。
- **為什麼收拾不易:**
  - 「重跑 `lumos spec-gate`」只有在實作還沒綠時才會寫新留痕。
  - 實作已綠的計劃要走「換空殼」的補法,或改成 `plan_risk: high`。
  - 逃逸帳寫過就留著,只能事後撤回。
- **要補的:** 〈回退〉要列出這條,並說退版前要先處理進行中、留痕含模組測試的計劃。
- 引句:「規格閘是計劃寫完時跑條款綁的測試看紅綠」
- file: `scripts/lumos:16410-16436`(`_spec_gate_record` 寫入版控治理帳)。
- file: `scripts/lumos:18475-18505`(`_spec_gate_push_one` 重跑留痕、`_auto_escape`)。
- file: `scripts/lumos:17289`(`_spec_gate_judge_items`)。
- 其他入口同族掃過:修正關卡 `cmd_loop_fix_check` 會對紀錄裡的測試重跑,舊版同樣判紅。

## F3 殺傷力帳本的 `module` 欄不是從同一份結果列自動帶出
severity: minor
blocking: 否——實作時 S5 的測試會抓到,不會讓退版出事。
- **位置:** 〈一般殺傷力驗證〉結果列段。
- **問題:**
  - spec 說帳本與 `--json` 都從同一份結果列產生,所以兩處一致。
  - `--json` 的確是「結果列去掉內部欄位後直接印」,新欄位會自動出現。
  - 帳本由 `_kill_log_rows` 寫,那裡是逐欄明列的 dict(`ts`、`node`、`commit`、`invariant`、`test`、`platform`、…),不會把 `res` 整個展開。
  - 不改 `_kill_log_rows`,`module` 就不會進帳本。
  - 範圍 5 沒把改 `_kill_log_rows` 列進去。
  - 這個函式是「欄位與順序不變」抽出來的,可能有欄位順序的釘子。
  - 〈回退〉的帳本分析和「無表的專案一個位元不變」都要以修好它為前提。
- 引句:「殺傷力帳本與 `--json` 輸出都是從同一份結果列產生」
- file: `scripts/lumos:32009-32028`(`_kill_log_rows`)。
- file: `scripts/lumos:31966-31967`(`--json` 以排除清單過濾)。

## F4 退版後新版寫的「殺掉」紀錄與已存背書仍被當有效,舊版無法重現,〈回退〉沒講
severity: minor
blocking: 否——紀錄在同一個 sha 上本來就是真的,最多是退版後重證不出來。
- **位置:** 〈回退〉第二條、〈範圍 5〉。
- **問題:** 讀舊紀錄來決定放不放行的入口,逐一看:
  - **`_contract_backing_one` / `_backing_valid_rows` / `_backing_kill_rows`:** 只比 `platform` 加 `test` 名,加上 `_codeloop_record_valid_ex` 判 sha 祖先與簿記豁免。
    - 帳本列的 `head_sha` 是消費專案的 HEAD,不是工具鏈的。工具鏈退版不會讓那個 sha「動了代碼」。
    - 所以新版寫下的 killed 列退版後仍是有效的 strong 佐證。
  - **已存進治理帳的 `backing: strong`:** 寫表態時就算好存進記錄。`_backing_warn` 和 `_lens_backing_note` 直接讀存下來的狀態,不重算,舊版同樣信。
  - **舊版重跑同一配方:** 平台指令找不到模組的測試,基準非綠,記 `abort`。`_backing_judge_groups` 只認「同組有 survived 就 none、至少一筆非弱 killed 就 strong」。`abort` 稀釋不了先前的 killed。
  - **`_kill_log_latest`:** 取每配方最新一筆,doctor P2 只列 survived。最新是 `abort` 時不會被提醒。
  - **`code-loop security-backing`:** 會把這些列複製進 `docs/.security-backing.jsonl`(進版控),退版後原樣留著。
- 結論:新版寫的綠在退版後原樣算數,舊版又沒辦法重現它。〈回退〉要寫明這一點,並說明消費專案程式碼一改動、sha 失效後就再也證不回來。
- 引句:「殺傷力帳本裡已經寫入、帶 `module` 欄的列:舊版讀帳本時多一欄不影響」
- file: `scripts/lumos:100054-100068`(`_backing_kill_rows`)。
- file: `scripts/lumos:99974-99999`(`_backing_valid_rows`)。
- file: `scripts/lumos:100014-100027`(`_backing_judge_groups`)。
- file: `scripts/lumos:30289-30301`(`_kill_log_latest`)。
- file: `scripts/lumos:12844-12846`(security-backing 讀 kill-log)。

## F5 新版對「同名測試落在多模組」拒背書,但已有的舊 killed 列仍替該名字背書
severity: minor
blocking: 否——背書只提醒、不擋;但自相矛盾。
- **位置:** 〈一般殺傷力驗證〉多項段落、〈依據來源〉。
- **問題:**
  - spec 為了「不拿不相干的測試替合約背書」,對同名測試落多模組的配方不跑、記錯誤。
  - 但算背書時只比平台加測試名,不比模組,也沒有任何欄位記下當時跑的是哪個模組的那一支。
  - 功能上線前的舊列(沒有 `module` 欄)是用平台指令所指模組的那一支跑出來的。
  - 這樣的 killed 列對同名的另一模組那一支同樣算強佐證。
  - 帳本列沒有 `module` 的舊資料,與不含 `module` 的比對規則,讓新語義管不到已存在的紀錄。
- **重現:** 例設定的 `zeroIsRejected` 在 app 模組先跑出 killed 列。上線後該配方被拒、記錯誤,但背書判斷仍回 strong,理由是 `matched` 只比 `platform` 與 `test`。
- 引句:「不替它挑一個跑:挑錯就是拿不相干的測試替合約背書」
- 引句:「表態算背書時比原平台名加測試名」
- file: `scripts/lumos:100040-100044`(`_contract_backing_one` 的 `matched`)。

## F6 RETIRE-IF 的度量在帳上量不到
severity: minor
blocking: 否——撤除條件寫了但沒有資料來源。
- **位置:** RETIRE-IF 與〈實務隱患〉不可逆。
- **問題:**
  - RETIRE-IF 要看「治理帳裡合約測試閘與殺傷力驗證的執行紀錄」有沒有一筆帶模組資料夾。
  - 但 gate=bound-tests 的帳事件只有 `kind`、`nodes`、`note="N 綠"/"N 紅/M"`、`secs`。
  - 殺傷力的紀錄在 `.kill-log.jsonl`,不是治理帳。
  - 範圍 3 沒新增任何會寫進治理帳的 `module` 欄位。
  - 這條回頭條件永遠查不出「有沒有人寫表」。
- 引句:「治理帳裡合約測試閘與殺傷力驗證的執行紀錄沒有一筆帶模組資料夾」
- file: `scripts/lumos:87043-87055`(`_bound_tests_log` 組的欄位)。

## F7 〈回退〉的「revert 實作提交」本身是高風險的代碼審提交,步驟漏了帳本提交與驗證紀錄
severity: minor
blocking: 否——說明不全。
- **位置:** 〈回退〉第一條與第三條。
- **問題:**
  - 專案規定過代碼審的功能有獨立的帳本提交(`chore(lumos): 記錄代碼審通過`),留痕綁版本。
  - revert 不會帶走這筆帳本提交,也不會帶走 S9 的驗證紀錄(用 `plan_refs` 連回本計劃)。
  - revert 動到 `scripts/lumos` 與測試總檔,本身要走推送前的閘、代碼審與測試簽章。
  - 它不是一步到位的緊急動作。
- 引句:「revert 實作提交:工具回到一平台一指令」
- 〈回退〉要補寫這幾步與預期耗時。

## F8 前半單獨上線的狀態沒寫清楚,也沒有期限或撤銷條件
severity: minor
blocking: 否——狀態不壞,但沒人負責收尾。
- **位置:** 〈不做〉第四條、REVISIT、〈回退〉。
- **問題:**
  - 前半上線、選擇點未動時,有表的專案會出現不一致:合約測試閘與一般殺傷力驗證認得模組,選擇點與人裁仍只用平台 `run_cmd`。
  - 同一個專案裡,同一支測試在閘上綠、在選擇點上跑不到。
  - 選擇點與人裁路徑裡有四處印的設定鍵提示還是 `run_cmd`。使用者照提示去改 `run_cmd`,又會把表繞過去。
  - S5 還特地釘了預期值,等於把這個過渡行為固定下來。
  - REVISIT 只追蹤「同名拒背書出現幾次」,沒有「後半幾時做、被否決怎麼辦」。
  - 〈回退〉也沒說「後半被否決」時要不要撤表。
- 引句:「選擇點在有表的專案上的行為跟現在一樣(只用平台的 `run_cmd`)」
- 引句:「回頭看有表的專案裡「同名測試在多個模組、殺傷力配方被拒」出現過幾次」

最嚴重 major;blocking 共 2 條(F1、F2)。
