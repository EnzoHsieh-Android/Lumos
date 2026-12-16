severity: major

我把怪輸入真的餵進 `lumos spec-origin`(CLI 與 `_so_` 函式),跑過這些項目:
- 計劃類:BOM、CRLF、空節、只有表頭、格內有 `|`、同名節兩次、圍欄與註解內的節、三格與五格的預期值表、巢狀「」。
- 測試檔類:Kotlin 與 C# 的各種斷言寫法、表達式主體、逐字與原始字串、多個標註、`#if`、同名測試。
- git 類:檔名有空白、中文或引號,新檔、刪檔、改名、二進位檔、`--base` 給標籤、樹、blob 或空字串,沒有主線、detached HEAD、淺複製。
- `--answer` 與 `--quote` 各種值。

另外對 `_so_file_tests`、`_so_quotes`、`_so_claims` 各做約 3000 次隨機變異,沒有任何例外。1.2 MB 的測試檔約 3 到 6 秒跑完。實驗目錄已刪。

### F1 一支測試裡只要有一個認得的斷言,`check`、`require`、`expect` 這類寫死的預期值就整個不見
severity: major
blocking: no
引句:「blind = not any(v for _k, v, _u in stmts) and not any(v for _k, v in rows)」
依據: repro: 在 `app/src/test/java/MenuTest.kt` 放一支測試 `assertEquals(7, total(3, 4))` 加 `check(f() == "E301")` 加 `require(g() == "E302")`,對一份只有 `[S1]` 的計劃跑 `lumos spec-origin P_計劃 --json`
```
== kt mixed check() ask [] unch [] inp [] triv 1
== kt only check() ask [] unch [('MenuTest.kt', '1 支測試認不出寫死的預期值:a')] inp [] triv 0
```
- 「沒查」只在整支測試完全沒有認得的值時才標。
- 只有一個 `check(...)` 時有報,多一個 `assertEquals(7, total(3, 4))` 就整支不報。那條斷言的 7 是 3 加 4,被算成「算得出來」的數字(`triv 1`)。
- `E301` 和 `E302` 沒進題目,`unchecked` 也是空的。
- 同樣的現象:`expect(f()).toBe("E304")`,以及 C# 的 `Check("E308")` 與 `Expect(x).To.Equal("E309")`。
- 05 手冊寫「自訂斷言函式讀的預期值看不到,會列成沒查」,這裡沒有列。
- 修法:按斷言名稱逐條記「認不出」,而不是整支測試只算一次。

### F2 科學記號與二進位數字字面在斷言裡消失或被拆壞
severity: minor
blocking: no
引句:「out += [(x, v, v) for x, v in _so_atoms(code) if x == "num"]」
依據: repro: 單一斷言 `Assert.Equal(1e10, G())`,`Assert.Equal(0b101101, G())`,Kotlin `assertEquals(1.5e-3, g())`,`assertEquals(2.5E7, g())`
```
cs only 1e10      ask [] unch [] triv 0
cs only 0b101101  ask [] unch [] triv 0
kt only 1.5e-3    ask [['3']] unch [] triv 1
kt only 2.5E7     ask [] unch [] triv 1
```
- `1e10` 和 `0b101101` 被切成英數詞,字串外只收 num,所以整個沒了。
- `unchecked` 也不報,因為單一斷言的測試不會被判成認不出。
- `1.5e-3` 被切成 1(算進小數字)和 3,題目問人「要用 3」,實際是 0.0015。
- `2.5E7` 變成 2 與一個沒了的 5E7,被算成 1 個「小數字」。

### F3 計劃裡讀不進去的部分沒有講,只有出處舉證表會講
severity: minor
blocking: no
引句:「if len(c) == 4 and c[0] in claims:」
依據: repro: 預期值表一列寫成 5 格、或條款欄寫成不存在的 S9、或同一份計劃有兩個 `## 預期值表`、或兩條都叫 `[S1]` 的條款,再跑 `lumos spec-origin`
```
5 col expected    條款 1 條:人說的 0/原本就這樣 0/AI 補的 1  (沒有任何一行提到那一列被略過)
table row clause S9 / `a|b` 5 格 → rows []
dup S1  → claims {S1: human},第二個 [S1] 裡的 99 沒查也沒提
兩個預期值表 → 只讀第一個
```
- 預期值表列的格數不是 4,或條款編號不在條款裡,這一列直接被略過,裡面的值不查。
- 條款編號重複時只看第一條。
- 第二個預期值表整個不看。
- 出處舉證表有「要剛好 3 格」的逐列說明,預期值表這邊沒有。
- 條款編號重複與表格式不對在規格閘會被別的檢查擋,但單獨跑 `spec-origin` 時是靜默的。

### F4 引句與測試文字沒做 NFC,分解形式的字會比對失敗
severity: minor
blocking: no
引句:「rows = [(no, [nfc(c.strip()) for c in _expected_split_cells(s)]) for no, s in tbl]」
依據: repro: 原話寫 NFD 的 `cafe` 加組合重音(macOS 貼上常見),舉證格寫 NFC 的 `café`
```
S1 AI 補的 — 引句不在 Q1 的原話裡
```
- 表格格子會 NFC,原話本文(`q["text"]`)與測試字串不會,內容相同的引句錨不到。
- 同一原因:測試字串的 NFC 字 `é` 對不上原話的 `e` 加組合符。
- 單獨的組合符(U+0301)還會被當成「符號」列成要問人的值。
- 中文平常不受影響,只有帶重音的字母或假名濁點會踩到。

### F5 原話的數字寫法 `1,000` 與「一百」認不得,會多問一題
severity: minor
blocking: no
引句:「_SO_TOK_RE = re.compile(」
依據: repro: 原話「滿 1,000 元打九折」與「每頁一百筆」,測試寫死 `assertEquals(1000, ...)` 與 `assertEquals(100, ...)`
```
thousand sep  ask [['1000']]
zh numerals 100  ask [['100']]
```
- `1,000` 被切成 1 和 000,「一百筆」的 100 不轉。
- 人明明說過卻被當成 AI 補的。這是多問,不是漏問。

### F6 人說「不要 +」之後,條款那一行仍標「人說的」
severity: minor
blocking: no
引句:「(src.add if q["answer"]["as_is"] else src.reject)(_so_answer_atoms(q))」
依據: repro: Q1 說「配料前面加「+」」,Q2 答 v-xxxx 另有說法「+」,內容「不要用符號 +,改成 ※」,條款 S1 引用 Q1
```
條款 1 條:人說的 1/原本就這樣 0/AI 補的 0
  S1 人說的 — Q1「配料前面加「+」」
動工前先問人這 1 題 … 「+」、「Egg」
```
- 「另有說法」只進全域出處(`_so_human_source`),拿來判測試值。
- 舉證判定用自己的新出處,不看 `deny`,所以 S1 照樣是「人說的」。
- 同一份輸出裡,測試的 `+` 被問、條款 S1 卻是人說的,互相矛盾。
- 引句有印出來,人看得到,但 spec-trace 與規格閘那一行的計數會偏。

### F7 `--quote` 的值以 `-` 開頭時,錯誤訊息沒講怎麼辦
severity: minor
blocking: no
引句:「p.add_argument("--quote", dest="sor_quote", metavar="原話", help="那個人的原話,逐字")」
依據: repro: `lumos spec-origin P_計劃 --answer <題號> --quote "-不要加號"`
```
rc=2  擋下:argument --quote: expected one argument
  看用法:
      lumos spec-origin --help
```
- 手冊與題目底下印的指令都是 `--quote "<原話>"` 這種寫法,開頭是 `-` 加非數字的原話就被 argparse 當成旗標。
- 沒提示改用 `--quote=-不要加號`。
- 用 `--quote=...` 可以成功寫入。`-5度也要能用` 這種數字開頭的可以過。

### F8 原話很長又有很多條舉證時,時間隨兩者相乘成長
severity: minor
blocking: no
引句:「for k, v, x, y in _so_tokens(text, spoken):」
依據: repro: 一筆 5000 行的原話加 100 條 `Q1「…」` 舉證,跑 `lumos spec-origin`
```
bigquote x100 claims rc 0 11.8s
```
- 每條舉證都對整段原話重新建位置表(`_so_find_span`)並整段重新切詞(`_so_span_atoms`)。
- 400 條加 20000 行原話約 90 秒仍沒跑完,我中途讓它在背景跑,後來放掉。
- 這段在 `_SO_BUDGET` 之外,規格閘會跟著慢。
- 一般計劃(幾十行原話)不受影響。

### 沒發現問題的項目
- 各種 git 情境:
  - 新檔沒提交、刪檔、改名、二進位檔、不是 UTF-8、檔名有空白、中文或引號,都有進 `unchecked` 或正常處理。
  - `--base` 給標籤可用;給樹、blob、空字串、不存在的值都回 2,訊息清楚。
  - 沒有主線印「起點算不出來」。
  - 沒有 git 的 vault 不崩。
- `--answer` 的各種輸入:
  - 空題號、空或標點原話、`--who` 為空或 AI 名、BOM 與 CRLF 的計劃都乾淨擋下並講原因。
  - 原話含 `[S9]`、`## 假標題`、圍欄時寫回正確,不會被當成條款。
- 同名測試(兩個類別、兩個 `Works`、重載)都各自列出。

## 固定席
這次沒有附固定席節點(鏡頭計算超時),所以沒有筆記要逐條回答。

最高等級:major(F1,不阻擋)。其餘七條都是 minor。

相關檔案:
- `/Users/enzo/orca/workspaces/lumos-toolchain/sauger/scripts/lumos`
- `/Users/enzo/orca/workspaces/lumos-toolchain/sauger/governance/review-reports/code-標明細節是誰說的/r1-pack-甲.patch`
