using Microsoft.IdentityModel.Tokens;

namespace Samples.Good;

public class DefaultSignatureValidation
{
    public TokenValidationParameters Build(SecurityKey key)
    {
        return new TokenValidationParameters
        {
            ValidateIssuerSigningKey = true,
            IssuerSigningKey = key,                          // 不給 SignatureValidator,讓函式庫用金鑰驗簽
        };
    }
}
