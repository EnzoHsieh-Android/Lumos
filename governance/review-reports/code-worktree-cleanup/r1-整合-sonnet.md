severity: major

以下 F1–F6 都實際重現過。救回步驟在「分支上」和「沒掛分支、有自己的提交」兩種情況，照著做可以救回來。第三種情況見 F2。

### F1 原文守衛沒掃 `slim/`、`get.sh`、`install.sh`，在那裡加整批清理，測試照綠
severity: major
blocking: 是
引句:「for d in ("scripts", "governance", "mods", ".github"):」
依據: repro: 在 `evidence clone --at e82455ad` 的複本裡,往 `slim/update_cmd.py`、`slim/uninstall.sh`、`get.sh` 各加一行 `git worktree prune`,再跑 `python3.14 scripts/test_lumos.py -k t_wtclean_guard_repo_is_clean`
```
  ✓ ★前置★ 掃到主程式、獨立腳本、掛鉤、流程檔
  ✓ 沒有任何一處對使用者的專案下整批清理(…)
2 passed, 0 failed
 M get.sh
 M slim/uninstall.sh
 M slim/update_cmd.py
```
- `slim/`（安裝、更新、移除腳本與 `slim/hooks/`）是發給使用者、在使用者專案裡跑的東西，根目錄的 `get.sh`、`install.sh` 也是。
- 測試名與 `Systems/暫存工作樹收尾` 都說「整個 repo」「產品程式、掛鉤、shell」有掃，實際沒掃到這些。
- 完成條件「有測試擋住以後再有人下整批清理」在這幾處不成立。現況這幾支檔沒有違規寫法。

### F2 原本停在「某分支已有的提交」且沒掛分支時，照救回步驟做完停在錯的提交，第 4 步找不到東西
severity: minor
blocking: 否
引句:「4. 撈沒掛分支的提交與加入過的內容:`git fsck --lost-found`。原本沒掛分支的,從列出的 dangling commit 挑出自己的」
依據: repro: 自建 repo,讓 `rel` 指著舊提交、main 再前進一筆;`worktree add --detach w rel` 後改 `a.txt`;移走資料夾、`git worktree prune`、移回,照步驟 1–4 做
```
"…/old/w"    b7b9a7e (detached HEAD)      <- main 最新,不是原本的 rel
## HEAD (no branch)
 M a.txt
 D n.txt                                  <- main 後來才有的檔,顯示成「被刪」
fsck:                                     <- 沒有任何 dangling commit
```
- 「看某一版」常用的 `--detach` 多半停在有 ref 指著的提交上。
- 這種情況 `--detach` 借來的登記指向主工作區目前的 HEAD，fsck 又列不出東西，文件沒說下一步。
- 應補一句：知道原本停在哪就直接寫 `git worktree add --no-checkout --detach <暫時路徑> <原提交>`。

### F3 在附加工作樹的掛鉤裡跑時，別的 repo 裡使用者改鎖起來的暫存樹仍會被刪掉資料夾
severity: minor
blocking: 否
引句:「owner = _isolated_worktree_common(wt) if os.path.isdir(wt) else None」
依據: repro: 用 `python3.14 -c` 載入 `scripts/lumos`。repo B 在暫存區建 `lumos-lintproj-keepme/wt`,改鎖「我要留著看」,資料夾時間改成三天前;對 repo A 呼叫 `_isolated_worktree_sweep`,分別不設與設 `GIT_DIR=<A 附加工作樹的 git 資料夾>`
```
plain 資料夾還在: True
hook  資料夾還在: False
B: …/tmp/lumos-lintproj-keepme/wt 7193590 (detached HEAD) locked
```
- `main()` 依設計不清 `GIT_DIR`，git 在附加工作樹跑掛鉤時會設它。
- 這時 `rev-parse --git-common-dir` 回的是掛鉤所在的 repo，查鎖得到 None，保護失效，資料夾整個刪掉。B 的登記留著。
- 同一情況下，別的 repo 的自家殘骸只刪掉資料夾，上鎖的登記要等 B 自己下次收樹才會清。
- 改版前同樣會刪資料夾，所以不是退步，是這次新宣稱的保護有洞。問鎖時應拿掉 git 的那組環境變數。

### F4 git 訊息有翻譯的機器上，舊版 lumos 建到一半被殺的殘骸永遠不收
severity: minor
blocking: 否
引句:「if lock is not None and lock != "initializing" and not lock.startswith(_ISOLATED_WT_OWNER + " "):」
依據: repro: 暫存區放兩個三天前的 `lumos-lintproj-*/wt`,鎖的理由分別是 `initializing` 與 `初始化中`,跑 `_isolated_worktree_sweep` 後再 `git worktree prune --expire=now`
```
['lumos-lintproj-zh']
…/tmpH/lumos-lintproj-zh/wt e891474 (detached HEAD) locked
```
- 查 git 原始碼：v2.54.0 的 `builtin/worktree.c` 寫的是 `_("initializing")`，`po/zh_TW.po` 譯成「正在初始化」（v2.32.0 不翻譯）。我手工造的鎖字串是「初始化中」，走的是同一個分支。
- 改版前開樹不帶理由，所以升級前被強殺的殘骸就是這種鎖。改版前清殘骸至少會刪掉資料夾，現在資料夾和登記都永久留著。
- 本機的 Apple git 沒有翻譯檔。真機上帶翻譯的 git 沒有實測。

### F5 git 沒有 `worktree remove`（2.17 以前）時，每跑一次就多留一筆上鎖、永遠清不掉的登記
severity: minor
blocking: 否
引句:「_isolated_worktree_git_quiet(where, "remove", "-f", "-f", real)」
依據: repro: PATH 前放一個假 git(`worktree remove` 與 `worktree add --lock --reason` 回 129),開收兩次後 `git worktree prune --expire=now`
```
worktree …/T/lumos-wt-5re95e7s/wt
locked lumos-temp 1798403254 (…)
worktree …/T/lumos-wt-sqdj2kvp/wt
locked lumos-temp 1798403254 (…)
```
- 程式註解寫上鎖退路支援到 2.10，但 2.10–2.16 沒有 `remove` 子指令（依我對 git 版本的記憶，未查原始碼 ⚠）。
- 改版前靠 `prune` 收掉。現在登記上了鎖，使用者自己的 gc 也清不掉，每次執行累積一筆。
- 這超出已寫明的限制（那一條只講兩步之間被強殺）。

### F6 有些筆記仍描述舊的整批清理
severity: minor
blocking: 否
引句:「WHY:共用的隔離工作樹在建樹途中被打斷時照樣收一次,只解除自己那一筆登記、不下整批清理」
依據: file: `docs/lumos-toolchain-knowledge/Projects/CSharp檢查閘真的擋_計劃.md:96`
- 同一篇的回退節這次改了，第 96 行仍寫「多跑一次 `git worktree remove -f -f <樹>` 與 prune」。
- `Projects/代碼審修正關卡第0步_計劃.md:101` 與 `:129` 仍寫收尾是 `remove --force`、刪資料夾、`worktree prune`。
- `Projects/代碼審修正關卡_計劃.md:140` 同樣這樣寫。
- 這些是歷史設計段落，不會直接教人操作。照著重寫程式的話，原文守衛會紅。

### 查過、沒有問題的部分
- **呼叫端**：`fix-check`、`guard kill`（含 `_KillTrees`）、整專案 `lint-new`，以及 `xctest`、C# 合約閘、平行 `choice-kill` 三個只清殘骸的入口，跟新的前提與回傳相容。
- **保留的現場**：`--keep-worktree` 留下的樹已解鎖，技能檔與 `guard-kill` 裡教的 `remove --force` 仍然可用。
- **放行清單改名**：函式改名後守衛會紅，不會默默放行。
- **救回步驟位置**：`INDEX.md` 有入口；技能目錄是連到本 repo 的 symlink，別的專案看得到（以本機安裝為準）。

### 固定席筆記
- **`guard-kill`**：兩條合約（回傳碼優先序、`--json` 一行）不受影響，新增的 git 呼叫輸出都被收走。
- **`lumos-cli-lifecycle`**：re-inject 沒被碰到。`main()` 不清 `GIT_DIR` 的既定範圍，是 F3 的成因。
- **`bound-tests-gate`**：合約閘的清殘骸改走只解除自家登記，不影響判定。
- **`lumos-cli-read`**：`search` 行為沒被碰到。
- **`測試假綠形態`**：新測試有前置斷言，沒有破壞該合約。
- **其餘只列名的節點**：這次改動沒碰到它們描述的路徑，只核對到這個程度，沒逐篇打開。

### 證據判讀
誤報: Ecf8ba2b6cebf 理由:`scripts/lumos:36239` 是 `_isolated_worktree_add` 的說明文字,不是共享狀態的讀寫。

清理：我只刪了 `/tmp/lumos-seat-work/code-worktree-cleanup/整合-sonnet`；repo 的 `git status` 仍只有開工時那三項未追蹤檔。另外我用 `curl` 讀了 git 官方 repo 的公開原始碼（F4），沒有送出任何專案內容。

總結：最高等級 major，只有 F1 擋。
