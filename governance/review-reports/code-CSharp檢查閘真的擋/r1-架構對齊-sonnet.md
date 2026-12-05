severity: minor

## 架構對齊審查(code-CSharp檢查閘真的擋 r1,範圍 4918a818..a550acc2)

先交代:派工詞指的鎖檔 `…/dispatch-lens/91f58054….json.warming` 不存在,沒有東西要處理,我也沒刪任何東西。我沒有建臨時目錄,所以沒有刪檔動作。

### 1. 分層與依賴方向:對齊
- 新碼全放在 `scripts/lumos` 同一支檔、同一個新增告警閘那一帶。呼叫方向是 `_lint_new_tools`(`scripts/lumos:47450` 附近)呼叫 `_lint_new_project_merge`,再呼叫 `_lint_new_run_projects`,再往下到 `_lint_project_side` 和 `_lint_project_run_one`。這跟既有的 `_lint_new_tools` → `_lint_new_run_cmds` → `_lint_new_run_one` 同形。
- 轉接指令 `cmd_dotnet_sarif` 的擺法、錯誤出口(rc2 加「擋下:」)、不載知識圖譜,都跟 `cmd_dart_sarif`(`scripts/lumos:70556`)一致。
- SARIF 解析從 `_lint_run_and_parse` 抽成共用的 `_lint_sarif_claims` 與 `_lint_rel_to_root`,檔案命令路徑改成呼叫它們,沒有複製一份。新參數只有整專案路徑會傳。這是對齊的做法。
- 沒有跨層直呼。唯一的跨功能呼叫是 `_kill_run`,見下面 a1。

### 2. 命名與錯誤處理:大致對齊,有兩條 minor
- 讀宣告檔回 `(資料, 錯誤字串)` 的寫法,`_lint_project_load` 照 `_lint_deps_load`(`scripts/lumos:46739`)。提醒函式的簽名和三段式輸出,`_lint_shape_advisories`/`_lint_shape_print` 照 `_lint_detekt_*`。這兩處對齊。
- 失敗分類:鄰居用 `u["kind"]` 欄位分類,新碼多一個靠 detail 文字開頭判斷的做法,見 a2。
- 新增 helper 的寫法,見 a3。

### 3. 第二種做法
以下 a1、a2、a3 是 finding,另有兩條 ⚠ 不計入。

### a1:整專案命令改用 `_kill_run` 開程序,與同閘檔案命令的 `_lint_spawn` 並存
severity: minor
blocking: 否
引句:「_rc, tail, _elapsed, timed_out = _kill_run("( " + cmd + " ) </dev/null", tree, max(1, int(budget_end - time.monotonic())))」
file: `scripts/lumos:47691`(新);對照 `scripts/lumos:46353`(`_lint_spawn`)、`scripts/lumos:29143`(`_kill_run`)
- 差異:`_lint_spawn` 輸出全丟、會處理 E2BIG(參數太長)、會登記進 `_LINT_WT_REG`。`_kill_run` 會收輸出尾巴、登記進 `_KILL_RUN_LIVE`、標準輸入靠命令字串裡的 `</dev/null` 接空裝置。
- 具體後果:同一道閘裡「開宣告的檢查命令」現在有兩條路,環境變數清理雖然相同,但標準輸入、輸出處理、登記表三樣不同。以後有人只改 `_lint_spawn`(例如加參數長度處理),整專案那條不會跟著動。
- 這不是自創工具函式,`_kill_run` 是既有的,而且整專案命令確實要讀輸出最後一行。所以按嚴重度錨我只判 minor。⚠ 是否算「第二種做法」交編排者裁。

### a2:用 detail 的字首文字判斷「這筆是整專案命令」,不用結構欄位
severity: minor
blocking: 否
引句:「is_proj = str(u.get("detail") or "").startswith(_LINT_PROJECT_ENV_HEAD)」
file: `scripts/lumos:44949`、`scripts/lumos:47333`;對照鄰居 `scripts/lumos:47872` 起的 `out["undone"].append({"kind": …})` 都用 `kind` 欄位分類
- 具體後果:`_lint_new_cli_unchecked` 和 `_lint_new_classify` 兩處,靠 `_LINT_PROJECT_ENV_HEAD` 這個中文字串前綴認人。哪天有人改 `_lint_project_fail` 組 detail 的寫法,或別的環境類失敗的 detail 剛好以「整專案命令」開頭,分類會靜默錯掉。
- 後果是:該印「沒裝哪個執行檔」的反而不印,或自動放行理由多算一條。目前兩邊文字不會碰撞,所以只是維護風險。

### a3:`_isolated_worktree` 同一個函式裡,git 呼叫出現兩種寫法
severity: minor
blocking: 否
引句:「def _isolated_worktree_git_quiet(where, *args):」
file: `scripts/lumos:29087`(新);同函式 finally 路徑的內聯寫法在 `scripts/lumos:29078`、`scripts/lumos:29081`;`_isolated_worktree_sweep` 的內聯寫法在 `scripts/lumos:29118`
- 具體後果:`except BaseException` 路徑用新 helper(吞 OSError),`finally` 路徑用內聯 `subprocess.run(["git","-C",…])`(不吞 OSError)。同一個函式裡 git 叫不起來的處理方式不一致。
- 專案裡沒有現成的通用 git quiet helper,所以這不是重複既有工具,只是不一致。

### ⚠ 交編排者(鄰居本身不一致,不硬判)
1. 訊號處理:整專案路徑用 `_situation_rule_signals`(`scripts/lumos:47837`,兩段式,第二個訊號 rc130)。lint 家族另有 `_lint_wt_begin`/`_lint_wt_on_term`(`scripts/lumos:45340`、`scripts/lumos:45410`,第一個訊號就 `os._exit`)。同一道閘的檔案命令那一路在推送前沒有任何訊號處理。派工詞點名 `_situation_rule_signals` 為鄰居,函式文件也寫了選它的理由,所以我不列成 finding。
2. 宣告檔讀取:`_lint_project_read` 自己寫了 open、`json.load`、`except` 一套(跟 `_lint_load_and_validate` 同形)。加上 `_lint_load_config`、`_lint_deps_load`,專案裡讀宣告檔現在有四種寫法,各自的失敗語意不同。鄰居本來就不一致,我不判。
- 附帶:命名前綴混用 `_lint_new_project_*`、`_lint_project_*`、`_lintproject_*`。但鄰居也並存 `_lint_new_*`、`_lintcheck_*`、`_lint_deps_*`,所以不列。

### 作者自報三項宣稱,從架構對齊角度的看法
- 「宣告檔任何格式問題就整支不跑」與「連帶編譯錯誤涵蓋所有沒掃的檔」,是行為鬆緊的取捨,不屬於「一不一致」,我不判。
- 52 道裡 1 道等價的宣稱,我沒有驗,屬測試席的範圍。

不對齊共 3 條,其中 major 0 條。另有 2 條 ⚠ 交編排者。
