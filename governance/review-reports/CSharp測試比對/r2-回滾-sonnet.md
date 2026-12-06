severity: major

我只審〈回退〉與退場這個鏡頭,其餘各節沒有另外逐段審。程式現況我用 Read、Grep 和唯讀 git 對過。

1. RETIRE-IF 的「修掉」從彙總事件量不到
severity: major
blocking: 是 — 不改,實作者照字面寫出來的事件讀不出「修掉」,放行比例會被系統性高估,12 週到期時撤回判斷建立在偏誤的分母上。
引句:「新增告警閘每跑一次而比對有 C# 結果(有 C# 候選、提醒或 `unseen` 任一筆)」
- 「修掉」的定義是同分支之後還有推送,且該推送的彙總事件 `fp` 清單不再出現同指紋。
- 候選修好之後,那次推送若 C# 全乾淨(沒候選、沒提醒、沒 `unseen`),照上面這句就不記事件。這個最典型的「修掉」沒有帳,只能算成「不在」,不能算「修掉」。
- 放行比例是放行除以放行加修掉,所以分母偏小,比例偏高。
- `tq/unparsable` 改以「之後同路徑不再出現」判,同一個洞。
- 「同分支」沒有欄位可判。事件的 `extra` 只列了 `scope`、`range_start`、`range_end`、筆數與清單。
- `_gate_event_build` 刻意不寫 `branch`,只在傳了 `ref` 時才有,這份沒說要傳。
- 〈回退〉與 RETIRE-IF 都寫「block 與 warn 的專案分開算」,但事件沒有模式欄位,也沒有「這筆是擋下還是只印」的旗標。
- off、warn 專案的候選在事件裡和 block 專案長得一樣。「被擋下的」分母算不出來。
- file: `scripts/lumos:1595-1624`(`_gate_event_build` 的 `ref` 與 `branch` 註解)
- file: `scripts/lumos:1850-1895`(沒有 `docs/` 的 repo 回 None、不寫帳。這種專案在 RETIRE-IF 的資料裡不存在,但〈回退〉和 RETIRE-IF 都沒提這一點。)

2. 各類到期重看要數的分項,事件裡沒有
severity: major
blocking: 是 — 〈只提醒的類別到期重看〉與 RETIRE-IF 都寫「讀事件、不重跑」,但要數的欄位不在事件裡,實作會被迫重跑,而重跑依賴的提交可能已不可達。
引句:「到期那天讀接上的 C# 專案整本版控治理帳裡新增告警閘的 C# 彙總事件」
- 事件只帶 `rule`+`fp`(雜湊)清單與筆數。
- 到期重看各行要數的東西,事件都沒有。這些欄位只存在於 `--json`:
  - `unseen` 的 `detail`
  - `tq/unparsable` 的 `why`
  - 期望值候選的 `framework`
  - `tq/not-run-tfm` 的 `symbols`
  - `stats.helper_assert_methods_changed`
  - `notes_hidden_a`
- 「抽至多 20 筆看後續提交有沒有動到那支測試」需要檔案路徑,事件只有雜湊。
- 〈只提醒的類別到期重看〉的出路是「對那一段範圍單獨跑 `lumos test-guard --diff <range_start>..<range_end>`」。
- feature 分支 rebase、squash 合併後,`range_end`(和分岔點)那批提交在消費專案本機不保證還在。到期時重跑不出東西,量法就落空。
- 若 C# 這段已被回退,到期時也沒有程式可重跑。

3. `guard-run` 寫進版控帳,和既有的帳分流政策衝突,計劃沒討論
severity: major
blocking: 是 — 不改,每次純提醒、乾淨的例行推送都會改動被追蹤的帳檔,和專案自己立的「例行不動版控檔」原則牴觸,回退後這些事件永遠留在每個消費專案的版控史裡。
引句:「`(lint-new, guard-run)` 不在清單裡,所以記版控治理帳(跟既有閘事件同帳),不是本機帳」
- 計劃只當現況推論,沒有論證為什麼該進版控帳。
- 主線註解寫明:檢查自動跑出來的例行觀察進被忽略的本機帳,讓例行的提交、推送之後版控檔一個位元組都不動。
- 目前 `_codeloop_lint_new_step` 在正常通過時不記事件,只有例外種類(fail-open、skipped、warned 等)才記。
- 這份新增一個每次有 C# 提醒就寫的例行事件,而且擋下與只提醒都記。每次推送至多 3 筆,每筆可到 4096 位元組。
- 這是例行觀察,不是主動決定或擋人。分流原則是「分錯只會偏吵」。要進版控帳是因為量測要跨機器讀,這個理由計劃沒寫。
- 回退只能說「舊事件留著」,而這些事件沒有讀者,只會留下噪音。
- ⚠ 「推送後工作樹的帳檔變髒」會不會觸發 `pitfalls-lint-adapter` 的「git status 空才算座標對齊」降級,我沒有驗證,請編排者查。
- file: `scripts/lumos:1627-1650`(`_GOV_LOCAL_PAIRS` 與分流註解)
- file: `scripts/lumos:88456-88460`(`_codeloop_lint_new_step` 現在只記例外種類)
- 帳的簿記豁免(留痕失效豁免)是另一回事,見 `Systems/pitfalls-code-loop.md:51`,那條不影響結論。

4. 〈回退〉第 1、4 步與共用件去留表互相矛盾,照做會留下一支紅測試
severity: major
blocking: 是 — 照〈回退〉做完,`t_lint_new_test_guard_failure_blocks` 在回退後翻紅,推送前的閘被擋。
引句:「`t_honest_test_guard_names_unseen_cs`、`t_lint_new_test_guard_failure_blocks` 改回(改測試檔先 `lumos anchor approve`)」
- 範圍 9 把 `_lint_new_guard` 改成呼叫 `_tg_analyze_full`,測試因此要改成替換 `_tg_analyze_full`。回退第 4 步要把它改回替換 `_tg_analyze`。
- 回退第 1 步只說拿掉 `_tg_analyze_full` 的 C# 那幾樣,留下 `_tg_analyze_full` 本身。
- 共用件去留表說「`--json` 頂層 `notes` 與 `stats` 留」,所以 `cmd_test_guard` 要繼續用 `_tg_analyze_full`。
- 去留表對 `_lint_new_guard` 只寫「結果的新鍵退」。
- 哪一步把 `_lint_new_guard` 的呼叫從 `_tg_analyze_full` 改回 `_tg_analyze`,全篇沒寫。
- `_tg_analyze` 是 `_tg_analyze_full` 的薄包裝(範圍 9),`_lint_new_guard` 若仍呼叫後者,測試把 `_tg_analyze` 換成丟例外的假函式就打不到。
- 該測試斷言「比對出錯就擋」,會回報沒擋而翻紅。

5. 放行檔清理靠未核對的欄位篩選,而且「同一個提交」做不到
severity: minor
blocking: 否 — 影響只限於「同一筆改動重現時被舊放行預先放掉」,而且步驟是人手改。
引句:(四)這個檔要進版本控制,跟回退同一個提交。
- `.lumos/lint-waivers.json` 在各消費專案的 repo 裡,回退提交在工具鏈 repo,兩者不可能同一個提交。
- 篩選條件「規則 `tq/` 開頭、副檔名 `.cs`」靠放行條目的 `rule` 與 `file` 欄位。
- 這兩欄由放行指令的 `--rule`、`--file` 帶入,可以省略,工具也不核對。
- `_lint_waive_origin` 的提示字面就是「未核對」,`_lint_waivers_add` 對省略的欄位存空字串。
- 沒帶 `--rule` 或 `--file` 的 C# 放行,篩選會漏。
- 「重開或升回擋之前必清」沒有任何機械檢查。
- AI 放的、尚未被人看過的放行,在回退後仍會被 doctor 與推送小結一直列出,直到人處理。回退步驟沒提。
- file: `scripts/lumos:46266-46317`
- file: `scripts/lumos:47536-47553`

6. 「逐規則算」與「整個撤回」之間沒說誰觸發
severity: minor
blocking: 否 — 到期時由人判,但門檻字面有兩種讀法,不同的人會裁出不同結果。
引句:就照〈回退〉比對那一半的逐項清單把 C# 這一段整個撤回
- 放行比例逐規則算,四條擋規則各一個比例,`tq/unparsable` 另算、不併進撤回判斷。
- 撤回條件只說「比例超過八成」,沒說是任一條規則、全部規則,還是有量到的規則平均。
- 單一規則超標時,〈回退〉明明有「只退某一類」的路。RETIRE-IF 卻把結果寫成整個撤回。
- RETIRE-IF 那一行本身在回退時怎麼處理,第 9 步沒列。它不是 REVISIT,不能加 `[closed:]`。

已讀、無 finding 的項目:
- 回退第 9 步的行數:甲 13 行、乙 5 行、丙 1 行,合計 19 行,和全文 REVISIT 計數一致。
- `[closed:日期 理由]` 的寫法與主線 `_REVISIT_CLOSED_RE` 相符。
- 回退第 1、2、3 步點名的函式、常數、測試名都在主線存在。已核對:`_unseen_guard_lines`、`_cl_say_unseen`、`_cl_say_lint_ok`、`_cl_say_lint_guard_notes`、`_cl_say_lint_block`、`_cl_ok_forward_re`、`HELP_WHEN`、`_TG_LIMITS`、`_TG_WHY`、`_lint_new_clean_stale`、`_unseen_files`、`_codeloop_unseen_step`、`_tg_rb_entry`、`_nodehome_cat_blobs_capped`、`_nodehome_cat_sizes`、`_notelines_parse_hunks`、`t_honest_*`、`t_tq_guard_cli_contract`。
- `lint-new` 已在 `_KNOWN_GATES`。
- 讀 `lint-new` 事件的 `_lint_new_kind_counts` 只數固定種類,不會被 `guard-run` 擾動。
- `scope` 欄位的其他讀者只比對 `choice-kill` 與 `kt-situation`,不碰 `csharp`。

風險類逐類:
- **金流:** 無。只讀 git 物件與寫暫存夾。排除理由成立。
- **對外送出:** 無。排除理由成立。
- **不可逆:** 排除理由不完全成立。計劃寫「唯一的永久寫入是版控治理帳」是對的,但「不影響任何判定」只對現有讀者成立。前述第 3 點的例行寫入量與帳分流原則的衝突沒有被討論。
- **守衛面(新增告警閘、推送前閘):**
  - 工具缺或回傳碼 ≥2 只報不擋,有明說,也有 REVISIT 追蹤。
  - 回退後 Kotlin 的 `--json` 形狀由 S30 釘住,這點成立。
  - 第 4 點的測試紅燈屬於這一類。
- **兄弟計劃依賴:**
  - `CSharp測試屬性共用清單_計劃` 的 RETIRE-IF 已寫明「比對退回時這份不撤」。
  - 它的 S5 與 REVISIT(綁 `sgconfig.yml`)和這份〈回退〉第 5 步對得上。
  - 〈對不上〉最後一段留的 S5 字面差異是編排者待決,不在我的鏡頭內。

圖譜節點:
- `Systems/test-guard`、`Systems/test-quality-cli`、`Systems/pitfalls-lint-adapter`、`Systems/規格閘` 的 KEY 行與合約,沒有被這份〈回退〉破壞。
- `Systems/pitfalls-code-loop` 的簿記帳豁免(`pitfalls-code-loop.md:51`)與 `guard-run` 寫帳相容:帳檔提交不讓留痕失效。這條不影響上面的結論。
- 「不影響」的依據是:這幾篇節點描述的行為,這份計劃的回退步驟都沒有改到。

子一範圍:無。

最嚴重 severity:major,blocking 共 4 條(第 1、2、3、4 點)。
