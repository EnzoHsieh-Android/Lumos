using System.IdentityModel.Tokens.Jwt;
using Microsoft.IdentityModel.JsonWebTokens;
using Microsoft.IdentityModel.Tokens;

namespace Samples.Bad;

public class SignatureValidatorReturnsToken
{
    public TokenValidationParameters Initializer()
    {
        return new TokenValidationParameters
        {
            SignatureValidator = (token, parameters) => new JwtSecurityToken(token),   // BAD:沒驗簽就當成驗過
        };
    }

    public void Assign(TokenValidationParameters p)
    {
        p.SignatureValidator = (token, _) => new JsonWebToken(token);                  // BAD
    }
}
