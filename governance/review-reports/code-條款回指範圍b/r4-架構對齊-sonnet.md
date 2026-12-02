severity: minor

我只動了唯讀查證,沒有改 repo 的檔。派工詞要我檢查的鎖檔 `…739707.json.warming` 不存在(`ls` 與 `cat` 都回「沒有這個檔」),沒有東西可刪也沒有東西要判。

## 逐題答覆

**1. 免條款與範圍標記是不是只剩一套判法:對齊,沒有殘留第二套。**
- `_SCOPE_TAG_RE` 與 `_NOCLAUSE_TAG_RE` 在整支 `scripts/lumos` 只被 `_scope_mark_spans`(13979)用到。
- 剝除(`_scope_marks_strip`,13958)、讀回指(`_scope_marks_read`,14042)、讀免條款理由(`_scope_item_new`,15439)、疑似變體(`_scope_mark_variants`,14061)、錯位提醒(`_scope_cover_hints`,15468)全部經它。
- 條款指紋(14522)、條款正文(14079)、判讀依據(81999、82006、82033)都走 `_scope_marks_strip`。
- 讀端沒有自己再寫一份正則。

**2. `_scope_fields` 的排序加二分,跟既有做法是不是同一套:不是同一套,但也共用不了,不算 major。**
- `_scope_marks_strip` 只是把 spans 交給共用的 `_strip_spans_ws`(4950),沒有自己的二分。
- 既有的二分判位置工具是 `_in_spans`(4589)。它的前提是「區段不重疊」,只判單一點。
- `_scope_fields` 的欄位區段會互相包含,要用前綴最大值,所以套不上 `_in_spans`。
- `_scope_shown_fn`(13966)判的是「一段範圍跟隱藏區段有沒有重疊」,語意跟 `_in_spans` 的單點不同。
- 結論:這是同一個專案慣例(bisect 加線性時間)的兩個不同語意版本。我找不到可以抽成共用的函式。

**3. `_scope_cover_since` 的覆寫驗法,跟 `_plan_sources_since` 一致嗎:骨架一致,只有一處刻意不同。**
- 一致的部分:環境變數覆寫、模組層級 `_SCOPE_COVER_SINCE_TOLD` 集合讓同一個值只往 stderr 講一次、訊息前綴 `[lumos]`、寫法註明同 `_plan_sources_since`。
- 專案裡已有第三份同樣寫法的鄰居 `_kt_sit_spec_since`(76831),所以這是第四份,沒有引入新做法。
- 不同的是驗值方式:鄰居用 `_DAY_RE.fullmatch`(用 `\d`、不驗月日),這裡改用 `date.fromisoformat` 轉回去逐字比對。註解已寫明原因(全形數字、假日期),是有理由的收緊。
- 另一個差別是不合格的值:`_plan_sources_since` 與 `_expected_since` 是無聲退回預設,這裡會多講一次 stderr。我判定是改善、不是第二種做法。

**4. 拆出的四支小函式命名與切法跟鄰居一致嗎:一致。**
- `_scope_pick_section`、`_scope_item_new`、`_choice_scope_route1`、`_choice_scope_route2` 都是前綴加動詞或序號,跟專案已有的 `_secev_mainline_pick`、`_summary_line_pick_err`、`_lint_new_guard_new`、`_e2e_case_new` 同型。
- 每支都在 docstring 寫明「從 X 拆出」。
- 呼叫端只在父函式內,沒有跨層直呼。

**5. `_clause_rows_noindex` 還有沒有漏掉的空索引直呼:沒有。**
- 整支檔只剩 14718 一處 `clause_bindings(text, {}, None, lambda _p: set(), …)`,就是這支函式自己。
- 其餘 14724、14754、15489、15554、15604、18053、54476、77615、78541、78583、78597、80579、83656 全部走它。

## Finding

## A1 `_scope_visible` 是沒有呼叫端的殘留函式
severity: minor
blocking: 否
file: `scripts/lumos:14022`。整支檔與 r4-snapshot 只有定義、零呼叫。
場景:
- 第三輪把標記的看得見判斷收斂到 `_scope_shown_fn` / `_scope_mark_spans`,這支舊的 `_inline_blank` 判法沒有一起刪。
- 讀的人會誤以為還有第二套「看得見」的判法可用。
- 它也不在測試裡,改壞了沒有東西會紅。
引句:「一行看得見的字(反引號 span、未閉合反引號之後換成 \\0,位置不動):辨認標記用。」

## 三問總結
- 分層與依賴方向:對齊,沒有跨層直呼。
- 命名與錯誤處理:對齊。
- 第二種做法:沒有。

不對齊共 1 條,其中 major 0 條

最嚴重 severity:minor;blocking 共 0 條
