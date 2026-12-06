severity: clean

這份 diff 跟專案既有做法一致,沒有跨層直呼,也沒有引入第二種做法。審查期間沒有動過 git:我沒有在任何既有工作樹跑 git 指令,也沒有在臨時目錄做 git 實驗。我只用 Read 讀了 `r3-snapshot.patch` 和 `r3-repair-binding.json`,再用唯讀的 grep 和 sed 對照 `scripts/lumos`、`scripts/test_lumos.py` 的鄰居程式。

## 1. 分層與依賴方向:對齊
- **新函式的位置與簽名**:`_pitfall_lint_not_in_tier_lines(data, diff_range)` 放在 `_pitfall_tier_review_lines` 正上方,同樣是純函式、回傳 list、由呼叫端逐行印。對照 `scripts/lumos:69763` 的 `_pitfall_tier_review_lines`。
- **呼叫方向**:`_pitfall_diff_mode` 在 tier 行之後逐行印它(`scripts/lumos:70551`),和相鄰的 `_pitfall_tier_review_lines` 迴圈寫法一樣。新函式只讀 `data` 和 `diff_range`,沒有跨層直呼。
- **分級資料的取得**:`_pitfall_diff_collect` 沿用既有的 `c["_push_gate_covers"]` 標記,標記由 `_lint_gate_covers(cmd)` 設定(`scripts/lumos:70426`、`:70461-70462`),沒有另寫第二份判斷「推送閘接不接得住」的邏輯。
- **提示的指向**:提示只指向 `lumos lint-new`,不重講新增告警閘的判定。這和 `scripts/lumos:89226` 與 `:89324` 用 `lumos lint-new --diff <範圍>` 指路的做法一致。

## 2. 命名與錯誤處理:對齊
- **命名**:函式名 `_pitfall_*_lines`、局部變數 `_lint_not_in_tier`、JSON 欄位 `lint_not_in_tier`,與同檔 `lint_ran`、`lint_skipped` 一致。
- **錯誤處理**:這個函式沒有例外路徑。`data.get(...)` 缺值回 `[]`,和 `_pitfall_tier_review_lines` 的「沒有就不印」一致。
- **輸出消毒**:人讀輸出裡會帶外來文字的只有 `diff_range`,已用 `_kill_esc(diff_range)`(`scripts/lumos:69760`)。同一個函式裡 `arch` 區塊對檔名也用 `_kill_esc`(`scripts/lumos:70541` 附近)。條數 `n` 是內部算出的整數。
- **JSON 欄位的覆蓋範圍**:早退路徑(`scripts/lumos:70400` 附近,沒有 config 時)的回傳 dict 不含 `lint_not_in_tier`,而它本來也不含 `lint_ran` 和 `lint_skipped`,所以是同一個既有做法。讀取端用 `data.get`,取不到就不印。
- **測試**:`t_tier_lint_only_matches_codeloop_check` 沿用同檔的 `_json`、`_sys` 區域別名、`run(root, ...)` 輔助函式、`tempfile.mkdtemp(prefix="gctl-...")`、`check(...)` 和 `print("  ✓ ...")` 收尾。它另外用 `try/finally` 加 `shutil.rmtree` 清暫存,這是檔內既有做法(`rmtree` 出現約 640 次),只是比鄰居 `t_pitfalls_lint_gets_the_changed_files` 多收一道。
- **筆記**:新行的前綴和必有鍵符合 `CLAUDE.md` 的前綴表。
  - WHY 行有 `[出處:]`、`[因:]`、`[不選:]`、`[代價:]`、`[test:]`。
  - PITFALL 行有 `[出處:]`、`[根因:]`、`[test:]`。
  - REVISIT 行寫成 `REVISIT:2027-03-06 …`,格式照規定。

## 3. 第二種做法:沒有
- 分級沒有另起一套判斷「推送閘接不接得住」的邏輯,而是沿用 `_push_gate_covers` 與 `_lint_gate_covers`,只是把原本「對不齊才降級」的條件改成「一律不算」,算法由兩支變一支。
- 輸出沒有另起一套機制,用的仍是 `print` 加 list 回傳。
- 測試的假檢查工具、暫存 repo 和 git 呼叫都沿用鄰居測試的形狀(`.lumos/lint.json` 宣告加假 SARIF 工具),沒有新輔助框架。

不對齊共 0 條,其中 major 0 條。

已照字面指令跑 `rm -rf /tmp/lumos-seat-work/code-手跑分級跟推送閘一致/架構對齊-sonnet`,指令沒有輸出、沒有報錯。
