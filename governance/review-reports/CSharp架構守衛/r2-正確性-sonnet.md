severity: major

我把設計逐節讀完,也在 C# DDD 範本複本上用產生器產出實跑了 `dotnet test`。實驗目錄已用指定的那一行指令刪除。

**Finding 1:子命名空間會讓 D01、N01、N02 在乾淨的專案上誤紅**
severity: major
blocking: 是。照字面實作,會產出一份在常見目錄結構(`Contracts/Orders/`、`Controllers/V1/`、`Persistence/Repositories/`)上誤擋的守衛。
- spec 段落:範圍 3 的逐條表與規則內容,D01、N01、N02、N04、T03。
- 問題:資料檔裡這幾條都用 `ResideInNamespace("<根>.Api.Contracts")` 這種整串全名比對,沒有寫成「這個命名空間或它底下」。ArchUnitNET 的訊息寫的是 `reside in namespace with full name`。放在子命名空間的型別都被判違規。N04 的 `Domain.Services` 子命名空間則是整批沒被檢查。spec 的〈拿不準〉與〈驗證深度〉都沒提這件事。
- 重現:
  - 做法:在範本複本上以 `--legacy all --ddd full --events outbox` 產出,基線 26 過。再加三支都合規的型別,再跑一次。
  - 新增的型別:`Shop.Api.Contracts.Orders.PlaceOrderRequest`、sealed 的 `Shop.Api.Controllers.V1.ItemsController`、internal 的 `Shop.Infrastructure.Persistence.Repositories.FooRepository`。
  - 結果:23 過 3 紅,D01、N01、N02 紅,訊息是 `PlaceOrderRequest does reside in Shop.Api.Contracts.Orders` 這一類。
- 範本不是依據:這是照搬範本時繼承的行為。範本自己的 `NamingAndContractRules.cs` 也用 `ResideInNamespace("Shop.Api.Contracts")`,範本沒有子資料夾所以綠。
- 現有緩解不夠:範圍 5 的採用文件只說「名字不照範本,這幾條等於沒開」。這裡的情況是規則會紅,不是沒開,文件講錯方向。
- 建議:這幾條的命名空間比對改成「它或它底下」,例如 `ResideInNamespaceMatching(@"^<根>\.Api\.Contracts(\.|$)")`。N04 與 T03 的比對也一併改。
- file: `scripts/templates/csharp-arch-target.md:716`(D01 的 `ResideInNamespace("{{ROOT}}.Api.Contracts")`;N01、N02、N04、T03 同型)
- 引句:「專案的倉儲、控制器、領域服務若不照範本命名,這幾條等於沒開,要改規則裡的名字。」

**Finding 2:同一命名空間裡不同檔的同名巢狀型別,會讓舊型別失去豁免**
severity: minor
blocking: 否。只在名字撞到時才誤紅,改名或把舊檔畢業就能處理,不會做出壞系統。
- spec 段落:範圍 4 的 `NamesIn` 與〈漏報〉那一條「多收不存在的名字」。
- 問題:`NamesIn` 把巢狀型別記成扁平全名(`Ns.Inner`,沒有外層),而 `NewTypes` 只要範圍內有一份不在清單上的宣告,就把整個型別判成新。
  - 清單外的新檔裡,任何一個巢狀 `class LegacyThing` 都會讓清單上、同命名空間的頂層 `LegacyThing` 失去豁免。
  - 正規式多收到的名字(例如 `foreach (var record in …)` 抽出的 `in`)對 NewTypes 也是同一個方向。
  - spec 只寫「後果只是多豁免一個不存在的型別」,那是對 LegacyTypes 說的,NewTypes 這邊會多擋。
- 重現:
  - 做法:`--legacy new-only` 產出,清單列全部既有檔外加 `src/Shop.Domain/Legacy/LegacyThing.cs`。檔內是違反 G01、G02 的 `public sealed class LegacyThing : Entity { public string X { get; set; } }`。基線 27 過。
  - 再加不在清單上的 `Holder.cs`:`namespace Shop.Domain.Legacy; public sealed class Holder { private sealed class LegacyThing { } }`。
  - 結果:G01、G02 紅,訊息是 `Shop.Domain.Legacy.LegacyThing::set_X ... is public`。
- file: `scripts/templates/csharp-arch-target.md:344`(`NamesIn` 的 `precise.Add(...)` 只加命名空間前綴,不加外層型別)
- 引句:「型別名抽取用正規式,可能多收不存在的名字;後果只是多豁免一個不存在的型別。」

**其他逐項查證,結論是沒問題**
- **規則條數**:full/outbox 25、full/none 22、lite/outbox 18、lite/none 16 與資料檔逐條數相符。含 A00、L00 的測試數 26、23、19、17(new-only 各加 1)也相符。
- **frag 佔位字**:八組開關下都有塊成立。`Anchors` 每組只定義用得到的型別,和 S34 一致。
- **生成物外洩**:`--ddd lite --events none` 的產出沒有洩漏 `IDomainEvent`、`IMessagePublisher` 等型別名。出現的只是 `--print legacy` 的檔名清單。
- **編譯器產生的型別**:在 Application、Domain 層加了匿名型別、字串 switch、`ReadOnlySpan` 常數,基線仍 26 過,N03 沒有誤報。
- **範圍檢查**:`_arch_tpl_layers_csharp`、硬套防呆、`--root` 保留字與長度,對照 spec 的預期值表,讀碼後沒有矛盾。
- **r1 折入的改動**:泛型尾巴、命名空間大括號判讀、專案參考「可以少」、走訪剪枝,都和資料檔一致。新舊檔判定在 Finding 2 以外沒有找到洞。
- **已讀,無 finding 的節**:摘要、白話、為什麼、RETIRE-IF 與撤除清單、實測表、範圍 1、2、5、6、〈不做〉、〈依據來源〉、〈舊否決比對〉、〈回退〉、附錄。

**實務隱患鏡頭**
- **守衛面**:Finding 1 是會多擋的情況,Finding 2 同理。
- **併發**:無。產生器只讀不寫,且不在範圍內。
- **外部呼叫**:無。產生器不呼叫 dotnet。
- **不可逆操作**:無。產生器不寫檔。
- **效能與資源**:本席沒有重做量測。spec 的規模數字(F8、F16)我只讀、沒重跑。
- **回滾**:撤除清單與反向還原的描述,對照程式現況沒有矛盾。

**對計劃牽連節點的判斷**
- **`Systems/bound-tests-gate`、`Systems/design-loop` 的 ★INVARIANT★ 合約**:不影響。這份設計不改閘的判定,也不新增綁測試的規則。
- **`Systems/android-arch-template`**:不影響。Android 輸出沒變,只加按棧別查表,屬於已記下的 WHY。
- **`Issues/架構對齊席與棧別檢核題可能相反`**:不影響。這份不動審查席。

最嚴重 severity 是 major,blocking 共 1 條(Finding 1),另有 1 條 minor 不 blocking。
