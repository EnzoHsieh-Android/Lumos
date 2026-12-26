severity: major

實跑環境:ast-grep 0.51.2,照範圍 2 的文字自寫試驗規則。沒有 kotlinc,下面凡寫「編不過」都是依 Kotlin 型別規則推斷,沒有實編。沒跑整套測試。自己的實驗目錄已刪。

**1. RET 的節點種類清單漏掉常見的回傳運算式**
severity: major
blocking: 是,照清單實作會靜默漏掉 S1 要求產出的壞法,樣本若沒寫到就沒有任何東西會紅。
引句:「節點種類用一份列舉(call_expression、simple_identifier、navigation_expression、各種二元與前綴運算式」
- 重現輸入與結果,下列全部 0 命中:
  - `fun a(m: Map<Int,Int>): Int { return m[1]!! }`(`x!!` 是 `postfix_expression`)
  - `fun b(): Int { return 0xFF }`(`hex_literal`)
  - `fun c(): Boolean? { return true }`(`boolean_literal`)
  - `fun d(): Double? { return 1.5 }`(`real_literal`)
  - `fun e(): Char? { return 'x' }`(`character_literal`)
- 範圍 1 寫 RET-6 只排除「本身是 `null`」,所以 `Boolean?` 回傳 `true` 應換成 `null`,但清單裡沒有布林字面值,兩節互相矛盾。
- `bin_literal`、`unsigned_literal` 同樣沒列。
- 「字面值(各列自己的那個預設值)」的排除,要在清單含全部字面值種類時才有意義。

**2. 跳出的排除只看 if,try/catch 與 when 裡的跳出照刪**
severity: minor
blocking: 否,壞版編不過會落成跑不出結果,不會做壞系統。
引句:「在 if 本體大括號裡時那個 if 要是早退 if」
- `val n = try { p(x) } catch (e: Exception) { log(); return }` 的 `return` 會被規則①命中。刪掉後 catch 區塊變成 `Unit`,`n` 的型別改變。
- `when { x == null -> { log(); return } }` 後接 `x.length` 同樣命中。刪掉後智慧轉型斷掉。
- `val y: Int; try { y = f() } catch (e: E) { return }; use(y)` 刪掉後 `y` 未初始化。
- 現有 C-18 有處理 if、when、try 的值位置,這裡沒有沿用。
- file: `configs/ast-grep/kotlin-choice/rules-choice/sbr.yml:13` 的 `value-pos`。

**3. 「最後一個陳述」沒寫要排除註解節點**
severity: minor
blocking: 否,補一個 util 即可。
引句:「是函式本體、lambda 或迴圈本體的最後一個陳述時不收(拿掉等價)」
- `log()` 換行 `return // done`:直接用 `nthChild reverse` 不會認成最後一個,於是產出等價壞法。迴圈裡的 `continue /* c */` 同樣。
- 實跑:加 `ofRule` 排除註解後兩例都認得出,不加則兩例都漏。
- S2 的輸入沒有任何一例帶註解,測試抓不到。
- file: `configs/ast-grep/kotlin-choice/rules-choice/sbr.yml:7` 有現成的 `code` util。

**4. RET 把 getter 的回傳算到外層函式頭上**
severity: minor
blocking: 否,情形較少,壞版只是編不過。
引句:「或運算式本體的 `function_body`(`fun f(): T = 運算式` 沒有 `jump_expression`)」
- `fun f(): Int { val o = object { val s: String get() = "a" }; return 1 }`:RET-2 命中 `"a"`,壞法把 String getter 換成 `0`。
- `get() { return "b" }` 同樣命中。
- getter 不是 `function_declaration`,往上找會停在外層的 `f`。停止條件要加上 `getter`。

**5. 浮點範圍的排除漏掉負數**
severity: minor
blocking: 否,只是多出一個本來說不收的壞法。
引句:「`$A..$B` 另加 `not: {has: {kind: real_literal}}`」
- `val a = -1.0..-0.5` 實跑仍命中。兩個運算元都是 `prefix_expression`,`has` 只看直接子節點。
- 這和範圍 1「任一運算元是浮點字面值的不收」矛盾。

**6. `until` → `..` 重組時不替運算元加括號**
severity: minor
blocking: 否,少見寫法,落成跑不出結果。
引句:「ROR `$A until $B`:候選 `$A..$B`。」
- `val v = 1 shl 1 until x`:規則命中,`$A` 是 `1 shl 1`。
- 組出 `1 shl 1..x`。`..` 比中綴函式綁得緊,結果讀成 `1 shl (1..x)`,型別錯。
- 通用路徑只替整個節點加括號,不替 `$A`、`$B` 加。
- file: `scripts/lumos:106038`

**7. 多行的賦值與回傳,只改中間某一行時挑不到,〈天花板〉沒寫**
severity: minor
blocking: 否,跟既有「起始行錨點」的取捨一致,但應寫明。
引句:「SBR 賦值:錨點陳述起始、候選(刪掉)。」
- 輸入:`_state.value = _state.value.copy(` 換行 `paid = amount,` 換行 `)`,這次提交只改第二行。
- 錨點在第一行,不在改動行裡,整個「刪掉賦值」不出現。
- 〈為什麼〉舉的正是寫回金額。多行 `return xs` 換行 `.sumOf { … }` 的 RET 也一樣。
- file: `scripts/lumos:106413`

**8. S9 的拿掉呼叫輸入不足以照抄,10 倍門檻隨形狀而定**
severity: minor
blocking: 否,實作者試出形狀即可。
引句:「拿掉呼叫:`.trim()`、`.distinct()`、`.sorted()` 各放進巢狀 200 層帶尾隨 lambda 的呼叫」
- 〈預期值表〉的 S9 四列沒有這一項。
- 用 `.trim` 規則實跑三種合理讀法,數字是「不包雙重否定 / 包」的位元組數:

| 形狀 | 不包 | 包 | 倍數 |
|---|---|---|---|
| 最內層一個 `.trim()` | 1634 | 451 | 3.6 |
| 每層一個 `val xI = s.trim()` | 327090 | 92090 | 3.5 |
| 每層 `xs.map { … }.trim()` | 2004936 | 88800 | 22 |

- 只有第三種過得了「至少是 10 倍」。
- RET 那一列寫「命中 501 處」,需要 500 行 `if` 之外再加一個結尾 `return`,輸入沒寫。

**9. S7 要排除哪些行沒有定義,照字面跑會紅**
severity: minor
blocking: 否,實作者看到紅燈會補排除樣式。
引句:「第一版六支樣本檔裡不含第二到五批語法的行 應 挑出跟加入前相同的壞法」
- `samples/choice.kt:22` 的 `return s + d + m + q + r`(回傳 `Int`):RET-2 是第 2 級,會蓋過第 3 級的 AOR。
- `samples/choice.kt:27` 的 `if (state.isLoading) return`:跳出列是第 2 級,會蓋過第 3 級的 C-17。
- 這兩行都在舊釘值的挑法裡。「二到五批」字面上含第四批,但第四批的排除樣式沒給。用 `=`、`in` 這類寬樣式排除,會把大半釘值一起排掉。
- file: `scripts/lumos_tests/test_107_choice_points.py:758`

**10. S11 沒要求樣本檔本身能編、且零警告**
severity: minor
blocking: 否,實作者第一次編基準就會發現。
引句:「把 `samples/choice-batch4.kt` 每一列的壞法套上去編一次」
- 現有樣本呼叫未定義的 `save`、`State`,本來就編不過。
- S5 又要求放 MISS 例子與沒用到的 `val`,開 `allWarningsAsErrors` 時基準就紅,每一列都會被判「編不過」。
- 要寫明另備一支可編的檔,並先確認基準在兩種設定下都綠。

**11. 〈回退〉宣稱 S6、S10 有跳過條件,條款裡沒有**
severity: minor
blocking: 否,整批撤時補跳過即可。
引句:「S5、S6、S9、S10 照各自的跳過條件,不用改測試。」
- 只有 S5 與 S9 寫了跳過條件。
- S10 讀「真規則檔的第四批列」。整批撤時 `rules-choice/ret.yml` 已刪,照條款寫的測試會讀不到檔,或變成空斷言。
- S6 也沒寫跳過條件。

**12. 帶型別參數的空集合沒排除**
severity: minor
blocking: 否,只多出等價壞法。
引句:「運算式本身是 `emptyList()`、`listOf()` 的不收。」
- `return emptyList<Int>()` 實跑命中 RET-3,換成 `emptyList()` 行為完全相同。
- `listOf<Int>()`、`setOf<…>()`、`mapOf<…>()` 寫法上也一樣。
- RET-2 的 `0x0`、`-0` 同類;一旦照第 1 條補上十六進位種類就會出現。

**各節結果**
- 〈白話〉、〈為什麼〉、〈舊否決比對〉、〈用詞〉、〈不做〉、〈依據來源〉:已讀,除上面各條外無 finding。私人實驗 repo 與外部網址沒查。
- 抽查的 wikilink 目標(收款段試跑、Android 端到端驗收、各批計劃)存在。

**風險類**
- 併發:無,單人依序掃描,只多規則。
- 效能:輸出量見第 8 條。大檔的掃描時間我沒量。
- 資源:無新增暫存或常駐程序,只沿用既有掃描。
- 回滾:見第 11 條。
- 遷移:無資料格式變更。已記的處置照行指紋續用。

**固定席節點 `Systems/kotlin規則包`**:不影響它現有的合約(該節點 0 條合約)。新規則要沿用它的雙重否定判準,照範圍 2 做即符合。要注意 RET 的 `any:` 種類清單得放在 `not: {not: …}` 外層,整條包進去時 ast-grep 推不出節點種類,會拒收。

最嚴重等級為 major,blocking 共 1 條(第 1 條)。
