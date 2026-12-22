severity: major

**審查範圍**:spec 逐節讀完。程式假設用原型規則檔實跑(ast-grep 0.51.2),`lint-new --worktree` 在臨時 repo 走過端到端。工具鏈是複製到含空白、中文、括號的路徑,且在家目錄之外。沒有開模擬器,臨時目錄已刪。

## F1 `catch _ {}` 與 `catch let error {}` 這兩種空 catch 完全抓不到
severity: major
blocking: 是。S2 明寫的行為在原型上不成立,預期值表也沒有這兩列,照表寫測試會全綠。

引句:「當 Swift 程式有一個沒寫型別也沒寫條件、區塊裡連註解都沒有的 catch」

- **實跑**:`do { try f() } catch _ {}`、`catch let error {}`、`catch let e {}` 都是 0 筆,只有 `catch {}` 命中。
- **原因**:原型的正則是 `^catch\s*\{\s*\}$`,不容許任何綁定。
- **影響**:三種寫法都沒寫型別也沒寫條件,照 S2 必須報。擋下 `catch {}` 之後,AI 改成 `catch _ {}` 就過關,錯誤照樣被吞。
- **建議**:預期值表補 `catch _`、`catch let x`、`catch var x` 三列,判法改成容許無型別的綁定。

## F2 Pods 與建置目錄裡的第三方程式會被當成本回合新增而擋下
severity: major
blocking: 是。會擋在使用者沒寫的程式上,spec 的略過清單、實務隱患、不做三節都沒提。

引句:「每條都不看測試檔與產生碼,只用檔名判」

- **實跑**:放入未追蹤且未被忽略的 `Pods/Lib/P.swift` 與 `.build/checkouts/x/B.swift`,各含一個空 catch。`lint-new --worktree` 兩支都回 blocked。
- **情境**:很多 CocoaPods 專案把 `Pods/` 提交進版控。這回合 `pod update` 或加一個小 pod(不超過 50 支檔),第三方的空 catch 就變成新增告警,AI 會被叫去改 vendored 程式。
- **超過 50 支時**:整回合直接不檢查(`_LINT_WT_MAX_FILES`),自己寫的 Swift 也一起漏掉。
- **現況不一致**:健檢數副檔名時早就略過 Pods、.build、DerivedData(file: `scripts/lumos:45244`),閘這一側沒有。C# 那包把靠 `.gitignore` 寫成先決條件,Swift 這篇沒寫。
- **建議**:至少在實務隱患與技能文件寫明先決條件和放行法。要用規則 `ignores` 排資料夾的話,會撞到 spec 自己講的絕對路徑問題,需要先裁。

## F3 「指到新加的那一行」做不到:閘可能指到舊的那個空 catch
severity: major
blocking: 是。S6 的預期值對一般輸入不成立,而 spec 又聲明不改閘。

引句:「狀態 blocked、新增恰 1 條 sw-empty-catch,指到新加的那一行」

- **實跑**:已提交檔只有 `old()`,內含空 catch。這回合在它**上方**加 `new()`,新的空 catch 在第 2 行。閘回報 `A.swift:5`,也就是舊的那一個。新函式加在下方時才指對。
- **原因**:空 catch 的命中文字幾乎都是 `catch {}`,比對改動前後時分不出哪一個是新的。
- **影響**:AI 照行號去修舊的那個,命中數就打平、閘放行,本回合新寫的吞錯誤留了下來。S6 的測試如果用「附加在後面」來寫,永遠看不到這件事。
- **建議**:預期值改成只保證「恰 1 條、行號是同文字命中之一」,並在訊息與技能文件講明;或另開一篇修閘的歸屬判法。

## F4 略過清單實際沒被守住,原型已經漏了一項
severity: major
blocking: 是。spec 指定的守衛蓋不到它宣稱的範圍,缺陷現在就存在。

引句:「略過清單由條款 S5 的測試守。」

- **S5 只驗一部分**:預期值只用空 catch,且只有 `ATests.swift`、`A.test.swift`、`A.generated.swift` 三種檔名。清單有七種、規則有四條,`*Test.swift`、`*TestCase.swift`、`*.pb.swift`、`*.grpc.swift` 與另外三條規則都沒人測。
- **原型實證**:`sw-observedobject-owned` 與兩條停放規則的 `ignores` 沒有 `**/*.test.swift`。把 `@ObservedObject var vm = VM()` 放進 `A.test.swift` 照樣報。這種原型照抄進 repo,S5 是綠的。
- **建議**:S5 改成四條規則乘七種檔名的矩陣,或讓共用自檢的略過清單檢查能指定 Swift 清單。

## F5 S3 說的「直接呼叫大寫開頭的型別」有幾種常見寫法沒抓到
severity: minor
blocking: 否。只是漏報,不會冤枉人,但應列進已知抓不到。

引句:「當 `@ObservedObject` 屬性的初值是直接呼叫大寫開頭的型別」

- **實跑 0 筆**:`VM<Int>()`、`Foo.VM()`(巢狀型別)、`VM(a: 1) { x() }`(有參數又帶尾隨閉包)、`VM.init()`、`= .init()`、`init` 裡的 `ObservedObject(wrappedValue: VM())`。
- **有抓到**:多行參數、屬性標記單獨一行、`VM { x() }`、UTF-8 BOM。

## F6 「ast-grep 命令」沒有定義
severity: minor
blocking: 否。只影響一則不計問題數的提醒。

引句:「`.lumos/lint.json` 的 swift 鍵底下全是 ast-grep 命令時,不能當成 SwiftLint 接了」

`sg scan …`、`/opt/homebrew/bin/ast-grep …`、`ast-grep … && swiftlint …` 算哪一邊沒寫。用第一個詞判的話,前兩種會讓 SwiftLint 提醒消失,第三種會誤印。建議寫明判法,例如「命令裡沒有 swiftlint 這個詞就不算接了」。

## 逐節結果
- **白話、需求原話、為什麼、PRIOR-ART、回退、依據來源**:已讀,無 finding。
- **實測**:開源 App 的數字沒有重跑。
- **範圍**:見 F2、F4、F6。`_RULEPACK_SAMPLE_RE` 確實沒含 `.swift`。補的時候不能加進 `_CHOICE_LANGS`,直接加字面副檔名即可,且仍要維持只有一份定義。
- **驗收條款與預期值表**:見 F1、F3、F4、F5。S1、S4、S7、S8、S9 沒有實跑,因為樣本與健檢的新程式還不存在。
- **不做、實務隱患**:見 F2。

## 其他邊界實跑(沒問題的部分)
- CRLF 有擋下。
- catch 內或 do 內含 `#if` 時,判定合理。
- 語法壞掉的檔,壞掉位置前後完好的 catch 仍抓得到,沒看到誤報。
- 空檔 0 筆。
- 專案與工具鏈路徑含空白、中文、括號時,範本形狀過得了白名單,`lint-new --worktree` 真的擋下。`$HOME/` 開頭的那一支只讀了程式,沒實跑。
- 設定檔不存在時回 env-unavailable(沒檢查到),符合隱患與回退兩節的說法。
- 1.9 萬個函式的大檔掃描 0.34 秒。

## 風險類逐類
- **金流、個資、登入權限**:不碰。
- **對外呼叫**:不碰,ast-grep 只在本機跑。
- **自動執行命令**:沿用寫死的白名單,沒有放寬。
- **不可逆**:不寫使用者的檔,可用 revert 回退。
- **守衛面**:新增兩條會擋人的規則,風險是漏擋(F1)、錯擋第三方程式(F2)、指錯位置(F3)。
- **併發與效能**:一般大小沒問題。
- **相容**:工具鏈版本落後時自動放行,spec 已寫明。

## 固定席節點
- **Systems/回合結束寫法檢查**:不破壞。它的 RULE 是只准白名單形狀、宣告檔要已提交且乾淨,本設計的範本符合。F3 是同一道閘的既有行為。
- **Systems/kotlin規則包**:不破壞。共用函式抽取由 S9 守著,誤報降級規則沒動。
- **Systems/csharp規則包**:不破壞。共用自檢只走參數模式,C# 的 `--require-ignores` 清單沒動;Swift 不帶它,缺口見 F4。
- **Systems/lint-declaration-health**:不破壞。提醒不計問題數、不動佔位符替換,`lint-check` 的兩層對帳不受影響。

最嚴重等級是 major;blocking 共 4 條(F1–F4),另有 2 條 minor(F5、F6)。
