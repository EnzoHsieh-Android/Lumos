severity: major

## A1 `_BtProcs` 的「不准再開」旗標會讓第一段 TERM 變成 `_BtStopped` 例外或 SIGKILL
severity: major
blocking: 是

計劃要在 `_BtProcs` 加 `send(訊號)`,並讓它順便立「不准再開」旗標。但現有 `_BtProcs` 的旗標只有 SIGKILL 一種收法,兩段停止的第一段是 TERM,兩者語意相反。

- `launch` 看到旗標已立就丟 `_BtStopped`。
- 旗標在 `popen()` 進行中才立,等 `popen()` 回來時,`launch` 會直接 `_kill_proc_group(proc)`,也就是 SIGKILL 整個程序群組。

file: `scripts/lumos:76497-76512`(`_BtProcs.launch`)。`_kill_proc_group` 在 `scripts/lumos:28880`,只送 SIGKILL。

失敗場景:
- 第一個 SIGINT 到的時候,若有一份還沒登記完或還沒開(N 條工作執行緒是同時開的)。
  - 該份被 SIGKILL。子程序沒機會走它自己的 TERM 收尾(收測試群組、收工作樹、記 interrupted 的 run),留下工作樹與 Gradle 殘骸,也沒有帳。
  - 或是該條執行緒丟 `_BtStopped`,被抽出的共用等待函式當成「開子程序就丟例外」。主程序跑〈範圍〉6 第二案,先做兩段停止再把 `_BtStopped` 往外丟,使用者看到 traceback,不是 rc 2。
- 現行合約測試閘裡 `_BtStopped` 只會在主流程已經要丟別的例外時才出現,所以沒有這個問題。choice-kill 在延後模式下第一個訊號不丟例外,這兩種語意第一次碰在一起。

建議:
- 不要重用 reap 的旗標。要嘛 `send` 另立「正在 TERM」旗標,讓 `launch` 在此旗標下仍照開並同步補送一次 TERM,不走 SIGKILL。要嘛明寫 `_BtStopped` 在 choice-kill 這條路被吞成「這份沒開、算中斷」。
- 在〈範圍〉4 寫明 `launch` 在 `send` 之後的行為,並加一條「第一個訊號搶在某份開出來之前」的條款。

引句:「對每支已登記、還沒結束的子程序本身(不是程序群組)送那個訊號」

## A2 治理帳統計只改了呼叫次數與耗時,其他 run 欄位的讀法仍是一份一筆
severity: major
blocking: 是

〈範圍〉8 只處理「呼叫次數」與「耗時取同批 `secs` 最大值」。現有的 run 統計函式 `_gov_choice_count_run` 是逐筆累加。N 份的 run 各記一筆之後,下列讀法沒被處理:
- `changed`、`mutant_lines` 每份各進一個樣本,N 份的整次呼叫就被當成 N 個樣本,中位數被重複樣本拉偏。
- `exhausted_n` 是「取最後一筆」。平行時只剩最後記帳那一份的數字,其他份的歸零或消失。
- `cov_skipped`、`cov_full`、`cov_selected` 是加總,這個可以接受。

file: `scripts/lumos:18525-18536`(`_gov_choice_count_run`)。`gov --stats` 輸出在 `scripts/lumos:18620-18621`。
被審 repo 現況是每次呼叫恰好一筆 run,這是既有欄位的共同假設。S12 只守次數與 secs 中位數,抓不到其餘欄位。

建議:
- 把「同一個 `batch` 合成一次呼叫」做成統一規則,不要只補 `secs`。
  - 同批 run 先合成一筆再餵給 `_gov_choice_count_run`。
  - 合成時:`changed` 取最大(或同一個範圍只算一次)、`exhausted_n` 加總、`secs` 取最大。
  - 或是在計劃寫明哪些欄位刻意維持逐筆,並寫出理由。
- S12 擴成覆蓋 `changed`、`mutant_lines`、`exhausted_n`。

引句:「同一個 `batch` 算一次、那一次的耗時取同批 `secs` 最大值」

## A3 結果檔的原子寫入沒點名要用既有的寫入函式
severity: minor
blocking: 否

計劃只寫「原子寫入」。現有 `_write_bytes_atomic` 的檔名規則是 pid 加 uuid 的暫存檔、O_EXCL 建檔、`os.replace`、例外時刪暫存檔。它的 docstring 明寫「不另寫一份原子寫入」。覆蓋快取那段在計劃裡已經點了名,結果檔卻沒有。

file: `scripts/lumos:33457-33475`(`_write_bytes_atomic`)。

照字面實作有機會又寫一份暫存加改名的自製版,成為第二種做法。

建議:在〈用詞〉結果檔那條寫明「用 `_write_bytes_atomic` 寫」。

引句:「子程序正常走完 `cmd_choice_kill` 最後一步時,原子寫入的一份 JSON 物件」

## A4 結果檔暫存資料夾在強制結束時沒人收,也沒有殘骸清掃
severity: minor
blocking: 否

主程序被第二個訊號強制結束時,`_situation_rule_force_exit` 以 `os._exit` 離開,不會跑「收尾時刪掉」。既有做法是工作樹交給「超過一天的殘骸清掃」收(計劃〈實務隱患〉也這樣說)。`lumos-ckshard-*` 暫存資料夾沒有對應的清掃,每次強制結束就留一個。內容只是幾個小 JSON,但全域規矩要求暫存要有人收。

file: `scripts/lumos:79032-79047`(`_situation_rule_force_exit` 以 `os._exit` 結束)。

建議:
- 把資料夾放進 `_KILL_WT_LIVE` 那類強制結束時會印出的清單。
- 或是在開頭的殘骸清掃順便清超過一天的 `lumos-ckshard-*`。

引句:「結果檔放主程序自己建的暫存資料夾(`tempfile.mkdtemp(prefix="lumos-ckshard-")`),主程序收尾時刪掉」

## 對照紀錄(不是發現,已逐項對照既有做法)
- 旋鈕與提醒:共用 `_bound_tests_parallel`、去重表鍵加區塊名,與既有一致。
  - file: `scripts/lumos:76523-76563`。
- 開子程序的 session:`start_new_session=True`、`sys.executable` 加 `Path(__file__)` 組子程序指令,與 `_lens_spawn_warmer` 一致。
  - file: `scripts/lumos:73905-73920`。
- 訊號處理沿用 `_situation_rule_signals`,擴 `on_force` 為選用,不違反既有做法。
  - file: `scripts/lumos:79050-79096`。
- 「先 TERM、等、再 KILL」:Python 端沒有既有的寬限函式,`_kill_proc_group` 只有 SIGKILL。既有的 TERM 後等寬限只在 shell 範本 `scripts/templates/android-e2e-run.sh`,規則寫在 `Systems/android-e2e-acceptance` 的 WHY。計劃明說兩段停止是「新寫的一段」,沒有跟既有 Python 做法打架,所以不列 major。
- 治理帳欄位:新增的 `shard`、`batch` 按 `_GOV_FIELD_TYPES` 與 `_gov_row` 白名單登記,與既有做法一致。
  - file: `scripts/lumos:19100`、`scripts/lumos:19233-19253`。

最嚴重 severity:major;blocking 共 2 條
