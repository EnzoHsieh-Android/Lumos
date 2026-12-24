severity: minor

逐段讀過 `scripts/lumos`、新增測試與手冊的 Swift 段,沒有找到會做出錯誤行為的地方。只有一條測試覆蓋的缺口。

### F1 import 樣式宣稱接受的四類寫法,各自改壞後新測試照綠
severity: minor
blocking: 否
引句:「r"(?:^\ufeff?|;)[ \t]*(?:@\w+(?:\([^()\n]*\))?[ \t]+)*(?:(?:public|package|internal|private|fileprivate)[ \t]+)?"」
file: `scripts/lumos:6934`
依據: repro: 在隔離 clone 裡逐一改壞 `SWIFT_TEST_IMPORT_RE`,每次跑 `python3.14 scripts/test_lumos.py -k t_swift_walk`

```
tab       ([ \t]* 改成 [ ]*)                                   rc 0  31 passed, 0 failed
access    (public|package|internal|private|fileprivate 只留 public) rc 0  31 passed, 0 failed
kinds     (class|struct|enum|… 只留 class)                      rc 0  31 passed, 0 failed
attrargs  (@\w+(\(…\))? 去掉括號引數)                          rc 0  31 passed, 0 failed
```

現行程式是對的,缺的是守住它的測試。
- **哪個輸入會壞**:假設日後有人把存取修飾詞改窄。`Verify/Checks.swift` 第一行是 `internal import XCTest`,路徑又不像測試,這支檔就會被當成正式碼。
- **走到哪裡**:`_walk_test_files` 的 `ftest.search` 比不中,`_cs_choice_test_name` 也回否,於是跳過。綁定的合約會被判成不是真的測試。
- **同樣沒有案例的寫法**:tab 縮排、`@_spi(X) import Testing`、`import struct …`。
- **測試現況**:`t_swift_walk_test_files_only` 只放了 `public`、`class`、空格縮排、無引數屬性。
- **為什麼列 minor(⚠)**:要同時「路徑不像測試」又「用到這幾種寫法」才受影響。計劃量到路徑不像測試、但有 import 的檔只有 6 支。在 `files` 那張表補四個小檔就能守住。

### 其他查過、沒有列為發現的部分
- **① Kotlin/Java 既有行為**:沒有看到被帶壞。Gradle 兩句錯誤訊息組出來跟原本逐字相同。快取鍵在沒給 `names` 時仍是兩格,認模組仍走 `_gradle_has_build`。健檢的 Android 段用 `_INIT_GRADLE_PROFILES` 過濾,不會掃到 Swift 平台。
- **② 真測試檔被漏掉**:漏掉的條件是沒有直接 import 且路徑不像測試,計劃的〈實務隱患〉已寫明,不重報。
- **③ 鍵寫錯**:冒號、沒有 `Package.swift`、同名資料夾、進不去的訊息都對。鍵寫 `.`(平台根本身)時只會得到「不是合法的相對資料夾」那句,沒講根套件不算模組。這句是 Gradle 原有的行為,不是本次引入。
- **④ 兩平台並存與巢狀套件**:歸屬照計劃的預期值表,相關測試通過。
- **⑤ 篩選式**:我用 Swift 6.4.4 自造套件跑 `swift test --package-path Packages/Pay --filter '[./]{method}(\(|$)'`。
  - `testPay`(旁邊有 `testPayLater`)跑 1 支。
  - `freeOne`(旁邊有 `freeOneMore`)跑 1 支。
  - 帶參數的 `arg` 跑 1 支、2 個案例。
  - 不存在的名字印「No matching test cases were run」。
  - 手冊的 `xcodebuild` 那一列我沒跑(本席不准跑 xcodebuild)。`run_cmd` 的工作目錄是平台根,手冊「指令在平台根執行」的說法跟程式一致。

### 固定席筆記的回答
- **`guard-kill`(結束碼優先序、`--json` 只印一行)**:不影響。這次沒改結束碼與輸出那幾段,Swift 只是經既有的分組拿到模組指令。
- **`bound-tests-gate`(懸空或假綁定要擋)**:合約沒被破壞。行為上的變化是只存在於被排除檔案裡的名字,現在會判成假綁定並擋下。這是計劃要的,說明也印得出檔案要符合的條件。
- **`lumos-cli-lifecycle`(re-inject 只改標記之間)**:不影響。這次只改初始化的提示常數。
- **`測試假綠形態`**:不違反。`t_swift_discovery_skips_build_dirs` 的假檔補了 import,避免被新規則先排掉而空轉。
- **`lumos-cli-read`(搜尋濾網)與 `design-loop`(處置閘)**:不影響,diff 沒碰這兩段。
- **其餘只列名的節點與兩篇帶 ★RISK★ 的**:我沒有逐篇打開。從 diff 看,改動集中在模組指令表、測試檔走訪、初始化提示。
- **新增殘留**:提示說算不出來。我看了 diff 的檔案清單,沒有 `governance/residual-index.json`,也沒有 `docs/.governance-log.jsonl`,所以這份 diff 沒有帶進新的殘留問答可核。

### 實際跑過的指令
- `-k t_swift_module`:19 過。
- `-k t_swift_walk`:31 過。
- `-k t_module_cmd`:212 過。
- `-k t_swift_init_run`:15 過。
- `-k t_swift_discovery`:3 過。
- 上面的四項改壞實驗(在隔離 clone 裡),以及自造套件的 `swift test`。

我的臨時目錄 `/tmp/lumos-seat-work/code-iOS多模組依模組選測試指令/正確性-sonnet` 已刪除。`/Users/enzo/harness/lumos-ios-l7` 沒有改動;`git status` 只有 `governance/review-reports/code-iOS多模組依模組選測試指令/` 這個未追蹤目錄。

最高等級:minor
