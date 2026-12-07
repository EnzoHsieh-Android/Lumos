using Microsoft.AspNetCore.Authentication.JwtBearer;
using Microsoft.AspNetCore.Authentication.OpenIdConnect;
using Microsoft.AspNetCore.Http;
using Microsoft.Extensions.Hosting;

namespace Samples.Good;

public class ConfigFlagTrue
{
    public void Configure(JwtBearerOptions jwt, OpenIdConnectOptions oidc, IHostEnvironment env)
    {
        jwt.RequireHttpsMetadata = !env.IsDevelopment();     // 只有開發環境才關
        oidc.UsePkce = true;
    }

    public CookieOptions Cookie()
    {
        return new CookieOptions { HttpOnly = true, Secure = true };
    }
}
