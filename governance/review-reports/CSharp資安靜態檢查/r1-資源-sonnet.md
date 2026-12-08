severity: minor

我先前找到一處既有行為和 spec 文字有落差，列為 minor。這份計劃沒有 blocker 或 major。規則從 4 條變 15 條，對回合結束鉤子和新增告警閘的成本幾乎沒有影響：11 條新規則全放停放級，鉤子載不到。

實驗方法：把規則包補丁套到 3dd7780b0 的臨時複本上，造了 2000 檔、39MB 的 C# 專案，加幾支超大檔和病態檔來量。另外用真的 `lumos lint-new --worktree` 在臨時 git 倉庫跑了鉤子路徑。臨時目錄已用字面路徑刪除，沒有留下我開的程序。

## Finding 1：產生碼檔名被 `ignores` 略過，但超過行數上限時照樣在回合結束被擋

severity: minor

引句:「八項檔名樣式的規則層 `ignores`」

- **blocking:** 否。不改的話實作者不會做出壞系統，只是技能文件對『產生碼』的說法不完整，使用者第一次撞到時會困惑。
- **spec 位置：** 範圍 2『每支規則檔的形狀』與〈回合結束檢查〉先決條件，都寫產生碼的檔名不送掃，八項 `ignores` 涵蓋 `.g.cs`、`.Designer.cs` 等。
- **佐證：** file: `scripts/lumos:48337`（`_lint_over_limit`，`max_file_lines` 預設 60000、`max_file_bytes` 5MB，在 `scripts/lumos:47669` 附近）。`_lint_new_oversize` 在規則的 `ignores` 之前就先判大小。
- **實跑：** 臨時倉庫宣告接閘級 `sgconfig.yml`，新增一支 70000 行的 `src/Api.g.cs`（規則會略過這個檔名）。`lumos lint-new --worktree` 判 `status: blocked`，原因是『1 支檔太大沒被檢查』，並要求 `lumos lint-waive … --file src/Api.g.cs`。
- **規模與後果：** NSwag 或 OpenAPI 產生的 C# 客戶端常超過 6 萬行。重新產生並提交那一回合會被擋，要逐檔放行一次，放行綁路徑、之後不用再放。
- **這條不是本計劃新增的行為。** 但範圍 2 與技能文件寫的是產生碼不送掃，這個大小例外沒寫進去。

## 逐類答覆（資源與時間）

- **鉤子成本是否隨規則數增加：無，而且停放級確實不會被掃到。**
  - 三份設定各只載一個目錄。接閘設定 `sgconfig.yml` 只載 `rules/`，那裡只有 `cs-empty-catch`。
  - 2000 檔、39MB 專案：接閘設定 1.72s，停放設定（15 條全開）1.79s。掃描時間幾乎不隨規則數變。
  - 12000 行 Program.cs 等級的檔也一樣快：20000 個端點的 Program.cs 用接閘設定 0.29s。
  - 鉤子本身上限是一回合最多 50 支（`_LINT_WT_MAX_FILES`，`scripts/lumos:45992`），超過直接判刻意不查（`_LINT_WT_DELIBERATE`），不讀任何檔。
- **超時判成什麼：rc3『沒檢查到』，不擋、不記成綠。**
  - 我造了 50 支各 4.7MB（59000 行，在 5MB 與 60000 行上限之內）的極端回合，兩邊約 30 秒，最大記憶體約 15GB，結果判 `env-unavailable`、`unchecked_kind: failed`、rc3，訊息是『這次沒有被檢查，不算乾淨』。
  - 這是既有行為，也不隨規則數變，因為成本幾乎都花在解析檔案上。守衛面上沒有『沒檢查卻當成檢查過』的洞。
- **清單型 SGC-11 的輸出上限：** 它只放停放級，所以不進鉤子。若誤接進鉤子，鉤子的擋下訊息最多 10 條、1500 字（`scripts/hooks/claude/stop-lint-hook.py:344`）。
  - 但完整 JSON 的 `new` 清單沒有上限，整份 SARIF 讀取上限是 64MB（`_LINT_SARIF_MAX_BYTES`，`scripts/lumos:47680`）。
  - 實測 SGC-15 在 20000 個端點的檔上吐 20000 筆、約 17MB 的 SARIF，離上限還遠。超過 64MB 時走『跑不出可解析結果』，判 rc3、不判綠。
- **誤接停放設定：** 白名單只認 `--config` 落在 `configs/ast-grep/` 底下，`sgconfig-unwired.yml` 會通過。spec 已承認，並用範圍 9 的負向斷言（只查技能文件）補，本席不重列。
- **自檢成本：** `check.py --alert-pack` 每條規則對自己的樣本目錄掃一次，我用包裝腳本數過，4 條規則時 10 次呼叫、15 條時 21 次，呼叫次數隨規則數線性增加。執行時間 0.16s 變 0.71s。
  - `-k csharp_rulepack` 目前 185 項全過，共 12.8 秒。最慢的 `t_csharp_rulepack_ignores_filename_only` 在 4 條規則時是 4.2 秒，照規則數線性外推 15 條約 16 秒，離 180 秒上限很遠。
- **病態輸入：**
  - ast-grep 的 `regex:` 用 Rust 的 `regex`，是線性時間。4MB 單行字串、200 萬空白、300 萬空白後接 Redirect 都在 0.7 秒內。
  - `cs-auth-minimal-endpoint-without-authorization`（SGC-15）和 `cs-auth-useauthorization-without-prior-useauthentication`（SGC-17）在極端輸入下是平方級成長。一條 10000 次呼叫的鏈約 4 秒，20000 次約 16.5 秒；文件裡 20000 行都是 `app.UseAuthorization();` 約 38 秒，40000 行超過 120 秒。
  - 這些規模不是真實程式（真實的鏈和重複語句都在幾十以內），而且這兩條只在停放級。**本席不列為 finding**，只留紀錄；若日後升到接閘級，建議在升級量測時加一個『大檔耗時』樣本。

## 計劃牽連節點

- **`Systems/csharp規則包`、`Systems/kotlin規則包`：** 不影響。只新增停放級規則與共用自檢的讀檔處理，鉤子行為與宣告的合約不變。
- **`bound-tests-gate`、`design-loop`、`guard-kill`、`slim-install-安裝器`、`slim-uninstall-一行卸載`：** 不影響。它們的合約行綁的是閘判定、安裝器與卸載行為，本計劃不碰；它們只因為 `governance/anchor-baseline.json` 被牽連（spec 提到 `test_lumos.py` 要 `anchor approve`），不涉及資源與時間。
- **清單裡『超出上限、只列名』的節點**（`lumos-cli-lifecycle`、`lumos-cli-read`、`pitfalls-code-loop`、`anchor-integrity`、`delguard`）：我沒讀內容，不判。

## 沒問題的部分

已讀，無 finding：範圍 8（`--format sarif` 測試釘）與其預期的『改成 json 變成沒檢查到』這件事，和我實跑的 rc3 路徑一致。範圍 7（讀檔錯誤）不涉及效能。

最嚴重 severity 是 minor，blocking 共 0 條。
