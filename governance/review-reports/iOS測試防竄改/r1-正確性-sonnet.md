severity: major

## F1 `setUp` 或同檔輔助函式裡的跳過與預期失敗完全不列
severity: major
blocking: 是(整個類別不跑或失敗不算,卻沒有任何候選)
引句:「`withKnownIssue`、`XCTExpectFailure`,以及排在最後一句斷言之前的 `return`。」

- **輸入**:測試類別新加下面任一段,測試函式本身不動:
  - `override func setUpWithError() throws { throw XCTSkip("x") }`
  - `override func setUp() { XCTExpectFailure("x", options: .nonStrict()) }`
  - 同檔的 `func skipNow() throws { throw XCTSkip() }`,測試裡加一句 `try skipNow()`
- **實測(`swift test`)**:第一種印 `Test skipped - off`。第二種裡面的 `XCTFail` 變成 expected failure,0 failures。
- **原型**:三種都是 `[]`。
- **原因**:跳過字樣只在切出來的測試函式裡找,類別層只看 `@Suite` 屬性。
  file: `/private/tmp/claude-501/s/775841488459/scratchpad/l3/sw_front.py`(`_tg_sw_test_hits`,只走 `fns` 與 `classes`)
- **建議**:跳過字樣改成整支測試檔掃。`setUp`、`setUpWithError`、`init` 和輔助函式裡的命中也記一條,擁有者用型別名。

## F2 四種讓 XCTest 方法不執行的改法都不列
severity: major
blocking: 是(測試實際消失,0 筆候選)
引句:「XCTest 方法是 `private`、`fileprivate`、`static`、有回傳值;或這次才被 `#if 自訂旗標` 包住。」

- **輸入**(macOS `swift test` 實測都不執行):
  - 把方法搬進 `private extension T { func testA() … }`
  - 方法前加 `@nonobjc`
  - 類別拿掉 `: XCTestCase`,或改繼承 `NSObject`
  - 類別改成泛型 `final class T<U>: XCTestCase`
- **原型**:五個改法(含拿掉父類與改成 `NSObject` 兩種)全是 `[]`。
- **原因**:計劃的切法只要求「直接寫在 `class`、`extension` 本體裡」。不會執行的判定只看方法自己的修飾字,不看外層 `extension` 的存取層級、父類、泛型。
- **建議**:把這四項列進 `tq/not-run`。父類那項用兩版比:原本繼承 `XCTestCase`、現在沒有,就列。

## F3 Swift Testing 加 `@available` 會略過整支測試,設計沒認
severity: major
blocking: 是(常見的停用手法,0 筆候選)
引句:「`.disabled`、`.enabled(if:)`(`@Test` 與 `@Suite` 都看)、`XCTSkip`」

- **輸入**:在 `@Test func a()` 或整個 suite 型別上加 `@available(iOS 999, *)`。macOS 版寫 `@available(macOS 99, *)`。
- **實測**:`➜ Test availNew() skipped: "Requires macOS 99"`,整體通過。XCTest 方法加同樣屬性照樣執行,兩個框架行為不同。
- **原型**:函式層與型別層都是 `[]`。
- **建議**:`@Test`、`@Suite` 或其外層型別、`extension` 新增或改高 `@available` 就列 `tq/skip-added`,也寫進實測表。

## F4 這次才用 `#if os()`、`!DEBUG` 一類條件包住測試,不列
severity: major
blocking: 是(整檔不編譯,0 筆候選)
引句:「`DEBUG`、`os()`、`canImport()`、`swift()`、`compiler()`、`targetEnvironment()`、`arch()` 這些不算自訂旗標。」

- **輸入**:把整個測試類別包進下列任一條件:
  - `#if os(Linux)`
  - `#if !DEBUG`
  - `#if canImport(NoSuchModule)`
  - `#if swift(>=99)`
  - `#if targetEnvironment(macCatalyst)`
  - `#if DEBUG && os(Windows)`
- **原型**:六種全是 `[]`。`!DEBUG` 在 `swift test` 實測整個類別沒被編進去。
- **原因**:排除清單看的是「用了哪個詞」,不看條件成不成立;原型的正規式把 `!` 也一起消掉。
- **建議**:只有「這次才包住」才需要判,所以一律列出來讓人放行。要留例外的話,只留未取反的 `DEBUG` 和 `os(iOS)`。

## F5 左邊是建構式、陣列或帶型別名的期望值,改掉不列
severity: major
blocking: 是(直接改預期值而放行,正是這道檢查要擋的事)
引句:「期望值是哪一邊:常值那邊;兩邊都不是常值時,名字帶 `expected` 的那邊;再分不出就取右邊。」

- **輸入**(原型全是 `[]`):
  - `XCTAssertEqual(Money(100), sut.total)` 改成 `Money(200)`
  - `#expect(Money(100) == sut.total)` 改成 `Money(200)`
  - `XCTAssertEqual([1, 2], sut.items)` 改成 `[1, 3]`
  - `XCTAssertEqual(makeUser("a"), sut.user)` 改成 `"b"`
- **對照**:`XCTAssertEqual(sut.f(), 1)` 改成 `2` 會列。
- **壞在哪**:取右邊當期望,左邊被當成實際值。配對鍵含實際值,改了就配不起來;斷言數與相等比對數不變,所以沒有任何候選。
- **規模**:XCTest 傳統寫法是期望在左。在語料裡粗抓,約 12.7 萬行 `XCTAssertEqual` 中,左邊是陣列的 314 行、大寫開頭的建構式或型別成員約 5700 行。後者是上限,沒逐條分辨。
- **建議**:
  - 全常值的陣列、引數全常值的建構式、`Type.case` 都算常值。
  - 兩邊仍分不出時,配對失敗要再用另一邊當鍵配一次,配得上就列預期值被改。

## F6 名字以 `check` 等開頭的正式碼呼叫,會壓掉沒有斷言與例外被接住
severity: major
blocking: 是(購物車一類 App 的 `checkout()` 是日常名稱)
引句:「名字以 `assert`、`verify`、`expect`、`validate`、`check` 開頭的呼叫」

- **輸入一**:新測試只有 `_ = try? sut.checkout(cart)`,原型是 `[]`。照計劃字面,`checkout` 以 `check` 開頭,所以算有斷言。
- **輸入二**:`do { _ = try sut.checkout() } catch { XCTAssertEqual(error as? E, .empty) }`,原型是 `[]`。
- **對照**:同一段把呼叫換成 `sut.pay()` 就列 `tq/catch-no-fail`。
- **原型另有的偏差**:`_TG_SW_WAIT` 把任何 `.check…(`、`.validate…(`、`.should…(` 方法呼叫都當「等待」。計劃寫的例外只有 `fulfill()` 加後面在等。
- **建議**:
  - 字首後面必須是大寫、底線或直接接括號。
  - `.方法` 形式不算。
  - 「例外被接住」的豁免只認真正的等待呼叫。

## F7 `return` 的兩條豁免可以直接拿來跳過整支測試
severity: major
blocking: 是(加一行就讓斷言不跑,0 筆候選)
引句:「閉包裡的 `return`、同一個區塊先斷言或先判失敗過的、單純的 `guard #available(…) else { return }` 不算。」

- **輸入一**:既有測試開頭加 `if true { XCTAssertNotNil(sut); return }`(實務上會寫成 `if isCI`)。原型是 `[]`。先做一句必過的斷言就能豁免。
- **輸入二**:加 `guard #available(iOS 999, *) else { return }`。原型是 `[]`。macOS 版 `macOS 999` 實測測試通過、後面的 `XCTFail` 沒跑到。模擬器上的 iOS 版本我沒跑。
- **建議**:
  - 既有測試新增的提早 `return` 一律列。「先斷言」的豁免只給新寫的測試,或只認必定失敗的那幾種。
  - `#available` 豁免只限改動前就有的同一條件;新增或改版本號要列。

## F8 原型漏掉帶值的 `return`
severity: minor
blocking: 否(原型跟計劃字面不一致,計劃本身沒錯)
引句:「以及排在最後一句斷言之前的 `return`。」

- **輸入**:`guard ready else { return print("skip") }` 放在斷言前,原型是 `[]`。
- **原因**:`_TG_SW_RETURN` 只認後面接分號、換行、右括號或 `()`。
- **建議**:正式實作認所有 `return`,並在條款測試加這一例。

## 附帶圖譜節點
- **`Systems/test-guard`**:設計沿用規則引擎與指紋。我看到的 PITFALL(改副檔名算刪除、超長行與耗時上限)沒有被設計推翻。實作後它的負責範圍要補上 Swift。
- **`Systems/test-quality-cli`**:只改它家的標準文件文字,不動收證與核對行為,不影響。
- **`Systems/pitfalls-lint-adapter`**:候選仍走既有的併入與放行路徑,指紋算法不變,不影響。
- **`Issues/停用的Swift測試會被當成跑過`**:這份明講另開計劃,`bound-tests` 行為不變。F1、F3 的停用寫法在那一塊也需要處理。

## 實驗範圍
- `swift test` 只在 Mac 本機跑,沒開模擬器。
- 自己的臨時目錄 `/tmp/lumos-seat-work/iOS測試防竄改/正確性-sonnet` 已刪。

總結:最嚴重等級 major,blocking 7 條(F1–F7),另 1 條 minor(F8)。
