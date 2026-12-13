severity: major

這一席專挑極端情況。整份讀完,推送範圍的算法(`--not --remotes=<遠端>` 加上同一次推送前面 ref 掃完的頂端)、筆數對照與錯誤行的判讀、逾時一律擋、指紋切行,我都照真工具(gitleaks 8.30.1、git 2.39.2)實跑或對照主線程式查證。環境變數隔離、檔名含中文、空白、引號、反斜線、換行時報告回的檔名、健康掃描的筆數穩定度,三項都沒有找到洞。找到 1 條 major 與 4 條 minor,都在下面。

## 發現

### 1. 設定檔是 UTF-16 時,這道閘會無聲變成關,違反「讀不懂不可以無聲變成關」
severity: major
blocking: 是
引句:「整支設定檔壞掉而裡面沒有那個字樣 → 那一版當沒開。」

- 位置:範圍 1〈設定〉的「讀不懂」規則。
- 問題:規則靠「檔裡有沒有 `"secret_scan"` 字樣」分辨「壞掉但想開」和「壞掉但沒開」,卻沒寫這個字樣怎麼比。
  - 我用 `json.loads(raw.decode("utf-8-sig"))` 實跑 UTF-16 的設定檔。解碼直接丟 `UnicodeDecodeError`,位元組裡也找不到 `"secret_scan"`。
  - 照字面實作,UTF-16 的設定檔會落進「整支壞掉且沒有字樣」,也就是當沒開,而且一個字都不印。
- 現實場景:Windows PowerShell 5.1 用 `>` 或 `Out-File` 寫檔預設就是 UTF-16LE。這份計劃自己在〈照實講的限制〉也舉了這個例子。目標使用者是 C# 後端,用 PowerShell 5.1 寫下 `secret_scan.gate: block` 很自然。結果是使用者以為開了,實際從沒掃,推送前也沒有任何提示。
- 影響範圍:三版都讀成這樣才無聲關。只有被推那一版、遠端舊值那一版、主線追蹤版全是 UTF-16 時才會發生。
- 要補的規則:
  - 檔案存在、非空、解不出 UTF-8,而且有 UTF-16 位元組順序記號,就先照 UTF-16 解再找字樣。
  - 或者「解不出任何一種編碼」一律算讀不懂。
- 對照:同檔 `security_evidence` 的讀法在解不出時退回預設 block 並講一句,跟這份「預設是 off」的方向相反。
- file: `scripts/lumos:9314-9330`

### 2. `git cat-file --batch` 遇到檔名含換行會錯位,指紋可能算在別支檔的內容上
severity: minor
blocking: 否
引句:「讀檔用一個 `git cat-file --batch` 程序、按」

- 位置:範圍 1〈指紋〉。
- 實跑:我送 3 個查詢 `<提交>:new\nline.env`、`<提交>:sp ace.env`、`<提交>:目 錄/內.env`,回來是 4 個回應。第一個查詢被切成兩筆,各回一行 `missing`。`--batch` 一行一個物件名,檔名裡的換行會把它切成兩個查詢。
- gitleaks 對換行檔名回報正常,File 欄是 `'new\nline.env'`。所以 lumos 會拿這個名字去查,位置在換行檔之後的命中都會錯位。
- 後果:那幾筆命中的指紋是拿別支檔的行算出來的。
  - 對這筆指紋放行後,同一個路徑日後換成真金鑰,指紋仍不變,放行會連帶放過真的。
  - 這是安靜的那一向。
- 計劃沒寫:
  - 讀不到那幾行時「不給指紋」的出路,沒涵蓋「回應多出來、跟請求數對不上」。
  - 沒寫檔名帶換行這種路徑要另外處理(例如改用 `diff-tree` 給的 blob 編號查,或對含換行的路徑逐個單獨查、或判不給指紋)。
- 寫成 minor 的理由:要同時有換行檔名和位置在它之後的命中,罕見。

### 3. 連結工作樹裡,`shallow` 檔不在「git 目錄」
severity: minor
blocking: 否
引句:「git 目錄裡 `shallow` 那支檔列的每一筆」

- 位置:範圍 1〈要掃哪些提交〉的淺層排除,以及固定環境的 `GIT_DIR`(連結工作樹用它自己的那一個)。
- 實跑:淺層 clone 加 `git worktree add`。
  - `git rev-parse --git-dir` 是 `…/.git/worktrees/wt`,該目錄下沒有 `shallow`。
  - `shallow` 在 `--git-common-dir`(`…/.git/shallow`)。
  - 在工作樹目錄下 `rev-parse --is-shallow-repository` 是 true,用 `GIT_DIR=<該工作樹的 git 目錄>` 查也是 true。
- 後果:照字面讀「GIT_DIR 指到的目錄」裡的 `shallow`,會讀不到,邊界提交沒被排除。S75 預期「不掃邊界那幾筆」不成立,遠端早有的提交又被掃一遍。方向是多擋(誤擋),不是漏掃。
- 要改:寫明邊界檔取 `git rev-parse --git-common-dir`,或直接呼叫 git 查,不自己拼路徑。

### 4. 掛鉤「暫存資料夾建不出來就不帶 `--push-state`」那一支是死分支
severity: minor
blocking: 否
引句:「那個資料夾建不出來時就不帶」

- 位置:範圍 2。
- 矛盾:現有掛鉤在逐 ref 迴圈之前就檢查 `mktemp -d`,建不出來直接印「擋下」並 `exit 1`,整支掛鉤停下。迴圈裡不會出現 `_PP_TMP` 為空的情形。
- 後果:這句條件分支永遠走不到。若實作者照字面加 `[[ -n "$_PP_TMP" ]] && …` 還無妨,但那句「不帶時每個 ref 各算一個 budget」的退路在掛鉤這端沒有觸發情形,會誤導測試設計。這個行為仍成立:磁碟滿造成建不出來時掛鉤擋下推送,而不是放行。
- file: `scripts/hooks/pre-push:341-345`

### 5. 「讀提交裡的檔、不讀工作目錄」對既有的 `_nodehome_reader` 並不完全成立
severity: minor
blocking: 否
引句:「讀提交裡的檔、不讀工作目錄」

- 位置:範圍 1〈設定〉,三版 `gate` 的讀法。
- 程式現況:`_nodehome_reader(root, where)` 在 `where` 等於 HEAD 時,用 `git diff --name-only <HEAD>` 找跟磁碟不同的路徑,其餘直接讀磁碟。這個指令只列已追蹤的檔。
- 後果:被推的那一筆是目前 HEAD、而 `.lumos/config.json` 沒追蹤(或被 gitignore)時,`p not in differ`,讀到的是磁碟那一份,不是提交裡的。例:未追蹤的設定寫了 `block`,推送沒有它的提交,仍會被當成「被推那一版是 block」。方向是更嚴,一次推多個 ref 時,是否等於 HEAD 還會讓同一次推送內各 ref 讀法不一致。
- 範圍:`where` 不是 HEAD 時全走 git。
- 要改:這道閘的讀法傳 `from_git=True`,或把這個前提寫進〈設定〉。
- file: `scripts/lumos:54092-54135`

### 6. 閘數註解的對照寫得不夠準
severity: minor
blocking: 否
引句:「跟掛鉤註解裡那兩處一起改」

- 位置:範圍 4〈bound-tests-gate 寫死的閘數〉。
- 現況不一致:
  - 掛鉤第 90 行是「10 道閘裡的 9 支 lumos 呼叫」。
  - 第 117 行是「全套測試之前的 9 道閘」。
  - `Systems/bound-tests-gate` 節點寫 10 與 7。
- 後果:計劃要把節點改成 11 和 8,卻寫「跟掛鉤註解那兩處一起改」,沒說掛鉤那兩處各改成多少。三處的基準本來就不一致,直接各加一會再不一致。
- file: `scripts/hooks/pre-push:90`、`scripts/hooks/pre-push:117`
- 要改:實作前先把三處對齊到實際閘數。

## 我針對你點名的極端情況逐項核對後沒有找到洞的

- **新分支第一次推、強推、改寫歷史、rebase、合併別人已推的分支**:集合差的寫法都對得上,範圍與計劃的說法一致。
- **推 tag、一次推多個 ref**:狀態檔排除前面掃完的頂端,在「命中就擋」下整次推送一定被擋,不會漏。
- **刪遠端分支**:掛鉤迴圈開頭就跳過。
- **淺層 clone(非連結工作樹)**:邊界排除成立。
- **gitleaks 的 `GITLEAKS_*` 環境變數**:我試了 `GITLEAKS_ENABLE_RULE`、`GITLEAKS_LOG_LEVEL`、`GITLEAKS_MAX_TARGET_MEGABYTES`、`GITLEAKS_EXIT_CODE`、`GITLEAKS_MAX_DECODE_DEPTH`、`GITLEAKS_BASELINE_PATH`,都不影響結果。只清兩個設定變數就夠,沒有第三條無聲關閉的路。
- **健康掃描的筆數穩定度**:2 筆、3 筆各跑 25 次,每次都是 2 與 3。「筆數比 lumos 數的少就沒掃」不會在正常推送上隨機誤擋。
- **檔名含空白、中文、引號、反斜線、Tab、換行**:報告的 File 欄都解對。出問題的只有第 2 條講的 `cat-file` 切行。
- **stdin 被吃掉**:掛鉤先把所有 ref 行讀進陣列;`_lint_spawn` 開工具時 stdin 接到空裝置。後面 ref 不會被吞。
- **中斷與訊號**:掛鉤接了 INT、TERM、HUP;`_lint_wt_begin` 的處理器在計劃裡補了 SIGHUP;工具在自己的程序群組,由登記表收尾。
- **其他沒查到洞的**:磁碟滿、`mkdtemp` 失敗(落在外層接例外→沒掃→擋)、工具版本剛好 8.19.0(`>=` 通過)。

## 對計劃連結節點的逐條判斷

- `Systems/安全證據閘`:不影響。計劃寫明兩道各判各的,這道的結果不算資安證據,也不改該閘。
- `Systems/hook信任邊界`:不影響。這道閘不引入新的信任來源;設定讀「被推那一版加基準那一版加主線追蹤版」,是同一方向。
- `Systems/room-guard`:不影響。做法比照它,且多了一點(設定與環境變數先於解提交);它的 `_rg_precheck` 只驗 `--diff` 形狀、不驗遠端舊值,計劃的對照屬實。
- `Issues/推送前其他閘的範圍在合過主線時會多算`:不影響,是補充。
- `Systems/csharp規則包`:不影響(整段貼上區塊與綁定測試不動)。
- `Systems/bound-tests-gate`:閘數寫法見第 6 條,其餘不影響。
- `Systems/pitfalls-lint-adapter`、`Systems/pitfalls-code-loop`:不影響。`_lint_spawn` 加兩個選用參數、不給時行為不變。
- `hook逾時預算`、`規格閘`、`reversibility-governance-ledger`:不影響。

## 風險類逐類回答

- **併發**:狀態檔是同一次推送裡依序讀寫,沒有同時寫。
- **效能**:沒查到新洞。
- **資源釋放**:SIGKILL 留下暫存資料夾,計劃已照實寫。
- **回滾**:沒查到新洞。
- **守衛面(安靜地沒掃卻講乾淨)**:這一輪只找到第 1 條,是真的「沒掃卻一個字都不印」,另外第 2 條有一種連帶放行的安靜情形。

最嚴重等級是 major,blocking 共 1 條(第 1 條)。
