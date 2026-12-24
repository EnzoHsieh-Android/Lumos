using Microsoft.AspNetCore.Authentication.JwtBearer;
using Microsoft.IdentityModel.Tokens;

namespace Samples.Bad;

public class UnsignedTokenAccepted
{
    public void Configure(JwtBearerOptions options, SecurityKey key)
    {
        options.TokenValidationParameters = new TokenValidationParameters
        {
            ValidateIssuerSigningKey = true,
            IssuerSigningKey = key,
            RequireSignedTokens = false                      // BAD:給了金鑰也沒用,沒簽章的權杖照收
        };
    }

    public TokenValidationParameters Build(SecurityKey key) =>
        new() { IssuerSigningKey = key, RequireSignedTokens = false };   // BAD:目標型別推斷的寫法
}
