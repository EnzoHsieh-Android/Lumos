severity: clean

資安三類都沒有找到能利用的洞,沒有發現要列。

我讀了整份審材。實驗在自己的複本(停在 b801a14df)做,做完已刪掉 `資安-sonnet` 那一層。

**① 提示注入:已看,無。**
- `LUMOS_TEST_TIMEOUT` 寫錯時會回顯,但先經 `ascii(raw)[:40]`。實跑塞換行、ESC 和中文指示,輸出全是跳脫字,不會多出一行。
- 合法值只印數字。
- 旋鈕點名只印登記表上的固定名字,不印值。
- 收工掛鉤的 `systemMessage` 只由固定文字和固定開關名組成。
- 從事件檔 `note` 抽開關名只收 `LUMOS_[A-Z_]+`。實跑塞換行和反引號指令,只回 `['LUMOS_A_OFF']`。
- 附帶一提,不列為發現:有人手填事件檔,仍可用大寫加底線拼出一串字,出現在 `gov --stats` 或防護狀態。這屬刻意偽造,而且本 repo 的 `governance/runtime/` 不進版控。

**② 讀寫與執行越界:已看,無。**
- 新的標記檔放在 `~/.cache/lumos/stop-switch/`。檔名是固定的掛鉤名加雜湊,工作階段編號進不了路徑;寫入走既有的 `_claim_mark`,先驗目錄可信。
- 事件檔與治理帳沿用既有寫入函式,沒有新的寫入路徑。
- 新增行掃過 `shell=True`、`eval`、`pickle`、私鑰、權杖和信箱樣式。只命中測試裡一處 `exec`,執行的是檔內常數字串。
- 測試裡的 `/bin/sh -c` 字串是固定的,跑在暫存目錄和假家目錄。

**③ 非刻意就能繞過的守衛:已看,無。**
- 旋鈕:`_knobs_from_env` 只包指令分派的 `impact --file` 和 `search`。`scripts/lumos` 裡沒有繞過 `_impact_knob`、直接用字面名讀旋鈕的地方。推送掛鉤叫的是 `impact --diff`,不在打開的範圍。
- 改檔前推筆記的掛鉤會叫 `impact --file`,所以殘留旋鈕仍有效。這只是提示,跟計劃寫的一致。
- 逾時放寬:推送掛鉤在有圖譜時走規格閘,沒有圖譜或規格閘沒跑完時走 `--choice-only`,兩條路都會呼叫 `_env_push_notice`。
- 收工掛鉤:開著 `LUMOS_STOP_BLOCK_OFF` 時不會擋停,讀程式看不到第二個 JSON 的路徑。
- `pre-push` 的轉印樣式只多一個固定詞,範圍推導沒動。

**實跑**
- `-k t_stop_switches_say_so`:35 passed, 0 failed。其他測試我沒跑。

**圖譜固定席(只從資安角度判)**
- `code-loop守衛main-direct盲區`:不影響。`pre-push` 只改了轉印樣式。
- `bound-tests-gate`(硬合約):不影響。`_run_bound_tests` 只換了逾時讀法,紅、懸空、證不出跑過的判定沒動。
- `lumos-cli-read`(硬合約):不影響。`search` 只多包一層旋鈕開關,排除 superseded 的邏輯沒動。
- `測試假綠形態`(硬合約):不影響。新測試讀起來有前置與對照斷言。
- `graph-sync-coverage`、`回合結束寫法檢查`、`掛鉤存活事件`:行為跟筆記新增的敘述一致,沒有資安面的變化。
- `測試執行器`:不影響。改用 `setitimer`,主程式載不進來時仍照 180 秒。
- 其餘只列名的固定席節點:我沒有逐篇打開筆記;就這份 diff 的改動面,沒看到它們涉及的資安路徑。

審材:`/Users/enzo/orca/workspaces/lumos-toolchain/quiet-loosening/governance/review-reports/code-檢查變鬆要講出來-甲/r1-snapshot.patch`
