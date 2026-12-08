var builder = WebApplication.CreateBuilder(args);
builder.Services.AddAuthentication().AddJwtBearer();

// ★已知誤報★:WebApplication(最小主機)在有註冊驗證服務、使用者沒自己呼叫時會自動補 UseAuthentication,
// 所以只寫 UseAuthorization 是對的,卻會被停放級的 cs-auth-useauthorization-without-prior-useauthentication 命中。
// 留著當「這條為什麼不接閘」的證據;自檢(--fp-must-hit)要求它一定被停放級命中、而且不被接閘與覆核級命中。
var app = builder.Build();
app.UseAuthorization();
app.Run();
