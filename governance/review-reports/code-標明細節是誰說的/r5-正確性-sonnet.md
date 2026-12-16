severity: major

### F1 第 4 輪拿掉「名字像測試檔」判斷後,認不出的 `FooTest.kt` 與 `FooSpec.kt` 改成完全不報,規格閘印「0 題」卻沒說沒查
severity: major
blocking: no
引句:「這種測試寫法(Kotest 的 …Spec)不認得,沒查」
依據: repro: 在臨時 git 目錄放一支只有 JUnit3 寫法的 `FooTest.kt`,對修前、修後的 `_so_scan` 各跑一次
```
$ python3.14 h9.py   # _so_scan("g","HEAD",...),g/FooTest.kt 內容:class FooTest : TestCase() { fun testPrice() { assertEquals(4242, calc(3)) } }
new {'tests': [], 'unchecked': [], 'touched': True}
old {'tests': [], 'unchecked': [{'file': 'FooTest.kt', 'why': '名字像測試檔,但裡面沒有認得的測試標註,沒查'}], 'touched': True}
```
- 輸入:Kotlin 檔名以 `Test` 或 `Spec` 結尾、沒有 `@Test` 標註。例子是 JUnit3 的 `TestCase` 繼承,以及 Spek 的 `object FooSpec : Spek({ … })`。兩種各跑一次。
- 走到:`_so_scan_new` 的 `not has_test and not testish` 分支。
  - 修前 `_SO_NAMED_TEST_RE` 看檔名,把這種檔列進「沒查」。
  - 修後改成只看 `_SO_KOTEST_RE`,而那條只認 `: FunSpec(`、`: DescribeSpec(` 等九種 Kotest 繼承。
  - `_choice_is_test("src/FooTest.kt")` 與 `_choice_is_test("src/FooSpec.kt")` 對 Kotlin 都回 False(實跑確認),所以名字救不回來。
- 結果:`unchecked` 是空的,測試被整支略過,而且沒有任何痕跡。規格閘那行(`cmd` 裡 `lost = len(rep["unchecked"])`)只有在 `lost` 非零時才加「另有 N 項沒查」,所以現在印的是「…的值 0 題」,看起來像查過而且沒問題。
- 這正是 `Systems/細節出處檢查.md` 已記的 PITFALL「沒查成卻印『0 題』」,修補把那個保護在 Kotlin 上拿掉了。計劃〈3〉新寫的「繼承 Kotest 的 …Spec 才列沒查」比修前窄,文件沒講會漏掉其他寫法。
- 歸因:有證據的修復回歸(修前列出、修後不列,指令與輸出見上)。

### F2 NUnit 的 `Assert.That(呼叫(5), Is.True)` 現在把輸入 5 當成「寫死的預期值」
severity: minor
blocking: no
引句:「第二格是說明,或只說「要是真的」」
依據: repro: `_so_file_tests` 跑 `Assert.That(IsValid(5), Is.True);`,修前修後各一次
```
new Valid [('Assert.That(IsValid(5), Is.True)', [('num', '5', '5')])]  inputs=[]
old Valid [('Assert.That(IsValid(5), Is.True)', [('word', 'True', 'True')])]  inputs=[('num', '5', '5')]
```
- 第 4 輪把 `Is.True`、`Is.False` 加進 `_SO_CS_MSG_RE`,第一格因此走 `_so_cond`。
- `_so_cond` 的設計是「分不出比較就整段算預期」,於是呼叫裡的 5、3 被算成預期值,同時從測試輸入裡消失。
- 結果:會對人多問「5 是誰說的?」,而 5 只是被測函式的參數。其他 NUnit 與 `Assert.IsTrue(IsValid(5))` 本來就有同樣的取捨,所以只是這支指令本來就只提示的誤報。
- 歸因:有證據的修復回歸(修前這個 5 是輸入,修後變預期)。

### F3 被 HTML 註解蓋掉的標頭,後面沒註解的引用行會併進上一筆原話
severity: minor
blocking: no
引句:「寫在 HTML 註解裡,不算數」
依據: repro: `_so_quotes` 餵 `- [Q2] 小華 2026-12-02` 加一行 `> 上限 30 筆`,後面接 `<!-- - [Q3] 某人 2026-12-03 -->` 再接一行 `> 偷偷的 99`,修前修後各跑一次
```
new/old 皆: Q2 text = '上限 30 筆\n\n偷偷的 99'   Q3 被列為「寫在 HTML 註解裡」
```
- 只蓋標頭、沒蓋引用行時,那行引用被算成 Q2(小華)說的,「99」會變成人說的。
- 實務上要有人手動只註解掉標頭,機率低。
- 歸因:有證據的原有漏查(修前修後輸出相同)。

## 三問

1. 原本的問題修好了嗎?大致有,各自造輸入跑過:
   - `Should().Equal(1,2,3)` 修前只取第一個,修後三個都取。
   - `BeInRange(3,9,"理由")` 理由不再算預期值。
   - `HaveElementAt(2,77)` 兩格都取。
   - NUnit 約束語法 `Is.EqualTo(42)` 改成只留括號內的值。
   - CsvSource 的 `'a,b'` 與 `'it''s'` 能正確分欄。
   - `_so_table` 表頭過長時不再當掉,走到「表頭要是…」的問題列。
   - `_so_decls` 新舊對 3000 組隨機輸入結果一致,十萬行 0.19 秒對 0.16 秒。
   - 標頭沒日期的註解行不再誤報成隱藏原話。
2. 修補處的相鄰路徑:Kotest 偵測收窄了範圍,造成 F1。`Is.True` 分支造成 F2。其餘走過的 FluentAssertions 與 xUnit 常見寫法都和修前一致,或修得更對。
3. 新發現在修前修後各是什麼:
   - F1:修前列「沒查」,修後空白。
   - F2:修前 5 在輸入,修後在預期。
   - F3:修前修後相同。

   `--answer` 寫回、題號穩定性、CRLF 這幾項這次修補沒碰,沒有深挖,判為未判定。

## 固定席

- `lumos-cli-read`、`guard-kill`、`bound-tests-gate`、`lumos-cli-lifecycle`、`測試假綠形態`、`design-loop`:本輪修補只動 `_so_*` 函式與其測試,這幾條 INVARIANT 的路徑沒被碰到,不受影響。
- `pitfalls-code-loop`、`loop-convergence-recording`:不受影響。

最高等級:major(F1,非阻擋)。實驗目錄已刪。
