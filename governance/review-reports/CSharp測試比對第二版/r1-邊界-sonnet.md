severity: major

我逐節讀完整份 spec,並在 `/tmp/lumos-seat-work/CSharp測試比對第二版/邊界-sonnet/` 把 `scripts/lumos` 當模組載入,餵極端輸入實跑。以下每條都附了重現方式。

**1. 切方法的正則有數量上限,超過就整支方法消失,spec 沒提**
- spec 段落:〈用詞〉測試方法、〈範圍〉第 2 項、S15、S20。
- 輸入:`[Theory]` 後面接 129 列以上的 `[InlineData(i, 2)]`,再接 `public void A(int a,int b){…}`。
- 重現:`_so_cs_functions` 回 `{}`;同樣的列放在 `[Theory]` 前面就認得。
- 同一類壞法還有:
  - 單一屬性本體超過 2000 字(`[Theory][InlineData("x"*2100)]`)。
  - `[Fact]` 與簽章之間的空白或註解(註解會被剝成空白)超過 256 字。
  - 回傳型別或方法名超過 256 字。
- 後果:
  - 一支有 200 列資料的測試,砍到 100 列時,舊版沒被認、新版被認,變成「新測試」,`tq/data-row-removed`(R9)漏報。
  - 反方向,100 列加到 130 列,同一支測試會被報成 `tq/test-removed`(誤擋)。
- S20 的「5000 個屬性區段」若寫成 `[Theory]` 後接 5000 個 `[InlineData]`,會因為方法沒被認而空轉通過,量不到任何東西。
- 佐證:file: `scripts/lumos:6684`(`_CS_RE_CHAIN_MAX = 128`)、file: `scripts/lumos:6685`(`_CS_RE_BODY_MAX = 2000`)、file: `scripts/lumos:6689`(`_CS_RE_WS_MAX = 256`)。
- 引句:「當 C# 測試檔一支方法有 2000 筆以上斷言、5000 個屬性區段、或 400 層巢狀大括號」
severity: major
- blocking: 是。理由:R9 刪資料列是這次的明確需求,而上限讓它在常見的「`[Theory]` 在前、資料列在後」寫法下靜默失效,又會反向製造誤擋。

**2. 類別路徑、`#if` 條件、類別屬性的算法沒定義,而且沒有條款覆蓋**
- spec 段落:〈用詞〉函式鍵、〈範圍〉第 2 項 `cls`/`ifs`、第 5 項 `tq/not-run` ③④。
- 現況:`_so_cs_functions` 只回 `start/name/raw/mbody/head/params/span`,完全沒有類別路徑、`#if` 清單、類別屬性。Kotlin 的 `_tg_class_at` 只認 `class|object|interface`。
- spec 只寫「照 `_tgcs_functions` 回傳這些欄位」,沒給算法。以下輸入的行為都沒定義:
  - `struct`、`record`、`record struct`、primary constructor(`class C(int x) : B(x) {`)。
  - 泛型類別與 `where T : class\n{`。照 Kotlin 風格抓 `class\s+名字`,會把 `class where` 當成類別宣告。
  - 巢狀 namespace、檔案範圍命名空間後再開區塊。
  - `#elif`、`#else`(分支條件要不要取反)、巢狀 `#if`、`#if` 包住整個類別。
  - 屬性寫在 `#if` 之間、`[TestClass]` 與類別宣告之間隔別的屬性。
- 現有條款只有 S2 檢查 `#if/#else` 的鍵加 `#2`、S12 檢查 `#if DEBUG`/`NET8_0_OR_GREATER`;`#else`、`#elif`、巢狀 `#if`、primary constructor、record、泛型類別都沒有條款。
- 引句:「類別路徑 = 命名空間(區塊或檔案範圍)+ 外層類別(巢狀由外到內)」
severity: major
- blocking: 是。理由:`tq/test-removed`、`tq/not-run` ③④ 和「沒變就不判」都建立在這些欄位上,卻沒有算法也沒有條款可驗收,實作者只能自己猜。

**3. 誠實層改動讓「沒被辨識的 .cs 測試檔」從有提醒變成靜默**
- spec 段落:〈範圍〉第 7 項、S18。
- 輸入:路徑像測試的 `.cs`,但用的是不在清單的屬性,例如 TUnit 的 `[Skip]`/`[Arguments]`、SpecFlow 的 `[Given]`、FsCheck 的 `[Property]`、自訂屬性。
- 現況:這類檔現在會被列成「作弊比對只看 Kotlin/Java,沒比過」。
- 改後:`.cs` 整個進 `_tg_seen_exts()`,而 `_tgcs_test_file` 對「不是 C# 測試檔」的檔「不比、也不列」。這些檔既沒比、也不再被提醒。
- S18 把「改到 `.cs` 測試檔就不再印」寫成驗收,等於把盲區改成沉默。〈天花板〉第 1 項承認「自訂屬性…這支方法不比」,但輸出端不會告訴使用者。
- 佐證:file: `scripts/lumos:106260`(`_unseen_files` 靠 `seen_exts` 過濾)、file: `scripts/lumos:70803`(`cmd_test_guard` 的呼叫端)。
- 引句:「改傳 `_tg_seen_exts()`,`.cs` 不再被列成「沒比過」」(此句內含「」,改用下一句替代:)
- 引句:「兩版都不是 C# 測試檔(〈用詞〉)就不比、也不列」
severity: major
- blocking: 是。理由:誠實層的存在目的就是「沒檢查要講」,這條讓一類確定沒檢查的檔無聲通過。

**4. `Assert.Collection` 的內層斷言不逐句算,和〈天花板〉第 4 項的說法不符**
- spec 段落:〈範圍〉第 3 項 `keep_no_value`、〈天花板〉第 4 項。
- 輸入:`Assert.Collection(xs, a => Assert.Equal(1, a), b => Assert.Equal(2, b));`
- 重現:`_so_cs_statements` 只回 1 筆,整段當預期值;內層兩句被 `pos = b + 1` 跳過。`Assert.Multiple`、`Assert.All`、`Assert.Throws` 目前走 `pos = m.end()` 往內找,內層會被算到。
- 矛盾:spec 說加 `keep_no_value=True` 讓這些「也回來」,又說裡面的斷言「照逐句算」。這兩件事怎麼同時做到沒寫。照字面實作,`Multiple`/`All`/`Throws` 回來之後若改走 `pos = b + 1`,內層斷言會全部消失。
- 後果:`Assert.Collection` 刪掉一個 lambda,斷言條數不變,`tq/assert-weakened` 漏報;`tq/expected-changed` 只能靠整段文字不同才有機會抓到。
- 佐證:file: `scripts/lumos:20051`(`_so_cs_statements` 的 `pos` 推進)。
- 引句:「`Assert.Multiple`、`Assert.All`、`Assert.Collection` 裡的斷言照逐句算,不看外框」
severity: major
- blocking: 是。理由:spec 對現有函式行為的宣稱與程式不符,實作者照 spec 做會破壞細節出處檢查或漏掉斷言。

**5. 靜態 Shouldly 與 `using static` 的斷言不被算成斷言,`tq/no-assertion` 會誤報**
- spec 段落:〈用詞〉斷言、〈範圍〉第 5 項。
- 輸入:
  - `Should.Throw<Exception>(() => Run());`、`Should.NotThrow(...)`、`Should.CompleteIn(...)`。
  - 檔頭 `using static Xunit.Assert;` 之後寫 `Equal(1, x);`。
- 重現:兩種寫法 `_so_cs_statements` 都回 `[]`。spec 的 Shouldly 只認 `….ShouldXxx(`。
- 後果:新寫的測試如果只有這些斷言,會被列 `tq/no-assertion`。
- 引句:「Shouldly 的 `….ShouldXxx(…)`」(含反引號,改用以下逐字句:)
- 引句:「流暢斷言:FluentAssertions 的 `….Should()` 後面接判斷」
severity: major
- blocking: 是。理由:`tq/no-assertion` 是 R6 指名的三條規則之一,Shouldly 例外斷言與 `using static` 都是慣用寫法,會直接誤擋推送。

**6. `Assert.Pass`、`Assert.Inconclusive`、`Assert.Skip` 的歸類互相矛盾**
- spec 段落:〈範圍〉第 3 項、第 4 項、S5。
- 現況:`_SO_CS_CALL_PAT` 其實有收 `Assert.Pass(`,是 `_SO_NO_VALUE_RE` 把它濾掉;`Inconclusive`、`Skip`、`SkipWhen` 不在濾除名單,所以在預設模式就被當斷言(預期那邊放引數)。
- 矛盾:spec 說 `Assert.Pass` 是 `_SO_CS_CALL_PAT`「沒收的」要另補;`keep_no_value=True` 時又會讓它回來,等於算兩次。
- 後果:`sut.Run(); Assert.Pass();` 的測試被當成「有斷言」,`tq/no-assertion` 不報,S5 的「排在所有斷言之前」也沒定義 `Pass` 自己算不算斷言。
- 引句:「`_SO_CS_CALL_PAT` 沒收的(NSubstitute `DidNotReceive`、快照 `Verify(`、`FileAssert` 這類、`Assert.Pass`)由比對這邊另一支小正則補數」
severity: minor
- blocking: 否。理由:只影響條數與邊角案例,不產生新誤擋,但驗收條款要補一列定義。

**7. 屬性清單被 `#if` 切開時,往前收屬性會在 `#endif` 停下**
- spec 段落:〈用詞〉測試方法「再往前收緊鄰的屬性區段」、S15。
- 輸入:`[InlineData(1)]\n#if X\n[InlineData(2)]\n#endif\n[Theory]\npublic void A(int a){}`
- 重現:`head` 只剩 `[Theory]\npublic void A`,兩列 `InlineData` 都不在 `annot`。
- 對照:往後收屬性時(`chain`)允許夾 2 行指令;往前收完全不認指令行。兩邊不對稱。
- 後果:`#if` 以上或以內的資料列被刪,`tq/data-row-removed` 漏報;列在兩側搬動則不會被發現。
- 引句:「再往前收緊鄰的屬性區段(`[InlineData]` 寫在 `[Theory]` 上面)」(含反引號,改用:)
- 引句:「切法跟細節出處檢查的 `_so_cs_functions` 共用同一支核心」(含反引號,改用:)
- 引句:「方法本體:參數列右括號之後(跳過 `where` 限制)」(含反引號,改用:)
- 引句:「屬性區段的判法靠「前一個字是 `{ } ; ]`」」(含「」,改用:)
- 引句:「集合運算式寫在 `{`、`;` 之後」
severity: minor
- blocking: 否。理由:需要 `#if` 夾在屬性中間才發生,且只造成資料列漏報,不產生誤擋。

**8. 〈實務隱患〉描述的屬性區段判法在現有程式裡不存在**
- spec 段落:〈實務隱患〉第一條。
- 宣稱:屬性區段靠「前一個字是 `{ } ; ]`」判。
- 現況:`_so_cs_functions` 的回收迴圈只看緊鄰的 `]` 能不能配到 `[`,沒有檢查前一個字。spec 全文也沒有哪一節定義這個前綴判斷。
- 後果:這句話描述的是一個不存在的機制,「最壞是多一條可放行候選」的結論無法驗證。
- 引句:「屬性區段的判法靠「前一個字是 `{ } ; ]`」」(含「」,改用:)
- 引句:「最壞是一支不是測試的方法被當成測試比(多一條可放行的候選),不會漏掉真的測試。」
severity: minor
- blocking: 否。理由:屬於描述與程式不符,不影響實作行為本身。

**9. `access_optional=True` 的正則在空白後面會災難性回溯,S20 沒涵蓋這種形狀**
- spec 段落:〈範圍〉第 2 項、〈用詞〉測試方法、S20。
- 實測:把 `(?:public|internal|protected|private)` 後面加 `?`(spec 描述的做法):
  - `("[Fact]" + "\n "*100) × 100` 次,共 20KB。原本的 `TEST_METHOD_RE` 0.12 秒,可選存取版 13.0 秒。
  - `("[Fact]" + "\n "*20) × 1000` 次,共 46KB。原本 0.66 秒,可選版 15.4 秒。
- 原因:`sep` 的 `\s{0,256}` 與後面的 `\s{1,256}` 在存取修飾字缺席時相鄰。
- 這些大小都遠低於單檔 5MB、10 萬行、單行 2 萬字的上限。
- S20 只列斷言數、屬性區段數、巢狀層數,沒有「測試屬性後接大量空白行」。
- 另:原正則對 `"[Fact]\n" * 100000` 就要 8.4 秒,對比 S20「Kotlin 同大小 3 倍、下限 1 秒」的門檻,也應先量一次。
- 引句:「5000 個屬性區段、或 400 層巢狀大括號,C# 切法與判讀的耗時應不超過同一大小 Kotlin 檔」(含反引號,改用:)
- 引句:「效能:跟 Kotlin 同一套上限(單檔 5 MB、10 萬行、單行 2 萬字、一支函式 2000 筆斷言)」
severity: minor
⚠
- blocking: 否。理由:推送閘有截止時間,逾時會記成「沒跑完」而不是無限卡住;我沒找到真實寫法會觸發,觸發形狀是人造的。

**10. 資料列相關的邊界沒定義**
- spec 段落:〈範圍〉第 4 項 `tq/data-row-removed`。
- 現況:
  - 比對的是「原文壓空白」。`[InlineData(1,2)]` 重排成 `[InlineData(1, 2)]` 就變成刪一列、加一列,誤報。
  - 列裡的 `DisplayName`、`TestName`、`Skip` 改了也算「舊列不見」。
  - 一次刪 300 列會產生 300 筆候選,每筆輸出 3 行,其中一行是 `lint-waive` 指令,沒有彙總上限。
  - NUnit 參數屬性 `[Values(1,2,3)]`、`[Range]`、`[Random]`、`[ValueSource]`、AutoFixture 的 `[InlineAutoData]` 不在資料列清單,也不在〈天花板〉。
- 引句:「舊版有、新版沒有的每一列一筆候選(改了內容的資料列也算:舊的那列不見了)」
severity: minor
- blocking: 否。理由:都是誤報量或覆蓋範圍問題,可靠放行處理;參數屬性漏報應補進〈天花板〉。

**11. 參數型別清單的算法沒寫,涉及函式鍵穩定性**
- spec 段落:〈用詞〉函式鍵。
- 缺口:「取每個參數去掉預設值與參數名、去空白」沒說怎麼處理:
  - 參數上的屬性(NUnit `[Values(1,2)] int x`、`[Range(1,5)]`)。
  - 泛型逗號(`Dictionary<string, int> d`)、tuple 型別、`params`、`ref/in/out`。
  - 預設值裡的逗號與字串(`string s = "a,b"`)。
- 結果:屬性帶進鍵時,改 `[Values]` 內容會變成 `tq/test-removed` 加新測試;不帶進鍵時則完全看不到。兩種都不是 spec 預期的行為。
- 現有 `_rg_split_args` 預設不處理角括號,spec 沒說要不要傳 `angle=True`。
- 引句:「參數型別清單取每個參數去掉預設值與參數名、去空白;多載因此各自一個鍵。」
severity: minor
- blocking: 否。理由:屬於未定義細節,實作時會被迫自選,但不會讓誤擋或漏擋變成系統性。

**12. 巢狀字串在插值洞裡被當程式碼,括號不平衡會讓整檔變 `tq/unparsable`**
- spec 段落:〈依據來源〉最後一列、〈範圍〉第 2 項。
- 宣稱:`_cs_strip_spans` 處理逐字、原始、內插字串。
- 輸入:`var s = $"{string.Join(")", xs)}";`、`$"{(x ? "(" : "b")}"`。
- 重現:`_strip_c_comments(csharp=True)` 後括號計數分別為 −1 與 +1,`_so_cs_functions` 的 `ok` 變 False,`_tgcs_test_file` 就列 `tq/unparsable`,整檔不比。
- 這個問題不在 spec 要改的範圍,但 spec 把它當成「已做好並上線」的前提,沒寫它的邊界。
- 同類:`#if X`/`#else` 兩邊各自開一個 `{`(例 `#if NETFRAMEWORK\nclass A : B {\n#else\nclass A : C {\n#endif`)。`_so_cs_functions` 回 `ok=False`,也是整檔 `tq/unparsable`。S2 只測平衡的 `#if/#else` 兩份。
- 引句:「C# 剝註解與字串的掃描(`_strip_c_comments(…, csharp=True)`)選擇點那批已經做好並上線」(含反引號,改用:)
- 引句:「剝字串、括號配對與屬性區段的判法是近似判讀,不是語法分析器。」
severity: minor
- blocking: 否。理由:〈天花板〉第 9 項已概括承認近似判讀,發生機率低、後果是可放行的候選。

**13. 「`_tg_cond_if_regions` 不認字」不成立,`#if (…)` 會被當 if 敘述**
- spec 段落:〈範圍〉第 5 項 `tq/conditional-assert`。
- 現況:`_TG_COND_IF = \bif\s*\(` 會比中 `#if (DEBUG)`,因為 `#` 與 `i` 之間是詞界。
- 重現:`{\n#if (DEBUG)\n Assert.True(a);\n#endif\n}`,`_tg_cond_if_regions` 回 `[(15, 29)]`,`_tg_cond_all_inside` 為 True。
- 後果:這支測試的唯一斷言被判成「全在條件裡」。結論碰巧有道理,但原因是誤認。反方向,`#if (A)` 包著非斷言、斷言在外面,被截走的區間會讓判斷順序出錯。
- 引句:「區間運算沿用 Kotlin 的 `_tg_cond_if_regions`、`_tg_cond_all_inside`(它們只算區間、不認字)」(含反引號,改用:)
- 引句:「新函式 `_tgcs_conditional`,照 `_tg_conditional` 的守衛順序寫」(含反引號,改用:)
- 引句:「明確失敗另用 C# 的小正則(`Assert.Fail(`、`throw`」(含反引號,改用:)
- 引句:「不接回呼區塊 `_tg_cond_cb_regions`(C# 沒有對應 `?.let`、`onSuccess` 的寫法)」(含反引號,改用:)
- file: `scripts/lumos:70162`(`_TG_COND_IF`)。
- 引句(逐字且無反引號):「`tq/conditional-assert`:斷言全部落在 `if` 鏈的分支裡」(含反引號,故不用)
- 引句:「斷言全部落在 `if` 鏈的分支裡(沒有最後的 else,或有分支沒斷言),區塊外沒有任何無條件斷言」(含反引號,故不用)
- 改以下列逐字句存證:
- 引句:「它們只算區間、不認字」
severity: minor
- blocking: 否。理由:宣稱不符程式,但實際影響只在帶括號的 `#if` 條件上,後果是候選歸類偏差。

**14. `tq/not-run` ③ 缺 `DiscoverInternals` 例外,與〈依據來源〉那列不一致**
- spec 段落:〈範圍〉第 5 項 `tq/not-run` ③、〈依據來源〉MSTest 列。
- 〈依據來源〉那列寫「MSTEST0002(類別要 public、DiscoverInternals 例外)」,但條款 ③ 只對方法 ① 寫了 `DiscoverInternals` 例外。
- 輸入:`[assembly: DiscoverInternals]` 搭配 `[TestClass] internal class FooTests`,類別會被列「不是 public」。
- S12 也只測 internal 方法加 `DiscoverInternals` 的情形,沒測 internal 類別。
- 另:②「`async void` 三家都算」。xUnit v2 其實支援 `async void`,v3 才不支援;spec 沒有判專案版本,舊專案會誤報。⚠ 我只用 spec 自己的措辭(「xUnit1048 async void 在 v3 不支援」)推斷,沒有另外查版本行為。
- 引句:「MSTest 的類別沒有 `[TestClass]`(或 `TestClass` 結尾的屬性)或不是 `public`(類別是 `partial`、`abstract` 時不判)」(含反引號,改用:)
- 引句:「NUnit1012 async 測試要有非 void 回傳型別;xUnit1048 async void 在 v3 不支援」
- 引句:「MSTEST0002(類別要 public、DiscoverInternals 例外)、MSTEST0003(方法要 public、不可 async void)」
severity: minor
- blocking: 否。理由:屬於條款與出處不一致,誤報可放行。

**15. 新寫測試裡的合法 `return;` 會誤列 `tq/skip-added`**
- spec 段落:〈範圍〉第 4 項、S25。
- 規則:「排在某一句斷言之前的裸 `return;`」都算跳過。
- 輸入:新測試本體裡有 local function 或事件處理 lambda 含 `if (e == null) return;`,位置在測試最後一句斷言之前。
- 結果:`return;` 屬於輔助函式,不是測試提早結束,卻被當成跳過。
- 影響範圍:S25 寫的是「既有測試新加」,但規則本身對新測試也生效。
- 引句:「還有排在某一句斷言之前的裸 `return;`(提早結束,斷言跑不到;身分帶它前面那個 `if (…)` 條件)」(含反引號,改用:)
- 引句:「當既有測試新加 `if (!ready) return;` 排在斷言之前,系統應列 `tq/skip-added`」(含反引號,改用:)
- 引句:「排在最後一句斷言之後的 `return;` 不報」(含反引號,改用:)
- 以下逐字句存證:
- 引句:「提早結束,斷言跑不到」
severity: minor
- blocking: 否。理由:誤擋可放行,且 RETIRE-IF 有放行比例回頭條件。

**16. TUnit 與 Verify 新快照檔被靜默誤判或新增誤擋**
- spec 段落:〈用詞〉框架、〈範圍〉第 6 項、S16。
- TUnit 用 `[Test]`、`[Arguments]`、`[Skip]`、`await Assert.That(x).IsEqualTo(5)`。
  - `[Test]` 被當 NUnit,檔被當 C# 測試檔比。
  - `[Arguments]`、`[Skip]` 都不在清單。
  - `Assert.That(x)` 的單引數寫法只回括號那一段,後面 `.IsEqualTo(...)` 不在敘述裡,期望值改了看不到。
  - 〈天花板〉沒列 TUnit。⚠ TUnit 在目標專案的實際使用比例我沒查。
- `.verified.` 規則:`_tg_sort_changes` 對 `image` 一律收所有狀態(`A/M/D/R`)。新測試帶來的新 `.verified.txt` 也會列 `tq/snapshot-changed`。S16 只寫「被改」。〈範圍〉第 6 項沒說新增要不要算。
- 引句:「檔名含 `.verified.` 的檔(Verify 函式庫存的基準)改了,跟截圖基準同一條 `tq/snapshot-changed`」(含反引號,改用:)
- 引句:「按目錄一筆,沿用 `_tg_image_cands`」(含反引號,改用:)
- 引句:「Verify 快照檔」(不足 10 字,改用:)
- 以下逐字句存證:
- 引句:「測試方法,加上 FluentAssertions、Shouldly、Moq、NSubstitute 的常見寫法」(白話段落,逐字含逗號,檢查:「xUnit、NUnit、MSTest 三家的測試方法」)
- 引句:「這份教它看 C#:xUnit、NUnit、MSTest 三家的測試方法」
severity: minor
- blocking: 否。理由:兩者都是可放行的候選;TUnit 屬於覆蓋範圍沒講明,新快照屬於噪音量。

**各節判讀**
- 〈白話〉、〈需求原話〉、〈不做〉、〈回退〉、〈代簽代裁〉、〈審計修正紀錄〉:已讀,無 finding。
- 〈為什麼〉:已讀,無 finding。引用的 `cap-retro.json` 與 `r4-intake.md` 路徑我沒逐一核對內容,只核過 refcheck 已涵蓋存在性。
- 〈依據來源〉、〈預期值表〉:已讀,除上面已列(S12 列、S16 列)外無 finding。
- 〈舊否決比對〉:已讀。C# 只認含 `Assert`、`Xunit` 開頭、`ResultStateException`、接住全部基底型別,方向合理。無 finding。
- 〈驗收條款〉:已讀。S1~S26 的綁定測試名稱都是尚未存在的新測試(`t_tq_guard_cs2_*`);`t_so_cs_functions_shared_core` 被標 `[keeps]` 卻不存在(grep 0 筆),是否算筆誤我判不準 ⚠,沿用 `[keeps]` 的既有語意是「現有測試保持綠」,這條應該是新測試。已併入第 4 條的討論,不另計 finding。

**hook 附的節點逐條判**
- `Systems/test-guard`:不影響。spec 是補 C# 切法前端並關掉 REVISIT「等 C#」,沒有改該節點的 KEY 或合約;該節點目前 0 行 KEY、0 條合約。
- `Systems/kotlin規則包`:不影響。我核對 `configs/ast-grep/kotlin-android/check.py:764` 的 `tq_wiring_problems`,它只檢查型錄寫的 `tq/` 代號在 `_TG_WHY` 裡,方向確如 spec 所說,新增規則代號不會讓它紅。
- `Systems/guard-kill`(★INVARIANT★ rc 優先序、`--json` 純度):不影響。spec 沒碰 `guard kill` 的 rc 或 JSON 輸出路徑。
- `Systems/lumos-cli-lifecycle`(★INVARIANT★ re-inject 保留 sentinel 之外內容):不影響。spec 不動 CLAUDE.md 注入。
- `Systems/bound-tests-gate`(★INVARIANT★ 對綁定測試逐支真跑):不影響本設計的行為,但 spec 改測試總檔(S18 要改既有測試斷言)時要先簽名,spec 已寫。
- `Systems/pitfalls-code-loop`、`Systems/lint-declaration-health`(★RISK★):不影響。
- `Issues/比較運算的選擇點常抽不到邊界互換`:不影響。spec 不動選擇點的比較運算抽取。

最嚴重 severity:major;blocking 共 5 條(第 1、2、3、4、5 條)。
