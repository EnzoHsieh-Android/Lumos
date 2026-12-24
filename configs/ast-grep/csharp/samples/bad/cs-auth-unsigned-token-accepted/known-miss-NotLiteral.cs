using Microsoft.IdentityModel.Tokens;

namespace Samples.Bad;

public class KnownMissNotLiteral
{
    private const bool Signed = false;

    public TokenValidationParameters A() => new() { RequireSignedTokens = Signed };    // 已知漏:值是常數

    public TokenValidationParameters B() => new() { RequireSignedTokens = (false) };   // 已知漏:加了括號
}
