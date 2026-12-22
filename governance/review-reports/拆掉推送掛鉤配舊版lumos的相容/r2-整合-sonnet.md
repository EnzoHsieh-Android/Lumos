severity: major

整體判斷:握手本身照字面實作可行。我在 repo 副本實跑 `lumos hook-api`,舊 lumos 回 2、訊息印在標準錯誤,與〈依據來源〉第 5 列一致。真正的洞在握手帶出的連鎖效應:〈範圍〉9 的測試清單漏了好幾支必紅的測試,新子指令會踩兩支既有測試,還有幾個折入時新引進的矛盾。

**1. 〈範圍〉9「測試的增刪改」漏列多支會紅的測試**
severity: major
blocking: 是。握手一律擋下「印出的不是那個格式」,而這幾支測試的假 lumos 對 `hook-api` 都是靜默回 0。
引句:「假 lumos `_PPC_FAKE`:認 `hook-api`(預設印第 1 版;測試用環境變數讓它扮舊版)」
- 這份清單只處理 `_PPC_FAKE`,但測試總檔裡至少還有四種自寫的假 lumos,結尾都是 `sys.exit(0)` 且不認 `hook-api`。
- file: `scripts/test_lumos.py:97695` `_dr_hook_fakes` 的假 lumos。使用者有 5 支:`t_prepush_and_ci_wire_drift_check`、`t_prepush_drift_range_ref_shapes`、`t_prepush_drift_start_mainline_shapes`、`t_note_audit_reread_check_wired`、`t_reread_block_hook_and_ci_wiring`。
- file: `scripts/test_lumos.py:36876` `t_prepush_computes_impact_once` 的行內假 lumos。照字面實作後 `impact --diff` 呼叫次數是 0,斷言「只准算一次」會紅。
- file: `scripts/test_lumos.py:83238` `t_prepush_runs_home_check` 的假 lumos,期待 `home check` 被叫到。
- file: `scripts/test_lumos.py:36827` `t_codeloop_guard_prepush` 情境 E 的假 lumos,期待 `code-loop check` rc=2 時 fail-open 回 0。握手會擋成 1。
- file: `scripts/test_lumos.py:135946` `t_secev_r1_hook_tags_same_commit_once` 斷言舊 lumos 印「安全證據那一道沒判」。〈範圍〉4 拿掉那句提醒後必紅。
- 〈範圍〉9 末條「實作前先跑 `-k prepush`、`-k push_summary`、`-k contract_diff`、`-k secret_scan`」也兜不住:
  - `t_note_audit_reread_check_wired`、`t_reread_block_hook_and_ci_wiring`、`t_secev_r1_hook_tags_same_commit_once` 的函式名不含這四個關鍵字,篩不到。
  - 該條說「實作前先跑」,但實作前測試全綠,「實際紅的清單」要實作後才會出現。時機寫反了。

**2. 新子指令 `lumos hook-api` 會讓兩支既有測試紅,計劃沒提**
severity: major
blocking: 是。
引句:「新增子指令 `lumos hook-api`,不讀設定、不碰 git,只印一行 `LUMOS-HOOK-API: <整數>`、回 0」
- file: `scripts/test_lumos.py:11487` `t_command_index_complete` 要求 `skills/lumos-project-notes/commands/*.md` 的文字裡出現 `lumos hook-api`。〈範圍〉8 只說手冊 `06-代碼審與推送.md` 改寫推送前彙總那一行,沒要求補這個子指令。
- file: `scripts/test_lumos.py:12122` `t_every_subcommand_has_when` 要求每個子指令的 `--help` 有「什麼時候用:」。
- file: `scripts/lumos:108115` `HELP_WHEN` 表目前沒有 `hook-api`,`python-path` 在 `scripts/lumos:108241`。
- 不在〈範圍〉8、9 任何一條裡。

**3. `push-summary` 的筆數與「沒寫進暫存檔」判斷會被 pass/skip 行污染**
severity: major
blocking: 是。
引句:「`lumos push-summary` 讀四欄格式;三欄的行(舊掛鉤寫的,見〈為什麼〉反方向那一點)當成 `block` 照收、句子照印。」
- 〈範圍〉2 只規定閘數 M 與裁判簽名提示只看 `block` 行,沒說筆數 N 與遺失筆數 `lost` 也只算 `block` 行。
- file: `scripts/lumos:87010` 起的 `cmd_push_summary` 現況是 `n = max(count, len(rows))`、`lost = n - len(rows)`。
- 擋下檔改成每道閘都寫一行後,`rows` 會多出 pass/skip 行。照字面延用這兩行的話:
  - 1 筆擋下加 11 筆 pass,會印「共有 12 筆擋下」。
  - 擋下行寫失敗時,`lost` 變負數,「有 N 筆沒寫進暫存檔」那句被吞掉。
- file: `scripts/test_lumos.py:98041` `_ppc_header` 的斷言會抓到,但計劃沒寫規則。

**4. 三欄舊掛鉤的 code-loop 擋下原因會被降成通用句,與「三欄照收、句子照印」矛盾**
severity: major
blocking: 是。這是〈為什麼〉自己認定「主目錄常落後」的常見混用狀態。
引句:「空字串、`?` 或表上沒有的種類換成「代碼審判定擋下(細節在上面)」」
- 舊掛鉤寫三欄,code-loop 的第三欄已經是中文句,例如「受波及合約的測試沒過(或證不出跑過)」。file: `scripts/hooks/pre-push:707`。
- 新 lumos 照〈範圍〉3 判斷這句「不在 `_CL_KIND_SAY` 表上」,就換成通用句。舊掛鉤配新 lumos 時,代碼審的具體原因全部丟失。
- 〈範圍〉3 沒有區分三欄與四欄。預期值表 S1 的三欄案例只用 `secret-scan`,蓋不到這條。

**5. 逐 ref 閘的數量寫錯**
severity: minor
blocking: 否。數字錯誤,實作時會寫錯迴圈或測試的期望值。
引句:「空樹編號算不出來(`_EMPTY_TREE` 是空的)時逐 ref 的八道各記一筆(一句「算不出空樹」)」
- 12 道閘扣掉 `anchor`、`anchor-baseline`、`doctor` 三道不在迴圈裡,逐 ref 的是 9 道:`home`、`note-shape`、`spec-gate`、`code-loop`、`drift`、`room-guard`、`secret-scan`、`contract-diff`、`reread`。
- file: `scripts/hooks/pre-push:542` 的 `[[ -z "$_EMPTY_TREE" ]] && continue` 在這九道之前。

**6. 只推刪除分支時,「沒留下結果」會對 9 道閘誤報**
severity: minor
blocking: 否。
引句:「逐 ref 的閘遇到刪除遠端分支的推送行照舊跳過、不記(那不是一次檢查)」
- 預期值表 S1 有一列「只推刪除遠端分支,裁判簽名那道擋下」,照樣印彙總。
- 此時 9 道逐 ref 的閘都沒記錄,按〈範圍〉2 都會顯示「? 沒留下結果」。這個標記原本是用來抓掛鉤漏記的 bug,在刪除推送時固定誤報 9 行。
- 計劃沒定義「不適用」的狀態,預期值表也沒寫這列的「其他閘」該印什麼。

**7. 掛鉤說明句硬寫本 repo 的修法,但掛鉤會被 vendor 進消費專案**
severity: minor
blocking: 否。
引句:「這個工作樹的 scripts/lumos 是分支上的那一份,`lumos update` 救不了它:先把這個分支合上最新主線再推」
- file: `scripts/lumos:43786` 的 `_VENDORED_TREE_DIRS` 含 `scripts/hooks`。消費專案的掛鉤與 `scripts/lumos` 都由 `lumos update` 一起 vendor。
- 消費專案出現部分更新時,`lumos update` 正好是解法,這句說明會誤導。
- 「合上最新主線」對消費專案也沒有意義。

**8. 握手失敗訊息的「lumos 回:」在最常見情況下是空的**
severity: minor
blocking: 否。
引句:「標準錯誤丟掉(`2>/dev/null`),判法只看回傳碼與標準輸出那一行,不比錯誤字樣。」
- 真 lumos 對不認得的子指令把「擋下:沒有「hook-api」這個指令」印在標準錯誤、標準輸出是空的(我實跑驗證)。
- 於是舊 lumos 的實際訊息是「lumos 回:)」,使用者看不出是「不認得」還是別的原因。
- 預期值表 S5 第一列的假 lumos 把那句當作輸出,與真 lumos 行為不同,測試證明不了訊息可讀。
- 訊息應帶回傳碼,例如 rc=2。

**9. 〈範圍〉6 的單一句子在「沒擋下」時有誤導字樣**
severity: minor
blocking: 否。
引句:「推送彙總沒印出來(lumos push-summary 回 <rc>);擋下原因看上面各段」
- 預期值表 S6 第二列是「沒有閘擋下」,同一句在那情況下會說「擋下原因看上面各段」,但根本沒有擋下。

**10. 其他筆記與條款在改動後說謊或指向被刪的測試,〈範圍〉8 沒列全**
severity: minor
blocking: 否。
引句:「[[Projects/推送前一次列出全部擋下原因_計劃]]〈做法〉6 加一行 `[status:superseded]` 指向這份」
- file: `docs/lumos-toolchain-knowledge/Projects/推送前一次列出全部擋下原因_計劃.md:68` 〈做法〉5 寫「對照表六句的正本在這裡」。計劃卻說 `_CL_KIND_SAY` 是唯一來源,而讀那段的 `t_prepush_cl_reason_sentences_match_plan` 又被刪了。
- file: 同篇 `:52`(簡版彙總)與 `:107` 的 S7(綁 `t_prepush_mixed_versions`,條款寫「印簡版彙總」)。該測試被改成斷言握手擋下,條款卻沒被標廢。
- file: `docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md:192` 與 `:196` 各綁 `t_prepush_cl_reason_table_matches_lumos`、`t_prepush_plain_summary_anchor_note`。這兩支測試被刪,綁定會懸空。〈範圍〉8 只寫「推送前彙總與混用那幾段」,沒點到這兩行。
- 〈範圍〉8 把 S42、S8、S7 改綁到「斷言握手擋下」的測試,但條款字面仍寫「不呼叫它」「照全套」。綁定不懸空,條款卻不再為真,該標廢而不是改綁。

**11. 保留測試執行器探針的理由與〈為什麼〉互相矛盾**
severity: minor
blocking: 否。
引句:「執行器跟掛鉤在同一個工作樹、版本一起走」
- 〈為什麼〉第三點說掛鉤來自主目錄,`scripts/test_lumos.py` 卻是推送那個工作樹自己的。file: `scripts/hooks/pre-push:1019` 讀的是 `$REPO_ROOT/scripts/test_lumos.py`。
- 這與 lumos 的混用是同一種形狀,所以「同一個工作樹」的理由不成立。
- 使用者裁定保留不影響決定,但〈不做〉那句理由會誤導下一個人。

**12. 每次推送多兩次 python 啟動,對 CI 分片時限沒有評估**
severity: minor
blocking: 否。
- 〈實務隱患〉只比對「全套測試的幾分鐘」,沒算到測試總檔裡真跑掛鉤的測試。
- file: `scripts/test_lumos.py:37060` 的說明記載過 `t_prepush_new_branch_block_range` 在 CI 逾時 180 秒才被拆成四支。
- 掛鉤每跑一次多 hook-api 與 push-summary 兩次(依〈實務隱患〉自己的量測各約 1.2 秒),這類多次跑掛鉤的測試會再被推向時限。計劃沒提耗時表刷新。⚠ 我沒實測 CI 時間。

**已讀,無 finding 的節**
- 〈用詞〉。
- 〈需求原話〉。
- 〈依據來源〉。
- 〈合約候選〉。
- 〈回退〉。
- 〈審計修正紀錄〉。
- 文內九個 `[[連結]]` 目標都存在。

**固定席節點逐條判**
- [[Systems/bound-tests-gate]]:這份設計會破壞它的 `[test:]` 綁定,見第 10 點。INVARIANT 本身(`code-loop check` 對 impact 固定席上合約綁的測試逐支真跑)不影響,因為 `code-loop check` 的內部判定沒被動。
- [[Systems/pitfalls-code-loop]]:不影響合約,它 0 條合約。
- [[Systems/secret-scan]]、[[Systems/contract-diff]]:兩條被取代的 WHY 前提確實不在了。但 secret-scan 那條 WHY 還綁著 `t_prepush_secret_scan_old_lumos`,標廢後測試被刪,要確認 lint 對 `superseded` 條目的 `[test:]` 不報懸空。⚠ 我沒跑 lint。

**實務隱患逐類**
- 金流、不可逆、對外送出:無,只改印出與帳上欄位。
- 併發、資源:無新增。握手在迴圈之前,不動既有 `trap` 與 `_PP_TMP`。
- 混用版本:有,見第 4、7、8 點。
- 守衛面:有,見第 1、2 點。

最嚴重 severity 是 major,blocking 共 4 條(第 1、2、3、4 點)。
