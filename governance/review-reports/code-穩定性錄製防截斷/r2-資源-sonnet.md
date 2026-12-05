severity: minor

重寫只改了 F1 的引句,內容、嚴重度和其餘部分都沒變。這次沒有重跑任何東西,歸因仍是靜態比對,執行層面未判定。

**F1**
severity: minor
blocking: 否
引句:「反覆收集會把 run 目錄撐到好幾 GB,用完的 run 目錄要自己刪」
file: `scripts/templates/android-stability-collect.sh:149-163`(`prune_old_snapshots`)
佐證 file: `r2-snapshot.patch:1434`(上面那句出自快照新增的「保留」說明)
失敗場景:
- 輸入是同一專案連續跑 N 次收集,每次完整錄 5 到 10 分鐘。
- `prune_old_snapshots` 只用 `re.fullmatch(r"heap-.*\.pftrace", f)` 清檔,`cycle.pftrace` 不在其中。
- 修前 `cycle.pftrace` 受 64MB 循環緩衝區限制,最多約 64MB。修後是邊錄邊寫檔,實機約每分鐘 200MB,上限是每秒 4MiB(600 秒時 2400MiB)。
- 主機上每個 run 目錄會多留約 1 到 2GB,永遠不被自動刪。連跑 20 次約 20 到 40GB。
- 這個檔含使用者資料,而 `heap-*.pftrace` 因含個資才有 7 天清理,這個檔反而沒有。
- 新增的說明文字已經承認會撐到好幾 GB,但保留規則是要人自己刪,程式沒有任何自動清理或上限。
歸因:有證據的修復回歸(靜態比對:`prune_old_snapshots` 兩版相同,只有 pbtxt 的 `write_into_file` 與檔案上限不同)。沒實跑,執行層面未判定。

**F2**
severity: minor
blocking: 否
引句:「`for c in dict.fromkeys((cfg, old)):   # 沒有新欄位可拿(原生配置排行那份)就只試一次; 舊版 perfetto 不認得新欄位時整份設定被拒:拿掉它們再開一次`」
file: `scripts/templates/android-stability-collect.sh:344-352`(`start_record`)
失敗場景:
- 輸入是無線 adb 掉線,`adb push` 與 `perfetto` 都逾時(`run` 回 `rc=None`)。
- 第一輪最壞是 push、perfetto、pkill、rm 四次呼叫各等 T_SHORT(120 秒),共約 8 分鐘。
- 重試條件只看 `rc == 0 and pid.isdigit()`,不分「被拒絕」和「逾時」。所以逾時也會用 `old` 設定再跑一輪,最壞約 16 分鐘後才回報失敗。
- `measure()` 在驅動開始前呼叫它,這段時間沒有預算上限。
- 只有確定是設定被拒(`rc` 是整數且非 0)才有必要重試。
歸因:有證據的修復回歸(靜態比對:修前 `start_record` 只跑一輪,修後迴圈最多兩輪)。沒實跑,未判定。

**問題一:三個鏡頭(本席範圍)**
- STOP_WAIT 30 秒:停錄時 perfetto 要 flush 的是 64MB + 8MB 兩個緩衝區,不是整個檔案。每 10 秒已 flush 一次,所以 30 秒夠用。逾時會補 KILL,回傳 `None`,並在 `finally` 刪掉裝置上的檔。這條推論未實機驗證。
- 拉檔逾時:`stop_record` 預設 `pull_timeout=T_LONG`(1800 秒),無線偵錯拉 1 到 2GB 有餘裕。原生配置排行那段傳 `T_SHORT`,與 `NATIVE_TAIL` 的預算一致。測試 `t_android_native_stop_short_pull` 與 `t_android_memstab_trace_pull_long_timeout` 抓得到逾時值被改錯。
- 半截檔:拉檔失敗(`rc != 0`)時,`stop_record` 會刪本機半截檔,測試有蓋。拉檔途中被 Ctrl-C 或 SIGTERM 時不刪,半截檔留在主機上。但中斷訊息已寫明「追蹤檔留著」,這是設計,不算 finding。
- trace_processor 載入 2GB 級檔案的記憶體與時間:沒有程式內的守衛,我沒實測,範圍外未判定。
- 裝置儲存空間不足時 perfetto 的行為:沒有 perfetto 原始碼或實機證據,未判定。

**問題二:正常、錯誤與相鄰路徑**
- `start_record` 新設定會被舊版 perfetto 拒絕,拿掉兩行重試的邏輯,從程式讀來成立。
- 原生配置排行那份設定沒有可拿掉的行,`dict.fromkeys` 會去重,只試一次。
- 兩路徑的失敗清理都沒變:`pkill` 加 `rm -f`,以及 `stop_record` 的 `finally`。

**問題三:同一案例修前修後**
- F1:輸入是第 N 次收集的 run 目錄,預期 `cycle.pftrace` 被自動清掉。修前與修後原始碼同樣不清(修前只是檔小),修後檔大、所以變成問題。命令是靜態比對 `prune_old_snapshots`,未跑。
- F2:輸入是 push 與 perfetto 都逾時。修前一輪,修後最多兩輪。靜態判定,未跑。

**manifest 4 條**
- `android-stability-collect.sh:347`(`open(` 有沒有關閉):誤報。那一行是 `open(local, "w", encoding="utf-8").write(c)`,CPython 在敘述結束時立即回收並關閉,實務上不洩漏。
- `android-stability-cycle.sql:55` 與 `:57`(N+1):誤報。這是 UNION ALL 裡的 `SELECT ... FROM stats ... GROUP BY`,單次掃描,不在迴圈內。
- `android-stability-native.sql:94`(N+1):誤報。同上,單次查詢。

**圖譜鏡頭**:這次派工沒有附固定席節點(鏡頭計算超時),無節點可逐條答。我沒有另外查圖譜。

**測試品質**:我沒有讀 `03-寫回圖譜.md`〈實作測試品質〉,也沒實跑測試。就讀到的測試內容看,拉檔逾時值、半截檔刪除、重試次數與檔案上限算式都有針對性斷言,沒看出測試抓不到的資源錯誤。

**未驗範圍**:
- 沒有實機、沒有 `before` worktree、沒有跑任何測試。
- 兩條 finding 的歸因都是靜態比對,不是執行層證據。
