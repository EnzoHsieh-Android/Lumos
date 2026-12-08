using System.Diagnostics.Metrics;
using Microsoft.Extensions.Diagnostics.Metrics.Testing;

namespace Samples.Good;

// ★已知誤報★:收集器本身帶了工廠(沒問題),null 是包在裡面那個別的物件的參數;
// 規則往外找宣告時沒限定只隔一層,看到宣告型別是 MetricCollector 就報。停放級一定要命中這支(自檢 --fp-must-hit)。
public class WrappedNew
{
    public void InnerNewOfAnotherType(IMeterFactory mf)
    {
        using MetricCollector<long> c = Attach(mf, new(null, "orders.placed"));
    }

    private static MetricCollector<long> Attach(IMeterFactory mf, InstrumentFilter filter) => new(mf, "Shop.Orders", filter.Name);

    private sealed record InstrumentFilter(string? Prefix, string Name);
}
