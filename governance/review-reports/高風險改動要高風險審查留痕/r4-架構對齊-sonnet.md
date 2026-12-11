severity: minor

審查範圍:被審材料 r4-snapshot.md 對照 worktree 裡的 `scripts/lumos`(行號都指 `/Users/enzo/harness/lumos-toolchain-tier-mismatch/scripts/lumos`)。我沒改任何檔,也沒跑測試。

## 1. 分層與依賴方向:對齊

- 新判定 `_codeloop_record_tier_ok` 放在 `_codeloop_record_valid`(`scripts/lumos:82662`)和 `_codeloop_record_valid_ex`(`scripts/lumos:82679`)這一帶。它的回傳是三項(算不算數、原因、旗標),形狀跟 `_codeloop_record_valid_ex` 的 `(ok, why, unsure)` 同一派。
- 呼叫關係跟鄰居一致。推送閘 `_codeloop_guard_verdict`(`scripts/lumos:92086`)在 `scripts/lumos:92282`、`scripts/lumos:92291` 兩處認紀錄,最後落到 `_codeloop_review_block`(`scripts/lumos:92492`)。設計把比對接在這三個認紀錄的點上,沒有新開旁路。
- 合併那一側要加分級比對,走 `_codeloop_merge_side_record`(`scripts/lumos:82605`)的逐筆試。現行寫法本來就是逐筆試再過 `_codeloop_record_valid_ex`,所以結構對。
- 記通過那條鏈是 `_codeloop_pass_gate`(`scripts/lumos:80610`)呼叫 `_codeloop_pass_mech`(`scripts/lumos:80545`),再呼叫 `_codeloop_pass_verify`(`scripts/lumos:80524`)。設計用「回傳加參數」把分級往下帶,不用函式屬性。鄰居也這樣帶迴圈編號:`pass_verify` 回 node,`pass_gate` 回 `(ok, node)`,寫入端是 `_codeloop_gov_log(..., loop=node)`(`scripts/lumos:80335`)。函式屬性 `last_*` 只掛在 `_codeloop_guard_verdict` 上(`scripts/lumos:92112` 前後),設計沒有拿去掛記通過鏈,方向正確。
- `pass_verify` 不反向呼叫推送閘,分級由 `mech` 的判定結果帶進來。沒有跨層直呼。
- 本機紀錄與治理帳事件的轉換,仍走 `_codeloop_mark_from_event`(`scripts/lumos:80247`)。本機紀錄是 `loop`、治理帳是 `nodes[0]`,兩邊本來就有鍵名轉換層,不算新做法。

## 2. 命名與錯誤處理:大致對齊,有幾處小出入

- 對齊的部分:
  - 拒絕代碼 `high-needs-loop`、`tier-mismatch` 跟既有 `no-loop`、`light-ratchet`(`scripts/lumos:80404`、`scripts/lumos:80452`)同樣是小寫連字號,也走 `_codeloop_refusal`(`scripts/lumos:80372`)的三段式。
  - 落帳走 `_codeloop_pass_gate` 現有的 `pass-refused:<code>`。
  - 生效日常數和環境變數的命名跟 `_FINDING_SEAT_SINCE`、`LUMOS_FINDING_SEAT_SINCE`(`scripts/lumos:21220`、`scripts/lumos:21223`)同一派。
  - 原因句以「tier=high 且」開頭,對應 `_PREPUSH_ESCAPE_MARKERS`(`scripts/lumos:23314`),設計自己也點到。
  - 事件名 `tier-match-since-overridden` 跟 `finding-seat-since-overridden`(`scripts/lumos:21265`)同一寫法。
- 小出入見下方第 2 到 4 條。

## 3. 第二種做法:沒有結構性的第二套,有一處要請編排者裁

- 帶值用回傳與參數、判定只算不印、停用開關零件借 finding-seat 先例,都沒有另寫一套。
- 要裁的一處,是第 4 點「時間讀不動的紀錄拿判定當下的時間比」,見第 1 條。
- 其餘出入見第 2 到 5 條。

## 4. 落點:大致合理,有一處少列

- 計劃的 `lands_in` 寫 `Systems/pitfalls-code-loop`,合理。這一篇(374 行)已經放了同族內容:記通過前驗證(`Systems/pitfalls-code-loop.md:81`)、`mech_only` 兩道(`Systems/pitfalls-code-loop.md:89`)、選擇點預判(`Systems/pitfalls-code-loop.md:370`)。新增內容併進去,不用另開一篇。
- 少列的部分見第 5 條。

## 不對齊條目

1. 時間讀不動的紀錄,處理方式跟兩條先例不同,⚠ 交編排者裁
severity: minor
   blocking: 否
   引句:「這裡跟兩條先例不同(先例是時間讀不動就一律照新規則)」
   - file: `scripts/lumos:41964` 起,`_gated_seats_for` 遇到帳上 ts 讀不動就回 fail,不放行。
   - file: `scripts/lumos:21252` 起,`_finding_seat_required_block` 在本筆時間讀不動時,不會走到「早於生效日」那條,最後擋下。這個擋下不受環境變數影響。
   - 設計改成「讀不動就拿現在的時間代入再比」。結果在生效日之後跟先例同向,差別只出現在環境變數設成遠期的時候。設計講的理由(停用開關要一次關掉所有地方)站得住。
   - 但同一個倉庫會同時有三種寫法:資安席 fail、發現席位照新規則擋、這份代入現在時間。這份把先例的「關不掉」缺口留在原處。我判這是有理由的偏離,不是誤植的第二套,所以給 minor,但請編排者決定要不要承認這個分叉。
   - 若承認,建議把原因寫進落點節點,並加一行 REVISIT 追是否回頭統一先例。

2. 推遲提醒的事件寫法,跟先例差兩處,設計沒交代
severity: minor
   blocking: 否
   引句:「事件記在代碼審這道閘、種類是提醒(跟先例記在審查帳那道閘、種類提醒同一種寫法)」
   - file: `scripts/lumos:21265` 的先例事件內文帶 `loop=... auditor=... id=<uuid8>` 尾巴。設計只說內文以 `tier-match-since-overridden` 開頭,沒說要不要帶 id 尾巴,也沒說要不要去重。
   - file: `scripts/lumos:83157` 的 `_kt_sit_reminder_log` 是照 (head_sha, seg, row) 去重。設計寫「一次檢查最多一行一筆」,但本機、掛鉤、CI 各跑一次會各記一筆。這種跨次不去重也是先例 finding-seat 的做法,只是設計沒講。
   - 建議實作前定案:帶不帶 id、跨次去不去重,各自對應哪個先例。
   - 另外,提醒的「旗標放判定結果、印字層印、事件在判定裡記」這個分工,確實是情境題提醒(`scripts/lumos:91514`、`scripts/lumos:92251`)的做法。生效日提醒這件事,同族先例 finding-seat(`scripts/lumos:21265`)是在判定函式裡直接印並記。兩個先例並存,設計選了前者並有理由,屬於鄰居本身不一致,不判錯。

3. 沒有知識庫的判法沒點名函式
severity: minor
   blocking: 否
   引句:「專案連知識庫都沒有時(用現成找知識庫那一支判)」
   - 倉庫裡有兩支:`find_vault(start)` 從目前目錄往上爬(`scripts/lumos:41357`),`_vault_in(d)` 只看指定目錄(`scripts/lumos:41338`)。
   - 記通過這條鏈全程用 `repo_root`(例如 `scripts/lumos:80524` 的 ledger 路徑、`scripts/lumos:80335` 的 docs 目錄判斷)。落帳那邊(`scripts/lumos:2323` 起的 gate 事件寫入、`_bound_tests_log`)也走 `_vault_in(repo_root)` 一類。
   - 若實作者用 `find_vault(cwd)`,帶 `--repo` 指到別處時會判錯,等於在鏈上引入第二種判法。
   - 建議計劃直接寫明用 `_vault_in(repo_root)`。

4. 分級原因句走兩條通道回到擋下訊息
severity: minor
   blocking: 否
   引句:「前兩處判成不算數時不是當場擋下,而是照現有流程落到 `_codeloop_review_block`」
   - 前兩處是用新原因句取代 `reason`;第三處(合併那一側整側都不算數)是經 `_codeloop_merge_side_lookup`(`scripts/lumos:82635`)的 `why` 回來。
   - file: `scripts/lumos:92497` 起的 `_codeloop_review_block` 會把它接成 `f"{reason};{why}"`,也就是前面仍是「tier=high 且無留痕…」,後面才接分級句。
   - 同一種原因句有「取代」與「附在後面」兩種呈現,輸出文字會前後矛盾(前半說無留痕,後半說紀錄存在但分級不對)。
   - S20 只驗開頭字串,這個矛盾測不到。
   - 建議第三處也走取代,或計劃寫明這裡就是附加。

5. 落點列表比 S14 要動的筆記少
severity: minor
   blocking: 否
   引句:「[[Systems/reversibility-governance-ledger]] 講記通過被拒怎麼計數的那一行補上新增的兩個拒絕代碼;[[Systems/loop-convergence-recording]] 記生效日被推遲事件的那一處補上這份的新事件」
   - 計劃 frontmatter 的 `lands_in` 只列 `Systems/pitfalls-code-loop`(`lands_in:` 只有那一行),S14 卻要改三篇系統筆記。照專案鐵則 5,現況寫在哪幾篇要列進 `lands_in`。
   - 另外,先例 finding-seat 的生效日事件寫在 `Systems/loop-convergence-recording.md:232`,因為它記在審查帳那道閘。這份的事件記在代碼審這道閘,更貼近 pitfalls-code-loop 或 reversibility ledger。
   - 把它補進 loop-convergence-recording 會讓同一種「生效日被推遲」的說明散在兩篇。建議把 `lands_in` 補齊,並把新事件的說明放進跟它同閘的那一篇。

不對齊共 5 條,其中要擋的 0 條
