severity: major

## 資安席報告(code-從零專案考題/r1)

### F1 審查席的 `claude -p` 會把整份提示與回覆留在使用者家目錄,保留題封存等於沒封
severity: major
blocking: 是

引句:「r = subprocess.run(["claude", "-p", "--model", model, "--tools", "", "--setting-sources", "", "--strict-mcp-config", "--output-format", "json"],」

- **檔與行**:`governance/eval/route-benchmark/reviewer.py:36`(patch 第 4573 行)
- **攻擊路徑**:
  - 誰:照常跑保留題的主人或 Jacob,之後是在同一台機器上做工具的 AI 會談。
  - 從哪:`run.py --holdout … --who … --why …`,`--rounds` 預設 3。
  - 送什麼:每次審查的提示含整份埋了保留題錯誤的程式,回覆是逐條指出錯在哪。
  - 拿到什麼:指令沒帶 `--no-session-persistence`,這些內容以明文逐字稿留在 `~/.claude/projects/…-T-shop-*----/*.jsonl`。
- **為什麼嚴重**:
  - `run.py` 結束時只刪暫存工作目錄,逐字稿不在裡面。
  - `casefile.seal` 的目的是「全文搜尋撈不到」,README 也寫後續做工具的人不看、不跑、不搜尋。
  - 之後任何翻逐字稿的動作(全文搜尋、記憶整理、使用報告)都會意外看到題目與答案。
- **實測**:
  - 這台機器上已有 7 個名稱含 `-shop-` 的逐字稿目錄。其中兩個審查席目錄(名稱以 `----` 結尾)各有 25 份 `.jsonl`。
  - 我只列了目錄名與檔名,沒有打開任何內容,所以不知道它們是公開題還是保留題。
  - `--no-session-persistence` 這個旗標是我憑知識提的,本席的守衛擋下了查說明的指令,沒有在本機驗過。
- **建議**:
  - 加上不落逐字稿的旗標,或讓審查席用隔離的家目錄,並在跑完後清掉。
  - 請主人檢查現有的 `-shop-` 目錄,特別是名稱帶 `h1`、`h2` 的幾個,基準說明提到曾在保留題上另比過一輪。刪不刪由主人決定。
- **依據**:派工詞③(照平常操作就走過守衛)、②(寫到 repo 外);README〈題目給誰看〉;`casefile.seal` 的說明字串。

### F2 `--holdout` 配 `--prove` 會印逐題結果、不寫使用紀錄,還蓋掉公開題的證明檔
severity: major
blocking: 是

引句:「bad = stacks.prove(stack, cases, work, True, say)」

- **檔與行**:`governance/eval/route-benchmark/run.py:219` 與 `:230-241`(patch 第 5021、5034 行)
- **攻擊路徑**:
  - 誰:使用者本人或照常操作的 AI。
  - 從哪:`run.py --lang csharp --prove --holdout ~/harness/lumos-route-holdout --who x --why y`。例如保留題被「指紋不符」擋下後,照公開題的習慣補一個 `--prove`。
  - 送什麼:就是這組旗標,第 219 行只擋「沒給 who/why」或「給了 `--out`」,沒擋 `--prove`。
  - 拿到什麼:逐題題號與翻紅結果印在畫面上(「只給總分」被走過);`log_use` 完全不會呼叫(「一定留紀錄」被走過);`proofs/<語言>.json` 被保留題的指紋與題數蓋掉,之後公開題會被判成「還沒重新證明」。
- **實測**:在臨時目錄用公開題假扮保留題,把建置換成假函式後呼叫 `main()`。結果是離開碼 0、印出 `證明 cs-owner:翻紅 1/1` 等逐題行、`使用紀錄.jsonl` 不存在。
- **同一類的另一個出口(讀碼推得,沒實跑)**:
  - 保留題路徑上,第 180 行的「兩次不一樣」錯誤會把 `規則(檔:行)` 印到 stderr,那就是錯埋在哪裡。
  - `casefile.plant` 的錯誤會印題號與檔名。
  - 這兩種失敗都發生在 `log_use` 之前,同樣不留紀錄。
- **建議**:
  - `--holdout` 且沒有 `--seal` 時拒絕 `--prove`。
  - 保留題路徑的例外只印固定的一句話。
  - 使用紀錄改在開跑前先寫一筆。
- **依據**:派工詞③;計劃 S4「當跑保留題,系統應要求寫明誰用與為什麼,而且只印總分」;README「跑保留題一定留紀錄」。

### F3 「只共用套件快取」實際上把整個 `~/.gradle` 交給考題建置
severity: minor
blocking: 否

引句:「"GRADLE_USER_HOME": str(REAL_HOME / ".gradle"),」

- **檔與行**:`governance/eval/route-benchmark/stacks.py:40`(patch 第 5543 行)
- **推論,沒有直接攻擊路徑**:
  - 換掉了 `HOME`,但 `GRADLE_USER_HOME` 指回真的整個目錄,不只是快取。
  - 使用者的 `gradle.properties`(常放簽章密碼或存取權杖)與 `init.d` 腳本在考題建置與證明測試裡一樣生效,建置也能寫進這個目錄。
  - README 寫「不碰你的設定;只共用套件快取」,比實作寬。`NUGET_PACKAGES` 那一邊,`dotnet test` 也可能往真的快取寫新套件。
  - 目前跑的程式都來自 repo 或保留題資料夾,屬可信來源,所以只算少一層保護。
- **建議**:改用臨時的 `GRADLE_USER_HOME`,只用唯讀依賴快取(`GRADLE_RO_DEP_CACHE`)或只連 `caches`;至少把 README 那句改準。
- **依據**:派工詞②(讀寫跑到 repo 外、使用者全域設定)。

### 三類逐項
- **①提示注入**:已看,無可利用的。審查席的提示只含 repo 內的考題程式與 lumos 材料,而且 `--tools ""`、不載設定;模型回覆只拿來做正規式比對,不當指令執行。
- **②讀寫與執行越界**:
  - 除 F1、F3 外,走路線的各步用的是全新的環境變數表與臨時家目錄,推送只到本機空遠端。
  - 題目檔的 `edits.file` 必須是範本裡已有的鍵,沒有路徑穿越。
  - `%TOOL%` 沒加引號就代進 lint 指令字串(`stacks.wire`)。要讓它出事,得由使用者自己把 lumos 放在帶 shell 字元的路徑下,屬推論,不另立條。
  - 快照裡沒掃到真的金鑰或信箱(只有 `dev@example.invalid`)。
  - `judged.toml` 的題號沒有超出公開題的。
- **③一步就繞過的守衛**:F1、F2。環境表是重建的,殘留的 `LUMOS_SKIP_*`、`PYTHONPATH` 不會帶進走路線的子程序。
- **併發類題目**:依派工詞屬範圍外。

我沒有讀 `~/harness/lumos-route-holdout`,也沒跑建置。實驗用的臨時目錄已用指定的字面路徑刪除。
