# C# 行為測試範本

型錄 [`checks-catalog.md`](checks-catalog.md)〈資安涵蓋〉節「誰抓」欄寫「範本 T<n>」的列,是「長相看不出錯、要把應用程式跑起來才知道」的檢查。這份檔放那些測試範本:一組一節,標題 `## T<n> <名稱>`,型錄用「範本 T<n>」指過來(放法比照 Kotlin 的 `skills/kotlin-idioms/test-templates.md`;[[Projects/CSharp資安靜態檢查_計劃]] 範圍 3)。目前 T1、T2 是這一類;之後再有 C# 的行為測試範本就接著往下編號。

T3 是另一類:它不是資安檢查、型錄不會指過來,是技能檔〈照假設檔寫查詢預算〉指過來的例子與指令細節(技能檔本體有行數上限,長例子放這裡)。

範本要專案自己貼進測試專案、接進自己的測試流程才有用;工具不檢查它在不在、有沒有人跑。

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
- **OWN05 夾帶欄位**:甲建立與修改自己的資料時多送一個擁有者欄位,之後這一筆要還在甲名下(甲讀得到)。抓的是「請求直接綁實體」:這種寫法下前五支全綠(實測),因為擁有者比對還在,只是擁有者可以被請求改掉。寫法見 `SKILL.md`〈個資與外洩〉的〈請求不直接綁實體〉。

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

技能檔 [`SKILL.md`](SKILL.md)〈照假設檔寫查詢預算〉講為什麼要有假設檔與硬規則;這一節放動手時要抄的東西:假設檔最小例、把次數寫成結果檔的測試、三支指令各印什麼。這一節不是資安檢查,型錄的〈資安涵蓋〉不會指過來。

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
// 寫結果檔:沿用技能檔〈效能證據怎麼留〉的 CommandCounter(RunAsync 裡掛的那個),兩種資料量各量一次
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

實測(2026-12-08,.NET SDK 9.0.117、EF Core 9.0.0 的 SQLite 提供者、xUnit 2.9.2):這支測試接在技能檔〈效能證據怎麼留〉的最小專案裡編過、跑過,寫出的檔交給下面第三支指令讀得進去。

- **端點鍵要逐字相同。** 假設檔的鍵、結果檔的方法加路由、工具整理出的輪廓,三處是逐字比對(方法會先轉大寫);尾端多一條斜線、參數名不同、參數約束寫法不同,都會被當成不同端點。三處都直接抄框架回報的路由樣板。
- 這支測試只負責把數字寫出來,不下斷言;守住次數的還是技能檔〈效能證據怎麼留〉那支好例。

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
