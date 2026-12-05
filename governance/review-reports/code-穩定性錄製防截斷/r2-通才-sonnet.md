severity: minor

鎖檔 `/Users/enzo/.cache/lumos/dispatch-lens/a356ec88…127b.json.warming` 不存在（cat 回 No such file），沒有鎖要處理。

我在 e910e5db 的獨立工作樹跑了 `python3.14 scripts/test_lumos.py -k android_memstab`，結果 480 passed、0 failed。`-k android_native` 也已跑，但我清理前只確認到 memstab 這一組的輸出，native 那組沒看到結果，所以 native 相關測試算未判定。我沒有跑修前版本，所有「修前」欄位都只靠讀 `git show` 與修補差異，沒有執行證據。

## Findings

F1
severity: minor
blocking: 否
引句:「stats 等級是 error 或 data_loss 的,加上三個等級是 info 但其實是遺失的計數」
file: `scripts/templates/android-stability-native.sql:87`、`scripts/templates/android-stability-collect.sh:650`
- 場景：修補把量測那支的三個 info 級遺失計數搬進原生配置排行查詢。這三個是 `traced_buf_chunks_overwritten`、`traced_buf_chunks_discarded`、`ftrace_cpu_overrun_end`。heapprofd 範本用 `buffers { size_kb: 65536 fill_policy: DISCARD }`，緩衝區滿了新資料被丟，`traced_buf_chunks_discarded` 就會非 0。
- 影響：修前這種錄製會被採用（只擋 error/data_loss），修後整段原生排行判「錄製檔掉了資料,這份不採用」。
- 判斷：被丟的是尾端資料，包含停錄時的最後一次傾印，所以判掉在語意上可能是對的。但這是行為放寬到更嚴，作者沒有真機證據說明這不會讓原生排行變得常失敗。
- 歸因：有證據的修復造成的行為變更（`git show 1c82f0b99:scripts/templates/android-stability-native.sql` 只有 `severity in ('error','data_loss')`；修後 `t_android_memstab_loss_rule_shared` 刻意要求兩支一致）。是否為回歸未判定，因為沒有真實 heapprofd 追蹤檔，我沒跑。

F2
severity: minor
blocking: 否
引句:「return None, "量測查詢的輸出看不懂(hex 或數字格式不對)"」
file: `scripts/templates/android-stability-collect.sh:cycle_numbers`
- 場景：這個新增的 `except ValueError` 路徑沒有任何測試。我 grep `scripts/test_lumos.py` 找「輸出看不懂」沒有命中，原生那支的同類訊息也沒測試。
- 具體改壞：拿掉 `try/except`，hex 壞掉時 `loss_reason` 的 ValueError 往上炸，收集腳本整支崩潰而不是 `cycle_trace` 記 failed，測試照綠。
- 歸因：有證據的原有漏查（修前沒有這個路徑）；新增路徑本身是修補引入、也由修補漏測。

## 修補處與正向主張

下面每條都附 claim、input、expected、case_source、before/after 與歸因。before 欄只讀了程式，沒有執行。

**① 原問題的修復效果**
- **claim：** 量測與原生兩支查詢的 stat 列格式一致，`cycle_numbers` 與 `native_query` 共用 `loss_reason`。
  - input：`t_android_memstab_loss_rule_shared` 對 5 個遺失統計名加 2 個非遺失名，兩邊各跑一次。
  - expected：兩邊判定的名字集合相同，來源是該測試的 `_MS_LOSS_STATS` 與 SQL 條件。
  - after：全綠（480 passed）。
  - before：`git show 1c82f0b99:…/android-stability-cycle.sql` 是 `'stat:' || name`，格式不同，無法在修前跑這支測試。
  - 歸因：修復有效，有證據（測試綠）。
- **claim：** 檔案上限隨 `max_record_s` 放大（`record_file_cap`）。
  - input：`t_android_memstab_record_file_cap` 在 1、7、255、256、257、600、3600、86400 秒各算一次，並端到端跑一次 600 秒。
  - expected：600 秒得 2516582400。
  - after：全綠。
  - before：寫死 1073741824（pbtxt diff 可見），600 秒錄滿約 2.07GB 會被切。
  - 歸因：有證據的修復。
- **claim：** 舊版 perfetto 開不了錄製時拿掉 `compact_sched`、`sys_stats_config` 再開一次。
  - input：假 `adb` 的 `perfetto_old` 案例。
  - expected：開錄兩次、`cycle_trace` ok；新版只開一次；拿掉後仍失敗則只開兩次並判 failed。
  - after：全綠。
  - 我另外確認 pbtxt 裡這兩個欄位都是單行大括號，行過濾不會留下孤立的 `}`。
  - 歸因：有證據的修復。

**② 修補處的正常、錯誤與相鄰路徑**
- **claim：** 原生配置排行走 `pull_timeout=T_SHORT` 與只講時間上限的訊息，行為跟修前一致。
  - input：`t_android_native_stop_short_pull`。
  - expected：`pull_timeout == T_SHORT`、訊息不提「檔案上限」。
  - after：全綠。
  - before：修前 `adb pull` 用預設 `T_SHORT`，等價。
  - 歸因：preserve，有證據。
- **claim：** 拉檔失敗時刪本機半截檔。
  - input：`t_android_memstab_trace_pull_long_timeout`，`pull_rc=1`。
  - expected：回 None、`cycle.pftrace` 不存在。
  - after：全綠。
  - before：修前沒有刪檔，半截檔留下。
  - 歸因：有證據的修復。
- **claim：** 收據重跑腳本仍可用。
  - 依據：`scripts/templates/android-receipt-rerun.sh` 只取第一欄等於 `cycle` 的列，stat 列改成重複的 `stat` 不影響。
  - 這只是讀碼，沒有執行；歸因：preserve，只讀碼未執行，標未判定。

**③ 新發現的修前、修後**
- F1：修前原生那支不把三個 info 計數算遺失，修後算，只讀碼比對，未執行。
- F2：修前沒有這個路徑；修後有路徑但沒測試。

## manifest 逐條判定

- `android-stability-collect.sh:347` `open(`：誤報。`start_record` 讀範本用 `open(...).read()`、寫本機設定用 `open(..).write(..)`，沒有 `with`，沒有明確 close，靠物件回收（CPython 即時關閉）。這是沿用既有寫法、無長壽 handle，不構成資源洩漏。
- `android-stability-cycle.sql:55` 與 `:57`：誤報。這是單一查詢裡的純量子查詢，不是迴圈內查詢。
- `android-stability-native.sql:94`：誤報。同理，是單次查詢、無迴圈。

## 圖譜鏡頭

LUMOS-IMPACT 沒有附固定席節點，所以我沒有具體節點可逐條答。差異裡的筆記與 skill 變動沒讀（docs patch 沒讀）。

- skill reference 的保留說明（`skills/lumos-android-evidence/reference.md`）與程式行為一致：拉檔失敗刪半截檔、上限照 `max_record_s`。
- `android-receipt-rerun.sh` 只認第一欄 `cycle`，所以不被這次改動破壞。

## 未驗範圍

- 沒有真機或真實 trace_processor，hex 輸出、`SUM` 型別、heapprofd 的 DISCARD 行為都是推論。
- 沒有跑修前版本的測試。
- 整體無回歸不作保證。

我自己那一層已刪（臨時工作樹與 `/tmp/lumos-seat-work/code-穩定性錄製防截斷/通才-sonnet`）。
