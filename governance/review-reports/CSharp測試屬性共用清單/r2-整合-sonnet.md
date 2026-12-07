severity: major

整合與證據鏡頭。我逐節讀完快照,對照主線 `lumos-csharp-l3` 與選擇點那批 `cdd0f361d` 的 `scripts/lumos` 與 `scripts/test_lumos.py`,並用 corpus-cs 六個倉庫查證。`scripts/lumos` 在 `cdd0f361d` 之後到 `csharp-l2b-design` 的 HEAD 沒有變動,只有測試檔變。

1. 屬性鏈改成有界量詞,卻沒訂「至少要認得多長」,真實專案的長鏈會被判懸空
severity: major
blocking: 是 — 不改,實作者只會依效能量一個上限,而這個上限可能比真實專案的屬性鏈短,讓正在用的測試判懸空。
引句:「上限數字由實作量測定、寫進 S4 的測試」
file: `scripts/lumos:6139-6141`(主線)。現行 `TEST_METHOD_RE` 的後續屬性鏈是 `(?:\s*\[[^\]]*\])*`,沒有上限。計劃〈現況〉也寫「數量沒有上限」。
file: corpus-cs 的 `Sonarr.git`,`src/NzbDrone.Core.Test/ParserTests/SingleEpisodeParserFixture.cs`。連續 87 行 `[TestCase(...)]` 疊在同一支方法上,屬性段約 7.7KB。
- 其他倉庫的連續屬性行數(我只算 `InlineData/TestCase/Fact/Theory/Test/TestMethod/Category` 等行):nodatime 63、stryker-net 36、msal-dotnet 27、npgsql 25、CommunityToolkit 24。
- 計劃只寫了「照 `KOTLIN_TEST_RE` 中段加長度上限的先例」。該先例是 600 字元。照抄這個量級,Sonarr 那種鏈會全部認不得。
- S4 的四列都只量秒數。其中 npgsql 那列只要求認得 `Roundtrip`,沒要求長鏈,所以上限設成 20 也能全綠。
- 計劃沒有任何一列要求「認得 ≥90 個疊在一起的屬性」。
- 失敗方向是綁定被擋(懸空)。受影響的有 NUnit/MSTest 新支援的資料驅動測試,也有現在能綁的 xunit `[Theory]` 加一長串 `[InlineData]`。
- 缺口:需要訂一個覆蓋下限(例如 ≥100 個屬性、≥10K 字元),並在預期值表補一列認得長鏈的正例。

2. 新增剝法值 `csharp+strings`,會讓既有的漂移守衛測試翻紅,同步清單沒列
severity: minor
blocking: 否 — 推送前的閘會抓到,但計劃把「改到的讀者與守衛」當完整清單,漏了這一支,而且改測試檔還要先簽名。
引句:「`TEST_PROFILES["csharp-xunit"]` 的 `comment_strip` 設新值 `csharp+strings`」
file: `scripts/test_lumos.py:113166-113167`(主線與選擇點批都有)。`t_comment_strip_keeps_strings_all_c_style` 的 ③ 斷言所有 profile 的 `comment_strip` 集合 `<= {"c-style","c-style+strings","none"}`。新值一加,這條就紅。
- 計劃的 S1–S6 與〈回退〉都沒提要改這條斷言,也沒提改 `test_lumos.py` 要先 `lumos anchor approve`(只在刪測試時提過)。
- 只跑五支新測試的 `-k` 子集看不到它,會拖到推送前的閘才紅。
- 另外 `_strip_test_comments` 的 docstring(`scripts/lumos:7286`)寫「剝法兩種」,也會過時。

3. 「共用清單只有兩個讀者」不成立:兄弟計劃的 `git grep` 樣式是手抄的第三份名單,S5 守不到
severity: minor
blocking: 否 — 現在名單寬度夠,但單一來源的宣稱沒有測試守,清單日後增減時會悄悄分岔。
引句:「比對那半第 1 步的 `git grep -E` 只當預篩,可以比清單寬、不得比清單窄」
file: `docs/lumos-toolchain-knowledge/Projects/CSharp測試比對_計劃.md:83`(主線)。第 1 步的 POSIX 樣式把 `(Fact|Theory|Test|TestCase|TestCaseSource|TestMethod|DataTestMethod)` 寫死在字串裡。`git grep` 不能引用 Python 常數。
- 本計劃摘要與範圍 1 說「實際讀它的有兩個」。S5 的測試只驗 `TEST_METHOD_RE`,比對那份落地時補它那半的 Python 正則。
- 「不得比清單窄」這條規則沒有測試守。
- 兩份計劃都把這個 `git grep` 叫「預篩」,但總綱設計審 r2 的代裁(總綱〈審計修正紀錄〉)已經把它改成只用來找繼承測試屬性的自訂屬性宣告檔。它抄的是「被繼承的基底名」,不是預篩有沒有測試屬性,語意不同。
- 缺口:S5 要涵蓋這份手抄樣式,或明寫它是第三個讀者並規定怎麼同步。

4. 文件同步只列了圖譜節點,漏了會說「只認 xunit」的現成文字
severity: minor
blocking: 否 — 不改,上線後說明文件與程式行為矛盾,但不影響程式正確性。
引句:「`Systems/bound-tests-gate` 不改:它沒有講 `TEST_METHOD_RE` 的行,負責範圍也不含正則怎麼認測試」
file: `skills/lumos-project-notes/reference.md:499` 與 `slim/skills/lumos-project-notes/reference.md:218`。兩處都寫 doctor Check T 把合約對到真實的 `[Fact]/[Theory]/[SkippableFact]` 方法。改後這句不完整。
file: `scripts/lumos:6135`。原碼註解「xUnit 屬性([Fact]/[Theory]/[SkippableFact]…)」也會過時。
file: `docs/lumos-toolchain-knowledge/Systems/test-profile-multiplatform.md:64`、`:76`。兩段寫的是剝法只有 c-style 與 c-style+strings 兩種,加第三種後同樣不完整。計劃範圍 3 只說補 `csharp-xunit`=預設那一行。
- 計劃對文件的搜尋只做到圖譜節點,沒搜 skills 與 slim 副本。

已讀無 finding 的節與項目:
- 摘要、白話、〈為什麼〉、PRIOR-ART、RETIRE-IF。
- 〈現況〉表六列。我逐項核對:`_strip_test_comments` 只認兩種剝法、`_apply_test_overrides` 只換 `method_re`、`_lens_fallback` 時限只在檔與檔之間查、`_LENS_IDENT_RE` 只認 ASCII、`_anchor_migration_hint` 沒有 `file_name_match` 就回空字串。
- 讀 `comment_strip` 加 `method_re` 的讀者,我在 `scripts/lumos` 列到的是五個,計劃都有涵蓋:`discover_test_methods`、`_platform_name_files`、`_lens_fallback`、`_anchor_migration_hint`、`_loose_declared_methods`(它只看 `.pattern` 是否以 `^` 開頭,新組出的 pattern 不會受影響)。`_raw_test_titles` 只走字串標題型,與 C# 無關。
- 〈落地順序〉:`api.yml` 在選擇點批有、主線沒有,REVISIT 條件成立。
- 範圍 3 的前提:兩個圖譜節點都以 `scripts/lumos` 為家,`Systems/bound-tests-gate` 確實沒有講 `TEST_METHOD_RE` 的行。
- 〈驗收條款〉、預期值表(方法名逐列不重複,我逐列核過)、範圍標記 1/2/3。
- 〈回退〉:RETIRE-IF 與〈回退〉第 1、2 步的 S5 保留條件互相一致。
- 〈依據來源〉。corpus 裡的 msal `RunOn` 繼承 `TestMethodAttribute`、msal 的 `ClientCredentialsTests.NetFwk.cs`、npgsql 的 `NumericTypeTests.cs` 都存在。
- 與兄弟兩份計劃的依賴順序一致。比對那份範圍 1 那一句與本計劃一致。綁定測試那份「透過存在性檢查用到」也與本計劃一致。
- 總綱〈要人裁〉第十一、十八項存在。我只在總綱找得到「十一」與「十八」兩項;「十一甲」是第十一項裡的選項甲,不是獨立編號。

圖譜鏡頭:
- `Systems/bound-tests-gate` 的 ★INVARIANT★ 是「懸空、偽證據、未證出跑過就擋」。**不影響。** 本計劃只放寬「認得哪些測試屬性」。懸空與偽證據的判法不變,且 S6 反例守著不會多收假測試。
- `Systems/test-profile-multiplatform`:**不影響其合約。** 但它的第 64、76 行文字會過時,已記在 finding 4。

風險類:
- 金流:無。只改正則與設定列。
- 對外送出:計劃本身無。但 NUnit/MSTest 的綁定從「懸空被擋」變成「走到 `dotnet test` 真跑」,真跑的指令是專案自設的,與 xunit 現況同形,不新增對外面。
- 不可逆:無。程式與圖譜文字,還原提交即回原樣。
- 守衛面:有。偽陽性(假測試收進來)有 S6 守。偽陰性(長鏈、兩層括號、含空白的泛型)失敗方向是懸空被擋。長鏈那條缺覆蓋下限,見 finding 1。
- 效能:`_cs_strip_spans` 的 `[$@]*"` 在連續上萬個 `$` 或 `@`(不在字串或註解內)時是二次方,3 萬個約 1.1 到 1.7 秒。真實 C# 原碼不會出現,不報。

最嚴重 severity:major,blocking 共 1 條(finding 1)。

(已照指示刪除我的臨時目錄 `/tmp/lumos-seat-work/CSharp測試屬性共用清單/整合-sonnet`。)
