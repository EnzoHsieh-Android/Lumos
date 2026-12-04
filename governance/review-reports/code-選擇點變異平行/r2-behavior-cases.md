# code-選擇點變異平行 r2 待驗案例(修補鏡頭用)

這份只列「要驗什麼」:每組一條原問題案例(repair)與至少一條保留案例(preserve)。不是作者判定已修好的證據;新席要從固定版本自己跑、自己判,覺得選例不夠可以自己補。

固定版本:修前 5c479c7c1e8c1d4e9fd4e5ad22537fa8d5c7c846、修後 50fe9fdcb631005261e779289aaf8e2b66a2ecaf(兩端都有本機分支 choice-shard-r1-before / choice-shard-r1-after 釘住)。取某版完整檔用 `git -C /Users/enzo/harness/lumos-choice-shard show <提交>:scripts/lumos`。

## 組 1 子程序指令沿用旗標
- repair:`--branch`、`--no-merge`、`--no-cov`、`--no-compile-check`、`--no-infect`、`--cov-audit` 給了時,子程序指令各出現恰好一次;沒給時不出現(`_choice_shard_cmd`)。案例來源:`t_choice_kill_shard_slices`。
- preserve:每份的 `--max-mutants` 等於那份分到的行數、`--diff` 照原範圍(同一支測試的既有斷言)。
- 待驗問題:把轉傳改壞(例如只留一個旗標)時,這支測試會不會紅。

## 組 2 測試程序自送訊號
- repair:`t_choice_kill_shard_early_signal` 後半「寫 run 那筆前收到 SIGTERM」時,被殺的是另開的子程序,不是測試程序本身。
- preserve:子程序佔住掃描訊號登記(`_choice_shard_hold_lint_reg`)仍成立,早到的 SIGTERM 不留下工作樹殘骸。

## 組 3 時限不夠
- repair:`--max-seconds 31`(或 30.9)且 parallel>1 時,不開子程序、rc 2、提示寫明要預留 30 秒收尾、加大時限或設 parallel 1;數字照原值印。案例來源:`t_choice_kill_parallel_no_time_left`。
- repair:`--max-seconds` 給 `inf`、`nan`、`-inf` 時參數檢查就擋、沒有 Traceback,單份與平行同樣(`_choice_kill_base`)。
- preserve:一般有限正數時限照舊能跑(例 `t_choice_kill_parallel_deadline_env` 的時限傳遞)。

## 組 4 平行批淨秒數
- repair:同一批的 run 份號「k/N」沒有剛好湊齊 1..N(缺份、重複、寫壞、N 不一致、缺欄)時,這批淨秒數記 None(`_gov_choice_merge_batches`、`_gov_choice_shards_complete`)。案例來源:`t_choice_kill_parallel_net_secs_line`。
- preserve:4 份齊全的批次淨秒數照舊算(同支測試的 2.5 那條);單份 run 不受影響。

## 組 5 程序收尾與記憶體提醒說明
- repair:記憶體提醒寫明容器內以 cgroup 記憶體限額為準、這裡沒讀(`_choice_shard_mem_line`,`t_choice_kill_shares_cap`)。
- repair:`_kill_proc_group`、`_choice_shard_popen` 說明寫明不開新 session 的子程序走退回路徑、只殺直接子程序(純說明)。
- preserve:主程序被殺時子程序照樣自己停(`t_choice_kill_parallel_parent_killed`);開子程序失敗時的處理(`t_choice_kill_parallel_launch_error`)。

## 組 6 同一件事寫兩份(重構)
- 改動:`_parallel_knob` 與 `_choice_kill_share_cpus` 改共用 `_config_block`;`_choice_shard_hold_lint_reg` 改呼叫 `_lint_wt_begin(handler=False)`。
- preserve:設定值解析照舊(`t_choice_kill_parallel_config_values`,含合約測試閘的 `bound_tests.parallel`);設定檔讀不了時兩邊都不出聲、照各自預設;掃描工作樹登記與訊號處理照舊(`t_lint_new_worktree` 一組)。

## 組 7 計劃字面
- 計劃 S6、S17、S35、S38、〈實務隱患〉、〈天花板〉、〈實作紀錄〉第 7、9 點與停止那行 WHY 的測試綁定有改;核對改後字面是否跟實作與測試判準一致。

## 範圍外的一處
- `t_choice_kill_parallel_deadline_env`(S30)數份數的方式從「值的集合」改成「照各份工作樹分組」。待驗:這支測試在修前、修後的穩定度與它仍能抓到「各份時限沒照剩下秒數傳」的錯。
