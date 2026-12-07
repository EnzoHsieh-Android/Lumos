# C# 行為測試範本

型錄 [`checks-catalog.md`](checks-catalog.md)〈資安涵蓋〉節「誰抓」欄寫「範本 T<n>」的列,是「長相看不出錯、要把應用程式跑起來才知道」的檢查。這份檔放那些測試範本:一組一節,標題 `## T<n> <名稱>`,型錄用「範本 T<n>」指過來(放法比照 Kotlin 的 `skills/kotlin-idioms/test-templates.md`;[[Projects/CSharp資安靜態檢查_計劃]] 範圍 3)。之後再有 C# 的行為測試範本就接著編 T2。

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
