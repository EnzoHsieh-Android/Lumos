severity: minor

## 六問

1. **讀宣告檔:是同一種做法。** `_risk_paths_ref_json` 先預檢,再走既有的 `_lumos_config_at_ref(strict=True, rel=...)`。這一支底下是 `_json_at_ref`(`/Users/enzo/harness/lumos-risk-paths/scripts/lumos:87386`),已含 BOM、嚴格 UTF-8、RecursionError。`_risk_paths_worktree_json` 用既有的 `_regular_own_fd`(`:2019`)、`_read_fd_capped`(`:2044`)、`_repo_path_unsafe`(`:71202`),沒重寫安全讀檔。它自己的解碼那一行(`decode("utf-8").lstrip("\ufeff")`)跟 `_json_at_ref` 內部寫法一樣,是對照既有行為寫的,不算第二種做法。
2. **樣式比對與檢查:共用。** `_glob_too_wide` 是從 `_arch_targets_config` 那行判斷抽出來,目標架構宣告改成呼叫它。`_risk_path_glob_error` 先呼叫既有的 `_config_glob_error`,比對走既有的 `_glob_first_match`(`:79243`)。敏感路徑只多了自己的合法性規則(方括號、`**` 位置),沒有第二套比法。
3. **列改動檔名:新程式沒有自己另寫第三份。** `_diff_changed_names` 是從殘留分級抽出來共用,`_pitfall_diff_collect` 列一次再傳給兩邊。專案裡還有別處自己列 `--name-only`(例如 `:80250` 的 `_lens_git` 版、`:79374` 附近),這份 diff 沒碰,只回報、不算它的錯。
4. **git 呼叫包裝:一致。** 預檢走 `_ls_tree_items(timeout=20, recursive=False)`,查大小走 `_lens_git`(預設 20 秒),淺層判斷走 `_git_is_shallow(timeout=20)` 並接 `TimeoutExpired`。`_git_path_precheck` 沒重寫「某版某路徑是什麼」的查詢,是在既有的 ls-tree 解析上加一個選填參數。`_diff_changed_names` 的 60 秒逾時是從殘留分級原樣搬來的。
5. **失敗分類與輸出:同一份。** `state` 用 `_arch_legacy_at` 那四個值(ok、missing、unreadable、git-failed),`why` 是 `_lens_trusted_ref` 的原因碼再加 shallow、too-many、error。跳脫用 `_kill_esc(hidden=True, wide=True)`,跟鄰居慣例(例如 `:16415`)一致。`_risk_paths_safe` 的寬接例外,在專案裡有同類寫法可比(`except Exception as e` 有 153 處)。它偏向放行,方向跟殘留分級一致,取捨理由也寫在 docstring。
6. **接線:一致。** `_pitfall_tier` 加選填參數 `risk` 與 `names`,不帶時行為不變。`_pitfall_diff_collect` 的兩個回傳點共用同一份 `_rp`。推送前掛鉤只換一句固定句。CI 那行 `git show-ref -q --verify refs/heads/main || git branch --track main origin/main || true` 跟同檔 449 行的既有寫法一模一樣。

## a1 本機 main、master 主線頂端自己另列一份
severity: minor
blocking: 否 重複的是兩行小查詢,不會讓判定出錯,只多一份要同步維護的候選清單。
引句:「    候選:main 與 master 的上游(_push_mainlines 不給遠端名時列的那兩個)、本機 main、master(_push_rev 解),」
- 既有做法:`_local_mainline_extras`(`/Users/enzo/harness/lumos-risk-paths/scripts/lumos`,`def` 在 `_codeloop_local_push_old` 上方)就是「本機 main/master 當主線候選」的共用那一支。它用 `_lens_full_sha(repo_root, "refs/heads/<名>")` 解,`_lens_default_base(include_local=True)` 與本機預設範圍都在用它。
- 這份 diff 的 `_risk_paths_mainline_tips` 另寫迴圈,對裸名 `main`、`master` 呼叫 `_push_rev`。
  - 裸名在 git 的解析順序裡,同名標籤會蓋過本機分支(`refs/tags/main` 先於 `refs/heads/main`)。
  - 專案若有叫 main 的標籤,本機 main 的頂端就補讀不到。這會讓本機落後的主線少併一版清單,本輪要補的正是這一類洞。
- 作者的理由只解釋了為什麼不用 `_mainline_ref` 與 `_push_mainlines` 的遠端半邊,沒解釋本機這兩行。
- 建議:本機那兩個候選改用 `_local_mainline_extras`,或把解析寫成 `refs/heads/main`、`refs/heads/master`。若要保留「失敗不當成沒有」的語意,只在這一支加失敗訊號就好,不用另寫清單。

## 已查過、無發現

- **補讀合併:**
  - `_risk_paths_extra_refs` 與 `_risk_paths_merge_extra` 涵蓋範圍是空樹、沒有主線、沒有共同祖先、淺層、有分岔點這幾種。沒有主線但有 `origin/HEAD` 指到 develop 的情況也被遠端頂端併進來。
  - 主要那一版是工作目錄(終點為空)時,去重的比對用 None,只會多讀、不會漏讀。
  - 主要那一版是 ok、補讀那一版讀不懂時,狀態改記 unreadable,但已讀到的樣式仍會逐條比,沒有被丟掉。
- **誤升:** 聯集只多帶樣式,命中仍要改動檔符合樣式才升;簿記檔專用的 `_risk_paths_touches_other` 保留。補讀頂端超過 8 個時走 fallback、看終點那一版,是計劃已寫明的缺口。
- **for-each-ref 樣式:** 我在臨時 repo 實測,`refs/remotes/*/main` 不會匹配 `refs/remotes/origin/feature/main`,星號確實不跨斜線,與註解說法相符。
- **逾時與失敗:** 新 git 呼叫都有逾時,失敗都有去處。補讀時 git 讀不出走 `_risk_paths_fallback`,補讀頂端查詢失敗走 `decl-git-failed`。
- **測試:** 我跑了 `python3.14 scripts/test_lumos.py -k risk_paths`,412 通過、0 失敗。我沒有自己重做逐處改壞。
- **CI 與掛鉤:** CI 補本機 main 的寫法跟同檔既有那幾處一致,`|| true` 讓補不到時不炸。掛鉤的固定句沒有引入新判斷。
- **圖譜固定席節點:** 這次沒附(鏡頭計算超時),所以沒有逐條回答。
