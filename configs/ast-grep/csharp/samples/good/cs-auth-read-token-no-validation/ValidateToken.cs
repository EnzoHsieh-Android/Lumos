using System.IdentityModel.Tokens.Jwt;
using System.Security.Claims;
using System.Threading.Tasks;
using Microsoft.IdentityModel.JsonWebTokens;
using Microsoft.IdentityModel.Tokens;

namespace Samples.Good;

public class ValidateToken
{
    public ClaimsPrincipal Principal(JwtSecurityTokenHandler handler, string token, TokenValidationParameters parameters)
    {
        return handler.ValidateToken(token, parameters, out _);
    }

    public async Task<string?> SubjectAsync(JsonWebTokenHandler handler, string token, TokenValidationParameters parameters)
    {
        var outcome = await handler.ValidateTokenAsync(token, parameters);
        return outcome.IsValid ? outcome.ClaimsIdentity.Name : null;
    }
}
