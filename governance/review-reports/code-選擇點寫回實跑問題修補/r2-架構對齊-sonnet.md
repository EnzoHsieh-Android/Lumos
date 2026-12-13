severity: minor

這份修補大致跟鄰居寫法一致,只有兩處小差異。

**1. 分層與依賴方向:對齊。**
- 新函式 `_situation_rule_clause_lines` 放在 `_situation_rule_clause_line` 正上方,仍在選擇點寫回這一帶。
- 它只呼叫 `_note_lines` 和 `_clause_rows_noindex`。鄰居 `_situation_rule_tops` 也是這兩個,用法一樣:先 `_note_lines`,再 `_clause_rows_noindex`,最後濾掉 duplicate 和 shadowed。對照 `scripts/lumos:94740`。
- `_clause_rows_noindex` 的註解要求「全檔的空索引呼叫共用這一支」,新碼照做,沒有自己重建索引。對照 `scripts/lumos:15377`。
- 原本的 `_situation_rule_clause_line` 改成只包新函式,呼叫端 `scripts/lumos:94587` 和 `scripts/lumos:94788` 不用改。
- `_situation_rule_rank` 改呼叫新函式,沒有跨層直呼。

**2. 命名與錯誤處理:大致對齊,有兩處小差異。**
- 命名是 `_situation_rule_` 加名詞,複數形對單數形,跟同帶的 `_situation_rule_tops` 和 `_situation_rule_cand_list` 一致。
- 從 `_gov_row` 拿掉 `parent_cands` 沒有破壞型別表。`_GOV_FIELD_TYPES` 仍登記它(`scripts/lumos:20131`),事件寫入端 `scripts/lumos:87866` 照舊寫,只是統計讀帳不再帶出。
- 小差異 a1:`_situation_rule_clause_lines` 寫成 `if r.get("state") not in (...) and r["id"] not in out`,並用 `lines[...] if 0 < r["line"] <= len(lines) else None` 在越界時存 None。同檔 `scripts/lumos:86233` 的 `_kt_sit_..._calc` 是在條件裡先擋 `0 < r["line"] <= len(lines)`,越界就不收。新函式越界時會存 None,語意跟「不收」略有不同,但呼叫端 `.get` 後都當成沒有,結果相同。
- 小差異 a2:新函式的 docstring 把理由寫在函式內(「360 條要十幾秒;代碼審 r1」)。鄰居寫法是在 docstring 末尾用括號附「代碼審 rN」,新碼同樣放括號,對齊。這條不算差異。

**3. 第二種做法:大致沒有。**
- 沒有新讀檔或快取方式。排序仍用 `_rank_tokenize`,條款列仍用 `_clause_rows_noindex`。
- 新函式是「整份計劃一次建 id 到行的對照表」。鄰居 `scripts/lumos:86233` 也有類似的「id 到條款文字」對照表,但用途不同(那支存的是 `_clause_body_of` 的結果,並限制在驗收節內),所以不算重複造輪子。
- 小差異 a3:`_situation_rule_clause_lines` 加上 `_situation_rule_clause_line` 的兩層寫法,與 `_situation_rule_tops` 內自己重算 `rows` 的做法並存。`scripts/lumos:94761` 和 `scripts/lumos:94696` 各自內聯同一句 `[x for x in _clause_rows_noindex(text) if x.get("state") not in ("duplicate", "shadowed")]`。新函式是第四處重複這個過濾,沒有收斂成共用函式。這是同樣的做法再抄一份,沒有引入新做法,所以只算 minor。
- 測試方面,新案例用 `_load_lumos_inproc()`、`check(...)`、`_SUB_HEAD` 這些既有工具,風格跟 `t_situation_rule_rank` 同層。替換 `m._clause_rows_noindex` 來數呼叫次數,配合 try/finally 還原,與同檔其他猴子補丁一致。

### a1 同一句過濾條件在新函式中再抄一份
severity: minor
blocking: 否
引句:「if r.get("state") not in ("duplicate", "shadowed") and r["id"] not in out:」
佐證 file: `scripts/lumos:94696`、`scripts/lumos:94746`、`scripts/lumos:94761`(三處都內聯同一句 `state not in ("duplicate", "shadowed")` 的過濾,沒有共用的函式)

### a2 越界行號的處理跟鄰居不同
severity: minor
blocking: 否
引句:「out[r["id"]] = lines[r["line"] - 1] if 0 < r["line"] <= len(lines) else None」
佐證 file: `scripts/lumos:86233`(鄰居在條件裡先擋 `0 < r["line"] <= len(lines)`,越界就不收進結果)

不對齊共 2 條,其中 major 0 條
