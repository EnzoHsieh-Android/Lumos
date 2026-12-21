severity: minor

以下每條 finding 的修前與修後結果都一樣,所以都不是這輪修補造成的回歸。我沒有改 repo 任何檔。重現用的檔放在 `/tmp/lumos-seat-work/code-決定分類與等價證據與有值斷言/世界-sonnet/`:`new.py` 是修後 `a3ca13ce` 的 `scripts/lumos`,`old.py` 是修前 `61205837` 的,`h.py`、`t1.py`、`t2.py` 是重現腳本。重現的做法是用 `importlib` 載入兩份,再呼叫 `_tg_functions`、`_tg_statement_spans`、`_tg_presence_only`、`_choice_layer_tried_errs`。這輪動到的 `_tg_present_other` 在 `_tg_presence_only` 裡面執行,所以我用整支測試判讀來比對修前修後。

### F1 Java 的 JUnit 5 `() -> "訊息"` 沒被當訊息,而 r3 修補聲稱已涵蓋 Supplier 訊息
severity: minor
blocking: 否
引句:「最後一個是字串常值、lambda `{ … }`(JUnit 5 的 `Supplier<String>` 訊息、Kotlin `check` 的 `lazyMessage`)或具名 `message =`/`lazyMessage =` 的拿掉最後一個」
依據: repro: `python3.14 t1.py`
```
Java JUnit5 Supplier lambda: 修前=False 修後=False   # assertNotNull(r, () -> "要有值");
Java assertTrue Supplier:    修前=False 修後=False   # assertTrue(r != null, () -> "要有值");
```
來源:https://docs.junit.org/current/api/org.junit.jupiter.api/org/junit/jupiter/api/Assertions.html(目錄列有 `assertNotNull(Object, Supplier<String> messageSupplier)`、`assertTrue(boolean, Supplier<String> messageSupplier)`)
歸因:有證據的原有漏查
1. 寫法:Java 的 JUnit 5 Supplier 寫成 `() -> "…"`,不是 `{ … }`。
2. 我們判成:兩個引數,不算只檢查有值,漏報。
3. 應判成:最後一個引數是 `() ->` 開頭的 lambda 或方法參照時,也當訊息拿掉,判為只檢查有值。
4. 目前的修補只涵蓋 Kotlin 的大括號寫法。Java 是 JUnit 5 的主要使用場景。計劃那句寫「JUnit 5 的 Supplier」,字面比實際涵蓋範圍大。

### F2 JUnit 4 的訊息只認字串常值,串接與常數訊息會漏報;Hamcrest 三引數與 AssertJ `as()` 也漏
severity: minor
blocking: 否
引句:「訊息引數先拿掉:兩個引數而第一個是字串常值(JUnit 4)取第二個」
依據: repro: `python3.14 t1.py`
```
JUnit4 非字面訊息(串接): 修前=False 修後=False   # assertNotNull("user " + id + " 要有值", r);
JUnit4 常數訊息:         修前=False 修後=False   # assertNotNull(MSG, r);
Hamcrest 3 引數 reason:  修前=False 修後=False   # assertThat("要有值", r, notNullValue());
AssertJ as():            修前=False 修後=False   # assertThat(r).as("要有值").isNotNull();
AssertJ describedAs:     修前=False 修後=False
AssertJ withFailMessage: 修前=False 修後=False
```
來源:https://hamcrest.org/JavaHamcrest/javadoc/2.2/org/hamcrest/MatcherAssert.html(`assertThat(String reason, T actual, Matcher<? super T> matcher)`)
AssertJ 的 `as`/`describedAs`/`withFailMessage` 沒取到文件頁面(`assertj.github.io/doc` 與 `docs.assertj.dev` 都沒有這段),屬於我記憶中的 API,⚠ 未經文件頁面逐字驗證。
歸因:有證據的原有漏查
1. 寫法:Hamcrest 的 reason 放第一個,AssertJ 的描述放在斷言節點之前。
2. 我們判成:不是有值斷言,漏報。
3. 應判成:Hamcrest 三引數去掉第一個引數後判;鏈上的 `as`、`describedAs`、`withFailMessage`、`overridingErrorMessage` 跳過不判。
4. 計劃第 16 點②③只列兩引數形式與純 `is*` 鏈。因為只提醒、不擋,所以是 minor。

### F3 沒被切句認成斷言的比對寫法,會讓「其他都只檢查有值」誤判成立
severity: minor
blocking: 否
引句:「其他呼叫(`verify…`、`assertEquals`、`assertAll`、`fail`、`expectThat`、`awaitItem` 等)一律不算有值」
依據: repro: `python3.14 t1.py`
```
Kotest 光寫 should:  修前=True 修後=True   # assertNotNull(r) + r.size should beGreaterThan(3)
Kotest should haveSize: 修前=True 修後=True
AssertJ BDD then:    修前=True 修後=True   # assertNotNull(r); then(r.getV()).isEqualTo(1);
Spring andExpect:    修前=True 修後=True   # mockMvc.perform(get("/x")).andExpect(status().isOk()).andExpect(jsonPath("$.id").value(1));
WebTestClient expectStatus: 修前=True 修後=True
RestAssured then:    修前=True 修後=True
Mockito BDD should:  修前=True 修後=True   # then(repo).should().save(r)
Awaitility until:    修前=True 修後=True
expect(5, "m", { r.size })  修前=True 修後=True
expect(5, block = { r.size }) 修前=True 修後=True
@Test(expected = IllegalStateException.class) + assertNotNull(r): 修前=True 修後=True
```
`r.size should beGreaterThan(3)` 這行的切句結果是 `spans: ['assertNotNull(r)']`,也就是這行根本沒被切成句。原因是 `_TG_INFIX_RE` 要求 `should` 後面緊接大寫字母。所以計劃第 16 點寫的「光寫 should」只有同一行另有 `should[A-Z]` 字樣時才看得到。
來源:
- Spring 的 `andExpect`:https://docs.spring.io/spring-framework/reference/testing/mockmvc/hamcrest/expectations.html
- kotlin.test 的 `expect(expected, message, block)` 簽名:`JetBrains/kotlin` 的 `libraries/kotlin.test/common/src/main/kotlin/kotlin/test/Assertions.kt`(raw.githubusercontent.com)
- 其餘(`then`、`.expectStatus`、`should` 比對器、`expected=` 註解)來自我記憶中的 API,沒有取到文件頁面,⚠ 未驗證。
歸因:有證據的原有漏查
1. 這些寫法都在比對值,我們判成「只檢查有值」,誤報。
2. 應判成不列。補法:`_TG_ASSERT_RE` 加 `then(`、`.and?Expect\w*(`、`.expect\w+(`;切句加光寫 `should` 後接比對器;`expect` 的呼叫另認三引數與 `block =` 具名引數;`@Test(expected=…)` 不列。
3. 這輪新加的 `expect(x, { … })` 與 `expect<T>(…) { … }` 判對了,但 `expect(5, "m", { … })` 和 `expect(5, block = { … })` 同一個函式的其他簽名仍漏。
4. 這幾種是 Spring、RestAssured 和 Kotest 的常見寫法,只提醒不擋,所以是 minor。

### F4 `tried` 的相等比對去掉所有空白,空白不同的輸出會被收為等價證據
severity: minor
blocking: 否
引句:「而且改壞前與改壞後那兩段去掉空白後相同(等價就是改壞前後看不出差別,兩段寫的結果不同那組就是反證」
依據: repro: `python3.14 t2.py`
```
修前 " a " → "a" → " a " []
修後 " a " → "a" → " a " []
修前 "a b" → "ab" → "a  b" []
修後 "a b" → "ab" → "a  b" []
```
`[]` 代表通過。輸入 `" a "` 在改壞前得到 `"a"`、改壞後得到 `" a "`。這正是 `trim()` 被拿掉的變異,明明是反證,卻被當成等價收下。
來源:變異測試對等價變異的定義是可觀察輸出相同,空白屬於可觀察輸出。我沒查到 PIT 或 Stryker 的文件頁面,只有這個定義,⚠ 沒有引用頁面。
歸因:有證據的原有漏查
1. 判成:通過。應判成:至少在引號內的內容不能去空白,例如先只對引號外的空白做正規化。
2. 不影響擋放,只影響人看到的「建議等價」可信度。

### 已知天花板對照
這些不報成 finding,只說明世界上有多常見:
- `softly.assertAll()`、`assertSoftly { }`、`SoftAssertions.assertSoftly(...)`:AssertJ 與 Kotest 的標準用法,這幾種整支都漏報。在我試的 `softly.assertThat(r).isNotNull(); softly.assertAll();` 上,修前修後都是 False。
- Truth 的 `assertWithMessage("x").that(r).isNotNull()`、`expect.that(r).isNotNull()`:修前修後都是 False(漏報)。
- Strikt 的 `expectThat(r).isNotNull()`:計劃明寫 `expectThat` 一律不算有值。
- Kotlin 標準庫的 `assert(r != null)`、Kotest 的 `shouldNotBeBlank()`:修前修後都是 False。`shouldNotBeBlank` 我沒取到文件頁面,Kotest 核心比對器頁面只列到 `shouldBeBlank`,⚠ 未驗證。
- `assertTrue(list.size > 0)`:同樣漏報。
- `x.shouldNot(beNull())`、`require` 當前置條件:天花板已寫。
- `tried` 只驗得出一組輸入、不證明等價:計劃已寫。我沒查到 PIT、Stryker、mutmut 對等價變異有記錄「輸入 → 前 → 後」三段的格式。它們靠註解或註解式標記(例如 Stryker 的 `// Stryker disable once`,我記得是這樣,⚠ 沒查頁面),本質上只留自由文字理由。所以三段式比它們的證據更結構化,但仍是單一輸入的相等,不是等價的證明。

### 已查、沒發現問題的
- 修補本身的行為:
  - `check(r != null, { "m" })` 與 `check(r != null) { "m" }` 兩種寫法都判對。
  - `expect(5, { r.size })` 與 `expect<Int>(5) { r.size }` 判為在比對值。
  - 括號沒配上時的 `close is None` 不會當成驗值。
- kotlin.test 的 `expect(expected, block)` 兩引數形式與 `assertNotNull(actual, message)` 判對。
- `assertTrue(r != null) { "…" }` 的尾隨 lambda 沒被當成第二個條件,判對。
- `assertThrows`、`verify` 判成非有值,方向保守。
- `tried` 的 `→` 優先、`->` 後備的切法與 `"a" → "A" → "a"` 被擋,都判對。

總結:最高等級 minor。
