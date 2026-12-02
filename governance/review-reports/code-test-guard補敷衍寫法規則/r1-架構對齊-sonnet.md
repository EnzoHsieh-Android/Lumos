severity: minor

我對照了 scripts/lumos 既有的 test-guard 寫法、check.py 的借用接法和測試輔助函式。新規則的候選產生、身分格式、上限、載入 lumos 的方式、`_TG_LIMITS` 的寫法都沿用既有做法。效能測試的相對倍數量法也有前例。找不到引入第二套做法的 major。只有兩條 minor 的重複寫法。

對照到「一樣」的地方如下。

- **候選產生與身分**:新規則走 `_tg_cand(rule, …, f"{k}\x00{text}", seen[text], extra=…)`。這跟既有 `expected-changed` 的 `f"{k}\x00{c}", seen[c]` 是同一套(nth 計法一致)。
  - file: `scripts/lumos:57175`、`scripts/lumos:56628`
  - patch 引句見 A2。
- **規則表與限制**:新規則加進 `_TG_WHY`,不另立表。`_TG_LIMITS` 加條文,沿用既有的單條字串與 `test-quality-standard.md` 同步測試。
  - file: `scripts/test_lumos.py:125734`
- **上限**:沿用 `_TG_MAX_STMTS`,沒有另訂常數。
  - file: `scripts/lumos:55884`
- **check.py 接法**:`tq_wiring_problems(text, rows, lumos=None)` 的簽名、「`lumos is None` 才 `load_lumos()`」的退路、回傳 `[(id, 原因)]`,都跟 `api_decision_problems` 一致。主流程和 `--catalog-only` 都用帶 `lumos=` 的呼叫,沒有新的載入方式。
  - file: `configs/ast-grep/kotlin-android/check.py:1074`
- **測試輔助與效能量測**:用 `_tqg_repo`、`_tqg_cands`、`_tqg_gate_repo`、`_tqg_verdict`、`_rb_*`。效能測試比相對倍數、取三次最快,前例是 `scripts/test_lumos.py:81181` 一帶。

## A1 `_tg_eq_sides` 與 `_tg_infix_sides` 在既有的斷言拆法旁邊另開了一套
severity: minor
blocking: 否

既有的 `_tg_split_expected` 已負責「拆出預期值與實際值」。它包含訊息參數位置(`_tg_split_first_arg`)、具名 `expected=`、中綴 `shouldBe`。新增的 `_tg_eq_sides` 重寫了三參數時訊息在前或在後的判斷,`_tg_infix_sides` 重寫了 `shouldBe` 的左右切法。docstring 有說明理由:既有那支認不得 `isSameAs`,而且會切出 `containsExactly`。

兩套切法並存之後,日後改「訊息參數怎麼判」要改兩處。這是日後會分歧的風險,不是現在就錯,所以列 minor。比較穩的做法是在 `_tg_split_expected` 旁加選項,或讓兩者共用 `_tg_split_first_arg` 的訊息判斷。

引句:「不用 _tg_split_expected(它認不得 isSameAs、會切出 containsExactly)。」

file: `scripts/lumos:56250`、`scripts/lumos:56314`

## A2 fn dict 上新增 `_spans`、`_nls` 快取欄,專案裡沒有同類前例
severity: minor
blocking: 否

`_tg_functions` 產出的 fn dict 目前全是一次建好、之後不變的欄位。新增的 `_spans`、`_nls` 是第一批在使用時才補寫的欄位。底線前綴 key 在其他地方有前例(例如 `rep["_inventory"]`、`d["_seq"]`、`t["_unapproved"]`),但那些是暫存記號,不是快取。

測試也得靠 `f.pop("_spans", None)` 伸進內部才能量到真正的切法耗時。它能用,但是新做法。如果要保持 fn dict 不變,可以在 `_tg_fn_findings` 內算一次 spans 再傳下去。呼叫端 `_tg_fn_findings` 已經把 `spans` 當參數往下傳,`_tg_statements` 另外取一次的重複才是快取的理由。

引句:「同一支函式只切一次(結果存在 fn 的 _spans 欄,mbody 不會變)。」

file: `scripts/lumos:56062`(`_tg_functions` 建 fn dict 的位置,全是一次建好的欄位)

最嚴重 severity:minor;blocking 共 0 條
