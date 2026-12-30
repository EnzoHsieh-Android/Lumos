severity: major

整合席審查，共 6 條，其中 4 條 blocking。行號以目前工作目錄為準，另一分支的另外註明。

## F1
severity: major
blocking: 是。照字面做，`LUMOS_SKIP_LINT_NEW` 那一項沒有地方可接，S4 的需求會漏掉或做歪。

引句:「收工兩支掛鉤走到讀開關的地方、發現設了 `LUMOS_STOP_BLOCK_OFF`、`LUMOS_STOP_LINT_OFF` 或 `LUMOS_SKIP_LINT_NEW`」

file: `scripts/hooks/claude/stop-lint-hook.py:428` 開頭只讀 `LUMOS_STOP_LINT_OFF` 與 `LUMOS_STOP_BLOCK_OFF`。
file: `scripts/hooks/claude/stop-lint-hook.py:521` 掛鉤只能從 `lint-new` 回傳的 `status == "off"` 間接知道閘關著。
file: `scripts/lumos:56383` `LUMOS_SKIP_LINT_NEW` 是主程式在這裡讀的。

1. 兩支收工掛鉤都沒有讀 `LUMOS_SKIP_LINT_NEW`。〈做法〉的「讀開關的位置」兩點也沒講它要接在哪。
2. 接手的人有兩條路，結果不同。
   - 加在 428 行、直接返回：回合起點之類的前置條件都不再經過，每次收工都會講。
   - 接在 521 行：要先有回合起點紀錄，而且跑完子程序才講。
3. 521 行的 `off` 也包含專案設定檔把閘關掉，〈不做〉明說那種不收。只能再靠 `reason` 字串分辨，或自己另讀環境。
4. `check-graph-sync.py` 只讀 `LUMOS_STOP_BLOCK_OFF`。照「兩支掛鉤發現設了三者任一」的寫法，筆記同步檢查會替它根本不做的寫法檢查講「被關掉」，並記一筆 `off`。
5. S4 的現場是「有程式檔改了、筆記沒動」。這是筆記同步那支的條件，碰不到寫法檢查；後者要宣告 ast-grep 又有回合起點才走得到。

## F2
severity: major
blocking: 是。範圍 4、S6 的要求跟範圍 2 及現有程式衝突，兩邊不能同時照做。

引句:「設定後畫面要講、治理帳要記;程式裡有讀、卻沒配現場的,測試紅。」

file: `scripts/lumos:56383` `_lint_new_wt_verdict` 讀到略過就直接 `return out`，不記任何治理事件。
file: `scripts/lumos:118791` 這裡讀 `LUMOS_SKIP_CHOICE` 只用來設 `no_light`，沒有東西要擋，也不印字。

1. S6 要求「每一個讀它的函式」設成 1 後都有畫面、有帳。上面兩個讀取點都會紅。
2. 第一個是收工寫法檢查走的那條。要讓它綠，得讓每回合收工都寫版控的治理帳。這跟範圍 2 的「記一筆本機帳」以及〈依據來源〉的「寫版控帳太吵」相反。
3. 第二個讀取點沒有任何「本來會判而沒判」的檢查，造不出「不略過就會真的判」的現場。
4. spec 沒給這兩種讀取點任何例外寫法，接手的人只能自己決定放寬守衛或改行為。

## F3
severity: major
blocking: 是。spec 要等的那個分支已經有一張對照表，照字面做會出現第二張。

引句:「單次略過的登記表從名單改成對照表:設定名對到總結上的哪一道閘、叫什麼名字。」

file: `scripts/lumos:3286` 主線上 `_ENV_SKIP_ONCE` 是 `frozenset` 名單。
file: `scripts/lumos:99255` 總結上的閘名表是 `_PUSH_GATES`。

1. 分支 `EnzoHsieh-Android/gate-table` 的第一個合併請求內容，已經把它改成字典 `_SKIP_SWITCHES`（該分支 `scripts/lumos` 第 3284 行），`_ENV_SKIP_ONCE` 改由它算出來。
2. 那張表的值是對照表代號（`review`、`lint_new`、`android_e2e` 等），不是 `_PUSH_GATES` 的鍵。
3. 該分支的 `scripts/gate_table.py` 用原始碼剖析讀 `_SKIP_SWITCHES`，它的測試還會改這段字面來驗。
4. 乙排在那個分支之後，接手時看到的是字典，不是名單。照 spec 做會多一張並行的對照表，違反 PRIOR-ART 的「不另造一張」；改掉原表的形狀則弄壞 `gate_table.py`。
5. 甲的範圍 4 例外表也跟它重疊：`_SKIP_SWITCHES` 已經替 `LUMOS_SKIP_CHOICE_*`、`LUMOS_SKIP_CLAUDE_PLUGIN` 逐行寫了理由。spec 只安排乙跟那個分支的先後，沒講甲。

## F4
severity: major
blocking: 是。照字面做，推送總結會把沒被略過的閘列成「沒照常判」。

引句:「推送掛鉤把這次推送記結果的那個檔的位置傳給子程序(新的內部變數)。」

file: `scripts/test_lumos.py:708` 測試執行器只清 `LUMOS_SKIP_` 開頭的繼承變數。
file: `scripts/lumos_tests/test_009_deinit_remove.py:600` 測試自己設 `LUMOS_SKIP_BOUND_TESTS=1`，再跑 `code-loop check`。
file: `scripts/lumos:37285` 跑合約測試的子程序沿用父程序環境（本段只清監看與 dotnet 相關設定）。

1. 推這個工具鏈時，掛鉤把結果檔位置放進環境，`code-loop check` 再跑合約測試。
2. 測試指令繼承這個變數。測試裡開的臨時專案故意略過某道閘時，會照 spec 把 `loosened` 寫進外層真正那次推送的結果檔。
3. 總結於是說合約測試被略過，實際上沒有；依 spec 該閘也不再算進「沒擋」。
4. spec 沒要求在開測試指令前拿掉這個變數，也沒要求執行器清掉它。
5. 同一段還缺行格式：現有解析只認四欄加 `_PUSH_GATE_STATES` 三個狀態詞，其他行整筆丟掉（`scripts/lumos:99270`）。子程序也不一定知道第三欄的 ref。

## F5
severity: minor
blocking: 否。只影響整套指令與有個別上限的測試，往嚴的方向偏，跑測試會發現。

引句:「兩邊都是 0.5 秒就逾時判紅;講一句,不記帳」

file: `scripts/lumos:105949` 整套指令的上限是 `max(600, per_test)`。
file: `scripts/test_lumos.py:585` `TIMEOUT_OVERRIDE` 列的測試不吃這個設定。

1. 設 0.5 或 5 時，整套指令仍是 600 秒，預期值表沒講這個例外。照表實作的人可能把下限拿掉。
2. 設 0 或 1000 時，執行器裡有個別上限的測試仍是 360 之類，S9 的「兩邊同一個秒數」對它們不成立。

## F6
severity: minor
blocking: 否。〈做法〉指名了寫帳函式，照著做跑測試就會發現。

引句:「只留在這台機器的掛鉤事件檔,不進版控。」

file: `scripts/lumos:2018` 治理帳要進本機那本，得把「閘名加種類」登記在 `_GOV_LOCAL_PAIRS`。

1. 〈用詞〉把本機帳定義成掛鉤事件檔，〈做法〉卻要旋鈕用 `_gate_event_or_warn` 記本機帳。那是治理帳的另一個本機檔，不是掛鉤事件檔。
2. spec 沒提 `_GOV_LOCAL_PAIRS`。漏了登記，`env-setting/ignored` 會進版控帳，跟「不必進版控」相反。

## 沒有發現問題的節
〈需求原話〉、〈用自己的話重述〉、PRIOR-ART、範圍 1、5、6、〈不做〉、〈已知限制〉、〈回退〉:已讀,無 finding。

查證過、與現況相符的宣稱：
- 離線評分只叫 `impact --file` 與 `search`，沒有推送路徑用子程序呼叫這兩個。
- 健檢確實拿 `LUMOS_IMPACT_ABOUT=0` 當開關。
- 代碼審略過那一句確實被掛鉤的轉印樣式濾掉。
- 合約測試略過那一句（「受波及合約測試」開頭）穿得過轉印樣式。
- 治理帳裡 `bound-tests` 有 1787 筆，帶推送編號的 0 筆（重數一致）。
- 舊程式讀到 `off` 不會算成跑過。

## 實務隱患
- 併發：收工標記用獨占建檔，無問題。乙的結果檔被多個子程序追加，問題見 F4。
- 效能：無。收工只多一次寫帳與標記；新的靜態檢查要比照現有掃描器共用剖析結果，屬實作細節。
- 資源：無。新標記目錄沿用共用函式的 7 天清理。
- 回滾：甲可以單獨還原。乙跟 `gate-table` 改同一張表，還原順序受 F3 影響。

## 附加節點逐條
- `bound-tests-gate`（合約）：不破壞。紅、懸空、證不出仍照擋；逾時寫錯由當掉改成照 180 秒判，仍會判。
- `design-loop`（合約）：不影響，沒碰處置閘與條款綁定。
- `pitfalls-code-loop`：風險在 F2、F3。
- `retrieval-ranking`：閘門一律用內建值，離線兩個入口照舊，不影響排序行為。
- `回合結束寫法檢查`：受 F1 影響。
- `graph-sync-coverage`：原提醒照印；多講的內容受 F1 第 4 點影響。
- `掛鉤存活事件`：新增 `off` 不會被當成 `ok`，寫帳仍是一條路。
- `測試執行器`：見 F4、F5。
- 只列名的節點：依名稱與本次查到的程式判斷，`lumos-cli-lifecycle`、`lumos-cli-read` 與「取git路徑」那篇不受影響。`hook信任邊界` 不受影響，新增內容不執行專案裡的碼。「hook事件帳順著連結寫到repo外」的寫法沒有改，新入口要沿用同一個寫帳函式。`anchor-integrity` 只牽涉實作時的簽章流程。這幾篇的全文我沒有開。

## 檢查範圍
我讀完整份凍結 spec，對照了主程式、兩支收工掛鉤、推送掛鉤、測試執行器與 `gate-table` 分支。沒有跑任何測試，F4 是讀程式推出的路徑，沒有實跑重現。沒有改任何檔，也沒建臨時目錄（確認過不存在，所以沒跑刪除）。

result: 最嚴重等級 major，blocking 共 4 條（F1 收工略過寫法檢查沒有讀取點、F2 略過守衛與只記本機帳衝突、F3 對照表會重做成第二張、F4 子程序繼承結果檔位置造成假的「沒照常判」）
