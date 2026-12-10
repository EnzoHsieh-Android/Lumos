using Microsoft.AspNetCore.Authentication.JwtBearer;
using Microsoft.AspNetCore.Authentication.OAuth;

namespace Samples.Bad;

public class HttpEndpointLiteral
{
    public void Jwt(JwtBearerOptions o)
    {
        o.Authority = "http://idp.internal";                                               // BAD
        o.MetadataAddress = "http://idp.internal/.well-known/openid-configuration";        // BAD
    }

    public void OAuth(OAuthOptions o)
    {
        o.TokenEndpoint = "http://idp.internal/connect/token";                             // BAD
    }
}
