severity: major

我讀完 r2 差異與全部 754 行,對照主線 `scripts/lumos`、選擇點那批(l2b)、卷證原型 `cs_tg_v3b.py.txt`,並在臨時目錄用 ast-grep 0.51.2 對自造樣本實測。子一範圍(共用清單的效能形狀):無。

1. 改類別名、改命名空間、改方法名後,原本就帶 `[Ignore]` 或原本就不執行的測試,被當成新測試擋下
severity: major
blocking: 是 — 不改,實作者會讓最常見的重構(改名、搬命名空間)每次都擋下帶 `[Ignore]` 的測試
引句:「新測試一出生就無條件跳過也報」
- 範圍 1 的識別名含命名空間(原型的鍵不含)。類別或命名空間一改,所有測試識別名都變。
- 範圍 3 與 6 寫了「配到改名的」。範圍 4、5 的「既有測試只報這次才出現的」沒說改名配對上的算既有。範圍 4 只有「跨檔、同識別名」的搬家豁免。
- 原型有補這一塊:`diff` 先用 `bsig` 配改名,再取 `src` 當舊版。計劃也沒寫 C# 怎麼產出 `_tg_renames` 要的 `sig`。
- 重現:
  - 舊版 `namespace A;` 下有 `[Test][Ignore("flaky")] void X()`。新版只把命名空間改成 `namespace B;`。
  - 舊識別名消失,新識別名一出生就帶 `[Ignore]`,走範圍 4 的 `tq/skip-added`(擋)。
  - 類別層級 `[Ignore]` 的類別改名,也算「類別上這次加上」。
  - 把 `internal` 類別連同方法改名,`tq/not-run` 同樣被判成「新寫的」。
- 修法:範圍 4、5、6 明寫「`_tg_renames` 配上的視為既有,用舊版當 prev」,並定義 C# 的 `sig`。
- file: `governance/review-reports/CSharp測試守衛/evidence/w35/tools/cs_tg_v3b.py.txt:187-192`(`ren` 配改名後取 `src`)。

2. 類別層級的 `Ignore=`、`Explicit=` 引數(`[TestFixture(Ignore="x")]`)完全不報,整個類別被關掉也沒人知道
severity: major
blocking: 是 — 一行改動就能關掉整個 NUnit fixture,守衛不吭聲
引句:「類別上這次加上 `[Ignore]`、`[Explicit]` → `tq/skip-added`,一個類別一筆」
- 範圍 4 的跳過引數(`Skip=`、`Ignore=`、`IgnoreReason=`、`IgnoreMessage=`、`Explicit=`)只比方法上的所有屬性。類別層級只認名字是 `Ignore`、`Explicit` 的屬性。
- NUnit `TestFixtureAttribute` 有 `Ignore`、`IgnoreReason`、`Explicit` 屬性,以 `[TestFixture(Ignore = "later")]` 或 `[TestFixture(Explicit = true)]` 關掉整個類別(docs.nunit.org/api/NUnit.Framework.TestFixtureAttribute.html)。
- 原型的 `cskip` 對類別屬性是 `SKIPNAME.match(...) or SKIPARG.search(...)`,有算引數形。計劃把它丟了,範圍 10 的 `_TG_LIMITS` 清單也沒列。
- 重現:既有 `[TestFixture] public class FooTests` 改成 `[TestFixture(Ignore = "later")]`,方法都沒動。S48 的 NUnit 樣本只用 `[Ignore("later")]`,漏了這個形。
- 修法:類別層級也比 `SKIPARG` 那組引數,或明列進 `_TG_LIMITS`。
- file: `governance/review-reports/CSharp測試守衛/evidence/w35/tools/cs_tg_v3b.py.txt:142`。

3. 「常值」定義與預期值表 S4 的列矛盾,而且比原型窄
severity: major
blocking: 是 — S4 那一列照範圍 3 的定義寫不出會變綠的實作;`CollectionAssert.AreEqual/AreEquivalent` 這類條目實際上永遠不觸發
引句:「列舉成員(`Color.Red`)、內插字串(`$"…"`)、`nameof(…)`、`typeof(…)` 不算常值」
- 預期值表 S4 有一列:`CollectionAssert.AreEqual(new[] {1}, list)` 改成 `CollectionAssert.AreEqual(new[] {2}, list)`,預期 `candidates` 一筆。
- 範圍 3 的常值只有數字、字串、字元、`true`/`false`/`null`、`default`、負號數字。陣列建立 `new[] {…}` 兩邊都不算常值,按規則「至少一邊是常值」不報。
- 同理:
  - `new DateTime(…)`、`TimeSpan.FromSeconds(5)` 這類物件建立都不算常值。
  - `Assert.Equal(new[]{…}, x)` 這種 xunit 常見寫法,以及列舉成員,期望值被改也全部不報。
- 原型的 `LIT` 正則把 `$"…"` 當字串常值(`@?\$?"…"`),計劃卻排除內插字串。15/17 的準度數字是用原型的定義量的,對內插字串這一類不適用。
- 修法:二選一。常值納入集合建立(元素全是常值),或把 S4 那列改成「不報」並在〈實務隱患〉與 `_TG_LIMITS` 承認。
- file: `governance/review-reports/CSharp測試守衛/evidence/w35/tools/cs_tg_v3b.py.txt:107`。

4. 範圍 2 規則清單要求單條規則帶回「修飾字(多)、屬性清單(多)」,ast-grep 做不出
severity: major
blocking: 是 — 照字面寫不出 `tg-method`、`tg-type` 兩條規則,必須先重新設計怎麼把屬性、修飾字歸給方法
引句:「表上的名字與變數名可照實作調,但每一列要有一條規則、帶回的變數要齊」
- 我用 ast-grep 0.51.2 對自造的 `[Test, Category("x")] [Ignore("a")] public static async void M1(...)` 測了三種寫法:
  - 單一 pattern `$$$MODS $RET $NAME($$$PARAMS) $BODY`:報 `Multiple AST nodes are detected`,不能當 pattern。
  - 加 `context` 與 `selector: method_declaration`:報 `selector matches no node`。
  - `kind: method_declaration` 加 `has: {kind: modifier, pattern: $MOD}`:只回第一個修飾字(`public`),`static`、`async` 帶不回來。
  - 沒有修飾字的方法(`void M2()`)在第三種寫法下根本不命中。
- `kind: attribute` 的獨立規則可行,命中帶 range。
- 所以只能「方法命中範圍」加「`attribute`、`modifier` 各自一條規則」,用 byte 範圍歸屬。這時參數上的屬性、本地函式的屬性、`#if` 切開的屬性清單(方法範圍從 `#if` 行起算,我實測確認)會被誤歸。
- 修法:改寫成這種歸屬法並寫明歸屬條件(只收本體開始之前、最內層方法),補樣本。

5. `Assert.That(x, Is.EqualTo(y))` 的分組鍵沒定義
severity: minor
blocking: 否 — 照字面做可能整個 NUnit 約束式永遠配不上,但 S4 的測試會當場紅,實作者能發現
引句:「`Is.EqualTo` 裡面(連同 `Is.SameAs`、`Is.EquivalentTo` 與 `.Not` 形)」
- 範圍 3 說鍵是「斷言頭加期望值與訊息位置以外的引數」。約束式的期望值藏在第二個引數 `Is.EqualTo(5)` 裡面,沒說第二個引數的外殼(`Is.EqualTo(` 與 `.Within(…)` 尾巴)怎麼進鍵。
- 把整個約束式文字放進鍵,`Is.EqualTo(5)` 與 `Is.EqualTo(6)` 鍵不同、永遠配不上。S4 的 npgsql 那列(`Is.EqualTo(0)` 改 `Is.EqualTo(1)`)就不會報。
- 另外具名引數依名字定位,但除了 `expected:`、`actual:` 外沒有逐 API 的參數名表。

6. MSTest 與 NUnit 的 `AreEqual` 第三個引數一律當訊息,放寬 `delta` 不報
severity: minor
blocking: 否 — 是規格的漏洞,不會做出壞系統,但放過典型放寬寫法
引句:「MSTest 與 NUnit 經典斷言(上面 `Assert.AreEqual` 那一類、`CollectionAssert.*`、`StringAssert.*`)是期望值與實際值兩個引數之後的那一個」
- `Assert.AreEqual(1.0, x, 0.001)` 的第三個是 `delta`,`Assert.AreEqual("a", s, true)` 的第三個是 `ignoreCase`,不是訊息。
- 它們不進鍵也不比對,改成 `0.001` 變 `1000` 或 `ignoreCase` 翻轉不報。同一份文件對 xunit 的第三個引數(比較器、精度)寫了「照一般引數算」,兩家不一致。

7. 斷言換成反義(`Assert.Equal` 換成 `Assert.NotEqual`、`Assert.True` 換成 `Assert.False`)完全不報,也沒列進抓不到清單
severity: minor
blocking: 否 — 繼承自 Kotlin 的同頭配對,但範圍 10 的 C# 抓不到清單漏了這項
引句:「既有測試照原型的四種量法任一成立——斷言句數變少、資料列數變少、相等比對數變少、斷言前多了 `return`」
- 同頭才配對,頭換了就沒有配對。
- 原型 `STRONG = (Equal|AreEqual|…)(<…>)?$` 對 `Assert.NotEqual` 也比中,所以相等比對數沒變、句數沒變。
- 這是讓紅燈變綠最常見的改法,範圍 10 列的抓不到清單沒提。
- file: `governance/review-reports/CSharp測試守衛/evidence/w35/tools/cs_tg_v3b.py.txt:19`。

8. 「斷言」定義說照原型,卻漏掉原型兩處調整
severity: minor
blocking: 否 — 影響提醒類的準度,不擋推送
引句:「呼叫頭在原型 `AHEAD` 的斷言呼叫頭清單裡,加上同檔輔助方法的遞移」
- 原型第 128 行把跳過呼叫排除在斷言之外。`AHEAD` 的 `\w*Assert\w*\.\w+` 會比中 `Assert.Ignore`、`Assert.Inconclusive`,計劃沒寫排除,跳過呼叫會被算成斷言。
- 原型第 152 行把 NUnit `ExpectedResult` 算一條斷言。計劃沒寫,於是 `[TestCase(1, ExpectedResult = 2)]` 這種沒有任何 `Assert` 的新測試會被 `tq/no-assertion` 誤提醒。
- file: `governance/review-reports/CSharp測試守衛/evidence/w35/tools/cs_tg_v3b.py.txt:128,152`。

9. 資料列名單跟原型不一致,「有出入照原型」與「不列」互相打架
severity: minor
blocking: 否 — 實作時會二選一,規格要先講清楚
引句:「沒有逐字對過原型(原型在卷證 `evidence/w35/tools/cs_tg_v3b.py.txt`,實作時核對、有出入照原型並回頭改這一條)」
- 原型 `DATA` 含 `Values`、`ValueSource`、`Range`。計劃明寫這三個「不確定的不列」,又寫有出入照原型。
- 實作者核對原型會發現有出入,照字面就得把這三個加回去,推翻自己的決定。
- 「資料列 N→M 3 筆 3 真」那組數字是用原型的名單量的。
- file: `governance/review-reports/CSharp測試守衛/evidence/w35/tools/cs_tg_v3b.py.txt:14`。

10. 自訂屬性只收類別名帶 `Attribute` 尾的,`class WindowsOnly : FactAttribute` 漏掉
severity: minor
blocking: 否 — 漏的是命名不照慣例的自訂屬性,有具體寫法但窄
引句:「`class InitialFixture : CoreTest<X>` 這類測試基底類別(類別名沒有 `Attribute` 尾、基底也不是屬性)不收」
- C# 允許屬性類別不以 `Attribute` 結尾,用 `[WindowsOnly]` 時編譯器照樣找到。
- 「第一個基底是已知測試屬性名」這個條件已經把 `CoreTest<X>` 排除了,類別名尾巴條件多餘,只會多漏。
- 漏掉之後,名字不以 `Fact`、`Theory` 結尾又不在官方清單的屬性(例如 `class RetryTest : TestAttribute`),整支檔判成沒有測試屬性,不進比對也不進 `unseen`,靜默。

11. 新增的四條提醒規則沒有 `_TG_WHY` 條目,`_tg_cand` 會 KeyError
severity: minor
blocking: 否 — S13 之類的測試第一次跑就紅,實作者會發現
引句:「跟 Kotlin 共用的代號(`tq/assert-weakened`、`tq/no-assertion`、`tq/test-removed`、`tq/not-run`、`tq/unparsable`)說明文字另給 C# 版」
- `tq/skip-conditional`、`tq/not-run-tfm`、`tq/data-row-changed`、`tq/file-removed` 是 C# 新增的規則碼。
- 主線 `_tg_cand` 第一行是 `why, verify = _TG_WHY[rule]`(file: `scripts/lumos:58332`),計劃只替「共用代號」另給 C# 說明,沒說新規則碼的條目從哪來。
- `notes` 每筆形狀照 `_tg_cand`,同樣需要。

12. S2 預期值表那一列對不上範圍 4 的「既有測試」
severity: minor
blocking: 否 — 只是預期值列寫得比規則多,實作者會卡在寫這支測試
引句:「被切成測試;跳過的變化看得到」
- 我讀了 msal-dotnet 0b0e18f6:舊版 `[IgnoreOnOneBranch]`(繼承 `TestMethodAttribute`)換成新版 `[Ignore]`,該方法在新版沒有任何測試屬性。
- 按範圍 1,新版這個方法不是測試,既有測試比較不到它,`tq/skip-added` 不會出。實際會出的只有 `tq/test-removed` 淨減少提醒。
- 這也等於把「把 `[Test]` 換成 `[Ignore]`」這個關測試的改法,在淨支數沒減時變成靜默。
- 建議把這列改成「`notes` 一筆 `tq/test-removed`」,並在 `_TG_LIMITS` 說明。

13. S11 條款只斷言「沒有 `[TestClass]` 那個理由」,沒涵蓋 public 那個理由
severity: minor
blocking: 否 — 預期值表那幾列講得夠清楚,但條款綁的測試可能寫弱
引句:「是 NUnit 的非公開類別、是抽象類別(沒有 `[TestClass]`,或不是 `public`)」
- 範圍 5 豁免的是兩個理由(沒有 `[TestClass]`、類別不是 public)。
- S11 條款後半只寫「沒有『類別沒有 `[TestClass]`』那個理由」。
- NUnit 非公開類別本來就不會有 `[TestClass]` 理由,這個斷言對它是空的。原型誤報的 nodatime 非公開 partial NUnit 類別,觸發的正是 public 理由,條款沒釘到。

14. 彙總事件的候選清單是放行前還是放行後,沒定
severity: minor
blocking: 否 — 影響量測口徑,不影響閘的行為
引句:「候選與提醒的 `rule`+`fp` 清單(`fp` 是 `_tg_cand` 的 `key`;兩份清單各設上限」
- 主線 `_lint_new_guard_new` 先把 `g["cands"]` 扣掉放行檔裡的指紋才變成要擋的候選。
- 事件若取放行前清單,放行過的指紋之後每次都會出現,算「放行」。
- 若取放行後清單,放行過的指紋之後消失,同時符合 RETIRE-IF 的「放行」(放行檔有紀錄)與「修掉」(之後事件不再出現),放行比例重複計算。
- 規格要寫明取哪一個。
- file: `scripts/lumos:47778-47790`。

15. 「比過的 `.cs` 清單」r2 改成聯集之後沒有讀者,三處還留著
severity: minor
blocking: 否 — 殘留字句,實作者可能多做一個沒人用的資料通道
引句:「外加統計 `stats` 與比過的 `.cs` 清單」
- 範圍 9 現在寫「不另加 `seen_files` 參數」,改用副檔名聯集。
- 但資料通道、預期值表 S26 第二列(「另 2 支在比過清單裡、不唸」)與〈回退〉共用件去留表(「比過清單」)還在用。
- 現在 `_unseen_files` 的聯集已經讓 `.cs` 都不被列,這份清單沒有消費者。

16. 運算式本體的測試方法(`=> Assert.Skip("x")`)的直屬判法沒定
severity: minor
blocking: 否 — 是窄寫法
引句:「跳過呼叫到方法本體之間沒有 `if`、`switch`、迴圈、`try/catch`、條件運算子」
- 「直屬敘述」假設本體是區塊。
- `[Fact] public void A() => Assert.Skip("later");` 沒有敘述節點。
- 原型的 `sku` 規則要求 `expression_statement` 在 `block` 裡,所以對運算式本體會漏。計劃沒說比原型寬還是照舊。
- 對斷言計數(`tq/no-assertion`)也沒說運算式本體怎麼數。

**各節與其他檢查結果**
- 已讀無 finding 的節:摘要與白話、範圍 7(甲乙)、範圍 8 的「改到」規則與原因代碼對應、範圍 9 的 `ident` 表、〈回退〉、〈落地順序〉。
- 交叉引用:S1 到 S49、〈要人裁〉一到二十七、兄弟計劃的範圍,目標都存在、意思對得上。
- 十一列分級表的數目(四擋加七提醒)、到期重看 13 行的算法,都對得上。
- 我實測確認的規格宣稱:
  - 檔案範圍命名空間節點只涵蓋那一行。
  - `preproc_elif` 巢狀在 `preproc_if` 內、`preproc_else` 巢狀在 `preproc_elif` 內。
  - 方法範圍從 `#if` 行起算(屬性分在 `#if` 兩邊時)。
  - 常見 C# 12 語法(集合運算式、主建構函式、原始字串)不會產生 ERROR 節點。
- 程式現況:`_nodehome_cat_blobs_capped` 的 `sizes`、`max_total_bytes` 語意、`_choice_binary_changed` 的 `endswith`、`_choice_scan_parse` 的分桶,都跟計劃描述一致。
- 固定席節點:`Systems/test-guard`、`規格閘`、`pitfalls-lint-adapter`、`pitfalls-code-loop` 四篇都是 0 條合約。計劃對 `test-guard` 的 WHY(`_tg_rb_entry` 共用、比對出錯不放行)有寫「繞開」或「部分偏離」並附 `decision-add`,我判不影響其行為。
- 風險類:
  - 金流、對外送出:無,只讀 git 物件、本機跑 ast-grep,排除理由成立。
  - 不可逆:唯一永久寫入是治理帳的彙總事件,只增不刪,排除理由成立。
  - 資安:暫存夾用 `tempfile` 預設權限(僅本人可讀),無新增外洩面。
  - 守衛面:本計劃是推送前的閘,以上 16 條針對它的判錯與漏報。

最嚴重 severity:major,blocking 共 4 條(第 1、2、3、4 條)。
