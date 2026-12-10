using System.Diagnostics.Metrics;
using Microsoft.Extensions.Diagnostics.Metrics.Testing;

namespace Samples.Bad;

// ★已知漏★:這四種跟 NullScope.cs 一樣壞(scope 實際上是 null),規則目前抓不到。
// 留著當「這條規則的缺口在哪」的證據;測試把它釘成目前 0 筆,規則補上時那支測試會紅、提醒把樣本搬回一般壞例。
public class KnownMissProbe
{
    private MetricCollector<long> _c;

    public void AssignedTargetTyped()
    {
        _c = new(null, "Legacy.Static", "legacy.hits");
    }

    public void CastNull()
    {
        using var c = new MetricCollector<long>((IMeterFactory?)null, "Legacy.Static", "legacy.hits");
    }

    public void CommentBeforeNull()
    {
        using var c = new MetricCollector<long>(/* scope */ null, "Legacy.Static", "legacy.hits");
    }

    public void DefaultOfType()
    {
        using var c = new MetricCollector<long>(default(IMeterFactory), "Legacy.Static", "legacy.hits");
    }
}
