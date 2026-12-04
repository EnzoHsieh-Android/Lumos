severity: major

## A1 轉送的「擋訊號」用 `pthread_sigmask`,是本 repo 已點名不可靠的做法,而且實測擋不住
severity: major
blocking: 是

照字面實作時,轉送計數那一段會和訊號處理器交錯。

〈用詞〉轉送計數要求「送了、還沒記」的中間不能被訊號處理器插進來,做法是在主執行緒用 `signal.pthread_sigmask` 擋住三個訊號。這在本 repo 是第二種做法,而且既有程式碼已經明文否決它。

- 既有做法:`_kill_run` 的 docstring 說「用 pthread_sigmask 包 Popen 不可靠,Python 文件 signal 一節與 bpo-1975」。它改用「登記之後再看一次 `merge.interrupted`」的事後重驗,處理的是同一類「訊號落在檢查與登記之間」的競態。file: `scripts/lumos:28909`
- 既有做法:`_situation_rule_signals` 用 `st.defer` 旗標和 `st.got` 序列,處理器只記錄,由呼叫端在檢查點判斷。file: `scripts/lumos:79050`
- repo 裡其他地方沒有真的呼叫 `pthread_sigmask`,grep 只有那句註解提到它。

實測:我讓一個工作執行緒先建好(它的 mask 沒擋 SIGTERM),主執行緒再 `pthread_sigmask(SIG_BLOCK,{SIGTERM})`,然後 `os.kill(os.getpid(), SIGTERM)`。Python 層的處理器在 mask 期間就在 MainThread 執行了。原因是訊號會被投到任何沒擋它的執行緒,C 層處理器設旗標後,主執行緒的直譯迴圈照樣跑 Python 處理器。

本計劃的工作執行緒是 daemon 執行緒,不會替它們擋訊號。所以〈範圍〉4、5 所依賴的「處理器不會插進送了、還沒記的中間」並沒有成立。

失敗場景:某份異常,主執行緒正在對第 1 份 `send(SIGTERM)`、還沒把 d 加 1。這時外部 SIGTERM 進來,`on_each` 在同一個主執行緒裡重入,把目標段算成 2,對 d 仍是 0 的那份再送兩次。那一份收到兩個 SIGTERM,走強制結束。S8 裡「異常代送後第一個外部 SIGTERM 不多送」的合約,在這個交錯下不成立。

建議改法:沿用既有的事後重驗,不要再引入第二種做法。
- 每次送之前先把 d 加 1、再送(最多一次送達,不重複送),讓重入的處理器看到的 d 永遠不超過實際送出數。
- 或者讓 `on_each` 只改 e、a,由每圈檢查統一送。強制結束前需要先轉送的那一路,另用「先記 d 後送」處理。
- 刪掉 `pthread_sigmask` 這句。

引句:「送的那一段只在主執行緒、而且在 `signal.pthread_sigmask` 擋住 SIGINT、SIGTERM、SIGHUP 的情況下做」

## A2 「五個寫帳器共用單次寫出」的清單點錯寫入器,`_drift_ledger_append` 真正的追加不在它自己身上
severity: major
blocking: 是

〈範圍〉9 把 `_drift_ledger_append` 列為要「從文字模式追加改成同一支」的版控帳寫入器。實際上它只有補換行那一步用 `open(fp,"a")`。真正的追加在 `_jsonl_append_verified`,再往下是 `_jsonl_append_line_verified`。後者用 `open(path,"ab")` 加 `f.write`,寫完還要讀回自驗。file: `scripts/lumos:63340`、`scripts/lumos:21007`

`_jsonl_append_line_verified` 同時被審查帳、核可鏈、guard kill 背書、`canary-record` 與 `canary-second` 共用,計劃一個字都沒提到它。

照字面實作會有兩種結果,都不好:
- 只改 `_drift_ledger_append` 自己那段補換行的 `open("a")`:表態檔與修復帳的主體追加其實沒變。S19 另案用 `_drift_ledger_append` 加 `_codeloop_gov_append` 同時寫,這案驗到的不是單次 `os.write`。
- 為了讓 `_drift_ledger_append` 單次寫出,在它身上另寫一條繞過 `_jsonl_append_line_verified` 的路:那是帳本追加的第二種做法,還會丟掉讀回自驗(`_drift_ledger_append` 的 docstring 寫明交給它做自驗)。

另外,本 repo 已有兩支 O_APPEND 加單次 `os.write` 加核長度的寫法:`_local_ledger_append`(file: `scripts/lumos:1698`)和 `_ledger_append`(file: `scripts/lumos:34914`,有 4KB 上限,S19 的 9000 位元組行不適用)。計劃說要新造「同一支」,卻沒說它跟這兩支是什麼關係:是抽 `_local_ledger_append` 的本體,還是第三支。

建議改法:
- 明寫〈範圍〉9 的共用函式是從 `_local_ledger_append` 抽出來的。
- 明寫 `_drift_ledger_append` 的真正落點:要嘛改 `_jsonl_append_line_verified` 的寫入段,並承認它波及的全部帳;要嘛把 `_drift_ledger_append` 移出清單,改列為天花板。
- S19 的另案配對要對到實際走單次 `os.write` 的寫入器。

引句:「版控帳的五個寫入器——`_gate_event` 的版控分支、`_append_governance_log` 的版控分支、`_drift_ledger_append`、`_codeloop_gov_log`、`_codeloop_gov_append`——從文字模式追加改成同一支」

## 對照紀錄(不是發現)
下列幾項我對過既有做法,沒有第二種做法或跨層直呼,不列 finding:
- 共用等待函式的抽出:`_run_bound_tests` 現有的 daemon 工作執行緒、`join(0.1)` 逐條等、`errs` 與收尾,正是計劃要抽的那段,`_BtProcs.launch(popen)` 單參數用法照舊。file: `scripts/lumos:76334`、`scripts/lumos:76480`
- 收尾重掃、結果檔寫入:`_write_bytes_atomic` 是既有函式。file: `scripts/lumos:33457`
- 清舊暫存資料夾:`_isolated_worktree_sweep(repo, prefix)` 本來就是以前綴清暫存資料夾,工作樹子目錄 `wt` 不存在時直接 `rmtree`,直接呼叫可行。file: `scripts/lumos:28855`
- `_BtProcs.reap` 的備援:`_kill_proc_group` 對非群組首的子程序 `killpg` 會 ESRCH 然後退回 `proc.kill()`,〈範圍〉6 說的退回行為屬實。file: `scripts/lumos:28880`
- `parallel` 解析:`_bound_tests_parallel(repo_root)` 與 `_BT_PARALLEL_WARNED` 的鍵確實是(專案根, 值),計劃寫的擴充方式可行。file: `scripts/lumos:76523`
- cgroup 與 `process_cpu_count`:repo 內沒有既有的 CPU 讀法,不存在第二種做法。
- `_gov_choice_count_run` 與 `_gov_row` 的 ck 白名單:欄位登記慣例確實存在於 `_GOV_FIELD_TYPES` 與 `_gov_row`。file: `scripts/lumos:19095`、`scripts/lumos:19207`

最嚴重 severity:major;blocking 共 2 條
