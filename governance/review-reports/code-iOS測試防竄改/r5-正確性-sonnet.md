severity: minor

## F1 省略點又接大括號的停用條件,有幾個位置從認得變成認不得
severity: minor
blocking: 否(只在自訂特徵定義裡、沒寫點、又不在句首的寫法,少見)
引句:「_TG_SW_BARE_BRACE = re.compile(r"(?:\A|[{;\n]|\s[?:]|(?<![=!<>])=|\breturn)\s*\Z")」
依據: repro: `python3.14 -B -c` 載入 `scripts/lumos`,解析 `extension Trait { static var g: Self { make(enabled { false }) } }` 後呼叫 `_tg_sw_trait_defs`;另做兩版端到端比對,把 `{ on }` 改成 `{ false }`
```
_tg_sw_trait_defs(修後) → []
make(enabled { on }) → make(enabled { false })
  修前 [('skip-added', '…跳過:.enabled({false)')]   修後 []
switch x { case .a: enabled { on }  → case .a: enabled { false }(case 與值同一行)
  修前 [('skip-added', '…跳過:.enabled({false)')]   修後 []
```
- 位置:file: `scripts/lumos:77546`。
- 原因:接大括號的呼叫只認固定幾種前一個字元。`(`、`[`、`,`、`&&`,以及標籤或 `case .a:` 後面的冒號(冒號前沒空白)都被當成布林值。
- 後果:這些位置的停用條件換掉不再列。
- 改法:反過來排除布林值的前文(`if`、`guard`、`while`、`switch`、`!`、`where`、`&&`、`||`、`==`);或至少補上 `(`、`[`、`,` 與 `case …:`。
- 歸因:有證據的修復回歸(上面兩版結果)。

## F2 case 標籤在第一個冒號就截斷,帶具名關聯值的分支換了條件不列
severity: minor
blocking: 否(switch 裡放跳過,又用具名關聯值,少見)
引句:「c = sb.find(":", a, a + 300)」
依據: repro: `python3.14 -B -c` 載入 `scripts/lumos`,對 `switch r { case .error(code: 503): throw XCTSkip() … }` 與把 503 換成 `_` 的版本各跑 `_tg_sw_test_hits`
```
['跳過:XCTSkip() switchr case.error(code']
['跳過:XCTSkip() switchr case.error(code']
```
- 位置:file: `scripts/lumos:77519`。兩版身分相同,跳過範圍放寬了卻不列。
- 端到端比對(修前、修後都不列):
  - `case .error(code: 503)` → `case .error(code: _)`
  - `case .http(status: let s) where s >= 500` 拿掉 `where`(`throw XCTSkip()` 與 `return` 兩種都一樣)
- 改法:找冒號時用括號對照表跳過 `(…)`、`[…]`,取最外層那一個。三元運算子的冒號也要留意。
- 同一支函式的另一個邊角:`#if CI` 裡先宣告一支巢狀 `func`、後面才 `throw XCTSkip()`,拿掉 `#if` 兩版都不列。原因是起算點取了「文字上最近的 func」,見 file: `scripts/lumos:77522`。很少見。
- 歸因:有證據的原有漏查(兩版都不列;這次修補宣稱 case 換掉要列,沒蓋到這種寫法)。

## F3 配對案例 G1 的 `await …{` 裡有回呼斷言,拿掉等待仍然不列
severity: minor
blocking: 否(接續、號誌、群組那幾種確實修好了;剩下的是自訂包裝,屬漏列)
引句:「waits = [m.start() for m in _TG_SW_REAL_WAIT.finditer(sb, lo) if not m.group(0).startswith("await")] or [m.start() for m in _TG_SW_PLAIN_WAIT.finditer(sb, lo)]」
依據: repro: 兩版各跑 `_tg_analyze`,改動前後各放一支 XCTest 方法(輸入如下)
```
改前 await waitUntil { done in load { XCTAssertEqual($0, 3); done() } }
改後 load { XCTAssertEqual($0, 3) }
  修前 []   修後 []
改前 load { XCTAssertEqual($0, 3); done.send() }; _ = await done.value
改後 load { XCTAssertEqual($0, 3); done.send() }
  修前 []   修後 []
```
- 原因:`_TG_SW_HELD` 讓這兩種通過第一道「舊版有等待」。但找「誰負責通知」時:
  - `await` 開頭的不算等待位置;
  - 沒有 `fulfill`,也不在 `_TG_SW_HOLD_NAMES`;
  - 結果名字集合是空的。
- 實際效果:只有新版把斷言交給 `Task`、`async` 這類名字時才會列。`await x { … }`、`await perform { k in load {…} }`、`withTaskGroup` 拿掉 `await` 也都是兩版不列。
- 測試:`t_tq_guard_sw_syntax_other_waits` 沒有 `await 自訂包裝 {` 的列。
- 文件:`_TG_LIMITS` 的「抓不到」清單沒寫這一型。
- 改法:沒有其他等待位置時,把 `await` 的位置也當退路;或在清單寫明看不到。
- 歸因:有證據的原有漏查。

## F4 兩條新增的判別拿掉後,測試照樣全綠
severity: minor
blocking: 否(守的是很窄的寫法)
引句:「_TG_SW_MATCHING = re.compile(r"(?:,|(?<![\w.`])(?:if|guard|while|for|await|try))\s*\Z")」
依據: repro: 在複本逐處改壞,各跑 `python3.14 scripts/test_lumos.py -k t_tq_guard_sw`
```
拿掉 |await|try          → 544 passed, 0 failed
拿掉 |\s[?:](三元後接大括號) → 544 passed, 0 failed
拿掉 |\.\s*value\b       → 543 passed, 1 failed
st[-20:] 改 st[-1:]       → 543 passed, 1 failed
拿掉 |\breturn           → 543 passed, 1 failed
接續名單少兩個             → 543 passed, 1 failed
```
- 位置:file: `scripts/lumos:77539`、file: `scripts/lumos:77546`。
- 缺的案例:switch 分支裡的 `try case`、`await case` 類比對;省略點的 `c ? enabled { … } : …`。
- 歸因:未判定(新增程式的測試缺口)。

## 其他查過的項目
- **跳過外面的條件**
  - 會列:`case .b` 變 `case .b, .a`、拿掉 `where`、`guard` 條件換掉、`#if` 換掉、閉包裡的條件換掉、巢狀函式裡的條件換掉。
  - 不列:換行與註解、外包 `do` 或 `autoreleasepool`、前面加一個 case。
- **照設計會列、但可能讓人覺得吵**
  - `for v in [1, 2]` 加一列資料,迴圈裡在檢查之前的 `return` 會被列成新增跳過。
  - 改 `else if` 前一段的條件也會列。
  - 兩者都符合計劃「條件有變就列」,不另立發現。
- **等待改寫**
  - 號誌改成 `async`/`await`、`expectation`、同步 API、`forEach`,都不列。
  - 無關物件的 `.wait()` 拿掉,我試的幾種也都不列。
- **大輸入**:輸入放大四倍(跳過、`else` 串、巢狀、`switch`、`#elseif`、等待閉包、`return`、`case`、省略點停用),時間最多約 9 倍(0.08 → 0.7 秒),其餘在 2–8 倍,沒有到 16 倍。
- **文件**:計劃描述的條件收集與程式大致相符。缺口是 F2、F3 兩型沒列進清單。

## 三問
1. **原問題的修復效果有何行為證據?** 兩版端到端比對:
   - 條件改寫:`if isCI`、`guard`、`case`、`#if` 放寬,修前 `[]`,修後列 `skip-added`。
   - 等待拿掉:號誌、群組、接續(含寫明型別的)、`await t.value`(`Task`),修前 `[]`,修後列 `assert-weakened`。
   - 停用條件:`.enabled("n", { false })` 修前身分是 `.enabled()`,修後是 `.enabled({false})`;`while x != disabled {` 修前誤認,修後不認。
   - `await 自訂包裝 {` 這一型沒修到(F3)。
2. **正常、錯誤與相鄰路徑是否仍成立?** 大部分成立,見上一節。例外是 F1 的停用認定回歸。`-k t_tq_guard_sw` 的綠燈基線是改壞但沒被抓到的那兩次(544 全過);我沒有另外單獨跑一次未改動的版本。解析失敗、超大檔這類錯誤路徑未判定。
3. **新發現的同一案例修前、修後結果?**
   - F1:修前列,修後不列。
   - F2:兩版都不列。
   - F3:兩版都不列。
   - F4:是測試缺口,沒有兩版比對。

暫存:我的 `/tmp/lumos-seat-work/code-iOS測試防竄改/正確性-sonnet` 已整層刪掉,測試留下的 `gctl-run-*` 現場都在裡面,沒有要另外清的。沒有改動 `/Users/enzo/harness` 底下任何檔案。

總結:最嚴重等級 minor,blocking 0 條。
