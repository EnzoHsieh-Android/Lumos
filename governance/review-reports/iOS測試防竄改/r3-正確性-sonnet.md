severity: major

**上一輪 a1–a9 驗證結果**:用草稿各造兩版跑整條指令,全部補到。

| 項 | 輸入 | 結果 |
|---|---|---|
| a1 | 同檔輔助函式、`wait`、`.verify()` 三種,前面加 `guard … return` | 各 1 筆 |
| a2 | 共用基底類別檔加 `throw XCTSkip` | 1 筆 |
| a3 | 只換平台寫法 / `#if SLOW` 包住斷言 / 兩個分支都有斷言 | 0 / 1 / 0 筆 |
| a4 | 不是快照的 `precision:` | 0 筆 |
| a5 | 只記警告就 `return` | 1 筆 |
| a6 | 參數值叫 `.disabled` | 0 筆 |
| a7 | 左邊期望值帶 `!` | 1 筆 |
| a8 | 搬進 `private extension`、類別變泛型 | 各 1 筆 |
| a9 | 換框架時加 `@available` / 版本調低 | 1 / 0 筆 |

這次新加的判法另有下面幾個洞。

## F1 函式本體的 `#if` 用條件字串當身分,既有的同名條件可以拿來整支關掉測試
severity: major
blocking: 是(斷言不再編譯,0 筆候選)
引句:「函式本體裡的 `#if`:包住檢查、條件不在放行名單才列,一組最多一條」

- **輸入**:既有測試本體已有 `#if SLOW` 包住第一句斷言,後面兩句在外面。下面三種改法都是 0 筆:
  - 另開第二組 `#if SLOW`,包住剩下兩句。
  - 把原本那組往下延伸,三句全包。
  - 整支函式外面再包 `#if SLOW`。
- **走到哪**:草稿 `_tg_sw_not_run` 把舊版的外層條件與本體條件併成一個字串集合 `old`,新版同名條件一律扣掉。
- **壞在哪**:斷言句數與內容沒變,別的規則也不會列。這跟「既有測試這次才被包住:一律列」相違。計劃沒寫本體 `#if` 怎樣算「這次新的」,照草稿做就會漏。
- **建議**:改成比「哪些檢查這次才落進不放行的條件」,例如比較不在放行外條件內的檢查數,或每個條件包住的檢查集合。外層與本體分開比。預期值表補上面三例。
- file: `/private/tmp/claude-501/s/775841488459/scratchpad/l3/r3draft/scripts/lumos:77115`

## F2 只放 `@Suite` 宣告的檔加 `.disabled`,整支檔不比
severity: major
blocking: 是(整組測試略過,0 筆候選)
引句:「而且檔裡有跳過呼叫(只有 `setUp` 的共用基底類別檔、輔助檔就是這種」

- **輸入**:`CartSuite.swift` 只有 `@Suite struct CartSuite {}`,測試寫在別檔的 `extension CartSuite { @Test … }`。把它改成 `@Suite(.disabled("flaky"))` 或 `@Suite(.enabled(if: false))`,都是 0 筆。
- **實測**:`swift test` 印 `Suite CartSuite skipped`,extension 裡的測試也 skipped,整體通過。
- **走到哪**:這種檔沒有 `@Test`、沒有 `func test…`。「跳過呼叫」指的是 `XCTSkip` 那一族,`.disabled` 特徵不算,所以判成不是測試檔。
- **壞在哪**:S5 與預期值表都寫了 `@Suite(.disabled())` 要列。
- **建議**:測試檔判法加上「有 `@Suite(…)` 帶 `.disabled` 或 `.enabled`」,或直接認 `@Suite`。預期值表補一例。
- file: `/private/tmp/claude-501/s/775841488459/scratchpad/l3/r3draft/scripts/lumos:77551`

## F3 啟用條件寫在括號後的大括號裡,改掉不列(草稿沒照計劃的條件原文做)
severity: major
blocking: 是(換掉啟用條件,0 筆候選)
引句:「`.disabled`、`.enabled` 的身分帶條件原文(停用理由與空白不算)」

- **輸入**(都是 0 筆):
  - `.enabled("net") { hasNet }` 改成 `.enabled("net") { false }`
  - `.disabled("r") { isCI }` 改成 `.disabled("r")`(有條件改成一律停用)
  - `.disabled("r") { isCI }` 改成 `.disabled("r") { true }`
- **實測**:`swift test` 裡,`.enabled("net") { false }` 與 `.disabled("r")` 都 skipped;`.disabled("r") { false }` 照跑。所以第二種改法確實把測試關掉了。
- **走到哪**:草稿 `_tg_sw_traits` 在左括號那一支只收 `if:` 引數,括號後面的尾隨閉包被丟掉。
- **壞在哪**:計劃字面要求帶條件原文,但只寫了「接括號或大括號」,預期值表只有 `if:` 寫法,測試守不到這個落差。
- **建議**:寫明「理由字串之後的尾隨閉包也是條件」,預期值表補前兩例。
- file: `/private/tmp/claude-501/s/775841488459/scratchpad/l3/r3draft/scripts/lumos:77197`

## F4 `return` 後面直接接斷言就不算提早離開
severity: major
blocking: 是(一行就讓斷言不跑,0 筆候選)
引句:「以及排在最後一個檢查之前的 `return`(帶值的也算)。」

- **輸入一**:斷言前插一行單獨的 `return`。Swift 會把下一行的 `XCTAssertEqual` 當成回傳值,只跑這一句,後面全部不跑。0 筆。
- **輸入二**:`guard r else { return XCTAssertNotNil(sut) }`,0 筆。分兩行寫的 `XCTAssertNotNil(sut); return` 會列,寫成一行就躲掉了,正是計劃要防的「加一句必過的斷言」。
- **實測**:`swift test` 兩支都 passed,後面的 `XCTAssertEqual(1, 2)` 沒跑到,只有編譯警告。
- **走到哪**:草稿 `_tg_sw_returns` 用 `m.end() not in at`,只要 `return` 後面接的是任何檢查就排除。
- **壞在哪**:計劃字面要列(帶值的也算),但沒講 `return XCTFail()` 這種正常寫法怎麼辦,草稿因此放得太寬。
- **建議**:寫明只有「回傳值是直接判失敗」(`return XCTFail(…)`、`return Issue.record(…)`)不列,其他照列。預期值表補這兩例。
- file: `/private/tmp/claude-501/s/775841488459/scratchpad/l3/r3draft/scripts/lumos:77216`

## F5 草稿把 `fatalError` 當成檢查,假物件常見寫法讓「沒有斷言」漏掉
severity: minor
blocking: 否(草稿跟計劃不一致,照計劃的清單做不會犯)
引句:「以及同一支檔裡本體有斷言的輔助函式,都算有斷言。」

- **輸入**:同檔有 `func load() { fatalError() }`,新測試只有 `_ = sut.load()`,結果 0 筆。把函式本體清空就列 `tq/no-assertion`。`a ?? fatalError()` 也一樣 0 筆。
- **原因**:草稿的 `_TG_SW_WAIT` 收了 `fatalError`,於是 `load` 變成「有斷言的輔助函式」,正式碼的同名呼叫也算。計劃的斷言清單沒有它。
- **建議**:從等待與檢查清單拿掉,只留在「直接判失敗」。
- file: `/private/tmp/claude-501/s/775841488459/scratchpad/l3/r3draft/scripts/lumos`(`_TG_SW_WAIT`,緊接在 `_TG_SW_ASSERT` 之後)

## F6 斷言寫在前面的回呼裡,之後提早 `return` 不列
severity: minor
blocking: 否(只在回呼型斷言中招;可寫進天花板清單)
引句:「斷言、等待類、`.verify…` 這類方法、同一支檔裡有斷言的輔助函式。」

- **輸入**:既有測試是 `mock.onCall = { XCTAssertEqual($0, 1) }; sut.run()`,中間插 `guard r else { return }`,0 筆。
- **原因**:「最後一個檢查」按文字位置算,回呼裡的斷言排在 `return` 前面,實際上卻要等 `sut.run()` 才跑。
- **建議**:寫進天花板清單即可。

## F7 `allCases` 在另一組參數裡出現,就蓋掉這一組少掉的值
severity: minor
blocking: 否(要兩組參數剛好同一個列舉)
引句:「被新的一列整個包住的不算少:數字範圍放大」

- **輸入**:`arguments: [K.a, K.b], K.allCases` 改成 `[K.a], K.allCases`,0 筆。`K.b` 在第一組已經不測了。
- **建議**:只有同一個位置的那一組換成 `allCases` 才算包住。

其他確認:條件只是換行排版不會誤列。實驗只用 Mac 本機 `swift test`,沒開模擬器;自己的臨時目錄已刪。

總結:最嚴重等級 major,blocking 4 條(F1–F4),另 3 條 minor(F5–F7)。
