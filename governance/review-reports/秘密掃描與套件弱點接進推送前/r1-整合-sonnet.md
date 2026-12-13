severity: major

我讀完整份 snapshot 與 r1-preflight,並對主線 `scripts/lumos`、`scripts/hooks/pre-push`、停止掛鉤、`.github/workflows/ci.yml` 逐處查證。gitleaks 8.30.1、osv-scanner 2.5.1 在本機實跑過,臨時目錄已刪。

## 逐節結論

- 〈摘要〉〈白話〉〈為什麼〉〈用詞〉〈要人裁〉:已讀,無 finding。
- 〈實測〉表:我重跑了範圍掃描、`GIT_DIR` 加空資料夾、`--not --remotes=origin`。結果與計劃一致。
- 範圍 1 到 6、〈每樣接在哪一道〉〈沒裝、沒掃時怎麼講〉〈驗收條款〉〈回退〉:有 finding,見下。

## 計劃連結節點是否受影響

- `Systems/安全證據閘`:不影響。它只在登記護欄時判報告,這份計劃不改它。README 說「gitleaks 報告登記不了」仍然成立。
- `Systems/hook信任邊界`:不影響其逐字複本守衛。這份計劃不動 `_clean_path_env` 與 `_trusted_lumos`。
- `Systems/回合結束寫法檢查`:有影響。它的 RULE 被這份計劃繞過,見 F9。
- `Systems/pitfalls-lint-adapter`:依賴層的兩個行為宣稱與程式不符,見 F3、F4。
- `Systems/pitfalls-code-loop`:新增擋下種類要同步的點比計劃寫的多,見 F7。
- `Systems/bound-tests-gate`:INVARIANT 的合約測試不受影響,因為秘密掃描不走受波及合約測試。它管的 `pre-push` 與 CI 有 F1、F5、F7。
- `Systems/csharp規則包`:A 計劃釘死的測試與 WHY 會被範圍 6 打紅,見 F8。

## Findings

### F1 CI 的全零起點與不存在的 `BEFORE` 會被判「沒掃」而擋

- 計劃段落:範圍 1 提交範圍模式第 1 步、範圍 3〈CI〉、S3。
- 問題:第 1 步規定起點或終點提交不存在就判「沒掃」,而「沒掃」會擋。範圍 3 說 CI 掃「推送前舊值到新提交」。這一道照安全證據的樣子排在所有放行早退之前,所以拿到的是原始範圍。
- 撞牆步驟:消費專案開 `secret_scan.gate=block`,CI 跑 `code-loop check --diff "$BEFORE..$SHA"`。新分支首推時 `$BEFORE` 是全零,強推時 `$BEFORE` 可能已不在本地。兩種情況都會判「沒掃」,CI 變紅。
- 佐證:
  - file: `.github/workflows/ci.yml:320-322`。`[ -n "$BEFORE" ] || BEFORE=0000…`,然後直接傳進 `--diff`。
  - file: `scripts/lumos:91175` 起的 `_codeloop_guard_verdict`。全零起點換成真起點的 `_lens_push_base` 發生在安全證據與 e2e 兩步之後。
  - 計劃的 S3 與預期值表沒有 CI 全零起點這一列。
- 引句:「用 git 確認起點與終點兩個提交都存在」
- blocking: 是。照字面實作,每次新分支推送在 CI 都會誤擋,而且沒有測試抓得到。
severity: major

### F2 專案只開秘密掃描、沒宣告 ast-grep 時,每回合結束印假的「沒檢查到」

- 計劃段落:範圍 2。
- 問題:預篩改成 `config.json` 有 `secret_scan` 就往下走。計劃只寫了先叫 `secret-scan`、再叫「原本的寫法檢查」,沒寫沒宣告 ast-grep 時要跳過後者。
- 撞牆步驟:C# 專案只開秘密掃描,`.lumos/lint.json` 不在 HEAD。每回合結束都會多開一次 `lint-new --worktree`,並在標準錯誤印一行「這回合沒檢查到(宣告檔不乾淨:.lumos/lint.json 不在 HEAD 裡…),不擋」。
- 佐證:
  - 我在臨時 repo 實跑 `lint-new --worktree --since 0 --json`。回傳 `not-checked`、`unchecked_kind: deliberate`、reason「宣告檔不乾淨:.lumos/lint.json 不在 HEAD 裡」。
  - file: `scripts/lumos:46322` 的 `_lint_wt_unready`。
  - file: `scripts/hooks/claude/stop-lint-hook.py:440` 與 `:190`。`lint-new` 無條件呼叫,預篩只看 ast-grep。
- 引句:「沒檢查、沒掃(只報模式時)、關掉:在掛鉤的錯誤輸出各印一行,不擋。」
- blocking: 是。第一個接入的消費專案(C#)就會遇到,S11 與 S25 都不涵蓋。
severity: major

### F3 S16「命令輸出的最後一行」在依賴層走不通

- 計劃段落:範圍 4〈沒網路、工具回錯、沒裝〉、S16。
- 問題:計劃說原因帶命令輸出最後一行,「整專案命令已有同樣做法」。這個做法只存在整專案那條路徑。依賴層命令走的是檔案命令的路徑,輸出被丟掉。
- 撞牆步驟:`osv-sarif` 回離開碼 2 並印「沒有鎖檔可掃」,閘只會記成通用的「這條命令跑不出可解析的結果(工具沒裝/逾時/拉不到規則)」。S16 要求的字串出不來。
- 佐證:
  - file: `scripts/lumos:47504`。shell 模式 `stdout=DEVNULL, stderr=DEVNULL`。
  - file: `scripts/lumos:47645` 的 `_lint_run_and_parse`。成功與否只看 SARIF 內容,「rc≠0 不算失敗」,`fail_info` 只有 too_long 與 unresolved。
  - file: `scripts/lumos:48799` 的 `_lint_project_tail` 只供整專案路徑用。
- 引句:「原因帶命令輸出的最後一行,整專案命令已有同樣做法」
- blocking: 是。實作者要新增輸出捕捉的管線,計劃沒列、也沒算進範圍。
severity: major

### F4 「第一次開鎖檔記成沒檢查」與主線行為相反

- 計劃段落:〈實務隱患〉「第一次開鎖檔」。
- 問題:計劃說改動前那版沒有鎖檔,那邊跑不出報告,整條命令記成沒檢查。實際上改動前那版沒有檔時,該邊被靜默略過,不算失敗。
- 撞牆步驟:新增鎖檔的那次推送,改動前一邊的告警清單是空的,現在那邊所有既有弱點都變成「新增」。
  - 依賴層是只報時,會洗出一大串提醒(列 20 筆加「還有 N 筆」)。
  - 沒設只報時,會擋下首次開鎖檔的推送。
- 佐證:file: `scripts/lumos:49068` 起的 `_lint_new_run_one`。`targets` 為空就 `continue`,`got["base"]` 維持空清單,`ok` 不變。新增檔的 `base_path` 在 `_lint_new_changed_files` 是 `None`,抽不進 base 快照。
- 引句:「那一次推送改動前那一版沒有鎖檔,那一邊跑不出報告,整條命令記成沒檢查」
- blocking: 是。計劃的預期行為是錯的,條款也沒有對應案例。
severity: major

### F5 tag 路徑沒說秘密掃描接進哪個旗標,而現有路徑的離開碼語意跟計劃衝突

- 計劃段落:範圍 3〈推 tag〉、離開碼定義、S26。
- 問題:tag 路徑只有一行 `--security-only`,而且「任何非 0 都當擋下」。計劃定義離開碼 3 是「沒檢查、不擋」。
  - 若併進 `--security-only`:tag 推送時工具沒裝就會被擋,與計劃矛盾。CI 的 `security_tag` 工作與 doctor 的檢查字樣也會跟著變語意。
  - 若另開旗標:要另做舊版探測,tag 路徑目前的「同提交只判一次」去重也沒涵蓋它。
- 佐證:
  - file: `scripts/hooks/pre-push:714-745`。
  - file: `scripts/lumos:69077`。doctor 要求 CI 檔含 `code-loop check --security-only`。
  - file: `.github/workflows/ci.yml:42`。
- 引句:「推 tag 時掛鉤現在只叫安全證據那一道,這裡加叫秘密掃描」
- blocking: 是。兩種實作都會踩到計劃沒講的契約。
severity: major

### F6 在「連工具輸出都是彩色字」的前提下,計劃沒有寫解析方式

- 計劃段落:範圍 1 提交範圍模式第 4 步、「固定帶」旗標清單。
- 問題:筆數與錯誤行在標準錯誤,標準輸出是空的。這是計劃自己說「新函式把標準輸出與錯誤輸出收進暫存檔」的原因。
  - 即使重導向到檔案、設 `FORCE_COLOR` 或 `CLICOLOR_FORCE`,輸出照樣帶 ANSI 色碼。
  - 旗標清單沒有 `--no-color`,也沒寫剝色碼。「輸出有錯誤行」要靠 ERR 層級辨認,沒有色碼處理就不穩。
- 佐證:實跑 gitleaks 8.30.1,`cat -v` 看到 `^[[32mINF^[[0m ^[[1m2 commits scanned.^[[0m`。`--no-color` 旗標存在。
- blocking: 否。實作者測試時會發現,但計劃沒有條款釘住。
severity: minor

### F7 新增擋下種類要同步的點,計劃只講了一半

- 計劃段落:範圍 3。
- 問題:新增 `secret_scan` 這個 reason_kind,要同時改:
  - `scripts/lumos:91117` 的 `_codeloop_kg_finish` 明細鍵清單。
  - `scripts/lumos:92034` 的 `_cl_say_block` 分派。
  - `pre-push` 的 `pp_cl_reason` 對照表。
  - `t_prepush_cl_reason_table_matches_lumos` 釘死的 `_PPC_KIND_SENTENCES`。
  - `pre-push` 擋下時印的逃生路文案。
  - `_cl_ok_forward_re`。
  - `--json` 的明細區塊。
- 現況:計劃只寫了最後兩項。漏掉的五項裡,`pre-push` 與 `test_lumos.py` 是簽名檔,要重簽。
- blocking: 否。測試會抓到,只是計劃的落地順序與工作量低估。
severity: minor

### F8 範圍 6 沒列要同步改 A 計劃釘死的測試與節點行

- 計劃段落:範圍 6。
- 問題:
  - `t_csharp_idioms_secret_scan_howto` 斷言掃描參考檔「恰好一個含 `git clone` 的對照區塊」,還逐道釘防呆。範圍 6 把區塊換成指令,這支測試必紅。
  - `Systems/csharp規則包` 有幾行 WHY 與 PITFALL 綁這支測試,其中一行寫「不選:寫成工具指令」。換成指令後這行的理由會變成假的。
  - 計劃只在〈回退〉提到「A 的測試釘著它的形狀」,落地順序沒有改這支測試的步驟。
- 另外,文件同步還漏了:
  - 新頂層指令要在 `--help` 說明表、ARCHITECTURE、兩份指令參考、`commands/INDEX.md`、06 都登記。先例是 `t_test_guard_registered` 與 `t_room_guard_registered`。
  - README 兩份對 gitleaks 的段落。
  - `Systems/安全證據閘` 沒進 `lands_in`,而它管 `pre-push`。
- A 計劃被改的兩行(第 23 行與第 95 行的「待開」)是對的。但第 154 行有一條綁事件的回頭條件 `[when-status:…B…=done|superseded]`,B 轉 done 的那次推送會被點名擋下。計劃沒寫要順手關掉它。
- blocking: 否。每一項都有測試或推送閘會抓到,只是計劃沒列。
severity: minor

### F9 回合結束檢查的現有 RULE 被繞過,計劃沒承認也沒修訂

- 計劃段落:範圍 1〈怎麼叫工具〉、範圍 2。
- 問題:`Systems/回合結束寫法檢查` 有一條有效的 RULE(since、retire、confirmed 都寫齊,最近半年確認過):「收工自動執行的檢查命令只准 lumos 寫死的 ast-grep 白名單形狀…專案設定放寬不了」。
  - 計劃在收工掛鉤加了第二個自動執行的外部工具 gitleaks,不走白名單 `_lint_wt_allow`。
  - 計劃只借用了這條 RULE 裡「只採已提交的宣告」那半句,沒處理整條。
  - 綁定測試 `t_lint_new_worktree_allowlist` 不會紅,所以這個漂移沒有機械守衛。
- 判斷:gitleaks 的參數由 lumos 寫死、config 只能放寬比對而不能執行命令,實質風險低。但落地時要改寫這條 RULE 並說明理由,否則筆記違反自己的規則。
- blocking: 否。
severity: minor

### F10 套件版本更新會把同一個公告重報成新增

- 計劃段落:範圍 4〈怎麼算新增〉。
- 問題:OSV-Scanner 的 SARIF 沒有行號區域,指紋退成「規則加檔名加訊息」的弱比對。訊息含 `Package 'Newtonsoft.Json@12.0.1' is vulnerable to 'CVE-2024-21907'`。
- 撞牆步驟:升到 12.0.2 而仍受同一公告影響時,訊息裡的版本變了,同一個公告被當成新增再提醒一次。
- 佐證:我對測試用鎖檔實跑 `osv-scanner scan source -L … -f sarif`。結果的 `locations` 沒有 `region`,訊息含套件與版本。
- 這與計劃說的「只列這次改動帶進來的」不符。`osv-sarif` 應該正規化訊息或指紋。
- blocking: 否,因為只提醒。
severity: minor

### F11 `--offline` 的做法沒講下載步驟

- 計劃段落:範圍 5〈離線〉。
- 問題:osv-scanner 2.5.1 的 `--offline` 在沒有快取漏洞庫時回 127 並照樣寫出空報告。計劃已用「127 就離開碼 2」兜住。
  - 但計劃說「帶 `--offline` 時叫它用本機漏洞庫(先下載…)」,沒寫下載要用 `--download-offline-databases`,也沒寫誰在何時下載。
  - 計劃也沒定 osv-scanner 的最低版本。gitleaks 有最低版本 8.19.0,osv-scanner 沒有。
  - 另外「鎖檔」要認哪些檔名沒定義。多棧專案改 `package.json` 時會收到非鎖檔,每次都印沒檢查。
- blocking: 否。
severity: minor

### F12 放行檔的歸類與 AI 單獨放行不可逆類秘密

- 計劃段落:範圍 1〈放行只有一條路〉。
- 問題一:`secret:` 開頭的指紋進 `_lint_waivers_split` 的「新增告警」那一堆(`scripts/lumos:47019`)。doctor 的計數與推送前小結的「AI 放的還沒人看過」會把它跟程式告警混算。先例是 r1 把選擇點放行拆成獨立一類。計劃只在 RETIRE-IF 裡用 grep 前綴算,沒拆類。
- 問題二:沒有互動終端時放行記成 AI 放的,並立即生效(`_lint_new_tools` 只比指紋,不看 `acked`)。擋下訊息會印整行放行指令。
  - 這道閘的前提是「秘密上遠端不可逆」,但 AI 一個指令加 10 個字的理由就能在同一個工作階段放行。
  - 人類確認發生在推送之後。
  - 這不是刻意偽造,是把真秘密誤判成「測試資料」。計劃的〈要人裁〉沒有這一項。
- 問題三:放行檔讀的是工作目錄還是被推的提交,計劃沒定。工作目錄裡沒提交的放行會讓本機過、CI 照樣擋。
- blocking: 否。每項都是計劃沒決定、實作者需要拍板。
severity: minor

### F13 其他小項

- 治理帳記帳時機:`secret-scan` 在判定當下就記「擋下」,但停止掛鉤有同批只擋一次、最多三批的去重。擋不下去的後續回合仍會累積「擋下」事件,RETIRE-IF 的「零真命中」量法會失真。`lint-new` 的作法是真的擋下後才用 `--record-stop-block` 補記。
- 新開程序函式:計劃只說沿用 `_lint_spawn` 的 `shell=False` 與新 session。漏掉兩項既有保護:
  - 登記進 `_lint_wt_register` 與 pgid 檔,讓掛鉤被 SIGTERM 時收得到。
  - `RLIMIT_FSIZE` 上限。gitleaks 報告沒有大小上限,舊專案首推可能把大 JSON 整份讀進記憶體。
- 設定鍵名:`scripts/lumos:5097` 與 `_LINT_NEW_DEFAULTS` 的註解說明,程式裡的鍵要叫 `mode`、不能叫 `gate`,因為治理閘名漂移掃描會把 `"gate": "…"` 當閘名。新鍵 `secret_scan.gate` 與 `deps_gate` 在程式內要照這個做。
- blocking: 否。
severity: minor

## 實務隱患鏡頭

- 併發:無新增。暫存目錄各用各的,放行檔寫入沿用既有上鎖函式。
- 效能:首推整段歷史加 60 秒上限,逾時判「沒檢查」而不擋。這在新公司把舊 repo 接進來的第一次推送會放行。這是計劃自己承認的取捨,我沒有再列 finding。
- 資源釋放:見 F13。
- 回滾:見 F8、F9。舊 lumos 讀新設定的測試計劃已標 ⚠,同意。
- 守衛面:
  - 沒開這道閘的專案:`secret_scan` 預設關,預篩多讀一個檔,輸出不變。
  - 沒裝工具的專案:判「沒檢查」,印一行,不擋。
  - 已登記資安護欄的專案:兩道各判各的,計劃寫得清楚。

## 總結

最嚴重是 major,共 5 條 major(F1 到 F5)全是 blocking:是,其餘 F6 到 F13 為 minor、blocking:否。
