severity: minor

## A1 新增告警閘的跳過另開內聯過濾,沒有接既有的 `_stack_changed_ok(skip=)`
severity: minor
blocking: 否(同一個 `_vendored_skip` 判法、只是接的位置不同,不是第二套判法;出過同型的整併先例)
引句:「`_lint_new_tools` 裡 `pairs_all`(`_lint_new_changed_files` 唯一的呼叫端)拿到後同樣濾掉現在路徑在 `_vendored_skip(repo_root, diff_range)` 裡的列」

1. `_stack_changed_ok(cur_file, skip, keep_test_ext)` 的說明寫著 `skip` 就是給「消費專案原封不動的工具檔」用的,`_lint_new_tools` 在 `scripts/lumos:45832` 已經呼叫它,只缺沒傳 `skip`。計劃改成在 `pairs_all` 之前另濾一次,等於同一件事有兩個落點。
2. 專案先前把「兩處內聯」整併成共用函式,例如 `_kt_sit_path_ok`(`scripts/lumos:42335`),它的說明提到代碼審 r3 架構對齊席。
3. 計劃的濾法比較寬:`dep_pairs` 也會被濾掉,而 `_stack_changed_ok(skip=)` 只管 `code_pairs`。工具副本不會是依賴宣告檔,所以不會出錯。
4. 建議:實作時優先在 `code_pairs` 那行傳 `skip=_vendored_skip(...)`,或在計劃裡寫明為什麼要濾 `pairs_all`。兩種都不改變行為。

## A2 seat-check 要自己解析 `seats`,跟既有的派工單形狀解析不共用
severity: minor
blocking: 否(目前只有一份舊派工單是 list 形狀,漏掉的影響極小)
引句:「`seats` 不是陣列、元素不是物件 → rc2。」

1. `_roster_dispatch_entries`(`scripts/lumos:22965`)的說明寫明派工單有三種真實形狀:頂層 dict 帶 `auditor`、dict 帶 `seats` 陣列、頂層 list。計劃的挑席邏輯只處理前兩種,頂層 list 仍照 `cmd_seat_check` 現況回 rc2「dispatch 必須是 JSON 物件」。
2. 我實測 `governance/review-reports` 底下的派工單:781 份是 `seats`,488 份是 `seats` 加最外層 `materials`,119 份是扁平加 `materials`,1 份是頂層 list。
3. 結果是同一份 list 派工單在 `loop status --roster` 讀得進去,在 `seat-check` 回 rc2。兩邊對「派工單長什麼樣」各有一套判法,日後新增形狀要改兩處。
4. 建議:計劃寫明 list 形狀是刻意不支援,或把形狀正規化抽成共用函式。
5. 另外,席名的取法和 roster 不同。roster 用 `auditor` 當席位鍵,而真實資料裡 `auditor` 只是模型名(如 `sonnet`),席名在 `seat` 欄。計劃讓 `seat` 優先、沒有才取 `auditor`,方向合理,但應在計劃裡點出兩者差異,免得下一個人把兩邊合併。

## 已讀,無 finding
- `_choice_range` 被 choice-points、choice-kill、choice-layer、situation-rule `--point`、lint-waive 五處共用。空樹放寬放在這個共用函式裡、不另寫範圍解析,對齊 `_lens_range_ok` 和 `_lens_full_sha`。
- `lint-waive --diff` 經 `_lint_waive_prep` 到 `_choice_waive_target` 再到 `_choice_range`,沿用既有鏈,沒有跨層直呼。
- 新旗標命名:`--diff` 的 dest 前綴與 metavar `A..B` 對得上其他指令。`--seat` 在 `scripts/lumos` 裡沒有別的指令用,`--finding-seat` 的說明也用「席名」一詞,風格不衝突。
- 第 3 項只改 `_TG_SKIP_ANN_RE` 這一個正則,沒有新機制。
- 暫存:我沒建任何複本或臨時目錄,沒有要刪的東西。
