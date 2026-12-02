severity: major

以下實驗都是用 importlib 載入 `/Users/enzo/harness/lumos-test-smell/scripts/lumos`,在臨時 git repo(kotlin-junit profile)實跑既有的 `_redbase_find_one`、`_tg_functions`、`_tg_test_hits`、`_safe_user_regex`。臨時目錄已刪。

## E1 綁定測試名不唯一或形狀切不出來時,新計劃被硬擋,而且沒有出口
severity: major
blocking: 是

範圍 5 要求「找不到綁定測試函式」時新計劃擋下。計劃沒說明下面這些也算「找不到」,而它們在真實專案很常見。實跑結果:
- `[test:loads]` 在 A.kt 與 B.kt 各有一支 `@Test fun loads()`:`_redbase_find_one` 回「測試名在不只一支檔裡」。
- 同一支檔裡 `@Test fun over(a:Int)` 與 `over(a:String)`(多載),或 `@Nested inner class` 裡有同名 `loads`:回「同一支檔裡同名函式不只一個」。`_tg_functions` 已把它們編成 `ATest.over`、`ATest.over#2`、`ATest.Inner.loads`,但 `_redbase_read_one` 用 `f["name"]` 計數,所以全擋。
- 一行寫完的類別 `@Ignore class IgnoredTest { @Test fun ign() {…} }`,以及 JUnit3、Kotest:`_tg_functions` 回 `{}`,結果是「切不出這支函式」。這正是 P1,我同意。
- 平台 root 在 repo 外(`"root":"../shared"`)回「測試檔不在 repo 根底下」。測試檔被 `.gitignore` 或不是合法 UTF-8,也各有一條原因字串。

這些都是 `_redbase_parse_file` 與 `_redbase_read_one` 現成的失敗字串。計劃把它們全部併進「新計劃擋下」,卻沒有逐支的 `lint-waive` 出口,因為「判不了」不是候選指紋。一個本來綠、能被 `--tests '*loads'` 同時跑到兩支的條款,在這道閘就永遠過不了。

建議改法:
1. 這類原因分成「不適用 ⚠ 不擋」與「真的判不了」兩級:名稱不唯一、一行寫完的類別、非 Kotlin 結構、根在 repo 外都降成 ⚠。
2. 名稱不唯一時,對每一支同名函式都判,任一支命中才報,不要擋。
3. 或要求 `[test:Class.method]` 限定寫法,這樣 `#2` 才有穩定身分。
4. 放行指紋若用 `#2` 這種出現順序,在前面新增一支多載後,放行會悄悄轉移到另一支函式(minor,併入此條)。

引句:「找不到綁定測試函式時,新計劃擋下並寫明原因,舊計劃印 ⚠;沒有 traceback。」

## E2 類別層級跳過無法對應到綁定的那一支,S9 的「只判綁定的」會被破壞
severity: major
blocking: 是

範圍表要求規格閘「綁定測試一律判」跳過標記,含類別層級。實跑 `_tg_test_hits`:
- 類別 `@Disabled class B { @Test fun inB() }` 的命中身分是 `('tq/skip-added','檔:A.kt','跳過')`,只帶「檔」,沒有類別範圍,也沒有 `inB` 屬於哪個類別的資訊。
- 同檔另一個類別 `D` 有 `@Ignore @Test fun same()`,命中身分是 `('tq/skip-added','same','跳過')`。身分只用函式名,所以綁 `C.same`(沒被停用)的條款也會被誤擋。
- 整個檔只要有一個類別被停用,以「檔」為擁有者的做法有兩種結果:全檔所有綁定測試都被誤擋(違反 S9),或沒人擋(漏掉)。計劃兩種都沒定。
- 字串字面量 `val s = "@Ignore me"` 會被誤算成跳過。`_tg_test_hits` 用 `keep_strings=True` 的文字逐行比對,`fine` 這支就被列為 `tq/skip-added`。
- `@Ignore` 單獨寫在 `@Test` 上一行時,函式 `start` 是 `@Test` 那行(實測 `ignoredAbove` 的 start=2 剛好含 `@Ignore`,所以這個案例還好)。但有 `@Ignore`、`@Test` 之間隔註解或空行的形狀沒驗,實作要補測。

建議改法:規格閘判跳過時不要直接重用 `_tg_test_hits` 的身分。改成先用 `_tg_class_at` 與函式 `start` 算出「綁定函式所在類別的註記行範圍」,再只在那個範圍與函式本身範圍內找跳過標記。字串字面量用 `keep_strings=False` 的剝除版本判。放行指紋用「函式鍵」,不用裸函式名。

引句:「綁定的測試被停用:test-guard 跳過標記認得的全部寫法(`@Ignore`、`@Disabled`、`@Enabled*`、`@SdkSuppress`、`@FlakyTest`、`@Config(minSdk/maxSdk)`、`assume*()`,含類別層級的跳過)」

## E3 預期值表的 S4 例子本身是誤報:`runBlocking { assertEquals(…) }` 回傳 Unit,測試照跑
severity: major
blocking: 是

S4 預期 `@Test fun t() = runBlocking { assertEquals(1, n) }` 要列 `tq/not-run`。但 JUnit 與 kotlin.test 的 `assertEquals` 回傳 Java `void`,也就是 Kotlin `Unit`。lambda 最後一個運算式是它,所以 `runBlocking` 回 `Unit`,函式型別就是 `Unit`,JUnit 照常執行。真正會變成非 Unit 的是最後一句回非 Unit 的寫法:AssertJ 的 `assertThat(x).isEqualTo(..)`、Kotest 的 `shouldBe`、`mock.verify{}` 這類。

另外,`runBlocking<Unit> { … }`、`runBlocking { …; Unit }`、`runBlocking { … }` 最後一句是 Truth 斷言,這三種的實際型別都需要型別資訊才分得出。純語法形狀無法判斷,這是天花板的一條(天花板 4 沒列)。照字面實作,新計劃條款綁到最常見的 `= runBlocking { assertEquals(…) }` 測試就會被硬擋,同時漏掉真正非 Unit 的 AssertJ 寫法。

建議改法:
1. 把預期值表那列改成「最後一句不是已知回 Unit 的斷言」才列,或乾脆降成 ⚠ 提醒。
2. 補不列的例子:`runBlocking<Unit> {`、最後一句 `assertEquals(…)`。
3. 〈天花板〉補一條「型別推論看不到」。

引句:「| S4 | `@Test fun t() = runBlocking { assertEquals(1, n) }` | 列 `tq/not-run` | 依據來源(JUnit 不能有回傳值) |」

## E4 `assert_helpers` 的壞值與萬用寫法會悄悄關掉整套檢查,而且兩處共用
severity: major
blocking: 是

計劃只寫「名稱正則字串清單」,沒說驗證方式。我實跑既有的 `_safe_user_regex`(`scripts/lumos` 約 6520 行起):
- `.*`、`.+`、`\w*`、空字串 `""` 全部通過,回 `(compiled, None)`,沒有任何警告。登記後每個呼叫都算斷言,`tq/no-assertion`、`tq/dangling-assert` 與規格閘綁定測試全部失效。由於 test-guard 與規格閘共用這份設定,一個寫壞的 `.*` 同時關掉推送前與規格閘兩道。
- `(a|aa)+$` 這類交替式巢狀量詞也通過(函式註解自己承認擋不到 alternation)。測試檔單行上限 20000 字,拿它去比對每個呼叫名稱有 ReDoS 風險。
- 值不是清單(例如寫成字串、數字、`null`)、清單元素不是字串、正則無效時:計劃沒定義。`_safe_user_regex` 對無效或非字串回 `(None, 原因)`,但 caller 若沒檢查就是 traceback,違反範圍 5 的「沒有 traceback」。
- 比對語意沒說:`re.search` 還是 `fullmatch`,比對對象是「呼叫名稱」還是「整支本體文字」。`^check[A-Z]` 這個例子在不同語意下結果不同。若比對整支本體,`.*` 之外 `check` 也會誤中字串或註解。

這部分與 P4 同族,我同意 P4,這裡補上具體失敗輸入。

建議改法:
1. 限定比對對象為「呼叫名稱」,並用 `fullmatch` 或明寫 `search`。
2. 拒收會匹配空字串的正則,編譯時就試 `""` 與常見斷言名。
3. 設定壞值時印明白訊息並當作未登記,不要 traceback、不要靜默放行。

引句:「在 `.lumos/config.json` 的 `test_quality.assert_helpers`(名稱正則字串清單)登記後,呼叫它算作有斷言。test-guard 推送前那一道與規格閘這一道讀同一個設定。」

## E5 含 `"${"("}"` 這類字串模板的測試檔整檔被判「括號配不平」,新計劃硬擋
severity: minor
blocking: 否

實跑:`assertEquals("${"("}", f())` 讓 `_tg_functions` 回 `ok=False`。檔內所有綁定測試都會被判「測試檔剝完字串與註解後括號配不平」。反引號函式名含括號(`` `handles ) char` ``)、字元字面量 `'('`、三引號字串內含 `(` 實測都正常,所以只有字串模板內嵌字串這一形狀。出現率低,但它沒有出口,計劃的 S15 只說「擋」。這與 E1 同樣建議:把「判不了」分級,剝字串掃描不可信時(`_tg_strip_unreliable`)給 ⚠,不要擋。

引句:「測試檔讀不了、括號配不平(test-guard 判 `tq/unparsable` 的同一套)」

最嚴重 severity:major;blocking 共 4 條
