severity: minor

五處修補都自己造輸入跑過,沒有找到會做錯行為或破壞合約的問題。下面五條都是邊角。

### F1 硬上限收尾仍有一個窗口,鬧鐘剛好響在還原之後會讓整支指令被訊號殺掉
severity: minor
blocking: no
引句:「        signal.signal(signal.SIGALRM, signal.SIG_DFL)」
依據: repro: `python3.14 t8.py new 3`(t8.py 在 `_so_hard_limit(f, 0.0002)` 外面迴圈 2 萬次;f 是忙等 0 到 0.4 毫秒的函式)
```
old seed3 rc=142
new seed3 rc=142
```
- 輸入:f 的執行時間跟鬧鐘秒數幾乎同時結束。
- 走到:f 回來,`live[0]=False`,`setitimer(0)`,`signal(SIGALRM, SIG_DFL)`,函式正常返回。
- 結果:鬧鐘訊號在 `setitimer(0)` 取消之前已經送出,卻在換成預設處理之後才被核心遞送,行程因此以 142(SIGALRM)結束。
- 對照:收尾改成 `signal.SIG_IGN` 後,同一個寫法跑 4 次全部 `survived`。
- 修補的 `live` 旗標只擋住了「例外丟在收尾裡」這一種,沒擋這種遞送時序。
- 真實的 `_SO_BUDGET + _SO_GRACE` 是 18 秒,只有算到剛好 18 秒的那一瞬間才會中,所以只當 minor。
- 歸因:有證據的原有漏查。修前 `d1a7d3562b2b` 的 seed3 也是 rc=142,修後 seed1 到 seed3 都是 rc=142。

### F2 「像不像測試」的名字加斷言字樣判斷,把一般正式碼誤列進「沒查」
severity: minor
blocking: no
引句:「_SO_ASSERTISH_RE = re.compile(r"\b(?:[Aa]ssert|[Ss]hould|[Ee]xpect|(?:co)?[Vv]erify)\w*")」
依據: repro: 在 `app/src/main/java/` 下新增 `RetrySpec.kt`(內容 `class RetrySpec(val maxAttempts: Int) { fun shouldRetry(n: Int) = n < maxAttempts }`),跑 `lumos spec-origin P_計劃`
```
沒查 2 項:
  app/src/main/java/OrderTests.kt — 沒有認得的測試函式(裡面的值只當成共用的測試輸入)
  app/src/main/java/RetrySpec.kt — 像測試但沒有認得的測試標註(例如 Kotest、Spek、JUnit 3 的寫法),沒查
```
- 輸入:檔名以 `Spec` 或 `Test` 結尾的正式碼,裡面有 `shouldRetry`、`expectedAt` 這類識別名。
- 走到:`_so_unmarked_test` 的名字分支。`\b` 加 `\w*` 只比字首,所以識別名也算「斷言字樣」。
- 結果:這支檔被列為「像測試但沒有認得的測試標註」。規格閘那一行也會多印「另有 N 項沒查」。
- 計劃寫的是「只是名字叫 …Spec 而沒有斷言字樣的一般程式不列」。實作比文字寬,但文字本身沒寫排除識別名。
- 影響只是多一條沒查提示,不改任何一道閘的回傳碼。
- 歸因:有證據的修復回歸。修前 `_SO_KOTEST_RE` 只看繼承,同一份檔只列 `OrderTests.kt` 一項(上面指令的修前輸出是「沒查 1 項」)。

### F3 集合斷言參數表補了 `Not*` 變體,但同族的 `NotBeOneOf` 與 `BeEquivalentTo(params)` 仍只取第一格
severity: minor
blocking: no
引句:「_SO_CS_ARGC = {"BeInRange": 2, "NotBeInRange": 2, "HaveElementAt": 2, "BeOneOf": None,」
依據: repro: `_so_file_tests('public class T {\n [Fact] public void A() { list.Should().NotBeOneOf(11, 22); }\n}\n', True, ...)`,印出每支測試斷言的預期值
```
list.Should().NotBeOneOf(11, 22);          ['11']
list.Should().BeEquivalentTo(11, 22, 33);  ['11']
list.Should().BeOneOf(11, 22, 33);         ['11', '22', '33']
```
- 輸入:`NotBeOneOf(11, 22)` 與 `BeEquivalentTo(11, 22, 33)`,FluentAssertions 這兩個都是 params 寫法。
- 走到:`_so_cs_should` 用 `_SO_CS_ARGC.get(name, 1)`,表裡沒有這兩個名字,只取 `args[:1]`。
- 結果:第二格起的寫死值(22、33)沒查,漏報。同一輪補了 `NotContainInOrder`,卻沒掃同族的 `NotBeOneOf`。
- 歸因:有證據的原有漏查。修前與修後 `NotBeOneOf(11, 22)` 都只有 `['11']`。

### F4 `ContainInOrder` 這幾個的 None 把理由字串也算成預期值
severity: minor
blocking: no
引句:「"NotContainInConsecutiveOrder": None}」
依據: repro: `list.Should().NotContainInConsecutiveOrder(11, 22, 33, "because 99");` 與 `list.Should().ContainInOrder(new[]{11, 22}, "reason 99");`
```
NotContainInConsecutiveOrder(11, 22, 33, "because 99")  ['11', '22', '33', 'because', '99']
ContainInOrder(new[]{11, 22}, "reason 99")              ['11', '22', 'reason', '99']
```
- 輸入:帶說明字串的 `ContainInOrder` 與 `ContainInConsecutiveOrder`(`IEnumerable` 加 `because` 的多載)。
- 走到:`None` 表示全部參數都是預期值。
- 結果:`because`、`99` 被當成寫死的預期值,可能多出一題「99」。
- 歸因:有證據的修復回歸,限 `Not*` 與 `ContainInConsecutiveOrder` 那三個新增名。修前這三個只取第一格,說明字串進不來;`ContainInOrder` 本身修前就是 None,不算回歸。

### F5 NUnit 的 `.And.Positive` 這類鏈上屬性被當成代號值
severity: minor
blocking: no
引句:「_SO_CONST_RE = re.compile(r"\b[A-Z]\w*\.([A-Z]\w*)\b(?!\s*[(<.])")」
依據: repro: `Assert.That(x, Is.EqualTo(5).And.Positive);`
```
old ['5', 'Positive']
new ['5', 'Positive']
```
- 輸入:`Is.EqualTo(5).And.Positive`。
- 走到:`_so_cs_no_constraint` 只拿掉以 `Is.`、`Has.` 等開頭的約束。`.And.Positive` 前面是 `)`,留下 `And.Positive`,被代號規則取成英數詞 `Positive`。
- 結果:多一題「Positive」。第③點的修補沒碰到這條路徑。
- 歸因:有證據的原有漏查,修前修後輸出相同。

## 三問

- **①原本的問題修好了嗎**:五處都修好,各自造輸入跑過。
  - 註解掉的原話:自成一行、沒寫日期的 `- [Q2]` 修後被講成「寫在 HTML 註解裡,不算數」,修前是 `[]`。寫著 YYYY 的格式說明沒有誤報。
  - 沒標註的測試:`StringSpec`、帶全名的 `FunSpec`、`Spek`、`TestCase` 與 `FooTest` 加斷言字樣都會列進沒查,但有 F2 的誤報。
  - NUnit 字串:`Is.EqualTo("Is.Null expected")`、`@"…"`、`$"…{y}…"` 的內容修後都保留,修前被吃掉。
  - 集合斷言:`ContainInOrder` 這一族的三個新名會取全部參數,但有 F3、F4。
  - 時間上限:例外丟在收尾裡的問題解了,但有 F1。
- **②修補處的正常、錯誤與相鄰路徑還成立嗎**:
  - 計劃裡塞 NUL 字元、一行 3 萬字、空表格列、3000 筆 Q、表格壞資料,各跑 `spec-trace` 與 `spec-gate --no-run`,回傳碼修前修後全部相同。
  - `--answer` 在 CRLF 計劃擋下且不動檔,檔尾沒換行與引文有 `##`、圍欄時寫回都讀得回來。
  - `_SO_TEST_BASE_RE`、`_SO_ASSERTISH_RE` 對近 5 MB 的惡意輸入各 0.3 秒以內,`_so_unmarked_test` 隨機丟 3 萬筆沒有例外。
  - Kotlin 與 C# 的 JUnit、kotlin.test、Truth、Kotest 中綴、xUnit、NUnit、MSTest、FluentAssertions 與參數化資料列各跑一組,位置對應成立。
- **③新發現在修前與修後各是什麼**:都已經附在各條的歸因裡。F2 與 F4 是修補新增,F1、F3、F5 修前就有。

## 固定席

- `Systems/lumos-cli-read`、`guard-kill`、`bound-tests-gate`、`lumos-cli-lifecycle`、`測試假綠形態`、`design-loop` 的合約行,守的是搜尋過濾、guard kill、綁定測試真跑、重新注入、還原翻紅釘與處置閘。這份改動只動 `spec-origin`、規格閘多印一行與 `spec-trace` 多一欄,沒有碰這些路徑,不受影響。
- `pitfalls-code-loop`、`loop-convergence-recording` 是審查與收斂帳。這份改動沒有改它們讀寫的資料,不受影響。
- 規格閘與 `spec-trace` 的回傳碼:上面 `spec-trace` 與 `spec-gate --no-run` 的壞資料對照已確認修前修後相同。

最高等級:minor
