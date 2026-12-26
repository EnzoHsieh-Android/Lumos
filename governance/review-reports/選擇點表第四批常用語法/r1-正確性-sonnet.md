severity: major

實驗用本機 ast-grep 0.51.2 與 `scripts/lumos` 的 `_choice_edits`,用完的暫存目錄已刪。沒有 kotlinc,下面寫「編不過」的地方是照 Kotlin 語意推的。

**F1. RET 的節點種類清單漏掉 `x!!`、布林字面值、浮點與字元字面值**

引句:「節點種類用一份列舉(call_expression、simple_identifier、navigation_expression、各種二元與前綴運算式、check_expression」

- 實跑 AST 的結果:`fun e(m: Map<Int,Int>): Int = m[1]!!` 的回傳節點是 `postfix_expression`。它不是二元,也不是前綴。`return user!!`、`return map[k]!!` 在 `Int`、`List`、`Boolean` 函式裡都不會產生壞法,漏掉也不會有任何提示。
- `fun f(): Boolean? { return false }` 的節點是 `boolean_literal`,不在清單。RET-6 應換成 `null`,實際不產生。
- `fun g(s: Int): Double? { return 1.5 }` 的節點是 `real_literal`,同樣不產生。`character_literal` 也沒列。
- 這違反 S1:只有「運算式本身就是那個預設值」才不產生。天花板第 2 條也沒把這幾種寫成不收。
- S5 的樣本清單沒有任何一列用到這些形狀,測試全綠也抓不到。

severity: major
blocking: 是,照清單實作會靜默漏掉常見的 `!!` 回傳,也違反 S1。

**F2. 跳出的智慧轉型與型別防護只看 if,`catch` 與 `when` 分支裡的跳出會被刪成編不過**

引句:「SBR 跳出(大括號)放 `sbr.yml`:`jump_expression` 在陳述清單裡,而且①不帶值的跳出」

引句:「在 if 本體大括號裡時那個 if 要是早退 if」

輸入一:
```kotlin
val data = try { repo.get(id) } catch (e: Exception) { log(e); return }
data.render()
```
- 這個 `return` 在陳述清單裡,不在 if 裡,也不是函式、lambda 或迴圈本體的最後一個陳述,所以照規則會刪。
- 刪掉後 catch 區塊的值變成 `log(e)` 的 `Unit`,`data` 推成 `Any`,`data.render()` 編不過。
- 迴圈裡的 `catch { continue }`、`val v = when (s) { is A -> s.v; else -> { log(); return } }` 是同一個問題。

輸入二:
```kotlin
when { user == null -> { log(); return } }
user.name
```
- `null` 排除只套在 if 上。刪掉 `return` 後 `user.name` 失去智慧轉型,編不過。

實跑一條「陳述清單裡的 `jump_expression`」規則,這兩處 `return` 都命中。同一支規則檔的 C-18 有 `value-pos` 專門擋「值被拿去用的區塊」,含 `catch_block` 與 `when_entry`,這份設計沒有沿用。

file: `configs/ast-grep/kotlin-choice/rules-choice/sbr.yml:13` `value-pos` 定義;同檔 41–44 行是 if、when、try、catch 的排除。

severity: major
blocking: 是,try/catch 提早離開是 Android 常見寫法,照此實作會把必定編不過的壞法拿去擋推送。

**F3. `until` → `..` 不替運算元加括號,換出型別錯的程式**

引句:「ROR `$A until $B`:候選 `$A..$B`。」

引句:「②`until` 只有整數與字元有,換成 `..` 一定有。」

- Kotlin 的 `..` 綁得比中綴函式緊,`until` 本身是中綴函式。
- 輸入 `for (i in size shr 1 until size)`(堆積化的常見寫法):ast-grep 命中外層,`A = size shr 1`。
- 實跑 `_choice_edits` 得到 `for (i in size shr 1..size)`,語意是 `size shr (1..size)`,編不過。
- `a and mask until 10` 實跑得到 `a and mask..10`,即 `a and (mask..10)`。
- 通用路徑只會替整個節點加括號,不會替 `$A`、`$B` 加。這裡 `in … )` 被判成安全位置,所以整個節點也沒加。
- 範圍 2 寫的「在不安全的位置加括號」救不到這個情況。要嘛 `$A`、`$B` 是 `infix_expression` 時排除,要嘛改程式加括號;範圍 3 寫的是「不改程式」。
- 第二句引句也不成立:規則會命中任何名叫 `until` 的中綴呼叫。實跑 `await until { ready }`(Awaitility Kotlin 的寫法)命中,會換成 `await..{ ready }`,編不過。

file: `scripts/lumos:106032` 原樣代入 `$A`、`$B`;`scripts/lumos:106038` 只包整個節點。

severity: major
blocking: 是,預期值表沒有這類輸入,照「不改程式」實作會產出壞掉的壞法。

**F4. 早退 if 是函式或迴圈本體最後一句時,刪掉裡面的跳出是等價改動**

引句:「`continue` 與不帶值的 `return`/`return@標籤` 是函式本體、lambda 或迴圈本體的最後一個陳述時不收(拿掉等價)」

- 輸入 `fun save() { write(); if (failed) { log(); return } }`。
- `return` 是 if 區塊的最後一句,不是函式本體的直接陳述,所以不被排除。
- 刪掉後行為完全相同,一定存活,推送時要作者寫理由放行。
- `for (x in xs) { if (x > 0) { count++; continue } }` 同樣。
- 不帶大括號的 `if (c) return`、`if (c) continue` 放在最後一句時換成 `Unit`,也是等價。那一條規則完全沒有「最後一句」排除。

severity: minor
blocking: 否,寫法少見,可由人判等價放行。

**F5. RET 往上找函式時不在 getter 停下**

引句:「再往上找最近的 `function_declaration`(stopBy 是 function_declaration 或 anonymous_function)」

- 輸入:回傳 `List<Int>` 的函式裡有一個區域 `object`,其屬性寫 `val ready: Boolean get() { return flag }`。
- getter 不是 `function_declaration`,往上會一路找到外層函式。
- getter 的 `return flag` 被換成 `return emptyList()`,型別錯、編不過。運算式本體的 getter 也是 `function_body`,一樣中。
- stopBy 應加上 `getter`(以及 `setter`)。

severity: minor
blocking: 否,函式內的區域物件帶 getter 很少見。

**F6. 編不過的清單漏掉「賦值帶來的智慧轉型」**

引句:「③賦值刪掉後,延後初始化的區域變數」

- 輸入 `var s: String? = null; s = "a"; s.length`。
- 刪掉 `s = "a"` 後 `s.length` 失去智慧轉型,編不過。這不是延後初始化,③沒涵蓋,規則也沒排除。

severity: minor
blocking: 否,結果落成跑不出結果,只是隱患清單不全。

**各節結果**
- 白話、為什麼、舊否決比對:已讀,無 finding。
- 用詞:見 F2、F4(早退 if 與跳出的定義)。
- 範圍:1、3 見 F3;2 見 F1、F2、F5;4–7 已讀,無 finding。
- 不做:已讀,無 finding。
- 實務隱患:
  - 併發、交易、金流、對外送出、不可逆:無,只改型錄、規則與樣本,單機依序跑。
  - 效能與資源:輸出量有 S9 守著,我沒有另外量。
  - 回滾:〈回退〉三項已讀,無 finding。
  - 遷移:無,已記的處置沿用行指紋。
  - 編不過與等價存活:見 F2、F3、F4、F6。
- 依據來源:已讀,外部網址沒有查。
- 驗收條款、預期值表:缺 `!!`、`return false` 給 `Boolean?`、`catch`/`when` 裡的跳出、中綴運算元的 `until` 這幾類輸入(F1–F3)。
- 天花板、回退:已讀,無 finding。
- 固定席 `Systems/kotlin規則包`:不影響。它沒有合約行,設計是在上面增列和補 WHY、PITFALL;F2 指出的是沒沿用同一規則包裡 C-18 的做法。
- r1-intake 覆核:第 6 項只補了 `long_literal`,同類的遺漏還在(F1)。
- 另外確認過一個我懷疑的點,結果沒問題:`if (done) return` 下一行接 `doWork()`,tree-sitter 只把 `return` 剖成跳出,不會把下一行吞進去。

最嚴重等級為 major,blocking 共 3 條(F1、F2、F3)。
