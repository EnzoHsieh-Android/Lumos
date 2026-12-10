var builder = WebApplication.CreateBuilder(args);
var app = builder.Build();

// ★已知誤報★:授權掛在群組上,底下的端點是受保護的,卻會被停放級的 cs-auth-minimal-endpoint-without-authorization 命中——
// 規則只看端點那一個語句的文字,看不到群組或後備政策。
// 留著當「這條為什麼不接閘」的證據;自檢(--fp-must-hit)要求它一定被停放級命中、而且不被接閘與覆核級命中。
var orders = app.MapGroup("/orders").RequireAuthorization();
orders.MapGet("/", () => "list");
orders.MapDelete("/{id:int}", (int id) => Results.NoContent());
app.Run();
