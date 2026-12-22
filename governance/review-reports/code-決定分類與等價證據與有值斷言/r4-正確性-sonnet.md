severity: minor

## 結論

沒有 major 或 blocker。我找到 1 條 minor 發現:`expect` 的寫法覆蓋不全,最壞結果是多印一行只提醒的訊息。我另外驗了 `_tg_present_args`、`_tg_present_other`、效能和 tried 切段,這四項沒找到會壞的輸入。

### F1 `expect` 巢狀泛型與三引數 lambda 寫法仍不認,在驗值的測試被列成「只檢查有值」
severity: minor
blocking: 否
引句:「_TG_PRESENT_OTHER = re.compile(r"(?<![\w.:])(?:check|expect)\s*(?:<[^>()]*>)?\s*\(")」
依據: repro: 在 `/tmp/lumos-seat-work/code-決定分類與等價證據與有值斷言/正確性-sonnet/` 用 python3.14 載入修前與修後兩版 `scripts/lumos`,對 `assertNotNull(r)` 加上各個 `expect` 寫法,看 `tq/presence-only` 有沒有被列
```
expect<List<Int>>(listOf(1)) { r.size }  before: True after: True
expect<Map<String, Int>>(m) { r }        before: True after: True
expect(5, "m", { r.size })               before: True after: True
expect<Int>(5) { r.size }                before: True after: False   (這條修好了)
```
歸因:有證據的原有漏查。這三種寫法修前修後結果相同,r3 只修好單層泛型。

1. 輸入是 `assertNotNull(r)` 加 `expect<List<Int>>(listOf(1)) { r.size }`。
2. `_tg_present_other` 用 `_TG_PRESENT_OTHER` 找呼叫。泛型段 `<[^>()]*>` 不能含 `>`,`List<Int>>` 中間先遇到 `>` 就停,後面接的不是 `(`,整個 `expect` 沒命中。
3. 本體裡沒有任何「在驗值的 `check`/`expect`」,所以這支測試被當成只有有值斷言,列出 `tq/presence-only`。實際上它在比對 `r.size`,是誤報。
4. `expect(5, "m", { r.size })` 是 kotlin.test 的 `(expected, message, block)` 簽名。修補只認「兩個引數且第二個是 lambda」(`len(args) == 2`),三個引數的情形漏掉。
5. 影響只有一行不擋的提醒,所以標 minor。

## 已驗主張(逐項附證據)

- **`_tg_present_args`**:我跑了三個呼叫端(check、assertNotNull、assertTrue)的 10 多種寫法,修後的行為都符合新規則。
  - `assertTrue({ r != null }())`、`assertTrue(list.any { it > 0 }, "m")`、JUnit 4 `assertTrue("m", r != null)`、`assertNotNull(map, message = "m")`、`assertTrue("m") { … }` 都沒被誤傷。
  - `assertNotNull(r, { it.v })`、`check(r != null, { "m" })`、`assertTrue(r != null, { "要有值" })` 修前被誤判成在驗值、整支漏報,修後正確列出。
  - 「最後一個引數以 `{` 開頭但其實是條件」的寫法,在這三個 API 沒找到。kotlin.test 的 `assertTrue("m", { … })` 由「第一個是字串常值」那條規則先處理。
  - `assertTrue(r != null, { r.v == 1 })` 修後會被列出,但 lambda 放在訊息位置、回傳 Boolean 無法編譯,不算真實寫法。
- **`st` 與 `kraw` 一一對應**:我用 30000 條隨機字串(含引號、三引號、反引號、`//`、`/*`、`${`、不成對括號)餵 `_tg_strip`,兩種模式的長度都等於原文長度,零不符。
- **`_tg_present_other` 新舊對拍**:我用 20000 條隨機本體比修前與修後,3032 筆有差異。抽看的都是預期差異:lambda 訊息、`expect<型別>`、`expect(x, { … })`。
  - 註解、字串、三引號、反引號、`x.check(`、`checkNotNull` 裡的假命中,兩版都不誤判。
  - 跨行 `check(\n…\n)`、換行後才 `{` 的 `expect(5)\n{ … }` 都對。
  - 括號沒配上時跳過。我把「沒配上就跳過」改成「當成配到結尾」再跑,結果跟原版相同,所以這條沒有可見的行為差,只是等價改壞。
- **效能是線性的**(`_tg_presence_only` 判讀秒數):
  - 交錯 `assertNotNull`/`check`:250 句 0.004、500 句 0.008、999 句 0.017。
  - 交錯 `expect {}`:999 句 0.003。
  - 2500 與 7500 句長本體沒有 check:0.006 與 0.020。
  - 深巢狀 `check(a(a(…)))` 1000 層 0.001;巢狀 lambda 1000 層 0.001。
  - 本體未配平的 check 搭 4000 行:0.024。
  - 1900 句 lambda 訊息的 `check`:0.028,修前 0.009,仍是同一量級。
- **tried 切段**:我拿 17 種輸入同時餵修前與修後的 `_choice_layer_tried_errs`,結果全部一致。這些輸入有只有 `->` 的三段、同時有 `→` 與 `->`、只有一個箭頭、空字串、`→→`、四段。這個改動是等價重構。
- **測試品質**:我挑了幾個合理的改壞去對照新增案例。
  - 拿掉 `args[-1].startswith("{")`:p17 到 p20 會紅。
  - 拿掉 `_TG_PRESENT_BLOCK` 那支:n24 會紅。
  - 拿掉 `len(args)==2` 那支:n23 會紅。
  - 交錯 999 句的案例能擋回平方級。
  - 沒有案例涵蓋 F1 的巢狀泛型與三引數寫法,以及括號沒配上的分支。

## 固定席筆記判定

派工詞說這次沒附固定席節點,照派工詞不逐條答。我自己翻了補丁:`test-guard.md` 新增的 PITFALL 行寫「交錯 999 句 check 是只切句的 160 倍」。我實測修後交錯 999 句約 0.017 秒,量級對得上,修補後已在 3 倍界線內。補丁沒有改到任何 `★INVARIANT★` 合約行。

## 修補三問

1. **原問題的修復效果**:有行為證據。
   - 平方級已消除,上面第 5 項的數字是線性的。
   - lambda 訊息不再被當成第二個條件。
   - `expect(x, { … })` 與單層泛型 `expect<Int>(…) { … }` 現在都認得。
   - 兩版對拍已確認這些案例修前紅、修後綠。
2. **修補處的正常、錯誤、相鄰路徑**:仍然成立。
   - 正常路徑:`check(r.v == 1)`、`expect(5) { … }`、EasyMock 的 `expect(x).andReturn(…)` 判法不變。
   - 錯誤路徑:括號沒配上、字串或註解裡的假命中,兩版都不誤判。
   - 相鄰路徑:`assertThat` 不經過 `_tg_present_args`,沒被牽動。
   - tried 切段與修前等價。
3. **新發現同一案例,修前與修後**:F1 的三種寫法修前修後都是「列出」(誤報),不是修補造成的。

總結:最高等級 minor。
