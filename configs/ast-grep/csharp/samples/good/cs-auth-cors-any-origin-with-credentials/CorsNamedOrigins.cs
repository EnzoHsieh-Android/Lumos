using Microsoft.AspNetCore.Cors.Infrastructure;

namespace Samples.Good;

public class CorsNamedOrigins
{
    private static readonly HashSet<string> Trusted = new() { "https://app.example" };

    public void TrustedOrigins(CorsPolicyBuilder policy)
    {
        policy.WithOrigins("https://app.example").AllowAnyHeader().AllowCredentials();
    }

    public void PublicNoCredentials(CorsPolicyBuilder policy)
    {
        policy.AllowAnyOrigin().AllowAnyHeader();                                   // 任何來源但不帶憑證
    }

    public void RealPredicate(CorsPolicyBuilder policy)
    {
        policy.SetIsOriginAllowed(origin => Trusted.Contains(origin)).AllowCredentials();   // 判斷函式真的在比來源
    }

    public void AlwaysTrueNoCredentials(CorsPolicyBuilder policy)
    {
        policy.SetIsOriginAllowed(_ => true).AllowAnyHeader();                      // 一律回 true 但不帶憑證
    }

    public CorsPolicy BuiltWithoutCredentials()
    {
        return new CorsPolicyBuilder().SetIsOriginAllowed(_ => true).AllowAnyHeader().Build();   // 鏈尾 Build(),一律回 true 但不帶憑證
    }
}
