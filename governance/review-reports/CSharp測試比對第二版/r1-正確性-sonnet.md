severity: major

審查範圍:逐節讀完 r1-snapshot.md。〈白話〉〈需求原話〉〈為什麼〉〈不做〉〈回退〉〈代簽代裁〉〈審計修正紀錄〉已讀,無 finding。其餘各節的問題如下。實跑都是用 `python3.14` 載入 `scripts/lumos`,在臨時 repo 裡跑,不改 repo。

1. 〈範圍〉第 4 項「哪些測試要判」:改類別屬性或修飾字會讓整個類別的舊測試被當成新測試重判
severity: major
blocking: 是(照此實作會誤擋推送,而且是常見改法)
引句:「所以既有測試只被 `#if DEBUG` 包住、或所在類別被拿掉 `[TestClass]`,本體沒動也照判(`tq/not-run` 才抓得到)」
- 問題:「沒變就不判」的條件把 `cls`(類別屬性與修飾字)和 `ifs` 也放進去。
  - 類別上加 `[Trait("Category","X")]`、`[Collection("db")]`、`sealed`,或用 `#if` 包住一段,都會讓那個類別的每支測試通過這道判斷。
  - 通過後,`_tgcs_fn_cands` 照 Kotlin 的形狀跑 `_tgcs_fn_findings`,也就是 no-assertion、catch-no-fail、mock-echo、conditional-assert 這些單一版本規則。
  - 整類沒動過的舊測試因此冒出一批新候選,指紋都是新的,block 模式會擋。
- 輸入:舊版是有 50 支測試的類別,其中 N 支用 `AssertValid(r);` 這類輔助方法斷言(〈天花板〉4 承認不算斷言)。新版只在類別上加一個 `[Trait]`。預期結果是零候選,依設計會出 N 筆 `tq/no-assertion`。
- 佐證:file: `scripts/lumos:70360`。`_tg_fn_cands` 現況是只有 sig 或 annot 變了才往下判;spec 另外擴大了觸發條件,卻沒限制往下跑哪些規則。
- 缺口:只有 `tq/not-run` 需要因為類別變動而重判,其他規則該用舊版比較,spec 沒寫。

2. 〈範圍〉第 3 項「期望值」:spec 假設實際那邊有「第二個以後的引數」,程式實際不存在
severity: major
blocking: 是(S6 精度那一列的預期值做不到)
引句:「外加實際那邊第二個以後不是字串常值的引數(精度、比較器;`Assert.Equal(1.0, x, 2)` 改成精度 1 算期望值被改)」
- 實跑:`_so_cs_statements` 對 `Assert.Equal(1.0, x, 2)` 回 exp=['1.0']、act=['x']。對 `Assert.Equal(1.0, x, 1)` 回的完全一樣,第三個引數被丟掉。
- 佐證:file: `scripts/lumos:20007`。`_so_pick` 的回傳是 `[args[i]], [args[1-i]]`,只留兩個引數。
- 影響:要實作這條,比對端得自己重切引數,或改 `_so_pick`。spec 兩者都沒寫,還說「照現有判法」。
- 連帶:`Assert.AreEqual(5, x, message)` 的 message 若是變數或 `string.Format(...)`,不是字串常值,依這條會被算成期望值,改訊息會誤報。NUnit 的 `Assert.AreEqual(e, a, "m {0}", arg)` 的格式引數也一樣。

3. 〈範圍〉第 3 項「配對分組鍵」:單一引數的斷言沒有「實際那邊的第一個」,分組鍵會塌成同一組
severity: major
blocking: 是
引句:「靜態斷言是「類別名加方法名(方向互換的兩個歸成一個,見下)加實際那邊的第一個」」
- 實跑:`Assert.True(ok)`、`Assert.True(r.IsValid)`、`Assert.Single(list)` 的 act 都是 []。`Assert.Null`、`Assert.NotNull` 在 keep_no_value 下 act 是什麼,spec 沒定義,但方向互換表要靠它分組。
- 輸入:舊版 `Assert.True(user.IsActive);`,新版只換成 `Assert.True(order.IsPaid);`。分組鍵都是 (Assert, True/False, "")。舊的不見、新的多一句,被配成一對,期望值不同,報 `tq/expected-changed`。
- 矛盾:S6 寫「刪一句加一句不同實際值的不報」,這裡對 True/False/Null 這類斷言做不到。
- 對照:Kotlin 的 `_tg_pair_key`(`scripts/lumos:69355` 附近)對 flip 類把 args 放進鍵,所以不會這樣。

4. 〈範圍〉第 3 項:`Assert.That` 的「預期那邊是約束」不是現況,約束名已被抹掉
severity: major
blocking: 是
引句:「`Assert.That` 的預期那邊是約束,所以 `Is.EqualTo(5)` 改 `Is.EqualTo(6)` 算」
- 實跑:`Assert.That(x, Is.GreaterThan(5))`、`Is.LessThan(5)`、`Is.EqualTo(5)`、`Is.Not.EqualTo(5)` 的 exp 全是 `[' (5)']`,act 全是 ['x']。
  - 原因:`_so_cs_no_constraint`(`scripts/lumos:20023`)把 `Is.xxx` 這段整個抹掉,只剩括號裡的值。
- `Assert.That(flag, Is.True)` 與 `Is.False` 的 exp 都是 ['flag'],而且方向互換表只列了 `IsTrue`/`IsFalse` 這種經典名稱。
- 漏報:NUnit 現行主流寫法 `Assert.That(flag, Is.True)` 改成 `Is.False`,`GreaterThan` 改 `LessThan`,三關都過:
  - 不報 expected-changed;
  - 斷言條數不變;
  - 相等比對條數不變(0→0)。
- 只有 `Is.EqualTo` 變 `Is.Not.EqualTo` 會被 assert-weakened 的相等條數撞到,不是被 expected-changed 抓到。

5. 〈範圍〉第 3 項與〈天花板〉4:`keep_no_value` 和 `Multiple`/`All`/`Collection` 的計數描述與程式不符
severity: major
blocking: 是
引句:「`Assert.Multiple`、`Assert.All`、`Assert.Collection` 裡的斷言照逐句算,不看外框。」
- 實跑一:`Assert.Collection(l, i => Assert.Equal(1,i), i => Assert.Equal(2,i))` 現況只回 1 句,內層兩個 Equal 因 `pos = b + 1` 被跳過,沒有逐句算。`Collection` 不在 `_SO_NO_VALUE_RE`。
- 實跑二:`Assert.Multiple(...)` 現況不回外框、回內層兩句,因為 `_SO_NO_VALUE_RE` 命中時 `pos = m.end()` 往裡找。
- 問題:spec 只說傳 `keep_no_value=True` 讓這些「也回來」,沒說回來之後 `pos` 往哪走。
  - 若直接 fall through 到 `pos = b + 1`(file: `scripts/lumos:20077`),`Multiple`/`All`/`Throws(()=>{…})` 內層斷言全不算,把斷言包進或拆出 `Assert.Multiple`,條數就變,誤報 `tq/assert-weakened`。
  - 若外框與內層都算,`Assert.Multiple` 包三句變四句,拆掉變三句,同樣誤報。
  - spec 兩種都沒選。
- 連帶:`Assert.Pass` 在 `_SO_CS_CALL_PAT` 其實收得到(`Assert\.(\w+)` 命中,只是被 `_SO_NO_VALUE_RE` 跳過)。spec 說「沒收的」並另用小正則補數,keep_no_value=True 時會重複算兩次。
- 連帶:`Assert.Fail`、`Inconclusive`、`Skip`、`Ignore` 都會被當成斷言,所以只有 `Assert.Inconclusive("todo")` 的新測試不會報 `tq/no-assertion`。

6. 〈範圍〉第 5 項 `tq/catch-no-fail`(丙):先捕捉例外、事後在 try 外斷言的常見寫法會被誤報
severity: major
blocking: 是
引句:「(丙,R6 指名的「catch 裡只印 log」)try 裡沒有斷言、catch 接 `Exception` 或沒寫型別、catch 裡有東西但沒有 `throw`、斷言、`Assert.Fail`。」
- 輸入(S13 的第三列沒排除):
  ```
  Exception caught = null;
  try { sut.Run(); } catch (Exception ex) { caught = ex; }
  Assert.NotNull(caught);
  ```
  - try 無斷言、catch 接 Exception、catch 有 `caught = ex;`,沒有 throw 或斷言,符合(丙),報 `tq/catch-no-fail`。
  - 但斷言在 try 之後。這是 `Assert.Throws` 與 `Record.Exception` 普及前的標準寫法,也是工具方法回傳 Result 的 `catch (Exception e) { return Result.Fail(e); }`。
- 缺口:(丙)沒有「try 區塊後面有斷言就不報」的條件。
- 小補:(甲)的豁免只列 `Assert.Fail`、`Assert.Throws…`。`try { Run(); throw new XunitException("no throw"); } catch (InvalidOperationException) { }` 與 `Assert.True(false)` 這種「沒丟就失敗」的寫法會被當(甲)報。

7. 〈範圍〉第 6 項 Verify 快照檔:新增 `.verified.*` 也會擋,與 S16「被改」不符
severity: major
blocking: 是
引句:「檔名含 `.verified.` 的檔(Verify 函式庫存的基準)改了,跟截圖基準同一條 `tq/snapshot-changed`(按目錄一筆,沿用 `_tg_image_cands`)」
- 實跑:臨時 repo 新增 `app/src/test/screenshots/new.png`,`_tg_analyze` 回 `tq/snapshot-changed`(目錄 `app/src/test/screenshots`)。
- 佐證:file: `scripts/lumos:69786`。`_tg_sort_changes` 對 kind==image 的列不分 A/M/D 一律進 `images`,`_tg_image_cands` 也沒有狀態過濾。
- 影響:Verify 的正常流程是新測試第一次跑產生 `.received.txt`,人核可後存成 `.verified.txt`。每個新 Verify 測試連同它的新基準檔一起推,都會被擋、要放行。S16 與預期值表都只寫「內容改了」。
- 另:Kotlin 的 image 判定還有 `_TG_IMG_NOT`(排除 docs/ 等目錄)與路徑必須是測試路徑的條件,spec 的 `.verified.` 判法是路徑不分,兩者對不上。

8. 〈範圍〉第 3 項方向互換表:`Equal`↔`NotEqual` 等整句反轉不報
severity: minor
blocking: 否(漏報的是較少見的竄改手法,表格補列就能處理)
引句:「方向互換表:`True`↔`False`、`IsTrue`↔`IsFalse`、`Null`↔`NotNull`、`IsNull`↔`IsNotNull`、`Empty`↔`NotEmpty`、`IsEmpty`↔`IsNotEmpty`(換方向算期望值被改)」
- 輸入:`Assert.Equal(5, x)` 改 `Assert.NotEqual(5, x)`。分組鍵含方法名,所以兩邊是不同組。`NotEqual` 又算相等比對,條數與相等條數都沒變,所以不報。
- 同類:`Same`↔`NotSame`、`Contains`↔`DoesNotContain`、`StartsWith` 與 `DoesNotMatch` 這類。
- 同類:`Assert.Throws<ArgumentNullException>` 改 `Assert.ThrowsAny<Exception>`,或 `IsType<Dog>` 改 `IsAssignableFrom<Animal>`。`_SO_NO_VALUE_RE` 命中的 exp 是 None,泛型型別不進期望值,同樣不報。

9. 〈範圍〉第 3 項「主詞」:流暢斷言的主詞取法在 `{` 與 `if` 之後會取錯
severity: minor
blocking: 否(只影響分組準度,錯的方向是少報)
引句:「流暢斷言是主詞。」
- 實跑:`_so_cs_statements` 的敘述起點是往回找最近的 `;{}`。
  - `new[] {1,2}.Should().Equal(1,2)` 得到的敘述是 `.Should().Equal(1,2)`,主詞是空字串,兩句這種斷言會落進同一組。
  - `if (c) r.Should().Be(1)` 的敘述原文帶著 `if (c) `,條件一改主詞就不同。
  - `x.Should().NotBeNull().And.Be(5)` 被切成兩句,第二句的原文是整串。
- spec 說「整條判斷鏈」算期望值,實際是兩條敘述各自配對;結果可能對,但跟 spec 描述的資料形狀不同。

10. 〈範圍〉第 4 項 `tq/data-row-removed`:資料列只「壓空白」,整理格式會逐列誤報
severity: minor
blocking: 否(只在格式整理那次推送出現,可放行)
引句:「資料列屬性 `InlineData`、`TestCase`、`DataRow`(名字化簡後比;原文壓空白當內容)兩版多重集合相比」
- 輸入:`[InlineData(1,2)]` 被 dotnet format 或 csharpier 整成 `[InlineData(1, 2)]`。「壓空白」只把連續空白壓成一個,不會補或去逗號後的空白,所以每一列都算「舊版有、新版沒有」,每列一筆候選。
- 對照:Kotlin 的身分用 `_tg_ident`(字串外的空白整理),spec 沒指定同一支。

11. 〈範圍〉第 1 項 / S17:`#if`/`#else` 兩支各開一個大括號,整檔被判 `tq/unparsable`
severity: minor
blocking: 否(出現頻率低,可放行)
引句:「照 Kotlin 測試檔同一套處理超長行(抹掉另列 `tq/too-large`)與括號配不平或含 NUL(`tq/unparsable`)」
- 實跑:`#if NET48 / public class A : Base { / #else / public class A { / #endif` 搭配一個 `}`,`_so_cs_functions` 的 ok 回 False。另一種是 `#if` 的兩支各開一個 `if (…) {`。
- 後果:這檔每次被推都多一筆新指紋的 `tq/unparsable`,而且整檔不比。Kotlin 沒有預處理器,所以這條搬過來沒考慮 `#if`。

12. 〈範圍〉第 5 項 `tq/conditional-assert`:`#if (...)` 被 `_TG_COND_IF` 當成 if 鏈
severity: minor
blocking: 否
引句:「區間運算沿用 Kotlin 的 `_tg_cond_if_regions`、`_tg_cond_all_inside`(它們只算區間、不認字)」
- 實跑:`_TG_COND_IF.search("#if (NET8_0)\n Assert.Equal(1,x);\n#endif")` 回 True,因為 `\bif\s*\(` 在 `#` 後面成立。
- 結果:本體裡寫 `#if (NET8_0)` 包住唯一斷言,會被當成條件區塊,可能誤報 `tq/conditional-assert`。「不認字」這個說法沒考慮 C# 預處理字樣。

13. 〈範圍〉第 4 項 `tq/skip-added` 的裸 `return;`:lambda 或區域函式裡的提早 return 會誤報,`return Task.CompletedTask;` 抓不到
severity: minor
blocking: 否(誤報可放行;漏報的寫法算〈天花板〉5 一類)
引句:「還有排在某一句斷言之前的裸 `return;`(提早結束,斷言跑不到;身分帶它前面那個 `if (…)` 條件)」
- 誤報輸入:新測試裡寫 `handler = e => { if (e.Handled) return; Assert.Equal(1, e.Id); };`。這是事件處理 lambda 的 return,不是測試本體的提早結束。身分是整個敘述,新版比舊版多就報,新測試也一樣。
- 漏報輸入:非 async 的 `Task` 測試寫 `if (!ready) return Task.CompletedTask;`,不是裸 `return;`。
- 缺口:裸 `return;` 前面沒有 `if` 時身分怎麼取,spec 沒寫。

14. 可執行性缺口:函式鍵所需的類別路徑與 `#if` 條件抽取演算法沒定義
severity: minor
blocking: 否(實作時補演算法即可,但設計審應要求寫出)
引句:「類別路徑 = 命名空間(區塊或檔案範圍)+ 外層類別(巢狀由外到內);參數型別清單取每個參數去掉預設值與參數名、去空白」
- 沒寫的部分:
  - 怎麼從括號表找外層 `class`、`struct`、`record`、`interface`,以及 `where T : class` 約束裡的 `class` 字樣。
  - `#elif`、`#else` 分支的 `ifs` 是記原條件還是否定式。這直接影響 ④ 的「這次才有」判斷。
  - 參數切分要不要處理泛型逗號。`_so_cs_statements` 切引數用的是 `angle=False`,`Dictionary<string, int> d` 會被切成兩段。
- 一個實測事實:`_so_cs_functions` 的 `mbody` 實際是從參數列的 `(` 開始(`stripped[p:end]`,`scripts/lumos:19945`),不是〈用詞〉「方法本體」說的「參數列右括號之後」。沿用 `_so_cs_statements` 時要自己切,spec 沒說。

15. 條款綁定與交叉引用瑕疵
severity: minor
blocking: 否
引句:「[S26] 當細節出處檢查改用共用的切法核心與 `keep_no_value` 參數後,它的既有 C# 測試應照綠 [test:t_so_cs_functions_shared_core] [keeps] [scope:2,3]」
- 問題:`t_so_cs_functions_shared_core` 在 `scripts/test_lumos.py` 與整個 repo(除了治理帳)都沒有這個測試名。
  - 規格閘對 `[keeps]` 的規矩是「在計劃第一次進 git 的提交之前就整字存在」。
  - 計劃目前被判風險高,沒走這條檢查。
- 另一處:PRIOR-ART 寫「出處:〈依據來源〉前四列」,但它引用的 xUnit1004、xUnit1048、NUnit1012 在表的第 5 到 7 列,前四列沒有。

全部交叉引用(〈範圍〉第 2、6、7 項、〈代簽代裁〉第 1 項、〈天花板〉、〈不做〉)都找得到目標。

**合約節點(lumos 自動附加)逐條判:**
- `lumos-cli-lifecycle` 的 re-inject 合約:不影響。這份只動 test-guard 的比對與說明字串,不碰 sentinel 與 CLAUDE.md 注入。
- `guard-kill` 的 rc 優先序與 `--json` 純度:不影響。沒動 guard kill 的輸出。
- `bound-tests-gate`:受影響。S26 的 keeps 綁定指向不存在的測試名,見第 15 條。
- `kotlin規則包` / `check.py`:不影響。spec 對 `tq_wiring_problems` 的說法與我看到的一致,只檢查型錄代號在 `_TG_WHY` 裡。
- `pitfalls-code-loop` 與 `lint-declaration-health` 的 ★RISK★:本份沒有題外的改動,「推送前守衛的誤擋」就是這份的主風險,見第 1、3、6、7 條。

**效能與回退:**
- 效能:實測 1 MB 與 5 MB 的 C# 原文,剝註解約 0.06 秒與 0.31 秒,括號表約 0.04 秒與 0.21 秒。2500 句斷言、5000 支方法、400 層巢狀、20 萬行空白的切法都在 0.1 秒內。沒有效能 finding。
- 回退:〈回退〉說還原提交即可,與我讀到的程式結構一致。唯一要補的是,所有 `.cs` 現在都會被讀進比對(正式碼只做判斷、不出候選),比對端任何未預期的例外在新增告警閘裡會記成「沒跑完」並擋下(`scripts/lumos:55979` 附近 `_lint_new_guard`),所以實作端的程式錯會讓任何改到 `.cs` 的推送被擋。

最嚴重 severity:major;blocking 共 7 條(第 1 到 7 條)。
