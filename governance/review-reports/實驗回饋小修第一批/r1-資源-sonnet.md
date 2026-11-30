severity: major

這份 spec 是審查對象。已逐節讀完,並對照 `scripts/lumos` 現況查證。首輪前掃已修過的五項(過濾式、need 取 max、2 倍時限、`--part` 份數變動、兩句橫幅)不重報。

## 逐節結論

- 〈白話〉、〈為什麼〉、〈舊否決比對〉、〈用詞〉:已讀,無 finding。
- 引用目標都存在。`_codeloop_record_valid_ex` 在 `scripts/lumos:76816`,`_codeloop_bookkeeping_code` 在 `:76892`,`_kill_merge_ready` 在 `:29897`,`_kt_bj_howto` 在 `:77417`。
- 〈範圍〉1 的過濾式說法與現況相符。`:76854` 確實是 `if f not in _BOOKKEEPING_FILES`,也確實少了 `_codeloop_bookkeeping_code` 的 100755 檢查。
- 刪除或改名放行清單時,模式檢查接得住。diff 用 `--no-renames`,改名等於「刪舊檔加新檔」,新路徑不在簿記清單,仍判過期。刪除(`000000`)判有效,但之後推送閘讀不到放行會擋,屬於往安全側失敗。
- 沒新增 git 呼叫。模式檢查沿用同一份 `--raw` 輸出,所以不增加 git 逾時面。
- 淺 clone 找不到記錄提交時,走 `_codeloop_missing_commit`,不受這批影響。

## Findings

severity: major
blocking: 是(判準:設計宣稱時限門放寬仍安全,但最壞時序下會把剩餘時限全燒在注定逾時的合併基準上,而且失去「調大時限」提示)
- 位置:〈範圍〉2 與〈實務隱患〉「時限門放寬」。
- 問題:全部基準已在 `c.baselines` 時,`need` 降成固定 1 支(15 秒),不管有幾支。但閘後面的 `_kill_merge_base` 會跑一次涵蓋整個合併道的合併基準,逾時上限是 `min(max(單支基準總和×2, floor), 剩餘時限)`(`scripts/lumos:29004`、`:30024`)。`floor` 至少 600 秒。
- 最壞時序:覆蓋快取全命中 169 支,剩餘時限 60 秒。
  - 新閘:`need`=15,放行。
  - 合併基準:上限被夾成約 60 秒,實際要數百秒,逾時,印「合併基準逾時」後 `_kill_merge_off(quiet=True)`。
  - 之後:60 秒被整段燒光,逐支退路沒時間可用,而且沒有舊的「時限不夠、要先量齊 N 支」提示。
- 舊行為雖然也跑不完,但會明講要調大時限。
- 查證:`_choice_merge_base_cap` 的上限只受剩餘時限夾住,不看閘的估算。spec 只用「`_CHOICE_MERGE_BUDGET_K` 留了餘裕」論證,沒有用已知的單支耗時。
- 建議:基準都已有時,`need` 至少要用 `sum(c.baselines[...][2])` 之類已知耗時估合併基準。這是可得的實測值,不必猜單價。
引句:「降到 0 會在剩 1 秒時照樣放行、合併基準必然逾時」

severity: major
blocking: 是(判準:新步驟照 stderr 提示逐字操作會印出錯的分份,盲判材料漏格)
- 位置:〈範圍〉3。
- 問題:spec 把步驟①改成 `--template --missing`,並要求「每一份都印出來」。但 `_cmd_codeloop_bj_template` 的 stderr 提示(`scripts/lumos:77815`)固定印「其餘用 --part k」,沒帶 `--missing`。
- 分份是對「picked」清單切的,`--missing` 與預設的清單不同。
  - 例:缺 50 段,預設總共 120 段,`_KT_BJ_PART_MAX` 假設為 40。
  - 步驟①印出 `--missing` 的第 1 份(缺的前 40 段),再照提示跑 `--part 2`(不帶 `--missing`),拿到的是預設清單的第 2 份,裡面多半是已判過的格。
  - 結果是缺的後 10 段沒被派工,推送前仍擋,又得重來一輪。
  - 反過來,份數多時 `--part 3` 在 `--missing` 下可能直接「超出份數」。
- spec 只改 `_kt_bj_howto`,沒提這句提示,也沒有對應測試。S4 只驗步驟①含 `--missing`。
- 建議:stderr 的 rest 提示要帶回同一個 mode 旗標,S4 補一條 `--part 2` 帶 `--missing`。
引句:「全部派完、全部收回才逐份寫回」

severity: minor
blocking: 否(判準:只影響提示字樣,不影響判定)
- 位置:〈範圍〉2 的 `c.merge_need`。
- 問題:`c.merge_need` 是「帶大時限重跑」的提示。`_kill_measure_singles` 的註解寫明「帶大時限重跑時是新的一次呼叫,基準要從頭全部量」。
- spec 只寫「只算缺的支數」,沒說缺的是哪個時點的。若實作者取迴圈內的 `left`(`:30106`),它會隨已量支數遞減。
- 例:20 支未快取,量完 10 支後收手,提示「要先量齊 10 支」,重跑實際要 20 支,使用者會連續調不夠大。
- 建議:寫明取「進入量基準前缺基準的支數」,並加一個「量到一半收手」的案例。
引句:「同樣改成只算缺的支數」

severity: minor
blocking: 否(判準:貼上即報錯、有明確訊息,不是靜默失敗)
- 位置:〈範圍〉1 的提交提示。
- 問題:`_codeloop_print_dirty_bookkeeping`(`:74815`)印的是 `git commit -m … -- <路徑>`。放行清單在專案第一次 `lint-waive` 時是未追蹤檔。
- 實測:對未追蹤路徑下 `git commit -- 路徑` 回 `error: pathspec … did not match any file(s) known to git`,rc=1,整行貼上什麼都不會提交。
- 提示文字還寫「漏掉哪個推送都會被擋」。
- 建議:未追蹤的放行清單要多印 `git add`,或把提交指令改成 `git add -- … && git commit …`。
引句:「那份清單也把放行清單列進去(不然照提示只提交治理帳,CI 讀不到放行)」

severity: minor
blocking: 否(判準:文件與守衛測試的落差,改的時候會當場紅,不會悄悄放行)
- 位置:〈範圍〉1 與 5。
- 問題:spec 只列兩處文字要改,但 repo 裡還有四處依賴舊說法:
  - `scripts/lumos:17446` 的推送擋下尾句「放行檔不是帳本檔」。
  - `docs/lumos-toolchain-knowledge/Projects/改動選擇點都要有需求守住_計劃.md:161`。
  - `docs/lumos-toolchain-knowledge/Projects/代碼審通過前自動跑選擇點_計劃.md:21`。
  - `scripts/test_lumos.py:145793` 的 `t_choice_docs_ledger_order`。它要求 `SKILL.md` 必含「通過後只提交治理帳」與「lint-waive 與 choice-kill 都在 `code-loop pass` 之前做」。
- 依 S2,通過後本來就要提交放行清單,與「只提交治理帳」互相矛盾。實作者要嘛讓守衛測試紅,要嘛保留矛盾句。
- spec 沒說這支測試怎麼改,也沒列入驗收。
- 建議:補進〈範圍〉5,明寫要改的字串和測試期望。
引句:「那句改成放行清單提交不會讓留痕失效」

severity: minor
blocking: 否(判準:屬已承認並附撤除條件的取捨,不新增攻擊面;依單人單機的威脅模型放行)
- 位置:〈實務隱患〉夾帶。⚠ 判不準是否值得追。
- 問題:改動前,通過後的任何放行(含 AI 無互動終端放的)都會逼重新審查。改動後,AI 放行只會在小結與健檢被列出,不再擋。
- 例:審查通過後,AI 補一筆 `lint-waive` 讓本來會擋推送的新增告警或選擇點存活放行,留痕仍有效,審查員沒看過這筆放行。
- spec 明確承認這點(RETIRE-IF 有寫)。
- 若要補強,可把「AI 放行且尚未被 `--ack`」併入推送前小結的顯式提示,而非只在健檢列出。
引句:「AI 放的會在推送前小結與健檢一直列出」

## 實務隱患鏡頭(逐類)

- 時限與中斷:見第一條 major。合併時限門的行為在「剩餘剛好等於 15 秒」前後沒有尖點問題(小於就擋,等於就過),問題在後段合併基準。
- 中斷:`choice-kill` 被中斷時 `cmd_guard_kill` 照舊回碼。〈範圍〉4 只動兩句 stderr,不動 `rc`(`:28796`、`:28804`,`rc` 不變),所以無新問題。choice-kill 呼叫端不接回傳碼,且 stdout 已重導(`:81329`),不影響。
- 留痕有效性的 git 逾時與淺 clone:無新增。判斷沿用同一份 `--raw` 輸出,逾時走 `unsure=True`。
- 同一範圍同時有治理帳與放行清單:`files` 同時含兩者,過濾後只剩 `_BOOKKEEPING_FILES` 以外的那份,可能是空 dict,回 `False`,判有效。
- 盲判分份在寫回途中份數變動:spec 以「先全印完再寫回」處理,方向對,但被第二條 major 的提示缺漏破功。
- 併發:單人依序操作,已排除,無異議。
- 金流、對外送出、不可逆:無,因為只動本機判斷與訊息。

最嚴重 severity:major;blocking 共 2 條
