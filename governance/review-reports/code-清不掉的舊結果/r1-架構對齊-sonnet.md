severity: major

### F1 「判定依據是哪一列」的條件抄了第二份
severity: major
blocking: 是
引句:「if r.get("verdict") in _CHOICE_JUDGE_WEAK or (r.get("verdict") == "survived" and r.get("weak")):」
依據: repro: `grep -n 'in _CHOICE_JUDGE_WEAK or' /Users/enzo/orca/workspaces/lumos-toolchain/two-small-fixes/scripts/lumos`
```
113577:              ("弱證據或結果不明", lambda r: r["verdict"] in _CHOICE_JUDGE_WEAK or (r["verdict"] == "survived" and r.get("weak"))))
113650:        if r.get("verdict") in _CHOICE_JUDGE_WEAK or (r.get("verdict") == "survived" and r.get("weak")):
```
⚠ 嚴重度請編排者定。照本席的錨(判斷條件重複寫一份算第二種做法)列 major;照共用說明「重複、講不出行為風險」可降 minor。今天兩份的結果一致,我讀碼沒找到會分歧的輸入,所以這不是行為錯。
1. `_choice_kill_judge` 已經決定了用哪一列。逾時那條路的既有做法是把那一列回傳給呼叫端(`trow`,scripts/lumos:113554 起)。
2. 新的 `_choice_stale_caused` 沒有沿用,而是照 `order` 重掃一次,抄下同一個條件,再用 `why.startswith("killed_unattributed")` 從原因字串反推判定類別。
3. 同樣是「換掉原因那一句」,C# 的 `cs_why` 是在判定函式裡直接回傳原因(scripts/lumos:113583 附近)。這次改在呼叫端事後接前綴。
4. 之後有人改判定的弱證據條件或先後順序,要記得同步第二處。
5. 修法:讓判定函式多回傳依據列(或測試鍵),呼叫端只查 `whys`。或至少仿照 `_choice_judge_strong_kill` 抽一支 `_choice_judge_weak(r)`,兩處共用。

### F2 新測試函式沒沿用選擇點的命名前綴
severity: minor
blocking: 否
引句:「def t_stale_results_clear_tells():」
依據: file: `scripts/lumos_tests/test_105_choice_kill.py:641`
同領域的測試函式都叫 `t_choice_*`(`t_choice_kill_*`、`t_choice_infect_*`),這次七支叫 `t_stale_results_*`。本專案用 `-k` 比對函式名挑子集,改合併快篩的人跑 `-k choice` 會漏掉它們。檔名 `test_stale_results.py` 不帶編號,符合檔頭慣例。

### 三問
**1. 分層與依賴方向:一致,沒有跨層直呼。**
- `_choice_merge_clear` 原地改成回傳布林,三個呼叫端仍是原本那三處:`_InfectPrep._call_gate`(scripts/lumos:39676)、`_kill_merge_base_run`(40168)、`_kill_merge_screen`(40361)。
- `_choice_stale_caused` 放在判定小函式旁,由 `_ChoiceKillRun.finish` 呼叫。

**2. 命名與錯誤處理:大致一致。**
- 原因常數 `_CHOICE_MERGE_STALE_WHY` 跟 `_CHOICE_MERGE_NO_RESULTS_WHY`、`_HANG_WHY` 同一個寫法(38465–38468)。
- 回傳布林、印字交給呼叫端,同 `_choice_init_file_write`。
- 快篩那處寫 `mg.kinds`、`mg.whys` 再呼叫 `_kill_merge_breaker`,同下方既有路徑(約 40384–40390)。
- 感染觀測回 `(None, 原因)`,原因有登記進 `_CHOICE_INFECT_WHY`。
- 原因前綴改變了冒號前段的統計鍵(24832),這跟 `cs_why`「原因句當統計鍵」的做法相同,不列。

**3. 第二種做法:只有 F1。**
- 清理用「刪完用 `lstat` 看還在不在」,跟 `built.exists()` 那處(45910)同一路。
- 測試沿用 `_ckm_repo`、`_ckm_inproc`、`_cki_prep`、`_ck_*`。
- `_StaleLock` 手動替換 `shutil.rmtree`,跟選擇點測試手動替換模組函式的寫法相近,不列。

### 本席範圍外,轉給編排者(讀碼推得,沒實跑)
- **既有測試可能變成空過**:`t_choice_kill_merge_signal_race`(scripts/lumos_tests/test_106_choice_kill.py:158)靠在 `_choice_merge_clear` 裡發訊號,測「看停止旗標之後、登記程序之前」這個空窗。快篩的清理現在移到套壞法與看旗標之前,訊號會先被 `should_stop` 攔下,不開 Gradle。原本的斷言仍會綠,但快篩那一案已測不到原本要守的那段。建議找正確性或測試席查證。
- **派工說明混入別題內容**:`brief-r1.md` 尾端有一段「複看輪(第 4 輪)」,講的是掛鉤與 `core.quotePath`,跟本題無關。我沒照做,只照前半段審。

我沒有建立席位資料夾,也沒開背景程序,所以沒有東西要清。固定席筆記沒有逐篇查,本席只判做法一致性。

不對齊共 2 條
