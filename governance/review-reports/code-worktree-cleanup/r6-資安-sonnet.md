severity: minor

複看結果:沒有可直接利用的洞。修補讓原文守衛少抓一種「整串字串再切開」的寫法,列為 F1。

### F1 守衛略過「不含 git 字樣的整串字串」,修補前抓得到的 `"worktree prune"` 寫法現在放行
severity: minor
blocking: 否
依據: repro: 用 `python3.14` 載入 `scripts/lumos_tests/test_worktree_cleanup.py` 裡從 `_WTC_BAD =` 到 `def _wtc_files` 的段落,對下列原文跑 `_wtc_scan_py`
```
'run(["git","-C",r,"worktree","prune"])' [(1, 'worktree prune'), (1, 'worktree prune')]
'git(r, "worktree prune")' []
'_lens_git(r, *"worktree prune".split())' []
```
引句:「return []      # 一整句話裡沒提到 git、也沒有看不出來的部分:是寫給人看的句子」
- **攻擊路徑**:
  - 誰:照常操作的 AI。
  - 從哪:在產品 Python 裡新寫或使用一支「收一個字串、自己切開」的 git 包裝,或直接寫 `.split()`。
  - 送什麼:`"worktree prune"`。
  - 拿到什麼:原文守衛放行,之後對使用者的專案下整批清理沒有紅燈。
- **原因**:帶空白的字串在呼叫參數裡被換成 `$X`。單獨看那個字串時,它沒有 `git` 也沒有 `$X`,所以直接略過。
- **與修補的關係**:修補差異裡,舊版 `_WTC_TEXT` 的第一段 `\bworktree\s+prune\b` 不要求 `git`,套在每個字串上。這個漏抓是這次改寫帶出來的(此點依讀 r6-repair.patch 判定,沒有實跑舊版)。
- **為何只列 minor**:`_lens_git` 這類現有包裝是一個參數一個字,照現有寫法會被抓到(第一行輸出)。要走到漏抓,得另外用字串切開的寫法。
- **同類**:`cmd=[..., "worktree"]` 之後 `cmd.append("prune")` 也放行。這一種我歸在已寫明的「拼字串組出來」限制,不另列。

### 已看、沒有發現
- **清殘骸順著暫存區的 `.git` 檔走到別的 repo**:在自建小專案放三種殘骸跑 `_isolated_worktree_sweep`,使用者的登記與工作樹都原封不動,三個暫存資料夾也都保留。
  - `.git` 檔指向使用者某棵工作樹的登記資料夾。
  - `.git` 檔指向使用者的主 `.git`。
  - `wt` 是指向使用者工作樹的捷徑。
  - 三種都因為登記裡記的路徑對不上暫存路徑,查到 `"?"` 而跳過。
- **測試會不會碰到真的 repo 或設定**:`scripts/test_lumos.py` 的 `main()` 一進來就拿掉 `GIT_DIR`、`GIT_WORK_TREE`、`GIT_INDEX_FILE` 那組變數。新測試的 `git config`、掛鉤、濾鏡都寫在自建臨時 repo 裡。強殺只殺它自己開的程序群組。
- **提示注入、密鑰與信箱**:已看,無。
- **主程式那句訊息、技能檔的救回步驟**:沒看到能被利用的地方。救回步驟我只讀過,沒有實跑。

### 證據包判讀
誤報: Ef699fedc6d8b 理由:那一行是讀 git 登記資料夾的 `locked` 檔,不是併發鎖;併發類在本 repo 也屬範圍外。

我自己的臨時目錄 `/tmp/lumos-seat-work/code-worktree-cleanup/資安-sonnet` 已刪除。
