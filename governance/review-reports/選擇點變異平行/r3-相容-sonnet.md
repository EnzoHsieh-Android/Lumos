severity: major

我讀了共用說明、r3 快照、r2 相容席報告,並對照 `scripts/lumos` 與 `scripts/test_lumos.py` 的現行程式。沒有跑實驗,沒建臨時目錄,所以不需要刪除指令。

先說核過沒問題的部分:
- `_bound_tests_parallel` 的單參數入口保留,t_bound_tests_parallel_config_values 比對的 `"bound_tests"` 字樣在照區塊名組字面後仍成立。
- `_BtProcs.launch(popen)` 維持單參數,`_kill_run(started=procs)` 不受影響。
- 合約測試閘那九支測試都是行為斷言,探針只換 `subprocess.Popen`,抽共用等待函式後不會因讀原始碼而紅。
- `_choice_kill_scan` 不依 `--only` 過濾 `res["lines"]`,所以各份 run 那筆的 `changed`、`mutant_lines` 確實都是整個範圍的值。
- 推送閘讀的是 choice-kill 的判定事件,不讀 run 那筆,多份 run 不影響閘。

以下 4 條 major、2 條 minor 是新發現。

## K1 `_drift_ledger_append` 根本不是版控治理帳的文字模式寫入器,〈範圍〉9 與 S19 對它的描述不成立
severity: major
blocking: 是

`_drift_ledger_append` 寫的是 `governance/drift-acks.jsonl` 與 `drift-fixes.jsonl`,不是 `docs/.governance-log.jsonl`。
- 它唯一的文字模式追加是補檔尾換行的 `open(fp,"a").write("\n")`。
- 整筆記錄是交給 `_jsonl_append_verified` 寫的。
- 後者走 `_jsonl_append_line_verified`,早就是 `open(path,"ab")` 單次寫位元組,寫完還獨立重開檔讀回自驗,失敗回 rc 2 並印「擋下:寫不進記錄檔」或「落盤自驗失敗」。

照字面把它列進「五個寫入器」會出兩種錯:
- 只改補換行那一下:「整行含補的換行一次 `os.write`」做不到,因為換行和記錄仍是兩次寫,中間可被別份插入。
- 為了整行單寫去改共用的 `_jsonl_append_line_verified`:它另有 9 個呼叫端(canary、signoff、核可鏈、審查帳等),會丟掉讀回自驗與 rc 語意。這也違反 `_drift_ledger_append` docstring 的「不改其他帳共用的 _jsonl_append_verified」。

另外 S19 的「`_drift_ledger_append` 與 `_codeloop_gov_append` 同時寫」寫的是兩個不同檔案,不可能交錯,這案永遠綠,不守任何東西。真正會被各份同時追加的版控帳寫入器只有 `_gate_event` 的版控分支(各份記判定與 run 那筆),其次是 `_codeloop_gov_*` 與 `_append_governance_log`(這兩支不在各份路徑上)。

建議改法:
- 〈範圍〉9 的清單拿掉 `_drift_ledger_append`,或明寫它只動補換行那一步、其餘走原本的自驗路徑。
- S19 改成配對真的共用 `.governance-log.jsonl` 的寫入器(`_gate_event` 對 `_codeloop_gov_append`)。
- 另補一案:改完後 `_jsonl_append_line_verified` 的 9 個呼叫端行為不變。

file: `scripts/lumos:63340`(`_drift_ledger_append`)、`scripts/lumos:21007`(`_jsonl_append_line_verified`)、`scripts/lumos:60685`(`_DRIFT_ACKS` 路徑)
引句:「`_drift_ledger_append`、`_codeloop_gov_log`、`_codeloop_gov_append`——從文字模式追加改成同一支」

## K2 `gov --stats` 新增的淨秒數行沒規定舊帳缺欄與 ran 為 0 怎麼辦,照字面會讓整段統計當掉
severity: major
blocking: 是

〈範圍〉8 只替「同批合成」那幾個欄位規定了型別守衛。單份列的淨秒數公式沒有守衛,也沒有「`ran` 為 0 不算」(S33 只對批次規定了這一條)。

現行 `_gov_choice_count_run` 對 `cov_*` 都用 `type(...) is int` 擋舊帳,因為舊 run 那筆沒有 `base_secs`、`cov_secs`、`ran`。`_gov_row` 的 ck 白名單只在帳上有該鍵時才帶。照字面實作會在兩種情況出錯:
- 舊帳那筆缺 `base_secs`、`cov_secs`:`secs - None` 丟 TypeError。
- 早期被中斷、`ran` 是 0 的單份 run:除以 0 丟 ZeroDivisionError。這在日常帳裡很常見。

兩種都會讓整個 `gov --stats` 當掉,而不是只跳過那一筆。現有測試釘著「壞值整段不當掉」。

建議改法:
- 單份與批次一律先驗 `secs`、`base_secs`、`cov_secs`、`ran` 都是 int(`secs` 可 float)且 `ran` 大於 0,不合就不算進淨秒數。
- 「單份最近 10 筆」只從合格列取。
- S33 補一案:舊帳缺 `base_secs`、單份 `ran` 為 0 時,指令不當掉,而且不計入那 10 筆。

file: `scripts/lumos:18525`(`_gov_choice_count_run` 的型別守衛寫法)
引句:「單份列的淨秒數是 `(secs − base_secs − cov_secs) ÷ ran`」

## K3 外部 SIGTERM 與終端訊號混合時,轉送目標段太低,主程序強制結束後各份仍只收到一個訊號,比單份差
severity: major
blocking: 是

單份的規則是「任意兩個終止類訊號就強制結束」。新形狀把轉送目標段算成 max(e, a),而 e 只數外部 SIGTERM,SIGINT 和 SIGHUP「不動 e 與 a」。

混合情境:使用者按一次 Ctrl-C,每份直接收到,d=1。接著對話工具逾時送一次 SIGTERM:
- e=1,目標段 = max(1, 0) = 1,各份 d 已是 1,不再送。
- 主程序自己的 `st.got` 已有 2 個訊號,`_on` 判定強制結束,`os._exit(2)`。
- 各份只收到 1 個訊號,仍停在延遲模式。它們要跑完手上那條配方,並且在下一次往已斷的管線印字才會因 BrokenPipeError 走例外收尾。
- 這期間它們還在寫帳,主程序早已回 rc 2。單份在同一序列下會強制結束並收掉測試程序。

S8 只測純 SIGINT、純 SIGTERM、異常代送加 SIGTERM 三種序列,漏了這種混合。這也是最常見的真實序列:先 Ctrl-C,卡住再被 timeout 補一個 SIGTERM。

建議改法:目標段改成 max(主程序收到的各類訊號總數 `len(st.got)`, a)。這樣原有幾個案例結果不變,混合序列也會讓各份收到第二個訊號。S8 補「SIGINT 加 SIGTERM」與「SIGHUP 加 SIGTERM」兩案。

file: `scripts/lumos:79060-79087`(`_on` 以 `len(st.got) >= 2` 判強制結束,不分訊號種類)
引句:「收到 SIGINT 或 SIGHUP(終端送給整個程序群組,子程序已直接收到)→ 每個還活著的份 d 加 1,不送、不動 e 與 a」

## K4 新的出錯收尾沒有 `_BtProcs.reap` 的「立停止旗標並等正在開的」,收尾時才開完的那份子程序不會被代送,也沒人等它
severity: major
blocking: 是

現行 `_BtProcs.reap` 做兩件事,是高風險代碼審 r3 併發席要求的,並有 t_bound_tests_parallel_slow_spawn_reaped 與 t_bound_tests_reap_deadline_not_reset 守著:
- 立 `_stop` 旗標,讓之後的 `launch` 丟 `_BtStopped`。
- 等「正在開」的最多 30 秒。

快照改成 choice-kill 的出錯收尾函式做「代送、丟棄式讀 EOF、不設期限等還活著的各份、刪暫存資料夾」,只在它自己再出錯時才退回 `reap()`,而且寫明 `_BtProcs` 不加任何東西。所以正常出錯收尾既不立停止旗標,也不等 `_opening`。

失敗場景:
- 第 1 份的轉印丟例外,或主程序收到 SIGTERM 或 Ctrl-C,而第 2 份的工作執行緒正卡在 `subprocess.Popen`(負載高時 fork 可達數百毫秒到數秒)。
- 工作執行緒已過了「還沒收過中斷」那道檢查,但還沒登記。
- 收尾函式只對「已登記還活著」的份代送,然後開始等。
- 第 2 份在收尾之後才開出來,沒有任何訊號(終端的 SIGINT 當時它還不存在)。收尾函式等的名單裡沒有它。
- 它整個跑下去。主程序刪暫存資料夾、結束後,它要到下一次往已斷管線印字才會死。

另外,現行 `for th in threads: th.start()` 在 `try` 之外。choice-kill 的主程序用非延遲的 `_situation_rule_signals`,第一個訊號會在主執行緒的任何位置丟 KeyboardInterrupt。若剛好落在啟動各工作執行緒的迴圈裡,已啟動的執行緒會照樣開子程序,而且完全沒有收尾。合約測試閘有同一個空窗,但單份 choice-kill 沒有,平行是新增暴露面。

建議改法:
- 收尾函式第一步先經由 `_BtProcs` 立停止旗標(只立旗標、不殺)。要嘛新增 `stop()` 方法,要嘛收尾函式自己用同一把鎖。
- 然後等「正在開」的開完,把它們也納入代送名單。
- 把 `th.start()` 迴圈移進 `try`。
- 補一案:第 2 份卡在 Popen 時主程序被 SIGTERM,第 2 份最終也收到代送。

file: `scripts/lumos:76480-76520`(`_BtProcs.launch` 與 `reap`)、`scripts/lumos:76445`(`th.start()` 在 `try` 之外)、`scripts/test_lumos.py:69760`
引句:「不設期限等還活著的各份結束、刪暫存資料夾」

## K5 `shard`、`batch`、`ran` 登記進型別表後,壞型別的整筆事件會在讀入時被丟掉,到不了合成函式,S12 的「照單筆算」只在直接呼叫合成函式時成立
severity: minor
blocking: 否

`_GOV_FIELD_TYPES` 的語意是「型別不符就整個事件跳過」,由 `_gov_event_types_ok` 在讀帳時擋掉。`ran` 已登記為 int,新增的 `batch` 照快照要登記為字串。所以 S12 另案的 `ran` 是字串 `"4"`、`batch` 是整數 7,經 `gov --stats` 時整筆 run 就消失,不是「照單筆算」。

只有直接叫 `_gov_choice_merge_batches` 才會走到那條守衛。兩者行為不同,快照沒講清楚,讀的人可能以為壞型別 run 仍算一次呼叫。

建議改法:二選一。
- 明寫「壞型別的整筆事件已在讀入層被丟掉,合成函式的守衛是第二道」,S12 的壞型別案只對函式斷言。
- 不把 `batch` 登記進整筆丟棄的型別表,改由合成函式自己守,這樣才有「照單筆算」。

file: `scripts/lumos:19160`(`_gov_event_types_ok`)、`scripts/lumos:19143`(`ran` 已在型別表)
引句:「照既有欄位登記慣例進型別表與 `_gov_row` 白名單」

## K6 `on_each` 沒說回呼出錯怎麼辦,出錯會跳過第二個訊號的強制結束
severity: minor
blocking: 否

現行 `on_first` 外面包了 `except Exception`,註明「回呼自己出錯不擋訊號處理」。快照新增的 `on_each` 在 `len(st.got) >= 2` 的強制結束判斷之前呼叫,沒說要不要同樣包起來。

轉送若用 `os.kill(pid, …)` 對剛被工作執行緒 wait 收掉的子程序送,會丟 ProcessLookupError,甚至打到被重用的 pid。這個例外會從處理器冒出去,第二個訊號的 `_situation_rule_force_exit` 被跳過,這是唯一的出口。

建議改法:
- 規定 `on_each` 和 `on_first` 一樣包 `except Exception`。
- 轉送一律用 `Popen.send_signal`(它先查 `returncode`),不用裸 `os.kill`。
- 建構 st 時 `on_each=None` 要在 SimpleNamespace 裡給預設,現有三個呼叫端(`scripts/lumos:79132`、`79236`、`82091`)才不會碰到 AttributeError。

file: `scripts/lumos:79072`(st 的建構)、`scripts/lumos:79074-79083`(`_on` 與 `on_first` 的 try)
引句:「每收到一個訊號、在判斷要不要強制結束之前呼叫一次」

最嚴重 severity:major;blocking 共 4 條
