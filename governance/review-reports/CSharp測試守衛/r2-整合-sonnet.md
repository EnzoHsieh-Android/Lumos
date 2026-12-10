severity: major

整合與證據席(第 2 版修訂稿,引句行已全部改成 `引句:「…」`)。我讀完 r2-delta.patch 和快照全文,並對照主線 `scripts/lumos`、`scripts/test_lumos.py`、`scripts/hooks/pre-push`,以及選擇點那批(`/Users/enzo/harness/lumos-csharp-l2b`)。交叉引用(範圍 N、S1 到 S47、〈要人裁〉一到十八、〈回退〉〈落地順序〉)都對得上。預期值表抽查的 35 個提交在六個裸倉庫都存在。w51 收窄的 41、35、39 與 15/15 在 `variants-out.txt` 重現,w17 的 88 份也對得上。

1. 綁定測試事件的 `reason` 欄位照字面做不出來,到期重看量不到

severity: major
blocking: 是 — 照字面實作,S40 的 `reason` 欄位與到期重看那行的數法做不出來,量不到任何東西。
引句:「綁定測試事件判 `unproven` 時多記一個 `reason` 欄位」
- 主線沒有叫 `unproven` 的治理帳事件。`unproven` 只是 `_run_bound_tests` 回傳的逐支判定。
- `cmd_bound_tests` 把全部 unproven 彙整成一筆 kind 為 `unfilterable` 的事件(`_bound_tests_log(repo_root, "unfilterable", sorted({r[0] for r in results}), "證不出測試真的跑過,綠不可信")`)。這一筆的 nodes 含全部結果(綠的、別的平台的)。
- 同一筆事件也由過濾能力冒煙測試產生。`_bound_tests_log(repo_root, kind, nodes, note, secs=None, calc_secs=None)` 沒有放 `reason` 的參數。
- 一次推送可能同時有 `no-trx` 和 `not-executed` 兩種,單一 `reason` 欄位放不下。事件裡也沒有平台欄位,分不出 C#。
- 到期重看「數治理帳裡 C# 綁定測試事件判 `unproven` 的 `reason`」因此量不到。
- file: `scripts/lumos:79123`、`scripts/lumos:78232`、`scripts/lumos:79070`

2. 掃描時限與整體截止時間是同一個,時限用完會讓比對記成沒跑完而擋推送

severity: major
blocking: 是 — 掃描時限用完後,推送路徑的比對會記成沒跑完而擋推送,跟「只報不擋」相反。
引句:「推送路徑用新增告警閘的截止時間(`budget_sec` 算出的那個),整批最多占比對剩下時間的一半(同 `_CHOICE_BATCH_SHARE`),剩下給逐檔」
- 掃描時限就是整個比對共用的 `deadline`,沒有替掃描後的工作留時間。
- `_tg_analyze` 在每一列(`scripts/lumos:58428`)和 `_tg_test_rules` 的每支函式(`scripts/lumos:58527`)都檢查 `_git_timeout(deadline) <= 0`,過了就丟 `TimeoutError`。
- `_lint_new_guard` 接到後設 `g["error"]="超過截止時間"`,`_lint_new_guard_new` 記成 `undone kind=guard`,block 專案就擋。
- 所以 S24 要的「時限用完、剩下的檔歸 `cs_scan_timeout`、不擋、比對在時限內結束」,做不出來。
- Kotlin、Java 的比較也會一起丟錯。
- 計劃要說明掃描要自己留一段尾巴,或掃描時限必須小於整體截止時間多少。
- file: `scripts/lumos:74279`、`scripts/lumos:47830`

3. 誠實層用路徑判測試檔、C# 比對用內容判,對同一支檔結論矛盾

severity: major
blocking: 是 — 誠實層的測試檔判法是路徑式,範圍 1 的 C# 比對是內容式,兩者對同一支檔會給出矛盾結論。
引句:「`_unseen_files` 那兩處把 `.cs` 一律當已認得扣掉的讀法要改成只扣測試檔」
- `_unseen_files` 的 `test|main` 分類來自 `_choice_is_test`,看的是路徑(`_nodehome_is_test` 與 `src/<sourceset>` 命名,`scripts/lumos:82311`)。
- 範圍 1 寫明「不看路徑」。預期值表 S1 的 stryker-net 4fa9ee790e「路徑不含 test 字樣也一樣」會被比對。
- 這種檔在誠實層會被分成 `main`,所以明明比過了還印「N 支 .cs 正式碼 … 沒比過」。
- 它剖不出時,同一支檔會同時出現在 `_unseen_files` 的 main 和 C# 自己的 `cs_unseen`,重複計。
- 這直接違反 S26「改到的 C# 測試檔全部比過時,推送前的輸出應不含『沒比過它們』」。
- 計劃沒說「測試檔」在誠實層用哪一種判法。

4. 共用選擇點掃描器要改的範圍被低估,「不另寫第二份」照字面做不出來

severity: major
blocking: 是 — 計劃低估了「共用選擇點掃描器」要改的範圍,「不另寫第二份」照字面做不出來。
引句:「`_choice_scan_batch`、`_choice_scan_each` 抽成以語言與規則設定為參數的版本」
- l2b 的 `_choice_scan_parse` 寫死選擇點語意:規則代號只認 `_CHOICE_SYNTAX_RULE`、`row_prefix`、`arid_prefix`,其餘一律 `raise _ChoiceTableBroken`。test-guard 的規則代號都會觸發它。
- 命中只讀 `metaVariables.single`,沒有 `multi`。範圍 3 要取 `argument_list` 的全部子節點(引數個數不定),單一 metavariable 取不到。
- 掃描設定走 `_choice_pack_cfg(lang)`、暫存夾前綴 `lumos-choice-`,都綁語言表。
- 逐檔失敗的原因 `bad[rel]` 是自由文字(「掃描超過 N 秒」「掃描回 rc」「輸出超過讀取上限」「記憶體超過」)。
- 範圍 8 要把它們分成 `cs_parse_error` 和 `cs_scan_timeout`,但沒有機器可讀的類別,計劃也沒說怎麼分。
- 〈落地順序〉依賴項沒列 `_choice_trx_limit_note`(範圍 10 明文用到,主線 0 筆)、`_choice_sg_run`、`_choice_sg_rss`、`_choice_pack_cfg`。
- file: `/Users/enzo/harness/lumos-csharp-l2b/scripts/lumos:83213`、`/Users/enzo/harness/lumos-csharp-l2b/scripts/lumos:83162`

5. S26 的測試情境與 `unseen` 的資料形狀跟程式不符

severity: minor
blocking: 否 — S26 的測試夾具與 `unseen` 的資料形狀會被實作者做錯,但不影響設計方向。
引句:「`_codeloop_unseen_step` 沒有新增告警閘的結果可拿時(閘沒跑、早退、例外放行),在 `_UNSEEN_BUDGET` 內自己跑一次 C# 比對」
- 預期值表 S26 的情境「專案沒宣告任何檢查工具、早退」跟程式不符。
  - `_lint_new_verdict` 先跑 `out["guard"] = _lint_new_guard(...)`,才進 `_lint_new_tools`。
  - 沒宣告工具只會讓狀態變 `no-config`,`guard` 仍有值(`scripts/lumos:47745`)。
  - 真正沒有 `guard` 的路徑是範圍兩端算不出、例外、`lv` 為 None。
- 「沒宣告測試平台 C# 的 `unseen` 照樣輸出」,擋在 `_codeloop_unseen_step` 自己的早退:`decl is None` 回 None(`scripts/lumos:88338`),推主線(`on_ml`)也回 None(`scripts/lumos:88344`)。計劃只提到 `_unseen_files` 回 None。
- `cs_unseen` 要「帶原因代碼」,但現有 cells 是 `(path, ext, kind)` 三元組,`_unseen_exts_text` 取 `f[1]` 當副檔名。`cmd_test_guard` 的 JSON 是 `{"files":[{"path","kind"}]}`。合併後的形狀沒有定義。

6. `git grep -l` 對非 ASCII 檔名會靜默漏掉測試檔

severity: minor
blocking: 否 — 非 ASCII 檔名的 C# 測試檔會被靜默丟掉,既不比對也不進 `unseen`。
引句:「再用 `git grep -l -E '<測試屬性字樣>' <版本> -- '*.cs'` 在起訖兩版篩出含測試屬性字樣、而且在改動清單裡的檔」
- 我在暫存 repo 驗證:檔名 `計算Tests.cs` 時,`git grep -l` 印出 `HEAD:"\350\250\210\347\256\227Tests.cs"`,帶版本前綴和引號跳脫。加 `-z` 才印 `HEAD:計算Tests.cs`。
- 計劃沒要求 `-z`,也沒要求去掉 `<版本>:` 前綴。`_tg_changes` 用 `--raw -z`,路徑是原字。
- 兩邊對不上時,這支檔被當成「沒有測試屬性字樣」,違反「剖不出一定報」。
- file: `scripts/lumos:58342`

7. 要改的既有測試被低估

severity: minor
blocking: 否 — 要改的既有測試被低估,實作者推送前會踩到紅燈,但改法不會被帶偏。
引句:「這會推翻兩支既有測試釘住的行為(`t_honest_tg_rb_entry_reads_src_exts` 釘 `_tg_rb_entry` 讀 `_TG_SRC_EXTS`、`t_honest_test_guard_names_unseen_cs` 釘誠實層對 `.cs` 的唸法)」
- `t_honest_test_guard_unseen_list_capped` 也用有 `[Fact]` 的 `.cs` 測試檔(`_HONEST_T0`),釘「作弊比對只看」與「另 5 支」,會跟著紅。
- `t_honest_prepush_filter_passes_unchecked` 也用 `_HONEST_T`,待確認需不需要改。
- `_tg_analyze` 回傳改四樣,會打壞共用測試輔助 `_tqg_cands`(`cands, err = ...`,約 79 處引用)。計劃只列兩個呼叫端。
- 這些都是改測試檔,要先 `lumos anchor approve`,計劃只對前兩支提了簽名。
- file: `scripts/test_lumos.py:164407`、`scripts/test_lumos.py:126530`

8. 綁定測試讀者的函式指名錯誤

severity: minor
blocking: 否 — 讀者指名錯誤,實作者會去錯的函式找。
引句:「這些讀者一起看:`_ran_evidence_check`、`_ran_evidence_re`、`_codeloop_guard_verdict`、規格閘與 `guard kill` 共用的 `_run_bound_tests`」
- 決定跳不跳過濾冒煙測試的是 `cmd_bound_tests`(`scripts/lumos:79111`),不是 `_codeloop_guard_verdict`。
- `_run_bound_tests` 只有兩個呼叫端:`_spec_gate_judge_items`(`scripts/lumos:16644`)和 `cmd_bound_tests`(`scripts/lumos:79064`)。`guard kill` 直接叫 `_kill_run`,不經它。
- 〈現況〉表同一列「`_codeloop_guard_verdict` 靠這一列」也錯。
- Kotlin、Java、Python 等其他棧不會被讀結果檔波及,這一點我確認過:`_RAN_EVIDENCE` 的其他列和 `_one` 都不動,前提是 `_ran_evidence_check` 新增的兩個參數有預設值,而計劃沒寫預設值。

9. 「兩半互不相依」跟範圍 1 的共用清單矛盾

severity: minor
blocking: 否 — 兩半「互不相依」的說法跟範圍 1 的共用清單矛盾,但各自落地時再補共用定義就行。
引句:「比對與綁定測試兩半互不相依,可以分開落地」
- 範圍 1 寫「跟範圍 10 的 `TEST_METHOD_RE` 擴充同一份清單」。
- 先落比對那半、後落綁定那半時,屬性清單要先有一個共用定義。
- 〈回退〉「`TEST_METHOD_RE` 的擴充保留」也讓比對那半的清單繼續依賴綁定那半的產物。

10. 讀結果檔多了對 `test_quality` 配套的執行期依賴,計劃沒提

severity: minor
blocking: 否 — 部署不完整時,C# 綁定測試會一律被擋,而且說明講錯原因。
引句:「用 `_choice_trx_read` 讀結果夾(單檔 `_CHOICE_MERGE_FILE_MAX` 8MB、合計 `_CHOICE_MERGE_TOTAL_MAX` 64MB,拒收 DTD、巢狀深度與結果筆數上限照它)」
- l2b 的 `_choice_trx_read` 靠 `getattr(_secev_tq(), "JUNIT_MAX_DEPTH", None)`。`test_quality` 配套載不到時整個回空,一份結果檔都讀不到(`/Users/enzo/harness/lumos-csharp-l2b/scripts/lumos:29644`)。
- 這會讓每支 C# 綁定測試判成 `no-trx` 而擋推送。以前的主控台證據不需要這個配套。
- 計劃沒提這個執行期依賴,`no-trx` 的說明文字也不會指向「配套沒部署」。

11. 擋下事件沒有規則與指紋欄位,放行比例會被重複計

severity: minor
blocking: 否 — RETIRE-IF 的放行比例會被重複計,分母失真。
引句:「新增告警閘每次擋下 C# 候選,記一筆治理帳事件(帶規則與指紋)」
- 現行事件是 `(kind, note)` 二元組,`_codeloop_lint_new_step` 寫進帳時 note 截 120 字,沒有規則與指紋欄位(`scripts/lumos:88459`)。`_gate_event` 雖有 `extra=`,但這條路徑沒用。
- 同一個候選在 pre-push、`--keep-going`、`code-loop pass` 的 mech_only 都會各記一筆。
- 「放行除以兩者合計」沒說按指紋去重。

12. `guard kill` 的已知退化沒有附回頭條件

severity: minor
blocking: 否 — 已知退化沒有按專案規則附回頭條件。
引句:「不改 `guard kill`。** 拿掉 `TreatNoTestsAsError` 後,`guard kill` 在「篩選選不到」時基準那一次結束碼是 0,會判成存活而不是沒跑到;已知限制,另案。」
- 主線的 `[kill:]` 路徑(`cmd_guard_kill`,`scripts/lumos:92519`)沒有結果檔讀法。它是這份計劃造成的新退化。
- 專案規則 4 要求承認風險時附回頭條件。〈不做〉這條沒有 `REVISIT`,到期重看清單也沒有。

13. 沒宣告 C# 測試平台的專案也可能被 ast-grep 缺席擋住

severity: minor
blocking: 否 — 沒宣告 C# 測試平台、只是倉庫裡有 `.cs` 的專案,也可能被 ast-grep 缺席擋住。
引句:「只有改動範圍裡粗篩後還剩 C# 測試檔才需要它」
- 設計刻意在沒宣告測試平台時也比 `.cs`(S26 預期值第二列)。
- 例如 Android 倉庫裡放了含 `[Test]` 字樣的 `tools/Foo.cs`:新增告警閘設 block 又沒裝 ast-grep,推送就被擋。
- 計劃沒說是否以宣告為前提。

14. 綁定測試的沒證據說明外層句子仍是「輸出裡看不到」

severity: minor
blocking: 否 — 文字會誤導,不影響判定。
引句:「這一支跑完回成功,但它自己的輸出裡看不到有跑過任何測試」
- 這是 `cmd_bound_tests` 寫死的整句(`scripts/lumos:79102`)。計劃要「說明點名結果檔」,但外層句子沒列入改動範圍,C# 會顯示「輸出裡看不到」。

**固定席圖譜判讀**
- `Systems/bound-tests-gate` 的 ★INVARIANT★(證不出跑過一律擋、`t_bound_tests_g…`)。判「不影響」:計劃明寫「換證據來源,證不出仍判沒證據」。
  - 附帶條件:第 1 條的事件欄位與第 10 條的配套依賴要先釐清,否則帳面解讀會偏。
  - 「沒 run_cmd、diff 算不出、無固定席、沒綁 → 不擋」這幾條不碰。
- `Systems/test-guard`:對 Kotlin、Java 的 `_TG_LIMITS` 與逐句釘住不變(S33),不影響;第 2 條的時限問題會讓 Kotlin 比對一起丟錯,是影響。
- `Systems/規格閘`:`_tg_rb_entry` 改收 `.kt`、`.java`,對 `.cs` 回「路徑不合法」,不影響既有紅燈版;`_spec_gate_judge_items` 對 C# 改走結果檔後,對不到測試由 `rc=1` 的 red 變成 weak,語意更準,不破壞合約。

**實務隱患類**
- 金流、對外送出、不可逆三類排除:理由成立。新增的比對與讀結果檔只讀 git 物件和自己的暫存夾。唯一的刪除是結果夾 rmtree,範圍限定在自建夾。
- 守衛面:本席的 findings 即為對它的回答,第 1 到 3 條是會直接造成誤擋或量不到的缺口。
- 資料送出與秘密:無。報告內沒有金鑰或連線字串。

依據可重驗度:工作十、十三、十九、二十二的列已標「不可重驗」,標法正確,不須再改。w17、w35、w36、w51 的列可由卷證 `evidence/` 重現。

最嚴重 severity 為 major,blocking 共 4 條(第 1、2、3、4 條)。

註:第 12 條的引句原文本身含「篩選選不到」的全形引號,為了逐字不改我沒有拿掉。要是機械收貨在這條抽錯,請告訴我要改成哪種寫法。
