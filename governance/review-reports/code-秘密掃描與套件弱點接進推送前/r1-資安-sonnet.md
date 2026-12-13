severity: major

派工詞檔名實為繁體「資安」(簡體「资安」開不了),我讀的是繁體那一支。

## 逐類結論
- ①提示注入:已看,無新增。外來檔名、規則名回顯前都經 `_out_clean`。放行指令的檔名引號實測安全,例如 `a$(touch PWNED).txt`、反引號、單雙引號、`-d.txt`、換行、ESC 都沒有被殼層執行。
- ②讀寫與執行越界:已看,無。
  - gitleaks 是從 PATH 解析成絕對路徑,且不准落在 repo 內。
  - 來源與工作目錄是 `mkdtemp` 的空資料夾。
  - 實測 repo 裡的 `.gitleaks.toml`、`.gitleaksignore`、行內 `gitleaks:allow` 都不生效。
  - `GITLEAKS_*` 環境變數(EXIT_CODE、BASELINE_PATH 等)實測無影響。
  - 報告用 `--redact`,JSON 裡沒有秘密原文。
  - 差異裡的測試權杖都是亂數現造,沒有寫死的真憑證。
- ③非刻意繞過:
  - 已驗證會擋:`.gitattributes` 設 `* binary`、含 NUL 的檔、3MB 單行、10MB 檔、中文與空白檔名、base64 包起來的權杖。
  - 不構成繞過:刪除分支會 `continue` 略過;tag 指到非提交時變成「沒掃」並擋下。
  - 有缺口的只有下面三條。

### C1 私鑰本體原地換掉時,標頭和結尾行沒變,整道閘回「乾淨」
severity: major
blocking: 是
引句:「`--log-opts`, " ".join(_SS_LOG_PINS + tuple(args))」
- 攻擊路徑(四件):
  - 誰:使用者本人或照常操作的 AI。
  - 從哪:一次普通編輯。檔裡本來就有 `-----BEGIN RSA PRIVATE KEY-----`、`-----END …-----`,例如範本檔或舊金鑰輪換。只把中間的內容換成真金鑰,再提交推送。
  - 送什麼:那一筆提交。
  - 拿到什麼:秘密掃描回 `秘密掃描:乾淨`、rc=0,私鑰被推上去。
- 重現:
  1. 臨時 repo 設 `secret_scan.gate=block`。
  2. 提交 `id_rsa`,內容是 BEGIN 行、`PLACEHOLDER`、END 行。
  3. 第二筆提交把中間換成 1200 位元組亂數的 base64,64 字一行。
  4. `lumos secret-scan --diff HEAD~1..HEAD` 輸出「乾淨——這次要掃的 1 筆提交(有內容的 1 筆、工具說掃了 1 筆)」,rc=0。
  5. 對同一個檔的完整內容跑 `gitleaks dir`,回 `leaks found: 1`。
  6. 同樣的情形,把一把已提交的 `k.pem` 整把換成另一把:第一次新增時命中,第二次原地換掉回乾淨。
- 原因:`git log -p -U0` 只送出被改動的行。`private-key` 規則要 BEGIN 到 END 一整段才會命中,標頭沒進差異就不觸發。`_ss_judge` 的「掃了幾筆」對帳只比提交數,看不出內容漏看。
- 計劃筆記只寫了「差異上下文行數沒有影響」,沒有記這個限制。⚠ 修法方向(加上下文行數、改掃每筆提交的完整檔案內容,或把這個缺口寫進限制並在輸出照實講)由編排者判斷。

### C2 合併提交裡「解衝突時新寫的秘密」回「乾淨」
severity: minor
blocking: 否
引句:「`--submodule=short`)」
- 攻擊路徑:
  - 誰:照常操作的使用者或 AI。
  - 從哪:`git merge` 後手動解衝突,把真金鑰貼進結果並提交。
  - 送什麼:合併提交。
  - 拿到什麼:輸出「乾淨——這次要掃的 3 筆提交(有內容的 2 筆、工具說掃了 2 筆)」,rc=0,秘密被推上去。
- 實測:兩邊父提交各改 `f`,合併時在 `f` 寫入 `ghp_` 權杖。
- 計劃筆記第 130、553、1058 行已明記此限制,並決定不處理、2027-03-31 回頭。但執行時的「乾淨」訊息沒有提到這一點,所以標 minor。

### C3 gitleaks 預設放行的路徑與副檔名被當成「乾淨」
severity: minor
blocking: 否
引句:「`_ss_record_passed(repo_root, "乾淨", tip,」
- 實測不命中:
  - 路徑:`node_modules/`、`package-lock.json`、`yarn.lock`、`go.sum`。
  - 副檔名:`.pdf`、`.png`、`.svg`、`.exe`。
- 實測仍命中:`vendor/`、`.env`、`dist/`、`.zip` 都有命中。
- 攻擊路徑:使用者把金鑰放進上述路徑或檔案,推送後訊息仍是「乾淨」。
- UTF-16 檔有提醒行;這幾類沒有。
- ⚠ 這是 gitleaks 預設設定的行為,由編排者判斷要不要在「乾淨」訊息或技能文件加一句。

### C4 放行檔提交進版控,內含無鹽的短雜湊,低熵秘密可離線猜
severity: minor
blocking: 否
引句:「`h.update(part)」(`_ss_fp`:規則名、檔名、命中那幾行內容的 SHA-256 前 16 碼)
- 攻擊路徑:
  - 誰:有該 repo 讀取權的人。
  - 從哪:`.lumos/lint-waivers.json` 是已追蹤檔,secret 放行的指紋會隨提交推上去。
  - 送什麼:無,只讀。
  - 拿到什麼:若被放行的其實是低熵真秘密(例如格式固定的 `password = "..."`),可離線猜出那一行。
- 輸出雖叫人「指紋不要貼到公開的地方」,但落進版控這條路沒有提醒。
- 推論成分高,依單人自用的威脅模型降為 minor。

## 驗證與清理
- 我只在臨時 repo 做實驗,實驗目錄已用字面指令刪掉。
- 工作樹的 `git status` 沒有我造成的改動。

severity: major
