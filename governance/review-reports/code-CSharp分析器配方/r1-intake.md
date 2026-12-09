# code-CSharp分析器配方 第一輪收貨紀錄

分級 light(改動裡沒有工具程式檔)。派兩席:架構對齊(規定的一席)、通才。兩席共 9 條:major 3(都標 blocking)、minor 6。另有重讀判定者指出家節點兩句過時。9 條全折,沒有放行的。

編號寫法:「通a1」是通才席的 a1,「架a1」是架構對齊席的 a1。

## 發現與去向

| 編號 | 等級 | 一句 | 去向 |
|---|---|---|---|
| 通a1 | major | 技能檔 R3、R4、R5 的機檢欄還列著配方「整包先關」後不會報的五條 Meziantou 規則;R2 提到的 VSTHRD103 被配方降成建議級;開頭「見文末接線表」文末沒有表 | 折:不把那五條加進點名清單(真實專案的雜訊沒量過;編排者代裁,待使用者複核)。本體 R2、R3、R4、R5、R10 的機檢欄照實改寫;開頭那句改指〈機檢接線〉與參考檔;參考檔〈抓得到與抓不到〉補一段講五條與怎麼自己加開;新增一支測試守「本體提到的規則代號要跟配方對得上」;計劃〈起草者自定〉第 3 項改成已處理 |
| 通a2 | minor | 〈接完自己驗一次〉只列兩種判讀,漏了「漏區段標頭」與「禁用清單沒接上」,前者會被誤判成 Meziantou 沒載入 | 折:四種情況各重現一次,改成四列判讀表(含怎麼分、怎麼修),補一條斷言守四列 |
| 通a3 | major | 三支新測試沒守 `AdditionalFiles` 接線、`[*.cs]` 標頭;整批設定設成 error、專案檔加 `TreatWarningsAsErrors`、拿掉 `PrivateAssets` 測試都照綠 | 折:補接線與結構兩組斷言;等級那一條改成看結構(見下面〈新斷言〉);參考檔補中央套件管理那一份專案檔的完整範例;逐行刪 54 行全紅 |
| 通a4 | minor | 「單次差距從 0 到 8 秒」跟計時原始輸出對不上 | 折:參考檔與驗證筆記兩處改成 4.3 到 9.4 秒(逐輪相減的實際值) |
| 通a5 | minor | 技能檔開頭「尚未用本機工具逐條核對」跟〈機檢接線〉「實跑過」並存,回頭日期已過期 | 折:注記改成「配方點名的已於 2026-12-08 實跑核對;R1–R12 機檢欄其餘提到的仍是整理自官方文件」;回頭條件換成新的獨立一行(2027-06-09)。查過沒有既有測試釘這兩行 |
| 架a1 | major | 範本逐字比對的來源,新舊兩份計劃說法不同;範本測試的文件字串自己前後分岔 | 折:舊計劃範圍 3 與附錄 D 那兩句句尾各補一段括號(188 字)指到新卷證與新計劃,舊句、條款與預期值表不動;補之前與之後預期值表指紋都是 `04dc152bd057`;測試文件字串改成前後一致;新計劃〈起草者自定〉第 4 項改成已處理 |
| 架a2 | minor | 「警告當錯誤」的排除寫法,配方只講一半、沒指到既有的完整說法 | 折:參考檔那一條給同一個字面寫法(`$(WarningsNotAsErrors);代號;代號`)並指到技能檔〈資安分析器配方〉「專案有 `TreatWarningsAsErrors` 時」那一條;「單純賦值會蓋掉」的完整說法只留那一條(它再指到掃描參考檔),不另講一版 |
| 架a3 | minor | 本體「見文末接線表」過期;測試檢查名「三支參考檔」實際列四支 | 折:本體那句改掉(同通a1);檢查名改成四支,斷言把分析器配方那一支也納入(原本只驗三支) |
| 架a4 | minor | 〈降掉哪些〉表是七列還是六列,各處不一;第七列刪掉測試照綠 | 折:不改條款字面;計劃範圍 1 那句講清口徑(六個點名代號各一列,加「Meziantou 其餘預設開的規則」一列);測試補兩條斷言(第七列在、表恰好七列) |
| 重讀 1 | — | 家節點寫「本體搬完仍有 682 行」,現在 670 行 | 折:那一行補上現在的行數 |
| 重讀 2 | — | 家節點寫本體〈機檢接線〉「只留一行硬規則與指路」,現在是一段指路 | 折:改成「只留一段指路(什麼時候讀、一行硬規則)」 |

家節點另補三條踩坑紀錄:漏區段標頭、禁用清單沒接上、機檢欄跟配方分岔。

## 機械重現

重現用的最小專案:一支類別庫(net9.0,.NET SDK 9.0.117,沒用中央套件管理),只裝配方的四個套件,在工作階段的暫存目錄建、用假的家目錄跑,沒動任何既有專案。原始輸出在 `r1-evidence/`(`重現-A.txt` 到 `重現-F.txt`,壞例 `重現-壞例.cs.txt`);輸出裡的路徑是暫存目錄的路徑。

| 編號 | 結果 | 指令與輸出摘要 |
|---|---|---|
| 通a1 | HIT | 照抄配方建置(`重現-A.txt`):有 RS0030、MA0245、CA2016、VSTHRD114、CS4014、CA1849、AsyncFixer02;MA0040、MA0079、MA0080、MA0022、MA0134 一條都沒有。加開五條後(`重現-B.txt`):MA0022、MA0040、MA0079 出現,MA0134、MA0080 沒有 |
| 通a2 | HIT | 漏區段標頭(`重現-C.txt`):探針只剩 RS0030,CA2016、CA1849 不報,VSTHRD200(四處)、VSTHRD103、AsyncFixer01 以警告出現。拿掉 `AdditionalFiles`(`重現-D.txt`):探針只剩 MA0245。對照 Meziantou 3.0.344(`重現-E.txt`):只剩 RS0030 但 CA 開頭照常。清單檔不在(`重現-F.txt`):`error CS2001`,建置失敗 |
| 通a3 | HIT | 席報告的重現(副本刪掉 `AdditionalFiles` 行或 `[*.cs]` 行,43 條全綠)沒有原樣重跑;改成先把新斷言寫好、文件還沒改時跑一次:原有的斷言照綠,新斷言 31 條紅(42 過 31 紅),其中接線那一組點名「完整的專案檔範例應恰好兩段,實際 1」——修前中央套件管理那一份連範例都沒有。修後逐行刪見下面〈逐行改壞統計〉 |
| 通a4 | HIT | 讀 `governance/review-reports/CSharp分析器配方/evidence/out/42-timing-interleaved.txt`:SDK 9 三輪 27.3→31.6、25.5→30.6、25.0→31.0;SDK 10 三輪 21.8→31.2、20.5→25.2、18.3→26.1。差距最小 4.3、最大 9.4,沒有 0 |
| 通a5 | HIT | `grep -n '尚未用本機工具逐條核對' skills/csharp-idioms/SKILL.md` 命中 1 行,下一行是 `REVISIT:2026-10-25`。席報告寫的行號是 25,實際在第 18 行(行號有出入,內容對得上) |
| 架a1 | HIT | `grep -n 'r2fold/T1範本全文_r2' docs/lumos-toolchain-knowledge/Projects/CSharp資安靜態檢查_計劃.md` 命中第 639、1305 行;兩份卷證 `diff` 只差一行 `using Xunit;` |
| 架a2 | HIT | `grep -n 'WarningsNotAsErrors' skills/csharp-idioms/analyzer-recipe.md` 只有「分號分隔,帶上既有值」;`skills/csharp-idioms/SKILL.md`〈資安分析器配方〉有字面寫法 `<WarningsNotAsErrors>$(WarningsNotAsErrors);CA5350</WarningsNotAsErrors>` |
| 架a3 | HIT | 引句照席報告的字(半形逗號)在凍結材料與工作目錄都 MISS;換成原句的全形逗號「見文末接線表，不升級嚴重度等於沒裝。」`grep -c` 在 `skills/csharp-idioms/SKILL.md` 命中 1 次(第 16 行)。席報告自己註明原句用全形逗號。`grep -n '^## .*接線表' skills/csharp-idioms/SKILL.md` 0 筆 |
| 架a4 | HIT | 參考檔〈降掉哪些〉表數資料列是 7;修前的測試檔(`git show` 被審的那個提交)`grep -c 'Meziantou 其餘預設開的規則'` 是 0,也就是沒有任何斷言提到第七列。席報告「刪掉那一列測試照綠」沒有原樣重跑 |

引句錨定:九條裡七條的引句在凍結材料(`r1-snapshot.patch`)與工作目錄都 `grep` 得到。錨不到的兩句:

- 通a1 的引句(R5 機檢欄那一行)在凍結材料 MISS——那一行這次沒改、不在差異的上下文內;在工作目錄 `grep -n -F` 命中 `skills/csharp-idioms/SKILL.md` 第 70 行,採信。
- 架a3 的引句見上表(半形逗號 MISS、全形逗號 HIT)。

## 規則代號對照(通a1 要求的逐條掃)

掃技能檔本體與型錄裡所有 MA、VSTHRD、AsyncFixer(本體縮寫 AF)、CA、RS 開頭的代號,對配方的點名清單(19 條 warning)與降級清單(5 條):

| 出現在 | 代號 | 配方裡 | 修後的寫法 |
|---|---|---|---|
| 本體 R2 | VSTHRD002、CA1849、AF02、AF03、VSTHRD100 | warning | 不動 |
| 本體 R2 | VSTHRD103 | 降成 suggestion | 寫明「配方降成建議級、不擋」 |
| 本體 R3 | VSTHRD110 | warning | 不動(CS4014 是編譯器的,不在配方管的範圍) |
| 本體 R3 | MA0134 | 沒點名 | 寫明配方沒點名、不會報、怎麼自己加開 |
| 本體 R4 | CA2012、VSTHRD114 | warning | 「升 warning」改成「配方都開成 warning」 |
| 本體 R4 | MA0022 | 沒點名 | 寫明配方沒點名 |
| 本體 R5 | CA2016 | warning | 不動 |
| 本體 R5 | MA0040、MA0079、MA0080 | 沒點名 | 寫明配方沒點名 |
| 本體 R10 | CA1851 | warning | 「預設關,要開」改成「原廠預設關,配方開成 warning」 |
| 本體〈資安分析器配方〉以後 | CA5350、CA5404 等 CA53xx/CA54xx、NU190x | 不屬這份配方(資安分析器與套件稽核另一份配方) | 不動 |
| 型錄 | VSTHRD002 | warning | 不動 |
| 型錄 | CA1031、ASP0001、CA53xx 等 | 不屬這份配方 | 不動 |

新測試只掃本體〈機檢接線〉之前的部分(R1 到 R12);之後是資安與個資各節,規則屬另一份配方。

## 新斷言

- 接線(套件那一支):每段專案檔片段是合法的 XML;完整的 `Directory.Build.props` 恰好兩段,各有一個不帶條件的整包先關、各在只套 `.csproj` 的那一組裡把禁用清單接成 `AdditionalFiles`;每條 `PackageReference` 帶 `PrivateAssets="all"`;任何片段不准出現 `TreatWarningsAsErrors`、`MSBuildTreatWarningsAsErrors`、`CodeAnalysisTreatWarningsAsErrors`、`WarningsAsErrors`。
- 結構(嚴重度那一支):恰好一段嚴重度片段;第一個非註解行是 `[*.cs]`、整段只有這一個區段標頭;標頭後每一行只能是逐條的 `dotnet_diagnostic.<規則>.severity = warning|suggestion|none`(整批設定、樣式選項的 `:error` 尾碼都進不來);本體那一節與參考檔所有圍欄裡,任何一行的值都不准是 error。
- 〈降掉哪些〉第七列在、表恰好七列。
- 判讀表四列各在、各有關鍵字。
- 本體提到的規則代號跟配方對得上(新增一支測試)。
- 檢查名「三支參考檔」改四支並把分析器配方那一支納入。

每條新斷言在測試裡都有對應的「改壞」案例(在文字副本上改);另外改真檔各驗一次,見下。

## 逐行改壞統計

做法:改真的檔、跑 `-k csharp_idioms`、還原。逐行結果在 `r1-evidence/逐行改壞.txt`。

逐行刪——參考檔五段圍欄的每一行非註解行各刪一次(派工時是四段,這一輪補了中央套件管理那一份專案檔,變五段):

| 圍欄 | 非註解行 | 刪掉後紅 | 存活 |
|---|---|---|---|
| 一、`Directory.Build.props`(沒用中央套件管理) | 12 | 12 | 0 |
| 二、`Directory.Build.props`(用中央套件管理) | 8 | 8 | 0 |
| 三、`Directory.Packages.props` 片段 | 6 | 6 | 0 |
| 四、禁用清單 | 3 | 3 | 0 |
| 五、嚴重度片段 | 25 | 25 | 0 |
| 合計 | 54 | 54 | 0 |

新斷言各改壞一次(39 種改法):38 種紅,1 種存活。

- 存活的那一種:本體 R5 那一行同時提到 MA0040 與 MA0079/80,兩處各寫了一次「配方沒點名」;只拿掉第一處時,同一行還有第二處,測試照綠。不是等價改動,是這支測試的粒度(看同一行有沒有寫明,不看每個代號各自有沒有)。沒有再收緊:要做到逐代號得解析句子結構,而這一行兩處都拿掉時會紅。已寫進計劃〈審計修正紀錄〉與家節點那一條踩坑紀錄的影響欄。

## 先查世界

- PRIOR-ART:(通a1、通a5、架a3——文件說的規則跟設定對不上)微軟文件:整批設定只影響預設就開的規則,單條的 `dotnet_diagnostic.<規則>.severity` 優先;Meziantou 的整包開關沒有找到官方說明頁(草稿是讀套件裡的 props 檔確認的),所以「整包先關後沒點名的不會報」以自己的重現為準,不引文件。採用:文件照實寫哪些會報,不靠讀者自己推。https://learn.microsoft.com/dotnet/fundamentals/code-analysis/configuration-options
- PRIOR-ART:(通a2、通a3 的區段標頭)微軟文件:EditorConfig 檔的設定要放在 `[*.cs]` 這類區段標頭底下,不需要標頭的是另一種檔(全域 AnalyzerConfig);文件沒明說少了標頭會被忽略,以重現 C 為準。採用:測試守標頭在最前。https://learn.microsoft.com/dotnet/fundamentals/code-analysis/configuration-files
- PRIOR-ART:(通a2、通a3 的禁用清單接線)BannedApiAnalyzers 官方說明:`BannedSymbols.txt` 要用 `AdditionalFiles` 加進專案才啟用,RS0030 預設就是警告。採用:測試守那一行,判讀表寫「只有 MA0245」代表沒接上。https://github.com/dotnet/roslyn-analyzers/blob/main/src/Microsoft.CodeAnalysis.BannedApiAnalyzers/BannedApiAnalyzers.Help.md
- PRIOR-ART:(通a3、架a4——測試漏守)變異測試的通行做法:存活的改動逐個看,不等價的補測試殺掉,等價的說明理由後不計。採用:配方每一行非註解行逐行刪、存活的逐條說明。https://arxiv.org/pdf/2103.08480 、https://www.wikipedia.org/wiki/Program_mutation
- PRIOR-ART:(通a3 的等級、架a2——警告當錯誤)微軟文件:`WarningsNotAsErrors` 是 `TreatWarningsAsErrors` 的例外清單;「帶上既有值」的寫法文件沒明講,沿用技能檔既有的實測。採用:參考檔指到既有那一條,不另講一版;測試禁掉會把警告升成錯誤的四個屬性。https://learn.microsoft.com/dotnet/csharp/language-reference/compiler-options/errors-warnings
- PRIOR-ART:(架a1、架a2——同一件事兩處講)文件即程式碼的通行做法:一件事只留一份完整版,其他地方連過去,避免兩份各自過期。採用:舊計劃補指路不改原句;排除寫法只留一處完整說法。https://www.mintlify.com/library/what-is-docs-as-code
- PRIOR-ART:(通a4——數字跟原始輸出對不上)沒有另外查;做法是回到原始輸出逐輪重算,屬同專案〈審計數字機械數〉的既有做法。

## 跟席報告有出入的地方

- 通a1 說加開後 MA0040、MA0079、MA0022 三條出現;我的重現相同,另外多試了 MA0134 與 MA0080,這兩條對我的壞例沒報(沒查原因,可能是壞例寫法不對它的條件)。
- 通a5 的行號(25)跟實際(18)不同,內容對得上。
- 壞例裡「少了 await」那一處只有 CS4014 報,VSTHRD110 沒報;本體 R3 仍把 VSTHRD110 列在機檢欄(它在配方點名清單裡),沒有動。
