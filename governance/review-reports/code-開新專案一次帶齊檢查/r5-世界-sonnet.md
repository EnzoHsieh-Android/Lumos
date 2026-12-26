severity: major

### 1 不帶記號的 UTF-16 與非圖片二進位檔被當成「固定抓不到的圖片」,那一列照樣打勾
severity: major
blocking: 是
依據:
- TruffleHog 的 UTF-16 解碼器不靠開頭記號,靠 NUL 位元組的位置認:`if r := rune(binary.LittleEndian.Uint16(b[i:])); b[i+1] == 0 && utf8.ValidRune(r)`(https://raw.githubusercontent.com/trufflesecurity/trufflehog/main/pkg/decoders/utf16.go)。所以業界有便宜的辦法分出「沒帶記號的 UTF-16」。
- SARIF 2.1.0 §3.20.21:「A SARIF consumer SHALL NOT assume that a failed run contains a complete set of analysis results.」(https://docs.oasis-open.org/sarif/sarif/v2.1.0/errata01/os/sarif-v2.1.0-errata01-os-complete.html)

引句:「unseen = len(u16) + len(unread)」

歸因:有證據的原有漏查。掃描器本來就看不到;這次修補把它歸成固定盲點,並印出與行為不符的說明。

重現(暫存 repo,`secret_scan.gate=block`):
- 提交一支 UTF-16LE、不帶開頭記號的 `u16nobom.ps1`,內容是 `$token = "ghp_…36 個隨機字元"`。
- 跑 `lumos secret-scan --diff 前一筆..HEAD`,結果印「秘密掃描:乾淨」,rc=0,另提醒這支檔含 NUL、看不到。
- `--json` 回 `{"utf16": 0, "nul": 1, "unread": 0, …}`。
- 照程式碼,`_ss_fingerprints` 只有開頭是 `FF FE` 或 `FE FF` 才算 `utf16`,其餘含 NUL 的都進 `nul`。
- 推送時記進帳的是 `len(u16)+len(unread)` = 0,總表會照樣列「已生效」。這一步是讀碼推得,手動模式不寫帳,我沒有跑推送。

問題有兩層:
- `scripts/new_project.py` 的「抓不到」寫「UTF-16 編碼或太大的檔看不到內容,那次會退回還沒驗到」。對不帶記號的 UTF-16,這句是錯的。
- `nul` 這一類不只圖片,keystore、p12、zip、jar、sqlite 這類含 NUL 的檔也在裡面。「抓不到」只提「放在圖片裡的」。這些檔也不是「每個專案每次都有」,而是這次推送才遇到的。

這違反使用者的底線「判不出要明講,不當成通過」。

### 2 合併提交的解衝突內容不是躲不掉的盲點,git 有現成旗標,這份修補卻讓有合併的推送照樣打勾
severity: minor
blocking: 否
依據:
- git-log 文件:「unless one of `--diff-merges` variants … is explicitly given, merge commits will not show a diff, even if a diff format like `--patch` is selected」。
- 同一份文件對 `--remerge-diff`:「Produce remerge-diff output for merge commits.」(https://git-scm.com/docs/git-log)
- gitleaks 預設只跑 `git log -p -U0`,可以用 `log-opts` 加旗標(https://raw.githubusercontent.com/gitleaks/gitleaks/master/sources/git.go)。

引句:「每個專案每次都有的(圖片、合併解衝突的內容)算進去的話那一列永遠打不了勾」

歸因:有證據的原有漏查。原本就沒掃;這次修補明文把它定為固定盲點。

重現(gitleaks 8.30.1):
- 做一個有衝突的合併,解衝突時寫進一個 `ghp_` 權杖。
- `--log-opts="-1 HEAD"` 的結果是「0 commits scanned / no leaks found」。
- `--log-opts="--remerge-diff -1 HEAD"` 抓到 1 筆 `github-pat`。

「每次都有」這個理由也不成立。合併不是每次推送都有,而且閘本來就數得出這次有幾筆(`merges`),還會印「這 N 筆沒掃」。

可行的做法:
- `scripts/lumos` 在筆記家那一段已經用 `show --remerge-diff`,也處理了自訂合併驅動器與 git 2.36 以前的版本,可以沿用。
- 不想改掃描範圍的話,至少只把「remerge-diff 非空、或判不了」的合併算進 `undecided`。乾淨的合併不算,那一列就不會永遠打不了勾。
- 章魚合併(三個以上上一版)git 不做 remerge-diff,要另外算沒查到。

### 對照結果(沒有發現缺陷的部分)
- **① 沒寫欄位當沒查完:方向對。** SARIF §3.20.14 要求執行紀錄一定要有 `executionSuccessful`;§3.20.21 說有 error 級通知就算那次執行失敗。這比 GitHub 必要檢查嚴,GitHub 把略過算成功:「Successful check statuses are `success`, `skipped`, and `neutral`」(https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/collaborating-on-repositories-with-code-quality-features/troubleshooting-required-status-checks)。
- **② 新增告警只報不擋也留一筆:方向對。** 沒看到業界的相反做法。
- **③ 圖片:** 當固定盲點可以接受,gitleaks 本身就「skip non-archive binary files」。問題在範圍不只圖片,見第 1 條。
- **④ 判定擋下卻說不出種類就當當掉:方向對。** 對得上 SARIF 的「失敗的執行不可當成完整結果」。
- **查的範圍:** CodeQL 與 Semgrep 的「跳過檔」只搜了一次(詞:Semgrep CodeQL skipped files partially analyzed exit status),沒拿到可逐字引的官方原文,所以沒有用它當依據。

### 建議(不算發現)
- 第 1 條的便宜修法:含 NUL 的檔,如果 NUL 大多落在奇數位或偶數位,就併進 `u16`。其餘的用圖片與字型副檔名白名單當固定盲點,白名單以外算沒查到。
- 如果不改判定,至少把「抓不到」改成「含 NUL 的檔(圖片、壓縮檔、金鑰庫、不帶記號的 UTF-16)」,讓說明跟行為一致。

暫存目錄 `/tmp/lumos-seat-work/code-開新專案一次帶齊檢查/世界-sonnet` 已刪。repo 沒有改動,沒有跑測試套件。

相關檔案:
- `/Users/enzo/orca/workspaces/lumos-toolchain/new-project-setup/scripts/lumos`(`_ss_fingerprints`、`_ss_scan`)
- `/Users/enzo/orca/workspaces/lumos-toolchain/new-project-setup/scripts/new_project.py`(秘密掃描那一列)
