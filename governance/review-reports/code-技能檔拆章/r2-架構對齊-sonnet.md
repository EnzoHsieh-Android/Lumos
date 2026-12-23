severity: major
model: claude-sonnet-5-6

### F1 章節清單改成掃資料夾後,順序變成字母序,資安席那支測試的第二條斷言失效
severity: major
blocking: yes
引句:「_CL_CHAPTERS = tuple(sorted(p.name for p in (Path(GRAPHCTL).resolve().parent.parent / "skills" / "lumos-code-loop").glob("*.md")」
依據:
- file: `scripts/test_lumos.py:80702` 用 `split("2. **派審查員**")[-1].split("\n3. ",1)[0]` 切出「步驟 2」那一段。
- 步驟 2 在 `dispatch.md`,下一個 `\n3. ` 在 `intake.md`。舊清單裡 dispatch 後面緊接 intake,所以切得準。
- 字母序是 dispatch → finish → fix → freeze → intake,切出的段落把 finish、fix、freeze 三章也包了進來,而 `finish.md` 裡也有「問閘」兩字。
- 實跑(在臨時目錄的複本):把 `dispatch.md` 步驟 2 之後的「問閘」全部改成「X閘」,再跑 `-k t_skill_code_loop_mentions_security_seat`:
  - 現行寫法:`2 passed, 0 failed`,沒抓到。
  - 只把 `_CL_CHAPTERS` 換回舊順序:`✗ FAILED t_skill_code_loop_mentions_security_seat(1 條斷言)`,`1 passed, 1 failed`。
- 這是本次修補造成的。建議保留掃資料夾,但照入口頁表格的連結順序排;或讓這支測試只在 `dispatch.md` 裡切段。

### F2 兩支合成一支後,入口頁的指路有幾種原本抓得到、現在抓不到
severity: minor
blocking: no
引句:「for skill, name, chain in _re.findall(r"(?:`([\w-]+)` 的 )?(?:`|\]\()((?:[\w./-]+/)?[\w-]+\.md)(?:`\]\([^)]*\)|`|\))[^〈|`\n。；;（(]*((?:〈[^〉]+〉)+)", ln):」
依據:
- file: `scripts/test_lumos.py:12192`。舊的入口頁正則中間只排除 `〈`、`|`、反引號、換行。
- 實跑:`` `reference.md`（長版）〈沒有〉 ``、`` `reference.md`(長版)〈沒有〉 ``、`` `reference.md`。見〈沒有〉 ``、`` `reference.md`;見〈沒有〉 `` 都回 `[]`。舊正則這四種都會抓。
- file: `scripts/test_lumos.py:12199`。舊檢查只認 `#` 標題,現在整段粗體開頭也算。`` `reference.md`〈粗體舊節〉 `` 回 `[]`,所以入口頁指的標題被刪、別處剛好有同字粗體時不會紅。
- 目前真實檔案沒有受害:五份入口頁逐行比對,新舊抓到的指路數相同。
- docstring 的「天花板」只寫了沒加反引號的檔名,沒寫這兩點。

### F3 新加的「連結到的檔不存在」在子資料夾會漏報
severity: minor
blocking: no
引句:「bad += [f"{at}{x}(沒有這支檔)" for x in _re.findall(r"\]\(((?:[\w-]+/)*[\w-]+\.md)\)", ln) if find(p, x) is None]」
依據:
- file: `scripts/test_lumos.py:12184-12191`。`find` 找不到時會退回技能根與 `skills/`,但 Markdown 連結只相對於自己那個資料夾。
- 實跑:`x/commands/a.md` 寫 `[r](reference.md)`,檔只在 `x/`,回 `[]`,實際是壞連結。
- `](../x/nothing.md)` 與 `](nothing.md#x)` 也回 `[]`,正則不比對這兩種。
- 目前真實檔案沒有壞的相對連結,只有外部網址對不到本機檔。

### F4 連結檢查沒剝掉程式碼圍欄,跟鄰居做法不同
severity: minor
blocking: no
引句:「for no, ln in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):」
依據:
- file: `scripts/test_lumos.py:188628` 的鄰居檢查用工具既有的 `_strip_fences_text` 剝圍欄,並註明不自己另寫。新檢查逐行掃原文。
- 實跑:圍欄裡的 `[範例](foo.md)` 回 `['x/SKILL.md:2 → foo.md(沒有這支檔)']`,是誤報。目前真實檔案沒有踩到。

## 逐問答案

**1. 分層、命名、讀檔方式**
- 大致一致。`_CL_CHAPTERS` 用 `GRAPHCTL` 定位,跟 `_need_src` 相同(`scripts/test_lumos.py:152`、`:159`)。
- `sorted(glob("*.md"))` 掃資料夾,跟 `:188624` 的 C# 連結檢查同一做法。
- 指路檢查現在只剩一套,合併後的測試沿用舊名,驗證筆記的引用也跟著改了。
- 不一致的只有圍欄處理(F4)。

**2. 合成一支後有沒有抓不到的**
- 照常報錯:直接指不存在的節、檔名與節名夾字(`` `reference.md` 裡的〈沒有〉 ``)、表格同一格裡的指路、`y 的` 沒加反引號。
- 抓不到:檔名後接全形或半形括號、句號、分號,以及只剩粗體同名(F2)。
- 表格跨格(`` | `reference.md` | 〈沒有〉 | ``)抓不到,舊正則本來也排除 `|`。

**3. 少一章、多一章**
- 少一章:我把 11 章逐一刪掉實跑,每一章 `_skill_pointer_problems` 都點名了目錄頁的連結。註解的宣稱成立(`scripts/test_lumos.py:158`)。
- 少一章時,讀全文的測試不會再因讀不到檔而紅,只有內容斷言剛好用到那章才紅。
- 多一章:自動併入全文與停用流程檢查(`:81303`)。目錄頁沒連到它也不會有人報;舊清單寫法同樣不報,所以不列發現。
- 多一章的排序位置會影響切段型斷言,見 F1。

**4. 目錄清單跟實際標題**
- 本次改的六支(C# 型錄、C# 測試範本、Kotlin 測試範本、`03-寫回圖譜.md`、`10-資安護欄.md`、`test-quality-standard.md`),清單項與 `## ` 標題雙向對得上,沒有缺漏。
- 對照檔 `analyzer-recipe.md` 有一節 `## 審查常挑的三類(對照 lumos 審查帳)` 沒列進目錄,不在本次改動內。
- `security-scans.md` 列的是 `###` 層的四段,對得上。

我在原 repo 只跑過 `-k t_skill_reference_pointers`(2 passed),改壞的實驗都在複本做,臨時目錄與那次紅燈留下的 `gctl-run-*` 已刪,沒跑全套。

共 4 條,其中 major 1 條。
