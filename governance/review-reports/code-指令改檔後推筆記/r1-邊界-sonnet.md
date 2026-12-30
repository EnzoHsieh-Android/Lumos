severity: major

### F1 快照記的提交從 repo 裡消失後,這個會談再也推不出筆記
severity: major
blocking: 是
依據: repro: 用考題檔的 `_cn` 臨時專案(假 lumos、真掛鉤),兩種情境各跑一次
```
情境一:c.run("ls");c.run("rm -rf .git && git init -q -b main && git add -A && git commit -qm re");之後每條 echo N > src/f1.py
after reinit: '…這條指令改了哪些檔沒看到(git 離開碼 128);下一條指令會補看。'
1 '…連續 3 次看不到改了哪些檔(git 離開碼 128),先停 10 分鐘再試;恢復後會補看這段期間變的檔。'  head=bbca3699(舊提交,沒再前進)
2、3、4 ''
時鐘撥 601 秒後改 src/f2.py → 又是「沒看到(git 離開碼 128)」

情境二:c.run("git commit -q --amend -m two2 && git reflog expire --expire=now --all && git gc -q --prune=now")
同樣是離開碼 128,之後連續 3 次後停 10 分鐘
```
引句:「else _tree(self.root, self.was_head, look, self.until)」

(第 2 包)`scan` 拿存檔裡的 `was_head` 跑 `ls-tree`,`_moved_base` 也拿它跑 `diff-tree`。那個提交已經不在時,git 回 128 並丟 `FindFail`。失敗路徑只重讀存檔、累加 `find_fail`,永遠不重拍快照,所以 `head` 一直是那個不存在的提交。

會走到這裡的情況:改寫歷史後清理(`reflog expire` 加 `gc --prune=now`),或同一路徑刪掉重新 clone、重新 init。結果是整個會談的指令改檔都推不出筆記,訊息裡的「恢復後會補看」也不成立。

最小改法:比對前用允許清單裡的 `rev-parse -q --verify <was_head>^{commit}` 確認提交還在。不在就重拍快照,走既有的 `tell_reshot` 講明。另加一題固定它。

### F2 路徑含空白、括號或逗號的另一個工作區,指令寫明了路徑也默默不推
severity: major
blocking: 是
依據: repro: `git worktree add` 到不同名字的資料夾,再跑 `cd "<wt>" && echo 2 > src/f1.py`(事件的 cwd 仍是主工作區)
```
wt-plain cd-quoted pushed: True
wt space cd-quoted pushed: False   ''
wt(1)    cd-quoted pushed: False   ''
wt,x     cd-quoted pushed: False   ''
另一次直接寫入:echo 2 > "<wt space>/src/f1.py" → pushed: False ''
```
引句:「for tok in set(_TOKEN.findall(command.replace("\\ ", "\0"))):」

(第 1 包)`mentioned` 只處理反斜線跳脫的空白。最常見的寫法是用引號包住路徑,`_TOKEN` 會在空白、引號、括號、逗號處切開,切出來的片段對不到任何工作區。

S6 要求「指令提到同 repo 的另一個工作區時應推那邊的筆記」,這裡沒推,也沒講。專案放在「My Projects」或「Dropbox (Personal)」這類路徑下就會中。文件寫的限制只有「用變數組出來的看不到」。

⚠ 實測的事件 cwd 固定在主工作區。真的 Claude Code 在 `cd` 成功後若把事件 cwd 換到新目錄,`cd` 那種寫法會被接住;不帶 `cd` 的直接寫入仍然漏。

最小改法:反過來比,對每個已登記的工作區根,直接查指令字串裡有沒有它(字面,加上 `~` 與 `$HOME` 展開後的寫法),並檢查後面接的是 `/`、引號或字串結尾。

### F3 sha256 專案的第一個提交會把沒改過的檔全當成變了
severity: minor
blocking: 否
依據: repro: `git init --object-format=sha256`(還沒有提交),寫兩支檔,`c.run("ls")` 後 `c.run("git add -A && git commit -qm first")`
```
sha1   → ''(正確)
sha256 → 兩支都推:「【src/f1.py:上一條指令結束後變的,判不出是誰改的…】」
```
引句:「snap, width = now["snap"], len(now["head"]) or 40」

(第 2 包)沒有提交時 `head` 是空字串,指紋固定用 sha1 算。第一個提交後物件編號變成 sha256,跟看過的指紋對不上。最小改法:`head` 為空時從索引的物件編號長度推,或看到寬度換了就重拍快照。

### F4 超過 20 MB、沒有副檔名的編譯產物會被當成程式檔點名
severity: minor
blocking: 否
依據: repro: `c.run("head -c 21000000 /dev/zero > server")`
```
剛才的指令前後有檔案變了,這則沒有附筆記…
這幾支變了,但太大,沒比對:server
```
引句:「self.add(p, "big", None)」

(第 2 包)太大那條路在「沒有副檔名就要看 `#!`」的過濾之前就 `continue` 了。`go build -o server` 這類沒被忽略的產物,會讓沒改程式的指令多話。最小改法:沒有副檔名時先讀前兩個位元組,不是 `#!` 就不報。

### F5 直譯器路徑裡有「某某.py…」的資料夾時,全新安裝一支掛鉤都不註冊
severity: minor
blocking: 否
依據: repro: 在 `…/dev.python/v` 建 venv,用它的 python 跑 `merge-claude-settings.py`
```
還沒裝到:dev.py;這幾支先不註冊,再跑一次 lumos install
```
引句:「for n in [_hook_script(h["command"])] if not (HOOKS_DIR / n).is_file()]」

(第 4 包)`_hook_script` 取命令字串裡第一個像 `.py` 的片段,抓到的是直譯器路徑而不是腳本。舊版在同樣路徑下本來就壞:同一個 matcher 的項目會被當成同一支,互相蓋掉。新的檢查讓空設定檔變成一支都沒有,離開碼仍是 0。這種資料夾名很少見。最小改法:腳本名取 `hooks/` 之後那一段。

### F6 鉤子防護守衛放寬後,有幾種壞寫法由紅變綠
severity: minor
blocking: 否
依據: repro: 直接呼叫 `_gee_hooks_loose`,三組假原始碼,細節在保密段
引句:「if users and all(lines <= _gee_hardened_first(trees[o]) for o, lines in users):」

(第 4 包)`_gee_hooks_loose` 有一條資安發現,細節在保密段。

### 固定席筆記逐條判
`scripts/lumos` 我只看了第 3 包裡這支的 diff,下面的「不影響」以此為據。

| 筆記 | 判定 |
|---|---|
| lumos-cli-lifecycle(re-inject 合約) | 不影響:diff 只動安裝清單、輸出轉印與防護狀態,沒碰 sentinel 覆寫 |
| 測試假綠形態 | 不影響:新增的 `t_lens_fallback_changed_lines_failure_told` 有「現場成立」前置斷言 |
| lumos-cli-read(search 濾網)、guard-kill(離開碼與 JSON) | 不影響:diff 沒碰這兩條路 |
| bound-tests-gate | 不影響:沒改判定邏輯 |
| 改檔前推播、測試執行器、pitfalls-code-loop | 沒有逐行驗 `impact-hook.py` 與測試檔的改動,不下判斷 |
| 只列名的其餘節點 | 沒有開檔,不下判斷 |

### 看過、沒發現問題的
- **壞輸入:** 讀碼確認,壞 JSON、非物件、深層巢狀都落到入口的 `except`,離開碼 0。沒有另外實跑。
- **會談與工具編號:** 會談編號先雜湊才進檔名,含斜線或超長都不影響路徑。
- **子工作區與裸 repo:** 裸 repo 找不到 `.git`,靜默不做事。
- **舊更新程式混用:** 只註冊已在家目錄的檔,方向正確(例外見 F5)。
- **考題:** 只跑了 `t_cmdpush_other_places`,11 passed。幾題靠 `sleep` 與預算秒數(例如「每支都慢」那組),忙碌時的穩定度我沒有重複跑,不下結論。
- **證據包:** `_list` 的子程序有砍掉並等待,`_read` 用 `with`。其餘 E 編號沒有逐筆複驗。
- **派工詞提到的前後比對檔:** `governance/review-reports/指令改檔後推筆記/guard-rule-compare-after-hook.txt` 在工作區與複本裡都不存在。F6 是我自己比的。

我開的實驗資料夾 `/tmp/lumos-seat-work/code-指令改檔後推筆記/邊界-sonnet` 已刪除,repo 沒有改動。

**總結:** 兩個 major,一是快照裡的提交消失後永遠不恢復,二是引號包住、含空白或括號的工作區路徑默默漏推;另有四個 minor。
