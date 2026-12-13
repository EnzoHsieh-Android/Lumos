severity: minor

我審了修補差異,也在自己的臨時目錄用真 git 與真 gitleaks 8.30.1 實量。資源這一側沒有 major。我在 fd9ac4ba 上能重現的只有一條 minor。臨時目錄已用指定的整行字面指令刪除。

### R1 補掃窗口的區間沒去重、也沒有時間檢查,同一份內容被很多提交共用時會慢
severity: minor
blocking: 否
引句:「body = _ss_ml_window(body, [r for _c, old in uses for r in _ss_touched_at(touched, old, o, n_lines)])」
- 位置在 `scripts/lumos:59830` 一帶的 `_ss_multiline`,以及 `_ss_ml_window`。
- `_SS_ML_CTX` 從 64 改成 256,每個區間複製的行數大約變成四倍。
- 區間是把每筆用到這份內容的提交各自展開後直接接起來,沒有去重或合併。`_ss_ml_window` 裡也沒有逾時檢查,只有外層每份候選看一次時間。
- 實量:30 萬行的檔、1000 個區塊、同一對舊新內容被 2000 筆提交共用(共 200 萬個區間),`_ss_ml_window` 要 3.8 秒、約 113MB。時間預算在這一步內不會生效。
- 這種輸入很偏門。要同一份內容在歷史裡來回切換上千次,而且每次改動的區塊相同。單檔上限 2MB,所以不會無限放大。
- 我沒有量修前 `_SS_ML_CTX=64` 的對照,因為我的 sed 改檔指令失敗。「四倍」是由複製行數推算的,不是實量。
- 歸因:未判定。

### 三項資源鏡頭的回答
- **子程序與暫存沒收乾淨(鏡頭④-①):沒找到洞。**
  - `_ss_touched` 逾時:用 1500 筆提交、每筆改 500 個區塊的 repo,deadline 設 0.05 秒。回 `_SsNotScanned`,`timed_out=True`,用時 0.06 秒,`pgrep` 找不到殘留的 `git diff-tree`。
  - `_ss_touched` 例外:在第 50 行注入 `KeyboardInterrupt`,並開 `_LINT_WT_REG` 工作樹模式。登記表清空、SIGTERM 遮罩解除、沒有孤兒程序。
  - 整支掃描收到 SIGTERM:跑 1500 筆提交的 `secret-scan`,中途送 SIGTERM。離開碼 143,gitleaks 與 git 都不見了,系統暫存區沒有 `lumos-secret-scan-*` 殘留。
  - SIGINT 沒驗到:我在 shell 背景工作裡送,背景工作忽略 SIGINT,掃描照常跑完(rc=0)。
  - 這一輪的修補把「計時器殺程序群組、讀完才等程序、`finally` 交給 `_lint_wait` 收」這條路徑改對了。
- **時間預算(鏡頭④-②):**
  - 正常大推送沒被誤擋:1500 筆提交、每筆改同一支 2 萬行檔,15.6 秒;其中補掃因批次讀取總量超過 64MB 被跳過,畫面有照實印「太大沒看內容」的提醒。
  - 同一個 repo 取 150 筆提交,補掃有跑,5.4 秒。
  - `_ss_touched` 單獨量:1500 筆提交共 74.9 萬個區塊,4.6 秒。
  - `_ss_remote_trust` 新增的 `rev-parse` 帶 `each` 秒上限,不吃共用預算。
- **記憶體與二次方工作(鏡頭④-③):**
  - `want` 過濾有效:`_ss_touched` 的字典只放補掃候選的物件對。1499 對的輸入下 RSS 約 137MB。
  - 整條掃描 RSS 約 520 到 630MB。
  - `_ss_ml_window` 對 50 萬個區間是 0.88 秒,線性,沒有二次方。

### 修補三問
1. **原問題的修復效果:**
   - 區塊字典記憶體:`want` 過濾實測生效。
   - 孤兒程序:殘留測試 `t_secret_scan_touched_spawn_and_kill` 對應的路徑,我用逾時與例外兩條各跑了一次。
   - 窗口 64 改 256:沒有對 PEM 邊界另做行為測試。
2. **修補處的正常、錯誤與相鄰路徑:**
   - 正常:乾淨的大推送照常通過。
   - 錯誤:逾時、例外、SIGTERM 都收得乾淨。
   - 相鄰:`_lint_spawn_mask` 和 `_lint_spawn_unmask` 抽出後,`_ss_touched` 與 `_lint_spawn` 共用同一套遮罩,`Popen` 失敗時 `finally` 仍會解除遮罩,讀程式碼確認。
3. **新發現同一案例在修前、修後各是什麼結果:** 只有 R1。修後 3.8 秒;修前未量,結論是未判定。

severity: minor
