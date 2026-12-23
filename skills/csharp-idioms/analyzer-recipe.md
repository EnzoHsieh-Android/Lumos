# C# 分析器配方(csharp-idioms 的參考檔)

這支是 `SKILL.md`〈機檢接線〉的完整內容:照抄用的三支檔、接完怎麼自己驗、為什麼這樣配、抓得到與抓不到什麼、降掉了哪些規則。`SKILL.md` 只留硬規則與指路;要替專案接分析器、升分析器版本、或看不懂某條規則為什麼沒報時讀這裡。資安類的分析器(SDK 內建安全規則、Sonar)不在這支,在 `security.md`〈資安分析器配方〉;四段資安掃描在 `security-scans.md`。

目錄:

- 〈配方〉:套件、禁用清單、嚴重度三支檔,加一步「接完自己驗一次」。
- 〈為什麼這樣配〉:等級、警告當錯誤、版本、非 C# 專案四件事的依據。
- 〈抓得到與抓不到〉:每一類想防的事由哪條規則抓、哪些沒有現成規則。
- 〈降掉哪些〉:原廠預設會報、配方關掉或降成建議級的規則與理由。

實測範圍(2026-12-08,[[Verification/2026-12-09_CSharp分析器配方實跑]]):一個真實開源專案(用中央套件管理,10 個 C# 專案加 1 個 docker-compose 專案)與一個自建的最小多專案方案(中央套件管理與否各一份),.NET SDK 9.0.117 與 10.0.302 各跑一次,四種組合每條規則報的位置相同。這裡只替這幾種形狀講話;別的形狀靠〈接完自己驗一次〉自己確認。

## 配方

### 一、套件

版本要釘死,不寫浮動版本(`*`)。沒用中央套件管理的專案,放進離專案最近的那一份 `Directory.Build.props`(通常就是根目錄那一份;MSBuild 從專案資料夾往上找,找到第一份就停、不會再往上讀,子資料夾另有一份時要放進那一份,或讓那一份匯入上層的;`Directory.Packages.props` 同理):

```xml
<Project>
  <PropertyGroup>
    <!-- Meziantou 整包先關,只開 .editorconfig 點名的那幾條(它預設開一百多條,多數是風格) -->
    <MeziantouAnalysisMode>None</MeziantouAnalysisMode>
  </PropertyGroup>
  <!-- 條件:只套 C# 專案;方案裡的 docker-compose.dcproj 這類專案吃到套件參照會還原失敗 -->
  <ItemGroup Condition="'$(MSBuildProjectExtension)' == '.csproj'">
    <PackageReference Include="Microsoft.CodeAnalysis.BannedApiAnalyzers" Version="5.6.0" PrivateAssets="all" />
    <PackageReference Include="Microsoft.VisualStudio.Threading.Analyzers" Version="18.12.1" PrivateAssets="all" />
    <PackageReference Include="AsyncFixer" Version="2.1.0" PrivateAssets="all" />
    <!-- SDK 9 以下最高只能 3.0.323,見〈為什麼這樣配〉的版本那一條 -->
    <PackageReference Include="Meziantou.Analyzer" Version="3.0.323" PrivateAssets="all" />
    <AdditionalFiles Include="$(MSBuildThisFileDirectory)BannedSymbols.txt" />
  </ItemGroup>
</Project>
```

用中央套件管理的專案(根目錄有 `Directory.Packages.props`):`Directory.Build.props` 只留整包先關與接禁用清單那一行,四個套件改寫進 `Directory.Packages.props`(一樣只讀離專案最近的那一份:子資料夾另有一份時,套件版本要寫進那一份)。`Directory.Build.props`:

```xml
<Project>
  <PropertyGroup>
    <MeziantouAnalysisMode>None</MeziantouAnalysisMode>
  </PropertyGroup>
  <ItemGroup Condition="'$(MSBuildProjectExtension)' == '.csproj'">
    <AdditionalFiles Include="$(MSBuildThisFileDirectory)BannedSymbols.txt" />
  </ItemGroup>
</Project>
```

`Directory.Packages.props`,加在 `</Project>` 前面:

```xml
<ItemGroup Condition="'$(MSBuildProjectExtension)' == '.csproj'">
  <GlobalPackageReference Include="Microsoft.CodeAnalysis.BannedApiAnalyzers" Version="5.6.0" />
  <GlobalPackageReference Include="Microsoft.VisualStudio.Threading.Analyzers" Version="18.12.1" />
  <GlobalPackageReference Include="AsyncFixer" Version="2.1.0" />
  <GlobalPackageReference Include="Meziantou.Analyzer" Version="3.0.323" />
</ItemGroup>
```

### 二、禁用清單

根目錄新增 `BannedSymbols.txt`(一行一個,分號後面是告警時印出來的話):

```text
P:System.DateTime.Now;用注入的 TimeProvider.GetUtcNow()(或至少 DateTime.UtcNow);本地時鐘受機器時區影響、測試不能控制
P:System.DateTime.Today;用注入的 TimeProvider 取 UTC 再換成業務時區的日期
P:System.DateTimeOffset.Now;用注入的 TimeProvider.GetUtcNow()
```

### 三、嚴重度

接在專案 `.editorconfig` 最後面:

```ini
[*.cs]
# 時間:禁本地時鐘(清單在 BannedSymbols.txt)
dotnet_diagnostic.RS0030.severity = warning
# 金額:浮點轉 decimal
dotnet_diagnostic.MA0245.severity = warning
# 字串比較與文化
dotnet_diagnostic.CA1305.severity = warning    # 數字、日期轉字串或解析沒帶文化
dotnet_diagnostic.CA1309.severity = warning    # string.Compare/Equals 沒指定 Ordinal
dotnet_diagnostic.CA1310.severity = warning    # StartsWith/EndsWith/IndexOf 沒帶比較方式
dotnet_diagnostic.CA1311.severity = warning    # ToUpper/ToLower 沒帶文化
# 取消權杖
dotnet_diagnostic.CA2016.severity = warning    # 手上有權杖卻沒往下傳
# 非同步
dotnet_diagnostic.VSTHRD002.severity = warning # 同步等結果(.Result/.Wait())
dotnet_diagnostic.VSTHRD100.severity = warning # async void 方法
dotnet_diagnostic.VSTHRD101.severity = warning # async void 委派
dotnet_diagnostic.VSTHRD110.severity = warning # 非同步呼叫的結果沒人看
dotnet_diagnostic.VSTHRD114.severity = warning # 回傳 Task 的方法回 null
dotnet_diagnostic.AsyncFixer02.severity = warning # async 方法裡的阻塞呼叫
dotnet_diagnostic.AsyncFixer03.severity = warning # async void
dotnet_diagnostic.AsyncFixer04.severity = warning # using 還沒結束就把沒等完的 Task 丟出去
dotnet_diagnostic.MA0100.severity = warning    # 同上(資源釋放前沒等完)
dotnet_diagnostic.CA1849.severity = warning    # 有 async 版就用
dotnet_diagnostic.CA1851.severity = warning    # 重複列舉
dotnet_diagnostic.CA2012.severity = warning    # ValueTask 用法
# 降掉的雜訊(理由見〈降掉哪些〉)
dotnet_diagnostic.VSTHRD200.severity = suggestion
dotnet_diagnostic.VSTHRD111.severity = none
dotnet_diagnostic.VSTHRD103.severity = suggestion
dotnet_diagnostic.AsyncFixer01.severity = suggestion
dotnet_diagnostic.MA0032.severity = suggestion
```

### 接完自己驗一次

**必做。** 在任一支正式碼暫時加一行 `double x = 0.1; var d = (decimal)x + DateTime.Now.Day;`,`dotnet build` 要同時看到 `RS0030` 與 `MA0245` 兩條警告,看到就把那一行刪掉。照下表判讀(四種情況在 SDK 9 的最小專案各做過一次,2026-12-09):

| 建置看到什麼 | 代表 | 怎麼分、怎麼修 |
|---|---|---|
| `RS0030` 與 `MA0245` 都有 | 接好了 | 把探針那一行刪掉 |
| 只有 `RS0030` | 兩種可能:嚴重度片段漏了 `[*.cs]` 那一行(沒有區段標頭的設定行不會套到 `.cs` 檔),或 Meziantou 沒有載入(見〈為什麼這樣配〉的版本那一條) | 先看 `.editorconfig`:片段第一行要是 `[*.cs]`。標頭漏掉時 CA 開頭那幾條也一起不報,降掉的 VSTHRD200 反而以警告出現;Meziantou 沒載入時其他規則照常,只少 MA 開頭的 |
| 只有 `MA0245` | 禁用清單沒接上:`Directory.Build.props` 少了 `AdditionalFiles` 那一行,或那一行不在這個專案吃得到的檔裡 | 補上那一行。檔名打錯或 `BannedSymbols.txt` 不存在是另一種樣子:建置直接失敗(`error CS2001`) |
| 兩條都沒有 | 套件沒套到這個專案 | 看 `Directory.Build.props`(或 `Directory.Packages.props`)在不在這個專案的上層目錄、中間有沒有另一份更近的同名檔把它蓋掉(只讀最近的一份)、那一組的條件有沒有寫錯 |

要讓這些規則在推送前真的擋,照 `SKILL.md`〈檢查閘接法〉那一節接;只調嚴重度不接閘,等於只有 IDE 與 CI 看得到。接分析器的那一筆提交只改專案檔與設定檔、不要夾程式碼(理由同 `security.md`〈資安分析器配方〉「首次開分析器那一筆」那一條)。

## 為什麼這樣配

- **等級一律 warning,不設 error。** 推送前的新增告警閘把改動前、現在兩版各建置一次,只擋這次新增的 warning 以上告警(同一條規則、同一支檔、同一段程式算同一條,照出現次數比),既有違規不會擋。設成 error 的話,既有程式只要有一條違規那個專案就編不過,依賴它的專案連帶沒有報告(實跑:既有程式有一處 `async void`,整個方案編不過)。
- **專案開了「警告當錯誤」(`TreatWarningsAsErrors`)時**,上面每一條都會變成建置錯誤(最小方案實測:25 個錯,其中 23 個是配方點名的規則)。把點名的規則代號列進 `<WarningsNotAsErrors>` 就維持警告(實測:那 23 個回到警告);字面寫法是 `$(WarningsNotAsErrors);代號;代號`,一定要帶上既有值——這個寫法與「專案檔單純賦值會把上層的排除整組蓋掉」的坑只在一處講完整:`security.md`〈資安分析器配方〉「專案有 `TreatWarningsAsErrors` 時」那一條,照那一條寫。`CodeAnalysisTreatWarningsAsErrors=false` 只管 CA 開頭的,不夠(實測:VSTHRD、MA、AsyncFixer 的仍是錯)。
- **版本。** 中央套件管理不收浮動版本(寫 `*` 還原就失敗,NU1011;兩套 SDK 都實測),所以一律釘版本。Meziantou.Analyzer 從 3.0.324 起只支援 SDK 10 帶的編譯器(Roslyn 5;官方 3.0.324 發行說明:Drop support for Roslyn 4.x, keep Roslyn 5.0+):在 SDK 9 以下裝 3.0.324 之後的版本,它整包不作用,建置照樣成功、沒有任何警告或錯誤訊息(實測:3.0.344 在 SDK 9 一條 MA 告警都沒有,在 SDK 10 正常)。3.0.323 兩邊都能用;專案確定只用 SDK 10 以上才換新版,換完重做〈接完自己驗一次〉。另外三個套件釘的是 2026-12-08 查到的最新穩定版(2026-12-09 重查沒變)。
- **非 C# 專案。** 方案裡有 `docker-compose.dcproj` 這類專案時,沒有那個「只套 `.csproj`」的條件,還原會失敗(SDK 9 報 `Invalid restore input`,SDK 10 另外還報 NU1105;四種組合都實測)。
- **Meziantou 用「整包先關、點名才開」。** 套件自己附了這個開關(`MeziantouAnalysisMode`)。它預設開一百多條、多數是風格;真實專案上它的預設告警有 302 條。另外兩包規則少,用逐條降級。
- **代價。** 真實專案接上後既有程式多出 45 條警告(原本 5 條)、0 條錯誤;一次建置大約多五、六秒,新增告警閘(兩版各建置一次)大約多十秒。量的時候機器很忙,同一輪裡接上前後的差距從 4.3 到 9.4 秒都有(兩套 SDK 各三輪),秒數只當量級看。

## 抓得到與抓不到

| 想防的事 | 誰抓 | 抓不到的 |
|---|---|---|
| 用本地時鐘(`DateTime.Now`、`DateTime.Today`、`DateTimeOffset.Now`) | RS0030 | `new DateTime(2026, 1, 1)` 這種沒指定 `Kind` 的建構 |
| 金額用浮點 | MA0245(浮點轉 `decimal` 的那一步) | 屬性或欄位直接宣告成 `double`/`float`、浮點互比相等——沒有現成規則,靠審查;MA0245 不分是不是金額,比例換算也會報 |
| 字串比較沒帶比較方式、轉大小寫或數字轉字串沒帶文化 | CA1305、CA1309、CA1310、CA1311 | — |
| 手上有取消權杖沒往下傳 | CA2016 | **方法或端點自己沒收權杖**(R5 說的另一半)——沒有可以當閘的規則,見〈降掉哪些〉的 MA0032 |
| `async void`、同步等結果、少了 `await`、回傳 Task 的方法回 null、資源釋放前沒等完 | VSTHRD100/101、AsyncFixer03、VSTHRD002、CS4014(編譯器)、VSTHRD114、MA0100 | R1、R2、R7 這類要看整條呼叫鏈的 |

沒有專門實測的:CA1849、CA1851、CA2012、VSTHRD110、AsyncFixer02 五條沿用舊配方,最小方案沒有替它們寫壞例;真實專案上 CA1849 報 16 條、CA1851 報 2 條,沒有逐條判真假。AsyncFixer04 對「資源釋放前沒等完」的壞例沒報,那一個是 MA0100 報的。

`SKILL.md` R3–R5 的機檢欄另外提到 MA0134、MA0022、MA0040、MA0079、MA0080 五條,配方沒點名:Meziantou 整包先關之後它們不會報(2026-12-09 最小專案實測,照抄配方時五條都沒出現)。要用就在 `.editorconfig` 的 `[*.cs]` 底下自己加一行 `dotnet_diagnostic.<代號>.severity = warning`:同一個最小專案加開之後 MA0022、MA0040、MA0079 有報,MA0134、MA0080 對那一份壞例沒報(沒查原因)。這五條在真實專案會多出幾條既有告警沒有量過,所以不放進配方;MA0040 跟 CA2016 報的是同一件事。

## 降掉哪些

| 規則 | 原廠預設 | 處置 | 理由 |
|---|---|---|---|
| MA0004(要加 `ConfigureAwait(false)`) | 開、warning | 關(隨 `MeziantouAnalysisMode=None`) | 跟 R12 相反;真實專案既有程式 145 條,佔 Meziantou 預設告警近一半 |
| Meziantou 其餘預設開的規則(MA0048 檔名要等於型別名、MA0016 集合要用抽象型別、MA0006、MA0011、MA0074 等) | 開、warning | 關(同上) | 風格類,或跟 CA1305/CA1310/CA1311 報同一件事;真實專案既有程式整包共 302 條 |
| VSTHRD111(要加 `ConfigureAwait`) | 官方頁寫不顯示 | 關 | 跟 R12 相反;五包全開時它報在對的寫法 |
| VSTHRD200(非同步方法名要 `Async` 結尾) | 開、warning | suggestion | 命名風格;真實專案 103 條 |
| VSTHRD103 | 開、warning | suggestion | 跟 CA1849 同一件事,留一條 |
| AsyncFixer01(多餘的 `async`/`await`) | 開、warning | suggestion | 屬偏好;最小方案它報在對的寫法 |
| MA0032(呼叫時沒給取消權杖,不管手上有沒有) | 不報 | suggestion | 啟動程式、種子資料、前端互通這些本來就沒有權杖的地方都會中(真實專案正式碼 28 條、測試碼 68 條);而且實跑時新寫的「端點沒收權杖」它沒報(原因沒查出來) |

可以另外加開、但預設不放的:SonarAnalyzer.CSharp 的 S6562(`DateTime` 沒指定 `Kind`)與 S1244(浮點互比相等)補得到上表兩個洞,在 SDK 9 也正常運作;但整包預設在真實專案多出 196 條既有告警、沒有「整包先關」的開關,要用得逐條關,而且它的 S6354、S6566 會把 `DateTime.UtcNow` 也報出來。

## 審查常挑的三類（對照 lumos 審查帳）
lumos 審查帳裡反覆出現、可以機械抓的三類（2026-12-22 統計，[[Projects/審查發現收成檢查規則_計劃]]）。C# 這邊只指到既有做法，不另寫一份：
- **另寫一套**（專案已有共用函式，卻直接呼叫原始 API）：本檔開頭既有的 BannedApiAnalyzers 配方（`RS0030`），在 `BannedSymbols.txt` 列原始 API 並寫該用哪個共用函式。
- **路徑包含**：先 `Path.GetFullPath` 正規化，比較對象補上 `Path.DirectorySeparatorChar` 再 `StartsWith(…, StringComparison.Ordinal)`（另判兩者相等），不然 `/a/repo-other` 會被當成在 `/a/repo` 裡。業界對應：CodeQL `cs/zipslip`（https://codeql.github.com/codeql-query-help/csharp/cs-zipslip/ ，未在本機實跑核對）。
- **JSON 沒驗形狀**：用 System.Text.Json 反序列化成型別（record／class，必要欄位標 `required`），欄位型別不對或少了 `required` 欄位在邊界就丟 `JsonException`；但整份內容是 `null` 時 `Deserialize<T>` 回 `null`、不丟例外，接著要判 null（開了 nullable 時編譯器以 CS8602 提醒；代碼審在 .NET 9 實跑過）；不要拿 `JsonDocument` 一路 `GetProperty` 取值（架構層：讓沒驗形狀的寫法寫不出來）。
