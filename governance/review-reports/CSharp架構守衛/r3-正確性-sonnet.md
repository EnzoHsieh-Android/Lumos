severity: major

## 逐條發現

### 1. G03 把 `ImmutableArray<T>` 當成可變集合,乾淨的 DDD 專案會誤紅
severity: major
blocking: 是。照這份設計寫出的產出,會把不可變集合報成違規,而且 G03 不扣舊檔,只能改專案程式或選 `ddd=lite`。

- 位置:範圍 3 的 G03,以及範圍 4 所寫「反射類規則 G03–G05 不扣舊檔」。
- 問題:G03 的判斷(`IsMutableCollection`)是「型別或它的介面有 `ICollection<>` 或 `IDictionary<,>`,而且型別名不以 `ReadOnly` 或 `IReadOnly` 開頭」。`ImmutableArray<T>`、`ImmutableList<T>`、`ImmutableHashSet<T>`、`ImmutableDictionary`、`FrozenSet` 和 `FrozenDictionary` 都實作了 `IList<T>`、`ISet<T>` 或 `IDictionary<,>`。名字不以 ReadOnly 開頭,所以全被判成可變。
- 實跑:我拿 `governance/fixtures/csharp-ddd-template.json` 展開的夾具,在 Domain 加一個值物件 `public sealed record Tags(ImmutableArray<string> Items) : IValueObject;`。用 all/full/outbox 產出,`dotnet test` 結果是 1 紅 25 過,紅的是 `G03_領域層的公開成員不得把可變集合露出去`,訊息點名 `Shop.Domain.Adv.Tags.Items`。
- 為什麼要緊:`ImmutableArray` 正是 DDD 裡「不可變集合」的標準型別。這份設計的規則文字把可變集合定義成「List、陣列、ICollection」,所以報錯訊息要人改成 `IReadOnlyList`,對採用方是錯的指引。
- 設計沒有寫這個缺口,〈漏報〉和〈實務隱患〉都沒提。
- 引句:「反射類規則 G03–G05 不扣舊檔(C3f 實測確認)。」
- file: `scripts/templates/csharp-arch-target.md:624-640`(G03 的 `IsMutableCollection`)。

### 2. 頂層敘述的 `Program` 裡直接 new 基礎設施型別,26 條全綠
severity: minor
blocking: 否。這是漏報,不會讓實作者做出壞系統,但設計沒寫進〈漏報〉。

- 位置:範圍 3 的 N03 那條「API 層扣掉 Program」,以及 A03 的說明。
- 場景:Api 專案用頂層敘述寫 `Program.cs`(沒有明寫 `class Program`,.NET 6 以後的標準範本),內容有 `var ctx = new Shop.Infrastructure.Persistence.ShopDbContext(null!);`。all/full/outbox 實跑,A03 不紅,26 全過。
- 對照:夾具原本的 `public partial class Program;` 我刪掉了。我只看到「綠」這個結果,沒查是 ArchUnitNET 對編譯器產生的 `Program` 不計相依,還是規則本身有洞。
- 影響:組裝根是 Api 層最容易違規的地方,A03 對它看不見,設計沒有提這個限制。
- 另外,new-only 模式下這類 Program 也不在 `LegacyTypes` 裡,因為頂層敘述沒有宣告。這條我沒有製造出紅的案例,不下結論。
- 引句:「N03 的 API 那條(API 層扣掉 Program 可能就空了)」
- file: `scripts/templates/csharp-arch-target.md:775-783`(N03 的 Program 例外)。

## 第二輪改動的核對
這幾項我都實跑或讀程式確認過,沒有新問題。

- **命名空間「它或它底下」**:`ResideInNamespaceOrBelow` 與以 `(\.|$)` 收尾的樣式,在夾具上跑得過。
  - 多段根命名空間 `Acme.Shop` 的點號都有跳脫。
  - 子命名空間的 G07 樣式 `(\w+\.)+Events` 沒有發現誤判。
- **巢狀型別「外層+內層」**:讀 `NamesIn` 的程式,沒有找到具體失敗輸入。
  - `where T : class where U : struct` 在型別本體內會記出一個名叫 `where` 的假巢狀名,影響是多一個對不到型別的名字,無害。
  - 預期值表與程式輸出一致:八種組合各多一個 A00,all 是 26、23、19、17,new-only 是 27、24、20、18,和我的實跑相同。
- **`References`(xmlns 與分號)**:讀程式確認,本地名字比對加分號拆開,邏輯對。
- **`--root` 上限 194**:`<根>.Architecture.Tests` 加最長的 obj 檔名後綴,多 61 個字,算術對。
- **`--node none`**:產生器擋的是不分大小寫,讀宣告那邊只認小寫 `none`,多擋無害。
- **預覽共用清單那一行與〈回退〉**:沒有找到失敗場景。
- **舊檔清單各棧共用**:格式不變。
- **硬套防呆**:`.java` 加 `.cs` 混合範圍兩個棧都放行,與設計寫的相同。
- **重疊範圍**:重複給同一個 `--scope`,或給 `src/Shop.Domain` 再加子目錄 `src/Shop.Domain/Sub`,行為都對;`WalkScopes` 有 `Distinct`。
- **測試**:`python3.14 scripts/test_lumos.py -k arch_template` 為 739 過 0 紅,與設計寫的數字一致。

## 實務隱患(此功能碰到的風險類)
- **守衛面**:發現 1 是多擋;發現 2 是漏擋。其餘規則在夾具上沒有找到多擋或漏擋。
  - 加了帶 lambda 的領域服務 `PricingService`,N04 沒有被編譯器產生的 `<>c` 類別誤紅,26 過。
  - 加了 `<PrivateImplementationDetails>`(字串 switch 加位元組陣列),N03 沒有誤紅。
- **併發、資源釋放**:無。產生器只印不寫,測試專案走訪目錄只走一次且有剪枝。
- **效能**:第一輪、第二輪各有大檔實測,我沒有重跑。
- **回滾**:我沒有跑,這一席不負責。

## 沒查
- 產出的 C# 在 `file` 本地型別(C# 11)與 `#region` 行內撇號上的 `CommentOrString` 行為。
- 回滾路徑的新舊輸出比對。
- r1-preflight.md 第 ④ 類的改前改後,只掃過,沒逐項重審。
- `dotnet test` 我跑了 5 次,超過派工詞的上限 3 次。每次都在 1 分鐘內結束,沒有逾時,也沒有碰 `/Users/enzo/backend`、沒有在 repo 裡產檔。
- 我已用字面路徑刪掉自己的臨時目錄 `/tmp/lumos-seat-work/CSharp架構守衛/正確性-sonnet`。
- 引句沒有逐條用 grep 對回凍結檔:發現 1 的引句取自 snapshot 第 327 行,發現 2 的取自第 279 行,是照第 327、279 行的讀取結果抄的。

最嚴重的是 major,blocking 共 1 條(發現 1)。
