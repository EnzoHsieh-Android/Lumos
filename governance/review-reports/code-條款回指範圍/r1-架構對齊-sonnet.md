severity: major
**架構對齊席(架構對齊-sonnet)報告,範圍 `r1-A.patch`**

severity: major

## 三問

1. **分層與依賴方向:對齊。**
   - 範圍覆蓋這條路沿用既有分層:`_spec_gate_front`、`_spec_gate_push_check`、`cmd_spec_trace`,沒有跨層直呼。
   - 提早返回的形狀跟 `_spec_gate_sources_part` 一致:擋就回 1、沒事回 None。
   - 推送前那一道(`_spec_gate_push_scope`)的選法與併入位置,跟 `_spec_gate_push_sources` 同形。
2. **命名與錯誤處理:對齊。**
   - 生效日常數、環境變數和覆寫提示:`_scope_cover_since` / `LUMOS_SCOPE_COVER_SINCE` / `_SCOPE_COVER_SINCE_TOLD` 對應 `_plan_sources_since` / `LUMOS_PLAN_SOURCES_SINCE` / `_PLAN_SOURCES_SINCE_TOLD`,同形。
   - 事件:`scope-missing` 走 `_gate_event("spec-gate", …, hard=True)`,跟 `sources-missing` 同形;去重判法抽成共用的 `_gov_vc_fp_seen`,沒另寫一套。
   - 推送前的原因標頭 `_SCOPE_PUSH_TAG` 在 `_spec_gate_push_bad_head` 和 `_spec_gate_push_bad_tail` 裡接得跟 `_SOURCES_PUSH_TAG` 同形。
   - 擋掉整段的 `except Exception`,倉庫裡已有 282 處;範圍欄與選擇點提示用它,符合設計審裁定的「出錯整段不印」。
3. **第二種做法:有 1 條 major(A1)、1 條 minor(A2)。** 其餘要重用的既有件核對如下。

逐一核對設計審裁定的重用件:

| 既有件 | 結果 |
|---|---|
| `_choice_seg_fill` | 真的用(`_choice_reach_fill` 與存活清單同一份 segs)。 |
| `_ChoiceLayerCtx` | 真的用(加 `scope_items`)。 |
| `reach_out` 形狀的 out 參數 | `scope_out` 同形。 |
| `_inline_hidden` | 用了。 |
| `_MANUAL_MIN_CHARS` | `_scope_noclause_ok` 用了。 |
| `_h2_section_lines` 的 spans | 用了。 |
| `_plan_sources_is_new` | 加 `since=` 參數,沒另寫新計劃判法。 |
| `_plan_sources_block_event` 形狀 | 同形。 |
| `_spec_gate_sources_part` 的提早返回 | 同形。 |
| `_slot_strip_keys` 空白規則 | 沒有重用,見 A2。 |
| 家節點對照 | 走 `_impact_home_map` / `_nodehome_key`,跟 `_spec_gate_touched_plans` 同。 |

路徑判斷沒有新增,所以 `_under_root` 不適用。

## A1 選擇點範圍提示路二自刻 wikilink 正規化,沒走 `link_target`
severity: major
blocking: 是

file: `scripts/lumos:82210`(`_choice_scope_hint_calc` 路二)。

- 倉庫已有 wikilink 的唯一正規化 `link_target`(file: `scripts/lumos:520`)。它去別名、錨點、引號、`.md`,並轉 NFC。
- `_plan_system_links` 的註解(file: `scripts/lumos:16287`)明講「別自己再刻一份剝括號」。
- 同檔 `_choice_test_order`(file: `scripts/lumos:80570`)做的是同一件事「範圍項/計劃的連結 ∩ 家節點」。這處自己重刻一份,而且沒轉 NFC、也沒去 `.md`。

失敗場景:
- 範圍項寫 `[[Systems/規格閘.md]]`,或連結是 NFD 字形(macOS 常見)。
- 我用同一條運算式跑過:得到 `{'Systems/規格閘.md', 'Systems/が'}`(NFD 的 `が` 沒轉 NFC),跟 `mine`(家節點名,去 `.md`)比對永遠對不上。
- 路二靜默查不到,存活行就沒有範圍提示。
- 之後這裡跟 `link_target` 的規則要各改一次,這就是「兩套之間猜」。
- 重現是上面那段 python,另一條是 `_choice_scope_hint_calc` 傳入帶 `[[Systems/X.md]]` 的範圍項。我沒另寫成測試,所以嚴重度維持 major、未附測試翻紅。

引句:「links = {lk.split("|")[0].split("#")[0].strip() for lk in WIKILINK_RE.findall(it["text"])}」

修法:改成 `{link_target(m) for m in WIKILINK_RE.findall(it["text"])}`。`mine` 那一行也可以跟 `_choice_test_order` 共用一個小函式。

## A2 `_scope_marks_strip` 把 `_slot_strip_keys` 的空白吃法整段複製一份
severity: minor
blocking: 否

file: `scripts/lumos:4950`(`_slot_strip_keys`)與 `_scope_marks_strip`(patch 第 177–205 行)。

- 兩者的迴圈主體逐行同形:`head.strip()`、`line[b].isalnum()`、`rstrip(_SLOT_STRIP_WS)`、`eat` 旗標。
- 差別只在「標記怎麼找」。`_scope_marks_strip` 用 regex 加 `_inline_hidden`,`_slot_strip_keys` 走 `_slot_scan`。
- 日後調整空白規則,例如標點或全形的判法,兩處要各改一次。
- 設計審裁定的是「空白規則重用」,這裡是複製,不是共用。
- 因為兩處的標記辨認方式不同,不能直接呼叫對方,所以我只判 minor。
- 可行的整理方式:把「給定已找到的標記區間,依空白規則拼回一行」抽成小函式,兩處共用。

引句:「if head.strip():\n            if b >= len(line) or not line[b].isalnum():\n                out = [head.rstrip(_SLOT_STRIP_WS)]」

## 不列的項目
- `_choice_scope_fill` 另建了一份 `_ChoiceLayerCtx`(`_choice_seg_fill` 內部已建一份,它也接受 `ctx` 參數):純重複工作,結構沒有第二種做法,不列。
- 路一手拆 `c.split("#S")`:`_choice_layer_plans` 只回計劃、不回條款號,沒有現成件可用,所以不算第二種做法。

不對齊共 2 條,其中 major 1 條

最嚴重 severity:major;blocking 共 1 條
