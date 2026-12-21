severity: minor

我只讀、不改 repo。對照用的是修後版 `5ead3df36` 的 `scripts/lumos`,舊版是 `2d4de6fa0`。下面的行號都是修後版的行號。

### F1 `_tg_present_other` 把「整段本體剩下的文字」連同已清空字串的版本餵給 `_tg_call_scan`,鄰居都是餵「一句斷言、保留字串」
severity: minor
blocking: 否
引句:「name, args, _chain, end = _tg_call_scan(raw[m.start():])」
file: `scripts/lumos:70157`(鄰居 `_tg_present_stmt` 在 `scripts/lumos:70201` 餵單句 `text`)
依據: file: `scripts/lumos:70234`(呼叫端 `_tg_presence_only` 在 70236 另備 `kraw = _tg_strip(f["raw"], keep_strings=True)` 給逐句判斷用)
歸因:有證據的修復回歸(修前是一條 regex 的 `.search`,沒有這個呼叫)
- **輸入單位不同**:同族的 `_tg_present_stmt`(70201)、`_tg_call_parts` 的各呼叫端(70118、70262、70295、70411)都傳切句後的單一句。這裡每中一個 `check(` 或 `expect(`,就把「從那裡到本體結尾」整段交給 `_tg_call_scan`。它每次呼叫都會對整段做 `_tg_strip` 和 `_rg_bracket_map`(69369–69371)。
- **文字版本不同**:傳進去的是 `_tg_presence_only` 在 70234 剝過字串的版本(字串換成空白)。`_tg_present_args`(70169)靠 `_TG_LIT_PAT` 認字串常值訊息,對空白認不得。鄰居拿到的是保留字串的版本。
- **入口沒繞過**:`_tg_call_scan`、`_tg_present_args`、`_tg_present_cond` 都是既有 helper,所以結構上沒有繞過入口。
- **我沒量本體很大、`check(` 很多時的耗時**,這屬於效能鏡頭,不是架構對齊。

### F2 試過的輸入改成「有 → 才只用 → 切、否則用 `_CHOICE_LAYER_TRIED_ARROW_RE` 切」,多了一條內嵌的第二種切法
severity: minor
blocking: 否
引句:「segs = [re.sub(r"\s", "", x) for x in (t.split("→") if "→" in t else _CHOICE_LAYER_TRIED_ARROW_RE.split(t))]」
file: `scripts/lumos:101696`(常數 `_CHOICE_LAYER_TRIED_ARROW_RE` 在 `scripts/lumos:101676`)
依據: file: `scripts/lumos:101676`
歸因:有證據的修復回歸(修前是 `_CHOICE_LAYER_TRIED_ARROW_RE.split(t)` 單一路徑,2d4de6fa0 的 101681 行)
- 常數 `_CHOICE_LAYER_TRIED_ARROW_RE = r"→|->"` 現在只剩「整項沒有 →」時才會走到,效果等於 `t.split("->")`。常數名與註解(「→ 或 ->」)沒跟著改。
- 全檔 grep 沒有別處做「優先 → 再 ->」的切法,也沒有可共用的 helper,所以這是新寫的切段規則,同一個常數同時掛著兩種語意。
- 結構(同檔、同函式內、錯誤回 `[句子]` 清單)跟鄰居一致,只是切段規則寫在行內,沒有命名。

## 三問

1. **分層與依賴方向**:`_tg_present_other` 放在 test-guard 的 `tq/presence-only` 區塊(70154),緊接在 `_TG_PRESENT_OTHER` 常數之後。它被 `_tg_presence_only`(70234)呼叫,它呼叫 `_tg_call_scan`(70157)、`_tg_present_args`(70159)、`_tg_present_cond`(70159)。方向跟 `_tg_present_stmt` 一致,沒有繞過既有入口去直接做底層的事。它是插在兩段常數之間(後面緊接 `_TG_HINT_RULES` 與 `_TG_HINT_EXTS`),不像鄰居把常數集中在函式之前。這是位置問題,不是結構問題,所以不列 finding。`_choice_layer_tried_errs` 沒動位置。
2. **命名與錯誤處理**:`_tg_present_other` 回 bool,命名跟 `_tg_present_stmt`、`_tg_present_infix`、`_tg_presence_only` 同族,一致。`_choice_layer_tried_errs` 仍回錯誤句清單。新增的訊息尾巴接在既有 `{how}` 之後,形式跟鄰居一樣,沒有改印 stderr 或改回傳形狀。`_CHOICE_LAYER_ANSWER` 範本多的那句,放在第 4 層那一行括號內,跟既有 `例 …` 的寫法同形式。
3. **第二種做法**:grep 同檔,拆呼叫用的是既有的 `_tg_call_scan`,拆括號沒有自寫。判 check 條件用的是既有的 `_tg_present_args` 加 `_tg_present_cond`。這幾處「改用既有 helper」是真的用了,語意也一樣,只有 F1 說的輸入單位與字串版本不同。唯一的新做法是 F2 的行內優先箭頭切段。

## 修補三問(架構面)
- ① **上一輪不一致的修復證據**:r2 架構對齊席回報 `findings=0`、`severity=clean`(`docs/.canary-log.jsonl` r2 那筆),所以沒有未修的架構面原問題。本輪改動是 r2 正確性席 F1、F2 的修補,不是架構面的。
- ② **相鄰呼叫路徑是否仍一致**:`_tg_presence_only` 其餘部分(逐句走 `_tg_present_infix` 或 `_tg_present_stmt`)沒變,仍一致。`_choice_layer_tried_errs` 之後的「改壞前後相同」與「重複」檢查沒變。
- ③ **新發現的不一致在修前是否已存在**:F1 和 F2 在修前版本(`2d4de6fa0`)都不存在。修前的 `_TG_PRESENT_OTHER.search(...)`(70220)是一條 regex,切段是單一的 `_CHOICE_LAYER_TRIED_ARROW_RE.split(t)`(101681)。

## 固定席筆記與架構相關
LUMOS-LENS 這次沒附固定席節點,沒有可逐條判的筆記。計劃第 16 點「跟 test-guard 既有切法 `_tg_statement_spans` 與拆呼叫 `_tg_call_parts` 同一份」這句,F1 的輸入單位差異是唯一對不上的地方。

不對齊共 2 條,其中 major 0 條
總結:最高等級 minor。
