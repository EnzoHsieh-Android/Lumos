severity: minor

## F1 引數行尾的註解以左括號結尾時,有內容的集合被當成空集合,整行不挑
severity: minor
blocking: 否
引句:「{has: {kind: call_suffix, regex: '\(\s*\)$'}}」
file: `configs/ast-grep/kotlin-choice/rules-choice/ret.yml:168`
依據: repro: `git show 9311072f8:configs/ast-grep/kotlin-choice/rules-choice/ret.yml > before.yml; git show 5a2fd246b:configs/ast-grep/kotlin-choice/rules-choice/ret.yml > after.yml; ast-grep scan --rule before.yml c.kt; ast-grep scan --rule after.yml c.kt`
```
c.kt:
fun f(a: Int): List<Int> {
    return listOf(
        a // same as size(
    )
}
(另有同形的 HashSet(xs // copy, see load( 換行 )、HashMap(m // was emptyMap( 換行 ))
== before
C-74 2 'listOf(\n        a // same as size(\n    )'
C-75 7 'HashSet(\n        xs // copy, see load(\n    )'
C-76 12 'HashMap(\n        m // was emptyMap(\n    )'
== after
(零命中)
```
1. ast-grep 的 `regex` 比對節點全文,子節點也算在內(https://ast-grep.github.io/reference/rule.html )。tree-sitter-kotlin 的註解列在 `extras`,可以出現在括號裡(https://raw.githubusercontent.com/fwcd/tree-sitter-kotlin/main/grammar.js )。
2. `\(\s*\)$` 只錨在結尾,註解尾端的 `(` 加換行加真正的 `)` 就能匹配。三列的回傳值明明有內容,卻靜默不挑。這和上一輪那條重大問題是同一類漏網。
3. 我判次要而不是重大(⚠):觸發要同時滿足「回傳集合建構或工廠呼叫」「最後一個引數後有行尾註解」「註解以左括號結尾」,很少見。
4. 可行修法(已在臨時版規則驗過):把 call_suffix 的條件改成 `{kind: call_suffix, not: {has: {kind: annotated_lambda}}, has: {kind: value_arguments, not: {has: {kind: value_argument}}}}`。`c.kt` 三列恢復命中。順帶 `listOf( /* none */ )` 與 `listOf(// none 換行)` 會變成不挑,這兩個本來就是空集合。其餘 51 個案例與修後相同。
5. 歸因:有證據的修復回歸。修前三列命中、修後零命中,同機、同一支 `c.kt`、ast-grep 0.51.2。

## 三問

**① 原問題修好了嗎**
- **集合那條重大問題:修好了。** 修前、修後兩版規則各掃修後的樣本檔,命中從 91 變 95,沒有任何命中消失。多出的正是 `copy1`~`copy4`(`ArrayList<Any>(xs).filterIsInstance<Int>()` 這類)。
- **樣本裡的其他新列:** `copy5`~`copy7` 兩版都命中,`blocks1`~`blocks3` 兩版都不命中。型別參數帶括號的空集合原本就認得,這次沒有弄丟。
- **較小那條(測試判準):修好了。** 我把兩版 `_cb3_rule_shape` 抽出來跑。`not: {has: {kind: x, inside: {stopBy: end, …}}}` 修前判「不用包」,修後判「要包」。

**② 正常、錯誤與相鄰路徑是否成立**

我另造 53 個回傳運算式,兩版各掃 C-74。

- **空集合照舊不挑:** `listOf <Int> ( )`、跨行括號、`java.util.`/`kotlin.collections.` 前綴、巢狀泛型 `>>`、`suspend () -> Unit`、`(() -> Unit)?`、`T & Any`、`*`、帶標註的型別參數。
- **照收:** `repo.listOf()`、`repo?.listOf()`、`ArrayList(xs)`、`ArrayList(load())`、`ArrayList<Int>() {}`、`.apply {}`、`.filterNotNull()`。
- **行為有變的另外幾個:**
  - 型別參數跨行帶尾逗號、`listOf/* c */()`:原本誤收,現在不挑,是改善。
  - `listOf<Int>() + listOf<Int>()`:原本被舊正則吞成空集合,現在會挑。兩邊都空時換成 `emptyList()` 是等價壞法,但寫法不實際,不列發現。
- **兩版都照收的空集合:** `java . util . ArrayList()`、套件名中間換行、`` `listOf`() ``、`(listOf())`。這是原有的多問,不是漏,與這次修補無關。
- **`has` 語意:** 不寫 `stopBy` 時只看直接子節點(官方預設 `neighbor`)。`all` 裡兩個 `has` 可以各自命中不同子節點,上面的結果已印證。第一個 `has` 沒限定節點種類,實測沒有造成誤認。
- **文法對照:** Kotlin 規格的 `callSuffix` 是 `[typeArguments] (([valueArguments] annotatedLambda) | valueArguments)`(https://kotlinlang.org/spec/syntax-and-grammar.html )。所以不帶 lambda 的零引數呼叫一定以 `()` 收尾,只有註解這個變數,也就是 F1。
- **測試:** `-k batch4` 結果 479 passed, 0 failed。
- **批次形狀判準:** 兩版判準套在各語言 `rules-choice` 的 238 份規則文件上,結果零差異。第三、五批的測試本身我沒有跑。

**③ 新發現的同一案例兩版結果**
F1:修前 C-74、C-75、C-76 各命中一處;修後三處都不命中。

## 參考(不列發現)
- **PIT:** 等價過濾只認 `Optional.empty`、`Stream.empty`、`Collections.emptyList/Map/Set` 與零引數的 `List/Set/Map.of`,不認 `new ArrayList()`(https://raw.githubusercontent.com/hcoles/pitest/master/pitest-entry/src/main/java/org/pitest/mutationtest/build/intercept/equivalent/EquivalentReturnMutationFilter.java )。我們的名單比它寬,沒看到它有而我們漏掉、且適用於 Kotlin 原始碼的常見寫法。`List.of()` 這類 Java 寫法會照收,屬於計劃〈天花板〉第 3 條「別的名稱照收」。
- **同屬天花板的其他空集合:** `listOfNotNull()`、`buildList {}`。
- **Stryker:** 支援清單頁沒說明「已經是空的就跳過」(https://stryker-mutator.io/docs/mutation-testing-elements/supported-mutators/ )。
- **沒查到:** Mull、detekt、IntelliJ 的對應判法,搜尋沒找到可引用的來源;ktlint 沒查。
- **測試判準的小偏差:** `not: {has: {stopBy: end, kind: x, not: {inside: {kind: z}}}}` 只往下找,修後卻判成「要包」,因為同一行有 `inside:` 字樣。現有規則沒有這種寫法;若日後出現,結果是測試變紅,不會靜默放過。

## 沒驗的範圍
- 沒跑不帶 `-k` 的整套測試,也沒做測試的改壞驗證。
- 本機 ast-grep 是 0.51.2,計劃寫 CI 用 0.51.1,CI 版本上的行為未判定。
- `c.kt` 與案例檔沒有用 kotlinc 編過。
- 固定席圖譜筆記照指示沒有逐條答。
- repo 沒有改動(`git status` 只見本輪卷證的未追蹤檔),我的臨時目錄已刪。

最高等級:次要(一條,不擋)。
