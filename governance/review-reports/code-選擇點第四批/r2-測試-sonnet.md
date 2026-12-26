severity: major

## F1 回傳值六列是各抄一份的規則,匿名函式與帶標籤 return 的排除只在 Boolean、Int 那兩份有測試守
severity: major
blocking: 是
引句:「check("S10 回傳值那幾列的運算式種類清單一字不差、共 32 種(計劃範圍 2)", len(set(kinds.values())) <= 1」
file: `scripts/lumos_tests/test_choice_batch4.py:538`
依據: repro: 在臨時複製品分三次改 `configs/ast-grep/kotlin-choice/rules-choice/ret.yml`(每次只改一份、跑完還原),每次跑 `env -u FORCE_COLOR python3.14 -B scripts/test_lumos.py -k batch4`;再用 `ast-grep scan --rule` 掃合成輸入確認行為改變
```
C-76 停點拿掉 {kind: anonymous_function}           → rc 0 | 339 passed, 0 failed
C-77 停點拿掉 {kind: anonymous_function}           → rc 0 | 339 passed, 0 failed
C-75 的 '^return[^@\w]' 改 '^return'(帶標籤也收)  → rc 0 | 339 passed, 0 failed
掃描(原規則 → 改壞後)
C-76 `val g = fun(): Int { return 1 }` 在回傳 Map 的函式裡:不命中 → 命中第 2 行 '1'
C-77 同形狀、回傳 String?:不命中 → 命中第 2 行 '1'
C-75 `xs.map { return@map it + 1 }` 在回傳 Set 的函式裡:不命中 → 命中第 2 行 'it + 1'
```
1. S10 只比六份的運算式種類清單。`rule:` 的兩個父節點分支、停點清單、`^return` 樣式沒有一致性檢查。
2. S5 樣本的匿名函式、帶標籤 return 兩種不命中寫法只放在回傳 Boolean 的位置;getter 只在 Int 那份有。
3. 改壞後,匿名函式的 `return 1` 會被換成 `return null` 或 `return emptyMap()`,編不過。S1 條款明寫這兩種不產生。
4. 補法:S10 比六份 `rule:` 段(去掉型別與字面值樣式後)一字不差,或每列各放一條匿名函式與 `return@` 的不命中樣本。

歸因:未判定(沒有對修前版跑同樣的改壞)。

## F2 回傳型別樣式的錨沒有反例,List 與 Boolean 兩列放寬後全綠
severity: major
blocking: 是
引句:「"list": _cb4_ret_rule("C-74", "user_type", "^List\\s*<",」
file: `scripts/lumos_tests/test_choice_batch4.py:63`
依據: repro: 把 ret.yml 的 C-74 `'^List\s*<'` 改成 `'List\s*<'`,或 C-72 `'^Boolean$'` 改成 `'Boolean'`,各跑 `-k batch4`
```
C-74 型別樣式拿掉開頭錨 → rc 0 | 339 passed, 0 failed
C-72 型別樣式拿掉錨     → rc 0 | 339 passed, 0 failed
掃描(原規則 → 改壞後)
C-74 `fun f(xs: List<Int>): MutableList<Int> { return xs.toMutableList() }`:不命中 → 命中 'xs.toMutableList()'
C-72 `fun f(xs: List<Int>): List<Boolean> { return xs.map { it > 0 } }`:不命中 → 命中 'xs.map { it > 0 }'
```
1. S1、S5 的回傳型別全是恰好符合的寫法。樣本檔裡沒有 `MutableList`、`List<Boolean>` 這類「名字含目標字樣但不是該型別」的反例。
2. 改壞後,回傳 `MutableList<Int>` 的函式會被換成 `return emptyList()`,回傳 `List<Boolean>` 的會被換成 `return true`,兩者都編不過。
3. 同樣拿掉錨的 C-73 會紅,但只是靠 S7 舊樣本的命中清單碰到。
4. 補法:樣本與 S1 各加 `MutableList<…>`、`MutableSet<…>`、`MutableMap<…>`、`List<Boolean>`、`List<Int>` 回傳的反例。

歸因:未判定(沒有對修前版跑同樣的改壞)。

## F3 takeIf 的安全呼叫寫法在真規則上沒有樣本
severity: minor
blocking: 否
引句:「("HIT", "C-87", "s.takeIf {"), ("HIT", "C-88", "s.takeUnless {")」
file: `scripts/lumos_tests/test_choice_batch4.py:321`
依據: repro: 把 api.yml 的 C-87 `'^(\?\.|\.)\s*takeIf$'` 改成 `'^\.\s*takeIf$'`,跑 `-k batch4`
```
C-87 不認安全呼叫 → rc 0 | 339 passed, 0 failed
掃 `val t = s?.takeIf { it.isNotBlank() }`:原規則命中 '?.takeIf',改壞後 0 筆
```
1. 改壞後,`s?.takeIf { … }` 這種常見寫法不再產生壞法,也沒有任何提示。
2. 同樣改法套在 C-89 會紅,因為樣本有 `?.trim()`。
3. 我只實跑了 C-87。樣本檔裡也沒有 `?.takeUnless`、`?.distinct`、`?.sorted`。

歸因:未判定(沒有對修前版跑)。

## F4 規則形狀判定只認得 stopBy 寫在最前面的單行 inside
severity: minor
blocking: 否
引句:「far = any(_re_mod.search(r"inside:\s*\{\s*stopBy: end\b", ln) for ln in code)」
file: `scripts/lumos_tests/test_108_choice_cov.py:227`
依據: repro: 把 `_cb3_rule_shape` 抽出來餵合成規則(第一個值是「要不要包雙重否定」)
```
inside: {stopBy: end, kind: function_declaration}   → (True, False, False)
inside: {kind: function_declaration, stopBy: end}   → (False, False, False)
inside: 換行 stopBy: end 換行 kind: …(區塊寫法)    → (False, False, False)
```
1. 後兩種與第一種語意相同,判定卻是「不用包」。之後有人照這兩種寫法加規則,S10 會要求他不要包。
2. 現有規則沒有踩到。這次的放寬也沒有讓原本抓得到的形狀漏掉:`far` 只多抓。
3. 被豁免的只有頂層單行 `  not: {has:`,它不產生次要標記。

歸因:未判定(修前版沒有 `far`,沒有另外實跑比對)。

## 改壞實驗總表
我依序跑了 24 處改壞,每次跑完還原,結束時 `git status` 乾淨。第一批曾因背景工作重疊而互相污染,那批結果全部作廢,下面只算依序重跑的結果。

- **存活 7 處**:
  - C-76、C-77 停點拿掉匿名函式(F1)。
  - C-75 帶標籤 return 也收(F1)。
  - C-74、C-72 拿掉型別錨(F2)。
  - C-87 不認安全呼叫(F3)。
  - C-85 拿掉 `strictness: cst`:我只掃了 `3 in xs`,原版與改版都不命中,看起來是等價改壞,⚠ 不列發現。
- **其餘 17 處翻紅**:包含跳出兩列的 do-while、while、自寫標籤、接收者呼叫、`isNullOrBlank`、throw,以及 check.py 的 RET 等級。

## 第 3 題:拿掉第四批測試檔
在複製品刪掉 `test_choice_batch4.py` 後,`-k points_batch` 是 79 passed、0 failed,舊批次照常載入。
再把型錄 C-19 的 `filterNot` 改成 `filterNotNull`,變成 73 passed、6 failed,第二、三、五批的穩定性測試都翻紅。濾掉第四批列之後,舊列改壞仍抓得到。

## 修補三問
**① 修復效果的行為證據**
- 把 sbr.yml、ret.yml 換回 478181c5 版、測試用修後版,`-k batch4` 是 338 passed、1 failed。紅的是 S5,列出 C-74 到 C-76 多命中空可變集合那幾行。
- 直接用 ast-grep 比兩版:`viewModelScope.launch { items.forEach { if (it.bad) return@launch }; repo.save(items) }` 修前 C-79 不命中,修後命中 `return@launch`。
- `return arrayListOf()` 修前 C-74 命中,修後不命中。
- S1、S2 的合成規則寫在測試裡,換回舊版真規則不會讓它們紅。守住真規則的是 S5。

**② 正常、錯誤與相鄰路徑(修後版掃描)**
- 尾端早退、標籤就是這一層的下列寫法都不被 C-79 挑:`fold(0)`、`withContext`、`scope?.launch`、`launch<Unit>(ctx)`、`with(x)`、`a.b.c.forEach`、`repeat`、`onEach{}.map{}`、`LaunchedEffect`、`buildList`。
- `forEach({ … })` 與 `lit@{ return@lit }` 修前不挑、修後會挑。計劃〈天花板〉第 3 點已明寫接受,不算新發現。
- `return ArrayList()`、`return sortedMapOf()`、`return kotlin.collections.emptySet()` 兩版都仍被挑。修補宣稱列的是工廠函式,這幾種不在其中;這只是觀察,不列發現。

**③ 新發現的案例在修前、修後**:F1 到 F4 是測試守不守得住的問題,修前版沒有跑對應的改壞,一律未判定。

## 固定席節點
- **kotlin規則包**:不影響。這包只改測試;雙重否定的判定放寬只豁免不產生次要標記的 `not: {has:`,缺口見 F4。
- **測試假綠形態(合約:還原翻紅要有現場成立的前置斷言)**:沒有破壞。空集合的「不產生」配了 `mutableListOf(1)` 會產生的正例,換回舊規則 S5 會紅。
- **測試執行器**:不影響。新分檔被入口載入,執行器本身沒改。
- **arch-alignment-lens、test-quality-handbook**:不影響,這份 diff 沒碰它們描述的行為。
- **授權與歸屬(兩條合約)**:不影響。新測試檔有兩行 SPDX,沒動 `_VENDORED_TOOLKIT` 與主程式檔頭。
- **bound-tests-gate**:不影響。只搬了 `_cb4_without` 與 `_CB4_IDS`,沒有改名或刪除既有測試。
- **canary-audit(兩條合約)**:不影響,沒碰 canary 的程式。
- **只列名的其餘節點**:我沒有逐篇打開,未判定。
- **殘留問答**:`governance/residual-index.json` 沒有改動,新增的帳本檔裡 `residual-ask` 為 0 筆。

我在自己的臨時目錄做完實驗後已把它刪掉,沒有改動受審 repo。最高等級是重大,共兩條(F1、F2),另有兩條輕微。
