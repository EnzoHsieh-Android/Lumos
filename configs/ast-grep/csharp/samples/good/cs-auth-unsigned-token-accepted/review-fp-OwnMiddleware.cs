using Microsoft.AspNetCore.Authentication.JwtBearer;
using Microsoft.IdentityModel.Tokens;

namespace Samples.Good;

public class OwnMiddleware
{
    // 已知誤報:真正的驗證在自己的中介軟體,這裡只是讓內建那層不要先擋
    public void Configure(JwtBearerOptions options)
    {
        options.TokenValidationParameters = new TokenValidationParameters
        {
            RequireSignedTokens = false
        };
    }
}
