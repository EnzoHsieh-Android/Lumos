severity: major

審了整份 r2-snapshot.md、r1-fold-diff.md,並對照原型程式(`scripts/lumos`、`scripts/templates/csharp-arch-target.md`)實跑。dotnet 實驗用 9.0.117、ArchUnitNET 0.13.5,指令帶了三個規定的環境設定。臨時目錄已刪(只刪我自己那層)。

風險類答覆:併發、外部呼叫、不可逆操作,計劃已排除,我沒有反證。守衛面見下面各條。效能與資源釋放方面,150 層巢狀、上千檔、24000 檔走訪這些我沒有重跑,沿用 F8、F16 的數字。回滾我沒有碰,下面也沒有 finding。

**F1 巢狀型別會讓同命名空間的舊頂層型別失去豁免**
severity: major
blocking: 是。照 spec 字面實作會做出「採用後無端變紅、而且改不掉」的測試。
- spec 範圍 4 與〈實務隱患〉漏報都寫:型別名抽取多收不存在的名字,後果只是多豁免一個不存在的型別。這句對「舊檔名單」那邊成立,對「新檔名單」那邊不成立。
- `NamesIn` 對巢狀型別只累加命名空間前綴,不累加外層型別。新檔裡的 `class Order { class Foo {} }` 會被記成頂層的 `Shop.Domain.Foo`,放進 `NewTypes`。
- 結果是清單上真正的頂層舊型別 `Shop.Domain.Foo` 被當成 partial 的新半邊,失去豁免。
- 實跑:`--legacy new-only`,清單上的 `Foo.cs` 是 `namespace Shop.Domain; public class Foo { public Shop.Application.IClock? C; }`(違反 A01)。
  - 清單列全部既有檔時,A01、A00、L00 三支都過。
  - 再加一支不在清單的 `Order.cs`:`namespace Shop.Domain; public class Order { public class Foo {} }`。
  - A01 轉紅,訊息 `Shop.Domain.Foo does depend on "Shop.Application.IClock"`。
  - 把巢狀型別改名 `Bar` 後 A01 回綠。
- 嵌套 `Builder`、`Item`、`Status`、`Options` 與同命名空間的舊頂層型別同名並不罕見。紅燈訊息沒有指出原因,使用者只能改名。
- 實測表的 S21、F4、F5 沒有覆蓋「巢狀型別名與別的頂層型別撞名」這一格。
- 這一格也沒有承認進〈partial 補丁〉的代價。
- file: `scripts/templates/csharp-arch-target.md:344-376`(`NamesIn` 把巢狀型別名記成頂層名,`NewTypes` 以此建)。
- file: 我用 `NamesIn` 抽出來的小程式驗過,`class Outer<T> { class Inner {} }` 輸出 `N.Outer`1 | N.Inner`。
引句:「型別名抽取用正規式,可能多收不存在的名字;後果只是多豁免一個不存在的型別」

**F2 專案檔規則 P01–P03 對兩種專案檔寫法靜默放行**
severity: minor
blocking: 否。範圍外的專案檔寫法,不改不會做出壞系統,但〈漏報〉清單少了這條。
- 資料檔的 `References` 用 `XDocument.Descendants("PackageReference")`,不處理命名空間,取 `ProjectReference` 時用 `Path.GetFileNameWithoutExtension(Include)`。
- 實跑:
  - 專案檔帶 `xmlns="http://schemas.microsoft.com/developer/msbuild/2003"`(舊式專案檔)時,ProjectReference 與 PackageReference 都讀成空陣列,P01–P03 全綠。
  - `<ProjectReference Include="..\Shop.Infrastructure\Shop.Infrastructure.csproj;..\Shop.Domain\Shop.Domain.csproj" />` 讀成只有 `Shop.Domain`,P02「只准領域」判過,實際多參考了基礎設施。
  - `Directory.Build.props` 注入的 `PackageReference` 看不到。
- 專案檔規則的目的本來是「參考本身不准加」(以 A 組靠 IL 的相依另外守著用到的情形),但上面三種寫法都讓它靜默失效。
- 〈漏報〉只列了範圍外 `Compile Include`、`delegate`、bin/obj,沒有這三種。
- file: `scripts/templates/csharp-arch-target.md:769-776`(`References`)。
引句:「少參考不算違規(SDK 樣式的專案參考預設會傳遞」

**F3 `--root` 長度上限 200 的理由不成立,195–200 字產生器放行、dotnet 編不過**
severity: minor
blocking: 否。極端輸入,錯誤在 dotnet 編譯時自己會點名路徑太長,但 S31 的「200 字照收」條款字面就是錯的。
- 程式註解的依據是測試專案檔名多 26 位元組、單段上限 255。obj 底下最長的檔是 `<組件名>.GeneratedMSBuildEditorConfig.editorconfig`,組件名後面要多 42 個字。
- 測試專案組件名是 `<根>.Architecture.Tests`(多 19 個字),所以根長度最多 255−61=194。
- 實跑:根 194 個 `B` 時 `dotnet build tests/<根>.Architecture.Tests` 成功;196 個時失敗,訊息是 `...Architecture.Tests.GeneratedMSBuildEditorConfig.editorconfig' is too long`。
- 根 200 個 `A` 時,`<根>.Infrastructure` 層專案同樣編不過(`<根>.Infrastructure.GeneratedMSBuildEditorConfig.editorconfig`),產生器都 rc 0。
- 建議上限改 194,或把理由改成實測值。
- file: `scripts/lumos:70432`(`root_max: 200` 與註解)。
引句:「超過 200 個字拒絕」

**F4 `--root` 的保留字集合漏了四個 `__` 開頭的編譯器關鍵字**
severity: minor
blocking: 否。極少人會取這種根名。
- `--root __arglist`、`Shop.__makeref`(另有 `__reftype`、`__refvalue`)通過 `root_re` 與保留字檢查,產生器 rc 0。
- 但 C# 的 `namespace __arglist.Domain;` 編不過。實跑 `namespace __arglist.Api;` 回 CS1001、CS1514、CS1022、CS0116。
- 同一組我另外編過 `global`、`file`、`record`、`async`、`_`、`Shop.global`,都能編;`System`、`Microsoft`、`ArchUnitNET`、`Xunit`、`Layers`、`Anchors`、`Architecture` 這幾個撞名的根,all 與 new-only 兩種模式也都編得過。
- 保留字表是語言參考的第一張表,這四個不在上面,所以是規格漏列。
引句:「任何一段是 C# 保留關鍵字(`class`、`string`、`namespace` 這類」

**F5 硬套防呆只要範圍裡有一支對得上的檔就放行**
severity: minor
blocking: 否。S5 明文是設計,只是動機句的承諾在這個角落沒兌現。
- 實跑:`src/Shop` 裡有 `A.cs` 加一支雜散的 `Tool.java`,`arch-template android --root com.shop --scope src/Shop …` 回 rc 0,印出 Konsist 的規則。
- 這正是範圍 2 動機寫的「拿 `.cs` 範圍跑 android 會 rc 0 印 Kotlin」,只是多了一支 `.java`。
- 建議把這條「看有沒有」的代價補進〈漏報〉,或改成佔多數的才算。
引句:「兩種原始碼都有的範圍,兩個棧都放行。」

**F6 `--node none` 兩個棧都收,宣告把整個範圍關掉**
severity: minor
blocking: 否。使用者要刻意打 `none` 才會踩到。
- S32 只處理 `--node ''`。`--node none` 通過宣告回讀(合法值是 `none` 或 `Systems/<名>`),產出的 `arch_targets` 每條 `"node": "none"`,節點標題 `none`。
- 在 `.lumos/config.json` 裡 `none` 的意思是「這些路徑不套目標架構」,所以整份採用靜默失效,而預覽看起來完全正常。
- 這條行為 Android 主線就有,不是這次新增,但這次把它延伸到 csharp,並單獨修了空字串那一格。
引句:「給了空字串不算沒給、照舊走到宣告回讀那一步被擋下」

**已讀,無 finding**
- 開關組合與規則數公式(25、22、18、16;含 A00 為 26、23、19、17;含 L00 為 27、24、20、18)前後一致。
- 範圍涵蓋四層那道:重複範圍、尾斜線、檔當範圍、巢狀重疊範圍(以檔案集合去重)、單段 `src/`,行為都符合 S30。
- `--scope` 含 `` ` ``、`$`、`%s`、`'`、`{{ROOT}}`、中文時,`ScopeDirs` 與 `arch_targets` 逐字保留(一次掃描不二次替換)。`"` 在 new-only 被舊檔清單擋下。
- frag 與佔位字檢查的兩道,以及字面值函式 `_csharp_str_lit`,我只讀了程式,沒有另外造輸入反證。
- 撤除清單裡 6 個程式名、21 個測試名都核對存在(只有 `t_arch_template_cli_stack_table` 是 S28 綁的、目前不存在,計劃已寫「還沒有測試守」)。
- ArchUnitNET 的巢狀與泛型全名格式實測是 `Shop.Dom.Outer+Inner`、`Shop.Dom.G`1`,與 `IsLegacy` 取 `+` 之前的做法一致。
- 計劃連結的節點:`Systems/android-arch-template` 不影響,Android 輸出由 S1 守;`Issues/架構對齊席與棧別檢核題可能相反` 不影響,因為這份不動審查席。固定席掛的合約(lumos-cli-lifecycle、design-loop、bound-tests-gate、guard-kill、slim-install、slim-uninstall)都是 CLAUDE.md 注入、處置閘、綁定測試、guard kill、安裝與卸載,這份只動 `arch-template` 與資料檔,不影響這些合約。

最嚴重 severity 是 major,blocking 共 1 條(F1)。
