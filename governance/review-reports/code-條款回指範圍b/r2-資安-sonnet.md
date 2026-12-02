severity: clean

資安-sonnet(字母 S)這一包沒有交出任何 finding。

審查範圍:r2-snapshot.patch 全份,其中 scripts/lumos 全部讀過。我另外在 a253b25e2 的 scripts/lumos 上對新函式餵了病態輸入。

**外來輸入的出口**(攻擊者是計劃筆記作者,他能控制標記內容、範圍項文字、連結文字)
- 範圍覆蓋與 spec-trace 人讀版:
  - 計劃文字都先過 `_scope_show`,也就是 `_kill_esc(hidden=True, wide=True)` 加截長(30、40、80、200 字)。
  - `_spec_trace_scope_lines` 的錯誤原因和免條款理由也走同一條。
  - 直接印出的只有條款號(`S\d+`)、整數(最多 6 位)、以及只認 `範圍` 或 `做法` 的固定標題。
- 選擇點存活行的範圍提示:
  - 計劃名過 `_kill_esc(_choice_plan_short(plan))`。
  - 路一的 `c.split("#S")` 取到的計劃,先要是進行中計劃(`plan in live`)才會被讀,所以帳上字串造不出路徑穿越。
  - 路二用 `link_target(WIKILINK_RE…)` 正規化,只拿來做集合交集,不會被印出或拿去讀檔。
- scope-missing 治理帳:
  - 欄位只有 `plan`、`stage`、`fp`,加上 note。
  - note 是 `[:300]`(推送路徑 `why[:400]`)截過的,內容來自上面已跳脫的 probs。
  - `rel` 沒跳脫,但這和 sources-missing 同一個慣例,檔名來自 git 追蹤的路徑。
- spec-trace JSON:`scope_items` 的 noclause 理由和 `scope_error` 走 `json.dumps(ensure_ascii=False)`,沒有用 `_json_text_escaped`。同一支 JSON 已有 `manual` 等欄位用同樣寫法,而且威脅模型把外來文字回顯算作範圍外,所以我不報。

**新的 git 或子程序呼叫**
- 沒有新增。
- `_plan_sources_is_new(since=…)` 沿用既有的 git 呼叫。
- `_spec_gate_push_scope` 讀計劃檔的方式和 `_spec_gate_push_sources` 逐行相同。

**環境變數 `LUMOS_SCOPE_COVER_SINCE`**
- 殘留的值會讓範圍覆蓋延後生效,但覆寫生效時會往 stderr 講一次。
- 推送路徑只在真的要擋(`probs` 非空、範圍節存在)時才呼叫 `_scope_cover_since`,所以殘留的環境值剛好在它起作用時被點名,守衛不會靜默走過。

**正則與掃描**
- 我對 `_scope_marks_strip`、`_scope_marks_read`、`_scope_mark_variants` 餵了 6 萬次重複的病態輸入,涵蓋:
  - 未收尾的 `[scope:` 與 `[manual:`
  - 全形括號變體
  - 方括號後接大量空白
  - 反引號夾標記
  - 6 萬個合格標記
- 只有一個慢案例:`[manual:` 重複 6 萬次且不收尾,`_scope_marks_read` 約 87 秒,平方時間。
  - 原因是新函式裡的 `re.sub(r"\[manual[:：][^\]]*\]","",t)`,同型的 `MANUAL_REF_RE` 與 `_clause_body_of` 裡的 `[manual:…]` 剝除是既有寫法。
  - 這是資源耗盡,工具鏈資安範圍明寫歸資源席、資安席不報。
  - 我也沒有講得出「誰、送什麼、拿到什麼」的資安攻擊路徑,所以不標。
  - 資源席若尚未提過,可以請編排者轉給它。
- 其餘輸入都在 0.3 秒內,`_scope_marks_strip` 的 bisect 和 `_strip_spans_ws` 線性化沒有病態。

**指紋與標記剝除**
- `[scope:…]` 的值不跨方括號,所以不能吞掉後面的 `[test:]`。
- 值裡的自由文字不計入條款指紋,這是「補標不動指紋」的設計。
- 作者要藉此改條款語意,得先把文字從正文挪進標記,但那樣正文指紋會變,繞不過去,我沒找到可用的攻擊路徑。

**一個帶過的小點**:`_spec_trace_scope_lines` 的 `err` 欄位是例外訊息截 200 字後經 `_scope_show` 印出,內容安全。

臨時檔(scratchpad 裡的 `s_perf.py` 與 `lumos_r2.py`)已刪。

最嚴重 severity:clean;blocking 共 0 條
