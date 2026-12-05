severity: clean

鎖檔 `…/8cb411d5…json.warming` 不存在,我沒動它。本席沒有不對齊發現,所以沒有 F 條。我讀了 r3-code.patch,並對照 `scripts/templates/` 的鄰居檔與 1a25843f 的收集腳本。

對齊判斷的佐證:
引句:「兩支查詢的判定條件一字不差(哪些 stats 算掉資料寫在 SQL 裡);hex 或數字壞掉丟 ValueError,呼叫端當成看不懂。」
file: `scripts/templates/android-stability-collect.sh:309`

**問 1:分層與依賴方向 — 對齊**
- 新函式 `loss_reason`、`record_file_cap` 放在收集腳本裡 `tp_rows` / `cycle_numbers` / `native_query` 同一層(`scripts/templates/android-stability-collect.sh`)。
  - 呼叫方向是 `cycle_numbers` 與 `native_query` 呼叫 `loss_reason`,`start_record` 呼叫 `record_file_cap`。
  - 沒有跨層直呼。收集腳本沒碰 lumos 判定層,判定仍在 `lumos macrobench --stability`。
- `android-stability-cycle.sql` 加的 stat 列,跟 `android-stability-native.sql` 同一格式。
  - 第一欄是 kind/key,第二欄是 `hex(name)`,最後一欄是 `SUM(value)`,同名跨 idx 加總,值為 0 不輸出。
- 收據重跑腳本拿第一欄當鍵。
  - `cycle` 列用 `ORDER BY 1` 排在 `stat` 之前,`android-receipt-rerun.sh:67` 的取列方式不受影響。
  - `t_android_memstab_templates_receipt_safe`(同一支測試:註解沒有以分號結尾、只有最後一行以分號結尾)在修後綠(6 條)。
- `android-stability-record.pbtxt` 的 `__MAX_FILE_BYTES__` 佔位沿用 `__PROCESS__`、`__DURATION_MS__` 的寫法,檔頭註解有登記。
  - heapprofd 範本沒有這個佔位,`.replace` 對它是無害的空操作。

**問 2:命名與錯誤處理 — 對齊**
- 回傳形狀沿用 `(值, None)` / `(None, 原因)`。
  - `cycle_numbers`、`start_record`、`stop_record` 都照舊。
  - `loss_reason` 是內部小函式,回字串或 None,壞資料丟 `ValueError`,由呼叫端接。
  - `native_query` 修前就有同一種 `try/except ValueError → 看不懂`,`cycle_numbers` 照搬。
- 命名是 snake_case 動詞/名詞,跟 `native_sites`、`cycle_numbers`、`perfetto_alive` 一致。
- 失敗訊息以前綴「錄製檔掉了資料或有錯誤,這份不採用:」統一。舊字串「錄製有錯誤或資料遺失」在 `scripts`、`skills`、`docs` 已無殘留,沒有兩套說法並存。
- 沒有新增日誌方式,仍走 `die()` 與 stderr 的「擋下:」。
- 測試的命名與寫法沿用同檔鄰居:
  - 測試名是 `t_android_memstab_*`、`t_android_native_*`。
  - 用 `check(...)`、`_ms_collect`、`_ms_collector_ns`、`_ms_sql`。
  - 暫存目錄前綴是 `gctl-ms-`(同檔既有 115 處,修前版 127 處),`import tempfile` 放函式內,跟既有一致。

**問 3:第二種做法 — 沒有**
- 這輪反而把原本兩套遺失判定(`native_query` 自己抓 stats 名單、量測那支另寫一份)收成 `loss_reason` 一支函式與同一列格式。
- 三個 info 級遺失計數的名單在兩支 SQL 各出現一次。SQL 範本必須各自獨立給收據重跑,所以沒辦法共用。
  - 檔頭註解寫了「兩支改一起」。
  - `t_android_memstab_loss_rule_shared` 用同一組 stats 比兩支的判定當守衛,修後綠(35 條)。
  - 這不構成新做法,只是需要守衛的重複。
- `start_record` 的「拿掉 `NEWER_CFG` 欄位再開一次」重試在專案裡原本沒有。
  - 它是新功能(相容舊版 perfetto),不是重寫既有機制;最接近的既有重試只有 `perfetto_alive` 的 ps 重問,功能不同。
  - 這輪修補後只在回傳碼非 0 時重試,逾時(None)不重試,語意一致。
- `stop_record` 的 `pull_timeout` 與 `file_cap` 兩個參數在原生段一起傳,是同一個「原生段」差異拆成兩個旗標。
  - 屬介面小冗餘,結構正確,不算風格以外的不一致,不列。

**行為證據(同一案例,修前與修後)**

| claim | input | expected(出處) | before | after | 歸因 |
|---|---|---|---|---|---|
| 兩段共用同一條遺失判定 | `python3.14 scripts/test_lumos.py -k android_memstab_loss_rule_shared` | 兩支查詢判得一樣(計劃 S5;case_source 是 r3-behavior-cases.json 的 G1/G2) | 18 passed,測試是修前版自己的 | 35 passed | 有證據的修復效果(修後測試較多,是補強的斷言,不是修前紅) |
| 正常路徑沒壞:原生排行查詢失敗判定仍成立 | `-k android_native_collect_failures` | stats 有遺失時判 failed(既有測試) | 28 passed | 28 passed | 有證據的 preserve 成立 |
| 舊版 perfetto 重試與逾時不重開 | `-k android_memstab_record_old_perfetto` | 被拒才重開、逾時只開一次(計劃 S6) | 8 passed,是修前版測試 | 16 passed | 修前版沒有逾時分支的斷言,「修前紅」我沒親跑;原作者的 repair 案例記錄是修前紅 1 條,我只讀了記錄,沒重跑,列為未判定 |
| 修補沒破壞鄰近路徑 | `-k android_memstab_cycle_data_loss`、`-k android_native_stop_short_pull`、`-k android_memstab_templates_receipt_safe` | 各自的條款(S2、S8、receipt 安全) | 這三支沒在修前樹跑(修前沒有對應版本) | 25、5、6 條全綠 | 只有修後證據,不能證明回歸,標未判定 |

**三問回答:**
1. 修復效果:兩段遺失判定已合併成一支函式,修前後的對應測試都綠。
2. 修補處的相鄰路徑:原生排行失敗判定、收據重跑的第一欄取鍵、heapprofd 設定只試一次,修後皆成立。
3. 新發現同一案例的前後結果:本席沒有新發現。

**未驗範圍:**
- 全套測試沒跑(按專案規定交給推送前的閘與 CI)。
- 實機 perfetto、真實 trace_processor 對 `ftrace_cpu_overrun_delta` 這個 stat 名的行為沒驗,那是別席的鏡頭。
- skill 與 docs 裡 v58.3 的版本更新來自主線改動,不在這次的對齊判斷內。
