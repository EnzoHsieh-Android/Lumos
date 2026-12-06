severity: major

# CSharp選擇點回指_計劃 r1 審查報告(整合席,三個月後接手視角)

對照的程式碼在 `/Users/enzo/harness/lumos-csharp-l2`。下面凡寫「實測」的,都是我在臨時目錄用 ast-grep 0.51.2 與 dotnet 9 跑過的。臨時目錄已用字面路徑刪除。

## Finding 1
severity: major
blocking: 是。不改,實作者會讓 C# 的乾節點規則整批失效,log、斷言這類行照樣被挑成壞法,存活後全都要人放行。
引句:「選擇點列號前綴與乾節點列號前綴、掃描暫存檔的副檔名」
- spec 位置:範圍 1(語言表有「乾節點列號前綴」)、範圍 4(`CA-`)。
- 問題:spec 把 `CA-` 寫成參數,卻沒點名一個硬寫死的讀者。掃描輸出解析函式只用 `startswith("A-")` 認乾節點。`CA-3` 這種 id 不符合,會被歸進 choice 清單。下游 `rows.get(h["rule"])` 查不到列號就 `continue`,命中被靜默丟掉。
- 結果:C# 的乾節點規則完全不生效,`ILogger.Log*`、`nameof` 這類行會被挑成壞法。
- 守不住:S7、S8 只驗型錄、規則檔、樣本命中,沒有一條驗「掃描到進入乾節點覆蓋」這段。
- 佐證:
  - file: `scripts/lumos:82235`,`elif hit["rule"].startswith("A-")`
  - file: `scripts/lumos:82636`,`row = rows.get(h["rule"])`,查不到就 `continue`

## Finding 2
severity: major
blocking: 是。照字面選「節點種類加正則」寫法,會做出一套挑不出壞法的規則。
引句:「設定檔、選擇點規則、乾節點規則、語法錯誤規則、樣本;規則一律用」
- spec 位置:範圍 4「規則一律用『節點種類加正則』或『帶外框的樣式』寫法」;〈實測〉1 說兩種寫法「逐筆命中相同」。
- 問題:兩種寫法的命中位置相同,但只有「帶外框的樣式」會回傳 `$A`、`$B` 的 metaVariables。引擎靠它們才運作。
- 實測:對同一份 `a > b` 樣本,`kind: binary_expression` 加 `field: operator` 正則的規則,輸出 `metaVariables.single` 為空。`pattern: {context: "class X { void M() { var _ = $A > $B; } }", selector: binary_expression}` 的規則,輸出有 `A` 與 `B`。
- 引擎對 mv 的依賴:
  - 運算子錨點要 `"A" in mv and "B" in mv`,缺了就退回節點開頭,而且 `op=None`。多行的 `a\n > b` 會錨在左運算元那一行,不是運算子那一行。
  - 換運算子編輯、字串串接鏈、感染觀測的 operands 都直接讀 `mv["A"]`、`mv["B"]`。
  - 空值那類壞法換非空斷言(`$A!`)也要 `$A` 原文。
- 結果:「節點種類加正則」只適用於不需要運算元的列。spec 沒有寫這個限制,也沒有規定運算子、空值、字串鏈這幾類必須用帶外框的樣式。
- 佐證:
  - file: `scripts/lumos:82269`,`gs, ge = mv["A"][1], mv["B"][0]`
  - file: `scripts/lumos:82459`,`a = mv["A"][2]`
  - file: `scripts/lumos:82485`,`mv["A"][2]`、`mv["B"][2]`

## Finding 3
severity: major
blocking: 是。「逐語言判要不要求」只寫了判定,沒寫要求結果怎麼限縮掃描與擋下,實作者最直接的做法會錯擋。
引句:「專案宣告了那個語言的測試平台,而且改到的行裡有那個語言的正式碼,而且碰到的進行中計劃日期不早於那個語言的生效日」
- spec 位置:範圍 3(逐語言要求)、範圍 2(「只有在要求時才讀它的表」)、S4。
- 問題:`_choice_requirement` 只回一個 `(bool, 原因)`,`_choice_changed_cached` 的快取鍵是 `("changed", rng, at_sha)`,`_choice_compute` 的簽名也沒有語言集合。spec 沒寫「要求的語言集合」怎麼傳進 `_choice_compute`、`_choice_changed`(含快取鍵)、`_choice_push_verdict`。
- 壁:專案只宣告 `kotlin-junit`,同一次推送也改了子目錄的 `.cs` 腳本(C# 沒宣告,S4 要求「不要求」)。Kotlin 那邊要求成立,於是整圈要求為真。`_choice_compute` 會把 `.cs` 也掃了、判了。這些 C# 行會跟 Kotlin 的行一起被「缺紀錄」或「無規格」擋下。反過來,C# 被要求而 Kotlin 沒被要求時也是同一個洞。
- 要補的合約:要求結果是各語言一個布林,掃描與判定只留被要求的語言,快取鍵要含語言集合。
- 佐證:
  - file: `scripts/lumos:86620`,`_choice_requirement` 回單一布林
  - file: `scripts/lumos:82755`,`_choice_changed_cached`
  - file: `scripts/lumos:82766`,`_choice_compute` 簽名無語言參數
  - file: `scripts/lumos:86908`,`_choice_push_scan` 先判要求,再整批 compute

## Finding 4
severity: major
blocking: 是。2026-12-08 生效後,碰到 EF Core 的 ASP.NET 消費專案推送會被一堆沒有條款守的壞法擋下,spec 沒有任何出口。
引句:「刪掉呼叫陳述:大括號裡、不是區塊唯一一句的呼叫陳述」
- spec 位置:〈不做〉只講 `#if DEBUG`。範圍 4 的第一批含「刪掉呼叫陳述:大括號裡、不是唯一一句的呼叫」。
- 壁(步驟):
  1. 消費專案宣告 `csharp-xunit`,有進行中計劃,計劃日期不早於 2026-12-08。
  2. 跑 `dotnet ef migrations add X`,產出 `Migrations/<時間>_X.cs`、`.Designer.cs` 與 `*ModelSnapshot.cs`。
  3. `Up()`、`BuildTargetModel()` 裡有大量 `migrationBuilder.CreateTable(…);`、`b.Property<…>(…)` 之類的呼叫陳述。刪掉呼叫陳述這一列會把它們都挑成壞法。沒有條款綁測試,存活,推送前擋。
  4. `choice.skip_dirs` 沒法排除:它只收 `<模組>/src/<source set>` 形狀,`src/App/Migrations` 會被判不合法,回 None。實測 `_choice_skip_dir_ok("src/App/Migrations")` 是 None。
- 對照:本工具的 cochange 守衛預設排除就含 `**/Migrations/**`、`**/*.g.cs`、`**/*.Designer.cs`,表示 C# 生成碼的形狀已經知道,選擇點卻沒有對應的排除。
- 結果:只能逐行 `lint-waive`。回報上限是「有增行的檔數 × 7」,而且 Migration 檔本身就算進檔數。
- 佐證:
  - file: `scripts/lumos:81953`,`_choice_skip_dir_ok`
  - file: `scripts/lumos:68046`,`"**/Migrations/**", "**/*.g.cs", "**/*.Designer.cs"`
  - file: `scripts/lumos:87020`,回報上限的檔數計算,見 `_choice_push_files`

## Finding 5
severity: major
blocking: 是。壞法被「不相干的兄弟測試」殺掉時,工具會當成有需求守住,而 spec 把「編不過誤判成殺掉」當最壞方向,卻沒提這條路。
引句:「dotnet test App.Tests --filter FullyQualifiedName~{method} -- RunConfiguration.TreatNoTestsAsError=true」
- spec 位置:範圍 3、範圍 6、S6、S11(`--filter FullyQualifiedName~{method}`,子字串比對)。
- 問題:`csharp-xunit` 的 profile 沒有 `name_filter` 鍵。`_name_collision_reason` 一開頭就判「不是字串標題型」,回 None,所以撞名檢查對 C# 完全不接。`FullyQualifiedName~Total` 或 `~OrderTests.Total` 會同時選中 `Total_Negative`。
- 實測:
  - 同一個 xunit 專案有 `OrderTests.Total` 與 `OrderTests.Total_Negative`。`dotnet test --filter "FullyQualifiedName~OrderTests.Total"` 回 `Passed: 2, Total: 2`。
  - 用真實輸出形狀(`Failed OrderTests.Total_Negative [1 ms]`)餵 `_kill_attribute(out, "OrderTests.Total")`,回 `(True, …)`。歸因只做子字串比對,兄弟測試的紅被當成綁定測試的殺掉。
  - `_name_collision_reason("OrderTests.Total", csharp-xunit 的平台項, …)` 回 None。
- 結果:綁定測試其實沒守住這個壞法,卻記成 `killed`。這是假裝有需求守住。
- 另一個差異:別的子字串型平台有撞名檢查,C# 沒有。
- spec 要補的:C# 的名稱篩選形狀(精確比對 `FullyQualifiedName=`,或給 profile `name_filter` 並接上撞名檢查),或明講 C# 殺掉判定是弱證據。
- 佐證:
  - file: `scripts/lumos:6305`,`csharp-xunit` 的 profile 沒有 `name_filter`
  - file: `scripts/lumos:78366`,`if nf not in _TITLED_FILTERS: return None`
  - file: `scripts/lumos:29264`,`_kill_attribute`,`line.find(method)` 子字串
  - file: `scripts/lumos:38522`,預設 `run_cmd` 用 `~`

## Finding 6
severity: minor
blocking: 否。文件與測試清單精度,不改也不會做出壞系統,但會讓實作者撞上一批紅燈。
引句:「既有的選擇點測試(函式名以 `t_choice_` 開頭的)應 不改斷言全數通過」
- spec 位置:S1、S13、範圍 7。
- 問題:S1 只守函式名以 `t_choice_` 開頭的既有測試。第 0 層留下的測試把「宣告了 C# 平台時 `.cs` 被列為選擇點沒看的檔」當合約,會因 S13 而翻紅。spec 沒列出要改哪幾支。
- 這些測試的例子:`t_honest_choice_points_names_unseen_cs`(斷言「選擇點只看 Kotlin」與「1 支 .cs」)、`t_cs_gate_unseen_counts_project_decl`(斷言沒被看過那行含「選擇點」)。
- 另外:提示行寫死「選擇點只看 Kotlin」。宣告 Java 加 C# 的專案改到 `.java` 時,這句話變成錯的,spec 沒給新字樣。新字樣得保持「提醒」開頭,才穿得過 `_cl_ok_forward_re='提醒|…'`。
- 要補:列出要改斷言的既有測試,以及新字樣。
- 佐證:
  - file: `scripts/test_lumos.py:162975`
  - file: `scripts/test_lumos.py:164366`
  - file: `scripts/lumos:87866`
  - file: `scripts/hooks/pre-push:36`

## Finding 7
severity: minor
blocking: 否。⚠ 沒有找到一支確定會紅的既有測試,只確認測試總檔的預設只關 Kotlin 那個環境變數。
引句:「C# 的生效日是 2026-12-08,環境變數 `LUMOS_CHOICE_SINCE_CSHARP` 可覆寫」
- spec 位置:範圍 3 的生效日 `LUMOS_CHOICE_SINCE_CSHARP`,預設 2026-12-08。
- 問題:測試總檔用 `environ.setdefault("LUMOS_CHOICE_SINCE", "9999-12-31")` 讓推送前那一道停在生效前。spec 新增的 C# 變數沒提測試總檔也要給預設。2026-12-08 起,凡是宣告 C# 平台又改 `.cs` 正式碼的既有測試,行為會隨日曆翻轉。「沒碰到計劃」那條分支更直接:今天不早於生效日就回「要求」。
- 要補:測試總檔同樣預設 `LUMOS_CHOICE_SINCE_CSHARP=9999-12-31`。
- 佐證:file: `scripts/test_lumos.py:146462`

## Finding 8
severity: minor
blocking: 否。只影響顯示與判讀材料品質,不影響判定。
引句:「剝註解的做法、不算改到的行首樣式、測試檔的額外判法」
- spec 位置:範圍 1(只列了「剝註解的做法」),範圍 5。
- 問題:兩個沒被提到的 Kotlin 專屬讀者會拿到 Kotlin 的值。
  - 外層宣告 `decl`、存活判讀材料「包住那一行的程式」都走 `_kt_sit_material`,用 Kotlin 的宣告正規式(`fun|val|var|class|object|interface`)。C# 的方法簽章不符合,結果是 `decl` 為空,或落到 class 層而超過 120 行,退成前後各 20 行。
  - `decl` 還進放行事件與 `gov` 的「乾節點候選前 5」統計,C# 會集中成 `(沒有外層宣告)`。
  - 判讀材料的圍欄寫死 ` ```kotlin `,C# 檔照樣標 kotlin。
- 佐證:
  - file: `scripts/lumos:43597`,`_KT_SIT_DECL_RE`
  - file: `scripts/lumos:85163`,圍欄字面 `"kotlin"`
  - file: `scripts/lumos:85165`,同上

## Finding 9
severity: minor
blocking: 否。備查欄位與統計排序,不影響判定。
引句:「列號前綴 `CS-`(選擇點)、`CA-`(乾節點),跟 Kotlin 的 `C-`、`A-` 不重疊,治理帳依列號的統計不會混」
- spec 位置:範圍 4(「依列號的統計不會混」),`_choice_catalog_sha` 沒被提到。
- 問題:
  - 型錄雜湊 `_choice_catalog_sha()` 只讀 Kotlin 型錄。C# 壞法事件的 `catalog` 欄會記成 Kotlin 型錄的雜湊。這個欄位目前只寫不讀,但記錯了。
  - `gov --stats` 依列號段的排序鍵只認 `C-<數字>`。`CS-<n>` 會一律排到最後,而且是字典序(`CS-10` 排在 `CS-2` 前面)。
- 佐證:
  - file: `scripts/lumos:83018`
  - file: `scripts/lumos:83272`
  - file: `scripts/lumos:18830`

## Finding 10
severity: minor
blocking: 否。多跑與誤判「過期」的成本,不影響擋不擋。
引句:「檔的壞法 應 只跑 C# 平台那支測試」
- spec 位置:範圍 3(「守的測試只取同語言平台的」)。
- 問題:守的測試雜湊 `tests_sha` 是整個 `guard["tests"]`(兩個語言一起)的單一雜湊,spec 沒說要分語言。
  - Kotlin 測試檔內容變了,C# 存活行的 `tests_sha` 也跟著變,每次都要重跑。
  - 推送前的「另一組守的測試」提醒會誤報。
- 另一條:`_choice_test_blobs` 用 `_choice_is_test` 找測試檔所在檔。spec 在〈不做〉只承認它對「改到的行」的影響。找不到所在檔時雜湊尾端記 `?`,等於永遠當成變了。
- 實測:`src/App.Tests/Helpers/Fake.cs` 判成正式碼(False),`tests/App.Tests/Helpers/Fake.cs` 判成測試(True)。
- 佐證:
  - file: `scripts/lumos:83030`,`_choice_tests_sha`
  - file: `scripts/lumos:83398`
  - file: `scripts/lumos:83364`

## Finding 11
severity: minor
blocking: 否。文件同步清單的精度。
引句:「`skills/lumos-code-loop/SKILL.md` 與 `skills/lumos-project-notes/commands/06-代碼審與推送.md` 裡寫」
- spec 位置:範圍 8、frontmatter `lands_in`、〈為什麼〉。
- 問題:
  - 範圍 8 說「三處」,實際是四處。`skills/lumos-code-loop/SKILL.md` 有第 16、84 行,`skills/lumos-project-notes/commands/06-代碼審與推送.md` 有第 7、17 行。
  - `README.md` 的〈Kotlin:改到的每個寫法選擇,都要有需求守著(選擇點)〉標題、「目前只支援 Kotlin(Android)專案」那句、圖說都沒列入同步。`assets/readme-diagrams/generate.py` 與兩張 SVG 也沒列。
  - `lands_in` 漏了選擇點引擎的家 `Systems/規格閘`(它的 responsibility 明寫含「改動選擇點的語法樹掃描與每行挑壞法」、choice-layer、推送閘子原因)。誠實層的沒看的檔那段也沒列家。
  - 範圍與〈不做〉三處引用 `[[Projects/CSharp型錄與業務選擇點_計劃]]`,那篇不存在。REVISIT 的 `[when-status:Projects/CSharp型錄與業務選擇點_計劃=done]` 綁在不存在的節點上,不會觸發。總路線筆記裡也沒有這次拆分的紀錄。
- 佐證:
  - file: `README.md:304`
  - file: `skills/lumos-code-loop/SKILL.md:16`
  - file: `skills/lumos-code-loop/SKILL.md:84`
  - file: `skills/lumos-project-notes/commands/06-代碼審與推送.md:7`
  - file: `skills/lumos-project-notes/commands/06-代碼審與推送.md:17`

## 已讀、無 finding 的項目
- **〈用詞〉「宣告了 C# 測試平台」**:沿用 `_unseen_decl_cfg` 的判法。沒設定、打錯名時 `load_platforms` 退回 `csharp-xunit`,spec 已避開。
- **〈不做〉合併快篩、逐測試覆蓋、感染觀測的退回行為**:屬實。`_choice_merge_shape` 只認 Gradle,感染觀測資格要求合併與編譯都推得出。
- **C# 檔的 BOM**:實測不影響位移與語法錯誤規則。
- **CRLF**:既有的讀檔正規化加文字模式讀寫已處理(guard-kill 節點 PITFALL 有記)。
- **`dotnet test --blame-hang-timeout` 的掛住輸出**:實測 `_kill_attribute` 回 False,記成 `killed_unattributed`(弱證據),跟〈不做〉「跑不出結果」一致,無矛盾。
- **治理帳判定鍵**:(檔, 行指紋) 與語言無關,回退節成立。

## 圖譜鏡頭:牽連節點逐條判
- **`Systems/kotlin規則包`:有影響,要靠上面 finding 補。**
  - spec 對 `check.py` 的做法是「讀表函式加語言參數、Kotlin 預設值不變」,Kotlin 表與情境決策表的讀取合約本身不被破壞。S8 要求載入時不讀 C# 表,方向正確。
  - 風險點是 Finding 1(掃描解析寫死 `A-`)與 Finding 2(規則形式)。
  - 該節點 PITFALL「C-18 正面寫 `inside: statements` 會讓輸出爆量」同樣適用 C# 的「刪掉呼叫陳述」列。spec 沒提,實作時要用雙重否定寫法。
- **`Systems/guard-kill`:不影響宣稱的合約。**
  - rc 優先序、`--json` 純度、「弱證據不放行執行錯誤」都不被動到。spec 只在 `_KillHooks.note` 加一支依平台語言的編不過判法,Kotlin 路徑不變。
  - 同一節點的 PITFALL「兩個平台同名測試守同一壞法」(`t_choice_kill_same_name_two_platforms`)在雙語言下更容易觸發,而 Finding 5 的子字串問題會讓它更糟。

## 實務隱患逐類
- **併發**:無。spec 沒有新增共用可變狀態,跑壞法照舊依序在隔離工作樹裡跑。dotnet 的常駐建置伺服器不在程序群組裡,spec 已記為只留殘留程序。
- **效能**:⚠ 冷建置慢,spec 已承認並排在實機驗收量。我另外觀察到 Finding 4 的 Migrations 類生成碼會把待處置行數推高,單次 `choice-kill` 最多跑 30 個壞法、總時限 1800 秒,生成碼會擠掉真正的行。
- **資源釋放**:無新增。`dotnet build` 與 `dotnet test` 沿用既有的程序群組與逾時收尾。
- **回滾路徑**:spec 的回退節成立(拿掉 `csharp` 那一列或把生效日設遠)。補一條:Finding 7 的測試總檔預設值要在回滾時一起考慮。
- **守衛面(新舊版工具混用、既有 Kotlin 專案、既有治理帳)**:
  - 新舊工具混用:舊版會忽略 `.cs`,沒有新風險。舊版讀到帶 `CS-` 列號的新事件不會出錯,判定鍵是(檔, 行指紋)。
  - 既有 Kotlin 專案:行為不變,由 S1 守。但 Finding 3 的「語言集合」若漏做,混語言專案會受影響。
  - 既有治理帳:不用搬。Finding 9 的 `catalog` 欄會寫入 Kotlin 型錄的雜湊,只是備查欄位記錯。
  - 生效日 2026-12-08 一到,凡是宣告 `csharp-xunit` 又有進行中計劃的消費專案會被這一道擋。擋下的出口(放行)對生成碼不實用,見 Finding 4。

最嚴重 severity 是 major,blocking 共 5 條(Finding 1 到 5)。
