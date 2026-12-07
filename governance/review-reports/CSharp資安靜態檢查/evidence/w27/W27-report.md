# C# 資安靜態檢查草稿 2:最小原型實跑報告

**結論:兩條路都跑得起來。行為測試範本在乾淨時綠、六種違規各自紅且點名端點;分析器那條路「新增資安告警擋、既有不擋」成立。但草稿有三處不成立:範本缺匿名白名單、CA5404 不管簽章、資安證據閘對 Roslyn 報告有一個實跑得出來的假合格。**

工作目錄 `/private/tmp/claude-501/s/634972713162/scratchpad/w27/work`,原始輸出 `/private/tmp/claude-501/s/634972713162/scratchpad/w27/out`(每檔末行是結束碼)。環境:dotnet 9.0.117、主線複本 51b8c7b11。

---

## (a) 端點授權行為測試範本

小專案在 `work/authtpl/`:`src/Api`(JwtBearer 9.0.0)加 `tests/Api.Tests`(xunit 2.9.2、Mvc.Testing 9.0.0、Test.Sdk 17.12.0)。違規用 `-p:Violation=<名>` 編入(`#if` 區塊),不用改檔。

### 測試程式碼(可直接貼,改白名單與命名空間即可)

```csharp
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.AspNetCore.Routing;
using Microsoft.Extensions.DependencyInjection;

namespace Api.Tests;

/// <summary>
/// 端點授權慣例:把應用程式真的啟動起來,列出所有路由端點,逐一看授權中繼資料。
/// 抓的是「少了東西」的錯(忘了掛授權、匿名開多了),靜態規則對這種錯只能猜。
/// 只查「有沒有掛」,不查「掛得對不對」(政策內容、資源層級授權不在這裡)。
/// 應用程式啟動時若會連資料庫或外部服務,先在 WebApplicationFactory 的 ConfigureWebHost 換成測試替身。
/// </summary>
public class EndpointAuthConventionTests : IClassFixture<WebApplicationFactory<Program>>
{
    /// <summary>
    /// 匿名白名單:允許不登入就能打的端點,寫成「方法 路由樣板」。
    /// 新增匿名端點要改這裡,等於多一道人看得到的差異。
    /// </summary>
    private static readonly HashSet<string> AnonymousAllowlist = new(StringComparer.OrdinalIgnoreCase)
    {
        "GET /health",
        "GET /api/public/version",
    };

    private readonly WebApplicationFactory<Program> _factory;

    public EndpointAuthConventionTests(WebApplicationFactory<Program> factory) => _factory = factory;

    private List<RouteEndpoint> Endpoints()
    {
        // 取 Services 會啟動測試主機;端點在主機啟動、路由建好後才列得到
        var endpoints = _factory.Services.GetRequiredService<EndpointDataSource>()
            .Endpoints.OfType<RouteEndpoint>().ToList();
        // 一個端點都沒列到就是沒檢查到,不算綠
        Assert.True(endpoints.Count > 0, "SEC00 一個路由端點都沒列到:檢查空轉(MapControllers / Map* 沒執行?)");
        return endpoints;
    }

    /// <summary>端點的識別字:每個 HTTP 方法一條「方法 /路由樣板」;沒宣告方法的寫 ANY。</summary>
    private static IEnumerable<string> Keys(RouteEndpoint e)
    {
        var route = "/" + (e.RoutePattern.RawText ?? "").TrimStart('/');
        var methods = e.Metadata.GetMetadata<HttpMethodMetadata>()?.HttpMethods;
        return methods is { Count: > 0 } ? methods.Select(m => $"{m} {route}") : new[] { $"ANY {route}" };
    }

    private static string Describe(RouteEndpoint e) => $"{string.Join(",", Keys(e))} ({e.DisplayName})";

    [Fact]
    public async Task SEC01_每個端點都有授權中繼資料或明講匿名()
    {
        var endpoints = Endpoints();
        var fallback = await _factory.Services.GetRequiredService<IAuthorizationPolicyProvider>().GetFallbackPolicyAsync();
        if (fallback is not null) return; // 有後備政策:裸端點也會被擋,這條不用查

        var naked = endpoints
            .Where(e => e.Metadata.GetMetadata<IAuthorizeData>() is null
                     && e.Metadata.GetMetadata<IAllowAnonymous>() is null)
            .Select(Describe).OrderBy(s => s, StringComparer.Ordinal).ToList();

        Assert.True(naked.Count == 0,
            $"SEC01 沒掛授權也沒明講匿名的端點 {naked.Count} 個: {string.Join(" | ", naked)}");
    }

    [Fact]
    public void SEC02_匿名端點都在白名單裡()
    {
        // 只要端點的中繼資料裡有 IAllowAnonymous,授權中介軟體就整個放行,同時掛了 [Authorize] 也一樣
        var offenders = Endpoints()
            .Where(e => e.Metadata.GetMetadata<IAllowAnonymous>() is not null)
            .Where(e => Keys(e).Any(k => !AnonymousAllowlist.Contains(k)))
            .Select(Describe).OrderBy(s => s, StringComparer.Ordinal).ToList();

        Assert.True(offenders.Count == 0,
            $"SEC02 明講匿名但不在白名單的端點 {offenders.Count} 個: {string.Join(" | ", offenders)}");
    }

    [Fact]
    public void SEC03_白名單沒有過期項目()
    {
        // 白名單裡寫了、實際上已經不存在或不再匿名的端點要清掉,免得日後同路由的新端點默默被放行
        var anonymous = Endpoints()
            .Where(e => e.Metadata.GetMetadata<IAllowAnonymous>() is not null)
            .SelectMany(Keys).ToHashSet(StringComparer.OrdinalIgnoreCase);
        var stale = AnonymousAllowlist.Where(k => !anonymous.Contains(k)).OrderBy(s => s, StringComparer.Ordinal).ToList();

        Assert.True(stale.Count == 0,
            $"SEC03 白名單裡有 {stale.Count} 項對不到匿名端點: {string.Join(" | ", stale)}");
    }
}
```

使用前提:
- 最上層語句的 `Program.cs` 結尾要有 `public partial class Program { }`(.NET 9 實跑需要)。
- 測試專案引用 `Microsoft.AspNetCore.Mvc.Testing`。
- 要看到失敗訊息,`dotnet test` 要帶 `--logger "console;verbosity=normal"`;只帶 `-v q` 只印測試名,不印訊息(實跑踩到)。

### 實跑結果

指令:`dotnet test AuthTpl.sln -p:UseSharedCompilation=false [-p:Violation=<名>] --nologo -v q --logger "console;verbosity=normal"`(包在 `work/run-a.sh`)。

| 變體 | 造了什麼 | rc | 紅的測試 | 訊息第一行 |
|---|---|---|---|---|
| clean | 四例都在:最小 API `/me`、控制器 `AdminOrdersController`、群組 `/orders`、白名單 `/health` 與 `PublicController.Version` | 0 | 無(3 過) | — |
| V1 | 最小 API 沒掛授權 | 1 | SEC01 | `SEC01 沒掛授權也沒明講匿名的端點 1 個: GET /naked (HTTP: GET /naked)` |
| V2 | 控制器沒掛 `[Authorize]` | 1 | SEC01 | `SEC01 … 1 個: GET /api/reports/daily (Api.Controllers.ReportsController.Daily (Api))` |
| V3 | 該寫 `orders.MapDelete` 寫成 `app.MapDelete`,漏在群組外 | 1 | SEC01 | `SEC01 … 1 個: DELETE /orders/{id:int} (HTTP: DELETE /orders/{id:int})` |
| V4A | 控制器有 `[Authorize]`,動作加 `[AllowAnonymous]`,不在白名單 | 1 | SEC02 | `SEC02 明講匿名但不在白名單的端點 1 個: GET /api/admin/orders/{id:int} (Api.Controllers.AdminOrdersController.Get (Api))` |
| V4B | 授權群組裡的端點 `.AllowAnonymous()`,不在白名單 | 1 | SEC02 | `SEC02 … 1 個: GET /orders/export (HTTP: GET /orders/export)` |
| NOEP | 所有端點對應拿掉 | 1 | 三支全紅 | `SEC00 一個路由端點都沒列到:檢查空轉(MapControllers / Map* 沒執行?)` |
| FALLBACK | 設後備政策、無違規 | 0 | 無 | — |
| V1+FALLBACK | 設後備政策加裸端點 | 0 | 無(照設計:後備政策會擋) | — |

- 群組底下的 `/orders/`、`/orders/{id}/pay` 在所有變體都沒被點名(群組掛的授權有傳到端點)。
- V4A、V4B 時 SEC01 是綠的。也就是草稿原本那一支檢查(只看「兩種中繼資料都沒有」)抓不到匿名開多了。

官方文件依據:
- `[AllowAnonymous]` 與 `[Authorize]` 並存時後者被忽略(開過原頁,這句講的是 MVC 控制器):<https://learn.microsoft.com/en-us/aspnet/core/mvc/security/authorization/simple>
- 沒有授權中繼資料的端點不套預設政策,除非設後備政策(開過原頁):<https://learn.microsoft.com/en-us/aspnet/core/security/authorization/simple>

---

## (b) 現成分析器那條路

小 repo 在 `work/secrepo/`(獨立 git,10 條分支各代表一個情境)。

### 專案檔設定

```xml
<Project Sdk="Microsoft.NET.Sdk.Web">
  <PropertyGroup>
    <TargetFramework>net9.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
    <AnalysisModeSecurity>All</AnalysisModeSecurity>
  </PropertyGroup>
  <ItemGroup>
    <PackageReference Include="Microsoft.AspNetCore.Authentication.JwtBearer" Version="9.0.0" />
    <PackageReference Include="SonarAnalyzer.CSharp" Version="10.38.0.16364" PrivateAssets="all" />
  </ItemGroup>
</Project>
```

`.lumos/lint-project.json`:

```json
{"cs": ["{LUMOS} dotnet-sarif --project src/SecApi/SecApi.csproj --out-dir {LINT_SARIF_DIR}"]}
```

`ErrorLog` 不用自己寫,`lumos dotnet-sarif` 的注入檔(`_DOTNET_SARIF_TARGETS`)會設成 `<檔>.sarif,version=2.1`。官方文件:預設是版本 1,要 2.1 得明寫(開過原頁):<https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/compiler-options/errors-warnings>。`AnalysisModeSecurity=All` 把該類規則開成建置警告(開過原頁):<https://learn.microsoft.com/en-us/dotnet/core/project-sdk/msbuild-props>

### SARIF 重點欄位(實跑,`work/sarif-base`、`work/sarif-head`)

```
version: 2.1.0
runs[0].tool.driver:
  name: "Microsoft (R) Visual C# Compiler"
  version: "4.12.0-3.25609.5 (14d5ddef)"      ← 草稿寫的版本少了括號那段
  semanticVersion: "4.12.0"
  dottedQuadFileVersion: "4.12.0.0"
  rules: 831 條(S 開頭 460、CA 開頭 309;含 CA5404、S4830)← 載入了哪些規則其實看得到
runs[0].invocations: [{executionSuccessful: true, ruleConfigurationOverrides: [...]}]
results(基準版): S4830 warning file:///…/secrepo/src/SecApi/LegacyClient.cs 行 7
results(新增版): 上面那條 + CA5404 warning file:///…/Program.cs 行 12
```

對照三份報告:

| 專案設定 | `rules` 條數 | 有 S4830 規則 | 有 `invocations` |
|---|---|---|---|
| `AnalysisModeSecurity=All` + Sonar | 831 | 有 | 有 |
| 只有 `AnalysisModeSecurity=All` | 362 | 沒有 | 有 |
| 兩個都沒有 | 362 | 沒有 | **整個鍵不存在** |

Roslyn 原始碼 `SarifV2ErrorLogger.cs`(經抓取工具摘要,沒逐行自己讀):`invocations` 只在有嚴重度覆寫時才寫,`executionSuccessful` 寫死 `true`。上表的實跑與此吻合。

### 新增告警閘:每一步指令與結果

指令一律 `lumos lint-new --diff <起>..<終> --repo secrepo [--json]`(經 `work/lu.sh`,帶齊 dotnet 環境變數)。

| 輸出檔 | 情境 | rc | 狀態 |
|---|---|---|---|
| b01 | 直接跑 `dotnet-sarif`(基準版) | 0 | 報告 1 份、S4830 一條 |
| b02 | **既有告警**:改到有 S4830 的舊檔(行號位移)加一支乾淨端點 | 0 | clean |
| b03 / b05 | **新增資安告警**:`ValidateLifetime = false` | 1 | blocked |
| b06 | 新增告警用 `#pragma warning disable CA5404` 關掉 | 0 | clean,另印提醒 |
| b07 | 同一批改動在專案檔加 `<NoWarn>CA5404</NoWarn>` | 0 | clean,**沒有任何提醒** |
| b08 | 同一批改動把 `AnalysisModeSecurity` 與 Sonar 拿掉 | 0 | clean,**沒有任何提醒** |
| b09 | 首次開分析器,只改 `.csproj` | 0 | no-files(整道沒跑) |
| b10 | 首次開分析器,同時改到有存量告警的舊檔 | 1 | blocked(存量被算成新增) |

擋的原始輸出(b03):

```
擋下:09dd389…..feat-new-alarm 帶進了新的問題(1 條新增告警)(狀態 blocked)
  - src/SecApi/Program.cs:12 [CA5404] TokenValidationParameters.ValidateLifetime should not be set to false as it disables important validation
      放行:lumos lint-waive 644be641b29f8b7e --rule CA5404 --file src/SecApi/Program.cs --note "<為什麼放行>"
rc=1
```

不擋的原始輸出(b02):

```
✓ 09dd389…..feat-no-new 沒有新增的告警(狀態 clean)
rc=0
```

b06 的提醒:

```
提醒:這次新增 1 條被程式內註記關掉的告警(不擋;確認不是為了過閘才關的)
  - src/SecApi/Program.cs:13 [CA5404]
```

b03 那次改動同時加了四行,只有一行被抓:

| 寫法 | 有沒有告警 |
|---|---|
| `ValidateLifetime = false` | CA5404 |
| `RequireSignedTokens = false` | 沒有 |
| `ValidateIssuerSigningKey = false` | 沒有 |
| `o.RequireHttpsMetadata = false` | 沒有 |

官方文件(開過原頁):CA5404 只管 `RequireExpirationTime`、`ValidateAudience`、`ValidateIssuer`、`ValidateLifetime` 四個屬性:<https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca5404>

### 資安證據閘:登記檔怎麼寫才過、哪裡過不了

做法:借主線複本測試檔的合成 repo 夾具(`_SgRepo`,行為、弄壞測試、人審三種證據齊、測試金鑰簽核),加上靜態分析證據,報告用 secrepo 真的建置出來的 SARIF。先在同一行程判九種登記(b13),再對三個 repo 跑真的 `lumos security evidence` 與 `lumos code-loop check`(b15、b16)。

| # | `security-tools.json` 的 name / version | 正式報告 | 宣告規則 | 種類判定 |
|---|---|---|---|---|
| 1 | `SonarAnalyzer.CSharp` / `10.38.0.16364` | 基準版 | CA5404 | invalid:tool_version_mismatch |
| 2 | 編譯器名 / `4.12.0-3.25609.5`(草稿寫法) | 基準版 | CA5404 | invalid:tool_version_mismatch |
| 3 | 編譯器名 / `4.12.0` | 基準版 | CA5404 | invalid:tool_version_mismatch |
| 4 | 編譯器名 / `4.12.0-3.25609.5 (14d5ddef)` | 基準版 | CA5404 | **qualified** |
| 5 | 同 4,沒寫 `coverage_proof` | 基準版 | CA5404 | invalid:coverage_unproven |
| 6 | 同 4 | 有 CA5404 的那版 | CA5404 | failed:finding_unresolved(Program.cs 行 12) |
| 7 | 同 4 | 基準版 | CA5404、S4830 | failed:finding_unresolved(既有的 S4830) |
| 8 | 同 4 | **沒裝 Sonar 的專案** | CA5404、S4830 | **qualified(假合格)** |
| 9 | 同 4 | 完全沒開分析器設定的專案 | CA5404、S4830 | invalid:coverage_unproven |

會過的那一列(情境 4,實跑):

```json
{"name": "Microsoft (R) Visual C# Compiler", "category": "static_analysis",
 "version": "4.12.0-3.25609.5 (14d5ddef)", "install_source": "nuget", "verify": "packages.lock.json",
 "decision_ref": "<節點>#dN", "budget": {"single_sec": 300}, "allowed_targets": ["loopback"],
 "coverage_proof": "sarif_invocation"}
```

證據項要點:`tool` 與 `tool_version` 跟上面逐字相同;`coverage_path` 指 SARIF 自己;`calibration_path` 指一份對每條宣告規則都有命中的 SARIF(我用有 CA5404 的那版);`targets.rules` 列規則代號。

真的指令的結果:

| repo(`work/secev-repos/`) | `security evidence` | `code-loop check` |
|---|---|---|
| A(情境 4 的寫法) | rc 0,C1 整體 sound | rc 0,`安全證據:必驗集合 1 條都 sound 或 excepted` |
| B(登記套件名) | rc 1,`最先要修=invalid:tool_version_mismatch` | rc 1,`安全證據 擋下:C1 [static_analysis] invalid:tool_version_mismatch 證據 reports/roslyn.sarif` |
| C(情境 8 的洞) | rc 0,C1 整體 sound | 沒跑 |

實跑結論:
- **版本要寫 `driver.version` 的全字串,含括號裡那段。** 草稿寫的版本與 `semanticVersion` 都過不了。
- **登記分析器套件名一定過不了。** 報告裡根本沒有套件名與套件版本。
- **假合格(情境 8、repo C):** 宣告要看 S4830,正式報告卻來自沒裝 Sonar 的專案,閘判合格。原因是校準只比 driver 名與版本,兩邊都是同一支編譯器;「零命中」與「規則根本沒載入」分不出來。同理,升降 Sonar 套件版本閘也看不到(這一點是讀碼推的,沒有第二個 Sonar 版本可實跑)。
- **涵蓋證明對 Roslyn 是碰巧過的:** `executionSuccessful` 是寫死的 `true`;而且專案沒有任何嚴重度覆寫時整個 `invocations` 不存在,會被判 coverage_unproven(情境 9)。
- 每個專案一份 SARIF、一項證據只有一個 `path`:多專案方案要每個專案各寫一項(讀碼,沒實跑)。
- 報告裡的路徑是本機絕對路徑(`file:///private/tmp/…`),處置核可的位置雜湊用到它,換機器重收會對不上(讀碼 `_secev_sarif_hit`,沒實跑)。

---

## 要改 lumos 的地方(都沒動主線複本)

| # | 函式 | 差在哪 | 建議 |
|---|---|---|---|
| 1 | `_secev_judge_sarif`、`_secev_sarif_calibration` | 只比 driver 名與版本;宣告的規則沒載入也判合格(情境 8) | 報告的 `tool.driver.rules` 有列規則時,宣告規則不在裡面就判不合格(需新代碼,例如 `sarif_rule_not_loaded`)。Roslyn 報告本來就列出所有載入的規則,資料現成 |
| 2 | `_secev_cov_sarif`(`_SECEV_COVERAGE_READERS["sarif_invocation"]`) | 對 Roslyn 不是真訊號:值寫死、鍵有時不存在 | 新增一種 Roslyn 專用的涵蓋證明,讀 `dotnet-sarif` 已經寫的 `.covered` 清單(看過哪些檔)加上第 1 項的規則清單 |
| 3 | `_secev_sarif_run` | 版本取 `driver.version`,Roslyn 的值帶提交雜湊,難寫難對;分析器套件版本完全不在判定裡 | 文件先寫明;要綁套件版本,得另綁 `packages.lock.json` 或專案檔(可用現有 `bindings`,但閘不會強制) |
| 4 | `_lint_new_project_targets` | 只改 `.csproj` 時整道回 no-files(b09)。`Directory.Build.props`、`.editorconfig` 同理(讀碼推的,沒實跑) | 讓整專案宣告可以列「連帶觸發的檔名樣式」,改到就跑建置 |
| 5 | `_lint_project_settle` 一帶(比對兩版告警) | 同一批改動用 `NoWarn` 或拿掉分析器,新增的壞寫法就不擋、也沒提醒(b07、b08) | 兩版報告的 `driver.rules` 與 `ruleConfigurationOverrides` 做差集,規則消失或被降級時至少提醒;資安類可設成擋 |
| 6 | `_lint_project_keep` | 首次開分析器又改到舊檔,存量被算新增(b10) | 文件寫明「開分析器那一筆只改專案檔、單獨推」;或提供一次性基準 |
| 7 | 技能文件 `skills/csharp-idioms/SKILL.md`〈檢查閘接法〉 | 沒提第 4–6 項 | 補三條「接的時候要知道的事」 |

第 4、5 項合起來的意思:**現在這道閘擋得住「不小心寫出壞寫法」,擋不住「連檢查一起關掉」。**

---

## 草稿不成立或沒講清楚的地方

1. 「取 `EndpointDataSource`,每個路由端點要有 `IAuthorizeData` 或 `IAllowAnonymous`。」
   只有這一條抓不到匿名開多了(V4A、V4B 實跑時這條是綠的)。範本要加白名單檢查;草稿附錄 D 也沒有。
2. 「當照配方在小專案開 `AnalysisModeSecurity=All` 並放入關閉簽章驗證的寫法時,…報告 應 含 CA5404。」(S8)
   CA5404 不管簽章。`RequireSignedTokens = false`、`ValidateIssuerSigningKey = false` 實跑零告警(Sonar 也沒報)。S8 的輸入要改成「關閉有效期驗證」;「關簽章驗證」要列進〈沒檢查的〉,或留給自寫規則 `auth-config-flag-false`。
3. 「driver 名是『Microsoft (R) Visual C# Compiler』、版本是編譯器版本 `4.12.0-3.25609.5`」(T5、預期值表 S6)
   實際是 `4.12.0-3.25609.5 (14d5ddef)`,照草稿登記會判 tool_version_mismatch(情境 2)。
4. 「`_secev_coverage_ok("sarif_invocation")`:Roslyn 過」(T7)與「版本欄綁的是編譯器版本,升分析器套件它不會變;套件版本靠專案檔鎖」
   過是有條件的(要有嚴重度覆寫),而且值是寫死的。後半句只講了版本,沒講更嚴重的後果:規則沒載入也會合格(情境 8)。範圍 5 寫「程式不改」,但這個洞不改程式補不起來。
5. 「新增告警閘只擋新增的,不擋存量」
   首次開分析器那一筆若同時改到舊檔,存量會擋(b10);只改專案檔則整道不跑(b09)。配方要寫明怎麼分提交。
6. 「這是真正會擋的那一道」(機制①)
   對不小心成立;同一批改動關規則或拿掉分析器就不擋(b07、b08)。〈實務隱患〉的漏報段沒列這條。
7. 「有後備政策(`GetFallbackPolicyAsync()` 不為 null)時裸端點可過。」
   行為實跑成立(V1+FALLBACK 綠)。但沒講這時匿名端點是唯一的缺口,白名單檢查更要緊。
8. 「範本只是文件片段,專案自己貼進測試專案。」
   沒講三個前提:`public partial class Program`、看訊息要帶詳細輸出的記錄器、白名單要專案自己填。
9. S10 的預期「`Assert.NotEmpty` 失敗」
   方向成立(NOEP 實跑紅),但預設訊息不說明原因;我的範本改成自訂訊息 SEC00。

---

## 沒做、沒測的

- 人審簽核是夾具用測試金鑰自動簽的,沒走真人簽章流程;「登記到判定」是在合成 repo 上跑,不是在 secrepo 自己寫護欄與 Verification 筆記。
- `code-loop check` 只跑 A、B 兩個 repo;假合格那個(C)只跑了 `security evidence`。
- 沒測 `TreatWarningsAsErrors`、多專案方案、多目標框架、離線還原失敗。
- 沒測 Sonar 不同版本之間的校準比對(快取裡只有一版,沒下載第二版)。
- 沒測 SecurityCodeScan(這次只裝 Sonar)。
- 沒測 `.editorconfig` 把規則降級、`Directory.Build.props` 改動(第 4 項的延伸是讀碼推的)。
- 沒測 xunit v3、Razor Pages、gRPC、SignalR 端點在範本裡的樣子。
- 沒實際發 HTTP 請求驗證 V4A 真的不用登入就 200(依據是官方文件那句)。
- Roslyn 原始碼那段是抓取工具的摘要,沒有自己逐行讀。
- 沒跑 `test_lumos.py` 的任何測試(只匯入它的夾具類別)。

---

## 收尾

刪掉的(都是字面絕對路徑,刪前 `lsof +D` 為 0):
- `work/authtpl/src/Api/{bin,obj}`、`work/authtpl/tests/Api.Tests/{bin,obj}`、`work/secrepo/src/SecApi/{bin,obj}`
- `work/t`(我設的暫存區:dotnet 暫存、九個情境的合成 repo)
- 主線複本的 `scripts/__pycache__`:匯入測試檔時產生的,是我造成的副作用,已刪;複本 `git status` 乾淨。

留下的:
- `/private/tmp/claude-501/s/634972713162/scratchpad/w27/work/authtpl/`:(a) 範本原始碼
- `/private/tmp/claude-501/s/634972713162/scratchpad/w27/work/secrepo/`:(b) 小 repo,10 條分支
- `/private/tmp/claude-501/s/634972713162/scratchpad/w27/work/sarif-base`、`sarif-head`、`sarif-caonly`、`sarif-noanalyzer`:四份真的 SARIF 與涵蓋清單
- `/private/tmp/claude-501/s/634972713162/scratchpad/w27/work/secev-repos/A`、`B`、`C`:證據閘三個情境的 repo(含丟棄式測試金鑰)。它們從 `work/t/gctl-sg-*` 搬過來,所以 `out/b14` 裡印的路徑是舊的。
- `/private/tmp/claude-501/s/634972713162/scratchpad/w27/work/run-a.sh`、`lu.sh`、`secev_run.py`、`secev_full.py`:重跑用的腳本(兩支 py 把暫存指到已刪的 `work/t`,重跑前要先建)
- `/private/tmp/claude-501/s/634972713162/scratchpad/w27/out/`:28 個輸出檔(a-*.txt 9 個、b01–b16)

全域 NuGet 快取:這次用的套件版本(Sonar 10.38.0.16364、JwtBearer 9.0.0、Mvc.Testing 9.0.0、xunit 2.9.2、runner 2.8.2、Test.Sdk 17.12.0)事前都已在 `~/.nuget/packages`,還原沒報錯;有沒有額外拉下遞移相依套件我沒逐一比對。系統暫存區沒有留下我的東西。

## 編排者抽驗補記(不是子代理寫的)

親手重跑的,都跟報告一致:

- **(a) 範本**:clean rc 0;V1 rc 1 紅 SEC01 點名 `GET /naked`;V4B rc 1 紅 SEC02 點名 `GET /orders/export`。
- **(b) 新增告警閘**:既有告警那條分支 rc 0 clean;新增 `ValidateLifetime = false` 那條 rc 1 擋下、點名 Program.cs 第 12 行 CA5404;專案檔加 NoWarn 那條 rc 0 clean、沒有提醒。
- **SARIF 欄位**:自己讀檔——driver 名是編譯器、版本 `4.12.0-3.25609.5 (14d5ddef)`;有 Sonar 的 831 條規則且有 invocations;沒開分析器的 362 條、沒有 invocations。
- **假合格(情境 C)**:重跑 `security evidence` rc 0、整體 sound、靜態分析那項 qualified;同時自己讀它的正式報告只有 362 條規則、不含 S4830,而登記(Verification 筆記)有宣告 S4830。洞成立。
- **沒抽的**:V2、V3、V4A、NOEP、FALLBACK;pragma、拿掉分析器、首次開分析器兩種;九種登記的其餘八種;`code-loop check` A、B。
- 我的輸出在 `spot/`(mine- 開頭);抽驗留下的 bin、obj 與暫存夾已刪。我第一次把情境 C 的路徑給錯(少一層),得到「找不到 git 專案根目錄」,是我的操作錯。
