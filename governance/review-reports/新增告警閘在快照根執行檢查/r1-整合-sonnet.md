severity: major

### F1 引用只存在於另一分支的問題單,會讓推送前的 `doctor --ci` 失敗
severity: major
blocking: 是,這份計劃單獨合併或單獨推送時,`doctor --ci` 會回 rc=1。
引句:「那一篇在 iOS 的分支上開,這份計劃合併時一併帶上或由那個分支帶上,見〈範圍〉5」
問題:計劃第 37 行把 `[[Issues/新增告警閘的快照路徑讓工具設定檔的相對排除失效]]` 寫成真連結。我在這份計劃所在的工作樹跑過兩支指令:
- `lumos lint` 這篇回「0 問題」。
- `lumos doctor` 在 `[2/4]` 段列出 `⚠ 有 1 個連結連到不存在的筆記`,指的就是這條。普通 doctor 的 rc 是 0。
- `lumos doctor --ci` 的 rc 是 1,收尾寫「發現 1 個 issue (1293 篇)」。我看到的警告只有這條壞連結掛在編號段。`--ci` 是推送前閘與 CI 用的模式(`scripts/lumos:106562`)。

兩種合併順序:
- 這份計劃先合併,問題單還在 `ios-l1-lint` 分支:主線會多一條壞連結,doctor --ci 變紅,下一個推送(包括 iOS 那一支)被擋。
- iOS 分支先合併:問題單進主線後這份計劃才乾淨。但計劃沒說要等,「一併帶上」與「由那個分支帶上」兩種做法對作者來說都是選項。
- 問題單檔在 `ios-l1-lint` 分支(`git ls-tree` 看得到)。那個分支沒有任何地方提到這份計劃(`git grep` 為 0),所以兩邊沒有互相登記。
- 計劃的 `related` 也沒列這篇問題單。

建議:二選一寫死。
1. 把問題單複製進這份計劃的功能提交,iOS 分支合併時以主線版為準,並在計劃寫「兩邊內容一致」。
2. 計劃內文不用 `[[ ]]`,改寫成帶反引號的純文字路徑,並加一行 `REVISIT:` 等問題單進主線再改成連結。

另外要寫明「這份先合併」與「iOS 先合併」各自的處理。

### F2 帶 `{LINT_FILES_REL}` 的 detekt 宣告不會被任何提醒擋住,「detekt 多檔拒跑」的舊洞會原樣重現
severity: major
blocking: 是,使用者以為有檢查、其實整條因環境問題被放行。
引句:「它不算空白清單那種、也不算逗號那種」
問題:新佔位符是空白相接,而 detekt 的 `--input` 只收逗號分隔。計劃讓 `_lint_gate_covers(cmd)`(預設 any)認得它,於是 `_lint_detekt_codes` 的 P1(沒有檔案佔位符)不再印。`_detekt_cli_codes` 的 P2 只看 `kind="list"`(`scripts/lumos:50998`),所以 REL 也不會印 P2。
- 結果:detekt 宣告寫 `--input {LINT_FILES_REL}`,兩支以上檔時拒跑,閘當環境問題放行,也沒有任何提醒。這正是 `Projects/Android的detekt推送前真的擋_計劃` 當初要修的洞。
- 計劃〈範圍〉6 與〈不做〉只說不改 detekt 範本,沒提 P2 要把 REL 一起判。
- P1、P2 文字單一來源是 `Projects/Android的detekt規則說實話_計劃` 的判定表(見 `scripts/lumos:50592-50594` 的 `_DETEKT_ADVICE_TEXT`),計劃沒列它。

建議:〈範圍〉3 或 4 加一條:P2 把 REL 當成與 `{LINT_FILES}` 同類,文字改成「改用 `{LINT_FILES_CSV}`」。判定表那篇一併改,並補一條先紅測試。另一條路是格式驗證直接把「detekt 命令帶 REL」記成格式問題。

### F3 計劃自己列的使用者限制,沒有指定落在哪一篇、也沒有機械提醒,更沒有 `REVISIT:`
severity: major
blocking: 是,最危險的一種(清單外設定檔被安靜用預設規則跑)全靠人讀文件,而且沒有回頭條件。
引句:「工具會用預設規則跑,告警可能變多或變少而沒有任何提醒。這種專案不能用新佔位符;文件要寫明清單」
問題:
- 〈實務隱患〉列了四條限制:設定檔固定清單與 20 萬位元組上限、相依資料夾只有三種、其他相對路徑參數、換用後要跑冒煙與比對。每條都說「文件要寫明」。
- 〈範圍〉6 只有兩個落點:adapter 的快照設計段(給工具鏈維護者看),以及兩份技能文件各「補一句」。一句寫不下四條限制。
- 固定清單與大小上限只存在程式裡(`_LINT_DEP_DIRS` 在 `scripts/lumos:54943`、`_LINT_CONFIG_MAX_BYTES` 在 `54944`),圖譜沒有一篇列出來。
- 消費專案的人讀的是技能文件和 linter 目錄,不是 adapter 節點。
- 機械守衛的現況:
  - `lumos lint-check` 與健檢不會判斷「命令讀的設定檔是否在清單內」。
  - 計劃〈守衛面〉只承認「跑不起來會落到沒檢查到」,沒承認清單外的情況。
  - 專案 CLAUDE.md 鐵則 4 要求把「只靠文件、沒機械守衛」寫成獨立一行 `REVISIT:`。全文搜尋 `REVISIT` 為 0 筆。
- 技能文件只涵蓋 kotlin、csharp。引發這份計劃的 SwiftLint 在 `skills/swift-idioms/SKILL.md:173` 只指到 linter 目錄的 Swift 段,而計劃〈不做〉又把範本留給 iOS 那一塊。

建議:
1. 〈範圍〉6 指定一個使用者看得到的落點(例如 `Systems/linter精選目錄` 加一節〈選哪種佔位符〉,列清單、大小上限和三步選法),兩份技能文件各一句指過去。
2. 加 `REVISIT:` 寫明回頭條件,例如 lint-check 對「設定檔不在清單」有機械提醒之前,或第一個消費專案踩到時。
3. 若能做,冒煙時比對快照內有沒有該工具的設定檔。

### F4 回退要求的跨計劃還原順序,只寫在這份計劃裡,另一份沒有指回來
severity: major
blocking: 是,下一個人只還原這一份就會讓用了新佔位符的宣告靜默失效。
引句:「還原順序是先還原那一塊、再還原這一份」
問題:
- 計劃自己寫明還原後宣告「等於沒在檢查,而且只有冒煙看得出來」。
- 唯一的防線是「先還原 SwiftLint 那一塊」。但那塊的計劃 `Projects/iOS新增告警接SwiftLint_計劃` 不在主線,只在 `ios-l1-lint`。
- 這份計劃沒有連到它(`related` 只列兩份 Android 的計劃),`ios-l1-lint` 分支裡也找不到這份計劃(`git grep` 為 0)。
- 所以還原的人從任何一邊都查不到順序。
- 「已經改用新佔位符的宣告」也沒說怎麼找:消費專案的宣告檔不在這個 repo。

建議:
1. 順序同時寫進 iOS 那份計劃的〈回退〉,並在這份的 `related` 加雙向連結。
2. 在這份寫一條可執行的查法,例如 `grep -rn 'LINT_FILES_REL' <各專案>/.lumos/`。
3. 或讓 lint-check 在還原後對「宣告含不認得的 `{LINT_FILES_*}`」記成格式問題。

### F5 〈範圍〉6 指到的落點與現有節點的實際內容對不上,舊敘述會變成矛盾
severity: major
blocking: 是,adapter 裡標「承重」的 KEY 會與新行為矛盾。
引句:「[[Systems/lint-declaration-health]] 的佔位符說明加上新的一種」
問題:
- `Systems/lint-declaration-health` 沒有叫「佔位符說明」的段。
  - 它只有 `## 逗號佔位符與 detekt 提醒跟著改`(第 91 行),講的是 CSV 與 detekt 的提醒。
  - 還有 KEY 第 19、20、21 行是替換守衛的歷史。
  - 佔位符的本體說明在 `Systems/pitfalls-lint-adapter`:第 34 行 WHY、第 172–180 行〈逗號佔位符〉一節。
- 計劃只讓 adapter 補「快照設計那一段」。下列敘述不會被點到,加第三種後變成不完整或矛盾:
  - `pitfalls-lint-adapter.md:23` 的 KEY「runner 承重——…Popen(shell=True,cwd=repo_root…)」,而 REL 命令改在快照根執行。
  - `pitfalls-lint-adapter.md:176` 寫「同時認兩種佔位符」,`:177` 寫「辨認兩種佔位符」,`:180` 的測試句也是兩種,另外 `:34` 的 WHY 同樣是兩種。
  - `pitfalls-lint-adapter.md:104` 的「兩份快照…解到專案根底下」只講了解到哪裡,沒講執行目錄。
- `Systems/pitfalls-code-loop.md:95` 與 `:100` 描述工作樹白名單與 `_lint_placeholder_words`(佔位符展開的唯一核心)。REL 的相對路徑改寫若落在這一支,那兩行要跟著改,但這篇不在 `lands_in`。

建議:
- 〈範圍〉6 改成逐條列要改的行,至少包含 `adapter:23`、`:34`、`:104`、`:176-180`、`health` 的哪一段,以及 pitfalls-code-loop 的 `:100`。
- 若 `_lint_placeholder_words` 不動,要在計劃寫明相對路徑改寫放在哪一支函式,免得與 `pitfalls-code-loop:100` 的「唯一核心」矛盾。

### F6 印給使用者看的說明文字寫死兩種佔位符,加第三種後不完整
severity: minor
blocking: 否,不會讓行為出錯,只是說明少一個選項。
引句:「宣告檔格式驗證:同一條命令同時寫 {LINT_FILES_REL} 與另外兩種檔案佔位符的任一種,記成格式問題」
問題:計劃〈範圍〉6 只提文件。我在 `scripts/lumos` 找到這些寫死「兩種」的文字:
- `:4632` 健檢的 ok 說明:「含檔案佔位符({LINT_FILES} 或 detekt 用的 {LINT_FILES_CSV})」。
- `:51318` 與 `:55278`:列「沒有檔案清單佔位」時只列兩種。
- `:53967`:規則索引的 `{LINT_FILES} 或 {LINT_FILES_CSV}`。
- `:106049`:提醒「命令改成用 {LINT_FILES} 或 {LINT_FILES_CSV}」。
- `:54553` 的 docstring 與 `:54715` 的 lint-project 說明「帶了檔案佔位」(後者靠 `_lint_gate_covers`,認得新佔位符後涵蓋,這個說法成立)。

建議:在〈範圍〉6 加一句「上列字串改成三種或改成不點名」,並由 `t_lint_files_rel_validate` 附近的測試盯一個。

### F7 `RETIRE-IF` 的條件量不到
severity: minor
blocking: 否,是撤除條件不能執行的問題,不會讓行為出錯。
引句:「舊的兩種佔位符的宣告在所有已知消費專案都換成新佔位符、而且連續兩季沒有新的宣告用舊的」
問題:
- 消費專案的宣告檔不在這個 repo,工具鏈沒有登記「已知消費專案」的名單,也沒有機制統計「新的宣告用了哪種」。
- 第二個條件「主流檢查工具在快照根跑不起來而且占多數」沒有度量:沒定義什麼算「主流」、「占多數」的分母是什麼。
- 專案 CLAUDE.md 要求撤除條件是看得到的現象(例:連續 N 週零觸發)。

建議:改成可量的:例如 `lumos` 在某個固定位置(健檢輸出或治理帳)記錄每條宣告用的佔位符種類,條件寫「連續兩季該計數為 0」。或寫成 `REVISIT:YYYY-MM-DD` 的人工檢查,明寫「到期人工 grep 已知專案的 `.lumos/`」。

## 驗過成立
- 〈範圍〉3 說回合結束的工作樹模式不接新佔位符:成立。`_LINT_WT_BAD_CHARS` 含 `{` `}`,所以含大括號的詞在白名單裡一律被拒。
- `{LINT_FILES_REL}` 不是 `{LINT_FILES}` 或 `{LINT_FILES_CSV}` 的子字串(`}` 位置不同),`_lint_gate_covers` 的字串包含判斷不會誤判舊兩種。
- 守衛測試 `t_lint_files_substitution_has_one_implementation` 在工作樹已經把 `_LINT_NEW_FILES_REL_TOKEN` 與 `{LINT_FILES_REL}` 列進辨認集合(`scripts/test_lumos.py:17906-17910`),允許碰的函式名單與計劃「不變」一致。
- `lint-project.json` 的命令含檔案佔位符時由 `scripts/lumos:54728` 的 `_lint_gate_covers(cmd)` 判;共用函式認得新佔位符後涵蓋它,計劃「不另加檢查」成立。
- 快照的相依連結目錄清單是 `node_modules`、`.venv`、`venv`(`scripts/lumos:54943`),與計劃「三種相依資料夾」一致。設定檔大小上限 200000 位元組(`scripts/lumos:54944`)也與計劃一致。
- 技能文件裡列檔案佔位符的只有 kotlin-idioms(`SKILL.md:14`、`229`、`231`)與 csharp-idioms(`SKILL.md:130`、`134`)。java、vue、react、python、node、swift 的技能文件沒寫 `LINT_FILES`,計劃的清單在技能層沒漏。
- README、`configs/` 的 detekt 檔頭只寫逗號佔位符,不需要改;計劃〈不做〉也已排除。
- `Systems/pitfalls-lint-adapter` 與 `Systems/lint-declaration-health` 沒有 `decisions`,也沒有任何 ★INVARIANT★ 合約(`lumos decisions` 與 `lumos contracts` 都回空)。這兩篇沒有跟新佔位符衝突的有效決策或合約,衝突只可能來自 KEY 與 WHY 的舊敘述(見 F5)。
- 另一條先例:`Projects/CSharp檢查閘真的擋_計劃` 第 96 行讓整專案命令「執行目錄是那棵樹的根」。「在樹根執行」不是新概念,但計劃的 PRIOR-ART 沒提這個先例;這是補充,不影響判定。

總結:最高等級 major,blocking 共 5 條
