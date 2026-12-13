# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
<!-- C# 目標架構的開關資料(lumos arch-template csharp 讀這支;Projects/CSharp架構守衛_計劃 範圍 3、4)。
     改這支等於改產生器的產出:規則與 ArchUnitNET 測試的唯一來源在這裡。規則內容對照 DDD 目標架構範本的 25 條(A、T、G、D、N、P 六組)。
     格式跟 Android 那支相同:每塊從一行「=== <種類> <條件> [convention]」開始,到下一個 === 行為止;塊頭以外的文字原樣進產出。
       種類:node(節點的非規則部分)、rule(一條 RULE 行,產出時縮兩格放進 summary)、code(測試專案各檔的非測試部分)、
             test(一支 [Fact] public void 方法;同名的兩塊條件要互斥);塊頭帶 convention 的測試不對應 RULE 行。
       另有 frag:「=== frag <條件> <大寫名>」定義一個照開關換字的佔位字,內文就是要換進去的字;名字只能用大寫字母與底線(不收數字)。
             同一個名字的各塊條件要互斥(同一組開關有兩塊成立就拒絕);某組開關下被用到、卻沒有任何一塊成立的名字,產生器照「不認得的佔位字」拒絕
             (沒被用到的名字不查)。內文裡不能再放佔位字:frag 換進去之後不會再掃一次。
       條件:* 是一律收;否則寫 開關=選項,多個用逗號連(全部成立才收)。開關與選項以產生器 csharp 那列的開關表為準。
     佔位字:{{FIELDS}} 規則的必有欄位;{{ROOT}} 根命名空間;{{ROOT_RE}} 同上、點號跳脫過(放進正規式用);
       {{SCOPE_LIST}} 範圍目錄的 C# 字串清單;{{SCOPE_TEXT}} 範圍目錄的人讀清單;{{NODE_TITLE}} 節點標題;{{SWITCHES}} 這次的開關組合;
       {{NEW}}(frag)規則主詞「不在舊檔清單上」的條件,legacy=all 是空的;{{LENIENT}}(frag)主詞被扣光時不算失敗,legacy=all 是空的——
         只給「主詞是整層」的規則式用;主詞可以合理地空的規則式(專案還沒有那一類型別)兩種模式都直接寫 .WithoutRequiringPositiveResults(),
         哪條屬於哪一類照 Projects/CSharp架構守衛_計劃 範圍 3 的逐條表;整層沒載到另由 A00 紅(兩種模式都有)。
       {{NOT_VALUE}}(frag)N04 把純資料排除在領域服務之外的條件:ddd=full 用值物件標記,ddd=lite 沒有那個標記、改排除 record。
       {{OR_DOMAIN_EVENT}}(frag)G03 要不要把領域事件算進去:events=none 是「沒有領域事件機制」,整段不出。
       {{LEGACY_PROJECT}}(frag)專案檔規則開頭那一行:new-only 時專案檔列在舊檔清單上就跳過那一條,all 是一行註解。
       {{MODULE_LIST}} 業務模組名的 C# 字串清單(排序過);{{MODULE_TEXT}} 同上的人讀清單;沒給 --context 時兩個都是空字串。
     衍生開關 bizmod:不由使用者明給,有給 --context(業務模組)是 on、沒給是 off;塊頭可以寫 bizmod=on / bizmod=off 當條件,開關說明不列它
       (有給時開關說明尾端另加「、業務模組=A,B」)。模組的成員是「某一層底下以模組名開頭」或「某一層的技術段底下以模組名開頭」的命名空間,
       技術段是 EventHandlers、Services、Persistence、Contracts、Controllers 五個(改這五個要同步改產生器的 _ARCH_TPL_CSHARP_CONTEXT_RESERVED);
       公開型別是應用層的 <模組>.Contracts 與領域層的 <模組>.Events(或它們底下)。Projects/CSharp模組邊界守衛_計劃。
     名字結尾的比對一律寫 HaveNameMatching(NameEndsWith("A|B")):泛型型別在組件裡叫 Name`1,直接用 HaveNameEndingWith 會漏掉。
     命名空間的比對一律是「它或它底下」:寫死的名字用 ResideInNamespaceOrBelow("X.Y"),用樣式的以 (\.|$) 收尾。不准用不帶 OrBelow 的 ResideInNamespace(名字)——
       ArchUnitNET 的這個條件是全名相等,X.Y.Z 不算;放在 Should 那邊子資料夾會誤紅,放在 That 那邊子命名空間整批沒查到(設計審 r2 正確性席;有測試擋)。
     測試專案是多支檔:每支檔前面一行「// ── 檔案:<路徑> ──」是檔界標頭,存檔時照它拆開、那一行不存。
     每支 .cs 的 using 一律寫在 namespace 那一行之後、命名空間一律帶 global::,內文要寫全名時也帶 global::(有測試擋):
       根命名空間有一段跟測試碼用到的名字同名(--root Types、Shop.Assert、Shop.System)時,寫在檔頭的 using 會被那個命名空間蓋掉、
       不帶 global:: 的全名會指到專案自己的命名空間,整份編不過(設計審 r3 邊界席實跑 CS0118)。
     產生器不知道專案裡有哪些型別:各層用組件名載入(Assembly.Load),規則要認的幾個型別集中在 Anchors 用全名找,專案叫別的名字就改那幾行。
     改完跑 python3.14 scripts/test_lumos.py -k arch_template_csharp(8 種組合逐一驗 lint、規則數、測試名對得上;modules 第一版只有 multi;
       events=none 是「沒有領域事件機制」,T02、T03、G07 與 N02 的事件處理那半都不出,規則數是 25、22、18、16;
       有 --context 時多 M01、M02 兩條規則與 M00 一支防空轉,規則數是 27、24、20、18);
     C# 編不編得過、規則會不會紅,預設的測試驗不到(只比對產出文字、不跑 dotnet)。改完在裝了 .NET SDK 的機器上跑
       LUMOS_ARCH_DOTNET=1 LUMOS_TEST_TIMEOUT=0 python3.14 scripts/test_lumos.py -k arch_template_csharp_fixture(約六分鐘):把 repo 裡的 DDD 範本夾具展開,
       八種組合的基線與情境表每一列各跑一次 dotnet test,紅的規則與過數要等於表上的期望值。 -->
=== frag legacy=all NEW

=== frag legacy=new-only NEW
.And().FollowCustomPredicate(NotLegacy, "不在舊檔清單上")
=== frag legacy=all LENIENT

=== frag legacy=new-only LENIENT
.WithoutRequiringPositiveResults()
=== frag ddd=full NOT_VALUE
.And().DoNotImplementInterface(Anchors.ValueObject)
=== frag ddd=lite NOT_VALUE
.And().AreNotRecord()
=== frag events=outbox OR_DOMAIN_EVENT
 || Anchors.IsA(Anchors.DomainEvent, t)
=== frag events=none OR_DOMAIN_EVENT

=== frag legacy=all LEGACY_PROJECT
// --legacy all:專案檔一律照目標審
=== frag legacy=new-only LEGACY_PROJECT
if (LegacyList.Files.Contains(ProjectFile(project))) { return; } // 專案檔列在舊檔清單上:照舊鄰居審,這一條先跳過;從清單畢業之後才檢查
=== node *
---
type: system
status: doing
responsibility: 照分層加 DDD 寫的 C# 後端新功能該遵守的寫法;不管任何程式檔,規則套用的目錄由 .lumos/config.json 的 arch_targets 宣告
aliases:
  - C# 架構規則
  - 後端分層規則
tags:
  - type/system
  - status/doing
summary: |-
=== rule *
RULE:領域層不相依應用層、基礎設施層與 API 層。違反長怎樣:領域類別的方法收 IClock(應用層的型別) [test:A01_領域層不相依應用層_基礎設施層_API層] {{FIELDS}}
=== rule *
RULE:應用層不相依基礎設施層與 API 層,用例只認介面、實作由組裝根注入。違反長怎樣:用例建構子收 FakePaymentGateway [test:A02_應用層不相依基礎設施層與API層] {{FIELDS}}
=== rule *
RULE:API 層對基礎設施層只准碰註冊服務的 DependencyInjection,不碰倉儲實作與 DbContext。違反長怎樣:控制器注入 ShopDbContext 自己查資料 [test:A03_API層只准碰基礎設施層的DependencyInjection] {{FIELDS}}
=== rule *
RULE:API 層不碰領域層的聚合,只認得 DomainException;對外一律經應用層的 View。違反長怎樣:控制器注入 IOrderRepository、把 Order 原樣回傳 [test:A04_API層不碰領域層的聚合_只認得DomainException] {{FIELDS}}
=== rule *
RULE:領域層不出現 EF Core、ASP.NET Core 與資料庫驅動的型別(認得哪幾家看架構測試 Layers.cs 的 FrameworkNamespaces 清單,專案用別家要自己補)。違反長怎樣:領域類別掛 [Index]、[Table],或方法收 HttpContext [test:A05_領域層不出現EFCore與ASPNET的型別] {{FIELDS}}
=== rule *
RULE:應用層不出現 EF Core、ASP.NET Core 與資料庫驅動的型別(認得哪幾家看架構測試 Layers.cs 的 FrameworkNamespaces 清單,專案用別家要自己補)。違反長怎樣:用例注入 DbContext 並呼叫 SaveChangesAsync,或回傳 IActionResult [test:A06_應用層不出現EFCore與ASPNET的型別] {{FIELDS}}
=== rule *
RULE:交易邊界屬於用例,API 層不碰 IUnitOfWork。違反長怎樣:控制器注入 IUnitOfWork 自己存檔 [test:T01_API層不碰交易邊界_IUnitOfWork] {{FIELDS}}
=== rule events=outbox
RULE:應用層不直接發訊息,事件只能先進 outbox;IMessagePublisher 只給 outbox 轉送程式用。違反長怎樣:用例先 PublishAsync 再存檔 [test:T02_應用層不直接發訊息_IMessagePublisher只給outbox轉送程式用] {{FIELDS}}
=== rule events=outbox
RULE:事件處理不自己存檔,交易由 outbox 轉送程式統一提交。違反長怎樣:事件處理注入 IUnitOfWork 自己 SaveChanges [test:T03_事件處理不自己存檔_交易由outbox轉送程式統一提交] {{FIELDS}}
=== rule ddd=full
RULE:聚合內實體的建構子與會改狀態的方法不公開,要改只能呼叫聚合根的方法。違反長怎樣:OrderNote 有公開建構子與公開的 Rewrite [test:G01_聚合內實體的建構子與方法不得公開] {{FIELDS}}
=== rule ddd=full
RULE:實體與聚合根的屬性沒有公開的 set。違反長怎樣:聚合根加 public string Status { get; set; },外層直接 order.Status = Paid [test:G02_實體與聚合根的屬性不得有公開的set] {{FIELDS}}
=== rule ddd=full
RULE:領域層的公開屬性與方法不把可變集合露出去。違反長怎樣:聚合根加 public List<string> Skus { get; },外層直接 order.Lines.Add(...) [test:G03_領域層的公開成員不得把可變集合露出去] {{FIELDS}}
=== rule ddd=full
RULE:倉儲介面只給聚合根、一個聚合根一個,聚合內的實體沒有自己的倉儲。違反長怎樣:新增 IOrderLineRepository 逐筆改訂單明細 [test:G04_倉儲介面只給聚合根_一個聚合根一個] {{FIELDS}}
=== rule ddd=full
RULE:聚合之間只用識別碼參照,不持有別的聚合根物件;要連動由用例或領域事件協調。違反長怎樣:Invoice 有欄位 private readonly Order _order [test:G05_聚合之間只用識別碼參照_不持有別的聚合根物件] {{FIELDS}}
=== rule ddd=full
RULE:值物件密封而且不可變,要新值就建新物件。違反長怎樣:class Weight : IValueObject { public decimal Kilograms { get; set; } } [test:G06_值物件要密封而且不可變] {{FIELDS}}
=== rule ddd=full,events=outbox
RULE:領域事件是密封的 record,放在聚合底下的 Events 命名空間。違反長怎樣:OrderShipped 是一般類別、有 set、放在 Orders 命名空間 [test:G07_領域事件是密封的record_放在聚合底下的Events命名空間] {{FIELDS}}
=== rule *
RULE:名稱以 Request、Response、Dto 結尾的型別只能放在 API 層的 Contracts。違反長怎樣:應用層新增 OrderDto [test:D01_名稱以Request_Response_Dto結尾的型別只能放在API層的Contracts] {{FIELDS}}
=== rule *
RULE:領域層沒有給外面看的資料形狀,型別名不以 View、Model、Dto 結尾。違反長怎樣:領域層新增 OrderSummaryModel [test:D02_領域層型別名不以View_Model_Dto結尾] {{FIELDS}}
=== rule *
RULE:倉儲介面放領域層;倉儲實作放基礎設施層的 Persistence 而且不公開。違反長怎樣:應用層新增公開的 CachedOrderRepository [test:N01_倉儲介面放領域層_實作放基礎設施層的Persistence而且不公開] {{FIELDS}}
=== rule events=outbox
RULE:控制器放在 API 層的 Controllers 而且密封;事件處理放在應用層的 EventHandlers、名稱以 Handler 結尾而且密封。違反長怎樣:根命名空間放一個沒密封的 HealthController [test:N02_控制器放在API層的Controllers_事件處理放在應用層的EventHandlers] {{FIELDS}}
=== rule events=none
RULE:控制器放在 API 層的 Controllers 而且密封。違反長怎樣:根命名空間放一個沒密封的 HealthController [test:N02_控制器放在API層的Controllers而且密封] {{FIELDS}}
=== rule modules=multi
RULE:命名空間跟著組件走,組件名就是命名空間的開頭。違反長怎樣:在領域專案裡宣告 namespace Shop.Infrastructure.Hacks,騙過以命名空間寫的規則 [test:N03_命名空間跟著組件走_組件名就是命名空間的開頭] {{FIELDS}}
=== rule *
RULE:領域服務放在領域層的 Services,名稱以 Policy 或 Service 結尾、密封、沒有可變狀態。違反長怎樣:class OrderHelper { public int Calls { get; set; } } [test:N04_領域服務放在Services_名稱以Policy或Service結尾_沒有可變狀態] {{FIELDS}}
=== rule modules=multi
RULE:領域專案沒有任何套件、專案、框架參考。違反長怎樣:領域專案檔加一條 PackageReference [test:P01_領域專案沒有任何套件_專案_框架參考] {{FIELDS}}
=== rule modules=multi
RULE:應用專案的專案參考只准領域專案(可以少、不可以多),不掛框架參考,套件不含 EF Core、ASP.NET Core 與資料庫驅動(清單同 Layers.cs 的 FrameworkNamespaces,別家要自己補)。違反長怎樣:應用專案檔加 Microsoft.EntityFrameworkCore [test:P02_應用專案只參考領域專案_不掛資料庫與網頁框架的套件] {{FIELDS}}
=== rule modules=multi
RULE:基礎設施專案的專案參考只准應用與領域專案(可以少、不可以多),不參考 API 專案、不掛 ASP.NET 框架。違反長怎樣:基礎設施專案檔加 FrameworkReference Microsoft.AspNetCore.App [test:P03_基礎設施專案不參考API專案_也不掛ASPNET框架] {{FIELDS}}
=== rule bizmod=on
RULE:業務模組之間只透過對方的公開型別相依(應用層的 Contracts、領域層的 Events),不碰對方的聚合、用例與實作。違反長怎樣:付款模組的用例直接注入訂單模組的 IOrderRepository [test:M01_業務模組之間只透過對方的公開型別相依] {{FIELDS}}
=== rule bizmod=on
RULE:業務模組的公開型別不相依任何模組內部的型別,別的模組拿到它不會順帶碰到內部。違反長怎樣:訂單模組 Contracts 裡的 OrderSnapshot 帶一個 Order 欄位 [test:M02_業務模組的公開型別不相依模組內部的型別] {{FIELDS}}
=== node *
---
# {{NODE_TITLE}}

> 白話:這篇是「照分層加 DDD 寫的 C# 後端新功能」該長什麼樣的規則清單。專案在 .lumos/config.json 的 arch_targets 宣告哪些目錄照這篇審,架構對齊審查席就改拿上面的 RULE 行當標準,不再要求新程式跟舊鄰居長得一樣;範圍外的舊碼照舊比鄰居。

這篇由 `lumos arch-template csharp` 產出,開關:{{SWITCHES}}。範圍目錄:{{SCOPE_TEXT}}。

- 換開關:用新的開關重跑產生器,換掉這篇與架構測試專案;舊檔清單不要重產(重產會把採用後新寫的檔也凍成舊檔)。
- 範圍要涵蓋四個層專案(領域、應用、基礎設施、API 各一個目錄):架構測試固定載入這四層,專案檔規則也到範圍目錄底下找四支專案檔。
- 新增專案:`.lumos/config.json` 的 arch_targets 與架構測試 Layers.cs 裡的 `ScopeDirs` 各加一個目錄。
- 架構測試專案要加進方案檔(`dotnet sln add`);沒加的話在方案層級跑 `dotnet test` 不會跑到它、也不報錯。
- 每條規則由架構測試專案裡同名的測試守;綁測試時用類別全名加方法名,避免別的測試專案有同名方法一起被跑。
- 規則認得的型別(DomainException、IUnitOfWork 這幾個)集中在架構測試的 Anchors,專案裡叫別的名字就改那裡,不要改規則。
- 主詞可以合理地空的規則(專案還沒有領域服務、還沒有 Dto)不會因為「沒有東西可查」而紅;整層沒載到由 A00 那支測試紅。
- 舊檔清單逐檔列路徑,架構測試把路徑轉成型別名來扣:同一個型別只要有一份宣告(partial 的另一半)寫在清單外的檔,整個型別就不算舊。
- 舊檔清單 `.lumos/arch-legacy.json` 各棧共用一個檔:同一個 repo 還有別的棧(例如 Android)也採用了目標架構時,兩邊的路徑記在同一個 files 陣列;已經有這個檔就把新產的 files 併進去,不要整份覆蓋。
- 改主意(new-only 改成 all):只從 files 拿掉這篇範圍目錄底下的路徑;別的棧的路徑留著,整個檔只有在沒有別的棧用它時才刪(別的棧的架構測試找不到清單檔會紅)。
- 規則裡講「放在某個命名空間」一律算它或它底下:Api.Contracts.Orders 算在 Api.Contracts 裡;只是開頭幾個字相同的 Api.ContractsLegacy 不算。
- 架構測試專案是 xunit v2 的寫法;方案用 xunit v3 的話照專案檔開頭的註解換四處(兩個套件、OutputType、一行 using)。
=== node bizmod=on

業務模組:{{MODULE_TEXT}}(由 --context 宣告)。模組之間只准經對方的公開型別相依,其餘一律當成對方的內部。
- 模組的成員:放在某一層底下、以模組名開頭的命名空間(例:領域層的 Orders 底下),或某一層的技術段底下、以模組名開頭的命名空間(例:應用層 EventHandlers 底下的 Orders)。技術段是 EventHandlers、Services、Persistence、Contracts、Controllers。
- 模組的公開型別:應用層該模組底下的 Contracts(放給別的模組呼叫的介面與資料形狀),與領域層該模組底下的 Events(領域事件),以及它們底下。
- 不受模組規則管的位置:各層的根命名空間、技術段本身(沒有再分模組的那一層,例:直接放在 EventHandlers 底下的處理程式)、SeedWork、Abstractions,以及沒宣告的模組。
- 公開型別的名字不以 Request、Response、Dto 結尾(那三種只能放 API 層的 Contracts,D01 會紅);給別的模組看的資料形狀用 Snapshot、Info 這類名字。
- 新增或改名模組:用新的 --context 重跑產生器;手改的話,架構測試 Layers.cs 的 Modules、這一段的模組清單與開頭的開關說明三處一起改。
- 模組名打錯、或模組還沒有任何型別時,M00 那支測試紅(不然模組規則會空轉照綠)。
=== node bizmod=off

沒宣告業務模組:模組之間的相依沒檢查;要檢查就用 --context 重跑產生器。
=== code *
// ── 檔案:tests/{{ROOT}}.Architecture.Tests/{{ROOT}}.Architecture.Tests.csproj ──
<Project Sdk="Microsoft.NET.Sdk">
  <!-- 架構規則測試專案(lumos arch-template csharp 產出;開關:{{SWITCHES}})。
       TargetFramework 與專案參考的路徑照方案實際的樣子改;方案已經用 Directory.Build.props 統一掛測試套件的話,刪掉這裡重複的那幾行;
       方案用中央套件管理(Directory.Packages.props)的話,拿掉下面四條 PackageReference 的 Version、版本寫進那支檔(不然還原時報 NU1008)。
       存完要把這個專案加進方案檔:dotnet sln add tests/{{ROOT}}.Architecture.Tests;沒加的話在方案層級跑 dotnet test 不會跑到它、也不報錯。
       加完實際跑一次 dotnet test,確認這個專案的測試數不是零。
       這份是 xunit v2 的寫法(套件 xunit 2.x 配 TngTech.ArchUnitNET.xUnit)。方案用 xunit v3 的話下面四處要一起換;只換或只刪其中幾行,
       v2 版的擴充會把 xunit v2 的 Assert 帶進來跟 v3 撞名(CS0433),或找不到命名空間(CS0234),編不過:
         1. 套件 xunit 換成 xunit.v3;  2. 套件 TngTech.ArchUnitNET.xUnit 換成 TngTech.ArchUnitNET.xUnitV3(版號相同);
         3. 上面的 PropertyGroup 加一行 OutputType 設成 Exe(xunit v3 的測試專案是可執行檔);
         4. ArchitectureRules.cs 開頭的 using global::ArchUnitNET.xUnit; 換成 using global::ArchUnitNET.xUnitV3;。 -->
  <PropertyGroup>
    <TargetFramework>net9.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
    <IsPackable>false</IsPackable>
    <IsTestProject>true</IsTestProject>
  </PropertyGroup>
  <ItemGroup>
=== code modules=multi
    <ProjectReference Include="..\..\src\{{ROOT}}.Api\{{ROOT}}.Api.csproj" />
    <ProjectReference Include="..\..\src\{{ROOT}}.Infrastructure\{{ROOT}}.Infrastructure.csproj" />
    <ProjectReference Include="..\..\src\{{ROOT}}.Application\{{ROOT}}.Application.csproj" />
    <ProjectReference Include="..\..\src\{{ROOT}}.Domain\{{ROOT}}.Domain.csproj" />
=== code *
  </ItemGroup>
  <ItemGroup>
    <PackageReference Include="Microsoft.NET.Test.Sdk" Version="17.13.0" />
    <PackageReference Include="xunit" Version="2.9.3" />
    <PackageReference Include="xunit.runner.visualstudio" Version="3.0.0" />
    <PackageReference Include="TngTech.ArchUnitNET.xUnit" Version="0.13.5" />
  </ItemGroup>
</Project>
// ── 檔案:tests/{{ROOT}}.Architecture.Tests/Layers.cs ──
// 層定義(lumos arch-template csharp 產出;開關:{{SWITCHES}})
namespace {{ROOT}}.Architecture.Tests;

// using 寫在 namespace 之後(不是檔頭)、命名空間一律帶 global:::這樣匯入的名字(Types()、Classes()、Assert、File…)先於外層命名空間被找到。
// 寫在檔頭的話,根命名空間有一段叫 Types、Assert 這類名字時,那個命名空間會蓋掉匯入的名字、整份編不過(CS0118);
// 不帶 global:: 的話,根有一段叫 System 時連 using System; 這一行都會指到專案自己的那個命名空間。
using global::System;
using global::System.Collections.Generic;
using global::System.IO;
using global::System.Linq;
using global::System.Text;
using global::ArchUnitNET.Domain;
using global::ArchUnitNET.Fluent;
using global::ArchUnitNET.Loader;
using static global::ArchUnitNET.Fluent.ArchRuleDefinition;
using Assembly = global::System.Reflection.Assembly;
using Type = global::System.Type;

/// <summary>各層載入一次、全部規則共用。產生器不知道專案裡有哪些型別,所以用組件名載入;名字打錯或專案沒被參考,載入就丟例外、測試紅。</summary>
internal static class Layers
{
    // 範圍目錄(相對 repo 根):要跟 .lumos/config.json 的 arch_targets 同步,新增專案時兩邊各加一個
    public static readonly string[] ScopeDirs = { {{SCOPE_LIST}} };

    // repo 根:往上找含 .lumos/config.json 的資料夾;找不到就讓測試紅,不靜默變綠
    public static readonly string RepoRoot = FindRepoRoot();

    /// <summary>範圍目錄底下的 .cs 與 .csproj(相對 repo 根、用 / 分段、NFC、排序),整個測試行程只走訪一次,專案檔規則與舊檔清單共用。
    /// 不進去的目錄:專案根(放著 .csproj 的那個目錄)底下的 bin 與 obj、名字以點開頭的(這兩種 .NET SDK 預設不編)、node_modules、連結目錄。
    /// 不在專案根的 bin、obj(src/X/Sub/obj)SDK 照編,所以照走。node_modules 只有網頁專案的 SDK 預設不編,一般專案照編;
    /// 這裡一律不進去(裡面動輒上萬支不相干的檔),代價是放在裡面的 .cs 這裡看不到。連結目錄不進去是因為內建的整棵樹走訪會跟進目錄連結,
    /// 連結指回上層時會一路繞到路徑太長為止;代價是經由連結目錄編進來的 .cs 這裡看不到。</summary>
    public static readonly string[] ScopeFiles = WalkScopes();

=== code modules=multi
    public static readonly Assembly DomainAssembly = Assembly.Load("{{ROOT}}.Domain");
    public static readonly Assembly ApplicationAssembly = Assembly.Load("{{ROOT}}.Application");
    public static readonly Assembly InfrastructureAssembly = Assembly.Load("{{ROOT}}.Infrastructure");
    public static readonly Assembly ApiAssembly = Assembly.Load("{{ROOT}}.Api");

    public static readonly global::ArchUnitNET.Domain.Architecture Arch =
        new ArchLoader().LoadAssemblies(DomainAssembly, ApplicationAssembly, InfrastructureAssembly, ApiAssembly).Build();

    // 一層一個組件:層=組件
    public static readonly IObjectProvider<IType> DomainLayer = Types().That().ResideInAssembly(DomainAssembly).As("領域層");
    public static readonly IObjectProvider<IType> ApplicationLayer = Types().That().ResideInAssembly(ApplicationAssembly).As("應用層");
    public static readonly IObjectProvider<IType> InfrastructureLayer = Types().That().ResideInAssembly(InfrastructureAssembly).As("基礎設施層");
    public static readonly IObjectProvider<IType> ApiLayer = Types().That().ResideInAssembly(ApiAssembly).As("API 層");
=== code *

    /// <summary>領域層的命名空間(含底下各層)。</summary>
    public const string DomainNamespace = @"^{{ROOT_RE}}\.Domain(\.|$)";

    /// <summary>不准出現在領域層與應用層的框架(EF Core、ASP.NET Core、資料庫驅動與資料存取套件)。這是一份前綴清單,不是偵測:
    /// 只認得列在這裡的幾家,專案用別的 ORM 或驅動要自己加。命名空間(A05、A06)與套件名(P02)都拿這一條比。</summary>
    public const string FrameworkNamespaces = @"^(Microsoft\.(EntityFrameworkCore|AspNetCore|Data\.Sqlite|Data\.SqlClient)|System\.Data\.SqlClient|Npgsql|MySql\.Data|MySqlConnector|Oracle\.ManagedDataAccess|MongoDB\.(Driver|Bson)|Pomelo\.EntityFrameworkCore|Dapper)(\.|$)";

    /// <summary>「型別名以這幾個字之一結尾」的正規式(用 | 分開)。泛型型別在組件裡的名字帶反引號加個數的尾巴(PagedResponse`1),
    /// 先讓過那段尾巴再比結尾;直接用 HaveNameEndingWith("Response") 看不到泛型型別。</summary>
    public static string NameEndsWith(string alternatives) => "(" + alternatives + @")(`[0-9]+)?$";
=== code legacy=new-only

    /// <summary>規則主詞用的條件:不在舊檔清單上(舊檔照舊鄰居審,這裡跳過;被相依的對象照整層算,不扣)。</summary>
    public static bool NotLegacy(IType type) => !LegacyList.IsLegacy(type.FullName);
=== code bizmod=on

    /// <summary>宣告的業務模組(lumos arch-template csharp --context;排序過)。新增或改名模組時,這裡、目標節點的模組清單與開關說明一起改。</summary>
    public static readonly string[] Modules = { {{MODULE_LIST}} };

    /// <summary>「屬於這些模組」的命名空間樣式:某一層底下以模組名開頭({{ROOT}}.Domain.Orders),或某一層的技術段底下以模組名開頭
    /// ({{ROOT}}.Application.EventHandlers.Orders);只是開頭幾個字相同的(OrdersOld)不算。</summary>
    public static string MemberPattern(IEnumerable<string> names) =>
        @"^{{ROOT_RE}}\.(Domain|Application|Infrastructure|Api)\.((EventHandlers|Services|Persistence|Contracts|Controllers)\.)?(" + string.Join("|", names) + @")(\.|$)";

    /// <summary>「在這些模組的公開型別裡」的命名空間樣式:應用層的 &lt;模組&gt;.Contracts 與領域層的 &lt;模組&gt;.Events,或它們底下;
    /// 只是開頭幾個字相同的 ContractsLegacy 不算。</summary>
    public static string PublicPattern(IEnumerable<string> names) =>
        @"^{{ROOT_RE}}\.(Application\.(" + string.Join("|", names) + @")\.Contracts|Domain\.(" + string.Join("|", names) + @")\.Events)(\.|$)";
=== code *

    private static string FindRepoRoot()
    {
        for (var dir = new DirectoryInfo(AppContext.BaseDirectory); dir != null; dir = dir.Parent)
        {
            if (File.Exists(Path.Combine(dir.FullName, ".lumos", "config.json")))
            {
                return dir.FullName;
            }
        }

        throw new InvalidOperationException("往上找不到含 .lumos/config.json 的資料夾:架構測試不知道 repo 根在哪(從 " + AppContext.BaseDirectory + " 開始找)");
    }

    private static string[] WalkScopes()
    {
        var found = new List<string>();
        var pending = new Stack<string>();
        foreach (var dir in ScopeDirs)
        {
            var abs = Path.Combine(RepoRoot, dir);
            if (Directory.Exists(abs))
            {
                pending.Push(abs);
            }
        }

        while (pending.Count > 0)
        {
            var dir = pending.Pop();
            foreach (var file in Directory.EnumerateFiles(dir))
            {
                if (file.EndsWith(".cs", StringComparison.Ordinal) || file.EndsWith(".csproj", StringComparison.Ordinal))
                {
                    found.Add(Path.GetRelativePath(RepoRoot, file).Replace('\\', '/').Normalize(NormalizationForm.FormC));
                }
            }

            var projectRoot = Directory.EnumerateFiles(dir, "*.csproj").Any();
            foreach (var sub in Directory.EnumerateDirectories(dir))
            {
                var name = Path.GetFileName(sub);
                var skip = ((name == "bin" || name == "obj") && projectRoot) || name == "node_modules" || name.StartsWith(".", StringComparison.Ordinal)
                    || (File.GetAttributes(sub) & FileAttributes.ReparsePoint) != 0;
                if (!skip)
                {
                    pending.Push(sub);
                }
            }
        }

        return found.Distinct(StringComparer.Ordinal).OrderBy(path => path, StringComparer.Ordinal).ToArray();
    }
}

/// <summary>規則認得的幾個型別,用全名到對應的組件裡找(產生器不能寫 typeof)。專案裡叫別的名字就改這裡的字串;
/// 找不到時用到它的那幾條規則會紅,並說是哪個名字。這裡只列這組開關的規則用得到的名字。</summary>
internal static class Anchors
{
=== code ddd=full
    public static Type AggregateRoot => Find(Layers.DomainAssembly, "{{ROOT}}.Domain.SeedWork.AggregateRoot");
    public static Type Entity => Find(Layers.DomainAssembly, "{{ROOT}}.Domain.SeedWork.Entity");
    public static Type ValueObject => Find(Layers.DomainAssembly, "{{ROOT}}.Domain.SeedWork.IValueObject");

    /// <summary>type 是不是 anchor 或它的衍生。基底型別是泛型(Entity&lt;TId&gt;,全名寫成 Entity`1)時 anchor 是開放泛型,
    /// 反射的 IsAssignableFrom 對開放泛型一律回否(Order 繼承的是封閉的 Entity&lt;Guid&gt;),所以改沿基底鏈與介面找「泛型定義等於 anchor」的那一層。</summary>
    public static bool IsA(Type anchor, Type type)
    {
        if (!anchor.IsGenericTypeDefinition)
        {
            return anchor.IsAssignableFrom(type);
        }

        for (var current = type; current is not null; current = current.BaseType)
        {
            if (current.IsGenericType && current.GetGenericTypeDefinition() == anchor)
            {
                return true;
            }
        }

        return type.GetInterfaces().Any(i => i.IsGenericType && i.GetGenericTypeDefinition() == anchor);
    }

=== code ddd=full,events=outbox
    public static Type DomainEvent => Find(Layers.DomainAssembly, "{{ROOT}}.Domain.SeedWork.IDomainEvent");
=== code *
    public static Type DomainException => Find(Layers.DomainAssembly, "{{ROOT}}.Domain.SeedWork.DomainException");
    public static Type UnitOfWork => Find(Layers.ApplicationAssembly, "{{ROOT}}.Application.Abstractions.IUnitOfWork");
=== code events=outbox
    public static Type MessagePublisher => Find(Layers.ApplicationAssembly, "{{ROOT}}.Application.Abstractions.IMessagePublisher");
    public static Type DomainEventHandler => Find(Layers.ApplicationAssembly, "{{ROOT}}.Application.EventHandlers.IDomainEventHandler");
=== code *
    public static Type InfrastructureRegistration => Find(Layers.InfrastructureAssembly, "{{ROOT}}.Infrastructure.DependencyInjection");

    private static Type Find(Assembly assembly, string fullName) =>
        assembly.GetType(fullName)
        ?? throw new InvalidOperationException("組件 " + assembly.GetName().Name + " 裡找不到型別 " + fullName + ":規則靠這個名字認它,專案裡叫別的名字就改 Layers.cs 的 Anchors");
}
=== code legacy=new-only
// ── 檔案:tests/{{ROOT}}.Architecture.Tests/LegacyList.cs ──
// 舊檔清單讀取(lumos arch-template csharp 產出;只有 --legacy new-only 有這支)
namespace {{ROOT}}.Architecture.Tests;

// using 寫在 namespace 之後,理由見 Layers.cs 開頭
using global::System;
using global::System.Collections.Generic;
using global::System.IO;
using global::System.Linq;
using global::System.Text;
using global::System.Text.Json;
using global::System.Text.RegularExpressions;

/// <summary>舊檔清單(.lumos/arch-legacy.json)記的是逐檔路徑,ArchUnitNET 讀的是編好的組件、只認型別名,這裡把路徑轉成型別全名:
/// 每支 .cs 讀原始碼,去掉註解與字串之後照大括號走一遍,抽命名空間與型別宣告。巢狀的命名空間累加前綴、並列的各算各的;
/// 泛型型別的名字帶個數(Box&lt;T&gt; 記成 Box`1),跟組件裡的名字一致。清單檔不存在、讀不出 files 陣列,丟例外讓測試紅,不靜默當成空清單。
/// 型別全名判不出來的檔(見 NamesIn)不丟例外:逐檔記進 Unresolved,由 L00 那支測試一次列出來;那些檔的型別當成不在清單上。
/// 巢狀型別記成 外層+內層(跟組件裡的全名一致),不記成頂層名:清單外新檔裡的巢狀 Foo,不會讓清單上同命名空間的頂層 Foo 失去豁免。
/// 型別名用正規式抽,可能多收不存在的名字。多收在清單那一邊,只是多一個對不到型別的名字;多收在新檔那一邊、又剛好跟清單上某個頂層型別
/// 同名同命名空間時,那個舊型別會被當成新的照查(偏嚴,不會少查)。</summary>
internal static class LegacyList
{
    private static readonly Regex CommentOrString = new Regex(@"//[^\n]*|/\*.*?\*/|""""""+.*?""""""+|@""(?:[^""]|"""")*""|""(?:[^""\\\n]|\\.)*""|'(?:[^'\\\n]|\\.)+'", RegexOptions.Singleline);

    // 一次掃出五種東西:命名空間宣告(第 1 組是名字、第 2 組是 ; 或 {)、型別宣告(第 3 組是名字、第 4 組是泛型參數那段)、單獨的 { 與 }、分號。
    // 型別名前面的 @(逐字識別字,class @event)不收進名字:組件裡那個型別就叫 event。命名空間名裡的 @ 這裡不認(那支檔的命名空間會抽不到)。
    private static readonly Regex Token = new Regex(@"\bnamespace\s+([\w.]+)\s*([;{])|\b(?:class|struct|interface|enum|record(?:\s+(?:class|struct))?)\s+@?(\w+)(?:\s*<([^<>]*)>)?|[{};]");

    /// <summary>型別全名判不出來的檔(相對路徑、在不在舊檔清單上)。要排在 LegacyTypes、NewTypes 前面:那兩個算的時候會往這裡加。</summary>
    public static readonly List<(string File, bool Listed)> Unresolved = new List<(string File, bool Listed)>();

    /// <summary>清單上的路徑(相對 repo 根、NFC)。</summary>
    public static readonly HashSet<string> Files = ReadFiles();

    /// <summary>清單上的檔宣告過的型別全名。</summary>
    public static readonly HashSet<string> LegacyTypes = TypeNames(Files.Where(f => f.EndsWith(".cs", StringComparison.Ordinal)), true);

    /// <summary>範圍目錄裡、不在清單上的 .cs 宣告過的型別全名:同一個型別只要有一份宣告(partial 的另一半)寫在新檔,就不算舊——
    /// 不然在新檔替舊類別加一半 partial 就能躲過全部規則。代價:整個型別失去豁免,舊半邊原有的違規會一起冒出來。</summary>
    public static readonly HashSet<string> NewTypes =
        TypeNames(Layers.ScopeFiles.Where(f => f.EndsWith(".cs", StringComparison.Ordinal) && !Files.Contains(f)), false);

    /// <summary>這個型別算不算舊檔:巢狀型別(Outer+Inner)一律看最外層;泛型個數留著比(Box`1 與 Box`2 是兩個型別,不互相搶豁免)。</summary>
    public static bool IsLegacy(string fullName)
    {
        var plus = fullName.IndexOf('+');
        var name = plus >= 0 ? fullName.Substring(0, plus) : fullName;
        return LegacyTypes.Contains(name) && !NewTypes.Contains(name);
    }

    private static HashSet<string> ReadFiles()
    {
        var path = Path.Combine(Layers.RepoRoot, ".lumos", "arch-legacy.json");
        if (!File.Exists(path))
        {
            throw new InvalidOperationException($"找不到舊檔清單 {path}:這個測試專案照 new-only 產出,要靠它跳過舊檔(要全部照目標審,用 --legacy all 重產測試專案)");
        }

        using var doc = JsonDocument.Parse(File.ReadAllText(path));
        return new HashSet<string>(
            doc.RootElement.GetProperty("files").EnumerateArray().Select(e => (e.GetString() ?? "").Normalize(NormalizationForm.FormC)),
            StringComparer.Ordinal);
    }

    private static HashSet<string> TypeNames(IEnumerable<string> relPaths, bool listed)
    {
        var names = new HashSet<string>(StringComparer.Ordinal);
        foreach (var rel in relPaths)
        {
            var abs = Path.Combine(Layers.RepoRoot, rel);
            if (!File.Exists(abs))
            {
                continue; // 清單上已經刪掉的檔:lumos doctor 會提醒,這裡不紅
            }

            var found = NamesIn(CommentOrString.Replace(File.ReadAllText(abs), " "));
            if (found == null)
            {
                Unresolved.Add((rel, listed));
                continue;
            }

            names.UnionWith(found);
        }

        return names;
    }

    /// <summary>一支檔(已去掉註解與字串)宣告的型別全名;判不出來回 null。
    /// 照大括號走:namespace X { 開一層(巢狀的累加成 X.Y,收尾後回到外層,並列的各算各的),namespace X; 整支檔都算它。
    /// 型別宣告之後的第一個 { 是它的本體:裡面再宣告的型別記成 外層+內層(多層就 A+B+C),跟組件裡巢狀型別的全名一致。
    /// 型別宣告到它的 { 或 ; 之間不會再有型別宣告,這段期間再看到的不收(where T : class where U : struct 的「class where」不是型別);
    /// 沒有本體的宣告(record A(int X);)到分號為止,後面的大括號不算它的。
    /// 判不出來的三種:兩個以上的檔案範圍命名空間;檔案範圍與區塊命名空間混用;命名空間宣告不只一個而大括號對不起來
    /// (常見於 #if 兩邊各開一個 namespace、共用一個收尾——前處理指令這裡不解讀,兩邊的宣告都會看到)。
    /// 只有一個(或沒有)命名空間宣告時不看大括號對不對得起來:對不起來就看不出誰包誰,整支檔的型別都當成那個命名空間底下的頂層型別
    /// (#if 包住半個方法的檔照樣讀得出來;代價是那支檔的巢狀型別會被記成頂層名)。</summary>
    private static List<string>? NamesIn(string text)
    {
        var precise = new List<string>();
        var bare = new List<string>();
        var declared = new List<string>();
        var fileScoped = new List<string>();
        var open = new Stack<(char Kind, string Name)>(); // 'n' 命名空間、't' 型別的本體、'b' 其他大括號
        string? pending = null; // 剛看到、還在等本體的型別名
        var balanced = true;
        foreach (Match m in Token.Matches(text))
        {
            if (m.Groups[1].Success)
            {
                pending = null;
                declared.Add(m.Groups[1].Value);
                if (m.Groups[2].Value == ";")
                {
                    fileScoped.Add(m.Groups[1].Value);
                }
                else
                {
                    open.Push(('n', m.Groups[1].Value));
                }
            }
            else if (m.Groups[3].Success)
            {
                if (pending != null)
                {
                    continue;
                }

                var name = m.Groups[3].Value + (m.Groups[4].Success ? "`" + (m.Groups[4].Value.Count(c => c == ',') + 1) : "");
                var scopes = open.Reverse().ToList();
                var prefix = string.Join(".", fileScoped.Concat(scopes.Where(x => x.Kind == 'n').Select(x => x.Name)));
                var outer = string.Join("+", scopes.Where(x => x.Kind == 't').Select(x => x.Name));
                bare.Add(name);
                precise.Add((prefix.Length > 0 ? prefix + "." : "") + (outer.Length > 0 ? outer + "+" : "") + name);
                pending = name;
            }
            else if (m.Value == ";")
            {
                pending = null;
            }
            else if (m.Value == "{")
            {
                open.Push(pending != null ? ('t', pending) : ('b', ""));
                pending = null;
            }
            else
            {
                pending = null;
                if (open.Count > 0)
                {
                    open.Pop();
                }
                else
                {
                    balanced = false;
                }
            }
        }

        balanced = balanced && open.Count == 0;
        if (declared.Count <= 1)
        {
            return balanced ? precise : bare.Select(name => (declared.Count == 1 ? declared[0] + "." : "") + name).ToList();
        }

        var mixed = fileScoped.Count > 1 || (fileScoped.Count == 1 && declared.Count > 1);
        return balanced && !mixed ? precise : null;
    }
}
=== code *
// ── 檔案:tests/{{ROOT}}.Architecture.Tests/ArchitectureRules.cs ──
// 架構規則測試(lumos arch-template csharp 產出;開關:{{SWITCHES}})
// 用 ArchUnitNET 讀編好的組件,把目標架構的結構約定變成會紅的單元測試
namespace {{ROOT}}.Architecture.Tests;

// using 寫在 namespace 之後,理由見 Layers.cs 開頭
using global::System;
using global::System.Collections;
using global::System.Collections.Generic;
using global::System.IO;
using global::System.Linq;
using global::System.Reflection;
using global::System.Xml.Linq;
using global::ArchUnitNET.Domain;
using global::ArchUnitNET.Fluent;
using global::ArchUnitNET.xUnit;
using global::Xunit;
using static global::ArchUnitNET.Fluent.ArchRuleDefinition;
using static global::{{ROOT}}.Architecture.Tests.Layers;

public class ArchitectureRules
{
=== test * convention
    // 防空轉:主詞是空的規則不算失敗(new-only 剛採用那天每支檔都在清單上;兩種模式下專案都可能還沒有某一類型別),
    // 所以另外確認每一層在還沒扣舊檔時真的載得到型別;組件載錯、命名空間對不上的時候,下面那些規則會空轉照綠,由這一支紅。
    [Fact]
    public void A00_每一層在未扣舊檔時不是空的()
    {
        var layers = new (string Name, IObjectProvider<IType> Layer)[]
        {
            ("領域層", DomainLayer), ("應用層", ApplicationLayer), ("基礎設施層", InfrastructureLayer), ("API 層", ApiLayer),
        };
        var empty = layers.Where(x => !x.Layer.GetObjects(Arch).Any()).Select(x => x.Name).ToArray();
        Assert.True(empty.Length == 0, "這幾層一個型別都沒載到,規則會空轉:" + string.Join("、", empty) + "(檢查 Layers.cs 的組件名與命名空間)");
    }

=== test legacy=new-only convention
    // 舊檔清單記的是檔案路徑,要掃原始碼把它轉成型別全名;有檔判不出來時只有這一支紅、一次列出全部,其他規則照常跑(那些檔的型別當成不在清單上)。
    [Fact]
    public void L00_範圍內每支檔的型別全名都判得出來()
    {
        var lines = LegacyList.Unresolved
            .Select(x => x.Listed
                ? x.File + "(在舊檔清單上):把檔拆開,或把它移出舊檔清單(移出後照新檔檢查)"
                : x.File + "(不在舊檔清單上):把檔拆開,一支檔只留一組對得起來的命名空間宣告")
            .ToArray();
        Assert.True(lines.Length == 0,
            "這幾支檔的命名空間宣告對不出型別全名(兩個檔案範圍命名空間、檔案範圍與區塊式混用,或 #if 兩邊各開一個 namespace 讓大括號對不起來),舊檔豁免對它們不準:\n  "
            + string.Join("\n  ", lines));
    }

=== test *
    [Fact]
    public void A01_領域層不相依應用層_基礎設施層_API層() =>
        Types().That().Are(DomainLayer){{NEW}}
            .Should().NotDependOnAny(ApplicationLayer).AndShould().NotDependOnAny(InfrastructureLayer).AndShould().NotDependOnAny(ApiLayer)
            .Because("領域層是最內層,業務規則不能因為換資料庫或換 HTTP 框架而重編")
            {{LENIENT}}.Check(Arch);

=== test *
    [Fact]
    public void A02_應用層不相依基礎設施層與API層() =>
        Types().That().Are(ApplicationLayer){{NEW}}
            .Should().NotDependOnAny(InfrastructureLayer).AndShould().NotDependOnAny(ApiLayer)
            .Because("用例只認埠(介面),實作由組裝根注入")
            {{LENIENT}}.Check(Arch);

=== test *
    [Fact]
    public void A03_API層只准碰基礎設施層的DependencyInjection() =>
        Types().That().Are(ApiLayer){{NEW}}
            .Should().NotDependOnAny(
                Types().That().Are(InfrastructureLayer).And().AreNot(Anchors.InfrastructureRegistration).As("DependencyInjection 以外的基礎設施型別"))
            .Because("API 層是組裝根所以參考了基礎設施專案,但只能呼叫註冊服務的那一支;控制器直接拿 DbContext 就繞過了用例與交易邊界")
            {{LENIENT}}.Check(Arch);

=== test *
    [Fact]
    public void A04_API層不碰領域層的聚合_只認得DomainException() =>
        Types().That().Are(ApiLayer){{NEW}}
            .Should().NotDependOnAny(Types().That().Are(DomainLayer).And().AreNot(Anchors.DomainException).As("DomainException 以外的領域型別"))
            .Because("API 層拿到聚合就能直接改它、或把它原樣序列化出去;對外一律經應用層的 View")
            {{LENIENT}}.Check(Arch);

=== test *
    [Fact]
    public void A05_領域層不出現EFCore與ASPNET的型別() =>
        Types().That().Are(DomainLayer){{NEW}}
            .Should().NotDependOnAnyTypesThat().ResideInNamespaceMatching(FrameworkNamespaces)
            .Because("領域類別上不放 [Key]、[Table]、DbContext、HttpContext;對應寫在基礎設施層")
            {{LENIENT}}.Check(Arch);

=== test *
    [Fact]
    public void A06_應用層不出現EFCore與ASPNET的型別() =>
        Types().That().Are(ApplicationLayer){{NEW}}
            .Should().NotDependOnAnyTypesThat().ResideInNamespaceMatching(FrameworkNamespaces)
            .Because("用例裡出現 DbContext 或 IActionResult,代表交易或 HTTP 細節漏進了應用層")
            {{LENIENT}}.Check(Arch);

=== test *
    [Fact]
    public void T01_API層不碰交易邊界_IUnitOfWork() =>
        Types().That().Are(ApiLayer){{NEW}}
            .Should().NotDependOnAny(Anchors.UnitOfWork)
            .Because("交易寫在控制器裡,同一個用例換個入口(排程、訊息)就沒有交易了;交易邊界屬於用例")
            {{LENIENT}}.Check(Arch);

=== test events=outbox
    [Fact]
    public void T02_應用層不直接發訊息_IMessagePublisher只給outbox轉送程式用() =>
        Types().That().Are(ApplicationLayer).And().AreNot(Anchors.MessagePublisher){{NEW}}
            .Should().NotDependOnAny(Anchors.MessagePublisher)
            .Because("用例直接發訊息就是在交易提交前(或提交失敗後)把事件送出去;事件只能先進 outbox")
            {{LENIENT}}.Check(Arch);

=== test events=outbox
    [Fact]
    public void T03_事件處理不自己存檔_交易由outbox轉送程式統一提交() =>
        Types().That().ResideInNamespaceOrBelow("{{ROOT}}.Application.EventHandlers"){{NEW}}
            .Should().NotDependOnAny(Anchors.UnitOfWork)
            .Because("事件處理自己存檔,「處理造成的變更」與「這筆訊息處理完了」就不在同一筆交易,當掉時會重複生效")
            .WithoutRequiringPositiveResults().Check(Arch);

=== code ddd=full
    // 聚合內部的實體(繼承 Entity 但不是聚合根)、實體與聚合根:G01、G02 的主詞
    private static IObjectProvider<Class> InnerEntities => Classes().That()
        .AreAssignableTo(Anchors.Entity).And().AreNotAssignableTo(Anchors.AggregateRoot).And().AreNot(Anchors.Entity){{NEW}}
        .As("聚合內部的實體(繼承 Entity 但不是聚合根)");

    private static IObjectProvider<Class> EntitiesAndRoots => Classes().That()
        .AreAssignableTo(Anchors.Entity){{NEW}}.As("實體與聚合根");

=== test ddd=full
    [Fact]
    public void G01_聚合內實體的建構子與方法不得公開() =>
        MethodMembers().That().AreDeclaredIn(InnerEntities).And().DoNotHaveNameStartingWith("get_")
            .Should().NotBePublic()
            .Because("聚合內實體的建構子與會改狀態的方法不公開,外層拿得到它但改不了它;要改只能呼叫聚合根的方法,不變規則才守得住")
            .WithoutRequiringPositiveResults().Check(Arch);

=== test ddd=full
    [Fact]
    public void G02_實體與聚合根的屬性不得有公開的set() =>
        PropertyMembers().That().AreDeclaredIn(EntitiesAndRoots)
            .Should().NotHavePublicSetter()
            .Because("公開 set 等於任何人都能跳過聚合根的方法直接改狀態(order.Status = Paid),這就是貧血模型的入口")
            .WithoutRequiringPositiveResults().Check(Arch);

=== code ddd=full
    // G03、G04、G05 要看泛型參數與成員的實際型別,ArchUnitNET 的流暢語法寫不出來,改用反射;這三條不扣舊檔(整層都算)
    private static Type[] DomainTypes =>
        DomainAssembly.GetTypes().Where(t => global::System.Text.RegularExpressions.Regex.IsMatch(t.Namespace ?? "", DomainNamespace)).ToArray();

    private static Type[] AggregateRoots => DomainTypes.Where(t => !t.IsAbstract && Anchors.IsA(Anchors.AggregateRoot, t)).ToArray();

    // 反射拿到的泛型型別名字帶反引號加個數的尾巴(IRepository`1):比名字之前先去掉,不然泛型的倉儲介面整個看不到
    private static string BareName(Type type) => type.Name.Contains('`') ? type.Name.Substring(0, type.Name.IndexOf('`')) : type.Name;

=== test ddd=full
    [Fact]
    public void G03_領域層的公開成員不得把可變集合露出去()
    {
        // 可變集合的判法不看型別名字:陣列一律算;其餘要 ①型別或它實作的介面有 ICollection<> 或 IDictionary<,>,
        // ②它本身是介面(IList<>、ICollection<> 就是可變的合約;自訂的子介面 interface ILines : IList<string> 自己沒宣告修改成員,靠這句),或公開面真的改得動:有回 void 或 bool 的公開 Add、Remove、Clear,或公開的索引子 setter。
        // ImmutableArray<>、FrozenSet<>、ReadOnlyCollection<> 都實作了 ICollection<>,但修改成員是明確實作的介面成員(呼叫就丟例外)、
        // 公開面沒有就地修改的方法(ImmutableList<>.Add 回的是新的一份,不是 void),所以不算。
        static bool IsMutableCollection(Type type)
        {
            if (type.IsArray)
            {
                return true;
            }

            if (type == typeof(string) || !typeof(IEnumerable).IsAssignableFrom(type))
            {
                return false;
            }

            var contracts = new[] { type }.Concat(type.GetInterfaces()).ToArray();
            if (!contracts.Any(i => i.IsGenericType && (i.GetGenericTypeDefinition() == typeof(ICollection<>) || i.GetGenericTypeDefinition() == typeof(IDictionary<,>))))
            {
                return false;
            }

            return type.IsInterface || type.GetMethods(BindingFlags.Public | BindingFlags.Instance).Any(method =>
                method.Name == "set_Item"
                || ((method.Name == "Add" || method.Name == "Remove" || method.Name == "Clear") && (method.ReturnType == typeof(void) || method.ReturnType == typeof(bool))));
        }

        var leaks = DomainTypes
            .Where(t => Anchors.IsA(Anchors.Entity, t) || Anchors.IsA(Anchors.ValueObject, t){{OR_DOMAIN_EVENT}})
            .SelectMany(t => t.GetMembers(BindingFlags.Public | BindingFlags.Instance | BindingFlags.DeclaredOnly))
            .Where(m => m switch
            {
                PropertyInfo p => IsMutableCollection(p.PropertyType),
                FieldInfo f => IsMutableCollection(f.FieldType),
                MethodInfo { IsSpecialName: false } method => IsMutableCollection(method.ReturnType),
                _ => false,
            })
            .Select(m => $"{m.DeclaringType!.FullName}.{m.Name}")
            .ToArray();

        Assert.True(leaks.Length == 0,
            "這些公開成員的型別是可變集合(List、陣列、ICollection…),外層可以直接增刪聚合內部的東西,繞過聚合根;改成 IReadOnlyCollection/IReadOnlyList,或 ImmutableArray 這類不可變集合:\n  "
            + string.Join("\n  ", leaks));
    }

=== test ddd=full
    [Fact]
    public void G04_倉儲介面只給聚合根_一個聚合根一個()
    {
        var roots = AggregateRoots;
        var problems = DomainTypes
            .Where(t => t.IsInterface && BareName(t).EndsWith("Repository", StringComparison.Ordinal))
            .Where(repo => repo.IsGenericType || !roots.Any(root => repo.Name == $"I{root.Name}Repository" && repo.Namespace == root.Namespace))
            .Select(repo => $"{repo.FullName}:找不到同命名空間、同名的聚合根(介面名要是 I<聚合根名>Repository)")
            .ToArray();

        Assert.True(problems.Length == 0,
            "倉儲以聚合為單位整包存取;替聚合內的實體開倉儲,等於開了一條不經聚合根就能改它的路:\n  " + string.Join("\n  ", problems));
    }

=== test ddd=full
    [Fact]
    public void G05_聚合之間只用識別碼參照_不持有別的聚合根物件()
    {
        const BindingFlags all = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance | BindingFlags.DeclaredOnly;
        static IEnumerable<Type> Unwrap(Type type) =>
            type.IsArray ? Unwrap(type.GetElementType()!)
            : type.IsGenericType ? type.GetGenericArguments().SelectMany(Unwrap).Append(type)
            : new[] { type };

        var roots = AggregateRoots;
        var holders = DomainTypes
            // 抽象的實體基底也查:下面只看每個型別自己宣告的欄位(DeclaredOnly),跳過抽象類別的話,寫在基底的欄位沒有任何型別會查到
            .Where(t => Anchors.IsA(Anchors.Entity, t))
            .SelectMany(t => t.GetFields(all).Select(f => (Owner: t, Member: f.Name, Type: f.FieldType)))
            .Where(x => Unwrap(x.Type).Any(inner => roots.Contains(inner) && inner != x.Owner))
            .Select(x => $"{x.Owner.FullName} 的欄位 {x.Member} 持有 {x.Type.Name}")
            .ToArray();

        Assert.True(holders.Length == 0,
            "持有別的聚合根物件,就能在同一個交易裡順手改它(跨聚合直接改);改成只存它的 Id,要連動由用例或領域事件協調:\n  " + string.Join("\n  ", holders));
    }

=== test ddd=full
    [Fact]
    public void G06_值物件要密封而且不可變() =>
        Classes().That().ImplementInterface(Anchors.ValueObject){{NEW}}
            .Should().BeImmutable().AndShould().BeSealed()
            .Because("值物件被很多地方共用,可變的話改一處、別處的金額跟著變;要新值就建新物件")
            .WithoutRequiringPositiveResults().Check(Arch);

=== test ddd=full,events=outbox
    [Fact]
    public void G07_領域事件是密封的record_放在聚合底下的Events命名空間() =>
        Classes().That().ImplementInterface(Anchors.DomainEvent){{NEW}}
            .Should().BeRecord().AndShould().BeSealed().AndShould().ResideInNamespaceMatching(@"^{{ROOT_RE}}\.Domain\.(\w+\.)+Events(\.|$)")
            .Because("事件是已發生的事實,不能改;放在固定位置,序列化對照表與訊息合約審查才找得到全部事件")
            .WithoutRequiringPositiveResults().Check(Arch);

=== test *
    [Fact]
    public void D01_名稱以Request_Response_Dto結尾的型別只能放在API層的Contracts() =>
        Types().That().HaveNameMatching(NameEndsWith("Request|Response|Dto")){{NEW}}
            .Should().ResideInNamespaceOrBelow("{{ROOT}}.Api.Contracts")
            .Because("DTO 是 HTTP 合約,形狀跟著外部消費者走;放進內層,改 API 欄位就得動領域或用例")
            .WithoutRequiringPositiveResults().Check(Arch);

=== test *
    [Fact]
    public void D02_領域層型別名不以View_Model_Dto結尾() =>
        Types().That().Are(DomainLayer){{NEW}}
            .Should().NotHaveNameMatching(NameEndsWith("View|Model|Dto"))
            .Because("讀模型與傳輸物件屬於應用層(View)與 API 層(Request/Response);領域層只有聚合、實體、值物件、事件、服務、倉儲介面")
            {{LENIENT}}.Check(Arch);

=== test *
    [Fact]
    public void N01_倉儲介面放領域層_實作放基礎設施層的Persistence而且不公開()
    {
        Interfaces().That().HaveNameMatching(NameEndsWith("Repository")){{NEW}}
            .Should().ResideInNamespaceMatching(DomainNamespace)
            .Because("倉儲介面是領域層對「怎麼拿到聚合」的要求,由內層定義、外層實作(相依反轉)")
            .WithoutRequiringPositiveResults().Check(Arch);
        Classes().That().HaveNameMatching(NameEndsWith("Repository")){{NEW}}
            .Should().ResideInNamespaceOrBelow("{{ROOT}}.Infrastructure.Persistence").AndShould().NotBePublic()
            .Because("實作不公開,外層就只能透過介面注入,拿不到具體類別")
            .WithoutRequiringPositiveResults().Check(Arch);
    }

=== test events=outbox
    [Fact]
    public void N02_控制器放在API層的Controllers_事件處理放在應用層的EventHandlers()
    {
        Classes().That().HaveNameMatching(NameEndsWith("Controller")){{NEW}}
            .Should().ResideInNamespaceOrBelow("{{ROOT}}.Api.Controllers").AndShould().BeSealed()
            .WithoutRequiringPositiveResults().Check(Arch);
        Classes().That().AreAssignableTo(Anchors.DomainEventHandler).And().AreNotAbstract(){{NEW}}
            .Should().ResideInNamespaceOrBelow("{{ROOT}}.Application.EventHandlers").AndShould().HaveNameMatching(NameEndsWith("Handler")).AndShould().BeSealed()
            .WithoutRequiringPositiveResults().Check(Arch);
    }

=== test events=none
    [Fact]
    public void N02_控制器放在API層的Controllers而且密封() =>
        Classes().That().HaveNameMatching(NameEndsWith("Controller")){{NEW}}
            .Should().ResideInNamespaceOrBelow("{{ROOT}}.Api.Controllers").AndShould().BeSealed()
            .WithoutRequiringPositiveResults().Check(Arch);

=== test modules=multi
    [Fact]
    public void N03_命名空間跟著組件走_組件名就是命名空間的開頭()
    {
        Types().That().Are(DomainLayer){{NEW}}.Should().ResideInNamespaceMatching(DomainNamespace){{LENIENT}}.Check(Arch);
        Types().That().Are(ApplicationLayer){{NEW}}.Should().ResideInNamespaceMatching(@"^{{ROOT_RE}}\.Application(\.|$)"){{LENIENT}}.Check(Arch);
        Types().That().Are(InfrastructureLayer){{NEW}}.Should().ResideInNamespaceMatching(@"^{{ROOT_RE}}\.Infrastructure(\.|$)"){{LENIENT}}.Check(Arch);
        Types().That().Are(ApiLayer).And().DoNotHaveFullName("Program"){{NEW}}.Should().ResideInNamespaceMatching(@"^{{ROOT_RE}}\.Api(\.|$)")
            .Because("在領域專案裡宣告別層的命名空間,以命名空間寫的規則就全部被騙過")
            .WithoutRequiringPositiveResults().Check(Arch);
    }

=== test *
    [Fact]
    public void N04_領域服務放在Services_名稱以Policy或Service結尾_沒有可變狀態() =>
        Classes().That().ResideInNamespaceOrBelow("{{ROOT}}.Domain.Services"){{NOT_VALUE}}{{NEW}}
            .Should().HaveNameMatching(NameEndsWith("Policy|Service")).AndShould().BeSealed().AndShould().BeImmutable()
            .Because("領域服務是無狀態的計算;有欄位可改就變成藏狀態的地方")
            .WithoutRequiringPositiveResults().Check(Arch);

=== test bizmod=on convention
    // 防空轉:模組規則的主詞可以合理地空(模組還沒有某一層的型別),名字打錯時 M01、M02 會整批照綠;
    // 所以另外確認每個宣告的模組在還沒扣舊檔時至少對得到一個型別。
    [Fact]
    public void M00_每個宣告的業務模組在未扣舊檔時至少有一個型別()
    {
        var empty = Modules.Where(module => !Types().That().ResideInNamespaceMatching(MemberPattern(new[] { module })).As(module).GetObjects(Arch).Any()).ToArray();
        Assert.True(empty.Length == 0, "這幾個宣告的業務模組一個型別都對不到,模組規則會空轉:" + string.Join("、", empty) + "(名字打錯,或模組還沒有任何型別;改 Layers.cs 的 Modules,或用正確的 --context 重跑產生器)");
    }

=== test bizmod=on
    [Fact]
    public void M01_業務模組之間只透過對方的公開型別相依()
    {
        // 一個模組一條,第一個紅的模組就停(同 N03):修好一個再看下一個
        foreach (var module in Modules)
        {
            var others = Modules.Where(other => other != module).ToArray();
            Types().That().ResideInNamespaceMatching(MemberPattern(new[] { module })){{NEW}}
                .Should().NotDependOnAny(
                    Types().That().ResideInNamespaceMatching(MemberPattern(others)).And().DoNotResideInNamespaceMatching(PublicPattern(others))
                        .As("其他業務模組公開型別以外的型別"))
                .Because("模組 " + module + " 碰到別的模組的聚合、用例或實作,兩邊就得一起改、一起部署;要用對方的東西,由對方在應用層的 Contracts 開介面,或聽它的領域事件")
                .WithoutRequiringPositiveResults().Check(Arch);
        }
    }

=== test bizmod=on
    [Fact]
    public void M02_業務模組的公開型別不相依模組內部的型別() =>
        Types().That().ResideInNamespaceMatching(PublicPattern(Modules)){{NEW}}
            .Should().NotDependOnAny(
                Types().That().ResideInNamespaceMatching(MemberPattern(Modules)).And().DoNotResideInNamespaceMatching(PublicPattern(Modules))
                    .As("業務模組公開型別以外的型別"))
            .Because("公開型別帶著模組內部的型別,別的模組拿到它就等於碰到內部;公開型別只放識別碼與基本型別")
            .WithoutRequiringPositiveResults().Check(Arch);

=== code modules=multi
    // ── 專案檔層級:編譯器會擋「沒參考的專案用不到」,這裡守的是「參考本身不准加」(加了參考還沒用到就先紅)。
    //    專案參考比的是「只准清單內的」:可以少(靠別的專案傳遞取得),不可以多。new-only 時專案檔列在舊檔清單上就整條跳過 ──

    /// <summary>範圍目錄底下那個專案檔的路徑(相對 repo 根);要剛好一支。</summary>
    private static string ProjectFile(string project)
    {
        var found = ScopeFiles.Where(path => path == project + ".csproj" || path.EndsWith("/" + project + ".csproj", StringComparison.Ordinal)).ToArray();
        if (found.Length != 1)
        {
            throw new InvalidOperationException($"範圍目錄底下要剛好有一支 {project}.csproj,找到 {found.Length} 支(檢查 Layers.cs 的 ScopeDirs:四個層專案的目錄都要列進去;專案根的 bin 與 obj、node_modules、點開頭的目錄與連結目錄不找)");
        }

        return found[0];
    }

    /// <summary>讀出那個專案檔的某一種參考(ProjectReference 取專案名,其餘取 Include 原文)。
    /// 元素只比名字、不看 XML 命名空間(舊式專案檔的根元素帶 xmlns,帶了之後照名字連命名空間一起比會一條都找不到、規則靜默全過);
    /// 一條 Include 用分號列多個時逐個算。只讀這一支專案檔:Directory.Build.props、Directory.Build.targets 與匯入檔加進來的參考看不到。</summary>
    private static string[] References(string project, string kind)
    {
        return XDocument.Load(Path.Combine(RepoRoot, ProjectFile(project)))
            .Descendants()
            .Where(e => e.Name.LocalName == kind)
            .SelectMany(e => ((string?)e.Attribute("Include") ?? "").Split(';'))
            .Select(include => include.Trim().Replace('\\', '/'))
            .Where(include => include.Length > 0)
            .Select(include => kind == "ProjectReference" ? Path.GetFileNameWithoutExtension(include) : include)
            .OrderBy(name => name, StringComparer.Ordinal)
            .ToArray();
    }

=== test modules=multi
    [Fact]
    public void P01_領域專案沒有任何套件_專案_框架參考()
    {
        var project = "{{ROOT}}.Domain";
        {{LEGACY_PROJECT}}
        Assert.Empty(References(project, "PackageReference"));
        Assert.Empty(References(project, "ProjectReference"));
        Assert.Empty(References(project, "FrameworkReference"));
    }

=== test modules=multi
    [Fact]
    public void P02_應用專案只參考領域專案_不掛資料庫與網頁框架的套件()
    {
        var project = "{{ROOT}}.Application";
        {{LEGACY_PROJECT}}
        Assert.Empty(References(project, "ProjectReference").Except(new[] { "{{ROOT}}.Domain" }));
        Assert.DoesNotContain(References(project, "PackageReference"), name => global::System.Text.RegularExpressions.Regex.IsMatch(name, FrameworkNamespaces));
        Assert.Empty(References(project, "FrameworkReference"));
    }

=== test modules=multi
    [Fact]
    public void P03_基礎設施專案不參考API專案_也不掛ASPNET框架()
    {
        var project = "{{ROOT}}.Infrastructure";
        {{LEGACY_PROJECT}}
        Assert.Empty(References(project, "ProjectReference").Except(new[] { "{{ROOT}}.Application", "{{ROOT}}.Domain" }));
        Assert.Empty(References(project, "FrameworkReference"));
    }

=== code *
}
