severity: minor

這份 diff 把舊的「系統先篩、先排」做法整套換成新的「照 AI 寫的順序先問前五題」。結構上沒有並存的兩套,也沒有跨層直呼。只有一條 minor。

**1. 分層與依賴方向:一致。**
- 新碼都留在原本 `_sd_*` 的區塊(`scripts/lumos:20974`、`21016`、`21102`、`21117`、`21229`、`21301`),入口仍是 `cmd_spec_origin`(`20774`)派工給 `_sd_part` / `_sd_record`。
- 依賴方向沒有變:`_so_*` 呼叫 `_sd_find_group` 是舊就有的,新增的 `_so_answer` 改動沿用它。
- `_sd_print` 呼叫新拆出的 `_so_print_degraded`(`20659`),也是 sd 往 so 的既有方向。
- `_so_quote_rows` 抽出 `_so_quote_head`(`19297`),屬於同層內拆函式。
- 材料與存檔仍走 `_choice_layer_work`(`99060`)、`_choice_layer_json`(`99808`)那一套。先問幾題仍用 `_CHOICE_ASK_TOP`(`101998`),沒有自創常數。

**2. 命名與錯誤處理:基本一致,有一條 minor。**
- 前綴 `_sd_` / `_SD_` 沿用。
- 錯誤一律回「原因字串」,再由 `_situation_rule_say`(`20774`、`21141` 一帶)印出並回傳碼,跟出處檢查的 `_so_answer_refuse` 路線相同。
- 舊格式清單檔回「讀不懂,當成還沒列過」,跟鄰居一樣。
- 離開碼只有 0 與 2,這是已裁定的一處,不報。

發現 1(命名,結構對):

severity: minor
blocking: 否
判準:`_sd_asked` 與 `_sd_said` 各自從同一份 `quotes` 讀同一批回答、分別回傳不同形狀的 dict,這是命名與重複的瑕疵,不是第二種做法。
依據: file: `scripts/lumos:20974`
引句:「已經問過人的題 {題號: 那一行怎麼寫};同一題以後面那筆為準。」
補充:`_sd_said`(`scripts/lumos:21207`)的文件字串是「回答過的題 {題號: 照這樣嗎};同一題以後面那筆為準。」兩者可以合成一個讀取函式再各取所需。

**3. 第二種做法:沒有。**
- 舊的 `_sd_known`、`_sd_sides`、`_SD_ASK_KIND`、`_SD_LIST_MAX`、`_SD_CODE_MIN` 在 `scripts/lumos` 都已刪除,grep 的出現次數是 0。
- 材料前半、答案欄位(`alts`/`quotes`/`where` 換成 `alt`/`quote`/`file|clause`)、清單檔格式(`v` 升到 2)、先問順序都只剩新的一套。
- 先問的排序改成「照 AI 寫的順序」,但存活那邊仍沿用 `_choice_ask_groups`(`102037`)。兩者是新題與既有存活各走各的合併,不是同一件事做兩次。
- 唯一新增的做法是 `_sd_cover` 把去空白全文快取在 `f["flat"]`(同樣掛在那支檔的資料上)。鄰居沒有這種掛暫存鍵的寫法,但範圍很小。我判為純風格,不列 finding。

⚠ 我只讀了 patch 與 `scripts/lumos` 的現況,沒有逐行對照 `_note_audit_write_verdict`(`70635`)的寫檔細節,也沒有檢查 `scripts/test_lumos.py` 的改動。`_sd_record` 存清單檔是否與它同一路,請編排者決定要不要另派人確認。
