# C# 效能證據與查詢預算(csharp-idioms 的參考檔)

條款提到次數或速度、或要替端點定查詢上限時讀;`SKILL.md` 是入口。

## 目錄

- 效能證據怎麼留
  - 查詢次數
  - 外呼次數
  - 條款怎麼寫
  - 要量毫秒時:存成交付證據
  - 常見的坑
- 照假設檔寫查詢預算

## 效能證據怎麼留

效能的證據分兩種,像盤點倉庫:「這趟搬了幾箱」每次數都一樣,「這趟花了幾分鐘」看當天路況。**推送前只收數得出來的次數**——查了幾次資料庫、叫了幾次下游、計數器加了幾下;這些寫成一般的 xUnit 測試、綁 `[test:]` 就好,不需要基準工具。**毫秒與吞吐量只當交付證據**:跑測試那台機器量到的時間只反映那台機器,條款只能綁 `[manual:]`,把結果檔存下來給人看。來源:[[Projects/併發與效能表態要合約背書_計劃]] 2026-10-01 的裁定(推送前證據不收毫秒);業務計數器的寫法在 `SKILL.md`〈指標當驗收證據〉。

### 查詢次數

- **數命令,不要只看結果對不對。** 把一道批次查詢改回「先查主檔、再對每一筆各查一次」(N+1),回傳的資料一模一樣,只斷言結果的測試照綠。
- **資料量放大、次數不變才算數。** 同一支測試跑 10 筆與 100 筆,斷言兩次送出的命令數相同;只跑一種資料量,寫死的次數會跟著資料量剛好對上。
- **計數器每支測試自己建、只掛在自己的 `DbContext` 上。** EF Core 用 `DbCommandInterceptor` 攔命令;下面的計數器是實例欄位,不是靜態的,平行測試互不影響。
- **塞資料與被測查詢用不同的 `DbContext`。** 塞資料那個不掛計數器,數到的才只有被測的那一段。
- 測試名一樣要夠獨特(理由同 `SKILL.md`〈指標當驗收證據〉):下面好例的方法名是 `Orders_with_lines_query_count_does_not_grow_with_rows`。

```csharp
// 計數器:數這個 DbContext 送出幾道讀取命令(同步與非同步兩條路都要攔)
public sealed class CommandCounter : DbCommandInterceptor
{
    private int _count;
    public int Count => _count;

    public override InterceptionResult<DbDataReader> ReaderExecuting(
        DbCommand command, CommandEventData eventData, InterceptionResult<DbDataReader> result)
    {
        Interlocked.Increment(ref _count);
        return base.ReaderExecuting(command, eventData, result);
    }

    public override ValueTask<InterceptionResult<DbDataReader>> ReaderExecutingAsync(
        DbCommand command, CommandEventData eventData, InterceptionResult<DbDataReader> result,
        CancellationToken cancellationToken = default)
    {
        Interlocked.Increment(ref _count);
        return base.ReaderExecutingAsync(command, eventData, result, cancellationToken);
    }
}
```

```csharp
// 壞:只斷言結果對、資料量固定——查詢改成逐筆也照綠
[Fact]
public async Task Orders_with_lines_returns_all_rows()
{
    var (_, orders) = await RunAsync(3);
    Assert.Equal(3, orders.Count);
    Assert.All(orders, o => Assert.Equal(2, o.Lines.Count));
}
```

```csharp
// 好:數命令,資料量放大 10 倍次數不變
[Fact]
public async Task Orders_with_lines_query_count_does_not_grow_with_rows()
{
    var (small, ordersSmall) = await RunAsync(10);
    var (large, ordersLarge) = await RunAsync(100);
    Assert.Equal(10, ordersSmall.Count);
    Assert.Equal(100, ordersLarge.Count);
    Assert.Equal(1, small);
    Assert.Equal(small, large);
}
```

`RunAsync(n)` 開一個獨立的 SQLite 記憶體資料庫、塞 n 張訂單(每張 2 筆明細),再用掛了計數器的 `DbContext` 跑被測查詢,回傳命令數與查到的訂單:

```csharp
// 掛法:計數器只加在被測查詢用的那個 DbContext
var counter = new CommandCounter();
await using var db = new ShopDb(new DbContextOptionsBuilder<ShopDb>().UseSqlite(conn).AddInterceptors(counter).Options);
var orders = await OrderQueries.LoadOrdersWithLinesAsync(db);
return (counter.Count, orders);
```

實測(2026-12-08,.NET SDK 9.0.117、EF Core 9.0.0 的 SQLite 提供者、xUnit 2.9.2):被測查詢是 `Include` 一道帶回時三支全綠;把它改回逐筆之後,好例紅(期望 1、實際 11),壞例照綠。這幾段是從編過、跑過的最小專案抄出來的。

- 不是 EF Core(Dapper、原生 ADO.NET)沒有這個攔截器可掛,要在連線外面包一層或數假物件被叫幾次;這份技能沒有驗過那種寫法。
- 這支測試要當檢核題 `cs-data` 的背書時,照 lumos-project-notes 寫合約那節的補救順序做:合約行綁這支測試,破壞測試的配方就是「把批次查詢改回逐筆」。

### 外呼次數

對下游的 HTTP 呼叫同理:給 `HttpClient` 一個假的 `HttpMessageHandler`,不連網路、只數被叫幾次。

```csharp
// 外呼:10 個品項只准問下游一次
var handler = new CountingHandler();
var client = new PriceClient(new HttpClient(handler) { BaseAddress = new Uri("http://prices.test") });
var skus = Enumerable.Range(1, 10).Select(i => $"S{i}").ToList();

var prices = await client.GetPricesAsync(skus);

Assert.Equal(10, prices.Count);
Assert.Equal(1, handler.Calls);
```

`CountingHandler` 繼承 `HttpMessageHandler`,在 `SendAsync` 裡把計數加一再回一份假回應。實測同上:把「一次問完」改成每個品項各問一次,這支測試紅(期望 1、實際 10)。

### 條款怎麼寫

```text
- [S1] 當訂單從 10 張變成 100 張時,讀訂單與明細送出的查詢數 應 不變 [test:Orders_with_lines_query_count_does_not_grow_with_rows]
- [S2] 當預備環境以每秒 50 個請求壓 10 分鐘時,讀訂單 API 的 p95 延遲 應 低於 200 毫秒 [manual:k6 腳本 orders-read.js 的門檻全過、結束碼 0;上線前壓測一次 10 分鐘;預備環境]
```

次數類綁 `[test:]`;講毫秒、百分位、吞吐量的只能 `[manual:]`,三要素(查詢式;時間窗;環境)與右中括號的規定同 `SKILL.md`〈指標當驗收證據〉。

### 要量毫秒時:存成交付證據

量毫秒不是不行,是不拿來擋推送。要量就把「怎麼跑的」跟「跑出什麼」一起存下來,讓人能重跑、能核對:

- **BenchmarkDotNet(微基準)**:用 Release 組態跑、打開記憶體診斷(`[MemoryDiagnoser]`),它會多報每次操作配置的位元組。存三樣:跑的指令、環境(機器、作業系統、.NET 執行階段版本——結果檔的環境段本來就有)、結果檔與它的雜湊(`shasum -a 256 <結果檔>`)。
- **k6(壓測)**:門檻寫在腳本裡。**結束碼 0 是門檻全過,99 才是門檻沒過**;其他非零(設定逾時、設定無效、腳本例外、被中止)是沒跑成,不能當成「沒過門檻」也不能當成「過了」。存腳本、指令、目標環境、摘要輸出與它的雜湊。
- **包一層腳本時把結束碼原樣傳出去**,不然後面隨便一句 `echo` 就把它蓋成 0:

```sh
k6 run orders-read.js
rc=$?
echo "k6 結束碼:$rc"
exit $rc
```

- 存下來的數字寫進交付報告或驗收筆記,條款綁 `[manual:]`;不要寫成會在推送前跑的測試斷言。

### 常見的坑

- **EF Core 內建的查詢累計計數器(EF Core 9 起,Meter 名 `Microsoft.EntityFrameworkCore`)是整個程序共用的累計值。** 平行測試會量到彼此的查詢,跟 `SKILL.md`〈指標當驗收證據〉講的靜態 Meter 是同一個坑;測試裡數查詢用掛在自己 `DbContext` 上的攔截器,那個計數器留給營運觀測。
- **共用 CI 機器上的時間不可比。** 同一版程式兩次執行可能落在不同的機器上;常見的基準比對工具預設要差到兩倍才告警。在這種機器上拿毫秒設門檻,擋到的多半是機器不是程式。
- **配置位元組的基準,升 SDK 或執行階段之後要重存。** 它不受機器忙不忙影響,但會跟著執行階段版本變;版本不同的兩份結果不要直接比。
- **只攔了一條路。** 計數器只覆寫同步或只覆寫非同步的那一支,另一條路送出的命令數不到,測試會在次數其實變多時照綠。上面的計數器兩支都攔;寫入類命令(非查詢、純量)要數的話再各加一對。
- **寫死次數但只跑一種資料量。** 斷言「恰好 4 次」而測試資料剛好 3 筆,逐筆寫法(1 加 3)一樣是 4。

## 照假設檔寫查詢預算

上一節教怎麼數「這支查詢送了幾道命令」。這一節多做一步:把「這張表大概多大、這個端點一次請求最多准查幾次」寫成一份**假設檔**,測試把量到的次數寫成**結果檔**,工具拿兩份對一對,超過就提醒。像先寫下「這趟最多搬三箱」,搬完再對一次,而不是事後憑印象說差不多。

- **假設檔放 `.lumos/perf-assumptions.json`**,跟著專案進版控。數字還沒有正式環境的資料可對時先照估的寫,每一筆都要標來源(`assumed` 憑經驗假設、`estimated` 有依據的估算、`measured` 量過)與確認日期;來源是假設或估算的,確認日期超過 90 天工具會提醒回頭看(量過的不提醒)。
- **工具只提醒、不擋推送。** 只有對上限那一支(第三支)的提醒以「依假設成立」開頭(檢查假設檔格式與過期的提醒不帶):假設檔的數字本身可能就是錯的,所以這個結果**不能寫進條款的 `[test:]` 當背書**。要當背書的是上一節那支「資料量放大、次數不變」的測試本身。
- **為什麼要有這份檔**(2026-12-08 本機實驗,一個模型、每種材料各判三次):**只給查詢文字**讓 AI 判讀效能,答對 62%,而且同一題三次答案常常不一樣,判讀**不穩**;給了表結構與量級(假設檔的內容)之後答案**變穩**(三次一致的題數從 18 題變 28 題),答對 68%,**沒有明顯變準**。所以假設檔的用處是讓判讀站在同一組數字上、可以重現,不是讓 AI 變聰明;準不準還是要靠量。
- **例子與每支指令的細節在範本檔**:[`test-templates.md`](test-templates.md)〈T3 照假設檔寫查詢預算〉有最小假設檔例、把次數寫成結果檔的測試、結果檔長相與每支指令會印什麼;要動手寫時讀它。
- **三支指令**:`lumos perf-assume check` 檢查假設檔自己寫得對不對(有格式錯回 2);`lumos perf-assume profile --source assumptions` 把端點流量整理成輪廓(JSON);`lumos perf-assume budget --results <測試輸出目錄>/budget-results.json` 拿測試寫的結果檔(檔名照專案自己寫出的那個)對上限。第一支和第三支可以加 `--json`;第二支本來就只印 JSON,加了反而會被擋下回 2。**這一版只支援 PostgreSQL**:`engine` 照實寫別家(例 `mongodb`)時三支都印一句「這一版只支援 PostgreSQL」並回 3,意思是沒檢查到、不是格式錯;不要為了過檢查改成 `postgresql`。PostgreSQL 本身要寫成全小寫的 `postgresql`,寫成 `PostgreSQL`、`postgres` 或帶空白算格式錯、回 2。
- **端點鍵要逐字相同。** 假設檔的鍵、結果檔的方法加路由、工具整理出的輪廓,三處是逐字比對(方法會先轉大寫);尾端多一條斜線、參數名不同、參數約束寫法不同,都會被當成不同端點。三處都直接抄框架回報的路由樣板。
