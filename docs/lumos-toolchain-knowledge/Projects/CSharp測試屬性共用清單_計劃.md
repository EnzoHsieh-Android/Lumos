---
type: project
status: done
created: 2026-12-06
updated: 2026-12-06
tags:
  - type/project
  - status/done
  - scope/guards-gates
lands_in:
  - Systems/test-profile-multiplatform
related:
  - "[[Projects/CSharp測試守衛_計劃]]"
  - "[[Projects/CSharp測試比對_計劃]]"
  - "[[Projects/CSharp綁定測試讀結果檔_計劃]]"
  - "[[Projects/CSharp選擇點回指_計劃]]"
---
# CSharp測試屬性共用清單_計劃

(第 3 層定稿草稿,拆分自總綱 [[Projects/CSharp測試守衛_計劃]](2026-12-06)。這份以 [[Projects/CSharp選擇點回指_計劃]] 那批程式先合進主線為前提,見〈落地順序〉。)

## 摘要

- **做一件事。** 綁定測試閘的存在性檢查(`TEST_METHOD_RE`)開始認 NUnit 與 MSTest 的測試屬性,並把 C# 測試屬性的「同一份基本清單」落成一個具名常數 `_CS_TEST_ATTR_NAMES`,認屬性名的三條規則落成一個建構函式 `_cs_test_attr_pattern()`。從它們組出的有三處:兩個讀者([[Projects/CSharp測試比對_計劃]] 判有無測試屬性的 Python 正則,與這份的存在性檢查),加上比對那半第 1 步找自訂屬性宣告檔的 `git grep -E` 預篩樣式;三處都從同一個常數組出,不各寫一份名字。[[Projects/CSharp綁定測試讀結果檔_計劃]] 不直接讀,是透過存在性檢查用到。經 `methods_for` / `discover_test_methods` 間接讀同一份集合的讀者(規格閘留痕推送閘、`spec-trace`、修正關卡的 `tests-exist`、派工鏡頭的綁定測試徽章)也跟著認,見範圍 2 同步清單。
- **前提:** 選擇點那批([[Projects/CSharp選擇點回指_計劃]] 的程式)先合進主線;這份是先落地的共用清單提交,另兩份都依賴它(〈落地順序〉)。
- **代裁:** 存在性檢查也認 NUnit 與 MSTest([[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十一項)、綁定測試那份退回時這份保留(第十八項),以及 r1 設計審的六項、r2 設計審的五項、r3 設計審的工具內部取捨(〈審計修正紀錄〉),都是編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核。

## 白話

lumos 真的跑合約綁的那支 C# 測試之前,會先查那個測試名字在程式裡存不存在。這道查法現在只認 xunit 的寫法,NUnit、MSTest 的測試一律當成「不是測試」而擋下。這份讓它也認另外兩家,同時把「哪些屬性算測試」寫成程式裡的一份清單:比對那份判一支檔有沒有測試、找自訂屬性宣告的預篩、這道查法認測試名,都從同一份清單與同一套規則組出來,不各抄一份;綁定測試那份走這道查法,也就跟著用到。屬性一長串、單一屬性很長的真實測試檔也要認得(每個上限有下限也有天花板),病態檔也不能卡住(輸入放大 4 倍、耗時少於 8 倍),記憶體也有上限。

## 為什麼

- **NUnit、MSTest 的測試綁不上。** 綁定測試閘真跑之前會用 `TEST_METHOD_RE` 查綁的名字存不存在,它現在只認 xunit 的 `[Fact]`/`[Theory]`/`[SkippableFact]`,NUnit、MSTest 的測試照現狀會被擋(名字在程式碼出現,判偽證據;專案可自己設 `test.method_regex`),輪不到讀結果檔。
- **不另案。** 另案(S2 只驗 xunit,NUnit 與 MSTest 只驗結果檔讀法)會讓 NUnit、MSTest 專案綁的測試一律被擋(判偽證據;[[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十一項)。
- **先落地、只一份。** 比對與存在性檢查兩個讀者都要認 C# 測試屬性,各寫一份清單會分岔;獨立成先落地的共用提交、清單落成一個具名常數、規則落成一個建構函式,兩個讀者與比對那半的預篩樣式都從它組出,另兩份計劃才能互不相依(總綱〈審計修正紀錄〉設計審 r2 組七;r1 設計審組五;r2 設計審組二)。

PRIOR-ART: 同 repo 沿用五樣——選擇點那批的 `TEST_METHOD_RE`(方法名那段已認非 ASCII,在它之上改)、選擇點那批已照 C# 語法寫好的剝法 `_cs_strip_spans`(經 `_strip_c_comments(csharp=True)` 接上)、`discover_test_methods` 先剝註解再比對的讀法、`KOTLIN_TEST_RE`/`JAVA_TEST_RE` 中段加長度上限的有界寫法、`_INV_TAG_KEYS` 一個具名常數給兩個讀者共用的寫法;屬性清單照 NUnit 與 MSTest 官方文件(〈依據來源〉)。不照抄 Java 那列的 `c-style+strings`:那是一般 C 式剝法,不認 C# 的 `@$"…"`(與 `$@"…"`)和三個以上引號的原始字串,字串裡的假測試照收、字串外的真測試反被吃掉(r1 設計審邊界席,編排者重現)。世界解是各框架用 Roslyn 認測試方法,要裝 .NET SDK,零依賴家規不用(同 [[Projects/CSharp測試比對_計劃]]〈不做〉不用 Roslyn)。

RETIRE-IF: `scripts/lumos` 的 `TEST_PROFILES["csharp-xunit"]` 不再以 `TEST_METHOD_RE` 當 `method_re`(存在性檢查改用別的認法,例如改讀語法樹)時,這份的正則擴充與綁它的測試(S1、S3、S4、S6 各支)一起撤;`_CS_TEST_ATTR_NAMES`、`_cs_test_attr_pattern()` 與 S5 那支測試在比對那半還從它們組正則時留著(〈回退〉第 1 步與第 2 步兩處的同一條但書:常數與建構函式在第 1 步、S5 測試在第 2 步)。判法是機械的:讀那一列的 `method_re` 指向誰。[[Projects/CSharp測試比對_計劃]]、[[Projects/CSharp綁定測試讀結果檔_計劃]] 任一份退回時這份不撤(〈回退〉)。第一版比對計劃已作廢,比對那半現在的讀者是 [[Projects/CSharp測試比對第二版_計劃]](判有無測試屬性的 `_tg_cs_is_test_text` 與 `_tg_cs_attr_re` 都從 `_cs_test_attr_pattern()` 組);第二版退回時這份同樣不撤,但比對那半的讀者就只剩存在性檢查。

REVISIT:[when-symbol:scripts/lumos::_CS_TEST_ATTR_NAMES][by:2027-01-31] 實作後代碼審重新量 r3 折入的效能條款(CPU 時間判法、記憶體 64MB、上限常數範圍),量不過就回頭改設計 [closed:2026-12-07 實作已量:測試 t_bound_tests_cs_test_method_re_bounded 量 CPU 時間放大 4 倍少於 8 倍、tracemalloc 峰值不超過 64MB、8 個上限常數落在範圍內,代碼審三輪全綠]

REVISIT:[when-symbol:scripts/lumos::_CS_TEST_ATTR_NAMES][by:2027-03-31] 實作代碼審效能組再出 major,就另開計劃把屬性鏈判讀換成線性掃描器(profile 的 `method_re` 介面、專案自設 `test.method_regex` 與所有 `findall` 讀者的改動列入那份計劃);沒出就在這行加 `[closed:]` [closed:2026-12-07 實作代碼審三輪(code-CSharp測試屬性共用清單)沒有效能類 major,不另開線性掃描器計劃]

REVISIT:[when-file:configs/ast-grep/csharp-test-guard/sgconfig.yml][by:2027-01-31] 比對那份([[Projects/CSharp測試比對_計劃]])落地時,把 S5 比對那半的斷言寫成「常數裡每個名字加 `Attribute` 尾都被比中」(它的預篩改成只比以 `Attribute` 結尾的基底名,見那份 r1 設計審),並同步這份 S5 條款與預期值表的字面 [closed:2026-12-21 第二版不做 ast-grep 預篩]

## 現況(讀選擇點那批 cdd0f361d 的 `scripts/lumos` 得到的;主線的 `TEST_METHOD_RE` 方法名那段還只認 ASCII 開頭,主線也還沒有 C# 剝法)

| 項目 | 現況 | 怎麼知道的 |
|---|---|---|
| 存在性檢查的正則 | `TEST_METHOD_RE` 只認 `[Fact]`/`[Theory]`/`[SkippableFact]`(後接 `\b`,屬性引數是「不含 `]` 的任意字」),後面可接多個屬性(數量沒有上限);屬性之間不允許夾預處理指令行;存取修飾之後只允許 `async`;方法名後直接接 `(`(不認泛型參數);方法名那段認非 ASCII 開頭(選擇點那批) | 讀碼(選擇點那批) |
| 剝註解 | `TEST_PROFILES["csharp-xunit"]` 沒設 `comment_strip`,`discover_test_methods` 取預設 `c-style`(不剝字串);Java 那列是 `c-style+strings` | 讀碼(選擇點那批) |
| C# 專用剝法 | 選擇點那批已有 `_cs_strip_spans`(認 `$`、`$$`、`$@`、`@$`、逐字字串、原始字串),由 `_strip_c_comments(csharp=True)` 接上、給選擇點的 C# 那一列用;`_strip_test_comments` 只認 `c-style` 與 `c-style+strings`,目前走不到它 | 讀碼(選擇點那批) |
| 自設正則 | `_apply_test_overrides` 採用專案自設的 `method_regex` 時只換 `method_re`,`comment_strip` 不動 | 讀碼(選擇點那批) |
| 說明字樣 | `TEST_PROFILES["csharp-xunit"]` 的 `attr_hint` 只列 `[Fact]/[Theory]/[SkippableFact]`;`cmd_doctor` 的綁定檢查只在「偽證據」訊息(名字在程式碼出現、但不是測試方法)印它,「懸空」訊息(程式碼中找不到)不印;推送閘 `_run_bound_tests` 的偽證據訊息是固定字串、不帶 `attr_hint` | 讀碼(選擇點那批;r2 設計審 C3、RB3,編排者重現;r3 設計審 I2) |
| 間接讀者 | 規格閘留痕推送閘 `_spec_gate_push_one` 用 `methods_for` 把綁定判成 `real` 或 `dangling`,已完成計劃留痕裡判 `dangling` 的只記一句「留痕裡的測試找不到」、不擋;`clause_bindings` 與 `_clause_bindings_for`(`spec-trace`)、`cmd_loop_fix_check` 的 `tests-exist`、派工鏡頭(`_dispatch_lens_graph`、`cmd_dispatch_lens_spec`、`_bound_tests_for_diff`)都經 `_platform_test_index` 的 `methods_for` 讀同一份集合,而它最終呼叫 `discover_test_methods` | 讀碼(主線 `scripts/lumos` 這幾個函式;選擇點那批的 `_spec_gate_push_one` 同形;r3 設計審 I1,編排者重現) |
| 剝法守衛測試 | `scripts/test_lumos.py` 的 `t_comment_strip_keeps_strings_all_c_style` ③ 斷言所有設定列的 `comment_strip` 只在 `c-style`、`c-style+strings`、`none` 三種之內 | 讀碼(主線;r2 設計審 C2、I2、RB4,編排者重現) |
| 其他讀者 | `_platform_name_files`(殘留索引與涵蓋報告的情境對照)先剝再比;`_lens_fallback` 受影響測試那一格對原文跑 `finditer`,時限只在檔與檔之間查,方法名要合 `_LENS_IDENT_RE`(只認 ASCII)才列;`_anchor_migration_hint` 在設定列沒有 `file_name_match` 時直接回空字串(C# 那列沒有) | 讀碼(選擇點那批) |

## 範圍

1. **同一份基本清單。**
   - C# 測試屬性的基本清單只訂這一份,落成 `scripts/lumos` 裡一個具名常數 `_CS_TEST_ATTR_NAMES`(官方屬性名清單):`Fact`、`Theory`、`SkippableFact`、`Test`、`TestCase`、`TestCaseSource`(單獨出現也算,NUnit 如此)、`TestMethod`、`DataTestMethod`。
   - **規則寫在程式裡:** 另定一個建構函式 `_cs_test_attr_pattern()`,把三條規則寫在程式裡——「名字以 `Fact`、`Theory` 結尾的也算(例 `WindowsFact`)」、「可帶 `Attribute` 尾與命名空間前綴(例 `NUnit.Framework.Test`)」、「名字只是含 `TestMethod` 的不算」——回傳「屬性名」那一段正則(非擷取,理由見範圍 2 正則形狀第 4 點)。名字後面的邊界也在這裡定:官方名(與 `Fact`、`Theory` 結尾的名字)後只可接 `Attribute`、`(`、`]`、`,` 或空白(範圍 2);邊界用前瞻、不吃字元(逗號合併鏈與收尾 `]` 要留給後面接)。
   - **選填參數(r3 設計審 I5):** `_cs_test_attr_pattern()` 收一個選填參數放額外的屬性名(比對那半的自訂屬性用,[[Projects/CSharp測試比對_計劃]] 範圍 1 第 1 步找到的);額外名字套同一套邊界、`Attribute` 尾與命名空間前綴規則,不另寫一份。沒帶參數時回傳的正則就是存在性檢查用的那一段。
   - 兩個讀者都呼叫 `_cs_test_attr_pattern()` 組出自己的正則,不各自手寫規則、不各抄一份名字:存在性檢查的 `TEST_METHOD_RE`(範圍 2,這份落地時做);比對那半判有無測試屬性的 Python 正則([[Projects/CSharp測試比對_計劃]] 範圍 1,那份落地時做)。比對那半第 1 步的 `git grep -E` 是找「繼承測試屬性的自訂屬性宣告檔」的基底名預篩(語意跟兩個讀者不同),名字部分在執行時從 `_CS_TEST_ATTR_NAMES` 組出、不在程式裡寫死;可以比清單寬、不得比清單窄。**寬在哪(r3 設計審 I4):** 樣式全文是基底名的超集——前面的 `[[:alnum:]_]*` 吃掉 `Fact`、`Theory` 結尾的名字,所以 `SkippableFact` 這類不必列名;S5 對它的斷言是「常數裡每個名字都被這個樣式比中」(不窄於常數),不逐字比全文。**差異:** 比對那邊另加從被比那一版找到的自訂屬性([[Projects/CSharp測試比對_計劃]] 範圍 1 第 1 步);綁定測試的存在性檢查(範圍 2)不認自訂屬性。

2. **存在性檢查也認 NUnit 與 MSTest**(代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十一項):`TEST_METHOD_RE` 在選擇點那批的版本(方法名那段已認非 ASCII)之上改(rebase),不要用主線舊版。這一項(連 S1、S3–S6 的測試與 `comment_strip`、`custom_regex_strip` 改動)獨立成一個先落地的共用提交,[[Projects/CSharp測試比對_計劃]] 與 [[Projects/CSharp綁定測試讀結果檔_計劃]] 都依賴它(〈落地順序〉)。
   - **屬性清單**從範圍 1 的 `_CS_TEST_ATTR_NAMES` 經 `_cs_test_attr_pattern()` 組出:官方名整個相等(原有的 `Fact`、`Theory`、`SkippableFact`,加 `Test`、`TestCase`、`TestCaseSource`、`TestMethod`、`DataTestMethod`),加上名字以 `Fact`、`Theory` 結尾的(例 `[WindowsFact]`);可帶 `Attribute` 尾、可帶命名空間前綴(`NUnit.Framework.Test`),前綴最前面還可帶 `global::`(C# 別名限定詞,`[global::NUnit.Framework.Test]`;r3 設計審 C5);官方名後只可接 `Attribute`、`(`、`]`、`,` 或空白,不吃前綴相符的別名(`[TestCaseX]`),也不吃名字後接 `.` 的別的屬性(`[Test.Slow]`)。不用 `\b`:`\b` 在 `t` 與 `.` 之間成立,會放過 `[Test.Slow]`,而且官方名後接 `\b` 就不可能再接 `Attribute` 尾(r2 設計審 B4)。`TestCaseSource` 單獨出現算測試(NUnit 如此)。存在性檢查不認自訂屬性(比對那邊才認,[[Projects/CSharp測試比對_計劃]] 範圍 1)。
   - **逗號合併:** 同一對方括號裡用逗號合併的屬性也認(`[Category("Slow"), Test]`、`[Priority(1), TestMethod]`、`[Category("a"), TestCase(1, 2)]`)。測試屬性前面的項目用括號配對跳過(每個項目是名字、可接一組小括號,小括號裡可含一層小括號或一層方括號與字串,例 `[Values(new[]{1,2}), Test]`;r3 設計審 B3),不得用「不含 `]` 的任意字再找 `,\s*名字`」——那樣 `[Category(Test.Slow)]` 這種引數裡出現官方名的非測試屬性會被收。
   - **屬性引數**允許一層方括號(`new[] {1,2}`、`"a]b"` 這類):屬性那段與後續屬性那段從「不含 `]` 的任意字」改成能吃一層巢狀方括號與字串常值的形狀。
   - **正則形狀另補四點**(r1 設計審):
     1. 屬性之間、最後一個屬性與存取修飾之間,允許整行預處理指令(該行去掉前導空白後以 `#` 開頭,例 `#if`、`#else`、`#endif`、`#region`、`#pragma`)。依據:C# 預處理指令必須獨占一行,所以「整行 `#` 開頭」是精確的形狀。行尾可為 `\n` 或 `\r\n`:指令行以 `\n` 為界(行內容不含 `\n`、可含 `\r`),不用 `$` 加多行旗標(r2 設計審 B5;預期值表有 CRLF 版一列)。
     2. 方法名後允許一段泛型參數 `<…>`(內容不含 `(`、`)`)再接 `(`。依據:NUnit 官方支援泛型測試方法。
     3. 存取修飾之後,`async` 與 `static`、`virtual`、`override`、`sealed`、`new`、`unsafe`、`partial`、`extern` 順序任意(`public async override Task`、`public override async Task` 兩種 C# 都合法)。
     4. 其餘結構(回傳型別、方法名)照舊。新增的括號一律用非擷取 `(?:…)`:`_test_name_of_match` 取第一個非空的擷取群組當方法名,`TEST_METHOD_RE.findall` 的既有測試也要求只有一個擷取群組;多一個擷取群組,方法名就會被屬性名蓋掉。
   - **效能:** 屬性本體、字串、後續屬性鏈、預處理指令行、泛型參數、命名空間前綴段數、名字長度、各處空白都用有界量詞,分支之間互斥(同一段文字只有一種吃法),照 `KOTLIN_TEST_RE`、`JAVA_TEST_RE` 中段加長度上限的先例。
     - **上限寫成具名常數**(名字由實作定,放在 `_CS_TEST_ATTR_NAMES` 旁;r3 設計審 R2),每個常數有下限與天花板,天花板=下限的 2 倍:屬性鏈 128–256 個屬性、單一屬性本體 1000–2000 字元、預處理指令行 400–800 字元。命名空間前綴段數、名字長度、各處空白的上限(C4)、內層方括號與字串的個數上限(R3)也各是一個常數,數字由實作定、寫進同一組;字串個數上限要容得下預期值表「記憶體」那列的 40 個。
     - **計數口徑**(r3 設計審 R4、C3、R5):上限一律數字元。屬性本體=方括號之間的全部字元(含屬性名與小括號);指令行=從 `#` 到行尾、不含 `\r`、`\n`。屬性鏈數的是屬性個數;夾在屬性之間的預處理指令行不占名額,但任兩個屬性之間至多 2 行指令行。
     - **形狀:展開式**(r3 設計審 R3):屬性本體與字串寫成展開式——一般字元用單一字元類一段一段吃,只有遇到內層方括號或字串時才進群組;不寫成「每個字元一個分支、群組加量詞」(那樣每個迭代存一格回溯狀態,記憶體隨屬性內容線性膨脹,編排者重現:每 0.4MB 輸入約 47MB)。依據是本 repo `_strip_c_comments` 上方的註解(同型事故與展開式解法:32MB 字串要 4GB、改展開式後只要字串本身那麼多)。展開式本身不用佔有式,所以 `TEST_METHOD_RE` 這個模組層常數仍能在舊 Python 載入(見下一條與 `t_lumos_module_level_regex_loads_on_old_python`)。
     - **下限的依據**(r2 設計審 C1、B1、I1、R1;r3 設計審 C1;代決):後續屬性鏈至少 128 個屬性——`[DataRow]`、`[InlineData]` 這類不是起點,鏈一超限整支方法漏掉;語料裡測試屬性後接非起點屬性最長 35–36 行(stryker-net 的 `[TestMethod]` 加 `[DataRow]` 形狀);Sonarr 那支檔 `should_parse_single_episode` 前有 181 個 `[TestCase]`(緊鄰最長 87 行,中間夾空行與註解),但每個都是起點、不靠鏈長;取 128 留餘裕。單一屬性本體(方括號內)至少 1000 字元(語料單行最長 824)。整行預處理指令行至少 400 字元。鏈與本體兩個下限由預期值表 S1 的三列正例守,指令行下限由 CRLF 那列的 `#if` 行守(那行寫滿 400 字元)。
     - **判法:** 病態輸入的耗時用 `time.process_time()` 量 CPU 時間、每個尺寸跑三次取最小值,輸入放大 4 倍時耗時應少於 8 倍(本 repo `t_arch_target_rule_show_many_fields_linear` 的倍率先例,`process_time` 與取三次最小值是這份為避開機器忙閒另加的),條款 S4。守的是不超線性,不是絕對秒數(R1:牆鐘在機器忙時會翻紅;下限放大後,長屬性的正常輸入本身就可能超過 1 秒,固定 1 秒也會跟下限打架)。倍率判法對「上限取多大」沒有分辨力(輸入行數超過鏈上限後耗時正比於輸入乘上限,放大比恆為輸入倍數),所以上限大小另由 S4 直接讀常數斷言落在「下限 ≤ 值 ≤ 天花板」(R2),記憶體由 S4 用 `tracemalloc` 量最壞輸入峰值不超過 64MB。不得用佔有式量詞或原子群組:`TEST_PROFILES` 在模組載入時就引用 `TEST_METHOD_RE`,不能改成 `_lazy_re` 延後編譯,而模組層的 `re.compile` 用了那兩種寫法舊版 Python 會載入失敗。`t_lumos_module_level_regex_loads_on_old_python` 只掃字面 pattern;`TEST_METHOD_RE` 改成從常數組出後不再是字面,那支測試看不到它,所以 S4 那支測試另外用同一個 `_re_has_new_syntax` 斷言 `TEST_METHOD_RE.pattern` 沒有這兩種寫法。
   - **字串裡的反例:** `TEST_PROFILES["csharp-xunit"]` 的 `comment_strip` 設新值 `csharp+strings`:`_strip_test_comments` 認這個值,走 `_strip_c_comments(txt, blank_strings=True, csharp=True)`(選擇點那批的 `_cs_strip_spans`,認 `$`、`$$`、`$@`、`@$`、逐字字串、原始字串)。不用 Java 的 `c-style+strings`,理由見 PRIOR-ART。反例測試走 `discover_test_methods`,不直接對正則跑。
   - **自設正則的剝法:** `TEST_PROFILES["csharp-xunit"]` 另加欄位 `custom_regex_strip: "c-style"`;`_apply_test_overrides` 採用專案自設的 `method_regex` 時,若設定列有 `custom_regex_strip` 就把 `comment_strip` 換成它(自設正則編不過、沒被採用時不換)。理由:自設正則可能從字串取名(例 `[Fact(DisplayName = "…")]`、`[Scenario("…")]`),連字串一起剝會讓它全取不到(r1 設計審 C1、I1,編排者重現)。只放在 C# 那列:Java 那列同樣是剝字串(`c-style+strings`),自設正則從字串取名同樣會取不到,這份刻意不動 Java——超出範圍,而且動了會改變既有 Java 專案(已在現行行為下運作)的行為(r2 設計審架構對齊席 ⚠;代決)。所以「專案自設的 `test.method_regex` 照舊優先」的意思是:照舊優先,而且 C# 的剝法退回升級前的 `c-style`。
     - REVISIT:2027-06-30 看有沒有 Java 專案回報自設正則從字串取名取不到,有就把 custom_regex_strip 也加到 Java 那列
   - **收不到假測試的反例:** 寫在註解裡的屬性、寫在字串字面值裡的屬性(含 `@$"…"` 與原始字串)、名字只是包含這些字的別的屬性(例 `[TestFixture]`、`[TestClass]`、`[TestMethodExtension]`)、官方名後接 `.` 的別的屬性(例 `[Test.Slow]`)、官方名只出現在非測試屬性的引數裡(例 `[Category(Test.Slow)]`)後面接的方法,都不算測試方法(條款 S6)。
   - **說明字樣:** `attr_hint` 釘死成 `[Fact]/[Theory]/[SkippableFact]/[Test]/[TestCase]/[TestCaseSource]/[TestMethod]/[DataTestMethod](另認名字以 Fact、Theory 結尾的;自訂屬性請設 test.method_regex)`。它印在「偽證據」訊息(名字在程式碼出現、但不是測試方法),不印在「懸空」訊息(程式碼中找不到);掛自訂屬性的測試方法名字在程式碼裡找得到,綁它會走偽證據那支,所以出口提示正好印給這種情形(r2 設計審 C3、RB3)。**兩處都印**(r3 設計審 I2):`cmd_doctor` 的綁定檢查已印;推送閘 `_run_bound_tests` 的偽證據訊息改成也帶 `attr_hint`(從該平台 profile 讀,只多印說明、不改擋放行),讓被擋的人在推送當下就看到 `test.method_regex` 這條出口。偽證據與懸空都擋,措辭分開。斜線列的名字以範圍 1 的清單為準。
   - **自設正則的寫法(r3 設計審 R6):** 專案自設 `test.method_regex` 要用有界量詞(`{0,N}`)才過得了 `_safe_user_regex`(它靜態擋「帶量詞的群組整體又被量詞修飾」的巢狀量詞,不跑正則);範例寫法(帶屬性鏈、群組內都是有界量詞,方法名放在唯一的擷取群組):`\[MyTest\][^\[\]]{0,200}(?:\[[^\]]{0,200}\][\s]{0,20}){0,16}public\s{1,4}(?:async\s{1,4})?(?:void|Task)\s{1,4}(\w{1,100})\s{0,4}\(`。`attr_hint` 的說明字樣補一句「自設正則請用有界量詞」。
   - **已知限制:**
     - 直接對原文跑 `method_re`、不先剝註解的讀者(`_lens_fallback` 的受影響測試那一格),遇到屬性行後面接行尾註解再換行(`[Test] // 說明` 換行接方法)仍收不到。反方向也成立:註解掉的屬性(`// [Test]` 換行接方法)與整段寫在字串裡的屬性加方法簽章,在那一格仍會被收成測試(多收)。讓 `_lens_fallback` 先剝註解會動到比對那邊的範圍,這份不處理。
     - 回傳型別含元組或含空白的泛型(`Task<(int,int)>`、`Task<Dictionary<string, int>>`)不收:MSTest 官方規定測試方法回傳 `void`、`Task`、`ValueTask`。屬性引數方括號兩層以上(`[TestCase(arr[idx[0]])]`)不收。兩者失敗方向都是被擋(名字在程式碼出現,判偽證據),不會放過假測試。
     - 下面這些寫法也不收,失敗方向同樣是被擋(判偽證據;r2 設計審 B6):修飾詞寫在存取修飾前(`async public`、`static public`)、`abstract`、回傳型別含 `global::`、屬性目標(`[method: Test]`)、逗號合併時前面項目的小括號兩層以上、`public/**/void` 這種註解黏字。
     - **預處理指令行文字含 `/*` 或引號**(`#region`、`#pragma` 等;r3 設計審 C2):剝法(選擇點那批的 `_cs_strip_spans`)會把它當註解或字串起點,吞掉後面的真測試。失敗方向是被擋(判偽證據);舊 `c-style` 同樣,這份不動選擇點那批。
     - **多行 `$@"…"` 內插字串的洞裡含雙引號**(r3 設計審 B1):剝法會提早收掉字串,字串裡後半段的假測試會被收成存在。失敗方向是放過,由真跑補上(真跑時找不到那支測試會判證不出跑過)。條款 S6 因此不宣稱涵蓋這一種,預期值表 S6 有一列記這個已知限制。
   - **同步清單**(也讀 `comment_strip` 加 `method_re` 的讀者,改完要一起看):
     - **間接讀者**(r3 設計審 I1):經 `_platform_test_index` 的 `methods_for` 與 `discover_test_methods` 讀同一份集合的讀者——規格閘留痕推送閘(`_spec_gate_push_one`)、`spec-trace`(`_clause_bindings_for`、`clause_bindings`)、修正關卡的 `tests-exist`(`cmd_loop_fix_check`)、派工鏡頭的綁定測試徽章(`_dispatch_lens_graph`、`cmd_dispatch_lens_spec`、`_bound_tests_for_diff`)。它們不另改程式,但行為會變:規格閘留痕裡已完成計劃綁 NUnit、MSTest 的測試,改前被判找不到(只記一句「留痕裡的測試找不到」、不擋);改後被判存在、會真跑,紅了或證不出跑過就擋。預期值表有一列(綁 S1),〈回退〉第 4 步發布說明補這件事。
     - `_platform_name_files`(殘留索引、pitfalls 分級、涵蓋報告的情境對照):改後 NUnit、MSTest 測試所在的檔會進索引,字串裡的假測試不再進;由 S1 正例那支測試守(預期值表有一列,拿掉這個讀者的新行為要紅)。
     - `_lens_fallback` 受影響測試那一格:跟著新正則跑;NUnit、MSTest 專案這格會從「(0)」變成列出方法,可能出現「識別度不足」;`_LENS_IDENT_RE` 只認 ASCII,非 ASCII 方法名算進未列名的數。寫成已知行為,預期值表有一列 `[manual:]`。
     - `_anchor_migration_hint`:C# 那列沒有 `file_name_match`,平常不讀;專案自設 `file_name_match` 時才讀。
     - 推送閘 `_run_bound_tests`:偽證據訊息改成也帶 `attr_hint`(範圍 2 說明字樣;只多印說明、不改擋放行),預期值表有一列(綁 S3)。
     - S6 的反例只守 `discover_test_methods`。
     - `scripts/test_lumos.py` 的 `t_comment_strip_keeps_strings_all_c_style`:③ 的允許集合加 `csharp+strings`(改測試檔先 `lumos anchor approve`);不加,這份一落地它就紅。〈回退〉「只退剝法」時把它改回(r2 設計審 C2、I2、RB4)。
     - `_strip_test_comments` 的說明文字:「剝法兩種」改成三種,補一條 `csharp+strings`(C#)走 `_strip_c_comments(blank_strings=True, csharp=True)`(r2 設計審 I2)。
     - `scripts/lumos` 裡 `TEST_METHOD_RE` 上方講「xUnit 屬性」的註解,改成講三家與 `_CS_TEST_ATTR_NAMES`、`_cs_test_attr_pattern()`(r2 設計審 I4)。
3. **文件與圖譜。** 在 `Systems/test-profile-multiplatform` 講 `csharp-xunit`=預設(`.cs`/`[Fact]`/…)的那一行補上 NUnit、MSTest、`comment_strip` 的 `csharp+strings` 與 `custom_regex_strip`(自設正則時剝法退回 `c-style`),並新增一行 `WHY:` 記這份的決定(存在性檢查認 NUnit、MSTest、不認自訂屬性;不用 Java 剝法的理由;寫齊 `[出處:]`、`[因:]` 兩個必有鍵,不選的寫 `[不選:]`);同一篇講剝法只有 `c-style` 與 `c-style+strings` 的那兩段(〈剝註解改成認字串〉那段與講 `c-style` 改成一趟認字串的那一行)補上 `csharp+strings`。`skills/lumos-project-notes/reference.md` 講 doctor Check T 對到 `[Fact]/[Theory]/[SkippableFact]` 方法那句,補上 NUnit、MSTest 的屬性(r2 設計審 I4)。**不改** `slim/skills/lumos-project-notes/reference.md`(r3 設計審 I3):`slim/FROZEN.md` 寫明 2026-08-20 起凍結,而且 `t_slim_skill_reference_scan_assertions` 釘住它的內容;只改主線那份。寫回用 `lumos summary-line` 這類指令改,不手改開頭欄位。`Systems/bound-tests-gate` 不改:它沒有講 `TEST_METHOD_RE` 的行,負責範圍也不含正則怎麼認測試。〈回退〉第 3 步退的就是這些文字。 [noclause:只改 Systems/test-profile-multiplatform 的圖譜文字與兩份 lumos-project-notes 的 reference.md 說明文字,沒有程式行為可測;由 lint 與推送前的筆記讀回守]

## 落地順序

開工前提已成立(2026-12-07):選擇點那批已合進主線(PR #275),開工前在主線上重跑 refcheck,12 筆都在、0 筆缺。

- **前提:** 選擇點那批([[Projects/CSharp選擇點回指_計劃]] 那批程式)先合進主線,這份才開工;在那批的 `TEST_METHOD_RE` 之上改。這個前提 2026-12-07 已成立(見本節第一行)。
- **依賴項**(那批有、主線還沒有):
  - `TEST_METHOD_RE` 方法名認非 ASCII;
  - `_cs_strip_spans` 與 `_strip_c_comments(csharp=True)`(`comment_strip` 的 `csharp+strings` 走它)。
- **整體順序:** 選擇點那批合進主線 → 這份(共用清單提交)→ [[Projects/CSharp測試比對_計劃]]、[[Projects/CSharp綁定測試讀結果檔_計劃]](兩者互不相依,都依賴這份)。
- **那批被撤回時:** 這份要跟著退,照〈回退〉第 1 步情境②:先退兄弟兩份(已落地的)→ 再退這份 → 最後退選擇點那批(依賴者先退)。

## 不做

- **不另做方法名非 ASCII 開頭的測試能綁**(`TEST_METHOD_RE` 那件):[[Projects/CSharp選擇點回指_計劃]] 那批已讓方法名那段改認非 ASCII 開頭,這份不重做,範圍 2 的擴充在那批的正則之上改。
- **不認自訂測試屬性**(存在性檢查):出口是專案自設 `test.method_regex`,剝法退回 `c-style`(範圍 2)。不另開 `test.comment_strip` 覆蓋出口(多一個設定面)。
- **不放寬回傳型別與兩層以上方括號**:照 MSTest 官方規定,寫成已知限制(範圍 2)。
- **總路線第 3 層另外四樣**(專案檔判定、風險分級認 C# 測試路徑、測試範本、測試品質收證吃結果檔)這份也不做,見總綱 [[Projects/CSharp測試守衛_計劃]] 的〈不做〉。

## 實務隱患

- 已排除:金流:這份只改存在性檢查的正則、剝註解方式與說明字樣,不碰收費或扣款
- 已排除:對外送出:這份只讀工作樹裡的測試檔做比對,不對外送出任何東西
- **可退,代價是回退何時到消費專案要看安裝方式。** 程式與圖譜都能還原提交回原樣(不寫檔、不動資料);回退何時到消費專案:軟連結到來源 clone 的,來源 clone 更新就到;複製進專案的要重跑更新;對外發布線(release 分支、tag)目前沒有落地([[Projects/全repo審視_計劃]] 第 7 項)。到的那一刻綁 NUnit、MSTest 的專案會被擋(判偽證據);出口同自訂屬性那條,專案自設 `test.method_regex`。所以這一類不寫「已排除」,回退時的發布說明見〈回退〉第 4 步(r2 設計審 RB5;r3 設計審 RB4 刪掉「release 線只前滾」)。另有一個方向的風險記成回頭條件:存在性檢查判偽證據、事後證明其實是真測試(漏認),見本節最後的 REVISIT(r3 設計審 RB5)。
- 守衛面沒有排除:這份改綁定測試閘的存在性檢查。下面逐條寫。
- **存在性檢查認不認得。** 綁定測試閘真跑之前會用 `TEST_METHOD_RE` 查綁的名字存不存在,它現在只認 xunit 的 `[Fact]`/`[Theory]`/`[SkippableFact]`,NUnit、MSTest 的測試照現狀會被擋(名字在程式碼出現,判偽證據;專案可自己設 `test.method_regex`),輪不到讀結果檔;代裁後範圍 2 加認 NUnit `[Test]`/`[TestCase]`/`[TestCaseSource]`、MSTest `[TestMethod]`/`[DataTestMethod]`,連夾預處理指令行、泛型方法、修飾順序任意都認(條款 S1);見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十一項。
- **收到假測試。** 寫在註解、字串裡的屬性,名字只是包含這些字的別的屬性,或引數裡出現官方名的非測試屬性,後面接的方法被認成測試時,綁不存在的名字會被判成存在、走到真跑才判沒證據。處理:`comment_strip` 改 C# 專用的 `csharp+strings`(認 `@$"…"` 與原始字串)、官方名後只可接 `Attribute`、`(`、`]`、`,` 或空白(擋 `[TestCaseX]`、`[Test.Slow]`)、逗號合併的前面項目用括號配對跳過,反例見條款 S6。只退剝法(`comment_strip` 回 `c-style`、正則擴充保留,〈回退〉)後回到這個狀態:字串裡的屬性加方法簽章會被當成測試方法(已知限制)。另兩個已知限制各有失敗方向:預處理指令行文字含 `/*` 或引號會吞掉後面的真測試(被擋);多行 `$@"…"` 的洞裡含雙引號會把字串裡的假測試收成存在(放過,由真跑補上),見範圍 2 已知限制。
- **漏認(行尾註解)。** 直接對原文跑 `method_re`、不先剝註解的讀者(`_lens_fallback` 的受影響測試那一格),遇到屬性行後面接行尾註解再換行仍收不到;反過來註解掉或寫在字串裡的屬性在那一格仍會被收成測試。處理:列為已知限制(範圍 2;條款 S1 的預期值)。
- **自訂屬性與自設正則。** MSTest 專案常見自訂屬性繼承 `TestMethodAttribute`(例 `[STATestMethod]`、msal-dotnet 的 `[RunOn(…)]`;MSTest 官方的 MSTEST0057 規則就是寫給這類自訂屬性的),存在性檢查不認;這類方法的名字在程式碼裡找得到,綁它們的會判偽證據(不是懸空,兩者都擋)。處理:出口是專案自設 `test.method_regex`,`attr_hint` 在偽證據訊息裡點出這個出口(只印在偽證據那支,r2 設計審 C3、RB3;`cmd_doctor` 與推送閘 `_run_bound_tests` 兩處都印,r3 設計審 I2;自設正則要用有界量詞才過得了 `_safe_user_regex`,範例寫法見範圍 2,R6);自設正則被採用時剝法退回 `c-style`,從字串取名的自設正則照升級前取得到名字(條款 S3)。
- **效能。** `_lens_fallback` 對原文跑 `finditer`,時限檢查只在檔與檔之間,單支病態檔(上萬行屬性後面沒有方法、屬性沒收尾)打斷不了;正則寫成會回溯的形狀時,每次健檢與推送前都會卡住。處理:範圍 2 的有界量詞加分支互斥,條款 S4 對五種病態形狀用 CPU 時間量「輸入放大 4 倍時耗時少於 8 倍」,另量記憶體峰值不超過 64MB。上限有下限之後(範圍 2),單支大型資料表檔(數百 KB 的 `[TestCase]` 表)的耗時與檔大小 × 鏈上限成正比,是線性;量級依上限常數的天花板算(鏈 256 個屬性、本體 2000 字元、指令行 800 字元),天花板由 S4 讀常數斷言鎖住,實際秒數由實作量測後寫進 Verification;時限只在檔與檔之間這條照留。
- **剝字串的長 `$`/`@` 串。** 選擇點那批的 `_cs_strip_spans` 遇到程式碼裡很長一串 `$` 或 `@` 是平方時間(r2 設計審 R3:席位量到 4 萬個約 3 秒);正常測試檔不會出現這種寫法。回頭條件見下一行。
- 結案時(2026-12-14)量過 `_cs_strip_spans`:長 `$`/`@` 串六種形狀(不接引號、`$@` 交錯、接字元字面值、未收尾字串、三引號未收尾、多段短串)在 1 萬到 16 萬字之間都是線性,最慢 0.03 秒,遠低於 1 秒門檻,不用改;記號正則開頭的負向回看讓一串 `$`/`@` 只從第一個位置試。
- REVISIT:2027-06-30 查接上的 C# 專案治理帳裡綁定測試閘判偽證據、事後證明是真測試(漏認)的筆數與放行紀錄,有就交人裁要不要回退或改正則

## 用詞與出處

- **〈要人裁〉第 N 項、代裁N**:總綱 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第 N 項(一到二十七全文留在總綱;「代裁十六」「代裁:十一甲」這類簡寫同指那一項)。
- **設計審 r1、r2**(不帶「本篇」的):總綱 [[Projects/CSharp測試守衛_計劃]] 拆分前的兩輪設計審;收貨與折法在卷證 `governance/review-reports/CSharp測試守衛/`。
- **r1 設計審(本篇)**:這份拆出後自己的第一輪設計審;收貨與折法在卷證 `governance/review-reports/CSharp測試屬性共用清單/`。席位代號 C=正確性、B=邊界、I=整合、R=資源併發、RB=回滾、A=架構對齊,數字是該席報告裡的序號。
- **r2 設計審(本篇)**:這份的第二輪設計審,卷證同一個目錄,代號同上。
- **r3 設計審(本篇)**:這份的第三輪設計審(上限的最後一輪),卷證同一個目錄,代號同上。
- **`csharp+strings` 與 `"csharp"`**:`csharp+strings` 是這份給 `TEST_PROFILES["csharp-xunit"]` 的 `comment_strip` 值(C# 語法加清字串,`_strip_test_comments` 認它);選擇點那批 `_CHOICE_LANGS` 的 `"csharp"` 是選擇點語言表的鍵(位置對齊剝法)。兩張分派表、語意不同,刻意不合併(r2 設計審架構對齊席 ⚠)。
- **懸空、偽證據**:`cmd_doctor` 綁定檢查的兩種擋法。懸空=綁的名字在程式碼中找不到;偽證據=名字在程式碼出現、但不是測試方法(`attr_hint` 只印在這一種)。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 1 比對與存在性共用同一份基本清單 | 原本範圍 1 與範圍 10 各寫一份清單,寫法不同會分岔;改寫成官方屬性名整個相等加 `Fact`/`Theory` 結尾,刪掉「含 TestMethod 都算」 | 讀卷證:`governance/review-reports/CSharp測試守衛/r2-fold-spec.md` 組五 C8、C10(設計審 r2 正確性席) |
| 1 清單落成具名常數、兩個讀者從它組出 | 兩個讀者(比對那半的 Python 正則、存在性檢查的 `TEST_METHOD_RE`)各寫一份正是會分岔的形狀;本 repo `_INV_TAG_KEYS` 已是一個常數給兩個讀者共用 | 讀碼 2026-12-06:`scripts/lumos` 的 `_INV_TAG_KEYS`;讀卷證:`governance/review-reports/CSharp測試屬性共用清單/r1-fold-spec.md` 組五(r1 設計審 A1、I3) |
| 1 三條規則做成建構函式 `_cs_test_attr_pattern()`、兩個讀者與比對那半的 `git grep` 預篩都從它或常數組出 | 規則只寫在說明文字裡,兩個讀者各自手寫照樣會分岔;比對那半的 `git grep` 樣式手抄了第三份名單(找自訂屬性宣告檔的基底名);查不到直接講這個形狀的外部來源,照 repo 先例 | 讀卷證:`governance/review-reports/CSharp測試屬性共用清單/r2-intake.md`〈先查世界〉組二(r2 設計審 B3、C4、A1、I3);讀碼:`scripts/lumos` 的 `_INV_TAG_KEYS` |
| 2 名字後的邊界改成只可接 `Attribute`、`(`、`]`、`,` 或空白 | `\b` 在 `t` 與 `.` 之間成立,會放過 `[Test.Slow]`;官方名後接 `\b` 就不可能再接 `Attribute` 尾 | 實測 2026-12-06:r2 設計審邊界席照 Python `re` 的 `\b` 語意核對 `[Test.Slow]` 會被放過,編排者讀正則語意確認(`governance/review-reports/CSharp測試屬性共用清單/r2-intake.md`〈編排者重現〉後段;r2 設計審 B4) |
| 2 有界上限的下限(鏈 128、本體 1000 字元、指令行 400 字元) | 語料裡測試屬性後接非起點屬性最長 35–36 行(stryker-net `[TestMethod]` 加 `[DataRow]` 形狀)、單行最長 824 字元;Sonarr 那支檔 `should_parse_single_episode` 前有 181 個 `[TestCase]`(緊鄰最長 87 行,夾空行與註解),但每個都是起點、不靠鏈長;鏈超限整支漏 | 實測 2026-12-06:r2 設計審資源併發席量六個語料倉庫,編排者在 corpus-cs 的 Sonarr `SingleEpisodeParserFixture.cs` 與 stryker-net `LinqMutatorTest.cs` 重現(`governance/review-reports/CSharp測試屬性共用清單/r2-intake.md`〈編排者重現〉,r3-intake.md 的 C1 重現補口徑);下限數字是設計者定(代決) |
| 2 上限寫成具名常數、天花板=下限 2 倍、S4 讀常數斷言 | 倍率判法對上限大小沒有分辨力:輸入行數超過鏈上限後耗時正比於輸入乘上限,放大比恆為輸入倍數,上限選 128 或 4000 都過;確定性斷言常數範圍才鎖得住 | https://regular-expressions.info/catastrophic.html (超線性判準只看放大比);讀碼:`scripts/test_lumos.py` 的 `t_arch_target_rule_show_many_fields_linear`(倍率判法只比放大比,不看上限大小;r3 設計審 R1、R2,編排者核對邏輯、沒重跑耗時);天花板 2 倍是設計者定(使用者 2026-12-06:「無人值守，你代簽」,代決) |
| 2 計數口徑(字元、指令行不占鏈名額、兩屬性間至多 2 行指令行) | 單位不一致時下限與上限對不上(本體算字元或屬性名、指令行算不算鏈),r3 三席各自讀出不同口徑 | 讀碼:`scripts/lumos` 的 `TEST_METHOD_RE`(屬性本體、指令行的現行寫法);r3 設計審 R4、C3、R5 合併;口徑與「至多 2 行」是設計者定(使用者 2026-12-06:「無人值守，你代簽」,代決) |
| 2 本體與字串寫成展開式 | CPython `re` 對重複群組每個迭代存一格回溯狀態,每個字元一個分支的寫法記憶體隨內容線性膨脹(編排者重現:每 0.4MB 輸入約 47MB);本 repo 同型事故用展開式解 | https://regular-expressions.info/catastrophic.html ;https://github.com/python/cpython/issues/80040 (r3 收貨紀錄〈先查世界〉組一);讀碼:`scripts/lumos` 的 `_strip_c_comments` 上方註解 |
| 2 效能改 CPU 時間、4 倍對 8 倍判法 | 回溯式正則的最壞情形隨輸入超線性成長,檢測方式是比輸入放大時的耗時比;本 repo 已有「1 秒內,或輸入放大 4 倍時耗時不到 8 倍」的先例(那支測試用牆鐘 `perf_counter`);`process_time` 只算本程序 CPU、不受別的程序搶 CPU 影響,取三次最小值,是這份另加的(代決) | https://arxiv.org/abs/2311.17620 ;https://v8.dev/blog/non-backtracking-regexp (r2 收貨紀錄〈先查世界〉組一);讀碼:`scripts/test_lumos.py` 的 `t_arch_target_rule_show_many_fields_linear`;r3 設計審 R1 |
| 2 回退何時到消費專案看安裝方式 | 「release 線只前滾」沒有出處;`Lumos/release` 分支最後一次提交 2026-09-07,對外發布線(release 分支、tag)裁定後未落地,實際分發看安裝方式 | 讀 [[Projects/全repo審視_計劃]] 第 7 項;`governance/review-reports/CSharp測試屬性共用清單/r3-intake.md` 的 RB4 重現(2026-12-07) |
| 2 `global::` 前綴 | C# 別名限定詞 `global::` 可放在命名空間前綴最前面 | https://learn.microsoft.com/dotnet/csharp/language-reference/operators/namespace-alias-qualifier (r3 設計審 C5;2026-12-07 未重開,引規格名稱) |
| 2 自設正則要有界量詞 | `_safe_user_regex` 靜態擋「帶量詞的群組整體又被量詞修飾」的巢狀量詞,不跑正則 | 讀碼 2026-12-07:`scripts/lumos` 的 `_safe_user_regex`(r3 設計審 R6) |
| 2 預處理指令行尾可為 `\r\n` | C# 預處理指令獨占一行,檔案可用 CRLF 換行 | https://learn.microsoft.com/dotnet/csharp/language-reference/preprocessor-directives (r2 收貨紀錄〈先查世界〉組五,r2 設計審 B5) |
| 2 `TEST_METHOD_RE` 屬性清單 | NUnit `[Test]`、`[TestCase]`、`[TestCaseSource]`(單獨出現也是測試),MSTest `[TestMethod]`、`[DataTestMethod]`;屬性可省 `Attribute` 尾、可帶命名空間 | https://docs.nunit.org/articles/nunit/writing-tests/attributes/test.html ;https://docs.nunit.org/articles/nunit/writing-tests/attributes/testcasesource.html ;https://learn.microsoft.com/en-ca/dotnet/Core/testing/unit-testing-mstest-writing-tests (2026-12-06 開過) |
| 2 存在性檢查認 NUnit、MSTest | 現有 `TEST_METHOD_RE` 只認 `[Fact]`/`[Theory]`/`[SkippableFact]`;NUnit `[Test]`/`[TestCase]`、MSTest `[TestMethod]`/`[DataTestMethod]` 專案綁的測試會判偽證據被擋 | 代裁 2026-12-06(編排者依使用者「無人值守，你代簽」授權,待使用者複核);讀碼:`scripts/lumos` 的 `TEST_METHOD_RE` |
| 2 正則形狀:預處理指令行、泛型、修飾順序、回傳型別限制 | C# 預處理指令必須獨占一行;NUnit 支援泛型測試方法;C# 修飾順序任意;MSTest 規定測試方法回傳 `void`/`Task`/`ValueTask` | https://learn.microsoft.com/dotnet/csharp/language-reference/preprocessor-directives ;https://docs.nunit.org/articles/nunit/writing-tests/attributes/testcase.html ;https://learn.microsoft.com/dotnet/core/testing/unit-testing-mstest-writing-tests (r1 收貨紀錄〈先查世界〉組三,2026-12-06);編排者重現 `#if` 與泛型兩例現行正則取不到 |
| 2 有界量詞、不用佔有式 | CPython `re` 沒有逾時,做法是改寫正則讓分支互斥;本 repo `KOTLIN_TEST_RE`、`JAVA_TEST_RE` 中段加長度上限;模組層正則不能用佔有式量詞與原子群組 | https://discuss.python.org/t/add-an-opt-in-timeout-parameter-to-re-to-mitigate-catastrophic-backtracking/107766 ;https://rules.sonarsource.com/python/type/Security%20Hotspot/RSPEC-5852 ;https://regular-expressions.info/catastrophic.html (r1 收貨紀錄〈先查世界〉組四);讀碼:`scripts/lumos` 的 `KOTLIN_TEST_RE`,`scripts/test_lumos.py` 的 `t_lumos_module_level_regex_loads_on_old_python` |
| 2 剝字串用 C# 專用的 `csharp+strings` | C# 的 `$@`、`@$` 兩種順序都合法,原始字串用三個以上引號、結尾引號數要相同;一般 C 式剝法兩例都收假漏真,選擇點那批的 `_cs_strip_spans` 兩例都對 | https://learn.microsoft.com/dotnet/csharp/language-reference/tokens/interpolated ;https://learn.microsoft.com/dotnet/csharp/language-reference/proposals/csharp-11.0/raw-string-literal (r1 收貨紀錄〈先查世界〉組二);讀碼 2026-12-06:`scripts/lumos` 的 `_strip_test_comments`、`_strip_c_comments`、`_cs_strip_spans`(選擇點那批 cdd0f361d 版) |
| 2 自設正則時剝法退回 `c-style`、自訂屬性出口 | MSTest 官方允許自訂屬性繼承 `TestMethodAttribute`,MSTest 專案有自訂屬性是常態;自設正則從字串取名時,剝字串後全取不到(編排者重現) | https://learn.microsoft.com/dotnet/core/testing/mstest-analyzers/mstest0057 ;https://learn.microsoft.com/dotnet/core/testing/unit-testing-mstest-writing-tests-attributes (r1 收貨紀錄〈先查世界〉組一);讀碼:`scripts/lumos` 的 `_apply_test_overrides` |
| 2 獨立成先落地的共用提交 | 比對與綁定測試兩份都依賴這份清單,沒獨立出來兩份就不能互不相依 | 讀卷證:`governance/review-reports/CSharp測試守衛/r2-fold-spec.md` 組七 RB3、I9(設計審 r2 回滾席、整合席) |
| 回退 情境②先退依賴者 | 有依賴的變更回退時先退依賴者、再退被依賴者;三個來源一致 | https://support.liquibase.com/hc/en-us/articles/43904501295643 ;https://javascript.plainenglish.io/the-hidden-danger-of-reverting-dependent-prs-a-git-horror-story-157c096c4e71 ;https://www.fitgap.com/stack-guides/designing-safe-rollback-paths-for-microservices-and-distributed-dependencies (r2 收貨紀錄〈先查世界〉組三,r2 設計審 RB2) |
| 3 不改 `slim/skills/lumos-project-notes/reference.md` | `slim/FROZEN.md` 首行寫明 2026-08-20 起凍結,另有 `t_slim_skill_reference_scan_assertions` 釘住它的行 | 讀 `slim/FROZEN.md`、`scripts/test_lumos.py`(2026-12-07;r3 設計審 I3,編排者重現) |
| 3 寫回 `Systems/test-profile-multiplatform` | 那篇自稱 `test_profile` 機制的權威說明,有 `csharp-xunit`=預設那一行;`Systems/bound-tests-gate` 沒有講 `TEST_METHOD_RE` 的行 | [[Systems/test-profile-multiplatform]]、[[Systems/bound-tests-gate]](讀圖譜 2026-12-06;r1 設計審 A2、I4、RB2,編排者 grep 重現) |

## 驗收條款

- [S1] [scope:1] [scope:2] 當綁的方法掛的是 NUnit 的 `[Test]`、`[TestCase]`、`[TestCaseSource]`(單獨出現也算)或 MSTest 的 `[TestMethod]`、`[DataTestMethod]`,或名字以 `Fact`、`Theory` 結尾的屬性(例 `[WindowsFact]`)(含 `Attribute` 尾、命名空間前綴與最前面的 `global::`、屬性引數含一層方括號、逗號合併時前面項目的小括號裡含一層小括號或方括號、同一對方括號裡用逗號合併的屬性、屬性之間夾整行預處理指令、方法名後帶泛型參數、存取修飾後的 `async` 與 `virtual`/`override` 這類修飾順序任意)時,存在性檢查 應 認得它,殘留索引(`_platform_name_files`)應 收進它所在的檔,不得 判懸空或偽證據。 [test:t_bound_tests_cs_test_method_re_frameworks]
- [S2] [scope:2] 當對 xunit、NUnit、MSTest 各一個多測試專案的真方案跑綁定測試閘時,綁存在的名字 應 不判懸空或偽證據,綁不存在的名字 應 判懸空(紅)。 [manual:三個框架各建一個含兩個測試專案的方案,各跑綁存在、綁不存在兩次,把 code-loop check 的輸出存進 Verification]
- [S3] [scope:2] 當專案自設 `test.method_regex` 從字串內容取名時,存在性檢查 應 照升級前取得到那個名字,不得 因剝字串而判偽證據;自設正則用有界量詞(`{0,N}`)寫成範例形狀、帶屬性鏈時,應 被採用,不得 被 `_safe_user_regex` 退回內建;推送閘擋下自訂屬性綁定的偽證據訊息 應 含 `test.method_regex` 這條出口提示。 [test:t_bound_tests_cs_custom_regex_keeps_strings]
- [S4] [scope:2] 當輸入是病態形狀時,`TEST_METHOD_RE` 在單一檔上的比對 應 用 `time.process_time()` 量 CPU 時間、每個尺寸跑三次取最小值,輸入放大 4 倍時耗時少於 8 倍,不得 隨輸入長度超線性成長;上限常數(屬性鏈、屬性本體、指令行,與前綴段數、名字長度、空白、內層方括號與字串個數)每個都 應 落在「下限 ≤ 值 ≤ 天花板」,由這支測試直接讀常數斷言;最壞輸入(預期值表那列)用 `tracemalloc` 量的峰值 應 不超過 64MB;`TEST_METHOD_RE` 的 pattern 也不得 含佔有式量詞或原子群組。 [test:t_bound_tests_cs_test_method_re_bounded]
- [S5] [scope:1] 當基本清單 `_CS_TEST_ATTR_NAMES` 或建構函式 `_cs_test_attr_pattern()` 改動時,存在性檢查與比對兩個讀者 應 接受同一組屬性名(含 `[TestAttribute]`、`[NUnit.Framework.Test]`、`[global::NUnit.Framework.Test]` 都認、`[Test.Slow]` 不認;帶額外屬性名時兩個讀者也判一致),不得 一邊改了另一邊沒跟上。(這份落地時先驗 `TEST_METHOD_RE` 恰好接受常數裡的名字加 `Fact`/`Theory` 結尾規則、不接受前綴相符的別名;比對那份落地時在同一支測試補它那邊,連同第 1 步從常數組出的 `git grep -E` 基底名樣式:斷言是「常數裡每個名字都被這個樣式比中」,不窄於常數,不逐字比全文。) [test:t_bound_tests_cs_attr_names_single_source]
- [S6] [scope:2] 當屬性只出現在註解裡、字串裡(含 `@$"…"`、`$@"…"` 與三個以上引號的原始字串),或是名字只是包含這些字的別的屬性(例 `[TestFixture]`、`[TestClass]`、`[TestMethodExtension]`)、官方名後接 `.` 的別的屬性(例 `[Test.Slow]`),或官方名只出現在非測試屬性的引數裡(例 `[Category(Test.Slow)]`)時,後面接的方法 應 不算測試方法(走 `discover_test_methods`),不得 讓綁定測試閘判成存在。多行 `$@"…"` 內插字串的洞裡含雙引號的寫法不在這條涵蓋內(已知限制,放過、由真跑補上,範圍 2)。 [test:t_bound_tests_cs_test_method_re_negatives]

## 預期值表

「設計」是設計者定的預期;代裁的寫法見〈用詞與出處〉。各列的方法名逐列不重複。

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 自造:`[Test] public void A()`、`[TestCase(1)] public void B()`、`[TestMethod] public void C()`、`[DataTestMethod] public void D()` | 四個名字都認得(存在) | 設計(代裁:十一甲) |
| S6 | 自造:`// [Test]` 註解後接 `public void E()`;字串常值 `var s = "[Test] public void E2()";`(整段屬性加方法簽章都在字串裡);`[TestFixture]`、`[TestClass]`、`[TestMethodExtension]` 後接 `public void F()` | 都不認(名字在程式碼出現,判偽證據;走 `discover_test_methods`,`comment_strip` 是 `csharp+strings`) | 設計(代裁:十一甲;收不到假測試的反例;r2 設計審 C3、RB3 改判偽證據) |
| S1 | 自造:`[TestCase(new[] {1,2})] public void G(int[] a)`;`[Test]` 後接 `[TestCase(new int[] {1})]` 再接 `public void H(int[] a)`;`[Test] public virtual void V()`;`[NUnit.Framework.TestAttribute] public void J()`;`[TestCaseSource(nameof(Cases))] public void K(int x)` | 都認得(存在) | 設計(代裁十一甲;設計審 r1 正確性、邊界、整合三席) |
| S1 | 自造:`[Test] // 說明` 換行接 `public void L()`,由 `_lens_fallback` 受影響測試那一格直接對原文跑 | 收不到(已知限制,`discover_test_methods` 那條路先剝註解所以認得) | 設計(已知限制,列在範圍 2) |
| S1 | 自造:`[WindowsFact] public void M()`;`[Category("Slow"), Test] public void N()`;`[Priority(1), TestMethod] public void P()` | 都認得(存在) | 設計(同一份基本清單;設計審 r2 正確性席) |
| S1 | 照 msal-dotnet ClientCredentialsTests.NetFwk.cs 的形狀自造:`[TestMethod]` 換行 `#if NET_CORE` 換行 `[Ignore]` 換行 `#endif` 換行 `public async Task Q()` | 認得 `Q` | 設計(r1 設計審 C2、B1;編排者重現現行正則取不到) |
| S1 | 自造:`[Test] public async Task GetStream<T>()` | 認得 `GetStream` | 設計(r1 設計審 C3、B1、I9;編排者重現現行正則取不到) |
| S1 | 自造:`[Test] public async override Task Ov1()`;`[Test] public override async Task Ov2()` | 兩個都認得 | 設計(r1 設計審 C4、B4) |
| S1 | 自造:`[Category("a"), TestCase(1, 2)] public void W(int x, int y)` | 認得 `W` | 設計(r1 設計審 C5) |
| S1 | 照 stryker-net `LinqMutatorTest.cs` 的形狀自造:`[TestMethod]` 後接 128 行 `[DataRow(…)]` 再接 `public void LC1(string a)` | 認得 `LC1`(後續屬性鏈下限 128) | 設計(r2 設計審 C1、B1、I1、R1;代決下限) |
| S1 | 自造:`[Theory]` 後接 128 行 `[InlineData(…)]` 再接 `public void LC2(int a)` | 認得 `LC2`(後續屬性鏈下限 128) | 設計(r2 設計審 C1、B1、I1、R1;代決下限) |
| S1 | 自造:單一 `[TestCase(…)]` 方括號之間共 1000 字元(含屬性名與小括號)再接 `public void LC3(string a)` | 認得 `LC3`(單一屬性本體下限 1000 字元,數方括號之間的全部字元) | 設計(r2 設計審 C1、B1、I1、R1;代決下限;r3 設計審 C3 寫明口徑) |
| S1 | 自造:`[TestMethod]` 後接 128 個 `[DataRow(…)]`,每個前後各包一行 `#if` 與 `#endif`,再接 `public void LC4(string a)` | 認得 `LC4`(鏈下限 128 個屬性,夾在屬性之間的指令行不占名額、任兩個屬性之間至多 2 行) | 設計(r3 設計審 R5) |
| S1 | 自造:`[global::NUnit.Framework.Test] public void G1()` | 認得 `G1` | 設計(r3 設計審 C5) |
| S1 | 自造:`[Values(new[]{1,2}), Test] public void V1()` | 認得 `V1`(前面項目的小括號裡含一層方括號) | 設計(r3 設計審 B3) |
| S1 | 自造:規格閘留痕裡一份已完成計劃綁 `[Test]` 的測試名(NUnit),走 `_spec_gate_push_one` | 改前判找不到、只記一句不擋;改後判存在、進真跑,紅了或證不出跑過就擋(發布說明要提) | 設計(r3 設計審 I1;編排者重現 `real`/`dangling` 分派) |
| S1 | 自造:CRLF 換行的 `[TestMethod]` 換行 `#if NET_CORE` 加 `&& X` 這類條件補到整行 400 字元 換行 `[Ignore]` 換行 `#endif` 換行 `public async Task CR1()`(每行以 `\r\n` 結尾) | 認得 `CR1`(指令行下限 400 字元) | 設計(r2 設計審 B5:指令行以 `\n` 為界,行尾可為 `\r\n`) |
| S6 | 自造:`[Category(Test.Slow)] public void X()` | 不認(名字在程式碼出現,判偽證據) | 設計(r1 設計審 C5:逗號合併的前面項目用括號配對跳過) |
| S6 | 自造:`[Test.Slow] public void X1()` | 不認(名字在程式碼出現,判偽證據) | 設計(r2 設計審 B4:官方名後只可接 `Attribute`、`(`、`]`、`,` 或空白,`\b` 會放過) |
| S6 | 自造:`var s = @$"` 換行 `[Test] public void Z(){}` 換行 `"; [Test] public void Y(){}` | 只得 `Y`(`c-style+strings` 會得 `Z`、漏 `Y`) | 設計(r1 設計審 B2;編排者重現) |
| S6 | 自造:四引號原始字串 `""""` 開頭,內含 `"""` 再接 `[Test] public void Z2(){}`,四引號收尾後接 `[Test] public void Y2(){}` | 只得字串外的 `Y2` | 設計(r1 設計審 B2;編排者重現) |
| S6 | 自造:`var s = $@"` 換行 `{(a ? "x" : "y")}`(洞裡含雙引號)換行 `[Test] public void Fake(){}` 換行 `";` 換行 `[Test] public void Real(){}` | 得 `Fake` 與 `Real`——字串裡的 `Fake` 也被收成存在(目前會收,已知限制;放過,由真跑補上,不宣稱涵蓋) | 設計(r3 設計審 B1;席位用選擇點那批 `_cs_strip_spans` 副本跑出,編排者沒重跑) |
| S1 | 自造:測試根下一支檔含 `[TestMethod] public void U()`,另一支檔只有 `var s = "[Test] public void U2()";`,走 `_platform_name_files` | `U` 對到第一支檔;`U2` 不進索引(拿掉 `csharp+strings` 或新正則,這列要紅) | 設計(r1 設計審 I5、I6) |
| S1 | 人工:NUnit 專案改動一支被測檔,base 樹測試檔有 `[Test] public void T1()` 與 `[Test] public void 加總()` 都提到它,看 `_lens_fallback` 受影響測試那一格 | 從「(0)」變成列出 `T1`;`加總` 不列、算進未列名的數;命中比例過高時出「識別度不足」那一行(已知行為)。`[manual:對一個 NUnit 小專案跑一次 code-loop 的鏡頭退路,把那一格輸出存進 Verification]` | 設計(r1 設計審 I6;已知行為,列在範圍 2) |
| S3 | 自造:專案自設 `test.method_regex` 為 `\[Fact\(DisplayName\s*=\s*"([^"]+)"\)\]`,測試檔 `[Fact(DisplayName = "計算總額")]` 換行 `public void T(){}` | 得 `計算總額`(拿掉自設正則時退回 `c-style` 那行,得空、這列要紅) | 設計(r1 設計審 C1、I1;編排者重現兩種剝法) |
| S3 | 自造:專案自設 `test.method_regex` 用範例寫法(帶屬性鏈、群組內全是有界量詞;範例見範圍 2),測試檔 `[MyTest]` 換行 `[Category("a")]` 換行 `public void MyCase()` | 自設正則被採用(沒被 `_safe_user_regex` 退回內建),得 `MyCase` | 設計(r3 設計審 R6) |
| S3 | 自造:推送閘 `_run_bound_tests` 遇到綁自訂屬性(`[STATestMethod]`)方法的偽證據 | 訊息含 `test.method_regex`(`attr_hint` 在兩處都印;只多印說明、仍擋) | 設計(r3 設計審 I2) |
| S4 | 自造:8000 行 `[TestCase(i, "x")]` 後接一個解析不了的方法 | 放大 4 倍耗時少於 8 倍(`process_time`、三次取最小值) | 設計(r1 設計審 R1、I2、B3;r2 設計審 R2 改倍率判法;r3 設計審 R1 改 4 倍對 8 倍) |
| S4 | 自造:20000 行 `[Test]` 後面沒有方法 | 放大 4 倍耗時少於 8 倍 | 設計(r1 設計審 R1、I2、B3;r2 設計審 R2 改倍率判法;r3 設計審 R1 改 4 倍對 8 倍) |
| S4 | 自造:20000 行 `[Fact(` 沒收尾 | 放大 4 倍耗時少於 8 倍 | 設計(r1 設計審 R1、I2、B3;r2 設計審 R2:4000 行在無上限版本也只要 0.05 秒,守不到,加大到 20000 行;r3 設計審 R1 改 4 倍對 8 倍) |
| S4 | 自造:單行密集,同一行 80000 個 `[TestCase(1)]`(約 1MB) | 放大 4 倍耗時少於 8 倍 | 設計(r2 設計審 R2、B2;r3 設計審 R1 改 4 倍對 8 倍) |
| S4 | 自造:長空白,2000 組 `[Test]` 各接 500 個空白 | 放大 4 倍耗時少於 8 倍 | 設計(r2 設計審 R2、B2;r3 設計審 R1 改 4 倍對 8 倍) |
| S4 | 照 npgsql NumericTypeTests.cs 的形狀自造:多個 `[TestCase(…)]` 後接 `public async Task Roundtrip<T>(T v)` | 認得 `Roundtrip`,且放大 4 倍耗時少於 8 倍 | 設計(r1 設計審 R1;r2 設計審 R2 改倍率判法;r3 設計審 R1 改 4 倍對 8 倍) |
| S4 | 讀上限常數(屬性鏈、屬性本體、指令行,與前綴段數、名字長度、空白、內層方括號與字串個數) | 每個都在下限與天花板之間(鏈 128–256 個屬性、本體 1000–2000 字元、指令行 400–800 字元;其餘由實作定的範圍) | 設計(r3 設計審 R2、C4;天花板=下限 2 倍,代決) |
| S4 | 記憶體:連續 16 支 `[TestCase(…)]`、每支本體 2000 字元且含 40 個字串,再接 `public void Mem1()` | `tracemalloc` 峰值 ≤ 64MB,`Mem1` 照認 | 設計(r3 設計審 R3;編排者重現:每 0.4MB 輸入約 47MB 的寫法會超過) |
| S4 | 讀 `TEST_METHOD_RE.pattern` 交給 `_re_has_new_syntax` | 回假(沒有佔有式量詞與原子群組) | 設計(r1 設計審 R2:組出來的 pattern 不在模組層字面掃描範圍) |
| S5 | 自造:`_CS_TEST_ATTR_NAMES` 每個名字各配一支方法 `Attr_<名字>`,另加 `[WindowsFact] public void Attr_WF()`;前綴相符的別名 `[TestCaseX]`、`[FactoryX]` 各接 `public void Alias1()`、`public void Alias2()`;`[TestAttribute] public void Attr_TA()`、`[NUnit.Framework.Test] public void Attr_NS()`、`[global::NUnit.Framework.Test] public void Attr_GL()`、`[Test.Slow] public void Alias3()` | 常數裡每個名字與 `Attr_WF`、`Attr_TA`、`Attr_NS`、`Attr_GL` 都認得;`Alias1`、`Alias2`、`Alias3` 不認;兩個讀者(這份落地時先驗存在性檢查,比對那份落地時補比對那半)判一致;帶一個額外屬性名時兩個讀者也判一致;比對那份落地後,`git grep -E` 基底名樣式比中常數裡每個名字(不窄於常數) | 設計(r1 設計審 A1、I3;r2 設計審 B3、C4、B4 補三種輸入;r3 設計審 C5、I4、I5) |
| S2 | xunit、NUnit、MSTest 各一個兩專案方案 | 綁存在的不判懸空或偽證據(NUnit、MSTest 靠 S1 認得);綁不存在的懸空(紅,不走到讀結果檔) | 設計(代裁:十一甲);懸空走 `_run_bound_tests` 的非 real 分支(設計審 r1 編排者讀碼) |

## 回退

- **保留:** `TEST_METHOD_RE` 的擴充是先落地的共用提交,保留(代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十八項):退掉會讓期間綁的 NUnit、MSTest 測試全部被擋(判偽證據);S1、S3–S6 與 `Systems/test-profile-multiplatform` 對應文字留著。[[Projects/CSharp測試比對_計劃]]、[[Projects/CSharp綁定測試讀結果檔_計劃]] 任一份整段退都不帶這份。
- **反方向(這份要退或改 `superseded` 之前):** 先確認 [[Projects/CSharp測試比對_計劃]](已作廢,現行是 [[Projects/CSharp測試比對第二版_計劃]],照它算)與 [[Projects/CSharp綁定測試讀結果檔_計劃]] 已退或尚未落地;已落地的,先把它們引用這份範圍 1(`_CS_TEST_ATTR_NAMES`)與 S1 的地方改指別處(或一起退),不得留下指向作廢清單的引用。
- **比對那份單獨退時(RB1,r3 設計審):** S5 那支測試 `t_bound_tests_cs_attr_names_single_source` 裡比對那半的斷言(比對那半的正則與 `git grep -E` 基底名樣式),由比對那份的回退一起拿掉,S5 回到只斷言存在性檢查這一邊;兄弟 [[Projects/CSharp測試比對_計劃]]〈回退〉第 5 項補了同一句。
- **這份自己的退法(要人裁定撤掉時才用;何時該撤的回頭條件見〈實務隱患〉最後那行 `REVISIT:2027-06-30`,r3 設計審 RB5),逐項:**
  1. `TEST_METHOD_RE` 分兩種情境改回:
     - ①只退這份(選擇點那批還在)→ 改回選擇點那批的版本;
     - ②選擇點那批也被撤回 → 改回主線舊版(方法名只認 ASCII 開頭)。退的順序照「先退依賴者」:先退兄弟兩份([[Projects/CSharp測試比對_計劃]]、[[Projects/CSharp綁定測試讀結果檔_計劃]] 已落地的)→ 再退這份 → 最後退選擇點那批(依據見〈依據來源〉回退那列)。情境②會讓非 ASCII 方法名與 NUnit、MSTest 的綁定全部被擋(名字在程式碼出現,判偽證據),這是刻意接受的代價:那批撤回就是不支援(r2 設計審 RB2)。
     兩種情境都要:`TEST_PROFILES["csharp-xunit"]` 的 `comment_strip` 與 `custom_regex_strip` 拿掉(回到預設 `c-style`)、`attr_hint` 改回只列 xunit 三個、`_strip_test_comments` 拿掉 `csharp+strings` 那支、`_apply_test_overrides` 拿掉換剝法那幾行;`_CS_TEST_ATTR_NAMES` 與 `_cs_test_attr_pattern()` 在比對那半沒用到時一起拿掉(用到時照上面反方向那條先處理);`TEST_METHOD_RE` 上方的註解、`_strip_test_comments` 的說明文字一起改回。
  2. 綁的測試 `t_bound_tests_cs_test_method_re_frameworks`、`t_bound_tests_cs_custom_regex_keeps_strings`、`t_bound_tests_cs_test_method_re_bounded`、`t_bound_tests_cs_attr_names_single_source`、`t_bound_tests_cs_test_method_re_negatives` 刪掉(改測試檔先 `lumos anchor approve`),或本計劃改 `superseded`,不留指向已刪測試的綁定。但書:`t_bound_tests_cs_attr_names_single_source` 在比對那半還從 `_CS_TEST_ATTR_NAMES` 組正則時留著(與第 1 步、RETIRE-IF 一致,r2 設計審 RB1);留著時它只剩存在性檢查那一邊的斷言(比對那半由比對那份的回退拿掉,見上一條)。`t_comment_strip_keeps_strings_all_c_style` ③ 的允許集合拿掉 `csharp+strings`。
  3. `Systems/test-profile-multiplatform` 講 `csharp-xunit` 的那一行與講剝法的兩段改回;這份新增的那行 `WHY:` 不刪,標 `[status:superseded]` 加 `[被取代:]`(專案作廢規矩,r2 設計審 RB5)。`skills/lumos-project-notes/reference.md` 講 doctor Check T 那句改回(`slim/` 那份本來就沒改,見範圍 3)。總綱 [[Projects/CSharp測試守衛_計劃]]〈要人裁〉第十一、十八項的狀態改回,寫成「已撤回」並附日期(r3 設計審 RB6);兄弟 [[Projects/CSharp綁定測試讀結果檔_計劃]] 的 S3 預期值表裡「NUnit、MSTest 的存在性檢查靠共用清單 S1 認得」那列也一起改回。回退時用 `lumos decision-add` 記翻案(寫法照 [[Projects/CSharp測試比對_計劃]]〈回退〉第 7 項)。
  4. 期間綁了 NUnit、MSTest 測試的消費專案會被擋(判偽證據):回退何時到消費專案看安裝方式——軟連結到來源 clone 的,來源 clone 更新就到;複製進專案的要重跑更新;對外發布線(release 分支、tag)目前沒有落地,見 [[Projects/全repo審視_計劃]] 第 7 項(〈實務隱患〉可退那條)。到的那一刻才被擋;回退那一版的發布說明寫明 NUnit、MSTest 綁定會判偽證據被擋,出口是專案自設 `test.method_regex`(既有出口),不替人改設定;另補一句規格閘留痕的行為(範圍 2 間接讀者):已完成計劃留痕裡綁 NUnit、MSTest 的測試,回退後又回到被判找不到、只記一句不擋(落地那一版的發布說明寫反方向:改後被判存在、會真跑,紅了或證不出跑過就擋)。(工具鏈看不到消費專案的帳,不點名個別專案。)
  5. 回退那次提交把這份的四條 REVISIT(範圍 2 的 `custom_regex_strip` 那條、〈落地順序〉第一行那條、〈實務隱患〉的 `_cs_strip_spans` 那條與 `2027-06-30` 那條)各加 `[closed:日期 理由]`(理由至少 4 個實字),寫法照 [[Projects/CSharp測試比對_計劃]]〈回退〉第 9 項。`_cs_strip_spans` 那條的 `when-status` 已寫成同時認 `done` 與 `superseded`(`when-status` 接受用 `|` 分開的多個值,寫法照 lumos-project-notes skill),所以這份改 `superseded` 時它也會被點名,不會因為永遠到不了 `done` 而沉默。(r3 設計審 RB3)
- **只退剝法時**(`comment_strip` 回 `c-style`,正則擴充保留):`custom_regex_strip` 一起拿掉(剝法已是 `c-style`,它沒有作用);反例測試 `t_bound_tests_cs_test_method_re_negatives` 刪掉或標過期(其中註解、別名、`[Category(Test.Slow)]` 那幾列不靠剝字串,要留就搬進正例那支當反向斷言);正例測試 `t_bound_tests_cs_test_method_re_frameworks` 保留,但預期值表 `_platform_name_files` 那列的「`U2` 不進索引」要改掉;`t_bound_tests_cs_custom_regex_keeps_strings` 照綠、保留。`t_comment_strip_keeps_strings_all_c_style` ③ 的允許集合拿掉 `csharp+strings`、`_strip_test_comments` 的說明文字改回兩種(改測試檔先 `lumos anchor approve`)。**文件與條款跟著改(r3 設計審 RB2):** S6 條款文字與預期值表改成「字串裡的屬性會被當成測試方法(已知限制)」並解綁刪掉的測試;`Systems/test-profile-multiplatform` 講 `csharp+strings`、`custom_regex_strip` 的文字改回;`skills/lumos-project-notes/reference.md`(主線那份;`slim/` 那份本來就沒改)照改;範圍 3 那行 `WHY:` 標 `[status:superseded]` 加 `[被取代:]`。〈實務隱患〉收假測試那條補的「只退剝法後回到這個狀態」就是這個結果。
- **選擇點那批被撤回時:** 這份疊在那批的正則與剝法之上(〈落地順序〉),要跟著退,照上面第 1 步情境②的順序(兄弟兩份 → 這份 → 那批)逐項。

## 原計劃條款對照

條款從 S1 重編,測試名不改。原計劃其他條款在 [[Projects/CSharp測試比對_計劃]] 與 [[Projects/CSharp綁定測試讀結果檔_計劃]]。

| 新 | ← 原 | 註 |
|---|---|---|
| S1 | S38 | 範圍標記從 10 改成 1 與 2(基本清單與 `TEST_METHOD_RE` 擴充兩項都靠它驗);r1 設計審拆成正例(S1,測試名不改)與反例(S6),正例另補預處理指令行、泛型、修飾順序、殘留索引 |
| S2 | S29 拆出的一半 | 原 S29 拆兩半:綁不存在判懸空(存在性)到這裡;綁存在判綠、篩選選不到判沒證據到 [[Projects/CSharp綁定測試讀結果檔_計劃]] S3;保留(`[manual:]` 真方案驗收) |
| S3 | — | r1 設計審新增(自設正則時剝法退回 `c-style`) |
| S4 | — | r1 設計審新增(病態輸入 1 秒內、pattern 不用佔有式);r2 設計審改成「1 秒內,或輸入加倍時耗時不超過 3 倍」;r3 設計審改成 CPU 時間、放大 4 倍耗時少於 8 倍,加上限常數範圍與記憶體兩項 |
| S5 | — | r1 設計審新增(基本清單單一來源);r2 設計審補建構函式 `_cs_test_attr_pattern()` 與三種輸入;r3 設計審補 `global::`、額外屬性名、`git grep` 樣式不窄於常數 |
| S6 | S38 的反例那半 | r1 設計審新增(從 S1 拆出,另補 `@$`、原始字串、`[Category(Test.Slow)]`) |

## 審計修正紀錄

拆分自總綱 [[Projects/CSharp測試守衛_計劃]](2026-12-06),之前的修正紀錄見總綱。

### r1 設計審(2026-12-06)

六席(正確性、邊界、整合、資源併發、回滾、架構對齊)共 29 條、major 11 條,全部折入;收貨與折入規格見卷證 `governance/review-reports/CSharp測試屬性共用清單/`。代決項(下面標「代決」的)是編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核。

- **組一 自設正則與剝字串、自訂屬性出口(C1、I1、C6、I8、RB5):** 範圍 2 加 `custom_regex_strip: "c-style"`,自設正則被採用時剝法退回升級前(代決:只放 C# 那列、不動 Java、不開 `test.comment_strip`);新條款 S3;〈實務隱患〉補自訂屬性與出口;`attr_hint` 釘死字串並點出 `test.method_regex`(代決);〈回退〉第 4 步改成發布說明寫明,不點名消費專案。
- **組二 C# 專用剝字串(B2):** `comment_strip` 改用新值 `csharp+strings`,走選擇點那批的 `_cs_strip_spans`(代決);〈現況〉補一列;PRIOR-ART 補不照抄 Java 的理由;預期值表補 `@$` 與四引號原始字串兩列反例。
- **組三 正則形狀(C2–C5、B1、B4、I9):** 範圍 2 補整行預處理指令、泛型參數、修飾順序任意(明列修飾)、逗號合併前面項目用括號配對跳過;已知限制補回傳型別與兩層方括號(代決:照 MSTest 規定不放寬);預期值表補五列。
- **組四 效能(R1、R2、I2、B3):** 範圍 2 加有界量詞與分支互斥、不用佔有式(代決:上限由實作量測定);〈實務隱患〉補效能;新條款 S4,預期值表補四列。另補一處:`TEST_METHOD_RE` 從常數組出後不再是字面 pattern,`t_lumos_module_level_regex_loads_on_old_python` 看不到它,改由 S4 那支測試自己斷言沒有佔有式寫法(預期值表一列)。
- **組五 共用清單單一來源(A1、I3):** 範圍 1 落成具名常數 `_CS_TEST_ATTR_NAMES`;新條款 S5;摘要與白話改成實際兩個讀者;兄弟 [[Projects/CSharp測試比對_計劃]] 範圍 1 那句改成照這個常數、`git grep -E` 只當預篩。
- **組六 落點與圖譜(A2、I4、RB2):** 範圍 3 改寫 `Systems/test-profile-multiplatform`(補一行、加一行 `WHY:`),不改 `Systems/bound-tests-gate`(代決:`lands_in` 由編排者改);〈回退〉第 3 步跟著改,不寫 `decision-add`。
- **組七 回退(RB1、RB3、RB4):** 〈回退〉加反方向一項、只退剝法一項;第 1 步分兩種情境;S1 拆成正例 S1 與反例 S6;〈原計劃條款對照〉補 S3–S6。
- **組八 同步清單與預期值表(I5、I6、R3):** 同步清單改寫 `_anchor_migration_hint`(平常不讀)、`_platform_name_files`(預期值表一列)、`_lens_fallback`(已知行為,預期值表一列 `[manual:]`);預期值表方法名逐列不重複(`virtual` 那列改名 `V`)。

### r2 設計審(2026-12-06)

六席(正確性、邊界、整合、資源併發、回滾、架構對齊)共 25 條、major 6 條;折 23 條,放行 2 條(A2 測試名前綴維持、B7 席位自標 clean),收貨與折入規格見卷證 `governance/review-reports/CSharp測試屬性共用清單/`。代決項(下面標「代決」的)是編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核。

- **組一 上限要有下限、效能改倍率判法(C1、B1、I1、R1、R2、B2):** 範圍 2 效能那點補下限(代決:後續屬性鏈至少 128 個、單一屬性本體至少 1000 字元、整行預處理指令行至少 400 字元;上限仍由實作量測定、不得低於下限);條款 S4 改成「1 秒內,或輸入加倍時耗時不超過 3 倍」(代決);預期值表補三列長鏈與長屬性正例,S4 各列改倍率判法,`[Fact(` 那列加大到 20000 行,另加單行密集、長空白兩列;〈實務隱患〉效能那條補大型資料表檔是線性;〈依據來源〉補兩列。
- **組二 規則進程式、三處都從同一個常數組出(B3、C4、A1、I3、B4):** 範圍 1 新增建構函式 `_cs_test_attr_pattern()`,三條規則從說明文字搬進程式,兩個讀者都呼叫它(代決);名字後的邊界從 `\b` 改成只可接 `Attribute`、`(`、`]`、`,` 或空白;S5 補 `[TestAttribute]`、`[NUnit.Framework.Test]`、`[Test.Slow]`,S6 補 `[Test.Slow]` 反例;摘要改成兩個讀者加比對那半的預篩樣式;兄弟 [[Projects/CSharp測試比對_計劃]] 範圍 1 那句與第 1 步 `git grep -E` 樣式那句改成從常數組出。
- **組三 回退(RB1、RB2、RB5):** 〈回退〉第 2 步刪 S5 那支測試加但書;情境②寫明「先退依賴者」的順序與刻意接受的代價;第 3 步 `WHY:` 行改標作廢不刪;〈實務隱患〉「已排除:不可逆」改寫成「可退,代價是回退要等下一版」;第 4 步發布說明對上;〈依據來源〉補回退順序一列。
- **組四 同步清單與文件(C2、I2、RB4、I4、C3、RB3):** 範圍 2 同步清單補 `t_comment_strip_keeps_strings_all_c_style` ③、`_strip_test_comments` 說明文字、`TEST_METHOD_RE` 上方註解;範圍 3 補兩份 `reference.md` 與 `Systems/test-profile-multiplatform` 講剝法的兩段;`attr_hint` 改寫成印在偽證據訊息,預期值表與 S6 名字在程式碼出現的列改判偽證據,同一件事的其他出處(〈為什麼〉、〈實務隱患〉、條款 S1–S3、S2 那列、〈回退〉、已知限制)一併改成偽證據或「懸空或偽證據」;〈現況〉補兩列;〈用詞與出處〉補懸空與偽證據。
- **組五 正則細節與已知限制(B5、B6、R3;架構對齊席 ⚠ 兩條):** 預處理指令行尾可為 `\r\n`,預期值表補 CRLF 一列;已知限制補六種寫法;〈實務隱患〉補 `_cs_strip_spans` 長 `$`/`@` 串的平方時間並寫成回頭條件;`custom_regex_strip` 寫明刻意不動 Java 並加回頭條件(代決);〈用詞與出處〉寫明 `csharp+strings` 與 `_CHOICE_LANGS` 的 `"csharp"` 刻意不合併。
- **放行:** A2 測試名前綴 `t_bound_tests_cs_*` 維持(代決:S1 的名字從總綱照搬,改名要三份計劃與對照表一起改);B7 不是缺陷。

### r3 設計審(2026-12-07)

六席(正確性、邊界、整合、資源併發、回滾、架構對齊)共 26 條、major 4 條,全部折入或附理由;這是上限的最後一輪。收貨與折入規格見卷證 `governance/review-reports/CSharp測試屬性共用清單/`。代決項(下面標「代決」的)是編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核。

- **組一 效能、上限、記憶體(R1、R2、R3、R4、R5、C3、C4):** 範圍 2 上限改寫成具名常數、各有下限與天花板(天花板=下限 2 倍:鏈 128–256 個屬性、本體 1000–2000 字元、指令行 400–800 字元;前綴段數、名字長度、空白、內層方括號與字串個數也各一個常數;代決);計數口徑統一數字元,指令行不占鏈名額、兩屬性間至多 2 行;本體與字串寫成展開式、依據是 `_strip_c_comments` 上方註解、不用佔有式;條款 S4 判法改成 `process_time`、三次取最小值、放大 4 倍耗時少於 8 倍,加上限常數範圍斷言與 `tracemalloc` 64MB 記憶體上限;預期值表 S4 各列改 4 倍對 8 倍、加「上限常數範圍」與「記憶體」兩列,S1 加 128 個 `[DataRow]` 包 `#if` 一列、LC3 寫明口徑;〈實務隱患〉效能那條改依天花板算量級;〈依據來源〉補四列。
- **組二 下游讀者與出口提示(I1、I2、R6):** 範圍 2 同步清單補四類間接讀者(規格閘留痕、`spec-trace`、`tests-exist`、派工鏡頭綁定測試徽章)與規格閘留痕的行為變化,預期值表加一列(綁 S1);〈回退〉第 4 步發布說明補這件事;推送閘 `_run_bound_tests` 的偽證據訊息也帶 `attr_hint`,〈實務隱患〉自訂屬性那條改成兩處都印,預期值表加一列(綁 S3);自設 `test.method_regex` 要用有界量詞才過 `_safe_user_regex`,範例寫法寫在範圍 2,S3 預期值表加「範例寫法被採用」一列。
- **組三 回退(RB1、RB2、RB3、RB4、RB5、RB6、B2):** 〈回退〉補反方向(比對那份單獨退時 S5 比對那半的斷言由它一起拿掉,兄弟〈回退〉第 5 項同步補);「只退剝法」補 S6 條款與預期值表、`Systems/test-profile-multiplatform`、主線 `reference.md`、`WHY:` 標作廢;加第 5 步把四條 REVISIT 各加 `[closed:]`,`_cs_strip_spans` 那條 `when-status` 認 `done|superseded`;刪「release 線只前滾」,改成依安裝方式、引全 repo 審視第 7 項(〈實務隱患〉與第 4 步);加 `REVISIT:2027-06-30` 查漏認,〈回退〉開頭指到它;第 3 步補總綱〈要人裁〉第十一、十八項狀態改回與兄弟 S3 預期值那列、`lumos decision-add` 記翻案;RETIRE-IF 的但書指到第 1 步與第 2 步兩處。
- **組四 文件與兄弟一致(I3、I4、I5、I6):** 範圍 3 不改凍結的 `slim/` 那份 `reference.md`、寫明理由,`WHY:` 行寫齊 `[出處:]`、`[因:]`;兄弟 [[Projects/CSharp測試比對_計劃]] 第 1 步 `git grep -E` 那句寫明是基底名的超集、S5 斷言「不窄於常數」;範圍 1 建構函式加選填的額外屬性名參數(同一套邊界、`Attribute` 尾、前綴規則;邊界用前瞻),S5 補「帶額外名字兩個讀者判一致」;總綱 [[Projects/CSharp測試守衛_計劃]]〈要人裁〉第十一、十八項講 NUnit、MSTest 現況或回退後的「懸空」改成「偽證據」。
- **組五 正則細節與已知限制(C1、C2、C5、B1、B3):** 範圍 2 下限依據改成語料口徑(非起點屬性後接最長 35–36 行;Sonarr 的 181 個 `[TestCase]` 每個都是起點);屬性名前綴認 `global::`,S1 補一列、S5 補輸入;已知限制補兩條各寫失敗方向(預處理指令行文字含 `/*` 或引號:被擋;多行 `$@"…"` 的洞裡含雙引號:放過、由真跑補上),S6 條款不宣稱涵蓋後者、預期值表 S6 加一列記已知限制;逗號合併前面項目的小括號改成「一層小括號或一層方括號」,S1 補一列。
- **編輯性:** 範圍 3 新增的 `WHY:` 行寫齊 `[出處:]`、`[因:]`(架構對齊席 ⚠)。
- **維持:** 架構對齊 ⚠ 兩條——Java 那列不動、只在 C# 列加 `custom_regex_strip`(維持第二輪代裁與回頭條件)。
- **收尾(代決):** 處置閘 r3 過,照閘收、不開額外一輪;r3 折入那幾處沒有經全新設計席審,改由實作後的代碼審全新席把關(那時量的是真碼),見 RETIRE-IF 下第一行回頭條件。方向維持同形狀(換掃描器要改 profile 介面,超出這份範圍),見第二行回頭條件。
