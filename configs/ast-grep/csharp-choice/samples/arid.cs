// 乾節點規則樣本(標記格式同 choice.cs):每一列至少一個 HIT 與一個 MISS。
// 乾的呼叫單獨成一句時,連那一整句(含分號)一起算乾——刪陳述那一列命中的是整句,比呼叫大一圈。
using System;
using System.Diagnostics;
using Microsoft.Extensions.Logging;

namespace Sample;

public class Arid
{
    private readonly ILogger<Arid> _logger;
    private readonly ILogger? logger;
    private readonly ILogger? _maybe;

    public Arid(ILogger<Arid> logger)
    {
        _logger = logger;
        this.logger = logger;
        _maybe = logger;
    }

    public int Run(string name, int count, object? arg)
    {
        _logger.LogInformation("count {Count}", count); // HIT CA-1
        logger.LogWarning("name {Name}", name); // HIT CA-1
        this._logger.LogError("bad"); // HIT CA-1
        _maybe?.LogDebug("maybe"); // HIT CA-1
        _logger.Log(LogLevel.Information, "x"); // HIT CA-1
        Console.WriteLine(name); // HIT CA-1
        Console.Error.WriteLine(name); // HIT CA-1
        System.Console.Write(name); // HIT CA-1
        Debug.Assert(count > 0); // HIT CA-1
        Trace.TraceInformation(name); // HIT CA-1
        Log.Information("count {Count}", count); // HIT CA-1
        _logger.Warning("w"); // HIT CA-1
        Log.Logger.Error("e"); // HIT CA-1
        Serilog.Log.Fatal("f"); // HIT CA-1
        this.logger?.Debug("d"); // HIT CA-1
        _logger.Verbose("v"); // HIT CA-1
        Log.Write(LogEventLevel.Information, "x"); // HIT CA-1
        Log.ForContext<Arid>().Information("x"); // HIT CA-1
        _log.ForContext("k", count).Warning("w"); // HIT CA-1
        Log.ForContext("k", Save2(name)).Error("e"); // HIT CA-1
        Log.Write(Serilog.Events.LogEventLevel.Error, "e"); // HIT CA-1
        Log.ForContext<List<int>>().Information("x"); // HIT CA-1
        Log.ForContext("k", Wrap(Save2(name))).Information("x"); // HIT CA-1
        Log.ForContext("k", "a;b)").Warning("w"); // HIT CA-1
        Log?.ForContext<Arid>()?.Debug("d"); // HIT CA-1
        Log.Write(MyLogEventLevel.Error, "e"); // MISS CA-1
        Log.Write(level, "e"); // MISS CA-1
        other.ForContext<Arid>().Information("x"); // MISS CA-1
        log.Write(stream); // MISS CA-1
        writer.Write("x"); // MISS CA-1
        _logger.Write(name); // MISS CA-1
        Log.ForContext("k", count).Enrich("e"); // MISS CA-1
        Log.CloseAndFlush(); // MISS CA-1
        Validator.Error(name); // MISS CA-1
        var scope = _logger.BeginScope("s"); // MISS CA-1
        var text = Console.ReadLine(); // MISS CA-1
        var log = Math.Log(count); // MISS CA-1
        var enabled = _logger.IsEnabled(LogLevel.Debug); // MISS CA-1
        Save(name); // MISS CA-1 CA-2 CA-3

        ArgumentNullException.ThrowIfNull(arg); // HIT CA-2
        ArgumentException.ThrowIfNullOrEmpty(name); // HIT CA-2
        ArgumentOutOfRangeException.ThrowIfNegative(count); // HIT CA-2
        System.ObjectDisposedException.ThrowIf(count < 0, this); // HIT CA-2
        if (arg is null) throw new ArgumentNullException(nameof(arg)); // MISS CA-2
        Guard.ThrowIfBad(count); // MISS CA-2
        var ex = new InvalidOperationException(name); // MISS CA-2

        var n = nameof(count); // HIT CA-3
        var m = nameof(Arid.Run); // HIT CA-3
        var t = typeof(Arid); // MISS CA-3
        var s = name.ToString(); // MISS CA-3
        return n.Length + m.Length + t.Name.Length + s.Length + (text?.Length ?? 0) + (int)log + (enabled ? 1 : 0) + (scope is null ? 0 : 1) + ex.Message.Length;
    }

    private static void Save(string s) { }

    private static class Guard
    {
        public static void ThrowIfBad(int n) { }
    }

    private static class Validator
    {
        public static void Error(string s) { }
    }
}
