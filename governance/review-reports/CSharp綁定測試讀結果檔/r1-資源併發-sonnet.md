severity: major

審查範圍:凍結快照 256 行已逐節讀完,對照主線 `scripts/lumos`(c555d354e 之後的 l3 工作樹)與選擇點那批(l2b 工作樹,HEAD bbba406a7)。量測只用 python3 在臨時目錄做,沒有跑 dotnet。我的臨時目錄已照指定的字面指令刪除。

1. 「借 `_ChoiceCsRun.run`」做不出範圍 1 寫的前綴、不判 `no-reader`、也不登記子程序
severity: major
blocking: 是 — 照字面實作,結果夾前綴會是 `lumos-trx-`、清理掃不到,且平行跑時 Ctrl-C 或出錯會留下 dotnet 孤兒程序。
引句:「`_run_bound_tests` 的 `_one` 工作者建結果夾(整套借選擇點那批的 `_ChoiceCsRun.run`),跑完在刪夾之前用 `_choice_trx_read` 讀一次」
- 前綴對不上:`_ChoiceCsRun.run` 把前綴寫死成 `lumos-trx-`,結果夾由它自己建。範圍 1 卻要求用 `_BOUND_CS_RESULT_PREFIX`,而且「不得以別的既有前綴開頭」。借 `run` 得到的夾,`_isolated_worktree_sweep(repo, _BOUND_CS_RESULT_PREFIX)` 永遠掃不到。要讓前綴對上,必須改選擇點那批的程式。〈落地順序〉依賴項沒列這項改動,也沒說誰改。
- 不判 `no-reader`:`run` 在沒逾時時一律呼叫 `_choice_trx_read`。範圍 1 與 S7 要「先看 `JUNIT_MAX_DEPTH`,不是 int 就不讀結果夾」,`run` 做不到。
- 沒登記子程序:`run` 呼叫 `_kill_run` 時沒有傳 `started=`,所以不經 `_BtProcs`。`bound_tests.parallel` 設 2 到 16 時,`_bt_run_workers` 的 `settle()` 呼叫 `procs.reap()`,但 `procs` 是空的。Ctrl-C 或某個 worker 丟例外後,lumos 結束,自己開在新 session 的 `dotnet test` 程序群組(含 MSBuild 節點、testhost)沒有人收,會跑到各自逾時(單支 180 秒、整套 600 秒)才停。
- 〈現況〉那列只列了 `_ChoiceCsRun` 這個名字,沒列它的 `run` 簽名。
- 這屬於〈審計修正紀錄〉③5 的 O1 範圍,但上面三點是 O1 還沒講到的具體缺口。

file: `scripts/lumos:29815`(l2b,`mkdtemp(prefix="lumos-trx-"`)與 l2b 的 `_ChoiceCsRun.run` 內的 `_kill_run(cmd, cwd, timeout, keep_re=..., extra_env=env)`。
file: `scripts/lumos:78729-78731`(l3,`_one` 傳 `started=procs`)。

2. 平行模式下 Ctrl-C 或出錯會留下結果夾,範圍 1 沒列這條路
severity: minor
blocking: 否 — 殘骸最終由一天後的清理收掉,不會做出壞系統,但文件宣稱的「finally 都刪」不成立。
引句:「結果夾在 `finally` 刪(正常結束、逾時、例外都走這裡)。」
- `_bt_run_workers` 的 worker 是 daemon 執行緒。主執行緒在 Ctrl-C 或第一個例外後呼叫 `settle()`,接著 `raise`,程序隨即結束。
- 此時 worker 裡的 `finally: rmtree` 要和直譯器關閉搶時間,沒有保證會跑到。
- 序列模式下 `_kill_run` 在主執行緒收 `KeyboardInterrupt`,`finally` 會跑,不受影響。
- 規格只列了 SIGTERM、SIGKILL、休眠會留夾,漏了「平行 + Ctrl-C 或出錯」。每次最多留 `parallel` 個夾(上限 16)。每個夾最多約 64MB trx,另加使用者自帶的 collector 產出的附件(例如 coverage)。
- 這些殘骸要等到下一次有 C# 綁定的 `_run_bound_tests` 才會收,收的條件是超過一天。

file: `scripts/lumos:78804-78840`(`_bt_run_workers` 的 `settle` 與 `raise`)。

3. S6 條款的預期值自相矛盾
severity: minor
blocking: 否 — 實作者會立刻發現測試寫不出來,但要自己決定哪邊讓步。
引句:「共用的兩條只跑一次、同一個結果夾,`_choice_trx_read` 被呼叫的次數等於不重複的 `(root, cmd)` 數;逾時、例外那兩次結果夾在 `finally` 被刪」
- 同一個情境裡有一個逾時的 job 和一個丟例外的 job。
- 逾時那次 `_ChoiceCsRun.run` 不讀結果(「逾時那次不讀結果」)。
- 例外那次在讀檔前就已丟出。
- 所以 `_choice_trx_read` 的呼叫次數會小於不重複的 `(root, cmd)` 數,這個預期值不可能成立。
- 另外,範圍 1 寫「結束碼非 0 照舊先判紅,走不到這一步」,但 `_one` 在 rc 非 0 時也會讀結果夾(`_one` 裡不知道 rc 會被丟棄,規格也沒寫 rc≠0 就跳過讀取),白讀最多 64MB。這點會影響 S6 的計數怎麼算。

4. 篩選選不到(結果檔有、零筆結果)沒有對應的原因碼
severity: minor
blocking: 否 — 實作者要自己猜分類,可能讓 RETIRE-IF 的 `no-trx` 計數誤觸發。
引句:「四個原因:`no-trx`(一份可讀的結果檔都沒有)、`over-limit`(碰到上限)、`not-executed`(有結果但綁的那支沒被執行)、`no-reader`(讀取配套沒部署)」
- 實測樣本 `w17` 的 04-filter-nomatch:結束碼 0,有 2 份 `.trx`,各 0 筆 `UnitTestResult`。
- 這是「篩選對不到」最常見的樣子,對應 `_choice_trx_read` 的 `files=2, rows=[]`。
- 它不是「沒有結果檔」,也不是「有結果但綁的沒被執行」(沒有 NotExecuted 的筆)。四個碼都對不上。
- 若實作者歸成 `no-trx`,打錯篩選名就會累積 `no-trx` 事件,誤觸 RETIRE-IF 第二條(同一個 `root` 在 4 個不同日期有 `no-trx`)。
- 〈到期重看〉第一行同樣依賴這個分類。

file: `governance/review-reports/CSharp測試守衛/evidence/w17/files/lib/04-filter-nomatch/trx/`。

5. `_secev_tq()` 的呼叫位置沒定;在 worker 執行緒裡配套壞掉時會並行重載模組
severity: minor
blocking: 否 — 只在配套壞掉的情境發生。
引句:「所以判法是:讀結果夾之前先看 `getattr(_secev_tq(), "JUNIT_MAX_DEPTH", None)` 是不是 int;不是才記 `no-reader`」
- 規格沒寫這個判斷在 `_run_bound_tests` 主流程做一次,還是每個 `_one` 做。
- `_secev_tq()` 在 `sys.modules` 沒有 `test_quality` 時會重呼叫 `_test_quality_load_bundle()`。它會逐檔 `exec` 配套並改寫 `sys.modules`。
- 若放在 `_one`、且 `parallel` 大於 1,配套載不到時每個 worker 都會並行跑一次。
- 應定在 `_run_bound_tests` 進入工作迴圈前判一次。

file: `scripts/lumos:9267-9276`(l2b,`_secev_tq`)與 `scripts/lumos:91710`(l2b,`_test_quality_load_bundle`)。

6. 逾時的後果寫成「記沒跑完」,實際是擋推送的 red;而且關掉節點重用的變慢程度沒有量測
severity: minor
blocking: 否 — 屬已知風險,但敘述與現行判法不符。
引句:「單支逾時(`LUMOS_TEST_TIMEOUT` 預設 180 秒)、整套逾時(`_BOUND_TESTS_WHOLE_SUITE_TIMEOUT` 600 秒)可能先到。處理:五個變數照帶,跟選擇點那批一致(理由是多專案並行建置互踩);逾時照既有判法記沒跑完。」
- 現行判法:`_run_bound_tests` 結果迴圈裡 `if to:` 產生 `red`「超時」,`_bound_tests_check` 把它當 `red-blocked`,是擋推送。
- 〈實務隱患〉卻寫「記沒跑完」,讀者會以為是不擋的狀態。
- 修正關卡 `cmd_loop_fix_check` 在新建的隔離工作樹裡跑,每個 `(root, cmd)` 都要先冷建置。`UseSharedCompilation=false` 加 `MSBUILDDISABLENODEREUSE=1` 會讓冷建置更慢。
- 這代表規格宣稱的「變慢的代價」只有定性、沒有量化。證據只有 `w17` 的玩具方案:冷啟動 4.59 秒,暖後約 1.9 秒,而且沒有開關重用的對照組。
- ⚠ 交編排者:大型方案冷建置超過 180 秒的機率要靠真專案量。規格至少要把「逾時是 red 擋推送,出口是 `--skip --note`」寫實。

file: `scripts/lumos:78770-78776`(逾時判 red)與 `governance/review-reports/CSharp測試守衛/evidence/w17/files/lib/18-warmup-run3/meta.txt`。

量測:結果檔解析資源
- 用 `_TrxStream` 的形狀(不建樹、只收兩個欄位)餵合成的 `.trx`。
- 6000 筆測試約 4.8MB:解析 0.17 秒,記憶體尖峰約 11MB。
- 50000 筆測試約 40MB:解析 1.45 秒,記憶體尖峰約 92MB。
- 依 `w17` 樣本,每筆測試約 1340 位元組,所以單檔 8MB 上限約等於 6000 筆測試、合計 64MB 約等於 5 萬筆。
- 結論:上限是為了保護記憶體,這個解析本身沒有資源問題。有問題的是整套跑、單一測試專案超過約 6000 筆時一律判沒證據(〈實務隱患〉已寫「沒量過」,有 REVISIT)。

逐類風險判斷
- 併發(同機兩次推送):
  - 結果夾用 `mkdtemp` 各自唯一,前綴清理只刪超過一天的夾,兩次推送不會互刪。
  - `bin/obj` 互踩是既有行為。
  - 無新增缺口。
- 資源:見 1、2、5、6。
- 金流、對外送出、不可逆:同意〈實務隱患〉的排除理由。
  - `mkdtemp` 預設權限 0700。
  - 清理只刪自己前綴、超過一天、沒有保留標記的夾。
  - 結果檔不離開本機。
- 圖譜固定席 `Systems/bound-tests-gate` 的 ★INVARIANT★:不影響。
  - 規格仍然是「證不出跑過就擋」,只是換證據來源。
  - 修正關卡、規格閘、`code-loop check` 都經 `_run_bound_tests` 或 `_bound_tests_check`,不繞過它。
  - `guard kill` 不受影響,〈不做〉已寫明。

最嚴重 severity:major;blocking 共 1 條(第 1 條)。
