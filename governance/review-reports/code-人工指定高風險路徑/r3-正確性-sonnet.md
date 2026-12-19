severity: minor

## c1 單寫目錄名(沒有結尾斜線也沒有萬用字元)的樣式被收下,但整個資料夾都不受保護
severity: minor
blocking: 否 這是樣式語意的陷阱,設定錯了是靜默漏保護,不是程式判斷錯。計劃寫明只收比法講得清楚的寫法,字面比對符合這個說法。
引句:「結尾是斜線的資料夾寫法(src/Payments/)補成 src/Payments/**。」
- 輸入:宣告 `{"paths":["src/Payments"]}`。`_risk_path_glob_error` 回 None,代表收下。
- 實際:`_glob_first_match("src/Payments/a.cs", ["src/Payments"])` 回 None,所以改動 `src/Payments/a.cs` 不會升 high。只有加了結尾斜線或 `/**` 才有效。
- 這不是修補造成的。建議把「沒有萬用字元、也不是檔案」的單段樣式拒成讀不懂,或在宣告檔的說明裡寫明。
- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:79243`(`_glob_first_match`)、`/Users/enzo/harness/lumos-risk-paths/scripts/lumos` 的 `_risk_path_norm` 與 `_risk_path_glob_error`

## 已查過、無發現
這次沒有找到重大問題。

**併進主線頂端這一步(`_risk_paths_extra_refs`、`_risk_paths_merge_extra`)**
- 在臨時專案實測:孤兒分支第二次推付款檔,why 是 `no-common-ancestor`,升 high,理由寫「另併了主線頂端的清單」。
- 本機沒有 main、只有 `refs/remotes/origin/main` 時,why 是 `no-mainline`,照樣併進頂端清單,升 high。
- 單一提交、`..`、`...`、反向、終點是工作目錄、分離頭這幾種範圍寫法都照預期升 high。`feat...main` 沒有差異,所以是 light。
- 一律併只會多升,不會少升。
- 已知缺口:主線頂端超過 8 個、補讀時 git 讀不出,都改看範圍終點那一版。計劃已寫,所以我沒重報。

**既有行為不變**
- 沒有宣告檔的專案,舊版(61f5fe0)與新版的文字輸出、標準錯誤、離開碼逐字相同。JSON 除了新增 `risk_paths` 欄,其餘相同。
- `_trusted_decl_ref` 預設仍回兩格。
- `_ls_tree_items` 預設仍遞迴。
- `_arch_targets_config` 改叫 `_glob_too_wide` 後判斷等價。
- `_pitfall_tier` 沒帶 `risk` 時不變。

**輸出**
- 檔名含 U+202E、U+2028、換行,以及 `"tier": "high"`、`"suite": "docs"` 字樣時,JSON 與理由句都被跳脫成 `\uXXXX`。JSON 整份只有一行。
- 掛鉤的 `grep '"tier": *"high"'` 不會被檔名騙到,因為 JSON 裡的引號都帶反斜線。
- `hits` 上限 50 筆。

**例外與資源**
- 兩個回傳點都接了 `_rp`。
- 例外由 `_risk_paths_safe` 收,工作目錄有宣告檔時當成改到。
- 新加的 git 呼叫都有逾時:ls-tree 20 秒、`_lens_git` 預設 20 秒、`diff --name-only` 60 秒。
- 宣告檔有 256 KiB 上限。改動檔數乘樣式數有 2,000,000 上限。

**CI 與掛鉤**
- CI 的 checkout 是 `fetch-depth: 0`,補本機 main 那句成立,失敗也有 `|| true`。
- 掛鉤只換一句固定句,新舊版搭配沒有相容問題。

**測試守不守得住**
- 我把 `refs/remotes/*/master` 拿掉,測試紅了:`t_risk_paths_union_mainline_tips` 兩條斷言失敗,另 410 條通過。
- 我另外排了 M3(本機 master 候選)、M7(`_bad_src` 條件)、M8(補讀版本的狀態升級)三個改壞,但機器忙,每輪要 6 分鐘以上,沒有跑完就停了,所以這三處我沒驗證。

**計劃的決定**
- 主線不叫 main 或 master、遠端的 HEAD 也沒設的專案,沒有主線頂端可併,這點計劃第 246 行已寫明。
- 「可信版本沒有清單檔而列檔名失敗時不升」「改動檔太多時只改帳本不升」兩條決定,與程式行為一致。

**圖譜固定席節點**
- 這次沒附固定席節點(鏡頭計算超時),所以沒有逐條判斷可答。

臨時目錄已用 `rm -rf /tmp/lumos-seat-work/code-人工指定高風險路徑/r3-正確性` 刪除。
