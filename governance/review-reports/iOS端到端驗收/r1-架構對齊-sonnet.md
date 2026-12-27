severity: major

**1. 分層與依賴方向:對齊。**
- 碰模擬器的事全在新的 `ios-e2e-run.sh`,lumos 只判定與寫紀錄,跟 `scripts/lumos` 約 63107 行「lumos 不碰裝置」同一條界線。
- 判定、紀錄、推送前檢查沿用同一套。三份雜湊仍寫進既有的 `apk` 欄,截圖仍呼叫同一支 `visual-check.sh`。
- 沒看到跨層直呼。

**2. 命名與錯誤處理:大致對齊,一處沒寫齊(a2)。**
- 腳本名、`.lumos/artifacts/ios/`、`~/.cache/lumos/ios-e2e-lock/<UDID>`、`t_ios_e2e_*`、回傳碼都照 Android 的樣式。
- 結果碼 `uncovered-ios-file` 跟 `uncovered-module`、`uncovered-build-file` 同一種寫法。
- 沿用指令名 `android-e2e` 與 `LUMOS_SKIP_ANDROID_E2E`,計劃有寫理由。

**3. 第二種做法:一處不對齊(a1)。**
- 照抄函式再用測試比語法樹,跟 `t_android_e2e_ai_count_copies_agree` 的既有做法一致。鎖也照 Android 腳本。
- 用副檔名認「沒涵蓋的檔」是新做法,但同一個 Xcode 專案的多個目標沒有建置檔,計劃的理由站得住,這部分不列。
- `non_app_dirs` 改了語意,這部分列為 a1。
- ⚠ 平台分支打算用「一支函式給字」,專案其他地方的分語言差異多用常數表(例如 `_MODULE_CMDS_BUILD_FILES`)。兩種寫法都不算引入新做法,交編排者,不列 finding。

**4. 落點:對齊。**
- 判定與推送前的程式仍由 `Systems/android-e2e-acceptance` 管。新腳本另開 `Systems/ios-e2e-acceptance`,符合「每支程式檔有家」,也跟記憶體收集、效能判定各自成篇的分法一致。
- 實作時,Android 那篇的 `responsibility` 要補上平台分支,計劃已寫「那篇補平台這個分支」。

### a1
severity: major
blocking: 是,同一個設定鍵在兩個平台有兩種免除規則,而既有的模組邊界認法可以直接用在 Swift 套件上。
引句:「iOS 沒有便宜又可靠的模組邊界可以停」

1. 既有做法:`non_app_dirs` 的一項只管到底下下一個有建置檔的資料夾為止。這是刻意的決定,理由是外層資料夾寫進去,不該把裡面會進 App 的模組一起消音。
2. 專案已經把 `Package.swift` 當 Swift 的模組邊界:`_gradle_module_of` 與 `_dir_has_build` 都明寫 Swift 套件共用,`_MODULE_CMDS_BUILD_FILES` 也登記了它。提交樹那邊用的 `_gradle_tree_present` 只吃路徑清單,問得到 `Package.swift`。
3. 設計改成 `non_app_dirs` 管底下全部,理由是沒有可靠邊界。這個理由只對同一個 Xcode 專案裡的多個目標成立,對本地套件不成立。結果是外層資料夾一寫,裡面的本地套件跟著被消音。
4. 同一方向的另一處:Android 的全域建置檔不能用資料夾項免除,要逐檔明列。iOS 把 `project.pbxproj`、`.xcconfig`、`Package.resolved` 跟一般原始碼放在同一條規則,資料夾項就能免除。
5. 建議:副檔名清單照留,用來認「哪些檔會進 App」。免除規則沿用「遇到 `Package.swift` 資料夾就停」。若維持現在的設計,計劃要寫明為何不重用這套認法。

佐證:
file: `scripts/lumos:64751`
file: `scripts/lumos:106645`
file: `scripts/lumos:106728`
file: `scripts/lumos:8308`
file: `docs/lumos-toolchain-knowledge/Systems/android-e2e-acceptance.md:93`
file: `docs/lumos-toolchain-knowledge/Systems/android-e2e-acceptance.md:94`

### a2
severity: minor
blocking: 否,結構沿用同一道擋下,只是結果欄位與訊息分支沒照鄰居寫齊。
引句:「擋下時印兩條出路:會進 App 的加進」

1. 既有的沒涵蓋擋下,結果帶 `gate_code`、`gate_classes`,以及各類自己的清單鍵(`uncovered_modules`、`uncovered_build_files`)。原因句用 `_e2e_shown` 點名,寫不進清單的路徑另外點名。
2. `_cl_say_e2e_block` 與 `_cl_say_e2e_next` 是靠這些清單鍵選「在意的原因」與「接下來」。設計只寫了結果碼,沒寫清單鍵叫什麼。照字面實作的話,會落到指紋不符那段通用訊息。
3. 建議在計劃寫明:新增哪個清單鍵、兩支印字函式各加哪個分支、`gate_classes` 照帶,並沿用 `_e2e_shown` 與寫不進清單的點名。

佐證:
file: `scripts/lumos:64865`
file: `scripts/lumos:117626`
file: `scripts/lumos:117657`

我沒有建臨時目錄、沒有改任何檔,也沒有跑測試或開模擬器。

不對齊共 2 條,其中 major 1 條。
