severity: minor

**1. 分層與依賴方向:對齊。**
- `scripts/test_lumos.py` 新增 `_lock_race_hogs`、`_lock_race_hogs_stop`、`_hold_overlaps`、`_read_hold_events`,都放在 `_wrapper_sandbox` 與 `t_daily_wrapper_takeover_is_atomic` 之間的模組層輔助函式區。這跟現有的 `_wrapper_sandbox`、`_need_src` 同一層、同一寫法。
- `scripts/test_autonomous_loop.py` 新增 `_PROBE_STAMP`、`_probe_hold_overlaps`,放在 `_auto_lock_probe`、`_write_probe` 旁邊。`_write_probe` 與 `_auto_lock_probe` 只加了 `stamp=False` 預設參數,舊呼叫端行為不變。
- 沒有跨層直呼。測試只讀真腳本取鎖段與沙盒,沒有新依賴方向。
- `scripts/test_autonomous_loop.py:1-5` 只引入 `autonomous_loop` 套件,不引入 `test_lumos`。所以兩支測試檔之間本來就沒有共用測試輔助的地方。

**2. 命名與錯誤處理:對齊。**
- 底線開頭的私有輔助函式、`check(...)`(`test_lumos.py`)與 `self.assertEqual`(`test_autonomous_loop.py`)各依該檔既有寫法。
- 例外處理維持原慣例:`finally` 收尾、`_sh.rmtree(..., ignore_errors=True)`。
- 輸出沿用 `print("  · …")`、`print("  ✓ …")` 這類既有縮排格式。
- 環境變數 `LUMOS_T_LOCK_HOGS` 對齊 `scripts/test_lumos.py:141036` 附近的 `LUMOS_T_*` 命名。

**3. 第二種做法:有三處要交編排者看,沒有一條夠格判 major。**
- 專案裡原本沒有「測試期間自己佔滿 CPU」的做法,`grep` 的結果見 F2。這是新機制,不是第二種,而且筆記有寫理由(不佔 40 輪抓到 0 輪、佔 20 支 12 輪)。
- 同一套佔 CPU 邏輯在兩支檔各寫一份(F1)。
- 判斷持鎖重疊的演算法在兩支檔各寫一份,資料形狀不同(F3)。

**F1**
引句:「hogs = [_sp.Popen([sys.executable, "-c", "while True: pass"], stdout=_sp.DEVNULL, stderr=_sp.DEVNULL)」
- 佔 CPU 的程式碼在 `scripts/test_autonomous_loop.py:1216` 內嵌一份,在 `scripts/test_lumos.py:71460` 的 `_lock_race_hogs` 又寫一份。兩處的 `min(24, 2 * (os.cpu_count() or 2))`、`LUMOS_T_LOCK_HOGS` 解析與收尾 `kill`/`wait` 完全重複。
- 兩支檔之間沒有現成共用模組,不能直接判成「已有共用處卻自寫」。
- 同一邏輯將來要改兩處,而且 `scripts/test_autonomous_loop.py` 內嵌版沒有拆成函式。
severity: minor
blocking: 否。結構沒走偏,只是同功能重複;沒有共用處可對,不判 major。⚠ 編排者可裁是否要抽到共用處。

**F2 ⚠**
引句:「hogs = _lock_race_hogs()」
- 專案裡對 `while True: pass` 和 `cpu_count` 的 `grep` 只在 `scripts/test_lumos.py:177790` 附近的 `process_cpu_count` 測試與本 diff 出現。測試用的佔 CPU 行程沒有既有先例,所以對不出「既有做法」。
- 派工詞把「佔用 CPU 的寫法」列為第二種做法的例子,但這裡沒有第一種可對。鄰居檔本身沒有立場,我不硬判,交編排者裁。

**F3**
引句:「iv.sort()」
- `scripts/test_autonomous_loop.py` 的 `_probe_hold_overlaps` 用 (開始, 結束) 區間加 `max(e ...)` 判重疊。
- `scripts/test_lumos.py:71482` 附近的 `_hold_overlaps` 用 enter/leave 事件計數器判重疊。
- 兩個函式回答同一個問題:同時持鎖幾次。演算法與資料形狀不同,維護者要記兩套。
severity: minor
blocking: 否。兩檔各自輸出格式不同(GOT/REL 行對 enter/leave 紀錄檔),各用各的合理;同樣沒有共用處可歸併。

不對齊共 3 條,其中 major 0 條

臨時目錄我沒有建立,不需要刪除。
