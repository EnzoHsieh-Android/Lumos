severity: major

## 六問

1. **讀宣告檔。** 讀版本那支(`_risk_paths_ref_json`)是既有做法加一層預檢:它先預檢種類和大小,再走 `_lumos_config_at_ref(strict=True, rel=...)`,後者本來就是給 `.lumos/*.json` 共用的。
   - 工作目錄那支(`_risk_paths_worktree_json`)沒有重寫安全讀檔。它用的是 `_regular_own_fd`(`/Users/enzo/harness/lumos-risk-paths/scripts/lumos:2019`)加 `_read_fd_capped`(2044),跟 `_retro_read_bytes`(29629)是同一種寫法。BOM、嚴格 UTF-8、`RecursionError` 跟 `_json_at_ref` 對齊。
   - 缺口是「資料夾那一層」,見 a1。

2. **樣式比對與檢查。** 共用,沒有第二套比法。
   - `_glob_too_wide` 是從 `_arch_targets_config` 抽出來的,兩邊都呼叫。
   - 路徑樣式的基本檢查用既有的 `_config_glob_error` 和 `_path_special_chars`。
   - 比對走 `_glob_first_match`(79241),跟目標架構同一支。
   - `_risk_path_glob_error` 另加的限制(方括號、大括號、`**` 的位置)是收窄,不是另一種比法。

3. **列改動檔名。** `_diff_changed_names` 是從殘留分級原樣抽出來的,新程式沒有再寫一份。
   - 沒改到的舊重複還在:`_test_suite_for_range`(約 82246)有同一段 `subprocess.run(... --name-only -z --no-renames ...)`。另外 21112、29253、65995 等處也各自列檔名。
   - 這些只回報,見 a2。

4. **git 呼叫包裝。**
   - 全部走既有的 `_lens_git`、`_ls_tree_items`、`_lens_full_sha`、`_push_rev`、`_push_mainlines`、`_git_is_shallow`。逾時沿用 `_lens_git` 預設的 20 秒;`_git_is_shallow` 照既有呼叫端給 `timeout=20`。
   - 唯一自己寫 `subprocess.run` 的是 `_diff_changed_names`,它的逾時 60 秒是原樣搬來的。
   - `_git_path_precheck` 沒有重寫既有查詢。它用 `_ls_tree_items` 看模式、`cat-file -s` 取大小,這兩樣既有的 `_residual_blob_at` 和 `_json_at_ref` 都沒有。

5. **失敗分類與輸出。**
   - `state` 的四個值跟 `_arch_legacy_at` / `_lumos_config_at_ref` 同一份。
   - 原因碼沿用 `_lens_trusted_ref` 的四個。新加的 `shallow`、`too-many`、`error`、`decl-git-failed`、`too-many-mainlines` 是這個功能特有的,沒有跟既有表重複。
   - 跳脫用的就是 `_kill_esc(hidden=True, wide=True)`,跟 16415、24424 同寫法。
   - `_risk_paths_safe` 是專案裡第一個「例外不穿出去」的包裝,沒有近親。既有的 `_residual_tier_hits` 沒包,例外會直接穿出去,掛鉤再用 `|| true` 放行。包了而且寫明理由,不算第二種做法。

6. **接線。**
   - `_pitfall_tier` 加選填 `risk=None`,放在殘留理由後面,跟殘留當初接進來的寫法一致。
   - `_pitfall_diff_collect` 在兩個回傳點共用同一份 `_rp`,都放了 `risk_paths`。
   - CI 新加的那一行 `git show-ref -q --verify refs/heads/main || git branch --track main origin/main || true` 跟 `ci.yml` 第 41、449 行逐字相同。
   - 掛鉤只換一句固定文字,沒有新寫法。

## a1 沒有共同祖先的孤兒分支,第二次以後的推送不會升級
severity: major
blocking: 是 修補要補的洞(遠端有主線、被推的是拿掉清單的孤兒分支)只補了首推,第二次以後的推送照樣被判成沒宣告而漏升,而且測試沒抓到。
引句:「return _risk_paths_fallback(repo_root, res, head, names, why)」
- 我在臨時目錄實測了這個漏洞。
  - 設定:主線有清單 `src/Pay/**`;孤兒分支 o1 沒有清單,也沒碰 Pay。
  - 推送:o2 改 `src/Pay/a.cs`,範圍是 `o1..o2`。
  - 結果:`_risk_paths_safe` 回 `state=missing, why=no-common-ancestor, hits=[]`,理由是空的,所以不升級。
- 原因:`no-common-ancestor`、`shallow`、`git-failed` 這三條都走 `_risk_paths_fallback`,只看範圍終點那一版,不補讀主線頂端。
  - 首推的範圍起點是空樹,走 `_risk_paths_mainline_tips` 補讀,所以被攔住。
  - 孤兒分支第二次推送時,`_push_range_start` 取遠端舊值當起點,跟主線沒有共同祖先,就掉進這條退路。
  - `no-mainline`(本機沒有 main/master,只有遠端追蹤分支)也一樣:`_risk_paths_extra_refs` 一開頭 `if why: return [], None`,主線頂端不補讀。這一段我只讀程式,沒實測。
- 「已知缺口」寫的是「頂端超過上限或補讀時 git 讀不出」,沒有包含這幾條,所以不算已申報。
- 這不是修補造成的,是修補沒補到。
- 建議:這幾條退路在判 `_up` 之前,也補讀 `_risk_paths_mainline_tips` 的清單。至少 `no-common-ancestor` 和 `shallow` 要補,因為這時候主線頂端才是可信來源。`_rkp_orphan` 那組測試(`t_risk_paths_no_trusted_ref` 的 S9②、S9③)再加一個「主線有清單、孤兒分支第二次推送」的案例。

## a2 同一次分級把改動檔名列了兩次
severity: minor
blocking: 否 只多一次 git 呼叫,結果不錯。
引句:「names = _diff_changed_names(repo_root, diff_range)」
- `_pitfall_diff_collect` 一次呼叫會先經 `_residual_tier_hits`、再經 `_risk_paths_result` 各列一次檔名。各自逾時 60 秒,大型 diff 會雙倍。
- 另外 `_test_suite_for_range`(約 82246)還留著一份相同的內聯 `git diff --name-only -z --no-renames`,沒有 `--ignore-submodules=none`。這份是舊的、不是這份 diff 的錯,只回報。
- 建議:在 `_pitfall_diff_collect` 算一次,把 `names` 傳進兩邊。

## a3 工作目錄那支沒擋 `.lumos` 資料夾本身是符號連結
severity: minor
blocking: 否 只影響範圍終點是工作目錄(單一版本範圍)的路徑,而且主線頂端的清單會一起併進來。
引句:「fd = _regular_own_fd(p, os.O_RDONLY, require_owner=False)」
- `_regular_own_fd` 只擋最後一層是符號連結。
  - 我把 `.lumos` 換成指到專案外的資料夾,範圍 `4b825dc…`(空樹、終點是工作目錄)讀到外面的清單,`state=ok, ref=worktree`。
  - 讀版本那條走 git,同樣的路徑在 git 裡是缺檔。
- 既有的 `_repo_path_unsafe`(`lumos:71200`,逐層擋符號連結、解析後要在 repo 內)就是做這件事的,29651 的 `_retro_read_bytes` 呼叫端先過它再開檔。
- 建議:開檔前先用 `_repo_path_unsafe(root, _RISK_PATHS_REL)`,不是 None 就算讀不懂。

## 已查過、無發現
- **聯集沒有漏掉主要那一版。** `_risk_paths_merge_extra` 的 `merged` 以主要那一版開頭,補讀只會多加。
- **補讀不是整支檔都升。** 我跑了落後的本機 main 搭配範圍起點(實測 `c1..c2`)。補讀的範圍起點那一版會被併進來,命中只算 `src/Pay/**`,沒有整批誤升。
- **空樹起點加孤兒分支首推有補到。** 實測主線頂端併進來,命中並升級。
- **主線頂端的遠端萬用字元不跨斜線。** `for-each-ref "refs/remotes/*/main"` 在 git 2.54 實測不會匹配 `origin/feature/main`,註解成立。
- **新加的 git 呼叫都有逾時與失敗處理。** 失敗一律回 None / `"decl-git-failed"`,走退路,沒有被當成「那版沒有」。
- **欄位與接線。** 對外 JSON 欄位沒變,底線開頭的鍵不外流。
- **圖譜固定席節點。** 這次沒有附,沒有可逐條對照的節點。

臨時目錄 `/tmp/lumos-seat-work/code-人工指定高風險路徑/r2-架構對齊` 已刪除。
