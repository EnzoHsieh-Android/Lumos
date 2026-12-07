using Microsoft.AspNetCore.Cors.Infrastructure;

namespace Samples.Good;

// 這支不是推薦寫法:放在好例是為了釘住「規則不抓這兩個形狀」。
// AllowAnyOrigin() 或 WithOrigins("*") 配 AllowCredentials(),框架建政策時就丟 InvalidOperationException
// (The CORS protocol does not allow specifying a wildcard (any) origin and credentials at the same time;
// 2026-12-08 net9.0 實跑),應用程式起不來,所以不算「上線後的漏洞」。規則若又把它抓回來,共用自檢會報好例被命中。
public class FrameworkRejectsAnyOrigin
{
    public void AnyOrigin(CorsPolicyBuilder policy)
    {
        policy.AllowAnyOrigin().AllowAnyHeader().AllowCredentials();
    }

    public void WildcardString(CorsPolicyBuilder policy)
    {
        policy.WithOrigins("*").AllowCredentials();
    }
}
