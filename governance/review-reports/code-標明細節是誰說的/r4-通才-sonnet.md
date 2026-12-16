severity: minor

## 發現

### F1 出處舉證表頭那一列超過 4000 字時,整張表改成照收,不再整張不算數
severity: minor
blocking: no
引句:「rows = [(no, [c.strip() for c in _expected_split_cells(s)] if len(s) <= _SO_MAX_LINE else None) for no, s in tbl]」
依據: repro: 見下方圍欄
歸因:有證據的修復回歸

- 輸入:〈出處舉證〉表頭那一列塞進 4100 個字,其餘列都正常。
- 修前,`_so_table` 對太長的列回 `[]`。表頭變成 `[]`,`_so_claims` 的表頭檢查 `tuple(head) != _SO_CLAIM_HEAD` 成立,整張舉證表不算數。
- 修後,太長的列改回 `None`。表頭因此回 `None`,`_so_claims` 的 `head is not None and …` 檢查被跳過,資料列照收,不再整張作廢。
- 影響:表頭沒驗到,舉證列卻照樣被當成「人說的」。這支指令只提示不擋,輸入又很極端,所以等級只有 minor。
- 改法:表頭太長時回一個不等於 `_SO_CLAIM_HEAD` 的哨兵值(例如 `[]`),或在 `_so_claims` 另外判。

```
old data [(5, ['S1', '人說的', 'Q1「好」'])] head [] [{'line': 3, 'why': '〈出處舉證〉這一列超過 4000 字,沒讀'}]
old -> table rejected
new data [(5, ['S1', '人說的', 'Q1「好」'])] head None [{'line': 3, 'why': '〈出處舉證〉這一列超過 4000 字,沒讀'}]
new -> table accepted, rows 1
```

指令:我用腳本分別載入修前的 `scripts/lumos`(`git show 84c90b850817`)與修後的版本,各跑一次 `_so_table`,再套用 `_so_claims` 的表頭判斷。

### F2 檔名以 Spec 結尾的一般 C# 程式檔,被列成「名字像測試檔」而進了沒查清單
severity: minor
blocking: no
引句:「名字像測試檔,但裡面沒有認得的測試標註,沒查」
依據: repro: 見下方圍欄
歸因:有證據的修復回歸

- 輸入:分支改到的 `OrderSpec.cs`,內容是 specification pattern 的一般類別,沒有任何測試標註。
- 修前,`_so_scan_new` 對這種檔回空,「沒查」清單沒有它。
- 修後,`_SO_NAMED_TEST_RE = (?:Tests?|Specs?)\.(?:kt|cs)$` 命中,多一筆 unchecked。
- 影響:規格閘那一行會多印「另有 N 項沒查」。這是領域物件常見的命名,每次推送都會有雜訊,使用者不知道要查什麼。
- 改法:C# 不收 `Spec`,只對 Kotlin 收,因為 Kotest 的 `StringSpec` 才是沒有標註的測試。或者要求檔內含 `StringSpec`、`FunSpec`、`DescribeSpec` 這類基底類別,才列為沒查。

```
old ([], []) []
new ([], []) [{'file': 'OrderSpec.cs', 'why': '名字像測試檔,但裡面沒有認得的測試標註,沒查'}]
```

指令:對只有 `OrderSpec.cs` 的工作目錄呼叫 `_so_scan_new`,修前修後各跑一次。

## 三問

1. 原本的問題有沒有修好:有,逐項自己造輸入跑過。
   - `_so_quotes` 的註解原話:原話整段在多行註解裡會印「寫在 HTML 註解裡,不算數」;引用行內的 `<!-- 註 -->` 照原樣留下。
   - 數字切詞:對 30 萬組亂數字串比修前修後,只有修前會吐出空字串數字的那 1036 組不同。
   - Kotlin:`verify(exactly = 1) { repo.save(5173) }` 現在讀得到 5173,`CsvSource([...])` 與 `nullValues` 的欄位對得上。
   - C#:`Assert.That(x == 4417)` 現在讀得到 4417。
   - 硬上限與數字檢查:`-k spec_origin_hard_stop` 8 支、`-k spec_origin_odd_numbers` 5 支全過。
2. 修補處的正常、錯誤與相鄰路徑:都還成立,但有 F1、F2 兩處小回歸。
   - 相鄰路徑確認過 `_so_decls` 的 bisect 改寫、`_so_old_blobs` 分批、`_so_hard_limit` 的 `BaseException` 設計(不被各處的 `except Exception` 吃掉),以及 `_so_judge` 與 `_so_occs` 不改動 `rep`(逾時後改走 `values(False)` 是安全的)。沒有發現問題。
   - `_plan_sources_is_new` 取代手寫判斷,語意只在「今天早於 since」這種極端環境變數覆寫下才不同。
3. 新發現的同一個案例,修前與修後:F1 修前整張不算數、修後照收。F2 修前沒查清單沒有它、修後多一筆。兩者都是修補帶進來的,所以歸因寫「修復回歸」。

## 固定席

- `lumos-cli-read.md`:search 排除 superseded 的合約。這份改動不碰 search,不受影響。
- `guard-kill.md`:不碰 guard kill 的回傳碼與 JSON 輸出,不受影響。
- `pitfalls-code-loop.md`、`loop-convergence-recording.md`、`design-loop.md`:改動只新增 `_so_` 開頭的函式,以及規格閘多印的一行。`_plan_sources_is_new` 取代手寫判斷,只在上述極端環境變數覆寫下語意不同。處置閘的條款綁定測試不受影響。
- `bound-tests-gate.md`:這份改動沒有改綁定測試的執行路徑,不受影響。
- `lumos-cli-lifecycle.md`:不碰 re-inject,不受影響。
- `測試假綠形態.md`:不受影響。

整份最高等級:minor
