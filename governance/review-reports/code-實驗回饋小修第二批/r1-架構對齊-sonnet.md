severity: minor

我只審了 `scripts/lumos` 的 hunk,測試與筆記的 hunk 沒讀。沒有 major:新碼放的層、依賴方向、錯誤回傳、印訊息方式都跟鄰居一致,也沒有發現自創的第二套工具函式。

## 問 1:分層與依賴方向
一致,沒有跨層直呼。
- `_sc_judge` 放在 `_sc_*` 小改動閘那一族,直接呼叫 `_vendored_state`、`_diff_range_ends`、`_is_toolchain_repo`。鄰居也這樣用:`scripts/lumos:37284`、`51187`、`51618` 都直接叫 `_vendored_state`。
- 「消費專案才跳、工具鏈本體不跳」的判斷,跟 `_vendored_skip`(`scripts/lumos:36505`)同一套。
- 起點為空時回空集合的寫法,跟 `_vendored_skip` 的 `if _start` 一致(`scripts/lumos:36512`)。
- `_dispatch_seat_elems` 由 `_roster_dispatch_entries` 和 `cmd_seat_check` 共用,是把形狀判斷收成單一來源,符合專案的做法。
- `_seat_check_*` 和 `_tg_config_range_skip` 沿用各自那族的前綴。

## 問 2:命名與錯誤處理
大致一致。
- `cmd_seat_check` 沿用「`擋下:…` 印到 stderr、回 rc2」,JSON 新欄位 `seat_used`、`out_of_scope_skipped`、`unreadable` 也是蛇形,跟既有的 `out_of_scope`、`unreported` 一致。
- 回顯外來席名時用 `_kill_esc`(`cmd_seat_check` 的 LookupError 分支、`--seat` 提示),跟鄰居一致。
- `lint-waive --diff` 的互斥檢查是 inline 的 `擋下:… return 2`,跟 `dispatch-lens` 的 `_modes` 寫法不同但同屬 inline 驗參數,不算第二種做法。

## 問 3:第二種做法
沒有 major。以下是三條 minor。

A1
severity: minor
blocking: 否
file: `scripts/lumos:39905-39930`(`cmd_seat_check` 裡新加的 `raise LookupError(why)` 與對應的 `except LookupError`)
- 鄰居有自己的例外類別:`_ChoiceNoTool`、`_ChoiceUnverifiable`(`scripts/lumos:79xxx` 一帶)、`_NoteRereadArgErr`(`scripts/lumos:59826`)。
- 這裡改用內建的 `LookupError`,而 `KeyError`、`IndexError` 都是它的子類別。
- 目前 try 區塊裡沒有會丟 `KeyError` 或 `IndexError` 的地方,所以給不出具體失敗場景。
- 風險在以後:有人往這個 try 加了字典取值,錯誤會被誤報成「挑不到要對的那一席」。
引句:「        if seat is not None and chosen is None:
            raise LookupError(why)」

A2
severity: minor
blocking: 否
file: `scripts/lumos:16763`(`_small_change_check`)、`scripts/lumos:45947`(`_lint_new_tools`)
- 「改動裡沒有工具副本檔名才不算 `_vendored_skip`」這個捷徑,在兩個呼叫端各寫了一份。
- 其他呼叫端都是無條件呼叫:`scripts/lumos:42016`、`67805`、`72178`、`79227`。
- 兩處的判斷式有細節差異:一處是 `f[0] in _VENDORED_ALL`,另一處是 `_posix_norm(a) in _VENDORED_ALL`。
- 目前兩邊的資料來源各自正規化過,沒有失敗場景。
- 要維持一致,捷徑該放進 `_vendored_skip` 本身。
引句:「skip = _vendored_skip(rr, git_range) if any(f[0] in _VENDORED_ALL for f in files) else frozenset()」

A3
severity: minor
blocking: 否
file: `scripts/lumos:45811`(`_lint_new`)
- 新的 `_range_start_sha`(`scripts/lumos:71906`)只接到 `cmd_test_guard` 和 `_choice_range`。
- `lint-new` 的 `--diff` 還留著原本的 inline 寫法:`_EMPTY_TREE_SHA if base_ref == _EMPTY_TREE_SHA else _lens_full_sha(...)`。這就是 `cmd_test_guard` 被取代掉的那一行。
- 結果是同樣的 `--diff` 空樹縮寫,`lint-new` 不認、`test-guard` 認。
- 這是範圍問題:計劃只列了三個指令。如果計劃有意只收這三條,`lint-new` 不改是合理的,只是專案裡留了兩種解起點的寫法。
- 證據:`scripts/lumos:45811` 附近有 inline 的 `_EMPTY_TREE_SHA if … else _lens_full_sha`。
引句:「        a, z = _range_start_sha(rr, ends[0]), _lens_full_sha(rr, ends[1])」

## ⚠ 行為差異(不屬架構對齊,順帶回報)
- `_roster_dispatch_entries` 改走共用的 `_dispatch_seat_elems` 後,有兩處行為跟原本不同:
  1. 同時有頂層 `auditor` 和 `seats` 的檔,原本取頂層 `auditor`,現在取 `seats`。diff 的註解說這是刻意的。
  2. 沒有 `auditor` 的扁平物件(例如 `{"foo":1}`),原本算「跳過、不計」,現在算一個無名席,進 unknown 桶。
- 第 2 點沒有在註解裡交代。我是從程式推論,沒有實跑。

最嚴重 severity:minor;blocking 共 0 條
