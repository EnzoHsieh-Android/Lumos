using Microsoft.AspNetCore.Cors.Infrastructure;

namespace Samples.Bad;

public class CorsAnyOriginWithCredentials
{
    public void AlwaysAllowed(CorsPolicyBuilder policy)
    {
        policy.SetIsOriginAllowed(_ => true).AllowCredentials();                          // BAD:判斷函式一律回 true,等於任何來源
    }

    public void ParenthesizedLambda(CorsPolicyBuilder policy)
    {
        policy.SetIsOriginAllowed((origin) => true).AllowAnyHeader().AllowCredentials();  // BAD:括號參數、中間隔著別的呼叫
    }

    public void TypedStaticLambda(CorsPolicyBuilder policy)
    {
        policy.AllowCredentials().SetIsOriginAllowed(static (string origin) => true);     // BAD:帶型別與 static、順序反過來
    }

    public void BlockLambda(CorsPolicyBuilder policy)
    {
        policy.SetIsOriginAllowed(origin => { return true; }).AllowCredentials();         // BAD:區塊 lambda
    }

    public void AnonymousDelegate(CorsPolicyBuilder policy)
    {
        policy.SetIsOriginAllowed(delegate { return true; }).AllowCredentials();          // BAD:匿名委派
    }

    public CorsPolicy BuiltDirectly()
    {
        return new CorsPolicyBuilder().SetIsOriginAllowed(_ => true).AllowCredentials().Build();   // BAD:直接建政策,鏈尾是 Build()
    }

    public void WildcardSubdomainsTail(CorsPolicyBuilder policy)
    {
        policy.AllowCredentials().SetIsOriginAllowed(_ => true).SetIsOriginAllowedToAllowWildcardSubdomains();   // BAD:鏈尾是萬用子網域那個方法
    }

    public void InsideAddPolicy(CorsOptions options)
    {
        options.AddPolicy("spa", b => b.SetIsOriginAllowed(_ => true).AllowCredentials());        // BAD:包在 AddPolicy 裡,只算裡面那一處
    }
}
