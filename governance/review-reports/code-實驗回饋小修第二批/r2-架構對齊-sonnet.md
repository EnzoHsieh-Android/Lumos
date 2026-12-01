severity: major

三問都有對照,結論放在最後。

**問 1 分層與依賴方向:一致,沒有跨層直呼。**
- `_vendored_range_states` 和 `_vendored_has_names` 放在 `_vendored_skip` 正上方,只呼叫同層的 `_diff_range_ends`、`_vendored_state`、`_posix_norm`。file: `scripts/lumos:36480`、`scripts/lumos:36442`、`scripts/lumos:495`。
- 呼叫端 `_small_change_check` → `_sc_history`、`_sc_judge`、`_vendored_skip` 沿用原有的往下呼叫方向,`states` 以選填參數往下傳。file: `scripts/lumos:16766`。
- `_vendored_skip` 新增的 `paths` 和 `states` 是選填。其他呼叫端不傳也行,行為不變。file: `scripts/lumos:42047`、`scripts/lumos:67840`、`scripts/lumos:72213`、`scripts/lumos:77367`、`scripts/lumos:79262`。
- `45980` 那一處也用 `paths=` 傳法,所以 `paths` 不是只有這次修補在用。
- `_dispatch_seat_elems` 在 roster 與 seat-check 兩處共用。回傳值加了一欄 `kind`,兩個呼叫端都已改成三元組解包。file: `scripts/lumos:23015`、`scripts/lumos:39935`。

**問 2 命名與錯誤處理:一致。**
- `_SeatPickError(Exception)` 是專屬例外類別,命名是 `_` 加駝峰,和 `_ChoiceNoTool`(`scripts/lumos:79102`)、`_KillHalt`(`scripts/lumos:28878`)同款。它不繼承 `LookupError`,所以別處冒出的 `LookupError` 不會被吞掉。
- 專案裡 `_NoteRereadArgErr(_NoteRereadStop)`(`scripts/lumos:58275`)有基底類別。`_SeatPickError` 沒有,這只是寫法偏好,不列。
- 「擋下:…」維持印到 stderr 加 rc2。這個函式裡的 `_kill_esc` 用法,和 `scripts/lumos:40030` 已有的寫法相同。

**問 3 第二種做法:有一處。**

severity: major
blocking: 是
file: `scripts/lumos:39905-39912`(`_seat_check_say`),及它在 `scripts/lumos:39973`、`scripts/lumos:39975`、`scripts/lumos:40020-40032` 的 7 處呼叫。
說明:專案原有的做法是在印出之前先過消毒函式,不在 `print` 外面包 `try/except UnicodeEncodeError` 再印備援。
- `_esc_clean` 的註解寫明目的:孤立代理字元「印到終端或 json.dumps(ensure_ascii=False) 會整支炸掉」,所以先換掉。file: `scripts/lumos:21809-21822`。
- `_nodehome_show` 把非 UTF-8 的路徑換成替代字元再印。file: `scripts/lumos:50581`。
- `_drift_m1_show` 是 `try: _nodehome_show` 加 `backslashreplace` 的消毒,函式裡明寫「原本原樣寫進帳,編碼時丟 UnicodeEncodeError」。file: `scripts/lumos:64113-64119`。
- `_kill_esc` 把代理字元換成可見的 `\uXXXX`,seat-check 自己的 `scripts/lumos:40030` 就用它處理 `unreadable`。

修補卻另寫了一支「先印、爆了才改印備援」的函式,只管 stdout。同一個函式裡現在有四種印法:
- 未讀到的材料:先 `_kill_esc` 再印。
- 引句和 `unreported` 路徑:靠 `_seat_check_say` 事後補。
- stderr 的 `擋下:審查報告或派工單讀不到: {e}`:`e` 沒消毒。file: `scripts/lumos:39964`。
- 出界記錄寫不進去那一行:`e` 也沒消毒。file: `scripts/lumos:40017`。

這樣同函式內對「外來字串怎麼印」有兩套規則。要和既有做法一致,就在組字串的來源(`mp`、`q`、`out["report"]` 等)用 `_kill_esc` 或 `_esc_clean`,不另立 `_seat_check_say`。

另一個差異:fallback 的 JSON 走 `json.dumps(out)` 的 `ensure_ascii=True` 版。專案裡其他 JSON 輸出沒有這種「爆了再換 ensure_ascii」的寫法,都是先消毒值。

重現指令(可當場確認專案裡沒有同款的先印後補寫法):
`grep -n 'except UnicodeEncodeError' /Users/enzo/harness/lumos-lab-fixes2/scripts/lumos`
輸出的位置裡,除了 `scripts/lumos:39911` 這一處,其他都是在 `.encode("utf-8")` 做驗證或擋輸入。沒有任何一處是包在 `print` 外面做備援輸出。我這次只讀碼和 grep,沒有實際跑 seat-check 製造代理字元,所以「`_seat_check_say` 與消毒函式行為是否等價」沒有驗過。

引句:「印不出時改印 fallback(JSON 用 ensure_ascii 版,解回來字串不變),沒給就把印不出的字元換成 \\uXXXX。」

未新增檔案,`/tmp/lumos-seat-work/code-實驗回饋小修第二批/r2-架構對齊-sonnet` 也沒有建立。

最嚴重 severity:major;blocking 共 1 條
