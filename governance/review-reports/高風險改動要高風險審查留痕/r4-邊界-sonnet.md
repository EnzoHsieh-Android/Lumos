severity: minor

審稿結論:這份稿子站得住。spec 點名的函式、常數、指令旗標我都對過程式,沒有缺的。我也沒找到會讓實作者做出壞系統的洞,下面 6 條都只是補寫就能避開的缺口。

已核對存在、且描述與程式相符:
- 函式與常數:`_codeloop_guard_verdict`、`_codeloop_mark_from_event`、`_codeloop_pass_verify`、`_codeloop_pass_mech`、`_codeloop_pass_gate`、`_codeloop_review_block`、`_codeloop_merge_side_record`、`_codeloop_pass_shape`、`_codeloop_refusal`、`_rf_qloop`、`_loop_anchor_tier`、`_FINDING_SEAT_SINCE`、`_finding_seat_since_key`、`_loop_ts_key`、`_PREPUSH_ESCAPE_MARKERS` 都在 `scripts/lumos`。
- 指令:`lumos loop next` 有 `--tier {light,standard,high}` 與 `--orchestrator {claude,codex}`。
- 現況描述:沒有知識庫時 `loop next` 真的被擋,訊息是「找不到知識圖譜」。記通過寫入的 `ts` 確實是 HEAD 的 committer date。
- 改簽名要動的測試:`_codeloop_pass_mech` 與 `_codeloop_pass_gate` 的既有呼叫端、替身各兩處都在 `t_codeloop_pass_choice_skips`,沒有測試直接呼叫 `_codeloop_pass_verify`。
- 其他:`[keeps]` 那支 `t_codeloop_check_merge_side_dispositions` 存在,S14 點名的筆記與技能頁都在。

**逐條 finding**

1. S20 預期值表的字面寫法無法照斷言
   - 位置:S20 的預期值表那一列。
   - 問題:表裡寫「各有一行以『tier=high 且』開頭」。實際輸出是 `⚠ code-loop check: BLOCKED——…(分支…,版本…):{reason}`,marker 在行中間,不在行首。做法第 2 點和條款文字說的是「原因句以它開頭」,沒錯。表那一列照字面寫成「某一行 startswith」的測試會永遠紅。
   - 引句:「三種擋下的輸出各有一行以」
   - file: `scripts/lumos:92945-92957` `_cl_say_block` 預設分支用 `print(f"⚠ code-loop check: BLOCKED——…:{reason}")`。
   - file: `scripts/hooks/pre-push:683` 掛鉤是對整份輸出做 `grep -q "tier=high 且"`,不要求行首。
   - 建議:表那一列改成「輸出含…,且原因句本身以它開頭」。
severity: minor
   - blocking: 否(實作者看條款本文不會做錯,只是表那一列寫不成測試)

2. 補足規則靠既有的 20 個提交視窗,spec 沒講這個上限
   - 位置:做法第 2 點的補足規則、S19、實務隱患「分兩次推的分支」。
   - 問題:候選事件只取 `head_sha` 落在 p2 第一母鏈往回 20 個提交內的。「較早那一筆」依定義比較舊,最容易掉出視窗。第一次推的審查之後,分支再加超過 20 個提交就補足不了,合併後照樣被擋。spec 把這條當成「照規矩分兩次推」的解法,卻只在「視窗會伸進主線」那一頭提到視窗,沒說另一頭的上限。S19 的三組輸入也都沒測超出視窗。
   - 引句:「候選事件裡狀態是通過、帶迴圈編號、定錨剛好是 high,而且紀錄的提交不在主線上」
   - file: `scripts/lumos:82482` `_MERGE_SIDE_WINDOW = 20`。
   - file: `scripts/lumos:82605-82630` `cands = [ev for ev in _codeliip...]` 實際是 `ev["head_sha"] in window`,視窗由 `rev-list --first-parent -n 20 p2` 產生。
   - 建議:二選一,在實務隱患節寫明「視窗外補足不了、補救同交界情況」,或讓補足規則另走不限視窗的路。
severity: minor
   - blocking: 否(上限是既有行為,後果是多擋而不是放漏,補救路徑已存在)

3. 生效日被推遲的提醒行沒釘字面,可能被掛鉤濾掉
   - 位置:做法第 4 點「提醒與事件怎麼發」、S7、回退第一條。
   - 問題:回退節靠「看得到提醒」確認開關有沒有真的生效。但推送前掛鉤在放行(rc=0)時只轉印含 `提醒|受波及合約測試|表態閘|安全證據` 的行。spec 沒規定提醒行必含「提醒」二字,S7 也沒釘字面。實作者寫成「注意:…」之類,本機推送時使用者就看不到,S7 的測試用直接呼叫也驗不出來。
   - 引句:「判定那一支只回旗標。推送閘判定把旗標放進判定結果的一個欄位」
   - file: `scripts/hooks/pre-push:36` `_cl_ok_forward_re='提醒|受波及合約測試|表態閘|安全證據'`。
   - file: `scripts/hooks/pre-push:709` rc=0 時 `grep -E "$_cl_ok_forward_re"` 只轉印匹配的行。
   - file: `scripts/lumos:21266` 先例的提醒行以「提醒:環境變數 …」開頭。
   - 建議:S7 與做法第 4 點寫明提醒行以「提醒:」開頭。
severity: minor
   - blocking: 否(事件照記,只是本機看不到提醒)

4. 與做法第 3 點正面衝突的既有測試沒被點名
   - 位置:做法第 1 點末兩項(「會動到既有測試」)、做法第 4 點「既有測試的定時問題」。
   - 問題:spec 估計受影響測試時只數了「造高風險假專案輔助函式」的呼叫點,漏了不走那個輔助函式的。`_lcp_inproc(root, "pass", tier="high")` 用假的 pitfalls 回 high,沒有審查帳,斷言「pass 照樣 rc0、寫留痕」。這正是做法第 3 點第一條(沒有審查帳的 high 一律拒絕)要翻轉的行為。現在靠總開關把環境變數放到遠期才綠,斷言本身的意圖與新規則矛盾。其他測試是「過了日期後多出提醒」,這支是「斷言內容與新規則相反」,應該明列、改寫成拒絕版,不該靠開關遮著。
   - 引句:「估計是十幾支(造高風險假專案的輔助函式有 17 個呼叫點)」
   - file: `scripts/test_lumos.py:138733-138736` ⑨b `tier=high 沒留痕 → pass 照樣 rc0、寫留痕、不記擋下`,在 `t_codeloop_pass_requires_clean_mechanical`。
   - 順帶:`_make_high_tier_repo(` 在測試總檔共 17 行,其中一行是 def,實際是 16 個呼叫點(`scripts/test_lumos.py:29208`)。
severity: minor
   - blocking: 否(spec 已要求實作時重搜、寫進驗證紀錄,這支補進清單即可)

5. 新原因句內嵌的外來值只說「清控制字元那支」,沒點名是哪一支
   - 位置:做法第 2 點「欄位長得不對時」那段。
   - 問題:專案裡有兩支清理函式。`_esc_clean` 只清控制字元,`_out_clean` 另外拆開 `_PREPUSH_ESCAPE_MARKERS` 的兩串字。新原因句會帶迴圈編號與定錨值。本 repo 的迴圈編號常是中文描述名,例如 `code-規格閘實跑兩毛病`。具體失敗場景:編號含「受波及合約的測試沒過」,用 `_esc_clean`(`_rf_qloop` 內部就是它)時,那串字會命中掛鉤 `scripts/hooks/pre-push:679` 的第一個 `grep -q`。掛鉤會把這次擋下記成合約測試紅的逃逸,不記「高風險缺審查留痕」。機率低,但 spec 是在要求實作者選一支函式。
   - 引句:「印出來的值先過清控制字元那支」
   - file: `scripts/lumos:23317-23324` `_out_clean` 會拆開兩串 marker;`scripts/lumos:21150-21154` `_rf_qloop` 只用 `_esc_clean`。
   - 建議:寫明值走 `_out_clean`,或寫明只有原因句前綴要保留 marker、值內的 marker 允許被拆開。
severity: minor
   - blocking: 否(威脅模型不防蓄意造假,只影響逃逸帳歸類)

6. 「現成找知識庫那一支」沒指名,相對於 cwd 還是 repo_root 也沒講
   - 位置:做法第 3 點第一條。
   - 問題:判斷「專案連知識庫都沒有」要用的函式沒指名。`code-loop pass` 有 `--repo`,審查帳路徑 `docs/.canary-log.jsonl` 是以 repo_root 拼的,而現成的找知識庫函式是從 cwd 往上找。S18 另一組(專案沒有知識庫)若 cwd 與 `--repo` 不同,兩種做法判出的結果會不同。實作者得自己選,而 spec 沒要求用 repo_root。
   - 引句:「專案連知識庫都沒有時(用現成找知識庫那一支判)」
   - file: `scripts/lumos:8040-8059` `_secinv_select_vault` 以 cwd 為起點,找不到回「找不到知識圖譜(docs/*-knowledge),用 --vault 指定」。
   - file: `scripts/lumos:80526` `_codeloop_pass_verify` 以 `Path(repo_root)/"docs"/".canary-log.jsonl"` 判審查帳。
   - 建議:點名函式,並寫明以 repo_root 為起點。
severity: minor
   - blocking: 否

**每條固定席節點的判定**
- `Issues/高風險改動用輕量審查通過也能推送`:這份設計正是它的修好條件,不影響,是補洞。
- `Systems/reversibility-governance-ledger`:不影響行為。只有新增 `pass-refused:tier-mismatch` 與 `pass-refused:high-needs-loop` 兩個代碼,會併進該節點講的「硬擋 code-loop」計數。S14 已列要補那一行,而且該節點寫明要數就讀原檔,新代碼不會破壞它的合約。
- `Systems/loop-convergence-recording`:不影響。新增的 `("code-loop","warned")` 事件不在 `_codeloop_ledger_events` 的 `passed/skipped` 範圍,不會被誤讀成留痕。`_loop_close_stamps` 讀的 `nodes` 寫法不變。
- `Systems/pitfalls-code-loop`:不影響既有行為,因為新規則被生效日與環境變數開關包住。S14 已列要同步講記通過前驗證的段落。

**實務隱患鏡頭(守衛面,放行條件)**
- 判錯方向:
  - 該擋沒擋:三個認紀錄的地方走同一支判定,spec 有逐處條款。我另外查了 `_codeloop_read` 的所有呼叫端,只有 `_codeloop_guard_verdict` 與表態那邊,沒有第四個認通過紀錄的地方。
  - 不該擋卻擋:已用 high 迴圈審過的推送有 S3、S13 護著。留下的多擋風險是 finding 2 的視窗,以及記通過與推送算分級範圍不同的既有落差(spec 已在風險節承認)。
- 相容與遷移:舊版工具寫的紀錄沒有定錨分級,新版一律不算數,補救指令寫在原因句裡。生效日用 committer date 切,spec 也承認 rebase 後會變新規則,是設計取捨。
- 不可逆:紀錄新增欄位在沒值時省略,既有位元組比對測試不受影響(我核對了 `_codeloop_gov_log` 的既有位元組測試)。回退只要把生效日改到遠期。
- 效能:合併那一側逐筆試最多 20 筆,每筆多一次 `git merge-base --is-ancestor`,受 `_DISP_BUDGET = 20.0` 秒限制,逾時當判不完、不認,只會多擋、不會放漏。
- 資安、金流、對外送出:無。紀錄自報分級屬威脅模型明講不防的範圍,也沒有新增外送。
- 併發與多語系:依範圍提醒不報。

最嚴重等級是 minor;共 6 條,blocking 共 0 條。
