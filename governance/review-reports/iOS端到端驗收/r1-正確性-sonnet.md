severity: major

### c1
severity: major
blocking: 是,照字面清單實作,改了相依版本或會進 App 的資源,推送時判成不用驗。
引句:「會進 App 的檔看副檔名:`.swift`、`.m`、`.mm`、`.h`、`.c`」
1. 輸入:CocoaPods 專案,`app_dirs: ["App"]`,`Pods/` 被 git 忽略;跑 `pod update` 後只提交專案根的 `Podfile.lock`。
2. 走到哪:指紋只含 `app_dirs` 與驗收素材,所以指紋不變。「沒涵蓋」那條的副檔名與檔名清單沒有 `Podfile`、`Podfile.lock`,也不擋。
3. 壞在哪:結果是「App 程式跟分岔點一樣,不要求」,第三方函式庫換版卻沒有重驗。
4. 同樣漏掉的其他輸入:
   - `Cartfile.resolved`。
   - XcodeGen 專案的 `project.yml`(`.pbxproj` 被忽略時,建置設定只在這支)。
   - 直接放進庫的 `.framework`、`.a`(清單只收 `.xcframework`)。
   - `PrivacyInfo.xcprivacy`、字型 `.ttf`、資產目錄外的 `.png` 與 `.json`。
   - Xcode 26 的 `AppIcon.icon/` 資料夾(清單只收 `.xcassets`、`.xcdatamodeld`、`.xcframework` 三種資料夾)。
5. Android 那邊的根層版本目錄與根建置檔會被擋,iOS 的對應物這裡沒有。`Package.resolved` 有收,`Podfile.lock` 沒收,是同一類漏了一半。
file: `scripts/lumos:64776`
file: `scripts/lumos:106687`

### c2
severity: major
blocking: 是,沒寫刪除與搬移怎麼算,實作者照「改到的檔」做會擋死,而擋下訊息給的出路走不通。
引句:「扣掉 `app_dirs` 包住的、驗收素材與 `.lumos/`、`non_app_dirs` 包住的之後」
1. 輸入:把 `Packages/Pay/` 搬進 `App/Pay/`,或整個刪掉沒列進設定的舊資料夾 `Legacy/`。
2. 走到哪:`_e2e_gate_changed` 用 `diff --name-only --no-renames`,舊路徑的刪除照樣列出。舊路徑不在 `app_dirs`,副檔名是 `.swift`,於是擋下 `uncovered-ios-file`。
3. 照第一條出路把 `Legacy` 加進 `app_dirs`:算指紋時回「app_dirs 的 Legacy 在 …… 的檔案樹裡不存在」,照樣擋。
4. 只剩第二條:把已不存在的資料夾寫進 `non_app_dirs`。搬移的例子就得永久寫 `Packages`,而 iOS 規則是「管它底下全部」,之後新加的本地套件全部靜默放過。這正是本條要防的漏。
5. Android 不會遇到:它只認被推送提交裡還有建置檔的模組,全域建置檔也要 `f in present`。
6. S15 與預期值表沒有任何一列是刪除或改名。
file: `scripts/lumos:64739`
file: `scripts/lumos:63603`
file: `scripts/lumos:64776`

### c3
severity: minor
blocking: 否,漏的是按功能那條路的紀錄欄位與比對,推送判定結果不因此放錯。
引句:「查證紀錄多寫 `platform` 與 `device`(整個裝置欄)」
1. 寫紀錄有兩條路:整套走 `_e2e_judge_cmd`;按功能走 `_e2e_judge_selected` → `_e2e_judge_partial` → `_e2e_feature_record`。按功能那條在算 `_e2e_judge_target` 之前就回傳了。
2. 按功能寫的 `feature_runs` 只有 `run_id`、`ended`、`commit`,沒有裝置欄。
3. 輸入:`sh ios-e2e-run.sh --feature login` 後靠按功能放行推送。紀錄裡完全看不出是 iOS 模擬器,違反〈範圍〉第 5 項。
4. 「platform 不同就回 2」沒寫要套到 `--no-record` 這條路。S6、S13 的輸入也沒有涵蓋按功能。
5. 總表寫死 Android 的位置除了檔案路徑,還有每一行的 `evidence` 欄,只改寫讀總表的路徑會留下它。
file: `scripts/lumos:64350`
file: `scripts/lumos:65864`

### c4
severity: minor
blocking: 否,只是字樣錯,擋不擋的結果不變。
引句:「與要跑的腳本名,由一支函式照平台給字。」
1. 輸入:iOS 專案推送被這一道擋下。
2. `lumos code-loop check` 的訊息照平台給字之後,`pre-push` 掛鉤仍固定再印一段「Android 端到端驗收 → 照上面的指令跑驗收……」。
3. 這段是 sh 寫死的字,lumos 裡那支函式管不到,違反 S14。S14 的測試只看 lumos 輸出就會是綠的。
4. 既有測試 `scripts/lumos_tests/test_016_android_e2e.py` 斷言這段含「Android 端到端驗收 →」,改字要一起改。設計沒列這支掛鉤。
file: `scripts/hooks/pre-push:788`
file: `scripts/lumos_tests/test_016_android_e2e.py:1459`
file: `scripts/lumos:116285`

### c5
severity: minor
blocking: 否,只是內部矛盾與筆記落點漏列。
引句:「的那兩行不分平台,字樣改成」
1. 〈範圍〉第 1 項寫 Android「行為一字不變」,這一句卻要改 Android 專案的體檢段標題與開場提示字樣。
2. S4 只守設定檢查、指紋與擋下訊息,沒有守這兩行。實作者要自己猜「一字不變」包不包括它們。
3. `Systems/codex-harness` 寫明開場掛鉤印的是「Android 端到端驗收」那一行,改字後那句過期。〈筆記落點〉沒列這篇。
file: `scripts/lumos:5634`
file: `scripts/hooks/claude/lumos-entry-hook.py:354`

### c6
severity: minor
blocking: 否,只在主線換平台的那一次發生,放行或跳過開關解得開。
引句:「平台從被推送提交的設定看;那一版沒有設定時看主線的。」
1. 輸入:主線是 Android 的 `e2e`(`stability: true`),分支改成 iOS(混合 repo 改驗另一個 App)。
2. `_e2e_runs_missing` 拿主線版的要求比這次紀錄:要記憶體六項,也要主線仍在樹裡的 Android flow 與畫面。
3. iOS 設定禁止 `stability`,紀錄永遠不會有記憶體項目,整套跑幾次都擋。
4. 擋下訊息走 `cfg_weakened`,叫人「先改回跟主線一樣」,等於叫人放棄換平台。
5. 設計只定義了訊息用哪個平台的字,沒定義跨平台時主線要求算不算。
file: `scripts/lumos:64710`
file: `scripts/lumos:64725`
file: `scripts/lumos:65307`

### c7
severity: minor
blocking: 否,只影響同時有 Gradle 檔的混合 repo,加一行 `non_app_dirs` 解得開。
引句:「不去認 Xcode 專案有哪些模組。多模組專案新加一個本地套件」
1. 沒寫 `platform: ios` 時,既有的 `_e2e_gate_modules`(Gradle 模組與全域建置檔)是被新規則取代,還是兩條都跑。
2. 輸入:React Native 類的 repo 設定成 iOS,只改 `android/app/build.gradle`。兩條都跑會擋,只跑 iOS 那條不擋。
3. S15 沒有這一列,兩種實作都能讓測試綠。
file: `scripts/lumos:64816`

### c8
severity: minor
blocking: 否,照樣擋下,只是理由字樣不是規定的那句。
引句:「同一份設定檔最外層的 `results_dirs`、`stability`、`stability_scenarios` 是 Android 的」
1. 輸入:iOS 設定,最外層寫 `stability: false`。
2. `_macrobench_config` 先跑 `_macrobench_stab_top_err`,回「stability 段:要是物件」,走不到 `e2e` 段的平台檢查。
3. 這違反「出現就擋,不管值是什麼」所附的理由要求(要實體 iPhone)。實作者要把平台判斷移到這支之前,設計沒寫。
file: `scripts/lumos:61690`

### 逐節結果
- 白話、名詞、需求原話、實測、PRIOR-ART、RETIRE-IF:已讀,無 finding。
- 範圍:見 c3、c5。
- 做法〈設定〉:見 c8。測試資料夾不自動略過那段沒有 finding:根層 `AppTests/` 會被「沒涵蓋」擋一次,寫進 `non_app_dirs` 即解,而且不用重驗。
- 做法〈執行腳本〉:已讀,無 finding。截圖工具包的 iOS 版確實認 `MAESTRO_UDID` 與 `PLATFORM=ios`。
- 做法〈判定與紀錄〉:見 c3。紀錄多欄位不會被 `_e2e_record_err` 當成讀不懂。
- 做法〈推送前〉:見 c1、c2、c4、c6、c7。
- 筆記落點:見 c5。
- 不做、舊否決比對、依據來源、回退:已讀,無 finding。
- 驗收條款與預期值表:缺口見 c2、c3、c7。

### 實務隱患
- **併發**:無 finding。鎖用 UDID,放在工作目錄外。
- **效能**:無 finding。新規則只看檔名。
- **資源釋放**:無 finding。鎖與子程序照抄 Android,S11 有測。⚠ Maestro 在 iOS 另起的驅動程序會不會跟著程序群組收掉,我沒實跑查證,所以不列條目。
- **回滾**:無 finding。還原後的解法已寫明。
- **相容**:見 c5、c6。舊版 lumos 讀 iOS 設定確實會因缺 `apk` 而擋。
- **守衛面**:見 c1(漏擋)、c2(誤擋後逼出永久漏擋)。
- **安全**:無 finding。`build` 的信任程度與 Android 相同。
- **資料**:無 finding。
- **外部呼叫**:無,設計不連網。

### 附帶節點逐條
- `Systems/android-e2e-acceptance`:指紋與判定規則不破壞。體檢字樣會變(c5),推送前要補平台分支(c3)。
- `Systems/codex-harness`:掛鉤的讀取、時間與大小上限不受影響,輸出字樣那句要更新(c5)。
- `Systems/lumos-cli-lifecycle`:不影響。設計不碰 re-inject 的 sentinel。
- `Systems/lumos-cli-read`:不影響。設計不碰 search 的濾網。
- `Systems/design-loop`:不影響。設計不碰處置閘。
- `Systems/reversibility-governance-ledger`:不影響。新結果碼沿用既有記帳路徑,不改帳本格式。
- `Systems/pitfalls-code-loop`:六道判定的順序與簿記目錄不變。
- `Systems/cross-family-audit`:不影響。與本功能沒有交集。
- 只列名的四篇(探針改到本體、check-j-regen-guard、git 路徑去尾、指令索引與情境探針):不影響,設計沒有改這些行為;我只依標題判,沒打開內文。

這次只讀碼與比對,沒有跑測試、沒開模擬器,沒改 repo 任何檔,也沒建臨時目錄(所以沒有要刪的)。

總結:最高等級 major,blocking 2 條(c1、c2),另有 6 條 minor。
