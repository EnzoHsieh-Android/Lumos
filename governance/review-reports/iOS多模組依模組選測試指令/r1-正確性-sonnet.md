severity: major

**1. Swift 的測試掃描會把正式碼裡叫 `test…` 的一般函式當成測試，開了表之後正常的綁定會判證不出。**

- **輸入**：`App/Settings.swift` 裡有 `func testConnection() async {}`（App 常見的「測試連線」功能，不是測試）。真正的測試 `testConnection` 在 `Packages/Pay/Tests/PayTests/A.swift`，表是 `{"Packages/Pay": …}`。
- **走到哪**：`SWIFT_TEST_RE` 有一支 `\bfunc\s+(?=test)`，不要求任何註記。`swift-xctest` 沒有檔名篩選，`_walk_test_files` 會走遍所有 `.swift`。所以索引裡 `testConnection` 有兩支檔。`_module_cmd_items` 判成一半表內、一半表外。
- **實跑**：我載入 `scripts/lumos`，把 `_gradle_has_build` 換成認 `Package.swift` 來模擬 spec 的做法。回傳是 `[]` 加上「測試 testConnection 同時在表內的模組(Packages/Pay)與沒列進表的地方(平台根;檔 App/Settings.swift)…請把後者的模組列進表,或把其中一支改名」。
- **壞在哪**：使用者沒寫錯任何東西，高風險推送卻被擋。`App/` 沒有 `Package.swift`，訊息建議的「列進表」做不到，只能改正式碼的函式名。
- **變體**：同名的一般函式在另一個表內套件（`Packages/Ui/Sources`）時，Ui 的指令也會被跑。它篩到 0 支，取最差後整支判證不出。殺傷力驗證則回同名錯誤。
- **為什麼 Android 沒有這個問題**：Kotlin 那條要求 `@Test` 註記。spec 沿用 Android 的形狀時沒處理這個差異，預期值表和實務隱患都沒提。

引句:「依模組選指令的共用查法對 Swift 平台用 `Package.swift` 認模組」
file: `scripts/lumos:6934`
file: `scripts/lumos:7953`

severity: major
blocking: 是，照做會在常見的命名下擋住推送。實作者需要決定認模組時只算測試目標裡的檔（例如套件的 `Tests/`、名字以 `Tests` 結尾的目錄），或 XCTest 宣告需在 `XCTestCase` 脈絡，再補一列預期值。

**2. 表的鍵指到被略過的資料夾時，設定檢查會放行，但永遠對不到。**

- **輸入**：使用者把自己的本地套件放在 `SourcePackages/Pay/`（或任何層級名叫 `Carthage` 的資料夾），表寫 `"SourcePackages/Pay"`。
- **走到哪**：鍵檢查只看 `Package.swift` 在不在，所以通過、不報錯。走檔按資料夾名在任何深度剪掉，索引是空的。查法回 `run_cmd`，測試名只在原始碼文字裡找得到，判成「偽證據」。
- **壞在哪**：訊息說測試不是真的測試方法，沒有任何一句指向「這個資料夾被略過」。

引句:「略過的資料夾寫在 `swift-xctest` 的格式定義裡(選填格),`_walk_test_files` 在共用名單之外再加這一份」

severity: minor
blocking: 否，只影響自己把套件放在這兩個名字底下的少數專案。可以讓鍵檢查直接點名。

**3. 「測試存不存在」的幾條路對略過資料夾的判法不一致。**

- **輸入**：`Carthage/Checkouts/Dep/Tests/D.swift` 有提交進版控，筆記或表態寫 `test:testDep`。
- **走到哪**：合約測試閘經 `discover_test_methods` 判「偽」。表態閘和筆記測試綁定走 `_test_in_tree`，它用 `git grep` 掃提交樹，只排除 `docs/` 和 `governance/`，回 `found`。
- **壞在哪**：相依套件的測試在表態閘仍然能當證據。spec 的相容段只講了合約那一路。

引句:「那些是相依套件的測試,不該守自己的合約。」
file: `scripts/lumos:100032`

severity: minor
blocking: 否，只在相依套件原始碼有提交時發生。把這個不一致寫進相容段，或讓 `_test_in_tree` 一併排除即可。

**4. S6 要改的「另外兩處」找不到，而且跟預期值表對不上。**

- **查到的**：`grep "只有 Gradle"` 在 `skills/` 只有 `reference.md:571` 一處，而且它就在〈多模組專案依模組選測試指令〉那一節裡面。另一處同義句在 `Systems/test-profile-multiplatform.md:143`，那篇已另外列名。
- **矛盾**：預期值表寫的是「說明文件那一節與兩篇主說明」三處，沒有「其他兩處」。
- **壞在哪**：S6 是人工核對，核對人不知道要打開哪兩處。`reference.md:708` 那段講 Gradle 多模組的引言沒有「只有 Gradle」字樣，容易漏改。

引句:「與講「只有 Gradle 能寫表」的其他兩處」

severity: minor
blocking: 否，只是文件清單不清楚，改成列出確切位置即可。

**5. ⚠ 一部分帶參數的 Swift Testing 寫法根本綁不上，改篩選字串解不到。**

- **輸入**：`@Test(arguments: [(1,2)]) func arg(n: Int)`、`@Test(arguments: zip([1],[2])) func z(…)`、`@Test @MainActor func m()`。
- **實跑**：三個的 `SWIFT_TEST_RE.findall` 都回 `[]`。原因是括號內不容許巢狀括號，`func` 前面的修飾詞清單也沒收 `@MainActor`。
- **壞在哪**：這些名字不在索引裡，查法回 `run_cmd`，合約閘判「偽證據」。範圍 4 與 S8 只驗篩選字串，讀者會以為帶參數的測試已經支援。
- **性質**：這是既有限制，不是本設計引入的。

引句:「初始化印給 Swift 純套件的替代指令,篩選改成帶參數的測試也跑得到的寫法。」
file: `scripts/lumos:6934`

severity: minor
blocking: 否，是既有的掃描限制。寫進〈不做〉就好。

**其他查過、沒有發現的部分**

- **同一根有 Kotlin 與 Swift 時的快取**：索引的鍵帶平台名，資料夾快取照 spec 加檔名一格，兩邊不會互相拿錯。
- **巢狀套件與平台根的 `Package.swift`**：`_gradle_module_of` 由內往外找、不含根，符合預期值表。
- **`_gradle_has_build` 不動**：測試裡確實有三處單參數替身，spec 的理由成立。
- **篩選正規式**：`[./]{method}(\(|$)` 用 Python 比過預期值表的名稱形狀，結果符合。我沒有另外跑 `swift test`。
- **筆記、白話、名詞、需求原話、回退**：已讀，無 finding。
- **固定席節點**：`Systems/test-profile-multiplatform` 的 KEY 與 `Systems/gradle模組認法` 宣告的 Gradle 認法不受影響，因為 Gradle 路徑走預設參數。前者「只有 Gradle 能寫表」那句會過時，已列在 S6。

**實務隱患**

- **併發**：無。沒有新的共用寫入。
- **效能**：無。只有寫了表的平台多查檔案系統，略過下載資料夾只會讓走訪變少。
- **資源**：無。不新增程序或暫存。
- **回滾**：無。沒有資料格式變動，spec 寫的退版行為跟現行程式一致。
- **相容**：見第 1、2、3 條。

最嚴重等級 major，blocking 1 條（第 1 條）。我自己那層臨時目錄已刪，repo 沒有改動。
