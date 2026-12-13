severity: major

### C1 追蹤分支很多時,範圍參數太長,推送被誤判成「沒掃」而擋下
severity: major
blocking: 是
引句:「rest = _ss_remote_shas(repo_root, remote, listed, deadline) + extra」
歸因:有證據的修復回歸(修前乾淨、修後被擋;見下方兩版結果)

- **輸入**:遠端 `origin` 在本機有約 3 萬條不同指向的 `refs/remotes/origin/*`,推一條只多一筆提交的新分支。
- **路徑**:`_ss_scope` 信任追蹤分支,走到新加的 `_ss_remote_shas`,把每個追蹤分支的 40 碼逐個展開成 `--not <sha>...`。這串參數接著交給 `rev-list --parents`,沒掃那條路還會經 `--log-opts` 交給 gitleaks。
- **壞在哪**:參數總長超過 ARG_MAX,`_lens_git` 回 None,畫面說「沒掃:git 列不出要掃的提交(逾時或跑不起來)」並回離開碼 1。原因被說成逾時,實際是 E2BIG,訊息指錯方向。
- **失敗門檻**:這台 macOS 實測約 2.1 萬個 40 碼參數。Linux 單一參數上限 128KB,`--log-opts` 是一整串,推算約 3200 條就會到。⚠ Linux 我沒有環境可驗。
- **兩版結果**:
  - 修前(`e54b2e80b`)用 `--remotes=origin`:「秘密掃描:乾淨——這次要推的 1 筆提交」。
  - 修後(`9d55dc7bf`):擋下,上述訊息。
  - 重現指令:建一個 3 萬條追蹤分支的版本庫,用 `lumos secret-scan --diff 000…0..<HEAD> --push-remote origin --pushed-ref refs/heads/feat`。
- **為什麼算修復造成**:[S99] 只要求「不用 `--remotes=` 樣式」,沒要求展開成逐筆編號。作者自報「遠端追蹤分支上千條時參數長度沒實測」,測試也沒有這一格。

### C2 暫存根目錄路徑含 node_modules 時,補掃無聲回乾淨,私鑰放過
severity: minor
blocking: 否
引句:「rc, _out, err_path = _ss_spawn_wait(argv, tmp, "ml", deadline - time.monotonic(), env_edit, rss=True)」
歸因:未判定。這條補掃是修補新增的,修前沒有補掃,同案例修前也是乾淨(原有的 r1 s1 漏查)。修後只在這個環境條件下重回漏。

- **輸入**:`TMPDIR` 在路徑含 `node_modules`(或 `bower_components`)的目錄底下,而 gitleaks 的預設放行路徑是 `(?:^|/)node_modules(?:/.*)?$`。補掃用 `gitleaks dir`,比對的是完整絕對路徑(暫存目錄 + `ml/<i>/<專案路徑>`)。
- **走到哪**:`_ss_multiline` 寫出檔案後呼叫 `dir`。工具印 `scanned ~0 bytes`、`no leaks found`、rc 0、沒有錯誤行,回 `[]`。
- **實測**:同一筆「只換私鑰本體」的提交,正常 `TMPDIR` 擋下(第 1 到 22 行);`TMPDIR` 含 `node_modules` 時印「秘密掃描:乾淨」。
- **為什麼放在 minor**:觸發需要使用者環境的 `TMPDIR` 異常;系統預設的暫存路徑不會踩到。
- **補充**:放行路徑這個前提在修補前就沒被驗證。補掃子程序若固定在暫存根目錄之外的受控路徑跑,可以免掉這類路徑誤放行。

### C3 逾時測試依賴「讀檔才是第一個超時的步驟」,負載高時變紅
severity: minor
blocking: 否
引句:「raise _SsNotScanned("對命中的檔時時間用完了", timed_out=True)」
歸因:未判定。修前沒有這句訊息,我沒有在修前版本重跑該測試。

- **輸入**:`-k t_secret_scan_` 子集(449 項)在機器上同時有別的席在跑測試時,`t_secret_scan_fingerprint_batch_read` 紅了:
  - 失敗的是「S73 讀檔那一步睡 3 秒、上限 1 秒 → 沒掃、離開碼 1、訊息含「逾時」」。
  - 實際輸出是「沒掃:逾時(用了 1 秒、上限 1 秒;對命中的檔時時間用完了)」。
  - 該斷言同時要求 `"命中" not in out`,而新加的訊息自己帶「命中」二字,所以判紅。
- **原因**:`budget_sec` 設 1 秒,前面的 git 查詢就把時間用完,逾時改在 `_ss_read_blobs` 迴圈第 0 筆的新檢查觸發,沒走到測試要驗的「讀檔逾時」路徑。
- **重跑**:單獨跑該測試 `-k t_secret_scan_fingerprint_batch_read` 是 6 passed。整個子集是 449 passed、1 failed。

### 三問

1. **原問題的修復效果**
   - 我用真 gitleaks 8.30.1 逐項走過。
   - 只換私鑰本體的提交:修前乾淨、修後擋下(第 1 到 22 行、有指紋)。
   - 路徑帶中文、空白、`.ssh` 的三支檔、檔尾沒換行的私鑰:三筆全擋,沒有重複。
   - 新增的檔不補掃,單行命中不重報,提交模式已報的同一筆去重。
   - 範圍排除:團隊遠端 `team` 與 `team/old` 的測試通過。
2. **修補處的正常、錯誤與相鄰路徑**
   - 正常路徑與暫存收尾:補掃和提交模式共用 `tmp`,`finally` 裡 `rmtree`;補掃建的 `ml` 目錄在例外路徑一起收掉。
   - `_gate_event_or_warn` 拿掉外層吞例外:`_ledger_write_once` 與 `_local_ledger_append` 都自己捕 OSError 與編碼錯誤回 False,實際不會多丟例外。
   - `_lint_wait` 的記憶體輪詢:逾時回 `(None, False)`,記憶體超限回 `(None, True)`,「rss」與「逾時」分得開。
   - 相鄰路徑出問題的只有 C1。
   - 其餘檢查:
     - `_write_bytes_atomic` 的簽章與例外行為與新呼叫相容。
     - 補掃的檔名退化(`blob`)與 `realpath` 對應。
     - 合併提交計數(`--parents`)。
     - 只有合併提交時不呼叫工具。
     - `pitfalls` 的 7 條內建項都是 `with` 已關閉的誤報。
3. **新發現的同一案例在修前、修後**
   - C1:修前乾淨、修後被擋。
   - C2:修前乾淨(補掃不存在),修後在正常暫存根目錄擋下、在 `node_modules` 底下的暫存根目錄乾淨。
   - C3:修後可重現,修前版本我沒跑。

**未驗**:
- Linux 的單參數長度上限。
- 遠端追蹤分支上千條但不到兩萬條時的實際行為。
- 修前版本跑 C3 的測試。

固定席筆記:這次改動只動 `scripts/lumos` 與測試,沒有碰 `scripts/hooks/pre-push`,所以不破壞下面幾份筆記宣稱的合約。
- `bound-tests-gate`、`guard-kill`、`測試假綠形態`、`lumos-cli-read`、`lumos-cli-lifecycle` 的 ★INVARIANT★ 判不影響。
- `code-loop守衛main-direct盲區` 與 `pitfalls-code-loop` 判不影響。
- 殘留段「算不出來」:我查了差異,沒有走進殘留決策,也沒看到換編號或改字重問。

severity: major
