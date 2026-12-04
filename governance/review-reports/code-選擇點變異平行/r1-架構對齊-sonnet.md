severity: minor

## 三問摘要

1. 分層與依賴方向:對齊。
   - 新碼沿用既有的共用函式,沒有第二套。
   - 平行等待用 `_bt_run_workers`,開子程序並登記用 `_BtProcs`(`scripts/lumos` 的 `class _BtProcs`),兩者都是從合約測試閘抽出來共用的。
   - 兩段式訊號處理沿用 `_situation_rule_signals`,只加了一個預設不生效的 `debounce` 參數。
   - 治理帳寫入收斂到 `_ledger_write_once`,`_ledger_append` 與 `_gate_event` 的版控分支都改走它。
   - 結果檔用 `_write_bytes_atomic`。旋鈕解析用 `_parallel_knob`,舊的 `_bound_tests_parallel` 留成單參數入口。
   - 沒有跨層直呼。
2. 命名與錯誤處理:對齊。
   - `_choice_shard_*` 前綴與 `_choice_kill_*` 同族。
   - 輸出解碼用 `decode("utf-8","replace")`,照 `_kill_run`。
   - 錯誤提示走 `_situation_rule_stderr`,跟既有處理器裡的寫法一樣。
3. 第二種做法:沒有 major。有兩條 minor,見下。

## B1 子程序模式自己建工作樹模式登記表(第二個建構點)
severity: minor
blocking: 否
- file: `scripts/lumos:85026`(新增的 `_choice_shard_hold_lint_reg`)
- 既有那一份:`scripts/lumos:45065` 的 `_lint_wt_begin` 與 `scripts/lumos:45091` 的 `_lint_wt_end`。
- 情形:`_lint_wt_begin` 與新函式各自建同一個登記表字典。新函式是直接改 `_LINT_WT_REG` 這個全域變數,繞過 `_lint_wt_begin`,離開時再自己呼叫 `_lint_wt_reap`。
- 為什麼只算 minor:
  - 繞過是刻意的,目的是不讓 `_lint_wt_begin` 蓋掉最外層的 SIGTERM 處理器。
  - `scripts/lumos:80882` 已有「`_LINT_WT_REG` 不是 None 就不動」的先例。
  - `_lint_wt_reap` 讀登記表用 `.get`,登記表多一個鍵也不會當場壞。
- 建議:在 `_lint_wt_begin` 加一個不裝處理器的參數(例如 `handler=False`),讓字典只在一處建。
- 未能重現:這是結構觀察,沒有能翻紅的行為。

引句:「_LINT_WT_REG = {"procs": {}, "pgid_file": None, "work": None, "temps": set()}」

## B2 開子程序不開新 session,但共用的收尾函式假設有開
severity: minor
blocking: 否
- file: `scripts/lumos:84728`(`_choice_shard_popen`)
- 既有那一份:
  - `scripts/lumos:29021` 的 `_kill_proc_group`,docstring 寫明只收「用 `start_new_session=True` 開出」的子程序。
  - `scripts/lumos:29057`、`scripts/lumos:46031` 的 `Popen` 也都開新 session。
  - `_BtProcs.reap` 與 `_BtProcs.launch` 收尾時都呼叫 `_kill_proc_group`。
- 情形:新程式用 `start_new_session=False`,所以每一份的 pid 不是群組領頭。`os.killpg(proc.pid)` 會丟 `ProcessLookupError`,再退回 `proc.kill()`,行為仍然正確。
- 為什麼是 minor:
  - 不開新 session 是刻意的,為了讓終端 Ctrl-C 直達每一份。
  - 退回路徑能收掉直接子程序,所以沒有行為錯誤。
  - 只是共用函式的前提變成兩種,接手的人要自己想清楚 `_kill_proc_group` 對這一類子程序其實是退回 `proc.kill()`。
- 建議:在 `_choice_shard_popen` 或 `_kill_proc_group` 的 docstring 補一句「不開新 session 的子程序走退回路徑」。
- 未能重現:這是 docstring 與用法的落差,沒有行為錯誤可翻紅。

引句:「return subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env=env, start_new_session=False)」

## 對照紀錄(不是發現)
- 暫存資料夾:`tempfile.mkdtemp(prefix="lumos-ckshard-")` 加 `shutil.rmtree`,清舊殘骸用 `_isolated_worktree_sweep`(`scripts/lumos:28995`)。
- 這份暫存資料夾裡沒有 git 工作樹,所以不適合走 `_isolated_worktree`;直接建加共用清殘骸是合理的,不算第二套清理。

不對齊共 2 條,其中 major 0 條

最嚴重 severity:minor;blocking 共 0 條

收尾刪除指令已照派工詞跑過;那個臨時目錄本來就沒建,因為整審只讀了程式、沒做實驗。
