severity: clean

審查範圍:第 4 輪修補差異(`scripts/lumos`,修前 28822d5b → 修後 b873ec7f)。修補差異裡沒有 `scripts/hooks/pre-push` 的改動,我另外把掛鉤接法讀過一遍(回答第 1 問)。固定版本的檔案我用 `git show` 取出對照。我沒有跑測試,也沒有真跑 gitleaks。

### 1. 分層與依賴方向:對齊
- 修補沒動分層。新碼仍是 `scripts/lumos` 裡的 `cmd_secret_scan`,往下呼叫 `_ss_*`,再往下是既有的 `_lens_git_dl`、`_lens_git`、`_lint_wt_resolve_tool`。這跟 `lint-new` 一族、`room-guard` 同一條呼叫鏈。
- 掛鉤接法跟 Room 守衛一致:`scripts/hooks/pre-push:811-814` 先確認有 `add_parser("secret-scan"`,再直接叫 `"$PY" "$GRAPHCTL" secret-scan …`,走 `|| ss_rc=$?` 的離開碼對映。擋下時用 `pp_record_block secret-scan`(`scripts/hooks/pre-push:822`),跟 `scripts/hooks/pre-push:791`、`scripts/hooks/pre-push:800` 的 room-guard 寫法一樣。舊版 lumos 沒有這個子命令時印一句提醒再放行(`scripts/hooks/pre-push:827`),沒有跨層直呼。
- 叫工具之前的 git 查詢拿掉了 `deadline`,改走 `_lens_git_dl(repo_root, …)`(不給截止時間)。這在專案裡是既有寫法:`_git_timeout(deadline, cap=20)` 和 `_lens_full_sha(repo_root, rev, deadline=None)`(`scripts/lumos:77186`、`:77706`)的設計本來就是 `deadline=None` 時等同 `_lens_git`,`scripts/lumos:63662` 附近也有不給截止時間的呼叫。`_SS_GIT_EACH = 20` 跟 `_lens_git` 預設的 `timeout=20`(`scripts/lumos:77685`)、`_git_timeout` 的 `cap=20` 一致,所以常數註解寫的「同預設上限」屬實。

### 2. 命名與錯誤處理:對齊
- `_ss_` 前綴、`_SS_` 常數、`_SsNotScanned`/`_SsUnchecked` 兩個例外,修補沒有改命名。
- `_ss_remote_trust` 新增的萬用字元分支照舊用 `_out_clean(…, 120)` 去控制字元,回傳 `(False, 原因, shown)` 的三元組形狀跟上面兩個不信分支相同。
- `_ss_late(deadline)` 改成不收 `None`。我查了所有呼叫處(`scripts/lumos:59518`、`:59538`、`:59581`、`:59597`、`:59624`、`:59695`、`:59735`、`:60206`),都在 `ctx["t_tool"]` 設好、`deadline` 算出之後,沒有殘留的 `None` 路徑。
- `_ss_spent(t0)` 改成 `_ss_spent(ctx)`,`t0` 的參數一路拿乾淨,沒有殘留引用。
- 離開碼沒有變(0/1/3/2),記帳仍走 `_ss_state_save`,內部用既有的 `_write_bytes_atomic`。
- 這一輪沒有再引入第二套做法的命名或日誌問題。

### 3. 第二種做法:對齊,這一輪反而收掉兩處
- 修補刪掉自建的 `_ss_cfg_near`(它用 difflib 的相似度),改用既有的 `_levenshtein_le1`(`scripts/lumos:12848`,lint 開頭欄位鍵打錯那一支)。呼叫形狀(`sorted(... if _levenshtein_le1(...))`)跟 `scripts/lumos:12933` 相同,只多一步先轉小寫。`scripts/lumos:24321` 與 `:94522` 的筆記明寫「不要再開第三支近名判準」,這次修補把前一輪違反這條的地方改回來了。
- 補掃預篩的 `_SS_PEM_HINT_RE` 刪掉後,`scripts/lumos` 裡沒有殘留引用。這是回到「規則該先看哪些關鍵字由工具自己預篩」的做法,沒有外層自列一份關鍵字表。
- `_ss_group` 的提交判重改用集合,這是標準寫法,不算新做法。
- `_ss_git_gone(what, started)` 用 `time.monotonic()` 自己量經過時間,來分「超過固定上限」與「git 開不起來」。鄰居(`_push_rev`、`_lens_full_sha`)是把 `_lens_git` 回 `None` 當失敗,不再細分。這是 lumos 自己的診斷訊息,沒有開子程序或自己收尾,結構上沒有第二套做法,所以不列為發現。
- 兩種上限分開(叫工具之前每次 git 各帶固定上限,叫工具那段才吃共用預算)在 `lint-new`、`room-guard` 裡沒有對應做法可比。這是 secret-scan 自己的設計,鄰居也沒有共用預算狀態檔。依派工詞的判準,這屬於「專案沒有既有做法可對」,不是不一致。

### 不對齊共 0 條,其中 major 0 條

已驗主張的證據:
- `scripts/lumos:77186`、`:77194`、`:77685`、`:77706` 讀過原文,確認 `deadline=None` 的語意與預設上限 20 秒。
- `scripts/lumos:12848`、`:12933` 讀過原文,確認 `_levenshtein_le1` 的簽名與呼叫形狀。
- `_ss_late`、`_ss_spent`、`_ss_cfg_near`、`_SS_PEM_HINT_RE` 用 grep 查過全部呼叫與殘留。
- `scripts/hooks/pre-push:789-827` 對照 room-guard 與 secret-scan 兩段。

未驗範圍:新測試的內容,以及行為正確性(別的席負責);沒有跑 `-k` 子集。

severity: clean
