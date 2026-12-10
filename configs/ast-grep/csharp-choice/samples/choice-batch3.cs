// 第三批選擇點樣本([[Projects/CSharp選擇點第三批_計劃]] 條款 S2、S4、S9、S11;CS-76 起):常見業務寫法的兄弟互換(時間長度、條件取反、複合指派、捨入沒寫模式、比較器、次要排序、
// JSON 略過條件、切字串選項、去尾、取最後一筆、UTC 時刻、加總與平均、去重與左連接、每頁筆數、字串左右、集合差集、可空值取值、實體狀態、加月份)。
// 不插進既有樣本檔:行指紋與標記比對看那一行與前後各兩行,插進去會動到既有標記的行號與上下文。
// HIT 標在命中節點開始的那一行;「整個呼叫」的列從接收者開頭起算。這支檔只求剖得出語法樹,不求編得過(標記格式同 choice.cs)。

using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.Json;
using System.Text.Json.Serialization;
using System.Threading.Tasks;
using Microsoft.EntityFrameworkCore;

namespace Sample3;

public class Meter
{
    public double TotalMinutes { get; set; } // MISS CS-78
    public double TotalDays() => 0; // MISS CS-76
    public DateTime UtcDateTime { get; set; } // MISS CS-101
    public int Last(int a) => a; // MISS CS-97
}

public class Durations
{
    public void Run(TimeSpan ts, TimeSpan? maybe, Meter m, Job job)
    {
        var a = ts.TotalDays; // HIT CS-76
        var b = (job.End - job.Start).TotalHours; // HIT CS-77
        var c = ts.TotalMinutes; // HIT CS-78
        var d = maybe?.TotalSeconds; // HIT CS-79
        var e = job.Elapsed.TotalMilliseconds; // HIT CS-80
        var f = m.TotalDays(); // MISS CS-76
        m.TotalMinutes = 3; // MISS CS-78
        var g = new Meter { TotalMinutes = 5 }; // MISS CS-78
        var h = TotalHours.Zero; // MISS CS-77
        var i = ts.Seconds; // MISS CS-79
        var j = ts.Milliseconds; // MISS CS-80
        var k = job.At.UtcDateTime; // HIT CS-101
        var l = job.Maybe?.UtcDateTime; // HIT CS-101
        var n = job.At.DateTime; // MISS CS-101
        var due = job.Start.AddMonths(1); // HIT CS-120
        var due2 = job.Start.AddDays(30); // MISS CS-120
    }
}

public class Conditions
{
    public int Run(bool flag, Job job, List<int> xs, int n)
    {
        if (flag) n = 1; // HIT CS-81
        if (job.Done) n = 2; // HIT CS-81
        if (job.IsReady()) n = 3; // HIT CS-81
        while (flag) { flag = false; } // MISS CS-81
        var t = flag ? 1 : 2; // HIT CS-81
        if (flag) // HIT CS-81
        {
            n = n * 2;
        }
        do { n = 1; } while (flag); // MISS CS-81
        // 既有列優先:同一行有既有的運算子列會命中的東西(&&、比較、算術、!)時不挑,那一行留給既有列
        if (flag && job.Done) n = 4; // MISS CS-81
        if (flag) n = n + 1; // MISS CS-81
        var u = flag ? n + 1 : 2; // MISS CS-81
        var w = n + (flag ? 1 : 2); // MISS CS-81
        if (xs.Any(x => x > 3)) n = 9; // MISS CS-81
        if (!flag) n = 5; // MISS CS-81
        if (job.Log.IsEnabled(LogLevel.Debug)) n = 8; // MISS CS-81
        if (n > 3) n = 6; // MISS CS-81
        if (job is null) n = 7; // MISS CS-81
        var keep = flag; // MISS CS-81
        return n;
    }
}

public class Ledger
{
    public event EventHandler? Changed;
    public decimal Balance;
    public int Stock;
    public string Log = "";

    public void Run(decimal amount, int qty, Ledger other, Action<int> cb)
    {
        Balance += amount; // HIT CS-82
        if (qty > 0)
        {
            Stock += qty; // HIT CS-82
        }
        // 既有列優先:指派裡或同一句有二元、前綴運算式時不挑
        other.Stock += qty * 2; // MISS CS-82
        Balance -= amount * 2; // MISS CS-83
        if (qty > 0) Stock += qty; // MISS CS-82
        if (qty > 0) Stock -= qty; // MISS CS-83
        Balance -= amount; // HIT CS-83
        other.Stock -= qty; // HIT CS-83
        Changed += OnChanged; // MISS CS-82
        Changed -= OnChanged; // MISS CS-83
        other.Changed += (s, e) => { }; // MISS CS-82
        other.Changed -= other.HandleChanged; // MISS CS-83
        for (var i = 0; i < qty; i += 2) { } // MISS CS-82
        for (var i = qty; i > 0; i -= 2) { } // MISS CS-83
        Changed += Record; // MISS CS-82
        Changed -= Record; // MISS CS-83
        Stock++;
        Stock--;
    }
    private void OnChanged(object? s, EventArgs e) { }
    private void HandleChanged(object? s, EventArgs e) { }
    private void Record(object? s, EventArgs e) { }
}

public class Rounding
{
    public void Run(double x, decimal v, MidpointRounding mode)
    {
        var a = Math.Round(x, 2); // HIT CS-84
        var b = Math.Round(v * 0.05m, 0); // HIT CS-84
        var c = Math.Round(x); // HIT CS-85
        var d = decimal.Round(v, 2); // HIT CS-86
        var e = Decimal.Round(v, 1); // HIT CS-86
        var f = decimal.Round(v); // HIT CS-87
        var g = Math.Round(x, MidpointRounding.ToEven); // MISS CS-84 CS-85
        var h = Math.Round(x, 2, MidpointRounding.AwayFromZero); // MISS CS-84 CS-85
        var i = decimal.Round(v, MidpointRounding.ToZero); // MISS CS-86 CS-87
        var j = decimal.Round(v, 2, MidpointRounding.ToEven); // MISS CS-86 CS-87
        var k = Math.Truncate(x); // HIT CS-96
        var l = decimal.Truncate(v); // HIT CS-96
        var m = Math.Floor(x); // MISS CS-96
    }
}

public class Texts
{
    public void Run(string s, string t, List<string> names)
    {
        var a = new Dictionary<string, int>(StringComparer.Ordinal); // HIT CS-88
        var b = names.Distinct(StringComparer.OrdinalIgnoreCase); // HIT CS-89
        var c = string.Equals(s, t, StringComparison.Ordinal); // MISS CS-88
        var d = string.Equals(s, t, StringComparison.OrdinalIgnoreCase); // MISS CS-89
        var e = s.Split(',', StringSplitOptions.RemoveEmptyEntries); // HIT CS-94
        var f = s.Split(',', StringSplitOptions.None); // HIT CS-95
        var g = Mode.None; // MISS CS-95
        var h = Mode.RemoveEmptyEntries; // MISS CS-94
        var i = s.TrimStart('0'); // HIT CS-106
        var j = s.TrimEnd('/'); // HIT CS-107
        var k = s.Trim(); // MISS CS-106 CS-107
        var l = s.IndexOf('.'); // HIT CS-108
        var m = s.LastIndexOf('.'); // HIT CS-109
        var n = s.PadLeft(8, '0'); // HIT CS-110
        var o = s.PadRight(8); // HIT CS-111
        var p = IndexOf(s); // MISS CS-108
        var q = LastIndexOf(s); // MISS CS-109
        var r = PadLeft; // MISS CS-110
        var u = PadRight; // MISS CS-111
    }
    public enum Mode { None, RemoveEmptyEntries, WhenWritingNull, WhenWritingDefault, Modified, Unchanged } // MISS CS-92 CS-93 CS-94 CS-95 CS-118 CS-119
}

public class Dto
{
    [JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)] // MISS CS-92
    public string? Note { get; set; }
    [JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingDefault)] // MISS CS-93
    public int Count { get; set; }
    public Texts.Mode A = Texts.Mode.WhenWritingNull; // MISS CS-92
    public Texts.Mode B = Texts.Mode.WhenWritingDefault; // MISS CS-93
    public JsonSerializerOptions Opt = new() { DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingNull }; // HIT CS-92
    public void Loose(JsonSerializerOptions o)
    {
        o.DefaultIgnoreCondition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault; // HIT CS-93
    }
}

public class Queries
{
    private readonly ShopDb db;
    public Queries(ShopDb db) { this.db = db; }

    public async Task Run(List<Order> xs, List<int> ids, int page, int size, Paging p, int? maybe)
    {
        var a = xs.OrderBy(o => o.Total).ThenBy(o => o.Id).ToList(); // HIT CS-90
        var b = xs.OrderBy(o => o.Total).ThenByDescending(o => o.Id).ToList(); // HIT CS-91
        var c = xs.OrderBy(o => o.Total).ToList(); // MISS CS-90 CS-91
        var d = xs.Last(); // HIT CS-97
        var e = xs.LastOrDefault(o => o.Total > 0); // HIT CS-98
        var f = await db.Orders.OrderBy(o => o.Id).LastAsync(); // HIT CS-99
        var g = await db.Orders.OrderBy(o => o.Id).LastOrDefaultAsync(); // HIT CS-100
        var h = xs.First(); // MISS CS-97 CS-98
        var i = await db.Orders.FirstAsync(); // MISS CS-99 CS-100
        var j = xs.Sum(o => o.Total); // HIT CS-102
        var k = xs.Average(o => o.Total); // HIT CS-103
        var l = xs.Count(); // MISS CS-102 CS-103
        var m = ids.Distinct().Count(); // HIT CS-104
        var n = ids.Distinct(EqualityComparer<int>.Default).Count(); // MISS CS-104
        var o = from x in xs
                join y in ids on x.Id equals y into g2
                from y in g2.DefaultIfEmpty() // HIT CS-105
                select x;
        var q = ids.DefaultIfEmpty(0).Max(); // MISS CS-105
        var w = ids.Except(ids).ToList(); // HIT CS-112
        var x2 = ids.Intersect(ids).ToList(); // MISS CS-112
        var y2 = ids.TakeWhile(z => z > 0).ToList(); // HIT CS-113
        var z2 = ids.SkipWhile(z => z > 0).ToList(); // HIT CS-114
        var a3 = xs.MaxBy(z => z.Total); // HIT CS-115
        var b3 = xs.MinBy(z => z.Total); // HIT CS-116
        var c3 = ids.Where(z => z > 0).ToList(); // MISS CS-113 CS-114 CS-115 CS-116
        var d3 = maybe.GetValueOrDefault(); // HIT CS-117
        var e3 = p.Limit.GetValueOrDefault(); // HIT CS-117
        var f3 = maybe.GetValueOrDefault(5); // MISS CS-117
        var g3 = maybe ?? 0; // MISS CS-117
        db.Entry(xs[0]).State = EntityState.Modified; // HIT CS-118
        db.Entry(xs[0]).State = EntityState.Unchanged; // HIT CS-119
        var h3 = db.Entry(xs[0]).State == Microsoft.EntityFrameworkCore.EntityState.Modified; // HIT CS-118
        db.Entry(xs[0]).State = EntityState.Added; // MISS CS-118 CS-119
    }
}

// ── 事件接線、迴圈游標、測試翻不了的條件、限定接收者、編不過的引數與標籤、同一行新舊兩列。接在檔尾,不動上面各行的行號與上下文 ──

// 事件接線只看結構:右邊是同一個型別裡宣告的方法(方法群組)、或左邊是同一個型別裡用 event 宣告的成員,就不挑。
// 前五行是真實語料(eShopOnWeb 的 BlazorComponent、ToastComponent)裡被舊的名字字表漏掉的形狀
public class Toasts : IDisposable
{
    private readonly ToastHub hub;
    private int offset, total, pageSize, sum;
    public int Step { get; set; }
    public event Action Closed;

    public void Wire(RefreshBroadcast refresh, Action<int> cb, Action<int> act, Row item)
    {
        refresh.RefreshRequested += DoRefresh; // MISS CS-82
        hub.OnShow += ShowToast; // MISS CS-82
        hub.OnHide += HideToast; // MISS CS-82
        hub.OnShow -= ShowToast; // MISS CS-83
        hub.Tick += this.HideToast; // MISS CS-82
        hub.Tick -= this.HideToast; // MISS CS-83
        // 右邊是 lambda、匿名方法、new 出來的委派(左邊不是這個型別的事件、右邊也不是這個型別的方法,只靠右邊的形狀認)
        hub.Tick += () => sum = 0; // MISS CS-82
        hub.Tick -= delegate { }; // MISS CS-83
        hub.Tick += new Action(Elsewhere.Handle); // MISS CS-82
        // 左邊是這個型別用 event 宣告的成員(右邊的處理器在別的型別,只靠左邊認)
        Closed += Elsewhere.Handle; // MISS CS-82
        this.Closed -= Elsewhere.Handle; // MISS CS-83
        // 數值累加照收:右邊是成員存取或大寫開頭的屬性,但同一個型別裡沒有同名的方法
        sum += item.Price; // HIT CS-82
        sum -= item.Price; // HIT CS-83
        sum += Step; // HIT CS-82
        // 已知認不出來、照挑的事件形狀:委派變數相加、處理器宣告在別的型別
        cb += act; // HIT CS-82
        hub.OnShow += Elsewhere.Handle; // HIT CS-82
        // while、do-while 的游標步進(左邊的名字在迴圈條件裡):換方向迴圈不會結束,不挑
        while (offset < total)
        {
            offset += pageSize; // MISS CS-82
        }
        do
        {
            total -= pageSize; // MISS CS-83
        } while (total > 0);
        while (hub.Next())
        {
            sum += pageSize; // HIT CS-82
        }
    }

    protected virtual void Dispose(bool disposing, IHostEnvironment env, bool ok)
    {
        // 測試翻不了的條件不挑:釋放樣式的 disposing、主機環境檢查
        if (disposing) // MISS CS-81
        {
            hub.Close();
        }
        if (env.IsDevelopment()) // MISS CS-81
        {
            hub.Verbose();
        }
        // else 寫在後面幾行時不看它(那不是條件這一行);else 接在同一行而且裡面有運算式時不挑
        if (ok) { sum = 1; } // HIT CS-81
        else { sum = sum + 1; }
        if (ok) { sum = 1; } else { sum = sum + 1; } // MISS CS-81
    }

    public void Dispose() { }
    private void DoRefresh() { }
    private void ShowToast(int id) { }
    private void HideToast(int id) { }
}

public class Round1
{
    public int Run(string text, DateTime stamp, double x, TimeSpan ts, EntityState st)
    {
        // 自訂的 Truncate 擴充方法沒有 Floor 這個兄弟,不挑;接收者是 Math、decimal 才挑
        var a = text.Truncate(10); // MISS CS-96
        var b = stamp.Truncate(TimeSpan.FromSeconds(1)); // MISS CS-96
        var c = System.Math.Truncate(x); // HIT CS-96
        // 直接當 Math.Round 的引數、那個呼叫又寫了捨入模式:換成整數會模稜兩可(CS0121),不挑
        var d = Math.Round(ts.TotalMinutes, MidpointRounding.AwayFromZero); // MISS CS-78
        var e = Math.Round(ts.TotalSeconds, 2, MidpointRounding.ToEven); // MISS CS-79
        var e2 = Math.Round(ts.TotalDays, MidpointRounding.ToEven); // MISS CS-76
        var e3 = Math.Round(ts.TotalHours, 1, MidpointRounding.AwayFromZero); // MISS CS-77
        var e4 = Math.Round(ts.TotalMilliseconds, MidpointRounding.ToEven); // MISS CS-80
        // 不是直接當引數的照挑(換了還是小數、編得過);這一行只用既有列時挑捨入模式(CS-43),加了第三批改挑左邊的 CS-77(同下面 Chains 那一段的已知行為)
        var f = Math.Round(ts.TotalHours / 2.0, MidpointRounding.ToEven); // HIT CS-77
        // switch 的標籤或分支樣式上、兄弟成員也在同一個 switch:換了兩個標籤相同(CS0152、CS8510),不挑
        switch (st)
        {
            case EntityState.Modified: return 1; // MISS CS-118
            case EntityState.Unchanged: return 2; // MISS CS-119
        }
        var g = st switch
        {
            EntityState.Modified => "dirty", // MISS CS-118
            EntityState.Unchanged => "clean", // MISS CS-119
            _ => "",
        };
        var h = st switch { EntityState.Modified => 1, _ => 0 }; // HIT CS-118
        var i = st is EntityState.Unchanged; // HIT CS-119
        return 0;
    }
}

// 原始碼產生器的全域設定是屬性標註的引數,但不是屬性層級的 [JsonIgnore]:照挑
[JsonSourceGenerationOptions(DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingNull)] // HIT CS-92
[JsonSerializable(typeof(Dto))]
public partial class DtoContext : JsonSerializerContext { }

[JsonSourceGenerationOptions(DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingDefault)] // HIT CS-93
[JsonSerializable(typeof(Dto2))]
public partial class Dto2Context : JsonSerializerContext { }

public class Dto2
{
    [System.Text.Json.Serialization.JsonIgnoreAttribute(Condition = JsonIgnoreCondition.WhenWritingDefault)] // MISS CS-93
    public int Count { get; set; }
}

// 同一行有新舊兩個呼叫類的列時,挑錨點在左邊的那一個:下面五行只用既有列時挑右邊的既有列,加了第三批改挑左邊的新列
// (已知行為,計劃〈既有列優先〉;t_cs_choice_b3_existing_rows_first 逐行釘住新舊各挑哪一列)
public class Chains
{
    public void Run(List<Row> items, List<int> ids, List<int> done, List<string> names)
    {
        var t = items.Sum(i => Math.Max(i.A, 0)); // HIT CS-102
        var u = ids.Except(done).First(); // HIT CS-112
        var v = items.TakeWhile(q => q.Ok).FirstOrDefault(); // HIT CS-113
        var w = names.Distinct().OrderBy(n => n).ToList(); // HIT CS-104
        var b = items.Where(i => i.A > 0).Distinct().ToList().Single(); // HIT CS-104
    }
}

// ── 每個排除條件各一行:規則裡每一個「不挑」的條件、每一組「任一」「全部」的每一項、每個正則的每個選項,各有一行只靠它決定挑不挑的樣本
// (拿掉那一個條件,這裡至少一行的標記會對不上;t_cs_choice_b3_exclusion_arms 釘住條件數與這裡的對應)──

// 「被呼叫的成員名」那一型的列:裸名字、當接收者的名字不挑;?. 後面的呼叫照挑
public class ArmCalls
{
    public void Run(List<Order> xs, string s, DateTime? stamp, List<int> ids)
    {
        var a0 = ThenBy; // MISS CS-90
        var b0 = ThenBy.Create(s); // MISS CS-90
        var c0 = xs?.ThenBy(o => o.Id); // HIT CS-90
        var a1 = ThenByDescending; // MISS CS-91
        var b1 = ThenByDescending.Create(s); // MISS CS-91
        var c1 = xs?.ThenByDescending(o => o.Id); // HIT CS-91
        var a2 = Last; // MISS CS-97
        var b2 = Last.Create(s); // MISS CS-97
        var c2 = xs?.Last(); // HIT CS-97
        var a3 = LastOrDefault; // MISS CS-98
        var b3 = LastOrDefault.Create(s); // MISS CS-98
        var c3 = xs?.LastOrDefault(); // HIT CS-98
        var a4 = LastAsync; // MISS CS-99
        var b4 = LastAsync.Create(s); // MISS CS-99
        var c4 = xs?.LastAsync(); // HIT CS-99
        var a5 = LastOrDefaultAsync; // MISS CS-100
        var b5 = LastOrDefaultAsync.Create(s); // MISS CS-100
        var c5 = xs?.LastOrDefaultAsync(); // HIT CS-100
        var a6 = Sum; // MISS CS-102
        var b6 = Sum.Create(s); // MISS CS-102
        var c6 = xs?.Sum(o => o.Total); // HIT CS-102
        var a7 = Average; // MISS CS-103
        var b7 = Average.Create(s); // MISS CS-103
        var c7 = xs?.Average(o => o.Total); // HIT CS-103
        var a8 = TrimStart; // MISS CS-106
        var b8 = TrimStart.Create(s); // MISS CS-106
        var c8 = s?.TrimStart('0'); // HIT CS-106
        var a9 = TrimEnd; // MISS CS-107
        var b9 = TrimEnd.Create(s); // MISS CS-107
        var c9 = s?.TrimEnd('/'); // HIT CS-107
        var a10 = IndexOf; // MISS CS-108
        var b10 = IndexOf.Create(s); // MISS CS-108
        var c10 = s?.IndexOf('.'); // HIT CS-108
        var a11 = LastIndexOf; // MISS CS-109
        var b11 = LastIndexOf.Create(s); // MISS CS-109
        var c11 = s?.LastIndexOf('.'); // HIT CS-109
        var a12 = PadLeft; // MISS CS-110
        var b12 = PadLeft.Create(s); // MISS CS-110
        var c12 = s?.PadLeft(8); // HIT CS-110
        var a13 = PadRight; // MISS CS-111
        var b13 = PadRight.Create(s); // MISS CS-111
        var c13 = s?.PadRight(8); // HIT CS-111
        var a14 = Except; // MISS CS-112
        var b14 = Except.Create(s); // MISS CS-112
        var c14 = ids?.Except(ids); // HIT CS-112
        var a15 = TakeWhile; // MISS CS-113
        var b15 = TakeWhile.Create(s); // MISS CS-113
        var c15 = ids?.TakeWhile(z => z == 0); // HIT CS-113
        var a16 = SkipWhile; // MISS CS-114
        var b16 = SkipWhile.Create(s); // MISS CS-114
        var c16 = ids?.SkipWhile(z => z == 0); // HIT CS-114
        var a17 = MaxBy; // MISS CS-115
        var b17 = MaxBy.Create(s); // MISS CS-115
        var c17 = xs?.MaxBy(o => o.Total); // HIT CS-115
        var a18 = MinBy; // MISS CS-116
        var b18 = MinBy.Create(s); // MISS CS-116
        var c18 = xs?.MinBy(o => o.Total); // HIT CS-116
        var a19 = AddMonths; // MISS CS-120
        var b19 = AddMonths.Create(s); // MISS CS-120
        var c19 = stamp?.AddMonths(1); // HIT CS-120
    }
}

// 屬性那一型的列(TimeSpan 的 Total 系列、UtcDateTime):被指派的不挑、當方法呼叫的不挑(. 與 ?. 兩種寫法);?. 後面的讀取照挑。
// Total 系列另外:往外第一層引數是 Math 的 Round、Ceiling、Floor、Truncate 的引數(前面帶 System.、global::System. 的一樣),而且引數就是它、
// 或引數是「它跟整數常數」的二元運算式的不挑(換成整數屬性兩個多載都接得住,編不過 CS0121);另一邊是小數常數或變數的、隔一層呼叫的、多包一層括號的照挑
public class ArmProps
{
    public void Run(TimeSpan ts, TimeSpan? maybe, Meter m, Job job, double rate, int lag)
    {
        m.TotalDays = 3; // MISS CS-76
        var a0 = maybe?.TotalDays; // HIT CS-76
        var b0 = m.TotalDays(); // MISS CS-76
        var c0 = maybe?.TotalDays(); // MISS CS-76
        var d0 = Math.Round(ts.TotalDays / 60); // MISS CS-76
        var e0 = Math.Ceiling(ts.TotalDays); // MISS CS-76
        var f0 = Math.Floor(ts.TotalDays * 2); // MISS CS-76
        var g0 = Math.Truncate(ts.TotalDays); // MISS CS-76
        var h0 = System.Math.Round(ts.TotalDays, 1); // MISS CS-76
        var i0 = global::System.Math.Round(ts.TotalDays); // MISS CS-76
        var j0 = Math.Round(ts.TotalDays / 60.0); // HIT CS-76
        var k0 = Math.Round(Scale(ts.TotalDays), 1); // HIT CS-76
        var p0 = Math.Round(ts.TotalDays / rate, 2); // HIT CS-76
        var q0 = Math.Round((ts.TotalDays + lag) * 2); // HIT CS-76
        m.TotalHours = 3; // MISS CS-77
        var a1 = maybe?.TotalHours; // HIT CS-77
        var b1 = m.TotalHours(); // MISS CS-77
        var c1 = maybe?.TotalHours(); // MISS CS-77
        var d1 = Math.Round(ts.TotalHours / 60); // MISS CS-77
        var e1 = Math.Ceiling(ts.TotalHours); // MISS CS-77
        var f1 = Math.Floor(ts.TotalHours * 2); // MISS CS-77
        var g1 = Math.Truncate(ts.TotalHours); // MISS CS-77
        var h1 = System.Math.Round(ts.TotalHours, 1); // MISS CS-77
        var i1 = global::System.Math.Round(ts.TotalHours); // MISS CS-77
        var j1 = Math.Round(ts.TotalHours / 60.0); // HIT CS-77
        var k1 = Math.Round(Scale(ts.TotalHours), 1); // HIT CS-77
        var p1 = Math.Round(ts.TotalHours / rate, 2); // HIT CS-77
        var q1 = Math.Round((ts.TotalHours + lag) * 2); // HIT CS-77
        m.TotalMinutes = 3; // MISS CS-78
        var a2 = maybe?.TotalMinutes; // HIT CS-78
        var b2 = m.TotalMinutes(); // MISS CS-78
        var c2 = maybe?.TotalMinutes(); // MISS CS-78
        var d2 = Math.Round(ts.TotalMinutes / 60); // MISS CS-78
        var e2 = Math.Ceiling(ts.TotalMinutes); // MISS CS-78
        var f2 = Math.Floor(ts.TotalMinutes * 2); // MISS CS-78
        var g2 = Math.Truncate(ts.TotalMinutes); // MISS CS-78
        var h2 = System.Math.Round(ts.TotalMinutes, 1); // MISS CS-78
        var i2 = global::System.Math.Round(ts.TotalMinutes); // MISS CS-78
        var j2 = Math.Round(ts.TotalMinutes / 60.0); // HIT CS-78
        var k2 = Math.Round(Scale(ts.TotalMinutes), 1); // HIT CS-78
        var p2 = Math.Round(ts.TotalMinutes / rate, 2); // HIT CS-78
        var q2 = Math.Round((ts.TotalMinutes + lag) * 2); // HIT CS-78
        m.TotalSeconds = 3; // MISS CS-79
        var a3 = maybe?.TotalSeconds; // HIT CS-79
        var b3 = m.TotalSeconds(); // MISS CS-79
        var c3 = maybe?.TotalSeconds(); // MISS CS-79
        var d3 = Math.Round(ts.TotalSeconds / 60); // MISS CS-79
        var e3 = Math.Ceiling(ts.TotalSeconds); // MISS CS-79
        var f3 = Math.Floor(ts.TotalSeconds * 2); // MISS CS-79
        var g3 = Math.Truncate(ts.TotalSeconds); // MISS CS-79
        var h3 = System.Math.Round(ts.TotalSeconds, 1); // MISS CS-79
        var i3 = global::System.Math.Round(ts.TotalSeconds); // MISS CS-79
        var j3 = Math.Round(ts.TotalSeconds / 60.0); // HIT CS-79
        var k3 = Math.Round(Scale(ts.TotalSeconds), 1); // HIT CS-79
        var p3 = Math.Round(ts.TotalSeconds / rate, 2); // HIT CS-79
        var q3 = Math.Round((ts.TotalSeconds + lag) * 2); // HIT CS-79
        m.TotalMilliseconds = 3; // MISS CS-80
        var a4 = maybe?.TotalMilliseconds; // HIT CS-80
        var b4 = m.TotalMilliseconds(); // MISS CS-80
        var c4 = maybe?.TotalMilliseconds(); // MISS CS-80
        var d4 = Math.Round(ts.TotalMilliseconds / 60); // MISS CS-80
        var e4 = Math.Ceiling(ts.TotalMilliseconds); // MISS CS-80
        var f4 = Math.Floor(ts.TotalMilliseconds * 2); // MISS CS-80
        var g4 = Math.Truncate(ts.TotalMilliseconds); // MISS CS-80
        var h4 = System.Math.Round(ts.TotalMilliseconds, 1); // MISS CS-80
        var i4 = global::System.Math.Round(ts.TotalMilliseconds); // MISS CS-80
        var j4 = Math.Round(ts.TotalMilliseconds / 60.0); // HIT CS-80
        var k4 = Math.Round(Scale(ts.TotalMilliseconds), 1); // HIT CS-80
        var p4 = Math.Round(ts.TotalMilliseconds / rate, 2); // HIT CS-80
        var q4 = Math.Round((ts.TotalMilliseconds + lag) * 2); // HIT CS-80
        var s1 = TotalSeconds; // MISS CS-79
        var s2 = TotalMilliseconds; // MISS CS-80
        job.At.UtcDateTime = default; // MISS CS-101
        var u1 = job.UtcDateTime(); // MISS CS-101
        var u2 = job?.UtcDateTime(); // MISS CS-101
    }
}

// 限定型別名的列:被指派的不挑;前面帶命名空間的照挑。JsonIgnoreCondition 兩列另外:屬性層級的 [JsonIgnore] 帶命名空間、寫全名 JsonIgnoreAttribute 也不挑
public class ArmEnums
{
    [System.Text.Json.Serialization.JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)] // MISS CS-92
    public string? A { get; set; }
    [JsonIgnoreAttribute(Condition = JsonIgnoreCondition.WhenWritingNull)] // MISS CS-92
    public string? B { get; set; }
    [JsonIgnoreAttribute(Condition = JsonIgnoreCondition.WhenWritingDefault)] // MISS CS-93
    public int C { get; set; }

    public void Run(string s, decimal v, double x, List<int> ids, List<Order> xs)
    {
        StringComparer.Ordinal = null; // MISS CS-88
        StringComparer.OrdinalIgnoreCase = null; // MISS CS-89
        StringSplitOptions.RemoveEmptyEntries = 0; // MISS CS-94
        StringSplitOptions.None = 0; // MISS CS-95
        JsonIgnoreCondition.WhenWritingNull = 0; // MISS CS-92
        JsonIgnoreCondition.WhenWritingDefault = 0; // MISS CS-93
        EntityState.Modified = 0; // MISS CS-118
        EntityState.Unchanged = 0; // MISS CS-119
        var a = System.StringComparer.Ordinal; // HIT CS-88
        var b = System.StringComparer.OrdinalIgnoreCase; // HIT CS-89
        var c = s.Split(',', System.StringSplitOptions.RemoveEmptyEntries); // HIT CS-94
        var d = s.Split(',', System.StringSplitOptions.None); // HIT CS-95
        var e = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull; // HIT CS-92
        var f = Microsoft.EntityFrameworkCore.EntityState.Unchanged; // HIT CS-119
        // Truncate:限定接收者的兩種寫法(global:: 開頭、大寫的 Decimal);不是呼叫的不挑
        var g = global::System.Math.Truncate(x); // HIT CS-96
        var h = Decimal.Truncate(v); // HIT CS-96
        Func<double, double> cut = Math.Truncate; // MISS CS-96
        // 大寫 Decimal 的一個引數寫法
        var i = Decimal.Round(v); // HIT CS-87
        // 拿掉呼叫的兩列:單獨一句、接收者不是呼叫的不挑(拿掉後剩一個名字,不成句);接收者是呼叫的照挑
        ids.Distinct(); // MISS CS-104
        ids.Where(z => z == 0).Distinct(); // HIT CS-104
        ids.DefaultIfEmpty(); // MISS CS-105
        ids.Where(z => z == 0).DefaultIfEmpty(); // HIT CS-105
        // IndexOf、LastIndexOf 的存在性檢查(跟 0 比 >=、<,跟 -1 比 !=、==、>、<=):兩個方法找不找得到的答案一樣,換了行為不變,不挑;
        // 運算子或比較的數字不在這幾組裡的照挑(那是在用位置)
        var k1 = s.IndexOf("@") >= 0; // MISS CS-108
        var k2 = s.IndexOf("@") < 0; // MISS CS-108
        var k3 = s.IndexOf("@") != -1; // MISS CS-108
        var k4 = s.IndexOf("@") == -1; // MISS CS-108
        var k5 = s.IndexOf("@") > -1; // MISS CS-108
        var k6 = s.IndexOf("@") <= -1; // MISS CS-108
        var k7 = s.IndexOf("@") > 0; // HIT CS-108
        var k8 = s.IndexOf("@") >= 2; // HIT CS-108
        var k9 = s.IndexOf("@") == 3; // HIT CS-108
        var k10 = s.IndexOf("@") < -1; // HIT CS-108
        var l1 = s.LastIndexOf("@") >= 0; // MISS CS-109
        var l2 = s.LastIndexOf("@") < 0; // MISS CS-109
        var l3 = s.LastIndexOf("@") != -1; // MISS CS-109
        var l4 = s.LastIndexOf("@") == -1; // MISS CS-109
        var l5 = s.LastIndexOf("@") > -1; // MISS CS-109
        var l6 = s.LastIndexOf("@") <= -1; // MISS CS-109
        var l7 = s.LastIndexOf("@") > 0; // HIT CS-109
        var l8 = s.LastIndexOf("@") >= 2; // HIT CS-109
        var l9 = s.LastIndexOf("@") == 3; // HIT CS-109
        var l10 = s.LastIndexOf("@") < -1; // HIT CS-109
        var l11 = s.Substring(s.IndexOf("@") + 1); // HIT CS-108
    }
}

// 條件取反(CS-81)的每個條件
public class ArmConditions
{
    private bool On;
    private int seed;
    private int f1 = Pick(1 + 1, On ? 1 : 2); // MISS CS-81
    private int P1 => Pick(seed + 1, On ? 1 : 2); // MISS CS-81

    public IEnumerable<int> Run(bool flag, bool ok, bool done, Job job, List<int> xs, int n, ILogger log, IHostEnvironment env, Flags flags)
    {
        // 只收 if 與三元的條件:while、do-while 的條件不挑(取反之後迴圈可能不結束,壞法只會跑到逾時)
        while (job.Next()) { n = 1; } // MISS CS-81
        do { n = 2; } while (job.Next()); // MISS CS-81
        // if 的第一行以 { 結尾(本體在後面幾行):不看本體裡有什麼
        if (flag) { // HIT CS-81
            n = n * 2;
        }
        // 本體跟條件在同一行、本體裡只有 !:那一行留給既有的 ! 那一列
        if (flag) Set(!ok); // MISS CS-81
        // else 接在同一行:else 裡乾淨的照挑,else 裡只有 ! 的不挑
        if (ok) { n = 1; } else { n = 2; } // HIT CS-81
        if (ok) { n = 1; } else { Set(!done); } // MISS CS-81
        // 候選自己裡面有 ! 的不挑;只有負號的照挑(既有的前綴列只有 !)
        if (job.Check(!flag)) // MISS CS-81
        {
            n = 3;
        }
        if (job.Check(-1)) // HIT CS-81
        {
            n = 4;
        }
        // 三元不在任何一句裡(foreach 的來源):三元裡面、或包住三元的運算式有二元運算式或 ! 的不挑
        foreach (var z in flag ? xs.Skip(n + 1) : xs) { } // MISS CS-81
        foreach (var z in flag ? Pick(!ok) : xs) { } // MISS CS-81
        foreach (var z in Pick(n + (flag ? 1 : 2))) { } // MISS CS-81
        foreach (var z in Pick(!(flag ? ok : done))) { } // MISS CS-81
        foreach (var z in flag ? xs : ys) { } // HIT CS-81
        // 三元自己乾淨,但包住它的那一句別處有二元運算式或 !(七種句子各一行)
        Set(n + 1, flag ? 1 : 2); // MISS CS-81
        var v1 = Pick(n + 1, flag ? 1 : 2); // MISS CS-81
        yield return Pick(n + 1, flag ? 1 : 2); // MISS CS-81
        throw Fail(n + 1, flag ? "a" : "b"); // MISS CS-81
        return Pick(n + 1, flag ? 1 : 2); // MISS CS-81
        Set(!ok, flag ? 1 : 2); // MISS CS-81
        Set(n, flag ? 1 : 2); // HIT CS-81
        // 記錄等級守衛:叫 IsEnabled 而且引數是 LogLevel 的成員才不挑(有沒有接收者、LogLevel 帶不帶命名空間都一樣);
        // 功能旗標的 IsEnabled("…")、沒有引數的 IsEnabled()、別的名字帶 LogLevel 引數的照挑
        if (IsEnabled(LogLevel.Trace)) n = 8; // MISS CS-81
        if (log.IsEnabled(Microsoft.Extensions.Logging.LogLevel.Debug)) n = 8; // MISS CS-81
        if (flags.IsEnabled("beta")) n = 8; // HIT CS-81
        if (job.IsEnabled()) n = 8; // HIT CS-81
        if (job.Allows(LogLevel.Debug)) n = 8; // HIT CS-81
        // 主機環境檢查:有接收者、沒有引數的 IsDevelopment、IsProduction、IsStaging,與有接收者的 IsEnvironment 不挑(不分接收者是什麼);
        // 帶引數的、沒有接收者的照挑
        if (env.IsProduction()) n = 8; // MISS CS-81
        if (env.IsStaging()) n = 8; // MISS CS-81
        if (env.IsEnvironment("Build")) n = 8; // MISS CS-81
        if (job.IsDevelopment(n)) n = 8; // HIT CS-81
        if (IsDevelopment()) n = 8; // HIT CS-81
        if (IsEnvironment("Build")) n = 8; // HIT CS-81
    }
}

// 複合指派(CS-82、CS-83)的每個條件
public class ArmAssign
{
    private readonly ToastHub hub;
    private int sum, total, pageSize, seed;
    public event Action Opened { add { } remove { } }
    public event Action Shut;
    private int f2 = Pick(1 + 1, seed += 2); // MISS CS-82
    private int f3 = Pick(1 + 1, seed -= 2); // MISS CS-83
    private int P2 => Pick(seed + 1, seed += 2); // MISS CS-82
    private int P3 => Pick(seed + 1, seed -= 2); // MISS CS-83

    public IEnumerable<int> Run(bool ok, int n, int delta, List<int> xs)
    {
        // 迴圈游標:左邊的名字在 while、do-while 的條件裡
        do { sum += pageSize; } while (sum < total); // MISS CS-82
        while (total > sum) { total -= pageSize; } // MISS CS-83
        // 右邊的形狀:lambda、匿名方法、new 出來的委派(寫不寫型別)、帶泛型引數卻沒被呼叫的名字(前面有沒有接收者)
        hub.Tick += () => { }; // MISS CS-82
        hub.Tick -= () => { }; // MISS CS-83
        hub.Tick += delegate { }; // MISS CS-82
        hub.Tick -= delegate { }; // MISS CS-83
        hub.Tick += new Action(Elsewhere.Handle); // MISS CS-82
        hub.Tick -= new Action(Elsewhere.Handle); // MISS CS-83
        hub.Tick += new(Elsewhere.Handle); // MISS CS-82
        hub.Tick -= new(Elsewhere.Handle); // MISS CS-83
        hub.Tick += Elsewhere.Make<int>; // MISS CS-82
        hub.Tick -= Elsewhere.Make<int>; // MISS CS-83
        hub.Tick += Make<int>; // MISS CS-82
        hub.Tick -= Make<int>; // MISS CS-83
        // 右邊是這個型別的方法:直接寫、this. 開頭、轉型包住;區塊裡的區域函式
        hub.Tick += Flush; // MISS CS-82
        hub.Tick -= Flush; // MISS CS-83
        hub.Tick += this.Flush; // MISS CS-82
        hub.Tick -= this.Flush; // MISS CS-83
        hub.Tick += (Action)Flush; // MISS CS-82
        hub.Tick -= (Action)Flush; // MISS CS-83
        hub.Tick += Bump; // MISS CS-82
        hub.Tick -= Bump; // MISS CS-83
        void Bump() { }
        // 左邊是這個型別的事件:欄位式的 event、自己寫 add/remove 的 event;直接寫與 this. 開頭
        Shut += Elsewhere.Handle; // MISS CS-82
        Shut -= Elsewhere.Handle; // MISS CS-83
        this.Shut += Elsewhere.Handle; // MISS CS-82
        this.Shut -= Elsewhere.Handle; // MISS CS-83
        Opened += Elsewhere.Handle; // MISS CS-82
        Opened -= Elsewhere.Handle; // MISS CS-83
        // 指派裡只有 ! 的不挑;只有負號的照挑
        sum += Pick(!ok); // MISS CS-82
        sum -= Pick(!ok); // MISS CS-83
        sum += -delta; // HIT CS-82
        sum -= -delta; // HIT CS-83
        // 沒大括號的本體、條件裡只有 !
        if (!ok) sum += pageSize; // MISS CS-82
        if (!ok) sum -= pageSize; // MISS CS-83
        // case 底下的一句:同一個 case 別的句子有二元運算式也照挑(那是別行的事)
        switch (n)
        {
            case 1:
                sum += pageSize; // HIT CS-82
                total = total + 1;
                break;
            case 2:
                sum -= pageSize; // HIT CS-83
                total = total + 1;
                break;
        }
        // 不是獨立一句(寫在引數裡):包住它的那一句別處有二元運算式或 ! 的不挑(七種句子各一行);獨立一句、外層的句子有運算式的照挑
        Set(n + 1, sum += pageSize); // MISS CS-82
        Set(n + 1, sum -= pageSize); // MISS CS-83
        var v2 = Pick(n + 1, sum += pageSize); // MISS CS-82
        var v3 = Pick(n + 1, sum -= pageSize); // MISS CS-83
        yield return Pick(n + 1, sum += pageSize); // MISS CS-82
        yield return Pick(n + 1, sum -= pageSize); // MISS CS-83
        throw Fail(n + 1, sum += pageSize); // MISS CS-82
        throw Fail(n + 1, sum -= pageSize); // MISS CS-83
        return Pick(n + 1, sum += pageSize); // MISS CS-82
        return Pick(n + 1, sum -= pageSize); // MISS CS-83
        Set(!ok, sum += pageSize); // MISS CS-82
        Set(!ok, sum -= pageSize); // MISS CS-83
        Set(n, sum += pageSize); // HIT CS-82
        Set(n, sum -= pageSize); // HIT CS-83
        Each(n + 1, () =>
        {
            sum += pageSize; // HIT CS-82
            total -= pageSize; // HIT CS-83
        });
    }
    private void Flush() { }
    private void Make<T>() { }
}

// 代碼審第一輪補的形狀(每個新的排除條件各一行;[[Projects/CSharp選擇點第三批_計劃]]〈排除條件〉):Math 四個方法的引數整個只由這個成員、整數常數、
// 二元運算式、括號、前綴一元運算組成的不挑;存在性檢查只認一個引數或第二個引數是 StringComparison 成員的,括號與對調寫法也算;
// 列舉成員可帶 global:: 開頭;右邊的 new 只有委派建立的形狀(恰好一個引數,是 lambda、匿名方法或沒被呼叫的名字)才不挑
public class ReviewOne
{
    public void MathArgs(TimeSpan ts, TimeSpan other, bool ok, int n)
    {
        var m0a = Math.Round(ts.TotalDays * 100 / 60); // MISS CS-76
        var m0b = Math.Round((ts.TotalDays + 5) * 2); // MISS CS-76
        var m0c = Math.Ceiling(-ts.TotalDays); // MISS CS-76
        var m0d = Math.Round(ts.TotalDays * 60L); // MISS CS-76
        var m0e = Math.Round(60L * ts.TotalDays); // MISS CS-76
        var m0f = Math.Floor(ts.TotalDays / (60 * 24)); // MISS CS-76
        var m0g = Math.Round((60 * 24) - ts.TotalDays); // MISS CS-76
        var m0h = Math.Round(ok ? ts.TotalDays : 0); // HIT CS-76
        var m0i = Math.Round(Math.Abs(ts.TotalDays)); // HIT CS-76
        var m0j = Math.Round(ts.TotalDays + other.TotalDays); // HIT CS-76
        var m0k = Math.Round(ts.TotalDays * 100 / n); // HIT CS-76
        var m0l = Math.Round(n * ts.TotalDays); // HIT CS-76
        var m0m = Scale(ts.TotalDays * 100 / 60); // HIT CS-76
        var m0n = Math.Round(ts.TotalDays / (60 + 1)); // MISS CS-76
        var m0o = Math.Round(ts.TotalDays / (60 - 10)); // MISS CS-76
        var m0p = Math.Round(ts.TotalDays / (60 / 2)); // MISS CS-76
        var m0q = Math.Round(ts.TotalDays / (60 % 7)); // MISS CS-76
        var m1a = Math.Round(ts.TotalHours * 100 / 60); // MISS CS-77
        var m1b = Math.Round((ts.TotalHours + 5) * 2); // MISS CS-77
        var m1c = Math.Ceiling(-ts.TotalHours); // MISS CS-77
        var m1d = Math.Round(ts.TotalHours * 60L); // MISS CS-77
        var m1e = Math.Round(60L * ts.TotalHours); // MISS CS-77
        var m1f = Math.Floor(ts.TotalHours / (60 * 24)); // MISS CS-77
        var m1g = Math.Round((60 * 24) - ts.TotalHours); // MISS CS-77
        var m1h = Math.Round(ok ? ts.TotalHours : 0); // HIT CS-77
        var m1i = Math.Round(Math.Abs(ts.TotalHours)); // HIT CS-77
        var m1j = Math.Round(ts.TotalHours + other.TotalHours); // HIT CS-77
        var m1k = Math.Round(ts.TotalHours * 100 / n); // HIT CS-77
        var m1l = Math.Round(n * ts.TotalHours); // HIT CS-77
        var m1m = Scale(ts.TotalHours * 100 / 60); // HIT CS-77
        var m1n = Math.Round(ts.TotalHours / (60 + 1)); // MISS CS-77
        var m1o = Math.Round(ts.TotalHours / (60 - 10)); // MISS CS-77
        var m1p = Math.Round(ts.TotalHours / (60 / 2)); // MISS CS-77
        var m1q = Math.Round(ts.TotalHours / (60 % 7)); // MISS CS-77
        var m2a = Math.Round(ts.TotalMinutes * 100 / 60); // MISS CS-78
        var m2b = Math.Round((ts.TotalMinutes + 5) * 2); // MISS CS-78
        var m2c = Math.Ceiling(-ts.TotalMinutes); // MISS CS-78
        var m2d = Math.Round(ts.TotalMinutes * 60L); // MISS CS-78
        var m2e = Math.Round(60L * ts.TotalMinutes); // MISS CS-78
        var m2f = Math.Floor(ts.TotalMinutes / (60 * 24)); // MISS CS-78
        var m2g = Math.Round((60 * 24) - ts.TotalMinutes); // MISS CS-78
        var m2h = Math.Round(ok ? ts.TotalMinutes : 0); // HIT CS-78
        var m2i = Math.Round(Math.Abs(ts.TotalMinutes)); // HIT CS-78
        var m2j = Math.Round(ts.TotalMinutes + other.TotalMinutes); // HIT CS-78
        var m2k = Math.Round(ts.TotalMinutes * 100 / n); // HIT CS-78
        var m2l = Math.Round(n * ts.TotalMinutes); // HIT CS-78
        var m2m = Scale(ts.TotalMinutes * 100 / 60); // HIT CS-78
        var m2n = Math.Round(ts.TotalMinutes / (60 + 1)); // MISS CS-78
        var m2o = Math.Round(ts.TotalMinutes / (60 - 10)); // MISS CS-78
        var m2p = Math.Round(ts.TotalMinutes / (60 / 2)); // MISS CS-78
        var m2q = Math.Round(ts.TotalMinutes / (60 % 7)); // MISS CS-78
        var m3a = Math.Round(ts.TotalSeconds * 100 / 60); // MISS CS-79
        var m3b = Math.Round((ts.TotalSeconds + 5) * 2); // MISS CS-79
        var m3c = Math.Ceiling(-ts.TotalSeconds); // MISS CS-79
        var m3d = Math.Round(ts.TotalSeconds * 60L); // MISS CS-79
        var m3e = Math.Round(60L * ts.TotalSeconds); // MISS CS-79
        var m3f = Math.Floor(ts.TotalSeconds / (60 * 24)); // MISS CS-79
        var m3g = Math.Round((60 * 24) - ts.TotalSeconds); // MISS CS-79
        var m3h = Math.Round(ok ? ts.TotalSeconds : 0); // HIT CS-79
        var m3i = Math.Round(Math.Abs(ts.TotalSeconds)); // HIT CS-79
        var m3j = Math.Round(ts.TotalSeconds + other.TotalSeconds); // HIT CS-79
        var m3k = Math.Round(ts.TotalSeconds * 100 / n); // HIT CS-79
        var m3l = Math.Round(n * ts.TotalSeconds); // HIT CS-79
        var m3m = Scale(ts.TotalSeconds * 100 / 60); // HIT CS-79
        var m3n = Math.Round(ts.TotalSeconds / (60 + 1)); // MISS CS-79
        var m3o = Math.Round(ts.TotalSeconds / (60 - 10)); // MISS CS-79
        var m3p = Math.Round(ts.TotalSeconds / (60 / 2)); // MISS CS-79
        var m3q = Math.Round(ts.TotalSeconds / (60 % 7)); // MISS CS-79
        var m4a = Math.Round(ts.TotalMilliseconds * 100 / 60); // MISS CS-80
        var m4b = Math.Round((ts.TotalMilliseconds + 5) * 2); // MISS CS-80
        var m4c = Math.Ceiling(-ts.TotalMilliseconds); // MISS CS-80
        var m4d = Math.Round(ts.TotalMilliseconds * 60L); // MISS CS-80
        var m4e = Math.Round(60L * ts.TotalMilliseconds); // MISS CS-80
        var m4f = Math.Floor(ts.TotalMilliseconds / (60 * 24)); // MISS CS-80
        var m4g = Math.Round((60 * 24) - ts.TotalMilliseconds); // MISS CS-80
        var m4h = Math.Round(ok ? ts.TotalMilliseconds : 0); // HIT CS-80
        var m4i = Math.Round(Math.Abs(ts.TotalMilliseconds)); // HIT CS-80
        var m4j = Math.Round(ts.TotalMilliseconds + other.TotalMilliseconds); // HIT CS-80
        var m4k = Math.Round(ts.TotalMilliseconds * 100 / n); // HIT CS-80
        var m4l = Math.Round(n * ts.TotalMilliseconds); // HIT CS-80
        var m4m = Scale(ts.TotalMilliseconds * 100 / 60); // HIT CS-80
        var m4n = Math.Round(ts.TotalMilliseconds / (60 + 1)); // MISS CS-80
        var m4o = Math.Round(ts.TotalMilliseconds / (60 - 10)); // MISS CS-80
        var m4p = Math.Round(ts.TotalMilliseconds / (60 / 2)); // MISS CS-80
        var m4q = Math.Round(ts.TotalMilliseconds / (60 % 7)); // MISS CS-80
    }

    public void Exists(string s, StringComparison cmp)
    {
        var x0a = s.IndexOf("@", 1) >= 0; // HIT CS-108
        var x0b = s.IndexOf('@', 1) == -1; // HIT CS-108
        var x0c = s.IndexOf("@", 1, 5) < 0; // HIT CS-108
        var x0d = s.IndexOf("@", 1, cmp) >= 0; // HIT CS-108
        var x0e = s.IndexOf("@", cmp) >= 0; // HIT CS-108
        var x0f = s.IndexOf("@", StringComparison.OrdinalIgnoreCase) >= 0; // MISS CS-108
        var x0g = s.IndexOf("@", System.StringComparison.Ordinal) != -1; // MISS CS-108
        var x0h = s.IndexOf("@", global::System.StringComparison.Ordinal) < 0; // MISS CS-108
        var x0i = (s.IndexOf("@")) >= 0; // MISS CS-108
        var x0j = ((s.IndexOf("@"))) == -1; // MISS CS-108
        var x0k = Pick(s.IndexOf("@")) >= 0; // HIT CS-108
        var x0l = 0 <= s.IndexOf("@"); // MISS CS-108
        var x0m = 0 > s.IndexOf("@"); // MISS CS-108
        var x0n = -1 != s.IndexOf("@"); // MISS CS-108
        var x0o = -1 == s.IndexOf("@"); // MISS CS-108
        var x0p = -1 < s.IndexOf("@"); // MISS CS-108
        var x0q = -1 >= s.IndexOf("@"); // MISS CS-108
        var x0r = 0 <= (s.IndexOf("@")); // MISS CS-108
        var x0s = 0 < s.IndexOf("@"); // HIT CS-108
        var x0t = 0 >= s.IndexOf("@"); // HIT CS-108
        var x0u = 0 == s.IndexOf("@"); // HIT CS-108
        var x0v = -1 > s.IndexOf("@"); // HIT CS-108
        var x0w = -1 <= s.IndexOf("@"); // HIT CS-108
        var x1a = s.LastIndexOf("@", 1) >= 0; // HIT CS-109
        var x1b = s.LastIndexOf('@', 1) == -1; // HIT CS-109
        var x1c = s.LastIndexOf("@", 1, 5) < 0; // HIT CS-109
        var x1d = s.LastIndexOf("@", 1, cmp) >= 0; // HIT CS-109
        var x1e = s.LastIndexOf("@", cmp) >= 0; // HIT CS-109
        var x1f = s.LastIndexOf("@", StringComparison.OrdinalIgnoreCase) >= 0; // MISS CS-109
        var x1g = s.LastIndexOf("@", System.StringComparison.Ordinal) != -1; // MISS CS-109
        var x1h = s.LastIndexOf("@", global::System.StringComparison.Ordinal) < 0; // MISS CS-109
        var x1i = (s.LastIndexOf("@")) >= 0; // MISS CS-109
        var x1j = ((s.LastIndexOf("@"))) == -1; // MISS CS-109
        var x1k = Pick(s.LastIndexOf("@")) >= 0; // HIT CS-109
        var x1l = 0 <= s.LastIndexOf("@"); // MISS CS-109
        var x1m = 0 > s.LastIndexOf("@"); // MISS CS-109
        var x1n = -1 != s.LastIndexOf("@"); // MISS CS-109
        var x1o = -1 == s.LastIndexOf("@"); // MISS CS-109
        var x1p = -1 < s.LastIndexOf("@"); // MISS CS-109
        var x1q = -1 >= s.LastIndexOf("@"); // MISS CS-109
        var x1r = 0 <= (s.LastIndexOf("@")); // MISS CS-109
        var x1s = 0 < s.LastIndexOf("@"); // HIT CS-109
        var x1t = 0 >= s.LastIndexOf("@"); // HIT CS-109
        var x1u = 0 == s.LastIndexOf("@"); // HIT CS-109
        var x1v = -1 > s.LastIndexOf("@"); // HIT CS-109
        var x1w = -1 <= s.LastIndexOf("@"); // HIT CS-109
    }

    public void GlobalPrefix()
    {
        var g0 = global::System.StringComparer.Ordinal; // HIT CS-88
        var g1 = global::System.StringComparer.OrdinalIgnoreCase; // HIT CS-89
        var g2 = global::System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull; // HIT CS-92
        var g3 = global::System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault; // HIT CS-93
        var g4 = global::System.StringSplitOptions.RemoveEmptyEntries; // HIT CS-94
        var g5 = global::System.StringSplitOptions.None; // HIT CS-95
        var g6 = global::Microsoft.EntityFrameworkCore.EntityState.Modified; // HIT CS-118
        var g7 = global::Microsoft.EntityFrameworkCore.EntityState.Unchanged; // HIT CS-119
    }

    public void NewOnTheRight(Hub hub, Money total, Money amount, DateTime deadline)
    {
        deadline += new TimeSpan(0, 5, 0); // HIT CS-82
        total += new Money(5); // HIT CS-82
        total += new Money(); // HIT CS-82
        total += new Money(Rate()); // HIT CS-82
        total += new Money { Cents = 5 }; // HIT CS-82
        total += new Money(amount, 2); // HIT CS-82
        total += new(1, 2); // HIT CS-82
        total += new(5); // HIT CS-82
        hub.Tick += new Action(Elsewhere); // MISS CS-82
        hub.Tick += new Action(() => { }); // MISS CS-82
        hub.Tick += new Action(delegate { }); // MISS CS-82
        hub.Tick += new Action<int>(Make<int>); // MISS CS-82
        hub.Tick += new(Elsewhere); // MISS CS-82
        total += new Money(amount); // MISS CS-82
        deadline -= new TimeSpan(0, 5, 0); // HIT CS-83
        total -= new Money(5); // HIT CS-83
        total -= new Money(); // HIT CS-83
        total -= new Money(Rate()); // HIT CS-83
        total -= new Money { Cents = 5 }; // HIT CS-83
        total -= new Money(amount, 2); // HIT CS-83
        total -= new(1, 2); // HIT CS-83
        total -= new(5); // HIT CS-83
        hub.Tick -= new Action(Elsewhere); // MISS CS-83
        hub.Tick -= new Action(() => { }); // MISS CS-83
        hub.Tick -= new Action(delegate { }); // MISS CS-83
        hub.Tick -= new Action<int>(Make<int>); // MISS CS-83
        hub.Tick -= new(Elsewhere); // MISS CS-83
        total -= new Money(amount); // MISS CS-83
    }
}
