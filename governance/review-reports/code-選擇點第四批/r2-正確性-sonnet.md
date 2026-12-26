severity: minor

## F1 回傳空集合的建構子寫法沒排除,會產出行為相同的壞法
severity: minor
blocking: 否
引句:「- not: {regex: '^(emptyList|listOf|mutableListOf|arrayListOf)\s*(<.*>)?\s*\(\s*\)$'}」
file: `configs/ast-grep/kotlin-choice/rules-choice/ret.yml:168`
依據: repro: `ast-grep scan -r <修前或修後的 ret.yml> c.kt --json=compact`

```
c.kt 第 6 行: fun s6(): List<Int> { return ArrayList() }
修前(478181c5f): C-74 3 mutableListOf() / C-74 4 mutableListOf(1) / C-74 6 ArrayList()
修後:            C-74 4 mutableListOf(1) / C-74 6 ArrayList()
另一支 b.kt 修後也命中:
  C-74 java.util.ArrayList<Int>() / C-74 ArrayList() / C-75 LinkedHashSet() / C-76 HashMap()
```

1. 輸入是回傳型別為 `List<…>`、`Set<…>`、`Map<…>` 的函式裡 `return ArrayList()`、`HashSet()`、`LinkedHashSet()`、`HashMap()` 或 `LinkedHashMap()`。
2. 排除用的正規式只列了 `*Of` 那幾個函式名,所以建構子寫法照樣命中。
3. 壞法換成 `emptyList()`、`emptySet()` 或 `emptyMap()`,內容跟原本一樣,一般的測試分不出來,作者只能人工處置。
4. 這次修補處理的是同一類問題(空的可變集合不該被挑),只掃了工廠函式,沒掃建構子。C-75、C-76 是同一種寫法。
5. 計劃的 RET-3 到 RET-5 只列 `*Of`,〈天花板〉沒有寫建構子這個漏網。

歸因:有證據的原有漏查。兩版都命中 `ArrayList()`,指令與結果如上;修前版用 `git show 478181c5f…:ret.yml` 印到臨時目錄再掃。

## 修補三問

**① 原問題的修復有什麼行為證據**(同一支 `c.kt`,兩版規則各掃一次):

| 輸入 | 修前 | 修後 |
|---|---|---|
| `launch { forEach { if (it.bad) return@launch }; save() }` | 沒挑 | 挑到 C-79 |
| `return mutableListOf()` | 挑到 C-74 | 不挑 |
| `return mutableListOf(1)` | 挑到 | 仍挑 |
| `return emptyList<Int>()` | 不挑 | 仍不挑 |
| `forEach { if (it) return@forEach }` | 不挑 | 仍不挑 |

「五種跳出在 C-78、C-79 各有樣本守」:我把兩條規則分別弄壞(各排除 `break`、`continue`、`return`、`return@`、`return 值`),10 個組合都至少有一行樣本翻紅。

**② 正常、錯誤與相鄰路徑**

- **標籤比對判對的**(標籤指到本層,不挑):
  - 限定呼叫 `a.b.launch(ctx) {}`、安全呼叫 `x?.let {}`、泛型 `foo<Int> {}`
  - trailing lambda 前有引數
  - `withContext`、`coroutineScope`、`flow.collect`、鏈式 `.collect`
  - `foo() {}`、同名巢狀 `forEach`
- **匿名函式**:`fun(x) { if (x > 0) return }` 的尾端早退沒挑。
- **照收的**:
  - `forEach` 裡寫 `return@launch`、`run` 裡 `val v = run { if (x) return@run; 1 }`(後面還有值),兩者本來就該挑。
  - 放在括號裡的 lambda 也照收。這包含具名引數,例如 `Button(onClick = { if (busy) return@Button })`。修前不挑、修後挑,是等價壞法。計劃〈天花板〉第 3 條已寫明接受「lambda 放在括號裡」,所以不列發現。
- **邊角**:`foo { a } { if (it) return@foo }` 這種兩個 lambda 的寫法也照收,只是多問一次。
- **輸出量**:1000 個 `return@launch` 早退放在 lambda 裡,`sbr.yml` 整支輸出最大 1.19MB(含同檔 C-80 的 1000 筆賦值),耗時 0.42 秒;150 層巢狀 0.08 秒。沒看到平方成長。
- **測試**:`-k batch4` 結果 339 passed、0 failed(關鍵字也帶到型錄的 batch4 測試)。

**③ 新發現在修前、修後的結果**:見 F1,兩版都命中。

## 其他核對

- **自造常見寫法**(約 50 種,超過 25 種):
  - `for ((k,v) in map)` 與 `for` 迴圈的 `in` 不被 C-84、C-85 命中。
  - `'a'..'z'`、`0..<n`、`0 until n step 2`、`takeIf {} ?: x`、`.trim { }`、具名引數 `foo(x = 2)` 的行為符合計劃。
  - 延後初始化的 `val x: Int; x = 5`、`coerceIn(lo..hi)` 這類會編不過的壞法,計劃〈實務隱患〉已寫明。
- **智慧轉型**:`if (s?.isEmpty() ?: true) return 0; return s.length` 用 kotlinc 2.4.0 實編,原式靠智慧轉型編得過,而規則仍會挑這個 `return`。拿掉後應該編不過,但套壞法後的版本我沒實編。這落在〈天花板〉第 2 條「字面近似」,不列發現。
- **角色鏡頭**:
  - be-api-compat:`CHOICE_CATEGORIES`、`CHOICE_TIERS`、`CHOICE_KILL_HINTS` 三處都同步加了 `RET`。C#、Swift 表沒有 RET 列,讀碼判斷不受影響,我沒實跑它們的表。
  - be-authz:這次沒有端點或資料授權,不適用。
- **舊測試濾掉第四批列**:`_cb4_without` 只用在舊批次的釘值比對,S7 另外用帶第四批列的真表驗第一版六支樣本。第二、三、五批自己的樣本配上第四批列會挑出什麼,沒有釘值;我也沒跑那幾支舊測試,這點未判定。

## 固定席節點

我只看派工附的摘要,沒逐篇打開節點全文。

- **kotlin規則包**:新增 RET 類別與規則,摘要沒列合約行;這次跑到的樣本與形狀測試通過。
- **測試假綠形態**(還原翻紅要配前置斷言):修補用真樣本的 HIT、MISS 守住,我的弄壞實驗確認跳出那幾行會翻紅,沒看到牴觸。
- **授權與歸屬**:`kotlin-choice` 的規則檔跟既有各支一樣沒有 SPDX 行,`_VENDORED_TOOLKIT` 裡沒看到這個目錄,不影響。
- **bound-tests-gate、canary-audit**:閘與記帳程式沒改,不影響。
- **測試執行器、arch-alignment-lens、test-quality-handbook、lumos-cli-read 與其餘只列名的節點**:只因測試分檔牽連,主程式行為沒動,判不影響。
- **殘留問答**:分支相對 `main` 的差異沒有動 `residual-index`,治理帳差異裡沒有 residual 列,沒有換編號或重問的對象。

我自己的臨時目錄已刪除,repo 沒有改動。

整體最高等級:輕微(一條,不擋)。
