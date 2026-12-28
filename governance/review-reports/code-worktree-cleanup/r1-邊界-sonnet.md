severity: major

我發現 5 條。F1 到 F5 都用臨時 repo 或假 git 實際跑過,腳本用 `python3.14` 載入 HEAD 的 `scripts/lumos`。

### F1 環境裡有 GIT_DIR 時,清殘骸問錯 repo:使用者上鎖的樹被刪,別的 repo 的自家登記永遠鎖著
severity: major
blocking: 是
引句:「owner = _isolated_worktree_common(wt) if os.path.isdir(wt) else None」
依據: repro: `python3.14 a2.py` 與 `e.py` A 段。repo a 在暫存區開 `lumos-kill-*/wt` 並改到兩天前,設 `GIT_DIR=<repo b>/.git` 後呼叫 `m._isolated_worktree_sweep(b,"lumos-kill-")`。
```
A(a 的樹用 "keep me" 上鎖)
 no GIT_DIR  | user-locked file exists: True  | leftover admins in a: ['wt']
 GIT_DIR set | user-locked file exists: False | leftover admins in a: ['wt', 'wt1']
a2(a 的 lumos-temp 殘骸;清完再對 a 跑 worktree prune --expire=now 與 gc --prune=now)
 folder exists: False
 worktree .../lumos-kill-y/wt ... locked lumos-temp 1798203290 x
```
- **原因:** `_isolated_worktree_common`(`scripts/lumos`)跑 `git -C <wt> rev-parse --git-common-dir` 時沒有清掉 GIT_DIR,回傳的是目前這個 repo,不是樹所屬的 repo。
- **什麼時候會中:** 附加工作樹裡推送時,掛鉤帶著 GIT_DIR(`_git_foreign_env` 那一帶的說明自己寫了)。推送前的合約測試閘會走到 `_isolated_worktree_sweep`。
- **壞在哪:**
  - 查不到鎖就當沒上鎖,使用者上鎖要留的資料夾整個被刪。
  - 別的 repo 的 lumos-temp 登記沒解除。因為現在會上鎖,git 的 prune 和 gc 永遠不收,要等那個 repo 自己再開一次暫存樹。
- **修的方向:** 查詢和後續的移除都要用 `env=_git_foreign_env()`。現有的「別的 repo 留下的」測試沒有設 GIT_DIR。

### F2 git 舊於 2.17 時,每跑一次就多一筆永遠清不掉的鎖住登記
severity: minor
blocking: 否
引句:「_isolated_worktree_git_quiet(where, "remove", "-f", "-f", real)」
依據: repro: `python3.14 shim.py`。假 git 對 `worktree add --lock --reason` 和 `worktree remove` 回 129,開收 3 次後跑 `git worktree prune --expire=now`。
```
after user prune: 3 locked left
```
- `git worktree remove` 到 2.17 才有。這次先上鎖(`lock` 2.10 起),`drop` 和 `forget` 卻只靠 `remove` 解除。
- 改版前沒上鎖,刪完資料夾後的 prune 收得掉。
- 退路的假 git 只模擬了不認得 `--reason`,沒模擬沒有 `remove`。`remove` 失敗時先 `worktree unlock` 或直接處理自己那一筆即可。

### F3 原文守衛抓不到 Python 裡整串寫的 `git -C <路徑> gc`
severity: major
blocking: 是
引句:「_WTC_MAYBE = _wtc_re.compile(r"worktree|\"gc\"|'gc'|maintenance|\bgit gc\b")     # 一個字都沒提到的檔不用剖析」
依據: repro: `e.py` B 段,載入 `test_worktree_cleanup.py` 後呼叫 `_wtc_scan_py` 與 `_wtc_scan_text`。
```
'os.system("git -C . gc")' []
'subprocess.run(f"git -C {r} gc --prune=now", shell=True)' []
'subprocess.run("git --git-dir=x gc", shell=True)' []
'subprocess.run("git  gc", shell=True)' []
'subprocess.run(f"git -C {r} maintenance run", shell=True)' []
'os.system("git gc")' [(1, 'git gc')]
 shell 'git -C "$REPO ROOT" gc\ngit --no-pager gc\ngit -C x worktree \\\n  prune\n': []
```
- 預篩只認 `"gc"`、`'gc'`、`git gc`。上面前幾種整段被跳過,`_WTC_TEXT` 根本沒機會比對。
- 這些是字面字串,不屬於「子指令用變數或拼字串」那條已知限制。
- gc 只清三個月以上的登記,行為測試的登記都是新的,抓不到。對 gc 和 maintenance 來說,原文守衛是唯一的驗證。
- shell 那組另外漏掉帶空白的引號路徑、`--no-pager` 和換行接續。

### F4 守衛沒掃根目錄的 install.sh、get.sh 和整個 slim/
severity: minor
blocking: 否
引句:「for d in ("scripts", "governance", "mods", ".github"):」
依據: file: `scripts/lumos_tests/test_worktree_cleanup.py:539`
- 只掃這四個資料夾,外加 `skills/`。
- `install.sh`、`get.sh`、`slim/install.py`、`slim/install.sh`、`slim/uninstall.py`、`slim/hooks/pre-commit`、`slim/hooks/post-commit`、`.claude/hooks/session-start.sh` 都沒掃到。這些是會在使用者專案裡跑的產品程式。
- 在其中任何一支加 `git -C "$proj" worktree prune`,測試照綠。

### F5 locked 檔讀不到時,清殘骸把它當成沒上鎖
severity: minor
blocking: 否
引句:「讀不懂的那一筆跳過,也就不會去動它。」
依據: repro: `python3.14 a3.py`。使用者上鎖的暫存樹改到兩天前,`chmod 000` 它的 `locked` 檔,再呼叫 `_isolated_worktree_sweep`。
```
user-locked file exists: False
```
- `_isolated_worktree_locks` 遇到 OSError 就把那筆略掉,清殘骸的 `.get(wt)` 得到 `None`,等同沒上鎖,接著 `remove -f -f` 並刪資料夾。
- `gitdir` 讀不到或非 UTF-8 走同一條路。
- 行為跟註解相反。觸發條件很窄。

### 查過、沒發現問題的邊界
- 專案路徑含空白和中文、暫存路徑含空白和中文、`/private` 前綴,搭配 `worktree.useRelativePaths=true`:鎖照樣認得出,使用者的登記沒動。
- `_events_main_trusted` 改用共用函式後,例外處理跟原本等價。
- 129 的判斷看回傳碼,不受 LANG 影響。

### 證據包
誤報: Ecf8ba2b6cebf 理由:那是讀 git 登記資料夾的 `locked` 檔,不是併發鎖;共用規則也把這類列在範圍外。

### 固定席筆記
我只讀了這次 diff 和附上的合約行,沒有跑任何 repo 測試。

| 節點 | 會不會破壞 |
|---|---|
| guard-kill(rc 優先序、`--json` 純度) | 不會,新增的 git 呼叫都擷取輸出,沒動 rc |
| lumos-cli-lifecycle、lumos-cli-read | 不會,沒碰 re-inject 和 search |
| bound-tests-gate | 擋下邏輯沒改,但它的清殘骸呼叫受 F1 影響 |
| 測試假綠形態 | 新的行為測試有前置斷言;原文守衛的漏洞見 F3、F4 |
| pitfalls-code-loop、測試執行器、loop-convergence-recording | diff 沒碰這幾塊 |
| 其餘只列名的節點 | 只有名稱,沒逐篇讀,不判定 |

實驗目錄 `/tmp/lumos-seat-work/code-worktree-cleanup/邊界-sonnet` 已刪。過程中一次指令被席位掛鉤擋下(裡面的小腳本要做推送實驗),我沒有繞過,GIT_DIR 那一點改引程式裡的既有說明。

最高嚴重度:F1、F3。
