using Microsoft.IdentityModel.Tokens;

namespace Samples.Good;

public class SignedTokensRequired
{
    public TokenValidationParameters Explicit(SecurityKey key) =>
        new() { IssuerSigningKey = key, RequireSignedTokens = true };

    // ValidateIssuerSigningKey 的預設就是 false:簽章照驗,不是關簽章驗證
    public TokenValidationParameters KeyNotValidated(SecurityKey key) =>
        new() { IssuerSigningKey = key, ValidateIssuerSigningKey = false };
}
