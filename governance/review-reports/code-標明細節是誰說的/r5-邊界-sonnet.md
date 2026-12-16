severity: minor

第 5 輪邊界席(邊界-sonnet)報告。我讀完 `r4-repair.patch` 裡 `scripts/lumos` 的部分,把怪輸入餵進 `_so_quotes`、`_so_file_tests`、`_so_scan_new`、`_so_decls`、`_so_claims`,每個案例都跑修前版(`c6c6a29b7668`)與修後版。找到三個漏報的邊角,都是修補造成的,等級都是 minor。沒有例外、沒有程序卡住,也沒有 major。

### F1 被註解掉的原話,沒有日期或名字太長時,不再被列成「寫在註解裡不算數」
severity: minor
blocking: no
引句:「有日期才像一筆原話,不是說明格式的字」
依據: repro: 在 `_so_quotes` 餵 `"## 需求原話\n\n<!-- - [Q1] 使用者 -->\n"`,修前與修後各跑一次
```
nodate-comment old (True, [], [{'id': 'Q1', 'line': 3, 'why': '寫在 HTML 註解裡,不算數'}])
nodate-comment new (True, [], [])
longwho-comment (「很長的名字」×15 再接日期) old (…hidden Q1…)  new (True, [], [])
ml-nodate (多行註解,[Q1] 沒日期) old (…hidden Q1…)  new (True, [], [])
dated-comment (有日期、名字短) old/new 都列出
```
- 輸入:〈需求原話〉裡整筆被 `<!-- -->` 包住、標頭沒有 `YYYY-MM-DD`,或日期離 `[Q1]` 超過 60 個字。
- 走到:新的 `heads` 正規式要求 `\s{1,8}\S.{0,60}?\d{4}-\d{2}-\d{2}`,不符的標頭整行不進 `hidden`。
- 結果:這筆原話不算數,而且列不出來也沒講。修前會告訴使用者「Q1 寫在註解裡」。
- 影響很小。作者是為了擋說明文字裡出現的 `[Q1]` 樣式,才收緊判斷。這支指令只提示,不擋閘。
- 歸因:有證據的修復回歸(修前列出,修後沉默)。

### F2 名字像測試、路徑不像測試目錄、又不是標準 Kotest 寫法的檔,不再被列成沒查
severity: minor
blocking: no
引句:「Kotest 的測試沒有標註,看繼承誰」
依據: repro: 對 `app/FooTest.kt` 與 `app/BazSpec.kt` 呼叫 `_so_scan_new`,修前與修後各一次
```
app/FooTest.kt (class FooTest : BaseSpec({ test("x"){ price shouldBe 4242 } }))
  old unchecked: [{'why': '名字像測試檔,但裡面沒有認得的測試標註,沒查'}]
  new unchecked: []
app/BazSpec.kt (class BazSpec : io.kotest.core.spec.style.FunSpec({...}))
  old unchecked: [同上]   new unchecked: []
```
- 輸入:路徑不在 `src/test` 這類測試目錄、名字是 `*Test.kt` 或 `*Spec.kt`、繼承自自訂基底類別或全名寫法的 Kotest(`io.kotest…FunSpec`)。
- 走到:修補拿掉 `_SO_NAMED_TEST_RE`,改用 `_SO_KOTEST_RE`。它只認 `: FunSpec(` 這類裸名,不認自訂基底與全名。
- 結果:這支檔裡寫死的 4242 沒被查,也沒進 unchecked。
- 範圍很窄。在 `src/test` 底下的同類檔 `testish` 為真,仍會列「沒有認得的測試函式」。
- 另一個方向的反例:`app/FooTests.kt`(複數)與 `*.Tests/` 本來就算測試檔。
- 歸因:有證據的修復回歸。

### F3 C# 的 NUnit 約束正規式會吃掉字串字面值裡長得像約束的字
severity: minor
blocking: no
引句:「NUnit 的約束是語法,不是值:Is.Null、Is.EqualTo」
依據: repro: 在 `_so_file_tests` 餵含 `Assert.That(msg, Does.Contain("Is.Valid"))` 的 C# 測試,兩版各一次
```
Does.Contain("Is.Valid")          old [('word','Is',..),('word','Valid',..)]   new []
Is.EqualTo("Has.Items Unlimited 4242")
   old [Has, Items, Unlimited, 4242]     new [Unlimited, 4242]   (引句只剩 "  Unlimited 4242")
Is.EqualTo("Is.Null9")            old [Is, Null9]              new []   blind=False
```
- 輸入:預期字串裡含 `Is.`、`Has.`、`Does.`、`Throws.`、`Contains.` 加識別字。
- 走到:`_SO_CS_CONSTRAINT_RE.sub(" ", x)` 對整段原文(含字串內容)取代,沒先遮掉字串。
- 結果:字串裡那一段被當成語法刪掉。`Is.Valid`、`Is.Null9` 整個消失,而且 `blind=False`、沒進 unchecked。`Has.Items` 被切掉的是前半,後半的 `Unlimited 4242` 照列。
- 修前列的是破碎的詞(`Is`、`Valid`),也不對,只是有東西可以問人。
- 實務上字串要剛好長得像 NUnit 約束才會中。
- 歸因:有證據的修復回歸。

沒報的部分(跑過、正常)有這些:
- `_so_decls` 改用預先算好的分隔位置:10 個邊界案例(分號、檔尾、字串內分號、多行串列、呼叫、`for`)兩版輸出一致。20 萬行輸入修前 1.01 秒、修後 1.37 秒。300 萬字元單行 0.12 秒。
- 空欄、`''`、`it's`、`'it''s'`、20 萬字元欄位、NUL 字元沒丟例外。
- 沒關單引號的 `"'a, 4242, 7"`(JUnit 自己就不接受)修後整列併成一格,預期值 7 沒列。我歸為不實際,沒報。
- `textBlock=`、`delimiter=` 兩版都 `blind=True`,有講。
- `rows[0][1] or []` 在表頭超長時改走「表頭要是…整張不算數」。沒有例外。`line: 0` 只是顯示上的小瑕疵,沒報。
- `Assert.That()` 無參數、拉姆達、`message:` 具名參數、`Is . EqualTo` 帶空白都沒例外,結果合理。
- 修前不列的 `時間用完,看不出是不是測試` 與 `讀不到…沒查`,現在每支讀不到的 `.kt`/`.cs`(壞符號連結、超過單檔上限、時間用完)都會多一筆 unchecked。這是把靜默消失改成有講,方向正確。我沒驗列印上限是否會被撐爆,這裡未判定。

## 三問
1. 原本的問題修好了嗎:大致修好。
   - 跑了 `Is.True` 與 `==` 的布林式、`Equal(1,2,3)` 一串、`BeInRange` 理由字串、`HaveElementAt`、CsvSource 帶引號逗號、重複 `[Q1]` 的註解、多行註解。
   - 修補要的結果都出來了:`Assert.That(x == 4242, Is.True)` 的 4242 從輸入改成預期值;`BeInRange(…, "r 7777")` 的理由不再列成寫死的值;`'a,b'` 不再被拆成兩格;同一行兩個 `[Q1]` 只報一筆。
   - 代價就是上面三條漏報。
2. 修補處的正常、錯誤與相鄰路徑還成立嗎:成立,沒有新的例外。
   - 例外只看到 F1 到 F3 的靜默漏報。
   - 相鄰路徑(`_so_scan_old`、`_so_changed`、表格解析、舉證列)跑了 `_so_claims` 的 7 種表格與空節,沒有新例外。
   - 檔案在 git 層的情境(改名、子模組、`--base`、淺複製)我沒親跑端到端。這是因為修補沒碰那一段,而且測試用的 repo 工具要整套 `_clause_repo`,這一席用函式層的呼叫替代。這部分未判定。
3. 新發現同一案例,修前與修後各是什麼結果:每條發現都附了兩版的實際輸出(`_so_quotes`、`_so_scan_new`、`_so_file_tests` 在 `old_lumos` 與修後的 `scripts/lumos` 上各跑一次)。三條都是修前有、修後沒有,歸因為修復回歸。

## 固定席
- `lumos-cli-read.md`:search 預設排除 superseded 的合約。這份改動只動 `spec-origin` 的內部函式,沒有影響。
- `guard-kill.md`:rc 優先序與 `--json` 純度與這支指令無關,沒有影響。
- `pitfalls-code-loop.md`、`loop-convergence-recording.md`、`lumos-cli-lifecycle.md`、`測試假綠形態.md`:沒有碰到這些路徑,沒有影響。
- `bound-tests-gate.md`、`design-loop.md`:改動沒有動閘的回傳碼,也沒有動綁定測試的判斷。`spec-origin` 仍只提示,沒有影響。

最高等級:minor。
