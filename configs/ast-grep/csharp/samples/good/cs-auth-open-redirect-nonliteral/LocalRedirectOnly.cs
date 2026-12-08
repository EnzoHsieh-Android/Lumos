using Microsoft.AspNetCore.Mvc;

namespace Samples.Good;

[Authorize]
public class LoginController : Controller
{
    public IActionResult Done(string returnUrl)
    {
        return LocalRedirect(returnUrl);               // 只准站內路徑,外站網址會丟例外
    }

    public IActionResult Home()
    {
        return Redirect("/home");                      // 字面字串
    }

    public IResult Minimal(string returnUrl) => Results.LocalRedirect(returnUrl);
}
