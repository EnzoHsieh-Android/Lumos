severity: major

審查範圍是 r1-pack-test.patch 與 r1-pack-notes.patch,鏡頭是測試與合約、圖譜一致。我在臨時複本改壞 `scripts/lumos`,每次改壞前清過 `__pycache__`,再用 `python3.14 scripts/test_lumos.py -k <名>` 跑對應測試。沒有碰「子程序不再開子程序」那類防遞迴條件。

## T1 子程序少轉傳 `--no-cov`、`--no-compile-check`、`--no-infect`,測試照綠
severity: major
blocking: 是
file: `scripts/lumos:84721`(`_choice_shard_cmd` 的旗標轉傳)。測試在 `scripts/test_lumos.py` 的 `t_choice_kill_shard_slices`。計劃 S3 說「其餘旗標照〈用詞〉的沿用與替換」,〈實作紀錄〉第 4 點又說子程序「也沿用 `--no-infect`」。
具體失敗場景:使用者下 `--no-infect`、`--no-compile-check` 或 `--no-cov`,平行主程序沒轉給子程序。每一份子程序照樣做感染觀測、合批編譯、覆蓋量測,使用者要關的東西沒關。
重現(把轉傳那段只留 `--no-merge`):

```
a += [f for f, on in (("--no-merge", opts.get("no_merge")),) if on]
```

我只在 `-k choice_kill_shard_slices`、`-k choice_kill_parallel_matches_single`、`-k choice_kill_parallel_truncation_warning` 這三個關鍵字各跑一次。結果是 `6 passed, 0 failed`、`6 passed, 0 failed`、`1 passed, 0 failed`。

原因是 S3 測試的 opts 只有 `diff`、`no_merge`、`cov_audit`,只斷言了 `--diff=main..HEAD`、`--no-merge`,以及沒給時 `--no-cov` 不出現。`--branch=`、`--no-compile-check`、`--no-infect` 完全沒出現在測試包裡,`--no-cov` 的出現也沒驗。
建議:`_choice_shard_cmd` 的 opts 給齊所有旗標,逐個斷言有出現。
引句:「+            and a[a.index("--max-mutants") + 1] == str(len(s)) and "--diff=main..HEAD" in a and "--no-merge" in a and "--no-cov" not in a \」

## T2 WHY「停止」行綁的測試守不到它的主題
severity: minor
blocking: 否
file: `r1-pack-notes.patch` 第 46 行的 `[test:t_choice_kill_parallel_interrupt]`。
這行 WHY 的主題是 `RUN` 標記加監看執行緒。我把監看執行緒的 `start()` 改成直接 return,再跑 `-k choice_kill_parallel_interrupt`,結果 `24 passed, 0 failed`。原因是那支測試送的都是直送子程序的訊號,不走監看路徑。真正守這條的是 `stop_file_only_parent`、`parent_killed`、`run_marker_gone`、`stop_during_prep`。
後果:改監看執行緒時,合約測試閘只會去跑 `interrupt` 這支綠燈測試。
建議:把這四支補進該行的 `[test:]`。
引句:「[代價:每份多一條每秒醒一次的執行緒;喊停到子程序察覺最多晚 1 秒] [test:t_choice_kill_parallel_interrupt]」

## T3 S35、S38 聲稱「2 秒內」,斷言是 30 秒、20 秒
severity: minor
blocking: 否
把 `_CHOICE_SHARD_WATCH_SECS` 從 1.0 改成 12.0:
- S35 和 S38 照綠(`stop_file_only_parent` 4 passed、`stop_during_prep` 2 passed)。
- `run_marker_gone` 紅(0 passed, 2 failed)。

所以「看 RUN 的間隔不超過約 2 秒」只被 S39、S40 守住。準備階段(S38)和合併呼叫(S35)沒有緊的時間斷言。這兩案的判準其實是「遠早於 60 秒」,建議把註解的「2 秒內」改成實際判準,或收緊門檻。
引句:「+        check("S38 準備階段刪 RUN → 帶合併標記的程序當場收(遠早於 60 秒)", secs < 20, f"{secs:.1f}s\n{err[-300:]}")」

## T4 S6 條款要求「被截掉的存活行」恰好出現一次,測試改成不列,條款沒改
severity: minor
blocking: 否(未能重現具體改壞)
file: 計劃第 243 行的 S6 條款,對照 `t_choice_kill_parallel_output_relay` 與〈實作紀錄〉第 7 點。
條款寫「含帶過去的、被截掉的」,測試斷言的是 `not rows(_ck_loc(4))`(第 4 行沒有紀錄,所以不列),〈實作紀錄〉第 7 點承認「造不出同時成立的情境」。條款和驗證對不上。建議改條款,或另造情境測。
引句:「S6「範圍含被截掉的存活行」造不出同時成立的情境,只驗帶過去的存活行恰好出現一次」

## T5 S16 後半段在護欄失效時會直接殺掉整個測試程序
severity: minor
blocking: 否
`t_choice_kill_shard_early_signal` 後半段在行程內對自己送 `os.kill(getpid(), SIGTERM)`。我把 `_choice_shard_hold_lint_reg` 的登記拿掉後,`-k choice_kill_shard_early_signal` 回傳碼是 -15,也就是測試程序自己被殺,沒有任何 ✗ 斷言輸出。護欄壞掉時是整支測試程序消失,不是一條紅斷言。切片跑全套時,這會連帶殺掉同一片的其他測試。
引句:「+                _os_mod.kill(_os_mod.getpid(), _sig.SIGTERM)」

## 機器忙時偶發紅的風險
1. **執行時間餘裕**:`t_choice_kill_parallel_interrupt` 實測 66 到 69 秒,上限 180 秒,測試框架自己印「餘裕不足 3 倍」。`t_choice_kill_parallel_parent_killed` 也有一次 68.7 秒。機器更忙時有逾時風險,但我沒實測到逾時。
2. **S39、S40 的時間容許**:判準是「SIGKILL 後 3.5 秒內不再開始新壞法」,監看間隔 1 秒加一條 2 秒的配方,只剩 0.5 秒餘裕。負載很高時可能偶發紅,但我給不出具體重現。
3. **S19 的暫停**:`_time.sleep(1.5)` 只影響同時開跑的程度,不會誤紅,只會讓測試力道變弱。

## 對照紀錄(不是發現)
這些改壞都有被測試抓到,也都是翻紅而不是環境錯:

- **份數上限**:把 `cap = cores // max(1, share)` 改成 `cores // 1` 後,`shares_cap` 紅(`20 passed, 2 failed`)。
- **帳檔短寫**:拿掉 `_ledger_write_once` 的寫入長度核對後,`ledger_short_write` 紅(`3 passed, 3 failed`)。
- **本機帳開檔檢查**:把 `opener=_regular_own_fd` 改成 `None` 後,既有的 `t_gov_split_review2_r1_fixes` 紅(〈實作紀錄〉第 3 點由它守)。
- **帳檔逐段寫**:把單次 `os.write` 改成每 1000 位元組一段後,`t_gate_event_concurrent_append` 紅(`5 passed, 2 failed`),所以 S19 的並行測試確實分得出整行寫和逐段寫。
- **父程序死掉的判法**:監看不看 `getppid`,`parent_killed` 紅,而且 `late=[3, 4, 6, 5, 8, 7]`。
- **管線斷掉的靜默處理**:`_ChoiceShardSafeOut` 的 `write` 不吞例外,`parent_killed` 紅(run 那筆來不及寫)。
- **同號去抖**:`debounce=2.0` 改成 `0.0`,`interrupt` 紅(`22 passed, 2 failed`)。
- **〈實作紀錄〉第 1、2 點的程式碼**:`_choice_shard_hold_lint_reg`、`_ChoiceShardSafeOut` 在 `scripts/lumos` 裡確實存在,說法對得上。計劃裡所有 `[test:]` 指到的函式都在測試檔裡。

筆記格式:新增的 WHY 行都有 `[出處:]`、`[因:]`、`[test:]`,PRIOR-ART、RETIRE-IF、REVISIT 的寫法都符合 CLAUDE.md 前綴表,沒看到缺格子。

臨時目錄已用派工詞指定的那一行刪除。

最嚴重 severity:major;blocking 共 1 條
