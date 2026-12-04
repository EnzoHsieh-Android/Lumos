severity: minor

**審查範圍**:`r3-pack-code.patch` 與 `r3-repair-code.patch`,另查測試檔 `scripts/test_lumos.py`(對照用的合併基底版本 `cd87c1188`,以及修後版本 `3b10b4558`)。結論:沒有 major,也沒有引入第二種做法或跨層直呼。有兩條 minor。

## A1 `_run_body_in_child` 自己寫了「SIGINT 裝回預設」的前置函式,沒用既有的 `_ppc_sigint_default`
severity: minor
blocking: 否
- 位置:新的在 `scripts/test_lumos.py:266`(`preexec_fn=(lambda: _sig.signal(_sig.SIGINT, _sig.SIG_DFL)) if _os_mod.name != "nt" else None`)。
- 既有的那份:`scripts/test_lumos.py:86525` 的 `_ppc_sigint_default()`,做的事一樣(`signal.signal(signal.SIGINT, signal.SIG_DFL)`)。修後的測試檔裡有 6 處用它。合併基底版本裡是 `base_t.py:31406`、`:31438` 的 `_fan_interrupt_case`,同樣是在子程序啟動前把 SIGINT 裝回預設,註解還寫了「推送前閘與 CI 在背景起測試,SIGINT 會被忽略並繼承」。這跟新輔助函式的註解是同一個坑。
- 影響:同一個坑有兩份寫法。`_ppc_sigint_default` 之後改了(例如要連 SIGTERM 一起處理),新輔助函式不會跟著改。
- 建議:改成 `preexec_fn=_ppc_sigint_default if _os_mod.name != "nt" else None`。函式在模組後段定義,執行時才查,所以放在前面呼叫沒問題。
- 重現:`grep -n "_ppc_sigint_default\|SIG_DFL" scripts/test_lumos.py`。
- 歸因:有證據的原有慣例。這輪新增的輔助函式沒對齊它。
- 引句:「子程序的暫存目錄跟這一輪相同(TMPDIR),SIGINT 先裝回預設(背景分片可能繼承「忽略 SIGINT」)。」

## A2 `_lint_wt_begin` 加了 `handler=False`,對應的收尾卻在 `_choice_shard_hold_lint_reg` 裡手寫了一份
severity: minor
blocking: 否
- 位置:`_choice_shard_hold_lint_reg` 的 `finally` 區塊(`reg, _LINT_WT_REG = _LINT_WT_REG, None` 接 `_lint_wt_reap(reg)`)。
- 既有的那份:`_lint_wt_end`(`scripts/lumos:45104` 起,依 `git show 3b10b4558:scripts/lumos` 的行號)。它的收尾是 `_lint_wt_reap` 加 `_lint_wt_write_pgids()`,再把 SIGTERM 設回 `SIG_DFL`,最後把 `_LINT_WT_REG` 設成 None。
- 差異:開頭是在既有的 `_lint_wt_begin` 加參數,收尾卻是子程序模式自己手寫一份,而且少了 `_lint_wt_write_pgids()`。照現在的路徑,這只在 `pgid_file` 為空時沒有實質差別,所以不是行為錯誤。但以後 `_lint_wt_end` 多收一樣東西,這邊會漏。
- 建議:讓 `_lint_wt_end` 也收 `handler=False`(跳過把 SIGTERM 設回 `SIG_DFL` 那步),兩頭對稱。
- 重現:`git show 3b10b4558:scripts/lumos | sed -n 45076,45120p`,對照 `_choice_shard_hold_lint_reg`。
- 歸因:有證據的修補產生(第 1 處修法),不是上一輪修補才引入的。
- 引句:「_lint_wt_begin(handler=False)   # 只建登記、不換 SIGTERM 處理器(登記表字典只在 _lint_wt_begin 建;代碼審 r1 B1)」

## 三問對照
1. **分層與依賴方向:對齊。**
   - `_choice_shard_parent` 重用 `_BtProcs.launch/reap`、`_bt_run_workers`、`_situation_rule_signals`(加 `debounce`)、`_isolated_worktree_sweep(rr, "lumos-ckshard-")`、`_write_bytes_atomic`、`_kill_esc`、`_choice_kill_*` 報告函式。
   - 治理帳寫入:`_ledger_write_once` 把兩個既有寫入點(`_gate_event` 版控分支與另一處)併成一份,沒有另開寫法。
   - 設定讀取:抽成 `_config_block`、`_parallel_knob`,合約測試閘與 choice-kill 共用。沒有跨層直呼。
2. **命名與錯誤處理:對齊。** 沿用 `_choice_*` 前綴、`⚠` 行與 rc 慣例。
3. **第二種做法:沒有。**
   - 開子程序:`_choice_shard_popen` 的 `start_new_session=False` 跟既有用 `_kill_proc_group` 收的子程序不同(它們都開新 session)。這是刻意的,docstring 與計劃有寫理由,收尾也退回走 `_BtProcs.reap`。
   - 結果檔讀取:`_choice_shard_read_result` 自寫,docstring 已交代 `_e2e_load_json`、`_gov_event_types_ok` 各自為什麼不能借。
   - `_ChoiceShardSafeOut`、`_ChoiceShardWatch`:查 `cd87c1188` 的 `scripts/lumos`,`BrokenPipeError`、`getppid` 都是 0 筆,專案原本沒有可對照的既有做法,不算第二種。
   - CPU 與 cgroup 偵測:`cpu_count`、`cpu.max`、`SC_PHYS_PAGES` 在 `scripts/lumos` 裡原本都是 0 筆,同樣沒有可對照的。

## 新增測試輔助 `_run_body_in_child` 的對照結論
- 基底版本 `cd87c1188` 的測試檔沒有同功能的具名輔助函式。
- 既有的相近寫法都是各測試就地內嵌的 `-c` 字串載入器(`base_t.py:679`、`:719`、`:797`),載入完只跑一小段,沒有「載入本檔、只叫某一支測試函式、轉印 ✓/✗、用 `CHILD-DONE` 判通過」這種結構。
- 所以新增這支輔助不算第二種做法。它跟內嵌載入器是同一個模式(`SourceFileLoader` 加 `spec_from_loader`)的更完整版本,而且已經有兩處呼叫(`:31507`、`:159754`),抽出來合理。
- 唯一對不齊的是 A1。

最嚴重 severity:minor;blocking 共 0 條

(已跑完派工詞指定的刪除指令。)
