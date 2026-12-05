severity: major

**F1**
severity: major
blocking: 否
引句:「被丟 traced_buf_chunks_discarded、核心 ftrace 緩衝溢位 ftrace_cpu_overrun_end」
file: `scripts/templates/android-stability-cycle.sql:57`
`IN (...)` 清單有三個 info 級遺失計數,`traced_buf_chunks_discarded` 是其中之一。`scripts/test_lumos.py` 的 `t_android_memstab_cycle_data_loss`(patch 內約 +18950 起)把它設成值 0,又斷言「值 0 不輸出」,所以這個名字有沒有在清單裡,測試看不出來。
- 重現:在 `git clone --shared` 出來的臨時副本上,把 `traced_buf_chunks_discarded` 從 `IN (...)` 拿掉,跑 `python3.14 scripts/test_lumos.py -k t_android_memstab_cycle_data_loss`,結果 `10 passed, 0 failed`。
- 後果:計劃條款 S2 和 `android-stability-collector` 的 WHY 都宣稱這個計數會判不採用。有人改壞它,緩衝區丟資料時數字照採用,而這正是這次要防的悄悄截斷。
- 補法:把 `traced_buf_chunks_discarded` 設成非零值,並斷言它有輸出。

**F2**
severity: minor
blocking: 否
引句:「REVISIT:2027-01-31 現有系統追蹤錄製設定(android-stability-record.pbtxt)沒錄叫醒資訊與 CPU 時脈」
file: `docs/lumos-toolchain-knowledge/Projects/AndroidCLI效能錄製接入_計劃.md:72`
同一批的第二個提交已經加了 `sched_waking`、`sched_wakeup_new` 和 `cpu_frequency`,這條回頭條件一寫出來就是錯的。
- 三個月後照它做,會對一個已經做完的事重新評估。
- 同一份計劃的實機比對筆記 `Verification/2026-12-04_AndroidCLI錄製與現有腳本實機比對.md` 寫「叫醒資訊 0 對 105706」,條件是 A 方用範本 `android-stability-record.pbtxt`。現在的範本錄得到叫醒資訊,所以這個 0 不能再現。
- 該筆記的 `revalidate_when` 沒列「錄製範本改動」,內文也沒標註 A 方用的是改版前的範本。

**F3**
severity: minor
blocking: 否
引句:「邊錄邊寫檔後完整錄約每分鐘 200MB,無線偵錯拉 1GiB 會超過一般的 120 秒」
file: `scripts/templates/android-stability-collect.sh:36`
`NATIVE_TAIL = STOP_WAIT + T_SHORT + NATIVE_QUERY_S` 那行註解寫「拉檔(adb pull 的 T_SHORT)」。`stop_record` 第二段(heapprofd 原生配置排行)也共用,這次把它的 pull 改成 `T_LONG`(預設 1800 秒),那行註解就不成立了。
- `docs/lumos-toolchain-knowledge/Projects/原生記憶體增長提示_計劃.md:152` 和 `Systems/android-stability-collector.md` 的 WHY 還寫「拉檔上限 T_SHORT(120 秒)」。
- 後果:第二段拉檔卡住時,可以超出 e2e 步驟預算最多 1800 秒。以前最多 120 秒就回 failed。
- 計劃 S4 與測試只驗了第一段的 `T_LONG`,第二段沒驗。

**F4**
severity: minor
blocking: 否
引句:「代價:完整錄下來每分鐘約 200MB,要設檔案上限與較長的拉檔逾時」
file: `skills/lumos-android-evidence/reference.md:121`
該行寫 `cycle.pftrace`、`record.pbtxt`、`record-native.pbtxt`、`logcat.txt`、`stability.json` 不自動刪。這次的修補讓 `cycle.pftrace` 從上限約 64MB 變成每分鐘約 200MB、最多 1GiB。
- `heap-*.pftrace` 會在 7 天後自動刪,`cycle.pftrace` 不會。
- 消費專案反覆收集會把 run 目錄撐大,文件沒提這個量級變化,也沒有清理提示。

**F5**
severity: minor
blocking: 否
引句:「錄製端還沒在實機上換新版重驗,所以跟分析端不同版」
file: `docs/lumos-toolchain-knowledge/Projects/原生記憶體增長提示_計劃.md:89`
file: `docs/lumos-toolchain-knowledge/Projects/原生記憶體增長提示_計劃.md:180`
file: `docs/lumos-toolchain-knowledge/Projects/Android逐層診斷_計劃.md:25`
原生記憶體增長提示計劃的 REVISIT 寫「用 v57.2 重跑同一組實驗或改釘版本」,逐層診斷計劃的 PRIOR-ART 寫「釘 95ea931a / v57.2」。
- 現在 skill 的分析端已釘 `7f7b2173` 與 v58.3,只有錄製腳本留在 v57.2。
- 這個 REVISIT 的前提「主機 TP 不是 skill 釘的版本」已經改變,到期時會誤導人去重跑舊版實驗。

**F6**
severity: minor
blocking: 否
引句:「連續兩個月的收集結果裡,cycle_trace 因」
file: `docs/lumos-toolchain-knowledge/Projects/穩定性錄製補叫醒時脈與防截斷_計劃.md`
這是 RETIRE-IF 與 `REVISIT:2027-03-31`。判準要讀消費專案 git 忽略的 `stability.json`。
- 工具鏈沒有任何帳會匯集這個數字(沒有 `[when-…]`、`度量 …` 這類機器式),到期時沒有人能量。
- 這是機器式判準寫不出來的案例。

**F7**
severity: minor
blocking: 否
引句:「檔案上限 1GiB,到上限錄製會自己結束、收集腳本判不採用」
file: `docs/lumos-toolchain-knowledge/Projects/Android記憶體與穩定性驗收_計劃.md:33`
file: `scripts/templates/android-stability-collect.sh:1`
這份計劃是錄製行為的單源,第 33 行寫「到了上限 N 輪還沒跑完就把 cycle_trace 記成 failed」,仍只寫時間上限。
- 現在檔案上限 1GiB 在重負載下約 5 分鐘就到,比預設 `max_record_s` 的 600 秒先到。
- 收集腳本檔頭註解(第 1–20 行)和這份計劃都沒提檔案上限會讓 cycle_trace 失敗,消費專案抄範本時看不出預設 600 秒其實到不了。

**F8**
severity: minor
blocking: 否
引句:「r, d, _ = _ms_collect(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD, stability={"max_record_s": 7})」
file: `scripts/test_lumos.py:18990`
在 `t_android_memstab_record_template_complete` 裡,`d` 沒被用到。專案自己的 `ruff check` 在這一行回報 RUF059(18990:12)。

**manifest 判定**
- claim 1(`scripts/test_lumos.py:18990`,RUF059):真隱患,對應 F8。
- claim 2(`android-stability-cycle.sql:54` 的 N+1 提問):誤報。這是單一 compound SELECT 裡的 `FROM stats`,不在迴圈裡,stats 表也很小。
- claim 3(`android-stability-cycle.sql:56` 的 N+1 提問):誤報,同上。

**其他逐項結論(不影響)**
- 新舊互讀:`android-receipt-rerun.sh:67` 用第一欄當鍵、取第一個符合的列,多出 `stat:` 列不影響舊收據的 expect。
- `cycle.sql` 只有最後一行以分號結尾,符合「註解不以分號結尾」。
- 只抄舊收集腳本、不抄新 `cycle.sql` 時,收集腳本讀不到 `stat:` 列,但也不會壞。
- 驗證筆記的數字(40.6 秒、4680 塊、5ms 對 12ms、493475、69720、207MB)與計劃、提交說明一致,沒有互相矛盾。
- 圖譜:`android-stability-collector` 新增的 WHY 欄位齊全,`android-e2e-acceptance` 只加 SEE 與 `verified_by`,都不破壞既有合約。本次沒有附固定席節點,以上只依 diff 判斷。
- 每支檔有家:新增與改動的程式檔都已掛在這兩個節點的 `about_code`,沒有違規。
