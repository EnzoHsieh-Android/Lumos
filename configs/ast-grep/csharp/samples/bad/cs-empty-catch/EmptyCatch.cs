using System;

namespace Samples.Bad;

public class EmptyCatch
{
    public int Parse(string s)
    {
        try
        {
            return int.Parse(s);
        }
        catch { }                                   // BAD:什麼都沒做,例外消失
        return 0;
    }

    public void Save(IStore store)
    {
        try
        {
            store.Flush();
        }
        catch (Exception) { /* 忽略 */ }             // BAD:只有註解一樣是吞掉
    }

    public void Close(IStore store)
    {
        try
        {
            store.Flush();
        }
        catch (System.Exception ex) { /* a **/ }      // BAD:完整命名空間、區塊註解以連續星號結尾
    }
}

public interface IStore { void Flush(); }
