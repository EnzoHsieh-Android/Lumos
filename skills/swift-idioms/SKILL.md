---
name: swift-idioms
description: 寫或審 Swift（Swift Concurrency／SwiftUI／iOS）代碼前必讀——通用不變量層的慣例規則：並行等待、Task 生命週期、actor 隔離、主執行緒紀律、SwiftUI 狀態與 body 純淨、記憶體與可選處理。每條附壞例→好例與機檢對照（SwiftLint／編譯器嚴格併發）。框架選擇（SwiftUI vs UIKit、TCA vs MVVM、Alamofire vs URLSession）不在此裁——查該專案圖譜。
---

# Swift 慣例（通用不變量層）

**這份文件治的病**：AI 寫出「正確但笨」的 Swift——串聯了本該 `async let` 並行的等待、Task 開了沒人取消、跨 `await` 假設 actor 狀態沒變、把大 JSON 解碼放在 `@MainActor`、SwiftUI `body` 裡建物件。這些不炸在單元測試上，炸在卡頓（hang）、洩漏、上架後的 MetricKit 報表、以及 Swift 6 嚴格併發一開就滿屏紅。

**分層原則**：只寫不隨框架選擇改變的原則。SwiftUI 還是 UIKit、TCA 還是 MVVM、哪家網路層——查該專案的知識圖譜與 CLAUDE.md（`lumos search <關鍵字>` 起手）。規則以「可注入」「可替換」等能力措辭，不點名框架。

**機檢欄說明**：`SwiftLint:規則名`＝有現成規則（⚠ 註明 opt-in 的預設沒開，`.swiftlint.yml` 要列進 `opt_in_rules`）；`編譯器`＝Swift 6 語言模式或 `-strict-concurrency=complete` 會擋；`Instruments`＝量得到但不擋；`不可機檢`＝只有本文件與審查鏡頭能守——這類排最前面。

> **誠實邊界（2026-09-08）**：本文件是網搜＋官方文件整理，**尚未在任何真 iOS 專案上實跑**；第一個接入的專案要把踩到的坑回填進來（同 kotlin-idioms 走過的路）。

---

## 一、並行與 Swift Concurrency（本文件存在的理由）

> **審查時機管道**：本文標「⚠ 不可機檢」的效能／適用性條目，其載重問已由 lumos 效能檢核機制在三時機自動推送（動手前 impact hook 注入／push 前 pitfalls advisory／終審 code-loop 鏡頭；內容源＝lumos-toolchain 圖譜 Systems/效能檢核目錄 iOS 段，雙向同步義務）——可機檢條目歸 SwiftLint／編譯器，勿靠人記。

### R1. 互不依賴的等待必須並行 ⚠ 不可機檢，頭號條款
```swift
// ✗ 笨（延遲相加）：orders 根本不需要 profile 的結果
let profile = try await api.profile()
let orders  = try await api.orders()

// ✓ async let：兩個一起飛，用到時才等
async let profile = api.profile()
async let orders  = api.orders()
let (p, o) = try await (profile, orders)

// ✓ 多筆同型：TaskGroup（要限流就自己數 addTask，或分批）
try await withThrowingTaskGroup(of: Item.self) { group in
    for id in ids { group.addTask { try await api.item(id) } }
    for try await item in group { collect(item) }
}
```
- 判斷順序：先確認無資料依賴，再確認無共享資源（同一個非 actor 物件被兩邊寫＝先隔離再並行），才並行。
- 依據：[Swift Concurrency — Calling Asynchronous Functions in Parallel](https://docs.swift.org/swift-book/documentation/the-swift-programming-language/concurrency/)

### R2. Task 生命週期跟著擁有者走 ⚠ 不可機檢
```swift
// ✗ 畫面走了 Task 還在跑，回來寫已經不存在的 state
.onAppear { Task { await vm.load() } }

// ✓ .task 修飾子：畫面消失自動取消；ID 變了重跑
.task(id: vm.query) { await vm.load() }

// ✓ 手持 Task 的類別：deinit 或 stop() 一定 cancel
private var loader: Task<Void, Never>?
func start() { loader = Task { await run() } }
func stop()  { loader?.cancel(); loader = nil }
```
- 機檢：`自訂`（掃 `Task {` 出現在 `onAppear` 內、或類別有 `Task<` 屬性卻沒有 `.cancel()`）。
- 依據：[SwiftUI .task(id:priority:_:)](https://developer.apple.com/documentation/swiftui/view/task(id:priority:_:))

### R3. 取消是合作制：長工作要檢查、不吞 CancellationError
- 長迴圈／分段工作每輪 `try Task.checkCancellation()` 或看 `Task.isCancelled`；被取消時**不要**把 `CancellationError` 當一般錯誤記 log 或轉成使用者可見錯誤。
- 機檢：`自訂`（catch 區塊沒排除 `is CancellationError` 卻做了 UI 錯誤呈現）。

### R4. actor 隔離不准繞：`nonisolated(unsafe)`／`@unchecked Sendable` 每處要書面理由
- Swift 6 語言模式（或 `-strict-concurrency=complete`）把資料競爭變成編譯錯；繞過它的兩個逃生口只准在「包舊 C 函式庫／已被鎖保護」時用，且旁邊一行註解寫為什麼安全。
- 機檢：`編譯器`（開嚴格併發）＋ `自訂`（grep 逃生口無註解）。
- 依據：[Migrating to Swift 6](https://www.swift.org/migration/documentation/migrationguide/)

### R5. actor 重入：跨 `await` 之後別假設狀態沒變 ⚠ 不可機檢
```swift
actor Cache {
    var entries: [Key: Value] = [:]
    func value(for key: Key) async throws -> Value {
        if let v = entries[key] { return v }
        let v = try await fetch(key)      // ← 這裡別人可能已經寫進同一個 key
        entries[key] = v                  // ✗ 可能蓋掉更新的值 / 重複 fetch
        return v
    }
}
```
- 修法：await 回來後**重新讀**再決定要不要寫；或用 in-flight Task 字典去重（同 key 只 fetch 一次）。
- 依據：[SE-0306 Actors — Reentrancy](https://github.com/apple/swift-evolution/blob/main/proposals/0306-actors.md#actor-reentrancy)

### R6. `@MainActor` 只做 UI；解碼／IO／大計算離開主執行緒 ⚠ 不可機檢
- `@MainActor` 類別（ViewModel 常見）裡的 `await` 之後的重活還是在主執行緒；重活標 `@concurrent`（Swift 6.2 起；專案開了 NonisolatedNonsendingByDefault／Approachable Concurrency 時，單純 `nonisolated async` 會留在呼叫者的 actor，不會離開主執行緒），或丟給非主 actor 再回來。
- 機檢：`Instruments`（Hangs、Time Profiler）；review 先問。
- 依據：[WWDC — Analyze hangs with Instruments](https://developer.apple.com/videos/play/wwdc2023/10248/)

---

## 二、記憶體與生命週期

### R7. 逃逸 closure／Timer／NotificationCenter／Combine sink 抓 `self` 要 `[weak self]`
```swift
// ✗ 循環引用：timer 抓 self，self 抓 timer
timer = Timer.scheduledTimer(withTimeInterval: 1, repeats: true) { _ in self.tick() }

// ✓
timer = Timer.scheduledTimer(withTimeInterval: 1, repeats: true) { [weak self] _ in self?.tick() }
```
- 例外：**非逃逸**閉包（map/filter/forEach）與 `Task { }` 內短命工作不需要——但 R2 的手持 Task 仍要 cancel。
- 機檢：`SwiftLint:unowned_variable_capture`（opt-in，抓 unowned）、`Instruments`（Leaks／Memory Graph）；`[weak self]` 漏寫本身無現成規則＝`自訂`。

### R8. 值語意優先：`struct` ＋ `let`；`class` 只在需要身份或共享可變狀態時
- 資料模型、UI state、API 回應一律 struct（Sendable 免費得到，跨 actor 不用想）。需要引用語意的（快取、連線、協調器）才用 class，並明確標 `final` 與隔離。
- 機檢：`自訂`（SwiftLint 有沒有對應的現成規則未核對；接入時用 `swiftlint rules` 查過再填名字）。

---

## 三、SwiftUI 狀態與 body

### R9. `body` 純淨：不做 IO、不建昂貴物件、不做 side effect ⚠ 不可機檢
```swift
// ✗ 每次重算 body 都新建 formatter / 解碼 / 排序
var body: some View {
    let f = DateFormatter(); f.dateStyle = .medium
    List(items.sorted { $0.date < $1.date }) { Text(f.string(from: $0.date)) }
}

// ✓ 昂貴物件 static / 注入；排序在 model 層做一次
private static let f: DateFormatter = { let f = DateFormatter(); f.dateStyle = .medium; return f }()
var body: some View { List(vm.sortedItems) { Text(Self.f.string(from: $0.date)) } }
```
- 機檢：`Instruments`（SwiftUI instrument：body 更新次數與時長）。
- 依據：[WWDC25 — Optimize SwiftUI performance with Instruments](https://developer.apple.com/videos/play/wwdc2025/)

### R10. 觀察範圍最小化：葉節點只拿它要的值，別把整個 store 傳到底 ⚠ 不可機檢
- `@Observable` 追蹤到屬性級，但你把整個大物件傳進子 view 又在 body 讀了它的多個屬性，任一屬性變就整棵重算。子 view 收「值」或收小型子物件。
- `@State` 只給 view 私有的狀態；跨 view 的狀態放 model 由外注入（`@Environment`／參數），避免 source-of-truth 分裂。
- 依據：[Managing model data in your app](https://developer.apple.com/documentation/swiftui/managing-model-data-in-your-app)

### R11. `List`／`ForEach` 的 `id` 必須穩定
- 用 `Identifiable` 的持久 id；**不要**用 `\.self` 配可變 struct、更不要用索引——會讓 diff 失效、動畫亂跳、cell 狀態錯位。
- 機檢：`自訂`（掃 `ForEach(... , id: \.self)` 與 `indices`）。

---

## 四、錯誤、可選、邊界

### R12. 非測試碼禁止 `!` 強制解包、`try!`、`as!`
- 這三個是「我保證不會 nil／不會 throw」的宣示，只寫在真的能保證的地方；其他用 `guard let`／`if let`／`try?`＋明確錯誤路徑。
- 機檢：`SwiftLint:force_unwrapping`（**opt-in**）、`SwiftLint:force_try`、`SwiftLint:force_cast`（後兩者預設開）、`SwiftLint:implicitly_unwrapped_optional`（opt-in）。

### R13. 錯誤要有型別邊界，`catch { }` 不准吞
- 對外 API 的錯誤在邊界轉成領域錯誤（enum），內部不要一路 `Error` 到 UI；空的 `catch {}` 與只 `print` 的 catch 等於吞。
- 機檢：空的 catch 由規則包擋（見〈回合結束檢查〉）；只 `print` 的 catch 沒有規則抓，靠審查；Swift 6 typed throws（`throws(MyError)`）可讓編譯器幫忙。

### R14. 不可逆的外部動作（付款、送出、刪除雲端資料）要防重送
- 按鈕點兩下、`.task(id:)` 重跑、重試機制，三者都會讓同一個動作跑兩次。冪等 key／in-flight 旗標／按下即 disable，擇一並寫進節點的 `[guard:]`。
- 機檢：`不可機檢`；這一條對應圖譜 ★IRREVERSIBLE★ 合約的 rollback／guard 要求。

---

### R15. 型別抹除與 layout 反覆：少用 `AnyView`、`GeometryReader`、大樹隱式動畫 ⚠ 不可機檢
- 條件分支回傳不同型別、或包成 `AnyView`，讓 SwiftUI 的 diff 失效整段重建；`GeometryReader`／深層堆疊／preference 鏈會讓 layout 多跑幾遍；`.animation(...)` 掛在大樹上等於每個子節點都動畫。貴的子樹用 `equatable()` 或把輸入包成值型別擋重算。
- 機檢：`Instruments`（SwiftUI instrument 看更新次數）；`自訂`（掃 `AnyView(`）。
- 依據：[WWDC25 — Optimize SwiftUI performance with Instruments](https://developer.apple.com/videos/play/wwdc2025/306/)

### R16. 耗電：背景工作走系統 API、網路請求合併 ⚠ 不可機檢
- 背景持續定位／輪詢／計時器是電池殺手：定位精度按需（`desiredAccuracy`、significant-change）、背景工作用系統背景任務框架而不是自己開 timer；網路請求合併批次、快取、重用連線——能量大宗是無線電喚醒，零散小請求最貴。
- 機檢：`不可機檢`；prod 端 MetricKit 的背景耗電報表歸 ops，code review 只能先問。
- 依據：[Apple — Energy Efficiency Guide for iOS Apps](https://developer.apple.com/library/archive/documentation/Performance/Conceptual/EnergyGuide-iOS/)

---

## 接線表（裝了不等於開了）

| 規則 | SwiftLint 規則 | 預設 | 動作 |
|---|---|---|---|
| R12 強制解包 | `force_unwrapping` | **opt-in** | `.swiftlint.yml` 的 `opt_in_rules` 加進去，等級升 error |
| R12 `try!`／`as!` | `force_try`／`force_cast` | 開（warning） | 升 error |
| R12 隱式解包 | `implicitly_unwrapped_optional` | opt-in | 加進 opt_in_rules（IBOutlet 例外用 `excluded`） |
| R7 unowned | `unowned_variable_capture` | opt-in | 加進 opt_in_rules |
| R4 隔離逃生口 | 編譯器 `-strict-concurrency=complete`／Swift 6 語言模式 | 依專案 | 新專案直接開；舊專案先 `minimal`→`targeted`→`complete` 分階段 |
| R13 空 catch、`@ObservedObject` 自己建物件 | ast-grep 規則包（不是 SwiftLint） | — | 在 `.lumos/lint.json` 宣告；怎麼接看下面〈回合結束檢查〉 |
| 全部 | 告警進推送前的新增告警閘 | — | 在 `.lumos/lint-project.json` 宣告 SwiftLint；怎麼接看下面〈檢查閘接法〉 |

**依據總表**：[The Swift Programming Language — Concurrency](https://docs.swift.org/swift-book/documentation/the-swift-programming-language/concurrency/)、[SE-0306 Actors](https://github.com/apple/swift-evolution/blob/main/proposals/0306-actors.md)、[Migrating to Swift 6](https://www.swift.org/migration/documentation/migrationguide/)、[SwiftLint rule directory](https://realm.github.io/SwiftLint/rule-directory.html)、[Apple — Managing model data](https://developer.apple.com/documentation/swiftui/managing-model-data-in-your-app)。

---

## 回合結束檢查

AI 每回合收工時，工具只對這一回合改過、還沒提交的檔跑一包 ast-grep 規則（在自造的小專案約 2 秒），新增的壞寫法當場擋下；推送前也會跑同一包。宣告寫在 `.lumos/lint.json`。SwiftLint 那一道寫在另一支 `.lumos/lint-project.json`、只在推送前跑，見下面〈檢查閘接法〉；兩支並存、互不取代。

**怎麼接**：在專案根跑 `lumos doctor`，講檢查工具宣告的那一段會印「Swift 規則包沒接」、一份可貼範本與三步接法。命令只存在工具裡那一份，這裡不另貼。

**會擋的兩條**

- `sw-empty-catch`（型錄代號 SGS-1）：接住一切、區塊全空的 catch，而且 do 裡真的有錯誤會傳到它。`catch {}`、`catch _ {}`、`catch let error {}` 都算。
  - 改法：記錄下來，或往外丟。
  - 確定剩下的只有「被取消」、安靜離開就對的，在區塊裡寫一行註解說明，就不擋。不要改成只接 `CancellationError` 的 catch：在不會往外丟錯誤的函式裡編不過，編譯器推不出其他錯誤已經處理完。
  - do 裡只有 `Task.sleep` 這類只會丟取消的呼叫時，本來就不擋。
- `sw-observedobject-owned`（型錄代號 SGS-2）：`@ObservedObject` 屬性直接建一個新物件。上層每次重畫都會換成新的一個、狀態歸零。改用 `@StateObject`，或改成由上層傳進來。

**先停放、不擋的兩條**（樣本還不夠）：`sw-sleep-swallows-cancel`（型錄代號 SGS-3）、`sw-timer-strong-self`（型錄代號 SGS-4）。每一條抓什麼、已知漏掉與冤枉什麼，列在同資料夾 `checks-catalog.md` 的〈告警型錄〉。

**接的時候要知道的事**

- **先更新工具鏈再加宣告**：工具鏈還沒有這一包時，那條命令跑不起來，閘記成沒檢查到、自動放行。
- **宣告檔要先提交**：還沒提交或有改動的那一回合，收工前那道不跑。
- **`.build/`、`DerivedData/` 要寫進 `.gitignore`**：沒忽略的話，裡面第三方套件的壞寫法會被當成這一回合新增的而擋下。規則本身不看資料夾名，只略過測試檔與產生碼的檔名。
- **`Pods/` 有提交進版控的專案**：更新套件那一回合，第三方程式裡的空 catch 會被擋。照擋下訊息印的 `lumos lint-waive …` 逐條放行，不要去改第三方的程式。
- **這一回合改超過 50 支檔就整回合不檢查**，留給推送前。
- **檔名以 `Test.swift`、`Tests.swift` 結尾的一律略過**：`SpeedTest.swift` 這種剛好同名的正式碼也會跟著略過。
- **放在名字恰好是 `Tests` 或 `Test` 的資料夾底下也略過**（Swift 套件的標準位置，不分大小寫）：這是閘的規矩，不是規則的。`MyAppTests/Helpers.swift` 這種資料夾名只是以 Tests 結尾的，不算，會被檢查。
- **行號可能指到舊的那一處**：同一支檔裡有兩處寫得一模一樣的空 catch 時，條數是對的，行號不一定是這次新加的那一處。
- **確定是誤報**：照擋下訊息印的放行指令補理由，會留紀錄。

---

## 檢查閘接法

把 SwiftLint 接上之後，推送前的新增告警閘會把「改動前」與「現在」兩版整棵取出來各跑一次，多出來的告警就擋。沒接的時候閘看不到 SwiftLint 的告警（規則包那幾條另外接，見上面〈回合結束檢查〉）。

**先更新專案內附的工具**：專案裡有自己的 `scripts/lumos` 時，推送前跑的是那一份。舊版對不上 SwiftLint 在 macOS 寫的檔案位置，會把告警整批丟掉、每次都說乾淨，而且沒有任何提醒。先在專案根跑：

```
lumos update
```

**怎麼接（三步）**

1. 裝 SwiftLint：macOS 用 `brew install swiftlint`。Linux 的 CI 機器通常沒有它，那裡手動跑會回報「沒檢查到」，推送前則是放行並記一筆（見下面〈已知的洞〉）。
2. 拿範本：在專案根跑下面這個指令，講檢查工具宣告的那一段，在「SwiftLint 沒接」底下會印一份可以照貼的宣告，存成 `.lumos/lint-project.json`（不是 `.lumos/lint.json`；已經有這支檔就把 `swift` 那一鍵併進去）。命令只存在工具裡那一份，這裡不另貼，免得兩邊不一致。同一段在「Swift 規則包沒接」底下可能還有另一份，那份存進 `.lumos/lint.json`，兩份不要存反。`.lumos/lint-project.json` 的 `swift` 清單裡已經有〈編譯器告警〉那支轉接指令以外的命令（或是空清單）、`.lumos/lint.json` 的 `swift` 底下已經有規則包以外的命令、或其中一支不是合法 JSON 時，健檢不印 SwiftLint 這份範本。

   ```
   lumos doctor
   ```

3. 驗：先把 `.swiftlint.yml` 提交好（宣告檔讀的是工作目錄那一份，還沒提交也算數）。挑一支已經提交過、不在測試資料夾的 `.swift` 檔，加一個在專案根直接跑 `swiftlint` 會報的寫法（沒有停用它的話，`try!` 就是），**不要提交**，在專案根跑下面這條，應該看到「擋下」與那支檔名。專案裡有自己的 `scripts/lumos` 時，把開頭的 `lumos` 換成 `python3.14 scripts/lumos`，驗到的才是推送前會跑的那一份。

   ```
   lumos lint-new --diff "HEAD..$(git stash create)"
   ```

   - **判準是跟直接跑一致**：剛加的寫法，直接跑 `swiftlint` 會報的閘就要擋，不報的閘就不該擋。設定檔用 `parent_config` 或 `child_config` 引用別份設定時，要另外加一個只有那一份設定管得到的寫法來比。對不上就是閘讀不到那一份，見下面〈SwiftLint 設定檔要注意〉：

     | 引用的那一份做了什麼 | 加什麼寫法 | 直接跑 | 閘 |
     |---|---|---|---|
     | 打開某條規則 | 那條規則會抓的 | 會報 | 要擋 |
     | 停用某條規則 | 那條規則原本會抓的 | 不報 | 不該擋 |

   - 看完把加的那幾行刪掉就好。`git stash create` 只把目前的改動做成一個不掛在任何分支上的提交、印出編號，不動工作目錄、不動提交歷史，也不會觸發提交掛鉤。
   - 跑出來說「這次沒有檢查」就是沒驗到，看冒號後面的理由。常見的是：改的是還沒加進 git 的新檔（它不收新檔）、宣告檔的位置或檔名不對、宣告檔裡沒有 `swift` 這一鍵。
   - `lumos lint-check` 只驗宣告的格式，整專案宣告不會被它真的跑一次。

**範本為什麼長這樣**

- 寫在整專案宣告、不給檔案清單：`.lumos/lint.json` 的命令拿到的是暫存資料夾裡的檔名，設定檔的排除與只納入用相對專案根的路徑寫，會對不上。整棵取出來跑，排除與只納入的寫法就跟平常在專案根直接跑一致。前提是設定檔用到的東西都提交在這個 repo 裡（見下面〈SwiftLint 設定檔要注意〉）。
- 帶「降成警告」的參數：SwiftLint 的錯誤級不是編譯錯誤，但閘會把沒改到的檔上新出現的錯誤級當成連帶的編譯錯誤擋下。不降級的話，調嚴一條規則，整個專案的舊違規會一起擋。降級之後一樣擋：改到的檔新增的告警不分等級都擋。
- 關掉快取：每次取出的樹路徑都不同，快取用不到，只會越積越多。

**SwiftLint 設定檔要注意**

- 檔名要叫 `.swiftlint.yml`、放專案根，而且要提交進 git：閘用的是各版自己提交的那一份，沒提交的設定檔不生效。寫成 `.yaml` 的 SwiftLint 不讀，會用預設規則跑。
- `parent_config`、`child_config` 指到的本機檔，要是這個 repo 自己提交的一般檔案。閘跑的是取出來的那棵樹，樹裡找不到那一份時，SwiftLint 只印一行就略過它、照樣算成功，閘就用少了那些規則的設定跑：該抓的放過、該關的反而擋，而且閘不會提醒。實測會這樣的有：用相對路徑指到 repo 外面、被 git 忽略、用相對路徑指到 repo 外的捷徑檔、放在 git 子模組裡。寫 repo 外的絕對路徑時，在你這台驗得過，換一台沒有那份檔的機器就一樣讀不到。
- `parent_config`、`child_config` 寫網址的，驗接法那次過了也不保證以後都讀得到。SwiftLint 會把抓過的設定快取在專案裡並寫進 `.gitignore`，所以平常直接跑斷線也照樣報；閘取出來的樹沒有那份快取，每次都要重新抓，抓不到就改用少了那一份的設定跑、照樣算成功，閘會說乾淨而且不提醒（0.65.1 實測）。要讓閘可靠，就把那份設定下載下來提交進 repo，改成引用本機檔。
- 專案裡可能有某一版一支要檢查的 `.swift` 都沒有（例如剛要加進 iOS 那一半）時，先在設定檔寫 `allow_zero_lintable_files: true` 並推上去。沒寫的話 SwiftLint 會報錯、不產出報告，那次推送記成「沒檢查到」。

**跟 Xcode 建置階段裡跑的 SwiftLint 是兩回事**：那邊每次建置整棵掃、把告警顯示在編輯器裡給開發者看；這邊只擋改到的檔新增的告警。兩邊可以同時存在，共用同一份設定檔。

**已知的洞（照實講）**

- 用 `// swiftlint:disable` 就地關掉的告警不會出現在報告裡，閘看不到。
- 沒裝 SwiftLint、或找不到 Xcode 工具鏈（SwiftLint 會直接崩潰、不產出報告）時，手動跑檢查會回報「沒檢查到」；推送前那一道遇到「沒檢查到」是放行並留一筆紀錄、印一行提醒，不擋。
- 同一個提交調嚴規則又改到某支檔時，那支檔的舊違規會算成新增；沒改到的檔不會。
- 代碼審的風險掃描與回合結束的即時檢查不跑這條，只有推送前（與手動的 `lumos lint-new`）會跑。
- 閘認得的測試位置預設不擋，對 Swift 來說主要是 `Tests/`、`test/` 這種資料夾（Swift 套件的標準版面）。Xcode 專案慣用的 `MyAppTests/FooTests.swift` 不在內，當正式碼照擋。要連 `Tests/` 一起擋，把這一段併進 `.lumos/config.json`：

  ```json
  {"lint_new": {"include_test_paths": ["swift"]}}
  ```

- 需要編譯資訊的那一類 SwiftLint 規則（analyzer rules）不在範本裡；Swift 語法錯誤 SwiftLint 不報，那是編譯器的事。
- 新增一條警告級的告警也會擋，閘不分等級。

### 編譯器告警（要裝 Xcode）

SwiftLint 與規則包只看文字與語法。用到棄用介面、變數沒用到、並行隔離這幾類只有編譯器知道，要另外接一條命令：它把方案乾淨地建一次，從 Xcode 的結果檔取出告警交給閘。

**怎麼接**

1. 在專案根乾淨建一次、量秒數（`xcodebuild -list` 看方案名；資料夾 `/tmp/xcb-try` 看完可以刪）：

   ```
   time lumos xcodebuild-sarif --scheme App --out-dir /tmp/xcb-try
   ```

   輸出要看到 `** BUILD SUCCEEDED **`，秒數才算數：方案名打錯、建置失敗時這支指令多半照樣正常結束（錯誤寫在報告裡），量到的是很快失敗的那一次。只有 macOS 的專案加 `--destination "generic/platform=macOS"`（預設是通用 iOS 模擬器），第 3 步的命令也要一起加。

   **乾淨建一次超過十分鐘的專案不要接**：推送前要建兩次，而且線上檢查讀同一支宣告檔，沒辦法只在那邊跑。

2. 把時限調到那個秒數的三倍以上（預設 300 秒，兩版各建一次很容易不夠），併進 `.lumos/config.json`，例如量到 200 秒：

   ```json
   {"lint_new": {"budget_sec": 600}}
   ```

3. 把命令加進 `.lumos/lint-project.json` 的 `swift` 清單。專案檔不只一個時加 `--project` 或 `--workspace`；要加別的 xcodebuild 參數，寫在最後的 `--` 後面。SwiftLint 那條照舊用健檢印的範本，放在這條前面：

   ```json
   {"swift": ["{LUMOS} xcodebuild-sarif --scheme App --out-dir {LINT_SARIF_DIR}"]}
   ```

4. 驗：在一支這個方案會編到的檔的函式裡加一行沒用到的變數（`let unused = 1`），不要提交，跑下面這條，應該擋下 `NoUsage`；驗完把那一行拿掉：

   ```
   lumos lint-new --diff "HEAD..$(git stash create)"
   ```

**時間不夠有兩種下場**

- 只接這一條時，開跑後逾時只提醒、不擋。
- 剩下的時間不足一條命令的保底（30 秒）而沒開跑，推送會被擋。跟 SwiftLint 並列時，改動前那一版的建置一逾時，時間就用光了，輪到現在那一版的 SwiftLint 沒時間開跑，推送就會被擋。把 `lint_new.budget_sec` 調大。

**閘會說沒檢查到的情形**

- 建置失敗。閘建的是取出來的提交，不是你的工作目錄：沒進版控的設定檔（`.xcconfig`、`GoogleService-Info.plist`）、由工具產生而沒提交的 `.xcodeproj`，在你這邊建得過、在閘裡每次都建不起來。巨集與建置外掛沒在這台機器信任過也會失敗，去 Xcode 裡開專案信任一次。
- 逾時。
- 改到的檔沒被編到：測試目標的檔、`Package.swift`、別的方案才有的檔。

**閘說乾淨、但其實看不到的情形**

- 專案設定把告警關掉（例如 `SWIFT_SUPPRESS_WARNINGS`）。
- 告警落在這次沒改到的檔：把一個函式標成棄用，呼叫它的檔沒改，那裡的新告警不擋。
- C 與 Objective-C 檔的告警：這條命令只管 `.swift`。
- 巨集展開出來的程式裡的告警，有些對不回原始檔。單獨跑這支指令時會印有幾條；`#Preview` 裡的對得回去、照擋。
- 同一支檔裡，在開頭那一行寫法相同的 `#Preview` 之間消掉一條、又新增一條同類的告警：都算在 `#Preview` 那一行，數量沒變就看不出來。
- 同一支檔裡別的平台或別的條件編譯才會編到的那一半。
