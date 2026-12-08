using Microsoft.Extensions.Diagnostics.Metrics.Testing;

namespace Samples.Bad;

// ★已知漏★:這兩種跟 NullScope.cs 一樣壞(scope 實際上是 null),但規則只看語法、不追值,目前抓不到。
// 留著當「這條規則的缺口在哪」的證據;測試把它釘成目前 0 筆,規則補上時那支測試會紅、提醒把樣本搬回一般壞例。
public class KnownMiss
{
    public void NullVariable()
    {
        object? scope = null;
        using var c = new MetricCollector<long>(scope, "Legacy.Static", "legacy.hits");
    }

    public void DefaultLiteral()
    {
        using var c = new MetricCollector<long>(default, "Legacy.Static", "legacy.hits");
    }
}
