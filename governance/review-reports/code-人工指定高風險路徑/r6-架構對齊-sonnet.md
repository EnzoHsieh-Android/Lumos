severity: minor

## 六問
1. **讀宣告檔**:同一種做法,沒有第二套。`_risk_paths_ref_json` 先用 `_git_path_precheck` 看種類與大小,再走 `_lumos_config_at_ref(strict=True, rel=...)`。這跟 `_arch_legacy_at`(`/Users/enzo/harness/lumos-risk-paths/scripts/lumos:79953`)是同一條路。工作目錄那支 `_risk_paths_worktree_json` 用的是既有的 `_regular_own_fd`(`:2019`)、`_read_fd_capped`(`:2044`)和 `_repo_path_unsafe`(`:71202`),沒有重寫安全讀檔。大小上限、符號連結、BOM 和編碼錯誤都有處理,寫法跟 `_retro_read_bytes`(`:29627`)一致。相比之下,`_residual_index_read_at` 的工作目錄分支(`:81986`)還在用 `read_bytes()`,新寫的比它嚴,不算違反。
2. **樣式比對與檢查**:是共用的。`_glob_too_wide` 是從 `_arch_targets_config` 抽出來的,兩邊共用同一支。比對一律走 `_glob_first_match`(`:79243`)。`_risk_path_norm`、`_risk_path_expand` 只是在比對前改寫樣式,沒有第二套比法。唯一的小問題見 a1。
3. **列改動檔名**:新程式沒有自己再寫一份,`_diff_changed_names` 是從殘留分級抽出來的。專案裡還有好幾處各自列檔名,例如 `:82383`、`:19103`、`:27234`、`:83405`、`:94122`、`:86124` 和 `:80250`,這份 diff 沒碰,只回報、不算它的錯。有一個行為變動:抽出來之後 `_residual_tier_hits` 也多了 `--ignore-submodules=none`。這只會多列檔、多升,不會少升。
4. **git 呼叫包裝**:新程式用的是 `_lens_git`(`:86864`)、`_nodehome_git` 搭配擴充過的 `_ls_tree_items`(`:58458`),以及既有的 `_lens_full_sha`、`_push_rev`、`_push_mainlines`、`_git_is_shallow`。`recursive=False` 是在原函式上加參數,沒有另寫一支 ls-tree 解析。逾時都用預設 20 秒,`_ls_tree_items` 這一支另外明給 `timeout=20`,`_diff_changed_names` 沿用原來的 60 秒。這跟既有呼叫端一致。`_git_path_precheck` 查的是「種類加大小」,既有的 `_residual_blob_at` 和 `_lumos_config_at_ref` 都沒有這個功能,不算重寫。`_risk_paths_mainline_tips` 不用 `_local_mainline_extras` 而改用 `_push_rev`,註解寫了理由(要分得出 git 失敗和沒有這支分支),理由成立。
5. **失敗分類與輸出**:`state` 沿用 ok/missing/unreadable/git-failed 四個值,`why` 則是 `_lens_trusted_ref` 的原因碼加上新增幾個,不是另立一份。`_RISK_PATHS_FALLBACK_TEXT` 另有一份文字表,是因為理由句形狀不同,跟 `_TRUSTED_REF_WHY` 並存可以接受。跳脫用的是 `_kill_esc(hidden=True, wide=True)`,跟 `:16415`、`:24424` 等處同一種寫法。`_risk_paths_safe` 的「寬接 Exception」符合專案慣例(`:82750`、`:87474`、`:88779` 都有)。這一支的不同在於出錯時有宣告檔就當成改到,偏嚴,有寫理由。
6. **接線**:兩個回傳點都放了 `risk_paths` 欄,`_pitfall_diff_collect` 只算一次。`_pitfall_tier` 的 `risk` 是選填,不帶時跟沒有這條逐字相同。這跟殘留分級有一點不同:殘留是在 `_pitfall_tier` 裡無條件算的,敏感路徑則要呼叫端記得傳,見 a2。CI 補本機 main 那一句跟同檔 `:41`、`:449` 的寫法逐字一致。推送前掛鉤只換了一句固定句。

## a1 結尾是 `/*` 的樣式不比資料夾路徑本身,跟 `/**` 不一致(這是修補造成的)
severity: minor
blocking: 否 要有子模組或符號連結資料夾,加上用 `/*`、`/*.cs` 這類寫法才會漏;作者已把 `/**` 和斜線結尾的情況補上。
引句:「結尾是 /** 的另比資料夾路徑本身(src/Payments/** → 再加」
- 既有做法在哪(file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81544`,`_risk_path_expand`):只有結尾是 `/**` 的樣式才多比資料夾本身。我實跑確認:`{"paths":["src/Payments/*"]}` 展開成 `['src/Payments/*','src/Payments/*/**']`,比 `src/Payments` 回 False;同樣寫成 `src/Payments/**` 則回 True。`_cochange_excluded` 的 `*` 會跨斜線,所以 `src/Payments/*` 實際管的範圍跟 `src/Payments/**` 一樣大。子模組換指標時,改動檔名只有 `src/Payments` 一筆,因此漏判。
- 建議:凡是結尾是 `/*` 的樣式也多比去掉 `/*` 的那一條;或者在 `_risk_path_glob_error` 擋掉 `/*` 結尾,逼使用者改寫成 `/**`。再補一個子模組換指標的測試案例。

## a2 `_pitfall_tier` 的 `risk=None` 預設會悄悄少掉敏感路徑這一條
severity: minor
blocking: 否 現有兩個呼叫點都有傳,只是以後新增呼叫端時容易忘記。
引句:「不帶時行為跟沒有敏感路徑這條逐字相同。」
- 既有做法在哪(file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81951`):殘留分級在 `_pitfall_tier` 裡無條件計算,呼叫端漏不掉。這份 diff 把敏感路徑改成要靠參數傳進來,是因為 `risk_paths` 欄要放進 JSON。
- 建議:這個預設值是「悄悄少一個升級來源」的方向,不是往嚴的方向。可以在 `_pitfall_tier` 內部補算(傳了就用傳的),或加一個測試,鎖定「每個呼叫 `_pitfall_tier` 的地方都有傳 risk」。

## a3 補讀候選裡的子模組宣告被靜默丟掉,跟主要那一版不一致
severity: minor
blocking: 否 只在補讀候選(主線頂端、遠端分支頂端)的宣告檔路徑變成子模組時發生;主要那一版照樣升級,而且主線一合併、分岔點更新後也會升。
引句:「沒有那支檔 git 回「<輸入> missing」,不列」
- 我實測:候選的宣告檔路徑是 gitlink(子模組,物件不在本庫)時,`git cat-file --batch-check` 回 `<oid> submodule`,不是 `missing`。`_risk_paths_listed`(`:81760` 一帶)用 `_LENS_SHA_RE.match(ln.strip())` 篩,這行匹配不上,候選就被丟掉。主要那一版走 `_git_path_precheck`,對同樣的狀態會判成 `other`,進而 unreadable 然後升級。
- 建議:篩選時分辨「missing」跟「非 40 碼的其他輸出」。其他輸出(submodule、ambiguous 等)保留候選,讓後面的讀取去判讀不懂。這是個小補丁。

## 已查過、無發現
- **新增的 git 呼叫**:逾時與失敗處理都有。`_lens_git` 回 `None` 時一律走 `decl-git-failed`。`_risk_paths_pushed_boundary` 在沒有任何遠端追蹤分支時不跑 `rev-list`。`_risk_paths_listed` 沒有候選時不呼叫 git,測試有斷言。
- **超過上限往嚴倒**:`_risk_paths_extra_refs` 讓 `too-many-mainlines` 優先於別的失敗原因。`_risk_paths_partial` 在這種情況下不走退路,只改簿記檔時不升。我追過 `lost`(算不出分岔點)與非 `lost` 兩條路,行為一致。
- **符號連結宣告檔**:`cat-file --batch-check` 對符號連結回 blob 編號,保留候選,之後讀取時判成 `other`,所以會升級。宣告檔變成資料夾時同理。
- **去重**:同一個 blob 編號只留一份。模式不同但 blob 相同,只可能多升。
- **樣式**:`Payments/` 會正規化成 `**/Payments/**` 並多比 `**/Payments`。`*/` 和 `**/` 這類被太寬或雙星號規則擋掉(fail-closed)。
- **測試**:`t_risk_paths_over_cap_fails_closed` 和 `t_risk_paths_dir_pattern_any_level_and_self` 守住了作者說的判斷。我另外對照確認:`_risk_paths_pushed_boundary` 的上限有 `:19013` 一帶的測試,`_risk_paths_extra_refs` 的優先順序有 `:19157` 一帶的測試。
- **圖譜固定席節點**:這次沒附,不用逐條回答。
