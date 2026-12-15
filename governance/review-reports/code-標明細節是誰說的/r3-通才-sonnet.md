severity: major

### F1 指數很大的數字讓 `lumos spec-origin` 崩潰(修補把指數上限放寬、又不展開)
severity: major
blocking: yes
引句:「(?:[eE][+-]?[0-9]{1,9})?[lLfFdDmMuU]{0,2})(?![^\W%(c)s]))」
依據: repro: 在臨時 repo 的測試檔放 `assertEquals("x 1e1000000 y", f(5))`,分別用修前與修後的 lumos 跑 `spec-origin P_計劃`
```
== old rc 0   (照常列出「1e1000000」、「x」、「y」三個值)
== new rc 1
  File ".../scripts/lumos", line 19836, in _so_judge
    if small or (kind == "num" and _so_one_step(v, o["inputs"].numbers())):
  File ".../scripts/lumos", line 19818, in _so_one_step
    return any((x - a) in nums or (x + a) in nums for a in nums)
decimal.Overflow: [<class 'decimal.Overflow'>]
```
- 輸入:任何測試字串或預期值表格,含「數字 e 七位以上指數」的字樣(`1e1000000`、`12e123456789`),且同一支測試另有一個數字輸入(上例的 `f(5)`)。
- 走到哪:
  - `_SO_TOK_RE` 的指數位數從 1 到 3 位放寬到 1 到 9 位。
  - `_so_num` 新加的守衛(指數 4 位以上)原樣回傳字串、不展開。
  - `_so_one_step` 對這個值和其他輸入數字做 `Decimal` 加減。指數超過 Decimal 的上限(999999)就丟 `Overflow`,沒有人接。
- 結果錯在哪:
  - 整條指令帶 traceback 退出,rc 1,什麼題目都不印。
  - 修前這種寫法被切成 word,不會崩。
  - 規格閘(`_so_gate_line`)與 spec-trace 外面有 try/except,不受影響。只有直接跑 `spec-origin` 的路徑崩。
  - 測試輸入集合裡只要有一個這種數字,`numbers()` 會讓同一支測試其他所有數字的一步加減判斷一起崩。
- 最小修法:`_so_one_step` 與 `numbers()` 遇到指數超過上限的數字就略過,或 `_so_num` 對 4 位以上指數的數字回 word。
- 歸因:有證據的修復回歸。修前指令 rc 0,修後 rc 1。

### F2 〈需求原話〉改成先過 HTML 註解清除,人的原話裡的 `<!-- -->` 被吃掉
severity: minor
blocking: no
引句:「sec = _h2_section_lines(_plan_sources_uncomment(text), _SO_QUOTE_H2_RE)」
依據: repro: 計劃原話 `> 輸出要包 <!-- 分隔 --> 這個標記`,測試 `assertEquals("<!--", f(5))`,跑 `spec-origin P_計劃 --json`
```
old 0 quote.text="輸出要包 <!-- 分隔 --> 這個標記" asked=[]
new 0 quote.text="輸出要包  這個標記"              asked=['<']
```
- 引用行(`  > ...`)中間的行內註解被當成註解刪掉,原話就不再逐字。
- 人明明說過「<!--」,卻被改問一題「<」。
- 影響範圍只限需求本身在講 HTML 或 Markdown 註解的計劃。
- 歸因:有證據的修復回歸。

### F3 超長列同時印兩條互相矛盾的訊息
severity: minor
blocking: no
引句:「〈{name}〉這一列超過 {_SO_MAX_LINE} 字,沒讀」
依據: repro: 預期值表與出處舉證各放一列超過 4000 字的列,跑 `spec-origin`
```
✗ 計劃第 21 行沒算進去:〈預期值表〉這一列超過 4000 字,沒讀
✗ 計劃第 21 行沒算進去:〈預期值表〉這一列沒查:要剛好 4 格,現在 0 格(格內的 | 要寫成 \|)
```
- `_so_table` 把超長列的格換成 `[]`,後面的格數檢查又報一次「現在 0 格」。
- 這句「0 格」是錯的,會誤導人去數管線。
- 同一列只該報「超過字數」一條。
- 歸因:有證據的修復回歸。

### F4 測試檔判法換成 `_choice_is_test` 後,部分檔名不再算測試檔
severity: minor
blocking: no
引句:「testish = _choice_is_test(p, ({}, {}), extra=_CHOICE_LANGS[lang]["test_extra"] if lang else None)」
依據: repro: 在 `_load` 後呼叫 `new._choice_is_test(p, ({}, {}), extra=...)` 對比修前的 `_SO_TESTISH_RE`
```
src/Calc/CalcTest.kt   old True  new False
src/Calc/CalcSpec.cs   old True  new False
Foo.Specs/x.cs         old True  new False
```
- 影響:這幾種檔如果沒有認得的測試標註,不再列進「沒查」清單,使用者看不到它沒被查。
- 有標註的檔照常剖析,不受影響。
- 歸因:有證據的修復回歸,只影響提示完整度。

## 三問
- ① 原本的問題修好了嗎:大致都修好了。以下都自己造輸入跑過,修前與修後對照,都符合預期。
  - Kotlin 訊息尾巴 `{ "msg" }`、`.`as`("…")`、`describedAs` 與 `withFailMessage` 的文字不再被當預期值。
  - C# 的 `Assert.That(r, Is.EqualTo(42), "msg")` 只取第 2 個參數。
  - `Verify` 與 `Received(n)` 的次數現在會被收進預期值。
  - `.5`、`-5`、`100,200,300` 的切法正確。
  - Kotlin 中文函式名與 `` `中文名稱 123` `` 裡的數字不再算輸入。
- ② 相鄰路徑:數字切詞在 4 萬到 64 萬字的重複輸入上都是線性,沒有時間退化。`_so_read_worktree` 換成 `_retro_read_bytes` 後,大檔與總量用完的路徑行為一致。但指數放寬帶出 F1。
- ③ 新發現在兩版的結果:F1 修前 rc 0、修後 rc 1。F2、F3、F4 是修補新造成的,修前沒有。

## 固定席
- lumos-cli-read(search 預設排除 superseded):不受影響,這份改動沒碰 search。
- guard-kill(rc 優先序與 `--json` 純淨):不受影響。
- pitfalls-code-loop、loop-convergence-recording、lumos-cli-lifecycle、測試假綠形態:不受影響。
- bound-tests-gate:不受影響。`cmd_spec_origin` 只提示,沒改任何閘的回傳碼。
- design-loop:規格閘多印一行時,`_so_gate_line` 有 try/except 包住,不改回傳碼,所以不受影響。F1 只影響直接跑 `spec-origin` 的路徑。

最高等級:major(F1,一項,附最小重現)。
