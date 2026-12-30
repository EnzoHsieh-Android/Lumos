severity: major

## F1 手冊的來源欄範例照抄進計劃,工具說那一列寫錯
severity: major
blocking: 是
依據: repro: `cd /Users/enzo/orca/workspaces/lumos-toolchain/who-decided && PYTHONDONTWRITEBYTECODE=1 python3.14 -c 'import runpy;m=runpy.run_path("scripts/lumos",run_name="x");print(m["_es_cell_kind"]("AI 定:沒選「兩個都收」,會超賣",[],None,{}))'`
```
{'kind': 'bad', 'why': ['看不懂:AI 定 要寫沒選什麼(至少 2 個字)與理由(至少 4 個字):AI 定:沒選「…」,理由'], 'basis': []}
```
引句:「名額用完時同時來兩個人 | 後到的顯示額滿 | AI 定:沒選」

- **輸入**:把〈動工前〉那段範例原樣貼進臨時專案的計劃,跑 `spec-origin`。那一列印 `✗ … S2:看不懂`。
- **走到哪**:`scripts/lumos:23309` 要求理由至少 4 個實字,範例的理由「會超賣」只有 3 個字。
- **錯在哪**:這是手冊唯一的 `AI 定` 範例。照抄它的寫法會被點名,那一列也不會進「AI 先定的」清單。
- **位置**:file: `skills/lumos-project-notes/commands/05-設計審查迴圈.md:58`
- **最小修法**:理由改成「否則會超賣」(改完實跑通過)。再加一支測試,把手冊範例表的每一格餵給 `_es_cell_kind`。
- **另一件小事**:範例原話日期寫 2026-12-30,今天(12-28)貼進去會報「不是真的日期或晚於今天」。過了生效日就沒事,不必單獨修。

## F2 先問五題的順序與沒答題的說法,多處文件還是舊的
severity: minor
blocking: 否
依據: file: `scripts/lumos:23474`
引句:「the first five that AI wrote are asked first, and values」

- **實際順序**:碰到改不回來的 `AI 定` 列 → `待問` 列 → AI 列的決定 → 其他 `AI 定` 列 → 測試寫死的值。臨時專案實跑也是 `t-` 列排在前面。
- **還在講舊順序的地方**(都只講 AI 列的決定加寫死的值):
  - `README.en.md:315`
  - `skills/lumos-project-notes/commands/05-設計審查迴圈.md` 的〈沒講定的決定〉開頭與第 4 步
  - `skills/lumos-design-loop/SKILL.md:15`
  - `spec-origin --help` 的說明段
- **沒答的題**:`05-設計審查迴圈.md:127` 和 `skills/lumos-code-loop/tiers.md:10` 仍寫「動工前問過」「只認第一批五題」。新計劃工具印的是「動工前列過」,而且實際先問的五題可能大半是表格列,跟工具拿來推定的「決定前五題」不是同一批。
- **中文 README**:`README.md:202` 這次改了內文,「詳見 計劃筆記」仍連到被取代的 `標明細節是誰說的_計劃`。
- **最小修法**:各處補一句新順序,「問過」改成「列過」,README 連結換成新計劃。

## F3 `--as-is` 的說明對 `t-` 題是錯的
severity: minor
blocking: 否
依據: file: `scripts/lumos:122404`
引句:「的回答自己走一條路:現有讀原話的那一支」

- **說明寫的**:「那個人說照這樣:這一題的值之後算人說的」。
- **實際**:`t-` 的回答不進 `_so_quotes`,值不算人說過。這是計劃刻意的設計。
- **具體情境**:工具自己在 `AI 定` 列下面提示「照這樣就加 --as-is」。使用者看 `--help` 會以為那個值之後不再問,但測試裡同一個值照樣出題。
- **最小修法**:說明補一句「`t-` 題除外:只記下回了什麼,值照舊要問」。

## F4 計劃寫要改的兩處沒有改
severity: minor
blocking: 否
依據: file: `docs/lumos-toolchain-knowledge/Projects/預期結果寫是誰定的_計劃.md:11`
引句:「手冊要改的:`skills/lumos-project-notes/commands/05-設計審查迴圈.md`」

- **`Systems/lumos-cli-write`**:列在 `lands_in`,這個提交沒有動它。它記著骨架自帶〈需求原話〉的 WHY,對新增的〈預期值表〉〈留給實作〉〈不做〉三節完全沒寫,`updated` 停在 12-27。三個月後查「骨架為什麼多這三節」查不到。
- **`commands/06-代碼審與推送.md`**:在計劃的「手冊要改的」清單裡,提交裡沒有這支檔。那份的推送被擋情境也沒提「全是零條款的新計劃會擋」(`choice-points.md` 與 `tiers.md` 有寫)。
- **最小修法**:`lumos-cli-write` 補一行 WHY;06 補一句,或把它從計劃清單拿掉。

## F5 家筆記還有一行叫人看〈出處舉證〉
severity: minor
blocking: 否
依據: file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:161`
引句:「刪〈出處舉證〉的表頭、對象、誰說的三欄的讀法」

- **那一行寫的**:AI 草擬的依據分類中,「〈需求原話〉要落在〈出處舉證〉認的人說的那一筆」。它沒有標作廢。
- **實際**:`_choice_draft_origin`(file: `scripts/lumos:111265`)只看算數的原話,那張表已經沒人讀。
- **最小修法**:改成「落在某一筆算數的原話裡」。

## 走手冊流程的結果
除了 F1,`spec-origin`、`--answer`、`--asked`、`--decisions rows`、`--record`、`--reply`、`spec-gate`、`spec-trace` 照手冊做都走得通。點名、回應、「還沒回應 0 列」都跟手冊寫的一致。

全庫搜尋 `skills/`、README、指令參考與主程式說明文字,沒有還在叫人寫〈出處舉證〉〈AI 提案〉或「同意 P1」的地方。`05-設計審查迴圈.md:77` 是明講不再讀,屬正確。

計劃的 S1–S18 所綁測試名都存在。我沒有跑那些測試。

## 固定席筆記
`/private/tmp/who-decided-lens.txt`,我的範圍是文件包:

- **`lumos-cli-read`、`guard-kill`、`lumos-cli-lifecycle`**(搜尋排除、殺傷力回傳碼、重注入保留):不影響。文件改動沒有碰這些指令的說明或行為。
- **`design-loop`**(處置閘第五步的條款綁定):不影響。這份包改的審查迴圈手冊只動〈動工前〉與指令表,沒改第五步的說法。
- **`bound-tests-gate`、`測試假綠形態`**:文件部分不影響;程式與測試的改動不在我這包,沒有查。
- **`pitfalls-code-loop`、`測試執行器`,以及只列名的節點**:沒有逐篇讀,無法替它們下結論。
- **殘留問答**:沒有新增。提交的檔案清單沒有 `residual-index.json`,這次新增的治理帳檔裡也搜不到 `residual-ask`。

臨時目錄 `整合-sonnet` 已刪,repo 沒有改任何檔。

總結:最嚴重等級 major,blocking 共 1 條(F1)。
