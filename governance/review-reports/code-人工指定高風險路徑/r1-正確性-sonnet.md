severity: clean

這一包我沒找到會讓該升 high 的改動被判低的路徑,也沒找到會讓分級指令失敗的例外。

## 已查過、無發現

- **範圍寫法**:在臨時 git 專案各跑一次,改到 `src/Payments/**` 的檔都判 high。範圍包含 `main..feat`、`main...feat`、反向 `feat..main`、`HEAD~1`、`HEAD~1..`、單一版本對工作目錄(未提交改動)。起點是空樹時讀終點那一版,也判 high。
- **改動種類**:刪除、改名搬出清單範圍(新舊兩邊都列)、只改檔案模式,都判 high。
- **git 狀態**:
  - 本機沒有主線(主線改名為 trunk)時讀範圍起點那一版,命中判 high。這個情境裡分支同時改清單,也判 high。
  - 淺層複製(`--depth 2`)走 `shallow`,有清單就判 high。
  - 孤兒歷史(沒有共同祖先)走終點版後備:清單非空判 high,清單被分支刪掉判「改了清單」,工作目錄清單壞掉判 high。
  - 起點不存在時,`_pitfall_diff_collect` 原本就擋下回 2,這包沒改這條路。
- **宣告檔形狀**:
  - 不是 UTF-8、超過 256 KiB、100000 層巢狀、含 `\u0000`、符號連結、資料夾,都判 high 且理由為「讀不懂」。
  - 開頭 BOM 讀得到,照常命中。
  - 空清單判 standard,符合預期值表。
- **例外**:`_risk_paths_safe` 包住整個 `_risk_paths_result`,`_risk_paths_reasons` 的查表鍵也都存在。兩個回傳點(無設定檔與有設定檔)都傳了同一份 `_rp`,也都輸出 `risk_paths`。
- **既有行為不變**:拿改動前(7b0bb02)與改動後兩版,對沒有宣告檔的專案各跑 `main..feat`、`HEAD~1`、`main...feat`。文字輸出、JSON(扣掉 `risk_paths`)、標準錯誤、離開碼都逐字相同。
  - `_trusted_decl_ref` 預設仍回兩格。
  - `_glob_too_wide` 與原本那行判斷等價。
  - `_residual_tier_hits` 多帶 `--ignore-submodules=none`,只會多列子模組路徑,不會少列。
- **輸出跳脫**:檔名含換行、U+2028、RLO(U+202E)、零寬字元、ESC、`tier: high "tier": "high"` 字樣,文字理由與 `hits` 都已跳脫。JSON 是單行,掛鉤的 `grep '"tier": *"high"'` 與 `"suite": *"docs"` 不會被檔名騙到,因為引號在 JSON 裡會跳脫成 `\"`。`hits` 上限 50,`hits_total` 另計。
- **資源**:
  - 新加的 git 呼叫各有逾時(列檔名 60 秒、分岔點、`ls-tree` 與 `cat-file` 各 20 秒)。
  - 宣告檔讀取先檢查大小。
  - 10000 檔乘 200 條樣式(剛好 200 萬,沒碰上限)實測整個指令約 7.5 秒。
- **計劃對照**:
  - `python3.14 scripts/test_lumos.py -k risk_paths` 跑 233 項全過。
  - 計劃第 188 行已寫明「子模組只比得到那個路徑本身,`libs/pay/**` 比不到它」。我實測 `vendor/Payments/**` 對子模組指標更新確實判 standard,這是已文件化的取捨,不算漏洞。
  - 「空樹起點、終點版是空清單判 standard」也是預期值表明寫的行為。
- **CI**:新增那行只在沒有本機 `main` 時補 `origin/main`,且後面有 `|| true`。`actions/checkout` 用 `fetch-depth: 0`,`origin/main` 在,所以分支推送時能算出分岔點。
- **新舊互讀**:舊版工具忽略 `.lumos/risk-paths.json`。新主程式配舊掛鉤時,掛鉤只靠 JSON 的 `tier` 欄,行為不受影響。
- **圖譜固定席節點**:沒附。這次鏡頭計算超時,所以第 7 項沒有節點可逐條判。

### 小觀察(不列為發現,也不擋)
- 樣式寫成不帶斜線的 `src/Payments` 會通過形狀檢查,但只比對得到名叫 `src/Payments` 的那個路徑,資料夾底下的檔都比不到。計劃已寫資料夾要用 `src/Payments/` 或 `/**`,不過形狀檢查沒有擋它。
- `.lumos` 本身是符號連結時,`git ls-tree` 找不到 `.lumos/risk-paths.json`,會判成沒宣告,而工作目錄那條路會讀得到。這個專案形狀很少見。

我的臨時目錄 `/tmp/lumos-seat-work/code-人工指定高風險路徑/r1-正確性` 已刪除。
