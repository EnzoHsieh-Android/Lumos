severity: major

固定席節點(`lumos-cli-read`、`guard-kill`、`bound-tests-gate`、`lumos-cli-lifecycle`、`測試假綠形態`、`pitfalls-code-loop`、`design-loop`、`loop-convergence-recording`)都不受影響。r3-A 沒動各節點綁的 `[test:]`,動的是規格閘與選擇點的新增區塊,沒碰那些 `★INVARIANT★` 宣稱的行為。`design-loop` 只改了說明。殘留問答那一條鏡頭說算不出來,我也沒有可對的資料,所以只能回答:這份 diff 沒有動 `governance/residual-index.json`,我沒看到換編號或改字重問的證據。

## C1 免條款標記夾反引號:讀端認、提醒端說不算數,規格閘因此放行
severity: major
blocking: 是
file: `scripts/lumos:15363-15367`(`_scope_items`)對照 `scripts/lumos:13974-13982`(`_scope_mark_spans`)與 `scripts/lumos:15402-15428`(`_scope_cover_hints`)

這一輪把讀回指、剝除、疑似變體、錯位提醒統一到 `_scope_mark_spans`。範圍項的 `[noclause:]` 沒有納入。`_scope_items` 先用 `_clause_visible` 把反引號段整段刪掉,再對刪完的字串跑 `_NOCLAUSE_TAG_RE`。標記頭尾夾著反引號的寫法因此被當成合格的免條款。

同一份計劃裡,`_scope_mark_variants` 對同一個位置判成「像免條款標記但寫歪了,不算數」。同一個輸入得到兩個互相矛盾的結果。

場景(新計劃,`## 範圍` 有 `1. 項目甲 [noclause`x`:理由理由理由]` 和 `2. 項目乙`,條款只有 `- [S1] 條款 [scope:2] [test:t_a]`):
- `_scope_items` 回 `noclause='理由理由理由'`,`bad=None`。
- `_scope_cover(text)["problems"]` 是 `[]`。範圍項 1 沒有任何條款,卻被判為已涵蓋,規格閘與推送前都放行。
- 同一次呼叫的 `hints` 印「⚠ 第 8 行:[noclause`x`:理由理由理由] 像免條款標記但寫歪了,不算數」。
- `[noclause:`x`理由理由理由]`、`[noclause:這`x`是理由理由]` 的結果一樣。
- 對照 `[scope`x`:1]`:預期值表 S10 要求「不算回指、範圍項照樣判沒條款」。免條款這邊沒有對應的守衛。

重現:以 SourceFileLoader 載入 `scripts/lumos` 後,對上述文字呼叫 `_scope_cover(text)`,problems 為空。

測試抓不住:`t_spec_gate_scope_marker_variants`、`t_spec_gate_scope_bad_marker`、`t_spec_gate_scope_noclause` 全綠。S10 的測試只覆蓋 `[scope`。

引句:「reasons = [mm.group(0)[10:-1].replace("\0", "") for mm in _NOCLAUSE_TAG_RE.finditer(vis)]」

## C2 錯位提醒仍用 NUL 遮罩字串找標記,跟統一判法不一致
severity: minor
blocking: 否
file: `scripts/lumos:15409`(`_scope_cover_hints`)

定義行上,`[test:…]` 括號裡的 `[scope:1`x`]` 被 `_scope_mark_spans` 判為不是合格標記,疑似變體也印了一行。錯位提醒卻改拿 `_scope_visible(ln)` 遮罩後的字串(反引號段換成 NUL)去跑 `_SCOPE_TAG_RE`。結果是同一個位置印兩行 ⚠,第二行 `[scope:1] 寫在其他標記的括號裡` 的文字是原行裡不存在的(NUL 被 `_scope_show` 吃掉)。

重現:`- [S1] 條款 [test:t_a [scope:1`x`]]`,`_scope_cover_hints` 印出「像範圍回指但寫歪了」與「[scope:1] 寫在其他標記的括號裡」兩行。只影響提醒文字,不改 rc。

引句:「for im in INV_TAG_RE.finditer(vis) if not im.group(0).startswith("[manual") for sm in _SCOPE_TAG_RE.finditer(im.group(0))」

## 驗收結果

**判法一致性**
- 22 種輸入我逐個比對了讀、剝、變體三處。輸入涵蓋合格標記、夾反引號、沒收尾、全形與大小寫、`[test:]` 與 `[manual:]` 括號裡、雙反引號、未閉合反引號、同行兩個標記。
- 合格標記三處一致。夾反引號的三種位置都是不讀、不剝、印疑似變體。
- 錯位提醒只有 C2 那一種例外。
- `[manual:看 [scope:1] 結果]` 內的標記,讀端不讀、剝除端會剝。這跟舊版剝除規則一致,也是計劃寫明的刻意行為。

**`clause_bindings` 讀定義行原文**
- 沒標記的行不會多出 scope 內容,`_clause_sha`、`_clause_block_sha` 與 `_scope_marks_strip` 的輸出都等於原行。
- 我另外在 `a6074273a` 的 `docs` 與 `skills` 全樹搜了一遍,沒有計劃在條款行寫未包反引號的 `[scope:` 或 `[noclause`。
- 注意:`[test:t_a [scope:1]]` 這種寫法,refs 會讀成 `t_a [scope:1`,但指紋剝掉了 `[scope:1]`。這是作者寫錯位置的情況,提醒端有告知,我不另列。

**`_clause_rows_noindex(defined_only=…)` 四個呼叫端**
- `_expected_clause_sets`、`_spec_gate_ruled_events`、`_situation_rule_same_clause`、`_situation_rule_clause_line`、`_choice_bound_names`、`_kt_sit_plan_clauses` 都改成只回已定義列,等於原本各自的過濾。
- `_ns_clause_rows` 用 `defined_only=False`,行為等於原本。
- 對照 diff 的舊行,我沒找到行為差異。

**`_choice_seg_fill` 交出讀端現場**
- 只多存一個 `sc["ctx"]`,算 `out` 的邏輯沒變。
- `nsha` 為空時提早返回,沒有 ctx,範圍提示不印,跟「沒存活」一致。
- `_choice_ledger_status` 的 `reach_out` 與 `scope_out` 條件放寬後,choice-points 原本就同時給兩者,choice-kill 的存活清單另走,沒有行為差異。
- 路二的家對照表有記憶,沒有逐存活重算的成本問題。

**〈修補配對案例〉逐列**
- 九個配對測試(`t_spec_gate_push_scope_coverage`、`t_spec_gate_scope_coverage_old_plan_hint`、`t_spec_gate_scope_bad_marker`、`t_spec_gate_scope_pick_numbered_section`、`t_choice_points_scope_hint_route2`、`t_spec_gate_scope_marker_variants`、`t_scope_marks_strip_rule`、`t_spec_gate_scope_noclause`、`t_choice_scope_hint_error_silent`)全部通過。
- G2 只守 `[scope`,對 `[noclause` 沒有等價的修補與測試,缺口就是 C1。
- G3 的 NUL 去除有做,但只處理原文裡的 NUL。
- G4 的 A1、A2 實作者自承改壞不翻紅(行為等價),我同意,不另列。
- 我沒有重跑 `-k kt_bj`、`-k t_ns_`、`-k kt_sit`、`-k situation_rule`、`-k choice_test` 這幾組子集,這幾列驗收只靠讀程式碼。

臨時目錄已刪。

最嚴重 severity:major;blocking 共 1 條
