# Swift 檢查型錄

選擇點表:33 列;乾節點規則:6 列

這支檔有三張表:改動選擇點要讀的〈選擇點表〉與〈乾節點規則〉([[Projects/iOS改動選擇點_計劃]]),以及 Swift 告警規則包(`configs/ast-grep/swift/`)各條代號對照的〈告警型錄〉([[Projects/iOS規則包接回合結束檢查_計劃]])。

## 告警型錄

每條規則的訊息開頭是這裡的代號(`[SGS-n]`),規則 id 是 `sw-` 開頭的檔名。代號只准往後加、不重用。級別:接閘 = `rules/`(專案的 `.lumos/lint.json` 宣告的就是這一級,新增就擋);覆核 = `rules-review/`(要人看過才算數,目前沒有);停放 = `rules-unwired/`(還沒量夠,不接任何閘)。升級門檻是樣本外判到 10 處以上、誤報一成以下;接閘級量到誤報超過一成就降回停放。每條規則都略過測試檔與產生碼的檔名(`*Tests.swift`、`*Test.swift`、`*.test.swift`、`*TestCase.swift`、`*.generated.swift`、`*.pb.swift`、`*.grpc.swift`),不看資料夾名。

| 代號 | 規則 id | 級別 | 抓什麼 | 已知漏與誤報 | 出處 |
|---|---|---|---|---|---|
| SGS-1 | `sw-empty-catch` | 接閘 | 接住一切(沒寫型別也沒寫條件,只綁名字或底線的也算)、區塊全空的 catch,而且 do 裡有會傳到它的 `try` 或 `for try await` | 漏:內層 do 沒接完的錯誤漏到外層空 catch;名字叫 sleep 的自訂函式丟的別種錯誤;註解寫在 catch 與大括號之間的(當成有說明);區塊只有一行空話註解。誤報:前面的 catch 已處理取消以外的全部錯誤、最後留空 catch 接取消(寫一行註解就放過) | Checkstyle https://checkstyle.org/checks/blocks/emptycatchblock.html ;Dart https://dart.dev/tools/linter-rules/empty_catches ;樣本外 49 處,1 處誤報 |
| SGS-2 | `sw-observedobject-owned` | 接閘 | `@ObservedObject` 屬性的初值直接呼叫一個裸的大寫開頭名字 | 漏:`VM<Int>()`、`Outer.VM()`、`VM.init()`、`.init()`、有參數又帶尾隨閉包、在 init 裡用 `ObservedObject(wrappedValue:)` 建的。誤報:大寫開頭的函式回傳共用物件(沒遇過) | https://developer.apple.com/documentation/swiftui/observedobject ;規則寫定後量到 10 處,全對 |
| SGS-3 | `sw-sleep-swallows-cancel` | 停放 | `while true` 裡用 `try?` 接 `Task.sleep`,迴圈裡沒看取消 | 漏:其他時鐘的 sleep、`repeat` 迴圈。樣本不到 10 處 | https://developer.apple.com/documentation/swift/task/sleep(for:tolerance:clock:) |
| SGS-4 | `sw-timer-strong-self` | 停放 | `repeats: true` 的 `Timer` 閉包用到 `self` 又沒有抓取清單 | 漏:閉包裡省略 `self.` 的呼叫。誤報:外層物件本來就跟 App 同壽命。樣本不到 10 處 | https://developer.apple.com/documentation/foundation/timer |
| SGS-5 | `sw-suppress-no-reason` | 接閘 | `//` 註解裡的 `swiftlint:disable`(含 `:next`、`:this`、`:previous`)後面沒有用「空格減號空格」接理由;`@diagnose(…, as: ignored)` 沒有 `reason:` 或是空的 | 漏:設定檔或編譯參數裡整個專案關掉的;關閉指令與規則名之間是空格後面再接 tab;理由是空話。誤報:規則名打錯、其實沒關到任何告警的也報;`reason` 整段都用 `\u{…}` 字元編號寫的也報。`/* */` 與 `///` 裡的不報,因為 SwiftLint 不認 | https://realm.github.io/SwiftLint/superfluous_disable_command.html ;https://github.com/swiftlang/swift-evolution/blob/main/proposals/0522-source-warning-control.md ;20 個開源 App 的舊碼報 978 處,寫了理由的 1 處 |

## 選擇點表

改動選擇點的 Swift 壞法來源([[Projects/iOS改動選擇點_計劃]]):每列一個語法節點(`configs/ast-grep/swift-choice/rules-choice/` 裡 id 等於列號的規則)對應一組機械壞法。`lumos choice-points` 讀這張表與下一張〈乾節點規則〉,改到的每一行最多挑一個壞法。列號只往後加、不重用。

跟 Kotlin、C# 兩張不同的地方:

- Swift 的語法樹把優先順序剖反(`a > 0 && b` 剖成 `a > (0 && b)`),所以換運算子時只換記號,兩邊的字一個都不動;`!=`、`!==` 兩邊沒空白時補空白(不補會被讀成 `x!` 接 `=y`)。
- 只有 SW-22 要搬動左邊的字:左邊不是單一記號、或含可選鏈(`?.`、`?[`、`?(`)時包括號;左右任一邊頂層有更鬆的運算子就不產生。
- 「運算元是字串」對 Swift 也包含陣列字面值與 `#"…"#`;「運算元有 null 字面值」看的是 `nil`。右邊是變數時看不出型別,編不過就記成「壞法編不過」交人處置。
- 不收:`prefix`↔`suffix`(14 個有 13 個編不過)、`contains`↔`allSatisfy`(14 個有 12 個編不過)。

| 列號 | 類別 | ast-grep 規則 | 錨點 | 候選壞法 | 型別前提 | 需補的 import | 對應決策表 | 為什麼行為不同 | 出處 |
|---|---|---|---|---|---|---|---|---|---|
| SW-1 | ROR | `ror.yml` `$A > $B` | 運算子 | `$A >= $B`、`$A < $B`、`$A <= $B` | (無) | (無) | — | 比較的方向或邊界換了,大於、小於、等於的那一側結果不同 | 論文〈Practical Mutation Testing at Scale〉https://arxiv.org/pdf/2102.11378 表 1 ROR;計劃〈實測〉(2026-12-24 五個真實套件逐個換上去編譯) |
| SW-2 | ROR | `ror.yml` `$A < $B` | 運算子 | `$A <= $B`、`$A > $B`、`$A >= $B` | (無) | (無) | — | 比較的方向或邊界換了,大於、小於、等於的那一側結果不同 | 論文〈Practical Mutation Testing at Scale〉https://arxiv.org/pdf/2102.11378 表 1 ROR;計劃〈實測〉(2026-12-24 五個真實套件逐個換上去編譯) |
| SW-3 | ROR | `ror.yml` `$A >= $B` | 運算子 | `$A > $B`、`$A < $B`、`$A <= $B` | (無) | (無) | — | 比較的方向或邊界換了,大於、小於、等於的那一側結果不同 | 論文〈Practical Mutation Testing at Scale〉https://arxiv.org/pdf/2102.11378 表 1 ROR;計劃〈實測〉(2026-12-24 五個真實套件逐個換上去編譯) |
| SW-4 | ROR | `ror.yml` `$A <= $B` | 運算子 | `$A < $B`、`$A > $B`、`$A >= $B` | (無) | (無) | — | 比較的方向或邊界換了,大於、小於、等於的那一側結果不同 | 論文〈Practical Mutation Testing at Scale〉https://arxiv.org/pdf/2102.11378 表 1 ROR;計劃〈實測〉(2026-12-24 五個真實套件逐個換上去編譯) |
| SW-5 | ROR | `ror.yml` `$A == $B` | 運算子 | `$A != $B` | (無) | (無) | — | 相等與不相等對調,判斷結果整個反過來 | 論文〈Practical Mutation Testing at Scale〉https://arxiv.org/pdf/2102.11378 附錄 A.1.23;計劃〈實測〉(2026-12-24 五個真實套件逐個換上去編譯) |
| SW-6 | ROR | `ror.yml` `$A != $B` | 運算子 | `$A == $B` | (無) | (無) | — | 相等與不相等對調,判斷結果整個反過來 | 論文〈Practical Mutation Testing at Scale〉https://arxiv.org/pdf/2102.11378 附錄 A.1.23;計劃〈實測〉(2026-12-24 五個真實套件逐個換上去編譯) |
| SW-7 | ROR | `ror.yml` `$A === $B` | 運算子 | `$A !== $B` | (無) | (無) | — | 是不是同一個物件的判斷反過來 | https://docs.swift.org/swift-book/documentation/the-swift-programming-language/basicoperators/ (Identity Operators);計劃〈實測〉(2026-12-24 五個真實套件逐個換上去編譯) |
| SW-8 | ROR | `ror.yml` `$A !== $B` | 運算子 | `$A === $B` | (無) | (無) | — | 是不是同一個物件的判斷反過來 | https://docs.swift.org/swift-book/documentation/the-swift-programming-language/basicoperators/ (Identity Operators);計劃〈實測〉(2026-12-24 五個真實套件逐個換上去編譯) |
| SW-9 | ROR | `ror.yml` `$A..<$B` | 運算子 | `$A...$B` | (無) | (無) | — | 多包含上界那一個(多跑一次、多取一筆,或超出陣列) | https://docs.swift.org/swift-book/documentation/the-swift-programming-language/basicoperators/ (Range Operators);計劃〈實測〉(2026-12-24 五個真實套件逐個換上去編譯) |
| SW-10 | ROR | `ror.yml` `$A...$B` | 運算子 | `$A..<$B` | (無) | (無) | — | 少了上界那一個(少跑一次、少取一筆) | https://docs.swift.org/swift-book/documentation/the-swift-programming-language/basicoperators/ (Range Operators);計劃〈實測〉(2026-12-24 五個真實套件逐個換上去編譯) |
| SW-11 | LCR | `lcr.yml` `$A && $B` | 運算子 | `$A \|\| $B` | (無) | (無) | — | 兩個條件都要成立變成一個成立就行 | 論文〈Practical Mutation Testing at Scale〉https://arxiv.org/pdf/2102.11378 表 1 LCR;計劃〈實測〉(2026-12-24 五個真實套件逐個換上去編譯) |
| SW-12 | LCR | `lcr.yml` `$A \|\| $B` | 運算子 | `$A && $B` | (無) | (無) | — | 一個條件成立就行變成兩個都要成立 | 論文〈Practical Mutation Testing at Scale〉https://arxiv.org/pdf/2102.11378 表 1 LCR;計劃〈實測〉(2026-12-24 五個真實套件逐個換上去編譯) |
| SW-13 | UOI | `uoi.yml` `!$B` | 運算子 | `$B` | (無) | (無) | — | 拿掉否定,條件整個反過來 | 論文〈Practical Mutation Testing at Scale〉https://arxiv.org/pdf/2102.11378 表 1 UOI;計劃〈實測〉(2026-12-24 五個真實套件逐個換上去編譯) |
| SW-14 | UOI | `uoi.yml` `if`、`guard` 裡單獨一段的名字、屬性或呼叫 | 運算元起始 | `!$A` | (無) | (無) | — | 成立時才做的事變成不成立時才做 | 論文〈Practical Mutation Testing at Scale〉https://arxiv.org/pdf/2102.11378 表 1 UOI;計劃〈實測〉(2026-12-24 五個真實套件逐個換上去編譯) |
| SW-15 | AOR | `aor.yml` `$A + $B` | 運算子 | `$A - $B` | 運算元是字串 | (無) | — | 算出來的數值不同 | 論文〈Practical Mutation Testing at Scale〉https://arxiv.org/pdf/2102.11378 表 1 AOR;計劃〈實測〉(2026-12-24 五個真實套件逐個換上去編譯) |
| SW-16 | AOR | `aor.yml` `$A - $B` | 運算子 | `$A + $B` | 運算元是字串 | (無) | — | 算出來的數值不同 | 論文〈Practical Mutation Testing at Scale〉https://arxiv.org/pdf/2102.11378 表 1 AOR;計劃〈實測〉(2026-12-24 五個真實套件逐個換上去編譯) |
| SW-17 | AOR | `aor.yml` `$A * $B` | 運算子 | `$A / $B` | 運算元是字串 | (無) | — | 算出來的數值不同 | 論文〈Practical Mutation Testing at Scale〉https://arxiv.org/pdf/2102.11378 表 1 AOR;計劃〈實測〉(2026-12-24 五個真實套件逐個換上去編譯) |
| SW-18 | AOR | `aor.yml` `$A / $B` | 運算子 | `$A * $B` | 運算元是字串 | (無) | — | 算出來的數值不同 | 論文〈Practical Mutation Testing at Scale〉https://arxiv.org/pdf/2102.11378 表 1 AOR;計劃〈實測〉(2026-12-24 五個真實套件逐個換上去編譯) |
| SW-19 | AOR | `aor.yml` `$A % $B` | 運算子 | `$A / $B` | 運算元是字串 | (無) | — | 算出來的數值不同 | 論文〈Practical Mutation Testing at Scale〉https://arxiv.org/pdf/2102.11378 表 1 AOR;編譯沒量到(那五個套件沒有用到 `%`) |
| SW-20 | AOR | `aor.yml` `$A += $B` | 運算子 | `$A -= $B` | 運算元是字串 | (無) | — | 累加變累減(或反過來);名字出現在迴圈條件裡的游標不收,方向反了迴圈不會停 | 論文〈Practical Mutation Testing at Scale〉https://arxiv.org/pdf/2102.11378 表 1 AOR;計劃〈實測〉(2026-12-24 五個真實套件逐個換上去編譯) |
| SW-21 | AOR | `aor.yml` `$A -= $B` | 運算子 | `$A += $B` | 運算元是字串 | (無) | — | 累加變累減(或反過來);名字出現在迴圈條件裡的游標不收,方向反了迴圈不會停 | 論文〈Practical Mutation Testing at Scale〉https://arxiv.org/pdf/2102.11378 表 1 AOR;計劃〈實測〉(2026-12-24 五個真實套件逐個換上去編譯) |
| SW-22 | NUL | `nul.yml` `$A ?? $B` | 運算子 | `$A!` | 運算元有 null 字面值 | (無) | — | 是 nil 時從用預設值變成當掉;左邊不是可空的寫法(例 `try?` 以外的)編不過,記成壞法編不過 | https://docs.swift.org/swift-book/documentation/the-swift-programming-language/basicoperators/ (Nil-Coalescing Operator);計劃〈實測〉(2026-12-24 五個真實套件逐個換上去編譯) |
| SW-23 | SBR | `sbr.yml` 大括號裡整句是呼叫(含 `try`、`await` 開頭),而且不是唯一一句;`self.init(…)` 與鏈接在 `#if` 裡的不收 | 陳述起始 | (刪掉) | (無) | (無) | — | 少做一件事(呼叫的副作用不見了) | 論文〈Practical Mutation Testing at Scale〉https://arxiv.org/pdf/2102.11378 表 1 SBR;Muter 的刪副作用 https://github.com/muter-mutation-testing/muter ;計劃〈實測〉(2026-12-24 五個真實套件逐個換上去編譯) |
| SW-24 | API | `api.yml` 成員名 `first` | 方法名 | `last` | (無) | (無) | — | 取到頭一個變成最後一個 | https://developer.apple.com/documentation/swift/array/first ;計劃〈實測〉(2026-12-24 五個真實套件逐個換上去編譯) |
| SW-25 | API | `api.yml` 成員名 `last` | 方法名 | `first` | (無) | (無) | — | 取到最後一個變成頭一個 | https://developer.apple.com/documentation/swift/array/last ;計劃〈實測〉(2026-12-24 五個真實套件逐個換上去編譯) |
| SW-26 | API | `api.yml` 成員名 `hasPrefix` | 方法名 | `hasSuffix` | (無) | (無) | — | 看開頭變成看結尾 | https://developer.apple.com/documentation/swift/string/hasprefix(_:) ;計劃〈實測〉(2026-12-24 五個真實套件逐個換上去編譯) |
| SW-27 | API | `api.yml` 成員名 `hasSuffix` | 方法名 | `hasPrefix` | (無) | (無) | — | 看結尾變成看開頭 | https://developer.apple.com/documentation/swift/string/hassuffix(_:) ;計劃〈實測〉(2026-12-24 五個真實套件逐個換上去編譯) |
| SW-28 | API | `api.yml` 成員名 `dropFirst` | 方法名 | `dropLast` | (無) | (無) | — | 丟掉開頭變成丟掉結尾 | https://developer.apple.com/documentation/swift/array/dropfirst(_:) ;計劃〈實測〉(2026-12-24 五個真實套件逐個換上去編譯) |
| SW-29 | API | `api.yml` 成員名 `dropLast` | 方法名 | `dropFirst` | (無) | (無) | — | 丟掉結尾變成丟掉開頭 | https://developer.apple.com/documentation/swift/array/droplast(_:) ;計劃〈實測〉(2026-12-24 五個真實套件逐個換上去編譯) |
| SW-30 | API | `api.yml` 成員名 `min` | 方法名 | `max` | (無) | (無) | — | 取小的變成取大的 | https://developer.apple.com/documentation/swift/min(_:_:) ;計劃〈實測〉(2026-12-24 五個真實套件逐個換上去編譯) |
| SW-31 | API | `api.yml` 成員名 `max` | 方法名 | `min` | (無) | (無) | — | 取大的變成取小的 | https://developer.apple.com/documentation/swift/max(_:_:) ;計劃〈實測〉(2026-12-24 五個真實套件逐個換上去編譯) |
| SW-32 | API | `api.yml` 成員名 `lowercased` | 方法名 | `uppercased` | (無) | (無) | — | 轉小寫變成轉大寫 | https://developer.apple.com/documentation/swift/string/lowercased() ;計劃〈實測〉(2026-12-24 五個真實套件逐個換上去編譯) |
| SW-33 | API | `api.yml` 成員名 `uppercased` | 方法名 | `lowercased` | (無) | (無) | — | 轉大寫變成轉小寫 | https://developer.apple.com/documentation/swift/string/uppercased() ;計劃〈實測〉(2026-12-24 五個真實套件逐個換上去編譯) |

## 乾節點規則

命中的範圍內不產生壞法。

| 列號 | ast-grep 規則 | 乾的範圍 | 論文對應節 | 為什麼沒用 | 加入日期與依據 |
|---|---|---|---|---|---|
| SA-1 | `arid.yml` `print`、`debugPrint`、`dump`、`NSLog`、`os_log`,以及 `logger`、`log`(可帶底線、`self.`、大寫開頭)的方法呼叫 | 整個呼叫 | A.1.1 | 記錄給開發者看,換掉不代表功能需求少了 | 2026-12-24 第一批 |
| SA-2 | `arid.yml` `assert`、`assertionFailure`、`precondition`、`preconditionFailure`、`fatalError` | 整個呼叫 | A.1.5 | 給開發者的防呆 | 2026-12-24 第一批 |
| SA-3 | `arid.yml` `Task.sleep(…)` | 整個呼叫 | A.1.4 | 等多久多半測不到,換了只會讓測試變慢 | 2026-12-24 第一批 |
| SA-4 | `arid.yml` `==` 與 `hash(into:)` 的宣告 | 整個函式 | 論文沒有對應節(Swift 特有) | 樣板碼,多半照欄位逐一比 | 2026-12-24 第一批 |
| SA-5 | `arid.yml` `description` 與 `debugDescription` 的宣告 | 整個屬性 | 論文沒有對應節(Swift 特有) | 除錯時看的文字 | 2026-12-24 第一批 |
| SA-6 | `arid.yml` `#Preview` 與遵循 `PreviewProvider` 的型別 | 整段 | 論文沒有對應節(Swift 特有) | 只在 Xcode 預覽時跑,不進產品 | 2026-12-24 第一批 |
