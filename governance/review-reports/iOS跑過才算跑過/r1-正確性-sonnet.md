severity: major

交叉引用已核對:`Projects/iOS平移總路線_計劃`、三個 Systems 節點都存在。我在 Xcode 27.3 / Swift 6.4.4 自造套件實跑 `swift test`。實驗目錄已刪。內容、嚴重度、條數都沒改,只在每條 finding 底下補了引句行。

## Finding 1
severity: major
blocking: 是。實作者照〈依據來源〉末列「結尾收()或行尾」寫,指令對 Swift Testing 的測試完全對不到,初始化會產出廢指令。
引句:「系統應給不開模擬器、帶 {method} 佔位的 swift test 指令」
- 段落:〈依據來源〉第四列「純套件的單支篩選寫法」、〈驗收條款〉S6、〈預期值表〉S6。
- 問題:spec 沒寫出實際的篩選字串。〈依據來源〉的描述是「結尾收()或行尾兩種」,最直接的寫法是 `{method}\(\)$|{method}$`。
- 驗證:這個寫法對 Swift Testing 的測試全部對不到。
  - `swift test --filter 'okOne\(\)$|okOne$'` 印 `warning: No matching test cases were run`,結束碼 0。
  - `okOne\(\)$` 單用、`okOne$` 單用、`S/inSuite\(\)$` 都對不到。
  - `$` 錨只對 XCTest 的 `testOk$` 有效。
  - 實際可用的是行尾不加 `$`:`okOne\(\)|okOne$` 對到 1 支。
- 後果:`swift test list` 列出的 Swift Testing 名字是 `CoreTests.okOne()`、`CoreTests.S/inSuite()`,以 `$` 結尾的篩選對它們全部失效。這份計劃的主要目的就是讓 Swift Testing 的測試被認得。
- 測試缺口:`t_swift_init_run_cmd_package_vs_xcode` 只檢查「以 `swift test ` 開頭、含 `{method}`、不含 Simulator」,抓不到上面這種錯。
- 左側比對:`okOne\(\)` 沒有左錨,`xxxokOne()` 也會被選中。spec 的「不連到名字更長的測試」只管右邊。
- 要補的:spec 必須寫死篩選字串,並讓測試對真實輸出格式驗證。
- file: `scripts/test_lumos.py:192881`(②只驗字首與 `{method}`)
- file: `scripts/lumos:44693`(`_init_run_cmd`,spec 沒給常數 `_SWIFT_PKG_SKELETON_RUN_CMD` 的內容)

## Finding 2
severity: major
blocking: 是。S6 的判準「根目錄有 Package.swift 且無 .xcodeproj」會把 iOS 專用套件改派到一條必定編譯失敗的指令,是退步。
引句:「純套件不開模擬器跑同一個小模組約 15 秒,開模擬器約 27 到 33 秒。」
- 段落:〈範圍〉3、S6、〈為什麼〉第三點(「純套件不開模擬器可跑」)。
- 問題:這個判準沒考慮 `platforms: [.iOS(...)]` 且依賴 UIKit 的套件。
- 驗證:自造 `Package.swift`(`platforms: [.iOS(.v17)]`,`import UIKit`),跑 `swift test --filter 'colorIsRed\(\)'`。輸出 `unable to resolve module dependency: 'UIKit'`、`error: Build failed`,測試一支都沒跑。
- 閘的處理:這種結果被當成「紅」。`_run_no_result` 只認 C# 與 Python 的「沒跑起來」,Swift 一律回 False。
  - file: `scripts/lumos:91117`(`_run_no_result` 內 `return False` 分支,看 `_bound_is_cs` 與 python/count_re 判斷處)
  - 規格閘會把它當成「新行為還沒做的紅」放行,這正是 eShopOnWeb 那類案例的 Swift 版。
- 比較:改版前這類專案拿到的是 xcodebuild 指令,雖然要自己填佔位,但不會錯跑。
- 要補的:要嘛 S6 加條件(Package.swift 宣告了非 macOS 平台就不給 `swift test`),要嘛把這個失敗模式寫進〈不做〉並附回頭條件。
- 現況:spec 的實務隱患與〈不做〉都沒提 iOS 專用套件。

## Finding 3
severity: minor
blocking: 否。與 XCTest 的天花板同級,不會做出壞系統,但 S1 的「有跑過」措辭比實際證力強。
引句:「不論通過或失敗,系統應判定有跑過的證據」
- 段落:S1、〈實務隱患〉最後一項。
- 問題:被跳過的 Swift Testing 測試也算進 N。
- 驗證:`@Test(.disabled("x")) func skipped()` 跑 `--filter skipped`,輸出 `➜ Test skipped() skipped: "x"` 加 `✔ Test run with 1 test in 0 suites passed`,結束碼 0。
- 後果:合約綁到被停用的測試,閘判「有證據」。
- 現況:spec 的天花板只提「刻意偽造」,沒提「合法跳過」。
- 建議:補進〈實務隱患〉並附回頭條件。

## Finding 4
severity: minor
blocking: 否。只影響輸出超過截斷上限時才有的邊角,且方向是保守(證不出)。
引句:「當測試輸出有一行是 Swift Testing 的總結行(行首只有符號與空白」
- 段落:S1、S3 的錨定描述「行首只有符號與空白」;〈實務隱患〉最後一項。
- 問題:同一條樣式還有第二個讀者 `_kill_cap`(`_ran_evidence_re` 回傳),它逐行 `re.search`、不去色碼。
- 後果:行首若有色碼(`\x1b[32m✔\x1b[0m …`),「符號與空白」的錨對這個讀者不成立。測試 ⑩ 只驗 `_ran_evidence_check` 這條去色路徑。
  - 截斷時摘要行落在被砍的中段,又帶色碼,就留不住。
  - 實務上摘要行通常在尾巴,所以只是邊角。
- file: `scripts/lumos:34326`(`_kill_cap`)
- file: `scripts/lumos:91590`(`_ran_evidence_re(_prof)` 當 keep_re 的呼叫點)
- 建議:spec 要寫明兩個讀者共用一條字串。

## Finding 5
severity: minor
blocking: 否。只是 spec 與測試之間的缺口,實作者看測試就能補。
引句:「系統應判定沒有證據並給修法提示」
- 段落:S2。
- 問題:S2 只說「給修法提示」。測試 ⑪ 卻要求提示同時含 `-quiet` 與「Swift Testing」,spec 沒寫這個條件。
- 問題:測試 `t_swift_init_run_cmd_package_vs_xcode` 用到的 `_SWIFT_PKG_SKELETON_RUN_CMD` 這個名字,spec 沒定義。

## 各節結論
- 〈白話〉、〈需求原話〉、〈為什麼〉、〈回退〉:已讀,無 finding。
- S5 與略過清單:已讀,無 finding。
  - 擴充清單的做法正確。
  - `scripts/lumos:31239` 對絕對路徑的每一段比對,所以路徑中恰好有 `.build` 或 `DerivedData` 這類資料夾名的 repo 會整個被略過。這跟既有 `build` 同型,場景太窄,不列。
- S3、S4 的行首錨定:已讀,無 finding。實測 `swift test` 的總結行確實獨占一行,測試自己的 stdout 不會黏在它前面;無換行的 `print` 出現在總結行之後。

## 實務隱患鏡頭
- **假證據(沒跑被當成跑過):** 見 Finding 3(跳過的測試)。S3 的行中字樣已擋;行首偽造與既有各家同一天花板。
- **跑過被當成沒跑:** 見 Finding 1(篩選寫法對不到,對 Swift Testing 全部失效,結果是 unproven)。
- **其他讀者:** 見 Finding 4。
- **篩選對不到或多對:** 見 Finding 1。
  - 帶參數的測試名 `param(x:)` 對不到,spec 已在〈不做〉承認。
  - 左側未錨會多對。
- **金流、對外、不可逆:** 無,純判讀與字串。

最嚴重 severity:major;blocking 共 2 條(Finding 1、2)。
