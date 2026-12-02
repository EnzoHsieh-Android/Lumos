severity: clean

通才-sonnet 審 r2-A.patch 加 r2-repair-review.patch,八個角度跑完,沒有 blocker 或 major,所以沒有 G 編號的 finding 要交。這輪盯的點逐項結論如下。

## 新增或改簽名的函式

1. **`_strip_spans_ws` 與 `_slot_strip_keys`(G8 抽出)行為不變。**
   - 我用 Python 3.14 做差分:`/tmp` 底下的臨時腳本帶回舊版 `_slot_strip_keys` 逐字實作,對照新版,隨機 20 萬行輸入。
   - 輸入混了 `[test:]`、`[test-gone:]`、`[scope:]`、`[noclause:]`、半形與全形空白、tab、`\xa0`、單雙反引號、標點。
   - 兩支回傳的 `(行, removed)` 完全相同,差異 0 筆。
   - 所有呼叫端 `_nodehome...` 在 50971 行的 `keep=lambda`、`slot_parse` 的對照測試都沒動到簽名。
2. **`_scope_marks_strip`(bisect 版)與被改寫前逐字相同。** 同一批 20 萬行對拍舊的 `any(...)` 版,差異 0 筆。隱藏區段 `_inline_hidden` 回傳已合併、由左到右、不重疊,所以 bisect 的前提成立。零長度區段和相鄰邊界也驗過。
3. **`_scope_show`**:`_kill_esc(s, extra_chars, wide, hidden, emoji_ok)` 的呼叫形狀對,定義在檔案後段、呼叫時才解析,沒有順序問題。`_scope_cover_hints` 的 `fmt` 會把超過上限的原始元組留在清單尾端,只靠 `_scope_cap` 的 `lines[:MAX]` 把它們切掉。目前沒有失敗路徑,而且它的唯一呼叫處就是 `_scope_cap(fmt(...), P)`。
4. **`_home_systems`**:
   - 它用 `link_target` 做正規化(去 .md、NFC、去別名與錨點)。
   - 和 `_plan_system_links` 的輸出同一套,選擇點守的測試排序與路二提示兩處共用。
   - 舊式 `s[:-3]` 只剝 `.md`,所以新版是補齊 NFC 與別名,不是縮小。
   - 呼叫端只有 `_choice_test_order`(`scripts/lumos:80602`)與 `_choice_scope_hint_calc`(`scripts/lumos:82235`)。
5. **`_choice_ledger_status`、`_choice_reach_fill`、`_choice_points_lines` 的新參數都是帶預設值的可選參數。**
   - 呼叫端只有 `cmd_choice_points`(`scripts/lumos:80360`)和 `_choice_ledger_status` 內部那一處。
   - `scripts/test_lumos.py` 沒有任何 `m.X = lambda` 把這三支或 `_choice_test_order`、`_home_systems`、`_slot_strip_keys`、`_strip_spans_ws` 換掉,也沒有 `setattr`。
   - 會換掉的只有 `_scope_items`(`test_lumos.py:154713`)、`_choice_scope_hint`(`:154787`、`:154939`)、`_h2_section_lines`(`:79345`),它們簽名沒變,而且都有還原。

## 「只准在某支共用函式寫某種判斷」的守衛測試

- `t_nogo_shared_helpers_used`:新碼沒有「`is_absolute()` 加接根目錄」的寫法,`_prov_read`、`_nogo_is_arch_seat` 也沒動。實跑 5 項通過。
- `t_lumos_content_diffs_all_disable_external_drivers`:新碼沒新增取差異內容的 `"diff"` 呼叫。實跑 2 項通過。
- `t_inline_visible_single_source`:`_inline_hidden` 仍是唯一本體;新碼只多用它,沒有另寫一份。
- `-k scope` 共 492 項,0 項失敗。`-k choice_points_scope` 20 項、`-k scope_marker` 29 項,也都全過。
- `-k nodehome` 我另外啟動,到收尾時還沒跑完(輸出檔 `/private/tmp/claude-501/-Users-enzo-orca-workspaces-lumos-toolchain-shearwater/abe4deee-64ee-43ea-85c3-2a647e0b825a/tasks/bwim1qomy.output`)。`-k choice_test`、`-k choice_layer`、`-k choice_kill`、`-k clause_sha`、`-k spec_trace` 都在同一條指令的後面,沒有跑到。`-k slot_strip` 選中 0 個測試,指令本身判為失敗,不是測試紅。
- 我沒跑不帶 -k 的全套,這個沒驗到。

## 其他追蹤

- `_scope_items`、`_scope_cover`、`_spec_trace_scope` 對 2 萬份隨機計劃文字(混圍欄、註解、反引號、全形括號、`[manual:… [scope:1] …]`)沒有拋例外,耗時 1.9 秒。
- 3000 項的長計劃約 0.1 秒,單行 2 萬個標記約 0.014 秒,維持線性。
- `_scope_items` 一趟分節與舊的逐節掃描等價(區間遞增、`a < no <= b` 條件相同)。
- `_scope_cover_hints` 新增的 `else:` 分支(定義行上寫在 `[test:…]` 括號裡的 `[scope:]`):`INV_TAG_RE` 不含 scope,所以正常的 `[scope:N]` 不會被誤報。實測 `[test:t [scope:2]]` 只報錯位。
- `_spec_gate_push_bad_head` 與 `_spec_gate_push_bad_tail` 混合標籤的遞迴(範圍加依據來源、選擇點)標題與尾段文字正確。
- `_spec_gate_push_scope` 的選法與錯誤處理是 `_spec_gate_push_sources` 的鏡像。被刪的計劃因 `env.notes` 沒有而跳過,不會被「讀不成文字」誤擋。
- `_choice_scope_fill` 在沒有存活行時仍會建一次 ctx,實測約 0.1 毫秒,不構成失敗場景,不列。
- `_scope_marks_strip` 裡多餘的區域 `import bisect`(檔頭 57 行已有)沒有失敗情境,不列。

最嚴重 severity:clean;blocking 共 0 條
