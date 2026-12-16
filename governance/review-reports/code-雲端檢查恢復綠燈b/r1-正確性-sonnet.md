severity: minor

審查結果：程序內跑法沒找到會假綠或污染別測試的錯。最高只有 minor。我在複本上試改壞，也實跑了三支用到的指令所在的測試子集。

- **子集結果**：`-k disposal` 289 通過、`canary_record` 203 通過、`lint_android` 171 通過、`lint_detekt` 88 通過、`outcome_row`、`basis_recorded`、`panel_probe`、`freeze_race`、`ci_yml` 61 通過，都 0 失敗。
- **模組層快取**：把受影響的測試在同一個程序裡跑完再傾印 `scripts/lumos` 的快取，非空的只有 `_LAZY_RE_CACHE`、`_KT_DT_RX_CACHE`、`_KT_SIT_CATALOG_SAID`。`_WORKTREE_TEXT_CACHE`、`_REPO_FILES_CACHE`、`_HOME_MAP_CACHE` 等會讀檔的快取沒被碰到，所以沒有「同一路徑的檔被測試改掉卻讀到舊值」的路徑。
- **訊號、鬧鐘與輸出**：`lint-check` 和 `canary record` 不裝訊號處理。`loop status --disposal` 不經過 `_so_report`，只有 spec-gate 走到它。`scripts/lumos` 沒有直接寫 fd 1/2 或 `sys.__stdout__`/`sys.__stderr__` 的路徑，也沒有把 `sys.stdout` 綁成函式預設值。
- **ci.yml**：14 組各 2 份、`SHARD_TOTAL: "28"`、註解的「14 台 28 份」三處一致，`-k ci_yml` 全過。
- **新測試的抓錯力**：複本上把 `err=err` 拿掉（錯誤輸出混進標準輸出）會紅 2 條斷言，離開碼 1 改成 0 會紅 2 條斷言。`cwd` 參數被忽略則抓不到，見 F3。
- **拆開的兩支**：`ruff --select F821` 沒有未定義名稱。後半那支少了前半的「README、圖譜筆記」提交，但它自己建 `base`，語意沒變。

### F1 docstring 的「不要走這裡」清單漏了會裝訊號處理的子指令
severity: minor
blocking: no
引句:「會裝訊號處理的子指令(choice-points、spec-gate、spec-origin、deploy-verify、situation-rule)不要走這裡。」
file: `scripts/test_lumos.py:178`
依據: file: `scripts/lumos:51522`
- `scripts/lumos` 裡 `_lint_wt_begin` 的呼叫端不只清單列的那些。`lint-new --worktree`（`_lint_new_cli_worktree`，第 51001 行）、秘密掃描（`_ss_main`）、`_choice_shard_hold_lint_reg` 的使用端都會在 SIGTERM 上掛處理器。
- `_lint_wt_end`（第 51566 行）收尾時一律把 SIGTERM 設回 `SIG_DFL`，會洗掉測試程序原本的處置。
- 我試跑 `run_inproc("lint-new","--worktree",…)` 時，因為沒有已提交的宣告，在 `_lint_wt_begin` 之前就退出了，所以沒走到。這是讀碼推斷，沒有實際重現。
- 後來的人照這份清單把這類指令改成 `run_inproc`，就會踩到。建議把清單改成「凡會走 `_lint_wt_begin` 或 `signal.signal` 的」，並列上述三類。

### F2 拆出的新測試貼著預設的 180 秒上限，耗時表值也偏低
severity: minor
blocking: no
引句:「從 t_prepush_docs_and_light_run_subset 拆出(原本一支推十次,雲端最久 357 秒、上限 360 秒)。」
file: `scripts/test_lumos.py:88746`
依據: file: `scripts/test_lumos.py:51293`
- 這次改了我上一版的算法。我原本說舊名那支的 345 秒表值是舊值、兩支加起來重複計算，這個說法不成立。你補的數字是：表上的尺度是「負載較重的機器全套實測」，約為單跑的 1.6 倍，舊值 360 是被砍的封頂值，不是真耗時。
- 本機單跑是新拆那支 126 秒、舊名剩下那支 213 秒。換算成表的尺度，舊名那支約 341 秒，表上 345 秒合理，不用動。
- 新拆那支換算後約 200 秒，表上卻只記 150 秒，偏低約三成。分片分配會低估它，排到已經很滿的那一台。
- 雲端近 14 趟舊的一整支（10 次推送）中位 307 秒、最久 357 秒，約等於本機兩支單跑加總的 339 秒。照這個比例，新拆那支在雲端約 114 到 133 秒，離預設的 180 秒只有約 1.35 到 1.6 倍。
- 先前 PR #7、#8 的紀錄是同一支在機器慢約一倍時超過 180 秒被砍。新那支沒進 `TIMEOUT_OVERRIDE`，慢機器上仍有被砍的風險。這與這次要消除的「貼著單支上限」同型。
- 舊名剩下那支約 213 到 224 秒，對 360 秒的上限餘裕約 1.6 倍，尚可。
- 建議把新那支的表值改成約 200 秒，並評估給它個別上限，或再把它拆小。我沒有實測，上述雲端耗時是依你給的比例推算。
- 沒放寬上限的宣稱屬實，但拆完後新那支的餘裕只有約 1.4 倍。

### F3 `run_inproc` 的 `cwd` 參數沒有任何測試守
severity: minor
blocking: no
引句:「rc, out = _cd_cli_inproc(full, dict(_os.environ), cwd or _os.getcwd(), err=err)」
file: `scripts/test_lumos.py:157`
依據: repro: 在複本上把 `cwd or _os.getcwd()` 改成 `_os.getcwd()`，再跑 `-k run_inproc`、`-k lint_android`
```
10 passed, 0 failed
171 passed, 0 failed
```
- 唯一傳 `cwd` 的呼叫端 `_android_adv` 同時傳了 `--repo`，所以兩者都不會翻紅。
- 新測試 `t_run_inproc_matches_subprocess` 沒有任何一個案例用到 `cwd`。
- 將來有人依賴 `cwd` 的測試被默默改壞時，這支測試不會翻紅。可以加一個案例，用 `cwd=` 跑會讀工作目錄的指令，對照 `run` 另開程序的結果。

### F4 筆記只寫「先試少切」，沒寫最後採用幾台
severity: minor
blocking: no
引句:「先試切少一點,實測最慢 35.8 分沒到目標」
file: `docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md:101`
依據: file: `docs/lumos-toolchain-knowledge/Issues/CI全套分片貼著45分鐘上限被取消.md:65`
- 這條 WHY 刪掉了舊的「改後照最慢的算約 31 分」，新句只講先試的結果，沒說最後採用的是 14 台、28 份，也沒說預期約 31 分。
- 這些數字只在 Issue 和 `ci.yml` 註解裡，讀這條 WHY 的人拿不到現行答案。屬措辭完整度，不影響行為。
- Issue 內部與 `ci.yml` 的數字彼此一致（2054×6/7≈1760、31 分、12 台實測 35.8 分）。

圖譜鏡頭：這次沒附固定席節點，沒有可逐條判的內容。

最高嚴重度：minor
