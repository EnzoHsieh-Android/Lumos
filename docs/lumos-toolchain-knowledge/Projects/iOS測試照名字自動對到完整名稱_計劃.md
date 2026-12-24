---
type: project
status: done
created: 2026-12-24
updated: 2026-12-24
tags:
  - type/project
  - status/done
  - scope/guards-gates
lands_in:
  - Systems/test-profile-multiplatform
  - Systems/bound-tests-gate
  - Systems/lumos-cli-lifecycle
  - Systems/規格閘
  - Systems/guard-kill
  - Systems/xcodebuild-test轉接指令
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
- 失敗時的結束碼分不出原因,都沒有清單檔:編譯失敗 65、連結失敗 65、方案名打錯 65、找不到目的地 70(另一次量到 65)。只有編譯失敗會印「檔案:行:欄: error:」這種帶位置的行。
- 有一個測試包一載入就當掉時,結束碼照樣是 0,清單的 `errors` 有內容,那一包的測試整批不見、只剩一個測試包名。
- 測試計劃關掉的測試列在另一個清單 `disabledTests`。程式裡標了停用的(`@Test(.disabled("…"))`)照樣列在 `enabledTests`。

**拿完整名稱去跑**(`-only-testing:<完整名稱>`;`test-without-building` 與 `test` 都量過,列完接著跑都約 2 秒):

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
| 測試程式當掉(`fatalError`) | 65 | — | 失敗 1 |
| 標成已知問題 | 0 | — | 通過 0、預期失敗 1 |
| 帶參數的測試(三組輸入) | 0 | — | 通過 1 |

現有的檢查只看「印出跑了幾支」,前兩列會判綠。

**平行跑 XCTest 時不印支數**:方案或測試計劃開了平行執行時,只印 `Test case 'A.testPay()' passed on …`,沒有「Executed N tests」。結束碼 0、結果檔通過 2;合約測試閘只認支數那行,會判證不出。失敗那行照樣帶測試名與 `failed`。

**沒裝好 Xcode 時指令照樣在**:只有命令列工具的 Mac 上 `xcodebuild` 與 `xcrun` 都找得到,`xcodebuild -version` 回 1(「requires Xcode」)、`xcrun --find xcresulttool` 回 72。

**摘要最上層是每一支的總結**:測試計劃有兩個設定、同一支在其中一個跳過時,最上層是通過 1、跳過 0;分設定的那一段(`devicesAndConfigurations`)才看得到跳過 1。帶參數的測試只有部分輸入跳過或標成已知問題時,兩處都看不到。

**帶位置的錯誤行**:編譯錯誤是「路徑:行:欄: error:」,路徑可以有空白與中文;XCTest 斷言失敗是「路徑:行: error:」,沒有欄。`Package.swift` 寫錯也是有欄的那種,結束碼 74。

**`test-without-building` 不看原始碼有沒有變**:列完測試後,別人在同一個建置資料夾重建,接著跑的就是別人那份,壞的原始碼也會回 0。

**`swift test --filter` 收正規式**:名稱是 `` `pay a|b` `` 時,`|` 把樣式切成兩半,跑到的是 `otherb()`、回 0;跳脫 `|` 並容許反引號之後,跑到的就是那一支。

**同一個建置資料夾同時建置兩次會失敗**,Xcode 印「database is locked」、結束碼 65。合約測試閘預設一次跑一條,把 `bound_tests.parallel` 調大才會碰到;跟用不用轉接指令無關。

**認測試的樣式**:21 個開源 iOS 專案、51621 支 Swift 檔,剝掉註解後有 27235 個 `@Test` 標記。

| 樣式 | 認得幾個 |
|---|---|
| 現行 | 21192 |
| 新樣式(試作) | 27235 |

原本認得的,新樣式一個都沒少;試作最慢的一支檔(約 70 萬字)0.01 秒。

PRIOR-ART:Tuist 的測試分片一樣先叫 Xcode 列出測試、再把列出的名稱交給 `-only-testing`,並記下「不在類別裡的 Swift Testing 測試一定要帶尾巴的括號」(https://community.tuist.dev/t/rfc-test-sharding/929/6 )。Apple 的說明寫明扁平清單可以原樣交給篩選旗標。這裡採同一個做法。殺傷力那一段採 Stryker 的分法:測試執行出錯不算殺掉、也不算進分數(https://stryker-mutator.io/docs/mutation-testing-elements/mutant-states-and-metrics/ )。不採從原始碼推完整名稱:要處理巢狀、擴充、繼承與測試模組歸屬,等於重寫一個 Swift 剖析器。

RETIRE-IF:Xcode 能直接用方法名篩選、而且對不到時結束碼非 0;或已知的 iOS 消費專案到 2027-12-31 沒有一個用 `xcodebuild-test`。

## 範圍

1. 新增轉接指令 `lumos xcodebuild-test`:列出測試、用方法名對完整名稱、只跑對到的那幾支。
2. 轉接指令的結束碼只有三種意思:選到的每一支都通過才回 0;Xcode 的結束碼不是 0、而且有失敗的證據(帶位置的編譯錯誤,或結果檔有失敗)才回它的結束碼;其餘都是「沒跑成」,回 2 並講原因。
3. 規格閘與殺傷力驗證看得懂「沒跑成」:規格閘不當成新行為的紅燈,殺傷力驗證不當成抓到了。
4. 測試指令支援 `{LUMOS}` 佔位符,換成正在跑的這一份 lumos;初始化給 iOS 專案的預設指令改用轉接指令。
5. Swift 測試的認法補齊:標記括號裡再有括號、標記後面接別的屬性、中文與反引號名稱、泛型函式;反引號名稱用 `swift test` 跑時不會跑到別支。
6. 說明文件與筆記更新。 [noclause:只改文件,由 S9 人工核對]

## 做法

**轉接指令**(放在 `cmd_xcodebuild_sarif` 旁邊,沿用同一批小函式)

- 用法:`lumos xcodebuild-test --scheme <方案> --destination <目的地> --test <方法名> [--project … | --workspace …] [-- <額外的 xcodebuild 參數>]`。目的地必填,因為跑測試一定要指定裝置。
- 步驟:
  1. 列出測試(這一步會編譯)。清單的 `errors` 有內容就算沒跑成,印出原文:壞掉的測試包整批不在清單裡,往下跑會漏掉它。
  2. 清單裡每個名稱取最後一段的函式名,跟 `--test` 逐字比。切斜線與去掉結尾那一組參數括號時,只看反引號外面的字;再去掉反引號。同名的全部選上。同名的任何一支被測試計劃關掉,就算沒跑成。
  3. 用 `xcodebuild test` 跑選到的完整名稱。不用 `test-without-building`:它不看原始碼有沒有變(見〈實測〉),`test` 會自己先補建置。
  4. 讀結果檔的摘要,照下面的表決定結束碼。
- 結束碼(紅要有證據,綠要每一支都過,其餘都是沒跑成):

| 情況 | 回 |
|---|---|
| 結束碼 0,失敗 0、跳過 0,通過數不少於選到的支數,而且每個裝置與設定的跳過、預期失敗都是 0 | 0 |
| 結束碼非 0,而且輸出有帶位置的編譯錯誤(行首起「路徑:行:欄: error:」,路徑可含空白;`Package.swift` 的不算,那是設定錯),或結果檔的失敗數大於 0 | Xcode 的結束碼 |
| 其他:名字沒對到、有任何一支跳過或被關掉、方案名或目的地打錯、連結失敗、建置資料夾被鎖、清單或結果檔讀不懂、找不到 Xcode、參數給錯 | 2 |

- 同名的要全部通過才算,理由同 C#(`_choice_cs_no_result` 對同名跨類別也要求全部執行過):合約只寫方法名,一支通過、一支停用時,分不出守著的是哪一支。
- 兩次叫 Xcode 給一樣的方案、目的地與額外參數,所以用的是同一個建置資料夾。不另開新的:測試要快。
- 兩次的輸出都原樣放行(殺傷力驗證靠裡面的測試名),工具同時留一份來找編譯錯誤。
- 回 0 時自己多印一行 `Executed N tests(lumos 讀結果檔)`,N 是結果檔的通過數。合約測試閘認得這種支數行;Xcode 平行跑時自己不印,只靠它的字會把全過的測試判成證不出。
- 清單與兩次的結果檔都寫進專用的暫存資料夾,名字用固定開頭 `lumos-xctest-`,跑完刪。外層逾時會整組強制結束、來不及刪,所以開跑前先用 `_isolated_worktree_sweep` 清掉同開頭、超過一天的。
- 額外參數裡不准再給 `-only-testing`、`-skip-testing`、列測試的那幾個旗標、結果檔位置,以及方案、專案、工作區、目的地:跟工具自己給的會互相打架。`-quiet` 也不准:它會把測試名藏起來,殺傷力驗證就歸不了因。
- 叫 Xcode 時用 `_git_foreign_env()` 的環境,理由同 [[Systems/pitfalls-lint-adapter]] 記的那條(推送掛鉤帶的 git 變數會讓抓套件失敗)。
- 回 2 的每一種情況,最後一行都以固定開頭 `擋下:xcodebuild-test 沒跑成:` 加原因印在標準錯誤;少給參數、旗標打錯也走這個出口,包括必填都給了、另外多一個不認得的旗標(那種是最上層的參數解析在報錯,不經過子命令自己的)。印之前先把已放行的輸出送完、前面補換行,保證這一行自成一行:閘讀的是兩個輸出合在一起的檔。
- 固定開頭定成一個常數、判斷有沒有這一行抽成一支函式,規格閘與殺傷力驗證都叫它。
- 有沒有 Xcode 用實際叫一次判:開跑前跑 `xcodebuild -version` 與 `xcrun --find xcresulttool`,指令不在或任一個結束碼非 0,原因就是「找不到 Xcode」。`_xcb_refuse` 只看指令在不在,在 Mac 上判不出來,不沿用那一段。
- Xcode 說找不到指定的目的地(輸出有「Unable to find a device matching the provided destination specifier」)時,原因是「找不到目的地」。

**各道檢查怎麼看「沒跑成」**

- 規格閘:`_run_no_result` 加 `swift-xctest` 一支,行首有固定開頭就是「沒有測試結果」。既有的路會改判證不出,原因帶指令與輸出最後幾行;推送前碰到時照擋、照記漏網(測試被停用是下游抓到的洞)。
- 只有「找不到 Xcode」與「找不到目的地」進 `_ENV_MISSING_EVIDENCE`(樣式是固定開頭加這幾個字),那是機器的問題,跟 Android 沒接裝置一樣照擋、不記漏網;`_run_no_result` 對這兩種不算。
- 殺傷力驗證:套上壞法那一次,輸出行首有固定開頭就記 `error`、說明帶那一行,不去找測試名歸因。原本只要結束碼非 0 就算抓到,而 Xcode 印的「0 failures」含有 FAIL 這個字,會被當成強證據。
- 合約測試閘不改:結束碼非 0 照舊判紅擋下、印原因,跟 Gradle 一支都沒跑時同一個待遇。不照 C# 走判定表:C# 那條是閘自己在指令後面加結果檔參數再讀;這裡要先列測試才知道跑哪些,結果只有轉接指令讀得到。

**`{LUMOS}`**

- 在 `_run_cmd_expand` 裡換,值跟整專案命令的同名佔位符一樣:這個 Python 加這支主程式,兩個各自加過引號的詞。整專案命令裡組這個值的那一行抽成共用函式,Windows 上換成既有的 `_cmd_arg_quote`。
- 它是兩個詞,所以不走 `{python}` 那條「照引號狀態跳脫」的路;寫在引號裡會壞:說明文件寫明不要包引號,健檢也照整專案命令那邊的偵測(`_lintproject_cmd_issues`)點名,兩邊共用同一段判斷。
- 用它而不用 `lumos` 四個字的理由:全機安裝的那一份可能比跑檢查的這一份舊,沒有這支子命令。

**認測試的樣式**

- 重寫 `SWIFT_TEST_RE`:標記的括號收巢狀(到五層)與字串;標記與 `func` 之間收任意屬性與修飾詞;名稱收中文與反引號;`func` 名後收泛型參數。只有一個擷取群組,反引號由既有的 `_test_name_of_match` 拆。它存成樣式字串,載入設定時才編:不回溯的量詞 Python 3.11 起才有,在模組載入時編會讓舊版連檔都載不進來。
- 標記的括號比不成時,退回舊寫法「到第一個右括號為止」:以前認得的不能變成認不得。配對途中碰到下一個 `@Test` 就放棄、走這條退路:不然正規式字面值裡單邊的括號會讓配對一路吃到後面另一支測試,中間的測試全部不見。用隨機拼出的 6 萬份假檔跟舊寫法比,剩 3 支舊的認得而新的認不得,都要同時有「帶單獨引號的正規式字面值」與「多行字串裡的右括號」,不再處理。
- 全部用不回溯的量詞,並用大輸入測試守著線性時間。
- 標記與 `func` 之間的屬性不收 `@Test` 自己:不然連續很多個沒接函式的 `@Test` 會慢成平方級(試作量到數量加倍、時間變四倍)。
- 單獨的 `func test…` 那一支也收反引號與泛型,其他不變。
- 測試指令含 `swift test` 時,`_run_cmd_expand` 把名稱裡的正規式字元跳脫(跟 Jest 那批用同一支);一般名稱跳脫前後一樣。初始化提示的套件指令改成容許反引號:`` swift test --filter '[./]`?{method}`?(\(|$)' ``。

## 不做

- 不從輸出文字判通過或跳過:結果檔有現成的數字。
- 直接寫 `xcodebuild` 或 `swift test` 的測試指令,停用的測試照舊會被當成跑過;記成 [[Issues/停用的Swift測試會被當成跑過]],跟第 3 層測試防竄改一起處理。
- 不處理名稱裡有斜線的反引號測試:Xcode 自己就選不到,會回「沒跑成」。名稱裡有逗號、方括號或超過 200 字的也綁不了:合約標記自己就不收這些字,會說方法名不合法。
- 帶參數的測試只有部分輸入跳過或標成已知問題時,照樣算通過:結果檔的摘要看不出來。
- 照舊提示設好的 `swift test` 指令(篩選沒有容許反引號)對不到反引號名稱,判證不出;說明文件給新寫法。
- 清單不列的測試(`private func test…`、帶參數的 XCTest)如果剛好有同名的另一支,工具看不出來,只會跑另一支。這種函式 Xcode 本來就不會跑。
- 不認這幾種寫法,綁了會說不是真的測試:標記與 `func` 之間夾 `#if`、引數裡的正規式字面值有不成對的右括號(不成對的左括號,只有前面沒有別的右括號時認得)、引數裡的正規式字面值或字串插值裡面又寫著 `@Test`、泛型參數裡有函式型別、超過兩千字的多行原始字串(單行是一千字)而且裡面又有右括號。前三種在 21 個專案裡一個都沒有。原始字串裡有 `/*` 時,剝註解會把後面剝掉,也是同樣結果。
- 不替同時建置排隊;說明文件寫明 iOS 平台不要把 `bound_tests.parallel` 調大。
- 不加「只看某個測試模組」的旗標:同名測試全部跑,跟其他語言的篩選一致。

## 驗收條款

- [S1] 當 `--test` 給的名字在清單裡對到一支或多支時,`xcodebuild-test` 應 把每一支的完整名稱原樣各用一個 `-only-testing` 交給 Xcode、只跑那些;名字只是別支測試的開頭或結尾時 應 不選那一支 [test:t_xcodebuild_test_selects] [scope:1]
- [S2] 當兩次叫 Xcode 時,`xcodebuild-test` 應 帶同樣的方案、專案或工作區、目的地與額外參數,環境裡沒有指到使用者 repo 的 git 變數,而且兩次印的東西都原樣出現在自己的輸出裡;回 0 時 應 多印一行合約測試閘認得的支數 [test:t_xcodebuild_test_args] [scope:1]
- [S3] 當 Xcode 的結束碼不是 0,而且輸出有帶位置的編譯錯誤或結果檔有失敗時,`xcodebuild-test` 應 回同一個結束碼;列測試失敗時 應 不再叫第二次 [test:t_xcodebuild_test_exit_codes] [scope:2]
- [S4] 當結果不是每一支都通過、又不屬於 S3 時(各種情況見〈做法〉的表),`xcodebuild-test` 應 回 2,標準錯誤最後一行以固定開頭講出是哪一種 [test:t_xcodebuild_test_not_run] [scope:2]
- [S5] 當 Swift 測試的輸出行首有那個固定開頭時,規格閘 應 判證不出、原因看得到那一行,推送前 應 照擋並記漏網;原因是找不到 Xcode 或找不到目的地時 應 判證不出、印環境沒跑起來那一句,推送前 應 照擋、不記漏網;斷言失敗與編譯失敗 應 照舊判紅 [test:t_xcodebuild_test_spec_gate_weak] [scope:3]
- [S6] 當測試指令有 `{LUMOS}` 時,`_run_cmd_expand` 應 換成這個 Python 與這支主程式兩個詞、路徑有空白也不會拆開;沒有時 應 輸出跟改之前相同;佔位符被包在引號裡時,健檢 應 點名 [test:t_run_cmd_lumos_token] [scope:4]
- [S7] 當初始化替 iOS 專案產設定時,預設測試指令 應 是轉接指令、帶 `{method}`、不再要使用者填測試模組與類別 [test:t_swift_init_run_cmd_package_vs_xcode] [scope:4]
- [S8] 當 Swift 測試用預期值表列的寫法時,`SWIFT_TEST_RE` 應 認得並給出正確名稱;不是測試的寫法 應 不收;大輸入 應 在時限內跑完 [test:t_swift_test_re_forms] [scope:5]
- [S9] 當實作完成時,`skills/lumos-project-notes/reference.md` 的 iOS 設定例、〈測試棧 profile〉、子命令全覽,`commands/07-安裝維運.md`、`ARCHITECTURE.md` 的命令數與轉接指令名單、命令總表的說明、`lands_in` 各篇筆記 應 都講到轉接指令,而且不再說 `xcodebuild` 一列只跑得到一個類別是無解的;`commands/INDEX.md` 應 不動(只剩 2 個字的額度);說明文件 應 寫明 `{LUMOS}` 不要包引號、`swift test` 收反引號名稱的新寫法;`SWIFT_TEST_RE` 那一列設定上方的註解 應 改掉「跑單支」那句;`Issues/Swift測試有兩成多認不出來` 應 結案,`Projects/iOS多模組依模組選測試指令_計劃` 同一件事的回頭條件 應 收掉,總路線 應 記進度 [manual:逐處打開核對,設定例用 JSON 解析一次,記進驗證紀錄] [scope:6]
- [S11] 當殺傷力驗證套上壞法後,輸出行首有那個固定開頭時,`guard kill` 應 記 `error` 並帶那一行,不記抓到了;沒有固定開頭的失敗 應 照舊歸因 [test:t_xcodebuild_test_guard_kill_not_run] [scope:3]
- [S12] 當測試指令含 `swift test`、測試名有正規式字元時,`_run_cmd_expand` 應 把那些字元跳脫;其他 Swift 指令 應 原樣代入 [test:t_swift_test_filter_escapes_name] [scope:5]
- [S14] 當初始化碰到純 Swift 套件時,提示的 `swift test` 指令 應 跑得到一般名稱與反引號名稱,而且不連到名字更長的測試 [test:t_swift_package_hint_matches_raw_names] [scope:5]
- [S13] 當 `xcodebuild-test` 跑完時,暫存資料夾 應 被刪掉;開跑前 應 清掉同開頭、超過一天的,一天內的不動 [test:t_xcodebuild_test_tempdir] [scope:1]
- [S10] 當真的 Swift 專案把測試指令設成轉接指令時,合約測試閘 應 對兩個不同類別的綁定測試都判綠、停用的那支不判綠,殺傷力驗證 應 把正式碼改壞後判「抓到了」、改壞後變成跳過的不判「抓到了」 [manual:在自造專案與一個開源 App 上實跑,輸出重點寫成驗證紀錄] [scope:1]

## 預期值表

清單例:`OtherTests/OtherX/testPay()`、`PayTests/PayX/testPay()`、`PayTests/PayX/testPayLater()`、`PayTests/S/Inner/deep()`、`PayTests/S/arg(n:m:)`、`PayTests/支付成功()`、``PayTests/`raw name with space`()``、``PayTests/`pay (x)`()``、`PayTests/Old/testOld`。

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | `--test testPay` | 選 `OtherTests/OtherX/testPay()` 與 `PayTests/PayX/testPay()`,不選 `testPayLater` | 合約只寫方法名;其他語言的篩選也是同名全跑 |
| S1 | `--test deep`、`arg`、`支付成功`、`raw name with space`、`pay (x)`、`testOld` | 各選恰好一支,完整名稱逐字照清單 | 實測:原樣餵回去才選得到 |
| S1 | `--test Pay`、`--test S`、`--test pay` | 沒對到 | 類別名與片段不是測試名 |
| S1 | 兩份測試計劃都列同一支 | 只給一次 | 清單照測試計劃分組,同一支會重複 |
| S2 | `--workspace A.xcworkspace -- -skipMacroValidation`,環境帶 `GIT_DIR` | 兩次都有 `-workspace A.xcworkspace`、`-skipMacroValidation`;環境沒有 `GIT_DIR`;假 Xcode 印的「Executed 1 test」看得到 | 抓套件的 git 會跑到使用者的 repo(既有事故) |
| S2 | 假 Xcode 回 0、只印 `Test case 'A.testPay()' passed`,摘要通過 2 | 輸出有 `Executed 2 tests`;拿這份輸出問 `_ran_evidence_check` 說有跑過 | 實測:平行跑時沒有支數行 |
| S3 | 列測試回 65,輸出有 `/a b/中文/T.swift:3:26: error: …`;或 `/a/c.c:1:10: fatal error: …` | 都回 65 | 路徑含空白與 C 檔的編譯失敗也是紅 |
| S3 | 列測試回 65,輸出有 `/a/T.swift:3:26: error: cannot find 'x'` | 回 65,只叫了一次 | 編譯失敗照舊是紅 |
| S3 | 跑測試回 65,摘要失敗 1 | 回 65 | 斷言失敗與測試當掉是紅 |
| S4 | 列測試回 65,輸出是 `xcodebuild: error: … does not contain a scheme`;回 70 找不到裝置;`database is locked`;連結失敗 | 都回 2,原因帶 Xcode 的結束碼與那一行錯誤 | 實測:結束碼分不出;設定錯不是新行為的紅 |
| S4 | 跑測試回 65,摘要失敗 0、沒有編譯錯誤 | 回 2 | 沒有失敗的證據 |
| S4 | 列測試回 74,輸出有 `/a/Package.swift:3:42: error: …`;列測試回 65,只有 `/a/T.swift:31: error: …`(沒有欄) | 都回 2 | 設定檔寫錯不是新行為的紅;沒有欄的不是編譯錯誤 |
| S4 | 摘要最上層通過 1、跳過 0,但其中一個設定跳過 1 | 回 2 | 有一個設定沒守著 |
| S4 | 指令都在,`xcodebuild -version` 回 1 | 回 2,原因是找不到 Xcode,沒有列測試 | 實測:只裝命令列工具時的樣子 |
| S4 | 列測試回 0,`errors` 有一句「test runner crashed」 | 回 2,印出那一句,沒有往下跑 | 實測:壞掉的那包整批不在清單裡 |
| S4 | `--test nope` | 回 2,最後一行有固定開頭與 `nope` | 實測:Xcode 自己回 0 |
| S4 | 名字只在 `disabledTests`;或一支在 `enabledTests`、另一支同名在 `disabledTests` | 都回 2,列出關掉的是哪一支 | 關掉的測試守不住東西 |
| S4 | 選到 1 支,摘要通過 0、跳過 1 | 回 2,原因講跳過 | 實測:停用的測試印「1 test」、結束碼 0 |
| S4 | 選到 2 支,摘要通過 1、跳過 1 | 回 2,列出選到的兩支 | 分不出合約指的是哪一支;C# 同規則 |
| S4 | 選到 2 支,摘要通過 1、其他都是 0 | 回 2 | 有一支沒跑到 |
| S4 | 摘要通過 0、預期失敗 1 | 回 2 | 標成已知問題的測試沒有證明行為正確 |
| S4 | 結束碼 0,摘要通過 2、失敗 1 | 回 2 | 兩邊對不上,不能當綠 |
| S4 | 清單檔不在或不是 JSON,而結束碼 0;結果檔讀不懂 | 回 2 | 讀不懂不能當成通過 |
| S4 | 沒給 `--destination`;旗標打錯 `--tset`;必填都給、另外多一個 `--workspce` | 都回 2,合在一起讀的輸出最後一行以固定開頭起頭;前面的輸出沒換行時也一樣 | 參數錯也不是新行為的紅 |
| S4 | 額外參數有 `-only-testing:X/Y`;額外參數有 `-quiet` | 都回 2,沒有叫 Xcode | 兩份篩選會取聯集,跑到不該跑的;`-quiet` 會藏掉支數 |
| S5 | 結束碼 2,最後一行是固定開頭加「名字 nope 沒對到」 | 證不出,原因看得到 `nope`;推送前擋下並記一筆漏網 | 名字打錯不能當成「新行為還沒做」的紅;測試被停用是下游抓到的洞 |
| S5 | 固定開頭加「找不到 Xcode」;固定開頭加「找不到目的地」 | 證不出;推送前擋下、不記漏網 | 同 Android 沒接裝置 |
| S5 | 結束碼 65,輸出有 `✘ Test redOne() failed` | 紅 | 真的失敗 |
| S6 | `{LUMOS} xcodebuild-test --test {method}`,主程式路徑含空白 | 切詞後第一詞是 Python、第二詞是主程式完整路徑 | 同整專案命令的佔位符 |
| S6 | `run_cmd` 寫成 `'{LUMOS}' xcodebuild-test …` | 健檢點名不要包引號 | 整專案命令同樣的偵測 |
| S7 | 有 Xcode 專案檔的 iOS 專案 | 指令含 `{LUMOS} xcodebuild-test`、`--test {method}`,不含 `-only-testing` | 使用者不用再填類別 |
| S8 | `@Test(arguments: zip([1], [2])) func a(…)`、`@Test("pay (x)") func b()`、`@Test @MainActor func c()`、`@Test @available(iOS 17, *) func d()`、`@Test func 支付成功()`、``@Test func `raw name`()``、`@Test func g<T>(x: T)`、多行參數、`@Test(arguments: [(1, (2, 3))]) func h(…)`、`@Testing.Test func i()`、`@Test("""` 換行 `a (` 換行 `""") func l()`、`@Test(#"a "b" ("#) func j()`、`@Test func k<T: Sequence<Int>>(x: T)` | 名稱是 `a b c d 支付成功 raw name g h i j k l` 與多行那支 | [[Issues/Swift測試有兩成多認不出來]];21 個專案的語料 |
| S8 | `func testPay()`、`@Test static func s() async throws` | 照舊認得 | 既有行為 |
| S8 | `func helper()`、`@Testable func x()`、`@Test struct Y {}`、註解裡的 `@Test func z()` | 不收 | 不是測試 |
| S8 | `@Test(` 後面接二十萬個左括號、沒關的字串、重複五千次的沒關標記、五萬個不接函式的 `@Test`、兩萬組 `@Test` 接 `@MainActor` | 每種 2 秒內跑完 | 這支掃描每次健檢與推送前都跑 |
| S9 | 照 S9 清單逐處打開 | 每一處都有轉接指令的寫法;設定例能用 JSON 解析;寫明目的地必填、不要調大平行數、停用的測試不算、`{LUMOS}` 不要包引號、`swift test` 的新寫法;兩篇舊筆記不再有到期提醒 | 使用者照說明設定,寫漏就會用回舊寫法 |
| S10 | 停用的測試 | 合約測試閘不判綠 | 停用的測試守不住合約 |
| S11 | 壞法那次結束碼 2,輸出有「testPay skipped」「1 test skipped and 0 failures」與固定開頭 | `error`,說明有那一行 | 實測:這份輸出現在會被判成抓到了;Stryker 執行出錯不算殺掉 |
| S11 | 壞法那次結束碼 65,輸出有 `testPay` 與 `failed` | 抓到了 | 真的失敗照舊 |
| S12 | 名稱 `pay a\|b`,指令 `` swift test --filter '[./]`?{method}`?(\(\|$)' `` | 代入的名稱在直線前面多一個反斜線,其他字不變 | 實測:沒跳脫會跑到 `otherb()` |
| S12 | 名稱 `testPay`;名稱 `pay (x)` 而指令是 `xcodebuild-test` | 都原樣代入 | 一般名稱不受影響;轉接指令要逐字比 |
| S14 | 提示指令的篩選樣式,對 `PayTests.testPay()`、`PayTests.S/arg(n:)`、``PayTests.`raw name`()``、`PayTests.PayX/testPay` | 各自的名字對得到;`testPay` 對不到 `testPayLater()` | 實測:列出的名稱帶反引號 |
| S13 | 跑完一次;暫存區有兩天前與剛建的 `lumos-xctest-` 資料夾 | 自己的不見了、兩天前的不見了、剛建的還在 | 外層逾時會留下殘骸;同時跑的別人不能動 |

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 先列測試、再拿完整名稱跑 | Apple 說明寫扁平清單可以交給 `-only-testing`;Tuist 測試分片同做法 | 實測 2026-12-24:讀 Xcode 27.3 的 `man xcodebuild`,10 種寫法餵回去;https://community.tuist.dev/t/rfc-test-sharding/929/6 |
| 用結果檔判通過與跳過 | 停用的測試印「跑了 1 支」、結束碼 0,只有結果檔分得出來 | 實測 2026-12-24:六種結果各跑一次並讀 `xcresulttool get test-results summary` |
| 做成轉接指令 | 既有的 `xcodebuild-sarif`、`dotnet-sarif` 都是這個形狀;各道檢查只認一條測試指令,不用改 | [[Systems/pitfalls-lint-adapter]] |
| 「沒跑成」走既有的「沒有測試結果」判法 | Gradle 一支都沒跑、C# 沒有結果檔都走這一支;只有機器問題才進環境那張表 | [[Systems/規格閘]] |
| 紅要有失敗的證據 | 結束碼 65 同時代表編譯失敗、連結失敗、方案名打錯與測試失敗,分不出來 | 實測 2026-12-24:七種失敗各跑一次 |
| 殺傷力驗證把沒跑成記成 `error` | Stryker 把測試執行出錯列為無效、不算殺掉 | https://stryker-mutator.io/docs/mutation-testing-elements/mutant-states-and-metrics/ |
| 第二步用 `test` 不用 `test-without-building` | 後者不看原始碼有沒有變 | 實測 2026-12-24:列完後換別人的建置,壞的原始碼回 0;兩種都約 2 秒 |
| `swift test` 的名稱要跳脫 | `--filter` 收正規式 | 實測 2026-12-24:`pay a\|b` 跑到別支;https://github.com/apple/swift/blob/main/docs/Testing.md |
| 暫存資料夾固定開頭加事後清掃 | C# 結果夾同做法 | [[Systems/bound-tests-gate]] |
| 反引號名稱 | Swift 6.2 起函式名可以有空白與標點 | https://forums.swift.org/t/accepted-with-revision-se-0451-raw-identifiers/76387 |
| 新樣式的寫法 | 27235 個標記全部認得、原本認得的沒有少 | 實測 2026-12-24:21 個開源 iOS 專案 51621 支檔,新舊樣式各跑一次 |

## 實務隱患

- **併發**:同一個建置資料夾同時建置會失敗(見〈實測〉),算沒跑成;說明文件寫明不要調大平行數。別人剛好在「列完」與「跑」之間改了原始碼又建置時,第二步會照當下的原始碼補建置,跑的就是當下那一份;補建置與開始測試之間還有很短的空檔,跟直接寫 `xcodebuild test` 一樣,沒有量過。
- **效能**:每支綁定測試多列一次清單,約 2 到 5 秒;第一次的編譯本來就要付。測試很多的 App 沒量過,S10 在開源 App 上量。
- **安全**:方法名與完整名稱都以參數清單交給 Xcode,不經殼層。印出的外來文字照既有做法消毒。
- **相容**:既有設定檔不用改,照舊能用。樣式認得更多後,原本「不是真的測試」的綁定會變成認得;同名測試可能變多,碰到一半表內一半表外時會從判綠變成證不出,訊息會列出兩邊。
- **資料**:不寫專案檔案;清單與結果檔放暫存資料夾,跑完刪,逾時留下的下次開跑前清。
- **外部呼叫**:只叫本機的 Xcode,不連網(抓套件是 Xcode 自己的事,跟直接跑相同)。
- **守衛面**:同名測試裡有一支長期停用時,綁那個名字的合約會一直擋,要改名或刪掉停用的那支;訊息會列出是哪幾支。認測試的樣式放寬,最壞是把不是測試的函式當成測試;擋的方式是仍要求標記或 `func test` 開頭,加上原有的檔案條件。

## 回退

還原這個提交。舊版遇到新設定時的樣子,以及要做的事:

- **舊版不認 `{LUMOS}`**:殼層回「command not found」、結束碼 127。合約測試閘判紅、殺傷力驗證中止,都擋得住;但規格閘會把它當成新行為的紅而放行、留下紀錄。所以退版前先把設定檔改回 `xcodebuild … -only-testing:…`,舊版期間留下的規格閘紀錄要重跑。
- **團隊版本不一**:先讓每個人都升級,再改設定檔。
- **綁了新認得寫法的合約與計劃條款**:舊版會說不是真的測試,推送會被擋,風險低的計劃還會多記一筆漏網。退版前先把這些綁定改回一般名稱;誤記的用 `lumos loop escape --withdraw` 註銷。

## 審計修正紀錄

- r1(2026-12-24,6 席):30 條/blocking 16/全部折入;報告與重現見 `governance/review-reports/iOS測試照名字自動對到完整名稱/`。
- 最重的三條:壞法讓測試變成跳過時會被記成抓到了(輸入:`XCTSkip` 加「0 failures」→ 原設計判強證據,改後記 `error`);清單回 0 但有測試包當掉時判綠(改後算沒跑成);同名一支通過、一支停用時判綠(改後要全部通過)。
- r2(2026-12-24,3 席):10 條/blocking 3/全部折入。最重的兩條:平行跑 XCTest 時不印支數,全過的測試會一直被擋(輸入:兩支都過、只有 `passed on` 那種行 → 原設計判證不出,改後自己印支數);只裝命令列工具的 Mac 判不出沒有 Xcode,會被記成漏網(改後實際叫一次)。多印支數那行不加的最小解是強制關掉平行,但那會改掉專案自己的測試設定。
- 沒加新機制的部分:「沒跑成」改走既有判法,不另立一種。新增的只有「紅要有證據」這條判斷;不加它的最小解是原樣回結束碼,但方案名打錯會讓風險低的計劃過門。
