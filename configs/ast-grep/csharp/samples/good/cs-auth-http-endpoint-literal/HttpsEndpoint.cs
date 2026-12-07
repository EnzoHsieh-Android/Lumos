using Microsoft.AspNetCore.Authentication.JwtBearer;
using Microsoft.AspNetCore.Authentication.OAuth;
using Microsoft.Extensions.Configuration;

namespace Samples.Good;

public class HttpsEndpoint
{
    public void Jwt(JwtBearerOptions o, IConfiguration config)
    {
        o.Authority = "https://idp.example";
        o.MetadataAddress = config["Auth:MetadataAddress"]!;
    }

    public void OAuth(OAuthOptions o)
    {
        o.TokenEndpoint = "https://idp.example/connect/token";
    }
}
