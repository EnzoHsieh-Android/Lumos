severity: major

## F1 測試計劃檔用標籤略過(`skippedTags`、`selectedTags`)完全沒比
severity: major
blocking: 是,加一行就能讓一批測試不跑,照計劃字面做是 0 筆
引句:「照測試目標比:多出來的略過項目、`enabled` 變成 `false`、目標不見、`selectedTests` 從沒有變成有或少了項目」

- **輸入**:在目標底下新增 `"skippedTags" : { "tags" : [ ".slow" ] }`,或新增 `selectedTags`。兩個鍵跟 `skippedTests` 同層,掛在 `testTargets` 的每個項目上。
- **壞在哪**:做法列的比對項目不含這兩個鍵。「認不得的鍵」那句只管 `skippedTests`、`selectedTests` 物件內部,目標層的鍵不在內。天花板清單也沒有交代。
- **查證**:鍵的形狀見 https://github.com/tuist/tuist/issues/14315。官方沒有格式文件;另有回報說部分 Xcode 版本不理會 `skippedTags`,我沒有實測。語料 85 份計劃檔裡沒有出現過這兩個鍵。
- **建議**:
  - `skippedTags.tags` 多一個就列。
  - `selectedTags` 從沒有變成有,或內容有變,就列。
  - 目標層其他認不得、名字帶 `skip` 或 `select` 的鍵,有變也列。
  - S11 與預期值表各補一列。

## F2 只靠等待、`.verify()` 或同檔輔助函式驗證的測試,提早 `return` 抓不到
severity: major
blocking: 是,既有測試加一行 `guard … else { return }` 就整支不驗,沒有任何候選
引句:「以及排在最後一句斷言之前的 `return`(帶值的也算)。」

- **輸入**(原型實跑,四種都是 0 筆):
  - 同檔有 `func run(_ n) { XCTAssertEqual(…) }`,測試由 `run(1); run(2)` 改成 `guard ready else { return }; run(1); run(2)`。
  - 先 `XCTAssertNotNil(sut)`,再加 `if ci { return }`,後面是 `run(2)`。
  - 只有 `wait(for:timeout:)` 的測試,前面加 `return`。
  - 只有 `mock.verify()`,或只有 `await confirmation {…}` 的測試,前面加 `return`。
- **壞在哪**:計劃在「沒有斷言」那條把等待類、點號方法、輔助函式都算斷言,但「最後一句斷言」沒說算不算這些。原型 `_tg_sw_returns` 只取 `XCTAssert…`、`#expect`、字首函式那些敘述。
- **規模**:語料 116898 支測試裡有 3481 支(約 3%)的檢查全靠這三類。
- **建議**:找提早離開時,「斷言位置」跟「有沒有斷言」用同一套定義,也就是敘述、等待類、點號斷言方法、同檔輔助函式呼叫四者的聯集。S5 補一列輔助函式、一列只有等待。

## F3 條件式跳過的條件改成恆真,不會列
severity: major
blocking: 是,測試從「有時跑」變成「永遠不跑」,0 筆
引句:「`.disabled`、`.enabled(if:)`(`@Test` 與 `@Suite` 都看;特徵後面接括號或大括號都認)」

- **輸入**(原型實跑,都是 0 筆):
  - `@Test(.enabled(if: hasNet))` 改成 `.enabled(if: false)`。
  - `.disabled(if: isCI)` 改成 `.disabled("x")`。
  - `@Suite(.enabled(if: c))` 改成 `if: false`。
- **壞在哪**:原型的跳過記號只有固定字樣「跳過」,按擁有者數次數,改條件時次數不變。同一條裡 `XCTSkipIf` 的身分卻帶條件,兩邊不一致。天花板清單也沒有交代。
- **建議**:`.enabled`、`.disabled` 的身分帶上整個特徵原文(去掉說明字串與空白),改條件就列。S5 補這一列。

## F4 拿掉 `XCTestCase` 但類別還掛著協定時,測試不算不見
severity: minor
blocking: 否,這種寫法少見
引句:「那個類別在同一支檔裡看得到而且沒有父類、或只繼承 `NSObject`。」

- **輸入**:`final class T: XCTestCase, @unchecked Sendable` 改成 `final class T: @unchecked Sendable`,或 `: XCTestCase, Fixture` 改成 `: Fixture`。原型實跑 0 筆。
- **壞在哪**:剩下的協定名字被當成父類,但這些測試已經不會執行。S4 寫「拿掉 `XCTestCase` 父類 應 同樣列」,這裡沒做到。
- **建議**:改成看兩版的差異:舊版父型別清單有 `XCTestCase`、新版沒有,而且清單裡沒有其他 `…TestCase`、`…Tests` 名字,就列。或寫進天花板清單。

## F5 測試計劃檔的欄位型別與寫法邊角沒定義
severity: minor
blocking: 否,多半是手改壞檔或少見寫法
引句:「物件裡有認不得的鍵時,那個鍵的內容有變就算一項。」

以下都是合法的 JSON 物件,計劃沒說怎麼辦:
- **型別不對**:`testTargets` 不是陣列、項目沒有 `target`、`skippedTests` 是字串或數字、陣列裡不是字串。照字面做,可能丟例外讓整次比對出錯,也可能把字串逐字元攤平,或靜默當成空的。建議一律列 `tq/unparsable`,不丟例外;`null` 當成沒有。
- **巢狀的未知鍵**:`suites[]`、`xctestClasses[]` 項目裡帶 `name`、`xctestMethods` 以外的鍵時,若只取 `name`,會被攤成「整個類別已略過」,之後多略過什麼都看不到。建議這一層的未知鍵也照「內容有變就算」。
- **括號尾巴**:語料的字串寫法裡,`Class/testX` 與 `Class/testX()` 兩種都有。攤平時要先去掉尾端的 `()`,否則「換寫法不列」做不到。

## F6 「排序後的項目」沒說是哪一批,只跑清單縮小可能放行一次就永久放行
severity: minor
blocking: 否,措辭可補
引句:「指紋含目標、種類與排序後的項目,所以放行過一次之後」

- **壞在哪**:`selectedTests` 少項目時,「多出來的項目」是空的。實作者若拿新增項目算指紋,第一次少一支放行後,再少幾支指紋相同。
- **建議**:寫明各種類放什麼。略過放新增的項目;只跑清單放被拿掉的項目,或放新版整份清單。
- **測試**:S11 補一列「`selectedTests` 再少一支要再列」。

## F7 同鍵的函式很多時,換鍵是平方級(原型)
severity: minor
blocking: 否,只有病態輸入才會慢
引句:「任一版有標籤一樣的同名多載時,那一組兩版都改用帶型別的鍵。」

- **輸入**:同一個類別裡重複 `func testA() {}`。4000 支時 `_tg_sw_align` 花 2.3 秒,16000 支花 40 秒。名字都不同的 16000 支只要 0.02 秒。
- **原因**:`rekey` 的 `while k in out` 每次都從 1 往上找。
- **建議**:每個基底鍵記住下一個序號。S13 的放大清單加「同名函式」。

## F8 資料列有兩種只增不減的改法仍會列(原型)
severity: minor
blocking: 否,只是多一條要人放行
引句:「`arguments:` 的陣列元素、`zip` 的每一欄、範圍的字面,少掉或換掉就列。」

- `0..<3` 改成 `0..<30`,會列「不見的參數 0..<3」。
- `[K.a]` 改成 `K.allCases`,會列「不見的參數 K.a」。
- 另外,`arguments` 裡的列舉值 `.disabled(…)`、`.enabled(…)` 會被當成跳過特徵,新加這兩個值得到兩條 `tq/skip-added`。跳過特徵應只認 `@Test`、`@Suite` 最外層的引數。

## 上一輪修補驗收
- 物件寫法攤平、快照資料夾分大小寫、尾隨大括號特徵、CRLF、`+` 串接、`#if` 退回第一分支、BOM 與目標鍵、`#/` 放大,計劃文字都已補上。
- CRLF 與兩分支大括號的案例用原型重跑,行為符合。
- 測試計劃檔與快照資料夾沒有原型,只能讀文字判斷。

最嚴重等級:major;blocking 3 條(F1、F2、F3)。臨時目錄已清掉。
