severity: major

## C1 `tq/not-run` 把 `= runBlocking { assertEquals(...) }` 判成沒被跑,但這種寫法 JUnit 會跑
severity: major
blocking: 是

照字面實作會對常見的合法測試誤報,預期值表的壞例本身就是錯的。

- Kotlin 單一運算式本體的回傳型別,由 lambda 最後一個運算式決定。
- `assertEquals`(kotlin.test、JUnit)回傳 Unit,所以 `fun t() = runBlocking { assertEquals(1, n) }` 推出來是 Unit,JUnit 會跑。
- 真正不會跑的是最後一個運算式非 Unit 的情況,例如 `= runBlocking { sut.go() }`(回傳值)、`= runBlocking { assertThat(x).isEqualTo(1) }`(回傳 AbstractAssert)。
- 預期值表 S4 第一列要求列 `tq/not-run`,等於要求對最常見的寫法誤報,而且測試 `t_tq_guard_not_run` 會把這個錯固化。
- 這台機器沒有 kotlinc,我沒能實編確認。這是依 Kotlin 型別推斷規則與 `Assert.assertEquals` 回傳 void 判斷的。
- 「沒寫 `: Unit`」這個條件還會誤報 `= runBlocking<Unit> { foo() }`。實跑 `sig` 是 `=runBlocking<Unit>{foo()}`,不含 `:Unit`。
- 反向漏報:`@Test fun t() = assertThat(x).isEqualTo(1)` 這種表達式本體回傳 AbstractAssert,同樣不會被跑,字面規則只認 `runBlocking`,不會列。

建議改法:
- 預期值表 S4 第一列改成「本體最後一個運算式不是 Unit 的才列」。
- 判不出最後運算式型別時不列,或另開提醒。
- 壞例改成 `= runBlocking { sut.go() }` 與 `= runBlocking { assertThat(x).isEqualTo(1) }`。
- 把 `runBlocking<Unit>` 與 `: Unit` 都列入好例。

引句:「| S4 | `@Test fun t() = runBlocking { assertEquals(1, n) }` | 列 `tq/not-run` | 依據來源(JUnit 不能有回傳值) |」

## C2 `tq/not-run` 的「看宣告行原文判 private、回傳型別」會撞上反引號名稱,而且 Java 不會偵測非 void 或非 private 的問題
severity: major
blocking: 是

實跑 `_tg_functions` 的結果:

- `annot` 已剝掉修飾詞,`private` 要靠 `raw` 第一行。
- 宣告行可以是 `@Test fun \`private keys stay hidden\`() {…}` 這種名稱含 private 的寫法。照字面對宣告行原文做 `\bprivate\b` 比對會誤報。要限定在名稱之前的那段,而且要避開反引號區段,規格沒寫。
- Kotlin 的 `private` 可以出現在註記同一行,也可以出現在下一行。下一行時 `raw` 第一行是 `private fun t() {…}`,比對得到,但要求得涵蓋這兩種。
- `_TG_NAME_RE` 對 Java 只認 `void` 開頭,所以 `@Test public String t2()` 根本不會被 `_tg_functions` 收錄。「Java 的 private」只能偵測 `private void`。
- 規格閘綁定到這種非 void 的 Java 測試時會變成「找不到綁定測試函式」,直接落入 S15 的硬擋(同 P1)。
- `_TG_TEST_ANNS` 還包含 `TestFactory`、`TestTemplate`、`ParameterizedTest`、`Theory`。`@TestFactory fun gen(): Stream<DynamicTest>` 的 `sig` 是 `:Stream<DynamicTest>=...`,合法但回傳非 Unit。規格若以「宣告了非 Unit 回傳」判定會誤報,必須限定只對 `@Test`、`@ParameterizedTest`、`@RepeatedTest` 判。

建議改法:
- 規格寫明:判 private 只看名稱之前、反引號之外的修飾詞。
- 回傳型別只對 `@Test` 類註記判,排除 `@TestFactory`、`@TestTemplate`。
- Java 規則寫成「`_TG_NAME_RE` 目前找不到非 void 的 Java 測試」,並說明處理方式(例如擴 regex,或明講不抓)。

引句:「| 測試根本沒被跑:`@Test fun t() = runBlocking { … }` 沒寫 `: Unit`、`@Test private fun` | `tq/not-run`(新) | 沒有 | 兩處都判(只 Kotlin;Java 的 private 也算) |」

## C3 `tq/self-compare`「恆真也算」若重用 `_tg_const_stmt`,會把引數順序寫反的正常斷言誤報
severity: major
blocking: 是

`_tg_const_stmt` 判的是「實際值(actual)是常值」,不是「跟自己比」。我實跑的結果:

- `assertEquals(sut.compute(), 3)` 為 True。
- `assertEquals(sut.total(), 15)` 為 True。
- `assertThat(3).isEqualTo(sut.compute())` 為 True。
- `assertThat(3, equalTo(sut.f()))` 為 True。
- `assertEquals(1, 2)`(必紅,不是恆真)也是 True。
- 反例 `assertThat(sut.f()).isEqualTo(3)` 為 False。

Kotlin 新手與 AI 常把 expected 與 actual 寫反。這種斷言仍有驗證力,被標成 `tq/self-compare` 就是誤報。

規格只在表裡寫「(恆真也算)」,沒說要重用 `_tg_const_stmt`。照字面最省力的實作就是重用它,而 test-guard 內部用它做「前後計數比較」時沒有這個問題。

另有兩類誤報,規格也沒排除:
- `assertEquals(f(x), f(x))`、`assertTrue(a.equals(a))`、`assertEquals(user, user)`。這是冪等性、determinism、equals 反身性的合法測試。字面「兩邊文字相同」會一律列。
- `try { sut.run(); fail("x") } catch (e: IllegalStateException) { assertTrue(true) }`。這個舊寫法裡 `assertTrue(true)` 只是占位,實測 `_tg_const_stmt` 會對它回 True。

建議改法:
- self-compare 分兩個明確判法:字面兩側正規化後相同且不含呼叫,或 `assert(True|False)` 這類零變數恆真。
- 不要重用 `_tg_const_stmt` 的「實際值是常值」。
- 預期值表加一列 `assertEquals(sut.total(), 15)` 不列,以及一列有呼叫的相同文字(例如 `assertEquals(f(x), f(x))`)的處置。

引句:「| 斷言比自己:`assertEquals(x, x)`、`assertThat(x).isEqualTo(x)` | `tq/self-compare`(新) | `assertTrue(true)` 這種恆真只在「斷言變弱」比較改動前後時算 | 兩處都判(恆真也算) |」

## C4 `tq/dangling-assert` 沒定義「單獨成句」,照 `_tg_statements` 現況會對 trailing-lambda 與非 `assertThat` 的斷言誤報
severity: major
blocking: 是

實跑 `_tg_statements`,以下輸入的敘述只剩呼叫頭,後面接的 `{}`(或中綴)沒有被當鏈:

- assertk:`assertThat(r) { it.isEqualTo(1) }` 得到 `['assertThat(r)']`。
- Strikt:`expectThat(r) { isEqualTo(1) }` 得到 `['expectThat(r)']`。
- Kotest:`assertSoftly(r) { r.a shouldBe 1 }` 得到 `['assertSoftly(r)', …]`。
- `assertThat(x) isEqualTo 1` 得到 `['assertThat(x)']`。
- `assertThat(x)\n  ?.isEqualTo(1)`,`_TG_CHAIN` 只認 `\s*\.`,不認 `?.`。
- Hamcrest 的 `assertThat(x, equalTo(1))` 與 `assertThat("msg", x, matcher)` 也是「沒接鏈」的單一敘述,但是完整合法斷言。

「`assertThat(result)` 單獨成句」若實作成「敘述 == 呼叫頭、後面沒有鏈」,上面全是誤報(P5 同意)。

另外,`assertThrows<IOException> { sut.read() }` 的敘述被切成 `assertThrows<IOException> { sut.read()`,少一個右大括號。這是既有的切法瑕疵,但若新規則用「敘述結尾是否為 `)`」之類判斷,會因此誤判。

建議改法:規格寫明判準:
- 只對名稱在 {assertThat, expectThat, assertWithMessage…} 的呼叫判。
- 且恰好 1 個引數。
- 且呼叫右括號後下一個非空字元不是 `.`、`?.`、`{`、中綴識別字。
- 預期值表補 assertk trailing-lambda、Strikt 區塊、Hamcrest 雙引數三列「不列」。

引句:「| 斷言開頭沒接判斷:`assertThat(result)` 單獨成句 | `tq/dangling-assert`(新) | 沒有 | 兩處都判 |」

## C5 規格閘新道「找不到/切不出」一律硬擋,把既有條款綁定放行的常見命名情況擋死,而且沒有放行出口
severity: major
blocking: 是

照字面實作時,`_redbase_find_one` 與 `_redbase_read_one` 會回這些原因,範圍 5 都歸到「判不了」,新計劃擋下:

- 「測試名在不只一支檔裡」。例如 `src/test` 與 `src/androidTest` 同名,或多模組同名。
- 「同一支檔裡同名函式不只一個」。例如 `@Nested` 內層類別同名,或 `_tg_functions` 的 `#2` 多載。
- 「切不出這支函式」。Kotest、JUnit 3、Spek,P1 已報。
- 「測試檔被 git 忽略」、「git 判不了」、「不是合法 UTF-8」。

這些在既有條款綁定那一道都已被接受(`_spec_gate_clause_part` 已通過才會走到新道)。

- 規格閘 `_spec_gate_front` 的順序是條款綁定、預期值表、`_spec_gate_prepare`,新道在其後。新增的硬擋會讓以前綠的新計劃變 rc 1。
- S15 只寫「擋並寫明原因」,沒有任何出口:`lint-waive` 只對 `tq/*` 候選有指紋,這裡的「判不了」沒有指紋可放。
- 只能改測試名。同名撞名的專案無法繞過。

建議改法:
- 區分「檔讀不了/括號不平(擋)」與「撞名、切不出(新計劃印 ⚠ 並標明這支沒查)」。
- 或給「判不了」一條可放行的候選,例如 `tq/unparsable` 同一套指紋。
- 在 S15 與預期值表補「同名撞名」一列的預期。

引句:「5. 判不了照實講:測試檔讀不了、括號配不平(test-guard 判 `tq/unparsable` 的同一套)、找不到綁定測試函式時,新計劃擋下並寫明原因,舊計劃印 ⚠;沒有 traceback。」

## C6 規格閘「綁定測試被停用:一律判」會把每個帶 `@Config(minSdk=…)` 或 `@Before` 內 `assume*` 的 Robolectric 檔的綁定測試擋下
severity: major
blocking: 是

`_tg_test_hits` 的判法:

- `_TG_SKIP_ANN_RE` 命中 `@Disabled\w*`、`@Enabled(On|If|For)\w*`、`@SdkSuppress`、`@FlakyTest`。
- `_tg_config_range_skip` 認任何 `@Config(... minSdk|maxSdk =)`。
- `_TG_ASSUME_RE` 認 `assumeTrue(...)` 等。
- 擁有者不在測試函式範圍(`@Before`、`companion`、類別註記)時,身分是 `檔:<路徑>`。

這套規則設計給 test-guard「只在新增時擋」,因為既有合法用法很多。規格把它改成對綁定測試「一律判」(含類別層級):

- 同檔任何一支不相關的 `@Before fun setUp() { assumeTrue(...) }` 或類別層級 `@Config(maxSdk=…)`,會讓該檔每一支綁定測試都命中。
- `@Config(minSdk = 21)` 是常態寫法,不是停用。
- 同檔有 `@Ignore` 掛在另一個類別上時也一樣(owner 是 `檔:path`)。

建議改法:
- 規格閘只認「綁定測試函式自己」的 `@Ignore`/`@Disabled`/`@Enabled*`,不看 `檔:` 層級。
- 或把 `@Config` 與 `assume*` 排除,只保留明確停用註記。
- 預期值表補:同檔別的類別有 `@Ignore`、`@Config(minSdk)` 兩列,寫出預期。

引句:「| 綁定的測試被停用:test-guard 跳過標記認得的全部寫法(`@Ignore`、`@Disabled`、`@Enabled*`、`@SdkSuppress`、`@FlakyTest`、`@Config(minSdk/maxSdk)`、`assume*()`,含類別層級的跳過) | `tq/skip-added` | test-guard 只在這次新加時擋 | 規格閘綁定測試一律判 |」

## C7 `tq/mock-echo` 只認 `assertEquals(a, b)` 字面形狀,漏掉鏈式;`every { … } returns` 的判法沒寫清楚
severity: minor
blocking: 否

實測 `_tg_statements` 對 `every { repo.load(1) } returns user` 後接 `assertThat(repo.load(1)).isEqualTo(user)`,給出完整敘述 `assertThat(repo.load(1)).isEqualTo(user)`。字面規則「`assertEquals(user, repo.load(1))`」若只針對 `assertEquals` 形狀,這種鏈式寫法與 `expectThat(...)`、`shouldBe` 會漏。

- 規格〈天花板〉第 3、6 條只承認變數轉手與 Mockito。
- 另外沒寫 `coEvery`、`every { … } answers`、`returnsMany` 是否算。

建議改法:規格明說判法範圍是「stub 呼叫文字 == 被斷言的實際值文字」,涵蓋 `assertEquals`、`assertThat(...).isEqualTo`、`shouldBe` 三種;補預期值表一列鏈式。

引句:「3. mock 回聲只抓字面完全一樣的;經過變數轉手的抓不到。」

## C8 預期值表 S9 的反例本身不是測試函式
severity: minor
blocking: 否

S9 的「同檔沒綁的測試 `fun other() { }` 空本體」沒有 `@Test` 註記。`_tg_functions` 只收 `_TG_TEST_ANNS` 的函式,所以它根本不會被切出來,條款 S9 變成恆真。

建議改成 `@Test fun other() { }`。

引句:「| S9 | 同檔沒綁的測試 `fun other() { }` 空本體 | 不報 | 〈範圍〉第 2 項只判綁定的 |」

## C9 新道插入點沒說清楚是否在 `_spec_gate_twoway_gate` 之前或之後;風險低有雙重 ✗ 輸出的可能
severity: minor
blocking: 否

`_spec_gate_front` 現況順序是 `_spec_gate_prepare`、`_spec_gate_twoway_gate`(風險低,可能已 `return 1`)、`--no-run` 提早收。

- 規格寫「`_spec_gate_prepare` 之後、`--no-run` 提早收之前」,兩種位置都符合。
- 若放在 twoway 之前,風險低且綁定測試同時命中「沒斷言」,會印兩段 ✗。
- 放在之後,twoway 失敗時新道不印,作者要修兩輪。
- 另外風險高原本是「紅綠只印不擋」。新道「不分風險高低」會讓風險高也 rc 1。這是設計意圖,但規格閘 docstring 與 `規格閘` 筆記「rc:擋下 1」的措辭要同步。

建議改法:明寫位置(建議在 twoway 之前,讓兩段 ✗ 一次看完),並補一條條款釘住 rc 與輸出順序。

引句:「2. 規格閘多一道「綁定測試寫法」(插在 `_spec_gate_prepare` 之後、`--no-run` 提早收之前,`--no-run` 也跑:只讀靜態檔不跑測試;不分風險高低)」

我沒動 repo 檔,也沒建臨時目錄,不需要刪除。

最嚴重 severity:major;blocking 共 6 條
