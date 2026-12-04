severity: major

我的實驗都在臨時複本 `/tmp/lumos-seat-work/code-選擇點變異平行/測試合約二-sonnet/repo`(凍結版 3b10b4558)裡做,repo 沒有動。每次改壞前都清了 `__pycache__`。

## G1 `t_choice_kill_parallel_abnormal_after_interrupt`(S34)在行程內對測試程序自己送 SIGINT,護欄失效時整支測試程序被中斷
severity: major
blocking: 是
file: `scripts/test_lumos.py` 的 `t_choice_kill_parallel_abnormal_after_interrupt`
歸因:有證據的原有漏查。這支測試的形狀兩版相同,上一輪只把 S32 搬進子程序(`_run_body_in_child`),沒搬 S34。

失敗場景:主程序的訊號處理器沒裝上時,`popen` 替身裡的 `os.kill(getpid(), SIGINT)` 會變成 KeyboardInterrupt,從 `_bt_run_workers` 一路冒出測試函式。這是 BaseException,不是紅斷言,測試程序整個結束。同一片裡其他測試也一起沒跑完。

重現:
- 改壞:在複本的 `_situation_rule_handlers_install` 開頭加 `return saved`(不裝處理器)。
- 指令:`python3.14 scripts/test_lumos.py -k abnormal_after_interrupt`
- 結果:`EXIT=130`,出現 KeyboardInterrupt traceback(`_ckp_parent` → `_choice_shard_parent` → `_bt_run_workers` → `th.join`)。沒有 ✗ 斷言,測試程序本身被打斷。
- 對照:S32 本體已在子程序跑,同類改壞只會變成一條紅斷言。

建議:比照 S32,把 S34 本體包進 `_run_body_in_child`。
引句:「        if env.get("LUMOS_CHOICE_SHARD", "").startswith("2/"):
+            _os_mod.kill(_os_mod.getpid(), _sig.SIGINT)」

## G2 `t_choice_kill_parallel_unrun_count`(S37)沒驗「只讀開跑時偏移之後的帳」
severity: major
blocking: 是
file: `scripts/test_lumos.py` 的 `t_choice_kill_parallel_unrun_count`,對應 `scripts/lumos` 的 `_choice_shard_abn_unrun`
歸因:有證據的原有漏查。修補沒碰這支,兩版相同。

失敗場景:條款說「沒跑 = 分到的行 − 這批新增的判定事件」。測試的 `pre_ledger` 是三行 `{"gate":"x","kind":"y"}`,沒有 file 和 fp。偏移之前其實沒有任何會命中這份分到的行的舊判定。把 `fh.seek(off)` 改成 `fh.seek(0)`,舊紀錄就會被算成「這批已判」,沒跑數少算,測試照綠。
真實情境:同一行前一次已記過 killed,這次那份異常結束,訊息會少報沒跑數。

重現:
- 改壞:`fh.seek(off)` 改成 `fh.seek(0)`。
- 指令:`-k parallel_unrun_count`
- 結果:`2 passed, 0 failed`(改壞後仍全綠)。

建議:`pre_ledger` 放一筆 `file`、`fp` 命中第 2 份分到某行的舊 `choice-kill` 判定(例如 fp4 killed)。預期「沒跑 3」不變,seek(0) 版會變成 2 而紅。
引句:「    pre = '{"gate": "x", "kind": "y"}\n' * 3」

## G3 S37 沒驗 gate 篩選
severity: minor
blocking: 否
失敗場景:拿掉 `d.get("gate") == _CHOICE_KILL_GATE` 後測試照綠(`-k parallel_unrun_count` 為 `2 passed`)。測試事件的 gate 全是 choice-kill。
建議:補一筆 gate 不同、kind 同為 choice-kill、fp 命中的事件。
引句:「        return dict({"ts": "2026-12-03T10:00:00", "commit": "c", "gate": "choice-kill", "kind": kind, "hard": False, "nodes": [], "note": "x",」

## G4 S10 新增的 `_bt_run_workers` 時間斷言在機器忙時可能偶發紅
severity: minor
blocking: 否
失敗場景:第 2 件只睡 0.3 秒,就要看到第 1 件(`two.wait` 返回後才 raise)已把 errs 設好。機器忙到第 1 件的執行緒 0.3 秒內沒被排到時,第 2 條工作者會多取 3,`sorted(started) == [1, 2]` 偶發紅。這個我沒有實測,只是從寫法推論。
建議:第 2 件改成等「errs 已寫入」這個事件再返回,不要靠睡眠。
引句:「        two.set()
+        _time.sleep(0.3)」

## 已驗正向主張(抽查改壞,都有真的翻紅)
修補者自報的 7 處判等價,我這半沒碰到,未判定。

| 改壞(複本) | 指令 | 結果 |
|---|---|---|
| `_bt_run_workers` 的 worker 出錯後不停派新工作 | `-k parallel_launch_error` | S10 共用等待那條紅,`開過=[1, 2, 3, 4, 5]` |
| 去抖改成不看同號,2 秒內任何訊號都吞 | `-k parallel_interrupt` | S8 去抖只吞同號那條紅,`[SIGINT] []` |
| 合計時拿掉 `tot["interrupted"]` | `-k parallel_rc_merge` | S15 interrupted 那條紅,rc=0 |
| 異常判斷拿掉 `r["rc"] < 0` | `-k parallel_shard_crash` | S9 SIGKILL 那條紅,rc=0 |

自送訊號的檢查:
- S16 的「寫 run 前自送 SIGTERM」和 S32 本體(`os.kill` 在 `popen` 替身裡)都在子程序跑,護欄失效時會變成非零回傳碼和紅斷言。
- 只有 S34(G1)沒搬。
- S35、S39 的訊號是對自己開的子程序送,不會殺到測試程序。

三問答覆:
- ①原問題的修復效果:四個抽查案例的改壞都翻紅,是有行為證據的。G1、G2 屬原有漏查,不是修補回歸。
- ②相鄰路徑:S8、S9、S10、S15 的正常和錯誤路徑在抽查範圍內成立。
- ③新發現的同一案例修前修後:G1、G2 在修前版的形狀相同,我沒另外載入修前版跑,歸因寫「原有漏查」是依 diff 形狀判斷。

未驗範圍:S13、S17、S22、S30、S35、S38 到 S40 只讀碼,沒有改壞實跑;S36 的 `_ChoiceShardWatch` 單元條件也只讀碼。

我的 G1 至 G4 實驗另開了一個 `gctl-run-rt6iwjo3` 暫存目錄,在 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-rt6iwjo3`(測試紅時保留的現場),沒有清掉。收尾只准跑派工詞那一行,所以請編排者處理。確認沒有程序開著之後,用字面絕對路徑刪。臨時工作目錄已刪。

最嚴重 severity:major;blocking 共 2 條
