severity: major

### F1 新測試 `t_skip_once_all_say_and_log` 離單支 180 秒上限太近,慢機器上會判逾時紅
severity: major
blocking: 是
依據: repro: `taskpolicy -b python3.14 scripts/test_lumos.py -k t_skip_once_all_say_and_log`
```
  ✗ TIMEOUT t_skip_once_all_say_and_log: 超過 180s 未結束(調整:LUMOS_TEST_TIMEOUT=<秒>,0=不設限)
7 passed, 1 failed
real 284.90
```
引句:「with ThreadPoolExecutor(4) as pool:」

正常速度單支跑,這支要 84.6 秒,測試執行器自己就印了「餘裕 2x ⚠ 餘裕不足 3 倍」。`t_test_timeout_override_visible` 要 65.8 秒,同樣被標不足 3 倍。

兩支都沒有加進 `scripts/test_lumos.py` 的 `TIMEOUT_OVERRIDE`。同一張表的註解寫著本機約 93 秒的 `t_m2_cluster_gate` 在 CI 連兩次超過 180 秒被砍,CI 機器慢約一倍。照這個倍率,84.6 秒會到約 170 秒,分片同跑時就會越線,`all-green` 不過、合不了。

上面的重現是用 macOS 背景優先權模擬慢機器,比一般 CI 慢得多;我沒有在 CI 上量過。修法是把這支(最好連 S9 那支)登記進 `TIMEOUT_OVERRIDE`,或拆成兩支。

### F2 單支時限打斷不了執行緒池,逾時後仍要等子程序跑完
severity: minor
blocking: 否
依據: repro: `python3.14 -I poolrepro.py`(時限 1 秒,三條執行緒各開一個睡 15 秒的子程序,同樣用 `setitimer` 加 `with ThreadPoolExecutor`)
```
limit=1s, control returned after 15.1s
```
引句:「got = dict(zip(apart, pool.map(play, apart)))」

鬧鐘在主執行緒丟出 `TestTimeout` 後,離開 `with` 會呼叫 `shutdown(wait=True)`,一直等到在跑的執行緒做完。鬧鐘只響一次,所以之後沒有任何上限。

實跑新測試也看得到:
- 設 `LUMOS_TEST_TIMEOUT=20`,整個指令 46.9 秒才結束。
- F1 那次上限 180 秒,整個指令 284.9 秒才結束。

`t_skip_once_all_say_and_log` 的現場裡,`_ns`、`_na`、`_rg`、`_dr` 這幾支叫子程序都沒帶 `timeout`。其中任一個子程序卡住,整輪測試就永遠不結束,而單支時限本來就是為了防這個。`t_test_timeout_override_visible` 的 `go` 有 `timeout=120`,所以只會多等、不會卡死。

修法是讓池裡每個子程序都帶 `timeout`。

### 看過但沒問題的
- **`setitimer` 取代 `alarm`:**
  - `1e-9` 到 `1e-6` 這種極小值實測訊號照樣送達,不會變成不限時。
  - 上限是 86400,不會溢位。
  - `_so_hard_limit` 只看處理函式是不是預設值,行為不變。
  - `test_041` 借鬧鐘用的 `alarm(0)` 與還原,跟 `setitimer` 共用同一個計時器。
  - 巢狀呼叫 `run_with_timeout` 會清掉外層鬧鐘,改前的 `alarm(0)` 也一樣。
- **`_apply_test_timeout`:** 只在有設變數時載一次主程式。
- **收工掛鉤時間:** 關掉的那條路直接返回,比原本省。筆記同步那支只多寫一筆事件。
- **事件檔:** `off` 取代 `ok`,不是多記一筆;只有同一次又逾時或失敗才會有兩筆,所以不會明顯更快把 `ok` 擠掉。檔案上限 512 KB,整份讀入沒有問題。
- **`stop-switch` 標記:** 走 `_cache_dir_under_home`,每次呼叫會清掉超過 7 天的檔,不會一直長。
- **推送記帳:** 一次推多個 ref 會各點名、各記一次,計劃的已知限制寫了點名會重複。每次只多一個 `git rev-parse` 加一行附加寫入。
- **單支跑的結果:** `t_tuning_knobs_ignored_by_gates`(12.0 秒、26 過)、`t_stop_switches_say_so`(13.2 秒、35 過)、上述兩支慢測試在正常速度下全過。

### 圖譜固定席
只就資源面判斷,旋鈕、點名內容等正確性不在我這席。
- **`bound-tests-gate`(★INVARIANT★):** 不影響。逾時仍判紅;`_run_bound_tests` 只換了秒數的讀法,`0` 仍是不限時。
- **`測試執行器`:** 有影響,就是 F1、F2;逾時判紅的行為本身沒被破壞。
- **`掛鉤存活事件`、`回合結束寫法檢查`、`graph-sync-coverage`:** 資源面不影響,理由見上面掛鉤時間與事件檔兩條。
- **`lumos-cli-read`、`測試假綠形態`(★INVARIANT★):** 不影響。這份改動沒有動 search 的排除濾網,也沒有動那些還原翻紅釘。
- **其餘只列名的節點:** 沒有逐篇讀。

我自己的臨時目錄 `/tmp/lumos-seat-work/code-檢查變鬆要講出來-甲/資源-sonnet` 已刪。相關檔案:
- `/Users/enzo/orca/workspaces/lumos-toolchain/quiet-loosening/scripts/test_lumos.py`(`TIMEOUT_OVERRIDE`、`run_with_timeout`)
- `/Users/enzo/orca/workspaces/lumos-toolchain/quiet-loosening/scripts/lumos_tests/test_loosened.py`(第 263、619 行的執行緒池)
