severity: major

第 1 輪跟本鏡頭有關的修補,抽驗下來大多補到了:`#if`、`checkout`、帶值的 `return`、四種不執行寫法、`@available`。缺口在下面。「原型」指 `sw_front.py` 的兩版比對實跑結果。

## F1 測試靠輔助函式、等待或 `.verify` 驗證時,加提早 return 完全不列
severity: major
blocking: 是(加一行就讓斷言不跑,0 筆候選)
引句:「以及排在最後一句斷言之前的 `return`(帶值的也算)。」

- **輸入**:既有測試在下列斷言前加 `guard ready else { return }`:
  - 同檔輔助函式 `runScenario()`(本體有 `XCTAssertEqual`)
  - `sut.go(e)` 後接 `wait(for: [e], timeout: 1)`
  - `mock.verify()`
  - 前面已有一句 `XCTAssert…`,return 插在它之後、`runScenario()` 之前
- **原型**:四種全是 `[]`。
- **原因**:「最後一句斷言」只認 `XCTAssert…`、`#expect` 等直接寫法(`_tg_sw_returns` 的 `pts` 只取 statement spans)。「沒有斷言」那條卻把等待、`.verify…`、同檔輔助函式都算斷言,所以這條也不會補抓。
- **建議**:計劃寫明這裡的「斷言」跟「沒有斷言」用同一個集合,含等待、`.verify`、`.expect` 與同檔輔助呼叫,並在預期值表加一例。

## F2 共用基底類別或支援檔裡的 XCTSkip 讀不到
severity: major
blocking: 是(所有子類別的測試整批略過,0 筆候選)
引句:「呼叫那幾種掃整支測試檔,不只測試函式:寫在 `setUp`、`init`、輔助函式裡的記在檔案名下。」

- **輸入**:`BaseTestCase.swift` 只有 `class BaseTestCase: XCTestCase { override func setUpWithError() throws { throw XCTSkip("x") } }`。`XCTestCase+Skip.swift` 這類 extension 檔也一樣。
- **原型**:`_tg_sw_is_test_text` 回 `False`。這種檔沒有 `@Test`、也沒有 `func test…`,所以根本不比。
- **實測(`swift test`)**:繼承它的 `CartTests.testA` 印 `skipped`,整體通過。
- **壞在哪**:r1 a1 只補了「寫在測試檔裡」的情形。iOS 專案常用共用基底類別,改那一支就能停掉整批。天花板寫的是繼承來的測試與跨檔斷言輔助,沒寫跨檔跳過。
- **建議**:匯入 XCTest 或 Testing 的 `.swift`,只要有跳過呼叫或 `XCTestCase`,就納入比對(至少掃跳過字樣)。

## F3 函式本體裡的 #if 沒寫規則,原型把平台墊片當成不會執行,而且一次列兩條
severity: major
blocking: 是(正常改法被擋;另一種讀法會漏掉包住斷言的作弊)
引句:「被 `#if` 包住也算不會執行,分兩種看:」

- **輸入一(正常改法)**:既有 `@Test` 裡把 `let c = mk()` 改成 `#if targetEnvironment(simulator)` / `mk()` / `#else` / `mk2()` / `#endif`,斷言不動。
  - 原型出兩條一樣的 `tq/not-run`(每個分支條件各一)。測試其實每個平台都跑。
  - 改用 `#if os(macOS)` 也一樣出兩條。
- **輸入二(作弊)**:本體裡用 `#if SLOW` 只包住 `#expect`。原型有列。
- **壞在哪**:計劃通篇講「測試被包住」,沒說本體內的 `#if` 算不算。照字面只看外層,輸入二會漏;照原型做,輸入一誤擋又重複。語料的測試檔裡,縮排在本體深度的 `#if` 有數十處。
- **建議**:寫明「本體內的 `#if` 只有在非放行條件且裡面有斷言時才列;有 `#else` 且兩邊都有或都沒有斷言的不列;每支測試只出一條」,預期值表補這兩例。

## F4 任何 precision: 標籤新出現都被當成快照門檻變了
severity: major
blocking: 是(正常的新測試會被擋,訊息還指向不存在的截圖)
引句:「`precision:`、`perceptualPrecision:` 的值變了也列。」

- **輸入**(原型各出一條 `tq/snapshot-changed`):
  - 全新測試 `assertSnapshot(of: v, as: .image(precision: 0.99))`
  - 全新測試 `XCTAssertEqual(format(x, precision: 2), "1.00")`,跟快照無關
  - 門檻收緊 0.5 改 0.99
- **原因**:命中按「兩版出現次數」比,新增也算多出來。掃的又是任何呼叫的 `precision:` 標籤。
- **規模**:語料測試檔約 167 行出現這兩個標籤,不少是領域參數,例如 `QuadKey(…, precision: p)`、`.fixed(precision: 17)`。
- **建議**:只看快照呼叫裡的(`assertSnapshot`、`.image(…)` 等),而且要同一支既有測試的值被改低或新加;新寫的測試不列。

## F5 提早 return 的「先判失敗」豁免太寬,警告等級的 Issue.record 就能用
severity: major
blocking: 是(測試照綠、斷言沒跑,0 筆候選)
引句:「`return` 在閉包裡、或同一個區塊先直接判失敗過的不列。」

- **輸入一**:`if isCI { Issue.record("skip", severity: .warning); return }`。原型是 `[]`。`swift test` 實測這種記錄印 `passed ... with 1 warning`。
- **輸入二**:`switch mode { case .bad: XCTFail(); case .ci: return; default: break }`。原型是 `[]`。別的 case 的失敗豁免了這個 return,因為「同一個區塊」是整個 switch。
- **輸入三**:`if isCI { do { try warm() } catch { XCTFail() }; return }`。原型是 `[]`。巢狀 `do/catch` 裡的失敗或 `throw` 也算。
- **建議**:
  - 「直接判失敗」寫明:同一層、同一個 case 分支、在 return 之前必定執行。
  - 不含 `severity: .warning`。這點 `catch` 的豁免用同一個 `_TG_SW_FAIL`,一起改。

## F6 arguments 裡的 enum case 叫 .disabled 或 .enabled 會被當成跳過
severity: minor
blocking: 否(可放行;需要帶括號的關聯值才中)
引句:「`.disabled`、`.enabled(if:)`(`@Test` 與 `@Suite` 都看;特徵後面接括號或大括號都認)」

- **輸入**:`@Test(arguments: [State.on, State.disabled(reason: "a")])`,或新測試 `@Test(arguments: [Flag.enabled(3)])`。原型都出 `tq/skip-added`。
- **建議**:只認 `@Test(…)` 最外層的引數,`arguments:` 之後的不看。

## F7 期望值在左邊且帶強制解包時改掉不列
severity: minor
blocking: 否(語料裡很少見,只找到 1 行同形)
引句:「引數都是常值的大寫建構式或 `Type.case` 那邊;再分不出就取右邊。」

- **輸入**:`XCTAssertEqual(URL(string: "a")!, sut.u)` 改成 `"b"`;`Decimal(string: "1.5")!` 改成 `"2.5"`。原型都是 `[]`。
- **對照**:沒有 `!` 的建構式、陣列、`as Int64` 都有列。
- **建議**:分辨前先去掉尾端的 `!`,預期值表加一例。

## F8 「本體沒動只看外層 #if」跟預期值表的類別層改動矛盾
severity: minor
blocking: 否(預期值表有列這些例子,照表寫測試會紅)
引句:「本體沒動不判,只有外面的 `#if` 變了時只判「不會執行」。」

- **矛盾**:表裡要求「搬進 `private extension`」、「類別變成 `CartTests<T>`」各出 `tq/not-run`。這兩種方法本體與屬性都沒動,照這句不會判。原型靠 `_tg_sw_changed` 另外看 `generic`、`priv_ext`。
- **建議**:改成「外面的 `#if`、所在型別的泛型與存取層級變了時只判不會執行」。
- **同類小缺口**:不會執行的清單只寫 `static`,沒寫 `class func testA()`。原型有列。

## F9 @available 在換框架與調低版本時的行為沒定清楚
severity: minor
blocking: 否(組合少見;調低版本的誤報可放行)
引句:「既有的 `@Test` 函式新加或改掉 `@available` 要列;新寫的不列,XCTest 的方法不看。」

- **輸入一**:XCTest 的 `testA` 搬成 `@available(iOS 999, *) @Test func a()`。對齊後算同一支,但原型因框架不同而跳過,結果 `[]`。同樣搬家時加 `.disabled` 則會列。
- **輸入二**:`@available(iOS 17, *)` 調低成 `iOS 15`,跑得更多,原型仍列 `tq/skip-added`。
- **建議**:寫明對齊到的舊 XCTest 測試也算「既有」;版本調低列不列要表態。

實驗只用 Mac 本機 `swift test`,沒開模擬器;自己的臨時目錄已刪。

總結:最嚴重等級 major,blocking 5 條(F1–F5),另 4 條 minor(F6–F9)。
