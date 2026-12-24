using Microsoft.IdentityModel.Tokens;

namespace Samples.Bad;

public class KnownMissCommentTricks
{
    // TODO:之後從 Saml2SecurityToken 搬過來(已知漏:只在註解提到 SAML 權杖型別,整支檔就不報)
    public TokenValidationParameters A() => new() { RequireSignedTokens = false };

    public TokenValidationParameters B() => new() { RequireSignedTokens = /* 開發用 */ false };   // 已知漏:中間夾註解
}
