severity: minor

整份 diff 沒有第二種做法,也沒有跨層直呼。有兩條 minor。

## 1. 分層與依賴方向:對齊

- **範圍推導仍只算一處。**
  - 本機不帶範圍的路徑(`_codeloop_default_range`,`scripts/lumos:86686`)改成呼叫 `_push_range_start`(`scripts/lumos:73179`)。
  - 掛鉤的 `pp_block_range_for` 一樣問 `lumos push-range`。這跟漂移檢查在 `scripts/lumos:85714` 用單一來源是同一個做法。
  - 本機傳進去的 `extra_mainlines` 預設為空,推送閘與 CI 的行為不變。
  - `_lens_default_base` 的本機 main/master 迴圈抽成 `_local_mainline_extras`(`scripts/lumos:73541`),兩邊共用,沒有複製一份。
  - 本機的遠端舊值另有 `_codeloop_local_push_old`(`scripts/lumos:73550`),因為本機沒有掛鉤給的舊值。它沿用 `_lens_default_remote`、`_lens_git`、`_lens_full_sha`,沒有另造 git 呼叫。
- **掛鉤沒有自己算本該由 lumos 算的東西。**
  - `pp_block_range_for` 是原有函式,只放寬條件(`scripts/hooks/pre-push:68-70`)。
  - 新增的「簽出與被推版本不同」提醒是純 bash 比對 sha,不碰範圍推導。
- **`_codeloop_default_range` 回傳值由 2 個變 3 個,呼叫端都跟著改。**
  - 正式碼的兩個呼叫端:`scripts/lumos:79827`、`scripts/lumos:86870`。
  - 測試的兩個呼叫端取 `got[1]`、`got[0..2]`,也相容。
- **收尾順序提示放在單一來源。**
  - `_FINISH_ORDER` 與 `_finish_order_hint`(`scripts/lumos:43970-43990`)放在簿記檔清單旁。
  - 五處消費者(放行、回頭重讀兩處、表態、`code-loop pass`)只呼叫它,不各自拼句。
- **表態的 `carried_from` 與盲判分支同一套邏輯。**
  - `_kt_bj_read` 加 `fallback`,用既有的 `_kt_bj_fold` 與 `_codeloop_ledger_events` 讀治理帳,沒有另一套讀帳方式。
  - 寫入驗證 `_disp_carried_from_apply` 用既有的 `_codeloop_read_dispositions`。

## 2. 命名與錯誤處理:大致對齊,有兩條 minor

- 對齊的部分:
  - 用 `_kill_esc` 跳脫檔名(`scripts/lumos:78815`、`scripts/lumos:86568`),用 `_esc_clean` 跳脫分支名(`scripts/lumos:86612`、`scripts/lumos:87413`)。
  - 擋下類訊息印 stderr,「擋下:」開頭、回傳碼 2,跟鄰居 `reread-record` 一致。
  - 新常數 `_FIX_TEST_ONLY_HINT`、`_RECORD_BLAME_MAX` 的命名與前綴跟同區的 `_FIX_CHECK_*`、`_CODELOOP_BOOKKEEPING_HEAD_CAP` 一致。

### F1 `_codeloop_bookkeeping_code` 成了沒人呼叫的舊包裝
severity: minor
blocking: 否
引句:「got = _codeloop_bookkeeping_code_files(repo_root, rec_sha, marker_sha, files, timeout=timeout)」
佐證 file: `scripts/lumos:78839`
- 唯一的呼叫端 `_codeloop_record_valid_ex` 這次改呼叫 `_codeloop_bookkeeping_code_files`。
- 布林版全 repo 搜不到其他呼叫(`scripts/test_lumos.py` 也沒有)。留著它,接手的人會以為判簿記檔有兩條路。
- 建議刪掉,或補一支測試釘住它的存在理由。
- 結構沒問題,所以是 minor。

### F2 `_disp_expired` 靠問題文字開頭「表態記錄過期」判斷
severity: minor
blocking: 否
引句:「return any(str(x).startswith("表態記錄過期") for x in (dv or {}).get("problems") or [])」
佐證 file: `scripts/lumos:87778`(對照產生端 `scripts/lumos:86407`)
- 鄰居的做法是用字面的 `reason_kind` 分類,例如 `scripts/lumos:76970` 的 `kinds = [b.get("reason_kind") ...]`。
- 這裡改成比對人類可讀句子的開頭。產生端的句子改字,收尾順序提示會無聲消失。
- 只有表態這一道在做這件事,而且有兩個呼叫點(`scripts/lumos:76973`、`scripts/lumos:87795`),所以只是格式不一致,不是第二種做法。

## 3. 第二種做法:沒有

- 掛鉤的 `pp_range_for`、`pp_block_range_for`、`_PP_BR` 照舊,只放寬條件並改訊息。
- 掛鉤註解已講明 `_range`、每支檔有家那道、`_brange` 三套並存,收斂路記在 Issues。這次沒新增第四套。
- `_fix_changed_tests`(`scripts/lumos:24305`)重用 `_walk_test_files` 與 `load_test_profile`,沒有自創判法。
- `_kt_sit_shift_evidence`(`scripts/lumos:86553`)重用 `_dispositions_split_path_line` 與 `_kill_esc`。
- `_codeloop_bookkeeping_code_files` 的判法(模式 100755、副檔名、`#!` 首行、特殊字元、讀不到)跟原函式逐條相同,只改成回路徑清單。

不對齊共 2 條,其中 major 0 條
