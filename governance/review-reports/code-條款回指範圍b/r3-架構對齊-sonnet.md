severity: major

派工詞提到的鎖檔 `…/f1b35f5637767d89896cdeed986e7abf9198ad7427f066add2df037e48d30bea.json.warming` 不存在(cat 回「No such file」),所以沒有鎖要處理,我也沒刪任何鎖。審的是 d74fc0b63 的 `scripts/lumos`,我把它放在臨時目錄跑實驗,審完已刪。

先答你點名的四件事:
- **`_scope_mark_spans` 的判法統一**:`[scope:]` 這條路已統一成一套。讀(`_scope_marks_read`)、剝(`_scope_marks_strip`)、變體(`_scope_mark_variants`)、錯位提醒都走 `_scope_mark_spans`。我對 3 萬行隨機組合的行跑了讀與剝的一致檢查,讀到算數的標記剝除端都有剝,零不一致。`[noclause:]` 讀回理由那條路沒統一,見 A1。
- **`_clause_rows_noindex(defined_only=True)`**:設計跟鄰居一致。舊寫法 7 處裡 6 處帶 `if r.get("defined")`,所以預設 `True`;只有 `_ns_clause_rows` 需要未定義引用,明傳 `False`。我逐一對照改動前後 5 個呼叫端的過濾條件,行為沒變。只有 A2 一處舊寫法漏改。
- **`_choice_seg_fill` 交出 `sc["ctx"]`**:這是 `_choice_seg_fill` 往 `sc` 字典寫入的做法,同函式內 `sc["blobs"]` 已是同一個做法(它先查再快取進 `sc`)。跟 `reach_out`、`scope_out` 的差別是,後兩者是呼叫端另傳進來的出參字典。這裡 `sc` 本來就是共用的狀態載體,不算第二種做法,不列 finding。
- **`_home_systems`**:呼叫端(`_choice_test_order`、範圍提示路二、`_choice_scope_hint`)都共用它,沒有殘留舊寫法。

## A1 `[noclause:理由]` 的讀取沒走 `_scope_mark_spans`,同一個標記被判成「算數」又被印成「寫歪不算數」
severity: major
blocking: 是
file: `scripts/lumos:15365`(`_scope_items`);對照 `scripts/lumos:13974`(`_scope_mark_spans`)、`scripts/lumos:15402`(`_scope_cover_hints`)

`[scope:]` 已統一用 `_scope_mark_spans`,但讀 `[noclause:]` 理由改走 `_clause_visible(ln)` 再用 `_NOCLAUSE_TAG_RE` 掃,這是第二套判法。`_clause_visible` 把反引號段整段刪掉,所以標記中間夾了反引號段時,在刪過的字上看起來是合格標記。`_scope_mark_spans` 的判法是形狀跟反引號段重疊就不算標記。

重現(`python3.14 -I`,載入 d74fc0b63 的 `scripts/lumos`):

```
plan = "---\ntype: project\n---\n# x\n\n## 範圍\n\n1. 範圍項一 [noclause:這個理由夠長了好`x`字字字字]\n\n## 驗收條款\n\n- [S1] 做某事 [test:t_a]\n"
_scope_mark_spans(那行)      -> []                 (當變體)
_scope_marks_strip(那行)     -> 原樣沒剝
_scope_items(plan)["items"]  -> noclause='這個理由夠長了好字字字字' (算數)
_scope_cover(plan)["problems"] -> []               (範圍項 1 被當成已免條款,不擋)
_scope_cover(plan)["hints"]    -> ['… 第 8 行:[noclause:這個理由夠長了好`x`字字字字] 像免條款標記但寫歪了,不算數']
```

後果有兩個。
1. 作者看到提醒說「不算數」,實際上它已經讓這個範圍項過了覆蓋檢查,新計劃也不會被擋。
2. 這是 r2 C1 想收掉的同一種「讀端與剝除端各判各的」。

`_scope_items` 把 `first`(範圍項的第一行文字)改成 `_scope_marks_strip` 的結果,同一個函式裡 `noclause` 與 `first` 就是兩種判法。

修法:`reasons` 改成從 `_scope_mark_spans(ln)` 取 `kind == "noclause"` 的 span,取 `ln[a+10:b-1]`。

引句:「reasons = [mm.group(0)[10:-1].replace("\0", "") for mm in _NOCLAUSE_TAG_RE.finditer(vis)]」

## A2 `_situation_rule_insert` 內還留著一份空索引呼叫的舊寫法
severity: minor
blocking: 否
file: `scripts/lumos:78516-78517`(d74fc0b63 的 `_situation_rule_insert`,內部區域函式 `defined(t)`;這段沒在 diff 裡,只有 `r3-A.patch:396` 的 docstring 在 diff 內)

這個函式裡的 `defined(t)` 還是 `[r for r in clause_bindings(t, {}, None, lambda _p: set(), lambda _p: "") if r.get("defined")]`。這正是 `_clause_rows_noindex(t)` 的預設行為,上一輪點名要推廣的其他 7 處都改了,只漏這一處。`_clause_rows_noindex` 的 docstring 寫「全檔的空索引呼叫共用這一支」,所以是內部不一致。目前沒有行為差異,維護風險是以後有人改空索引的建法時漏掉這一處。

引句:「全檔的空索引呼叫共用這一支,不各寫一份(條款回指範圍_計劃 範圍 1;代碼審 r2 A2)。」

最嚴重 severity:major;blocking 共 1 條
