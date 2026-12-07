var builder = WebApplication.CreateBuilder(args);
var app = builder.Build();
app.UseRouting();
app.UseAuthorization();                 // BAD(可能誤報):前面沒有 UseAuthentication
app.Run();
