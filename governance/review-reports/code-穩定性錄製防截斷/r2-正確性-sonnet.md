severity: minor

審查範圍是修補提交 1c82f0b9 到 e910e5db,並對照 afa167a5 起的完整改動。我沒有找到 major 或 blocker。

## F1
severity: minor
blocking: 否
引句:「return None, "量測查詢的輸出看不懂(hex 或數字格式不對)"」
file: `scripts/templates/android-stability-collect.sh:325`(`cycle_numbers`)

- **失敗場景**:`cycle_numbers` 新增的 `try/except ValueError` 沒有測試守著。
  - 我在修後版本把 `except ValueError` 改成 `except KeyError`,跑 `-k android_memstab`,結果 480 passed, 0 failed,測試照綠。
  - 這個改壞放行後,`stat` 列的 hex 或數字壞掉時,`ValueError` 會一路冒出去。收集腳本整支崩潰,不寫 `stability.json`,而不是把 `cycle_trace` 判成 failed。
  - 原生那段有對應案例,在 `scripts/test_lumos.py:19569`,量測這段沒有。
  - 現實觸發條件很弱,因為 `hex()` 與 `SUM` 的輸出本來就合法,所以只列 minor。
- **歸因**:有證據的修復新增的缺口。修前版本沒有這條分支。
- **兩版證據**:修前版本沒有 `try/except`,沒有可比較的同一案例。修後版本的改壞結果見上。

## F2 ⚠ 判不準,交編排者
severity: minor
blocking: 否
引句:「OR name IN ('traced_buf_chunks_overwritten', 'traced_buf_chunks_discarded', 'ftrace_cpu_overrun_end'))」
file: `scripts/templates/android-stability-cycle.sql:57-58`、`scripts/templates/android-stability-native.sql:94-95`

- **疑點**:用 `ftrace_cpu_overrun_end` 當遺失判定,語意可能偏寬。
  - 真實追蹤檔的 stats 表裡有 `ftrace_cpu_overrun_begin`、`ftrace_cpu_overrun_end`、`ftrace_cpu_overrun_delta` 三個名字,等級都是 info。
  - `_end` 是錄製結束時核心的累計計數。只有 `_delta` 才是這一次錄製期間新增的。
  - 如果裝置上先有別的 ftrace 使用者,讓 `begin` 是 3、`end` 也是 3、`delta` 是 0,這條查詢仍會輸出 `ftrace_cpu_overrun_end=3`,這份 cycle_trace 被判不採用。
- **未能確認**:我沒有 `begin > 0` 的真實追蹤檔。本機 14 份 `cycle.pftrace` 的這三項都是 0,沒有誤擋。我也沒做 `begin=end=3` 的重現,所以不是已證實的誤擋,是判斷用 `_end` 或 `_delta` 的疑問。
- **歸因**:未判定。

## 驗過的主張

**① 原問題的修復效果**
- **claim**:兩支查詢的 stat 列同格式、同判定;原生那段不再失敗地拉 1GiB;舊版 perfetto 能降級重開。
- **input**:自己用 python 手刻最小 protobuf `lossy.pftrace`(`trace_stats` 的 `chunks_overwritten=5`、`chunks_discarded=7`),用真的 trace_processor v58.2 跑兩版的 `android-stability-cycle.sql`。
- **before**:輸出 `"stat:traced_buf_chunks_discarded",7,0,0,0` 這種把名字併進第一欄的格式。
- **after**:輸出 `"stat","7472...",0,0,7`,第一欄 stat、第二欄 hex 統計名、最後一欄值。收集腳本的 `loss_reason` 解得回名字。
- **expected 出處**:計劃條款 S2、S5,及 `native.sql` 的既有格式。
- **case_source**:我自建。
- **attribution**:有證據的修復效果。
- 補充:修後 `-k android_memstab` 為 480 passed,`-k android_native` 為 229 passed。這只能說明測試通過,不是單獨的修復證據。

**② 正常、錯誤與相鄰呼叫路徑**
- **正常檔不誤擋**:修後的 cycle 查詢跑過本機既有 14 份真實 `cycle.pftrace`,其中 3 份細查,輸出都只有 `cycle` 一列、沒有 stat 列。
- **缺 stats 列的檔照舊**:空追蹤檔輸出 `"cycle",-1,0,-1,0`。
- **排序假設**:收集腳本、收據重跑腳本都不依賴 `ORDER BY 1` 讓 cycle 排在 stat 前面。
  - `cycle_numbers` 用 `any(...)` 與 `next(...)` 找 cycle 列。
  - 收據重跑腳本用第一欄當鍵。
  - 實測 cycle 列確實排第一。
- **CSV 切欄**:`loss_reason` 以 `c[0]=="stat" and len(c)==width` 判列,cycle 寬 5、native 寬 7,兩寬度的真實輸出都對得上。
- **`record_file_cap`**:`max_record_s` 在 `scripts/lumos:47905` 被限制在 1 到 86400,不會有 NaN 或字串進來。
- **`stop_record`**:新增的關鍵字參數有預設值,量測那段的呼叫端不用改。
- **舊版 perfetto 降級**:原生那段只試一次。測試案例會驗證這個行為,但沒有在實機舊版 Android 上驗。
- **新舊互讀**:
  - 新收集腳本讀舊 SQL:沒有 stat 列,照舊可用,只是失去遺失偵測。
  - 新 SQL 用舊收集腳本:舊收集腳本只挑 `cells[0]=="cycle"` 的列,不受影響。
  - 新 pbtxt 配舊收集腳本:`__MAX_FILE_BYTES__` 不會被換掉,perfetto 會拒絕設定。這是配套範本必須一起抄,我沒有另列 finding。

**③ 新發現在兩版的對照**
- F1、F2 在修前版本都沒有對應案例,不能歸因為修補造成的回歸。

**未驗範圍**
- 真實裝置上的 perfetto:`write_into_file` 與 `max_file_size_bytes` 的停止行為、`kill -TERM` 後檔案是否完整、舊版 perfetto 對 `compact_sched` 與 `cpufreq_period_ms` 的拒絕訊息,都只靠測試替身和設定欄位語意,沒有實機驗證。
- 新增的叫醒與時脈事件在真機會不會讓 `ftrace_cpu_overrun_end` 或其他 error 級 stats 變成常態非 0,我沒有新設定錄出來的真實追蹤檔可查。

## pitfalls manifest 4 條
- `collect.sh:347` 的 `open(local, "w").write(c)`:誤報。CPython 立即關檔,同檔原有寫法一致,錯誤路徑上也沒有留下開著的 handle。
- `cycle.sql:55`、`:57`、`native.sql:94` 的「是否在迴圈內、造成 N+1」:誤報。這是單次 `UNION ALL` 加 `GROUP BY` 的一次性聚合,沒有迴圈。

## 圖譜鏡頭
這次沒有附固定席節點,備援段不是合約,故不逐條答。

## 角色鏡頭
- be-api-compat:對外輸出的 `stability.json` 結構不變,只有 `cycle_trace.reason` 的字串改了。
  - 我查過 `scripts/lumos` 與 `skills`,沒有程式比對那些字串。
  - 查詢輸出多出的 `stat` 列也不影響舊讀法(見上述新舊互讀)。
- be-authz:沒有端點,不適用。
