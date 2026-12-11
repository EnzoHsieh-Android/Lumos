severity: major

審查範圍是 r1 的正確性鏡頭,對象是 pkgA(程式)、pkgB(測試)、pkgC(筆記)三份差異。我對照計劃筆記逐條走過,又在 `/tmp` 的臨時 repo 與真實 gitleaks 流程上做了行為實驗和變異實驗。行為上沒找到會讓判定出錯的 bug,但有兩處被計劃明文承諾、被當成守衛的收尾路徑沒有測試保護。

### C1 等待工具時被中斷(含 Ctrl-C)要殺工具程序,這條路徑沒有任何測試
severity: major
blocking: 是
引句:「等的期間丟例外(含 Ctrl-C)也收;最後從登記表取消登記。」

- 位置:`scripts/lumos` 的 `_lint_wait`,`except BaseException:` 分支裡的 `_kill_proc_group(proc)`。計劃「程序清理」一節承諾 Ctrl-C 和例外也要收掉工具程序與暫存目錄。
- 重現(臨時 repo,假的 `gitleaks` 是 `sleep 40`):
  1. 用 python exec 包一層,把 SIGINT 還原成預設處理,啟動 `secret-scan`,再對它送 SIGINT。
  2. 原版:rc 130,工具程序消失。
  3. 把那行 `_kill_proc_group(proc)` 刪掉的變異版:rc 一樣是 130,但 `pgrep gitleaks` 還能看到殘留程序。原因是 `finally` 先把程序取消登記,後面的 `_lint_wt_end` 就收不到它。
- 測試缺口:變異版下 `-k t_secret_scan` 的 367 項檢查和 `-k t_lint_spawn` 的 6 項檢查全綠。`-k t_choice` 沒有跑完。現有 `t_secret_scan_sigterm_cleans_up` 走的是信號處理器,不經過這個 `except` 分支。
- 判級:程序清理屬於必須守住的守衛,而且完全沒有驗證,所以是 major。
- 補法:加一支測試,讓假工具長睡,在等待迴圈裡注入 `KeyboardInterrupt`,斷言工具程序已死。

### C2 工具階段結束後,還原 SIGHUP 的那段沒有測試
severity: minor
blocking: 否
引句:「進來時接了 SIGHUP 才還原(還原成進來之前的樣子)」

- 位置:`scripts/lumos` 的 `_lint_wt_end` 還原 `hup_prev` 的那段。⚠ 交給編排者斟酌。
- 重現:`probe_hup.py` 依序呼叫 `_lint_wt_begin(abort_msg=...)`、`_lint_wt_end()`,再對自己送 SIGHUP。
  - 原版:處理器回到預設,rc 129。
  - 刪掉還原的變異版:處理器還留著,印出「沒檢查到:被中止(收到 SIGTERM…)」後 rc 3。推送前掛鉤把 rc 3 當「沒檢查」放行,所以這個窗口內的推送會被放過。
- 測試缺口:變異版下 `t_secret_scan_sigterm_cleans_up`(8 項)和 `t_lint_spawn_stderr_and_env_optional`(6 項)都綠。
- 降成 minor 的理由:窗口只在指紋計算與列印階段。終端真的掛掉時,git 本身也會一起死。

### C3 沒有測試守住「nohup 時不接管 SIGHUP」
severity: minor
blocking: 否
引句:「進來時接了 SIGHUP 才還原(還原成進來之前的樣子)」

- 位置:`signal.getsignal(SIGHUP) is not signal.SIG_IGN` 這個判斷,屬於 C2 同一家族。
- 變異:拿掉判斷後,`t_secret_scan_sigterm_cleans_up`(8 項)仍綠,所以 nohup 下不被 SIGHUP 殺掉的行為沒有測試保護。
- 補法:補一支「進來時 SIGHUP 是 SIG_IGN,出去時仍是 SIG_IGN」的測試,可以和 C2 的測試合併。

### C4 「行號超出檔案」不給指紋的分支沒有測試
severity: minor
blocking: 否
引句:「算不出指紋:行號超出檔案;不能逐筆放行,出路是改寫掉或這一次整道略過」

- 重現:假工具回報 `密鑰 檔.txt` 第 99 行,但該檔不到 99 行。
  - 原版:輸出「算不出指紋:行號超出檔案…」,不給 lint-waive 指令。
  - 把 `<= len(lines)` 邊界拿掉的變異版:照樣算出 `secret:9ccd6740422f2c62`,並印出 lint-waive 指令。
- 測試缺口:`t_secret_scan_key_stable_and_content_bound`、`t_secret_scan_many_hits_capped`、`t_secret_scan_fingerprint_batch_read` 在變異版下全綠。
- 判級:真實的 gitleaks 不會回報超出檔案的行號,所以是 minor。⚠ 我只跑了這三支測試,沒有 grep 整個測試檔確認有沒有別的測試覆蓋。

### 其他確認過的事
- **邊界輸入**
  - 檔名含中文、空白、換行、引號、冒號、Tab 都能算出指紋。
  - linked worktree 搭配 `GIT_DIR` 正常。
  - 提交計數對照真實工具:空檔、只改權限、symlink、二進位、改名、merge、只動 lock 檔、只動 node_modules、gitlink 都一致。3000 筆提交耗時 1.9 秒。
- **設定與環境**
  - 40 種 git config 組合,加 `log.diffMerges`,結果都不變。
  - 除了 `GITLEAKS_CONFIG` 以外的 `GITLEAKS_*` 環境變數,真實工具不理會。
  - 受追蹤的設定檔讀的是 git 物件。
- **信號與清理**
  - SIGTERM 得 rc 143,SIGHUP 得 rc 129,SIGINT 得 rc 130。三種情況工具程序都被殺,暫存目錄都被刪。
- **放行與預算**
  - waive 重複執行是冪等的,`--ack --all` 會略過 `secret:`。
  - 多個 ref 之間共用狀態正常。
  - 300 秒總預算在大型歷史上逾時,印「沒掃:逾時」,與設計一致。
- **工具壞掉的情況**:壞掉的 gitleaks 走「讀不出版本」,印「沒檢查」,rc 3。這與筆記的「版本讀不出 → 沒檢查」一致,不算發現。只是訊息稍微誤導。
- **變異驗證**:下面幾項被測試抓到。
  - 抓到:推送與抓取網址不同的信任判斷、`timed_out` 狀態、空 blob、三版設定取最嚴、`_GOV_LOCAL_PAIRS`、`--ack --all` 略過 secret、掛掛鉤的中止、off-by-one(由 `zero_scanned` 測試抓到)、可用預算 ≤0、放寬 ≥。
  - 沒抓到:除了 C1 到 C4,`q_ts_regex`(時間前綴規則)的完整變異沒有跑完。單位數小時的 ERR 案例由 `t_secret_scan_zero_scanned_is_not_clean` 覆蓋,所以原則上有測試。

### 實作陷阱清單
- 內建清單有 6 筆「檔案 handle 有沒有 with/確定 close?」,位置在 `scripts/lumos` 的 47599、59382、59468、59491、59514、59859 行。逐筆看過,都用了 `with` 或有 `finally` 關檔,全是誤報。
- 4300 筆 `lint:ruff` 是原有的底噪。

### 知識圖譜鏡頭
- 固定席位筆記(bound-tests-gate、guard-kill、測試假綠形態、lumos-cli-read、lumos-cli-lifecycle、pre-push 事故)這次差異都沒實質牽連。
- 「殘餘」那段無法計算,我沒有走 residual-index。

### 計劃條款鏡頭
- 對照的條款:範圍計算(`tip --not --remotes` 加信任降級)、工具輸出判讀(去色碼、去時間前綴、`N commits scanned`)、擋與放的判定、結束碼(0/1/2/3/≥128)、信號、時間預算。
- 程式行為與條款一致,沒找到行為 bug。
- 唯一缺口是 C1 到 C4:計劃承諾了收尾與信號行為,測試沒有鎖住。

### 清理
我的臨時目錄由編排者執行 `rm -rf /tmp/lumos-seat-work/code-秘密掃描與套件弱點接進推送前/正確性-sonnet` 刪除。我沒有碰 repo 根目錄,也沒有 commit 或 push。

最高等級:major(C1)
