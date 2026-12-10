using Microsoft.IdentityModel.Tokens;

namespace Samples.Good;

public class KeyFromBytes
{
    public TokenValidationParameters Build(byte[] keyBytes)
    {
        return new TokenValidationParameters
        {
            ValidateIssuerSigningKey = true,
            IssuerSigningKey = new SymmetricSecurityKey(keyBytes),   // 金鑰從秘密儲存讀好、以位元組傳進來
        };
    }
}
