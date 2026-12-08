using Microsoft.AspNetCore.Authorization;
using Microsoft.Extensions.DependencyInjection;

namespace Samples.Good;

// ★已知誤報★:這支有設後備政策,卻會被停放級的 cs-auth-addauthorization-without-fallbackpolicy 命中——
// 規則只比 AddAuthorizationBuilder() 那一節呼叫自己的文字,後面鏈上的 SetFallbackPolicy 與另一個語句的 Configure 它看不到。
// 留著當「這條為什麼不接閘」的證據;自檢(--fp-must-hit)要求它一定被停放級命中、而且不被接閘與覆核級命中。
public static class KnownFalsePositiveFallback
{
    public static void Builder(IServiceCollection services, AuthorizationPolicy policy)
    {
        services.AddAuthorizationBuilder().SetFallbackPolicy(policy);
    }

    public static void Elsewhere(IServiceCollection services, AuthorizationPolicy policy)
    {
        services.AddAuthorization();
        services.Configure<AuthorizationOptions>(o => o.FallbackPolicy = policy);
    }
}
