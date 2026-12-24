severity: minor

整份沒有找到會讓實作者做出壞系統的洞,下面 5 條都是 minor。

**1. 建議的篩選字面照抄進設定檔,整份設定會失效**
- 輸入:`.lumos/config.json` 是單平台 `swift-xctest`,`module_cmds` 的值照 spec 寫 `swift test --package-path Packages/Pay --filter '[./]{method}(\(|$)'`,反斜線沒有寫成兩個。
- 走到:`load_platforms` 解析 JSON,報 `Invalid \escape`。
- 壞在:整份設定被丟掉,退回 `csharp-xunit` 預設,`run_cmd` 是 None,表和 App 的指令全部消失。我在臨時專案實跑過,畫面有印兩行警告,不是靜默。
- 為什麼會照抄:spec 只給 shell 形狀。S6 要求文件寫「Swift 的設定例」,人工核對那一列也沒要求例子能解析。
- 建議:S6 的設定例用 JSON 形狀(`\\(`),核對時用 `json.loads` 解一次。
引句:「`swift test --package-path <套件> --filter '[./]{method}(\(|$)'`」
severity: minor
blocking: 否。有明顯警告,改文件例子即可,不影響機制設計。

**2. 照「做法」改測試,S8 綁的測試只釘字面,驗不到行為**
- 輸入:實作者照做法,只改 `t_swift_init_run_cmd_package_vs_xcode` 第④項的預期字串。
- 走到:S8 綁的就是這支測試。它目前只做 `pkg == "<字面>"` 和「提示裡含字面」的比對。
- 壞在:S8 要的「對到帶參數的測試、不對到名字更長的測試」和預期值表那兩列 S8 完全沒有被執行,規格閘卻會看到紅轉綠。
- 建議:做法寫明要新增正規式比對的斷言(`arg(n:)`、`S/arg(n:)`、`freeOneMore()`、`testPayLater`)。
引句:「跟著改那一個預期值(理由:實測舊寫法漏掉帶參數的測試,不是為了讓測試變綠)」
severity: minor
blocking: 否。預期值表已列出案例,照表寫的實作者會補上。

**3. 做完後有幾處既有文字變成錯的,spec 沒列**
- `Projects/iOS跑過才算跑過_計劃`(status: done)的做法 3 寫「內容固定是」舊字面 `(\(\)|$)`。預期值表 S6 列也釘舊字面,並寫「對 Swift Testing…各對到剛好一支」,帶參數的測試已被本 spec 實測推翻。
  - file: `docs/lumos-toolchain-knowledge/Projects/iOS跑過才算跑過_計劃.md:42`
  - file: `docs/lumos-toolchain-knowledge/Projects/iOS跑過才算跑過_計劃.md:69`
- `Projects/多模組依模組選測試指令_計劃` 的 S1 條款寫「平台不是 Gradle 的 profile」就記錯,`swift-xctest` 放行後這句不成立。它第 120 行的「表只收 Gradle 的 profile」同樣過期。
  - file: `docs/lumos-toolchain-knowledge/Projects/多模組依模組選測試指令_計劃.md:229`
- `_module_cmd_targets` 的說明字串也寫「而表只收 Gradle 的 profile」。
- S6 的文件清單只有 reference 和兩篇 Systems,以上都不在裡面。
- 建議:兩篇計劃各加一句指到本計劃的翻案註記,docstring 一併改。
引句:「初始化的替代指令改常數 `_SWIFT_PKG_SKELETON_RUN_CMD` 與它上面那段註解」
severity: minor
blocking: 否。過期的是舊計劃與註解,不改變實作行為。

**4. 已經照舊提示設好的專案沒有遷移說明**
- 輸入:消費專案的 `run_cmd` 是先前初始化提示給的 `swift test --filter '[./]{method}(\(\)|$)'`,合約綁到帶參數的 `arg(n:)`。
- 走到:這次只改初始化常數,既有設定檔不會動,健檢也沒有檢查。
- 壞在:合約測試閘一直判證不出。`guard kill` 跑 0 支、結束碼 0,每條壞法都報「測試沒守住」。
- spec 的〈相容〉只講了 `SourcePackages`,沒講這件事。
- 建議:相容節和 reference 加一句「舊字面要手動換」。
引句:「**相容**:綁到 `SourcePackages` 或 `Carthage` 底下測試的合約會被判成不是真的測試」
severity: minor
blocking: 否。不會假綠,缺的是一句遷移說明。

**5. 下載資料夾換個名字,開表後照樣判證不出,錯誤訊息的建議也不對**
- 輸入:CI 用 `-clonedSourcePackagesDirPath .spm`。`.spm/checkouts/Dep/` 有自己的 `Package.swift` 和 `testPay`,`Packages/Pay` 也有 `testPay` 並列在表裡。
- 走到:`.spm` 不在 `CODE_SKIP_DIRS`,也不在新增的兩個名字裡,走訪會掃進去。`_module_cmd_items` 得到一半表內、一半表外。
- 壞在:訊息叫人「把後者的模組列進表,或把其中一支改名」,對下載來的相依套件兩樣都不該做。
- 建議:至少在文件寫明只略過這兩個名字,其他下載位置要放到專案外。
- ⚠ 真實專案用 `.spm` 這類名字的比例我沒有查。
引句:「Swift 平台走訪測試檔時略過 `SourcePackages` 與 `Carthage`(下載回來的相依套件)」
severity: minor
blocking: 否。結果是證不出,不是假綠,且有改下載位置的出口。

**逐節結果**
- 白話、名詞、需求原話、PRIOR-ART、RETIRE-IF、依據來源:已讀,無 finding。
- 實測:只有第 1 條相關。21 個 App 的統計和 Xcode 篩選行為我沒有重跑。
- 範圍與做法:除第 2、3 條外,我查的現況假設成立。
  - `_MODULE_CMDS_PROFILES` 只有載入檢查一個讀者。
  - `_walk_test_files` 用的 profile 是整份字典複製,新的選填格會保留。
  - 健檢的 Android 段只看 Gradle 平台,Swift 表寫錯只靠載入時的警告。
- 不做、回退:已讀,無 finding。
- 與總路線、`gradle模組認法`、`test-profile-multiplatform`:沒有發現衝突的既有決定。後兩篇要改的句子已在 S6 範圍內。
- 驗收條款、預期值表:除第 1、2 條外,已讀,無 finding。

**實務隱患**
- 併發:無新增。快取是單次執行自用;`bound_tests.parallel` 下兩條指令打到同一套件的情況我沒有實測。
- 效能:無。只有寫了表的平台多做檔案查詢。
- 資源:無新增。`guard kill` 每個平台共用一棵隔離樹,Swift 套件首次要冷編譯,只是比較慢。
- 回滾:spec 的敘述與現行「非 Gradle 就記錯」的程式一致。更舊、沒有模組表功能的版本會忽略表,reference 已有退版自查段落。
- 相容:見第 4、5 條。

**固定席**
- `Systems/test-profile-multiplatform`:「只有 Gradle 能寫表」那句會被推翻,S6 已涵蓋。
- `Systems/gradle模組認法`:Gradle 路徑不改;責任欄只講 Gradle,S6 已列要更新。

我沒有跑測試總檔、沒有開模擬器、沒有改 repo 任何檔。自己的臨時目錄已刪除。

最嚴重等級:minor;blocking 0 條。
