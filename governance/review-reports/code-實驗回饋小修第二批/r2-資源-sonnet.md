severity: clean

資源鏡頭沒有 blocker、major 或 minor 發現,下面是量到的數字。我在 `git clone --shared` 的複本裡量:修補前 d1c054db0,修補後 b8aeb7d6f。做法是在行程內把 `_vendored_state` 和 `git` 子程序包起來計數,兩邊用同一個消費專案夾具(只改 app/Foo.kt,或另外改 hook 與指紋清單)。

**1. `_vendored_state` 與 git 次數、秒數**

每個工具檔狀態查一次約 35 個 git 子程序,清單上 34 支加一份 manifest。

| 情境 | 修補前 | 修補後 |
|---|---|---|
| 小改動閘,改動碰到 hook | 狀態 4 次、git 141 次、2.38s | 狀態 2 次、git 71 次、1.17s |
| 小改動閘,沒碰到工具檔 | 0 次、git 1 次 | 0 次、git 1 次 |
| 新增告警閘 `_lint_new_tools`,碰到 hook | 狀態 2 次、git 73 次、1.29s | 狀態 2 次、git 73 次、1.26s |
| 新增告警閘 `_lint_new_tools`,沒碰到工具檔 | 0 次、git 3 次 | 0 次、git 3 次 |
| `_pitfall_diff_collect`(推送前分級) | 狀態 2 次、git 88 次 | 狀態 2 次、git 87 次 |

- 小改動閘裡 `_sc_judge` 的重算確實省掉了,修補宣稱的效果成立。
- 沒碰到工具檔時一次狀態都不算,跟修補前一樣。我另外確認過,改動沒碰工具檔名的捷徑在 `_small_change_check` 這條路上沒有漏算。
- 新增告警閘本來就只算一次,所以沒變。
- 每道閘各自重算一份,不共用。碰到 hook 的推送,三道閘各算 2 次狀態,合計 6 次,約 3.7s。
- 修補只把小改動閘從 4 次省到 2 次。單人依序操作下這是秒級,不構成缺陷,也不是修補造成的。
- 夾具的 `lint.json` 格式我沒配對,`_lint_new_tools` 提早丟出 `KeyError('report_only')`。狀態與 git 次數是在丟出前量到的,不影響上表。

**2. 單支測試秒數**(用 `-k <完整名>` 跑,各自 0 失敗)

| 測試 | 修補前 | 修補後 |
|---|---|---|
| `t_small_change_skips_vendored` | 34.8s | 24.4s |
| `t_small_change_vendored_state_once`(新) | 不存在 | 5.1s |
| `t_seat_check_lone_surrogate`(新) | 不存在 | 7.0s |
| `t_lint_new_diff_accepts_empty_tree`(新) | 不存在 | 3.6s |

- 新測試的時間預算餘裕都在 26 倍以上,舊測試 `t_small_change_skips_vendored` 還快了約 10s。
- 另外量了 `t_lint_new_skips_vendored`,13.1s。

**3. `_seat_check_say` 的備援會不會讓大輸出印兩次**

不會。我餵 8,000,000 字加一個孤立代理字元,輸出剛好 8,000,007 位元組,內容只出現一次,耗時 0.01s。嚴格編碼的 `print` 在編碼階段就丟例外,還沒有寫出任何字元。

**4. 暫存與子程序**

- 測試跑完沒留下 `gctl-*`,`$TMPDIR` 與 `/private/tmp` 都是 0 份。
- 沒有殘留的 `test_lumos` 子程序。
- 我的臨時目錄 `/tmp/lumos-seat-work/code-實驗回饋小修第二批/r2-資源-sonnet` 刪前 `lsof +D` 確認沒有程序開著,已用字面絕對路徑刪除。

最嚴重 severity:clean;blocking 共 0 條
