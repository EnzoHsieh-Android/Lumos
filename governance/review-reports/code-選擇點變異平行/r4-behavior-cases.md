# code-選擇點變異平行 r4 待驗案例(修補鏡頭用;只列要驗什麼,不是已驗證的結論)

固定版本:修前 3b10b4558(分支 choice-shard-r2-after)、修後 8b1a18d7d(分支 choice-shard-r3-after)。

1. 自送訊號一律隔離:測試檔裡在測試程序內送訊號(含 interrupt_main)的測試都已搬進 `_run_body_in_child`;護欄失效時是紅斷言、測試程序正常結束。修補者另判三處「測試自己裝處理器再設 SIGALRM 做逾時」不搬(run_with_timeout、_guard_hang、t_drift_m1_review_r2_strict_home_dirs)——待驗:這個區分站不站得住。
2. 比較兩側案例:cgroup 逐層取小(自己那層小、父層小、中間缺檔)、沒跑數只讀偏移後的帳(舊帳有命中的判定)、批次合成不收布林與小數、gate 篩選、S10 不靠睡眠。待驗:各自對應的改壞會不會紅。
3. 測試程序不繼承子程序環境:`_choice_shard_scrub_env` 用在 `_kill_run` 與 `_lint_spawn`;`_BtProcs.launch` 刻意不改(主程序開各份要帶)。待驗:還有沒有別的開程序路徑會讓測試或工具程序繼承這組變數;S30 改看子程序自己印的總時限是否仍守住「各份時限照剩下秒數傳」。
4. CPU 提示:`+4`、`1` 印;`0`、`+0`、`default`、`+`、`4x` 不印。
5. `_lint_wt_end(handler=False)` 與 `_choice_shard_hold_lint_reg` 收尾;隔離輔助改用 `_ppc_sigint_default`。
6. 保留:S1–S40 綁定測試照舊綠;計劃〈範圍〉5 情況表新增兩列與〈天花板〉、〈實作紀錄〉第 11 點跟實作一致。
