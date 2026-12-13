# csharp對帳不變量範本 r1 收貨紀錄

preflight-4: ran

## 前掃(派審查席之前,一席 sonnet 拿固定清單掃)

存在類與壞引用直接修真檔,不算 findings:
- 壞引用:「調研〈現況盤點〉」調研沒有這個標題 → 改成〈起因與現況缺口〉。
- 存在命中:範圍 3「沒設時印一行略過說明,比照 LUMOS_ARCH_DOTNET」——既有那支沒有略過說明的輸出。

語意類命中(修真檔,前→後):
1. 測試支數自相矛盾:摘要寫「加一支只在設了環境變數才實跑的測試」,範圍 3、4 列兩支,S1、S2 另綁 `t_cs_recon_triggers`(範圍沒定義),回退寫「兩支新測試」。
   前:摘要「測試總檔加一支只在設了環境變數才實跑的測試」;回退「兩支新測試」
   後:摘要「測試總檔加三支測試:兩題的觸發與證據限制一支;範本形狀一支;另一支只在設了環境變數才實跑」;範圍 1 補 `t_cs_recon_triggers` 那一項;回退「三支新測試」
2. 對既有程式的描述不對:範圍 3 寫「用 .NET 9(DOTNET_ROOT 指到 dotnet@9,同 LUMOS_ARCH_DOTNET 那支)」;實際 `_arch_tpl_cs_dotnet_test` 只用 `shutil.which("dotnet")`、不設 DOTNET_ROOT。實務隱患寫「前一份計劃踩過」在那份計劃找不到。
   前:「用 .NET 9(`DOTNET_ROOT` 指到 dotnet@9,同 `LUMOS_ARCH_DOTNET` 那支)」
   後:「跟 LUMOS_ARCH_DOTNET 那支一樣只用 PATH 上找到的 dotnet,不在測試裡指定版本;跑的人要讓 PATH 上是 .NET 9」;實務隱患改寫成「2026-12-14 模組邊界守衛實跑時遇到」、版本由跑的人的 PATH 決定
動到「核心裁定」節:沒有(兩處都在範圍與實務隱患的執行細節)。

前掃驗過屬實的宣稱(沒改):shape_only 不因行數門檻亮;test_evidence_only 寫側讀側共用 `_disp_test_only_err`、錯誤句含「這題要指到一支測試」;`_stack_norm_line` 先剝字串與註解、比對不分大小寫;只認 .cs 改動行;題數 79、cs=10、SOP cs=9;SKILL.md 692 行、上限 700;觸發字對預期值表 S1 每一列用真函式比對,結果與表相同。
