severity: major

審查範圍:丙包(`scripts/test_lumos.py` 加計劃、Systems、驗證紀錄、skills 文件)。程式對照 `scripts/lumos`。所有改壞都在 `git clone` 到臨時目錄的複本做,repo 沒動。

前置結果:`-k t_tq_guard_cs2` 157 條全綠。對照組有效:把 `InlineData` 從 `_TG_CS_ROW_ATTRS` 拿掉,測試翻紅 4 條。`lumos lint` 對七篇相關筆記都是 0 問題。`lumos doctor` 沒點名這四篇的回頭行。固定席節點沒附,證據包「其他證據」為空,所以沒有 E 編號可引。派工詞指的 `.warming` 鎖檔不存在,我沒碰任何鎖。

### F1 `X.cs` 改名成 `X.cs.disabled` 沒有任何候選,計劃寫的是會當成整支測試被刪
severity: major
blocking: 是
依據: repro: 見下
引句:「`Foo.cs` 改名成 `Foo.cs.disabled` 照樣進 C# 比對,當成整支測試被刪」
file: `scripts/lumos:69799`(`_tg_cs_rows_cands`)
1. 照計劃範圍 1 的說法,把 `[Fact]` 測試檔改名成 `.cs.disabled`,等於讓 dotnet 不編它,測試全沒了。
2. `_tg_kinds` 確實把它分成 `cs`,但 `_tg_cs_rows_cands` 直接拿新路徑那版內容(內容原封不動,`_tg_cs_is_test_text` 仍成立)去比。新舊兩版一樣,所以沒有候選。
3. 同樣的改名在 Kotlin(`CalcTest.kt` 改成 `.kt.disabled`)會列 `tq/test-removed`。
4. 沒有任何驗收條款或測試涵蓋這一格。S3 只測了刪方法和搬到另一支 `.cs`。

```
# C#:tests/CalcTests.cs 含 [Fact],git mv 成 tests/CalcTests.cs.disabled 後提交
$ lumos test-guard --diff HEAD~1..HEAD
作弊候選 0 條——候選不是定罪,改掉或附理由放行
# 對照:同樣把 src/test/kotlin/CalcTest.kt 改名成 .kt.disabled
作弊候選 1 條 … [tq/test-removed] 改動前有的測試函式不見了(CalcTest.base)
```

### F2 MSTest 的 abstract 或 partial 類別沒有 `[TestClass]` 照樣被列 tq/not-run,跟驗收條款 S12 相反
severity: major
blocking: 是
依據: repro: 見下
引句:「`partial` 或 `abstract` 類別、只被 `#if NET8_0_OR_GREATER` 包住的」
file: `scripts/lumos:71459`(`_tg_cs_not_run_reasons`)、`scripts/test_lumos.py:140821`(`t_tq_guard_cs2_not_run`)
1. S12 說 partial 或 abstract 類別「不報」。第一版也寫「抽象類別不套『類別沒有 `[TestClass]`』…兩個理由」。
2. 第二版範圍 5 ③ 只讓 partial 或 abstract 免判 public 那一半。程式照範圍 5,沒有免判「沒有 `[TestClass]`」。
3. 條款、範圍、程式三者互相矛盾,照 S12 做的人會以為已涵蓋。
4. MSTest 的 abstract 基底類別本來就不用 `[TestClass]`,所以這是常見寫法的誤報。
5. `t_tq_guard_cs2_not_run` 沒有 abstract 或 partial 的案例。把 `not ({"partial","abstract"} & cm) and` 拿掉,測試仍是 11 passed。

```
# 新檔 tests/New.cs:using MSTest;「public abstract class NewTests { [TestMethod] public void A() {…} }」
$ lumos test-guard --diff HEAD~1..HEAD
  tests/New.cs:5 [tq/not-run] … 類別沒有 [TestClass]
# public partial class 的結果一樣
```

### F3 S18 的「lint-new 與代碼審 guard 格」那一半沒有測試,拿掉也全綠
severity: major
blocking: 是
依據: repro: 見下
引句:「`lumos test-guard`、`lumos lint-new` 與代碼審的 guard 格應不再把它列成「沒比過」」
file: `scripts/lumos:51729`、`scripts/lumos:107845`、`scripts/test_lumos.py:194239`、`scripts/test_lumos.py:216865`
1. 新測試 `_honest_cs_compared_checks` 只跑 `lumos test-guard`。
2. 改過的 `t_lint_new_says_cs_tests_not_compared` 和 `t_code_loop_block_still_says_unseen` 把輸入從 `[Fact]` 換成自訂 `[Scenario]`,只剩「沒有測試屬性的 .cs 照列」這一邊。
3. 兩個呼叫端都把 `compared=_tg_cs_compared(...)` 拿掉:`-k t_honest` 仍是 96 passed、0 failed,`-k t_lint_new_says_cs_tests_not_compared` 4 passed,`-k t_code_loop_block_still_says_unseen` 4 passed。
4. 結果是 lint-new 和 guard 格永遠對 `[Fact]` 檔說「沒比過」,跟 S18 相反,推送前掛鉤的提醒也會繼續誤報。

### F4 S21「放行後不再擋」沒有測試,C# 候選指紋不穩也全綠
severity: major
blocking: 是
依據: repro: 見下
引句:「新增告警閘(block 模式)應擋下並印放行指令;`lint-waive` 放行後同一推送不再擋」
file: `scripts/test_lumos.py:140984`(`t_tq_guard_cs2_gate_waive`)、`scripts/lumos`(`_tg_cand`)
1. 測試的 docstring 寫「會擋、放行後不擋」,內容只查 `_TG_WHY` 有那兩個鍵,以及加 Skip 後 `_tg_analyze` 有一筆候選。
2. 沒有閘、沒有放行檔、沒有第二次比對。
3. 改壞:在 `_tg_cand` 的指紋加一段 `lang == 'csharp'` 才有的隨機值,C# 候選就永遠放行不掉,會卡死推送。這樣改完 `-k t_tq_guard_cs2` 仍是 157 passed。
4. 閘本身不分語言,這個缺口只在 C# 候選的指紋穩定性上。

### F5 S12 的負向案例、NUnit 非 public、`#if` 只報這次才有的,都沒測試
severity: major
blocking: 是
依據: repro: 見下
引句:「這個條件是這次才有的(新測試一出生就在裡面也算)」
file: `scripts/lumos:71487`(`_tg_cs_not_run`)、`scripts/test_lumos.py:140821`
1. 改壞一:`now += [r for r in _tg_cs_if_reasons(f) if r not in old_if]` 改成不扣 `old_if`。舊就包在 `#if DEBUG` 的測試,只要改了本體,每次推送都重報 `tq/not-run`。
2. 改壞二:新測試的 `old_if` 改成它自己(「出生就在 `#if` 裡」不報)。
3. 改壞三:把 NUnit 從「不是 public」那條拿掉。
4. 三種改壞各自跑 `-k t_tq_guard_cs2_not_run` 都是 11 passed、0 failed。測試只有 MSTest 的非 public 與「這次才包上」的正案例。
5. 我另外用 `_tg_analyze` 跑過一個反例:舊版就有 `#if DEBUG`、只改本體,結果是 `[]`。程式現況正確,問題只在測試沒釘住。

### F6 資料列 `[DataRow]` 刪列、方向互換表、跳過名單、catch 的框架型別都沒有案例
severity: major
blocking: 是
依據: repro: 見下
引句:「當既有參數化測試少了 `[InlineData(…)]`、`[TestCase(…)]`、`[DataRow(…)]` 的列」
file: `scripts/lumos:70548`(`_TG_CS_ROW_ATTRS`)、`scripts/test_lumos.py:140884`
1. S15 條款點名 `[DataRow]`,測試只用 `InlineData` 和 `TestCase`。把 `DataRow` 從 `_TG_CS_ROW_ATTRS` 拿掉,`-k t_tq_guard_cs2_data_row` 仍是 9 passed。
2. 以下改壞各自跑對應測試全綠(minor,同批列出):
   - `_TG_CS_FLIP` 拿掉 Null、Empty、Same、Contains 幾組。
   - `_TG_CS_EXC` 拿掉 `ThrowsExactly`。
   - `_TG_CS_SKIP_ATTRS` 拿掉 `Platform`、`OSCondition`、`IgnoreIf`。
   - `_TG_CS_SKIP_ARG` 拿掉 `SkipUnless`、`SkipWhen`、`IgnoreReason`、`Explicit`。
   - `_TG_CS_SKIP_CALLS` 拿掉 `SkipWhen`、`SkipUnless`。
   - catch(乙)的 `fw_type`(型別名含 `Assert`、`Xunit` 開頭、`ResultStateException`)整段拿掉。
   - `_TG_CS_STRONG_CHAIN` 縮成 `Be`、`BeEquivalentTo`。
   - `_TG_CS_PRESENT_CHAIN` 清空。
   - 自比的「本體有 `Assert.Fail(` 不判」與 `Assert.That(true)`。
3. 共同原因:假輸入幾乎都是一行寫完的 `[Fact] public void A() { … }`,不像真的測試檔;計劃每個清單都寫了名單,測試只各取一兩個名字。

### F7 S24 的 `_tg_cs_presence_only` 判讀函式沒測試,休眠分支的介面只靠猜
severity: minor
blocking: 否
依據: repro: 見下
引句:「判讀函式 `_tg_cs_presence_only` 留著,通道進來換回那格即可」
file: `scripts/test_lumos.py:140751`
1. 目前語言表那格是 `lambda f, spans: False`,測試的活分支只查「候選裡沒有 presence-only」和「那格不是 `_tg_cs_presence_only`」。後者是把實作重寫一次。
2. 把 `_tg_cs_presence_only` 改成開頭 `return True`,`-k t_tq_guard_cs2_presence_only` 是 2 passed。
3. 通道進主線後才會跑的分支呼叫 `m._tg_split_hints(...)` 並拆成 `(cands, hints)`。這個簽名在 repo 內找不到(`grep` 只有第二版計劃自己提到)。計劃參照的 `Projects/決定分類與等價證據與有值斷言_計劃` 不在這個提交裡,也沒寫成 `[[ ]]` 連結。三個月後接手的人會第一次在那條分支上猜介面。
4. 到那時測試翻紅,不一定是函式壞,也可能是簽名猜錯。

### F8 S20 的效能測試下限太寬,條款裡兩種輸入沒跑
severity: minor
blocking: 否
依據: repro: 見下
引句:「測試屬性後接 9 萬行空白、400 層巢狀大括號、5000 層巢狀類別各一個 `[Fact]`」
file: `scripts/test_lumos.py:140948`
1. 判式 `t2 <= max(6 * t1, 1.0)` 的 1 秒下限,讓「流暢斷言」和「早退 return」兩種輸入的平方級退化也能過。
2. 我實測 2 萬和 8 萬兩種大小:流暢斷言 0.026s → 0.096s,早退 0.05s → 0.204s。若退化成平方級,8 萬那組約 0.42s、0.8s,都低於 1 秒。
3. 9 萬行空白與 400 層巢狀大括號,條款列了,測試沒有。目前這兩種輸入都在 30ms 內(我另外量了一次),所以現況沒問題,但沒人釘著。

### F9 幾篇舊計劃與條款還留著「要等 C# 比對」的過期說法
severity: minor
blocking: 否
依據: file: `docs/lumos-toolchain-knowledge/Projects/測試訊號三條補強_計劃.md`、`CSharp測試屬性共用清單_計劃.md`
引句:「`[[Systems/test-guard]] 沒有 C# 版要等 C# 測試防竄改那一句,文件檢查應各自點名`」
1. `測試訊號三條補強_計劃` 的 S12 與範圍 8 仍寫「C# 版要等 C# 測試防竄改」。這次只改了 S6 和預期值表的一列。
2. `t_test_signal_docs_wired` 讀 `Systems/test-guard` 那行 REVISIT 的字樣來守這一句。現在那行已寫「第二版已接」,卻要保留「C# 測試防竄改」字樣才能讓守衛過,只是為了湊字。
3. `CSharp測試屬性共用清單_計劃` 的 RETIRE-IF 與回退仍把已作廢的第一版 `[[Projects/CSharp測試比對_計劃]]` 當成「比對那半」的讀者。引句:「[[Projects/CSharp測試比對_計劃]]、[[Projects/CSharp綁定測試讀結果檔_計劃]] 任一份退回時這份不撤(〈回退〉)。」
4. 第二版才是真讀者:`_tg_cs_is_test_text` 與 `_tg_cs_attr_re` 都走 `_cs_test_attr_pattern()`。
5. 第二版 S18 條款後面還留著寫實作前的括號:「(這支測試現在斷言會印舊字樣,要改寫成新行為)」,實作完已不成立。
6. 範圍 8 第二條寫 06 文件要補「資料列被刪與只檢查有值」,實際只補了資料列被刪。這與代裁 12 一致,但範圍 8 沒同步改。

### F10 第一版的「資料列內容被改全是誤報」證據,結案時沒帶進第二版
severity: minor
blocking: 否
依據: file: `docs/lumos-toolchain-knowledge/Projects/CSharp測試比對_計劃.md`
引句:「現有判讀 3 筆全假、有效樣本只有 1(同一個 npgsql 提交),到期以實際資料重判要不要升擋」
⚠ 這條判不準是設計取捨還是漏接,所以只標 minor。
1. 第一版把這條 REVISIT 以「第一版作廢改走第二版」結案。
2. 第二版 S15 把「某一列的位置引數或 `ExpectedResult =` 被改」也算 `tq/data-row-removed`,而且代裁 2 讓它跟 Kotlin 同級,block 模式會擋。
3. 代裁清單與天花板都沒提到第一版量到的 3/3 誤報。接手的人只能在 2027-03-31 那條通用的放行筆數 REVISIT 才會重新量到。
4. 另外,第一版「輔助方法裡的斷言」那條量測(`stats.helper_assert_methods_changed`)結案後,第二版只在天花板第 4 項提到,沒有承接的量測或回頭條件。

### 本案鏡頭小結
- ① 公開 repo:新增內容沒有真實專案名稱、email 或憑證。X 貼文與 arXiv 網址是第三方公開來源。
- ② 提交前規則:`grep` 本包新增行沒有 `lumos:行號` 這種行號引用。REVISIT 寫法有帶日期,或 `[when-symbol:…][by:…]` 並附 `[closed:日期 理由]`,`lumos lint` 全過。
- ③ 代裁 1–12:逐條有理由。
  - 代裁 12 與程式一致:語言表那格是 `lambda f, spans: False`。
  - 代裁 9 的「走提醒通道」字面與程式現況不同,由代裁 12 蓋過。
  - 代裁 2 的取捨見 F10。
- 圖譜鏡頭:派工詞沒附固定席節點,也沒有「新增的殘留」段,無可逐條回答。本次改動牽連的 `Systems/test-guard`、`test-quality-cli`、`pitfalls-lint-adapter` 三篇我讀過 diff。這三篇的 WHY 或 PITFALL 沒有被這次改動直接破壞,但 F3、F4 顯示它們綁的 `[test:]` 並沒有守住宣稱的行為。

severity: major
