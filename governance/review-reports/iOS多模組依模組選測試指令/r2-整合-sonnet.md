severity: major

1. **新規則丟掉測試時,使用者看到的訊息指向錯的方向,看不出原因。**
   - 輸入:`Verify/Smoke/LoginChecks.swift`,內容是 `import AppTestSupport`(輔助模組裡轉出 XCTest)加一支 `func testLogin()`。檔案沒有直接 import,路徑也不像測試。
   - 走到哪:`_walk_test_files` 丟掉這支檔,名字不在掃描結果裡,但原始碼裡有,於是判成 `fake`。
   - 壞在哪:合約測試閘印「綁的名字不是真的測試方法(偽證據)」,後面接 `attr_hint`「XCTest: func test*() / Swift Testing: @Test func 任意名(兩代都認)」。使用者寫的正是 `func test*`,提示卻說這種寫法認得。
   - 出口「把檔名或資料夾取成 `Tests` 結尾就會收」只寫在計劃的〈實務隱患〉。做法與 S6 都沒要求改 `attr_hint`、錯誤訊息或使用說明去講這件事。改之前這支測試是判得過的。
   - file: `scripts/lumos:7147`

severity: major
blocking: 是(原本綠的合約會被擋,訊息讓人查不到原因)
引句:「真測試被誤排除時,把檔名或資料夾取成 `Tests` 結尾就會收。」

2. **「平台根自己的名字」會隨 checkout 資料夾名改變,同一個提交有兩種判定。**
   - 單平台,或平台 `root` 是 `.` 時,平台根就是 repo 的 checkout 目錄,名字不是專案內容。
   - 輸入:repo 放在 `~/dev/SpeedTest`(測速 App)。`App/Net.swift` 有一般函式 `testConnection`,沒有 import;`Packages/Pay/Tests/…` 有同名真測試。
   - 在原 checkout:根名以 `Test` 結尾,所有 `.swift` 都「像測試」,整條排除規則失效。結果是一半表內、一半表外,判證不出,r1 要修的問題原樣回來。
   - 在殺傷力沙盒:工作樹路徑固定是 `<暫存>/…/wt`(file: `scripts/lumos:34451`),規則生效,判定不同。CI 或別人 clone 成 `speed-test` 也會不同。
   - 另外,根若以相對路徑 `.` 傳入,`Path(".").name` 是空字串。計劃沒說要先取絕對路徑或 resolve。
   - 預期值表只考慮「平台根本身就是測試資料夾」,沒考慮根名是任意的 checkout 名。

severity: major
blocking: 是(判定取決於資料夾叫什麼,推送前的閘與沙盒、CI 會互相矛盾)
引句:「路徑:從平台根自己的名字起算,有一段資料夾名、或檔名(去副檔名)以 `Test`、`Tests` 結尾。」

3. **S6 清單漏掉會變假或不完整的句子。**
   - `reference.md` 的〈測試棧 profile〉段描述 `swift-xctest`「兩代並收」。新規則後,沒 import 且路徑不像測試的檔不收,下載資料夾也不收,這段沒寫。file: `skills/lumos-project-notes/reference.md:693`
   - `guard kill` 段寫「Gradle 多模組專案每個模組的測試任務不同時…寫一張 `module_cmds`」,Swift 套件沒提。file: `skills/lumos-project-notes/reference.md:530`
   - S6 對 reference 只列〈多模組專案依模組選測試指令〉與〈多平台〉引言兩處,人工核對不會碰到上面兩處。
   - 要改的那一節裡,「鍵指的資料夾裡要直接放著 Gradle 建置檔」「模組的建置檔要用預設檔名(`build.gradle.kts`…)」兩條對 Swift 也是假的。清單括號只點名「只有 Gradle 能寫表」那句,實作時要整節逐條改。

severity: minor
blocking: 否(只影響說明文字,不影響判定)
引句:「`skills/lumos-project-notes/reference.md`:〈多模組專案依模組選測試指令〉那一節(含「只有 Gradle 的 profile 能寫表」那句)」

4. **⚠ 只支援 iOS 的套件,使用者照說明寫不出指令。**
   - 我照計劃寫「App 加兩個套件」的設定,能跑 `swift test` 的那一列寫得出來:
     ```json
     {"platforms":{"ios":{"profile":"swift-xctest","root":".",
       "run_cmd":"xcodebuild test -scheme App -destination 'platform=iOS Simulator,name=<模擬器>' -only-testing:AppTests/<類別>/{method}",
       "module_cmds":{
         "Packages/Pay":"swift test --package-path Packages/Pay --filter '[./]{method}(\\(|$)'",
         "Packages/Ui":"??? 只支援 iOS"}}}}
     ```
   - JSON 跳脫與 `{method}` 代換我用 `_run_cmd_expand` 試過,第一列沒問題。
   - `Packages/Ui` 那一列,計劃只說「要寫 `xcodebuild`」,沒說用哪個 scheme、要不要先 `cd` 進套件資料夾、能不能從有 `.xcodeproj` 的根跑。〈實測〉與〈依據來源〉只驗了 `swift test --package-path`。
   - 這是常見情況:驗證紀錄裡的 IceCubesApp 有 13 個本地套件,全部只支援 iOS。file: `docs/lumos-toolchain-knowledge/Verification/2026-12-18_iOS補棧在真實App重驗.md:24`
   - S7 沒要求兩個套件裡有 iOS 專屬的,可以全用 `swift test` 過關。我沒有實跑 xcodebuild,所以標 ⚠。
   - 建議:S6 要一個實跑過的 iOS 專屬套件指令例,S7 的自造專案至少一個套件 `import UIKit`。

severity: minor
blocking: 否(缺的是沒驗過的說明例,不會造成假綠)
引句:「只支援 iOS 的套件不能用 `swift test`(它在 Mac 上編譯),要寫 `xcodebuild`」

5. **import 的比法沒講行首空白,照字面實作會漏掉條件編譯裡的 import。**
   - 輸入:非 `Tests` 路徑的檔寫成 `#if canImport(Testing)` / 縮排的 `    import Testing` / `#endif`。
   - 「從行首比,前面可以有屬性與存取修飾詞」沒列空白。寫成 `^(@…)*import` 就比不到,真測試被丟掉,訊息同第 1 條。
   - 預期值表沒有這一列。要講明行首空白可有。

severity: minor
blocking: 否(要路徑同時不像測試才會中,補一句加一列就好)
引句:「內容有一行 import XCTest 或 Testing:從行首比,前面可以有屬性(`@preconcurrency`)與存取修飾詞(`public`)」

6. **指令的相對基準寫成「專案根」,實際是平台根。**
   - 合約測試閘用平台的 `root` 當執行目錄。
   - 多平台且 `root` 是 `ios` 時,照「從專案根」寫 `--package-path ios/Packages/Pay` 會指到不存在的 `ios/ios/Packages/Pay`,指令失敗,判紅。
   - S6 的清單沒要求講這件事。說明文件現有句子只講「鍵」相對平台根,沒講指令裡的路徑。

severity: minor
blocking: 否(會紅、不會假綠)
引句:「`swift test --package-path <套件資料夾> --filter …` 可以從專案根跑指定套件」

**固定席節點**
- `Systems/lumos-cli-lifecycle`:合約是 re-inject 只覆蓋 sentinel 之間的內容。本設計只改替代指令常數與它的註解,不影響。
- `Systems/gradle模組認法`:抽底層函式、快取鍵多一格都保留 Gradle 行為。責任欄要改,S6 已列,不影響它宣稱的行為。
- `Systems/test-profile-multiplatform`:「swift-xctest 兩代並收」的行為會被收窄,見第 1、2 條;S6 已列這篇。
- `Issues/Swift測試有兩成多認不出來`:與本設計不衝突,本設計不改測試樣式。

**實務隱患**
- 併發:無,快取是單次執行自己的,沒有新的共用檔。
- 效能:無,import 比對用已經讀進來的內容,下載資料夾略過讓走訪變少。
- 資源:無,沒有新的子程序或暫存檔。
- 回滾:無新問題,計劃寫的退版行為(表被舊版拒絕、判證不出)是擋不是放。
- 相容:有,見第 1、2 條。

我的臨時目錄已用指定的字面指令刪掉,repo 沒有改動。

最嚴重等級 major,blocking 2 條(第 1、2 條),minor 4 條。
