severity: major
## 架構對齊審查結果（code-新專案附的計劃改待辦 / r1）

### 第 1 問：分層與依賴方向

放的層跟鄰居一樣，只有改狀態這一步不一樣（見 b1）。

- `PLAN_NEXT` 是模組層常數，跟同檔的 `RISK_QUESTION` 同一種寫法（`scripts/new_project.py:18-30`）。
- 開頭那段說明和原本的依據表列一樣，在 `fill_plan` 裡用字串插進正文（`scripts/new_project.py:713-723`）。
- 呼叫方向沒變：`_init_first_plan` 先呼叫 `cmd_new`，再呼叫 `fill_plan` 和 `cmd_question_add`（`scripts/lumos:48409-48424`）。`new_project.py` 沒有新增對主程式的直接依賴。

### 第 2 問：命名與錯誤處理

沒有要列的不一致。

- 常數 `PLAN_NEXT` 和測試名 `t_newproj_first_plan_is_not_a_spec` 都跟鄰居同一套命名。
- 測試在迴圈裡直接開 `_NpjBox`，再用 `try/finally` 收掉。`_npj` 只是單一箱子的包裝（`scripts/lumos_tests/test_new_project.py:127-132`），兩個技術棧各開一箱時這樣寫合理。
- 沒裝 ast-grep 時丟 `_SrcOnly`，既有測試有同樣做法（`scripts/lumos_tests/test_121_bound_tests.py:77`、`scripts/lumos_tests/test_095_csharp_rulepack.py:337`）。`scripts/lumos_tests/test_086_kotlin_rulepack.py:46` 的註解說法比較窄，但實際用法兩種都有，所以不列。

### 第 3 問：第二種做法

有一條。

**b1**
severity: major
- blocking：true
- file：`scripts/new_project.py:721`（`fill_plan`）

引句:「text = text.replace("\nstatus: doing\n", "\nstatus: todo\n", 1).replace("- status/doing\n", "- status/todo\n", 1)」

依據: file: `scripts/lumos:42511`

- **哪裡不一樣**：這次自己用兩次字串替換來改開頭欄位的狀態和狀態標籤。
- **既有做法**：`cmd_set`（`scripts/lumos:42216`）走 `_cmd_set_locked`，用 `edit_fm_scalar` 加 `edit_fm_sync_status_tag` 改狀態並同步標籤，寫完再驗一次（`scripts/lumos:42505-42525`）。
- **其他地方**：主程式裡另外幾處改狀態也都走這兩支函式（`scripts/lumos:33956-33957`、`86170-86171`、`88373-88374`）。我用關鍵字搜過 `scripts/lumos` 和 `new_project.py`，沒看到別處用字串替換改狀態。
- **跟本檔的說法衝突**：`new_project.py` 開頭寫明「主程式用 core 把既有函式交進來…這支不自己重寫一份」。
- **後果**：接手的人會看到兩套改狀態的方式。字串替換還依賴 `TEMPLATES["project"]` 的確切排版（`scripts/lumos:44225-44226`），骨架一改，替換會靜靜地不生效。
- **建議改法**：拿掉 `fill_plan` 裡這兩個替換，只留插入開頭說明。在 `_init_first_plan` 寫完正文後呼叫 `cmd_set(Env(vault), rel, "status", "todo")`，寫法比照緊接著的 `cmd_question_add`，失敗就印一句提醒。

不對齊共 1 條，其中 major 1 條。

這次只讀了檔案和用 grep 查，沒有跑測試，沒有建任何臨時目錄，也沒有改 repo 裡的東西。
