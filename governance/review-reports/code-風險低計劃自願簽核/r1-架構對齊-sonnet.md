severity: minor

### F1 規格閘那一行自己再手寫一遍「這份計劃的簽核」篩選
severity: minor
blocking: 否
引句:「mine = [e for e in evs if e.get("kind") == "expected-signed" and isinstance(e.get("plan"), str) and nfc(e["plan"]) == nfc(rel)]」
file: `scripts/lumos:16832`(對照新抽出的 `_expected_sign_hits`,`scripts/lumos:17989` 附近)
1. 這份 diff 才說 `_expected_sign_hits` 是「不手寫第二份」的共用判法。
2. `_spec_gate_voluntary_sign_line` 先用一份手寫的 kind 與 plan 篩選,取得 `mine`,再把 `mine` 交給 `_expected_sign_hits`,等於同一個謂詞寫了兩處。
3. 結構沒有分叉。`_expected_sign_hits` 本來就會重篩 kind 與 plan,這個預篩沒有作用,只是讓「這份計劃的簽核」的定義散在兩個地方。
4. 之後若有人改 `_expected_sign_hits` 的認法(例如 plan 的正規化),這裡的預篩不會跟著改。
5. 比照鄰居:`_expected_push_one` 在 `scripts/lumos:18008`(新碼 `hits = _expected_sign_hits(evs, prel, sha)`)直接把整批 evs 交出去。

### 三問

1. **分層與依賴方向:對齊。**
   - 新增的 `_spec_gate_voluntary_sign_line` 由 `_spec_gate_front` 呼叫,位置緊接 `_spec_gate_print_door`(`scripts/lumos:16789`)。
   - 它向下呼叫 `_gov_vc_gate_events`、`_expected_clause_sets`、`_expected_table`、`_expected_table_sha`,和 `_spec_gate_expected_part`、`_expected_push_one` 同一層。
   - 讀治理帳照 `_spec_gate_ruled_ids` 在 `scripts/lumos:14809` 的做法,走 `_gov_vc_gate_events`,沒有另一套讀法。
   - `_expected_sign_hits` 放在 `_expected_push_one` 之上,兩邊共用。
   - 簽核端的 `_expected_sign_table` 與 `_expected_voluntary_table` 夾在 `cmd_signoff` 與 `_cmd_signoff_expected` 之間,依賴方向和 `_expected_requirement` 一致,沒有跨層直呼。
   - ⚠ 交編排者:`_spec_gate_voluntary_sign_line` 用 `rel`(vault 相對路徑)比對事件的 `plan`。這和 `cmd_signoff` 寫入的 `plan: rel` 一致,也和 `_spec_gate_ruled_ids`(`scripts/lumos:14827`)一致。推送前 `_expected_push_one` 卻用 `prel`(repo 相對路徑)。鄰居本身就不一致,這是既有現象,不是這份 diff 新引入的,所以不判。

2. **命名與錯誤處理:對齊,只有 F1 一條 minor。**
   - 命名沿用 `_expected_*`、`_spec_gate_*`,測試沿用 `t_sgfix_*` 與 `_hre_since`。
   - 擋下訊息印 stderr、以 `擋下:` 開頭、回 2、不寫事件,和 `_cmd_signoff_expected` 既有路徑相同。規格閘輸出用 `[spec-gate]` 前綴,和 `scripts/lumos:16239` 的 `_spec_gate_print_door` 相同。
   - `_expected_voluntary_table` 在內部印出擋下原因,再回 `(None, None)` 當訊號。這和 `_spec_gate_load` 在 `scripts/lumos:16783` 「自己已印原因」的慣例同形,不算新做法。
   - `_GOV_FIELD_TYPES` 新增 `"voluntary": (bool,)`,寫法與同表的 `"row_count": (int,)` 一致。
   - `cmd_gov` 統計列新增 voluntary 欄位的寫法,與緊鄰的 `origin` 那行相同。
   - `_render_gov_stats` 沿用 `exp` 與 `unsigned` 的段落結構。

3. **第二種做法:沒有 major。**
   - 沒有自創工具函式去取代鄰居已有的:表格檢查走 `_expected_table`,指紋走 `_expected_table_sha`,讀帳走 `_gov_vc_gate_events`,跳脫用既有的 `_esc_clean` 與 `_out_clean`。
   - `_expected_voluntary_table` 先查有沒有 `## 預期值表` 這一節,而 `_expected_table` 已有同樣的檢查(`scripts/lumos:14946`)。重複檢查是為了給不同的指引,沒有分出第二套判法,不單獨列。
   - 測試裡 `_sgfix_vol_sha` 另算一次指紋,是刻意做成對照組,不算第二種做法。

不對齊共 1 條,其中 major 0 條。最高嚴重度:minor。

沒有留下 gctl-run-* 暫存目錄。我沒跑任何測試,只讀碼。臨時目錄用的是指定的 `/tmp/lumos-seat-work/code-風險低計劃自願簽核/r1/架構對齊-sonnet`,已刪除。
