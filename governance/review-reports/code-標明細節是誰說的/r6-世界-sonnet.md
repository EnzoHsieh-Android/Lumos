severity: minor

# 第 6 輪 世界席(世界-sonnet)報告

我把五處修補逐項造輸入跑過,又拿官方文件與規格對照。修補本身沒有找到 major。找到五條 minor,都是「漏報或誤報一個邊角值」,這支指令本來就只提示。其中一條是第 5 輪修補延伸出來的誤報。

## 發現

### F1 C# 數字前綴後面直接接底線(`0b_` 與 `0x_`),硬寫的預期值整個消失
severity: minor
blocking: no
引句:「0[xX][0-9a-fA-F][0-9a-fA-F_]*[uUlL]{0,2}|0[bB][01][01_]*[uUlL]{0,2}」
依據: repro: `python3.14 r1.py`(載入 `scripts/lumos` 與修前的 `old_lumos`,對 `Assert.Equal(0b_0010_1010, x);` 取出預期值)
```
修後 [] [('num', '42')]
修前 [] [('num', '42')]
```
來源:https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/builtin-types/integral-numeric-types
- 輸入:C# 測試 `Assert.Equal(0b_0010_1010, x);`。微軟文件的範例就寫 `var binaryLiteral = 0b_0010_1010;`,並說底線可以用在所有數字字面值。
- 走到的段:數字切詞的十六進位與二進位寫法。那兩條寫法要求前綴後面緊接一個數字,所以 `0b_0010_1010` 與 `0x_FF` 不算數字,被切成英數詞 `0b_0010_1010`。
- 錯在哪:`_so_expr_values` 只從程式碼取數字,英數詞不取。這支測試的預期值是空的,也不算「認不出預期值」(`blind` 為假),「沒查」清單裡也沒有。42 就這樣無聲不見了。同一個值寫成 `0b0010_1010` 就會列出 42。
- 歸因:有證據的原有漏查。修前與修後輸出相同,第 5 輪沒有動到切詞。

### F2 C# 11 的 `$$"""` 原始內插字串裡,單層大括號被當成內插洞整段抹掉
severity: minor
blocking: no
引句:「body = re.sub(r"\{\{|\}\}|\{[^{}]*\}", lambda m: m.group()[0] if m.group() in ("{{", "}}") else " ", body)」
依據: repro: `python3.14 r2.py`(預期值是微軟文件範例的形狀,內層物件沒有洞)
```
修後 [('word', 'Seattle'), ('word', 'city'), ('word', 'coordinates'), ('word', 'n')]
修前 [('word', 'Seattle'), ('word', 'city'), ('word', 'coordinates'), ('word', 'n')]
```
來源:https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/tokens/raw-string
- 輸入:`Assert.Equal($$"""{"city": "Seattle", "coordinates": {"zip": 98101, "code": "E7742"}, "n": {{n}}}""", json);`
- 文件寫明:用兩個 `$` 時,單個 `{` 或 `}` 是字面字元,雙大括號才是內插洞。這個切法不分 `$` 的個數,一律把 `{…}` 當洞,又把 `{{` 還原成 `{`。
- 錯在哪:內層物件 `{"zip": 98101, "code": "E7742"}` 整段被換成空白,98101 與 E7742 沒有進預期值,也沒有任何「沒查」的提示。文件說 `$$"""` 的用途就是在輸出裡放 JSON 的大括號,所以這是主要用法。洞的名字 `n` 反而被當成寫死的值。
- 歸因:有證據的原有漏查。修前與修後輸出相同。

### F3 FluentAssertions 的 `ContainInOrder` 這一族,後面的理由字串被當成預期值(第 5 輪新增三個名字也踩到)
severity: minor
blocking: no
引句:「"ContainInOrder": None, "NotContainInOrder": None, "ContainInConsecutiveOrder": None, "NotContainInConsecutiveOrder": None}」
依據: repro: `python3.14 r3.py`(輸入 `list.Should().NotContainInOrder(unwanted, "reason 5533");` 與 `list.Should().ContainInOrder(wanted, "reason 5533");`)
```
修後 [('num', '5533'), ('word', 'reason')] [('num', '5533'), ('word', 'reason')]
修前 [] [('num', '5533'), ('word', 'reason')]
```
來源:https://raw.githubusercontent.com/fluentassertions/fluentassertions/main/Src/FluentAssertions/Collections/GenericCollectionAssertions.cs
- 原始碼第 1199、1262、2796、2868 行,四個方法都有 `(IEnumerable<T> expected, string because = "", params object[] becauseArgs)` 這個多載。`None` 表示全部參數都算預期值,所以第二格的理由文字被當成寫死的值。
- 這個修補自己的註解寫「後面是理由」,同一個檔的 `Equal` 分支卻有處理「清單加理由只看清單」。這四個沒有同樣處理。
- 錯在哪:`unwanted` 是變數時,理由裡的 `reason` 與 5533 被當成要問人的值,會佔掉五題名額。
- 歸因:`ContainInOrder` 是有證據的原有漏查(修前修後相同)。`NotContainInOrder`、`ContainInConsecutiveOrder`、`NotContainInConsecutiveOrder` 是有證據的修復回歸。修前只取第一格,理由不進來;修後理由進來。這一輪的好處是 `NotContainInOrder(7743, 7744)` 的第二個值現在抓得到。
- 這批案例只有 `params` 的寫法,沒有「清單加理由」的寫法,所以測試守不到。

### F4 FluentAssertions 8.9 新增的 `BeEqualTo(params T[])` 只取第一個值
severity: minor
blocking: no
引句:「return args[:_SO_CS_ARGC.get(name, 1)]」
依據: repro: `python3.14 r4.py`(輸入 `list.Should().BeEqualTo(7771, 7772, 7773);`,並用 `Equal` 對照)
```
修後 [('num', '7771')] [('num', '7771'), ('num', '7772'), ('num', '7773')]
修前 [('num', '7771')] [('num', '7771'), ('num', '7772'), ('num', '7773')]
```
來源:https://raw.githubusercontent.com/fluentassertions/fluentassertions/main/docs/_pages/releases.md
- 發行說明 8.9.0:「Added `BeEqualTo` and `NotBeEqualTo` to the collection assertions as a more fluent alternative to `Equal`」。原始碼裡 `Equal(params T[])` 已標 `EditorBrowsable(Never)`,`BeEqualTo` 是它的接班。
- 這個修補的 `_so_cs_should` 只對名字 `Equal` 收整串,`BeEqualTo` 落到預設的第一格。7772 與 7773 無聲消失;7771 還在,所以不算「認不出預期值」。
- 歸因:有證據的原有漏查。修前與修後相同。

### F5 NUnit 4 的 `ClassicAssert.*` 跟認得的斷言混在同一支測試裡,值無聲消失
severity: minor
blocking: no
引句:「_SO_CS_CALL_RE = re.compile(r"\b(Assert|StringAssert|CollectionAssert)\s*+\.\s*+(\w++)" + _SO_CS_GEN」
依據: repro: `python3.14 r5.py`(同一支測試放 `Assert.That(f(), Is.EqualTo(7791));` 與 `ClassicAssert.AreEqual(7788, g());`,跑到 `_so_only_new` 看「沒查」)
```
修後 [('num', '7791')] 沒查: []
修前 [('num', '7791')] 沒查: []
```
來源:https://docs.nunit.org/articles/nunit/release-notes/Nunit4.0-MigrationGuide.html
- 遷移指南:手動遷移要「Convert `Assert.AreEqual` into `ClassicAssert.AreEqual`」。
- 輸入:7788 只出現在 `ClassicAssert.AreEqual(7788, g())`。正則的 `\bAssert` 在 `ClassicAssert` 裡沒有字邊界,所以認不得。「像斷言但認不得」那條正則(`_SO_ODD_RE`)只認不帶前綴的呼叫名,也沒抓到。
- 錯在哪:這支測試沒有任何提示。7788 沒進預期值,沒進「沒查」,反而被當成測試輸入。只有這一種斷言時還會被列成「認不出預期值」,混用時就不會。
- 歸因:有證據的原有漏查。修前與修後相同。

## 三問

**① 原本的問題真的修好了嗎?**
- 五處我都自己造輸入跑過,沒有找到修補沒修好的地方。
  - 時間上限:跑 `t_spec_origin_hard_stop` 共 13 項全過。另外讓一個 `sleep` 子程序卡著、上限 0.5 秒,結果回 None、用時 0.51 秒、子程序已消失。
  - 沒有標註的測試檔:對隨機字串(三萬組、Kotlin 與 C# 各一)跑 `_strip_c_comments` 與 `_so_unmarked_test`,沒有例外。
  - 註解掉的原話:`_SO_QUOTE_HID_RE` 對 300 萬字元的惡意行最慢 0.24 秒,是線性。`<!-->`、圍欄裡的 `<!--`、引用行裡沒關的 `<!--` 都沒有誤傷正常原話。
- 我只重跑了 hard_stop 這一支測試。其餘測試沒有重跑,有關係的是 F3 的測試守不到「清單加理由」。

**② 修補處的正常、錯誤與相鄰呼叫路徑還成立嗎?**
- 時間上限:舊的處理函式不是預設值時不設,只還原成預設值,跟進場前的條件一致。計時器是一次性的,收尾時歸零。收尾時鬧鐘剛響不丟結果,例外照常往外傳。
- 約束語法:字串裡的 `Is.Valid` 會留下,原始字串 `"""say "Is.Null" 7737"""` 也留下。
- 集合斷言:新增的三個名字讓 `NotContainInOrder(7743, 7744)` 兩個值都抓到,代價是 F3 的理由字串誤報。

**③ 新發現的同一個案例,在修前與修後各是什麼結果?**
- F1、F2、F4、F5 修前修後相同,是原有漏查。
- F3 的三個新增名字修前不誤報、修後誤報,是修復回歸;`ContainInOrder` 本身修前修後相同。

### 方向(只寫方向,沒有列成發現)
- 「測試寫死的數字」本身已有現成偵測。tsDetect 的 Magic Number Test 規則就是斷言的參數帶數字字面值。研究也指出它在工具之間差異很大,而且 LLM 產生的測試裡出現率達 91.82% 到 99.72%(來源 https://arxiv.org/html/2410.10628)。這類現成規則只回答「有沒有寫死」,不回答「是誰說的」。這份計劃的原話對照是現成工具沒有的那一層,我沒有找到文件說這條路走不通。
- Python 官方文件(https://docs.python.org/3/library/signal.html)寫明:純 C 實作的長時間計算,例如大段文字的正則比對,訊號處理函式要等它跑完才會執行。所以最外層的 SIGALRM 硬上限擋不住正則在 C 裡卡住。我用三百萬字元的最壞輸入量了新增的那條正則,不構成問題。這個上限能擋的是 Python 迴圈,擋不了單次正則,後者要靠各條正則自己的上限(佔有量詞與長度上限)。

## 固定席
- `lumos-cli-read`、`lumos-cli-lifecycle`:不受影響,這份改動沒碰搜尋、`re-inject` 與安裝路徑。
- `guard-kill`、`bound-tests-gate`:不受影響。條款多綁 20 支測試是計劃檔的內容,不是這些合約本身。
- `pitfalls-code-loop`、`loop-convergence-recording`、`design-loop`:不受影響。新指令只提示、不改任何一道閘的回傳碼,我只讀了指令本體與規格閘、`spec-trace` 的呼叫點,沒有動到這幾篇管的程式。
- `測試假綠形態`:沒有被改壞,但 F3 說明「清單加理由」的寫法沒有案例,這是一個測試守不到的缺口。

整份最高等級:minor
