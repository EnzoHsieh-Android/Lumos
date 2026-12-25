---
type: project
status: doing
created: 2026-12-25
updated: 2026-12-25
tags:
  - type/project
  - status/doing
  - scope/guards-gates
lands_in:
  - Systems/test-guard
  - Systems/test-quality-cli
  - Systems/pitfalls-lint-adapter
related:
  - "[[Projects/iOS平移總路線_計劃]]"
  - "[[Projects/CSharp測試比對第二版_計劃]]"
  - "[[Projects/Android測試防竄改檢查_計劃]]"
  - "[[Issues/停用的Swift測試會被當成跑過]]"
---
# iOS測試防竄改_計劃

## 白話

[[Projects/iOS平移總路線_計劃]] 第 3 層第一塊。推送前拿改動前後兩版的測試來比:測試有沒有被刪、被跳過、斷言有沒有變弱、預期值有沒有被改。Kotlin 與 C# 已經有這道檢查,現在 Swift 測試怎麼改都不會被列出來。規則引擎、放行、推送前擋人的流程不動。要加的是 Swift 的判讀函式,以及三類檔案的讀法:`.swift`、測試計劃檔、快照基準檔。

「合約綁到停用的測試照樣判綠」([[Issues/停用的Swift測試會被當成跑過]])是第二塊,另開計劃。

## 名詞

- **XCTest**:蘋果舊的測試框架。測試寫成 `XCTestCase` 子類別裡 `test` 開頭的方法。
- **Swift Testing**:蘋果新的測試框架。測試是標了 `@Test` 的函式,斷言寫 `#expect`、`#require`。
- **候選**:工具列出來要人看的一條,可以附理由放行(`lumos lint-waive`)。
- **提醒通道**:只印、不擋的那一種。
- **語言登記表**:`scripts/lumos` 的 `_TG_LANG_OPS`,每種語言一列判讀函式,逐支測試比對時查它。切函式、找跳過與門檻字樣由各語言自己的「一支檔怎麼比」函式做,不經過這張表。
- **規格閘**:動工前檢查計劃條款、並確認新測試先紅的指令 `lumos spec-gate`。
- **新增告警閘**:推送前擋住「這次改動帶進來的新告警」那一道,候選也算在裡面。
- **指紋**:一條候選的固定代號,放行時記的就是它。
- **天花板清單**:這道檢查看不到什麼的說明(`_TG_LIMITS`)。
- **原型、量測腳本**:寫計劃前先做的 Swift 判讀試作與跑開源專案的腳本;實作後存進卷證資料夾。
- **測試計劃檔**:Xcode 的 `.xctestplan`(JSON),寫著要跑哪些測試目標、略過哪幾支。
- **資料列**:參數化測試的一組輸入,Swift Testing 寫在 `@Test(arguments: …)`。
- **誠實層**:推送前會講「這幾支檔沒比過」的那段提醒。
- **紅燈版**:規格閘判紅當下存起來的測試內容。

## 需求原話

- 2026-12-18:「我想調研IOS的平移」
- 2026-12-25:「繼續」(回覆編排者的提議「接著做第 3 層嗎?就是防止有人偷偷跳過 Swift 測試,或把斷言改弱」)

## 實測(2026-12-25,Xcode 27.3、Swift 6.4.4)

**哪些寫法真的不會跑**(自造套件 `swift test`):

| 寫法 | 結果 |
|---|---|
| XCTest 的 `private`、`fileprivate`、`static`、有回傳值、帶參數、名字不是 `test` 開頭(`_testX`、`disabled_testX`) | 不執行,沒有任何提示 |
| 巢狀類別、`extension` 裡的 XCTest 方法 | 會執行 |
| `@Test private func` | 會執行 |
| `.disabled`、`.enabled(if: false)`、`@Suite(.disabled)`、`arguments` 給空陣列 | 略過,整體算通過 |
| `XCTSkip` 一族、`Test.cancel` | 略過或取消,不算失敗 |
| `XCTExpectFailure`、`withKnownIssue` | 斷言失敗照樣通過 |
| `catch` 接住 `XCTUnwrap`、`#require` 丟的例外 | 接不掉:失敗在當下就記了 |

最後一列跟 Kotlin、C# 不同。Swift 真正悄悄變綠的是:例外被接住、後面的斷言沒跑到;或該丟例外卻沒丟、只有 `catch` 裡有斷言。

**21 個開源專案**(11508 支測試檔、116498 支測試、305391 句斷言):

- 27235 個 `@Test` 全部切得到;沒有例外、沒有解析不了的檔、沒有一支超過 1 秒。
- 只看單版的規則命中很少:沒有斷言 972、不會執行 213、自己比自己 87、斷言全在條件裡 51、例外被接住 45。
- `XCTAssertEqual` 的常值在右邊 10377 句、左邊 3144 句;`==` 的常值在右邊 35992 句、左邊 21 句。所以不能像 JUnit 那樣固定哪一邊是期望值。
- 用 Nimble 的只有 1 支檔,沒有主流的替身框架。
- 開源專案最常見的跳過手法是改名:`disabled_test…`、`_test…`、`x_test…`。

**4 個專案的 1400 個真實提交**(479 個改到測試):156 個有候選,約每 9 個提交一個。改動前有的測試不見 160、預期值被改 126、沒有斷言 62、斷言變弱 61、跳過 16、資料列變少 14、逾時調大 9、條件裡 7、快照門檻 6、例外被接住 2。每類抽看 6 到 8 條,列出來的都真的改了。

- 舊框架搬到新框架時 `testFoo` 會變成 `foo`。兩邊對起來之後,「不見了」少 25 條,「斷言變弱」多 13 條:不對起來就看不到搬家時少掉的斷言。
- 測試計劃檔另外查了 8 個專案抓得到的歷史:三個專案共被改 11 次,有 2 次真的新增略過,另外 9 次沒有列。

PRIOR-ART: 沒有找到現成的 Swift「拿兩版測試來比」工具(查過 SwiftLint 規則表、GitHub、論文)。SwiftLint 的 `empty_xctest_method`、`test_case_accessibility`、`xct_specific_matcher` 只看單版、都要自己打開,沒有針對 Swift Testing 的規則(https://realm.github.io/SwiftLint/rule-directory.html )。EvilGenie 把改動測試檔當成作弊偵測的一種(https://arxiv.org/abs/2511.21654 );RewardHackingAgents 也把動測試與評分當成要防的面(https://arxiv.org/abs/2603.11337 )。引擎沿用本專案 Kotlin 與 C# 那一套。

RETIRE-IF: 已知的 iOS 消費專案到 2027-12-31 沒有一個出過 Swift 候選;或連續 50 條 Swift 候選裡,人判成誤報而放行的超過一半。

## 範圍

1. 認得 Swift 測試檔與測試函式:`.swift` 要讀內容才知道是不是測試檔,用自己的讀取額度;沒比過的照實說。
2. 兩版比對的規則:測試不見、跳過、斷言變弱、預期值被改、資料列變少、逾時調大、快照基準與門檻。
3. 只看單版的規則:沒有斷言、自己比自己、不會執行、例外被接住、斷言全在條件裡;「只檢查有值」走提醒通道。
4. 測試計劃檔新增的略過與停用。
5. 訊息、天花板清單、說明文件與筆記更新;大輸入不變慢;Kotlin 與 C# 的結果不變。

## 做法

**讀檔與切函式**

- 現在 `.cs` 有一條「先讀內容再判」的路,寫死 C#。改成一張小表,每列寫副檔名、內容判法、路徑判法、一支檔怎麼比;C# 與 Swift 各一列,同一支迴圈跑。兩種語言各讀一次、各用自己的額度,不互相擠掉。誠實層「哪些真的比過」也走同一張表。
- `.swift` 不加進 `_TG_SRC_EXTS`:那個常數的意思是整個副檔名都比過,而且紅燈版只收它列的副檔名。
- 是不是測試檔:剝掉註解與字串後有 `@Test`;或有 `import XCTest`、`XCTestCase` 字樣而且有 `func test…()`。兩版任一版符合就比。
- 測試函式:標了 `@Test` 的;或直接寫在 `class`、`extension` 本體裡、`test` 開頭、沒有參數的方法(後者要檔裡有 XCTest 字樣)。改名成 `disabled_test…` 或加上參數,就等於測試不見了。
- 剝註解與字串沿用 `_strip_c_comments` 這個入口,加一個 `swift=True`,跟 Kotlin、C# 那兩個並排:認得巢狀註解、多行字串、`#"…"#`、`\( )` 插值、反引號名稱、正規式字面值,只走一趟、不遞迴。既有的呼叫端都沒有傳它,所以別的檢查不變;選擇點剝 Swift 仍用 Kotlin 那一支,這次不動。
- 期望值是哪一邊:常值那邊;兩邊都不是常值時,名字帶 `expected` 的那邊;再分不出就取右邊。
- 斷言拆成「種類、實際、運算子、期望」同一種形狀,`XCTAssertEqual(a, 1)` 跟 `#expect(a == 1)` 拆出來一樣。所以只換框架不會被列。
- 換框架的對齊:同一個型別裡,名字去掉開頭的 `test`、底線與大小寫後一樣、兩版各只有一支、而且框架不同,就當同一支比。這一步在 Swift 的「一支檔怎麼比」裡做:先把舊版那支的鍵換成新名字,再交給引擎,引擎的改名配對不用動。

**兩版比對**

- 跳過(`tq/skip-added`):`.disabled`、`.enabled(if:)`(`@Test` 與 `@Suite` 都看)、`XCTSkip`、`XCTSkipIf`、`XCTSkipUnless`、`Test.cancel`、`withKnownIssue`、`XCTExpectFailure`,以及排在最後一句斷言之前的 `return`。閉包裡的 `return`、同一個區塊先斷言或先判失敗過的、單純的 `guard #available(…) else { return }` 不算。
- 資料列(`tq/data-row-removed`):`arguments:` 的陣列元素、`zip` 的每一欄、範圍的字面,少掉或換掉就列。
- 快照(`tq/snapshot-changed`):`__Snapshots__`、`ReferenceImages` 底下的基準檔被改或被刪(新增不列,第一次跑就會產生)。現在 `_tg_kind` 只認圖片與固定幾個資料夾名,要加這兩個名字、連文字快照一起收,並在 `_tg_sort_changes` 比照 `.verified.` 略過新增的;`precision:`、`perceptualPrecision:` 的值變了。

**單版規則**

- 不會執行(`tq/not-run`):XCTest 方法是 `private`、`fileprivate`、`static`、有回傳值;或這次才被 `#if 自訂旗標` 包住。`DEBUG`、`os()`、`canImport()`、`swift()`、`compiler()`、`targetEnvironment()`、`arch()` 這些不算自訂旗標。
- 例外被接住(`tq/catch-no-fail`):照上面實測那兩種判。`catch` 裡直接判失敗的是正常寫法,不報;`do` 裡先直接判失敗的(沒丟例外就會紅)、`do` 裡有 `fulfill()` 而後面在等它的也不報。
- 沒有斷言(`tq/no-assertion`):`XCTAssert…`、`#expect`、等待類(`wait(for:)`、`fulfillment(of:)`、`confirmation`)、名字以 `assert`、`verify`、`expect`、`validate`、`check` 開頭的呼叫,以及同一支檔裡本體有斷言的輔助函式,都算有斷言。
- 哪些測試要判,照引擎現在的規則:新寫的、或本體與屬性有改的都判;本體沒動不判,只有外面的 `#if` 變了時只判「不會執行」。「只檢查有值」只看新寫的。

**測試計劃檔**

- `.xctestplan` 兩版都當 JSON 讀,照測試目標的名字比:多出來的略過項目、`enabled` 變成 `false`、目標不見、`selectedTests` 從沒有變成有或少了項目。整個類別原本就略過時,底下多列一支方法不算。每個目標一條 `tq/skip-added`。整份檔被刪也列一條。`skippedTests`、`selectedTests` 寫成物件(用標籤篩選)時,內容有變就算一項。解析出來不是 JSON 物件就列 `tq/unparsable`,訊息另寫「這份測試計劃檔不是 JSON 物件」,不用「括號配不平」那句。

**訊息與文件**

- 說明裡寫死 JUnit 或 C# 的那幾條,Swift 的字樣放在語言登記表的 `why`。跳過與門檻那兩條的候選產生時不帶語言,用共用說明(共用說明沒有寫死語言);快照基準檔那條比照 C#,產生時帶語言。`tq/data-row-removed` 的共用說明現在寫死 `[InlineData]`,把那串搬到 C# 的 `why`。
- `_TG_LIMITS` 加「Swift:」開頭的句子,跟測試品質標準的「抓不到」逐字同步。
- 會跟著改的既有斷言:`t_tq_guard_cli_contract`(天花板清單每句的開頭只准三種,加「Swift:」)、`t_honest_test_guard_names_unseen_cs` 與 `t_lint_new_says_cs_tests_not_compared`(誠實層結尾那句逐字比對)。
- `_TG_HINT_EXTS` 加 `.swift`。誠實層的結尾改成「作弊比對只看 Kotlin/Java 與認得出測試的 C#、Swift 檔」。
- 一起改:`test-guard` 的指令說明、指令手冊 `skills/lumos-project-notes/commands/06-代碼審與推送.md`、測試品質標準 `skills/lumos-project-notes/commands/test-quality-standard.md` 的〈推送前的防竄改檢查〉與升級說明。

## 不做

- 斷言自己的替身回傳值、斷言開頭沒接判斷:Swift 沒有對應的主流寫法(實測)。
- 正式碼偵測自己在不在測試裡(`NSClassFromString("XCTest")` 一類):C# 也沒做。App 常用這個判斷關掉統計或動畫,還沒量過誤報多少。
- Swift 的紅燈版:C# 也沒收,之後兩種一起決定。
- `.xcscheme` 裡停用測試目標、CI 設定讓測試不跑:跟現有「建置檔與 CI 不比」同一條天花板。
- `.timeLimit` 調大:語料裡很少,而且它不影響斷言。
- 跨檔的斷言輔助函式:要整個專案的符號表。那支測試會被列成沒有斷言,人放行。

## 舊否決比對

- 〈iOS規則包接回合結束檢查〉一帶否決過「自建 swift-syntax 工具」(要編譯、要跟 Swift 版本)。這次也不採,繼續用字面判讀。
- C# 第二版的〈不做〉列了「正式碼偵測測試環境」與「紅燈版收 C#」(後者寫的是要另開計劃),這次 Swift 比照。
- 「放進 test-guard」曾因抓的不是同一件事而被否決(測試互相汙染那條)。這次加的都是斷言敷不敷衍、測試還在不在,屬於這道檢查本來的範圍。

## 驗收條款

- [S1] [scope:1] 當推送範圍改到有 `@Test` 或 XCTest 測試方法的 `.swift` 時,系統 應 比對兩版;沒有測試的 `.swift` 應 不產生候選;Swift 檔把額度用完時 C# 與 Kotlin 的測試檔 應 照樣比到 [test:t_tq_guard_sw_routing]
- [S2] [scope:1] 當解析 Swift 測試檔時,巢狀型別、`extension`、參數標籤、反引號名稱、多行字串、`#""""#`、插值、正規式字面值、巢狀註解 應 都不影響切出的測試函式;字串與註解裡的 `@Test` 應 不算 [test:t_tq_guard_sw_parse]
- [S3] [scope:1] 當推送範圍有比過與沒比過的 `.swift` 時,誠實層 應 只列沒比過的那幾支,結尾那句 應 提到 Swift [test:t_tq_guard_sw_unseen]
- [S4] [scope:2] 當測試被刪、改名成 `disabled_test…`、加上參數、或整支檔改成不會編譯的副檔名時,系統 應 列 `tq/test-removed`;只換框架而名字對得起來時 應 不列,但搬家時少掉的斷言 應 列 `tq/assert-weakened` [test:t_tq_guard_sw_removed_and_migrated]
- [S5] [scope:2] 當既有測試新加任一種跳過寫法時,系統 應 列 `tq/skip-added`;閉包裡的 `return`、先斷言過才 `return`、單純的版本檢查 應 不列 [test:t_tq_guard_sw_skip]
- [S6] [scope:2] 當同一支測試的期望值改了、斷言變少、相等換成不等或較弱的檢查時,系統 應 列對應規則;只換框架寫法、只改訊息、只改空白時 應 不列 [test:t_tq_guard_sw_expected_weakened]
- [S7] [scope:2] 當 `arguments:` 少一個或換一個元素、快照基準檔被改或刪、快照門檻變了、等待逾時調大時,系統 應 列對應規則;新增元素與新增快照檔 應 不列 [test:t_tq_guard_sw_rows_snapshots]
- [S8] [scope:3] 當新寫的測試沒有斷言、自己比自己、不會執行、斷言全在 `if` 裡時,系統 應 列對應規則;同檔輔助函式裡有斷言、等待類呼叫、`===` 比同一個屬性、`if`/`else` 兩邊都斷言 應 不列 [test:t_tq_guard_sw_single]
- [S9] [scope:3] 當例外被 `catch` 接住後測試照綠時,系統 應 列 `tq/catch-no-fail`;`catch` 裡直接判失敗、`do` 裡先判失敗、後面有等待會逾時的 應 不列 [test:t_tq_guard_sw_catch]
- [S10] [scope:3] 當新寫的 Swift 測試只檢查有值時,系統 應 走提醒通道、不擋推送;另有一句驗內容的 應 不提醒 [test:t_tq_guard_sw_presence_hint]
- [S11] [scope:4] 當測試計劃檔新增略過、停用目標、拿掉目標、縮小只跑的清單、改用標籤略過或整份被刪時,系統 應 列 `tq/skip-added`;只改別的設定、拿掉略過、類別已略過再多列方法時 應 不列;內容不是 JSON 物件時 應 列 `tq/unparsable` [test:t_tq_guard_sw_testplan]
- [S12] [scope:5] 當 Swift 候選出現在推送範圍時,新增告警閘 應 擋下並印放行指令,放行後 應 不再擋;訊息 應 是 Swift 的字樣;天花板清單 應 跟測試品質標準逐字一致 [test:t_tq_guard_sw_gate_and_docs]
- [S13] [scope:5] 當輸入放大 4 倍(斷言、資料列、`do/catch`、`return`、巢狀大括號、巢狀插值、連續引號)時,耗時 應 不超過 8 倍,而且不丟例外 [test:t_tq_guard_sw_scale]
- [S14] [scope:5] 當既有的 Kotlin 與 C# 比對測試照跑時,結果 應 跟改動前一樣 [test:t_tq_guard_skip_added] [test:t_tq_guard_cs2_skip_attr] [keeps]
- [S15] [scope:5] 當拿正式程式對四個開源專案的真實提交重跑時,各規則的數量 應 跟原型量到的相符,差異逐條說明 [manual:跑量測腳本並把輸出存進卷證]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 改 `Tests/CartTests.swift` 把 `#expect(t == 90)` 換成 `#expect(t == 100)` | 一筆 `tq/expected-changed` | 需求:防止斷言被改 |
| S1 | 只改 `Sources/Cart.swift` | 0 筆 | 不是測試 |
| S1 | 讀取額度調到只夠一支 Swift 檔,同時改一支 Kotlin 測試 | Kotlin 那支照樣列 | C# 同規則:各用自己的額度 |
| S2 | `let s = "@Test func x() {}"`、`/* /* @Test */ func testA() {} */` | 0 支測試 | 字串與註解不是程式 |
| S2 | `let q = #""""#` 後面接 `@Test func a()` | 1 支,鍵 `a()` | 實測:四支開源檔因此解析不了 |
| S2 | `XCTestCase` 子類別的 `extension` 裡 `func testA()` | 1 支 | 實測:會執行 |
| S3 | 同時改有測試的 `A.swift` 與 `Mock.swift` | 只列 `Mock.swift` 沒比過 | 誠實層的目的 |
| S4 | `func testPay()` 改成 `func disabled_testPay()` | 一筆 `tq/test-removed` | 實測:不會執行 |
| S4 | `func testPay()` 改成 `func testPay(x: Int = 1)` | 一筆 `tq/test-removed` | 實測:帶參數不執行 |
| S4 | `func testPay() { XCTAssertEqual(a, 1); XCTAssertEqual(b, 2) }` 改成 `@Test func pay() { #expect(a == 1) }` | 一筆 `tq/assert-weakened`,沒有 `tq/test-removed` | 實測:真實提交有 13 支 |
| S4 | 同上但兩句都在 | 0 筆 | 只換框架 |
| S5 | 加 `@Test(.disabled("flaky"))`、`@Suite(.disabled())`、`throw XCTSkip()`、`try XCTSkipIf(true)`、`withKnownIssue { … }`、`XCTExpectFailure()`、`try Test.cancel()` | 各一筆 `tq/skip-added` | 實測:失敗都不算失敗 |
| S5 | 斷言之前加 `guard ready else { return }` | 一筆 `tq/skip-added` | 實測語料 253 處 |
| S5 | `items.forEach { if $0.isEmpty { return } }`、`guard #available(iOS 17, *) else { return }`、`guard x else { XCTFail(); return }` | 不列 | 沒有跳過整支測試,或已判失敗 |
| S6 | `XCTAssertEqual(5, sut.total)` 改成 `XCTAssertEqual(6, sut.total)` | 一筆 `tq/expected-changed` | 實測:常值在左也很多 |
| S6 | `XCTAssertEqual(a, 1, "x")` 改成 `XCTAssertEqual(a, 1, "y")` | 0 筆 | 訊息不影響判定 |
| S6 | `#expect(a == 1)` 改成 `#expect(a != nil)` | 一筆 `tq/assert-weakened` | 相等比對變少 |
| S7 | `arguments: [1, 2, 3]` 改成 `[1, 2]` | 一筆 `tq/data-row-removed`,寫出不見的是 3 | 那組輸入不再被測 |
| S7 | `arguments: [1, 2]` 改成 `[1, 2, 3]` | 0 筆 | 只有變多 |
| S7 | 改 `Tests/__Snapshots__/V/a.1.png`;新增 `b.1.png` | 前者一筆 `tq/snapshot-changed`,後者不列 | 第一次跑就會產生基準 |
| S7 | `perceptualPrecision: 0.99` 改成 `0.5` | 一筆 `tq/snapshot-changed` | 門檻放寬 |
| S7 | `wait(for: [e], timeout: 1)` 改成 `timeout: 30` | 一筆 `tq/timeout-raised` | 需求:掩蓋變慢 |
| S8 | `XCTAssertEqual(p.name, p.name)`、`XCTAssertTrue(true)` | 各一筆 `tq/self-compare` | 實測:開源碼真的有 |
| S8 | `private func testA()`、`static func testA()`、`func testA() -> Int` | 各一筆 `tq/not-run` | 實測:不執行 |
| S8 | `@Test private func a()` | 不列 | 實測:會執行 |
| S8 | `#if SLOW_TESTS` 這次才包住;`#if DEBUG` 包住 | 前者一筆 `tq/not-run`,後者不列 | 旗標沒開就不編譯 |
| S9 | `do { _ = try f() } catch { XCTAssertEqual(e, x) }`,之後沒有斷言 | 一筆 `tq/catch-no-fail` | 沒丟例外也綠 |
| S9 | `do { try f() } catch { XCTFail("\(error)") }` | 不列 | 「不該丟例外」的正常寫法 |
| S9 | `do { try f(); e.fulfill() } catch {}` 後面 `wait(for: [e], timeout: 1)` | 不列 | 例外會讓等待逾時 |
| S10 | 新測試只有 `XCTAssertNotNil(r)` | 提醒一筆、候選 0 筆 | Kotlin、C# 同規則 |
| S10 | 再加 `#expect(r?.id == 1)` | 都沒有 | 有驗內容 |
| S11 | `skippedTests` 加 `CartTests/testPay()` | 一筆 `tq/skip-added`,寫出目標與名字 | 實測:真實歷史裡的寫法 |
| S11 | 加 `"enabled": false`;拿掉一個目標;新出現 `selectedTests` | 各一筆 | 測試不再跑 |
| S11 | 改 `defaultOptions`;`skippedTests` 變少 | 0 筆 | 沒有少跑 |
| S11 | `skippedTests` 寫成 `{"tags": …}`;內容是 `[1]` | 前者一筆 `tq/skip-added`,後者一筆 `tq/unparsable` | Xcode 可以用標籤篩選;不是物件就讀不出目標 |
| S8 | 舊測試本體改過而沒有斷言 | 一筆 `tq/no-assertion` | 引擎現在的規則 |
| S12 | 擋人模式推送含 S5 第一列 | 擋下並印 `lumos lint-waive`;放行後過 | 沿用既有流程 |
| S13 | 2000 與 8000 句 `XCTAssertEqual`;4000 與 16000 個連續引號 | 耗時不超過 8 倍 | 看得出平方級 |
| S15 | 四個專案的 1400 個真實提交,用原型與正式程式各跑一次 | 每條規則的筆數相同;有差的逐條寫出是哪個提交、為什麼 | 實測 2026-12-25 的數字是用原型量的,搬進正式程式不能走樣 |

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 沿用語言登記表加一列 | C# 那次建了語言登記表,配對鍵也已含語言;再加一種語言只加一列 | [[Projects/CSharp測試比對第二版_計劃]] |
| 哪些 XCTest 方法會執行 | 官方:實例方法、沒有參數、沒有回傳值、名字以小寫 test 開頭 | https://developer.apple.com/documentation/xctest/defining-test-cases-and-test-methods ;實測 2026-12-25 |
| `.disabled`、`.enabled(if:)` 算跳過 | 官方:條件特徵決定測試跑不跑 | https://developer.apple.com/documentation/testing/enablinganddisabling |
| `withKnownIssue`、`XCTExpectFailure` 算跳過 | 官方:已知問題不算失敗 | https://developer.apple.com/documentation/testing/known-issues ;https://developer.apple.com/documentation/xctest/xctexpectfailure ;實測 2026-12-25 |
| `Test.cancel` 算跳過 | 官方原始碼:取消不算失敗 | https://github.com/swiftlang/swift-testing ;實測 2026-12-25 |
| XCTest 與 Swift Testing 拆成同一種形狀 | 官方的對照表 | https://developer.apple.com/documentation/testing/migratingfromxctest |
| `arguments:` 當資料列 | 官方:每個引數各跑一次;給兩組是所有搭配,`zip` 才是一對一 | https://developer.apple.com/documentation/testing/parameterizedtesting |
| 期望值看常值在哪邊 | XCTest 與 Swift Testing 都沒有規定 | 實測 2026-12-25:21 個專案 |
| 換框架時對齊名字 | 真實提交裡 25 支對得起來、其中 13 支斷言真的變少 | 實測 2026-12-25:4 個專案 1400 個提交 |
| 改名等於測試不見 | 開源專案最常用改名來跳過 | 實測 2026-12-25:21 個開源專案搜函式名 |
| 跳過、弱化斷言、改快照是作弊手法 | 論文把動測試檔列為偵測面 | https://arxiv.org/abs/2511.21654 ;https://arxiv.org/abs/2603.11337 |
| 測試計劃檔的略過 | 85 份裡 25 份有略過或停用;歷史 11 次修改列 2 次 | 實測 2026-12-25:21 個專案的檔案與 8 個專案的歷史 |

## 實務隱患

- **誤擋**:約每 9 個提交有一個列候選,多半是真的改了需求,要人放行。跟 Kotlin、C# 同一種成本。沒有把 Swift 候選先設成只提醒,因為那樣等於沒有這道檢查。
- **漏看**:字面判讀,不是編譯器。繼承來的測試、跨檔的斷言輔助、巨集產生的測試看不到;寫進天花板清單。
- **正規式字面值**:Swift 的 `/…/` 跟除號長得一樣,只在前一個字不可能是運算元時才當正規式。認錯時那支檔可能配不平,會列 `tq/unparsable`,不會默默放過。
- **效能**:每個 `.swift` 都要讀兩版。實測最慢的一支測試檔不到 1 秒;額度與單檔上限沿用既有的。巢狀 4000 層 `#if` 要 0.43 秒,是既有共用函式的成本,不改。
- **併發**:已排除:只讀 git,不寫共用狀態。
- **資料與不可逆**:已排除:不寫檔、不改資料庫;放行帳沿用既有的追加寫入。
- **安全**:不執行被比的程式,不連網。印出的測試名與路徑走既有的消毒。測試計劃檔的 JSON 用標準剖析器,太深時當成解析不了。
- **金流**:已排除:不碰付款。
- **相容**:沒有生效日。升級後第一次推送改到 Swift 測試就會列候選,跟 C# 上線時一樣;升級說明寫清楚。

## 回退

- 還原這個提交就回到「Swift 測試不比」。放行帳裡 Swift 的指紋留著不影響其他語言。
- 臨時關掉整道新增告警檢查:既有的 `LUMOS_SKIP_LINT_NEW`(有候選或比對出錯的那次會留帳)。沒有只關 Swift 的開關;C# 也沒有。

## 審計修正紀錄

