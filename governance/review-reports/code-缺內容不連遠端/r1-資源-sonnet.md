severity: minor

### 1. lumos 自己接住 SIGTERM 的路徑不刪事件記錄檔

severity: minor

blocking: 否

引句:「atexit.register(lambda: os.getpid() == me and Path(path).unlink(missing_ok=True))」

依據: repro: 在臨時目錄的副本裡載入 `scripts/lumos`,依序呼叫 `_git_trace_file()`、設好工作樹登記(含 `'pgid_file':None`)、呼叫 `_lint_wt_on_term(15,None)`,並把 `TMPDIR` 指到空資料夾
```
沒檢查到:被中止(收到 SIGTERM,已收掉檢查工具與快照)(狀態 not-checked)
rc=3
-rw-------@ 1 enzo  wheel  0 Dec 29 07:44 lumos-git-trace-chkahwyz
```

- `_lint_wt_on_term` 最後用 `os._exit`,所以 atexit 不會跑。
- 它會刪快照、暫存 SARIF 和 `borrowed_dirs`,但記錄檔沒有登記進任何一格。
- 收工寫法檢查的掛鉤逾時時正是先送 SIGTERM,每逾時一次就留一個檔。
- 秘密掃描的中止分支走同一支處理器。
- 這不是作者已知的「被強制停掉」:程式有收尾機會,只是漏收。
- 上面的重現在呼叫處理器前沒跑任何 git,所以檔案是 0 位元組;實跑時檔案裡是已經記下的事件。
- 修法:把記錄檔登記進 `temps`,或在處理器裡刪。

### 2. 殘留記錄檔只有「看工作目錄差異」那條路會掃

severity: minor

blocking: 否

引句:「for d in (*tmp.glob(_GIT_DIFF_IDX_PREFIX + "*"), *tmp.glob(_GIT_TRACE_PREFIX + "*")):」

依據: file: `scripts/lumos:99762`

- `_git_diff_idx_box` 全檔只有 `_git_diff_env` 這一個呼叫點。而 `_git_diff_env` 遇到 `--cached`、兩個版本互比時直接返回,走不到那裡。
- 只跑查詢、提交前檢查、CI 類指令的機器永遠不會掃。說明寫的「一天後掃掉」實際是「下一次有人做工作目錄差異、而且檔案已超過一天時」。
- 單檔不小。我自己兩次 `lumos doctor` 被 `timeout` 砍掉,系統暫存區留下 3,436,709 與 3,345,659 位元組兩個檔(當時跑了約 1200 次 git,還沒跑完)。兩檔的 `worktree` 欄是我的副本,我已確認沒有程序開著後刪除。
- macOS 系統自己會清暫存區,所以只列 minor。
- 修法:掃除移到 `_git_trace_file` 開新檔時做。

### 3. 父 git 開著事件記錄時,多次缺物件會併成一筆,網址可能取自別的專案

severity: minor

blocking: 否

引句:「sid, ev, argv = str(d["sid"]).split("/")[0], d["event"], list(d.get("argv") or [])」

依據: repro: `GIT_TRACE2_PARENT_SID=OUTER GIT_TRACE2_EVENT=<檔> git rev-parse HEAD` 跑兩次,再把兩個專案的合成事件餵給 `_git_missing_seen`
```
"sid":"OUTER/20261228T234439.165452Z-Haf2dec7a-P0000fb3d"
"sid":"OUTER/20261228T234439.189849Z-Haf2dec7a-P0000fb3e"
{'OUTER': 'up'} {'OUTER': '/repo-a'}
```

- 合成事件是:`/repo-a` 一次一般 git,`/repo-b` 兩次想補抓。結果只算 1 次,專案記成沒有補抓過的 `/repo-a`。
- `_git_missing_report` 會拿 `/repo-a` 去算遠端網址,使用者被要求確認的網址就是錯的。
- 觸發條件:使用者在 git 全域設定開了事件記錄,而 lumos 是由 git 掛鉤叫起的。git 這時會把 `GIT_TRACE2_PARENT_SID` 傳給子行程。
- ⚠ 「掛鉤裡會帶這個變數」是依 git 的 trace2 行為推的,我沒有實際掛一支掛鉤量過。
- 修法:取 sid 的最後一段,或在入口把 `GIT_TRACE2_PARENT_SID` 拿掉。

## 量測(沒有另開發現)

| 項目 | 結果 |
|---|---|
| 記錄檔大小 | 約 2.7–4.4 KB 一次 git |
| `search`、`context` | 2 次 git,3 KB |
| `impact --file scripts/lumos` | 63 次 git,276 KB,讀一次約 1 ms |
| `doctor` | 被砍時約 1200 次 git,3.3 MB |
| 事件記錄的額外耗時 | 各跑 150 次 `rev-parse`,開與不開的差距落在機器雜訊內(25→34 ms、31→30 ms) |
| 部分複製判斷 | 一次 `git config` 約 24–28 ms(機器很忙)。三個呼叫點,最密的是殺傷力還原,每條壞法一次,相對跑測試可忽略 |

- **讀取量:** 只讀新增的部分,沒看到二次方工作。寫入前的檢查不會吃掉有時限呼叫的預算。
- **fork:** 提交前併跑是先 fork 再進 `main()`,每個子程序各開各刪自己的記錄檔;母程序的 `os._exit` 沒有開檔。
- **CI 新步驟:** 在本機把清單組出來要 1.3 秒,共 3542 份、磁碟大小約 16.5 MB,只有一次抓取,不會把時間、磁碟、連線用光。抓取本身沒有連網實跑。

## 圖譜固定席與 pitfalls 逐條判定

**圖譜固定席**(只讀了固定席檔列出的摘要與合約行):

| 節點 | 判定 |
|---|---|
| 審查證據補取 | 資源面不影響。複本那一步只多放行本機檔案協定,沒有新增暫存物 |
| graph-sync-coverage | 不影響。掛鉤只在讀不到時多跑兩次 git 並提醒一次 |
| 回合結束寫法檢查 | 掛鉤行為不變(只多一句說明);但它的 SIGTERM 收尾會留下記錄檔,見第 1 條 |
| lumos-cli-lifecycle | re-inject 合約沒有碰到 |
| guard-kill | 缺物件時 `_git_missing_judge` 會把離開碼改成擋下碼,包含原本 survived 的 1;完整複製不受影響。JSON 那條合約不受影響,說明走 stderr |
| lumos-cli-read | search 的排除規則沒有改到 |
| pitfalls-code-loop、測試執行器 | 資源面不影響 |
| 只列名的其餘節點 | 沒有逐篇讀 |

**pitfalls 清單:**
- 堆疊題目適用數是 0。
- 清單裡的 24 筆 ruff 項目,依共用派工說明屬機械檢查已處理,不在資源鏡頭內。

**清理:** 臨時目錄裡的副本 `r` 已刪。系統暫存區的 `lumos-idx-*` 分不出哪些是我被砍掉的那幾次留下的,沒有動。
