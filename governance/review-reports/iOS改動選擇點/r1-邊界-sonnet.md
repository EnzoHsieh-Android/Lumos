severity: major

## F1 可選鏈接 `??` 時,照「單一記號不加括號」的既有做法會換出編不過或意思跑掉的壞法
severity: major
blocking: 是(照計劃字面實作,最常見的 Swift 空值寫法會得到錯的壞法)
引句:「`??` 要搬動左邊的字,左邊不是單一記號時照既有做法包括號。」

- **輸入**:`let u = user?.name ?? ""`。
- **走到哪**:語法樹把左邊剖成 `navigation_expression` `user?.name`,接著走既有的 `$A` 加非空斷言。`_choice_atomic` 用 `[\w.?!]+` 判斷,`user?.name` 被當成單一記號,不加括號。
- **壞在哪**:產出 `user?.name!`。`swiftc -typecheck` 實跑報 `cannot force unwrap value of non-optional type 'String'`,而 `(user?.name)!` 編得過。
  - 屬性本身是 Optional 時,`a?.b!` 可能編得過,但意思是只解開 `b`、整條鏈仍可為空,不是「拿掉預設值」。
  - 前者記成「壞法編不過」,這一行等於沒被守。
- **預期值表缺列**:S7 只列了 `d[k]` 和 `a as? Int`,沒有可選鏈。
- **建議**:Swift 的 `??` 左邊只要含 `?.` 就加括號;S7 加一列 `a?.b ?? c` → `(a?.b)!`。
- file: `scripts/lumos:104395`
- file: `scripts/lumos:105254`
- file: `scripts/lumos:105352`

## F2 借 C# 的測試檔判法,會把路徑段以 Test 結尾的正式碼靜默排除
severity: major
blocking: 是(正式碼改動不被要求,也不列出來)
引句:「測試檔的額外判法用 `_cs_choice_test_name`:Swift 走訪測試檔已經用這一支。」

- **輸入**:`Sources/SpeedTest/Runner.swift`(測速功能)、`Features/ABTest/Variant.swift`(實驗分流)。
- **走到哪**:`_choice_changed` 裡的 `_choice_is_test(..., extra=_cs_choice_test_name)`。我實呼叫這兩個路徑都回真。
- **壞在哪**:檔案不進 `todo`,也不進 generated、bad_enc、skip 任何一張清單,使用者看不到它被略過。整個功能模組改壞了也不用處置。
- **「已經在用」不能當依據**:`_walk_test_files` 那邊是用它加上 `import XCTest/Testing` 來「認出測試檔」。函式說明裡的 37 支查核,看的是兩條都沒中的檔不是測試,沒有驗過「被路徑判中的檔都是測試」。
- **S3 沒擋到**:只列了小寫的 `Latest.swift`。
- **建議**:Swift 改成路徑命中而且檔案 `import XCTest/Testing`,或只認測試 target 形狀的資料夾。至少要把因此略過的檔列出來,S3 加 `ABTest`、`SpeedTest` 兩列。
- file: `scripts/lumos:106424`
- file: `scripts/lumos:104888`

## F3 測試或 App 自己印出「檔:行:欄: error:」,真正的殺掉會被記成編不過
severity: major
blocking: 是(測試確實紅了卻不算抓到)
引句:「判法與轉接指令的 `_XCT_COMPILE_RE` 一致。XCTest 的斷言失敗沒有欄,不會誤中。」

- **輸入**:做 lint、格式化、剖析器、DSL 的專案,測試或 App 的日誌印出 `Foo.swift:3:5: error: Force Cast Violation`。用 `#file:#line:#column: error:` 寫日誌的專案也一樣。
- **走到哪**:壞法讓測試紅,輸出裡帶這種行。
  - 轉接指令的 `_XctOut.feed` 把它認成編譯錯誤,依 S8 不印 `FAILED` 那一行。
  - 殺傷力驗證依 S9 記成「壞法編不過」。
- **壞在哪**:這類專案的紅燈整批變成跑不出結果,推送前要人逐行處置。
- **現有樣式更寬**:`(.+?\D):\d+:\d+:` 配 `match`,行首帶任何前綴(例如 `LOG [net] A.swift:12:5: error:`)也會中。
- **建議**:轉接指令已經讀了結果檔。`failedTests > 0` 就代表編過了、是測試紅,應照印 `FAILED`,殺傷力驗證以這一行優先於編譯樣式。S9 加這一列。
- file: `scripts/lumos:90175`
- file: `scripts/lumos:90181`

## F4 `Package.swift` 沒有列入不挑
severity: minor
blocking: 否(影響面小,可以人裁放行)
引句:「自動產生的檔不挑:路徑有一段是 `Pods`、`Carthage`、`.build`、`DerivedData`、`SourcePackages`、`Generated`」

- **輸入**:在 `Package.swift`(或 `Package@swift-6.0.swift`)裡改 `if env == "1" { package.dependencies.append(x); ... }`。
- **走到哪**:副檔名是 `.swift`,路徑判法不認它是測試或產生檔,於是照挑比較和刪呼叫。
- **壞在哪**:清單檔沒有測試守得住,壞法只會存活。清單本身被換壞時,`_XCT_MANIFEST_RE` 又刻意不算編譯錯誤,結果落在「沒跑成」。
- **建議**:照 `_XCT_MANIFEST_RE` 把清單檔排除,S3 加一列。
- file: `scripts/lumos:90176`

## F5 語言表沒講 Swift 用哪一支剝註解與字串
severity: minor
blocking: 否(主要影響外層宣告與層級判斷)
引句:「平台 `swift-xctest`、顯示名 Swift、列號前綴 `SW-` 與 `SA-`、副檔名 `.swift`。」

- **現況**:`_choice_strip` 只分 kotlin、csharp、通用三種。
- **實跑通用那支**:
  - `#"a"b {"#` 只清掉第一對引號內的字,`b {` 留成程式碼。
  - 巢狀註解 `/* a /* b */ still { */` 的 `still {` 也留成程式碼。
- **影響**:多出來的 `{` 會讓 `_kt_sit_levels` 與 `_choice_enclosing_decls` 算錯這支檔後面各行的外層宣告。
- **建議**:做法節寫明用哪一支(Swift 要支援巢狀註解和 `#` 原始字串),樣本加這兩種。
- file: `scripts/lumos:106596`
- file: `scripts/lumos:9006`

## F6 語法樹的 `condition:` 欄位一個條件有好幾個,直覺寫法的規則兩邊都會錯
severity: minor
blocking: 否(S6 的兩列會讓主要情況翻紅)
引句:「`if`、`guard` 的單一布林條件前面加 `!`(只收名字、屬性、呼叫三種;`!` 開頭的不收)」

- **實跑結果**(ast-grep 0.51.2):逗號、`case`、`=` 這些記號全掛在 `condition:` 欄位下。
  - 規則寫 `inside: {field: condition}`,只認得到第一個子節點:`guard a.x, ready` 只挑到 `a.x`。
  - 不寫 `field`,則 `if let user = find(id)` 挑到 `user` 與 `find(id)`,`if case .ok = state` 挑到 `ok` 與 `state`,換出來都編不過。
- **寫得出來的做法**:加 `follows: {regex: '^(if|guard|,)$'}`,實跑符合預期。
- **同一個坑**:「迴圈條件裡的游標」照 C# 寫 `has: {field: condition}`,只看得到第一段。Swift 的 `do_statement` 是 do/catch,迴圈要認 `repeat_while_statement`。
- **建議**:預期值表補 `if case .ok = state`(不加 `!`)和 `repeat … while` 游標兩列。

## 試過沒問題的
- `#Preview` 是 `macro_invocation`,寫得出規則;`==` 本體可以用 `has: {field: name}`。
- `!isDigit(b)`、`!dict[k]!` 都能用 `!$X` 拿掉 `!`。`!(p && q)` 剖成呼叫、挑不到,只是少挑。
- 「整句是呼叫、不是唯一一句」寫得出來;`Text(...)` 靠大寫排除。
- 沒跑 xcodebuild,S8、S11、S13 的執行期行為沒有驗。

最嚴重等級 major;blocking 3 條(F1、F2、F3),另 3 條 minor。臨時目錄已刪。
