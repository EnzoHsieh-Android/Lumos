severity: minor

**1. 分層與依賴方向:對齊。**
- 這次改動都在 `scripts/lumos` 同一檔、同一組前綴內,沒有跨層直呼。
- `_so_human_source` 在 19426 行和 `_so_basis_atoms` 在 19526 行,改呼叫 `_sa_is_code(q)`。這是 `_so_` 呼叫 `_sa_`,方向和原本的 `_sa_numbered` 一樣,沒有新增依賴。
- `_so_answer_target` 在 20763、20768 行,以及 `_sa_answer` 在 20929 行,改用 `_sd_asked_line`。這和 `_so_answer_target` 原本就用 `_sd_find_group`、`_sd_answers` 的做法相同(20759 行)。
- 原本散在三處的「問了什麼」那一行(`f"{_SD_ASKED}…)"`),現在收成同一個 `_sd_asked_line`。這是在把第二種寫法收掉。

**2. 命名與錯誤處理:大致對齊,有一處不一致。**
- 擋下時仍用 `_situation_rule_say(f"{why}。計劃沒有動")` 回傳,沒有變。
- `_so_basis_atoms` 新增的拒絕訊息(19527 行)沿用同函式裡 `(None, 原因)` 的格式。
- `_sa_is_code(q)` 吃的是 dict,同檔的 `_sa_only_codes(text)` 吃字串。`_sa_pick(q)` 在 20863 行附近已經收 dict,所以這樣命名與簽名不算偏離。
- 不一致之處見 F1。

**3. 第二種做法:沒有引入。**
- `_sa_numbered` 被換成 `_sa_is_code`,舊函式已刪,原檔再也找不到它,沒有並存。
- `_sa_only_codes` 改用既有的 `_SA_TEXT_MAX`(20818 行),和 `_sa_match` 在 20915 行的長度上限寫法一致。

## F1 `_sd_asked_line` 改成收字串後,清理責任落在呼叫端,三個呼叫端做法不同
severity: minor
blocking: 否
引句:「def _sd_asked_line(what):」
依據: file: `scripts/lumos:21484`(`_sd_row_text` 內建壓成一行並換全形)
- 新簽名的 docstring 說「要先壓成一行、方括號這類字換成全形」,但呼叫端只有一個做到。
- `_so_answer_target` 的第一處(20763 行)傳入 `_sd_row_text(...)`,有做壓縮與全形。
- 另外兩處傳入 `q["question"]` 和 `last["asked"]`,沒有再做壓縮與全形。這兩處改動前也是原樣拼接,行為沒變。
- 所以結構對,但新介面把清理推給呼叫端而沒有統一。判不準這是不是有意:題目在 `_sa_match` 載入時可能已經驗過。這一點交編排者定奪。

不對齊共 1 條
