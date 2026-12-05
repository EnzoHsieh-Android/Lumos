severity: minor

我沒有實際跑過程式或測試,下面全是讀碼推出來的。manifest 的 3 條都判誤報。

F1
severity: minor
blocking: 否
引句:「rc = adb("pull", remote_trace, local, timeout=T_LONG)[0]」
file: `scripts/templates/android-stability-collect.sh:36`
file: `scripts/templates/android-stability-collect.sh:366`
file: `scripts/templates/android-stability-collect.sh:610`
場景:這次把 `stop_record` 的 `adb pull` 逾時從 T_SHORT(120 秒)改成 T_LONG(1800 秒)。`NATIVE_TAIL` 的預留和 36 行註解仍寫「拉檔 = T_SHORT」,所以兩邊內部不一致。
- 受影響的是原生配置排行那段:`native_run` 在 610 行呼叫同一支 `stop_record`,而 `left(NATIVE_TAIL)` 只替拉檔預留 120 秒。
- 該段檔案通常很小,但 adb 一卡住,拉檔最長 1800 秒,會超過這一步的 `end`。`native_run` 的說明寫「逾時寫 failed,不讓整步被砍」,這個保證就破了。
- 註解沒更新,也沒有測試鎖住預留值與實際逾時要一致。`t_android_memstab_trace_pull_long_timeout` 只檢查 `pull` 傳進去的 timeout 是 T_LONG。

F2
severity: minor
blocking: 否
引句:「檔案上限 1GiB,到上限錄製會自己結束、收集腳本判不採用」
file: `scripts/templates/android-stability-record.pbtxt:47`
file: `scripts/templates/android-stability-collect.sh:510`
場景:同一份說明寫「完整錄約每分鐘 200MB」,所以 1GiB 約 5.1 分鐘就滿。而 `st.get("max_record_s", 600)` 預設是 600 秒。
- 驅動跑 8 分鐘的使用者,錄製在約 5 分鐘到檔案上限自己結束,每次都得到「錄製自己結束了」的失敗。
- 預設的 600 秒上限因此永遠達不到,檔案上限才是實際上限,文件與預設值互相矛盾。
- 失敗訊息有提到檔案上限,所以不是靜默錯誤。但使用者設了更大的 `max_record_s` 也沒用,且沒有任何地方提示要同時改範本裡的 `max_file_size_bytes`。

F3
severity: minor
blocking: 否
引句:「rc = adb("pull", remote_trace, local, timeout=T_LONG)[0]」
file: `scripts/templates/android-stability-collect.sh:366`
場景:無線 adb 拉 1GiB 拉到 1800 秒逾時,`run()` 殺掉 adb 並回 `rc=None`。
- 本機的半截 `cycle.pftrace`(最多接近 1GiB)沒人刪,`522` 行只在 `rc == 0` 時才採用它。
- 裝置端有 `finally` 的 `rm -f` 會清掉,主機端只留殘檔。重跑的 run-id 不同,殘檔會越積越多。
- 卡住的時間也變長:壞掉的連線最久會卡 30 分鐘才回報「拉不回追蹤檔」。

F4
severity: minor
blocking: 否
引句:「rc, rows, err = tp_rows("android-stability-cycle.sql", trace, pkg)」
file: `scripts/templates/android-stability-collect.sh:307`
場景:trace_processor 載入 1GiB 追蹤檔的時間和記憶體,新增的測試完全沒有涵蓋。
- 載入時限沿用 T_LONG(1800 秒),逾時只會回「算不了追蹤檔」。
- 這是 Perfetto 自己的限制,不是這份 diff 引進的,所以只記一筆,不降級也不升級。

已查證、判不影響的項目:
- Ctrl-C 或逾時收錄製:`abort_record` 和 `stop_record` 的 `finally` 都會送 TERM 並 `rm -f` 裝置上的設定檔和追蹤檔。`write_into_file` 不改變這條路徑,裝置端檔案會被清。
- STOP_WAIT 30 秒:`write_into_file` 收到 TERM 只需要補寫最近 2.5 秒到 10 秒的資料,30 秒足夠。逾時會補 KILL 並判不採用,沒有殘留程序。
- 裝置儲存空間不足:perfetto 寫檔失敗會自己結束,走「錄製自己結束了」分支,判失敗而不是採用壞檔。訊息把原因歸到時間或檔案上限,不準確,但結果安全。
- 測試:資源面的新測試(`t_android_memstab_trace_pull_long_timeout`)只驗逾時參數,驗不到 F1 的預留值不一致,也驗不到 F3 的殘檔。這兩處我講不出會造成錯誤輸出的具體改壞,所以維持 minor。
- manifest:
  - `scripts/test_lumos.py:18990` 的 ruff RUF059(`d` 沒用到)是風格警告,誤報。
  - `android-stability-cycle.sql` 第 54 和 56 行的兩條 N+1 題目都是誤報,那是單一查詢裡的 `SELECT ... FROM`,不在迴圈內。
