severity: minor

### F1 配不上的括號改成「跳過這個呼叫」,跟同族「退到預設值繼續走」不一樣
severity: minor
blocking: 否
引句:「        if close is None:               # 括號沒配上(編譯不過的本體):不當成驗值」
file: `scripts/lumos:70161`(同族鄰居 `_tg_call_scan`:`scripts/lumos:69372` 用 `br.get(m.end() - 1, len(stmt))`;`_tg_conditional` 的括號查詢:`scripts/lumos:69259` 用 `.get(p, -1)`)
依據: file: `scripts/lumos:69372`
歸因:有證據的修復回歸(修前 `_tg_present_other` 直接把整段交給 `_tg_call_scan`,配不上時由它的預設值 `len(stmt)` 接手;新增的 `continue` 是這輪才有的)
- 同檔其他查括號表的地方,查不到都退到哨兵值(`len(stmt)`、`-1`、`opener`)後繼續走。新碼是 `None` 加 `continue`,直接略過這個命中。
- 行為也跟著變。修前 `check(` 沒配上,會用「到結尾」當引數算,多半回 True,整支不當有值。修後略過,這個 `check(` 就不擋,整支可能被列成只檢查有值。方向從少報變多報。
- 結構上沒有第二種做法,所以只列 minor。要對齊的話,改用 `br.get(m.end() - 1, len(st))` 退到預設值,讓 `_tg_call_scan` 照舊接手。

### 三問

**1. 分層與依賴方向。**
- `_tg_present_other` 仍在 `scripts/lumos:70155`,跟 `_tg_present_args`、`_tg_present_cond`、`_tg_present_stmt` 同一排。
- 它由 `_tg_presence_only`(`scripts/lumos:70237`)呼叫,往下用 `_rg_bracket_map`(`scripts/lumos:66039`)和 `_tg_call_scan`(`scripts/lumos:69364`),沒有繞過入口。
- `_tg_presence_only` 先算 `kraw` 再呼叫。`kraw = _tg_strip(f["raw"], keep_strings=True)` 跟 `_tg_fn_findings` 在 `scripts/lumos:70612` 的做法同一種,沒問題。
- 原有、不是這輪造成的一點:`_tg_presence_only` 和 `_tg_present_other` 用的 `_tg_strip(f["raw"])`,同族的 `_tg_conditional`、`_tg_dangling`、`_tg_self_compare` 用的是 `f["mbody"]`。兩邊在跨函式的註解或字串起頭時,不保證完全一樣。修前就這樣,這輪沒碰,⚠ 交編排者決定要不要另開。

**2. 命名與錯誤處理。**
- `st`、`kraw`、`br`、`close` 這些名字跟 `_tg_call_scan`、`_tg_statement_spans` 同一套。`_TG_PRESENT_BLOCK` 沿用 `_TG_PRESENT_*` 前綴。
- 回傳照舊是 bool。
- 錯誤處理只有 F1 那一處不同。

**3. 第二種做法。**
- 「一次算括號表、之後只查」跟 `_tg_statement_spans`(`scripts/lumos:69301`)、`_tg_conditional`(`scripts/lumos:70589`)的寫法一致,配括號也只用 `_rg_bracket_map`,沒有自寫拆括號。
- 每個呼叫交給 `_tg_call_scan` 拆自己那一段,跟 `_tg_present_stmt` 對每句做的事是同一種。`_tg_call_scan` 內部會在那一段上再算一次括號表,多算但不是另一套做法。
- `_tg_present_args` 多認 lambda 和 `lazyMessage =`,是在既有 helper 上加條件,沒另開一支。
- `_TG_PRESENT_OTHER` 的泛型寫法 `(?:<[^>()]*>)?` 跟 `_tg_call_scan` 內的是同一個字面樣式,抄了一份。同檔沒有現成的共用常數,所以不算第二種做法。
- 「是 lambda 引數」在 `expect` 那段寫成 `args[1].strip().startswith("{")`,在 `_tg_present_args` 寫成 `args[-1].startswith("{")`。寫法不同,但檔內沒有現成 helper,純風格,不列。
- `_choice_layer_tried_errs`(`scripts/lumos:101703`)改成 `t.split("→" if "→" in t else "->")`,刪掉 `_CHOICE_LAYER_TRIED_ARROW_RE`。
  - 這跟修前語意完全相同:沒有 `→` 時,`re.split(r"→|->")` 就等於 `split("->")`。
  - 沒有引入新做法,這個函式本來就用字串切法,同檔也有直接 `split` 的用法。
- 修補沒有宣稱「改用既有 helper」,所以這項不用核對。

### 修補三問
- **① 原問題(r3 的兩條 minor)的修復證據:**
  - 效能那條有證據:新增測試「夾 999 句 `check(x != null)`,判讀耗時不超過只切句的 3 倍」,在 `scripts/test_lumos.py` 的 `t_tq_guard_presence_detect`。計劃的 S12 與預期值表也補了。修法確實改成括號表算一次,指到 `_rg_bracket_map` 這個既有入口。
  - 箭頭常數那條:沒有新測試,證據只有「改前改後語意相同」這個等價推理。我認為夠用,因為行為不變。
- **② 修補處的相鄰呼叫路徑是否仍跟鄰居一致:** 一致,只有 F1 的哨兵值例外。
- **③ 新發現的不一致在修前是否已存在:**
  - F1 是新增的,修前沒有。
  - `_tg_strip(f["raw"])` 對 `f["mbody"]` 那一點,修前就在,屬原有漏查,未判定要不要處理。

### 固定席筆記與架構相關的逐條判
- 派工詞沒附固定席節點(鏡頭計算超時),這項無可判。
- 圖譜筆記 `Systems/test-guard.md` 新增的 PITFALL 行有 `[出處:]`、`[根因:]`、`[test:]`,格式對。它引用的「單行上限之內仍有三種乘積形狀」在同檔存在。
- 計劃、Verification、test-guard 三處的描述跟程式一致。

不對齊共 1 條,其中 major 0 條
總結:最高等級 minor。
