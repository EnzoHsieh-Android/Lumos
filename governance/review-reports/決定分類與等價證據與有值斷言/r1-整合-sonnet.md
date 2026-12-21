severity: major

我把規格的每一節都讀完了,聲稱的程式現況也用 Grep/Read 對過一遍。`scripts/lumos` 與 `scripts/test_lumos.py` 的行號取自目前工作樹,C# 那份計劃取自 `/Users/enzo/orca/workspaces/lumos-toolchain/pinniped`。已讀無 finding 的節:〈白話〉、〈用詞〉、〈回退〉、〈天花板〉、〈不做〉。其中「重跑 12-17 實驗」那條放進 #1 一併處理。

## 範圍一:決定分類(`spec-origin`)

**1. 推翻 12-17 已有人裁的決策 d1,卻沒走翻案、沒列出所有讀「前五個」的地方**
severity: major
blocking: 是(同一個設計在三處自相矛盾,接手者無從照做)
引句:「不照固定類別順序排,是因為 12-17 的實驗顯示 AI 自己寫的順序有用」
引句:「重跑 12-17 那六個功能的實驗來量新提示的效果」
- `Projects/沒講定的決定改成直接列_計劃` 的 `decisions: d1`(valid: true)寫的是「取它寫的前五個先問;不換成會排序的原型」。
  - 它的 `why_chosen` 寫明:「要翻案只能另外出一批新功能重跑」。
  - 本規格改了挑題順序(類別先佔名額),又在〈不做〉裡明講不重跑實驗。
  - 全文沒提 d1,也沒有 `lumos decision-add` 取代它的步驟。
  - 依 CLAUDE.md,`decisions:` 有挑戰程式碼的效力,所以這不是補充,是翻案。
- 既有計劃 S6 綁著「先問那位 AI 寫的前五個」:`[test:t_spec_decisions_merged]`、`[test:t_spec_decisions_units_view]`。這兩支測試的新預期、舊計劃 S6 該標撤除還是修訂,規格都沒說。
- 規格〈範圍〉6 只列「設計審子手冊〈動工前:哪些細節是人說的〉講六類」。以下仍把舊做法寫成現況的地方都沒列進範圍:
  - file: `skills/lumos-project-notes/commands/05-設計審查迴圈.md:85`:「它寫的前五個就是先問人的題」。
  - file: `skills/lumos-project-notes/commands/05-設計審查迴圈.md:93`:「不要叫它排優先順序(這句提示量過,改了數字就不算數)」,與新提示要求逐類掃描直接衝突。
  - file: `skills/lumos-project-notes/commands/05-設計審查迴圈.md:95`:「先問它寫的前五個決定」。
  - file: `skills/lumos-project-notes/commands/05-設計審查迴圈.md` 的〈一次問五題的代價〉那一條,數字量的是舊提示。
  - file: `scripts/lumos:21322`:註解「這兩句跟實驗用的一字不差」。
  - file: `scripts/lumos:21611`、`scripts/lumos:21683`:docstring「照那位 AI 寫的順序,不另外排」。
  - file: `scripts/lumos:21502`:錯誤訊息「不是一個 JSON 陣列」,新格式是物件。
  - file: `scripts/lumos:108345`:`HELP_WHEN["spec-origin"]`。
  - file: `docs/指令參考.md:69`、`docs/command-reference.md:69`。
  - file: `skills/lumos-project-notes/commands/INDEX.md:21`。
  - file: `skills/lumos-design-loop/SKILL.md:14`。
- 〈不做〉說「在它的計劃與這份都寫明」數字不再適用,但〈範圍〉沒有「改 `沖講定的決定改成直接列_計劃`」那一項,也沒有改 `Verification/沒講定的決定改成直接列_2026-12-17` 的步驟。三個月後接手的人會看到 05 手冊說「量過」,規格卻說沒量。

**2. `_sd_unanswered` 的新挑法輸入沒定義,也沒有任何條款綁它**
severity: major
blocking: 是
引句:「只排還沒有人回答過的決定:人答過的不占類別名額」
- 規格要 `_sd_unanswered`(`scripts/lumos:21601`)的「問過」改用同一套挑法。
- 現行函式取動工前那份的前五個,不扣掉已回答的,之後才用 `i not in said` 篩。
- 若新挑法照「只排沒人回答的」算,人答完一題,類別名額就重排,「當時真的問過的五題」算不回來。於是已回答者被補位進前五,「還沒有人確認」那段與推送前提醒的對象會和當初出材料時問的不一致。
- 若改成對全部列重算,又和〈範圍〉1 的「只排沒人回答」不是同一套,規格自己說的「不然兩邊對不上」就成立不了。
- S1 到 S14 沒有任何一條涵蓋 `unconfirmed`、`_sd_unanswered` 或寫完後材料的 `left`(`scripts/lumos:21423`、`scripts/lumos:21744`)。

## 範圍三:有值斷言規則與「只報不擋」

**3. 「照主人原話是只報不擋」的出處不實,且這條會牽出一整套新機制**
severity: major
blocking: 是
引句:「這份照主人原話是只報不擋」
引句:「Q1 是概括同意,具體做法(下一節)全部是 AI 補的。」
- 規格自己承認 Q1 原話只有「四件都做」,「只報不擋」來自協調者轉的派工詞。
- 同一句派工詞還寫「照現有 tq 規則的告警等級慣例」。
- 現有 tq 規則沒有逐規則的告警等級,候選一律進新增告警、block 模式就擋:`_TG_REPORT_ONLY` 在 `scripts/lumos` 不存在,`_lint_new_guard_new`(`scripts/lumos:55932`)也不分規則。
- 所以派工詞前後兩半互相矛盾。規格選了新建逐規則機制,卻列在「AI 補的決定」第 15 點,寫成主人原話,沒寫不選的替代做法(照慣例擋、放行附理由)與代價。
- 這個選擇是承重的,見 #4、#5:兩份計劃撞同一個規則 id、六處讀者要改,全因為它。

**4. 與 C# 測試防竄改那份撞同一個規則 id,擋放相反,「後合的照它改」會讓其中一份翻面**
severity: major
blocking: 是
引句:「兩份先合進主線的那份決定擋不擋,後合的那份照它改」
- file: `pinniped/docs/lumos-toolchain-knowledge/Projects/CSharp測試比對第二版_計劃.md:82`:`tq/presence-only` 是「C# 專用;Kotlin 另案」。
- file: 同上 `:103`:「逐規則『只提醒不擋』的分級…這份刻意不加」。
- file: 同上 `:254`:「C# 候選跟 Kotlin 同一級…不另做只提醒一級」。
- file: 同上 `:92`:`_TG_WHY` 的 `tq/presence-only` 只有一條共用說明,`_TG_WHY_CS` 只放另五條。
- 結果:
  - `_TG_REPORT_ONLY` 以規則 id 為鍵,分不出語言。
  - C# 先合,本規格被迫改成會擋,與派工詞「只報不擋」衝突。
  - 本規格先合,C# 那份的 S21(「block 模式應擋下」)和決定 2 就成立不了。
- 兩份還同時改 `_TG_SINGLE_VERSION_RULES`、`_TG_WHY`、`_TG_LIMITS`,以及 test-quality-standard「抓不到」的逐字同步(S13)。規格只寫「rebase、保留對方的內容」,沒有任何條款釘住共用部分。
- 依據表那列引的是「另一個工作樹裡尚未提交的」計劃,沒有穩定路徑可查,三個月後會失效。

**5. 「提醒」要經過的讀者沒有逐個列出,有一條現行路徑會讓只報不擋的候選照樣擋人**
severity: major
blocking: 是
引句:「把這類候選另放、不算進要擋的新增告警」
目前已知會碰到、規格沒點名的地方:
- file: `scripts/lumos:55937`:`if g["cands"] and werr:` 在扣掉放行之前就設 `waiver_err`。放行檔壞掉時,只有 `tq/presence-only` 的推送也會被擋,和「只報不擋」衝突。
- file: `scripts/lumos:55905`、`scripts/lumos:55909`:`guard_hard = bool(guard_new)` 與 `out["new"]` 的合併。提醒另放後,`_lint_new_classify` 的 `autopass`、`status` 判斷要怎麼走,規格沒說。
- file: `scripts/lumos:107764`:`_cl_say_lint_guard_notes`。其註解寫明 pre-push 在放行路徑「只轉印含『提醒』等字的行」。
  - 提醒若照候選慣例印「檔:行 [規則] 訊息」「該確認」「放行指令」三行,後兩行在放行路徑會被吞掉。
  - 使用者拿不到放行指紋,而規格〈實務隱患〉說「放行附理由」。
- file: `scripts/lumos:55768`:`_lint_new_block_bits` 的「其中 N 條是作弊候選」、`_lint_new_wt_json`(`scripts/lumos:52613`)與 `_lint_new_cli_items`(`scripts/lumos:51779`)的 `--json` 欄位。提醒要不要出現在這些輸出裡,規格沒寫,`lumos lint-new --json` 的消費者(掛鉤)讀不到。
- file: `docs/指令參考.md:187`、`docs/command-reference.md:187`:`lint_new.gate` 一欄寫「也管測試防竄改比對的候選」,沒講有一條規則不受 block 影響。
- S11 只驗新增告警閘放行與 `lumos test-guard` 離開碼兩條,上面這些沒有條款。

**9. `tool_mark` 的資料來源沒定義,而 `lint-waive choice:` 這條路現在根本不碰判讀帳**
severity: major
blocking: 是
引句:「放行時把當下工具的標記(等價、未決、第 1 到 3 層、還沒判讀)另存一欄 `tool_mark`」
- file: `scripts/lumos:104588`:`_choice_waive_target` 只算選擇點本身(`_choice_compute`),不讀治理帳,也不讀 `governance/choice-layers/` 判讀檔。
- 要判「未決」,得讀帳上最後一筆 layer 事件、判讀檔、那份判讀檔有沒有 `tried`。這需要 `_choice_layer_state(ent, new_sha, ctx)`(`scripts/lumos:101583`)和 `_choice_layer_ctx_here`,放行路徑目前沒有。
- 規格沒說:
  - 在 `cmd_lint_waive` 的哪一步算。
  - 帳讀不了、判讀檔讀不到時 `tool_mark` 寫什麼。
  - 放行有 `--diff` 時用哪個版本的帳。
- S8 只驗輸出字樣,驗不到這幾條。
- `_lint_waivers_add` 的簽章也要改(`scripts/lumos:55679`),規格有提;但 `_lint_waive_clause` 走 `_lint_waivers_add_many` 的整條放行路徑沒有說明。

## 範圍二、四到六:較輕的接線與同步缺漏

**6. 03 手冊既有那句「會擋五種敷衍寫法」沒列進範圍,而且有測試釘著**
severity: minor
blocking: 否(動手時紅燈會馬上指出,不會漏到上線)
引句:「措辭規範,由文件同步測試與人看守」
- file: `skills/lumos-project-notes/commands/03-寫回圖譜.md:39`:「test-guard 會擋五種敷衍寫法…(`tq/dangling-assert`…`tq/conditional-assert`)」。
- file: `scripts/test_lumos.py:140036` 與 `:140066`:用正則與改壞對照釘著「會擋五種敷衍寫法」。
- 規格〈範圍〉5 只說「加一條」派工措辭到同一節,沒說這句要不要改成「擋五種、另提醒一種」。
- 沒改:03 與新規則自相矛盾。
- 改成「六種」:`t_test_signal_docs_wired` 紅。
- 「由文件同步測試看守」也不成立:沒有任何測試綁新加的那一條措辭。

**7. 〈統計〉要改的數沒有逐項列出,測試裡寫死的數也沒有綁條款**
severity: minor
blocking: 否
引句:「〈統計〉照改並同步測試裡寫死的數字」
- TEST-44 級 B、情境形狀類(照 TEST-43),會動的數:
  - 總列數 540 到 541。
  - 各主題 TEST 43 到 44。
  - 各級(含字母)B 233 到 234。
  - 各級(第一字母)B 203 到 204。
  - 級的組合「B 184」到 185。
  - 情境「形狀類 433」到 434。
  - 逐列查證 539 到 540(若來源欄補〔查證〕)。
- file: `skills/kotlin-idioms/checks-catalog.md:1642`:總列數後面那串「2026-12-20 新增 1 列:TEST-43」要補一筆。
- file: `scripts/test_lumos.py:146209` 起的 `_KT_STATS_LINES` 要同步改。
- file: `scripts/test_lumos.py:145893` 的 `want` 字典要加 `TEST-44`。
- S13 只綁 `t_tq_catalog_rows_wired` 與 `t_tq_guard_cli_contract`,沒綁統計測試。三個月後接手的人只看規格,不知道要動這七個數。

**8. 實作範本 §5 那一句的改寫會踩另一份計劃的測試**
severity: minor
blocking: 否
引句:「並改實作派工範本那一句;不新增指令或掃描」
- file: `scripts/test_lumos.py:194464`:`t_sgfix_impl_template_has_spec_gate_stop` 用 `p1.find("→ 實作")` 檢查 spec-gate 排在實作之前。
- 若照「→ 實作 → 綠」整句換掉,`→ 實作` 消失,該測試判紅。
- 規格沒有要求改寫時保留「→ 實作」。
- 〈範圍〉5 還要「附論文數字」(171/286、9/285)。依據表自己承認這是「調研報告引 @ada95ftw 的轉述」,不是逐字讀過的原文,不該寫進手冊。

**10. 未決的顯示牽到的讀者比規格列的多**
severity: minor
blocking: 否
引句:「只改它的處理建議那一句,講清楚未決的不建議放行」
- file: `scripts/lumos:97530`:`_CHOICE_INFECT_L4` 會在第 4 層那行另接「觀測到兩版的值不同,放行前確認差異真的看不到」等句。
  - 同一行會同時出現「未決(不建議放行)」與「放行前確認…」,措辭互相拉扯。
  - 規格沒說兩者怎麼合。
- file: `scripts/lumos:104527`:推送閘子原因示例行「第 4 層附理由」。未決那筆沒有 `tried`,示例行該印什麼,規格沒說。
- file: `scripts/lumos:101607`:`_choice_layer_text` 是 choice-points、推送閘共用的字樣函式,新字樣應改在這裡一處。規格卻散寫成「choice-points 存活那一段」「〈要人處理的〉」「`situation-rule --point`」「推送閘建議」四處,容易漏。

**11. 〈RETIRE-IF〉與〈REVISIT〉的度量沒有資料來源**
severity: minor
blocking: 否
引句:「連續 12 週零命中,評估拿掉」
- 第 3 件要數「提醒累計 20 筆」和「12 週零命中」。規格設計的提醒只印、不寫治理帳,`lumos test-guard` 也不留紀錄,2027-03-31 的 REVISIT 沒有東西可數。
- file: `scripts/lumos:56378`:新增告警閘已有先例,把非計數的提醒寫成 `uncovered`、`suppressed-new` 事件留帳。
- 第 1 件要比「人回答過的題裡來自六類的『另有說法』比例」。規格沒說回答紀錄(`--answer` 寫回計劃的那一行)會帶類別,數不出來。

最嚴重 severity: major;blocking 共 6 條(#1、#2、#3、#4、#5、#9),minor(blocking 否)5 條(#6、#7、#8、#10、#11)。
