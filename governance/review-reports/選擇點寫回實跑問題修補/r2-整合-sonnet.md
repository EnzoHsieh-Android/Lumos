severity: major

固定席節點判讀:
- 〈Systems/guard-kill〉的 `★INVARIANT★ guard kill rc 優先序`:不影響。`_kill_measure_singles` 回 False 時,呼叫端 `_KillPrep._measure` 不看回傳值,所以 rc 不會變。新增的「⚠」訊息走標準錯誤,也沒改 rc。
- 〈Systems/guard-kill〉的 `★INVARIANT★ guard kill --json` 純度:不影響。這份設計只新增標準錯誤輸出,不碰標準輸出。
- 〈Systems/規格閘〉:已逐條讀過,沒有 KEY 行宣稱「沒有來源才寫頂層」。講這件事的只有父條款候選那一條 WHY,spec 範圍 6 已列要改。

各節讀完:〈白話〉、〈為什麼〉、〈實測〉、〈用詞〉、〈不做〉、〈回退〉、〈審計修正紀錄〉已讀,無 finding。排序數字我用 `_rank_tokenize` 加 NFKC 重算,spec 的 S2 預期值 0.65、0.48、0 與全形半形同分都成立。

1. 漏列一支必翻紅的既有測試 `t_situation_rule_point`
severity: major
blocking: 是。照 spec 字面實作後,這支測試在 CI 會紅,而範圍 6 沒要實作者去改它。
範圍 6 只點名 `t_situation_rule_point_parent_from_reach` 和 `t_situation_rule_point_parent_csharp`。
引句:「`t_situation_rule_point_parent_csharp` 的兩個沒有範圍候選案改成離開碼 2,補救提示的字樣斷言照留。」
file: `scripts/test_lumos.py:158940-158951`。內部函式 `point(i)` 不帶 `--parent`、只帶 `--gap spec-missing`。
- 夾具是沒開覆蓋的 Kotlin,帳上沒有覆蓋回指,正是範圍 3 要擋下的「沒有來源」。
- 註解寫著「沒開覆蓋 → 照舊寫成最後一條頂層」。
- 接著 `point(1)` 預期 rc 0 並寫入 S3,`point(2)` 也預期 rc 0。
- 改完後兩者都會回 2,這支測試要補 `--parent none` 或改期望。

2. S12 與兩條回頭日的量法,讀不到 `--reach-only` 的 `cov_cached`
severity: major
blocking: 是。S12 第三步與 REVISIT 的量測在現有帳上做不出來,驗收會卡住或被人亂填。
引句:「第二次 run 那筆 `cov_cached` 應等於第一次留下的支數」
S12 與預期值表都用 `choice-kill --reach-only` 跑兩次,再讀 `cov_cached`。REVISIT 第一條也說要讀「那幾筆 run 的 cov_cached 與 cov_secs」。
file: `scripts/lumos:93857-93858`。`--reach-only` 記的是 kind `reach-run`,不是 `run`。事件只帶 `cov_secs`、`cov` 等欄位,`cov_fields()` 的結果被 `if k == "cov"` 濾掉,所以沒有 `cov_cached`。
file: `scripts/lumos:91821-91822`。`cov_cached` 只出現在一般 `run` 那筆。
spec 範圍 4 說「不加帳欄」,所以 S12 第三步與 REVISIT 的量法都量不到。
三擇一:S12 改用一般 `choice-kill` 跑法、改用 `.exec` 檔數對照,或讓 `reach-run` 帶 `cov_cached`。

3. 範圍 1 改了 `_situation_rule_cands_reach` 的簽名,但沒列直接呼叫它的既有測試
severity: major
⚠
blocking: 是。若新參數是必填,這支測試會 TypeError。是否必填 spec 沒寫,所以標 ⚠。
引句:「`_situation_rule_cands_reach` 多收 repo 根、被讀版本與這一行(檔與這次的壞法)」
file: `scripts/test_lumos.py:159305`。`t_situation_rule_point_parent_from_reach` 開頭直接呼叫 `m0._situation_rule_cands_reach(info0, f"{_SUB_P}.md", text0)`,只傳三個位置參數。
- 這個直接呼叫不在範圍 6 對該測試的修改清單裡。
- spec 要明講新參數必須是選用(預設不做「程式那一半」判斷),或把這處呼叫列進要改的清單。

4. 沒有來源的新訊息改走標準錯誤,但範圍 6 說斷言「照留」
severity: minor
blocking: 否。第一次跑測試就會紅,只是 spec 的「照留」誤導人。
- 原本的提示是確認畫面的 `lines`,印在標準輸出。新訊息走 `_situation_rule_say`,印在標準錯誤(`scripts/lumos:87442-87444`,spec 範圍 3 也寫標準錯誤)。
- 但這幾處斷言查的是 `out` 或 `r.stdout`:`scripts/test_lumos.py:159352`、`159385`、`159477-159478`、`159505-159506`。
- 範圍 6 寫的是「字樣斷言照留」,沒說要從 stdout 搬到 stderr。

5. 範圍 6 的說明清單漏列講舊行為的地方
severity: minor
blocking: 否。漏掉的句子只是不完整,不會教人做被擋的事。
- file: `skills/lumos-code-loop/SKILL.md:16`。這句寫「父條款由工具自動帶——Kotlin 照覆蓋回指、C# 照計劃範圍——多條時擋下請人帶 `--parent S<n>`」。
- 改完後還有「沒有來源也擋下、要 `--parent none`」與「測試變動前也擋下」,這句沒有涵蓋。範圍 6 的手冊清單只有 `06-代碼審與推送.md` 與 `csharp-idioms`。
- file: `scripts/lumos:32747-32755`。`_kill_measure_singles` 的 docstring 寫「比剩下的總時限多 → 不量了、回 False」,加了 `partial` 後這句不再總是對,範圍 6 的 docstring 清單沒列它。
- `Systems/guard-kill.md:71` 那條 WHY 寫著舊簽名 `_kill_measure_singles(c, uniq, cmd_of, remaining, wrap=None, after=None)`,範圍 6 只說「量基準那一段」,沒明講要改簽名。

6. S8 的「12 到 19 秒」下界不對
severity: minor
blocking: 否。假夾具若進入時只剩 12 秒或更少,S8 會紅。
引句:「進入時剩下約 12 到 19 秒之間都落在量 3 到 5 支」
- 照 spec 的規則算,每支 3 秒、進入時剩下 R。第三支開始前剩 R-6;要多於 R/2 才量,R=12 時剛好等於 6,不成立,只量 2 支,不到 S8 要的「至少 3」。
- R=13 量 3 支,R=19 量 4 支。下界應是大於 12。
- 假 Gradle 在進入量基準前還會先花時間,實際進入值比 `--max-seconds 19` 低,離 12 很近。

7. 「最多一半時間花在量基準」沒有機制保證
severity: minor
blocking: 否。最壞是白量,下次跑還能接著量,但前提不成立。
引句:「這次最多一半時間花在量基準」
file: `scripts/lumos:32775`。每支的上限是 `cap = min(full, max(remaining(), 1.0))`,`full` 至少 600 秒。`partial` 只在「開量下一支之前」判斷。
- 剩下的時間只比 R/2 多一點時,下一支仍可以跑到用光時限。第一支還可能含冷編譯。
- 用光之後,分析那一道會判「時間不夠」,整批變 unknown。範圍 4 想避免的白量就是這個。
- 範圍 4 與〈依據來源〉那一列的「留一半給分析與壞法」,要嘛把 `cap` 也限在一半以內,要嘛把這句改成「開量下一支之前的門檻」。

8. 「測試變動前」候選為空或清單被截斷時的去向沒寫
severity: minor
blocking: 否。實作者要自己選,選錯的後果只是訊息不準。
引句:「最後算得出候選的,回新的狀態「測試變動前」(帶候選);是「沒有條款經過」的,照沒有來源走範圍 3。」
- 現有函式在 `scripts/lumos:94613-94622` 另有兩條路:清單被截斷回 `truncated`,經過的條款都在別份計劃時候選為空。
- spec 只說「覆蓋不明、截斷的判法都不變」,沒說候選為空時要走「帳上經過這一行的條款都不在這份計劃」那句,還是回「測試變動前」帶空清單。

9. 驗收條款與預期值表缺 S9、S10 的編號
severity: minor
blocking: 否。只是接手的人讀不出是刻意刪掉還是漏了。
引句:「[S8] 當假 Gradle 專案的 choice-kill 開覆蓋、六支守的測試每支要 3 秒而總時限 19 秒」
- 驗收條款從 S8 直接跳到 S11,預期值表也一樣。
- 〈審計修正紀錄〉只說拿掉了帳欄,沒交代 S9、S10 是不是刪掉。

10. RETIRE-IF 第二條的度量沒有基準值
severity: minor
blocking: 否。
引句:「連續一個月 run 那筆開了覆蓋而且 `cov_cached` 是 0 的次數沒有減少。」
- 全新複本的第一次 run,`cov_cached` 本來就是 0。
- 條件沒有寫「改動前一個月」的次數怎麼取,也沒寫分母。
- `cov_cached` 只在 `cov != "off"` 時才有,缺欄位讀成 0(`scripts/lumos:91820-91822` 的註解),所以沒開覆蓋的 run 也會被混進去,除非條件寫「開了覆蓋」。

逐項回應審查要求:
- (a) grep 結果:範圍 6 另外漏列的只有 finding 5 那幾處。其餘講舊行為的字樣都在清單裡:`scripts/lumos:98218`、`98225`、`97416`、`93962` 起的 `_CHOICE_PUSH_FIX`、`92909` 的收尾句、`06-代碼審與推送.md:24` 與 `26`、`csharp-idioms/SKILL.md:619`、`Systems/規格閘.md:186`。
- (b) 其他測試:`t_situation_rule_point_gap_kotlin` 與 `t_situation_rule_point_gap_csharp` 都帶 `--parent`,不受影響。S9 的 `gov --stats` 測試、S10 的 `t_choice_survivor_hints_mention_parent` 在 help 保留「不再一律寫成最後一條」時不翻紅。`_kill_measure_singles` 的既有測試都不帶 `partial`,不翻紅。
- (c) 舊計劃 S5、S7、S10 與新條款沒有互相矛盾而沒交代的地方。
- (d) 實跑紀錄〈列給人裁的〉七條都有去向:修、列為後續、或寫進〈不做〉。
- (e) 〈依據來源〉引用的本 repo 檔案與節點都支撐該列的依據,沒有 finding。
- (f) `cov_cached`、`cov_secs` 記在一般 `run` 事件上(`reach-run` 只有 `cov_secs`,見 finding 2)。`parent_via` 記在 `situation-rule` 人裁事件上,欄位都存在。

實務隱患:
- 資源:新增一次 `_choice_tree_oids(rr, head_sha)`,可能是整棵舊提交的樹。spec 沒說這次讀 git 要帶 `_situation_rule_point_seg` 那條時限,即使人帶了 `--parent` 這條路也會多讀,與「帶了 `--parent` 的路一字不改」不完全一致。⚠ 判不準影響大小,所以不列 finding。
- 併發、資安、金流、不可逆:無。計劃與帳只在擋下前讀、不寫,新訊息只印本機計劃裡的條款文字,沿用既有 `show()`。

最嚴重 severity:major;blocking 共 3 條(finding 1、2、3)。
