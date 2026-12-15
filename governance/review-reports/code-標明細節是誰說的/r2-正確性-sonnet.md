severity: minor

這份改動在我能構造的輸入下沒有出現 major。回傳碼、原話判定、符號降級、`--answer` 寫回都站得住,找到的都是漏報與誤報的邊角,而且修前修後行為一致。

### F1 回答「另有說法」時,同一題裡人明講要的值也被一起判成不算數
severity: minor
blocking: no
引句:「(src.add if q["answer"]["as_is"] else src.reject)(_so_answer_atoms(q))」
依據: file: `scripts/lumos:19033`
- 輸入:測試寫 `"+ ※ Egg"`,「+」和「※」併成同一題(v-bd386c13)。人回答 `--answer v-bd386c13 --quote "不要 +,只要 ※"`,沒帶 `--as-is`。
- 結果:`reject` 對整題的所有值生效,原話明說要的「※」也被扣掉。
  - 重跑後「※」照樣被問。
  - 條款在〈出處舉證〉引用 `Q2「只要 ※」` 時,判成 AI 補的,原因是「引到的原話裡沒有:※」。但那句引句逐字含「※」。
- 再答一次 `--as-is` 會連被否決的「+」一起放行,所以混合答案無法經 `--answer` 記錄。只能手寫一筆不帶 `答` 的 Q,後寫的蓋掉前面的。
- 方向是多問,不會誤放行。
- 歸因:有證據的原有漏查。修前(old_lumos)與修後同一份計劃,輸出都是 `ask [('v-bd386c13', ['+', '※'])]`,S1 都判 ai。

### F2 測試名稱與斷言尾端 lambda 的說明文字被當成測試輸入,壓掉對應的題目
severity: minor
blocking: no
引句:「inputs = _so_expr_values("\n".join([*_so_outside_of(raw, asserts」
依據: file: `scripts/lumos:19634`
- 輸入 A:Kotlin ``fun `caps list at 50 items`() { assertEquals(50, size()) }``。
- 輸入 B:`assertEquals(50, size()) { "limit is 50" }`。
- 結果:50 變成 `from_input`,只列在「可能是巧合」那行,不出題。
  - 同一個測試改名成沒有 50,或改成括號內的 `assertEquals(50, size(), "limit is 50")`,就會正常出題。
  - 測試名與訊息是寫測試的人自己寫的標籤,不是餵給被測程式的輸入,等於自己替值作證。
  - 值還會出現在「只在測試輸入找到」那行,所以不是完全看不到。
- 歸因:有證據的原有漏查。修前修後都是 `name has 50 ask [] from_input ['50']`、`trailing lambda msg 50 ask [] from_input ['50']`。

### F3 JUnit5 `@CsvSource(value = [...])` 的列對位置錯,第二列起的預期值掉成測試輸入且不記沒查
severity: minor
blocking: no
引句:「if m.group(1) == "CsvSource":」
依據: file: `scripts/lumos:19511`
- 輸入:
  ```
  @CsvSource(value = ["1,70", "2,71"])
  fun e(x: Int, exp: Int) { assertEquals(exp, calc(x)) }
  ```
- 結果:整個 `value = [...]` 被當成一個字串再用逗號切。
  - 第一列只有 70 被當預期。
  - 第二列的 71 位置落到名字是空字串的格子,當成測試輸入,沒有 `unchecked` 提示。
  - 輸入裡還混進 `value`、`=`。
  - `delimiter = '|'` 那種寫法會落到 `blind`,有報沒查,所以只有純 `value =` 形式是靜默的。
- 歸因:有證據的原有漏查。修前修後輸出一樣:`inputs= ['value', '=', '1', '2', '71']`。

### F4 NUnit `Assert.That(實際, 約束, "說明")` 的說明字串被當預期值,誤出一串英文單字題
severity: minor
blocking: no
引句:「exp, act = ((args[1:], args[:1]) if name in ("That", "InRange", "NotInRange")」
依據: file: `scripts/lumos:19409`
- 輸入:`Assert.That(Calc(1), Is.EqualTo(5), "should be exactly 7 items");`
- 結果:預期值取了 `args[1:]`,連第三個參數說明字串一起取,得到 5,再加 should、be、exactly、7、items。
  - 這些會被當成「需求沒說過」的值來問人。
  - MSTest 的 `Assert.AreEqual(9, x, "msg 10")` 因為只看前兩個參數,沒有這個問題。
- 歸因:有證據的原有漏查。修前 `old_lumos` 的 `_so_file_tests` 同樣回傳 `('word','should',…)`、`('word','be',…)`。

### F5 C# 的呼叫次數驗證寫死的次數沒查,而 Kotlin 的 `verify(exactly = n)` 有查
severity: minor
blocking: no
引句:「exp, act = (args if m.group(6) or m.group(3) in ("BeInRange", "BeOneOf", "ContainInOrder") else args[:1]), []」
依據: file: `scripts/lumos:19412`
- 輸入:`mock.Verify(m => m.Save(It.IsAny<X>()), Times.Exactly(85));`,以及 NSubstitute 的 `.Received(2).Save(...)`。
- 結果:`Verify` 只取第一個參數(lambda),`Times.Exactly(85)` 沒查。`Received(2)` 的 2 在括號外,也沒查。
  - 這條敘述也不算 `blind`,沒進「沒查」清單。
  - 同一次跑 Kotlin 的 `verify(exactly = 49)` 會抽出 49。
- 歸因:有證據的原有漏查。修前修後 `Verify` 敘述的值都是 `[]`。

### F6 〈出處舉證〉表缺分隔列時,第一列資料被當分隔列吃掉,沒有任何提示
severity: minor
blocking: no
引句:「return rows[2:], (rows[0][1] if rows else None)」
依據: file: `scripts/lumos:19152`
- 輸入:表頭下面直接接 `| S1 | 人說的 | Q1「上限 50 筆」 |`,沒有 `|---|---|---|`。
- 結果:S1 的舉證列被當分隔列丟掉。S1 顯示「還沒有合格的舉證」,`claim_problems` 是空的。
  - 作者不知道是哪裡寫錯。
  - 中間夾空行的情況有講原因,這一種沒有。
  - 方向是降級成 AI 補的,不會誤放行。
- 歸因:有證據的原有漏查。修前修後輸出一樣:`'S1': ('ai', '還沒有合格的舉證')`,`problems []`。

### F7 題號含「第一次看到的字母大小寫」,測試順序一換就變號
severity: minor
blocking: no
引句:「vid = "v-" + hashlib.sha256(json.dumps([[f["kind"], f["value"]] for f in fs], ensure_ascii=False)」
依據: file: `scripts/lumos:19842`
- 輸入:兩支測試分別寫 `"EGG Ω"` 與 `"egg Ω"`,只調換測試先後。
- 結果:`found` 的鍵是小寫,但 `value` 存的是先遇到的原樣寫法。
  - 同一題的題號從 `v-7873c7f0` 變成 `v-c7f24949`。
  - 題號本該跟順序無關。已回答的值比對時不分大小寫,所以不影響已記錄的回答,只影響「先列題號、中間換了順序再 `--answer`」。
- 歸因:有證據的原有漏查。修前修後輸出一樣:`ids(e,e2)` 得 v-7873c7f0,`ids(e2,e)` 得 v-c7f24949。

### F8 Kotlin AssertJ 的 `` .`as`("說明") `` 切斷鏈,把實際端的值當預期,真正的預期值掉成輸入
severity: minor
blocking: no
引句:「elif name in ("assertThat", "expectThat") and chain:」
依據: file: `scripts/lumos:19474`
- 輸入:``assertThat(calc(6)).`as`("desc 50 items").isEqualTo(5)``。
- 結果:這條敘述只留下 `assertThat(calc(6))`,預期值取到 6(其實是實際端的輸入)。5 和說明裡的 50 全進測試輸入。
  - 用 `.describedAs(...)` 沒有這個問題。
- 歸因:有證據的原有漏查。修前修後都是 `assertThat(calc(6)) [('num','6','6')]`。

## 三問
① 原本的問題修好了嗎:大部分確認修好,有一個殘留。
- 自己造輸入跑過 `_so_tokens`、`_so_atoms` 的各種數字與中文寫法(十六進位、底線、科學記號、千分位、全形、中文數字)。
- 跑過 Kotlin 的 kotlin.test、JUnit4、JUnit5、Truth、AssertJ、MockK 寫法,以及 C# 的 xUnit、NUnit、MSTest、FluentAssertions 各一組。
- 「另有說法」的值確實不再算人說的。殘留是 F1:同一題裡人明講要的值也被連坐。
- 引句只切到數字一半(Q1「上限 5」對「上限 50」)、值在別句、無具體值的條款,都正確判成 AI 補的。
- 「改動前原話」中的 `\|`、`;` 分隔多筆依據、引句內有引號都讀得對。

② 修補處的正常、錯誤與相鄰路徑還成立嗎:成立。
- 同一份壞資料下,`spec-gate --no-run`、`spec-trace`、`spec-origin` 的回傳碼跟沒有這兩節時一樣,都是 `(1, 1, 0)`。壞資料包括:亂碼原話、不合規的舉證、20 萬字單行。
- `--answer` 寫回我試了七種情形,都沒壞:
  - 檔尾沒換行。
  - 原話含 `## `、圍欄、`- [Q9]`、`[S1]` 字樣。
  - 空的〈需求原話〉節、標題後沒有空行、節後接散文、兩個同名節。
  - 計劃在圍欄裡有假的〈需求原話〉。
  - 計劃是 CRLF:被擋並講原因,不會偷偷改行尾。
  - 重答同一題:被擋,不會重複記。
  - 日期:寫入與檢查都用本機當天日期,沒有時區錯位。

③ 同一案例修前與修後:八條都用 `old_lumos`(`8ee6714c4864`)與修後版各跑一次,結果一致,全是原有漏查。沒有發現修補造成的回歸。
- 未判定:時間上限(15 秒)與大輸入的實際耗時。這一席沒量,只看到四種壞資料的整趟指令各約 5 到 7 秒。

## 固定席
- `lumos-cli-read.md`(search 排除 superseded):不受影響,這份改動沒碰 `search`。
- `guard-kill.md`(rc 優先序與 `--json` 純度):不受影響,沒碰 `guard kill`。
- `pitfalls-code-loop.md`、`loop-convergence-recording.md`(★RISK★):不受影響,只新增指令與函式,沒碰審查迴圈。
- `bound-tests-gate.md`:不受影響。新測試名都以 `t_spec_origin_` 開頭,新增不會讓既有合約綁的測試懸空。
- `lumos-cli-lifecycle.md`(re-inject):不受影響,沒碰 sentinel。
- `測試假綠形態.md`:不受影響。我沒有重跑翻紅釘,不另作判斷。
- `design-loop.md`:不受影響。規格閘只多印一行,處置閘與回傳碼沒變(見上面第②問)。

最高等級:minor。
