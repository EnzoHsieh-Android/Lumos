severity: major

這份 diff 在「錄製檔有沒有掉資料」這件事上，另寫了一套判定與輸出列格式，跟原生配置排行那段已有的做法並存。

**1. 分層與依賴方向：對齊**
- `cycle_numbers` 的呼叫鏈是 `tp_rows("android-stability-cycle.sql", …)`，再解析列，這跟 `heap_counts`（`android-stability-collect.sh:276`）和 `native_query`（`:551-564`）一樣。
- 新增的 `stat:` 列判定放在 `cycle_numbers` 裡面，沒有跨層直呼。
- `stop_record` 的 pull 改成 `adb("pull", …, timeout=T_LONG)`，用的是既有的 `adb(*args, timeout=…)` 簽名（`:114`）和既有常數 `T_LONG`（`:26`）。
- 測試用 `_ms_collect`、`_ms_sql`、`_ms_collector_ns` 和假 trace_processor 的標記檔（`tp_cycle_loss`，跟既有的 `native.out`、`heap_empty` 同寫法），都沿用既有做法。
- 新測試的命名是 `t_android_memstab_*`，跟同檔其他測試一致。

**2. 命名與錯誤處理：大致對齊，兩處不一致**
- 對齊的部分：`cycle_numbers` 照舊回 `(None, 原因)`，查詢範本仍用第一欄當鍵，pbtxt 檔頭註解用「單源 Projects/…」，這些都跟鄰居一樣。
- 不一致，見 F2：失敗原因的措辭和 `native_query` 不同。
- 不一致，見 F3：`NATIVE_TAIL` 的註解沒跟著 pull 逾時改成 `T_LONG`。

**3. 第二種做法：有，見 F1**

**F1 另一套遺失判定與另一種 stat 列格式**
severity: major
blocking: 是
引句:「SELECT 'stat:' || name, SUM(value), 0, 0, 0 FROM stats」
file: `scripts/templates/android-stability-cycle.sql`（diff 新增段）
- 既有 X：原生配置查詢（`scripts/templates/android-stability-native.sql:93`）的寫法是 `select 'stat', hex(name), '', '', 0, 0, sum(value) from stats where severity in ('error','data_loss') and value != 0 group by name`。
  - 第一欄固定是 `'stat'`，名字放第二欄並用 hex 編碼，共 7 欄。
  - 收集腳本用 `c[0] == "stat" and len(c) == 7` 加 `bytes.fromhex` 解析（`android-stability-collect.sh:558`）。
  - 它的註解說 hex 是因為 trace_processor 的 csv 不跳脫字串，照逗號切才切得對。
- 隱患 Y：兩支查詢對同一件事（錄製檔掉資料）各有一套寫法，接手的人要猜該用哪套。
  - 列格式不同：一個是 `stat` 加 hex 名字、7 欄，一個是 `'stat:'||name`、不 hex、5 欄。
  - 判定範圍不同：一個只看 error 和 data_loss，一個多加三個點名的 info 級計數，這份名單只寫死在 sql 裡。
  - 解析方式不同：一個用 `fromhex`，一個用 `startswith("stat:")` 加 `[5:]` 切字。
- 這次 Z：新增的 stat 列、點名名單與解析是第二套，沒有抽出共用。
- 不一致 N：2 檔，`android-stability-cycle.sql` 和 `android-stability-collect.sh` 的 `cycle_numbers`。
- 另外，新列的名字沒有 hex，這跟 `tp_rows` docstring 說的切法保證（文字欄一律 hex）不一致。目前名字都是固定的 ASCII，所以不會出錯，只是慣例變了。
- 改法建議：cycle.sql 照 native.sql 的 `'stat'` 加 hex 名字格式輸出，收集腳本把「stats → 原因字串」抽成跟 `native_query` 共用的一個函式。若三個 info 級計數是新需求，就把它們加進共用的 where 條件。

**F2 遺失原因的措辭跟既有的不同**
severity: minor
blocking: 否
引句:「錄製檔掉了資料,這份數字不採用:」
file: `scripts/templates/android-stability-collect.sh:564`（既有）對照 `:308-313`（新增）
- 既有：`native_query` 回「錄製有錯誤或資料遺失:」，名字用「、」串接，並截到 `[:300]`。
- 這次：同一個意思換了一句措辭，也沒有 `[:300]` 截斷。
- 如果 F1 抽出共用函式，這條會一併消失。

**F3 拉檔逾時改了，預估常數的註解沒跟著改**
severity: minor
blocking: 否
引句:「rc = adb("pull", remote_trace, local, timeout=T_LONG)[0]」
file: `scripts/templates/android-stability-collect.sh:36`
- 既有：`NATIVE_TAIL = STOP_WAIT + T_SHORT + NATIVE_QUERY_S`，註解寫「拉檔(adb pull 的 T_SHORT)」，而且說「從既有上限組出來，兩邊不會互相矛盾」。
- 這次：`stop_record` 的 pull 改成 `T_LONG`。`stop_record` 是原生配置那段也共用的，所以 `NATIVE_TAIL` 低估了最壞情況。
- 這個預估本來就只是估計，所以只列 minor。是要在 `NATIVE_TAIL` 寫明上限不同，還是讓 pull 逾時也用同一個常數，由編排者判斷。

⚠ 交編排者：`android-stability-record.pbtxt` 是第一個用 `write_into_file` 的錄製設定，所以 `android-stability-heapprofd.pbtxt` 沒有對照。heapprofd 那份不寫檔、`fill_policy` 是 DISCARD，用途不同，我不判不一致。

不對齊共 3 條，其中 major 1 條。

我沒有找到鎖檔 `/Users/enzo/.cache/lumos/dispatch-lens/69ed1d9f….json.warming`，所以沒有動它，直接照派工詞審查。

臨時目錄 `/tmp/lumos-seat-work/code-穩定性錄製防截斷/架構對齊-sonnet` 我沒有建，也沒有跑任何刪除指令。
