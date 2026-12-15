severity: major

附加段:固定席逐條判。
- `bound-tests-gate` 的合約(證不出跑過就擋、沒指令不擋但記帳):不影響。表有錯判證不出,走既有 unfilterable 路徑,高風險擋、低風險提醒。沒有表的平台不進新分支。
- `guard-kill` 的 rc 優先序與 `--json` 純淨:不影響。新增的錯誤列走既有的 `_kill_err_all`,`module_gap` 只出現在結果列,不改 rc 判定。
- `lumos-cli-lifecycle` 的 re-inject 合約:不影響,這份計劃沒有動 sentinel 注入。

(2)(5)兩項查完沒有發現,結論放在 F4 之後。

## F1 〈回退〉「假綠只在高風險推送出現」與程式不符
severity: major
blocking: 是——退版時照這句寫提交說明與 README,會讓人以為低風險計劃不受影響,實際推送前重跑規格閘留痕時假綠一樣出現。
- spec 段落:〈回退〉第一條的第二個子項。
- 問題:假綠有兩個入口,spec 只寫了其中一個。
  1. 合約測試閘:`_bound_tests_check` 在高風險(advisory=False)時,過濾探針對無 `{method}` 的指令直接放行。Kotlin 不在 `_RAN_EVIDENCE` 裡,所以整套跑結束碼 0 就判綠。spec 這一段說對了。另外代碼審 check 與修正關卡內的 `bound-tests` 項(兩處都傳 advisory=False)也走這條路,它們不是「推送」,但屬同一族。
  2. 推送前重跑風險低計劃的規格閘留痕:`_spec_gate_push_one` 直接叫 `_spec_gate_judge_items`,再到 `_run_bound_tests`,中間沒有經過 `_spec_gate_runnable` 的 `{method}` 檢查。整套跑的 Kotlin 測試 `_ran_count` 回 n=None,`_spec_gate_verdict` 對 n=None 且結束碼 0 回 green。低風險推送的延後只發生在 `_bound_tests_split_by_filterable`,擋不到這一條。
- 重現:舊版、平台 `run_cmd` 不帶 `{method}`、風險低計劃的留痕裡有一支落在表內模組的測試。推送前重跑會得到「留痕裡的 N 支測試全綠」,測試其實沒被跑到。
- 後果:自查方法的條件(`run_cmd` 沒有 `{method}` 且寫了 `module_cmds`)是對的,但「只在高風險推送」把低風險計劃的使用者排除在警示之外。
引句:「這個假綠只在高風險推送出現」
file: `scripts/lumos:18411` `_spec_gate_push_one` 沒有 `{method}` 檢查,第 18490 行起直接 `_spec_gate_judge_items`。
file: `scripts/lumos:17218` `_spec_gate_verdict` 對 n=None 回 `("red" if verdict == "red" else "green")`。
file: `scripts/lumos:87338` `_ran_count` 對 Kotlin 回 `(None, False)`。
file: `scripts/lumos:87286` `_RAN_EVIDENCE` 沒有 kotlin-junit。

## F2 `_GRADLE_SETTINGS_NAMES` 定義位置會讓整支工具載入時 NameError
severity: minor
blocking: 否——第一次執行就會炸,不會留下殘留,但照字面做是壞的。
- spec 段落:〈共用查法〉第 8 步,新常數的定義位置。
- 問題:spec 要求新常數「定義放在建置檔名常數旁邊」,並把 `_ANDROID_SCAN_NAMES` 改成從它組出來。`_ANDROID_SCAN_NAMES` 在 `scripts/lumos:47388`,是模組層級的 `frozenset(...)`,載入時就求值。`_GRADLE_BUILD_NAMES` 在第 91428 行。照字面把新常數放在 91428 附近,第 47388 行會在 import 時 NameError。
- 退版:兩處同一個提交,revert 會一起還原,沒有連動問題。
引句:「定義放在建置檔名常數旁邊,既有那份同時列建置檔與設定檔名的」
file: `scripts/lumos:47388` `_ANDROID_SCAN_NAMES = frozenset((*_KT_BUILD_FILES, "settings.gradle", "settings.gradle.kts"))`
file: `scripts/lumos:91428` `_GRADLE_BUILD_NAMES` 的定義。

## F3 後半被否決時,只改「那句常數」改不完,REVISIT 的清單也漏
severity: minor
blocking: 否——是殘留錯字,不是假綠。
- spec 段落:〈回退〉最後一條、文末第二行 REVISIT、〈設定鍵的印法與空窗期提示〉的人裁兩句。
- 問題:人裁新增了兩句常數。第二句(建議句)寫「依模組換指令做完之前……或等那一批做完」,後半被否決後,這句「等那一批」會永遠不成立。〈回退〉只寫「空窗期提示那句常數」,REVISIT 寫「人裁那兩句」,兩邊說法不一致。
- 清單漏項:REVISIT「已經開了」那一支只確認範圍含「拿掉 `module_gap`、人裁兩句與測試」。`module_gap` 還會出現在這幾處,拿掉時沒列:
  - guard-kill 節點的 KEY 行。
  - `skills/lumos-project-notes/reference.md`(寫「在那一批做完之前先不要改成表」)。
  - README 的已知問題。
  - Issue 的〈什麼條件算修好〉。
- 驗過的部分:程式依賴沒有漏。`module_gap` 只被人裁印訊息的那段讀。`on_row` 是明列欄位,`_kill_log_rows` 也是明列欄位,選擇點與帳本都不會讀到它。拿掉欄位在程式面是乾淨的。
引句:「前半可以單獨留著(兩道已能用),空窗期提示那句常數改寫成」

## F4 第一行 REVISIT 沒有可做的動作,也沒指定問誰
severity: minor
blocking: 否——到期只會變成一條讀不動的待辦。
- spec 段落:文末第一行 REVISIT。
- 問題:到期時(總路線 done,或 2027-06-30)doctor 會唸這一行。但〈回退〉自己寫「工具沒有消費專案的清單」,帳本又數不出,所以只有使用者能回答。這一行沒寫對象,也沒寫沒人答時怎麼辦(例如到期就當沒碰到,改為不做)。
引句:「回頭問有表的消費專案」

## F5 人裁建議句與選擇點出口沒寫清放行鍵與 `--note` 格式
severity: minor
blocking: 否——出口存在,但照字面抄會先被拒一次,或選錯鍵。
- spec 段落:〈不做〉第五條、〈設定鍵的印法與空窗期提示〉人裁那一句。
- 查證結果(出口是通的):
  - `_choice_disposition` 的第一行就是 `if waived: return "waived"`,不看帳上判定,所以「基準不綠」造成的 no_result 行放行後會被推送前那一道認。
  - 放行檔是 `choice:<檔>:<行指紋>`,`cmd_lint_waive` 會收。
  - 放行要求那一行在這次範圍內是 mutant 或 not_unique。
- 會被拒的點:
  - `--note` 必須寫成 `<等價|不是需求|不適用>:<至少 10 實字理由>`。spec 只寫 `--note …`。照直覺寫「基準不綠:module_cmds 未支援」會 rc 2。程式既有的提示字串用「不適用:<理由>」。
  - 放行檔要在 `code-loop pass` 之前提交。
- 人裁那句「這一段改用放行(lint-waive)附理由」沒指名鍵。人裁有兩條路,各用不同的鍵:
  - `--point` 路徑對應 `choice:<檔>:<行>`。
  - 情境題路徑對應 `kt-situation:<段身分>`,它只關掉那段的證據提醒,不管選擇點閘。
  - 建議句是共用一句常數,兩條路都會印到。
引句:「這一段改用放行(lint-waive)附理由,或等那一批做完」
file: `scripts/lumos:98109` `_choice_waive_target`,note 正則與 `_CHOICE_WAIVE_MIN=10`。
file: `scripts/lumos:93538` `_choice_disposition`。
file: `scripts/lumos:50382` `cmd_lint_waive`,第 50418 行起分 `kt-situation`、`choice` 兩種處理。

## 未列為發現的項目(逐項說明)
- (2) `module_gap` 沒有寫進任何會留下來的檔:
  - `_kill_log_rows` 是明列欄位。
  - `--json` 只在 CLI 路徑輸出,而 CLI 不能傳臨時配方。
  - 人裁讀 `result_out` 的列,只印訊息。
  - 選擇點的 `on_row` 是明列欄位。
- (2) `module-cmds` 不會進治理帳:
  - `reasons` 只被 `_bound_tests_check` 一個呼叫端用,且只在 `_bound_cs_event_extra` 與 `cs_reason_codes` 裡消費。
  - 只要實作照 spec 先把這個碼分出去,舊版與新版的帳都不會多出欄位。
  - 舊版沒有新欄位可讀,這一點成立。
- (2) 載入警告集合只活在程序裡。`_PLATFORM_ROOT_WARNED` 是模組全域的 `set()`,不落檔。
- (5) 新增的檢查(Unicode 寫法、逐鍵五道、`buildSrc` 邊界)都只在「表存在」的分支裡,既有專案沒有表,不會執行。`_gradle_module_candidate` 抽出函式後行為不變,它只被 `_situation_rule_android_cmd_problem` 用來印訊息。
- (4) 其他上線後變差的族群:除了 spec 已寫的「每模組一個平台的繞法」,我沒找到別的。

最嚴重等級 major,blocking 共 1 條(F1)。
