severity: minor

我照 §7.9 的八個角度讀完整份 `r1-pack-code.patch`,另外查證了 `scripts/lumos` 裡相關的上下文。沒有找到會出錯的 blocker 或 major。只有一條重用類的 minor。

## 發現

## A1 `_choice_kill_share_cpus` 重做了 `_parallel_knob` 已有的設定檔讀取與提醒
severity: minor
blocking: 否
file: `scripts/lumos:` 新增的 `_choice_kill_share_cpus` 與 `_parallel_knob`(同一份 patch)

具體代價:這兩支都做同樣的事,各自讀一次 `.lumos/config.json`、各自取 `cfg.get("choice_kill")`、各自在值不合法時走 `_bt_parallel_warn`。一次 choice-kill 平行呼叫會讀兩次設定檔,「設定讀不了」的處理也分成兩套。
- `_parallel_knob` 讀不了時回 1。
- `_choice_kill_share_cpus` 讀不了時回預設值。

之後如果改設定讀取的規則,例如加快取或換錯誤處理,要改兩處。這只是維護成本,不會讓行為出錯。

建議改法:抽一支共用的 `_config_block(repo_root, block)` 回傳那個區塊的物件,兩邊都用它。

引句:「def _choice_kill_share_cpus(repo_root):」

## 逐角度對照紀錄(不是發現)

1. **逐行**
   - `_ledger_write_once`:`fd is None` 與例外分開處理,短寫會回 False。
   - `_gov_choice_merge_batches`:型別不合的列退回單筆計算。
   - `_choice_cpu_max_parse`:週期為 0 在 `fullmatch` 之後才檢查,順序正確。
   - `_choice_shard_count`:`mutants=0` 時用 `max(1, …)` 保底。
2. **被刪掉的行為**
   - `_run_bound_tests` 刪掉的取工作、等待與出錯收尾,整段搬進 `_bt_run_workers`,三個行為都在。
     - 出錯後不再派新的工作。
     - 每 0.1 秒輪詢。
     - 例外與 Ctrl-C 都先叫 `settle` 再往外丟。
   - 新版另外多了「開執行緒那段也在 try 裡」的保護。
   - `_gate_event` 的版控分支原本用 `open("a")`,現在改成一次 `os.write`。跟隨捷徑、`O_CREAT`、mode 0o666 都沒變。
3. **跨檔追蹤**
   - `_choice_kill_report` 的呼叫端只有 `_choice_kill_main`,並已傳入 `shard`。
   - `--reach-only` 在 `_choice_reach_only` 就回傳了,早於 `_choice_shard_may_spawn`。reach-only 不會被拿去平行開子程序。
   - `_choice_shard_cmd` 用到的旗標(`--diff`、`--branch`、`--only`、`--max-mutants`、`--max-seconds`、`--cov-audit`、`--no-merge`、`--no-cov`、`--no-compile-check`、`--no-infect`)在 argparse 都存在,`--vault` 是全域旗標。
   - `_choice_shard_abn_unrun` 讀的 `gate`、`kind`、`file`、`fp`,跟寫帳端 `_choice_record` 的欄位一致。
   - `_choice_shard_abn_unrun` 讀的是版控帳 `GOV_LOG_NAME`。`_GOV_LOCAL_PAIRS` 沒有 choice-kill,它不會被導到本機帳,所以讀對檔。
4. **重用**:除了 A1,份數與資源判斷、`_BtProcs`、`_isolated_worktree_sweep`、`_write_bytes_atomic`、`_drift_jsonl_parse` 都用了既有的。
5. **簡化**:沒有可以拿掉的重複狀態。`_choice_kill_unrun_hint` 與 `_choice_kill_surv_hint` 把單份與平行兩邊的字面合在一處,是正向的。
6. **效率**:每份子程序各自重掃型錄與重建測試雜湊,是設計上的取捨,也屬計劃範圍內。
7. **修的深度**:計劃〈實作紀錄〉第 1、2 處(`_choice_shard_hold_lint_reg`、`_ChoiceShardSafeOut`)修在根因上。
   - 前者佔住 `_LINT_WT_REG`。`_choice_scan` 本來就用 `own = _LINT_WT_REG is None` 判斷,所以掃描不再進出工作樹模式。
   - 後者在管線斷掉時靜默,讓子程序照常收尾。
   - 兩處都沒有在症狀上貼特例。
8. **慣例**:沒有能逐字引出規則並指出違反行的項目。

引句:「if _LINT_WT_REG is not None:」

最嚴重 severity:minor;blocking 共 0 條

收尾刪除指令已照派工詞一字不差跑完。
