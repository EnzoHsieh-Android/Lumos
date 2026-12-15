severity: minor

## 1. 分層與依賴方向:大致對齊

- 實機驗收那組的分工是:`_e2e_gate_fps` 呼叫判定函式,判定函式再呼叫底層列樹。新加的 `_e2e_gate_modules` 跟這個形狀相同,放在 `_e2e_gate_fps` 的合格檢查之後、算指紋之前。
  - 逐檔濾加每 1000 支查一次截止時間,這個寫法抄自 `_e2e_gate_owners`。
  - 抽出 `_e2e_gate_changed` 讓 `_e2e_gate_need` 共用,也是順著既有做法。
  - file: `scripts/lumos:55192`、`scripts/lumos:55162`、`scripts/lumos:55332`
- 範圍判斷用 `_e2e_scope_hit` 和 `_e2e_under`,列樹用 `_ls_tree_items`,沒有另寫。
  - file: `scripts/lumos:53961`、`scripts/lumos:53625`、`scripts/lumos:54005`
- 實機驗收和規則檢查兩組都只往下呼叫新的 `_gradle_*`,彼此沒有直呼,這點對齊。`_gradle_module_candidate` 改成呼叫同一支純函式,也是同一方向。
  - file: `scripts/lumos:89920`
- 不對齊的是兩處,見 d4(規則檢查那邊的截止時間)和 d6(語言中立的規則檢查閘直接叫 Gradle 查詢)。

## 2. 命名與錯誤處理:大致對齊

- 設定鍵 `non_app_dirs` 的 snake_case 和 `app_dirs`、`shared_paths` 一致。格式檢查併進 `_e2e_paths_err` 的迴圈,規則同 `exclude`。
  - file: `scripts/lumos:53654`
- 欄位 `report_only_files`、`report_only_modules` 接在既有 `report_only` 後面,放進 `_lint_new_out` 骨架。這個做法和 `uncovered`、`suppressed_new` 同一類。
  - file: `scripts/lumos:50983`
- 實機驗收那邊 git 失敗就用 `_e2e_gate_block` 擋下,規則檢查那邊失敗就留空,都跟各自鄰居的處理一致。
  - file: `scripts/lumos:55034`、`scripts/lumos:55162`
- 提醒行走 `_lint_show` 消毒、以「提醒:」開頭,和 `_cl_say_lint_guard_notes` 的既有行相同。
  - file: `scripts/lumos:98735`、`scripts/lumos:47018`
- 不對齊的是 d2、d3(重複寫鄰居已有的慣例)、d4、d5。

## 3. 第二種做法:沒有 major,有幾處小重複

- 認模組、列樹、路徑包含、截止時間、設定鍵格式檢查和輸出消毒,都沿用鄰居。
- 引入 `non_app_dirs` 沒有另寫一套。
  - `exclude` 是從 `app_dirs` 底下扣東西,`non_app_dirs` 宣告的是 `app_dirs` 以外的資料夾,語意不同。
  - 計劃〈依據來源〉表已寫下不沿用 `exclude` 的理由。
  - 兩個鍵的優先順序相反:`exclude` 贏過 `app_dirs`,`app_dirs` 贏過 `non_app_dirs`。這點有書面理由,所以我沒列成缺陷。
  - 對照:`scripts/lumos:53961`
- 小重複見 d2、d3。

## 4. 落點:實機驗收那半合理,規則檢查那半不合理

- `Systems/android-e2e-acceptance`(150 行)負責 e2e 段格式和推送前判定,`non_app_dirs` 的 WHY 放這裡合理。
  - file: `docs/lumos-toolchain-knowledge/Systems/android-e2e-acceptance.md:1-12`
- 新開 `Systems/gradle模組認法` 合理。
  - 三支函式有兩個消費者,另外 `Issues/多模組專案只能設一條測試指令` 之後也要用。
  - 目前沒有任何 Systems 筆記管 `_gradle_module_candidate`,它只在計劃和 Issue 裡被提到。
- `Systems/pitfalls-lint-adapter`(178 行)不合理,見 d1。

## 發現

### d1:規則檢查那半落在 pitfalls-lint-adapter,責任範圍對不上
severity: minor
blocking: 否
引句:「兩篇既有 Systems 各加一條 WHY」
- `pitfalls-lint-adapter` 的 responsibility 明寫不負責「閘在代碼審檢查裡的順序與擋下訊息的組法(pitfalls-code-loop)」。
  - file: `docs/lumos-toolchain-knowledge/Systems/pitfalls-lint-adapter.md:5`
- 這份計劃改的是判定結果欄位、推送摘要那一行和 `report_only` 的處理,屬於判定與訊息組法。
- 最近的前例是「新增告警那道的輸出多兩欄 `uncovered`、`suppressed_new`」。它寫在 `pitfalls-code-loop`,不在 `pitfalls-lint-adapter`。
  - file: `docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md:126`
- `pitfalls-code-loop` 也已經有 `report_only` 的相關條目(同檔第 105 行),計劃的 `lands_in` 卻沒列它。

### d2:建置檔名另列一份,沒用 `_KT_BUILD_FILES`
severity: minor
blocking: 否
引句:「每個資料夾配 `build.gradle.kts`、`build.gradle` 兩個候選路徑」
- `_gradle_module_candidate` 用常數 `_KT_BUILD_FILES` 過濾出以 `build.gradle` 開頭的名字。
  - file: `scripts/lumos:45136`、`scripts/lumos:89920`
- 新函式把檔名寫死成兩個字面值。之後有人改一邊,另一邊就漂。

### d3:位元組解碼寫法跟鄰居不同
severity: minor
blocking: 否
引句:「路徑照 git 存的位元組解成 UTF-8(解不了的那一項略過)」
- 鄰居一律用 `os.fsdecode`。
  - file: `scripts/lumos:54047-54060`(`_e2e_fingerprint` 用 `os.fsdecode(pb)`)
  - file: `scripts/lumos:11075`(`_nodehome_split_z`)
- 計劃自己說要跟 `git diff --name-only -z` 的檔名「兩邊直接比」,而那邊用的是 `os.fsdecode`。
- 非 UTF-8 的資料夾名會在這裡被略過,在 diff 那邊卻留著,兩邊就對不上。

### d4:規則檢查那邊的剩餘時間沒指明用哪支函式
severity: minor
blocking: 否
引句:「`_gradle_build_dirs_at(repo_root, 終點提交, report_only_files, 剩餘時間)`」
- 實機驗收那組用 `_secev_git_left(deadline)`,用完會丟 `_SecevTimeout`。
  - file: `scripts/lumos:10599`
- 規則檢查那組的 deadline 是另一種用法,走 `_git_timeout` 或預算計算。
  - file: `scripts/lumos:80632`、`scripts/lumos:51027`
- 這一步是純提示、不影響判定。若照搬 `_secev_git_left`,逾時例外會從 `_lint_new_verdict` 漏出去,和計劃自己說的「不影響判定」衝突。

### d5:提醒行只掛在放行路徑的印出函式,擋下路徑會另開第二個印點
severity: minor
blocking: 否
⚠ 交編排者:擋下訊息怎麼組要看實作,這份計劃本身判不準
引句:「實作時核對那支函式在這幾條路都被呼叫;沒被呼叫的那條路補上」
- `_cl_say_lint_guard_notes` 目前只被 `_cl_say_ok_extras` 呼叫,也就是只在放行路徑印。
  - file: `scripts/lumos:98690`
- 計劃寫的「擋下、只報告、沒檢查到、乾淨時都印」,實際上只有放行那條路成立。
- 擋下路徑「補上」很可能變成第二個印點。計劃應先說清楚是改成從共用入口呼叫,還是另寫。

### d6:語言中立的規則檢查閘直接叫 Gradle 專用查詢
severity: minor
blocking: 否
⚠ 交編排者:閘裡已有 Kotlin 專用的作弊比對,算不算越界我判不準
引句:「`_lint_new_verdict` 推送那條路,在呼叫 `_lint_new_classify` 之前」
- `_lint_new_verdict` 處理多種語言(C#、SQL 等),目前沒有任何 Gradle 概念。
  - 判定函式範圍內的 gradle 字樣只有 `scripts/lumos:50318` 的依賴檔名清單。
- 計劃在 `report_only_files` 非空時就直接問 Gradle 模組,沒有先判這些檔是不是 Kotlin 或 Java。其他語言的專案會白跑一次 `ls-tree`。
- 位置也跟鄰居不同:`_lint_new_verdict` 在 `tools_ran` 為假時,會在呼叫 `_lint_new_classify` 之前早退。
  - file: `scripts/lumos:51054-51056`
- 「classify 之前」那一格,在 `not-checked` 這種全部命令都沒帶佔位的情形下根本走不到。每條命令的資訊鄰居是放在 `_lint_new_run_cmds` 或 `_lint_new_tools` 這一層(`scripts/lumos:51498`)。

不對齊共 6 條,其中 major 0 條
