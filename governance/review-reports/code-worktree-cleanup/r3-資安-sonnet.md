severity: clean

本輪沒有發現可利用的洞,也沒有要擋下的項目。

**證據包判讀**

誤報: Ef699fedc6d8b 理由:併發(鎖)類檢核,本 repo 判範圍外;暫存樹那段讀的是 git 登記資料夾的 `locked` 檔,不是程序之間的併發鎖。

**實跑過的(在自己目錄的複本上,HEAD=c0ff3002)**

- `t_wtclean_sweep_asks_the_right_repo` 10 過 0 紅,`t_wtclean_guard_cases` 7 過,`t_wtclean_old_git_still_works` 11 過。
- 修補的退路守得住:把 `_isolated_worktree_unregister` 裡「解鎖後再移除」那兩行的 `unset=unset` 拿掉,`…asks_the_right_repo` 紅 2 條(登記還在)。
- 原文守衛收窄後,以下平常寫法仍然抓得到:
  - `_lens_git(root, "gc")`
  - `_lens_git(root, "worktree", "prune")`
  - `_testmap_git(root, ["gc"])`
  - `run([git, "worktree", "prune"])`
  - `"$GIT" -C "$r" gc`
- 抓不到的有 `_testmap_git(root, ["maintenance", "register"])`、`"${X:-git}" gc`、`"$(command -v git)" gc`。第一個只是登記排程,不會當場清登記;後兩種我搜過 repo 的 shell 與流程檔,沒看到這種呼叫 git 的慣例。三者都不列發現。

**只靠讀碼判斷的(沒有另外做實驗)**

- **測試會不會碰到真的 repo 或設定**:新測試的 repo 都建在暫存區;測試執行器進場時清掉 `GIT_DIR` 那組變數,並換掉 `HOME`。掛鉤案例設的 `GIT_DIR` 指向臨時 repo,跑完還原。假 git 只放在臨時資料夾,`PATH` 用完還原。
- **暫存區內容能不能引到使用者的別的登記**:
  - `lumos-*` 資料夾或裡面的 `wt` 若是捷徑,登記裡記的是實際路徑,和捷徑路徑對不上,查鎖得到 `?`,於是跳過不動。
  - `wt/.git` 指向別的 repo、但那個 repo 沒有登記這條路徑時,同樣跳過。
  - 沒有 `.git` 的資料夾走 `rmtree`,它不會跟著捷徑刪出去。
- **卵石以外的文字**:技能檔新增的救回步驟和新筆記裡,沒看到會誤導 AI 做破壞動作的指令;patch 裡沒看到密鑰或信箱。

**沒做的**

- 沒用那份真的 git 2.17.1 重跑。
- 沒跑整 repo 掃描那支(`t_wtclean_guard_repo_is_clean`)。
- `lumos evidence clone` 從非 git 目錄下指令會被擋,改用 `git clone` 開複本。

自己那層暫存目錄已刪,沒有改到原 repo。
