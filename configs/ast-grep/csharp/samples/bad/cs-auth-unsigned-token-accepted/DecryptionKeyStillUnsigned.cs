using Microsoft.IdentityModel.Tokens;

namespace Samples.Bad;

public class DecryptionKeyStillUnsigned
{
    // 有解密金鑰也沒用:沒簽章、沒加密的權杖照收(實跑過)
    public TokenValidationParameters Build(SecurityKey key) =>
        new() { RequireSignedTokens = false, TokenDecryptionKey = key };   // BAD
}
