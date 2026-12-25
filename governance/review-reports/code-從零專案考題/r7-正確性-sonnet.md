severity: major

上一輪的重大問題(忽略 INT 的環境下按停測試誤紅)已經修好。但同一支考題自測還有另一個時間競態,機器忙時會誤紅;修補前就有,不是這次修補造成的。

### F1 關終端/停止測試在程序收完的瞬間查死活,機器忙時誤紅
severity: major
引句:「"t_closing_the_terminal_stops_everything", "t_stopping_catches_late_starters"),」

- **位置**:`governance/eval/route-benchmark/selftest.py` 的 `_stop_a_run`,第 390–392 行。
- **失敗場景**:
  - 主程序用 SIGKILL 收掉整組後,只等直接子程序(`sh`)。裡層的 `sleep 40` 要由系統另外回收。
  - 測試在 `p.wait()` 之後立刻用 `os.kill(pid, 0)` 查一次,不重試。還沒回收完的程序也算「活著」,於是回報 `(1, False, 碼)`。
  - 探針裡被判活著的 pid,緊接著用 `ps` 查就已經消失,所以不是真的漏收程序。
  - 第 392 行的補殺 `os.kill` 沒接 `ProcessLookupError`。程序若剛好在查完到補殺之間消失,整支自測會丟例外。這一點是讀碼推得,我只在自己探針放大時間差時撞到過。
  - 同檔的 `t_nothing_waits_forever` 對同一件事有重試 50 次、每次 0.1 秒,這裡沒有。
- **影響**:`t_route_benchmark_broken_is_not_clean` 偶發紅,會擋推送或 CI。我只在本機 macOS、負載約 17 以上時看到;CI 的 Linux 上沒驗。
- **修法方向**:查死活改成短暫重試,補殺時忽略 `ProcessLookupError`。
- **歸因:有證據的原有漏查**。`_alive` 加上 `_heed_signals` 到 `t_reviewer_leaves_no_transcript` 之前這幾段,`4ce05160` 與 `5b27f79f` 做 `diff` 完全相同。修前版本跑同一支探針一樣紅。

依據: repro: `python3.14 scripts/test_lumos.py -k t_route_benchmark`(放背景,重複跑);`python3.14 -B selftest.py`(重複跑)
```
tlbg2 rc=1  FAIL t_closing 建置時收到 SIGHUP、SIGHUP:(1, False, 129)   → 5 passed, 1 failed
full4 rc=1  FAIL t_closing nohup 開的不理會關終端:(1, False, 143)
修前版本探針:RED 建置 ['SIGTERM'] (1, False, 143) [(47913, '', 'gone_after=0.000', False)]
  兩支探針各 317 次,分別紅 2 次與 4 次
修後版本探針:RED 建置 ['SIGHUP', 'SIGHUP'] (1, False, 129)  (260 次紅 1 次)
```

### F2 卡住指令的測試假設外層 shell 一秒內一定寫得出 pid 檔
severity: minor
引句:「"t_nothing_waits_forever", "t_two_unlike_runs_are_named", "t_only_asked_is_not_caught", "t_report_says_what_is_missing",」

- **位置**:`governance/eval/route-benchmark/selftest.py` 第 263–268 行。
- **失敗場景**:`stacks.finish(..., limit=1)` 到時就把整組收掉,接著直接 `pid.read_text()`。`sh` 若超過 1 秒才起步,檔案不存在,整支自測丟例外。
- **實測範圍**:只用人為放慢的 `sh` 重現。實際忙碌時(負載看過 60 以上)沒自然撞到。
- **歸因:未判定**。我沒有在修前版本跑這一例;修補差異沒有動到這段。與這次修補無關。

依據: repro: 在 `PATH` 前面放一支 `sleep 1.3; exec /bin/sh "$@"` 的假 `sh`,再跑 `selftest.py t_nothing_waits_forever`
```
FileNotFoundError: [Errno 2] No such file or directory: '…/tmp/tmpljdrkzfm/外層也卡住'
```

### 各環境實跑結果(修後 `5b27f79f`)

| 環境 | `selftest.py` | `-k t_route_benchmark` |
|---|---|---|
| 前景 | 3 次綠 | 2 次綠 |
| `&` 背景 | 3 次綠 | 2 次,紅 1(F1) |
| nohup | 3 次綠 | 2 次綠 |
| 忽略 INT/HUP/TERM | 3 次綠 | 2 次綠 |
| 背景加忽略 INT/HUP/TERM/QUIT | 1 次綠 | 沒跑 |
| 機器忙(同時跑 3 支探針) | 整組 6 次,紅 1(F1) | 沒另跑 |

另外開過一次 18 個忙碌程序(55 秒自行結束),期間跑探針 121 次,沒紅。

### 回答三問
1. **原問題修好了嗎:修好了。**
   - 修前的自測在 `trap '' INT HUP TERM` 下跑 `t_holdout_run_leaks_nothing_and_leaves_a_record`,3 次都紅在「記到一半按停:沒停」;同一支在前景是綠的。
   - 修後在同樣的忽略環境跑這支與新拆出的 `t_holdout_trouble_never_shows_the_cause`,3 次全綠。
2. **修補處的其他路徑:在跑過的案例裡仍成立。**「證明過期就不跑」「審到一半壞掉紀錄仍有版本」「按停不印原錯誤」都在上表的整組裡跑過。沒跑建置,也沒跑 `run.py` 完整流程。
3. **新發現在修前、修後的結果**:F1 兩版都紅;F2 只驗了修後。

**新測試在修前會紅**(修後的 `selftest.py` 配 `4ce05160` 的主程式):
- `t_holdout_trouble_never_shows_the_cause` 紅在「紀錄寫不進去也不講」。
- `t_changed_tool_is_named` 紅在「改過要標」,接著因沒有 `version_text` 丟 `AttributeError`。
- `t_changed_tool_is_named` 在全域設定強制簽章(簽章程式設成 `/usr/bin/false`)時仍綠。

**讀碼看到的其他固定時間依賴**(沒撞到紅,不列發現):
- `_stop_a_run` 等 pid 檔與 `p.wait` 各 30 秒。
- `t_stopping_catches_late_starters` 要求 5 秒內。
- `_rb_run` 給整組 120 秒,目前「沒跑成不當成乾淨」那組約 10 秒。

**範圍與偏差**
- 只答指定的這一題;manifest、固定席筆記與角色卡沒有逐條判。
- 部分探針是在負載 26–38 時開跑的,沒有等到 20 以下;期間負載最高看到 88,當中也有別人的工作。
- repo 的 `git status` 前後相同,我自己的臨時目錄已刪。
