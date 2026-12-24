---
type: project
status: doing
created: 2026-12-24
updated: 2026-12-24
tags:
  - type/project
  - status/doing
  - scope/guards-gates
lands_in:
  - Systems/test-profile-multiplatform
  - Systems/bound-tests-gate
  - Systems/lumos-cli-lifecycle
related:
  - "[[Projects/iOS平移總路線_計劃]]"
  - "[[Projects/iOS多模組依模組選測試指令_計劃]]"
  - "[[Issues/Swift測試有兩成多認不出來]]"
---
# iOS測試照名字自動對到完整名稱_計劃

## 白話

[[Projects/iOS平移總路線_計劃]] 第 7 層的第二塊,補兩個洞:

- Xcode 只跑一支測試時,要給「測試模組/類別/方法」完整名稱。合約上只寫方法名,所以現在一條指令只跑得到一個類別,別的類別的測試永遠證不出。這次加一支轉接指令 `lumos xcodebuild-test`:先叫 Xcode 列出全部測試,用方法名對到完整名稱,再拿完整名稱去跑。
- Swift Testing 的測試有兩成多認不出來,綁不了合約。這次把認法補齊。

## 名詞

- **測試指令**:設定檔 `run_cmd` 或 `module_cmds` 裡的那條命令,`{method}` 會換成測試名。
- **轉接指令**:夾在檢查與外部工具中間、把兩邊格式接起來的 lumos 子命令;既有的例子是 `lumos xcodebuild-sarif`。
- **結果檔**:Xcode 每次跑測試留下的 `.xcresult`,`xcrun xcresulttool` 讀得出通過、失敗、跳過各幾支。
- **合約測試閘、規格閘、殺傷力驗證、判證不出**:同 [[Projects/iOS多模組依模組選測試指令_計劃]]〈名詞〉。

## 需求原話

- 2026-12-18:「IOS同樣要適配多模組」
- 2026-12-22:「照建議，再做多模組」
- 2026-12-24:「繼續」(回覆編排者的提議「把這兩件一起做,做完再回到第 2 到第 6 層」)

## 實測(2026-12-24,Xcode 27.3、Swift 6.4.4,自造的套件,在 Mac 上跑)

**列出測試**(`xcodebuild test -enumerate-tests -test-enumeration-style flat -test-enumeration-format json -test-enumeration-output-path <檔>`):

- 第一次含編譯約 17 秒,之後約 2 到 5 秒。
- 名稱長這樣:`PayTests/PayX/testPay()`、`PayTests/S/Inner/deep()`、`PayTests/S/arg(n:m:)`、`PayTests/支付成功()`、``PayTests/`raw name with space`()``。繼承來的測試在父類別與子類別各列一次。
- 不列的:`private func test…`、帶參數的 XCTest `func testArg(_ x: Int)`。
- 編譯失敗:結束碼 65、沒有輸出檔。方案名打錯、找不到目的地:結束碼非 0、沒有輸出檔。
- 測試計劃關掉的測試列在另一個清單 `disabledTests`。程式裡標了停用的(`@Test(.disabled("…"))`)照樣列在 `enabledTests`。

**拿完整名稱去跑**(`xcodebuild test-without-building -only-testing:<完整名稱>`,一次約 2 秒):

- 上面各種寫法都恰好跑到那一支;給好幾個 `-only-testing` 就跑好幾支,可以跨測試模組。
- 反引號名稱裡有斜線的(`` `a/b (c)` ``)跑 0 支、結束碼 0。
- 名稱不存在:跑 0 支、結束碼 0。

**停用的測試會被當成跑過**:

| 測試 | 結束碼 | 印出的支數 | 結果檔 |
|---|---|---|---|
| `@Test(.disabled("…"))` | 0 | Test run with 1 test | 通過 0、跳過 1 |
| 丟 `XCTSkip` 的 XCTest | 0 | Executed 1 test | 通過 0、跳過 1 |
| 一支停用加兩支通過 | 0 | — | 通過 2、跳過 1 |
| 名稱不存在 | 0 | Executed 0 tests | 全部 0 |
| 斷言失敗 | 65 | Test run with 1 test | 失敗 1 |

現有的檢查只看「印出跑了幾支」,前兩列會判綠。

**同一個建置資料夾同時建置兩次會失敗**,Xcode 印「database is locked」、結束碼 65。合約測試閘預設一次跑一條,把 `bound_tests.parallel` 調大才會碰到;跟用不用轉接指令無關。

**認測試的樣式**:21 個開源 iOS 專案、51621 支 Swift 檔,剝掉註解後有 27235 個 `@Test` 標記。

| 樣式 | 認得幾個 |
|---|---|
| 現行 | 21192 |
| 新樣式(試作) | 27235 |

原本認得的,新樣式一個都沒少;試作最慢的一支檔(約 70 萬字)0.01 秒。

PRIOR-ART:Tuist 的測試分片一樣先叫 Xcode 列出測試、再把列出的名稱交給 `-only-testing`,並記下「不在類別裡的 Swift Testing 測試一定要帶尾巴的括號」(https://community.tuist.dev/t/rfc-test-sharding/929/6 )。Apple 的說明寫明扁平清單可以原樣交給篩選旗標。這裡採同一個做法。不採從原始碼推完整名稱:要處理巢狀、擴充、繼承與測試模組歸屬,等於重寫一個 Swift 剖析器。

RETIRE-IF:Xcode 能直接用方法名篩選、而且對不到時結束碼非 0;或已知的 iOS 消費專案到 2027-12-31 沒有一個用 `xcodebuild-test`。

## 範圍

1. 新增轉接指令 `lumos xcodebuild-test`:列出測試、用方法名對完整名稱、只跑對到的那幾支。
2. 轉接指令只在「至少一支真的通過、沒有失敗」時回 0;沒對到、全部跳過、讀不到清單或結果檔時回 2 並講原因。
3. 規格閘看得懂轉接指令回報的「沒跑成」,不把它當成新行為的紅燈。
4. 測試指令支援 `{LUMOS}` 佔位符,換成正在跑的這一份 lumos;初始化給 iOS 專案的預設指令改用轉接指令。
5. Swift 測試的認法補齊:標記括號裡再有括號、標記後面接別的屬性、中文與反引號名稱、泛型函式。
6. 說明文件與筆記更新。 [noclause:只改文件,由 S9 人工核對]

## 做法

**轉接指令**(放在 `cmd_xcodebuild_sarif` 旁邊,沿用同一批小函式)

- 用法:`lumos xcodebuild-test --scheme <方案> --destination <目的地> --test <方法名> [--project … | --workspace …] [-- <額外的 xcodebuild 參數>]`。目的地必填,因為跑測試一定要指定裝置。
- 步驟:
  1. 列出測試(這一步會編譯)。結束碼非 0 就原樣回那個結束碼——編譯失敗照舊算紅。
  2. 清單裡每個名稱取最後一段的函式名,跟 `--test` 逐字比。最後一段的切法認得反引號;比之前去掉括號與參數標籤、再去掉反引號。同名的全部選上。
  3. 用 `test-without-building` 跑選到的完整名稱,結果檔寫進暫存資料夾。結束碼非 0 就原樣回。
  4. 讀結果檔的摘要:通過 0 支就回 2;有通過也有跳過時印一行提醒、回 0。
- 兩次叫 Xcode 給一樣的方案、目的地與額外參數,所以用的是同一個建置資料夾。不另開新的建置資料夾:測試要快,而且編譯快取正確性由 Xcode 負責。
- 額外參數裡不准再給 `-only-testing`、`-skip-testing`、列測試的那幾個旗標、結果檔位置,以及方案、專案、工作區、目的地:跟工具自己給的會互相打架。`-quiet` 也不准:它會把「跑了幾支」那兩行藏起來,合約測試閘就判證不出。
- 叫 Xcode 時用 `_git_foreign_env()` 的環境,理由同 [[Systems/pitfalls-lint-adapter]] 記的那條(推送掛鉤帶的 git 變數會讓抓套件失敗)。
- 工具自己回 2 的每一種情況,最後一行都以固定開頭 `擋下:xcodebuild-test 沒跑成:` 印在標準錯誤。

**規格閘認得「沒跑成」**

- `_ENV_MISSING_EVIDENCE` 加 `swift-xctest` 一列,樣式就是那個固定開頭(錨在行首)。規格閘已經會把這張表比中的紅改判成證不出。合約測試閘照舊判紅並印原因,殺傷力驗證的基準不是綠就中止——兩邊都不用改。

**`{LUMOS}`**

- 在 `_run_cmd_expand` 裡換,值跟整專案命令的同名佔位符一樣:這個 Python 加這支主程式,兩個各自加過引號的詞。整專案命令裡組這個值的那一行抽成共用函式,Windows 上換成既有的 `_cmd_arg_quote`。
- 它是兩個詞,所以不走 `{python}` 那條「照引號狀態跳脫」的路;寫在引號裡會壞,說明文件寫明不要包引號(整專案命令那邊也是這樣要求)。
- 用它而不用 `lumos` 四個字的理由:全機安裝的那一份可能比跑檢查的這一份舊,沒有這支子命令。

**認測試的樣式**

- 重寫 `SWIFT_TEST_RE`:標記的括號收巢狀(到五層)與字串;標記與 `func` 之間收任意屬性與修飾詞;名稱收中文與反引號;`func` 名後收泛型參數。只有一個擷取群組,反引號由既有的 `_test_name_of_match` 拆。
- 全部用不回溯的量詞,並用大輸入測試守著線性時間。
- 單獨的 `func test…` 那一支也收反引號與泛型,其他不變。

## 不做

- 不從輸出文字判通過或跳過:結果檔有現成的數字。
- 直接寫 `xcodebuild` 或 `swift test` 的測試指令,停用的測試照舊會被當成跑過;記成 [[Issues/停用的Swift測試會被當成跑過]],跟第 3 層測試防竄改一起處理。
- 不處理名稱裡有斜線的反引號測試:Xcode 自己就選不到,會回「沒跑成」。
- `swift test` 的篩選對不到反引號名稱(列出的名稱帶反引號),照舊判證不出;要綁這種測試就用轉接指令。
- 不替同時建置排隊;說明文件寫明 iOS 平台不要把 `bound_tests.parallel` 調大。
- 不加「只看某個測試模組」的旗標:同名測試全部跑,跟其他語言的篩選一致。

## 驗收條款

- [S1] 當 `--test` 給的名字在清單裡對到一支或多支時,`xcodebuild-test` 應 把每一支的完整名稱原樣各用一個 `-only-testing` 交給 Xcode、只跑那些;名字只是別支測試的開頭或結尾時 應 不選那一支 [test:t_xcodebuild_test_selects] [scope:1]
- [S2] 當兩次叫 Xcode 時,`xcodebuild-test` 應 帶同樣的方案、專案或工作區、目的地與額外參數,而且環境裡沒有指到使用者 repo 的 git 變數 [test:t_xcodebuild_test_args] [scope:1]
- [S3] 當 Xcode 列測試或跑測試的結束碼不是 0 時,`xcodebuild-test` 應 回同一個結束碼;列測試失敗時 應 不再叫第二次 [test:t_xcodebuild_test_exit_codes] [scope:2]
- [S4] 當名字沒對到、只在測試計劃關掉的清單裡、跑完通過 0 支、清單或結果檔讀不懂、參數互斥或重複、找不到 Xcode 時,`xcodebuild-test` 應 回 2,標準錯誤最後一行以固定開頭講出是哪一種;有通過也有跳過時 應 回 0 並印提醒 [test:t_xcodebuild_test_not_run] [scope:2]
- [S5] 當規格閘跑的 Swift 測試輸出裡有那個固定開頭時,`_spec_gate_judge_items` 應 判證不出而不是紅;一般的斷言失敗與編譯失敗 應 照舊判紅 [test:t_xcodebuild_test_spec_gate_weak] [scope:3]
- [S6] 當測試指令有 `{LUMOS}` 時,`_run_cmd_expand` 應 換成這個 Python 與這支主程式兩個詞、路徑有空白也不會拆開;沒有時 應 輸出跟改之前相同 [test:t_run_cmd_lumos_token] [scope:4]
- [S7] 當初始化替 iOS 專案產設定時,預設測試指令 應 是轉接指令、帶 `{method}`、不再要使用者填測試模組與類別 [test:t_swift_init_run_cmd_package_vs_xcode] [scope:4]
- [S8] 當 Swift 測試用預期值表列的寫法時,`SWIFT_TEST_RE` 應 認得並給出正確名稱;不是測試的寫法 應 不收;大輸入 應 在時限內跑完 [test:t_swift_test_re_forms] [scope:5]
- [S9] 當實作完成時,`skills/lumos-project-notes/reference.md` 的 iOS 設定例、〈測試棧 profile〉、子命令全覽,`commands/07-安裝維運.md`,以及 `lands_in` 三篇筆記 應 都講到轉接指令,而且不再說 `xcodebuild` 一列只跑得到一個類別是無解的 [manual:逐處打開核對,設定例用 JSON 解析一次,記進驗證紀錄] [scope:6]
- [S10] 當真的 Swift 專案把測試指令設成轉接指令時,合約測試閘 應 對兩個不同類別的綁定測試都判綠、停用的那支不判綠,殺傷力驗證 應 把正式碼改壞後判「抓到了」 [manual:在自造專案與一個開源 App 上實跑,輸出重點寫成驗證紀錄] [scope:1]

## 預期值表

清單例:`OtherTests/OtherX/testPay()`、`PayTests/PayX/testPay()`、`PayTests/PayX/testPayLater()`、`PayTests/S/Inner/deep()`、`PayTests/S/arg(n:m:)`、`PayTests/支付成功()`、``PayTests/`raw name with space`()``、`PayTests/Old/testOld`。

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | `--test testPay` | 選 `OtherTests/OtherX/testPay()` 與 `PayTests/PayX/testPay()`,不選 `testPayLater` | 合約只寫方法名;其他語言的篩選也是同名全跑 |
| S1 | `--test deep`、`arg`、`支付成功`、`raw name with space`、`testOld` | 各選恰好一支,完整名稱逐字照清單 | 實測:原樣餵回去才選得到 |
| S1 | `--test Pay`、`--test S` | 沒對到 | 類別名與片段不是測試名 |
| S1 | 兩份測試計劃都列同一支 | 只給一次 | 清單照測試計劃分組,同一支會重複 |
| S2 | `--workspace A.xcworkspace -- -skipMacroValidation`,環境帶 `GIT_DIR` | 兩次都有 `-workspace A.xcworkspace`、`-skipMacroValidation`;環境沒有 `GIT_DIR` | 抓套件的 git 會跑到使用者的 repo(既有事故) |
| S3 | 列測試回 65 | 回 65,只叫了一次 | 編譯失敗照舊是紅 |
| S3 | 跑測試回 65 | 回 65 | 斷言失敗是紅 |
| S4 | `--test nope` | 回 2,最後一行有固定開頭與 `nope` | 實測:Xcode 自己回 0 |
| S4 | 名字只在 `disabledTests` | 回 2,原因講測試計劃關掉 | 關掉的測試守不住東西 |
| S4 | 跑完結束碼 0,摘要通過 0、跳過 1 | 回 2,原因講跳過 | 實測:停用的測試印「1 test」、結束碼 0 |
| S4 | 摘要通過 2、跳過 1 | 回 0,有提醒 | 有一支真的守著 |
| S4 | 摘要通過 0、預期失敗 1 | 回 2 | 標成已知問題的測試沒有證明行為正確 |
| S4 | 清單檔不在或不是 JSON,而結束碼 0;結果檔讀不懂 | 回 2 | 讀不懂不能當成通過 |
| S4 | 額外參數有 `-only-testing:X/Y`;額外參數有 `-quiet` | 都回 2,沒有叫 Xcode | 兩份篩選會取聯集,跑到不該跑的;`-quiet` 會藏掉支數 |
| S5 | 結束碼 2,最後一行是固定開頭 | 證不出 | 名字打錯不能當成「新行為還沒做」的紅 |
| S5 | 結束碼 65,輸出有 `✘ Test redOne() failed` | 紅 | 真的失敗 |
| S6 | `{LUMOS} xcodebuild-test --test {method}`,主程式路徑含空白 | 切詞後第一詞是 Python、第二詞是主程式完整路徑 | 同整專案命令的佔位符 |
| S7 | 有 Xcode 專案檔的 iOS 專案 | 指令含 `{LUMOS} xcodebuild-test`、`--test {method}`,不含 `-only-testing` | 使用者不用再填類別 |
| S8 | `@Test(arguments: zip([1], [2])) func a(…)`、`@Test("pay (x)") func b()`、`@Test @MainActor func c()`、`@Test @available(iOS 17, *) func d()`、`@Test func 支付成功()`、``@Test func `raw name`()``、`@Test func g<T>(x: T)`、多行參數、`@Test(arguments: [(1, (2, 3))]) func h(…)`、`@Testing.Test func i()` | 名稱是 `a b c d 支付成功 raw name g h i` 與多行那支 | [[Issues/Swift測試有兩成多認不出來]];21 個專案的語料 |
| S8 | `func testPay()`、`@Test static func s() async throws` | 照舊認得 | 既有行為 |
| S8 | `func helper()`、`@Testable func x()`、`@Test struct Y {}`、註解裡的 `@Test func z()` | 不收 | 不是測試 |
| S8 | `@Test(` 後面接二十萬個左括號、沒關的字串、重複五千次的沒關標記 | 每種 2 秒內跑完 | 這支掃描每次健檢與推送前都跑 |
| S9 | 照 S9 清單逐處打開 | 每一處都有轉接指令的寫法;設定例能用 JSON 解析;寫明目的地必填、不要調大平行數、停用的測試不算 | 使用者照說明設定,寫漏就會用回舊寫法 |
| S10 | 停用的測試 | 合約測試閘不判綠 | 停用的測試守不住合約 |

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 先列測試、再拿完整名稱跑 | Apple 說明寫扁平清單可以交給 `-only-testing`;Tuist 測試分片同做法 | 實測 2026-12-24:讀 Xcode 27.3 的 `man xcodebuild`,10 種寫法餵回去;https://community.tuist.dev/t/rfc-test-sharding/929/6 |
| 用結果檔判通過與跳過 | 停用的測試印「跑了 1 支」、結束碼 0,只有結果檔分得出來 | 實測 2026-12-24:六種結果各跑一次並讀 `xcresulttool get test-results summary` |
| 做成轉接指令 | 既有的 `xcodebuild-sarif`、`dotnet-sarif` 都是這個形狀;各道檢查只認一條測試指令,不用改 | [[Systems/pitfalls-lint-adapter]] |
| 「沒跑成」走環境沒跑起來那張表 | Android 沒接裝置已是同一條路 | [[Systems/bound-tests-gate]] |
| 反引號名稱 | Swift 6.2 起函式名可以有空白與標點 | https://forums.swift.org/t/accepted-with-revision-se-0451-raw-identifiers/76387 |
| 新樣式的寫法 | 27235 個標記全部認得、原本認得的沒有少 | 實測 2026-12-24:21 個開源 iOS 專案 51621 支檔,新舊樣式各跑一次 |

## 實務隱患

- **併發**:同一個建置資料夾同時建置會失敗(見〈實測〉),判紅、不會假綠;說明文件寫明不要調大平行數。
- **效能**:每支綁定測試多列一次清單,約 2 到 5 秒;第一次的編譯本來就要付。測試很多的 App 沒量過,S10 在開源 App 上量。
- **安全**:方法名與完整名稱都以參數清單交給 Xcode,不經殼層。印出的外來文字照既有做法消毒。
- **相容**:既有設定檔不用改,照舊能用。樣式認得更多後,原本「不是真的測試」的綁定會變成認得;同名測試可能變多,碰到一半表內一半表外時會從判綠變成證不出,訊息會列出兩邊。
- **資料**:已排除——不寫專案檔案;清單與結果檔放暫存資料夾,跑完刪。
- **外部呼叫**:只叫本機的 Xcode,不連網(抓套件是 Xcode 自己的事,跟直接跑相同)。
- **守衛面**:認測試的樣式放寬,最壞是把不是測試的函式當成測試;擋的方式是仍要求標記或 `func test` 開頭,加上原有的檔案條件。

## 回退

還原這個提交。已改用轉接指令或 `{LUMOS}` 的設定檔,在舊版會找不到子命令而判紅,要改回 `xcodebuild … -only-testing:…`。綁了新認得寫法的合約,退版後會被說成不是真的測試。

## 審計修正紀錄
