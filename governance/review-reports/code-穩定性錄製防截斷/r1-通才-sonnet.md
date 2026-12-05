severity: minor

對照 repo 現況後,檔案長度與行號已核對修正,內容與嚴重度沒有改。我沒有真的跑任何測試或腳本,所以沒有一條 finding 能附上重現。派工詞指定的鎖檔在磁碟上不存在,我沒刪任何東西。

**F1**
severity: minor
(未能重現,原判 major 自降一級)
blocking: 否
引句:「rc = adb("pull", remote_trace, local, timeout=T_LONG)[0]」
file: `scripts/templates/android-stability-collect.sh:350-370`、`scripts/templates/android-stability-collect.sh:36`、`scripts/templates/android-stability-collect.sh:610`
失敗情境:`stop_record` 也被原生配置排行那段共用(第 610 行)。這次的改動讓那一段的拉檔逾時從 T_SHORT(120 秒)變成 T_LONG(預設 1800 秒)。但 `NATIVE_TAIL = STOP_WAIT + T_SHORT + NATIVE_QUERY_S` 的預算仍以 120 秒拉檔計算。無線偵錯中斷、拉檔卡住時,那一段會超出步驟預算,整步被外層殺掉,不會照原設計寫 failed。原生配置檔很小,不需要長逾時。

**F2**
severity: minor
blocking: 否
引句:「max_file_size_bytes: 1073741824」
file: `scripts/templates/android-stability-record.pbtxt:47`、`scripts/templates/android-stability-record.pbtxt:43`
失敗情境:計劃自己寫完整錄約每分鐘 200MB,1GiB 約 5 分鐘就滿。`stability.max_record_s` 預設是 600 秒,所以量測超過約 5 分鐘時,錄製會自己結束,`cycle_trace` 整份判 failed,凍結幀與卡頓都沒有結果。判不採用本身是對的,但預設值之間互相矛盾,而且沒有任何測試或文件提醒這個換算。Verification 也承認「1GiB 實際被撞到沒在實機上跑」。

**F3**
severity: minor
blocking: 否
引句:「錄製在 N 輪跑完前就自己結束了:到了時間上限(stability.max_record_s)或錄製設定的檔案上限(max_file_size_bytes)」
file: `scripts/templates/android-stability-collect.sh:364`、`scripts/templates/android-stability-heapprofd.pbtxt:22`
失敗情境:同一個 `stop_record` 也服務原生 heapprofd 錄製,而 heapprofd 設定沒有 `max_file_size_bytes`,也沒有 `write_into_file`。那一段提早結束時,使用者會被引去查一個根本不存在的檔案上限。新增的訊息測試只覆蓋量測那一段。

**F4**
severity: minor
(⚠ 判不準)
blocking: 否
引句:「compact_sched { enabled: true }」
file: `scripts/templates/android-stability-record.pbtxt:32`
失敗情境:收集腳本用 `perfetto --background --txt -c` 開錄。我懷疑舊版裝置端 perfetto 解析不認得 `compact_sched` 欄位,整份設定會被拒,結果變成「perfetto 開不了錄製」。cycle.sql 的註解明說沒有幀時間線時會退回名稱比對,代表 Android 12 以下仍在支援範圍。我沒查到 compact_sched 是從哪個 Android 版本才有,也沒有任何舊版裝置的驗證,只驗了 Android 16 的 Samsung 平板。

**F5**
severity: minor
blocking: 否
引句:「SELECT 'stat:' || name, SUM(value), 0, 0, 0 FROM stats」
file: `scripts/templates/android-stability-cycle.sql:56-60`、`scripts/templates/android-stability-native.sql:93`
失敗情境:native.sql 已經有「stats 的 error/data_loss 非 0」查詢,新碼重寫一份再加三個 info 級名單。兩份判定規則分開維護,日後一邊加名單、另一邊沒跟上,就會一邊判掉資料、一邊照採。我找不到可以直接共用的函式,所以只算重複,不算錯。

**既有檢查項(逐條判)**
- 對 cycle.sql 的 `UNION ALL … ORDER BY 1`:`ORDER BY` 套在整個合併查詢上,'cycle' 排在 'stat:' 之前,cycle 列仍是第一列。
- `android-receipt-rerun.sh` 的影響:它只取第一欄等於 expect 鍵的那列比對,多出來的 stat 列不會壞它。新註解行也沒有以分號結尾,不會誤切查詢。
- 但重跑只比對 cycle 列,不看 stat 列。對掉資料的錄製檔重跑,expect 仍會顯示 OK。這是設計取捨,我沒有把它列成 finding。
- `cycle_numbers` 解析:`tp_rows` 用逗號切分,`stat:` 開頭的列不會污染 cycle 列的取值。stat 名稱不含逗號。
- 手動核對:`lost` 的計算在 `rc != 0 or not rows` 檢查之前,但不影響結果。
- 實機佐證:Verification 寫舊的 12 份錄製檔沒有遺失統計,所以「error 級一律判不採用」在已知資料上沒有誤擋。其他裝置我無法驗證。

**pitfalls manifest(3 條)**
- `scripts/test_lumos.py:18990` RUF059(解包的 `d` 沒用到):誤報。該行是舊行,而且我讀到的新增測試用的是 `r, d, _` 並且有用到 `d`。
- `android-stability-cycle.sql:54` 與 `:56` 的 N+1 問題:誤報。它們是 CTE 裡的純 SELECT,不在迴圈裡,也沒有逐筆呼叫。

**圖譜鏡頭**
- `android-stability-collector`、`穩定性錄製補叫醒時脈與防截斷_計劃`:沒有破壞宣稱的行為。S1 到 S4 都有綁測試,測試也都是從程式輸出驗內容,不是重寫實作。
- `android-e2e-acceptance` 與 skill 文件:只改釘版和一句 L1 說明,不影響行為。
- 這次沒有附固定席筆記,也沒有殘留徽章或新增殘留,所以沒有殘留問答要逐條答。
