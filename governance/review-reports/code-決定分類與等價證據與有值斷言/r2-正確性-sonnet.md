severity: minor

審查範圍:修補差異全部 hunk、修前(1ba1e1a2)與修後(b41b9308)各載入一份 `scripts/lumos`,逐項走輸入。我用臨時複製的測試檔加探針案例,沒有改 repo。本機跑過的子集(`-k`):`t_choice_waive_tool_mark`(9 條)、`t_choice_layer_equiv_evidence`(35)、`t_sd_category`(45)、`t_tq_guard_presence`(54),全過。

### F1 `_TG_PRESENT_OTHER` 只要函式裡出現 check/require/expect 就整支不報,前置條件與只比 null 的也被放掉
severity: minor
blocking: 否
引句:「_TG_PRESENT_OTHER = re.compile(r"(?<![\w.:])(?:check|require|expect)\s*[({]")」
依據: repro: 在複製出來的測試檔裡加探針測試,用 `python3.14 <臨時目錄>/s/test_lumos.py -k t_zz_probe2` 分別載入修前與修後的 `scripts/lumos`
```
## before
PROBE g1 require(file.exists())|assertNotNull(r) -> FLAGGED
PROBE g2 assertNotNull(r)|require(r != null) -> FLAGGED
PROBE g3 check(r != null) -> not flagged
PROBE g4 expect(repo.find()).andReturn(x)|assertNotNull(r) -> FLAGGED
## after
PROBE g1 require(file.exists())|assertNotNull(r) -> not flagged
PROBE g2 assertNotNull(r)|require(r != null) -> not flagged
PROBE g3 check(r != null) -> not flagged
PROBE g4 expect(repo.find()).andReturn(x)|assertNotNull(r) -> not flagged
```
歸因:有證據的修復回歸(g1、g2、g4 修前會報、修後漏報;g3 修前後都不報,屬原有)

1. g1:`require(file.exists())` 是前置條件,沒有比對被測結果,測試仍然只有 `assertNotNull(r)`。`_tg_presence_only` 在 `_TG_PRESENT_OTHER.search(...)` 那一行直接回 False。
2. g2:`require(r != null)` 本身就只問有沒有值,跟「checkNotNull 只問有沒有值所以不中」的設計理由矛盾。
3. g4:Java 的 EasyMock `expect(mock.x()).andReturn(...)` 是錄製階段,不是斷言,一樣讓提醒靜默。
4. 這是只提醒不擋的通道,所以只算 minor。修法:改成要求 check/require 的條件不是 null 比較、`expect` 後面接 `{`。測試 n19 到 n21 只覆蓋比對值的寫法,沒有這三種反例。

### F2 tried 剛好三段,輸入裡自己帶 `->` 的寫不出來
severity: minor
blocking: 否
引句:「if len(segs) != 3 or not all(segs) or _real_chars(t) < 2:」
依據: repro: 載入修前與修後的 `scripts/lumos`,對 `_choice_layer_tried_errs(["a->b -> x -> x"])` 與 `_choice_tried_errs` 各跑一次
```
before: 'a->b -> x -> x' []
after : 'a->b -> x -> x' ['tried 第 1 項要剛好三段、用兩個箭頭(→ 或 ->)隔開、每段都有字,每項寫一組「輸入 → 改壞前 → 改壞後」']
```
歸因:有證據的修復回歸(修前收、修後退,屬於「剛好三段」的副作用)

1. 被測程式是 Kotlin 時,輸入常帶 lambda 或 `when` 的 `->`,例如 `{ x -> x + 1 } → 2 → 2`。切成四段就被退,整筆判讀退回,那一行回到「還沒判讀」。
2. 錯誤訊息沒說輸入本身不能含 `->`,也沒給逃生寫法,例如只用 `→`。
3. 判讀材料裡的 `_CHOICE_LAYER_ANSWER` 也沒提這個限制。

### F3 `x.shouldNot(beNull())` 的點呼叫寫法不列
severity: minor
blocking: 否
引句:「or (w.group(0) == "shouldNot" and re.match(r"\s*be(?:Null|Empty)\s*\(\s*\)", line[w.end():]))」
依據: repro: 同 F1 的探針,案例 g5
```
before: PROBE g5 x.shouldNot(beNull()) -> not flagged
after : PROBE g5 x.shouldNot(beNull()) -> not flagged
```
歸因:有證據的原有漏查(修前後結果相同)

1. 修補只認空白隔開的中綴 `x shouldNot beNull()`。這支案例走 `_tg_present_stmt` 而不是 `_tg_present_infix`,漏報。
2. 這是 Kotest 的合法寫法,派工詞也點名要看,只提醒不擋,所以放 minor。

### 已驗、沒有發現的主張
- **part 邊界**:`1.0`、`-1`、`0`、`3`、字串與 `True` 都在 `_sd_unpack` 退件,清單沒動。單份材料 `part:1` 收,`part:2` 退。多份材料不寫 part、或寫 `"part": None`,都退並教「最外層要寫 part」,照做就收,救法有效。
- **同一份重交**:第 1 份交兩次,印「沒掃齊(收到 1 份答案,材料共 2 份)」。第 1 份重交補上,印「這類沒有」。沒有 `none` 鍵但有 part 也能收。
- **取代範圍**:同一份重交只取代 `scans` 紀錄,不取代題目列。我重交第 1 份並換了題目,清單裡新舊各留一列(rows=2)。計劃第 8 點的措辭是「取代那一份的舊紀錄」,字面上成立,但想靠重交更正錯題的人會留下舊題。這是原有行為(修前 `keep=old["rows"]` 已是這樣),我沒有證據判它是缺陷,留給作者確認用語。
- **舊格式**:先交舊陣列、再交新格式的第 1、2 份,六類永遠印「沒掃」。計劃第 8 點已寫明這是設計,不是新洞。修前 `scans` 的 list 形狀沒進過任何分支外的版本(基準 37caa77 沒有 `scans`),`_sd_load` 讀到舊形狀會當成「還沒列過」並整份換掉,沒有已提交的清單檔受影響。
- **tried 消毒**:`_path_special_chars` 擋 `\u200d`、`\u200c`、軟連字號、孤立替身字元,放行 `\ufe0f` 與 `\u0301`。多人 emoji 組合(含零寬連字)被擋,修前也是退(當時退因是段數),屬刻意取捨。全形空白被 `\s` 吃掉,等價比較成立。只差大小寫算不同,退件,訊息正確。
- **tried 顯示**:`_choice_layer_tried_lines` 整句印出,收件已限 300 字。`st["doc"]` 在 `_choice_layer_state` 回傳裡一定有(程式碼第 101901 行),不會 KeyError。待複核的放行也印證據。
- **lint-waive 合併**:`_lint_waivers_add(extra=…)` 的 `extra` 排在 `key` 前面展開,無法蓋掉 `key`。選擇點與一般放行的重複放行訊息一致。
- **改名**:舊名 `_choice_tried_*`、`_CHOICE_TRIED_*`、`_choice_tool_mark` 在 scripts 與筆記、skills 都是 0 筆。
- **改壞驗證**:三個改壞版本各自讓對應測試翻紅。`if segs[1] != segs[2]` 改成 `if False` 時 `t_choice_layer_equiv_evidence` 紅。`_TG_PRESENT_OTHER` 拿掉 `require` 時 `t_tq_guard_presence_detect` 的 n21 紅。scans 取代條件改成不取代時 `t_sd_category_parts` 紅兩條。
- **沒驗的範圍**:併發與兩個請求同時進來(manifest 判範圍外)。沒有跑不帶 `-k` 的全套。圖譜筆記的逐字一致性我只抽查了計劃第 7、8、9、12 點與 `05-設計審查迴圈.md` 第 2、3 步。

### 固定席筆記
本輪沒附固定席節點(鏡頭計算超時),也沒有「這次新增的殘留」段,所以不逐條答。我翻了差異裡的三本帳(`docs/.canary-log.jsonl`、`docs/.escape-log.jsonl`、`docs/.governance-log.jsonl`),只有記帳行,沒看到新增殘留。角色卡沒附,略過。

### 修補三問
1. **原問題的修復效果**:有行為證據。
   - 同一份重交算一份:`t_sd_category_parts` 的「同一份交兩次」與「重交改口、補上」三案,我用改壞版本讓它們翻紅。
   - tried 改壞前後必須相同:S7 退件表,改壞後翻紅。
   - 證據整句印出:S6 的 93 字案例。
   - 待複核的放行也印證據:`t_choice_waive_tool_mark` 最後一案。
   - 中綴 `should` 與 `shouldNot`:n18、n22、p12。
2. **修補處的正常、錯誤與相鄰路徑**:大致成立。單份材料與舊陣列照舊,part 的各種壞值都整份不收且清單不動,一般與選擇點的 lint-waive 路徑一致。例外是 F1(有值提醒對前置條件與 EasyMock 的漏報變多)與 F2(輸入帶 `->` 的證據寫不出)。這兩條都是修補把判法收緊或放寬後的副作用。
3. **新發現的同一案例在修前、修後**:F1 的 g1、g2、g4 修前報、修後不報。F2 修前收、修後退。F3 修前後都不報。兩版都是從 1ba1e1a2 與 b41b9308 取出的 `scripts/lumos`,載入同一份測試工具跑出來的。

總結:最高等級 minor。
