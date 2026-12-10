preflight-4: ran

# r2 收貨紀錄(CSharp架構守衛,設計審第二輪,2026-12-08)

這份記五件事:修前先查世界、每條發現的機械重現、各組修之前列的出處清單、這一輪新加的東西與最小解、修後的驗證與逐道改壞的結果。原始輸出另存同目錄 `r2-repro.txt`;腳本在 `/private/tmp/claude-501/s/775841488459/scratchpad/l4arch-fold2/`(暫存區,重開機會清,所以輸出與腳本原文都抄進 r2-repro.txt)。

編號照各席報告裡的順序:正確性 Finding 1–2 記 c1–c2、邊界 F1–F6 記 b1–b6、整合 Finding 1–6 記 i1–i6、架構對齊「不對齊 A、B」與第 4 節的 ⚠ 記 a1–a3、回滾兩條記 k1–k2,資源席沒有發現。共 17 條(major 5:c1、b1、i1、i2、i3;minor 12)。各席寫 blocking 是的共 5 條(就是那 5 條 major)。

環境:dotnet 9.0.117、ArchUnitNET 0.13.5、xunit 2.9.3、net9.0;一律帶 `MSBUILDDISABLENODEREUSE=1`、`DOTNET_CLI_USE_MSBUILD_SERVER=0`、`-p:UseSharedCompilation=false`。「修前」是折入前的工作樹版本(程式與資料檔的複本在暫存區的 `before/`),「修後」是這一輪折完的工作樹。修前的 dotnet 情境跑在 C# DDD 範本的複本上(每個情境重新複製一份);修後改跑 repo 裡的夾具 `governance/fixtures/csharp-ddd-template.json` 展開的專案(內容跟範本逐檔相同,打包時驗過)。

## 先查世界

網頁內容只當資料。每組一行;命名空間與巢狀型別這兩組是同類問題第二次被打穿(上一輪的 G4 泛型名字、G5 命名空間都是「拿原始碼的字去對組件裡的名字」),各多一行方向。

PRIOR-ART: G1 命名空間整串比對(c1)——ArchUnitNET 0.13.5 把兩種比法分成兩個條件:`ResideInNamespace` 是命名空間全名相等,`ResideInNamespaceOrBelow` 是相等或以「名字加點號」開頭(帶點號,所以 `Contracts` 不會中 `ContractsLegacy`)。Java 的 ArchUnit 同樣分開:寫死的套件名只精確比,`..` 才含子套件。NetArchTest 的 `ResideInNamespace` 則是單純的開頭比對、沒有點號邊界(`Contracts` 會中 `ContractsLegacy`),是反例。採用:寫死名字的七處一律改用函式庫自己的 OrBelow;用樣式的照同一個意思以「點號或結尾」收尾。來源:https://github.com/TNG/ArchUnitNET/blob/0.13.5/ArchUnitNET/Domain/Extensions/TypeExtensions.cs 、https://www.archunit.org/userguide/html/000_Index.html 、https://raw.githubusercontent.com/BenMorris/NetArchTest/master/src/NetArchTest.Rules/FunctionDelegates.cs
方向:對 — 上一輪是自己拼正規式去補函式庫沒有的比法(泛型尾巴),這一輪的毛病是用錯了函式庫已經分好的兩個條件;改用官方的「它或它底下」,並用測試擋整串比對再出現,不再逐條補。來源同上兩個官方來源(ArchUnitNET 的 TypeExtensions.cs、ArchUnit 使用手冊)。
PRIOR-ART: G2 巢狀型別的全名(b1、c2)——.NET 組件裡巢狀型別的全名是「外層+內層」,泛型帶反引號加個數;ArchUnitNET 的 `FullName` 就是這個名字,產出的判定已經只看 `+` 之前那段。所以原始碼這一邊也要把巢狀型別記成帶外層的名字。另一條路是不用正規式、改用 Roslyn 的語法樹(`CSharpSyntaxTree.ParseText` 之後走 `DescendantNodes`,命名空間、型別宣告、巢狀關係都是現成的節點)。這一輪採用前者(在既有的大括號走法上多記一種「型別本體」的層);不採用語法樹的理由:產出的測試專案要多掛 `Microsoft.CodeAnalysis.CSharp` 這個大套件,而且工具鏈這邊「把產出的正規式抽出來、在 Python 照同一個走法逐案比」的鏡像測試會沒有東西可比,只剩 dotnet 實跑守。來源:https://learn.microsoft.com/en-us/dotnet/api/system.type.fullname 、https://learn.microsoft.com/en-us/dotnet/csharp/roslyn-sdk/get-started/syntax-analysis
方向:判不準 — 同一類問題第三次(泛型個數、命名空間大括號、巢狀型別),每次都是正規式猜不到組件裡的名字;換成語法樹可以一次收掉這一類,但代價是消費專案多一個大相依、工具鏈失去不用 dotnet 就能跑的鏡像測試。這一輪照舊補(三種已知寫法都收了,殘留只剩大括號對不起來的檔),列進要人裁第 22 項,並寫了回頭條件(有第四次就換)。
PRIOR-ART: G3 驗證夾具不在 repo(i1)——本 repo 放樣本原始碼的既有慣例只有一處:`configs/ast-grep/<包>/samples/`,配 `node_home.ignore` 的一條樣式;風險分級與棧別題對樣本的豁免也只認那個路徑(`_RULEPACK_SAMPLE_RE`),另一個豁免是卷證目錄(`_stack_changed_ok`)。`scripts/templates/` 會整目錄裝進消費專案,不能放。沒有外部做法可借(這是本 repo 的提交守則)。採用:範本打成一支資料檔放 `governance/fixtures/`,不放成 `.cs` 的樹;dotnet 那一半比照 Android「機器上有 java 才實跑」的既有先例,但改成要明講才跑。來源:本 repo `scripts/lumos` 的 `_RULEPACK_SAMPLE_RE`、`_NODEHOME_CODE_EXTS`、`_VENDORED_TREE_DIRS`,`scripts/test_lumos.py` 的 `_arch_tpl_java_legacy_read`
PRIOR-ART: G4 xunit 版本(i2)——xunit v3 的套件改名 `xunit.v3`,測試專案要是可執行檔(`OutputType` 設 `Exe`);ArchUnitNET 另外出了 v3 用的擴充套件 `TngTech.ArchUnitNET.xUnitV3`(0.13.5 版相依 xunit.v3.assert 1.1.0,v2 那個相依 xunit.assert 2.4.1),命名空間是 `ArchUnitNET.xUnitV3`。兩套不能混:v2 版的擴充會把 xunit v2 的 `Assert` 帶進 v3 的專案。採用最小解:只產 v2,註解講明 v3 的四處換法(實跑過);不加 v3 開關(八種組合會變十六種,每種都要實跑)。來源:https://xunit.net/docs/getting-started/v3/migration 、https://api.nuget.org/v3-flatcontainer/tngtech.archunitnet.xunitv3/0.13.5/tngtech.archunitnet.xunitv3.nuspec
PRIOR-ART: G5 兩個棧共用的東西只講了一半(i3、b6)——沒有外部做法可借(舊檔清單是本工具自己的檔,讀它的函式不分棧;`none` 是本工具宣告格式的保留字)。清單共用的處理比照同一行既有的寫法:宣告那一段的說明本來就寫「已經有 arch_targets 就合併成一份」,舊檔清單那一行補成同樣的講法。分檔與「產生器自己讀既有清單再印合併結果」都要加機制,不採用(後者是上一輪 k4 放行時記下的回頭條件)。來源:本 repo `scripts/lumos` 的 `_ARCH_LEGACY_REL`、`_arch_tpl_print_preview`、`_arch_targets_config`
PRIOR-ART: G6 讀專案檔(b2)——MSBuild 專案檔根元素的 `xmlns` 是選填(舊式專案檔有、SDK 樣式通常沒有),帶了之後所有子元素都在那個 XML 命名空間裡;`Include` 可以用分號列多個項目(官方文件原例 `<Compile Include = "file1.cs;file2.cs"/>`)。採用:只比元素的本地名字、分號拆開。`Directory.Build.props` 與匯入檔要真的做 MSBuild 求值才看得到,不做,寫進漏報。來源:https://learn.microsoft.com/en-us/visualstudio/msbuild/project-element-msbuild 、https://learn.microsoft.com/en-us/visualstudio/msbuild/msbuild-items
PRIOR-ART: G7 `--root` 的兩道檢查(b3、b4)——四個 `__` 開頭的字不在 C# 語言參考的關鍵字表上,是編譯器保留的未公開關鍵字(席位實跑 CS1001);長度上限沒有外部標準,是檔案系統單段 255 個位元組扣掉編譯時最長的那個產生檔名(席位實跑 194 可、196 不可,這次用算式核對:194 加 `.Architecture.Tests.GeneratedMSBuildEditorConfig.editorconfig` 的 61 個字剛好 255)。採用席位的結果。來源:https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/keywords/ (表上沒有這四個字)、席報告 `r2-邊界-sonnet.md` F3、F4
PRIOR-ART: G8 文字、守衛與筆記對不上(b5、i4、i5、i6、a1、a2、k1、k2)——都是這份設計內部的一致性(說的跟做的對不上、綁的測試不存在、兩句互相矛盾、數字的時間點沒標),沒有外部做法可查;以修前的實跑或原文當依據(重現表各列)。i6 的事實出處是同 repo 的 `Projects/CSharp綁定測試讀結果檔_計劃`(記了 `TreatNoTestsAsError` 在多測試專案的方案會假紅)。

## 重現表

一列一條發現。判定欄:HIT 是照席位說的輸入重現到同一個結果;採信是沒重跑、照席位的實跑結果收(欄裡寫了為什麼沒重跑);沒有 MISS(重現不到的)。腳本代稱:`scen2.py`、`v3.py`、`v3c.py`、`py_repro2.py`、`k2.py` 都在暫存區 `/private/tmp/claude-501/s/775841488459/scratchpad/l4arch-fold2/`,原文抄在 r2-repro.txt;「紅測試」指先改測試、程式還沒改時跑 `env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k arch_template` 的輸出(86 條斷言紅)。

| 編號 | 席位原編號 | 嚴重度 | 重現指令 | 修前輸出摘要 | 判定 | 處置 |
|---|---|---|---|---|---|---|
| c1 | 正確性 Finding 1 | major | `python3.14 scen2.py before`(情境 c1_sub_ok:六個合規型別放子命名空間;c1_sub_bad:子命名空間裡的違規) | c1_sub_ok:22 過 4 紅(D01、G07、N01、N02,都是誤紅;G07 是席位沒點名、同形狀掃到的)。c1_sub_bad:只紅 D01、N02,T03、N04 沒查到(主詞那一邊的整串比對,席位沒點名的另一半) | HIT | 折:七處寫死的名字改 `ResideInNamespaceOrBelow`,G07 樣式改寫;測試擋整串比對再出現(範圍 3、S42、S47)。修後 26 過;違規那組紅 T03、N04、D01 |
| c2 | 正確性 Finding 2 | minor | 同 b1(`scen2.py before` 情境 b1_nested) | 同 b1 | HIT | 折:同 b1(同一根因) |
| b1 | 邊界 F1 | major | `python3.14 scen2.py before`(情境 b1_nested:清單上頂層 `LegacyThing`,清單外 `Holder.cs` 有巢狀同名型別) | 25 過 2 紅:G01、G02(舊型別失去豁免)。對照 b1_listed_nested(清單上的檔裡的巢狀)27 過 | HIT | 折:型別名抽取累加外層型別,巢狀記成「外層+內層」(範圍 4、S45、S47)。修後 27 過。殘留:大括號對不起來的檔退回全部當頂層(〈誤報〉、要人裁 22) |
| b2 | 邊界 F2 | minor | `python3.14 scen2.py before`(情境 b2_proj:應用專案檔帶 xmlns 並掛 Dapper;基礎設施專案檔一條 Include 用分號列兩個專案) | 26 過(P02、P03 都沒看到) | HIT | 折:只比元素本地名字、Include 用分號拆開(範圍 3、S36、S47)。修後紅 P02、P03。席位點的第三種(`Directory.Build.props` 注入)沒重跑、照席位收:要解讀 MSBuild 才看得到,寫進〈漏報〉、〈不做〉與採用文件 |
| b3 | 邊界 F3 | minor | 紅測試「S31:--root 195 個字 → 拒絕並說上限 194」(直接呼叫 `_arch_tpl_args_error`) | 回 None(照收)。走指令列時在夾具上會先被「範圍涵蓋四層」擋掉(根名對不上專案檔名),所以用直接呼叫看;「195 到 200 個字 dotnet 編不過」是席位的實跑,沒重跑 | HIT(產生器那一半)/採信(dotnet 那一半:要造一個根名 195 個字的整套專案) | 折:上限改 194、理由改對(範圍 1、S31) |
| b4 | 邊界 F4 | minor | 紅測試「S31:--root '__arglist' 有一段是 C# 保留字」等四條 | 四個都回 None(照收);「編不過 CS1001」是席位的實跑,沒重跑 | HIT(產生器那一半)/採信(dotnet 那一半) | 折:保留字補四個(範圍 1、S31) |
| b5 | 邊界 F5 | minor | `python3.14 py_repro2.py before`(C# 的範圍混進一支 `Tool.java`,跑 `arch-template android`) | rc 0、印出宣告(修後也是 rc 0:這條不改行為) | HIT | 折(只改文字):照席位第一個建議把代價寫進範圍 2 與〈漏報〉;不改成看多數(混合語言的模組是正常長相,比例門檻沒有依據) |
| b6 | 邊界 F6 | minor | `python3.14 py_repro2.py before`(兩個棧各給 `--node none`) | 兩個棧都 rc 0,宣告每條 `"node": "none"` | HIT | 折:`_arch_tpl_targets` 先擋 none(不分大小寫),兩個棧都擋(範圍 1、S32);`Systems/none` 照收。改到 Android,列要人裁 21 |
| i1 | 整合 Finding 1 | major | `git ls-files \| grep ddd-template`;`ls /private/tmp/claude-501/s/634972713162/scratchpad/w25/run/ddd`;`grep -c manual: 計劃` | repo 裡只對到技能文件 `target-arch-ddd-template.md` 一支(那是另一份照抄式範本,不是 C# 範本的方案);C# 範本與它的複本都只在兩個暫存區(現在還在,重開機會清);計劃有九條 manual 條款,全寫「同 S9 複本」或暫存區的 `scen.py` | HIT | 折:範本打成資料檔進 repo、情境寫成測試的資料表、dotnet 那一半設環境變數才跑(S46、S47;manual 條款改指到它)。放法列要人裁 20 |
| i2 | 整合 Finding 2 | major | `python3.14 v3.py`(把產出存進範本複本,只把 `xunit` 換成 `xunit.v3`)、`python3.14 v3c.py`(兩個套件都換;四處一起換) | 只換 xunit:編不過,CS0433。兩個套件都換、using 不動:CS0234。四處一起換:xunit.v3 1.1.0 與 4.0.4 都 26 過。計劃檔頭寫著 xunit v3 那條回頭條件被連帶拿掉 | HIT | 折:只產 v2;註解、預覽、節點講明 v3 四處換法;補回回頭條件(範圍 3、S44、〈不做〉REVISIT 2027-03-05) |
| i3 | 整合 Finding 3 | major | `python3.14 py_repro2.py before`(兩個棧的 new-only 預覽,舊檔清單那一行) | 兩個棧都是「存成 .lumos/arch-legacy.json(採用之後不要重產)」,沒有講這個檔別的棧也在用。「先採用 Android 再照 C# 預覽存檔、Kotlin 舊檔的豁免消失」是席位的實跑,沒重跑(讀碼確認:清單檔只有一個路徑常數,讀它的函式不分棧) | HIT(預覽文字)/採信(蓋掉之後的後果) | 折:預覽那一行與節點正文講明各棧共用、要併不要蓋(範圍 1、範圍 4、S43);Android 採用文件同一步補一句。那一行兩個棧共用,列要人裁 21 |
| i4 | 整合 Finding 4 | minor | `grep -n "arch-template android" docs/lumos-toolchain-knowledge/Systems/arch-alignment-lens.md` | 兩處都只講 Android 的產生器與六個開關,沒有 C# | HIT | 折:那篇筆記兩處補上 C#;範圍 5 的同步清單改成四處 |
| i5 | 整合 Finding 5 | minor | `grep -c "def t_arch_template_cli_stack_table" scripts/test_lumos.py`(修前的測試檔) | 0。席位另說「Android 預設節點名那半沒有任何測試守」不完全對:`t_arch_template_android_output_unchanged` 已有一條走指令列、不給 `--node` 的斷言 | HIT(綁的測試不存在) | 折:補上那支測試(S28),連 `--help` 的字樣一起釘 |
| i6 | 整合 Finding 6 | minor | 讀計劃〈不做〉第一點與「不讓 bound-tests 的波及計算認 arch_targets 範圍」那一條;`grep -n TreatNoTestsAsError docs/lumos-toolchain-knowledge/Projects/CSharp綁定測試讀結果檔_計劃.md` | 前一句要人「在消費專案跑一次綁定測試閘」,後一句說閘不看這批 RULE;另一份計劃記了多測試專案方案會假紅 | HIT | 折:合成一句(不經綁定測試閘;手動拿內建指令跑會假紅,指到那份計劃) |
| a1 | 架構對齊 不對齊 A | minor | 紅測試「C# 專屬的常數一律以 _ARCH_TPL_CSHARP 開頭」;讀棧別表上方註解 | `_ARCH_TPL_CSHARP` 與 `_ARCH_TPL_CS_LAYERS` 並存;註解寫「一律帶棧名字尾」但 `_csharp_str_lit` 棧名在前 | HIT | 折:命名規矩分三種寫明;常數改名 `_ARCH_TPL_CSHARP_LAYERS`,有測試擋 |
| a2 | 架構對齊 不對齊 B | minor | 紅測試「只有一段的範圍那句說法只存在棧別表一份」 | `_arch_tpl_scope_error` 的簽章是 `(scope, short_hint='一段的範圍太寬,寫到模組或套件那層')`,跟棧別表 android 那列是兩份 | HIT | 折:拿掉預設值,由呼叫端從棧別表帶進來 |
| a3 | 架構對齊 第 4 節 ⚠ | minor | 讀 `Systems/android-arch-template` 的 responsibility 與〈各棧共用的部分〉 | 各棧共用的產生器脈絡放在名字帶 android 的那篇 | HIT | 放行:搬家牽動 Android 既有筆記與連結,已列人裁(要人裁第 19 項) |
| k1 | 回滾 1 | minor | 讀計劃〈回退〉;讀 `scripts/lumos` 的 `_vendored_pending`(只比對安裝清單上有的檔) | 〈回退〉的核對清單只講工具鏈 repo,沒提消費專案手上那份資料檔退版後變孤檔 | HIT | 折:〈回退〉補一條(不自動刪、公告裡叫人手動刪;不影響執行) |
| k2 | 回滾 2 | minor | `grep -n "320 份" 計劃`;補跑 `python3.14 k2.py` | 「320 份新舊比對全同」沒標時間點,是兩輪折入之前的量測 | HIT | 折:那句標明是折入前;並補跑一次(288 份相同,32 份只差 new-only 預覽的那一行) |

## 各組修之前列的出處清單

動手前先列「同一形狀還有幾處」,一次改完。

- **G1 命名空間整串比對(c1)**。`grep -n 'ResideInNamespace' scripts/templates/csharp-arch-target.md`(修前):
  - 寫死名字、整串比對的七處,全改:T03 的主詞(`Application.EventHandlers`)、D01(`Api.Contracts`)、N01 實作那條(`Infrastructure.Persistence`)、N02 outbox 版兩處(`Api.Controllers`、`Application.EventHandlers`)、N02 none 版一處(`Api.Controllers`)、N04 的主詞(`Domain.Services`)。席位點名的是 D01、N01、N02 三條(誤紅那一邊);T03、N04 是主詞那一邊(漏檢),自己掃到的。
  - 用樣式的六處:N03 四條與 `DomainNamespace` 已經是 `(\.|$)` 收尾,不用改;G07 是 `\w+\.Events$`(寫死到結尾、只准一層),同一個毛病,改。
  - 同形狀但不是這個毛病、不改:G04 的 `repo.Namespace == root.Namespace`(兩個型別互比);A05、A06 的 `ResideInNamespaceMatching(FrameworkNamespaces)`(前綴清單,已經含底下)。
  - 節點的 RULE 行文字(「放在 API 層的 Contracts」這類)沒有寫「不含子命名空間」,不用改;節點正文加一行講「它或它底下」。
  - 散落的同句:計劃範圍 3、`Systems/csharp-arch-template`(正文與一條新 PITFALL)、資料檔檔頭。
- **G2 巢狀型別(b1、c2)**。`grep -n 'NamesIn\|IsLegacy\|巢狀' scripts/templates/csharp-arch-target.md scripts/test_lumos.py`:
  - C# 這一邊只有 `LegacyList.NamesIn` 一處抽型別名;`IsLegacy` 已經只看 `+` 之前(不用改);`NotLegacy` 傳的是組件裡的全名(不用改)。
  - 測試那一邊的 Python 對照版 `_arch_tpl_cs_names_in` 一處,要照新走法重寫;既有案例「巢狀型別各自收」的期望值要改。
  - 同一支函式的另一條路(大括號對不起來退回扁平)也會把巢狀記成頂層:這一輪不改(看不出誰包誰),記成殘留。
  - 類別說明裡「多收的名字後果只是多一個對不到型別的名字」那句只對清單那一邊成立,一起改;計劃〈漏報〉同一句、`Systems/csharp-arch-template` 正文同一段一起改。
- **G3 夾具(i1)**。`grep -n 'manual:' 計劃`:九條(S9、S10、S11、S22、S23、S24、S25、S40、S41)都寫「同 S9 複本」或 `scen.py`;`grep -c '^REVISIT.*範本複本' 計劃` 另有回頭條件三條、`Systems/csharp-arch-template` 兩條 PITFALL 的 repro 與一條 REVISIT。九條 manual 全改成指到夾具測試;筆記那條「產出編譯不到」的 repro 與 REVISIT 改寫;計劃裡當成「當時在哪跑的」出處的暫存區路徑留著(附錄 D 加一句重跑一律從夾具起)。
- **G4 xunit(i2)**。`grep -n 'xunit\|xUnit' scripts/lumos scripts/templates/csharp-arch-target.md`:資料檔三處(兩條套件參考、一行 using)、專案檔註解一處、`scripts/lumos` 的 `_arch_tpl_test_where_csharp` 一處。產出不改,註解、預覽、節點正文三處加說明;計劃檔頭那句「連帶拿掉 xunit v3 那條回頭條件」改寫。
- **G5 兩個棧共用(i3、b6)**。`grep -n '_ARCH_LEGACY_REL\|不要重產' scripts/lumos skills/ docs/…/Systems/`:預覽那一行一處(兩個棧共用);Android 採用文件 `target-arch-android-template.md` 的 `--print legacy` 那一步一處(補一句);C# 資料檔節點正文一處(補一行);`_arch_tpl_targets` 一處(兩個棧共用,擋 none)。Android 的資料檔節點正文沒有講清單怎麼存,不動。
- **G6 讀專案檔(b2)**。`grep -n 'Descendants\|XDocument' scripts/templates/csharp-arch-target.md`:只有 `References` 一處讀專案檔,P01–P03 都經過它。
- **G7 `--root`(b3、b4)**。棧別表 csharp 那列的 `root_max`、`root_reserved` 各一處;散落的「200」:計劃範圍 1、S31、預期值表 S31、`Systems/android-arch-template` 正文一處、測試兩條斷言。
- **G8 文字與守衛(其餘)**。各自一處,見重現表;a1 的改名用 `grep -rn _ARCH_TPL_CS_LAYERS scripts skills docs` 找到程式三處、計劃兩處(撤除清單、回退),一起改(測試檔裡同名的輔助常數是測試自己的,不改)。

## 這一輪新加的東西與最小解

- 驗證夾具 `governance/fixtures/csharp-ddd-template.json`(新檔)與測試 `t_arch_template_csharp_fixture_scenarios`:不加的最小解是照舊留在暫存區、條款寫 manual;不夠,因為九條 manual 條款與三條回頭條件都靠它,暫存區重開機就清。
- 環境變數 `LUMOS_ARCH_DOTNET`(新設定):不加的最小解是「有 dotnet 就自動跑」或「完全不跑」;前者一輪約六分鐘、超過測試執行器單支 180 秒的上限,有裝 SDK 的人跑 `-k arch` 子集會逾時紅,後者等於期望值沒有東西去對。
- `--node none` 的檢查:不加的最小解是只在文件寫;不夠,給了之後 rc 0、預覽完全正常,宣告卻把整個範圍關掉。
- 其餘都是改既有的檢查或文字。計劃〈審計修正紀錄〉同一段有同樣的三條。

## 修後的驗證

- 測試先行:先改測試、程式與資料檔還是修前,`env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k arch_template` 576 過 86 紅(紅的每一條在 r2-repro.txt);改完程式與資料檔 739 過 0 紅。
- 子集(數的是斷言):`-k arch_template` 739 過 0 紅;`-k arch_target` 184 過 0 紅;`-k arch` 1152 過 0 紅。不帶 `-k` 的全套沒跑(交推送前的閘與 CI)。
- 夾具測試設 `LUMOS_ARCH_DOTNET=1 LUMOS_TEST_TIMEOUT=0` 全部實跑:八種組合基線加情境表 27 列,35 次 `dotnet test` 紅的規則與過數全部等於期望值,整支測試 337 秒(106 條斷言過、0 紅)。第一次沒設 `LUMOS_TEST_TIMEOUT=0`,跑到 180 秒被測試執行器中止(當時已跑完的 20 次都對),所以指令一律寫成連逾時一起設。
- 25 種故意違反乘八種組合(`LUMOS_ARCH_DOTNET=viol`):162 次 `dotnet test` 紅的規則全部等於期望值(150 次紅在對應那一條,A03 的樣本另帶紅 A04;new-only 四種組合的 P01–P03 共 12 次照規則跳過、不紅),整支測試 1403 秒(第一次的輸出留在暫存區 out/dotnet-viol-1.txt,r2-repro.txt 抄了紅的那兩條)。第一次跑有 2 次不對(第一種組合的 A01、A02 編不過):這兩個樣本參考「上一次編好的」dll,而違反那一輪沒有先編基線;測試改成第一個樣本之前先編一次基線後重跑,全對
- 大輸入(`big.py`,new-only/full/outbox):三支大檔約 3.4MB、約六萬個型別(200 層巢狀、兩萬個泛型外層各帶一個同名巢狀型別、兩萬個沒有大括號的 record)。不放大檔的對照 27 過、361 毫秒、子程序最大常駐記憶體 417MB;三支不在舊檔清單上 27 過、18 秒、2049MB;三支都在清單上(型別名抽取要掃它們)27 過、17 秒、1926MB,跟不在清單上差不多,時間與記憶體花在 ArchUnitNET 載入與比對這六萬個型別,不在抽取那一段;把最深那個型別改成違規名且不在清單,只有 D01 紅,訊息裡的全名帶 200 個 `+`。第一次量測樣本自己編不過(未讀的私有欄位在警告當錯誤下是 CS0414),改樣本後重量。
- Android 輸出新舊比對(`k2.py`,主線 b8434b27a 對折入後的工作樹,320 份):288 份逐位元組相同;32 份不同,全是 `--legacy new-only` 的預覽,差的只有舊檔清單那一行。
- 計劃的機械檢查:`lumos lint Projects/CSharp架構守衛_計劃` 0 問題(另三篇 Systems 筆記也是 0 問題);`lumos refcheck <計劃> --repo .` 對得上 20、不存在 0、計劃標了將新增 1(C# 採用文件,實作時才寫);`lumos spec-gate` rc 0、風險高(預期)、條款 42 條綁了 28 條全綠、靠人 10 條、懸空 4 條(S12、S26、S29、S39 綁的三支測試是實作時才寫的,這一輪之前就懸空);`lumos fold-check` rc 1:63 條「正文提到、摘要沒提」的提醒加一條鏡像段複查提示,折入前的計劃同樣 rc 1、57 條同型,沒有新型別的問題。
- 鏡像核對(對著這一輪的 diff 逐節看計劃、資料檔、筆記、採用文件有沒有互相矛盾):做了。對過的句子:「它或它底下」(計劃範圍 3 與條款 S42、S47、資料檔檔頭與節點正文、`Systems/csharp-arch-template`);`--root` 上限 194(計劃、`scripts/lumos`、`Systems/android-arch-template`、測試;計劃裡剩下的「200」都在第一輪的紀錄列與「原本寫 200」的說明);舊檔清單各棧共用(預覽、C# 資料檔節點正文、Android 採用文件、兩篇 Systems 筆記);xunit v2 與 v3 四處(資料檔註解、預覽、節點正文、計劃);夾具指令連 `LUMOS_TEST_TIMEOUT=0` 一起寫(資料檔檔頭、計劃、筆記);S42–S47 每條在條款與預期值表都有列。留著不一致、刻意不改的一處:Android 資料檔 `scripts/templates/android-arch-target.md` 的節點正文沒有「各棧共用」那一句(改了 Android 四段輸出就不再逐位元組相同),那句放在 Android 採用文件。

## 逐道改壞(`mut.py`,直接改工作樹裡的檔、跑完還原並跟正確版本逐位元組比對過;每道之前清 `scripts/__pycache__`;原始輸出在 r2-repro.txt)

這一輪新加或改動的每道檢查各改壞一次,共 43 道,43 道有對應的斷言翻紅;其中 4 道(D14a、D14b、D14c、D14d)第一次沒紅,補緊斷言後重跑才紅。L 是產生器、D 是資料檔(看文字斷言)、T 是夾具與環境、X 是資料檔改壞後用 dotnet 實跑看行為。

| 代號 | 改壞哪裡 | 怎麼改 | 跑的子集 | 結果 | 第一條翻紅的斷言 |
|---|---|---|---|---|---|
| L1 | `scripts/lumos` | 拿掉 --node none 的檢查(android 那支測試) | `-k arch_template_android_rejects_bad_input` | 25 passed, 1 failed,紅 | S32:--node none → 擋下(宣告裡 none 是「不套目標架構」,不是節點名)  rc=0 { |
| L1b | `scripts/lumos` | 拿掉 --node none 的檢查(csharp 那支測試) | `-k arch_template_csharp_basic` | 45 passed, 9 failed,紅 | S32:csharp 的 --node none → 擋下並說 none 是什麼意思(--print targets)  rc=0 { |
| L2 | `scripts/lumos` | --node none 只認小寫 | `-k arch_template_csharp_basic` | 48 passed, 6 failed,紅 | S32:csharp 的 --node None → 擋下並說 none 是什麼意思(--print targets)  rc=2  擋下:產出的宣告讀宣告的函式讀不進去:arch |
| L3 | `scripts/lumos` | --root 上限改回 200 | `-k arch_template_csharp_basic` | 52 passed, 2 failed,紅 | S31:--root 195 個字 → 拒絕並說上限 194  None |
| L4 | `scripts/lumos` | 保留字拿掉四個 __ 開頭的 | `-k arch_template_csharp_basic` | 50 passed, 4 failed,紅 | S31:--root '__arglist' 有一段是 C# 保留字 → 拒絕並點名那個字  None |
| L5 | `scripts/lumos` | 預覽舊檔清單那行改回原樣(android 那支) | `-k arch_template_android_output_unchanged` | 8 passed, 1 failed,紅 | S1:android 預覽逐位元組等於期望  rc=0 |
| L5b | `scripts/lumos` | 預覽舊檔清單那行改回原樣(csharp 那支) | `-k arch_template_csharp_legacy_modes` | 5 passed, 1 failed,紅 | S43:預覽的舊檔清單說明講明這個檔各棧共用、已經有就併進去、不要整份覆蓋  存成 .lumos/arch-legacy.json(採用之後不要重產) ── |
| L6 | `scripts/lumos` | 範圍檢查又帶預設說法 | `-k arch_template_cli_stack_table` | 10 passed, 1 failed,紅 | 只有一段的範圍那句說法只存在棧別表一份:範圍檢查的參數不帶寫死的預設說法  (scope, short_hint='一段的範圍太寬,寫到模組或套件那層') |
| L7 | `scripts/lumos` | 常數改回 CS 縮寫 | `-k arch_template_cli_stack_table` | 10 passed, 1 failed,紅 | C# 專屬的常數一律以 _ARCH_TPL_CSHARP 開頭(不混用 CS 縮寫)  ['_ARCH_TPL_CSHARP', '_ARCH_TPL_CS_LAYERS'] |
| L8 | `scripts/lumos` | 預覽不講 xunit v2 | `-k arch_template_csharp_basic` | 53 passed, 1 failed,紅 | S44:預覽的存放說明講明是 xunit v2、v3 見專案檔註解  照每支檔前面那行「// ── 檔案:<路徑> ──」拆開存到 tests/Shop.Architecture. |
| L9 | `scripts/lumos` | 不給 --node 時 android 拿到別的棧的節點 | `-k arch_template_cli_stack_table` | 10 passed, 1 failed,紅 | S28:指令列不給 --node 時 android 的節點名仍是 Systems/Android目標架構  { |
| D1 | `scripts/templates/csharp-arch-target.md` | 第 1 處 OrBelow 改回整串比對 | `-k arch_template_csharp_rule_shapes` | 344 passed, 8 failed,紅 | S42:all/full/outbox 整份產出不用整串比對的 ResideInNamespace("…") |
| D2 | `scripts/templates/csharp-arch-target.md` | 第 2 處 | `-k arch_template_csharp_rule_shapes` | 336 passed, 16 failed,紅 | S42:all/full/outbox 整份產出不用整串比對的 ResideInNamespace("…") |
| D3 | `scripts/templates/csharp-arch-target.md` | 第 3 處 | `-k arch_template_csharp_rule_shapes` | 336 passed, 16 failed,紅 | S42:all/full/outbox 整份產出不用整串比對的 ResideInNamespace("…") |
| D4 | `scripts/templates/csharp-arch-target.md` | 第 4 處 | `-k arch_template_csharp_rule_shapes` | 344 passed, 8 failed,紅 | S42:all/full/outbox 整份產出不用整串比對的 ResideInNamespace("…") |
| D5 | `scripts/templates/csharp-arch-target.md` | 第 5 處 | `-k arch_template_csharp_rule_shapes` | 344 passed, 8 failed,紅 | S42:all/full/outbox 整份產出不用整串比對的 ResideInNamespace("…") |
| D6 | `scripts/templates/csharp-arch-target.md` | 第 6 處 | `-k arch_template_csharp_rule_shapes` | 344 passed, 8 failed,紅 | S42:all/full/none 整份產出不用整串比對的 ResideInNamespace("…") |
| D7 | `scripts/templates/csharp-arch-target.md` | 第 7 處 | `-k arch_template_csharp_rule_shapes` | 336 passed, 16 failed,紅 | S42:all/full/outbox 整份產出不用整串比對的 ResideInNamespace("…") |
| D8 | `scripts/templates/csharp-arch-target.md` | G07 樣式改回寫死到結尾 | `-k arch_template_csharp_rule_shapes` | 348 passed, 4 failed,紅 | S42:all/full/outbox 用樣式比命名空間的,樣式一律以「點號或結尾」收尾(不寫死到結尾)  ['^Shop\\.Domain\\.\\w+\\.Events$',  |
| D9 | `scripts/templates/csharp-arch-target.md` | G07 樣式只准一層聚合 | `-k arch_template_csharp_rule_shapes` | 351 passed, 1 failed,紅 | S42:G07 的樣式對 Shop.Domain.Sales.Orders.Events → 中  ^Shop\.Domain\.\w+\.Events(\. |
| D9b | `scripts/templates/csharp-arch-target.md` | G07 樣式准零層(Domain.Events 也中) | `-k arch_template_csharp_rule_shapes` | 351 passed, 1 failed,紅 | S42:G07 的樣式對 Shop.Domain.Events → 不中  ^Shop\.Domain\.(\w+\.)*Events(\. |
| D10 | `scripts/templates/csharp-arch-target.md` | 掃宣告的正規式不認分號 | `-k arch_template_csharp_legacy_shape` | 56 passed, 3 failed,紅 | S21:型別名抽取——record 三種寫法  得到 {'N.A'},期望 {'N.C', 'N.B', 'N.A'} |
| D11 | `scripts/templates/csharp-arch-target.md` | 等本體期間照收型別宣告 | `-k arch_template_csharp_legacy_shape` | 58 passed, 1 failed,紅 | S45:C# 那邊在等本體的期間再看到的型別宣告不收(泛型約束的 class、struct) |
| D12 | `scripts/templates/csharp-arch-target.md` | 型別的本體不記成型別層 | `-k arch_template_csharp_legacy_shape` | 58 passed, 1 failed,紅 | S45:C# 那邊累加外層型別(用 + 接)、型別宣告後的第一個 { 算它的本體 |
| D13 | `scripts/templates/csharp-arch-target.md` | 全名不接外層型別 | `-k arch_template_csharp_legacy_shape` | 58 passed, 1 failed,紅 | S45:C# 那邊累加外層型別(用 + 接)、型別宣告後的第一個 { 算它的本體 |
| D14a | `scripts/templates/csharp-arch-target.md` | 命名空間宣告不結束「等本體」 | `-k arch_template_csharp_legacy_shape` | 58 passed, 1 failed,紅(第一次沒紅:斷言原本寫「至少 4 次」,收緊成「剛好 5 次」後重跑) | S45:C# 那邊分號、收尾大括號與命名空間宣告都會結束「等本體」的狀態;掃宣告的正規式認得分號  s*<([^<>]*)>)? |
| D14b | `scripts/templates/csharp-arch-target.md` | 分號不結束「等本體」 | `-k arch_template_csharp_legacy_shape` | 58 passed, 1 failed,紅(第一次沒紅:斷言原本寫「至少 4 次」,收緊成「剛好 5 次」後重跑) | S45:C# 那邊分號、收尾大括號與命名空間宣告都會結束「等本體」的狀態;掃宣告的正規式認得分號  s*<([^<>]*)>)? |
| D14c | `scripts/templates/csharp-arch-target.md` | 開大括號不結束「等本體」 | `-k arch_template_csharp_legacy_shape` | 58 passed, 1 failed,紅(第一次沒紅:斷言原本寫「至少 4 次」,收緊成「剛好 5 次」後重跑) | S45:C# 那邊分號、收尾大括號與命名空間宣告都會結束「等本體」的狀態;掃宣告的正規式認得分號  s*<([^<>]*)>)? |
| D14d | `scripts/templates/csharp-arch-target.md` | 收大括號不結束「等本體」 | `-k arch_template_csharp_legacy_shape` | 58 passed, 1 failed,紅(第一次沒紅:斷言原本寫「至少 4 次」,收緊成「剛好 5 次」後重跑) | S45:C# 那邊分號、收尾大括號與命名空間宣告都會結束「等本體」的狀態;掃宣告的正規式認得分號  s*<([^<>]*)>)? |
| D15 | `scripts/templates/csharp-arch-target.md` | 讀專案檔照名字連 XML 命名空間找 | `-k arch_template_csharp_rule_shapes` | 344 passed, 8 failed,紅 | S36:all/full/outbox 讀專案檔的參考不看 XML 命名空間、一條 Include 用分號列多個時逐個算  string project, string kind) |
| D16 | `scripts/templates/csharp-arch-target.md` | Include 不用分號拆 | `-k arch_template_csharp_rule_shapes` | 344 passed, 8 failed,紅 | S36:all/full/outbox 讀專案檔的參考不看 XML 命名空間、一條 Include 用分號列多個時逐個算  string project, string kind) |
| D16b | `scripts/templates/csharp-arch-target.md` | 拆出來的空段不濾掉 | `-k arch_template_csharp_rule_shapes` | 344 passed, 8 failed,紅 | S36:all/full/outbox 分號拆出來的每一段去頭尾空白、空段不算(Include 結尾多一個分號不會變成一個空名字)  string project, string  |
| D17 | `scripts/templates/csharp-arch-target.md` | 專案檔註解不提 CS0433 | `-k arch_template_csharp_basic` | 53 passed, 1 failed,紅 | S44:產出專案檔的註解寫明這份是 xunit v2 的寫法、v3 要換哪四處 |
| D17b | `scripts/templates/csharp-arch-target.md` | 專案檔註解不寫 v3 的套件名 | `-k arch_template_csharp_basic` | 53 passed, 1 failed,紅 | S44:產出專案檔的註解寫明這份是 xunit v2 的寫法、v3 要換哪四處 |
| D18 | `scripts/templates/csharp-arch-target.md` | 節點正文不講各棧共用 | `-k arch_template_csharp_legacy_modes` | 5 passed, 1 failed,紅 | S43:節點正文也講舊檔清單各棧共用  跑 `dotnet test` 不會跑到它、也不報錯。 |
| D19 | `scripts/templates/csharp-arch-target.md` | 讀取檔說明改回「只會多豁免」 | `-k arch_template_csharp_legacy_shape` | 58 passed, 1 failed,紅 | S45:讀取檔的說明不再說「多收的名字只會多豁免」(新檔那邊多收會多擋) |
| T1 | 夾具或環境 | 夾具少一支層專案檔 | `-k arch_template_csharp_fixture` | 15 passed, 55 failed,紅 | S46:夾具有 108 支檔,四個層專案的專案檔都在  107 |
| T2 | 夾具或環境 | 夾具少一支檔(檔數與違反樣本) | `-k arch_template_csharp_fixture` | 68 passed, 2 failed,紅 | S46:夾具有 108 支檔,四個層專案的專案檔都在  107 |
| T3 | 夾具或環境 | 設了 LUMOS_ARCH_DOTNET 但找不到 dotnet | `-k arch_template_csharp_fixture LUMOS_ARCH_DOTNET=s45_nested_same` | 70 passed, 2 failed,紅 | LUMOS_ARCH_DOTNET 設了:機器上要找得到 dotnet |
| X1 | `scripts/templates/csharp-arch-target.md`(用 dotnet 實跑看行為) | dotnet:全名不接外層型別 → 巢狀同名情境紅 | `-k arch_template_csharp_fixture LUMOS_ARCH_DOTNET=s45_nested_same LUMOS_TEST_TIMEOUT=0` | 71 passed, 1 failed,紅 | S45:實跑 s45_nested_same_name(new-only:清單外新檔的巢狀型別跟清單上的頂層舊型別同名 → 舊型別照樣豁免、全綠)  rc=1 過 25(期望 27 |
| X2 | `scripts/templates/csharp-arch-target.md`(用 dotnet 實跑看行為) | dotnet:N04 主詞改回整串比對 → 子命名空間的違規沒查到 | `-k arch_template_csharp_fixture LUMOS_ARCH_DOTNET=s42_sub_namespaces_checked LUMOS_TEST_TIMEOUT=0` | 71 passed, 1 failed,紅 | S42:實跑 s42_sub_namespaces_checked(all:子命名空間裡的違規照查(EventHandlers.Orders 自己存檔的處理、Services.Pr |
| X3 | `scripts/templates/csharp-arch-target.md`(用 dotnet 實跑看行為) | dotnet:讀專案檔照名字連 XML 命名空間找 → P02 漏 | `-k arch_template_csharp_fixture LUMOS_ARCH_DOTNET=s36 LUMOS_TEST_TIMEOUT=0` | 71 passed, 1 failed,紅 | S36:實跑 s36_project_file_forms(all:應用專案檔帶 xmlns 並掛 Dapper → P02 紅;基礎設施專案檔一條 Include 用分號列 Ap |
| X4 | `scripts/templates/csharp-arch-target.md`(用 dotnet 實跑看行為) | dotnet:G07 樣式改回寫死到結尾 → Events.V2 誤紅 | `-k arch_template_csharp_fixture LUMOS_ARCH_DOTNET=s42_sub_namespaces_ok LUMOS_TEST_TIMEOUT=0` | 71 passed, 1 failed,紅 | S42:實跑 s42_sub_namespaces_ok(all:六個合規的型別各放在子命名空間(Contracts.Orders、Controllers.V1、Persisten |

沒有逐道改壞的:測試那一邊的 Python 對照版 `_arch_tpl_cs_names_in`(它是判準不是被測物;C# 那邊真的這樣走靠 X1 與情境表的 s45 三列);計劃、筆記、採用文件的文字。

## 沒做與拿不準

- 沒重跑、照席位的實跑結果收:b3、b4 的「dotnet 編不過」(195 到 200 個字的根、`namespace __arglist.Api;`),這次驗的是產生器修前照收、修後擋下;i3 的「整份覆蓋之後 Android 那邊會怎樣」,這次驗的是預覽文字。
- 不帶 `-k` 的全套沒跑。`ruff` 只跑了 CI 那個口徑(`--isolated --target-version py39 --select E9 scripts/lumos`,過)。
- dotnet 實跑那一半不在預設的測試與 CI 裡(要設 `LUMOS_ARCH_DOTNET`);這一輪在本機跑了全部(35 次)與違反那一種(163 次)。
- 型別名抽取還是逐行掃文字的狀態機,這一輪是第二次在它身上補洞(方向寫「判不準」);大括號對不起來退回扁平那條路仍會把巢狀記成頂層,記成殘留(計劃〈漏報〉)。
- 夾具是把 108 支檔打成一支 JSON(避開「每支檔有家」把 `.cs` 當程式檔),夾具裡的 README 仍提到沒收進來的兩支 Python 腳本與當時機器上的絕對路徑,原樣保留。
- 測試的暫存:系統暫存目錄底下有 200 個 `gctl-run-*`,日期多數是 12 月 7 日、分不出哪些是這個會談留的(同時有別的會談在跑),沒有刪。
- `scripts/test_lumos.py` 有改,`anchor approve` 沒做。
