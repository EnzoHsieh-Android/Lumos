severity: blocker

## F1
severity: blocker
blocking: 是。照字面做，範圍 3 的主例子（略過合約測試）查不到紀錄，總結照樣寫「沒擋」。

1. 輸入是 `LUMOS_SKIP_BOUND_TESTS=1 git push`。`_bound_tests_check` 走 `_bound_tests_log`，再走 `_append_governance_log`。
2. 這條路只寫 `ts`、`commit` 加事件欄位，不帶 `attempt_id`。只有 `_gate_event_build` 會加推送編號。
3. 總結拿本次推送編號去找，找到 0 筆。code-loop 回 0，這道閘記 `passed`。
4. spec 沒有要求替這條寫帳路徑補推送編號。

引句:「用這次推送的編號去治理帳找 `skipped-env` 的紀錄」
file: `scripts/lumos:104830` `_rec` 沒有 `attempt_id`，下面直接呼叫 `_append_governance_log`。
file: `scripts/lumos:3368` 寫行內容是 `{"ts", "commit", **e}`。
file: `scripts/lumos:106318` 合約測試的 `skipped-env` 就從這裡記。

## F2
severity: major
blocking: 是。第二次推送的略過會被漏掉。

1. 用 `LUMOS_SKIP_CHOICE=1` 推，選擇點記下一筆 `skipped-env`。同一次推送被別道閘擋下，或遠端拒收。
2. 同一個頂端提交再推一次。`_choice_push_event` 發現同 `kind`、同 `head_sha`、同原因、同場合，直接回 True，不寫新紀錄。
3. 舊紀錄帶的是上一次的 `attempt_id`。本次總結查不到，這道閘寫成「沒擋」。

引句:「有檢查被單次略過的那道閘不再寫「沒擋」」
file: `scripts/lumos:118316` 起的去重迴圈不比 `attempt_id`。

## F3
severity: major
blocking: 是。`skipped-env` 不等於「被某個設定單次略過」，照這個判法總結會講錯原因。

1. 淺層 clone 時，room-guard、note-shape 等閘也記 `skipped-env`，沒有任何設定造成它。S5 要求寫出設定名，這時寫不出來。
2. 合約測試已被跳過、又設 `LUMOS_SKIP_CODE_LOOP=1` 時，程式拒絕這個略過並照擋，記的種類仍是 `skipped-env`。總結會說代碼審留痕被略過，實際上沒有。
3. 專案沒有治理帳或帳寫不進去時，略過照樣生效但沒有紀錄。總結照寫「沒擋」，違反 S5。
4. 帳上的閘名（`bound-tests`、`choice-kill`、`drift-check`、`note-reread`、`android-e2e`、`lint-new` 等）跟 `_PUSH_GATES` 的鍵（`code-loop`、`spec-gate`、`drift`、`reread` 等）不是同一套。spec 沒給對照表，也沒給對照漏項時會紅的測試。
5. 較穩的做法是由略過當下的程式直接回報給本次推送（例如寫進擋下檔），不要事後反查帳。

引句:「對到所屬的閘;一道閘裡只略過一項時」
file: `scripts/lumos:73327`、`scripts/lumos:81570`、`scripts/lumos:82332` 淺層 clone 記 `skipped-env`。
file: `scripts/lumos:121667` 拒絕略過那一筆也是 `skipped-env`。
file: `scripts/lumos:99255` `_PUSH_GATES` 的鍵。

## F4
severity: major
blocking: 是。S4「兩次都記 off」在筆記同步那支做不到，這是實跑結果。

1. `check-graph-sync.py` 的 `main` 在走到 `stop_block_decision` 之前，先做同批檔去重。同一工作階段、同一批檔的第二次收工直接 `return 0`。
2. 我在臨時 repo 設 `LUMOS_STOP_BLOCK_OFF=1`、同一個 session_id 收工兩次。第二次 stderr 是 0 行，掛鉤事件兩次都是 `ok`。
3. spec 說在「本來要擋、因為開關才不擋」的地方講。那個地方第二次走不到，本機帳記成 `ok`，正是 spec 要消掉的假成功。
4. 標記或本機帳寫不進去時的「每次都講」同樣失效，因為去重清單在另一個目錄（`stop-printed`），照樣寫得進去。

引句:「本機帳兩次都記 `off`」
file: `scripts/hooks/claude/check-graph-sync.py:1115` `prev == set(printed_key)` 就返回。
file: `scripts/hooks/claude/check-graph-sync.py:1150` `stop_block_decision` 在那之後才叫。

## F5
severity: major
blocking: 是。「本來要擋」沒有定義，跟 S4 的「沒有工作階段編號兩次都講」互相矛盾。

1. `stop_block_decision` 先讀開關就回 False，之後才看 `stop_hook_active`、session_id、名額。
2. 沒有 session_id 時這支本來就永遠不擋。照做法段「本來要擋才講」就不該講，照 S4 卻要兩次都講。
3. `stop_hook_active` 為真，或這個工作階段的擋停名額早就佔掉時，沒開開關也不會擋。實作者無法從 spec 判斷這些情況要不要講、要不要記 `off`。
4. 收工寫法檢查那支相反：開關在讀回合起點、找可信 lumos、跑 lint-new 之前就返回。沒有任何東西可查時也會講「關掉了」，跟範圍 2 的「原本會做的檢查」、S4 輸入的「有東西該查」對不上。

引句:「它在「本來要擋、因為開關才不擋」的地方講」
file: `scripts/hooks/claude/check-graph-sync.py:998` 到 `1004` 是判斷順序。
file: `scripts/hooks/claude/stop-lint-hook.py:428` 開關在所有前置判斷之前。

## F6
severity: major
blocking: 是。照做法段寫會一次收工記兩筆，或拿不到寫帳成敗。

1. spec 要共用函式先記本機帳、拿到成不成功，再決定講不講，而且 `off` 要「取代那一次的 ok」。
2. 現況是 `guard()` 在 `main` 返回後才寫，寫 `_MARKED["kind"]` 或 `ok`。掛鉤本體拿不到那次寫入的結果。
3. 共用函式自己呼叫 `record(…, "off")`，之後 `guard` 仍會補一筆 `ok`。再加 `mark("off")`，就變成兩筆 `off`。
4. 只用 `mark("off")`，就沒有成敗可判，「本機帳寫不進去每次都講」做不出來。
5. spec 沒說要改 `guard`（例如讓它認得「這次已經記過」）。

引句:「先記本機帳並拿到成不成功,再看「講過了」的標記」
file: `scripts/hooks/claude/_hookevent.py:199` 到 `202` `guard` 一定再寫一筆。

## F7
severity: minor
blocking: 否。提示層級的敘述錯誤。

1. 推標籤時，掛鉤同樣呼叫 `spec-gate --push-check`。這個呼叫在 `refs/heads/*` 分岔之前。
2. 點名放在那一步最前面，推標籤也會點名並記帳。spec 的已知限制說反了，照它寫「推標籤不點名」的斷言會紅。

引句:「旋鈕只在推分支時點名;只推標籤不點名」
file: `scripts/hooks/pre-push:737` 呼叫在 804 行的分支判斷之前。

## F8
severity: minor
blocking: 否。多記一筆，不影響擋不擋。

1. `cmd_codeloop_choice_only` 不只在沒知識庫時被叫。有知識庫、但 spec-gate 離開碼不是 0 或 1 時也會叫。
2. spec-gate 在最前面已點名記帳，之後才當掉的話，同一個 ref 會點名、記帳兩次。
3. 旋鈕與逾時那筆帳用哪個閘名、哪個種類，spec 沒寫。新閘名還得進 `_KNOWN_GATES`，否則 `_gate_event` 不寫。

引句:「沒有知識庫時走的另一條路(`cmd_codeloop_choice_only`)也叫同一支」
file: `scripts/hooks/pre-push:770` 進入條件含 `sg_rc` 不是 0 或 1。
file: `scripts/lumos:3102` 起的 `_gate_event` 有閘名名單檢查。

## F9
severity: minor
blocking: 否。測試一跑就會發現。

1. 登記表裡名字帶 SKIP 或以 `_OFF` 結尾、又不在單次略過那類的，不只 7 個。
2. 「不是設定」那類還有 `LUMOS_SKIP`、`LUMOS_SKIP_`、`LUMOS_SKIP_MARK`，照規則字面要列進例外表，共 10 個。要嘛補上，要嘛寫明「不是設定」那類不查。

引句:「要列在附理由的例外表,否則紅。現在是 7 個」
file: `scripts/lumos:3297` 起的 `_ENV_NOT_SETTING`。

## 逐節結果

| 節 | 結果 |
|---|---|
| 開頭欄位、白話、需求原話、重述 | 已讀，無 finding |
| 用詞 | 已讀，無 finding。旋鈕 14 加 2 個，跟 `_ENV_USER` 相符 |
| 為什麼 | 已讀，無 finding。表內「實跑」的數字我沒重跑 |
| 不做 | 已讀，無 finding |
| 範圍 1、S1、S2 | 無 finding。合約測試挑選走 `impact --diff`，在行程內呼叫 `cmd_impact`，不經指令分派的開關；`governance/eval` 只用子行程叫 `impact --file` 與 `search` |
| 範圍 2、S4 | F4、F5、F6 |
| 範圍 3、S5 | F1、F2、F3 |
| 範圍 4、S6 | F9。`LUMOS_SKIP_CODE_LOOP` 的訊息確實被轉印樣式濾掉，spec 說得對 |
| 範圍 5、S7 | 無 finding。主程式目前只有 `_in_ci` 讀那兩個變數 |
| 範圍 6、S8 | 無 finding。五個都登記在 `_ENV_TEST_ONLY` |
| 範圍 7、S9 | 除 F8 的記帳點外無 finding。執行器用 `int()`、合約閘用 `float()`，spec 已要求統一 |
| 已知限制 | F7 |
| 做法、預期值表、驗收條款 | 見上列各條 |
| 依據來源、回退 | 已讀，無 finding。外部網址沒有連去查 |

## 實務隱患

| 風險類 | 判定 |
|---|---|
| 併發 | 旋鈕開關是單一行程的模組變數，無。講過了的標記用 O_EXCL 建檔，無。總結靠共用帳反查有 F1、F2 的問題 |
| 效能 | 無。只多幾次環境讀取與一次寫帳；乙要讀帳，現有程式已有只讀尾段的做法 |
| 資源 | 無。`stop-switch` 目錄沿用 7 天清理；超過 7 天的工作階段會再講一次，不影響正確性 |
| 回滾 | 無。新的本機帳種類 `off` 舊讀端只數認得的種類 |
| 守衛面 | 有，見 F1 到 F3：「這次沒照常判」的呈現會漏 |
| 金流、對外送出、不可逆 | 無。只動本機檢查 |

派工詞附的合約節點：
- `lumos-cli-lifecycle`（re-inject 保留標記外內容）：不影響，這份設計不碰 CLAUDE.md 注入。
- `lumos-cli-read`（search 預設排除 superseded）：不影響，只改排序倍率怎麼讀，不改濾網。
- `pitfalls-code-loop` 等其餘節點沒有列出合約行，新增的風險就是上面各條。

實驗只在 `/tmp/lumos-seat-work/檢查變鬆要講出來/正確性-sonnet/` 做，做完已刪掉那一層。工作樹狀態沒變。

result: 審完「檢查變鬆要講出來」設計稿，最嚴重是推送總結靠推送編號反查治理帳，會漏掉略過合約測試的紀錄。

最嚴重等級 blocker；blocking 共 6 條（F1 到 F6），minor 3 條。
