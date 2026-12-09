severity: minor

整體沒有會讓人照做出錯的問題。配方的片段我用 SDK 9.0.117 實際建置過,四個套件版本也已查證。以下四條是文件精度與內部不一致,沒有一條會讓照抄的人做出錯的事。

**實跑與查證結果(依鏡頭①②④)**
- 沒用中央套件管理的 `Directory.Build.props`、`BannedSymbols.txt`、`.editorconfig` 三個片段,從 `analyzer-recipe.md` 直接抽出來建置:探針那一行同時報出 `RS0030` 與 `MA0245`,0 錯。
- 用中央套件管理的兩個片段(`Directory.Build.props` 加 `Directory.Packages.props`)也一樣建置通過,只報那兩條。
- 判讀表三種情況我都重現了,結果跟文件一致:
  - 漏掉 `[*.cs]` 標頭:只剩 `RS0030`。
  - 禁用清單檔不在:建置失敗。
  - 拿掉 `AdditionalFiles` 那一行:只剩 `MA0245`。
- 查了 NuGet 官方索引:BannedApiAnalyzers 5.6.0、VS Threading Analyzers 18.12.1、AsyncFixer 2.1.0 仍是最新穩定版。Meziantou 最新已是 3.0.346,配方刻意釘 3.0.323,文件沒說謊。
- 逐句對 `evidence/out/` 的數字:25 個錯裡 23 個是配方規則、MA0004 145 條、MA0032 28 加 68 條、秒數差 4.3 到 9.4,都對得上。
- 四支新測試各挑改壞,15 種改法 14 種紅:
  - 套件版本、`[*.cs]` 標頭、降級規則、重複一行、規則代號打錯、硬規則、`WarningsNotAsErrors` 說明、`VSTHRD111` 等級、`P:` 改 `M:`、`Meziantou` 整包先關、`AdditionalFiles` 路徑、條件反轉、`NU1105` 理由句,都紅。
  - 唯一綠的是 R5 那行拿掉 `MA0040` 的「配方沒點名」(見 a4)。
- 被改的兩支既有測試沒有變鬆。T1 逐字比對改比新卷證,強度相同;資料夾連結檢查改成掃全資料夾,另加至少五支說明檔的下限。
- 新增筆記裡所有 `[[連結]]` 與路徑都存在,沒有懸空。

## a1 SKILL.md 把「配方 19 條都實跑核對過」寫成肯定句
severity: minor
blocking: 否
引句:「〈機檢接線〉配方點名的規則（19 條設成 warning、5 條降掉）已於 2026-12-08 用 .NET SDK 9.0.117 與 10.0.302 實跑核對」
file: `skills/csharp-idioms/SKILL.md:21`,對照 `skills/csharp-idioms/SKILL.md:53`、`docs/lumos-toolchain-knowledge/Verification/2026-12-09_CSharp分析器配方實跑.md`〈沒驗到的〉
具體場景:
- 同一份驗證筆記和 `analyzer-recipe.md` 自己承認 `CA1849`、`CA1851`、`CA2012`、`VSTHRD110`、`AsyncFixer02` 五條沒有專門壞例,`AsyncFixer04` 對自己的壞例也沒報。
- 驗證筆記〈六〉還寫「少了 await 那一處是 CS4014 報的,VSTHRD110 沒報」。但 SKILL.md R3 寫「VSTHRD110 抓「忘了 await」」,是肯定句。
- 讀者會以為 19 條都驗過、`VSTHRD110` 驗過抓得到忘了 await。
- 測試檔 `_CSAR_WARNING_RULES` 附近的註解與 S2 docstring 也寫「實跑過的 19 條」。

## a2 參考檔引用讀者看不到的「前一版」
severity: minor
blocking: 否
引句:「前一版只列兩種,漏掉的兩種會指錯方向」
file: `skills/csharp-idioms/analyzer-recipe.md:112`
具體場景:這句是過程紀錄,技能檔讀者從沒見過「前一版」,屬未定義的指涉。專案 CLAUDE.md 也要求過程紀錄留在 git 與卷證。刪掉這個括號不影響判讀表。

## a3 計劃的條款句和實際表格列數不一致
severity: minor
blocking: 否
引句:「〈降掉哪些〉表 應 六列都在。」
file: `docs/lumos-toolchain-knowledge/Projects/CSharp分析器配方_計劃.md`(S2 條款,被審 patch 約第 515 行附近);對照 `skills/csharp-idioms/analyzer-recipe.md` 〈降掉哪些〉表共 7 列,測試 `_csar_severity_problems` 斷言 7 列。
具體場景:測試 docstring 自己說明「條款寫的六列是六個點名代號各一列;第七列是 Meziantou 其餘」,但條款原文沒改。下一個只讀條款的人會以為表只有六列,把第七列當多餘刪掉,測試會紅。

## a4 規則提及測試只按「行」守標記,一個標記可以遮住同行其他代號
severity: minor
blocking: 否
引句:「`await foreach` 配 `.WithCancellation(ct)`（MA0079/80，配方沒點名；這一行三條都不會報」
file: `scripts/test_lumos.py:149352`(`t_csharp_idioms_analyzer_recipe_body_rule_mentions`)與 `_csar_body_rule_mention_problems`
具體場景:
- SKILL.md R5 的機檢欄同一行有 `MA0040` 與 `MA0079/80` 兩個「配方沒點名」標記。
- 我把 `（MA0040 報同一件事，配方沒點名）` 的標記刪掉,76 項斷言全綠,因為判斷是整行含「配方沒點名」就放行。
- 改壞後這行還有另一個標記,文字沒變錯得離譜,所以只算覆蓋不夠細。

臨時目錄與測試現場都已用字面路徑刪除,被審工作目錄沒有被改動。
