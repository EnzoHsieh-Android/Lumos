severity: major

### F1 git 2.10–2.19 上,每次正常跑完都會留下一筆上了鎖、永遠收不掉的工作樹登記
severity: major
blocking: 是
引句:「_isolated_worktree_git_quiet(where, "remove", "-f", "-f", real)」
依據: repro: 從 kernel.org 抓 git-2.17.1.tar.gz(sha256 與 sha256sums.asc 一致)編出 `git`,把它放到 PATH 最前面(`GIT_EXEC_PATH` 指到編譯目錄)。建一個小專案,連跑三次 `with _isolated_worktree(r)`,再以使用者身分跑 `git worktree prune --expire=now` 和 `git gc --prune=now`。
```
git version 2.17.1
run 0 ok True 
run 1 ok True 
run 2 ok True 
['wt', 'wt1', 'wt2']
after user prune+gc: ['wt', 'wt1', 'wt2']
--- 同一支腳本、同一個 git 2.17.1,換成改版前(4dbaab915)的 scripts/lumos
base leftovers: []
```
- **原因**:開樹一定上鎖,舊版走「先開再 `worktree lock`」(lock 2.10 起就有),收尾卻只靠 `remove -f -f`。
  - 2.17–2.19 的 `remove_worktree` 只要鎖著就直接 `die`,給幾個 `-f` 都一樣(讀過 2.17.1、2.18.0、2.19.0 的原始碼;2.20.0 起才有 `force < 2`)。
  - 2.10–2.16 根本沒有 `worktree remove` 子指令。
- **失敗被吞掉**:`_quiet` 不看結果。接著資料夾被刪,`_isolated_worktree_forget` 用的是同一個指令,也失敗。
- **後果**:`git worktree prune` 和 gc 永遠不清上鎖的登記。每跑一次 `guard kill`、`fix-check`、整專案 `lint-new`,`.git/worktrees/` 就多一筆,只能逐筆手動 `git worktree unlock` 之後再清。強殺殘骸在這些版本上也一樣收不掉。
- **影響面**:Ubuntu 18.04 內建的就是 2.17.1。這超出已寫明的限制(那條只講「兩步之間被強殺」),改版前收得掉。
- **測試沒擋住**:`t_wtclean_old_git_still_works` 的假 git 只拒絕 `--reason`,`remove -f -f` 照樣交給 2.54,所以是假綠。
- **修的方向**:收自己的樹時先 `worktree unlock` 再移除;沒有 `remove` 的版本另外處理。

### F2 `--keep-worktree` 的現場看完照指示刪掉資料夾後,登記不再被收掉
severity: minor
blocking: 否
引句:「_isolated_worktree_git_quiet(where, "unlock", wt.path)」
依據: repro: `with _isolated_worktree(r, keep=True, on_keep=kept.append)` → `shutil.rmtree(os.path.dirname(kept[0]))` → `with _isolated_worktree(r, sweep_repo=r)`,然後列 `r/.git/worktrees`(git 2.54)。
```
kn leftovers: ['wt']     # 改版後
kb leftovers: []         # 改版前 4dbaab915
```
- **原因**:保留的現場解了鎖,理由也跟著沒了,`_isolated_worktree_forget` 認不出它。改版前,下一次任何收尾的整批清理會把它收掉。
- **照指示做就會中**:`.lumos-keep` 檔裡寫的是「看完自己刪這個資料夾」。
- **後果**:每用一次就在 `git worktree list` 多一筆 prunable,要等 git 自己約三個月後回收。
- **不在已知限制內**:限制那條講的是「改版前留下的舊登記」。
- **修的方向**:保留標記的文字和 `on_keep` 的訊息改成教人用 `git worktree remove --force <路徑>`。

### 證據判讀
誤報: Ecf8ba2b6cebf 理由:`scripts/lumos:36239` 是開樹上鎖的說明文字,不是缺鎖保護的共享狀態,併發類在本 repo 也判範圍外。

### 固定席筆記逐條
- **guard-kill 兩條合約**(rc 優先序、`--json` 單行):不破壞。收尾的 git 輸出都被擷取,判定與 rc 路徑沒動。`--keep-worktree` 的收尾影響見 F2。
- **lumos-cli-lifecycle(re-inject)、lumos-cli-read(search 排除 superseded)**:diff 沒碰到,不破壞。
- **bound-tests-gate**:判擋邏輯沒動。它只用到清殘骸那支,在 2.10–2.19 上清完會留下上鎖登記(同 F1)。
- **測試假綠形態**(要有前置斷言證明現場成立):舊 git 那支測試的現場沒有成立,見 F1。
- **pitfalls-code-loop、測試執行器、loop-convergence-recording,以及只列名的其他節點**:本 diff 沒改到它們描述的行為;只列名的節點我沒有逐篇打開。

### 其他資源面向
- **逾時與中斷**:開樹途中被中斷會走 `finally` 收掉自己那一筆;在新版 git 上沒看到比改版前多漏的情形。
- **時間與記憶體**:`forget` 每次只讀登記資料夾裡的小檔,沒有二次方或整檔讀大檔的問題。
- **永久殘骸**:除 F1、F2 外,只剩已寫明的限制,以及使用者自己改鎖的樹(刻意不收)。
- **沒跑的**:repo 的測試一支都沒跑,結論來自上面的小專案實驗和 git 原始碼。實驗用的暫存資料夾已刪掉。

最高等級:major
