using System.Threading.Tasks;

namespace Samples.Good;

public class AwaitTask
{
    public async Task<int> CountAsync(Task<int> pending)
    {
        return await pending;
    }

    public async Task<string> NameAsync(IRepo repo)
    {
        var name = await repo.LoadNameAsync();
        return name;
    }
}

public interface IRepo { Task<string> LoadNameAsync(); }
