using Microsoft.AspNetCore.Mvc;

namespace Samples.Good;

// ★已知誤報★:目的地先用 Url.IsLocalUrl 檢查過(規則訊息自己建議的改法之一)、或是 Url.Action 產生的站內網址,
// 卻會被停放級的 cs-auth-open-redirect-nonliteral 命中——規則只看引數是不是字面字串,不看前面檢查過沒。
// 留著當「這條為什麼不接閘」的證據;自檢(--fp-must-hit)要求它一定被停放級命中、而且不被接閘與覆核級命中。
[Authorize]
public class KnownFalsePositiveRedirect : Controller
{
    public IActionResult Done(string returnUrl)
    {
        if (!Url.IsLocalUrl(returnUrl))
        {
            return Redirect("/home");
        }
        return Redirect(returnUrl);
    }

    public IActionResult ToIndex()
    {
        return Redirect(Url.Action("Index", "Home")!);
    }
}
