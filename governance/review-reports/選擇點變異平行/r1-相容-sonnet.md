severity: major

我只讀了 repo 和快照,沒有開臨時目錄、沒改任何檔,所以沒跑刪除指令。分三塊查:設定沒開時的輸出,既有測試會不會紅,治理帳多筆 run 對讀者的影響。

## K1 gov --stats 只處理了「呼叫次數」和「耗時」,同批多筆 run 還會讓其他數字算錯
severity: major
blocking: 是

計劃第 8 點只改兩個數:呼叫次數 N 照 `batch` 去重,耗時取同批 `secs` 最大值。但 `_gov_choice_count_run` 對每一筆 run 都會做三件事,計劃沒處理:

- **「沒有可用壞法」那行:** 「沒有可用壞法 N 行(最新一次 run)」靠 `c["exhausted"] = ck["exhausted_n"]` 取帳上最後一筆。平行時每份的 `exhausted_n` 只算自己那疊,所以只會顯示最後寫帳那份的值,其他份被丟掉。單份時這個數是整批的。
- **「改動行中位數」和「有壞法的行中位數」:** `res["changed"]` 與 `mutant_lines` 是整個範圍的值,不受 `--only` 影響,所以同批 N 筆 run 的值相同。這些中位數是逐筆 append 後取中位,一個平行批次會被算 N 次,偏向平行批次。
- **S12 的測試只釘次數和耗時:** 其他兩項沒有測試,照字面實作會綠。

這些數字是改動選擇點計劃 REVISIT 2027-01-15 要讀的。

file: `scripts/lumos:18525`(`_gov_choice_count_run`)
file: `scripts/lumos:18659`(`_render_gov_choice_compile` 讀 `c["exhausted"]`)

建議改法:
- 同批的 run 收成一筆再計數。`exhausted_n` 同批加總,`changed` 和 `mutant_lines` 同批取一次。
- 在 S12 加案例:同批兩份、`exhausted_n` 各 1 和 2,預期顯示 3。

引句:「同一個 `batch` 算一次、那一次的耗時取同批 `secs` 最大值;沒有 `batch` 的舊帳每筆各算一次」

## K2 共用解析函式改名或改簽名,會讓既有測試紅,S11 的清單也不全
severity: minor
blocking: 否

`t_bound_tests_parallel_repo_config_valid` 直接呼叫 `_load_lumos_inproc()._bound_tests_parallel(root)`,只傳一個參數。計劃說「改成收區塊名的共用函式」,沒說保留單參數入口或預設值。照字面把區塊名設成必填,這支測試會 TypeError 轉紅,計劃沒列。

S11 說「原有的同時跑條款照綠」,卻只列四支測試。同樣守這段的下面幾支沒列:
- `t_bound_tests_parallel_interrupt_reaps`:抽出共用函式後,出錯與中斷時的收尾函式有沒有接對,主要靠它和 slow_spawn 驗。
- `t_bound_tests_parallel_slow_spawn_reaped`:同上。
- `t_bound_tests_parallel_config_values`:S1 的 bound_tests 逐字不變條款靠它。
- `t_bound_tests_reap_deadline_not_reset`:同上。

其餘既有同時跑測試都是行為測,不釘內部結構,抽函式不會讓它們紅。

file: `scripts/test_lumos.py:69572`

建議改法:
- 計劃寫明保留 `_bound_tests_parallel(repo_root)` 單參數入口,內部轉呼叫共用函式。
- S11 補上上面四支測試。

引句:「做法是把 `_bound_tests_parallel` 改成收區塊名的共用函式,合約測試閘照舊用 `bound_tests` 呼叫、輸出逐字不變」

## K3 「讀不到資源就印原因」沒說要不要先看設定值,預設關的專案可能多出輸出
severity: minor
blocking: 否

〈範圍〉1 寫「任一讀不到……或在 Windows 上 → 1 份並印一行原因」,沒限定設定值要 ≥2。份數純函式的輸入裡設定值只是其中之一,S2 也只測「回 1 並給出原因」。

照字面實作,主程序若無條件呼叫份數函式再印原因,預設關的專案(Windows,或 `os.sysconf` 讀不到)每次 choice-kill 都會多一行。`share_cpus`、`share_mb` 不合法時的提醒,同樣沒限定要 `parallel` ≥2 才出。

S13 只測「沒有 `choice_kill` 區塊」,蓋不到下面兩種情形:
- 區塊存在但 `parallel` 是 1 或沒寫。
- 區塊只有 `share_cpus` 之類的鍵。

本機實測 macOS 的 `os.sysconf("SC_PHYS_PAGES")` 讀得到,所以這台不會踩到,但 Windows 與容器會。

建議改法:
- 寫明「設定值解析成 1 就不讀資源、不印任何一行」。
- S13 補一個「`choice_kill: {}`、`parallel: 1`、只有 `share_cpus`」的案例。

引句:「任一讀不到(Windows 沒有 `os.sysconf`、`cpu_count` 回 None、讀數出錯)或在 Windows 上 → 1 份並印一行原因」

## K4 〈實務隱患〉說各份開頭會清殘骸,實際 choice-kill 走的路徑不清
severity: minor
blocking: 否

計劃用「各份開頭的清殘骸只清超過一天的」,來說明兄弟份同時開不會互相清掉工作樹。實際上 choice-kill 經 `cmd_guard_kill` 呼叫 `_isolated_worktree(proot, ghead, "lumos-kill-", keep=keep_worktree, ...)`,沒傳 `sweep_repo`,不清殘骸。只有修正關卡(`_FIX_CHECK_PREFIX`)才傳。

這樣兄弟份互相誤清的風險更低,結論沒錯。但文字描述了不存在的行為。實作者照這句往 guard kill 加清殘骸,就會改動現行單份路徑。`_isolated_worktree` 的 docstring 寫明「guard kill 不清,行為不變」,而計劃另一處說「完全不改 `cmd_guard_kill`」。

file: `scripts/lumos:28801`(`_isolated_worktree` docstring)
file: `scripts/lumos:29172`

建議改法:把那句改成「choice-kill 與 guard kill 現行不清殘骸,平行不新增清掃」。

引句:「各份開頭的清殘骸只清超過一天的,同時開的兄弟份那時只建了幾秒」

## K5 平行模式的輸出管道與統計行跟單份不同
severity: minor
blocking: 否

這只影響開了平行的呼叫,預設關不受影響。

現行單份把警告和中斷訊息送標準錯誤,例如「中斷:判定完整的壞法已記帳……(rc 2)」和 `⚠ … 算不出選擇點`。平行時各份的標準輸出與標準錯誤合成同一條管線,全部由主程序印到標準輸出。呼叫端若用 `2>` 分流,或用「標準錯誤有沒有字」判斷中斷,在平行模式會失效。

主程序的合計行只有殺掉、存活、跑不出結果、沒跑,少了單份「統計」行的耗時,這是人判斷實際加速最直接的數字。

每份各自印一次的行會重複 N 次(加上主程序自己掃描時又一次):
- `算不出選擇點` 的警告。
- 「下一步:提交治理帳」。

查證過沒有任何程式或 skill 解析 choice-kill 的標準輸出,也沒有 `--json`,所以沒有機器讀者會壞。

建議改法:
- 計劃註明平行時 stderr 併入 stdout,是刻意的行為差異。
- 合計行補上整批牆上秒數。
- 重複的警告和「下一步」只讓第 1 份印,或由主程序統一印。

引句:「標準輸出與標準錯誤合成一條管線,環境加 `PYTHONUNBUFFERED=1` 與上面兩個變數」

## 對照紀錄(不是發現)

以下項目查過,沒有問題。
- **治理帳新欄位:** `shard` 目前不在任何帳的欄位裡。`batch` 已被 stop-lint 事件以字串型別寫過(`scripts/lumos:44873`),登記成字串型別與現有事件一致。帳裡沒有任何非字串的 `batch`,測試 ⑦b 的「型別對的行數不變」不受影響。舊版 reader 讀帳時會忽略未知欄位。
- **去重鍵:** `_render_gov_stats` 的去重鍵含 `token`,run 的 `token` 是 `secrets.token_hex(8)`,所以每份的 run 不會被折成一筆。
- **既有 gov 測試:** S22 這類現有 gov 統計測試用沒有 `batch` 的 run,走「舊帳每筆各算一次」那條,結果不變。
- **run 事件的讀者:** 只有 `gov --stats`。處置閘、推送前選擇點閘、代碼審通過前預判(`scripts/lumos:75819` 與 `83484` 附近)只讀每個壞法那筆的判定,以 `(檔, 行指紋)` 為鍵,各份的行不重疊,所以多筆 run 不影響它們。
- **`--json`:** choice-kill 沒有 `--json`。計劃完全不改 `cmd_guard_kill`,`t_guard_kill_json_purity` 與 `t_guard_kill_rc_precedence` 的守衛面不動。
- **預設關的主路徑:** 沒有新旗標,份數為 1 時照現行單份路徑,既有 `t_choice_kill_*` 不受影響。`t_choice_kill` 系列裡釘 `_situation_rule_signals` 只被呼叫一次的測試(`scripts/test_lumos.py:147915`),在單份呼叫不傳 `st` 的前提下不變。
- **子程序參數:** `--cov-audit 0` 被 `_choice_kill_args` 接受。`--only` 在子程序裡不走「守的測試沒變就帶過去」,主程序已先分出 carried,兩邊一致。

最嚴重 severity:major;blocking 共 1 條
