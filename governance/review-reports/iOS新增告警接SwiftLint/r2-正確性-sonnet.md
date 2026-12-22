severity: minor

### F1 計劃說「命令列入口會把專案根換成真實路徑」,但 `--repo` 給捷徑路徑時不成立,會誤擋
severity: minor
blocking: 否,推送前掛鉤傳的是 `git rev-parse --show-toplevel` 的真實路徑,一般使用路徑不受影響;只有手動給 `--repo` 又給捷徑路徑時才壞
引句:「專案放在經過捷徑的路徑時,從命令列跑仍然對得上(命令列入口會把專案根換成真實路徑),只有直接呼叫判定函式又沒先換的呼叫端會壞」
問題:`_anchor_repo_root`(`scripts/lumos:45847`)沒有換成真實路徑。`--repo` 直接 `Path(repo)`,否則取 `Path.cwd()`。命令列能對上,只是因為 cwd 本來就是真實路徑,不是入口做了轉換。
驗證:
- 在 `/tmp/…/p1` 的 SwiftLint 專案跑 `python3.14 scripts/lumos lint-new --repo /tmp/…/p1 --diff HEAD~1..HEAD`,檔名變成 `tmp/…/.lumos/lintbase-xxx/head/Sources/Alpha.swift`。
- 對 `b`、`d` 這兩個「只有既有告警、沒有新增」的專案用 `--repo /tmp/…` 跑,閘誤判為 blocked,各列 2 條「新增」。
- 同一專案改用 `--repo /private/tmp/…` 就是 clean。
- 誤擋時印出的 `lint-waive` 指令帶著含快照前綴的假檔名,放行也放不到真檔。
建議:
- 〈依據來源〉那段改成實話:對得上的條件是「cwd 是真實路徑,或 `--repo` 給真實路徑」。
- 把「`--repo` 給捷徑路徑會誤擋」另記成一篇 Issue(跟兩篇既有 Issue 同級),或在 `cmd_lint_new` 對 `--repo` 做 `resolve()`。
- 不要再讓計劃把它說成已被入口處理好。

### F2 技能文件與〈實務隱患〉把根設定檔的來源寫成「現在工作目錄那一份」,實際是提交裡的那份疊在工作目錄那份上
severity: minor
blocking: 否,日常工作目錄與被推的提交一致時行為相同;只是文字不精確,極端情況會漏擋
引句:「閘在專案根執行命令,SwiftLint 讀到的是工作目錄裡專案根那份 .swiftlint.yml(改動前後兩版都用現在這一份,不是各自那一版的)」
問題:`_lint_copy_configs`(`scripts/lumos:55056`)會把 `.swiftlint.yml` 從 `config_ref` 提交複製進快照,SwiftLint 又在專案根讀工作目錄那份。兩層同時生效。
驗證:
- F1 專案:提交裡的設定 `disabled_rules: [force_try]`,未提交的工作目錄設定 `disabled_rules: []`。新加 `try!` 的提交判 clean,提交裡的設定生效。
- F2 專案:提交裡的設定是空的,工作目錄設定停用 `force_try`。判 clean,工作目錄的設定也生效。
- 所以「只讀工作目錄那份」不成立。推別的分支、或工作目錄有未提交的設定改動時,有效規則是兩份的疊加,可能讓新增告警被漏掉。
建議:
- 文字改成「改動前後兩版共用同一份設定,來源是被推提交的那份,再疊上工作目錄的根設定;兩者不一致(未提交的設定改動、推非目前分支)時結果以疊加為準」。
- 這一條也寫進〈實務隱患〉。

### F3 S4 的測試實際守了條款沒寫的三件事,條款與測試對不上
severity: minor
blocking: 否,不影響行為,只是追溯對不上
引句:「S4 的測試順帶守三件事:指路常數講的節名在技能文件裡存在、技能文件不另存命令、健檢的建議文字有講排除項目的寫法;其餘文字靠審查」
問題:這三件事掛在 `t_swift_lint_template_valid` 的 ⑦⑧⑨,但 `[S4]` 條款文字只講「範本通過格式驗證、帶檔案佔位符與強制排除」。範圍 4 又標了 `[noclause:…]`。守護的行為沒有任何條款字面,日後有人改條款時不知道這三條斷言是承重的。
建議:補一條帶 `[scope:4]` 的小條款(例如「當技能文件缺〈檢查閘接法〉節或另貼了命令,系統應讓測試紅」),或把這三件事明寫進 S4。

## 驗過成立
- 四支綁定測試實跑全綠:`t_swift_lint_unwired_hint` 21 項、`t_swift_lint_template_valid` 9 項、`t_lint_new_swiftlint_real_blocks_new` 4 項、`t_lint_new_swiftlint_real_excluded` 3 項。
- 範本在含空白的資料夾(`Sources/My App/`)和含非 ASCII 的檔名(`Beta é.swift`)下照常擋下 `force_try`,檔名正確。
- 純刪檔、只改非 Swift 檔是 `no-files`;只加新檔、只重新命名且告警不變、在既有告警上方插一行,都判 clean;從空樹起算的首推判 blocked。
- 排除項目表:`Pods`、`Pods/**`、`Pods/Vendor` 在閘裡擋 2 條;`**/Pods`、`**/Pods/**`、`**/Pods/*.swift` 只擋 1 條(一般資料夾)。與〈實測〉那幾列一致。
- 設定檔排除 `**/Pods`、提交只改 Pods 時,是 `env-unavailable`、rc=3、訊息說「不算乾淨」,與計劃相符。
- `parent_config` 指向同層另一份檔、`included: [Sources]` 都不影響擋下 `force_try`。
- 判斷函式 `_lint_stack_unwired` 與 `_swift_lint_unwired`(`scripts/lumos:44222`、`:44246`)對工具鏈本體、壞宣告、已有鍵的判斷與 S3 一致。
- 健檢的分支順序(`scripts/lumos:4594`、`:4605`)讓 Swift 那則跟 Kotlin、eslint 各自獨立,通用「沒有接 linter」那則在 Swift 或 Kotlin 沒接時不印,符合 S1、S8。
- 範本命令只存在於 `scripts/lumos` 一處,技能文件與其他圖譜筆記沒有另貼。
- `lint-check --smoke` 對範本宣告回 `冒煙通過`。
- 資料狀態五問:
  - 新舊版本互讀:宣告檔只多一個 `swift` 鍵,舊版工具讀得動。
  - 寫到一半:沒有,不寫任何使用者檔案。
  - 衍生資料:沒有。
  - 時間:只有 REVISIT 帶日期。
  - 不可逆:沒有。

另外要說明:我跑 `grep -rn` 找範本命令是否只存一份時,輸出誤帶出 `governance/review-reports/iOS新增告警接SwiftLint/` 下 r1 幾份報告的三兩行命中文字。我沒有打開那些檔,也沒有把內容用在上面任何一條發現。

總結:最高等級 minor,blocking 共 0 條
