severity: major

實驗用原型規則、ast-grep 0.51.2,編譯行為用本機 `swiftc -typecheck`,沒有開模擬器。我自己的臨時目錄已刪。CI 釘的是 0.51.1,這個版本我沒驗。

## 逐節

- **白話、需求原話、為什麼、PRIOR-ART、RETIRE-IF**:已讀,無 finding。
- **實測**:表格數字我沒有場地可重量,照單收。端到端那段跟「逐檔宣告推送前也會跑」一致,該事實影響 F9。
- **範圍 1**:F5。「樣本排除副檔名只列到 Kotlin 與 C#」查證屬實(`_RULEPACK_SAMPLE_RE`、`.lumos/config.json`)。
- **範圍 2**:F7。兩支既有測試寫死「恰一份」屬實。
- **範圍 3**:F8、F9。
- **範圍 4、不做、依據來源、回退、審計修正紀錄**:已讀,無 finding。
- **驗收條款與預期值表**:F1、F2、F4、F5、F6。
- **實務隱患**:F3。

## F1 三種「接住一切又全空」的寫法不報,被擋後改一個字就能過
severity: major
blocking: 是,判準:違反 S2 字面,而且是接閘規則的現成繞法。

引句:「當 Swift 程式有一個沒寫型別也沒寫條件、區塊裡連註解都沒有的 catch」

- 實跑結果:`catch _ {}`、`catch(_) {}`、`catch let error {}` 三種都是 0 筆。
- 三者都沒寫型別、沒寫條件、區塊全空。原因是原型的 `regex: '^catch\s*\{\s*\}$'` 只認裸 `catch`。
- 失敗場景:AI 在回合結束被擋,把 `catch {}` 改成 `catch let error {}`,閘就放行,錯誤照樣被吞。
- 建議:S2 與預期值表把這三形列為必報。

## F2 錯誤根本到不了那個 catch,照樣被擋
severity: major
blocking: 是,判準:接閘規則冤枉合理寫法,而且跟「只有 Task.sleep 不報」的理由自相矛盾。

引句:「而且它的 do 裡面有 Task.sleep 以外的 try」

實跑下列寫法全部被報:

- `do { try await Task.sleep(for: .seconds(1)); let x = try? await load() } catch {}`:`try?` 不會丟到外層,外層只剩取消。
- `do { try? f() } catch {}` 與 `do { try! f() } catch {}`:catch 永遠到不了,swiftc 只給 unreachable 警告。
- 巢狀 do:`do { do { try a() } catch { print(error) } } catch {}`,內層已經處理完。
- `do { let t = Task { try await g() }; await x(t) } catch {}`:`try` 在另一個 Task 的閉包裡。
- `withTaskGroup` 的 `addTask { try await g() }`:同上。

建議:S2 要寫明只算「會傳到這個 catch 的 try」,至少排除 `try?`、`try!`、閉包內、以及已被內層窮盡 catch 接住的,並各放一支好例。做不到的部分列為已知誤報。

另外,`Task<Never, Never>.sleep`、`_Concurrency.Task.sleep`、`clock.sleep`、`ContinuousClock().sleep` 也都被當成「Task.sleep 以外的 try」。它們同樣只丟取消。

## F3 文件要教的改法在非 throwing 函式裡編不過
severity: major
blocking: 是,判準:閘的訊息與技能文件照這句寫,AI 照改就得到編譯錯誤。

引句:「改寫成 `catch is CancellationError {}` 就不報,訊息與技能文件要講。」

實測,下面這段正是投稿描述的冤枉形狀:

```swift
do { try g() }
catch where !(error is CancellationError) { print(error) }
catch is CancellationError {}
```

放在非 throwing 函式裡,swiftc 報錯:`errors thrown from here are not handled because the enclosing catch is not exhaustive`。

- 編譯器推不出 `where` 子句或 `Task.sleep` 只剩取消,所以單獨一個 `catch is CancellationError {}` 不算窮盡。
- SwiftUI 的 `.task {}` 與多數按鈕動作都在非 throwing 環境。
- 在 `Task {}` 裡雖然編得過,但錯誤改成往外丟給沒人看的 Task,行為變了。

建議改法寫成在最後的 catch 區塊裡放一行註解說明(S2 本來就放過),或 `catch { /* 只剩取消 */ }`。

## F4 `for try await` 整類漏抓
severity: major
blocking: 是,判準:S2 說 do 裡有 try 就要報,這是 Swift 串流消費的標準寫法。

引句:「do 裡面有 Task.sleep 以外的 try,系統應在接閘設定下報 sw-empty-catch」

- 實跑:`do { for try await x in stream { _ = x } } catch {}` 回 0 筆,swiftc 編得過。
- 原因:`for try await` 在文法裡不是 `try_expression`,原型只找這個節點。
- 影響:`URLSession.bytes`、`AsyncThrowingStream` 中途斷線被靜默吞掉。
- 建議:S2 加一列預期值,規則另認這個迴圈形狀。

## F5 略過清單只有空 catch 一條有測試守,原型已經漏了三條
severity: major
blocking: 是,判準:投稿宣稱有守衛,實際沒有,而且漂移已經發生,會讓接閘規則擋到測試檔。

引句:「這一包不帶它,略過清單由條款 S5 的測試守。」

- 原型裡只有 `sw-empty-catch` 的 ignores 有 `**/*.test.swift`。
- `sw-observedobject-owned`、`sw-sleep-swallows-cancel`、`sw-timer-strong-self` 都沒有。
- 實跑:在 `Tests/App/Sources/` 放 `A.test.swift`,observedobject 照報。
- S5 與預期值表的輸入是「四支各有一個空 catch」,所以照 S5 寫的測試全綠,漏洞照樣上線。
- 建議:S5 改成每條規則的壞例都放進四種檔名,或直接比對四支規則檔的 ignores 清單完全相同且等於範圍 1 的七項。

## F6 S3 字面涵蓋的幾種「直接建立」不報
severity: minor
blocking: 否,判準:只漏抓、不冤枉。

引句:「當 `@ObservedObject` 屬性的初值是直接呼叫大寫開頭的型別」

- 實跑不報:`VM<Int>()`、`Store<S, A>(initial: S())`、`Outer.Inner()`、`VM.init()`、`var vm: VM = .init()`。
- 最後一種在 SwiftUI 很常見。
- 建議:要嘛補進規則,要嘛在 S3 與〈不做〉寫明只認裸型別名。

## F7 逐檔宣告用 SwiftLint 的專案永遠看不到規則包提醒
severity: minor
blocking: 否,判準:只少一則提醒。

引句:「只看逐檔宣告有沒有 swift 鍵(整專案宣告有沒有不影響)。」

- `.lumos/lint.json` 寫 `{"swift": ["swiftlint …"]}` 時,規則包沒接,但 S7 不印。
- 這正是範圍 3 要修的同一種毛病(有鍵就當接了),方向相反。
- 這種宣告在既有測試裡就有(file: `scripts/test_lumos.py:127858`)。
- 建議:改成看有沒有命令指到 `configs/ast-grep/swift/`,或寫明接受這個缺口。

## F8 「ast-grep 命令」沒有定義
severity: minor
blocking: 否,判準:只影響提醒,但實作時要先定。

引句:「`.lumos/lint.json` 的 swift 鍵底下全是 ast-grep 命令時,不能當成 SwiftLint 接了。」

- 沒講怎麼判:第一個詞等於 `ast-grep`、`sg scan`、絕對路徑的 `ast-grep`、`npx`、前面帶環境變數。
- 照最直覺的「第一個詞是 ast-grep」實作,`/opt/homebrew/bin/ast-grep scan …` 或 `sg scan …` 會被當成別的工具,SwiftLint 提醒又消失。
- 沒講鍵值不是清單時怎麼辦。現在只做 `key in c`;新寫法要逐項看,`{"swift": 1}` 沒防型別就會讓健檢與 init 當掉。
- 建議:預期值表加「路徑版 ast-grep」與「值不是清單」兩列。

## F9 S8 那個狀態下,沿用的提醒文字是假的
severity: minor
blocking: 否,判準:只是文字不實。

引句:「`.lumos/lint.json` 的 swift 鍵底下全是 ast-grep 命令時,不能當成 SwiftLint 接了。」

- file: `scripts/lumos:44982` 的 `_SWIFT_LINT_WHY` 寫「推送前的新增告警閘看不到 Swift 告警」。
- 照範本接上規則包後,推送前看得到這包的 Swift 告警,缺的只是 SwiftLint。
- 建議:範圍 3 一併改成「看不到 SwiftLint 告警」。

## 風險類

| 類別 | 判斷 |
|---|---|
| 金流、個資、對外呼叫、不可逆 | 沒碰,只加規則檔、提醒與文件 |
| 自動執行命令 | 範本命令會在回合結束自動跑,走既有的 `_lint_wt_allow` 白名單,白名單沒改 |
| 守衛面 | 有:多兩條會擋的規則,誤擋見 F2、F5,繞過與漏抓見 F1、F4 |
| 併發 | 沒碰 |
| 健檢與 init 穩定性 | F8 的型別防護 |
| 外部工具版本 | 實測用 0.51.2、CI 釘 0.51.1,Swift 文法是否一致沒驗 |

## 固定席節點

- **回合結束寫法檢查**:不影響。判定與擋下的程式不改,只是 `swift` 鍵多了可跑的命令。
- **kotlin規則包**:不影響,前提是抽出算路徑的函式後範本逐字不變(S9 有守),樣本排除保留 `.kt`、`.kts`。
- **csharp規則包**:不影響。共用自檢不改,樣本排除只是多加 `.swift`。
- **lint-declaration-health**:格式校驗合約不改。健檢 F 段多一則提醒,風險是 F8 的非清單值。
- **lumos-cli-lifecycle(落點)**:`init` 共用 `_swift_lint_unwired`,只接規則包的專案之後跑 `init` 會印 SwiftLint 沒接,符合意圖。
- **swift規則包(落點)**:目前不存在,照範圍 4 新開是合理的。

## 相關路徑

- `/Users/enzo/harness/lumos-ios-l1/governance/review-reports/iOS規則包接回合結束檢查/r1-snapshot.md`
- `/private/tmp/claude-501/s/775841488459/scratchpad/proto-swift-pack/`(原型規則,沒有改動)

總結:最嚴重等級 major,blocking 5 條(F1 到 F5),另有 4 條 minor。
