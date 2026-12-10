severity: major

整體判斷:文件裡教的指令大致照貼可用。我實際跑了套件稽核對照區塊(zsh、路徑含空白與中文、從子目錄下指令),印出「對照中了:warning NU1901 …」,真 repo 沒被動。gitleaks 對照區塊在含空白與中文的路徑下印出結束碼 7。文件寫的自訂連線字串規則,對我造的 5 筆連線字串抓到 4 筆,漏的一筆是 `Password = "…"` 帶引號的寫法,低嚴重度所以沒另列。資安證據閘的常數與代碼(`osv_packages`、`sarif_invocation`、`calibration_representative`、`vulndb_stale` 等)我對照 `scripts/lumos`,都對得上。gitleaks 的 SARIF 實測沒有 `invocations`,所以「gitleaks 報告登記不了」成立。主要問題在測試守不守得住,另有兩個文件面的小問題。

## g1 相依掃描的「校準樣本每次同趟重掃」與「CI 結束碼檢查」被刪,測試照綠
severity: major
blocking: 是
引句:「沒報出來,這一次對專案的掃描也不算數。」
file: `skills/csharp-idioms/security-scans.md:619`(見 patch 對應段落)、`scripts/test_lumos.py` 的 `_CSSECDOC_DEPS` 表

具體失敗情境:這兩句是設計審第二輪裁定(計劃第 220、401 行)、也是文件裡防「以為掃過、其實沒掃」的唯一手段。測試只用 `needle in sec` 檢查幾個字樣:校準樣本那條只釘「校準樣本」和「校準樣本就是這道掃描的正向對照」。把後半句整句刪掉,這兩個字樣都還在,測試照綠。同一段的「在 CI 裡,結束碼不是 0 或 1 就讓那一步失敗、把報告檔刪掉」,整句沒有任何斷言釘它(patch 裡搜「把報告檔刪掉」是 0 筆)。

重現(在臨時複本改,只帶 `-k csharp_idioms`,基準 845 passed 0 failed):
- 刪「沒報出來,這一次對專案的掃描也不算數」:`845 passed, 0 failed`
- 刪「在 CI 裡,結束碼不是 0 或 1 就讓那一步失敗、把報告檔刪掉。」:`845 passed, 0 failed`
- 對照組:刪「加 `-v` 時 `--redact` 照樣要帶」會紅(`844 passed, 1 failed`),所以測試機制本身有效,只是漏釘這兩句。

## g2 淺層 clone 補不了與 SKILL.md 本體的三條硬規則,刪了測試照綠
severity: minor
blocking: 否
引句:「印 `true` 就先 `git fetch --unshallow` 再掃;補不了就是沒檢查。」
file: `skills/csharp-idioms/security-scans.md:661`

具體失敗情境:測試只釘「淺層 clone 要先補齊,不然算沒檢查」、`--is-shallow-repository` 與 `git fetch --unshallow` 三個字樣。刪掉「補不了就是沒檢查」那半句,三個字樣都還在,測試照綠。

SKILL.md 本體的硬規則也有同樣情形:
- 「每次掃專案,同一趟把校準樣本也掃一次,沒報出來這一次不算數」
- 「指令一律帶 `--redact`」
- 「命中了先當成已經外洩、換鑰匙」

三條各刪一次都是 `845 passed, 0 failed`。`t_csharp_idioms_scan_reference_split` 只釘本體 7 條硬規則(漏了這三條)。`--redact` 這條在參考檔的 bash 區塊另有釘,所以降為 minor。

## g3 README 還把 gitleaks 列在「每個專案核可的工具」裡,跟新文件的「不要列進工具清單」衝突
severity: minor
blocking: 否
引句:「k6、gitleaks、OSV-Scanner、Semgrep、ZAP 這類工具,每個專案要用之前由使用者逐項核可安裝來源、釘版本、時間預算與准打目標。」
file: `README.md:246`(README.en.md 對應行同樣)

具體失敗情境:「安裝來源、版本、預算、准打目標」就是 `.lumos/security-tools.json` 的欄位。這份 diff 在同一段上面第 243 行才加了「gitleaks 的報告目前登記不了」。`security-scans.md` 又明講「不要把 gitleaks 列進專案的工具清單」,因為列了之後 `secrets-mgmt` 護欄會被判 `insufficient_required_evidence`。照 README 做會做出文件自己警告過的錯。`commands/10-資安護欄.md` 沒有 gitleaks 的對應警語。

## g4 OSV-Scanner 會把相依清單送到外部,文件沒講明
severity: minor
blocking: 否
引句:「OSV-Scanner 的輸出裡沒有這個時間;它預設每次連線查,所以抓取時間就是掃描當下」
file: `skills/csharp-idioms/security-scans.md:618`

具體失敗情境:文件只說「連線查」,沒說會把套件名稱、版本與生態系送去 osv.dev 查詢(osv-scanner 2.5.1 預設是線上查;`--help` 的 `--data-source` 預設 deps.dev)。內部套件名也會外送。文件只在「離線資料庫模式沒試」一句帶過,沒有提醒私有專案的套件名會出去。

## 其他查到但沒報的
- 範例金鑰:`ghp_` 假權杖是執行時用 `openssl rand` 產生的,文件裡沒有寫死的金鑰。`GHSA-xxxx` 是佔位字,`ming@example.com`、`A123456789` 是示意值。
- 範本 T2 的斷言限制(只用閘認得的 9 個斷言)、`Assert.Equal(-1, …IndexOf)` 的寫法,與 `scripts/test_quality.py` 的斷言名單一致。
- 我讀了 patch 和讀得到的真檔,但沒有編譯 C# 範例(遮罩、`StarRedactor`、T2 範本)。`Microsoft.Extensions.Compliance.Redaction` 與 `Microsoft.Extensions.Telemetry` 的 API 簽章,我沒有逐一對照官方文件。
- 圖譜鏡頭:這次沒有附固定席節點,不逐條答。我只確認文件裡的 `[[…]]` 連結(技能檔四支)都對得到真檔。

## 讀過的檔
- 三包材料:`r1-pkgA-skills.patch`(全)、`r1-pkgB-tests.patch`(大部分,含 `t_csharp_idioms_*` 全部新增函式)、`r1-pkgC-notes.patch`(只看檔案清單)。
- `scripts/lumos`:7455、9040–9060、9625–9700、10915–10935 附近。
- `skills/lumos-project-notes/commands/10-資安護欄.md`(標題與 gitleaks 搜尋)。
- `docs/lumos-toolchain-knowledge/Projects/CSharp資安第三方掃描_計劃.md`(第 93、122、220、302、329、401、407 行)。
- `skills/csharp-idioms/` 下的 `security-scans.md`、`SKILL.md`、`test-templates.md`、`checks-catalog.md`(連結檢查)。
- 實跑:`gitleaks` 8.30.1、`osv-scanner` 2.5.1、dotnet 9。實驗都在臨時目錄,已用字面指令 `rm -rf /tmp/lumos-seat-work/code-CSharp資安第三方掃描/通才資安-sonnet` 刪除。
