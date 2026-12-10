severity: major

## 1. 分層與依賴方向:對齊

這份設計只改文件、範本、型錄和讀原文的測試,沒有新函式,也沒有跨層直呼。
- 新的四節掛在既有的 `## 檢查閘接法` 底下,接在〈資安分析器配方〉之後。這跟主線把配方放在這一節的做法一樣。file: `skills/csharp-idioms/SKILL.md:143`、`skills/csharp-idioms/SKILL.md:193`、`skills/csharp-idioms/SKILL.md:298`、`skills/csharp-idioms/SKILL.md:354`、`skills/csharp-idioms/SKILL.md:420`。
- 資安護欄登記沒有另立一套。技能檔只寫 C# 的填法,通則指回手冊。file: `skills/csharp-idioms/SKILL.md:300`;對照 `skills/lumos-project-notes/commands/10-資安護欄.md:94`。
- 讀原文測試這一輪把輔助函式收成一套。`_csperf_skill_text`、`_csperf_skill_section(heading, text)`、`_csperf_fences` 三個共用。`_cssecdoc_section`、`_cssecdoc_fences`、`_cssecdoc_skill` 三個被刪掉。`_csperf_skill_section` 底下仍走既有的 `_cssec_md_section`。這是修補把第二套輔助併回去,不是新增。file: `scripts/test_lumos.py:146707`、`scripts/test_lumos.py:146711`、`scripts/test_lumos.py:146717`、`scripts/test_lumos.py:145067`。
- 新增的 `t_csharp_idioms_security_seat_lens_wired` 用既有的 `_need_src` 守門,再用上述共用輔助。它沒有另立輔助。file: `scripts/test_lumos.py:147468`。

## 2. 命名與錯誤處理:基本對齊,一條 minor 在第 4 問

- 「沒掃」「沒檢查」「沒看」「污點分析沒跑」這幾種講法,沿用既有的「沒檢查到」語彙,沒有新增狀態欄位。file: `skills/csharp-idioms/SKILL.md:300`。
- 資安席派工範本那一行,C# 的寫法是「csharp-idioms 的〈個資與外洩〉(…)與〈審查鏡頭〉的個資三問」,放在同一行的分號串裡,結尾仍是「其他棧沒有就寫「無」」。結構跟其他棧一致。差別只有 C# 點的是節名,其他棧點的是 R 編號,因為這幾節沒有 R 編號,不算第二種做法。file: `skills/lumos-design-loop/templates.md:452`。
- 「逐專案逐工具由使用者核可、AI 不自行安裝」沒有另立核可流程。技能檔重述手冊的規定,再指回手冊。file: `skills/csharp-idioms/SKILL.md:300`、`skills/csharp-idioms/SKILL.md:428`;對照 `skills/lumos-project-notes/commands/10-資安護欄.md:94`。
- CodeQL 多了「決策紀錄寫明依據」這一步,手冊沒有。它是授權專屬的,講得出理由,不列。

## 3. 第二種做法:一條 major,標 ⚠

**技能檔本體膨脹,把長教學塞進本體。**
- 主線 `SKILL.md` 475 行,落地後 926 行。新增約 450 行全在本體,包含六組 csharp 與 xml 圍欄、三段「實測過的專案形狀」。file: `skills/csharp-idioms/SKILL.md:265`、`skills/csharp-idioms/SKILL.md:352`、`skills/csharp-idioms/SKILL.md:418`、`skills/csharp-idioms/SKILL.md:673`。
- 其他棧的本體都在 126 到 250 行。kotlin 把長東西放在參考檔 `test-templates.md` 和 `checks-catalog.md`,本體不放。file: `skills/kotlin-idioms/SKILL.md`、`skills/python-idioms/SKILL.md:215`。python 對 pip-audit 只用接線表的一列。
- 不確定的地方:C# 主線已經把〈效能證據怎麼留〉約 130 行含程式碼放進本體,所以 C# 內部有先例。file: `skills/csharp-idioms/SKILL.md:252`(主線版,`git show 1de82654f:skills/csharp-idioms/SKILL.md`)。我判這次是量級上的第二種做法,不是同一種做法。第三方工具的教學放哪裡,專案沒有既有定規,交編排者裁。
- 另外,kotlin、java、node 的技能檔都沒有教第三方掃描工具(OSV、gitleaks、CodeQL)。C# 是第一個,沒有同棧對照可比。

severity: major
blocking: 是
引句:「回應不多給欄位、請求不直接綁實體、記錄檔遮罩各一段壞例好例與實測句」

## 4. 落點合不合理:對齊,一條 minor

- `Systems/csharp規則包` 已管 40 支檔,責任範圍已寫進〈套件弱點稽核〉到〈個資與外洩〉和 T2,`test-templates.md` 與 `SKILL.md` 都在 about_code。把新內容寫進既有那篇是對的,不需要另開。file: `docs/lumos-toolchain-knowledge/Systems/csharp規則包.md:6`、`docs/lumos-toolchain-knowledge/Systems/csharp規則包.md:47`。
- `Systems/每輪修補差異派工` 管 `skills/lumos-design-loop/templates.md`,那一行的修改也落對了。file: `docs/lumos-toolchain-knowledge/Systems/每輪修補差異派工.md:11`。
- 不對齊(minor):計劃改了 `Systems/linter精選目錄` 的兩句,正文也寫了「當場改掉」,但 frontmatter 的 `lands_in` 只有上面兩篇。這份計劃的 `lands_in` 少列一篇。file: `docs/lumos-toolchain-knowledge/Projects/CSharp資安第三方掃描_計劃.md:98`。

severity: minor
blocking: 否
引句:「[[Systems/linter精選目錄]] 兩句過期說法當場改掉(原本排成回頭條件)」

## 彙整

⚠ 交編排者:第 3 問的技能檔本體膨脹。C# 內部有效能那節的先例,其他棧與 kotlin 的參考檔做法則不同。專案對「第三方工具教學放本體還是參考檔」沒有明文規定,我標 major 是依錨點的保守判法,請編排者裁。

不對齊共 2 條,其中 major 1 條
