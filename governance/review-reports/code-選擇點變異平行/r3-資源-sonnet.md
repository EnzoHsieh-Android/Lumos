severity: clean

## 對照紀錄(不是發現)

我從資源鏡頭審了 `r3-repair-code.patch` 和修補後的完整檔(3b10b4558)。三個離開路徑都沒找到會留孤兒、卡住或兩份搶同一批工作的場景。

**1. 主程序先死(SIGKILL)。**
- 修補後,環境帶 `LUMOS_CHOICE_SHARD_PARENT`,`_ChoiceShardWatch.gone()` 拿 `getppid()` 比這個編號,不再比建構當下記到的 `getppid`。
- 子程序在監看建好之前主程序就死,`getppid` 已變成接手者。修補前的寫法在這種情況永遠看不出來,修補後第一次 `tick` 就會判停。
- 這種死法會留下 RUN 標記。`_choice_shard_env` 的殘留判斷只在 RUN 不在時才拒絕,所以子程序走 `ok:true`,交給監看停下。
- 這是讀碼推論,沒有實跑 SIGKILL 的端到端案例。
- 引句:「        return not os.path.exists(self.run_path) or self._getppid() != self.parent」

**2. 子程序先死或轉印端出錯。**
- `one()` 的轉印出錯時,會記下例外、刪 RUN、改成丟棄式讀到 EOF,再 `p.wait()`。管線不會因為沒人讀而寫滿卡住。
- `finally` 一定設 `done_ev[k]`。
- `settle()` 不設期限等 `started` 內的各份。只有等待本身出錯才呼叫 `procs.reap()`。
- 這條路只殺直接子程序,底下測試程序和工作樹不收。程式註解與 `_kill_proc_group` 的 docstring 都已寫明。

**3. 主程序剛喊停。**
- 第一個訊號只刪 RUN,主程序仍存活。`getppid()` 等於 parent,所以這時才啟動的子程序仍判成立,並由監看第一次 `tick` 停下。沒有兩份重疊。
- 第二個訊號走 `_situation_rule_force_exit`,即 `os._exit`,不會執行 `finally` 裡的 `rmtree`。暫存資料夾留給 `_isolated_worktree_sweep(rr, "lumos-ckshard-")` 超過一天後清。

**殘留判斷退回單份的路徑(最需要驗的一條)。**
- 實跑兩版載入的 `_choice_shard_env`。輸入:RUN 不在、`getppid` 回 1、parent 編號是 999999。
  - 修補前 3709c2a(50fe9fdcb):`ok=True`。
  - 修補後 3b10b4558:`ok=False`,印「LUMOS_CHOICE_SHARD_* 是殘留的環境變數」。
- 這條路在「二次強制結束」時,對還在啟動窗口的子程序是新增的行為,但沒有造成兩份並跑。
  - 主程序已 `os._exit`,轉印管線只有子程序持有寫端,讀端已關。
  - 退回單份後第一個 `print(sh["why"], file=sys.stderr)` 會丟 `BrokenPipeError`,在 `_choice_kill_main` 之前結束。不會寫治理帳,也不會建隔離工作樹。
  - 主程序還活著時,`getppid` 等於 parent,不會落到這條路。
  - 這一段是讀碼加上面的函式層實跑推論,沒有真的跑出端到端案例。

**監看執行緒與輸出收尾。**
- 監看執行緒是 daemon,`close()` 之後 `tick` 回 True 結束。
- `_ChoiceShardSafeOut` 吞掉 `OSError` 與 `ValueError`。
- `_situation_rule_stderr` 直接寫 fd 2,遇到 `OSError` 就放棄。

**`_choice_shard_hold_lint_reg`。**
- 已有登記就不動。
- 沒有登記時,`finally` 把全域 `_LINT_WT_REG` 設回 None,並呼叫 `_lint_wt_reap` 收掉佔住期間登記的工具程序。

### 三問回答
- ① 原問題的修復效果:殘留判斷與 parent 編號的行為證據只有上面那一例兩版實跑。「parent 取代建構時 `getppid`」只讀碼確認,沒有端到端證據。
- ② 修補處的相鄰路徑:正常、錯誤與相鄰呼叫路徑讀碼後都成立。
- ③ 新發現案例的修前修後:無新發現,上面那個案例已列兩版結果。

未驗範圍:沒有實跑 SIGKILL 主程序、沒有真跑 N 份子程序的端到端測試,也沒有量測大批量時的 fd 與執行緒數。已按指示執行刪除,臨時目錄已清。

最嚴重 severity:clean;blocking 共 0 條
