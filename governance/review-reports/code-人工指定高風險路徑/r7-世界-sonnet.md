severity: minor

## w1 提交內容裡的 `.lumos` 是符號連結時,清單被當成「沒有清單」,不升級
severity: minor
blocking: 否 專案自己把 `.lumos` 設成符號連結才會中,被審分支做不出這個狀態(把 `.lumos` 換成符號連結會刪掉 `.lumos/risk-paths.json`,`list_changed` 照升)。
引句:「所在的資料夾是符號連結或解析後不在專案裡(不順著連結讀)」
- 工作目錄那條路(`_risk_paths_worktree_json`)對「`.lumos` 是符號連結」回讀不懂,會升級。讀版本那條路(`_git_path_precheck` 用 ls-tree、補讀篩選用 `cat-file --batch-check`)遇到同樣狀態卻回 missing,不升。宣告檔自己是符號連結時兩條路都升,只有上層資料夾是符號連結時兩條路不一致。
- 實跑:我在臨時專案 `t3` 的 main 提交了 `.lumos -> real`,`real/risk-paths.json` 內容是 `{"paths": ["src/Payments/**"]}`。feat 分支改了 `src/Payments/Pay.cs`。執行 `python3.14 drv.py t3 main..feat`(drv.py 載入 `scripts/lumos` 後呼叫 `_risk_paths_safe`),輸出是 `{"state": "missing", "hits": [], "hits_total": 0, "list_changed": false}`,理由句是空清單,也就是不升級。
- 補讀篩選對符號連結上層的輸出也是 missing:`<sha>:.lumos/risk-paths.json missing`。
- 這是 git 的正常行為,不是修補造成的。`git cat-file` 預設不跟符號連結。
- 建議:讀版本時,若路徑任何一層上層在樹裡是符號連結(模式 120000),比照工作目錄那條路回讀不懂。
- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81457`(`_git_path_precheck` 與 `_risk_paths_worktree_json` 在 `_pitfall_tier` 之前的那一段)
來源:https://git-scm.com/docs/git-cat-file

## 已查過、無發現
- **補讀篩選的輸出形狀**:查了官方文件列的 missing、ambiguous、submodule,以及 `--follow-symlinks` 才有的 symlink、dangling、loop、notdir。本工具不帶 `--follow-symlinks`,後四種不會出現。ambiguous 只在短編號才會有,這裡輸入是完整編號加路徑,實跑回的是 missing。篩選未列的形狀一律回 `decl-git-failed`,往嚴倒。
- **子模組的實際輸出**:我在 git 2.54 實測,自訂格式 `%(objectname)` 對子模組位置只印單獨一個 40 碼(那個提交編號),沒有 `submodule` 字樣。文件那一形狀只在子模組物件不在本庫時才印。兩種輸出都被接受,之後由讀宣告檔那一步判成「不是一般檔」而升級。資料夾、符號連結、子模組各做一次,都升或回 missing,沒有誤判成可讀。
- **樣式比對與 gitignore 語意**:我在臨時專案用 `git check-ignore --no-index` 當標準答案做窮舉比對。樣式 7224 條(1 到 3 段、含 `*`、`?`、`**`、結尾斜線、開頭 `**/`),通過 `_risk_path_glob_error` 的有 2770 條,路徑 2800 條(1 到 4 層)。結果是 gitignore 判中、`_glob_first_match` 沒中的情形 0 筆。我另外確認 `check-ignore` 這個標準答案確實會判中(`Pay/` 判中 `src/Pay/a`)。也就是說,通過檢查的樣式只會多比、不會少比。
- **改名**:`--no-renames` 成立。我把 `src/Payments/Pay.cs` 搬到 `lib/Pay.cs`,舊路徑照樣命中。
- **for-each-ref 的星號**:`refs/remotes/*/main` 不會比到 `refs/remotes/origin/feature/main`,實測只列出 `origin/HEAD` 與 `origin/main`,註解說的成立。
- **CI 補本機 main**:`checkout` 設了 `fetch-depth: 0`,`origin/main` 存在,`git branch --track main origin/main` 能成立;失敗時 `|| true` 往嚴的退路走。
- **超過上限往哪邊倒**:這份是往嚴的那邊倒(當成改到)。我沒找到比這個更嚴的對照。這個判斷只靠安全地失敗、預設拒絕這個原則;我沒有查到秘密掃描或程式碼擁有者檢查工具的實際做法。
- **清單讀哪一版**:GitHub、GitLab、Gerrit 都讀合併目標那一邊,被審分支改的清單合併後才生效。這份讀分岔點加各主線頂端的聯集,只會比它們嚴。這一條是依我對這幾個平台既有做法的理解,這輪我沒有實際查它們的文件頁。
- **未驗證**:沒有成功造出「部分複製(`--filter=tree:0`)且遠端失聯」的情境。伺服器忽略了篩選,所以「物件缺失被當成 missing」這條沒有驗到。
- **圖譜固定席節點的逐條回答**:這次沒附,不適用。

臨時目錄:`/tmp/lumos-seat-work/code-人工指定高風險路徑/r7-世界` 我還沒刪(整份報告要當最後一則訊息,刪除指令沒來得及跑)。請編排者用字面路徑 `rm -rf /tmp/lumos-seat-work/code-人工指定高風險路徑/r7-世界` 清掉。
