severity: clean

## 六問
1. **讀宣告檔:同一種做法。** `_risk_paths_ref_json` 先用 `_git_path_precheck` 看種類與大小,再交給既有的 `_lumos_config_at_ref(strict=True, rel=…)`。後者在 `scripts/lumos:79866`,`_arch_targets_at` 也走它,所以嚴格 UTF-8、BOM 與「檔在但讀不懂」的分辨都沿用。`_risk_paths_worktree_json` 讀工作目錄,用的是既有的 `_repo_path_unsafe`(`:71202`)、`_regular_own_fd`(`:2019`)和 `_read_fd_capped`(`:2044`)。大小上限、符號連結、BOM、編碼錯誤、`RecursionError` 都有處理,沒有另寫一套安全讀檔。
2. **樣式比對:共用同一套。** 通用的路徑檢查用既有的 `_config_glob_error`(review_roles 與 arch_targets 同一支)。「太寬」判斷從 `_arch_targets_config` 抽成 `_glob_too_wide`,兩邊共用。比對走既有的 `_glob_first_match`(`:79243`)。`_risk_path_norm` 與 `_risk_path_expand` 只是在樣式進去之前多補一條 `<樣式>/**`,沒有第二套比法。我實跑這幾種:
   - `src/Pay?ents`、`src/*/Payments`、`**/app/Secrets`,都比得到底下的檔;
   - `src/Payments` 沒有誤中 `PaymentsX/`,也沒有誤中 `Payments.cs`。
3. **列改動檔名:新程式沒有自己再寫一份。** `_diff_changed_names` 是把原本內聯在 `_residual_tier_hits` 的那段原樣搬出來,另加了 `--ignore-submodules=none`。倉庫別處還有不少自己列 `--name-only` 的地方(`:19103`、`:27234`、`:49982`、`:59005` 等),這份 diff 沒碰,只回報、不算它的錯。`_pitfall_diff_collect` 只列一次,把結果傳給兩邊。
4. **git 呼叫:都走既有包裝。** 一般查詢走 `_lens_git`(預設 20 秒逾時,與既有呼叫端一致),`cat-file --batch-check` 用它既有的 `data=` 參數。列樹走 `_ls_tree_items`,新加的是 `recursive=False` 這個選項。分岔點走 `_trusted_decl_ref`,淺層檢查走 `_git_is_shallow`。`_git_path_precheck` 是新的查詢,沒有重寫既有的「某版某路徑是什麼」。它補的是種類與大小的預檢,理由寫得成立:`_lumos_config_at_ref` 會把符號連結、資料夾當成沒有這個檔。
5. **失敗分類與輸出:同一份。** `state` 四值沿用 `_arch_legacy_at` 那組 ok / missing / unreadable / git-failed。`why` 是 `_lens_trusted_ref` 的原因碼加 `shallow`、`too-many`、`error`。外來文字都經 `_kill_esc(hidden=True, wide=True)`(`_risk_paths_show`)。`_risk_paths_safe` 的寬接寫法是刻意的,理由寫在 docstring:例外穿出去會讓宣告了清單的專案反而沒審。有清單就升級,沒有就印一行提醒。
6. **接線:一致。** `_pitfall_tier` 加選填的 `risk=None, names=None`,不帶時行為不變。`_pitfall_diff_collect` 的兩個回傳點都放 `risk_paths` 欄,同一份 `_rp` 算一次共用,與殘留分級接進來的寫法一致。推送前掛鉤只換一句固定句。CI 的 `git show-ref -q --verify … || git branch --track main origin/main || true` 與相鄰步驟的 `||` 容錯風格一致。

## 已查過、無發現
- **`_risk_paths_remote_tips`**
  - `cat-file --batch-check=%(objectname)` 對缺檔輸出的是 `<輸入> missing`,不會被 `^[0-9a-f]{40}$|^[0-9a-f]{64}$` 誤認成物件編號,所以沒有清單的頂端不會被誤列。
  - 輸入與輸出逐行對應,`zip` 不會錯位,物件編號去重成立。
  - 失敗與逾時回 `decl-git-failed`,超過 8 份回 `too-many-mainlines`,都走 `_lens_git` 的逾時。
  - 本機沒有任何遠端追蹤分支時回空,不報錯。
- **`_risk_paths_extra_refs` 逐類失敗**
  - 四類各自略過,第一個失敗原因照回,已列到的不丟。
  - 去重用完整提交編號;主要那一版是 `None` 時 `seen` 含 `None`,不影響其他編號。
- **`_risk_paths_partial` 與 `_risk_paths_unreadable_up`**
  - 抽出前後等價:算不出分岔點或空樹起點時,只拿補讀那幾版比,主要那一版是被審分支自己的,不當可信。
  - 有升就停,沒升才走 `_risk_paths_fallback`。
  - 已因保守判斷標了 `_up` 的情況也回 True,理由成立:退路讀的是同一版,結果一樣。
  - 沒看到不該升時升、或該走退路時提早停的路徑。
- **新測試:** `-k t_risk_paths_remote_tips` 8 支綠,`-k t_risk_paths_extra_category` 5 支綠。作者說對 20 處與 7 處判斷改壞的變異我沒重跑。
- **圖譜固定席節點:** 這次沒有附,沒有可逐條回答的項目。
- **作者已寫明的缺口**(沒有遠端追蹤分支、遠端頂端都沒清單、別人分支把清單寫寬就多升)與這次的檢查結果不衝突,沒有重報。
- 我沒有改動 `/Users/enzo/harness/lumos-risk-paths` 裡任何既有檔案。我自己沒建臨時目錄,不用刪。
