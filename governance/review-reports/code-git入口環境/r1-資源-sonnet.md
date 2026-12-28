severity: minor

### 1. 被訊號終止時,索引複本的暫存夾會留下,而且沒有人清

severity: minor

blocking: 否

引句:「atexit.register(lambda: os.getpid() == me and shutil.rmtree(box, ignore_errors=True))   # 分出去的子行程不清上一層的」

依據: repro: `TMPDIR=<空目錄> python3.14 leak.py <被審版 scripts/lumos> <一個提交過的小 repo> <訊號>`。leak.py 載入主程式,跑 `_git_entry_env()` 和 `_lens_git(repo,"diff","--name-only","HEAD")`,再對自己送訊號,最後數 `lumos-idx-*`。
```
exit rc=0 left=0
SIGTERM rc=143 left=1
SIGHUP rc=129 left=1
SIGKILL rc=137 left=1
SIGINT rc=130 left=0
```

清理只靠 `atexit`(`scripts/lumos` 的 `_git_diff_env`)。預設動作的 SIGTERM、SIGHUP,以及 SIGKILL,都不會跑它;走 `os._exit` 的路徑也不會(這點是讀碼得知,沒有另外量)。SIGKILL 是外層逾時收程序群組的常用手段,所以這不是罕見情況。

每份複本和原索引一樣大,本 repo 的工作樹索引是 5,125,598 位元組。每被中止一次就多一份,只能等系統清暫存區。

主程式已有同類殘骸的清法:`_lint_new_clean_stale` 會刪掉超過一天、屬於自己的 `lumos-lint-*.sarif`,註解寫的理由就是 SIGKILL、SIGHUP 時收尾不執行。新的 `lumos-idx-` 前綴沒有接上任何清掃。建議比照它,清掉超過一天、自己擁有的 `lumos-idx-*`。

### 2. 檔案時間全變時,每次跟工作目錄比差異都重讀全部內容,結果永遠不落盤

severity: minor

blocking: 否

引句:「git 拿不到鎖就只在記憶體裡重看,結果跟平常一樣、什麼檔都不寫。」

依據: repro: 做一個 4000 檔、共 400MB 的 repo,先 `git status` 讓索引是新的,再把所有檔的修改時間改掉,用被審版的 `_lens_git(repo,"diff","--name-only","HEAD")` 各跑三次。
```
fresh 0 rc 0 n 0 0.11s
fresh 1 rc 0 n 0 0.07s
fresh 2 rc 0 n 0 0.07s
stale 0 rc 0 n 0 1.55s
stale 1 rc 0 n 0 1.16s
stale 2 rc 0 n 0 1.31s
--- user-like git (refresh writes index)
real 3.97
real 0.03
real 0.05
```

下面三個對照組數字是同一 repo 用一般 git 量的:第一次重看並寫回索引,之後 0.03 到 0.05 秒。

改後,複本被 `index.lock` 鎖住,入口又關了自動刷新。整個資料夾被複製、還原快取之後,每一次單一版本或無版本的 `git diff` 都重付一次全量重讀,同一行程內也一樣,直到使用者自己跑一次會寫索引的 git 指令。

時間大致隨內容量成長。外推到數 GB 的專案,單次會逼近 `_lens_git` 預設的 20 秒逾時;這是外推,我沒有量到逾時。本 repo 的 `lumos doctor` 追蹤裡,多數 diff 是兩版本比對,不受影響,所以放大倍數有限。

這是「不寫使用者索引」的直接代價。若不改行為,建議在 `_git_diff_env` 的說明或圖譜裡寫明,並附回頭看的條件。

### 圖譜固定席與 pitfalls 逐條判定(只從資源角度)

- **`pitfalls-code-loop`、`bound-tests-gate`、`code-loop守衛main-direct盲區`**:不影響。這次只讓分級、差異呼叫多帶一個環境,沒有改判定邏輯或時間預算的數值。
- **`guard-kill`**:兩條合約(回傳碼優先序、`--json` 只印一行)不受資源面改動影響。`_kill_run` 只換了環境來源,程序收拾照舊。
- **`lumos-cli-lifecycle`、`lumos-cli-read`**:`re-inject` 與 `search` 的合約沒被這份 diff 碰到。
- **`測試假綠形態`、`測試執行器`**:我這一包只有程式,沒看測試檔,不下判定。
- **其餘只列名的節點**:沒有逐篇讀,不下判定。
- **暫存與程序收拾**:`_spec_freeze_build` 拿掉了暫存索引夾,改用 `ls-tree` 加 `mktree`,少了一個會留下的暫存夾,每層只做線性掃描。新加的 `index.lock` 開檔用 `with` 關閉,pitfalls 指的那個開檔沒有問題。
- **記憶體與快取鍵**:索引是用 `shutil.copy2` 複製,不整份讀進記憶體。快取鍵含路徑、時間、大小、inode,索引沒變就不會重複複製。
- **其他 ruff 風格提醒**:不屬於本鏡頭。
- **未量的項**:`_git_diff_env` 裡的 `rev-parse` 固定用 20 秒逾時,沒有算進呼叫端的截止時間。我造不出它實際卡住的場景,所以不列為發現。

實驗用的程式副本和實驗資料夾(`/tmp/lumos-seat-work/code-git入口環境/資源-sonnet/r`)已刪。這一席沒有安全類的私下細節。
