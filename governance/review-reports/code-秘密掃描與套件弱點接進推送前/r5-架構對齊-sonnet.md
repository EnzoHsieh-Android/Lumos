severity: major

**第一問 分層與依賴方向:對齊(修補差異只動 `scripts/lumos`,`scripts/hooks/pre-push` 沒碰)**
- 新碼都在 `_ss_*` 這一族,放在 `scripts/lumos` 的 `secret-scan` 區段(`scripts/lumos:59073` 起),層次和 lint-new 一族相同。
- 修補後 `_ss_git_each` 把 `_ss_scope`、`_ss_remote_trust`、`_ss_shallow_tips`、`_ss_count` 的 git 查詢改走 `_lens_git(..., timeout=each)`。`_lens_git` 是專案共用的 git 包裝(`scripts/lumos:77797`),此處對齊。
- `_ss_touched` 改走專案既有的 `_DIFF_PIN_HUNK_ARGS`(`scripts/lumos:55681`)和 `_NOTELINES_HUNK_RE`(`scripts/lumos:55599`),沒有另寫一套區塊切法,對齊。
- `_ss_touched` 自己開程序,這一點不對齊,見 C1。

**第二問 命名與錯誤處理:大致對齊,有一條小偏差**
- 命名用 `_ss_` 前綴。失敗都 raise `_SsNotScanned`,逾時帶 `timed_out=True`,數提交逾時帶 `slow=True`,和同族其他函式一致。
- 修補新增的 `_ss_git_gone(what, started, each)` 沿用同一個例外類別,對齊。
- 一條 minor:`_ss_scope` 裡 `old_sha` 的解法(C2)。

**第三問 第二種做法:有一處**
- `_ss_touched` 另寫了一套開子程序與收尾的做法,見 C1。
- `_ss_touched` 自己寫逐行串流解析,也沒用 `_ns_batch_diffs`。後者是專案裡「`git diff-tree --stdin` 一次問很多筆」的現成寫法(`scripts/lumos:55699`)。兩者輸出形狀不同,`_ns_batch_diffs` 又是整份進記憶體,所以這點只在 C1 裡一併提,不單列。

### C1 補掃的「碰到的位置」自己開 git 程序、自己計時與收尾,沒走專案共用的那一套
severity: major
blocking: 是
引句:「proc = subprocess.Popen(argv, stdin=fin, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, start_new_session=True)」
- 位置:`scripts/lumos:59639` 起的 `_ss_touched`。修補後它自己 `Popen`,再用 `threading.Timer(..., proc.kill)` 計時,最後在 `finally` 裡 `proc.kill(); proc.wait()`。
- 鄰居的做法:
  - 所有開程序都走 `_lint_spawn`(`scripts/lumos:47559`)。它是參數清單版,新 session、登記進工作樹登記表,並在 SIGTERM 遮罩的空窗裡先登記。
  - 等待與逾時走 `_lint_wait`(`scripts/lumos:47627`),逾時和例外都用 `_kill_proc_group` 收整組(`scripts/lumos:29559`)。
  - 同一族的 `_ss_spawn_wait`(`scripts/lumos:59909`)、`_ss_run_tool`、`_ss_tool_version` 都照這套做。
  - 純 git 查詢走 `_lens_git`。
- 差異:`_ss_touched` 另有一套。
  - 手動 `Popen` 後才 `_lint_wt_register`,沒有 SIGTERM 遮罩空窗。
  - 計時用 `threading.Timer`,逾時只殺那一支 git(`proc.kill`),沒用 `_kill_proc_group`。
  - 自己寫 `finally` 收尾,沒用 `_lint_wait`。
- 重現:對兩版 `scripts/lumos` 各數 `threading.Timer(`,修前 0 處、修後 1 處,整份檔案裡只有 `_ss_touched` 用;`Popen(` 從 5 處變 6 處。
- ⚠ 交編排者:串流並每行只留開頭 256 位元組,是為了讓記憶體有上限(r4 g2)。這個理由成立,`_lens_git` 是整份捕獲,`_lint_spawn` 是寫檔。但專案現在沒有「串流讀 stdout 並限長」的共用函式。兩條路二選一:抽成共用函式並走 `_lint_wait` 與 `_kill_proc_group`;或在家筆記寫明這是刻意的第二種做法與撤除條件。照嚴重度錨,引入第二種做法判 major。
- 歸因:有證據的修復回歸。
  - 修前 `b873ec7fc` 的 `_ss_added_lines` 走 `_lens_git_dl`,是專案共有的包裝。修補把它換成 `_ss_touched`。
  - 查證命令:`git show "<提交>:scripts/lumos" | grep -c "threading.Timer("`。結果修前 0、修後 1。

### C2 `_ss_scope` 把「舊值轉成完整 sha」的邏輯內聯重寫一遍,沒用 `_lens_full_sha`
severity: minor
blocking: 否
引句:「r = None if old_zero else _lens_git(repo_root, "rev-parse", "--verify", "-q", "--end-of-options", f"{old or ''}^{{commit}}", timeout=each)」
- 位置:`scripts/lumos:59394`。後面接 `_LENS_SHA_RE.match` 判斷,邏輯和 `_lens_full_sha`(`scripts/lumos:77815`)相同。
- 差異:`_lens_full_sha` 只收 `deadline`,不收固定上限秒數,所以修補為了讓上限可調,就地複製了一份。
- 同檔另一處同樣把 rev-parse 展開(`_push_rev`,`scripts/lumos:77820` 附近),可見專案本身對這一點也不一致,因此只列 minor。
- 歸因:有證據的修復回歸。修前用 `_lens_full_sha(repo_root, old or "")`,修補差異把它換成內聯版本。

**驗證範圍:**
- 已驗:修補差異全文(含 `_ss_git_each` 一族、`_ss_touched`、`_ss_touch_line`、`_ss_ml_window`、近名判準)。
- 已驗:`_lint_spawn`、`_lint_wait`、`_kill_proc_group`、`_lens_git`、`_ns_batch_diffs` 的對照。
- 已驗:`Popen` 與 `threading.Timer` 的前後計數。
- 未驗:完整分支改動的其他部分(pre-push 的接法、`_ss_main` 等)。這輪沒有修補差異,也沒重新對照。
- 未驗:測試實跑。這是對齊審查,我沒跑任何測試。

不對齊共 2 條,其中 major 1 條

severity: major
