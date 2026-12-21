severity: major

# 邊界可執行審查(第二輪,sonnet)

審查對象是凍結的 `r2-snapshot.md`。我讀了全貌、delta 和 r1 收貨紀錄,並實跑現有底層函式(`_strip_c_comments`、`_rg_bracket_map`、`_rg_split_args`、`_tg_call_parts`、`_TG_CHAIN`、`_cs_test_attr_pattern`)。新掃描器 `_tg_cs_functions` 還沒寫,涉及它的步驟,我用依 spec 字面寫的小原型量測,並在各條標明。

## r1 blocking 複查

- B1(`[Theory]` 後 130 列資料列整支方法消失):切法改線性掃描器後修掉了。但新掃描器有一個沒定義的接續位置,見 #3。
- C12/B13(`#if (` 被當成 `if (`):抹掉前置處理指令行後修掉了。但抹的清單太短,引進新的漏測試,見 #2。
- C2~C5(約束名、精度引數被抹掉):改成自己的斷言讀法後修掉了。流暢鏈和主詞形狀還有洞,見 #4。
- I1/B3(誠實層):改成逐檔判,但逾時與讀法沒定義到,見 #5、#6。

---

1. **〈用詞〉判讀文字:呼叫沒有 `blank_strings=True`,字串內容不會被剝掉**
   - spec 的判讀文字定義,呼叫是 `_strip_c_comments(…, csharp=True, keep_length=True)`,並說剝掉註解與字串。這個呼叫沒帶 `blank_strings=True`。
   - file: `scripts/lumos:7895` 的程式:只有 `kind=="comment" or blank_strings` 才填空白,字串原樣保留。
   - 實跑 `Assert.Equal("(", x); Assert.Equal("}", y);`:輸出字串原樣留著,括號表有 7 對,剝字串後是 6 對,多出來的是字串裡的括號。
   - 照字面實作,字串裡的括號會進括號表,方法邊界、類別路徑、屬性區段都會偏。字串裡的 `#if` 行也會被當成指令。測試裡常見的 Roslyn 分析器類測試,字串中內嵌含 `[Fact]` 的 C# 原始碼,會被當成真測試。
   - 只有〈天花板〉第 9 條的自然語言說「剝字串」,和呼叫簽名矛盾。

   引句:「原文經 `_strip_c_comments(…, csharp=True, keep_length=True)` 剝掉註解與字串」

severity: major
   blocking: 是。照 spec 字面實作會讓括號與屬性判讀系統性出錯。

2. **〈用詞〉判讀文字:抹掉的指令清單漏了 `#endregion` 等,「前一個非空白字元」的規則會漏掉真的測試**
   - 清單只有 `#if`、`#elif`、`#else`、`#endif`、`#region`、`#pragma`。`#endregion`、`#nullable`、`#define`、`#undef`、`#line`、`#warning`、`#error` 沒抹。
   - 屬性區段的判法要求 `[` 前一個非空白字元是 `{ } ; ]` 或檔頭。
   - 輸入:
     ```
     #region Setup … #endregion

     [Fact]
     public void A() {…}
     ```
   - `[Fact]` 前一個非空白字元是 `#endregion` 的 `n`,不算屬性區段,`A` 整支被漏掉。`#nullable enable` 之後第一個測試同理。
   - 這是比現有程式倒退。`scripts/lumos:6729` 的 `sep` 允許任意 `#` 開頭的整行指令。
   - 〈實務隱患〉第一條寫「不會漏掉真的測試」,這個輸入推翻它。漏掉的測試被刪或被弱化都不會被看到。

   引句:「`#if`、`#elif`、`#else`、`#endif`、`#region`、`#pragma` 開頭的行」

severity: major
   blocking: 是。會靜默漏掉合約要比的測試。

3. **〈用詞〉測試方法:掃描成功後從哪裡繼續沒寫,多個測試屬性區段相鄰時重複或平方級**
   - spec 只寫失敗時從那個屬性區段之後繼續找,沒寫成功後從哪裡繼續。
   - NUnit 的 `[TestCase(1)]` … `[TestCase(5000)]` 每一列本身都是「含測試屬性名的屬性區段」。字面讀「找每個含測試屬性名的屬性區段,往前往後收相鄰區段」,每一列都會各收一次整條鏈。
   - 我用原型量測(每列都往後收):

     | 列數 | 往後跳步數 | 耗時 |
     |---|---|---|
     | 2000 | 2.0M | 0.26 s |
     | 5000 | 12.5M | 1.62 s |
     | 10000 | 50M | 6.5 s |

     成功與失敗(後面接 `class` 而不是方法)耗時相同,所以平方級不只在失敗路徑。
   - 成功路徑還會產出同一支方法 N 次。第 2 到第 N 份靠 `#2` 去重,刪一列 `[TestCase]` 後 `#k` 鍵就消失,冒出幾百條假的 `tq/test-removed`。
   - S20 的 `[Theory]` 加 5000 列 `[InlineData]` 只有一個區段含測試屬性名,量不到這個形狀。S15 寫了 `TestCase` 資料列,可見這是預期會出現的形狀。

   引句:「哪一步對不上就不算這個測試方法,從那個屬性區段之後繼續找。」

severity: major
   blocking: 是。字面實作會平方級變慢,或產出重複鍵與假的 `tq/test-removed`。

4. **〈範圍〉3 敘述切法與拆呼叫:`.And`、`.Which` 這類屬性連接會截斷判斷鏈,常見主詞形狀 `_tg_call_parts` 讀不出來**
   - 實跑結果:
     - `_TG_CHAIN.match(".And.Be(5)")` 為 `None`(chain 規則要求 `.名稱(` 才算連著;file: `scripts/lumos:69137`)。
     - `_tg_call_parts("r.Should().NotBeNull().And.Be(5)")` 回 `('Should', [], [('NotBeNull', [])])`,`.And.Be(5)` 整段不見。
     - `_tg_call_parts("list[0].Should().Be(1)")`、`"a?.b.Should().Be(1)"`、`"x!.Y.Should().Be(1)"` 全回 `(None, [], [])`。
   - spec 要沿用 `_tg_call_parts`,只加 `csharp` 旗標,而且流暢斷言的敘述從主詞起算。
   - FluentAssertions 的 `.NotBeNull().And.BeEquivalentTo(expected)` 是慣用寫法。
     - 新測試會被判成「每一句都是有值斷言」,誤報 `tq/presence-only`。
     - 既有測試把 `.And.Be(5)` 改成 `.And.Be(6)` 不報 `tq/expected-changed`,因為判斷鏈裡根本沒有 `.And.Be`。
   - 索引、`?.`、`!` 開頭的主詞整句被丟掉,不進任何分組,對這些句子的改動全部漏報。

   引句:「再接後面連著的 `.名稱(…)` 鏈(流暢斷言從主詞起算)」

severity: major
   blocking: 是。字面實作會同時有誤報與漏報,漏的正是 R3 想抓的改動。

5. **〈範圍〉7 誠實層:`_tg_cs_compared(root, base, head)` 沒有 deadline 參數,「共用 `_UNSEEN_BUDGET`、逾時照列」做不到;例外會讓整格資訊變成「算不出來」**
   - `_UNSEEN_BUDGET` 是每個呼叫端現場算 `time.monotonic() + _UNSEEN_BUDGET`(file: `scripts/lumos:70803`、`:51727`、`:106372`)。這個 deadline 只傳進 `_unseen_files`。
   - 傳進去的 `compared` 只收路徑,builder 又只收 `(root, base, head)`。它拿不到 deadline,spec 要的「逾時算沒比過」無從判斷。
   - 現有 `_unseen_files` 的迴圈沒有檢查 deadline,一個 push 若有數千支 `.cs` 就沒有時間界線。
   - `_unseen_files` 外層 `try/except` 會把 `compared` 丟出的任何例外變成 `{"files": [], "error": "例外 X"}`。一支怪檔就讓整個「沒比過」清單消失,改印「沒看的檔算不出來」。
   - 讀兩版的方式也沒定,逐檔 `git show` 與批次讀是兩種完全不同的成本。
   - 三個呼叫端各自重建一次 `compared`。`_codeloop_unseen_step` 有共用 memo,但 spec 沒有要求 `_tg_cs_compared` 跟著 memo。分析加上誠實層對每支 `.cs` 至少剝註解並建括號表兩次以上。
   - 我實測剝註解加括號表約 0.09 s/MB,200 MB 上限單趟約 17 s,而預算只有 20 s。

   引句:「讀不到、逾時(共用 `_UNSEEN_BUDGET`)都算沒比過(照列,寧可多講)」

severity: major
   blocking: 是。逾時行為照 spec 字面寫不出來,否則推送閘沒有時間界線。

6. **〈範圍〉7 誠實層:怪檔名會毒死批次讀;`compared` 只收路徑,不知道舊路徑;沒套用 `_tg_kind` 的排除**
   - **怪檔名**:路徑含換行的 `.cs` 若放進批次讀,`_nodehome_cat_sizes` 與 `_nodehome_cat_blobs` 都直接回 `None`(file: `scripts/lumos:62143` 起)。整批判不了,所有 `.cs` 會被列成「沒比過」。`_tg_sort_changes` 在讀之前就把這類路徑濾掉,誠實層沒寫同樣的守衛。
   - **舊路徑**:改名或刪除時,`compared(path)` 拿到的是新路徑。刪除的測試檔,head 版不存在,「讀不到」算不算沒比過沒寫。
   - **排除沒套用**:`_tg_kind` 對規則包樣本夾、`buildSrc`、`.verified.cs`(`.verified.` 先判 `image`)都不當測試比。`compared` 只看內容,有 `[Fact]` 就回「比過」,實際上分析根本沒比,誠實層反而說比過了。這是「錯報有比」的方向。

   引句:「讀那支檔兩版、`_tg_cs_is_test_text` 任一版成立才算比過」

severity: minor
   blocking: 否。這些輸入少見,且 `.cs` 目前至少會被列出來。

7. **〈用詞〉類別路徑:函式鍵沒有路徑長度上限,深層巢狀類別每支方法的鍵長與深度成正比**
   - Kotlin 有 `_TG_MAX_PATH_CHARS=200` 與 `_tg_path_join`(file: `scripts/lumos:68975`),註解明寫「函式鍵長度不跟深度平方成長」。C# spec 沒有對應條款。
   - 輸入:`class A{class A{…` 巢狀 N 層,每層一個 `[Fact]`。單檔上限 10 萬行、單行 2 萬字,N 做到五萬層沒問題。
   - 鍵長總和約 N²。我算 N=10 000 約 1 億字元,N=50 000 約 25 億字元,新舊兩版再加倍,另外每個方法還要複製 `cls`。
   - S20 的 400 層是大括號,不是類別加方法,量不到。

   引句:「跟 Kotlin 同一套上限(單檔 5 MB、10 萬行、單行 2 萬字、一支函式 2000 筆斷言)」

severity: major
   blocking: 是。Kotlin 已經明確防過這件事,C# 照字面寫會有記憶體平方成長。

8. **〈範圍〉4 `tq/data-row-removed`:「只取位置引數」把 `ExpectedResult =` 也排除了,期望值被改不報**
   - 輸入:`[TestCase(2, 3, ExpectedResult = 5)]` 改成 `ExpectedResult = 6`。
   - spec 括號裡列的具名引數 `Skip =`、`DisplayName =`、`TestName =`、`IgnoreMessage =` 不算,整句讀成所有具名引數都不算。位置引數沒變,所以不報資料列被改。
   - `annot` 變了只會觸發單一版本規則,沒有任何規則比較屬性引數的值。`ExpectedResult` 是 NUnit 參數化測試的斷言本體,這是最直接的弱化手法。
   - 〈天花板〉沒有列。

   引句:「每列的內容只取位置引數(具名引數 `Skip =`、`DisplayName =`、`TestName =`、`IgnoreMessage =` 不算」

severity: major
   blocking: 是。漏掉「改測試期望值」,而這正是這份 spec 要抓的事。

9. **〈用詞〉函式鍵與 `#if` 堆疊:`#2` 只定義第二份;堆疊不平衡沒定義**
   - **第三份重名**:spec 只寫第二次出現加 `#2`。`#if/#elif/#else` 三個分支各一份時,第三份也變 `#2`,字典覆蓋,方法被丟掉。Kotlin 版是計數器 `#2`、`#3`(file: `scripts/lumos:69077` 起的 `seen`)。類別名因「泛型參數不進名字」而重複(`Foo` 和 `Foo<T>`)也會撞鍵。
   - **堆疊不平衡**:多出的 `#endif`、`#else` 之後又 `#elif`、檔尾沒有 `#endif`,都沒寫怎麼辦。照字面用 list 的 `pop()` 會丟 `IndexError`,`_tg_analyze` 外層沒有接。
   - 半改壞的檔案就會碰到,不是惡意輸入。

   引句:「同一鍵出現第二次(`#if`/`#else` 兩邊各一份)加 `#2`。」

severity: minor
   blocking: 否。條件窄,但丟例外那條要在實作時補上。

10. **〈範圍〉1 括號配不平:退回「每組只留第一個分支」的條件沒定義兩版是否各自判斷**
    - 「配不平」的判法沒寫。
      - `_rg_bracket_map` 只回左括號對應表。多出來的右括號被悄悄忽略,括號類型也不檢查(file: `scripts/lumos:65888`)。
      - Kotlin 版用 `count("(") == count(")")` 與 `{}`,不含 `[]`。
    - 退回機制要不要用 `[]` 計數,影響 `#if` 各分支裡 `[` 不平衡的檔案。
    - 退回是 per 版本還是 per 檔也沒寫。S17 的輸入是在新版加一對 `#if/#else` 且括號不平。
      - 舊版平衡、沒退回,兩個分支的測試都在字典裡。
      - 新版退回,只剩第一分支的測試。
      - 兩邊字典不同,else 分支的測試會被報成假的 `tq/test-removed`。

    引句:「檔裡有 `#else` 或 `#elif` 就改用」

severity: minor
    blocking: 否。需要特定的 `#if` 寫法,假報可放行。

11. **底層函式對接:屬性名比對、參數切分、命名空間段數三處與 spec 假設不符**
    - `re.fullmatch(_cs_test_attr_pattern(), "Fact")` 回 `None`,因為 pattern 結尾是前瞻 `(?=[\s(\],])`,名字後面必須有字元(實跑:`"Fact]"` 才會成立)。spec 的「只經 `_cs_test_attr_pattern()` 判」沒寫要補一個字元。
    - `_rg_split_args("int a = 1 << 2, int b = 3", angle=True)` 回一整段 `['int a = 1 << 2, int b = 3']`。`x > 1` 同樣讓深度歪掉。含位移運算的預設值會把兩個參數併成一個,函式鍵錯,改名配對與刪除判斷跟著錯。
    - pattern 的命名空間段數上限是 8(file: `scripts/lumos:6687`)。9 段以上的屬性名認不出來,而 spec 說「可帶命名空間」沒提上限。

    引句:「測試屬性名只經 `_cs_test_attr_pattern()` 判」

severity: minor
    blocking: 否。都是少見輸入,實作時補上即可。

12. **〈用詞〉斷言:`using static` 的無類別名呼叫與 `ShouldXxx` 太寬,`tq/no-assertion` 漏報**
    - `using static Xunit.Assert;` 之後,同名無類別名的呼叫也算斷言。spec 沒說要排除前面有 `.` 的呼叫。
    - `items.Contains(x)`、`source.All(…)`、`Enumerable.Empty<T>()` 這類 LINQ 呼叫會被算成斷言。
    - Shouldly 的 `….ShouldXxx(…)` 同理,`policy.ShouldRetry(…)` 這類正式碼方法會被當斷言(Kotlin 的 `_TG_INFIX_RE` 同形,現成可比較)。
    - 結果是沒有真斷言的測試被當成有斷言,漏掉 `tq/no-assertion`。

    引句:「檔裡有 `using static` 引入上面任一類別時,沒有類別名的同名呼叫(`Equal(1, x)`)也算。」

severity: minor
    blocking: 否。誤向是漏報而非誤報,出現場景窄。

13. **〈範圍〉3 `Assert.That(x, 約束)`:二參數的 `Assert.That(bool, string)` 會把訊息當約束**
    - spec 寫約束整段原文是期望值。`Assert.That(cond, "message")` 這個二參數多載,第二個引數是訊息。
    - 照字面實作,期望值是那個訊息字串。改一個字的訊息就報 `tq/expected-changed`,是假報;spec 只對第三個以後的引數定義了訊息處理。
    - `Assert.That(x, "m")` 與 `Assert.That(y, "m")` 因分組鍵帶實際值,不會誤配。

    引句:「約束整段原文是期望值」

severity: minor
    blocking: 否。假報可放行。

14. **〈範圍〉1、2 與 S20:量法量不到的形狀;S20 的「10 萬行空白」在完整流程裡根本到不了掃描器**
    - **10 萬行空白**:`_tg_read` 的條件是 `t.count("\n") >= _TG_MAX_LINES`(file: `scripts/lumos:69709`),10 萬行空白加屬性與方法超過 100 000 個換行,整支檔變 `TOOLARGE`。這個場景只能直接呼叫 `_tg_cs_functions` 測,走 `_tg_analyze` 會拿到 `tq/too-large`,S20 沒寫是哪一種。
    - **1 秒下限**:門檻是 Kotlin 同大小檔 3 倍,另有 1 秒下限。S20 列的大小(2000 句、5000 列、400 層)下,常數小的平方級演算法都低於 1 秒,量不出平方。
    - **沒列進去的形狀**:#3 的相鄰多個測試屬性區段、#7 的深層巢狀類別。⚠ 同一條鏈裡多個 `.Should()` 也未驗證:每個主詞往回收會走過整條前面的鏈,可能平方,我沒有實跑。
    - 這幾點屬於量測精度,不影響行為。

    引句:「耗時不超過同一大小 Kotlin 檔 `_tg_functions` 的 3 倍(另有 1 秒下限)」

severity: minor
    blocking: 否。

15. **〈用詞〉測試方法:修飾字與回傳型別的文法比現有 `_cs_test_method_pattern` 窄**
    - 修飾字清單缺 `partial`。現有 `_CS_METHOD_MODIFIERS`(file: `scripts/lumos:6692`)有。`[Fact] public partial void A()`(來源產生器產出的測試)會整支漏掉。
    - 回傳型別只寫了元組和泛型。現有 pattern 的字元集是 `[\w.<>,\[\]\?]`(file: `scripts/lumos:6733`)。完整限定的 `System.Threading.Tasks.Task`、可為空的 `Task?`、陣列 `int[]` 在新寫法裡沒定義,字面實作會「哪一步對不上就不算這個測試方法」,靜默漏掉。
    - 〈用詞〉其他細節(`ref`、`global::`)也沒定義。

    引句:「任意順序,存取修飾字可以省略」

severity: minor
    blocking: 否。常見測試方法多半回傳 `void` 或 `Task`。

---

## 已讀,無 finding

- 〈用詞〉斷言、有值斷言、常值、框架:已讀,除 #12 外無 finding。
- 〈範圍〉5 單一版本規則(`tq/not-run`、`tq/catch-no-fail`、`tq/conditional-assert`、`tq/mock-echo`):已讀,實作級細節留給實作,不構成邊界 finding。
- 〈範圍〉6 `.verified.`:已讀,先判種類的順序沒有邊界問題。
- 底層函式效能:`_strip_c_comments(csharp=True, keep_length=True, blank_strings=True)` 與 `_rg_bracket_map` 對 10 種極端形狀都是線性,最慢的 250 萬字元 0.71 s。形狀有大量引號行、未收尾的原始字串、100 萬層大括號、巢狀內插、逐字字串 `""` 重複、未收尾的 `/*`。
- 長度保持:隨機 2 萬筆(含 `\r`、`\x0b`、`\x0c`、`\u2028`、`\x85`、NUL、BOM、astral 字元、各種引號組合)測 `keep_length=True`,長度與換行位置零不符。
- `_tg_pairs` 的 `left.remove` 在每支函式 2000 句上限下不是問題。

最嚴重:major,blocking 共 7 條(#1、#2、#3、#4、#5、#7、#8)。
