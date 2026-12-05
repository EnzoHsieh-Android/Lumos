severity: minor

我只找到一條 finding,且是未判定的,不影響 major。`python3.14 scripts/test_lumos.py -k android_memstab` 在修補後版本跑完是 514 passed、0 failed。

**F1 第二段時間預估把大檔拉取與查詢時間也算進去**
severity: minor
blocking: 否
引句:「量測那段邊錄邊寫檔後完整錄約每分鐘 200MB,無線偵錯拉 1GiB 會超過一般的 120 秒」
file: `scripts/templates/android-stability-collect.sh:386`(stop_record 的拉檔)、`scripts/templates/android-stability-collect.sh:616`(native_skip 的預估式 `2 * elapsed + NATIVE_TAIL > remaining`)、`scripts/templates/android-stability-collect.sh:718`(native_phase 傳入 `time.time() - t_start`)
失敗場景:
- 傳給原生配置排行那一段的 `elapsed` 是整個第一段的牆鐘時間。這次改動之後,第一段多了幾百 MB 到 GB 的拉檔(最長 T_LONG),以及對大檔的 trace_processor 查詢。
- 以預設步驟上限 1800 秒為例:驅動 120 秒、拉檔 300 秒、查詢 200 秒,`elapsed` 約 700 秒。要求 2×700+180=1580 秒大於剩下的 1100 秒,第二段被判「時間不夠」而跳過。
- 實際上第二段只有驅動加小檔(用 T_SHORT)。時間預算其實夠,卻被誤跳過。
- 「第二段預估等於第一段的兩倍」這個假設,在拉檔與查詢變慢之前才成立。
歸因:未判定。
- 修前、修後的預估式與傳入值是同一份程式碼。這個放大效果來自第一提交(邊錄邊寫檔使檔變大),不是第三輪修補造成的。
- 沒有真機、慢速傳輸或大檔環境可驗證。
- 已跑的命令:`python3.14 scripts/test_lumos.py -k android_memstab`,結果 514 綠。目前沒有任何測試涵蓋「第一段變慢時第二段的預估」。
- 這個疑慮的修前證據沒有補到,因為修前版本沒有大檔。
未能重現,severity 已自降。

**manifest 4 條**
- 收集腳本 line 347 的 `open(`:誤報。它是 `start_record` 的 `open(...).read()` 與 `open(local,"w").write(c)`,CPython 在敘述結束就關檔並 flush,下一行的 `adb push` 讀得到完整內容。這是原有寫法,不是這次引入。
- `android-stability-cycle.sql` line 55、57,以及 `android-stability-native.sql` line 94:誤報。這三處是對 `stats` 表的單次 `SELECT ... FROM` 與 UNION,沒有迴圈,不會造成 N+1。

**圖譜鏡頭**
這次沒附固定席節點,範圍內的 `Systems/android-stability-collector`、`Projects/穩定性錄製補叫醒時脈與防截斷_計劃`、`Projects/原生記憶體增長提示_計劃`、`Projects/Android記憶體與穩定性驗收_計劃` 我都看過,結論是不破壞。
- 收集器節點:宣稱的「兩段共用 `loss_reason`」「開錄只在非 0 才降級重開」「溢位看 `ftrace_cpu_overrun_delta`」都對得上程式與測試。
- 原生計劃:line 176 寫拉檔用既有 T_SHORT 120 秒,與程式一致。判定範圍擴大到三個 info 級遺失計數是有意的,`native_query` 說明已同步。
- 唯一的牽連是 F1:原生計劃 line 152 寫的預估式把整個第一段算進去。
- 這次沒有帶殘留徽章或新增殘留段,無殘留可答。

**三問**

1. 原問題(錄製被截斷、掉資料卻照採)的修復效果:
   - claim:stats 有遺失計數時,`cycle_trace` 判 failed 並列名稱與值。
   - input:`tp_cycle_loss` 假 trace_processor 輸出 `"stat","<hex traced_buf_chunks_overwritten>",0,0,4680`。
   - expected:`cycle_trace.status == "failed"`,原因含 `traced_buf_chunks_overwritten=4680`。
   - 出處:計劃條款 S2。
   - case_source:r3-behavior-cases.json 的 G1 與 G2。
   - after:`t_android_memstab_cycle_data_loss` 綠(含在 514 綠內)。
   - before:`r3-behavior-cases.json` 記為綠(該組守的是修補前已有的行為)。我沒有另外跑修前版本,修前結果採信作者的案例檔。
   - comparison:行為相同,歸因未判定。
2. 修補處的正常、錯誤與相鄰路徑:
   - 以下測試在 after 版本都綠:`t_android_memstab_record_old_perfetto`、`t_android_memstab_trace_pull_long_timeout`、`t_android_native_stop_short_pull`、`t_android_native_collect_failures`。它們涵蓋開錄逾時不重開、被拒才降級重開、拉檔沒檔與捷徑不刪、原生段 T_SHORT 與只講時間上限。
   - 我讀程式追過的呼叫者:`start_record` 與 `stop_record` 在量測(`scripts/templates/android-stability-collect.sh:538`、`:545`)與原生段(`:633`、`:638`)的呼叫都對得上新簽名。
   - `tp_rows` 的標題列(`key`、`kind`)不會被 `loss_reason` 當成 stat 列。
   - 原生段另有一個有意的行為變化:`traced_buf_chunks_overwritten`、`traced_buf_chunks_discarded` 與核心 ftrace 溢位計數非 0 時,現在判 failed。heapprofd 範本用 DISCARD 緩衝,緩衝滿了會真的丟資料,這與計劃一致。
3. 新發現同一案例在修前、修後:只有 F1,未判定,原因如上。

**未驗範圍**
- 真機 perfetto 對 `write_into_file`、`compact_sched` 的行為。
- 真 trace_processor 中這幾個 stats 名稱與 severity。
- 收據重跑腳本如何處理 cycle 查詢後面多出的 `stat` 列。測試只驗了分號結尾的格式,沒驗重跑時多出的列。

清理:我沒有建立任何 `/tmp/lumos-seat-work` 目錄或 worktree,所以沒有東西要刪。你交代的鎖檔 `~/.cache/lumos/dispatch-lens/8cb411d5…json.warming` 已不存在,我沒有動它。
