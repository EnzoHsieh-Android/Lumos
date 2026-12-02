severity: major

我用 importlib 載入 `/Users/enzo/harness/lumos-test-smell/scripts/lumos`,對 `_tg_functions`、`_tg_statements`、`_tg_split_expected`、`_tg_tautology`、`_tg_class_at`、`_rg_bracket_map` 造輸入實跑。實驗目錄已刪。

## C1 `tq/dangling-assert` 的「中綴識別字」排除會讓最常見的敷衍寫法漏報
severity: major
blocking: 是

失敗場景:
- 實跑 `@Test fun c() { assertThat(result)⏎ assertEquals(1, 2) }`,`_tg_statements` 回 `['assertThat(result)', 'assertEquals(1, 2)']`。
- 孤立的 `assertThat(result)` 後面真實的下一個非空字,幾乎都是下一行語句的識別字(`assertEquals`、`val`、`verify`)。
- 照字面,「下一個非空字是識別字」就當中綴而不列。所以這條只會在 `assertThat(x)` 是函式最後一句時命中,S1 的單行例子綠,真實測試大量漏報。
- Kotlin 的中綴呼叫名字必須跟在同一行,換行後的識別字是新語句。
- `_tg_statements` 只回敘述文字、不回位置,判後綴要另取 `mbody` 的位置,設計沒寫。

建議改法:
- 把排除條件寫成「同一行(不跨換行)、右括號後第一個非空字是識別字」才算中綴,跨行一律視為新語句。
- 預期值表補一列:`assertThat(r)` 換行接 `assertEquals(…)` 要列。

引句:「右括號後下一個非空字不是 `.`、`?.`、`{`、也不是中綴識別字」

## C2 `tq/self-compare` ②直接重用 `_tg_tautology`,會把「永遠失敗」的寫法當恆真列進來
severity: major
blocking: 是

失敗場景:
- 實跑 `_tg_tautology` 的結果:`assertTrue(false)`、`assertFalse(true)`、`assertTrue(1 > 2)`、`assertNull(null)` 全回 True。它只檢查「沒有識別字」,不求值。
- `_tg_const_stmt('assertTrue("msg", false)')` 同樣是 True。
- 老式的 fail 寫法 `try { f(); assertTrue(false) } catch (e: X) { assertEquals(…) }` 沒有 `fail(`,會被標成 self-compare 擋下。這不是比自己,也不是恆真,是會紅的斷言。
- 預期值表 S2 的反例只列了含 `fail(` 的 `assertTrue(true)`,沒涵蓋這類。

建議改法:
- ②限定成「`assertTrue` 的條件求值為 true」或「`assertFalse` 的條件求值為 false」。
- 不要直接用 `_tg_tautology`,另寫只認 `true`/`false` 字面與 `|| true`、`&& false` 的判斷。
- 預期值表補反例 `assertTrue(false)`、`assertFalse(true)`、`assertNull(null)` 的歸屬。

引句:「`assertTrue(true)`、`assertFalse(false)` 與 `_tg_tautology` 判恆真的條件」

## C3 `tq/not-run` ②沒分包裝函式,`runTest { … assertThat(x).isEqualTo(1) }` 會誤報
severity: major
blocking: 是

失敗場景:
- 表裡正例是 `= runBlocking { assertThat(x).isEqualTo(1) }`,判法寫的是「本體最後一個運算式是 AssertJ 鏈」,只要檔案有 import `org.assertj` 就成立。
- `= runTest { …; assertThat(x).isEqualTo(1) }` 的 lambda 型別是 `suspend TestScope.() -> Unit`,最後運算式被強制轉成 Unit,JUnit 照跑。AssertJ 加協程測試非常常見。
- `runBlocking<Unit> { assertThat(…).isEqualTo(1) }` 同樣照跑。表裡只有非 AssertJ 的版本是反例。
- 照字面,這兩種都誤報,而這條是擋類(新計劃擋、推送擋)。

建議改法:
- 只認 `= runBlocking {`(沒有 `<Unit>`、沒有其他型別參數)與直接 `= assertThat(…)…`。
- `runTest`、`runBlocking<Unit>`、`runComposeUiTest`、`testApplication` 等一律不列。
- 預期值表補這兩列。

引句:「Kotlin 單一運算式本體、沒宣告回傳型別、本體最後一個運算式是 AssertJ 鏈」

## C4 `tq/not-run` ①找 `private` 沒排除字串與註解,註記參數裡的字會誤報
severity: major
blocking: 是

失敗場景:
- 實跑 `@Test @DisplayName("private keys") fun e()` 時,`_tg_functions` 的 `raw` 第一行是未剝字串的原文,函式名之前含 `private`。
- 判法只排除反引號,所以這種同行寫 `@DisplayName("…private…")` 或 `@Suppress("private")` 的有效測試會被列為沒被跑。
- `annot` 欄位已用 `_TG_MODIFIERS` 把 `private` 剝掉,自己也看不到;實測 `annot` 是 `@DisplayName(" keys") @Test`。實作者只能回頭用 `raw`,字串就漏進來。
- 另一個漏報:`private` 單獨寫在 `@Test` 與 `fun` 之間的獨立一行,宣告行看不到它。實測 `annot` 帶出 `@Test\nprivate`。

建議改法:
- 在剝過字串與註解的 `mbody` 第一行找,同時把註記與宣告之間的行一起看。
- 預期值表補 `@DisplayName("private …")` 的反例。

引句:「反引號之外有 `private`(Kotlin 與 Java)」

## C5 `tq/skip-added` 的類別範圍照字面做不出來,巢狀類別也漏
severity: major
blocking: 是

失敗場景:
- 實跑 `_tg_class_at` 只回 `{行號: 類別路徑}`,沒有類別宣告行、沒有註記。
- Allman 風格(`{` 在下一行)時,宣告行的路徑是 `''`。實測 `@Ignore class Allman⏎{`,第 8 行(宣告行)對到 `''`,第 9 行才是 `Allman`。
- 「用剝過字串的文字找」也有落差:函式註記只在 `annot`(保留字串)裡,`mbody` 從宣告行才開始。實作者只能用 `annot`,於是 `@DisplayName("@Ignore …")` 會被當成停用。
- 外層 `@Disabled`、內層 `@Nested inner class` 的測試。實測 `@Disabled class Outer { @Nested inner class In { @Test fun h() } }` 得到的函式鍵是 `Outer.In.h`。JUnit 5 容器停用會連帶停掉巢狀類別,但判法只認「所在類別」自己的註記,會漏。
- 路徑超過 `_TG_MAX_PATH_CHARS` 會被換成摘要,沿路徑往上找祖先也不可靠。

建議改法:
- 明寫新增一支取「函式所在類別鏈上每個類別的宣告註記」的輔助函式。
- 在剝過字串的文字上,從宣告往上抓連續註記行,並包含類別名之前的行。
- 在預期值表補 `@Nested` 與外層停用、Allman 兩列。

引句:「用剝過字串的文字找,類別範圍用 `_tg_class_at` 算」

## C6 斷言輔助函式「驗定義本體」照字面實作不出來,對推送前那一道還會產生新誤報
severity: major
blocking: 是

失敗場景:
- `_tg_functions` 經 `_rg_methods(kinds=_TG_TEST_ANNS)` 只切出帶測試註記的函式。實跑 `private fun checkUserIsValid(u: User) { assertEquals(1, u.id) }` 不在 `_tg_functions` 的結果裡。
- `_tg_has_assertion(fn)` 要吃 `fn["mbody"]`、`fn["annot"]`,輔助函式沒有這些欄位。設計沒說要新寫切法。
- 推送前 test-guard 只經 `_tg_read` 讀改到的檔。輔助函式在沒改的 `TestUtils.kt` 時,「同一平台測試根」要另列整個樹的 blob 來讀。
- 另外,test-guard 的 `_tg_analyze` 現在不認平台,「同一平台測試根」在 test-guard 那邊沒有現成對應。設計沒寫怎麼取得,也沒寫要不要受 `_TG_MAX_TOTAL` 總量上限約束。
- 照字面「找不到定義就算沒斷言」,推送前會對所有呼叫沒改動檔裡輔助函式的測試誤報 `tq/no-assertion`,這跟 S18 想解的誤報同方向。
- 定義有多個同名多載、有的有斷言有的沒有時,沒有規定怎麼算。

建議改法:
- 明寫新的切法:對任意函式宣告取本體,不需要註記。
- 寫明推送前從被推送那一版的樹讀定義(並說明跟快照讀設定的關係),規定讀取上限與超限時的處理,以及多載的處理(例如任一本體有斷言即算)。
- S18 補「定義在未改動的另一支檔」「同名多載」兩種情境。

引句:「找得到那個函式的定義,而且定義本體裡 `_tg_has_assertion` 為真」

## C7 綁定測試的查檔與「每一支都判」自相矛盾,現成函式的行為對不上
severity: major
blocking: 是

失敗場景:
- 〈用詞〉要求經 `_redbase_find_one` 並且「不另寫檔案查找」,又要求「名稱對到不只一支檔、或同檔同名不只一個,每一支都判」。
- `_redbase_find_one` 對多支檔回字串 `"測試名在不只一支檔裡"`。`_redbase_read_one` 對同名多支回 `"同一支檔裡同名函式不只一個"`。兩者都是「不存的原因」,不會往下判。
- 照字面重用,S13 的情境(A.kt 與 B.kt 各一支)根本不會逐支判,只會回原因字串。實作必須繞過這兩支函式,直接用 `idx[plat].get(method)` 與 `_redbase_parse_file`,跟「不另寫」矛盾。
- `_redbase_row_reason(p, v, detail)` 的第二個參數是判定,對非紅的判定回 `"判綠"` 或 `"弱證據"`,不是 `None`。要當「是不是 Kotlin/Java 平台」用,得固定傳 `v="red"`。設計沒寫這個用法。

建議改法:
- 改寫成「用 `_platform_name_files` 的索引取檔集合,每支檔用 `_redbase_parse_file` 讀、切,再逐函式判」,不要寫成經 `_redbase_find_one`。
- 平台判斷明寫成 `_redbase_row_reason(p, "red", "")` 回 `None` 才適用。

引句:「名稱對到測試檔用規格閘紅燈版現成那一套(`_platform_name_files`,經 `_redbase_find_one`)」

## C8 推送前那一圈的選法:「改到新計劃的直接查」與「沒改到任何測試檔就到此為止」衝突
severity: major
blocking: 是

失敗場景:
- 〈範圍〉第 3 項依序寫:改到的計劃檔是新計劃的直接查,沒改到任何測試檔就到此為止,有改到測試檔才建一次索引。S17 末句又要求沒改到任何測試檔時不建測試索引。
- 最重要的情境(S8 的推送版):推送只新增一份計劃,綁定到一支早就存在的敷衍測試,沒改到任何測試檔。
  - 「直接查」要把綁定測試名對到檔,必須建索引。
  - 「不建索引」就不會查,這個推送就漏掉了。
- 兩種讀法各自違反一句條款,實作者得自己選。

建議改法:
- 拆成兩條路徑:改到的新計劃(不論有沒有改測試檔)就為它的綁定測試建索引。
- 其餘進行中的新計劃,才靠「改到的測試檔」交集決定是否建索引。
- S17 的「沒改到任何測試檔不建索引」限定成「也沒改到任何新計劃時」。

引句:「改到的計劃檔是新計劃的直接查;沒改到任何測試檔就到此為止」

## C9 Kotlin 巢狀區塊註解會讓合法檔被判成「擋得了」
severity: minor
blocking: 否

失敗場景:
- Kotlin 區塊註解可巢狀。實跑 `/* a /* ( */ b ) */` 時,`_tg_functions` 回 `ok=False`,而 `_tg_strip_unreliable` 回 `False`。
- 這在「剝字串可信、括號仍配不平」這一級,新計劃就被擋,可以放行但每次都要處理。
- 常見來源:把一段含 KDoc 的測試整段註解掉。

建議改法:
- 這是 `_strip_c_comments` 對 Kotlin 巢狀註解的處理缺口,可把「檔案含巢狀 `/*`」併進「看不到」那一級,或在〈天花板〉登記。
- 預期值表補一列。

引句:「剝字串可信時括號仍配不平」

## C10 `tq/weak-only` 的「每一條都是」在零條斷言與輔助函式斷言下是空真
severity: minor
blocking: 否

失敗場景:
- 實跑 `@Test(expected = IllegalStateException::class) fun c() { sut.run() }` 時,`_tg_has_assertion` 為真(靠 `expected=`),`_tg_statements` 為 `[]`。「每一條都是存在性斷言」在空集合上為真,會印 ⚠ weak-only,但這是合法測試。
- 沒有斷言的測試會同時被印 `tq/no-assertion` ✗ 與 `weak-only` ⚠。
- 斷言輔助函式(`assert_helpers`)的呼叫不進 `_tg_statements`。一支測試只有 `assertNotNull(r)` 加 `checkUser(u)` 時,statements 全是存在性斷言,誤報提醒。
- `assertThat(r).isNotNull().hasSize(3)` 這種串接,若用「含 `isNotNull()`」判斷會誤算成弱,要明寫是整條鏈都弱才算。

建議改法:
- 規定至少一條斷言才適用,有 `expected=` 或輔助函式斷言就不判。
- 串接要整條鏈每一環都是存在性。

引句:「斷言都是 `assertNotNull`、`isNotNull()`、`isNotEmpty()`」

## C11 `tq/self-compare`、`tq/mock-echo` 對 kotlin.test 具名參數、容差、訊息在後的寫法漏報,等式反身性測試會誤報
severity: minor
blocking: 否

失敗場景:
- 實跑 `_tg_split_expected('assertEquals(expected = x, actual = x)')` 回預期 `'expected = x'`、實際 `['actual = x']`,永遠不逐字相同。`assertEquals(expected = user, actual = repo.load(1))` 同樣不命中 mock-echo。
- `kt=False` 時 `assertEquals(x, x, "m")` 的預期變成 `x|delta="m"`,漏報。設計的規則表只說「`_tg_split_expected` 切」,沒說要傳 `kt`。
- `assertEquals(a, a)`、`assertThat(a).isEqualTo(a)` 常出現在 `equals` 反身性契約測試,會被擋下,只能 `lint-waive`。

建議改法:
- 規則表寫明傳 `kt`,並把具名參數的 `expected =`、`actual =` 前綴去掉再比。
- 〈天花板〉或〈實務隱患〉登記反身性測試的放行方式。

引句:「預期與實際兩引數(`_tg_split_expected` 切)空白正規化後逐字相同」

## C12 文件精度:`_tg_has_assertion` 實際只有兩個呼叫點,cfg 還沒串到
severity: minor
blocking: 否

失敗場景:
- 程式實際只有兩個呼叫點:`_tg_fn_cands`(`scripts/lumos` 第 56857 行附近)與 `_tg_rb_chain`(第 57221 行附近)。設計寫「三個呼叫點都傳」,對不上,可能漏了某一處或把新的規格閘算進去。
- 這兩處的簽名(`_tg_fn_cands(path, k, f, prev, kt)`、`_tg_rb_chain(lst, k, tp, tfh, tkt)`)都沒有 cfg。要從 `_tg_analyze` 一路往下傳,工程量比「加一個參數」大。
- mock-echo 的「值」文字的範圍(`returns user andThen other`、換行結尾、`returns` 後跟鏈)設計沒定義。

建議改法:
- 寫明實際呼叫點清單與 cfg 的傳遞路徑,並寫明 stub 值取到語句結尾的判法。

引句:「`_tg_has_assertion` 加斷言輔助函式參數,三個呼叫點都傳」

最嚴重 severity:major;blocking 共 8 條
