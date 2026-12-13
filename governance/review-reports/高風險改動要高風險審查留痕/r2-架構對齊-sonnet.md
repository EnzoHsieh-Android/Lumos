severity: major

**1. 分層與依賴方向：不對齊（1 條 major）**

- 判定函式 `_codeloop_record_tier_ok` 的位置沒有問題。它是純函式，放在 `_codeloop_mark_from_event` 和 `_codeloop_merge_side_record` 一帶，由 `_codeloop_guard_verdict` 的三處認紀錄的地方呼叫，依賴方向跟鄰居相同（`/Users/enzo/harness/lumos-toolchain-tier-mismatch/scripts/lumos:80247`、`:92492`）。
- 合併那一側加一個可選的額外條件也對齊。`_codeloop_merge_side_record(repo_root, p1, p2, kinds, deadline, cache=None)` 本來就以尾端可選參數收東西（`:82605`）。它只有 `_codeloop_merge_side_lookup`（`:82648`）一個呼叫端，表態那邊是經 `lookup` 的 lambda 呼叫（`:92247`）。把條件沿 `lookup`、`_codeloop_merge_side_pass` 往下傳，不會動到表態那邊的行為。
- 新常數比對用 `_loop_ts_key`（`:22719`），也跟 `_gated_seats_for` 的做法一致（`:41967`）。
- 推送閘不會碰審查帳。它只比紀錄上的欄位，跟 `_codeloop_review_block`（`:92492`）的流程相容。
- 不對齊的是帶值方式。設計宣稱照 `last_dispositions`，但實際用法不同：
  - 先例只有一個宿主，就是 `_codeloop_guard_verdict` 上的 `last_bound`、`last_dispositions`、`last_lint_new`、`last_arch`、`last_security`、`last_unseen`。每一個都由那支函式自己設。
  - 它在每次呼叫開頭先清掉舊值（`:92106-92111`），讀的人在函式外層（`:80558`、`:92893`）。
  - 設計要在 `_codeloop_pass_mech` 和 `_codeloop_pass_verify` 這條鏈上開新屬性，而且只寫「屬性讀不到時當成沒有值」，沒寫每次呼叫開頭清舊值。同一個程序裡的殘值會被拿去用，這一點偏離先例。
  - 同一條鏈上傳「迴圈編號」用的是回傳值：`_codeloop_pass_verify` 回三元組，`_codeloop_pass_gate` 回 `(ok, node)`，呼叫端 `:92867` 把 `node` 交給 `_codeloop_gov_log(..., loop=node)`。設計讓 `anchor_tier` 走屬性、`loop` 走回傳值，等於同一條鏈兩種帶值法。
  - 通過前算出的分級在 `_codeloop_pass_mech` 手上的 verdict dict 裡本來就有 `"tier"`（`_fin(...)` 回傳，`:92273`）。`last_dispositions` 在這裡也是「dict 優先、屬性備援」（`:80558`），設計卻只用屬性。
  - 設計的理由是測試替身不用改回傳形狀。`:158702` 的測試確實用 lambda 替身換掉 `_codeloop_pass_mech`，並讀 `_codeloop_pass_gate` 的回傳。這是真的限制，但它說明的是「為什麼不想動簽名」，不是「為什麼屬性掛在新宿主上算照先例」。

severity: major
blocking: 是
引句:「屬性讀不到時當成沒有值」
file: `/Users/enzo/harness/lumos-toolchain-tier-mismatch/scripts/lumos:92106` 先例屬性只掛在 `_codeloop_guard_verdict`，並在每次呼叫開頭清掉。`/Users/enzo/harness/lumos-toolchain-tier-mismatch/scripts/lumos:92867` 同一鏈的 `node` 走回傳值。`/Users/enzo/harness/lumos-toolchain-tier-mismatch/scripts/lumos:92273` verdict dict 已帶 `tier`。設計在 pass 鏈的函式上新開屬性、沒有開頭清舊值，這是第二種帶值做法。

**2. 命名與錯誤處理：大致對齊（1 條 minor，另有 1 個 ⚠）**

- 對齊的部分：
  - 拒絕代碼 `tier-mismatch` 是小寫加連字號，跟現有的 `light-ratchet`、`bad-loop`、`stale-verdict`、`no-rows` 一致（`:80442`、`:80372`）。
  - 落帳格式 `pass-refused:<code> loop=...` 沿用 `_codeloop_pass_gate`（`:80610` 一帶）的寫法。
  - 常數 `_CODELOOP_TIER_MATCH_SINCE` 與環境變數 `LUMOS_CODELOOP_TIER_MATCH_SINCE` 的命名，跟 `_FINDING_SEAT_SINCE` 與 `LUMOS_FINDING_SEAT_SINCE`（`:21220`）一致。
  - 測試總檔用 `setdefault` 把環境變數推到 9999 年的做法也相同（`scripts/test_lumos.py:163`）。
  - 新編號 `<原編號>-std` 的寫法照 `_codeloop_pass_shape`，並用 `_rf_qloop` 引號（`:80442`、`:21150`）。
- 小偏差：設計說生效日「整套照」`_FINDING_SEAT_SINCE`，但沒照到先例的一個行為。先例在環境變數把生效日推遲、讓本來該擋的案子被放掉時，會印提醒並記 `finding-seat-since-overridden` 事件（`:21264-21267`）。設計的環境變數是停用開關，靜默生效，也沒寫會不會留事件。
- ⚠ 交編排者，不硬判：空值的處理，鄰居本身不一致。
  - `_codeloop_gov_log` 對沒有迴圈編號寫空清單 `"nodes": []`（`:80353`）。
  - `_bound_tests_log` 的 `secs`、`extra` 這類可選欄位是沒有就省略（`:80680` 一帶）。
  - 設計對新欄位選「省略」，跟 `_bound_tests_log` 同派，而且有保位元組不變的理由。這不算第二種做法，但跟同檔的 `nodes` 不同調。

severity: minor
blocking: 否
引句:「環境變數是空的或讀不動就用常數」
file: `/Users/enzo/harness/lumos-toolchain-tier-mismatch/scripts/lumos:21225` 先例的 `_finding_seat_since_key` 與 `/Users/enzo/harness/lumos-toolchain-tier-mismatch/scripts/lumos:21264` 先例在環境變數推遲生效日時有提醒與事件，設計沒寫對應處理，卻說整套照。

**3. 第二種做法：1 處（即問 1 的 major）**

- 除了函式屬性，沒有別的新做法。
- 生效日整套、「紀錄時間讀不動往擋的方向判」（`:41967` 附近 `_gated_seats_for` 對讀不動的 ts 回 `fail`，不放行）、拒絕出口走 `_codeloop_refusal` 加 `pass-refused`，都選了專案既有而且較常用的那種。

**4. 落點：對齊**

- 修訂後新增的內容，包括治理帳事件欄位、記通過的拒絕、生效日與紀錄還原，都落在 `pitfalls-code-loop` 管的 `scripts/lumos` 這一塊。
- S14 已列出其他要同步的文件，沒有需要另開一篇的內容。

不對齊共 2 條，其中 major 1 條
