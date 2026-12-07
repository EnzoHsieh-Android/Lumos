using System.Threading.Tasks;
using System.Transactions;

public class OrderService
{
    public async Task PlaceAsync()
    {
        using var scope = new TransactionScope(TransactionScopeAsyncFlowOption.Suppress);
        await Task.Delay(1);
        scope.Complete();
    }

    public async Task<int> PlaceQualifiedAsync()
    {
        using var scope = new TransactionScope(TransactionScopeOption.Required, System.Transactions.TransactionScopeAsyncFlowOption.Suppress);
        await Task.Delay(1);
        scope.Complete();
        return 1;
    }

    public void Register()
    {
        System.Func<Task> work = async () =>
        {
            using var scope = new TransactionScope(TransactionScopeAsyncFlowOption.Suppress);
            await Task.Delay(1);
            scope.Complete();
        };
    }

    public void RegisterStatic()
    {
        System.Func<Task> work = static async () =>
        {
            using var scope = new TransactionScope(TransactionScopeAsyncFlowOption.Suppress);
            await Task.Delay(1);
            scope.Complete();
        };
    }

    public void RegisterDelegate()
    {
        System.Func<Task> work = async delegate
        {
            using var scope = new TransactionScope(TransactionScopeAsyncFlowOption.Suppress);
            await Task.Delay(1);
            scope.Complete();
        };
    }
}
