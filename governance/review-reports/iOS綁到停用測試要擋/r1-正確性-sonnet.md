severity: major

**1. `swift test --parallel` 不印任何 XCTest 逐支結果行,整套設計在這個模式下漏放也誤擋**

severity: major
blocking: 是
引句:「四種跑法都印;xcbeautify 認同一組」

我用 Swift 6.4.4 實跑自造套件。`--parallel` 下 XCTest 只印 `[n/m] Testing PayTests.PayX/testSkipped`,沒有任何 `Test Case` 行,跳過的那支也沒有。只有 Swift Testing 的行照印。

樣本:`PayX.testPay`(通過)、`PayX.testSkipped`(丟 `XCTSkip`),另有 `@Test testPayRefund`、`@Test testSkippedNot`。

- **整套跑,綁 `testSkipped`(漏放)**
  - 輸出沒有它的任何一行,尾端是 `✔ Test run with 8 tests in 0 suites passed`。
  - 走判法第 8 類情況(整套跑、沒有該支的行),照舊判綠。
  - S1 要求 XCTest 跳過要判證不出,這裡做不到,〈看不到的〉也沒列。
- **單支跑 `--parallel --filter testPay`,綁 `testPay`(誤擋)**
  - 綁的那支實際通過了,結束碼 0。
  - 全部輸出只有 `[1/1] Testing PayTests.PayX/testPay`、`✔ Test testPayRefund() passed` 和 `Test run with 1 test`。
  - 有逐支結果行、沒有綁的那支的通過行、沒有顯示名稱,落到第 6 列判證不出。
  - 現制是綠,照字面實作後推送被擋,說明還會講「跑到的是別支」。

作者量到的 `sp.txt` 裡,XCTest 在平行模式下同樣只有 `[n/7] Testing …` 和失敗那支的輸出。〈實測〉表的欄位只有「`swift test` 與不平行的 Xcode」和「平行的 Xcode」,缺了 `swift test --parallel` 這一欄。

**2. 第 5 列比〈範圍〉第 2 點寬,別支通過會被當成有守住**

severity: major
blocking: 是
引句:「例外:只有顯示名稱的測試在跑而且都通過,就照舊。」

〈範圍〉寫「只有」顯示名稱的測試在跑才放行。判法第 5 列和 S4 只要求「有一支顯示名稱的測試通過,且沒有顯示名稱的測試被跳過」,其他不帶顯示名稱的行完全不看。兩邊照字面做出不同行為。

- **輸入**:綁 XCTest `testPay`,它包在 `#if os(iOS)` 裡,在 Mac 上沒編進來。`--filter testPay` 連到 `@Test("退款") func testPayRefund()` 和 `@Test func testPayLater()`,兩支都通過。
- **照表**:第 5 列成立,判綠。綁的那支根本沒跑。
- **照範圍**:在跑的不全是顯示名稱,應判證不出。
- **反引號名稱也走這個口**:實測 `` @Test func `price 1.5 (a/b)`() `` 印成 `✔ Test "price 1.5 (a/b)" passed`,跟顯示名稱分不出來。任何一支通過的反引號名稱測試,只要被篩選連到,都會啟動第 5 列。

**3. 引號名稱怎麼切沒有定義,名稱本身含引號時會認錯**

severity: minor
blocking: 否
引句:「引號包著的字也比一次,因為反引號名稱這樣印。」

實測 `` @Test func `say "hi" passed`() `` 印成 `✔ Test "say "hi" passed" passed after 0.001 seconds.`。

- 實作若用最短匹配切 `"…" <結果>`,取到的名字是 `say "hi`,跟綁的名字不同。
- 單支跑且有別支的結果行時,落到第 6 列誤擋。
- 實作若用最長匹配,跳過原因裡帶 `" passed` 的行會把名字切長,跳過行對不到綁的名字。
- spec 沒指定用哪一種。比較穩的寫法是拿綁的名字組出 `Test "<名>" ` 前綴去比。

**4. 「其實一支都沒跑」不只在標題,只改標題仍會印出錯的話**

severity: minor
blocking: 否
引句:「兩個印訊息的地方(`cmd_bound_tests` 與推送前的 `_cl_say_bound`)的標題寫」

- `cmd_bound_tests` 除了標題,下面還有「為什麼要擋:……而實際上一支都沒跑」兩行。
- `_cl_say_bound` 的「其實一支都沒跑」也不是標題,是 `bt_blocked` 時才印的說明行。它的第一行是 `受波及合約測試:{reason}`。
- `reason` 固定以「無法確認測試真的跑過:」開頭。
- 照字面只換標題,跳過的那支仍會被講成「一支都沒跑」。S15 只驗標題,抓不到。

file: `scripts/lumos:103246`
file: `scripts/lumos:117947`

**5. 跳過行跟總結行搶 20 個名額,後果是原本綠的變成被擋,不只是「看不到」**

severity: minor
blocking: 否
引句:「中段的總結行加跳過行超過 20 行:多的那些看不到。」

`_kill_cap` 取的是 `hits[:keep_max]`,也就是中段最前面的 20 行。

- **條件**:指令是多段串起來的(例如 `make test`),中段有 20 行以上 XCTest 跳過行排在 `Executed N tests` 前面,總結行之後還有超過 128KB 的其他輸出。
- **結果**:唯一的總結行被擠掉,`_ran_evidence_check` 判沒證據,訊息叫人拿掉 `-quiet`。現制是綠。
- 另外,`XCTExpectFailure` 的訊號是 `Expected failure in` 那一行,它後面印的是 passed。spec 列給 `_kill_cap` 的是「跳過、取消、已知問題的逐支結果行」,沒點名這一種,S10 也只測跳過。⚠ 實作若照「結果行」字面寫樣式,中段的預期失敗會掉,改判綠。

file: `scripts/lumos:36282`

**6. S13 的輸入量不到新增的截斷樣式**

severity: minor
blocking: 否
引句:「當輸出是 25 萬字的刁鑽內容」

`_KILL_OUT_CAP` 是 262144 字,25 萬字永遠不會截斷。新的 keep 樣式(行首吃色碼,逐行比中段的全部原文,中段大小沒有上限)在這支測試裡一行都不會執行。要另加一個超過上限、中段是長色碼串與長符號串的案例。

file: `scripts/lumos:36247`

**逐節**

- 白話、名詞、需求原話:已讀,無 finding。
- 實測:見第 1 條。
- 範圍、做法:見第 1–5 條。
- 不做、舊否決比對:已讀,無 finding。
- 驗收條款、預期值表:見第 1、2、5、6 條。
- 依據來源:見第 1 條。
- 回退:已讀,無 finding。
- 審計修正紀錄:空白,無 finding。

**實務隱患**

- **併發**:無。新函式只讀收完的字串,在 `_run_bound_tests` 主流程的 `_judge` 裡跑。
- **效能**:逐支掃描最多約 256KB,無問題。截斷樣式沒被量到,見第 6 條。
- **資源**:無。不開程序、不寫檔。
- **回滾**:無。還原提交即可,沒有資料或設定變更。
- **遷移**:有。用 `swift test --parallel`、篩選又連到 Swift Testing 的既有專案,原本綠的合約會變成被擋,見第 1 條。

**固定席逐條**

- **`Systems/bound-tests-gate`**:合約句「證不出跑過就擋」本身不被破壞,新原因沿用同一條路。但第 1 條的誤擋和漏放會落在這個節點的行為上。
- **`Issues/停用的Swift測試會被當成跑過`**:照現稿結案不成立,`--parallel` 下停用的 XCTest 整套跑仍判綠。
- **`Systems/xcodebuild-test轉接指令`**:不影響。指令本身不改,它的輸出只是多過一道讀行判定。
- **`Issues/Swift測試包進Task後斷言沒人等看不到`**:不影響。spec 明列不做,讀行判定不碰原始碼。

實驗在自己的臨時目錄做,已刪除。沒有改動 repo,也沒有用任何 `LUMOS_SKIP_*`。

總結:最嚴重 major,blocking 2 條(第 1、2 條)。
