severity: major

派給我的 8 個方向裡,最嚴重的洞是截斷、`--parallel`、參數化全取消、判法表自相矛盾,以及測試自己印字造成的誤擋。「實跑」指我複製樣本套件後在 Mac 上跑 `swift test`;截斷那條是直接呼叫現有的 `_kill_cap` 模擬。xcodebuild 這次我沒有重跑。

### 1. 整套跑的輸出一被截斷,綁的那支的跳過行通常留不下來
severity: major
blocking: 是
引句:「輸出超過上限時,中段的總結行加跳過行超過 20 行:多的那些看不到。」

- **輸入**:XCTest 每個類別、每個 suite 結束都印一行 `Executed N tests`(樣本 `n1.txt` 裡的 `Base`、`Child` 都有)。整套跑超過 256KB,綁的 `testSkip` 落在中段,前面有 20 個以上的類別。
- **走到哪**:`_kill_cap` 取 `hits[:20]`。20 個名額被前面各類別的總結行吃光,跳過行被丟掉。
- **壞在哪**:第 1 列看不到跳過行,第 2 列照舊看總結行,結果判綠。
- **實測**(保留樣式為總結行加跳過行):
  - 200 個類別、27 萬字:跳過行還在。
  - 400 個類別、54 萬字:跳過行消失,`_ran_evidence_check` 回 True。
  - 3000 個類別:同樣消失。
- **S10 擋不住這個**:它只在跳過行前後墊字,墊的字不含總結行,所以測試會綠、實際用會漏。
- **修法方向**:跳過、取消、已知問題的行要有自己的名額(或只留含綁定名的行),不跟總結行共用。
- file: `scripts/lumos:36282`

### 2. `swift test --parallel` 根本不印 XCTest 的逐支結果行,跟依據表寫的相反
severity: major
blocking: 是
引句:「四種跑法都印;xcbeautify 認同一組」

- **實跑**:
  - `swift test --parallel --filter testSkip` 的全部輸出只有 `[1/1] Testing PayTests.PayX/testSkip`,結束碼 0。
  - 整包 `--parallel` 時,XCTest 的 passed、skipped 行和 `Executed` 行全部沒有,只剩 Swift Testing 的輸出。
  - 作者自己的 `sp.txt` 也只有失敗那支的 XCTest 輸出。
- **整套跑**:綁的 XCTest 丟 `XCTSkip`,輸出沒有它的任何行,`Test run with N tests` 來自 Swift Testing,結果判綠。這正是本計劃要補的洞,「看不到的」沒有列。
- **單支跑**:篩選字串同時連到一支 Swift Testing 測試(不分大小寫、比對部分字串)時,綁的 XCTest 即使通過也沒有行可認。落到第 6 列,被擋下,理由還寫成跑到別支。
- **另外**:〈實測〉的單獨跑一支表格沒有 `swift test --parallel` 這一欄。

### 3. 參數化測試每一組都自己取消,不平行時仍印 passed
severity: major
blocking: 是
引句:「參數化測試只取消其中一組輸入,不平行時整支印通過。」

- **實跑**:`@Test(arguments:[1,2]) func stAllCancel(n:) throws { try Test.cancel("all") }` 印出 `✔ Test stAllCancel(n:) with 2 test cases passed`,`--parallel` 也一樣。
- **成因**:swift-testing 的 `.testEnded` 只在 `!test.isParameterized` 時才印 cancelled。
- **壞在哪**:一行斷言都沒跑,第 4 列判綠。常見寫法是測試開頭 `if !available { try Test.cancel() }`。
- **跟條款的落差**:S2 說取消要判證不出;「看不到的」只承認部分取消,沒承認全部取消。
- **附帶**:`arguments: []` 會印 `skipped: "No test cases found."`,這個情況擋得到。

### 4. 第 5 列跟範圍 2 的例外互相矛盾
severity: major
blocking: 是
引句:「例外:只有顯示名稱的測試在跑而且都通過,就照舊。」

- **矛盾**:範圍 2 要求「只有」顯示名稱的測試在跑。判法表第 5 列和 S4 只要求「有」顯示名稱的測試通過,而且顯示名稱的沒有被跳過。
- **輸入**:單支跑,綁的 `stOk` 沒有被編進目標。篩選連到 `testOk`(passed),也連到一支 `✔ Test "甲" passed`。
- **壞在哪**:照範圍 2 應判證不出,照判法表判綠。實作者照表寫,跑到別支就放行。

### 5. 測試自己印字不換行,會讓通過的那支被第 6 列誤擋
severity: major
blocking: 是
引句:「認不得的是綁的那支的跳過行、而且沒有別的行時,照舊看總結行。」

- **實跑**兩種黏行都重現:
  - `dotTest Case '-[PayTests.PayZ testNoisy]' passed (0.000 seconds).`
  - `progress...✔ Test noisy() passed after 0.001 seconds.`
- **走到哪**:單支跑,篩選又連到另一支(那支的行認得)。綁的那支的通過行因為不在行首而認不得,落到第 6 列。
- **壞在哪**:真的通過的測試被擋,理由寫成跑到的是別支。
- **漏寫的方向**:「看不到的」只討論跳過行被擠掉(漏放),沒討論通過行被擠掉(誤擋)。〈實務隱患〉的相容那段把第 6 列誤擋只歸因於 Xcode 改版。
- **修法方向**:第 4 列放寬到行中間也認綁定名的通過行;或在輸出裡出現黏行時退回看總結行。

### 6. 多模組同名時,固定標記不在說明開頭,兩個讀者都認不到
severity: major
blocking: 是
引句:「規格閘的 `_spec_gate_verdict` 原樣回這段說明,判弱證據」

- **走到哪**:一支綁定對到多個表內模組時,`_bt_multi_detail` 把說明包成 `同名測試在 N 個表內的模組,…:模組 x(檔 …)證不出——逐支結果:…`。
- **壞在哪**:開頭不是「逐支結果:」。
  - 規格閘蓋成「一支都沒跑到(匯入錯、檔名錯、環境缺?)」。
  - 合約測試閘套上「看不到有跑過任何測試」和設定檔那句,新布林欄也不會立起來。
- **為什麼要緊**:使用者原話要求 iOS 適配多模組,S15 在這條路上不成立。
- file: `scripts/lumos:102322`

### 7. 顯示名稱裡有引號時,名字在哪裡結束沒有規定
severity: minor
blocking: 否
引句:「引號包著的字也比一次,因為反引號名稱這樣印。」

- **實跑**:`@Test("甲 \"引號\" skipped.")` 印成 `✔ Test "甲 "引號" skipped." passed after …`,引號沒有跳脫。
- **非貪婪比對**:把名字讀成 `甲 "引號`、結果讀成 skipped,一支通過的測試變成顯示名稱的跳過,第 5 列失效。
- **貪婪比對**:取消行的註解裡若有 `" passed`,會反過來讀成通過。
- **順帶**:多行的跳過原因實跑印成 `skipped: "off` 換行 `second line"`。只要樣式不要求收尾引號就沒事,spec 宜寫明。

### 8. `swift test -v` 的行名多出 `(aka …)`,三種樣式都認不得
severity: minor
blocking: 否
引句:「行首只准符號與空白,上限 12 個,跟總結行那條樣式同一個規矩。」

- **實跑**:`-v` 印 `Test "自訂名字" (aka 'stNamed()') started.`,有顯示名稱的跳過行和通過行也是這個形狀。
- **壞在哪**:照「名字後面接結果」寫就比不中。停用的那支漏放;別支有認得的行時,通過的那支被第 6 列誤擋。
- **其實更好認**:這個模式有函式名,認 `(aka '…')` 就能直接比對。

### 9. 只改標題,訊息內文仍說一支都沒跑
severity: minor
blocking: 否
引句:「兩個印訊息的地方(`cmd_bound_tests` 與推送前的 `_cl_say_bound`)的標題寫」

- `cmd_bound_tests` 的「為什麼要擋」段落寫「而實際上一支都沒跑」,spec 只處理標題。
- 已知問題或部分參數跳過的情況下,照做後標題說沒有真的通過,下面幾行仍說一支都沒跑。
- file: `scripts/lumos:103250`

### 10. S13 的五種輸入打不到最可能的平方級寫法
severity: minor
blocking: 否
引句:「系統應在 2 秒的處理器時間內判完」

- ⚠ 視實作寫法而定。
- **試作**:`Test (".*?"|\S+\(.*?\)).*known issues?\.$`,輸入為 `Test "` 後接大量 `" `。
- **實測**:1.5 萬字 0.05 秒,6 萬字 0.79 秒;推估 25 萬字約 13 秒。
- S13 的五種輸入沒有「很多個可能的收尾引號」這一種,宜補上。

### 11. 反引號名稱含單引號時,平行 Xcode 的行會切錯
severity: minor
blocking: 否
引句:「XCTest 與平行 Xcode 的 `Test Case '…' <結果>`、`Test case '…' <結果>`。」

- ⚠ 我只實跑到 `swift test` 印 `Test "it's free" was cancelled…`;平行 Xcode 的印法沒有重跑。
- 依同一份規則,平行時應是 `` Test case '`it's free`()' skipped on … ``。用 `'[^']*'` 抓名字會在 `it` 處斷掉,跳過行漏掉。
- 宜規定名字抓到 `' <結果詞>` 為止。

### 逐節
- **白話、名詞、需求原話**:已讀,無 finding。
- **實測**:見第 2、3 條。結果檔那段已讀,無 finding。
- **PRIOR-ART、RETIRE-IF**:已讀,無 finding。
- **範圍、做法**:見第 1、4、5、6、7、8、9 條。
- **不做、舊否決比對**:已讀,無 finding。
- **驗收條款、預期值表**:S10 見第 1 條,S13 見第 10 條,S4 見第 4 條,S15 見第 6 條;其餘無 finding。
- **依據來源**:見第 2 條。
- **回退**:已讀,無 finding。

### 實務隱患
- **併發**:無。新函式只讀已收完的字串,不寫共享狀態。
- **效能**:見第 10 條。
- **資源**:無。不開程序、不寫檔,輸入上限約 256KB。
- **回滾**:無。還原提交即可,沒有寫入持久資料。
- **遷移**:沒有資料遷移。行為上,原本判綠的專案可能開始被擋,第 2、5 條是其中不該擋的部分。

### 固定席節點
- **`Systems/bound-tests-gate`**:不破壞那條 ★INVARIANT★。紅、懸空、證不出仍然擋,這份只多判出一些證不出,低風險只提醒的分流沒動。改寫那條 RULE 時,要寫進第 1–3 條的漏放範圍,不能寫成逐支結果行一定分得出來。
- **`Systems/xcodebuild-test轉接指令`**:不影響它的行為,這份不改轉接指令本身。它的輸出會經過新函式,第 1 條的截斷同樣適用;轉接指令自己讀結果檔的判定不受影響。
- **`Issues/停用的Swift測試會被當成跑過`**:照目前設計不宜直接結案,第 1、2、3 條仍會把停用或跳過的測試當成跑過。
- **`Issues/Swift測試包進Task後斷言沒人等看不到`**:不影響,spec 明寫不處理,新判法也不碰那條路。
- **`Systems/規格閘`**(落點):沒有合約行。推送前照舊擋弱證據;多模組時的訊息見第 6 條。

我沒有改那個 repo 的任何檔,臨時目錄已刪掉自己那一層。審材在 `/Users/enzo/harness/lumos-ios-skipped/governance/review-reports/iOS綁到停用測試要擋/r1-snapshot.md`。

總結:最嚴重 severity 是 major;blocking 6 條(第 1–6 條),minor 5 條(第 7–11 條)。
