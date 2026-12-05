severity: minor

**F1**
severity: minor
blocking: 否
引句:「LUMOS_STABILITY_LONG_TIMEOUT(驅動、原生掃描、快照與查詢的上限,預設 1800 秒)」
file: `scripts/templates/android-stability-collect.sh:10`(收集腳本開頭說明),同一句另見 `scripts/templates/android-stability-collect.sh:28`(T_LONG 的行內註解)、`skills/lumos-android-evidence/reference.md:123`
失敗場景:
- 這次修補讓量測那段的拉檔也吃 T_LONG(`stop_record(..., pull_timeout=T_LONG)`)。三處說明仍只列「驅動、原生掃描、快照與查詢」。
- reference.md 把這個變數標成「測試縮短用」。照這句把它縮短(例如 60)去跑真機:200MB 以上的錄製檔會在 60 秒拉檔逾時。
- 結果是 cycle_trace 判 failed,原因只寫「拉不回追蹤檔」,看不出是逾時。這比修前固定 120 秒更容易踩到。
歸因:有證據的修復回歸(輕微)。修前拉檔固定用 T_SHORT=120,不受這個變數影響;修後 `stop_record` 預設 `pull_timeout=T_LONG`。
兩版查證:
- 修前 `python3.14 probe.py before` 印出 `stop_record` 簽名為 `limits=...`,拉檔逾時沒有跟 T_LONG 綁定。
- 修後印出 `(rec, run_dir, local_trace='cycle.pftrace', pull_timeout=1800.0, file_cap=True)`。
- 「縮短 LONG_TIMEOUT 後拉檔會逾時」這一點我沒有在真機上跑,只從程式推得,未判定實際發生。

**manifest-r3 四條逐條判定**
- 收集腳本 347 行 `open(`:誤報。那是 `open(local,"w").write(c)` 在最多 2 次的迴圈裡,CPython 引用計數會立即關檔,沒有累積。
- cycle.sql 55、57 行 SELECT:誤報。是單一 UNION ALL 語句裡的純量子查詢,不在程式迴圈內,沒有 N+1。
- native.sql 94 行 SELECT:誤報。同上,是 `stats` 的一次彙總。

**三問回答**

① 原問題(截斷與誤判)的修復效果,同一案例的修前、修後:
- 案例(兩版同一輸入):
  - 自造含 `FtraceStats` 的 trace。START_OF_TRACE 的 overrun=100,END_OF_TRACE 的 overrun=100(stale)或 150(real)。
  - 用真的 trace_processor v58.2 跑兩版的 `android-stability-cycle.sql`。
  - 預期出處:Perfetto buffers 文件,以及計劃 WHY「核心溢位看 ftrace_cpu_overrun_delta」。
  - case_source:我自己補的案例,不是作者案例檔。
- 結果:
  - 修前 stale:多出 `stat ...overrun_end ... 100`,誤判掉資料。
  - 修前 real:輸出 `..._end` 值 150。
  - 修後 stale:只有 cycle 列,不誤擋。
  - 修後 real:輸出 `..._delta` 值 50,正確擋下。
- v57.2 的二進位對修後查詢輸出相同,所以 delta 統計名在釘的版本裡存在。
- 判斷:修復有效。歸因為 r2 修補造成的行為改善,證據來自實際執行。
- 開錄逾時案例(把 shell 換成假的):
  - 修前:rc=None 時 `perfetto` 開了 2 次。
  - 修後:rc=None 時開 1 次;rc=1 仍開 2 次(被拒才降級重開)。
  - 預期出處:計劃條款 S6。
  - case_source:我自己補的案例,對應作者案例的 G3,不是照抄。

② 修補處的正常、錯誤與相鄰呼叫路徑:
- 驗證:在修後樹上跑 `python3.14 scripts/test_lumos.py -k android_memstab`,結果 514 passed、0 failed。
  - 涵蓋原生那段共用 `stop_record`(`t_android_native_stop_short_pull`)。
  - 涵蓋原生配置排行的 `stat` 判定(`t_android_memstab_loss_rule_shared`)。
- `stop_record` 的呼叫端只有兩處(量測預設值、原生 `pull_timeout=T_SHORT, file_cap=False`),`limits=` 殘留為 0。
- 原因字串:`file_cap=True` 提時間上限與檔案上限,`False` 只提時間上限。這是我自己用假 `perfetto_alive` 呼叫兩版的結果(修前呼叫 `file_cap` 會 TypeError,屬預期的 API 改動)。
- 未驗:`-k android_native` 全子集沒另跑(測試約 6 分半,機器忙);原生那段的行為只靠上面 `android_memstab` 裡共用的測試與 `stop_record` 呼叫實測支撐。

③ 新發現(F1)的同一案例修前、修後:見 F1。修前拉檔不受 `LONG_TIMEOUT` 影響,修後受影響,只是說明沒跟上。

**鏡頭 1、3、4 的核對結論**
- 文件與程式對得上:
  - 檔案上限每秒 4MiB、最少 1GiB,對 `record_file_cap`。
  - 600 秒約 2.4GiB 的算術成立。
  - 8 分鐘:push、perfetto、pkill、rm 四個 T_SHORT 共 480 秒,與 WHY 一致。
  - 條款 S6、S3、S8 與測試名對得上。
  - 計劃範圍第 3 條已補「開錄逾時不重開」。
- 範本檔頭註解和 SKILL.md 的降級說明與程式一致。
  - `compact_sched`、`sys_stats_config` 都是單行區塊,拿掉不會留下半截設定。
- 三個查詢範本都只有最後一行以分號結尾(`t_android_memstab_templates_receipt_safe` 綠)。
- `lumos lint` 對計劃、`Systems/android-stability-collector`、驗證筆記三篇皆 0 問題。
- 其餘 `overrun_end` 殘留:`git grep` 在 scripts、skills、docs 內為 0。
- 圖譜固定席節點沒附,我只核對了改到的計劃與 Systems 筆記。
  - 判定不影響其宣稱的合約:`android-stability-collector` 新增的 WHY 帶 `[出處:]`、`[因:]`、`[test:]`。
  - 原生計劃的 S7、S14(heapprofd 計數 ok)語意不變。
- 未判定:原生 `native.sql` 新加的三個 info 級遺失計數規則,沒有在真實 heapprofd 錄製檔上重驗。
  - 驗證筆記只涵蓋量測錄製檔。
  - heapprofd 設定是 DISCARD 緩衝,`traced_buf_chunks_discarded` 非 0 本就代表掉資料,我講不出具體誤擋場景,所以不列 finding。

**暫存清理**
- 只刪我自己建的 `/tmp/lumos-seat-work/code-穩定性錄製防截斷/整合-sonnet`,與其下的 `before`、`after` 兩個工作樹。已用 `worktree remove` 與 `rm -rf` 字面路徑刪除。
