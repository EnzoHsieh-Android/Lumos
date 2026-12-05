severity: minor

鎖檔 `a356ec88…json.warming` 不存在（cat 回 No such file），不需處理。

## 問 1：分層與依賴方向 — 對齊
- `loss_reason` 是放在 `scripts/templates/android-stability-collect.sh:310` 的共用函式，位置和 `tp_rows`（同檔:265，「三支查詢共用」）一樣。量測與原生兩段都呼叫它：`cycle_numbers`、`native_query`。
- 新碼沒有跨層直呼，仍是 collect.sh 呼叫 `tp_rows`，再呼叫 .sql 範本。
- `__MAX_FILE_BYTES__` 在 `start_record:337` 與 `__PROCESS__`、`__DURATION_MS__` 同一條 replace 鏈換掉，沒有另開替換路徑。對照 `android-stability-heapprofd.pbtxt` 的佔位寫法，一致。
- 測試放在 `scripts/test_lumos.py`，用 `_ms_*` 輔助與 `fake/` 旗標檔（`perfetto_old`、`tp_cycle_loss`），和既有 `perfetto_fails`（:24592）同一套。`S<n>:` 編號在檔內本來就重複，不算新做法。

## 問 2：命名與錯誤處理 — 大致對齊，兩處小差異
- 各段回 `(None, 原因)`：`cycle_numbers` 的三個失敗分支（rc、ValueError、lost）全部符合。
- 查詢範本用第一欄當鍵：cycle.sql 多出的列第一欄是 `'stat'`，`receipt-rerun.sh:67` 以 `split(',')[0]` 取鍵仍成立。
- stat 列寫法：兩支 SQL 的判定條件已一字不差，並由 `t_android_memstab_loss_rule_shared` 比對。

**F1**
severity: minor
blocking: 否
引句:「ORDER BY 1;」
file: `scripts/templates/android-stability-cycle.sql:58`
- cycle.sql 的結尾用 `UNION ALL … ORDER BY 1`，靠字串排序讓 `cycle` 排在 `stat` 前面。
- 對照 `android-stability-native.sql:93` 沒有 ORDER BY，也沒有靠排序決定列的先後。
- 同類補欄位處，cycle 用 `0, 0` 填，native 用 `'', ''`。兩支格式同樣是「第二欄 hex、最後一欄值」，只差填充值，結構對。
- 歸因：未判定（修前 cycle.sql 完全沒有 stat 列，不是 r2 修補才引入；本席沒另行驗證）。

**F2**
severity: minor
blocking: 否
引句:「def stop_record(rec, run_dir, local_trace="cycle.pftrace", pull_timeout=T_LONG,」
file: `scripts/templates/android-stability-collect.sh:370`
- `limits=` 參數讓呼叫端傳入整句說明文字。鄰居函式（`perfetto_alive`、`snapshot`、`native_query`）的原因字串都在函式內組好，沒有「由呼叫端傳散文」的先例。
- 結構是單一 `stop_record`，沒有分成兩套，所以只算命名與錯誤處理層級的不一致。
- 歸因：有證據的修復回歸。該參數是 e910e5db 新增，修前 `stop_record` 沒有 `limits` 與 `pull_timeout`；修前原因字串是寫死的單一句。

**F3**
severity: minor
blocking: 否
引句:「NEWER_CFG = ("compact_sched", "sys_stats_config")」
file: `scripts/templates/android-stability-collect.sh:40`
- 這個常數插在 `NATIVE_TAIL` 與 `NATIVE_FINISH` 之間，拆開了 `NATIVE_*` 一組。
- 純位置問題，歸因：有證據的修復回歸（修前沒有此常數）。

## 問 3：第二種做法
未發現 major。以下為 ⚠，交編排者判：

- ⚠ `start_record` 新增「舊版 perfetto 拒絕設定就拿掉欄位重試」（`collect.sh:345-352`）。專案原有的版本相容做法是 `NATIVE_MIN_SDK` 擋下並說明原因，沒有降級重試的先例。
- 這是新能力，不是第二套重複做法，且有測試涵蓋：`t_android_memstab_record_old_perfetto`、`t_android_memstab_trace_pull_long_timeout`。
- 但專案裡「版本不夠怎麼辦」現在有「擋下」與「降級重試」兩種，我判不準算不算第二種，所以不硬判 major。
- ⚠ 三個遺失計數名單同時寫在 cycle.sql 與 native.sql 兩處。SQL 無法共用，已有同一組 stats 比兩支判定的測試守住，且檔頭註解寫明「兩支改一起」。這是有守衛的重複，不是兩套規則。

## 三問回覆
1. **原問題的修復效果：已修復，有證據。** 同案例「三個 info 級遺失計數單獨非 0 時，量測查詢要輸出它」：
   - 前：修前樹跑 `-k android_memstab_cycle_data_loss` 回 10 passed，`loss_rule_shared` 與 `record_old_perfetto` 在修前樹被判「選中 0 個測試」（測試不存在）。
   - 後：修後樹 `cycle_data_loss` 19 passed、`loss_rule_shared` 18 passed、`record_old_perfetto` 8 passed。
   - 歸因：有證據的修復回歸不成立，比較對象是修前不存在的新測試。cycle_data_loss 修前只 10 條斷言，修後 19 條，是新增斷言。我未重跑修前實作版的紅燈，r1-repro.txt 依派工詞未讀，這部分標未判定。
2. **修補處的正常、錯誤與相鄰路徑：仍成立。** 以下測試修前與修後都綠，指令是 `python3.14 scripts/test_lumos.py -k <名>`：
   - `android_memstab_cycle_query`：修前綠，修後 9 passed。
   - `android_memstab_templates_receipt_safe`：修後 6 passed，修前我只看到截斷的輸出，標未判定。
   - `android_native_query`：修後 61 passed，同樣標修前未判定。
   - `android_native_collect_failures`：兩版皆 28 passed。
   - `android_memstab_collect_record_alive`：兩版皆 10 passed。
   - input 同上，expected 取自既有測試斷言，case_source 為 r2-behavior-cases.json 的 preserve 組與同名既有測試。
3. **新發現的同一案例修前修後結果：** F1、F2、F3 都是結構與命名差異，不影響行為，沒有修前修後結果不同的行為案例。F2、F3 歸因為修復引入。F1 未判定。

不對齊共 3 條，其中 major 0 條。另有 ⚠ 兩項。

未驗範圍：沒在真機跑 perfetto，沒跑全套測試，沒讀 r1-* 報告。臨時 worktree 與目錄已照指定整行字面指令清掉。
