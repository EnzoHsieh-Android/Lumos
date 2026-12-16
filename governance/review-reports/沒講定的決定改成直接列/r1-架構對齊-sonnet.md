severity: minor

四問結論：新碼沿用鄰居的結構、工具和落點，沒有第二種做法，也沒有跨層直呼。只有一處離開碼跟鄰居不同，記為 minor。

## 1. 分層與依賴方向：對齊
- 新碼全放在既有的 `_sd_*` 區塊。「出材料、收答案、先問哪五題、印出來」的層次沒變，這次是刪中間的排序與合併層，不是新增一層。
- 收答案時存檔直接呼叫 `_note_audit_write_verdict`，並包在 `_vault_write_lock` 裡，跟鄰居一致。對照：`scripts/lumos:21163-21167` 用它存檔，`scripts/lumos:70627` 是它的定義。
- 清單合成、題號計算借用 `_choice_layer_*`、`_choice_sha`、`_so_flat`，沒有跨進其他層。
- 選擇點那一邊的 `_choice_ask_groups` 仍是自己那套排序，`_sd_merge_asks` 只用位置併題，兩者沒有互相呼叫。對照：`scripts/lumos:102045`、`scripts/lumos:21400-21418`。
- 刪掉了 `_ask_rank`，這是計劃範圍 5 明講要刪的共用排序鍵函式，沒有留兩套。

## 2. 命名與錯誤處理：大致對齊，一處 minor
- 命名都用 `_sd_` 前綴，跟 `_so_*`、`_choice_layer_*` 一致。`_sd_sides` 改名為 `_sd_flat_text`，名字比原本貼近用途。
- 整份不收時用 `_situation_rule_say` 印原因、回 2，印法跟鄰居的 `choice-layer` 相同。對照：`scripts/lumos:21146`、`scripts/lumos:100030`。
- 外來文字用 `_so_show`、`_SECINV_SURROGATE_RE` 處理，跟既有寫法一致。
- 不對齊的一處是離開碼。鄰居 `choice-layer` 的離開碼是 0、1（部分收）、2，新收件只有 0 和 2。對照：`scripts/lumos:100023` 的 `_choice_layer_record` 與 `scripts/lumos:100057` 的 `_choice_layer_reject`。
  - 這是計劃明講的取捨：只收一部分會打亂題目順序。它只影響人讀的離開碼語意，結構沒有分叉，所以記 minor。

## 3. 第二種做法：沒有
- 引句比對用既有的 `_so_flat`，題號用 `_choice_sha`，存檔用 `_note_audit_write_verdict`，清單用 `_choice_layer_load_result` 與 `_choice_layer_prune`，都沒有自創同功能的工具。
- 新增的 `_so_print_degraded` 是把原本內嵌的一段印出邏輯抽成函式，讓 `_sd_print` 與 `_so_print_items` 共用，是去重複，不是第二種做法。對照：`scripts/lumos:20651`、`scripts/lumos:20654`、`scripts/lumos:21316`。
- 計劃反而刪了一套（反例與誰說的逐筆核對、風險字與處數的排序），符合「不要兩套並存」。

## 4. 落點合不合理：合理
- `Systems/細節出處檢查` 已存在，目前提到 decisions 11 次，`about_code` 是 `scripts/lumos`，出材料、收答案、先問五題屬於它。這篇掛 0 份計劃、0 行 KEY，負荷輕。
- `Systems/規格閘` 的負責範圍已涵蓋 choice-points 與選擇點清單的合併題目，計劃也只把選擇點那份清單的印法放在這一篇，沒有另開新篇的理由。這篇已有 20 行 KEY，只追加選擇點那一份的說明即可。
- 兩篇節點的工作樹版本都已在改（`git diff` 看得到），跟計劃的 `lands_in` 一致。

## 不對齊的發現

1. 離開碼只有 0 和 2，沒有鄰居 `choice-layer` 的「部分收」1。
severity: minor
blocking: 否，結構沒有分叉，只是離開碼語意跟鄰居不同，而且計劃已寫明理由。
引句：「離開碼:收了 0,沒收 2;不再有「收了一部分」的 1。」
file: `scripts/lumos:100057` `_choice_layer_reject` 在部分收時回 1。

不對齊共 1 條,其中 major 0 條
