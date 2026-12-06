severity: major

我把整份 642 行都讀完了,也對照了原型 `cs_tg_v3b.py.txt`、Kotlin 的 `_tg_pairs`、`_tg_fn_cands`,並用 ast-grep 0.51.2 在臨時目錄自造樣本實測。

先講沒問題的:
- 計劃引的函式與常數(`_TG_MAX_PATH_CHARS`、`_TG_MAX_LINE_CHARS`、`_LINT_NEW_TQ_SHOW`、`_cl_ok_forward_re`、`_GOV_LOCAL_PAIRS`、`_LINT_NEW_STALE_SEC`、`_LINT_NEW_GATE_NAME`、`_cl_say_lint_guard_notes`、`_unseen_guard_lines`、`_nodehome_cat_blobs`、`_gate_event_or_warn`)我都在主線 `scripts/lumos`(`_cl_ok_forward_re` 另在 `scripts/hooks/pre-push`)找到了。
- 分級表的十一列(四擋加七提醒)和範圍 6 對得上。
- 預期值表裡 S12 的 `#elif`/`#else` 那兩列和範圍 5 的條款一致。

1. 範圍 3 沒定義「同一句斷言」怎麼配對,放寬成只看期望值位置後,正常重構會被誤擋
severity: major
blocking: 是 — 不改,實作者要自己挑配對演算法;照原型做,把斷言整句換掉(被測呼叫與期望值一起換)的正常改動會被擋。
引句:「其他引數(如訊息)同時改了不影響這一判」
file: `scripts/lumos:58840`(`_tg_pairs`)附近。Kotlin 版先依「預期值以外的部分」分組,組內扣掉一字不差的,再照順序配。所以實際值或被測呼叫不同的兩句不會被當成同一句。
file: `governance/review-reports/CSharp測試守衛/evidence/w35/tools/cs_tg_v3b.py.txt:207-218`。原型用整句的多重集合差,只要斷言頭和引數個數相同就配,但另外要求「恰有一個引數不同」。
計劃把後面這個限制拿掉(其他引數可同時改),卻沒寫配對規則。
具體失敗輸入:舊版 `Assert.AreEqual(1, repo.Count())` 刪掉,同一個測試新增 `Assert.AreEqual(5, svc.Total())`。這兩句斷言頭相同、引數個數相同,期望值位置 `1` 和 `5` 都是常值,於是報 `tq/expected-changed`「1→5」並擋下。
原型的迴圈 `for ad in add` 不消耗已配的項目,一句舊斷言還會和每一句新斷言各配一次。
反過來,若照 Kotlin 的 `_tg_pairs` 實作,「其他部分簽名」會把訊息引數算進去,S4 預期值表那列(`"msg"` 改 `"msg2"`)就配不上。
計劃要明寫:分組鍵是什麼、訊息引數怎麼排除、配過的項目要不要消耗。

2. 範圍 5 的「只判本體改過的測試」和它自己的理由自相矛盾,真的竄改會漏報
severity: major
blocking: 是 — 不改,實作者按字面做會放過「移除 `[TestClass]`」「拿掉 `public`」「用 `#if` 包住」這幾種最典型的測試沒被執行寫法。
引句:「五個理由全部只判新寫的或本體這次改過的測試」
理由五的「這次才被 `#if` 包住」、S12 的 `#if false` 與 `#if DEBUG` 列、「拿掉 `public`」、「類別沒有 `[TestClass]`」,在典型的竄改裡都沒動方法本體。`#if` 行在方法本體之外,`[TestClass]` 在類別上。
原型 `diff` 的跳過條件是 `bsig`(本體)、`asig`(屬性)、`public`、`cpublic`、`ctc`、`ifdef`、`asyncvoid` 全都相同才略過,所以任何一項變了都算改過。
Kotlin 的 `_tg_fn_cands` 也比 `sig`(本體)和 `annot`(註記)兩樣。
計劃只寫「本體」。照字面實作時,既有類別拿掉 `[TestClass]`,或既有方法改成 `internal`,本體沒動就整個不判。
這也和 S12 預期值表那幾列衝突:「既有測試這次被 `#if false` 包住」本體不會變。
要明定「改過」包含簽名、屬性、類別修飾與屬性、`#if` 包覆這幾項。
另外「只對 MSTest 判」(`public`、`async void`)沒說框架怎麼認:只掛自訂屬性的方法算哪一家,計劃沒寫。

3. O1 成立:屬性名的處理分成兩種,半數處所沒有統一的名字正規化,`global::` 與 `TestClass` 衍生屬性都會判錯
severity: major
blocking: 是 — 不改,範圍 4、5、6 三處各自手寫名字比對,`global::` 與衍生屬性會漏報或誤擋。
引句:「名字去 `Attribute` 尾與命名空間前綴後整個相等才算」
這是範圍 6 資料列名單的寫法,其他處所只寫「`[Ignore]`」「`[TestClass]`」,連這句都沒有。

逐處判斷:
- **不算違反單一來源的:**
  - 範圍 1 第 1 步的 `git grep -E` 預篩。它找的是「冒號後的基底型別」,語意本來就不同,計劃已寫明可比清單寬、名字段從常數組出。
  - `class X : global::Xunit.FactAttribute` 會因第二個冒號而命中,我推演過,沒有漏。
  - 範圍 4 的跳過屬性名單、範圍 5 的 `[TestClass]`、範圍 6 的資料列名單。這是另一組名字,不是測試屬性,不該硬塞進 `_cs_test_attr_pattern()`。
- **真正有問題的是這三組沒有共用的名字正規化,計劃也沒寫:**
  - 原型用 `re.match(r"[\w.]+", text)` 取名字。`[global::NUnit.Framework.Ignore]` 取出的名字是 `global`,比不中 `Ignore`。共用清單那份明明認 `global::`。結果是 `[global::NUnit.Framework.Ignore]` 加上去不會報 `tq/skip-added`,放掉一個真跳過。
  - 原型 `ctc` 是子字串比對「TestClass」,計劃沒說 `[TestClass]` 怎麼認。
    - 若照字面精確比對,有衍生屬性的類別會被誤擋為「沒有 `[TestClass]`」。
    - 真實例:`file: refs/heads/master:src/Stryker.Core/Stryker.Core.UnitTest/IgnoreIfAttribute.cs:95`(stryker-net 裸倉庫)寫了 `class TestClassWithIgnoreIfSupportAttribute : TestClassAttribute`。
    - 範圍 1 第 1 步的自訂屬性宣告檔搜尋只找測試方法屬性,不找 `TestClass` 衍生,所以這類類別上的新 `[TestMethod]` 會被擋。

收法(三選一的判斷):不要擴已定案的 `_cs_test_attr_pattern()`。在這份另加一個小的名字正規化函式(去 `global::`、命名空間前綴、`Attribute` 尾),範圍 4、5、6 三處共用。再讓 `[TestClass]` 的判法也走「找衍生類別」那一步,或明寫成已知限制。不接受「寫成已知限制」放著不管,因為 `global::` 那條是明確的漏報。

4. 範圍 4 的跳過引數清單漏掉 `Explicit=`,xunit v3 與 NUnit `[TestCase]` 的「不預設執行」寫法放得過
severity: major
blocking: 是 — 不改,`[Fact(Explicit = true)]` 加在既有測試上完全不報。
引句:「以及帶 `Skip=`、`Ignore=`、`IgnoreReason=`、`IgnoreMessage=` 引數的屬性」
file: `governance/review-reports/CSharp測試守衛/evidence/w35/tools/cs_tg_v3b.py.txt:17`,`SKIPARG` 含 `Explicit`(也含 `SkipUnless`、`SkipWhen`,計劃有把後兩個放條件式)。計劃說「照丙原型」,卻悄悄拿掉 `Explicit`。
xunit 官方 v3 whats-new(`https://xunit.net/docs/getting-started/v3/whats-new`)寫明「A test is marked as explicit through the new `Explicit` property on the `[Fact]` and `[Theory]` attributes」,這個頁面計劃自己也引了。NUnit 的 `[TestCase]` 另有 `Explicit` 與 `ExplicitReason`,這一點來自我記憶,沒查文件(⚠)。
範圍 4 把 `[Explicit]` 屬性算無條件跳過,同一語意的引數形式卻沒列,不一致。

5. 「常值」在範圍 3 沒定義,和 S4 預期值表直接衝突
severity: minor
blocking: 否 — 實作者可以自己補定義,但補法不同會讓放行與誤報比例走樣;預期值表那列是現成的驗收例,能逼出一致。
引句:「期望值位置那個引數不同、而且至少一邊是常值」
原型 `LIT` 是正則,涵蓋數字(`-?[\d_.]+…`)、`true`、`false`、`null`、字串和字元。它不認三引號原始字串,但預期值表那列要求原始字串被改要報。
計劃要改用語法樹,卻沒列哪些節點算常值。至少這幾種要寫明:
- `-1` 在語法樹裡是一元運算式,不是常值節點。
- 列舉成員 `Colors.Red`。
- 內插字串。
- `default`、`nameof`、`typeof`。

6. 範圍 5 的 `#elif`/`#else` 條件推導,語法樹的巢狀關係會讓「走祖先」的直覺寫法判錯
severity: minor
blocking: 否 — 計劃的語意寫得清楚,但沒提語法樹的形狀,實作者照祖先鏈 AND 起來就會錯,S12 的預期值表列能抓到。
引句:「照同一判法判是不是只由目標框架符號組成」
我用 ast-grep 0.51.2 在臨時目錄實測:
- 在 `#if !WINDOWS … #elif DEBUG … #else` 的樣本裡,`preproc_elif` 巢狀在 `preproc_if` 之內,`preproc_else` 又巢狀在 `preproc_elif` 之內。
- `#else` 裡那支測試的祖先鏈是 if、elif、else 三層。若把祖先條件直接 AND 起來,`#elif` 分支會變成「`!WINDOWS` 且 `DEBUG`」,其實該是「`WINDOWS` 且 `DEBUG`」。
- 原型的 `inside(m, p)` 是用位元組範圍包含判斷,同樣會踩到。
計劃要補一句:條件從「各支依序的否定加本支」推導,不是走祖先鏈。

7. 範圍 4「直屬」的定義比原型寬,卻寫成「照丙版」
severity: minor
blocking: 否 — 預期值表那列(S8 `using` 的例)已把寬版定下來,只是和「判法照丙版、不另改」的說法不一致,需要記成已知差異,避免之後量測回不去原型數字。
引句:「跳過呼叫到方法本體之間沒有 `if`、`switch`、迴圈、`try/catch`、條件運算子」
原型 `sku` 規則是 `inside: expression_statement` 再 `inside: block` 再 `inside: method_declaration`,`inside` 預設只看直接父節點,所以 `using`、`lock`、裸區塊裡的跳過呼叫在原型裡根本不算直屬。
計劃卻明說這幾種「照擋」。這是新增行為,不是原型行為,工作三十六的 18 筆準度數字不涵蓋它。

子一範圍:沒有發現共用清單那份已定案的效能形狀問題要交編排者。

實務隱患(金流、對外送出、不可逆):同意計劃的逐行排除,理由成立,這份只讀 git 物件、寫自己的暫存夾,沒有金流與對外送出。守衛面那一類我讀了〈實務隱患〉與〈不做〉,答案和上面的 finding 沒有牴觸。

圖譜鏡頭:`Systems/test-guard`、`Systems/規格閘`。
- 掛 0 條合約、0 行 KEY,這份設計不破壞它們宣稱的行為。
- 「比對出錯不放行」的部分偏離,計劃已誠實列在〈舊否決比對〉最後一列。

最嚴重 severity:major,blocking 共 4 條(第 1、2、3、4 條)。

臨時目錄 `/tmp/lumos-seat-work/CSharp測試比對/正確性-sonnet` 我自己建的,收尾要刪:`rm -rf /tmp/lumos-seat-work/CSharp測試比對/正確性-sonnet`。
