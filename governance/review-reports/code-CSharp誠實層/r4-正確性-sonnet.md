severity: minor

1. `_json_at_ref` 在 deadline=None 時單次逾時從 20 秒變成 10 秒,違反「None 時行為不變」
severity: minor
blocking: 否
引句:「r = _lens_git(repo_root, "show", f"{ref}:{rel_path}", binary=strict, timeout=timeout)」
佐證 file: `/Users/enzo/harness/lumos-csharp-port/scripts/lumos:74025`
失敗場景:`_json_at_ref` 的 `timeout=10` 參數修前沒人使用,修前呼叫 `_lens_git` 時沒傳 timeout,所以用預設 20 秒。修後這行無條件傳 `timeout=timeout`,預設 10 秒。
- 所有沒傳 deadline 的呼叫端單次上限都縮成 10 秒,包括角色鏡頭、目標架構宣告、`_lumos_config_at_ref` 的非 deadline 路徑。這與 `_json_at_ref`、`_lumos_config_at_ref` docstring 及注解宣稱的「None 時行為不變」不符。
- 大 repo 上 `git show` 花 10 到 20 秒時,修前讀得到,修後回 None。`_lumos_config_at_ref` 接著用 20 秒上限的 `cat-file -e`,會把「git 逾時」誤判成 `unreadable`(讀不懂),而不是 `git-failed`。
- 測試沒有釘住這一點:`t_honest_unseen_prep_deadline_and_trusted_skip` 只檢查有 deadline 的路徑。
- 修法:未傳 deadline 時不要傳 `timeout`,或把預設改成 20。
兩版查證:對 `_lens_git` 換成記錄 kwargs 的替身,各呼叫一次 `_json_at_ref(".","HEAD","x.json")`。
- 修前(`git show 40a011ec5:scripts/lumos`):印出 `['default20']`,即沒傳 timeout。
- 修後:印出 `[10]`。
歸因:有證據的修復回歸(修前沒傳 timeout,修後傳 10,兩版對照如上)。

**三問回答**
1. 原問題的修復效果:
   - 我跑了 `python3.14 scripts/test_lumos.py -k honest`,101 通過、0 失敗。
   - 新測試涵蓋 deadline 逾時、工具副本每支 git 的上限、改動清單那支 git、`skip_dirs` 改讀可信版本、`cat-file` 也吃 deadline。
   - 我另外逐行核對了程式。已過截止時間時:
     - `_vendored_state` 把讀不到的工具檔當存在但沒對上,照樣掃(安全方向)。
     - `_lens_git_dl` 已無預算時回 None,不啟動 git。
     - `_json_at_ref` 已無預算時回 None。
     - `_unseen_prep` 結尾回「逾時」。
2. 修補處的正常、錯誤與相鄰路徑:
   - `_lens_full_sha` 和 `_mainline_ref` 在 deadline=None 時走 `_lens_git_dl`,預設 20 秒,與修前相同。
   - 測試檔的假函式都已改成接 `**_k`。
   - 我找到的唯一偏差是上面那條 `_json_at_ref`。
   - `_unseen_decl` 改成只回副檔名集合後,`_codeloop_unseen_step`、`_unseen_files`、`_unseen_lint_seen` 的呼叫端都已同步,我沒找到漏改的呼叫端。
3. 新發現同一案例的修前、修後結果:見上方兩版查證(修前預設 20 秒,修後 10 秒)。

未驗範圍:
- 鏡頭 4 的放行小結各路徑(主線、新分支首推、merge-base 算不出、pitfalls 失敗)。這輪修補沒改 `_codeloop_guard_verdict` 掛勾,我只靠 honest 子集全綠(其中有 `t_honest_unseen_step_edges`、`t_honest_code_loop_ok_names_unseen`)判斷,沒有逐路徑手動重跑。
- 圖譜鏡頭:我沒讀 `/tmp/lumos-seat-work/code-CSharp誠實層/_shared/lens-r4.txt` 和固定席節點,所以沒有判斷「不影響」的節點。
- 我沒做測試改壞的變異實驗。`_choice_skip_dirs_in_worktree` 這道門拿掉後輸出不變,只是多跑 git,所以沒有測試能抓到,但沒有行為差異,我沒列成 finding。

總結:最高 minor,共 1 條,blocking 0 條
