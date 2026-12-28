severity: major

兩條發現。先說我查過、沒問題的部分:
- 共用 git 資料夾的取法和 `_events_main_trusted` 的重構,讀過沒看出行為改變。
- 技能檔新增的「掛回來」救法,我用本機 git 2.54 照做一次(有分支和沒掛分支各一),接得回去。
- `t_wtclean_guard_cases` 單支跑過,5 passed。其他測試沒跑。

### F1 git 2.20 之前,每跑一次就留下一筆清不掉的上鎖登記
severity: major
blocking: 是
引句:「_isolated_worktree_git_quiet(where, "remove", "-f", "-f", real)」
依據: repro: 用假 git 模擬 2.17(`add --reason` 回 129;`remove` 遇到鎖住的樹一律拒絕),連開收三次 `_isolated_worktree`,再跑 `git worktree prune --expire now`,最後看 `git worktree list --porcelain`
```
worktree .../t217/repo
branch refs/heads/main

worktree /private/var/folders/.../lumos-wt-joyju94u/wt
detached
locked lumos-temp 1798403292 (temporary; safe to delete with: git worktree remove -f -f)

worktree /private/var/folders/.../lumos-wt-o24gfu3s/wt
detached
locked lumos-temp 1798403293 (...)

worktree /private/var/folders/.../lumos-wt-yrtdbtn3/wt
detached
locked lumos-temp 1798403293 (...)
```
`scripts/lumos` 的 `_isolated_worktree_drop` 和 `_isolated_worktree_forget` 靠 `remove -f -f` 解除上鎖的樹,舊 git 做不到:
- **上游原始碼**:v2.17.0 的 `builtin/worktree.c` 裡,`remove_worktree` 的 `--force` 是 `OPT_BOOL`,只要有鎖就 `die("cannot remove a locked working tree")`。v2.18.0、v2.19.0 同樣一律拒絕。`if (force < 2)` 到 v2.20.0 才出現。
- **2.17 之前**:沒有 `worktree remove` 這個子指令(v2.16.0 原始碼裡沒有)。
- **結果**:舊 git 退路會把樹鎖上,收尾時資料夾被 `rmtree` 刪掉,登記卻解不掉。`prune` 和 git 自己的自動回收都跳過有鎖的登記,之後的 `forget` 也一樣失敗,所以永久累積。
- **比改版前差**:改版前靠 `prune` 會清乾淨。Ubuntu 18.04 內建的就是 git 2.17.1。
- **不在已知限制內**:已知限制只寫「兩步之間被強殺」,這裡是每次正常跑完都中。
- **測試沒抓到**:`t_wtclean_old_git_still_works` 的假 git 只模擬 `add` 回 129,`remove` 仍交給新版 git。
- **修法方向**:收自己的樹時先 `unlock` 再 `remove --force`。沒有 `remove` 的版本要另外處理,或在舊 git 退路乾脆不上鎖。

### F2 原文守衛放過「清單參數交給 git 包裝函式」的整批清理
severity: major
blocking: 是
引句:「return _wtc_judge(w, own) if w[0] == "git" else ""」
依據: repro: 在 `python3.14` 裡載入 `scripts/lumos_tests/test_worktree_cleanup.py`,直接呼叫 `_wtc_scan_py`
```
_testmap_git(root, ["worktree", "prune"])                  -> []
_testmap_git(root, ["gc"])                                 -> []
subprocess.run([git_bin, "-C", r, "worktree", "prune"])    -> []
subprocess.run([shutil.which("git"), "worktree", "prune"]) -> []
subprocess.run(base + ["worktree", "prune"])               -> []
```
- **現成的包裝**:`scripts/lumos` 的 `_testmap_git(root, args)` 就是收清單的寫法,裡面是 `["git", "-C", root, ...] + args`,而且已有多個呼叫點。
- **走到哪裡漏掉**:新程式寫 `_testmap_git(root, ["worktree", "prune"])`,清單的第一項不是 `"git"`,`why` 直接回空字串。外層 `call()` 看到的參數是清單和變數,也判不出來。
- **後果**:`t_wtclean_guard_repo_is_clean` 照樣綠。新入口不在行為測試裡,這道守衛是唯一擋它的東西。
- **不在已知限制內**:已知限制講的是子指令用變數或拼字串組出來,這裡子指令是原樣寫死的字串。
- **修法方向**:清單或元組裡出現 `"worktree"`,或清單作為 git 包裝函式的參數時,不要求第一項是 `"git"`,一樣判。

### 證據包
誤報: Ecf8ba2b6cebf 理由:`scripts/lumos:36239` 是 `_isolated_worktree_add` 說明文字裡的「鎖」字,指 git 工作樹的鎖,不是共享狀態;併發類在本 repo 也判範圍外。

### 固定席筆記
- **guard-kill 的兩條合約**(回傳碼優先序、`--json` 只印一行 JSON):不受影響。新增的 git 呼叫都有擷取輸出,不寫到標準輸出,回傳碼路徑沒動。
- **`lumos-cli-lifecycle`、`bound-tests-gate`、`lumos-cli-read`、測試假綠形態**:這次沒碰它們合約所在的程式,不受影響。
- **其餘只列名的節點**:沒看到會被這次改動破壞的地方。

我的臨時目錄 `/tmp/lumos-seat-work/code-worktree-cleanup/通才-sonnet` 已刪除。repo 沒有改動。

最高嚴重度:major
