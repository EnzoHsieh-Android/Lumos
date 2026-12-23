severity: clean

沒有發現要列的不一致。本席只判「跟專案既有做法一不一樣」,另附修補鏡頭與固定席的回答。

## 三問

**1. 分層與依賴方向:對齊**
- 新規則放在 `configs/ast-grep/swift/rules/`,跟 `sw-empty-catch.yml`、`sw-observedobject-owned.yml` 同層,由同一支 `sgconfig.yml` 載入,樣本放在 `samples/{bad,good}/<規則 id>/`。
- 沒有新增任何呼叫關係。`scripts/lumos` 只改了指路字串與一個上限數字(`scripts/lumos:5442`、`:44054`、`:44735`、`:44750`、`:114070`)。
- 新測試沿用既有輔助函式:`_swpack_hits`、`_lng_repo`、`_lng_declare`、`_lwt_run`。

**2. 命名、錯誤處理、訊息:對齊**
- 規則 id `sw-suppress-no-reason`、代號 `SGS-5`、`[SGS-n]問題;改法` 的訊息形狀、略過清單七項,都跟鄰居規則一致(`configs/ast-grep/swift/rules/sw-observedobject-owned.yml`)。
- 測試名 `t_swift_rulepack_suppress_*` 與 `t_lint_new_worktree_swift_suppress`,跟 `t_swift_rulepack_*`、`t_lint_new_worktree_swift_pack` 同一套命名。
- 指到拆出頁的寫法「swift-idioms 技能的 gates.md〈…〉」,跟既有的「csharp-idioms 的 test-templates.md〈T4〉」同形(`scripts/lumos:49695`)。

**3. 第二種做法:沒有引入**
- 拆頁沿用既有做法:同資料夾放參考檔,入口頁留指路表,跟 `skills/csharp-idioms/`、`skills/lumos-code-loop/` 一樣。
- 入口頁上限從 10500 改成 6000,符合 `scripts/lumos:5439` 註解寫的規矩(超過目標 5000 的,取拆完實際大小往上到 500 的整數)。實算 swift-idioms 入口頁是 5941。
- 規則改用整段文字的正則判 `@diagnose`,仍在 ast-grep 的 `kind` 加 `regex` 寫法內,鄰居規則也用 `regex`,不算另一套。
- 搬頁:拿 `5f18e8d57` 的兩節跟 `gates.md` 逐行比,只有三處差異:「兩條」改「三條」、新增 SGS-5 的說明、就地關告警那一句補了後半。沒有漏搬或改字。
- `scripts/lumos`、`skills/lumos-project-notes/reference.md:85`、`commands/07-安裝維運.md:15-16` 的指路都已帶上 `gates.md`。圖譜裡舊計劃的「技能的〈檢查閘接法〉」是當時的紀錄,不列。

**不對齊共 0 條,其中 major 0 條。**

## 修補鏡頭(962590ca7 → 8d19d59d8)

同一批案例檔,分別用修前、修後的 `sw-suppress-no-reason` 掃,再用 swiftlint(只開 `force_try`)與 `swiftc -typecheck` 對照。

**① 原問題的修復效果**

| 案例(repair) | 修前 | 修後 | 工具實跑 |
|---|---|---|---|
| 冒號後空白、tab,沒理由 | 不報 | 報 | swiftlint 0 條,確實被關掉 |
| `/* */`、`///` 寫的關閉指令 | 報 | 不報 | swiftlint 仍報 1 條,沒被關掉 |
| 多行字串、跳脫引號的理由 | 報 | 不報 | swiftc 沒有棄用告警 |
| `as:` 後夾註解,沒理由 | 不報 | 報 | swiftc 沒有棄用告警,確實被關掉 |

以上案例可判已修復,範圍限於這幾個寫法。

**② 修補處的正常與相鄰路徑**

| 案例(preserve) | 修前 | 修後 |
|---|---|---|
| 沒理由的 `disable:next` | 報 | 報 |
| 有「空格減號空格」理由 | 不報 | 不報 |
| 字串裡的指令 | 不報 | 不報 |
| `as: warning` | 不報 | 不報(swiftc 照出告警) |
| `reason: ""` | 報 | 報 |

- `-k t_swift_rulepack` 在修後版本是 38 passed、0 failed。
- `-k t_lint_new_worktree_swift` 是 6 passed、0 failed。
- 測試沒有在修前版本跑,所以不主張它們能分辨修前修後。

**③ 新發現**

沒有新發現。補的兩個案例:
- tab 分隔的理由(`\t-\t`):修前不報、修後報。swiftlint 照樣關掉告警。現有測試把它列在「要報」,訊息也教「空格減號空格」,看來是刻意的,不列發現。
- 結尾只有 `-`、沒有理由:兩版都報。

**未驗範圍**
- 沒重做 41 種改壞、34 組測試、20 個開源 App 的掃描。
- 只用本機的 swiftlint 與 swiftc,沒驗其他版本或非 macOS。
- 不做整體無回歸的保證。

## 固定席節點

- **有 ★INVARIANT★ 的節點**(lumos-cli-lifecycle、bound-tests-gate、guard-kill、測試假綠形態、design-loop、lumos-cli-read):`scripts/lumos` 的改動只有字串與一個數字上限,沒碰 re-inject、bound-tests、guard kill、處置閘、search 的邏輯。`test_lumos.py` 只動 Swift 規則包相關與兩支讀技能文件的測試。依讀 diff 判斷沒有觸及這些合約,各合約綁定的測試本席沒有跑。
- **swift規則包(家)**:`about_code` 已列新規則與 `gates.md`,條數寫「接閘三條」,與現況一致。
- **其餘只列名的節點**:是因為改到 `scripts/lumos`、`test_lumos.py` 被帶出來的,本席沒有逐篇開。
- **新增殘留**:鏡頭說算不出來,我自己翻了 diff。`governance/residual-index.json` 沒有改動;`docs/.governance-log.jsonl` 新增列沒有 `residual-ask`。因此沒有要逐條答的殘留問答,也沒有換編號、改字重問或第二代理的問題。

## 實際跑過的指令

- `git diff`、`git show` 比對 `5f18e8d57`、`962590ca7`、`8d19d59d8`。
- 在自己的臨時目錄 `git clone --shared` 一份,用 `git archive` 取出修前的規則包。
- 兩版各跑一次 `ast-grep scan`,案例檔再跑 `swiftlint lint` 與 `swiftc -typecheck`。
- `env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k t_swift_rulepack`,以及 `-k t_lint_new_worktree_swift`。
- 用 `_skill_entry_sizes` 量入口頁大小。
- 臨時目錄已用派工給的那一行字面指令刪除;`/Users/enzo/harness/lumos-ios-l1` 沒有改動。
