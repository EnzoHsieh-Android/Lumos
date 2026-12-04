severity: minor

我找不到 major:這份包沒有引入專案裡原本沒有的第二套做法,也沒有跨層直呼。派工詞點名的幾類(子程序、治理帳、訊號、暫存資料夾、設定讀取)大多直接沿用既有那份。我只讀碼比對,沒另外實跑。下面兩條 minor 是本席能找到的全部差異。

## 三問

**1. 分層與依賴方向:對齊。**
- 新碼全在 `scripts/lumos` 同一支單檔裡,沿用 `cmd_choice_kill` → 前置檢查 → 既有 `_choice_kill_main` 的呼叫方向。
- 平行主程序 `_choice_shard_parent` 只呼叫既有的小函式。
- 子程序不再往下開子程序(`_choice_shard_may_spawn`)。

**2. 命名與錯誤處理:對齊。**
- 提醒文字一律走 `_kill_esc` 加 `print`,處理器裡直接寫檔案描述子 2 走既有的 `_situation_rule_stderr`。
- 命名沿用 `_choice_*` 和 `_bt_*` 前綴。
- 失敗退回單份是 choice-kill 既有的退回風格。

**3. 第二種做法:大致沒有,逐項對照如下。**

| 項目 | 既有的那份 | 這次的寫法 | 判定 |
|---|---|---|---|
| 並行工作者 | `_bt_run_workers`(`scripts/lumos:77325`,明寫不用 ThreadPoolExecutor) | `one(k)` 與 `settle` 直接交給它 | 沿用 |
| 子程序登記與收尾 | `_BtProcs` 的 `launch` 與 `reap` | 子程序一樣走 `procs.launch` | 沿用 |
| 設定旋鈕 | `_bound_tests_parallel` 原本自己解析 | 抽成共用的 `_parallel_knob(repo_root, block)`,`_config_block` 讀設定(`:77448`、`:84465`) | 沿用並共用 |
| 訊號處理 | `_situation_rule_signals` 延後模式加去抖 | 主程序與子程序都用它 | 沿用 |
| 暫存資料夾 | `tempfile.mkdtemp(prefix=…)` 加 `finally` 的 `shutil.rmtree`(`:28973`、`:37682`),過期的由 `_isolated_worktree_sweep` 清 | `lumos-ckshard-` 照做,過期清理也走 `_isolated_worktree_sweep(rr, "lumos-ckshard-")` | 沿用 |
| 治理帳寫入 | 兩處各自開檔、寫入、核長度 | 抽成 `_ledger_write_once`,版控分支與 `_gate_event` 共用(`r2-pack-code.patch:9,49,67`) | 收斂成同一份 |
| 原子寫結果檔 | `_write_bytes_atomic` | `_choice_shard_write_result` 沿用 | 沿用 |
| 工作樹模式的登記 | `_lint_wt_*` 那組 | `_choice_shard_hold_lint_reg` 佔住既有登記,不另造一份(`:44610` 一帶) | 沿用 |

## 發現

## B1 子程序開法與收尾跟既有的 `start_new_session=True` 加 `_kill_proc_group` 不一樣
severity: minor
blocking: 否
file: `scripts/lumos:84774` 附近的 `_choice_shard_popen`,對照 `scripts/lumos:29035` 的 `_kill_proc_group` 與 `:29073` 的 `start_new_session=True`。
- **差異:** 既有的子程序都開新 session,出錯時整群收掉。平行各份刻意留在主程序的群組(`start_new_session=False`),所以 `_BtProcs.reap` 對它們只殺得到直接子程序,殺不到它底下的測試程序和隔離工作樹。
- **替代機制:** 這邊另用「RUN 標記加監看執行緒加 getppid」去停,不靠訊號。
- **已有緩解:** 理由和代價都寫在 `_choice_shard_popen` 與 `_kill_proc_group` 的註解裡,是有意的偏離;`_kill_proc_group` 也已有退回路徑。所以只列 minor,不列 major。
- **殘留風險:** 接手的人要記得有兩套停法,且 reap 只對有開新 session 的子程序完整。
- **建議:** 在 `_BtProcs` 的註解補一句「choice-kill 平行的各份不適用 reap 的群組語意」,或在計劃的〈實作紀錄〉記下回頭條件。
- **歸因:** 未判定(兩版都沒有這個機制,屬新增設計,不是回歸)。

引句:「這種子程序的 pid 不是群組編號,_BtProcs.reap / launch 的 _kill_proc_group 走退回路徑、只殺直接子程序(它開的測試程序與工作樹不收)」

## B2 結果檔的讀取與驗證是自寫的一套
severity: minor
blocking: 否
file: `_choice_shard_read_result`(`r2-pack-code.patch` 約 1043 行附近)。
- 它自己 `json.loads(Path(p).read_text(...))`,再逐鍵驗型別,沒有復用既有的 JSON 讀取或驗證小工具。
- 我沒在 `scripts/lumos` 裡找到同功能且可直接套用的現成函式。`_config_block` 讀的是設定檔、語意不同,所以不確定算不算重複造輪子。
- **判定:** 標 ⚠ 交編排者,不硬判。若確認沒有既有的通用讀驗函式,本條可忽略。

引句:「讀結果檔 → dict 或 None(沒有、讀不了、或不合「讀得懂」:恰好七個鍵、前六個 type 是 int 且 ≥ 0、interrupted 是 bool)」

## 最後答覆(依派工詞的三問結論)
不對齊共 2 條,其中 major 0 條。上一輪修補(`r2-repair-code.patch`)的方向是把 `_choice_shard_hold_lint_reg` 和 `_ChoiceShardSafeOut` 接進既有的訊號與登記機制,沒有新增第二套。

收尾刪除指令還沒跑,我要在送出報告前跑那一行。

最嚴重 severity:minor;blocking 共 0 條
