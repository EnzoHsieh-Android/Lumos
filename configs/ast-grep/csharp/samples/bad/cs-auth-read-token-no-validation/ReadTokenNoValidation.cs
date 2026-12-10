using System.IdentityModel.Tokens.Jwt;
using Microsoft.IdentityModel.JsonWebTokens;

namespace Samples.Bad;

public class ReadTokenNoValidation
{
    public string Subject(string token)
    {
        return new JwtSecurityTokenHandler().ReadJwtToken(token).Subject;   // BAD:只解析,簽章與有效期都沒驗
    }

    public string Issuer(JsonWebTokenHandler handler, string token)
    {
        var jwt = handler.ReadJsonWebToken(token);                          // BAD
        return jwt.Issuer;
    }
}
