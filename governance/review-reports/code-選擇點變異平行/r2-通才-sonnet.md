severity: clean

我讀了 r2-repair-code.patch 全部六處修補,並對照整個函式讀過。我另外載入修前 5c479c7c1 與修後 50fe9fdcb 的 scripts/lumos 各跑一次。沒找到可以舉出具體失敗情境的缺陷。

## 對照紀錄(不是發現)

**1. 歸一批各份湊齊檢查 `_gov_choice_shards_complete`。修復有效。**
- 引句:「批次的各份 shard 湊不齊 1..N(_gov_choice_shards_complete)時那批的 _net 是 None。」
- 做法:用同一組 `_gov_choice_merge_batches` 的輸入,兩版各跑一次,輸出的 `_net` 如下。

| case_source | input | expected | before | after |
|---|---|---|---|---|
| 自造 | 缺一(只有 1/2) | None | 9.8 | None |
| 自造 | 重複(1/2 兩筆) | None | 4.9 | None |
| 自造 | 沒有 shard 欄 | None | 4.9 | None |
| 自造 | N 不同(1/2 與 2/3) | None | 4.9 | None |
| 自造 | 全齊(1/2 加 2/2) | 4.9 | 4.9 | 4.9 |
| 自造 | 單份 1/1 | 9.8 | 9.8 | 9.8 |

- 歸因:原問題是有證據的原有漏查。缺份時修前淨秒數被高估(9.8,全齊是 4.9);修後缺份、重複、沒 shard 欄、N 不同都回 None,全齊與單份 1/1 不變。
- 呼叫端:`_gov_choice_count_run` 只收非 None 的 `_net`,所以 None 是安全的退出路徑。

**2. `_lint_wt_begin(handler=False)` 與 `_choice_shard_hold_lint_reg`。正常路徑仍成立。**
- 引句:「_lint_wt_begin(handler=False)   # 只建登記、不換 SIGTERM 處理器」
- 另一個直接呼叫端 `_choice_ck_lint_scan` 有 `own = _LINT_WT_REG is None` 的保護,不會蓋掉子程序的延後模式處理器。`_lint_new_cli_worktree` 的呼叫沒帶新參數,預設 `handler=True`,行為與修前相同。
- `-k choice_kill_shard` 跑完 26 passed、0 failed,其中含 `t_choice_kill_shard_early_signal`(掃描中收到 SIGTERM)。
- 歸因:修前的缺陷在登記表字典另寫一份,沒有走 `_lint_wt_begin`;修後共用同一處建立。
- 我沒有做拿掉守衛的變異驗證(不准改 repo),所以「`handler=True` 時哪條測試會紅」未判定。

**3. `_kill_proc_group` 的註解更新。**
- 只改註解,沒有行為變動。
- 退回路徑在這個情境下可行:子程序沒開新 session,`killpg(pid)` 找不到群組會丟 `ProcessLookupError`,於是改殺直接子程序。

**4. `_config_block` 與 `_CONFIG_UNREADABLE`。**
- `_parallel_knob` 與 `_choice_kill_share_cpus` 共用同一個讀法,「讀不了」都不出聲、各自照預設。
- `_choice_kill_share_cpus` 拿到哨兵物件時,`isinstance(ck, dict)` 為 False,回預設值,正常。

**5. `math.isfinite(max_seconds)`。**
- 呼叫鏈上 `--max-seconds` 由 argparse 的 `type=float` 解析,不會出現 `math.isfinite(10**400)` 的 `OverflowError`(該例外我實測確認會發生,但這條路徑碰不到)。
- nan 與 inf 被擋下,說明文字也已同步。

**6. 其餘兩處。**
- 剩餘時間不足 1 秒的訊息只是改文字,`return 2` 不變。
- 記憶體提醒句只是補一句尾註。

## 三問回答
- 問①(原問題的修復效果):統計份數檢查有上面表格的兩版同案例對照證據。其餘五處是旗標、訊息與註解,沒有可前後對照的行為,為未判定。
- 問②(修補處的相鄰路徑):`-k choice_kill_shard` 26 passed。`-k gov_choice` 6 passed。`-k choice_kill_parallel` 我送進背景跑,收尾前沒有等到結果,為未判定。
- 問③(新發現的同案例前後結果):沒有新發現。

未驗範圍:併發類題目與跨批時間窗切開同一批的情形。後者我沒有舉出具體失敗情境,依抑噪紀律不列。

最嚴重 severity:clean;blocking 共 0 條

## 補充(同席後續訊息原文)

背景跑的 `-k choice_kill_parallel` 已經跑完,158 passed、0 failed。我上一輪寫「未判定」的問②這一項,現在補成已判定。
