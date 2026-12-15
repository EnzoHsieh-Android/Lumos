severity: minor

### h1 資料夾只有進入權限時,修前能載入,修後被拒
severity: minor
blocking: 否
依據: repro: 用 `_module_cmds_check` 對同一個模組資料夾(含 `build.gradle.kts`)設 `chmod 0311`,修前、修後各跑一次(探針已隨暫存目錄刪除)
```
money --x b ({'core/money': 'gradle :money:test'}, None)
money --x a (None, '設定檔 test.module_cmds 的鍵「core/money」:讀不到資料夾 /tmp/.../core/money,無法核對鍵的寫法')
```
引句:「os.listdir(mdir)
        os.stat(os.path.join(mdir, _GRADLE_BUILD_NAMES[0]))」
失敗場景:模組資料夾沒有讀取權限、但有進入權限(0311)時,`_gradle_has_build` 用的是 stat,認得到建置檔。修前這張表合法。修後 probe 先對該資料夾 `listdir`,丟 PermissionError,整張表變成錯誤,這個平台的綁定測試全部證不出。連 `core/money` 本身是 `0644`(可列、不可進)時,錯誤句改講「讀不到」而不是「沒有建置檔」,這是修補的目的,方向正確。⚠ 只有 `--x` 這個組合是收緊。Gradle 自己要列模組資料夾,真實專案很難碰到。
歸因:有證據的修復回歸。修前輸出和修後輸出如上,兩版都是在 `_module_cmds_check` 同一入口、同一輸入下跑的。

### 已逐項驗過、沒有出錯的地方
- **刪掉的條件 `pe.get("module_cmds_error")` 等價:** `_platform_module_cmds` 在有錯時只寫 `module_cmds_error` 就 return,不寫 `module_cmds`。所以錯誤平台的 `pe.get("module_cmds")` 本來就是空,`not pe.get("module_cmds")` 對每種輸入結果都跟舊式 `or` 相同。我另外看過:迴圈後面 `by_module and pentry.get("module_cmds_error")` 那一支仍會接住錯誤平台。測試裡沒有同時帶 `module_cmds` 與 `module_cmds_error` 的手造 pdata。
- **殺傷力錯誤說明的開頭:** `_MODULE_CMDS_TAG` 沒有重複(`_module_cmd_items` 回的錯誤句本身不帶 TAG)。
- **`_bt_mc_cache` 的 `or` 判斷:** `_ModuleCmdCache` 沒有 `__len__` 或 `__bool__`,實例一律為真,不會因為「空快取」而被當成沒給。
- **快取鍵加平台根:** 規格閘的 pdata 與 `_run_bound_tests` 都是 `load_platforms(rr)`,根相同。修正關卡的 pdata 是 `load_platforms(tree)`,也跟跑的那步相同。所以共用真的發生,不是空傳。
- **其餘 `_spec_gate_judge_items` 呼叫端:** 第 18755 行(推送端)不傳 cache,預設 None,等於舊行為。
- **`_BtReasons` 與 `_cs_why`:** 後面只有 `del`、`items()` 與 `in`,dict 子類都支援。
- **`_bt_multi_detail`:** 300 個模組各 300 個檔,長度 612 字、耗時 0.026 秒。7 項時最差的先列,穩定排序,與 `max()` 選到的那一項一致。
- **`_canon_caseless`:** U+1E9B U+0323 與 U+1E69,修後相等、修前不等。
- **`_module_cmds_show`:** 零寬空白與 `\ufe0f` 變成 `\u200b`、`\ufe0f`,截短仍在跳脫前,每字最多 6 字。
- **非字串鍵:** 修前 `TypeError`(排序時),修後回 `(None, 「鍵要是字串…」)`。
- **多平台最上層 `test.module_cmds`:** 連載入兩次只印一次;單平台寫法不印。

未列的次要觀察(沒有具體失敗情境):
- `_BtTails` 與 `_BtReasons` 兩個旁路各掛一份快取,`_bt_mc_cache` 優先取 tails。目前沒有呼叫端兩個都傳,所以不會取錯。
- 同一個資料夾在 `_module_cmds_key_issue` 裡被列目錄兩次(probe 一次、`_module_cmds_disk_issue` 對上層各一次),效能影響可忽略。

### 固定席
這次沒附到固定席節點(鏡頭計算超時),略過。

### 三問
**① 原問題的修復效果有何行為證據?** 以下是我實跑的兩版比較,沒有拿到作者的因果結論來對。
- **權限:** `core` 設 `0000` 時,修前講「沒有 Gradle 建置檔」,修後講「讀不到資料夾」。這是被修的問題,可比較,確認已修好。
- **非字串鍵:** 修前丟 `TypeError`,修後回有訊息的錯誤。可比較,已修好。
- **不可見字元:** 修前原樣印出 `\u200b` 等字元,修後變成可見的跳脫寫法。可比較。
- **canonical caseless:** 修後 `_canon_caseless` 對 D145 的例子判相同,修前的 `nfc().casefold()` 判不同。
- **項數上限:** `_bt_multi_detail` 在 300 個模組時 612 字,有上限。修前的程式碼在這個輸入下沒有逐一重跑,我只對 diff 做了判讀,未對修前實跑,所以這一項對「修前」是未判定。
- **最上層提醒:** 修後只印一次。修前沒有這個提醒,是新增行為,所以沒有「同一案例的修前結果」可比。

**② 修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?**
- **正常路徑:** 權限正常的模組,修前、修後都回 `({'core/money': ...}, None)`。
- **錯誤路徑:** 見 h1。
- **相鄰呼叫路徑:** `_run_bound_tests` 的兩個呼叫端、`_spec_gate_judge_items` 的三個呼叫端、`_spec_gate_runnable` 的唯一呼叫端都看過。我另外在 `/tmp` 的 `--shared` clone(固定提交 503e2e8)跑了既有測試 `t_module_cmds_config`:86 項通過、0 失敗。其餘五支(`t_module_cmd_targets`、`t_bound_tests_module_cmd`、`t_bound_prechecks_module_cmd`、`t_guard_kill_module_cmd`、`t_platform_cmd_key`)我沒跑。

**③ 新發現的同一案例在修前、修後各是什麼結果?** 只有 h1:`chmod 0311` 在修前通過、修後被拒,輸出貼在上面。

總結:最高等級 minor,共 1 條
