severity: major

以下共 13 條,其中 9 條 blocking。我用 `python3.14` 載入 `scripts/lumos` 實跑了現有的 `_tg_call_parts`、`_strip_c_comments`、`_rg_bracket_map`,也讀了 `_tg_fn_cands`、`_tg_test_hits`、`_tg_analyze`、`_tg_renames`。這輪沒有建立任何檔案或暫存目錄。

**上一輪 blocking 是否真的修掉**
- `[Theory]` 後面 130 列資料列整支方法消失,改成線性掃描器後原則上修掉了(S20 的 5000 列也沒有上限問題)。
- 精度引數、約束整段當期望值、方向互換鍵帶引數這三組,在規格層面都補上了。
- 但「沿用 `_tg_call_parts`」這一步又引進新的洞,見 1、2。

## Findings

**1. 〈範圍〉第 3 項「拆呼叫」:沿用 `_tg_call_parts` 只改字串剝法,拿不到泛型、巢狀泛型、索引子與 `global::`**

引句:「沿用 `_tg_call_parts`,加選填參數 `csharp=False`;`True` 時剝字串用 C# 那套、不走 Kotlin 的字串模板檢查」

- 問題:現有函式的呼叫名正規式是 `\.?([\w.]+?)\s*(?:<[^>()]*>)?\s*\(`。泛型群組不擷取,所以規格寫的「期望值是呼叫名加泛型參數」拿不到值。
- 問題:鏈的正規式 `\s*\.\s*(\w+)\s*\(` 不允許名稱和 `(` 之間有 `<…>`。
- 實跑結果(都是現有程式照 spec 只換剝字串後的行為):
  - `Assert.Throws<ArgumentNullException>(() => F())` 與 `Assert.Throws<Exception>(() => F())` 的回傳完全相同,都是 `('Throws', ['() => F()'], [])`。例外型別放寬(`Throws<A>` 改 `Throws<Exception>`)和 `Should.Throw<T>` 改型別都漏報。S6 只測了呼叫名會變的 `Throws` 改 `ThrowsAny`。
  - `x.Should().BeOfType<Foo>().And.Be(1)`、`x.Should().BeOfType<Bar>()` 都回 `('Should', [], [])`,鏈在 `BeOfType<` 就斷了。`act.Should().Throw<T>()` 同理,流暢鏈的期望值抓不到型別。
  - `Assert.Throws<Dictionary<string,int>>(...)`、`Assert.IsType<List<int>>(x)` 回 `(None, [], [])`。
  - `result.Items[0].Should().Be(1)` 與 `a?.b!.Should().Be(1)` 回 `(None, [], [])`。規格要求流暢斷言的敘述「從主詞起算」,主詞帶索引子、`?.`、`!` 時解不出來,`_tg_cs_split_expected` 拿不到分組鍵。
  - 〈用詞〉斷言明寫前面可帶 `global::`,但 `global::Xunit.Assert.Equal(1, x)` 同樣回 None。
- 規格說「一個引數都不丟」,卻沒定義這些要怎麼補。照字面實作,這些寫法的 `tq/expected-changed`、`tq/self-compare` 都會漏。

severity: major
blocking: 是(照字面實作,S6 要求偵測的「例外型別放寬」會漏報)

**2. 〈範圍〉第 3 項「敘述切法」:`.And`、`.Which` 這類無括號屬性連接讓敘述在連接點被截斷**

引句:「從斷言字到它的右括號,再接後面連著的 `.名稱(…)` 鏈(流暢斷言從主詞起算)」

- 輸入:`x.Should().NotBeNull().And.Be(5)`。
- 實跑:`_tg_call_parts` 回 `('Should', [], [('NotBeNull', [])])`;`...BeOfType<Foo>().Which.Name.Should().Be("a")` 的鏈回空。現有的 `_TG_CHAIN` 同樣要求 `.名稱` 後面緊接 `(` 或 `{`,`.And` 後面接的是 `.`,所以接不上。
- 後果一:`Be(5)` 掉出敘述,這句被當成只有有值斷言。新寫的 `x.Should().NotBeNull().And.Be(5)` 會被 `tq/presence-only` 誤報,而 S24 要的是「另有一句相等比對的不報」。
- 後果二:`.And.Be(5)` 改 `.And.Be(6)` 在期望值裡看不見,`tq/expected-changed` 漏報。
- 後果三:強斷言條數少算,`tq/assert-weakened` 的條數失真。
- `.And`、`.Which`、`.Subject`、`.With` 是 FluentAssertions 的標準連接寫法。規格沒有任何一步處理它們。

severity: major
blocking: 是(照字面實作,S24 的「不報」條件會變成誤報)

**3. 〈用詞〉判讀文字:呼叫寫的參數沒有 `blank_strings=True`,字串根本沒被剝掉**

引句:「原文經 `_strip_c_comments(…, csharp=True, keep_length=True)` 剝掉註解與字串」

- 實跑:`_strip_c_comments(t, csharp=True, keep_length=True)` 對 `Assert.True(x, "Assert.Equal(1,2) ) [Fact]")` 只剝註解,字串原樣保留。要加 `blank_strings=True` 才會清空字串內容。
- 對照:Kotlin 端的 `_tg_strip(text, keep_strings=False)` 就是帶這個旗標。
- 照這個呼叫實作,字串裡的 `)`、`[Fact]`、`Assert.Equal(` 全部當程式碼:
  - 括號表被字串裡的括號弄歪,變成 `tq/unparsable`。
  - 訊息字串裡的 `Assert.Equal(1,1)` 被數成一條斷言或 `tq/self-compare`。
  - 字串裡的 `[Fact]` 讓檔被當成測試檔(S1 只擋了註解)。
- 〈用詞〉文字說「剝掉字串」,括號裡的呼叫卻沒帶旗標,兩處矛盾。

severity: major
blocking: 是(照字面實作會造成誤判,S1、S17 的前提不成立)

**4. 〈用詞〉判讀文字:抹掉的前置處理指令名單漏了 `#endregion`、`#nullable`、`#define` 等,導致 `[Fact]` 認不得**

引句:「再把前置處理指令行(`#if`、`#elif`、`#else`、`#endif`、`#region`、`#pragma` 開頭的行)整行抹成空白」

- 輸入:
  ```
  #region Helpers
  ...
  #endregion
  [Fact] public void A() { ... }
  ```
- 走到的段落:〈用詞〉屬性區段要求 `[` 前一個非空白字元是 `{`、`}`、`;`、`]` 或檔頭。
- 壞在哪:`#endregion` 沒被抹掉,`[Fact]` 前一個字元是 `n`(或 `#endregion 名稱` 的最後一個字),不是屬性區段。這支測試整支不認得,不比。
- 同理,中間夾 `#nullable`、`#define`、`#warning` 會打斷「相鄰屬性區段」的鏈。
- 測試類別用 region 分區再接 `#endregion` 很常見。〈實務隱患〉卻寫「最壞是……不會漏掉真的測試」,這個說法在這裡不成立。

severity: major
blocking: 是(會漏掉合約規定要比的測試)

**5. 〈用詞〉測試方法掃描器:NUnit 疊多個 `[TestCase]` 時,字面讀法每列各產生一支方法**

引句:「找每個含測試屬性名的屬性區段;往前、往後收相鄰的屬性區段」

- 輸入:
  ```
  [TestCase(1)] [TestCase(2)] [TestCase(3)] public void A(int x) {…}
  ```
  `TestCase` 本身就在測試屬性名單裡,三個區段每個都「含測試屬性名」。
- 字面讀法:三個區段各收相鄰區段,各自配到同一支方法,產出 `A(int)`、`A(int)#2`、`A(int)#3`。「一次找到就從方法之後繼續」只在失敗那句寫了(「從那個屬性區段之後繼續找」),成功路徑沒寫。
- 後果一:刪掉一列 `[TestCase]` 後少一份,`A(int)#3` 在新版消失,多報一筆 `tq/test-removed`,和 S15 的 `tq/data-row-removed` 重複。
- 後果二:S20 的 5000 列 `[TestCase(i)]` 版本,每列各收 5000 個相鄰區段,是平方級,不是線性。
- `[InlineData]` 不在名單,所以 xunit 版不受影響,只有 NUnit 和 MSTest 的疊屬性會中。

severity: major
blocking: 是(S15、S20 的 NUnit 寫法會多報並退化)

**6. 〈範圍〉第 4 項 `tq/skip-added` 的 `return;`:大括號前面是 `)` 時,分不出控制敘述還是區域函式**

引句:「但 `return` 外面任何一層大括號(到方法本體為止)前面是 `=>`、或是區域函式的參數列右括號時不算」

- 輸入:既有測試加 `if (!ready) { return; }`,有大括號,也是多數 C# 風格指南要求的寫法。
- 壞在哪:`{` 前面是 `)`,是 `if` 條件的右括號,不是區域函式的參數列。規格只說「區域函式的參數列右括號」不算,沒說怎麼區分 `if (…) {`、`foreach (…) {`、`using (…) {`、`lock (…) {`、`catch (…) {`、`while (…) {` 這些控制敘述。
- 後果:實作者若把任何 `)` 都當區域函式,S25 的主情境(加了提早 return)只要寫大括號就漏報。反過來若只靠關鍵字名單,規格沒給名單。
- S25 的預期值表只有不帶大括號的 `if (!Env.Ready) return;`。

severity: major
blocking: 是(核心情境隨寫法漏報)

**7. 〈範圍〉第 4 項「哪些測試要判」:只改回傳型別的既有測試,四樣都沒變,`tq/not-run` 不判**

引句:「四樣都沒變 → 不判。所以類別只加一個 `[Trait]` 不會讓整類的舊測試重判。」

- 輸入:MSTest 或 NUnit 的既有 `public async Task A() {…}` 改成 `public async void A() {…}`,本體不動。這是讓例外消失、測試靜默不跑的經典改法。
- 走到的段落:`annot` 的定義是「屬性區段原文加修飾字」,`async` 在兩邊都有。`ret`(回傳型別)是獨立欄位,不在 `annot` 裡。
- Kotlin 的 `sig` 是 `seg_k[close + 1:]`(參數列之後的全部),Kotlin 的回傳型別在參數列之後,所以涵蓋得到。C# 的回傳型別在方法名之前,規格又說 `mbody` 不含參數列,`sig` 沒有定義,照 Kotlin 形狀抄就涵蓋不到回傳型別。
- 函式鍵只含方法名和參數型別,也不含回傳型別。結果是 `tq/not-run` ② 對「改過的既有測試」這個目標漏掉這個改法。

severity: major
blocking: 是(規則自己宣告要判「改過的測試」,這個改法漏掉)

**8. 〈範圍〉第 4 項 `tq/data-row-removed`:`[TestCase(…, ExpectedResult = N)]` 的預期值改動沒有任何規則抓**

引句:「每列的內容只取位置引數(具名引數 `Skip =`、`DisplayName =`、`TestName =`、`IgnoreMessage =` 不算」

- 輸入:`[TestCase(2, ExpectedResult = 4)]` 改成 `[TestCase(2, ExpectedResult = 5)]`。
- 走到的段落:這一列的位置引數只有 `2`,沒變,`tq/data-row-removed` 不報。`tq/expected-changed` 只看斷言敘述,`ExpectedResult` 不在斷言裡。
- 規格自己在 `tq/no-assertion` 把 `ExpectedResult =` 當作「期望值在屬性裡」處理,但改它的竄改路徑沒有任何規則涵蓋,也沒進〈天花板〉。xunit 的 `[InlineData(1, 2)]` 改 2 為 3 反而會被報。
- 同一份規格對同一種竄改,NUnit 和 xunit 的處理不一致。

severity: major
blocking: 是(漏掉規格自己認定的期望值竄改類別,天花板也沒寫)

**9. 〈用詞〉斷言:`using static` 之後「沒有類別名的同名呼叫」沒排除 `.` 前綴**

引句:「檔裡有 `using static` 引入上面任一類別時,沒有類別名的同名呼叫(`Equal(1, x)`)也算」

- 輸入:檔頭有 `using static Xunit.Assert;`,新測試 `var one = items.Single(i => i.Id == 1);` 或 `if (names.Contains("a")) {…}`。
- 壞在哪:規格沒要求前面不能有 `.`,也沒要求不能是區域定義的方法。LINQ 的 `.Contains`、`.All`、`.Single`、`.Empty()` 這些方法名都跟 `Assert` 的方法同名,會被數成斷言。
- 後果:`tq/no-assertion` 漏報,斷言條數失真,`tq/assert-weakened` 的比較也不準。
- 對照:同一段的 `Verify(` 就特別寫了「(前面沒有 `.`)」。

severity: major
blocking: 是(S8 的 `using static` 路徑本身會判錯)

**10. 〈用詞〉斷言:Shouldly 的 `….ShouldXxx(…)` 是開放樣式,領域方法名會被數成斷言**

引句:「Shouldly 的 `….ShouldXxx(…)` 與靜態的 `Should.Throw`」

- 輸入:`var go = policy.ShouldRetry(ex);` 或 `Assert.True(svc.ShouldNotify(u))`。
- 壞在哪:`ShouldRetry`、`ShouldNotify` 是領域方法。前者被當一條斷言,`tq/no-assertion` 漏報;後者內外各數一條。
- 斷言以主詞加方法名比對,改其中的引數也會被當成 `tq/expected-changed`。
- Kotlin 的 `_TG_INFIX_RE` 也是同樣的開放樣式,但 kotest 的 `should…` 幾乎都是斷言,C# 領域方法同名的機率高得多。

severity: minor
blocking: 否(誤差集中在少數命名習慣,可放行,且 Kotlin 同形)

**11. 〈範圍〉第 3 項「相等比對」:流暢鏈「含 `Be(`」的比對單位沒定義,可能把 `NotBe(`、`NotEqual(` 當強斷言** ⚠

引句:「流暢鏈含 `Be(`、`BeSameAs(`、`BeEquivalentTo(`、`Equal(`、`IsEqualTo(`、`ShouldBe(`」

- 問題:否定方向只寫了靜態斷言(`NotEqual`、`AreNotEqual`)不算強斷言。流暢鏈沒寫。
- 字面子字串讀法下,`NotBe(`、`NotBeEquivalentTo(`、`NotEqual(` 都含這些字串,會被當強斷言。
- 清單裡同時列了 `Be(` 和 `ShouldBe(`,暗示是以方法名整個比對,但沒明說。
- 後果:若是子字串讀法,`Assert.Equal(1, x)` 換成 `x.Should().NotBe(1)` 時強斷言條數不變,`tq/assert-weakened` 漏報。

severity: minor
blocking: 否(只有一種讀法會中,文件精度問題)

**12. 〈範圍〉第 1 項括號配不平的退路:兩版各自決定要不要退回只留第一個分支,可能把 `#else` 裡的測試誤報成被刪** ⚠

引句:「配得平就照比(其餘分支裡的測試不比,進天花板),配不平才列 `tq/unparsable`」

- 輸入:舊版 `#if/#else` 各一份 `A`,括號配平,兩份都比,鍵是 `A()` 與 `A()#2`。新版把其中一邊改成配不平,於是退回只留第一個分支。
- 壞在哪:`#else` 那份在新版被抹掉,鍵 `A()#2` 消失,舊版有、新版沒有,`tq/test-removed` 誤報。規格只寫「其餘分支裡的測試不比」,沒說兩版模式不同時舊版要不要也套同一個模式。
- 發生條件較窄(要剛好改出配不平的 `#if` 結構)。

severity: minor
blocking: 否

**13. 〈用詞〉測試方法的修飾字清單少了 `partial`**

引句:「修飾字(`public`、`internal`、`protected`、`private`、`static`、`async`、`virtual`、`override`、`sealed`、`new`、`unsafe`、`extern` 任意順序,存取修飾字可以省略)」

- 現有的 `_CS_METHOD_MODIFIERS`(`scripts/lumos:6704`)含 `partial`。
- 新清單少了這個,`[Fact] public partial void A();`(partial 方法宣告)在「哪一步對不上」就不認,整支方法不比。
- 同理,規格沒說遇到 `abstract`、`readonly`、`required` 時怎麼處理。

severity: minor
blocking: 否(寫法少見,漏的是少數測試)

## 已讀、無 finding 的段落
- 〈範圍〉第 6 項(`.verified.` 只算改與刪):與 S16 一致。
- 〈範圍〉第 7、8 項(誠實層的選填參數、`_TG_LIMITS` 標語言、別篇回頭行):已讀,沒有邏輯矛盾。
- `_tg_test_rules` 元組加第 7 欄與四個拆包處(`_tg_test_rules` 兩處、`_tg_renames`、`_tg_rb_compare`):實查現有 6 欄元組只有這四處解包,規格列得對。
- `_tg_pairs` 加外部分組鍵:現有函式的分組鍵只經 `_tg_pair_key` 一處產生,加選填參數可行。
- 方向互換表、類別路徑、函式鍵、`tq/catch-no-fail` 的(甲)(乙)(丙)、`tq/conditional-assert`:未找到反例。

最嚴重 severity:major,blocking 共 9 條(第 1–9 條)。
