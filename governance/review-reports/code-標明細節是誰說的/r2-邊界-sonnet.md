severity: major

## 發現

### F1 規格閘那一行寫「0 題」,但測試檔根本沒查成
severity: major
blocking: no
引句:「n = len(rep["ask"]) + len(rep["rest"]) + len(rep["degraded"])」
依據: file: `scripts/lumos:20180`
- 輸入:一份有條款的計劃,分支改到的 Kotlin 測試檔括號配不平(或時間用完、或讀不到)。
- 走到的段落:`_so_gate_line` 只數 ask、rest、degraded,只把 `values_error` 接在後面。`rep["unchecked"]` 沒有被看。
- 結果:`spec-origin` 本體印「沒查 1 項」。規格閘那一行卻印「還沒有人確認的值 0 題」,讀起來像全部查過、都沒問題。規格閘是自動印的,AI 看到「0 題」就不會再去跑 `spec-origin`,所以沒查成的檔不會被發現。這正是「列不出來又沒講」。
- 同一種誤導還有:時間用完時 300×300 個測試,`spec-origin` 本體印「時間用完,還有 67500 處寫死的值沒查出處」,規格閘仍是「0 題」。
- 歸因:有證據的原有漏查(修前修後輸出一模一樣)
```
python3.14 scripts/lumos --vault <vault> spec-gate Projects/P_計劃 --no-run   (MenuTest.kt 是 assertEquals("+", line( 少一個右括號)
NEW: [spec-gate] 細節出處: 條款 人說的 0/原本就這樣 0/AI 補的 1;還沒有人確認的值 0 題(動工前先問:lumos spec-origin 'P_計劃';只提示不擋)
OLD: 同上
python3.14 scripts/lumos --vault <vault> spec-origin P_計劃
  沒查 1 項:
    app/src/test/java/MenuTest.kt — 剝掉字串與註解後大中小括號配不平
```

### F2 表格少了分隔列,第一列資料被無聲吃掉
severity: major
blocking: no
引句:「return rows[2:], (rows[0][1] if rows else None)」
依據: file: `scripts/lumos:19152`
- 輸入:〈出處舉證〉或〈預期值表〉有表頭,第二行直接是資料,沒有 `|---|` 分隔列。
- 走到的段落:`_so_table` 一律把第 1、2 列當表頭和分隔列丟掉,沒有像既有的預期值表檢查那樣驗證第二列是分隔列(既有檢查在 `scripts/lumos:15599` 附近)。
- 結果:
  - 〈出處舉證〉的第一條舉證不見。S1 被標成「還沒有合格的舉證」,原因講錯,`claim_problems` 是空的。
  - 〈預期值表〉缺分隔列時,S1 那一列從 `rows` 消失,它的預期值(`+`、`Egg`)完全沒被核對,也沒有任何提示。
  - 同樣是格數不對的表(3 格、5 格),這支指令會逐列講原因。
- 歸因:有證據的原有漏查(修前修後一樣)
```
S1、S2 都寫「人說的 | Q1「前面加 + 號」」,表頭下面沒有分隔列
NEW claims={'S1': 'ai', 'S2': 'human'} rows=[] problems=[]
OLD claims={'S1': 'ai', 'S2': 'human'} rows=[] problems=[]
同一份計劃補上 |---|---|---| 之後:S1、S2 都是 human

預期值表缺分隔列(S1 | 一份加蛋 | + Egg、S2 | 一份 | ※)
NEW claims={'S1': 'human', 'S2': 'ai'} rows=['ai'] problems=[]   (只剩 S2 那一列)
OLD 相同
```

### F3 放在 HTML 註解裡的原話,照樣算人說的原話
severity: minor
blocking: no
引句:「sec = _h2_section_lines(text, _SO_QUOTE_H2_RE)」
依據: file: `scripts/lumos:19005`
- 輸入:〈需求原話〉裡用 `<!-- … -->` 註解掉(或整節包在註解裡)的 `- [Q2]` 引用。
- 走到的段落:`_h2_section_lines` 只跳過圍欄,不跳過 HTML 註解。同樣的計劃把原話放進圍欄就會被正確略過。
- 結果:註解掉的 Q2 算數,條款引它就是「人說的」。另一個情形是註解裡的範例 Q1 加上真的 Q1,兩筆都成「編號重複」,原話歸零,所有條款變 AI 補的。兩種都有印出來,不是無聲的,但前一種是誤判成人說的。
- 同族的 `_plan_src_*` 已有處理 HTML 註解的寫法(`scripts/lumos:15876`),這裡沒用。
- 歸因:有證據的原有漏查
```
python3.14 scripts/lumos --vault <vault> spec-origin P_計劃   (Q2 在註解裡,舉證寫 S1 | 人說的 | Q2「配料前面加 + 號」)
NEW  S1 人說的 — Q2「配料前面加 + 號」   quotes=['Q1','Q2']
OLD  同上
```

### F4 前面是小數點的數字(如 .25)被當成整數 25
severity: minor
blocking: no
引句:「(?:\.[0-9][0-9_]*)?(?:[eE][+-]?[0-9]{1,3})?[lLfFdDmMuU]{0,2})」
依據: file: `scripts/lumos:18825`
- 輸入:C# 測試 `Assert.Equal(.25, Rate())`,原話「折扣 25」。
- 走到的段落:整數部分要求至少一位數字,`.25` 被切成 `25`。`-.5` 的負號也丟了。
- 結果:0.25 被當成人說過的 25,不列題;若人沒說過,問句會寫成「要用 25」。
- 另一個無聲掉值:指數超過 3 位的科學記號(`1e12345`)變成英數詞,不會進預期值,也沒有提示。這個值實務上很少見。
- 歸因:有證據的原有漏查
```
Assert.Equal(.25, Rate()) + 人說「折扣 25」 → NEW ask=[] unchecked=[]
OLD ask=[] unchecked=[]
```

### F5 HEAD 就是起點時,沒有任何一句「沒有改動」
severity: minor
blocking: no
引句:「rep = _so_report(env, rel, text)」
依據: file: `scripts/lumos:20179`
- 輸入:在主線上、測試已提交,`merge-base` 就是 HEAD(或 `origin/HEAD` 指到目前分支的淺複製)。
- 走到的段落:起點算得出來(等於 HEAD),差異是空的。`values_error` 與 `unchecked` 都是空。
- 結果:`spec-origin` 不列題、不報沒查;規格閘印「0 題」。測試裡寫死的 `+` 沒被看過,輸出卻像通過。只有工作目錄有未提交的改動時才查得到值。⚠ 這種用法算不算支援,計劃沒寫。
- 歸因:有證據的原有漏查(修前修後一樣)

## 三問

①原本的問題修好了嗎:大致修好。我自己造輸入跑了這些:
- 2 萬支測試、30000 個未追蹤的 `.kt`、長達 100 萬字的原話行、逗號千分位鏈、深 3000 層的括號與大括號、300 檔×300 測試。
- 都不丟例外,記憶體約 460 到 570 MB,耗時 2 到 7 秒。
- 唯一超過 15 秒的是 300×300 的情形,18 秒完成,逾時有逐檔列「時間用完」。
- 另外用隨機字串對 tokens、prose、basis、unescape、expr、`_so_file_tests` 模糊測試,共約 100 萬次,0 次例外。

②修補處的正常、錯誤與相鄰路徑:
- 修補差異裡的改動我在新舊兩版各跑了一次,結果只有變好。
  - 表外多餘的表格列、條款重複定義現在會被列出。
  - 原話之間夾空行現在算數。
  - NFD 組合字現在對得上。
  - `expect(..).toBe` 與自訂 `checkXxx` 現在列成「像斷言但認不得」。
  - 負數現在認得出。
  - 兩個代理字的表情符號現在合成一個字。
- `--answer` 的各種怪輸入都有擋下或安全寫入,沒有壞掉計劃。
  - 空引句與只有標點被擋。
  - 引句裡有 `[S1]`、`- [S9]` 偷渡條款被擋。
  - 引句含圍欄、`## 標題`、`<!--` 寫成 `>` 引用行,不破壞結構。
  - 來源太長或像 AI 被擋。
  - CRLF 或 BOM 的計劃被擋並講原因。
  - 同名筆記有警告並取第一個。
- 沒有發現修補造成的回歸。

③新發現在修前與修後各是什麼結果:F1、F2、F3、F4、F5 都是修前修後輸出相同,歸因皆為有證據的原有漏查。

## 固定席

- lumos-cli-read(search 排除 superseded)、guard-kill、bound-tests-gate、測試假綠形態、design-loop 處置閘、lumos-cli-lifecycle(re-inject):這份改動沒有動到它們的路徑,我沒讀到影響。
- pitfalls-code-loop、loop-convergence-recording:改動沒碰這兩條路。

最高等級:major(F1、F2,皆非阻擋)。
