using Microsoft.IdentityModel.Tokens;

namespace Samples.Bad;

public class KnownMissAssignedLater
{
    public TokenValidationParameters Build()
    {
        var p = new TokenValidationParameters();
        p.RequireSignedTokens = false;                       // 已知漏:先建物件再改屬性
        return p;
    }
}
