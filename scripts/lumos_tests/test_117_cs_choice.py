# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_117_cs_choice:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── C# 型錄第三批:常見業務寫法的兄弟互換(Projects/CSharp選擇點第三批_計劃;條款 S1–S5)──
# 判準來源:計劃〈驗收條款〉與〈預期值表〉各列。第三批是連號 CS-76 到 CS-120(45 列,沒有空號);類別對規則檔:API→api.yml、AOR→aor.yml、UOI→uoi.yml。
_CSC_NEW = tuple(f"CS-{i}" for i in range(76, 121))
_CSC_FILES = {"API": "api.yml", "AOR": "aor.yml", "UOI": "uoi.yml"}
_CSC_NON_API = {"CS-81": ("UOI", "運算元起始"), "CS-82": ("AOR", "運算子"), "CS-83": ("AOR", "運算子")}
_CSC_SAME_TIER = ("CS-81", "CS-82", "CS-83")   # 跟既有運算子列同一級(第 3 級)的新列:規則要自己讓開
# S3 釘值:第三批實作時(2026-12-08)第二批 22 列的整行 sha256 前 16 字與 22 條規則段(算法同 _csb_segs);加第三批不准動到它們
_CSC_B2_ROWS = {
    'CS-48': '6cbbb781243ab9ed', 'CS-50': '86cf9533bca5d6aa', 'CS-51': '5e7a6240c8f85a8e', 'CS-52': 'a9000e1a5a8da76b',
    'CS-53': 'ddfe4aa05332517e', 'CS-54': '450941aaee614ba2', 'CS-55': '266f6eacd73a1a4f', 'CS-56': 'c7df888a1b1425a6',
    'CS-58': '009e019c69fa2f84', 'CS-59': 'dbe512c71729d40d', 'CS-60': 'cc4aeacc394d5e53', 'CS-61': '31a4c43511750331',
    'CS-62': '9541f17ac4fb2630', 'CS-63': 'ab1b2da5ccf24067', 'CS-64': '9e21f9c90efe1af0', 'CS-65': 'c3b085525a5d2b94',
    'CS-67': '7b578d7a51a5f9ed', 'CS-68': 'b7ec24f5fd5d74fb', 'CS-72': 'a179ffa5935fc800', 'CS-73': '3d1eccbeae0630fc',
    'CS-74': '88165edfc95471c0', 'CS-75': 'a5a1bb24eea3f60d',
}
_CSC_B2_SEGS = {
    'CS-48': ('api.yml', '2374bdd40e9f180d'), 'CS-50': ('api.yml', '0ba52938163c578e'), 'CS-51': ('api.yml', '0cd8c2dff18eebcf'),
    'CS-52': ('api.yml', 'b7df7d309f1da8fa'), 'CS-53': ('sbr.yml', '066d30a1331f9db4'), 'CS-54': ('sbr.yml', 'd53b61eab3f8a25c'),
    'CS-55': ('api.yml', '7d4c9b9acd4a57b0'), 'CS-56': ('api.yml', 'eb73a2b9de2ca084'), 'CS-58': ('api.yml', '6baa87e325f9f958'),
    'CS-59': ('api.yml', 'fef381413b9b3b61'), 'CS-60': ('api.yml', 'e370f59d23306ce4'), 'CS-61': ('api.yml', '1d4aef2e5e43c63d'),
    'CS-62': ('api.yml', 'bac0ec23f59999eb'), 'CS-63': ('api.yml', 'fd6dfe73806f00eb'), 'CS-64': ('api.yml', '0ebb4493884b143a'),
    'CS-65': ('api.yml', 'b7b61fa4bb8ec5b7'), 'CS-67': ('api.yml', 'dc59099a16d2eca2'), 'CS-68': ('api.yml', '446be73f1bd9a5e9'),
    'CS-72': ('sbr.yml', '2f280b151bebb938'), 'CS-73': ('api.yml', '67a20a09a0fcfd57'), 'CS-74': ('api.yml', '8a1ac53c44b1f494'),
    'CS-75': ('api.yml', 'aff13bae27c12fa8'),
}
# S2 預期值表「不該挑」各列:(樣本那一行的程式碼片段, 標 MISS 的列號)
_CSC_S2_MISS = (
    ("public double TotalMinutes { get; set; }", "CS-78"), ("m.TotalMinutes = 3;", "CS-78"), ("var f = m.TotalDays();", "CS-76"),
    ("if (!flag) n = 5;", "CS-81"), ("if (job.Log.IsEnabled(LogLevel.Debug)) n = 8;", "CS-81"), ("if (n > 3) n = 6;", "CS-81"), ("var keep = flag;", "CS-81"),
    ("if (flag && job.Done) n = 4;", "CS-81"), ("if (flag) n = n + 1;", "CS-81"), ("var u = flag ? n + 1 : 2;", "CS-81"),
    ("if (xs.Any(x => x > 3)) n = 9;", "CS-81"),
    ("other.Stock += qty * 2;", "CS-82"), ("Balance -= amount * 2;", "CS-83"), ("if (qty > 0) Stock += qty;", "CS-82"), ("if (qty > 0) Stock -= qty;", "CS-83"),
    ("Changed += OnChanged;", "CS-82"), ("Changed -= OnChanged;", "CS-83"), ("for (var i = 0; i < qty; i += 2) { }", "CS-82"),
    ("var g = Math.Round(x, MidpointRounding.ToEven);", "CS-84"), ("var h = Math.Round(x, 2, MidpointRounding.AwayFromZero);", "CS-84"),
    ("[JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)]", "CS-92"), ("[JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingDefault)]", "CS-93"),
    ("var n = ids.Distinct(EqualityComparer<int>.Default).Count();", "CS-104"), ("var q = ids.DefaultIfEmpty(0).Max();", "CS-105"),
    ("var f3 = maybe.GetValueOrDefault(5);", "CS-117"), ("db.Entry(xs[0]).State = EntityState.Added;", "CS-118"),
    # 設計審第一輪補的形狀:事件接線只看結構(前五行是真實語料漏掉的形狀)、迴圈游標、測試翻不了的條件、自訂 Truncate、
    # 帶捨入模式的 Math.Round 引數、switch 標籤上兄弟成員同在、屬性層級的 JsonIgnore
    ("refresh.RefreshRequested += DoRefresh;", "CS-82"), ("hub.OnShow += ShowToast;", "CS-82"), ("hub.OnHide += HideToast;", "CS-82"),
    ("hub.OnShow -= ShowToast;", "CS-83"), ("hub.Tick += this.HideToast;", "CS-82"), ("Changed += Record;", "CS-82"),
    ("offset += pageSize;", "CS-82"), ("total -= pageSize;", "CS-83"),
    ("if (disposing)", "CS-81"), ("if (env.IsDevelopment())", "CS-81"), ("if (ok) { sum = 1; } else { sum = sum + 1; }", "CS-81"),
    ("var a = text.Truncate(10);", "CS-96"), ("var b = stamp.Truncate(TimeSpan.FromSeconds(1));", "CS-96"),
    ("var d = Math.Round(ts.TotalMinutes, MidpointRounding.AwayFromZero);", "CS-78"),
    ("var e = Math.Round(ts.TotalSeconds, 2, MidpointRounding.ToEven);", "CS-79"),
    ("case EntityState.Modified: return 1;", "CS-118"), ("case EntityState.Unchanged: return 2;", "CS-119"),
    ('EntityState.Modified => "dirty",', "CS-118"), ('EntityState.Unchanged => "clean",', "CS-119"),
    ("[System.Text.Json.Serialization.JsonIgnoreAttribute(Condition = JsonIgnoreCondition.WhenWritingDefault)]", "CS-93"),
    # 設計審第二輪補的形狀:迴圈條件整類不收、主機環境檢查、Math 四個方法的引數(就是它、或它跟整數常數的運算)、存在性檢查、轉型與泛型的方法群組、
    # ?. 後面的方法呼叫
    ("while (flag) { flag = false; }", "CS-81"), ("do { n = 1; } while (flag);", "CS-81"), ("while (job.Next()) { n = 1; }", "CS-81"),
    ("do { n = 2; } while (job.Next());", "CS-81"), ('if (env.IsEnvironment("Build")) n = 8;', "CS-81"), ("if (env.IsProduction()) n = 8;", "CS-81"),
    ("if (log.IsEnabled(Microsoft.Extensions.Logging.LogLevel.Debug)) n = 8;", "CS-81"),
    ("var d2 = Math.Round(ts.TotalMinutes / 60);", "CS-78"), ("var e2 = Math.Ceiling(ts.TotalMinutes);", "CS-78"),
    ("var f2 = Math.Floor(ts.TotalMinutes * 2);", "CS-78"), ("var g2 = Math.Truncate(ts.TotalMinutes);", "CS-78"),
    ("var i2 = global::System.Math.Round(ts.TotalMinutes);", "CS-78"), ("var c2 = maybe?.TotalMinutes();", "CS-78"),
    ('var k1 = s.IndexOf("@") >= 0;', "CS-108"), ('var k4 = s.IndexOf("@") == -1;', "CS-108"),
    ('var l2 = s.LastIndexOf("@") < 0;', "CS-109"), ('var l3 = s.LastIndexOf("@") != -1;', "CS-109"),
    ("hub.Tick += (Action)Flush;", "CS-82"), ("hub.Tick -= (Action)Flush;", "CS-83"), ("hub.Tick += Make<int>;", "CS-82"),
    ("hub.Tick -= Elsewhere.Make<int>;", "CS-83"), ("Func<double, double> cut = Math.Truncate;", "CS-96"),
    # 代碼審第一輪補的形狀:Math 引數整個只由這個成員、整數常數、二元運算式、括號組成的(多層也算)、存在性檢查的括號與對調寫法、
    # 第二個引數是 StringComparison 成員的、委派建立的形狀(new 恰好一個引數,是名字)、唯一引數是變數的 new(已知限制:跟委派建立分不出來)
    ("var m2a = Math.Round(ts.TotalMinutes * 100 / 60);", "CS-78"), ("var m2b = Math.Round((ts.TotalMinutes + 5) * 2);", "CS-78"),
    ("var m2g = Math.Round((60 * 24) - ts.TotalMinutes);", "CS-78"),
    ('var x0i = (s.IndexOf("@")) >= 0;', "CS-108"), ('var x0l = 0 <= s.IndexOf("@");', "CS-108"), ('var x1n = -1 != s.LastIndexOf("@");', "CS-109"),
    ('var x1f = s.LastIndexOf("@", StringComparison.OrdinalIgnoreCase) >= 0;', "CS-109"),
    ("hub.Tick += new Action(Elsewhere);", "CS-82"), ("total -= new Money(amount);", "CS-83"),
)
# S2 預期值表「該挑」各列(設計審第一輪補的對照:收窄沒有把該挑的形狀一起關掉):(樣本那一行的程式碼, 標 HIT 的列號)
_CSC_S2_HIT = (
    ("sum += item.Price;", "CS-82"), ("sum -= item.Price;", "CS-83"), ("sum += Step;", "CS-82"), ("sum += pageSize;", "CS-82"),
    ("cb += act;", "CS-82"), ("hub.OnShow += Elsewhere.Handle;", "CS-82"),
    ("if (ok) { sum = 1; }", "CS-81"), ("var c = System.Math.Truncate(x);", "CS-96"),
    ("var f = Math.Round(ts.TotalHours / 2.0, MidpointRounding.ToEven);", "CS-77"),
    ("var h = st switch { EntityState.Modified => 1, _ => 0 };", "CS-118"), ("var i = st is EntityState.Unchanged;", "CS-119"),
    ("[JsonSourceGenerationOptions(DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingNull)]", "CS-92"),
    # 設計審第二輪補的對照:排除改成只看結構之後該挑回來的(功能旗標、沒有引數的 IsEnabled、別的名字帶 LogLevel、沒有接收者或帶引數的環境檢查同名方法)、
    # 只有負號的、Math 引數裡另一邊是小數常數或變數的、隔一層呼叫或多包一層括號的、位置拿去用的 IndexOf、global:: 開頭的 Truncate
    ('if (flags.IsEnabled("beta")) n = 8;', "CS-81"), ("if (job.IsEnabled()) n = 8;", "CS-81"), ("if (job.Allows(LogLevel.Debug)) n = 8;", "CS-81"),
    ("if (IsDevelopment()) n = 8;", "CS-81"), ("if (job.IsDevelopment(n)) n = 8;", "CS-81"), ("if (job.Check(-1))", "CS-81"),
    ("sum += -delta;", "CS-82"), ("sum -= -delta;", "CS-83"),
    ("var j2 = Math.Round(ts.TotalMinutes / 60.0);", "CS-78"), ("var k2 = Math.Round(Scale(ts.TotalMinutes), 1);", "CS-78"),
    ("var p2 = Math.Round(ts.TotalMinutes / rate, 2);", "CS-78"), ("var q2 = Math.Round((ts.TotalMinutes + lag) * 2);", "CS-78"),
    ('var k7 = s.IndexOf("@") > 0;', "CS-108"), ('var l11 = s.Substring(s.IndexOf("@") + 1);', "CS-108"), ('var l9 = s.LastIndexOf("@") == 3;', "CS-109"),
    ("var g = global::System.Math.Truncate(x);", "CS-96"),
    # 代碼審第一輪補的對照:Math 引數經過別的呼叫或三元的(換了編不過,已知限制,照挑)、另一邊是整數變數的、帶起點引數的 IndexOf 存在性檢查
    # (兩個方向掃的範圍不同,不等價)、比較方向對不上的對調寫法、值型別的 new 累加、global:: 開頭的列舉成員
    ("var m2h = Math.Round(ok ? ts.TotalMinutes : 0);", "CS-78"), ("var m2i = Math.Round(Math.Abs(ts.TotalMinutes));", "CS-78"),
    ("var m2k = Math.Round(ts.TotalMinutes * 100 / n);", "CS-78"),
    ('var x0a = s.IndexOf("@", 1) >= 0;', "CS-108"), ("var x1b = s.LastIndexOf('@', 1) == -1;", "CS-109"), ('var x0s = 0 < s.IndexOf("@");', "CS-108"),
    ("deadline += new TimeSpan(0, 5, 0);", "CS-82"), ("total -= new Money(5);", "CS-83"), ("total += new(1, 2);", "CS-82"),
    ("var g0 = global::System.StringComparer.Ordinal;", "CS-88"), ("var g7 = global::Microsoft.EntityFrameworkCore.EntityState.Unchanged;", "CS-119"),
)
# S4 釘值:樣本 choice-batch3.cs 裡同一行有新舊兩個呼叫類(API)列的六行 → (程式碼, 只用既有列挑到的列, 加了第三批挑到的列)。
# 已知行為:同一類別挑錨點最左邊的,新列的錨點在左邊時既有的呼叫類列會被換掉(計劃〈既有列優先〉;真實語料與探針 0 行、構造得出)
_CSC_API_OVER_API = (
    ("var t = items.Sum(i => Math.Max(i.A, 0));", "CS-30", "CS-102"),
    ("var u = ids.Except(done).First();", "CS-19", "CS-112"),
    ("var v = items.TakeWhile(q => q.Ok).FirstOrDefault();", "CS-20", "CS-113"),
    ("var w = names.Distinct().OrderBy(n => n).ToList();", "CS-27", "CS-104"),
    ("var b = items.Where(i => i.A > 0).Distinct().ToList().Single();", "CS-21", "CS-104"),
    ("var f = Math.Round(ts.TotalHours / 2.0, MidpointRounding.ToEven);", "CS-43", "CS-77"),
)
# S9 釘值:45 列各自的 (型錄「候選壞法」欄, 特殊動作, 樣本 choice-batch3.cs 裡標 HIT 的那一行程式碼, 引擎實際換出來的那一行——候選有幾個就有幾行)。
# 換出來的那一行是照型錄列文「為什麼行為不同」講的兄弟寫法手寫的(不是抄引擎輸出):CS-82、CS-83 的候選欄寫 `$A - $B`、`$A + $B`,
# 引擎只換運算子記號的第一個字元,所以實際要是 `-=`、`+=`
_CSC_CANDS = {
    "CS-76": (("Days",), None, "var a = ts.TotalDays;", ("var a = ts.Days;",)),
    "CS-77": (("Hours",), None, "var b = (job.End - job.Start).TotalHours;", ("var b = (job.End - job.Start).Hours;",)),
    "CS-78": (("Minutes",), None, "var c = ts.TotalMinutes;", ("var c = ts.Minutes;",)),
    "CS-79": (("Seconds",), None, "var d = maybe?.TotalSeconds;", ("var d = maybe?.Seconds;",)),
    "CS-80": (("Milliseconds",), None, "var e = job.Elapsed.TotalMilliseconds;", ("var e = job.Elapsed.Milliseconds;",)),
    "CS-81": (("!$X",), None, "if (job.IsReady()) n = 3;", ("if (!job.IsReady()) n = 3;",)),
    "CS-82": (("$A - $B",), None, "Balance += amount;", ("Balance -= amount;",)),
    "CS-83": (("$A + $B",), None, "other.Stock -= qty;", ("other.Stock += qty;",)),
    "CS-84": (("Math.Round($A, $B, MidpointRounding.AwayFromZero)",), None, "var a = Math.Round(x, 2);",
              ("var a = Math.Round(x, 2, MidpointRounding.AwayFromZero);",)),
    "CS-85": (("Math.Round($A, MidpointRounding.AwayFromZero)",), None, "var c = Math.Round(x);", ("var c = Math.Round(x, MidpointRounding.AwayFromZero);",)),
    "CS-86": (("decimal.Round($A, $B, MidpointRounding.AwayFromZero)",), None, "var d = decimal.Round(v, 2);",
              ("var d = decimal.Round(v, 2, MidpointRounding.AwayFromZero);",)),
    "CS-87": (("decimal.Round($A, MidpointRounding.AwayFromZero)",), None, "var f = decimal.Round(v);",
              ("var f = decimal.Round(v, MidpointRounding.AwayFromZero);",)),
    "CS-88": (("OrdinalIgnoreCase",), None, "var a = new Dictionary<string, int>(StringComparer.Ordinal);",
              ("var a = new Dictionary<string, int>(StringComparer.OrdinalIgnoreCase);",)),
    "CS-89": (("Ordinal",), None, "var b = names.Distinct(StringComparer.OrdinalIgnoreCase);", ("var b = names.Distinct(StringComparer.Ordinal);",)),
    "CS-90": (("ThenByDescending", "OrderBy"), None, "var a = xs.OrderBy(o => o.Total).ThenBy(o => o.Id).ToList();",
              ("var a = xs.OrderBy(o => o.Total).ThenByDescending(o => o.Id).ToList();", "var a = xs.OrderBy(o => o.Total).OrderBy(o => o.Id).ToList();")),
    "CS-91": (("ThenBy",), None, "var b = xs.OrderBy(o => o.Total).ThenByDescending(o => o.Id).ToList();",
              ("var b = xs.OrderBy(o => o.Total).ThenBy(o => o.Id).ToList();",)),
    "CS-92": (("WhenWritingDefault",), None, "public JsonSerializerOptions Opt = new() { DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingNull };",
              ("public JsonSerializerOptions Opt = new() { DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingDefault };",)),
    "CS-93": (("WhenWritingNull",), None, "o.DefaultIgnoreCondition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault;",
              ("o.DefaultIgnoreCondition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull;",)),
    "CS-94": (("None",), None, "var e = s.Split(',', StringSplitOptions.RemoveEmptyEntries);", ("var e = s.Split(',', StringSplitOptions.None);",)),
    "CS-95": (("RemoveEmptyEntries",), None, "var f = s.Split(',', StringSplitOptions.None);", ("var f = s.Split(',', StringSplitOptions.RemoveEmptyEntries);",)),
    "CS-96": (("Floor",), None, "var l = decimal.Truncate(v);", ("var l = decimal.Floor(v);",)),
    "CS-97": (("First",), None, "var d = xs.Last();", ("var d = xs.First();",)),
    "CS-98": (("FirstOrDefault",), None, "var e = xs.LastOrDefault(o => o.Total > 0);", ("var e = xs.FirstOrDefault(o => o.Total > 0);",)),
    "CS-99": (("FirstAsync",), None, "var f = await db.Orders.OrderBy(o => o.Id).LastAsync();", ("var f = await db.Orders.OrderBy(o => o.Id).FirstAsync();",)),
    "CS-100": (("FirstOrDefaultAsync",), None, "var g = await db.Orders.OrderBy(o => o.Id).LastOrDefaultAsync();",
               ("var g = await db.Orders.OrderBy(o => o.Id).FirstOrDefaultAsync();",)),
    "CS-101": (("DateTime",), None, "var l = job.Maybe?.UtcDateTime;", ("var l = job.Maybe?.DateTime;",)),
    "CS-102": (("Max",), None, "var j = xs.Sum(o => o.Total);", ("var j = xs.Max(o => o.Total);",)),
    "CS-103": (("Min",), None, "var k = xs.Average(o => o.Total);", ("var k = xs.Min(o => o.Total);",)),
    "CS-104": ((), "drop_call", "var m = ids.Distinct().Count();", ("var m = ids.Count();",)),
    "CS-105": ((), "drop_call", "from y in g2.DefaultIfEmpty()", ("from y in g2",)),
    "CS-106": (("TrimEnd",), None, "var i = s.TrimStart('0');", ("var i = s.TrimEnd('0');",)),
    "CS-107": (("TrimStart",), None, "var j = s.TrimEnd('/');", ("var j = s.TrimStart('/');",)),
    "CS-108": (("LastIndexOf",), None, "var l = s.IndexOf('.');", ("var l = s.LastIndexOf('.');",)),
    "CS-109": (("IndexOf",), None, "var m = s.LastIndexOf('.');", ("var m = s.IndexOf('.');",)),
    "CS-110": (("PadRight",), None, "var n = s.PadLeft(8, '0');", ("var n = s.PadRight(8, '0');",)),
    "CS-111": (("PadLeft",), None, "var o = s.PadRight(8);", ("var o = s.PadLeft(8);",)),
    "CS-112": (("Intersect",), None, "var w = ids.Except(ids).ToList();", ("var w = ids.Intersect(ids).ToList();",)),
    "CS-113": (("SkipWhile",), None, "var y2 = ids.TakeWhile(z => z > 0).ToList();", ("var y2 = ids.SkipWhile(z => z > 0).ToList();",)),
    "CS-114": (("TakeWhile",), None, "var z2 = ids.SkipWhile(z => z > 0).ToList();", ("var z2 = ids.TakeWhile(z => z > 0).ToList();",)),
    "CS-115": (("MinBy",), None, "var a3 = xs.MaxBy(z => z.Total);", ("var a3 = xs.MinBy(z => z.Total);",)),
    "CS-116": (("MaxBy",), None, "var b3 = xs.MinBy(z => z.Total);", ("var b3 = xs.MaxBy(z => z.Total);",)),
    "CS-117": (("$A.Value",), None, "var e3 = p.Limit.GetValueOrDefault();", ("var e3 = p.Limit.Value;",)),
    "CS-118": (("Unchanged",), None, "db.Entry(xs[0]).State = EntityState.Modified;", ("db.Entry(xs[0]).State = EntityState.Unchanged;",)),
    "CS-119": (("Modified",), None, "db.Entry(xs[0]).State = EntityState.Unchanged;", ("db.Entry(xs[0]).State = EntityState.Modified;",)),
    "CS-120": (("AddDays",), None, "var due = job.Start.AddMonths(1);", ("var due = job.Start.AddDays(1);",)),
}
# S10:CS-81 的掃描成本對照用的「下限規則」——三種節點各問一次父節點。語法樹工具取父節點要從樹根往下找、成本跟巢狀深度成正比,
# 所以這是「每個識別字、成員存取、呼叫都要看一次坐在哪裡」的規則做得到的最低成本;CS-81 跟它比倍數,機器忙的時候兩邊一起慢、比值不變
_CSC_FLOOR_RULE = ("id: FLOOR\nlanguage: csharp\nseverity: hint\nmessage: floor\nrule:\n  all:\n    - any:\n        - kind: identifier\n"
                   "        - kind: member_access_expression\n        - kind: invocation_expression\n"
                   "    - not: {not: {inside: {kind: if_statement, field: condition}}}\n")


# S11 釘值:45 條規則各自的 (規則段 sha256 前 16 字(算法同 _csb_segs,註解不算), 排除臂數, 樣本 choice-batch3.cs 標 HIT 那一列的行數, 標 MISS 的行數)。
# 排除臂 = 規則的 rule 與 constraints 裡每一個 not、any 與 all 清單的每一項、每個正則的每個選項((a|b) 的每一邊、後面接 ? 的群組、短字元集的每個字元;
# 只管空白與換行的 \s*、[ \t]*、\r? 不算)。2026-12-08 逐臂改壞過、2026-12-09 代碼審第一輪改規則後整套重做:每一臂拿掉之後 -k cs_choice_b3 都會紅
# (做法在審查卷證 governance/review-reports/CSharp選擇點第三批/evidence/r2-fold/,最新的臂表與逐臂結果在
# governance/review-reports/code-CSharp選擇點第三批/evidence/r1-fold/)。規則或樣本一動這張表就對不上——那是要你重做列舉與逐臂改壞、再更新這張表,不是只改數字
# >>> _CSC_ARMS 釘值(機械產生)
_CSC_ARMS = {
    'CS-76': ('17c2ce9aabe7d023', 29, 12, 23), 'CS-77': ('35b41cf7ca767189', 29, 13, 22), 'CS-78': ('9242b5c4984bad17', 29, 12, 24),
    'CS-79': ('0ca7e283d7ce9edd', 29, 12, 23), 'CS-80': ('a337028e6b073bfd', 29, 12, 23), 'CS-81': ('b9478f09d2516b09', 54, 17, 37),
    'CS-82': ('3a37d8a123ee7302', 56, 19, 44), 'CS-83': ('1f2b35ed754259e1', 56, 15, 41), 'CS-84': ('da770d78bbdf0327', 1, 2, 2),
    'CS-85': ('144481fd11288d55', 0, 1, 2), 'CS-86': ('eb3739cff822e677', 3, 2, 2), 'CS-87': ('b88f015087a63cae', 2, 2, 2),
    'CS-88': ('b80592d9f8d23762', 4, 3, 2), 'CS-89': ('2780806454728da1', 4, 3, 2), 'CS-90': ('9a84b020d8d0e212', 5, 2, 3),
    'CS-91': ('fc371933292d9053', 5, 2, 3), 'CS-92': ('0a723efe16aeb261', 8, 4, 6), 'CS-93': ('bbb18ff1b13536f9', 8, 3, 6),
    'CS-94': ('c7b8a70d3168572f', 4, 3, 3), 'CS-95': ('559fef682f628efb', 4, 3, 3), 'CS-96': ('fe9709655a31be76', 7, 5, 4),
    'CS-97': ('2814a465aef55343', 5, 2, 4), 'CS-98': ('6a4a783fd4bb70ef', 5, 2, 3), 'CS-99': ('302d0f30426b2c1c', 5, 2, 3),
    'CS-100': ('91a4ebbf9b166132', 5, 2, 3), 'CS-101': ('3a7029e2bc71f070', 7, 2, 5), 'CS-102': ('245d243989477838', 5, 3, 3),
    'CS-103': ('41c0d781e77e62b1', 5, 2, 3), 'CS-104': ('562853b54d58e41e', 3, 4, 2), 'CS-105': ('f100582af9f87bae', 3, 2, 2),
    'CS-106': ('c042eb19d8e54f61', 5, 2, 3), 'CS-107': ('2e7ca964b1005031', 5, 2, 3), 'CS-108': ('0da426803f4fb86e', 35, 18, 21),
    'CS-109': ('05190325232e86b5', 35, 17, 21), 'CS-110': ('1bcca05614da3771', 5, 2, 3), 'CS-111': ('0bf173cf66e3bc57', 5, 2, 3),
    'CS-112': ('e28c8aa8afa5d88a', 5, 3, 3), 'CS-113': ('ea402d5256b9fc58', 5, 3, 3), 'CS-114': ('605b9d142b593fe8', 5, 2, 3),
    'CS-115': ('bb0d0af628bd9b14', 5, 2, 3), 'CS-116': ('01d6f5f8f0381316', 5, 2, 3), 'CS-117': ('9b82843e6f08f006', 0, 2, 2),
    'CS-118': ('220fd4dedeffa7f1', 7, 4, 5), 'CS-119': ('ed1dd3a4f8c02da1', 7, 4, 5), 'CS-120': ('ddd6f1a5f18c0114', 5, 2, 3),
}
# <<< _CSC_ARMS 釘值
_CSC_ARMS_TOTAL = 543


def _csc_sample():
    return _csb_paths()[1] / "samples" / "choice-batch3.cs"


def t_cs_choice_b3_rows_wellformed():
    """[CSharp選擇點第三批 S1] C# 型錄第三批的列:檔頭列數等於表裡列數(114);表裡與規則包 CS-76 起的列號恰好是 CS-76 到 CS-120 連號 45 個(沒有空號、
    沒有多出的);規則檔照類別(API→api.yml、AOR→aor.yml、UOI→uoi.yml),只有 CS-81 是 UOI、CS-82 與 CS-83 是 AOR、其餘 API;45 列「為什麼行為不同」
    以「問」開頭、出處有網址而且指到驗證筆記(不寫工作樹名);第三批的說明照第二批切三段(「第三批(`CS-76` 起」開頭、帶計劃連結與「試過、沒收」的起頭段,
    含「既有列優先」的分工段,已知限制與處置段),都排在撤號行之前;已知限制段講到編不過的每一筆都擋推送、CS0121、CS8602、事件接線認不出來的形狀、
    迴圈游標與 `#if`;檔頭的批次照時間序;撤號行仍是第二批那一行(第三批不新增撤號);CS-82、CS-83 的規則欄寫明實際換出來是 `-=`、`+=`,
    CS-82 另寫明型別前提只擋得到字串字面值;CS-117 的列文寫了 CS8629 與「每一行都要放行一次」;CS-81 的規則欄寫明迴圈條件整類不收、記錄等級守衛只認
    `LogLevel.` 引數、功能旗標照收、主機環境檢查不分接收者,CS-108、CS-109 寫明存在性檢查不收;CS-82、CS-83 的「為什麼行為不同」只講業務問題;
    已知限制段另外講到逾時記成什麼與上限、認不出來的記錄器屬性、存在性檢查認不出來的寫法、頂層敘述。判準來源:計劃預期值表 S1 各列與條款 S1。
    翻紅釘:拿掉 CS-100 那一列 → 列號集合那條紅;某列「為什麼」不以問開頭 → 問開頭那條紅;分工段拿掉「既有列優先」→ 起頭段與分工段那條紅;
    已知限制段改名或拿掉「CS8602」→ 三段、已知限制那兩條紅;出處改回工作樹名 → 出處那條紅。"""
    m, t = _cse_tables()
    mod, why = m._kt_pack_check()
    assert mod is not None, why
    cat, pack, _b2 = _csb_paths()
    text = cat.read_text(encoding="utf-8")
    rows = {r["id"]: r for r in t["choice"]}
    hm = _re_mod.search(r"選擇點表:(\d+) 列", text)
    check("S1 檔頭寫 114 列、表裡 114 列", bool(hm) and hm.group(1) == "114" and len(t["choice"]) == 114, f"{hm and hm.group(1)} {len(t['choice'])}")
    new = sorted((i for i in rows if _csb_num(i) >= 76), key=_csb_num)
    check("S1 表裡 CS-76 起的列恰好是 CS-76 到 CS-120 連號 45 個", new == list(_CSC_NEW) and len(new) == 45, str(new))
    ids = mod.choice_rule_ids(pack / "rules-choice") or {}
    rnew = sorted((i for i in ids if i.startswith("CS-") and _csb_num(i) >= 76), key=_csb_num)
    check("S1 規則包 CS-76 起的規則 id 恰好是同一組 45 個(沒有多出的列號、沒有空號)", rnew == list(_CSC_NEW), str(rnew))
    if new != list(_CSC_NEW):
        return
    check("S1 規則檔照類別:API→api.yml、AOR→aor.yml、UOI→uoi.yml(型錄「ast-grep 規則」欄與規則包同一支)",
          all(rows[i]["rule_file"] == _CSC_FILES.get(rows[i]["category"]) == ids.get(i) for i in new),
          str([(i, rows[i]["category"], rows[i]["rule_file"], ids.get(i)) for i in new if rows[i]["rule_file"] != _CSC_FILES.get(rows[i]["category"])]))
    non_api = {i: (rows[i]["category"], rows[i]["anchor"]) for i in new if rows[i]["category"] != "API"}
    check("S1 只有 CS-81 是 UOI(運算元起始)、CS-82 與 CS-83 是 AOR(運算子),其餘 42 列是 API", non_api == _CSC_NON_API, str(non_api))
    bad_why = [i for i in new if not rows[i]["why"].startswith("問")]
    check("S1 45 列的「為什麼行為不同」都以「問」開頭", not bad_why, str(bad_why))
    bad_src = [i for i in new if "http" not in rows[i]["source"]]
    check("S1 45 列的出處都有網址", not bad_src, str(bad_src))
    i0 = text.find("\n## 選擇點表")
    intro = text[i0:text.find("\n| 列號 |", i0)] if i0 >= 0 else ""
    para = next((ln for ln in intro.split("\n") if ln.startswith("第三批(`CS-76` 起")), "")
    check("S1 說明段有「第三批(`CS-76` 起」開頭的一段,帶計劃連結", bool(para) and "[[Projects/CSharp選擇點第三批_計劃]]" in para, para[:120])
    heads = [ln for ln in intro.split("\n") if ln.startswith("第三批")]
    check("S1 第三批的說明照第二批切三段(起頭段、跟既有列的分工、已知限制),都排在撤號行之前",
          len(heads) == 3 and heads[1].startswith("第三批跟既有列的分工") and heads[2].startswith("第三批已知限制與處置")
          and intro.find(heads[2]) < intro.find("已撤列號"), str([h[:20] for h in heads]))
    check("S1 起頭段寫了「試過、沒收」、分工那一段寫了「既有列優先」", "試過、沒收" in para and len(heads) > 1 and "既有列優先" in heads[1], para[:120])
    limits = intro[intro.find("第三批已知限制與處置"):intro.find("已撤列號")] if len(heads) == 3 else ""
    check("S1 已知限制那一段講到:編不過的每一筆都擋推送要人放行、CS0121、CS8602、事件接線認不出來的形狀、迴圈游標、`#if`",
          all(w in limits for w in ("都會擋推送", "CS0121", "CS8602", "事件接線認不出來", "迴圈游標", "`#if`")), limits[:200])
    check("S1 已知限制那一段另外講到:迴圈壞法跑到逾時記成什麼、認不出來的記錄器屬性、存在性檢查認不出來的寫法、頂層敘述的區域函式",
          all(w in limits for w in ("跑超過時限", "至少 20 秒", "IsDebugEnabled", "存在性檢查", "頂層敘述")), limits[:200])
    head3 = text.split("\n")[2] if text.count("\n") > 2 else ""
    check("S1 檔頭的批次照時間序(第一批、第二批、第三批)", 0 <= head3.find("第一批") < head3.find("第二批") < head3.find("第三批"), head3[:160])
    src_bad = [i for i in new if "Verification/2026-12-08_CSharp選擇點第三批_開工前硬門" not in rows[i]["source"]]
    check("S1 45 列的出處都指到驗證筆記(不寫工作樹名)", not src_bad and "choice-b2" not in text, str(src_bad))
    retired = [ln for ln in text.split("\n") if "已撤列號" in ln]
    check("S1 撤號行仍恰好一行、就是第二批那六個號(第三批是連號,不新增撤號)", retired == ["已撤列號:CS-49、CS-57、CS-66、CS-69、CS-70、CS-71"], str(retired))
    lines = {i: next((ln for ln in text.split("\n") if ln.startswith(f"| {i} |")), "") for i in ("CS-81", "CS-82", "CS-83", "CS-108", "CS-109", "CS-117")}
    check("S1 CS-81 的規則欄寫明:迴圈條件整類不收、記錄等級守衛只認引數是 `LogLevel.` 成員的、功能旗標照收、主機環境檢查不分接收者",
          all(w in lines["CS-81"] for w in ("迴圈條件整類不收", "`LogLevel.`", "功能旗標", "不分接收者")), lines["CS-81"][:200])
    check("S1 CS-108、CS-109 的規則欄寫明存在性檢查不收", "存在性檢查不收" in lines["CS-108"] and "存在性檢查不收" in lines["CS-109"], "")
    check("S1 CS-82、CS-83 的「為什麼行為不同」只講業務問題(引擎怎麼換寫在規則欄;這一欄會原樣印給只看得到這一列的人,不能寫「同 CS-82」)",
          all("候選" not in rows[i]["why"] and "CS-" not in rows[i]["why"] and "引擎" not in rows[i]["why"] for i in ("CS-82", "CS-83")),
          str([rows[i]["why"] for i in ("CS-82", "CS-83")]))
    check("S1 CS-82、CS-83 的規則欄寫明實際換出來是 `$A -= $B`、`$A += $B`", "實際換出來是 `$A -= $B`" in lines["CS-82"] and "實際換出來是 `$A += $B`" in lines["CS-83"], "")
    check("S1 CS-117 的列文寫了可空警告當錯誤時編不過(CS8629)、這種專案每一行都要放行一次", "CS8629" in lines["CS-117"] and "每一行都要放行一次" in lines["CS-117"], "")
    check("S1 CS-82 的規則欄寫明型別前提只擋得到字面值(字串變數照挑、CS0019)", "只擋得到字串字面值" in lines["CS-82"] and "CS0019" in lines["CS-82"], "")


def t_cs_choice_b3_samples():
    """[CSharp選擇點第三批 S2] 第三批樣本 choice-batch3.cs:45 列每列至少一個 HIT、至少一個 MISS 標記;預期值表「不該挑」各行都在而且標了 MISS、
    「該挑」各行(收窄沒有關過頭的對照:數值累加、認不出來的兩種事件形狀、Math 的 Truncate、原始碼產生器的全域設定…)都在而且標了 HIT;
    真的語法樹工具掃整包:每個標記對得上,自檢 114 列、問題 0 個(命令列離開碼 0);把 CS-82 一個命中標記改成不中 → 自檢回報 CS-82 的問題。
    判準來源:計劃預期值表 S2 各列。翻紅釘:樣本少一行 MISS → 那一列的「不該挑」紅;規則漏排除(例:CS-82 拿掉「右邊是同一個型別的方法」那一種
    事件接線排除)→ 整包 0 問題那條紅;規則排除過頭(例:CS-92 的排除放寬回所有標註)→ 整包 0 問題那條紅;自檢不核標記 → 改標記那條紅。"""
    m, _t = _cse_tables()
    mod, why = m._kt_pack_check()
    assert mod is not None, why
    cat, pack, _b2 = _csb_paths()
    b3 = _csc_sample()
    check("S2 第三批樣本 configs/ast-grep/csharp-choice/samples/choice-batch3.cs 存在", b3.is_file(), str(b3))
    if not b3.is_file():
        return
    marks = _csb_marks(b3.read_text(encoding="utf-8"))
    hit_rows = {r for _k, _c, kind, rs in marks if kind == "HIT" for r in rs}
    miss_rows = {r for _k, _c, kind, rs in marks if kind == "MISS" for r in rs}
    check("S2 45 列每一列在 choice-batch3.cs 至少有一個 HIT 標記", set(_CSC_NEW) <= hit_rows, str(sorted(set(_CSC_NEW) - hit_rows, key=_csb_num)))
    check("S2 45 列每一列在 choice-batch3.cs 至少有一個 MISS 標記", set(_CSC_NEW) <= miss_rows, str(sorted(set(_CSC_NEW) - miss_rows, key=_csb_num)))
    stray = sorted({r for _k, _c, _kind, rs in marks for r in rs if r not in _CSC_NEW})
    check("S2 choice-batch3.cs 只標第三批的列號", not stray, str(stray))
    for snip, rid in _CSC_S2_MISS:
        check(f"S2 不該挑 {rid}:樣本有 `{snip}` 那一行、標 MISS {rid}",
              any(snip in code and kind == "MISS" and rid in rs for _k, code, kind, rs in marks), "")
    for snip, rid in _CSC_S2_HIT:
        check(f"S2 該挑 {rid}(收窄的對照):樣本有 `{snip}` 那一行、標 HIT {rid}",
              any(code == snip and kind == "HIT" and rid in rs for _k, code, kind, rs in marks), "")
    sg = _ktpack_sg()
    if not sg:
        raise _SrcOnly("沒裝 ast-grep,S2 真掃那一半沒驗到")
    tables, probs = mod.choice_pack_problems(sg, cat, pack, **_csb_kw(m))
    check("S2 真的語法樹工具掃整包樣本:每個標記對得上 → 選擇點表 114 列、問題 0 個", probs == [] and len(tables["choice"]) == 114,
          f"{len(tables['choice'])} {str(probs)[:600]}")
    tmp, c2, p2 = _css_pack_copy()
    try:
        s3 = p2 / "samples" / "choice-batch3.cs"
        txt = s3.read_text(encoding="utf-8")
        assert txt.count("Balance += amount; // HIT CS-82") == 1
        s3.write_text(txt.replace("Balance += amount; // HIT CS-82", "Balance += amount; // MISS CS-82"), encoding="utf-8")
        _tb, pr = mod.choice_pack_problems(sg, c2, p2, **_csb_kw(m))
        check("S2 副本把 `Balance += amount;` 的 HIT 改成 MISS:自檢回報 CS-82 的問題", any(a == "CS-82" for a, _b in pr), str(pr)[:300])
    finally:
        _ck_cleanup(tmp)


def t_cs_choice_b3_no_new_vocab():
    """[CSharp選擇點第三批 S3] 第三批 45 列類別只有 API、AOR、UOI,錨點只有方法名、整個呼叫、運算元起始、運算子,特殊動作只有「(拿掉呼叫)」,
    沒有型別前提以外的新欄位寫法(「需補的 import」都是「(無)」);第二批 22 列的列文與 22 條規則段的 sha256 跟第三批實作時釘下的相同(加第三批沒動到既有列;
    第一批 47 列的釘子在 t_cs_choice_biz_no_new_vocab)。判準來源:計劃預期值表 S3 各列、條款 S3。
    翻紅釘:第三批某列改用「陳述起始」→ 錨點那條紅;改第二批任一列一個字 → 列文釘值那條紅;改第二批規則一個字 → 規則段那條紅。"""
    import hashlib
    _m, t = _cse_tables()
    cat, pack, _b2 = _csb_paths()
    new = [r for r in t["choice"] if _csb_num(r["id"]) >= 76]
    check("S3 CS-76 起有 45 列,類別只有 API、AOR、UOI", len(new) == 45 and {r["category"] for r in new} == {"API", "AOR", "UOI"},
          f"{len(new)} {sorted({r['category'] for r in new})}")
    check("S3 CS-76 起的錨點只有方法名、整個呼叫、運算元起始、運算子",
          len(new) == 45 and {r["anchor"] for r in new} == {"方法名", "整個呼叫", "運算元起始", "運算子"}, str(sorted({r["anchor"] for r in new})))
    sp = sorted({r["special"] for r in new if r.get("special")})
    check("S3 CS-76 起的特殊動作只有拿掉呼叫(沒有刪掉陳述)", sp == ["drop_call"], str(sp))
    text = cat.read_text(encoding="utf-8")
    got_rows = {}
    for ln in text.split("\n"):
        mm = _re_mod.match(r"^\| (CS-(\d+)) \|", ln)
        if mm and 48 <= int(mm.group(2)) <= 75:
            got_rows[mm.group(1)] = hashlib.sha256(ln.encode("utf-8")).hexdigest()[:16]
    diff = sorted((k for k in set(got_rows) | set(_CSC_B2_ROWS) if got_rows.get(k) != _CSC_B2_ROWS.get(k)), key=_csb_num)
    check("S3 第二批 CS-48 到 CS-75 的列文跟第三批實作時釘下的 sha256 相同(22 列)", not diff and len(got_rows) == 22, str(diff))
    segs = {k: v for k, v in _csb_segs(pack).items() if k.startswith("CS-") and 48 <= _csb_num(k) <= 75}
    diff = sorted((k for k in set(segs) | set(_CSC_B2_SEGS) if segs.get(k) != _CSC_B2_SEGS.get(k)), key=_csb_num)
    check("S3 第二批 22 條規則段(規則檔與內容)跟第三批實作時釘下的 sha256 相同", not diff and len(segs) == 22,
          str([(k, segs.get(k), _CSC_B2_SEGS.get(k)) for k in diff])[:500])


def _csc_line_picks(m, t, src, scan):
    """一份 C# 原文每一行挑到的列號 → {行號: 列號}(走 _choice_file_points,同六個入口的挑法;沒有壞法的行不在裡面)。"""
    n = len(src.split("\n"))
    out = {}
    for p in m._choice_file_points(_CS_MAIN, src, list(range(1, n + 1)), scan, t):
        if p.get("mutant"):
            out[p["line"]] = p["mutant"]["row"]
    return out


def _csc_old_only(scan):
    """真掃命中拿掉第三批(CS-76 起)的列 → 只剩既有列的命中(模擬加第三批之前的規則包)。"""
    return {**scan, "choice": [h for h in scan["choice"] if not (h["rule"].startswith("CS-") and _csb_num(h["rule"]) >= 76)]}


def t_cs_choice_b3_existing_rows_first():
    """[CSharp選擇點第三批 S4] 新列不搶既有列原本會挑的行。小樣本:`total += a * b;` 挑 CS-12(不是 CS-82)、`total -= a - b;` 挑 CS-11(不是 CS-83)、
    `if (ok && done) n = 1;` 挑 CS-7、`if (ok) n = n + 1;` 挑 CS-10、`var u = ok ? n + 1 : 2;` 挑 CS-10、`if (a > b) total += a;` 挑 CS-1
    (都不是 CS-81、CS-82);`Math.Round(ts.TotalMinutes / 60, 2, MidpointRounding.AwayFromZero)` 挑 CS-44(不是換了編不過的 CS-78)、
    `s.IndexOf("@") >= 0` 挑 CS-3(不是換了行為不變的 CS-108);對照:`total += a;` 挑 CS-82、`total -= a;` 挑 CS-83、本體在下一行的 `if (ok)` 挑 CS-81(收窄沒有把新列整個關掉)。
    整包樣本(samples/ 每一支 .cs)逐行比:只用既有列挑得到壞法的行,加了第三批之後挑到的還是同一列——例外只有兩種:新的 API 列排在較低等級的既有列之前
    (等級表:兄弟寫法先,引擎既有的挑法),以及同一行有新舊兩個 API 列、新列的錨點在左邊(同類別挑最左邊;已知行為,樣本 choice-batch3.cs 的六行逐行釘住
    新舊各挑哪一列,多一行少一行都紅);跟既有運算子列同一級的 CS-81、CS-82、CS-83 一行都不准搶。判準來源:計劃預期值表 S4 各列、條款 S4。
    翻紅釘:CS-82 的規則拿掉「指派裡有二元或前綴運算式的不收」→ `total += a * b;` 那條與整包那條紅;CS-81 加回 &&、|| 運算元 → `if (ok && done)` 那條紅;
    樣本多一行 `var z = ids.Except(done).Single();` → 六行已知行為那條紅。"""
    m, t = _cse_tables()
    if not _ktpack_sg():
        raise _SrcOnly("沒驗到:本機沒裝 ast-grep,S4 略過")
    body = ("        var total = 0; var n = 0; var ok = a > 0; var done = b > 0;\n"   # 7
            "        total += a * b;\n"            # 8
            "        total -= a - b;\n"            # 9
            "        if (ok && done) n = 1;\n"     # 10
            "        if (ok) n = n + 1;\n"         # 11
            "        var u = ok ? n + 1 : 2;\n"    # 12
            "        if (a > b) total += a;\n"     # 13
            "        total += a;\n"                # 14
            "        total -= a;\n"                # 15
            "        if (ok)\n"                    # 16
            "        {\n"
            "            n = n * 2;\n"
            "        }\n"
            "        var r = Math.Round(ts.TotalMinutes / 60, 2, MidpointRounding.AwayFromZero);\n"   # 20
            "        var has = s.IndexOf(\"@\") >= 0;\n"                                             # 21
            "        return total > n + u;\n")
    src = _cs_wrap(body)
    scan = _cse_real_scan(m, src)
    full, old = _csc_line_picks(m, t, src, scan), _csc_line_picks(m, t, src, _csc_old_only(scan))
    want = {8: "CS-12", 9: "CS-11", 10: "CS-7", 11: "CS-10", 12: "CS-10", 13: "CS-1", 20: "CS-44", 21: "CS-3"}
    for ln, rid in want.items():
        check(f"S4 第 {ln} 行 `{src.split(chr(10))[ln - 1].strip()}`:只用既有列挑 {rid},加了第三批還是挑 {rid}",
              old.get(ln) == rid and full.get(ln) == rid, f"old={old.get(ln)} full={full.get(ln)}")
    check("S4 對照:`total += a;` 挑 CS-82、`total -= a;` 挑 CS-83、本體在下一行的 `if (ok)` 挑 CS-81(只用既有列時這三行沒有壞法)",
          (full.get(14), full.get(15), full.get(16)) == ("CS-82", "CS-83", "CS-81") and not {14, 15, 16} & set(old), f"{full} {old}")
    tier = (m._kt_pack_check()[0]).CHOICE_TIERS
    cat_of = {r["id"]: r["category"] for r in t["choice"]}
    files = sorted((_csb_paths()[1] / "samples").glob("*.cs"))
    stolen, same_tier, api_api, lower, seen = [], [], [], 0, 0
    for f in files:
        s = f.read_text(encoding="utf-8")
        code = s.split("\n")
        sc = m._choice_scan(Path(_REPO_ROOT_FOR_CS), {"a.cs": s}, 120, lang="csharp")[0]["a.cs"]
        fu, ol = _csc_line_picks(m, t, s, sc), _csc_line_picks(m, t, s, _csc_old_only(sc))
        for ln, rid in ol.items():
            seen += 1
            got = fu.get(ln)
            if got == rid:
                continue
            if got in _CSC_SAME_TIER or got is None or _csb_num(got) < 76:
                same_tier.append((f.name, ln, rid, got))
            elif cat_of[got] == "API" and tier[cat_of[rid]] > tier["API"]:
                lower += 1
            elif cat_of[got] == "API" and cat_of[rid] == "API":
                api_api.append((f.name, code[ln - 1].split("//")[0].strip(), rid, got))
            else:
                stolen.append((f.name, ln, rid, got))
    check("S4 整包樣本有夠多行可比(只用既有列挑得到壞法的行超過 100 行、樣本至少 5 支)", seen > 100 and len(files) >= 5, f"{seen} {len(files)}")
    check("S4 整包樣本:CS-81、CS-82、CS-83 沒有搶走任何一行既有列原本挑的(也沒有行因為加了第三批而沒壞法或換成別的既有列)", not same_tier, str(same_tier)[:400])
    check("S4 整包樣本:新的 API 列排在較低等級的既有列之前的行有出現(等級表的既有挑法,這一種不算搶)", lower > 0, str(lower))
    check("S4 整包樣本:新的 API 列換掉既有 API 列的行,恰好是 choice-batch3.cs 那六行已知行為(同類別挑錨點最左邊;逐行釘新舊各挑哪一列)",
          sorted(api_api) == sorted(("choice-batch3.cs",) + x for x in _CSC_API_OVER_API), str(sorted(api_api))[:600])
    check("S4 整包樣本:除了上面兩種,沒有別種換列", not stolen, str(stolen)[:400])


def t_cs_choice_b3_candidates():
    """[CSharp選擇點第三批 S9] 第三批 45 列逐列釘:型錄「候選壞法」欄與特殊動作等於釘值;每一列在樣本 choice-batch3.cs 挑一個標 HIT 的行,真掃之後用引擎
    實際套用、取那一列的全部候選,換出來的那一行文字等於釘值(候選有兩個的列兩行都要對)。釘值照型錄「為什麼行為不同」講的兄弟寫法手寫:CS-82、CS-83 的候選欄
    寫 `$A - $B`、`$A + $B`,實際要換出 `-=`、`+=`。判準來源:計劃預期值表 S9、條款 S9。
    翻紅釘:型錄 CS-97 的候選 `First` 改成 `Single` → 那一列的候選欄與換出來的那一行兩條紅;CS-82 的候選改成 `$A * $B` → 換出 `*=`,兩條紅;
    CS-104 拿掉「(拿掉呼叫)」→ 特殊動作那條紅。"""
    m, t = _cse_tables()
    rows = {r["id"]: r for r in t["choice"]}
    check("S9 釘值涵蓋第三批 45 列(一列不多一列不少)", sorted(_CSC_CANDS, key=_csb_num) == list(_CSC_NEW), str(sorted(set(_CSC_NEW) ^ set(_CSC_CANDS))))
    for rid in _CSC_NEW:
        cands, special, _code, _want = _CSC_CANDS[rid]
        r = rows.get(rid) or {}
        check(f"S9 {rid} 型錄的候選壞法欄是 {list(cands)}、特殊動作是 {special}",
              tuple(r.get("candidates") or ()) == cands and r.get("special") == special, f"{r.get('candidates')} {r.get('special')}")
    src = _csc_sample().read_text(encoding="utf-8")
    marks = _csb_marks(src)
    scan = _cse_real_scan(m, src)
    if scan is None:
        raise _SrcOnly("沒裝 ast-grep,S9 引擎實際套用那一半沒驗到")
    for rid in _CSC_NEW:
        _cands, _special, code, want = _CSC_CANDS[rid]
        lns = [k for k, c, kind, rs in marks if c == code and kind == "HIT" and rid in rs]
        check(f"S9 {rid} 樣本有恰好一行 `{code}` 標 HIT {rid}", len(lns) == 1, str(lns))
        if len(lns) != 1:
            continue
        got = [(r, new.split("//")[0].strip()) for r, _tpl, new, _f in _cse_cands(m, t, src, scan["choice"], lns[0], errors=scan["error"])]
        check(f"S9 {rid} `{code}`:引擎用這一列換出來的那一行恰好是釘值(共 {len(want)} 行;同一行別的列的候選不算)",
              sorted(n for r, n in got if r == rid) == sorted(want), str([x for x in got if x[0] == rid])[:300])


def t_cs_choice_b3_exclusion_arms():
    """[CSharp選擇點第三批 S11] 第三批 45 條規則的排除條件逐臂有樣本:釘值表 _CSC_ARMS 涵蓋恰好 45 列;每條規則的規則段(註解不算)跟逐臂改壞那一次釘下的
    sha256 相同;樣本 choice-batch3.cs 裡每一列標 HIT、標 MISS 的行數等於釘值;有排除臂的列兩種標記都至少一行;臂數合計等於釘值。
    這支守的是「規則與樣本從逐臂改壞那一次之後沒有被單獨動過」——真正讓改壞翻紅的是 S2 的整包自檢(每個標記對得上)。
    判準來源:計劃預期值表 S11、條款 S11;臂表與逐臂結果在審查卷證(設計審 evidence/r2-fold/、代碼審 evidence/r1-fold/)。
    翻紅釘:規則加一個沒樣本的排除條件 → 規則段那條紅;樣本拿掉任一行標記 → 標記數那條紅;釘值表少一列 → 涵蓋那條紅。"""
    cat, pack, _b2 = _csb_paths()
    check("S11 排除臂釘值涵蓋第三批 45 列(一列不多一列不少)", sorted(_CSC_ARMS, key=_csb_num) == list(_CSC_NEW), str(sorted(set(_CSC_NEW) ^ set(_CSC_ARMS))))
    segs = _csb_segs(pack)
    marks = _csb_marks(_csc_sample().read_text(encoding="utf-8"))
    for rid in _CSC_NEW:
        seg, arms, hit, miss = _CSC_ARMS.get(rid, ("", -1, -1, -1))
        check(f"S11 {rid} 的規則段跟逐臂改壞那一次相同(動了規則就要重做列舉與逐臂改壞)", (segs.get(rid) or ("", ""))[1] == seg, str(segs.get(rid)))
        got = (sum(1 for _k, _c, kind, rs in marks if kind == "HIT" and rid in rs), sum(1 for _k, _c, kind, rs in marks if kind == "MISS" and rid in rs))
        check(f"S11 {rid} 樣本標 HIT {hit} 行、標 MISS {miss} 行(少一行就有排除臂沒人釘)", got == (hit, miss), str(got))
        check(f"S11 {rid} 有 {arms} 個排除臂:有排除臂的列 HIT、MISS 標記各至少一行", arms == 0 or (got[0] >= 1 and got[1] >= 1), str(got))
    check("S11 排除臂合計等於釘值(逐臂改壞那一次的臂數)", sum(v[1] for v in _CSC_ARMS.values()) == _CSC_ARMS_TOTAL, str(sum(v[1] for v in _CSC_ARMS.values())))


def _csc_sg_cost(sg, cfg, flt, target):
    """用真的語法樹工具掃 target、只跑 id 符合 flt 的規則 → (兩次裡較短的 CPU 秒數, 輸出位元組數);輸出寫檔不進記憶體。"""
    best, size = None, 0
    for _ in range(2):
        with tempfile.TemporaryFile() as out:
            t0 = _cpu_now()
            subprocess.run([sg, "scan", "--config", str(cfg), "--filter", flt, "--json=stream", str(target)], stdout=out, stderr=subprocess.DEVNULL,
                           check=False, timeout=600)
            el = _cpu_now() - t0
            size = out.tell()
        best = el if best is None or el < best else best
    return best, size


def t_cs_choice_b3_deep_nesting_scan():
    """[CSharp選擇點第三批 S10] CS-81 在深層巢狀的大檔掃得完、輸出不爆:自造兩支檔(1000 節的方法鏈;2000 條的 else-if 鏈),只跑 CS-81,
    跟「下限規則」(同三種節點各問一次父節點——這種規則做得到的最低成本)比:時間不超過下限的 2 倍加 0.3 秒,else-if 那支的輸出小於 10MB。
    比倍數不比絕對秒數:機器忙的時候兩邊一起慢。判準來源:計劃預期值表 S10、條款 S10(門檻的來歷在計劃〈效能〉:修好的寫法約等於下限,
    三種原寫法各是下限的 4 倍以上或輸出上百 MB)。
    翻紅釘:CS-81 的 `not: {not: {inside…}}` 改回直接 `inside` → 輸出那條紅(命中帶整條鏈的原文);「子樹裡沒有二元或前綴運算式」排回最前面 →
    方法鏈那條紅;if 的排除改回掃整個陳述 → else-if 那條紅。"""
    sg = _ktpack_sg()
    if not sg:
        raise _SrcOnly("沒裝 ast-grep,S10 沒驗到")
    _cat, pack, _b2 = _csb_paths()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-csc-"))
    try:
        (tmp / "floor" / "r").mkdir(parents=True)
        (tmp / "floor" / "sgconfig.yml").write_text("ruleDirs:\n  - r\n", encoding="utf-8")
        (tmp / "floor" / "r" / "floor.yml").write_text(_CSC_FLOOR_RULE, encoding="utf-8")
        chain = "        var r = xs" + "".join(f"\n            .Where(x{i} => x{i}.Ok).Select(y{i} => y{i})" for i in range(1000)) + ";\n"
        elseif = "        if (a0) { n = 0; }\n" + "".join(f"        else if (a{i}) {{ n = {i}; }}\n" for i in range(1, 2000))
        res = {}
        for name, body in (("chain", chain), ("elseif", elseif)):
            (tmp / name).mkdir()
            (tmp / name / "a.cs").write_text("class C {\n    void M() {\n" + body + "    }\n}\n", encoding="utf-8")
            res[name] = (_csc_sg_cost(sg, pack / "sgconfig.yml", "^CS-81$", tmp / name), _csc_sg_cost(sg, tmp / "floor" / "sgconfig.yml", "^FLOOR$", tmp / name))
        (ct, _cn), (cf, _cfn) = res["chain"]
        (et, en), (ef, efn) = res["elseif"]
        check("S10 對照有效:下限規則在 else-if 那支有命中(規則真的載入、真的在問父節點;方法鏈那支沒有 if,本來就 0 命中)", efn > 0, str(efn))
        check("S10 else-if 鏈 2000 條:CS-81 的條件都有命中(輸出不是空的)、輸出小於 10MB(命中不帶外層整條鏈的原文)", 0 < en < 10_000_000, str(en))
        check("S10 方法鏈 1000 節:CS-81 的時間不超過下限規則的 2 倍加 0.3 秒", ct <= 2 * cf + 0.3, f"CS-81 {ct:.2f} 秒、下限 {cf:.2f} 秒")
        check("S10 else-if 鏈 2000 條:CS-81 的時間不超過下限規則的 2 倍加 0.3 秒", et <= 2 * ef + 0.3, f"CS-81 {et:.2f} 秒、下限 {ef:.2f} 秒")
    finally:
        _ck_cleanup(tmp)


def t_cs_choice_b3_docs_synced():
    """[CSharp選擇點第三批 S5] 文件跟型錄同步:README 與英文版 README.en.md 的 C# 那一段都寫了三批的列數(47、22、45,共 114);
    skills/csharp-idioms/SKILL.md 不必改;choice-batch3.cs 有守檔節點(Systems/csharp規則包 的 about_code 列了它)。判準來源:計劃條款 S5。
    翻紅釘:README 留著「共 69 列」→ README 那條紅;英文版留著「69 in total」→ 英文版那條紅;守檔節點沒列樣本檔 → 守檔那條紅。"""
    root = Path(_REPO_ROOT_FOR_CS)
    readme = (root / "README.md").read_text(encoding="utf-8")
    # 2026-12-21 中文 README 改寫成精簡版(Enzo 裁:細節搬出 README),不再逐批列 C# 寫法表的列數;
    # 這裡只守「沒有留著舊數字」,中文 README 哪天又寫了「C# 第一版」那一段,那一段就要寫齊三批列數
    para = next((ln for ln in readme.split("\n") if "C# 第一版" in ln), "")
    check("S5 README 沒有留著「共 69 列」;有寫 C# 第一版那一段時,寫齊第一批 47 列、第二批 22 列、第三批 45 列、共 114 列",
          "共 69 列" not in readme and (not para or all(w in para for w in ("第一批 47 列", "第二批 22 列", "第三批 45 列", "共 114 列"))), para[:160])
    readme_en = (root / "README.en.md").read_text(encoding="utf-8")
    para_en = next((ln for ln in readme_en.split("\n") if "C# first version" in ln), "")
    check("S5 英文版 README 的 C# 那一段寫了三批的列數(47、22、45,共 114),沒有留著「69 in total」",
          all(w in para_en for w in ("47 rows in the first batch", "22 in the second", "45 in the third", "114 in total")) and "69 in total" not in readme_en,
          para_en[:200])
    note = (root / "docs" / "lumos-toolchain-knowledge" / "Systems" / "csharp規則包.md").read_text(encoding="utf-8")
    head = note.split("\n---\n", 1)[0]
    check("S5 Systems/csharp規則包 的 about_code 列了 configs/ast-grep/csharp-choice/samples/choice-batch3.cs",
          "configs/ast-grep/csharp-choice/samples/choice-batch3.cs" in head, "")


def t_cs_skill_points_to_catalog():
    """[CSharp型錄與業務選擇點 S13] skills/csharp-idioms/SKILL.md 開頭(第一個 ## 之前)有指路句「先看型錄裡的〈情境決策表〉一節」,指到〈選擇點表〉的 CS-48 起
    與〈情境決策表〉D-1 到 D-16、寫明只給審查參考、不接閘;〈審查鏡頭〉一節跟實作第一步釘下的相同;choice-batch2.cs 有守檔節點(Systems/csharp規則包 的
    about_code 列了它)。判準來源:計劃預期值表 S13 兩列、條款 S13。翻紅釘:指路句漏「不接閘」→ 指路那條紅;改審查鏡頭一個字 → 釘值那條紅;about_code 漏列 → 守檔那條紅。"""
    import hashlib
    cat, _pack, _b2 = _csb_paths()
    skill = (cat.parent / "SKILL.md").read_text(encoding="utf-8")
    body = skill.split("\n---\n", 1)[-1]
    head = body[:body.find("\n## ")]
    check("S13 SKILL.md 開頭有指路句「先看型錄裡的〈情境決策表〉一節」", "先看型錄裡的〈情境決策表〉一節" in head, head[:300])
    check("S13 指路句指到〈選擇點表〉的 CS-48 起與〈情境決策表〉D-1 到 D-16", all(w in head for w in ("CS-48", "D-1", "D-16", "〈選擇點表〉")), "")
    check("S13 指路句寫明情境決策表只給審查參考、不接閘", "審查" in head and "不接閘" in head, "")
    i = skill.find("## 審查鏡頭")
    lens = skill[i:skill.find("\n## ", i + 1)] if i >= 0 else ""
    check("S13 〈審查鏡頭〉一節跟實作第一步釘下的相同(原句不改、不加 D- 引用格式)", hashlib.sha256(lens.encode("utf-8")).hexdigest()[:16] == _CSB_LENS_PIN, lens[:200])
    node = (Path(_REPO_ROOT_FOR_CS) / "docs" / "lumos-toolchain-knowledge" / "Systems" / "csharp規則包.md").read_text(encoding="utf-8")
    fm = node.split("\n---", 1)[0] if node.startswith("---") else ""
    ac = _re_mod.search(r"(?ms)^about_code:\n((?:  - .*\n)+)", fm + "\n")
    check("S13 choice-batch2.cs 有守檔節點:Systems/csharp規則包 的 about_code 列了 configs/ast-grep/csharp-choice/samples/choice-batch2.cs",
          bool(ac) and "  - configs/ast-grep/csharp-choice/samples/choice-batch2.cs\n" in ac.group(1), "")


# ── C# 選擇點回指第二段:選擇點的 C# 跑法(Projects/CSharp選擇點回指_計劃 範圍 3 的開關、環境變數、判的順序、讀結果檔歸因、開跑前檢查;
#    範圍 6 的暖身、逾時改算、期限、編不過)──
# 判準來源:計劃〈預期值表〉S5(真的跑壞法那一格)、S6、S11、S12、S15、S17 各列(輸入照抄、預期照抄)。測試指令是假的(_CSR_RUNNER:照行為檔
# 回離開碼、印輸出、往 VSTestResultsDirectory 寫結果檔,另把每次被叫時的環境記下來);讀檔與歸因另拿真實的結果檔語料(_CS_TRX_REAL)對一次。
_CSR_KEYS = ("MSBUILDDISABLENODEREUSE", "DOTNET_CLI_USE_MSBUILD_SERVER", "UseSharedCompilation", "VSTestLogger", "VSTestResultsDirectory", "DOTNET_GCHeapHardLimit")
_CSR_FIXED = {"MSBUILDDISABLENODEREUSE": "1", "DOTNET_CLI_USE_MSBUILD_SERVER": "0", "UseSharedCompilation": "false", "VSTestLogger": "trx",
              "DOTNET_GCHeapHardLimit": "100000000"}
_CSR_NO_RESULT_PARTS = ("沒有讀到任何測試結果", "篩選對不到", "--logger", "--results-directory", "Microsoft.Testing.Platform", "測試主機當掉")
_CSR_RUNNER = r'''import html, json, os, re, sys, time
m = sys.argv[1] if len(sys.argv) > 1 else ""
top = os.getcwd()
while not os.path.exists(os.path.join(top, "tests", "beh.json")):
    top = os.path.dirname(top)
src = open(os.path.join(top, "src/App/Vm.cs"), encoding="utf-8").read()
beh = json.load(open(os.environ.get("CSR_BEH") or os.path.join(top, "tests", "beh.json"), encoding="utf-8")).get(m, {})
state, n = os.environ.get("CSR_STATE"), 0
# 假 dotnet 交進來的 CSR_NB(不是經假 dotnet 叫的時候沒有):False=照常建置,把當下的原始檔存成「上一次建置的版本」;
# True=帶了 --no-build,只看存下來的那一份、不讀當下的原始檔(沒存過就當空的)。要環境變數 CSR_BUILD_STATE=1 才記建置狀態:
# 沒設時帶不帶 --no-build 都照舊讀當下的原始檔(既有測試拿使用者自己寫 --no-build 的指令跑一般的殺傷力驗證,釘著那個行為)
nb = globals().get("CSR_NB") if os.environ.get("CSR_BUILD_STATE") == "1" else None
if state and nb is not None:
    built = os.path.join(state, "built-src")
    if nb:
        src = open(built, encoding="utf-8").read() if os.path.exists(built) else ""
    else:
        open(built, "w", encoding="utf-8").write(src)
muts = [int(x) for x in re.findall(r"a(\d+) >= b\1", src)]


def nth(tag):
    cf = os.path.join(state, tag + "-" + re.sub(r"\W", "_", m))
    k = int(open(cf).read()) if os.path.exists(cf) else 0
    open(cf, "w").write(str(k + 1))
    return k


if state and not muts:
    cf = os.path.join(state, "b-" + re.sub(r"\W", "_", m))
    n = int(open(cf).read()) if os.path.exists(cf) else 0
    open(cf, "w").write(str(n + 1))
if muts:
    ent = (beh.get("mut") or {}).get(str(muts[0]), {})
    if isinstance(ent, list):   # 清單:這支測試配這個壞法的第幾次(超過就用最後一筆)
        ent = ent[min(nth("m%d" % muts[0]), len(ent) - 1)] if state else ent[0]
else:
    b = beh.get("base") or {}
    ent = b[min(n, len(b) - 1)] if isinstance(b, list) else b
if nb and isinstance(beh.get("nb"), list) and state:   # 帶 --no-build 的第幾次另外蓋上去的設定(超過就用最後一筆)
    ent = {**ent, **beh["nb"][min(nth("nb"), len(beh["nb"]) - 1)]}
rdir = os.environ.get("VSTestResultsDirectory")
log = os.environ.get("CK_RUNLOG")
if log:
    keys = ("MSBUILDDISABLENODEREUSE", "DOTNET_CLI_USE_MSBUILD_SERVER", "UseSharedCompilation", "VSTestLogger", "VSTestResultsDirectory", "DOTNET_GCHeapHardLimit")
    with open(log, "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"m": m, "mut": muts, "env": {k: os.environ.get(k) for k in keys}, "dir": bool(rdir and os.path.isdir(rdir)),
                             "cwd": os.getcwd()}, ensure_ascii=False) + "\n")
time.sleep(ent.get("sleep", 0))


def trx(rows):
    q = lambda s: html.escape(s, quote=True)
    res = "".join(f'<UnitTestResult testId="t{i}" testName="顯示名稱 {i}" outcome="{q(o)}" />' for i, (_c, _n, o) in enumerate(rows))
    defs = "".join(f'<UnitTest name="顯示名稱 {i}" id="t{i}"><Execution id="e{i}" /><TestMethod className="{q(c)}" name="{q(n)}" /></UnitTest>'
                   for i, (c, n, _o) in enumerate(rows))
    return ('<?xml version="1.0" encoding="utf-8"?>\n<TestRun xmlns="http://microsoft.com/schemas/VisualStudio/TeamTest/2010"><Results>' + res
            + '</Results><TestDefinitions>' + defs + '</TestDefinitions><ResultSummary outcome="Completed" /></TestRun>')


if rdir and not ent.get("notrx"):
    os.makedirs(rdir, exist_ok=True)
    for i, rows in enumerate(ent.get("trx", [[["Shop.T", m.rsplit(".", 1)[-1], "Passed"]]])):
        with open(os.path.join(rdir, "r%s.trx" % ("[%d]" % i if i else "")), "w", encoding="utf-8") as fh:
            fh.write(rows if isinstance(rows, str) else trx(rows))
if ent.get("big"):
    pad = ("x" * 99 + "\n") * 1500
    print(pad + ent.get("out", "") + "\n" + pad)
else:
    print(ent.get("out", m + " ok"))
sys.exit(ent.get("rc", 0))
'''
# 假的 dotnet(放在 PATH 前面的假工具資料夾):記下每次的參數,從 `FullyQualifiedName~<名>` 取測試名交給假的測試指令
_CSR_DOTNET = ("#!{py}\nimport os, runpy, sys\nlog = os.environ.get('CSR_DOTNET_LOG')\nif log:\n"
               "    with open(log, 'a', encoding='utf-8') as fh:\n        fh.write(' '.join(sys.argv[1:]) + '\\n')\n"
               "args = sys.argv[1:]\n"
               "name = next((a.split('~', 1)[1] for a in args if a.startswith('FullyQualifiedName~')), '')\n"
               # `--filter <純名字>`(沒有 FullyQualifiedName~)也認;帶 --no-build 與否交給假的測試指令(CSR_NB),由它決定看哪一份原始檔
               "if not name and '--filter' in args[:-1] and args[args.index('--filter') + 1].isidentifier():\n"
               "    name = args[args.index('--filter') + 1]\n"
               "top = os.getcwd()\nwhile not os.path.exists(os.path.join(top, 'tests', 'run.py')):\n    top = os.path.dirname(top)\n"
               "sys.argv = [os.path.join(top, 'tests', 'run.py'), name]\n"
               "runpy.run_path(sys.argv[0], init_globals=dict(CSR_NB='--no-build' in args), run_name='__main__')\n")
_CSR_DOTNET_CMD = "dotnet test --filter FullyQualifiedName~{method}"


def _csr_cfg(run_cmd="{python} tests/run.py {method}", **extra):
    return {"test_profile": "csharp-xunit", "test": {"run_cmd": run_cmd, **extra}}


def _csr_repo(n=1, config=None, clauses=_CK_CLAUSES, base=None, dotnet=False):
    """C# 臨時 repo(feat/sit 上 Vm.cs 有 n 行 `var k<i> = a<i> > b<i>;`;假的測試指令照 CSR_BEH 指的行為檔跑)→ (root, 假工具資料夾)。"""
    src, hits = _cs_cmp(n)
    fake = _cs_fake_sg({src: hits})
    if dotnet:
        (fake / "dotnet").write_text(_CSR_DOTNET.format(py=sys.executable), encoding="utf-8")
        (fake / "dotnet").chmod(0o755)
    root = _cs_repo({_CS_MAIN: src}, config=config or _csr_cfg(), clauses=clauses, base={"tests/run.py": _CSR_RUNNER, **(base or {})})
    return root, fake


def _csr_recipes(groups=(1,), tests=("alphaCase",), plat=None, kt=False):
    """臨時配方(每個壞法每支測試一條、group g<編號>):C# 是 `a<i> > b<i>` → `a<i> >= b<i>`;kt=True 是 Kotlin 那支檔的 `===` → `!==`。"""
    out = []
    for g in groups:
        old, new, f = (f"a{g} === b{g}", f"a{g} !== b{g}", _CHOICE_MAIN) if kt else (f"a{g} > b{g}", f"a{g} >= b{g}", _CS_MAIN)
        out += [{"invariant": f"g{g}|{t}", "test": t, "file": f, "old": old, "new": new, "group": f"g{g}", **({"platform": plat} if plat else {})}
                for t in tests]
    return out


class _CsrBox:
    """一次行程內呼叫的現場:行為檔、假測試指令的紀錄、基準次數的計數資料夾、_kill_run 的紀錄(spy)。"""

    def __init__(self, beh=None):
        import json as _j
        self.tmp = Path(tempfile.mkdtemp(prefix="gctl-csr-"))
        (self.tmp / "state").mkdir()
        (self.tmp / "beh.json").write_text(_j.dumps(beh or {}, ensure_ascii=False), encoding="utf-8")
        self.calls = []

    def env(self, **kw):
        return {"CSR_BEH": str(self.tmp / "beh.json"), "CK_RUNLOG": str(self.tmp / "run.log"), "CSR_STATE": str(self.tmp / "state"),
                "CSR_DOTNET_LOG": str(self.tmp / "dotnet.log"), **{k: None for k in _CSR_KEYS}, **kw}

    def log(self):
        import json as _j
        p = self.tmp / "run.log"
        return [_j.loads(ln) for ln in p.read_text(encoding="utf-8").splitlines()] if p.is_file() else []

    def dotnet(self):
        p = self.tmp / "dotnet.log"
        return p.read_text(encoding="utf-8").splitlines() if p.is_file() else []

    def spy(self, m, elapsed=None, timed_out=()):
        """包住真的 _kill_run:記下每次的指令、逾時上限、額外環境變數;elapsed 給一串就依序換掉回報的耗時(不用真的等);
        timed_out 裡的呼叫序號(從 0 起)不真的跑、直接回逾時。"""
        real, seq = m._kill_run, list(elapsed or [])

        def run(cmd, cwd, timeout, *a, **kw):
            i = len(self.calls)
            self.calls.append({"cmd": cmd, "timeout": timeout, "env": dict(kw.get("extra_env") or {}), "kw": sorted(kw)})
            if i in timed_out:
                return (None, "", float(timeout), True)
            rc, tail, el, to = real(cmd, cwd, timeout, *a, **kw)
            return (rc, tail, seq[i] if i < len(seq) else el, to)
        return run

    def close(self):
        _ksp_sh.rmtree(self.tmp, ignore_errors=True)


def _csr_gk(root, fake, box, recipes, choice_run=True, env=None, patch=None, left=None, hooks=True, **kw):
    """行程內直接叫執行核心(cmd_guard_kill 帶臨時配方)→ (rc, 逐條交出的列, stdout, stderr)。choice_run=False 時完全不傳那個參數;
    left 給了就傳期限(現在起算 left 秒);hooks=False 時不傳選擇點的三個選用參數(一般的破壞測試指令的樣子)。"""
    rows = []

    def fn(mm):
        extra = dict(kw)
        if choice_run:
            extra["choice_run"] = True
        if left is not None:
            extra["deadline"] = _time_slow.monotonic() + left
        if hooks:
            extra.update(source="choice-kill", stop_group_on=mm._CHOICE_STOP_ON, on_row=rows.append)
        return mm.cmd_guard_kill(mm.Env(Path(root) / _KSP_V), "Projects/選擇_計劃", recipes_override=recipes, result_out=box.__dict__.setdefault("out", {}), **extra)
    rc, out, err, _f = _cs_run(root, fake, fn, env=box.env(**(env or {})), patch=patch)
    if not hooks:
        rows = list((box.__dict__.get("out") or {}).get("rows") or [])
    return rc, rows, out, err


def _csr_ck(root, fake, box, env=None, patch=None, **kw):
    """行程內跑 choice-kill --diff main..HEAD → (rc, stdout, stderr)。"""
    rc, out, err, _f = _cs_run(root, fake, lambda mm: mm.cmd_choice_kill(mm.Env(Path(root) / _KSP_V), diff="main..HEAD", **kw), env=box.env(**(env or {})),
                               patch=patch)
    return rc, out, err


def _csr_trx_dir(files):
    """把幾份結果檔寫進一個新的臨時資料夾:每份是 [(類別全名, 方法名, 結果)…] 或原始字串 → 資料夾路徑。"""
    import html as _h
    d = Path(tempfile.mkdtemp(prefix="gctl-trx-"))
    for i, rows in enumerate(files):
        if isinstance(rows, (str, bytes)):
            text = rows
        else:
            res = "".join(f'<UnitTestResult testId="t{k}" testName="顯示 {k}" outcome="{o}" />' for k, (_c, _n, o) in enumerate(rows))
            defs = "".join(f'<UnitTest name="顯示 {k}" id="t{k}"><TestMethod className="{_h.escape(c, quote=True)}" name="{_h.escape(n, quote=True)}" /></UnitTest>'
                           for k, (c, n, _o) in enumerate(rows))
            text = ('<?xml version="1.0" encoding="utf-8"?>\n<TestRun xmlns="http://microsoft.com/schemas/VisualStudio/TeamTest/2010"><Results>' + res
                    + "</Results><TestDefinitions>" + defs + "</TestDefinitions></TestRun>")
        (d / f"r{i}.trx").write_bytes(text if isinstance(text, bytes) else text.encode("utf-8"))
    return d


def _csr_judge(m, bound, files, rc=1, out="", base=None):
    """讀結果檔再判一個壞法那一次 → (判定, 說明, 是不是編不過)。base 給了(基準那一次的結果檔)就算出同名用的「方法名 → 跑到的類別」。"""
    d = _csr_trx_dir(files)
    bd = _csr_trx_dir(base) if base is not None else None
    try:
        seen = m._choice_cs_seen(m._choice_trx_read(str(bd))) if bd is not None else {}
        return m._choice_cs_judge(m._CHOICE_LANGS["csharp"], bound, rc, out, m._choice_trx_read(str(d)), seen)
    finally:
        _ksp_sh.rmtree(d, ignore_errors=True)
        if bd is not None:
            _ksp_sh.rmtree(bd, ignore_errors=True)


# ── Swift 改動選擇點(Projects/iOS改動選擇點_計劃 條款 S1 到 S11;輸入與預期照計劃〈預期值表〉)──
# 型錄、規則包、讀表模組都用真的;要掃語法樹的用真的 ast-grep(CI 有裝)。測試指令是假的(_SW_RUNNER,照行為檔回離開碼與輸出)。
_SW_MAIN = "Sources/Shop/Cart.swift"
_SW_CFG = {"test_profile": "swift-xctest", "test": {"run_cmd": "{python} tests/run.py {method}"}}
_SW_TEST_SRC = "import Testing\n\nstruct CartTests {\n    @Test func alphaCase() {}\n    @Test func bravoCase() {}\n}\n"
_SW_RUNNER = r'''import json, os, subprocess, sys, time
m = sys.argv[1]
top = os.getcwd()
while not os.path.exists(os.path.join(top, "tests", "run.py")):
    top = os.path.dirname(top)
src = "".join(open(os.path.join(top, f), encoding="utf-8").read() for f in ("Sources/Shop/Cart.swift", "app/src/main/java/x/Vm.kt") if os.path.exists(os.path.join(top, f)))
beh = json.load(open(os.environ["SW_BEH"], encoding="utf-8")).get(m, {})
ent = beh.get("mut" if (">=" in src or "!==" in src) else "base", {})
dd = os.environ.get("LUMOS_XCT_DERIVED_DATA")
if dd:
    os.makedirs(dd, exist_ok=True)
with open(os.environ["SW_LOG"], "a", encoding="utf-8") as fh:
    fh.write(json.dumps({"m": m, "dd": dd, "cwd": os.getcwd(), "mut": "mut" if ">=" in src else "base"}) + "\n")
if ent.get("child"):
    p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(300)"], start_new_session=True)
    open(ent["child"], "w").write(str(p.pid))
    time.sleep(300)
if ent.get("pad"):
    print(("x" * 99 + "\n") * 1500 + ent["out"] + "\n" + ("x" * 99 + "\n") * 1500)
else:
    print(ent.get("out", m + " ok"))
sys.exit(ent.get("rc", 0))
'''


def _sw_wrap(body):
    """一支 Swift 檔:struct 包住一個方法本體 body(每行已帶縮排);本體第一行是第 5 行。"""
    return f"import Foundation\n\nstruct Cart {{\n    func load() {{\n{body}    }}\n}}\n"


def _sw_tables():
    m = _load_lumos_inproc()
    t, why, _miss = m._choice_lang_tables("swift")
    assert t is not None, why
    return m, t


def _sw_scan(m, src):
    _swpack_need_sg()
    scan, _ver, bad = m._choice_scan(Path(_REPO_ROOT_FOR_CS), {"a.swift": src}, 120, lang="swift")
    assert not bad, bad
    return scan["a.swift"]


def _sw_news(m, t, *lines):
    """每個輸入各放一行(可以含換行),真掃整份 → 每個輸入一格:[(列號, 換完之後那個輸入的整段)…],照挑法順序的全部候選。"""
    at, body = [], []
    for ln in lines:
        at.append(5 + sum(x.count("\n") + 1 for x in body))
        body.append(ln)
    src = _sw_wrap("".join(x + "\n" for x in body))
    scan, out = _sw_scan(m, src), []
    for ln, start in zip(lines, at):
        got = []
        for k in range(start, start + ln.count("\n") + 1):
            for r, _tpl, _new, full in _cse_cands(m, t, src, scan["choice"], k, rel=_SW_MAIN, errors=scan["error"]):
                got.append((r, "\n".join(full.split("\n")[start - 1:start + ln.count("\n")])))
        out.append(got)
    return out


def _sw_bin():
    """放在 PATH 最前面的工具資料夾:真的 ast-grep 的連結。"""
    import shutil as _sh
    sg = _sh.which(str(_swpack_need_sg())) or str(_swpack_need_sg())
    d = Path(tempfile.mkdtemp(prefix="gctl-swbin-"))
    (d / "ast-grep").symlink_to(Path(sg).resolve())
    return d


def _sw_repo(change=None, config=_SW_CFG, **kw):
    base = {"tests/run.py": _SW_RUNNER, "Tests/ShopTests/CartTests.swift": _SW_TEST_SRC, **kw.pop("base", {})}
    return _cs_repo(change or {_SW_MAIN: _sw_wrap("        let k1 = a1 > b1\n")}, config=config, base=base, **{"homes": (_SW_MAIN,), **kw})


_SW_ENV = {"LUMOS_CHOICE_SINCE_SWIFT": "2000-01-01"}


class _SwBox(_CsrBox):
    def env(self, **kw):
        return {"SW_BEH": str(self.tmp / "beh.json"), "SW_LOG": str(self.tmp / "run.log"), "LUMOS_XCT_DERIVED_DATA": None, **_SW_ENV, **kw}


def _sw_recipes(tests=("alphaCase",), kt=False):
    f, old, new = (_CHOICE_MAIN, "a1 === b1", "a1 !== b1") if kt else (_SW_MAIN, "a1 > b1", "a1 >= b1")
    return [{"invariant": f"g1|{t}", "test": t, "file": f, "old": old, "new": new, "group": "g1"} for t in tests]


def t_sw_choice_lang_table():
    """[iOS選擇點 S1] 語言表第三列是 Swift,對到 swift-xctest、Swift 型錄與規則包;Kotlin 與 C# 兩列的既有欄位不變、新欄位都是關的;三列欄位一致。
    翻紅:列的順序或欄位換掉、新欄位在別的語言打開、某一列漏填 → 各自紅。"""
    m, t = _sw_tables()
    L = m._CHOICE_LANGS
    sw = L["swift"]
    check("S1 三列,順序 Kotlin、C#、Swift", list(L) == ["kotlin", "csharp", "swift"], str(list(L)))
    check("S1 副檔名歸語言", (m._choice_lang_of("a/A.swift"), m._choice_lang_of("a/A.kt"), m._choice_lang_of("a/A.cs"), m._choice_lang_of("a/A.m")) == ("swift", "kotlin", "csharp", None), "")
    check("S1 Swift 那一列:平台、顯示名、前綴、副檔名、型錄、規則包、生效日變數",
          (sw["profile"], sw["label"], sw["row_prefix"], sw["arid_prefix"], m._choice_lang_exts("swift"), str(sw["catalog_rel"]), str(sw["pack_cfg"]), sw["since_env"])
          == ("swift-xctest", "Swift", "SW-", "SA-", (".swift",), "skills/swift-idioms/checks-catalog.md", "configs/ast-grep/swift-choice/sgconfig.yml",
              "LUMOS_CHOICE_SINCE_SWIFT"), str(sw))
    check("S1 生效日是日期", _re_mod.fullmatch(r"20\d\d-\d\d-\d\d", sw["since"]) is not None, sw["since"])
    check("S1 真的型錄讀得出來,列號前綴都對", len(t["choice"]) == 33 and len(t["arid"]) == 6 and all(r["id"].startswith("SW-") for r in t["choice"])
          and all(r["id"].startswith("SA-") for r in t["arid"]), str((len(t["choice"]), len(t["arid"]))))
    check("S1 三列的欄位名一致(少填一格,查那一欄的地方會當掉)", set(L["kotlin"]) == set(L["csharp"]) == set(sw), str(set(sw) ^ set(L["kotlin"])))
    check("S1 編輯參數的欄位名也一致", set(L["kotlin"]["edit"]) == set(L["csharp"]["edit"]) == set(sw["edit"]), str(set(sw["edit"]) ^ set(L["kotlin"]["edit"])))
    for k in ("kotlin", "csharp"):
        r, e = L[k], L[k]["edit"]
        check(f"S1 {k}:這次加的欄位都是關的", (r["run_tree"], r["single"], r["skip_name_re"], e["swap_in_place"], e["op_re"], e["null_lit"], e["str_open"], e["loose_re"])
              == (False, "", None, False, None, "null", "", None) and m._kill_lang_kw(r["profile"], ".") == {} and m._choice_lang_run(r["profile"]) is None, str(r))
    check("S1 Swift 的 run_env 是空的,不會被當成 C# 的跑法", sw["run_env"] == {} and m._cs_lang_row("swift-xctest") is None and m._cs_lang_row("csharp-xunit") is L["csharp"], "")
    check("S1 測試骨架:小寫開頭、Swift Testing、本體先紅",
          m._choice_draft_test_name("swift", "Sources/Cart.swift", "Line5", set()) == "cartLine5Boundary"
          and m._choice_draft_skel("swift", "x", ["註"])[:3] == ["@Test", "func x() {", "    // 註"]
          and m._choice_draft_skel("swift", "x", [])[2].strip().startswith('Issue.record("'), str(m._choice_draft_skel("swift", "x", ["註"])))
    check("S1 ★對照★ Kotlin 與 C# 的骨架照舊", m._choice_draft_skel("kotlin", "x", [])[1] == "fun x() {" and m._choice_draft_skel("csharp", "x", [])[0] == "[Fact]", "")


def t_sw_choice_declared_and_since():
    """[iOS選擇點 S2] 要不要求:明寫平台而且已生效才列、才擋;沒宣告不要求;還沒生效不要求並印提醒;變數設未來只關 Swift;擋下訊息指到 Swift 的變數、沒有 C# 的說法。
    翻紅:宣告看退回的預設值、生效日不分語言、出口句寫死 C# 的例子 → 各自紅。"""
    m = _load_lumos_inproc()
    dirs = [_sw_bin()]
    fake = dirs[0]
    D = {"created": "2026-12-20", "commit_day": "2026-12-20"}
    kt = _choice_wrap("        val k1 = a1 > b1\n")
    try:
        root = _sw_repo({_SW_MAIN: _sw_wrap("        let ok = total >= 100\n")}, base={_SW_MAIN: _sw_wrap("        let ok = total > 100\n")}, **D)
        dirs.append(root)
        (rc, out, err, _f) = _cs_points(root, fake, env=_SW_ENV, today="2026-12-28")
        check("S2 宣告且已生效:列出一個 SW- 開頭的選擇點", rc == 0 and out.count("SW-") >= 1 and f"{_SW_MAIN}:5" in out and "CS-" not in out, f"{rc}\n{out}\n{err}")
        (bad, out, _e, _f) = _cs_push(root, fake, env=_SW_ENV, today="2026-12-28")
        msg = str(bad)
        check("S2 推送前擋缺紀錄,出口是單次略過與沒有 Xcode", len(bad) == 1 and "缺紀錄 1 行" in msg and "LUMOS_SKIP_CHOICE=1" in msg and "這台機器沒有 Xcode" in msg, msg)
        check("S2 訊息裡沒有 C# 才有的說法", not any(w in msg for w in ("LUMOS_CHOICE_SINCE", "套件還原不了", "C# 的建置環境")), msg)
        cs_fix = m._choice_push_fix("缺紀錄", [{"file": _CS_MAIN, "fp": "f"}], {})
        check("S2 ★對照★ C# 的出口句照舊", "C# 的建置環境在這裡跑不起來時(套件還原不了、開跑前檢查過不了又改不了 `run_cmd`):逐行放行" in cs_fix and "Swift" not in cs_fix, cs_fix)
        off = {"LUMOS_CHOICE_SINCE_SWIFT": "2026-12-29"}
        (rc, out, _e, _f) = _cs_points(root, fake, env=off, today="2026-12-28")
        check("S2 宣告了、生效日是明天:不列,印對 Swift 還沒生效", rc == 0 and "SW-" not in out and "選擇點對 Swift 還沒生效(生效日 2026-12-29)" in out, out)
        (bad, out, _e, _f) = _cs_push(root, fake, env=off, today="2026-12-28")
        check("S2 還沒生效:推送前不擋", bad == [], str(bad))
        bare = _sw_repo(config=None, **D)
        dirs.append(bare)
        (bad, out, _e, _f) = _cs_push(bare, fake, env=_SW_ENV, today="2026-12-28")
        (req, whys, _n), _o, _e = _cs_req(bare, fake, env=_SW_ENV, today="2026-12-28")
        check("S2 沒有設定檔:不要求,原因講沒宣告", bad == [] and "swift" not in req and "沒有宣告 Swift 測試平台" in whys.get("swift", ""), f"{bad} {req} {whys}")
        both = {"default_platform": "ios", "platforms": {"ios": {"profile": "swift-xctest", "run_cmd": "{python} tests/run.py {method}"},
                                                         "android": {"profile": "kotlin-junit", "run_cmd": "{python} tests/run.py {method}"}}}
        mix = _sw_repo({_SW_MAIN: _sw_wrap("        let ok = total >= 100\n"), _CHOICE_MAIN: kt}, config=both, homes=(_SW_MAIN, _CHOICE_MAIN), **D)
        dirs.append(mix)
        (req, _w, _n), _o, _e = _cs_req(mix, fake, env=_SW_ENV, today="2026-12-28")
        (req2, _w, _n), _o, _e = _cs_req(mix, fake, env={"LUMOS_CHOICE_SINCE_SWIFT": "9999-12-31"}, today="2026-12-28")
        check("S2 變數設成未來:只關 Swift,Kotlin 照舊要求", set(req) == {"kotlin", "swift"} and set(req2) == {"kotlin"}, f"{req} {req2}")
    finally:
        _ck_cleanup(*dirs)


def t_sw_choice_changed_lines():
    """[iOS選擇點 S3] 測試檔、自動產生的檔、套件清單、import 行、註解不挑;長得像測試的正式碼資料夾照挑;綁定的測試在 UITests 資料夾時守的測試雜湊算得出來。
    翻紅:單數 Test 資料夾也當測試、字尾不收、清單檔照挑、檔頭標記不看、兩個呼叫端判法不同 → 各自紅。"""
    m = _load_lumos_inproc()
    body = _sw_wrap("        let ok = a > b\n")
    skip = ("Tests/ShopTests/T.swift", "AppUITests/Flow.swift", "AppUITests/A.swift", "Modules/Sources/UITestsFoundation/Screen.swift", "SharedTestUtils/Mock.swift",
            "Modules/TestKit/Fake.swift", "Sources/NetTestHelpers/F.swift", "Core/Testing/F.swift", "Core/TestingSupport/F.swift", "Core/SnapshotTestingSupport/F.swift", "Core/TestFixtures/F.swift",
            "Pods/X/A.swift", "Carthage/A.swift", "Sources/Generated/A.swift", "Ext/SourcePackages/A.swift", "Ext/DerivedData/A.swift", "Ext/.build/A.swift", "Api.pb.swift", "Sources/Shop/Assets.generated.swift")
    manifest = {"Package.swift": "// swift-tools-version:6.0\n" + body, "Sub/Package@swift-6.0.swift": "\n  //swift-tools-version: 6.0\n" + body}
    take = ("Sources/Shop/Latest.swift", "Sources/ABTest/Variant.swift", "Sources/ABTesting/Variant.swift", "Shop/AB Testing/Variant.swift", "Shop/Models/Package.swift", "Sources/PerformanceTest/Run.swift", "Sources/Contesting/A.swift", "Sources/Shop/MyPackage.swift",
            "Sources/TestimonialsKit/A.swift", "Sources/Shop/LoadTesting.swift", "Sources/Shop/Cart.swift")
    head = {"Sources/Shop/Gen1.swift": "// Generated using SwiftGen — https://github.com/SwiftGen\n" + body, "Sources/Shop/Gen2.swift": "//\n// DO NOT EDIT.\n" + body,
            "Sources/Shop/NotGen.swift": body + "// Generated using SwiftGen\n", "Sources/Shop/Note.swift": "// swift-tools-version:6.0\n" + body}
    lines = ["@testable import Shop", "import struct Foundation.Date", "public import Foundation", "// let ok = a > b", "/* 外 /* 內 */ let ok = a > b */", "let ok = a > b", "importantCall(a > b)"]
    root = _sw_repo({**{p: body for p in (*skip, *take)}, **manifest, **head, "Sources/Shop/Lines.swift": "\n".join(lines) + "\n"},
                    base={p: head[p].replace("a > b", "a < b") for p in ("Sources/Shop/Gen1.swift", "Sources/Shop/Gen2.swift")})   # 主線那一版就有自動產生的檔頭才認
    try:
        (root / "Sources/Shop/Big5.swift").write_bytes("// 中文註解\nlet ok = a > b\n".encode("big5"))
        subprocess.run(["git", "add", "-A"], cwd=root, check=True, capture_output=True)
        subprocess.run(["git", "commit", "-qm", "Big5"], cwd=root, check=True, capture_output=True)
        rng, sha = _cs_rng(root)
        info = {}
        got, _big, _sk = m._choice_changed(str(root), rng, sha, langs=("swift",), info=info)
        for p in (*skip, *manifest):
            check(f"S3 不挑:{p}", p not in got, "")
        for p in take:
            check(f"S3 照挑:{p}", p in got, "")
        check("S3 檔頭寫自動產生的不挑;字樣在檔尾的照挑", "Sources/Shop/Gen1.swift" not in got and "Sources/Shop/Gen2.swift" not in got and "Sources/Shop/NotGen.swift" in got, str(sorted(got)))
        check("S3 別的檔名開頭寫了版本宣告:照挑", "Sources/Shop/Note.swift" in got, "")
        check("S3 編碼不是 UTF-8 的檔不挑,列進「編碼不是 UTF-8」", "Sources/Shop/Big5.swift" not in got and "UTF-8" in str(info["bad"].get("Sources/Shop/Big5.swift")), str(info["bad"]))
        check("S3 套件清單不列進「自動產生的檔」", not any("Package.swift" in p or "Package@" in p for p in info["generated"]) and "Api.pb.swift" in info["generated"], str(info))
        one = got["Sources/Shop/Lines.swift"]
        check("S3 匯入行(帶屬性、種類、存取層級的都算)不算改到,importantCall 照算", not set(one["lines"]) & {1, 2, 3} and {6, 7} <= set(one["lines"]), str(one["lines"]))
        tabs = _sw_tables()[1]
        pts = {p["line"]: p["status"] for p in m._choice_file_points("Sources/Shop/Lines.swift", one["text"], one["lines"], _sw_scan(m, one["text"]), tabs)}
        check("S3 註解(含巢狀的區塊註解)裡的比較不挑,一般行照挑", "mutant" not in (pts.get(4), pts.get(5)) and pts.get(6) == "mutant", str(pts))
        unseen = m._unseen_choice_cell({"files": [(p, ".swift", "main") for p in ("Package.swift", "Sources/Shop/MyPackage.swift")]})
        check("S3 清單檔也不算「沒看過的檔」", [f[0] for f in unseen] == ["Sources/Shop/MyPackage.swift"], str(unseen))
        n = m._choice_push_files(str(root), rng, ("swift",))
        gen = [p for p in skip if m._choice_generated_path(p)]
        check("S3 叫 Package.swift 的正式碼算進回報上限的檔數(只有它一支時上限不能是 0)", "Shop/Models/Package.swift" not in gen
              and n == len(skip) + len(manifest) + len(take) + len(head) + 2 - len(gen), f"{n} {gen}")
        check("S3 ★對照★ 只認整個檔名,別的語言不受影響", not m._choice_skip_name("Package.kt") and not m._choice_skip_name("a/Package.cs"), "")
    finally:
        _ck_cleanup(root)
    # 找守的測試所在檔走同一支判法:測試放在 App/AppUITests/ 時雜湊算得出來
    ui = "App/AppUITests/CartFlow.swift"
    root = _sw_repo(base={"Tests/ShopTests/CartTests.swift": "// 空\n", ui: _SW_TEST_SRC})
    try:
        pd = m.load_platforms(str(root))
        plat = next(iter(pd["platforms"]))
        blobs, ok = m._choice_test_blobs(str(root), _lens_sha(root, "HEAD"), [{"plat": plat, "name": "alphaCase"}], pd["platforms"])
        check("S3 綁定的測試在 AppUITests 裡:守的測試雜湊算得出來", ok and [b[:2] for b in blobs] == [[plat, "alphaCase"]] and _re_mod.fullmatch(r"[0-9a-f]{40}", blobs[0][2]) is not None, f"{ok} {blobs}")
    finally:
        _ck_cleanup(root)
    src = "import struct Foundation.Date\n\nactor Shop {\n    class func make() {\n        let x = 1\n    }\n\n    enum Kind {\n        case a\n\n        func f() {\n            let y = 1\n        }\n    }\n}\n"
    st = m._choice_strip("swift", src).split("\n")
    row = m._CHOICE_LANGS["swift"]
    enc = m._choice_enclosing_decls(st, m._kt_sit_levels("\n".join(st), row["hdr_kw_re"], row["hdr_class_kws"]), row["decl_re"])
    check("S3 巢狀的區塊註解整段剝掉", "class" not in m._choice_strip("swift", "/* 外 /* 內 */ class Fake { */\nlet x = 1\n"), "")
    src2 = "struct Shop {\n    enum Kind {\n        case a\n    }\n\n    func f() {\n        let ok = a > b\n    }\n}\n"
    pts = m._choice_file_points("Sources/Shop/A.swift", src2, [7], _sw_scan(m, src2), _sw_tables()[1])
    check("S3 選擇點帶的外層宣告是包住那一行的型別,不是往上最近的那個", [p["decl"] for p in pts] == ["struct Shop {"], str([p.get("decl") for p in pts]))
    check("S3 外層宣告取最內層型別;`class func` 是成員、`import struct` 不是宣告", (enc[4], enc[11]) == (3, 8), str(enc))


def t_sw_choice_catalog_selfcheck():
    """[iOS選擇點 S4] 真的語法樹工具掃樣本:型錄與規則一一對上、每個標記都符合;拿掉規則、改掉標記都會被抓到。
    翻紅:拿掉 SW-1 那條規則不點名 → 紅;樣本標記不核對 → 紅。"""
    m, t = _sw_tables()
    sg = _swpack_need_sg()
    mod, why = m._kt_pack_check()
    assert mod is not None, why
    row = m._CHOICE_LANGS["swift"]
    root = Path(_REPO_ROOT_FOR_CS)
    cat, pack = root / row["catalog_rel"], (root / row["pack_cfg"]).parent
    kw = {"choice_prefix": "SW-", "arid_prefix": "SA-", "sample_ext": ".swift", "first_cand": dict(row["first_cand"])}
    tabs, probs = mod.choice_pack_problems(sg, cat, pack, **kw)
    check("S4 全部對得上:0 個問題", probs == [] and len(tabs["choice"]) == 33, str(probs)[:600])
    tmp = Path(tempfile.mkdtemp(prefix="gctl-swpack-"))
    try:
        p2 = tmp / "pack"
        _ksp_sh.copytree(pack, p2)
        ror = p2 / "rules-choice" / "ror.yml"
        docs = ror.read_text(encoding="utf-8").split("\n---\n")
        keep = [d for d in docs if not _re_mod.search(r"(?m)^id: SW-1$", d)]
        assert len(keep) == len(docs) - 1
        ror.write_text("\n---\n".join(keep), encoding="utf-8")
        _t, pr = mod.choice_pack_problems(sg, cat, p2, **kw)
        check("S4 刪掉 SW-1 的規則:自檢失敗並點名", any("SW-1" in f"{a} {b}" for a, b in pr), str(pr)[:400])
        ror.write_text("\n---\n".join(docs), encoding="utf-8")
        smp = p2 / "samples" / "choice.swift"
        txt = smp.read_text(encoding="utf-8")
        for what, old, new in (("該命中的標成不該命中", "let gt = a > b // HIT SW-1", "let gt = a > b // MISS SW-1"), ("不該命中的標成該命中", "// MISS SW-10 SW-2", "// HIT SW-10 SW-2")):
            assert old in txt
            smp.write_text(txt.replace(old, new, 1), encoding="utf-8")
            _t, pr = mod.choice_pack_problems(sg, cat, p2, **kw)
            check(f"S4 {what}:自檢失敗", pr != [], str(pr)[:300])
    finally:
        _ck_cleanup(tmp)
    check("S4 規則包的樣本不當產品碼掃", bool(m._RULEPACK_SAMPLE_RE.match("configs/ast-grep/swift-choice/samples/choice.swift")), "")


def t_sw_choice_arid():
    """[iOS選擇點 S5] 記錄輸出、斷言、等號與雜湊樣板、預覽裡的比較不挑;同一段搬到一般程式照挑。
    翻紅:乾節點規則拿掉一條、名字用包含比 → 各自紅。"""
    m, t = _sw_tables()
    cases = {"print(a > b)": "arid", "assert(a > b)": "arid", "logger.debug(a > b)": "arid", "let ok = a > b": "mutant", "blueprint(a > b)": "mutant", "x.check(a > b)": "mutant"}
    src = _sw_wrap("".join(f"        {ln}\n" for ln in cases) + "        done()\n")
    scan = _sw_scan(m, src)
    pts = {p["line"]: p["status"] for p in m._choice_file_points(_SW_MAIN, src, list(range(5, 5 + len(cases))), scan, t)}
    for i, (ln, want) in enumerate(cases.items()):
        check(f"S5 {ln} → {want}", pts.get(5 + i) == want, str(pts))
    src = ("struct X: Equatable {\n    static func == (l: X, r: X) -> Bool { l.id == r.id }\n    func same(l: X, r: X) -> Bool { l.id == r.id }\n"
           "    var description: String { a > b ? p : q }\n    var title: String { a > b ? p : q }\n}\n#Preview { V(on: a > b) }\nfunc make() -> V { V(on: a > b) }\n")
    scan = _sw_scan(m, src)
    pts = {p["line"]: p["status"] for p in m._choice_file_points(_SW_MAIN, src, list(range(1, 9)), scan, t)}
    check("S5 == 的本體、description、#Preview 不挑;同一段在一般函式、一般屬性照挑", (pts.get(2), pts.get(4), pts.get(7)) == ("arid",) * 3 and (pts.get(3), pts.get(5), pts.get(8)) == ("mutant",) * 3, str(pts))


def t_sw_choice_edits():
    """[iOS選擇點 S6] 換運算子只換那幾個字,不加括號、不動別的字;沒空白的相等換成不等補兩邊空白;條件加 ! 看得到每一段;游標、字串、陣列不挑。
    翻紅:照優先層級加括號、認不得 ..< 與 +=、不補空白、字串與陣列照減 → 各自紅。"""
    m, t = _sw_tables()
    mix = "        let ok = x >= 3 && total < 9 || !e"
    lines = [mix, "        for i in 0..<n { use(i) }", "        for i in 0...n { use(i) }", "        total += fee", "        total -= fee", "        if !isDigit(b) { go() }",
             "        guard a.x, ready else { return }", "        if let user = find(id) { go() }", "        if case .ok = state { go() }", "        if #available(iOS 17, *) { go() }",
             "        let e1 = x==y", "        let e2 = x == y", "        let e3 = x===y", "        repeat { i += 1 } while i < n", "        while i < n { i += 1 }", "        s += \"x\"",
             "        xs += [1]", "        let t1 = name + \": \" + id", "        let t2 = items + [x]", "        let t3 = a + b * c", "        let t4 = xs.first",
             "        let t5 = #\"raw\"# + y", "        let t6 = p === nil",
             "        save(); done()", "        self.init(n: 1)"]
    got = dict(zip(lines, _sw_news(m, t, *lines)))
    news = lambda ln: [x[1].strip() for x in got[ln]]
    first = {r: n for r, n in reversed([(r, n.strip()) for r, n in got[mix]])}
    check("S6 `>=` 先換成 `>`,其餘一字不動", first.get("SW-3") == "let ok = x > 3 && total < 9 || !e", str(got[mix]))
    for want in ("let ok = x >= 3 || total < 9 || !e", "let ok = x >= 3 && total < 9 && !e", "let ok = x >= 3 && total <= 9 || !e", "let ok = x >= 3 && total < 9 || e"):
        check(f"S6 同一行:{want}", want in news(mix), str(news(mix)))
    check("S6 這一行的候選都沒有多括號", news(mix) and not any("(" in x for x in news(mix)), str(news(mix)))
    eq = lambda ln, *w: check(f"S6 {ln.strip()}", all(x in news(ln) for x in w) if w else news(ln) == [], str(got[ln]))
    eq(lines[1], "for i in 0...n { use(i) }")
    eq(lines[2], "for i in 0..<n { use(i) }")
    check("S6 += 換 -=、-= 換 +=", news(lines[3]) == ["total -= fee"] and news(lines[4]) == ["total += fee"], str((got[lines[3]], got[lines[4]])))
    check("S6 `!isDigit(b)`:只拿掉 !,不再多加", news(lines[5]) == ["if isDigit(b) { go() }"], str(got[lines[5]]))
    check("S6 guard 的兩段各加一次 !", sorted(news(lines[6])) == ["guard !a.x, ready else { return }", "guard a.x, !ready else { return }"], str(got[lines[6]]))
    check("S6 綁定、比對樣式、版本檢查不加 !", not any("!" in x for ln in lines[7:10] for x in news(ln)), str([got[x] for x in lines[7:10]]))
    check("S6 沒空白的 == 換成 != 補兩邊空白", news(lines[10]) == ["let e1 = x != y"], str(got[lines[10]]))
    check("S6 有空白的不多補", news(lines[11]) == ["let e2 = x != y"], str(got[lines[11]]))
    check("S6 沒空白的 === 同樣補", news(lines[12]) == ["let e3 = x !== y"], str(got[lines[12]]))
    check("S6 迴圈條件裡的游標不換方向", not any("-=" in x for ln in lines[13:15] for x in news(ln)), str([got[x] for x in lines[13:15]]))
    check("S6 字串與陣列字面值不換成減", all(not any(r in ("SW-15", "SW-20") for r, _n in got[ln]) for ln in (*lines[15:19], lines[21])), str([got[x] for x in (*lines[15:19], lines[21])]))
    check("S6 `*` 換 `/` 不加括號", "let t3 = a + b / c" in news(lines[19]), str(got[lines[19]]))
    check("S6 方法名只換識別字", news(lines[20]) == ["let t4 = xs.last"], str(got[lines[20]]))
    check("S6 同一行兩個呼叫:刪第一個時分號一起刪", news(lines[23]) == ["done()", "save();"], str(got[lines[23]]))
    # 後面緊接 #if 的一句一律不刪(鏈可能接在裡面,刪了編不過;獨立的一句跟著放掉,是刻意的)
    chain = {"只接屬性": "#if A\n.p\n#endif", "巢狀": "#if A\n#if B\n.b()\n#endif\n#endif",
             "條件跨行": "#if (os(macOS)\n    || os(iOS))\n.b()\n#endif", "條件跨行只接屬性": "#if (os(macOS)\n    || os(iOS))\n.p\n#endif", "指令行尾的多行註解": "#if A /* 桌\n面 */\n.b()\n#endif",
             "前面有巢狀註解": "/* a /* b */ c */\n#if A\n.b()\n#endif", "獨立的一句": "#if A\nb()\n#endif",
             "中間有註解與空行": "// 註 a.b\n\n/* 塊\n.x */\n#if A && os(iOS)\n.b()\n#endif", "接呼叫": "#if A\n.b()\n#endif"}
    alone = {"後面是 #else 以外的指令": "#sourceLocation()\nb()", "註解裡才有 #if": "// #if A\n/* #if B */\nb()", "註解裡才有點": "// .b()\nb()", "兩段註解中間有另一句": "/* 1 */\nb() /* 2 */\n.c()", "跨行註解後面另一句": "/* 1\n2 */\nb()"}
    heads = [f"        v.a()\n{x}" for x in (*chain.values(), *alone.values())]
    cut = [[n for r, n in got_ if r == "SW-23" and not n.lstrip().startswith("v.a()")] for h in heads for got_ in _sw_news(m, t, h + "\n        done()")]   # 一案一檔:擠在一起時前面的 #if 會干擾後面的語法樹
    for what, c in zip(chain, cut):
        check(f"S6 後面緊接 #if({what}):第一句不刪", c == [], str(c))
    for what, c in zip(alone, cut[len(chain):]):
        check(f"S6 ★對照★ {what}:照刪", len(c) == 1, str(c))
    check("S6 self.init(…) 不刪", news(lines[24]) == [], str(got[lines[24]]))
    check("S6 ★對照★ Kotlin 刪呼叫照舊只刪那一句", m._choice_edits(b"a(); b()", {"s": 0, "e": 3, "mv": {}}, {}, None, "delete", "kotlin") == [(0, 3, b"")]
          and m._choice_edits(b"a()\n.b()", {"s": 0, "e": 3, "mv": {}}, {}, None, "delete", "kotlin") == [(0, 3, b"")], "")
    check("S6 ★對照★ Kotlin 換運算子照舊依優先層級加括號", m._choice_swap_edits(b"x + a * b", {"s": 4, "e": 9, "mv": {"A": (4, 5, "a"), "B": (8, 9, "b")}}, (6, 7), "+", "kotlin")
          == [(6, 7, b"+"), (4, 4, b"("), (9, 9, b")")], "")
    check("S6 ★對照★ Kotlin 的空值字面值照舊只認 null、[ 不當字串", m._choice_excluded({"precondition": "運算元有 null 字面值"}, {"mv": {"A": (0, 1, "nil")}}) is False
          and not m._choice_stringy("[1]") and m._choice_stringy("[1]", "swift"), "")


def t_sw_choice_coalesce():
    """[iOS選擇點 S7] `左邊 ?? 右邊` 換 `左邊!`:左邊不是單一記號或含可選鏈就包括號;兩邊頂層有更鬆的運算子、右邊是 nil 就不產生。
    翻紅:可選鏈不包、鬆的運算子不看、nil 照換 → 各自紅。"""
    m, t = _sw_tables()
    want = {"d[k] ?? 0": "d[k]!", "a as? Int ?? 0": "(a as? Int)!", 'u?.name ?? "guest"': "(u?.name)!", 'm?["k"] ?? 0': '(m?["k"])!', "u?.t() ?? x": "(u?.t())!",
            "name ?? other": "name!", "find(id: 3) ?? x": "find(id: 3)!", "d[k] ?? 0 > 3": None, "x ?? nil": None, "p && q ?? r": "p && q!", "q ?? r && p": None, "c ? x ?? y : z": "c ? x! : z"}
    lines = [f"        let v = {k}" for k in want]
    for (k, w), got in zip(want.items(), _sw_news(m, t, *lines)):
        g = [n.strip()[len("let v = "):] for r, n in got if r == "SW-22"]
        check(f"S7 {k} → {w or '不產生'}", g == ([w] if w else []), str(got))
    ed = lambda b, a: m._choice_anchor_edits(b.encode(), {"s": 0, "e": len(b), "mv": {"A": (0, len(a), a), "B": (len(b) - 1, len(b), b[-1])}}, {"anchor": "運算子"}, (0, 1), "$A!!", "kotlin")
    check("S7 ★對照★ Kotlin 的 !! 左邊含可選鏈照舊不包", ed("u?.name ?: x", "u?.name") == [(0, 12, b"u?.name!!")], str(ed("u?.name ?: x", "u?.name")))


def t_sw_choice_red_evidence():
    """[iOS選擇點 S8] 轉接指令判紅而且結果檔有失敗:多印一行方法名加 FAILED,殺傷力驗證歸成強證據;編譯失敗、沒跑成、全過時沒有這一行。
    翻紅:不印、只看結束碼就印、沒跑成也印 → 各自紅。"""
    m = _load_lumos_inproc()
    name, show = "freeAtBoundary", "✘ Test \"滿額免運\" recorded an issue at CartTests.swift:9:5\n** TEST FAILED **\n"
    lst = {"json": _xct_list(["ShopTests/freeAtBoundary()"])}
    mark = f"{name} FAILED(lumos 讀結果檔:失敗 "
    red = _xct_run({"list": lst, "run": {"rc": 65, "out": show, "json": _xct_sum(0, 1)}}, name)
    check("S8 自訂顯示名稱的測試失敗:有方法名加 FAILED 那一行,支數照結果檔,離開碼不變", red["rc"] == 65 and f"\n{mark}1 支)\n" in red["out"], red["out"])
    check("S8 歸因找得到", m._kill_attribute(red["out"], name)[0] is True, red["out"])
    check("★前置★ 拿掉那一行就歸不了因", m._kill_attribute(red["out"].replace(mark, ""), name)[0] is False, "")
    comp = "/a/Cart.swift:3:5: error: cannot find 'x'\n"
    for what, cfg in (("編譯失敗(結果檔失敗 0)", {"run": {"rc": 65, "out": comp, "json": _xct_sum()}}), ("編譯失敗而且沒有結果檔", {"run": {"rc": 65, "out": comp}}),
                      ("列測試時就編不過", {"list": {"rc": 65, "out": comp, "json": None}}), ("沒跑成", {"run": {"rc": 70, "out": "x\n", "json": _xct_sum()}}),
                      ("全過", {"run": {"json": _xct_sum(1)}}), ("結束碼 0 卻有失敗", {"run": {"json": _xct_sum(0, 1)}})):
        r = _xct_run({"list": lst, **cfg}, name)
        check(f"S8 {what}:沒有那一行", "FAILED(lumos" not in r["out"], f"{r['rc']} {r['out']}")
    both = _xct_run({"list": lst, "run": {"rc": 65, "out": "Foo.swift:3:5: error: bad\n", "json": _xct_sum(0, 1)}}, name)
    check("S8 測試自己印了像編譯錯誤的行:照樣有那一行", mark in both["out"], both["out"])
    beh = {"alphaCase": {"mut": {"rc": 65, "out": red["out"].replace(name, "alphaCase")}}}
    root, box = _sw_repo(), _SwBox(beh)
    try:
        rc, rows, out, err = _csr_gk(root, "/nonexistent", box, _sw_recipes(), env=_SW_ENV)
        check("S8 跑壞法:判殺掉、不是弱證據", [(r["verdict"], r["weak"], r["compile_error"]) for r in rows] == [("killed", False, False)], f"{rows}\n{out}\n{err}")
    finally:
        box.close()
        _ck_cleanup(root)


def t_sw_choice_compile_error():
    """[iOS選擇點 S9] 壞法編不過記成編不過;斷言失敗的行、有測試失敗時碰巧像編譯錯誤的行不算;錯誤行落在超長輸出中段仍認得。
    翻紅:樣式不認 Swift、不看欄、叫 Package.swift 的檔漏掉、不看 FAILED 那一行、截斷時不留 → 各自紅。"""
    m = _load_lumos_inproc()
    rx = m._KILL_COMPILE_RE
    for ln in ("/a b/A.swift:1:50: error: cannot convert value", "/a/A.swift:1:5: fatal error: x", "Sources/A.swift:12:3: error: x", "/a/MyPackage.swift:3:4: error: x", "/a/App/Models/Package.swift:3:42: error: x",
               "e: file:///w/Vm.kt:5:20 Unresolved"):
        check(f"S9 認得:{ln}", bool(rx.search("前面\n" + ln + "\n")), "")
    for ln in ("/a/T.swift:6: error: -[X testFree] : XCTAssertTrue failed", "/a/A.swift:1:50: warning: x",
               "10:12:33: error: x"):
        check(f"S9 不算:{ln}", not rx.search("前面\n" + ln + "\n"), "")
    comp = "/a b/A.swift:1:50: error: cannot convert value"
    cases = (("編譯錯誤", {"rc": 65, "out": comp}, True, None), ("XCTest 斷言失敗", {"rc": 65, "out": "/a/T.swift:6: error: -[X alphaCase] : XCTAssertTrue failed\nTest Case '-[X alphaCase]' failed"}, False, "killed"),
             ("有測試失敗、另印像編譯錯誤的行", {"rc": 65, "out": "Foo.swift:3:5: error: bad\nalphaCase FAILED(lumos 讀結果檔:失敗 1 支)"}, False, "killed"),
             ("300 KB 的輸出,錯誤行在正中間", {"rc": 65, "out": comp, "pad": 1}, True, None))
    root = _sw_repo()
    try:
        for what, mut, is_comp, verdict in cases:
            box = _SwBox({"alphaCase": {"mut": mut}})
            try:
                rc, rows, out, err = _csr_gk(root, "/nonexistent", box, _sw_recipes(), env=_SW_ENV)
                check(f"S9 {what} → {'編不過' if is_comp else verdict}", len(rows) == 1 and rows[0]["compile_error"] is is_comp and (verdict is None or rows[0]["verdict"] == verdict), f"{rows}\n{out}\n{err}")
            finally:
                box.close()
    finally:
        _ck_cleanup(root)


def t_sw_choice_timeout_and_single():
    """[iOS選擇點 S10] 第二支測試的壞法時限不短於這棵樹最久的基準;別的平台照舊;被總時限壓小而逾時記成沒跑;逾時連另開群組的子孫一起收;有 Swift 壞法只跑一份並印原因。
    翻紅:只看自己的基準、Kotlin 也套新算法、不帶 tree、照設定開多份、不印原因 → 各自紅。"""
    import signal
    m = _load_lumos_inproc()
    kt_cfg = {"test_profile": "kotlin-junit", "test": {"run_cmd": "{python} tests/run.py {method}"}}
    dirs, pids = [], []
    two = ("alphaCase", "bravoCase")
    try:
        root = _sw_repo()
        ktroot = _sw_repo({_CHOICE_MAIN: _choice_wrap("        val k1 = a1 === b1\n")}, config=kt_cfg)
        dirs += [root, ktroot]
        for what, rr, kt, want in (("Swift", root, False, 60.0), ("Kotlin", ktroot, True, 20.0)):
            box = _SwBox()
            try:
                rc, rows, out, err = _csr_gk(rr, "/nonexistent", box, _sw_recipes(two, kt), env={"LUMOS_KILL_TIMEOUT_FLOOR": "20"}, patch={"_kill_run": box.spy(m, elapsed=[60.0, 1.0, 2.0, 1.0])})
                ts = [c["timeout"] for c in box.calls]
                check(f"S10 {what}:第一支基準 60 秒、第二支 2 秒 → 第二支的壞法時限 {want} 秒", len(ts) == 4 and ts[1] == 300.0 and ts[3] == want, f"{ts} {rows}\n{err}")
                check(f"S10 {what}:{'基準與壞法都' if not kt else '都不'}帶連子孫一起收的參數", all(("tree" in c["kw"]) is not kt for c in box.calls), str(box.calls))
            finally:
                box.close()
        for what, rr, kt, n in (("Swift:記成沒跑,沒有列", root, False, 0), ("★對照★ Kotlin:照舊記一列逾時", ktroot, True, 1)):
            box = _SwBox()
            try:
                rc, rows, out, err = _csr_gk(rr, "/nonexistent", box, _sw_recipes(kt=kt), left=30, patch={"_kill_run": box.spy(m, elapsed=[60.0], timed_out={1})})
                check(f"S10 被剩下的總時限壓小而逾時,{what}", len(rows) == n and (kt or box.calls[1]["timeout"] <= 30), f"{rows} {box.calls}")
            finally:
                box.close()
        for what, rr, kt in (("Swift", root, False), ("Kotlin", ktroot, True)):
            pf = Path(tempfile.mkdtemp(prefix="gctl-swpid-")) / "pid"
            dirs.append(pf.parent)
            box = _SwBox({"alphaCase": {"mut": {"child": str(pf)}}})
            try:
                rc, rows, out, err = _csr_gk(rr, "/nonexistent", box, _sw_recipes(kt=kt), env={"LUMOS_KILL_TIMEOUT_FLOOR": "4"})
                pid = int(pf.read_text())
                pids.append(pid)
                stat = ""
                for _ in range(30 if not kt else 1):
                    stat = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()
                    if not stat or stat[:1] == "Z":
                        break
                    _time_slow.sleep(0.1)
                gone = not stat or stat[:1] == "Z"
                check(f"S10 {what}:逾時後另開群組的子程序{'不在了' if not kt else '照舊還在(只收自己那一組)'}", gone is not kt and [r["verdict"] for r in rows] == ["timed_out_weak"], f"{stat} {rows}")
            finally:
                box.close()
        # 合約測試閘那條路(推送前、修正關卡、規格閘都走它)也要連子孫一起收
        pf = Path(tempfile.mkdtemp(prefix="gctl-swpid-")) / "pid"
        dirs.append(pf.parent)
        box = _SwBox({"alphaCase": {"base": {"child": str(pf)}}})
        try:
            plat = next(iter(m.load_platforms(str(root))["platforms"]))
            res = _cs_run(root, "/nonexistent", lambda mm: mm._run_bound_tests(str(root), [("n", plat, "alphaCase", "real")]), env=box.env(LUMOS_TEST_TIMEOUT="4"))[0]
            pid = int(pf.read_text())
            pids.append(pid)
            for _ in range(30):
                stat = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()
                if not stat or stat[:1] == "Z":
                    break
                _time_slow.sleep(0.1)
            check("S10 合約測試閘跑 Swift 測試逾時:判紅,另開群組的子程序不在了", (not stat or stat[:1] == "Z") and res[0][0][3] == "red", f"{stat} {res}")
        finally:
            box.close()
        par = _sw_repo(config={**_SW_CFG, "choice_kill": {"parallel": 4}})
        dirs.append(par)
        sw, kt1 = {"file": _SW_MAIN}, {"file": _CHOICE_MAIN}
        n, info = m._choice_shard_plan(str(par), 4, 600, single=m._choice_shard_single([kt1, sw, kt1, kt1]))
        check("S10 設定開 4 份、壞法裡有 .swift → 一份,印原因", n == 1 and len(info["lines"]) == 1 and "Swift" in info["lines"][0] and "只跑一份" in info["lines"][0], f"{n} {info}")
        check("S10 ★對照★ 都是 .kt、.cs → 沒有原因句", m._choice_shard_single([kt1, {"file": _CS_MAIN}]) == "", "")
        n, info = m._choice_shard_plan(str(root), 4, 600, single=m._choice_shard_single([sw]))
        check("S10 本來就設一份時不多印", n == 1 and info["lines"] == [], str(info))
        src = _sw_wrap("        let k1 = a1 > b1\n        let k2 = a1 > c1\n")
        fake = _cs_fake_sg({src: [_choice_hit(src, "SW-1", f"a1 > {b}1", mv={"A": "a1", "B": f"{b}1"}) for b in "bc"]})
        many = _sw_repo({_SW_MAIN: src}, config={**_SW_CFG, "choice_kill": {"parallel": 4}})
        dirs += [fake, many]
        box = _SwBox()
        try:
            rc, out, err = _csr_ck(many, fake, box)
            check("S10 真的跑 choice-kill:印只跑一份的原因與時限算式", "這次有 Swift 的壞法,只跑一份" in out and "Swift 再跟量過最久的那次基準取大" in out and "2 個壞法" in out, f"{rc}\n{out}\n{err}")
        finally:
            box.close()
    finally:
        for p in pids:
            try:
                _os_mod.kill(p, signal.SIGKILL)
            except OSError:
                pass
        _ck_cleanup(*dirs)


def t_sw_choice_derived_data():
    """[iOS選擇點 S11] 隔離工作樹裡跑時,兩次叫 Xcode 都帶同一個建置資料夾、位置在隔離樹旁邊、跑完不在;平常直接跑或使用者自己給了就不加。
    翻紅:只有一次帶、直接跑也帶、蓋掉使用者的、放進別處、修正關卡那條路沒傳 → 各自紅。"""
    import json as _j
    m = _load_lumos_inproc()
    flag = "-derivedDataPath"
    dd = lambda r: [[x["argv"][i + 1] for i, a in enumerate(x["argv"]) if a == flag] for x in r["runs"]]
    r = _xct_run({}, more={"LUMOS_XCT_DERIVED_DATA": "/t/dd"})
    check("S11 有變數:兩次都帶同一個", r["rc"] == 0 and dd(r) == [["/t/dd"], ["/t/dd"]], str(dd(r)))
    check("S11 沒設、設成空白:都不帶", dd(_xct_run({})) == dd(_xct_run({}, more={"LUMOS_XCT_DERIVED_DATA": " "})) == [[], []], "")
    r = _xct_run({}, "testPay", "--", flag, "/x", more={"LUMOS_XCT_DERIVED_DATA": "/t/dd"})
    check("S11 使用者自己給了:只有他的那一個", dd(r) == [["/x"], ["/x"]], str(dd(r)))
    root, box = _sw_repo(), _SwBox()
    real = _os_mod.path.realpath
    try:
        rc, rows, out, err = _csr_gk(root, "/nonexistent", box, _sw_recipes(), env=_SW_ENV)
        got = box.log()
        paths = {x["dd"] for x in got}
        one = Path(next(iter(paths)) or "/none")
        check("S11 殺傷力驗證:基準與壞法看到同一個,在 lumos-kill- 開頭的暫存夾裡、工作樹外面", len(got) == 2 and len(paths) == 1 and one.parent.name.startswith("lumos-kill-")
              and all(Path(real(x["cwd"])).parent == one.parent for x in got), str(got))
        check("S11 跑完那個夾不在", len(got) == 2 and not one.parent.exists(), str(one))
        items = [("n", next(iter(m.load_platforms(str(root))["platforms"])), "alphaCase", "real")]

        def bound(where):
            return _cs_run(root, "/nonexistent", lambda mm: mm._run_bound_tests(where, items), env=box.env())[0]

        def iso(mm):
            with mm._isolated_worktree(root, "HEAD", mm._FIX_CHECK_PREFIX) as iw:
                return iw.scratch, mm._run_bound_tests(_os_mod.path.realpath(iw.path), items)
        (scratch, _res), _o, _e, _f = _cs_run(root, "/nonexistent", iso, env=box.env())
        got = box.log()[2:]
        check("S11 修正關卡的隔離樹裡跑:位置在那棵樹旁邊,跑完不在", len(got) == 1 and got[0]["dd"] == _os_mod.path.join(real(_os_mod.path.dirname(scratch)), Path(scratch).name, "dd")
              and not Path(scratch).exists(), f"{got} {scratch}")
        sub = _cs_run(root, "/nonexistent", lambda mm: (lambda cm: (cm.__enter__(), mm, cm))(mm._isolated_worktree(root, "HEAD", mm._FIX_CHECK_PREFIX)), env=box.env())[0]
        iw, mm, cm = sub
        try:
            real_top = _os_mod.path.realpath(iw.path)
            kws = [mm._kill_lang_kw("swift-xctest", x).get("extra_env") for x in (real_top, real_top + "/Sources", real_top + "x", str(root))]
            check("S11 隔離樹的根與子資料夾(平台根不在 git 根時)都認,隔壁同名開頭的資料夾與專案本身不認", bool(kws[0]) and kws[0] == kws[1] and kws[2:] == [None, None], str(kws))
        finally:
            cm.__exit__(None, None, None)
        bound(str(root))
        got = box.log()[3:]
        check("S11 直接在專案裡跑合約測試:沒有這個變數", len(got) == 1 and got[0]["dd"] is None, str(got))
    finally:
        box.close()
        _ck_cleanup(root)
    # 真的跑一次 lumos loop fix-check
    root, v, _b, _h = _fc_env()
    box = _SwBox()
    try:
        (root / "tests" / "run.py").write_text(_SW_RUNNER, encoding="utf-8")
        (root / "Tests2" / "ShopTests").mkdir(parents=True)
        (root / "Tests2" / "ShopTests" / "CartTests.swift").write_text(_SW_TEST_SRC, encoding="utf-8")
        cfg = {**_SW_CFG, "test": {"run_cmd": f"{sys.executable} tests/run.py {{method}}"}}
        (root / ".lumos" / "config.json").write_text(_j.dumps(cfg), encoding="utf-8")
        _fc_git(root, "add", "-A"); _fc_git(root, "commit", "-qm", "swift 平台")
        base = _fc_git(root, "rev-parse", "HEAD").stdout.strip()
        (root / "prod.py").write_text("def clamp(n):\n    return min(n, 6)\n", encoding="utf-8")
        _fc_git(root, "add", "-A"); _fc_git(root, "commit", "-qm", "改")
        _fc_ledger(root, v)
        _fc_record(root, base, [_fc_group(tests=["alphaCase"])])
        r = _fc_check(root, v, env_extra={k: val for k, val in box.env().items() if val is not None})
        got = box.log()
        check("S11 loop fix-check 跑 Swift 測試:有這個變數,位置在關卡自己的隔離樹旁邊", bool(got) and all(x["dd"] and Path(x["dd"]).parent.name.startswith(m._FIX_CHECK_PREFIX) for x in got),
              f"{got} {r.returncode} {r.stdout[-600:]} {r.stderr[-300:]}")
    finally:
        box.close()
        _ck_cleanup(root)


# ── Swift 改動選擇點:測試到這裡為止 ──


def t_cs_choice_run_env():
    """[CSharp選擇點回指 S17] 選擇點的 C# 跑法:暖身、基準、壞法的子程序都帶六個環境變數(三個關常駐編譯、兩個打開結果檔、一個設記憶體上限),結果資料夾每次新建、
    在隔離工作樹之外、讀完就不在;每個隔離工作樹只在第一條基準指令之前暖身一次(兩條基準指令共叫三次)、暖身沒過只有那一條記基準不綠、下一條再暖身;
    壞法逾時 = max(現有算法, 暖身耗時) 再跟剩下的時限取小、至少 1 秒;被期限壓小的上限截斷記成沒跑。開關沒開(一般的破壞測試指令、
    沒有設定檔而被預設成 csharp-xunit、Kotlin 平台)時環境、次數、逾時都照改動前(只多關 Gradle 檔案監看的兩個環境變數,見 t_kill_run_disables_gradle_watch;合約測試閘不在此列:它帶其中五個、不帶記憶體上限,並讀結果檔,見 t_bound_tests_cs_result_dir_per_run)。判準來源:計劃預期值表 S17 各列。
    翻紅釘:開關不看宣告 → 沒有設定檔那幾條紅;每條都暖身 → 三次那條紅;逾時不取暖身耗時或不跟期限取小 → 秒數那幾條紅;截斷照逾時記 → 沒跑那兩條紅。"""
    import inspect
    m = _load_lumos_inproc()
    _csr_real_init()
    roots, boxes = [], []

    def box(beh=None):
        boxes.append(_CsrBox(beh))
        return boxes[-1]
    try:
        f = m._choice_cs_mut_timeout
        check("S17 暖身 40 秒、基準 2 秒、逾時下限 20 秒、期限還剩 1000 秒 → 壞法逾時 40 秒", f(2.0, 20.0, 40.0, 1000.0) == (40.0, False), str(f(2.0, 20.0, 40.0, 1000.0)))
        check("S17 同樣的數字、期限還剩 30 秒 → 30 秒(被期限壓小)", f(2.0, 20.0, 40.0, 30.0) == (30.0, True), str(f(2.0, 20.0, 40.0, 30.0)))
        check("S17 同樣的數字、期限只剩 0.2 秒 → 1 秒(至少 1 秒)", f(2.0, 20.0, 40.0, 0.2) == (1.0, True), str(f(2.0, 20.0, 40.0, 0.2)))
        check("S17 同樣的數字、沒有傳期限(人裁指定選擇點)→ 40 秒(不取小)", f(2.0, 20.0, 40.0, None) == (40.0, False), str(f(2.0, 20.0, 40.0, None)))
        check("S17 暖身 3 秒、基準 2 秒、逾時下限 20 秒、期限還剩 1000 秒 → 20 秒(現有算法較大)", f(2.0, 20.0, 3.0, 1000.0) == (20.0, False), str(f(2.0, 20.0, 3.0, 1000.0)))
        root, fake = _csr_repo(2)
        roots += [root, fake]
        # ── 兩條基準指令、暖身一次就過:量基準階段共三次;六個環境變數;結果資料夾每次新的、在工作樹外、跑完不在;逾時用暖身耗時 ──
        b = box()
        rc, rows, _o, err = _csr_gk(root, fake, b, _csr_recipes((1,), ("alphaCase", "bravoCase")), env={"LUMOS_KILL_TIMEOUT_FLOOR": "20"}, left=1000.0,
                                    patch={"_kill_run": b.spy(m, elapsed=[40.0, 2.0, 0.1, 3.0, 0.1])})
        log = b.log()
        seq = [(e["m"], bool(e["mut"])) for e in log]
        check("S17 兩支測試(兩條基準指令)、暖身一次就過 → 量基準階段測試指令共被叫 3 次(第一條的暖身、第一條的基準、第二條的基準),順序是暖身、基準、壞法、基準、壞法",
              seq == [("alphaCase", False), ("alphaCase", False), ("alphaCase", True), ("bravoCase", False), ("bravoCase", True)], f"rc={rc} {seq}\n{err[-400:]}")
        check("S17 暖身、基準、壞法三種子程序的環境都含五個固定值與指到存在資料夾的 VSTestResultsDirectory(共六個)",
              len(log) == 5 and all({k: e["env"][k] for k in _CSR_FIXED} == _CSR_FIXED and e["env"]["VSTestResultsDirectory"] and e["dir"] for e in log),
              str([e["env"] for e in log])[:600])
        dirs = [e["env"]["VSTestResultsDirectory"] for e in log]
        wts = {_os_mod.path.realpath(e["cwd"]) for e in log}
        check("S15 連跑幾次(暖身、基準、壞法):每次的 VSTestResultsDirectory 是不同的資料夾、都不在隔離工作樹底下、跑完之後都不存在",
              len(set(dirs)) == 5 and not any(_os_mod.path.realpath(d).startswith(w + _os_mod.sep) or _os_mod.path.realpath(d) == w for d in dirs for w in wts)
              and not any(_os_mod.path.exists(d) for d in dirs), f"{dirs} {wts}")
        # 結果資料夾自己的收尾(不靠隔離工作樹整棵刪掉):上層資料夾不給時建在系統暫存區;正常、逾時、丟例外、被中斷四條路跑完都不在
        real_kr, seen_dirs = m._kill_run, []

        def fake_kr(how):
            def run(cmd, cwd, timeout, keep_re=None, extra_env=None):
                d = extra_env["VSTestResultsDirectory"]
                seen_dirs.append((how, d, _os_mod.path.isdir(d), keep_re))
                Path(d, "r.trx").write_text("<TestRun />", encoding="utf-8")
                if how == "例外":
                    raise RuntimeError("boom")
                if how == "中斷":
                    raise KeyboardInterrupt
                return (None, "", 1.0, True) if how == "逾時" else (0, "ok", 1.0, False)
            return run
        outs = {}
        try:
            for how in ("正常", "逾時", "例外", "中斷"):
                m._kill_run = fake_kr(how)
                try:
                    outs[how] = m._ChoiceCsRun(m._CHOICE_LANGS["csharp"], None, None, None).run("x", ".", 5.0)
                except (RuntimeError, KeyboardInterrupt) as ex:
                    outs[how] = type(ex).__name__
        finally:
            m._kill_run = real_kr
        tmp_root = _os_mod.path.realpath(tempfile.gettempdir())
        check("S17 結果資料夾:每次新建在系統暫存區(上層資料夾沒給時)、跑的當下存在;正常、逾時、丟例外、被中斷四條路跑完都刪掉了",
              [h for h, _d, _e, _k in seen_dirs] == ["正常", "逾時", "例外", "中斷"] and len({d for _h, d, _e, _k in seen_dirs}) == 4
              and all(e and _os_mod.path.realpath(d).startswith(tmp_root + _os_mod.sep) and not _os_mod.path.exists(d) for _h, d, e, _k in seen_dirs),
              str(seen_dirs))
        check("S17 同上:正常那次讀了結果(1 份可解析、0 筆);逾時那次不讀結果;例外與中斷照樣往外丟",
              outs["正常"][4] == {"files": 1, "rows": [], "ran": 0, "skipped": 0, "limits": {}} and outs["逾時"][3] is True and outs["逾時"][4] is None
              and outs["例外"] == "RuntimeError" and outs["中斷"] == "KeyboardInterrupt", str(outs))
        check("S12 選擇點的 C# 跑法截斷輸出時保留的錯誤行樣式是語言表那一列的(任何代碼的 `): error `)", all(k == r"\): error " for _h, _d, _e, k in seen_dirs), str(seen_dirs))
        check("S17 _kill_run 收到的額外環境變數就是那六個(工具不帶別的)", all(sorted(c["env"]) == sorted(_CSR_KEYS) for c in b.calls), str([sorted(c["env"]) for c in b.calls]))
        ub = box()
        _rc, _rows, _o, uerr = _csr_gk(root, fake, ub, _csr_recipes((1,)), env={"DOTNET_GCHeapHardLimit": "C0000000"})
        ulog = ub.log()
        check("S17 使用者環境已設 DOTNET_GCHeapHardLimit=C0000000:暖身、基準、壞法的子程序看到的都是使用者的值(工具不蓋),其餘四個固定值照帶(代碼審 r2 m1)",
              len(ulog) >= 3 and all(e["env"]["DOTNET_GCHeapHardLimit"] == "C0000000"
                                     and all(e["env"][k] == v for k, v in _CSR_FIXED.items() if k != "DOTNET_GCHeapHardLimit") for e in ulog),
              f"{[e['env'] for e in ulog]}\n{uerr[-300:]}")
        tos = [c["timeout"] for c in b.calls]
        check("S17 暖身 40 秒、基準 2 秒、下限 20 秒、期限還很遠 → 第一條指令的壞法逾時 40 秒(基準耗時不含暖身那一次:含的話是 5 × 42 = 210)",
              len(tos) == 5 and tos[2] == 40.0, str(tos))
        check("S17 兩條基準指令、暖身在第一條耗時 40 秒;第二條基準 3 秒、下限 20 秒 → 第二條指令的壞法逾時也是 40 秒(暖身耗時整個平台共用)",
              len(tos) == 5 and tos[4] == 40.0, str(tos))
        check("S17 暖身與基準的時間上限是基準的上限(max(600, 下限) = 600 秒;期限還很遠時不被壓小)", tos[0] == tos[1] == tos[3] == 600.0, str(tos))
        check("S17 前置:這一趟兩支測試的壞法都存活(假的測試指令壞法那次離開碼 0、有結果)", [r["verdict"] for r in rows] == ["survived", "survived"], str(rows)[:400])
        # ── 期限壓小逾時 ──
        for left, lo, hi, what in ((30.0, 25.0, 30.0, "期限還剩 30 秒 → 壞法逾時 30 秒(跟剩餘時間取小;實際略少於 30,因為前面幾次呼叫花掉一點)"),
                                   (0.2, 1.0, 1.0, "期限只剩 0.2 秒 → 1 秒")):
            b = box()
            _csr_gk(root, fake, b, _csr_recipes((1,)), env={"LUMOS_KILL_TIMEOUT_FLOOR": "20"}, left=left, patch={"_kill_run": b.spy(m, elapsed=[40.0, 2.0, 0.1])})
            tos = [c["timeout"] for c in b.calls]
            check(f"S17 暖身 40 秒、基準 2 秒、下限 20 秒、{what}", len(tos) == 3 and lo <= tos[2] <= hi, str(tos))
        b = box()
        _csr_gk(root, fake, b, _csr_recipes((1,)), env={"LUMOS_KILL_TIMEOUT_FLOOR": "20"}, patch={"_kill_run": b.spy(m, elapsed=[40.0, 2.0, 0.1])})
        check("S17 同樣的數字、沒有傳期限 → 壞法逾時 40 秒", [c["timeout"] for c in b.calls][2:] == [40.0], str([c["timeout"] for c in b.calls]))
        b = box()
        _csr_gk(root, fake, b, _csr_recipes((1,)), env={"LUMOS_KILL_TIMEOUT_FLOOR": "20"}, left=1000.0, patch={"_kill_run": b.spy(m, elapsed=[3.0, 2.0, 0.1])})
        check("S17 暖身 3 秒、基準 2 秒、下限 20 秒 → 壞法逾時 20 秒", [c["timeout"] for c in b.calls][2:] == [20.0], str([c["timeout"] for c in b.calls]))
        # ── 暖身沒過:只有那一條記基準不綠、不再跑基準;下一條再當暖身 ──
        two = _csr_recipes((1,), ("alphaCase", "bravoCase"))
        for label, beh, to in (("離開碼 1", {"alphaCase": {"base": [{"rc": 1, "out": "boom"}]}}, ()),
                               ("離開碼 0 但沒有結果(結果資料夾是空的)", {"alphaCase": {"base": [{"notrx": True}]}}, ()),
                               ("超過時間上限", {}, (0,))):
            b = box(beh)
            rc, rows, _o, err = _csr_gk(root, fake, b, two, patch={"_kill_run": b.spy(m, timed_out=to)})
            cmds = [("alphaCase" if "alphaCase" in c["cmd"] else "bravoCase") for c in b.calls]
            byt = {r["test"]: r for r in rows}
            check(f"S17 第一條基準指令的暖身{label}、第二條的暖身過 → 第一條只被叫 1 次;第二條被叫 3 次(暖身、基準、壞法),它的壞法照跑",
                  cmds == ["alphaCase", "bravoCase", "bravoCase", "bravoCase"] and byt.get("bravoCase", {}).get("verdict") == "survived", f"{cmds} {str(rows)[:300]}\n{err[-300:]}")
            check(f"S17 同上({label}):第一條那支測試的列是基準不綠(abort)", byt.get("alphaCase", {}).get("verdict") == "abort"
                  and "baseline 非綠" in byt["alphaCase"]["detail"], str(byt.get("alphaCase"))[:300])
            if "沒有結果" in label:
                check("S17 暖身離開碼 0 但沒有結果 → 基準不綠的原因另含沒有讀到任何測試結果那一段",
                      all(p in byt["alphaCase"]["detail"] + byt["alphaCase"]["fail_excerpt"] for p in _CSR_NO_RESULT_PARTS), str(byt["alphaCase"])[:500])
        one_clause = "- [S1] 當使用者開啟頁面,系統 應 顯示輸入框 [test:alphaCase]\n"
        root1, fake1 = _csr_repo(2, clauses=one_clause)
        roots += [root1, fake1]
        for label, ent in (("離開碼 1", {"rc": 1, "out": "boom"}), ("離開碼 0 但沒有結果", {"notrx": True})):
            b = box({"alphaCase": {"base": [ent]}})
            rc, out, err = _csr_ck(root1, fake1, b, no_merge=True)
            evs = _ck_gov(root1, kind="choice-kill")[-2:]
            check(f"S17 暖身{label}(跑壞法的指令、兩個壞法都用這條基準指令)→ 測試指令只被叫 1 次,用它的壞法各記一筆跑不出結果、原因是基準不綠沒跑",
                  len(b.log()) == 1 and [e["verdict"] for e in evs] == ["no_result", "no_result"] and all(e["reason"].startswith("基準不綠沒跑") for e in evs),
                  f"rc={rc} {len(b.log())} {str(evs)[:500]}\n{out[-300:]}\n{err[-300:]}")
            if "沒有結果" in label:
                check("S17 同上:沒有結果時原因另帶沒有讀到任何測試結果", all("沒有讀到任何測試結果" in e["reason"] for e in evs), str([e["reason"] for e in evs]))
        # ── 開跑前印的逾時說明 ──
        b = box({"alphaCase": {"mut": {"1": {"rc": 1, "trx": [[["Shop.T", "alphaCase", "Failed"]]]}}}})
        rc, out, err = _csr_ck(root1, fake1, b, no_merge=True, only=[f"{_CS_MAIN}:7"])
        head = next((ln for ln in out.splitlines() if ln.startswith("choice-kill:")), "")
        check("S17 跑壞法的指令開跑前印的逾時說明(會用到選擇點的 C# 跑法、有總時限)→ 含「基準耗時的 5 倍、至少 3 秒,再跟暖身那次的耗時取大」與「不超過剩下的總時限」",
              "基準耗時的 5 倍、至少 3 秒,再跟暖身那次的耗時取大" in head and "不超過剩下的總時限" in head, head)
        ev = _ck_gov(root1, kind="choice-kill")[-1]
        check("S17 跑壞法的指令走選擇點的 C# 跑法:綁定的測試在結果檔裡失敗 → 殺掉(killed by alphaCase)", ev["verdict"] == "killed" and ev.get("killing_test") == "csharp-xunit:alphaCase",
              f"rc={rc} {ev.get('killing_test')!r} {str(ev)[:300]}\n{out[-300:]}")
        log = b.log()
        check("S17 跑壞法的指令:暖身、基準、壞法三次子程序的環境都含那六個變數", len(log) == 3 and [bool(e["mut"]) for e in log] == [False, False, True]
              and all({k: e["env"][k] for k in _CSR_FIXED} == _CSR_FIXED and e["dir"] for e in log), str(log)[:500])
        kroot, kfake = _ck_repo(1, {"alphaCase": {}})
        roots += [kroot, kfake]
        r = _ck_run(kroot, kfake, "--no-merge", floor="20")
        check("S17 只跑 Kotlin 平台時開跑前那一行跟改動前逐字相同",
              "choice-kill:1 個壞法 × 最多 2 支測試(基準每條測試指令只跑一次、最長 600 秒;壞法最長基準耗時的 5 倍、至少 20 秒;總時限 1800 秒,到了就停在配方之間)" in r.stdout,
              r.stdout[:400])
        seen_kw = []

        def fake_gk(env, node, **kw):
            seen_kw.append(kw)
            kw["result_out"]["rows"] = [{"verdict": "killed", "weak": False, "detail": "", "weak_why": [], "fail_excerpt": ""}]
            return 0
        vault = Path(root) / _KSP_V
        (got, out, _e, _f) = _cs_run(root, fake, lambda mm: mm._situation_rule_kill(mm.Env(vault), "Projects/選擇_計劃.md", "S9", "alphaCase", _CS_MAIN, "a1 > b1", "a1 >= b1", 20.0),
                                     patch={"cmd_guard_kill": fake_gk})
        check("S17 人裁指定選擇點、C# 平台:開跑前印的逾時說明含「跟暖身那次的耗時取大」,呼叫執行核心時傳選擇點跑法為真、不傳期限",
              "基準耗時的 5 倍、至少 20 秒,再跟暖身那次的耗時取大" in out and "不超過剩下的總時限" not in out and len(seen_kw) == 1
              and seen_kw[0].get("choice_run") is True and seen_kw[0].get("deadline") is None, f"{out} {[sorted(k) for k in seen_kw]}")
        seen_kw.clear()
        kvault = Path(kroot) / _KSP_V
        (got, out, _e) = _ckm_inproc(kroot, kfake, lambda mm: (setattr(mm, "cmd_guard_kill", fake_gk),
                                                                mm._situation_rule_kill(mm.Env(kvault), "Projects/選擇_計劃.md", "S9", "alphaCase", _CHOICE_MAIN, "a", "b", 20.0))[1])
        m.cmd_guard_kill = _CSR_REAL["gk"]
        check("S17 同一句在 Kotlin 平台跟改動前逐字相同",
              "殺傷力驗證開跑:隔離工作樹裡基準跑一次、套壞法再跑一次(基準每次最長 600 秒,壞法最長基準耗時的 5 倍、至少 20 秒);"
              "Android 專案的 Gradle 可能十幾分鐘,超過對話裡跑指令的上限,建議放背景跑" in out, out)
        # 人裁那條路真的跑一次:暖身、基準、壞法的環境
        b = box({"alphaCase": {"mut": {"1": {"rc": 1, "trx": [[["Shop.T", "alphaCase", "Failed"]]]}}}})
        (got, out, err, _f) = _cs_run(root, fake, lambda mm: mm._situation_rule_kill(mm.Env(vault), "Projects/選擇_計劃.md", "S9", "alphaCase", _CS_MAIN, "a1 > b1", "a1 >= b1", 3.0),
                                      env=b.env())
        log = b.log()
        check("S17 人裁指定選擇點跑 C# 平台的暖身、基準與壞法 → 子程序環境含同樣六個變數;結果檔裡綁定的測試失敗 → 沒有弱證據的 killed",
              len(log) == 3 and all({k: e["env"][k] for k in _CSR_FIXED} == _CSR_FIXED and e["dir"] for e in log) and got[1] is None
              and got[0]["verdict"] == "killed" and not got[0]["weak"], f"{got} {str(log)[:300]}\n{err[-300:]}")
        # ── 被期限壓小的上限截斷:記成沒跑 ──
        b = box({"alphaCase": {"base": [{"sleep": 60}]}})
        n0 = len(_ck_gov(root1, kind="choice-kill"))
        t0 = _time_slow.monotonic()
        rc, out, err = _csr_ck(root1, fake1, b, no_merge=True, max_seconds=4.0)
        took = _time_slow.monotonic() - t0
        check("S17 期限只剩幾秒、暖身要跑 60 秒(帶 --no-merge)→ 暖身在期限被截斷(沒等 60 秒);記成沒跑:沒有新事件、回報算進還沒跑、帳上沒有基準不綠",
              # wall-ok 逾時 正常8 壞了60:暖身沒照期限截斷會睡滿 60 秒
              took < 30 and len(_ck_gov(root1, kind="choice-kill")) == n0 and "還有 1 個沒跑" in out and "這次跑 0 個" in out and "基準不綠" not in out and rc == 2,
              f"rc={rc} took={took:.1f}\n{out[-500:]}\n{err[-300:]}")
        check("S17 同上:被截斷的那一次是暖身(測試指令只被叫 1 次)", len(b.log()) == 1, str(b.log())[:300])
        b = box({"alphaCase": {"mut": {"1": {"sleep": 90}, "2": {"sleep": 90}}}})
        t0 = _time_slow.monotonic()
        rc, out, err = _csr_ck(root1, fake1, b, max_seconds=5.0, env={"LUMOS_KILL_TIMEOUT_FLOOR": "60"})
        took = _time_slow.monotonic() - t0
        check("S17 暖身已過、期限只剩幾秒、某個壞法掛住(逾時下限 60 秒)→ 那個壞法在期限被截斷(沒等 60 秒);記成沒跑(不記逾時、沒有壞法事件),算進還沒跑",
              # wall-ok 逾時 正常8 壞了60:沒照期限截斷會等到逾時下限 60 秒(壞法睡 90 秒)
              took < 30 and len(_ck_gov(root1, kind="choice-kill")) == n0 and "還有 1 個沒跑" in out and "這次跑 0 個" in out and "逾時" not in out,
              f"rc={rc} took={took:.1f}\n{out[-500:]}\n{err[-300:]}")
        # ── 開關沒開:一般的破壞測試指令、沒有設定檔、Kotlin 平台、合約測試閘 ──
        b = box({"alphaCase": {"mut": {"1": {"rc": 1, "out": "alphaCase FAILED: 結果不對"}}}})
        rc, rows, _o, err = _csr_gk(root, fake, b, _csr_recipes((1,)), choice_run=False, hooks=False, env={"LUMOS_KILL_TIMEOUT_FLOOR": "20"},
                                    patch={"_kill_run": b.spy(m, elapsed=[2.0, 0.1])})
        log = b.log()
        check("S17 宣告了 csharp-xunit 的專案跑一般的破壞測試指令(不傳選擇點跑法):基準指令只跑 1 次、壞法逾時 20 秒(現有算法)、環境沒有那六個變數",
              [bool(e["mut"]) for e in log] == [False, True] and [c["timeout"] for c in b.calls] == [600.0, 20.0] and all(not c["env"] for c in b.calls)
              and all(e["env"] == {k: None for k in _CSR_KEYS} for e in log), f"{[c['timeout'] for c in b.calls]} {str(log)[:400]}\n{err[-300:]}")
        check("S15 同上:歸因照改動前在整段輸出裡找名字(不讀結果檔)→ killed、離開碼 0", rc == 0 and [r["verdict"] for r in rows] == ["killed"], f"rc={rc} {rows}")
        nroot, nfake = _csr_repo(1, config={"test": {"run_cmd": "{python} tests/run.py {method}"}})
        roots += [nroot, nfake]
        for label, cr in (("跑一般 guard kill", False), ("直接呼叫執行核心並傳選擇點跑法為真", True)):
            b = box({"alphaCase": {"mut": {"1": {"rc": 1, "out": "alphaCase FAILED: 結果不對", "notrx": True}}}})
            rc, rows, _o, err = _csr_gk(nroot, nfake, b, _csr_recipes((1,)), choice_run=cr, hooks=False, env={"LUMOS_KILL_TIMEOUT_FLOOR": "20"},
                                        patch={"_kill_run": b.spy(m, elapsed=[2.0, 0.1])})
            log = b.log()
            check(f"S17 沒有設定檔宣告、只寫 test.run_cmd 的專案(平台是預設的 csharp-xunit){label}:基準只跑 1 次、壞法逾時 20 秒、環境沒有那六個變數、照現有歸因(killed)",
                  [bool(e["mut"]) for e in log] == [False, True] and [c["timeout"] for c in b.calls] == [600.0, 20.0] and all(not c["env"] for c in b.calls)
                  and all(e["env"] == {k: None for k in _CSR_KEYS} for e in log) and [r["verdict"] for r in rows] == ["killed"],
                  f"{[c['timeout'] for c in b.calls]} {str(log)[:300]} {rows}\n{err[-300:]}")
        b = box()
        calls = []
        real_run = m._kill_run

        def kspy(cmd, cwd, timeout, *a, **kw):
            calls.append({"timeout": timeout, "env": dict(kw.get("extra_env") or {})})
            rc_, tail, _el, to = real_run(cmd, cwd, timeout, *a, **kw)
            return rc_, tail, [2.0, 0.1][min(len(calls) - 1, 1)], to
        klog = b.tmp / "k.log"
        (rc, _o, err) = _ckm_inproc(kroot, kfake, lambda mm: (setattr(mm, "_kill_run", kspy),
                                                             mm.cmd_guard_kill(mm.Env(kvault), "Projects/選擇_計劃", recipes_override=_csr_recipes((1,), kt=True),
                                                                               source="choice-kill", stop_group_on=mm._CHOICE_STOP_ON, on_row=lambda r: None,
                                                                               choice_run=True, deadline=_time_slow.monotonic() + 1000))[1], log=klog, floor="20")
        m._kill_run = _CSR_REAL["run"]
        check("S17 跑 Kotlin 平台的壞法(傳了選擇點跑法、基準 2 秒、下限 20 秒):子程序環境沒有這六個變數;基準只跑一次;逾時 20 秒(現有算法,不取暖身耗時)",
              [c["timeout"] for c in calls] == [600.0, 20.0] and all(not c["env"] for c in calls) and [ln[1] for ln in _ck_log(klog)] == ["base", "1"],
              f"{calls} {_ck_log(klog)}\n{err[-300:]}")
        # 合約測試閘跑 C# 平台那一項拿掉了:它從「C# 綁定測試讀結果檔」起也帶這幾個環境變數、每次跑建結果夾(跟選擇點這邊共用 _cs_trx_run),
        # 不再是「照改動前」(它帶其中五個、不帶記憶體上限);那邊的行為由 t_bound_tests_cs_result_dir_per_run 守(Projects/CSharp綁定測試讀結果檔_計劃 範圍 2)
        check("S17 kill-add 的試跑、感染觀測另叫的那一次不打開開關(只有跑壞法的指令判壞法那兩處——整批、編不過改試下一種——與人裁那一處傳選擇點跑法)",
              "choice_run" not in inspect.getsource(m._kill_add_try) and inspect.getsource(m._ChoiceKillRun.run).count("choice_run=True") == 1
              and inspect.getsource(m._ChoiceKillRun._cs_next).count("choice_run=True") == 1   # C# 編不過改試下一種:同樣是判壞法
              and inspect.getsource(m._situation_rule_kill).count("choice_run=True") == 1
              and len(__import__("re").findall(r"(?m)^[^#\n]*\bcmd_guard_kill\([^\n]*(?:\n[^\n]*){0,3}?choice_run=True", inspect.getsource(m))) == 3, "")
    finally:
        m.cmd_guard_kill, m._kill_run = _CSR_REAL.get("gk", m.cmd_guard_kill), _CSR_REAL.get("run", m._kill_run)
        for b in boxes:
            b.close()
        _ck_cleanup(*roots)


_CSR_REAL = {}


def _csr_real_init():
    """記下行程內模組原本的 cmd_guard_kill、_kill_run(用 setattr 換掉的測試收尾時放回)。"""
    m = _load_lumos_inproc()
    _CSR_REAL.setdefault("gk", m.cmd_guard_kill)
    _CSR_REAL.setdefault("run", m._kill_run)


def t_cs_choice_attribution():
    """[CSharp選擇點回指 S15] 選擇點的 C# 跑法讀結果檔歸因:比類別全名與方法名(不讀主控台文字)。只綁方法名要方法名相等;綁 類別.方法 另要類別全名
    用 . 與 + 切段後尾端幾段等於綁定名的類別段;參數化任一筆失敗算失敗;Error、Timeout、Aborted 算失敗、NotExecuted 不算;只綁方法名而基準那次
    同名跑到兩個以上類別一律弱證據;沒有可解析的結果檔或合計 0 筆記跑不出結果(原因列出幾種可能);編不過優先於沒有結果。條款綁 類別.方法(含中文方法名)
    在 C# 平台判成 bound。開關沒開與 Kotlin 平台照改動前在輸出裡找名字。判準來源:計劃預期值表 S15 各列與編排者補充(全部被跳過算沒有結果)。
    翻紅釘:子字串比 → Total_Negative 那幾條紅;不比類別段 → PaymentTests 那條紅;不看基準同名 → 同名那條紅;看離開碼判綠 → 0 筆那幾條紅。"""
    m = _load_lumos_inproc()
    roots, boxes = [], []
    P, F = "Passed", "Failed"
    j = lambda *a, **k: _csr_judge(m, *a, **k)
    try:
        two = [[("Shop.OrderTests", "Total", P), ("Shop.OrderTests", "Total_Negative", F)]]
        v = j("Total", two)
        check("S15 綁定 Total;結果檔有(Shop.OrderTests,Total,Passed)、(Shop.OrderTests,Total_Negative,Failed)、離開碼 1 → 不算殺掉;沒有歸因的弱證據",
              v[0] == "killed_unattributed" and not v[2], str(v))
        v = j("OrderTests.Total", two)
        check("S15 綁定 OrderTests.Total;結果檔同上 → 不算殺掉;沒有歸因的弱證據(方法名不相等)", v[0] == "killed_unattributed", str(v))
        v = j("Total", two, out="  Failed Total is negative [2 ms]\n  Error Message:\n   Assert.Equal() Failure\n")
        check("S15 綁定 Total;Total_Negative 帶自訂顯示名稱 Total is negative(主控台印的名字以 Total 開頭)→ 弱證據(比的是方法名)", v[0] == "killed_unattributed", str(v))
        hit = [[("Shop.OrderTests", "Total", F)]]
        check("S15 綁定 Total;基準那次只有一個類別跑到 Total;壞法那次(Shop.OrderTests,Total,Failed)→ 殺掉",
              j("Total", hit, base=[[("Shop.OrderTests", "Total", P)]])[0] == "killed", str(j("Total", hit, base=[[("Shop.OrderTests", "Total", P)]])))
        check("S15 綁定 OrderTests.Total 與 Shop.OrderTests.Total;結果檔有(Shop.OrderTests,Total,Failed)→ 兩種都殺掉",
              j("OrderTests.Total", hit)[0] == "killed" and j("Shop.OrderTests.Total", hit)[0] == "killed", f"{j('OrderTests.Total', hit)} {j('Shop.OrderTests.Total', hit)}")
        nested = [[("Shop.OrderTests+Nested", "Total", F)]]
        check("S15 綁定 Nested.Total;結果檔有(Shop.OrderTests+Nested,Total,Failed)→ 殺掉;綁 OrderTests.Nested.Total 也算",
              j("Nested.Total", nested)[0] == "killed" and j("OrderTests.Nested.Total", nested)[0] == "killed", f"{j('Nested.Total', nested)}")
        check("S15 綁定 OrderTests.Total;結果檔同上(巢狀類別)→ 弱證據(尾端那一段是 Nested,不是 OrderTests)", j("OrderTests.Total", nested)[0] == "killed_unattributed",
              str(j("OrderTests.Total", nested)))
        zh = [[("Shop.OrderTests", "計算總額", F)]]
        check("S15 綁定 計算總額 與 OrderTests.計算總額;結果檔有(Shop.OrderTests,計算總額,Failed)→ 兩種都殺掉",
              j("計算總額", zh)[0] == "killed" and j("OrderTests.計算總額", zh)[0] == "killed", f"{j('計算總額', zh)} {j('OrderTests.計算總額', zh)}")
        check("S15 綁定 G;失敗的那筆在泛型類別裡(類別全名帶泛型的後綴)、方法名 G → 殺掉", j("G", [[("Shop.Box`1", "G", F)]])[0] == "killed", str(j("G", [[("Shop.Box`1", "G", F)]])))
        check("S15 綁定 Th;參數化測試,結果檔有兩筆(Shop.OrderTests,Th):一筆 Passed、一筆 Failed → 殺掉",
              j("Th", [[("Shop.OrderTests", "Th", P), ("Shop.OrderTests", "Th", F)]])[0] == "killed", "")
        for oc in ("Aborted", "Timeout", "Error"):
            check(f"S15 綁定 Total;結果檔有(Shop.OrderTests,Total,{oc})→ 算失敗的結果 → 殺掉", j("Total", [[("Shop.OrderTests", "Total", oc)]])[0] == "killed",
                  str(j("Total", [[("Shop.OrderTests", "Total", oc)]])))
        v = j("Total", [[("Shop.OrderTests", "Total", "NotExecuted"), ("Shop.OrderTests", "Other", P)]])
        check("S15 綁定 Total;離開碼 1,結果檔只有(Total,NotExecuted)與(Other,Passed)→ 不算殺掉:綁定的那支被跳過,記跑不出結果(第二次找錯 M1 起;原本是弱證據)",
              v[0] == "error" and "綁定的測試沒有被執行" in v[1], str(v))
        base2 = [[("TestsA.OrderTests", "Total", P)], [("TestsB.PaymentTests", "Total", P)]]
        pay = [[("TestsB.PaymentTests", "Total", F)]]
        v = j("Total", pay, base=base2)
        check("S15 綁定 Total;基準那次跑到 TestsA.OrderTests 與 TestsB.PaymentTests 兩個類別的 Total;壞法那次只有(TestsB.PaymentTests,Total,Failed)→ 弱證據;訊息含改綁 `類別.方法`",
              v[0] == "killed_unattributed" and "`類別.方法`" in v[1], str(v))
        v = j("Total", [[("TestsA.OrderTests", "Total", F)]], base=base2)
        check("S15 同上的基準;壞法那次紅的是 TestsA.OrderTests 的 Total(不管紅了哪一個)→ 一律弱證據", v[0] == "killed_unattributed" and "`類別.方法`" in v[1], str(v))
        check("S15 同上的基準;綁定 PaymentTests.Total;壞法那次只有(TestsB.PaymentTests,Total,Failed)→ 殺掉", j("PaymentTests.Total", pay, base=base2)[0] == "killed",
              str(j("PaymentTests.Total", pay, base=base2)))
        check("S15 綁定 OrderTests.Total;壞法那次只有(TestsB.PaymentTests,Total,Failed)→ 不算殺掉;弱證據", j("OrderTests.Total", pay)[0] == "killed_unattributed",
              str(j("OrderTests.Total", pay)))
        # ── 沒有結果 ──
        for label, files, rc in (("離開碼 0、結果資料夾是空的", [], 0), ("結果檔存在但 0 筆結果、離開碼 0", [[]], 0), ("兩份結果檔都 0 筆", [[], []], 0),
                                 ("唯一的 .trx 內容不是合法 XML(寫到一半被砍)", ['<?xml version="1.0"?><TestRun><Results><UnitTestResult testId="t0" outc'], 0),
                                 ("離開碼 1、0 筆(測試主機當掉)", [[]], 1)):
            v = j("Total", files, rc=rc, out="No test matches the given testcase filter `FullyQualifiedName~Total`")
            check(f"S15 壞法那次{label} → 跑不出結果(錯誤類判定,不是存活也不是殺掉);原因含沒有讀到任何測試結果與幾種可能;沒有丟例外",
                  v[0] == "error" and all(p in v[1] for p in _CSR_NO_RESULT_PARTS), str(v))
        v = j("Total", [[("Shop.SkipTests", "Total", "NotExecuted")]], rc=0)
        check("補充(編排者):一次跑下來所有結果都是 NotExecuted(被跳過)、離開碼 0 → 跑不出結果,原因多列綁定的測試被跳過那一項(不是存活)",
              v[0] == "error" and "綁定的測試被跳過" in v[1] and "SkippableFact" in v[1], str(v))
        v = j("Total", [[("Shop.OrderTests", "Total", P), ("Shop.SkipTests", "S", "NotExecuted")]], rc=0)
        check("補充:有一筆真的執行過(Passed)加一筆被跳過、離開碼 0 → 照常判(存活)", v[0] == "survived", str(v))
        v = j("Total", [[("Shop.SkipTests", "Total", "NotExecuted"), ("Shop.SkipTests", "Other", "NotExecuted")]], rc=0)
        check("補充:全部被跳過時原因帶被跳過的筆數(這一次有 2 筆結果、全部是被跳過的);一筆結果都沒有時不帶這一句",
              v[1].endswith(";這一次有 2 筆結果、全部是被跳過的") and "全部是被跳過的" not in j("Total", [], rc=0)[1], str(v))
        v = j("Total", [[("Shop.OrderTests", "Total", "NotExecuted"), ("Shop.OrderTests", "Other", P)]], rc=1)
        check("補充:綁定的那支被跳過(NotExecuted)、另一支通過、離開碼 1 → 被跳過不算有結果:跑不出結果(不是殺掉;第二次找錯 M1 起,原本是弱證據)",
              v[0] == "error" and "綁定的測試沒有被執行" in v[1], str(v))
        v = j("Total", [[("Shop.OrderTests", "Total", P), ("Shop.OrderTests", "GrandTotal", F)]], rc=1)
        check("S15 綁定 Total;結果檔裡紅的是 GrandTotal(方法名只是結尾相同)→ 不算殺掉(方法名要整個相等)", v[0] == "killed_unattributed" and "GrandTotal" in v[1], str(v))
        d = _csr_trx_dir([[("A.T", "x", "NotExecuted"), ("A.T", "y", "NotExecuted"), ("A.T", "z", P)]])
        got = m._choice_trx_read(str(d))
        _ksp_sh.rmtree(d, ignore_errors=True)
        check("補充:略過的筆數自己數 UnitTestResult(2 筆 NotExecuted、1 筆執行過)", got["skipped"] == 2 and got["ran"] == 1 and got["files"] == 1, str(got)[:200])
        v = j("Total", [[("TestsA.OrderTests", "Total", P)], []], rc=0)
        check("S15 兩個測試專案:一份結果檔有(TestsA.OrderTests,Total,Passed)、另一份 0 筆;離開碼 0 → 照常判(壞法那次是存活;基準那次是綠)",
              v[0] == "survived" and m._choice_cs_no_result(m._choice_trx_read(str(_csr_tmp_keep(roots, [[("TestsA.OrderTests", "Total", P)], []])))) == "", str(v))
        v = j("Total", [], rc=1, out="/w/src/App/Vm.cs(5,20): error CS0019: Operator '-' cannot be applied\n")
        check("S15 壞法那次輸出有 …Vm.cs(5,20): error CS0019、結果資料夾是空的 → 壞法編不過(優先於沒有結果)", v[2] is True and "壞法編不過" in v[1], str(v))
        zh_out = "  失敗 Shop.OrderTests.Total [3 ms]\n失敗!  - 失敗:     1，通過:     0，略過:     0，總計:     1，持續時間: 3 ms - Shop.Tests.dll (net9.0)\n"
        check("S15 主控台輸出是中文、指令帶 -v q(沒有每支測試的那一行);結果檔有(Shop.OrderTests,Total,Failed);綁定 Total → 殺掉(跟英文完整輸出同一個判定)",
              j("Total", hit, out=zh_out)[0] == j("Total", hit, out="")[0] == j("Total", hit, out="Failed Shop.OrderTests.Total [1 ms]")[0] == "killed", "")
        # ── 讀檔防護:沿用合併快篩讀 JUnit 結果檔那一組上限 ──
        dtd = '<?xml version="1.0"?><!DOCTYPE TestRun [<!ENTITY a "x">]><TestRun><Results><UnitTestResult testId="t0" outcome="Failed" /></Results></TestRun>'
        deep = '<?xml version="1.0"?><TestRun>' + "<a>" * 200 + "</a>" * 200 + '<Results><UnitTestResult testId="t0" outcome="Passed" /></Results></TestRun>'
        for label, files in (("帶 DTD 宣告", [dtd]), ("巢狀過深", [deep])):
            d = _csr_trx_dir(files)
            got = m._choice_trx_read(str(d))
            _ksp_sh.rmtree(d, ignore_errors=True)
            check(f"S15 讀檔防護:{label}的結果檔當作沒有(0 份可解析、0 筆),不丟例外", got["files"] == 0 and got["rows"] == [], str(got)[:200])
        d = _csr_trx_dir([[("A.T", "x", P)], [("A.T", "y", P)]])
        saved = (m._CHOICE_MERGE_FILE_MAX, m._CHOICE_MERGE_TOTAL_MAX, m._SECEV_FACTS_MAX)
        try:
            size = (d / "r0.trx").stat().st_size
            m._CHOICE_MERGE_FILE_MAX = size - 1
            small = m._choice_trx_read(str(d))
            m._CHOICE_MERGE_FILE_MAX, m._CHOICE_MERGE_TOTAL_MAX = saved[0], size + 1
            total = m._choice_trx_read(str(d))
            m._CHOICE_MERGE_TOTAL_MAX, m._SECEV_FACTS_MAX = saved[1], 0
            many = m._choice_trx_read(str(d))
        finally:
            m._CHOICE_MERGE_FILE_MAX, m._CHOICE_MERGE_TOTAL_MAX, m._SECEV_FACTS_MAX = saved
            ok = m._choice_trx_read(str(d))
            _ksp_sh.rmtree(d, ignore_errors=True)
        check("S15 讀檔防護:用的就是合併快篩那一組上限(單檔大小、合計大小、結果筆數各調小一次都當作沒有;放回原值讀得到 2 筆)",
              small["rows"] == [] and total["rows"] == [] and many["rows"] == [] and len(ok["rows"]) == 2 and ok["files"] == 2, f"{small} {total} {many} {ok}")
        d = _csr_trx_dir([[("A.T", "x", P)]])
        (d / "sub").mkdir()
        (d / "r0.trx").rename(d / "sub" / "deep.trx")
        got = m._choice_trx_read(str(d))
        _ksp_sh.rmtree(d, ignore_errors=True)
        check("S15 讀那一次專用資料夾底下所有 .trx(含子資料夾)", got["files"] == 1 and got["rows"] == [("A.T", "x", P)], str(got))
        check("S15 資料夾不存在(指令自己帶 --results-directory 時我們的資料夾沒被建立)→ 0 份、0 筆,不丟例外",
              m._choice_trx_read("/nonexistent-lumos-trx-dir")["files"] == 0, "")
        # ── 經執行核心:基準那次的同名、沒有結果、輸出語系 ──
        root, fake = _csr_repo(1)
        roots += [root, fake]

        def gk(beh, tests, **kw):
            boxes.append(_CsrBox(beh))
            return _csr_gk(root, fake, boxes[-1], _csr_recipes((1,), tests), **kw)
        base_two = [[["TestsA.OrderTests", "Total", P]], [["TestsB.PaymentTests", "Total", P]]]
        rc, rows, _o, err = gk({"Total": {"base": {"trx": base_two}, "mut": {"1": {"rc": 1, "trx": [[["TestsB.PaymentTests", "Total", F]]]}}}}, ("Total",))
        check("S15 經執行核心:綁定 Total、基準那次兩個類別跑到 Total、壞法那次只紅 PaymentTests 的 → 弱證據(killed_unattributed);訊息含改綁 `類別.方法`",
              [r["verdict"] for r in rows] == ["killed_unattributed"] and "`類別.方法`" in rows[0]["detail"] and "`類別.方法`" in rows[0]["fail_excerpt"],
              f"rc={rc} {str(rows)[:500]}\n{err[-300:]}")
        rc, rows, _o, err = gk({"PaymentTests.Total": {"base": {"trx": base_two}, "mut": {"1": {"rc": 1, "trx": [[["TestsB.PaymentTests", "Total", F]]]}}}},
                               ("PaymentTests.Total",))
        check("S15 經執行核心:同上的基準、綁定 PaymentTests.Total → 殺掉(沒有弱證據)", [(r["verdict"], r["weak"]) for r in rows] == [("killed", False)],
              f"rc={rc} {str(rows)[:400]}\n{err[-300:]}")
        one_cls = {"trx": [[["Shop.OrderTests", "Total", P], ["Shop.CartTests", "Adds", P]]]}
        rc, rows, _o, err = gk({"Total": {"base": one_cls, "mut": {"1": {"rc": 1, "out": "CartTests: Assert.Equal(order.Total, 3)", "trx": [[["Shop.OrderTests", "Total", F]]]}}}},
                               ("Total",))
        check("S15 綁定 Total;另一支 CartTests 的斷言寫了 order.Total(只是引用),基準那次只有 Shop.OrderTests 一個類別跑到 Total → 殺掉(同名看真的跑到的測試)",
              [(r["verdict"], r["weak"]) for r in rows] == [("killed", False)], f"rc={rc} {str(rows)[:400]}\n{err[-300:]}")
        rc, rows, _o, err = gk({"Total": {"mut": {"1": {"rc": 0, "notrx": True, "out": "No test matches the given testcase filter"}}}}, ("Total",))
        check("S15 經執行核心:壞法那次離開碼 0、結果資料夾是空的 → 錯誤類判定(不是存活);原因含沒有讀到任何測試結果與幾種可能",
              [r["verdict"] for r in rows] == ["error"] and all(p in rows[0]["detail"] for p in _CSR_NO_RESULT_PARTS), f"rc={rc} {str(rows)[:500]}\n{err[-300:]}")
        rc, rows, _o, err = gk({"Total": {"base": [{}, {"notrx": True}]}}, ("Total",))
        check("S15 經執行核心:暖身過了、基準那次離開碼 0 但結果資料夾是空的 → 基準不綠(abort;不套壞法),原因含沒有讀到任何測試結果與幾種可能",
              [r["verdict"] for r in rows] == ["abort"] and all(p in rows[0]["detail"] for p in _CSR_NO_RESULT_PARTS) and len(boxes[-1].log()) == 2,
              f"rc={rc} {str(rows)[:500]} {len(boxes[-1].log())}\n{err[-300:]}")
        rc, rows, _o, err = gk({"Total": {"mut": {"1": {"rc": 1, "out": "Total_Negative FAILED\nTotal [FAIL]",
                                                         "trx": [[["Shop.OrderTests", "Total", P], ["Shop.OrderTests", "Total_Negative", F]]]}}}}, ("Total",))
        check("S15 經執行核心:輸出裡有綁定的名字與失敗字樣、但結果檔裡紅的是 Total_Negative → 弱證據(不讀主控台文字)", [r["verdict"] for r in rows] == ["killed_unattributed"],
              f"rc={rc} {str(rows)[:400]}")
        # 跑壞法的指令:沒有結果的壞法記跑不出結果
        boxes.append(_CsrBox({"alphaCase": {"mut": {"1": {"rc": 0, "notrx": True}}}, "bravoCase": {"mut": {"1": {"rc": 0, "notrx": True}}}}))
        rc, out, err = _csr_ck(root, fake, boxes[-1], no_merge=True)
        evs = _ck_gov(root, kind="choice-kill")
        check("S15 跑壞法的指令:壞法那次離開碼 0、沒有結果 → 那個壞法記跑不出結果(不是存活);原因含沒有讀到任何測試結果",
              len(evs) == 1 and evs[0]["verdict"] == "no_result" and "沒有讀到任何測試結果" in evs[0]["reason"] and rc == 2, f"rc={rc} {str(evs)[:400]}\n{out[-300:]}")
        # ── 條款的綁定狀態(真的測試索引)──
        dot = _cs_repo({_CS_MAIN: _cs_cmp(1)[0]}, config=_CS_BOTH, base={
            "src/App.Tests/OrderTests.cs": "using Xunit;\n\npublic class OrderTests\n{\n    [Fact]\n    public void Total() { }\n\n    [Fact]\n    public void 計算總額() { }\n}\n"})
        roots.append(dot)

        def via_index(mm):
            _pd, sp, df, mf, hf, _lo = mm._platform_test_index(Path(dot))
            return [mm._classify_one(f"x [test:{t}]", sp, df, mf, hf) for t in ("api:OrderTests.Total", "api:OrderTests.計算總額", "api:計算總額", "api:OrderTests.沒有這支",
                                                                                "android:OrderTests.total")]
        (cls, _o, _e, _f) = _cs_run(dot, fake, via_index)
        check("S15 條款的測試綁定名寫 OrderTests.Total,C# 測試檔裡有方法 Total → 綁定狀態是 bound(real,不是懸空)", cls[0] == "real", str(cls))
        check("S15 條款的測試綁定名寫 OrderTests.計算總額(或只寫 計算總額),C# 測試檔裡有方法 計算總額 → bound", cls[1] == "real" and cls[2] == "real", str(cls))
        check("S15 對照:C# 測試檔裡沒有的方法照舊是懸空;Kotlin 平台的 OrderTests.total 跟改動前相同(整串比、懸空)", cls[3] == "dangling" and cls[4] == "dangling", str(cls))
        check("S15 測試方法名樣式:名字段容許非 ASCII 開頭(計算總額),數字開頭照舊不收",
              m.TEST_METHOD_RE.findall("[Fact]\npublic void 計算總額() { }\n[Fact]\npublic void Total() { }\n[Fact]\npublic void 9x() { }") == ["計算總額", "Total"],
              str(m.TEST_METHOD_RE.findall("[Fact]\npublic void 計算總額() { }")))
        f = m._test_ref_method
        check("S15 Kotlin 平台,綁定名 OrderTests.total 與句子名 returns 1.5 when empty:合約測試閘的分類與找守的測試所在檔兩處取方法段跟改動前相同",
              f("OrderTests.total", "kotlin-junit") == "total" and f("returns 1.5 when empty", "kotlin-junit") == "returns 1.5 when empty"
              and f("OrderTests.total", "kotlin-junit", dotted=False) == "OrderTests.total", "")
        # ── Kotlin 平台與開關沒開:照改動前在輸出裡找名字(子字串)──
        kroot, kfake = _ck_repo(1, {"alpha": {"kill": []}})
        roots += [kroot, kfake]
        (Path(kroot) / "tests" / "run.py").write_text(
            "import re, sys\nsrc = open('app/src/main/java/x/Vm.kt', encoding='utf-8').read()\n"
            "if re.search(r'a1 !== b1', src):\n    print('alphaBeta FAILED'); sys.exit(1)\nprint('ok')\n", encoding="utf-8")
        subprocess.run(["git", "commit", "-qam", "runner"], cwd=kroot, capture_output=True, check=False)
        krows = []
        (rc, _o, err) = _ckm_inproc(kroot, kfake, lambda mm: mm.cmd_guard_kill(mm.Env(Path(kroot) / _KSP_V), "Projects/選擇_計劃", recipes_override=_csr_recipes((1,), ("alpha",), kt=True),
                                                                              source="choice-kill", stop_group_on=mm._CHOICE_STOP_ON, on_row=krows.append, choice_run=True))
        check("S15 Kotlin 平台、綁定 alpha;輸出有 alphaBeta FAILED → 跟改動前相同(子字串比對,算命中:killed)", [r["verdict"] for r in krows] == ["killed"],
              f"rc={rc} {krows}\n{err[-300:]}")
    finally:
        for b in boxes:
            b.close()
        _ck_cleanup(*roots)


def _csr_tmp_keep(roots, files):
    d = _csr_trx_dir(files)
    roots.append(d)
    return d


def t_cs_choice_compile_fallback():
    """[CSharp選擇點回指 S12] 選擇點的 C# 跑法:壞版輸出有一行 `….cs(行,欄): error <任何代碼>` 就判壞法編不過(跑不出結果、同組停、不算殺掉),
    優先於結果檔裡的失敗與「沒有結果」;不帶 .cs 位置的 error MSB/NETSDK 不算(落到沒有結果);錯誤行落在被截掉的中段也判得到;記成壞法編不過的行
    推送前照跑不出結果要人處置。Kotlin 平台與一般的破壞測試指令照改動前。判準來源:計劃預期值表 S12 各列。
    翻紅釘:只認 error CS → IDE0005 那條紅;看到 error 就算 → MSB 那兩條紅;先歸因再看編不過 → 結果檔有失敗那條紅;沒帶保留樣式 → 300KB 那條紅。"""
    m = _load_lumos_inproc()
    roots, boxes = [], []
    F = "Failed"
    cs_err = "/w/src/App/Vm.cs(5,20): error CS0019: Operator '-' cannot be applied to operands of type 'string' and 'int'"
    j = lambda *a, **k: _csr_judge(m, *a, **k)
    try:
        v = j("alphaCase", [], rc=1, out=cs_err + "\n")
        check("S12 壞版輸出只有 /w/src/App/Vm.cs(5,20): error CS0019: …(沒有 Build FAILED)、離開碼 1 → 壞法編不過(不是殺掉、不是沒有結果)",
              v[2] is True and v[0] != "killed" and v[1].startswith("壞法編不過"), str(v))
        v = j("alphaCase", [[("Shop.T", "alphaCase", F)]], rc=1, out="Failed alphaCase\n" + cs_err + "\n")
        check("S12 結果檔有(Shop.T,alphaCase,Failed),輸出另有一行 Vm.cs(5,20): error CS0019 → 壞法編不過(不是殺掉)", v[2] is True and v[0] != "killed", str(v))
        v = j("alphaCase", [], rc=1, out="    /w/My App/Vm.cs(5,20): error IDE0005: Using directive is unnecessary.\n")
        check("S12 行首有空白、路徑含空白、分析器代碼 IDE0005 → 壞法編不過", v[2] is True, str(v))
        check("S12 分析器代碼 CA1822 一樣算", j("alphaCase", [], rc=1, out="src/A.cs(1,2): error CA1822: Mark members as static\n")[2] is True, "")
        for label, out in (("error MSB3027: Could not copy …", "MSBUILD : error MSB3027: Could not copy \"obj/x.dll\" to \"bin/x.dll\". Exceeded retry count of 10.\n"),
                           ("error NETSDK1004: Assets file … not found", ("/usr/share/dotnet/sdk/9.0.1/Microsoft.PackageDependencyResolution.targets(266,5): "
                                                                         "error NETSDK1004: Assets file '/w/obj/project.assets.json' not found. [/w/App.csproj]\n"))):
            v = j("alphaCase", [], rc=1, out=out)
            check(f"S12 壞版輸出只有 {label}、離開碼 1、結果資料夾是空的 → 不是壞法編不過;沒有結果 → 跑不出結果(原因是沒有讀到任何測試結果)",
                  v[2] is False and v[0] == "error" and "沒有讀到任何測試結果" in v[1], str(v))
        check("S12 警告行(warning CS0168)與測試的堆疊行(LabelsTests.cs(44,0): at …)不算錯誤行",
              j("alphaCase", [[("Shop.T", "alphaCase", F)]], rc=1, out="/w/A.cs(3,9): warning CS0168: unused\n  /w/T/LabelsTests.cs(44,0): at Shop.T.alphaCase()\n")[:1] == ("killed",), "")
        root, fake = _csr_repo(1)
        roots += [root, fake]

        def gk(beh, tests=("alphaCase",), **kw):
            boxes.append(_CsrBox(beh))
            return _csr_gk(root, fake, boxes[-1], _csr_recipes((1,), tests), **kw) + (boxes[-1],)
        comp = {"rc": 1, "out": cs_err}
        rc, rows, _o, err, b = gk({"alphaCase": {"mut": {"1": comp}}, "bravoCase": {"mut": {"1": comp}}}, ("alphaCase", "bravoCase"))
        check("S12 經執行核心:壞版輸出有錯誤行、離開碼 1 → 那一列標編不過(compile_error);同組其餘測試不再跑(略過)",
              [(r["test"], r["verdict"], r["compile_error"]) for r in rows] == [("alphaCase", "killed_unattributed", True), ("bravoCase", "skipped", False)]
              and [e["m"] for e in b.log() if e["mut"]] == ["alphaCase"], f"rc={rc} {str(rows)[:500]}\n{err[-300:]}")
        check("S12 同上:那一列的說明寫壞法編不過並帶那一行錯誤(工作樹路徑以外照原樣)", rows[0]["detail"].startswith("壞法編不過") and "error CS0019" in rows[0]["detail"]
              and "error CS0019" in rows[0]["fail_excerpt"], str(rows[0])[:400])
        rc, rows, _o, err, b = gk({"alphaCase": {"mut": {"1": {"rc": 1, "out": cs_err, "big": True}}}})
        check("S12 壞版輸出 300KB、…Vm.cs(5,20): error CS0019 在正中間 → 壞法編不過(逐支階段也帶保留樣式)",
              [(r["verdict"], r["compile_error"]) for r in rows] == [("killed_unattributed", True)], f"rc={rc} {str(rows)[:300]}\n{err[-300:]}")
        rc, rows, _o, err, b = gk({"alphaCase": {"mut": {"1": {"rc": 1, "out": "alphaCase FAILED\n" + cs_err}}}}, choice_run=False)
        check("S12 一般的破壞測試指令(不傳選擇點跑法)跑 C# 平台、壞版輸出有同樣的錯誤行 → 照改動前的判法(不因錯誤行改判:輸出裡找得到名字與失敗字樣就是 killed、不標編不過)",
              [(r["verdict"], r["compile_error"]) for r in rows] == [("killed", False)], f"rc={rc} {str(rows)[:300]}")
        # 跑壞法的指令:記一筆跑不出結果、原因壞法編不過;之後推送前判定照跑不出結果擋
        boxes.append(_CsrBox({"alphaCase": {"mut": {"1": comp}}, "bravoCase": {"mut": {"1": comp}}}))
        # 補跑時間設 0:這條守的是編不過而且沒換到下一種的那一行;換得到的由 t_cs_choice_next_candidate 守
        rc, out, err = _csr_ck(root, fake, boxes[-1], no_merge=True, patch={"_CHOICE_CS_NEXT_K": 0})
        evs = _ck_gov(root, kind="choice-kill")
        check("S12 跑壞法的指令:壞版輸出有錯誤行 → 那個壞法記「跑不出結果」、原因是壞法編不過;同組其餘測試不再跑(壞法那次只叫 1 次)",
              len(evs) == 1 and evs[0]["verdict"] == "no_result" and evs[0]["reason"].startswith("壞法編不過") and rc == 2
              and len([e for e in boxes[-1].log() if e["mut"]]) == 1, f"rc={rc} {str(evs)[:400]}\n{out[-300:]}\n{err[-300:]}")
        _cs_git(root, "add", "docs/.governance-log.jsonl")
        _cs_git(root, "commit", "-qm", "治理帳")
        (bad, out, _e, _f) = _cs_push(root, fake)
        msg = "\n".join(str(x) for x in bad)
        check("S12 一行記成壞法編不過之後跑推送前判定 → 那一行照「跑不出結果」擋、要人處置", len(bad) == 1 and "跑不出結果 1 行" in msg, f"{msg[:400]}\n{out[-300:]}")
        # Kotlin 平台:輸出含 error CS1234 照 Kotlin 原判法
        kroot, kfake = _ck_repo(1, {})
        roots += [kroot, kfake]
        (Path(kroot) / "tests" / "run.py").write_text(
            "import re, sys\nsrc = open('app/src/main/java/x/Vm.kt', encoding='utf-8').read()\n"
            "if re.search(r'a1 !== b1', src):\n    print('/w/Vm.cs(5,20): error CS1234: x\\nalphaCase FAILED'); sys.exit(1)\nprint('ok')\n", encoding="utf-8")
        subprocess.run(["git", "commit", "-qam", "runner"], cwd=kroot, capture_output=True, check=False)
        krows = []
        (rc, _o, err) = _ckm_inproc(kroot, kfake, lambda mm: mm.cmd_guard_kill(mm.Env(Path(kroot) / _KSP_V), "Projects/選擇_計劃", recipes_override=_csr_recipes((1,), kt=True),
                                                                              source="choice-kill", stop_group_on=mm._CHOICE_STOP_ON, on_row=krows.append, choice_run=True))
        check("S12 Kotlin 平台壞版輸出含 error CS1234、離開碼 1 → 照 Kotlin 原判法,不是編不過(killed、compile_error 是假)",
              [(r["verdict"], r["compile_error"]) for r in krows] == [("killed", False)], f"rc={rc} {krows}\n{err[-300:]}")
    finally:
        for b in boxes:
            b.close()
        _ck_cleanup(*roots)


def t_cs_choice_no_compile_batch():
    """[CSharp選擇點回指 S11] C# 平台不做合批編譯:沒寫 compile_check 不做、明寫 true 也不做並提醒一行、照逐支跑;整趟只跑專案設定的 run_cmd(沒有任何
    dotnet build);候選 1 編不過記一筆跑不出結果(原因壞法編不過),整批跑完才換候選 2 並把候選 1 記成 invalid(Projects/選擇點加AI想的換法_計劃 範圍 6 改的;原本不換);compile_check 不是布林照舊報設定錯誤;
    Android 平台的預設不動。判準來源:計劃預期值表 S11 五列。翻紅釘:C# 也推編譯指令 → dotnet 紀錄那條紅;編不過不換候選 → new_sha 那條紅。"""
    m = _load_lumos_inproc()
    roots, boxes = [], []
    cs_err = "/w/src/App/Vm.cs(5,20): error CS0019: Operator '-' cannot be applied"
    try:
        for label, extra in (("設定沒寫 compile_check", {}), ("明寫 compile_check: true", {"compile_check": True})):
            root, fake = _csr_repo(1, config=_csr_cfg(_CSR_DOTNET_CMD, **extra), dotnet=True)
            roots += [root, fake]
            boxes.append(_CsrBox({"alphaCase": {"mut": {"1": {"rc": 1, "out": cs_err}}}, "bravoCase": {"mut": {"1": {"rc": 1, "out": cs_err}}}}))
            rc, _out, err = _csr_ck(root, fake, boxes[-1])
            dn = boxes[-1].dotnet()
            evs = _ck_gov(root, kind="choice-kill")
            check(f"S11 C# 平台{label}、run_cmd 是 dotnet test 形狀 → 不做合批編譯;整趟沒有任何 dotnet build 呼叫(每次都是專案設定的那條 dotnet test)",
                  len(dn) >= 3 and all(a.startswith("test --filter FullyQualifiedName~") for a in dn) and not any("build" in a for a in dn), f"rc={rc} {dn}\n{err[-300:]}")
            warned = "設了 compile_check: true,這個平台不支援合批編譯,照逐支跑" in err
            check(f"S11 同上({label}):標準錯誤{'含' if extra else '沒有'}一行這個平台不支援合批編譯的提醒;照逐支跑(有壞法事件)", warned == bool(extra) and len(evs) == 2,
                  f"{err[-400:]} {str(evs)[:200]}")
            if not extra:
                want = _cs_run(root, fake, lambda mm, root=root: mm._choice_compute(Path(root), *_cs_rng(root), None, langs=("csharp",)))[0]
                x = _choice_line(want, 7, _CS_MAIN)
                check("S11 某行候選 1 編不過(壞版輸出有 Vm.cs(5,20): error CS0019)→ 先記跑不出結果 1 筆(原因壞法編不過、new_sha 是候選 1 的),再換候選 2 跑出結果,候選 1 記成 invalid",
                      evs[0]["verdict"] == "no_result" and evs[0]["reason"].startswith("壞法編不過")
                      and evs[0]["new_sha"] == x["mutant"]["identity"]["new_sha"] and [e["new_sha"] for e in _ck_gov(root, kind="invalid")] == [evs[0]["new_sha"]]
                      and evs[1]["new_sha"] != evs[0]["new_sha"] and evs[1]["verdict"] == "survived",
                      f"{str(evs)[:400]} {x['mutant']['identity']['new_sha']} {_ck_gov(root, kind='invalid')}")
        root, fake = _csr_repo(1, config=_csr_cfg(_CSR_DOTNET_CMD, compile_check="yes"), dotnet=True)
        roots += [root, fake]
        boxes.append(_CsrBox())
        rc, _out, err = _csr_ck(root, fake, boxes[-1])
        check("S11 C# 平台 compile_check 寫成 \"yes\" → 設定錯誤(跟改動前相同:要是 true 或 false)、不跑", rc == 2 and "compile_check 要是 true 或 false" in err
              and boxes[-1].dotnet() == [], f"rc={rc}\n{err[-400:]}")
        check("S11 kotlin-junit 平台、Gradle 形狀的 run_cmd、沒寫 compile_check → 照做合批編譯(跟改動前相同)",
              m._platform_compile_flag({}, "test", "kotlin-junit", "./gradlew :app:testDebugUnitTest --tests '*{method}'") is True
              and m._platform_compile_flag({}, "test", "csharp-xunit", _CSR_DOTNET_CMD) is False, "")
    finally:
        for b in boxes:
            b.close()
        _ck_cleanup(*roots)


def t_cs_choice_run_cmd_guards():
    """[CSharp選擇點回指 S6] 選擇點的 C# 跑法開跑前檢查:在 run_cmd 原始字串上找選項名的整詞(不切詞)。--no-build、--no-restore、--blame-crash 開頭的
    三個選項、--blame-hang 開頭的選項而沒有把 --blame-hang-dump-type 設成 none、run_cmd 缺或不是字串 → 擋下不跑、離開碼 2、訊息講是哪一樣;
    `選項 值`、`選項=值`、`選項:值` 都認;包裝指令、環境變數前綴、cd x &&、bash -lc '…'、行尾註解照擋;不是整詞不擋;引號不成對不管;
    一般的破壞測試指令與 Kotlin 平台不檢查;C# 平台設 coverage: true 照跑並提醒。判準來源:計劃預期值表 S6 各列。
    翻紅釘:切詞才檢查 → 包裝指令與 bash -lc 那幾條紅;子字串比 → --no-buildx 與 Name~--no-build 那兩條紅;掛到一般 guard kill → 不做檢查那條紅。"""
    m = _load_lumos_inproc()
    roots, boxes = [], []
    f = m._choice_cs_cmd_problem
    filt = "--filter FullyQualifiedName~{method}"
    blocked = ((f"dotnet test --no-build {filt}", "--no-build"),
               (f"dotnet test App.Tests --no-restore {filt}", "--no-restore"),
               (f"dotnet test --blame-hang-timeout 60s --blame-hang-dump-type full {filt}", "--blame-hang-dump-type none"),
               (f"dotnet test --blame-crash {filt}", "--blame-crash"),
               (f"dotnet test --blame-crash-dump-type mini {filt}", "--blame-crash"),
               (f"dotnet test --blame-crash-collect-always {filt}", "--blame-crash"),
               (f"FOO=1 dotnet test --no-build {filt}", "--no-build"),
               (f"cd src && dotnet test --no-build {filt}", "--no-build"),
               (f"dotnet test --blame-hang-timeout 60s {filt}", "--blame-hang-dump-type none"),
               (f"dotnet test --blame-hang {filt}", "--blame-hang-dump-type none"),
               (f"timeout 600 dotnet test --blame-hang-timeout 60s {filt}", "--blame-hang-dump-type none"),
               (f"bash -lc 'dotnet test --no-build {filt}'", "--no-build"),
               (f"dotnet test --no-build {filt} # don't", "--no-build"),
               (f"dotnet build && dotnet test --no-build {filt}", "--no-build"),
               (f"dotnet test {filt} # 不要加 --no-build", "--no-build"),
               (f"dotnet test --blame-hang-dump-type full {filt}", "--blame-hang-dump-type none"),
               (f"dotnet test --no-build=true {filt}", "--no-build"),
               (f"dotnet test \"--no-restore\" {filt}", "--no-restore"),
               (f"dotnet test {filt} --no-build", "--no-build"))
    passed = (f"dotnet test {filt}",
              f"dotnet test --blame-hang-timeout=60s --blame-hang-dump-type=none {filt}",
              f"dotnet test --blame-hang-timeout:60s --blame-hang-dump-type:none {filt}",
              f"dotnet test --blame-hang-timeout 60s --blame-hang-dump-type none {filt}",
              f"cd src && dotnet test {filt}",
              "{python} tests/run.py {method}",
              "dotnet test --filter \"Name~--no-build\"",
              f"dotnet test --no-buildx {filt}",
              "dotnet test --filter \"FullyQualifiedName~{method}",
              f"dotnet test {filt} -- RunConfiguration.TreatNoTestsAsError=true")
    try:
        for cmd, part in blocked:
            got = f(cmd)
            check(f"S6 C# 平台 run_cmd 是 `{cmd}` → 擋下;訊息含 `{part}`", bool(got) and any(part in w for w in got), str(got))
        for cmd in passed:
            check(f"S6 C# 平台 run_cmd 是 `{cmd}` → 不擋", f(cmd) == [], str(f(cmd)))
        got = f(f"dotnet build && dotnet test --no-build {filt}")
        check("S6 `dotnet build && dotnet test --no-build …` → 訊息含拿掉 `--no-build` 的建議", any("拿掉 `--no-build`" in w for w in got), str(got))
        got = f(f"dotnet test --no-build --no-restore --blame-crash {filt}")
        check("S6 同時有幾樣 → 訊息各自講出是哪一樣(三項)", len(got) == 3 and "--no-build" in got[0] and "--no-restore" in got[1] and "--blame-crash" in got[2], str(got))
        for bad in (None, ["dotnet", "test"], 5, ""):
            got = f(bad)
            check(f"S6 C# 平台 run_cmd 是 {bad!r}(缺、清單、數字)→ 擋下加原因、不丟例外", len(got) == 1 and "run_cmd" in got[0], str(got))
        # 掛在既有那支依平台分流的開跑前檢查函式上
        root, fake = _csr_repo(1, config=_csr_cfg(f"dotnet test --no-build {filt}"), dotnet=True)
        roots += [root, fake]

        def prob(r, mm):
            pd = mm.load_platforms(r)
            return mm._situation_rule_android_cmd_problem(pd, str(Path(r) / _CS_MAIN), rr=r)
        (why, _o, _e, _f) = _cs_run(root, fake, lambda mm: prob(root, mm))
        check("S6 依平台分流的開跑前檢查函式:專案宣告了 C# 平台、run_cmd 帶 --no-build → 回要印的原因(含 `--no-build`)", bool(why) and "`--no-build`" in why, str(why))
        (why0, _o, _e, _f) = _cs_run(root, fake, lambda mm: mm._situation_rule_android_cmd_problem(mm.load_platforms(root), str(Path(root) / _CS_MAIN)))
        check("S6 同一支函式不給 repo 根(原本的呼叫形狀)→ 照改動前(不是 Android profile 回 None)", why0 is None, str(why0))
        nroot, nfake = _csr_repo(1, config={"test": {"run_cmd": f"dotnet test --no-build {filt}"}}, dotnet=True)
        roots += [nroot, nfake]
        (why, _o, _e, _f) = _cs_run(nroot, nfake, lambda mm: prob(nroot, mm))
        check("S6 沒有宣告 C# 平台(沒寫 test_profile、被預設成 csharp-xunit)的專案 → 不做這幾道檢查", why is None, str(why))
        kroot, kfake = _ck_repo(1, {}, config={"test_profile": "kotlin-junit", "test": {"run_cmd": "./gradlew test --no-build --tests '*{method}'"}})
        roots += [kroot, kfake]
        why = m._situation_rule_android_cmd_problem(m.load_platforms(kroot), str(Path(kroot) / _CHOICE_MAIN), rr=kroot)
        check("S6 Kotlin 平台 run_cmd 是 `./gradlew test --no-build --tests '*{method}'` → 不擋(這幾道檢查只對 C# 平台)", why is None or "--no-build" not in why, str(why))
        # 兩平台、這一趟只有 Kotlin 的壞法要跑:C# 平台的 run_cmd 帶 --no-build 也不擋(開跑前檢查只在選擇點的 C# 跑法要跑時做)
        both = {"default_platform": "android",
                "platforms": {"android": {"profile": "kotlin-junit", "run_cmd": "{python} tests/run.py {method}"},
                              "api": {"profile": "csharp-xunit", "run_cmd": f"dotnet test --no-build {filt}"}}}
        broot, bfake = _ck_repo(1, {"alphaCase": {"kill": [1]}}, config=both, clauses=_CS_BOTH_CLAUSES, extra={_CS_TEST_FILE: _CS_TEST_SRC})
        roots += [broot, bfake]
        (rc, out, err) = _ckm_inproc(broot, bfake, lambda mm: mm.cmd_choice_kill(mm.Env(Path(broot) / _KSP_V), diff="main..HEAD", no_merge=True),
                                     LUMOS_CHOICE_SINCE_CSHARP="2000-01-01")
        bevs = _ck_gov(broot, kind="choice-kill")
        check("S6 兩平台、只改 .kt(這一趟沒有 C# 壞法要跑)、C# 平台 run_cmd 帶 --no-build → 不擋,Kotlin 的壞法照跑(有壞法事件)",
              "--no-build" not in err and "--no-build" not in out and len(bevs) == 1 and rc != 2, f"rc={rc} {str(bevs)[:300]}\n{out[-300:]}\n{err[-400:]}")
        # 跑壞法的指令:擋下不跑、離開碼 2
        boxes.append(_CsrBox())
        rc, out, err = _csr_ck(root, fake, boxes[-1])
        check("S6 跑壞法的指令、C# 平台 run_cmd 帶 --no-build → 離開碼 2;訊息含 `--no-build`;一次測試指令都沒跑、帳上沒有事件",
              rc == 2 and "`--no-build`" in err and boxes[-1].dotnet() == [] and _ck_gov(root, kind="choice-kill") == [] and "Traceback" not in err, f"rc={rc}\n{err[-500:]}")
        # 人裁指定選擇點
        (rc, out, err, _f) = _cs_run(root, fake, lambda mm: mm.cmd_situation_rule(mm.Env(Path(root) / _KSP_V), None, None, "Projects/選擇_計劃", _CK_POINT_CLAUSE, "alphaCase",
                                                                                 None, None, None, consent="好,照這條寫回", diff="main..HEAD", point=f"{_CS_MAIN}:7"),
                                     env=boxes[-1].env())
        check("S6 人裁指定選擇點、C# 平台 run_cmd 帶 --no-build → 離開碼 2;訊息含 `--no-build`;沒跑", rc == 2 and "`--no-build`" in err and boxes[-1].dotnet() == [],
              f"rc={rc}\n{out[-300:]}\n{err[-500:]}")
        # 一般的破壞測試指令:不做開跑前檢查
        boxes.append(_CsrBox({"alphaCase": {"mut": {"1": {"rc": 1, "out": "alphaCase FAILED"}}}}))
        rc, rows, _o, err = _csr_gk(root, fake, boxes[-1], _csr_recipes((1,)), choice_run=False, hooks=False)
        check("S6 一般的破壞測試指令(guard kill)、C# 平台 run_cmd 帶 --no-build → 不做開跑前檢查(跟改動前相同:照跑、killed)",
              [r["verdict"] for r in rows] == ["killed"] and len(boxes[-1].dotnet()) == 2 and "--no-build" not in err, f"rc={rc} {rows} {boxes[-1].dotnet()}\n{err[-300:]}")
        for label, cfg in (("缺", {"test_profile": "csharp-xunit"}), ("是清單", {"test_profile": "csharp-xunit", "test": {"run_cmd": ["dotnet", "test"]}}),
                           ("是數字", {"test_profile": "csharp-xunit", "test": {"run_cmd": 5}})):
            r2, f2 = _csr_repo(1, config=cfg)
            roots += [r2, f2]
            boxes.append(_CsrBox())
            try:
                rc, out, err = _csr_ck(r2, f2, boxes[-1])
            except (TypeError, AttributeError, ValueError, KeyError) as ex:   # 丟例外就是紅(別種例外直接讓這支測試紅)
                rc, out, err = "例外", "", repr(ex)
            check(f"S6 跑壞法的指令、C# 平台 run_cmd {label} → 離開碼 2 加原因;沒有例外堆疊", rc == 2 and "run_cmd" in err and "Traceback" not in err and boxes[-1].log() == [],
                  f"rc={rc}\n{out[-200:]}\n{err[-400:]}")
        # 引號不成對:開跑前檢查不擋,shell 自己失敗、記基準不綠
        qroot, qfake = _csr_repo(1, config=_csr_cfg("dotnet test --filter \"FullyQualifiedName~{method}"), dotnet=True)
        roots += [qroot, qfake]
        boxes.append(_CsrBox())
        rc, rows, _o, err = _csr_gk(qroot, qfake, boxes[-1], _csr_recipes((1,)))
        check("S6 引號不成對的 run_cmd:開跑前檢查不擋;shell 自己失敗,記基準不綠(abort)", [r["verdict"] for r in rows] == ["abort"], f"rc={rc} {str(rows)[:300]}\n{err[-300:]}")
        # TreatNoTestsAsError 而基準不綠:多一句
        troot, tfake = _csr_repo(1, config=_csr_cfg(f"dotnet test {filt} -- RunConfiguration.TreatNoTestsAsError=true"), dotnet=True)
        roots += [troot, tfake]
        boxes.append(_CsrBox({"alphaCase": {"base": {"rc": 1, "out": "No test matches", "trx": [[["TestsA.T", "alphaCase", "Passed"]], []]}}}))
        rc, rows, _o, err = _csr_gk(troot, tfake, boxes[-1], _csr_recipes((1,)))
        check("S6 run_cmd 帶 -- RunConfiguration.TreatNoTestsAsError=true、基準不綠 → 基準不綠的訊息多含「多測試專案的方案帶這個旗標會讓基準變紅」",
              [r["verdict"] for r in rows] == ["abort"] and "多測試專案的方案帶這個旗標會讓基準變紅" in rows[0]["detail"]
              and "多測試專案的方案帶這個旗標會讓基準變紅" in rows[0]["fail_excerpt"], f"rc={rc} {str(rows)[:400]}\n{err[-300:]}")
        boxes.append(_CsrBox({"alphaCase": {"base": {"rc": 1, "out": "boom"}}}))
        rc, rows, _o, err = _csr_gk(qroot, qfake, boxes[-1], _csr_recipes((1,)))
        check("S6 對照:run_cmd 沒有 TreatNoTestsAsError 字樣時基準不綠的訊息不多那一句", [r["verdict"] for r in rows] == ["abort"] and "這個旗標" not in rows[0]["detail"], str(rows)[:300])
        # coverage: true:照跑、不做逐測試覆蓋、提醒一行
        croot, cfake = _csr_repo(1, config=_csr_cfg(coverage=True))
        roots += [croot, cfake]
        boxes.append(_CsrBox({"alphaCase": {"mut": {"1": {"rc": 1, "trx": [[["Shop.T", "alphaCase", "Failed"]]]}}}}))
        rc, out, err = _csr_ck(croot, cfake, boxes[-1])
        evs = _ck_gov(croot, kind="choice-kill")
        check("S6 C# 平台設 coverage: true、run_cmd 合規 → 照跑(壞法被殺掉);標準錯誤含一行不支援逐測試覆蓋的提醒;不做逐測試覆蓋(沒有接不起覆蓋那句)",
              len(evs) == 1 and evs[0]["verdict"] == "killed" and "設了 coverage: true,這個平台不支援逐測試覆蓋" in err and "接不起逐測試覆蓋" not in err,
              f"rc={rc} {str(evs)[:300]}\n{err[-500:]}")
    finally:
        for b in boxes:
            b.close()
        _ck_cleanup(*roots)


# ── C# 編不過改試同一行下一種(Projects/選擇點加AI想的換法_計劃 範圍 6;判準來源:那份計劃〈預期值表〉S17、S18)──
# 假的測試指令:每行記下換過哪幾種運算子(照出現順序),行為檔 {"<第幾行>": {"bad": 前幾種編不過, "then": kill|pass, "sleep": 編得過的那幾種睡幾秒,
# "red": 編不過那次結果檔另有一筆失敗}}
_CSN_RUNNER = r'''import json, os, re, sys, time
m, top = sys.argv[1], os.getcwd()
while not os.path.exists(os.path.join(top, "tests", "run.py")):
    top = os.path.dirname(top)
src = open(os.path.join(top, "src/App/Vm.cs"), encoding="utf-8").read()
beh = json.load(open(os.environ["CSR_BEH"], encoding="utf-8"))
def trx(oc):
    d = os.environ["VSTestResultsDirectory"]
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "r.trx"), "w", encoding="utf-8") as fh:
        fh.write('<TestRun xmlns="http://microsoft.com/schemas/VisualStudio/TeamTest/2010"><Results><UnitTestResult testId="t" testName="x" outcome="%s" />'
                 '</Results><TestDefinitions><UnitTest name="x" id="t"><Execution id="e" /><TestMethod className="Shop.T" name="%s" /></UnitTest>'
                 '</TestDefinitions></TestRun>' % (oc, m))
hit = next((ln for ln in re.findall(r"var k(\d+) = (.*);", src) if ln[1] != "a%s > b%s" % (ln[0], ln[0])), None)
with open(os.environ["CK_RUNLOG"], "a", encoding="utf-8") as fh:
    fh.write(json.dumps([m, hit]) + "\n")
if hit is None:
    trx("Passed"); sys.exit(0)
f = os.path.join(os.environ["CSR_STATE"], "k" + hit[0])
seen = json.load(open(f)) if os.path.exists(f) else []
if hit[1] not in seen:
    seen.append(hit[1]); json.dump(seen, open(f, "w"))
b = beh[hit[0]]
if seen.index(hit[1]) < b["bad"]:
    if b.get("red"):
        trx("Failed")
    print("/w/src/App/Vm.cs(5,20): error CS0019: bad"); sys.exit(1)
time.sleep(b.get("sleep", 0))
trx("Failed" if b["then"] == "kill" else "Passed"); sys.exit(1 if b["then"] == "kill" else 0)
'''


def _csn(beh, **kw):
    """→ (結果碼, 標準輸出, 標準錯誤, 判定事件, 編不過事件, 換過的寫法 {第幾行: [寫法…]}, run 事件, 統計)。"""
    import json as _j
    root, fake = _csr_repo(len(beh), base={"tests/run.py": _CSN_RUNNER})
    box = _CsrBox(beh)
    try:
        rc, out, err = _csr_ck(root, fake, box, no_merge=True, **kw)
        seen = {f.name[1:]: _j.loads(f.read_text()) for f in (box.tmp / "state").iterdir()}
        kinds = {k: _ck_gov(root, kind=k) for k in ("choice-kill", "invalid", "run")}
        _cs_git(root, "add", "-A")   # 統計讀提交過的帳
        _cs_git(root, "commit", "-qm", "治理帳")
        st = run(Path(root) / _KSP_V, "gov", "--stats", "--since", "9999").stdout
        return rc, out, err, kinds["choice-kill"], kinds["invalid"], seen, kinds["run"][-1], st
    finally:
        box.close()
        _ck_cleanup(root, fake)


def t_cs_choice_next_candidate():
    """[選擇點加AI想的換法 S17] C# 換上去編不過 → 自動改試同一行下一種、用它的結果;沒有下一種照擋,而且不記成編不過(記了下次會變成不擋)。
    翻紅釘:沒有下一種也記編不過 → 第二組紅;計數不扣前一筆 → 「跑 1 個」紅;結果檔有失敗照樣換 → 第三組紅。"""
    rc, out, err, ev, inv, seen, run, st = _csn({"1": {"bad": 2, "then": "kill"}})
    check("S17 前兩種編不過、第三種被抓到 → 這一行被抓到、回傳碼 0", rc == 0 and ev[-1]["verdict"] == "killed", f"{rc}\n{out}\n{err[-600:]}")
    check("S17 印改試 2 次、多花幾秒", re.search(r"C# 編不過改試下一種 2 次、多花 \d+ 秒$", out, re.M) is not None, out)
    check("S17 三種各不相同,前兩種記成編不過、第三種沒有", len(seen["1"]) == 3 and [e["new_sha"] for e in inv] == [e["new_sha"] for e in ev[:2]] and len(ev) == 3, f"{seen} {inv}")
    check("S17 同一行以最後一筆為準:這次算跑 1 個、殺掉 1 個", run["ran"] == 1 and run["counts"] == {"killed": 1, "survived": 0, "no_result": 0}
          and run["single"] + run["merged"] == 1 and run["invalid_n"] == 2 and [e["attempt"] for e in ev] == [1, 1, 1], str(run)[:900])
    check("S17 統計也照最後一筆:原因欄不數換掉的那兩筆", "[choice-kill/run/" in st and "跑不出結果原因前 5" not in st, st[-1500:])
    rc, out, err, ev, inv, seen, run, st = _csn({"1": {"bad": 99, "then": "kill"}})
    n = len(seen["1"])
    check("S17 全部編不過 → 每一種各試一次,最後照擋(跑不出結果、回傳碼 2)", n >= 2 and rc == 2 and ev[-1]["verdict"] == "no_result" and len(ev) == n
          and run["counts"]["no_result"] == 1 and "跑不出結果原因前 5:壞法編不過 1\n" in st, f"{rc} {seen}\n{out}\n{st[-900:]}")
    check("S17 全部編不過的那一行,下次還挑得到壞法(不會變成沒有可用壞法)", "沒有可用壞法" not in out and "候選都編不過" not in out, out)
    check("S17 最後一種不記成編不過(記了下次會變成沒有可用壞法而不擋)", len(inv) == n - 1 and ev[-1]["new_sha"] not in {e["new_sha"] for e in inv}, str(inv)[:600])
    rc, out, err, ev, inv, seen, run, st = _csn({"1": {"bad": 1, "then": "kill", "red": True}})
    check("S17 有編譯錯誤行、但結果檔裡有失敗 → 不換,照現在的跑不出結果擋", rc == 2 and len(seen["1"]) == 1 and not inv and "改試" not in out, f"{rc} {seen}\n{out}")
    rc, out, err, ev, inv, seen, run, st = _csn({"1": {"bad": 0, "then": "kill"}, "2": {"bad": 1, "then": "pass"}})
    check("S17 只有編不過的那一行會換;換到的那種沒被抓到 → 算存活", rc == 1 and len(seen["1"]) == 1 and len(seen["2"]) == 2
          and run["counts"] == {"killed": 1, "survived": 1, "no_result": 0} and "改試下一種 1 次" in out, f"{rc} {seen} {run['counts']}\n{out}")


def t_cs_choice_next_time_budget():
    """[選擇點加AI想的換法 S18] 補跑到時間上限 → 停下、講還有幾行沒換,那幾行照擋,也不記成編不過。"""
    m = _load_lumos_inproc()
    check("S18 補跑最多用總時限的四分之一", m._CHOICE_CS_NEXT_K == 0.25)
    rc, out, err, ev, inv, seen, run, st = _csn({"1": {"bad": 1, "then": "kill", "sleep": 300}, "2": {"bad": 1, "then": "kill", "sleep": 300}},
                                                patch={"_CHOICE_CS_NEXT_K": 0.005}, env={"LUMOS_KILL_TIMEOUT_FLOOR": "200"}, max_seconds=1200)
    check("S18 時間用完 → 講還有 2 行沒換,回傳碼照擋", "補跑的時間用完,還有 2 行沒換到下一種" in out and rc == 2, f"{rc}\n{out}\n{err[-500:]}")
    took = re.search(r"多花 (\d+) 秒", out)
    check("S18 真的停在上限附近(上限 6 秒,換上去那種要跑 300 秒)", took is not None and int(took.group(1)) < 60, out)
    check("S18 沒換到的行不算沒跑過", "個沒跑" not in out, out)
    check("S18 那兩行留著跑不出結果、不記成編不過", run["counts"] == {"killed": 0, "survived": 0, "no_result": 2} and not inv and len(ev) == 2, f"{run['counts']} {inv}")
