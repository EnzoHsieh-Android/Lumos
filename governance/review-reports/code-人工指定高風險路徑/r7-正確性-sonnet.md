severity: minor

## c1 候選篩選把「物件本身不在本機」也當成「沒有清單」靜默略過
severity: minor
blocking: 否 這只是補讀少併一版,而且得是損壞或離線的部分複製才會遇到。不是本輪修補新增的行為,修補前的程式對這種輸出也是丟掉。
引句:「if len(parts) == 2 and parts[1] == "missing":」
- 輸入:候選提交的樹裡有宣告檔,但那個物件檔不在本機。我造的是刪掉一個鬆散物件。部分複製且離線時,物件取不到,應該也是同樣的結果。
- 實際輸出:`git cat-file --batch-check='%(objectname)'` 回 `c010ad7e…:.lumos/risk-paths.json missing`。第一個欄位是輸入字串,不是物件編號。
- 程式的判斷只看 `parts[1] == "missing"`,分不出「那一版沒有宣告檔」和「宣告檔有、物件讀不到」,兩種都直接 `continue`。
- 主要那一版遇到同樣狀態時,`_git_path_precheck` 的 `ls-tree` 看得到那一筆,接著 `cat-file -s` 回 128。我實跑了 `git cat-file -s <物件編號>`,回 `fatal: git cat-file: could not get object info`,rc=128。所以主要那一版會判 git 讀不出並走退路,補讀那一版卻被當成沒有清單。
- 影響:這一類候選裡那份清單的樣式不會併進來,可能少升。
- 建議做法:「missing」那行的第一欄若是 `<sha>:路徑` 形狀就不列,其他形狀才當成讀不出。
- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos`(改動後約 81640 行起,`_risk_paths_listed` 內)

## 已查過、無發現
- **補讀候選篩選(`_risk_paths_listed`)的各種輸出**,在 git 2.54.0 上實測:
  - 宣告檔位置是子模組,且本機沒有那個提交:回 `<編號> submodule`,程式照留。
  - 宣告檔位置是子模組,但提交在本機:只回 40 碼,程式照留。
  - 宣告檔在子模組資料夾之下:回 `<輸入> missing`,不列,跟主要那一版的 `ls-tree` 空結果一致。
  - 宣告檔位置是符號連結或資料夾:回 40 碼,照留。
  - 不認得的格式回 `decl-git-failed`;`_LENS_SHA_RE` 同時收 40 與 64 碼。
- **子模組照留後,讀宣告檔那一步確實判讀不懂**:`ls-tree` 模式 160000 走到 `other`,再走到 `unreadable`。理由句講的是「讀不懂的是遠端分支頂端 … 那一版」,指的版本正確。
- **`/*` 的比對**:
  - `_risk_path_expand` 對 `/*` 結尾多比 `p[:-2]`,`/**` 的分支仍排在前面,不會被 `/*` 搶先。
  - 太寬與形狀檢查跑在展開之前,不受影響。
  - `/*.cs`、`Payments*` 這類不多比。
  - `**/x/*` 也能多比到 `**/x`。
  - 這只會多比到,不會少比到。
- **新增測試**:
  - 我逐一改壞三處,都有對應斷言轉紅:
    - 拿掉子模組放行,S77 紅 2 條。
    - 不認得的格式改成略過,S77 紅 1 條。
    - 拿掉 `/*` 那一支,S76 紅 2 條。
  - S78 的語法樹檢查在主程式裡抓到 2 個 `_pitfall_tier` 呼叫點,兩個都帶 `risk=`。
  - `-k t_risk_paths` 全部通過,493 條通過、0 條失敗。
- **兩個回傳點**:`_pitfall_diff_collect` 的兩個回傳點都接了 `risk_paths` 欄與 `risk=`。`_pitfall_tier` 沒有其他呼叫端。
- **推送前掛鉤**:掛鉤只換了一句固定句。JSON 裡的檔名被 `json.dumps` 轉成 `\"`,`"tier": *"high"` 與 `"suite": *"docs"` 這類逐行找字的樣式不會被檔名騙到。
- **CI**:`git show-ref … || git branch --track main origin/main || true` 在 `fetch-depth: 0` 下可用。本機已有 main 時不動,沒有 origin/main 時不擋。
- **圖譜固定席節點**:這次沒附,所以沒有可逐條回答的節點。
- **清理**:臨時目錄 `/tmp/lumos-seat-work/code-人工指定高風險路徑/r7-正確性` 已用字面路徑刪除。
