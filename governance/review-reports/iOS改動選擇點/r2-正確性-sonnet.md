severity: major

## F1 測試檔的名字判法改在「額外判法」這一層改不掉,`RunTests.swift` 這類正式碼照樣被當測試跳過
severity: major
blocking: 是(照字面實作,預期值表 S3 有一列必紅,正式碼也整支沒人看)
引句:「Swift 改成:資料夾以複數 `Tests` 結尾或是常見測試輔助名(同一份詞表)才照路徑判;其他的看內容,有匯入 XCTest 或 Testing 才算測試。」

- **輸入**:`Sources/CI/RunTests.swift`,沒有匯入任何測試框架(S3 預期值表寫「照挑」)。
- **走到哪**:`_choice_is_test` 先問 `_nodehome_is_test`,它走 `_testmap_is_test`,一中就回真;語言表的 `test_extra` 排在最後,只能多認、不能收回。
- **實跑結果**(直接載入現行 `scripts/lumos` 呼叫 `_choice_is_test`,不帶額外判法):
  - 判成測試:`Sources/CI/RunTests.swift`、`Features/PerformanceTests.swift`、`Sources/test/X.swift`、`Sources/Spec/X.swift`。
  - 不判成測試:`Sources/ABTest/Variant.swift`、`Latest.swift`、`Checks/PriceTest.swift`。
- **壞在哪**:
  - 〈實測〉拿來證明「檔名不能單獨當依據」的 `RunTests` 指令,改完還是整支不挑,而且沒有任何提示。
  - 名為 `spec`、`test` 的正式碼資料夾也一樣被跳過,計劃沒提。
- **看內容那一半也接不上**:`test_extra(rel)` 只收路徑。
  - 列改到的行時,判測試是在讀檔之前。
  - 找守的測試所在檔時只有檔名清單,所以 `Checks/PriceTest.swift` 這類靠匯入認出來的測試檔,在那裡會認不到,測試雜湊落成「不知道」。
- **建議**:
  - 做法寫明 Swift 不走 `_choice_is_test` 的共用路徑判法(語言表加一欄「整支換掉判法」)。
  - 寫明兩個呼叫端各在哪裡讀內容。
  - `spec`、`test` 資料夾與 `*Tests.swift` 檔名要不要照舊,明講,並讓預期值表跟著一致。
- file: `scripts/lumos:104570`(`_choice_is_test`)
- file: `scripts/lumos:65394`(`_nodehome_is_test` 先問 `_testmap_is_test`)
- file: `scripts/lumos:90845`(swift 的駝峰字尾是 `Tests`)
- file: `scripts/lumos:104888`(讀檔前判測試)
- file: `scripts/lumos:107263`(守的測試所在檔只看路徑)

## F2 「總時限管得住」只對壞法成立,基準不受總時限限制
severity: minor
blocking: 否(只影響超時幅度與說明精度,不改判定)
引句:「單次時限會跟剩下的總時限取小,所以總時限管得住」

- **輸入**:`choice-kill --max-seconds 60`,Swift 專案,兩支綁定測試。
- **走到哪**:做法只把壞法時限改成 `_choice_cs_mut_timeout`。基準仍走原本那條路 `_kill_run(cmd, run_dir, max(600.0, floor))`,不跟總時限取小;只有 C# 的 `cr.cap` 會取小。停止旗標只在配方之間查。
- **壞在哪**:每個不同的測試指令各量一次基準(含編譯與裝到模擬器),單次最多可超出總時限 600 秒。
- **建議**:把句子改成「壞法的時限會取小,基準不會」,或讓 Swift 的基準也取小。
- file: `scripts/lumos:36711`

## 其他修補查過沒問題
- **① 三條改寫規則**:可選鏈包括號、`!=` 兩側補空白、`??` 遇更鬆運算子不產生,互相沒有打架。
  - `a ?? b + c`、`try? f() ?? 0`、`await`、`as`、區間的分組用 ast-grep 看過,沒找到換出錯語意的例子。
  - `(u?.name)!` 與 `x != y` 過 `swiftc -typecheck`。
- **② 紅燈那一行與編不過的先後**:編不過時 `_xct_run` 在列測試那步就回紅,不會印 FAILED。有 FAILED 就不算編不過,沒找到把沒抓到判成抓到、或反過來的路徑。
- **③ 時限數字**:第一支基準 60 秒、第二支 2 秒,算出 max(10, 20, 60) = 60;Kotlin 是 20。跟預期值表一致。
- **④ 預期值表**:除 F1 那列外,跟做法、條款對得上。

## 附上的圖譜節點
- **`Systems/xcodebuild-test轉接指令`**:不影響。
  - 三種結束碼沒改,只在判紅時多印一行、依環境變數加建置資料夾。
  - 「同一個建置資料夾不能同時跑兩條」由強制跑一份守住。
  - 建置資料夾是每棵隔離樹一個、樹內各測試共用,不違反它否決的「每支測試都開新的」。
- **`Systems/swift規則包`**:不影響既有行為。負責範圍擴大與翻案,計劃已寫要記下。
- **`Systems/pitfalls-lint-adapter`**:不影響。只沿用 `_kill_run` 的 `tree` 參數,預設值與整專案檢查的呼叫沒動。

我只載入現行程式呼叫判斷函式、跑了 `ast-grep` 與 `swiftc -typecheck`,沒跑測試總檔,也沒跑 `xcodebuild`。自己那層暫存目錄已刪,沒有寫任何檔進 repo。

最嚴重等級是 major,blocking 1 條(F1)。
