severity: minor

### F1 新測試檔自己寫了一支「暫時換掉屬性」的工具,既有的共用工具做的是同一件事
severity: minor
blocking: 否
依據: file: `scripts/lumos_tests/test_138_spec_decisions.py:587`

引句:「old = {k: getattr(obj, k) for k in kw}」

- **既有做法**:`_sd_swap(m, **kw)` 用 `mock.patch.multiple` 暫時換掉幾個名字,離開時換回。
- **能直接共用**:各測試分檔 `exec` 進同一個命名空間(file: `scripts/test_lumos.py:1153`),其他分檔本來就在跨檔呼叫這類工具。
- **新寫法**:`scripts/lumos_tests/test_lens_fallback_batch.py:74` 的 `_lf_patch(obj, **kw)` 手寫 getattr、setattr 加還原,功能相同。`t_lens_fallback_budget` 換 `time.monotonic` 的用法也能走同一支。
- **相近的另一支**:撥時鐘另有 `_ib_clock`(file: `scripts/lumos_tests/test_impact_batch.py:358`)。它只能往前撥,能不能直接套在這裡要看寫法 ⚠。
- **影響**:只在測試裡,結構沒有跑掉。

### 三問

**1. 分層與依賴方向:一致。**
- `_lens_base_texts` 放在派工鏡頭那一段(file: `scripts/lumos:100586`),只給 `_lens_fallback` 用。
- 它往下呼叫共用層的 `_nodehome_cat_sizes`(file: `scripts/lumos:68567`)、`_nodehome_cat_blobs`、`_git_timeout` 與 `_lens_git_dl`(file: `scripts/lumos:98937`)。
- 沒有自己另開 git 子程序,也沒有跨層直呼。

**2. 命名、錯誤處理、逾時:一致。**
- **命名**:`_LENS_BASE_BATCH = 20_000_000` 跟 `_SO_OLD_BATCH`(file: `scripts/lumos:20421`)同形。
- **湊批**:先問大小再湊批、單支超過上限自己一批,跟 `_so_old_blobs`(file: `scripts/lumos:21390`)的迴圈同形。
- **逾時**:沒時間時丟 `TimeoutError`,沿用 `_lens_fallback` 原本的做法。內層的 `left()` 用 `_git_timeout(deadline, cap=60)`,跟鄰居取上限的方式相同。
- **失敗時**:退回逐支讀用的是 `_lens_git_dl`。鄰居的失敗處理各不相同(`_read_batched` 丟例外,`_fr_check_diff_files` 記略過),這裡保留改前「讀不到就略過那支」的行為。
- **筆記**:Issue 的結案寫法(開頭「已修好」加「以下是當時的排查紀錄」)與 `Systems/派工鏡頭.md` 新增兩行 WHY 的欄位寫法,跟鄰居一致。

**3. 有沒有引入原本沒有的做法:產品程式沒有,測試有一處(F1)。**
- `_so_old_blobs`、`_fr_check_diff_files`(file: `scripts/lumos:60311`)、`_read_batched`(file: `scripts/lumos:12469`)走的是帶上限的 `_nodehome_cat_blobs_capped`,新函式問完大小後呼叫不帶上限的 `_nodehome_cat_blobs`。
- 這一點我不列為發現。這條路刻意不設單檔上限(大檔照樣讀,輸出才跟改前一樣),而直接呼叫不帶上限版、自己分批在專案裡已有先例(file: `scripts/lumos:87434`)。
- 換行轉換的 `.replace("\r\n", "\n").replace("\r", "\n")` 在主程式多處都是就地這樣寫,沒有可共用的函式。

不對齊共 1 條,其中 major 0 條。

我沒有跑測試,也沒有建暫存目錄或寫任何檔,所以沒有東西要清。
