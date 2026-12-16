severity: major

### F1 中文大數字與千分位寫法,人說過的數字被當成「需求沒說過」
severity: major
blocking: no
引句:「_SO_ZH_NUM_RE = re.compile(r"(?<![一二兩三四五六七八九十百千萬統唯])」
依據: repro: 見下方 `spec-origin` 實跑(在 /tmp 的臨時 repo,材料同 r1-pack-甲 的 8ee6714c4)
```
計劃〈需求原話〉:「單次上限一百筆,每日上限 1,000 筆」
測試 Kotlin:assertEquals(100, limit(7)) / assertEquals(1000, limit(8))
輸出:
  1. v-712e9fd0 「100」 … 需求沒說過要用「100」
  2. v-8f8ad4a8 「1000」 … 需求沒說過要用「1000」
暫定的測試 1 支:寫死的值還沒有人確認:「100」、「1000」
```
- `_so_atoms("上限一百筆", True)` 回傳沒有任何數字。切詞只認「個位數或十幾幾十」加單位,「一百、三百、一千、一萬、二百五十」都切不出來。
- 「1,000」被切成 `1` 與 `000`,跟測試裡的 `1000` 對不上。
- 結果:人明明說過的數字,被標成「AI 補的」,還拿去問人。五題名額會被這種誤報占掉,測試也被標成暫定。
- 這兩種寫法常見,不算邊角值。〈用詞〉〈它抓不到什麼〉都沒把它們列為已知限制。

### F2 條款文法裡固定有的「系統」讓任何含「系統」的引句都能證明沒有具體值的條款是「人說的」
severity: major
blocking: no
引句:「沒有具體值可核對時的最低要求:至少共用連續兩個中文字,或一個兩個字以上的英數詞。」
依據: repro: 見下方 `spec-origin` 實跑
```
原話 Q1:「系統要穩定」
條款:[S1] 當印配料,系統 應 帶標記 / [S2] 當超時,系統 應 重試
舉證:| S1 | 人說的 | Q1「系統要穩定」 | 與 S2 同
輸出:
  S1 人說的 — Q1「系統要穩定」(沒有值可核對,只對到這句話)
  S2 人說的 — Q1「系統要穩定」(沒有值可核對,只對到這句話)
對照組:引句換成「天氣很好」→ 兩條都是「AI 補的」,並照常標暫定
```
- `_so_shares_word` 比的是條款全文的兩字詞。「當…,系統 應 …」是句式,每條條款都有「系統」,所以這個門檻形同虛設。
- 後果:條款被判成人說的後,綁它的測試不再標「綁的條款是 AI 補的」,暫定警示無聲消失。
- 輸出雖然印出引句,但要人逐條讀才看得出不相干。
- 建議:比對前先剝掉句式用字(系統、應、當)。

### F3 flip 類斷言把整段條件都當預期值,測試輸入被當成「寫死的預期值」去問人
severity: minor
blocking: no
引句:「exp, act = [_tg_flip_cond(args, fn["msg_last"])] if args else [], []」
依據: repro: `assertTrue(calc(15) == 31)` 與 `@ValueSource(ints = [1, 2, 99]) assertTrue(x > 0)`
```
輸出:v-36261397 「15」 與 v-904240ab 「31」 都列成題目
      ValueSource 的 99 被當成預期值(因為 x 出現在 assertTrue 條件裡)
```
- 同型:C# 的 `Assert.InRange(Calc(3), 10, 20)` 把 3(實際值)當預期值,`Assert.True(Calc(15)==31)` 也一樣。
- 誤報會占掉五題名額。

### F4 具名參數順序顛倒時,預期值落到「測試輸入」而漏報
severity: minor
blocking: no
引句:「exp, act = _so_pick(args, True)」
依據: repro: `Assert.Equal(actual: Calc(16), expected: 44)` 與 Kotlin `assertEquals(actual = calc(8), expected = 99)`
```
C# 輸出的預期值是 16,INPUTS 裡有 44
Kotlin 輸出的預期值是 8,INPUTS 裡有 99
```
- `_so_pick` 只看位置或是否為字面值,不認 `expected:`/`expected =` 具名參數。
- FluentAssertions 的 `.Should().Throw<E>().WithMessage("boom 55")` 同理:預期訊息 `boom 55` 落進測試輸入,不會被問。
- C# 的 `"\x41"` 會切出假的英數詞 `x41`。

### F5 「只看新增或改過的斷言」的比對鍵,FluentAssertions 不含主詞
severity: minor
blocking: no
引句:「out.append((_tg_ws_keep_strings(rb[m.start():b + 1]), m.start(), b + 1, exp, act))」
依據: file: `scripts/lumos` 的 `_so_cs_statements`(補丁行 668)
- Should 類的鍵是 `.Should().Be(50)`,不含前面的主詞。
- 改動前任何一支檔有 `x.Should().Be(50)`,新測試的 `price.Should().Be(50)` 就被當成舊斷言略過,漏報。
- 同型:`Assert.*` 的鍵含實際值運算式,不受影響。

### 其他實跑後確認沒問題的項目
- `--answer`:檔尾沒換行、沒有〈需求原話〉一節、原話含 `## 標題`、反引號圍欄、波浪號圍欄、空行、CRLF,寫回後都能正確讀回。
- 原話含 `[S9]` 會被擋下,計劃沒動。
- 題號只由值的雜湊決定,重答只多一筆,以後面那筆為準;題號與次數、順序無關。
- 寫入走原子寫入加讀回比對。
- 日期:寫入與驗證都用本機日期,跨午夜沒有不一致。
- 預期值表輸入欄的英數詞拿來當出處,是計劃寫明的設計(計劃第 96 行),不報。

### 未能判準 ⚠
- 引句比對 `_so_find_span` 每條舉證都掃整段原話。原話約 700KB 加 100 條舉證要約 22 秒。真實計劃的原話小很多,我沒有降級也沒有單獨報。
- 完整指令(含 spec-trace)的計時沒有跑完,是我自己中止的,沒有數字。

## 固定席
這次沒附固定席節點,沒有可答的筆記。

最高等級:major(F1、F2,均不擋閘,只影響提示的準確度)。

臨時目錄 `/tmp/lumos-seat-work/code-標明細節是誰說的/正確性-sonnet` 已照派工詞刪除。
