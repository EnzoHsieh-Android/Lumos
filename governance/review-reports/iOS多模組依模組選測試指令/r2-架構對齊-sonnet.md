severity: major

1. **新的「Swift 檔是不是測試」路徑規則,是專案裡又一套判法,跟既有幾支答案不同,計劃沒提要不要共用** ⚠ 交編排者

severity: major
blocking: 是

引句:「路徑:從平台根自己的名字起算,有一段資料夾名、或檔名(去副檔名)以 `Test`、`Tests` 結尾。平台根更上層叫什麼不影響。分大小寫。」

專案裡已經有幾支在回答同一件事,而且 `.swift` 都在它們的範圍內:

| 既有判法 | 對照 | 規則 | 跟新規則哪裡不一樣 |
|---|---|---|---|
| `_testmap_is_test` | `scripts/lumos:89213`、`scripts/lumos:89208` | 資料夾只認整段 `tests?`、`specs?`;Swift 檔名只認 `Tests`,明寫單數 `Test` 僅限 java | `AppTests/B.swift` 它說不是、新規則說是;`SpeedTest.swift` 它說不是、新規則說是 |
| `_nodehome_in_stack_test_dir` | `scripts/lumos:64136` | 只看頂層資料夾的結尾,樣式從 `TEST_PROFILES` 推(`scripts/lumos:64079`,「不另寫清單」),還要旁邊有同副檔名的正式碼 | 新規則看任一層,也不從格式定義推;`Test` 單數不在 swift 那列的 `dirs` 裡 |
| C# 那支的路徑段判法 | `scripts/lumos:104668` | 路徑段以 `Test`、`Tests` 結尾 | 最接近新規則,但沒共用 |

- **直接重用不行**:`_testmap_is_test` 認不得 `AppUITests/`,會打掉 S4;`_nodehome_is_test` 需要整棵樹的版面。
- **同類先例**:這個專案容許各支分開,但會寫明清單與理由(`scripts/lumos:51197`;`scripts/lumos:7379` 那支的「為什麼不重用」)。計劃兩樣都沒有。
- **建議最小修法**:二擇一。一是抽一支「路徑段或檔名以 Test、Tests 結尾」給這裡與既有相近者用。二是在〈做法〉與函式說明寫明為什麼不重用、哪些路徑會答得不一樣。編排者若接受後者,本條可降為 minor。

2. **新濾掉的檔沒有「為什麼找不到」的提示,跟鄰居的錯誤處理不一致**

severity: minor
blocking: 否

引句:「真測試被誤排除時,把檔名或資料夾取成 `Tests` 結尾就會收。」

- 既有做法:測試名因檔名錨被濾掉時,`_anchor_migration_hint`(`scripts/lumos:8240`)會點名那支檔並講出口。
- 它的寬鬆掃描只把 `file_name_match` 清掉。照計劃,被新規則濾掉的 Swift 測試不會有任何提示,出口只寫在計劃裡。
- 建議:寬鬆掃描一併放寬新的兩格並講原因,或寫明不做。

3. **import 比對寫「從行首比」,鄰居容許縮排** ⚠

severity: minor
blocking: 否

引句:「內容有一行 import XCTest 或 Testing:從行首比,前面可以有屬性(`@preconcurrency`)與存取修飾詞(`public`)」

- 既有認 Swift import 的樣式是 `^[ \t]*import\s+SwiftUI\b`(`scripts/lumos:50293`,UIKit 那條同形)。
- 照字面實作,`#if canImport(XCTest)` 裡縮排的 import 會認不到。建議寫明容許行首空白。

## 四問

**1. 分層與依賴方向:對齊。**
- 底層抽一支「資料夾、檔名清單」的函式,`_gradle_has_build`(`scripts/lumos:102402`)改叫它、簽名不變,仍只有一份寫法。
- `_gradle_build_dirs_fs`(`scripts/lumos:102457`)加選填參數,呼叫方向不變。
- 濾檔放在 `_walk_test_files`(`scripts/lumos:7953`),測試存在判定與認模組因此看同一批檔,符合它「走檔只有這一份」的寫法。

**2. 命名與錯誤處理:大致對齊。**
- 沿用 `_gradle_*` 舊名並在說明寫明 Swift 也用,可以接受。
- 錯誤訊息仍走 `_module_cmds_check`(`scripts/lumos:7463`)那一套。
- 不齊的是第 2 條。兩個新選填格沒有給名字,實作時照 `file_must_match` 的命名即可。

**3. 第二種做法:部分不對齊。**
- 不對齊的是第 1 條的路徑判法(另有第 3 條的 import 樣式小差異)。
- 模組指令表沿用既有那張,沒有另立第二套。
- 「看同一層有什麼檔才跳過資料夾」跟 `_dotnet_output_dir`(`scripts/lumos:45074`)同形,也沒有動 `CODE_SKIP_DIRS`(`scripts/lumos:6880`),對齊。
- 能不能寫表的對照表取代 `_MODULE_CMDS_PROFILES`(`scripts/lumos:7335`),是原地擴充,對齊。

**4. 落點:對齊。**
- `Systems/test-profile-multiplatform` 的責任本來就含模組指令表與平台測試索引,見 `docs/lumos-toolchain-knowledge/Systems/test-profile-multiplatform.md:8`。
- `Systems/gradle模組認法` 管建置檔與歸屬那幾支,見 `docs/lumos-toolchain-knowledge/Systems/gradle模組認法.md:6`。責任欄現在只講 Gradle,S6 已列要改。
- `Systems/lumos-cli-lifecycle` 管初始化,見 `docs/lumos-toolchain-knowledge/Systems/lumos-cli-lifecycle.md:8`。
- 不需要另開一篇。

這次只讀檔,沒有改 repo、沒跑測試,也沒建臨時目錄,所以沒有要刪的東西。上面的「答案不一樣」是讀正規式推的,沒有實跑。

不對齊共 3 條,其中 major 1 條
