severity: minor

### F1 測試檔那道守衛,執行檔寫完整路徑或 git.exe 仍然抓不到(這次修補只補了產品碼那一支)
severity: minor
blocking: 否
引句:「why = _wtc_judge(w, True) if w[:1] == ["git"] else ""」
依據: repro: `python3.14 -I probe.py`(用 `exec` 載入 `scripts/lumos_tests/test_worktree_cleanup.py`,逐串呼叫 `_wtc_scan_test`)
```
test 'sp.run(["git", "gc"])' [(1, 'git gc')]
test 'sp.run(["/usr/bin/git", "gc"])' []
test 'sp.run(["git.exe", "gc"])' []
test 'sp.run(["/usr/bin/git", "worktree", "prune"])' []
```
- 位置:`scripts/lumos_tests/test_worktree_cleanup.py:663`。
- 原因:修補把路徑正規化放在 `_wtc_judge` 裡,但 `_wtc_scan_test` 先用還沒正規化的 `w[:1] == ["git"]` 當入口,這兩種寫法根本進不到 `_wtc_judge`。
- 攻擊路徑:
  - 誰:照常寫測試的 AI。
  - 從哪:在測試分檔新增一個沒指名在哪跑的呼叫。
  - 送什麼:`["/usr/bin/git","gc"]` 或 `["git.exe","worktree","prune"]`。
  - 拿到什麼:守衛照綠,測試執行時對真的 repo 下整批清理。
- 測試裡寫完整路徑很少見,所以列 minor。

### F2 流程檔的摺疊區塊把 git 指令拆兩行時,回收指令這次修補後抓不到了
severity: minor
blocking: 否
引句:「# 逐行看(空白不含換行):上一行結尾的變數不能配到下一行開頭的字。」
依據: repro: 同一支 `probe.py` 呼叫 `_wtc_scan_text`;舊樣式用 `\s` 另外比一次。
```
text 'run: >\n  git -C x\n  gc\n' []
text 'run: >-\n  git worktree\n  prune\n' [(2, 'worktree prune')]
old-style \s: True
```
- 位置:`scripts/lumos_tests/test_worktree_cleanup.py:521`。舊樣式那一行輸出是用簡化版的舊樣式比的,修補差異裡舊的 `_WTC_TEXT` 確實用 `\s+`。
- 原因:YAML 的 `run: >` 會把多行接成一條指令,掃描端只接行尾反斜線與反引號。`worktree prune` 那一支仍用 `\s+`,所以只漏 `gc` 與 `maintenance`。
- 攻擊路徑:
  - 誰:照常改流程檔的人或 AI。
  - 從哪:`.github/workflows/*.yml` 的摺疊區塊。
  - 送什麼:`git -C x` 與 `gc` 分在兩行。
  - 拿到什麼:原文守衛照綠。
- CI 機器上沒有使用者的工作區,本 repo 的流程檔目前也沒有因此出紅或漏掉的實例,屬縱深防禦。

### 證據包判讀
誤報: Ef699fedc6d8b 理由:併發(鎖)類檢核在本 repo 判範圍外,那一段是讀 git 登記資料夾的 `locked` 檔。

秘密掃描那筆是「部分沒檢查」(1 支太大或讀不到的檔、2 筆合併提交)。我只看了凍結 patch,裡面沒有看到密鑰或信箱,沒有另外補掃。

### 逐類清單
- **①提示注入**:已看,無。這次新增的外來文字只有鎖理由,它只拿來比對前綴與時間,不進派工詞或 hook 附加段。
- **②讀寫與執行越界**:清殘骸那條路做了實驗,把三種東西擺進自設的暫存區:
  - `wt` 是指向使用者工作區的捷徑。
  - 符合前綴的資料夾本身是指向使用者資料夾的捷徑。
  - `wt/.git` 抄自使用者工作區的 `.git`。

  跑 `_isolated_worktree_sweep` 之後的輸出如下,使用者的工作區與資料夾都沒動:
  ```
  userwt True 0 precious True ['lumos-kill-a', 'lumos-kill-b', 'lumos-kill-c']
  ```
  解除登記只認「這次自己開的路徑」或「lumos 理由且超過一天」,而且資料夾不在,讀碼沒有看到能引到使用者登記的路。刻意偽造 git 登記與同機其他使用者不在範圍內。
- **③一步就能繞過的守衛**:見 F1、F2。修補宣稱要堵的行內放行已整段拿掉;產品 Python 的完整路徑與 `git.exe` 已能抓到。
- **測試執行時的外部影響**:`scripts/test_lumos.py` 進入點會清掉 `GIT_DIR` 這組變數,新測試改的 `TMPDIR`、`PATH`、`GIT_DIR` 都有還原,假專案與強殺的程序群組都是自己建的。讀碼沒有看到會寫到真 repo 或真 git 設定的路。
- **python-idioms R15/R16/R18**:已看,無。新增的 git 呼叫都用參數清單,沒有 shell 插值,沒有記錄秘密。

這一輪我沒有跑測試套件。實驗目錄 `/tmp/lumos-seat-work/code-worktree-cleanup/資安-sonnet` 已刪除,受審 repo 沒有改動。
