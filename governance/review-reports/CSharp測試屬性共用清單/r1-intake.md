# r1 收貨紀錄(CSharp測試屬性共用清單)

preflight-4: ran

這份計劃從總綱 [[Projects/CSharp測試守衛_計劃]] 拆出(拆分裁定:編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核;規格見 `governance/review-reports/CSharp測試守衛/split-spec.md`)。總綱的迴圈 `CSharp測試守衛` 在 r2 處置閘 PASS 後,以 `lumos loop rewrite` 記血緣,由本迴圈接手。

## 開審前排乾與前掃(2026-12-06)

排乾:refcheck missing 0;prose-lint 0;pitfalls --check 有節(命中類 payment、external-send、prod-irreversible,計劃逐類寫了已排除)。spec-gate 範圍 3 沒有條款回指 → 補 `[noclause:只改圖譜文字…]`。

前掃(sonnet 一席,只讀只報;四類清單)命中 6 條,處置如下:

| # | 類 | 命中 | 處置 | 改前 → 改後 |
|---|---|---|---|---|
| 1 | ④語意 | 新正則若多一個擷取群組,`_test_name_of_match`(取第一個非空群組)會把屬性名當方法名;既有 `TEST_METHOD_RE.findall` 測試要求只有一個群組 | 修真檔 | 範圍 2「其餘結構照舊」→ 補「新增的括號一律用非擷取 `(?:…)`」與理由 |
| 2 | ②壞引用 | 「開工的回頭條件見總綱〈落地順序〉的 REVISIT」——總綱那行已 `[closed:]`,有效的在本篇 | 修真檔(三份都改) | 本篇改指本篇〈落地順序〉第一行;比對、綁定兩份改指本篇那行 |
| 3 | ②③ | 〈回退〉第 3 步與「保留」段假設這份有改 `Systems/bound-tests-gate`,範圍卻沒寫 | 修真檔 | 補範圍 3「文件與圖譜」:改那篇講 `TEST_METHOD_RE` 只認 xunit 的幾行;標 `[noclause:]` |
| 4 | ④語意(擦到核心) | `comment_strip` 改 `c-style+strings` 後,專案自設的 `test.method_regex` 掃的文字也被清掉字串內容(`load_test_profile` 只覆蓋 `method_re`,`comment_strip` 沒有覆蓋出口),「自設正則照舊優先」只對優先權成立 | **不改,升成指定題 O1 交席位判**(`comment_strip` 改法是第一輪設計審組二折入的決定,前掃不得自行改) | — |
| 5 | ④語意 | 同步清單漏列 `_anchor_migration_hint` 的錨點對照表與 `_platform_name_files`,兩者也讀 `comment_strip` 加 `method_re` | 修真檔 | 同步清單補這兩個讀者,寫明改後行為與由 S1 反例那列守 |
| 6 | ④語意 | 已知限制只寫「漏收」;`_lens_fallback` 讀原文,註解掉或寫在字串裡的屬性在那一格是「多收」 | 修真檔 | 範圍 2 已知限制與〈實務隱患〉補反方向一句,寫明這份不處理 |
| 附 | ④語意 | S1 反例「字串 `"[TestMethod]"` 後接方法」在現行 `c-style` 下本來就收不到,測不出 `comment_strip` 改動有沒有生效 | 修真檔 | 預期值列改成 `var s = "[Test] public void E2()";`(整段在字串裡) |

前掃的程式依據(選擇點那批 `cdd0f361d`):`_test_name_of_match`、`load_test_profile`、`_apply_test_overrides`、`_strip_test_comments`、`_lens_fallback`、`_platform_name_files`;前掃逐項驗過的現況宣稱(現況表三列、懸空走非 real 分支、`_lens_fallback` 讀原文、自設 `test.method_regex`、行尾註解收不到)都對。

指定題(交席位判,前掃不處理):
- O1:即上表第 4 條。

## 席位收貨(六席全部交回後一次寫入)

審材:`r1-snapshot.md`(sha256 d1565996043c4c113d0727aa05e42cd0aff491e1c268ea29f0a9d8a1a4a74378,144 行)。

席位與報告(全部 sonnet;外家未派,結論是「只有同一家模型審過」):正確性 6 條(major 3)、邊界 4 條(major 2)、整合 9 條(major 3)、資源併發 3 條(major 1)、回滾 5 條(major 1)、架構對齊 2 條(F1–F2;major 1,另 ⚠ 1 條交編排者)。共 29 條,major 11。

圖譜鏡頭:派工前一刻暖鏡頭,逐席依序派;六席逐字稿都有「lumos 自動附加」段(各 2 處)。

收貨四道:
- report-normalize:六份已是正規化格式,不用改。
- quote-check:五份全數錨定。回滾席 5 句有 1 句(#4,第 4 條)錨不到:它把快照第 73 行「**那批被撤回時:** 這份要跟著退(〈回退〉)」與第 131 行的〈落地順序〉拼在一起。該條講的事(〈回退〉第 1 步改回「選擇點那批的版本」,那批撤回時目標不存在)由快照第 127、131 行機械重現成立,整合席 I7 也獨立報了、引句錨定;採信。
- refcheck:五份 missing 0;回滾席 missing 1 是 `configs/ast-grep/csharp-choice/rules-choice/api.yml`(只在選擇點那批,主線沒有),該處席位寫的是「無 finding」,不影響。
- seat-check:派工單沒列材料清單,六份都是 vacuous 豁免(只觀測)。

編號:C=正確性,B=邊界,I=整合,R=資源併發,RB=回滾,A=架構對齊(A1–A2 對應報告 F1–F2);數字是該席報告裡的序號。指定題 O1 由 C1、I1 兩席獨立判成立。

### 編排者重現(佐證通道)

重現腳本在 scratchpad,載入選擇點那批 `cdd0f361d` 的 `scripts/lumos` 副本,呼叫 `_strip_test_comments`、`_strip_c_comments`、`TEST_METHOD_RE` 原物件。

| id | 席位宣稱 | 重現 | 結果 |
|---|---|---|---|
| C1、I1(O1) | 自設正則從字串取名,`c-style+strings` 後全取不到 | 自設 `\[Fact\(DisplayName\s*=\s*"([^"]+)"\)\]` 對 `[Fact(DisplayName = "計算總額")]⏎public void T(){}`,兩種剝法各跑 | HIT:`c-style` 得 `['計算總額']`;`c-style+strings` 得 `[]` |
| C2、B1 | 屬性之間夾 `#if` 整行,屬性鏈斷 | `[Fact]⏎[Trait(..)]⏎#if X⏎[Trait(..)]⏎#endif⏎public async Task IfT(){}`,現行 `TEST_METHOD_RE` | HIT:`[]`(現行 xunit 已如此,這份擴到 NUnit、MSTest 後放大) |
| C3、B1、I9 | 方法名後接泛型參數收不到 | `[Fact]⏎public async Task GetStream<T>(){}` | HIT:`[]` |
| B2 | 一般 C 式剝法認不得 `@$"…"` 與四引號原始字串 | `var s = @$"⏎[Fact] public void Z(){}⏎"; [Fact] public void A(){}`;四引號版同形 | HIT:`c-style+strings` 兩例都得 `['Z']`(收假、漏真);`_strip_c_comments(blank_strings=True, csharp=True)` 兩例都得 `['A']` |
| R2 | 模組層正則不能用佔有式量詞 | 讀 `scripts/test_lumos.py` 的 `t_lumos_module_level_regex_loads_on_old_python` | HIT:模組層 `re.compile` 含 `*+`、`(?>…)` 即紅;`TEST_PROFILES` 在載入時直接引用 `TEST_METHOD_RE` |
| I5 | `_anchor_migration_hint` 對 C# 不讀 | 讀 l2b 同名函式 | HIT:`prof.get("file_name_match")` 為空就回 `""`;`csharp-xunit` 那列沒有這個鍵(專案自設 `file_name_match` 時才會讀) |
| A2、I4、RB2 | `Systems/bound-tests-gate` 沒有講 `TEST_METHOD_RE` 的行 | `grep -c "TEST_METHOD_RE\|只認 xunit"` 該篇 | HIT:0;`Systems/test-profile-multiplatform` 有 `csharp-xunit=預設(.cs/[Fact]/…)` 一行 |
| RB1 | 兄弟兩份引用這份的範圍 1 與 S1 | grep 兩份兄弟計劃 | HIT:比對那份範圍 1 照這份範圍 1;綁定讀結果檔那份 S3 預期列靠這份認 NUnit、MSTest |

其餘條目(C4–C6、B3、B4、I2、I3、I6–I8、R1、R3、RB3–RB5、A1)是讀計劃本文、或讀席位附的 file:line 就能確認的缺漏或效能實測;編排者逐條讀過,全部成立。R1、B3、I2 的耗時數字是席位在臨時目錄用自擬正則量的,編排者沒重跑;結論(spec 沒給上限、自然寫法會慢到秒級)不依賴精確數字。

### 判讀

- 觀察與判準分開:
  - O1(C1、I1)觀察成立。判準「自設正則時退回 `c-style`」採用,但不照 C1 寫成「任何 profile 採用自設正則就退」——I1 指出 Java 現在採用自設正則時照舊剝字串,改它會動到 Java。做法改成 C# 那列多一個欄位,只在那列生效。
  - I3 說「綁定讀結果檔那份根本不讀清單」不精確:它的 S3 靠這份的存在性檢查認 NUnit、MSTest。讀者實際是兩個(比對那半的 Python 正則、存在性檢查的 `TEST_METHOD_RE`),兩個讀者各寫一份正是 A1 的問題,結論不變。
  - I2 建議用佔有式量詞;R2 與 `t_lumos_module_level_regex_loads_on_old_python` 說模組層不能用。採 R1 的有界量詞(同 `KOTLIN_TEST_RE` 先例),不採佔有式。
  - C4/B4 的回傳型別(元組、含空白的泛型):MSTest 官方規定測試方法回傳 `void`、`Task`、`ValueTask`,寫成已知限制,不放寬。兩層以上方括號同樣寫成已知限制(失敗方向是懸空被擋,不會放過假測試)。
- 架構對齊 ⚠(`attr_hint` 字串格式,鄰居兩種並存):這份釘死字串,用斜線列官方名再加一句括號說明結尾規則與自訂屬性出口(懸空訊息會印它,順便解 I8 的出口提示)。
- 重複報的同一件:C1=I1(O1);C2=B1 前半(`#if`);C3=B1 後半=I9(泛型);R1=I2=B3(效能);A1=I3(共用清單);A2=I4=RB2(落點);RB4=I7(撤回時回退目標);R3=I6(預期值表重名);C4=B4(修飾順序);C6=I8(自訂屬性出口)。

### 先查世界

第一輪,沒有連兩輪的組,不寫方向行。

- 組一(自設正則與剝字串、自訂屬性出口;C1、I1、C6、I8、RB5):PRIOR-ART: MSTest 官方允許自訂屬性繼承 `TestMethodAttribute`(MSTEST0057 規則要求轉傳呼叫端資訊),所以 MSTest 專案有自訂屬性是常態,存在性檢查不認就必須有出口(https://learn.microsoft.com/dotnet/core/testing/mstest-analyzers/mstest0057 、https://learn.microsoft.com/dotnet/core/testing/unit-testing-mstest-writing-tests-attributes)。採用:出口是自設 `test.method_regex`,它的剝法退回升級前,懸空訊息點出這個出口。
- 組二(C# 專用剝字串;B2):PRIOR-ART: C# `$@`、`@$` 兩種順序都合法,原始字串用三個以上引號、結尾引號數要相同(https://learn.microsoft.com/dotnet/csharp/language-reference/tokens/interpolated 、https://learn.microsoft.com/dotnet/csharp/language-reference/proposals/csharp-11.0/raw-string-literal)。採用:用同一批已照這份語法寫的 `_cs_strip_spans`(經 `_strip_c_comments(csharp=True)`),不另寫。
- 組三(正則形狀:`#if`、泛型、修飾順序、逗號合併、回傳型別;C2–C5、B1、B4、I9):PRIOR-ART: NUnit 官方支援泛型測試方法、型別參數由測試值推得(https://docs.nunit.org/articles/nunit/writing-tests/attributes/testcase.html);MSTest 規定測試方法回傳 `void`/`Task`/`ValueTask`(https://learn.microsoft.com/dotnet/core/testing/unit-testing-mstest-writing-tests);C# 預處理指令必須獨占一行(https://learn.microsoft.com/dotnet/csharp/language-reference/preprocessor-directives),所以「屬性之間允許整行 `#` 開頭」是精確的形狀。採用:泛型與整行預處理指令放寬;回傳型別照 MSTest 規定不放寬,寫已知限制。
- 組四(效能;R1、R2、I2、B3):PRIOR-ART: CPython 的 `re` 沒有逾時(2026 年 6 月仍在提案),官方與 SonarSource RSPEC-5852 的做法是改寫正則、讓分支互斥(https://discuss.python.org/t/add-an-opt-in-timeout-parameter-to-re-to-mitigate-catastrophic-backtracking/107766 、https://rules.sonarsource.com/python/type/Security%20Hotspot/RSPEC-5852 、https://regular-expressions.info/catastrophic.html)。採用:有界量詞加分支互斥(本 repo `KOTLIN_TEST_RE` 同一做法);佔有式量詞排除(模組層載入限制)。
- 組五(共用清單單一來源;A1、I3):本 repo 既有做法 `_INV_TAG_KEYS` 被兩個讀者共用、註解寫「不各抄一份」。採用:具名常數加一致性測試。沒有對外查,這是 repo 內慣例對齊。
- 組六(落點與圖譜;A2、I4、RB2):repo 內慣例(`Systems/test-profile-multiplatform` 自稱 `test_profile` 機制權威說明、逐棧記 KEY)。沒有對外查。
- 組七(回退;RB1、RB3、RB4、RB5):repo 內做法(兄弟計劃已寫「別人退不帶我」,補反方向)。沒有對外查。
- 組八(同步清單與預期值表;I5、I6、R3):repo 內查證,沒有對外查。

### 處置

29 條全部折入(major 11 條一律折;minor 18 條也全折,沒有放行)。折入規格見 `r1-fold-spec.md`。

### 代決(工具內部取捨,編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核)

1. O1:C# 那列加欄位,自設 `method_regex` 時剝法退回 `c-style`;不開 `test.comment_strip` 覆蓋出口(多一個設定面),不動 Java。
2. C# 那列的 `comment_strip` 用新值走 C# 專用剝法,不用 Java 的 `c-style+strings`。
3. 正則用有界量詞,上限數字照 `KOTLIN_TEST_RE` 先例由實作量測定、寫進預期值表的耗時上限。
4. `lands_in` 改成 `Systems/test-profile-multiplatform`,拿掉 `Systems/bound-tests-gate`(開頭欄位由編排者用 `lumos remove`/`append` 改)。
5. `attr_hint` 釘死字串(見折入規格)。
6. 回傳型別、兩層以上方括號寫成已知限制,不放寬。

### 折入後核對(改稿代理交回後)

- 八組都折進計劃;兄弟 `CSharp測試比對_計劃` 只改範圍 1 講基本清單那一句。spec-gate rc0(條款 6:S1、S3–S6 綁測試、尚未寫故懸空只提醒;S2 靠人;預期值表 22 列);兩份 lint 0;refcheck missing 0。
- 改稿代理照程式改寫、編排者核對後採用的四處:
  1. 規格組四說「模組層正則測試會擋佔有式量詞」——`t_lumos_module_level_regex_loads_on_old_python` 只掃字面 `re.compile`,而組五要 `TEST_METHOD_RE` 由 `_CS_TEST_ATTR_NAMES` 組出、不再是字面,那支測試看不到。改成 S4 那支測試另用 `_re_has_new_syntax` 檢查 `TEST_METHOD_RE.pattern`,預期值表加一列。
  2. 組二例子的真測試 `A` 與第一列撞名,改名 `Y`/`Y2`(組八「名字逐列不重複」)。
  3. 語料檔名(msal-dotnet、npgsql)不在本 repo,寫成純文字「照…的形狀自造」,不加反引號(避免 refcheck 當缺檔)。
  4. 只退剝法時的連帶影響多寫了:S3 測試保留、`_platform_name_files` 那列跟著改、反例裡不靠剝字串的列可搬進正例。
