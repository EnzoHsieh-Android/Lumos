severity: major

我逐節讀完整份 spec,也核對了程式碼並實跑夾具。夾具我複製到臨時目錄跑(.NET 9、CsCheck 4.9.1),十種情境各跑六次,紅的性質每次都和〈預期值表〉一致。計劃引的檔案、章節標題、題數(cs=10、79 題、SOP cs=9)、SKILL.md 692 行也都對得上。

**固定席(LUMOS-SPEC 節點逐條判):不影響。** `lumos contracts Systems/棧別提問表態閘` 回「這篇沒有登記任何合約」。本計劃的〈合約候選〉只是候選,沒有蓋章。兩題沿用既有的 `shape_only` 與 `test_evidence_only`,`_disp_test_only_err` 寫側讀側共用的判斷不動,所以不會破壞既有行為。

**1.** 範圍 2 / 範圍 4 / S3 對 S4:範本程式碼含 `Assert.True`,會讓自己的形狀守衛紅,預期值表也就不再對應最後貼出去的程式碼。
severity: major
blocking: 是
判準:實作者照 spec 貼出夾具的草稿,S3 必紅;改寫草稿後,S4 的預期值表就不是這份程式碼跑出來的。
- spec 範圍 2 與 S3 寫「程式碼不用 `Assert.True` 與 `Assert.False`」,〈依據來源〉又說預期值表是動筆前實跑草稿的結果。
- 草稿 `LedgerProperties.cs` 有兩處 `Assert.True`:L03 的 `Assert.True(now.Count >= before.Count)`,和 R01 的 `Assert.All(result, r => Assert.True(ours.ContainsKey(r.Key) || ...))`。
file: `/private/tmp/claude-501/s/775841488459/scratchpad/csmod/recon-spike/LedgerProperties.cs:148`
file: `/private/tmp/claude-501/s/775841488459/scratchpad/csmod/recon-spike/LedgerProperties.cs:197`
引句:「程式碼裡沒有 `Assert.True`、`Assert.False`;CsCheck 版本是 4.9.1」
- 這兩處改寫後,L03 和 R01 的紅綠要重跑,尤其 `edit`(只紅 L00、L03)和 `double`、`dropTheirs`(只紅 R01)那幾列。

**2.** 範圍 2 的使用前提與三段程式碼的拆法:照 spec「原樣貼」,在沒開 ImplicitUsings 的專案裡編不過。
severity: minor
blocking: 否
判準:實作者會做出一份有隱含前提的範本,使用者貼了才在編譯期發現。
- ③ 的程式碼只有 `using CsCheck; using Xunit;`,卻用了 `List`、`HashSet`、`IReadOnlyList`、LINQ,全靠 ImplicitUsings。
- 我把夾具的 ImplicitUsings 關掉重建,出現 CS0246:`IReadOnlyList<>` 18 處、`HashSet<>` 2 處、`List<>` 2 處找不到。
- 另外還有三點 spec 都沒寫:file-scoped namespace 要 C# 10 以上;`namespace Recon.Tests` 寫死,②專案自己改的 `UnderTest.cs` 必須用同一個命名空間;草稿的 `UnderTest` 原本在同一支檔裡,spec 把它拆成獨立的 ②,拆法沒交代。
- ① 套件圍欄只有 PackageReference,TargetFramework、ImplicitUsings、Nullable 要從哪來沒寫。

**3.** 範圍 2 的八條性質與對帳十題:範本會誤紅合法的實作,而且 spec 寫「不會偶發紅」「不用改」。
severity: minor
blocking: 否
判準:範本的產生器隱含了幾個假設,spec 的限制清單只列了小數兩位、帳戶字串、`r-` 沖正編號。
- 容差:十題第 6 題要求答容差,但 R01 的產生器固定造 `Amount + 0.01m` 的差異,並要求恰好報一類。有 ±0.01 容差的合法對帳器會被 R01 判紅。「原樣貼,不用改」與這點矛盾。
- 零金額腿:`Gen.Int[-100_000, 100_000] / 100m` 會產出零金額的腿。我用 Python 模擬產生器(每條 2000 次),約 8%(0.0825)的單次執行至少出現一個零腿。一個拒收或略過零金額腿的合法帳本,L00 會偶發紅。這與〈實務隱患〉「正確帳本每條性質對任何輸入都成立,不會偶發紅」相衝。
- 同帳戶多腿:帳戶只有 A–D 四個,同一筆交易內同帳戶出現多腿很常見。會合併或拒收同帳戶多腿的帳本,L00 必紅。
- 其他:L02 把帳戶 "A".."D" 寫死;對帳兩邊不會出現重複 key,`ToDictionary` 遇到會丟例外,但這個情況沒被產生器覆蓋,也沒列進〈照實講的限制〉。
引句:「正確帳本每條性質對任何輸入都成立,不會偶發紅」

**4.** 範圍 3 的實跑判讀:spec 沒說怎麼從 `dotnet test` 的輸出取出紅的性質,也沒說怎麼認出「還原失敗」。
severity: minor
blocking: 否
判準:實作者多半會照抄 `_arch_tpl_cs_dotnet_test`,它的正則是英文的,在中文介面下會把全部紅判成零個。
- 同一份夾具我在 `LC_ALL=C` 下跑(`RECON_BUG=resend`),輸出變成中文(「測試回合」「失敗」),英文的 `Failed ` 抓不到任何一行。xUnit 的 `[FAIL]` 行仍在。
- 既有 helper 的比對寫法是 `^\s+Failed (\S+?)(?:\(.*\))? \[`,只認英文。
file: `/Users/enzo/harness/lumos-cs-recon/scripts/test_lumos.py:121842`
- 該 helper 另外有把 `FORCE_COLOR`、`CLICOLOR_FORCE` 拿掉的處理,spec 沒提。
- 紅了哪幾條要從哪裡取、離線還原失敗要看哪個訊號才算「還原失敗」,spec 都只說結果、沒給機制。

**5.** 範圍 3 的逾時:spec 沒提測試執行器單支 180 秒的上限。
severity: minor
blocking: 否
判準:冷啟動或機器忙時整支測試會被逾時打成紅,而不是 spec 承諾的「還原失敗、不判紅綠」。
- 預設 `TEST_TIMEOUT_SEC` 是 180。
file: `/Users/enzo/harness/lumos-cs-recon/scripts/test_lumos.py:50483`
- 一次 build 加十次 `dotnet test`,我實測 `dotnet test --no-build` 每次約 4 秒、build 約 8 秒(熱快取),總共約 1 分鐘。冷的 NuGet 還原要下載 CsCheck,加上機器忙很容易超過 180 秒。
- 既有 `LUMOS_ARCH_DOTNET` 那支就明講要連 `LUMOS_TEST_TIMEOUT=0` 一起設(`scripts/test_lumos.py:121851` 前後的 docstring)。本計劃的 `LUMOS_RECON_DOTNET` 沒寫。

**6.** 範圍 1 與〈實務隱患〉「工具鏈自己的檔會觸發」:漏列了使用者專案自己的 C# 測試目錄。
severity: minor
blocking: 否
判準:T4 貼進專案那一次推送,與之後專案自己的帳本測試,都會固定亮兩題。
- 測試檔排除用的是 `_PITFALL_DIFF_TEST_PAT`:路徑要有名為 `test` 或 `tests` 的整段目錄,或 `test_` 開頭,或 `_test.` 之類。
file: `/Users/enzo/harness/lumos-cs-recon/scripts/lumos:46174`
- 我實測:`src/Recon.Tests/ReconProperties.cs` 與 `Foo.Tests/LedgerTests.cs` 都不被排除(`tests/Foo.Tests/X.cs` 才排除)。
- ③ 的程式碼本身含 `ILedgerUnderTest`、`Reconcile`,所以貼進典型 .NET 測試專案那次推送,`cs-ledger` 與 `cs-recon` 一定亮。之後每次改專案自己的帳本測試也亮。〈實務隱患〉只寫了工具鏈自己的 `.py` 與 `.md` 檔不亮。

**7.** 範圍 1 的觸發字:有三種邊界,漏亮或誤亮沒被列進〈照實講的限制〉。
severity: minor
blocking: 否
判準:是既有 `_stack_norm_line` 的行為,不是新缺陷,但 spec 寫了「已排除」卻漏了這幾種。
- 插值字串:我實測 `var s = $"{ledger.Post(tx)}";` 被剝成 `var s = $"";`,不亮。
- 以 `/*` 開頭的行:整行丟掉,`/* a */ ledger.Post(1);` 回 None,不亮。
- `Debit` 理由寫成「`IsDebit` 這類判斷式多半在讀」,但 `\bDebit` 加 `re.I` 之下,`entry.Debit > 0`、`acct.Debits.Sum()` 這類讀取也亮(`acct.Debits.Add(1)` 實測亮 `cs-ledger`)。理由只對 `Is` 前綴成立。

**實務隱患鏡頭逐類:**
- **觸發字誤亮/漏亮:** 見 6、7。S1 列出的每一列我都用真函式驗過,結果和表一致。
- **範本誤紅/照綠:** 見 3。照綠方面,L00 防空轉加上九種埋錯,我實跑的紅綠都符合。空帳本不會被產生到,因為 Ops 至少一筆。兩邊都空的對帳會被產生到,`Assert.All` 對空集合不會出錯。
- **實跑卡住:** 我實跑時沒遇到卡死,見 5、4。
- **資安、個資、併發:** 無,spec 明寫只改題目表、文件、測試,且範本只做依序重送。
- **暫存與程序殘留:** spec 寫「臨時目錄、跑完刪」,但沒寫紅了或例外時是否仍清掉,也沒寫 `dotnet test` 的程序殘留。MSBUILD 與 server 的環境變數 spec 沒帶,只靠抄既有 helper 才有。這項我沒看到實際失敗的證據,只標為未寫明。

共 7 條 finding,其中 1 條 major(blocking:是),其餘 6 條 minor(blocking:否)。最嚴重等級:major,blocking 1 條。

最高等級:major
