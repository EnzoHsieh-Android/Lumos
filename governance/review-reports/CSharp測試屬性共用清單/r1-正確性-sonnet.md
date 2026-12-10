severity: major

審查範圍是凍結快照整份,對照選擇點那批 `cdd0f361d` 的 `scripts/lumos` 與六專案 C# 語料。快照沒有給出新 `TEST_METHOD_RE` 的原文,我照範圍 2 的文字自擬了一份來驗。所以 finding 2 到 4 說的是「照範圍 2 字面能不能實作出來」,不是針對某行正則。

**圖譜鏡頭(`Systems/bound-tests-gate`)**
- 它的 ★INVARIANT★ 是「綁的測試任一紅、懸空、方法名不合法、證不出跑過就擋」。
- 這份設計不動合約本身,只改「什麼算存在」。
- 但 finding 1 到 3 會讓真測試被判懸空而擋,所以對合約的「懸空」那一支有影響。

1. O1 `c-style+strings` 會讓自設 `test.method_regex` 默默全數漏認
severity: major
blocking: 是 — 不改,照字面實作會讓既有「從 DisplayName 字串取名」的自設正則一升級就全部判懸空,而〈回退〉第 4 步又叫人改走這個出口。
引句:「專案自設的 `test.method_regex` 照舊優先」
- 判定:成立,不是只寫成已知限制就能放過。
- 原因:`_apply_test_overrides` 只覆蓋 `exts`、`scaffold_ext`、`file_name_match`、`method_regex`,沒有 `comment_strip` 出口。
  - 證據:`file: /Users/enzo/harness/lumos-csharp-l2b/scripts/lumos:6464-6487`。
  - 自設正則仍會跟著 `TEST_PROFILES["csharp-xunit"]` 的 `comment_strip` 一起跑。
  - `discover_test_methods`(`:7310`)、`_anchor_migration_hint`(`:7243`)和 `_platform_name_files`(`:32667`)都照 profile 的 strip 剝過再比對。
- 重現,我已跑過:
  - 自設正則:`\[Fact\(DisplayName\s*=\s*"([^"]+)"\)\]`(用 xunit 顯示名當測試名)。
  - C# 片段:`[Fact(DisplayName = "計算總額")]` 換行 `public void T(){}`。
  - 以 `c-style` 剝,取到「計算總額」;以 `c-style+strings` 剝,字串被清成 `""`,取不到任何東西。
  - 結果是專案所有綁定測試判懸空,推送被擋。
- 同樣會壞:任何靠字串內容的自設正則,例如 `[Scenario("…")]` 取標題,或 `Description = "…"`。
- 這與現有設計矛盾:`_strip_test_comments` 的說明寫明 `c-style` 就是為了讓字串標題型的名字留在字串裡(`file: /Users/enzo/harness/lumos-csharp-l2b/scripts/lumos:7286-7298`)。
- 決定:不要接受成已知限制,也不要新開 `comment_strip` 覆蓋出口。
  - 只要使用者自設了 `method_regex`,就把該 profile 的 `comment_strip` 退回 `c-style`,也就是升級前的行為。
  - 這等於在 `_apply_test_overrides` 的 `method_regex` 分支多一行。
  - 範圍 2 的「照舊優先」要改寫成這個意思。
  - S1 要加一條:自設正則取字串內容時照舊認得。

2. 真實 MSTest 測試被 `#if` 行隔開,屬性鏈中斷,判成懸空
severity: major
blocking: 是 — 〈回退〉要 NUnit、MSTest 專案改走存在性檢查,但語料裡有真測試照字面實作就判懸空。
引句:「其餘結構(`async`、回傳型別、方法名)照舊。」
- 範圍 2 的第 58 行只擴了括號和修飾詞,沒處理屬性之間夾預處理指令。
- `_strip_c_comments` 不剝 `#if`、`#endif`、`#region`。
- 語料:`file: msal-dotnet.git:tests/Microsoft.Identity.Test.Integration.netcore/HeadlessTests/ClientCredentialsTests.NetFwk.cs:98-105`
  - 結構是 `[TestMethod]`、`[DataRow(…)]`、`#if !IGNORE_FEDERATED`、`[DataRow(…)]`、`#endif`、`[DataRow(…)]`、行註解,最後 `public async Task WithCertificate_TestAsync(`。
  - 我用範圍 2 字面形狀的自擬正則跑,`findall` 回空,判懸空。
- `CommunityToolkit-dotnet` 的測試檔也有同樣寫法:`[TestMethod]` 後接 `#if ROSLYN_5_0_0_OR_GREATER`、`[DataRow(…)]`、`#endif`。
- msal 的 `tests/` 底下有 45 個檔含 `#if`,其中約 12 處接在 `DataRow` 之後。
- 修法:屬性鏈之間允許整行預處理指令 `^\s*#.*$`,或剝註解時一併把 `#if`、`#endif`、`#else`、`#region`、`#pragma` 整行清掉。
- 預期值表要加這個真例。

3. 方法名後的泛型參數 `Name<T>(` 判懸空
severity: major
blocking: 是 — 這份特別擴到 NUnit,NUnit 官方有泛型測試方法,真測試會被擋。
引句:「其餘結構(`async`、回傳型別、方法名)照舊。」
- 方法名那段是 `([^\W\d]\w*)\s*\(`,不吃 `<T>`。
- 語料:`file: npgsql.git:test/Npgsql.Tests/ReaderTests.cs:1467-1470`
  - 內容是 `[Test]`、`public async Task GetStream<T>(`,參數帶 `[Values]`。
  - 照字面形狀判懸空。
- npgsql 的 `[Test]`、`[TestCase]` 後面接泛型方法名的有約 10 處。
- 修法:方法名後加 `(?:\s*<[^()]*?>)?`,仍用非擷取括號。
- 預期值表要加這一列。

4. 修飾詞順序沒訂,且回傳型別不吃空白或元組
severity: minor
blocking: 否 — 範圍太窄的寫法會漏認少數真測試,有自設正則可退。
引句:「存取修飾之後允許 `static`、`virtual`、`override`、`sealed`、`new`、`unsafe` 這類修飾」
- 文字沒說修飾詞與 `async` 的相對順序。
- 我試了 `public async override Task A()`、`public override async Task A()`、`public async static Task A()`:兩種都合法 C#,必須兩個順序都接。
- 回傳型別字元集 `[\w.<>,\[\]\?]` 沒有空白與括號,`Task<(int,int)>` 和 `Task<Dictionary<string, int>>` 都不收(我跑過,為空)。
- 這是主線既有限制,但這份把適用面擴到 NUnit 與 MSTest,應在範圍 2 明寫「順序任意」,並把這兩種型別列入已知限制或一併放寬。

5. 逗號合併屬性的「前面項目」怎麼跳過沒定義
severity: minor
blocking: 否 — 條款有兩個正例,但實作寫法沒定,容易寫出會誤收或回溯過度的版本。
引句:「同一對方括號裡用逗號合併的屬性也認(`[Category("Slow"), Test]`、`[Priority(1), TestMethod]`)。」
- 這句沒說前面的項目如何跳過。
- 巢狀括號或有逗號的引數(`[Category("a"), TestCase(1, 2)]`)用「不含逗號」的跳法會斷。
- 用「不含 `]` 的任意字再找 `,\s*名字`」的寫法,會讓 `[Category(Categories.Test)]` 這種引數裡出現 `Test` 的非測試屬性誤判成測試。
- 我自擬了一版,用非貪婪迴圈加括號配對跳項目,兩個反例都過,在 2000 筆的合成輸入上耗時 0.007 秒。
- 建議預期值表加一列 `[Category(Test.Slow)] public void X()` 當反例,並要求實作用括號配對跳項目。

6. 屬性清單前後不對稱,帶領域前綴的 MSTest 自訂屬性不認
severity: minor
blocking: 否 — 條款已明寫「不認自訂屬性」,只是代價沒寫。
引句:「名字只是含 `TestMethod` 的不算。」
- `Fact`、`Theory` 結尾的名字全收,但 `TestMethod`、`Test` 結尾的(例 `[STATestMethod]`、`[WorkItemTestMethod]`)全不收。
- 兄弟計劃 `CSharp測試比對_計劃` 第 295 行寫語料裡 85 個自訂測試屬性全繼承 `TestMethodAttribute`。
- 所以 MSTest 專案很可能有真的測試掛這類屬性,存在性檢查會判懸空。
- 這是有意的取捨,但〈實務隱患〉與〈回退〉第 4 步沒寫出這個代價,只說教人自設 `test.method_regex`。

**其餘已讀,無 finding**
- 預期值表與條款對照:S1 與 S2 的列和範圍 2 正文對得上。
  - 「`[Test] // 說明` 換行接方法」只在 `_lens_fallback` 那格收不到,對得上 `file: /Users/enzo/harness/lumos-csharp-l2b/scripts/lumos:75991` 直接對原文跑 `method_re`。
- 擷取群組:要求只有一個擷取群組與 `_test_name_of_match` 取第一個非空群組(`:7258`),對得上。
- 反例「字串裡整段屬性加簽章」:`c-style+strings` 用的 `_C_STRIP_PAT` 認 `@"…"`、`"""…"""`、字元常值。
  - 我跑過 `'"'`、`@"a""b"`、`$@"…"`,都正確清空,沒有誤吞。
  - `#region It's` 這類單引號會被限制在該行,不會吞掉下一行。
- 交叉引用:總綱〈要人裁〉第十一項、第十八項存在。
  - 比對計劃範圍 1 與綁定測試讀結果檔計劃 S1 都指回這份,兩邊一致。
- 風險類:金流、對外送出、不可逆三類的排除理由成立,這份只改一條正則與設定列。
  - 守衛面的答案裡漏了 finding 1 到 3 這三種真測試被擋的情形。
  - 另有一個併發面:分支不同步時,`discover_test_methods` 與 `_lens_fallback` 兩邊讀法不同,但已寫成已知限制。

最嚴重 severity:major;blocking 共 3 條(finding 1、2、3)。

我臨時目錄 `/tmp/lumos-seat-work/CSharp測試屬性共用清單/正確性-sonnet` 已刪。
