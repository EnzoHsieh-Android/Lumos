severity: major

## F1 只改額外判法,`RunTests.swift` 這類正式碼仍會被當測試略過
severity: major
blocking: 是(照字面實作,S3 與預期值表過不了,正式碼沒人看)
引句:「`Sources/Shop/Latest.swift`、`Sources/ABTest/Variant.swift`、`Sources/CI/RunTests.swift`,都沒有匯入測試框架」

- **走到哪**:`_choice_is_test` 先呼叫 `_nodehome_is_test`,回真就直接回真,輪不到語言表的 `test_extra`。
  - file: `scripts/lumos:104575`
- **實跑**(載入模組呼叫,不帶 extra):
  - `Sources/CI/RunTests.swift` → 判成測試。`.swift` 的駝峰後綴是 `Tests`。
  - `Sources/Shop/Price_test.swift` → 判成測試。
  - `Sources/Feature/Test/X.swift`、`Sources/test/X.swift`、`Sources/Shop/Spec/X.swift`、`Sources/Specs/X.swift` → 全判成測試。
  - `ABTest/Variant.swift`、`Latest.swift` → 正式碼,這兩個沒問題。
  - file: `scripts/lumos:90850-90876`
- **壞在哪**:
  - 預期值表要求 `RunTests.swift`「照挑」,只換 `_cs_choice_test_name` 做不到。
  - 單數 `Test/` 資料夾、`*Tests.swift` 檔名仍只看路徑,跟〈做法〉寫的「其他的看內容」相反。
  - r1 那條「單數與檔名判法誤中正式碼」只修掉一部分。
- **建議**:二選一,寫清楚。
  - Swift 列的測試判法整支取代 `_choice_is_test` 的前段(語言表加欄位),並說明 `Spec/`、`test/`、`_test.swift` 要不要保留舊規則。
  - 或承認這幾種照舊當測試,改掉預期值表的 `RunTests.swift` 與〈做法〉那句。
  - 同一個判法也用在「守的測試」那一側(`scripts/lumos:107263`),要一起講。

## F2 「看內容」沒講內容從哪來,現有的額外判法只拿得到路徑
severity: minor
blocking: 否(實作者能自己改出來,屬設計沒寫完)
引句:「測試檔的額外判法不直接用 `_cs_choice_test_name`:它把單數 `Test` 結尾的資料夾與檔名都當測試」

- `test_extra` 的簽章是 `extra(rel)`,只有路徑。
- 列選擇點那一側,判測試發生在讀檔之前。
  - file: `scripts/lumos:104888`(讀檔 `_kt_sit_read_many` 在其後)
- 算守的測試雜湊那一側只有檔名清單,沒有內容。
  - file: `scripts/lumos:107263-107268`
- **情境**:`Checks/PriceTest.swift` 有 `import XCTest`。列選擇點那側若改成讀內容判定、守的測試那側仍只看路徑,改這支測試的斷言就不會反映在守的測試雜湊上。
- **建議**:寫明兩處都要讀被看版本的內容,或新增一個收「路徑加內容」的語言表欄位。超過讀檔上限、讀不到內容時算哪一邊也要講。

## F3 匯入怎麼認沒指定,直接比原文會把註解與字串裡的 import 算進去
severity: minor
blocking: 否(只在少見的正式碼上少挑)
引句:「其他的看內容,有匯入 XCTest 或 Testing 才算測試。」

- 庫裡已有 `SWIFT_TEST_IMPORT_RE`,計劃沒提。
  - file: `scripts/lumos:7852`
- **實跑**:
  - 拿原文比,`/* … import XCTest … */` 與多行字串裡的 `import Testing` 都命中。產生測試樣板的正式碼會整支被略過。
  - 先用 Kotlin 那支剝註解與字串再比,兩者都不命中。
  - `#if` 區塊裡縮排的匯入認得到。
  - `@testable import Shop` 不算,正確。
- **建議**:寫明「剝掉註解與字串後用 `SWIFT_TEST_IMPORT_RE` 認」,預期值表補一列註解裡的 import 要照挑。

## 其他鏡頭項目(沒有要報的)

- **②條件規則**:用 ast-grep 實跑「前一個兄弟節點是 `if`、`guard`、逗號」。
  - `else if`、跨行 `guard`、`if let …, u.ok` 都認得。
  - `if /* c */ flag` 與 `if a, // c` 換行接 `b` 認不到,只是少挑。
  - `while`、括號包住的條件不挑,與壞法表一致。
- **③編不過樣式**:路徑含空白、中文、`fatal error`、`MyPackage.swift` 照描述沒看到會判錯的情境。這點是讀 `_XCT_COMPILE_RE` 得出的,新的合併樣式還不存在,沒實跑。
- **④留行與上限**:`_kill_cap` 在中段最多留 20 行,判定只需要命中一行;`FAILED` 那行由轉接指令最後印出,落在尾段。沒問題。

## 附掛節點

- **`Systems/xcodebuild-test轉接指令`**:多印 `FAILED` 行與讀一個環境變數,只在紅燈或變數有設時改變行為,不影響既有的離開碼約定。
- **`Systems/swift規則包`**:職責擴到選擇點,計劃有寫翻案與擴範圍,不破壞。另外 F1、F3 的 Swift 測試判法要寫進這裡或 guard-kill 的家。
- **`Systems/pitfalls-lint-adapter`**:只沿用逾時收子孫的既有做法,不改它的行為,不影響。

最嚴重等級 major,blocking 1 條(F1)。
