# r1 收貨紀錄(CSharp測試比對第二版)

preflight-4: ran

## 前掃(2026-12-21,一席 sonnet,只讀)

清單四項:①未定義的詞 3、②壞引用 2、③範圍自相矛盾 6(另附路徑判法一條)、④機械宣稱驗語意 9,共 20 條。全部直接修真檔、不算 findings;語意類(④)與動到判法的修改前→後如下。

| 項 | 修改前 | 修改後 |
|---|---|---|
| ④1 | `_tg_test_rules` 清單「第 6 欄語言標 cs」 | 第 6 欄現在是「斷言訊息在後」的布林;尾端加第 7 欄語言,四個拆包處(`_tg_test_rules` 兩處、`_tg_renames`、`_tg_rb_compare`)同步改,紅燈版只收 kt |
| ④2 | 只講 `_tg_analyze` 分流 | 另寫 `_tgcs_test_file`,`_tg_analyze` 對 `cs` 另一分支,不落進 `_tg_main_cands`;Kotlin `_tg_test_file` 不動 |
| ④3 | 跨 Kotlin 與 C# 同一份改名配對 | 配對鍵改(語言, 本體簽名),空本體不跨語言誤配 |
| ④4 | `_tg_kinds` 讀者 | 只有 `_tg_sort_changes`,新值 cs 無害;Kotlin 檔改名成 .cs 進天花板 |
| ④5 | 「沿用 `_tg_cond_if_regions`、`_tg_cond_all_inside`,明確失敗換成 C#」 | 這兩支只算區間;另寫 `_tgcs_conditional`,C# 明確失敗另用小正則,不接回呼區塊 |
| ④6 | `tq_wiring_problems` 確認新規則有登記 | 它在 `configs/ast-grep/kotlin-android/check.py`、方向相反,不用改;新規則說明由 S21 把關 |
| ④7 | 誠實層結尾字樣不動 | `_unseen_guard_lines` 結尾「只看 Kotlin/Java」改含 C#,既有測試一起改 |
| ④8 | 只加 `_TG_WHY` | `_TG_SINGLE_VERSION_RULES` 也加 `tq/presence-only` |
| ④9 | 自寫 `_tgcs_functions` 切方法與斷言 | 改成共用細節出處檢查的 `_so_cs_functions` 核心(抽成 `_cs_test_method_spans`)與 `_so_cs_statements`(加 `keep_no_value`);`_cs_test_method_pattern` 加 `access_optional`;框架偵測縮到只給 `tq/not-run` 用 |
| ③1 | `tq/presence-only` 判新寫或改過的 | 只判新寫的;既有測試換成有值斷言由 `tq/assert-weakened` 報 |
| ③2、③3 | 「本體與屬性都沒變的不判」 | 沒變的條件加上 `#if` 條件與所在類別的屬性修飾字 |
| ③4 | S18 沿用既有測試 | 註明要改寫那支測試 |
| ③5 | S23 綁 `t_tq_guard_cli_contract` 又標 keeps | 改綁 `t_tq_guard_skip_added` |
| ③6 | `.verified.` 與 `.cs` 誰先 | 先判 `.verified.` |
| ③7 | `annot` 同名同義 | 寫明 C# 的 `annot` 含修飾字、跟 Kotlin 相反 |
| ③附 | 路徑像測試用 `_rg_is_test_path` | 改用選擇點的 `_cs_choice_test_name` |
| ①1–3 | 誠實層、身分、主詞沒定義 | 〈用詞〉補三條 |
| ②1 | 舊否決比對用引號引了非原文 | 改成轉述 |
| ②2 | `tq_wiring_problems` 沒路徑 | 補路徑 |

另:新增條款 S26(細節出處檢查改用共用核心後照綠)。

## r1 收貨(2026-12-21,四席 sonnet:架構對齊、整合、正確性、邊界)

發現編號:架構對齊 A1–A7、整合 I1–I11、正確性 C1–C15、邊界 B1–B16,照各席報告的條目順序。機械三道:report-normalize(整合、邊界改格式)、quote-check(只有 C9 一句不足 10 字錨不到)、refcheck(整合一筆 missing 是它指出「那支檔永遠不會出現」,屬預期)。

### 機械重現(載入工作樹 scripts/lumos,臨時目錄 mktemp,不動 repo)

| id | 命令(摘要) | 輸出 | 結果 |
|---|---|---|---|
| C2 | `_so_cs_statements` 讀 `Assert.Equal(1.0, x, 2)` 與 `…, 1)` | 兩者都 `(['1.0'], ['x'])` | HIT |
| C3 | 讀 `Assert.True(user.IsActive)`、`Assert.True(order.IsPaid)` | 預期那邊各是引數、實際那邊都 `[]` | HIT |
| C4 | 讀 `Assert.That(x, Is.GreaterThan(5))`、`Is.LessThan(5)`、`Assert.That(f, Is.True)` | 前兩者都 `[' (5)']`;第三個 `['f']` | HIT |
| C5、B4 | 讀 `Assert.Collection(l, i => Assert.Equal(1,i), i => Assert.Equal(2,i))` | 只回 1 句(外框) | HIT |
| C5 | 讀 `Assert.Multiple(() => { Assert.Equal(1,a); Assert.Equal(2,b); })` | 回內層 2 句 | HIT |
| B5 | 讀 `Should.Throw<Exception>(() => Run());`、`Equal(1, x);` | 都回 `[]` | HIT |
| B1 | `[Theory]` 後 130 列 `[InlineData]` 再接方法 | `_so_cs_functions` 回空;100 列時認得 `A` | HIT |
| C12、B13 | `_TG_COND_IF.search("#if (NET8_0)\n")` | True | HIT |
| B12 | `$"{string.Join(")", xs)}"` 的測試檔 | `_so_cs_functions` 的 ok 是 False | HIT |
| C9 | (引句不足 10 字,quote-check 錨不到) | — | 不採信;主詞取法另由 C14、B2 折入 |
| 其他 | 對照程式段落讀過(file:line 皆 refcheck ok) | — | 採信 |

### 依根因分組與處置

- **組一 斷言判讀借用細節出處檢查(A1、C2、C3、C4、C5、B4、B6、I10、C8、B5、C9 以外的主詞問題 C14 部分、I11、C15):** 折。比對改用自己的 C# 斷言讀法(照 Kotlin `_tg_call_parts`/`_tg_split_expected`/`_tg_pair_key` 的形狀,保留全部引數、方向互換鍵帶引數、約束整段當預期值、外框名單不算一條但往內數),不再呼叫也不改 `_so_cs_statements`;S26 刪除。
- **組二 切方法靠有上限的正則(B1、B2、B7、B8、B9、B11、C14、C11、A2):** 折。比對自己寫線性的方法掃描器(屬性區段用括號表跳、不設條數上限,屬性名仍只經 `_cs_test_attr_pattern()` 判),類別路徑、`#if` 分支、參數型別的算法寫進〈用詞〉;`#if/#else` 各開大括號時退回「每組只留第一個分支」再配一次;函式前綴改 `_tg_cs_`。不動 `_so_cs_functions`(避免把細節出處檢查拉進審查面),REVISIT 另案讓它改用比對的掃描器(同 Kotlin 方向)。
- **組三 誠實層(I1、B3、I2、A5、A7、I7):** 折。`.cs` 不整個當已認得;改成一支共用判法「這支 `.cs` 兩版任一版有測試屬性」,三個呼叫端都用它,判不是的照列「沒比過」;拿掉 `_tg_seen_exts()`;點名四支會變的既有測試、誠實層計劃那行與常數註解;補其他寫死 Kotlin/Java 的字樣。
- **組四 抓不到清單對 C# 說謊(I3):** 折。`_TG_LIMITS` 每句加語言前綴(Kotlin/Java、C#、共通),新條款釘「每句都有前綴」。
- **組五 第一版作廢的連帶(I4、I5、I8):** 折。範圍 8 列出各篇回頭行怎麼處理(約束式判讀併入這篇、總路線改格、第一版各回頭行關閉、共用清單那行關閉)。
- **組六 單一規則誤報(C1、C6、C7、B16、I6、I9、C12、B13、C13、B15、B10、C10、B14):** 折。只有類別或 `#if` 變時只判 `tq/not-run`;(丙)要求 try 之後沒有斷言、(甲)豁免 try 尾端 `throw`;`.verified.` 只算改與刪、不在排除目錄;前置處理指令行在判讀前抹掉;`return;` 在 lambda 或區域函式裡不算;資料列只比位置引數、去字串外空白、一支方法一筆;`async void` 只判 MSTest、NUnit;`DiscoverInternals` 類別也豁免;TUnit 進天花板。
- **放行(附理由):** A3(種類 `cs` 是「要看內容才知道是不是測試」的分流,跟 Kotlin 看路徑不同,不能併進 `test`;規則表那層照語言欄分派)、A4(看內容是需求:路徑判法會漏;只在讀不到內容時退回路徑判法,已寫明)、A6(C# 說明要寫 C# 寫法,改共用字樣會動 Kotlin 既有輸出與測試)、B12(內插字串洞裡的巢狀字串是共用剝字串掃描的既有限制,結果是可放行的 `tq/unparsable`,進天花板,不在這份修共用掃描)。
- **不採信:** C9(引句不足十字錨不到)。

### 先查世界

- PRIOR-ART:組一 —— xunit `Assert.Equal(double expected, double actual, int precision)` 第三個引數是精度、另有 tolerance 與 MidpointRounding 多載,所以第三個以後的非字串引數要進期望值(https://xunit.net/xunit.analyzers/rules/xUnit2016 、https://xunit.net/releases/v2/2.4.2-pre.12);NUnit 約束模型把判斷整個放在第二個引數(`Is.GreaterThan(0).And.LessThan(100)` 可串),所以約束要整段當預期值、不能抹約束名(https://docs.nunit.org/articles/nunit/writing-tests/assertions/assertion-models/constraint.html 、https://docs.nunit.org/articles/nunit/writing-tests/constraints/Constraints.html)。採用:照 Kotlin 比對自己的斷言讀法。方向:對 — Kotlin 比對本來就自有斷言讀法,兩個來源都說明約束與精度是期望值的一部分。
- PRIOR-ART:組二 —— .NET 正則最佳做法要求重複群組的選項互斥、可能時改線性做法(https://learn.microsoft.com/dotnet/standard/base-types/best-practices-regex 、https://learn.microsoft.com/dotnet/standard/base-types/backtracking-in-regular-expressions)。採用:用括號表的線性掃描取代有上限的長正則;排除:加大上限常數(只是把懸崖往後推)。
- PRIOR-ART:組三 —— CodeQL 文件寫明抽取診斷只涵蓋看過的檔,沒看到的檔不會被報(https://docs.github.com/en/code-security/how-tos/scan-code-for-vulnerabilities/troubleshooting/troubleshooting-analysis-errors/extraction-errors-in-the-database)。採用:逐檔判「真的比過」才不列,不按副檔名一刀切。
- PRIOR-ART:組六 catch —— 測試壞味道目錄的 Exception Handling 只要有 try/catch 就列(https://test-smell-catalog.readthedocs.io/en/latest/Issues%20in%20test%20steps/Issues%20in%20exception%20handling/Exception%20Handling.html),太寬;採用較窄的(丙)加「try 之後沒有斷言」。
- PRIOR-ART:組六 Verify —— Verify 的流程是第一次跑產生 `.received.`、人接受後改名成 `.verified.` 提交(https://github.com/VerifyTests/Verify);所以新增的 `.verified.` 是正常流程,只算改與刪。
