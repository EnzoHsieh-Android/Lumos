severity: minor

三問答案如下,審的是修補差異(修前 5370dbcab → 修後 fd9ac4ba3,只動 `scripts/lumos`)。掛鉤沒變,我另外把掛鉤的接法也對了一遍。

**問 1 分層與依賴方向:對齊**
- 掛鉤用獨立子指令 `secret-scan` 叫出,跟 Room 守衛、存量漂移同一個接法(`scripts/hooks/pre-push:762-827`)。
  - 同樣的離開碼處理:1 擋、128 以上整支停、其餘「這次沒檢查」再放行。
  - 同樣用 `pp_record_block` 記帳。
  - 舊版 lumos 沒有這個子指令時,先 `grep add_parser` 再走提醒分支。
- 修補把兩處原本各抄一份的做法併回既有共用函式,方向是往鄰居收斂,沒有新增跨層直呼:
  - 擋 SIGTERM 與解除:新抽出 `_lint_spawn_mask`、`_lint_spawn_unmask`(`scripts/lumos:47562-47640`),`_lint_spawn` 與 `_ss_touched` 共用。
  - 登記程序與收尾:`_ss_touched` 改走 `_lint_wt_register`、`_lint_wait`(`scripts/lumos:47641`),不再自己 `proc.kill`、`proc.wait`、`_lint_wt_unregister`。
- 看遠端現在的位置那一段,`_ss_remote_trust` 改叫既有的 `_lens_full_sha`,不再內聯自己的 `rev-parse`(`scripts/lumos:59419`)。

**問 2 命名與錯誤處理:對齊**
- 新函式都沿用 `_lint_*`、`_ss_*` 前綴,跟鄰居一致。
- 逾時一律丟 `_SsNotScanned(..., timed_out=True)`,失敗用離開碼判斷,跟修前同一套。
- 訊息與設定提醒照舊走 `_out_clean`。
- 設定近名比對沿用 `_levenshtein_le1`,沒有另開相似度判準(`scripts/lumos:59171`)。

**問 3 第二種做法:沒有 major**

C1 與 C2 是這一輪看到的兩處小差異,都是 minor,不擋。

### C1 補掃算位置那一段是專案裡唯一邊讀邊算輸出、並用計時器收程序的寫法
severity: minor
blocking: 否
引句:「timer = threading.Timer(max(0.0, deadline - time.monotonic()), _kill_proc_group, args=(proc,))」
- 對照:
  - `scripts/lumos:59698` 用 `threading.Timer` 加 `proc.stdout.read(_SS_TOUCH_CHUNK)` 串流讀 git 輸出。
  - 鄰居 `_lens_git` 整份捕獲再逾時,`_lint_spawn` 輸出寫檔,`_choice_sg_run` 用 `_lint_wait` 的 poll 回呼。
  - 全檔 grep 只有這一處用 `threading.Timer`,也只有這一處串流讀 `proc.stdout`。
- 修補前後的差別:
  - 開程序(擋訊號、登記)與收尾(`_lint_wait`、`_kill_proc_group`)都已併回共用那一套。
  - 剩下的差異是「讀的期間用計時器收組」,`_ss_touched` 文件字串已明講是刻意的(輸出不整份進記憶體)。
- 結構上是共用函式加一個必要的計時器,不是另一套開程序與收尾,所以只列 minor。
- ⚠ 專案沒有既有的「串流讀加逾時」做法可對,交編排者判要不要往後把它收成共用函式。
- 歸因:未判定(這個計時器修前就有,只是從 `proc.kill` 換成 `_kill_proc_group`)。查證指令:`grep -n "threading.Timer" scripts/lumos`,修前版 `git show 5370dbcab:scripts/lumos` 同樣只有 `_ss_touched` 一處。

### C2 `_lens_full_sha` 現在有 deadline 與 timeout 兩種限時參數
severity: minor
blocking: 否
引句:「def _lens_full_sha(repo_root, rev, deadline=None, timeout=None):」
- 對照:
  - 鄰居 `_lens_git_dl` 只吃 `deadline`(`scripts/lumos:77341`)。
  - 新增的 `timeout` 會讓 `deadline` 被忽略,直接走 `_lens_git`。
  - 這一支只有 `scripts/lumos:59419` 一個呼叫端用 `timeout=`。
- 這是同一支函式裡兩種限時寫法並存,但不影響不給 `timeout` 的既有呼叫端。這是把「秘密掃描叫工具之前每次 git 查詢各帶 `_ss_git_each` 秒」併進共用函式,比內聯一份好。
- 歸因:有證據的修復造成的新形狀,不是回歸。修前 `_ss_remote_trust` 呼叫端自己內聯 `rev-parse`,修後併進共用函式。
- 查證指令:`grep -n "_lens_full_sha(.*timeout" scripts/lumos`,修前版只有那段內聯的 `rev-parse`。

**行為證據(三項核對)**
- 沒有新增放行檔格式、讀設定方式或開子程序方式。
- 我只審了差異與讀原碼,沒有跑測試。這一輪也沒有補修前後的案例,所以 `r6-behavior-cases.md` 那些案例我沒有獨立核對,屬未驗範圍。
- 未判定的原因:這一席只管一不一致,不判行為對錯。

不對齊共 2 條,其中 major 0 條

severity: minor
