severity: minor

說明:要我查的 `.warming` 鎖檔 `/Users/enzo/.cache/lumos/dispatch-lens/a356ec88…7348127b.json.warming` 不存在,所以沒有鎖可處理,也沒刪任何東西。這次沒附固定席筆記,圖譜鏡頭只能依 diff 裡的筆記判。

F1
severity: minor
blocking: 否
引句:「錄製設定範本:加叫醒、時脈事件與輪詢,開 compact_sched,改 write_into_file(每 2.5 秒寫檔、每 10 秒 flush),檔案上限 1GiB。」
file: `docs/lumos-toolchain-knowledge/Projects/穩定性錄製補叫醒時脈與防截斷_計劃.md`〈範圍〉第 1 點
- 場景:同一份計劃的第 3 點與 S7 寫的是「檔案上限照錄製上限算(每秒 4MiB、最少 1GiB)」,第 1 點卻還是寫死 1GiB。照第 1 點實作,預設 600 秒約 5 分鐘就被截斷。
- 歸因:有證據的修復回歸。第 1 點是上一輪修補沒同步改到的舊句。
- 查證:`grep -n "1GiB" 該檔` 後版第 1 點仍是 1GiB。`git show 1c82f0b99:<檔>` 前版當時一致,就是 1GiB。

F2
severity: minor
blocking: 否
引句:「cycle 列之後多一列 `stat:traced_buf_chunks_overwritten,4680`;新設定那份只有 cycle 列。」
file: `docs/lumos-toolchain-knowledge/Verification/2026-12-04_穩定性錄製截斷實機重現與新設定.md`〈改好的查詢在真實錄製檔上〉
- 場景一:這個輸出格式已經不是現在的查詢輸出。修補後 `android-stability-cycle.sql` 輸出 `stat,<hex 統計名>,0,0,<值>`。接手的人照這篇筆記去對真實錄製檔會對不上。
- 場景二:這篇驗證宣稱「改好的查詢在真實錄製檔上」通過,但現行查詢形式沒有在真實 trace_processor 上跑過,`valid_under` 與 `revalidate_when` 也沒把這點寫進去。
- 同一篇的「檔案上限 1GiB 實際被撞到的情況沒在實機上跑」也是舊上限的說法。
- 歸因:有證據的修復回歸。前版(`1c82f0b99`)寫的是 `stat:<名>` 格式,當時與 SQL 一致。

F3
severity: minor
blocking: 否
引句:「→ stats 有 error 或 data_loss → 一列記帳都沒有。」
file: `scripts/templates/android-stability-collect.sh` 的 `native_query` docstring(約第 580 行)
- 同一個語意在別處也沒跟上:`docs/lumos-toolchain-knowledge/Projects/原生記憶體增長提示_計劃.md` 第 157 行寫「`stat`(stats 裡 severity 是 error 或 data_loss、值非 0 的每一項)」。
- 這次修補讓原生查詢多收三個 info 級計數:`traced_buf_chunks_overwritten`、`traced_buf_chunks_discarded`、`ftrace_cpu_overrun_end`。兩處敘述都沒更新,接手的人會以為 info 級計數不影響原生那段的判定。
- 原生計劃的 S14 還寫「stats 只有 info 等級的 heapprofd 計數非 0 時 → ok」,現在對這三個計數不成立。
- 歸因:有證據的修復回歸。前版原生查詢只收 error 與 data_loss。
- 查證:`git diff 1c82f0b99..e910e5db5 -- scripts/templates/android-stability-native.sql` 看得到判定條件改變。

F4
severity: minor
blocking: 否
引句:「這份檔有叫醒資訊與 CPU 時脈(2026-12-04 起的錄製設定;更早錄的沒有),主嫌是等待時照下面「留在 L1」順著喚醒鏈追」
file: `skills/lumos-android-evidence/SKILL.md:77`
- 場景:舊版 perfetto 的裝置會觸發 `start_record` 的重試,拿掉 `compact_sched` 與 `sys_stats_config` 再錄。這時 `cycle.pftrace` 沒有時脈輪詢,收集結果也沒有任何標記。skill 的條件只用日期區分,沒提這種「新設定但降級」的檔,照做會去追不存在的叫醒鏈與時脈資料。
- 歸因:有證據的修復回歸。重試路徑是這次修補新加的,前版沒有。
- 查證:`sed -n 340,355p scripts/templates/android-stability-collect.sh`。

F5
severity: minor
⚠
blocking: 否
引句:「兩支查詢的判定條件一字不差;沒有遺失時跟原本一樣只有一列 cycle。」
file: `scripts/templates/android-stability-collect.sh` 的 `loss_reason`,以及 `scripts/lumos:37515` 的安裝清單
- 場景:消費專案只更新到部分範本時(範本平常是整個目錄一起安裝,所以這是自行挑檔複製的情況),遺失偵測會靜默失效。
- 新收集腳本配舊 `cycle.sql`(輸出 `stat:<名>`):`loss_reason` 回 None,被蓋掉前段的數字照樣採用。
- 舊收集腳本(`startswith("stat:")`)配新 `cycle.sql`(輸出 `stat`):同樣靜默漏判。
- 重跑結果:新收集腳本配舊格式的列 `("stat:traced_buf_chunks_overwritten","4680",…)` → `None`;配新格式 → `錄製檔掉了資料或有錯誤,這份不採用:traced_buf_chunks_overwritten=4680`;舊收集腳本邏輯對新列 → `[]`。重跑方式:從 `collect.sh` 取出 `loss_reason` 後 exec。
- 另一個組合是舊收集腳本配新 `record.pbtxt`,佔位字樣 `__MAX_FILE_BYTES__` 沒被換掉,perfetto 會直接拒絕設定,這條會明確失敗,不算靜默。
- 歸因:有證據的修復回歸,但只對已經拿到 `1c82f0b99` 版範本的消費專案成立。對更早的複本,遺失偵測本來就不存在。未判定的是實際有沒有消費專案只更新部分範本。
- 受影響是個別範本被單獨複製的專案。

manifest 逐條判定
- 第 1 條,`collect.sh:347` 的 `open(`:誤報。`open(local,"w").write(c)` 不用 with,但在 CPython 立刻關檔,一次性腳本,寫入失敗會直接丟例外。前版也是同樣寫法。
- 第 2、3 條,`cycle.sql:55`、`:57` 的 `SELECT…FROM`:誤報。是單次的標量子查詢與 UNION 分支,不在迴圈裡。
- 第 4 條,`native.sql:94` 的 `SELECT…FROM stats`:誤報。單次聚合,沒有 N+1。

三問回答
- 原問題修復效果:修復部分成立,證據有限。
  - 判定條件、輸出格式與 `loss_reason` 收斂成同一支(F5 的重跑輸出為證)。
  - 但本席只讀程式與靜態重跑,沒有在真實 trace_processor 上跑兩版,「已修復」的行為證據標未判定。
- 修補處的正常、錯誤與相鄰路徑:
  - 錯誤路徑:`stop_record` 拉檔失敗刪半截檔,`os.unlink` 前有 `islink` 判斷,讀來成立。
  - 相鄰路徑:原生那段 `pull_timeout=T_SHORT`,沒有被改成長逾時。`start_record` 的 `dict.fromkeys((cfg, old))` 讓 heapprofd 設定(沒有新欄位)只試一次,成立。
  - 部分欄位更新的消費專案(F5)與降級後的 skill 說明(F4)是相鄰路徑上沒有守住的地方。
- 新發現同一案例在修前與修後:
  - F1、F2、F3、F4 的修前、修後內容用 `git show 1c82f0b99:<檔>` 對 `e910e5db5` 比對得到(兩版差在說法與格式)。
  - F5 修前版的收集腳本與 `cycle.sql` 彼此一致,所以是修後才出現的相容性缺口。

未驗範圍:沒跑真實裝置與 trace_processor,沒跑測試總檔,沒對照修前版的完整行為差異。

我的暫存目錄已用字面指令刪除。
