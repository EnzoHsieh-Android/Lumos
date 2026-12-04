severity: major

1. 「只有圖譜、沒有 vendored 工具」的半接上專案,install 與 enforcement 都教人跑 `lumos init`,但 init 對這種專案什麼都不做。
severity: major
blocking: 否
引句:「return _vault_in(root) is None or not (root / "scripts" / "lumos").is_file()」
file: `scripts/lumos:36541-36545`(`_project_unwired`;呼叫處 `scripts/lumos:36532`、`scripts/lumos:41765`)

   走法:
   - 輸入是 `git init` 後跑 `lumos init --no-hooks` 的專案,也就是官方的輕量版。它有 `docs/p1-knowledge`,但沒有 `scripts/lumos`、沒有 CLAUDE.md。
   - `_project_unwired` 因為 `scripts/lumos` 不存在回 True,於是 install 結尾印「還沒接上…lumos init」。
   - 照做時 `cmd_init` 進入「既有 vault 且非 force」分支(`scripts/lumos:39381-39386`),只刷新紀律區塊,然後在 Step 3 印「此 repo 已有 vault … 要在既有 vault 上重裝/更新 hooks 與工具組用 --force」就 return 0。沒有 vendor,也沒有裝 hook。
   - `lumos enforcement` 在同一專案走同一個判斷(沒 CLAUDE.md 且兩道 hook 都 inactive),最後一行建議「在專案根跑一次 lumos init」。照做是同一個空轉。

   重現(我在 clone 裡實跑):
   - 步驟:`git init p1; cd p1; lumos init --no-hooks; lumos enforcement; lumos init`。
   - `enforcement` 結尾印出「這個專案還沒接上 lumos(沒有圖譜或 CLAUDE.md,專案掛鉤也沒裝)→ 在專案根跑一次 lumos init」。
   - 再跑 `lumos init`,輸出「✓ 此 repo 已有 vault: docs/p1-knowledge(…重裝/更新 hooks 與工具組用 --force…)」,什麼都沒裝。
   - 同一份 p1 餵給 `_install_project_hint`,回傳「⚠ 這個專案還沒接上…lumos init」。

   測試為什麼沒抓到:`t_install_hints_init_in_uninit_repo` 的 half 案例斷言「只有圖譜、沒有 vendored 工具:也算還沒接上」,把這個死路寫成預期。它只檢查有印「還沒接上」,沒檢查提示的指令能不能真的接上。

   這正是修補宣稱要解的問題:照提示做仍然接不上。建議二選一:對 vault 已存在的半接上專案改教 `lumos init --force`(或 `lumos update`),或把「沒有 vault」與「有 vault 但沒工具檔」拆成兩種訊息。

其餘各項我各挑了一個該觸發、一個不該觸發的輸入走過,沒找到可重現的錯:

- **fresh 判斷**:
  - 在 `LUMOS_HOME` 指向本 clone 的環境實跑 `lumos init --no-pull`,第二次 `--force` 印「工具檔都跟來源一致」。
  - 改壞 `scripts/hooks/pre-commit` 後再跑,印「換新 1 支工具檔 → scripts/hooks/pre-commit」。
  - 三種訊息分支各自正確,`_scaffold_project` 不會在 `fresh` 計算前建出工具檔。
- **錨點清單分流**:
  - `ANCHOR_FILES` 與 `_VENDORED_ALL` 的差集實測只有 `scripts/test_autonomous_loop.py`,所以消費專案只少那一支。
  - `anchor verify` 只讀 baseline 的 anchors,不依賴 `ANCHOR_FILES`,舊基準線不受影響。
- **gradle 腳本判斷**:
  - 呼叫處已先做 `ext in known` 並用 `.lower()`,`.Gradle.KTS`、`build.gradle.kts`、`app/build.gradle.kts` 都被排除。
  - 一般 `scripts/tool.kts` 照算。
- **節點空殼與 RULE 佔位行**:
  - 範本摘要 `WHY:/RULE:/PITFALL:/SEE:` 逐行符合 `[A-Z][A-Z-]*:`,正文只有 `# 名稱`,判成空殼。
  - 填了 RULE 內容、或正文多一行,就不是空殼,照唸。
  - `RULE:` 後只有空白的跳過,有內容的照查。
  - 副作用:空殼節點首次提交被跳過後,第二次提交時它已在基準 `B.notes`,`gained` 為空,這條 S15 提醒不會再補唸。筆記說由 doctor 舊帳接手,我沒驗 doctor 那段,這條不報。
- **lint-new no-config**:退出碼不變,只在 `st == "no-config"` 多印一句。對照組 clean 不印,測試有涵蓋。
- **install 提示**:
  - 非 git 目錄、來源 repo 本身(`resolve()` 比對)、已接上的專案都不印,條件寫得對。
  - 子目錄當根時用 `--show-toplevel`,與 `cmd_init` 一致。
  - 子程序有 `timeout=10`,例外一律回 None。

圖譜鏡頭固定席,逐項判定如下。我只讀了節點摘要,沒逐篇打開全文。

- **`lumos-cli-lifecycle` 的 ★INVARIANT★(re-inject 只覆蓋 sentinel 之間、之外 byte-equal)**:不影響。diff 只動 `_vendor_toolchain` 的訊息輸出與 `fresh` 旗標,`_reinject_all` 的呼叫與順序沒變。
- **`lumos-cli-read` 的 search 排除 superseded**:不影響,diff 沒碰 search。
- **`bound-tests-gate`**:不影響,diff 沒碰 code-loop check 的跑測邏輯。
- **`guard-kill` 兩條**:不影響,diff 沒碰 guard kill。
- **`design-loop` 處置閘第五步**:不影響,diff 沒碰處置閘。
- **`pitfalls-code-loop`、`loop-convergence-recording`、`reversibility-governance-ledger`(★RISK★)**:不影響。diff 只改 lint-new 的 no-config 輸出文字,退出碼表 `_LINT_NEW_CLI_RC` 沒動。
- **其餘「只列名」的節點**:未逐篇讀。其中 `cochange-guard`、`節點範圍與索引守衛`、`check-t-sentinel` 與本次改動(節點空殼判斷、錨點清單)最近,但我沒打開驗證。
- **pitfalls manifest**:4006 條皆屬既有 ruff 告警,不是本 diff 帶進的,席位不報。併發類題目依指示當範圍外誤報。
- **表態記錄**:五題 na 與 diff 吻合,新程式沒有 async、並行或外呼。

severity: major
