severity: major

附加段逐條判定:
- `bound-tests-gate` 的 ★INVARIANT★(證不出跑過一律擋、沒 run_cmd 不擋但記帳):不影響。表有錯判證不出,走既有的 unfilterable 路徑,高風險仍擋,低風險仍只提醒。
- `guard-kill` 的 rc 優先序:不影響。表有錯與同名多模組都記 error 列,沒有 survived 時照舊 rc2。
- `guard-kill` 的 `--json` 純度:不影響。警告走 stderr,結果列多的 `module`、`module_gap` 只是多帶的鍵。
- `lumos-cli-lifecycle` 的 re-inject 不變量:不影響,這份計劃不碰 sentinel 與 CLAUDE.md 注入。
- 其餘附加節點沒有合約行。

查證結果:焦點(2)(原因旁路 `module-cmds` 的拆分)照設計推一遍沒找到洞。`_cs_why` 只有 `_run_bound_tests` 一個寫入點、`_bound_tests_check` 一個消費點。拆出去之後,組原因句、`_non_cs`、`cs_reason_codes`、`non_cs_unproven`、`_bound_cs_event_extra` 都不會再把它當 C#。`_bound_cs_hints` 只看 C# profile,不受影響。規格閘兩條路不給 `reasons`,靠標記開頭認,也成立。

## F1 `module_gap` 到不了人裁:`result_out["rows"]` 的鍵名單被漏掉
severity: major
blocking: 是 照字面實作,空窗期提示在人裁那條路永遠不會出現,範圍 6 的主要目的落空。

- spec 段落:〈設定鍵的印法與空窗期提示〉的「人裁怎麼用它」與〈一般殺傷力驗證〉的「模組欄」。
- 問題:spec 只說「`--json` 的結果列會帶出這個欄位」,沒提 `result_out`。
  - 人裁(`_situation_rule_kill`)不讀 `results` 原列,讀的是 `cmd_guard_kill(..., result_out=out)` 回的 `out["rows"]`。
  - 那份 rows 是逐鍵手寫的字典,只有 `recipe_id`、`short`、`verdict`、`weak`、`detail`、`weak_why`、`log_recipe_id`、`fail_excerpt`、`compile_error`、`cs_why`、`timeout_s`,沒有 `module_gap`。
  - 字面實作是在 `abort` 列上加 `module_gap`。`--json` 列因為只剔除內部鍵名單,會帶出這個欄位。
  - 人裁拿到的 `r0` 沒有這一格,新的兩句常數永遠不觸發,人裁照舊印「篩選沒選到要改 run_cmd 或綁定名」,會把使用者推去改對的指令。
- 為什麼測試抓不到:預期值表 S6 的人裁那兩列(「人裁印訊息的那一段收到一列」)是直接餵一列給印訊息的函式,繞過 `result_out`。只有端到端的 `situation-rule` 實跑才會發現。
- 對照:程式裡 `_kill_timeout_field` 的註解寫明 `timeout_s` 要同時進 `on_row`、`result_out` 與帳本三處,就是這個形狀的先例。
- 引句:「`--json` 的結果列會帶出這個欄位。選擇點批次的終端輸出不讀它」
- 佐證:file: `scripts/lumos:31945-31952`(`result_out["rows"]` 的手寫鍵);file: `scripts/lumos:91020-91035`(`_situation_rule_kill` 只讀 `out["rows"]`)。

## F2 同名測試落在「表內模組 + 沒列的模組」時,規格閘與推送前重跑的後果沒講
severity: major
blocking: 是 這個輸入下規格閘會把假紅燈當成條款的紅,推送前重跑還會自動記一筆假的漏網。

- spec 段落:〈合約測試閘〉的「一支測試對到多項」、〈實務隱患〉的「同名測試的殘留」。
- 輸入:實驗專案那種常見版型。`zeroIsRejected` 同時在 `core/money`(表內)與 `feature/checkout/impl`(沒列,往上沒有建置邊界,所以算數)。`run_cmd` 是 `:app:...test --tests '*{method}'`。
- 推演:
  - 第 8 步兩份都算數,第 10 步得到兩條指令。
  - app 那條必然回 `No tests found`,rc≠0。合成取最差,結果是紅。
  - 〈實務隱患〉只講「合約測試閘會兩條都跑…判紅」,出口是改名或列進表。
- 沒講到的下游:
  - 這支結果經 `_spec_gate_judge_items` 進 `_spec_gate_verdict`。Gradle 讀不出支數,所以判成紅,被當成「新行為還沒做」的紅燈。
  - 它還會被 `_redbase_collect` 收成紅燈版素材。
  - 推送前重跑(`_spec_gate_push_one`)時,實作做綠後這支仍永遠紅。`why='紅'` 不在 `_ENV_MISSING_WHYS`,所以 `real=True`,會呼叫 `_auto_escape` 記一筆「推送閘擋下」的漏網。
- 與設計自相矛盾:r2、r3 為了「設定打錯字不算下游抓到的洞」專門做了標記與開頭比對。同一份設計卻讓一個可預期的假紅走進同一條自動記漏網的路。
- 引句:「會兩條都跑、平台指令那條找不到而判紅。」
- 佐證:file: `scripts/lumos:18489-18517`(`real = real or why not in _ENV_MISSING_WHYS` 與 `_auto_escape`);file: `scripts/lumos:17267-17300`(紅就是紅,沒有「找不到測試」的弱證據分支;noresult 旁路只對 C#)。

## F3 第 8 步:主建置的測試在「只有別的建置有表內模組」時被安靜丟掉
severity: major
blocking: 是 這是「該跑的安靜沒跑」,而且設計寫的丟錯後果與出口都沒涵蓋這個更常見的版型。

- spec 段落:〈共用查法〉第 8 步與其下「丟錯的後果」、「該丟沒丟的殘留」。
- 輸入:
  - 平台根是 `.`。
  - 主 Gradle 專案在 `android/`(有 `settings.gradle.kts`)。
  - `run_cmd` 是 `./gradlew -p android :app:testDebugUnitTest --tests '*{method}'`。
  - 表只列另一個獨立建置的模組 `tools/gen/lib`(`tools/gen` 有設定檔)。
- 推演:
  - 同名測試 `parse` 同時在 `android/app` 與 `tools/gen/lib`。
  - `android/app` 不在表內,第 8 步找到最近邊界 `android`。`android` 底下沒有任何表的鍵,所以這一份被丟掉。
  - 只剩 `tools/gen/lib` 那一項。主建置的 `parse` 是 `run_cmd` 實際跑得到的,卻沒人跑,也沒有任何紅燈。
- 為什麼設計沒涵蓋:
  - 「丟錯的後果」把這個情形描成少見(舉的例子是指令自己帶了那個建置的名字)。
  - 實際上,只要表只列了次要建置的模組、主建置在子資料夾,主建置的所有沒列模組的同名測試都會中。
  - 出口「把那個模組列進表」要使用者逐一列出主建置的模組,與「沒列到的模組照舊用 `run_cmd`」的設計目標相反。
- 設計自己的原則被自己違反:設計寫「寧可多跑一條看得見的紅,不要安靜少跑」,但第 8 步在這個版型下選的是安靜少跑。
- 預期值表沒有這個版型的列。S2 第 271、272 列只涵蓋「表列在主建置裡」。
- 引句:「其實被平台的 `run_cmd` 跑得到(例如指令自己帶了那個建置的名字),而且裡面有跟表內模組同名的測試時,它那一份不會被跑」
- 佐證:file: `scripts/lumos:91441-91447`(`_gradle_module_of` 只認有建置檔的資料夾,沒有「主建置」概念可用);file: `scripts/lumos:7413-7440`(索引由 `_walk_test_files` 走整個平台根,本來就會同時收到兩個建置的檔)。

## F4 人裁訊息:`abort` 加 `module_gap` 加整套跑(run_cmd 沒有 `{method}`)時自相矛盾
severity: minor
blocking: 否 只是訊息的措辭與建議矛盾,不改判定與帳。

- spec 段落:〈設定鍵的印法與空窗期提示〉的四個條件與人裁兩句常數。
- 組合:平台有表、`run_cmd` 沒有 `{method}`(〈回退〉整節承認這種設定存在),臨時配方的測試在表內模組,整套基準跑紅。
  - 四個條件全成立:臨時配方、基準不綠、有表、共用查法有項在表裡。
  - `cmd_guard_kill` 會把這一列的 `weak_why` 蓋上「run_cmd 沒有 {method}、整套一起跑」。
  - 人裁印出的是:「(弱證據:run_cmd 沒有 {method}…)——…」後接「所以在這裡找不到它」,再接「不要為此改 run_cmd」。
- 矛盾:
  - 整套跑沒有「找不到單支」的問題,基準紅是整套裡別的東西紅。
  - 「找不到它」是錯的陳述。
  - 同一句裡的弱證據原因(要讓 `run_cmd` 帶 `{method}`)與「不要改 `run_cmd`」直接衝突。
- 缺口:設計沒有要求四個條件之外再排除整套跑,也沒有要求確認失敗輸出真的是找不到測試。
- 引句:「平台資料有 `module_cmds`(表沒有錯);對這支測試叫共用查法,結果有任一項在表裡」
- 佐證:file: `scripts/lumos:31756`(整套跑時 `ws` 為真);file: `scripts/lumos:91033-91035`(弱證據原因與建議串在同一句)。

## F5 做法描述了、預期值表沒有列的分支
severity: minor
blocking: 否 屬覆蓋缺口,但每一條都對應到會被字面實作寫錯的分支。

- 〈設定鍵的印法與空窗期提示〉最後一條:表有錯的平台臨時配方不記 `module_gap`。S6 沒有這一列,只有 S5 第 296、297 列釘「不重新分組」。
- 第 8 步的三個邊界輸入沒有列:
  - 測試檔就放在邊界那一層。
  - 邊界巢狀三層(外層有表內模組、最近那層沒有時照丟)。
  - 同一個平台根底下兩個獨立建置各列模組。
- 這些分支上字面實作最容易寫成「最近」與「最外」、「等於」與「路徑前綴」的字串前綴比對(例如邊界 `sample` 對鍵 `sample2/x`)。目前沒有任何一列會翻紅。
- 引句:「表有錯的平台不記這個欄位:那時表當成沒有,選擇點與人裁的行為跟沒寫表一樣」
- 佐證:file: `scripts/lumos:91441-91447`(`_gradle_module_of` 的比對是整段資料夾字串,新增的邊界判斷沒有現成函式可共用)。

最嚴重等級:major,blocking 共 3 條(F1、F2、F3)。
