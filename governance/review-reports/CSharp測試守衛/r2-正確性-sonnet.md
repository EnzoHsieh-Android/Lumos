severity: major

審的是 r2 凍結快照,先讀 r2-delta.patch 再逐節讀全文。凡 spec 對主線或選擇點批程式的假設,我都用 Read/grep 查過。每條 finding 的 file 佐證用 `路徑:行號` 標出。l2b 的行號是 `git show cdd0f361d:scripts/lumos` 的行號。

**已核對、對得上的項目**
- 交叉引用:S1 到 S47 俱全;〈要人裁〉十二到十八存在;範圍 12、〈落地順序〉、〈回退〉存在。
- 主線的函式與常數:`_TG_SRC_EXTS`、`_tg_kinds`、`_tg_analyze`、`_unseen_files`、`_cl_say_lint_guard_notes`、`_RAN_EVIDENCE`、`_SKELETON_RUN_CMD`、`TEST_METHOD_RE`、`_UNSEEN_BUDGET`、`_TG_LIMITS` 都存在。
- 掛鉤與測試:`_cl_ok_forward_re` 是 `scripts/hooks/pre-push:36` 的 shell 變數,spec 寫「從掛鉤檔讀」沒錯。兩支既有釘住測試 `t_honest_tg_rb_entry_reads_src_exts`、`t_honest_test_guard_names_unseen_cs` 都在。
- 只在選擇點批才有的項目:`_choice_trx_read`、`_choice_cs_bound_hit`、`_test_ref_method`、`_CHOICE_LANGS`、`_CHOICE_SG_RSS_MAX`。
- 數量:分級表十一列 = 四擋 + 七提醒,對得上。

---

1. 掃描器「共用不另寫」漏列最難改的兩個函式,照字面做會在第一支檔就丟「表壞」
severity: major
blocking: 是 — 照 spec 只抽 `_choice_scan_batch` 與 `_choice_scan_each`,比對用的規則 id 會被解析函式當成錯誤丟掉,實作者得自己發明一套。
引句:「`_choice_scan_batch`、`_choice_scan_each` 抽成以語言與規則設定為參數的版本」
- 走到的地方:範圍 2 的掃描器共用條。
- `_choice_scan_parse` 把命中寫死分成 choice、arid、error 三類,依語言表的 `row_prefix`、`arid_prefix` 與 `_CHOICE_SYNTAX_RULE="syntax-error"` 歸類。任何不以這些前綴開頭的規則 id(比對包要用的 m、mn、mb、c、a、sk 之類)一律 `raise _ChoiceTableBroken`(表壞)。
- `_choice_scan_one` 回傳的結構也是同一個三分形狀。
- `_choice_pack_cfg(lang)` 以語言找規則包,只會回 `csharp-choice`。
- spec 要靠 `cs_parse_error`(回傳碼不是 0 或 1)與 `cs_scan_timeout`(逾時、輸出超限、記憶體超限)分流。但 `_choice_scan_each` 只回自由字串 `bad[rel]`(「ast-grep 掃描超過 N 秒」、「ast-grep 掃描回 rc」、「ast-grep 輸出超過讀取上限」),沒有結構化原因。
- 〈落地順序〉依賴項清單也沒列 `_choice_scan_parse`、`_choice_scan_one`、`_choice_pack_cfg`。
- file: `l2b:scripts/lumos:83213`(`_choice_scan_parse`)、`:83196`(`_choice_scan_one`)、`:84380`(`_choice_pack_cfg`)、`:82670`(`_CHOICE_SYNTAX_RULE`)

2. 掃描時限沒有替後處理留餘裕,S24 的「不記成沒跑完、在時限內結束」做不到
severity: major
blocking: 是 — 逐檔掃描可以吃滿到截止時間,之後 `_tg_analyze` 一走到截止就丟 `TimeoutError`,整個比對變成「沒跑完」。block 模式下推送被擋,跟 spec 宣稱的「只報不擋」相反。
引句:「整批最多占比對剩下時間的一半(同 `_CHOICE_BATCH_SHARE`),剩下給逐檔」
- 走到的地方:範圍 2 的時限條,對照 S24 與範圍 8。
- 只限制了整批占一半,逐檔拿到「剩下全部」,沒有替「掃完之後」的工作預留時間。這些後處理包括:算 `git diff -U0` 判改到本體、提醒判讀、整檔刪除的甲乙規則、`_tg_test_rules`、`_tg_redbase_cands`。
- 主線 `_tg_analyze` 的逐檔迴圈每圈開頭檢查 `_git_timeout(deadline) <= 0`,過了就 `raise TimeoutError`。`_lint_new_guard` 接到後設 `g["error"]="超過截止時間"`,記成沒跑完。
- 20 支 C# 測試檔、時限只夠掃前幾支的情境,掃描階段用盡截止時間,後面的步驟一律 TimeoutError,剩下的檔不會變成 `cs_scan_timeout`。
- file: `scripts/lumos:58428`、`scripts/lumos:47830`

3. `tq/not-run` 的適用條件沒定義:「這次才出現」只寫在 `#if` 那一條,其餘四條沒寫
severity: major
blocking: 是 — 不改,實作者會讓每次改到的檔把舊有的不執行問題重報一遍,或自行決定新舊;依據的 20/20 真只在 MSTest 量過,三框架全適用沒量。
引句:「擋的理由五種:MSTest 的類別沒有 `[TestClass]`;測試方法不是 `public`;`async void`;類別不是 `public`」
- 走到的地方:範圍 5、S12、S10。
- Kotlin 對應規則是 `_TG_SINGLE_VERSION_RULES`,只判新寫或本體改過的,既有的只列這次才出現的(`_TG_LIMITS` 也這樣寫)。C# 的 `tq/no-assertion` 明寫了這條規則,範圍 5 的前四個理由沒有。
- S12 的文字是「測試方法是 async void、不是 public」,沒有限定這次。照字面,既有的 `internal` MSTest 類別只要同檔有人動一行就每次擋。
- 原型量測的 25 筆全是 MSTest。測試方法不是 public 與 `async void` 只在 `b["mstest"]` 才判,見 `cs_tg_v3b.py.txt:167`。
- spec 把這兩條套到 xunit 與 NUnit,沒量過。原型的 `public` 還排除 `static`(`"static" not in mods`),spec 沒講。NUnit 與 xunit 的 `public static` 測試是合法的,照原型的 public 定義會被當成沒執行。
- 新測試一出生就在 `#if DEBUG` 裡:原型只對既有測試判 `b["ifdef"] and not a["ifdef"]`(`cs_tg_v3b.py.txt:202`),spec 沒說新測試算不算「這次才被包住」。
- 巢狀 `#if`(外層只有目標框架符號、內層 `#if DEBUG`)的條件怎麼合併,只定義了 `#elif`、`#else` 的否定鏈,巢狀沒定義。
- file: `scripts/lumos:58580`(`_TG_SINGLE_VERSION_RULES`)、`scripts/lumos:59271`(`_TG_LIMITS` 的 private/static 說明)

4. 類別層級的 `[Ignore]`、`[Explicit]` 與屬性引數範圍,spec 比「照丙版」窄,最自然的繞法漏掉
severity: major
blocking: 是 — 擋三類之一的無條件跳過,對「整個測試類別一次加 `[Ignore]`」不報,對資料列層級的 `Skip=` 也不報。
引句:「無條件屬性:`[Ignore]`、`[Explicit]`,以及測試屬性帶 `Skip=`、`Ignore=`、`IgnoreReason=`、`IgnoreMessage=` 引數。」
- 走到的地方:範圍 4、S6。spec 宣稱判法照第三版丙原型。
- 原型 `cskip` 計類別層級的 Ignore、Explicit,增加時報 `tq/skip-added`「類別層級」(`cs_tg_v3b.py.txt:142`、`:199`)。spec 全文沒提類別層級,S6 寫的是「既有測試這次才掛上」。
- 輸入:`[TestFixture]` 或 `[TestClass]` 的類別這次加上 `[Ignore]`,方法本體與方法屬性都沒動 → `candidates` 與 `notes` 皆空。
- 原型 `SKIPARG` 對方法上所有屬性文字比對(`:131`),所以 `[MemberData(..., Skip="x")]`(xunit)與 `[DataRow(..., IgnoreMessage="x")]`(MSTest)都算。spec 限縮成「測試屬性帶…」,這兩個寫法不在測試屬性清單內。
- 名單裡的 `IgnoreMessage=` 在 `[TestMethod]` 上不存在(它在 DataRow 與 DynamicData 上),照 spec 字面永遠比不中。

5. 剖不出而「改到本體」的判定,在三個常見輸入上沒有答案或互相矛盾
severity: major
blocking: 是 — 擋三類之一的 `tq/unparsable`,對這幾個輸入 spec 沒答案,S35 與 S44 互相打架。
引句:「「改到」的判法:差異的增刪行落在剖得出那一版裡某支測試方法的本體範圍內——新增行對新版的方法範圍、刪除行對舊版的方法範圍」
- 走到的地方:範圍 8、S35、S44。
- (a)只有一版的檔:新增的 `.cs` 測試檔(舊版不存在)剖不出,沒有「剖得出那一版」,也不是「兩版都剖不出」。被刪的舊版剖不出同理。擋或不擋沒寫。
- (b)剖不出的正是增刪行所屬的那一版:新版剖不出時,新增行沒有新版方法範圍可對。只加行的 hunk(`-U0` 舊側為空)也落不到舊版範圍,於是判成沒改到。
- (c)純改名(R100)、只改權限的剖不出檔:範圍 8 寫「兩版都剖不出…當成改到」,S35 寫「而這次有任何增刪行時」才當成改到,S44 又寫「git 給不出逐行差異」當成改到。三者對沒有 hunk 的改名答案不同。

6. 條件式跳過的清單漏掉最常見的直屬寫法
severity: minor
blocking: 否 — 漏的是提醒類,但條款 S8、S9 的字面對不上依據的原型。
引句:「條件式:`[Platform]`、`[OSCondition]`、`[IgnoreIf]`、`Conditional` 開頭的屬性、`SkipUnless=`、`SkipWhen=` 引數,以及包在 `if`、迴圈、`try` 裡的跳過呼叫。」
- 既有測試新加一句直屬的 `Skip.If(IsCi)`、`Assume.That(x)`、`Assert.SkipWhen(cond)`(條件非字面值)。
- 它不是無條件(條件不是 true 或 false),也不在條件式清單裡(不是包在 if、迴圈、try)。結果是 candidates 與 notes 皆無。
- 包在 `using (...) { Assert.Ignore(); }`、`lock`、裸 `{}`、`switch` 裡的無條件跳過也兩邊都不是(不直屬、清單沒列)。
- 原型對既有測試是任何新增的跳過呼叫都報(`cs_tg_v3b.py.txt` 的 `skips` 增加判斷),spec 改窄後沒說剩下的怎麼歸。

7. 「兩條正則」其實列了三條,第三條不能對「呼叫頭」比
severity: minor
blocking: 否 — 條數與比對對象寫得不一致,但實作者看三條 bullet 可自行推回原型。
引句:「兩條正則逐字如下(對 ast-grep 取出的呼叫頭比):」
- 範圍 4 下面列了三條。第三條 `^[\w.]*(Skip\.If(Not)?|Assume\.That|Assert\.Skip(When|Unless))\((true|false)[,)]` 含 `\(`,要比整個呼叫文字(含引數),頭部文字裡沒有括號。
- 原型是對 `norm(x["text"])` 比,即去除所有空白後的整段呼叫。`Skip.If( true )` 或條件換行的寫法,不先去空白就比不中。spec 沒寫去空白。

8. 範圍 1 說兩個清單「同一份」,實際內容矛盾
severity: minor
blocking: 否 — 不影響各自的測試,但「同一份清單」是錯的。
引句:「跟範圍 10 的 `TEST_METHOD_RE` 擴充同一份清單。」
- 範圍 1 的測試屬性:名字「以 Fact、Theory 結尾」與「含 TestMethod」都算。
- 範圍 10 與 S38:屬性名「整個相等」,`[TestMethodExtension]` 後面接的方法不算測試。
- 例:`[WindowsFact]` 與 `[ConditionalTheory]` 在比對那邊是測試,在綁定存在性檢查那邊判懸空。

9. 誠實層「只扣測試檔」沒說用哪一種測試檔判法,兩種判法對不上
severity: minor
blocking: 否 — S42 的範例兩種判法都過,但實際輸入會分歧。
引句:「`_unseen_files` 那兩處把 `.cs` 一律當已認得扣掉的讀法要改成只扣測試檔」
- `_unseen_files` 用路徑判法分 test 或 main(`_choice_is_test` 走 `_nodehome_is_test`),`scripts/lumos:88259`。比對本身看內容認測試檔(範圍 1)。
- 輸入一:`Tests/Helpers/Builders.cs`,沒有測試方法。路徑判是 test,被扣成已認得,但比對沒比它。
- 輸入二:`src/Calc/CalcFacts.cs`,有測試方法。路徑判是 main,被誤印成「正式碼沒比過」。
- S42 的條件寫「沒有測試方法」(看內容),跟實作用的路徑判不同。

10. 綁定測試存在性檢查的結構限制:屬性不在方括號第一位不認
severity: minor
blocking: 否 — spec 說「其餘結構照舊」,但 S29 承諾 NUnit、MSTest 綁存在的綠。
引句:「其餘結構(`async`、回傳型別、方法名)照舊。」
- `TEST_METHOD_RE` 是 `\[(?:Fact|Theory|SkippableFact)\b[^\]]*\]`(`scripts/lumos:6139`):測試屬性名必須緊接 `[`。
- NUnit 的 `[Category("Slow"), Test]` 與 MSTest 的 `[Priority(1), TestMethod]` 不會被認成測試方法,綁了會判懸空(紅)。
- S38 反例清單沒覆蓋這種逗號合併屬性的寫法。

11. 搬測試或拆分檔時,既有的 `[Ignore]` 會被當成「新測試一出生就跳過」
severity: minor
blocking: 否 — 誤擋走 `lint-waive`,但情境常見。
引句:「既有測試只報這次才出現的;新測試一出生就無條件跳過也報。」
- 輸入:把 `FooTests.cs` 拆成 `FooTests.A.cs` 與 `FooTests.B.cs`(partial 拆分在語料裡很多,見 nodatime 的 `Duration64Test.Construction.cs`),原有 `[Ignore("flaky")]` 的測試搬進新檔。
- 新檔裡它是新測試,出生即跳過 → `tq/skip-added` 擋。
- spec 只替 `tq/test-removed` 寫了配對搬家,`tq/skip-added` 沒有跨檔配對。Kotlin 靠 `_tg_test_hits` 的身分跨檔計數處理。

12. 「斷言」與「有沒有斷言」沒有定義,弱化的定義比量測用的窄,被替換成永真斷言時全部靜默
severity: minor
blocking: 否 — 三個提醒類(弱化、沒有斷言、資料列)全依賴「斷言」,但它們只提醒、不擋。
引句:「斷言被弱化(`tq/assert-weakened`):既有測試的斷言句數變少,或資料列數變少。」
- spec 沒說什麼算斷言。原型靠 `AHEAD` 正則、同檔輔助方法的遞移判斷(`helper`)與 `Assert.Multiple` 排除(`cs_tg_v3b.py.txt` 的 `AHEAD`、`helpers`)。
- 原型的弱化判斷還含「相等比對數變少」與「斷言前多了 return」(`:203`)。spec 只留句數與資料列。工作三十六的 7/20、11/20 是用原型定義量的,數字不適用。
- 輸入:既有測試的 `Assert.Equal(expected, actual)` 改成 `Assert.True(true)`。句數不變,沒有 expected-changed(斷言頭不同),沒有「沒有斷言」。Kotlin 的 `tq/self-compare`、`tq/catch-no-fail`、`tq/dangling-assert` 與原型同名規則 C# 一律沒有。
- 〈不做〉與 `_TG_LIMITS` 預告的 C# 抓不到清單都沒列這幾項。

13. 期望值字面值的幾個邊界
severity: minor
blocking: 否 — 都是漏報側,走既有放行或到期重看可補。
引句:「同一句斷言的斷言頭與引數個數相同、恰好一個引數不同、其中至少一邊是常值」
- 同時改期望值與訊息:`Assert.AreEqual(1, x, "msg")` 改成 `Assert.AreEqual(2, x, "msg2")`,兩個引數不同,不報。
- 具名引數:`Assert.AreEqual(expected: 5, actual: x)`。Kotlin 的 `_tg_side` 會去掉 `expected=` 前綴,spec 說「同 `_tg_side`」卻沒說 C# 的 `expected:`。不去掉時那一邊不是常值,位置也不能照「第一個」算。
- 泛型:`Assert.Equal<int>(…)` 的斷言頭多了 `<int>`。API 清單用字面頭名,沒寫去泛型。
- 清單內沒有 `CollectionAssert.AreEqual`、`CollectionAssert.AreEquivalent`(兩家簽名都是 expected 在前)。

14. 資料列的期望值改動只提醒,而同樣的字面值改動在 `Assert` 上會擋
severity: minor
blocking: 否 — 是已裁的邊界,但依據只有單一提交。
引句:「資料列內容被改(`tq/data-row-changed`):資料列數相同、內容不同。」
- 輸入:`[InlineData(2, 3, 5)]` 改成 `[InlineData(2, 3, 6)]`,或 `[TestCase(2, 3, ExpectedResult = 5)]` 改成 6。xunit 與 NUnit 的期望值常放在資料列,這是把紅燈改綠的典型動作,只出一筆提醒。
- 依據「3 筆全假」(〈依據來源〉)來自同一個 npgsql 提交,有效樣本是 1,卻決定整類降成提醒。
- 同一個字面值在 `Assert.AreEqual` 位置改會擋,在資料列改只提醒,邊界不連貫。

15. 〈回退〉REVISIT 的日期在落地前就到期
severity: minor
blocking: 否 — 只會製造誤唸,不影響行為。
引句:「落地那次推送把本節與 RETIRE-IF 相關各行到期重看的日期改成上線日加 12 週」
- 〈落地順序〉的 REVISIT 允許選擇點批最晚到 2027-03-31 才合進主線。〈只提醒的類別到期重看〉各行寫死 2027-03-05、2027-03-06。
- doctor 對帶日期的 REVISIT 到期就唸,選擇點批若晚合,這些行在功能還沒上線時就開始唸。
- 該節首行綁的是 `when-file` 加 `by:2027-03-31`,控制不了日期行本身。

16. 「規格閘與 `guard kill` 共用 `_run_bound_tests`」說錯
severity: minor
blocking: 否 — 影響的是實作者要不要改 `guard kill`,〈不做〉已寫不改。
引句:「這些讀者一起看:`_ran_evidence_check`、`_ran_evidence_re`、`_codeloop_guard_verdict`、規格閘與 `guard kill` 共用的 `_run_bound_tests`。」
- `_run_bound_tests` 只有兩個呼叫端:規格閘判斷(`scripts/lumos:16644`)與 code-loop check(`scripts/lumos:79064`)。
- `guard kill` 的基準跑是直接呼叫 `_kill_run`(`scripts/lumos:29570`、`:29618`)。
- 〈不做〉承認拿掉尾巴後 `guard kill` 在篩選選不到時基準 rc 是 0、會判存活。這是這份引進的行為退化,卻沒帶回頭條件。專案紀律要求承認風險就附回頭條件。

17. 〈範圍 5〉partial 類別的括號只掛在「類別不是 public」,但 S11 的列要求兩個理由都不報
severity: minor
blocking: 否 — S11 的預期值列已寫「不報」,實作者對照列可修正。
引句:「類別不是 `public`(`partial` 類別與 NUnit 不算)」
- 括號只掛在第四個理由。MSTest 類別沒有 `[TestClass]` 那一條沒說 partial 免判。
- S11 的列引用 CommunityToolkit 00fdbef4df 的 `Test_SourceGeneratorsCodegen.cs`。語料裡 Roslyn4120 那一半寫的是 `partial class Test_SourceGeneratorsCodegen`(沒有 `[TestClass]`、沒有 public),另一半才有 `[TestClass] public partial`。
- 照字面讀,這一半的測試方法會因「沒有 `[TestClass]`」被擋。原型用 `not b["cpartial"]` 把 partial 排除在這個理由之外(`cs_tg_v3b.py.txt:166`)。
- file: `/private/tmp/claude-501/s/634972713162/scratchpad/corpus-cs/CommunityToolkit-dotnet.git`(`git show 00fdbef4df:tests/CommunityToolkit.Mvvm.SourceGenerators.Roslyn4120.UnitTests/Test_SourceGeneratorsCodegen.cs`,第 18 行)

---

**圖譜鏡頭**
- `Systems/bound-tests-gate` 的 ★INVARIANT★(code-loop check 對固定席合約綁的測試逐支真跑,紅、懸空、偽證據、證不出跑過一律 blocked rc1):不影響。
  - 範圍 10 把證據來源從主控台文字換成結果檔,並明寫「結束碼非 0 先判紅」、「結果檔沒證據判 unproven」、「懸空走非 real 分支不到讀結果檔」。
  - 這條合約擋的幾種情況都還擋,而且 `unproven` 照舊在 `_run_bound_tests` 判成不放行。
  - 該節舊 KEY 行「dotnet 的解法是尾巴加 TreatNoTestsAsError」被正式翻案,範圍 11 與〈舊否決比對〉都有寫明要同步改。
- `Systems/test-guard`:不影響其合約。Kotlin 與 Java 行為不變(S33),`.cs` 走獨立分流。我只在上面第 1 到 5 條指出新分流的細節缺口。
- `Systems/規格閘`:規格閘判斷 `_spec_gate_judge_items` 共用 `_run_bound_tests`(範圍 10 的讀者清單說有),`tails` 與 `_ran_count` 對 C# 沒有 `count_re`,不受影響。

**風險類**
- 金流、對外送出、不可逆:計劃的排除理由成立。比對只讀 git 物件、寫自己的暫存夾。跑測試那步(還原套件連網、寫 `bin/obj`)是既有行為。
- 守衛面(這份就是推送前的閘):有隱患,見上面第 1 到 5 條與第 17 條。
- 資源:時限沒留後處理餘裕,見第 2 條。
- 併發:暫存夾與結果夾各自隨機,沒找到問題。

最嚴重 severity:major,blocking 共 5 條(第 1、2、3、4、5 條)。
