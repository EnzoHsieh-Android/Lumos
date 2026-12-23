severity: major
model: claude-sonnet-5-6
severity: major

### F1 新增第二支「指路的節存在嗎」檢查,沒有擴充既有那支,兩支對「節存在」的認定不同
severity: major
blocking: yes

引句:「def _skill_pointer_problems(skills_root):」

file: `scripts/test_lumos.py:12174`

- 既有的 `t_skill_reference_pointers_resolve` 原封不動,新的 `t_skill_attachment_pointers_resolve` 緊接著它另寫一套。
- 兩支都掃 `lumos-*/SKILL.md` 指向 `reference.md`、`templates.md`、`history.md` 的指路,範圍重疊,但規則不同:

| 項目 | 舊的 | 新的 |
|---|---|---|
| 什麼算一節 | 只認 `#` 標題 | 標題,或整段粗體開頭的句子 |
| 檔名與〈節〉之間 | 可以夾字 | 必須緊貼 |
| 括號正規化 | 只去反引號 | 反引號與全形括號都不計較 |
| 找不到目標檔 | 算錯 | 略過 |

- 後果:同一句指路可能一支紅、一支綠。接手的人要猜「指到粗體句算不算合格」,改規則時也要想該改哪一支。
- 建議:把既有那支擴成掃全部技能檔,只留一套認定規則。新 docstring 提到的兩個天花板,舊支的寬鬆比對可以一併處理。

### F2 章節清單寫死成常數,跟同一支測試檔裡「掃整個資料夾」的做法不同
severity: minor
blocking: no

引句:「_CL_CHAPTERS = ("tiers.md", "freeze.md", "dispatch.md", "intake.md", "fix.md", "record.md", "finish.md",」

file: `scripts/test_lumos.py:159`

- 鄰居做法是掃整個資料夾:`t_cs_choice_r1fix_skill_docs` 用 `glob("*.md")`,註解明寫「新增參考檔不用回來補名單」;`t_command_index_complete`(`scripts/test_lumos.py:11500` 附近)也是 `cmd_dir.glob("*.md")`。
- 寫死清單時,少一章會紅,但多一章不會。新增的章不在清單裡,`t_loop_skill_reference_no_stopped_flow` 這類「不准出現舊指令」的檢查就看不到它。
- 同一份 diff 裡還有兩種拆檔後的讀法:
  - C# 的測試用既有的 `_csperf_skill_text("security.md")` 指名讀那一支附檔,並另外斷言入口頁有指過去。
  - 代碼審的測試用 `_skill_doc_text`,傳入 `SKILL.md` 路徑卻回傳全部章節串起來的文字。
- 串接讀法有「不綁哪一章」的理由,結構可以接受。建議至少改成 glob 後排除 `SKILL.md`、`reference.md`、`history.md`。

### F3 目錄寫法多了一種單行粗體式
severity: minor
blocking: no

引句:「**目錄**:〈T1 端點授權〉、〈T2 資源擁有者(甲讀不到乙的資料)〉」

file: `skills/lumos-code-loop/reference.md:3`
file: `skills/csharp-idioms/analyzer-recipe.md:5`

- 改動前的技能檔只有兩種目錄:`## 目錄` 加清單(`reference.md`、`templates.md`、`history.md`),以及 `目錄:` 加清單(`analyzer-recipe.md`、`security-scans.md`)。
- 這次 `security.md`、`performance.md` 照第一種寫。
- `checks-catalog.md`、兩份 `test-templates.md`、`commands/03`、`commands/10`、`test-quality-standard.md` 用了改動前沒有的第三種:`**目錄**:〈…〉〈…〉` 擠成一行。
- 建議統一成 `## 目錄` 加清單。

### 三問逐答

**1. 分層與依賴方向:一致。**
- 新章節與附檔平放在技能資料夾,跟 `skills/lumos-design-loop/` 的 `reference.md`、`templates.md`,以及 `skills/csharp-idioms/analyzer-recipe.md` 同層。
- `skills/lumos-project-notes/commands/` 是子資料夾式,但平放在專案裡已有先例。
- 代碼審的 11 個新檔都由入口頁的兩張表直接連到(`skills/lumos-code-loop/SKILL.md` 的〈每一輪的八步〉與〈遇到這些情況,加讀一章〉)。
- C# 的附檔也都由 `skills/csharp-idioms/SKILL.md` 直接連到,`security-scans.md` 在第 30 行與資安各小節。
- 章與章之間、附檔與附檔之間有互指(例如 `security.md` 指到 `security-scans.md`),但沒有只能經第二層才找得到的檔。

**2. 命名與錯誤處理:大致一致。**
- 檔名用小寫加連字號;H1 後面標「(… 的一章/附檔/參考檔)」,跟 `analyzer-recipe.md:1` 同形。
- 「一章」用於八步,「附檔」用於條件讀的檔,分得清楚。
- 測試命名 `t_skill_*`、`_need_src` 守門、`read_text(encoding="utf-8")` 都跟鄰居一樣。
- 不一致的是目錄寫法(F3)。

**3. 第二種做法:有。**
- 指路檢查多了一套(F1,對照 `scripts/test_lumos.py:12174`)。
- 章節清單寫死與串接讀法(F2,對照 `scripts/test_lumos.py:161713` 的 `_csperf_skill_text`)。

**沒看完的部分:**
- 搬移的原文只抽看各檔開頭與標題,沒有逐段比對。
- patch 裡的圖譜筆記、驗證紀錄、`anchor-baseline.json` 沒有細看。
- 沒有跑任何測試。
- 沒建立臨時目錄,沒改 repo 任何檔。

不對齊共 3 條,其中 major 1 條。
