using System.Threading.Tasks;

namespace Samples.Bad;

public class AsyncVoid
{
    public async void Refresh()                     // BAD:呼叫端等不到也接不到例外
    {
        await Task.Delay(10);
    }

    private static async void Warm(int ms)          // BAD
    {
        await Task.Delay(ms);
    }
}
