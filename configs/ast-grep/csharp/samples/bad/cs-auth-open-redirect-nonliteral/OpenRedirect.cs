using Microsoft.AspNetCore.Mvc;

namespace Samples.Bad;

[Authorize]
public class LoginController : Controller
{
    public IActionResult Done(string returnUrl)
    {
        return Redirect(returnUrl);                    // BAD:目的地來自請求
    }

    public IActionResult Moved(string next)
    {
        return RedirectPermanent(next);                // BAD
    }

    public IResult Minimal(string returnUrl) => Results.Redirect(returnUrl);   // BAD
}
