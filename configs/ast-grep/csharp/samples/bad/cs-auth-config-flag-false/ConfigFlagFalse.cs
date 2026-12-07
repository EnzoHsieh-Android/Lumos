using Microsoft.AspNetCore.Authentication.JwtBearer;
using Microsoft.AspNetCore.Authentication.OpenIdConnect;
using Microsoft.AspNetCore.Http;

namespace Samples.Bad;

public class ConfigFlagFalse
{
    public void Configure(JwtBearerOptions jwt, OpenIdConnectOptions oidc)
    {
        jwt.RequireHttpsMetadata = false;                    // BAD:中繼資料走明文
        oidc.UsePkce = false;                                // BAD:關掉 PKCE
    }

    public CookieOptions Cookie()
    {
        return new CookieOptions { HttpOnly = false };       // BAD:腳本讀得到 Cookie
    }
}
