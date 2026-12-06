severity: major

我只讀檔,沒有建任何暫存,所以沒有要刪的東西。選擇點那批的程式讀自 `cdd0f361d`,下面標「選擇點」的行號都指那個提交的 `scripts/lumos`。

**問 1 分層與依賴方向:大致對齊,有一處另開路(F1)。**
- 對齊:
  - 跑法照主線 `_run_bound_tests` 的 `_one` 呼叫 `_kill_run`,同時跑時經 `_BtProcs` 登記(`scripts/lumos:78684`、`78727`)。
  - 殘骸用既有 `_isolated_worktree_sweep`(`scripts/lumos:29207`)。同樣用法的先例是 `scripts/lumos:86568` 的 `lumos-ckshard-`,那是普通暫存夾,不是工作樹。
  - 記帳走既有的 `_bound_tests_log`(`scripts/lumos:78232`)。它加 `extra=None` 逐鍵寫頂層,跟 `_gate_event_build(extra=)` 同名同形(`scripts/lumos:1595`)。
  - 回傳字典加 `hints` 清單,鄰居已有同形(`scripts/lumos:26156`、`24866`)。
  - 原因碼走旁路字典,仿 `_spec_gate_judge_items` 的 `tails`(`scripts/lumos:16643`),結果元組維持六個值。
- 不對齊:F1。C# 的判定另開一條路,沒走既有的 `_ran_evidence_check`。
- ⚠ 交編排者:主線的綁定測試閘直接伸手拿 `_choice_*` 命名的選擇點私有函式。鄰居有個先例相反,`_bt_run_workers` 是從綁定測試閘抽成共用、改了中性名(`scripts/lumos`,見該函式 docstring)。代裁十二已允許借用,所以不算 finding。另外計劃沒寫「怎麼取到語言表 C# 那列」:`_choice_run_row` 不借,直接取 `_CHOICE_LANGS["csharp"]` 的寫法沒定。

**問 2 命名與格式:大致對齊。**
- 原因碼 `no-trx`、`no-match`、`no-reader`、`over-limit`、`not-executed` 是小寫連字號,跟既有的 `no-cmd`、`bad-name`、`no-config` 同形。
- 結果夾前綴常數 `_BOUND_CS_RESULT_PREFIX` 的形狀跟 `_FIX_CHECK_PREFIX` 一致(`scripts/lumos:24233`)。
- 旗標 `read_results` 跟選擇點語言表同名(選擇點 `84269`、`84297`)。
- 測試名 `t_bound_tests_cs_*` 接在既有 `t_bound_tests_*` 之下。
- 提醒文字另寫並以「提醒:」開頭,理由屬實:選擇點的 `_CHOICE_TREAT_NO_TESTS_HINT` 沒有「提醒:」(選擇點 `29578`),推送前掛鉤放行時只轉印含該詞的行。
- 不對齊:F5(說明標記的回傳寫法)。
- ⚠ 不計入:`lang` 與 `cs_reasons` 這兩個帶語言的事件欄位,治理帳裡沒有先例。我 grep 到的頂層欄位全是語言無關的,`ck` 的 `reasons` 是清單形。`lang` 值固定是 `"csharp"`,跟 `cs_` 前綴有點重複。專案沒有既有做法可對,我不判。
- ⚠ 不計入:`_RAN_EVIDENCE` 那一列的 `re` 改成「不再算證據」,但同一列留著並加旗標。鄰居遇到讀者語意不同時是另成一張表(`scripts/lumos:78365` 起的註解:`_ENV_MISSING_EVIDENCE`,理由是塞進去讀者會崩)。計劃保留這列有理由,因為 `_bound_tests_check` 靠它在不在決定跳不跳冒煙測試(`scripts/lumos:79111`)。我判不準。

**問 3 第二種做法:判定表那邊有兩處,跑一次與結果夾那邊是輕微重複。**

先答你特別問的「不借 `_ChoiceCsRun.run`」。
- 事實部分站得住。對照選擇點程式,計劃列的四個差異全部屬實:
  - 前綴寫死 `lumos-trx-`
  - `_kill_run` 不帶 `started`
  - 建構要 `(row, deadline, scratch, wt)`
  - `keep_re` 取語言表的編譯錯誤樣式
  - 另外,沒逾時一律讀結果。
- 站不住的部分是「所以只能各寫一份」。這些全是可以參數化的值,不是 choice-kill 獨有的概念。真正重複的是 `mkdtemp`、「把值為 `None` 的變數填成結果夾」那行推導式、`finally` 刪夾。「改別人的函式」是代裁範圍的理由,不是架構理由。
- 「生命週期不同」這句也偏弱:選擇點那邊也是 `finally` 刪,差別只在 `scratch` 當後備。
- 判斷:讀法、命中、說明文字這三個大塊都共用了,只剩幾行膠水重複,所以只算 minor(F3),沒到兩套並存。
- 新的判定表和說明標記:判定表有問題(F1、F2),標記寫法有小出入(F5)。

**問 4 落點:`Systems/bound-tests-gate` 對,`Systems/guard-kill` 合理,但漏了一處(F4)。**
- `Systems/bound-tests-gate`:186 行、負責推送前與 CI 跑哪些測試和合約測試閘,新判定表、原因碼、`cs_reasons` 欄位都該寫這裡。
- `Systems/guard-kill`:197 行,about_code 管 1 支檔,選擇點那批的 C# 跑法 WHY 在那裡(選擇點 `guard-kill.md:96`)。在那裡補「綁定測試閘是第二個使用者」合理。
- 漏的是範圍 2 還要改 `Systems/測試假綠形態`,它沒進 `lands_in`(F4)。

F1. C# 證據判定走兩條路,`_ran_evidence_check` 的新參數在正式路徑上沒人用
severity: major
blocking: 是 — 引入第二種做法,接手的人要猜 C# 到底由 `_ran_evidence_check` 還是判定表判
引句:「對 C# 那列直接叫判定表(要拿到紅與原因碼),其餘語言照舊經 `_ran_evidence_check`」
file: `scripts/lumos:78459`、`scripts/lumos:78778`
- 計劃一邊讓 `_ran_evidence_check` 加收方法名與已解析結果,帶 `read_results` 的列「一律交給判定表」。
- 另一邊 `results` 迴圈對 C# 直接叫判定表,因為回傳形狀 `(bool, str)` 帶不出紅與原因碼。
- `_ran_evidence_check` 現在只有 `scripts/lumos:78778` 這一個正式呼叫端(其餘呼叫在測試檔)。C# 繞過它之後,它的新分支只剩 S7 的單元測試會走到。
- 同一個判定有兩個入口,一個是活的,一個只有測試在用,日後最容易飄。
- 建議二選一:要嘛讓 `_ran_evidence_check` 的回傳能帶出紅與原因碼,所有語言走同一個縫;要嘛不碰它的簽名,C# 只走判定表。

F2. 「算不算執行過」的判準在判定表裡又寫了一遍
severity: minor
blocking: 否 — 結構是對的,但同一條規則兩份實作,會各自漂移
引句:「命中的筆算得到執行過(照 `_choice_cs_no_result` 的讀法:只綁方法名而對到兩個以上類別時要全部執行過,否則任一筆執行過)→ 綠」
file: 選擇點 `scripts/lumos:29677`(`_choice_cs_no_result`);選擇點 `29736`(`_choice_cs_judge`)
- 選擇點那批拿 `_choice_cs_no_result(...)` 回空字串當「有被執行」的唯一判準,`_choice_cs_judge` 就是這樣用。
- 計劃第 3 列自己再寫一次 all/any 邏輯,第 7 列的說明文字又呼叫 `_choice_cs_no_result` 組。
- 同一份結果可能出現兩邊不一致:表說綠,函式卻回非空,或反過來。
- 更貼鄰居的做法是第 3 列直接用 `_choice_cs_no_result(res, bound, profile)==""` 當判準,表只負責再分原因碼。

F3. 跑一次與建結果夾自己再寫一份,分工理由只站住一半
severity: minor
blocking: 否 — 重複的只是幾行膠水,讀法與比對都共用了
引句:「生命週期不同,所以各建各的」
file: 選擇點 `scripts/lumos:29791`(`_ChoiceCsRun`,`run` 約在 `29810`)
- 見上面問 3 的分析。
- ⚠ 編排者可考慮:選擇點那批還沒進主線,趁現在把「建夾、填環境變數、讀、刪」抽成帶前綴與 `started` 參數的獨立函式,兩邊都用,就沒有兩套了。這是建議,不是計劃的缺陷,所以我不升級。

F4. `lands_in` 漏掉範圍 2 要改的 `Systems/測試假綠形態`
severity: minor
blocking: 否 — 結構對,但落點清單跟實際要改的筆記對不上
引句:「`Systems/測試假綠形態` 反向型四把 C# 的證據列成 `Passed: 1`」
file: `docs/lumos-toolchain-knowledge/Systems/測試假綠形態.md`
- 專案規則是 `lands_in` 寫現況落在哪幾篇。
- 範圍 2 改了 `Systems/測試假綠形態` 的兩處現況描述,但 `lands_in` 只列 `Systems/bound-tests-gate` 與 `Systems/guard-kill`。
- `Verification/…` 與 `Projects/消費專案接入靜默失效_計劃` 是歷史紀錄,不必進。

F5. 規格閘的新標記分支,回傳寫法跟鄰居的 `撞名:` 不同
severity: minor
blocking: 否 — 照 `_NAME_COLLISION_TAG` 的做法,只差回傳格式
引句:「C# 判定表給的說明前面加一個固定標記(名字照實作定,照 `_NAME_COLLISION_TAG` 的寫法)」
file: `scripts/lumos:16598`
- 鄰居的做法是 `detail` 以 `撞名:` 開頭就整段原樣回,`return "weak", str(detail)`。
- 計劃寫的是看到新標記後回「弱證據:」接那段說明,多加了一層前綴,跟鄰居不一樣。
- 這個函式裡的弱證據句子本來就混著有無「弱證據:」前綴,所以也可能是鄰居本身不一致。我標 minor,請編排者決定要統一成哪種。

不對齊共 5 條,其中 major 1 條
