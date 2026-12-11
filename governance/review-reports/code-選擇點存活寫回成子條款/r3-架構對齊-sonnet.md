severity: minor

**1. 分層與依賴方向**
這輪沒有跨層直呼,也沒有新的第二套做法。

- `_situation_rule_point_parent` 呼叫 `_situation_rule_cands_reach` 或 `_situation_rule_cands_scope`,再交給 `_situation_rule_parent_auto`。這個方向沒變,跟 situation-rule 同族一致。
- `_situation_rule_cands_scope` 用的 `_impact_home_map`、`_home_systems`、`_scope_items`、`_clause_top_parent` 都是既有函式。
- `_clause_lazy_line` 新加的分隔線排除,重用同檔的 `_THEMATIC_BREAK_RE` 和 `_list_item_col`。這跟 `_list_item_col` 本身的做法一致,沒有另寫一條規則。
- 插入後自我檢查拿掉條款指紋,只是縮小檢查項目,沒有新增做法。
- 排序鍵改回行內寫法,跟同檔既有寫法一致。例如 `scripts/lumos:15437` 用 `key=lambda x: int(x[1:]) if x[1:].isdigit() else 0`,`scripts/lumos:17308` 和 `scripts/lumos:88752` 用 `int(c[1:])`。同檔沒有同功能的具名鍵函式,所以這輪不是引入第二種做法,而是移除一個。
- 測試用「暫時換掉 `m._clause_rows_noindex`,`try/finally` 還原」,跟同函式內既有的 `m._clause_parents = fake` 寫法一樣。

**2. 命名與錯誤處理**

- 候選函式的狀態碼回到字串碼。同族的 `_situation_rule_cands_reach` 已經回 `"ok"`、`"none"`、`"truncated"`、`"bad"`。新增的 `"no-clause"` 用連字號,跟同檔 `"no-verdict"`、`"no-config"`、`"no-source"` 的命名一致。
- `_SR_CAND_LABELS` 的名字符合 `_SR_*` 常數前綴,旁邊有註解說明用途。但鍵是布林(`{False: …, True: …}`),見 F1。
- 參數 `scope`(布林)改成往下傳,這個名字在 `_situation_rule_parent_auto` 的舊程式碼裡本來就是布林區域變數。同一個函式裡 `x.get("scope")` 是清單,各自在自己的作用域,不當不一致列出。

**3. 第二種做法**
沒有新增。我開了同檔的下列既有函式對照,都沒有同功能卻另寫的情形。

- 具名排序鍵 `_sr_cid_key` 已被刪掉,改回既有的行內寫法。
- 常數 `_SR_SCOPE_NO_CLAUSE` 已刪,改用狀態碼 `st == "no-clause"` 判斷,跟同族「用狀態碼字串回報」一致。
- 分隔線判定沿用 `_THEMATIC_BREAK_RE`,沒有新寫正規式。

### F1 標籤表用布林當鍵,同檔既有的標籤表都用字串鍵
severity: minor
blocking: 否
引句:「_SR_CAND_LABELS = {False: "覆蓋回指列的經過條款", True: "計劃範圍對到的條款"}」
既有做法:
- file: `scripts/lumos:25599`,`_RETRO_STATE_LABEL` 的鍵是狀態字串。
- file: `scripts/lumos:45126`,`_ROLE_LABEL` 的鍵是字串。
- file: `scripts/lumos:36759`,`_PQ_LABEL` 的鍵是字串。
- file: `scripts/lumos:41664`,`_REQUIREMENT_LABEL` 的鍵是字串。

為什麼算不一致:`*_LABEL(S)` 常數表在同檔慣例裡都是「字串碼 → 顯示文字」。這張表改用 `True`/`False` 當鍵,呼叫端必須寫 `_SR_CAND_LABELS[scope]` 和 `_SR_CAND_LABELS[bool(scope)]`,讀的人要記住鍵的語意(註解寫「鍵:是不是計劃範圍」)。結構本身是對的,只是鍵的形態跟鄰居不同。

不對齊共 1 條,其中 major 0 條

臨時目錄我沒有建立,所以沒有可刪的東西,照派工詞那一整行不需要執行。
