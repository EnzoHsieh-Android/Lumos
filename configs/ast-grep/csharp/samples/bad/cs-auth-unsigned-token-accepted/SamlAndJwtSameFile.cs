using Microsoft.AspNetCore.Authentication.JwtBearer;
using Microsoft.IdentityModel.Tokens;
using Microsoft.IdentityModel.Tokens.Saml2;

namespace Samples.Bad;

public class SamlAndJwtSameFile
{
    // 檔裡也用到 SAML,但這份設定是給 JWT 的
    public void Configure(AuthenticationBuilder auth) =>
        auth.AddJwtBearer(o => o.TokenValidationParameters = new TokenValidationParameters { RequireSignedTokens = false });   // BAD

    public string Issuer(Saml2SecurityToken token) => token.Issuer;
}
