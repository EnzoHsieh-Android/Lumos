severity: major

我用 importlib 載入 `scripts/lumos`,實跑了計劃會沿用的現有零件:`_tg_functions`、`_tg_statements`、`_tg_split_expected`、`_tg_ws_keep_strings`、`_tg_rb_chain`。四條新規則本身還沒實作,所以規則行為(B1、B2、B4)是用計劃字面加上這些零件的實測輸出推出來的。深層巢狀(2 萬層大括號)、8000 筆 stub、9 萬個空行的效能都沒問題,沒有可報的。

紅燈版鏈照 `_TG_SINGLE_VERSION_RULES` 跳過六條,我沒找到被吞的案例。鏈只處理分岔點沒有的新測試,這種測試在分岔點 prev 為 None,新規則一定會判推送版。

## B1 `tq/not-run` ②只看最後一句在不在尾端,巢狀 lambda 裡的斷言會誤列
severity: major
blocking: 是

照字面實作會誤列。條件是「最後一句 AssertJ 鏈,迄點之後只剩空白與 `}`」,沒限制那一句在 `runBlocking { }` 的第一層。下面這幾種斷言都在內層 lambda 或區塊裡,後面也只剩 `}`,所以都符合條件:
```kotlin
@Test fun t() = runBlocking {
    items.forEach { assertThat(it).isEqualTo(1) }
}
```
類似的還有 `repeat(3) { assertThat(x).isEqualTo(1) }` 和 `if (c) { assertThat(x).isEqualTo(1) }`。這些寫法 `runBlocking` 的最後一個運算式是 `forEach`、`repeat` 或無 else 的 `if`,型別是 Unit,JUnit 會正常執行。計劃卻會把它們列成「JUnit 會靜默略過」。`forEach` 包斷言在 AssertJ 測試裡很常見。S4 的不列案例沒有這一類。

建議改法:用 `_rg_bracket_map` 要求那一句的深度等於 `runBlocking {` 本體的第一層(它前一個非空字是 `{` 或敘述邊界,不在其他括號內)。S4 補 `forEach { assertThat(it)… }`、`repeat`、`if` 三個不列案例。

引句:「那一句的迄點之後只剩空白與 `}`」

## B2 `tq/dangling-assert` 的「前一個非空字」兩種讀法都出錯
severity: major
blocking: 是

「前一個非空字是行首、`{` 或 `;`」有兩種讀法。
- **字元讀法**(前一個非空白字元是 `{` 或 `;`):Kotlin 不寫分號,常見版面是
  ```kotlin
  val result = sut.run()
  assertThat(result)
  assertEquals(1, n)
  ```
  前一個字元是 `)`,不符合,S1 的主案例判不到。
  - 同樣漏判的還有前一句以 `}` 結尾,以及 `org.assertj.core.api.Assertions.assertThat(x)` 這種全名寫法(前一個字元是 `.`)。
  - 只有 Java 的 `;` 和函式開頭的 `{` 判得到。
- **版面讀法**(`assertThat` 是該行第一個 token):判得到上面的主案例,但會誤列跨行的續行。
  ```kotlin
  val subject =
      assertThat(x)
  subject.isEqualTo(1)
  ```
  還有 `listOf(\n assertThat(a),\n assertThat(b)\n)` 的最後一個引數。這幾種的右括號後面,同一行沒有東西,下一行起第一個非空字是 `)` 或識別字,不在排除表裡,所以會被列。

建議改法:寫明讀法。例如「`assertThat` 之前同一行只有空白,而且上一個非空白字元不是續行字元(`=`、`,`、`(`、`->`、運算子、`&&`、`||`、`?:`);或前一個非空字元是 `{` 或 `;`」。S1 補 Kotlin 無分號、前一句以 `)` 結尾的正例,和 `val s =\n assertThat(x)` 的反例。

引句:「前一個非空字是行首、`{` 或 `;`(獨立成句,不是被當引數傳入)」

## B3 `tq/self-compare` 沿用 `_tg_split_expected`,它的實際行為跟計劃列的清單不同
severity: minor
blocking: 否

實測 `_tg_split_expected` 的結果:
- `assertThat(x).isSameAs(x)` 回 None。計劃列了 `isSameAs`,照用這個函式就永遠判不到。
- `assertThat(x).containsExactly(x)` 會被切出預期與實際。計劃寫「`containsExactly…` 不判」,實作要自己擋。
- `assertThat(x).isEqualTo(x).isNotNull()` 也切得出來,它找的是鏈上任何一環,不是計劃寫的「最後一環」。
- `assertEquals(x, x, message = "m")` 在 kotlin_test 下第三個參數被當成容差(預期變成 `x|tol=message = "m"`),所以判不到。
- 多行斷言裡夾 `// 註解` 時,`_tg_ws_keep_strings` 壓成一行後,註解把後面的 `x)` 吃掉(`'assertEquals(x, // exp x)'`),比自己判不到。

建議改法:規則自己限定函式名與位置,不要把「能不能切出預期值」當成「該不該判」。S2 補 `isSameAs`、`containsExactly` 不判、`message =` 三引數、行內註解四個案例。

引句:「或 `assertThat(…)` 鏈的最後一環是 `isEqualTo`、`isSameAs`、`isSameInstanceAs`」

## B4 `tq/mock-echo` 的 stub 表在幾種寫法下取值不準
severity: minor
blocking: 否

- **值取到同一行結尾**:`returns` 後到行尾包含 `;` 後面的內容與行尾 `// 註解`(原文取字不剝註解)。
  - `every { a } returns x; every { b } returns y` 這種一行兩個 stub,第一個的值會吞掉第二個。
  - `returns listOf(` 跨行時值只剩 `listOf(`。
  - 這些都是漏報,不會誤報。
- **同一個呼叫被覆蓋**:`{呼叫: 值}` 表沒說同一個呼叫 stub 兩次(`returns a`,之後 `returns b`)取哪個,只取一個值會漏掉另一個。
- **超過上限的處理自相矛盾**:「超過的不進表」是只截斷,「mock 回聲不判」是整支不判。
- **`returnsMany` 之類**:`returns` 要有字界,否則 `returnsMany listOf(a)` 會被當 `returns`。
- **`assertSame(user, repo.load(1))`**:沒列進斷言清單,漏報。

建議改法:值用括號配對到敘述結尾(`;`、換行且深度 0、`andThen`)。表用 `{呼叫: {值…}}`。超過上限明寫「只截斷」。`returns` 加 `\b`。

引句:「建 `{呼叫: 值}` 表,一支函式最多 `_TG_MAX_STMTS` 筆,超過的不進表(這支函式的 mock 回聲不判,不丟例外)」

## B5 候選身分在沒有「那一句」的情況下沒定義
severity: minor
blocking: 否

`tq/not-run` ①(`private`)沒有斷言敘述可取。同一支函式同時命中 ① 和 ② 時是一筆還是兩筆也沒寫。放行指紋依賴身分,實作者要自己發明,之後改動會讓放行失效。`tq/self-compare` ② 的 `assertTrue(true)` 有句,但仍沒說同一支函式命中 ① 與 ② 時,身分怎麼區分。

建議改法:不判 `private` 時用 `k + \x00 + "private"` 這類固定字樣。②用 `k + \x00 + 最後一句原文`。兩種都有時各列一筆。

引句:「四條新規則的身分一律是 `k + \x00 + 那一句的原文比對文字`,同一支函式裡同一句第 n 次出現給 `nth=n`」

## B6 `head_s` 靠的函式名定位有兩個漏洞,`private` 會漏判
severity: minor
blocking: 否

`file: `scripts/lumos:56075`` 的 `_TG_NAME_RE.search(lines[k])` 在**未剝註解與字串的原文行**上找 `fun 名(`。實測:
- `@Test` 與 `private fun t()` 之間夾一行 `// was: fun helper(x) before`,函式鍵變成 `A.helper`,decl 指向註解行,`head_s` 在註解行就結束,看不到後面的 `private`。
- `@Ignore("fun a(b)")` 也一樣,鍵變成 `A.a`。
- 修飾詞寫在註記行**之前**(`private\n@Test fun t()`)也漏判。這是合法 Kotlin,但 `head_s` 從註記行起算。

這些都是漏報,不是誤報,罕見。

建議改法:`head_s` 改在剝過字串與註解的文字上找名字,或至少讓 `private` 偵測也看註記行之前的同層修飾詞。

引句:「`head_s`(剝過字串的文字,從這支函式最上面那個註記行到函式名為止,含中間的獨立行)」

最嚴重 severity:major;blocking 共 2 條

我跑完已刪除臨時目錄。
