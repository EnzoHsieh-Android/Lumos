severity: major

## 六問
1. **讀宣告檔:同一種做法。** 讀版本的 `_risk_paths_ref_json` 先過 `_git_path_precheck`,再走既有的 `_lumos_config_at_ref(strict=True, rel=…)`。這跟 `_arch_legacy_at` 一路同源。工作目錄那支 `_risk_paths_worktree_json` 沒有重寫安全讀檔,開檔與讀內容都用既有的 `_regular_own_fd`、`_read_fd_capped`、`_repo_path_unsafe`。大小上限、符號連結、BOM、嚴格 UTF-8、RecursionError 都有處理,跟 `_json_at_ref` 一致。
2. **樣式比對:共用,沒有第二套比法。** 路徑樣式的基本檢查直接用 `_config_glob_error`(`review_roles`、`arch_targets` 同一支)。比對用的是 `_glob_first_match`(再往下是 `_cochange_excluded`)。`_risk_path_glob_error` 只是在前面多加收窄規則。`_glob_too_wide` 是為這份宣告新寫的寬度檢查,不是另一套比法。唯一的問題是 `_risk_path_expand` 的條件,見 a1。
3. **列改動檔名:新程式沒有自己又寫一份。** `_diff_changed_names` 是從殘留分級抽出來的,殘留分級與敏感路徑共用它。專案裡其他自己列檔名的地方原本就在,例如 `lumos:82312` 的 `diff --name-only` 與 `lumos:19103`、`27234`、`83342`。它們各有不同旗標需求,這份 diff 沒碰,不算它的錯。
4. **git 呼叫包裝:既有那幾支。** 新程式用 `_lens_git`、`_lens_full_sha`、`_push_rev`、`_push_mainlines`、`_git_is_shallow`,逾時沿用預設 20 秒,`_risk_paths_is_shallow` 接 `TimeoutExpired`。`_git_path_precheck` 沒有重寫既有的「某版某路徑是什麼」查詢,列樹走 `_ls_tree_items`,只新增 `recursive=False` 參數。`_diff_changed_names` 用 `subprocess.run(timeout=60)`,是從殘留分級原樣抽出來的。新增的幾次 git 呼叫沒有總期限(`_lens_git_dl` 那種 deadline),最壞約 17 版乘三次呼叫乘 20 秒,這是小問題,不列。
5. **失敗分類與輸出:同一份。** 狀態沿用 `ok`/`missing`/`unreadable`/`git-failed` 四種。`why` 的原因碼接 `_lens_trusted_ref` 的碼,另加 `shallow`、`too-many`、`error`,這是這份宣告自己的情況。跳脫用的是 `_kill_esc(hidden=True, wide=True)`(`_risk_paths_show`)。`_risk_paths_safe` 的寬接寫法跟檔裡殘留分級外層同型,理由句寫明了。
6. **接線:沒看出不一致。** `_pitfall_tier` 加選填參數、`_pitfall_diff_collect` 兩個回傳點放欄位,跟殘留分級一致。我只讀了 patch 裡推送前掛鉤與 CI 的改法,跟相鄰寫法相同,沒有第二種寫法。

## a1 只有問號的資料夾樣式不會多比底下的檔(這是修補造成的)
severity: major
blocking: 是 該升 high 的敏感路徑改動會被判成沒命中而放行
引句:「有萬用字元的照原樣。只會多比到,不會少比到。」
- 出處:`/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81523` 的 `_risk_path_expand` 用 `any(ch in p for ch in "*?")` 判斷「有萬用字元就照原樣」。
- 星號在 `_cochange_excluded` 裡會跨斜線,所以 `src/Pay*` 本身就涵蓋底下的檔。問號不會跨斜線。
- 我實跑了 `_glob_first_match`:樣式 `src/Pay?ents` 對 `src/Payments/a.cs` 與 `src/Payments/x/y.cs` 都回 `None`,只命中 `src/Payments` 這個資料夾自己。
- `_risk_path_expand("src/Pay?ents")` 回 `['src/Pay?ents']`,沒有補 `/**`。這樣 docstring 與計劃宣稱的「只會多比到,不會少比到」不成立。
- 測試 `t_risk_paths_bare_dir_pattern`(`test_lumos.py:19042`)只放了 `src/Pay?ents/y.cs` 這種檔案寫法,沒有只帶問號的資料夾樣式。作者說的「逐處改壞」抓不到這個判斷。
- 建議:條件改成只在含 `*` 時照原樣(問號照樣補 `p + "/**"`)。再加一個案例,清單寫 `src/Pay?ents`、改 `src/Payments/a.cs`,要判命中。

## 已查過、無發現
- `_risk_paths_pushed_boundary` 的 `rev-list --boundary <tip> --not --remotes`:只取 `-` 開頭、符合 `_LENS_SHA_RE` 的行。tip 先解成完整編號再交給 git。沒有遠端追蹤分支時不跑。git 失敗回 `decl-git-failed`,超過上限回 `too-many-mainlines`。這些失敗都走保守退路(終點那版有清單就升),只會多升,不會少升。
- 補讀失敗時先比主要那一版:算不出分岔點(`lost`)與空樹起點(`no-base`)都排除在外,沒有提早停或誤升的路徑。命中或有升才停,否則走原本的退路。
- 本機主線候選改用 `refs/heads/` 全名。這解掉同名標籤蓋過分支的問題,沿用 `_push_rev`。
- 圖譜固定席節點:這次沒附(鏡頭計算超時),所以沒有節點可逐條判。
