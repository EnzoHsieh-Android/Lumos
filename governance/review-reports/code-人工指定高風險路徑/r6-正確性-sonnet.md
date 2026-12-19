severity: clean

沒有找到重大或次要問題。我照鏡頭走完修補那一段,也實際造了 git 狀態跑過。

## 已查過、無發現

- **鏡頭 1,補讀候選的篩選與上限。**
  - 我造了一個主線叫 `trunk`、本機沒有 main 的專案。遠端追蹤分支各帶不同清單,改付款那支檔,結果如下:

    | 遠端分支數 | 結果 |
    |---|---|
    | 3 條 | standard |
    | 8 條 | standard |
    | 9 條 | high,理由是「內容不同的清單超過 8 份」 |

  - 範圍寫成 `trunk...feat`、`feat..trunk`、`feat~1`、空樹起點時,9 條都是 high,沒有例外穿出去。
  - 超過上限優先順序:`_risk_paths_extra_refs` 讓 too-many-mainlines 蓋過別類的 git 失敗。`_risk_paths_partial` 遇到它一律回 True,所以不會走到 `_risk_paths_fallback`,`_RISK_PATHS_FALLBACK_TEXT` 也不會拿到這個鍵而 KeyError。
  - 只改簿記檔時不升。我把 partial 裡 `_risk_paths_touches_other` 的判斷拿掉,`t_risk_paths_union_mainline_tips` 的 S53「超過上限但只改卷證」翻紅,所以這個判斷有測試守著。
  - `_risk_paths_listed` 對符號連結(物件編號有、之後讀成讀不懂,仍升)、資料夾(樹物件編號,同樣升)、重複編號(只讀一次)、missing 行(被 `_LENS_SHA_RE` 擋掉)的處理都對。輸出行數固定等於輸入行數,`zip` 不會錯位。
- **鏡頭 1,git 狀態與回傳點。**
  - 子模組換指標時,`ls-tree` 與 `cat-file` 對路徑本身只列一筆,配上新加的 `p[:-3]` 會命中。
  - `_pitfall_diff_collect` 在 `_risk_paths_safe` 之前只有兩個 `return None`(git 失敗),兩個正常回傳點都接了 `risk=`。
  - `_pitfall_tier` 的呼叫端只有這一支,沒有漏接的路徑。
- **鏡頭 1,樣式正規化。**
  - 我手推了 `Payments/`(補成 `**/Payments/**`,比任何層級)、`*/`、`**/`、`a/**/`、`Pay*/`、`?/` 的走法。後五種都被「太寬」或「雙星號位置」擋下,算讀不懂,往升的方向。
  - `fnmatch` 對 `**/Payments/**` 比不到 `NotPayments/x`,也會去掉開頭 `**/` 再試,所以根層的 `Payments/x.cs` 命中。
- **鏡頭 2,既有行為。** JSON 只多了 `risk_paths` 欄。`_trusted_decl_ref` 預設仍回兩格。`_ls_tree_items` 的 `recursive` 預設是 True,既有呼叫端不變。`_residual_tier_hits` 在 `names` 為 None 時自己重列,跟以前一樣。
- **鏡頭 4,資源。** 新加的 git 呼叫都經過 `_lens_git`(預設 20 秒逾時),列檔名那支是 60 秒。補讀最多三類各 8 份,改動檔乘樣式有 200 萬的上限,宣告檔有 256 KiB 的上限。
- **鏡頭 5,輸出。** 我造了檔名含換行、`tier: high`、U+202E、`"tier": "high"` 的檔。人讀輸出與 JSON 都只出現 `\u000a`、`\u202e`。JSON 裡的引號是 `\"`,掛鉤的 `grep '"tier": *"high"'` 不會被騙。
- **鏡頭 6,計劃。** S74、S73 與「只改簿記檔不升」跟程式一致。
- **鏡頭 3,新舊互讀。** 舊版掛鉤配新版主程式只會多印舊的固定句,不影響判定。計劃 `Systems/pitfalls-code-loop` 已寫這點。
- **CI 補本機 main 那一行。** checkout 是 `fetch-depth: 0`,取不到 `origin/main` 時 `|| true` 放過,不會讓步驟失敗。已有本機 main 時跳過。
- **跑過的測試。** `-k t_risk_paths_over_cap`、`-k t_risk_paths_extra_category`、`-k t_risk_paths_remote_tips_unnamed`、`-k t_risk_paths_dir_pattern`、`-k t_risk_paths_hit_check_budget` 都綠。
- **圖譜固定席節點。** 這次沒附(鏡頭計算超時),不適用。

## 備註(不列為發現)

候選裡宣告檔是子模組時,指到的提交物件不在上層庫,`cat-file --batch-check` 回 missing,該候選被當成沒有清單,不再像舊版被讀成「讀不懂」而升。只有補讀候選(主線頂端、遠端已有的提交、遠端分支頂端)會碰到這個差別。主要那一版走 `_git_path_precheck`,子模組仍是「讀不懂」而升,所以只會少升在極少見的狀態,不會漏掉該升的清單。

我的暫存目錄已刪(`/tmp/lumos-seat-work/code-人工指定高風險路徑/r6-正確性`),測試留下的兩個 `gctl-run-*` 現場也已刪。
