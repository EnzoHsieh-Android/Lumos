severity: major

## A1 `infect` 事件的讀側與登記只寫了一半,實作會另寫一套讀法或漏登記
severity: major
blocking: 是

照字面實作,`infect` 事件只會被登記進 `_GOV_FIELD_TYPES` 與 gov 統計欄位白名單。計劃卻沒說存活提示讀的「最新一筆 `infect` 事件」從哪個函式來。既有的「同一個壞法行的附帶事件」(`reach`、`invalid`、`cov-audit`、`layer`)是走同一條讀路,`infect` 沒接上這條路會有三個缺口:

- `_choice_ledger_aux` 靠三樣東西收事件:kind 白名單 `("reach","invalid","cov-audit","layer")`、各 kind 的 `_CHOICE_*_TYPES` 型別表(`layer` 還有 `new_sha`、`deps_sha` 一類失效欄位的型別檢查)、同鍵取最後一筆的規則。計劃的〈回退〉寫「讀側 `_choice_ledger_index` 只收 `choice-kill` 種類、其他種類略過」,這句講的是 `_choice_ledger_index`,附帶事件的讀者是 `_choice_ledger_aux`,計劃沒提它。
- 治理帳有一張關門事件分類表,新增 `(gate, kind)` 都要分類。表內現有 `("choice-kill","reach")`、`("choice-kill","invalid")`、`("choice-kill","cov-audit")`、`("choice-kill","layer")`,計劃沒把 `("choice-kill","infect")` 加進去。
- gov 統計的 `_gov_choice_count_one` 以 kind 派發計數函式(`reach`、`layer` 等),`infect` 沒有對應項。

這會讓實作者要嘛另寫一個只讀 `infect` 的讀者(第二種做法),要嘛 `infect` 事件在讀側被 `kind not in` 濾掉,存活提示永遠不印觀測行。

建議改法:在〈範圍〉2、3 明寫四件事。
1. `_choice_ledger_aux` 加 `infect` 一格,新增 `_CHOICE_INFECT_TYPES`(含 `new_sha`、`tests_sha`、`infect`),並驗 `infect` 值屬於四種結果之一。
2. 關門事件分類表加 `("choice-kill","infect")`。
3. `_gov_choice_count_one` 加對應計數。
4. 〈回退〉改寫成「`_choice_ledger_aux` 的 kind 白名單拿掉 `infect`」。

引句:「依那個存活最新一筆 `infect` 事件(`new_sha` 與 `tests_sha` 都對上才用;對不上不印)多印一行」

既有做法在哪(佐證):
- file: `scripts/lumos:81625-81650`(`_choice_ledger_aux` 與 `_CHOICE_REACH_TYPES`、`_CHOICE_INVALID_TYPES`、`_CHOICE_AUDIT_TYPES`、`_CHOICE_LAYER_TYPES`)
- file: `scripts/lumos:21738-21743`(關門事件分類表的 choice-kill 各 kind)
- file: `scripts/lumos:18573-18578`(`_gov_choice_count_one`)

## A2 `_choice_why_line` 呼叫端清單與實際對不上,且函式拿不到提示表
severity: minor
blocking: 否

計劃寫三個呼叫端,實際不是這三個:
- `_choice_why_line` 只在三處被呼叫:`_choice_points_lines`(choice-points 的顯示,推送前很可能也走這支),以及 choice-kill 的兩處存活列印。其中一處是一般存活,另一處是「依覆蓋判」的存活。實作者若只改計劃點名的三處,有可能漏掉依覆蓋判的那一處。
- 判讀材料的「型錄說明」那行用另一套寫法,不經過 `_choice_why_line`。
- `_choice_why_line` 是模組層函式,拿不到 `tables["hints"]`。對照 `tiers`,它是靠 `functools.partial` 帶進 `_choice_pick`。計劃只說「同讀 `tiers` 那條路」,沒說 `hints` 怎麼送到 choice-kill 那兩個類別方法與 `_choice_points_lines`。

建議改法:〈範圍〉1 逐一列出這三個函式內的呼叫位置,另列判讀材料那一處,並寫明 `hints` 以參數傳入還是以讀一次存模組變數的方式取得。

引句:「三個呼叫端(推送前存活提示、choice-points、choice-kill 交出存活)跟著改」

既有做法在哪(佐證):
- file: `scripts/lumos:80615`(`_choice_points_lines` 內呼叫)
- file: `scripts/lumos:81895`(choice-kill 一般存活)
- file: `scripts/lumos:82052`(choice-kill 依覆蓋判的存活)
- file: `scripts/lumos:82663`(判讀材料,另一套寫法)
- file: `scripts/lumos:80453`(`tiers` 以 partial 帶入)

## A3 `prep.after` 沒說資料進出的通道,既有慣例是建構子注入回呼
severity: minor
blocking: 否

`_KillPrep` 的資料與事件進出一律靠建構子參數注入,沒有鉤子直接寫治理帳的做法:
- 資料進:`req`、`recipes_of`、`probes`。
- 事件出:`on_invalid`、`on_swap`、`on_done`。

計劃的 `prep.after(mctx)` 要知道這組有哪些存活與它們的 `node_s`、`node_e`、`node_old`,又要把結果交出去寫 `infect` 事件。這兩條通道計劃都沒寫。照字面實作,最短的路是在 `guard-kill` 這一層直接寫治理帳或自己查帳,這是跨層直呼。`prep.after` 本身與 `prep.run` 對稱,位置合理,不算偏離。

建議改法:〈範圍〉2 補一句,比照 `on_invalid`。存活與節點資訊由 choice-kill 這一側以 `infect_req={group: …}` 注入,結果經 `on_infect(group, 身分, 結果, 原因, 測試名)` 回呼,由 choice-kill 寫帳。

引句:「存活要在鉤子呼叫前已判定:鉤子只收這一組已交出 `survived` 列的壞法。」

既有做法在哪(佐證):
- file: `scripts/lumos:29751-29775`(`_KillPrep` docstring 與 `__init__` 的回呼參數)
- file: `scripts/lumos:29194-29197`(`prep.run` 的呼叫點)

## 對照紀錄(不是發現)
下列幾項與既有做法一致,不報:
- 全域關閉變數 `LUMOS_SKIP_CHOICE_INFECT` 與 `LUMOS_SKIP_CHOICE_MERGE` 同名形、同樣只認 `1`。
- `--no-infect` 與 `--no-merge` 同形。
- run 事件欄位 `infect`(`on` 或 `off`)與 `infect_secs`,對照 `cov`、`cov_secs`、`compile`,命名一致。
- `CHOICE_KILL_HINTS` 與自檢跟 `CHOICE_TIERS`、`_choice_tier_problems` 同一種寫法,表壞時都是整張選擇點表判壞。
- 觀測沿用 `_choice_compile_apply`、`_choice_compile_cmd`、`_choice_compile_suspects`、`_choice_merge_cmd`、`_choice_merge_base_cap`、`_choice_merge_classify`,沒另寫執行器。

快照引句:「不另寫執行器」

最嚴重 severity:major;blocking 共 1 條
