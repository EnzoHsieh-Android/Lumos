severity: major

## F1 Linux 上的 `swift test`，XCTest 逐支結果行整種認不得

severity: major

blocking: 是（停用的測試仍判綠，通過的測試也可能被誤擋）

引句:「xct = r"Test Case '-\[[^\]\s]{1,300} " + n + r"\]' "」

依據: repro: `python3.14 -B -c '<載入 scripts/lumos 後呼叫 _bt_text_judge("swift-xctest", 樣本, 名字, False)>'`。樣本一是 `Test Case 'PayX.testSkip' skipped (0.001 seconds)` 加「Executed 1 test, with 1 test skipped」。樣本二是 `Test Case 'PayX.testPay' passed (…)`、「Executed 1 test」、`✔ Test testPayRefund() passed after 0.001 seconds.`。

```
('green', '')        ← 樣本一:綁的 XCTest 被跳過
unproven             ← 樣本二:綁的 XCTest 明明通過
```

- **格式差異**：Linux 用的 swift-corelibs-xctest 不印 `-[模組.類別 方法]`，印的是 `Test Case '類別.方法' skipped (N seconds)`。
  - 我查了它 main 分支的 `Sources/XCTest/Private/PrintObserver.swift`，`testCaseDidFinish` 印 `Test Case '\(testCase.name)' \(verb) (…)`。
  - `XCTestCase.swift` 註明 name 由類別名加方法名組成。
  - 沒有 Linux 機器實跑，樣本是照原始碼組的。
- **漏擋**：Linux 上丟 `XCTSkip` 的測試，一行都認不得，落到第⑤列，判綠。
- **誤擋**：單支跑時 `--filter testPay` 連到 Swift Testing 的 `testPayRefund`。綁的那支通過行認不得，別支認得，落到第⑦列，說成「跑到的是別支」。
- **沒寫明**：計劃、技能文件、REVISIT 都沒提 Linux。reference.md 還說直接寫 `swift test` 也一樣會擋。
- **改法**：`bad`、`ok`、`_SWIFT_OTHER_RE` 加收 `Test Case '(?:類別)\.名字' (passed|skipped|failed) \(` 這種寫法，補 Linux 樣本測試。若決定不支援，寫進〈看不到的〉與 REVISIT，並讓第⑦列在只認得 Swift Testing 行時不誤擋。

## F2 拿掉名字的正規式跳脫，t_swift_bound_* 全綠

severity: major

blocking: 是（能指出具體改壞而測試照綠，被保護的是必要行為）

引句:「n = "(?:" + "|".join(re.escape(x) for x in sorted(names)) + ")"」

依據: repro: 在複本把 `re.escape(x)` 改成 `x`，跑 `python3.14 scripts/test_lumos.py -k t_swift_bound`；再用同樣改法直接呼叫 `_swift_lines_why`（整套跑）。

```
no-escape rc 0 ... 112 passed, 0 failed
orig whole: 逐支結果:綁的那支被停用、跳過、取消或標
no-escape whole: (green)
```

- **輸入**：反引號名稱含正規式字元，例如 `price (tax) + 1`。我在 Swift 6.4.4 實跑過這種名稱，能編譯，也印得出來。
- **壞在哪**：有人改掉跳脫後，這支被 `.disabled` 時整套跑會判綠。名字含不成對括號時，還會讓 `re.search` 丟例外。
- **原因**：測試用的名字只有空白和單引號，沒有任何正規式字元。
- **改法**：在 `t_swift_bound_skipped_unproven` 加一列含 `( ) +` 的名稱。
- 目前程式本身是對的，缺的是測試。

## F3 同名測試超過 5 個模組時，停用的那支可能被截掉，漏網沒記

severity: minor

blocking: 否（照樣擋下；要同名測試落在 6 個以上模組才會發生）

引句:「return "unseen" if d.count(_SWIFT_LINES_TAG) == d.count(_SWIFT_LINES_UNSEEN) else "seen"」

依據: repro: 用 `_bt_multi_detail` 組 6 項 unproven，前 5 項是「看不到」，第 6 項是「被停用」，再丟給 `_swift_lines_kind`。

```
6 modules, 6th disabled -> unseen | M5 in detail: False
5 modules -> seen
```

- **壞在哪**：判別靠的是截到 5 項的顯示字串，同為 unproven 時照原順序截。
  - 推送前規格閘因此不記漏網，不符 S19「有一個模組是第 1 列就記」。
  - 說明裡也看不到哪個模組被停用。
- **改法**：排序時讓「被停用」排在「看不到」前面，或用旁路碼傳類別，不要從截過的字串反推。

## F4 技能文件把「停用會擋」寫成無條件

severity: minor

blocking: 否（措辭與精度）

引句:「直接寫 `swift test` 或 `xcodebuild` 也一樣。說明會附那一行輸出與修法。」

依據: rule:Projects/iOS綁到停用測試要擋_計劃#S8

- **不一致**：計劃〈看不到的〉明寫有三種仍判綠：
  - 整套跑時，有顯示名稱的停用測試。
  - 單支跑時，只連到有顯示名稱的別支。
  - 參數化測試有輸入被取消（平行的 Xcode 以外）。
- **後果**：`skills/lumos-project-notes/reference.md` 是消費專案讀的那份，一個字都沒提。中文顯示名稱的 `@Test("…", .disabled())` 配整套跑很常見，讀者會以為有擋。
- **改法**：該條補一行例外，指到 bound-tests-gate 的回頭條件。

## 其他查過、沒發現問題的

- **swift-testing 印法**：本機那份原始碼的結果行印法（警告加已知問題、取消、組數、跳過）在 macOS 上都有對到。
  - `-v` 下參數化取消單組或全部，實跑仍印 passed，跟計劃說法一致。
- **`_kill_cap`**：傳單一字串的既有呼叫端行為不變。
- **其他語言**：jest、pytest、JUnit、C# 的判定路徑沒改到。
- **原因旁路**：`swift-lines` 在寫 C# 帳欄位之前就分走了。
- **共用狀態**：`bound_names` 在開跑前建完，平行跑時只讀。
- **轉接指令**：`xcodebuild-test` 會原樣轉出 xcodebuild 的輸出，所以「平行時看得到部分輸入跳過」成立。
- **資料狀態五問**：只讀已收完的輸出，不適用。

我的臨時目錄已刪。跑變異測試留下的兩個 `gctl-run-*` 紅燈現場也刪了。

總結：最嚴重等級 major，blocking 2 條（F1、F2）。
