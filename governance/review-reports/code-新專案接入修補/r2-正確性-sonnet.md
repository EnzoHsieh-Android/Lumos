severity: minor

## Findings

### 1. 專案層三件齊、只有 `core.hooksPath` 沒設時,建議的 `lumos install --force` 設不上掛鉤,會原地打轉
severity: minor
blocking: 否
引句:「專案層齊了、掛鉤沒裝:不說還沒接上」
file: `scripts/test_lumos.py:49894`

- **輸入**:有圖譜、有 `scripts/lumos`、有 `CLAUDE.md`,但 `git config --unset core.hooksPath`。這就是掛鉤只裝了一半的中間態。
- **走到哪一行**:`cmd_enforcement` 裡的 `_project_wire_cmd` 在三件都在時回 `(None, "")`,於是走 else 分支,印 `lumos install --force`。
- **實測**:照跑 `lumos install --force` 後,`git config core.hooksPath` 仍是空,`git-pre-commit` 和 `git-pre-push` 仍是 inactive。`lumos init --force` 才會把 `core.hooksPath` 設成 `scripts/hooks`,兩道掛鉤變 active。
- **測試怎麼處理**:這個測試把「建議 install --force」當成預期值,等於把會原地打轉的建議釘死。
- **歸因:有證據的原有漏查。**
  - 修前(`ef8f2072`)同一輸入印的也是 `lumos install --force`,輸出逐字相同。
  - 修後沒變,所以不是這次修補造成的。
  - 但這次改動宣稱處理「兩道掛鉤都 inactive 時給同一判準的建議」,這個中間態沒被 `_project_wire_cmd` 涵蓋,測試還把它當正確。
- **指令**:`python3.14 <lumos> enforcement`。修前用 `git show ef8f2072:scripts/lumos`(`ef8f2072` 的主程式)跑,修後用 `2f7378c2` 的主程式跑,結果都同上。

### 2. `lint-new --worktree` 的 no-config 路徑沒印「沒有類別被機器檢查」
severity: minor
blocking: 否
引句:「`cmd_lint_new` 的 `--diff` 模式在狀態 no-config 時,於「這次沒有檢查,是刻意的」之後多印」
file: `scripts/lumos:44614`(`_lint_new_cli_worktree` 的 else 分支)

- **輸入**:沒有宣告檢查工具的專案跑 `lumos lint-new --worktree`。
- **結果**:仍只印「這次沒有檢查,是刻意的…(狀態 no-config)」,rc 0,沒有新增的那句。
- **範圍**:Issue 自己把範圍寫成只改 `--diff` 模式,所以不算違反。這個鉤子走的路徑是否也該明講,Issue 沒裁。
- **歸因:未判定。**
  - 修前修後行為相同,沒回歸。
  - 我沒有實際跑 `--worktree`,只讀了程式碼。

## 已驗的正向主張

以下都用 clone 在 `2f7378c2` 實跑。測試部分只跑了 `-k` 子集,沒跑全套。
- **只建圖譜的專案照提示接得上**
  - input:`init --no-hooks` 後照提示跑 `lumos init --force`。
  - expected:工具檔、`CLAUDE.md`、`core.hooksPath` 都補齊。
  - 結果:裝入工具檔 34 支,`CLAUDE.md` 注入(created),enforcement 5/8 層生效。
  - 修前:沒有 `_project_wire_cmd`,只會建議 `install --force`。
  - 歸因:有證據的修復。
- **install 提示的各種輸入**
  - git 子目錄 cwd 會回到專案根。
  - 沒圖譜時提示 `lumos init`,有圖譜但缺工具檔和 `CLAUDE.md` 時提示 `lumos init --force`。
  - 非 git 目錄(`/tmp`)不提示。
  - 提示走 stderr。
- **`init --force` 不動既有圖譜和使用者規則**
  - 圖譜只印「vault 已存在,跳過 scaffold」。
  - 我只在沒有 `CLAUDE.md` 的情況下跑過,輸出是 `created`。
  - sentinel 之外內容是否保留(`t_reinject_preserves_outside`)我沒有重跑,未驗。
- **`_print_vendored_copy` 三種說明都對得上實際行為**
  - 空專案印「裝入 34 支」。
  - 重跑印「都跟來源一致」。
  - 刪 `pre-push` 並改 `pre-commit` 後印「補齊缺的 1 支」和「換新 1 支」。
  - 刪掉整個 `scripts/hooks`(只剩 `scripts/lumos` 等其他工具檔)印「補齊缺的 13 支」,沒有誤判成第一次裝。
- **錨點清單**
  - 消費專案 `anchor approve` 寫入 14 筆,沒有「不存在」提醒,`anchor verify` 全一致。
  - `verify` 以 baseline 為準,新的子集不會造成未登記。
- **空殼節點**
  - 真的 `lumos new system` 範本(摘要只有 `WHY:`、`RULE:`、`PITFALL:`、`SEE:`,正文只有標題)被判成空殼。
  - 摘要或正文有內容的不會被判成空殼。
- **gradle.kts**
  - 只有 `*.gradle.kts` 時,修前修後的 init 推測與 doctor 輸出相同。
  - 一般 `a.kts` 仍照算。
- **lint-new `--diff` no-config**
  - 結果是 rc 0,並印出新的那一句。
- **子集測試全綠**
  - `newsys` 13、`wire_suggestion` 5、`enforcement_suggest` 12、`install_hints` 6、`anchor_files` 1、`gradle` 4、`lint_new_no_config` 5。
  - `vendored_copy` 這個關鍵字選中 0 個測試,不算結果。

## 三問
1. **原問題的修復效果**:有行為證據。install 和 enforcement 在沒圖譜、只有圖譜、缺工具檔、缺 `CLAUDE.md` 這幾種中間態,給的指令照跑後都能接上,見上面正向主張。唯一漏掉的是 finding 1 的掛鉤半裝態。
2. **修補處的正常、錯誤與相鄰呼叫路徑**:已接上的專案、非 git 目錄、`scripts/hooks` 缺檔重裝、重跑冪等,都成立。`install` 不會誤對工具鏈來源 repo 本身提示。
3. **新發現的同一案例在修前修後**:finding 1 兩版都印 `lumos install --force`,屬原有問題。finding 2 兩版行為相同。

## 未驗範圍
- Windows 路徑。
- 全套測試。
- 工具鏈 repo 的 worktree 下 `install` 提示(只讀程式推論,沒跑)。

## 圖譜鏡頭
- `lumos-cli-lifecycle`:INVARIANT 說 re-inject 只覆蓋 sentinel 之間的 body。這份 diff 沒改 re-inject,`init --force` 走原本的 `_reinject_all`,不影響。
- 其餘固定席節點(`lumos-cli-read`、`bound-tests-gate`、`guard-kill`、`design-loop` 等):diff 沒碰它們宣稱的行為,不影響。
- `pitfalls-code-loop`、`reversibility-governance-ledger`、`loop-convergence-recording`(RISK 節點):diff 沒改它們的邏輯,不影響。

## manifest
ruff 類別機械已查,不報。沒有併發類題目。

清理:已依指示刪除 `/tmp/lumos-seat-work/code-新專案接入修補/正確性-sonnet`。

severity: minor
