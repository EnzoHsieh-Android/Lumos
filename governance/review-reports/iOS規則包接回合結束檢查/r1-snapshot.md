---
type: project
status: doing
created: 2026-12-22
updated: 2026-12-22
tags:
  - type/project
  - status/doing
  - scope/guards-gates
lands_in:
  - Systems/swift規則包
  - Systems/lint-declaration-health
  - Systems/lumos-cli-lifecycle
related:
  - "[[Projects/iOS平移總路線_計劃]]"
  - "[[Projects/iOS新增告警接SwiftLint_計劃]]"
  - "[[Projects/CSharp規則包地基與回合結束檢查_計劃]]"
  - "[[Systems/回合結束寫法檢查]]"
  - "[[Systems/kotlin規則包]]"
---
# iOS規則包接回合結束檢查_計劃

## 白話

[[Projects/iOS平移總路線_計劃]] 第 1 層的第二塊。AI 每回合要收工時,有一道檢查會看「這一回合改過、還沒提交」的檔,有新增的壞寫法就當場擋下叫它先修。Kotlin 與 C# 都接了,Swift 還沒有自己的規則可以跑。這一塊補一包 Swift 規則:兩條會擋、兩條先停放;加上健檢提醒「規則包沒接」與可貼範本。檢查怎麼判、怎麼擋的程式不改。

文中的幾個詞:「逐檔宣告」是 `.lumos/lint.json`,命令只收到改動的那幾支檔,回合結束與推送前都會跑;「整專案宣告」是 `.lumos/lint-project.json`,推送前把兩版整棵取出來跑,SwiftLint 接在這裡。「工作樹模式」是新增告警閘看還沒提交的改動的那種跑法,回合結束檢查用的就是它。規則分三級:「接閘」會擋、「覆核」要人看過才算數、「停放」不接任何閘,只留規則與樣本等資料夠了再升。

第 1 層另外兩塊(編譯器告警轉成報告、就地關告警的提醒)各開計劃,不在這篇。

## 需求原話

- 2026-12-18:「你可以跟Android多模組那邊協同，讓他完成通知你，你可以先沿著基本架構補足IOS的部分，等他多模組完成，你在借鑑」
- 2026-12-18(編排者提議拿開源的真實 iOS App 當實驗場地,使用者答):「可以」
- 2026-12-22(編排者列出「第 1 層剩下的三塊:對話結束前自動檢查 Swift 寫法、把編譯器警告轉成檢查報告、有人就地關掉警告時提醒」並建議先做這三塊,使用者答):「照建議，再做多模組」

## 為什麼

- 推送前那道(SwiftLint)要等到推送才看得到;回合結束那道只看這回合改的檔,2026-12-22 在自造小專案實測約 2 秒,AI 還在同一個脈絡裡就能修。
- SwiftLint 0.65.1 內建規則沒有管空的 catch,也沒有管「畫面自己建立的物件用了 `@ObservedObject`」(2026-12-22 用 swiftlint rules 列全部規則查過)。這兩種寫法編得過、單元測試多半也抓不到。
- 規則寫錯比沒有規則糟:每回合都會冤枉人。所以只收量過的,沒量夠的停放。

PRIOR-ART: 世界上的最小解是沿用專案已有的 ast-grep 規則包與共用自檢(Kotlin、C# 已在用),只多一包規則檔。空 catch 的判準照 Checkstyle 的 EmptyCatchBlock 與 Dart 的 empty_catches:什麼都沒寫才報,寫了註解說明的不報。不採 SwiftLint 的 custom_rules:那是正則、要改使用者的設定檔,而且 SwiftLint 只跑在推送前。不自建 swift-syntax 工具:要編譯、要跟著 Swift 版本更新。

RETIRE-IF: SwiftLint 內建了同樣的規則,那一條就刪掉改由 SwiftLint 管;或接閘級某一條量到誤報超過一成,降回停放(沿用 C# 那一包的降級規則);或整包連續兩個月在有接的專案零觸發。

## 實測(2026-12-22)

場地都是開源 App 的淺層複本,放在會談暫存區。工具 ast-grep 0.51.2。分三批:

- 第一批(調規則):isowords、IceCubesApp、NetNewsWire、pocket-casts-ios,共約 3,450 支 .swift。
- 第二批(第一次對照,看完又收窄過,所以不算樣本外):wikipedia-ios、firefox-ios、Bitwarden、element-x-ios、Kickstarter、Signal-iOS、WordPress-iOS、Home Assistant,共約 21,300 支。
- 第三批(規則凍住之後才抓、只量一次、量完沒再改):DuckDuckGo、Nextcloud、Swiftfin、Mastodon、WooCommerce,共約 17,500 支。

| 候選 | 第一批 | 第二批 | 第三批(樣本外) | 判定 |
|---|---|---|---|---|
| 空 catch(判法見條款 S2) | 80 | 23 | 25 處,24 處是真的吞掉、1 處冤枉 | 接閘 |
| `@ObservedObject` 直接給一個新建的物件(規則看命中前寫好、從頭沒改過) | 25,全對 | 4,全對 | 4,全對 | 接閘 |
| `while true` 裡用 `try?` 吞掉 Task.sleep 的取消 | 3 | 4 | 沒量 | 停放,樣本不夠 |
| 重複計時器的閉包強抓 self | 1 | 5 | 沒量 | 停放,樣本不夠 |
| 逃生口(`nonisolated(unsafe)`、`@unchecked Sendable`)旁邊沒寫理由 | 98 | 64(前五個) | 沒量 | 不做:子類別照編譯器要求必須把 @unchecked Sendable 重寫一次、一段註解管好幾行、自動產生的程式,三種都會冤枉人 |
| onAppear 裡開 Task | 13 | 7(前五個) | 沒量 | 不做:分頁載入這類用 .task 反而會在捲走時被取消,行為不同 |
| ForEach 用索引當編號 | 6 | 沒量 | 沒量 | 不做:抽看的都是不會變動的清單 |
| DispatchQueue.main.sync | 21 | 沒量 | 沒量 | 不做:抽看的都在背景執行緒、是對的 |

逃生口那一列兩批都只算正式碼;其他列照規則排除測試檔名後的數字。第三批那 1 處冤枉的形狀是「前面一個 catch 已經處理了取消以外的全部錯誤,最後的空 catch 只剩取消」。

調規則時收窄過的判法:

- 空 catch 原本連「只有註解」也算,第二批的正式碼裡有 7 處只有註解,5 處寫了刻意忽略的理由、2 處是待辦;改成有註解就不報。
- 空 catch 原本不看 do 裡面在做什麼,第二批有一處整段只等一次睡眠、被取消就安靜離開,是合理寫法;改成 do 裡面除了 Task.sleep 沒有別的 try 就不報。
- 測試檔名原本漏了 `*.test.swift` 這種寫法,補上。
- 計時器那條原本不看外層閉包,外層已經弱抓的也報;改成外層有抓取清單就不報。

端到端:在自造小專案同時宣告這包(`.lumos/lint.json`)與 SwiftLint(`.lumos/lint-project.json`),改一支檔加一個空 catch 與一個 `try!`:回合結束那條路擋下空 catch 一條;推送前那條路兩條都擋、不重複。

## 範圍

1. 新增規則包目錄 `configs/ast-grep/swift/`(新增),骨架照 C# 那一包:`sgconfig.yml` 只載 `rules/`(接閘)、`sgconfig-review.yml` 載 `rules-review/`(目前空的,放一支 .gitkeep)、`sgconfig-unwired.yml` 載 `rules-unwired/`(停放);樣本每條規則一個子目錄,好例壞例分開。規則 id 以 sw- 開頭,型錄代號 SGS-。自檢用共用那支的參數模式,不另寫程式。
   - 接閘:sw-empty-catch(SGS-1)、sw-observedobject-owned(SGS-2)。
   - 停放:sw-sleep-swallows-cancel(SGS-3)、sw-timer-strong-self(SGS-4)。
   - 每條都不看測試檔與產生碼,只用檔名判(`*Tests.swift`、`*Test.swift`、`*.test.swift`、`*TestCase.swift`、`*.generated.swift`、`*.pb.swift`、`*.grpc.swift`),不用資料夾名:ast-grep 拿整條絕對路徑比,專案放在叫 Tests 的資料夾底下時整條規則會靜默失效(C# 那一包踩過)。共用自檢檢查略過清單的那個開關只認 C# 的檔名,這一包不帶它,略過清單由條款 S5 的測試守。
   - 工具鏈本體有兩處「規則包的教材樣本不當產品碼」的排除,副檔名只列到 Kotlin 與 C#,要各補 .swift:主程式裡樣本路徑的那條比對式、`.lumos/config.json` 的認家略過清單。不補的話,Swift 壞例樣本會被風險掃描當成新寫的壞碼。
2. 健檢講檢查工具宣告的那一段,Swift 專案的 `.lumos/lint.json` 沒有 swift 鍵時,印「Swift 規則包沒接」與一份可貼範本:swift 鍵底下一條 ast-grep 命令,設定檔指到這支工具所在的工具鏈(算路徑的那一段從 Kotlin 範本抽成共用函式)。只提醒、不計問題數、不替使用者寫。只看逐檔宣告有沒有 swift 鍵(整專案宣告有沒有不影響)。沒有 .swift 檔、工具鏈本體、任一支宣告檔不是合法 JSON 時不印,跟 Swift 既有那則一樣。初始化收尾不加新的一行:兩樣都沒接的新專案,既有那行已經叫人跑健檢;只接了 SwiftLint 的專案初始化不會提,靠健檢講。
   - 兩樣都沒接時健檢會印兩份範本。既有兩支測試(t_doctor_lint_templates_pass_lint_check 的 Swift 那一列、t_swift_lint_template_valid 的第①到③項)寫死「恰一份」,要跟著改成「兩份,各存進哪一支、各過哪一種格式驗證」;其他技術棧的「恰一份」不變。
3. SwiftLint 沒接的判斷要分得出兩支宣告檔:`.lumos/lint.json` 的 swift 鍵底下全是 ast-grep 命令時,不能當成 SwiftLint 接了。現在的判法是任一支有 swift 鍵就算接了,接上規則包之後 SwiftLint 的提醒會跟著消失。其餘照舊:整專案宣告有 swift 鍵、逐檔宣告有別的命令、或 swift 鍵是空清單,都不印。
4. 文件: [noclause:只改文件,沒有判斷行為;自檢與範本測試守住代號、節名與命令不重複]
   - swift-idioms 技能加〈回合結束檢查〉一節:怎麼接(指到健檢印的範本,不另貼命令)、兩條會擋的怎麼改、兩條停放的、已知抓不到的;R13 與接線表指過去;〈檢查閘接法〉裡「任一支有 swift 鍵就不印範本」那句改掉。
   - 新增 `skills/swift-idioms/checks-catalog.md`(新增),只有〈告警型錄〉一節四列。
   - 新開家筆記 Systems/swift規則包,管規則包、技能文件與型錄。
   - 總路線第 1 層那一塊標上這篇;linter 精選目錄 Swift 段指路。

## 驗收條款

- [S1] 當對 Swift 規則包跑共用自檢,系統應以 0 結束並印出 4 條規則(接閘 2、覆核 0、停放 2) [scope:1] [test:t_swift_rulepack_samples]
- [S2] 當 Swift 程式有一個沒寫型別也沒寫條件、區塊裡連註解都沒有的 catch,而且它的 do 裡面有 Task.sleep 以外的 try,系統應在接閘設定下報 sw-empty-catch;寫了型別或條件、區塊裡有程式或註解、或 do 裡只有 Task.sleep 的不報 [scope:1] [test:t_swift_rulepack_empty_catch_shape]
- [S3] 當 `@ObservedObject` 屬性的初值是直接呼叫大寫開頭的型別,系統應在接閘設定下報 sw-observedobject-owned;沒有初值、初值是共用實例、或改用 `@StateObject` 的不報 [scope:1] [test:t_swift_rulepack_observedobject_shape]
- [S4] 當拿接閘設定掃停放級規則的壞例,系統應一筆都不報,而停放設定掃同一批應報出各自那一條 [scope:1] [test:t_swift_rulepack_unwired_levels]
- [S5] 當專案放在名叫 Tests 的資料夾底下,系統應照樣報一般檔名的壞寫法,而且不報測試檔名與產生碼檔名的檔;規則包自己的 Swift 樣本不算產品碼 [scope:1] [test:t_swift_rulepack_ignores_filename_only]
- [S6] 當宣告檔照健檢印的範本寫並已提交、而且這一回合在已提交的 .swift 檔新加一個空 catch,系統應在工作樹模式擋下恰好那一條 [scope:1] [scope:2] [test:t_lint_new_worktree_swift_pack]
- [S7] 當專案有 .swift 檔、兩支宣告檔都是合法 JSON 或不存在、而且 `.lumos/lint.json` 沒有 swift 鍵,系統應在健檢印 Swift 規則包沒接與可貼範本,不計入問題數;`.lumos/lint.json` 已有 swift 鍵、沒有 .swift 檔、是工具鏈本體、或任一支宣告檔壞掉時不印 [scope:2] [test:t_swift_pack_unwired_hint]
- [S8] 當 `.lumos/lint.json` 的 swift 鍵底下只有 ast-grep 命令、而且整專案宣告沒有 swift 鍵,系統應照樣印 SwiftLint 沒接的提醒 [scope:3] [test:t_swift_lint_unwired_hint]
- [S9] 當 Kotlin 專案沒接規則包,系統應照舊印同一份 Kotlin 可貼範本 [scope:2] [keeps] [test:t_doctor_lint_kotlin_hint]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 對 `configs/ast-grep/swift` 跑共用自檢 | 結束碼 0;印「4 條規則」、接閘 2、覆核 0、停放 2 | 本篇〈範圍〉1 的分級 |
| S2 | `do { try f() } catch {}`,以及大括號中間只有空白或換行的 | 報 sw-empty-catch | swift-idioms 技能 R13(空的 catch 與只 print 的 catch 等於吞;這條規則只抓空的那一半) |
| S2 | `catch { print(error) }`、`catch is CancellationError {}`、`catch let e as MyError {}` | 不報 | 編排者推定:第一個不是空的(只 print 照 R13 也算吞,但這條規則不抓,見〈不做〉);後兩個只針對一種已知錯誤,R3 本來就要求把取消分開接 |
| S2 | `do { try await Task.sleep(for: .seconds(3)); await refresh() } catch {}` | 不報 | 編排者推定:唯一會丟的錯就是取消,安靜離開是對的;第二批實際看到這種寫法 |
| S2 | `catch { /* 清不掉沒關係 */ }` | 不報 | 編排者推定:照 Checkstyle 與 Dart 的判準;第二批有 7 處這樣寫,5 處有理由。C# 那一包相反(只有註解也報),見〈實務隱患〉 |
| S3 | `@ObservedObject var vm = VM()`、`@ObservedObject private var vm: VM = VM(x: 1)` | 報 sw-observedobject-owned | Apple 文件:ObservedObject 是給父層傳進來的;自己建立的用 StateObject |
| S3 | `@ObservedObject var vm: VM`、`@ObservedObject var vm = VM.shared`、`@StateObject var vm = VM()` | 不報 | 同上;共用實例不會每次重建 |
| S4 | 接閘設定掃停放兩條的壞例 | 0 筆 | 比照 C# 那一包:停放級不接閘 |
| S5 | `…/Tests/App/Sources/A.swift` 與同資料夾的 `ATests.swift`、`A.test.swift`、`A.generated.swift`,四支各有一個空 catch | 只報 A.swift | C# 那一包踩過的坑:資料夾名會讓整條規則靜默失效 |
| S6 | 已提交的 A.swift 有一個舊的空 catch,這回合在另一個函式又加一個 | 狀態 blocked、新增恰 1 條 sw-empty-catch,指到新加的那一行 | 閘的定義「只擋這次新增的」 |
| S7 | 有一支 .swift、沒有任何宣告檔;跑健檢 | 印規則包沒接,範本是 swift 鍵一條命令、指到 swift/sgconfig.yml、輸出格式 sarif;結束碼 0 | 比照 Kotlin 既有行為 |
| S7 | 只有整專案宣告有 swift 鍵(接了 SwiftLint) | 印規則包沒接 | 編排者推定:兩支宣告檔管的事不同 |
| S8 | lint.json 的 swift 只有這包的 ast-grep 命令 | 印 SwiftLint 沒接 | 上一塊計劃〈不做〉寫明這一塊要改成分得出來 |
| S8 | lint.json 的 swift 是一條 swiftlint 命令,或一條 ast-grep 加一條 swiftlint | 不印 SwiftLint 沒接 | 既有行為(既有測試第⑥項) |

## 不做

- 不改回合結束檢查、新增告警閘與自動執行白名單判定的程式:它們不分語言(工具鏈自己的樣本排除清單例外,見〈範圍〉1)。
- 不收〈實測〉表裡判「不做」的四種。
- 不收「在 body 裡建格式器」:一處都沒命中(只量過前兩批的前九個 App)沒有資料可判;技能 R9 照舊靠審查。
- 不抓「catch 裡只 print」:要判什麼算有處理,誤報沒量過。
- 不抓 catch 裡只有註解的:寫了理由的照業界判準放過;註解寫的是不是好理由靠審查。
- 不把 Kotlin、C#、Swift 的提醒收成一張表:三種的條件與建議文字都不同;要加第四種時再收。
- 不處理多模組:規則逐檔看,跟檔案屬於哪個模組無關。
- 不在 CI 加機器:共用自檢要的 ast-grep CI 已經有裝。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 規則包骨架、三級分法與共用自檢 | 沿用既有做法 | [[Projects/CSharp規則包地基與回合結束檢查_計劃]] ; [[Systems/kotlin規則包]] |
| 空 catch 的判準:有註解就不報 | Checkstyle 與 Dart 官方規則都把有說明註解的當成刻意 | https://checkstyle.org/checks/blocks/emptycatchblock.html ; https://dart.dev/tools/linter-rules/empty_catches ; 實測 2026-12-22:見〈實測〉 |
| ObservedObject 自己建物件要報 | Apple 文件說它給父層傳進來的物件用;每次重建畫面會換一個新物件 | https://developer.apple.com/documentation/swiftui/observedobject ; https://www.donnywals.com/stateobject-vs-observedobject-understanding-the-difference/ |
| 睡眠吞掉取消(停放) | Task.sleep 在取消時丟 CancellationError,try? 會丟掉這個訊號;無限迴圈於是空轉是編排者的推論 | https://developer.apple.com/documentation/swift/task/sleep(for:tolerance:clock:) |
| 升降級門檻(判到 10 處以上、誤報一成以下) | 沿用 C# 那一包的規則 | [[Systems/csharp規則包]] |
| 健檢印可貼範本 | 沿用 Kotlin 既有做法 | [[Systems/lint-declaration-health]] |
| 兩支宣告檔並存 | 逐檔宣告管單檔就量得出的寫法,整專案宣告管整棵樹才跑得對的工具 | 實測 2026-12-22:〈實測〉的端到端那一段 |

## 實務隱患

- 已排除:金流:只加規則檔、提醒文字與文件
- 已排除:對外送出:不寄送、不呼叫外部服務
- 已排除:不可逆:不寫任何使用者檔案;還原提交就回到原行為
- 守衛面:不改任何一道閘的程式;多了兩條會擋人的規則,只對照範本接上的專案生效,擋錯時有放行指令。
- sw-empty-catch 會冤枉「前面的 catch 已經處理完取消以外全部錯誤、最後留一個空 catch 接取消」的寫法;改寫成 `catch is CancellationError {}` 就不報,訊息與技能文件要講。
- 空 catch 有註解就放過,AI 可以補一行空話過關;C# 那一包的裁定相反(補一行註解不算改)。兩邊不同是看了 Swift 樣本才定的;補空話要靠審查看。
- sw-observedobject-owned 不看外層是不是畫面,也不看型別是不是真的會重建;大寫開頭的函式會被當成型別。九個 App 沒遇到。
- ast-grep 的 Swift 文法有未修的解析錯誤:解析壞掉的那一段抓不到、不會誤報。
- `MyAppTests/Helpers.swift` 這種不以 Tests 結尾的測試輔助檔會被檢查:閘認得的測試位置不含這種資料夾,偏嚴、不漏。
- 工具鏈還沒更新到有這一包時就先貼範本,那條命令會跑不起來,閘記成沒檢查到、自動放行。

REVISIT:2027-03-22 重量兩條停放規則:在當時接了規則包的專案與開源 App 各掃一次,判到 10 處以上且誤報一成以下就升接閘,仍不到 10 處就刪掉那一條。

## 回退

出事故時用 git revert 還原這一個功能提交,規則包、提醒與文件一起回到原狀。已經照範本貼了宣告的專案,那條命令會因為設定檔不在而跑不起來,閘記成沒檢查到、自動放行;要安靜就把宣告裡的 swift 鍵刪掉。只有單條規則誤擋時不用整包還原:把那支規則檔從接閘資料夾搬到停放資料夾、型錄同一列改級別。

## 審計修正紀錄

前掃(2026-12-22,派工前):11 條,全部折入;語意類 4 條(既有測試會紅、初始化不會提、樣本排除漏了 .swift、自檢不守略過清單)逐條對照在 `governance/review-reports/iOS規則包接回合結束檢查/r1-intake.md`。其中「空 catch 看過第二批才收窄、不算樣本外」是另外抓了第三批重量才補上的。
