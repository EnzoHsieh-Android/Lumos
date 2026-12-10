severity: minor

我讀完了整份 spec 和預掃對照檔，並在主線 b8434b27a 上查證。沒有 major 以上的洞。其餘發現都是文件精度或量法漏洞。

**實驗結果：**
- 我在臨時小專案裡同時宣告 `lint.json` 的 `cs`（ast-grep）和 `lint-project.json` 的 `cs`（dotnet-sarif）。
- `lumos lint-check` 回「宣告健康」，沒有 N2 提醒。
- `lint-new --diff` 兩條都跑了，只擋下新增的空 catch。
- 所以兩條接法混用在程式上不會互撞，問題只在文件措辭。

**逐點結論：**
- 與第 2 層的分工：`csharp-choice/` 是 `rules-choice/` 加 `rules-arid/`，第 4 層的 `csharp/` 是三級目錄，路徑與規則 id 都不重疊。
- 「SGC-5 從選擇點型錄移來」：主線上本來就沒有 AsyncFlowOption 的列，CS-63 與樣本第 318 行都標「不中」，第 2 層沒有東西要移除。
- 型錄自檢：新增〈告警型錄〉節不會破壞第 2 層的 `--choice-pack` 自檢，因為讀表是逐節切到下一個「## 」，外來列號前綴只在那兩節內檢查。
- 樣本排除：`node_home.ignore` 的 `*` 會跨斜線（`_cochange_excluded` 用 `fnmatch`），所以 `samples/bad/<規則>/X.cs` 也排除得到。
- 16 支測試的數目對得上條款（S13 與 S1 共用一支）。
- 缺的 `csharp/` 設定檔指令：`ast-grep` 回 rc 6、輸出為空，閘判 `env-unavailable` 自動放行，與 spec 所寫一致。

**Findings：**

1. 型錄檔頭敘述在加節後會變錯，文件同步清單漏了它。
severity: minor
blocking: 否（寫錯字不會讓實作做出壞系統）
- spec 位置：範圍 5〈告警型錄〉、範圍 6。
引句:「這支檔已由第 2 層合入主線(現有〈情境決策表〉、〈選擇點表〉、〈乾節點規則〉,沒有〈告警型錄〉節),本計劃不建檔,在既有檔裡新增〈告警型錄〉節與四列。」
- 問題：加了第四個「##」節後，型錄第 5 行「這支檔有三張表……跟 Kotlin 型錄的同名三節相同」就不成立了。〈告警型錄〉是 C# 獨有，Kotlin 型錄沒有。spec 沒列這行要改，`Systems/csharp規則包` 裡對型錄的描述同理。
- file: `skills/csharp-idioms/checks-catalog.md:5`

2. 兩條接法的文字會互相打架，spec 沒列要改。
severity: minor
blocking: 否
- spec 位置：範圍 5 的「兩句改法」與範圍 6 的 `linter精選目錄` 加一行。
引句:「`Systems/linter精選目錄` 比照 Kotlin 範本加一行 C# 範本。」
- 問題：`SKILL.md〈檢查閘接法〉` 開頭寫「C# 的告警要整個專案一起編……所以它的宣告另寫一支檔 `lint-project.json`（不是 `lint.json`）」。新小節卻教人在 `lint.json` 宣告 `cs`。spec 只改新小節的兩句，沒碰〈檢查閘接法〉那段和第 157 行「`lint.json` 的 `dotnet build` 可留著」。
- `linter精選目錄` 現有 C# 列寫「`lint-project.json` 寫 dotnet-sarif，2026-12-05 起有覆蓋」。再加一行 `lint.json` 的 C# 範本，卻沒規定怎麼寫成「補充、不是取代」，三個月後的人會以為二選一。
- file: `skills/csharp-idioms/SKILL.md:125`、`skills/csharp-idioms/SKILL.md:157`
- file: `docs/lumos-toolchain-knowledge/Systems/linter精選目錄.md:79`

3. 量法只看回合結束，漏掉推送前閘。
severity: minor
blocking: 否
- spec 位置：RETIRE-IF 量法、驗收條款 S6 到 S10。
引句:「治理帳的 `stop-lint` 閘(已登記在 `_KNOWN_GATES`)每次擋下記一筆(批次、條數、prompt_id),不記規則名、也不記語言或哪個包(讀碼 `_lint_new_record_stop_block`)。」
- 問題：我的實驗顯示，同一條 `lint.json` 的 `cs` 命令在 `lint-new --diff` 也會擋下同一條規則（`P.cs:1 [cs-empty-catch]`，帶 `lint-waive` 指令）。
- 但量法只數 `stop-lint` 閘的擋下，S6 到 S10 又全是 `--worktree` 路徑。推送前路徑沒有 C# ast-grep 測試，8 週零擋下的撤除判準看不到推送前的擋下。
- file: `scripts/lumos:48542`（`_lint_new_tools` 同時讀 `lint.json` 與 `lint-project.json`）

4. S12 的測試沒說怎麼定位 `lint.json` 範本。
severity: minor
blocking: 否
- spec 位置：S12、範圍 5。
引句:「當讀 SKILL.md〈回合結束檢查〉的 `lint.json` 範本時,它 應 能被 `_lint_wt_allow` 判為可執行、應 只宣告接閘那份設定、應 寫明只改專案檔不會檢查。」
- 問題：`SKILL.md` 在〈檢查閘接法〉已有一個帶 `cs` 鍵的 json 圍欄（`lint-project.json` 的 dotnet-sarif 範本）。新小節插在它前面，會有兩個長得很像的圍欄。測試若取第一個圍欄，會抓到新範本。spec 沒寫要依〈回合結束檢查〉標題定位，也沒寫新小節的標題層級。
- 若新小節升成「##」，〈機檢接線〉那句「照下一節〈檢查閘接法〉接」的「下一節」就指到新節。spec 的「Roslyn 接線指向下一節」要指到〈檢查閘接法〉而非緊接的下一節，這點沒寫清楚。
- file: `skills/csharp-idioms/SKILL.md:102`、`skills/csharp-idioms/SKILL.md:123`

5. 範本寫死 `$HOME/harness/lumos-toolchain`，自訂安裝位置的專案會靜默沒防護。
severity: minor
blocking: 否
- spec 位置：範圍 5 小節內容、〈實務隱患〉相容。
引句:「`lint.json` 的 `cs` 範本(路徑用 `$HOME/harness/lumos-toolchain/…`)、只宣告 `sgconfig.yml`、改法」
- 問題：`get.sh` 支援 `LUMOS_HOME` 自訂路徑，`_lumos_src()` 也認它。消費專案若裝在別處，範本路徑指到不存在的目錄，ast-grep rc 6 後被判 `env-unavailable` 自動放行，等於沒檢查。
- spec 只寫「先更新工具鏈再加宣告」，沒提這種情形，也沒要求小節寫「路徑要換成你的 `LUMOS_HOME`」。Kotlin 範本有同樣限制。
- file: `get.sh:81`
- file: `scripts/lumos:38388`

**圖譜節點判定：**
- `Systems/kotlin規則包`：不破壞。spec 只改第 144 行過時的樣本排除描述，該行確實寫「只認」。
- `Systems/test-guard`：不影響。10 條測試防竄改規則照舊不收，第 5 層的 SGC-4 歸第 5 層。
- `Systems/回合結束寫法檢查`：不影響。白名單與鉤子不改，其 RULE（白名單寫死）仍成立，spec 只加一行 SEE。
- `Systems/hook逾時預算`、`Issues/hook卸載殘留註冊`、`Systems/lumos-cli-lifecycle` 的 INVARIANT（reinject 只覆蓋 sentinel）、`Systems/design-loop` 的 INVARIANT（`.md` 計劃加 `[SN]` 的綁定要求）、`Systems/pitfalls-code-loop`：都不影響。本計劃不碰 `merge-claude-settings.py`、不碰 reinject 與處置閘，S 條款都綁了測試。

**實務隱患風險類：**
- 併發：無，同批去重等既有機制不動。
- 效能：無，ast-grep 單次約 2 秒，檔數上限 50 支，超過判 `deliberate`。
- 資源釋放：無，行程群組清理是既有的。
- 回滾：spec 已寫順序（消費專案先刪宣告，工具鏈再刪目錄），我對 rc 6 自動放行的行為驗過。
- 守衛面：
  - 新舊版工具混用：舊版工具缺 `csharp/` 目錄時靜默放行（見 finding 5）。
  - 既有 Kotlin 專案：不受影響。
  - 已接 `lint-project.json` 的 C# 專案：實驗顯示可共存，只有文件措辭問題（見 finding 2）。

最嚴重 severity 是 minor，blocking 共 0 條。我已刪除自己的臨時目錄 `/tmp/lumos-seat-work/CSharp規則包地基與回合結束檢查/整合-sonnet`。
