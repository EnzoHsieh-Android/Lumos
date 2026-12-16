severity: clean

## 審查範圍與方法

我讀完整份 `r1-pack-code.patch`(1288 行),再用 `python3.14` 以 SourceFileLoader 載入 `/Users/enzo/harness/lumos-toolchain-module-cmds/scripts/lumos`,在臨時假專案上實跑。實跑範圍:

- `load_platforms`:空表、`null`、缺建置檔、正規化後重複、大小寫不同、冒號鍵、單平台 `test.module_cmds`
- `_module_cmd_items`:同名測試落在兩個表內模組、巢狀模組沒列進表、不存在的測試名
- `_run_bound_tests`:實際跑 echo 指令,看多項取最差與說明字串
- `_kill_module_group`:帶平台前綴、帶反引號、同名多模組、平台不在表內
- `_test_cmd_unfilterable`、`_spec_gate_runnable`

我找不到會做錯事的輸入,下面是走過的路徑。

### 逐項核對

1. **鍵正規化與磁碟比對**:`core/money/` 與 `./core/money/` 正規化成同一個鍵。大小寫不同、冒號鍵、空表、`null` 都在載入時被檢出或放行,不丟例外。
   - 表有錯時,`_run_bound_tests` 把那個平台的測試判為證不出,說明帶 `_MODULE_CMDS_TAG`。
   - `_bound_tests_check` 先把 `module-cmds` 碼從 `_cs_why` 分出去,C# 專用欄位沒被污染。
   - `_bound_unfilterable_generic` 在只有模組表錯誤時不印通用的 `run_cmd` 那句,符合註解。
2. **模組認定**:認模組走 `_gradle_module_of`,取最近一層有建置檔的資料夾。
   - 巢狀模組沒列進表時落到平台指令。
   - 同名測試一半表內一半表外時回錯誤。
   - 兩個表內模組同名時,各跑各的、取最差,耗時相加。
   - `E2E_PATH_DEPTH_MAX` 與 `_gradle_dir_prefixes` 的層數上限一致,深度不會讓鍵通過檢查卻永遠對不到。
3. **`_run_bound_tests` 改寫**:
   - `plan` 的第四格改成清單,`for *_x, how in parts` 同時接得住兩格與三格的 `how`。
   - `tails`、`noresult`、`reasons`、`cs_ran` 旁路都改成只填最差那一項;單項時與原本相同。
   - 結果元組的形狀與平台欄不變。
4. **沒有表的專案**:
   - `_module_cmd_items` 在沒有表時直接回 `run_cmd`,不掃檔、不開子程序。
   - `_kill_module_group` 沒表時直接回 `(None, None)`。
   - 分組鍵 `(平台, None)` 與原本的每平台一組等價。
   - `dirty_seen` 讓同一平台只查一次,沒表時與原本等價。
   - `_kill_log_rows` 只在 `module` 有值時多寫欄位。舊帳本不受影響,舊程式也讀得了新帳(多的鍵直接忽略)。
5. **資源與例外**:
   - `_platform_name_files` 的 `OSError` 在 `_module_cmd_items` 被接成空索引。
   - 檔案系統查詢的 `OSError` 在 `_module_cmds_key_issue` 被轉成「讀不到資料夾」。
   - 每組殺傷力驗證各自用 `with _isolated_worktree`,提早 `continue` 不會漏收。
6. **`cmd_guard_kill` 刪掉 `plats` 變數**:我在整支函式範圍內掃過,沒有後續使用。
7. **`_gradle_module_candidate` 抽共用**:`_gradle_build_dirs_fs` 與原本逐層 `isfile` 的結果相同。
8. **`_spec_gate_push_one`**:模組指令表的證不出照擋、不記漏網。測試包有對照組(同現場沒有表且紅則記漏網)。
9. **快取(`_ModuleCmdCache`)**:每次呼叫建一份,不跨程序、不落檔。同一次執行中不會讀到過期的索引。

### 固定席筆記判定

這次鏡頭計算超時,沒有附固定席節點,不必逐條答。

### 兩點觀察(不夠格當 finding,留給編排者參考)

- `cmd_spec_gate` 多叫一次 `load_platforms(rr)`。`.lumos/config.json` 本身壞掉時,「讀不了」那行提醒會多印一次到標準錯誤。只在設定本來就壞的情況發生,不影響判定、帳本或結果。
- `cmd_guard_kill` 結果列蓋章時一律 `res.pop("module")`。沒有表的專案裡,配方若自帶 `module` 欄,`--json` 輸出會少這一欄。配方 schema 本來沒有這個欄位,我判定沒有實際影響。

共 0 條,blocking 0 條,max severity clean
