---
name: csharp-idioms
description: 寫或審 C#/.NET（ASP.NET Core Web API）代碼前必讀——通用不變量層的慣例規則：Task.WhenAll 並行、CancellationToken 全鏈、背景工作陷阱、DI 生命週期、資源釋放。每條附壞例→好例與分析器對照。框架選擇（EF Core/Dapper、DI 容器等）不在此裁——查該專案圖譜。
---

# C#/.NET 慣例（通用不變量層）

**這份文件治的病**：AI 寫出「正確但笨」的 C#——串聯了本該 `Task.WhenAll` 的查詢、CancellationToken 半路斷鏈、`Task.Run` 捕獲請求物件、singleton 偷抱 scoped 依賴。這些不炸在測試上，炸在負載、關機、和使用者按下取消的那一刻。

**分層原則**：只寫不隨框架選擇改變的原則。EF Core 還是 Dapper、哪家 DI 容器——查該專案的知識圖譜與 CLAUDE.md。

**機檢欄縮寫**：CA＝Roslyn 內建、AF＝AsyncFixer、VSTHRD＝VS Threading Analyzers、MA＝Meziantou、CS＝編譯器警告。⚠ 多數關鍵規則**預設不開或僅 suggestion**——見文末接線表，不升級嚴重度等於沒裝。

> **核對邊界（未核對）**：本文件的規則名、「預設開／關」、版本門檻與規則條數是網搜與官方文件整理，**尚未用本機工具逐條核對**；接入時以該工具當前的規則清單為準，核對後把日期與工具版本補在這裡。
> REVISIT:2026-10-25 補上核對日期或標明仍未核對。

---

## 一、並行與 async 紀律

> **審查時機管道**:本文標「⚠ 不可機檢」的效能/適用性條目,其載重問已由 lumos 效能檢核機制在三時機自動推送(動手前 impact hook 注入/push 前 pitfalls advisory/終審 code-loop 鏡頭;內容源=lumos-toolchain 圖譜 Systems/效能檢核目錄,雙向同步義務)——可機檢條目歸 linter/analyzer,勿靠人記。

### R1. 互不依賴的等待必須並行 ⚠ 不可機檢，頭號條款
```csharp
// ✗ 笨（延遲相加）
var user   = await GetUserAsync(id);
var orders = await GetOrdersAsync(id);

// ✓ 先全部啟動,再一起等
var tUser   = GetUserAsync(id);
var tOrders = GetOrdersAsync(id);
await Task.WhenAll(tUser, tOrders);
```
**並行前提（重要反例）**：各工作必須各自持有連線／資源。共用同一條 DB connection 或 transaction 的批次**不准平行化**——多數 ADO 連線不支援並發查詢，平行了反而炸。判斷順序：先確認無資料依賴，再確認無共享資源，才並行。
- 依據：[MS Learn async scenarios](https://learn.microsoft.com/en-us/dotnet/csharp/asynchronous-programming/async-scenarios)、[ASP.NET Core best practices](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/best-practices)

### R2. async 全鏈到底 ⚠ 架構性，不可機檢
入口（controller／endpoint／handler）回 `Task`，中途任何一層不得同步化再包回。局部症狀交機檢：禁 `.Result`/`.Wait()`/`GetAwaiter().GetResult()`（VSTHRD002、CA1849、AF02——死鎖與執行緒池飢餓）；禁 `async void`（AF03、VSTHRD100——未捕捉例外直接砸掉 process，唯一例外是事件處理器）；有 async 版 API 就用 async 版（CA1849、VSTHRD103）。
- 依據：[David Fowler AsyncGuidance](https://github.com/davidfowl/AspNetCoreDiagnosticScenarios/blob/master/AsyncGuidance.md)——「Asynchrony is viral」

### R3. 不忽略 Task；fire-and-forget 要走正門
```csharp
// ✗ 例外無聲蒸發,且捕獲了請求物件
_ = Task.Run(() => NotifyAsync(HttpContext.User));

// ✓ 交給 hosted service / 背景佇列;先複製純資料再入列
_queue.Enqueue(new NotifyJob(userId));
```
- 機檢：CS4014、VSTHRD110、MA0134 抓「忘了 await」；「捕獲 HttpContext」見 R7
- 不用 `Task.Run` 把同步 API 假裝成 async（`需自訂`）

### R4. ValueTask 只能消費一次且直接 await；Task 方法禁回 null
- 機檢：CA2012（升 warning）、VSTHRD114、MA0022

## 二、取消與資源

### R5. CancellationToken 全鏈傳遞 ⚠ 機檢只蓋一半，第二重要
endpoint 簽名收 token（框架自動綁定請求中斷）→ service → repository → DB/HTTP/IO，一路傳到底。斷鏈的代價：使用者早就關頁面，DB 還在跑大查詢；關機時 hosted service 等 SQL 自己跑完。
```csharp
// ✗ 半路斷鏈
public async Task<T> Get(CancellationToken ct) => await _repo.QueryAsync();

// ✓ 收了就轉發
public async Task<T> Get(CancellationToken ct) => await _repo.QueryAsync(ct);
```
- 機檢：CA2016／MA0040 抓「方法內有 token 沒轉發」；**「簽名根本沒收 token」抓不到**——靠本條＋審查。`await foreach` 配 `.WithCancellation(ct)`（MA0079/80）。自建 CTS（timeout/linked）必 `using`。

### R6. 資源釋放紀律
有 async 釋放能力的（交易、連線、writer）用 `await using`；Stream 類 Dispose 前先 `FlushAsync`（否則 Dispose 內同步阻塞）；**別在一個運算式裡巢狀建構要釋放的物件**（`new StreamWriter(new FileStream(...))`：外層建構拋例外時內層不會被釋放——各自宣告成獨立的 using）；請求路徑不 new/dispose `HttpClient`（socket 耗盡，用注入的工廠／共享 client 能力）。
- 依據：[implementing DisposeAsync](https://learn.microsoft.com/en-us/dotnet/standard/garbage-collection/implementing-disposeasync)

## 三、DI 與背景工作

### R7. 背景工作不得捕獲請求範圍的東西 ⚠ 不可機檢，病發即 crash
`HttpContext`、controller 注入的 scoped 服務，請求結束就失效。背景工作要嘛先複製需要的**純資料**，要嘛用 `IServiceScopeFactory` 自己開新 scope 解析。
- 依據：[best practices](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/best-practices)——「Do not capture the HttpContext in background threads」

### R8. 禁 captive dependency，並把驗證開起來 ⚠ 靜態機檢缺席
singleton 建構子不得持有 scoped/transient 依賴（scoped 被抓住＝變相 singleton，資料錯亂）。**同時要求**：`ValidateScopes` 與 `ValidateOnBuild` 在所有環境開啟——讓這病在啟動時就炸，不是上線後。
- 依據：[DI guidelines](https://learn.microsoft.com/en-us/dotnet/core/extensions/dependency-injection/guidelines)

### R9. 建構子與 DI factory 保持同步快速；singleton 自己負責 thread-safe
建構子不做 async 工作不阻塞（async factory＋`.Result`＝死鎖）；需要 async 初始化用 factory method 或啟動時初始化。容器只保證解析安全，不保證你的服務狀態安全。

## 四、LINQ 與資料

### R10. `IEnumerable<T>` 是延遲執行
會消費兩次以上就先 `ToList()/ToArray()` 物化（來源是 DB 查詢時重複列舉＝重跑查詢）；用 LINQ 產生 Task 集合**立刻物化再 WhenAll**（否則 task 根本沒啟動）。
- 機檢：CA1851（**預設關，要開**）

### R11. 大結果集分頁；過濾聚合下推到資料層
不回傳同步列舉的大 `IEnumerable` 給 serializer（OOM／執行緒池飢餓級）；只取當次需要的欄位與列；避免抓全量進記憶體再 LINQ、避免 N+1。
- 機檢：`不可機檢`

### R12. `ConfigureAwait` 裁定
可重用類庫碼加 `ConfigureAwait(false)`；ASP.NET Core 應用碼無 SynchronizationContext、不強制。一句話：library 加、app 隨意但一致。

---

## 機檢接線（不設等於沒裝）

```xml
<!-- csproj:三包分析器合起來才蓋滿 async smell(Cezary Piątek 跨工具對照結論) -->
<PackageReference Include="AsyncFixer" Version="*" PrivateAssets="all" />
<PackageReference Include="Meziantou.Analyzer" Version="*" PrivateAssets="all" />
<PackageReference Include="Microsoft.VisualStudio.Threading.Analyzers" Version="*" PrivateAssets="all" />
```
```ini
# .editorconfig 嚴重度升級(預設 suggestion/關閉 = 名存實亡)
dotnet_diagnostic.VSTHRD002.severity = error   # 同步阻塞
dotnet_diagnostic.VSTHRD100.severity = error   # async void
dotnet_diagnostic.AsyncFixer02.severity = error
dotnet_diagnostic.AsyncFixer03.severity = error
dotnet_diagnostic.CA1849.severity  = warning   # 有 async 版就用
dotnet_diagnostic.CA1851.severity  = warning   # 重複列舉
dotnet_diagnostic.CA2016.severity  = warning   # token 轉發
dotnet_diagnostic.CA2012.severity  = warning   # ValueTask
```
要讓這些規則在推送前真的擋,照下一節〈檢查閘接法〉接;只調嚴重度不接閘,等於只有 IDE 與 CI 看得到。

## 檢查閘接法

C# 的告警要整個專案一起編才跑得出來,所以它的宣告另寫一支檔 `.lumos/lint-project.json`(不是 `.lumos/lint.json`——那支檔的命令只收到改動的那幾支檔,`dotnet build` 在那裡不是不跑、就是只編到一個專案)。推送前的新增告警閘會把改動前、現在兩個版本各整棵取出來、各建置一次,只擋這次新增的告警。

範本(方案檔路徑換成專案自己的):

```json
{"cs": ["{LUMOS} dotnet-sarif --project App.sln --out-dir {LINT_SARIF_DIR}"]}
```

- `{LUMOS}`:閘換成「跑這次閘的那支 lumos」。兩個版本都用同一支工具,不會跑到舊版本裡內附的舊工具。
- `dotnet-sarif`:轉接指令。它用 MSBuild 的 `CustomAfterMicrosoftCommonTargets` 掛一支注入檔,讓每個專案各交一份報告與一份「這份報告看了哪些檔」的清單,不用改專案檔。
- `--project`:必填。資料夾裡有兩支方案檔或專案檔時 `dotnet build` 會直接失敗。
- `{LINT_SARIF_DIR}`:閘替這條命令建的空資料夾,報告與清單都寫在裡面。
- 要多帶 `dotnet build` 的參數,接在 `--` 後面(例:`… --out-dir {LINT_SARIF_DIR} -- -c Release`)。

接的時候要知道的事:

- **先更新工具再加宣告**:舊版工具(本機、專案內附的 `scripts/lumos`、CI 任一處)不認得這支檔,會整支忽略、不報錯也不跑。內附的是舊版時 `lumos lint-check` 會印一則 N3 提醒。
- **建議級(`suggestion`,報告裡是 note)不擋**:`dotnet build` 的輸出本來也不印這些。要讓某條規則進閘,照上面的 `.editorconfig` 把嚴重度調成 `warning` 以上。
- **測試檔預設不掃**:測試路徑底下的檔,告警不算新增;編譯錯誤照算,只改測試檔的推送也會跑建置。要掃就在 `.lumos/config.json` 寫 `{"lint_new": {"include_test_paths": ["cs"]}}`。
- **「測試路徑」目前只認資料夾名 `tests/`、`test/`、`__tests__/` 與 `test_` 開頭、`_test.`、`.test.`、`.spec.` 這幾種檔名**:C# 慣用的 `Shop.Tests/` 資料夾與 `FooTests.cs` 檔名不在內,會當正式碼掃(偏嚴、不漏)。
- **沒有檔案位置的編譯錯誤也擋**:找不到原始檔(CS2001)、沒有進入點(CS5001)這類,檔名欄會寫「(專案層級,沒有檔案位置)」。
- **編譯錯誤不分落在哪支檔都擋**:Razor 頁面(`.cshtml`、`.razor`)、專案檔、這次沒改的檔、測試檔上的 `error`,只要改動前的建置報告裡沒有同一條,就算這次帶進來的。第一次推整個新專案(沒有改動前可比)時,現有的編譯錯誤全部算新增。
- **建置工具自己的錯誤也擋**:編譯器還沒跑就失敗的(專案檔裡建置前的自訂步驟報錯、外部命令失敗),轉接指令會從建置工具的錯誤清單補進報告;建置失敗卻找不到任何錯誤紀錄時補一條 `LUMOS-BUILD-FAILED`。同樣是改動前就有的不算。被大家依賴的底層專案在編譯前失敗、整個方案沒有任何專案編得到時也一樣擋;這時改到的檔會另外列成「沒檢查」。機器沒網路、還原套件失敗只發生在其中一次建置時也會被擋(訊息看得出是還原失敗),重跑即可。建置步驟的錯誤訊息如果每次都帶不同的字串(暫存檔名、亂數編號),改動前就有的也會被當成新增、放行也留不住——把那個步驟的訊息改成固定文字。
- **改到的檔上有編譯前的錯誤也擋**:建置前的自訂步驟(產生器、檢查工具)把錯誤報在你這次改的那支檔上、專案因此沒編到時,那條錯誤照樣擋;那支檔另外列成「沒檢查」。
- **一條命令只跑一次轉接指令**:兩個方案寫成兩條命令(各有自己的報告資料夾);在同一條命令裡用 `&&` 串兩次,第二次會清掉第一次補進去的建置錯誤。報告資料夾的路徑不能含逗號、分號、百分號:閘自己建的資料夾在系統暫存區,暫存區路徑(`TMPDIR`)含這三種字元時轉接指令不跑,閘只會說「沒檢查到」、不擋——換一個暫存區路徑。路徑含等號時照跑,但建置工具的錯誤紀錄檔寫不進去:編譯器的告警與錯誤照常比,建置失敗只會看到一條 `LUMOS-BUILD-FAILED`、看不到是哪個步驟。
- **PATH 上要找得到 `dotnet`**:從只帶系統預設 PATH 的圖形介面版控程式推送時,閘找不到 `dotnet`,只會提醒「沒檢查到」、不擋;在那個程式的設定裡補上 PATH,或從終端機推。
- **改動前那一版也會被建置**:閘會把改動前的版本整棵取出來跑一次 `dotnet build`,那個版本的專案檔裡的自訂步驟會在你的機器上執行(跟你自己切到那個提交去建置一樣)。
- **時間預算**:兩個版本各完整建置一次。預設總預算 300 秒;建置慢的專案把 `.lumos/config.json` 的 `lint_new.budget_sec` 調到單邊建置時間的三倍以上,不然會時擋時放。
- **改到的檔不在任何專案裡**(沒被編進去):閘會說「沒檢查到」並點名那支檔,不會說乾淨。
- **用 `#pragma warning disable` 關掉的告警不擋**,但「這次新關掉幾條」會印成提醒。
- **只改專案檔、`Directory.Build.props`、`.editorconfig` 或 Razor 頁面(`.cshtml`、`.razor`),沒改也沒刪任何 `.cs`**:這次推送不跑建置。
- **專案自己用了 `CustomAfterMicrosoftCommonTargets`**:轉接指令會蓋掉它,那些額外步驟在閘的建置裡不跑。
- 原本寫在 `.lumos/lint.json` 的 `dotnet build` 命令可以留著給風險掃描用;整專案宣告還沒有 `cs` 時 `lumos lint-check` 會印一則 N2 提醒。
- 驗接好沒:`lumos lint-check`(看格式),再開一個分支加一條沒用到的變數,跑 `lumos lint-new --diff main..HEAD` 應該擋下那一條。

## 審查鏡頭（code-loop 用）

「對照 csharp-idioms R1–R12 逐條掃 diff；finding 必須引用條號（如『違反 R1：`GetActivitiesAsync` 三個各自建連線的查詢串聯等待』），並確認 R1 的共享資源前提；引用不出條號的風格意見不要標。」

## 誠實邊界

1. 病最重的四條（R1 並行、R2 全鏈、R5 token、R7 背景捕獲）機檢缺席或只蓋一半——本文件＋審查鏡頭是主防線。
2. R1 有真實反例教訓：看似無依賴的批次若共用 conn/tx，平行化是把 bug 換 bug——並行前先過「資源共享」檢查。
3. 本文件不裁框架；與專案當地慣例衝突時當地贏，衝突記進該專案圖譜。
4. 回填：被人工糾正的寫法先記進該專案圖譜；確認它在多數專案都會再犯（不是單次個案），才走 [[Projects/idioms自維護迴路_計劃]] 的候選流程加進本文件。
