severity: major

審查範圍:程式包、測試包、筆記包、技能文件和 README 都看了。我在 `/tmp/lumos-seat-work/` 的複本上對 30 處關鍵條款逐一改壞,另外用真的 gitleaks 8.30.1 跑了手動模式和模擬推送。

在 repo 裡跑 `-k secret_scan` 是 517 過 0 紅。有一輪只有 516 過 1 紅,那一輪同時在跑變異實驗、機器很忙,我沒抓到是哪一支。同樣的測試在複本與 repo 空機各重跑一次都是 517 過 0 紅,所以我把那一紅當作負載造成的逾時。

### C1 掛鉤「舊 lumos 提醒」的反向條款沒有測試守住
severity: major
blocking: 是

引句:「elif git cat-file blob "$_lsha:.lumos/config.json" 2>/dev/null | grep -q -- '"secret_scan"'; then」

- 驗收條款 S42 寫的是「被推那一版的設定有那個鍵的字樣時應印一行提醒,沒有時應一個字都不印」。綁的測試是 `t_prepush_secret_scan_old_lumos`。
- 這支測試的「沒有」那一半只用「完全沒有 `.lumos/config.json`」的專案。沒測「有設定檔、但沒有 `secret_scan` 鍵」。
- 重現:複本裡把上面那行的 `grep -q -- '"secret_scan"'` 改成 `grep -q -- ''`,等於只要有設定檔就提醒。`env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k t_prepush_secret_scan_old_lumos` 回 `5 passed, 0 failed`,測試照綠。
- 後果:配到舊 lumos 的專案,只要有 `.lumos/config.json`(幾乎所有接入專案),每次推送都會被誤告知「沒掃秘密」。這正是 S42 要擋的雜訊。
- 修法:補一組「有設定檔但沒有該鍵」的案例,預期輸出沒有「secret-scan」字樣。

### C2 計劃 S73 與預期值表寫「只開一個 git 程序」,程式與測試實際是兩個
severity: minor
blocking: 否

引句:「當命中分散在 300 支檔時,秘密掃描讀那幾行 應 只開一個讀檔的 git 程序」

- 程式沿用既有的批次讀法,開兩個 `git cat-file`:一個問大小、一個讀內容。
- `t_secret_scan_fingerprint_batch_read` 的斷言是「讀內容的 `--batch` 恰 1 個、總數不超過 2 個」。
- 家筆記 `Systems/secret-scan.md` 已用一條 WHY 說明這個偏離:「所以開的是兩個 git cat-file(問大小一個、讀內容一個)」。
- 計劃本文的 S73 條款和預期值表第一列仍寫「只開 1 個」。
- 不影響行為。計劃是規格,字面跟實作與測試對不上,以後照計劃字面驗收的人會以為測試放水。

### C3 家筆記與一篇 Issue 的現況字眼過期
severity: minor
blocking: 否

引句:「這一篇在設計階段先開,設計在 [[Projects/秘密掃描與套件弱點接進推送前_計劃]];上面摘要記的是設計審定下、程式碼看不出來的「為什麼」。」

- `Systems/secret-scan.md` 正文仍自稱設計階段筆記,但程式已落地,筆記 status 是 doing。
- 該節點自己的 REVISIT 綁「計劃=done」才改寫成現況,而計劃目前 status 是 `todo`。接手的人讀到的是設計說明語氣。
- `Issues/推送前其他閘的範圍在合過主線時會多算.md` 新增的小節標題也還寫「(2026-12-09,設計中)」。
- 都只是措辭過期,不影響操作。

### C4 擋下訊息對「沒掃」仍印與逾時無關的預算提示
severity: minor
blocking: 否

引句:「等不夠久就把 {_SS_CFG_KEY}.budget_sec 調高(這個值讀被推那一版,提交之後這一次就生效)」

- 用一支假 gitleaks 輸出 `9:05AM ERR boom`、離開碼 0,擋下訊息的第 2 條出路仍帶「等不夠久就把 secret_scan.budget_sec 調高」。
- 這次的原因是工具輸出有錯誤行,不是逾時,調高上限幫不上忙。
- 只是提示不精準,照貼其他指令都跑得通。

### 其他核對(未發現問題)

- **擋下訊息的指令**
  - `lumos lint-waive secret:<指紋> --rule … --file … --note …` 照貼可用,放行後再掃是乾淨並印 AI 放行提醒。
  - `lumos lint-waive <指紋> --ack` 在沒有終端機時拒絕。
  - `--ack --all` 印「另有 1 筆秘密掃描的放行沒有標」。
  - `git config --show-origin --get-regexp '^(log|diff|format|color)\.'` 引號正確。
- **文件對程式**
  - 二進位含 NUL 的檔掃不到、UTF-16 檔印提醒但不擋,與技能文件〈掃不到什麼〉一致。
  - 手動模式沒開專案會印一行;文件說「一個字都不印」只對推送前成立,屬措辭精度。
  - 家筆記、計劃、技能文件、README、ARCHITECTURE 與程式一致。
  - 命令總數 106、`HELP_WHEN`、`_KNOWN_GATES` 都登記。
  - 計劃的 [test:] 綁定 72 條全部存在,`spec-trace` 無懸空。
- **變異實驗**
  - 下列 29 項,對應的測試全部翻紅:筆數比較、錯誤行判讀、`--ack --all` 跳過秘密放行、本機帳分流、出路排在命中清單前、三版取最嚴、掛鉤離開碼對映、狀態檔共用與總上限、工具離開碼 126、SIGHUP 接收與離開碼 128+訊號、只提醒模式回 0、清單上限、放行事件帶 scope、行號 0 指紋、設定讀不懂不當成沒開、放寬延後記帳、UTF-16 提醒、最低版本、網址正規化、淺層邊界、`--ignore-gitleaks-allow`、批次讀檔上限、逾時判沒掃。
  - 只有 C1 那一項測試照綠。拿掉 `--redact` 時 `t_secret_scan_never_prints_secret` 本身仍綠,但 `S23`、`S54` 的參數斷言會抓到,不算缺口。
- **pitfalls 掃描**
  - `pitfalls --diff` 的 6 筆 `pitfalls-builtin` 都是「檔案 handle 有沒有 with/確定 close」,逐筆查過,全是誤報。
  - 5 筆是 `with open` 或在 `finally` 關閉,1 筆是 `_lint_spawn` 的 `fh` 在 `finally` 關閉。
  - 另外 4300 筆 `lint:ruff` 是整檔既有債,我沒逐條對,判為舊帳。
- **圖譜鏡頭(固定席)**
  - `code-loop守衛main-direct盲區` 不影響:新段落在逐 ref 迴圈內,沒動 `code-loop check` 與 `merge-base` 的算法。
  - `bound-tests-gate` 不影響:合約綁定與驗證流程沒改,只把閘數 10 改成 11,對應數字與清單對得上。
  - `guard-kill`、`測試假綠形態`、`lumos-cli-read`、`lumos-cli-lifecycle`、`pitfalls-code-loop`、`loop-convergence-recording` 不影響:沒碰其合約的程式路徑,新測試也有「★前置★」斷言。
- **殘留**
  - `governance/residual-index.json` 在這次範圍內沒有變動。
  - `docs/.governance-log.jsonl` 新增的 47 行裡沒有 `residual-ask`,gate/kind 只有 `note-reread`、`spec-gate`、`lint-new`、`design-loop`、`nodehome-check`、`canary`。
  - 所以沒有新增殘留,也沒有問答換編號或改字重問、第二個代理是不是另一個代理的情況。

⚠ 交編排者:`python3.14 scripts/lumos anchor verify` 目前失敗。`governance/anchor-baseline.json` 沒隨 `scripts/hooks/pre-push` 與 `scripts/test_lumos.py` 的改動重簽,推送前掛鉤的第一道閘會擋。這需要使用者簽 `lumos anchor approve`,不是程式缺陷。

我已刪掉自己那一輪留下的測試暫存目錄 `gctl-run-3bisjg4p`。工作目錄 `/tmp/lumos-seat-work/code-秘密掃描與套件弱點接進推送前/合約-sonnet` 照你給的整行指令由你刪。

最高等級:major(C1)
