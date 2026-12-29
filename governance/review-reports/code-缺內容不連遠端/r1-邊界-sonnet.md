severity: major

### 1. 缺物件說明印出的遠端網址,可能不是實際會連的那一個

severity: major

blocking: 是

引句:「"""說明裡的外來文字:網址去掉帳密與控制字元,遠端名不像名字時不塞進要人照打的指令。"""」

依據: repro: 把 `_git_missing_report` 那兩層 `re.sub` 原樣套在一般字串上(`python3.14 -I`),另用部分複製的臨時專案實跑 `impact --diff HEAD~1..HEAD`
```
'/srv/me@work/repo.git' -> 'work/repo.git'
'/srv/c#/repo' -> '/srv/c'
'https://u:p@h.invalid/a?k=1' -> 'https://h.invalid/a'

實跑(origin 網址是 <臨時目錄>/exp/me@work/repo.git):
  專案 …/exp/p1,遠端 origin:work/repo.git
  怎麼補:★只有你信任這個專案才執行★,先確認上面的遠端網址是你認得的。…
    git fetch --refetch --no-filter origin
```

位置是 `scripts/lumos` 的 `_git_missing_report`。

- 去帳密那一層用貪婪的 `.*@`,沒限定在主機段。網址或本機路徑後段只要有 `@`,前面整段會被吃掉。
- 去查詢字串那一層把本機路徑裡的 `#`、`?` 之後也切掉。
- 結論:印出的主機或路徑可以跟 git 實際要連的不同。使用者照訊息「確認網址認得」之後執行補抓指令,確認的是錯的東西,違反必守條件②。
- 修法方向:帳密只在 `scheme://` 之後、第一個 `/` 之前的主機段裡去掉;本機路徑原樣印;認不出形狀的就說看不出,不要裁成像樣的網址。
- 該補的考題:後段含 `@`、含 `#` 的網址與本機路徑,斷言主機與路徑不變。現有那一題只考帳密在主機段的樣子。

### 2. 完整複製的專案移除子模組時,收工檢查謊稱「這個專案是部分複製」

severity: major

blocking: 是

引句:「check("收工同步檢查:講沒查成、不擋", r.returncode == 0 and "沒查成" in r.stderr and "block" not in r.stdout」

依據: repro: 臨時的完整專案(沒有任何部分複製設定),提交一個 gitlink(子模組在上層物件庫裡本來就沒有那個提交),直接呼叫 `check-graph-sync.py` 的 `_head_shebang(p, "vendor")`
```
提醒:這次沒查成收工檢查的一部分:這個專案是部分複製,要讀的上一版內容本機沒有,可能少點名幾支檔。在專案根跑 lumos impact --diff HEAD 看補法。
is shebang: False
```

- 路徑:刪掉的項目沒有副檔名時,`_entry_is_code` 會叫 `_head_shebang`。
- `git show HEAD:vendor` 對 gitlink 會失敗。
- `_say_if_missing` 裡 `rev-parse --verify` 成功、`cat-file -e` 失敗,於是判成缺物件。它沒有先確認專案是不是部分複製。
- 結果:移除子模組的完整專案,收工時會看到假的訊息。這違反必守條件⑤「完整複製的結果跟改前一樣」。
- 修法方向:講之前先確認是部分複製,或至少排除樹裡型別是 commit 的項目;補一題完整專案移除子模組、不得出現這句。

### 3. 配套檔的連線守衛看不到「指令清單先存進變數」這種寫法

severity: major

blocking: 是

引句:「把會連線的 git 子命令當參數傳出去的地方 → {(函式, 子命令)}。不管包裝叫什麼名字都收。」

依據: repro: 在我的程式副本的 `lumos-entry-hook.py` 加一支函式 `cmd = ['git', '-C', str(root), 'fe' 'tch', 'origin']`,下一行 `subprocess.run(cmd, env={})`,跑 `-k t_git_missing_other_files_network`
```
side-list-var t_git_missing_other_files_network rc= 0 ['5 passed, 0 failed']
```

- `_gmo_net_words` 只掃呼叫的位置參數裡的字面值。
- 另外直接拿它解析小段程式:清單先存變數、`for v in ('fetch','pull')`、`os.system(f'git fetch {x}')`、`run(args=[...])` 四種都回空集合。
- 加的那一行用空環境執行,會把鉤子設的「不准連遠端」整個丟掉,考題照綠。
- 這支是配套檔與鉤子「多一處就紅」的唯一驗證。
- 修法方向:改用主程式那邊已有的 `_gee_git_calls`(它收得到存進變數的清單),或掃所有字面清單與 tuple;補上述寫法的守衛自驗。

### 4. 收工同步檢查三個「講沒查成」的呼叫點,有兩個拿掉了考題照綠

severity: major

blocking: 否

引句:「# 收工同步檢查:把上一版的無副檔名腳本從本機拿掉再刪檔,它得讀上一版的第一行才知道是不是程式」

依據: repro: 在程式副本分別改壞後跑 `-k t_git_missing_hooks_only_remind`
```
graphsync-shebang(拿掉 _head_shebang 那次呼叫) rc= 1  ← 會紅
graphsync-tree(拿掉 _say_if_missing(project_root, "HEAD^{tree}")) rc= 0 ['7 passed, 0 failed']
graphsync-impact(_impact_missing 裡的 _say_missing() 換成 pass) rc= 0 ['7 passed, 0 failed']
```

- 另外兩條路(狀態表整個算不出來、`impact --sync-check` 回缺物件)退回安靜放行時沒有任何考題發現。這正是必守條件①要擋的「默默當成沒問題」。
- 修法方向:各補一個場景(缺上一版的樹;只讓子程序 impact 缺物件),斷言 stderr 有「沒查成」。

### 5. 「推送前掛鉤叫的回 1」只考了原本回 0 的情況

severity: major

blocking: 否

引句:「check("② 推送前掛鉤叫的回 1(那裡把 2 當工具出錯而放行)", run(lambda: 0, "note-shape", {"s": "origin"}) == (1, True), "")」

依據: repro: 把 `_git_missing_judge` 的回傳改成 `return rc if _EVIDENCE_CMD in EVIDENCE_NEVER_BLOCK or rc == 2 else _EVIDENCE_RC`,跑 `-k t_git_missing_every_command_judged`
```
judge-keep2 t_git_missing_every_command_judged rc= 0 ['14 passed, 0 failed']
```

- 「已經是 2 就保留」是很自然的改法。改完之後,推送閘指令缺物件又撞到寫入被擋(回 2)時,最後仍回 2,掛鉤當成工具出錯而放行,違反必守條件④。
- 現行程式是對的,缺的是考題。
- 修法方向:補一格 `run(lambda: 2, "note-shape", 缺物件) == (1, True)`。

### 其他考題的改壞結果(會紅,守得住)

| 改壞 | 考題 |
|---|---|
| 快取不問缺物件 | `cache_not_written` 紅 |
| 一行一筆的帳不問 | `nothing_recorded` 紅 |
| 事件的 sid 不切父子 | `seen_reads_git_events` 紅 |
| 取出本機版本時不留記錄檔 | `checkout_stays_local` 紅 |
| 記錄檔結束不刪 | `trace_file_cleanup` 紅 |
| 拿掉 `--upload-pack`(同步改配套指紋) | `other_files_network` 紅 |
| 清單拿掉一個帶 command 的設定名 | `config_names_reviewed` 紅 |

- `_ss_ask_mains` 只拿掉 `GIT_ALLOW_PROTOCOL`、不拿掉記錄檔變數時,`network_only_where_meant` 照綠。我舉不出具體失敗場景,不列為發現。
- `report-two-remotes`(說明只列第一個遠端)照綠,影響小,不列。
- 主程式那支掃描守衛:存進變數的寫法與 `_git_user_env()` 這類,大多由舊的 `_gee_unhooked`、`_gee_restored` 接住,沒有另列。
- 為這次改動而改的舊考題(`_gee_unhooked` 的字串放寬、`test_141` 的排除式、`_GEE_TOOL_SPAWNS` 移到 `_GEE_RESTORED`、`_cli_inproc` 清狀態),我沒看出變弱到會漏的地方。
- 未改壞的基線:`-k t_git_missing_` 105 過 0 紅,`-k t_git_config_names` 5 過 0 紅,git 2.54。

### 圖譜固定席與 pitfalls 逐條判定

我只讀了固定席清單與它列出的合約行,沒有逐篇讀筆記全文。

- **`lumos-cli-lifecycle`(re-inject 保留使用者手寫內容)**:不影響,這次 diff 沒碰注入段落。
- **`guard-kill`(離開碼優先序、`--json` 恰一行 JSON)**:平常不影響。缺物件時出口會把離開碼改成 2,可能蓋掉 survived 的 1。說明走 stderr,不污染 JSON。
- **`lumos-cli-read`(search 排除 superseded)**:不影響,搜尋濾網沒動。
- **審查證據補取、測試執行器**:複本那一步改了放行方式,完整專案開得成(考題實跑過)。執行器只多了兩個要存回的環境變數。
- **`graph-sync-coverage`、回合結束寫法檢查**:受影響,見第 2、4 點。
- **`pitfalls-code-loop`**:臨時實驗裡缺物件時 `code-loop check` 印「OK——可以推」但回 1。掛鉤看離開碼,會擋;畫面上兩句互相矛盾,不另列。
- **超出上限只列名的各篇**:沒有逐篇讀。
- **殘留問答**:diff 新增的兩個治理帳檔只有 bound-tests、drift-check、anchor、anchor-approve 列,沒有 residual 列。所以沒有換編號或改字重問的問答,也沒有第二個代理需要核對。
- **pitfalls 的 ruff 條目**:分號、lambda、and/or 加括號、B023 都在測試檔。B023 的 `err` 在同一圈內就用掉,不影響結果。
- **併發與資源兩條**:模組層的 `_GIT_TRACE`、`_EVIDENCE_CMD` 在單執行緒指令裡用;新增的 `open` 都有 `with`。
- **py 題組**:沒有 async。新增的 git 子行程在 `_git_missing_report` 走 `_lens_git`。

臨時目錄:程式副本 `/tmp/lumos-seat-work/code-缺內容不連遠端/邊界-sonnet/r` 已刪,同層只留基線紀錄 `base.log`。被審的 repo 我只讀,沒有改動。
