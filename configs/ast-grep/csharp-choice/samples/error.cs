// 語法錯誤規則樣本(標記格式同 choice.cs):語法樹會剖錯的形狀要命中 syntax-error,範圍內的選擇點由引擎略過。
// 這些形狀語法樹上沒有比較或算術節點,所以同一行也標對應列的 MISS(漏挑、少檢查的方向;計劃〈不做〉)。
using System.Collections.Generic;

namespace Sample;

public class D
{
    public int B;
}

public class Misparsed
{
    // ① 比較被剖成泛型引數:兩個引數被當成一個宣告運算式(型別是泛型名)
    public bool Generic(int a, int b, int c, int d)
    {
        var p = F(a < b, c > d); // HIT syntax-error
        var q = F(a < b, b > c); // HIT syntax-error
        var r = F(a < b, c > d); // MISS CS-1 CS-2
        var ok = F(a < b, (c > d)); // MISS syntax-error
        var ok2 = F(a <= b, c > d); // MISS syntax-error
        var ok3 = F(a < b, c > d + 1); // MISS syntax-error
        var e1 = F(a < b, c >= d); // HIT syntax-error
        var e2 = F(a < b, c > -d); // HIT syntax-error
        var same = List<int>.Equals(a, b) == G<int>(c > d); // MISS syntax-error
        if (Try(out List<int> xs)) return xs.Count > 0; // MISS syntax-error
        if (Try(out var ys)) return ys.Count > 0; // MISS syntax-error
        if (Try(xs: out List<int> zs)) return zs.Count > 0; // MISS syntax-error
        return p && q && r && ok && ok2 && ok3 && e1 && e2 && same;
    }

    // ② 括號開頭接 - + * & 被剖成「轉型成 a、運算元是一元式」
    public unsafe int Cast(int a, int b, int x, int y, D d, int[] arr)
    {
        var m = (a) - b; // HIT syntax-error
        var p = (a) + b; // HIT syntax-error
        var t = (a) * b; // HIT syntax-error
        var n = (a) & b; // HIT syntax-error
        var m2 = (x) - (y); // HIT syntax-error
        var m3 = (d.B) - 1; // HIT syntax-error
        var m4 = (arr[0]) - 1; // HIT syntax-error
        var real = (int)-b; // HIT syntax-error
        var gone = (a) - b; // MISS CS-11
        var gone2 = (a) + b; // MISS CS-10
        var bitor = (a) | b; // MISS syntax-error
        var neg = (long)~b; // MISS syntax-error
        var not = (object)!(a > b); // MISS syntax-error
        var plain = (long)b; // MISS syntax-error
        var paren = (a - b); // MISS syntax-error
        var call = (a).ToString(); // MISS syntax-error
        return m + p + t + n + m2 + m3 + m4 + real + gone + gone2 + bitor + (int)neg + (int)plain + paren + call.Length + (not is null ? 0 : 1);
    }

    private static bool F(bool a, bool b) => a && b;
    private static bool G<T>(bool a) => a;
    private static bool Try(out List<int> xs) { xs = new List<int>(); return true; }
}
