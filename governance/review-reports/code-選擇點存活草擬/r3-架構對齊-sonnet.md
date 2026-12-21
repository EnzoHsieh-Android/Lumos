severity: minor

## 1. 分層與依賴方向
**對齊。**
- `_choice_draft_clause_text` 的跳脫判斷直接叫共用的 `_kill_esc`(`scripts/lumos:32964`),沒有自己再寫一套判字元的邏輯。判法 `_kill_esc(x) != x` 跟既有用法同一形:`scripts/lumos:81266` 的 `safe = [f for f in files if _kill_esc(f) == f]` 也是拿跳脫前後相比,擋掉「印出來會變樣」的字串。
- `_choice_draft_taken` 讀計劃裡已綁的測試名,走的是共用的 `_clause_rows_noindex`(`scripts/lumos:15823`),讀 `refs` 欄。同檔 `scripts/lumos:20886` 和 `scripts/lumos:25099` 也是這樣叫、讀這個欄位,沒有自己再解析一次條款。
- 讀〈需求原話〉改叫 `_so_quotes`(`scripts/lumos:19557`),它包了 `_so_quote_section`,同時處理「同意 P1」的展開。這比修前直接叫 `_so_quote_section`(`scripts/lumos:19510`)更貼近既有入口,方向正確。
- 條款放行停點那一行改叫 `_choice_layer_show`(`scripts/lumos:101659`)。這是 `_kill_esc` 加 `[:_CHOICE_LAYER_SHOW]` 的共用函式,取代 `_lint_waive_clause_stop` 同一區塊(`_lint_waive_clause_write`,`scripts/lumos:105392` 起)裡手寫的同一套截斷。
- 新碼放在 `_choice_draft_*` 這一組(`scripts/lumos:99156`、`99182` 附近),呼叫方向跟鄰居一樣:草稿層叫共用層,共用層不回頭叫草稿層。沒有跨層直呼。

## 2. 命名與錯誤處理
**大致對齊,有一條 minor。**
- 新函式用 `_choice_draft_` 前綴,有中文 docstring,docstring 末尾附「代碼審 r2」出處,跟鄰居(`_choice_draft_origin`、`_choice_draft_test_name`)一致。
- 錯誤回傳沿用鄰居的 `(None, 原因)` 形狀,原因是一句白話。呼叫端接著印「引句放不進條款:…」,走 `show()`(即 `_choice_layer_show`)輸出,跳脫方式跟〈要人處理的〉一致。

## A1 `_choice_draft_taken` 名字像判斷式,實際是寫入 names
severity: minor
blocking: 否
- 新函式叫 `_choice_draft_taken`,讀起來像回傳「有沒有被用掉」的判斷式。實際上它不回傳值,是把計劃已綁的測試名寫進 `names`。
- 同組裡做同一件事的鄰居 `_choice_draft_test_name`(`scripts/lumos:99197` 附近)也是往 `names` 寫,但它的名字是「取名」,看得出有動作。
- 之後有人看到呼叫 `_choice_draft_taken(run["names"], text)` 會以為是檢查而不是寫入。結構是對的,只是名字跟鄰居的動詞式命名不一致。
引句:「def _choice_draft_taken(names, text):」
依據: file: `scripts/lumos:99182`

## 3. 第二種做法
**沒有引入第二種做法。**
- 「文字含不安全字元」的判法沿用 `_kill_esc` 前後相比,跟 `scripts/lumos:81266` 同一種,也跟實際印出的跳脫範圍(`_PATH_SPECIAL_CATS`,`scripts/lumos:6115`)一致。沒有另寫正則或另一套字元類別表。
- ⚠ 交編排者,不硬判:控制字元的檢查放在草稿層的 `_choice_draft_clause_text`,沒放進共用的 `_situation_rule_clause_problem`(`scripts/lumos:95897`)。後者的 `_SITUATION_RULE_BAD`(`scripts/lumos:95892`)只擋換行、`[test:` 等,不擋 tab 或零寬字元。所以草稿比寫回指令更嚴:引句含 tab 時草稿不給那一行,寫回指令卻會收。
  - 兩邊本來就不是同一道關:草稿的條件是「照貼要跟原句一樣」,寫回指令的條件是「條款文法合格」。
  - r2 的審查席(`c1`)已經把「草稿拿不到寫回讀的檔、對齊要另寫一份」放行(放行理由記在 `docs/.canary-log.jsonl` 的 r2 那筆)。
  - 我判不準它算不算「同一個判準分成兩處」,所以不列為發現。
- `_choice_draft_taken` 沒有另寫一套「讀計劃裡綁了哪些測試名」的解析,用的是同檔多處共用的 `_clause_rows_noindex`。

不對齊共 1 條,其中 major 0 條
