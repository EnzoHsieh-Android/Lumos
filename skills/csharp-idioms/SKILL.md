---
name: csharp-idioms
description: 寫或審 C#/.NET（ASP.NET Core Web API）代碼前必讀——通用不變量層的慣例規則：Task.WhenAll 並行、CancellationToken 全鏈、背景工作陷阱、DI 生命週期、資源釋放。每條附壞例→好例與分析器對照。另含資安掃描（套件弱點稽核、相依掃描、秘密掃描、CodeQL）怎麼跑、怎麼讀、哪些算沒檢查，以及個資外洩的寫法（回應不多給欄位、請求不綁實體、記錄遮罩）。框架選擇（EF Core/Dapper、DI 容器等）不在此裁——查該專案圖譜。
---

# C#/.NET 慣例（通用不變量層）

**寫或審 C# 業務寫法之前先看型錄**：[`checks-catalog.md`](checks-catalog.md) 是業務情境與改動選擇點的單一來源。先看型錄裡的〈情境決策表〉一節（`D-1` 到 `D-16`）認出這段程式屬於哪個情境，再照那一列的標準寫法與「不適用時」寫；業務寫法的選擇點在型錄〈選擇點表〉的 `CS-48` 起，各列「對應決策表」欄指回重疊的 `D-` 列。情境決策表本身目前只給審查參考、不接閘（這張表推送前不出題、不擋）；其中 D-3、D-11、D-14 的情境另由流程證據四題（`cs-dedupe`、`cs-compensate`、`cs-comprerun`、`cs-timeoutdone`）在推送前問、證據只收 `test:<名>`，D-2 與 D-10 不在題內；16 種情境的內容只放在型錄，這份不抄。

**參考檔**(同資料夾;本體只留規則與指路,長的做法放這幾支):[`security.md`](security.md) 是接資安檢查與個資寫法,[`performance.md`](performance.md) 是效能證據與查詢預算,[`choice-points.md`](choice-points.md) 是選擇點的 C# 設定,這三支什麼時候讀寫在下面同名各節;[`security-scans.md`](security-scans.md) 是四段資安掃描的完整做法(套件弱點稽核的正向對照、相依掃描、秘密掃描、CodeQL),要跑掃描或登記資安證據時讀;[`analyzer-recipe.md`](analyzer-recipe.md) 是分析器配方(照抄用的三支檔、接完怎麼驗、抓得到與抓不到什麼),要替專案接分析器時讀;[`test-templates.md`](test-templates.md) 是行為測試範本(也放〈照假設檔寫查詢預算〉的例子與指令細節);[`checks-catalog.md`](checks-catalog.md) 是型錄與〈介面契約差異閘〉的採用說明。

**這份文件治的病**：AI 寫出「正確但笨」的 C#——串聯了本該 `Task.WhenAll` 的查詢、CancellationToken 半路斷鏈、`Task.Run` 捕獲請求物件、singleton 偷抱 scoped 依賴。這些不炸在測試上，炸在負載、關機、和使用者按下取消的那一刻。

**分層原則**：只寫不隨框架選擇改變的原則。EF Core 還是 Dapper、哪家 DI 容器——查該專案的知識圖譜與 CLAUDE.md。

**機檢欄縮寫**：CA＝Roslyn 內建、AF＝AsyncFixer、VSTHRD＝VS Threading Analyzers、MA＝Meziantou、CS＝編譯器警告。⚠ 多數關鍵規則**預設不開或僅 suggestion**——見〈機檢接線〉與參考檔 `analyzer-recipe.md` 的配方，不升級嚴重度等於沒裝。

> **核對邊界（部分已核對）**：〈機檢接線〉配方點名的規則（19 條設成 warning、5 條降掉）已於 2026-12-08 用 .NET SDK 9.0.117 與 10.0.302 套進真實專案與最小專案實跑過；其中 CA1849、CA1851、CA2012、VSTHRD110、AsyncFixer02 五條沒有專門的壞例、AsyncFixer04 對自己的壞例沒報，套件版本與逐條結果見參考檔 `analyzer-recipe.md`〈抓得到與抓不到〉。R1–R12 機檢欄其餘提到的規則（各欄標了配方沒有點名的那幾條）與它們的「預設開／關」仍是網搜與官方文件整理，**尚未用本機工具逐條核對**；接入時以該工具當前的規則清單為準。
> REVISIT:2027-06-09 R3–R5 機檢欄那幾條配方沒有點名的規則：實跑核對後收進配方，或從機檢欄拿掉。

---

## 接入清單

新的 C# 專案接 lumos 照這個順序走；每一步的做法在後面各節或參考檔，這裡只指路。

1. **空專案跑 `lumos init --stack csharp`**：分析器、檢查宣告、秘密掃描、雲端檢查檔與第一份計劃一次放好，結尾那張表會列還差什麼；下面第 3 步只剩裝工具與確認，第 4 步的套件弱點稽核（`NuGetAuditMode`）與 CodeQL 它沒有設，照那一步自己接。已經有程式的專案跑 `lumos init`（要補設定檔再加 `--stack csharp --new`）。都打開 `.lumos/config.json` 確認：`test_profile` 是 `csharp-xunit`、`run_cmd` 指得到你的方案檔（根目錄有好幾支方案檔時 init 會留佔位要你填）。寫了 `test_profile` 就算宣告 C# 平台，選擇點從此生效。
2. **在專案 CLAUDE.md 末尾加〈架構參考 Skills〉一節**，寫一行「寫或審 C# 前先讀 csharp-idioms」；init 不會替你產這一節。
3. **接分析器**：照 [`analyzer-recipe.md`](analyzer-recipe.md) 抄那三支檔；不升級嚴重度等於沒裝（見〈機檢接線〉）。
4. **接檢查閘與資安掃描**：見〈檢查閘接法〉與 [`security-scans.md`](security-scans.md)。
5. **第一個功能先開計劃再動 `.cs` 正式碼**：第 1 步附的〈第一個功能〉計劃是待辦、不算規格，先寫驗收條款再改成進行中（照它開頭那段做）；沒有那份就 `lumos new project <主題>_計劃`，並寫 `lands_in` 指到被改檔的家；不然推送前選擇點會擋「無規格」（見〈選擇點〉）。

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
入口（controller／endpoint／handler）回 `Task`，中途任何一層不得同步化再包回。局部症狀交機檢：禁 `.Result`/`.Wait()`/`GetAwaiter().GetResult()`（VSTHRD002、CA1849、AF02——死鎖與執行緒池飢餓）；禁 `async void`（AF03、VSTHRD100——未捕捉例外直接砸掉 process，唯一例外是事件處理器）；有 async 版 API 就用 async 版（CA1849；VSTHRD103 報同一件事，配方降成建議級、不擋）。
- 依據：[David Fowler AsyncGuidance](https://github.com/davidfowl/AspNetCoreDiagnosticScenarios/blob/master/AsyncGuidance.md)——「Asynchrony is viral」

### R3. 不忽略 Task；fire-and-forget 要走正門
```csharp
// ✗ 例外無聲蒸發,且捕獲了請求物件
_ = Task.Run(() => NotifyAsync(HttpContext.User));

// ✓ 交給 hosted service / 背景佇列;先複製純資料再入列
_queue.Enqueue(new NotifyJob(userId));
```
- 機檢：CS4014 抓「忘了 await」（實跑有報）；VSTHRD110 管同一件事，實跑那一份壞例是 CS4014 報的、它沒報，沒有專門驗過（MA0134 也管這件事，但配方沒點名：Meziantou 整包先關後不會報，要用得在 `.editorconfig` 自己加一行，見參考檔 `analyzer-recipe.md`〈抓得到與抓不到〉）；「捕獲 HttpContext」見 R7
- 不用 `Task.Run` 把同步 API 假裝成 async（`需自訂`）

### R4. ValueTask 只能消費一次且直接 await；Task 方法禁回 null
- 機檢：CA2012、VSTHRD114（配方都開成 warning）；MA0022 配方沒點名（不會報，要用同 R3 的說明自己加開）

## 二、取消與資源

### R5. CancellationToken 全鏈傳遞 ⚠ 機檢只蓋一半，第二重要
endpoint 簽名收 token（框架自動綁定請求中斷）→ service → repository → DB/HTTP/IO，一路傳到底。斷鏈的代價：使用者早就關頁面，DB 還在跑大查詢；關機時 hosted service 等 SQL 自己跑完。
```csharp
// ✗ 半路斷鏈
public async Task<T> Get(CancellationToken ct) => await _repo.QueryAsync();

// ✓ 收了就轉發
public async Task<T> Get(CancellationToken ct) => await _repo.QueryAsync(ct);
```
- 機檢：CA2016 抓「方法內有 token 沒轉發」（MA0040 報同一件事，配方沒點名）；**「簽名根本沒收 token」抓不到**——靠本條＋審查。`await foreach` 配 `.WithCancellation(ct)`（MA0079/80，配方沒點名；這一行三條都不會報，要用同 R3 的說明自己加開）。自建 CTS（timeout/linked）必 `using`。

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
- 機檢：CA1851（原廠預設關，配方開成 warning）

### R11. 大結果集分頁；過濾聚合下推到資料層
不回傳同步列舉的大 `IEnumerable` 給 serializer（OOM／執行緒池飢餓級）；只取當次需要的欄位與列；避免抓全量進記憶體再 LINQ、避免 N+1。
- 機檢：`不可機檢`

### R12. `ConfigureAwait` 裁定
可重用類庫碼加 `ConfigureAwait(false)`；ASP.NET Core 應用碼無 SynchronizationContext、不強制。一句話：library 加、app 隨意但一致。

寫帳本（入帳、沖正、算餘額）或對帳程式前，讀 [`test-templates.md`](test-templates.md)〈T4 帳本與對帳的性質測試〉：對帳十題與可直接貼的性質測試範本（推送前 `cs-ledger`、`cs-recon` 兩題要它當證據）。

寫並行請求的測試（搶購、扣餘額、領券這類同時搶同一個資源）前，讀同一份檔〈T5 並行請求的回應歸類〉：每筆回應都要歸類、歸不了類的斷言為 0，只斷言最終狀態會漏掉「大部分回伺服器錯誤但庫存守恆」。

---

## 機檢接線（不設等於沒裝）

照抄就能用的配方(套件、禁用清單、嚴重度三支檔,加一步接完自己驗)在參考檔 [`analyzer-recipe.md`](analyzer-recipe.md):四個分析器套件(BannedApiAnalyzers、VS Threading Analyzers、AsyncFixer、Meziantou.Analyzer)、禁本地時鐘的清單、19 條設成 `warning` 的規則與 5 條降掉的規則,2026-12-08 在兩種專案形狀、.NET SDK 9 與 10 實跑過。

- **什麼時候讀**:替專案接這組分析器、升分析器或 SDK 版本、某條規則該報沒報、或想知道哪些壞寫法沒有規則抓的時候。
- **硬規則**:套件版本釘死,不寫浮動版本(`*`);Meziantou.Analyzer 釘 3.0.323(3.0.324 起只支援 SDK 10 的編譯器,在 SDK 9 以下整包不作用而且沒有任何警告);等級一律 `warning`,不設 `error`(專案開了警告當錯誤時另把規則代號列進 `WarningsNotAsErrors`);套件那一組帶「只套 `.csproj`」的條件;接完照參考檔〈接完自己驗一次〉驗,沒驗就算沒接。

要讓這些規則在推送前真的擋,照〈檢查閘接法〉那一節接;只調嚴重度不接閘,等於只有 IDE 與 CI 看得到。

### 回合結束檢查

AI 每回合收工時,工具只對這一回合改過、還沒提交的檔跑 ast-grep 規則包(約兩三秒),新增的告警當場擋下。上面那組 Roslyn 分析器要建置、太慢,不放這一道,照〈檢查閘接法〉走推送前與 CI。宣告寫在專案的 `.lumos/lint.json`(不是〈檢查閘接法〉那支 `.lumos/lint-project.json`;兩支並存、互不取代):

```json
{"cs": ["ast-grep scan --config $HOME/harness/lumos-toolchain/configs/ast-grep/csharp/sgconfig.yml --format sarif {LINT_FILES} > {LINT_SARIF_OUT}"]}
```

- 路徑照工具鏈實際裝的位置寫:範本是預設的 `$HOME/harness/lumos-toolchain`,工具鏈裝在別處(`LUMOS_HOME`)時換成你的路徑;路徑寫錯會被判環境不可用、自動放行(不擋也沒查)。`--config` 只准指到工具鏈 `configs/ast-grep/` 底下,指到別處那條命令不會被執行。
- 檔案清單照寫 `{LINT_FILES}`(空白分隔,ast-grep 一次收多支檔),不要換成 `{LINT_FILES_CSV}`。
- 只宣告 `sgconfig.yml`(接閘級)。同目錄的 `sgconfig-review.yml`、`sgconfig-unwired.yml` 是覆核級與停放級,誤報還沒量夠,不要接;白名單只看目錄,接錯了不會被擋。
- 接閘級目前只有 `cs-empty-catch`(型錄代號 SGC-1):接住所有例外(沒寫型別,或型別是 `Exception`、`System.Exception`)又沒有 `when` 篩選的空 catch,區塊只有註解也算空。改法是記錄後重拋,或只接處理得了的型別;補一行註解不算改。確定是誤報時照擋下訊息裡印的 `lumos lint-waive …` 放行。已知抓不到:區塊裡只有 `;`、巢狀空區塊、只有 `#if` 指示詞的區塊。
- 停放級(不接閘、回合結束與推送前都不會擋,誤報量夠才升)通用的有三條(另有 12 條資安規則,列在 `security.md`〈資安自寫規則〉;還有一條只對測試碼有意義的指標規則,列在〈指標當驗收證據〉的〈機檢〉):`cs-async-void`(型錄代號 SGC-2)、`cs-task-result`(型錄代號 SGC-3)、`cs-transactionscope-suppress-in-async`(型錄代號 SGC-5)。各條抓什麼、已知漏與誤報列在型錄 `checks-catalog.md` 的〈告警型錄〉;規則包每條規則都要在這份文件寫成「`規則 id`(型錄代號)」,自檢會比對。
- **先決條件**:專案要有 `.gitignore` 排除 `obj/`、`bin/`(`dotnet new gitignore` 產得出來)。沒有的話建置產物會被算進這回合的改動,下一條的 50 支上限被吃掉,整回合不檢查。建置資料夾只靠這份 `.gitignore` 擋:規則只略過產生碼的檔名(`.g.cs`、`.g.i.cs`、`.generated.cs`、`.designer.cs`/`.Designer.cs` 結尾,`TemporaryGeneratedFile_` 開頭,`.AssemblyInfo.cs`、`.AssemblyAttributes.cs` 結尾;大小寫要一樣),不看資料夾名——照資料夾名略過的話,專案放在叫 `bin` 或 `obj` 的目錄底下時整條規則會失效。但檔案超過大小上限(預設 60000 行或 5000000 位元組)時,會先被「檔太大沒被檢查」擋下,這一步在看檔名之前,產生碼的檔名也一樣;很大的產生碼檔(例如產生出來的 API 客戶端)第一次提交要照訊息逐檔放行一次。
- 這回合改的檔(不分語言,`.md`、`.json` 這類除外)超過 50 支就不檢查,留給推送前。
- 只改 `.csproj`、`Directory.Build.props`、`.editorconfig` 的回合不會檢查(沒有 `.cs` 可量)。
- 測試路徑(`tests/`、`test/` 等)預設不掃;但 `Shop.Tests/` 資料夾、`FooTests.cs` 這類 C# 慣用名不算測試路徑,會被掃。
- `lint.json` 要先提交才會在回合結束自動跑;宣告檔還沒提交或有改動的那一回合不檢查。寫成 `"cs": []` 時回合結束靜默不查(`lumos lint-check` 會報),要停用就把整個 `cs` 鍵刪掉。
- 先更新工具鏈再加宣告:工具鏈還沒有 C# 包時那條命令跑不起來,會被判環境不可用、自動放行。

## 檢查閘接法

C# 的告警要整個專案一起編才跑得出來,所以它的宣告另寫一支檔 `.lumos/lint-project.json`(不是 `.lumos/lint.json`——那支檔的命令只收到改動的那幾支檔,`dotnet build` 在那裡不是不跑、就是只編到一個專案)。推送前的新增告警閘會把改動前、現在兩個版本各整棵取出來、各建置一次,只擋這次新增的告警。這支跟〈回合結束檢查〉那支 `.lumos/lint.json`(ast-grep 規則包,回合結束與推送前都跑)兩條並存、互不取代:`lint.json` 管單檔就量得出的寫法,`lint-project.json` 管要整專案建置才跑得出的分析器告警與編譯錯誤。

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
- **建議級(`suggestion`,報告裡是 note)不擋**:`dotnet build` 的輸出本來也不印這些。要讓某條規則進閘,照〈機檢接線〉的配方在 `.editorconfig` 把嚴重度調成 `warning` 以上。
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
- `.lumos/lint.json` 的 `cs` 可以同時放〈回合結束檢查〉的 ast-grep 命令與原本的 `dotnet build` 命令(後者留給風險掃描用;回合結束只自動執行 ast-grep 那條,`dotnet build` 那條記成沒跑);它跟這支 `lint-project.json` 並存、互不取代。整專案宣告還沒有 `cs` 時 `lumos lint-check` 會印一則 N2 提醒。
- 驗接好沒:`lumos lint-check`(看格式),再開一個分支加一條沒用到的變數,跑 `lumos lint-new --diff main..HEAD` 應該擋下那一條。

### 資安檢查

開分析器的安全規則、調告警級別或移除分析器(〈資安分析器配方〉),設套件弱點稽核(〈套件弱點稽核〉),看規則包那 12 條自寫規則抓什麼(〈資安自寫規則〉)之前,先讀 [`security.md`](security.md)。沒跑、沒跑完、正向對照沒中,一律算**沒檢查**。

審查時,改到專案檔、`Directory.Build.props` 或 `.editorconfig` 的改動要多看一件事:有沒有加 `NoWarn`、關規則或拿掉分析器。閘不擋也不提醒,只有審查看得到;finding 不用條號,改引 `security.md`〈資安分析器配方〉。

### 相依套件弱點掃描當資安證據

OSV-Scanner 掃鎖檔的報告先當**事實佐證**;要登記成資安證據閘的相依掃描證據也可以,但那份證據只代表「宣告的這幾則沒命中」,不代表沒有已知弱點。完整做法(怎麼掃、工具清單與證據怎麼填、登記之後要養什麼)在 [`security-scans.md`](security-scans.md) 的同名一節([[Projects/CSharp資安第三方掃描_計劃]] 範圍 2)。

- **什麼時候讀**:要掃相依套件、要把報告登記成證據、或登記之後到了重掃的日子。
- **硬規則**:沒有鎖檔算**沒檢查**;結束碼不是 0 或 1 算**沒掃**,報告不准登記;每次掃專案,同一趟把校準樣本也掃一次,沒報出來這一次不算數;工具要使用者核可,AI 不自己安裝。

### 秘密掃描:專案自己跑,目前不能登記成證據

gitleaks 抓得到有固定格式的權杖與一部分金鑰,連線字串裡的密碼預設規則常常抓不到;它的報告現在登記不成資安證據,威脅類別「秘密管理」照舊走人工審查的替代路。專案開了 `secret_scan.gate` 時,推送前另有一道 `lumos secret-scan` 會掃。兩道指令、正向對照、放行與抓不到什麼在 [`security-scans.md`](security-scans.md) 的同名一節([[Projects/CSharp資安第三方掃描_計劃]] 範圍 4)。

- **什麼時候讀**:專案要自己跑秘密掃描、要寫或改 `.gitleaks.toml`、掃出發現要處理的時候。
- **硬規則**:沒裝、沒跑正向對照、或對照沒中,都算**沒檢查**,不要寫成沒有秘密;對照只准照參考檔那一段在臨時複本裡做,假權杖不進真的 repo;指令一律帶 `--redact`;不要把 gitleaks 列進專案的工具清單;命中了先當成已經外洩、換鑰匙。這一條講的是手動跑,推送前那一道的判法見掃描參考檔。

### 污點分析(CodeQL)當資安證據

CodeQL 追資料流(請求進來的值有沒有不經檢查就流進 SQL、檔案路徑、轉址),報告先當**事實佐證**;登記成靜態分析證據時只對宣告的三條規則負責,整個類別仍然要人審。不是每個專案都能用(授權)。誰可以跑、怎麼跑、登記怎麼填、這份證據沒涵蓋什麼在 [`security-scans.md`](security-scans.md) 的同名一節([[Projects/CSharp資安第三方掃描_計劃]] 範圍 3)。

- **什麼時候讀**:專案要跑 CodeQL、要把報告登記成證據、或要讀一份 CodeQL 報告的時候。
- **硬規則**:專案的核可工具清單裡沒有它就不跑,AI 不替專案判斷授權、不自己加;沒跑要寫「污點分析沒跑」,不要寫成沒發現問題;只在 CI 或手動跑;報告提交進 repo 之前先把整份讀過(裡面有閘不看的命中位置)。

## 指標當驗收證據

指標像店裡的電子計數器。「下單成功時計數器加一、而且標著是哪個管道下的單」這種要求在測試裡就驗得了:把收集器接上測試自己那台主機,打一次請求,看量到幾筆、標籤是什麼——綁既有的 `[test:]` 就好,不需要新工具。「尖峰時 95% 的請求在 200 毫秒內」要到跑起來的環境才看得到,只能寫成 `[manual:]`。來源計劃:[[Projects/CSharp_OpenTelemetry指標條款_計劃]]。

### 測試怎麼寫

- **Meter 用 `IMeterFactory` 建,不用靜態全域的 `new Meter(...)`。** 靜態 Meter 整個測試程序共用一個,平行的測試類別會量到彼此的數字(實測:兩個類別各加一次,各自看到 2 筆,連跑 3 次都紅)。
- **`MetricCollector<T>` 要帶範圍:第一個參數傳這支測試自己那台主機的 `IMeterFactory`,不傳 `null`。** 傳 `null` 只聽得到靜態全域 Meter,而且聽不到工廠建的 Meter(實測 0 筆)。舊碼真的用靜態 Meter、只能傳 `null` 時,那批測試要設成不平行(.NET 官方文件〈Creating Metrics〉的 Test without dependency injection 段)。
- **直方圖先等再讀。** 請求延遲直方圖(`http.server.request.duration`)在請求結束時才記,回應回到測試手上時那一筆可能還沒進來(實測:打 20 次、每次回應一到就讀,四次執行各有 13、4、2、7 次讀到的比該有的少)。讀之前先等量測、而且等要帶時限——`WaitForMeasurementsAsync(minCount: 1).WaitAsync(TimeSpan.FromSeconds(5))`(ASP.NET Core 官方文件的範例也這樣寫)。不帶時限,量測永遠不來時測試會一直掛著。計數器在處理請求當下就記,一律先等也不會錯。
- **標籤值寫實際量到的值,不寫猜的。** 例:下游逾時時 `http.client.request.duration` 的 `error.type` 是例外類別全名 `System.Threading.Tasks.TaskCanceledException`,不是 `timeout`。
- **測試名要夠獨特。** 條款綁的測試,真跑指令用子字串比對方法名(`dotnet test --filter FullyQualifiedName~<名>`),`Counter_increments` 這種名字會連別支一起跑。下面好例的方法名是 `Order_placed_counter_increments_with_channel_tag`。

```csharp
// 壞:scope 傳 null——只聽靜態全域 Meter,平行測試互相汙染;而且回應一到就讀
using var c = new MetricCollector<long>(null, "Shop.Orders", "orders.placed");
var res = await client.PostAsJsonAsync("/orders", new { channel = "web" });
Assert.Single(c.GetMeasurementSnapshot());
```

```csharp
// 好:傳這支測試自己那台主機的工廠;先等(帶時限)再讀
var mf = factory.Services.GetRequiredService<IMeterFactory>();
using var c = new MetricCollector<long>(mf, "Shop.Orders", "orders.placed");
var res = await client.PostAsJsonAsync("/orders", new { channel = "web" });
await c.WaitForMeasurementsAsync(minCount: 1).WaitAsync(TimeSpan.FromSeconds(5));
var m = Assert.Single(c.GetMeasurementSnapshot());
Assert.Equal("web", m.Tags["channel"]);
```

這兩段沒有用 dotnet 編過,只給 ast-grep 掃過;照抄前先在自己的測試專案編一次。

### 條款怎麼寫

計數類(次數、有沒有記到、帶什麼標籤)綁 `[test:]`。環境類(p95 這類延遲百分位、警報、儀表板)只能 `[manual:]`——測試主機量到的毫秒只反映跑測試那台機器,推送前的證據只收次數型、不收毫秒。

```text
- [S1] 當下單成功時,orders.placed 應 加一且帶 channel=web [test:Order_placed_counter_increments_with_channel_tag]
- [S2] 當尖峰時段時,下單 API 的 p95 延遲 應 低於 200 毫秒 [manual:記錄規則 orders:request_duration_seconds:p95 的值低於 0.2;上線後連續 7 天每天 12 點到 13 點;正式環境]
```

- `[manual:]` 寫齊三要素、用分號隔開:**查詢式;時間窗;環境**。缺一個就不算寫完(這是寫法規定,工具不檢查)。
- 標記裡不能有右中括號:工具讀到第一個右中括號就當標記結束,PromQL 的時間窗寫法(方括號包一段時間)會把後半截掉,而且工具不會報。查詢式含中括號時,先在監控系統存成記錄規則或儀表板面板,標記裡寫它的名字。這一條也是寫法規定,工具不檢查。
- 計數類條款要每次推送都跑,就升成合約行。條款綁的測試只在驗收時跑。

### 機檢

`cs-metriccollector-null-scope`(型錄代號 SGC-4)抓「`MetricCollector` 的範圍寫成 `null`」。它是停放級、不接閘:回合結束與推送前都不會報它,寫與審的時候照上面自己對。這條規則只對測試碼有意義,而回合結束檢查預設不掃測試路徑,所以它只當提醒用、不打算升級進閘。

- 要自己掃一遍現有測試時手動跑 `ast-grep scan --config <工具鏈>/configs/ast-grep/csharp/sgconfig-unwired.yml <測試目錄>`(只手動跑、不要寫進 `lint.json`,同一份設定的其他停放規則也會一起報)。
- 已知漏兩種:範圍是值為 `null` 的變數、範圍寫 `default`。另外四種寫法也漏:指派式的目標型別 `new`、轉型的 `null`、註解擋在 `null` 前面、`default(IMeterFactory)`。
- 已知誤報:宣告成 `MetricCollector` 的變數、初始值裡包著別的 `new(null, …)`;它也分不出「刻意聽靜態 Meter」的正當用法。零命中不代表沒有這種寫法。

## 效能證據怎麼留

推送前只收數得出來的次數(查了幾次資料庫、叫了幾次下游),綁 `[test:]`;毫秒與吞吐量只當交付證據,條款只能綁 `[manual:]`。寫法(計數器、資料量放大次數不變、條款怎麼寫、量毫秒怎麼存、常見的坑)在 [`performance.md`](performance.md)。**什麼時候讀**:條款提到查詢次數、外呼次數或速度;或改到迴圈裡的查詢與外呼;或要替檢核題 `cs-data` 補測試背書。

## 照假設檔寫查詢預算

把「表多大、端點一次最多查幾次」寫成假設檔,跟測試量到的次數對一對;只提醒、不擋,也不能當條款的背書。做法在 [`performance.md`](performance.md) 的同名一節。**什麼時候讀**:專案有 `.lumos/perf-assumptions.json`,或要替端點定查詢上限。

## 個資與外洩

個資流出去的路常常不是被攻破,是程式自己送出去的:回應多帶了欄位、記錄檔印了信箱與身分證字號、甲拿乙的編號就讀得到。這三條路掃描工具幾乎看不出來——程式裡沒有任何「危險寫法」,只是多給了或少比了一句。這一節講前兩條怎麼寫,加上請求那一側(多收了不該由使用者改的欄位);第三條(資源擁有者)用測試範本 T2 驗。

**裝了掃描工具不等於個資安全。** 下表是每條路現在誰在顧;最常見的那一條(讀到別人的資料),沒有哪一份掃描報告能當證據:CodeQL 查詢組裡有兩支相關的查詢,但只是啟發式的線索(`security-scans.md`〈這份證據沒涵蓋什麼〉有實測)。

| 外洩的路 | 誰顧 | 機器還是人 |
|---|---|---|
| 別人的資料我也讀得到(資源層級授權) | 測試範本 T2(`test-templates.md`);資安護欄「物件授權」類的行為證據 | 測試(人寫、機器跑);掃描工具只有啟發式線索、只認控制器,不能當證據 |
| 回應多給了欄位;請求多收了欄位(擁有者、角色這類不該由使用者改的) | `security.md`〈回應不多給欄位〉〈請求不直接綁實體〉;範本 T2 的 OWN05 只驗擁有者那一欄 | 人審;沒有機檢(OWN05 是測試,專案貼了並有人跑才驗) |
| 記錄檔、錯誤訊息印出個資 | `security.md`〈記錄檔遮罩〉 | 人審;可用 CodeQL 的專案另有一支啟發式查詢(`cs/exposure-of-sensitive-information`,只認變數與方法的名字),只能當線索、不能當證據 |
| 金鑰、連線字串進了版控 | 〈秘密掃描〉(專案自己跑):抓有固定格式的權杖與部分金鑰;連線字串密碼預設規則常抓不到,靠自訂規則或審查 | 機器只顧一部分(有裝工具時);沒裝是沒檢查;專案開了 `secret_scan.gate` 時推送前會掃(`lumos secret-scan`) |
| 用了有已知弱點的套件 | `security.md`〈套件弱點稽核〉;本頁〈相依套件弱點掃描當資安證據〉 | 機器(稽核只提醒;登記成證據時只對宣告的編號負責,報告要人讀) |
| 注入(SQL、路徑、轉址) | `security.md`〈資安分析器配方〉;可用時另有〈污點分析(CodeQL)當資安證據〉 | 機器(CodeQL 的證據只對宣告的三條規則負責,其餘命中要人讀報告) |
| 個資本身被放進版控(種子資料、測試固定資料、匯出檔、資料庫傾印裡的真實姓名、信箱、身分證字號) | **沒人顧**:秘密掃描的規則只認權杖與金鑰,相依掃描、CodeQL 與範本 T2 都不看資料檔的內容 | 人:審查時看這次新增的資料檔(`.sql`、`.csv`、`.json`、傾印與匯出檔)裡是不是真人的資料;測試資料用造的。已經進版控的當成外洩處理——只刪那支檔,資料還在歷史裡 |
| 傳輸與存放沒加密、備份外流、誰能讀正式環境的資料 | 不在程式碼裡;部署層另外顧 | 人 |

三條底線:回應用專用的輸出型別、請求用專用的輸入型別(擁有者、角色、價格、狀態由伺服器填)、敏感欄位的記錄用產生器寫法加分類遮罩。**新增或改到端點的回應、請求型別、路由或查詢字串參數,或任何記錄呼叫、資料庫記錄設定(`EnableSensitiveDataLogging`)、錯誤回應之前(審查這類改動時也是),先讀 [`security.md`](security.md)〈個資與外洩〉**:好壞例、實測與哪些沒有機檢都在那裡。

## 選擇點

「改動選擇點」:工具把改到的行換成一個編得過、行為不同的壞寫法,跑條款綁的測試;沒有測試會紅的行,推送前要人處置。C# 要在 `.lumos/config.json` 明寫 `csharp-xunit` 測試平台才會被要求。C# 專屬的設定、開跑前檢查、哪些情形記跑不出結果、測試名寫法與退版在 [`choice-points.md`](choice-points.md)。**什麼時候讀**:專案宣告了 C# 測試平台而且改到 `.cs` 正式碼,在跑 `lumos choice-points` 之前;推送被擋「無規格」、或某支檔沒被挑到想知道為什麼;或要寫、改 `run_cmd` 與條款綁的測試名。

## 審查常挑的三類（對照 lumos 審查帳）
另寫一套、路徑包含、JSON 沒驗形狀三類的 C# 寫法與機檢對照在 `analyzer-recipe.md`〈審查常挑的三類〉([[Projects/審查發現收成檢查規則_計劃]])。
### 什麼情況該記
只看程式碼就能判斷對錯、寫得出壞例與好例的問題，出現一次就記（審查、有人當場糾正、上線或 CI 才抓到都算）：`lumos finding-rules note cancellation --lang csharp --ref <出處> --bad <壞例> --good <好例> --by <誰>`（不是審查發現的加 `--from 糾正|上線|CI`）。例：`await db.SaveChangesAsync();` 對 `await db.SaveChangesAsync(ct);`。業務規則、喜好、已有 lint 會抓的用 `--skip` 記理由。條件全文：`lumos-code-loop` 的 `reference.md`〈什麼情況該記〉。
## 審查鏡頭（code-loop 用）

「對照 csharp-idioms R1–R12 逐條掃 diff；finding 必須引用條號（如『違反 R1：`GetActivitiesAsync` 三個各自建連線的查詢串聯等待』），並確認 R1 的共享資源前提；引用不出條號的風格意見不要標。」

碰到回應欄位、請求型別或記錄呼叫時多問三句(〈個資與外洩〉)。這三問找到的問題不受上面「要引條號」那一句限制:〈個資與外洩〉沒有 R 編號,finding 改引小節名(例:「違反〈記錄檔遮罩〉:一般寫法記了信箱」):

- 這個端點回的欄位有沒有多給?回的是輸出型別還是資料表實體?巢狀的那一層呢?
- 這個端點收的請求型別是不是資料表實體(或跟它同形)?擁有者、角色、價格這類欄位是伺服器填的,還是從請求讀的?
- 這次新增或改到的記錄呼叫,有沒有帶進個資?帶了的話走的是產生器寫法加分類,還是一般寫法?

## 誠實邊界

1. 病最重的四條（R1 並行、R2 全鏈、R5 token、R7 背景捕獲）機檢缺席或只蓋一半——本文件＋審查鏡頭是主防線。
2. R1 有真實反例教訓：看似無依賴的批次若共用 conn/tx，平行化是把 bug 換 bug——並行前先過「資源共享」檢查。
3. 本文件不裁框架；與專案當地慣例衝突時當地贏，衝突記進該專案圖譜。
4. 回填：被人工糾正的寫法先記進該專案圖譜；確認它在多數專案都會再犯（不是單次個案），才走 [[Projects/idioms自維護迴路_計劃]] 的候選流程加進本文件。
