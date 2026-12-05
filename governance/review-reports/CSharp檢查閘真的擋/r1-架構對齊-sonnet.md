severity: major

## 1. 分層與依賴方向:大致對齊,但佔位符那一層有第二套辨認與替換,需交編排者判

大部分對齊:
- `_lint_new_run_project` 放在 `_lint_new_run_cmds` 旁邊,由它轉呼叫。這和 `_lint_new_run_one` 的擺法一樣,沒有跨層直呼。file: `scripts/lumos:47300`、`scripts/lumos:47363`
- 兩邊整棵取出走 `_isolated_worktree`,而且帶 `prefix` 與 `sweep_repo`。這和修正關卡一致,沒有另寫暫存清理。file: `scripts/lumos:24571`、`scripts/lumos:29003`
- 解析抽成共用的 `_lint_sarif_claims`,符合「唯一實作」的家規。file: `scripts/lumos:46251`
- 預算不足記 `budget`、開跑後失敗記 `env`,和檔案命令相同。file: `scripts/lumos:47300`

不對齊:
- 新設計另寫 `_lint_project_mode` 來辨認 `{LINT_SARIF_DIR}`,而 `_lint_gate_covers` 不動。
- `_lint_run_and_parse` 還要在「沒換掉就不跑」旁邊多一條判斷。
- 新函式自己替換 `{LINT_SARIF_DIR}` 和 `{LINT_DOTNET_TARGETS}`,不走共用核心。
- 專案對這件事的家規是「辨認只在一支」。逗號佔位符當初是用 `kind` 參數擴充 `_lint_gate_covers`,不是另寫辨認函式。
- 不過新佔位符和檔案佔位符不是同一種東西,而且 `{LINT_SARIF_OUT}` 本來就在 `_lint_run_and_parse` 單獨替換。所以我判不準,標 ⚠。
- 該處對照:file: `scripts/lumos:46441`、`scripts/lumos:46286`、`scripts/lumos:46474`、`scripts/test_lumos.py:17501`

## 2. 命名與錯誤處理:命名、狀態、提醒格式對齊,有三處缺漏

對齊的部分:
- `_lint_new_run_project`、`_lint_sarif_claims`、`_lint_shape_advisories` 都貼近鄰居的命名。file: `scripts/lumos:44615`、`scripts/lumos:44478`
- 提醒格式是 `[副檔名 第 N 條] 代號:一句`。每條逐條提醒用 1 起算,`lint-check` 的格式問題用 0 起算,設計都照鄰居的算法。file: `scripts/lumos:44615`、`scripts/lumos:44137`
- 提醒只提醒、不進問題清單、不改退出碼,`--json` 的 `advisories` 併進去,健檢另起一則。這些都對齊。file: `scripts/lumos:45646`、`scripts/lumos:4238`
- 狀態沿用 `not-checked`,環境類失敗沿用 `env`。

不對齊:
- `uncovered` 走到 `not-checked` 時,設計沒寫 `unchecked_kind`。既有規則是每條 `not-checked` 的出口自己寫種類,沒寫會落成 `failed`。`sep_emptied` 那條路明寫了 `_LINT_WT_DELIBERATE`。
  - file: `scripts/lumos:45080`、`scripts/lumos:47051`
  - 還有一點:`sep_emptied` 是整條命令的清單,`uncovered` 是「檔加原因」,設計沒交代骨架 `_lint_new_out` 要加鍵。file: `scripts/lumos:47069`
- 健檢那段「格式健康」的 `ok` 文字還寫著「含檔案佔位符…的命令,推送前才會真的執行;不含的只記錄、不擋」。整專案命令加進來後這句就不準了,設計只提「多一則提醒」,沒提改這句。file: `scripts/lumos:4225`
- 新函式要自己開程序跑命令,設計沒說有沒有沿用 `_lint_spawn` 與 `_kill_proc_group`。
  - 這兩支負責開新 session、逾時整組殺、處理 E2BIG、丟掉輸出、清環境變數。
  - 另寫一套的話,逾時時 dotnet 子程序可能殘留。我判不準,標 ⚠。
  - file: `scripts/lumos:46200`、`scripts/lumos:29082`

## 3. 第二種做法:有兩處

不對齊:
- **第二份「設定檔取現在版」。**
  - 專案已有 `_LINT_CONFIG_GLOBS`(設定檔名單)、`_lint_copy_configs` 和 `_lint_new_support`。它們的原則就是「設定檔一律取現在版,兩次掃描用同一份規則」。
  - 設計另立「規則設定檔」(`.editorconfig`、`.globalconfig`、`.ruleset`),再寫一段換現在版的邏輯。
  - 設計沒說為什麼不把這三個加進現有名單、或沿用同一個複製函式。之後會變成兩份名單要維護。
  - file: `scripts/lumos:46723`、`scripts/lumos:46744`、`scripts/lumos:46779`
- **工具細節寫死在核心。**
  - 閘的判定路徑本來不認識任何語言工具,工具特有的接法放在宣告裡。需要橋接時,另開獨立子指令再由宣告引用,例如 `cmd_sqlfluff_sarif`、`cmd_stylelint_sarif`、`cmd_dart_sarif`。
  - 設計卻讓核心產生內容固定的 MSBuild 注入檔,還在涵蓋核對裡寫死「`.cs` 往上找 `*.csproj`、報告檔名以專案名加 `__` 開頭」。
  - 這是閘的判定路徑裡第一次出現某個語言的檔名約定。
  - N2 認得 `dotnet build` 是提醒層,和 detekt 提醒同做法,這部分算對齊,不列。
  - file: `scripts/lumos:69791`、`scripts/lumos:69825`、`scripts/lumos:69904`

## 4. 落點:有一處不合理

對齊:
- 驗證規則與 N1、N2 寫進 `Systems/lint-declaration-health`,合理。
- 涵蓋核對的狀態判定寫進 `Systems/pitfalls-code-loop`,合理。`_lint_new_classify` 的 not-checked 出口那條 WHY 已經在那篇。file: `docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md:103`

不對齊:
- 計劃把「整專案命令怎麼跑」放進 `pitfalls-code-loop`。
- 但 `pitfalls-lint-adapter` 的負責範圍明寫「改動前後兩份快照各跑一次、SARIF 解析合併」,並把「閘在代碼審檢查裡的順序與擋下訊息的組法」劃給 `pitfalls-code-loop`。
- 所以「怎麼跑」應落在 `pitfalls-lint-adapter`,只有「涵蓋核對與狀態」留在 `pitfalls-code-loop`。
- `pitfalls-code-loop` 沒寫負責範圍、已有 20 行 KEY,再塞一塊不屬於它的更不合適。
- file: `docs/lumos-toolchain-knowledge/Systems/pitfalls-lint-adapter.md:7`

## 不對齊條目

1. 規則設定檔另立名單與換版邏輯
severity: major
blocking: 是
引句:「改動前那棵樹的規則設定檔換成現在版(現在版有的寫進去、現在版沒有的刪掉),兩次用同一份規則」

2. 核心裡寫死 MSBuild 注入檔與 csproj 涵蓋核對
severity: major
blocking: 是
引句:「閘產生的一支 MSBuild 檔,內容固定」

3. 佔位符的辨認與替換另走一套(⚠ 交編排者)
severity: minor
blocking: 否
引句:「命令字串含 `{LINT_SARIF_DIR}` 就是整專案命令」

4. 新函式開程序沒說沿用 `_lint_spawn` 與 `_kill_proc_group`(⚠ 交編排者)
severity: minor
blocking: 否
引句:「任何一邊建不出工作樹、開不了程序、開跑後逾時」

5. `uncovered` 走到 `not-checked` 沒寫 `unchecked_kind`,骨架也沒提加鍵
severity: minor
blocking: 否
引句:「記進判定結果的新欄位 `uncovered`(每筆:檔、原因)」

6. 健檢「格式健康」那句 `ok` 文字會過期,設計沒提要改
severity: minor
blocking: 否
引句:「健檢的宣告那一段多一則提醒」

7. 「整專案命令怎麼跑」落點錯篇
severity: minor
blocking: 否
引句:「[[Systems/pitfalls-code-loop]](整專案命令怎麼跑、涵蓋核對)」

不對齊共 7 條,其中 major 2 條

**備註**
- 測試路徑那組我判對齊。設計動 `_PITFALL_DIFF_TEST_PAT` 和 `_nodehome_in_stack_test_dir` 兩處,沒碰 `_testmap_is_test` 與 `_TEST_INFRA_PATH_RE`,符合「四套刻意不共用」。file: `scripts/lumos:44013`、`scripts/lumos:51767`
- 你要求的最後一步清理(`rm -rf /tmp/lumos-seat-work/CSharp檢查閘真的擋/架構對齊-sonnet`),我沒有執行。這次沒在該目錄建任何東西,目錄也不存在,所以沒有可刪的東西。
