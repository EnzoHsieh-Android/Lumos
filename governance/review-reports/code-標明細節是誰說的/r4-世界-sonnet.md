severity: minor

這一席的重點是鬧鐘訊號(SIGALRM)的整體時間上限,另外對照了公開規格的格式與測試框架介面。四條發現都是這支指令本來就只提示的漏報或誤報,沒有 major。

## 發現

### F1 NUnit 的 `Is.True`、`Is.Null`、`Is.Empty`、`Is.False` 被當成「寫死的值」去問人
severity: minor
blocking: no
引句:「(kind, v) in (("word", "true"), ("word", "false"), ("word", "null")) or human.has(kind, v)」
依據: repro: 在 `_so_file_tests` 餵 5 支 NUnit 測試(`Assert.That(svc.IsReady(), Is.True)` 之類),再把值餵進 `_so_judge`
```
[[{'kind':'word','value':'Null'}], [{'kind':'word','value':'True'}], [{'kind':'word','value':'Empty'}], [{'kind':'word','value':'False'}]]
```
- 輸入:NUnit 約束寫法。官方文件列出 `Assert.That(obj, Is.Null);`、`Assert.That(2 + 2 == 4, Is.True);`、`Assert.That(value, Is.Empty);`。
- 走到哪:`_SO_CONST_RE` 把 `Is.True` 抓成 word `True`。`_so_judge` 只放行全小寫的 true、false、null,所以 `True`、`Null`、`Empty`、`False` 全成了沒有出處的題目。
- 結果:5 支測試出 4 題,每題都在問一個不是值的東西。五題的名額被占掉。
- 歸因:有證據的原有漏查。修前 `old_lumos` 同一輸入輸出相同,這次修補沒碰這段。
- 來源:https://docs.nunit.org/articles/nunit/writing-tests/constraints/Constraints.html

### F2 NUnit 的 `Assert.That(布林式, Is.True)` 裡布林式寫死的值被當成測試輸入,不會被問
severity: minor
blocking: no
引句:「exp, act = ((args[1:2 if name == "That" else None], args[:1])」
依據: repro: `_so_file_tests` 餵 `Assert.That(x == 5, Is.True)`
```
Assert.That(x == 5, Is.True) => [('word','True')]
inputs: [('num','5')]
```
- 輸入:官方範例 `Assert.That(2 + 2 == 4, Is.True)` 這種寫法。
- 走到哪:`That` 有兩個參數、第二個不是說明字串,就走「第二個是約束、第一個是實際值」。`x == 5` 整個進了實際值那邊。
- 結果:`5` 被當成測試輸入而不是預期值,永遠找得到出處,漏報。
- 歸因:有證據的原有漏查。修前輸出相同。
- 來源:https://docs.nunit.org/articles/nunit/writing-tests/constraints/Constraints.html

### F3 JUnit 5 `@CsvSource` 的單引號欄位內有逗號時,欄位位置全部錯位
severity: minor
blocking: no
引句:「rows.append((x, [(names[i] if i < len(names) else "", '"' + c.strip().strip("'") + '"') for i, c in enumerate(lit.split(","))]))」
依據: repro: `_so_file_tests` 餵 Kotlin `@CsvSource("'a,b',55", "c,66") fun csv(input: String, expected: Int) { assertEquals(expected, f(input)) }`
```
@"'a,b',55" => [('word', 'b')]
@"c,66" => [('num', '66')]
inputs: [('word','a'), ('num','55'), ('word','c')]
```
- 輸入:JUnit 官方預設引號是單引號(`'lemon, lime'` 是文件範例);程式只判斷會不會換分隔字元,沒處理預設引號。
- 走到哪:`lit.split(",")` 把 `'a,b'` 切成兩格,後面的欄位都往右移一格。
- 結果:真正的預期值 `55` 被歸到沒有名字的第三格,算成輸入,不會被問。`b` 被當成預期值,會多問一題。第二列 `"c,66"` 正常。
- 歸因:有證據的原有漏查。修前輸出相同。
- 來源:https://docs.junit.org/6.0.0/api/org.junit.jupiter.params/org/junit/jupiter/params/provider/CsvSource.html

### F4 FluentAssertions 多參數斷言只取第一個參數
severity: minor
blocking: no
引句:「else args if m.group(5) or m.group(3) in ("BeInRange", "BeOneOf", "ContainInOrder") else args[:1]), []」
依據: repro: `_so_file_tests` 餵 `list.Should().Equal(11, 22, 33)`、`HaveElementAt(3, "zzz")`、`x.Should().NotBeInRange(10, 20)`
```
Equal(11,22,33)            => [('num','11')]
HaveElementAt(3,"zzz")     => [('num','3')]
NotBeInRange(10,20)        => [('num','10')]
```
- 輸入:官方文件有 `collection.Should().Equal(1, 2, 5, 8)` 與 `HaveElementAt(2, 5)`;`NotBeInRange` 搜不到文件,是我憑形狀猜的。
- 走到哪:只有 `BeInRange`、`BeOneOf`、`ContainInOrder` 取全部參數,其他一律 `args[:1]`。
- 結果:`22`、`33`、`"zzz"`、`20` 不會被查,漏報。`InRange` 同款卻取到 40、50,所以規則不一致。
- 歸因:有證據的原有漏查。修前輸出相同。
- 來源:https://xceed.com/documentation/xceed-fluent-assertions-for-net/Collections.html

## 三問

①原本的問題修好了嗎:上限的核心路徑成立。
- 忙迴圈 0.3 秒回 None,事後 handler 回到 `SIG_DFL`。
- `f` 在 `except BaseException` 裡吞掉例外時,函式回傳 `"swallowed"`。這是 f 自己吞的,不是修補的錯。
- 計時器在 `finally` 內響,回 None。
- 跑完 4000 次邊界時間掃描(工作量 2ms、上限 2ms ±20µs),6 次回 None(屬於逾時),0 次 handler 殘留。

②修補處的正常、錯誤與相鄰路徑還成立嗎:
- 呼叫鏈用 `subprocess.run`,例外時會殺子程序,不留孤兒。
- 流程只讀檔,沒有寫一半的檔。
- 鏈上沒有 `except BaseException` 會吞掉 `_SoTimeUp`。
- ⚠ 理論上計時器若恰好在 `finally` 裡 `setitimer(0)` 執行前響,handler 會留成 `up`,之後整個程序都不再設硬上限。沒能重現,視窗極窄,不報。

③新發現的同一個案例,修前與修後各是什麼:F1 到 F4 修前修後輸出逐字相同,都是原有漏查,不是這次修補造成的。

## 規格對照小結

這幾項對照後沒有問題,或只是規格邊角:
- GFM 表格的 `\|` 跳脫與分隔列 `:?-+:?`。
- 程式碼區塊與行內程式碼裡的 HTML 註解會保留。
- 區塊層級的 `<!-- ... -->` 整行隱藏,跟 CommonMark 的 HTML 區塊規則一致。
- 數字字面值的底線、`0x`、`0b`、後綴、指數,以及 C# 的逐字、插值、原始字串。
- 邊角誤報(都不影響合約):C# 7.2 允許的 `0x_FF` 會被切成英數詞;C# 的 `\a`、`\f`、`\v`、`\e` 沒在跳脫表裡,會把後面的字黏成詞;`$$"""{{x}}"""` 的洞被當成字面的 `x`。

## 方向

只查到的一條:`StringAssert.Contains` 這類的參數順序,NUnit 是期望值在前,MSTest 是實際值在前。程式用「剛好一個是常數就取它,否則取第二個」。兩邊都是變數的 NUnit 寫法會把期望值算成輸入,但此時該測試會被列進「認不出寫死的預期值」,不是無聲漏掉。沒找到比「查得到出處」更簡單的現成做法,也沒找到文件說這條路走不通。

## 固定席

- lumos-cli-read(search 預設排除 superseded)、lumos-cli-lifecycle(re-inject 保留 sentinel 外內容)、guard-kill(rc 優先序與 `--json` 純淨):不受影響。這份改動只加 `_so_` 函式與規格閘的一行提示,沒碰這幾條合約的程式。
- bound-tests-gate、design-loop、測試假綠形態:不受影響。
- pitfalls-code-loop、loop-convergence-recording:不受影響。

最高等級:minor

實驗目錄 `/tmp/lumos-seat-work/code-標明細節是誰說的/世界-sonnet` 已刪除。

來源:
- https://docs.nunit.org/articles/nunit/writing-tests/constraints/Constraints.html
- https://docs.junit.org/6.0.0/api/org.junit.jupiter.params/org/junit/jupiter/params/provider/CsvSource.html
- https://xceed.com/documentation/xceed-fluent-assertions-for-net/Collections.html
