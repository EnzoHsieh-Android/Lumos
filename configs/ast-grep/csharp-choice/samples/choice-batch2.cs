// 第二批選擇點樣本([[Projects/CSharp型錄與業務選擇點_計劃]] 範圍 1、3,條款 S2、S6):CS-48 起的業務寫法 22 列(EF Core 查詢與關聯、外呼韌性、授權、
// 金額與文化、交易邊界、併發版本)。不插進既有樣本檔(api.cs、choice.cs 等):行指紋與標記比對看那一行與前後各兩行,插進去會動到既有標記的行號與上下文。
// HIT 標在命中節點開始的那一行(樣本核對只看節點起始行):「整個呼叫」的列從接收者開頭起算,所以換行的鏈式寫法標在鏈的第一行;方法名與列舉成員名的列標在
// 那個識別字那一行。CS-49、CS-57、CS-66、CS-69、CS-70、CS-71 是空號,不標;Endpoints 那段的 RequireAuthorization 留作沒有標記的對照。
// 這支檔只求剖得出語法樹,不求編得過(標記格式同 choice.cs)。

using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using Microsoft.EntityFrameworkCore;
using System.Net.Http;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Http.Resilience;
using Polly.Retry;
using System;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Mvc;
using System.Globalization;
using System.Transactions;

namespace Sample;

public class Repo
{
    private readonly ShopDb db;
    public Repo(ShopDb db) { this.db = db; }
    public Task<Order?> FirstOrDefaultAsync(int id) => Task.FromResult<Order?>(null); // MISS CS-50
    public Task<Order> SingleAsync(int id) => Task.FromResult(new Order()); // MISS CS-51
    public IQueryable<Order> ThenInclude(string s) => db.Orders; // MISS CS-48

    public async Task Run(int id, CancellationToken ct, Repo other, ShopDb? maybe)
    {
        var a = await db.Orders.Include(o => o.Lines).ThenInclude(l => l.Product).FirstOrDefaultAsync(o => o.Id == id, ct); // HIT CS-48 CS-50
        var b = await db.Orders // HIT CS-48
            .Include(o => o.Lines)
                .ThenInclude(l => l.Product) // MISS CS-48
            .AsNoTracking()
            .SingleAsync(o => o.Id == id, ct); // HIT CS-51
        var c = await db.Orders.Include(o => o.Lines).ThenInclude(l => l.Product).ThenInclude(p => p.Supplier).ToListAsync(ct); // HIT CS-48
        var d = await db.Orders.Include(o => o.Lines).ToListAsync(ct); // MISS CS-48
        var e = await other.FirstOrDefaultAsync(id); // HIT CS-50
        var f = await other.SingleAsync(id); // HIT CS-51
        var g = await maybe?.Orders.FirstOrDefaultAsync(ct); // HIT CS-50
        var h = await FirstOrDefaultAsync(id); // MISS CS-50
        var i = await SingleAsync(id); // MISS CS-51
        var j = db.Orders.FirstOrDefault(o => o.Id == id); // MISS CS-50
        var k = db.Orders.Single(o => o.Id == id); // MISS CS-51
        var l = await db.Orders.FirstAsync(o => o.Id == id, ct); // MISS CS-50 CS-51
        var m = await db.Orders.SingleOrDefaultAsync(o => o.Id == id, ct); // MISS CS-50 CS-51
        System.Func<int, Task<Order>> n = other.SingleAsync; // MISS CS-51
        System.Func<int, Task<Order?>> o2 = other.FirstOrDefaultAsync; // MISS CS-50
        var p = ThenInclude("x"); // MISS CS-48
        var q = db.Orders.Include(o => o.Lines);
        q.ThenInclude(l => l.Product); // MISS CS-48
        var r = q.ThenInclude(l => l.Product); // HIT CS-48
    }
}

public class ShopDb : DbContext
{
    public DbSet<Order> Orders => Set<Order>();
}
public class Order { public int Id; public System.Collections.Generic.List<Line> Lines = new(); }
public class Line { public Product Product = new(); }
public class Product { public Supplier Supplier = new(); }
public class Supplier { }

public class Repo2
{
    private readonly ShopDb db;
    public IQueryable<Order> Include(string s) => db.Orders; // MISS CS-64
    public Task<Order> FirstAsync(int id) => Task.FromResult(new Order()); // MISS CS-67
    public Task<Order?> SingleOrDefaultAsync(int id) => Task.FromResult<Order?>(null); // MISS CS-68

    public async Task Run(int id, CancellationToken ct, Repo2 other, ShopDb? maybe)
    {
        var a = await db.Orders.Include(o => o.Lines).ToListAsync(ct); // HIT CS-64
        var b = await db.Orders // HIT CS-64
            .Include(o => o.Lines) // MISS CS-64
            .AsNoTracking()
            .FirstAsync(o => o.Id == id, ct); // HIT CS-67
        var c = await db.Orders.Include(o => o.Lines).ThenInclude(l => l.Product).ToListAsync(ct); // MISS CS-64
        var d = await db.Orders.Include(o => o.Customer).Include(o => o.Lines).ThenInclude(l => l.Product).ToListAsync(ct); // HIT CS-64
        var e = db.Orders.Include("Lines"); // HIT CS-64
        var q = db.Orders.AsQueryable();
        q.Include(o => o.Lines); // MISS CS-64
        var f = Include("x"); // MISS CS-64
        var g = await db.Orders.IgnoreQueryFilters().OrderBy(o => o.Id).ToListAsync(ct); // HIT CS-65
        var h = await db.Orders // HIT CS-65
            .IgnoreQueryFilters() // MISS CS-65
            .ToListAsync(ct);
        var i = await db.Orders.OrderBy(o => o.Id).ToListAsync(ct); // MISS CS-65
        System.Func<IQueryable<Order>> j = db.Orders.IgnoreQueryFilters; // MISS CS-65
        q.IgnoreQueryFilters(); // MISS CS-65
        var k = await db.Orders.FirstAsync(o => o.Id == id, ct); // HIT CS-67
        var k = await db.Orders.FirstAsync(o => o.Id == id, ct); // MISS CS-68
        var l = await other.FirstAsync(id); // HIT CS-67
        var m = await maybe?.Orders.FirstAsync(ct); // HIT CS-67
        var n = await FirstAsync(id); // MISS CS-67
        var o2 = db.Orders.First(o => o.Id == id); // MISS CS-67
        var p = await db.Orders.FirstOrDefaultAsync(o => o.Id == id, ct); // MISS CS-67 CS-68
        var r = await db.Orders.SingleAsync(o => o.Id == id, ct); // MISS CS-67 CS-68
        var s = await db.Orders.SingleOrDefaultAsync(o => o.Id == id, ct); // HIT CS-68
        var s = await db.Orders.SingleOrDefaultAsync(o => o.Id == id, ct); // MISS CS-67
        var t = await other.SingleOrDefaultAsync(id); // HIT CS-68
        var u = await SingleOrDefaultAsync(id); // MISS CS-68
        var v = db.Orders.SingleOrDefault(o => o.Id == id); // MISS CS-68
        System.Func<int, Task<Order>> w = other.FirstAsync; // MISS CS-67
    }
}

public class Pay
{
    private readonly HttpClient http;
    public Pay(HttpClient http) { this.http = http; }
    public HttpResponseMessage EnsureSuccessStatusCode() => new(); // MISS CS-52 CS-53

    public async Task<string> Charge(HttpContent body, CancellationToken ct, bool strict, int n, Pay x, Task<Pay> t)
    {
        var resp = await http.PostAsync("/charge", body, ct);
        resp.EnsureSuccessStatusCode(); // MISS CS-52 CS-53
        resp.EnsureSuccessStatusCode(); // HIT CS-15
        var text = await resp.EnsureSuccessStatusCode().Content.ReadAsStringAsync(ct); // HIT CS-52
        var r2 = (await http.GetAsync("/x", ct)).EnsureSuccessStatusCode(); // HIT CS-52
        Send().EnsureSuccessStatusCode(); // HIT CS-52
        var r3 = EnsureSuccessStatusCode(); // MISS CS-52
        System.Func<HttpResponseMessage> r4 = resp.EnsureSuccessStatusCode; // MISS CS-52
        if (strict) { resp.EnsureSuccessStatusCode(); } // HIT CS-53
        if (strict)
        {
            // 註解不算一句
            resp.EnsureSuccessStatusCode(); // HIT CS-53
        }
        if (strict) resp.EnsureSuccessStatusCode(); // MISS CS-53
        if (strict) { EnsureSuccessStatusCode(); } // MISS CS-53
        if (strict) { (await http.GetAsync("/y", ct)).EnsureSuccessStatusCode(); } // MISS CS-53
        if (strict) { Send().EnsureSuccessStatusCode(); } // MISS CS-53
        if (strict) { x.Send().Result.EnsureSuccessStatusCode(); } // MISS CS-53
        if (strict) { (await t).Resp.EnsureSuccessStatusCode(); } // MISS CS-53
        if (strict) { x.Resp.EnsureSuccessStatusCode(); } // HIT CS-53
        return text;
    }

    private HttpResponseMessage Send() => new();
}

public static class Wiring
{
    public static void Add(IServiceCollection services, IHttpClientBuilder b, int n)
    {
        services.AddHttpClient<Pay>().AddStandardResilienceHandler(); // HIT CS-55
        services.AddHttpClient("pay") // HIT CS-55
            .AddStandardResilienceHandler(o => // MISS CS-55
            {
                o.Retry.DisableForUnsafeHttpMethods(); // MISS CS-54
                o.Retry.DisableForUnsafeHttpMethods(); // HIT CS-15
                o.Retry.MaxRetryAttempts = 3; // HIT CS-56
                o.Retry.MaxRetryAttempts = 1; // MISS CS-56
                o.Retry.MaxRetryAttempts = n; // MISS CS-56
                o.CircuitBreaker.MinimumThroughput = 3; // MISS CS-56
            });
        services.AddHttpClient("refund") // HIT CS-55
            .AddStandardResilienceHandler(o =>
            {
                o.Retry.DisableForUnsafeHttpMethods(); // HIT CS-54
            });
        var hb = b.AddStandardResilienceHandler(o => o.Retry.DisableForUnsafeHttpMethods()); // HIT CS-55
        var hc = b.AddStandardResilienceHandler(o => o.Retry.DisableForUnsafeHttpMethods()); // MISS CS-54
        b.AddStandardResilienceHandler(); // MISS CS-55
        var hd = b.AddResilienceHandler("x", p => { }); // MISS CS-55
        Action<IHttpClientBuilder> f = b => b.AddStandardResilienceHandler(); // MISS CS-55
        services.AddHttpClient("quote").AddStandardResilienceHandler().Configure(o => { }); // MISS CS-55
        var opts = new RetryStrategyOptions { MaxRetryAttempts = 5 }; // HIT CS-56
        var keep = opts.MaxRetryAttempts; // MISS CS-56
    }
}

public static class Shapes
{
    // 運算式本體與 lambda 本體:接收者不是呼叫時不收(回傳 void 時拿掉會剩「=> r」編不過),接收者是呼叫時照收
    public static void Verify(HttpResponseMessage r) => r.EnsureSuccessStatusCode(); // MISS CS-52
    public static System.Action<HttpResponseMessage> Verifier() => r => r.EnsureSuccessStatusCode(); // MISS CS-52
    public static void AddDefaults(IHttpClientBuilder b) => b.AddStandardResilienceHandler(); // MISS CS-55
    public static void Check() => Send().EnsureSuccessStatusCode(); // HIT CS-52
    public static void AddPay(IServiceCollection s) => s.AddHttpClient<Pay>().AddStandardResilienceHandler(); // HIT CS-55
    private static HttpResponseMessage Send() => new();
}

public static class Endpoints
{
    public static RouteGroupBuilder RequireAuthorization(string s) => null!;

    public static void Map(WebApplication app, RouteGroupBuilder g)
    {
        app.MapPost("/orders", () => "ok").RequireAuthorization();
        app.MapDelete("/orders/{id}", (int id) => "ok")
            .RequireAuthorization("AdminOnly");
        app.MapGet("/health", () => "ok");
        g.RequireAuthorization();
        var secured = app.MapGroup("/admin").RequireAuthorization("AdminOnly");
        var again = g.RequireAuthorization();
        var bare = RequireAuthorization("x");
        var open = app.MapGet("/open", () => "ok").AllowAnonymous();
    }
}

[ApiController]
[Authorize] // MISS CS-58
public class OrdersController : ControllerBase
{
    [HttpDelete("{id}")]
    [Authorize(Roles = "Admin")] // HIT CS-58
    public IActionResult Delete(int id) => NoContent();

    [HttpPost, Authorize(Policy = "CanCreate")] // HIT CS-58
    public IActionResult Create() => Ok();

    [AllowAnonymous] // MISS CS-58
    [HttpGet("ping")] // MISS CS-58
    public IActionResult Ping() => Ok();

    [MyAuthorize("x")] // MISS CS-58
    public IActionResult Custom() => Ok();

    [Authorize()] // MISS CS-58
    public IActionResult Empty() => Ok();

    [Microsoft.AspNetCore.Authorization.Authorize(AuthenticationSchemes = "Bearer")] // HIT CS-58
    public IActionResult Scheme() => Ok();

    [AuthorizeAttribute("AdminOnly")] // HIT CS-58
    public IActionResult Long() => Ok();
}
public class MyAuthorizeAttribute : Attribute { public MyAuthorizeAttribute(string s) { } }

public class Money
{
    public CultureInfo CurrentCulture { get; set; } = CultureInfo.InvariantCulture; // MISS CS-60
    public static string Fmt(decimal v, Money m)
    {
        var a = decimal.Round(v, 2, MidpointRounding.AwayFromZero); // MISS CS-59
        var a = decimal.Round(v, 2, MidpointRounding.AwayFromZero); // HIT CS-44
        var b = Decimal.Round(v, 0, MidpointRounding.ToZero); // HIT CS-59
        var c = decimal.Round(v * 0.05m, 2, MidpointRounding.ToPositiveInfinity); // HIT CS-59
        var d = decimal.Round(v, 2, MidpointRounding.ToEven); // MISS CS-59
        var e = decimal.Round(v, 2); // MISS CS-59
        var f = decimal.Round(v, MidpointRounding.AwayFromZero); // MISS CS-59
        var g = Math.Round(v, 2, MidpointRounding.AwayFromZero); // MISS CS-59
        var h = m.Round(v, 2, MidpointRounding.AwayFromZero); // MISS CS-59
        var s1 = v.ToString("N2", CultureInfo.CurrentCulture); // HIT CS-60
        var s2 = v.ToString("N2", System.Globalization.CultureInfo.CurrentCulture); // HIT CS-60
        var s3 = v.ToString("F2", CultureInfo.InvariantCulture); // MISS CS-60
        var ui = CultureInfo.CurrentUICulture; // MISS CS-60
        var th = Thread.CurrentThread.CurrentCulture; // MISS CS-60
        var own = m.CurrentCulture; // MISS CS-60
        CultureInfo.CurrentCulture = own; // MISS CS-60
        return s1 + s2 + s3;
    }
    public decimal Round(decimal v, int n, MidpointRounding r) => v;
}

public class Money2
{
    public CultureInfo InvariantCulture { get; set; } = CultureInfo.CurrentCulture; // MISS CS-74
    public static string Fmt(decimal v, double x, Money2 m)
    {
        var a = Math.Round(v, 2, MidpointRounding.ToZero); // HIT CS-73
        var a = Math.Round(v, 2, MidpointRounding.ToZero); // MISS CS-75 CS-59
        var b = Math.Round(v * 0.05m, 0, MidpointRounding.ToNegativeInfinity); // HIT CS-73
        var b = Math.Round(v * 0.05m, 0, MidpointRounding.ToNegativeInfinity); // MISS CS-75
        var c = Math.Round(x, 1, MidpointRounding.ToPositiveInfinity); // HIT CS-73
        var c = Math.Round(x, 1, MidpointRounding.ToPositiveInfinity); // MISS CS-75
        var d = Math.Round(v, 2, MidpointRounding.AwayFromZero); // MISS CS-73 CS-75
        var d = Math.Round(v, 2, MidpointRounding.AwayFromZero); // HIT CS-44
        var e = Math.Round(v, 2, MidpointRounding.ToEven); // MISS CS-73 CS-75
        var f = Math.Round(v, 2); // MISS CS-73
        var g = m.Round(v, 2, MidpointRounding.ToZero); // MISS CS-73
        var g = m.Round(v, 2, MidpointRounding.ToZero); // HIT CS-75
        var h = decimal.Round(v, 2, MidpointRounding.ToNegativeInfinity); // HIT CS-59
        var h = decimal.Round(v, 2, MidpointRounding.ToNegativeInfinity); // MISS CS-75 CS-73
        var i = Math.Round(v, MidpointRounding.ToZero); // HIT CS-75
        var i = Math.Round(v, MidpointRounding.ToZero); // MISS CS-73
        var j = decimal.Round(v, MidpointRounding.ToPositiveInfinity); // HIT CS-75
        var j = decimal.Round(v, MidpointRounding.ToPositiveInfinity); // MISS CS-59
        var k = Math.Round(x, System.MidpointRounding.ToNegativeInfinity); // HIT CS-75
        var mode = MidpointRounding.ToZero; // HIT CS-75
        var l = Math.Round(v, 2, mode); // MISS CS-73 CS-75
        var n = Math.Round(v, MidpointRounding.AwayFromZero); // MISS CS-75
        var o = MyRounding.ToZero; // MISS CS-75
        var s1 = v.ToString("F2", CultureInfo.InvariantCulture); // HIT CS-74
        var s1 = v.ToString("F2", CultureInfo.InvariantCulture); // MISS CS-60
        var s2 = decimal.Parse("1.5", System.Globalization.CultureInfo.InvariantCulture); // HIT CS-74
        var s3 = v.ToString("N2", CultureInfo.CurrentCulture); // MISS CS-74
        var s4 = CultureInfo.InvariantCulture.TextInfo; // HIT CS-74
        var own = m.InvariantCulture; // MISS CS-74
        var inv = string.Format(CultureInfo.CurrentUICulture, "{0}", v); // MISS CS-74
        return s1 + s3;
    }
    public decimal Round(decimal v, int n, MidpointRounding r) => v;
}
public enum MyRounding { ToZero, ToNegativeInfinity } // MISS CS-75

public enum MyFlow { Enabled, Suppress, Required, RequiresNew } // MISS CS-61 CS-62 CS-63

public class Flow
{
    public MyFlow Required { get; set; } // MISS CS-62
    public void Run(Flow f)
    {
        using (var a = new TransactionScope(TransactionScopeOption.RequiresNew)) { a.Complete(); } // HIT CS-61
        using (var b = new TransactionScope(System.Transactions.TransactionScopeOption.RequiresNew, TimeSpan.FromSeconds(5))) { } // HIT CS-61
        using (var c = new TransactionScope(TransactionScopeOption.Required)) { c.Complete(); } // HIT CS-62
        using (var d = new TransactionScope(TransactionScopeOption.Required, new TransactionOptions(), TransactionScopeAsyncFlowOption.Enabled)) { } // HIT CS-62
        using (var e = new TransactionScope(TransactionScopeOption.Suppress)) { e.Complete(); } // HIT CS-63
        var opt = TransactionScopeOption.Suppress; // HIT CS-63
        using (var g = new TransactionScope()) { g.Complete(); } // MISS CS-61 CS-62 CS-63
        using (var h = new TransactionScope(TransactionScopeAsyncFlowOption.Suppress)) { } // MISS CS-63
        using (var i = new TransactionScope(TransactionScopeAsyncFlowOption.Enabled)) { } // MISS CS-61 CS-62 CS-63
        var m1 = MyFlow.RequiresNew; // MISS CS-61
        var m2 = MyFlow.Required; // MISS CS-62
        var m3 = MyFlow.Suppress; // MISS CS-63
        var own = f.Required; // MISS CS-62
        var r = Required.ToString(); // MISS CS-62
    }
}

public class PayDb : DbContext
{
    public DbSet<Payment> Payments => Set<Payment>();
    public DbSet<Doc> Docs => Set<Doc>();
}

public class DocSvc
{
    private readonly PayDb db;
    public async Task Update(Doc doc, string title, int clientVersion, byte[] stamp, Holder h, bool strict)
    {
        db.Entry(doc).Property(d => d.Version).OriginalValue = clientVersion; // HIT CS-72
        db.Entry(doc).Property("Stamp").OriginalValue = stamp; // HIT CS-72
        if (strict) { db.Entry(doc).Property(d => d.Version).OriginalValue = clientVersion; } // HIT CS-72
        if (strict) db.Entry(doc).Property(d => d.Version).OriginalValue = clientVersion; // MISS CS-72
        var seen = db.Entry(doc).Property(d => d.Version).OriginalValue; // MISS CS-72
        db.Entry(doc).Property(d => d.Version).CurrentValue = clientVersion; // MISS CS-72
        h.OriginalValue = 3; // MISS CS-72
        db.Entry(doc).Property(d => d.Version).IsModified = true; // MISS CS-72
        doc.Title = title;
        await db.SaveChangesAsync(); // MISS CS-72
    }
}
public class Payment { public string Key = ""; public decimal Amount; }
public class Doc { public string Title = ""; public int Version; public byte[] Stamp = new byte[0]; }
public class Holder { public int OriginalValue; }
