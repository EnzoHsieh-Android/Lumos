# r1 收貨紀錄(code-穩定性錄製防截斷)

preflight-4: ran

## 派工與收貨

- 2026-12-04 派七席(正確性、資源、邊界與輸入、合約與圖譜一致〔整合〕、通才、架構對齊、資安),都是 sonnet,材料依 r1-dispatch.json(凍結快照 r1-snapshot.patch,897 行,範圍 afa167a5..1c82f0b9)。
- 七席報告從子代理逐字稿取出存檔(完成通知會把 < > 轉成跳脫字);七席全部交回之後才寫進卷證,收齊前沒動工作目錄。各席都沒動 git(reflog 只有編排者自己的提交)。
- 第一次收貨有格式問題,退回該席重寫,編排者沒改報告內容:五席結尾多寫了「max severity: …」總結行;正確性、資源、邊界、整合四席有引句引了凍結快照外的舊碼或舊筆記(改走 file: 佐證通道);資安席沒有任何引句、檔首寫「無(…)」(改成 severity: clean 並逐類附引句);資源、通才兩席有行號超出檔案長度。重寫後各席內容與嚴重度不變。
- 通才席重寫後兩處「severity: minor(…註記)」用 lumos report-normalize --write 做純格式搬移(註記移到下一行),沒動等級。
- 收貨三道:quote-check 七份全數錨定;refcheck 七份 missing 0、out_of_range 0;seat-check 只有「沒提到派工材料檔名」的觀測。
- tokens 與分鐘數從各席逐字稿算(tokens 取最大一次上下文;分鐘取第一次跑的時間戳跨度,不含格式重寫)。
- 席位臨時目錄 /tmp/lumos-seat-work/code-穩定性錄製防截斷/ 這一輪收齊後刪,下一輪重建。

## 先查世界

- 舊版 perfetto 不認得新欄位(g4):PRIOR-ART: Perfetto CHANGELOG 寫 cpufreq_period_ms 在 v24(2022-02)才加進 linux.sys_stats;compact_sched 在官方設定產生器是 Android S 以上才自動打開。設定用文字格式推上去時不認得的欄位會讓整份設定被拒。採用:開不了錄製時拿掉這兩行重開一次(不靠版本表)。不採:照 Android 版本號挑設定(裝置端 perfetto 版本跟 Android 版本不一定對得上)。來源:https://android.googlesource.com/platform/external/perfetto/+/8b8042059/CHANGELOG 、https://perfetto.dev/docs/data-sources/cpu-freq
- 哪些 stats 算掉資料(a1、g5、b3、i1):PRIOR-ART: Perfetto stats.h 現行把 traced_buf_chunks_discarded、ftrace_cpu_overrun_end 列 info,舊版文件曾把 ftrace overrun 列 data_loss,分級各版本改過;traced_buf_trace_writer_packet_loss 是 data_loss。採用:兩支查詢共用「error/data_loss 加三個點名的 info 計數」一條條件,判錯方向是保守(不採用)。來源:https://perfetto.dev/docs/analysis/sql-stats 、https://flutter.googlesource.com/third_party/perfetto/+/HEAD/src/trace_processor/storage/stats.h
- 檔案上限與時間上限衝突(r2、c1、b1、g2、i7):PRIOR-ART: trace_config.proto 寫明到 max_file_size_bytes 錄製就停、不管 duration_ms;官方沒有建議值,範例有「2 小時配 4GB」(long_trace.cfg)與「開機後錄配 1GB」。採用:上限照錄製上限算(每秒 4MiB,比實測最重每分鐘 207MB 多兩成,最少 1GiB)。不採:寫死更大值(跟時間上限脫鉤)。來源:https://perfetto.dev/docs/concepts/config 、https://cobalt.googlesource.com/cobalt/+/HEAD/third_party/perfetto/test/configs/long_trace.cfg
- 共用停錄函式的逾時與說法(r1、g1、g3、a3、i3)、半截檔(r3)、文件與測試缺口(i1、i2、i4、i5、i6、b2、a2、i8):照專案既有做法(NATIVE_TAIL 的預算定義、既有 7 天刪的保存說明、計劃的回頭條件寫法)修,不涉外部規格,沒另查。

## 重現表

| id | 來源 | 重現 | 判定 |
|---|---|---|---|
| r1 | 資源 #1 | 讀碼確認 native_run 也呼叫 stop_record,改動後原生那段拉檔變 T_LONG,NATIVE_TAIL 只留 T_SHORT | HIT,折入:stop_record 依段傳拉檔逾時,原生那段 T_SHORT(S8,t_android_native_stop_short_pull) |
| r2 | 資源 #2 | 實測每分鐘 207MB,1GiB 約 5.1 分鐘滿,預設 max_record_s 600 | HIT,折入:檔案上限照錄製上限算(S7,t_android_memstab_record_file_cap) |
| r3 | 資源 #3 | 讀碼確認 rc 不是 0 時本機檔不刪 | HIT,折入:拉不成時刪本機半截檔(S4 斷言);30 分鐘上限是拉近 GB 檔需要的,不改 |
| r4 | 資源 #4 | trace_processor 載入 1GiB 的時間與記憶體沒測 | 放行,理由見下 |
| c1 | 正確性 #1 | 同 r2;另指出原生那段訊息誤導 | HIT,折入:同 r2、同 g3 |
| c2 | 正確性 #2 | 讀碼確認 android-receipt-rerun.sh 只比 cycle 那列 | 放行,理由見下 |
| b1 | 邊界 #1 | 同 r2 | HIT,折入:同 r2 |
| b2 | 邊界 #2 | 讀碼確認 prune_old_snapshots 只刪 heap-*.pftrace | HIT,折入:skill reference 寫明 cycle.pftrace 的量級與要自己刪 run 目錄 |
| b3 | 邊界 #3 | 席位在 v58.3 列出幾個分析端 error 級計數;13 份實機錄製檔都沒誤擋 | 放行,理由見下 |
| i1 | 整合 #1(major) | 把 traced_buf_chunks_discarded 從 cycle.sql 拿掉,修前 -k t_android_memstab_cycle_data_loss 照綠(席位實測);修後三個 info 名字各自單獨非 0,同一改壞翻紅 | HIT,折入 |
| i2 | 整合 #2 | AndroidCLI 計劃的 REVISIT:2027-01-31 講的事這個分支已做完;比對驗證筆記 A 方用的是改版前範本 | HIT,折入:REVISIT 換成 SEE 指新計劃;驗證筆記標註 A 用舊範本、revalidate_when 加範本改動 |
| i3 | 整合 #3 | 同 r1(筆記寫原生那段拉檔 T_SHORT) | HIT,折入:同 r1,修後筆記說法又成立;原生計劃的「半份錄檔照 7 天刪」改成當場刪 |
| i4 | 整合 #4 | 同 b2 | HIT,折入:同 b2 |
| i5 | 整合 #5 | 兩份舊計劃仍寫 skill 釘 v57.2 | HIT,折入:原生計劃 REVISIT 與版本行改成 v58.3;逐層診斷計劃 PRIOR-ART 補換版說明 |
| i6 | 整合 #6 | RETIRE-IF 要讀消費專案 git 忽略的 stability.json,工具鏈量不到 | HIT,折入:RETIRE-IF 改成看 Issues 誤擋回報;REVISIT 改成到實驗室跑一次 600 秒收集 |
| i7 | 整合 #7 | 驗收計劃的錄製說明只提時間上限 | HIT,折入:補檔案上限;收集腳本檔頭也補 |
| i8 | 整合 #8 | ruff RUF059 在 18990 行 | HIT,折入:改成 _;同時修新測試另外兩處 RUF059 與一處 RUF005 |
| g1 | 通才 #1 | 同 r1 | HIT,折入:同 r1 |
| g2 | 通才 #2 | 同 r2 | HIT,折入:同 r2 |
| g3 | 通才 #3 | 讀碼確認 heapprofd 設定沒有 max_file_size_bytes,共用的提早結束訊息叫人查檔案上限 | HIT,折入:原生那段只說時間上限(S8) |
| g4 | 通才 #4 | 查 CHANGELOG 確認 cpufreq_period_ms 是 v24 才有;假裝置照舊版拒絕帶新欄位的設定,修前 cycle_trace failed「開不了錄製」 | HIT,折入:拿掉新欄位重開一次(S6,t_android_memstab_record_old_perfetto) |
| g5 | 通才 #5 | 同 a1 | HIT,折入:同 a1 |
| a1 | 架構對齊 #1(major) | 讀碼確認兩套列格式與兩套條件並存 | HIT,折入:cycle.sql 改用 native.sql 的 stat 格式(hex 統計名),兩支條件一字不差,收集腳本抽出共用 loss_reason;測試拿同一組 stats 比兩支判定(S5) |
| a2 | 架構對齊 #2 | 措辭與截斷跟 native_query 不同 | HIT,折入:同一支 loss_reason,同一句、同截 300 字 |
| a3 | 架構對齊 #3 | 同 r1 | HIT,折入:同 r1,NATIVE_TAIL 註解又成立 |

## 放行理由

- r4:Perfetto 載入大檔的成本是 trace_processor 本身的限制,這個改動沒有新增載入路徑;載入超過 T_LONG 時走既有「算不了追蹤檔」判不採用,不會算錯。上限改成照時間上限算之後,設定 600 秒最多約 2.4GiB,REVISIT:2027-03-31 那次實驗室收集會一起量載入時間。不修。
- c2:收據重跑腳本的用途是換分析工具版本後確認數字照舊,比對對象是收據寫下的數字;收據裡的 cycle 數字在收集當下已過「掉資料不採用」那道,掉資料的檔不會被寫成收據的期望值。重跑腳本是所有查詢共用的通用比對,為 stat 列加特例會讓它開始懂各查詢的語意。不修。
- b3:誤判的方向是保守(不採用,不會算錯數字);2026-12-04 實機 13 份錄製檔(含舊設定 12 份)都沒有分析端 error 計數非 0 而誤擋;原生配置排行那段從 2026-10 起就用同一條 error/data_loss 規則,沒有誤擋回報。計劃 RETIRE-IF 已改成 Issues 出現兩篇以上誤擋回報就回頭改條件。不修。

## 折入後驗證

- 先紅後綠:新寫與改寫的測試在修補前的實作上都紅(cycle_data_loss 7 條、loss_rule_shared 3 條、trace_pull_long_timeout 3 條、record_file_cap 1 條、record_old_perfetto 3 條),修補後綠。
- 規格閘:八條條款在分支起點(afa167a5)的實作上各自紅,換回新實作後放行留痕。
- 相關子集:-k memstab 480 過 0 紅;-k android_native 229 過 0 紅;-k receipt_rerun 6 過 0 紅(原生那段的斷言搬到新測試 t_android_native_stop_short_pull,兩個子集的數字因此一減一增)。
- ruff(專案 lint.json 的規則組 F,B,ASYNC,RUF,DTZ,E7,E9)在新測試範圍 0 條。
- 變異:對這次新寫的判斷逐條改壞 24 處(兩支查詢的三個 info 名字、等級、非 0 條件;共用函式取值欄與截斷;檔案上限的係數、下限、進位、佔位替換;半截檔刪除;原生那段逾時與說法;量測那段逾時;重試的迴圈、欄位清單、本機設定寫入;兩段的「有遺失就不採用」),24 處全被殺。第一次跑時重試迴圈的「沒有新欄位可拿也重試同一份」存活,改寫成 dict.fromkeys 並補「原生那份開不了只試一次」案例後殺掉。
