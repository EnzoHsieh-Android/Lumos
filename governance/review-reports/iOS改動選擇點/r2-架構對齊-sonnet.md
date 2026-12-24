severity: major

## F1 `RunTests.swift` 在共用判法就已被當成測試,計劃只改額外判法,擋不掉
severity: major
blocking: 是(照字面實作,驗收表寫的預期做不到,正式碼整支不檢查)
引句:「`Sources/ABTest/Variant.swift`、`Sources/CI/RunTests.swift`,都沒有匯入測試框架」
- **輸入**:`Sources/CI/RunTests.swift`,沒有匯入測試框架,預期照挑。
- **路徑**:`_choice_is_test` 的第一步是 `_nodehome_is_test`,它走到 `_testmap_is_test`。`.swift` 認「檔名以 `Tests` 結尾、前一個字非大寫」,所以直接回真,輪不到 `test_extra`。額外判法只能多認,不能少認。
- **實跑**:用現在的 `scripts/lumos` 呼叫,`_choice_is_test("Sources/CI/RunTests.swift", ({}, {}))` 回 `True`。同表的 `Latest.swift`、`ABTest/Variant.swift` 回 `False`。
- **壞在哪**:t_sw_choice_changed_lines 照表寫會紅。實作者可能去改共用的 `_testmap_is_test`,連帶改到節點認家等其他讀者。計劃自己舉的 `RunTests` 指令仍然沒人看。
- **建議**:寫明 Swift 要能「取代」共用的檔名判法,例如語言表加一個欄位,讓 `_choice_is_test` 對這個語言不走 `_testmap_is_test` 的駝峰檔名那一步。不要改共用函式本身。否則就把這個例子改成接受不挑。
- file: `scripts/lumos:104570`(`_choice_is_test`)
- file: `scripts/lumos:90845`(`_testmap_camel_suffixes`)
- file: `scripts/lumos:90850`(`_testmap_is_test`)

## F2 看內容的測試判法沒有落點:`test_extra` 只吃路徑,三個呼叫端之一手上沒有內容
severity: major
blocking: 是(照字面做,守的測試所在檔會認不到)
引句:「其他的看內容,有匯入 XCTest 或 Testing 才算測試。」
- **現況**:`test_extra` 的簽名是 `extra(rel)`,有三個呼叫端:
  - 掃改到的行:之後才讀得到內容。
  - `_so_scan_new`:只看 Kotlin 與 C#。
  - `_choice_test_blobs`(算守的測試雜湊):只有 `git grep` 出來的檔名,沒有內容。
- **專案既有分法**:路徑判法放 `_choice_generated_path`;看內容的放掃描階段的 `_choice_generated_head`。計劃沒說這次放哪一層。
- **現成樣式沒點名**:已有 `SWIFT_TEST_IMPORT_RE`,`_walk_test_files` 用它做「匯入或路徑」判斷。沒點名就容易寫出第二份匯入樣式。
- **失敗情境**:實作者照 generated head 的做法只補在掃描階段。專案的測試放在 `Checks/PriceTest.swift`(有 `import XCTest`,計劃自己的例子):
  - `_choice_test_blobs` 認不到它,那支測試記成 `_CHOICE_TESTS_UNKNOWN`。
  - 每次 choice-kill 印「在測試路徑裡找不到所在檔」,上次存活的行一律重跑。
  - 觀測一律判過期。
- **建議**:寫明語言表開一個「看內容認測試檔」的欄位,重用 `SWIFT_TEST_IMPORT_RE`。掃描端與 `_choice_test_blobs` 兩處都要查,後者要讀檔。S3 加一條「綁定測試在只靠匯入認得的檔裡,雜湊不是不明」。
- file: `scripts/lumos:107263`(只有路徑的呼叫端)
- file: `scripts/lumos:104888`(掃描端)
- file: `scripts/lumos:7852`(`SWIFT_TEST_IMPORT_RE`)
- file: `scripts/lumos:106625`(`_choice_generated_head`)

## F3 「跟轉接指令共用同一段樣式文字」跟現有樣式對不起來
severity: minor
blocking: 否(措辭與精度;照改有風險,但可在實作時收斂)
引句:「`Package.swift` 不算,跟轉接指令共用同一段樣式文字。」
- **現況**:轉接指令的 `_XCT_COMPILE_RE` 是 `(.+?\D):\d+:\d+: (?:fatal )?error:`。它不限 `.swift`,也不排除 `Package.swift`。
- **壞在哪**:若整條換成共用的新樣式,轉接指令遇到 `.m`、`.c` 的編譯錯誤時,列測試階段會從回 Xcode 結束碼變成 2(沒跑成)。這改了它的離開碼約定。
- **建議**:寫明只共用後段 `:行:欄: (fatal )?error:` 那段字串常數,轉接指令的行為不變。順帶寫明 Swift 列的 `compile_err_re` 填什麼:原本那條路不讀它,別再抄第二份完整樣式。`keep_re` 放 Swift 列即可,只在 Swift 時傳,免得 Kotlin 原本那條路也開始帶。
- file: `scripts/lumos:90175`
- file: `scripts/lumos:35768`

## F4 建置資料夾變數在修正關卡沒有現成的傳入口
severity: minor
blocking: 否(接線沒寫,S11 的測試會逼出來)
引句:「用環境變數 `LUMOS_XCT_DERIVED_DATA`(新增)告訴轉接指令」
- **現況**:殺傷力驗證可以用 `_kill_run` 既有的 `extra_env`。修正關卡是經 `_run_bound_tests` 跑,跟合約測試閘共用;它對非 C# 的 `_kill_run` 呼叫沒有傳 `extra_env`。
- **風險**:實作者改用設 `os.environ` 的第二種做法,變數留在行程裡,漏到隔離樹以外。
- **建議**:寫明兩處都走 `extra_env`(`_run_bound_tests` 加一個選填參數),位置用 `_isolated_worktree` 既有的 `scratch`。不要放進 Swift 列的 `run_env`,因為 `_cs_lang_row` 靠 `run_env` 非空認 C#,放了 Swift 會走結果檔那條路。
- file: `scripts/lumos:100071`
- file: `scripts/lumos:30593`
- file: `scripts/lumos:36028`

## 看過、沒有問題的部分
- **語言表三個新欄位**:三列都填、只查欄位,跟 `compile_batch`、`warmup`、`coverage` 的慣例一致。實作時注意:非 C# 那條路拿不到 Swift 列(`_cs_lang_row`、`_choice_run_row` 都回 None),要另外依 profile 查列。
- **時限、收子孫**:重用 `_choice_cs_mut_timeout` 與 `_kill_run` 的 `tree`,沒有另開做法。
- **編不過樣式併進 `_KILL_COMPILE_RE`**:新樣式限定 `.swift:行:欄:`。Kotlin 的輸出不會中;C# 那條路用自己的 `compile_err_re`,不受影響。

## 圖譜節點
- **`Systems/xcodebuild-test轉接指令`**:多印一行、多讀一個環境變數,不改離開碼約定,不影響。例外是 F3 那種整條換樣式的做法。
- **`Systems/swift規則包`**:翻掉先前不加進語言表的決定,計劃已寫要記翻案並擴負責範圍,不算破壞。
- **`Systems/pitfalls-lint-adapter`**:`tree` 只是重用;整專案建置自己的建置資料夾不讀新變數,不影響。

最嚴重等級 major;blocking 2 條(F1、F2),另 2 條 minor。本席沒有建任何暫存目錄,無需清理。
