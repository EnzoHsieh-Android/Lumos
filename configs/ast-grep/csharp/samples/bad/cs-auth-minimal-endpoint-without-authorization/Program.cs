var builder = WebApplication.CreateBuilder(args);
var app = builder.Build();
app.MapGet("/open", () => "hi");                                  // BAD:看不到授權宣告
app.MapPost("/orders", (Order order) => Results.Ok(order));       // BAD
app.Run();

public record Order(int Id);

public static class Routes
{
    public static void Map(WebApplication app)
    {
        app.MapDelete("/orders/{id:int}", (int id) => Results.NoContent());   // BAD:一般方法裡也抓
    }
}
