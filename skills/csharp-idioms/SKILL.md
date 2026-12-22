---
name: csharp-idioms
description: 寫或審 C#/.NET（ASP.NET Core Web API）代碼前必讀——通用不變量層的慣例規則：Task.WhenAll 並行、CancellationToken 全鏈、背景工作陷阱、DI 生命週期、資源釋放。每條附壞例→好例與分析器對照。另含資安掃描（套件弱點稽核、相依掃描、秘密掃描、CodeQL）怎麼跑、怎麼讀、哪些算沒檢查，以及個資外洩的寫法（回應不多給欄位、請求不綁實體、記錄遮罩）。框架選擇（EF Core/Dapper、DI 容器等）不在此裁——查該專案圖譜。
---

# C#/.NET 慣例（通用不變量層）

**寫或審 C# 業務寫法之前先看型錄**：[`checks-catalog.md`](checks-catalog.md) 是業務情境與改動選擇點的單一來源。先看型錄裡的〈情境決策表〉一節（`D-1` 到 `D-16`）認出這段程式屬於哪個情境，再照那一列的標準寫法與「不適用時」寫；業務寫法的選擇點在型錄〈選擇點表〉的 `CS-48` 起，各列「對應決策表」欄指回重疊的 `D-` 列。情境決策表本身目前只給審查參考、不接閘（這張表推送前不出題、不擋）；其中 D-3、D-11、D-14 的情境另由流程證據四題（`cs-dedupe`、`cs-compensate`、`cs-comprerun`、`cs-timeoutdone`）在推送前問、證據只收 `test:<名>`，D-2 與 D-10 不在題內；16 種情境的內容只放在型錄，這份不抄。

**參考檔**(同資料夾;本體只留規則與指路,長的做法放這幾支):[`security-scans.md`](security-scans.md) 是四段資安掃描的完整做法(套件弱點稽核的正向對照、相依掃描、秘密掃描、CodeQL),要跑掃描或登記資安證據時讀;[`analyzer-recipe.md`](analyzer-recipe.md) 是分析器配方(照抄用的三支檔、接完怎麼驗、抓得到與抓不到什麼),要替專案接分析器時讀;[`test-templates.md`](test-templates.md) 是行為測試範本(也放〈照假設檔寫查詢預算〉的例子與指令細節);[`checks-catalog.md`](checks-catalog.md) 是型錄與〈介面契約差異閘〉的採用說明。

**這份文件治的病**：AI 寫出「正確但笨」的 C#——串聯了本該 `Task.WhenAll` 的查詢、CancellationToken 半路斷鏈、`Task.Run` 捕獲請求物件、singleton 偷抱 scoped 依賴。這些不炸在測試上，炸在負載、關機、和使用者按下取消的那一刻。

**分層原則**：只寫不隨框架選擇改變的原則。EF Core 還是 Dapper、哪家 DI 容器——查該專案的知識圖譜與 CLAUDE.md。

**機檢欄縮寫**：CA＝Roslyn 內建、AF＝AsyncFixer、VSTHRD＝VS Threading Analyzers、MA＝Meziantou、CS＝編譯器警告。⚠ 多數關鍵規則**預設不開或僅 suggestion**——見〈機檢接線〉與參考檔 `analyzer-recipe.md` 的配方，不升級嚴重度等於沒裝。

> **核對邊界（部分已核對）**：〈機檢接線〉配方點名的規則（19 條設成 warning、5 條降掉）已於 2026-12-08 用 .NET SDK 9.0.117 與 10.0.302 套進真實專案與最小專案實跑過；其中 CA1849、CA1851、CA2012、VSTHRD110、AsyncFixer02 五條沒有專門的壞例、AsyncFixer04 對自己的壞例沒報，套件版本與逐條結果見參考檔 `analyzer-recipe.md`〈抓得到與抓不到〉。R1–R12 機檢欄其餘提到的規則（各欄標了配方沒有點名的那幾條）與它們的「預設開／關」仍是網搜與官方文件整理，**尚未用本機工具逐條核對**；接入時以該工具當前的規則清單為準。
> REVISIT:2027-06-09 R3–R5 機檢欄那幾條配方沒有點名的規則：實跑核對後收進配方，或從機檢欄拿掉。

---

## 接入清單

新的 C# 專案接 lumos 照這個順序走；每一步的做法在後面各節或參考檔，這裡只指路。

1. **跑 `lumos init`，打開 `.lumos/config.json` 確認**：`test_profile` 是 `csharp-xunit`、`run_cmd` 指得到你的方案檔（根目錄有好幾支方案檔時 init 會留佔位要你填）。寫了 `test_profile` 就算宣告 C# 平台，選擇點從此生效。
2. **在專案 CLAUDE.md 末尾加〈架構參考 Skills〉一節**，寫一行「寫或審 C# 前先讀 csharp-idioms」；init 不會替你產這一節。
3. **接分析器**：照 [`analyzer-recipe.md`](analyzer-recipe.md) 抄那三支檔；不升級嚴重度等於沒裝（見〈機檢接線〉）。
4. **接檢查閘與資安掃描**：見〈檢查閘接法〉與 [`security-scans.md`](security-scans.md)。
5. **第一個功能先開計劃再動 `.cs` 正式碼**：`lumos new project <主題>_計劃`，並寫 `lands_in` 指到被改檔的家；不然推送前選擇點會擋「無規格」（見〈選擇點〉）。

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
- 停放級(不接閘、回合結束與推送前都不會擋,誤報量夠才升)通用的有三條(另有 11 條資安規則,列在〈檢查閘接法〉節尾的〈資安自寫規則〉;還有一條只對測試碼有意義的指標規則,列在〈指標當驗收證據〉的〈機檢〉):`cs-async-void`(型錄代號 SGC-2)、`cs-task-result`(型錄代號 SGC-3)、`cs-transactionscope-suppress-in-async`(型錄代號 SGC-5)。各條抓什麼、已知漏與誤報列在型錄 `checks-catalog.md` 的〈告警型錄〉;規則包每條規則都要在這份文件寫成「`規則 id`(型錄代號)」,自檢會比對。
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

### 資安分析器配方

資安檢查裡真正會擋的是要建置的 Roslyn 分析器,走上面那支 `lint-project.json`(推送前只擋這次新增的告警)。接法與接的時候要知道的事([[Projects/CSharp資安靜態檢查_計劃]] 範圍 1):

- 開內建的安全規則:在 `Directory.Build.props` 或專案檔加 `<AnalysisModeSecurity>All</AnalysisModeSecurity>`(SDK 內建,不用加套件)。
- 建議另加 `SonarAnalyzer.CSharp`。`SecurityCodeScan` 不建議使用:最新版是 2022 年 9 月,之後四年沒有發版(2026-12-08 查)。已經裝了的不必急著移除;要移除就單獨一筆提交,審查時對照移除前後的告警數——拿掉分析器時閘不擋也沒有提醒(見下面「同一批改動」那一條)。
- 宣告照上面的範本:`.lumos/lint-project.json` 寫 `{"cs": ["{LUMOS} dotnet-sarif --project <專案檔> --out-dir {LINT_SARIF_DIR}"]}`。`ErrorLog` 不用自己寫,轉接指令會掛。
- **CA5404 管什麼、不管什麼**:它只管 `TokenValidationParameters` 的 `RequireExpirationTime`、`ValidateAudience`、`ValidateIssuer`、`ValidateLifetime` 四個屬性設成 `false`(`ValidateLifetime` 實跑過會報並擋下,另三個照官方說明)。`RequireSignedTokens`、`ValidateIssuerSigningKey`、`RequireHttpsMetadata` 設成 `false` 沒有任何分析器告警(實跑);還有哪些沒人抓,見型錄 `checks-catalog.md`〈資安涵蓋〉節的〈沒檢查的〉。
- **首次開分析器那一筆只改專案檔、單獨提交單獨推**:只改專案檔的推送整道不跑建置,存量告警不會被拿來比;開分析器的同一筆又改到舊的 `.cs` 時,舊檔原有的告警會被當成這次新增而擋下。被擋到就照訊息逐筆放行,或把改動拆成兩筆提交。
- **同一批改動加 `NoWarn` 或拿掉分析器,閘不擋、也沒有提醒**:新的壞寫法跟著被關掉的規則一起看不到,推送照過(實跑)。這是現況;關規則或拿掉分析器的改動要靠審查看專案檔的差異。
- **專案有 `TreatWarningsAsErrors` 時,把新開的規則設成警告級沒有用。** 警告級的告警照樣被當成錯誤,建置紅掉(實測:`.editorconfig` 把 CA5350 設成 `warning`,建置以 `error CA5350` 失敗、結束碼 1)。要先只提醒,把新開的那幾條逐條排除:`<WarningsNotAsErrors>$(WarningsNotAsErrors);CA5350</WarningsNotAsErrors>`(實測:加了之後回到警告、結束碼 0)。專案檔裡的寫法要帶上既有值,理由見 `security-scans.md`〈套件弱點稽核:正向對照、排查與選用寫法〉「單純賦值」那一條。
- **建置慢到逾時時,整道算沒檢查到**:閘要把改動前、現在兩版各建置一次,都算在總預算 `lint_new.budget_sec` 裡;開跑後逾時記成環境類、自動放行並記帳,不擋。開了分析器之後建置會變慢,要拿開了之後的單邊建置秒數,照上面〈時間預算〉那一條重算要不要調高。放行紀錄裡看到「開跑後逾時」是沒檢查到,不是檢查過。

### 套件弱點稽核

.NET SDK 內建一道套件弱點稽核(NuGetAudit):還原套件時對照公告資料庫,用到有已知弱點的版本就出警告(代號 NU1901 到 NU1904,分別是低、中、高、嚴重)。不用裝任何東西。但預設值有洞,要自己開([[Projects/CSharp資安第三方掃描_計劃]] 範圍 1)。

- **預設只看你直接引用的套件。** 目標框架是 net9.0 以下的專案,別的套件帶進來的間接相依有公告也不報(官方說明:目標 net10.0 以上才預設看全部)。在 `Directory.Build.props` 開全部模式:

```xml
<PropertyGroup>
  <NuGetAuditMode>all</NuGetAuditMode>
</PropertyGroup>
```

- **放在離專案最近的那一份 `Directory.Build.props`。** MSBuild 從專案資料夾往上找,找到第一份就停;根目錄開了全部模式、`src/` 底下另有一份時,`src/` 裡的專案讀不到根目錄那份,而且沒有任何錯誤或警告(實測)。兩種修法在參考檔。
- **設完一定要跑正向對照;沒跑、沒跑完或沒中,都算沒看。** 讀設定值(`dotnet msbuild -getProperty:NuGetAuditMode`)不算數:稽核被關掉、門檻被調高、來源沒有公告資料時它照樣印 `all`(實測)。整段可貼上的對照區塊、怎麼讀、沒中時的排查清單在 [`security-scans.md`](security-scans.md)〈套件弱點稽核:正向對照、排查與選用寫法〉。
- **這樣設是只提醒、不擋。** 還原照樣成功、結束碼 0,只多一條警告。警告印在還原的輸出裡,不在編譯器的報告裡,所以推送前的新增告警閘數不到它;沒人看還原輸出就等於沒擋。
- **專案開了 `TreatWarningsAsErrors` 時,上面那句不成立:稽核警告會變成錯誤,還原直接失敗。** 低、中風險的 NU1901、NU1902 也算。開全部模式的同一筆,把四個稽核代號排除,才維持只提醒(只在 Release 開、命令列 `-warnaserror`、專案檔蓋掉排除這三種讀屬性看不到的形狀在參考檔):

```xml
<PropertyGroup>
  <WarningsNotAsErrors>$(WarningsNotAsErrors);NU1901;NU1902;NU1903;NU1904</WarningsNotAsErrors>
</PropertyGroup>
```

- **什麼時候讀參考檔**:要跑對照、或對照沒中;要讓有高風險公告時還原直接失敗(選用的「要擋」寫法);只用內部套件來源;要放行個別公告;要讀弱點清單指令的結果。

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

### 資安自寫規則

規則包裡另有 11 條自寫的資安規則,全部在停放級:消費專案照〈回合結束檢查〉只宣告 `sgconfig.yml` 時不會載到它們,回合結束與推送前都不擋。它們只看寫法的形狀、分不出對錯的情形多(授權掛在群組、最小主機自動補中介軟體、字面字串其實是設定鍵名),要量過樣本外誤報才會升級;真正會擋的資安檢查是要建置的 Roslyn 分析器(上面的 `lint-project.json` 那條路)。

- 這 11 條:`cs-auth-read-token-no-validation`(型錄代號 SGC-6);`cs-auth-config-flag-false`(型錄代號 SGC-7);`cs-auth-cert-validation-disabled`(型錄代號 SGC-8);`cs-auth-cors-any-origin-with-credentials`(型錄代號 SGC-10);`cs-auth-addauthorization-without-fallbackpolicy`(型錄代號 SGC-11)——清單型,只列出來給人看;`cs-auth-http-endpoint-literal`(型錄代號 SGC-12);`cs-auth-tvp-literal-signing-key`(型錄代號 SGC-13);`cs-auth-signature-validator-returns-token`(型錄代號 SGC-14);`cs-auth-minimal-endpoint-without-authorization`(型錄代號 SGC-15);`cs-auth-useauthorization-without-prior-useauthentication`(型錄代號 SGC-17);`cs-auth-open-redirect-nonliteral`(型錄代號 SGC-18)。各條抓什麼、已知漏與誤報、出處列在型錄 `checks-catalog.md` 的〈告警型錄〉。
- 關簽章驗證(`RequireSignedTokens = false`、`ValidateIssuerSigningKey = false`)這 11 條都不抓,分析器 CA5404 也不管;目前沒有任何機檢。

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

效能的證據分兩種,像盤點倉庫:「這趟搬了幾箱」每次數都一樣,「這趟花了幾分鐘」看當天路況。**推送前只收數得出來的次數**——查了幾次資料庫、叫了幾次下游、計數器加了幾下;這些寫成一般的 xUnit 測試、綁 `[test:]` 就好,不需要基準工具。**毫秒與吞吐量只當交付證據**:跑測試那台機器量到的時間只反映那台機器,條款只能綁 `[manual:]`,把結果檔存下來給人看。來源:[[Projects/併發與效能表態要合約背書_計劃]] 2026-10-01 的裁定(推送前證據不收毫秒);業務計數器的寫法在上面〈指標當驗收證據〉。

### 查詢次數

- **數命令,不要只看結果對不對。** 把一道批次查詢改回「先查主檔、再對每一筆各查一次」(N+1),回傳的資料一模一樣,只斷言結果的測試照綠。
- **資料量放大、次數不變才算數。** 同一支測試跑 10 筆與 100 筆,斷言兩次送出的命令數相同;只跑一種資料量,寫死的次數會跟著資料量剛好對上。
- **計數器每支測試自己建、只掛在自己的 `DbContext` 上。** EF Core 用 `DbCommandInterceptor` 攔命令;下面的計數器是實例欄位,不是靜態的,平行測試互不影響。
- **塞資料與被測查詢用不同的 `DbContext`。** 塞資料那個不掛計數器,數到的才只有被測的那一段。
- 測試名一樣要夠獨特(理由同上一節):下面好例的方法名是 `Orders_with_lines_query_count_does_not_grow_with_rows`。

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

次數類綁 `[test:]`;講毫秒、百分位、吞吐量的只能 `[manual:]`,三要素(查詢式;時間窗;環境)與右中括號的規定同上一節。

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

- **EF Core 內建的查詢累計計數器(EF Core 9 起,Meter 名 `Microsoft.EntityFrameworkCore`)是整個程序共用的累計值。** 平行測試會量到彼此的查詢,跟上一節靜態 Meter 是同一個坑;測試裡數查詢用掛在自己 `DbContext` 上的攔截器,那個計數器留給營運觀測。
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
- **三支指令**:`lumos perf-assume check` 檢查假設檔自己寫得對不對(有格式錯回 2);`lumos perf-assume profile --source assumptions` 把端點流量整理成輪廓(JSON);`lumos perf-assume budget --results <結果檔>` 拿測試寫的結果檔對上限。第一支和第三支可以加 `--json`;第二支本來就只印 JSON,加了反而會被擋下回 2。**這一版只支援 PostgreSQL**:`engine` 照實寫別家(例 `mongodb`)時三支都印一句「這一版只支援 PostgreSQL」並回 3,意思是沒檢查到、不是格式錯;不要為了過檢查改成 `postgresql`。PostgreSQL 本身要寫成全小寫的 `postgresql`,寫成 `PostgreSQL`、`postgres` 或帶空白算格式錯、回 2。
- **端點鍵要逐字相同。** 假設檔的鍵、結果檔的方法加路由、工具整理出的輪廓,三處是逐字比對(方法會先轉大寫);尾端多一條斜線、參數名不同、參數約束寫法不同,都會被當成不同端點。三處都直接抄框架回報的路由樣板。

## 個資與外洩

個資流出去的路常常不是被攻破,是程式自己送出去的:回應多帶了欄位、記錄檔印了信箱與身分證字號、甲拿乙的編號就讀得到。這三條路掃描工具幾乎看不出來——程式裡沒有任何「危險寫法」,只是多給了或少比了一句。這一節講前兩條怎麼寫,加上請求那一側(多收了不該由使用者改的欄位);第三條(資源擁有者)用測試範本 T2 驗。

**裝了掃描工具不等於個資安全。** 下表是每條路現在誰在顧;最常見的那一條(讀到別人的資料),沒有哪一份掃描報告能當證據:CodeQL 查詢組裡有兩支相關的查詢,但只是啟發式的線索(`security-scans.md`〈這份證據沒涵蓋什麼〉有實測)。

| 外洩的路 | 誰顧 | 機器還是人 |
|---|---|---|
| 別人的資料我也讀得到(資源層級授權) | 測試範本 T2(`test-templates.md`);資安護欄「物件授權」類的行為證據 | 測試(人寫、機器跑);掃描工具只有啟發式線索、只認控制器,不能當證據 |
| 回應多給了欄位;請求多收了欄位(擁有者、角色這類不該由使用者改的) | 本節〈回應不多給欄位〉〈請求不直接綁實體〉;範本 T2 的 OWN05 只驗擁有者那一欄 | 人審;沒有機檢(OWN05 是測試,專案貼了並有人跑才驗) |
| 記錄檔、錯誤訊息印出個資 | 本節〈記錄檔遮罩〉 | 人審;可用 CodeQL 的專案另有一支啟發式查詢(`cs/exposure-of-sensitive-information`,只認變數與方法的名字),只能當線索、不能當證據 |
| 金鑰、連線字串進了版控 | 〈秘密掃描〉(專案自己跑):抓有固定格式的權杖與部分金鑰;連線字串密碼預設規則常抓不到,靠自訂規則或審查 | 機器只顧一部分(有裝工具時);沒裝是沒檢查;專案開了 `secret_scan.gate` 時推送前會掃(`lumos secret-scan`) |
| 用了有已知弱點的套件 | 〈套件弱點稽核〉與〈相依套件弱點掃描當資安證據〉 | 機器(稽核只提醒;登記成證據時只對宣告的編號負責,報告要人讀) |
| 注入(SQL、路徑、轉址) | 〈資安分析器配方〉;可用時另有〈污點分析(CodeQL)當資安證據〉 | 機器(CodeQL 的證據只對宣告的三條規則負責,其餘命中要人讀報告) |
| 個資本身被放進版控(種子資料、測試固定資料、匯出檔、資料庫傾印裡的真實姓名、信箱、身分證字號) | **沒人顧**:秘密掃描的規則只認權杖與金鑰,相依掃描、CodeQL 與範本 T2 都不看資料檔的內容 | 人:審查時看這次新增的資料檔(`.sql`、`.csv`、`.json`、傾印與匯出檔)裡是不是真人的資料;測試資料用造的。已經進版控的當成外洩處理——只刪那支檔,資料還在歷史裡 |
| 傳輸與存放沒加密、備份外流、誰能讀正式環境的資料 | 不在程式碼裡;部署層另外顧 | 人 |

### 回應不多給欄位

- **回應用專用的輸出型別,不直接把資料表實體回出去。** 實體直接序列化,它有什麼欄位就送什麼;日後實體加一個欄位(密碼雜湊、內部備註),所有回它的端點同一天開始外流,沒有任何一行端點程式被改到。
- **輸出型別用「列出要給的」,不用「標掉不給的」。** 在實體上逐個標 `[JsonIgnore]` 是預設全給、漏標就外流;輸出型別是預設不給、漏寫只是少一欄,會有人來問。

```csharp
// 壞例:實體直接回
app.MapGet("/members/{id:int}", (int id, MemberStore store) => store.Find(id));

// 好例:輸出型別只列要給的
public record MemberResponse(int Id, string Name, string Tier)
{
    public static MemberResponse From(Member m) => new(m.Id, m.Name, m.Tier);
}
app.MapGet("/members/{id:int}", (int id, MemberStore store) =>
    store.Find(id) is { } m ? Results.Ok(MemberResponse.From(m)) : Results.NotFound());
```

實測(2026-12-08,.NET SDK 9.0.117,同一筆會員資料用 `System.Text.Json` 序列化):

```text
壞例  {"Id":7,"Name":"王小明","Email":"ming@example.com","Phone":"0912345678","NationalId":"A123456789","Tier":"gold","PasswordHash":"pbkdf2$abc"}
好例  {"Id":7,"Name":"王小明","Tier":"gold"}
```

### 請求不直接綁實體

- **請求用只列可寫欄位的輸入型別,不直接把資料表實體(或跟它同形的型別)當請求內容綁進來。** 綁實體時,實體有什麼欄位、使用者就能寫什麼:甲改自己的資料時多送一個擁有者欄位,這一筆就變成別人的;多送角色或價格欄位同理。程式裡沒有任何危險寫法,掃描工具看不出來。
- **擁有者、角色、價格、狀態這類欄位一律由伺服器填**(從登入身分或既有資料來),不從請求讀。
- 這是微軟最小 API 教程與 OWASP API 安全十大風險 2023 第三項的建議(用輸入型別;不要自動把使用者的輸入綁進內部物件)。

```csharp
// 壞例:請求綁跟實體同形的型別,擁有者欄位跟著進來
public record NoteBody(string Text, string? OwnerId);
g.MapPut("{id:int}", (int id, NoteBody input, ClaimsPrincipal user, NoteStore store) =>
{
    if (store.Find(id) is not { } n || n.OwnerId != Uid(user)) return Results.NotFound();
    store.Set(n with { Text = input.Text, OwnerId = input.OwnerId ?? n.OwnerId });
    return Results.NoContent();
});

// 好例:輸入型別只列可寫的欄位,擁有者不在裡面
public record NoteInput(string Text);
g.MapPut("{id:int}", (int id, NoteInput input, ClaimsPrincipal user, NoteStore store) =>
{
    if (store.Find(id) is not { } n || n.OwnerId != Uid(user)) return Results.NotFound();
    store.Set(n with { Text = input.Text });
    return Results.NoContent();
});
```

實測(2026-12-08,.NET SDK 9.0.117,最小 API 小專案加測試範本 T2):壞例的寫法下(擁有者比對還在),範本的 OWN00 到 OWN04 五支全綠,只有 OWN05 紅;換成好例,六支全綠。**T2 前五支合格不代表欄位層級的授權過關**;OWN05 也只驗擁有者那一個欄位,角色、價格這類欄位要專案照樣自己加。

### 記錄檔遮罩

- **個資欄位標資料分類,記錄走產生器寫法。** 官方套件 `Microsoft.Extensions.Compliance.Redaction`(遮罩)加 `Microsoft.Extensions.Telemetry`(讓記錄器認得分類)。分類是一個專案自訂的屬性,標在型別的屬性或記錄方法的參數上;記錄方法用 `[LoggerMessage]` 產生。
- **兩處設定都要開**:記錄那邊 `EnableRedaction()`,服務那邊 `AddRedaction(...)` 指定每種分類用哪個遮罩器。沒指定的分類用預設的清空遮罩器(官方原文:「The `ErasingRedactor` is the default fallback redactor. If no redactor is configured for a data classification then the data will be erased.」)。

```csharp
public static class PrivacyTaxonomy
{
    public static string Name => "Privacy";
    public static DataClassification Pii => new(Name, nameof(Pii));
}

public sealed class PiiAttribute : DataClassificationAttribute
{
    public PiiAttribute() : base(PrivacyTaxonomy.Pii) { }
}

public record Member(
    int Id,
    [property: Pii] string Name,
    [property: Pii] string Email,
    [property: Pii] string Phone,
    [property: Pii] string NationalId,
    string Tier,
    string PasswordHash);

public static partial class Log
{
    [LoggerMessage(LogLevel.Information, "會員登入 {Email}")]
    public static partial void MemberSignedIn(this ILogger logger, [Pii] string email);

    [LoggerMessage(LogLevel.Information, "讀到會員 {Id} {Name} {Tier}")]
    public static partial void MemberLoaded(this ILogger logger, int id, [Pii] string name, string tier);

    // 壞例用:把整個物件攤開記
    [LoggerMessage(LogLevel.Information, "讀到會員(整個物件)")]
    public static partial void MemberLoadedWhole(this ILogger logger, [LogProperties] Member member);
}

// 啟動時
services.AddLogging(b => b.EnableRedaction());
services.AddRedaction(r => r.SetRedactor<StarRedactor>(new DataClassificationSet(PrivacyTaxonomy.Pii)));
```

`StarRedactor` 是專案要自己寫的,套件沒附(只照抄上面那段會編不過):繼承 `Redactor`,`GetRedactedLength` 回固定長度 3、`Redact` 把三顆星寫進目的緩衝區並回 3。

```csharp
// 壞例:一般的記錄寫法——遮罩開了也管不到
log.LogInformation("會員登入 {Email}", member.Email);
// 壞例:產生器寫法,但把整個物件攤開——沒標分類的密碼雜湊照印
log.MemberLoadedWhole(member);

// 好例:產生器寫法,逐個參數明列、個資參數帶分類
log.MemberSignedIn(member.Email);
log.MemberLoaded(member.Id, member.Name, member.Tier);
```

實測(2026-12-08,.NET SDK 9.0.117;`Microsoft.Extensions.Compliance.Redaction` 9.10.0、`Microsoft.Extensions.Telemetry` 9.10.0;記錄輸出用 JSON 格式的主控台,遮罩器是自己寫的、一律換成三顆星):

- **開了遮罩,產生器寫法、逐個參數明列**(好例):訊息是 `會員登入 ***` 與 `讀到會員 7 *** gold`,結構化欄位 `"Email":"***"`、`"Name":"***"`;記錄裡沒有密碼雜湊。
- **開了遮罩,一般寫法**:訊息與結構化欄位都是原文 `ming@example.com`。**遮罩對一般的記錄呼叫沒有作用。**
- **沒開遮罩,產生器寫法**:標了分類的值沒有印出來——訊息變成 `會員登入 (null)`,狀態裡寫 `Email=<omitted> ([Privacy:Pii])`。忘了開的方向是不印,不是照印。
- **沒標分類的欄位照印**(整個物件攤開的那個壞例):四個標了分類的欄位都是 `***`,但密碼雜湊沒標分類,開不開遮罩都原文印出 `"member.PasswordHash":"pbkdf2$abc"`。
- **在那個欄位標 `[LogPropertyIgnore]`,攤開的寫法就不印它**(實測)。但物件日後加的新欄位仍然是預設照印,所以好例用的是逐個參數明列。

### 常見的坑

- **以為開了遮罩就全部安全。** 遮罩只認「產生器寫法加分類」這一條路;專案裡既有的一般記錄呼叫、字串內插拼出來的訊息、例外訊息裡帶的個資,它都看不到。上面第二筆實測就是這個。
- **`[LogProperties]` 把整個物件攤開記,沒標分類的欄位照印。** 這是預設全給;物件日後加欄位,記錄就多印一欄。敏感型別照上面的好例逐個參數明列;一定要攤開時,每個欄位都要標分類或標 `[LogPropertyIgnore]`。
- **預設的清空遮罩器把值換成空字串**(官方原文:「replaces any input with an empty string」)。排查時分不出「本來就空」與「被遮掉」;要看得出來就自己指定遮罩器:固定記號;要能對帳時用**帶鑰匙的雜湊**(官方的 `SetHmacRedactor`,`Key` 與 `KeyId` 必填,鑰匙放秘密管理、不進原始碼;這裡沒實跑)。**不要用不帶鑰匙的雜湊**(SHA-256 之類):手機、身分證字號這種範圍小的值,整個範圍算一遍就對得回原文,等於沒遮。
- **輸出型別漏一層。** 外層用了輸出型別,裡面的巢狀屬性還是實體(會員回應裡帶整個地址實體),內層照樣全給。
- **個資不放網址路徑與查詢字串。** 信箱、身分證字號、電話放在網址裡(`/members?email=…`)時,框架的請求記錄、反向代理與 CDN 的存取記錄、瀏覽器歷史都會原文記下,這些都不經過上面的遮罩(弱點分類 CWE-598)。實測(`dotnet new web`,.NET SDK 9.0.117):`Microsoft.AspNetCore` 這一類的記錄層級是 `Information` 時,框架自己印一行 `Request starting HTTP/1.1 GET http://127.0.0.1:5077/?email=ming@example.com&nid=A123456789`,完整網址原文。範本附的 `appsettings.json` 把這一類設成 `Warning`,那時這一行不印——但別的環境的設定、前面的代理不歸這一支設定檔管。個資放請求內容,查詢用不透明的編號。
- **不開 EF Core 的敏感資料記錄。** `EnableSensitiveDataLogging()` 會把查詢參數的值(也就是使用者的資料)寫進記錄與例外訊息;官方說明只該在開發時開。正式環境會走到的程式路徑不要呼叫它(這一條照官方文件,這裡沒實跑)。
- **錯誤回應是另一條路。** 例外訊息、模型驗證錯誤把輸入原樣回給對方,或開發用的錯誤頁在正式環境沒關,個資與內部結構從這裡出去;這條不經過輸出型別。

### 誠實講的天花板

- **這一節沒有能當證據的機檢。** 有沒有直接回實體、有沒有用一般寫法記個資,工具鏈沒有接任何分析器;靠審查的人照這一節看,與專案自己的測試。可用 CodeQL 的專案,查詢組裡有一支 `cs/exposure-of-sensitive-information` 會報「名字像個資的變數寫進記錄」,但它只認變數與方法的名字(實測:參數 `email` 報、物件屬性 `m.Phone` 不報),只能當線索,不能當「記錄檔沒有個資」的證據。而且資安席只在風險分級判成高的代碼審才派(見 lumos-code-loop);其餘的推送,沒有哪個審查席會被要求照這一節看。有沒有現成的分析器能抓「端點回傳型別是資料表實體」,沒查。
- **官方文件沒有明寫遮罩只管產生器寫法。** 文件唯一的記錄範例是 `[LoggerMessage]` 加分類參數,沒有一句話說一般寫法不受保護;「不受保護」是這裡實跑量到的,只在上面那兩個套件版本驗過。
- **遮罩管不到框架自己寫的記錄。** 它只作用在你的程式用產生器寫法記的那幾行。ASP.NET Core 的請求記錄是框架自己寫的,網址裡的個資原文照印(〈常見的坑〉那一條實測)。HTTP 用戶端記錄、送去 OpenTelemetry 的記錄各自會不會遮,沒驗過;那些有各自的設定。遮罩那幾筆實測本身是主控台小程式,不是真的網站。
- **只管程式碼這一層。** 資料庫欄位加密、備份、誰能讀正式環境的記錄檔、外洩之後的通報流程都不在這裡。
- **分類標不標靠人。** 沒有東西檢查「這個欄位是個資卻沒標」。

## 選擇點

「改動選擇點」這道檢查([[Projects/改動選擇點都要有需求守住_計劃]]):改到的每一行,工具挑一個「長得很像、編得過、行為卻不同」的壞寫法換上去(例:`>` 換成 `>=`、`First` 換成 `FirstOrDefault`),跑這次碰到的計劃條款綁的測試。測試紅了表示有需求守住這一行;照綠表示沒有需求在看,推送前要人處置。操作流程(`choice-points` → `choice-kill` → 存活判讀與處置)跟 Kotlin 同一套,寫在 lumos-code-loop 講「改動選擇點」的那一段;這一節只寫 C# 專屬的部分([[Projects/CSharp選擇點回指_計劃]])。C# 的選擇點表在同資料夾的 `checks-catalog.md`(列號 `CS-` 開頭,乾節點 `CA-` 開頭)。

**怎麼打開**:要在 `.lumos/config.json` 明寫 C# 測試平台才會被要求。沒有設定檔、沒寫、profile 名打錯的專案,工具內部雖然會退回 `csharp-xunit` 當預設,但那不算宣告:選擇點不要求、不判、不唸。

單平台(設定檔是標準 JSON,工具用 `json.loads` 讀,不能寫 `//` 註解——照抄下面的區塊就好):

```json
{ "test_profile": "csharp-xunit",
  "test": { "run_cmd": "dotnet test --filter FullyQualifiedName~{method} --blame-hang-timeout 120s --blame-hang-dump-type none" } }
```

多平台(`platforms` 裡每個平台的 profile 名都要是工具認得的,有一個打錯就整份不算宣告):

```json
{ "default_platform": "api",
  "platforms": {
    "api": { "profile": "csharp-xunit", "root": ".",
             "run_cmd": "dotnet test --filter FullyQualifiedName~{method} --blame-hang-timeout 120s --blame-hang-dump-type none" } } }
```

另外要裝 ast-grep(`brew install ast-grep`);沒裝時 `choice-points` 回 3、推送那一道只提醒不擋。

**生效日**:C# 有自己的生效日(工具裡的常數),環境變數 `LUMOS_CHOICE_SINCE_CSHARP=YYYY-MM-DD` 可以單獨提前或延後;沒設它而舊的 `LUMOS_CHOICE_SINCE` 有設時,取那個值與 C# 常數較晚的一天(舊變數設成未來的日期仍然是全部語言的總開關)。不是 `YYYY-MM-DD` 形狀的值(空字串、`off`)當沒設。

**`run_cmd` 怎麼寫**:

- 一整條 shell 命令字串,用 `{method}` 放測試名;讓 `dotnet test` 自己還原、自己建置。暖身、基準跑的都是這條指令原樣。跑壞法時只有一種情況工具會動它:同一處壞法配第二支以後的測試、而且工具確定上一次建置的就是同一份壞版(上一次有結果、沒逾時、沒有編譯錯誤、檔案修改時間有錯開),會在 `dotnet test` 後面加 `--no-build` 沿用那次建置,省掉重複編譯;沿用那一次沒有結果就照原指令重跑,判定只看原指令那一次。整套一起跑(沒有 `{method}`)、包裝腳本、一條指令裡有兩處 `dotnet test` 的寫法不沿用。懷疑沿用判錯時設 `LUMOS_SKIP_CHOICE_CS_REUSE=1` 關掉重跑(只認 `1`)。你自己在 `run_cmd` 寫 `--no-build` 照舊會被開跑前檢查擋下(見下)。
- **存活寫回成子條款時父條款怎麼來**(`situation-rule --point`):C# 不做逐測試覆蓋,帳上沒有「經過這一行的條款」,所以父條款候選來自**計劃範圍**——這支檔的家節點(Systems 底下管這支檔的那篇筆記)連到計劃〈範圍〉的哪幾項、那幾項底下帶 `[scope:N]` 的條款。恰好一條就自動寫成它的子條款,兩條以上會擋下請人帶 `--parent S<n>`(候選照跟這次條款文字的相似度由高到低列,前 5 條印全文、其餘只列編號);範圍項沒有連到這支檔的家節點、或那幾項底下沒有帶 `[scope:N]` 的條款時沒有候選,**也會擋下**、列出這份計劃的頂層條款(不再安靜寫成最後一條):照訊息在範圍項補上家節點連結與 `[scope:N]` 再跑,或直接帶 `--parent S<n>`,真的要寫成頂層條款就明講 `--parent none`。需求缺口那一道(判讀第 1、2 層才寫、`--gap`)跟 Kotlin 相同。
- **開跑前檢查擋四樣**(只管選擇點這條路:`choice-kill` 與 `situation-rule --point`;合約測試閘與一般的 `guard kill` 不檢查)。擋下時不跑、離開碼 2、計劃與治理帳都不動:
  1. `--no-build`:壞法編不過時會拿上一次的舊 dll 跑出綠燈。`dotnet build && dotnet test --no-build` 這種自己先建置的寫法也擋。
  2. `--no-restore`:隔離工作樹沒有 `obj`,第一次跑一定要還原套件。
  3. `--blame-crash`、`--blame-crash-dump-type`、`--blame-crash-collect-always` 任一個:崩潰傾印沒有「不傾印」的寫法,壞法造成堆疊溢位時會寫出幾 GB 的檔。
  4. 帶了 `--blame-hang`、`--blame-hang-timeout`、`--blame-hang-dump-type` 任一個,卻沒有 `--blame-hang-dump-type none`;或任何一個 `--blame-hang-dump-type` 的值不是 `none`(先寫 `none` 再寫 `full` 也擋);值加了引號也擋(`--blame-hang-dump-type "none"`、`'none'`:這道檢查不解析引號、照字面比,值不要加引號,寫成 `--blame-hang-dump-type none`):每個掛住的壞法會寫一個幾 GB 的傾印檔。
- 檢查是在**整條指令字串上找字**(不解析 shell):選項名前後只要不是字母、數字、底線、連字號就算一個整詞,所以包裝指令、`cd x &&`、`bash -lc '…'`、括號子殼 `( … )`、緊接 `;`、`|`、`&&` 的都看得到(`--no-buildx`、篩選值 `Name~--no-build` 不算);代價是多擋:註解或引號字串裡剛好出現這些字(例:行尾註解寫「不要加 --no-build」)也會擋,把那個字拿掉就過。反方向:選項寫在專案自己的包裝腳本裡(`run_cmd` 是 `./test.sh {method}`)時工具看不到——`--no-build`、`--no-restore` 會讓暖身不過(基準不綠),傾印選項則擋不到,自己要顧。
- **強烈建議加 `--blame-hang-timeout <秒數> --blame-hang-dump-type none`**(兩個一起,過得了開跑前檢查)。有些壞法會讓測試掛住(迴圈條件換掉、等待換掉取消權杖);不加的話每個掛住的壞法要等到工具的逾時才收(基準耗時的 5 倍、下限秒數、暖身那次的耗時三者取大;冷建置慢的專案多半就是暖身那次的耗時,可能是幾分鐘),幾個掛住的壞法就會吃掉大半總時限,而且工具自己被強殺時,掛住的測試會變成孤兒一直佔著 CPU,要手動收掉。
- **多測試專案的方案不要帶 `RunConfiguration.TreatNoTestsAsError=true`**。專案骨架的預設指令 2026-12 起不再帶它(合約測試改讀結果檔判綁的那支有沒有跑過),舊設定自己帶的要從 `run_cmd` 拿掉;方案含兩個以上測試專案時,篩選對不到的那個專案會回離開碼 1,基準一定紅。基準不綠而 `run_cmd` 把它設成 true 時,工具會多印一句「多測試專案的方案帶這個旗標會讓基準變紅(篩選對不到的那個專案回離開碼 1),拿掉 TreatNoTestsAsError 再跑」。拿掉之後「篩選對不到測試卻離開碼 0」由下面「跑不出結果」那一道接住,不會被當成存活。
- 平台設定寫 `compile_check: true` 或 `coverage: true` 對 C# 平台沒有作用,各印一行提醒、其餘照跑(C# 不做合批編譯、不做逐測試覆蓋;合併快篩也只認 Gradle,每次印一行「這次不合併」)。

**選擇點這條路額外帶六個環境變數**(暖身、基準、每個壞法的子程序都帶;專案原本設了同名變數時以工具帶的為準,只有記憶體上限 `DOTNET_GCHeapHardLimit` 例外:你的環境已經設了就用你的值;合約測試閘帶其中五個、不帶記憶體上限那一個——那個上限是替跑壞法設的,合約測試跑的是正常程式;一般的 `guard kill` 六個都不帶):

| 變數 | 值 | 做什麼 |
|---|---|---|
| `MSBUILDDISABLENODEREUSE` | `1` | 關掉常駐的編譯程序:不關的話,上一個壞法的建置被逾時砍掉之後,常駐程序還會把壞版的 dll 寫回去,下一個壞法就在壞版上判定 |
| `DOTNET_CLI_USE_MSBUILD_SERVER` | `0` | 同上 |
| `UseSharedCompilation` | `false` | 同上 |
| `VSTestLogger` | `trx` | 讓測試平台把每支測試的結果寫成結果檔;工具讀檔裡的類別全名、方法名與結果來判「哪支測試紅了」,不讀主控台文字(語系、`-v q`、自訂顯示名稱都不影響) |
| `VSTestResultsDirectory` | 每次跑新建的暫存資料夾 | 結果檔寫到這裡,讀完就刪 |
| `DOTNET_GCHeapHardLimit` | `100000000`(十六進位,4GB) | .NET 的 GC 堆積上限:刪掉一句陳述的壞法可能讓測試一路吃記憶體(實測每秒約 1.7GB)直到逾時,有上限就提早失敗。大型方案編譯需要更多記憶體時,在自己的環境設一個更大的值(十六進位、不加 0x),工具不會蓋掉;設的是 `DOTNET_GCHeapHardLimitPercent`(百分比)或舊前綴的 `COMPlus_GCHeapHardLimit`、`COMPlus_GCHeapHardLimitPercent` 也算,工具就不帶這一個;設成空字串或空白不算(.NET 當成沒設,工具照帶) |

**綁定的測試名建議寫成 `類別.方法`**(例 `[test:OrderTests.Total_Negative]`;類別段可以再帶命名空間,巢狀類別寫 `Outer.Nested.方法`)。骨架指令的篩選是包含式的(`FullyQualifiedName~`),只綁 `Total` 會連別的類別的 `Total` 一起跑:只綁方法名、而基準那一次同名方法跑到兩個以上類別時,這條綁定**一律是弱證據**(不算殺掉、要人處置),訊息會請你改綁 `類別.方法`。泛型測試類別在結果檔裡的類別全名寫法沒有實測過,綁 `類別.方法` 對不上時同樣落到弱證據,這種類別先只綁方法名。

**會記成「跑不出結果」的情形**(都要人處置,不會記成殺掉也不會記成存活):

- **壞法編不過**:那一次的輸出有 `….cs(行,欄): error <代碼>` 這種錯誤行。C# 不像 Kotlin 會自動換同一行的下一個候選,每一筆都要人看:壞法本身不適用就 `lumos lint-waive choice:<檔>:<行> --note "不適用:<理由>"`。
- **沒有讀到任何測試結果**(不看離開碼,離開碼 0 也算)。工具印的原因:「沒有讀到任何測試結果:可能是篩選對不到測試、`run_cmd` 自己帶了 `--logger` 或 `--results-directory`、專案用的是 Microsoft.Testing.Platform、測試主機當掉、或綁定的測試被跳過(例如連線字串沒設定時的 SkippableFact)」。逐項:
  - 篩選對不到測試:綁定名打錯、或測試不在 `run_cmd` 跑得到的專案裡。
  - `run_cmd` 自己帶了 `--results-directory`,或自己帶了 trx 以外的記錄器(例 `--logger console`):結果檔不會寫進工具的資料夾。實測 `run_cmd` 自己帶 `--logger trx` 時工具的資料夾仍有結果檔、照常判(訊息字樣沒有分這兩種);最省事是兩個選項都不要帶。
  - 專案用 Microsoft.Testing.Platform(新的測試平台):這一版不認,它不走上面那兩個環境變數。
  - 測試主機當掉。
  - **綁定的測試全部被跳過**:結果檔裡被跳過的(`NotExecuted`)不算有結果;全部都是被跳過的就記跑不出結果,原因後面多一句「這一次有 N 筆結果、全部是被跳過的」。常見於要連資料庫的 `SkippableFact`:本機沒設連線字串時整支跳過,等於沒有測試在守。
- 逾時、基準不綠:跟 Kotlin 相同。落在暖身或基準的「沒有結果」照基準不綠記。

**沒碰到計劃被擋「無規格」時的出口**:生效日起,宣告了 C# 平台的專案改到 `.cs` 正式碼、卻沒碰到任何進行中計劃,推送前會擋「無規格」(跟 Kotlin 相同;這一擋在讀放行檔之前,逐行放行救不了)。

- 正路:補 `lands_in` 或連結,讓改動碰到計劃。
- 臨時要推(例如熱修):在那個 shell 把 `LUMOS_CHOICE_SINCE_CSHARP` 設成未來的日期再推;推出去時誠實層會照實印 C# 沒被看,不是悄悄放過。
- 用圖形介面或編輯器推送、環境變數帶不進去時:補 `lands_in` 讓改動碰到計劃,之後缺紀錄的行可以逐行放行。
- 缺紀錄而 C# 的建置環境在這台機器跑不起來(套件還原不了、開跑前檢查過不了又改不了 `run_cmd`):逐行放行標不適用,或同樣把 `LUMOS_CHOICE_SINCE_CSHARP` 設成未來的日期再推。
- C# 型錄或規則包壞了(在工具鏈裡、專案修不了):先把 `LUMOS_CHOICE_SINCE_CSHARP` 設成未來的日期再推,並回報工具鏈;圖形介面帶不進環境變數時,改在終端機帶著它推這一次。

**哪些檔不挑**:

- **自動產生的檔**:路徑裡有一段是 `Migrations`、`obj`、`bin`;檔名以 `.Designer.cs`、`.designer.cs`、`.g.cs`、`.g.i.cs`、`.generated.cs`、`ModelSnapshot.cs` 結尾;或檔案開頭的註解裡有 `<auto-generated` 或 `<autogenerated`(只看第一行程式之前的註解)。`choice-points` 與推送前那一道各印一行「略過(自動產生的檔):N 支有改動的檔」。`.editorconfig` 裡「這支檔是自動產生的」那種設定不讀;漏掉的用逐行放行處置。
- **測試檔**:平台版面設定認得的測試資料夾之外,把路徑的每一段(檔名先去掉副檔名)再用 `.` 切開,任一分段以大寫 T 的 `Test` 或 `Tests` 結尾,或某一分段剛好等於 `Testing`、`TestUtilities`、`TestUtils`、`TestHelpers`、`TestCommon`、`TestSupport`、`TestFixtures` 之一,就算測試檔(`OrderServiceTest.cs`、`MyApp.Tests/Orders/PricingFacts.cs`、`UITests.cs`、`MyApp.Tests.Common/Builders.cs`、`MyApp.TestUtilities/Fakes.cs`、`src/Shop/Testing/Fake.cs` 算;`Latest.cs`、`Contest/Foo.cs`、`MyApp.Testimonials/X.cs` 不算)。判法只看名字:不照命名的測試輔助檔(一般專案裡的 `Fixtures/OrderBuilder.cs`)會被當正式碼(多擋,逐行放行);正式碼的檔名剛好以 `Test` 結尾(`ConnectionTest.cs`)、或正式碼放在剛好叫 `Testing` 這類字樣的資料夾裡,會被當測試檔而不挑。
- **不是 UTF-8 的檔不檢查**:C# 編譯器吃得下 Big5、UTF-16 的原始檔,但工具不猜編碼(猜錯會把檔寫壞)。這種檔印一行「編碼不是 UTF-8,沒檢查」(UTF-16 的檔 git 會當成二進位,印的是「git 當成二進位檔、沒有逐行差異,沒檢查」),算進沒檢查到:推送前只提醒、記帳、不擋。要被檢查就把檔存成 UTF-8(帶不帶位元組順序記號都可以)。
- `using` 匯入行(`using var`、`using (…)` 這種陳述照算)、`namespace` 開頭的行、註解與字串裡的內容(含內插字串的洞)不挑;`#if DEBUG` 區塊裡的行照挑,存活時用放行處置。

**退版前把綁定改回方法名**:舊版工具(退掉這次改動的版本,或另一台還沒更新的機器)不會切點號,綁成 `類別.方法` 的 C# 條款會被判成懸空、擋下那份計劃。退版前(或要讓舊版的機器也過)先把這些綁定改回只寫方法名。找出它們:

```
grep -rnE 'test:[^]]*\.[^]]*\]' docs/<專案的知識圖譜>/
```

(列出綁定名帶點號的條款行,再挑出 C# 平台的。)改回方法名之後,同名方法跑到兩個類別的那些綁定會回到弱證據,這是退版的代價。只想暫時關掉 C# 選擇點不必退版:設 `LUMOS_CHOICE_SINCE_CSHARP=9999-12-31`。

## 審查常挑的三類（對照 lumos 審查帳）
另寫一套、路徑包含、JSON 沒驗形狀三類的 C# 寫法與機檢對照在 `analyzer-recipe.md`〈審查常挑的三類〉([[Projects/審查發現收成檢查規則_計劃]])。

### 什麼情況該記
只看程式碼就能判斷對錯、寫得出壞例與好例的問題，出現一次就記（審查、有人當場糾正、上線或 CI 才抓到都算）：`lumos finding-rules note cancellation --lang csharp --ref <出處> --bad <壞例> --good <好例> --by <誰>`（不是審查發現的加 `--from 糾正|上線|CI`）。
例：`await db.SaveChangesAsync();` 對 `await db.SaveChangesAsync(ct);`。業務規則、喜好、已有 lint 會抓的用 `--skip` 記理由。條件全文：`lumos-code-loop` 的 `reference.md`〈什麼情況該記〉。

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
