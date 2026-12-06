severity: major

我只能對照程式碼與微軟官方文件。NUnit、xunit、Shouldly、FluentAssertions 的簽名我沒有查官方文件,下面標 ⚠ 的是憑記憶。`lumos-csharp-l3` 沒有被我改動。

**1. 綁定測試的方法名比對沒講清楚該比結果檔的哪一欄,Theory 與 `Class.Method` 綁法會假紅**
severity: major
blocking: 是 — 照字面實作,最常見的 `[test:Class.Method]` 綁法與 Theory 會被判成沒證據而擋推送。
引句:「證據:結果檔裡方法名整個相等的那支至少一筆通過才算跑過;略過、沒執行不算。」
- 範圍 10 只寫「方法名整個相等」,沒指定欄位。結果檔的 `UnitTestResult@testName` 對 Theory 帶參數。
- 例:`Shop.Tests.PricingTests.DiscountRate_Threshold(subtotal: 99.99, expected: 0)`,參數裡還有小數點。
- 只有 `TestMethod@name` 是純方法名。
- `file: `governance/review-reports/CSharp測試守衛/evidence/w17/files/W17-report.md:145`` 寫明 Theory 的 testName 帶參數,`TestMethod@name` 仍是純方法名。
- `file: `governance/review-reports/CSharp測試守衛/evidence/w17/files/W17-report.md:146`` 寫明 DisplayName 會讓 testName 變成顯示名稱。
- 主線允許 `Class.Method` 寫法:`file: `scripts/lumos:78280``(`_dotted_ident`)。
- `{method}` 會被展開成 `FullyQualifiedName~Class.Method`,但結果檔的方法名是 `Method`,字面「整個相等」永遠不成立。
- 選擇點那批已有處理 `Class.Method` 的 `_choice_cs_bound_hit` 與 `_test_ref_method`,只在 l2b 有:`file: `/Users/enzo/harness/lumos-csharp-l2b/scripts/lumos:29726``。主線沒有 `_test_ref_method`。
- 計劃只引 `_choice_trx_read`,沒引這兩個,也沒說這個依賴還沒進主線。
- S27 的案例只有 `M5` 對 `M50`,抓不到這兩種假紅。

**2. 介面改動沒寫:`_ran_evidence_check` 與 `_ran_evidence_re` 拿不到方法名和結果資料夾**
severity: major
blocking: 是 — 實作者會在改 `_RAN_EVIDENCE` 時弄壞其他讀者,或照舊用主控台文字。
引句:「主控台文字不再算數。沒有結果檔 → 沒證據(unproven),說明點名結果檔與常見原因。」
- `file: `scripts/lumos:78459`` 的 `_ran_evidence_check(profile, out)` 只收 profile 與輸出尾巴。
- `file: `scripts/lumos:78727`` 把 `_ran_evidence_re(profile)` 當 `_kill_run` 的 `keep_re` 傳進去。
- `file: `scripts/lumos:78453`` 直接讀 `spec["re"]`。拿掉 `csharp-xunit` 那條 `re`,這裡會 KeyError。
- `file: `scripts/lumos:79111`` 用 `_RAN_EVIDENCE.get(profile)` 判斷這個 profile 要不要跳過冒煙測試,所以 `csharp-xunit` 這一項不能整個刪。
- `_run_bound_tests` 也被規格閘和 `guard kill` 共用:`file: `scripts/lumos:16650``、`file: `scripts/lumos:78720``。
- 計劃只說「每次專用的暫存夾」,沒說環境變數怎麼傳進 `_kill_run`,也沒說判定函式新增 method 與資料夾兩個參數、`_RAN_EVIDENCE` 的 C# 那項改成什麼形狀。
- 去重鍵 `(root, cmd)` 在整套跑時是同一個指令。不同綁定共用同一次跑、同一個結果夾,計劃沒講。

**3. `tq/not-run` 會誤擋抽象基底類別**
severity: major
blocking: 是 — 「不該擋的擋下」,而且這是擋三類之一。
引句:「擋的理由五種:MSTest 的類別沒有 `[TestClass]`;測試方法不是 `public`;`async void`;類別不是 `public`(`partial` 類別與 NUnit 不算);這次才被 `#if` 包住、而條件不是只由目標框架符號組成。」
- 輸入:新增 `internal abstract class FooTestsBase { [TestMethod] public void X() {...} }`,再有 `[TestClass] public class FooTests : FooTestsBase`。
- 這個寫法的測試經由衍生類別會執行。xunit 與 MSTest 的抽象基底類別常不寫 `public` 或 `[TestClass]`。
- 計劃只排除 `partial` 與 NUnit,全文沒有 `abstract` 或繼承的處理。
- 預期值表 S11 只有 `partial` 與 NUnit 兩列。
- 這個判斷我主要靠記憶 ⚠:MSTest 基底類別沒有 `[TestClass]` 仍會被衍生類別帶著跑。我沒找到微軟官方文件原文,交編排者判。

**4. O4 期望值位置:`Contains` 類與 `StringAssert` 的引數順序,字面寫法會誤判**
severity: major
blocking: 是 — 要擋的斷言家族裡有一半位置寫反,實作者會做出漏報加誤擋。
引句:「`Assert`、`CollectionAssert`、`StringAssert`、`ClassicAssert` 的相等與包含類斷言(`Equal`、`AreEqual`、`Same`、`Contains`、`StartsWith` 這類)在兩個以上引數時是第一個(MSTest 的 `StringAssert` 是第二個)」
- MSTest `CollectionAssert.Contains(ICollection collection, object element)`,第一個是集合,element 在第二個。
  - 官方:`https://learn.microsoft.com/en-us/dotnet/api/microsoft.visualstudio.testtools.unittesting.collectionassert.contains`。
  - 把 `CollectionAssert.Contains(list, "foo")` 的 `"foo"` 改成 `"bar"`,是第二個引數,字面實作漏報。
  - 把集合那一格改掉,則會報成期望值被改。
- MSTest `StringAssert.Contains(string value, string substring)`,第二個是期望,計劃寫對了。官方:`https://learn.microsoft.com/en-us/dotnet/api/microsoft.visualstudio.testtools.unittesting.stringassert.contains`。
- NUnit 的 `CollectionAssert.Contains(collection, actual)` 是集合在前 ⚠,NUnit 的 `StringAssert.Contains(expected, actual)` 是期望在前 ⚠。
- 兩個框架都叫 `StringAssert`。計劃沒寫怎麼分辨是 MSTest 還是 NUnit(看 using、看專案?),所以「MSTest 第二個」無從實作。
- 清單只列 `Contains`、`StartsWith`,沒列 `DoesNotContain`、`AreNotEqual`、`AreNotSame`、`EndsWith`、`Matches`,「這類」沒有邊界。
- xunit 的 `Assert.Contains(expected, collection)` 第一個是期望 ⚠,但還有 `Assert.Contains(collection, Predicate)` 的過載,第一個是集合 ⚠。
- 預期值表沒有任何 `CollectionAssert` 或 `StringAssert` 的案例,S4 與 S5 的測試抓不到這個問題。
- 預讀已留 4-7 給設計審,現在落成這條。

**5. O1 `notes_filtered` 是只在〈要人裁〉第五項出現的孤兒詞,甲命中的重看量法缺資料來源**
severity: minor
blocking: 否 — 實作者看得出它「拿掉」了,但一條 REVISIT 的量法會走不通。
引句:「原本的 `notes_filtered` 拿掉。照裁定寫進範圍 7、S20、S21。」
- 全 repo 沒有這個名字:`scripts/lumos` 與圖譜都 grep 不到,計劃只在〈要人裁〉第五項與〈審計修正紀錄〉出現。
- 照字面實作不會產生任何東西。「拿掉」的對象是前稿欄位,沒有造成範圍 7 與「甲不列」的不一致,範圍 7 與 S20 本身是一致的。
- 副作用:整檔刪除的 REVISIT 要「另抽甲命中而沒列的至多 20 筆」。
  - 甲命中不進 `notes`,`--json` 沒有任何欄位能列出這些檔。
  - 該 REVISIT 引句:「另抽甲命中而沒列的至多 20 筆看有沒有放掉真刪除。」
  - 沒有資料來源,到期那天量不出來。
  - 要嘛保留一個只供量測的欄位,要嘛刪掉這句。

**6. 新增告警閘與推送放行小結怎麼拿到 `notes` 與 C# 的 `unseen`,沒寫**
severity: minor
blocking: 否 — 實作者會自己補,但可能補成重跑一次 ast-grep。
引句:「推送放行小結的作弊比對那一格(`_codeloop_unseen_step` 的 guard,由 `_cl_say_unseen` 印):現在用 `_unseen_files` 按 `_TG_SRC_EXTS` 篩」
- `_tg_analyze` 回傳 `(cands, err)`,有兩個呼叫端:`file: `scripts/lumos:47825``(`_lint_new_guard`,只收 cands)與 `file: `scripts/lumos:59308``。
- `_codeloop_unseen_step` 在 `file: `scripts/lumos:88351`` 獨立呼叫 `_unseen_files`。
- 計劃要求 `notes` 與 C# 的 `unseen` 都傳到這三處,但沒說回傳形狀怎麼改。
- 推送放行小結會重跑一次 C# 比對,還是共用快取,也沒寫。重跑會多一次 ast-grep,而且兩次結果可能不同。

**7. `TEST_METHOD_RE` 擴充對屬性引數含 `]` 的 NUnit 寫法沒有防線**
severity: minor
blocking: 否 — 專案可用 `test.method_regex` 繞過,但 S38 宣稱 NUnit 能認。
引句:「屬性名要整個相等(後面接 `\b`,不吃前綴相符的別名),其餘結構(後續屬性、存取修飾、`async`、回傳型別、方法名)照舊。」
- 現有正則 `\[(?:Fact|…)\b[^\]]*\]` 遇到屬性引數裡有 `]` 就在第一個 `]` 斷掉。
- 輸入:`[Test] [TestCase(new[] {1,2}, 3)] public void M(int[] a, int b)`,或 MSTest 的 `[DataRow(new[]{1})]`。
- 後續屬性那段 `(?:\s*\[[^\]]*\])*` 同樣在 `new[` 的 `]` 斷掉,後面接不到存取修飾,結果判懸空。
- 這是 xunit 既有限制,但 NUnit 與 MSTest 用陣列字面值很常見。S38 的反例與正例都沒涵蓋。
- 還有一處:`file: `scripts/lumos:6316`` 的 `attr_hint` 寫死「[Fact]/[Theory]/[SkippableFact]」,範圍 10 沒列要同步改。

**8. 其他核對,沒有 finding**
- 範圍 1 的路徑分流描述與 `file: `scripts/lumos:57597`` 的 `_tg_kind` 一致,`_TG_SRC_EXTS` 的讀者是 57612、59146、59313、88351,計劃都處理了。
- 現況表裡 `_TG_MAX_BYTES`、`_TG_MAX_LINES`、`_TG_MAX_TOTAL`、`_tg_read`、`_tg_changes -M` 都對得上。
- 條款 S1–S38 與預期值表的對應我逐條核對過,沒有缺漏或編號錯。
- 各節交叉引用(〈要人裁〉一到十一、範圍 N、S 編號)我核對過都存在。
- 實務隱患:金流、對外送出、不可逆三類排除理由成立。守衛面有逐條回答。
- 〈不做〉與〈實務隱患〉的內容沒有發現矛盾。

**O4 的總結**:成立,見第 4 條。

最嚴重 major,blocking 共 4 條(第 1、2、3、4 條)。
