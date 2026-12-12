severity: minor

**第 1 問:分層與依賴方向——對齊**

- 量基準那一側沒有跨層。`_kill_measure_singles` 只多一個通用回呼 `partial`,不知道「覆蓋」這件事。它的做法跟既有的選用參數 `wrap`、`after` 一樣:預設 None,不給時行為不變。對照 `scripts/lumos:32764` 起的 `_kill_measure_singles`,以及 `_kill_merge_singles` 只剩一行呼叫。
- 「剩下時限用掉一半」的判斷放在覆蓋那一區的 `_choice_cov_partial`,緊鄰 `_choice_cov_analyze_cap`。它由 `_KillPrep._measure` 組好再傳進去,方向跟 `wrap=cb.wrap, after=cb.after` 相同。`_short_note` 讀 `cb.got`、`cb.tripped`,但都在準備物件這個群組內,沒有往量基準那一側反讀。
- 人裁寫回那一側:`_situation_rule_src_same` 只讀 `_choice_tree_oids`,也就是覆蓋指紋讀端用的那支(`scripts/lumos:90525`;`91049`、`91289` 用法相同),沒有伸進量測的內部。`_situation_rule_point_seg` 照舊是唯一把 `info` 算好交給候選函式的地方,候選函式不自己讀 git。
- `_situation_rule_tops` 重用 `_situation_rule_parent_problem` 當合格判斷,沒有另寫一套(`scripts/lumos:87339`)。
- 筆記歸屬一致:
  - guard-kill 的 `partial` 說明寫在 `Systems/guard-kill.md` 既有的「量齊單支基準」那條 WHY。
  - `_KillPrep` 與候選、排序、擋下的說明寫在 `Systems/規格閘.md`。
  - 計劃與驗證筆記是新檔。
  - 函式名稱只用不帶反引號的字,沒有違反「只准用反引號寫自己家的檔」。

**第 2 問:命名與錯誤處理——對齊**

- 命名:
  - 常數 `_SR_CAND_FULL`、`_SR_CAND_IDS`、`_SR_STALE_NOTE` 沿用同區 `_SR_PARENT_SHOW` 的前綴與註解寫法。
  - `_CHOICE_COV_PARTIAL_FRAC` 跟 `_CHOICE_COV_TTL_SECS` 同族。
  - `_situation_rule_*` 系列沿用既有前綴。
- 擋下訊息:`_situation_rule_no_source` 與 stale 那條都走 `_situation_rule_say`,印「擋下:…」到標準錯誤並回 2(`scripts/lumos:87473`)。外來文字都過 `_kill_esc`(例外那條和 `_short_note` 的平台名都有)。
- 提醒:
  - `_short_note` 與 `_analyze` 新加的「⚠ 平台:…」印標準錯誤,句式跟 `_measure` 既有的「⚠ {平台}:這次接不起逐測試覆蓋…」一樣(`scripts/lumos:31535` 附近)。
  - `cmd_choice_points` 的「提醒:…」印標準錯誤,不改離開碼,句式跟同函式既有的「提醒:{why},這次不檢查選擇點」一樣。
- 例外:`except Exception` 配「算不出來就當成保守值」的寫法,跟 `_situation_rule_cands_scope` 既有的「算的時候出例外 → bad」同型。
- 治理帳:`parent_cands` 加進 `_GOV_FIELD_TYPES`(`scripts/lumos:20121` 起)的方式,跟同區 `parent_via`、`parent` 的 `dict.fromkeys(..., (str,))` 一致。`cmd_gov` 的欄位白名單也補了。`_situation_rule_event_sub` 用「有才帶」,跟 `parent` 一樣。

**第 3 問:第二種做法——大致沒有,一處待裁**

- 重用既有的部分:
  - 切詞用 `_rank_tokenize`(`scripts/lumos:5670`)。
  - 讀條款文字用 `_situation_rule_clause_line` 加 `_clause_body_of(keep_code=True)`。
  - 取物件編號用 `_choice_tree_oids`。
  - 完整提交編號用 `_lens_full_sha`,格式檢查用 `_FULL_SHA_RE`。
  - 頂層合格判斷用 `_situation_rule_parent_problem`。
  - 沒有另寫取檔案物件編號、另寫切詞、另寫條款讀法。
- 清單排版:`_situation_rule_cand_list` 是第一支共用的候選清單函式。舊的多條候選清單(逐條印一行)被它取代,沒有留兩套並存。「…另 M 條」句式跟 `_SCOPE_HINT_MAX` 等既有截斷提示同族。
- 只有相似度那一處需要裁,見 a1。

### a1 新寫一個 Dice 相似度,而不是沿用既有的字元三連 Jaccard
severity: minor
blocking: 否
引句:「交給圖譜檢索的切詞 _rank_tokenize 轉成一組片段,算 Dice 係數」
file: `scripts/lumos:27338`(`27345` 行的 `jac = len(a & b) / len(a | b)`)
說明:
- 專案裡本來就有文字相似度的做法:套套邏輯檢查用字元三連袋 Jaccard。`_situation_rule_rank` 另算 Dice,等於多一條「兩段文字像不像」的公式。
- Dice 與 Jaccard 單調對應(D = 2J/(1+J)),對排序沒有差別。
- 計劃〈依據來源〉已寫明原因:那兩處 Jaccard 都內嵌在函式裡,沒有可共用的函式,切法也不同。
- 判成 minor 的理由:
  - 切詞重用了 `_rank_tokenize`,沒有第二套切詞。
  - 既有那份是內嵌的,新函式是第一支獨立可用的。
  - 筆記已記載不借用的原因。
- ⚠ 交編排者:如果你認為「相似度」本身只能有一套,這條可以升 major。要的話,收斂法是把新函式抽成共用,讓舊那處改呼叫它。我判不準這算不算「第二種做法」,因為舊那處沒有可呼叫的共用函式。

不對齊共 1 條,其中 major 0 條
