severity: major

### F1 在附加工作樹推送時,繼承來的 `GIT_DIR` 讓有套件相依的專案每次都建置失敗,編譯器告警這道檢查實際沒有跑
severity: major
blocking: 是
引句:「rc = subprocess.run(["xcodebuild", "build", *where, "-derivedDataPath", dd, "-resultBundlePath", bundle, "CODE_SIGNING_ALLOWED=NO", *extra],」
file: `scripts/lumos:88500`
依據: 本席實測。附加工作樹的掛鉤環境帶 `GIT_DIR`(用 pre-commit 掛鉤印出);同一個自造套件,帶它建置失敗、拿掉它建置成功。

攻擊路徑(第③類,非刻意繞過守衛):
- **誰**:使用者本人,或照常操作的 AI。
- **從哪裡**:在附加工作樹(`git worktree add`)裡做平常的推送。全域規則要求各自開工作樹,所以這是日常路徑。
- **送什麼**:git 自己放進掛鉤環境的 `GIT_DIR=<主目錄>/.git/worktrees/<名>`。閘的 `_kill_run`、`cmd_xcodebuild_sarif` 到 `xcodebuild` 一路原樣繼承;新指令沒有拿掉任何 git 變數。
- **拿到什麼**:Swift 套件管理在解相依時跑的 git 指向使用者的 repo,而不是套件複本。改動前、現在兩版都建置失敗,這次新增的編譯器告警不會被擋。

實測結果:
- 本機路徑的相依:帶 `GIT_DIR` 時得到 `cannot clone from local directory … Please git init`,離開碼 74。報告只有一條沒有位置的 `xcodebuild encountered an error (74)`,涵蓋清單是空的。拿掉 `GIT_DIR` 後建置成功,報出 `NoUsage`,清單列到原始檔。
- http 網址的相依:另用 `swift package resolve`、本機 loopback 伺服器重現。帶 `GIT_DIR` 時抓得下來,但 checkout 那一步得到 `fatal: unable to read tree (<相依套件的提交>)`,代表它拿使用者 repo 的物件庫去找相依套件的提交。
- 那次實驗裡,受害 repo 的設定、ref、工作樹 HEAD 前後沒有差異。我只看到它讀,沒看到它寫。

走到閘裡的後果(這段是讀程式得出,沒有整道跑):
- 兩版那條沒有位置的錯誤一樣,比差集時互相抵掉。
- 改到的 `.swift` 檔進 `uncovered`,帶 `build_failed`。
- `_lint_new_classify` 在沒有新增告警、沒有硬性沒跑到時判 `not-checked`,不擋。
- 畫面會講「沒檢查到」,不會說乾淨。但每一次工作樹推送都是這樣。
- 文件教的接線驗法(手動跑 `lumos lint-new`)沒有 `GIT_DIR`,會通過,看不出推送時壞掉。

修法:`_xcb_build` 開 `xcodebuild`(以及 `xcrun`)時,傳一份拿掉 git 本機變數(`git rev-parse --local-env-vars` 那一組,含 `GIT_DIR`、`GIT_WORK_TREE`、`GIT_INDEX_FILE`)的環境。測試用帶 `GIT_DIR` 的環境跑假的 `xcodebuild`,斷言子程序看不到它。

⚠ 本席的隔離守衛不准跑推送指令,所以「pre-push 掛鉤同樣帶 `GIT_DIR`」沒有直接實測。實測到的是同一個附加工作樹的 pre-commit 掛鉤。`scripts/hooks/pre-push` 與 `scripts/lumos` 裡,我搜不到任何清掉 `GIT_DIR` 給檢查命令用的程式。

### 三類逐項
- **①提示注入**:已看,無。編譯器訊息(含作者自寫的文字)與檔名走既有的告警輸出,`_lint_show_item` 在印的時候消毒並截長。
- **②讀寫與執行越界**:除 F1 裡 git 指向使用者 repo 之外,已看,無。
  - `xcodebuild`、`xcresulttool`、`swift-demangle` 都用參數清單呼叫,沒有 shell 插值。
  - 只刪報告資料夾裡兩個固定檔名,和自己用 `mkdtemp` 建的目錄。
  - 文件沒有教使用者加跳過巨集或外掛信任的參數。
  - 新增內容沒看到密鑰或信箱。測試裡的假執行檔沒有外部輸入。
- **③非刻意繞過**:F1。其餘看過:
  - `_lint_project_collect` 的改動只會多擋。
  - 重複的建置資料夾參數有擋。
  - 上次的報告開跑前會刪。
  - 涵蓋清單先寫、報告後寫,中途被砍不會變成沒清單的報告。
  - `_swift_lint_wired` 只影響提醒。

### 證據包
- `E01b094d03921`(pitfalls,資源,`scripts/lumos:88383`):誤報。那一行是 `with open(...)`,離開區塊就關檔。

### pitfalls 的 infra- 類題
暫存目錄用 `mkdtemp`,`finally` 裡刪;這次沒有新增 pid 檔或鎖。併發與交易類照派工詞判範圍外。

### 固定席筆記逐條答
- **guard-kill 兩條合約**(rc 優先序、`--json` 輸出純淨):不破壞,改動沒碰 `guard kill`。
- **bound-tests-gate 合約**:不破壞,`code-loop check` 跑綁定測試的路徑沒改。
- **lumos-cli-lifecycle 的 re-inject 合約**:不破壞,沒碰注入區塊的寫法。
- **lumos-cli-read 的 search 排除合約**:不破壞,沒碰 search。
- **測試假綠形態合約**(還原翻紅要配前置斷言):不破壞既有測試。新的拒跑測試有「上一次有留下報告」這條前置斷言。
- **RISK 節點**(pitfalls-code-loop、loop-convergence-recording、reversibility-governance-ledger):對應行為沒有改。
- **其餘只列名的節點**:沒有逐篇打開。
- **新增殘留問答**:沒有。改動的檔案清單裡沒有 `governance/residual-index.json`,審材的治理帳新增列裡沒有 residual-ask,所以沒有需要對照編號或第二代理的項目。

### 實際跑過的指令
- 讀派工詞、`lens.txt`、證據包、整份審材(分段讀;筆記帳本的長行截斷顯示),以及 `scripts/lumos` 相關函式。
- 在本席目錄自造主目錄加附加工作樹,用 pre-commit 掛鉤印出 `GIT_*` 環境。第一次嘗試含推送字樣,被隔離守衛整條擋下,沒有繞過。
- `python3.14 …/lumos-ios-l1/scripts/lumos xcodebuild-sarif` 共兩次(帶 `GIT_DIR`、不帶),目的地是預設的通用模擬器,沒開模擬器。
- 帶 `GIT_DIR` 跑一次 `swift package resolve`,伺服器是 `python3.14 -m http.server`(只綁 127.0.0.1,用記下的 pid 結束)。在這之前有一次因參數寫錯沒跑成。
- 沒跑 `scripts/test_lumos.py`,沒帶任何 `LUMOS_SKIP_` 變數,沒改 `/Users/enzo/harness/lumos-ios-l1`。
- 派工訊息提到的 `.warming` 鎖:列目錄時沒有看到對應檔案,我沒有刪任何東西。
- 結束時只刪了本席自己那一層暫存目錄。
