---
type: project
status: doing
created: 2026-12-04
updated: 2026-12-04
tags:
  - type/project
  - status/doing
  - scope/guards-gates
lands_in:
  - Systems/pitfalls-code-loop
  - Systems/test-guard
  - Systems/回合結束寫法檢查
  - Systems/規格閘
related:
  - "[[Projects/改動選擇點都要有需求守住_計劃]]"
  - "[[Projects/Android測試防竄改檢查_計劃]]"
  - "[[Projects/Android的detekt推送前真的擋_計劃]]"
---
# CSharp後端平移總路線_計劃

## 白話

最近幾週替 Android 加的機制(推送前真的擋的檢查、寫法型錄、選擇點回指、測試防竄改、資安、架構範本、效能),平移成 C#/.NET 後端版,讓使用者在新工作每天寫 C# 時真的用得到。這篇只排**總順序與每層的邊界**;每一層各自開計劃、各自過設計審。

## 為什麼

使用者 2026-12-04 原話:「最近幾週的改動，我們圍繞在Android上加了許多機制，我想對照C#讓這些機制也能平移到C#開發使用」,並貼了一份後端職缺技能清單(微服務、DDD、分散式交易與補償、對帳、Redis、RabbitMQ、Kubernetes、OAuth2/JWT、Azure DevOps、可觀測性、用 AI 自動化測試與代碼審查)。問目的時答「前者」(=新工作裡真的拿來寫 C#,不是面試作品);方向選「照 Android 骨架一層一層平移,開頭先實測盤點」,並同意把選擇點回指排到第二層。

PRIOR-ART: 每層優先借 .NET 既有工具,不自建:Roslyn 分析器與 SARIF(檢查閘)、ast-grep 的 C# 文法(選擇點與回合結束檢查;ast-grep 官方支援語言清單含 C#)、ArchUnitNET(架構測試,實測場地已在用)、coverlet(覆蓋率)、Testcontainers for .NET(整合測試帶真服務)、BenchmarkDotNet/k6(效能)。Stryker.NET 是 .NET 現成的變異測試工具,第二層設計時要先比對它跟「每行挑一個最易混淆寫法」的選擇點做法差在哪,再決定借用或只借跑測試那段。

RETIRE-IF: 使用者不再以 C# 為主要工作語言,或六層裡某層連續兩個月在 C# 專案零觸發,那一層就停止擴充、只維持不壞。

## 實測盤點(2026-12-04)

場地:LandmarkMember(.NET 9、xUnit、ArchUnitNET、已接 lumos)的 `--shared` 暫存複本,用工具鏈主線那支 `scripts/lumos` 跑。CMS_Landmark 是 .NET Framework 4.6、Stockify 沒有測試專案,都不當場地。

**最危險的是「看起來通過、其實沒檢查」**(都回 0,使用者看不出來):

1. **推送判定放行、告警其實沒跑**:專案的 C# 檢查宣告沒有檔案佔位,新增告警閘回「沒檢查到」,但推送判定回「可以推」;推送前掛鉤只轉印含「提醒/受波及合約測試/表態閘/安全證據」字樣的行,「這次改動沒有被檢查」那行被吞掉(已親手重跑確認)。
2. **檢查宣告只建一個專案**:改到同方案其他專案的 `.cs`,新增告警閘回「乾淨」,實際有 CS0168 與 `.Result`。
3. **選擇點**:改了 `if`、`>=`,回「改到的行 0」(已親手重跑確認);只看 `.kt`,語法規則寫死 Kotlin。
4. **測試防竄改**:對合約綁的測試加 `Skip`、刪 `InlineData`、刪斷言,全部 0 條;只認 Kotlin/Java 的 `@Test`(已親手重跑確認)。
5. **回合結束寫法檢查掛鉤**:只在宣告裡有 ast-grep 規則包時才動;沒有 C# 規則包 → 一聲不吭(讀程式判斷,沒在真會談觸發)。

**明說不支援的**:測試品質掃描與收證(要 JUnit XML,dotnet 預設產 TRX)、架構範本(只收 android)。

**本來就能用的**(跟語言無關):風險分級(有 C# 題,但認不得 `X.Tests/` 這種測試路徑)、合約測試閘(專案要設測試指令)、測試地圖、測試分層、改檔推筆記、檔案認家、放行與規則帳、資安盤點。

**場地本身的前提**:LandmarkMember 內附的工具停在 2026-08-17,沒有上述新指令,而推送掛鉤讀的是專案自己那份。要在場地上真的生效,得先在那個 repo 跑工具更新;那個 repo 有別的會談的未提交改動,更新前要先問使用者。

## 分層順序(照盤點校正後)

| 層 | 內容 | 為什麼排這裡 |
|---|---|---|
| 0 誠實層 | Kotlin 專屬的機制碰到 `.cs` 時明說「沒檢查」;推送判定把「沒被檢查」轉給人看 | 最小、跨全部機制,先止住靜默放行 |
| 1 C# 檢查閘真的擋(實作完成 2026-12-05,[[Projects/CSharp檢查閘真的擋_計劃]]) | 要整個專案一起編的工具另寫一支整專案宣告檔,閘把改動前、現在兩版各整棵取出來各跑一次再比;改到的檔沒被報告涵蓋要講、被程式內註記關掉的新告警要提醒、連帶編譯錯誤也算 | 每天推送都會碰到 |
| 2 型錄與選擇點回指 | csharp-idioms 擴成有查證的型錄,含後端業務寫法(冪等、補償、對帳捨入、訊息重送、快取一致、JWT 驗證);C# 選擇點表、ast-grep C# 規則、dotnet 編譯檢查與 TRX/coverlet | 選擇點要的「易錯寫法清單」就是型錄,一起寫一次 |
| 3 測試防竄改與範本 | [[Projects/CSharp測試守衛_計劃]](test-guard 認 C# 與綁定測試讀結果檔;專案檔判定、風險分級認 C# 測試路徑、測試品質收證、測試範本見該計劃〈要人裁〉八);認 C# 測試專案(看專案檔內容有沒有參照測試框架,不看資料夾名;從第 1 層移來);test-guard 認 `[Fact]`/`[Theory]`/`Skip=`/`Assert.*`;測試品質收證吃 TRX;測試範本(WebApplicationFactory + Testcontainers 帶真 Redis/RabbitMQ/SQL Server) | 第 2 層之後才有 C# 測試的判讀基礎 |
| 4 資安、架構、回合結束檢查 | OAuth2/JWT 等資安靜態檢查、ArchUnitNET 目標架構範本(DDD/Clean Architecture)、C# ast-grep 規則包接回合結束掛鉤 | 依賴第 2 層的規則包 |
| 5 效能與可觀測性 | BenchmarkDotNet 或 k6 基準取代 Macrobenchmark;OpenTelemetry/Prometheus 指標當驗收證據 | 後端對應物差最多,放最後 |

**第 1 層設計時校正的兩件事(2026-12-05)**:

- 原本排的「SARIF v1 讀錯規則代號」重現不出來:在 LandmarkMember 複本真跑 dotnet 產的 v1 報告,規則代號讀得對,所以第 1 層沒有這一項。
- 「風險分級認 C# 測試路徑」移到第 3 層:設計審指出只看資料夾名會把 `Shop.ABTests/` 這類正式模組當測試,而且那個樣式有十多個消費端會一起變窄;第 3 層本來就要認 C# 測試專案,到時看專案檔內容判。在那之前 `Foo.Tests/` 底下的檔照舊當正式碼掃(偏嚴、不漏)。

## 不做

- 不碰 CMS_Landmark 這類 .NET Framework 舊專案的支援。
- 不替 Android 專屬的實機驗收、Compose 指標做 C# 版;改由第 5 層的後端對應物取代。
- 這篇不寫任何一層的條款;條款寫在各層自己的計劃。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 分層順序 | 本篇〈實測盤點〉在 LandmarkMember 複本實跑的結果 | 實測 2026-12-04:在 LandmarkMember 複本實跑各項檢查,結果記在本篇〈實測盤點〉 |
| 借用 Stryker.NET 做變異 | C# 的差異式變異沿用官方工具,不自寫;細節在用到的那一層計劃逐一查證 | https://stryker-mutator.io/docs/stryker-net/introduction/ |
| 借用 Roslyn 分析器做靜態檢查 | C# 的寫法檢查沿用 .NET 內建的程式碼分析,不自寫;細節在用到的那一層計劃逐一查證 | https://learn.microsoft.com/dotnet/fundamentals/code-analysis/overview |

REVISIT:2027-01-15 回頭看第 0、1 層上線了沒;沒上線就重排或縮小範圍。
