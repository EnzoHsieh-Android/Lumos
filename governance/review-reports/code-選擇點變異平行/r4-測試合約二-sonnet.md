severity: major

整體判斷:自送訊號隔離和這輪新補的兩側案例都站得住。我改壞了 15 處,全部變紅,只有 S30「各份時限照剩下秒數傳」那一處例外:它在 `deadline_env` 子集照綠(F1)。

## 1. 自送訊號掃描

我 grep 了 `scripts/test_lumos.py` 全檔的送訊號與中斷寫法,逐一判斷在哪裡執行。

**在測試程序本身執行的自送訊號:全部走 `_run_body_in_child`。** 四支測試各自把本體交給另開的 Python:
- `t_situation_rule_interrupt` 用 `_thread.interrupt_main`
- `_runner_fanout_signal_handling_body`(對自己送 SIGTERM)
- `_choice_kill_parallel_no_spawn_after_signal_body`(S32)
- `_choice_kill_parallel_abnormal_after_interrupt_body`(S34)

**其餘寫法都不是測試程序自己送自己。**
- 在另開子程序的腳本裡執行:
  - fake maestro
  - `FAKE_SIG_CMD`、`FAKE_HOOK_SIG`
  - `_SRL_SIG2_CHILD`、`_SRL_SIG3_CHILD`
  - `FP_SIG`
  - 139343 附近組出來的 `-c` 子程序
- 對自己開的子程序的 pid 或群組收尾:`_fan_reap`、`_fanout_kill`、`_bt_kill_groups`、`_reap`、`_alive`。
  - `_fan_reap` 有 `if y` 擋掉 pid 0。
  - `_bt_kill_groups` 的 pid 來自測試自己建的 spawned 檔名。

**三處不搬 SIGALRM(run_with_timeout、_guard_hang、`t_drift_m1_review_r2_strict_home_dirs`)站得住。**
- 處理器只丟例外,而且丟在受測呼叫仍在 `try` 或 `with` 之內,護欄失效時結果是紅斷言,不會打斷測試程序。
- `_guard_hang` 還會還原執行器原本的鬧鐘。

我挑了兩支實際改壞驗證:
- **vault 鎖可重入失效。** 把 `scripts/lumos` 的 `if _VAULT_LOCK_HELD.get(k):` 改成 `if False and …`,跑 `t_vault_lock_falls_back`。結果 `✗ ★同一個程序真巢狀拿同一把鎖不會卡死自己★ … 卡住`,只有 1 條紅,測試程序沒被打斷。
- **FIFO 卡住。** 在 `scripts/scenario_probe.py` 的 `_atomic_write_bytes` 對 FIFO 直接 `open(path,'wb')`,跑 `t_probe_boundary_fifth_round_output_edges`。結果 `✗ 沒人讀的 FIFO 不會卡住,換成普通檔 [True]`,1 條紅,其餘 37 條照常。

**自送訊號護欄失效時,測試也是紅斷言。**
- 把 `_kill_run` 的 `except KeyboardInterrupt:` 改成 `except ZeroDivisionError:`(不收群組),跑 `t_situation_rule_interrupt`。結果出現 `✗ ②_kill_run 被中斷 … 子程序群組已收掉`,以及 `✗ …_body 在另開的 Python 跑完 … 回傳碼=1`。
- 把 S34 的 `if not (st.got or main_err is not None):` 去掉 `st.got`,跑 `t_choice_kill_parallel_abnormal_after_interrupt`。結果同樣出現 `✗ …_body … 回傳碼=1`,測試程序沒被打斷。

## 2. 新補的兩側案例逐項改壞

| 改壞(`scripts/lumos`) | 子集 | 結果 |
|---|---|---|
| `_choice_cgroup_cpu_limit` 的 `min(lim, v)` 改成保留第一個讀到的 | `t_choice_kill_shares_cap` | 紅 2 條(自己 4 核/父層 2 核、三層缺檔) |
| 批次布林:`ok()` 的 `type(v) is int` 改成 `isinstance(v, int)` | `t_gov_choice_stats_batch` | 紅 2 條(secs 布林、ran 布林) |
| 批次小數:`ok()` 改成 `type(v) is float` | 同上 | 紅 1 條(base_secs 1.5) |
| `_choice_shard_abn_unrun` 的 `off > size` 改成 `off >= size` | `t_choice_kill_parallel_unrun_count` | 紅(偏移剛好等於帳長) |
| 讀帳改成 `seek(0)` | 同上 | 紅 2 條 |
| 去掉 gate 篩選 | 同上 | 紅 |
| S10 等事件:`_bt_run_workers` 出錯後不呼叫 `settle` | `t_choice_kill_parallel_launch_error` | 紅 3 條 |
| `_bt_run_workers` 出錯後仍繼續派工 | 同上 | 紅 1 條(開過 [1,2,3,4,5]) |
| S30 去掉 `_CHOICE_SHARD_TAIL_SECS` 的扣除 | `t_choice_kill_parallel_deadline_env` | 紅 2 條 |
| S30 `_kill_run` 不再去掉 `LUMOS_CHOICE_SHARD*` 變數 | 同上 | 紅 1 條(環境那條) |

## 發現

## F1 S30 改成看子程序總時限後,「各份時限照剩下秒數傳」在呼叫端沒有守衛
severity: major
blocking: 是
歸因:有證據的修復回歸。我沒有在修前版本實跑,但原斷言的程式碼在 r4-repair-test.patch 裡,是我讀出來的:修前 `secs` 取自 runner 看到的 `LUMOS_CHOICE_SHARD_SECS` 且要落在 (540, 570]。這輪改成只看子程序印的總時限落在 (500, 570],還放寬了下限。

檔案:`scripts/lumos`,`_choice_shard_parent` 內 `one(k)` 的 `secs = _choice_shard_remaining(ms, ck["entry"])`,以及 `_choice_shard_child_env(..., secs)`。

**具體失敗場景。** 兩種改壞,`t_choice_kill_parallel_deadline_env` 都 6 passed,0 failed:
- 呼叫端不扣主程序前置秒數:`secs = ms - _CHOICE_SHARD_TAIL_SECS`。
- 子程序環境傳固定值:`_choice_shard_child_env(…, ms - _CHOICE_SHARD_TAIL_SECS)`。

真跑時主程序前置接近 0 秒,所以 570 落在 (500, 570] 內。直接呼叫 `_choice_shard_remaining` 的單元斷言只驗純函式,管不到呼叫端有沒有用它。

**部分擋得住。** 第一種改壞在 `-k choice_kill_parallel` 跑完整組時,被 `t_choice_kill_parallel_no_time_left` 的 S17 擋下:`✗ S17 其中一份開之前剩不到 1 秒 → 那份不開、它的行算沒跑、rc 2`,實際 rc=0。擋下的是「剩不到 1 秒就不開」那條判斷,不是傳進環境的值。第二種改壞我只在 `deadline_env` 子集驗過。它在整組 `choice_kill_parallel` 裡有沒有別的測試擋得住,我沒收齊:整組在 500 秒上限逾時。這一條未判定。

重現(在臨時複本):
```
python3 -c "改 scripts/lumos 該行" ; python3.14 scripts/test_lumos.py -k t_choice_kill_parallel_deadline_env   # 6 passed, 0 failed
```
建議改法:
- 讓假 runner 在主程序前置階段睡 N 秒再開子程序,斷言子程序印的總時限 ≤ 570−N。
- 或斷言兩份子程序收到的 `LUMOS_CHOICE_SHARD_SECS` 跟 `_choice_shard_remaining` 在開子程序當下的值相符。環境變數現在對測試程序不可見,要改在子程序端記錄。

引句:「真跑:兩份子程序各自印的總時限落在 (500, 570](600 − 30 − 前置秒數),測試程序的環境沒有任何 LUMOS_CHOICE_SHARD* 變數(代碼審 r3 S1、K2)。」

## F2 兩處 SIGALRM 沒有還回執行器原本的鬧鐘
severity: minor
blocking: 否

`t_vault_lock_falls_back_instead_of_giving_up`(約 17254 行)和 `t_drift_m1_review_r2_strict_home_dirs`(約 100764 行)都先 `signal.alarm(n)` 取代、結尾 `alarm(0)`,沒有像 `_guard_hang` 那樣還原。測試剩下的部分失去執行器的逾時,範圍小。vault 那處丟的是 `TimeoutError`,屬於 OSError,若受測碼在該位置有 `except OSError` 會吞掉。這次改壞實測沒發生,而且受測碼自己有 60 秒上限,所以最壞是等 60 秒,不是無限卡住。

引句:「_old = _sig.signal(_sig.SIGALRM, _boom)」

## 對照紀錄與未驗範圍
- 修復效果的行為證據是上表的改壞實跑,每格都是同一案例改壞後的紅綠。修前版本我沒有逐項跑,歸因只靠材料內的斷言文字。
- S30 的 scrub 側(測試程序環境沒有 `LUMOS_CHOICE_SHARD*`)已確認會翻紅,見上表。
- 未驗:S5 的 `_choice_shard_env` 兩端值(1 與十位數)。我依派工禁令沒有改壞防遞迴條件。`PYTHON_CPU_COUNT` 的 `+4`、`+0` 判定我沒改壞,只看了斷言。
- 暫存目錄已用派工詞指定的那一行刪除指令清掉。我在 `m_kr_int` 的測試裡留下過一個 `sleep 30` 孤兒,會在 30 秒內自己結束。

最嚴重 severity:major;blocking 共 1 條
