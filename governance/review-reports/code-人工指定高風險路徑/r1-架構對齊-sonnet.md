severity: minor

## 六問

1. **讀宣告檔:同一種做法,只有工作目錄那支另寫。**
   - `_risk_paths_ref_json` 在預檢後走既有的 `_lumos_config_at_ref(strict=True, rel=...)`。這跟 `_arch_legacy_at`、`_arch_targets_at` 是同一條路,嚴格 UTF-8 與 BOM 都由 `_json_at_ref` 處理。
   - `_risk_paths_worktree_json` 是新寫的。專案裡已有安全讀檔的小工具:`_regular_own_fd(require_owner=False)` 加 `_read_fd_capped`,不跟捷徑、非阻塞、有界讀。新函式改用 `lstat`、`S_ISREG` 加無界的 `read_bytes()`,等於第二種寫法。
   - 它比同類鄰居 `_residual_index_read_at(None)` 嚴(鄰居只有 `lexists` 加 `read_bytes`),所以不算退步,但屬於重寫既有小工具,見 a1。
2. **樣式比對與檢查:共用,沒有第二套比法。**
   - `_config_glob_error` 與新抽出的 `_glob_too_wide` 兩邊共用。我比對過 `_glob_too_wide` 的條件,跟原本 `_arch_targets_config` 那行逐字等價。
   - 比對走 `_glob_first_match(nfc(f), paths)`,跟 `_arch_target_changed_files` 一族同一支。
   - `_risk_path_glob_error` 另外多收窄(方括號、大括號、`!`、`.` 與 `..` 段、`**` 位置)。這是在既有比法上加前置限制,沒有另寫比法,理由句也說明了。
3. **列改動檔名:新程式沒有自己再寫一份。**
   - 新增的 `_diff_changed_names` 是從 `_residual_tier_hits` 抽出來的,兩邊共用。
   - 順便加了 `--ignore-submodules=none`,是行為上的小改。對殘留分級只會多列子模組,方向偏嚴,理由寫在 docstring。
   - 專案裡其他自己列檔名的地方(只回報,不是這份 diff 的錯):
     - `scripts/lumos:19103`、`scripts/lumos:27234`:`subprocess` 加 `--name-only`,沒帶 `-z`。
     - `scripts/lumos:80248`:`_lens_git` 加 `-z`。
     - `scripts/lumos:59003`、`scripts/lumos:61283`:`_nodehome_git`。
     - 這些各有用途與逾時,不必這次一起改。
4. **git 呼叫包裝:都用既有的。**
   - 列樹用 `_ls_tree_items(timeout=20)`,查大小用 `_lens_git`(預設 20 秒),分岔點走 `_trusted_decl_ref` 與 `_lens_trusted_ref`,淺層判斷走 `_git_is_shallow(timeout=20)`。
   - 逾時給法跟 `_residual_blob_at(timeout=20)` 一致。`_diff_changed_names` 的 60 秒沿用原內嵌的值。
   - `_git_path_precheck` 沒有重寫既有查詢。專案裡沒有現成「某版某路徑的種類加大小」的函式,它是在 `_ls_tree_items` 上加一層。
5. **失敗分類與輸出:狀態值共用,原因碼另立一份。**
   - `state` 用 ok、missing、unreadable、git-failed,跟 `_arch_legacy_at` 同一份。
   - `why` 沿用 `_lens_trusted_ref` 的原因碼,再多 `shallow`、`too-many`、`error`。這是新增的欄位語意。
   - `_RISK_PATHS_FALLBACK_TEXT` 是第三份說明文字表,前面已有 `_TRUSTED_REF_WHY` 和 `_TRUSTED_REF_WHY_ROLE`、各專案各一份的慣例。另立有理由:新函式要自己依原因碼分支,不拿說明文字反查,所以 `_trusted_decl_ref` 多加了 `with_why`。既有兩格呼叫端不受影響。
   - 跳脫統一走 `_kill_esc(hidden=True, wide=True)`,跟 `scripts/lumos:16415` 與 `scripts/lumos:24424` 一致。
   - `_risk_paths_safe` 的「例外不穿出去」專案裡沒有同位置的既有寫法可比。但它有理由:呼叫端對分級失敗一律放行,穿出去等於漏審。寬接且有 stderr 提示,可接受。
6. **接線:一致。**
   - `_pitfall_tier` 加選填 `risk=None`,不帶時行為不變,跟殘留分級當初的接法同一形狀。
   - `_pitfall_diff_collect` 兩個回傳點共用同一個 `_rp`,`_pitfall_tier` 沒有其他非測試呼叫端。
   - 推送前掛鉤只換一句固定句。
   - CI 新增那行 `git show-ref -q --verify refs/heads/main || git branch --track main origin/main || true`,跟同檔 `scripts/lumos` 以外的 `.github/workflows/ci.yml:41` 與 `.github/workflows/ci.yml:449` 逐字相同。它沒有重做 `git fetch`,但同 job 已有 `fetch-depth: 0`,跟 drift check 那步的註解說法一致。

## a1 工作目錄讀宣告檔另寫了一套讀檔,沒用既有的有界安全讀
severity: minor
blocking: 否 只在範圍終點是工作目錄或可信版本算不出時才走這條路,而且外層 `_risk_paths_safe` 會把例外升成 high,不會放行。
引句:「        return _j.loads(p.read_bytes().decode("utf-8").lstrip("\ufeff")), "ok", ""」
- 既有做法在哪:`/Users/enzo/harness/lumos-risk-paths/scripts/lumos:2017`(`_regular_own_fd`,不跟捷徑、非阻塞、開檔後判一般檔)與 `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:2047`(`_read_fd_capped`,有界讀)。另有 `_json_at_ref` 在 `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:87276`,它的 `except (ValueError, RecursionError)` 把超深巢狀 JSON 當壞檔。
- 這份 diff 哪裡不一樣:
  - 自己 `lstat` 判種類,再 `read_bytes()`。`lstat` 與讀取之間沒有原子性,讀取也沒有位元組上限。
  - `except (OSError, ValueError)` 沒收 `RecursionError`。我用 `python3.14 -I` 實測,256KiB 以內的 `[[[...` 會丟 `RecursionError`,它不是 `OSError` 或 `ValueError`。
  - 這個例外會穿過到 `_risk_paths_safe`,結果是 `why="error"`,而不是跟版本讀同一條路的 `unreadable`。分級仍是 high,只是理由句與 JSON 的 `why` 欄跟讀版本的那條路不一致。
- 建議:改用 `_regular_own_fd(..., require_owner=False)` 加 `_read_fd_capped`,例外清單補上 `RecursionError`。另外補一個「工作目錄放超深巢狀宣告檔」的測試,斷言 `state=unreadable`。

## 已查過、無發現
- `_glob_too_wide` 抽出前後,`_arch_targets_config` 的判斷條件逐字等價,沒有改變目標架構宣告的行為。
- `_trusted_decl_ref` 預設不帶 `with_why` 時仍回兩格。既有呼叫端 `scripts/lumos:49656`、`80241`、`82356`、`88539`、`90110`、`96497`、`96627` 都不受影響。
- 主線與分岔點判斷走既有的 `_lens_trusted_ref`,沒有另寫第二套 `merge-base`。
- `_risk_paths_touches_other` 重用 `_BOOKKEEPING_FILES` 與 `_BOOKKEEPING_DIRS`,沒有另立簿記檔清單。
- `_pitfall_tier` 的 `risk` 為選填、沒傳時輸出不變。已確認沒有第三個非測試呼叫端漏接,`scripts/lumos:82372` 與 `82441` 兩處都接了。
- 圖譜固定席節點:這次沒附,不適用。
