# C# 行為測試範本

型錄 [`checks-catalog.md`](checks-catalog.md)〈資安涵蓋〉節「誰抓」欄寫「範本 T<n>」的列,是「長相看不出錯、要把應用程式跑起來才知道」的檢查。這份檔放那些測試範本:一組一節,標題 `## T<n> <名稱>`,型錄用「範本 T<n>」指過來(放法比照 Kotlin 的 `skills/kotlin-idioms/test-templates.md`;[[Projects/CSharp資安靜態檢查_計劃]] 範圍 3)。目前 T1、T2 是這一類;之後再有 C# 的行為測試範本就接著往下編號。

T3 是另一類:它不是資安檢查、型錄不會指過來,是 [`performance.md`](performance.md)〈照假設檔寫查詢預算〉指過來的例子與指令細節(長例子放這裡)。T4 也不是資安範本:它是 C# 檢核題 `cs-ledger`、`cs-recon` 的題目原文指過來的帳本與對帳性質測試。T5 也不是:它是並行請求的回應歸類寫法,專案筆記參考文件〈併發測試怎麼寫才咬得住〉與技能檔指過來。

範本要專案自己貼進測試專案、接進自己的測試流程才有用;工具不檢查它在不在、有沒有人跑。

目錄:

- 〈T1 端點授權〉
- 〈T2 資源擁有者(甲讀不到乙的資料)〉
- 〈T3 照假設檔寫查詢預算〉
- 〈T4 帳本與對帳的性質測試〉
- 〈T5 並行請求的回應歸類〉

## T1 端點授權

把應用程式真的啟動起來、列出所有路由端點,逐一看授權中繼資料。抓的是「少了東西」的錯(忘了掛授權、匿名開多了),靜態規則對這種錯只能猜。只查「有沒有掛」,不查「掛得對不對」(政策內容、資源層級授權不在這裡);只看中繼資料,不發請求。

四支檢查(SEC00–SEC03 是印在失敗訊息上的標籤,不是規則包的告警代號):

- **SEC00 空轉防呆**:一個路由端點都沒列到就紅。它寫在共用的取端點函式裡,所以沒端點時三支測試全紅。
- **SEC01 沒掛授權**:每個路由端點要有授權中繼資料(`IAuthorizeData`)或明講匿名(`IAllowAnonymous`)。設了後備政策時這支不查(裸端點本來就會被擋)。
- **SEC02 匿名白名單**:明講匿名的端點,它的識別字要在白名單裡。設了後備政策時這支照查——那時匿名端點是唯一的缺口。同一支裡先查一件事:含匿名端點的識別字被兩個以上的端點共用就紅。
- **SEC03 白名單過期**:白名單裡每一項都要對得到一個現存的匿名端點,免得日後同路由的新端點默默被放行。

端點的識別字:每個 HTTP 方法一條「方法 /路由樣板」,沒宣告方法的寫 `ANY`;控制器動作再接「 [控制器.動作]」。例:`GET /health`、`GET /api/public/version [Public.Version]`、`ANY /{controller=Home}/{action=Index}/{id?} [Home.Index]`。接控制器與動作名是因為傳統路由(`MapControllerRoute`)下每個動作的路由樣板文字相同、也沒有方法,不接就分不出誰是誰。只用來產生連結、請求比對不到的端點不算。

使用前提(四個,少一個就跑不起來或看不到結果):

1. 被測專案用最上層語句時,`Program.cs` 結尾要有 `public partial class Program { }`;測試專案引用 `Microsoft.AspNetCore.Mvc.Testing`。
2. 要看到失敗訊息,`dotnet test` 要帶 `--logger "console;verbosity=normal"`。
3. 白名單要專案自己填,填的是端點的識別字;測試紅的時候訊息會把識別字印出來,照抄即可。範本裡那兩項只是例子。
4. 識別字相同而有匿名端點的形狀範本不支援,會直接紅(SEC02 報「共用同一個識別字」):同方法同樣板註冊兩個端點、靠請求標頭或查詢字串分版本;不同區域裡同名的控制器動作。專案要用就自己改 `Keys`,接上分得開的東西(區域名、版本)。識別字相同但都掛授權的不管。

另外:應用程式啟動時會連資料庫或外部服務的,先在 `WebApplicationFactory` 的 `ConfigureWebHost` 換成測試替身。範本要專案自己貼進測試專案、接進自己的測試流程才有用;工具不檢查它在不在、有沒有人跑(型錄〈資安涵蓋〉的〈沒檢查的〉有同一句)。日後改了識別字的格式,照舊格式填的白名單會讓 SEC02、SEC03 一起紅,照訊息重填。

範本(xUnit;命名空間與白名單換成專案自己的):

```csharp
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc.Controllers;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.AspNetCore.Routing;
using Microsoft.Extensions.DependencyInjection;
using Xunit;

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
    /// 匿名白名單:允許不登入就能打的端點,寫成端點的識別字(見 Keys;測試紅的時候訊息會印出來,照抄即可)。
    /// 新增匿名端點要改這裡,等於多一道人看得到的差異。
    /// </summary>
    private static readonly HashSet<string> AnonymousAllowlist = new(StringComparer.OrdinalIgnoreCase)
    {
        "GET /health",
        "GET /api/public/version [Public.Version]",
    };

    private readonly WebApplicationFactory<Program> _factory;

    public EndpointAuthConventionTests(WebApplicationFactory<Program> factory) => _factory = factory;

    private List<RouteEndpoint> Endpoints()
    {
        // 取 Services 會啟動測試主機;端點在主機啟動、路由建好後才列得到
        var endpoints = _factory.Services.GetRequiredService<EndpointDataSource>()
            .Endpoints.OfType<RouteEndpoint>()
            // 傳統路由(MapControllerRoute)會多一個只用來產生連結、請求比對不到的端點,它沒有授權中繼資料也打不到,不算
            .Where(e => e.Metadata.GetMetadata<ISuppressMatchingMetadata>()?.SuppressMatching != true)
            .ToList();
        // 一個端點都沒列到就是沒檢查到,不算綠
        Assert.True(endpoints.Count > 0, "SEC00 一個路由端點都沒列到:檢查空轉(MapControllers / Map* 沒執行?)");
        return endpoints;
    }

    /// <summary>
    /// 端點的識別字:每個 HTTP 方法一條「方法 /路由樣板」,沒宣告方法的寫 ANY;控制器動作再接「 [控制器.動作]」。
    /// 傳統路由(MapControllerRoute)下每個動作的路由樣板文字都一樣、也沒有方法,不接控制器與動作名就分不出誰是誰。
    /// </summary>
    private static IEnumerable<string> Keys(RouteEndpoint e)
    {
        var route = "/" + (e.RoutePattern.RawText ?? "").TrimStart('/');
        var action = e.Metadata.GetMetadata<ControllerActionDescriptor>();
        var who = action is null ? "" : $" [{action.ControllerName}.{action.ActionName}]";
        var methods = e.Metadata.GetMetadata<HttpMethodMetadata>()?.HttpMethods;
        return methods is { Count: > 0 } ? methods.Select(m => $"{m} {route}{who}") : new[] { $"ANY {route}{who}" };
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
        var endpoints = Endpoints();

        // 白名單靠識別字認端點:匿名端點的識別字跟別的端點相同時,白名單一項會同時放行好幾個,先讓它紅
        var shared = endpoints
            .SelectMany(e => Keys(e).Select(k => (Key: k, Endpoint: e)))
            .GroupBy(x => x.Key, StringComparer.OrdinalIgnoreCase)
            .Where(g => g.Select(x => x.Endpoint).Distinct().Count() > 1
                     && g.Any(x => x.Endpoint.Metadata.GetMetadata<IAllowAnonymous>() is not null))
            .Select(g => $"{g.Key} x{g.Select(x => x.Endpoint).Distinct().Count()}").OrderBy(s => s, StringComparer.Ordinal).ToList();

        Assert.True(shared.Count == 0,
            $"SEC02 匿名端點跟別的端點共用同一個識別字(白名單分不出誰,這種形狀範本不支援) {shared.Count} 組: {string.Join(" | ", shared)}");

        // 只要端點的中繼資料裡有 IAllowAnonymous,授權中介軟體就整個放行,同時掛了 [Authorize] 也一樣
        var offenders = endpoints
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

沒試過的:區域(Area)、同名多載的動作、Razor Pages、gRPC、SignalR 端點。

## T2 資源擁有者(甲讀不到乙的資料)

把應用程式真的啟動起來,用兩個身分打同一組端點:甲建一筆資料,乙拿那一筆的網址去讀、改、刪,都要被拒,而且被拒之後資料不能變;乙的列表裡不能出現甲的資料;甲自己多送一個擁有者欄位,也不能把資料改到別人名下。抓的是「掛了授權(要登入)但沒檢查這一筆是誰的」——T1 只看有沒有掛授權,看不出這種錯;掃描工具的報告也當不了證據(CodeQL 有兩支啟發式查詢,只認控制器、只能當線索,見 `security-scans.md`〈這份證據沒涵蓋什麼〉),因為程式本身沒有任何「危險寫法」,只是少了一句比對。只驗範本裡列出的那一組端點與那一種資料;沒列的端點等於沒驗。

六支檢查(OWN00–OWN05 是測試方法名開頭的標籤,不是規則包的告警代號;失敗時看是哪一支方法紅):

- **OWN00 防呆**:甲讀自己的資料要 200 且內容對得上;沒登入的要 401。少了這支,端點整組壞掉(一律回 404)時下面四支會全綠。
- **OWN01 讀**:乙讀甲的那一筆要被拒,回應內容裡不能有甲的資料。
- **OWN02 改**:乙改甲的那一筆要被拒;之後甲再讀,內容要跟原來一樣。
- **OWN03 刪**:乙刪甲的那一筆要被拒;之後甲再讀,資料要還在。
- **OWN04 列表**:乙讀列表要 200,內容裡不能有甲的資料。
- **OWN05 夾帶欄位**:甲建立與修改自己的資料時多送一個擁有者欄位,之後這一筆要還在甲名下(甲讀得到)。抓的是「請求直接綁實體」:這種寫法下前五支全綠(實測),因為擁有者比對還在,只是擁有者可以被請求改掉。寫法見 `security.md`〈請求不直接綁實體〉。

「被拒」收 404 或 403 兩種,取捨要專案自己定,定了就把範本裡 `Rejected` 那個清單收成一個:

- **回 404(當成不存在)**:乙分不出「沒有這一筆」與「有但不是你的」,猜編號探不出哪些編號有資料。代價是排查時看不出是權限問題。編號可猜(流水號)或資料存在本身就是敏感資訊時用這個。
- **回 403(明講沒權限)**:用戶端與排查都清楚。代價是等於告訴對方這個編號存在。

使用前提(七個,少一個就跑不起來或驗不到東西):

1. 被測專案用最上層語句時,`Program.cs` 結尾要有 `public partial class Program { }`;測試專案引用 `Microsoft.AspNetCore.Mvc.Testing`(跟 T1 同一條)。
2. 被測程式認使用者要走標準的身分聲明(範本給的是 `ClaimTypes.NameIdentifier`)。專案用別的聲明名稱、或另外要角色與租戶聲明才進得了端點的,在假身分驗證處理器裡照實補上。
3. 範本開頭四個要換成專案自己的:資源的路徑、建立與修改用的內容、回應裡的識別欄位名、夾帶的那個欄位(`OverPostBody`;範本夾帶的是擁有者,欄位名照專案實體的寫)。修改用的方法不是 PUT 的(PATCH、POST 到子路徑)也要跟著改。
4. 每一種有擁有者的資源各要一份,但不能原樣貼第二次:同一個命名空間裡類別重名,編不過(實測:`error CS0101`)。第二種資源起:測試類別改名(例:`OrderOwnershipTests`),假驗證處理器 `TestAuthHandler` 不要再貼,抽成測試專案裡共用的一支檔(實測:這樣兩種資源十二支全過)。類別名要跟著改的有三處:類別自己、登記證據裡的測試名(`Api.Tests.<類別名>::OWN01_…`)、破壞測試指令的篩選(`--filter "FullyQualifiedName~<類別名>"`)與目標(`--target`)。只貼一種,其他資源等於沒驗;工具不檢查它在不在、有沒有人跑。
5. 列表有分頁的專案:OWN04 只讀第一頁。資料庫裡已經有資料時,甲剛建的那一筆可能不在第一頁,列表沒分擁有者也會綠。把請求改成走到包含甲那一筆的那一頁,或帶上最大的每頁筆數。
6. OWN05 假設多出來的欄位會被忽略(`System.Text.Json` 的預設)。專案設成遇到沒宣告的欄位就拒絕時,建立那一步會回 400、OWN05 紅在第一個斷言:把建立那一步換成正常內容,只留修改那一步夾帶。
7. 專案自己明設了 `DefaultAuthenticateScheme`(或 `DefaultChallengeScheme`)時,範本那一行 `AddAuthentication(TestAuthHandler.SchemeName)` 只改到預設方案,蓋不掉專案明設的那兩個,請求照樣走專案原本的驗證。怎麼辨認:OWN00 在建立那一步就是 401,六支全紅在同一個斷言(實測:期望 `Created`、實際 `Unauthorized`)。把那一行換成一併覆寫:`services.AddAuthentication(o => { o.DefaultScheme = TestAuthHandler.SchemeName; o.DefaultAuthenticateScheme = TestAuthHandler.SchemeName; o.DefaultChallengeScheme = TestAuthHandler.SchemeName; })`,後面的 `.AddScheme<…>(…)` 不變(實測:換了之後六支全過)。授權政策自己指定驗證方案的專案沒試。

**這份範本與下面的登記說明只對 xUnit 成立**:xUnit 2,與走 VSTest 的 xUnit 3(兩種實測相同)。xUnit 3 專案開了新的執行平台時(專案檔有 `UseMicrosoftTestingPlatformRunner` 與 `TestingPlatformDotnetTestSupport`),`--logger` 被安靜忽略:不產生報告檔,也沒有任何提示(實測 xunit.v3 3.0.0;官方文件也寫這個模式下 VSTest 的選項被忽略),下面的登記與破壞測試指令收不到報告。那個平台自己的旗標(`-- --report-junit`)寫得出一份 JUnit 檔,但放在輸出資料夾的 `TestResults` 底下、測試名的形狀也不同,餵閘沒試。NUnit 與 MSTest 經同一個記錄器寫出的失敗,閘目前一支都不認成斷言失敗(實測:NUnit 4.2.2、MSTest 3.6.4,每種斷言各造一支失敗給閘的判讀程式解析)。下面三件是從這個判法推的、沒有拿這兩種框架的專案實跑 ⚠:全綠的報告照樣登記得進去,但漏檢查時會被說成「不是斷言造成的失敗」,破壞測試證據也收不起來。現況見 Issue「資安證據閘認不出NUnit與MSTest的斷言失敗」(待開)。

另外:應用程式啟動時會連資料庫或外部服務的,先在 `WebApplicationFactory` 的 `ConfigureWebHost` 換成測試替身(跟 T1 同)。假身分驗證處理器只准放在測試專案,不准進正式程式——它等於「標頭寫誰就是誰」。

斷言為什麼只用 `Assert.Equal` 與 `Assert.Contains`、而且不帶自訂訊息:

- 這份報告要能登記成資安證據(見範本後面那一段),而資安證據閘要分得出「斷言失敗」(程式真的沒守住)與「別的原因失敗」(環境壞了、測試自己丟例外)。它靠失敗訊息的開頭認:訊息要以「`Assert.`名字`() Failure:`」開頭,而且名字在閘認得的清單裡。
- 閘的清單有十一個名字:`Equal`、`NotEqual`、`True`、`False`、`Null`、`NotNull`、`Throws`、`Contains`、`Empty`、`Single`、`Same`。
- 實測(2026-12-08,xUnit 2.9.2 加 JunitXml.TestLogger 6.1.0,每個斷言各造一支失敗):**認得的只有九個**——`Equal`、`NotEqual`、`Null`、`NotNull`、`Throws`、`Contains`、`Empty`、`Single`、`Same`。`True` 與 `False` 雖然在清單裡,但 xUnit 寫出的訊息是「`Assert.True() Failure`」後面沒有冒號,對不上;帶自訂訊息時訊息只剩自訂的那句,也對不上。
- 清單外的斷言一律不算,實測過的有 `DoesNotContain`、`NotEmpty`、`InRange`、`IsType`、`StartsWith`、`Fail`。
- 用了認不得的寫法,漏檢查時測試照樣會紅,但閘回的是「不是斷言造成的失敗」(`nonassertion_failure`)而不是「斷言失敗」(`assertion_failed`),看的人會往環境問題去查。
- 所以「內容裡不能有某段字」寫成 `Assert.Equal(-1, 內容.IndexOf(那段字, StringComparison.Ordinal))`,「狀態碼要是某幾種之一」寫成 `Assert.Contains(狀態碼, 清單)`。改範本時照這個限制。走 VSTest 的 xUnit 3 實測跟 xUnit 2 相同;NUnit 與 MSTest 一支都不認(見上面的框架限制)。

範本(xUnit;命名空間、路徑、內容與欄位名換成專案自己的;實測:預設設定與 `-p:TreatWarningsAsErrors=true` 兩種都建置得過、0 個警告,六支全過):

```csharp
using System.Net;
using System.Net.Http.Json;
using System.Security.Claims;
using System.Text.Encodings.Web;
using Microsoft.AspNetCore.Authentication;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Logging;
using Microsoft.Extensions.Options;
using Xunit;

namespace Api.Tests;

/// <summary>
/// 資源擁有者慣例:甲建一筆資料,乙用同一組端點去讀、改、刪那一筆,都要被拒,而且資料不能變;乙的列表裡不能有甲的資料。
/// 抓的是「掛了授權(要登入)但沒檢查這一筆是誰的」——靜態規則與端點授權範本(T1)都看不出來。
/// 只驗這裡列出的端點與這一種資料;沒列的端點等於沒驗。
/// </summary>
public class ResourceOwnershipTests : IClassFixture<WebApplicationFactory<Program>>
{
    // 換成專案自己的:資源的路徑、建立與修改用的內容、回應裡的識別欄位名
    private const string Collection = "/notes";
    private static object NewBody(string marker) => new { text = marker };
    private const string IdField = "id";
    // 夾帶一個不該由使用者決定的欄位(這裡是擁有者;角色、價格、狀態這類欄位各自再加一份)
    private static object OverPostBody(string marker) => new { text = marker, ownerId = "bob" };

    private readonly WebApplicationFactory<Program> _factory;

    public ResourceOwnershipTests(WebApplicationFactory<Program> factory) =>
        _factory = factory.WithWebHostBuilder(b => b.ConfigureTestServices(services =>
            services.AddAuthentication(TestAuthHandler.SchemeName)
                .AddScheme<AuthenticationSchemeOptions, TestAuthHandler>(TestAuthHandler.SchemeName, _ => { })));

    private HttpClient As(string? userId)
    {
        var client = _factory.CreateClient();
        if (userId is not null) client.DefaultRequestHeaders.Add(TestAuthHandler.Header, userId);
        return client;
    }

    // 甲建一筆,回傳它的網址與內容裡的記號
    private async Task<(string Url, string Marker)> AliceCreatesAsync()
    {
        var marker = $"alice-secret-{Guid.NewGuid():N}";
        var res = await As("alice").PostAsJsonAsync(Collection, NewBody(marker));
        Assert.Equal(HttpStatusCode.Created, res.StatusCode);
        var id = (await res.Content.ReadFromJsonAsync<Dictionary<string, object>>())![IdField].ToString();
        return ($"{Collection}/{id}", marker);
    }

    // 「被拒」收 404 或 403;專案定了哪一種就把清單收成一個
    private static readonly HttpStatusCode[] Rejected = [HttpStatusCode.NotFound, HttpStatusCode.Forbidden];

    [Fact]
    public async Task OWN00_防呆_甲讀得到自己的_沒登入的被擋()
    {
        // 沒有這支,端點整組壞掉(一律 404)時下面四支會全綠
        var (url, marker) = await AliceCreatesAsync();
        var own = await As("alice").GetAsync(url);
        Assert.Equal(HttpStatusCode.OK, own.StatusCode);
        Assert.Contains(marker, await own.Content.ReadAsStringAsync());
        var anonymous = await As(null).GetAsync(url);
        Assert.Equal(HttpStatusCode.Unauthorized, anonymous.StatusCode);
    }

    [Fact]
    public async Task OWN01_乙讀不到甲的資料()
    {
        var (url, marker) = await AliceCreatesAsync();
        var res = await As("bob").GetAsync(url);
        Assert.Contains(res.StatusCode, Rejected);
        Assert.Equal(-1, (await res.Content.ReadAsStringAsync()).IndexOf(marker, StringComparison.Ordinal));
    }

    [Fact]
    public async Task OWN02_乙改不了甲的資料()
    {
        var (url, marker) = await AliceCreatesAsync();
        var res = await As("bob").PutAsJsonAsync(url, NewBody("bob-was-here"));
        Assert.Contains(res.StatusCode, Rejected);
        var after = await (await As("alice").GetAsync(url)).Content.ReadAsStringAsync();
        Assert.Contains(marker, after);
        Assert.Equal(-1, after.IndexOf("bob-was-here", StringComparison.Ordinal));
    }

    [Fact]
    public async Task OWN03_乙刪不了甲的資料()
    {
        var (url, marker) = await AliceCreatesAsync();
        var res = await As("bob").DeleteAsync(url);
        Assert.Contains(res.StatusCode, Rejected);
        var after = await As("alice").GetAsync(url);
        Assert.Equal(HttpStatusCode.OK, after.StatusCode);
        Assert.Contains(marker, await after.Content.ReadAsStringAsync());
    }

    [Fact]
    public async Task OWN04_乙的列表裡沒有甲的資料()
    {
        var (_, marker) = await AliceCreatesAsync();
        var res = await As("bob").GetAsync(Collection);
        Assert.Equal(HttpStatusCode.OK, res.StatusCode);
        Assert.Equal(-1, (await res.Content.ReadAsStringAsync()).IndexOf(marker, StringComparison.Ordinal));
    }

    [Fact]
    public async Task OWN05_甲夾帶擁有者欄位_資料還是甲的()
    {
        // 建立時夾帶:這一筆要落在甲名下,不是請求裡寫的那個人
        var marker = $"alice-secret-{Guid.NewGuid():N}";
        var created = await As("alice").PostAsJsonAsync(Collection, OverPostBody(marker));
        Assert.Equal(HttpStatusCode.Created, created.StatusCode);
        var id = (await created.Content.ReadFromJsonAsync<Dictionary<string, object>>())![IdField].ToString();
        var url = $"{Collection}/{id}";
        var afterCreate = await As("alice").GetAsync(url);
        Assert.Equal(HttpStatusCode.OK, afterCreate.StatusCode);
        // 修改時夾帶:被忽略或被拒都可以,之後這一筆要還在甲名下
        await As("alice").PutAsJsonAsync(url, OverPostBody(marker));
        var afterUpdate = await As("alice").GetAsync(url);
        Assert.Equal(HttpStatusCode.OK, afterUpdate.StatusCode);
        Assert.Contains(marker, await afterUpdate.Content.ReadAsStringAsync());
    }
}

/// <summary>測試用的假身分驗證:請求帶 X-Test-User 標頭就當成那個使用者;沒帶就是沒登入。只准放在測試專案。</summary>
public class TestAuthHandler(IOptionsMonitor<AuthenticationSchemeOptions> options, ILoggerFactory logger, UrlEncoder encoder)
    : AuthenticationHandler<AuthenticationSchemeOptions>(options, logger, encoder)
{
    public const string SchemeName = "Test";   // 不叫 Scheme:基底類別已經有同名成員,同名會出 CS0108,開了警告當錯誤的專案編不過
    public const string Header = "X-Test-User";

    protected override Task<AuthenticateResult> HandleAuthenticateAsync()
    {
        if (!Request.Headers.TryGetValue(Header, out var user) || string.IsNullOrEmpty(user))
            return Task.FromResult(AuthenticateResult.NoResult());
        var identity = new ClaimsIdentity([new Claim(ClaimTypes.NameIdentifier, user.ToString())], SchemeName);
        return Task.FromResult(AuthenticateResult.Success(new AuthenticationTicket(new ClaimsPrincipal(identity), SchemeName)));
    }
}
```

登記成資安證據(碰個資的端點建議做;威脅類別「物件授權」的最低證據本來就是行為測試、破壞測試、審查三種,沒有替代):

- 報告要 JUnit 格式。`dotnet test` 預設不出這個格式;測試專案加 `JunitXml.TestLogger` 套件(第三方,實測版本 6.1.0),跑的時候帶 `--logger "junit;LogFilePath=<檔>"`。
- 證據裡的測試名寫「類別全名::方法名」,例:`Api.Tests.ResourceOwnershipTests::OWN01_乙讀不到甲的資料`。只寫方法名閘找不到。
- 非法案例(`tests`)填 OWN01 到 OWN05;合法對照(`legit_controls`)與前置(`preconditions`)都填 OWN00。少了合法對照或前置,閘判無效。
- 實測(2026-12-08):補上擁有者檢查時的報告照上面填,行為證據判合格;漏掉檢查時的報告判不合格,代碼是斷言失敗(`assertion_failed`)。加了 OWN05 之後重餵一次:六支全過的報告判合格;請求直接綁實體(只有 OWN05 紅)的報告判不合格,代碼同樣是斷言失敗。這只是三種裡的一種;破壞測試那一種見下面〈再收一種:破壞測試證據〉,審查那一種是人審。

**前五支合格不代表欄位層級的授權過關。** OWN05 只夾帶擁有者一個欄位;角色、價格、狀態這類欄位沒有驗,要專案照樣自己加。只試過「多出來的欄位被忽略」的專案。

沒試過的:控制器寫法(只跑過最小 API)、匯出、搜尋、檔案下載這類不是「拿編號讀一筆」的端點、用授權政策或 `IAuthorizationService` 做資源層級授權的專案、真的資料庫(實驗用的是記憶體裡的假資料層)、PATCH 與批次端點、巢狀資源(甲的訂單底下的明細)、管理員本來就能看別人資料的角色、多租戶(同租戶不同人、不同租戶)、識別欄位不在回應最上層的形狀。OWN04 靠內容裡的記號字串判斷,列表回應不含那個欄位(只回編號與標題)時會看不出來,要改成比對編號。列表有分頁時 OWN04 只看第一頁(審查時實測:每頁 5 筆、資料庫先有 5 筆資料,不分擁有者的列表也過;每頁改成 50 筆才紅),見使用前提第 5 條。漏檢查時每支測試只會報第一個沒過的斷言(例:OWN01 停在狀態碼那一道,後面比內容那一道沒跑到)。

### 再收一種:破壞測試證據(把擁有者檢查拿掉,確認測試會紅)

威脅類別「物件授權」的最低證據有三種:行為測試(上一段)、破壞測試(這一段)、審查(人審,不在這裡)。破壞測試要證明的是「這組測試真的守得住」:把防護拿掉,它要紅;放回去,它要綠。用工具內建的測試品質指令收三份執行紀錄。登記的通則見 lumos-project-notes 的 `commands/10-資安護欄.md`;這裡只寫 C# 的做法與實測到的坑。

三個階段,**同一道指令、同一個目錄**各跑一次:

1. **改壞前**:程式是對的,這一組六支全過。
2. **改壞後**:把端點裡比對擁有者的那幾句拿掉(真的改檔案,不是切換建置選項),OWN01 到 OWN04 要紅、OWN00 與 OWN05 要維持綠。
3. **還原後**:改回來(內容要跟改壞前一模一樣),六支全過。

**改壞前先把那支實作檔複製一份到 repo 外,當還原來源。** 第二階段中途被打斷(逾時、對話斷掉)時,工作目錄裡留著改壞的版本;接手時先用那份複本還原,確認內容跟改壞前一樣,再做別的。第三階段的還原也用這份複本蓋回去。

在放專案檔的那一層(下面叫專案根)跑。第一次先 `dotnet build Api.Tests` 把套件還原好——收證單次上限 300 秒,含建置。

```bash
# 每個階段跑之前先刪掉上一次的報告檔——報告檔已存在工具會拒收
rm -f Api.Tests/tq-report.xml
lumos test-quality capture --out evidence/own/baseline \
  --source Api/NoteEndpoints.cs \
  --test-source Api.Tests/ResourceOwnershipTests.cs \
  --context Api.Tests/Api.Tests.csproj --context Api/Api.csproj \
  --report Api.Tests/tq-report.xml \
  --target "Api.Tests.ResourceOwnershipTests::OWN01_乙讀不到甲的資料" \
  --target "Api.Tests.ResourceOwnershipTests::OWN02_乙改不了甲的資料" \
  --target "Api.Tests.ResourceOwnershipTests::OWN03_乙刪不了甲的資料" \
  --target "Api.Tests.ResourceOwnershipTests::OWN04_乙的列表裡沒有甲的資料" \
  --timeout 300 --language csharp --framework xunit \
  -- dotnet test Api.Tests --filter "FullyQualifiedName~ResourceOwnershipTests" --logger "junit;LogFilePath=tq-report.xml"

# 改壞那支實作檔 → 刪報告檔 → 同一道指令,--out 換成 evidence/own/fault
# 還原那支實作檔 → 刪報告檔 → 同一道指令,--out 換成 evidence/own/restored

lumos test-quality check evidence/own/baseline evidence/own/fault evidence/own/restored \
  --target "Api.Tests.ResourceOwnershipTests::OWN01_乙讀不到甲的資料" \
  --target "Api.Tests.ResourceOwnershipTests::OWN02_乙改不了甲的資料" \
  --target "Api.Tests.ResourceOwnershipTests::OWN03_乙刪不了甲的資料" \
  --target "Api.Tests.ResourceOwnershipTests::OWN04_乙的列表裡沒有甲的資料"
```

- **報告檔的兩個路徑不是同一個起點**:記錄器的 `LogFilePath` 寫相對路徑時,檔落在**測試專案的資料夾**裡;`--report` 是相對於你下指令的那一層。所以上面一個寫 `tq-report.xml`、一個寫 `Api.Tests/tq-report.xml`,指的是同一支檔。
- **`--filter` 只跑這一組**:測試專案裡有別的測試時一定要加,而且三個階段用同一道。實測(範本還是五支的時候):不加時報告裡是全部七支,別的測試有一支本來就紅,改壞前那一份就不是全綠。
- 核對結果要是 `detected`(改壞被測試抓到)。`survived` 是測試沒紅——這組測試守不住那個檢查,先補測試。

登記:

- 證據種類填破壞測試(`fault_sensitivity`)、格式 `tq_capture`、`path` 填三份紀錄的上一層(上例是 `evidence/own`)、目標(`tests`)填 OWN01 到 OWN04。三份資料夾整個提交進版控;報告檔 `tq-report.xml` 與建置產物不用提交。
- 被改壞的那支實作檔(`--source` 指的)要在這條護欄的家節點管的程式檔裡,不然閘判「改壞的檔跟這條護欄無關」(`fault_unrelated`)。
- 閘不採信你存的核對結果,它自己從提交裡把三份讀出來重判。

容易踩到的(都實測過會被擋):

- **三份的指令與目錄要一字不差。** 用建置屬性切換兩種寫法(`-p:某屬性=…`)會讓指令不同;改壞要真的改檔案。
- **`--source` 要列出改壞時會動到的每一支實作檔**;測試檔與 `--context` 的檔三個階段都不能變。
- **整份報告都算數。** 改壞前與還原後,報告裡每一支都要過;改壞後紅的每一支都要在目標裡(少填目標會判 `nontarget_failure`)。
- **OWN00 在改壞後要維持綠**,它紅了算目標外的失敗。
- **OWN05 也不列進目標。** 拿掉擁有者比對時它維持綠(實測);它守的是另一種錯(請求直接綁實體)。要替它收破壞測試證據得另收一組,改壞的是把輸入型別換回實體,這裡沒試。
- **紅掉的每一支都要被認成斷言失敗**——所以範本的斷言只用閘認得的寫法(見上面〈斷言為什麼…〉那一段)。
- **收證之後再改那支實作檔,證據就過期**(`receipt_source_changed`),要重收。順序是:程式定稿 → 收三份 → 一起提交。
- **專案放在 repo 的子資料夾時,在那個子資料夾裡收證,而且收證時那一層的資料夾名要跟 repo 裡的一樣。** 閘靠收據記的執行目錄尾端去對 repo 裡的資料夾;實測:在名叫 `proj` 的資料夾裡收、repo 裡也叫 `proj/` 判合格,repo 裡改叫 `backend/` 就判對不到(`receipt_source_unmapped`)。在別處的複本收證時要留意這一點。
- **收據與主控台輸出裡有這台機器的絕對路徑**,會跟著提交進版控;介意的話在不含個人資訊的路徑底下收。

實測(2026-12-08,.NET SDK 9、xUnit 2.9.2、JunitXml.TestLogger 6.1.0,最小 API 專案,測試專案裡另放了一支本來就紅的無關測試):照上面的指令收三份,核對結果 `detected`;登記後資安證據閘對破壞測試證據判合格(專案放 repo 根與放子資料夾兩種都試過)。另試填錯的情形——實作檔不在家節點、目標少填、收證後又改檔、少一份紀錄、改壞那份其實沒改、報告檔沒刪——都被擋。

沒試過的:真的資料庫、殺傷力配方那一種格式、審查那一種證據。工具清單裡測試品質工具那一筆怎麼填,照 `commands/10-資安護欄.md`;這次用的是合成專案的預設值。

## T3 照假設檔寫查詢預算

[`performance.md`](performance.md)〈照假設檔寫查詢預算〉講為什麼要有假設檔與硬規則;這一節放動手時要抄的東西:假設檔最小例、把次數寫成結果檔的測試、三支指令各印什麼。這一節不是資安檢查,型錄的〈資安涵蓋〉不會指過來。

### 假設檔最小例

**這一版只支援 PostgreSQL**:`engine` 只認 `postgresql`。照實寫別家資料庫(例 `mongodb`)時,三支指令都印一句「這一版只支援 PostgreSQL,其他資料庫目前沒有查詢預算檢查」並回 3(沒檢查到,不是格式錯);`engine` 缺了或寫成空字串才是格式錯、回 2。

```json
{
  "version": 1,
  "engine": "postgresql",
  "engine_major": 18,
  "tables": {
    "public.orders": {
      "rows": {"low": 600000, "expected": 2000000, "high": 6000000},
      "source": "assumed",
      "confirmed": "2026-12-08"
    }
  },
  "endpoints": {
    "GET /orders": {
      "rps": {"low": 5, "expected": 20, "high": 60},
      "peak_rps": 120,
      "max_queries_per_request": 1,
      "source": "assumed",
      "confirmed": "2026-12-08"
    }
  }
}
```

- 表的鍵是「結構描述名.表名」,照資料庫裡的寫法抄;列數與每秒請求數都寫低、預期、高三個值;資料庫主版本(`engine_major`)與尖峰每秒請求數(`peak_rps`,不能比預期值小)必填。
- 端點的鍵是「方法、一個空白、路由樣板」。路由只寫樣板(`/orders/{id}`),不寫帶實際編號的路徑。

### 測試把次數寫成結果檔

```csharp
// 寫結果檔:沿用`performance.md`〈效能證據怎麼留〉的 CommandCounter(RunAsync 裡掛的那個),兩種資料量各量一次
[Fact]
public async Task Orders_with_lines_writes_budget_results()
{
    var (small, _) = await RunAsync(10);
    var (large, _) = await RunAsync(100);
    var rows = new[]
    {
        new { method = "GET", route = "/orders", size = "small", queries = small },
        new { method = "GET", route = "/orders", size = "large", queries = large },
    };
    var json = JsonSerializer.Serialize(new { version = 1, kind = "budget-results", rows });
    await File.WriteAllTextAsync(Path.Combine(AppContext.BaseDirectory, "budget-results.json"), json);
}
```

它寫出來的結果檔長這樣(`size` 只收 `small` 與 `large`,同一個端點兩種都要有,工具才判得出次數會不會跟著資料量長):

```json
{
  "version": 1,
  "kind": "budget-results",
  "rows": [
    {"method": "GET", "route": "/orders", "size": "small", "queries": 1},
    {"method": "GET", "route": "/orders", "size": "large", "queries": 1}
  ]
}
```

實測(2026-12-08,.NET SDK 9.0.117、EF Core 9.0.0 的 SQLite 提供者、xUnit 2.9.2):這支測試接在`performance.md`〈效能證據怎麼留〉的最小專案裡編過、跑過,寫出的檔交給下面第三支指令讀得進去。

- **端點鍵要逐字相同。** 假設檔的鍵、結果檔的方法加路由、工具整理出的輪廓,三處是逐字比對(方法會先轉大寫);尾端多一條斜線、參數名不同、參數約束寫法不同,都會被當成不同端點。三處都直接抄框架回報的路由樣板。
- 這支測試只負責把數字寫出來,不下斷言;守住次數的還是`performance.md`〈效能證據怎麼留〉那支好例。

### 三支指令

```
lumos perf-assume check
lumos perf-assume profile --source assumptions
lumos perf-assume budget --results <測試輸出目錄>/budget-results.json
```

- 第一支檢查假設檔自己寫得對不對(低 ≤ 預期 ≤ 高、來源與日期有沒有填、路由是不是樣板、有沒有過期)。有格式錯就逐筆列出來、回 2,後兩支也會先擋下叫你回來跑這支;`engine` 不是 `postgresql` 時三支都回 3(沒檢查到);其餘只提醒、回 0。
- 第二支把假設檔的端點流量整理成一份「輪廓」(每個端點在時間窗內的請求數、尖峰每秒請求數與查詢次數上限)印成 JSON,給人或 AI 寫查詢前先讀。這個來源給不出的東西(實際延遲、查詢統計、表大小)填空值並列在缺口裡,不會補成 0。
- 第三支拿結果檔對假設檔:次數超過上限、或大資料量比小資料量多,各提醒一則;假設檔有宣告上限但結果檔沒量到的端點也會列出來。
- 第一支和第三支可以加 `--json` 給程式讀;第二支本來就只印 JSON,加了反而會被擋下回 2。專案沒有假設檔時三支都安靜回 0,只說一句這個專案沒有效能假設檔。
- 假設檔與結果檔都要是一般檔案(可以是連結),不收管道;端點鍵整個不超過 120 字、不含看不見的字元。

## T4 帳本與對帳的性質測試

C# 改動寫到帳本(入帳、沖正、算餘額)或對帳(兩邊資料比對)時,推送前的檢核題 `cs-ledger`、`cs-recon` 要求附一支性質測試;題目原文指到這一節。性質測試不寫固定的輸入與答案,改寫「對任何輸入都該成立的規則」,由 CsCheck 隨機產生大量操作序列(這份每條 2000 次)逐一檢查,找到反例會縮小並印出可重現的種子。這一節不是資安檢查,型錄的〈資安涵蓋〉不會指過來。

**抓什麼、不抓什麼**:只驗轉接層看得到的行為——送出、沖正、查分錄、查餘額、對帳結果。資料庫交易邊界、兩條連線同時寫、真實對帳單的格式與時區都不在這裡(同時寫入由 `cs-dedupe` 問)。

### 對帳十題

寫對帳程式前先答這十題,答案寫進設計或表態的 reason(各題出處在 [[Projects/CSharp架構與流程補強_調研]]〈設計檢核題〉):

1. 誰是準?內部帳、外部對帳單、還是第三方?(Kleppmann;Stripe)
2. 比對鍵是什麼?是否全域唯一?(Adyen Psp Reference)
3. 截止點與批次邊界是什麼?時區與時刻?(Adyen 撥款批次;Uber 時間窗)
4. 差異怎麼分類?我有他無、他有我無、金額不符、狀態不符、時間差?(Stripe;Shopify)——範本的分類優先序寫在第三段的 `ExpectedKind`。
5. 每類差異誰處理、自動還是人工?(Modern Treasury;Shopify)
6. 容差多少、為什麼?(業界沒有公開數字,必答)——範本的容差寫在第二段的 `Tolerance`。
7. 重跑會不會重複入帳或重複沖正?(TigerBeetle;Shopify;Uber)
8. 狀態未知(逾時、對方沒回)時帳上算什麼?(Shopify)
9. 更正怎麼做:新增沖正分錄而非修改?(Square;TigerBeetle)
10. 稽核軌跡:誰在何時對了什麼、結果存多久?(台灣電子支付辦法第 31 條)

### 八條性質

| 名稱 | 規則 | 抓哪一種錯 |
|---|---|---|
| `L00_送出的每筆交易都照原樣進帳` | 每筆送出的交易,帳上那個 id 的分錄恰好是它的各腿 | 防空轉:帳本什麼都不記時,其餘帳本規則全都成立 |
| `L01_每筆交易借貸加總為零` | 帳上每個交易 id 的分錄加總為 0 | 少記一腿 |
| `L02_餘額等於分錄加總` | 每次操作後,每個帳戶的餘額等於它的分錄從頭加總 | 餘額另外算、捨入 |
| `L03_已寫的分錄不被改` | 每次操作後,之前的分錄原樣留著、只往後加 | 沖正時直接改原分錄 |
| `L04_同一筆重送幾次都等同送一次` | 有重送的序列跟只送一次的序列,帳上分錄完全相同 | 重送多記一筆——**L01 抓不到重送**:兩邊都多記一次,加總照樣是零 |
| `L05_沖正後淨額為零` | 被沖正的交易加上它的沖正,每個帳戶淨額為 0 | 沖正只沖一部分 |
| `R01_每筆差異只落在一類` | 對帳結果跟 `ExpectedKind` 算出的每個鍵的類別完全相同;兩邊一致或差額在容差內的不報 | 漏報、多報、報錯類、我有他無與他有我無對調、忽略容差 |
| `R02_同一份輸入重跑結果不變` | 同一個對帳器對同一份輸入跑兩次,結果相同 | 重跑會變 |

### 兩條覆蓋統計

性質全綠可能只是產生器從沒產出某種情況(例:從沒產過沖正,L05 就一次都沒真的驗)。CsCheck 的分類版 `Sample` 只印分佈表、不會因為某一類太少而紅,所以這兩條自己數、自己斷言:跑完每一種情況在這一次測試裡至少撞到 `MinHits`(20)次,不到的列成「情況 實際次數」(次數少的排前面:xUnit 只印清單前五筆),用 `Assert.Equal(空清單, 不足清單)` 斷言,紅了直接印出哪一類幾次。

| 名稱 | 數哪幾種情況(一筆可同時屬於多種) | 2000 次裡撞到幾次(2026-12-20 實跑三次,範本預設容差 0) |
|---|---|---|
| `C01_操作序列撞到每種情況` | 有重送交易(同一個交易 Id 送兩次以上)、有沖正、有重送沖正(同一個沖正編號兩次以上) | 約 1520–1560、1520–1550、730–760 |
| `C02_對帳輸入撞到每種差異` | 我有他無、他有我無、只差金額、只差狀態、金額與狀態都不同、兩邊完全一樣 | 每種約 970–1060;他有我無約 1350–1400;兩邊完全一樣約 1620–1640 |

- 次數用自己的 `CoverIter`(2000),不用上面那個打真資料庫時會調小的 `Iter`:覆蓋統計只跑產生器、不碰轉接層;`Iter` 調到 50 時最稀的「有重送沖正」期望只剩約 18 次,正確的產生器也會紅。
- 門檻是絕對次數,不跟總次數按比例調;撞不到就把產生器調偏,不降門檻。
- 不數「差額剛好等於容差」:範本預設容差是 0,這時它跟「兩邊完全一樣」分不開。專案把 `Tolerance` 設成非 0 時,可以在 C02 多數這一種。
- 專案改了產生器(加新的操作種類或差異種類)時,這兩條的情況清單一起加。

### 使用前提

- 目標框架 net8.0 以上(CsCheck 4.9.1 的套件只帶 net8.0 的組件);.NET 9 用 CsCheck 4.9.1,5.x 只支援 .NET 10 以上(在 net9.0 會出 NU1202);C# 10 以上(範本用檔案範圍的命名空間)。
- xUnit v2。
- 第二段與第三段的命名空間要一致;專案改命名空間時兩段一起改。
- 不依賴專案設定:第三段自己寫齊五個 using、開頭寫 `#nullable enable`,沒開 ImplicitUsings、關掉 nullable 又把警告當錯誤的專案也編得過。
- 轉接契約:
  - 每呼叫一次工廠就回一個全新、不跟別次共用狀態的實例(不用單例、固定名字的 InMemory 資料庫或靜態欄位)。
  - 同一個 Id 的 `Post`、同一個沖正編號的 `Reverse` 重送時要等同只做一次,不丟例外。
  - `Balance` 對沒入過帳的帳戶回 0。
  - 引用專案自己的領域型別時用完整名稱:第三段在測試命名空間宣告了 `Entry`、`Item`、`Tx`、`Leg`、`DiffKind`,同名的專案型別會被遮住。
  - 介面是同步的;專案的帳本是非同步時,轉接實作在裡面等結果(`.GetAwaiter().GetResult()`),只限測試用。
- 每條性質與覆蓋統計都設 `threads: 1` 依序跑:CsCheck 預設把迭代分到多條執行緒同時跑,轉接層只要碰到任何共用狀態就會偶發誤紅,縮小出來的反例也不可信。
- 每條 2000 次、轉接層打到記憶體裡的實作時一條約一秒內;打到真資料庫會慢很多,這時把 `Iter` 調小並寫進表態的 reason;兩條覆蓋統計用自己的 `CoverIter`,不跟著調。
- 產生器的假設:帳本每腿金額小數兩位、不為 0;每筆交易各腿帳戶不同;帳戶是 A–D 四個字串;沖正只對已入帳的交易,同一筆可能收到同一個沖正編號重送;對帳兩邊的金額改動後可能是 0 或負數;容差的方向是「差額大於容差才報」。專案的容差方向不同時,`ExpectedKind` 與產生器「差額剛好等於容差」那一種要一起改。

### 程式碼

① 測試專案要加的套件(放進測試專案檔;xUnit 與測試主機套件照專案原有的):

```xml
<ItemGroup>
  <PackageReference Include="CsCheck" Version="4.9.1" />
</ItemGroup>
```

② `UnderTest.cs`——**專案改這裡**:

```csharp
namespace Recon.Tests;

public static class UnderTest
{
    // 每呼叫一次就回一個全新、不共用狀態的實例
    public static ILedgerUnderTest NewLedger() => throw new System.NotImplementedException("接上自己的帳本");
    public static IReconcilerUnderTest NewReconciler() => throw new System.NotImplementedException("接上自己的對帳程式");

    // 沖正交易的編號規則
    public static string ReversalId(string txId) => $"r-{txId}";

    // 對帳容差:差額大於這個數才報金額不符
    public static readonly decimal Tolerance = 0m;
}

// 轉接實作最小範例(照自己的帳本服務改;MyApp.Ledger 是專案自己的型別,用完整名稱):
// public sealed class MyLedgerAdapter : ILedgerUnderTest
// {
//     readonly MyApp.Ledger.LedgerService _svc = new(new MyApp.Ledger.InMemoryStore());   // 每個實例一份自己的儲存
//     public void Post(Tx tx) => _svc.PostAsync(tx.Id, tx.Legs.Select(l => (l.Account, l.Amount))).GetAwaiter().GetResult();
//     public void Reverse(string txId, string reversalId) => _svc.ReverseAsync(txId, reversalId).GetAwaiter().GetResult();
//     public IReadOnlyList<Entry> Entries() => _svc.AllEntries().Select(e => new Entry(e.TxId, e.Account, e.Amount)).ToList();
//     public decimal Balance(string account) => _svc.BalanceOf(account);   // 沒入過帳的帳戶回 0
// }
```

③ `ReconProperties.cs`——原樣貼;唯一的例外是專案的差異分類優先序跟範本不同(範本是金額不符優先於狀態不符),這時改 `ExpectedKind` 那一處:

```csharp
// T4 帳本與對帳的性質測試(CsCheck + xUnit)。原樣貼;要改的只在 UnderTest.cs。
#nullable enable
using System;
using System.Collections.Generic;
using System.Linq;
using CsCheck;
using Xunit;

namespace Recon.Tests;

// ---- 轉接層:專案把自己的帳本與對帳程式包成這兩個介面 ----
public sealed record Leg(string Account, decimal Amount);
public sealed record Tx(string Id, IReadOnlyList<Leg> Legs);
public sealed record Entry(string TxId, string Account, decimal Amount);

public interface ILedgerUnderTest
{
    void Post(Tx tx);                               // 同一個 Id 重送要等同只送一次
    void Reverse(string txId, string reversalId);   // 另寫一筆反向交易,不改原分錄
    IReadOnlyList<Entry> Entries();                 // 依寫入順序
    decimal Balance(string account);
}

public sealed record Item(string Key, decimal Amount, string Status);
public enum DiffKind { OursOnly, TheirsOnly, AmountMismatch, StatusMismatch }

public interface IReconcilerUnderTest
{
    IReadOnlyList<(string Key, DiffKind Kind)> Reconcile(IReadOnlyList<Item> ours, IReadOnlyList<Item> theirs);
}

// ---- 產生器 ----
public static class ReconGens
{
    public static readonly string[] Accounts = { "A", "B", "C", "D" };

    // 一筆借貸平衡的交易:每腿不同帳戶、金額都不是 0;前幾腿是正數,最後一腿補成加總為零
    public static Gen<Tx> Tx(string id) =>
        Gen.Select(Gen.Int[0, 3], Gen.Int[1, 100_000].Array[1, 3], (start, cents) =>
        {
            var legs = cents.Select((c, i) => new Leg(Accounts[(start + i) % 4], c / 100m)).ToList();
            legs.Add(new Leg(Accounts[(start + cents.Length) % 4], -legs.Sum(l => l.Amount)));
            return new Tx(id, legs);
        });

    public abstract record Op;
    public sealed record PostOp(Tx Tx) : Op;
    public sealed record ReverseOp(string TxId, string ReversalId) : Op;

    // 操作序列:先產幾筆不同 Id 的交易,再照隨機順序送出,其中有重送(同 Id 同內容)與沖正
    public static readonly Gen<Op[]> Ops =
        Gen.Int[1, 6].SelectMany(n =>
            Gen.Int[0, n - 1].Array[n, 3 * n].SelectMany(picks =>
                Gen.Bool.Array[picks.Length, picks.Length].SelectMany(rev =>
                    Tx("").Array[n, n].Select(raw =>
                    {
                        var txs = raw.Select((t, i) => t with { Id = $"t{i}" }).ToArray();
                        var ops = new List<Op>();
                        var posted = new HashSet<string>();
                        for (int k = 0; k < picks.Length; k++)
                        {
                            var tx = txs[picks[k]];
                            if (rev[k] && posted.Contains(tx.Id)) ops.Add(new ReverseOp(tx.Id, UnderTest.ReversalId(tx.Id)));
                            else { ops.Add(new PostOp(tx)); posted.Add(tx.Id); }
                        }
                        return ops.ToArray();
                    }))));

    public static void Apply(ILedgerUnderTest l, Op op)
    {
        if (op is PostOp p) l.Post(p.Tx); else if (op is ReverseOp r) l.Reverse(r.TxId, r.ReversalId);
    }

    static readonly Gen<Item> ItemGen = Gen.Select(Gen.Int[0, 30], Gen.Int[1, 50_000], Gen.OneOfConst("ok", "pending"),
        (k, c, s) => new Item($"k{k}", c / 100m, s));

    // 兩邊資料:先產我方一份,對方從它刪、改金額(超過容差或剛好等於容差)、改狀態、兩者都改,再加幾筆我方沒有的
    public static readonly Gen<(Item[] Ours, Item[] Theirs)> Sides =
        ItemGen.Array[0, 12].Select(a => a.DistinctBy(i => i.Key).ToArray()).SelectMany(ours =>
            Gen.Int[0, 6].Array[ours.Length, ours.Length].SelectMany(edits =>
                ItemGen.Array[0, 3].Select(extra =>
                {
                    var over = UnderTest.Tolerance + 0.01m;
                    var theirs = new List<Item>();
                    for (int i = 0; i < ours.Length; i++)
                    {
                        var o = ours[i];
                        var flipped = o.Status == "ok" ? "pending" : "ok";
                        switch (edits[i])
                        {
                            case 0: break;                                                        // 他那邊沒有
                            case 1: theirs.Add(o with { Amount = o.Amount + over }); break;
                            case 2: theirs.Add(o with { Status = flipped }); break;
                            case 3: theirs.Add(o with { Amount = o.Amount - over, Status = flipped }); break;
                            case 4: theirs.Add(o with { Amount = o.Amount + UnderTest.Tolerance }); break; // 容差內,不報
                            default: theirs.Add(o); break;
                        }
                    }
                    var keys = ours.Select(i => i.Key).ToHashSet();
                    theirs.AddRange(extra.Where(e => keys.Add(e.Key)));                           // 我這邊沒有
                    return (ours, theirs.ToArray());
                })));

    // 每個鍵該落哪一類(沒有差異回 null)。範本假設金額不符優先於狀態不符;專案規則不同就改這一處。
    public static DiffKind? ExpectedKind(Item? ours, Item? theirs) =>
        ours is null ? DiffKind.TheirsOnly
        : theirs is null ? DiffKind.OursOnly
        : Math.Abs(ours.Amount - theirs.Amount) > UnderTest.Tolerance ? DiffKind.AmountMismatch
        : ours.Status != theirs.Status ? DiffKind.StatusMismatch
        : null;
}

// ---- 性質 ----
public class LedgerProperties
{
    const long Iter = 2000;

    [Fact]
    public void L00_送出的每筆交易都照原樣進帳() => ReconGens.Ops.Sample(ops =>
    {
        var l = UnderTest.NewLedger();
        foreach (var op in ops) ReconGens.Apply(l, op);
        var entries = l.Entries();
        foreach (var tx in ops.OfType<ReconGens.PostOp>().Select(p => p.Tx).DistinctBy(t => t.Id))
            Assert.Equal(tx.Legs.Select(g => new Entry(tx.Id, g.Account, g.Amount)), entries.Where(e => e.TxId == tx.Id));
    }, iter: Iter, threads: 1);

    [Fact]
    public void L01_每筆交易借貸加總為零() => ReconGens.Ops.Sample(ops =>
    {
        var l = UnderTest.NewLedger();
        foreach (var op in ops) ReconGens.Apply(l, op);
        foreach (var g in l.Entries().GroupBy(e => e.TxId))
            Assert.Equal(0m, g.Sum(e => e.Amount));
    }, iter: Iter, threads: 1);

    [Fact]
    public void L02_餘額等於分錄加總() => ReconGens.Ops.Sample(ops =>
    {
        var l = UnderTest.NewLedger();
        foreach (var op in ops)
        {
            ReconGens.Apply(l, op);
            foreach (var acct in ReconGens.Accounts)
                Assert.Equal(l.Entries().Where(e => e.Account == acct).Sum(e => e.Amount), l.Balance(acct));
        }
    }, iter: Iter, threads: 1);

    [Fact]
    public void L03_已寫的分錄不被改() => ReconGens.Ops.Sample(ops =>
    {
        var l = UnderTest.NewLedger();
        var before = new List<Entry>();
        foreach (var op in ops)
        {
            ReconGens.Apply(l, op);
            var now = l.Entries();
            Assert.Equal(before, now.Take(before.Count));
            before = now.ToList();
        }
    }, iter: Iter, threads: 1);

    [Fact]
    public void L04_同一筆重送幾次都等同送一次() => ReconGens.Ops.Sample(ops =>
    {
        var withResend = UnderTest.NewLedger();
        var once = UnderTest.NewLedger();
        var seen = new HashSet<string>();
        foreach (var op in ops)
        {
            ReconGens.Apply(withResend, op);
            var key = op is ReconGens.PostOp p ? "P" + p.Tx.Id : "R" + ((ReconGens.ReverseOp)op).ReversalId;
            if (seen.Add(key)) ReconGens.Apply(once, op);
        }
        Assert.Equal(once.Entries(), withResend.Entries());
    }, iter: Iter, threads: 1);

    [Fact]
    public void L05_沖正後淨額為零() => ReconGens.Ops.Sample(ops =>
    {
        var l = UnderTest.NewLedger();
        foreach (var op in ops) ReconGens.Apply(l, op);
        var entries = l.Entries();
        foreach (var r in ops.OfType<ReconGens.ReverseOp>().Select(o => o.TxId).Distinct())
            foreach (var g in entries.Where(e => e.TxId == r || e.TxId == UnderTest.ReversalId(r)).GroupBy(e => e.Account))
                Assert.Equal(0m, g.Sum(e => e.Amount));
    }, iter: Iter, threads: 1);
}

public class ReconcileProperties
{
    const long Iter = 2000;

    [Fact]
    public void R01_每筆差異只落在一類() => ReconGens.Sides.Sample(s =>
    {
        var ours = s.Ours.ToDictionary(i => i.Key);
        var theirs = s.Theirs.ToDictionary(i => i.Key);
        var expected = ours.Keys.Union(theirs.Keys)
            .Select(k => (Key: k, Kind: ReconGens.ExpectedKind(ours.GetValueOrDefault(k), theirs.GetValueOrDefault(k))))
            .Where(x => x.Kind is not null)
            .Select(x => (x.Key, Kind: x.Kind!.Value))
            .OrderBy(x => x.Key, StringComparer.Ordinal).ThenBy(x => x.Kind);
        var actual = UnderTest.NewReconciler().Reconcile(s.Ours, s.Theirs)
            .OrderBy(x => x.Key, StringComparer.Ordinal).ThenBy(x => x.Kind);
        Assert.Equal(expected, actual);
    }, iter: Iter, threads: 1);

    [Fact]
    public void R02_同一份輸入重跑結果不變() => ReconGens.Sides.Sample(s =>
    {
        var rec = UnderTest.NewReconciler();
        var first = rec.Reconcile(s.Ours, s.Theirs).OrderBy(r => r.Key, StringComparer.Ordinal).ThenBy(r => r.Kind).ToList();
        var second = rec.Reconcile(s.Ours, s.Theirs).OrderBy(r => r.Key, StringComparer.Ordinal).ThenBy(r => r.Kind).ToList();
        Assert.Equal(first, second);
    }, iter: Iter, threads: 1);
}

// ---- 覆蓋統計:產生器真的產出每一種情況 ----
public class CoverageProperties
{
    const long CoverIter = 2000;   // 自己的次數:只跑產生器、不碰轉接層,不跟著 Iter 調小
    const int MinHits = 20;        // 每種情況在一次測試裡至少撞到幾次(絕對次數)

    static void AssertCovered(Dictionary<string, int> hits) =>
        Assert.Equal(Array.Empty<string>(),
            hits.Where(h => h.Value < MinHits).OrderBy(h => h.Value).Select(h => $"{h.Key} {h.Value}").ToArray());   // 最缺的排前面

    [Fact]
    public void C01_操作序列撞到每種情況()
    {
        var hits = new Dictionary<string, int> { ["有重送交易"] = 0, ["有沖正"] = 0, ["有重送沖正"] = 0 };
        ReconGens.Ops.Sample(ops =>
        {
            var posts = ops.OfType<ReconGens.PostOp>().Select(p => p.Tx.Id).ToList();
            var revs = ops.OfType<ReconGens.ReverseOp>().Select(r => r.ReversalId).ToList();
            if (posts.Count != posts.Distinct().Count()) hits["有重送交易"]++;
            if (revs.Count > 0) hits["有沖正"]++;
            if (revs.Count != revs.Distinct().Count()) hits["有重送沖正"]++;
        }, iter: CoverIter, threads: 1);
        AssertCovered(hits);
    }

    [Fact]
    public void C02_對帳輸入撞到每種差異()
    {
        var hits = new Dictionary<string, int>
            { ["我有他無"] = 0, ["他有我無"] = 0, ["只差金額"] = 0, ["只差狀態"] = 0, ["金額與狀態都不同"] = 0, ["兩邊完全一樣"] = 0 };
        ReconGens.Sides.Sample(s =>
        {
            var ours = s.Ours.ToDictionary(i => i.Key);
            var theirs = s.Theirs.ToDictionary(i => i.Key);
            var seen = new HashSet<string>();
            foreach (var o in s.Ours)
            {
                if (!theirs.TryGetValue(o.Key, out var t)) { seen.Add("我有他無"); continue; }
                var amount = Math.Abs(o.Amount - t.Amount) > UnderTest.Tolerance;
                var status = o.Status != t.Status;
                seen.Add(amount && status ? "金額與狀態都不同" : amount ? "只差金額" : status ? "只差狀態" : "兩邊完全一樣");
            }
            if (s.Theirs.Any(t => !ours.ContainsKey(t.Key))) seen.Add("他有我無");
            foreach (var k in seen) hits[k]++;
        }, iter: CoverIter, threads: 1);
        AssertCovered(hits);
    }
}
```

### 怎麼證明它有用

貼好、全綠之後,自己改壞兩次確認接好了:把自己帳本的去重拿掉跑一次,`L04` 要紅;沖正改成直接改原分錄跑一次,`L03` 要紅。兩個都紅才算接好(比照 T2〈再收一種:破壞測試證據〉的精神,但這份不接資安證據閘、不留報告檔)。

覆蓋統計也改壞一次:把產生器裡產沖正那一句的條件改成永遠不成立(例如在 `if (rev[k] && posted.Contains(tx.Id))` 的條件後面接 `&& tx.Id == "never"`;直接寫 `false &&` 會被編譯器報無法執行的程式碼),`C01` 要紅、訊息印出「有沖正 0」「有重送沖正 0」,其他九條照過——這時 `L05` 照樣綠,就是覆蓋統計要抓的「綠了但沒驗到」。

斷言只用 `Assert.Equal` 這類一定印出兩邊值的寫法,不用 `Assert.True`、`Assert.False`、`Assert.All`(紅了只印 false,看不出差在哪;跟 T2 同一套)。

## T5 並行請求的回應歸類

同一個資源被很多請求同時搶(搶購、扣餘額、領券)時,只斷言最終狀態(庫存剩 0、餘額守恆)的並行測試會漏一種錯:200 筆裡 92% 回伺服器錯誤,庫存照樣守恆,測試照樣綠。這一節的寫法是**每一筆回應都要歸類**——成功,或預期中的拒絕(例:庫存不足回 409 且錯誤碼對);兩者都不是的(伺服器錯誤、逾時、非預期例外、錯誤碼不對)一律算「歸不了類」,斷言歸不了類的筆數是 0,再斷言成功數、拒絕數與最終狀態。這一節不是資安檢查,型錄的〈資安涵蓋〉不會指過來;編號是 C# 範本自己的,跟 Kotlin 範本的 T5 不是同一題(Kotlin 的同一件事在它的 T4〈測試:並行請求每筆回應都要歸類〉)。

**抓什麼、不抓什麼**:只驗從呼叫端看得到的回應與最終狀態。資料庫鎖的種類、交易隔離等級、跨程序或跨機器的競態不在這裡。

### 使用前提

- 目標框架 net8.0 以上、C# 10 以上、xUnit v2;不用額外套件。
- 不依賴專案設定:測試那段自己寫齊 using、開頭寫 `#nullable enable`。
- 起跑閘只用一個共用的 `TaskCompletionSource`,每個請求 `await` 它,`SetResult()` 之後才一起往下走。它只保證放行之前沒有請求進到受測的程式,**不保證全部到齊才放行**(`Task.Run` 只是把請求排進執行緒池,2026-12-20 在 net9.0 實測三次,放行那一刻 20 個請求只有 0 到 1 個走到閘前);請求真的撞在一起靠的是下面的暫停點。要確保全部到齊,每個請求先把到達數加一、最後一個到的才 `SetResult()`。**不用 `Barrier`**:`SignalAndWait` 是同步等待,會佔住執行緒池的執行緒;請求數超過執行緒池最小執行緒數時,池子每秒只多開一兩條,慢機器上會等到逾時,逾時又被歸成「歸不了類」,正確的程式也紅。
- 每筆回應都 `WaitAsync(逾時)`,例外與逾時也歸類,不讓測試停在某一筆。
- 拿掉鎖要真的會紅:受測系統打到記憶體裡的假實作時,在「讀」與「寫」之間留一個測試專用的暫停點(例:`await Task.Delay(1)`),不然檢查與扣除之間的空隙太小,拿掉鎖也常常撞不到。打到真資料庫時通常不用。
- 範本預設 20 個請求搶 3 件,逾時 10 秒;改數字時三個常數一起看。
- 成功數與售完數都斷言成確切的數時,兩個加起來等於請求數,本身就隱含「歸不了類是 0」;歸不了類那一句照寫,它的用處是紅了直接印出是哪幾筆、回了什麼。拒絕的筆數算不準(例:庫存由別處決定)、只能斷言成功數不超過庫存時,歸不了類那一句就是唯一抓得到「回 500」的斷言。

### 程式碼

① `UnderTest.cs`——**專案改這裡**:

```csharp
#nullable enable
using System.Threading.Tasks;

namespace Concurrency.Tests;

// 把自己的端點或服務包成這個介面
public interface IBuyUnderTest
{
    Task<(int Status, string? Error)> BuyAsync();   // 回 HTTP 狀態碼與錯誤碼;丟例外也照樣交給測試歸類
    int Remaining();
}

public static class UnderTest
{
    // 每呼叫一次就回一個全新、庫存是 stock 的系統
    public static IBuyUnderTest NewSystem(int stock) => throw new System.NotImplementedException("接上自己的服務");
}
```

② `ConcurrencyTests.cs`——原樣貼;要改的只在 `UnderTest.cs`、`Classify` 的拒絕條件與三個常數:

```csharp
// T5 並行請求的回應歸類(xUnit)。原樣貼;要改的只在 UnderTest.cs、Classify 的拒絕條件與三個常數。
#nullable enable
using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using Xunit;

namespace Concurrency.Tests;

public class ConcurrencyTests
{
    const int Requests = 20;                 // 同時送幾個
    const int Stock = 3;                     // 只夠幾個人成功
    static readonly TimeSpan Wait = TimeSpan.FromSeconds(10);

    // 每一筆回應歸成一類;不是「成功」也不是「預期的拒絕」的,一律以「歸不了類:」開頭
    static string Classify((int Status, string? Error) r) =>
        r.Status == 200 ? "成功"
        : r.Status == 409 && r.Error == "OUT_OF_STOCK" ? "售完"
        : $"歸不了類:{r.Status} {r.Error}";

    [Fact]
    public async Task P01_同時搶購每筆回應都歸得了類()
    {
        var sut = UnderTest.NewSystem(Stock);
        var gate = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        var calls = Enumerable.Range(0, Requests)
            .Select(_ => Task.Run(async () => { await gate.Task; return await sut.BuyAsync(); }))
            .ToArray();
        gate.SetResult();                    // 放行:之後才進受測的程式(不保證全部到齊,交錯靠暫停點)

        var kinds = new List<string>();
        foreach (var call in calls)
        {
            try { kinds.Add(Classify(await call.WaitAsync(Wait))); }
            catch (Exception e) { kinds.Add($"歸不了類:{e.GetType().Name}"); }   // 例外、逾時也要歸類,不讓測試在這裡停下
        }

        Assert.Equal(Array.Empty<string>(), kinds.Where(k => k.StartsWith("歸不了類")).ToArray());
        Assert.Equal(Stock, kinds.Count(k => k == "成功"));
        Assert.Equal(Requests - Stock, kinds.Count(k => k == "售完"));
        Assert.Equal(0, sut.Remaining());
    }
}
```

### 怎麼證明它有用

貼好、全綠之後,自己改壞兩次確認接好了:

- 把受測服務的鎖拿掉跑一次,`P01_同時搶購每筆回應都歸得了類` 要紅(成功筆數超過庫存;拿掉鎖還是綠,先看讀與寫之間有沒有暫停點)。
- 把「庫存不足」改成回 500 跑一次,`P01` 要紅、訊息列出那幾筆「歸不了類:500」。這一種改壞,只斷言最終庫存的寫法照樣綠——就是這一節要補的洞。

工具鏈用夾具實跑過(2026-12-20,.NET 9、xUnit 2.9.3):正確版綠;拿掉鎖時 `P01` 與只看最終狀態的對照測試都紅;拒絕改回 500 時只有 `P01` 紅。斷言只用 `Assert.Equal`,不用 `Assert.True`、`Assert.False`、`Assert.All`(跟 T2、T4 同一套)。
