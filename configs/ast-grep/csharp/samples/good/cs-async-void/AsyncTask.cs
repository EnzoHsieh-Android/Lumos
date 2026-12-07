using System;
using System.Threading.Tasks;

namespace Samples.Good;

public class AsyncTask : PageBase
{
    public async Task RefreshAsync()
    {
        await Task.Delay(10);
    }

    // 事件處理器是 async void 唯一的例外:簽章由事件決定
    private async void OnClick(object sender, EventArgs e)
    {
        await RefreshAsync();
    }

    // 覆寫框架的 void 方法改不了回傳型別
    protected override async void OnAppearing()
    {
        await RefreshAsync();
    }

    public void Plain() { }
}

public abstract class PageBase
{
    protected virtual void OnAppearing() { }
}
