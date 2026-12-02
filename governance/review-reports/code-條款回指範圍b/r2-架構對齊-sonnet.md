severity: minor

## 三問

**1. 分層與依賴方向:對齊。**
- 範圍判定都放在 `_scope_cover` 這類純函式,規格閘、推送前、spec-trace 各自只負責印出與寫帳。
- `_spec_gate_scope_part` 的形狀同 `_spec_gate_sources_part`:擋回 1,沒事回 None。它接在 `sources_part` 之後、`_spec_gate_clause_part` 之前,`sources_part` 的提早返回沒被改壞。
- 推送前走 `src_bad += _spec_gate_push_scope(...)`,位置與 `_spec_gate_push_sources` 同一圈。
- `_spec_gate_push_bad_head` 與 `_spec_gate_push_bad_tail` 用 `_SCOPE_PUSH_TAG`,擴充方式跟 `_SOURCES_PUSH_TAG`、`_CHOICE_PUSH_TAG` 一樣。
- 沒有跨層直呼。

**2. 命名與錯誤處理:對齊。**
- 印計劃文字全走 `_scope_show`,它只是 `_kill_esc(hidden=True, wide=True)` 的薄包裝,跟 `_lens_visible` 和 `_secinv_show` 同一做法。
- 其餘印出路徑都另有保護:
  - `choice_scope_hint` 用 `_kill_esc`。
  - 範圍節標題由 `_SCOPE_H2_RE` 精確比對,只會是 `## 範圍` 或 `## 做法`,所以印原字也安全。
- 生效日函式 `_scope_cover_since` 是 `_plan_sources_since` 與 `_expected_since` 的同形第三份(環境變數覆寫、每值只講一次)。這是既有慣例,不算第二種做法。
- 擋下事件去重抽成 `_gov_vc_fp_seen`,`sources-missing` 與 `scope-missing` 共用,判法不變。
- 提示出錯一律不印的做法,在 `_choice_scope_hint` 與 `_choice_scope_fill` 兩層 try/except 都有。

**3. 第二種做法:沒有引入新做法。重點項目逐項結果:**
- `_strip_spans_ws` 是 `_slot_strip_keys` 與 `_scope_marks_strip` 共用的唯一一份空白規則。我在全檔找 `_SLOT_STRIP_WS`,只有這支函式在用。
- `_slot_strip_keys` 改成先收 spans、再交給共用函式,簽名與回傳形狀不變。
- 路二與 `_choice_test_order` 都經 `_home_systems`(`link_target` 正規化)。路二另用 `link_target(WIKILINK_RE...)` 比對範圍項連結,跟 `_plan_system_links` 是同一套連結正規化。
- `_choice_seg_fill`、`_ChoiceLayerCtx`、`_h2_section_lines(spans=)` 都是沿用既有件。`_ChoiceLayerCtx` 只新增 `scope_items()`,不動既有方法。
- `scope_out` 的形狀完全比照 `reach_out`,`_choice_points_lines` 多一個選用參數。
- `_plan_sources_is_new` 加選用參數 `since`,不傳時行為不變。
- `_inline_hidden` 與 `_MANUAL_MIN_CHARS` 都被直接重用。

不對齊共 3 條,其中 major 0 條。

## A1 `_home_systems` 沒推到另一處手刻的家節點集合
severity: minor
blocking: 否
file: `scripts/lumos:78150`(盲判材料挑 specs 的函式)仍手刻 `{h[:-3] if h.endswith(".md") else h for f in … for h in homes.get(_nodehome_key(f), [])}`。
這是同一個「改到的檔 → 家節點名」,只去 `.md`、不經 `link_target`,沒有 NFC 與別名正規化。這條是舊碼,不是這輪引入。但 `_home_systems` 的 WHY 與 docstring 都寫「共用」,第二份寫法仍在。失敗場景:家節點名帶 NFD 或別名時,這處跟路二、`_choice_test_order` 的比對結果會不同。
引句:「改到的檔的家節點名集合(link_target 正規化:去 .md、NFC);選擇點守的測試排序與範圍提示路二共用」
建議:把這處改成 `set().union(*(_home_systems(homes, f) for f in …))`。

## A2 `_clause_rows_noindex` 之外還留著四份空索引呼叫
severity: minor
blocking: 否
file: `scripts/lumos:54388`、`scripts/lumos:77527`、`scripts/lumos:80493`、`scripts/lumos:83568` 仍各寫一份 `clause_bindings(text, {}, None, lambda _p: set(), lambda _p: "")`。
其中 `80493` 與 `83568` 之後只留 `defined` 的列,跟新函式同形。diff 已經改了 `_expected_clause_sets`、`_spec_gate_ruled_events`、`_situation_rule_same_clause` 三處,所以這些是漏改。這些都是舊碼,新函式沒引入新行為。
引句:「預期值表、人裁條款、範圍覆蓋、spec-trace 的範圍欄共用這一支,不各寫一份空索引呼叫」

## A3 範圍提示另建第二個 `_ChoiceLayerCtx`,路一重解 `#S` 字串
severity: minor
blocking: 否
file: `scripts/lumos:82256`(`_choice_scope_fill` 自己呼叫 `_choice_layer_ctx_here`)。
`_choice_seg_fill` 在 `scripts/lumos:82194` 已建過一個 ctx,但沒有交出來。每次 choice-points 與 choice-kill 都會多算一次 `_choice_layer_tidx(rr)` 和各計劃的 `_choice_plan_view`。這是重複計算,不是第二種做法。
路一用 `c.split("#S")[0] + ".md"` 重新解析 reach 條款字串,跟 `_choice_layer_plans` 是同一個格式、兩份解析。目前格式一致,不會出錯。
引句:「建 ctx、讀計劃、家對照、提示函式整段出例外都當查不到(choice-points 與 choice-kill 存活清單共用)」
建議:讓 `_choice_seg_fill` 把 ctx 回傳或接收,範圍提示重用同一個。

最嚴重 severity:minor;blocking 共 0 條
