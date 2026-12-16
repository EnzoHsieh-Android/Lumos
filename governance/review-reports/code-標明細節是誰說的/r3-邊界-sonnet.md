severity: major

邊界席(邊界-sonnet)第 3 輪報告。審材是 `r3-pack-甲.patch` 與 `r2-repair.patch` 裡 `scripts/lumos` 的部分。我在自己的 clone 裡造了 150 多組怪輸入,新舊兩版(`1a624c801f3f` 與 `84c90b850817`)逐一對跑,另外對 Kotlin 與 C# 測試檔做了約 1 萬次隨機突變比對。

## 發現

### F1 數字切詞修補讓「`.` 加數字再接英文字母」的文字直接丟 IndexError,整支 `spec-origin` 崩潰
severity: major
blocking: yes
引句:「(?<![0-9A-Za-z_.)\]])(?=\.[0-9]))(?:\.[0-9][0-9_]*)?(?:[eE][+-]?[0-9]{1,9})?[lLfFdDmMuU]{0,2})」
依據: repro: 在 clone 裡載入 `scripts/lumos` 呼叫 `_so_tokens('.7z')`
```
## 修後 scripts/lumos
    if t[0] == "-":
       ~^^^
IndexError: string index out of range
## 修前 old_lumos
[('word', '7z', 1, 3)]
```
- 輸入:任何一段文字裡有「`.` 加數字、後面緊接 ASCII 字母或底線」,而 `.` 前面不是字母、數字、底線、`.`、`)`、`]`。例如 `.7z`、`.3gp`、`.5x`、`.5é`、`.5e`。
- 走到哪一段:`_SO_TOK_RE` 新加的 `(?=\.[0-9])` 分支允許數字本體為空。`.7z` 的 `.7` 後面是字母,結尾的 `(?![^\W…])` 不過,小數部分被退回成「零寬的空數字」。`_so_tokens` 對這個空字串呼叫 `_so_num("")`,`t[0]` 越界。
- 結果:`_so_num` 沒有處理空字串。同一個輸入在修前版是正常的 `[('word','7z')]`。
- 影響面,兩條入口都會踩到:
  - 測試端:Kotlin 測試寫 `assertEquals(".7z", ext(item("Egg")))`。
  - 計劃端:〈需求原話〉寫「要支援 .7z 格式」。
- 指令層結果:
  - `lumos spec-origin P_計劃` 的輸出尾端是 traceback,回傳碼 1。修前版回傳碼 0,並照常列出「7z」那一題。
  - `lumos spec-gate` 與 `spec-trace` 有外層 try/except 接住,不改回傳碼。但整段「細節出處」變成「算不出來(IndexError…)」,題目與統計全部消失。
- 隨機突變(約 1 萬筆)唯一炸開的就是這一類。
- 歸因:有證據的修復回歸。修前版的兩個指令(`_so_tokens('.7z')` 與 `spec-origin`)都不崩,崩潰來自這次修補新加的 `.5` 判讀。

### F2 MockK 的 `verify(exactly = 1) { repo.save(4242) }` 這種有參數的 verify,大括號裡寫死的值兩邊都不算
severity: minor
blocking: no
引句:「msg = re.compile(r"\s*+\{").match(fn["mbody"], b) if name else None」
依據: repro: `_so_file_tests` 餵 `verify(exactly = 1) { repo.save(4242) }`
```
new: ('t1', 'verify(exactly = 1)', [('num','1')]) ... inputs []
old: ('t1', 'verify(exactly = 1)', [('num','1')]) ... inputs [('num','4242')]
```
- 修補把「斷言後面緊跟的 `{ … }`」一律當成訊息 lambda,把斷言範圍延伸過去。
- 對 `assertTrue(x) { "msg" }` 這樣是對的。
- 對 `verify(exactly = 1) { repo.save(4242) }` 與 `coVerify(atLeast = 2) { … }`,lambda 內的 4242 是要驗的呼叫引數。
  - 修後它既不進「預期值」,也不進「測試輸入」,從此沒人問。
  - 不帶括號的 `verify { repo.save(4243) }` 則會被列成預期值。
  - 同一個值在別處當預期值出現時,修前會被輸入豁免,修後會多問一題。
- 歸因:有證據的修復回歸。修前它是輸入、同樣沒被問;修後是從輸入欄也被抹掉。

### F3 `@CsvSource` 帶 `ignoreLeadingAndTrailingWhitespace` 等常見旗標時整支測試改成「認不出」
severity: minor
blocking: no
引句:「換了分隔字元或用 textBlock:欄位對不準,交給「認不出預期值」那一句」
依據: repro: `@CsvSource(value = ["egg,7771", "tea,7772"], ignoreLeadingAndTrailingWhitespace = true)` 搭配 `assertEquals(n, f(a))`,跑 `lumos spec-origin --json`
```
new: ask/rest/degraded 空,unchecked=['1 支測試認不出寫死的預期值:p']
old: ['7771'](只有第一列,第二列漏)
```
- 修補只要 `named` 裡有 `value` 以外的任何名字就整個跳過。
- `delimiter`、`textBlock` 確實會讓欄位對不準,但 `ignoreLeadingAndTrailingWhitespace`、`nullValues`、`emptyValue` 不影響欄位位置,也被一起跳過。
- 結果有明講(「沒查」清單裡有),所以只是漏報。
- 歸因:有證據的修復回歸(修前至少抓到第一列)。

### F4 〈出處舉證〉與〈預期值表〉分隔列的警告對一到兩個短橫線的分隔列誤報
severity: minor
blocking: no
引句:「表頭下面少了 |---|---| 那一列,這一列被當成它、沒讀進去」
依據: repro: 預期值表分隔列寫 `|-|-|-|-|`,下一列 `| S1 | a | b | 人 |`,呼叫 `_so_targets(text, probs)`
```
new: rows=[('S1','a','b')], probs=['〈預期值表〉表頭下面少了 |---|---| 那一列,這一列被當成它、沒讀進去']
old: rows=[('S1','a','b')], probs=[]
```
- `_EXPECTED_SEP_RE` 要三個以上橫線,所以 `|-|-|` 與 `|:-:|` 這種合法的 GFM 分隔列不過檢查。
- 但資料列其實有被讀進來,警告說「沒讀進去」是錯的。
- 同一批條件下,真的少了分隔列時警告才對:第一列資料確實被吃掉。
- 另一個小瑕疵:一列超過 4000 字會同時印「超過 4000 字,沒讀」與「要剛好 4 格,現在 0 格」兩句,後一句多餘。
- 歸因:有證據的修復回歸(修前版這兩句都不印)。

### F5 〈需求原話〉被註解掉時,輸出說「計劃還沒有 ## 需求原話 這一節」
severity: minor
blocking: no
引句:「計劃還沒有 ## 需求原話 這一節:把人說過的話逐字放進去」
依據: repro: 計劃用 `<!--\n## 需求原話\n…\n-->` 包住整節,跑 `lumos spec-origin P_計劃`
```
new: 需求原話:0 筆算數(計劃還沒有 ## 需求原話 這一節:把人說過的話逐字放進去)
old: 需求原話:1 筆算數
```
- 這個改動本身符合設計:註解掉的話不算數,偏保守。
- 但訊息不是「這一節在註解或圍欄裡」。
- 行內註解那種寫法(`<!-- - [Q1] … -->`)連這句都不印,原話無聲消失(只顯示「0 筆算數」)。
- 歸因:有證據的修復回歸。

## 邊界清單核對結果(沒問題的,不報)
- 空檔、只有註解的測試檔、中文與反引號函式名、巢狀類別、字元常值、三引號、C# 逐字與原始字串、表達式主體方法、條件編譯、疊 50 個標註:都不丟例外,輸出與修前相同或更準。
- 計劃端:
  - BOM 與 CRLF 的計劃,讀取正常;`--answer` 有明確擋下訊息,計劃沒動。
  - 同名節出現兩次、節在圍欄或註解裡、空節、只有表頭的表:都正常。
  - 預期值表三格或五格、行內 `|`、`\|`:都有「這一列沒查」。
  - 零寬字元與全形編號:都有「條款不存在」。
- git 邊界:
  - 新檔、刪檔、改名、二進位、非 UTF-8、符號連結、管線、資料夾冒充 `.kt`。
  - 檔名含空白、中文、引號。
  - `--base` 給標籤、樹、blob、不存在、空字串、`-x`。
  - 沒有任何提交、沒有主線、不在 git 裡。
  - 以上都有訊息或安靜略過,沒有崩潰,也沒有卡住。
- `--answer`:
  - 空 `--quote`、空 `--who`、只有標點、開頭是 `-`、多行含空行、含 `[S9]`:都正確擋下或寫入。
  - 32 種符號值(含表情、組合字、零寬、`#*$%\|`)寫回後再跑,題目都消失。標點類(`-`、`--`、`...`、`!`、`?`、`—`、反引號)本來就不算符號,依〈用詞〉設計。
- 效能:3000 條斷言、深度 3000 的括號或 lambda、2000 次 Received、1e99999 與 9 位數指數、10 萬位數字、10 萬字元的逗號與負號串,新版都不比舊版慢(巢狀 `Assert.Throws` 還快了 25 倍)。

## 三問
①原本的問題修好了嗎:大致有。
- 負數與 `.5` 現在帶正確符號與值(`-.5` 原本變 5,`.5e3` 原本變 5000)。
- 超大指數不再展開。
- 一列太長、條款太長會明講。
- 但同一個 `.5` 修補在「`.` 數字後接字母」時帶出 F1。
- 跑過:`_so_tokens` 與 `_so_num` 四十幾種形狀新舊對照。

②修補處的相鄰路徑還成立嗎:多數成立,三處例外。
- `spec-gate` 與 `spec-trace` 的外層 try/except 把 F1 吸收掉,不改回傳碼。
- `spec-origin` 本身沒有,所以崩潰。
- F2、F3 是修補處縮窄識別範圍的副作用。
- 跑過:e3 到 e17 一整組(計劃形狀、git 形狀、`--answer`、gate 與 trace 回傳碼)。

③新發現同一案例修前與修後:
- F1:修前 `spec-origin` 回傳碼 0 並列「7z」,修後 traceback 回傳碼 1。
- F2:修前 4242 是輸入,修後兩邊都不算。
- F3:修前抓到 7771,修後整支「認不出」。
- F4、F5:修前沒有警告,修後多一句不準的警告。

## 固定席
- `Systems/lumos-cli-read.md`(search 排除 superseded):不受影響。
- `Systems/guard-kill.md`(guard kill 回傳碼與 JSON 純度):不受影響。
- `Systems/pitfalls-code-loop.md`:不受影響。
- `Systems/bound-tests-gate.md`(綁定測試逐支真跑):不受影響。
- `Systems/lumos-cli-lifecycle.md`(re-inject 保留 sentinel 外內容):不受影響。
- `Systems/測試假綠形態.md`:有牽連。F1 目前沒有任何測試釘住「`.7z` 這類輸入不崩」,新舊 `t_spec_origin_tokens` 都不會翻紅,屬於測試照綠的改壞。
- `Systems/design-loop.md`:不受影響。
- `Systems/loop-convergence-recording.md`:不受影響。

整份最高等級:major(F1,blocking: yes)。

涉及的程式在 `scripts/lumos` 的 `_SO_TOK_RE`、`_so_tokens` 與 `_so_num`。席位目錄 `/tmp/lumos-seat-work/code-標明細節是誰說的/邊界-sonnet` 已刪除。
