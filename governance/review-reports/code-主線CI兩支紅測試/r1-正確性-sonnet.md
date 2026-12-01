severity: clean

這次修法沒有找到會造成錯誤行為的問題。

查了什麼:

- **行為有沒有變(鏡頭①)**:`dict(diff=diff)` 和 `{"diff": diff}` 建出來的字典完全一樣,所以 lint-waive 放行事件裡的 `diff` 鍵沒變。`scripts/lumos` 裡沒有程式用 `.get("diff")` 或 `["diff"]` 去讀這個鍵。事件字典唯一的讀端在測試 `t_lint_waive_choice_with_diff_on_main`(`ev[0].get("diff") == "4b825dc..HEAD"`,以及沒帶 `--diff` 時 `"diff" not in e`)。這支測試在修後工作樹跑,15 項全過。
- **別的替身有沒有漏改(鏡頭②)**:我對照 PR #245 合併(`a37db56bc^1..a37db56bc`)新增或改簽名的函式,查測試檔裡有沒有替身。涉及的函式有 `_choice_range`、`_choice_waive_target`、`_lint_waive_prep`、`cmd_lint_waive`、`_sc_judge`、`_sc_history`、`_vendored_skip`、`cmd_seat_check` 等。測試裡替換這些函式的只有 `_choice_range` 的 lambda(`scripts/test_lumos.py:153449`),已經補了 `rerun=None`。其餘賦值或 `setattr` 都找不到。其他 `_choice_*` 替身(`_choice_kill_scan`、`_choice_tables`、`_choice_compute`、`_choice_gate_event`)對應的函式簽名這次都沒變。
- **守衛有沒有被弱化(鏡頭③)**:守衛測試 `t_lumos_content_diffs_all_disable_external_drivers` 一個字都沒改,修的是被它誤判的原始碼那一行。它在修後工作樹通過。`t_choice_exhausted_status_readers` 也通過。
- **新舊事件互讀(鏡頭④)**:欄位名稱和值都沒變,舊帳和新帳互讀沒有差別。

一個不算 bug 的觀察:守衛靠逐行找帶引號的 `"diff"` 字串,所以日後別的欄位只要寫 `"diff"` 還是會誤翻。這次補的第一條 PITFALL 已經寫下這個限制和繞法,我不當作 finding。

證據位置:`scripts/lumos:44625` 是改後的事件欄位那一行,`scripts/lumos:80044` 是 `_choice_range` 的新簽名 `rerun=None`。

臨時目錄沒有建立,所以不用刪除。
