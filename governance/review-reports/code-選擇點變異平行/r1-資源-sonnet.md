severity: minor

我只審了資源鏡頭,沒實跑,全憑讀 `r1-pack-code.patch` 加查 `scripts/lumos` 的上下文。主流程在每條離開路徑都收得乾淨,沒有 blocker 或 major。

## 對照紀錄(不是發現)

- **管線不會卡死。** 轉印出錯(印不出去)時,只記下錯、刪 RUN 標記,然後讀到 EOF 才再丟例外,所以子程序不會因為主程序不讀而寫滿管線。
  - 引句:「err = e                                _choice_shard_drop_run(run_p)」
- **子程序收尾沒有競態。** `one(k)` 先 `started.append(k)`,再檢查 RUN 是否存在;`settle` 先刪 RUN,再走訪 `started`。所以要嘛 settle 看得到這份、會等它,要嘛這份開之前就看到 RUN 不在、不開。`done_ev[k].set()` 在 `finally` 裡,每條離開路徑都會執行。
  - 引句:「_choice_shard_drop_run(run_p)                try:                    for k in list(started):」
- **暫存資料夾每條路徑都清。** 建 RUN 失敗(`return None`)、例外、正常結束都走 `finally` 的 `shutil.rmtree(tmp)`。強制結束(`os._exit`)是唯一例外,但 RUN 在那之前已被刪,子程序會自己停,資料夾由一天後的 `_isolated_worktree_sweep` 清。
- **監看執行緒不會拖住程序結束。** 它是 daemon 執行緒,`tick()` 在觸發、`st.got` 有訊號或 `close()` 之後就結束。
  - 引句:「self._th = threading.Thread(target=self._loop, daemon=True)」
- **管線斷掉不會讓子程序在收尾時崩。** `_ChoiceShardSafeOut` 吞掉 OSError 和 ValueError,訊號處理器用的 `_situation_rule_stderr` 也吞掉 OSError。
- **`_choice_shard_hold_lint_reg` 離開時會收。** 在 `finally` 裡把 `_LINT_WT_REG` 設回 None 並呼叫 `_lint_wt_reap`,拿到登記就一定會釋放。

## R1 記憶體提醒只看實體記憶體,不讀 cgroup 記憶體上限
severity: minor
blocking: 否
file: `scripts/lumos` 的 `_choice_shard_mem_line`

這個函式用 `SC_PAGE_SIZE * SC_PHYS_PAGES` 當門檻,份數只受 CPU 核數限制,記憶體不進份數公式,提醒也不會擋。具體失敗場景:Linux 容器有 cgroup 記憶體上限(例如 8GB),宿主機卻有 256GB,又設了 `choice_kill.parallel: 4`。這時會印「同時 4 份」而不是「可能不夠」,四份各吃約 5GB 就被 OOM kill。CPU 這邊有讀 cgroup `cpu.max`,記憶體沒讀,兩邊不對稱。

計劃已明寫「不讀 cgroup 記憶體限額」,所以我只定為 minor。

引句:「只讀實體記憶體(頁大小 × 頁數,讀不到寫「讀不到」);N × 5GB 大於實體記憶體時改說「可能不夠」。不讀 cgroup 記憶體限額。」

建議:該提醒句加一半句「容器內以 cgroup 限額為準,這裡沒讀」,或讀 `memory.max`。

## R2 `_BtProcs.reap` 的收尾對沒有開新 session 的子程序無效
severity: minor
blocking: 否
file: `scripts/lumos` 的 `_choice_shard_popen`、`_kill_proc_group`、`settle`

`_choice_shard_popen` 用 `start_new_session=False`,子程序跟主程序同一個程序群組。但 `_BtProcs.reap`(以及 `launch` 在 `_stop` 時)呼叫的 `_kill_proc_group` 假設子程序是 session leader,會 `killpg(proc.pid, SIGKILL)`。因為 `proc.pid` 不是群組編號,這一步會 ESRCH,退回只 `proc.kill()` 殺直接子程序。子程序底下另開 session 的測試程序和隔離工作樹會成孤兒,監看執行緒也沒機會收。

這個路徑目前幾乎碰不到。`settle` 只有在等待時被 `BaseException` 打斷才呼叫 `reap`,而主程序最外層已是 `defer=True`,訊號只記錄、不會丟 `KeyboardInterrupt`。我沒找到實際會走到的輸入,**未能重現**。它屬於防禦性的死碼,但行為跟註解「不留孤兒」的意圖不一致。

建議:`settle` 的後備不要用 `reap`,改成維持「只刪 RUN、等結束」;或在註解裡寫明 reap 對這種子程序只殺直接子程序。

引句:「開一份子程序:不開新 session(留在主程序的程序群組,終端 Ctrl-C 直接到每一份)」

## 補充

第 1、2 處修法在資源面成立:佔住登記的 `try/finally` 有收,`_ChoiceShardSafeOut` 在管線斷掉時不丟例外。

最嚴重 severity:minor;blocking 共 0 條

收尾刪除指令已照派工詞一字不差執行。
