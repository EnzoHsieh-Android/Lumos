severity: minor

## F1 「整份一字不差」現在抹掉整行排除,C-77 那行被改壞時沒有檢查會紅

severity: minor
blocking: 否
引句:「lambda m: f"{m[1]}?{m[2]}?{m[3]}" if m[1] else "        - not: ?\n", body)」
file: `/Users/enzo/harness/lumos-toolchain-choice-batch4/scripts/lumos_tests/test_choice_batch4.py:596`
依據: repro: 在複製品把 `ret.yml` 中 C-77 的 `{regex: '^null$'}` 改成 `{all: [{regex: '^null$'}, {inside: {kind: jump_expression}}]}`,分別在兩版跑測試,再用 ast-grep 掃 `fun a(): Int? = null`

```
修後 27d05499c,-k batch4:                     479 passed, 0 failed
修前 9311072f8,-k choice_rule_shape_batch4:   27 passed, 2 failed
  ✗ S10 前置:回傳值每一列都剛好有一處型別、一處字面值 {... 'C-77': 1}
  ✗ S10 回傳值那幾列除了型別與字面值,整份規則一字不差
ast-grep 掃 `fun a(): Int? = null`:原規則 C-77 不命中;改壞後命中 ('C-77', 1, 'null')
```

1. 改壞後,運算式主體的 `= null` 會被挑出來要人處置,也就是把 null 換成 null,而測試全綠。
2. 集合三列(C-74 到 C-76)另有「只差名稱清單」那條守著。C-72、C-73、C-77 的排除行只剩樣本在守。
3. 同形狀的改壞放在 C-72、C-73,樣本會紅。C-77 缺「運算式主體 `= null` 標 MISS」的樣本。
4. 後果是多問一題,不會放過東西,改壞的寫法也偏刻意,所以列為覆蓋面缺口。
5. 修法:只抹集合三列的排除行,其餘三列照舊只抹樣式字串;或補上那一行 MISS 樣本。

歸因:有證據的修復回歸(僅限測試覆蓋)。兩版指令與結果如上。

## F2 形狀判準把「往下找、同一行另有不帶 stopBy 的 inside」誤判成要包

severity: minor
blocking: 否
引句:「far = any(_re_mod.search(r"\bstopBy: end\b", ln) for ln in code if "inside:" in ln or not ln.startswith("  not: {has:"))」
file: `/Users/enzo/harness/lumos-toolchain-choice-batch4/scripts/lumos_tests/test_108_choice_cov.py:227`
依據: repro: 從兩版各取出 `_cb3_rule_shape`,餵 `rule:\n  kind: y\n  not: {has: {stopBy: end, kind: x, inside: {kind: z}}}`

```
9311072f8 -> (False, False, False)
5a2fd246b -> (True, False, False)
```

1. 這一行的 `stopBy: end` 屬於往下找的 `has`,`inside` 只看上一層。修後因為同一行出現 `inside:`,就把那個 `stopBy: end` 算成往上找。
2. 日後有規則寫成這樣,形狀測試會要求它包雙重否定。這是假紅,不會漏放。
3. 現有規則沒有踩到,`-k batch4` 全綠。

歸因:有證據的修復回歸。兩版結果如上。

## 三問

**① 原問題修好了嗎?**

- **有內容的集合:修好。** 自造 `.kt`(44 種寫法,另加運算式主體與 lambda 內 return),兩版各掃三列。
  - 修前不挑、修後會挑:`ArrayList<Any>(xs).filterIsInstance<Int>()`、`listOf<Any>(x).filterIsInstance<Int>()`、`emptyList<Int>().filterNot<Int>()`、`ArrayList<Int>(x).also<ArrayList<Int>>()`、`listOf<Int>().let<…>()`,以及它們在運算式主體與 lambda 內 return 的寫法。這些都判對。
- **修前會挑、修後不挑的只有四種**,都是真的空集合,判對:
  - 名稱與括號間夾註解(兩種寫法)。
  - 型別參數分多行。
  - `ArrayList<Int> /* <b> */ ()`。
- **兩版都照舊不挑:** 換行、空白、泛型巢狀、`<() -> Unit>`、`java.util.`、`kotlin.collections.`。
- **兩版都照舊會挑:** `listOf<Int>().plus(x)`、`(listOf<Int>())`、`+ xs`、`a.b.listOf()`、`listOf(f())`、`if`/`when`/`try`、尾端 lambda、`repo.listOf()`、`ArrayList(xs)`。
- **回歸釘有效:** 把舊 `ret.yml` 放回修後的測試跑 `-k batch4`,結果 477 passed、2 failed(樣本第 45 到 47 行等標 HIT 卻沒中,加上名稱清單檢查)。
- **形狀判準「頂層排除裡又往上找」:修好。** `not: {has: {kind: x, inside: {stopBy: end…}}}` 修前判 False,修後判 True;只往下找的 `not: {has: {stopBy: end, kind: x}}` 兩版都是 False。例外見 F2。

**② 正常、錯誤與相鄰路徑是否仍成立?**

- 修後基線 `-k batch4` 為 479 passed、0 failed。
- 修補差異只改了 C-74 到 C-76 的排除行,C-72、C-73、C-77 的規則沒動。
- 第三、五批的壞形狀我沒有另外造改壞案例。
- **改壞實驗**(每次只改一份,依序跑):

| 改壞 | 結果 |
|---|---|
| C-74 空括號樣式放寬、C-75 收窄 | 紅 |
| C-76 名稱拿掉 `$`、C-74 拿掉 `^` | 紅 |
| C-74 拿掉 `mutableListOf`、C-75 拿掉 `kotlin.collections` 前綴 | 紅 |
| C-72、C-73 排除行加位置條件 | 紅(樣本) |
| C-73 排除行加節點種類 | 紅 |
| 形狀判準:還原舊寫法、拿掉整個篩選、改看 `stopBy` | 紅(`-k batch4` 與 `-k choice_rule_shape`) |
| `_cb4_ret_rule` 拿掉空括號樣式 | 紅 |

- **存活的:**
  - C-77 排除行加位置條件:見 F1。
  - C-72 排除行加 `kind: boolean_literal`:行為等價。
  - 判準的 `"inside:"` 改成 `"inside"`:實質等價。
  - 測試用合成規則拿掉 `emptySet`:只影響測試自己的合成清單。
  - C-75 名稱清單多塞 `CopyOnWriteArraySet`:沒有樣本守著清單外的 Set 名稱。修前的比對同樣抹掉整段樣式,不是這次修補造成。
- **`subn` 計數:** 現有六份各只有一行八格縮排的 `- not: {`。型別行壞掉時計數掉成 1 會紅,我沒找到能湊成 2 又全綠的改法。

**③ 新發現在修前、修後的結果:** F1 修前紅、修後綠。F2 修前判 False、修後判 True。

## 其他

- **筆記新增那行:** 現象與根因跟實測一致。舊規則下 `ArrayList<Any>(xs).filterIsInstance<Int>()` 三列都不挑,修後都挑;它指的 `t_choice_samples_batch4` 在舊規則下確實翻紅。
- **與這次修補無關的舊行為:** `listOf(/*a*/)`(括號內夾註解)兩版都仍當成非空而挑出,只是多問一題。
- **角色卡:** be-api-compat、be-authz 不適用。這次只改靜態規則與測試,沒有端點或對外欄位;差別只是上述寫法的選擇點會多出或消失。
- **固定席節點:**
  - `kotlin規則包`:不破壞,新增筆記與實測相符。
  - `測試假綠形態`:樣本 HIT 行在舊規則下會紅,現場成立。
  - `授權與歸屬`:沒動授權檔、檔頭或隨附清單,不影響。
  - `bound-tests-gate`、`canary-audit`:沒動其程式,不影響。
  - `測試執行器`、`arch-alignment-lens`、`test-quality-handbook`:只改測試內容與樣本,不影響。
- **殘留問答:** `governance/residual-index.json` 在完整改動範圍內沒有變動。
- **過程瑕疵:** 我前兩個改壞腳本一度同時改同一個複製品,結果互相污染。我只停掉自己那兩個程序群組,還原後全部依序重跑,上面只採重跑的數字。
- **清理:** 臨時目錄已照指定指令刪除;原 repo 沒有改動。
- **沒驗:** 整套測試、真專案掃描、第三與五批的壞形狀改壞。

最高等級為次要,兩條都不擋。
