using System.Diagnostics.Metrics;
using Microsoft.Extensions.Diagnostics.Metrics.Testing;

namespace Samples.Good;

// 好:收集器帶範圍——傳這支測試自己那台主機的工廠,或直接給儀器。
public class FactoryScope
{
    public void WithFactory(IMeterFactory mf)
    {
        using var c = new MetricCollector<long>(mf, "Shop.Orders", "orders.placed");
    }

    public void NamedFactory(IMeterFactory mf)
    {
        using var c = new MetricCollector<long>(meterScope: mf, meterName: "Shop.Orders", instrumentName: "orders.placed");
    }

    public void TargetTyped(IMeterFactory mf)
    {
        using MetricCollector<long> c = new(mf, "Shop.Orders", "orders.placed");
    }

    public void WithInstrument(Counter<long> instrument)
    {
        using var c = new MetricCollector<long>(instrument);
    }

    public void NullTimeProvider(IMeterFactory mf)
    {
        using var c = new MetricCollector<long>(mf, "Shop.Orders", "orders.placed", null);   // 第四個參數是時間來源,null 是預設
    }
}
