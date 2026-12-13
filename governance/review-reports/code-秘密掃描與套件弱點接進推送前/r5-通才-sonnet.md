severity: minor

## 審查報告(r5,通才席)

**結論:修補本身沒找到會做出錯行為的洞,只有兩條小問題。** 修補差異是 `scripts/lumos` 裡「補掃碰到的位置」「git 查詢上限跟著 budget_sec」「近名提醒」「NUL 提醒」四塊。逐行讀完、追了呼叫者、拿真 git 與真 gitleaks 8.30.1 在臨時 repo 實跑。

### M1 git 上限的出路句,在 budget_sec 不到 20 時指錯方向
severity: minor
blocking: 否
歸因:有證據的修復回歸(新增的句子本身)。修前訊息明講「跟 budget_sec 無關」,修後改成一律說「調高 budget_sec 可放寬」。
引句:「調高 budget_sec 可放寬)」
`_ss_git_each` 是 `max(20, budget_sec)`。專案若設 `budget_sec: 10`,git 超過 20 秒時畫面仍叫人調高 budget_sec。調到 15 上限還是 20,出路無效。要超過 20 才有用,而訊息只提 `_SS_GIT_EACH` 與 budget_sec 取大。
重現:讀 `scripts/lumos:59400` 附近的 `_ss_git_gone`,`slow=True` 的訊息沒分 budget 是否大於 20。
修前:固定 20 秒,訊息說無關,正確。修後:budget 小於等於 20 時訊息誤導。

### M2 近名提醒把 `secret`、`secrets` 當成 `secret_scan` 打錯
severity: minor
blocking: 否
歸因:有證據的修復回歸(新增的「開頭比對」規則)。
引句:「或一方是另一方開頭而且較短的一方至少 5 個字」
實跑 `_ss_cfg_hint`:頂層鍵 `{"secret":1}` 與 `{"secrets":{}}` 都回「有一個鍵叫 secrets,是不是要寫 secret_scan」。`security`、`scan`、`secrets_baseline`、`security_evidence` 不出聲,符合設計。
這是只提醒、不擋。但 `.lumos/config.json` 若有別的用途的 `secrets` 鍵,每次推送都會印一行錯的提醒。判準「較短一方至少 5 個字」把 6 個字的 `secret` 放進來了。

### 已驗主張(證據)

**① 原問題的修復效果**
- G1/G2 跨行補掃的窗口與只刪不增:
  - 臨時 repo 先放一把 52 行私鑰,中間夾一行雜訊再提交。下一筆提交只刪掉雜訊那一行,真 gitleaks 擋下並報 `k2.pem 第 1 到 28 行 [private-key]`,rc=1。
  - 同一支檔再改一行並附上 300MB 二進位檔,仍擋下。
  - 重新命名加改一行(R097),擋下並報第 1 到 52 行。
  - 符號連結改成一般檔,擋下並報第 1 到 52 行。這條走「查不到那一對物件就整檔算碰到」的後備。
- G1 效能與記憶體(全域規則要求的大輸入檢查):
  - 300000 行檔案、8 筆提交、每筆隔行全改,共 120 萬段。`_ss_touched` 用 3.0 秒,常駐記憶體 229MB。
  - 同一批資料的 `_ss_ml_window` 做 3 份共 0.4 秒。
  - 一筆提交加 300MB 二進位檔加 `--text` 的 `diff-tree -p` 為 0.8 秒,串流讀取沒問題。
  - 結論:沒發現把提交效率拖垮的路徑。
- G4:`_lens_git_dl` 預設上限就是 `_git_timeout` 的 20 秒。換成 `_lens_git(timeout=each)` 在 budget 不超過 20 時行為相同,在超過時才放寬。`old_sha` 內聯 rev-parse 與原 `_lens_full_sha` 同樣處理失敗。`_ss_count`、`_ss_scope`、`_ss_remote_trust`、`_ss_shallow_tips` 的呼叫者只剩 `_ss_scan` 與測試,全部已改簽名。
- G5:實跑 14 組設定鍵,`secret_scanning`、`secret-scan`、`secretscanner`、`budget`、`budget_seconds`、`budgets`、`Budget`、`gates` 都出聲。`gatekeeper`、`security_evidence` 等不相干的不出聲,除了 M2 那兩個。
- G6:`seen = {oid}` 只排除「該份內容已有命中」的 NUL 提醒,其餘 NUL 與 UTF-16、沒讀到的路徑不變。

**② 修補處的正常、錯誤與相鄰路徑**
- 跑過的測試子集全綠:`secret_scan_touched`(22 項)、`multiline_delete`(2)、`nul`(7)、`config_key`(28)、`git_each`(10)、`multiline_real`(6)、`untooled`(4)、`tool_refs`(8)。
- `remote_name_glob`、`push_excludes`、`multiline_window_real` 起跑後轉背景,我清暫存前沒等到結果,所以這三項未驗。
- 讀過 `_ss_touched` 的串流切行(chunk 邊界、長行只留 256 位元組、`carry`)、`index` 與 `@@` 解析(`+c` 無計數、`+c,0`、刪在開頭 n=0、刪在結尾)、截止時間、`start_new_session` 加 `_lint_wt_register`,沒找到錯誤。
- 已知且計劃已寫明的限制:比 64 行還長的跨行秘密只改邊緣幾行時兩端落在窗口外,例如 8192 位元私鑰。

**③ 新發現在修前與修後的結果**
- M1:修前訊息固定寫「跟 budget_sec 無關」,修後一律寫「調高可放寬」。
- M2:修前只認差一個字,`secret`、`secrets` 不出聲。修後出聲。
- 兩條都沒有「修前壞、修後更壞」的資料損壞或放行路徑。

**未驗範圍**
- `pre-push` 掛鉤這一輪沒動,沒重跑。
- 計劃、家筆記、技能文件的文字差異只讀了 `security-scans.md` 那一段,與程式行為一致。
- 沒做變異翻紅。
- `pitfalls` 的 10 條內建 claim 全是「檔案 handle 有沒有 with/確定 close」與一條「共享狀態有沒有鎖」。我看了 `_ss_touched` 那幾處:`fin` 在 `with` 內,`proc.stdout` 在 `finally` 關閉,判誤報。其餘 4319 條是 `lint:ruff` 全檔既有告警,不是這份差異新增的。

severity: minor
