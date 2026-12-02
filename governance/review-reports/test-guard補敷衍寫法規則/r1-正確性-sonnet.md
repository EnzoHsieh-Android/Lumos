severity: major

以下用 importlib 載入 `scripts/lumos`,對 `_tg_functions`、`_tg_statements`、`_tg_split_expected`、`_tg_call_parts`、`_rg_bracket_map`、`_tg_ws_keep_strings` 造輸入實跑。結論是:有三個主要問題,照字面實作會漏掉核心案例、誤報或做不出來。

## C1 `tq/dangling-assert` 的「前一個非空字」照字面讀會漏掉 S1 的核心案例
severity: major
blocking: 是

失敗場景:
- 輸入是 `val result = sut.run()` 換行 `assertThat(result)` 換行 `assertEquals(1, n)`。
- 我在 `mbody` 實查,`assertThat` 前一個非空白字元是 `)`,不是行首、`{`、`;`。
- 「前一個非空字」照字面是文字流裡的前一個字元,不是「同一行裡 assertThat 之前只有空白」。
- 這樣讀,Kotlin 沒有分號,前一句幾乎都以 `)`、`}`、識別字或字串結尾,S1 要列的案例就不列了。
- 反過來,若實作者照「行首」讀成「assertThat 是該行第一個非空字」,下一行檢查又漏寫 `)`。`foo(` 換行 `assertThat(x)` 換行 `)`,或 `val m =` 換行 `assertThat(x)`,會被誤報。

建議改法:
- 判準寫成「assertThat 所在那一行,它之前只有空白;或同一行它之前最近的非空字是 `{` 或 `;`」。
- 下一行起的排除清單補上 `)`、`,`。
- 預期值表補一列:前一句以 `)` 結尾的 `assertThat(result)` 要列。
- 再補一列:跨行包在 `foo(` 換行 `assertThat(x)` 換行 `)` 裡的不列。

引句:「前一個非空字是行首、`{` 或 `;`(獨立成句,不是被當引數傳入)」

## C2 `tq/not-run` 第②條會誤報最後一句在 forEach、repeat、if 裡的測試
severity: major
blocking: 是

失敗場景:
- 輸入是 `@Test fun t() = runBlocking { items.forEach { assertThat(it).isEqualTo(1) } }`。
- 實跑 `sig` 以 `=runBlocking{` 開頭,最後一個斷言敘述是 `assertThat(it).isEqualTo(1)`,它後面只剩 `} }`。
- 照字面判法列 `tq/not-run`,但 `forEach` 回傳 Unit,`runBlocking` 回傳 Unit,JUnit 照跑。
- 同樣會誤報的還有 `repeat(3) { assertThat(x).isTrue() }`,以及沒有 else 的 `if (c) assertThat(x).isEqualTo(1)`。這些結構的值是 Unit,但「迄點之後只剩空白與 `}`」仍成立。
- 這是 AI 常寫的形狀,而且擋下後修法訊息會誤導人去改一支本來正常的測試。

建議改法:
- 要求最後那句的外層直接就是 `runBlocking {` 本體的最上層,也就是括號深度等於本體最外層,且前面沒有 `if`、`for`、`while`、`when`、`forEach`、`repeat` 這類包住它的結構。
- 預期值表補 `forEach`、`repeat`、`if` 三列不列。

引句:「那一句的迄點之後只剩空白與 `}`」

## C3 `tq/self-compare` 判法①宣稱靠 `_tg_split_expected` 切,但 `isSameAs` 切不出來,`containsExactly` 卻切得出來
severity: major
blocking: 是

失敗場景:
- 實跑 `assertThat(x).isSameAs(x)`,`_tg_split_expected` 回 `None`。它的 `_tg_split_chain` 只認 `isEqualTo`、`isSameInstanceAs` 和 `containsExactly*`。
- 照字面用它切,設計明列的 `isSameAs` 等於沒實作,預期值表又沒有 `isSameAs` 的列,測試抓不到。
- `assertThat(x).containsExactly(x)` 和 `expectThat(x).isEqualTo(x)` 反而切得出相同的預期與實際值,必須靠額外的名稱白名單攔掉。
- 同函式切不出具名 `message =`:`assertEquals(x, x, message = "m")` 切成預期 `x|tol=message = "m"`,和實際值不同,漏報。
- JUnit4 的 `assertEquals(x, x, 0.0)` 預期值帶 `|delta=`,也漏報。

建議改法:
- 判法①不再借 `_tg_split_expected`,改為自己對鏈尾環節取名稱。名稱和參數個數照白名單處理,`isSameAs` 要自己取參數。
- 預期值表補 `isSameAs` 要列、`containsExactly(x)` 不列、`expectThat(x).isEqualTo(x)` 不列。
- 在〈天花板〉寫明 `message =` 具名和容差參數會漏。

引句:「`_tg_split_expected(stmt, kotlin_test=kt)` 切出的預期與唯一一個實際值」

## C4 斷言被包在 assertAll、assertSoftly、assertThrows 裡時,四條規則全部看不到
severity: minor
blocking: 否

失敗場景:
- `_tg_statements` 的主迴圈切完一個斷言敘述後,位置直接跳到它的結尾。
- 所以 `assertSoftly { assertThat(x) }` 只會出一條外層敘述,裡面的 dangling 不判。
- `assertAll({ assertEquals(x, x) })` 或 `assertThrows<X> { assertThat(x) }` 同樣漏。
- 設計說「沿用既有斷言切法」,但〈天花板〉沒有列這一條。這是 JUnit5 與 Kotest 常見的包法。

建議改法:
- 在〈天花板〉補一條「包在另一個斷言呼叫裡的斷言不判」。
- 或讓 `_tg_statement_spans` 對 `assertAll`、`assertSoftly`、`assertThrows`、`assertFailsWith` 這類容器下鑽一層。

引句:「沿用 test-guard 的測試函式切法(`_tg_functions`)與斷言切法(`_tg_statements`、`_tg_split_expected`),不另開判讀」

## C5 四條規則的候選身分是「那一句」,但 `tq/not-run` 沒有那一句,而且①②可能同時命中
severity: minor
blocking: 否

失敗場景:
- ①是函式頭有 `private`,整個判法沒有任何一句敘述可取。
- `@Test private fun t() = runBlocking { assertThat(x).isEqualTo(1) }` 會同時命中①和②。
- 若實作者兩條都用 `k` 加固定字串或函式名,兩筆候選身分相同,放行一筆會連帶放行另一筆。
- 這違反設計自己寫的「放行其中一筆後其他規則照判」精神。

建議改法:
- 寫明 not-run 的身分:①用 `k + \x00 + "private"`,②用 `k + \x00 + 最後一句的原文比對文字`。
- 並補一列兩者同時命中時各自獨立放行。

引句:「四條新規則的身分一律是 `k + \x00 + 那一句的原文比對文字`」

## C6 `tq/mock-echo` 取「值」時行尾註解與分號會讓比對失效,表容量那句有兩種讀法
severity: minor
blocking: 否

失敗場景:
- 實查 `every { repo.get("a") } returns u // c` 取到的原文是 `u // c`,和斷言的預期值 `u` 不等,漏報。
- `every { r.load(3) } returns u; every { r.load(4) } returns w` 這一行取到 `u; every { … } returns w`,也漏報。
- 設計寫「超過的不進表」,括號又寫「這支函式的 mock 回聲不判」。一個是丟掉超出的筆數,一個是整支不判,兩種行為不同,S7 的 8000 筆 `just Runs` 測不到這個差別。
- 另外「值」的取法沒要求 `returns` 後有字邊界,`returnsMany` 會被當成 `returns` 加 `Many …`。

建議改法:
- 值的終點取 `mbody` 裡去掉尾端空白後的行尾,再從原文取到這個偏移。
- 遇到 `;` 就截斷。
- `returns` 要加字邊界。
- 表容量那句二選一寫清楚。

引句:「建 `{呼叫: 值}` 表,一支函式最多 `_TG_MAX_STMTS` 筆,超過的不進表(這支函式的 mock 回聲不判,不丟例外)」

## C7 `tq/mock-echo` 只認「預期在前、實際在後」,反過來寫的漏報
severity: minor
blocking: 否

失敗場景:
- `assertEquals(repo.load(1), user)` 或 `assertThat(user).isEqualTo(repo.load(1))` 是預期與實際寫反的同一種回聲。
- 設計只拿實際值查表,這兩種寫反的都漏報。
- AI 在 kotlin.test 和 Truth 之間搬運時,寫反很常見。
- 〈天花板〉沒列。

建議改法:
- 兩個引數各查一次表,只要一邊在表裡、另一邊等於表裡的值就列。
- 或在〈天花板〉寫明。

引句:「斷言 `assertEquals(值, 呼叫)`、`assertThat(呼叫).isEqualTo(值)`、`呼叫 shouldBe 值`」

## C8 `tq/not-run` 第②條的條件只看有沒有 `org.assertj` 的 import,Truth 與 AssertJ 並用時誤報
severity: minor
blocking: 否

失敗場景:
- 檔案為了 `assertThatThrownBy` 而 import `org.assertj`,但 `assertThat` 其實來自 Truth 的 `com.google.common.truth.Truth.assertThat`。
- Truth 的 `isEqualTo` 回傳 Unit,`runBlocking { assertThat(x).isEqualTo(1) }` 的型別是 Unit,JUnit 照跑。
- 照字面只看 `org.assertj` 前綴,會誤報。

建議改法:
- `assertj` 欄位改成「檔案 import 的是 `org.assertj.core.api.Assertions.assertThat` 或 `Assertions.*`,或是 `Assertions.assertThat` 的全名呼叫」。
- 並要求沒有其他 `assertThat` 的 import。

引句:「Kotlin(`java` 為假)、`assertj` 為真、`sig` 以 `=runBlocking{` 或 `=assertThat(` 開頭」

另外,`head_s` 的取法我也驗過,`@Test private fun`、`@Test` 與 `private` 分行、`@DisplayName("private keys")` 帶字串等案例都符合預期值表。只有 `private @Test fun` 同行順序顛倒時,`_tg_functions` 根本找不到那支函式,屬既有限制,不算新問題。

臨時目錄已用派工詞給的那一行刪除。

最嚴重 severity:major;blocking 共 3 條
