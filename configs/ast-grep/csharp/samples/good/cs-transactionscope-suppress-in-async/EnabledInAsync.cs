using System.Threading.Tasks;
using System.Transactions;

public class OrderService
{
    public async Task PlaceAsync()
    {
        using var scope = new TransactionScope(TransactionScopeAsyncFlowOption.Enabled);
        await Task.Delay(1);
        scope.Complete();
    }

    public void PlaceSync()
    {
        using var scope = new TransactionScope(TransactionScopeAsyncFlowOption.Suppress);
        scope.Complete();
    }

    public void RegisterStatic()
    {
        System.Func<Task> work = static async () =>
        {
            using var scope = new TransactionScope(TransactionScopeAsyncFlowOption.Enabled);
            await Task.Delay(1);
            scope.Complete();
        };
    }

    public void RegisterDelegate()
    {
        System.Func<Task> work = async delegate
        {
            using var scope = new TransactionScope(TransactionScopeAsyncFlowOption.Enabled);
            await Task.Delay(1);
            scope.Complete();
        };
        System.Action sync = delegate
        {
            using var scope = new TransactionScope(TransactionScopeAsyncFlowOption.Suppress);
            scope.Complete();
        };
        System.Action syncStatic = static () =>
        {
            using var scope = new TransactionScope(TransactionScopeAsyncFlowOption.Suppress);
            scope.Complete();
        };
    }
}
