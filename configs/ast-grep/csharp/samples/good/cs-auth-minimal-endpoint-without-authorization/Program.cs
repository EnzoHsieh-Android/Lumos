var builder = WebApplication.CreateBuilder(args);
var app = builder.Build();
app.MapGet("/me", () => "hi").RequireAuthorization();
app.MapPost("/orders", (Order order) => Results.Ok(order)).RequireAuthorization("orders.write");
app.MapGet("/health", () => "ok").AllowAnonymous();          // 公開端點明講匿名
app.MapGet("/admin", [Authorize(Roles = "admin")] () => "admin");
app.Run();

public record Order(int Id);
