// API 兄弟寫法樣本(方法名與列舉成員名;標記格式同 choice.cs)。
// 只認「被呼叫的成員名」與「成員存取的成員名」:宣告處的同名識別字、接收者位置、泛型方法名、沒有接收者的裸呼叫、沒被呼叫的方法群組都不中。
using System;
using System.Collections.Generic;
using System.Linq;

namespace Sample;

public class Stats
{
    public int Min { get; set; } // MISS CS-29
    public int Max { get; set; } // MISS CS-30
    public int First; // MISS CS-19
    public int Take(int n) => n; // MISS CS-26
    public bool Any(Func<int, bool> f) => true; // MISS CS-23
    public enum Mode { Ordinal, OrdinalIgnoreCase, ToEven, AwayFromZero } // MISS CS-41 CS-42 CS-43 CS-44
}

public class Linq
{
    public int Run(List<int> xs, List<int> ys, List<int>? maybe, Stats st)
    {
        var a = xs.First(); // HIT CS-19
        var b = xs.FirstOrDefault(); // HIT CS-20
        var c = xs.Single(); // HIT CS-21
        var d = xs.SingleOrDefault(); // HIT CS-22
        var e = xs.Any(x => x > 0); // HIT CS-23
        var f = xs.All(x => x > 0); // HIT CS-24
        var g = xs.Skip(1); // HIT CS-25
        var h = xs.Take(2); // HIT CS-26
        var i = xs.OrderBy(x => x); // HIT CS-27
        var j = xs.OrderByDescending(x => x); // HIT CS-28
        var k = xs.Min(); // HIT CS-29
        var l = xs.Max(); // HIT CS-30
        var m = xs.Union(ys); // HIT CS-31
        var n = xs.Concat(ys); // HIT CS-32
        var o = Math.Min(a, b); // HIT CS-29
        var p = Math.Max(a, b); // HIT CS-30
        var q = maybe?.First(); // HIT CS-19
        var r = maybe?.Where(x => x > 0).FirstOrDefault(); // HIT CS-20
        var s = xs.Where(x => x > 1) // MISS CS-21
            .Single(); // HIT CS-21
        var any = xs.Any(); // MISS CS-23
        var w = st.Min + st.Max + st.First; // MISS CS-29 CS-30 CS-19
        var first = xs.First<int>(); // MISS CS-19
        var skip = Skip(xs); // MISS CS-25
        var fd = xs.FirstOrDefault(); // MISS CS-19
        var sd = xs.SingleOrDefault(); // MISS CS-21
        var od = xs.OrderByDescending(x => x); // MISS CS-27
        Func<int, int, int> pick = Math.Min; // MISS CS-29
        var recv = Take.Run(); // MISS CS-26
        var by = xs.MinBy(x => x); // MISS CS-29
        Func<int> fod = xs.FirstOrDefault; // MISS CS-20
        Func<int> sod = xs.SingleOrDefault; // MISS CS-22
        var all = All(xs); // MISS CS-24
        var ob = xs.OrderBy(x => x); // MISS CS-28
        var ub = xs.UnionBy(ys, x => x); // MISS CS-31
        var joined = Concat(xs); // MISS CS-32
        return a + b + c + d + k + l + o + p + w + first + skip + fd + sd + pick(1, 2) + recv + by + fod() + sod() + all + joined;
    }

    private static int Skip(List<int> xs) => xs.Count;
    private static int All(List<int> xs) => xs.Count;
    private static int Concat(List<int> xs) => xs.Count;

    private static class Take
    {
        public static int Run() => 0;
    }
}

public class Strings
{
    public bool Run(string s, string t)
    {
        var a = s.StartsWith(t); // HIT CS-33
        var b = s.EndsWith(t); // HIT CS-34
        var c = s.ToLower(); // HIT CS-35
        var d = s.ToUpper(); // HIT CS-36
        var e = s.ToLowerInvariant(); // HIT CS-37
        var f = s.ToUpperInvariant(); // HIT CS-38
        var g = string.IsNullOrEmpty(s); // HIT CS-39
        var h = string.IsNullOrWhiteSpace(s); // HIT CS-40
        var i = s.Equals(t, StringComparison.Ordinal); // HIT CS-41
        var j = s.Equals(t, StringComparison.OrdinalIgnoreCase); // HIT CS-42
        var k = string.Equals(s, t, System.StringComparison.Ordinal); // HIT CS-41
        var l = s.Trim().ToLower() // HIT CS-35
            .StartsWith("a"); // HIT CS-33
        var lowerInv = s.ToLowerInvariant(); // MISS CS-35
        var upperInv = s.ToUpperInvariant(); // MISS CS-36
        var ws = String.IsNullOrWhiteSpace(t); // MISS CS-39
        var mode = Stats.Mode.Ordinal; // MISS CS-41
        var mode2 = Stats.Mode.OrdinalIgnoreCase; // MISS CS-42
        var cmp = StringComparer.Ordinal; // MISS CS-41
        var cmp2 = StringComparer.OrdinalIgnoreCase; // MISS CS-42
        var cur = StringComparison.CurrentCulture; // MISS CS-41 CS-42
        Func<string, bool> pred = s.StartsWith; // MISS CS-33
        Func<string, bool> pred2 = s.EndsWith; // MISS CS-34
        Func<string> low = s.ToLower; // MISS CS-35
        Func<string> lowInv = s.ToLowerInvariant; // MISS CS-37
        Func<string> upInv = s.ToUpperInvariant; // MISS CS-38
        Func<string?, bool> empty = string.IsNullOrEmpty; // MISS CS-39
        Func<string?, bool> blank = string.IsNullOrWhiteSpace; // MISS CS-40
        return a || b || g || h || i || j || k || l || ws || pred(c + d + e + f + lowerInv + upperInv);
    }
}

public class Numbers
{
    public decimal Run(decimal x, double y, DateTime at)
    {
        var a = Math.Round(x, 2, MidpointRounding.ToEven); // HIT CS-43
        var b = Math.Round(x, 2, MidpointRounding.AwayFromZero); // HIT CS-44
        var c = Math.Floor(x); // HIT CS-45
        var d = Math.Ceiling(x); // HIT CS-46
        var e = decimal.Floor(x); // HIT CS-45
        var f = Math.Ceiling(y); // HIT CS-46
        var due = at.AddDays(7); // HIT CS-47
        var mode = Stats.Mode.ToEven; // MISS CS-43
        var mode2 = Stats.Mode.AwayFromZero; // MISS CS-44
        var zero = MidpointRounding.ToZero; // MISS CS-43 CS-44
        Func<decimal, decimal> fl = Math.Floor; // MISS CS-45
        Func<decimal, decimal> ce = Math.Ceiling; // MISS CS-46
        var hours = at.AddHours(1); // MISS CS-47
        Func<double, DateTime> add = at.AddDays; // MISS CS-47
        return a + b + c + d + e + (decimal)f + due.Day + fl(x) + ce(x) + hours.Hour + add(1).Day;
    }
}
