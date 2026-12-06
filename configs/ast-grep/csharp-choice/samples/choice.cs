// 選擇點規則樣本:行尾 `// HIT <列號…>` = 那條規則有節點從這一行開始;`// MISS <列號…>` = 沒有節點從這一行開始。
// C# 型錄〈選擇點表〉每一列至少一個 HIT 與一個 MISS;configs/ast-grep/kotlin-android/check.py 的 choice_sample_problems 用真的 ast-grep 核對
// (兩個語言共用同一套核對;跑法見 check.py 的 --choice-pack)。
using System;
using System.Collections.Generic;
using System.Linq;

namespace Sample;

public class Relational
{
    public bool Run(int count, int limit, bool enabled, int a, int b)
    {
        if (count > limit && enabled) Save(count); // HIT CS-1 CS-7
        if (a < b) Save(a); // HIT CS-2
        if (a >= b || enabled) Save(b); // HIT CS-3 CS-8
        if (a <= b) Save(a); // HIT CS-4
        if (a == b) Save(a); // HIT CS-5
        if (a != b) Save(b); // HIT CS-6
        var ge = a >= b; // MISS CS-1 CS-5
        var le = a <= b; // MISS CS-2 CS-5
        var shl = a << b; // MISS CS-2 CS-4
        var shr = a >> b; // MISS CS-1 CS-3
        return ge == le; // HIT CS-5
    }

    // 泛型角括號、lambda 的 =>、樣式比對的關係樣式、後綴 ! 都不是比較或否定
    public int Shapes(List<int> xs, int a, int b, int c, string? s)
    {
        var list = new List<int>(); // MISS CS-1 CS-2
        Dictionary<string, List<int>> map = new(); // MISS CS-1 CS-2 CS-3
        var pos = xs.Where(x => x > 0); // HIT CS-1
        Func<int, int> f = x => x; // MISS CS-1 CS-3 CS-5
        var g = G(a < b > (c)); // MISS CS-1 CS-2
        if (a is > 3) Save(a); // MISS CS-1
        if (a is >= 3 and <= 9) Save(a); // MISS CS-3 CS-4 CS-7
        if (a is not 3 or 4) Save(a); // MISS CS-6 CS-8 CS-9
        var len = s!.Length; // MISS CS-9 CS-6
        var ne = a != b; // MISS CS-9
        return list.Count + map.Count + pos.Count() + f(g) + len;
    }

    private static void Save(int x) { }
    private static int G<T>(int x) => x;
}

public class Logical
{
    public bool Run(bool p, bool q, int flags)
    {
        var both = p && q; // HIT CS-7
        var either = p || q; // HIT CS-8
        var bitAnd = flags & 1; // MISS CS-7
        var bitOr = flags | 2; // MISS CS-8
        var no = !p; // HIT CS-9
        var neg = -flags; // MISS CS-9
        var inv = ~flags; // MISS CS-9
        var pre = ++flags; // MISS CS-9 CS-10
        return both || either || (no && bitAnd + bitOr + neg + inv + pre > 0);
    }
}

public class Arithmetic
{
    public int Run(int x, int a)
    {
        var s = x + a; // HIT CS-10
        var d = x - a; // HIT CS-11
        var m = x * a; // HIT CS-12
        var q = x / a; // HIT CS-13
        var r = x % a; // HIT CS-14
        x += a; // MISS CS-10
        x -= a; // MISS CS-11
        x /= a; // MISS CS-13
        x %= a; // MISS CS-14
        x++; // MISS CS-10
        var neg = -a; // MISS CS-11
        var text = "a" + x; // HIT CS-10
        var ch = 'a' + x; // HIT CS-10
        return s + d + m + q + r + neg + text.Length + ch;
    }

    // 指標宣告的 * 與取值不是乘法
    public unsafe int Pointers(int* p) // MISS CS-12
    {
        return *p; // MISS CS-12
    }
}

public class Statements
{
    public async System.Threading.Tasks.Task Run(int x, bool flag, List<int> xs)
    {
        Save(x); // HIT CS-15
        Notify(); // HIT CS-15
        await SendAsync(x); // HIT CS-15
        await SendAsync(x).ConfigureAwait(false); // HIT CS-15
        xs.Add(x); // HIT CS-15
        var y = Compute(x); // MISS CS-15
        x = Compute(y); // MISS CS-15
        x++; // MISS CS-15
        if (flag) Save(x); // MISS CS-15
        if (flag)
            Save(y); // MISS CS-15
        for (var i = 0; i < x; i++) Save(i); // MISS CS-15
        if (flag)
        {
            Save(x); // MISS CS-15
        }
        if (flag)
        {
            // 註解不算一句
            Save(y); // MISS CS-15
        }
        if (flag)
        {
            Save(x); // HIT CS-15
            // 中間的註解
            Notify(); // HIT CS-15
        }
        switch (x)
        {
            case 1:
                Save(x); // MISS CS-15
                break;
        }
        xs.ForEach(v =>
        {
            Save(v); // HIT CS-15
            Notify(); // HIT CS-15
        });
        return; // MISS CS-15
    }

    public void Only(int x)
    {
        Save(x); // MISS CS-15
    }

    public void Expr(int x) => Save(x); // MISS CS-15

    private static void Save(int x) { }
    private static void Notify() { }
    private static int Compute(int x) => x;
    private static System.Threading.Tasks.Task SendAsync(int x) => System.Threading.Tasks.Task.CompletedTask;
}

public class Node
{
    public Node? Next;
    public string? Name;
    public Node? Find() => Next;
}

public class Nulls
{
    public int Run(string? s, string t, Node? node, int[]? arr, int? n)
    {
        var a = s ?? t; // HIT CS-16
        var b = n ?? 0; // HIT CS-16
        var c = s ?? throw new ArgumentNullException(nameof(s)); // HIT CS-16
        var len = s?.Length; // HIT CS-17
        var next = node?.Find(); // HIT CS-17
        var deep = node?.Next?.Name; // HIT CS-17
        var far = node
            ?.Find(); // MISS CS-17
        var first = arr?[0]; // MISS CS-17
        var tern = n > 0 ? 1 : 0; // MISS CS-16 CS-17
        int? maybe = null; // MISS CS-16 CS-17
        s ??= t; // HIT CS-18
        s = t; // MISS CS-18 CS-16
        var e = a == b.ToString(); // MISS CS-16 CS-18
        return (len ?? 0) + (first ?? 0) + tern + (maybe ?? 0); // HIT CS-16
    }

    // 條件存取符定位不到的形狀(接收者與 ?. 中間夾註解):規則照樣命中、引擎不產生候選。這一行不標 HIT;
    // check.py 對這一列每個標 HIT 的位置核「從 $A 結尾往後跳過空白找得到 ?.」,把上面任一個 HIT 改成這種形狀自檢就會報
    public Node? Commented(Node? node) => node /* 中間夾註解 */ ?.Find();
}
