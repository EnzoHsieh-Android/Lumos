severity: major

整份已逐節讀完。S1 到 S7 條款句式與預期值表,以及 `_RAN_EVIDENCE`、`_ran_evidence_check`、`_walk_test_files`、`_init_run_cmd`、`_init_config_skeleton` 都對照過程式。計劃內部的交叉引用我只核了 `Systems/` 三個落點,都存在;`Projects/iOS平移總路線_計劃` 這個連結我沒核。實跑用的是自造的小 Swift 套件,在 Xcode 27.3 / Swift 6.4.4 上跑了 `swift test`,沒開模擬器。

## Finding 1
severity: major
blocking: 是。判準:實作者照 S6 會替 iOS-only 套件產出一條跑不起來的預設指令,而且閘還會把它當「紅」放行。

引句:「系統應給不開模擬器、帶 {method} 佔位的 swift test 指令」

- 段落:〈範圍〉3、S6、預期值表 S6、〈為什麼〉第三點。
- 問題:S6 只看「根目錄有 Package.swift、沒有 Xcode 專案檔」就給 `swift test`。`swift test` 是在 macOS 主機上建置。套件宣告 `platforms: [.iOS(...)]` 且 import UIKit/SwiftUI-iOS 時,建置直接失敗。實測 15 秒對 27 到 33 秒的依據只來自純邏輯模組。
- 佐證:自造 `Package.swift`(`platforms: [.iOS(.v17)]`、Core 裡 `import UIKit`)跑 `swift test --filter testA`,出 `unable to resolve module dependency: 'UIKit'` 與 `error: Build failed`。
- 後果:`_run_no_result` 只對 C# 和 python 或有 `count_re` 的格式判「跑不出結果」,Swift 判不出,建置失敗會被當成普通紅。規格閘會把「測試指令跑不起來」當成「新行為還沒做的紅」放行,跟 2026-12-08 eShopOnWeb 那件 Issue 是同一型。
- 建議:S6 加一個判準,例如讀 `platforms:` 只有 iOS 時退回 xcodebuild;或在〈不做〉明寫這是已知限制,並讓 `_run_no_result` 認得 Swift 的建置失敗。

file: `scripts/lumos:91077`(`_run_no_result` 的判斷分支,Swift 不在其中)

## Finding 2
severity: major
blocking: 是。判準:S6 沒定死篩選字串,測試也沒驗它,最容易寫錯的地方沒有東西會翻紅。

引句:「才能同時對到兩種框架且不連到名字更長的測試」

- 段落:〈依據來源〉第四列、S6、`t_swift_init_run_cmd_package_vs_xcode`。
- 問題:規格沒給 `_SWIFT_PKG_SKELETON_RUN_CMD` 的字面,「行尾」兩個字不夠清楚。測試只驗「`swift test` 開頭、含 `{method}`、不含 Simulator」,不驗篩選能不能對到。
- 佐證(實跑):
  - `--filter 'zeroIsFree\(\)$'`:Swift Testing 回 `No matching test cases were run`。
  - `--filter 'zeroIsFree$'`:同樣對不到。
  - `--filter 'zeroIsFree\(\)'`:對到 1 支。
  - `--filter 'zeroIsFree'`:連 `zeroIsFreeExtra` 一起對到 2 支。
  - `--filter 'testOld$'`:XCTest 對到。
  - `--filter 'zeroIsFree(\(\)|$)'`:Swift Testing 與 XCTest 都對到,而且不連到 `zeroIsFreeExtra`。
- 後果:只有「`()` 或 `$` 二選一的分組」寫對。照字面理解成 `{method}\(\)$` 或 `{method}$`,所有 Swift Testing 測試都會「對不到、沒證據」。這份計劃的測試不會抓到。
- 建議:把指令字面寫進規格,並在測試加一條斷言,例如那條篩選正規式對 `zeroIsFree()` 與 `testOld` 都對得上,對 `zeroIsFreeExtra()` 對不上。

file: `scripts/test_lumos.py:192876`(`t_swift_init_run_cmd_package_vs_xcode`)

## Finding 3
severity: minor
blocking: 否。判準:跟 XCTest 既有天花板一致,不改也不會做出壞系統。

引句:「且 N 至少是 1,不論通過或失敗,系統應判定有跑過的證據」

- 段落:S1、預期值表。
- 問題:被 `.disabled` 或 `.enabled(if: false)` 跳過的 Swift Testing 測試,總結行仍寫 `Test run with 1 test in 0 suites passed`,S1 判「有證據」。jest 樣式靠「passed 前面是數字、skipped 另算」分得出來,Swift 分不出。
- 佐證:`@Test(.disabled("x")) func off()` 篩選後輸出 `➜ Test off() skipped: "x"` 加 `✔ Test run with 1 test in 0 suites passed after 0.001 seconds.`
- 建議:在〈實務隱患〉補一句「跳過的測試也算跑過」,跟 XCTest 的 skipped 同一個天花板。

file: `scripts/lumos:90970`(`swift-xctest` 那列)

## Finding 4
severity: minor
blocking: 否。判準:只是說明與實況不符,不影響實作決定。

引句:「加兩個名字會讓它們全部不再進 .build 與 DerivedData」

- 段落:〈實務隱患〉第四項「共九個讀者」「全部不再進」。
- 問題:選擇點覆蓋掃描這個讀者把「`CODE_SKIP_DIRS` 減去 `_CHOICE_COV_SRC_SKIP`」的名字只在 `src` 以外才跳。新加的 `.build` 與 `DerivedData` 因此在 `src` 底下不會被跳。
- 佐證:`scripts/lumos:98556`。這個讀者只掃 .kt 與 .java,對 Swift 沒有實際影響。
- 建議:把「全部」改成「除選擇點覆蓋掃描的 `src` 內部」。

file: `scripts/lumos:98556`

## 逐項隱患鏡頭
- **效能**:無。新樣式只要錨在行首,就是線性的。我量過 `(?:^|(?<=\n))[^\w\n]*Test run with [1-9]\d* tests?\b`:
  - 1MB 單行符號:0.031 秒。
  - 30 萬行:0.039 秒。
  - 5 萬行 CRLF 總結行:0.031 秒。
  - 100 萬個 tab 加一個 x:0.028 秒。
  - 前提是不要拿掉行首錨,也不要把 `_RAN_EVIDENCE_PREFIX` 那段原樣搬來。搬來的話,`note: Test run with 5 tests` 這種行會被工作區前綴規則吃進去,S3 就破功。
- **總結行變體**:
  - 已覆蓋:單數 `1 test`、複數、`in 0 suites`、通過與失敗。
  - 實測到規格沒提的:帶已知問題的總結行是 `━ Test run with 5 tests in 1 suite passed after ... with 1 known issue.`,符號是 `━` 不是 ✔ 或 ✘。只要樣式用「非文字符號」而不是列舉 ✔ 和 ✘ 就沒事,這點建議寫進規格。
  - 參數化測試算 1 支(`--filter` 的 `param\(x:\)` 對到 1 支)。
  - XCTest-only 的篩選不印 Swift Testing 總結行。
  - `swift test --quiet` 仍印總結行,所以修法提示的 `-quiet` 只對 xcodebuild 成立。
  - 同一輸出多段總結行:任一段 N≥1 就算有,沒問題。
  - CRLF:行尾 `\r` 被 `[^\S\n]` 吃掉,沒問題。
- **逐行讀者**:`_kill_cap` 對被砍掉的中段逐行用同一條樣式比對,而且不去色碼。測試 ⑩ 的帶色碼行只在 `_ran_evidence_check` 認得,在這條路徑認不得。Swift 總結行通常在輸出尾端,實害低,不列 finding。
- **略過目錄**:`.build` 與 `DerivedData` 加進共用清單後,合法配置丟不掉真測試,因為 SwiftPM 的測試放 `Tests/`。但 `Pods`、`SourcePackages`、`Carthage/Checkouts` 同樣是相依套件原始碼,仍會被掃到。猜技術棧的另一張表有 `Pods`,共用表沒有,規格的理由對它們同樣成立,但不是這次的迴歸。
- **純套件判斷**:
  - 規格寫「只看根目錄這一層」,所以 `Example/App.xcodeproj` 這類子資料夾的 Xcode 專案不影響,會走 `swift test`。
  - 根目錄「有 .xcodeproj」該用 glob 還是 `is_dir` 規格沒講。測試只造了資料夾。`.xcodeproj` 是檔案的情況在實務上不存在,我不列為 finding。
  - 符號連結與大小寫沒有實測,不下結論。
- **篩選字串字元**:`{method}` 換進去的值走 `_posix_fill_in_quote_context`,在單引號、雙引號、無引號三種情況各有跳脫。樣板裡的 `|`、`$`、括號寫在 `{method}` 之外,放在單引號裡能原樣到達 `swift test`。我實跑過 `(\(\)|$)` 在 `--filter` 裡有效,JSON 往返沒問題。實作者不要改用雙引號即可。
- **金流、對外送出、不可逆**:同意規格「已排除」的判斷。

## 固定席節點
- `Systems/bound-tests-gate`(★INVARIANT★ 證不出跑過的測試要擋):大致不影響。篩選對不到時 `swift test` 回 0 並印 `warning: No matching test cases were run`,S2 仍判沒證據。只有 Finding 3 是這條合約的既有天花板,跟 XCTest 同級。
- `Systems/lumos-cli-lifecycle`(★INVARIANT★ re-inject 只動 sentinel 內):不影響。這份設計只改 `.lumos/config.json` 骨架的 `run_cmd`,不碰 CLAUDE.md 的 sentinel 區段。
- `Systems/test-profile-multiplatform`:沒有合約。S6 的多平台骨架走 `plats.setdefault("swift", ...)`,設計成立。

最嚴重 severity 是 major,blocking 共 2 條(Finding 1、2)。
