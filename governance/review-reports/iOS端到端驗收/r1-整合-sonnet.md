severity: major

### i1
severity: major
blocking: 是,照驗收條款實作完,iOS 使用者被擋時仍看到 Android 字樣,改掉它又會讓既有測試變紅。
引句:「除了指令名與環境變數名以外不出現 Android、實機、APK」
1. iOS 專案推送被這一道擋下時,`pre-push` 在 `code-loop check` 的訊息後面固定印一段「逃生路」,裡面寫死「Android 端到端驗收 → 照上面的指令跑驗收」。
2. 這段是掛鉤裡的靜態字串。計劃的「一支函式照平台給字」只管 lumos 那邊,全文沒提到要改 `pre-push`。
3. 既有測試 `e2e gate S12` 斷言這一行必須含「Android 端到端驗收 →」。改掛鉤字樣時這支測試要一起改,計劃沒講。
4. S14 的測試只看 `code-loop check` 的輸出時照樣綠,使用者實際 `git push` 看到的仍是 Android 那句。S14 要寫明量的是哪一層輸出。
- file: `scripts/hooks/pre-push:788`
- file: `scripts/lumos_tests/test_016_android_e2e.py:1459`

### i2
severity: major
blocking: 是,會改變出貨 App 的檔不在清單裡,推送直接判成不用驗。
引句:「漏擋最可能來自 `non_app_dirs` 寫太大」
1. 〈推送前〉只認一份副檔名清單,清單外的檔不在 `app_dirs` 裡就不擋。這是第二個漏擋來源,而且比計劃寫的那個常見。
2. CocoaPods 專案升一個相依套件,只改 `Podfile` 與 `Podfile.lock`(`Pods/` 被忽略)。兩支都不在清單,指紋沒變,結果是不要求驗收。Carthage 的 `Cartfile.resolved` 同樣。
3. 用 XcodeGen 而且忽略 `.pbxproj` 的專案,改 `project.yml` 裡的建置設定,同樣放過。
4. 本地套件或 `Shared/` 裡的資源檔(`.json`、`.png`、字型、`.mlmodel`、`.intentdefinition`、`PrivacyInfo.xcprivacy`)不在 `.xcassets` 底下時,改了不擋。新加的本地套件只有首次會因 `Package.swift` 被擋。之後若使用者只把它的原始碼子資料夾列進 `app_dirs`,改資源不會要求重驗。
5. KMP、Flutter、React Native 專案寫 `platform: ios` 時,共用的 `.kt`、`.dart`、`.js` 會進 iOS App,也不擋。這一點計劃的〈不做〉沒寫。
6. S15 只測了 `.swift`、`.pbxproj`、`.xcassets` 裡的圖,上面各種情況全綠。
- file: `scripts/lumos:64816`

### i3
severity: major
blocking: 是,兩條主要分支沒有任何條款,漏做時全部條款照樣過。
引句:「lumos 寫總表與讀總表(`history`、不穩帳)現在寫死 Android 的位置,改成照工作目錄的設定決定」
1. 總表位置寫在常數 `E2E_HISTORY_REL`,`_e2e_history_append` 裡的 `evidence` 欄另外寫死 `"android"`。S1 到 S17 沒有一條斷言 iOS 的總表寫在 `artifacts/ios/`。S6 只驗查證紀錄。實作者漏改時,iOS 的結果寫進 `artifacts/android/`,沒有測試會紅。
2. 按功能跑(`--changed`、`--feature`、`--case`)在 iOS 上沒有任何條款。推送前可以靠 `feature_runs` 放行,所以這是放行路徑。
3. 按功能的紀錄由 `_e2e_feature_record` 寫,跟整套是兩段程式。「查證紀錄多寫 `platform` 與 `device`」只在 S6(整套)被驗。實作者只改整套那段,按功能寫出的紀錄就沒有這兩欄。
4. S9 只測挑模擬器的擋下分支。`LUMOS_E2E_SIMULATOR` 指定成功、多台時靠名字挑中一台,這兩條成功分支沒有條款,也不在預期值表。
- file: `scripts/lumos:63258`
- file: `scripts/lumos:64318`
- file: `scripts/lumos:64396`

### i4
severity: minor
blocking: 否,iOS 使用者照錯的指令跑會被 S13 擋下並指到正確腳本,不會產生錯的紀錄。
引句:「使用說明寫進 `skills/lumos-android-evidence/`,技能的觸發說明加上 iOS;不另開一個技能」
1. `lumos-project-notes` 的 `SKILL.md`、`reference.md`、`commands/04-自檢與健康.md` 都叫代理跑 `android-e2e-run.sh`。iOS 專案的代理讀到後會先跑錯支。
2. 指令索引裡 `android-e2e` 的說明寫「Android 專案…在真機上整套驗收」,`--help` 寫「Android 端到端驗收」。這兩處不讀任何專案設定,照平台給字的函式套不上,計劃沒講要改成中性字樣。
3. 同一個技能檔的標題與整套效能診斷內容都是 Android。只在觸發說明加 iOS,iOS 使用者會讀到逐層效能診斷那一大段,而計劃說 iOS 不驗效能。
- file: `skills/lumos-project-notes/SKILL.md:96`
- file: `scripts/lumos:118660`
- file: `scripts/lumos:120338`

### i5
severity: minor
blocking: 否,是接入說明缺步驟,擋下訊息會逐步指出缺什麼。
引句:「使用說明、筆記與發放清單跟著補。」
1. 這條標了 `noclause`,〈做法〉也沒列接入步驟。從零到第一次推送至少要做:
   - 用 `install.sh --platform ios --device <UDID> --app-id <id>` 裝截圖工具包並錄基準圖。
   - `.gitignore` 加 `.lumos/artifacts/` 與 derivedData 路徑。
   - 寫出可照抄的 `build` 範例,例如 `xcodebuild -destination 'generic/platform=iOS Simulator' -derivedDataPath …`。
   - 寫出對應的 `app` 路徑 `…/Build/Products/Debug-iphonesimulator/X.app`。
   - 講明設定合進主線前,推送不會要求驗收。
2. `build` 指令拿不到腳本挑到的 UDID。說明不寫 generic 目的地時,使用者會在 `build` 裡寫死某台機型,跟 `LUMOS_E2E_SIMULATOR` 指到的那台脫節。
3. 預期值表的 `app: build/Lab.app` 不是 `-derivedDataPath` 的實際產物路徑,照抄會在安裝那步找不到。
- file: `skills/lumos-android-evidence/SKILL.md:36`

### i6
severity: minor
blocking: 否,只是提醒看不到,不影響判定。
引句:「`lumos macrobench --check-config` 印一行提醒,列出最多 10 個」
1. 一般使用者不會自己敲 `--check-config`,是執行腳本的 `load_config` 在叫它。
2. `load_config` 抓走輸出,回 0 時什麼都不印。iOS 腳本照 Android 那支寫,提醒永遠不出現在跑驗收的人眼前。S5 直接呼叫 `--check-config`,測不出這件事。
3. 要在計劃寫明:回 0 時腳本把提醒行轉印出來。
- file: `scripts/templates/android-e2e-run.sh:167`

### i7
severity: minor
blocking: 否,有出路(寫進 `non_app_dirs`),屬於誤擋。
引句:「這次改到的檔,扣掉 `app_dirs` 包住的、驗收素材與 `.lumos/`、`non_app_dirs` 包住的之後」
1. 改到的檔清單來自 `git diff --name-only --no-renames`,刪掉的檔與改名前的舊路徑都在裡面。
2. 刪掉一個 `app_dirs` 外的舊資料夾(例如廢棄的 `Prototype/`),裡面的 `.swift` 會擋推送。使用者得為一個已經不存在的資料夾加設定。
3. 既有的 Gradle 建置檔那一擋要求檔在被推送提交裡存在。iOS 這條要不要比照,計劃沒寫,S15 與預期值表也沒有刪檔的例子。
- file: `scripts/lumos:64739`
- file: `scripts/lumos:64776`

### 其他各節
- **白話、名詞、需求原話、實測**:已讀,無 finding。
- **設定**:除 i2、i6 外無 finding。
- **執行腳本**:除 i5 外無 finding。截圖工具包 iOS 版確實認 `MAESTRO_UDID`、寫 `PLATFORM=ios`,與計劃一致。
- **判定與紀錄**:除 i3 外無 finding。舊版 lumos「缺 `apk` 就不合格、主線沒有時不要求」的說法跟程式一致。
- **不做、舊否決比對、依據來源、回退**:已讀,無 finding。
- **實務隱患**:相容見 i1;回滾、併發(UDID 鎖加三份雜湊)、效能(只看檔名)、安全(`build` 與 Android 同樣的信任)、外部呼叫(不連網)無 finding;守衛面的漏擋見 i2、誤擋見 i7。
- **發放清單**:`test_010_arch_target.py` 確實守著範本與清單一致,計劃這句屬實。

### 附帶的圖譜節點
- `android-e2e-acceptance`:會動到,見 i1、i3。S4 守住 Android 的指紋。
- `codex-harness`:不影響。開場掛鉤只改提醒字樣,事件接法不變。
- `lumos-cli-lifecycle`:不影響 sentinel 外內容保留的合約。發放清單多一支檔,不碰 re-inject。
- `design-loop`:不影響,處置閘沒有改。
- `lumos-cli-read`:不影響,search 的濾網沒有改。
- `reversibility-governance-ledger`:不影響,沿用 `android-e2e` 這個帳種,只多一個結果碼。
- `pitfalls-code-loop`:不影響分級。`code-loop check` 裡的 E2E 那一道多一個平台分支,字樣問題見 i1。
- `cross-family-audit`:不影響,沒有動派席。
- 只列名的四篇(探針來源、check-j-regen-guard、取 git 路徑去尾、指令索引):我沒打開。就計劃的改動範圍看,沒有碰它們主題的地方。

最高等級 major,blocking 3 條(i1、i2、i3),另有 minor 4 條。
