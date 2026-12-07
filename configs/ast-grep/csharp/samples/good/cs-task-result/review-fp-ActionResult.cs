using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.Mvc.Filters;

namespace Samples.Good;

// ★已知誤報★:這支是對的寫法,卻會被停放級的 cs-task-result 命中(它只比名字)。
// 留著當「這條為什麼不接閘」的證據;自檢(--fp-must-hit)要求它一定被停放級命中、而且不被接閘與覆核級命中。
// 誤報修好了(規則分得出同名屬性)自檢會叫你把檔名改回一般好例。
public class KnownFalsePositive
{
    public object? Unwrap(ActionResult<int> wrapped)
    {
        return wrapped.Result;                      // ActionResult<T>.Result 是屬性,不是 Task
    }

    public void Short(ActionExecutingContext context)
    {
        context.Result = new OkResult();            // 篩選器的 context.Result 也是屬性
    }
}
