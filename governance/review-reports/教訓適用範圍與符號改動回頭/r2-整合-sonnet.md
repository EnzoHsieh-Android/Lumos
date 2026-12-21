severity: major

鏡頭是整合與知識同步。我讀完 r2-snapshot 全文與差異檔,並用 `grep` 和 `sed` 對 `scripts/lumos`、`scripts/hooks/` 底下的記憶清掃檔、`scripts/test_lumos.py`、範本與技能文件逐項查證。我只讀了 repo,沒有寫檔,也沒有帶 LUMOS_SKIP_*。

先講結論:設計引用的函式、常數、指令參數大多真的存在,〈範圍〉4 與〈範圍〉9 列的文件位置也都找得到。問題出在「還有哪些地方列舉了全部的鍵、種類、開關,設計卻沒點名」。

1. 合法的 `when-changed` 會被提交時的「條件寫錯」檢查擋下,因為設計只說要改 `_probe_lines`。
severity: major
blocking: 是 — 實作者照字面做,新鍵在提交時就被擋,功能上不了線。
- 位置:〈做法〉5〈條件鍵表分兩張〉。
- 引句:「REVISIT 的解析(`_probe_lines`)傳新表」
- 問題:設計只說 `_probe_lines` 傳新表,但 `_probe_parse` 還有別的 REVISIT 呼叫端,設計都沒點名。
- 查證:
  - file: `scripts/lumos:63925`。`_ns_revisit_cond_viol` 是提交時「條件寫錯」的擋,它呼叫 `_probe_parse(rest)`,不帶參數。
  - file: `scripts/lumos:75077-75090`。`_probe_parse` 要經過 `_probe_check_value` 才到 `_probe_value_err`,設計沒提 `_probe_check_value` 要多收參數。
  - file: `scripts/lumos:75015`。`_probe_value_err` 在鍵不在 `_PROBE_KEYS` 時回「不認得的條件鍵」。
  - file: `scripts/lumos:74958` 與 `scripts/lumos:79496` 也是 `_probe_parse` 的呼叫端。
  - 預設值選舊表,新鍵在提交時被擋。預設值選新表,`_slot_retire_err` 會變成接受 `retire:when-changed`(`scripts/lumos:5648` 也走 `_probe_check_value`),反過來違反 S6。
  - 設計必須指定預設表,並逐一列出要傳參數的呼叫端。

2. 新發現種類 `changed` 沒有被加進種類總表,`drift scan` 與 `drift ack` 的路徑也沒交代。
severity: major
blocking: 是 — S12 的「scan 種類寫 changed」與「ack 照既有能扣」照字面做不出來。
- 位置:〈做法〉5〈推送判定〉與〈drift scan〉。
- 引句:「成立的 changed 行照列(種類寫 changed)、判不了照列」
- 引句:「`drift ack` 的表態照既有能扣」
- 問題:設計只列了 `_DRIFT_KIND_NAMES` 要加 changed,其他列舉種類的地方都沒提。
- 查證:
  - file: `scripts/lumos:74237`。`_DRIFT_KINDS` 沒有 changed,`_DRIFT_SCAN_KINDS` 由它推出。
  - file: `scripts/lumos:109934`。`drift ack --kind` 的 `choices=_DRIFT_KINDS`,沒加就是 argparse 拒收。
  - file: `scripts/lumos:76663`。`_drift_ack_args_err` 同樣用 `_DRIFT_KINDS` 驗證。
  - file: `scripts/lumos:79054-79058`。scan 的計數與逐種類輸出走 `_DRIFT_SCAN_KINDS`。
  - file: `scripts/lumos:75939`。`_drift_probe_scan` 的 `kind` 是整支寫死的 `"probe"`,scan 目前只會把 when-changed 成立的行列成 `[probe]`。
  - file: `scripts/lumos:77107`。`probe` 的修法提示是「條件成立了就把待辦做掉」,對 when-changed 是誤導。
  - 設計要求 scan 種類寫 changed,卻沒寫 `_drift_probe_scan` 要怎麼把含 changed 的行分流,而這是 r2 改寫後才出現的新缺口。
  - r1 版本明講「scan 對這種行列的種類是 probe」,r2 改成 changed,但沒配上程式面的改動清單。

3. 〈範圍〉9 宣稱「條件鍵清單出現的每一處」,實際漏了好幾處列舉。
severity: minor
blocking: 否 — 只造成文件過期,行為不受影響。
- 位置:〈範圍〉4 與〈範圍〉9。
- 引句:「條件鍵清單出現的每一處加 `when-changed`」
- 查證,設計沒點名的地方:
  - file: `docs/指令參考.md:190-192` 與 `docs/command-reference.md:190-192`。這兩處的設定表逐項列出 `note_shape.tag_hints`、`wording`、`close_summary`,新開關 `note_shape.lesson_hints` 沒列入。
  - file: `docs/指令參考.md:99` 與 `docs/command-reference.md:99`。`drift fix` 寫「c1–c6、count」,沒有 changed。
  - file: `scripts/lumos:109940` 與 `scripts/lumos:109943`。`drift fix` 的 help 與 `--kind` help 寫「c1 到 c6、count;要改之前那篇要在版控裡而且乾淨」,changed 例外沒寫。設計只說「`--kind` 的說明字串加 changed」,沒提 `drift fix` 本身的 help,也沒提 `--dry-run` 的 help。
  - file: `skills/lumos-project-notes/commands/04-自檢與健康.md:13` 與 `skills/lumos-project-notes/commands/04-自檢與健康.md:15`。第 13 行寫「七種狀態一致檢查(c1–c7…)、條件式回頭條件(probe)」,第 15 行寫 `<c1..c6 或 count>`。
  - file: `skills/lumos-project-notes/reference.md:403`。「可以寫多次」的鍵清單沒有 `[不適用:]`,「其他鍵寫兩次算寫錯」變成不實。
  - file: `skills/lumos-project-notes/reference.md:405`。「鍵的意思」沒有 `[不適用:]`。
  - file: `skills/lumos-project-notes/SKILL.md:90`。寫「五種鍵怎麼選」,changed 加入後是六種,設計只說要改這一段的鍵清單,沒提這個數字。
  - 目前沒有測試把設定表或這些清單釘住,漏了也不會紅,三個月後只能靠人發現。

4. 設計對範本的描述與範本現況不符,提醒字句會叫作者寫範本沒列的鍵。
severity: minor
blocking: 否 — 屬措辭不一致,提醒本身仍可運作。
- 位置:〈為什麼〉與〈範圍〉4。
- 引句:「PITFALL 本來就有選填的 `[觸發:]`(什麼情況會踩到)與 `[applies:]`(哪個路徑或模組)」
- 問題:範本單一來源的 PITFALL 列常用選填只有 `[觸發:]` `[修法:]` `[影響:]` `[同族:]`,沒有 `[applies:]`。
- 查證:
  - file: `scripts/templates/graph-discipline.md:44`。
  - `[applies:]` 在 WHY、RULE、FACT 三列有。
  - 〈範圍〉4 只讓 PITFALL 列加 `[不適用:]`,沒補 `[applies:]`。
  - 〈範圍〉2 對 RULE 行也會提醒寫 `[不適用:]`,但範本 RULE 列同樣不列這個鍵。
  - 提醒字句與範本單一來源出現「提醒叫你寫的鍵,範本沒列」。
  - 〈範圍〉4 也沒說範本表下新增那一句會不會被 `t_slots_single_table` ④ 的「範本出現的鍵都要在 `_SLOT_KEYS`」撞到。`不適用` 會在實作時加進 `_SLOT_KEYS`,所以實際不會紅。

5. 字表一致守衛只釘常數,不釘比對邏輯,而且字表的形狀沒定義。
severity: minor
blocking: 否 — 只有提醒範圍可能分歧,不影響擋或放。
- 位置:〈做法〉1 與 S5。
- 引句:「記憶清掃那支檔抄一份逐字相同(那支檔不 import 主程式),由守衛測試比對兩份相同(條款 S5)」
- 問題:
  - 動作字表是文字描述的規則:動詞、中間詞、名詞三段,外加「前面 4 個字以內有禁止字不算」、不分大小寫、`skip` 要整字。這不是單一常數,實作會是常數加比對函式。
  - S5 只比「字表或真 bug 字樣有一個字不同」,兩份比對函式的視窗大小、大小寫處理一旦分歧,守衛不會紅。
  - 既有先例 `t_r5path_hooks_verbatim` 是用 ast 取整個函式原始碼逐字比對(file: `scripts/test_lumos.py:164422`)。本案沒說要不要比函式,也沒說測試怎麼載入 `memory-sweep.py`。
  - 載入方式有現成寫法,例如 `scripts/test_lumos.py:85771` 的 `importlib` 載入,實作者得自己發現。
  - 主程式的字表放在哪個常數名,兩邊對照用什麼鍵,設計沒定。

6. 記憶清掃節點寫明「不負責記憶該寫什麼」,新段落正好在判記憶該寫什麼,設計沒提更新負責範圍。
severity: minor
blocking: 否 — 屬知識圖譜措辭,行為合約沒破。
- 位置:〈範圍〉3。
- 引句:「落在 [[Systems/記憶過期清掃]] 管的那支清掃程式」
- 查證:
  - file: `docs/lumos-toolchain-knowledge/Systems/記憶過期清掃.md:8`。負責範圍欄寫「不負責:改任何檔(2026-09-14 起唯讀)、記憶該寫什麼(紀律第六條)、…」。
  - 新段落檢查 feedback 記憶正文有沒有寫「不適用」,等於這支檔開始管記憶的寫法。
  - 〈範圍〉3 的落點只指到這個節點,沒說要改負責範圍,也沒說改成什麼。

7. 兩個被簽章基準線盯住的檔,設計沒提要簽章。
severity: minor
blocking: 否 — 屬流程提醒,不影響設計對錯。
- 位置:〈做法〉3 與 S4、S5 的測試。
- 引句:「新函式 `lesson_scope(files, tally, deadline)`」
- 查證:
  - file: `governance/anchor-baseline.json`。`anchors` 裡有 `scripts/hooks/claude/memory-sweep.py` 與 `scripts/test_lumos.py` 這兩個檔。
  - 動這兩個檔需要 `lumos anchor approve`,而簽章必須有使用者核可(auto-memory 的簽章規矩)。
  - 無人看顧的流程會停在這一步。
  - 本案要新增測試,也要改記憶清掃檔,兩個都撞到,設計沒寫。

8. 兩條撤除條件不可行或日期對不上。
severity: minor
blocking: 否 — 條件寫得不準,但還沒到判定日。
- 位置:〈為什麼〉RETIRE-IF 與 REVISIT。
- 引句:「上線 8 週後全圖譜沒有任何一行用它(`grep -r "when-changed:" docs/` 為空)」
- 查證:
  - `grep -r "when-changed:" docs/` 永遠不會是空的:計劃本身、`03-寫回圖譜.md` 與各節點的說明,都會含 `when-changed:` 的字面。
  - 這條撤除條件永遠不會成立。要數的是 `REVISIT:[when-changed` 開頭的真實行。
- 引句:「REVISIT:2027-02-15 照 RETIRE-IF 兩條量一次」
- 查證:
  - 2026-12-21 到 2027-02-15 剛好 56 天,等於「今天上線」才會滿 8 週。
  - 設計審、實作、代碼審之後才上線,到那天一定不足 8 週,零命中會誤判成該撤。
  - 〈回退〉也用同一條 grep,同樣會掃到文件。

9. 「非 Python 改用 when-file」的提醒字串有兩處,設計沒說改哪一處。
severity: minor
blocking: 否 — 措辭風險,但可能把使用者導去被拒收的鍵。
- 位置:〈範圍〉9。
- 引句:「非 Python 的函式要盯本體改動用 when-changed,只盯檔在不在用 when-file」
- 查證:
  - file: `scripts/lumos:5445`。`_rule_when_symbol_non_py` 針對 `[retire:when-symbol:…]` 非 Python,提示「改用 [retire:when-file:路徑] 或 [retire:when-test:…]」。
  - file: `scripts/lumos:64183`。否定現況句提醒教人選回頭條件鍵,提示「其他語言只看名字有沒有出現,改用 when-file」。
  - 5445 那條在撤除條件脈絡,而撤除條件不收 changed。照字面全改,會教人寫 `retire:when-changed`,然後被 `_slot_retire_err` 拒收。
  - 只該改 64183,而且它的鍵清單(file、test、symbol、status、gone)也沒有 changed。
  - file: `scripts/test_lumos.py:112932`。這個測試釘住 `03-寫回圖譜.md` 必須含「when-symbol 只認 Python 定義」,文件改寫時要留住這句,或同步改這個測試期望。

10. 新增第四個提醒容器的接線點,設計只寫了函式名,沒寫簽名與呼叫點。
severity: minor
blocking: 否 — 照既有先例可推出,屬描述不全。
- 位置:〈做法〉2。
- 引句:「`_ns_lesson_hints_collect`(在 `_note_shape_eval` 逐篇呼叫鏈上、緊接 `_ns_tag_hints_collect` 之後)」
- 查證:
  - file: `scripts/lumos:65110`。`_note_shape_eval` 的簽名是 `hints, tags, slots, relaxed, wording` 五個容器參數,新增第六個要改簽名。
  - file: `scripts/lumos:70903-70926`。`cmd_note_shape` 逐一 prepare、傳入、collected、emit,新組要在這幾處各加一行。
  - file: `scripts/lumos:65243`。doctor 的 `_note_shape_doctor_lines` 要加一行 `_ns_lesson_hints_doctor_lines`,設計有提 doctor,但沒指到這個呼叫點。

各節已讀:
- 〈需求原話〉〈PRIOR-ART〉〈誠實界線〉〈驗收條款 S1–S13 的敘述〉〈預期值表〉〈實務隱患〉〈回退〉〈依據來源〉:已讀,無 finding。
- 計劃裡引用的函式都存在:`_ns_wording_collect`、`_note_shape_mode_parse`、`_drift_cond_split`、`_DriftProbeTree.one`、`_drift_py_names`、`_lens_py_defs`、`_strip_c_comments`、`_rg_bracket_map`、`_tg_functions`、`_so_cs_functions`、`_drift_decode`、`_DRIFT_FIX_*` 五張表、`_drift_fix_load`。
- 引用的節點、`governance/eval/stale-ref/report-2026-09-30.md`(2,685 段標 665 段、2/30、3/20 都對得上)、`r1-intake.md` 都存在。

舊版 lumos 讀到新寫法:
- `when-changed` 的描述正確:舊版 `_probe_value_err` 回「不認得的條件鍵」,提交時被擋。
- `[不適用:]` 的描述也正確:舊版 `_SLOT_CANON` 不含這個鍵,方括號當正文。
- 另外有一點設計沒提:新增 `不適用` 進 `_SLOT_KEYS` 後,新版會改變既有行的 `slot_parse` 輸出,我查本 repo 的筆記,目前沒有任何行含 `[不適用:` 方括號。

固定席判讀,設計會不會破壞各節點宣稱的行為或合約:
- `Systems/筆記內容閘`:不影響。節點沒有 KEY 合約,設計沿用「自成一套容器與開關」的既有 WHY(`筆記內容閘.md:29`)。要補的只是新 WHY。
- `Systems/記憶過期清掃`:不破壞行為合約。唯讀、安全框、「下一步放框外」那條 KEY 都保留。負責範圍欄需要改,見 6。
- `Systems/存量漂移守衛`:不破壞,但前提是 1 與 2 補上。WHY(`存量漂移守衛.md:47`)的「判不了算要處理」確實會多一個例外,設計已寫要補。
- `lumos-cli-lifecycle`(★INVARIANT★ re-inject 只覆蓋 sentinel 之間):不影響。範本改動只改 sentinel 內 body,sentinel 之外 byte-equal。記憶清掃檔只是被複製安裝,不動注入行為。

實務隱患逐類:
- 守衛面:有。見 1 與 2,兩者都是「新機制沒接進既有列舉點」。
- 併發:無。drift fix 只改一行內 8 個字,走既有鎖與原子寫入,本案沒新增共享可寫狀態。
- 相容:有。見 1(預設表)與 3(舊清單)。
- 效能:無。我沒重新量。設計自己給了 7.5 秒、兩版約 15 秒、預算 60 秒,且只在綁到檔時才付。
- 資安與個資:無。只讀筆記與程式文字,記憶檔名走既有 `_clean`。
- 金流與對外送出:無。不碰金流,不連網。
- 不可逆:無。drift fix 只改一行內 8 個字,由 git 可退。
- 多語系:無。專案只顧中英文。

最嚴重等級是 major,blocking 共 2 條(1、2)。
