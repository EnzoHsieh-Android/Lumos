severity: major

**四問逐答**

1. **分層與依賴方向:大致一致。**
   - 規則引擎仍只透過 `_TG_LANG_OPS` 呼叫語言函式(`scripts/lumos:76407`)。
   - 框架對齊放在「一支檔怎麼比」那層,引擎的改名配對不動(`_tg_renames`,`scripts/lumos:74381`)。
   - 另開「副檔名、內容判法、路徑判法、比法」小表,符合 `_TG_LANG_OPS` 只收引擎直接呼叫那幾格的原則(`scripts/lumos:76401-76406`)。
   - 沒看到跨層直呼。
2. **命名與錯誤處理:兩處小不對齊。** 見 F4、F5。太大、讀不出、超長行、括號配不平沿用既有那幾條(`scripts/lumos:74206-74218`),這部分一致。
3. **第二種做法:有。** 見 F1(測試框架 import 判法),次要的是 F2、F3。快照收法比照 `.verified.`(`scripts/lumos:73327`、`74311`)與資料列走 `extra` 格,都一致。
4. **落點:合理,不必另開。**
   - 三篇跟 `Projects/CSharp測試比對第二版_計劃` 的 `lands_in` 相同。
   - 規則歸 `Systems/test-guard`,標準文件歸 `Systems/test-quality-cli`。
   - `Systems/pitfalls-lint-adapter` 自述不負責作弊比對規則,只該寫閘與誠實層那一側;C# 那次也是這樣寫(該篇已有 lint-new 沒講 C# 沒比過的 PITFALL)。
   - `test-guard` 的 `responsibility` 目前寫 Kotlin/Java 與 C# 兩套,落地時要補 Swift 與測試計劃檔。

## F1 判 Swift 測試檔另立一套 import 判法,沒沿用既有的 SWIFT_TEST_IMPORT_RE
severity: major
blocking: 是(引入第二種做法)
引句:「是不是測試檔:剝掉註解與字串後有 `@Test`;或有 `import XCTest`、`XCTestCase` 字樣而且有 `func test…()`。」

- **既有做法**:
  - `swift-xctest` 那一列認測試檔用 `file_or_path_test: SWIFT_TEST_IMPORT_RE`,也就是 import XCTest 或 Testing,或路徑像測試(file: `scripts/lumos:8101-8106`、`7856-7859`)。
  - 那支樣式已處理 `@preconcurrency`、存取修飾詞、`import class XCTest.XCTestCase`、`TestingSupport` 不算。
  - C# 的前例是比對與存在性檢查共用同一份判法(`_cs_test_attr_pattern()`,file: `scripts/lumos:7749`、`75118`)。`Projects/CSharp測試屬性共用清單_計劃` 寫明各寫一份會分岔。
- **原型**:`_tg_sw_is_test_text` 與 `_tg_sw_parse` 自寫 `\bimport\s+(?:class\s+)?XCTest\b`,認的 import 寫法比既有的少。
- **失敗情境**:`Tests/ShopTests/CartTests+Pay.swift` 只有 `extension CartTests { func testPay() {…} }`,檔內沒有 import,也沒有 `XCTestCase` 字樣。
  - 合約綁定那側照路徑認它是測試檔。
  - 照計劃字面,比對這側不認,刪掉或改弱 `testPay` 不會出候選。
  - 兩邊對同一支檔是不是測試給出相反答案。
- **建議**:
  - 框架 import 的判斷直接用 `SWIFT_TEST_IMPORT_RE`。
  - 要更嚴或更寬(例如不收路徑判法),在計劃裡寫明跟合約綁定那側差在哪、為什麼。

## F2 Swift 剝註解與字串從此有兩套,沒有回頭條件
severity: minor
blocking: 否(minor;計劃已明講是刻意不動)
引句:「選擇點剝 Swift 仍用 Kotlin 那一支,這次不動。」

- **現況**:`_CHOICE_LANGS` 的 Swift 列是 `"strip": "kotlin"`(file: `scripts/lumos:107064`、`107272-107276`)。`swift-xctest` 的測試探索另用 `comment_strip: "c-style"`(file: `scripts/lumos:8102`)。
- **問題**:這次加 `swift=True` 後,同一支 `.swift` 在選擇點與防竄改兩道會剝出不同結果,例如 `#"…"#` 或正規式字面值。
- **建議**:加一行 `REVISIT:`,寫明何時把選擇點那一列換成 `swift`。

## F3 路徑判法沒指名沿用 `_sw_choice_test_name`
severity: minor
blocking: 否(minor;文件精度)
引句:「改成一張小表,每列寫副檔名、內容判法、路徑判法、一支檔怎麼比」

- **現況**:C# 的路徑判法是 `_cs_choice_test_name`,用在太大或讀不出時要不要列,以及誰先讀(file: `scripts/lumos:74229-74233`、`74174`)。
- **Swift 已有自己那一支**:`_sw_choice_test_name`(file: `scripts/lumos:107047`)。它的說明寫明不能用 C# 那支,否則 `Sources/ABTest/` 會整個誤認。
- **問題**:計劃沒指名,實作時可能自寫第三套,或照 C# 抄成 `_cs_choice_test_name`。
- **建議**:小表的 Swift 列寫明路徑判法用哪一支(含要不要跟共用的 `_choice_is_test` 併用)。

## F4 測試計劃檔要換掉說明文字,既有機制沒有這條路
severity: minor
blocking: 否(minor;訊息組法一致性)
引句:「解析出來不是 JSON 物件就列 `tq/unparsable`」

- **現況**:`_tg_cand` 的訊息是「說明加括號附註」。說明只能由語言表的 `why` 按規則名覆寫,否則用 `_TG_WHY`(file: `scripts/lumos:74073-74082`)。`tq/unparsable` 的共用說明就是「括號配不平」那句。
- **問題**:計劃要求同一規則另寫一句、不用括號那句。
  - 用 `extra` 只會接在原句後面。
  - 用 Swift 的 `why` 覆寫,會連 `.swift` 原始檔的配不平訊息一起換掉。
  - 實作者只能另開第三種覆寫法。
- **建議**:寫明作法。例如把 `_TG_WHY` 的 `tq/unparsable` 改成兩種情形都講得通的句子,再用 `extra` 指明是哪一種。

## F5 原型跨語言直接借用掛著 C# 名字的輔助,另留一支自己的剝註解
severity: minor
blocking: 否(minor;命名一致性,部分是原型跟計劃不一致)
引句:「`scripts/lumos` 的 `_TG_LANG_OPS`,每種語言一列判讀函式」

- **借用 C# 名字的輔助**:原型 `sw_front.py` 直接呼叫 `_tg_cs_prev_ns`、`_tg_cs_split`、`_tg_cs_squash`、`_tg_cs_angle_end`、`_tg_cs_balanced`、`_tg_cs_ifs`、`_tg_cs_first_branch`。
  - 沿用是對的,但既有慣例是 `_tg_cs_` 表示 C# 專用,跨語言共用的不帶語言字首(例如 `_tg_cond_all_inside`、`_tg_pairs`)。
  - 照搬後,改 C# 的人不會知道 Swift 也在用(file: `scripts/lumos:75157-75300`)。
  - 建議搬進正式碼時把這幾支改成共用名,或在說明裡註明 Swift 也在用。
- **自己的剝註解(原型跟計劃不一致)**:原型另寫 `_tg_sw_strip`,重做了 `_strip_c_comments` 裡 `kotlin or csharp` 那段套區段的迴圈(file: `scripts/lumos:9030-9038`)。計劃要求走 `_strip_c_comments(swift=True)`,搬的時候應刪掉這支。

不對齊共 5 條,其中 major 1 條。

最嚴重等級 major,blocking 1 條。臨時目錄 `/tmp/lumos-seat-work/iOS測試防竄改/架構對齊-sonnet` 已刪。
