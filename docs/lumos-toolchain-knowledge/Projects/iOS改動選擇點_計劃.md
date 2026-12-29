---
type: project
status: done
created: 2026-12-24
updated: 2026-12-25
tags:
  - type/project
  - status/done
  - scope/guards-gates
lands_in:
  - Systems/swift規則包
  - Systems/kotlin規則包
  - Systems/guard-kill
  - Systems/規格閘
  - Systems/pitfalls-code-loop
  - Systems/xcodebuild-test轉接指令
  - Systems/lumos-cli-lifecycle
related:
  - "[[Projects/iOS平移總路線_計劃]]"
  - "[[Projects/CSharp選擇點回指_計劃]]"
  - "[[Projects/改動選擇點都要有需求守住_計劃]]"
  - "[[Projects/iOS測試照名字自動對到完整名稱_計劃]]"
---
# iOS改動選擇點_計劃

> 2026-12-28 起改了出路:生效日設定在正式推送時不再有效,沒裝工具、逾時、型錄缺檔也不再只提醒、會擋下。臨時要推用單次略過(會留帳),查不了的檔用逐檔放行,長期不查某個語言就拿掉它的平台宣告。下文寫的舊出路與「只提醒」以 [[Projects/選擇點沒查成就不放行_計劃]] 為準。

## 白話

[[Projects/iOS平移總路線_計劃]] 第 2 層。改到的每一行 Swift 正式碼,工具挑一個「長得很像、編得過、行為卻不同」的壞寫法換上去,跑計劃條款綁的測試。測試紅了,表示有需求守著這一行;照綠,表示沒人在看,推送前要人處置。Kotlin 與 C# 已經有這道檢查,這次讓 Swift 也有。引擎不重寫,只加 Swift 的一列設定、一張壞法表、一包語法樹規則,再補上 Xcode 才有的幾個洞。

## 名詞

- **選擇點**:改到的一行裡,可以換成另一種寫法而且照樣編得過的地方。
- **壞法**:換上去的那個寫法。**錨點**:壞法算在哪一行的那個字元位置。
- **存活**:換上壞法之後測試照樣綠。
- **乾節點**:改了也沒人要測的地方,例如記錄輸出;落在裡面的不挑。
- **語言表**:`scripts/lumos` 裡每種語言一列的設定(`_CHOICE_LANGS`),各步驟都查它。
- **型錄**:寫法技能裡的表,每列一種壞法。**規則包**:找出這些位置的 ast-grep 規則檔。
- **隔離工作樹**:工具在暫存區另開的一份專案複本,壞法只套在那裡。
- **基準**:套壞法之前,同一支測試先跑一次的結果與耗時。
- **歸因、強證據、弱證據**:紅燈的輸出裡找得到綁定的測試名與失敗字樣叫歸得了因,算強證據;找不到算弱證據,要人處置。
- **原地換字**:只換運算子那幾個字元,不加括號、不搬動兩邊的字。
- **更鬆的運算子**:Swift 裡結合得比 `??` 鬆的:比較、`&&`、`||`、三元、指派。
- **轉接指令**:`lumos xcodebuild-test`,見 [[Systems/xcodebuild-test轉接指令]]。
- **建置資料夾**:Xcode 放編譯產物的地方(DerivedData)。沒指定時,每個不同位置的專案在使用者的資料庫資料夾各開一個。

## 需求原話

- 2026-12-18:「我想調研IOS的平移」
- 2026-12-22:「照建議，再做多模組」
- 2026-12-24:「繼續」(回覆編排者的提議「照你定的順序,接著回到第 2 層『選擇點』:把你改到的 Swift 程式故意改壞一處,看測試抓不抓得到」)

## 實測(2026-12-24,ast-grep 0.51.2、Swift 6.4.4、Xcode 27.3)

**語法樹把 Swift 的運算子優先順序解錯**。`x >= 3 && total < 9` 會剖成 `x >= (3 && total < 9)`。21 個開源 iOS 專案隨機抽 4000 支正式碼,運算元範圍裡含有更鬆運算子的次數:

| 運算子 | 出現 | 範圍有錯 |
|---|---|---|
| `==` | 7434 | 905 |
| `!=` | 4007 | 363 |
| `>` | 1761 | 123 |
| `<` | 1020 | 63 |
| `??` | 3776 | 7 |
| `+`、`-`、`%`、`\|\|` | — | 0 |

- 運算子記號本身的位置都對,錯的是兩邊的範圍。所以只換記號就不受影響;要搬動運算元的壞法才會錯。
- 上游 2026-11-13 修了優先順序(PR 656),還沒進我們用的 ast-grep。前綴 `!` 的同類問題(issue 624)還開著:`!isDigit(b)` 被剖成「呼叫 `!isDigit`」。

**壞法編不編得過**(NetNewsWire 四個套件加 DuckDuckGo 一個,共 433 個壞法,逐個換上去真的編譯,平均 3.2 秒):

| 壞法 | 編過 | 編不過 |
|---|---|---|
| 比較、相等(含跟 nil 比)、`===`、`&&`、`\|\|`、`..<` 與 `...`、拿掉 `!`、`+=` 與 `-=` | 全部 | 0 |
| `??` 換成 `左邊!` | 13 | 1 |
| 條件前面加 `!` | 13 | 1(就是上面 `!isDigit(b)` 那種) |
| 刪掉一句呼叫 | 12 | 2 |
| `+` 換 `-` | 13 | 1 |
| `-` 換 `+`、`*` 與 `/` 互換 | 全部 | 0 |
| `%` 換 `/` | 沒量到(這五個套件沒有用到 `%`) | — |
| `first`/`last`、`hasPrefix`/`hasSuffix`、`dropFirst`/`dropLast`、`min`/`max`、`lowercased`/`uppercased` | 全部 | 0 |
| `prefix`/`suffix` | 1 | 13 |
| `contains` 換 `allSatisfy` | 2 | 12 |

**轉接指令紅了的時候印什麼**(自造的 `Shop` 套件,在 Mac 上跑):

- Swift Testing 自訂顯示名稱的測試(`@Test("滿額免運") func freeAtBoundary()`):失敗那行只印「滿額免運」。函式名只出現在指令回顯與結尾的失敗清單,旁邊五行內沒有失敗字樣,殺傷力驗證會歸成弱證據。
- XCTest:`Test Case '-[ShopTests.X testFree]' failed`,認得出來。
- 編不過:`/…/A.swift:1:50: error: cannot convert value …`。現在的編不過樣式只認 Kotlin,會被記成弱證據的「殺掉」。

**建置資料夾**:沒指定位置時,在使用者的 `~/Library/Developer/Xcode/DerivedData` 多一個資料夾,小套件就有 26 到 111 MB。用 `-- -derivedDataPath <路徑>` 指定後沒有再多。殺傷力驗證每次開新的隔離工作樹,路徑每次不同,所以現在每跑一次就留下一個,沒有人清。

**測試檔的名字判法**(21 個開源專案,約 5.1 萬支 Swift 檔,拿「有沒有匯入 XCTest 或 Testing」當對照):

| 只照路徑判 | 有匯入 | 沒匯入 |
|---|---|---|
| 共用判法認得(`tests/`、`specs/` 這類資料夾,檔名以 `Tests` 結尾),或某一段資料夾以複數 `Tests` 結尾 | 12070 | 1380 |
| 都不符合 | 137 | 38034 |

- 1380 支裡有 1372 支在 `…Tests/` 資料夾,是測試的輔助檔;只因檔名或共用資料夾規則被當測試的只有 8 支,約 6 支是正式碼(一個專案的 `RunTests.swift` 這類指令)。
- 137 支漏認的多半在 `TestHelpers`、`SharedTestUtils`、`UITestsFoundation` 這種測試輔助資料夾。再認這類字尾後剩 44 支,另外多認進 459 支沒匯入的,抽看 25 支都是假物件或測試工具。
- 只有單數 `Test` 結尾的資料夾(`ABTest`、`PerformanceTest`)多半是正式碼,不能照 C# 的判法收。
- 名字以 `Testing` 結尾、又不是整段叫 `Testing` 的資料夾(2026-12-25 補量):六個名字、44 支檔,27 支有匯入。其中 `AB Testing` 是正式功能。寧可多問這幾支輔助檔,不讓正式功能悄悄沒人看。

**三種換錯的寫法**(`swiftc -typecheck`):`u?.name!` 編不過(`name` 不是可空的),`(u?.name)!` 編得過;`x==y` 只換記號變成 `x!=y`,Swift 讀成 `x!` 接 `=y`,編不過;只補一邊空白的 `x !=y` 也編不過,兩邊都補才對。

**時間**:同一個小套件含冷編譯 22 秒;熱的時候約 2 到 5 秒。

PRIOR-ART: 壞法清單對照 Muter(Swift 唯一還在維護的變異測試工具:換比較、換且或、換三元、刪掉有副作用的呼叫,https://github.com/muter-mutation-testing/muter );不採它當引擎,因為它只能限定到檔、不能只變異改到的行。挑法照 Google 的差異式變異(每行最多一個、乾節點不挑,https://arxiv.org/pdf/2102.11378 )。引擎、流程、處置都沿用 Kotlin 與 C# 那一套。不改用 SwiftSyntax 剖析:要在每台機器先編一支 Swift 程式,違反零依賴;而且只換記號時,語法樹分組錯不影響結果。

RETIRE-IF: 已知的 iOS 消費專案到 2027-12-31 沒有一個跑過 Swift 選擇點;或連續 50 個 Swift 存活裡,人判成等價或不適用的超過一半。

## 範圍

1. 語言表加 Swift 一列:列出選擇點、跑壞法、推送前判定、放行、存活判讀材料、人裁補條款都認得 `.swift`;要專案明寫 `swift-xctest` 測試平台才要求;有自己的生效日。
2. Swift 的壞法表、乾節點表與語法樹規則包,含樣本自檢。
3. 語法樹分組錯的時候,換出來的壞法仍然是對的;算不準的不產生。
4. 跑壞法時,Xcode 的紅燈歸得了因、編不過認得出來、慢的第一次編譯不會害後面誤判逾時、不同時跑好幾份。
5. 在隔離工作樹裡跑轉接指令時,建置資料夾放在隔離工作樹旁邊,跑完一起刪。
6. 說明文件與筆記更新。

## 做法

**語言表那一列**

- 平台 `swift-xctest`、顯示名 Swift、列號前綴 `SW-` 與 `SA-`、副檔名 `.swift`。要專案明寫平台才算宣告,跟 C# 同一支判斷。
- 檔案不是 UTF-8 就不挑,跟 C# 一樣。
- 不走 C# 的跑法(不帶額外環境變數、不暖身、不讀 trx),走原本那條路。不做合批編譯檢查與逐測試覆蓋,那兩樣靠 Gradle。
- Xcode 才有的差異寫成語言表的欄位,三列都填,程式只查欄位、不寫死平台名:逾時要不要連子孫程序一起收、壞法時限要不要跟最久的基準取大、能不能同時跑多份。
- 測試檔的額外判法是 Swift 自己的一支,只看路徑:某一段資料夾以複數 `Tests` 結尾,或以測試輔助字尾結尾(`TestKit`、`TestHelpers`、`TestUtils`、`TestUtilities`、`TestSupport`、`TestsFoundation`、`TestingSupport` 這一族),或在既有的輔助詞表裡(整段就叫 `Testing` 的在表裡)。`ABTesting/`、`AB Testing/` 這種名字以 `Testing` 結尾的照挑。不用 `_cs_choice_test_name`:它把單數 `Test` 結尾的資料夾與檔名都當測試,`ABTest/` 整個會沒人看。
- 共用判法照舊先跑,語言表的額外判法只能多認、不能收回。所以 `RunTests.swift` 這種正式碼仍會被當測試略過(21 個專案約 6 支);`Checks/PriceTest.swift` 這種放在一般資料夾、檔名用單數的測試會被當正式碼問,用 `choice.skip_dirs` 或放行處理。兩種都很少,不為它們讀檔案內容。
- 剝註解與字串用 Kotlin 那一支:Swift 的區塊註解也可以巢狀,通用那支會把內層之後的字留成程式碼。`#"…"#` 裡面再有引號時仍會剝不乾淨,影響只在判讀材料的外層宣告,照實寫在說明裡。
- 套件清單檔不挑:沒有測試守得到它。要檔名符合(`Package.swift`、`Package@swift-6.0.swift`)而且檔頭是 `// swift-tools-version`;叫 `Package.swift` 的正式碼照挑。
- 擋下訊息的出口句指 `LUMOS_CHOICE_SINCE_SWIFT`。「缺紀錄」那句括號裡的例子現在寫死 C# 的狀況,改成照語言取;Swift 的是「這台機器沒有 Xcode」。
- 自動產生的檔不挑:路徑有一段是 `Pods`、`Carthage`、`.build`、`DerivedData`、`SourcePackages`、`Generated`;檔名以 `.generated.swift`、`.pb.swift` 結尾;檔頭註解有「Generated using」「DO NOT EDIT」。
- `import` 行不挑。外層宣告取最內層的型別宣告(`class`、`struct`、`enum`、`actor`、`protocol`、`extension`),做法跟 C# 同;`class func`、`class var` 是成員,不算型別。
- 生效日是合進主線的隔天,環境變數 `LUMOS_CHOICE_SINCE_SWIFT`(新增)可以改。
- 測試骨架給 Swift Testing 寫法,本體是 `Issue.record(…)`,先紅。名稱照 Kotlin 那種小寫開頭。

**壞法表**(寫在 `skills/swift-idioms/checks-catalog.md`,規則在 `configs/ast-grep/swift-choice/`(新增))

| 類 | 收 |
|---|---|
| 比較與相等 | `>`、`<`、`>=`、`<=`(先挑邊界:`>` 先換 `>=`)、`==`↔`!=`、`===`↔`!==`、`..<`↔`...` |
| 且或 | `&&`↔`\|\|` |
| 加不加 `!` | 拿掉 `!x` 的 `!`;`if`、`guard` 的單一布林條件前面加 `!`(只收名字、屬性、呼叫三種;`!` 開頭的不收) |
| 算術 | `+`↔`-`、`*`↔`/`、`%` 換 `/`、`+=`↔`-=`(字串或陣列字面值的不收;名字出現在包住它的 `while`、`repeat … while` 條件裡的游標不收) |
| 空值 | `a ?? b` 換 `a!` |
| 刪掉一句 | 大括號裡整句是呼叫的(含 `try`、`await` 開頭),而且不是唯一一句;`super.` 開頭、`self.init(…)`、最前面是大寫名稱直接呼叫的(建構、畫面元件)不收;鏈接在 `#if` 裡的那一串不收(從指令起頭的由規則排除;後面緊接 `#if` 的一句由主程式看原文一律不刪,不讀 `#if` 的條件與內容,獨立的一句跟著放掉;後面的註解裡還有註解時不配對,也不刪);同一行後面緊接的分號一起刪 |
| 方法名 | `first`↔`last`、`hasPrefix`↔`hasSuffix`、`dropFirst`↔`dropLast`、`min`↔`max`、`lowercased`↔`uppercased` |

- 除了 `??` 那一列,全部是原地換字,不加括號。`??` 要搬動左邊的字,左邊不是單一記號時照既有做法包括號。
- 現在的型別前提只認 Kotlin、C# 的寫法,要從語言表取值:空值字面值(Swift 是 `nil`,現在只比 `null`)、當成字串的開頭字元(Swift 多 `#"` 與陣列的 `[`)。詞表的名稱不加新的。
- 既有的「字串加號鏈」只看 `+`。`+=`、`-=` 那兩列在型錄填同一個型別前提「運算元是字串」,右邊直接是字串或陣列字面值就排除;右邊是變數的看不出型別,編不過時交人放行。
- 語法樹把一整串條件的每一段(含逗號、`case`、`=`)都掛在同一個欄位,所以「單一布林條件」用「前面緊接 `if`、`guard` 或逗號」來認,不用欄位名(實測:用欄位名只認得到第一段)。迴圈條件裡的游標也一樣,要看條件的每一段。
- 自檢沿用共用的 `check.py --choice-pack`,Swift 的值由命令列給;比較列都要在「先挑邊界」對照表裡(跟 C# 一樣要求),候選不准要求補 import。
- 乾節點:記錄輸出(`print`、`debugPrint`、`dump`、`NSLog`、`os_log`、`logger`/`log` 的呼叫)、`assert`/`precondition`/`fatalError` 一族、`Task.sleep`、`==` 與 `hash(into:)` 與 `description` 的本體、`#Preview` 與 `PreviewProvider`。
- SwiftUI 的畫面本體照掃,跟 Kotlin 對 Compose 一致。

**分組錯也要對**

- 語言表的編輯參數加「原地換字」:開著時,換運算子只換記號、不看兩邊的優先順序。Kotlin 與 C# 照舊。
- 換成 `!=`、`!==` 而記號兩邊沒有空白時,兩邊各補一個空白。
- `左邊!` 的左邊含可選鏈(`?.`、`?[`、`?(`)時一定包括號:既有的「單一記號」判法把 `u?.name` 當成一個記號,Kotlin 的 `!!` 沒這個問題,Swift 有。
- 認運算子的樣式也放進語言表,Swift 那份多認 `..<`、`...`、`+=`、`-=`。
- `??` 要搬動左邊的字,所以多一道:左右任一邊的頂層有更鬆的運算子就不產生這個候選。
- 語法樹的 ERROR 節點照既有規則跳過。

**跑壞法那一側**

- 轉接指令判成紅、而且結果檔有失敗時,自己多印一行 `<方法名> FAILED(lumos 讀結果檔:失敗 N 支)`。只跑了對到這個名字的測試,所以失敗的一定是它。既有的歸因就認得到,不用改歸因。編譯失敗時不印。
- 這一行只看結果檔有沒有失敗,不看輸出有沒有像編譯錯誤的字:有測試失敗就代表編過了。測試或 App 自己印出「檔:行:欄: error:」(做格式檢查、剖析器的專案很常見)時,仍然算抓到。
- 編不過的樣式併進既有的 `_KILL_COMPILE_RE`(原本那條路只讀它,不讀語言表的欄位):行首起「路徑.swift:行:欄: error:」,可帶 `fatal`。叫 `Package.swift` 的也算:基準先綠過,壞法那次才出現的錯就是壞法造成的。跟轉接指令共用後半段「:行:欄: error:」那段樣式,轉接指令自己的判法與離開碼不變。語言表的 `compile_err_re` 留空(這條路不讀它),「要留下的行」只在 Swift 時傳。輸出有上一點那行 FAILED 時不算編不過。編不過照既有規則記「壞法編不過」,不算殺掉。
- Xcode 的輸出很長,超過 256 KB 會丟中段。跑 Swift 的基準與壞法時帶上「要留下的行」樣式,編譯錯誤行在中段也留得住。
- 壞法的時限現在是「這支測試基準耗時的 5 倍,至少 20 秒」。只有第一支測試的基準含冷編譯,後面的很短;壞法換到底層檔案要重編很多,會被短的時限砍掉。改用 C# 那支既有算式(`_choice_cs_mut_timeout`),把同一棵隔離樹量過最久的基準當成它的暖身耗時,剩下的總時限也照它取小;被總時限壓小而逾時的,照既有做法記成沒跑。
- 逾時或中斷時連子孫程序一起收(`_kill_run` 既有的 `tree`),修正關卡與合約測試閘跑 Swift 測試時也一樣。Xcode 的編譯程序各自另開群組,只收外層的話它們會繼續寫同一個建置資料夾,下一個壞法會被鎖住或連到上一個壞版。
- 這次有 Swift 的壞法時一律跑一份,不照 `choice_kill.parallel` 開多份,並印一行原因:同一個模擬器上同一個 App 只有一份,後裝的會蓋掉先裝的。
- 建置資料夾:開隔離工作樹跑測試的兩個地方(殺傷力驗證、修正關卡)用環境變數 `LUMOS_XCT_DERIVED_DATA`(新增)告訴轉接指令,位置在隔離工作樹旁邊的暫存夾,收尾跟著刪。都經 `_kill_run` 既有的 `extra_env` 傳,不改自己程序的環境。判斷「現在是不是在隔離工作樹裡」查既有的隔離樹登記表(`_KILL_WT_LIVE`),兩個地方共用,執行合約測試的函式不用加參數(實作時改的:原本要替 `_run_bound_tests` 加一個選填參數,每個呼叫端都得記得傳)。不放語言表的 `run_env`:那一欄非空的會被當成 C# 的跑法。轉接指令只讀變數、加上 `-derivedDataPath`,自己不猜在哪裡跑。使用者自己在額外參數給了 `-derivedDataPath` 就照使用者的。

**要跟著改的既有斷言與說明**

- 三處測試斷言「語言表只有兩列」或「沒有語言認 `.swift`」:`t_cs_choice_lang_table`、`t_swift_rulepack_ignores_filename_only`、拿掉 C# 再復原那一支。改成三列與「Swift 認 `.swift`」。
- [[Projects/iOS規則包接回合結束檢查_計劃]] 當時刻意不把 Swift 加進語言表,理由是會讓 Swift 看起來有選擇點支援;現在真的有了,在 [[Systems/swift規則包]] 記下翻案,並把負責範圍擴到選擇點的型錄與規則包。
- 說明寫進新檔 `skills/swift-idioms/choice-points.md`(新增);入口頁快滿了,只加一行指路。
- 寫死「Kotlin 與 C#」的地方一起改:`choice-kill` 的指令說明、父條款怎麼帶的兩句提示、`skills/lumos-code-loop/tiers.md` 與 `choice-points.md`、指令手冊 05 與 06、`README.md` 與 `README.en.md`。

## 不做

- `?.` 與 `try?` 換成別的寫法:型別會變,多半編不過。
- `prefix`/`suffix`、`contains`/`allSatisfy`:實測多半編不過。
- 三元的兩邊對調、常數加減一、全域函式 `min(a, b)`:先看第一批的存活率再說。
- 讀 trx 式的結果檔歸因:轉接指令已經讀了結果檔,多印一行就夠。
- 直接用 `swift test --filter` 而名字沒對到時,指令回 0,會被當成存活。方向是多問人,不是漏掉;說明文件建議用轉接指令。
- Swift 的寫法情境題與盲判:第 4 層。

## 驗收條款

- [S1] [scope:1] 當語言表載入後,Swift 那一列 應 對到 `swift-xctest` 平台、Swift 型錄、Swift 規則包、`SW-` 與 `SA-` 前綴、`.swift` 副檔名;Kotlin 與 C# 兩列的既有欄位 應 不變 [test:t_sw_choice_lang_table]
- [S2] [scope:1] 當專案明寫 `swift-xctest` 平台而且已過生效日時,改到 `.swift` 正式碼 應 列出選擇點;沒宣告時 應 不要求;宣告了但還沒到生效日時 應 不要求,並印出對 Swift 還沒生效的提醒;環境變數設成未來的日期 應 只關掉 Swift;被擋時的訊息 應 指到 Swift 的環境變數、不出現 C# 才有的說法 [test:t_sw_choice_declared_and_since]
- [S3] [scope:1] 當改到的是測試檔、自動產生的檔、套件清單檔、`import` 行、註解時,系統 應 不挑;一般正式碼 應 照挑 [test:t_sw_choice_changed_lines]
- [S4] [scope:2] 當跑規則包自檢時,型錄每一列與規則檔 應 一一對上,樣本裡標「要命中」與「不該命中」的每一處 應 全部相符;拿掉任一條規則 應 自檢失敗 [test:t_sw_choice_catalog_selfcheck]
- [S5] [scope:2] 當命中落在乾節點裡時,系統 應 不挑;同一段程式搬到一般函式裡 應 照挑 [test:t_sw_choice_arid]
- [S6] [scope:3] 當一行有好幾種運算子時,換出來的程式 應 只有那個運算子的字元不同,不多括號、不動別的字;沒空白的相等換成不等時 應 只多兩邊的空白 [test:t_sw_choice_edits]
- [S7] [scope:3] 當 `??` 的左邊或右邊頂層有更鬆的運算子時,系統 應 不產生 `左邊!`;沒有時 應 產生,左邊不是單一記號或含可選鏈時 應 加括號 [test:t_sw_choice_coalesce]
- [S8] [scope:4] 當轉接指令判紅而且結果檔有失敗時,輸出 應 有一行同時帶方法名與 FAILED,殺傷力驗證 應 歸成強證據;編譯失敗、沒跑成、全過時 應 沒有這一行 [test:t_sw_choice_red_evidence]
- [S9] [scope:4] 當壞法讓 Swift 編不過時,跑壞法 應 記成「壞法編不過」而不是殺掉;XCTest 斷言失敗的行、有測試失敗而輸出碰巧有像編譯錯誤的行 應 不被當成編不過;錯誤行落在超長輸出的中段時 應 仍認得出來 [test:t_sw_choice_compile_error]
- [S10] [scope:4] 當 `swift-xctest` 平台的第一支測試基準很久、第二支很短時,第二支的壞法時限 應 不短於第一支的基準耗時;別的平台的時限 應 照舊;Swift 的測試逾時後,它另開程序群組的子孫 應 都不在了;有 Swift 壞法而設定開多份時 應 只跑一份並印原因 [test:t_sw_choice_timeout_and_single]
- [S11] [scope:5] 當殺傷力驗證或修正關卡在隔離工作樹裡跑轉接指令時,兩次叫 Xcode 應 都帶同一個在隔離工作樹旁邊的建置資料夾;平常直接跑、或使用者自己給了位置時 應 不加;隔離工作樹收掉後那個資料夾 應 不見 [test:t_sw_choice_derived_data]
- [S12] [scope:6] 當照說明文件設定一個 Swift 專案時,說明 應 寫明怎麼打開、生效日、哪些檔不挑、編不過怎麼處置、用轉接指令跑;〈要跟著改的既有斷言與說明〉列的每一處 應 都提到 Swift [manual:照那份清單逐處打開核對]
- [S13] [scope:4] 當在開源的 Swift 套件上改一行並跑列出選擇點與跑壞法時,有測試守的那行 應 判殺掉,拿掉守它的斷言後 應 判存活,系統的建置資料夾 應 沒有多出東西 [manual:在開源套件的複本上實跑並把輸出存進卷證]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 讀語言表 | 三列,順序 Kotlin、C#、Swift;`A.swift` 歸 Swift、`A.kt` 歸 Kotlin | 需求:讓 Swift 也有這道檢查 |
| S2 | 設定檔寫 `{"test_profile": "swift-xctest"}`,生效日設昨天,`total > 100` 改成 `total >= 100` | 列出 1 個選擇點,列號 `SW-` 開頭 | [[Projects/iOS平移總路線_計劃]]〈實測盤點〉第 1 項:現在回「改到的行 0」 |
| S2 | 沒有設定檔 | 不要求 | C# 同規則:沒宣告不要求 |
| S2 | 宣告了、生效日是明天 | 不要求,印「對 Swift 還沒生效」 | C# 同規則 |
| S2 | `LUMOS_CHOICE_SINCE_SWIFT=9999-12-31` | Swift 不要求,Kotlin 照舊要求 | C# 同規則 |
| S3 | `Tests/ShopTests/T.swift`、`AppUITests/Flow.swift`、`Pods/X/A.swift`、`Api.pb.swift`、檔頭「// Generated using SwiftGen」 | 都不挑 | 不是人寫的正式碼 |
| S3 | `Sources/Shop/Latest.swift`、`Sources/ABTest/Variant.swift`、`Sources/Contesting/A.swift` | 照挑 | 實測:單數 `Test` 的資料夾多半是正式碼 |
| S3 | `AppUITests/A.swift`、`Modules/Sources/UITestsFoundation/Screen.swift`、`SharedTestUtils/Mock.swift` | 不挑 | 實測:這些資料夾裡是測試與測試輔助檔 |
| S3 | 綁定的測試在 `App/AppUITests/CartFlow.swift` | 守的測試雜湊算得出來,不是「不明」 | 兩個呼叫端用同一支判法 |
| S3 | `Package.swift`、`Package@swift-6.0.swift`,檔頭是 `// swift-tools-version:6.0`;`MyPackage.swift` | 前兩支不挑,第三支照挑 | 清單檔沒有測試守得到 |
| S3 | `Models/Package.swift`,內容是一般程式 | 照挑,也算進回報上限的檔數(真的清單檔跟其他檔一樣也算) | 代碼審 r1:只看檔名會悄悄漏掉正式碼 |
| S3 | `Sources/ABTesting/Variant.swift`、`AB Testing/Variant.swift` | 照挑 | 代碼審 r1;實測有 App 真的這樣取名 |
| S4 | 刪掉規則檔的 `SW-1` | 自檢失敗並點名 `SW-1` | 表與規則漂開會悄悄漏挑 |
| S5 | `print(a > b)`、`assert(a > b)`、`static func == (l: X, r: X) -> Bool { l.id == r.id }`、`#Preview { V(on: a > b) }` | 都不挑 | 論文 3.1:改了也沒人要測的地方 |
| S5 | `let ok = a > b`、`blueprint(a > b)` | 照挑 | 名字只是含有 print |
| S6 | `x >= 3 && total < 9 \|\| !e` 的 `>=` | `x > 3 && total < 9 \|\| !e` | 實測:這行的分組會被剖錯 |
| S6 | 同一行的 `&&` | `x >= 3 \|\| total < 9 \|\| !e` | 只換記號 |
| S6 | `for i in 0..<n` | `for i in 0...n` | 邊界差一 |
| S6 | `total += fee` | `total -= fee` | 實測編得過 |
| S6 | `if !isDigit(b) {` 拿掉 `!` | `if isDigit(b) {` | issue 624 那種剖法也要對 |
| S6 | `if !isDigit(b) {` 加 `!` | 不產生 | 實測:編不過 |
| S6 | `guard user.isActive, ready else {` | `guard !user.isActive, ready else {` 或 `guard user.isActive, !ready else {` | 每個單一條件都是一個選擇 |
| S6 | `if let user = find(id) {`、`if case .ok = state {`、`if #available(iOS 17, *) {` | 不加 `!` | 綁定、比對樣式、版本檢查都不是布林條件 |
| S6 | `guard a.x, ready else {` | `a.x`、`ready` 兩段各產生一個加 `!` 的壞法 | 實測:用欄位名寫規則只認得到第一段 |
| S6 | `x==y` | `x != y` | 實測:只換記號會被讀成 `x!` 接 `=y` |
| S6 | `repeat { i += 1 } while i < n`、`while i < n { i += 1 }` | `i += 1` 不產生 | 換了方向迴圈不會停 |
| S6 | `s += "x"`、`xs += [1]` | 不產生 | 字串與陣列沒有減 |
| S6 | `name + ": " + id`、`items + [x]` | `+` 不產生 | 字串與陣列沒有減 |
| S6 | `save(); done()` 刪第一個 | `done()` | 實測:行首留分號編不過 |
| S6 | `self.init(n: 1)` | 不刪 | 實測:便利建構子刪了一定編不過 |
| S6 | `v.a()` 換行 `#if os(iOS)` 換行 `.b()` 換行 `#endif`;`.b()` 換成 `.p`;`#if` 巢狀兩層;條件跨行;指令行尾接多行註解 | 這幾行都不刪 | 實測:刪了編不過 |
| S6 | `v.a()` 換行 `#if A` 換行 `b()` 換行 `#endif` | `v.a()` 不刪 | 刻意放掉:不去認 `#if` 裡面是不是鏈 |
| S7 | `d[k] ?? 0` | `d[k]!` | 實測 13 個裡 1 個編不過 |
| S7 | `a as? Int ?? 0` | `(a as? Int)!` | 不加括號意思會變 |
| S7 | `u?.name ?? "guest"`、`m?["k"] ?? 0`、`u?.t() ?? x` | `(u?.name)!`、`(m?["k"])!`、`(u?.t())!` | 實測:不包括號編不過 |
| S7 | `d[k] ?? 0 > 3` | 不產生 | 語法樹把它剖成 `d[k] ?? (0 > 3)`,照著換會刪掉 `> 3`;Swift 的原意是 `(d[k] ?? 0) > 3`。算不準就不產生 |
| S7 | `x ?? nil` | 不產生 | 換了等於加一個當機,沒有預設值可比 |
| S8 | `@Test("滿額免運") func freeAtBoundary()` 失敗,結果檔失敗 1 | 有 `freeAtBoundary FAILED`;判殺掉,不是弱證據 | 實測:現在只印「滿額免運」 |
| S8 | Xcode 結束碼 65、輸出有編譯錯誤、結果檔失敗 0 | 沒有 FAILED 那一行 | 編不過不是測試抓到 |
| S8 | 結果檔失敗 1,輸出另有測試自己印的 `Foo.swift:3:5: error: bad` | 有 FAILED 那一行,判殺掉 | 有測試失敗就代表編過了 |
| S9 | `/a b/A.swift:1:50: error: cannot convert value` | 壞法編不過 | 實測輸出 |
| S9 | `/a/T.swift:6: error: -[X testFree] : XCTAssertTrue failed` | 不是編不過,判殺掉 | 實測:斷言失敗只有行、沒有欄 |
| S9 | 300 KB 的輸出,編譯錯誤行在正中間 | 壞法編不過 | 真 App 的輸出很長 |
| S9 | `/a/App/Models/Package.swift:3:42: error: …` | 壞法編不過 | 基準先綠過,壞法那次才出現的編譯錯誤就是壞法造成的;不算會被當成殺掉 |
| S10 | 第一支基準 60 秒、第二支 2 秒 | 第二支的時限 60 秒;`kotlin-junit` 同樣輸入是 20 秒 | 只有第一支含冷編譯 |
| S10 | `choice_kill.parallel` 是 4、壞法有一個在 `.swift` | 跑一份,印原因 | 同一台模擬器裝不下兩份同名 App |
| S10 | 測試指令另開程序群組生一個睡 300 秒的子程序,時限 1 秒 | 逾時後那個子程序不在;`kotlin-junit` 照舊 | 殘留的編譯會寫壞下一個壞法的建置資料夾 |
| S11 | `LUMOS_XCT_DERIVED_DATA=/t/dd` | 兩次叫 Xcode 都有 `-derivedDataPath /t/dd`;沒設就沒有 | 實測:不指定就每跑一次留一個 |
| S11 | 殺傷力驗證跑一個 Swift 壞法 | 測試指令看得到那個變數,值在 `lumos-kill-` 開頭的暫存夾裡;跑完那個夾不在 | 實測:不指定就每跑一次留一個 |
| S11 | 額外參數有 `-derivedDataPath /x` | 只有 `/x` 那一個 | 使用者給的優先 |
| S12 | 照說明從空的設定檔設起 | 說明給的設定例能用 JSON 解析,`lumos choice-points` 列得出 Swift 的行 | 說明寫漏,使用者就打不開 |
| S13 | 開源套件複本裡一個有測試守的比較 | 先判殺掉;拿掉斷言後判存活;`~/Library/Developer/Xcode/DerivedData` 前後清單相同 | 真專案跑得起來才算數 |

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 沿用語言表加一列 | C# 上線時就是照「加一列」設計的 | [[Projects/CSharp選擇點回指_計劃]] |
| 只換記號、不看分組 | 記號位置都對,`==` 兩邊範圍約 12% 有錯;上游修正還沒進 ast-grep | 實測 2026-12-24:4000 支檔;https://github.com/alex-pinkus/tree-sitter-swift/pull/656 ;https://github.com/alex-pinkus/tree-sitter-swift/issues/624 |
| 收哪些壞法 | 逐個換上去真的編譯 | 實測 2026-12-24:433 個壞法、五個套件 |
| 刪呼叫、換且或、換比較 | Muter 的四種運算子有這三種 | https://github.com/muter-mutation-testing/muter |
| 每行一個、乾節點不挑 | Google 差異式變異 | https://arxiv.org/pdf/2102.11378 |
| 紅燈多印一行方法名 | 自訂顯示名稱時輸出沒有函式名 | 實測 2026-12-24:自造套件 |
| 建置資料夾放隔離樹旁邊 | 不指定就在使用者資料夾留一個 | 實測 2026-12-24:比對前後清單 |
| 不同時跑好幾份 | 第二個工作樹的 App 會蓋掉同一個沙盒;平行要各自的模擬器 | https://developer.apple.com/forums/thread/833677 (沒有自己重現) |
| 左邊含可選鏈要包括號 | 可選鏈涵蓋右邊整串成員存取,碰到括號才停 | 實測 2026-12-24:`swiftc -typecheck`;https://forums.swift.org/t/force-unwrapping-after-optional-chaining/17627 |
| 換成 `!=` 要補空白 | 左邊沒有空白的 `!` 一律當成後綴 | 實測 2026-12-24;https://bugs.swift.org/browse/SR-13716 |
| 測試檔只照路徑判,認複數 `Tests` 與輔助字尾 | 業界也只看路徑:Muter 比對路徑裡的 Test 字樣,Sonar 的 Swift 設定用 `*Tests/` 樣式 | 實測 2026-12-24:21 個專案約 5.1 萬支檔;https://github.com/muter-mutation-testing/muter ;https://community.sonarsource.com/t/swift-code-coverage-with-sonarcloud/23330 |
| 逾時連子孫一起收 | 整專案檢查跑 Xcode 時已經這樣做;同一個建置資料夾同時被兩個建置用會被鎖 | [[Systems/pitfalls-lint-adapter]];https://developer.apple.com/forums/thread/664684 |
| 清單檔看檔頭那一行 | SwiftPM 規定清單檔開頭要寫工具版本;手上 204 支清單檔全都有 | https://developer.apple.com/documentation/packagedescription/package ;實測 2026-12-25 |
| 鏈接在 `#if` 裡的不刪 | Swift 5.5 起允許把成員存取寫在 `#if` 裡接著前面的運算式,語法樹把它拆成幾句。照長相認鏈連三輪都漏(條件跨行、行尾的多行註解;多行註解還可以巢狀),改成後面緊接 `#if` 就不刪;四批開源語料 583365 句呼叫裡,獨立的一句跟著放掉 273 句 | https://forums.swift.org/t/accepted-se-0308-postfix-if-config-expressions/47780 ;https://github.com/swiftlang/swift/blob/release/6.0/lib/Parse/ParseExpr.cpp ;https://github.com/swiftlang/swift-book/blob/main/TSPL.docc/ReferenceManual/LexicalStructure.md ;實測 2026-12-25 |
| 編不過不算殺掉 | 論文 3.2.1;Stryker 也把編不過列為無效 | https://arxiv.org/pdf/2102.11378 |

## 實務隱患

- **併發**:強制跑一份。使用者自己同時開兩個終端跑,仍會在同一台模擬器上互相蓋掉,工具擋不到,寫進說明。
- **效能**:每個壞法要重編加裝到模擬器,真 App 會比小套件慢很多,沒有量過;壞法的時限會跟剩下的總時限取小;基準不會,每個不同的測試指令各量一次,最多各超出 600 秒。冷編譯超過 600 秒的專案基準會逾時,既有的 `LUMOS_KILL_TIMEOUT_FLOOR` 可以調高,但它同時是每個壞法的時限下限,掛住的壞法也會等那麼久,所以說明建議先把總時限一起調高。
- **資料**:原始碼只在隔離工作樹裡改;建置資料夾放旁邊,跑完刪。被強殺時留下的,下次在同一個 repo 跑選擇點或人裁時清(超過一天的才清);之後都沒再跑就會留在系統暫存區。
- **安全**:不新增對外連線;壞法內容全來自本機規則表。印出的外來文字照既有做法消毒。
- **模擬器裡掛住的 App**:壞法讓 App 停不下來時,模擬器裡的 App 不是 Xcode 的子孫程序,收不到;下一次安裝會換掉它,最後一個會一直跑到模擬器關掉。說明寫明跑完可以關模擬器;這一點沒有實測。
- **判錯的方向**:直接用 `swift test` 當測試指令時沒有 FAILED 那一行,測試自己印出像編譯錯誤的行會被記成編不過,要人處置;不會把沒抓到的判成抓到。
- **相容**:生效日前不要求。生效後,明寫 `swift-xctest` 的專案改 `.swift` 正式碼卻沒碰到計劃會被擋「無規格」,跟 Kotlin、C# 相同;出口是補 `lands_in`、逐行放行,或把 Swift 生效日往後設。
- **守衛面**:轉接指令多印的那一行只在結果檔有失敗時印,綠燈不會變紅、紅燈不會變綠。語法樹剖錯而規則沒命中時是少挑,不會誤擋。
- **不可逆**:已排除:沒有寫資料庫或對外送出;治理帳只追加。
- **金流**:已排除:不碰付款。

## 回退

- 還原這個提交就回到「選擇點沒看 Swift」。舊版讀到帳上的 `SW-` 列號時只影響統計排序,不影響判定。
- 只想關掉 Swift 的選擇點:`LUMOS_CHOICE_SINCE_SWIFT=9999-12-31`。它不管這四樣:紅燈多印的那一行、時限的算法、逾時連子孫一起收、建置資料夾的位置。前三樣要還原提交;建置資料夾可以自己在測試指令的額外參數給 `-derivedDataPath`。

## 審計修正紀錄

- r1(2026-12-24,6 席):20 條/blocking 7/全部折入;報告、重現與查證見 `governance/review-reports/iOS改動選擇點/`。
- 最重的三條:`u?.name ?? "guest"` 會換成編不過的 `u?.name!`(改後包括號);`Sources/ABTest/` 這種正式碼整個不檢查(r2 改成只照路徑判);逾時留下的編譯程序會寫壞下一個壞法(改後連子孫一起收)。
- r2(2026-12-24,4 席,驗 r1 的修補):8 條/blocking 2/全部折入。三席都指出 r1 加的「看內容認測試檔」接不進現有流程;量了之後整個拿掉,只照路徑判。
- 新增的環境變數 `LUMOS_XCT_DERIVED_DATA`:不加它的最小解是讓轉接指令自己猜在不在隔離工作樹,審查指出那會悄悄失效。語言表多的欄位取代原本寫死的平台名判斷。
- 代碼審 r1(2026-12-25,3 席):14 條報告、合成 12 個問題,全部折入;報告與重現見 `governance/review-reports/code-iOS改動選擇點/`。改了三個設計時的決定:以 `Testing` 結尾的資料夾照挑、清單檔要看檔頭、叫 `Package.swift` 的編譯錯誤算壞法編不過。
- 代碼審 r2(2026-12-25,1 席,只看 r1 的修補):1 條/嚴重 1/折入。鏈接在 `#if` 裡的第一句,照語法樹長相排除仍漏兩種;改成跟編譯器同一條看原文的規則。
- 代碼審 r3(2026-12-25,1 席,只看 r2 的修補):2 條/嚴重 1/折 1 放行 1。條件或行尾註解跨行時第一句仍被刪;改成後面緊接 `#if` 就一律不刪,不再認鏈。
- 代碼審 r4(2026-12-25,2 席,使用者選加開;只看 r3 的修補):2 條/嚴重 0/折 1 放行 1。補寫註解裡還有註解時也不刪;換行寫的具名尾隨閉包放行(四批語料 0 句)。
