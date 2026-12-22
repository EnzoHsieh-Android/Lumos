severity: major

### F1 範圍沒涵蓋 swift-idioms 接線表那一列，落地後它會指人寫出接不上閘的命令
severity: major
blocking: 是，照那一列做出來的宣告不含檔案清單佔位符，閘不會真的執行它。
引句:「技能文件也只有一句命令片段,沒有完整可貼的宣告」
spec〈為什麼〉承認技能文件有一句舊片段，〈範圍〉4 卻只說「補一節〈檢查閘接法〉」，沒說要改掉那一句。
- file: `skills/swift-idioms/SKILL.md:173`，接線表最後一列寫「`swiftlint --reporter sarif --output <檔>` 登進 `.lumos/lint.json`（見圖譜 linter精選目錄 Swift 段）」。
- 這一句沒有 `lint` 子命令，也沒有 `{LINT_FILES}`。
- file: `scripts/lumos:4632` 說明不含檔案佔位符的命令「只記錄、不擋」。
- 新節落地後，同一份技能文件會有兩種接法。讀到接線表的人照做，閘就不會擋，也不會出聲。
- 這一列要改成指到新節。

### F2 可貼範本沒帶 `--force-exclude`，設定檔的 `excluded:` 對給檔案清單的命令無效
severity: major
blocking: 是，照範本接的專案，推送前會被「本來被自己設定排除」的檔擋下。
引句:「給檔案清單,不給資料夾」
spec 為了解決報告路徑問題改用檔案清單，卻沒查檔案清單對 SwiftLint 設定檔的影響。我在 SwiftLint 0.65.1 實測：
- 專案根有 `.swiftlint.yml`，內容 `excluded: [Gen]`。
- 命令 `swiftlint lint --quiet --reporter sarif --output … Gen/A.swift B.swift`，報告含 `Gen/A.swift` 的告警。
- 同一條命令加 `--force-exclude`，報告只剩 `B.swift`。
- 閘只把改動檔放進快照，也會帶進 `.swiftlint.yml`，所以改到 Pods、Carthage、`*.generated.swift` 這類已排除的檔，就會報出新增告警並擋推送。
- 〈實務隱患〉列了很多洞，唯獨沒提這個，驗收條款 S4 與 S6 也都沒涵蓋。
- 這是接手的人一定會踩的洞，範本與技能文件都該處理。

### F3 spec 引用的「Swift 段」有三處，只說換掉一處，其餘會留下舊說法
severity: major
blocking: 是，同一個目錄筆記會同時寫「直接進 lint.json」和新實測的檔案清單寫法。
引句:「[[Systems/linter精選目錄]] 的 Swift 段換成這次的實測」
file: `docs/lumos-toolchain-knowledge/Systems/linter精選目錄.md` 裡有三處講 SwiftLint 接法：
- `:23` 的 KEY 寫「★內建 `--reporter sarif` 可直接進 lint.json★」，並帶 2026-09-08 補棧的歷史實測。
- `:66` 的坑段寫崩潰 133，結尾還有「接 Swift 專案的命令要自己帶上工具鏈路徑」。這跟 spec 的範本不一致：範本沒帶任何工具鏈路徑，spec 也沒交代這句要刪還是要補範本。
- `:270` 的表格列寫「接進去先拿一份 SARIF 對照 diff 行號對不對」，並提 uri 絕對路徑與 startColumn 的小坑。

spec 沒說三處各怎麼改，也沒說 #5698、#5699 這兩個小坑是否仍成立。實測只看到「給資料夾時路徑少一段」，那是另一個現象。待辦的收口見 F4。

### F4 補棧計劃與驗證筆記留的「接進 lint.json 前先對照 diff 行號」待辦，spec 沒說是否收掉
severity: minor
blocking: 否，只是待辦懸空，不會讓程式做錯。
引句:「第 1 層另外三塊各開計劃,不在這篇」
- file: `docs/lumos-toolchain-knowledge/Projects/iOS與Node後端補棧_計劃.md:65` 的「SwiftLint SARIF 兩個已知小坑…接進 lint.json 前先拿一份對照 diff 行號」。
- file: `docs/lumos-toolchain-knowledge/Verification/2026-09-08_iOS與Node補棧合成樣本測試.md:44` 的「沒驗的」清單。
- spec〈實測〉只驗了行號對 force_try 第 5 行，沒有逐項說明 startColumn 型別與 uri 兩個小坑。這兩處不在 lands_in，也不在〈範圍〉。
- 應明說這份計劃算不算收掉，並在原處補一句回指。

### F5 總路線第 1 層寫「初始化產設定、基準比對」，spec 改成相反做法卻沒交代落差
severity: major
blocking: 是，總路線是接手者的入口文件，會跟這份計劃直接矛盾。
引句:「不替使用者寫宣告檔(既有家規:宣告了沒裝的工具會讓健檢一直唸、讓閘拿到壞宣告)。」
有三處會被讀到舊說法：
- file: `docs/lumos-toolchain-knowledge/Projects/iOS平移總路線_計劃.md:76`，第 1 層寫「SwiftLint 的 SARIF 接進新增告警閘(初始化產設定、基準比對)」。
- file: `docs/lumos-toolchain-knowledge/Projects/iOS平移總路線_計劃.md:41` 的 PRIOR-ART 與 `:101` 的依據表，把「基準檔可濾掉既有告警」當借 SwiftLint 的理由。
- spec〈不做〉明說不用基準檔也不替人寫宣告檔，但〈範圍〉和 lands_in 都沒包含總路線。
- 另外「第 1 層切成四塊」只存在這份 spec，總路線沒記。
- 總路線至少要把那一格改成已降級的說法，並列出四塊與本計劃的對應。

### F6 lands_in 選錯家：健檢 F 段與 Kotlin 沒接提醒的說明住在 lint-declaration-health
severity: minor
blocking: 否，是歸屬與文件精度問題，不會讓程式做錯。
引句:「落在 [[Systems/lumos-cli-lifecycle]]。」
- file: `docs/lumos-toolchain-knowledge/Systems/lint-declaration-health.md:36` 已有一條 WHY 專講 Kotlin 沒接的提醒。內容包括 init 收尾與健檢 F 段共用 `_KT_LINT_UNWIRED`、`_kt_lint_unwired`，以及沒宣告時取代通用那則。
- 該節點的 about_code 是 `scripts/lumos`。
- `lumos-cli-lifecycle` 的 responsibility 明寫只管安裝、更新、初始化與拆除，不管檢查邏輯。它只在 `:201` 有 eslint 的 init 一句。
- 〈範圍〉1 的判斷函式落在 `linter精選目錄`，但該節點的 about_code 是 detekt 設定那類檔，也不管 `scripts/lumos`。
- 建議把 lands_in 換成 `Systems/lint-declaration-health`，init 那行另提 lifecycle `:201`。
- 同時，該筆記 WHY 提到的「一支 `_kt_lint_unwired`」在抽成共用函式後會變成過時說法，spec 沒要求同步。

### F7 Swift 加 Kotlin 同時沒接時的行為，spec 沒寫，但先紅的測試已經寫了
severity: minor
blocking: 否，測試會把行為釘住，但 spec 與程式的改法不一致。
引句:「Swift 沒接的那一則印了,通用那一則就不再印(Kotlin 既有同樣的避開),免得同一件事講兩次。」
- file: `scripts/test_lumos.py:122647`，測試⑤要求兩則都講、兩份範本都印。
- file: `scripts/lumos:4598`，現行 `elif not declared and _kt_unwired: pass` 只認 Kotlin，沒有 Swift。spec 的驗收條款沒有「Swift 加 Kotlin」這一條，也沒有對應的預期值列。
- 這是 spec 的缺口：條款漏了，而且須讓 `elif` 兼顧兩個棧。
- 另一處：Flutter 與 React Native 專案本來就會有 `ios/…/AppDelegate.swift`，每個這類專案健檢都會多一則 Swift 沒接的提醒。spec 的 S3 與〈實務隱患〉都沒討論這種誤提醒。

### F8 〈實務隱患〉對設定檔的說法與程式不符
severity: minor
blocking: 否，錯的是文件精度。
引句:「閘只會把專案根目錄名叫 .swiftlint.yml 的設定檔帶進比對用的快照」
- file: `scripts/lumos:54983` 的 `_LINT_CONFIG_GLOBS` 含 `.swiftlint.yml`。
- file: `scripts/lumos:55000` 的 `_lint_support_dirs` 取被掃檔的所有祖先目錄，各層的 `.swiftlint.yml` 都會被複製。
- 所以子目錄的巢狀設定也會被帶進去，不只根目錄。
- 這跟〈不做〉所說「巢狀設定是第 7 層」的邊界有衝突，應照實寫成「帶進各層，但是否照 SwiftLint 的巢狀合併語意運作沒驗」。
- 「`.yaml` 副檔名不會被帶進去」這句也沒說 SwiftLint 本身認不認 `.yaml`。

### F9 技能文件〈檢查閘接法〉的內容清單漏了接手的人必問的事
severity: minor
blocking: 否，是內容完整度。
引句:「完整範本、為什麼給檔案清單、三個已知的洞」
對照 `skills/csharp-idioms/SKILL.md:145` 以後的同名節，該節含更新順序、PATH、時間預算、驗接好沒的指令。spec 的 Swift 清單沒有：
- 怎麼裝：`brew install swiftlint`，以及版本差異。
- 設定檔放哪：`.swiftlint.yml` 在專案根目錄、會被閘帶進快照。
- `--force-exclude`：見 F2。
- CI 的 Linux 機器跑不跑得了 SwiftLint，以及它在 CI 是否被當成「沒檢查到」自動放行。
- 跟 Xcode 建置階段 Run Script 的 SwiftLint 的關係。那邊是整專案掃描，這邊是改動檔的新增告警差集，兩個結果不一定一致。
- 驗接好沒的步驟：`lumos lint-check --smoke` 與開分支加一個 `try!` 看會不會擋。
- 先更新工具再加宣告的順序。

### F10 驗收 S6 靠本機有沒有裝 SwiftLint，CI 上不會真跑
severity: minor
blocking: 否，spec 自己承認。
引句:「條款 S6 那支測試在沒裝 SwiftLint 的機器(包含 CI)上不會真的跑;測試要印出跳過,不能安靜地算通過。」
- file: `scripts/test_lumos.py:122650` 的測試只印略過字樣，並不是機械可判的跳過；閘看的是結束碼，空殼測試結束碼為 0 照樣放行。
- spec 把「只印字」寫成補償，沒有給回頭條件（例如哪天 CI 加 macOS 工作就改成必跑）。
- 依 repo 的承認風險規則，這句該帶 `REVISIT:`。

### 其餘節
- 〈白話〉：已讀，無 finding。
- 〈需求原話〉：已讀，無 finding。第二條已誠實標明「使用者還沒看過這個切法」。
- PRIOR-ART、RETIRE-IF：已讀，無 finding。
- 預期值表：已讀，無 finding。標「編排者推定」與「比照 Kotlin」的列都誠實標示來源。S5 為 `[keeps]`，沒有獨立預期值列，可接受。
- 〈實測〉：已讀，無 finding。第 6 列 IceCubesApp 數字我沒重跑，不能證實或推翻；第 1 列的行為與 `t_lint_new_swiftlint_real_blocks_new` 一致。
- 〈不做〉：已讀，無 finding。「推送前對沒檢查到自動放行並記帳」這句與 `linter精選目錄:66` 一致。回合結束白名單那段，我只核對了 `scripts/lumos:52030` 起「工作樹模式不跑」的分支存在，沒有實跑。
- 回退：已讀，無 finding。
- 圖譜合約：lands_in 兩篇中只有 `lumos-cli-lifecycle` 有 `★INVARIANT★ re-inject 只覆蓋 sentinel 之間 body`。這份設計不動 CLAUDE.md 注入，不影響。判斷依據是它只改 init 收尾印字，不寫任何使用者檔案。
- 〈依據來源〉：已讀。第 1 列官方連結沒有逐字核對，第 3 列「閘只讀 SARIF」與第 5 列的實測都有來源可查。
- 實務隱患：已讀，除 F2、F7、F8 外，其餘各項（金流、對外送出、不可逆、命令太長、不分等級）與程式行為一致，無 finding。

總結:最高等級 major,blocking 共 4 條
