// API 兄弟寫法的位置限定樣本(標記格式同 choice.cs):每一列的每道限定各一筆,規則是逐列各寫一份,所以樣本也逐列各放。
// 每列四行:① `?.` 後面被呼叫 → 中;② 成員存取但沒被呼叫(屬性或方法群組)→ 不中;③ 同名識別字站在接收者位置 → 不中;④ 沒有接收者的裸呼叫 → 不中。
// 「要帶引數」的兩列(Any、All)另加沒帶引數的兩行。這支檔只求剖得出語法樹,不求編得過。
namespace Sample;

public class ApiGuards
{
    public void Run(dynamic recv, dynamic arg)
    {
        var c19 = recv?.First(arg); // HIT CS-19
        var p19 = recv.First; // MISS CS-19
        var r19 = First.Run(arg); // MISS CS-19
        var b19 = First(arg); // MISS CS-19
        var c20 = recv?.FirstOrDefault(arg); // HIT CS-20
        var p20 = recv.FirstOrDefault; // MISS CS-20
        var r20 = FirstOrDefault.Run(arg); // MISS CS-20
        var b20 = FirstOrDefault(arg); // MISS CS-20
        var c21 = recv?.Single(arg); // HIT CS-21
        var p21 = recv.Single; // MISS CS-21
        var r21 = Single.Run(arg); // MISS CS-21
        var b21 = Single(arg); // MISS CS-21
        var c22 = recv?.SingleOrDefault(arg); // HIT CS-22
        var p22 = recv.SingleOrDefault; // MISS CS-22
        var r22 = SingleOrDefault.Run(arg); // MISS CS-22
        var b22 = SingleOrDefault(arg); // MISS CS-22
        var c23 = recv?.Any(arg); // HIT CS-23
        var p23 = recv.Any; // MISS CS-23
        var r23 = Any.Run(arg); // MISS CS-23
        var b23 = Any(arg); // MISS CS-23
        var n23 = recv.Any(); // MISS CS-23
        var m23 = recv?.Any(); // MISS CS-23
        var c24 = recv?.All(arg); // HIT CS-24
        var p24 = recv.All; // MISS CS-24
        var r24 = All.Run(arg); // MISS CS-24
        var b24 = All(arg); // MISS CS-24
        var n24 = recv.All(); // MISS CS-24
        var m24 = recv?.All(); // MISS CS-24
        var c25 = recv?.Skip(arg); // HIT CS-25
        var p25 = recv.Skip; // MISS CS-25
        var r25 = Skip.Run(arg); // MISS CS-25
        var b25 = Skip(arg); // MISS CS-25
        var c26 = recv?.Take(arg); // HIT CS-26
        var p26 = recv.Take; // MISS CS-26
        var r26 = Take.Run(arg); // MISS CS-26
        var b26 = Take(arg); // MISS CS-26
        var c27 = recv?.OrderBy(arg); // HIT CS-27
        var p27 = recv.OrderBy; // MISS CS-27
        var r27 = OrderBy.Run(arg); // MISS CS-27
        var b27 = OrderBy(arg); // MISS CS-27
        var c28 = recv?.OrderByDescending(arg); // HIT CS-28
        var p28 = recv.OrderByDescending; // MISS CS-28
        var r28 = OrderByDescending.Run(arg); // MISS CS-28
        var b28 = OrderByDescending(arg); // MISS CS-28
        var c29 = recv?.Min(arg); // HIT CS-29
        var p29 = recv.Min; // MISS CS-29
        var r29 = Min.Run(arg); // MISS CS-29
        var b29 = Min(arg); // MISS CS-29
        var c30 = recv?.Max(arg); // HIT CS-30
        var p30 = recv.Max; // MISS CS-30
        var r30 = Max.Run(arg); // MISS CS-30
        var b30 = Max(arg); // MISS CS-30
        var c31 = recv?.Union(arg); // HIT CS-31
        var p31 = recv.Union; // MISS CS-31
        var r31 = Union.Run(arg); // MISS CS-31
        var b31 = Union(arg); // MISS CS-31
        var c32 = recv?.Concat(arg); // HIT CS-32
        var p32 = recv.Concat; // MISS CS-32
        var r32 = Concat.Run(arg); // MISS CS-32
        var b32 = Concat(arg); // MISS CS-32
        var c33 = recv?.StartsWith(arg); // HIT CS-33
        var p33 = recv.StartsWith; // MISS CS-33
        var r33 = StartsWith.Run(arg); // MISS CS-33
        var b33 = StartsWith(arg); // MISS CS-33
        var c34 = recv?.EndsWith(arg); // HIT CS-34
        var p34 = recv.EndsWith; // MISS CS-34
        var r34 = EndsWith.Run(arg); // MISS CS-34
        var b34 = EndsWith(arg); // MISS CS-34
        var c35 = recv?.ToLower(arg); // HIT CS-35
        var p35 = recv.ToLower; // MISS CS-35
        var r35 = ToLower.Run(arg); // MISS CS-35
        var b35 = ToLower(arg); // MISS CS-35
        var c36 = recv?.ToUpper(arg); // HIT CS-36
        var p36 = recv.ToUpper; // MISS CS-36
        var r36 = ToUpper.Run(arg); // MISS CS-36
        var b36 = ToUpper(arg); // MISS CS-36
        var c37 = recv?.ToLowerInvariant(arg); // HIT CS-37
        var p37 = recv.ToLowerInvariant; // MISS CS-37
        var r37 = ToLowerInvariant.Run(arg); // MISS CS-37
        var b37 = ToLowerInvariant(arg); // MISS CS-37
        var c38 = recv?.ToUpperInvariant(arg); // HIT CS-38
        var p38 = recv.ToUpperInvariant; // MISS CS-38
        var r38 = ToUpperInvariant.Run(arg); // MISS CS-38
        var b38 = ToUpperInvariant(arg); // MISS CS-38
        var c39 = recv?.IsNullOrEmpty(arg); // HIT CS-39
        var p39 = recv.IsNullOrEmpty; // MISS CS-39
        var r39 = IsNullOrEmpty.Run(arg); // MISS CS-39
        var b39 = IsNullOrEmpty(arg); // MISS CS-39
        var c40 = recv?.IsNullOrWhiteSpace(arg); // HIT CS-40
        var p40 = recv.IsNullOrWhiteSpace; // MISS CS-40
        var r40 = IsNullOrWhiteSpace.Run(arg); // MISS CS-40
        var b40 = IsNullOrWhiteSpace(arg); // MISS CS-40
        var c45 = recv?.Floor(arg); // HIT CS-45
        var p45 = recv.Floor; // MISS CS-45
        var r45 = Floor.Run(arg); // MISS CS-45
        var b45 = Floor(arg); // MISS CS-45
        var c46 = recv?.Ceiling(arg); // HIT CS-46
        var p46 = recv.Ceiling; // MISS CS-46
        var r46 = Ceiling.Run(arg); // MISS CS-46
        var b46 = Ceiling(arg); // MISS CS-46
        var c47 = recv?.AddDays(arg); // HIT CS-47
        var p47 = recv.AddDays; // MISS CS-47
        var r47 = AddDays.Run(arg); // MISS CS-47
        var b47 = AddDays(arg); // MISS CS-47
    }
}
