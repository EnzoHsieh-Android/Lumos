severity: major

上一輪整合席四條的修補:Jest/syrupy 小寫快照、測試計劃檔指紋、放行小結與錯誤行的語言字樣、新增與改名的測試計劃檔,文字上都補到了。以下是還沒補齊的部分和新問題。

## F1 寫在共用基底類別或另一支輔助檔的跳過,整支檔不會被比
severity: major
blocking: 是(照字面做,整批測試被關掉也是 0 條候選)
引句:「呼叫那幾種掃整支測試檔,不只測試函式:寫在 `setUp`、`init`、輔助函式裡的記在檔案名下。」

- **原因**:「測試檔」要有 `@Test` 或 `func test…()`。只放 `setUp` 或輔助函式的檔兩樣都沒有,不算測試檔,掃整支檔這條碰不到它。
- **實跑原型**:下面三種的 `_tg_sw_is_test_text` 都回 `False`。
  - `Support/BaseTestCase.swift`:`class BaseTestCase: XCTestCase { override func setUpWithError() throws { throw XCTSkip() } }`
  - `CartTests+Setup.swift`:`extension CartTests { override func setUpWithError() … throw XCTSkip() }`
  - `TestHelpers.swift`:`func skipOnCI() throws { throw XCTSkip() }`
- **真實形狀**:語料 `firefox-ios-tests/Tests/XCUITests/BaseTestCase.swift` 的 `setUp` 裡就有 `throw XCTSkip`。同資料夾有 59 個類別直接繼承 `BaseTestCase`。在那支檔多加一句無條件的 `throw XCTSkip()`,UI 測試整批略過,推送不擋。
- **其他影響**:
  - 誠實層只會提醒這支檔沒比過,不擋。
  - Kotlin 對測試路徑下的任何檔都比,所以抓得到這種寫法,Swift 比它弱。
  - 天花板清單只寫繼承來的測試與跨檔斷言輔助,沒講跨檔的跳過。
  - 上一輪的 a1 修補只補到「同一支檔裡剛好也有測試」的情形。
- **建議**:
  - 路徑像測試(`_cs_choice_test_name`)而且匯入 XCTest 或 Testing 的 `.swift`,即使沒有測試函式也要比跳過那幾種。
  - S5 與預期值表補「基底類別檔的 `setUp` 加 `XCTSkip`」一列。現在的 `t_tq_guard_sw_skip` 全部寫在同一支有測試的檔裡,漏掉這件事的實作照樣全綠。

## F2 ReferenceImages 這一半仍會改到非 Swift 專案的結果
severity: minor
blocking: 否(要剛好有同名資料夾,而且可放行)
引句:「`__Snapshots__`、`ReferenceImages`(含 `ReferenceImages_64` 這種帶尾碼的)底下的基準檔被改或被刪,圖片與文字都算」

- **現況**:我實跑現有的 `_tg_kind`,`Assets/ReferenceImages/marker.png`、`data/ReferenceImages/labels.csv`、`Sources/ReferenceImages/Store.swift` 都回 `None`。
- **壞在哪**:照計劃字面做,這幾支(例如 Unity C# 專案的辨識圖資料夾)改了都會列 `tq/snapshot-changed` 並擋下,訊息還帶 Swift 字樣。
- **尾碼沒講清楚**:「帶尾碼」沒限定是 `_數字`。實作成字首比對的話,`ReferenceImagesTests/FooTests.swift` 會被當成快照,不再逐測試比。
- **建議**:
  - 尾碼限 `_32`、`_64` 這類。
  - `.swift` 不歸快照類。
  - `ReferenceImages` 只收圖片副檔名,或要求上層路徑像測試。
  - S7 補一列非測試路徑的反例。

## F3 幾個改動沒有測試守,改錯也全綠
severity: minor
blocking: 否(只影響訊息與少數新增檔)
引句:「`tq/data-row-removed` 的共用說明現在寫死 `[InlineData]`,把那串搬到 C# 的 `why`。」

- **C# 資料列說明**:只從共用說明刪掉、忘了加進 `_TG_CS_WHY`,C# 使用者就看不到屬性名。S12 只斷言共用說明不含 `InlineData`,現有 C# 測試也沒比這段訊息。建議加一句「C# 的資料列訊息仍含 `InlineData`」。
- **放行小結與判讀沒做完那一行**:`_cl_say_lint_ok` 和錯誤行漏改成含 Swift,S3、S12 都不會紅。
- **新增文字快照**:S7 只測新增 `.png`。把「新增不列」只做在圖片上的實作照樣全綠,建議補新增 `new.1.txt`。

## F4 三篇落點筆記與相關 Issue 有幾句會過期,計劃沒點名
severity: minor
blocking: 否(文件同步)
引句:「一起改:`test-guard` 的指令說明、指令手冊 `skills/lumos-project-notes/commands/06-代碼審與推送.md`、測試品質標準」

- **`Systems/test-quality-cli`**:有一條 WHY 寫抓不到清單逐句標「Kotlin/Java:、C#:、共通:」,加了「Swift:」就不對了。
- **`Systems/pitfalls-lint-adapter`**:講 C# 沒比過的那條 PITFALL,逐字引了舊的誠實層句子「作弊比對只看 Kotlin/Java 與有測試屬性的 C# 測試檔,沒比過它們」。
- **`Systems/test-guard`**:負責範圍寫「Kotlin/Java 與 C# 各一套」,檔案分類也沒有 Swift 與測試計劃檔。
- **`Issues/停用的Swift測試會被當成跑過`**:它的回頭條件是「第 3 層計劃動工時一起處理;還沒動工就單獨修」。本計劃動工了但明講不處理,這句到期時會讀成「已經有人接手」。要改寫成指向第二塊的獨立條件。
- **建議**:把這四處列進〈訊息與文件〉。

總結:最嚴重等級 major,blocking 1 條(F1)。
