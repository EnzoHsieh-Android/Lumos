severity: major

先講結論：這份設計方向對，但有 5 個地方照字面做會判錯或講錯話（本機 `scripts/lumos` 與 `scripts/hooks/pre-push` 的行為都對照過）。5 個都改文字就能解，不用重做設計。

**1. 範圍 1：失敗摘錄是多行字串，低風險推送時只剩第一行**
severity: major
blocking: 是——照做會讓「講原因」在最常走的低風險放行路徑上失效。
引句:「判紅那一支的說明欄從 `rc=… 尾端 120 字` 改成 `rc=… ` 接這支的結果」
- 問題：`_kill_fail_excerpt` 用 `"\n".join(picked)` 組結果，是多行字串。這串直接進 `_run_bound_tests` 的 detail，再被 `_bound_tests_check` 接成 `"受波及合約的測試沒過:" + … {d}`。
- 低風險推送：紅燈時 `_cl_say_bound` 只印一次「受波及合約測試:{reason}」。`pre-push` 放行路徑用 `grep -E "$_cl_ok_forward_re"` 逐行轉印，第二行起（`No tests found…` 在這裡）不含關鍵字，會被丟掉。使用者看到的只剩 `rc=1 * What went wrong:`。
- 對照：`_choice_kill_reason` 用 `" ".join(excerpt.split())` 壓平，`_run_no_result_why` 用 ` ⏎ ` 接行。本計劃沒要求壓平。
- file: `scripts/hooks/pre-push:714`、`scripts/hooks/pre-push:36`、`scripts/lumos:92361`（現行 `tail[-120:].strip()`）、`scripts/lumos:92736`（`reason` 的 `{d}` 串接，約 92736 前後）。
- 同源問題：`_kill_fail_excerpt` 沒去 ANSI 色碼，而 `_kill_gradle_tests_hint` 有 `_SS_ANSI_RE.sub`。Gradle 色彩主控台下，`* What went wrong:` 行首被色碼夾住，`startswith` 認不到，會退回結尾 800 字。計劃沒要求共用函式先去色碼、過 `_kill_esc`。

**2. 範圍 2：「No tests found」改判弱證據後，原因欄仍不講這句**
severity: major
blocking: 是——規格閘、相依回歸、修正關卡第 4 項三處依然看不到真正原因。
引句:「`_run_no_result_why` 把改法那一句帶上」
- 問題：改法那句只有「任務不收 `--tests`」才有。「No tests found」那種沒有改法，`_run_no_result_why` 現況只取輸出最後 3 行（`rows`）。Gradle 的最後 3 行是 `BUILD FAILED in …` 之類，不含那句。S2 預期值表第二列也只寫「判 weak」，沒寫原因要含什麼。
- 修正關卡的截斷：計劃說「修正關卡把原因截 200 字」，但紅燈那條路實際是 `fail("tests-green", f"{m}:紅({str(detail)[:100]})")`，截 100 字。`rc=1 * What went wrong:` 加 `Execution failed for task ':feature:money:testDebugUnitTest'.` 已近 85 字，`> No tests found` 在第 100 字被切掉。
- 後果：規格閘判成弱證據後，使用者只看到「沒跑起來」加最後 3 行。
- file: `scripts/lumos:91791`、`scripts/lumos:29524`（修正關卡第 4 項呼叫端）、`scripts/lumos:17749`（`_spec_gate_judge_items`）。

**3. 範圍 2：新判斷放在語言分支之前，判法太寬會誤判真紅**
severity: major
blocking: 是——規格閘的紅燈證據會被誤翻成弱證據。
引句:「新判斷放在 C# 與 Python 兩個分支之前,不然那兩個分支先回值、輪不到它」
- 問題：計劃沒限定測試平台，也沒定義「那一行」是整行比對還是子字串，Python 與 C# 輸出也一視同仁。
- 具體輸入 1：Python profile 的真紅輸出裡，斷言差異或 captured stdout 印出這句。例如本計劃自己的 `t_run_no_result_gradle` 在先紅階段失敗時，失敗輸出會回顯測試資料裡的 Gradle 文字。照現況 `_run_no_result` 會正常走 `_ran_count`，新寫法卻先回真，規格閘把真紅判成弱證據。
- 具體輸入 2：多模組 Gradle 帶 `--continue`，A 模組有真失敗的測試（`… FAILED`），B 模組「No tests found」。輸出含兩者，整體被判成「一支都沒跑」。
- 修法方向：只對 Gradle 系 profile 判，或要求輸出裡沒有 `… FAILED` 測試行；並寫明整行比對。
- file: `scripts/lumos:91773`（`_run_no_result` 現況，前兩支分支先 return）、`scripts/lumos:17749`（`v == "red" and … in nores` 改判）。

**4. 範圍 6：「一支都沒跑」只對整個平台的表有錯成立，對單支錯誤是假話**
severity: major
blocking: 是——新寫的訊息會對單支測試的錯誤說謊，而「點名數量照實」與標題矛盾。
引句:「在證不出跑過的原因全部或部分是表有錯時,開頭換成自己的一句」
- 問題：`_MODULE_CMDS_REASON` 同時涵蓋四種錯誤：
  - 整平台的 `module_cmds_error`。
  - 同名測試一半表內一半表外。
  - 測試索引有資料夾列不出來。
  - 平台根取不到絕對路徑。
- 後三種只影響單支測試。具體輸入：android 平台表正常，只有一支測試同名跨表內外。那一支證不出，其他綁定正常跑綠。計劃的標題句「這個平台的綁定測試一支都沒跑」就是假話。
- 缺欄位：回傳的 `bt` 字典目前沒有帶 `_mc_why` 的計數。`cs_reason_codes` 與 `non_cs_unproven` 兩欄都不夠，計劃沒寫新欄位名，「點名幾支」沒有資料來源。
- 混合情形：`reason` 現在只取 `_bad[0]`，混合時用哪一條開頭沒定義。
- file: `scripts/lumos:92147`（`_module_cmd_items` 的四種錯誤）、`scripts/lumos:92739`（`_mc_why`）、`scripts/lumos:92951`（唯一出現「跑完回成功」的地方）、`scripts/lumos:106856`（`_cl_say_bound` 的「全綠其實一支都沒跑」另一句）。

**5. 範圍 7：漏了一條安靜放行的路 `whole-suite-deferred`**
severity: major
blocking: 是——驗收條款寫「合約測試閘沒真的跑，各印一行」，但這條沒覆蓋，低風險推送仍一個字不印。
引句:「跳過(`skipped`)與範圍算不出(`range-unavailable`)那張表沒有,新寫兩句」
- 問題：`_bound_tests_check` 的狀態有 `whole-suite-deferred`（低風險推送、測試指令沒 `{method}` 而不跑）。`_cl_say_bound` 只認 `unfilterable`、`green`、`red`、`no-config`，沒有 `whole-suite-deferred` 這支，所以完全靜默。計劃的列舉（五種零覆蓋加 `skipped` 與 `range-unavailable`）沒有它。
- 對照：`cmd_bound_tests` 單獨指令會印「提醒:…」，所以這條路是掛鉤那邊漏的。
- 輔助問題 1：`skipped` 的來源除了使用者旗標與環境變數，還有 `mech_only` 的 `reason: "只跑新增告警與表態兩道,合約測試沒跑"`。計劃的新句「這次跳過、帶使用者留痕說明」會把它講成使用者跳過。
- 輔助問題 2：「沒有釘住的測試」不是 `_BOUND_ZERO_REASONS` 的鍵。五種是 `no-vault`、`no-pins`、`no-contract`、`no-bound`、`diff-unavailable`，其中 `no-pins` 的語意是「沒有節點引用」。
- file: `scripts/lumos:106849`、`scripts/lumos:92628`（狀態清單與 `whole-suite-deferred` 回傳）、`scripts/lumos:105661`（`mech_only` 的 `skipped`）。

**6. 範圍 4：300 字上限和「每組都講」無法同時成立**
severity: minor
blocking: 否——實作者自己會取捨，不會做出壞系統。
引句:「從那個壞法的結果列依組(平台加模組)各取一段失敗摘錄,接成一串、受 `_CHOICE_REASON_MAX` 管」
- `_CHOICE_REASON_MAX` 是 300，帳上與終端都 `[:300]`。每組摘錄由 `* What went wrong:` 開頭，組標籤另占字。超過約 3 組，後面的組會被切掉，與「每個不綠的組各一段原因」矛盾。
- 沒定每組配額與標籤是否算在內。
- file: `scripts/lumos:98966`、`scripts/lumos:100029`。

**7. 範圍 1：摘錄長度上限沒寫數字，總量可到約 24KB**
severity: minor
blocking: 否——是輸出變吵，不是判錯。
引句:「輸入一次執行的完整輸出與平台根」
- 計劃只說「長度受上限管」。若取 `_KILL_EXCERPT_MAX` 的 800 字，同名測試對到 `_MODULE_CMDS_LIST_MAX`（5）個模組，單支 detail 約 4KB。`reason` 列前 6 支，約 24KB 進 `_cl_out` 與終端。
- 〈實務隱患〉第一條提到要上限，卻沒給數字與落點（每支、每項、整串）。
- file: `scripts/lumos:92361`、`scripts/lumos:92736`、`scripts/lumos:92085`。

**8. 範圍 3：沒寫明只能印在非 `--json` 分支**
severity: minor
blocking: 否——寫在非 JSON 分支就不會出事，但現在靠實作者自己想到。
引句:「`lumos guard kill` 的結果行判定是 abort 時,接著印那一列的失敗摘錄(用既有 `_kill_excerpt_show`)」
- `guard-kill` 有合約：`--json` 成功跑完（rc 0 或 1）時，stdout 恰一行 JSON。abort 屬於 rc 2，在範圍外；但 abort 與 killed 混跑時 rc 可能是 0 或 1，結果仍印 JSON。
- 摘錄只能放在 `else`（人讀輸出）那段，計劃沒寫。
- file: `scripts/lumos:35504`（`as_json` 分支）。

**固定席逐條判**
- `Systems/bound-tests-gate` 合約（紅、懸空、偽證據、`unfilterable` 一律 `blocked=True` rc1；沒綁、算不出不擋）：不影響。
  - 範圍 6 只改訊息與 `hard` 欄，`hard = not advisory` 與現行擋不擋條件（`bt["status"] in ("red","unfilterable") and not bound_advisory`）一致。
  - 範圍 7 只加輸出行，不改 `blocked`。
  - 風險：第 1 條的多行字串會讓低風險推送丟掉原因，不影響判定。
- `Systems/guard-kill` 兩條合約：
  - rc 優先序（`survived` rc1、`drifted/abort/error` rc2）不影響，範圍 3 只加輸出行。
  - `--json` 純度：只要摘錄限在非 JSON 分支就不影響，見第 8 條。
- `Systems/規格閘`、`Systems/pitfalls-code-loop`：節點沒有 `★INVARIANT★`，不適用合約判定。`規格閘` 的「新行為先紅」語意受第 3 條影響。

**實務隱患鏡頭**
- 併發：無。新旁路字典只在主執行緒 `_judge` 之後的迴圈寫入，與現有 `tails`、`noresult` 同寫法；同時跑只發生在 `_one` 取輸出階段。
- 效能（大輸出）：輸出上限 256KB（`_KILL_OUT_CAP`）。每支失敗測試各跑一次 `_kill_fail_excerpt`，整套跑共用同一份輸出時會重複掃同一份 256KB。量級是秒內，無問題；沒做的是依去重鍵快取，改不改都不影響正確性。
- 效能（長摘錄）：見第 7 條。
- 資源與回滾：新欄位是附加的，revert 即可。`hard` 欄改值會改週報硬擋計數，計劃〈實務隱患〉已點名。無新問題。
- 金流、對外送出、不可逆三類排除理由成立：只改輸出文字與帳上附加欄位，不付款、不外呼、不刪檔。

**各節已讀**：〈為什麼〉、PRIOR-ART、用詞、需求原話、不做、依據來源、回退都已讀、無 finding。引用目標（四篇問題單、`Projects/模組種類看旁證與任務不收篩選要講_計劃`、`Projects/CSharp誠實層_沒檢查要講_計劃`、`Verification/選擇點與人裁依模組換指令實驗專案實跑`）在 repo 都存在。

總結:最高等級 major,blocking 5 條。
