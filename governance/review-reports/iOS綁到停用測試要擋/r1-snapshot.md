---
type: project
status: doing
created: 2026-12-26
updated: 2026-12-26
tags:
  - type/project
  - status/doing
  - scope/guards-gates
lands_in:
  - Systems/bound-tests-gate
  - Systems/規格閘
related:
  - "[[Projects/iOS平移總路線_計劃]]"
  - "[[Projects/iOS跑過才算跑過_計劃]]"
  - "[[Projects/iOS測試照名字自動對到完整名稱_計劃]]"
  - "[[Issues/停用的Swift測試會被當成跑過]]"
---
# iOS綁到停用測試要擋_計劃

## 白話

[[Projects/iOS平移總路線_計劃]] 第 3 層第二塊。合約綁一支測試來守著;那支 Swift 測試如果早就停用,或跑到一半自己跳過,Xcode 的總結行照樣說「跑了 1 支」,合約測試閘就判綠。這次改成多看一眼「每一支測試各自的結果那一行」:認得出綁的那支被跳過、取消或標成已知問題,或單支跑時明顯跑到別支,就判證不出。

## 名詞

- **總結行**:測試跑完印的那一行支數,「Executed N tests」或「Test run with N tests」。
- **逐支結果行**:每一支測試各自印的結果,寫著名字與通過、跳過、取消、失敗。
- **顯示名稱**:`@Test("滿額免運") func freeShip()` 引號裡那串。輸出裡印的是它,不是函式名。
- **單支跑、整套跑**:測試指令裡有 `{method}` 的是單支跑;沒有的是整套跑。
- **轉接指令**:`lumos xcodebuild-test`,自己讀 Xcode 的結果檔。
- **判證不出**:指令回成功,但看不出綁的那支有跑過;合約測試閘照擋(低風險的推送只提醒)。
- **弱證據**:規格閘對「證明不了」的叫法;推送前的規格閘對它照擋,並記一筆漏網。
- **殺傷力驗證、選擇點**:故意改壞程式、看測試抓不抓得到的兩道檢查。**基準**是改壞前先跑的那一次,要過才往下做。
- **截斷**:輸出超過 256×1024 字時,`_kill_cap` 留頭尾各一半,中段只挑符合樣式的行、最多 20 行,並插一行 `...[truncated N bytes]...`。判「被截斷過」就認這個記號。

## 需求原話

- 2026-12-18:「IOS同樣要適配多模組」
- 2026-12-26:「繼續」(回覆編排者的提議:第 3 層第二塊,補上合約綁到早就停用或中途跳過的 Swift 測試仍被當成有守住的洞。編排者當時說打算改讀結果檔;實測後改成認逐支結果行,理由見〈實測〉)

## 實測(2026-12-26,Xcode 27.3、Swift 6.4.4,自造的套件,在 Mac 上跑)

四種跑法:`swift test`、`swift test --parallel`、`xcodebuild test` 不平行、`xcodebuild test` 平行。

**單獨跑一支時的逐支結果行**(結束碼都是 0,總結行都寫 1 支):

| 測試 | `swift test` 與不平行的 Xcode | 平行的 Xcode |
|---|---|---|
| XCTest 丟 `XCTSkip` | `Test Case '-[PayTests.PayX testSkip]' skipped (0.001 seconds).` | `Test case 'PayX.testSkip()' skipped on 'My Mac - xctest (76947)' (0.002 seconds)` |
| `@Test(.disabled("off"))` | `➜ Test stOff() skipped: "off"` | `Test case 'stOff()' skipped on …` |
| `@Test(.enabled(if: false))` | `➜ Test stCond() skipped.` | `Test case 'stCond()' skipped on …` |
| 測試裡叫 `Test.cancel("mid")` | `➜ Test stCancel() was cancelled after 0.001 seconds: "mid"` | `Test case 'stCancel()' skipped on …` |
| `withKnownIssue` | `━ Test stKnown() passed after 0.001 seconds with 1 known issue.` | `Test case 'stKnown()' recorded an expected failure on …` |
| `XCTExpectFailure` | `T.swift:8: Expected failure in -[PayTests.PayX testExpFail]: …`,後面照印 passed | `Test case 'PayX.testExpFail()' recorded an expected failure on …` |
| 有顯示名稱而且停用 | `➜ Test "自訂名字" skipped.`(沒有函式名) | `Test case 'stNamed()' skipped on …` |
| 整個 `@Suite` 停用 | `➜ Suite Off skipped: "whole"` 與 `➜ Test inOff() skipped: "whole"` | `Test case 'Off/inOff()' skipped on …` |

- 不平行的 Xcode 在符號前面多印看不見的零寬空白。
- 通過的長相:`Test Case '-[PayTests.PayX testOk]' passed (…`、`✔ Test stOk() passed after …`、`✔ Test stArg(n:) with 2 test cases passed after …`、`Test case 'PayX.testOk()' passed on …`。
- 反引號名稱印成 `Test "raw name with space" passed after …`,平行時是 `` Test case '`raw name with space`()' passed on … ``。中文、非同步、繼承來的、巢狀在 `struct` 裡的,印的都是函式名。
- 只取消其中一組輸入的參數化測試:不平行時整支印 passed,看不出來;平行時每組一行,看得到 skipped。

**結果檔不能代替這些行**:

- `swift test --xunit-output` 不平行時不寫 XCTest 那份;平行時寫了,但跳過的 XCTest 沒有任何記號。取消的 Swift Testing 測試在它那份寫成沒跳過。
- Xcode 的結果檔要在指令裡多給參數才拿得到,閘不知道使用者的指令包了幾層(`make`、`fastlane`)。

**`swift test --filter` 不分大小寫、比對部分字串**:

- `--filter stOk` 連 `testOk` 一起跑;`--filter testSkip` 連 `testSkipIf` 一起跑。
- 所以綁的那支沒有被編進來時,別支通過也會被當成有守住。

PRIOR-ART:swift-testing 原始碼寫明總結行的支數是「開始或跳過的測試數」(https://github.com/swiftlang/swift-testing/blob/main/Sources/Testing/Events/Recorder/Event.HumanReadableOutputRecorder.swift ),所以它不能證明跑過;跳過、取消、通過三種逐支結果行也是同一支檔印的。輸出整理工具 xcbeautify 用同一組逐支結果行認跳過與通過(https://github.com/cpisciotta/xcbeautify/blob/main/Sources/XcbeautifyLib/CaptureGroups.swift )。採同一個做法,不另讀結果檔(理由見〈實測〉)。

RETIRE-IF:`swift test` 能寫出含跳過與取消的機器可讀結果、而且閘拿得到;或 Swift 的合約測試一律改走轉接指令。

## 範圍

1. 合約測試閘判 Swift 測試時,除了總結行,再看綁的那支的逐支結果行:跳過、取消、標成已知問題,都判證不出。
2. 單支跑、輸出沒有被截斷時,印了逐支結果行卻沒有綁的那支通過的行,判證不出(跑到的是別支)。例外:只有顯示名稱的測試在跑而且都通過,就照舊。
3. 輸出太長被截斷時,跳過的那些行要留下來。
4. 說明文件與筆記跟著改:[[Systems/bound-tests-gate]] 講停用測試的那條 RULE 與「閘本身不改」那條 WHY、[[Systems/xcodebuild-test轉接指令]] 講直接寫指令會判綠的那一句、筆記技能參考檔講 Swift 停用測試的那一句;[[Issues/停用的Swift測試會被當成跑過]] 結案並改掉「由閘自己讀結果檔」的說法。 [noclause:只改筆記與說明]

## 做法

- 新增一支函式,放在 `_ran_evidence_check` 旁邊:輸入測試格式、輸出、測試名、是不是整套跑;回空字串(沒有意見)或證不出的原因。`_run_bound_tests` 在結束碼 0、不是 C# 時先問它,有原因就判證不出,沒有才照舊看總結行。只有 `swift-xctest` 會問。
- 讀行:去色碼後逐行比,樣式都從行首錨起。三種:
  1. XCTest 與平行 Xcode 的 `Test Case '…' <結果>`、`Test case '…' <結果>`。
  2. `<檔案>:<行號>: Expected failure in -[類別 方法]:`(檔案路徑可以有空白)。
  3. Swift Testing 的 `Test <名字> <結果>`,行首只准符號與空白,上限 12 個,跟總結行那條樣式同一個規矩。名字是「函式名加括號」或「引號包著的字」。結尾有 `known issue` 的算標成已知問題。
- 取函式名:`-[類別 方法]` 取最後一段;`類別.方法()`、`套件/方法(參數:)` 先交給 `_xct_method`(切斜線、去參數括號、拆反引號),原本沒有反引號的再取最後一個點後面那段(`_xct_method` 不切點)。跟綁的名字逐字比,分大小寫。引號包著的字也比一次,因為反引號名稱這樣印。
- 判法(先中的為準):

| 順序 | 情況 | 單支跑 | 整套跑 |
|---|---|---|---|
| 1 | 綁的那支有任何一行是跳過、取消、已知問題 | 證不出 | 證不出 |
| 2 | 輸出被截斷過 | 照舊看總結行 | 照舊看總結行 |
| 3 | 一行逐支結果都沒有 | 照舊看總結行 | 照舊看總結行 |
| 4 | 綁的那支有通過的行 | 照舊看總結行 | 照舊看總結行 |
| 5 | 有顯示名稱的測試通過,而且沒有任何一支有顯示名稱的測試是跳過、取消或已知問題 | 照舊看總結行 | 照舊看總結行 |
| 6 | 其餘 | 證不出 | 照舊看總結行 |

- 第 1 列:同名的一支通過、一支停用也算證不出。理由同轉接指令,以及 C# 對跨類別同名的規矩:合約只寫名字,分不出守著的是哪一支。同一支參數化測試只有部分輸入跳過時,平行的 Xcode 每組印一行,也落在這一列。
- 第 5 列:有顯示名稱的測試印不出函式名,單支跑時通過的那支多半就是綁的;同時又有顯示名稱的被跳過,就分不出誰是誰,落到第 6 列。停用的那支有顯示名稱、篩選又連到別支時,不論別支有沒有顯示名稱,都是第 6 列擋。
- 原因的寫法:先講怎麼修,再附那一行原文(消毒、截長)。
  - 第 1 列:把停用或跳過拿掉、或改綁一支真的會跑的;同名的有一支停用時,改名或刪掉那支。
  - 第 6 列:核對綁的名字有沒有被編進這個測試目標;`swift test` 的篩選會連到名字相近的測試;分不出來時改用 `lumos xcodebuild-test`。
- 原因以固定標記「逐支結果:」開頭(比照 C# 的「結果檔:」)。兩個讀者要認它:
  - 規格閘的 `_spec_gate_verdict` 原樣回這段說明,判弱證據;不認的話會蓋成「一支都沒跑到(匯入錯、檔名錯、環境缺?)」,指錯方向。推送前規格閘照舊擋。
  - 合約測試閘組訊息時原樣用,不套「看不到有跑過任何測試」那句,也不印「設定檔在 test.run_cmd」那句(算「其他種類的證不出」時把這種排除)。
  - 兩個印訊息的地方(`cmd_bound_tests` 與推送前的 `_cl_say_bound`)的標題寫「證不出它真的跑過任何一支測試」「其實一支都沒跑」,對這種不對。證不出的全是這種時,標題改成「綁的那支測試沒有真的通過」。判定字典多帶一個布林欄給它們看;混著別種時標題照舊。
  - 都只看說明的開頭,不進 C# 的原因碼旁路:那本會寫進治理帳的 C# 欄位。
- 截斷:合約測試閘交給 `_kill_cap` 的樣式,Swift 改成「總結行」或「跳過、取消、已知問題的逐支結果行」。只改這裡用的樣式,不併進「跑過的證據」那條,不然跳過的行會被當成跑過。`_kill_cap` 比的是沒去色碼的原文,所以樣式的行首要吃色碼。20 行的名額兩種共用。
- 轉接指令的輸出也會經過這支函式。它回 0 時選到的每一支都通過,只有一種情況這裡比它嚴:參數化測試部分輸入跳過,它看不出來,平行時這裡看得到、會擋。這是要的:少測了幾組輸入。

## 不做

- 不改殺傷力驗證與選擇點。它們碰到綁停用測試時,現在是這樣:
  - 單支跑、只跑到那一支:改壞了也照過,判「沒抓到」。
  - 用轉接指令:基準就過不了,中止。
  - 整套跑,或 `swift test` 的篩選連到別支:別支紅了會算抓到。這個洞跟停用無關,任何綁定都有;這次不處理。
- 不把平行 Xcode 的 `passed on` 當成跑過的證據:那時沒有總結行,照舊判證不出。放寬證據是另一件事。
- 不從原始碼反查顯示名稱對到哪支函式。
- 不處理「測試包進 Task 後斷言沒人等」([[Issues/Swift測試包進Task後斷言沒人等看不到]]):那是比原始碼的檢查,另外量過誤報再決定。
- 不處理 Android 與其他語言:Kotlin 的 JUnit 走 Gradle,輸出不同,沒有量過。

**看不到的**

- 有顯示名稱的測試停用、而整套跑時:輸出沒有函式名,照舊判綠。
- 參數化測試只取消其中一組輸入,不平行時整支印通過。
- 測試自己印字沒有換行、把逐支結果行擠到行中間:那一行認不得。認不得的是綁的那支的跳過行、而且沒有別的行時,照舊看總結行。
- 輸出整理工具改寫過這些行(例如 xcbeautify):認不得,照舊看總結行。
- 輸出超過上限時,中段的總結行加跳過行超過 20 行:多的那些看不到。

## 舊否決比對

- [[Systems/bound-tests-gate]] 有一條 WHY 寫「iOS 的合約測試建議走 xcodebuild-test,閘本身不改」,否決的是「像 C# 那樣由閘自己加結果檔參數再讀」。「閘本身不改」這半句這次改掉;否決的那個做法照舊不採,閘一樣不加參數、不讀結果檔。
- 同一篇的 RULE 說直接寫 `xcodebuild` 或 `swift test` 時,停用的測試會被判成有跑過,是輸出樣式判法的天花板。實測推翻了它:只看總結行才是天花板,逐支結果行分得出來。落地時改寫那條 RULE。
- [[Projects/iOS跑過才算跑過_計劃]] 不採結果檔的理由(純套件不開模擬器時不產結果檔)仍成立。

## 驗收條款

- [S1] 當綁的那支 Swift 測試在輸出裡的逐支結果行是跳過(XCTest、Swift Testing、平行 Xcode 三種印法),而結束碼是 0,系統應判證不出,說明帶那一行與怎麼修 [scope:1] [test:t_swift_bound_skipped_unproven]
- [S2] 當綁的那支的逐支結果行是取消、標成已知問題或預期失敗,而結束碼是 0,系統應判證不出 [scope:1] [test:t_swift_bound_cancelled_known_unproven]
- [S3] 當同名的測試一支通過、一支跳過,系統應判證不出 [scope:1] [test:t_swift_bound_skipped_unproven]
- [S4] 當單支跑、輸出沒有被截斷、有逐支結果行,但沒有一行是綁的那支通過,也沒有顯示名稱的測試通過,系統應判證不出,說明講跑到的是別支 [scope:2] [test:t_swift_bound_other_test_unproven]
- [S5] 當單支跑、輸出沒有被截斷、綁的那支沒有通過的行,而顯示名稱的測試有通過也有跳過,系統應判證不出 [scope:2] [test:t_swift_bound_other_test_unproven]
- [S6] 當綁的那支有通過的行(反引號、中文、非同步、參數化、巢狀、平行 Xcode 各種印法),別支被跳過,系統應照舊判綠 [scope:1] [keeps] [test:t_swift_bound_pass_stays_green]
- [S7] 當輸出一行逐支結果都沒有,系統應照舊只看總結行 [scope:2] [keeps] [test:t_swift_bound_pass_stays_green]
- [S8] 當整套跑、綁的那支沒有任何逐支結果行,系統應照舊只看總結行 [scope:2] [keeps] [test:t_swift_bound_whole_suite]
- [S9] 當整套跑、綁的那支被跳過,系統應判證不出 [scope:1] [test:t_swift_bound_whole_suite]
- [S10] 當輸出長到被截斷、綁的那支跳過的那一行落在中段,系統應照樣判證不出 [scope:3] [test:t_swift_bound_truncated_output]
- [S11] 當單支跑、輸出長到被截斷、沒看到綁的那支的任何一行,系統應照舊看總結行 [scope:3] [keeps] [test:t_swift_bound_truncated_output]
- [S12] 當測試格式不是 Swift,而輸出裡有同樣的字,系統應照舊判定 [scope:1] [keeps] [test:t_swift_bound_pass_stays_green]
- [S15] 當 Swift 的證不出原因來自逐支結果行,系統應讓規格閘與合約測試閘都原樣印出那段原因,標題講綁的那支沒有真的通過,而且不印改測試指令設定的那句 [scope:1] [test:t_swift_bound_reason_shown]
- [S16] 當參數化測試在平行的 Xcode 裡一組通過、一組跳過,系統應判證不出 [scope:1] [test:t_swift_bound_skipped_unproven]
- [S13] 當輸出是 25 萬字的刁鑽內容(很長的一行、很多符號、很多沒收尾的引號),系統應在 2 秒的處理器時間內判完 [scope:1] [test:t_swift_bound_long_output_fast]
- [S14] 當在 Mac 上用真的 `swift test` 與 `xcodebuild test` 各跑停用、跳過、通過一支,系統應給出跟預期值表一致的合約測試判定 [scope:1] [manual:用自造套件真跑一次,輸出存進卷證]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 綁 `testSkip`;`Test Case '-[PayTests.PayX testSkip]' skipped (0.001 seconds).` 加「Executed 1 test, with 1 test skipped」 | 證不出 | 實測 2026-12-26:`swift test --filter` 與 `xcodebuild -only-testing` 各跑一次 |
| S1 | 綁 `stOff`;`➜ Test stOff() skipped: "off"` 加「Test run with 1 test in 0 suites passed」 | 證不出 | 實測 2026-12-26:`swift test --filter stOff` |
| S1 | 綁 `testSkip`;`Test case 'PayX.testSkip()' skipped on 'My Mac - xctest (76947)' (0.002 seconds)`,另補一行「Executed 1 test」 | 證不出,原因是跳過 | 實測 2026-12-26:平行的 Xcode;補的那行是為了證明擋下的不是「沒有總結行」 |
| S1 | 綁 `stCond`;行首有零寬空白的 `➜ Test stCond() skipped.` | 證不出 | 實測 2026-12-26:不平行的 Xcode |
| S2 | 綁 `stCancel`;`➜ Test stCancel() was cancelled after 0.001 seconds: "mid"` | 證不出 | 實測 2026-12-26 |
| S2 | 綁 `stKnown`;`━ Test stKnown() passed after 0.001 seconds with 1 known issue.` | 證不出 | 實測 2026-12-26;轉接指令對預期失敗也算沒跑成([[Projects/iOS測試照名字自動對到完整名稱_計劃]]) |
| S2 | 綁 `testExpFail`;`T.swift:8: Expected failure in -[PayTests.PayX testExpFail]: …`,後面有 passed 那行 | 證不出 | 實測 2026-12-26 |
| S3 | 綁 `testSame`;`PayX` 的通過、`PayY` 的跳過 | 證不出 | 實測 2026-12-26:兩個類別各一支同名;判法比照轉接指令 |
| S4 | 綁 `stOk`;只有 `Test Case '-[PayTests.PayX testOk]' passed` 與「Executed 1 test」 | 證不出,講跑到別支 | 實測 2026-12-26:`--filter stOk` 會連到 `testOk`;拿掉 `stOk` 自己那行 |
| S5 | 綁 `stNamed`;`✔ Test "甲" passed after …` 與 `➜ Test "自訂名字" skipped.` | 證不出 | 編排者推定:兩支都沒有函式名,分不出綁的是哪支 |
| S9 | 整套跑;`testSkip` 跳過,別支通過 | 綁 `testSkip` 證不出 | 實測 2026-12-26:整包跑的輸出 |
| S10 | 跳過那行前後各墊 20 萬字 | 證不出 | 編排者推定:截斷上限 256KB,取頭尾各半 |
| S16 | 綁 `argCancel`;`Test case 'argCancel(n:)' passed on …` 與 `Test case 'argCancel(n:)' skipped on …`,另補「Executed 1 test」 | 證不出 | 實測 2026-12-26:平行的 Xcode,兩組輸入取消一組 |
| S15 | 綁停用的測試,跑規格閘的判定與合約測試閘 | 弱證據與證不出,兩邊都看得到「逐支結果:」那段,標題是「綁的那支測試沒有真的通過」,沒有「設定檔在」 | 編排者推定:C# 的「結果檔:」同一個做法 |
| S13 | 五種 25 萬字輸入:一整行符號、一整行引號、一整行空白、`Test "` 重複、`Test Case '` 重複 | 各自 2 秒處理器時間內判完 | 編排者推定:比既有 jest 長行測試的 3 秒嚴一點 |
| S14 | 自造套件;`swift test --filter` 與 `xcodebuild test -only-testing` 各綁一支停用、一支丟 `XCTSkip`、一支通過 | 前兩支證不出、第三支綠 | 編排者推定:照 S1 與 S6 推出 |

**維持既有行為的例子**(要照舊,不是新行為):

- S6:綁 `disp`;`✔ Test "顯示 skipped." passed after 0.001 seconds.` → 綠(實測 2026-12-26:顯示名稱裡剛好有 skipped 字樣)
- S6:綁 `raw name with space`;`✔ Test "raw name with space" passed after …`,或 `` Test case '`raw name with space`()' passed on … `` 加總結行 → 綠(實測 2026-12-26)
- S6:綁 `testOk`;自己通過,`testSkip` 跳過 → 綠(實測 2026-12-26)
- S7:只有「Executed 1 test, with 0 failures」 → 綠([[Projects/iOS跑過才算跑過_計劃]] S4)
- S8:整套跑;`testOk` 沒有任何行,`testSkip` 跳過,總結行 5 支 → 綠(整套跑)(編排者推定:整套跑本來就證不出哪一支跑過,照舊)
- S11:綁的那支沒有行,別支有,前後各墊 20 萬字,尾端有總結行 → 綠(編排者推定:被截掉的可能就是綁的那支通過的行,不能怪它沒跑)
- S12:測試格式是 python,輸出有 `Test Case '-[A testX]' skipped` 與「1 passed」 → 綠(編排者推定:這支函式只管 Swift)

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 總結行不能當跑過的證據 | 支數是「開始或跳過的測試數」 | https://github.com/swiftlang/swift-testing/blob/main/Sources/Testing/Events/Recorder/Event.HumanReadableOutputRecorder.swift |
| 認逐支結果行 | 四種跑法都印;xcbeautify 認同一組 | 實測 2026-12-26:自造套件 24 支測試、四種跑法;https://github.com/cpisciotta/xcbeautify/blob/main/Sources/XcbeautifyLib/CaptureGroups.swift |
| 不讀 `swift test` 的結果檔 | 不平行時沒有 XCTest 那份;平行時跳過沒有記號;取消寫成沒跳過 | 實測 2026-12-26:`--xunit-output` 不平行 16 次、平行 1 次 |
| 已知問題也算證不出 | 轉接指令把預期失敗算沒跑成,兩條路要一致 | [[Projects/iOS測試照名字自動對到完整名稱_計劃]] |
| 同名要全部通過 | C# 與轉接指令同一個規矩 | [[Projects/CSharp綁定測試讀結果檔_計劃]] |
| 單支跑要看到綁的那支 | `--filter` 不分大小寫、比對部分字串 | 實測 2026-12-26:`--filter stOk` 跑到 `testOk` |
| 截斷時留下跳過的行 | 既有截斷就是用樣式留中段的行 | [[Systems/bound-tests-gate]] |

## 實務隱患

- **併發**:已排除:只讀一段已經收完的輸出,不開程序、不寫檔。
- **效能**:每支綁定多掃一次輸出(上限約 256KB),一次比一行;S13 用刁鑽輸入量。
- **安全**:測試自己可以印一行假的「通過」騙過第 4 列;能改測試的人本來就能讓它空過,這道檢查不防這個。原文印出前消毒。
- **相容**:原本判綠的可能變成證不出、推送被擋:綁到停用測試的、同名有一支停用的、篩選連到別支的。這是要的結果,說明帶修法。輸出格式跟著 Xcode 改版會變:全部認不得就退回現在的判法;只有綁的那支的通過行認不得、別支的還認得,會落到第 6 列誤擋,說明會叫人改用轉接指令。
- **資料**:已排除:不寫任何資料。
- **外部呼叫**:已排除:沒有。
- **守衛面**:會動到擋推送的閘。最怕誤擋真的通過的測試:第 4、5 列守著,S6 把量到的名字寫法全部釘住。

## 回退

還原這個提交即可,設定檔與筆記不用改。還原後綁到停用測試的合約又會判綠。

## 審計修正紀錄
