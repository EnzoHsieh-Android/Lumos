severity: minor

這次修補本身沒找到 blocker 或 major,只有三條 minor。原問題(單邊左括號的正規式讓後面的測試消失)已修好。

### F1 插值裡的巢狀字串或正規式字面值含 `@Test` 時,那支測試又認不得了
severity: minor
blocking: 否
引句:「★碰到下一個 @Test 就放棄★:正規式字面值裡單邊的括號」
依據: repro: 在 `/Users/enzo/harness/lumos-ios-l7` 用 `python3.14 -B`,以 `git show <提交>:scripts/lumos` 載入兩版,先 `_strip_test_comments(s,"c-style")`,再用 swift-xctest 的 `method_re` 抓名稱
```
51462007b '@Test("x", arguments: ["\\(wrap("see @Test"))"]) func gen(s: String) {}' ['gen']
f1a4eae67 '@Test("x", arguments: ["\\(wrap("see @Test"))"]) func gen(s: String) {}' []
51462007b '@Test(arguments: [/@Test(x)/]) func gen(s: R) {}' ['gen']
f1a4eae67 '@Test(arguments: [/@Test(x)/]) func gen(s: R) {}' []
```
- **失敗場景**:參數化測試的引數裡有 `"\(wrap("see @Test"))"`。字串樣式在內層引號處就把字串切斷,`@Test` 因此落在「字串外」,括號配對放棄。退路停在第一個 `)`,後面不是 `func`,綁這支測試會被說不是真的測試。
- **影響範圍**:要同時有插值裡的巢狀字串(或正規式)、裡面又寫 `@Test`,屬罕見寫法。分支起點 `ea74fa07e` 的舊樣式對這兩例同樣回 `[]`,所以只是相對上一版退步。
- **不受影響**:一般字串、原始字串、多行字串裡直接寫 `@Test`(例如 `@Test("看 @Test 的說明")`)都照樣認得。
- **建議**:列進計劃〈不做〉即可。

歸因:有證據的修復回歸

### F2 計劃〈不做〉對正規式字面值認不認得的描述,跟程式不符
severity: minor
blocking: 否
引句:「引數裡的正規式字面值有右括號(只有左括號的認得)」
依據: repro: 同 F1 的載入方式
```
f1a4eae67 '@Test(arguments: [/(a)-(b)/]) func a(x: R) {}' ['a']
f1a4eae67 '@Test(.tags(.p), arguments: [/\\(/]) func a(x: R) {}' []
```
- **有右括號不一定認不得**:括號成對的正規式認得,本次新增的 `#/a(b)c/#` 斷言也正是這樣。
- **只有左括號不一定認得**:靠的是「到第一個右括號」的退路。正規式前面只要有別的 `)`(例如 `.tags(.p)`,很常見)就認不得。這一例在分支起點與上一版也認不得,不是退步。
- **建議改成**:「引數裡的正規式字面值有不成對的右括號;只有不成對左括號的,僅在它前面沒有別的右括號時認得」。

歸因:有證據的原有漏查

### F3 新規則裡的字尾邊界 `\b` 拿掉,測試照綠
severity: minor
blocking: 否
引句:「inner = r'[^()"\#@]|@(?!(?:Testing\.)?Test\b)|\#++(?!")|' + _SWIFT_STR」
依據: repro: 在複本把 `_swift_paren_pat` 的 `(?!(?:Testing\.)?Test\b)` 改成 `(?!(?:Testing\.)?Test)`,清掉 `__pycache__` 後跑 `env -u FORCE_COLOR LUMOS_TEST_TIMEOUT=600 python3.14 scripts/test_lumos.py -k t_swift_test_re_forms`
```
== M4 拿掉 \b rc 0
75 passed, 0 failed
```
- **失敗場景**:改壞後,引數裡出現 `@TestActor`、`@TestLocal` 這類以 Test 開頭的屬性(例如 `[{ @TestActor in f(1) }]`)會被當成下一個 `@Test`,那支測試認不得。現行程式認得它。
- **建議**:在「別的 @ 屬性照樣認得」那條斷言加一個 `@TestActor`。

歸因:未判定(行為目前正確,只是本次新增行的測試缺口)

## 其他查過的項目

**斷言改壞測試**:另外五種改壞都會紅:
- 只擋 `@Test`、不擋 `@Testing.Test`
- 拿掉整條新規則
- 所有 `@` 都放棄
- 井字不收
- 多行字串的反斜線不收換行

**效能**:沒看到平方級。在字串裡塞 `@Test(` 重複 2000、4000、8000 次,修後耗時 0.026、0.062、0.135 秒。`@` 洪水與 `@TestX` 重複也在 0.07 秒內。

**測試子集**(全過):

| 子集 | 通過 / 失敗 |
|---|---|
| `t_swift_test_re_forms` | 75 / 0 |
| `t_swift_profile` | 8 / 0 |
| `t_xcodebuild_test_` | 108 / 0 |
| `module_level_regex` | 4 / 0 |

**手冊指令**:填入方案、目的地與方法名後,參數收得下。我加了一個不存在的 `--project` 實跑,回 rc=2 和「Xcode 列測試失敗(結束碼 66)」。這一步呼叫了 `xcodebuild`,但沒有開模擬器。引用的章節〈多模組專案依模組選測試指令〉存在。

**其他改動的句子**:
- `_name_filter_escape` 的 docstring 說 swift 由 `_run_cmd_expand` 先換成 `regex` 或 `ident`,與程式相符。
- Issue 筆記那句與程式行為相符。
- 驗證筆記的「6 萬份假檔、199 降到 3、沒有誤收」沒有可重跑的腳本,**未驗證**。

**圖譜與角色鏡頭**:這次沒附固定席節點(鏡頭超時)、角色卡、殘留段,沒有可逐條判的項目。

## 三問

以下輸入用同一套載入方式跑,三欄分別是分支起點 `ea74fa07e`、修前 `51462007b`、修後 `f1a4eae67`。

**① 原問題真的修好了嗎?**

是,就我試的案例。輸入是 `@Test(arguments:[/\(/]) func openParen`,接中間測試,再接 `@Test(arguments:[/\)/]) func closeParen`。

| 中間測試 | 起點 | 修前 | 修後 |
|---|---|---|---|
| `@Test func middle` | openParen, middle | closeParen | openParen, middle |
| `func testMiddle` | openParen, testMiddle | closeParen | openParen, testMiddle |

**② 正常、錯誤與相鄰路徑仍成立嗎?**
- 上表四個測試子集在修後全過。
- 顯示名稱、原始字串、多行字串、註解裡的 `@Test`,修前與修後結果相同。
- 後面沒有第二個 `@Test`、只有 XCTest 與落單 `\)` 的組合,三版都沒有吞掉測試。
- 例外是 F1 那兩種輸入。
- 我沒有重跑大型語料,不對整體無回歸作保證。

**③ 新發現的案例在修前、修後各是什麼?**

| 案例 | 起點 | 修前 | 修後 |
|---|---|---|---|
| F1 插值巢狀字串、正規式含 `@Test` | `[]` | `['gen']` | `[]` |
| F2 `/(a)-(b)/` | `[]` | `['a']` | `['a']` |
| F2 `.tags(.p)` 加 `/\(/` | `[]` | `[]` | `[]` |
| F3 引數含 `@TestActor` | `[]` | `['a']` | `['a']`(僅改壞 `\b` 後才會漏,目前沒有測試守) |

實驗全在 `/tmp/lumos-seat-work/code-iOS測試照名字自動對到完整名稱/正確性-sonnet`,跑完已用字面路徑刪除。我沒有改 `/Users/enzo/harness/lumos-ios-l7` 裡的任何檔。
