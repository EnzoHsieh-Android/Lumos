severity: clean

沒有發現 blocker、major 或 minor。

**已驗主張與證據**

- **逐 hunk 走一遍資源三問**:
  - 子程序殘留:`_lens_git` 走 `subprocess.run(timeout=)`,逾時由它收掉子程序,新增的每一層都沒開新的子程序。
  - 時間預算:每層 deadline 都傳到底。
    - `_vendored_state`、`_json_at_ref`、`_lumos_config_at_ref`、`_mainline_ref`、`_lens_full_sha` 都改成取 `min(單次上限, 剩餘秒數)`。
    - 剩餘 ≤0 就不叫 git,回 `None`,等同逾時。
    - `_unseen_prep` 在三段都算完之後再查一次截止時間,已過就回「逾時」,所以中途只拿到部分結果不會被當成完整結果用。
  - 記憶體與二次方工作:這輪沒有新增整檔讀取或巢狀迴圈。終點樹 50 萬路徑的 `ls-tree` 解析與 `_nodehome_layout` 是上一輪就有的線性工作,不在這輪修補範圍。
- **回答第 4 條特定鏡頭**:
  - `_nodehome_list(timeout=left)` 的 `left` 是 `_git_timeout(deadline)` 取剩餘秒數,不是固定 20 秒,傳法正確。
  - 第一格的 `_unseen_prep` 逾時後,結果以 `{"error": "逾時"}` 存進 memo 的 `"prep"`。後兩格在 `_unseen_files` 看到 `pr["error"]` 就直接回,不再叫 git。
  - `_unseen_lint_seen` 只讀本機設定檔,不叫 git。
  - 只有 `_codeloop_unseen_step` 在進入 memo 之前的 `_codeloop_disp_range` 與 `_lens_range_ok` 不吃 `_UNSEEN_BUDGET`,這是舊有結構,不是這輪引入。
- **`None` 時行為不變**:
  - `_json_at_ref` 的新分支只在 `deadline is not None` 時進入。
  - 其他呼叫端(例如 `_trusted_decl_ref`、`_vendored_skip`、`_choice_skip_dirs_at` 的舊呼叫)沒傳 deadline,走原路。
  - 有 deadline 時,git 單次逾時也只會讓 `skip_dirs` 少扣、提醒多唸,方向是安全的。
- **漏改檢查**:
  - 15 處測試假函式都補上 `**_k`。
  - `_unseen_decl` 改成只回 frozenset 後,已確認該函式只有 `_unseen_files` 與 `_codeloop_unseen_step` 兩個呼叫點,都已改。
  - 傳給 `_unseen_lint_seen` 的也已改成 `decl`。
- **行為證據**:我在 `/Users/enzo/harness/lumos-csharp-port` 跑 `python3.14 scripts/test_lumos.py -k honest_unseen`,40 通過、0 失敗。`t_honest_unseen_prep_deadline_and_trusted_skip` 這條新測試涵蓋三件事。
  - 慢 git 讀工具副本時,每次單次上限不超過剩餘預算,預算用完就停,整段回「逾時」。
  - 截止時間已過時,`_sc_numstat` 不呼叫 git。
  - 分支自己加的 `skip_dirs` 不算,底下的 `.cs` 照算進選擇點那格。

**未驗範圍**
- 沒有做 5 萬支改動檔、50 萬路徑的實測,只靠讀程式推論。
- 沒對修前版本(`40a011ec`)重跑同一組輸入。
- `_choice_skip_dirs_in_worktree` 用 `read_bytes()` 整檔讀工作目錄的設定檔,設定檔本身巨大時會整檔進記憶體,沒給上限。設定檔通常很小,我給不出具體失敗場景,所以沒標。
- 全套測試按規定沒跑。
- 圖譜固定席:`lens-r4.txt` 列的席都是 pre-push 與 `scripts/lumos` 相關的合約。這輪只動 `scripts/lumos` 的內部參數傳遞與測試假函式,沒有改這些合約的行為,判不影響。
- 「這次新增的殘留」題:鏡頭在算殘留時時間預算用完,檔裡寫「算不出來」。我沒有去翻 `governance/residual-index.json`,這題未答,留給編排者。

總結:最高 clean,共 0 條,blocking 0 條
