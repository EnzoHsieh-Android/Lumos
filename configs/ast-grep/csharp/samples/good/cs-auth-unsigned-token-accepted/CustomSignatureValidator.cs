using Microsoft.IdentityModel.Tokens;

namespace Samples.Good;

public class CustomSignatureValidator
{
    // 自己驗簽章:委派寫得對不對由 SGC-14 管
    public TokenValidationParameters Build(SignatureValidator check) =>
        new() { RequireSignedTokens = false, SignatureValidator = check };
}
