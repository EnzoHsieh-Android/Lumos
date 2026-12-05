# r2 收貨紀錄(code-穩定性錄製防截斷)

preflight-4: ran

## 派工與收貨

- 2026-12-04 派七席(正確性、資源、邊界與輸入、合約與圖譜一致〔整合〕、通才、架構對齊、資安),都是 sonnet,材料依 r2-dispatch.json(凍結快照 r2-snapshot.patch,範圍 afa167a5..e910e5db;修補鏡頭 1c82f0b9..e910e5db,r2-repair.patch、r2-repair-binding.json、r2-behavior-cases.json)。
- 七席報告從子代理逐字稿取出存檔(完成通知會把 < > 轉成跳脫字);七席全部交回之後才寫進卷證,收齊前沒動工作目錄。各席都沒動 repo 根的 git(reflog 只有編排者自己的提交;各席在臨時目錄建的修前、修後工作樹都已移除,`git worktree list` 沒有殘留)。
- 格式退回重寫,編排者沒改報告內容:資安、資源兩席各有一句引句引了凍結快照外沒改到的段落,正確性席引句跨兩行、重寫時又把外層「」拿掉(再退一次);三席重寫後內容與嚴重度不變。
- 整合席 F5 的「severity: minor ⚠」用 lumos report-normalize --write 做純格式搬移(⚠ 移到下一行),沒動等級。
- 收貨三道:quote-check 七份全數錨定;refcheck 七份 missing 0、out_of_range 0;seat-check 只有「沒提到派工材料檔名」與已改寫引句的觀測。
- 席位臨時目錄 /tmp/lumos-seat-work/code-穩定性錄製防截斷/ 這一輪收齊後刪了兩席留下的子目錄(正確性、通才);其餘席自己刪。

## 先查世界

- 測試抓不到新加的分支(b1、c1、g2):PRIOR-ART: Google〈Practical Mutation Testing at Scale〉(https://arxiv.org/pdf/2102.11378)對改動行逐行挑壞法;cargo-mutants `--in-diff`(https://mutants.rs/in-diff.html)只變異差異裡的行。採用:對這次修補新寫與改到的判斷逐行有系統地改壞(比較換鄰居、條件反轉、且或拿掉一邊、刪陳述、常數改),不再只挑席位點名的。不採:只補席位點名的那一處(r1 也是只補點名的,這輪又冒出沒點名的分支)。
  方向:對 — r1 整合席(major)與 r2 邊界席(major)同屬「改壞了測試照綠」,r1 的變異清單是手挑 24 處、漏了修補新加的 except 分支;問題在變異沒涵蓋全部新判斷,不在用變異這個方向。來源:https://arxiv.org/pdf/2102.11378 、https://mutants.rs/in-diff.html
- 核心 ftrace 溢位看哪個計數(c2):PRIOR-ART: Perfetto buffers 文件寫 FtraceCpuStats 在錄製開頭與結尾各記一次、overrun 非 0 代表掉資料;stats 表有 ftrace_cpu_overrun_begin、_end、_delta 三個名字(本機 v58.2 對真實錄製檔查得到);新版 Perfetto 另加 ftrace_cpu_has_data_loss(data_loss 級,原本的等級條件就抓得到)並把 delta 降成 info。採用:看 _delta(這次錄製期間新增的),不看累計的 _end。來源:https://perfetto.dev/docs/concepts/buffers 、https://perfetto.dev/docs/analysis/sql-stats 、https://pigweed.googlesource.com/third_party/android/platform/external/perfetto/+/2697079f4d87e72a80cac5babd1dc2b4eea7b4da
- 舊版 perfetto 降級重開要不要在逾時時做(r2):PRIOR-ART: AWS Well-Architected REL05-BP03 寫只重試重試解得了的錯;Azure 暫時性錯誤指引把「被拒」(4xx 類)當重試解不了、要走替代路徑。我們的重開不是原樣重試,是換一份降級設定(替代路徑),只對「設定被拒」有用;逾時多半是無線斷線,換設定解不了。採用:裝置回了非 0 回傳碼才降級重開,逾時直接回報。不採:看錯誤訊息字樣判是不是不認得欄位(各版 perfetto 措辭不同)。來源:https://docs.aws.amazon.com/wellarchitected/latest/framework/rel05-bp03.md 、https://learn.microsoft.com/azure/architecture/best-practices/transient-faults
- 文件與說明沒跟上修補(i1、i2、i3、i4)、寫法對齊鄰居(a2、a3):照專案既有做法(計劃範圍與條款同步、驗證筆記的 revalidate_when、同檔鄰居函式在內部組原因字串、常數成組擺放)修,不涉外部規格,沒另查。

## 重現表

| id | 來源 | 重現 | 判定 |
|---|---|---|---|
| r1 | 資源 #1 | 讀碼確認 prune_old_snapshots 只刪 heap-*.pftrace;android-receipt-rerun.sh 靠 manifest 路徑指到錄製檔 | 放行,理由見下 |
| r2 | 資源 #2 | 新測試:start_record 開錄回 None(逾時)時修前開了兩次錄製 | HIT,折入:逾時不降級重開(S6 補一句,t_android_memstab_record_old_perfetto) |
| i1 | 整合 #1 | grep 計劃〈範圍〉第 1 點仍寫檔案上限 1GiB | HIT,折入:改成照錄製上限算 |
| i2 | 整合 #2 | 驗證筆記寫舊的 `stat:<名>` 格式、1GiB | HIT,折入:標明格式改過、補現行查詢在兩份真實錄製檔上的結果與沒重跑到的部分,revalidate_when 加遺失判定名單與列格式 |
| i3 | 整合 #3 | native_query 說明與原生計劃第 4 點只寫 error/data_loss | HIT,折入:兩處補三個 info 級遺失計數;原生計劃 S14 講的是 heapprofd 計數、不在三個名字裡,照舊成立 |
| i4 | 整合 #4 | skill 只用日期判有沒有叫醒與時脈 | HIT,折入:skill 寫明降級重錄時看 run 目錄 record.pbtxt 有沒有 compact_sched |
| i5 | 整合 #5 | 席位重跑 loss_reason 新舊格式互配 | 放行,理由見下 |
| a1 | 架構對齊 #1 | cycle.sql 結尾 ORDER BY 1;讀者都不靠順序(cycle_numbers 用 any/next、收據重跑用第一欄當鍵) | 放行,理由見下 |
| a2 | 架構對齊 #2 | stop_record 的 limits 由呼叫端傳整句 | HIT,折入:改成 file_cap 旗標,原因字串在函式裡組 |
| a3 | 架構對齊 #3 | NEWER_CFG 插在 NATIVE_* 中間 | HIT,折入:移到 NATIVE_FINISH 之後 |
| g1 | 通才 #1 | 原生查詢多算三個 info 計數,heapprofd 設定是 DISCARD | 放行,理由見下 |
| g2 | 通才 #2 | 同 b1 | HIT,折入:同 b1 |
| b1 | 邊界 #1(major) | 拿掉 cycle_numbers 的 try/except,-k android_memstab 照綠(席位實測) | HIT,折入:stat 列 hex 壞與數字壞兩案端到端跑收集腳本,結果檔照寫、cycle_trace failed 說看不懂(S2,t_android_memstab_cycle_data_loss) |
| c1 | 正確性 #1 | 同 b1(except 換成 KeyError 照綠) | HIT,折入:同 b1 |
| c2 | 正確性 #2 | 本機 v58.2 查真實錄製檔 stats,begin、end、delta 三個名字都有 | HIT,折入:兩支查詢改看 ftrace_cpu_overrun_delta;測試加 begin、end 非 0 不算掉資料(S5) |

## 放行理由

- r1:cycle.pftrace 是 L1 往下查與收據的對象,收據靠 manifest 裡的路徑指著它(android-receipt-rerun.sh 照路徑重跑),比照快照 7 天自動刪會讓舊收據重跑不了;快照的 7 天是含個資的保存規則(人裁),不是容量規則,不該順手套到別的檔。skill reference 已寫明量級與要自己刪 run 目錄。計劃的 REVISIT:2027-03-31 那次實驗室收集一起量反覆收集後 run 目錄多大,再決定要不要自動刪。不修。
- i5:範本由 lumos 的安裝清單整組寫進消費專案(scripts/lumos 的範本清單),手動挑檔複製不是支援的路徑;新錄製設定配舊收集腳本時佔位字樣沒換掉,perfetto 會直接拒絕、明確失敗;新收集腳本配舊查詢只是少了遺失偵測,跟這個功能之前的行為一樣。不修。
- a1:輸出順序沒有任何讀者依賴(正確性席與邊界席都實測確認),拿掉 ORDER BY 會讓收據裡同一支查詢的輸出順序跟舊收據不同,換來的只是寫法跟鄰居一樣。不修。
- g1:heapprofd 設定的緩衝區滿了會丟資料,traced_buf_chunks_discarded 非 0 就是真的掉了(邊界席同判);判錯的方向是保守(不採用,不會算錯),計劃 RETIRE-IF 看 Issues 誤擋回報。不修。

## 席位 ⚠ 交編排者判的

- 架構對齊席:版本不夠時現在有「擋下」(NATIVE_MIN_SDK)與「降級重開」兩種。判:不是第二種做法——NATIVE_MIN_SDK 擋的是功能本身不支援(heapprofd 要 Android 11),降級重開處理的是設定欄位不認得、功能照樣能做;兩者解的不是同一件事。
- 架構對齊席:遺失名單寫在兩支查詢。判:SQL 範本無法共用,已有同一組 stats 比兩支判定的測試守著,不是兩套規則。

## 折入後驗證

- 先紅後綠:新寫與改寫的測試在折入前的實作(e910e5db)上紅:cycle_data_loss 1 條(ftrace_cpu_overrun_delta 非 0 沒輸出)、loss_rule_shared 2 條(delta 該算、end 不該算)、record_old_perfetto 1 條(逾時也降級重開了兩次);折入後綠。b1 那組(stat 列 hex 壞、數字壞)在折入前就綠——程式已經接住,缺的是守它的測試;拿掉 try/except 或改接 KeyError 時翻紅(見下方變異)。
- 相關子集:-k android_memstab 514 過 0 紅;-k android_native 229 過 0 紅;-k receipt_rerun 6 過 0 紅。
- 現行查詢在真實錄製檔上:兩份 2026-10 量測錄製檔(Citrus_KDS-e2e)用 trace_processor v58.2 跑,只有 cycle 列;stats 裡溢位的 begin、end、delta 都是 0。
- 變異(連兩輪測試缺口,照手冊對這個分支新寫的判斷逐行有系統地改壞):
  - 第一批 31 處(r1 的 24 處換成現行寫法,加 delta 名字兩支各改回 end、拿掉、file_cap 對調兩處、逾時判斷兩種改法、except 改 KeyError):31 處全殺。
  - 第二批 26 處逐行(且或拿掉一邊:cycle_numbers 的回傳碼與 cycle 列、loss_reason 的 stat 與寬度、開錄的回傳碼與 pid、拉檔的回傳碼與檔案在、刪半截檔的檔案在與不是捷徑;條件反轉;SUM 改 MAX;GROUP BY 加 idx;不 hex;值 != 0 改 > 1(兩支);解碼改 latin-1;頓號拿掉;break 改 continue;正則拿掉行首空白、改不錨定搜尋):第一次跑 12 殺 14 存活,存活全落在這個分支新寫的行;補 12 條斷言後重跑 25 殺 1 存活。
  - 存活 1 處判等價:舊設定欄位的比對改成不錨定的 re.search,只會多拿掉提到 compact_sched 或 sys_stats_config 字樣的註解行(範本裡兩個欄位都是單行大括號,沒有別的設定行含這兩個字),推上裝置的設定內容不變。
