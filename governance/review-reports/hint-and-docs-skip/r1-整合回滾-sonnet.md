severity: major

我逐節讀完整份 spec,也對照了程式。只有 F1 在臨時目錄裡用 ast-grep 0.51.2 實跑過,其他都是讀程式得出的。沒有跑測試套件,臨時目錄已刪。

## F1 — 最常見的 `LazyColumn { items(list) }` 由另一條不在八條裡的規則報,照樣會擋
severity: major
blocking: 是
引句:「新增一處 `items(list) { }` 沒給識別值,其他乾淨」
file: `configs/ast-grep/kotlin-android/rules/compose.yml:862`

- **實跑結果**:用現行的 `sgconfig.yml` 掃三支樣本。
  - `LazyColumn { items(list) {…} }` 只報 `kt-lazy-items-no-key`(warning,在會擋那一級)。
  - `LazyColumn(modifier=…) { … }` 和 `LazyRow { … }` 才報 `-ext`。
- **壞在哪**:S1 預期值表的輸入,在最普通的寫法下會被擋。S2 又要求清單恰好是那八個,實作者只能二選一:讓 S1 紅,或私自加第九條而違反 S2。測試若只用 `LazyRow` 寫 S1 會全綠,使用者實際寫 `LazyColumn` 仍被擋。
- **要改**:請主人裁 `kt-lazy-items-no-key` 是否一併改提示(〈為什麼〉那張表沒有量它),或明寫它照擋、改掉 S1 的輸入。

## F2 — 回合結束那一道不擋之後,提示沒有人看得到
severity: major
blocking: 是
引句:「推送前與回合結束呼叫同一支函式。」
file: `scripts/hooks/claude/stop-lint-hook.py:540`

- 掛鉤把 `lint-new` 的 stderr 收進管線,只在 rc2 時拿來比對字樣。
- 只有提示時 rc 是 0,第 540 行直接 `return 0`,什麼都不印。
- `--json` 的 `_lint_new_wt_json` 也沒有提示那一欄。
- 結果是 AI 和人在回合結束都看不到,違反 S1「回合結束也逐筆印出」。
- spec 完全沒把這支掛鉤列進改動。它要加一條「不擋但把提示送進對話」的輸出路徑(例如 JSON 的 `systemMessage` 或附加脈絡),並寫明給誰看、同一回合怎麼不重複。S1 的考題也要直接跑掛鉤,不能只驗 `lint-new` 的輸出。

## F3 — 提示帳沒指定種類與哪一本帳,照字面做,專案總表會把有提示當成沒查成
severity: major
blocking: 是
引句:「有提示的那次推送記一筆,帶每筆的檔、行、規則與指紋。」
file: `scripts/new_project.py:471`

- **種類**:`_saw` 的判法是「閘名相同、種類不在 `_HARMLESS`」就算 bad。`_lint_judge` 走的就是 `lint-new` 這個閘名。新取的種類名(spec 沒給)會讓總表的 Kotlin 靜態檢查顯示「沒放行或沒查成」,理由是不認得的結果。
- **哪一本**:`(lint-new, 新種類)` 不在 `_GOV_LOCAL_PAIRS`,會寫進版控帳,每次有提示的推送都弄髒追蹤中的檔。若改放本機帳,「提示幾筆」是單機數字,「判過幾筆」卻從進版控的放行檔數,換一台機器會出現判過多於提示。
- **要改**:寫明種類名、進哪一本帳、要加進 `_HARMLESS`,以及 `gov --stats` 的去重要帶什麼鑑別子(現在同一提交、同閘、同種類會併成一筆)。
- **退回時**:舊版讀到不認得的種類或 `not-run`,總表也會顯示沒查成,要到下一次真的推送才恢復。〈舊裁定與怎麼退回〉說「沒跑」留著無害,這句不完全對。

## F4 — 「最近一次起點檢查」跨兩本帳,spec 只講本機帳,可能在最近一次是紅的時候照跳
severity: major
blocking: 是
引句:「帳是本機的,換一台機器或新的工作樹沒有紀錄,第一次照跑。」
file: `scripts/lumos:77093`

- `_dn_finish` 寫帳時,只有 `passed` 與 `skipped` 進本機帳。
- `blocked`、`not-scanned`(`hard=True`)、`warned`、`skipped-env` 都寫進版控帳。
- 照「帳是本機的、從尾端往前找」去做,只讀本機帳會看到較早那筆 `passed`,看不到後來的擋下。這直接違反 S6「最近一次沒過就照跑」。
- **要改**:寫明兩本帳都讀、依時間合併。S6 的考題要用真的寫帳函式造紅,不能把紅紀錄手塞進本機帳。
- 「完整通過」也不能只看種類是 `passed`:只提醒模式下,有沒查到的仍記 `passed`,要另外看 `undecided==0` 且 `checked>0`。

## F5 — `not-run` 走推送彙總那條路會被總表判成失敗,spec 沒列要改的幾處
severity: major
blocking: 是
引句:「專案總表不把它當有跑,也不把它當失敗,看更早那次。」
file: `scripts/hooks/pre-push:172`

- **新掛鉤配新主程式**,以下幾處都要改,spec 一處都沒點名:
  - `pp_record_gate` 只收 `passed|skipped`,直接寫 `not-run` 會被默默丟掉。
  - `_PUSH_GATE_STATES`(`scripts/lumos:100837`)與 `_push_summary_gate_status` 的 `rank` 也不認得它。丟掉之後該閘變成「沒留下結果」,彙總會印「多半是推送掛鉤比主程式舊」,方向完全相反。
  - 總表對 `prepush-summary` 那筆的判法是:`states[hook]` 不在 `("passed","skipped")` 就算 bad。只讓閘自己那筆 `not-run` 回 None 不夠。
- **舊掛鉤配新主程式**:rc 4 記成 `skipped`,理由是「離開碼 4」,不在 `_PUSH_NOTHING_TO_CHECK`,所以 `states` 是 `failed`,總表顯示沒查成。spec 只保證「不會記成通過」,沒講它會記成失敗。
- 掛鉤自己的註解規定:擋下檔格式變了,要同一個提交把 `_HOOK_API_VERSION` 加一。spec 沒提。

## F6 — 全機共用與專案自帶的主程式版本不同時,回合結束與推送的判法相反
severity: minor
blocking: 否
引句:「掛鉤比主程式舊、或主程式比掛鉤舊,都不會把沒跑記成通過。」
file: `scripts/hooks/claude/stop-lint-hook.py:457`

- 回合結束用 `_trusted_lumos()`(全機安裝版),推送前用 `$REPO_ROOT/scripts/lumos`(專案自帶)。
- 全機舊、專案新:回合結束仍擋八條,`lint-waive` 也不驗開頭詞。
- 全機新、專案舊:回合結束不擋,推送時才擋。
- 〈相容〉只談「沒跑」,沒談八條這件。建議補一句升級順序。

## F7 — 型錄與規則包自我檢查仍把這八條當「會擋」,範圍沒列
severity: minor
blocking: 否
引句:「**規則檔留在原來會擋的那個資料夾**。」
file: `skills/kotlin-idioms/checks-catalog.md:1662`

規則留在 `rules/`,以下句子會變成假的,而自檢照樣全綠:

- 型錄口徑裡「批一=會擋的規則已上線」。STATE-5、UI-1、ARCH-35、CO-2、CO-6、TEST-2、TEST-8、TEST-22 都寫批一。
- 〈統計〉的「被會擋的規則守到的列數:132」,以及 error/warning 的條數。
- 這些列的實測狀態欄,沒有像提示級那樣的標記。
- `check.py:26` 的「rules=會擋」。

spec 第 8 點只寫「手冊、指令說明與規則包筆記」,應點名型錄與 `check.py`。

## F8 — 放行時不帶 `--rule`,開頭詞的要求就繞過了
severity: minor
blocking: 否
引句:「這八條的理由一定要用這兩個詞之一開頭,不然不收。」
file: `scripts/lumos:58520`

- `lint-waive` 只拿到指紋,`--rule` 是選填,缺了只提醒。
- 手打指令省掉 `--rule`,任何理由都收。那一筆之後不再提示,但每條規則的統計也數不到它。
- 建議:放行時用指紋對回提示帳查規則,或對查得到的指紋強制帶 `--rule`。
- 改動前就已放行、沒有開頭詞的舊紀錄,算不算「判過」也要寫明。

## F9 — 超過 8 筆的提示拿不到指紋,與 S1 的逐筆印出矛盾
severity: minor
blocking: 否
引句:「最多列 8 筆,其餘寫另外幾筆。」
file: `scripts/lumos:55904`

S1 要求逐筆印出檔、行、規則與指令,做法卻截在 8 筆,也沒給看全部的指令(現有擋下清單有 `--all`)。第 9 筆之後看不到、判不了,卻記進「提示幾筆」。

整份最嚴重等級是 major;blocking 5 條(F1 到 F5),minor 4 條(F6 到 F9)。