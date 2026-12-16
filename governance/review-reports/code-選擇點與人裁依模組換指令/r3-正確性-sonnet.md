severity: clean

沒有發現。鏡頭沒附到節點,所以圖譜固定席筆記這一項不適用。

**①「沒有改程式行為」成立。**
- 命令:`git diff a1a067d68 85c6357 --stat -- scripts`。
- 結果:scripts/lumos 只有 +2/-1,test_lumos.py 是 +6/-3。
- 補進去的兩行落在 `_choice_kill_pick` 的 docstring 裡。我讀修後版本,docstring 的結尾 `"""` 在 `xd1)。"""`,補的句子在它之前,所以仍在三引號之內。
- `first, again, ... = [], [], {}, 0, []` 以下的程式行沒有變動。

**②測試記號改名沒漏、沒錯。**
- `_MCE_NO_TESTS_OF` 定義在 216821 行,使用在 216827(docstring)、216832(判斷)、216872(呼叫端)。定義在所有使用之前。
- 修後版本 grep `guards=` 後,`_mce_pick` 的呼叫端只有 216866、216867、216869、216872 四處。只有 216872 原本靠 `_MC_NONE`,已改掉。
- 其餘 `_MC_NONE` 都是 `_mc_cfg(table=…)` 的用法,語意是「不寫 module_cmds 這個鍵」,沒被誤改。
- 「只傳 mods_of、沒傳 tests_of → 照認」那條案例仍驗得到原本要驗的事:km 的 killing_test 預設在 bound 內,killing_module 不在現在清單 `[]`。
  - 若 tests_of 有傳,`gone` 會為真,結果是 rerun。
  - 不傳時結果才是 done,所以這條案例能區分兩種呼叫。

**③新補的 docstring 與程式一致。** 條件是 `gone = (disp == "killed" and mods_of is not None and tests_of is not None and evs and … killing_test in tests_of(x) and killing_module not in …)`。這跟「另要 tests_of 也給、殺掉它的測試還守著這一行才成立、只給 mods_of 時殺掉列一律照認」逐項對得上。

**④計劃筆記的新句子沒有跟程式矛盾。**
- 「只給 mods_of 時殺掉列一律照認」:`tests_of is None` 時 `gone` 為假,殺掉列走 `done += 1`,成立。
- 〈依據來源〉那一列說的「測試已不在守衛測試裡 → 照舊當已處置」,對應 `killing_test in tests_of(x)` 這個條件。
- 「代價是退版程序要手動重驗(見〈回退〉)」:我沒有核對〈回退〉一節是否存在,這點未驗。
- Kotlin 增量編譯那列與 REVISIT 行補的 `kotlin.incremental=false` 屬外部事實的轉述,我沒有上網核實,未驗。

**實跑結果**
- 命令:在 after 目錄(固定版本 85c6357 匯出)執行 `TMPDIR=<tt> env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k t_choice_kill_module_ledger`。
- 結果:`92 passed, 0 failed`。
- 最慢那支是 `t_choice_kill_module_ledger`,94.5s,餘裕 2x,低於 3 倍(輸出標 ⚠)。
- 這是已存在的測試耗時,不是這次修補造成。我沒有跑修前版本做對照,所以不判歸因。

**未驗範圍**
- 沒有跑修前版本。
- 只跑了一個關鍵字子集,沒有跑其他測試。
- 簿記檔(docs/.canary-log.jsonl 等)依指示未審。

我已刪除自己的臨時目錄 `/tmp/lumos-seat-work/code-選擇點與人裁依模組換指令/正確性-sonnet`。
