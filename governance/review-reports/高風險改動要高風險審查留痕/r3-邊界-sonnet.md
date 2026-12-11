severity: major

以下共 9 條發現,其中 2 條要擋。

1. 壞時間的規則和停用開關互相打架,環境變數關不掉
   段落:〈做法〉第 4 點。第 4 點最後一個子條與 S7 都寫了「環境變數設遠期,三處一起停」,回退節也一樣。第 4 點的「`ts` 空、缺欄位、不是字串、沒帶時區或讀不動,當成生效日之後」跟它們互相打架。
   引句:「紀錄的 `ts` 是空的、沒有這個欄位、不是字串、沒帶時區或讀不動時,當成生效日之後(往擋的方向判,跟處置閘資安席那條一致)」
   照字面實作,壞時間的紀錄不論環境變數設成什麼都套新規則。環境變數把生效日推到 9999,這種紀錄的時間鍵是空的,仍算「在生效日之後」。
   - 回退與測試總開關對這類紀錄無效。
   - 既有測試會翻紅。`t_code_loop_keep_going_pass_sites_keep_blocks` 的假紀錄見 file: `scripts/test_lumos.py:90811`,內容是 `{"head_sha":…, "status":"passed"}`,沒有 `ts`、也沒有迴圈編號。
   - 它的「留痕有效」與「留痕過時但屬簿記豁免」兩個站點(file: `scripts/test_lumos.py:92190`、`scripts/test_lumos.py:92191`)的①前置斷言 `rc0 == 0`,現在靠這種紀錄放行。依上面的規則,這兩個站點在總開關下會被擋。
   - 先例的處理方式不同。發現記出處那條在 file: `scripts/lumos:21258` 一帶,是「本筆時間有效而且早於生效日」才免擋,壞時間不是用來往擋的方向硬判。
   spec 沒講壞時間和環境變數誰優先。S7、回退節與壞時間規則三者要先定出一致的規則,才能寫斷言。
severity: major
blocking: 是,照字面實作會讓停用開關對一類紀錄失效,並翻紅至少兩個既有站點。

2. 新的原因句會丟掉推送前掛鉤記逃逸帳靠的字串
   段落:〈做法〉第 2 點第二個子條。
   引句:「落下去時帶的原因句用這支判定回的那一句,不用現有「留痕狀態無效」「留痕過時」那兩句。」
   推送前掛鉤用 `grep -q "tier=high 且"` 掃檢查的輸出,判斷要不要自動記 `push-gate-unreviewed` 逃逸帳。見 file: `scripts/hooks/pre-push:683`,標記常數在 file: `scripts/lumos:23314` 的 `_PREPUSH_ESCAPE_MARKERS`。
   - 現有的三種缺留痕原因句都以「tier=high 且」開頭,見 file: `scripts/lumos:92301`、`scripts/lumos:92304`、`scripts/lumos:92309`。
   - spec 的三種新原因句(定錨不是 high、沒記審查等級、沒帶審查迴圈)沒有規定要保留這個開頭。照字面實作,這份計劃新增的主要擋下類型不再觸發逃逸自動記帳。
   - 既有守衛測試只釘「這個 pattern 命中缺留痕句、不命中測試紅那句」(file: `scripts/test_lumos.py:57818`),抓不到這個退化。
   - 做法第 2 點與「推送前掛鉤的總結句…不改」都沒提這個依賴,也沒有對應條款。
severity: major
blocking: 是,照字面實作會讓新擋下類型靜默脫離逃逸帳,而且沒有測試會紅。

3. S7 的提醒與事件沒定義輸出位置與次數
   段落:〈做法〉第 4 點、S7、〈預期值表〉S7。
   引句:「印一行提醒並記一筆事件(tier-match-since-overridden),不靜默。」
   spec 沒寫三件事:提醒印在 stdout 還是 stderr、事件記在哪個 gate 與 kind、同一次檢查最多幾次。
   - 輸出串流:`code-loop check --json` 的既有測試用 `json.loads(r.stdout)` 解析,見 file: `scripts/test_lumos.py:29614` 起的 `t_codeloop_guard_verdict` 情境 2。提醒若印到 stdout 會讓它解析失敗。先例印在 stderr。
   - 掛鉤輸出:掛鉤把輸出用 2>&1 併進 `_cl_out`,見 file: `scripts/hooks/pre-push:666`。提醒文字不能含「tier=high 且」,否則會誤觸逃逸帳。
   - 重複:合併那一側的候選是逐筆試的(`_codeloop_merge_side_record`,file: `scripts/lumos:82605`)。分級比對放進「逐筆試的條件」,而 `_codeloop_record_tier_ok` 又被描述成只回結果的純判定。實作若在判定裡發提醒,「被環境變數放行、但之後沒通過有效性判斷」的候選也會各印一行、各記一筆,而它們最後沒有被認。
   - 事件歸類:事件的 gate 若用 `code-loop`,測試用的 `_clp_events`(file: `scripts/test_lumos.py:28640` 一帶)會把它收進來。
   應規定「只在紀錄最終被認、而且靠環境變數才被認時,每次檢查最多一行一筆」。
severity: minor
blocking: 否,屬預期值精度不足。

4. S7 的「常數在測試裡用過去的日期」做不到,影響清單也會漏
   段落:〈預期值表〉S7,以及第 4 點最後一個子條。
   引句:「生效日常數在測試裡用過去的日期、紀錄時間用現在」
   測試總檔都用子程序跑 lumos(`run_lumos`、`subprocess.run([GRAPHCTL…])`),模組層常數改不動。唯一能改常數的做法是行內載入,即 `_load_lumos_inproc`,見 file: `scripts/test_lumos.py:276`,`_clkg_run` 在 file: `scripts/test_lumos.py:90829` 用它換函式。spec 沒寫。
   - 日期相依:常數定在「合入隔天」。在那之前跑,紀錄時間(提交時間)早於常數,S7 第二組(退回常數、應擋下)與 S6 會因日期不同而時過時不過。先例改用 2030 年的紀錄時間避開(file: `scripts/test_lumos.py:12322`)。
   - 影響清單漏列:「既有測試在總開關下多印多記」只有紀錄時間不早於常數才發生。實作當天跑子集看不到這批斷言,要等日期過了才出現。
   - 規模:以高風險假 repo 加上沒有迴圈編號的通過紀錄為主,約十幾支。`_make_high_tier_repo` 有 17 個呼叫點,另外 t_codeloop_pass_survives_bookkeeping_commits、t_codeloop_guard_verdict 情境 2 也會受影響。不是幾百個。
   - 事件筆數:我沒找到比對這個治理帳事件筆數或逐位元組的既有測試。逐位元組比對的 `_codeloop_gov_log` 測試(file: `scripts/test_lumos.py:170962`)傳固定參數,新增的有預設值參數不影響它。
   - 環境變數比常數早:規則上不提醒,更嚴,spec 沒明說。
severity: minor
blocking: 否

5. S16 的時間畸形輸入沒有指定其餘欄位
   段落:S16 與〈預期值表〉S16。
   引句:「每一種都擋下,程序不丟例外」
   「時間為空字串、缺欄位、不帶時區、數字」這四種,若紀錄其餘欄位是完整合格的(帶迴圈編號、定錨 high),新規則下會放行,不是擋下。只有其餘欄位本來就不合格(例如定錨 light)時,時間畸形才分得出修改前後。spec 沒寫基底紀錄長什麼樣,斷言寫不出來。
   定錨分級是非字串(清單、空字串)時,原因句算「有定錨但不是 high」還是「沒記審查等級」,也沒歸類。
   「不丟例外」可寫成 `Traceback not in stderr` 加 rc==1。型別先判的理由也成立:`_loop_ts_key`(file: `scripts/lumos:22719`)只擋 ValueError,對整數會在 `.replace` 丟 AttributeError。
severity: minor
blocking: 否

6. S17 說原因與事件相同,但事件內文會變
   段落:S17 與〈預期值表〉S17。
   引句:「放行,原因與記的跳過事件跟修改前「沒有紀錄時開著跳過」相同」
   讀程式確認 `_codeloop_marker_skipped`(file: `scripts/lumos:92504`)的路徑:分級不算數時落到 `_codeloop_review_block`,先試合併那一側,再呼叫它。
   - 讀到 `LUMOS_SKIP_CODE_LOOP == "1"` 會記 `gate=code-loop`、`kind=skipped-env`,並印同一行 stderr。這一路確實與修改前同種事件。
   - 但事件內文是 `f"env LUMOS_SKIP_CODE_LOOP=1;原本會擋的理由:{reason}"`,這個 reason 現在是新的分級原因句,不再是「tier=high 且無留痕…」。
   - 所以「原因…相同」字面不成立。斷言應寫成 gate 與 kind 相同、內文前綴相同。
severity: minor
blocking: 否

7. S18 沒講帶 --loop 但沒有審查帳的路徑
   段落:〈做法〉第 3 點第一子條與 S18。
   引句:「拒絕記通過,代碼 high-needs-loop,訊息叫人開 high 迴圈審過再記,不審走 skip。」
   現行 `_codeloop_pass_verify`(file: `scripts/lumos:80524`)在沒有審查帳時直接返回,連編號格式也不查,不論有沒有帶 --loop。新規則字面上也不分,但 S18 的輸入只寫「不帶 --loop」。
   帶了 --loop 時的訊息要不要引用該編號、要不要提醒「那個迴圈的帳在別的工作目錄」,都沒寫。
   造輸入的可行做法:`_make_high_tier_repo(d)` 不建 `.canary-log.jsonl`(docs 目錄由 `_answer_stack_questions` 建好)。用 `_clp_blocked`(file: `scripts/test_lumos.py:28670` 一帶)就能一次斷言 rc2、沒有 marker、沒有放行事件、有 `pass-refused:` 事件。
severity: minor
blocking: 否

8. 〈做法〉第 1 點的既有測試影響清單與實際不符
   段落:〈做法〉第 1 點最後一子條。
   引句:「用兩項解包 `_codeloop_pass_gate`、用三項解包 `_codeloop_pass_verify` 的地方都要跟著改」
   測試總檔裡沒有直接呼叫 `_codeloop_pass_verify` 的地方。實際受影響的集中在 `t_codeloop_pass_choice_skips`:
   - 兩支把 `_codeloop_pass_mech` 換成回布林的替身,見 file: `scripts/test_lumos.py:158704`、`scripts/test_lumos.py:158709`。
   - 兩處用二元組解包 `_codeloop_pass_gate`,見 file: `scripts/test_lumos.py:158706`、`scripts/test_lumos.py:158711`。
   spec 已要求「先搜出全部再數」,所以只是數字描述不準。S13 要求「跟既有測試現在斷言的字串相同」,可指名 `t_codeloop_pass_no_ledger_unchanged`(file: `scripts/test_lumos.py:28694`,斷言「沒有驗」與 nodes 為空)與 `t_codeloop_pass_light_loop`(file: `scripts/test_lumos.py:28928`)。
severity: minor
blocking: 否

9. 〈做法〉每個應發生的事對到條款:漏的項目與「條款不同義」處
   〈做法〉逐點對條款,有對到的大致一致:
   - 第 1 點的寫入對 S15,還原對 S10。
   - 第 2 點三處套用對 S1、S9、S11,三種原因句對 S1、S8、S5。
   - 第 3 點兩種拒絕對 S12、S18。
   - 第 4 點生效日對 S6、S7。
   - S13 與 S15 的第三種輸入(沒有審查帳、非 high)口徑一致:S13 比終端字與結束碼,S15 比檔案欄位與事件位元組。
   沒有條款或預期值對到的行為:
   - 第 1 點「有迴圈編號、帳上每列都沒記分級時 `loop` 照寫、`anchor_tier` 不寫」。S15 沒有這個輸入。
   - 第 2 點新編號用 `_rf_qloop` 引號處理,以及句尾「這個編號已經用過就換一個沒用過的」。原編號以 `-high` 結尾時會印出 `<原編號>-high`,spec 沒特別處理,雖然不是死路,但沒有斷言。
   - 第 2 點合併那一側同時有「分級不算數」與「有效性不過」的候選時,最後回哪一句原因,spec 沒定。S11 只涵蓋單一原因。
   - 第 2 點「表態那邊行為不變」。沒有新條款,只靠既有的 `t_codeloop_check_merge_side_dispositions`(file: `scripts/test_lumos.py:29587`)。
   - 第 4 點「環境變數是帶時區的時間」的合法形式、「環境變數是空的」,以及壞時間在記通過那一側(時間參數取不到時)。S7 只有純日期、不帶時區、亂字。
   另外提醒:S12 之後,S1、S2、S9、S10、S11 要的「分級 light 的 high 紀錄」已不能靠工具本身產出,必須手寫紀錄檔或治理帳事件。既有測試有手寫範例,見 `t_codeloop_check_merge_side_pass` 的做法。
severity: minor
blocking: 否

交叉引用我都核對過:〈不做〉、〈回退〉、S14、S17、S18 都存在,r2-intake 的出處也對得上。Issue 的「修好條件」跟 S1、S2 吻合。`Systems/pitfalls-code-loop` 沒有合約節,所以沒有可被破壞的合約。

實務隱患逐類:
- 守衛面:有隱患,見第 1、2 條。
- 併發與多工作目錄:無新增。審查帳不進版控的取捨 spec 已明講,並掛了 2027-03-01 的回頭條件。
- 效能與記憶體:無。新增一次 `git show` 取時間,審查帳讀取沿用既有的單趟過濾。
- 資安、金流、對外送出:無,spec 已排除。

最嚴重等級:要擋,blocking 共 2 條。
