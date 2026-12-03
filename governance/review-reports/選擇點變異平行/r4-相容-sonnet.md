severity: major

## K1 停止檔收尾沒有把 `interrupted` 設成真,run 那筆與結果檔會記成未中斷
severity: major
blocking: 是

現況:`_ChoiceKillRun.run` 在 `with` 區塊結束處寫 `self.interrupted = bool(st.got)`(file: `scripts/lumos:82108` 附近)。`stop()` 只在 `st.got` 非空或時限到時設 `halted`。

失敗場景:只對主程序送 SIGTERM,或晚開出來的份先看到停止檔。這時子程序的 `st.got` 是空的,只有 `stop()` 因停止檔把 `halted` 設成真。
- 照字面只在 `stop` 多判停止檔,`interrupted` 仍是 False。
- run 那筆和結果檔的 `interrupted` 都會是 False。
- 這直接違反 S35、S36、S32:各份要「記 interrupted 的 run」,晚開的份要「記一筆 interrupted 的 run」。
- 〈範圍〉8 的淨秒數把「`interrupted` 不是真」當合格條件。被停止檔收尾的批次會被當成合格,混進 RETIRE-IF 的中位數。
- 時限到而停的情況現行也是 `interrupted` False,但那條路不受停止檔規則影響。

建議改法:寫明「`stop` 因停止檔回真時要記下旗標,`self.interrupted = bool(st.got) or 看過停止檔`」。要補一支只靠停止檔、沒有任何訊號的測試,斷言 run 那筆與結果檔的 `interrupted` 為真。

引句:「看到停止檔就跟收到第一個中斷訊號一樣:停在配方之間、判完的照記、收工作樹、記一筆 interrupted 的 run、寫結果檔、rc 2」

## K2 `_gov_row` 白名單只登記 `shard`、`batch`,淨秒數要讀的 `interrupted` 讀不到
severity: major
blocking: 是

現況:`gov --stats` 的讀入層把 run 事件投影成 `ck`,只留白名單裡的鍵(file: `scripts/lumos:19236` 附近)。名單有 `ran`、`base_secs`、`cov_secs`、`exhausted_n`、`secs` 等。名單裡沒有 `interrupted`。型別表有 `interrupted: (bool,)`,但那只管「讀入層丟掉壞型別」,不會把欄位放進 `ck`。

失敗場景:`_gov_choice_merge_batches` 和淨秒數函式拿到的 `ck` 永遠沒有 `interrupted`,「`interrupted` 不是真」永遠成立。
- 中斷批和中斷的單份列都會算合格。
- S33 的「中斷批 … 都不算進去」照字面做不出來。
- 〈範圍〉8 的合成規則也沒列 `interrupted`(取第一筆或取任一為真),批次級「各份都未中斷」無法判。

建議改法:〈範圍〉8 的白名單句子改成「`shard`、`batch`、`interrupted` 進 `_gov_row` 的 `ck` 白名單」。批次合成明寫 `interrupted` 取任一為真。S33 的中斷批案例要走真的讀入層,不是直接餵函式。

引句:「run 那筆新欄位 `shard`(字串)與 `batch`(字串)照既有欄位登記慣例進型別表與 `_gov_row` 白名單」

## K3 單份回退沿用主程序的狀態物件,只交代換提示與 `on_first`,沒交代 `force_msg`
severity: minor
blocking: 否

現況:現行 `_ChoiceKillRun.run` 建 `_situation_rule_signals` 時自帶 choice-kill 專用的 `force_msg`:「測試的程序群組已收掉;沒判完的壞法沒記帳」。預設值 `_SITUATION_RULE_KILL_FORCE` 卻寫「計劃與治理帳都沒寫」,對 choice-kill 是錯的。

失敗場景:設定 `parallel`≥2,但算出份數是 1(壞法 1 個、CPU 只夠 1 份、環境已帶 `LUMOS_CHOICE_SHARD`)。
- 主程序最外層建的 `st` 交給 `run`,`run` 只「設自己的提示與 `on_first`」。
- 第二個訊號時印出的是預設那句,或主程序設的「子程序留下的工作樹」那句。
- 這跟設定關閉時的單份輸出不同,而這條回退路徑本來就是規格說「照常跑」的單份。
- 子程序模式最外層那段(掃描、讀帳階段)也是同樣的預設文字。

建議改法:`run(st=…)` 沿用狀態物件時,要同時重設 `hint`、`force_msg`、`force_rc`、`on_first`。主程序那句「`git worktree list`」只在確定要平行之後才設。

另一項要對照的:既有測試沒有任何一支引用 `force_msg` 或 `_situation_rule_force_exit`(file: `scripts/test_lumos.py` 全檔 grep 無命中),所以多一句不會讓既有測試變紅。

引句:「給了就沿用這個狀態物件(設自己的提示與 `on_first`,設的當下 `st.got` 已經有訊號就立刻叫一次 `on_first`」

## K4 〈範圍〉1 兩句互相矛盾:不合法值要提醒,又說解析成 1 時不印任何一行
severity: minor
blocking: 否

失敗場景:`choice_kill.parallel` 寫 `"4"` 或 `0`。
- 第一條要求印一句提醒,S1 也要求。
- 同一節第三條寫「解析成 1 時…不印任何一行」。
- 照第三條實作會讓 S1 的提醒案例變紅。
- S13 只涵蓋「沒寫區塊」與「`parallel` 為 1 加壞的 `share_cpus`」,沒涵蓋「`parallel` 不合法」。

建議改法:第三條改成「不讀資源、不印資源相關的行(提醒句仍照第一條)」。S13 補一案:`parallel` 不合法時只多那一句提醒,不多別的輸出,也不多 `shard`、`batch`。

引句:「`parallel` 解析成 1 時,不讀任何資源、不印任何一行」

## K5 四個版控帳寫入器改共用單次寫出,規格沒定共用函式的介面
severity: minor
blocking: 否

現況(file: `scripts/lumos:77333` 附近、`scripts/lumos:75587` 附近、`scripts/lumos:1848` 附近、`scripts/lumos:1941` 附近):
- `_codeloop_gov_append` 失敗時回 `(False, f"治理帳寫不進去({e.__class__.__name__})")`,訊息帶例外類別。
- `_codeloop_gov_log` 靜默回 None。
- `_append_governance_log` 設 `ok`。
- `_gate_event` 回 True 或 False。

照規格,共用函式「編碼成位元組、一次 `os.write`、核長度」,但同一節又說四個寫入器「先把整行編碼好再交給這支」。編碼在哪一邊沒定,回傳型別也沒定(bool、或例外、或兩者)。

失敗場景:
- 只回 bool,`_codeloop_gov_append` 的訊息會丟掉類別名,短寫時也不知道該寫哪個名字。
- 版控帳從文字模式改位元組寫,在 Windows 上不再把 `\n` 換成 `\r\n`。既有帳檔會混用換行,而 `_jsonl_append_line_verified` 早就是位元組模式。

建議改法:共用函式接收已編好的位元組和開檔旗標,例外與短寫都回報,寫成 `(ok, 原因)`,讓四個呼叫端各自維持現行的回傳與訊息。〈回退〉補一句 Windows 換行差異。

我已確認既有測試對短寫、唯讀、`os.write` 被換成短寫版的行為都走模組內的 `os.write` 名字(file: `scripts/test_lumos.py:10170`),抽出後仍會被換掉,不會失效。

引句:「改成先把整行(含補的換行)編碼好再交給這支」

## K6 `gov --stats` 新增那一行對舊帳與沒有平行批的專案怎麼印,沒定
severity: minor
blocking: 否

失敗場景:舊帳沒有 `batch`,而且多數舊 run 沒有 `cov_secs`(覆蓋功能前的列)。
- 所有既有專案的 `gov --stats` 都會多一行,合格樣本多半是 0。
- 平行批 0 批時中位數怎麼印、整行要不要印,規格沒寫。
- 既有測試用 `in` 比對選擇點段內容(file: `scripts/test_lumos.py:146290` 附近),不會紅。
- 讀 RETIRE-IF 的人會被每個沒開平行的專案多一行「不足不判」干擾。

建議改法:沒有任何 `batch` 列時整行不印。0 批但有 `batch` 列時,中位數印 `—`(沿用 `med` 的寫法)。S33 補「舊帳無平行批、輸出與改動前一致」一案。

引句:「沒有 `batch` 的舊帳每筆各算一次」

## 對照紀錄(不是發現)

逐項查證結果,都是這一輪沒發現問題的項目:

- **單份路徑的停止判斷:** `stop()` 現行只判 `st.got` 與時限。規格把停止檔檢查和「進 `cmd_guard_kill` 前多叫一次」都列在子程序模式下才做,單份不受影響。`cmd_guard_kill` 的 `should_stop` 本來就在平台迴圈開頭、第一條配方之前叫一次(file: `scripts/lumos:29438`),所以那次預檢只省掉建工作樹與基準的時間。K1 提的是預檢之外的 `interrupted` 旗標。
- **單份呼叫的訊號、輸出、帳、rc:** 設定沒寫或為 1 時規格不提早進 `_situation_rule_signals`,輸出與帳沒有新欄位。我讀過 `cmd_choice_kill`、`_choice_kill_report`、`_ChoiceKillRun.run`,沒有其他非閘控的新增點。
- **`_jsonl_append_line_verified` 與 `_drift_ledger_append`:** 規格不動它們。它們寫的是審查帳與漂移帳,不是 `.governance-log.jsonl`。我 grep 過治理帳的所有寫入點,版控帳的文字模式追加寫入器確實只有規格列的那四個。
- **合約測試閘的等待迴圈抽出:** 現行 `_worker`、`_settle_and_reap`、`th.join(0.1)` 的形狀可以逐字搬出。九支並行測試用 `subprocess.Popen` 包一層和 `_BtProcs`,不依賴 `_run_bound_tests` 內部的閉包名字。唯一要注意的是:共用函式不回傳結果,`做一件事的函式` 得自己把結果寫進呼叫端的 `seen`。
- **`_bound_tests_parallel` 與 `_BT_PARALLEL_WARNED`:** 既有測試只檢查輸出裡有沒有字串 `bound_tests`,沒有測試讀這張去重表本身,所以鍵加上區塊名不會讓既有測試變紅。
- **同批 run 合成:** 去重鍵含 `token`,同批各份的 run 不會被 `ded` 合併掉。

最嚴重 severity:major;blocking 共 2 條
