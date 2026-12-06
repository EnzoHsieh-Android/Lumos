severity: major

我把正則實際跑過:用主線與選擇點批的剝註解掃描(`_C_STRIP_PAT` 一般路徑),加上我依 spec 文字自寫的候選正則。spec 沒給正則本體,所以下面凡是「我的實作」的結果都標明了。真實語料用開源六專案的 C# 裸倉庫。

1. 存在性檢查沿用「存取修飾 → 回傳型別 → 方法名 → `(`」,泛型測試方法與屬性間夾 `#if` 的真實測試都收不到
severity: major
blocking: 是 — 不改,NUnit 與 MSTest 專案裡這兩種真實寫法綁的測試仍判懸空被擋,S2 的真方案驗收也會紅。
引句:「其餘結構(`async`、回傳型別、方法名)照舊。」
引句:「官方名後面接 `\b`,不吃前綴相符的別名。」
- 泛型方法:`[Test]` 接 `public async Task GetStream<T>(`。方法名後面直接要 `\s*\(`,`<T>` 讓比對失敗。我的實作跑出 `[]`。
- 語料實證:npgsql 的 NUnit 測試裡,這種泛型測試方法整批收不到,共 8 個。例:`file: test/Npgsql.Tests/ReaderTests.cs:1467-1468`(用 `git -C .../npgsql.git show HEAD:...` 讀)。
- `#if` 夾在屬性與方法之間:`[TestMethod]`、`[DataRow(..)]`、`#if !X`、`[DataRow(..)]`、`#endif`、`public async Task ..(`。`(?:\s*\[...\])*` 吞不過 `#if`。
- 語料實證:msal-dotnet 有 5 個方法收不到,例:`file: tests/Microsoft.Identity.Test.Integration.netcore/HeadlessTests/ClientCredentialsTests.NetFwk.cs:98-104`。
- 語料實證:CommunityToolkit-dotnet 有 14 個方法收不到,例:`file: tests/CommunityToolkit.Mvvm.SourceGenerators.Roslyn4120.UnitTests/Test_UseObservablePropertyOnSemiAutoPropertyCodeFixer.cs:25`。
- 這兩種寫法都出在計劃要新認的 NUnit 與 MSTest 上,spec 的〈不做〉與〈實務隱患〉都沒提。
- 修法有兩條:要嘛正則允許方法名後接泛型參數、屬性之間允許預處理行;要嘛把它們列進已知限制並附回頭條件。

2. `comment_strip: c-style+strings` 用一般 C 式掃描,認不得 C# 的 `@$"…"` 與四個以上引號的原始字串。同一批已有 C# 專用的 `_cs_strip_spans`
severity: major
blocking: 是 — 計劃的收假測試反例用這個設定來守,但這個設定對 C# 合法語法會同時多收假測試、漏掉真測試。
引句:「`TEST_PROFILES["csharp-xunit"]` 的 `comment_strip` 改成 `c-style+strings`(同 Java)」
- 我的重現:`var s = @$"` 換行 `[Test] public void Z(){}` 換行 `"; [Test] public void A(){}`。
- 一般掃描把 `@$"` 當成單行一般字串,字串內的 `Z` 被收成測試,真測試 `A` 反而漏掉。輸出是 `['Z']`。
- 四引號原始字串內含 `"""` 也一樣:`""""` 換行 `"""` 換行 `[Test] public void Z(){}` 換行 `"""";` 會多收 `Z`。
- `file: scripts/lumos:7192`(選擇點批 `cdd0f361d`)的 `_cs_strip_spans` 就是照 C# 語法剝(`$`、`$$`、`$@`、`@$`、原始字串),`_strip_c_comments(csharp=True)` 已接上它。
- 但 `_strip_test_comments`(`file: scripts/lumos:7286`)只認 `c-style`、`c-style+strings` 兩值,走不到它。
- spec 的 PRIOR-ART 只提「Java 那列已用 `c-style+strings`」,沒提同批已有 C# 專用剝法,也沒說明為何不用。
- 預期值表第 117 列的反例只測了 `"[Test] public void E2()"` 這種單行字串,蓋不到上面兩種。
- 修法:`_strip_test_comments` 新增一個走 `csharp=True` 的值給 C# 那列用,並補這兩種反例。

3. 規格只用文字描述正則,沒給正則本體,也沒寫效能上限。我照文字實作的版本在對抗輸入上比現行正則更慢
severity: minor
blocking: 否 — 輸入要刻意構造,一般測試檔碰不到。
引句:「屬性那段與後續屬性那段從「不含 `]` 的任意字」改成能吃一層巢狀方括號與字串常值的形狀」
- 我的實作:14 萬字元、連續 2 萬個 `[Test]` 換行且沒有方法,耗時 42 秒。現行正則同樣輸入是 14 秒,本來就是二次方,但新版約慢 3 倍。
- 每個 `[Test]` 都會往後吞完所有後續屬性才失敗。
- 命名空間前綴加 `\w*Fact` 的歧義:`[` 後接 3 萬個 `aFact.` 重複,約 18 萬字元,耗時 75 秒。
- 同 repo 的 `KOTLIN_TEST_RE` 已有「中段加長度上限」的先例,是邊界席實測後加的,見 `file: scripts/lumos:6150` 一帶的註解。
- spec 沒要求同樣處理,也沒要求實作後跑一次大輸入檢查。
- 這條只有刻意構造的輸入才踩得到,所以標 minor。

4. 「一層方括號」之外與修飾順序的邊界沒寫清楚,失敗時靜默漏認,走到懸空
severity: minor
blocking: 否 — 失敗結果是懸空被擋,不會放過假測試,而且兩種寫法都少見。
引句:「存取修飾之後允許 `static`、`virtual`、`override`、`sealed`、`new`、`unsafe` 這類修飾」
- 兩層方括號:`[TestCase(arr[idx[0]])]`,我的實作回 `[]`。
- 修飾順序:`public async override Task A()` 與 `public async virtual Task A()` 在 C# 都合法。但 spec 把 `async` 排在修飾之後、又說 `async` 照舊,實作者可能做成先 `async` 後修飾而漏認。我的實作漏認。
- `partial`、`extern` 沒列入,「這類」沒有明確範圍。
- 條款 S1 只驗 `virtual`,沒驗修飾加 `async` 的組合。

已讀、無 finding 的部分:
- 兄弟計劃的交叉引用與總綱〈要人裁〉的代裁項,跟這份對得上,我沒挑出不一致。
- 一般引號字串、`@"…"` 逐字字串、`"""…"""` 原始字串、CRLF、非 ASCII 方法名、運算式主體、多行屬性,用上述剝註解掃描加我的候選正則跑都正常。
- 屬性引數含字元常值 `']'`、`'"'`,剝字串後都正常。
- 〈實務隱患〉對金流、對外送出、不可逆三類的排除理由成立:只改正則與設定列,不寫檔也不對外。
- 守衛面的逐條回答大致合理,缺的就是上面第 1、2 條。

圖譜鏡頭:`Systems/bound-tests-gate` 是計劃的落點,本席沒讀到它的合約全文。就這份設計的輸入邊界看,第 1、2 條是行為缺口:既有合約「綁定名字查得到才算存在」會在 NUnit 與 MSTest 專案上對真測試判懸空。這不算破壞合約,是新增支援的覆蓋缺口。

NUnit 官方文件頁面沒有說只掛 `[Combinatorial]`、不掛 `[Test]` 算不算測試,所以我沒報這項。

臨時目錄已用 `rm -rf /tmp/lumos-seat-work/CSharp測試屬性共用清單/邊界-sonnet` 刪除。

最嚴重 severity:major;blocking 共 2 條(第 1、2 條)。
