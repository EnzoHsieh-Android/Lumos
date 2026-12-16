severity: minor

### F1 計劃裡寫格式提示的 HTML 註解,被誤報成「不算原話」
severity: minor
blocking: no
引句:「heads = [(no, re.findall(r"- \[(Q[1-9]\d{0,5})\]", ln)) for no, ln in raw if not seen[no - 1].lstrip().startswith(">")]」
依據: repro: 對 `_so_quotes` 餵一份〈需求原話〉,裡面有一行 `<!-- 格式:- [Q1] 誰 YYYY-MM-DD 後面接 > 引用 -->`,下面再有真的 Q1
```
old []
new [{'id': 'Q1', 'line': 3, 'why': '寫在 HTML 註解裡,不算數'}]
```
- 輸入:在〈需求原話〉節裡放一行說明格式的註解,註解文字裡帶 `- [Q1]` 字樣。
- 走到:新增的 `hidden` 判斷。它掃原文每一行裡的 `- [Qn]`,只要那串字被註解吃掉就列成「寫在註解裡,不算數」。它分不出這是被註解掉的原話,還是註解裡的說明文字。
- 結果:`bad_quotes` 多一筆,人讀版多印一行 `✗ 第 3 行 Q1 不算原話`。真的 Q1 仍然算數,所以只是誤報。
- 歸因:有證據的修復回歸。修前同一輸入的 `bad_quotes` 是空的,修後多一筆(指令與輸出如上)。

### F2 NUnit 的 `Assert.That(條件, 非字串第二參數)` 仍然丟掉條件裡的寫死值;`Is.True`、`Is.Null` 被當成值來問
severity: minor
blocking: no
引句:「_SO_CS_MSG_RE = re.compile(r"\s*(?:[$@]{0,2}\"|\(\s*\)\s*=>)")」
依據: repro: 用測試夾具 `_so_repo` 建分支,放 C# 測試 `Assert.That(Calc(6001) == 3301, Is.True);`、`Assert.That(Calc(6002) == 3302, message: "msg 7776");`、`Assert.That(flag, Is.True);`,跑 `lumos spec-origin P_計劃 --json`
```
修後問到的值:['3304','3305','3306','7776','True','msg']
修前問到的值:['7776','7778','True','msg']
(3301、3302、3303 兩版都沒出現)
```
- 輸入:第二參數不是以 `"`、`$"`、`@"` 或 `() =>` 開頭的 NUnit 寫法,例如 `Is.True`、具名參數 `message: "…"`、`string.Format(…)`、`"a" + "b"`、`Messages.Bad`。
- 走到:新分支只認「第二參數是字串或零參數 lambda」才把第一參數當條件。其他情況掉回舊的取法,把第二參數整個當預期值。
- 結果:
  - 條件裡的寫死值(3301、3302 這類)不會被問到。
  - `message: "msg 7776"` 的 7776 被誤當預期值問人。
  - `Is.True`、`Is.False`、`Is.Null`、`Is.Empty` 的 `True`、`Null`、`Empty` 也被當成寫死的值列出來。
- 修補只處理了字面字串訊息,第二參數是「約束物件而不是訊息」的同族寫法沒涵蓋。
- 歸因:有證據的原有漏查。修前修後的指令與輸出如上,這幾種寫法兩版結果相同;修補只改好了字面字串訊息(3304 在修後出現、7778 消失)。

### F3 主程式裡叫 `XxxSpec.kt`、`XxxSpecs.cs` 的檔案被列進「沒查」
severity: minor
blocking: no
引句:「名字像測試檔,但裡面沒有認得的測試標註,沒查」
依據: repro: 分支改 `app/src/main/java/PaymentSpec.kt`(內容是 `class PaymentSpec { val a = 2 }`,沒有測試標註),跑 `lumos spec-origin P_計劃 --json`
```
0 [{'file': 'app/src/main/java/PaymentSpec.kt', 'why': '名字像測試檔,但裡面沒有認得的測試標註,沒查'}] None
```
- 輸入:正式程式碼裡叫 `…Spec.kt`、`…Specs.cs`、`…Test.kt` 的檔案。例如 DDD 的 Specification 類別,或名稱剛好叫 Spec 的設定類別。
- 走到:`_so_scan_new` 新增的 `_SO_NAMED_TEST_RE`(`(?:Tests?|Specs?)\.(?:kt|cs)$`)。
- 結果:每一個這類檔案都進 `unchecked`。規格閘那行會多出「另有 N 項沒查」,是誤報,而且會一直出現。
- 歸因:有證據的修復回歸。修前同一輸入的 `unchecked` 是空的,新增的名稱判斷才多出這一筆。

## 三問
①原本的問題真的修好了嗎:大致修好了。
- 原話裡的註解:包含 `<!-- x -->` 的引用行照原樣保留,註解掉的整筆原話列為不算數。我跑了 6 組輸入(區塊註解、行內註解、含 `>` 的註解行)和 7 萬筆隨機片段。沒有崩潰,舊版算數的原話修後也都還在。
- Kotlin 的 `verify(exactly = 1) { … }`:大括號裡的值會被問到,說明字串與誤差值不會。我跑了 14 種寫法都對。
- NUnit 的字串訊息:`Assert.That(條件, "訊息")` 修好了。其他第二參數寫法見 F2。
- CsvSource:位置寫法、`value =` 寫法、`nullValues` 都對,不認得的具名參數會安全地列進「沒查」。
- 數字標記與 `.5`:兩版對 40 個輸入的結果一致,沒有回歸。
- `_SO_PLAIN_NUM_RE` 擋掉了 `1e1000000` 這種值,不再崩潰。

②修補處的正常、錯誤與相鄰呼叫路徑還成立嗎:大致成立,有兩處額外問題(F1、F3)。
- 跑過 `-k` 的 `hard_stop`(8 支)、`call_shapes`(11 支)、`gate_rc_unchanged`(6 支)、`param_rows`(3 支)、`table_gaps`(11 支)、`only_touched_old_files`(2 支)、`odd_numbers`(5 支),全過。
- 規格閘與 spec-trace 的回傳碼測試也過。
- 我沒有實際讓 SIGALRM 超時跑一次,只讀了程式。`_SoTimeUp` 是 `BaseException`,逐支檔的 `except Exception` 吞不掉它,外層會回 None,這點對。

③新發現的同一個案例在修前與修後各是什麼結果:見各條「歸因」行。
- F1、F3 是修復回歸。
- F2 兩版相同,是原有漏查。

## 固定席
- `lumos-cli-read`、`guard-kill`、`lumos-cli-lifecycle`、`bound-tests-gate`:不受影響。這份改動只動 `_so_` 開頭的函式與 `cmd_spec_origin`。我沒看到它碰搜尋過濾、guard kill、重新注入、綁定測試的路徑。
- `pitfalls-code-loop`、`loop-convergence-recording`、`design-loop`:不受影響。規格閘多印的那一行只提示,回傳碼測試也過。
- `測試假綠形態`:不受影響。

最高等級:minor。
