using Microsoft.Extensions.Diagnostics.Metrics.Testing;

namespace Samples.Bad;

// 壞:meterScope 傳 null,只聽得到整個程序共用的靜態 Meter;兩個測試類別平行跑會量到彼此的數字。
public class NullScope
{
    public void Positional()
    {
        using var c = new MetricCollector<long>(null, "Legacy.Static", "legacy.hits");
    }

    public void Named()
    {
        using var c = new MetricCollector<long>(meterScope: null, meterName: "Legacy.Static", instrumentName: "legacy.hits");
    }

    public void TargetTyped()
    {
        using MetricCollector<long> c = new(null, "Legacy.Static", "legacy.hits");
    }

    public void Suppressed()
    {
        using var c = new MetricCollector<long>(null!, "Legacy.Static", "legacy.hits");
    }
}
