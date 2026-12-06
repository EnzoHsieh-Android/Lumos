severity: major

以下都只讀查證;正則實驗在臨時目錄跑完,臨時目錄已刪。

1. O1 `c-style+strings` 會悄悄弄壞專案自設的 `test.method_regex`,〈回退〉第 4 步的出口也跟著壞
severity: major
blocking: 是 — 照字面實作,靠字串內容認測試的自設正則會整批漏認,綁定全變懸空,而計劃還寫「照舊優先」。
引句:「專案自設的 `test.method_regex` 照舊優先」
file: `scripts/lumos:6489-6494`(`_apply_test_overrides`)只在採用自設正則時覆寫 `prof["method_re"]`,沒有動 `comment_strip`。所以 `csharp-xunit` 那列加上 `c-style+strings` 之後,自設正則會被套上去。
file: `scripts/lumos:7169-7181`、`scripts/lumos:7206`:`discover_test_methods` 和 `_platform_name_files` 都是先剝再比對。
我把 `_strip_test_comments` 原樣複製出來,用兩條自設正則實測:

| 輸入 | `c-style`(現況) | `c-style+strings`(計劃) |
|---|---|---|
| `[Scenario("Order total")]⏎public void Total() { }`,正則 `\[Scenario\(".+?"\)\]\s*public\s+\w+\s+(\w+)\(` | `['Total']` | `[]` |
| `[Fact(DisplayName = "計算總額")]⏎public void T2() { }`,正則 `\[(?:Scenario\|Fact)\((?:DisplayName\s*=\s*)?"([^"]+)"\)\]\s*public\s+\w+\s+\w+\(` | 抓到 `計算總額` | `[]` |

- **漏認:** 字串內容被清成空字串,凡是要求引號之間至少一個字(`[^"]+`、`.+?`),或要抓引號裡面的字當名字的自設正則,全部對不上。典型是 BDD 風格的 `[Scenario("…")]`、`[Spec("…")]`、取 `DisplayName` 的正則。
- **多收:** 清空字串只會讓比對少東西,不會多出比對。不寫成字串的正則(例如 `\[Test\b…`)不受影響,有 `[^\]]*` 的反而更準。所以只有漏認這一個方向。
- **出口也壞:** 〈回退〉第 4 步叫消費專案自設 `test.method_regex` 當出口。這群人(NUnit、MSTest 專案,以及用自訂屬性的專案)正好是最可能在寫自設正則的人。
- **覆蓋出口缺口:** `load_test_profile` 沒有 `comment_strip` 的覆蓋出口,範圍 2 與〈回退〉都沒提這點。
- **建議:** 不要接受成已知限制,因為出口會悄悄失效且沒有警告。在 `_apply_test_overrides` 採用自設正則時,把 `csharp-xunit` 的 `comment_strip` 還原成 `c-style`;或另給 `test.comment_strip` 欄位。不要寫成「任何 profile 採用自設正則就改 `c-style`」,那會動到 Java 現在的行為(Java 目前採用自設正則時仍剝字串)。再補一支自設正則帶字串的測試,拿掉還原後要紅。

2. 新正則沒有線性時間要求也沒有效能測試,自然的寫法會指數爆炸,而且有讀者直接吃未剝的原文
severity: major
blocking: 是 — 實作者照「一層巢狀方括號加字串」的形狀寫,很容易寫成 `(?:[^\[\]"]+|"…"|\[[^\]]*\])*`,在合法的真實輸入上跑數秒以上,卡住每次推送前與健檢的掃描。
引句:「改成能吃一層巢狀方括號與字串常值的形狀」
- **實測:** 這個形狀接在 `[TestCase(`…`)]` 後面、後面接的不是 `public void Foo(` 的簽章時,耗時如下。
  - `[TestCase(0, 1, …, 7)]⏎public void Foo<T>(T a) {}`(整段 61 字元)耗時 3.17 秒。
  - 再加兩個引數就跑超過 2 分鐘,我把它砍掉。
  - 只改成 `…aaaa…` 的 20、22 個字元,耗時 0.3 秒、1.13 秒,每加 2 字約 4 倍。
- **真實語料:** npgsql 的 `test/Npgsql.Tests/Types/NumericTypeTests.cs:120-124` 就是 `[Test]` 加三個 `[TestCase(…)]` 後接 `public Task Write_overflow<T>(`(泛型方法名)。屬性認得、方法簽章對不上的「失敗尾巴」是真實存在的,不是人造輸入。
- **讀者吃原文:** `scripts/lumos:75495`(`_lens_fallback` 受影響測試那一格)對 `git show` 出來的原文直接 `method_re.finditer(text)`,不剝註解、不剝字串,時間預算檢查只在逐檔之間,打斷不了一次正則比對。
- **計劃缺漏:** 〈實務隱患〉、S1、預期值表都沒有大輸入或長引數的效能案例,也沒有「不得有交替內含加號量詞的外層星號」之類的形狀約束。
- **既有前例:** `scripts/lumos:6150-6153`(Kotlin 的正則因同樣問題加上 600 字元上限)已經踩過這個坑。
- **建議:** 計劃要指定佔有式量詞(`*+`、`++`,本專案最低 3.14,`_C_STRIP_PAT` 已在用)或原子群組,並加一支 25 個以上引數、後面接泛型方法簽章的測試,限時斷言。

3. 「三份共用同一份基本清單」只是散文,沒有共用常數,也沒有防漂移的守衛;綁定測試那份根本不讀清單
severity: major
blocking: 是 — 計劃的核心承諾是讓比對與存在性檢查不再各寫各的,但照現在的寫法兩邊各編一份正則,日後各自改就分岔,而計劃自己說原本的毛病正是「寫法不同會分岔」。
引句:「C# 測試屬性的基本清單只訂這一份」
- **各寫各的:** 比對那份(`CSharp測試比對_計劃.md` 第 80、85 行)用「Python 正則判有無測試屬性」,另有自己的 `git grep` POSIX 樣式。這份在 `TEST_METHOD_RE` 內嵌一份。
- **沒有共用定義:** 三份計劃都沒有一個具名常數(例如 `_CS_TEST_ATTR_NAMES`)讓兩邊正則一起插值,S1 也只驗 `TEST_METHOD_RE` 一邊。
- **形狀不同:** 比對那邊的 `git grep` 樣式是 `(Fact|Theory|Test|TestCase|…)` 加前綴 `[[:alnum:]_]*`,這份是「整個相等加 `\w*Fact`/`\w*Theory`」。兩種寫法今天等價,但沒有東西釘住它們以後仍等價。
- **綁定測試那份不消費清單:** `CSharp綁定測試讀結果檔_計劃.md` 全篇沒有任何屬性清單,它只讀結果檔(第 115 行只指回這份)。摘要寫「給比對與綁定測試共用」,實際只有比對一個讀者。
- **建議:** 範圍 1 指定單一來源常數,`TEST_METHOD_RE` 與比對的 Python 正則都從它組出來,再加一支兩邊對同一批屬性名接受集合相等的測試;摘要把「三份」改成實際的讀者數。

4. 範圍 3 要改的圖譜行不存在,真正講 C# profile 的權威節點被漏掉
severity: minor
blocking: 否 — 實作者找不到要改的行,會自己亂挑地方寫,但不會做出壞系統。
引句:「`Systems/bound-tests-gate` 裡講 `TEST_METHOD_RE` 只認 xunit 那幾行改成講同一份基本清單」
- **主線版找不到:** `docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md` 在 lumos-csharp-l3 主線版沒有任何一行提到 `TEST_METHOD_RE`、`[Fact]` 或「只認 xunit」(`grep` 無命中)。
- **選擇點那批也沒有:** `cdd0f361d` 版只多了一條講非 ASCII 方法名的 WHY(第 70 行),也沒有「只認 xunit」那幾行。
- **真正的權威節點:** `Systems/test-profile-multiplatform.md` 第 54 行自稱「`test_profile` 機制的權威說明」,寫著 `csharp-xunit`=預設(`.cs`/`[Fact]`/頂層 `*Tests` suffix),這一行會變過期,計劃的 `lands_in` 與範圍 3 都沒列它。
- **回退牽連:** 〈回退〉第 3 步「這份加的文字改回」因此沒有對照物。
- **建議:** 範圍 3 改成「在 `test-profile-multiplatform` 該行補 NUnit、MSTest,在 `bound-tests-gate` 新增一行」,並把 `lands_in` 補上第二個節點。

5. 範圍 2 的「同步清單」說 S1 守住了三個讀者,實際只守 `discover_test_methods`;另有一個並非 C# 的讀者
severity: minor
blocking: 否 — 計劃以為有守衛、其實沒有,屬於證據宣稱落空,後果是 pitfalls 分級行為變動沒人測。
引句:「由 S1 的反例那一列守(反例改成整段在字串裡的形式)」
- **S1 只跑 discover:** 預期值表第二列寫的是走 `discover_test_methods`。
- **`_platform_name_files`:** `scripts/lumos:32095-32108`,餵給 `_residual_test_files`(`scripts/lumos:32110`)、pitfalls 的分級。字串假測試不再收之外,NUnit、MSTest 測試現在會被收進索引,pitfalls 分級行為跟著變,計劃沒列預期值也沒有測試。
- **`_anchor_migration_hint` 不是 C# 讀者:** `scripts/lumos:7109-7117` 一開頭就看 `file_name_match`,C# 那列沒有這個鍵,回空字串,所以對 C# 不會讀 `comment_strip` 與 `method_re`。列在同步清單裡是無效項。
- **`_lens_fallback` 那一格:** 只說「要一起看」。NUnit、MSTest 專案這格原本 `method_total` 是 0、列「(0)」;改完會開始列方法、可能列出「識別度不足」(`scripts/lumos:75510-75513`)。另外 `_LENS_IDENT_RE`(`scripts/lumos:75400`)只認 ASCII 名,非 ASCII 方法名會算進 `unlisted_names`。這格沒有預期值也沒有測試。

6. S1 預期值表有重名,屬性變體的測試變異抓不到
severity: minor
blocking: 否 — 不改不會做出壞系統,但這條 `virtual` 案例實質上沒有守。
引句:「`[Test] public virtual void A()`」
- 預期值表第一列已有 `[Test] public void A()`,第三列又用 `A`。`discover_test_methods` 回的是名字集合,同一個檔(或同一個集合)裡兩個 `A` 重疊。
- 把 `virtual` 支援拿掉,`A` 仍因第一列被認得,S1 這個子案例不會變紅。
- **建議:** 第三列改用不重複的名字(如 `V`),其他列也逐列檢查名字不重複。

7. 〈回退〉第 1 步在「選擇點那批被撤回」時指向一個不存在的版本
severity: minor
blocking: 否 — 只影響撤回那一刻的照做順序,不影響平常實作。
引句:「`TEST_METHOD_RE` 改回選擇點那批的版本」
- 〈回退〉最後一條說選擇點那批被撤回時,這份「照上面逐項」退,但第 1 步的目標「選擇點那批的版本」那時已不存在。
- 該情境要改成「改回主線舊版(方法名只認 ASCII 開頭)」。

8. 存在性檢查不認自訂屬性,但錯誤訊息與〈實務隱患〉都沒有告訴使用者出口
severity: minor
blocking: 否 — 屬於使用者體驗與漏列隱患,不會做出壞系統。
引句:「存在性檢查不認自訂屬性(比對那邊才認」
- **真實案例:** msal-dotnet 的 `RunOnAttribute : TestMethodAttribute`(`tests/Microsoft.Identity.Test.Integration.netcore/Infrastructure/TargetFramework.cs:15`),用法如 `HeadlessTests/CiamIntegrationTests.cs:84` 的 `[RunOn(SkipConditions.OneBranchBuild)]`。
- **使用量:** 我用 `git grep` 數到 msal 的自訂測試屬性用法約 66 行,這類綁定在這份落地後仍然懸空。
- **訊息缺口:** 懸空時印的訊息只帶 `attr_hint`(`scripts/lumos:2499`),計劃只要求 `attr_hint` 改成含 NUnit、MSTest,沒要求寫出「自訂屬性要自設 `test.method_regex`」。
- **隱患漏列:** 〈實務隱患〉守衛面只列三條,沒有一條處理「自訂屬性綁不上」。
- **疊加 O1:** 唯一出口 `method_regex` 又被 O1 弄壞(見第 1 條)。
- **建議:** `attr_hint` 或懸空訊息點出這個出口,〈實務隱患〉補第四條。

9. 泛型測試方法(`Name<T>(`)仍然收不到,計劃沒列為已知限制
severity: minor
blocking: 否 — 屬於範圍內可預見的漏認,沒有列進已知限制,不會做出壞系統。
引句:「其餘結構(`async`、回傳型別、方法名)照舊」
- **方法名後直接 `\s*\(`:** `scripts/lumos:6144` 要求方法名後面接 `\s*\(`,`Write_overflow<T>(` 這類泛型方法對不上。
- **真實語料:** npgsql 的 NUnit 專案有約 14 支(`Write_overflow<T>`、`Read_overflow<T>`、`Arrays<T>`、`GetStream<T>` 等,屬性是 `[Test]`/`[TestCase]`)。
- **與計劃目標矛盾:** 計劃的目的就是讓 NUnit 專案的測試綁得上,這是已知的真實缺口;`〈不做〉`與已知限制都沒提。
- **建議:** 要嘛正則加 `(?:<[^>()]*>)?`,要嘛寫進已知限制與〈實務隱患〉。

O1 以外的指定題:無。

圖譜鏡頭:計劃牽連的 `Systems/bound-tests-gate` 沒有附帶合約之外的新節點可逐條判。該節點的 ★INVARIANT★「任一紅/懸空/…/unfilterable → 擋」(第 26 行)與 `_RAN_EVIDENCE` 那條 KEY(第 27 行)不受這份影響:這份只讓更多名字判成存在,懸空與 unfilterable 的判法不動。

實務隱患逐類:
- **金流:** 排除成立,只改正則與設定列。
- **對外送出:** 排除成立;措辭「做比對」是從比對那份抄來的,不影響結論。
- **不可逆:** 排除成立,純程式內正則,還原提交即回原樣。
- **守衛面(綁定測試閘):** 沒排除是對的,但答得不完整,漏了效能(第 2 條)與自設正則相容(第 1 條)這兩個風險類。
- **相容:** `csharp-xunit` 是沒設 `test_profile` 時的預設(`scripts/lumos:6455`),所以任何沒設檔的專案都會吃到 `comment_strip` 改動。對只用 `.cs` 的專案這是預期內,對已有自設正則的專案是第 1 條。

其餘各節已讀,無 finding:摘要、白話、為什麼、PRIOR-ART、RETIRE-IF、現況表(逐項核對屬實)、落地順序(REVISIT 的規則檔在選擇點批 `cdd0f361d` 存在、在主線不存在,與「那批還沒進主線」一致)、不做、用詞與出處、依據來源、驗收條款 S2、原計劃條款對照。

最嚴重 severity:major;blocking 共 3 條(第 1、2、3 條)。
