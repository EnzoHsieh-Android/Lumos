severity: major

### A1 盲判紀錄有兩套折法,舊的那套還在給 gov --stats 用
severity: major
blocking: 是 — 同一批事件現在有兩種折法(引入第二種做法)
引句:「依行序的 blind-judge 事件 → (cells, paired)。cells 折第一盲判與配自己分支第一盲判的仲裁」
對照的既有寫法:file: `scripts/lumos:80397`(`_kt_bj_fold`)與 file: `scripts/lumos:18575`(`cells = _kt_bj_fold(bj)`,gov --stats)
說明:這份 diff 新增 `_kt_bj_fold_paired`,把帶 first_branch 的仲裁分開另收。`_kt_bj_fold` 沒改也沒刪,gov --stats 仍用它。
- 帶 first_branch 的仲裁列會在 stats 那條路徑被當成目標分支自己的仲裁格,跟 check、樣板、寫入讀到的格不同。
- 沒被修改的 `_kt_bj_fold` 文件字串仍寫「核對、寫入前的重複檢查與 gov --stats 共用這一支」,現在已經不是事實。
- 我只讀了這兩處呼叫,沒實際跑 stats 去驗數字會不會差。
- 鄰居的做法是一個折函式,各消費端共用。

### A2 新哨兵寫成字串、卻用 is 比對,兩種既有寫法各借一半
severity: minor
blocking: 否 — 只是哨兵宣告與比對寫法跟鄰居不一致,結構沒錯
引句:「_CODELOOP_NOT_JUDGED = "不判:沒有任何遠端"」
對照的既有寫法:file: `scripts/lumos:74118`(`_PUSH_START_UNKNOWN = "判不了"`,用 `==` 比)、file: `scripts/lumos:29927`、`scripts/lumos:30268`、`scripts/lumos:63954`、`scripts/lumos:24878`(`object()` 搭配 `is`)
說明:
- 專案裡 `is` 比對的哨兵都是 `object()`,字串哨兵都用 `==`。
- 新常數是字串,卻在 `scripts/lumos:80985`、`scripts/lumos:81807`、`scripts/lumos:88380` 用 `is`。
- 它的註解還寫「同 _PUSH_START_UNKNOWN 那種寫法」,但比對方式並不相同。
- 它塞進原本放 sha 的起點欄,這點跟 `_PUSH_START_UNKNOWN` 一致。
- 它又沿 `_kt_bj_segments` 傳進範圍欄,等於多了一個放哨兵的位置。

### A3 判「沒有遠端」又多一個具名函式,失敗方向跟鄰居相反 ⚠
severity: minor
blocking: 否 — 失敗方向是刻意的、註解兩邊互指;但專案裡這件事本來就沒有統一寫法,交編排者裁
引句:「r is not None and r.returncode == 0 and not r.stdout.split()」
對照的既有寫法:file: `scripts/lumos:78025`(`_codeloop_pass_choice`,跑失敗當沒有遠端)、file: `scripts/lumos:67914`(跑失敗當空清單)、file: `scripts/lumos:37933`、file: `scripts/lumos:74540`(`_lens_default_remote`)
說明:
- 鄰居各自就地解析 `git remote`,沒有共用的「有沒有遠端」函式。
- 新增的 `_codeloop_no_remote` 是第一支具名函式,而且失敗方向跟 `_codeloop_pass_choice` 相反。
- 這是第四種寫法,但鄰居本身已經三種各寫各的。
- 我不確定該算「第二種做法」還是「鄰居本來就不一致」。

## 三問

**1. 分層與依賴方向:對齊。**
- 放行出口放在共用起點算法 `_codeloop_default_range`(`scripts/lumos:87910`)。
- 只有 2 個呼叫端:`scripts/lumos:88379`(check 與 pass 兩道,透過 `_codeloop_guard_verdict` 傳 `not_judged`)和 `scripts/lumos:80927`(盲判)。兩邊都處理了哨兵。
- 起點從 `_push_range_start`(`scripts/lumos:74196`)算,哨兵只在算成空樹之後才多問一次 `git remote`。
- 推送閘走的是 `_push_range_start` 本身,沒被牽動。
- 唯一的結構問題是 A1。

**2. 命名與錯誤處理:大致對齊。**
- 放行時記 fail-open 帳:`_gate_failopen(...,"code-loop",...)` 加 `tier: "unknown"`,跟 `scripts/lumos:88373`、`scripts/lumos:88390` 的鄰居同形。
- 盲判擋下走 stderr 加 rc 2,pass 走 stderr 加 `return True`,都跟鄰居一致。
- 哨兵宣告與比對寫法的差異見 A2。

**3. 第二種做法:有,見 A1。** 另有 A2、A3 兩處小偏離。

**收尾順序常數與手冊同步:對齊。**
- `_FINISH_ORDER_BACK` 是程式常數單源,`_finish_order_hint` 用 f-string 引用它。
- 兩份手冊同步,守衛測試 `t_finish_order_back_to_reread` 在 `scripts/test_lumos.py:162544` 做圈號正規化後全文比對。
- 這跟既有的 `_FINISH_ORDER` 加 `t_finish_order_docs_match`(`scripts/test_lumos.py:162502`)是同一做法。
- 不同的是比對方式:`_FINISH_ORDER` 是逐步解析手冊的編號清單,`_FINISH_ORDER_BACK` 是子字串比對,不算第二種做法。
- 測試多了一道禁止舊句(`_FO_BACK_OLD`),是額外的守衛,不衝突。

不對齊共 3 條,其中 major 1 條
