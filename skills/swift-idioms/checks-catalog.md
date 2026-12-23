# Swift 檢查型錄

這支檔目前只有一張表:Swift 告警規則包(`configs/ast-grep/swift/`)各條代號對照的〈告警型錄〉([[Projects/iOS規則包接回合結束檢查_計劃]])。

## 告警型錄

每條規則的訊息開頭是這裡的代號(`[SGS-n]`),規則 id 是 `sw-` 開頭的檔名。代號只准往後加、不重用。級別:接閘 = `rules/`(專案的 `.lumos/lint.json` 宣告的就是這一級,新增就擋);覆核 = `rules-review/`(要人看過才算數,目前沒有);停放 = `rules-unwired/`(還沒量夠,不接任何閘)。升級門檻是樣本外判到 10 處以上、誤報一成以下;接閘級量到誤報超過一成就降回停放。每條規則都略過測試檔與產生碼的檔名(`*Tests.swift`、`*Test.swift`、`*.test.swift`、`*TestCase.swift`、`*.generated.swift`、`*.pb.swift`、`*.grpc.swift`),不看資料夾名。

| 代號 | 規則 id | 級別 | 抓什麼 | 已知漏與誤報 | 出處 |
|---|---|---|---|---|---|
| SGS-1 | `sw-empty-catch` | 接閘 | 接住一切(沒寫型別也沒寫條件,只綁名字或底線的也算)、區塊全空的 catch,而且 do 裡有會傳到它的 `try` 或 `for try await` | 漏:內層 do 沒接完的錯誤漏到外層空 catch;名字叫 sleep 的自訂函式丟的別種錯誤;註解寫在 catch 與大括號之間的(當成有說明);區塊只有一行空話註解。誤報:前面的 catch 已處理取消以外的全部錯誤、最後留空 catch 接取消(寫一行註解就放過) | Checkstyle https://checkstyle.org/checks/blocks/emptycatchblock.html ;Dart https://dart.dev/tools/linter-rules/empty_catches ;樣本外 49 處,1 處誤報 |
| SGS-2 | `sw-observedobject-owned` | 接閘 | `@ObservedObject` 屬性的初值直接呼叫一個裸的大寫開頭名字 | 漏:`VM<Int>()`、`Outer.VM()`、`VM.init()`、`.init()`、有參數又帶尾隨閉包、在 init 裡用 `ObservedObject(wrappedValue:)` 建的。誤報:大寫開頭的函式回傳共用物件(沒遇過) | https://developer.apple.com/documentation/swiftui/observedobject ;規則寫定後量到 10 處,全對 |
| SGS-3 | `sw-sleep-swallows-cancel` | 停放 | `while true` 裡用 `try?` 接 `Task.sleep`,迴圈裡沒看取消 | 漏:其他時鐘的 sleep、`repeat` 迴圈。樣本不到 10 處 | https://developer.apple.com/documentation/swift/task/sleep(for:tolerance:clock:) |
| SGS-4 | `sw-timer-strong-self` | 停放 | `repeats: true` 的 `Timer` 閉包用到 `self` 又沒有抓取清單 | 漏:閉包裡省略 `self.` 的呼叫。誤報:外層物件本來就跟 App 同壽命。樣本不到 10 處 | https://developer.apple.com/documentation/foundation/timer |
| SGS-5 | `sw-suppress-no-reason` | 接閘 | `//` 註解裡的 `swiftlint:disable`(含 `:next`、`:this`、`:previous`)後面沒有用「空格減號空格」接理由;`@diagnose(…, as: ignored)` 沒有 `reason:` 或是空的 | 漏:設定檔或編譯參數裡整個專案關掉的;關閉指令與規則名之間是空格後面再接 tab;理由是空話。誤報:規則名打錯、其實沒關到任何告警的也報;`reason` 整段都用 `\u{…}` 字元編號寫的也報。`/* */` 與 `///` 裡的不報,因為 SwiftLint 不認 | https://realm.github.io/SwiftLint/superfluous_disable_command.html ;https://github.com/swiftlang/swift-evolution/blob/main/proposals/0522-source-warning-control.md ;20 個開源 App 的舊碼報 978 處,寫了理由的 1 處 |
