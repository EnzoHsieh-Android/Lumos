---
type: project
status: done
created: 2026-12-26
updated: 2026-12-27
tags:
  - type/project
  - status/done
  - scope/stack-knowledge
lands_in:
  - Systems/android-e2e-acceptance
  - Systems/ios-e2e-acceptance
related:
  - "[[Projects/iOS平移總路線_計劃]]"
  - "[[Projects/iOS端到端驗收工具_調研]]"
  - "[[Projects/Android端到端驗收_計劃]]"
  - "[[Projects/多模組設定漏列模組要講_計劃]]"
  - "[[Projects/模擬器自動開關與裝置分工_計劃]]"
---
# iOS端到端驗收_計劃

## 白話

[[Projects/iOS平移總路線_計劃]] 第 6 層第一塊。Android 改了 App 之後,推送前要在實機上走一遍操作流程、比對截圖,留一份「這一版驗過」的紀錄,沒有就擋。這次讓 iOS 專案也有同一道:在模擬器上跑同樣的兩塊。怎麼判過不過、怎麼記、怎麼放行、怎麼按功能挑著跑,規則都沿用 Android 那一套;新寫的是碰模擬器的執行腳本、iOS 的設定鍵、推送前認「驗收設定沒涵蓋的檔」,以及把畫面上的字換成 iOS。

## 名詞

- **驗收設定**:`.lumos/macrobench.json` 的 `e2e` 段。
- **查證紀錄**:`.lumos/e2e-records/<指紋>.json`,寫著這一版驗過沒有。
- **指紋**:App 程式、驗收素材與驗收設定的內容算出來的一串編號;內容變了就要重驗。
- **執行腳本**:在專案裡跑、負責建置安裝與跑流程的那支;跑完把結果交給 `lumos android-e2e judge` 判。
- **App 套件夾**:Xcode 建出來的 `.app`。它是一個資料夾,不是單一檔案。
- **放行**:人或代理用 `lumos android-e2e waive` 寫下理由,讓沒過的這一版可以推。推送檢查因為有通過的紀錄而不擋,這裡寫「不擋」,不叫放行。
- **零檢查**:流程裡沒有任何算數的檢查。整套跑過之後,跟主線比是新的那支流程零檢查就擋;舊流程只提醒。
- **開場掛鉤**:`scripts/hooks/claude/lumos-entry-hook.py`,開會談時提醒還有幾筆 AI 放行沒人看過。
- **截圖工具包**:maestro-visual-toolkit,裝在專案的 `.maestro/` 裡。

## 需求原話

- 2026-12-26:「比照Android的E2E流程，排在後面做，調研適合的工具」
- 2026-12-26:「可以升、沒有」(可以升級 Maestro;沒有實體 iPhone)
- 2026-12-26:「IOS ok 推」(iOS 的操作流程與截圖可以在模擬器上驗)

## 實測(2026-12-26,Xcode 27.3、iOS 27.3 的 iPhone 17 模擬器、Maestro 2.14.0)

工具本身能不能用,見 [[Projects/iOS端到端驗收工具_調研]]。這裡只列這份計劃另外量的:

- **建出的跟裝上的一樣**:App 套件夾逐檔算雜湊,建出的、裝到模擬器上的、跑完一次流程再讀的三份相同;換裝另一份 App,雜湊就不同;沒裝時 `simctl get_app_container` 回 2。用的是自己編的小 App(6 個檔)。
  - 換成真的 Xcode 專案(含本地套件與內嵌框架)再量:內容全同,但 `simctl install` 會拿掉動態函式庫的可執行權限(主程式的留著)。所以雜湊不記權限。
- **測試資料夾不能照名字自動略過**:20 個開源 iOS 專案、約 5 萬支 Swift 檔。
  - 有匯入測試框架的檔約 9 成在名字以 `Tests` 結尾的資料夾底下。
  - 但 Element X 把 App 自己的程式放在 `ElementX/Sources/UITests/`;照名字略過的話,改了那支程式不會要求重驗。
  - Bitwarden 把將近 900 支測試直接放在正式程式旁邊,照資料夾名也略過不了。
- **沒列到的檔一律擋時,第一次要歸類多少**:同一批專案,專案根那一層扣掉點開頭的與 `.md` 之後剩 8 到 46 項,多數是 12 到 26 項。每項寫進 `app_dirs` 或 `non_app_dirs` 其中一張,寫一次。

PRIOR-ART:整套借用 [[Projects/Android端到端驗收_計劃]] 的判定、紀錄與放行,以及它選的 Maestro 與截圖工具包;工具比較在 [[Projects/iOS端到端驗收工具_調研]]。碰模擬器用 Apple 自帶的 `simctl`。不自建操作工具,也不另開一種紀錄格式。

RETIRE-IF:Maestro 支援實體 iPhone 而且手上有實機,就把「只在模擬器」這部分撤掉、改照 Android 的裁定走實機;或第一個接上的 iOS 專案跑滿三個月,放行的指紋數多過通過的指紋數,就降回只提醒。

## 範圍

1. 驗收設定多一個 `platform`,寫 `ios` 時改用 iOS 的設定鍵;不寫就是 Android,判定、指紋與擋下訊息一字不變。例外只有幾處不分平台共用的字樣,把「Android 端到端驗收」改成「端到端驗收」:推送掛鉤最後那段逃生路、開場掛鉤、體檢那一段的標題與提醒句、站錯資料夾的擋下訊息、擋下種類的名稱、指令說明與指令索引。
2. 新的執行腳本 `ios-e2e-run.sh`:在一台開著的模擬器上建置、安裝、跑操作流程與截圖比對,把結果交給既有的判定。
3. 沒有實體 iPhone 就不能驗的記憶體與效能兩塊,寫進 iOS 的設定就擋下並說原因,不默默略過。
4. 推送前的檢查對 iOS 專案照樣擋;改到「驗收設定沒涵蓋的檔」時也擋(Android 的這一條只認 Gradle 模組與建置檔,iOS 另有一條)。
5. 紀錄與畫面上的字標明是 iOS、是模擬器,叫人跑的指令是 iOS 那支腳本。
6. 使用說明、筆記與發放清單跟著補。 [noclause:只改說明;發放清單有既有測試守著]

## 做法

### 設定

`platform` 只收 `android` 與 `ios`。`ios` 時:

| 鍵 | 規則 |
|---|---|
| `bundle_id`(必填) | App 的識別碼;英數字、連字號、點 |
| `app`(必填) | 建出來的 App 套件夾,相對專案根,`.app` 結尾;路徑規則同 `apk` |
| `build`(必填) | 建置指令;要自己用 `-derivedDataPath` 把產物放在專案裡被 git 忽略的地方 |
| `simulator`(選填) | 模擬器的名字(例 `iPhone 17`);有 `visual` 時必填,因為基準圖跟機型綁在一起 |
| `app_dirs`、`exclude`、`non_app_dirs`、`shared_paths`、`flows`、`visual`、`visual_threshold`、`features` | 同 Android |

- 不收的鍵:`package`、`apk`、`adb_serial`、`macrobench`、`macrobench_cmd`、`stability`、`stability_checks`,以及 `features` 情境裡的 `macrobench`、`stability`。出現就擋,不管值是什麼。效能與記憶體那幾個的理由寫「要實體 iPhone 才驗得了」;其餘寫「這是 Android 的鍵」,並說 iOS 該用哪一個:`package` 對 `bundle_id`,`apk` 對 `app`,`adb_serial` 沒有對應的鍵,要固定機型寫 `simulator`(名字),要指定某一台用環境變數 `LUMOS_E2E_SIMULATOR`(UDID)。
- 同一份設定檔最外層的 `results_dirs`、`stability`、`stability_scenarios` 是另外兩個指令(效能與記憶體判定)在用的,不屬於 `e2e` 段,`platform` 是 `ios` 時照舊檢查、不擋、iOS 驗收也不讀。擋了的話,同一個 repo 裡已經在量 Android 效能的專案就不能接 iOS 驗收。
- 一個專案只有一段 `e2e`,所以同一個 repo 裡同時有 Android 與 iOS 兩個 App 時只能驗其中一個,見〈不做〉。
- **測試資料夾不自動略過**。既有的預設排除會略過 `src/` 底下名字以 `test` 開頭的資料夾(例 `App/src/testSupport/`),那是 Android 建置工具才有的保證;`platform` 是 `ios` 時整個不套用,算指紋、挑功能與推送前三處一起。要略過就在 `exclude` 明寫。`app_dirs` 底下有名字以 `Tests` 結尾、又沒被 `exclude` 包住的資料夾時,`lumos macrobench --check-config` 印一行提醒,只列最外層的(`FooTests/BarTests` 只算 `FooTests`),最多 10 個並附總數,說「確定不進 App 的寫進 `exclude`,不然只改測試也要重驗」。資料夾從 git 追蹤的檔推出來再排序,不走工作目錄(不然 `.build/checkouts` 裡相依套件的測試會佔滿名額)。只提醒、不擋。執行腳本開跑時也會叫這個檢查,回 0 時要把提醒那行轉印出來(Android 那支回 0 時什麼都不印)。

### 執行腳本

`scripts/templates/ios-e2e-run.sh`(新增),用法、旗標與回傳碼同 Android 那支;不收 `--no-perf`、`--no-memory`(沒有那兩塊)。

1. **挑模擬器**:只看開著的(`simctl list devices booted -j`),而且只收系統是 iOS 的那幾組;手錶、電視的模擬器不算。順序是環境變數 `LUMOS_E2E_SIMULATOR`(UDID)、設定的 `simulator`(名字要整個相同)、剛好只開一台。前一項有給就只看那一項,對不到不往下退:設定寫 `iPhone 17`、只開著一台 iPad 時要擋,不能拿 iPad 來跑。對到零台或多台就擋下;零台時印可以照抄的 `xcrun simctl boot` 指令。腳本不自己開關模擬器。環境變數指定的那台,名字跟設定的 `simulator` 不同也擋。
2. **開跑前檢查**:同 Android,少掉鎖屏與記憶體工具那幾項。另查 `xcrun simctl` 跑得起來、Maestro 是 2.12 以上(更舊的在 Xcode 27 開不起來)。版本拆成數字逐段比,不比字串(字串比會放過 `2.9.0`);印出來的東西找不到版本號就擋下,說讀不懂。有截圖時查工具包的 `visual-env.sh` 是 iOS 版(`PLATFORM=ios`)、`MAESTRO=` 指的檔名就叫 `maestro`(工具包固定叫這個名字)。`app` 要是被 git 忽略的產物(下一步會先刪掉它;底下有進版控的檔、路徑經過捷徑都不收)。流程與截圖流程開頭寫死的 `appId` 要等於 `bundle_id`;沒寫或用變數的不管。還沒開跑就被中斷時回 2、說沒寫任何東西。
3. **模擬器鎖**:放 `~/.cache/lumos/ios-e2e-lock/<UDID>`,做法同 Android 的裝置鎖。
4. **建置與安裝**:先刪掉 `app` 指的舊套件夾再跑 `build`,刪不掉就算建置失敗;不刪的話,指令接了管線吃掉失敗、或產物放到別處時,會拿上次的舊 App 驗過。`simctl install` 之前先讀 `Info.plist` 的識別碼,跟 `bundle_id` 不同就讓安裝那一步算失敗並說原因,不然會裝了一個、驗到模擬器上舊的另一個。
5. **三份雜湊**:建出的、裝上後讀的、全部跑完再讀的。App 套件夾的算法:列出裡面所有檔與符號連結,照路徑位元組排序;一般檔記「路徑、內容雜湊」(不記可執行權限:安裝時會被改掉),符號連結記「路徑、指向哪裡」,串起來算 SHA-256。寫進 `steps.json` 既有的 `apk` 欄,步驟名也沿用 `build`、`install`;判定那邊的三份比對邏輯不改,只有訊息照平台給字。截圖沒跑到算沒判完(跟流程一樣);Android 原本算沒過,2026-12-27 改成一樣。
6. **操作流程**:每支流程最多跑兩次,參數與現場目錄同 Android。閃退紀錄用 Maestro 自己放進現場的 `crash-report.txt`,不另外去翻系統的閃退資料夾。
7. **截圖**:呼叫同一支 `visual-check.sh`,用 `MAESTRO_UDID` 指定模擬器(工具包的 iOS 版認這個)。同時把這支腳本自己用的 Xcode(`xcode-select -p`)放進 `DEVELOPER_DIR`:工具包沒收到時固定用 `/Applications/Xcode.app`,裝了兩個 Xcode 會用到不同套。流程用的 Maestro 不是 `PATH` 上找到的那一份時,把它的資料夾放到 `PATH` 最前面,理由相同;本來就同一份就不動 `PATH`,免得同資料夾的別的工具蓋過使用者排好的順序。
8. **裝置欄**:`steps.json` 的 `device` 記 `kind: simulator`、名字、系統版本與組建號、Xcode 版本;最外層多記 `platform: ios`。
9. 產物放 `.lumos/artifacts/ios/<run-id>/`,本機總表是同一層的 `history.jsonl`。lumos 寫總表與讀總表(`history`、不穩帳)的位置原本寫死 Android,改成照工作目錄的設定決定;設定讀不懂時照舊用 Android 的。總表每一行的證據位置(`evidence`)也寫死了 `android`,一起改。

跟 Android 那支共用的函式**照抄,加一支測試比兩邊的語法樹相同**(去掉說明文字)。要比的有:`say`、`die`、`Terminated`、`stop_listening`、`on_term`、`on_int`、`signal_group`、`kill_group`、`run`、`lumos`、`pid_alive`、`lock_path`、`lock_holder`、`take_lock`、`drop_lock`、`clear_toolkit_lock`、`select`、`maestro_has_evidence_flags`、`threshold_arg`、`now`,以及 `Steps` 的 `save` 與 `step`。`Steps` 的開頭那段兩邊欄位不同,不比。不抽成共用模組:兩支都是單檔、專案照抄就能用,抽出來要動已經在實機上驗過的 Android 腳本。開場掛鉤的 `_e2e_ai_pending_one` 也是這樣守。

### 判定與紀錄

- 判定時,`steps.json` 的 `platform`(沒有就當 `android`)跟設定的 `platform` 不同就回 2、不寫紀錄:拿錯腳本跑的不算。整套與按功能跑是兩段程式,兩段都要比。反過來,Android 腳本讀到 `platform: ios` 就擋下,說改用哪一支。
- 查證紀錄多寫 `platform` 與 `device`(整個裝置欄);iOS 不寫 `android_release`。按功能跑的那幾筆(`feature_runs`)每一筆也寫這兩欄,因為推送可以只靠它放過。Android 的紀錄不加這兩欄。紀錄格式版本不升:多出來的欄位舊版本不看,而舊版本讀到 iOS 的設定本來就會說設定不合格(缺 `apk`)。
- 指紋的算法不改;`platform` 是設定的一部分,本來就算進去。

### 推送前

- 沿用同一道與同一個關閉開關 `LUMOS_SKIP_ANDROID_E2E`,不另開一個。
- **沒涵蓋的檔**:`platform` 是 `ios` 時,這一條取代 Gradle 那兩條(不是一起跑)。這次改到的檔扣掉下面幾類,**剩下的一律擋**,不去猜它會不會進 App:
  - `app_dirs` 包住的(含被 `exclude` 扣掉的)與驗收素材。
  - `non_app_dirs` 免除的。
  - 第一段以 `.` 開頭的(`.lumos/`、`.github/`、`.swiftlint.yml` 這類)與 `.md`、`.markdown`。
- lumos 放進專案的檔(`docs/` 的帳本、`governance/` 的卷證、`scripts/` 的工具)不另外認。第一次接入就叫人把這三個資料夾寫進 `non_app_dirs`;不存在的資料夾也可以先寫。自己認的話要維護一份「lumos 會寫哪些檔」的清單,漏一個就擋錯人。
- 所以本地套件、子模組指標、`Podfile.lock`、`project.yml`、`.pbxproj`、字型、圖片,以及會編進 App 的 Kotlin、Dart、JS 都不用一個個列名,改到就會被點名。根層的檔(例 `Gemfile`)第一次改到也會被擋一次,寫進 `non_app_dirs` 即可。
- **`non_app_dirs` 沿用 Android 的規則**:一項只管到它底下的下一個模組為止,模組邊界改認被推送提交裡的 `Package.swift`,用既有的歸屬函式。寫 `Packages` 不會把 `Packages/Pay`(有自己的 `Package.swift`)一起消音;不屬於任何套件的檔,被哪一項包住就免除。同一個 Xcode 專案裡的多個目標沒有這種檔,分不出來,寫太大會漏,說明裡提醒只寫測試與工具資料夾。
- **子模組**:父專案的提交裡只有一筆指標,看不到裡面有沒有 `Package.swift`。所以子模組自己就算一個模組,要列它自己才免除,外層資料夾不算。列改到的檔時,iOS 這一條要帶 `--ignore-submodules=none`:`.gitmodules` 可以把子模組設成不列出差異,不帶就整個看不到。Android 那條的寫法不動。
- **刪掉的檔**(搬移時的舊路徑也算刪掉):往上找被推送提交裡還在的那一層資料夾。找得到、而且不是專案根,就跟改到一樣擋。那一層已經在這一版的 `app_dirs` 或 `non_app_dirs` 裡就不擋:沒有別的可列,擋了走不通。另一個例外是照分岔點的設定已經歸過類的檔(那時的 `app_dirs` 包住,或 `non_app_dirs` 免除;套件與子模組的邊界也照分岔點那棵樹):刪掉或改名一個列過的套件時,設定裡那一項要跟著拿掉,不能反過來說它沒列。一路到專案根都沒有留下資料夾(例:整個根層資料夾被刪)就不擋:已經不存在的資料夾寫不進 `app_dirs`,叫人寫也走不通。
- 擋下時的寫法照鄰居:結果碼 `uncovered-file`,清單鍵 `uncovered_files`,`gate_classes` 照帶。訊息分組列:屬於某個套件或子模組的列那個資料夾,其餘列第一層的項目;刪掉的檔也照這樣分(套件已經整個不在的,落到第一層);每組附一支例檔與支數,最多 10 組並附總數。不逐檔列,不然一個大資料夾會把名額佔滿,其他的要下一次推送才看得到。路徑寫不進設定的另外點名(既有的兩支函式);印「在意的原因」與「接下來」的兩支函式各加一個分支。出路有兩條:會進 App 的加進 `app_dirs`(要重驗)、不進 App 的加進 `non_app_dirs`(不用重驗)。
- **換平台**:分岔點與這個提交都有 `e2e` 段、而平台不同(沒寫 `platform` 算 `android`)就擋,說「換了平台」,那一次用環境變數關掉,做法同「刻意刪掉驗收設定」。這一步排在「沒涵蓋的檔」之前。不這樣做的話,主線的 Android 流程與記憶體要求,iOS 怎麼跑都補不齊,訊息還會叫人改回去。
  - 有一端沒有 `e2e` 段就不比,照既有的走:第一次接入、刪掉設定、接入之前分出去的舊分支,各有自己的判法。
  - 主線先換了平台、這個分支沒換時也不另外判:分支改了自己 Android 範圍裡的檔,就照一般的 Android 驗收,跑過就不擋;只有 Android 範圍沒改到、照主線的 iOS 範圍卻改到時,才走既有的「先合主線」。代價是這種舊分支合進去之前沒有在 iOS 上驗過,跟主線改了其他驗收設定時一樣。
- 印給人看的字:推送檢查、判定、放行、總表與三份雜湊訊息裡的「Android 端到端驗收」「實機驗收」「APK」與要跑的腳本名,由一支函式照平台給字。平台從被推送提交的設定看;那一版沒有設定時看主線的。判定、放行、總表那幾處看工作目錄或 HEAD 的設定。〈範圍〉第 1 點列的那幾處拿不到或不讀設定,字樣固定成不分平台的「端到端驗收」;斷言舊字樣的那支掛鉤測試一起改。

### 筆記落點

- 新開 `Systems/ios-e2e-acceptance`(新增),管 iOS 的執行腳本:在模擬器上怎麼挑、怎麼裝、怎麼算雜湊。
- 判定、紀錄與推送前的程式仍由 [[Systems/android-e2e-acceptance]] 管,那篇補「平台」這個分支。
- 使用說明另寫一支 `skills/lumos-android-evidence/ios-e2e.md`(新增),原本那份開頭指過去、觸發說明加上 iOS;不另開一個技能。分開放是因為原本那份大半在講實機效能,iOS 用不到。
- `skills/lumos-project-notes/` 裡叫人跑 Android 腳本的四處(入口頁一處、參考頁兩處、自檢手冊一處)補上 iOS 那支;[[Systems/codex-harness]] 講開場掛鉤那一行的字樣跟著改。

### 第一次接入

使用說明照這個順序寫,每一步附可以照抄的指令:

1. `.gitignore` 加 `.lumos/artifacts/` 與建置產物的資料夾。
2. 開一台模擬器,跑 `build` 指令、用 `xcrun simctl install` 把 App 裝上去。後面寫流程與錄圖都要有 App。
   - `build` 的範例用不指定機型的目的地(`-destination 'generic/platform=iOS Simulator'`)加 `-derivedDataPath build/dd`,對應的 `app` 是 `build/dd/Build/Products/Debug-iphonesimulator/<名字>.app`。寫死機型的話,會跟腳本挑到的那台對不上。
3. 寫至少一支操作流程,放 `.maestro/`,單獨跑過一次。
4. 要比對截圖的話:裝截圖工具包(`install.sh --platform ios --device <UDID> --app-id <識別碼>`),複製它的流程範本改成要驗的畫面,人看過畫面之後再錄基準圖。
5. 寫設定。專案根那一層的項目分進 `app_dirs` 與 `non_app_dirs`;`docs`、`governance`、`scripts` 三個先放進 `non_app_dirs`(`scripts` 裡有建置時會用到的腳本,就改成只列 lumos 那幾項)。
6. 提交以上全部:有沒提交的檔時,執行腳本不開跑。
7. 整套跑一次、提交紀錄、推送。設定合進主線之前,推送不會要求驗收。

## 不做

- 不驗記憶體與效能(沒有實體 iPhone;[[Projects/模擬器自動開關與裝置分工_計劃]] d1、[[Projects/iOS效能檢查工具_調研]])。
- 不自己開關模擬器:Android 那篇的自動開關已撤案,第一版先要人或代理照印出來的指令開。
- 不支援同一個 repo 同時驗 Android 與 iOS。要的話得把設定改成一個平台一段,紀錄與推送前的判定都要改;真的有這種專案要接時再另開計劃。
- 不擋「在 iOS 上沒有效果的 Maestro 指令」(例如開關飛航模式,官方文件寫明會直接通過)。流程後面有檢查「離線」字樣的話自然會紅;沒有檢查的新流程,整套驗收時會被零檢查那條擋。舊流程、或只按功能驗過的,這種假通過擋不住;說明裡寫一句。
- 指令名照舊叫 `lumos android-e2e`,不另開 `ios-e2e`:多一個名字就要把每個子指令、說明與測試都多一份。
- 不改 CI:跟 Android 一樣,第一版只在本機推送時判。

## 舊否決比對

- [[Projects/Android端到端驗收_計劃]] 不選模擬器、[[Projects/模擬器自動開關與裝置分工_計劃]] d2 裁各塊一律實機:只有 iOS 的操作流程與截圖例外,使用者 2026-12-26 同意;Android 不變。
- 記憶體不另設模擬器替代(同一篇 d1):照辦,所以寫了就擋。
- 「lumos 自己操作裝置」已否決:照辦,碰模擬器的都在執行腳本。
- [[Systems/android-e2e-acceptance]] 只略過官方保證是測試的資料夾,名字像但沒有保證的不略過:iOS 照同一個原則,實測也找到反例。

## 驗收條款

- [S1] 當設定寫 `platform: ios` 而且 iOS 的鍵齊全合格,系統應讓設定檢查通過 [scope:1] [test:t_ios_e2e_config_keys]
- [S2] 當 iOS 設定的 `bundle_id`、`app`、`simulator` 缺少或寫法不對(含有 `visual` 卻沒寫 `simulator`),或 `platform` 不是認得的值,系統應擋下並點名是哪個鍵 [scope:1] [test:t_ios_e2e_config_keys]
- [S3] 當 iOS 設定的 `e2e` 段出現記憶體或效能的鍵(含功能情境裡的),系統應擋下並說要實體 iPhone;出現 `package`、`apk`、`adb_serial` 時應說 iOS 改用什麼;最外層另外兩個指令的設定不受影響 [scope:3] [test:t_ios_e2e_config_rejects_device_only]
- [S4] 當設定沒寫 `platform`,系統應對 Android 的設定檢查、指紋與擋下訊息維持原樣(〈範圍〉第 1 點列的幾處共用字樣除外) [scope:1] [keeps] [test:t_ios_e2e_android_unchanged]
- [S17] 當 iOS 專案改到 `src/` 底下名字以 `test` 開頭的資料夾而且沒寫 `exclude`,系統應照樣要求重驗,按功能挑的時候也照樣挑得到 [scope:1] [test:t_ios_e2e_no_default_exclude]
- [S5] 當 `app_dirs` 底下有名字以 `Tests` 結尾、又沒被 `exclude` 包住的資料夾,系統應在設定檢查時提醒、不擋,執行腳本開跑時也印出同一行;資料夾沒被 git 追蹤就不提醒 [scope:1] [test:t_ios_e2e_tests_dir_hint]
- [S6] 當執行腳本在一台開著的模擬器上跑完,系統應建置、安裝、跑每支流程與截圖,寫出通過的查證紀錄,紀錄帶 `platform: ios` 與模擬器的裝置欄 [scope:2] [test:t_ios_e2e_run_pass]
- [S7] 當流程第一次失敗、第二次通過,系統應記成通過並標不穩定;兩次都失敗應記成沒過;App 閃退時現場留下 Maestro 的閃退紀錄 [scope:2] [test:t_ios_e2e_run_fail_and_flaky]
- [S8] 當裝上的 App 跟建出的不同、跑到一半(含截圖時)被換掉、識別碼跟設定不同,或這次其實沒建出 App 而上次的還在,系統應不給通過 [scope:2] [test:t_ios_e2e_app_identity] [test:t_ios_e2e_stale_app]
- [S9] 當開著的模擬器零台或多台而且設定指不出一台、設定寫的名字對不到開著的、環境變數指的那台名字跟設定不同、同一台有另一次驗收在跑,系統應在建置前擋下並說怎麼辦 [scope:2] [test:t_ios_e2e_pick_simulator_refused]
- [S10] 當 `simctl` 跑不起來、Maestro 太舊或讀不出版本、截圖工具包不是 iOS 版、產物資料夾或 App 套件夾沒被 git 忽略、流程開頭的 `appId` 跟設定不同,系統應在建置前擋下 [scope:2] [test:t_ios_e2e_preflight] [test:t_ios_e2e_preflight_target]
- [S11] 當執行到一半被中斷(專案有沒有截圖都一樣),系統應收掉子程序、放掉鎖、記成沒判完;開跑前檢查途中被中斷應回 2、不寫任何東西 [scope:2] [test:t_ios_e2e_interrupt]
- [S12] 當兩支執行腳本共用的函式語法樹(去掉說明文字)不同,系統應讓測試翻紅 [scope:2] [test:t_ios_e2e_shared_helpers_same]
- [S13] 當拿 Android 的腳本跑 iOS 設定、或拿一個平台的結果去配另一個平台的設定,系統應拒絕寫紀錄並說改用哪一支 [scope:5] [test:t_ios_e2e_platform_mismatch]
- [S14] 當推送的 iOS 提交改了 App 程式而沒有通過的紀錄,系統應擋下,訊息講 iOS、模擬器與 iOS 的執行腳本,除了指令名與環境變數名以外不出現 Android、實機、APK;有通過的紀錄就不擋 [scope:5] [test:t_ios_e2e_gate_no_record]
- [S24] 當推送的 iOS 提交被這一道擋下,系統應讓 `git push` 掛鉤印出的整段輸出(含最後的逃生路)同樣不講 Android [scope:5] [test:t_ios_e2e_push_hook_wording]
- [S15] 當推送的 iOS 提交改到驗收設定沒涵蓋的檔(不論副檔名,含子模組指標),系統應擋下,分組列出並講兩條出路 [scope:4] [test:t_ios_e2e_gate_uncovered_blocks]
- [S25] 當改到的是 `.md`、點開頭的設定、或 `non_app_dirs` 包住的檔,系統應不因「沒涵蓋」擋 [scope:4] [test:t_ios_e2e_gate_uncovered_skips]
- [S18] 當 `non_app_dirs` 的一項底下有本地套件自己的 `Package.swift`、或有子模組,系統應照樣點名它 [scope:4] [test:t_ios_e2e_gate_non_app_boundary]
- [S19] 當沒涵蓋的檔被刪掉,系統應在上層(不含專案根)還有資料夾留著時擋下並講那一層,一層都沒留下、或照分岔點的設定已經歸過類,就不因此擋 [scope:4] [test:t_ios_e2e_gate_deleted]
- [S20] 當 iOS 專案按功能跑,系統應在每一筆結果寫上 `platform` 與裝置欄,平台不符時同樣拒寫 [scope:5] [test:t_ios_e2e_by_feature]
- [S21] 當 iOS 專案判定或查歷史,系統應讀寫 iOS 產物資料夾裡的總表,每行的證據位置也在那裡;Android 專案照舊 [scope:5] [test:t_ios_e2e_history_place]
- [S26] 當 iOS 專案跑判定、放行、查歷史,系統印出的字應講 iOS、模擬器與 iOS 的執行腳本,除了指令名、環境變數名與技能名以外不出現 Android、實機、APK [scope:5] [test:t_ios_e2e_wording]
- [S22] 當環境變數指定一台、或多台裡有一台名字對得上、或只有一台是 iOS 系統,系統應挑中那一台,安裝、流程與截圖都用它,截圖並用同一套 Xcode 與同一份 Maestro [scope:2] [test:t_ios_e2e_pick_simulator_ok]
- [S23] 當被推送的提交跟分岔點都有驗收設定而平台不同,系統應擋下並說換了平台;有一端沒有設定時應照既有的判法 [scope:1] [test:t_ios_e2e_platform_switch]
- [S16] 當在 Mac 上用真的 Xcode 專案、模擬器與 Maestro 整套跑一次、改壞流程再跑一次、不留紀錄推一次、跑到一半中斷一次,系統應依序給出通過、沒過、擋下、沒判完而且沒留下 Maestro 的程序 [scope:2] [manual:用自造的 Xcode 專案真跑,含一個本地套件、一個內嵌框架與一張截圖,輸出存進卷證]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | `platform: ios`、`bundle_id: dev.lab.probe`、`app: build/Lab.app`、`build`、`app_dirs`、`flows` | 設定合格 | 〈做法〉設定表 |
| S2 | `bundle_id: dev lab`;`bundle_id` 沒寫 | 擋,點名 `bundle_id` | Apple 文件:識別碼只收英數字、連字號與點 |
| S2 | `app: build/Lab.apk`;`app: /tmp/Lab.app` | 擋,點名 `app` | 〈做法〉設定表;絕對路徑比照 `apk` 的規則 |
| S2 | 有 `visual`、沒有 `simulator` | 擋,點名 `simulator` | 截圖工具包說明:換機型要重錄基準圖 |
| S2 | `platform: windows`;`platform: null` | 擋,點名 `platform` | 〈做法〉設定 |
| S3 | `stability: false` | 擋,說要實體 iPhone | 使用者 2026-12-26 說沒有實體 iPhone;[[Projects/模擬器自動開關與裝置分工_計劃]] d1 |
| S3 | 情境裡 `macrobench: ["A.b"]`;被推送的提交裡 `e2e` 帶 `stability: true` | 擋,說要實體 iPhone | 使用者 2026-12-26 說沒有實體 iPhone |
| S3 | `apk: a.apk` | 擋,說 iOS 用 `app` | 〈做法〉設定 |
| S3 | 最外層 `results_dirs: ["a"]`,`e2e` 段是合格的 iOS | 設定合格 | 設計審第 2 輪:擋了會讓已在量 Android 效能的專案接不了 |
| S3 | `package: a.b`;`adb_serial: X` | 擋;前者說用 `bundle_id`,後者說用 `simulator` 或 `LUMOS_E2E_SIMULATOR` | 〈做法〉設定 |
| S17 | `app_dirs: [App]`、沒寫 `exclude`,改 `App/src/testSupport/A.swift` | 指紋改變 | 前掃 2026-12-26 實跑既有的排除函式:這個路徑會被略過 |
| S5 | `app_dirs: [App]`,有 `App/AppUITests/`、沒寫 `exclude` | 提醒列出 `App/AppUITests`,回 0 | 實測 2026-12-26:Element X 的反例,所以只提醒 |
| S5 | `app_dirs: [Packages]`,只有沒追蹤的 `Packages/Pay/.build/checkouts/X/Tests` | 不提醒 | 設計審第 1 輪 |
| S5 | `App/FooTests/BarTests/`、`App/BazTests/`,`exclude: [App/BazTests]` | 提醒只列 `App/FooTests`,共 1 個 | 設計審第 2 輪:語料裡這種資料夾上百個,巢狀的會佔滿名額 |
| S5 | `App/` 底下 12 個沒包住的 `*Tests` 資料夾 | 列 10 個並寫共 12 個 | 〈做法〉設定 |
| S6 | 一支流程、一張截圖都回 0 | 紀錄 `runs.result` 是 `pass`;`platform` 是 `ios`;`device.kind` 是 `simulator`;回 0 | 使用者 2026-12-26「比照Android的E2E流程」 |
| S7 | 流程第一次回 1、第二次回 0 | 通過、標不穩定 | [[Projects/Android端到端驗收_計劃]]〈一次驗收跑什麼〉 |
| S8 | 裝上的套件夾只有函式庫的可執行權限不同 | 當成同一份,照常判 | 實測 2026-12-26:真的 Xcode 專案裝到模擬器後就是這樣 |
| S8 | 裝上的套件夾少一個檔;跑完後內容換了;`Info.plist` 是別的識別碼 | 沒判完,不給通過 | 實測 2026-12-26:換一份 App 雜湊就不同;判定沿用 Android 的三份比對 |
| S8 | `build/Lab.app` 是上次建的;`build` 是 `false \| cat`(回 0),或把產物放到 `build2/` | 沒判完、不安裝,說建完找不到 App | 代碼審第 1 輪重現:修之前印「通過」;Bazel 執行每個動作前先刪掉它可能產出的檔 |
| S8 | `build/Lab.app` 是上次建的,這次建得出來 | 通過,上次多出來的檔不在 | 同上的正確寫法 |
| S8 | 截圖那時 App 被換掉 | 沒判完 | 〈做法〉執行腳本第 5 步「全部跑完再讀」 |
| S9 | 開著 `iPhone 17` 與 `iPad mini` 兩台、沒寫 `simulator` | 擋,列出兩台 | 〈做法〉挑模擬器 |
| S9 | 開著同名的兩台 `iPhone 17`、設定寫 `iPhone 17` | 擋,叫人用環境變數指定 | 模擬器可以同名(每個系統版本各一台) |
| S9 | 只開著 `iPad mini`,設定寫 `iPhone 17` | 擋,不拿 iPad 跑 | 〈做法〉挑模擬器 |
| S9 | 一台都沒開;環境變數那台叫 `iPad mini`、設定寫 `iPhone 17`;同一台的鎖還被活著的程序拿著 | 三種都在建置前擋;零台時印開機指令 | 〈做法〉挑模擬器與模擬器鎖 |
| S10 | 工具包是 Android 版;`.lumos/artifacts/` 沒被忽略;`xcrun simctl` 回非 0 | 三種都在建置前擋 | [[Projects/Android端到端驗收_計劃]] 開跑前檢查 |
| S10 | Maestro 印 `2.11.0` | 擋,說要 2.12 以上 | Maestro 的 CHANGELOG:2.12.0 起才能在 Xcode 27 啟動模擬器 |
| S10 | Maestro 印 `2.9.0`;印 `2.12.0`;印空的 | 擋;過;擋,說讀不懂版本 | Maestro 的 CHANGELOG;字串比會把 `2.9.0` 排在 `2.12` 後面 |
| S10 | `build/` 沒被 git 忽略;`app` 底下有進版控的檔;`app` 是捷徑;流程開頭寫 `appId: dev.lab.other`(檔頭先寫一行 `---` 也一樣) | 都在建置前擋 | 〈做法〉執行腳本第 2 步 |
| S10 | 流程開頭寫 `appId: ${APP_ID}`、沒寫,或中途 `launchApp` 開別的 App | 不擋 | Maestro 文件:`appId` 可以用變數,`launchApp` 可以另給 `appId` |
| S11 | 還在問 Maestro 版本時送 TERM | 回 2、說還沒開跑,不寫紀錄 | 代碼審第 1 輪 |
| S11 | 第一支流程跑到一半送 TERM(沒有截圖、有截圖各一次) | 紀錄是沒判完;鎖不見;流程的子程序不在了;回 2 | [[Projects/Android端到端驗收_計劃]]〈資料怎麼流〉第 1 步 |
| S12 | 把 iOS 腳本裡 `take_lock` 的一行改掉 | 測試翻紅並點名 `take_lock` | 〈做法〉執行腳本最後一段 |
| S13 | iOS 設定配 Android 腳本;`steps.json` 沒有 `platform` 配 iOS 設定 | 兩種都回 2、不寫紀錄,說改用 `ios-e2e-run.sh` | 〈做法〉判定與紀錄 |
| S14 | 改 `App/A.swift` 後推送,沒有紀錄;補上通過的紀錄再推 | 先擋、再不擋 | 使用者 2026-12-26「比照Android的E2E流程」 |
| S14 | 被推送的提交裡設定檔不是合格的 JSON,主線是 iOS | 擋,訊息講 iOS | 代碼審第 1 輪 |
| S15 | 改 `Packages/Pay/Sources/Pay/Pay.swift`,設定只有 `app_dirs: [App]` | 擋 | 使用者 2026-12-18「IOS同樣要適配多模組」 |
| S24 | 同 S14 的第一次推送,看掛鉤的整段輸出 | 有「端到端驗收」,沒有「Android 端到端驗收」 | 設計審第 1 輪:掛鉤那段是寫死的字 |
| S15 | 子模組 `Packages/Pay` 只換了指標 | 擋,列 `Packages/Pay` | 實測 2026-12-26:git 的差異清單只有這一行 |
| S15 | 同上,`.gitmodules` 另寫 `ignore = all` | 照樣擋 | 實測 2026-12-26:不帶旗標時差異清單是空的 |
| S15 | 一次改 `A/` 底下 30 支與 `B/`、`C/` 各一支,都沒列 | 擋,三組都列,`A` 標 30 支 | 設計審第 2 輪 |
| S15 | 一次改 12 個沒列的根層資料夾 | 擋,列 10 組並寫共 12 組;`uncovered_files` 是完整的 | 照鄰居列模組的寫法 |
| S15 | 改根層的 `Podfile.lock`、`project.yml` | 擋,兩支都列 | 使用者 2026-12-18「IOS同樣要適配多模組」;相依版本與建置設定會改變 App |
| S15 | 改 `Shared/Resources/bridge.js`、`common/src/A.kt` | 擋,`Shared` 與 `common` 兩組都列 | 設計審第 1 輪:開源專案的 App 資源與共用碼 |
| S15 | 改 `App.xcodeproj/project.pbxproj`、`Shared/Icons.xcassets/a.imageset/a.png`,都沒列 | 擋,兩支都列 | 〈做法〉推送前 |
| S25 | 改 `README.md`、`.github/workflows/ci.yml`、`.lumos/vendored.json`;改 `Tools/gen.swift` 與 `governance/` 底下的 JSON,而 `non_app_dirs: [Tools, governance]` | 不因此擋 | 〈做法〉推送前 |
| S25 | 改 `Shared/.config/x.json`、`Shared/.swiftlint.yml` | 照樣擋 | 〈做法〉推送前:只看第一段 |
| S25 | `non_app_dirs: [android]`,改 `android/app/build.gradle` | 不擋(Gradle 那兩條不跑) | 〈做法〉推送前 |
| S18 | `non_app_dirs: [Packages]`,改 `Packages/Pay/Sources/Pay/Pay.swift`,`Packages/Pay/Package.swift` 在 | 擋 | [[Systems/android-e2e-acceptance]] 既有規則:外層資料夾不把裡面會進 App 的模組消音 |
| S18 | `non_app_dirs: [Packages/Pay/Tests]`,改 `Packages/Pay/Tests/T.swift` | 不擋 | [[Systems/android-e2e-acceptance]] 既有規則:模組自己或模組裡面的項目照免除 |
| S18 | `non_app_dirs: [Packages]`,子模組 `Packages/Pay` 換了指標;再改成 `non_app_dirs: [Packages/Pay]` | 先擋、再不擋 | 實測 2026-12-26:提交樹裡查不到子模組裡面的 `Package.swift` |
| S19 | `app_dirs` 原本有 `Packages/Pay`,這次刪掉整個套件並拿掉那一項,`Packages/` 還有別的套件 | 不因此擋(照樣要求重驗) | 設計審第 2 輪:它本來就列過 |
| S19 | 同上,但是改名成 `Packages/Payments` 並改了 `app_dirs` 那一項 | 不因此擋(照樣要求重驗) | 設計審第 2 輪 |
| S19 | 分岔點與這一版都是 `non_app_dirs: [Packages]`,`Packages/Pay` 有 `Package.swift`,這次整個刪掉,`Packages/` 還有別的檔 | 不擋 | 還在的那一層已經列了,沒有別的可列 |
| S19 | 同上,但這一版也把 `Packages` 那一項拿掉 | 擋,說要列 `Packages` | 分岔點那時 `Packages/Pay` 就沒被免除,這一版也沒有任何一項包住它 |
| S19 | 刪 `Shared/Old/A.swift`,`Shared/` 還有別的檔 | 擋,說要列 `Shared` | Xcode 16 起資料夾可以自動同步,刪檔不一定會改到專案檔 |
| S19 | 把整個 `Legacy/` 搬進 `App/Legacy/` | 不因 `Legacy/` 擋(照樣要求重驗,因為 `App` 變了) | 實測 2026-12-26:差異清單有舊路徑;不存在的資料夾寫進 `app_dirs` 會被擋 |
| S20 | iOS 專案 `--feature login` 跑過 | 那一筆有 `platform: ios`、`device.kind: simulator`;推送靠它不擋 | 〈做法〉判定與紀錄 |
| S20 | 按功能跑、`steps.json` 沒有 `platform`,設定是 iOS | 回 2、不寫 | 〈做法〉判定與紀錄 |
| S21 | iOS 專案跑完一次 | `.lumos/artifacts/ios/history.jsonl` 多一行,`evidence` 在 `ios/` 底下;`artifacts/android/` 不出現 | 〈做法〉執行腳本第 9 步 |
| S22 | 開著 `iPhone 17` 與 `iPad mini`,設定寫 `iPhone 17` | 挑 `iPhone 17` | 〈做法〉挑模擬器 |
| S22 | 開著一台 iPhone 與一台 Apple Watch,沒寫 `simulator` | 挑 iPhone | 〈做法〉挑模擬器 |
| S22 | 兩台同名,環境變數給其中一台的 UDID | 挑那一台 | 〈做法〉挑模擬器 |
| S22 | 用的 Xcode 在 `/Applications/Xcode-beta.app` | 截圖工具收到的 `DEVELOPER_DIR` 是同一套 | 設計審第 1 輪:工具包沒收到就固定用另一套 |
| S22 | `MAESTRO=` 指到 `PATH` 以外的那一份 | 截圖工具叫到的是同一份 | 代碼審第 1 輪:工具包自己從 `PATH` 找 |
| S26 | 套件夾裝上後內容不同;`waive`;`history` | 訊息都沒有 APK、實機 | 〈做法〉推送前最後一條 |
| S23 | 分岔點沒寫 `platform`、這個提交寫 `ios` | 擋,說換了平台、那一次用環境變數關掉 | [[Systems/android-e2e-acceptance]] 刻意刪掉驗收設定的先例 |
| S23 | 分岔點是 `ios`、這個提交是 Android 的段 | 擋,說換了平台 | 同上,反方向 |
| S23 | 分岔點與這個提交都沒有 `e2e` 段、主線有 iOS 的,只改 `README.md` | 不要求 | 既有規則:只改文件的舊分支不要求 |
| S23 | 分岔點有 iOS 的段,這個提交整段刪掉 | 擋,說拿掉了驗收設定(不是換平台) | [[Systems/android-e2e-acceptance]] 既有訊息 |
| S23 | 分岔點沒有、這個提交與主線都有 iOS 的段 | 不說換平台,照一般的判 | 第一次接入時兩條分支都會這樣 |
| S23 | 分岔點與這個提交是 Android、主線是 iOS,改了 Android 範圍裡的檔 | 照 Android 驗收判:沒紀錄擋、跑過不擋 | 讀程式 2026-12-26:既有判定順序就是這樣走 |
| S23 | 分岔點沒寫 `platform`、這個提交寫 `android` | 不說換平台 | 沒寫就是 Android |
| S16 | 自造的 Xcode 專案,含一個本地套件、一個內嵌框架與一張截圖 | 整套跑通過;把流程的斷言改錯後沒過;沒有紀錄時推送被擋;中途中斷記成沒判完、沒留下 Maestro 的程序;建置失敗被管線吃掉時沒判完 | 使用者 2026-12-26「比照Android的E2E流程」 |

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 在模擬器上驗 | 沒有實機、Maestro 不支援實體 iPhone;使用者同意 | [[Projects/iOS端到端驗收工具_調研]] |
| 三份雜湊比對套件夾 | 建出、裝上、跑完三份相同,換一份就不同 | 實測 2026-12-26:`simctl install` 前後與跑完一次流程各算一次 |
| 建置前先刪掉舊的 App 套件夾 | Bazel 執行每個動作前先清掉它可能產出的檔,免得撿到上次留下的;xcodebuild 接管線時官方工具都要人自己加 `pipefail`,忘了就吃掉失敗 | https://bazel.googlesource.com/bazel/+/a790c172fbc15bafc20417a6e6a235f4abd9fc9a ;https://github.com/cpisciotta/xcbeautify |
| 沒跑到的截圖算沒判完 | Playwright 把沒執行到的測試跟失敗分開記;Mozmill 把「中途關掉就全算失敗」當缺陷修掉 | https://currents.dev/posts/test-status-translation-guide ;https://bugzilla.mozilla.org/show_bug.cgi?id=604648 |
| 流程開頭的 `appId` 要等於設定 | `launchApp` 沒給 `appId` 時開的就是開頭那個 | https://docs.maestro.dev/reference/commands-available/launchapp |
| 測試資料夾只提醒、不自動略過 | App 程式也有放在 `UITests` 資料夾裡的 | 實測 2026-12-26:20 個開源專案;https://github.com/element-hq/element-x-ios/tree/develop/ElementX/Sources/UITests |
| 認不得的檔一律當成有影響、讓專案明寫排除 | Turborepo 預設把不屬於任何套件的改動當成全部受影響;Vercel 的略過功能也這樣算 | https://github.com/vercel/turborepo/pull/7549;https://community.vercel.com/t/skip-unaffected-projects-treats-all-non-workspace-changes-as-global-make-it-configurable/44061 |
| 鎖定檔改了要算 | Nx 預設鎖定檔一改就全部受影響 | https://nx.dev/docs/features/ci-features/affected |
| `non_app_dirs` 停在下一個 `Package.swift` | Android 同一個鍵已經停在下一個模組;專案已把 `Package.swift` 當 Swift 的模組邊界 | [[Projects/多模組設定漏列模組要講_計劃]];[[Projects/iOS多模組依模組選測試指令_計劃]] |
| 刪掉的檔往上找還在的資料夾 | 刪檔一律擋會叫人寫不存在的資料夾;一律不擋會漏掉自動同步資料夾裡的刪除。這份計劃自己的取捨 | 實測 2026-12-26:臨時 repo 的差異清單;`_e2e_fingerprint` 對不存在的 `app_dirs` 項回錯 |
| 子模組自己算一個模組 | 父專案的提交樹查不到子模組裡面的檔 | 實測 2026-12-26:`git ls-tree` 查 `Packages/Pay/Package.swift` 是空的 |
| 擋下訊息分組列、最多 10 組 | 鄰居列模組也是一組一個例檔、最多 10 個 | [[Projects/多模組設定漏列模組要講_計劃]] |
| 不自己認 lumos 的檔 | 現有兩張清單都漏了 `governance/spec-decisions/` 這類;`non_app_dirs` 不查資料夾在不在,可以先寫 | `scripts/lumos` 的 `_e2e_cfg_err`:只查 `app_dirs` 與 `flows` 存不存在 |
| 子模組差異要明寫旗標 | `.gitmodules` 的 `ignore` 會讓差異清單變空,`--ignore-submodules=none` 蓋得過 | https://git-scm.com/docs/git-diff ;實測 2026-12-26 |
| 換平台那一次用環境變數關掉 | 刻意刪掉驗收設定時已經這樣處理 | [[Systems/android-e2e-acceptance]] |
| 截圖帶上 `DEVELOPER_DIR` | 工具包的 iOS 範本沒收到時固定用 `/Applications/Xcode.app` | 實測 2026-12-26:讀工具包的 `visual-env.ios.sh.tmpl` |
| Maestro 要 2.12 以上 | 更舊的在 Xcode 27 啟動不了模擬器 | https://github.com/mobile-dev-inc/Maestro/blob/main/CHANGELOG.md |
| 識別碼的字元 | 英數字、連字號、點 | https://developer.apple.com/documentation/bundleresources/information-property-list/cfbundleidentifier |
| 閃退紀錄用 Maestro 附的 | 流程中閃退時現場有 `crash-report.txt` | 實測 2026-12-26:[[Projects/iOS端到端驗收工具_調研]] 實驗 4 |
| 共用函式照抄、測試比語法樹 | 開場掛鉤已經這樣守 | [[Systems/android-e2e-acceptance]] |

## 實務隱患

- **併發**:兩個工作樹對同一台模擬器同時驗會互相換掉 App;用放在工作目錄外的鎖擋(S9)。Xcode 或人在旁邊重裝 App 擋不住,但三份雜湊會發現(S8)。
- **效能**:App 套件夾算三次雜湊,大 App 約幾百 MB,相對建置可以忽略;推送前多的那一條只看改到的檔名,不讀內容。
- **安全**:`build` 是專案自己寫的指令,跟 Android 同樣的信任;模擬器名字與識別碼只當參數傳,不進 shell。截圖與現場可能有使用者資料,沒被 git 忽略就不開跑(S10)。
- **相容**:Android 專案不寫 `platform`,指紋與訊息不能變,不然已有的紀錄全部失效(S4)。主線已經有 iOS 的驗收設定時,舊版 lumos 會說設定不合格、照樣擋,要更新才能用;主線還沒有時,跟 Android 一樣不要求。
- **資料**:只寫被忽略的產物資料夾與查證紀錄。安裝會蓋掉模擬器上同一個識別碼的 App,App 裡的資料留著;要乾淨狀態由流程自己清。
- **外部呼叫**:已排除:不連網。
- **守衛面**:會動到擋推送的閘。
  - 誤擋:認不得就擋,第一次接入要把專案根那一層的 8 到 46 項分好類,之後每多一個根層項目會被擋一次。一次列出、加一行設定就解,`non_app_dirs` 不用重驗。
  - 漏擋:`non_app_dirs` 寫太大(包住 `.pbxproj`、`.xcconfig` 的資料夾寫進去,這些檔改了也不出聲);點開頭的設定檔(例 `.xcode-version`)與資源裡的 `.md` 不算;直接放在專案根的檔被刪掉、整個沒列過的根層資料夾被刪掉,都不出聲。

## 回退

還原這個提交即可。已經寫了 `platform: ios` 的專案,還原後推送會被說設定不合格;把 `e2e` 段拿掉就解除,那一次要用 `LUMOS_SKIP_ANDROID_E2E=1`。

## 審計修正紀錄

- r1(2026-12-26,4 席):25 條/blocking 9/「列出會進 App 的副檔名」這個形狀三席各自打穿,改成認不得就擋;另補按功能跑、總表位置、挑模擬器成功、換平台的條款。
- 席報告在 `governance/review-reports/iOS端到端驗收/`,逐條處置在同一處的 `r1-intake.md`。
  - 新增「刪掉的檔往上找還在的資料夾」:最小解是刪檔一律擋或一律不擋。前者會叫人寫一個不存在的資料夾,走不通;後者在 Xcode 自動同步的資料夾裡刪程式會漏。
  - 新增「換平台就擋」:最小解是不管它。那樣主線的 Android 要求 iOS 永遠補不齊,訊息還叫人改回去。
- r2(2026-12-26,4 席):18 條/blocking 7/新規則的方向查過是對的,漏在子模組、刪掉列過的套件、沒有設定的分支;順手拿掉三個機制(最外層的擋、認 lumos 自己的檔、主線換平台另判)。
- 席報告同上,逐條處置在 `r2-intake.md`。
- 實作時的更正(2026-12-26,寫測試與在模擬器上真跑時發現):
  - 裝上的 App 可執行權限會被改掉,雜湊改成不記權限;照原本的算法,Xcode 專案永遠判不過。
  - 刪掉一個沒列過的套件、而外層資料夾已經列了:原本寫要擋,但訊息叫人列的那一層已經在清單裡,改成不擋。
  - 刪掉的檔跟改到的檔用同一種分組,不另列「最近一層還在的資料夾」。
  - 真跑的輸出在 `governance/review-reports/iOS端到端驗收/s16-真跑輸出.txt`。
- 代碼審 r1(2026-12-27,4 席):逐條處置在 `governance/review-reports/code-iOS端到端驗收/r1-intake.md`。
  - 新增「建置前先刪舊 App」:最小解是只在說明裡叫人加 `pipefail`。那樣忘了加、或產物換了地方時照樣記成通過。
  - 新增「流程 `appId` 要等於設定」:最小解是不查。那樣流程開別的 App 也會通過。
- 代碼審 r2(2026-12-27,1 席,只看 r1 的修補):六條小問題全折,沒有重大問題;逐條處置在同資料夾的 `r2-intake.md`。沒有新增機制。
- r2 折入新增的機制:
  - 新增「刪掉的檔另照分岔點的設定看」:最小解是只看這一版的設定。那樣刪掉一個列過的套件會被說成沒列,照訊息做得把整個上層寫進清單。
