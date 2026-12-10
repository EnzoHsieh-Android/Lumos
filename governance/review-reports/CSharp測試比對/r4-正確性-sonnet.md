severity: major

審查範圍:r4-delta.patch 全部 hunk,加上被牽動的範圍 2、3、4、6、9、RETIRE-IF、〈回退〉、預期值表。`tg-call` 用系統 ast-grep 0.51.2 照計劃的規則形狀(`pattern: $HEAD($$$ARGS)`、`kind: invocation_expression`、`constraints` 對 `HEAD` 加正則)自造規則包與樣本實跑。臨時目錄已用字面指令刪除。

1. `Assert.Pass` 的位置條件寫成「排在所有斷言之前」,漏掉「Pass 之前有任一斷言、之後還有斷言」的竄改
severity: major
blocking: 是 — 照字面實作,一行就能讓整支測試永遠通過而不被抓,而且這條規則本來就是用來擋這種事。
引句:「所以只在它排在該方法所有斷言之前(依位元組位置比;方法沒有斷言也算)時才當無條件跳過」
- 重現:NUnit 既有測試 `Assert.NotNull(sut); Assert.AreEqual(1, sut.X);`,這次在兩句中間插入 `Assert.Pass("暫時");`。
- 範圍 4 的判法:這個 `Assert.Pass` 前面有 `Assert.NotNull`,不算「排在所有斷言之前」。範圍 4 還寫了「排在任一句斷言之後的不報」,所以 `tq/skip-added`、`tq/skip-conditional` 都不出。
- 其他規則也不會補位:`Assert.Pass` 不算斷言,句數沒少,相等比對數也沒少,所以 `tq/assert-weakened` 不出。後面的 `Assert.AreEqual` 再也不會執行。
- 預期值表 S7 只有「最後一句」與「第一句」兩列,沒有中間這一種。
- 要誤擋的只有「Pass 後面已經沒有任何斷言」的提早收尾。正確條件是「Pass 之後還有斷言(位元組位置在它後面),或方法沒有斷言」才報。範圍 4、S7 條款、S7 預期值表要一起改,並補中間插入那一列。

2. 外框類清單只列 `Assert.Multiple`、`Assert.MultipleAsync`、`Assert.All`,xunit 同形狀的 `Assert.Collection` 仍然吞掉內層
severity: minor
blocking: 否 — 只是漏報,不會做出壞系統;但 S4 新增的「lambda 內層照比」承諾對 `Assert.Collection` 不成立。
引句:「外框類(`Assert.Multiple`、`Assert.MultipleAsync`、`Assert.All`)本身不算一句、也不吞內層」
- 實跑:`Assert.Collection(xs, x => Assert.Equal(1, x), y => Assert.Equal(2, y))` 讓 `tg-call` 回三筆,分別是 Collection 本身與兩個內層 Equal。
- Python 端扣掉內層後只剩 `Assert.Collection` 一筆。它不在期望值位置清單裡,所以內層的 `1` 改成 `3` 不報。
- 斷言句數只剩 1,內層斷言刪光也不會觸發 `tq/assert-weakened`。
- FluentAssertions 的 `Satisfy`、`AllSatisfy`、`SatisfyRespectively` 同理。
- 建議把這類「以 lambda 逐元素收斷言」的頭納入外框類,或把外框改成可擴充的清單常數。

3. 斷言頭正則比的是節點原文,`.` 前後有換行的多行寫法比不中
severity: minor
blocking: 否 — 屬於漏報;原型 `AHEAD` 同樣如此,但 r4 把正則直接寫進規則檔,實作者會原樣照抄。
引句:「錨點照原型原樣(原型就是拿 `AHEAD` 當 ast-grep `regex` 用)」
- 實跑:`result.Should()⏎    .Be(1);` 只回 `result.Should()`,也就是頭 `result.Should` 加零個引數,`.Be(1)` 那一筆沒回。`Assert⏎.Equal(1, x)` 一筆都不回。
- 後果:`Be(1)` 改成 `Be(2)` 不報。`Assert⏎.Equal` 這種寫法的測試在計數時被當成沒有斷言。
- `file: git -C <Sonarr裸倉庫> grep` 在 HEAD 上,`Should()` 在行尾的有 35 行,同一行接 `.` 的有 5144 行,比例小但真實存在(多在 DatabaseFixture 一類檔)。
- 範圍 3 的「斷言頭先正規化再查清單」發生在 Python 端、在收回之後,救不了規則檔那一層沒收進來的呼叫。
- 規則檔正則在 `.` 前後容 `\s*`,或在規則檔層就不靠原文空白。

4. 把 `\.Should\w*` 套到任何位置後,非斷言的 `ShouldXxx(字面值)` 呼叫會被當成期望值斷言,在擋的等級誤擋
severity: minor
blocking: 否 — 誤擋可用 `lumos lint-waive` 放行,而且需要字面值被改才會出,但它是 `tq/expected-changed` 這條會擋的規則。
引句:「不看父節點種類,宣告、指派、lambda 本體裡的斷言照收」
- 實跑:`var r = policy.ShouldHandle(500);`、`if (retry.ShouldRetry(3))`、`Foo(sut.ShouldSerialize(1));` 都被 `tg-call` 收回,因為頭符合 `\.Should\w*(<[^()]*>)?$`。
- 範圍 3 的清單把「Shouldly 與 FluentAssertions 的 `x.ShouldXxx(y)`」的第一個引數當期望值,而且只依 `using` 判 MSTest 與 NUnit,沒有判 Shouldly。
- r4 之前只收敘述層,這類寫在宣告、條件、引數裡的呼叫不會被收;現在不看父節點,就收進來了。
- 例:`policy.ShouldHandle(500)` 改成 `ShouldHandle(503)` 會報 `tq/expected-changed`。
- 範圍 3 對 `Should*` 開頭的頭,要求同檔有 `using Shouldly` 或 FluentAssertions 才當斷言,或限定成清單裡的具名方法。

5. 截斷筆數的算式「減清單長度」沒說是哪一份清單,事件的候選清單混了所有規則
severity: minor
blocking: 否 — 影響的是每條規則放行率的分母,實作者可能減錯而不自知。
引句:「截掉的筆數 = 事件帶的該規則」
- 候選清單是各規則混在一起、從尾端丟的。「該規則放行後候選筆數」只能減「清單裡屬於該規則的筆數」,不能減整份清單長度。
- 照字面讀的實作者可能減整份,得到負數或偏小的截掉筆數。
- 最小樣本不計截掉筆數,但分母會計。
- 建議寫成「該規則放行後候選筆數 − 清單中 `rule` 等於該規則的筆數」。

6. 範圍 3 內有一行頂格 `SEE:` 夾在巢狀條列之間,把「訊息引數的位置」切成另一串列
severity: minor
blocking: 否 — 格式問題,對判定沒有影響,但 `SEE:` 前綴只在摘要區有定義。
引句:「SEE: [[Projects/CSharp測試約束式判讀_計劃]]」
- 此行位於「NUnit 約束式…不判期望值」那條後面、「Shouldly 與 FluentAssertions…」那條前面,頂格出現在範圍 3 正文裡。
- 把連結併進該條末尾,或移到〈不做〉。

逐項驗收

- 3a(`tg-call` 收法):實跑結果如下。
  - 成立:`var ex = Assert.Throws<…>`、`Assert.All` 內層、`global::Xunit.Assert.Equal`、`NUnit.Framework.Assert.That`、泛型斷言頭、具名引數、`await` 與 `return` 位置的呼叫都收得到。
  - 成立:字串與註解裡的假呼叫不收;500 節非斷言流暢鏈輸出為 0。
  - FluentAssertions `.And.` 長串仍是平方,計劃自己已寫明。實測 8.4KB 的鏈輸出 8.7MB。
  - 另見 #2、#3、#4。
- 3b(放行率):已讀,與主線一致,無 finding。
  - `_lint_waivers_add` 寫 `origin`、`acked`(`origin == "human"` 時 `acked` 為真),`_lint_waiver_ai_unacked` 的判法與計劃「`origin` 不是 `ai` 或 `acked` 是 true」等價。缺 `origin` 的舊紀錄當人放,也與主線一致。
  - 放行檔 `key` 就是 `_tg_cand` 的 `key`,`_lint_new_guard_new` 用 `c["key"] not in waivers` 比,所以計劃用指紋去重、用放行檔當分子是對得上的。
  - `_gate_event_fit` 確實接受 `list_key` 為元組、按序丟、各記 `<鍵>_truncated`,與計劃相符。
  - 先看整段撤回、再看單條降級的先後,以及降級後改成「三條都已降級或達標」,邏輯自洽。唯一的模糊處是 #5。
  - 八成門檻的 REVISIT 另有帶日期的一行,存在。
- 3c(回退):已讀,無 finding。
  - `no_baseline` 不退的理由屬實:`_lint_new_guard` 本來就建 `{cands, start, no_baseline, error}`,`_lint_new_guard_new` 讀 `g["no_baseline"]`,退掉會 KeyError。
  - 主線 `cmd_test_guard --json` 原本沒有頂層 `no_baseline`,計劃寫「留」的理由成立。
  - `_isolated_worktree_sweep` 與 `_ISOLATED_WT_STALE_SEC` 主線有。它不看 `.lumos`,所以沒有「早退收不到」的問題。`_choice_sample_marks(samples_dir, ext)` 在選擇點那批有(`cdd0f361d` 的 `check.py`),主線沒有 `ext` 參數,計劃已標為依賴。
- 3d(NUnit 約束式移出):已讀,無殘留依賴。
  - `tg-constraint`、`NU_EQ` 在現行條款裡只剩〈審計修正紀錄〉的歷史敘述。
  - 範圍 6 的 `Is.EqualTo` 相等比對是看 `Assert.That` 整句原文,不需要約束頭取回,與「不判期望值」不衝突。
  - S5 預期值列與條款已同步。
  - 排隊計劃檔存在(`status: todo`),RETIRE-IF 與 REVISIT 完整。

4. 風險類逐類答覆

- 金流、對外送出:無。ast-grep 與 git 都在本機跑,事件寫本機帳與版控治理帳,不送出。
- 不可逆:無。放行檔是人手改、進版控,可回復;治理帳只增不刪,計劃已明講舊 `blocked`、`noted` 事件會留著。
- 守衛面:有,即 #1 到 #4。#1 是漏報,而且是 r4 為了解誤擋才收窄的新洞。#2、#3 是漏報。#4 是誤擋。`_isolated_worktree_sweep` 呼叫點在入口、前綴常數固定,沒找到新洞。
- 事件分帳(`blocked` 進版控帳、`noted` 進本機帳):主線沒有 `noted` 這個 kind,也沒有 `(lint-new, noted)` 的本機帳配對。計劃明寫是新增,沒有跟既有 `warned`、`no-baseline` 重複記。
- 子一範圍:無。

最嚴重 severity:major;blocking 共 1 條(#1)。
