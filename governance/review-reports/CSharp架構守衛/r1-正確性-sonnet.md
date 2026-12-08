severity: major

審的是 r1-snapshot.md(修訂版四)。我在 `/Users/enzo/harness/lumos-csharp-l4-arch` 裡用 `arch-template csharp` 產出測試專案,放進 C# DDD 範本複本實跑 `dotnet test`,各條都有實跑證據。另外跑了 `python3.14 scripts/test_lumos.py -k arch_template`:204 過 0 紅,所以下面的問題是測試沒抓到的,不是程式跟測試不一致。臨時目錄已用 `rm -rf /tmp/lumos-seat-work/CSharp架構守衛/正確性-sonnet` 刪掉。

## Findings

### F1 `legacy=all` 在乾淨專案上,主詞本來就空的規則會紅
severity: major
引句:「主詞被扣光時 ArchUnitNET 0.13.5 預設會紅」
blocking: 是。照 spec 字面實作,全新專案或任何缺一類型別的乾淨專案採用當天就紅;使用者只能改用 new-only,但 new-only 是給舊帳專案用的。

- 位置:範圍 3、〈實務隱患〉驗證深度「all 模式下主詞本來就空…沒實測」。
- 問題:`legacy=all` 時 `{{LENIENT}}` 是空的,規則沒有 `.WithoutRequiringPositiveResults()`。依 spec 自己的實測 T6,ArchUnitNET 0.13.5 對空主詞預設判紅。會有空主詞的規則包括 N04(沒有 `Domain.Services`)、G01(沒有聚合內實體)、G06(沒有值物件)、G07(沒有領域事件)、T03(`events=outbox` 但還沒有事件處理)、D01(沒有任何 Request/Response/Dto 名稱的型別)。
- 實跑:我把範本的 `RefundPolicy` 命名空間從 `Shop.Domain.Services` 改成 `Shop.Domain.Policies`,其餘不動,用 `all/full/outbox` 產出。結果 24 過 1 紅,N04 紅,訊息是 "The rule requires positive evaluation, not just absence of violations"。
- spec 把這點寫成「沒實測」,但它的 T6 已經證明會紅。S25 的八組基線全綠,只因範本剛好每類型別都有。
- file: `scripts/templates/csharp-arch-target.md:7-12`(兩個 `frag legacy=all` 都是空字串)。

### F2 範圍沒有被要求涵蓋四個層專案,P02、P03 會丟例外(spec 自己的 S2 範例就會踩到)
severity: major
引句:「當跑 `arch-template csharp --root Shop --scope src/Shop.Domain` 並明給四個開關」
blocking: 是。S2、S27 用單一 `--scope src/Shop.Domain` 當標準用法,產出在乾淨專案上直接兩條規則紅。

- 位置:範圍 3、S2、S27、〈要人裁〉第 14 項。
- 問題:`References()` 只在 `ScopeDirs` 底下找 `<ROOT>.<層>.csproj`,不是剛好 1 支就丟例外。產生器沒有檢查 `--scope` 是否涵蓋 Domain、Application、Infrastructure、Api 四個專案。
- 實跑:`--scope src/Shop.Domain` 單獨一個,產出跑範本。結果 2 紅,P02 與 P03 都是「範圍目錄底下要剛好有一支 Shop.Application.csproj,找到 0 支」。
- 附帶:`--scope src` 被 `_arch_tpl_scope_error` 以「少於兩段」擋掉,常見的 `src/` 配置只能手動給四個 `--scope`。
- `legacy=new-only` 時,沒進範圍的層不會進舊檔清單,採用當天整層被當新檔檢查。
- spec 的 S2 只驗 rc 0 與文字,沒驗涵蓋。
- file: `scripts/templates/csharp-arch-target.md` 的 `References()`,位於 `code modules=multi` 塊。

### F3 `ddd=lite`、`events=none` 仍然硬性要求完整 DDD 與事件的型別名
severity: major
引句:「`--ddd full|lite`:full 才有 G01–G07。」
blocking: 是。規則數表寫 lite/none 是 16 條,但這組開關對沒有 `IValueObject` 或 `IDomainEventHandler` 的專案不能用。

- 位置:範圍 3「四個開關與各自控制的規則」。
- 問題:N04(`=== test *`)用 `Anchors.ValueObject`,N02(`=== test *`)用 `Anchors.DomainEventHandler`,兩條在八組都產出。`lite` 與 `none` 的意思就是沒有值物件標記、沒有事件處理,但規則照樣要求這兩個型別存在。
- 實跑:把範本的 `IValueObject` 與 `IDomainEventHandler` 改名,產出 `all/lite/none`。結果 14 過 2 紅,N04 與 N02 都丟「找不到型別 Shop.Domain.SeedWork.IValueObject」與「…IDomainEventHandler」。
- 這不是「要人裁第 2 項」的命名寫死,是開關組合沒有真的移除對應的錨點依賴。

### F4 型別名後綴規則對泛型型別漏報(明顯違規照綠)
severity: major
引句:「25 條 RULE 加 25 支 `[Fact]`,一塊一支測試」
blocking: 是。規則文字說「只能放在 API 層 Contracts」「倉儲實作要在 Persistence 且不公開」,泛型型別實跑照綠。

- 位置:D01、D02、N01、N02、N04 的 `HaveNameMatching`、`HaveNameEndingWith`、`NotHaveNameEndingWith`。
- 問題:ArchUnitNET 的 `Name` 對泛型是 ``PagedResponse`1``,以名稱結尾判斷的規則全部看不到泛型型別。
- 實跑(all/full/outbox):
  - 在 Application 根命名空間加 `public class PagedResponse<T>`,D01 要求只能在 `Shop.Api.Contracts`,結果照綠。
  - 在 Infrastructure 根命名空間加公開的 `GenericRepository<T>`,N01 要求在 Persistence 且不公開,結果照綠。
- 另一個方向:放在 `Services` 的 ``RefundPolicy`1`` 這類泛型領域服務,會因為名稱不以 `Policy|Service` 結尾而被 N04 誤判違規。這個方向我沒實跑。
- 範圍 4 的 `IsLegacy` 有為泛型去掉 `` `1``,但規則本身沒做。

### F5 新檔也會觸發「多個命名空間宣告」例外,整組紅且訊息叫人做不到的事
severity: major
引句:「清單上的檔有多個命名空間宣告時丟例外讓測試紅,訊息叫人拆檔或移出清單。」
blocking: 是。spec 說只有「清單上的檔」會丟,實際上任何新增的檔都會讓整個 `LegacyList` 初始化失敗。

- 位置:範圍 4 末條、S21、〈不做〉「不處理一支檔多個命名空間宣告(讀取時紅)」。
- 問題:`NewTypes = TypeNames(ScopeFiles().Where(f => !Files.Contains(f)))`,不在清單上的範圍內新檔也走同一個 `TypeNames`,同樣會丟例外。
- 實跑(new-only):加一支不在清單上的 `TwoNs.cs`(兩個 `namespace X { }` 區塊)。結果 19 紅 7 過,訊息是「src/Shop.Application/TwoNs.cs 有 2 個 namespace 宣告…把檔拆開,或把它移出舊檔清單」。這支檔本來就不在清單上,「移出舊檔清單」做不到,只能拆檔。
- 影響:任何人新增一支多命名空間的檔(含產生碼、示範檔),整個架構守衛 19 條規則全紅。
- file: `scripts/templates/csharp-arch-target.md`,`LegacyList.TypeNames` 與 `NewTypes`。

### F6 規則文字寫「只參考…」,P03 實際要求完全相等
severity: major
引句:「N03(命名空間跟著組件走)與 P01–P03(專案檔參考)掛在 `modules=multi`」
blocking: 是。基礎設施專案只參考 Application(靠傳遞取得 Domain)是合法 DDD,規則文字允許,產出的測試卻紅。

- 位置:P03、P02 的 RULE 行。
- 問題:RULE 寫「基礎設施專案只參考應用與領域專案」。測試用 `Assert.Equal(["Shop.Application","Shop.Domain"], References(...))`,少一個就紅。
- 實跑:移除範本 Infrastructure 對 Domain 的 `ProjectReference`,專案照樣編得過。P03 紅,Expected `["Shop.Application","Shop.Domain"]`,Actual `["Shop.Application"]`。
- 依規則文字這應該綠。

### F7 「資料庫驅動」只列了兩種,其他驅動與資料存取庫兩層都漏
severity: major
引句:「規則內容借 C# DDD 範本的 25 條」
blocking: 是。A05、A06、P02 的 RULE 行都寫「EF Core、ASP.NET Core 與資料庫驅動」,實際只擋四個前綴。

- 位置:A05、A06、P02;`FrameworkNamespaces`。
- 問題:正規式是 ``^Microsoft\.(EntityFrameworkCore|AspNetCore|Data\.Sqlite|Data\.SqlClient)(\.|$)``。`Npgsql`、`MySql`、`Oracle`、`MongoDB.Driver`、`Dapper`、`Pomelo.EntityFrameworkCore.MySql` 等都不在。同一個正規式還拿來比對 P02 的套件名。
- 實跑(new-only):Application 加 `PackageReference Dapper` 與 `IDbConnection.Query<int>("select 1")`。結果 26 過 0 紅:A06 與 P02 都綠。Dapper 算不算「驅動」有爭議,但 `Npgsql`、`MySql`、`Oracle` 不是爭議,正規式一個都不認。
- 資料檔註解寫「專案用別的 ORM 或驅動就加在這裡」,但 25 條 RULE 行與 S25 都沒有把這個限制寫進規則文字。

### F8 資料檔表頭寫的 frag 規則比程式嚴
severity: minor
引句:「資料檔用到的佔位字在某組開關下沒有任何一塊成立時」
blocking: 否。產出行為對,只是產生器使用者讀到的規則比程式嚴。

- 位置:`scripts/templates/csharp-arch-target.md` 檔頭註解。
- 問題:註解寫「每組開關都要剛好有一塊成立」。實際程式(preflight ④ 第 3 點已改)只拒絕「用到、但沒有任何一塊成立」的佔位字。spec 本文已改,資料檔註解沒跟上。

### F9 S7 的清單內容比實際窄
severity: minor
引句:「架構對齊會審的檔(含專案檔)加範圍內全部 `.cs`」
blocking: 否。

- 位置:S7「與架構對齊會審的專案檔」。
- 問題:`_arch_tpl_legacy_file_csharp` 是 `_arch_code_file(f) or f.endswith(".cs")`,收的是所有非測試路徑、非文件副檔名的檔(`.png`、`.xml`、`.sln`、`.kt` 等),不只專案檔。S7 的預期值 56 支(52 加 4)在範本上是對的,範本只有這兩種;其他專案的清單會更長。

## 已讀、無 finding
- 機制 1(查表):八組開關的規則數(25、23、18、16;new-only 各加 A00)與規則 `[test:]` 名跟產出的測試方法名逐組比對,8 組全部一致。
- 硬套防呆(範圍 2):`.cs` 範圍擋 android、`.kt` 範圍擋 csharp、純資源與純專案檔放行,讀碼與既有測試都對得上。
- 舊檔豁免:巢狀型別(`Outer+Inner`)、泛型(`` `1``)都實跑確認豁免正確。拿掉清單後 `PlainDto`、巢狀 `SomeModel`、泛型內巢狀 `DeepModel` 都紅;範圍 4 的「清單收檔」與 S7 的 56 支在範本上也重現。
- 匿名型別:ArchUnitNET 不載入編譯器產生的頂層匿名型別,N03 不會誤報(實跑 25 過)。
- android 輸出不變、`--help`、argparse 查表:`-k arch_template` 204 過。

## 風險類與計劃牽連的節點
- 守衛面(產出的測試多擋或漏擋、硬套防呆多擋或漏擋):即 F1 到 F7。
- 併發、效能、資源釋放、回滾:無。產生器唯讀;`LegacyList` 在測試行程內做一次性掃描與正規式,檔案量小;回退是刪檔加還原,spec 逐檔列了。
- `Systems/android-arch-template`:不影響 Android 輸出(204 過、逐位元組不變靠既有測試)。spec 把 `responsibility` 改成各棧共用,不破壞它宣稱的行為。
- `Issues/架構對齊席與棧別檢核題可能相反`:不影響。spec 不動審查席與處置閘(d2 的併成一則警告不受影響)。

最嚴重 severity:major,blocking 共 7 條(F1 到 F7);minor 2 條(F8、F9)。
