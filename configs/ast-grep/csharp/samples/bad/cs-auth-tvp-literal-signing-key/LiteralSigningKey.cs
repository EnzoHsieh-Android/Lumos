using System.Text;
using Microsoft.IdentityModel.Tokens;

namespace Samples.Bad;

public class LiteralSigningKey
{
    public TokenValidationParameters Build()
    {
        return new TokenValidationParameters
        {
            IssuerSigningKey = new SymmetricSecurityKey(Encoding.UTF8.GetBytes("0123456789abcdef0123456789abcdef")),   // BAD:金鑰寫死
        };
    }
}
