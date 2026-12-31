// 範本產生,還沒有人看過(lumos init 放的起點)
using Microsoft.AspNetCore.Authorization;

var builder = WebApplication.CreateBuilder(args);

// 登入方式先用框架內建的權杖,換成產品真正要用的那一種
builder.Services.AddAuthentication("Bearer").AddBearerToken("Bearer");

// 沒特別寫的端點一律要登入;要公開的在端點上寫 AllowAnonymous()
builder.Services.AddAuthorizationBuilder()
    .SetFallbackPolicy(new AuthorizationPolicyBuilder("Bearer").RequireAuthenticatedUser().Build());

var app = builder.Build();
app.UseAuthentication();
app.UseAuthorization();

app.MapGet("/health", () => TypedResults.Ok("ok")).AllowAnonymous();   // 給監控看的,不含任何資料

app.Run();

public partial class Program;
