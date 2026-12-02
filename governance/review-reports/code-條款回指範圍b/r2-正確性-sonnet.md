severity: minor

我跑了跟舊寫法逐字比對的實驗,沒有找到會讓既有計劃判定改變的缺陷。只有一條 minor。

## 驗證了什麼(都是我自己跑的)
- **G8 空白規則共用(`_strip_spans_ws`)**:對 30 萬筆隨機輸入,新 `_slot_strip_keys` 跟 a6074273a 的舊版輸出逐字相同,0 差異。輸入含反引號、全形、tab、`\xa0`、半形與全形標記、`[test:]`、換行。
- **G5 改寫成 bisect(`_scope_marks_strip`)**:同樣 30 萬筆,跟第一輪版本(d3f2971d6)逐字相同,0 差異。
- **`_scope_items` 一趟分節**:3 萬份隨機計劃,`section`、`seen`、各項的 `no/line/first/text` 跟第一輪版本一致。有差的只有 G2 刻意修的 `noclause` 反引號行為。
- **`_scope_cover_hints` 的差異**:只出現在 G6、G7 刻意改的地方(錯位標記新增 ⚠、`[noclause:` 反引號跳脫),沒有別的變動。
- **新舊互讀(沒寫標記的計劃)**:用 3 組隨機種子各 1.2 萬份,標記只放在反引號、圍欄、註解、大小寫變體、全形變體裡。對 a6074273a 比對下列項目,全部 0 差異:
  - `_clause_sha`、`_clause_body_of`、`_clause_block_sha`
  - `_choice_plan_sections`
  - `_choice_plan_view` 的 clauses、bound、expected、sections、block、all
  - `clause_bindings` 各列(除了新增的 scope、scope_bad 兩欄)
- **補標不動指紋**:6 種條款形式乘 4 種標記乘 4 種加法,共 2464 個組合,逐一比較補標前後的 `_clause_sha`、`_clause_block_sha` 與計劃視圖。形式含條列、編號、標題 `###`、粗體、表格列、全形空白,標記位置含行中、行尾、`[SN]` 後、標點前,空白含半形、tab、全形。標題形式的 `_choice_plan_sections` 節名也不變。152 個差異全是我把標記硬塞進 `[test:` 括號內,屬無意義輸入。
- **現有計劃有沒有自帶標記**:`docs` 只有 `條款回指範圍_計劃.md` 與 `規格閘.md` 出現 `[scope:` 或 `[noclause:`,沒有既有條款被改指紋。
- **效能**:8 萬個標記的單行、2 萬個範圍項加 2 萬條條款的 `_scope_cover` 與 `_spec_trace_scope` 都是線性。後者 2 萬項約 0.7 秒。
- **測試**:跑了配對案例列出的 `-k` 子集,全綠:
  - scope_marker_parsed 12、t_spec_gate_scope 70、t_spec_trace_scope 11、choice_points_scope 20、choice_scope 19
  - scope_tag_linear 13、scope_marks_strip_rule 20、nodehome_test_tag_strip_edges 22
  - `-k choice_test_order` 選中 0 個測試,被腳本視為失敗。是測試名沒有這個子字串,不是測試紅。G3 的 preserve 列沒有對應的既有測試,只能靠 `t_choice_points_scope_hint_route2` 間接守。

## 配對案例逐列
G1、G2、G4、G5、G6、G7、G8:行為與測試都對得上,沒有找到反例。
G3:路二走 `link_target` 與共用的 `_home_systems`,跟 `_choice_test_order` 同一套。如實自承的「家節點名那側改壞沒翻紅」我沒有重現,也沒有找到更壞的情形。

## C1 反引號夾在標記中間,讀端與剝除端不一致
severity: minor
blocking: 否
file: `scripts/lumos:13952`(`_scope_marks_strip`)與 `scripts/lumos:13985`(`_scope_marks_read` 讀的 `defined[cid][1]`,由 `_clause_visible` 把反引號段刪掉再拼接)

具體場景:條款行寫成 ``- [S1] 當 甲,系統應 乙 [scope`x`:1] [test:t_a]``(`[scope:` 與 `1]` 之間夾反引號,或 `[scope:`x`1]`)。

- 讀端:`_clause_rows_noindex` 回 `scope=[1]`、`scope_bad=[]`。因為 `_clause_visible` 把反引號段刪掉,字串拼成合格的 `[scope:1]`,範圍項 1 算被覆蓋,沒有任何 ⚠。
- 剝除端:`_scope_marks_strip` 用原行位置判斷,標記跨過隱藏區段所以不剝。留下的殘字進 `_clause_sha`。
- 重現結果:這行的 `_clause_sha` 是 c2215734,同一行拿掉那段是 1b974870。`_clause_block_sha` 也不同(ec5199bd 對 bec2a19f)。所以「補標不動指紋」對這種寫法不成立,補上去就讓既有的人裁事件與留痕對不上。
- 提示端沒補:`_scope_visible` 用 NUL 佔位而不是刪除,`_SCOPE_MARK_VARIANT_RE` 認不出,所以也不會印疑似變體 ⚠。
- 緩和:只有作者故意把反引號寫進標記中間才會發生。`[test:` 等既有標記讀端也有同樣的拼接,這是沿用的慣例,不是第二輪新引入的。
- 修法擇一:讀端改用 NUL 佔位,或把這種位置當疑似變體印 ⚠。

引句:「spans = sorted(mm.span() for rx in (_SCOPE_TAG_RE, _NOCLAUSE_TAG_RE) for mm in rx.finditer(line) if shown(*mm.span()))」

## 圖譜鏡頭(固定席必答)
- 我沒有讀 `scope-lens-r2.txt`,沒有逐節點判。
- 能確認的是:被審 diff 沒動 `_slot_strip_keys` 的既有輸出(30 萬筆比對)。
- 能確認的是:被審 diff 沒動沒寫標記的計劃的指紋、計劃視圖與人裁比對(見上面新舊互讀)。
- `_choice_test_order` 只把內聯集合換成共用的 `_home_systems`,語意相同。

我的臨時目錄 `/private/tmp/lumos-seat-work/code-條款回指範圍b/正確性-sonnet` 已刪除。

最嚴重 severity:minor;blocking 共 0 條
