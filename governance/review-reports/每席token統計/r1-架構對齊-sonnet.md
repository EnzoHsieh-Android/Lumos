severity: major

**第 1 問 分層與依賴方向:大致對齊,有一處重做**
- 新機制放在 `cmd_gov` 讀帳映射(`scripts/lumos:19859` 起的 canary mapper)和 `_render_gov_stats` 的 `--stats` 段。層次跟 `_render_seat_noise`(`scripts/lumos:19348`,由 `_render_gov_stats` 呼叫)一致。
- 計劃只讀帳、不加指令、不寫帳,沒有跨層直呼。
- 不對齊:範圍 5 的折入數要「照 `_review_yield_round` 認載體」。`_review_yield_round`(`scripts/lumos:20364`)本來就回 `F`(折入條數)和 `has_carrier`,`_cap_hint_round`(`scripts/lumos:20430`)也是直接呼叫它取折入數。計劃卻自己再寫一次認載體和取 `folded_set` 長度,見 F1。

**第 2 問 命名與錯誤處理:大致對齊,幾處沒對上**
- 型別登記:`_GOV_FIELD_TYPES`(`scripts/lumos:19656`)的註解寫明「新增欄位時一起補進來」。計劃故意不補 `tokens` 和 `evidence_path`,改在渲染端自己判非負整數(範圍 4),見 F3。
- 段落與函式命名:既有慣例是 `_render_gov_choice`、`_render_gov_situation`、`_render_seat_noise` 各自獨立,窗口、取載體、計數再拆成小函式(`_seat_noise_window_start` 等)。計劃沒指名新段的函式,也沒拆分。
- 生效日:`_FINDING_SEAT_SINCE` 配 `_finding_seat_since_key()`(`scripts/lumos:20845` 和 `scripts/lumos:20848`),由函式讀環境變數覆寫並轉成可比鍵。計劃只寫「共用 `_REVIEW_BASIS_SINCE` 常數與 `LUMOS_REVIEW_BASIS_SINCE`」,沒提對應的取鍵函式。
- 開關讀法:`_note_lint_config` 回 `{"mode","warnings"}`(`scripts/lumos:13228`)。計劃只用兩個 config 函式判斷是否關著,沒說 warnings 要不要印。
- 時間比較:用 `_loop_ts_key`(`scripts/lumos:22326`),跟既有一致。
- 中位數:`_render_gov_choice` 內有區域的 `med`(`statistics.median`,無資料印「—」,`scripts/lumos:19160`),計劃的「—」做法一致。

**第 3 問 第二種做法:有兩處**
- 認載體和折入數另寫一套(F1)。
- 同席同報告去重另立一套鍵(F2)。
- 讀帳本身沒有第二套。計劃在 `--since` 篩選前留一份列(`scripts/lumos:19889`),不重讀檔,而且 `cmd_gov` 已是唯一讀帳入口,這點對齊。
- 無既有可對的部分:既有的 `_render_seat_noise` 窗口只會比 `--since` 短(取較短,`scripts/lumos:19309`)。這份要看比 `--since` 更早的列,是新需求。因此「另留一份未篩列傳進 `_render_gov_stats`」沒有現成做法可對照。這裡改了簽名,我標 ⚠ 交編排者,不硬判。

**第 4 問 落點**
- `Systems/reversibility-governance-ledger`:`about_code` 是 `scripts/lumos` 和 `post-commit`,別名含「lumos gov」,管的是治理帳讀寫。但 `gov --stats` 的審查統計段(逐席沒用率、`_review_yield_round`、canary 映射多欄)記在 `Systems/loop-convergence-recording`(`loop-convergence-recording.md:226`)。
- 該節點的 `about_code` 同樣只列 `scripts/lumos`,且它已記了「canary mapper 收這欄」。
- 建議 `lands_in` 改成 `Systems/loop-convergence-recording`:新段是審查帳的讀側統計,跟逐席沒用率同族,不是治理帳寫讀機制。這條不是 major,只是落點偏。⚠ 兩個節點都管 `scripts/lumos`,既有就不一致,請編排者裁。

**F1 認載體與折入數另寫一套**
severity: major
blocking: 是
file: `scripts/lumos:20364`
引句:「載體照 `_review_yield_round` 認:那一輪第一筆帶 `findings_set` 的帳;`folded_set` 不是清單或沒有載體的輪不算」
說明:`_review_yield_round` 已回 `F` 和 `has_carrier`,`_cap_hint_round`(`scripts/lumos:20430`)也直接取它的 `F`。計劃宣稱照它的規則,卻在 `gov` 端重寫一份判斷。新增的「`folded_set` 不是清單就不算」讓兩邊對同一輪算出不同的折入數,而 `_GOV_FIELD_TYPES` 已保證 `folded_set` 是 list 或 None,這條多餘。建議直接呼叫 `_review_yield_round(rows)` 取 `F` 和 `has_carrier`。

**F2 同席同報告去重另立一套鍵**
severity: major
blocking: 是
file: `scripts/lumos:20364`(去重鍵 `(auditor, report_sha256)`,沒指紋的列會被同席併成一筆)
引句:「沒有 `report_sha256` 的列不去重、各算一筆」
說明:同一份 `gov --stats` 輸出裡,「審查有沒有用」段和這一段會用兩種去重規則數同一批席帳,而計劃的依據來源寫的是「照既有 `_review_yield_round`」。計劃不照做的理由(舊帳沒指紋會被誤併)有道理,但既有那支沒改,結果是兩套規則並存。要嘛抽出共用的去重 helper(含「沒指紋不併」的選項)給兩邊用,要嘛在計劃裡明講這是刻意偏離並寫出為什麼不改既有。⚠ 這條有既有本身偏弱的成分,編排者可降級。

**F3 新欄位不進型別表**
severity: minor
blocking: 否
file: `scripts/lumos:19656`
引句:「`tokens` 不在 `_GOV_FIELD_TYPES`,讀帳不會先擋掉怪值,所以在這裡判」
說明:既有慣例是新欄位一併登記進 `_GOV_FIELD_TYPES`(`finding_seats`、`report_sha256` 都在),型別錯就整行跳過。計劃改成讀端自己判,是第二種型別處理方式。不登記的理由(怪值那列仍要算那一輪)成立,所以結構上可接受,只是跟既有不一致。要留的話,建議在 `_GOV_FIELD_TYPES` 旁加註解說明這兩欄為什麼例外。

**F4 生效日只提常數、沒提取鍵函式**
severity: minor
blocking: 否
file: `scripts/lumos:20848`
引句:「切點是程式常數 `_REVIEW_BASIS_SINCE`(跟 [[Projects/記帳依據判讀與誤報紀錄_計劃]] 共用同一個常數與同一個環境變數覆寫 `LUMOS_REVIEW_BASIS_SINCE`)」
說明:既有做法是常數加 `_finding_seat_since_key()` 這種取鍵函式,環境變數是純日期時補成台北 00:00。計劃沒說讀環境變數用哪支,可能各自再寫一遍。另外 `_roster_kind` 有三值(`code`、`None`、`design`,`scripts/lumos:23875`),計劃寫「不是 `"design"`」,會把 `code` 開頭無連字號的歷史迴圈(回傳 `None`)算進代碼審,跟「只算代碼審」的意圖不一致。

**F5 新段函式沒指名、沒照既有拆分**
severity: minor
blocking: 否
file: `scripts/lumos:19348`
引句:「`gov --stats` 多印一段「每席 token 與折入數」」
說明:既有的審查統計段各有獨立的 `_render_*` 函式,窗口、取載體、計數再各拆一支。計劃沒說放哪、叫什麼,容易變成直接塞進 `_render_gov_stats` 本體。順帶一提,最近的逐席沒用率段是「同一 (迴圈, 輪) 取最後一筆載體」,而計劃跟 `_review_yield_round` 取第一筆,既有兩段自己就不一致。⚠ 不算這份的錯,請編排者知悉。

不對齊共 5 條,其中 major 2 條
