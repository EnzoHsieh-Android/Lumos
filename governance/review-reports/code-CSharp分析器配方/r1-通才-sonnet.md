severity: major

## a1 技能檔 R3、R4、R5 的機檢欄仍列 MA0134、MA0022、MA0040、MA0079/80,新配方「整包先關」後這些規則不會報
severity: major
blocking: 是
引句:「機檢：CA2016／MA0040 抓「方法內有 token 沒轉發」；**「簽名根本沒收 token」抓不到**——靠本條＋審查。`await foreach` 配 `.WithCancellation(ct)`（MA0079/80）。」
file: `skills/csharp-idioms/SKILL.md:70`(同一類:`SKILL.md:53` 的 MA0134、`SKILL.md:57` 的 MA0022;`SKILL.md:42` 的 VSTHRD103 現在是 suggestion)
具體失敗場景:按配方接好專案後,審查者讀 R5 以為 `await foreach` 沒帶 `WithCancellation` 有 MA0079 擋著,就不再人工看這一點。實際上 `<MeziantouAnalysisMode>None</MeziantouAnalysisMode>` 把它關掉了。
計劃自己承認這是缺口,寫在〈起草者自定〉第 3 項:「沒有實測」。我在這次補實測。
重現:
- 把配方的 `.csproj`、`Directory.Build.props`、`BannedSymbols.txt`、`.editorconfig` 四支檔照抄,建一個 net9.0 專案,內容是 `await foreach (var i in s){}`(手上有 `ct`)、`Task.Delay(1)` 沒轉發 `ct`、`Task<string?> C(){return null!;}`。
- 建置只報 CA2016、VSTHRD114、CS4014、CS1998,沒有 MA0079、MA0040、MA0022。
- 在 `.editorconfig` 補 `dotnet_diagnostic.MA0040/MA0079/MA0022.severity = warning` 後,三條才出現。
- 另外 `SKILL.md:16` 寫「見文末接線表」,文末沒有表。

## a2 「接完自己驗一次」的判讀只列兩種情況,漏了兩種常見失誤,其中一種會被誤判成 Meziantou 沒載入
severity: minor
blocking: 否
引句:「只看到 `RS0030` 代表 Meziantou 沒有載入(見〈為什麼這樣配〉的版本那一條);兩條都沒有代表套件沒套到這個專案。」
file: `skills/csharp-idioms/analyzer-recipe.md:99`
具體失敗場景:
- `.editorconfig` 漏了 `[*.cs]` 標頭(漏貼那一行)。實測只剩 RS0030,因為 RS0030 預設就是 warning,MA0245 預設不報、要靠 `.editorconfig` 才開。照文件會去換 Meziantou 版本,而真正的問題沒動。
- `BannedSymbols.txt` 沒被 `AdditionalFiles` 接上。實測只剩 MA0245。文件沒講這種情況。

## a3 三支新測試沒守 `AdditionalFiles` 接線,也沒守 `.editorconfig` 的 `[*.cs]` 標頭
severity: major
blocking: 是
引句:「<AdditionalFiles Include="$(MSBuildThisFileDirectory)BannedSymbols.txt" />」
file: `scripts/test_lumos.py`(新增的 `_csar_package_problems` 與 `_csar_severity_problems`)
具體失敗場景:
- 這兩個改壞,43 條斷言全綠。
- 拿掉 `AdditionalFiles` 後,時鐘禁用(RS0030)在消費專案裡就不會報。
- 拿掉 `[*.cs]` 後,19 條 warning 與 5 條降級的規則全被忽略,連 MA0245 都不報。
- 兩者是 S3 禁用清單與 S2 嚴重度條款要保護的行為,卻不在任何一條斷言裡。
重現:在副本 `analyzer-recipe.md` 刪掉所有 `<AdditionalFiles ... />` 行,或刪掉 ini 區塊的 `[*.cs]` 行,跑 `-k csharp_idioms_analyzer_recipe`,結果 43 passed, 0 failed。
同類的洞:
- 在 ini 區塊加 `dotnet_analyzer_diagnostic.severity = error`,測試照綠。`_csar_severity_lines` 只比對 `dotnet_diagnostic.` 開頭。
- 在 props 加 `<TreatWarningsAsErrors>true</TreatWarningsAsErrors>`,測試照綠。這兩個都破壞「等級一律 warning、不設 error」的規則,而這條在 S2 說得很死。
- 拿掉 `PrivateAssets="all"` 後,套件那一組的檢查本身(S1 的 0 個問題)仍通過。

## a4 〈為什麼這樣配〉的「單次差距從 0 到 8 秒」跟卷證對不上
severity: minor
blocking: 否
引句:「單次差距從 0 到 8 秒都有,秒數只當量級看。」
file: `governance/review-reports/CSharp分析器配方/evidence/out/42-timing-interleaved.txt:1`
具體失敗場景:
- 這個檔裡 SDK 10 第一輪是 base0 21.8 秒、recipe 31.2 秒,差 9.4 秒,超過上限 8。
- 全檔十二筆沒有差距為 0 的組合,最小差距約 4.3 秒。
- 同一句也出現在 `Verification/2026-12-09_CSharp分析器配方實跑.md` 的〈三、秒數與新增告警閘〉。

## a5 SKILL.md 的「尚未逐條核對」與新配方的「實跑過」並存,而且回頭日期已過期
severity: minor
blocking: 否
引句:「本文件的規則名、「預設開／關」、版本門檻與規則條數是網搜與官方文件整理，**尚未用本機工具逐條核對**」
file: `skills/csharp-idioms/SKILL.md:25`
具體失敗場景:
- 同一支檔的〈機檢接線〉(`SKILL.md:106`)現在寫「2026-12-08 在兩種專案形狀、.NET SDK 9 與 10 實跑過」。
- 該注記的 `REVISIT:2026-10-25` 今天(2026-12-09)已過期。
- 這次改動已核對配方點名的 24 條,沒更新該注記,也沒說明 R1 到 R12 其餘規則仍未核對。

## 其他檢查結果(無發現)
- 配方檔案片段:我把文件裡的四個圍欄用程式原樣抽出,建 net9.0 專案,中央套件管理與否各一份,用 SDK 9.0.117 實際還原與建置。
  - XML 合法,條件式有效。
  - 探針行同時報 RS0030 與 MA0245,0 錯。
  - 文件圍欄與 `evidence/recipe/` 副本的規則行逐行一致,19 條 warning 與 5 條降級沒有打錯或重複。
- 數字比對:下列都對得上 `evidence/out/`。
  - 45 條增量(50 減 5)、302、626、145、103、28/68。
  - 25 個錯中 23 個為配方規則。
  - 秒數中位數與新增告警閘的 5 條。
- 八篇 Issue 與計劃、驗證筆記:`[[連結]]` 全部指到存在的節點(唯一未命中的是說明文字裡的「[[連結]]」字樣),引用的符號都在 `scripts/lumos`,`issues-out/` 的檔案存在。
  - 空 repo 跑 `lumos lint-check`,零輸出、結束碼 0,與 Issue 一致。
  - 計劃範圍 1 寫「七列」、驗收條款 S2 寫「六列」,是同一張表的不同口徑,測試也只守六列,未列為發現。
- 被改的兩支既有測試:T1 逐字比對的新卷證與舊卷證只差 `using Xunit;` 一行。連結檢查改成掃整個資料夾,對照原本寫死四支檔名只變嚴。

清理:臨時目錄 `/tmp/lumos-seat-work/code-CSharp分析器配方/通才-sonnet` 與我跑測試留下的暫存現場都已刪掉。
