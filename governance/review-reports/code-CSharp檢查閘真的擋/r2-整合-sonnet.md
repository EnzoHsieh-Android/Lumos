severity: minor

我主審文件與筆記那一包(`r2-pkgC-docs.patch`),把文件的行為宣稱逐條對 HEAD `dde928c49` 的 `scripts/lumos` 與測試核過。只找到兩條 minor,沒有 major 或 blocker。

## Finding

### i1 實機驗收紀錄的 `status: pass` 沒有釘住版本,而它自己的重驗條件已經成立
severity: minor
blocking: 否
引句:「revalidate_when: dotnet 或 MSBuild 大版本更新、轉接指令的注入檔改寫、或整專案命令的比對邏輯改動」
file: `docs/lumos-toolchain-knowledge/Verification/2026-12-05_CSharp檢查閘實機驗收.md`(新檔,patch 約 736–778 行)
- **場景:** `valid_under` 只寫「工作樹版 lumos」,沒有 commit sha,三次的完整輸出也「沒有進卷證」。
- **走法:** 第 1 輪之後,`_lint_project_keep`、觸發條件和 `_lint_sarif_locless` 都改了,這正是 `revalidate_when` 列的「比對邏輯改動」。紀錄卻仍是 `status: pass`,也沒有說明三次實跑是在哪一版 lumos 上做的。
- **結果:** 讀的人看不出這份紀錄對應 r1 修補前還是修補後的邏輯。
- **證據不足之處:** 我沒有 LandmarkMember 複本,無法重跑,所以不能證明結果在修補後會變,只能指出缺釘版。
- **歸因:** 未判定(沒有修補前後的重跑證據)。

### i2 guard-kill 的 WHY 把早就存在的參數寫成這次新增
severity: minor
blocking: 否
引句:「共用的隔離工作樹在建樹途中被打斷時多補一次強制移除與 prune,並可指定目錄前綴與清掃對象」
file: `docs/lumos-toolchain-knowledge/Systems/guard-kill.md`(patch 約 512–530 行);`scripts/lumos:29028`
- **場景:** 這次新增的只有建樹被打斷時的 `remove -f -f` 加 `prune`。`prefix` 與 `sweep_repo` 兩個參數,在起點 `4918a818` 的 `scripts/lumos:29019` 就已經在 `_isolated_worktree` 的簽名裡。
- **結果:** 這行 WHY 讀起來像是這次才加了「可指定前綴與清掃對象」,帶 `[test:t_cs_gate_project_interrupt_cleanup]` 的那一條其實只驗打斷收尾。
- **歸因:** 有證據的原有描述不精確。我用 `git show 4918a818:scripts/lumos | grep -n "def _isolated_worktree("` 與 HEAD 比對過簽名。

## 圖譜鏡頭(固定席節點)

- **`guard-kill.md`(★INVARIANT★ rc 優先序、`--json` 純度):** 不影響。改的只有 `_isolated_worktree` 例外路徑多兩個 `capture_output=True` 的 git 呼叫,以及 `finally` 改走安靜版,沒碰 stdout 與 rc 判定。`-k t_guard_kill_rc_precedence` 4 passed,`-k t_guard_kill_json_purity` 6 passed。
- **`bound-tests-gate.md`、`lumos-cli-read.md`、`lumos-cli-lifecycle.md`(re-inject 的 sentinel 外 byte-equal)、`design-loop.md`:** 不影響。這四個節點的 `KEY` 行講的是 code-loop check 跑綁定測試、search 的 superseded 濾網、re-inject 和設計審處置閘,這次改動的整專案宣告、涵蓋核對、`dotnet-sarif`、風險型樣和文件都沒有碰這些路徑。
- **`pitfalls-code-loop.md`、`reversibility-governance-ledger.md`、`loop-convergence-recording.md`(★RISK★):** 未見衝突。pitfalls-code-loop 新增的三行 WHY(`uncovered` 與 `suppressed_new`、併發型樣收窄、誠實層)都能對到程式。`_PITFALL_DIFF_PATTERNS` 的 threading 與 global 改窄,對應測試 `t_cs_gate_threading_pattern` 存在。
- **「這次新增的殘留」:** 派工鏡頭附的說明寫「時間預算用完、算不出來」。我沒讀 `residual-index.json` 與治理帳,這一條**未驗**。

## 三問

1. **原問題的修復效果:** 我沒有執行行為證據,只有靜態核對。
   - 整專案宣告檔的鍵形狀驗證(`re.fullmatch(r"[a-z0-9_+-]+")`)、locless 的 `_lint_project_keep`、觸發條件含刪檔與不掃檔,都在程式裡,文件描述跟得上。
   - 沒位置的 error 在 `_lint_project_keep` 收成 cross 一條,對應文件「找不到原始檔(CS2001)、沒有進入點(CS5001)也擋」。
   - 我沒有重跑 `t_cs_gate_project_locless_errors`(之前只跑了三支 guard_kill 與指令索引的測試)。
2. **相鄰路徑是否仍成立:** 就文件層面我驗過下列項目,全部一致。
   - 命令數 104:`lumos --help` 數出 104 個。
   - `lumos dotnet-sarif` 的 `--` 轉交:我用假 `dotnet` 實跑,`-- -c Release` 正確帶到 `dotnet build`。
   - 缺 `--project` 時被參數檢查擋下。
   - 測試路徑只認資料夾名與幾種檔名,`Foo.Tests/` 與 `FooTests.cs` 不在內。
   - `budget_sec` 預設 300。
   - N2/N3 觸發條件。
   - 計劃 S11 的 grep 計數,也就是 `ErrorLog` 在 csharp-idioms 為 0 筆、`lint-project.json` 與 `uncovered` 等字樣都 ≥1。
   - 文件裡出現的 `t_cs_gate_*` 測試名,在 `scripts/test_lumos.py` 都各有一個定義。
   - `t_command_index_complete` 16 passed。
3. **新案例在修前與修後的結果:** i1 與 i2 都是文件層問題,沒有修前修後的行為差異可比,所以「修前結果」都標未判定。

## 每條主張的證據

| claim | input | expected | case_source | before | after | comparison | attribution |
|---|---|---|---|---|---|---|---|
| 頂層命令數 104 | `python3.14 scripts/lumos --help` 數子命令 | 104 | 該指令輸出 | 103(文件舊值) | 104 | 一致 | 無回歸 |
| `dotnet-sarif` 的 `--` 轉交與缺參數拒絕 | 假 `dotnet` 實跑兩種寫法 | 有 `--` 時把額外參數帶入,缺 `--project` 時被拒絕 | 我自己造的假建置工具 | 未取修前版 | 額外參數 `-c Release` 傳到,不寫 `--` 則被擋 | 一致 | 未判定 |
| guard-kill 兩條 ★INVARIANT★ 不變 | `-k t_guard_kill_rc_precedence`、`-k t_guard_kill_json_purity` | 綠 | 兩支綁定測試 | 未取修前版 | 4 passed、6 passed | 綠 | 未判定 |

## 未驗範圍

- 真 `dotnet` 行為與 LandmarkMember 複本。
- `r2-pkgA-lumos.patch`、`r2-pkgB-tests.patch` 的逐 hunk 與預期值表每一列的測試對位(我主審文件包,這兩包只當上下文,沒有逐行審)。
- 風險 manifest 的 `pitfalls-builtin` 題目(我沒讀 `r2-manifest.json`)。
- 全套測試(依規定不跑)。

臨時目錄 `/tmp/lumos-seat-work/code-CSharp檢查閘真的擋/整合-sonnet` 已照派工詞指定的字面指令刪除。
