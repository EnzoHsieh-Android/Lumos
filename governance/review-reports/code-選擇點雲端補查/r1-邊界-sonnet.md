severity: minor

### F1 算不出範圍時,紅燈末尾印的本機指令跑不起來
severity: minor
blocking: 否
file: `scripts/lumos:121787`
引句:「rng = _choice_push_range(root, args.cci_diff, push, site="ci")[0] or args.cci_diff」
依據: repro: `lumos choice-ci --diff 1111111111111111111111111111111111111111..<頂端> --push-remote origin --pushed-ref refs/heads/main --repo <臨時 C# 專案>`,再照它印的指令跑 `lumos choice-points`
```
== trunkmissing
…主線原本的版本 111111111111… 已經不在(主線被強制推送過)…這一次不會變綠…在本機用 lumos choice-points --diff <自己挑的起點>..HEAD 查
    → 照這句修好;範圍要看得到主線與完整歷史(取出程式那一步設 fetch-depth: 0)
在本機看同一段:lumos choice-points --diff 1111111111111111111111111111111111111111..70ce540d…(處置:lumos choice-kill --diff 1111…..70ce540d…);帳與放行檔要提交再推。
== 照印出的指令跑
choice-points:--diff 1111111111111111111111111111111111111111..70ce540d912037cf36 的兩端要解得到提交
```
哪個輸入:範圍算不出(`_choice_push_range` 第一格是 None)時,會退回原樣的 `args.cci_diff`。實跑過三種:
- 主線舊值不在。
- 認不出主線(`--push-remote nope`)。
- 淺複製。

後兩種印的是 `--diff 0000000000000000000000000000000000000000..<頂端>`,照跑同樣回「兩端要解得到提交」。

壞在哪:
- 使用者照抄末尾指令只會再得到一個錯。
- 主線舊值不在時,同一份輸出先說「自己挑起點」,末尾又叫人用那個不存在的起點。
- 中間的箭頭行接的是通用的「照這句修好…fetch-depth: 0」,跟「這一次不會變綠」互相矛盾。
- 計劃〈下一步的說法〉對「主線舊值不在」寫的下一步只有「在本機查那一段。這一次不會變綠」。

### 實跑過、沒有發現問題的邊界
- **流程步驟的 bash**(用 `bash -eo pipefail`,python 與 pip 用小殼擋掉,GitHub 網址換成本機複本):
  - `vendored.json` 不在、是空物件、頂層是清單、`source` 是數字、清單或帶換行,全部停在有講原因的 `::error::`。檔不在與頂層是清單這兩種會多印一段 traceback,不影響結果。
  - detached HEAD、中文加斜線的分支名、預設分支叫 `release/v2`、BEFORE 是取不到的提交,都能走到判定那行。
- **`choice-ci` 指令**:
  - `..` 與三點範圍回 2。
  - B 取不到、淺複製、遠端名不存在會擋並講原因。
  - 沒有圖譜時叫人跑 `lumos init`。
  - 本機才有、遠端分支上沒有的標籤照查。
- **總時限 0、0.3、1.5 秒**(真的 ast-grep):都擋,下一步是拆合併請求。
- **沒跑到的**:Windows 執行機與 macOS 執行機上的整段流程只讀過,沒實跑。

### 圖譜固定席
- **帶合約的節點**:
  - `lumos-cli-lifecycle`:重注入合約不受影響,改到的只是 `_vendored_manifest_write` 多收 `src`,CLAUDE.md 寫入段沒動。
  - `bound-tests-gate`:`code-loop check` 沒改。
  - `guard-kill`:離開碼順序與 `--json` 輸出沒改。
  - `lumos-cli-read`:search 沒改。
- **`pitfalls-code-loop`(★RISK★)、`專案檢查總表`**:總表只在宣告了三種平台時多要求一步。`ci.yml` 新增的步驟不動既有步驟。沒看到破壞。
- **事故 `code-loop守衛main-direct盲區`**:這份 diff 沒改代碼審判定,不影響。
- **其餘只列名的節點**:屬同一批主程式改動的連帶列名。沒逐篇打開,只憑 diff 判沒有改到它們描述的行為。
- **新增殘留**:沒有新增。diff 沒有加索引或問答列;`EVIDENCE_FREE` 與說明表只登記了新指令。

最高等級:minor
