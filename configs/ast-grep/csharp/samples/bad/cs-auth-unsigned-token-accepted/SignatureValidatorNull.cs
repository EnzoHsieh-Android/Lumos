using Microsoft.IdentityModel.Tokens;

namespace Samples.Bad;

public class SignatureValidatorNull
{
    // 給 null 等於沒有自己的驗章
    public TokenValidationParameters Build() =>
        new() { RequireSignedTokens = false, SignatureValidator = null };   // BAD
}
