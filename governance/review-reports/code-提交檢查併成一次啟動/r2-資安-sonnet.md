severity: minor

## 發現 1:修補讓併跑的子程序用 `sigaction` 重設 SIGCHLD 忽略;macOS 上檢查裡失敗的子指令會讀成成功
severity: minor
blocking: 否
引句:「for sig, how in was.items():」
依據: repro: `python3.14 -I -c`,比較「忽略由 exec 帶進來」與「行程內自己再呼叫一次 `signal.signal(SIGCHLD, SIG_IGN)`」,兩者都跑一個必定失敗的 `git rev-parse --verify nosuchref`
```
inherited SIG_IGN 128
restore SIG_IGN 0
Darwin
```

位置:`scripts/lumos:123652-123653`(`_commit_checks_child`),`was[signal.SIGCHLD]` 在 `:123740` 存下。

**哪裡出錯**
- macOS 上,經 exec 傳下來的 SIGCHLD 忽略只看得到設定值,系統不會自動收走子程序,`subprocess` 拿得到真的回傳碼。
- 修補讓併跑的子程序自己再呼叫一次 `signal.signal(SIGCHLD, SIG_IGN)`,這會真的啟用自動回收。之後檢查裡任何失敗的 `git`,`returncode` 都是 0。
- 會擋人的檢查若靠 git 回傳碼判斷「讀不到」,這時就會當成讀到了。我只驗到回傳碼變 0,沒有逐道追哪一道會因此放行。

**攻擊路徑(推論,第二項不成立)**
- 誰:使用者本人,或照常操作的 AI。
- 從哪:上層程序忽略 SIGCHLD 時執行 `git commit`。
- 送什麼:繼承下來的忽略設定。
- 拿到什麼:檢查的子指令失敗被當成功。

在本機走真的掛鉤時,`/bin/bash` 3.2 與 Homebrew bash 都因為 `5< <(…)` 這個行程替代,讓主程式拿到的是預設值,各跑 6 次都一樣。所以正常提交走不到,只有不經掛鉤、直接叫 `commit-checks` 時才走得到。因此只列 minor。

同一點也和計劃〈中斷〉那句「SIGCHLD 被上層設成忽略時會一路傳進來」對不上:在本機走掛鉤時沒有傳到主程式。Linux 我沒有驗。

**建議**:子程序不要還原 SIGCHLD 的忽略,讓它停在預設值。`t_commit_batch_no_carry_over` 目前只比 `getsignal` 的值,抓不到這個差別;應改成比子指令的回傳碼。

**歸因:有證據的修復回歸**(只限直接叫 `commit-checks` 的路徑)
- 做法:用兩版的 `_commit_checks_*` 與 `_cli` 原文組假主程式。上層忽略 SIGCHLD,不經行程替代直接叫 `commit-checks`,檢查裡跑 `sh -c "exit 7"`。
- 修前 `0ac80727`:`home CHLD <Handlers.SIG_IGN: 1> … sub_rc 7`,回條 `['start','pass']`。
- 修後 `6c8d00aaf`:`home CHLD <Handlers.SIG_IGN: 1> … sub_rc 0`,回條 `['start','pass']`。
- 同一上層單獨叫 `lumos home check`:兩版都是 `sub_rc 7`。

## 三問

**① 原問題(SIGCHLD 忽略時卡住)有沒有修好的行為證據**
- 在假主程式開頭插入 `signal.signal(SIGCHLD, SIG_IGN)`(跟新測試同一個做法),走掛鉤:修前 90 秒逾時,修後回 0。這個情境下已修好。
- 同一次修後輸出裡,四道檢查的 `sub_rc` 全是 0(應為 7)。這是插入寫法本身就啟用了自動回收,逐次跑在同樣插入下也會如此。
- 改成由上層 exec 帶進忽略、走掛鉤:修前、修後都回 0,本機重現不出卡住。實際上層環境(例如 Linux)是否會卡,未判定。

**② 正常、錯誤與相鄰路徑**(`/bin/bash` 走掛鉤,假主程式)

| 情境 | 修前 | 修後 |
|---|---|---|
| 一般併跑 | rc 0,`CHLD SIG_DFL`、`INT default_int_handler`、`sub_rc 7` | 相同 |
| 上層忽略 SIGCHLD,併跑 | rc 0,子程序看到 `SIG_DFL`、`sub_rc 7` | 相同 |
| 上層忽略 SIGCHLD,逐次 | rc 0,`SIG_IGN`、`sub_rc 7` | 相同 |
| 上層忽略 SIGINT,併跑 | rc 0,子程序 `INT SIG_IGN` | 相同 |

- 檢查自己開的子程序:上面這幾格都正常,例外是發現 1 那條路徑。
- SIGINT:只驗了設定值的傳遞。實際按 Ctrl-C 的中斷行為我沒跑,未判定。
- Windows:只讀了程式。掛鉤在 msys、cygwin、win32 不併跑;`_commit_checks_start` 在寫「start」之前就因沒有 `fork` 丟例外,走不到 `signal.SIGCHLD`。沒有在 Windows 上跑。

**③ 新發現的同一案例在兩版的結果**:修前 `sub_rc 7`,修後 `sub_rc 0`(見發現 1)。

## 三類逐項

**① 提示注入:已看,沒有新洞。**
- 檔名與路徑用位元組原樣印到標準錯誤,跟舊掛鉤的 `echo "$out"` / `$f` 信任程度相同。
- 出錯訊息多帶的是例外文字。
- 技能文件與筆記的新增段落沒有夾給 AI 的指令。

**② 讀寫與執行越界:已看,無。**
- 執行的仍是 `$REPO_ROOT/scripts/lumos`,跟舊掛鉤一樣,沒有新的下載或寫檔位置。
- 清單用空位元組分隔,沒有 shell 插值。
- 子程序關掉回條描述子 3,描述子 4、6 也不會留給它,檢查的輸出寫不進回條。
- 新增行裡我用常見密鑰與信箱樣式搜過,沒有命中。秘密掃描有 1 支檔沒讀到,我不知道是哪一支。

**③ 一步繞過:除發現 1 外沒找到。**
- 假的 `python3.14`(指向 `/usr/bin/true`,修後版實跑):印「併跑沒有啟動(離開碼 0)」後走逐次,再由 3.14 查證擋下,rc 1。沒有假放行。
- `LUMOS_COMMIT_SEQUENTIAL` 與繼承來的 `OSTYPE` 只會讓它改走逐次,檢查不會少。
- `_batch`、`polluted`、`_lumos_lint_fail` 都在掛鉤裡重新指定。併跑路徑沒設的 `CC_PY`,後面的關卡沒有再用。

**技術棧資安條款**(python-idioms R15、R16、R18):沒有 `shell=True`、沒有反序列化、沒有秘密寫進記錄。測試檔只殺自己開的程序群組與自己假程式記下的 pid。

## manifest 與證據

誤報: E9728dcc12b9c, E18b9c74a9264, E4f6522dbd20a, E356d17c9d556 理由:四處分別是開完就 `os.close` 的空裝置,以及三個 `with open(...)`,檔案代號都有關。

併發類題目依本席規則判範圍外。

## 執行紀錄

- 沒有跑 `scripts/test_lumos.py`(開跑前負載超過 60),只做小型實驗;實驗時負載約 80 到 130。
- 逾時那次實驗留下兩個我自己的程序(pid 64062、64063),已按 pid 殺掉。
- 臨時目錄 `/tmp/lumos-seat-work/code-提交檢查併成一次啟動/r2-資安-sonnet` 已刪,repo 沒有改動。
