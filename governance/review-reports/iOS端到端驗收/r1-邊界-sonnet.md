severity: major

### b1
severity: major
blocking: 是(改到的 App 程式沒驗過就推得出去)

引句:「加上檔名 `Package.swift`、`Package.resolved`,以及 `.xcassets`」

1. 輸入:本地套件或 SDK 以 git 子模組掛在 `Packages/Pay`,沒列進 `app_dirs`,推送只更新子模組指標。
2. 我在臨時 repo 實跑:`git diff --name-only --no-renames HEAD~1 HEAD` 只印 `Packages/Pay` 一行,裡面的 `.swift` 一支都不出現。
3. 這個路徑沒有副檔名,也不在那幾種資料夾裡,所以「沒涵蓋」不擋。它也不在指紋範圍,兩端指紋相同,最後判成不要求驗收。
4. 整包 App 程式換版,推送檢查一聲不響。語料裡 owncloud 的 `ios-sdk` 就是這種子模組,telegram 有 14 個子模組。
5. 修法要能認出 diff 裡的子模組項目(模式 160000),並在 S15 補一列預期值。

file: `scripts/lumos:64739`
file: `scripts/lumos:65092`

### b2
severity: major
blocking: 是(這條閘宣稱要抓的漏列套件,只改資源時抓不到)

引句:「多模組專案新加一個本地套件、忘了列進 `app_dirs` 時,這條照樣擋得到。」

1. 輸入:本地套件沒列進 `app_dirs`,推送只改它 `Resources/` 裡的 JSON、注入網頁的 `.js`、字型或音效。
2. 這些副檔名不在清單裡,指紋也沒變,推送直接過。引句的保證只在改到清單內副檔名時成立。
3. 我對 20 個專案的語料數過。排除路徑名帶 test、fixture、example、third-party 這類的,也排除素材目錄內的檔之後,清單外的有:
   - `.json` 1572、`.png` 874、`.svg` 848
   - `.S` 218、`.js` 144、`.wav` 129、`.mp3` 59
   - `.ttf` 與 `.otf` 共 59、`.xcprivacy` 38、`.intentdefinition` 30
4. 這些數字是按路徑濾的上限,不是逐支確認進 App。抽看到確實進 App 的例子:homeassistant 的 `Sources/App/Resources/WebSocketBridge.js`、kickstarter 的 `Library/Resources/onboarding-flow-*.json`、KDS 的 Inter 字型。
5. Xcode 26 的 `.icon` 圖示資料夾(`icon.json` 加圖檔,nextcloud、mastodon、keepassium 都有)也整個漏掉。
6. Android 那條是「沒涵蓋的模組裡任何檔」都擋,iOS 這版比它鬆很多,計劃沒寫這個落差。
7. 修法二擇一:反過來用「不進 App 的清單」(`.md` 這類)排除;或補上 `.icon` 資料夾、資源副檔名、`.s`、`.S`、`.hpp`、`.modulemap`、`.pch`,並認得 `Sources/`、`Resources/` 底下的任何檔。

file: `scripts/lumos:64816`

### b3
severity: major
blocking: 是(相依版本或建置設定換了,不要求重驗)

引句:「`.entitlements`、`.xcconfig`、`.pbxproj`、`.xcscheme`」

1. 輸入一:CocoaPods 專案,`Pods/` 被 git 忽略,推送只改 `Podfile` 與 `Podfile.lock`,換掉某個 SDK 版本。
2. 兩支檔都沒有清單裡的副檔名,也不是列出的兩個檔名,而且放在專案根、不在 `app_dirs`。結果不擋,App 裡的二進位已經換了。`Cartfile.resolved` 同樣。
3. 輸入二:XcodeGen 專案,改根目錄的 `project.yml`(相依版本、編譯旗標)。`.yml` 不在清單,語料裡 elementx、kiwix 都有根目錄的 `project.yml`。產生出來的 `.xcodeproj` 沒進版控時,沒有任何一支檔會觸發。
4. 清單收了 `Package.resolved`,卻沒收同樣作用的 `Podfile.lock`。

file: `scripts/lumos:64816`

### b4
severity: minor
blocking: 否(挑錯時安裝會失敗,或被「多台」擋下,不會假通過)

引句:「只看開著的(`simctl list devices booted -j`)。順序是環境變數」

1. `booted` 清單按 runtime 分組,watchOS、tvOS、visionOS 的模擬器開著時也在裡面。計劃沒寫只收 iOS 的 runtime。
2. 帶手錶擴充的專案開著一台 iPhone 加配對的 Watch,照字面是兩台。沒寫 `simulator` 就被擋,使用者看到的是「多台」。
3. 只開著一台 Apple TV 時,照字面是「剛好只開一台」,會挑它、跑完建置、到安裝才失敗。
4. S9 與預期值表只有 iPhone 加 iPad 與同名兩台。要補「非 iOS 的裝置不算」一列。

### b5
severity: minor
blocking: 否(只影響提醒內容,不影響擋不擋)

引句:「沒寫 `exclude`、而 `app_dirs` 底下有名字以 `Tests` 結尾的資料夾時」

1. 計劃沒寫要從哪裡列資料夾。
2. 照字面走工作目錄時,`app_dirs: [Packages]` 底下的 `.build/checkouts/*/Tests` 全部算進來。它們被 git 忽略、本來不在指紋裡,卻會佔掉那 10 個名額,讓使用者把相依套件的路徑寫進 `exclude`。
3. 要寫明從 git 追蹤的檔推出資料夾,排序後列,並註明總數。

### b6
severity: minor
blocking: 否(缺邊界預期值)

引句:「Maestro 是 2.12 以上(更舊的在 Xcode 27 開不起來)」

1. S10 與預期值表只有 `2.11.0` 一列。
2. 照字串比大小時,`2.9.0` 排在 `2.12` 後面,會被放行,而 S10 的測試照綠。
3. 版本輸出讀不出數字(空的、多一行升級通知)時該擋還是該過,計劃沒寫。本機目前只印 `2.14.0` 一行。
4. 要補 `2.9.0`、`2.12.0`、讀不懂三列。

### b7
severity: minor
blocking: 否(結果是截圖紅燈,不會假通過)

引句:「有截圖時查工具包的 `visual-env.sh` 是 iOS 版(`PLATFORM=ios`)」

1. 工具包的 iOS 範本(repo 外,`lib/visual-env.ios.sh.tmpl`)在沒設 `DEVELOPER_DIR` 時,固定指向 `/Applications/Xcode.app`。
2. 使用者只裝 `Xcode-beta.app`、用 `xcode-select` 指過去時,執行腳本的 `xcrun` 正常,建置與流程都跑得過。到截圖那一步,工具包裡的 `xcrun simctl` 因路徑不存在而失敗,訊息卻是「模擬器沒開」。
3. 兩個 Xcode 並存時,截圖與裝置欄記的 Xcode 版本也不是同一套。
4. 執行腳本呼叫 `visual-check.sh` 時,要把自己用的 `DEVELOPER_DIR`(`xcode-select -p`)帶進環境。

### b8
severity: minor
blocking: 否(只是字面矛盾)

引句:「寫 `ios` 時改用 iOS 的設定鍵;不寫就是 Android,行為一字不變。」

1. 〈推送前〉最後一條又把開場掛鉤與體檢那兩行改成不分平台的「端到端驗收」,Android 專案看到的字因此變了。
2. S4 只守設定檢查、指紋、擋下訊息,這處變動沒有條款守,也沒寫成例外。
3. 範圍第 1 點要註明這兩行例外。

### 逐節結果
- 白話、名詞、需求原話:已讀,無 finding。
- 實測:已讀,無 finding。三份雜湊只用 6 個檔的小 App 量過,計劃有自陳。S16 宜再加一個內嵌框架或擴充套件,這是建議,不列 finding。
- PRIOR-ART、RETIRE-IF:已讀,無 finding。
- 範圍:b8。
- 設定:b5。二進位 `Info.plist`、缺識別碼鍵、`app` 路徑含空白,照「跟 `bundle_id` 不同就失敗」與參數傳遞走得通。
- 執行腳本:b4、b6、b7。
- 判定與紀錄:已讀,無 finding。
- 推送前:b1、b2、b3。上千支沒涵蓋的檔只做字串比對、訊息只列 10 支,時間與長度沒有問題。
- 筆記落點、不做、舊否決比對:已讀,無 finding。
- 驗收條款、預期值表:S15 缺子模組、資源檔、相依鎖定檔三種列(b1–b3),S9、S10 缺邊界列(b4、b6)。
- 依據來源、回退:已讀,無 finding。

### 實務風險類
- **併發**:無新 finding。同一台模擬器有工作目錄外的鎖,旁路重裝靠三份雜湊發現。
- **效能**:無。雜湊相對建置很小,推送前那條只比路徑。
- **資源釋放**:中斷時收子程序、放鎖,沿用 Android 函式。工具包 iOS 版跑完不還原狀態列覆蓋與淺色外觀,那是工具包既有行為,不列 finding。
- **回滾**:無。回退節寫了解除方法。
- **守衛面**:有,即 b1–b3。
- **資料、安全**:無。產物沒被忽略就不開跑,識別碼與模擬器名只當參數傳。
- **外部呼叫**:無,不連網。
- **金流、不可逆寫入**:無,只寫本機產物與紀錄。

### 附帶節點逐條
- `Systems/android-e2e-acceptance`:判定與紀錄加平台分支,由 S4、S13 守住。唯一可見變動是 b8。
- `Systems/codex-harness`:不影響,入口掛鉤只改一行字樣。
- `Systems/lumos-cli-lifecycle`:不影響,計劃沒動 re-inject 的標記區間。
- `Systems/lumos-cli-read`:不影響,search 的濾網沒被碰。
- `Systems/design-loop`:不影響,處置閘沒被碰。
- `Systems/check-j-regen-guard`:不影響,沒動筆記重建。
- `Systems/reversibility-governance-ledger`:不影響,放行事件沿用既有寫法。
- `Systems/pitfalls-code-loop`:不影響分級。推送檢查多一個 iOS 分支,漏擋面就是 b1–b3。
- 只列名的四篇(`cross-family-audit`、兩篇 Issue、一篇 Verification):我沒有讀正文。從計劃的改動面看碰不到它們的主題,這點未經查證。

臨時目錄 `/tmp/lumos-seat-work/iOS端到端驗收/邊界-sonnet` 已刪,被審 repo 沒有改動,沒開模擬器、沒跑測試。

總結:最高等級 major,blocking 3 條(b1、b2、b3),minor 5 條。
