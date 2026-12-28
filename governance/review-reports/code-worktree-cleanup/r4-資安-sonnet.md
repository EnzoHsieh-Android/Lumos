severity: minor

### F1 行內放行只檢查被回報的那一行,指令一換行,寫著 git 的真整批清理也放行
severity: minor
blocking: 否
引句:「if not mark or _wtc_re.search(r"(?i)(?<![a-z])git(?![a-z])", code[:mark.start()]):」
依據: repro: `cd /Users/enzo/orca/workspaces/lumos-toolchain/safe-worktree-cleanup && PYTHONDONTWRITEBYTECODE=1 python3.14 -I -c 'import ast,re;s=open("scripts/lumos_tests/test_worktree_cleanup.py",encoding="utf-8").read();n={"_wtc_ast":ast,"_wtc_re":re};exec(s[s.index("_WTC_OK = {"):s.index("def _wtc_files")],n);f=n["_wtc_scan_py"];print(f("run([  # wtclean-ok: 欄位名稱清單\n    \"git\", \"-C\", r, \"worktree\", \"prune\"])\n"));print(f("cmd = [  # wtclean-ok: 工單類型清單\n    \"git\", \"gc\"]\n"))'`
```
[]
[]
```
- 誰、從哪、送什麼:照常操作的 AI 改產品程式,清單分行寫。守衛回報的行號是開頭那行的 `[`,提示要求在那一行尾端寫理由。
- 拿到什麼:那一行沒有 `git` 字樣,整段放行。下一行明寫 `"git"` 的 prune 或 gc 照樣過。
- 這和筆記寫的「那一行看得到 git 這個字的,寫了也不放行」有落差。要走到這裡得先手寫一句放行理由,所以列 minor。
- 這個放行機制是這次修補新加的。

### F2 「看得到 git」認不出 `$GitExe`、`runGit` 這類駝峰寫法,行內放行生效
severity: minor
blocking: 否
引句:「"""拿掉在那一行尾端寫明「不是 git 指令」加理由的;那一行(說明之前)看得到 git 這個字的不准這樣放行。"""」
依據: repro: 同 F1 的載入方式,執行 `print(f("runGit([\"gc\"])  # wtclean-ok: 只清物件\n"));print(n["_wtc_scan_text"]("& $GitExe maintenance run # wtclean-ok: 只是印出\n"))`
```
[]
[]
```
- `(?i)` 讓前後的 `[a-z]` 也不分大小寫,`GitExe`、`runGit` 都不算看得到 git。
- 考題裡的紅例 `& $GitExe maintenance run`,尾端加一句理由就放行。
- 這是修補新開的口。

### F3 git 用完整路徑或 `git.exe` 寫在清單裡時,gc 與 maintenance 抓不到(與這次修補無關)
severity: minor
blocking: 否
引句:「i = words.index("git") + 1 if "git" in words else 0」
依據: repro: 同 F1 的載入方式,執行 `print(f("subprocess.run([\"/usr/bin/git\", \"-C\", r, \"gc\"])\n"));print(f("subprocess.run([\"git.exe\", \"gc\"])\n"))`
```
[]
[]
```
- 清單裡沒有剛好等於 `"git"` 的元素時,從第 0 個開始判。第 0 個是路徑字串,既不是 gc 也不是選項,直接回空字串。
- 照常寫 `["/usr/bin/git", "gc"]` 就走過守衛。worktree 子指令不受影響。

### 證據判讀
誤報: Ef699fedc6d8b 理由:併發(鎖)類檢核在本 repo 判範圍外。

### 逐類清單
- **①提示注入:已看,無。** 鎖的理由只用來做字首與時間比對,不進派工詞或掛鉤附加段。帳本與筆記裡沒看到會被當指令的外來文字。
- **②讀寫與執行越界:已看,沒有可利用的路徑。** 以下是讀凍結材料裡的程式判讀,沒有另做擺放實驗:
  - 暫存區的 `wt` 是捷徑或假 `.git` 檔、指到使用者的 repo 時,查鎖用的是暫存區那條路徑。它不在登記裡就回 `"?"`,不動。
  - 暫存資料夾本身是捷徑時,`rmtree` 不會跟過去刪。
  - 只解除登記路徑等於自己那棵,或鎖理由是 lumos、超過一天且資料夾不在的那幾筆。
  - 帳本與筆記沒看到密鑰或信箱。
- **③非刻意、一步繞過守衛:見 F1、F2、F3。**
- **測試是否碰真的 repo 或設定:已看,無。** `scripts/test_lumos.py` 進入點會拿掉 `GIT_DIR` 那組變數。新測試寫入的 git 操作都在自建的臨時 repo。對真 repo 只跑唯讀的 `git ls-files`。本席沒有實跑那幾支測試。

臨時目錄 `/tmp/lumos-seat-work/code-worktree-cleanup/資安-sonnet` 已刪除,repo 沒有改動。
