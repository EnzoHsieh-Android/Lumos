severity: minor

### C1 補掃把所有改到的檔明文複本寫進暫存區,被 SIGKILL 時整批留下,而筆記還寫「沒有專案檔的複本」
severity: minor
blocking: 否
file: `scripts/lumos:59657`(`_ss_ml_cands`)、`scripts/lumos:59679`(`_ss_multiline`)、`docs/lumos-toolchain-knowledge/Projects/秘密掃描與套件弱點接進推送前_計劃.md:558`
引句:「另有提交者姓名與信箱。沒有專案檔的複本。SIGTERM、SIGHUP、Ctrl-C 都收得掉,只有 SIGKILL 與斷電會留下。」

- 修補把補掃前的「內容含 PEM 開頭字樣才收」預篩拿掉(修補差異裡的 `-    if b is None or not _SS_PEM_HINT_RE.search(b):`)。現在每一支被改到的一般檔都會整份寫進 `<暫存>/lumos-secret-scan-*/ml/<k>/<路徑>`,內容是明文、沒有遮罩。
- 正常結束與 Ctrl-C 會由 `finally` 的 `shutil.rmtree` 清掉。只有 SIGKILL 或斷電會留下。
- 攻擊路徑四件:
  - 誰:使用者本人或照常操作的 AI。
  - 從哪:推送前掛鉤跑 `secret-scan` 時,工具跑到一半被 `kill -9` 或機器斷電。
  - 送什麼:這次推送範圍內任何被改到的檔,其中就有剛好含秘密的那幾支。
  - 拿到什麼:`$TMPDIR` 底下留著 repo 之外的明文複本,含工具報出的那把秘密。
- 暫存資料夾權限是 `drwx------`,所以只有同一個使用者讀得到。影響範圍小,屬縱深防禦。
- 筆記的保證因此不成立。它是計劃筆記 558 行與 Systems 筆記裡「暫存內容只有遮過的報告、沒有專案檔複本」的說法。
- 歸因:有證據的修復回歸。複本一直有,但以前只有含 PEM 字樣的檔,現在擴大到全部被改到的檔。
- 兩版查證,都用同一個臨時 repo:基準提交加一筆把 `s.env` 改成含假權杖的提交。在 PATH 前面放一支包裝 `gitleaks`,遇到 `dir` 子命令就列出 `ml/` 底下的檔。
  - 修前 `git show 28822d5bd:scripts/lumos`:包裝紀錄是空的,沒有複本。
  - 修後 `git show b873ec7fc:scripts/lumos`:紀錄出現 `COPY ml/0/s.env: a=1 k = "ghp_…完整假權杖"`。
  - 修後版本在工具跑到一半時對 lumos 送 `kill -9`,`lumos-secret-scan-*` 目錄留下,`ml/0/s.env` 明文可讀。

### 已驗主張(證據)
- 手動模式(`--diff`)與推送前模式(`--push-remote`/`--pushed-ref`)都實跑真的 gitleaks 8.30.1。
- 以下情形都判命中、離開碼 1:
  - 檔名含空白、中文、雙引號、Tab、換行。
  - `.gitattributes` 標 `-diff`。
  - 單行 3MB 的 min.js,和 200 萬行的檔。
  - 新分支首推、附註標籤、直接給網址、推到不同分支名。
- 專案自己的 `.gitleaks.toml`、`.gitleaksignore`、行內 `gitleaks:allow` 放進 repo 與子目錄都不生效,命中照報。設 `GITLEAKS_CONFIG=/dev/null` 與 `GITLEAKS_TIMEOUT=1` 也不影響。
- 打錯字的設定:
  - `secret_scan` 段的鍵名打錯(例 `gat`),本身只印提醒;若遠端舊值那一版原本是 block,這一推照舊值判。
  - `budget_sec` 設成 `true`、設成 1.5、`secret_scan` 設成 `[]`,被推那一版都判「沒掃」而擋下,沒有靜默放行。
- `LUMOS_SKIP_SECRET_SCAN=1` 會印「這次略過(已記進治理帳)」,殘留環境變數不會無聲生效。
- 外部程式觸發面:
  - `git diff` 補掃那一支已帶 `--no-ext-diff --no-textconv --text`,`log -p` 也帶 `--no-textconv`。
  - 設 `diff.external`、`diff.<驅動>.textconv`、`core.pager` 後實跑,包裝標記沒有被這些觸發。
  - `core.fsmonitor` 會被 `git diff-tree --stdin` 觸發,但那是使用者自己的 `.git/config`,repo 內容帶不進來,不報。
- 工具解析走 `_lint_wt_resolve_tool`,repo 內的 gitleaks 與 PATH 相對項都會被拒。
- 放行指令走 `shlex.quote`,檔名帶引號與空白時貼上安全。
- 新寫的測試與程式沒有真實憑證或信箱。對修補範圍跑 gitleaks 的命中全在卷證與治理日誌的複本裡,其中有一把 AKIA 形狀的字串是 r1 席位寫的「解衝突手打權杖」示範。

### 三問回答
1. **原問題的修復效果**:
   - 遠端名含萬用字元(`o*`、`o?`、`o[x]`):遠端 `origin` 已有一筆帶權杖的提交,另設一個空的遠端 `o*`,推送前模式推 `main`。修前版回「沒有要掃的」,修後版回命中、離開碼 1,並印「沒拿遠端追蹤分支排除」。
   - 把補掃的 PEM 預篩拿掉的效果、各項時間上限改動:這幾項沒另外驗,只驗了預篩拿掉的副作用(C1)。
2. **相鄰路徑是否仍成立**:
   - 一般遠端 `origin` 仍信任它的追蹤分支,印「排除了 N 筆 origin 已有的」。
   - 本機 `main` 的上游在,所以沒有追蹤分支的第二個遠端或網址,仍會取得主線設定。
   - 直接給網址仍掃整段歷史。
3. **新發現同一案例在修前、修後**:C1 修前 0 份複本,修後 1 份複本,見上。

### 未驗範圍與已知設計
- 合併提交解衝突時手打進去的內容不掃,同遠端 `set-url` 之後的追蹤分支陳舊。兩項計劃筆記都已當限制寫明,不重報。
- 「工具沒裝或太舊就回 3,掛鉤放行」是規格(只印一行沒檢查),沒當漏洞報。
- 超大 repo 的記憶體與時間歸資源席。
- 沒跑 `-k secret_scan` 全組,也沒跑不帶 `-k` 的全套。
- 我的實驗殘留留在 `/tmp/lumos-seat-work/code-秘密掃描與套件弱點接進推送前/資安-sonnet/` 底下,含一個被 kill -9 留下的暫存資料夾。請編排者用派工詞給的那一行字面指令整個刪掉。

總結:最高等級為 minor(1 條,不擋)。
