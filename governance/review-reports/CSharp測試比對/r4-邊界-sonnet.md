severity: major

我只審 r4 折入的差異。`tg-call` 換形狀、放行率、回退、約束式移出四塊都讀了。`tg-call` 用系統 ast-grep 0.51.2 實跑,規則形狀照計劃寫的:`pattern: $HEAD($$$ARGS)` 加 `constraints` 對 `HEAD` 套正則,正則取原型 `AHEAD`。實驗檔與規則包在 `/tmp/lumos-seat-work/CSharp測試比對/邊界-sonnet/pk/`。

**實跑結果摘要**
- 以下情形都收得對,字串與註解裡的假呼叫都沒收到:
  - `var ex = Assert.Throws<…>(…)`
  - lambda 內層斷言
  - `global::Xunit.Assert.Equal` 與命名空間前綴(正則加容 `::` 後)
  - `Assert.Equal<int>`
  - 具名引數
  - `await Assert.ThrowsAsync`
  - `x?.Should()`
- BOM、CRLF、含 CJK 的檔位元組範圍正常。NUL 檔出兩筆重複的 `syntax-error`,範圍相同,不影響判斷。
- 非斷言長鏈放在斷言前面,輸出隨鏈長線性成長:300 節約 11KB,600 節約 21KB。

1. `tg-call` 的呼叫頭是原始文字,換行或空白進頭就收不到;常見的多行 FluentAssertions 寫法整句漏掉
severity: major
blocking: 是 — 不改,實作者照計劃做出的規則對多行 `Should()` 鏈靜默放過期望值被改,而計劃宣稱 FluentAssertions 的第一個引數有覆蓋。
引句:「規則照原型 `cs_tg_v3b.py.txt` 的 `A_INV`/`as` 兩條的做法,看「呼叫的是誰」、不看「呼叫在哪」」
輸入:`result.Should()⏎    .Be(1);`,或 `result⏎.Should()⏎.Be(2)⏎.And.BeGreaterThan(0);`。
- 走到 `tg-call` 時,`Be(1)` 那個呼叫的 `HEAD` 文字是 `result.Should()\n    .Be`。`AHEAD` 的 `\.Should\(\)\.\w+` 要求 `)` 後面緊接 `.`,所以比不中。
- 實跑只收到零引數的 `result.Should()` 一筆,`Be(1)` 沒收到。
- 範圍 3 的期望值位置是 `Should().Xxx(y)` 的第一個引數,取不到引數,`Be(1)` 改成 `Be(2)` 不報。
- `Assert⏎.Equal(4, x)` 也一樣沒收到。
- 計劃只說「錨點照原型原樣」,沒有讓呼叫頭容空白、換行、註解。原型的證據只量過 NUnit 與 MSTest 語料。
- 範圍 3 的頭正規化(去泛型、去 `global::`)發生在 Python 端,擋不到這一步,因為 ast-grep 那層已經沒收回來。
- 修法:規則吃節點結構(成員名、鏈的接法),不吃含空白的原文。或者把正則寫成 `\s*` 容空白,再補一條「頭文字先去空白與註解」的規則。S3 自檢要加多行樣本。

2. 巢狀扣除只留最外層,`.And` 鏈前面幾節和外框以外的包住型斷言的內層都被吞,期望值被改靜默放過
severity: major
blocking: 是 — 計劃只替 `Assert.All` 補了例外,同一理由的 `Assert.Collection`、`Assert.Throws` 區塊 lambda 與 `.And` 鏈沒補,實作者照寫會漏報。
引句:「外框類(`Assert.Multiple`、`Assert.MultipleAsync`、`Assert.All`)本身不算一句、也不吞內層」
- 輸入 A:`Assert.Collection(items, i => Assert.Equal(1, i), i => Assert.Equal(2, i));`。
  - 實跑:三筆都被收回,外層是 `Assert.Collection`,內層兩筆 `Assert.Equal`。
  - 計劃的「扣掉落在另一筆斷言之內」會把兩筆內層扣掉。`Assert.Collection` 不在外框例外裡,也不在期望值 API 表裡。
  - 內層 `Assert.Equal(1, i)` 改成 `Assert.Equal(9, i)` 不報,斷言句數也從 3 變成 1,弱化量法跟著失準。
  - `Assert.Throws<X>(() => { Assert.Equal(7, q); Assert.Equal(8, q); })` 同樣只剩外層一句。
  - 計劃把 `Assert.All` 補成例外,理由是它的內層要照比;這個理由對 `Assert.Collection`、`Assert.Throws`、`ThrowsAsync` 的區塊 lambda 完全一樣。
  - `_TG_LIMITS` 的抓不到清單也沒寫這一類。
- 輸入 B:`x.Should().Be(1).And.BeGreaterThan(0).And.BeLessThan(9);`。
  - 實跑收回四筆,`HEAD` 依序是 `…BeLessThan`、`…BeGreaterThan`、`x.Should().Be`、`x.Should`。
  - 扣除後只剩最外層一筆,只比 `9`。
  - 最外層的呼叫頭文字內含 `x.Should().Be(1).And.BeGreaterThan(0).And`,分組鍵含頭文字。鏈前面的 `Be(1)` 改成 `Be(2)`,頭文字變了、分組鍵不同、配不上,所以不報。
  - 範圍 3 沒有規定頭只取最後一個成員名。
- 修法:改成「只扣掉落在另一筆斷言的呼叫頭(function)範圍內的,引數裡的不扣」。這一條統一規則同時處理鏈和 `Assert.Collection`、`Throws`、`All`、`Multiple`,外框清單就不用了。分組鍵的頭用最後一個成員名加接收者鏈的正規化。

3. 「直屬本體」「包在 if/switch/迴圈/try/條件運算子裡」沒有資料來源,r4 又把 `tg-call` 改成不看父節點,連原本的粗略訊號也沒了
severity: major
blocking: 是 — 實作者拿不到判直屬所需的祖先資訊,只能自己發明做法,跳過類規則(`tq/skip-added`、`tq/skip-conditional`)的擋與不擋會因人而異。
引句:「跳過呼叫到方法本體之間沒有 `if`、`switch`、迴圈、`try/catch`、條件運算子;`using`、`lock`、裸區塊不算條件(包在裡面的無條件跳過照擋)」
- 規則表只有 `tg-type`、`tg-ns-block`、`tg-ns-file`、`tg-method`、`tg-mod`、`tg-attr`、`tg-call`、`tg-if`(`#if` 指令)、`syntax-error`。
- 沒有任何規則回報 `if_statement`、`switch`、迴圈、`try`、條件運算子、`using`、`lock`、區塊這些節點。`tg-call` 帶回的只有呼叫頭與引數。
- 原型的 `sku` 規則是靠 ast-grep 的 `inside: expression_statement → block → method_declaration` 直接判直屬。
- r4 之前的 `tg-call` 還限定父節點種類,至少排除了一部分巢狀。現在 `tg-call` 收所有斷言頭與跳過頭的呼叫,連 lambda 與本地函式裡的 `Assert.Skip()` 也進來。
  - 例:`void local() { Assert.Skip(); }` 或 `items.ForEach(i => Assert.Ignore());`。
  - 計劃的直屬定義沒說 lambda 與本地函式的邊界,可能誤擋。
- 修法:在規則表加一條只回報「條件類語句」的規則(包含 `if`、`switch`、迴圈、`try`、三元運算式,加上 lambda 與 `local_function_statement` 邊界),判讀端用位元組範圍歸屬,跟修飾字、屬性同一套做法。補樣本與預期值表列(`if (c) Assert.Ignore();` 不加大括號、三元運算式、lambda 內、本地函式)。

4. 呼叫頭正則是子字串比對,斷言頭之後接的非斷言呼叫也會全部收回,輸出對鏈長是平方,跟計劃的說法相反
severity: minor
blocking: 否 — 只報不擋的超限情形,不會讓實作者做出錯誤決定,但計劃的主張與實測相反。
引句:「長流暢串裡的非斷言呼叫不收(第二輪擔心的 `a.B().C().D()…` 平方輸出不再成立」
輸入:`x.Should().Be(1)` 後面接 N 個 `.A()`,或 `Assert.That(x)` 後面接 N 個 `.A()`。
- `AHEAD` 的 `\.Should\(\)\.\w+` 與 `^…\w*Assert\w*\.\w+` 沒有結尾錨點。外層每個 `.A()` 呼叫的呼叫頭都包含前面的斷言頭文字,所以全部比得中。
- 實跑:N=300 收 302 筆、輸出約 1.13MB;N=600 收 602 筆、輸出約 4.07MB。倍增鏈長,輸出約四倍。
- 斷言頭之前的非斷言鏈是線性,這部分計劃說對了。
- 超過輸出上限時整支檔記 `cs-scan-timeout`、只報不擋,所以尾巴接長鏈可以讓整支檔不被比。這跟約束式計劃自己點名的「繞過口」同形。
- 修法:呼叫頭正則對「呼叫的最後一個成員名」做判斷,不是對整串文字的子字串。或者規則加 `not: has` 排除內層已是斷言頭的外層呼叫,只保留斷言頭那一層。計劃〈實務隱患〉效能條與 S24 長串那列要跟著改成「斷言頭之後的串」也要測。

5. 放行率只算被擋下後才放行的,審查前先 `lint-new` 就放行的指紋不在分母,量測可能永遠不達最小樣本
severity: minor
blocking: 否 — 只影響撤除條件會不會觸發,不影響擋或不擋的行為;但「延到下一個到期日」可以無限延。
引句:「不在分母集合裡的指紋(沒被擋下就先放行的)也不算。」
- 分母只讀 `_codeloop_lint_new_step` 記下的 `blocked` 事件。手動 `lumos lint-new` 不寫治理帳(`scripts/lumos` 的 `lint-new` 子命令說明寫了「檢查本身不寫治理帳」)。
- 做法是:推送前先 `lint-new --diff` 看到誤報、馬上放行、再推。這種誤報永遠沒進過 `blocked` 的分母。
- 一條誤報率很高的規則,實際進分母的只有「放行前先被擋下」的那幾筆。少於 20 筆或不到 2 個專案就一直「不判、延期」,到頭來整段撤回的條件拿不到。
- 計劃已列的回頭條件(2027-06-30 重定門檻)只重定門檻,沒處理「樣本永遠湊不滿」。
- 修法:RETIRE-IF 加一句。連續兩個到期日都因最小樣本不足延期,就改由人直接讀放行檔裡 `rule` 開頭是 `tq/` 的筆數判斷。

6. `Is.EqualTo` 計入「相等比對數」的取得路徑在拿掉 `tg-constraint` 後沒有出處
severity: minor
blocking: 否 — 只影響 `tq/assert-weakened` 這個只提醒類的計數準度。
引句:「`Assert.That` 照舊算一句斷言(範圍 6 的斷言計數與相等比對數照數)。」
- 範圍 6 的 `STRONG` 名單仍含 `Is.EqualTo`,範圍 3 說「相等比對數照數」。
- `tg-constraint` 已刪,`Is.EqualTo(` 只剩出現在 `Assert.That` 的引數文字裡。計劃沒寫是對引數原文做正則計數,還是怎麼取。
- `Is.EqualTo(1)` 換成 `Is.Not.Null` 的弱化,取法沒寫就判不出。
- 修法:一行寫明從 `Assert.That` 引數原文用哪條正則數,並寫進 S 條款的「自造」列。

**已讀,無 finding 的部分**
- 放行率分子:`.lumos/lint-waivers.json` 每筆有 `origin` 與 `acked`,`_lint_waivers_add` 寫入時 `acked = (origin == "human")`(`scripts/lumos:47550`)。`_lint_waiver_ai_unacked` 在 `scripts/lumos:46177`:`origin == "ai"` 且 `acked` 不是 True 才算沒人看過,缺 `origin` 的舊紀錄當人放的,跟計劃的寫法一致。
- 放行率其他設計:`_gate_event_fit` 截斷只記旗標、不記筆數,計劃改用「各規則放行後筆數減清單長」,這個推導成立。整段撤回優先、單條降級後改判「三條都已降級或達標」邏輯一致。截斷取最大值不累加、不計入最小樣本方向保守,計劃也已寫明。
- 回退:`no_baseline` 不退的理由跟主線讀者對得上。主線 `_lint_new_guard` 本來就建這個鍵(`scripts/lumos:47820-47824`),`_lint_new_guard_new` 在 `scripts/lumos:47785` 讀它。
- 約束式移出:本計劃殘留依賴只剩 S5 預期值表列、摘要、範圍 3 的 SEE 行與範圍 10 的 `_TG_LIMITS`,都指向抓不到清單與另開計劃。`CSharp測試約束式判讀_計劃.md` 存在、`related` 反指本計劃。本計劃的 `related:` 沒列它,只在正文 `SEE:` 指,不算壞引用。
- `_isolated_worktree_sweep(repo, prefix)` 在 `scripts/lumos:29207`,主線存在。`_ISOLATED_WT_STALE_SEC` 在 `scripts/lumos:46935`。它不看 `.lumos`,所以計劃說的 S40 問題確實不存在。
- `_choice_sample_marks(samples_dir, ext)` 在選擇點那批(csharp-l2b 分支 `cdd0f361d`)的 `configs/ast-grep/kotlin-android/check.py:1704` 存在。標記正則 `[\w -]+?` 認得 `tg-call`、`syntax-error`。主線只有單參數版,是「選擇點那批才有」,計劃寫對了。
- 金流、對外送出、不可逆三類:r4 折入沒碰,無。理由是這份只改比對的切法與量測文字,不寫入使用者資料,也不對外呼叫。
- 守衛面:`(lint-new, blocked)` 新種類 `hard=True`,`t_loop_close_kinds_classified` 只收 `design-loop`、`code-loop` 兩個閘,不影響。

最嚴重 severity:major;blocking 共 3 條(第 1、2、3 條)。

**子一範圍**:無。

**圖譜鏡頭**:附載的 `test-guard`、`規格閘`、`pitfalls-lint-adapter`、`pitfalls-code-loop` 沒有任何合約行(0 條合約)。這輪折入的 `blocked`、`noted` 事件與 `tg-call` 收法沒有動它們宣稱的行為,「不影響」。

實驗暫存在 `/tmp/lumos-seat-work/CSharp測試比對/邊界-sonnet`,按指示尚未刪除。
