using System.IdentityModel.Tokens.Jwt;
using Microsoft.AspNetCore.Authentication.JwtBearer;
using Microsoft.IdentityModel.Tokens;
using Microsoft.IdentityModel.Tokens.Saml2;

namespace Samples.Bad;

public class SamlAndJwtOptionsSameFile
{
    // 檔裡也用到 SAML,但下面兩份設定都是給 JWT 的
    public void Configure(IServiceCollection services) =>
        services.Configure<JwtBearerOptions>(o => o.TokenValidationParameters = new TokenValidationParameters { RequireSignedTokens = false });   // BAD

    public TokenValidationParameters For(JwtSecurityToken token) => new() { RequireSignedTokens = false };   // BAD

    public string Issuer(Saml2SecurityToken token) => token.Issuer;
}
