severity: minor

我的判斷是:整體骨架跟秘密掃描那組是同一套,沒有引入第二種做法,也沒有跨層直呼。下面有 6 條不對齊,全是 minor,沒有 major。

## 問 1 分層與依賴方向:大致對齊

對齊的部分:
- 新指令 `cmd_contract_diff` 放在 `scripts/lumos`,跟 `cmd_secret_scan` 同層同檔。
- 掛鉤用 `grep add_parser("contract-diff"` 找註冊字樣再叫它,掛在 secret-scan 那一段之後,離開碼對映和 `pp_stop_if_signaled`、`pp_record_block` 的用法都照抄。
  - file: `scripts/hooks/pre-push:811-828`
- 開子程序走 `_lint_spawn`(有 `env_edit`、`err_path` 參數),等待走 `_lint_wait`,訊號收尾走 `_lint_wt_begin(abort_msg=…)`。這三支都已經是共用的,設計沒有自己開子程序。
  - file: `scripts/lumos:48287`、`scripts/lumos:48369`、`scripts/lumos:47235`
- 讀 git 物件用 `_residual_blob_at`,跟 `_ss_cfg_at` 同一支。
  - file: `scripts/lumos:60991-60999`
- 舊版取法直接叫 `_push_range_start`、舊值給全零。這跟 `_rg_fork_point` 同做法,也跟 `_note_audit_start` 等其他呼叫端讀原始回傳值的寫法一致,沒有另寫第二份起點算法。
  - file: `scripts/lumos:59331`、`scripts/lumos:63817`、`scripts/lumos:87771`

A1
severity: minor
blocking: 否
設計寫「接在秘密掃描那一段之後,寫法照抄它」,但範圍 6 沒提掛鉤頂端的「中斷就停」註解清單。那份清單由 `t_prepush_interrupt_stops_every_gate` 逐行核對,筆數必須等於 `pp_stop_if_signaled` 的呼叫數。漏補會讓既有守衛紅,不會無聲出錯。落點也漏了:`Systems/bound-tests-gate` 現有 WHY 寫死「八道閘」,要一起改成九道。
引句:「接在秘密掃描那一段之後,寫法照抄它」
file: `scripts/hooks/pre-push:103`
file: `scripts/test_lumos.py:91781-91783`

## 問 2 命名與錯誤處理:大致對齊

對齊的部分:
- 指令名 `contract-diff`、設定鍵 `contract_diff`、略過變數 `LUMOS_SKIP_CONTRACT_DIFF`、閘名 `contract-diff`、前綴 `contract:`,都是 `secret-scan`、`secret_scan`、`LUMOS_SKIP_SECRET_SCAN`、`secret:` 的同形換名。
  - file: `scripts/lumos:59847-59851`
- 離開碼 0/1/2/3 與 128 加訊號編號、最外層接例外分三種、擋下用 `_say_block`、提醒用「提醒:」,都照 `cmd_secret_scan`。
  - file: `scripts/lumos:60967-60997`
- 帳的種類沿用 `not-scanned`、`skipped`、`passed`。`skipped` 與 `passed` 的本機帳寫入點寫成字面,並登記進 `_GOV_LOCAL_PAIRS`。
  - file: `scripts/lumos:60924-60930`、`scripts/lumos:1984-1990`
- `not-scanned` 這個字面對「沒比到」不太準,設計已把它列進要人裁第 7 項,不重複計。

A2
severity: minor
blocking: 否
抽共用之後,共用版的函式與例外類別要叫什麼名字,設計沒講。現況是 `_Ss…`、`_ss_…` 前綴,字面上綁死秘密掃描,例如 `_ss_tool_version` 裡寫死的 `gitleaks version`。鄰居的前例是抽出後改叫 `_lint_wait`、`_lint_spawn` 這種中性前綴。命名沒定的話,接手的人會看到 contract-diff 在呼叫 `_ss_*`,或兩種前綴並存。
引句:「`_SsNotScanned`、`_SsUnchecked` 與 `_ss_not_scanned`、`_ss_unchecked`、`_ss_say_head`、`_ss_say_skip_env`、`cmd_secret_scan` 最外層接例外」
file: `scripts/lumos:59894-59908`、`scripts/lumos:60773-60791`

## 問 3 第二種做法與重用表:沒有第二種做法,但重用表有三處說法對不上程式

A3
severity: minor
blocking: 否
設計把「找工具那一段」列成「要抽成共用版」,但找工具本來就是共用函式 `_lint_wt_resolve_tool(name, repo_root)`。它已經有「PATH 相對項、解出來在 repo 裡就不跑」的判法,secret-scan 與 ast-grep 都在用。要抽的只剩「找不到時轉成 `_SsUnchecked` 並附怎麼裝」那兩行。設計全文沒點名這支函式,照字面做有可能再寫第二份找工具的邏輯。
引句:「抽成以工具名、問版本的參數、最低版本為參數的共用版」
file: `scripts/lumos:48240`
file: `scripts/lumos:61144`
file: `scripts/lumos:86799`

A4
severity: minor
blocking: 否
設定讀法的重用表寫成「改傳區塊名與要驗的鍵」就能共用,實際比這大。
- `_ss_cfg_parse` 內嵌 `budget_sec` 的整數範圍檢查,回傳形狀固定是 (mode, budget, err, hint)。
- `_ss_cfg_hint` 的近名比對寫死 `("gate","budget_sec")`。
- contract_diff 要驗的是 1 到 50 個路徑字串、規則一長串(不含 `..`、副檔名白名單),而且回傳的是 specs 不是時間上限。

所以共用版得收驗證回呼與可變回傳值,不是改傳鍵名。這是結構上對、但表上寫小了的落差。實作時照表做會卡住,或有人另寫一支 `_cd_cfg_parse` 變成第二份。
引句:「秘密掃描傳 `secret_scan` 與 `budget_sec`,這裡傳 `contract_diff` 與 `specs`」
file: `scripts/lumos:59931-59989`

A5
severity: minor
blocking: 否
放行分桶的改動範圍低估了。重用表只列 `_lint_waivers_split`、`_lint_waivers_ai_pending`、`_lint_waive_ack`、`_ss_ai_note`,範圍 5 只提 `cmd_lint_waive` 的 scope。但程式裡還有幾處寫死 `secret:` 前綴或用位置 `[3]` 取桶:
- `_lint_waive_show` 用 `_lint_waivers_split(cur)[3]` 取秘密桶,算「AI 放的」條數。
- `_lint_waive_origin` 的三元式只認 kt-situation、choice、secret 三種前綴,`contract:` 會被問成「這條新增告警」。
- `cmd_lint_waive` 的 `what` 與 AI 提示句只有秘密掃描一類有專屬文字。
- `_lint_waivers_doctor_bits` 解構四個值。

改成前綴對照表若漏了這幾處,`contract:` 放行會在 `--list`、確認提示、doctor 小結被當成新增告警或被漏數。方向(沿用單一分類、不另開一層)跟鄰居一致,只是設計沒列全。
引句:「分桶改成前綴對照表,現有四桶之外多第五桶 `contract:`」
file: `scripts/lumos:47775`
file: `scripts/lumos:47784-47791`
file: `scripts/lumos:47825-47836`
file: `scripts/lumos:47961`

⚠ 交編排者:時間預算的口徑,鄰居本身不一致,我不硬判。
- secret-scan 是整次推送共用的 `budget_sec` 加 `--push-state`,它的 WHY 明確否決「每個 ref 各自計時」。
- lint-new 與 choice-kill 是每條命令一個常數(例如 `LINT_CMD_TIMEOUT=180`)。
- contract-diff 取後者:每支文件 20 秒常數,不收 `--push-state`,設計自己算出最壞一個 ref 約 17 分鐘。

這不算引入新機制,因為每條命令一個常數在專案裡已有前例。但它走的是 secret-scan 明確否決的那條路,而且最壞值是單 ref 就 17 分鐘。要不要接共用預算,請編排者定。
引句:「每支文件上限 20 秒(常數,不開設定鍵)」
引句:「文件數最多 50 支,最壞一個 ref 約 17 分鐘」
file: `Systems/secret-scan.md:27`

⚠ 交編排者:問版本現況就有兩套,專案裡沒有單一既有做法可對。
- secret-scan 的 `_ss_tool_version` 走 `_ss_spawn_wait`,取 `\d+(\.\d+)+`,附最低版本與兩次重試。
- choice-kill 的 `_choice_sg_version` 走 `_choice_sg_run`,讀不到就回空字串。

設計選了前者並抽共用,方向合理。但沒說要不要順手收掉後者,收不收請編排者定。
file: `scripts/lumos:60773`
file: `scripts/lumos:86772`

## 問 4 落點

對齊的落點:
- `Systems/pitfalls-lint-adapter` 放放行檔與 `lint-waive` 的分桶,對得上它的 responsibility。
- `Systems/bound-tests-gate` 放閘順序。
- `Systems/reversibility-governance-ledger` 放 `_GOV_LOCAL_PAIRS`。
- `Systems/csharp規則包` 放採用說明。
- 新開 `Systems/contract-diff` 當這道閘的家,跟 `secret-scan` 並列,作法與前例相同。

A6
severity: minor
blocking: 否
兩處落點該改。
- `Systems/hook逾時預算` 管的是 Claude Code hook 的天花板與內外層預算,`about_code` 只有 `scripts/merge-claude-settings.py`。要寫進去的是 git pre-push 那段「每個 ref 多啟動一次 lumos 約 1.1 秒」。secret-scan 的時間預算寫在自己那篇,沒寫進 hook逾時預算。這道閘的時間應寫進 `Systems/contract-diff`。
- 要抽成共用的設定讀法、例外類別、問版本等,抽完之後就不再是 gitleaks 專屬。把它們補進 `Systems/secret-scan` 會超出那篇的負責範圍,它寫明只管「怎麼叫 gitleaks、它的設定與治理帳事件」。這批共用骨架該有自己的家,設計沒指定。可以另開一篇,或明講由 `Systems/contract-diff` 兼管並改它的 responsibility。這點有 ⚠:有兩個合理選擇,請編排者裁。

引句:「[[Systems/hook逾時預算]] 補這一道的時間」
引句:「[[Systems/secret-scan]] 補哪些函式抽成共用、誰在用」
file: `docs/lumos-toolchain-knowledge/Systems/hook逾時預算.md:7-9`
file: `docs/lumos-toolchain-knowledge/Systems/secret-scan.md:5`

不對齊共 6 條,其中 major 0 條;最高等級:minor
