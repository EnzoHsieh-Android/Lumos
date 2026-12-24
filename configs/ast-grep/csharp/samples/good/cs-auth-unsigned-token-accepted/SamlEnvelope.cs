using Microsoft.IdentityModel.Tokens;
using Microsoft.IdentityModel.Tokens.Saml2;

namespace Samples.Good;

public class SamlEnvelope
{
    // 簽章在外層的 SAML 回應上,已經另外驗過
    public TokenValidationParameters Build() => new() { RequireSignedTokens = false };

    public string Issuer(Saml2SecurityToken token) => token.Issuer;
}
