severity: minor

我只讀了 `r1-snapshot.patch` 的 `scripts/lumos` 與 `scripts/test_lumos.py` 兩段,並對照現有程式碼。沒有跑測試,也沒有建複本,所以沒有要清的暫存。

## 問 1:分層與依賴方向

- 已讀,無 finding。
- 新碼落在原本的位置,呼叫鏈沒變。
  - `_kill_merge_base`(`scripts/lumos:30024`、`30032`、`30042`)呼叫 `_kill_merge_base_run`(`scripts/lumos:30059`),後者再呼叫 `_choice_merge_classify`。
  - `_kill_merge_emit`(`scripts/lumos:30213`)仍由 `_kill_merge_screen`(`scripts/lumos:30280`)呼叫。
  - `_kill_merge_iter` 多接 `c.merge_solo`,與既有的 `_kill_merge_failed_first(c, chunk)` 同一層。
- 新欄位 `mg.isolated` 是 `_KillMerge`(合併狀態物件)的屬性,跟 `init_off`、`trips` 同在 `scripts/lumos:29153` 附近。
- 帳欄 `merge_isolated` 的寫入走 `_choice_kill_report`(`scripts/lumos:82019`),與 `merge_init_off`(`scripts/lumos:82017`)同一處。讀取走型別表(`scripts/lumos:18592`)與 `cmd_gov` 的讀法(`scripts/lumos:18710`)。
- 沒有跨層直呼。

## 問 2:命名與錯誤處理

- 已讀,無 finding。
- 命名:`_CHOICE_MERGE_ISOLATE_ROUNDS` 沿用 `_CHOICE_MERGE_*` 前綴,`_choice_merge_fail_lists`、`merge_solo`、`isolated` 也跟鄰居同形。
- 停止訊號:移出重跑前用 `c.hk.between()`,與 `_kill_merge_base` 內其他兩處一致,不是另寫一套。
- 日誌:警示一律走 `print(..., file=sys.stderr)`、帶 `⚠ {_kill_esc(c.plat)}:` 前綴,跟既有的 `⚠` 行同格式。
- 帳欄預設:缺欄位讀成空字典(`or {}`),與 `merge_init_off` 同寫法。
- 型別表:`merge_isolated` 併進 `(dict,)` 那一行,沒有另開新寫法。

## 問 3:第二種做法

- 已讀,無 finding。三個看起來像「第二種做法」的地方,對照鄰居後都有先例。
- 第二個出參 `stray`:鄰居已有 `failed=` 出參,這次另加 `stray=`,傳法與「回傳形狀不變」的約定都沿用同一套。新增的 `_choice_merge_fail_lists`(`scripts/lumos`,diff 中 `-def _choice_merge_classify` 的上方)只是把兩份出參的填法收在一處。
- 假 Gradle 新鍵 `__mfail_by__`(`scripts/test_lumos.py:146389`):
  - 它是 `__mfail__`(`scripts/test_lumos.py:146386`)的「依測試名」版本。
  - 既有的 `__merge__` / `__merge_by__`(`scripts/test_lumos.py:146350`)就是這種成對關係,鍵形狀(逗號接的名字 → 狀態)也完全相同。
  - 所以是同一個模式的延伸,不是新形狀。
  - 計劃已寫明為什麼不直接用 `__merge_by__`:它的 fail 只紅第一支。
- 帳欄 `merge_isolated` 的值是 `{平台: {lane, n, names}}` 的兩層字典。`merge_unclean`(`{平台: {原因: 次數}}`)已是同樣的兩層形狀,不是新形狀。

## 附帶觀察(不計入不對齊)

- ⚠ 交編排者:`_kill_merge_iter` 直接讀 `c.merge_solo`,而 `_kill_merge_failed_first` 讀 `merge_failed`、`merge_back` 時用 `getattr(c, ..., None)` 防守。這件事鄰居本身就不一致,專案沒有單一既有做法可對,所以不判。目前 `_kill_merge_screen` 一定先把它清空再賦值,行為正確。

不對齊共 0 條,其中 major 0 條

最嚴重:minor
blocking 條數:0
