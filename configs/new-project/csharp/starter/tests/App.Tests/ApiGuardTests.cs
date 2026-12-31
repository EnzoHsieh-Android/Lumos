// 範本產生,還沒有人看過(lumos init 放的守門測試)
// 端點與資料表由程式自己列出來,加新功能不用回來改這支。
// 紅了照訊息補。真的不適用就放行(要寫理由,每次推送都會點名):
//   lumos lint-waive "api:<檢查>:<名字>" --rule dotnet-checks --note "<為什麼不適用>"(訊息開頭那一段就是)
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Security.Claims;
using System.Text.Json;
using System.Text.RegularExpressions;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Http.Metadata;
using Microsoft.AspNetCore.Mvc.Controllers;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.AspNetCore.Routing;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyModel;
using Xunit;

public sealed partial class ApiGuardTests(WebApplicationFactory<Program> app) : IClassFixture<WebApplicationFactory<Program>>
{
    [Fact]
    public async Task Every_endpoint_states_who_may_call_it()
    {
        // 整站預設要登入(FallbackPolicy)時,沒寫的端點也進不去。拿一個沒登入的人去問,不是只看有沒有設
        using var scope = app.Services.CreateScope();
        var policies = scope.ServiceProvider.GetService<IAuthorizationPolicyProvider>();
        var policy = policies is null ? null : await policies.GetFallbackPolicyAsync();
        var nobody = new ClaimsPrincipal(new ClaimsIdentity());
        var closed = policy is not null
            && !(await scope.ServiceProvider.GetRequiredService<IAuthorizationService>().AuthorizeAsync(nobody, null, policy)).Succeeded;
        var bad = Bad("公開", from e in Endpoints()
                            where !closed && !Has<IAllowAnonymous>(e) && !Has<IAuthorizeData>(e) && !Has<AuthorizationPolicy>(e)
                            select (Name(e), "沒登入也打得到。整站用 SetFallbackPolicy 預設要登入;真的要公開就寫 AllowAnonymous()"));
        Assert.True(bad == "", bad);
    }

    [Fact]
    public void No_endpoint_sends_a_table_row_as_is()
    {
        var tables = Tables();
        var bad = Bad("回應", from e in Endpoints()
                            from t in Sends(e).SelectMany(Unwrap).Where(tables.Contains).Distinct()
                            select (Name(e), $"直接把資料表 {t.Name} 送出去,內部欄位會跟著外流;改回專用的回應型別"));
        Assert.True(bad == "", bad);
    }

    [Fact]
    public void No_endpoint_accepts_a_table_row_as_is()
    {
        var tables = Tables();
        var bad = Bad("請求", from e in Endpoints()
                            from t in Receives(e).SelectMany(Unwrap).Where(tables.Contains).Distinct()
                            select (Name(e), $"直接收資料表 {t.Name},每個欄位都對外開放,之後加的內部欄位也會;改收專用的請求型別"));
        Assert.True(bad == "", bad);
    }

    [Fact]
    public void No_money_is_floating_point()
    {
        var bad = Bad("金額", from p in Fields()
                            where Unwrap(p.PropertyType).Any(t => t == typeof(double) || t == typeof(float)) && Word().Matches(p.Name).Any(w => Money.Contains(w.Value.ToLowerInvariant()))
                            select (Name(p), "金額用浮點會有誤差;改用 decimal,或用整數存最小單位"));
        Assert.True(bad == "", bad);
    }

    // ── 底下是怎麼列的 ──

    List<RouteEndpoint> Endpoints()
    {
        var all = app.Services.GetRequiredService<EndpointDataSource>().Endpoints.OfType<RouteEndpoint>().ToList();
        Assert.True(all.Count > 0, "一個端點都沒列到:這支測試等於沒檢查");
        return all;
    }

    static bool Has<T>(Endpoint e) where T : class => e.Metadata.GetMetadata<T>() is not null;

    static MethodInfo? Action(Endpoint e) => e.Metadata.GetMetadata<ControllerActionDescriptor>()?.MethodInfo;

    static string Name(RouteEndpoint e) =>
        $"{string.Join(",", e.Metadata.GetMetadata<IHttpMethodMetadata>()?.HttpMethods ?? ["ANY"])} /{e.RoutePattern.RawText?.Trim('/')}";

    // 泛型用定義那一份的名字:裝了什麼型別、哪一版組件都不進名字,不然版本一升放行就對不上
    static string Name(PropertyInfo p) =>
        $"{(p.DeclaringType!.IsGenericType ? p.DeclaringType.GetGenericTypeDefinition() : p.DeclaringType).FullName}.{p.Name}";

    static IEnumerable<Type> Sends(Endpoint e) => e.Metadata.GetOrderedMetadata<IProducesResponseTypeMetadata>()
        .Where(p => p.StatusCode is >= 200 and < 300).Select(p => p.Type).Append(Action(e)?.ReturnType).OfType<Type>();

    static IEnumerable<Type> Receives(Endpoint e) => e.Metadata.GetOrderedMetadata<IAcceptsMetadata>().Select(a => a.RequestType)
        .Concat(Action(e)?.GetParameters().Select(p => p.ParameterType) ?? []).OfType<Type>();

    static Type Bare(Type t) => Nullable.GetUnderlyingType(t) ?? t;

    // 型別本身,加上陣列與泛型裡面包的(List<T>、Task<ActionResult<T>>)
    static IEnumerable<Type> Unwrap(Type t) => t.IsArray ? Unwrap(t.GetElementType()!) : t.GetGenericArguments().SelectMany(Unwrap).Append(Bare(t));

    static readonly HashSet<string> OwnNames = [.. DependencyContext.Default!.RuntimeLibraries.Where(l => l.Type == "project").Select(l => l.Name)];

    static bool Own(Type t) => t.Assembly.GetName().Name is { } n && OwnNames.Contains(n) && t.Assembly != typeof(ApiGuardTests).Assembly;

    // 資料表:問 EF 的模型(寫在 DbSet 或 OnModelCreating 都算)
    HashSet<Type> Tables()
    {
        using var scope = app.Services.CreateScope();
        var contexts = OwnNames.Where(n => n != typeof(ApiGuardTests).Assembly.GetName().Name).SelectMany(n => Assembly.Load(n).GetTypes())
            .Where(t => !t.IsAbstract && Bases(t).Any(b => b.FullName == "Microsoft.EntityFrameworkCore.DbContext")).ToList();
        // 帶型別參數的:有不帶參數的子類別就看子類別;沒有的話不知道實際裝了什麼,問不到
        var closed = contexts.Where(t => !t.ContainsGenericParameters).ToList();
        var used = closed.SelectMany(Bases).Where(b => b.IsGenericType).Select(b => b.GetGenericTypeDefinition()).ToHashSet();
        var bad = Bad("模型", (from t in closed
                             where scope.ServiceProvider.GetService(t) is null
                             select (t.FullName!, "這個 DbContext 沒註冊進服務,問不到它的資料表,等於沒檢查"))
                            .Concat(from t in contexts.Except(closed)
                                    where !used.Contains(t)
                                    select (t.FullName!, "這個 DbContext 帶型別參數,問不到它的資料表,等於沒檢查;寫一個不帶型別參數的子類別,註冊那一個")));
        Assert.True(bad == "", bad);
        return [.. closed.Select(scope.ServiceProvider.GetService).OfType<object>().SelectMany(Entities)];
    }

    // 用反射問,這支測試就不必綁 EF 的版本;專案沒用 EF 也編得過
    static IEnumerable<Type> Entities(object context)
    {
        var model = context.GetType().GetProperty("Model")!;
        var all = (System.Collections.IEnumerable)model.PropertyType.GetMethod("GetEntityTypes", Type.EmptyTypes)!.Invoke(model.GetValue(context), null)!;
        // 值物件、沒有主鍵的查詢結果、框架自己產的中介表不算資料表
        return all.Cast<object>().Where(e => !(bool)Ask(e, "IsOwned")! && Ask(e, "FindPrimaryKey") is not null && !(bool)Ask(e, "get_HasSharedClrType")!)
            .Select(e => (Type)Ask(e, "get_ClrType")!);
    }

    static object? Ask(object entity, string method) =>
        entity.GetType().GetInterfaces().Select(i => i.GetMethod(method, Type.EmptyTypes)).First(m => m is not null)!.Invoke(entity, null);

    static IEnumerable<Type> Bases(Type t) => t.BaseType is { } b ? Bases(b).Prepend(b) : [];

    // 對外收送的型別與資料表,連同它們裡面用到的自己寫的型別
    IEnumerable<PropertyInfo> Fields()
    {
        var seen = new HashSet<Type>();
        var todo = new Queue<Type>(Endpoints().SelectMany(e => Sends(e).Concat(Receives(e))).SelectMany(Unwrap).Concat(Tables()));
        while (todo.TryDequeue(out var t))
            if (Own(t) && !t.IsEnum && seen.Add(t))
                foreach (var p in t.GetProperties().SelectMany(p => Unwrap(p.PropertyType)))
                    todo.Enqueue(p);
        return seen.SelectMany(t => t.GetProperties().Where(p => p.DeclaringType == t || !Own(p.DeclaringType!)));
    }

    static readonly HashSet<string> Money = ["price", "prices", "amount", "amounts", "cost", "costs", "fee", "fees", "balance", "balances", "salary", "salaries", "budget", "budgets", "payment", "payments",
        "discount", "discounts", "tax", "taxes", "refund", "refunds", "deposit", "deposits", "revenue", "revenues", "subtotal", "subtotals", "money"];

    [GeneratedRegex("[A-Z]?[a-z]+|[A-Z]+(?![a-z])")]
    private static partial Regex Word();

    // 沒放行的每一處各一行;全部合格是空字串。反引號換成單引號:印出來的放行指令也是這樣換,貼上去才對得上
    static string Bad(string what, IEnumerable<(string Name, string Why)> found)
    {
        var bad = found.Select(x => (Key: $"api:{what}:{Here} {x.Name}".Replace('`', '\''), x.Why)).Where(x => !Waived().Contains(x.Key)).Select(x => $"  {x.Key} → {x.Why}").Distinct().ToList();
        return bad.Count == 0 ? "" : $"{bad.Count} 處要補:\n{string.Join("\n", bad)}";
    }

    // 這支測試所在的專案資料夾(從版本庫根算起)。放行是整個版本庫共用一份:名字帶著它,別的資料夾裡同名的網站才不會一起放掉
    static readonly string Here = Where();

    // 從這支原始檔往上找專案檔,輸出資料夾搬到別處也認得;建置時把原始檔路徑換掉的(重現式建置),改從輸出資料夾往上找。
    // 根先認 .git:子專案自己也可能有 .lumos,認它的話兩個子專案的名字又會一樣
    static string Where([CallerFilePath] string source = "")
    {
        var start = new DirectoryInfo(File.Exists(source) ? Path.GetDirectoryName(source)! : AppContext.BaseDirectory);
        var home = Up(start, d => d.EnumerateFiles("*.csproj").Any()) ?? start;
        var root = Up(home, d => Path.Exists(Path.Combine(d.FullName, ".git"))) ?? Up(home, d => Directory.Exists(Path.Combine(d.FullName, ".lumos"))) ?? home;
        return Path.GetRelativePath(root.FullName, home.FullName).Replace('\\', '/');
    }

    static DirectoryInfo? Up(DirectoryInfo? dir, Func<DirectoryInfo, bool> hit)
    {
        while (dir is not null && !hit(dir)) dir = dir.Parent;
        return dir;
    }

    // 放行檔由 lumos lint-waive 寫,跟其他檢查同一份
    static HashSet<string> Waived()
    {
        var dir = Up(new DirectoryInfo(AppContext.BaseDirectory), d => File.Exists(Path.Combine(d.FullName, ".lumos", "lint-waivers.json")));
        if (dir is null) return [];
        using var doc = JsonDocument.Parse(File.ReadAllText(Path.Combine(dir.FullName, ".lumos", "lint-waivers.json")));
        return [.. doc.RootElement.GetProperty("waivers").EnumerateArray().Select(w => w.GetProperty("key").GetString()!)
            .Where(k => k.StartsWith("api:", StringComparison.Ordinal))];
    }
}
