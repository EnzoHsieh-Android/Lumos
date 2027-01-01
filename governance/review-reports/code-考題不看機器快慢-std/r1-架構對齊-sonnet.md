severity: minor

## F1 快照考題的教訓記在執行器筆記,不在被測功能的家

severity: minor
blocking: 否
引句:「根因:題目寫完檔才去拍快照,兩步隔了超過 1 秒,就不算剛寫完」

- **新條目的內容**:file: `docs/lumos-toolchain-knowledge/Systems/測試執行器.md:72`。它講的是找變動那支程式的「剛寫完 1 秒內」門檻,以及 `t_cmdpush_idle_cost_bounded` 這一支考題怎麼釘時鐘。
- **這篇筆記的職責**:同檔開頭的 `responsibility` 寫明「不負責個別測試的內容與判準(那些歸各功能的家)」。
- **鄰居的做法**:被測的 `scripts/hooks/claude/_changedfiles.py` 的家是 `Systems/指令改檔偵測`,這支的考題教訓就記在那裡。例如 file: `docs/lumos-toolchain-knowledge/Systems/指令改檔偵測.md:26`,講成本考題數開檔沒數到。
- **⚠ 一點保留**:執行器筆記裡本來也收過幾條跨功能的考題教訓(例如量時間、案例太多貼近時限),所以這條可以解讀成通則。
- **建議**:把這條搬到 `Systems/指令改檔偵測`。想留通則的話,執行器那邊只放一個 `SEE:` 連結。

## F2 新開的問題單整篇沒有任何筆記連結

severity: minor
blocking: 否
引句:「# 從零專案考題送出審查那一瞬間按停仍可能卡住」

- **現況**:file: `docs/lumos-toolchain-knowledge/Issues/從零專案考題送出審查那一瞬間按停仍可能卡住.md:1`。整篇沒有 `[[…]]`,也沒有 `SEE:`。
- **鄰居的做法**:最近幾篇問題單都連回相關的 Systems 或計劃。例如 `Issues/數開著幾個檔的測試被前一支的背景線干擾.md` 的摘要有 `SEE:[[Systems/推送排隊]] [[Projects/本機測試共用名額_計劃]]`。全部 315 篇裡只有 45 篇沒有任何連結。
- **對得上的節點**:`about_code` 指的 `reviewer.py` 有家,是 `Systems/從零專案考題`(它的 `about_code` 列了這支檔)。
- **建議**:摘要補一行 `SEE:[[Systems/從零專案考題]] [[Projects/從零專案考題_計劃]]`。

## 三問結論

**1. 分層與依賴方向:跟鄰居一樣。**
- `_settle_gc()` 放在 `scripts/test_lumos.py`,和 `_fetch_count`、`_print_fetches`、`_write_now_file` 同一層。
- 它只由執行器主迴圈呼叫,只用到標準庫的 `gc`,沒有反過來依賴個別測試。
- 新考題 `t_runner_settles_gc_before_each_test` 放在 `test_022_runner_default.py`,沿用鄰居的 `_fan_box` 和 `_fan_run` 沙盒。它把假測試插到執行器檔尾進入點之前,這和 `_fan_box` 自己的做法一樣(file: `scripts/lumos_tests/test_022_runner_default.py:1062`)。

**2. 命名、錯誤處理、註解與筆記寫法:大致一樣,不一致的是上面兩條。**
- 底線開頭的函式名、說明字串、「應抓到的錯」段落,都和鄰居一致。
- `Systems/測試執行器` 新增的 `WHY:`、`PITFALL:`、`REVISIT:` 欄位齊全;`[出處:governance/review-reports/…]` 這種寫法別篇也有。

**3. 有沒有第二種做法:沒有到要列發現的程度。**
- **釘時鐘**:用 `SimpleNamespace` 加 `patch.object(cf, "time", …)` 換掉模組裡的 `time`,專案已經有同樣做法(file: `scripts/lumos_tests/test_cloud_run.py:872`,`test_124_secret_scan.py:1562` 也類似)。
- **清記憶體**:`gc.freeze()` 是專案裡第一次用。原有做法是個別計時考題自己 `gc.disable()` 再還原(file: `scripts/lumos_tests/test_101_psrc_first.py:1316`、`test_083_tq_guard.py:1927`)。
- **為什麼不算重複**:兩者分工不同,執行器這層處理前面考題累積的物件,個別考題那層處理計時段自己建的物件。筆記的 `WHY:`、`PITFALL:` 已寫明這個分工和否決過的方案,舊的兩處也照原樣保留。

這次照指示沒有跑測試,也沒有改任何檔;`r1-intake.md` 屬於別人的結論,沒有讀。
