// 文法不認得的語法:ERROR 節點(跟它重疊的選擇點,lumos 略過)。這支檔故意編不過,另外放一支,免得剖壞別的樣本。
namespace Sample;

public class Broken
{
    public int Run(int a, int b)
    {
        var ok = a > b; // HIT CS-1
        var fine = a < b; // MISS syntax-error
        var bad = a > > b; // HIT syntax-error
        return ok ? 1 : 0;
    }
}
