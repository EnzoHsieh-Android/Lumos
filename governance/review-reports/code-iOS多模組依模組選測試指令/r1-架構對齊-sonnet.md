severity: clean

沒有發現。這份 diff 是沿用既有的模組指令表、歸屬判斷和查法，沒有另起第二套做法，也沒有跨層直呼。

**第一問：分層與依賴方向。對齊。**
- Swift 套件走的是原有那條路：表的檢查在 `scripts/lumos:7458`（`_module_cmds_key_issue`），查法在 `scripts/lumos:98410`（`_module_cmd_items`），歸屬判斷是 `scripts/lumos:102578`（`_gradle_module_of`）。呼叫端沒有新增入口。
- `_dir_has_build`（`scripts/lumos:102661`）放在原 `_gradle_has_build`（`:102667`）旁，後者改成呼叫它。
- 快取鍵只在非 Gradle 時多一格（`:102722` 起），Gradle 的鍵形狀不變。
- `_walk_test_files`（`:7972`）是測試檔走訪的唯一一份，兩個新篩選都加在這裡。共用它的殘留索引、合約測試閘、綁定提示因此一起生效，沒有另寫第二個走訪。
- 它呼叫 C# 那一區的 `_cs_choice_test_name`（`:104934`），是重用既有的路徑判法，不是新寫一支。

**第二問：命名與錯誤處理。對齊。**
- 新的格式欄位 `skip_dirs_beside`、`file_or_path_test`、`file_hint`（`:7158` 起）照 `TEST_PROFILES` 既有選填格的寫法，讀法都是 `profile.get(...)`，同 `file_must_match`。
- 錯誤仍是回一句訊息、不丟例外。Gradle 的訊息字面維持原樣。
- `names=None` 代表 Gradle，因此出現 `if names else _gradle_has_build` 的分流。既有測試會替換 `_gradle_has_build`（`scripts/test_lumos.py:223236`、`:223656`），保留這個入口是合理的。
- 函式名帶 `gradle` 或 `_cs_` 卻也服務 Swift，兩處說明文字都寫明了。`gradle` 那一處另有圖譜的 WHY 行記下「不改名」的取捨，不另列。

**第三問：有沒有第二種做法。對齊。**
- `_MODULE_CMDS_PROFILES` 這個 tuple 換成 `_MODULE_CMDS_BUILD_FILES` 對照表，是取代，不是並存。
- 「旁邊有某支檔才略過資料夾」是新的欄位。既有的 `CODE_SKIP_DIRS`（`:6880` 附近）只看名字，會丟掉專案自己叫 `checkouts` 的資料夾，不能直接沿用。
- 新測試沿用 `check`、`_mc_tmp`、`_mc_cleanup`、`_fs_write`。兩種載入器 `_load_lumos_module` 和 `_load_lumos_inproc` 本來就都有人用。
- 手冊新增的 Swift 例子跟既有 Gradle 例子放在同一節、用同一種 JSON 形狀。

**不對齊共 0 條，其中 major 0 條。**

**⚠ 交編排者參考（不計條數，都是讀碼得出、沒有實跑重現）**
1. 健檢的表錯段落只看 `_INIT_GRADLE_PROFILES`（`_doctor_android_setup_lines`，`scripts/lumos:5384`）。所以 Swift 平台的表寫錯時，健檢只有載入時那行 ⚠ 警告，不像 Kotlin 還會列在健檢段落裡。該段本來就是 Android 專用，專案沒有 iOS 的對應段落可比，我不判不一致。
2. 排除提示和手冊只寫「路徑有一段以 Test、Tests 結尾」。實際重用的 `_cs_choice_test_name` 還認 `Testing`、`TestSupport` 這類分段。實際比說明寬，是否要補字請正確性席或編排者決定。

**固定席筆記的回答**
- **guard-kill 兩條（回傳碼優先序、`--json` 只印一行）**：diff 沒改 `guard kill` 的判定與輸出。改到的只是共用查法認模組時用哪個建置檔名。
- **bound-tests-gate**：閘的擋與不擋規則沒改。Swift 有表時依套件換指令；被篩掉的檔裡的名字會判成不是真測試而擋下，方向是擋，不是放。
- **lumos-cli-lifecycle（re-inject 保留區塊外內容）**：沒碰。該筆記只多一行篩選式的 WHY。
- **測試假綠形態**：diff 在 `t_swift_discovery_skips_build_dirs` 兩支假檔補了 `import XCTest`，避免新篩選讓舊斷言照綠，符合該合約的精神。翻紅實驗我沒有重做。
- **lumos-cli-read（搜尋排除規則）與 design-loop（處置閘）**：沒碰。
- **pitfalls-code-loop、loop-convergence-recording 與其餘只列名的節點**：只因同動 `scripts/lumos` 被牽到，我沒有逐篇打開。
- **殘留問答**：diff 裡 `residual-ask` 出現 0 次，新增的治理帳只有 `spec-gate` 一列和 `design-loop` 兩列。因此沒有換編號或改字重問的問題，也沒有第二代理要對照。

**實際跑過的指令**：讀派工詞與固定席檔；`git diff` / `git diff --stat` / `git log` / `git status` 看範圍 `a28377ffd..d8beb48cf`；用 `grep`、`sed` 對照 `scripts/lumos`、`scripts/test_lumos.py`、`skills/lumos-project-notes/reference.md` 與計劃筆記。測試、`swift test`、改壞實驗都沒跑。沒建臨時 repo，`/tmp/lumos-seat-work/code-iOS多模組依模組選測試指令/` 不存在，沒有東西要刪。

相關檔案：
- `/Users/enzo/harness/lumos-ios-l7/scripts/lumos`
- `/Users/enzo/harness/lumos-ios-l7/scripts/test_lumos.py`
- `/Users/enzo/harness/lumos-ios-l7/skills/lumos-project-notes/reference.md`
- `/Users/enzo/harness/lumos-ios-l7/governance/review-reports/code-iOS多模組依模組選測試指令/r1-snapshot.patch`
