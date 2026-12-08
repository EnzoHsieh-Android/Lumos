using Microsoft.Extensions.DependencyInjection;

namespace Samples.Bad;

public static class AddAuthorizationNoFallback
{
    public static void Plain(IServiceCollection services)
    {
        services.AddAuthorization();                                                             // 列出:沒設後備政策
    }

    public static void PolicyOnly(IServiceCollection services)
    {
        services.AddAuthorization(o => o.AddPolicy("admin", p => p.RequireRole("admin")));       // 列出:只加具名政策
    }
}
