using System;
using System.Threading;

namespace Samples.Good;

public class HandledCatch
{
    private readonly ILog _log;

    public HandledCatch(ILog log) { _log = log; }

    public int Parse(string s)
    {
        try
        {
            return int.Parse(s);
        }
        catch (FormatException e) { _log.Error(e); }   // 非空:有記錄(原版規則在這個形狀誤報)
        return 0;
    }

    public void Save(IStore store)
    {
        try
        {
            store.Flush();
        }
        catch (Exception e)
        {
            // 記下來再往上丟,呼叫端才知道沒存成
            _log.Error(e);
            throw;
        }
    }

    public void Wait(CancellationToken ct)
    {
        try
        {
            Thread.Sleep(10);
        }
        catch (OperationCanceledException) { }        // 具體型別:只接處理得了的(取消),不算吞掉所有例外
    }

    public void Retry(IStore store)
    {
        try
        {
            store.Flush();
        }
        catch (Exception e) when (IsTransient(e)) { }  // 帶 when 篩選:只接篩過的那一種
    }

    private static bool IsTransient(Exception e) => e is TimeoutException;
}

public interface ILog { void Error(Exception e); }
public interface IStore { void Flush(); }
