severity: major

## F1 原始檔清單裡的路徑有跳脫,照字面比對會讓帶空白的檔全部變成沒檢查到
severity: major

blocking: 是,照字面實作,資料夾名帶空白的專案上,新告警會直接放行。

引句:「把所有原始檔清單解成真實路徑、去重後寫成」

spec 的〈實測〉只說清單「內容是絕對路徑」,但 Xcode 27.3 寫出的 `*.SwiftFileList` 有反斜線跳脫。我實測讀到:

- `…/邊界-sonnet/中\ 文\ #50%41/Pkg/Sources/Lib/中\ 文#a%41.swift`
- `…/p2/Sources/Lib/a\ (b)\'s/q\"x\ $y&z;[1].swift`

也就是空白、單引號、雙引號前面都多一個 `\`。`#`、`%`、`$`、`&`、中文不跳脫。

- **會怎麼錯**:實作者一行一行原樣寫進 `.covered`,閘的 `_lint_project_covered`(file: `scripts/lumos:58458`)不解跳脫,`My App/ContentView.swift` 就對不上 `My\ App/ContentView.swift`。
- **後果**:該檔被列成沒檢查到,`_lint_project_collect` 丟掉它的 warning,推送放行。
- **測試抓不到**:S3 若用手寫、不含空白的假清單,會是綠的。

spec 要寫明解跳脫的規則,S3 要加一個含空白與引號的案例。

## F2 建置失敗時,沒被型別檢查的檔照樣列在涵蓋清單
severity: major

blocking: 是,會把根本沒編到的改動判成乾淨。

引句:「一份清單都沒有時寫空檔,讓閘把改到的檔列成沒檢查到。」

清單在編譯前就寫好了。實測:模組 A 有 `E.swift`(型別錯)和 `W.swift`(沒用到的變數),模組 B 依賴 A,`B.swift` 也有沒用到的變數。`xcodebuild build` 回 65,結果檔只有 E 的 1 條 error,W 和 B 的告警都不在。但 A 和 B 的 `SwiftFileList` 都已產生,列出 `A/E.swift`、`A/W.swift`、`B/B.swift`。

- **兩版同一條建置錯誤**(改動前就壞,例如某個目標在這個目的地編不過):error 互相抵掉,`B.swift` 在清單裡,所以不點名沒檢查到。這次在 `B.swift` 新增的告警就被判成乾淨。`_lint_project_build_fail` 的原因只附在沒被涵蓋的檔上(file: `scripts/lumos`,`_lint_project_uncovered`),這裡不會出現。
- **只有改動前那版壞**(這次提交修好編譯):改動前沒產出的既有告警,在現在那版全部算成新增,誤擋。

spec 應規定:建置狀態不是成功時寫空的涵蓋清單,或只列確實編完的模組。

## F3 巨集展開裡的告警位置在暫存目錄的產生檔,會被靜默丟掉
severity: major

blocking: 是,使用者自己寫的 SwiftUI `#Preview` 內容裡的新告警會被放行,而且那支檔算已檢查。

引句:「位置落在建置資料夾裡的(抓下來的套件、產生的程式):告警不收」

spec 假設產生的程式在建置資料夾裡,但巨集展開不在。實測 `#Preview { let q = 3; return V() }`,結果檔的位置是:

`file:///var/folders/…/T/swift-generated-sources/@__swiftmacro_3Lib0012Aswift_…7PreviewfMf_.swift`,行號 18

- 這個位置既不在建置資料夾,也不在專案樹,結果檔裡也沒有任何欄位指回 `A.swift`。
- 閘的 `_lint_project_keep` 對不在掃描清單的 warning 直接略過,而 `A.swift` 在涵蓋清單裡,結論是乾淨。
- 建置輸出只印 `macro expansion #Preview:19:21`。
- `@Observable` 的屬性初值那種,在原始位置另有一條,所以不受影響;`#Preview` 只有產生檔那一條。
- 兩份同內容的套件放在不同路徑建,產生檔名相同,所以問題不在不穩定,而在對不回原始檔。

spec 至少要決定怎麼處理這類位置(對回原始檔,或列入〈不做〉並講出來),S8 的文件要寫明。

## F4 C、Objective-C 檔永遠不在涵蓋清單
severity: minor

blocking: 否,只有宣告了 `m`、`c` 副檔名的專案會碰到,而且結果是講沒檢查到,不是假乾淨。

引句:「建置資料夾裡每個模組、每種處理器各留一份原始檔清單」

實測混合目標:`c.m` 的 `#warning` 有進結果檔(類別是 `User-Defined Issue`,訊息被改成首字大寫 `Hello-c`)。但 C 系目標只有 `*.LinkFileList`(內容是 `.o`)和 `.resp`,沒有 `SwiftFileList`,所以 `c.m`、`d.c` 不會進 `.covered`。文件應寫明這支指令只涵蓋 Swift,或 C 系告警不收。

## F5 額外參數再帶 `-derivedDataPath` 或 `-resultBundlePath` 會每次建置失敗並放行
severity: minor

blocking: 否,閘仍會講沒檢查到。

引句:「輸出原樣轉到標準錯誤。額外參數接在最後。」

實測兩種重複都是 rc=64,訊息為 `option '-derivedDataPath' may only be provided once`(`-resultBundlePath` 同樣),指定的結果檔不產生。

照 spec,兩版各寫一條相同的合成錯誤和空清單,互相抵掉,每次推送都放行。這是宣告寫錯,應在開跑前就回 2「擋下:」,不寫報告。

## F6 專案設定壓掉告警時,照樣算檢查過
severity: minor

blocking: 否,是專案自己的設定,但要講出來。

引句:「把所有原始檔清單解成真實路徑、去重後寫成」

實測 `SWIFT_SUPPRESS_WARNINGS=YES` 與 `OTHER_SWIFT_FLAGS=-suppress-warnings`:狀態成功、告警 0 條。原始檔清單照常產生(同一套件不壓時報 1 條),閘會回乾淨。S8 的文件應列出這種情形。

另外實測「告警當錯誤」(`SWIFT_TREAT_WARNINGS_AS_ERRORS=YES`):同一條變成 error、類別仍是 `NoUsage`、建置失敗,照 spec 會擋。但同樣受 F2 影響。

## F7 逾時或中斷時,編譯子程序不在同一個程序群組
severity: minor

blocking: 否,我的小案例裡殘留程序 20 秒內自己結束,大專案的持續時間沒量。

引句:「閘對整專案命令已有總時限,逾時整組收掉、記成沒檢查到」

實測:用 `start_new_session` 開 `xcodebuild`,`SWBBuildService` 和每個 `swift-frontend` 都各自是獨立的 pgid。對 `xcodebuild` 的群組 `killpg(SIGKILL)` 之後,多個 `swift-frontend` 變成 ppid 1 繼續編譯。所以「整組收掉」對 Xcode 不成立,工作樹被 `rmtree` 時可能還有程序在寫。

被 SIGKILL 時轉接指令自己的清理不會跑,建置資料夾只能靠外層清暫存區。手動執行時給的 `--out-dir` 會留下它(我中斷後它還在,29 MB)。

## 各節
- 白話、需求原話、為什麼:已讀,無 finding。
- 實測:見 F1、F2。告警跨多行時位置取起始行(`old(` 那一行),行號從 0 起算,與 spec 一致。路徑含中文、空白、`#`、`%` 時,結果檔的位置網址有正確百分號編碼(`%23`、`%2541`),尾端的 `#…` 帶 `Timestamp`。
- 範圍 1:見 F1 到 F3、F5。整模組最佳化加單一處理器時清單仍在(只剩 arm64 一份)。方案名打錯時有結果檔,1 條沒有位置的錯誤,與 spec 一致。
- 範圍 2、3、4:已讀,無 finding。
- 驗收條款、預期值表:缺 F1 到 F3 的案例。`build` 不編測試目標(SwiftPM 方案實測只有 `Lib` 的清單),與 S7 的「沒被編到」一致。
- 不做、依據來源、回退、審計修正紀錄:已讀,無 finding(F7 對應依據來源的「時限靠閘」列)。
- 實務隱患:併發與資源釋放見 F7;磁碟與效能沒在大專案上量。

## 附帶節點
- `Systems/pitfalls-lint-adapter`:範圍 2 不破壞「一份清單都沒交時不核對涵蓋」那條,方向一致,落地時要補寫。F2 會削弱「改到的檔不在清單裡就不算乾淨」的意圖。F7 碰到「中斷時建置子程序要收乾淨」那條 PITFALL。連帶編譯錯誤那幾條不受影響。
- `Systems/lint-declaration-health`:不破壞。本設計不改健檢、範本與宣告校驗,新指令沿用整專案宣告的既有格式。

## 沒試
- `.xcodeproj` 或 `.xcworkspace` 專案(只試了 SwiftPM 套件)。
- 方案的 build 動作包含測試目標的情形。
- 輸出資料夾放在專案裡面。
- 其他 Xcode 版本的結果檔格式。本機 27.3 的 `get build-results` schema 版本是 0.5.0,`sourceURL` 是選填。

實驗目錄我已刪除。F5 的兩次測試中,`xcodebuild` 另外在系統暫存區寫了錯誤結果檔(`/var/folders/…/T/ResultBundle_2026-23-12_*.xcresult`),超出我那一層,所以沒刪。

最嚴重等級:major;blocking 3 條(F1、F2、F3)。
