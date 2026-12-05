severity: clean

本席沒有 finding。下面是三問的回答、manifest 判定與已驗範圍。我只讀了 r3-code.patch 與固定版本的真代碼,沒讀 r1、r2 的席報告、intake 與 fix.json。

## 三問

**① 原問題的修復效果有何行為證據?**

- 原問題是錄製只放 64MB 循環緩衝區,錄久了前段被蓋掉。修法有三塊:`write_into_file` 邊錄邊寫檔、`max_file_size_bytes` 照 `max_record_s` 算、stats 有遺失就判不採用。
- 我在乾淨的 38b8ae29 樹跑 `python3.14 scripts/test_lumos.py -k android_memstab`,結果 514 passed, 0 failed。
- 我用本機 `trace_processor`(Perfetto v58.2)對真實追蹤檔直接跑 `android-stability-cycle.sql`,確認幾件事:
  - 實際輸出的 stats 名稱確實存在。`ftrace_cpu_overrun_delta`、`traced_buf_chunks_overwritten`、`traced_buf_chunks_discarded` 都是 info 級,`config_write_into_file_no_flush` 是 error 級。
  - `ORDER BY 1` 讓 `cycle` 排在 `stat` 前面,在 trace_processor 與 sqlite 都成立。
  - 對有 `power_rail_empty_packet=1`、`sorter_push_event_out_of_order=1` 的追蹤檔,輸出 `"stat","<hex>",0,0,1` 兩列,第一欄 stat、hex 名、值在最後一欄,格式與 `loss_reason(rows, 5)` 的解析一致。
- 本機沒有用新設定錄的追蹤檔,錄製端(write_into_file、kill -TERM 後檔案完整、檔案上限先到)在裝置上的行為我無法在此驗證,歸未判定。

**② 修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?**

- 開錄:
  - 逾時(rc None)走 `break`,只開一次。
  - 被拒(非 0)拿掉兩個新欄位再開一次。
  - rc 0 但 pid 不是數字,以及有 pid 但 rc 非 0,都不算開成。
  - 原生配置排行那份(heapprofd)沒有新欄位,`dict.fromkeys((cfg, old))` 去重成只開一次。我確認該範本以單一 `\n` 結尾,所以 `old == cfg`。
- 拉檔:
  - 量測那段用 `T_LONG`,原生那段用 `T_SHORT` 且 `file_cap=False`。
  - 拉檔回 0 卻沒檔、失敗時沒檔、失敗時本機名字是捷徑,三條路徑都不崩。
- 判定:
  - `native_query` 與 `cycle_numbers` 共用 `loss_reason`,寬度 7 與 5 各自解析。
  - heapprofd 是 DISCARD 緩衝區,新增的 `chunks_discarded` 命中時本來就會伴隨 data_loss,不是新誤擋。
- 新舊互讀:`android-receipt-rerun.sh` 用第一欄當鍵取第一列,多出來的 stat 列不影響,`cycle.sql` 新增的行沒有以分號結尾,重跑腳本的查詢結尾判斷不受影響。
- 只抄一支範本的情形:
  - 新收集腳本搭舊 `cycle.sql` 時,遺失偵測靜默消失,收集腳本不會報錯。
  - 舊收集腳本搭新 `record.pbtxt` 時,`__MAX_FILE_BYTES__` 不會被換掉,perfetto 會拒絕設定,最後判「開不了錄製」。
  - 這兩種是版本錯配,我沒有構成 finding。
- 本機沒有裝置,所以沒驗到實機錄製端的停止路徑。

**③ 新發現的同一案例在修前、修後各是什麼結果?** 無新發現。第二輪修補的三組案例我在修前樹重現,結果如下。

| 案例 | 修前樹跑修後測試 | 修後樹 |
|---|---|---|
| G2:核心溢位 `ftrace_cpu_overrun_delta` 非 0 | 紅,`ftrace_cpu_overrun_delta(info)非 0` 那條斷言輸出只有 `[('cycle', -1, 0, -1, 0)]` | 綠 |
| G3:開錄逾時(rc None)只開一次 | 紅,指令序列顯示 perfetto 開了兩次 | 綠 |
| 其餘 repair 案例(stat 列壞掉、拉檔邊界等) | 綠,屬修補前已有的行為,與作者 behavior-cases 的說法一致 | 綠 |

## 正向主張的證據

| claim | input | expected(出處) | case_source | before | after | comparison |
|---|---|---|---|---|---|---|
| `ftrace_cpu_overrun_delta` 非 0 要輸出 stat 列 | `insert into stats values ('ftrace_cpu_overrun_delta',0,'info','trace',3)`,另一列 idx 1 值 4 | 輸出 `("cycle",…)` 加一列 stat、值 7(計劃 S2、S5) | 補到修前樹的 `t_android_memstab_cycle_data_loss` | 紅 | 綠 | 有證據的修復效果 |
| 開錄逾時只開一次 | 假 shell 對 perfetto 回 `(None, "", "逾時(120 秒)")` | 開錄指令只出現一次(計劃 S6) | `t_android_memstab_record_old_perfetto` 的 `rc_ in (None, 1)` 迴圈 | 紅,開了兩次 | 綠 | 有證據的修復效果 |
| 真實追蹤檔上 cycle 查詢格式與解析一致 | 本機 Macrobenchmark 追蹤檔,內含 `power_rail_empty_packet` 與 `sorter_push_event_out_of_order` 兩個非 0 error | stat 列第一欄 stat、hex 名、末欄值,寬度 5 | `trace_processor <檔> -q c.sql`(c.sql 是 cycle.sql 把 `__PROCESS__` 換成 `com.lab`) | 本席未跑 | 兩條 stat 列,與預期一致 | 修後單版佐證 |

## manifest 4 條

manifest 中 4 條 `pitfalls-builtin`,全部判誤報。

- `android-stability-collect.sh:347`,檔案 handle 有沒有 close。這是 `open(...).read()`、`open(local, "w").write(c)` 的單行寫法。CPython 在物件被回收時關檔,而且每次迴圈只開一次,誤報。
- `android-stability-cycle.sql:55`、`:57`,N+1。`SELECT` 是 UNION ALL 的分支,對 `stats` 表單趟 `GROUP BY`,沒有外層迴圈,誤報。
- `android-stability-native.sql:94`,N+1。同樣是單趟 `GROUP BY name`,誤報。

## 圖譜鏡頭與特定鏡頭

- 圖譜鏡頭:派工詞寫明這次沒附固定席節點,也沒有帶殘留的合約行,所以這題我沒有逐條可答的筆記,不影響與否無從判斷。
- 本案鏡頭:
  - 「誤擋正常檔」我沒有找到會在穩定性錄製設定下真的出現的失敗輸入。本機找到的 error 級誤擋例子(`power_rail_empty_packet`、`sorter_push_event_out_of_order`)來自 Macrobenchmark 的追蹤檔,不是這份新錄製設定錄的。
  - `power_rail_empty_packet` 屬於穩定性設定沒有的資料源。`sorter_push_event_out_of_order` 在穩定性設定下會不會出現是未判定,真正遺失與否也未判定。
  - 「漏掉真遺失」的路徑:`traced_final_flush_failed`、`traced_flushes_failed` 是 data_loss 級,`config_write_into_file_no_flush` 是 error 級,`traced_buf_chunks_overwritten` 等三個 info 級計數也列入。覆蓋看起來完整。
  - 這份新設定在真實裝置上不誤擋,仍需用實機錄出的檔案驗,本席無法驗證。
- 角色鏡頭:
  - `be-api-compat`:`stability.json` 的 `cycle_trace` 在 stat 列出現時 `reason` 字串變了,下游 `lumos macrobench --stability` 看的是 status failed 與是否有數字。我沒找到會讀這段字串的下游。
  - `be-authz`:本次沒有改端點,不適用。

## 未驗範圍

- 實機錄製端:`write_into_file` 加 `duration_ms` 與 `max_file_size_bytes` 誰先到、`kill -TERM` 後檔案是否完整,以及 `sys_stats_config.cpufreq_period_ms` 在舊版 perfetto 是否被拒。
- 2GB 級追蹤檔在 `trace_processor` 的記憶體與時間。
- `swp` 子查詢的平方成長在大量取樣點下的耗時。

我的暫存目錄與兩個 worktree 已刪,測試留下的 gctl-run 現場也已刪。
