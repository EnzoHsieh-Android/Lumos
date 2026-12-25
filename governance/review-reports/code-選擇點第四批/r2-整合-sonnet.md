severity: minor

## F1 用建構子建的空集合仍會被 C-74、C-75、C-76 挑到
severity: minor
blocking: 否
引句:「運算式本身是 `emptyList()`、`listOf()`、`mutableListOf()`、`arrayListOf()`」
file: `docs/lumos-toolchain-knowledge/Projects/選擇點表第四批常用語法_計劃.md:77`
依據: repro: `ast-grep scan --config sgconfig.yml --json=stream a.kt`(規則檔分別取 478181c5f 與 HEAD 的 ret.yml、sbr.yml)
```
== before
C-74 4 ArrayList<Int>()
C-76 5 sortedMapOf()
C-75 6 HashSet()
== after
C-75 6 HashSet()
C-76 5 sortedMapOf()
C-74 4 ArrayList<Int>()
```
1. 這三種回傳本身就是空集合,換成 `emptyList()`、`emptySet()`、`emptyMap()` 內容一樣,是等價壞法,要人放行。
2. 用真型錄加真規則跑,`LinkedList()`、`LinkedHashSet()`、`sortedSetOf()`、`HashMap()` 也會被挑到。
3. 實作跟計劃範圍 1 列的清單一致。落差在 S1 寫的「本身就是那個預設值就不產生」,以及修補宣稱的「空的可變集合」實際只涵蓋清單上的工廠函式。
4. 可以把這些名稱補進排除清單,或在〈天花板〉寫明。

歸因:有證據的原有漏查。兩版指令與結果如上,修前修後都挑。

## F2 迴圈尾端帶自己標籤的 continue 拿掉後等價,仍會被挑
severity: minor
blocking: 否
引句:「`throw` 與拿掉後結果一樣的不收;標籤指到外層 lambda 的照收」
file: `skills/kotlin-idioms/checks-catalog.md:1775`
依據: repro: 同 F1 的兩版掃描,輸入含 `a@ for (x in xs) { if (c) continue@a }`
```
== before
C-79 2 continue@a
== after
C-79 2 continue@a
```
1. `continue@a` 指向自己這層迴圈,又是本體最後一個陳述,拿掉後走到同一個地方。
2. 型錄寫拿掉後結果一樣的不收,規則的排除只認 `^continue$`。
3. 計劃〈天花板〉第 3 條只提到 `return@標籤` 認不出的情形,沒涵蓋這一種。
4. 後果是偶爾多問一次、由人放行,寫法本身少見。

歸因:有證據的原有漏查。兩版指令與結果如上,修前修後都挑。

## F3 功能提交訊息寫回傳值會換成空字串,規則沒有這一項
severity: minor
blocking: 否
引句:「回傳 `String` 換成 `""`、`Double` 換成 `0.0`、`Flow` 換成 `emptyFlow()`」
file: `docs/lumos-toolchain-knowledge/Projects/選擇點表第四批常用語法_計劃.md:112`
依據: file: `docs/lumos-toolchain-knowledge/Projects/選擇點表第四批常用語法_計劃.md:112`
1. `git log -1 --format=%B 478181c5f` 的第一條寫「把回傳值換成型別預設值(空字串、0、false、null、空清單)」。
2. 計劃〈不做〉明列不換空字串,`ret.yml` 的 C-72 到 C-77 也沒有 `String` 換 `""` 的規則。
3. 讀 log 的人會以為回傳字串的函式有被這道檢查守到。提交若已推出去就只能在 PR 說明裡更正。

歸因:有證據的原有漏查。這句在修前提交 478181c5f 的訊息裡就有,指令如第 1 點。

## F4 S9 的測試輸入跟預期值表寫的最後一行不同
severity: minor
blocking: 否
引句:「(函式最後再加一行 `return c`)RET-2 輸出 ≤1MB」
file: `docs/lumos-toolchain-knowledge/Projects/選擇點表第四批常用語法_計劃.md:234`
依據: file: `scripts/lumos_tests/test_choice_batch4.py:472`
1. 預期值表寫最後加 `return c`,測試的 `_cb4_s9_cases` 加的是 `return g(c)`。
2. 同一支測試檔開頭宣稱「輸入照抄、預期照抄」。
3. 命中數 501 不受影響,只是文字跟實作對不上。

歸因:未判定。沒有對修前版的測試檔另外查證。

## 修補三問

**① 原問題的修復效果有什麼行為證據**
- `viewModelScope.launch { items.forEach { if (it.bad) return@launch }; repo.save(items) }`:修後用真型錄加真規則跑出 C-79,壞法是把 `return@launch` 換成 `Unit`。帶大括號的同形由 C-78 刪掉 `return@launch`。
- `return mutableListOf()`:修前規則挑到 C-74,修後不挑。`arrayListOf()`、`hashSetOf()`、`linkedMapOf()`、`mutableListOf<Int>()` 修後都不挑。
- 五種跳出在 C-78、C-79 的樣本:我逐項讀 `choice-batch4.kt`,兩列各有 break、continue、return、return@標籤、return 值的 HIT 行,`_CB4_S5_MARKS` 也列了。

**② 正常、錯誤與相鄰路徑**
- 以下同層標籤的尾端早退都不挑:`scope.launch(ctx) { … return@launch }`、`run`、`with`、`foo<Int>`、`a.b.foo(1)`、`list?.forEach`、`repeat(3)`。
- `mutableListOf(1)` 仍挑,`emptyList<Int>()` 仍不挑。
- 自己寫標籤的 `forEach label@{ … return@label }` 照收,跟〈天花板〉第 3 條一致。
- 相鄰的缺口是 F1、F2。
- 修補宣稱的那幾個選例夠用。建議補 `ArrayList()` 這類與 `continue@標籤` 的案例,或寫進天花板。
- 這不是整體無回歸的保證。

**③ 新發現案例的修前修後**
F1、F2 兩版結果相同。F3 修前就有。F4 未判定。

## 條款、預期值表與筆記的核對
- **S1~S7、S9、S10**:綁定的九支測試名稱都存在,斷言對得上各條款(S1~S4 一支一條,S5、S6、S7、S9、S10 各一支)。我沒有執行任何測試。
- **S8、S11**:是人工條款,結果記在上線前實測的 Verification。實編我沒有重做,無法獨立確認。
- **預期值表**:S1~S4 抽了三十多個寫法,用真型錄列加真規則實跑,替換後的寫法都跟表一致。其中少數是表外的相鄰案例。
- **Verification 數字**:甲 80 = 55 行新增 + 25 行改挑,乙 59 = 38 + 21,跟比例欄的分子差一致。八個 0 次的列號對得上。量測條件與限制有寫明,包括加入前只量兩個提交、補編沒開 `allWarningsAsErrors`、壞法是手寫的。
- **型錄**:91 列、三級說明、C# 型錄的括號註記,跟規則檔與等級表一致。
- **範圍 4 / 規格閘**:Systems/規格閘 那條 WHY 第 2 級確實還沒列 RET,跟 2027-01-15 的回頭條件相符。

## 固定席節點
- **kotlin規則包**:新增的 WHY 跟規則形狀一致,包雙重否定的列號集合跟 S10 測試判定的集合相同,不影響既有宣稱。
- **測試假綠形態(INVARIANT)**:S9 先確認雙重否定拿得掉,才做對照;S7 有筆數下限。沒看到破壞。
- **授權與歸屬(兩條 INVARIANT)**:新增的 `ret.yml`、樣本與測試不在 `_VENDORED_TOOLKIT`,主程式檔頭沒改,不影響。
- **bound-tests-gate、canary-audit**:這次沒有改它們守的程式路徑,帳本只是追加,不影響。
- **測試執行器、arch-alignment-lens、test-quality-handbook**:只是新增一支測試分檔與改期待值,沒有改它們描述的行為。
- **只列名的節點**:沒有逐篇展開,不下結論。

**殘留問答**:`governance/residual-index.json` 在 `2baa344f8..HEAD` 沒有改動,治理帳差異裡 `residual-ask` 是 0 列,所以沒有要重問的項目。

我的實驗暫存目錄已刪除,repo 沒有改動。

整份最高等級:次要(四條都不擋推送)。
