severity: major

### 1. 缺物件說明印出的遠端網址,遇到路徑裡有 `@` 會被砍掉前半段,印出的不是真正的網址

severity: major

blocking: 是

引句:「url = _out_clean(re.sub(r"[?#].*", "", re.sub(r"^((?:[^:/]+:+)*//)?.*@", r"\1", r.stdout.strip(), flags=re.S)), 200) if r is not None and r.returncode == 0 else "看不出來"」

依據: repro: 在審查複本裡把遠端 `up` 的網址設成 `/home/me/work@2024/repo`,呼叫 `_git_missing_report({"s": "up"})`,只取遠端那一行
```
$ python3.14 t4.py
遠端 up:2024/repo
```

去帳密的 `.*@` 是貪婪比對,會吃到整串最後一個 `@`,不只吃主機前面那段帳密。
- 完全正常的本機路徑 `/home/me/work@2024/repo` 被印成 `2024/repo`。
- `協定://主機/路徑` 形的網址,路徑裡只要有 `@`,真正的主機就整段不見,畫面上剩下的是路徑後半段。
- 不是 `協定://` 形的遠端值,`@` 之前的內容同樣整段消失。

使用者定的必守條件②要靠這行網址,讓人先確認是自己認得的遠端,再決定要不要執行下一行的 `git fetch`。現在印出的值可以跟 git 實際要連的不同,這個確認就失效了。

修法方向:只剝「主機部分」裡的帳密,也就是 `://` 之後到第一個 `/` 之前的最後一個 `@` 以前;scp 形只剝第一個 `/` 之前的部分;本機路徑不動。

現有的 `t_git_missing_report_safe_to_print` 實跑是 10 passed。它的網址案例裡,`@` 全部落在主機部分,沒有路徑含 `@` 的案例,所以照綠。要補的案例是「路徑含 `@`」的本機路徑與網址各一。

### 2. 外層 git 已開事件記錄時,所有想補抓的紀錄併成一筆,專案路徑可能指到別的專案

severity: minor

blocking: 否

引句:「sid, ev, argv = str(d["sid"]).split("/")[0], d["event"], list(d.get("argv") or [])」

依據: repro: 帶 `GIT_TRACE2_PARENT_SID=outer-sid`,對 a、b 兩個 repo 各跑一次 `git rev-parse`,看事件檔的 `def_repo`
```
sid=outer-sid/20261228T234152.501248Z-Haf2dec7a-P00003dfd worktree=…/exp/a
sid=outer-sid/20261228T234152.525282Z-Haf2dec7a-P00003e01 worktree=…/exp/b
```

使用者的全域設定開了 git 事件記錄時,掛鉤裡的 Lumos 會繼承外層 `git push` 的 sid。這時它叫的每一支 git,sid 第一段都一樣。照引句那行取第一段當鍵,結果是:
- `hits` 只剩一筆,說明永遠印「1 次」。
- `where` 用 `setdefault`,記到的是這次第一支 git 的專案,不一定是缺物件的那個。
- 於是後面 `ls-remote --get-url` 可能在錯的 repo 查網址。

擋下與否不受影響,只有說明內容錯。這個情境需要外層 git 開著事件記錄,我只實跑驗了 sid 的形狀,沒有跑端到端。修法是扣掉繼承來的父 sid 前綴之後,再取第一段。

### 另外看過、沒有列為發現的
- **收工寫法檢查把「不准連」傳給子行程:** 鉤子先設 `GIT_ALLOW_PROTOCOL=""`,子 `lumos` 會把它當成使用者原本的值,我實跑確認了這點。但收工模式(`lint-new --worktree`)依 `_lint_spawn` 的說明不跑專案宣告的命令,所以沒有構成必守條件⑥的實際破壞。
- **完整專案誤報:** 我抽查了 `_lens_git(..., hooks=True)`、`pull`、`clone`、`ls-remote`、記憶清掃的 `fetch`,都有還原使用者環境。沒有逐一掃完所有連遠端的路徑。
- **離開碼:** `SystemExit` 帶字串、帶 `None`、「永遠不擋」那幾支,照程式讀都對。推送前指令清單 `EVIDENCE_PUSH_HOOK` 沒有逐支跟掛鉤對過。
- **沒做的:** 沒有自建部分複製做端到端實驗,沒有做改壞測試的驗證,除上面那一支外沒跑其他新測試。

### 圖譜固定席與 pitfalls 清單判定
固定席筆記我只看了附上的清單與合約行,沒有逐篇讀全文。

- **lumos-cli-lifecycle(re-inject 保留 sentinel 之外內容):** 不影響,這份 diff 沒動注入邏輯。
- **guard-kill(離開碼優先序、`--json` 一行 stdout):** 正常專案不影響。缺物件時最後一關只往 stderr 印,離開碼改成 2,跟「沒跑成」同級。
- **lumos-cli-read(search 預設排除 superseded):** 不影響,沒動搜尋濾網。
- **審查證據補取、測試執行器:** 開複本那步只放行本機檔案、來源端另外關掉,照程式讀沒有看出破壞;沒有實跑。
- **graph-sync-coverage、回合結束寫法檢查:** 兩支鉤子在缺物件時只提醒、不擋,符合必守條件④。
- **pitfalls-code-loop 與其餘只列名的節點:** 沒有看出影響,未逐篇核對。
- **pitfalls 的 ruff 告警:** 全在新測試檔的寫法風格,不影響行為。
- **pitfalls 併發題:** `_git_missing_seen` 的讀取位置沒有鎖。我沒找到多執行緒同時呼叫它的路徑,也沒有逐一排除。
- **pitfalls 資源題:** 事件檔用 `with` 開,`mkstemp` 拿到的描述子立即關閉,沒問題。
- **殘留合約:** 鏡頭註明這次的新增殘留算不出來,我沒有另外翻 `governance/residual-index.json`,這題未答。

我建的審查複本 `/tmp/lumos-seat-work/code-缺內容不連遠端/正確性-sonnet/r` 已刪除,被審的工作樹沒有改動。
