severity: minor

我沒有找到會讓讀者接錯或誤以為有檢查的矛盾。計劃〈範圍〉4 逐項和三篇 lands_in 在工作樹裡都有落實,我另外把技能文件〈檢查閘接法〉從頭到尾實跑了一遍。留下來的都是漏同步一句或措辭問題。

### F1 計劃說 Kotlin 那條既有說明要同一次改寫,工作樹沒改
severity: minor
blocking: 否,Kotlin 的包裝函式 `_kt_lint_unwired` 還在,舊句子字面仍然成立,只是沒反映共用判斷函式
引句:「Kotlin 沒接的那條既有說明在這一篇,抽成共用函式後同一次改寫」
`Systems/lint-declaration-health` 這次只新增兩行(Swift 的 WHY 和 PITFALL),原有行一行都沒動(`git diff` 顯示舊行刪除數為 0)。Kotlin 的 WHY 還寫著「_kt_lint_unwired 一支判斷,看兩支宣告檔有沒有 kt 鍵」(`docs/lumos-toolchain-knowledge/Systems/lint-declaration-health.md:36`)。新的 Swift WHY(`:40`)講了「抽成兩邊共用一支」,卻沒寫出共用函式的名字 `_lint_stack_unwired`(`scripts/lumos:44222`)。讀者從圖譜找不到共用函式的名字。
建議:在 `:36` 補半句「判斷委派給 `_lint_stack_unwired`」,或把計劃那句改成「不改舊句」。

### F2 技能文件叫人「從健檢拿範本」,但範本在幾種情況下不會印
severity: minor
blocking: 否,後果是使用者多查一步或多一次被擋,不會漏檢查
引句:「宣告檔放哪、範本從健檢拿(不在技能文件另貼命令)」
技能文件第 2 步寫「講檢查工具宣告的那一段會印一份可以照貼的宣告」(`skills/swift-idioms/SKILL.md:186`)。範本只在「有 .swift 檔、兩支宣告檔都沒有 swift 鍵」時才印(`scripts/lumos:44222-44236`)。以下兩種使用者拿不到範本,文件也沒說該怎麼辦:
- 已經手寫了一條沒帶 `--force-exclude` 的 swift 命令。
- 還沒有任何 .swift 檔,想先接線。

舊技能文件那個機檢對照表片段已拿掉,現在沒有任何地方列出完整命令。
建議:在第 2 步加一句,說明已有 swift 鍵時健檢不會再印範本,並列出必帶的三個要點(`--force-exclude`、`{LINT_FILES}`、`{LINT_SARIF_OUT}`)。這三項不是完整命令,不違反「命令只存一份」。

### F3 `linter精選目錄` 同一篇裡還有「未實裝跑過」的舊標題和缺 Swift 的端到端表
severity: minor
blocking: 否,只影響讀者對「Swift 驗過沒有」的印象
引句:「[[Systems/linter精選目錄]] 講 SwiftLint 的三處一起改:摘要裡 Swift 那一行、正文講崩潰的那一段」
計劃列的三處都改了(`:23`、`:66`、`:270`)。同一篇的 `## Swift/iOS` 標題仍寫「★尚無 Swift 消費端，未實裝跑過★」(`docs/lumos-toolchain-knowledge/Systems/linter精選目錄.md:267`)。第 23 行摘要已寫 2026-09-13 實跑過、2026-12-18 實測,第 70-79 行的端到端實測表也沒有 Swift 一列。
建議:標題改成「尚無 Swift 消費端」並指到本計劃〈實測〉,或在端到端表補一列 Swift。

### F4 快照怎麼處理設定檔,Systems 裡只有「已解決」的說法,沒有指到新開的問題單
severity: minor
blocking: 否,問題單、技能文件、`lint-declaration-health` 的 PITFALL 都已記錄,只是講快照設計的那篇沒連過去
引句:「不修閘的快照路徑:設定檔裡不帶萬用字元的排除、以及」
`Systems/pitfalls-lint-adapter` 講快照設計的段落(`:104`、`:109`)寫「從被掃的檔案往上找設定檔」「補祖先目錄的設定檔」,語氣是這件事已解決。新問題單說的是:相對專案根的排除或納入,經過閘就不生效。這兩段沒有連到那張問題單。從快照設計那篇進來的讀者,會以為設定檔的排除經過閘就能照常運作。
建議:在 `pitfalls-lint-adapter` 的 `:109` 補一句「相對排除與納入不生效,見 [[Issues/新增告警閘的快照路徑讓工具設定檔的相對排除失效]]」。

### F5 REVISIT 的動作只涵蓋一半,另一條的篩選方式沒講
severity: minor
blocking: 否,REVISIT 目前仍可執行,只是收尾會漏掉一句文件
引句:「REVISIT:[when-status:Issues/新增告警閘的快照路徑讓工具設定檔的相對排除失效=done][by:2027-06-18]」
- 第三條的條件可執行:該問題單存在,`status: open`,`done` 是合法值。
- 動作只寫拿掉技能文件「排除項目要寫成萬用字元樣式」的限制,以及健檢建議裡那一句。
- 技能文件同時還有「`included` 的寫法在這道閘不生效」(`SKILL.md:203` 附近)和「已知的洞」相關說明,問題單也寫了「只納入沒有繞法」。閘修好後這幾句會一起過時,REVISIT 沒列。
- 第一條要「查治理帳裡 Swift 專案推送時沒檢查到、自動放行的紀錄」。帳在 `docs/.governance-log.jsonl`,事件是 `gate=lint-new`、`kind=fail-open`(`scripts/lumos:56045-56075`)。「Swift 專案」怎麼從事件裡篩出來沒講,事件只有原因文字。
建議:第三條補上 `included` 與已知的洞相關句子;第一條寫明篩選方式(例如原因文字含 swiftlint)。

### F6 技能文件〈怎麼接〉第 1 步和第 3 步有兩句不夠精確
severity: minor
blocking: 否,措辭問題,工具實際行為與已知的洞段落一致
引句:「接好之後怎麼驗(lint-check --smoke,再故意加一個強制 try 跑一次 lint-new 看有沒有擋)」
- 第 3 步最後一句「看完把那個提交拿掉」沒說怎麼拿掉。使用者在自己的專案裡照做,不知道要用 reset 還是 revert。
- 我在自造 repo 實跑,`lint-new` 除了 `force_try` 還擋下 `identifier_name`(變數名 `y` 太短),因為預設規則會一起報。文件只說「應該看到擋下與那支檔名」,沒提預設規則可能多列幾條。
- 第 1 步寫 Linux 上「回報沒檢查到,不是通過」(`SKILL.md:185`)。這句對手動跑指令成立,但推送前會放行。「已知的洞」段落(`:212`)有講清楚,第 1 步沒指過去。
建議:第 3 步改成「用 `git reset --hard HEAD~1` 丟掉這個實驗提交(確認工作樹沒有別的未提交內容)」,並補一句「預設規則可能多列幾條」。第 1 步在「不是通過」後加「(推送前會放行並記帳,見下方已知的洞)」。

## 驗過成立
- 〈範圍〉1:共用函式 `_lint_stack_unwired` 存在,Kotlin 的 `_kt_lint_unwired` 改成包裝呼叫它,Swift 的 `_swift_lint_unwired` 同樣呼叫它(`scripts/lumos:44214-44249`)。
- 〈範圍〉2:健檢 F 段 Kotlin 與 Swift 各自獨立判。有 eslint 設定時 Swift 照印,不接在 eslint 後面當否則。任一則成立就不印通用的「沒有接 linter」(`scripts/lumos:4590-4612`)。
- 〈範圍〉2:`init` 收尾印提醒並指到 `lumos doctor`,不寫宣告檔。我實跑 `init --name demo --no-hooks` 確認有印,`.lumos/lint.json` 沒被建立。
- 〈範圍〉3:`_SWIFT_LINT_TEMPLATE_CMD`、`_SWIFT_LINT_TEMPLATE_HOME`、`_SWIFT_LINT_UNWIRED` 都存在,範本內容與計劃逐字相同。我實跑 `doctor` 時印出的範本也與常數一致。
- 〈範圍〉4 技能文件:新增〈檢查閘接法〉,機檢對照表最後一列已改成指到新節,技能文件裡沒有另貼命令。
- 〈範圍〉4:`linter精選目錄` 的三處、`iOS與Node後端補棧_計劃` 的待辦補句、總路線的 PRIOR-ART 與第 1 層列與〈依據來源〉,都已改成計劃講的內容。總路線也記下了四塊的切法。
- 〈範圍〉4:`_LINT_STACK_ADVICE["swift"]` 指到〈檢查閘接法〉(`scripts/lumos:43562`)。
- 計劃列的測試 `t_swift_lint_unwired_hint`、`t_swift_lint_template_valid`、`t_doctor_lint_kotlin_hint`、`t_init_kotlin_lint_hint`、`t_doctor_lint_templates_pass_lint_check`、`t_lint_new_swiftlint_real_blocks_new`、`t_lint_new_swiftlint_real_excluded` 在 `scripts/test_lumos.py` 都存在。`t_swift_lint_template_valid` 守了節名、不另貼命令、建議文字有講排除寫法三件事。
- 使用者流程實跑走得通:`doctor` 印出範本,存成 `.lumos/lint.json` 後 `lint-check --smoke` 通過,加 `try!` 提交後 `lint-new --diff HEAD~1..HEAD` 擋下並列出檔名、行號、規則名與放行指令。
- 兩篇新問題單的症狀、根因、繞法與技能文件、`lint-declaration-health` 的 PITFALL 一致。`lint-declaration-health` 的 PITFALL 帶了 `[同族:]` 連到第一張問題單。
- 與 `新增告警閘_計劃`、`pitfalls-lint-adapter:110`、`前端框架從vue分出_計劃` 在「SwiftLint 跑得起來」和「偵測表先不收 eslint 以外」上沒有矛盾。`lumos-cli-lifecycle` 的 init 段已補 Swift 一句。
- 〈範圍〉4 沒列、但搜 `swiftlint` 整個 repo 找到的 `skills/`、README、`configs/` 沒有第二處講 SwiftLint 接法。`skills/lumos-project-notes/commands/07-安裝維運.md` 的接線表只列 C#,沒有過時的 Swift 說法。
- 總路線的 `REVISIT:2027-01-18` 動作明確、可執行。第二條 REVISIT(測試執行器的「跳過」狀態)可執行。

總結:最高等級 minor,blocking 共 0 條
