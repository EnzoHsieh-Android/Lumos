severity: minor

一個 major 都沒有。修補沒有引入第二種做法,也沒有跨層直呼。唯一一條是 minor。

## 三問

**問 1,分層與依賴方向:一致。**
- `cmd_seat_check` 仍是命令層。它只呼叫同層的 `_dispatch_seat_elems`、`_seat_check_materials`、`_seat_check_names`、`_seat_check_pick`、`_quote_rows` 和 `_kill_esc`,沒有往下跳層。
- `_sc_judge` 的改動只在本函式內:改成新舊路徑都看(`f[4]` 是舊路徑,元組形狀見 `_sc_changed_files` 的 docstring)。呼叫鏈 `_small_change_check` → `_sc_judge` 沒變。
- `_lint_new_verdict` 的空樹改寫仍透過 `_range_start_sha`,和 test-guard、choice-points 同一支。
- 刪掉 `_seat_check_say` 是收斂:印輸出的路徑少了一條專用分支。

**問 2,命名與錯誤處理:一致。**
- 例外訊息的跳脫寫成 `_kill_esc(str(e))`,與 `scripts/lumos:26978`、`scripts/lumos:77340` 同一寫法。
- 超深巢狀 JSON 的處理是在 except 元組加 `RecursionError`,與 `scripts/lumos:9004`、`12041`、`19436`、`22107` 等一致。
- 錯誤出口仍是 `print(..., file=sys.stderr)` 加 `return 2`,沒變。
- `_kill_esc`(無損、看得見)與 `_esc_clean`(有損、換空格)的取捨,和 `_esc_clean` docstring(`scripts/lumos:21810`)寫的分工一致:JSON 骨架、設定檔字樣用 `_kill_esc`。
- 測試命名是 `t_*`,並沿用既有的 `_fx2_*` 輔助函式。`t_s1_seat_check_preflight_order` 在受限執行環境裡多塞一個 `_kill_esc` 替身,做法同它原有的 `_quote_norm` 替身。

**問 3,第二種做法:沒有。**
- 輸出前跳脫仍用既有的 `_kill_esc`,沒有自刻跳脫函式。`cmd_seat_check` 內新加的 `def esc(v)` 只是多包一層「非字串原樣放行」,內部呼叫的還是 `_kill_esc`。
- `RecursionError` 沒有另造深度守衛,走既有的 except 元組寫法。`_secinv_json_loads`(`scripts/lumos:8808`)那套專屬深度檢查只用在資安核可鏈,這裡沒用它,與其他 JSON 讀取點一致。
- 越界帳檔目前沒有任何讀取端(grep `out_of_scope` 與 `--ledger` 只在 `cmd_seat_check` 和參數定義),所以寫入時就跳脫不會讓下游對不上。

## A1 共用的派工單切席函式帶進了 roster 專屬的判斷
severity: minor
blocking: 否
`scripts/lumos`:`_dispatch_seat_elems`(約 `22990` 起)的 docstring 寫明它「只切出每席的元素,不取名」,是 roster 與 seat-check 共用的。修補在它開頭加了一條判斷:頂層有 `auditor` 就走 flat 並回 `[obj], "flat", None`。這條是 roster 的概念,`seat-check` 取名用的是 `seat`、`auditor`、`id` 三欄。鄰居的慣例是共用函式只管形狀,取名與跳過由各自呼叫端判。具體影響:`seat-check` 吃到 `{"auditor":"claude","seats":[]}` 時,也會整份算一席,而不是走「seats 優先」。這與計劃(代碼審 r2 G2)要求的「照主線舊判法」同向,所以不算行為錯,只是共用層的職責變寬。
引句:「if isinstance(obj, dict) and "auditor" in obj and not (isinstance(obj.get("seats"), list) and obj["seats"]):」

## 已確認不列的項目
- 新增的測試函式 `t_seat_check_deep_json` 前只空一行(其餘測試函式之間空兩行)。這是風格問題,而且若 ruff 的行長與空行規則會擋,推送閘本來就會報,所以沒列。
- `_kill_esc` 的呼叫量(約 238 處)遠多於直接包一層 `esc` 的做法,但包裝只為了 `None` 與非字串放行,不算第二種做法。

我的臨時目錄 `/tmp/lumos-seat-work/code-實驗回饋小修第二批/r3-架構對齊-sonnet` 一直沒建立,沒有東西需要刪。

最嚴重 severity:minor;blocking 共 0 條
