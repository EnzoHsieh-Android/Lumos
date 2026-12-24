severity: major

1. **按資料夾名整個略過,會把專案自己的測試一起丟掉,還能造成假綠**

severity: major
blocking: 是。照 spec 實作,走訪的行為就是錯的,而且錯的方向是安靜判綠。

引句:「Swift 平台走訪測試檔時略過 `SourcePackages` 與 `Carthage`(下載回來的相依套件)。」

- **輸入**:專案自己有 `Tests/ToolTests/Carthage/InteractorTests.swift`。管理相依套件的工具、整合層這類專案,會用 `Carthage` 當功能資料夾名。
- **走到哪**:`_walk_test_files`(file: `scripts/lumos:7953`)依 spec 在任何深度按名字剪掉 `Carthage`。目前的走訪找得到這支檔,我用小腳本確認過。
- **壞在哪(一)**:這支檔裡的綁定測試被判成不是真的測試,推送被擋,而使用者沒寫錯任何東西。
- **壞在哪(二)**:另一個套件剛好有同名測試(Swift 的 `testDecoding` 這類名字很常見)時,索引裡只剩那一邊。`_module_cmd_items` 不會報「一半表內一半表外」,只跑那個套件的指令,判綠,但綁的那支根本沒跑。
- **順帶**:表的鍵指到名叫 `Carthage` 的自家套件時,檢查鍵那一關會過,裡面的測試卻永遠進不了索引。
- **修法**:只剪下載的那一層,即 `Carthage/Checkouts` 與 `SourcePackages/checkouts`。spec 自己引的 Carthage 說明寫的也是 `Carthage/Checkouts`。
- **預期值表缺反例**:沒有「自己的 `Carthage/` 資料夾照舊找得到」這一列。

2. **下載資料夾換個名字,原本要修的問題照舊發生**

severity: minor
blocking: 否。結果是判不出,不會假綠,改測試名可以繞過。

引句:「套件工具的 `.build` 已經略過;放在專案裡的 `SourcePackages/checkouts/…` 沒有略過」

- **輸入**:`-clonedSourcePackagesDirPath .spm`(fastlane 的 `cloned_source_packages_path` 可以任意取名)。
- **走到哪**:我試跑走訪,`.spm/checkouts/Dep/Tests/D.swift` 會被掃進去,點開頭的資料夾也不略過。
- **壞在哪**:相依套件自帶 `Package.swift`,被當成表外模組。同名測試因此判「一半表內一半表外」,錯誤訊息還叫使用者把相依套件列進表。
- **大小寫**:`sourcepackages` 之類的寫法同樣不會命中。
- **建議**:在〈實務隱患〉寫明只認這兩個預設名,或讓錯誤訊息認得 `checkouts` 並另講一句。

3. **帶參數的 Swift Testing 測試很多認不到,篩選改對了也綁不上**

severity: minor
blocking: 否。這是既有的掃描限制,不是這份 spec 引入的,但 spec 應寫明。

引句:「那條篩選 應 對到無參數與帶參數的 Swift Testing 測試與 XCTest 方法」

- **輸入**:`@Test(arguments: zip([1],[2])) func total(a:b:)`、`@Test("pay (x)") func total()`、`@Test func 支付成功()`、``@Test func `pays total`()``。
- **走到哪**:`SWIFT_TEST_RE`(file: `scripts/lumos:6934`)的 `\([^)]*\)` 遇到巢狀括號就斷掉,首字元又限定英文字母或底線。四種寫法實跑都回空。
- **量測**:四批語料用較寬的樣式數到 27228 支 `@Test`,現行樣式漏掉 5251 支,約 19%。寬樣式是我自己寫的近似值。
- **壞在哪**:S8 與範圍 4 讓人以為帶參數的測試已經支援,實際上很多在綁定那一關就被判不存在。模組索引用同一條樣式,某套件那支認不到時,指令只會照認得到的同名測試走。
- **建議**:在〈不做〉列這條限制,或立一篇 Issue。

4. **略過名單只加在走訪,看提交樹的那條存在性檢查不受影響**

severity: minor
blocking: 否。只有相依套件原始碼進了版控才碰得到。

引句:「綁到 `SourcePackages` 或 `Carthage` 底下測試的合約會被判成不是真的測試」

- **輸入**:`Carthage/Checkouts` 有進版控,筆記或表態綁了裡面的 `testPay`。
- **走到哪**:`_test_in_tree`(file: `scripts/lumos:100060`)用 `git grep` 掃提交樹,只排除 `docs/` 與 `governance/`。
- **壞在哪**:表態閘與筆記綁定檢查判「找得到」,健檢與合約閘判「不是真的測試」,兩邊說法相反。
- **建議**:〈相容〉那句限定成走工作目錄的那幾道,或兩邊用同一份略過名單。

**逐節結果**

| 節 | 結果 |
|---|---|
| 白話、名詞、需求原話 | 已讀,無 finding |
| 實測 | 見第 2 條。新篩選我在 Swift 6.4.4 實跑 `arg`、`test中文`、`testPay`,各只跑 1 支;`test中文Later` 沒被連帶選中 |
| PRIOR-ART、RETIRE-IF | 已讀,無 finding(外部連結沒開) |
| 範圍、做法 | 見第 1、4 條。查詢快取加檔名格、`_gradle_build_dirs_fs` 加選填參數、單參數替身不受影響,與程式現況相符 |
| 不做、回退 | 已讀,無 finding(第 3 條建議在〈不做〉補一項) |
| 驗收條款、預期值表 | 第 1 條缺反例列,第 3 條涉及 S8。S5 要保留的舊測試斷言非 Gradle 訊息含 Gradle 字樣,S1 表格的新訊息仍含,不衝突 |
| 依據來源 | 略過 `Carthage` 的依據只支持 `Carthage/Checkouts`,見第 1 條 |

**實務隱患**
- **併發**:無,快取只活在一次執行裡。
- **效能**:無新增問題。多讀的只是各層一個檔在不在;同名測試跨多個套件會逐套件各跑一次,規則與 Android 相同。
- **資源**:無,沒有新的常駐程序或暫存。
- **回滾**:無,spec〈回退〉已寫明退版後要拿掉表。
- **相容**:見第 1、4 條。

**固定席節點**
- `Systems/test-profile-multiplatform`:會受影響。走訪多了一份依 profile 的略過名單,其他 profile 不變;第 1 條是 Swift 這一列的風險。
- `Systems/gradle模組認法`:我沒打開這篇筆記。從程式看,Gradle 路徑不傳新參數,認法與快取鍵照舊,判不影響;責任欄要照 S6 改。

我的實驗目錄已用指定的那行指令刪掉,repo 沒有改任何檔。載入 `scripts/lumos` 的其中一支腳本沒關位元組快取(那支是直接以模組載入,不在 repo 內建快取檔的副檔名規則裡),`git status` 沒有因此多出項目。

最嚴重等級 major,blocking 1 條(第 1 條)。
