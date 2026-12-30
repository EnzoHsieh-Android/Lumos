severity: major

我把凍結的 spec 逐節讀完，程式現況用 grep 和讀檔對過。子程序會繼承新內部變數這一點另外實跑確認。共 7 條，其中 4 條擋。

## F1
severity: major
blocking: 是。推送總結會列出實際上沒發生的略過，等於新造一個錯的判定輸出。

1. 輸入：在本 repo 正常推送，環境裡沒有設任何 `LUMOS_SKIP_*`。
2. 路徑：掛鉤把結果檔位置放進新的內部變數，再跑 `code-loop check`。它會真跑合約測試，測試子程序原樣繼承整份環境。
3. 合約測試裡有自己設 `LUMOS_SKIP_BOUND_TESTS`、`LUMOS_SKIP_CODE_LOOP` 去跑現場的案例，S6 的新測試更會把 13 個都設一遍。這些子程序在測試用的臨時 repo 裡「略過生效」，就把 `loosened` 寫進這次真推送的結果檔。
4. 結果：`push-summary` 在合約測試跑完之後才執行，會把沒被略過的閘列成「這次沒照常判」，也污染帳上的 `states`。
5. 執行器現在只清 `LUMOS_SKIP_` 開頭的變數，新變數清不到。我實跑 `_git_user_env(_choice_shard_scrub_env())`，任意的 `LUMOS_PUSH_RESULT_X` 原樣保留。
6. 缺的規定：跑專案測試前要清掉這個變數，執行器隔離時也要清；或寫入端要核對目前 repo 與本次推送相符。

引句:「推送掛鉤把這次推送記結果的那個檔的位置傳給子程序(新的內部變數)」

file: `scripts/lumos:37282` 測試子程序的環境只清掉選擇點分片變數。
file: `scripts/test_lumos.py:708` 只清 `LUMOS_SKIP_` 開頭。
file: `scripts/hooks/pre-push:817` `code-loop check` 在推送彙總之前跑。

## F2
severity: major
blocking: 是。照字面做，要嘛漏講，要嘛弄丟原本的擋停。

1. 現況：`stop-lint-hook.py` 根本不讀 `LUMOS_SKIP_LINT_NEW`。它是跑完 `lint-new` 子程序、看到 `status == "off"` 才知道，而「設定檔把閘設成 off」回的是同一個 status。
2. 走法一：設了 `LUMOS_SKIP_LINT_NEW=1`，payload 沒有 `session_id`。掛鉤在 `if sid is None: return 0` 就返回；沒記到回合起點時同樣提早返回。兩種都一個字不講，違反 S4「沒有工作階段編號兩次都講」。
3. 「寫法檢查維持在最前面讀，只把直接返回改成先講」只涵蓋最前面讀的那兩個 `*_OFF`，沒講第三個開關要改在哪讀。
4. 走法二：`check-graph-sync.py` 現在只讀 `LUMOS_STOP_BLOCK_OFF`。預期值表的現場是「有程式檔改了、筆記沒動，三個設定各設一次」，若照此讓它三個都講，只設 `LUMOS_STOP_LINT_OFF` 時會先在 stdout 寫一行 `systemMessage` JSON，之後又寫一行 `decision: block` JSON。
5. stdout 上兩個 JSON 物件不是合法的掛鉤輸出，擋停會失效，結果比現在更鬆。
6. 缺的規定：哪支掛鉤認哪幾個開關，以及同一次有擋停時要併成一個 JSON。

引句:「收工兩支掛鉤走到讀開關的地方、發現設了 `LUMOS_STOP_BLOCK_OFF`、`LUMOS_STOP_LINT_OFF` 或 `LUMOS_SKIP_LINT_NEW`,就在畫面講一句」

file: `scripts/hooks/claude/stop-lint-hook.py:428` 開頭只讀兩個 `*_OFF`，緊接著 `sid is None` 返回。
file: `scripts/hooks/claude/stop-lint-hook.py:522` `LINT_NEW` 只能從結果的 off 得知。
file: `scripts/hooks/claude/check-graph-sync.py:1161` 擋停 JSON 寫在 stdout。

## F3
severity: major
blocking: 是。S6 與範圍 4 照做做不到。

1. S6 要求每一個「設定名加讀它的函式」設成 1 之後都有畫面、有帳。
2. `_ChoicePush` 收尾處讀 `LUMOS_SKIP_CHOICE`，只用來決定 `no_light`，而且走在「本來就沒有東西要擋」那一支。這個讀取點不印也不記，效果還是偏嚴，永遠配不出「不略過就會真的判」的現場。
3. `_lint_new_wt_verdict` 讀 `LUMOS_SKIP_LINT_NEW` 後直接返回 `status=off`，沒有任何帳。手動跑 `lumos lint-new --worktree` 就是走這裡。
4. 若實作者為過 S6 在這支函式補寫治理帳，每次收工都會呼叫它，就跟「收工開關只記本機帳、講一次」矛盾。
5. 例外表只收「名字」，沒有收「讀取點」的格子。

引句:「每一個「設定名加讀它的函式」都要配一個「不略過就會真的判」的現場,設定後畫面要講、治理帳要記」

file: `scripts/lumos:118791` 只影響 `no_light`。
file: `scripts/lumos:56383` 工作樹模式設了就返回，不記帳。

## F4
severity: major
blocking: 是。靜態掃描漏掉的讀取點會讓測試假綠。

1. `SECRET_SCAN` 與 `CONTRACT_DIFF` 不是用字面名字讀的，寫法是 `os.environ.get(_SS_SKIP_ENV)` 與 `os.environ.get(_CD_SKIP_ENV)`。
2. 照字面掃「哪個函式讀了這個名字」，這兩個設定的讀取者是零個，不要求任何現場，測試照綠。
3. 以後用常數或參數傳名字新增讀取點，同樣抓不到，S6「多一個函式讀它沒配現場要紅」不成立。
4. spec 只替旋鈕訂了「讀到 0 個要紅」。這裡沒訂怎麼認常數別名，也沒訂「13 個中任一個找到 0 個讀取者要紅」。

引句:「程式裡有讀、卻沒配現場的,測試紅。」

file: `scripts/lumos:75137`、`scripts/lumos:75225` 經 `_SS_SKIP_ENV` 讀。
file: `scripts/lumos:75989`、`scripts/lumos:76025` 經 `_CD_SKIP_ENV` 讀。

## F5
severity: minor
blocking: 否。只影響整套跑與有個別上限的測試，實作時可釐清。

1. 合約測試的指令沒有 `{method}` 時，上限是 `max(600, per_test or 0)`。所以設 0.5 實際是 600 秒，設 0 也是 600 秒而不是不限時。
2. 執行器的 `TIMEOUT_OVERRIDE` 優先於環境值，例如 `t_ci_wait` 設 0.5 仍是 450 秒。
3. 表中寫兩邊同一個秒數，spec 沒講這兩個下限與覆寫要不要保留。

引句:「兩邊都是 0.5 秒就逾時判紅;講一句,不記帳」

file: `scripts/lumos:104777` 整套跑下限 600。
file: `scripts/test_lumos.py:1409` 個別覆寫優先。

## F6
severity: minor
blocking: 否。要在少見的後續例外或特定回合順序下才看得到。

1. `check-graph-sync.py` 記完 `off` 之後還會往下走。後面丟例外時，外層看到「已經記過」就不寫，那次 `error` 消失，帳上只剩「被關掉」。
2. 反向情況：設了 `STOP_BLOCK_OFF` 的下一回合沒改程式，走不到讀開關處，記的是 `ok`。防護狀態看「最近一筆」，多數時候仍顯示正常。
3. 應講明 `error` 與 `timeout` 可以蓋過 `off`，並講「最近一筆」的判法。

引句:「外層收尾時看到這次已經記過就不再寫。一次收工仍然只有一筆。」

file: `scripts/hooks/claude/_hookevent.py:176` `guard` 是唯一記 `error` 的地方（行號是約略位置，函式名為準）。

## F7
severity: minor
blocking: 否。環境變數在同一會談中途改變很少見。

1. spec 沒講標記檔名含什麼。只含工作階段編號時，兩支掛鉤共用一個標記，後跑的那支就不講了。
2. 含掛鉤名但不含開關名時，先講過 `LINT_OFF`，之後又設 `BLOCK_OFF` 就不再講。
3. 應寫明鍵是掛鉤加工作階段加開關。

引句:「每支掛鉤同一個工作階段只講一次」

file: `scripts/hooks/claude/_hookshared.py:165` `_claim_mark` 只認傳入的檔名（行號約略，函式名為準）。

## 其他各節

- 需求原話、用自己的話重述、用詞、為什麼、不做：已讀，無 finding。
- 範圍 1（旋鈕）：`impact --file` 與 `search` 兩個分派點存在；`governance/eval` 只走這兩個指令。無 finding。
- 範圍 5（雲端變數）：主程式只有 `_in_ci` 一處讀，無 finding。
- 範圍 6、S8：五個名字都在 `_ENV_TEST_ONLY`，無 finding。
- 13 個單次略過、10 個例外名字：數目核對相符。
- 本機帳讀者「兩處」：核對相符。
- 已知限制、依據來源、審計修正紀錄、回退：已讀，無另外的 finding。
- 派工詞尾端的合約：`bound-tests` 的「紅就擋」不被放寬（逾時改動只往照 180 秒判收）。`design-loop` 處置閘不在改動面，無影響。

## 實務隱患逐類

- 併發：結果檔會被平行跑的合約測試子程序寫入，見 F1。標記用 O_EXCL 佔位，沒有另外的問題。
- 效能：無。只多讀環境變數和寫幾行帳。
- 資源：無。新的標記目錄沿用既有的 7 天清理。
- 回滾：無。還原提交即可，舊讀者不認 `off` 只會少算。

result: 最嚴重等級 major，blocking 共 4 條（F1 到 F4），另有 3 條 minor。
