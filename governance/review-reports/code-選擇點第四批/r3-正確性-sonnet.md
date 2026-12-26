severity: major

複看結果:上一輪兩個重大問題在我試過的改壞上都修好了。這次修補另外引入一個漏挑(F1),另有一處形狀判準收窄(F2)。

## F1 新加的建構子名稱讓「建構子帶引數、後面再接泛型呼叫」的回傳值整個不挑

severity: major
blocking: 是
引句:「- not: {regex: '^((java\.util|kotlin\.collections)\.)?(emptyList|listOf|mutableListOf|arrayListOf|ArrayList|LinkedList)\s*(<.*>)?\s*\(\s*\)$'}」
file: `configs/ast-grep/kotlin-choice/rules-choice/ret.yml:168`
依據: repro: `ast-grep scan --rule <修前或修後的 ret.yml> g.kt`,兩版用 `git show <提交>:configs/ast-grep/kotlin-choice/rules-choice/ret.yml` 印出
```
g.kt:
1 fun g1(items: List<Any>): List<String> { return ArrayList<Any>(items).filterIsInstance<String>() }
2 fun g2(items: List<Any>): List<String> { return LinkedList<Any>(items).filterIsInstance<String>() }
3 fun g3(items: List<Any>): List<String> { return listOf<Any>(items).filterIsInstance<String>() }
4 fun g4(m: Map<String, Any>): Map<String, Any> { return HashMap<String, Any>(m).toSortedMap<String, Any>() }
5 fun g5(items: List<Any>): List<String> { return ArrayList(items).filterIsInstance<String>() }

修前 02991a57a:C-74 命中第 1、2、5 行;C-76 命中第 4 行
修後 6823b75e3:只剩 C-74 第 5 行
```
歸因:有證據的修復回歸(第 1、2、4 行)。第 3 行修前就漏,屬原有漏查。

1. `(<.*>)?` 是貪婪比對,會從建構子的 `<` 一路吃到最後一個呼叫的 `>`,中間的 `(items)` 一起吞掉,結尾的 `()` 再對上。
2. 失敗場景:回傳值是複製後再過濾,明明不是空集合,卻沒有任何一列挑它,也沒有提示。
3. 這違反「`ArrayList(xs)` 照收、其他寫法原本的命中不變」,也和型錄的「本身就是 `ArrayList()` 的不收」不符。
4. 觸發面窄:要同時有建構子的明寫型別參數和後面的泛型空括號呼叫。編排者衡量輕重時請計入這點。
5. 修法方向:型別參數不要用 `.*`,改成限定巢狀層數的角括號樣式,或改看語法樹上的引數節點。直接禁止括號會弄壞 `ArrayList<() -> Unit>()`。樣本要補上第 1、4 行這種寫法。

## F2 「一路往上找」的新判準不再認頂層排除那一行裡的壞形狀

severity: minor
blocking: 否
引句:「far = any(_re_mod.search(r"\bstopBy: end\b", ln) for ln in code if not ln.startswith("  not: {has:"))」
file: `scripts/lumos_tests/test_108_choice_cov.py:227`
依據: repro: 對同一行字串各跑修前與修後的判準
```
ln = "  not: {has: {kind: x, inside: {stopBy: end, kind: y}}}"
before far: True
after  far: False
```
歸因:有證據的修復回歸(只限判準本身;現有規則檔沒有這種寫法)。

1. 這次要求第三、五批原本抓得到的壞形狀照樣抓得到,這一種抓不到了。
2. 新加的自我檢查只有「要判成要包」的正例。拿掉 `not: {has:` 例外,`-k choice_rule_shape` 仍是 65 過 0 敗;改寬成任何 `stopBy` 也是 65 過 0 敗。

## 改壞實驗(每次只改一處,在複製品裡跑)

基準:`-k batch4` 是 465 過 0 敗。

| 組別 | 改壞內容 | 結果 |
|---|---|---|
| A(只改一份)4 種 | C-73 拿掉匿名函式停點、C-76 收帶標籤的 return、C-77 拿掉 getter、C-72 拿掉 setter | 全紅 |
| B(型別樣式拿掉錨)9 種 | List、Set、Map 去開頭;Boolean 去兩端、去開頭、去結尾;Int 去開頭、去結尾 | 8 種全紅 |
| B6 | 可空型別 `\?$` 改 `\?` | 存活。可空型別節點一定以 `?` 結尾,我判斷是等價改壞,不算發現 |
| 名單與前綴 10 種 | 拿掉 LinkedList、TreeSet、sortedMapOf、LinkedHashMap;拿掉套件前綴兩種;前綴放寬成任意兩種;去開頭錨;引數放寬 | 全紅 |
| 安全呼叫 3 種 | takeIf、distinct、sorted 不認 `?.` | 全紅 |
| 形狀判準 | 退回舊樣式、只認大括號寫法 | 紅 |
| 形狀判準 | 拿掉 not-has 例外、改寬成任何 stopBy | 存活(見 F2,跑 `-k choice_rule_shape`) |
| 抹除樣式放寬到吞掉後面整段 | 改的是測試自己 | 存活。弱化測試本身,不列發現 |

**「六列一字不差」那條會不會恆真:不會。** A 組四種都是由它翻紅。它抹掉的是型別節點種類、型別樣式、字面值樣式、id 和 message。前三項靠樣本守,上面 B 組與名單組有紅燈為證。

## 三個問題

**① 原問題的修復效果**
- 重大 A、B:行為證據如上表。
- `?.` 樣本:S1 至 S3 翻紅。takeUnless 沒單獨改壞,只確認樣本有這個寫法。
- 建構子空集合:我自造約 50 種寫法,跑修前修後兩版。`ArrayList()`、`ArrayList<Int>()`、`java.util.…`、`LinkedList<Int>()`、巢狀與函式型別參數、`HashMap<String, Int>()`、`TreeMap<…>()`、`sortedSetOf<Int>()` 修前會挑、修後不挑,判定正確。
- 仍照收且合理:`ArrayList(16)`、`ArrayList(xs)`、`HashSet<Int>(16)`、`linkedSetOf(1)`、`MyArrayList()`、`TreeMap(m)`、帶比較器的 `sortedSetOf`、`.apply { add(1) }`。
- `MutableList`、`ArrayList` 回傳型別兩版都不挑;`List<Int>?` 兩版都走 C-77。

**② 正常、錯誤與相鄰路徑**
- 除 F1 外,我的案例裡兩版差異都是預期的。
- 這次修補沒有改 `sbr.yml`、`ror.yml`、`api.yml`。

**③ 新發現在修前、修後的結果**
- 見 F1、F2 的輸出。

**型錄與計劃〈天花板〉:** `continue@x` 與名單外空集合的說法跟樣本行為一致。帶容量或比較器參數建的空集合仍照收,型錄寫的是空括號形式,沒有矛盾。唯一對不上的是 F1。

**沒驗的範圍:** 沒編譯任何 Kotlin;沒跑 `-k batch4` 與 `-k choice_rule_shape` 以外的測試;沒在修前版本上跑測試,F1 的修前證據只來自規則掃描。

## 固定席節點

- **kotlin規則包:** 受影響的是 F1,挑選行為比型錄所寫多排除了一些。雙重否定的形狀沒被修補改動。
- **測試假綠形態(★INVARIANT★):** 不影響。新增檢查有前置斷言,核對每列剛好一處型別、一處字面值;A 組改壞實際翻紅。
- **測試執行器、arch-alignment-lens、test-quality-handbook:** 不影響,只增改測試內容。
- **授權與歸屬(★INVARIANT★):** 不影響,沒動授權檔、檔頭與複製清單。
- **lumos-cli-read、canary-audit、bound-tests-gate(★INVARIANT★):** 不影響,這次修補沒動 `scripts/lumos`。
- **只列名的節點:** 修補檔清單沒有碰到主程式、掛鉤或安裝器,判不影響;我沒有逐篇打開。

**殘留問答:** `git diff 0e8baa8cc..9311072f8` 在 `governance/residual-index.json` 與 `docs/.governance-log.jsonl` 上沒有含 residual 的變動。所以沒有換編號或改字重問的對象,也沒有第二代理身分需要核對。

**收尾:** repo 沒有改動,工作目錄只有原本那些未追蹤的派審檔。我的臨時目錄 `/tmp/lumos-seat-work/code-選擇點第四批/正確性-sonnet` 已刪。

最高等級:重大(F1)。
