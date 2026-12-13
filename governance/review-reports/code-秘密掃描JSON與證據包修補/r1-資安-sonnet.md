severity: major

**①提示注入**:已看,無。證據包寫入檔名都有 200 字截斷,顯示時過名字出口(`_lens_evidence_name`)。指示句在注入框外。`commit` 與 `fingerprint` 根本不印進派工詞。

**②讀寫與執行越界**:有 1 條 minor。
- `_review_reports_write` 共用寫入有 `resolve().relative_to(root)` 檢查,行為跟原本一致。
- `_repo_walk_lstat` 把 ENAMETOOLONG 當不存在。那種路徑建不出來,後面的寫入會失敗,不構成越界。
- `evidence_pack.gate` 改讀分岔點那一版,走 `git show --no-textconv <sha>:<path>`。被審分支換成捷徑、刪檔或改壞格式,最多讓開關落回預設 on 並警告,證據包段不會消失。
- `preexec_fn` 只多做 `SIG_UNBLOCK`,沒有多繼承別的東西。
- `hits` 只有五欄,沒有秘密原文。

**③非刻意繞過守衛**:有 1 條 major、1 條 minor。

### F1 JSON 模式丟掉「看不到」的警示,UTF-16、二進位、過大的檔與合併提交都被記成「有檢查,乾淨」
severity: major
blocking: 是
引句:「ctx["status"], ctx["groups"] = "scanned", groups」
攻擊路徑:
- 誰:使用者本人或照常操作的 AI。
- 從哪裡:提交一支 UTF-16 編碼的檔,例如 Windows PowerShell 的 `>` 預設輸出 UTF-16。含 NUL 的二進位檔、超過單檔上限的檔、合併解衝突的內容也一樣。接著跑 `lumos evidence-pack` 或 `secret-scan --json`。
- 送什麼:含真金鑰、但 gitleaks 看不到的內容。
- 拿到什麼:`_ss_scan` 把人讀輸出裡的 `tails`(UTF-16、NUL、太大沒看、合併提交沒掃)和 `merge_line` 全部丟掉,JSON 只剩 `scanned`。`_evidence_secret_source` 因此記「有檢查」,detail 寫「掃完,0 筆命中」。派工詞的來源狀態列也不會出現「資安沒掃到」。這跟 S18「沒掃不寫成乾淨」的設計目的相反。審查席是這個證據包的消費者,它會被告知「已掃過、乾淨」,而推送閘的人讀輸出至少還會講「看不到」。
file:line:`scripts/lumos` 的 `_ss_scan` 內 `tails = [...]` 那段(約 62192 行)。`_evidence_secret_source` 在 `status in ("scanned","nothing")` 時一律 `state: "checked"`。`nothing` 對「只有合併提交」也成立,見該處註解「--json 只有狀態」。
重現:本機有 gitleaks 8.30.1,在臨時 repo 開 `secret_scan.gate=block`,提交一支用 `.encode("utf-16")` 寫的 `aws_access_key_id = AKIA…` 檔。
```
$ lumos secret-scan --repo $D --diff $B..HEAD~1 --json
{"status": "scanned", "hits": []}                      rc=0
$ lumos secret-scan --repo $D --diff $B..HEAD~1
提醒:這 1 支檔是 UTF-16 編碼,秘密掃描看不到裡面的字;裡面有金鑰的話這道閘不會講話:env16.txt
```
同一個範圍多提交一支 UTF-8 的同內容檔後,JSON 命中該檔,這證明工具本身有效。另外確認 JSON 的 hits 只有 `rule`、`file`、`line`、`commit`、`fingerprint`,沒有原文。
建議:JSON 加欄位(例如 `blind` 或 `partial`),證據包在 `u16`、`nul`、`unread` 或 `merges` 非空時記「部分沒檢查」並列筆數。合併提交的 `nothing` 也不要記成有檢查。

### F2 已放行(waived)的命中在 JSON 與證據包裡完全消失,連筆數都沒有
severity: minor
blocking: 否
引句:「groups = _ss_group(hits, {} if wv_err else waivers)」
攻擊路徑:
- 誰:被審分支的作者(AI),照常操作。
- 從哪裡:`lumos lint-waive <指紋>`,放行檔 `.lumos/lint-waivers.json` 從工作樹讀。
- 送什麼:對一筆真命中放行。
- 拿到什麼:`ctx["groups"]` 只有未放行的,`hits` 為空,證據包記「有檢查,0 筆命中」。人讀模式有 `"waived": len(hits)` 與「AI 放的、還沒人看過」的提醒(`_ss_ai_note`),JSON 靜音後都沒了。新增告警閘那一源(S7)就有「另有 N 筆已放行」,秘密來源沒對齊。推送閘本身同樣放行,所以這是證據包的可見性縮水,不是新增繞過。
file:line:`scripts/lumos` 的 `_ss_scan` 內 `_ss_group(hits, …)`(約 62187 行),以及 `_evidence_secret_source` 的 `detail`。
重現:未實跑,程式讀取可見。

### F3 證據包提交進 git 的指紋是未加鹽的 SHA-256 前 64 位元,輸入含秘密那一行
severity: minor
blocking: 否
引句:「return _SS_WAIVE_PREFIX + h.hexdigest()[:16]」
攻擊路徑(推論):
- 誰:拿到公開 repo 的人。
- 從哪裡:讀 `governance/review-reports/*/rN-evidence.json`。
- 送什麼:對低熵秘密離線猜行內容,雜湊式為 `rule\0path\0命中行\0`,規則與路徑都在同一筆裡。
- 拿到什麼:低熵、格式可猜的秘密(短密碼、PIN)可能被還原。長隨機 token 不受影響。
- 備註:規格 S17 明列指紋為允許欄位,放行檔早就存同一種指紋,所以只是縱深。
file:line:`scripts/lumos` 的 `_ss_fp`(約 61283 行)。
重現:無。

### 其他
- 錨點基準檔 `governance/anchor-baseline.json` 的 test_lumos.py 雜湊更新,簽章欄寫的是「AI 代簽、待人複核」,引授權原話。這屬於刻意的簽章,範圍外,不報。
- 測試檔的新增沒有看起來真能用的憑證、`shell=True` 或寫到 repo 外的路徑。

### 看過的檔(凍結 patch 內全部)
- `scripts/lumos` 的所有 hunk:`_lint_spawn`、`_lint_spawn_preexec`、secret-scan 的 `_SS_QUIET` 與 `_ss_json_run`、`_ss_scan`、證據包的來源、二分截斷、`_evidence_pack_config`、`_review_reports_write`、`_repo_walk_lstat`、`_spec_freeze_*`。
- `scripts/test_lumos.py`,逐條看過新增測試,重點讀 `_SPAWN_MASK_CHILD` 與閘讀分岔點兩組。
- `skills/lumos-design-loop/templates.md`
- `governance/anchor-baseline.json`
- `Systems/證據包.md`、`Systems/secret-scan.md`
- 計劃與工單兩篇,都是筆記。

最高嚴重度:major。F1 已用真 gitleaks 實跑重現。
