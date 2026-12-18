severity: minor

這份 diff 在結構上跟既有做法一致,只有兩處小偏差,都是測試或筆記寫法,不是程式分層。

## 1. 分層與依賴方向:對齊
- `_spec_gate_run_clauses` 還是 `_spec_gate_judge_items` 的呼叫端,拿同一份逐支列,聚合和印出留在呼叫端(`scripts/lumos` 規格閘一帶),跟原本一樣。
- 新函式 `_finding_flag_fill_hint` 放在 `_finding_seat_parse` 正上方,由 `_finding_seat_parse` 和 `cmd_canary` 的 kind、severity 擋下處呼叫,沒有跨層直呼。
- 它用的是既有的 `_sh_quote`(`scripts/lumos:479`)和 `_kill_esc`(`scripts/lumos:32805`)。
- 印給人照貼的指令也是 `_sh_quote`:file: `scripts/lumos:17844`、`scripts/lumos:20698` 都是同樣用法。

## 2. 命名與錯誤處理:對齊
- 擋下訊息仍走 stderr,補齊提示行首縮兩格,跟鄰居的擋下後續行一致:file: `scripts/lumos:24469`、`scripts/lumos:24475`、`scripts/lumos:22038`。
- 外來字串整行過 `_kill_esc(..., hidden=True, wide=True)`,跟既有整串過的寫法一致:file: `scripts/lumos:16415`、`scripts/lumos:7088`、`scripts/lumos:9458`。
- 「另有 N 支」的句型有既有用例:file: `scripts/lumos:2741`、`scripts/lumos:4696`、`scripts/lumos:9430`,新寫法同型。
- 常數 `_SPEC_GATE_RUN_SHOWN` 有底線前綴、大寫,放在使用的函式上方並附註解,跟 `_DOCTOR_LINE_MAX` 這類同層常數寫法一致。專案裡沒有現成的 `_SHOWN` 後綴,但也不構成不一致。
- 出處席位那路拿掉「還沒標的」括號、改由提示行講,跟 kind、severity 兩路(擋下行有 `標了 {sorted(F)}`)略有不同,但不會講兩遍,是刻意的。

## 3. 第二種做法:大致沒有
- 沒有自創工具函式;引號和消毒都用既有的。
- 三個旗標共用一個提示函式,不是各補各的。
- 筆記摘要行的鍵(`WHY:` 的 `[出處:]` `[因:]` `[不選:]` `[test:]`、`PITFALL:` 加 `[修法:]` `[test:]`)和鄰近行一致。
- 問題單用 `## 修法` 小標題,既有已解決的問題單有三篇這樣寫。
- 測試:
  - 用 `_load_lumos_inproc()` 和 `contextlib.redirect_stderr`/`redirect_stdout`,跟既有一致:file: `scripts/test_lumos.py:292`、`scripts/test_lumos.py:1326`、`scripts/test_lumos.py:12350`。
  - 換模組函式用 `m._x = lambda ...` 加 try/finally 還原,跟 `scripts/test_lumos.py:15649`、`scripts/test_lumos.py:22398` 同一做法。
  - 測試名取 `t_spec_gate_*` 同族。

## 不對齊的發現

### F1 問題單小標題帶日期
severity: minor
blocking: no
引句:「+## 修法(2026-12-18)」
已解決的問題單通常寫成 `## 修法`:file: `docs/lumos-toolchain-knowledge/Issues/E2時區跨日誤報.md:30`、`docs/lumos-toolchain-knowledge/Issues/choice-kill存活一律說沒有測試守著.md:35`。日期已經在 `updated:` 和摘要的 `[修法:2026-12-18 …]` 裡,小標題再帶日期是多餘的偏差。專案裡也有 `## 可數事實(2026-08-20 實測)` 這種帶日期的小標題,所以只列 minor。

### F2 規格閘測試 ④b 的還原寫法跟同檔其他段不一致
severity: minor
blocking: no
引句:「+        m._spec_gate_judge_items = lambda *a, **kw: (rows, None)」
同一支測試第一次(④)換掉函式後,finally 還原的是 `real`。④b 的 finally 卻把它設回一個回傳 `rows` 的 lambda,而不是 `real`,後面 ⑦ 才又接著換。既有的 try/finally 一律還原成原函式(file: `scripts/test_lumos.py:15649` 一帶)。結構上沒有新做法,只是這一處還原目標跟鄰居和同測試其他段不一樣。

不對齊共 2 條,其中 major 0 條

臨時目錄已用派工詞給的那行指令清掉。
