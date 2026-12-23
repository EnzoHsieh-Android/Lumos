severity: clean

沒有「跟專案既有做法不一樣」的發現。下面是三問、本案要看的幾點、修補鏡頭、固定席筆記的回答和實跑紀錄。

## 三問

**1. 分層與依賴方向：對齊。**
- 新規則放在接閘級的 `configs/ast-grep/swift/rules/sw-suppress-no-reason.yml`，跟同層兩條一樣，由 `sgconfig.yml` 的 `ruleDirs: rules` 載入。閘的程式沒有改判法。
- 好例與壞例放在 `samples/{good,bad}/<規則 id>/`，跟另外四條一樣。
- `scripts/lumos` 只改了 `_SKILL_TOKEN_LIMITS`（`scripts/lumos:5442`）和幾句指路字串（`scripts/lumos:44054`、`44735`、`44750`、`114070`），沒有新的呼叫關係。
- 測試沿用 `_swpack_need_sg`、`_swpack_hits`、`_ktpack()`（`scripts/test_lumos.py:161057`、`161064`），端到端那支是 `t_lint_new_worktree_swift_suppress`（`:161289`），跟 `t_lint_new_worktree_swift_pack`（`:161198`）同型。

**2. 命名與錯誤處理：對齊。**
- 規則 id 是 `sw-` 開頭，代號接續為 `SGS-5`。
- 訊息是「[代號]問題；改法」，跟 `sw-observedobject-owned.yml:6` 同型。
- 略過清單七項跟 `sw-observedobject-owned.yml:9` 相同。
- 拆出的 `gates.md` 開頭有目錄與回入口頁的連結。鄰居的拆頁標題寫法本身不一致：`security-scans.md` 標「(csharp-idioms 的參考檔)」，`swift-idioms/checks-catalog.md` 不標，所以不算差異。
- 入口頁估計 5,941 token，上限 6,000，符合 `scripts/lumos` 註解裡「往上取到 500 的整數」的寫法。

**3. 有沒有引入第二種做法：沒有。**
- 修補把整段文字的正則改成看語法樹子節點（`kind` 加 `has`，`sw-suppress-no-reason.yml:20-26`）。`sw-observedobject-owned.yml:11-14` 已經是這種寫法。
- 我在 csharp、kotlin 兩邊的規則目錄搜抑制類關鍵字沒有命中。`scripts/lumos` 裡搜到的也只是它自己的 `# noqa`，沒有另一套「關告警要附理由」的判法。
- 把兩節搬到獨立頁面，csharp-idioms 與 lumos-code-loop 都有先例。

不對齊共 0 條，其中 major 0 條。

## 本案要看的幾點（不屬本席主責，只報做過的部分）

- **③ 加了理由後指令還有沒有效：** 用 swiftlint 實跑，`disable:next … - reason here`、行尾 `disable:this … - reason here`、區段 `disable … - reason here` 三種都仍然關得掉 `force_try`。只有 `enable` 之後那一行照報。
- **④ 搬頁：** 拿 `5f18e8d57` 的舊 `SKILL.md` 逐行比對新的入口頁加 `gates.md`。消失的行只有改了指路的三句、「會擋的兩條」改三條、和「閘看不到」那句補上規則包。指到這兩節的程式訊息、`07-安裝維運.md`、`linter精選目錄` 都已改指 `gates.md`。
- **⑤ 測試：** 見下面修補鏡頭的翻紅紀錄。
- **② 冤枉人：** 只在上面三種理由寫法上驗過，沒有另做擴充搜尋。

## 修補鏡頭（8d19d59d8 → f93122956）

| 案例 | 修前 | 修後 | 編譯器是否真的關掉告警 |
|---|---|---|---|
| repair：群組名前的註解含逗號和引號 | 不報 | 報 | 是 |
| repair：`@ diagnose` 夾空白 | 不報 | 報 | 是 |
| preserve：函式內、struct、extension、enum、actor、init、deinit、屬性、getter、subscript、全域 let、多屬性並列（沒理由） | 報 | 報 | 是（rc0，不印棄用告警） |
| preserve：理由是數字、跳脫後接中文、多行字串 | 不報 | 不報 | 不需驗 |

- 對照組：同一段呼叫不加標記時，swiftc 會印 `DeprecatedDeclaration` 告警。
- 把舊規則換回複本、跑新測試，`t_swift_rulepack_suppress_diagnose` 有 2 條斷言紅，紅的正是註解與空白那幾例。所以新測試抓得到這次修的問題。
- 修補只改了 `attribute` 那一支，註解那一半的規則沒有動。
- 觀察到一個新差異，不列為發現：`reason: "\u{41}"`（理由只有跳脫字元）修前不報、修後報。這個寫法實務上幾乎不會出現。歸因是有證據的行為改變。
- 原有行為、不歸修補：群組名加反引號時 swiftc 並沒有關掉告警，修前修後都照報。
- 未驗：其他版本的 swiftc 與 SwiftLint。

## 固定席筆記

- **lumos-cli-lifecycle、bound-tests-gate、guard-kill、design-loop、lumos-cli-read、測試假綠形態：** 本案對 `scripts/lumos` 只改了一個上限數字和幾句字串，沒有碰 re-inject、綁定測試閘、殺傷力回傳碼、處置閘或 search 過濾，這些合約不受影響。
- **測試假綠形態的「前置斷言」合約：** 本案的 diagnose 測試用舊規則會翻紅，證明確實走到了被修的那條路。
- **swift規則包（家）：** 摘要、`about_code`、「接閘三條」都已跟上，`gates.md` 也有列入。
- **lumos-refcheck 與其餘只列名的節點：** 只因共用 `scripts/lumos` 或 `test_lumos.py` 被牽連，我沒有逐篇打開。
- **新增殘留：** 鏡頭說算不出來。我查了 `governance/residual-index.json`（不存在）和本範圍的 `.governance-log.jsonl` 差異（沒有 `residual` 字樣），沒看到這次新增的殘留，所以沒有「換編號或改字重問」要答。

## 實際跑過的指令

- 在自己的 `--shared` 複本裡跑 `env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k`：
  - `t_swift_rulepack`：39 過
  - `t_lint_new_worktree_swift`：6 過
  - `t_swift_lint_template`：19 過
  - `t_xcodebuild_sarif_docs`：5 過
  - 換回舊規則跑 `t_swift_rulepack_suppress`：7 過、2 紅（預期的翻紅）
- 24 個 diagnose 案例，各跑修前與修後的 `ast-grep scan`，再跑 `swiftc -typecheck`。
- `swiftlint lint --no-cache` 驗加了理由的關閉指令。
- `git diff`、`git show`、`grep` 做對照，另用 `_skill_entry_sizes` 量入口頁大小。

我沒有改動 `/Users/enzo/harness/lumos-ios-l1`，自己的暫存目錄已用字面路徑刪除。
