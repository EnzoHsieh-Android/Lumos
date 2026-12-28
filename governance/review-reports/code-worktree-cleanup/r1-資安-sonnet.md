severity: minor

兩條發現都是縱深防禦等級,沒有找到能讓陌生專案帶進來的內容刪到使用者別的資料夾、或多執行對方程式的路徑。

### F1 從 git 掛鉤裡跑時,清殘骸認不出別的 repo 的鎖,會刪掉使用者上鎖要留的暫存樹

severity: minor
blocking: 否
引句:「owner = _isolated_worktree_common(wt) if os.path.isdir(wt) else None」
依據: repro: `python3.14 t.py`。腳本自建 repo A、B,B 在暫存區開一棵 `lumos-kill-x/wt`,用理由 `keep for me` 上鎖,放一個沒提交的檔並把資料夾改成兩天前,再呼叫 `_isolated_worktree_sweep(A, "lumos-kill-")`。三種情況只差有沒有 `GIT_DIR=A/.git`、B 在不在原位。腳本在席位臨時目錄,已清掉。

```
no_GIT_DIR user-locked tree file survives: True
GIT_DIR_of_A user-locked tree file survives: False
B_unmounted user-locked tree file survives: False
```

- **位置**:`scripts/lumos:36326` 起的 `_isolated_worktree_sweep`。
- **攻擊路徑**:
  - 誰:使用者本人,或照常操作的 AI。
  - 從哪:在附加工作樹裡 `git push`,推送前掛鉤裡的 lumos(`lint-new`、C# 綁定測試閘)會走到清殘骸。git 在這種掛鉤裡帶著 `GIT_DIR`。
  - 送什麼:暫存區裡有 repo B 一棵超過一天、使用者自己改鎖起來要留的暫存樹,而且沒有 `.lumos-keep`。
  - 拿到什麼:「使用者自己上鎖的不收」這道守衛被走過,樹和裡面沒提交的檔被刪。
- **原因**:`git -C wt rev-parse --git-common-dir` 在有 `GIT_DIR` 時回的是 A,不是 wt 所屬的 B。`locks.get(wt)` 查不到就回 `None`,被當成「沒上鎖」照收。
- **同一根因的另一條路**:B 暫時不在原位(第三列)時 `owner` 是 `None`,直接 `rmtree`,鎖根本沒讀到。
- **程式自己的說法不成立**:`_isolated_worktree_locks` 寫「讀不懂的那一筆跳過,也就不會去動它」,在清殘骸這條路是反的,查不到就收。
- **為何列 minor**:改版前同樣會 `rmtree` 整個資料夾,不是這次退步。前提也窄:要使用者手動改鎖暫存區裡的樹。
- **修法方向**:清殘骸裡問 wt 屬於哪個 repo 時用 `_git_foreign_env()`(既有函式)。wt 有 `.git` 檔但問不到、或查不到它那一筆登記時,跳過不收。

### F2 原文守衛在 git 執行檔放變數時,整串指令看不出來

severity: minor
blocking: 否
引句:「return _wtc_judge(w, own) if w[0] == "git" else ""」
依據: repro: 把 patch 裡守衛那一段原文載入,餵三種寫法給 `_wtc_scan_py`。

```
subprocess.run([git, "-C", r, "worktree", "prune"]) -> []
subprocess.run([shutil.which("git"), "worktree", "prune"]) -> []
subprocess.run(["git", "-C", r, "worktree", "prune"]) -> [(1, 'git worktree prune')]
```

- **位置**:`scripts/lumos_tests/test_worktree_cleanup.py:479`。
- **攻擊路徑**:
  - 誰:照常寫程式的 AI。
  - 從哪:新增一個開或收暫存樹的入口。
  - 送什麼:`[git, ...]` 或 `[shutil.which("git"), ...]`。
  - 拿到什麼:整批清理進得了 repo,守衛照綠。新入口也不在行為測試裡。
- **和已寫明的限制不同**:筆記只說「子指令」用變數或拼字串時看不出來。這裡子指令是字面的 `"prune"`,看不出來的是第一個元素。
- **為何列 minor**:`scripts/lumos`、`scripts/hooks`、`governance`、`mods` 裡我沒搜到這種寫法。
- **修法方向**:清單裡出現字面 `"worktree"` 就照判,不要求 `w[0] == "git"`。改完要確認考題裡的正確寫法不誤報。

### 工具鏈三類

- **①提示注入**:已看,無。新增的鎖理由是固定字串加時間。技能檔新增的救援步驟沒有把外來文字帶進指令。
- **②讀寫與執行越界**:已看,無可利用的洞。
  - `_isolated_worktree_forget` 只對「路徑不存在」的登記下移除。惡意專案偽造 `gitdir` 與 `locked`,依讀碼與 git 行為判斷,只會刪它自己 repo 裡的登記。這一點我沒有另外做惡意樣本實驗。
  - `lexists` 會跟過中間的捷徑,目標存在就不動。
  - 清殘骸新增的 `rev-parse` 與帶兩個 `-f` 的移除不跑對方的掛鉤。
  - 開樹時的掛鉤與濾鏡行為和改版前相同。
  - 沒有新的密鑰、信箱或下載來源。
- **③非刻意繞過**:F1、F2。

### 證據包判讀

誤報: Ecf8ba2b6cebf 理由:`scripts/lumos:36239` 一帶屬併發類,本 repo 判範圍外、不審。

依鏡頭的嚴重度錨,本席沒有需要擋下的發現。
