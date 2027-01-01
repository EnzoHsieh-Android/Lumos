severity: minor

整體結構跟鄰居一致,沒看到引入第二套同功能機制。
- 漏洞閘沿用既有骨架與放行。
- 雲端裝工具照 gitleaks 那一套(釘版本加校驗碼)。
- 放錯地方的無障礙檢查寫成規則包規則,用 `files:` 限定路徑。
- 建置根沿用「看設定檔在不在」的認法。

下面 4 條都是 minor。

## 1. 分層與依賴方向
對齊。
- **漏洞閘**:鎖定檔併進 `_vs_work`,共用 `_dn_*` 骨架(`scripts/lumos:76761` `_DN_GATES`、`:76852` `_dn_look`)。
- **測試檔規則過濾**:`lint_new.test_path_rules` 接在既有的 `include_test_paths` 旁(`scripts/lumos:61874`),兩個消費點是 `:56608`(回合結束)與 `:62508`(推送)。計劃說兩道用同一個過濾,方向正確。
- **建置根**:沿用 `_GRADLE_SETTINGS_NAMES`(`scripts/lumos:53939`)與 `_gradle_build_roots`(`:112360`)的認法。「`buildSrc` 不算」跟後者把它當建置根不同,但計劃已寫明由這道閘另定。
- **初始化與總表**:走 `scripts/new_project.py:203` `_write_config`、`:296` `_write_ci`、`:495` `_tool_gate`,跟 C# 同層。

## 2. 命名與錯誤處理
大致對齊。
- 沒查到時本機放行、雲端紅,帳與離開碼沿用既有定義。
- 設定寫壞時「講不合法、照沒寫處理」,跟 `include_test_paths` 一樣(`scripts/lumos:61883`)。
- 不對齊的是工具版本處理(F1)與骨架裡寫死的 .NET 字句(F2)。

## 3. 第二種做法
沒有。
- `gradle.lockfile` 已列在依賴層的 `_DEP_MANIFESTS`(`scripts/lumos:61615`),但依賴層只是專案自己宣告命令的空接口。改走 `vuln-scan` 閘不算另起爐灶,不過有一份相關草稿沒交代(F3)。
- 雲端裝工具沿用 `configs/new-project/ci/head.yml:21` 的寫法。
- ⚠ 交編排者(不計條數):雲端新增的 Android Lint 步驟會叫 lint 任務。`_android_ci_lint_evidence`(`scripts/lumos:55478`)只要看到任務名就認定「雲端有跑 Android Lint」,只開四條、只提示的這一步可能讓既有提醒消失。

## 4. 落點
`套件漏洞閘`、`專案檢查總表`、`kotlin規則包` 寫進既有篇合理。`pitfalls-code-loop` 已記著 `include_test_paths` 的 WHY(第 89 行),新設定寫那裡也合理。不需另開新篇。問題在 F4。

## F1 osv-scanner 沒有比照其他外部工具訂版本下限與安裝說明
severity: minor
blocking: 否 — 結構相同,只是錯誤處理比鄰居少一段
引句:「沒裝工具、抓不到資料庫、時間到、離開碼不是 0 也不是 1、輸出讀不懂、數量對不上。」
- **鄰居做法**:gitleaks 有 `_SS_MIN_VERSION`(`scripts/lumos:73809`)、問版本、實跑過的版本與 `_SS_INSTALL_NOTE`(`:73849`)。oasdiff 有 `_CD_MIN_VERSION`(`:75895`)。dotnet 在 `_dn_open` 檢查下限。
- **這份的缺口**:只在雲端釘版本。本機裝舊版時算哪一種「沒查到」、訊息怎麼教人裝,都沒寫。
- **建議**:訂版本下限(實測過的 2.5.1 一帶),「太舊」列進沒查到,附安裝說明。找執行檔沿用 `_lint_wt_resolve_tool`。

## F2 共用骨架裡的 .NET 字句只點名改了一句
severity: minor
blocking: 否 — 骨架沿用正確,只是訊息會跟實際查的東西不符
引句:「閘設 warn、單次略過、記帳、離開碼一律照」
- **寫死 .NET 的地方**(`scripts/lumos:76761` 起的 `_DN_GATES["vuln-scan"]` 與 `_dn_look`):
  - 單位是「個專案」。
  - 處理辦法寫「間接帶進來的,直接引用新版就會蓋過」,沒提要重寫鎖定檔。
  - 子模組訊息寫「沒有 .NET 專案檔」(`:76865`)。
  - 中斷提示寫「正在收掉 dotnet」。
- **建議**:計劃列明這幾句依技術棧分開或改成中性。

## F3 沒交代跟「套件弱點推送前只提醒」草稿的關係
severity: minor
blocking: 否 — 不改結構,但圖譜裡會有兩份對 osv-scanner 走法不同的計劃
引句:「既有的 `lumos vuln-scan` 多看 Gradle 鎖定檔,放行、離開碼、帳與設定都沿用同一套。」
- **草稿內容**:`Projects/套件弱點推送前只提醒_計劃`(status: todo)打算用新增告警閘的依賴層跑 osv-scanner,只報新增、只提醒,並記著使用者原話「3先只提醒」。
- **這份的走法**:Gradle 走整份查、會擋,`related` 與 PRIOR-ART 都沒提那一份。
- **建議**:兩份互相連結,寫明 Gradle 這一塊改由本計劃處理、草稿還剩哪些生態系。
- ⚠ 那句「先只提醒」是否也管到 Android,交編排者判。

## F4 落點說明跟兩篇筆記的負責範圍對不上
severity: minor
blocking: 否 — 寫回位置的整理,不影響實作結構
引句:「手冊與 [[Systems/linter精選目錄]]:怎麼接鎖定、改了套件要重寫鎖定檔、連去哪裡抓什麼。」
- **套件漏洞閘**:`responsibility` 寫「查 C# 套件」「不負責 .NET 以外的語言」(該篇第 6 行)。這份落進去後要改這一欄,「不涵蓋」節的「Android 的相依掃描另外做」也要改,計劃沒提。
- **linter精選目錄**:它是各棧 linter 的目錄。鎖定檔怎麼接、資料庫從哪抓,屬於這道閘的現況。
- **建議**:操作脈絡寫進 `Systems/套件漏洞閘`,目錄那篇只留一行指過去。

不對齊共 4 條,其中 major 0 條
