severity: major

## C1 覆蓋不明的存活,觀測測試集合會是空的
severity: major
blocking: 是
場景:覆蓋有開,但這個平台組的覆蓋分類是 `unknown`。常見原因有:平台沒開覆蓋(「沒開覆蓋」)、覆蓋接不起來、分析失敗、時間不夠。這時 `_KillPrep._lines` 回的是 `{"cls":"unknown","keep":全部測試,"pass":set()}`,而 `on_prep` 把 `p["cov"][平台]` 存成同一份。照字面,觀測測試是 `p["order"]` 與 `p["cov"][平台]["pass"]` 的交集,所以是空集合。
- 〈觀測式〉第 6 點沒擋這種情況:⑥ 只排除「沒有測試經過」(`none`),`unknown` 不是 `none`,這行會被判成可觀測。
- 我用 importlib 實跑確認:`_choice_merge_cmd(run_cmd, shape, [], "ident")` 會組出尾巴只剩 `--tests ` 的指令,後面沒有任何測試名。
- 結果是白跑一次壞指令,拿到的 `unobserved` 原因也是錯的。
- 另外,`on_prep` 已經把 `p["order"]` 依 `keep` 篩過。clause 類的 `keep` 就是 `pass`,所以那裡的交集本來就是多餘的。只有抽查、照跑全部(audit、force)的行,交集才有意義。

建議改法:
- 觀測測試用 `p["order"]` 當基底。
- 只有 `cls == "clause"` 而且 `keep` 比 `pass` 大(抽查、照跑全部)時,才再交 `pass`。
- 最後的集合是空的,就不呼叫,記 `unobserved`(沒有測試經過)。
- 補一條 `unknown` 的驗收條款。

引句:「覆蓋通過的那幾支 `p["cov"][平台]["pass"]` 的交集;覆蓋關閉時用 `p["order"]` 全部」

## C2 觀測批沒排除基準不綠的測試,也沒有「一起跑才紅」的移出
severity: major
blocking: 是
場景:一個存活壞法有三支守衛測試,其中一支基準不綠。`finish` 判成存活時,那一支在 `rows` 裡是 `abort`,`_choice_kill_judge` 把它放進 `aborted`、不影響判成存活。觀測測試集合不排除它,整批合併呼叫就會有失敗,`_choice_merge_classify` 回 `fail`,整批記 `unobserved`(觀測那一次跑不乾淨)。
- 同一批裡所有存活都被拖累。
- 這些全算「套不上」,會灌高 RETIRE-IF 的分母。
- 既有合併路徑是靠單支基準和 `_kill_merge_base` 的移出機制處理這種情況。觀測走 `prep_only`,不量單支基準,所以兩樣都沒有。
- 只有一起跑才紅的測試(共享狀態)也是同樣的下場。

建議改法:
- 觀測集合減去 `p["rows"]` 裡 verdict 是 `abort` 的測試。
- 批次失敗時,仿 `_kill_merge_base`:紅的全部對得到本批測試名,就移出、重跑一次。
- 或者明寫「放棄」,並把這個原因歸「資格」類,別算進 RETIRE-IF。

引句:「合併呼叫要 `_choice_merge_classify` 判 pass 才讀觀測檔,其他一律這一批 `unobserved`(觀測那一次跑不乾淨)」

## C3 觀測式在合併呼叫期間要保持套著,計劃沒寫,字面會讓全部變成 `unreached`
severity: major
blocking: 是
場景:既有的合批編譯(`_KillCompile`)是「套上、編、還原」一個循環。〈觀測式編不過〉照搬這個樣子,每次寫檔都在 `try/finally` 裡還原。
- 計劃沒有任何一處說,最後存活的觀測式要在所有合併呼叫期間保持套在樹上,到全部呼叫結束才還原。
- 照字面實作,編譯確認完就還原,合併呼叫跑的是原樹。
- 觀測檔是呼叫前建的空檔,呼叫乾淨通過後照規則讀成「空檔 → 全部 `unreached`」。
- S4 還明文規定空檔就是 `unreached`。這是靜默的假結果,會告訴人「測試沒跑到這個運算式」。
- 計劃裡沒有任何機制能分開「儀器沒套上」和「真的沒求值到」。

建議改法:
- 寫清生命週期:最後一次編譯通過後套上最終集合,維持到全部合併呼叫結束,最後一個 `finally` 才還原。
- 每次呼叫前,重讀目標檔,確認含 `lumos.infect.` 與該批的編號,否則這一批記 `unobserved`(套不上)。
- 加一條驗收條款:儀器不在樹上時,結果不得是 `unreached`。
- 編譯與合併之間的重新寫檔,要沿用 `_kill_wait_new_second` 與 `mstate`(計劃只說「照兩階段」)。

引句:「每次寫檔都在 try/finally 裡還原、還原後比對內容等於原版」

## C4 觀測中途被中斷,資料與回傳碼沒有合約
severity: major
blocking: 是
場景:預設時窗最長 600 秒,使用者最可能在這一段按 Ctrl-C。計劃只定義了 `run()` 階段被中斷時不寫 `infect` 事件。`infect()` 是另一個 `cmd_guard_kill` 呼叫,有自己的 `_situation_rule_signals`,而計劃沒說它被中斷時:
- 已完成批次的事件寫不寫;
- 沒跑的批次記什麼(是「不記」,還是記「時間不夠」);
- run 事件的 `infect` 記 `on` 還是什麼;
- 回傳碼:`_choice_kill_report` 只看 `kr.interrupted`(`run` 階段設的),觀測被中斷時它是 False,rc 會照常是 0 或 1。

另外,第二次訊號的強制結束訊息寫死「沒判完的壞法沒記帳」,在這個階段是錯的。

建議改法:
- `_InfectPrep` 也實作 `on_signal`(`_kill_signal_marked`)與 `interrupted`。
- 被中斷時一律不寫這次的 `infect` 事件(跟 `run` 階段同一個慣例),或只寫已完成批次,二選一寫清楚。
- `kr.interrupted` 在 `infect()` 內也要設,rc 取 2。
- 補驗收條款。

引句:「這次被中斷(`self.interrupted`)、只量覆蓋(`--reach-only`)時不觀測、不寫任何 `infect` 事件」

## C5 合成規則的 `same` 在有平台組沒觀測到時會過度宣稱
severity: major
blocking: 是
場景:一個存活的測試跨 A、B 兩個平台。A 是 `same`,B 是 `unobserved`(例如編不過)。照規則合成是 `same`,顯示文字是「這次跑的測試求值到了…沒有一次讓原版和壞版算出不同的值」。
- B 的測試根本沒觀測,可能早就感染了。
- 人會照「補輸入」去處置,方向是錯的。
- `unreached` 的規則要求「全部平台組」才成立,`same` 卻不是,兩者不一致。
- `infected` 是單調的,任一平台有就成立,沒問題。
- `same` 和 `unreached` 都是對全部測試的全稱宣稱,任何一個平台組沒觀測到就不該成立。

建議改法:`same` 也要求沒有任何平台組是 `unobserved`。否則整體記 `unobserved`,原因寫「部分平台組沒觀測」。補一條驗收條款。

引句:「否則任一 `same` 就是 `same`;否則全部平台組都是 `unreached` 才是 `unreached`;其餘 `unobserved`」

## C6 觀測時窗沒算冷編譯,逾時還被歸成「套不上」
severity: major
blocking: 是
場景:觀測在新建的隔離樹(`git worktree add`)裡跑,沒有任何 `build/`。第一次編譯是冷編譯。
- 既有程式對冷編譯有單獨的預算:`_KillCompile.full = max(600, floor)`、`_choice_cov_analyze_cap(cold=True)` 另加一次 `max(600, floor)`。
- 計劃的時窗是 `min(剩下, 600)`,而且「觀測用的編譯不計入」合批編譯預算。大專案的冷編譯可能單獨就吃掉大半,甚至整個時窗。
- 編譯或合併呼叫逾時時,結果是 `unclean` 逾時或編譯輸出被截斷,對映到「套不上」(觀測式編不過、觀測那一次跑不乾淨)。
- 這是時間限制造成的,不是機制壞掉,卻被算進 RETIRE-IF 的分母。「時間不夠」與「套不上」分開記的設計目標落空。
- 一個預設時窗就足以讓「套不上」超過三成,誤觸發撤除。

建議改法:
- 編譯或呼叫的逾時上限等於「時窗剩餘」(被時窗夾住)而逾時,一律記 `unobserved`(時間不夠)。
- 時窗另外為冷編譯留下限(例如至少 `max(600, floor)`),或在文件裡把第一次編譯排除在 600 秒之外。

引句:「時窗 = min(這次 `--max-seconds` 剩下的秒數, 600);時窗不到 60 秒就不觀測」

## C7 依覆蓋判存活的行,`infect` 事件的 `tests_sha` 帶 `cov:` 前綴,顯示端永遠判過期
severity: major
blocking: 是
場景:`cov_judge` 寫存活事件時,`tests_sha` 是 `"cov:" + self.tests_sha`(見 `_ChoiceKillRun.cov_judge`)。計劃要每個存活都記一筆 `infect` 事件(含不可觀測的),`tests_sha` 欄寫「同存活那一筆」。這種行的 `unobserved`(沒有測試經過)事件就會帶 `cov:` 前綴。
- 顯示端拿它跟 `_choice_tests_sha(guard["tests"], blobs)` 比,前綴讓它們永遠不等。
- 結果印的是「觀測過期(重跑 choice-kill)」,不是「沒有觀測(沒有測試經過)」。重跑也不會好,因為這種行本來就不重跑。
- 開了覆蓋的專案裡,這類行是一個固定比例。

建議改法:`infect` 事件的 `tests_sha` 一律寫不帶前綴的 `kr.tests_sha`,或顯示端比對前先剝 `cov:`。補一個依覆蓋判存活的行的驗收案例。

引句:「`tests_sha`(同存活那一筆)」

## C8 運算元「不含呼叫」的判法漏掉大括號與中括號
severity: minor
blocking: 否
場景:`_choice_atomic` 靠 `_choice_top_level`,而它把成對的 `{}`、`[]`、`()` 內容都剝掉。我實測:
- `_choice_atomic("items.count{it>1}")`、`_choice_atomic("flags[i]")` 都回 True。
- ④ 另外只排除 `(`、`"`、`'`,所以不帶空白的尾隨 lambda 呼叫會被當成「單純的名字」。
- 觀測式先算壞版再算原版,這種運算元會被求值兩次;lambda 有副作用時,測試行為就變了,整批掉到 `unobserved`。
- `x[i]` 影響較小(`get` 重複呼叫)。
- 計劃的承諾是「不含呼叫」,與實際判法不符。

建議改法:④ 的字元黑名單加上 `{`、`[`;或另寫判法只認 `[\w.?!]+` 的原字串,不先經過 `_choice_top_level`。

引句:「每個運算元都不含 `(`、`"`、`'`,且 `_choice_atomic` 為真(含屬性鏈、`?.`、`!!`,不含呼叫、字串與字元字面值、負號字面值、`..` 區間)」

## C9 第二次 `cmd_guard_kill` 呼叫沒寫 `source`,也沒收標準輸出
severity: minor
blocking: 否
場景:既有的 choice-kill 呼叫帶 `source=_CHOICE_KILL_GATE`,並用 `redirect_stdout` 收掉輸出。計劃寫的呼叫有 `...`,沒保證補上這兩樣。依 `cmd_guard_kill` 尾段的程式:
- `source` 缺省且有 `recipes_override` 時,`src_tag` 是 `_SITUATION_RULE_SOURCE`,不是 choice-kill 閘。
- 此時它會以 append 模式開殺傷力帳本檔。
- `results` 是空的,最後印「✓ 全部 killed(0 配方)——綁定測試咬得住」並回 0。
- 這句話出現在 choice-kill 輸出裡是誤導。
- 工作樹有未提交變更的警告也會印到標準輸出。

建議改法:呼叫寫明 `source=_CHOICE_KILL_GATE`,並包 `contextlib.redirect_stdout`,跟 `run()` 一致。

引句:「再呼叫一次 `cmd_guard_kill(..., recipes_override=配方, prep=_InfectPrep(...), prep_only=True)`,包在同一套 `_situation_rule_signals` 裡」

## C10 判成存活的兩個印行處早於觀測,不可能印本次的觀測行
severity: minor
blocking: 否
場景:`finish` 與 `cov_judge` 是在 `run()` 期間逐行印的,觀測要等到全部判完才跑。〈範圍〉1 寫的行順序包含「觀測(有才印)」,這兩處能拿到的只有上一輪帳上的舊事件。
- 同一行在這兩處會先印舊觀測,結尾清單再印新觀測,可能互相矛盾。
- 計劃沒說這兩處要不要傳 `infect=`。

建議改法:這兩處明寫不傳 `infect`,觀測行只出現在 choice-points 與結尾的存活清單。

引句:「存活那行 → 為什麼行為不同(有才印)→ 怎麼殺掉它 → 觀測(有才印)→ 範圍項」

## C11 觀測合併指令跳過了 `_kill_merge_ready` 的前置檢查
severity: minor
blocking: 否
場景:`_kill_merge_ready` 在合併前檢查:名稱檢查、`_secev_tq()` 與結果資料夾的存在、`_choice_merge_too_long`。計劃明說觀測「不用合併快篩」,只取形狀,所以這些檢查都沒有。
- 觀測批用的測試集合可以很大(C1 的全部守衛測試),指令超過 32768 位元組時,照字面就直接丟給 shell。
- 結果是呼叫失敗,被記成「觀測那一次跑不乾淨」,真正原因看不到。

建議改法:觀測批沿用 `_choice_merge_too_long`,過長就分批或記 `unobserved`(指令過長)。把 `tq`、`rdir` 的取得與這些檢查列進〈觀測怎麼跑〉。

引句:「跟 `--no-merge` 無關:觀測只用合併指令的形狀,不用合併快篩」

## C12 觀測樹取的是呼叫當下的 HEAD,不是 `self.head`
severity: minor
blocking: 否
場景:`cmd_guard_kill` 自己做 `rev-parse HEAD` 再建樹。choice-kill 從開始到觀測可能已經過了數十分鐘。這期間有人提交,觀測是在新 HEAD 的程式與測試上跑的,卻用舊的 `new_sha` 和 `tests_sha` 記帳。
- 測試檔有變時,顯示端比對還抓得到。
- 只是正式碼別處有變時,抓不到:`tests_sha` 不含正式碼,觀測結果可能已經不對。
- 既有的壞法判定也有同樣弱點,但觀測把視窗又拉長了最多 600 秒加上前面的全部時間。

建議改法:`infect()` 開跑前比 `git rev-parse HEAD` 與 `self.head`,不等就全部記 `unobserved`(HEAD 已變)。

引句:「這樣沿用 guard kill 每個平台組既有的取指令、建隔離樹(`_isolated_worktree`)、算執行目錄與收尾」

## 對照紀錄(不是發現)
以下幾項我逐條驗過,折法成立:
- `prep_only` 在 `prep.run(mctx)` 之後就 `continue`,不跑任何配方、不做單支基準。`mctx` 帶有 `scratch`、`run_dir`、`wt` 等欄位,足夠 `_InfectPrep` 使用。
- 觀測式的 Kotlin 語意成立:
  - 兩版都丟例外時,只記 `R`,原版例外照丟。
  - 只有原版丟時,先記 `D` 再丟。
  - 只有壞版丟時,記 `D`。
  - `putIfAbsent` 讓每個鍵每個 JVM 只寫第一次。
- 歸因的分批邏輯成立:別批的存活編號被忽略,各批跑在各自的 JVM。
- `p["verdict"]` 在 `finish` 與 `cov_judge` 都能取得,`on_swap` 換候選後 `plan_of[定位]["x"]["mutant"]` 就是現行壞法。
- 建議邊界值例(`total > 100` 壞成 `>=`、`<`、`false`、`true`)我手算,和計劃寫的 100、101、101、100 一致。

最嚴重 severity:major;blocking 共 7 條
