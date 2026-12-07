using Microsoft.AspNetCore.Builder;

namespace Samples.Bad;

public class Startup
{
    public void Configure(IApplicationBuilder app)
    {
        app.UseRouting();
        app.UseAuthorization();         // BAD:一般主機不會自動補 UseAuthentication
        app.UseEndpoints(e => e.MapControllers());
    }
}
