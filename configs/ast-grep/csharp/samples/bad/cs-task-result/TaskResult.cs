using System.Threading.Tasks;

namespace Samples.Bad;

public class TaskResult
{
    public int Count(Task<int> pending)
    {
        return pending.Result;                      // BAD:同步等 Task
    }

    public string Name(IRepo repo)
    {
        return repo.LoadNameAsync().Result;         // BAD
    }
}

public interface IRepo { Task<string> LoadNameAsync(); }
