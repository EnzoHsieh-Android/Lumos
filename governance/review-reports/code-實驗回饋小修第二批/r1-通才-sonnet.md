severity: minor

我沒有跑成重現。想在暫存目錄試跑時,Bash 守衛擋了含「claude」字樣的指令,所以下面都是照 diff 與 `scripts/lumos` 讀出來的。暫存目錄沒建成,不需要清理。
共用審查說明要求的固定席逐條判斷,我沒有做。
八個角度裡,逐行、被刪行為、跨檔、重用、簡化、慣例我沒找到出錯的點。「慣例」沒查到違反的規則。下面 4 條都是 minor,不擋。

1. 
severity: minor
blocking: 否
file: `scripts/lumos:22999`(`_roster_dispatch_entries`)
改用共用的 `_dispatch_seat_elems` 後,`loop status --roster` 的觀測輸出有兩處和舊判法不同,都不影響 rc。
- 舊判法裡沒有 `auditor` 也沒有 `seats` 陣列的物件(例如只有 `round` 與 `materials`)會印「壞掉或格式不對」並累計 `skipped`。現在整份當成一席扁平,`auditor` 為 None,進 unknown 桶,不再提醒。
- 頂層有 `auditor` 而 `seats: []` 時,舊判法算 1 席(編排者名),現在算 0 席,也不提醒。
- 計劃只寫明「頂層 auditor 加 seats 數 seats 裡的席」。以上兩種沒寫明,diff 裡也沒有對應測試。
引句:「elems, _err = _dispatch_seat_elems(obj)」

2. 
severity: minor
blocking: 否
file: `scripts/lumos`(`_tg_config_range_skip`,`_tg_test_hits` 逐行呼叫處)
`_tg_config_range_skip` 逐行判斷。`@Config(` 與 `minSdk = …` 分在不同行時,兩行都不算跳過候選。例如下面這種寫法,新增 `minSdk` 範圍不會進 test-guard 的 `tq/skip-added` 候選。
```
@Config(
    minSdk = 21)
```
- 程式註解只承認「逐行判不出空不空」,沒承認多行寫法會漏。
- 舊的 `@Config(sdk` 單行正規式也漏多行,所以這不算退步,只是範圍寫得比實際窄。
引句:「return bool(m and _TG_CONFIG_RANGE_RE.search(line, m.end()))」

3. 
severity: minor
blocking: 否
file: `scripts/lumos`(`_small_change_check` 與 `_sc_judge`)
`_small_change_check` 先呼叫 `_vendored_skip`,內部已對起點與終點各跑一次 `_vendored_state`。每次 `_vendored_state` 對 `_VENDORED_ALL` 的每支工具檔各跑一次 `git show`。
- 只要裁判檔清單非空且有 `git_range`,`_sc_judge` 又重算同樣兩份狀態,等於把這批 `git show` 白做第二輪。
- 這正是 `lint-new` 因時間預算而加捷徑的那類成本。
- 可以在 `_small_change_check` 算一次狀態,傳給 `_sc_judge`,或只在 `judge` 裡真的含工具檔名時才算。
引句:「new_intact = _vendored_state(rr, end)[0] - (_vendored_state(rr, start)[1] if start else frozenset())」

4. 
severity: minor
blocking: 否
file: `scripts/lumos`(`cmd_seat_check` 的 `except LookupError`)
`except LookupError` 同時會接住 `KeyError` 與 `IndexError`。try 區塊裡將來若冒出這兩種例外,會被印成「挑不到要對的那一席」並 rc2。
- 這樣會誤導排查方向,真實原因被標成挑席失敗。
- 挑不到席的錯誤改用專屬例外類別就不會混。
引句:「raise LookupError(why)」

最嚴重 severity:minor;blocking 共 0 條
