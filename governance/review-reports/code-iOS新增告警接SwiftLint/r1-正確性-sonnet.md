severity: major

### F1 技能文件的驗證步驟會把剛存好的宣告檔一起刪掉
severity: major
blocking: 是,照文件做會弄丟使用者的宣告檔,之後閘看不到任何 Swift 告警
引句:「看完丟掉這個實驗提交：確認沒有別的未提交內容後跑 `git reset --hard HEAD~1`。」
依據: repro: 照〈檢查閘接法〉做:範本存成 `.lumos/lint-project.json`、在 `App.swift` 加一個 `try!`、兩者一起提交、跑 `lint-new`、再 reset
```
擋下:HEAD~1..HEAD 帶進了新的問題(1 條新增告警)(狀態 blocked)
HEAD is now at 93f7651 base
$ ls .lumos
config.json          ← lint-project.json 不見了
```
- **失敗場景:** 步驟 2 存了宣告檔,但三步裡沒有一步叫使用者先提交它。步驟 3 只說「提交」,使用者用 `git add -A` 就把宣告檔(連同剛寫的 `.swiftlint.yml`)放進實驗提交。
- **為什麼提醒擋不住:** 此時工作目錄是乾淨的,「確認沒有別的未提交內容」會通過,reset 一跑兩者都沒了。
- **建議:** 步驟 2 之後先單獨提交宣告檔與設定檔。實驗改用臨時分支或臨時 worktree,不教 `reset --hard`。健檢建議文字的第 ③ 步一併改。

### F2 專案外或沒提交的 parent_config 會讓閘安靜漏報,跟直接跑不一致
severity: major
blocking: 是,會放過專案設定明明要抓的告警,而且沒有任何提示
引句:「整棵取出來跑，設定檔怎麼寫就怎麼生效，跟平常直接跑一致。」
依據: repro: `.swiftlint.yml` 寫 `parent_config: ../org.yml`;`org.yml` 在 repo 外,打開 `opt_in_rules: [force_unwrapping]`;第二個提交加一個 `x!`
```
閘:
  - Sources/A.swift:2 [identifier_name] ...      ← 沒有 force_unwrapping
專案根直接 swiftlint lint:
  A.swift:3:17: warning: Force Unwrapping Violation ... (force_unwrapping)
  A.swift:2:18: warning: Identifier Name Violation ... (identifier_name)
```
- **原因:** 取出的樹在暫存區,`../org.yml` 不存在。SwiftLint 沒有報錯,退回不含那條規則的設定;範本帶 `--quiet`,閘的輸出也看不到任何警告。
- **反方向也成立:** 上層設定是用來停用 `force_try` 時,直接跑是 0 條,閘卻擋下。
- **影響範圍:** 團隊用 monorepo 上層或共用目錄放基底設定時會中。我的推論是被 `.gitignore` 的上層設定也一樣(不在取出的樹裡);這一種我只跑了無法分辨結果的案例,沒有證實。
- **建議:** 〈已知的洞〉與計劃寫明「上層設定必須在 repo 內且已提交,否則閘會安靜用別的規則」,並拿掉「怎麼寫就怎麼生效」這類全稱說法。更好的做法是健檢看到指向 repo 外的 `parent_config` 時提醒。

### F3 專案內附的工具稍舊時,照範本接完會永遠顯示乾淨,文件沒講
severity: major
blocking: 是,使用者照步驟驗過「有擋」,實際推送那一道卻放行
引句:「加一個 try!、提交後跑 lumos lint-new --diff HEAD~1..HEAD,看它有沒有擋。」
依據: repro: 取 `6ce56aafa~1` 的 `scripts/lumos`(認得整專案宣告,還沒有少斜線修正),同一組提交分別用舊版與新版跑 `lint-new --diff HEAD~1..HEAD`
```
舊版: rc 0  ✓ HEAD~1..HEAD 沒有新增的告警(狀態 clean)
新版: rc 1  Sources/A.swift:3 [force_try] ...(狀態 blocked)
```
- **失敗場景:** 步驟 3 用的是全域 `lumos`,會擋。推送掛鉤跑的是專案自己的 `scripts/lumos`;舊版把少斜線的位置對不回檔案,而 `--lenient` 讓全部告警都是 warning,於是整批丟掉、判成乾淨。
- **現有提醒補不到:** N3 只檢查內附工具有沒有 `lint-project.json` 字樣,這種版本有(23 處),不會提醒。
- **目前普遍性:** 主 repo `/Users/enzo/harness/lumos-toolchain/scripts/lumos` 現在還沒有這個修正,所以合併前裝過的消費專案都是舊版。
- **未驗:** 我沒有端到端跑一次推送掛鉤。
- **建議:** 計劃〈實務隱患〉已承認這一點,但使用者看得到的建議文字與〈已知的洞〉沒寫。兩處都加「先 `lumos update`」,驗證步驟改用專案內附那一支;或把 N3 的判準擴到這個修正。

### F4 驗證步驟的「提交」在裝了掛鉤的專案會被擋
severity: minor
blocking: 否,有明確錯誤訊息,不會靜默壞掉
引句:「3. 驗：故意在一支檔加一個 `try!`、提交，跑 `lumos lint-new --diff HEAD~1..HEAD`」
依據: repro: 同一個 Swift 骨架加上 `-c core.hooksPath=<本分支>/scripts/hooks` 提交那支 `.swift`
```
擋下:這次 commit 改了程式碼,但知識筆記一個字都沒動。
```
- **失敗場景:** `lumos init` 過的專案預設裝這道掛鉤,照步驟做到第 3 步就卡住,只剩 `--no-verify`,而它會留紀錄。
- **建議:** 寫明這個實驗要在沒掛鉤的臨時複本做,或明講怎麼處理。可與 F1 一起改。

### F5 健檢依技術棧指路那一句的節名沒有測試守
severity: minor
blocking: 否,只是指路文字
引句:「"swift": "Swift 用 SwiftLint;接法照 swift-idioms 技能的〈檢查閘接法〉",」
依據: repro: 在臨時複本把這一句的節名改成〈不存在的節〉,跑 `-k swift_lint`
```
27 passed, 0 failed
```
- **不符之處:** 計劃說「指路的節名存在」由 S4 的測試守,但 S4 只查 `_SWIFT_LINT_TEMPLATE_HOME`。
- **建議:** S4 加一條對 `_LINT_STACK_ADVICE["swift"]` 的同樣斷言。

### F6 補棧計劃仍叫人把 SwiftLint 接進 lint.json
severity: minor
blocking: 否,舊計劃筆記的措辭
引句:「[[Projects/iOS與Node後端補棧_計劃]] 的 SwiftLint 待辦指到實測結果。」
依據: file: `docs/lumos-toolchain-knowledge/Projects/iOS與Node後端補棧_計劃.md:65`
- **現況:** 那一行仍寫「接進 lint.json 前先拿一份對照 diff 行號」,與這次「走整專案宣告、不要寫進 lint.json」相反,也沒有指到本計劃的實測。
- **建議:** 改成指向本計劃。

### 驗過成立
- **測試:** 子集 `-k swift`(77 過,含裝了 SwiftLint 0.65.1 的真跑)、`-k kotlin_hint`(9 過)、`-k kotlin_lint_hint`(10 過)、`-k lint_templates`(13 過),全部 0 失敗。全套沒跑。
- **翻紅:** 範本拿掉 `--lenient`,S11 如預期翻紅(`Old.swift` 被擋)。
- **設定寫法,實跑結果符合文件:**
  - `strict: true` 加 `--lenient`,只擋新增那一條。
  - `warning_threshold: 1` 沒有多出無位置的告警。
  - 中文加空白的檔名位置正確。
  - `git mv` 帶舊違規的檔判乾淨。
  - `.swiftlint.yaml` 不被讀取。
- **子資料夾設定:** `ios/.swiftlint.yml` 的 `excluded` 在 repo 根跑時不生效,`Pods` 會被擋。文件已寫「放專案根」,不另列發現。
- **圖譜鏡頭:** 這次派工沒有附固定席節點,我依指示沒有補算,所以沒有逐條判定。
- **角色鏡頭:** 沒有附任何角色卡,沒有可套用的內容。
- **沒驗:** 子模組、Linux、刪檔情境、推送掛鉤端到端。

### 給編排者
- **我造成的副作用:** 第一次在臨時 repo 跑 `lumos init` 沒帶 `--no-hooks`,它對 `/Users/enzo/harness/lumos-toolchain` 嘗試了 `git pull --ff-only`。因歷史分岔被拒,HEAD 沒動(reflog 最後一筆仍是 12-20);遠端追蹤資訊可能被 fetch 更新過。
- **清理:** 我的臨時目錄 `/tmp/lumos-seat-work/code-iOS新增告警接SwiftLint/正確性-sonnet` 已刪。`/Users/enzo/harness/lumos-ios-l1` 的 `git status` 只有原本就未追蹤的審查卷證資料夾。
