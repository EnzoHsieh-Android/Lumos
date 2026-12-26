---
type: project
status: done
created: 2026-12-26
updated: 2026-12-26
tags:
  - type/project
  - status/done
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

[[Projects/iOS平移總路線_計劃]] 第 3 層第二塊。合約綁一支測試來守著;那支 Swift 測試如果早就停用,或跑到一半自己跳過,Xcode 的總結行照樣說「跑了 1 支」,合約測試閘就判綠。這次改成多看一眼「每一支測試各自的結果那一行」:認得出綁的那支被跳過、取消或標成已知問題,或平行跑時根本不印它的結果,或單支跑時明顯跑到別支,就判證不出。

## 名詞

- **總結行**:測試跑完印的那一行支數,「Executed N tests」或「Test run with N tests」。
- **逐支結果行**:每一支測試各自印的結果,寫著名字與通過、跳過、取消、失敗。
- **開跑行**:`swift test --parallel` 對每一支 XCTest 只印 `[1/3] Testing PayTests.PayX/testSkip`,說它開始跑,不說結果。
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

**單獨跑一支時的逐支結果行**(結束碼都是 0;除了平行的 Xcode 沒有總結行,其餘總結行都寫 1 支):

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

- 上表第一欄只適用「不加 `--parallel`」的 `swift test`。加了之後:
  - **XCTest 一行逐支結果都沒有**,只有開跑行;通過與跳過長得一樣,也沒有「Executed N tests」。
  - Swift Testing 的行照印。所以套件裡只要有一支 Swift Testing 通過,總結行就成立,跳過的 XCTest 會被當成跑過。
  - 只有 XCTest 時沒有總結行,現在就已經判證不出。
- 不平行的 Xcode 在符號前面多印看不見的零寬空白。
- 參數化測試的行多一段組數:`━ Test stArgKnown(n:) with 2 test cases passed after 0.001 seconds with 2 known issues.`(已知問題有單數與複數)。
- `swift test -v` 對有顯示名稱的多印函式名:`➜ Test "自訂名字" (aka 'stNamed()') skipped: "off"`。
- 顯示名稱裡的引號不跳脫:`✔ Test "甲 "引號" skipped." passed after …`。反引號名稱可以帶單引號:`➜ Test "it's free" was cancelled after …`。
- 測試自己印字不換行時,結果行黏在後面:`dotTest Case '-[PayTests.PayX testNoisy]' passed (…`、`progress...✔ Test noisy() passed after …`。
- 通過的長相:`Test Case '-[PayTests.PayX testOk]' passed (…`、`✔ Test stOk() passed after …`、`✔ Test stArg(n:) with 2 test cases passed after …`、`Test case 'PayX.testOk()' passed on …`。
- 反引號名稱印成 `Test "raw name with space" passed after …`,平行時是 `` Test case '`raw name with space`()' passed on … ``。中文、非同步、繼承來的、巢狀在 `struct` 裡的,印的都是函式名。
- 參數化測試取消部分或**全部**輸入:`swift test`(平不平行都一樣)與不平行的 Xcode 整支印 passed,加 `-v` 也看不出來;平行的 Xcode 每組一行,看得到 skipped。

**結果檔不能代替這些行**:

- `swift test --xunit-output` 不平行時不寫 XCTest 那份;平行時寫了,但跳過的 XCTest 沒有任何記號。取消的 Swift Testing 測試在它那份寫成沒跳過。
- Xcode 的結果檔要在指令裡多給參數才拿得到,閘不知道使用者的指令包了幾層(`make`、`fastlane`)。

**`swift test --filter` 不分大小寫、比對部分字串**:

- `--filter stOk` 連 `testOk` 一起跑;`--filter testSkip` 連 `testSkipIf` 一起跑。
- 所以綁的那支沒有被編進來時,別支通過也會被當成有守住。

PRIOR-ART:swift-testing 原始碼寫明總結行的支數是「開始或跳過的測試數」(https://github.com/swiftlang/swift-testing/blob/main/Sources/Testing/Events/Recorder/Event.HumanReadableOutputRecorder.swift ),所以它不能證明跑過;跳過、取消、通過三種逐支結果行也是同一支檔印的。輸出整理工具 xcbeautify 用同一組逐支結果行認跳過與通過(https://github.com/cpisciotta/xcbeautify/blob/main/Sources/XcbeautifyLib/CaptureGroups.swift )。採同一個做法,不另讀結果檔(理由見〈實測〉)。平行時跳過的 XCTest 在 `swift test` 的結果檔裡記成通過,官方有同一張問題單(https://github.com/swiftlang/swift-package-manager/issues/7383 )。測試印字沒換行會把結果行黏住、讀的工具認不得,Go 的工具也碰過(https://github.com/golang/go/issues/38063 );所以認綁的那支時不要求在行首。

RETIRE-IF:`swift test` 能寫出含跳過與取消的機器可讀結果、而且閘拿得到;或 Swift 的合約測試一律改走轉接指令。

## 範圍

1. 合約測試閘判 Swift 測試時,除了總結行,再看綁的那支的逐支結果行:跳過、取消、標成已知問題,都判證不出;平行跑、只看得到它的開跑行,也判證不出。
2. 單支跑、輸出沒有被截斷時,印了逐支結果行卻沒有綁的那支通過的行,判證不出(跑到的是別支)。例外:認得的逐支結果行全部是有顯示名稱的、而且全部通過,就照舊。
3. 輸出太長被截斷時,跳過的那些行要留下來。
4. 說明文件與筆記跟著改:[[Systems/bound-tests-gate]] 講停用測試的那條 RULE 與「閘本身不改」那條 WHY、[[Systems/xcodebuild-test轉接指令]] 講直接寫指令會判綠的那一句、筆記技能參考檔講 Swift 停用測試的那一句;[[Issues/停用的Swift測試會被當成跑過]] 結案,改掉「由閘自己讀結果檔」與「只有部分輸入被跳過看不出來」的說法;技能參考檔講部分輸入的那一句同樣改;[[Systems/bound-tests-gate]] 講「逐支看執行了 N 支」的那條 KEY 補上逐支結果行;[[Systems/規格閘]] 補「這種證不出原樣印、哪些不記漏網」;總路線第 3 層那一列更新。看不到的那幾種在 [[Systems/bound-tests-gate]] 寫成一行有日期的 REVISIT,不跟著問題單結案消失。 [noclause:只改筆記與說明]

## 做法

- 新增一支函式,放在 `_ran_evidence_check` 旁邊:輸入測試格式、輸出、測試名、是不是整套跑;回空字串(沒有意見)或證不出的原因。`_run_bound_tests` 在結束碼 0、不是 C# 時先問它,有原因就判證不出,沒有才照舊看總結行。只有 `swift-xctest` 會問。
- **認綁的那支**:去色碼後,拿綁的名字組成樣式去找,**不要求在行首**(前面可能黏著測試自己印的字;平行的 Xcode 也一樣找)。名字照字面比、分大小寫,前後接的字照各種印法固定:
  1. XCTest:`Test Case '-[…類別 <名字>]' passed|skipped|failed (`;Linux 印的是 `Test Case '類別.<名字>' passed|skipped|failed (`。
  2. 平行 Xcode:`Test case '…' passed|skipped|failed|recorded an expected failure on '`。名字取到「單引號、空白、結果、on」為止,不是第一個單引號(反引號名稱裡可以有單引號);切斜線、參數括號與反引號的規則同 `_xct_method`,但寫成樣式(截斷留行只吃樣式,判定與留行要同一份);沒有反引號的取最後一個點後面那段。
  3. XCTest 預期失敗:`Expected failure in -[…類別 <名字>]:`。
  4. Swift Testing:`Test <名字>(參數標籤)`、`Test "<名字>"`(反引號名稱),或 `Test "…" (aka '<名字>(參數標籤)')`;後面可以多一段 `with N test cases`,再接 `skipped`、`was cancelled after`、`passed after`、`failed after`。通過後面接 `with N known issue` 或 `known issues` 的算已知問題;同時有警告時印成 `with 1 warning and 1 known issue`,一樣算。只帶警告(`with N warnings`)仍是通過。
  5. 開跑行:行首 `[n/m] Testing 模組.類別/<名字>`、到行尾為止。
- **認別支**(只給下表第 5~7 列用):同樣的印法,但要在行首(色碼、符號、空白合計最多 12 個)。有顯示名稱的行(引號開頭)這樣分:行尾是 `" passed after N seconds.`(中間可以多一段 `with N test cases`,秒數後面可以多一段 `with N warnings`)算通過;行尾是 `started.`,或引號後面沒有接跳過、取消、通過、失敗的,不算逐支結果行;其餘算沒通過(含帶已知問題的)。都從行尾看,顯示名稱裡有什麼字不影響。
- 判法(先中的為準):

| 順序 | 情況 | 單支跑 | 整套跑 |
|---|---|---|---|
| 1 | 綁的那支有任何一行是跳過、取消、已知問題 | 證不出 | 證不出 |
| 2 | 綁的那支有開跑行 | 證不出 | 證不出 |
| 3 | 綁的那支有通過的行 | 照舊看總結行 | 照舊看總結行 |
| 4 | 輸出被截斷過 | 照舊看總結行 | 照舊看總結行 |
| 5 | 一行逐支結果都沒有 | 照舊看總結行 | 照舊看總結行 |
| 6 | 認得的逐支結果行全部是有顯示名稱的、沒有函式名,而且全部通過 | 照舊看總結行 | 照舊看總結行 |
| 7 | 其餘 | 證不出 | 照舊看總結行 |

- 第 1 列:同名的一支通過、一支停用也算證不出。理由同轉接指令,以及 C# 對跨類別同名的規矩:合約只寫名字,分不出守著的是哪一支。同一支參數化測試只有部分輸入跳過時,平行的 Xcode 每組印一行,也落在這一列。
- 第 2 列:開跑行出現就表示這次用了 `--parallel`,那支 XCTest 的結果不會印。通過的也會被擋:只有 XCTest 的套件現在就是這樣,混著 Swift Testing 的只是剛好借到別人的總結行。
- 第 6 列:有顯示名稱的測試印不出函式名,跑到的又全是這種、全部通過時,綁的多半就在裡面。只要混進一支認得出函式名的別支,或有一支沒通過,就分不出來,落到第 7 列。
- 原因的寫法:先講怎麼修,再附那一行原文(消毒、截長)。
  - 第 1 列:把停用或跳過拿掉、或改綁一支真的會跑的;同名的有一支停用時,改名或刪掉那支。
  - 第 2 列:指令拿掉 `--parallel`,或改用 `lumos xcodebuild-test`。
  - 第 7 列:核對綁的名字有沒有被編進這個測試目標、有沒有停用(輸出裡有顯示名稱被跳過的行就附第一行);`swift test` 的篩選會連到名字相近的測試;分不出來時改用 `lumos xcodebuild-test`。
- **怎麼把「這是逐支結果造成的」傳出去**:照模組指令表那一套,不另立做法。
  - `_run_bound_tests` 在原因碼旁路填一個新的碼;`_bound_tests_check` 拿到旁路後,在分出模組指令表那幾條的同一段把它一起分走,C# 的帳欄位與原因碼不受影響。同名多模組取最差那一條的碼,本來就會帶出來。
  - 分走的那幾條:說明原樣用、不套「看不到有跑過任何測試」;算「其他種類的證不出」時排除,所以不印「設定檔在 test.run_cmd」;判定字典多帶一欄支數。
  - `cmd_bound_tests` 與推送前的 `_cl_say_bound` 看到那一欄有數字時(跟模組指令表一樣,有就換,不要求全部都是),凡是說「一支都沒跑」「去修測試指令」的句子都換成「有 N 支綁的測試沒有真的守著」。推送前那行的開頭「受波及合約測試:」不動:掛鉤放行時靠它轉印。
  - 規格閘只拿得到說明文字,照它既有的做法認固定開頭:說明以「逐支結果:」開頭,`_spec_gate_verdict` 原樣回,判弱證據;不認的話會蓋成「一支都沒跑到(匯入錯、檔名錯、環境缺?)」。同名多模組的說明外面包了一層,所以它也認「那層的開頭、裡面有這個標記」。這個認法做成一支小函式,下一點也用它。
  - 推送前規格閘對弱證據會記一筆漏網。第 1 列照記(測試後來被停用,是真的漏);第 2、7 列是指令或工具的事,說明用第二個開頭「逐支結果:看不到綁的那支」,不記,同模組指令表那幾條。同名多模組時,裡面只要有一個模組是第 1 列就記,全是第 2、7 列才不記。都照擋。
- 截斷:`_kill_cap` 的樣式參數可以給一組,每一條各有 20 行名額,留下的行照原順序。Swift 給兩條:總結行(照舊),與「這條指令綁的那幾支」在第 1、2 列認得的每一種行(跳過、取消、已知問題、預期失敗、開跑)。不能共用名額:XCTest 每個類別都印一行「Executed N tests」,類別一多就把名額吃光。第二條不併進「跑過的證據」那條,不然跳過的行會被當成跑過。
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

- 有顯示名稱的測試停用、取消或標成已知問題,而整套跑時:輸出沒有函式名,照舊判綠(加 `-v` 就看得到)。
- 單支跑、綁的那支沒有被編進來,篩選只連到有顯示名稱而且通過的別支:照舊判綠(第 6 列)。
- 參數化測試有輸入被取消(部分或全部),除了平行的 Xcode 以外都整支印通過,照舊判綠。輸出裡沒有任何一個字說它取消過。
- 測試自己印的字剛好長得像綁的那支的結果行:會被當真。能這樣印的人本來就能讓測試空過。
- 單支跑、只有別支的行黏在別人印的字後面:那一行不算數,照剩下的行判。
- 輸出整理工具改寫過這些行(例如 xcbeautify):認不得,照舊看總結行。
- 輸出超過上限、中段有超過 20 行綁的那幾支的跳過類行:多的那幾支這次看不到。閘已經因為前 20 行擋下,修掉之後下一次會看到。

## 舊否決比對

- [[Systems/bound-tests-gate]] 有一條 WHY 寫「iOS 的合約測試建議走 xcodebuild-test,閘本身不改」,否決的是「像 C# 那樣由閘自己加結果檔參數再讀」。「閘本身不改」這半句這次改掉;否決的那個做法照舊不採,閘一樣不加參數、不讀結果檔。
- 同一篇的 RULE 說直接寫 `xcodebuild` 或 `swift test` 時,停用的測試會被判成有跑過,是輸出樣式判法的天花板。實測推翻了它:只看總結行才是天花板,逐支結果行分得出來。落地時改寫那條 RULE。
- [[Projects/iOS跑過才算跑過_計劃]] 不採結果檔的理由(純套件不開模擬器時不產結果檔)仍成立。

## 驗收條款

- [S1] 當綁的那支 Swift 測試在輸出裡的逐支結果行是跳過(XCTest、Swift Testing、平行 Xcode 三種印法),而結束碼是 0,系統應判證不出,說明帶那一行與怎麼修 [scope:1] [test:t_swift_bound_skipped_unproven]
- [S2] 當綁的那支的逐支結果行寫著取消、已知問題(單數或複數、有沒有組數都算)或預期失敗,而結束碼是 0,系統應判證不出 [scope:1] [test:t_swift_bound_cancelled_known_unproven]
- [S3] 當同名的測試一支通過、一支跳過,系統應判證不出 [scope:1] [test:t_swift_bound_skipped_unproven]
- [S4] 當單支跑、輸出沒有被截斷、有逐支結果行,但沒有一行是綁的那支通過,而且認得的行裡有函式名的別支,系統應判證不出,說明講跑到的是別支 [scope:2] [test:t_swift_bound_other_test_unproven]
- [S5] 當單支跑、輸出沒有被截斷、綁的那支沒有通過的行,而顯示名稱的測試有通過也有跳過,系統應判證不出,說明帶被跳過的那一行 [scope:2] [test:t_swift_bound_other_test_unproven]
- [S6] 當綁的那支有通過的行(反引號、中文、非同步、參數化、巢狀、詳細模式、平行 Xcode 各種印法,或前面黏著測試自己印的字),別支被跳過,系統應照舊判綠 [scope:1] [keeps] [test:t_swift_bound_pass_stays_green]
- [S7] 當輸出一行逐支結果都沒有,系統應照舊只看總結行 [scope:2] [keeps] [test:t_swift_bound_pass_stays_green]
- [S8] 當整套跑、綁的那支沒有任何逐支結果行,系統應照舊只看總結行 [scope:2] [keeps] [test:t_swift_bound_whole_suite]
- [S9] 當整套跑、綁的那支被跳過,系統應判證不出 [scope:1] [test:t_swift_bound_whole_suite]
- [S10] 當輸出長到被截斷、綁的那支的跳過、取消、已知問題、預期失敗或開跑行落在中段,而且前面有超過 20 行總結行,系統應照樣判證不出 [scope:3] [test:t_swift_bound_truncated_output]
- [S11] 當單支跑、輸出長到被截斷、沒看到綁的那支的任何一行,系統應照舊看總結行 [scope:3] [keeps] [test:t_swift_bound_truncated_output]
- [S12] 當測試格式不是 Swift,而輸出裡有同樣的字,系統應照舊判定 [scope:1] [keeps] [test:t_swift_bound_pass_stays_green]
- [S15] 當 Swift 的證不出原因來自逐支結果行,系統應讓合約測試閘(手動與推送前)與規格閘都原樣印出那段原因,而且不說一支都沒跑、不印通用的「設定檔在」與「去修測試指令」;低風險推送時那一行仍過得了推送掛鉤的轉印 [scope:1] [test:t_swift_bound_reason_shown]
- [S17] 當 `swift test --parallel` 的輸出有綁的那支 XCTest 的開跑行,不論單支或整套跑、別的測試有沒有通過,系統應判證不出,說明叫人拿掉 `--parallel` 或改用轉接指令 [scope:1] [test:t_swift_bound_parallel_no_result]
- [S18] 當同名測試落在多個表內的模組、其中一個模組的那支被跳過,系統應讓合約測試閘與規格閘都看得到「逐支結果:」那段原因 [scope:1] [test:t_swift_bound_reason_shown]
- [S19] 當推送前規格閘因為逐支結果擋下,系統應對停用與跳過記漏網、對看不到綁的那支不記,兩種都照擋 [scope:1] [test:t_swift_bound_push_escape]
- [S16] 當參數化測試在平行的 Xcode 裡一組通過、一組跳過,系統應判證不出 [scope:1] [test:t_swift_bound_skipped_unproven]
- [S13] 當輸出是刁鑽內容(很長的一行、很多符號、很多可能的收尾引號;25 萬字的直接判,100 萬字的先截斷再判),系統應在 2 秒的處理器時間內判完 [scope:1] [test:t_swift_bound_long_output_fast]
- [S14] 當在 Mac 上用真的 `swift test`、`swift test --parallel` 與 `xcodebuild test` 各跑停用、跳過、通過一支,系統應給出跟預期值表一致的合約測試判定 [scope:1] [manual:用自造套件真跑一次,輸出存進卷證]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 綁 `testSkip`;`Test Case '-[PayTests.PayX testSkip]' skipped (0.001 seconds).` 加「Executed 1 test, with 1 test skipped」 | 證不出 | 實測 2026-12-26:`swift test --filter` 與 `xcodebuild -only-testing` 各跑一次 |
| S1 | 綁 `stOff`;`➜ Test stOff() skipped: "off"` 加「Test run with 1 test in 0 suites passed」 | 證不出 | 實測 2026-12-26:`swift test --filter stOff` |
| S1 | 綁 `testSkip`;`Test case 'PayX.testSkip()' skipped on 'My Mac - xctest (76947)' (0.002 seconds)`,另補一行「Executed 1 test」 | 證不出,原因是跳過 | 實測 2026-12-26:平行的 Xcode;補的那行是為了證明擋下的不是「沒有總結行」 |
| S1 | 綁 `stCond`;行首有零寬空白的 `➜ Test stCond() skipped.` | 證不出 | 實測 2026-12-26:不平行的 Xcode |
| S1 | 綁 `testSkip`;`Test Case 'PayX.testSkip' skipped (0.001 seconds)` 加「Executed 1 test」 | 證不出 | Linux 的 XCTest 印法,照 swift-corelibs-xctest 原始碼組的,沒有在 Linux 實跑 |
| S1 | 綁 `price (tax) + 1`;`➜ Test "price (tax) + 1" skipped.` | 證不出 | 實測 2026-12-26:代碼審席位實跑過這種名稱;名稱裡的標點不能當成樣式 |
| S2 | 綁 `stCancel`;`➜ Test stCancel() was cancelled after 0.001 seconds: "mid"` | 證不出 | 實測 2026-12-26 |
| S2 | 綁 `stKnown`;`━ Test stKnown() passed after 0.001 seconds with 1 known issue.` | 證不出 | 實測 2026-12-26;轉接指令對預期失敗也算沒跑成([[Projects/iOS測試照名字自動對到完整名稱_計劃]]) |
| S2 | 綁 `stArgKnown`;`━ Test stArgKnown(n:) with 2 test cases passed after 0.001 seconds with 2 known issues.` | 證不出 | 實測 2026-12-26:兩組輸入都包在已知問題裡 |
| S2 | 綁 `stKnown`;`━ Test stKnown() passed after 0.001 seconds with 1 warning and 1 known issue.` | 證不出 | 實測 2026-12-26:同一支先記一個警告、再有一個已知問題 |
| S1 | 綁 `stNamed`;`➜ Test "自訂名字" (aka 'stNamed()') skipped: "off"` | 證不出 | 實測 2026-12-26:`swift test -v` |
| S1 | 綁 `it's free`;`` Test case '`it's free`()' skipped on 'My Mac' (0.001 seconds) ``,另補「Executed 1 test」 | 證不出,原因是跳過 | 實測 2026-12-26:平行的 Xcode |
| S2 | 綁 `testExpFail`;`T.swift:8: Expected failure in -[PayTests.PayX testExpFail]: …`,後面有 passed 那行 | 證不出 | 實測 2026-12-26 |
| S3 | 綁 `testSame`;`PayX` 的通過、`PayY` 的跳過 | 證不出 | 實測 2026-12-26:兩個類別各一支同名;判法比照轉接指令 |
| S4 | 綁 `stOk`;只有 `Test Case '-[PayTests.PayX testOk]' passed` 與「Executed 1 test」 | 證不出,講跑到別支 | 實測 2026-12-26:`--filter stOk` 會連到 `testOk`;拿掉 `stOk` 自己那行 |
| S4 | 綁 `stOk`;`✔ Test testOk() passed after …` 與 `✔ Test "甲" passed after …` | 證不出,講跑到別支 | 編排者推定:混著認得出函式名的別支,不能當成跑到的就是綁的那支 |
| S5 | 綁 `stNamed`;`✔ Test "甲" passed after …` 與 `➜ Test "自訂名字" skipped.` | 證不出 | 編排者推定:兩支都沒有函式名,分不出綁的是哪支 |
| S9 | 整套跑;`testSkip` 跳過,別支通過 | 綁 `testSkip` 證不出 | 實測 2026-12-26:整包跑的輸出 |
| S10 | 六種行(跳過、帶色碼的跳過、取消、已知問題、預期失敗、開跑)各一次;前面先墊 13.6 萬字、接 30 行「Executed 3 tests」與 40 支別支的跳過行,後面墊 20 萬字 | 證不出 | 實測 2026-12-26:審查席用 400 個類別的假輸出重現,共用名額時跳過行會消失 |
| S17 | 綁 `testSkip`,整套跑;`[3/3] Testing PayTests.PayX/testSkip`、`✔ Test stArgOk(n:) with 2 test cases passed after …`、「Test run with 9 tests」 | 證不出,說明有 `--parallel` | 實測 2026-12-26:`swift test --parallel` |
| S17 | 綁 `testPay`,單支跑;`[1/1] Testing PayTests.PayX/testPay`、`✔ Test testPayRefund() passed after …`、「Test run with 1 test」 | 證不出,說明有 `--parallel`、不說跑到別支 | 實測 2026-12-26:`swift test --parallel --filter testPay` |
| S16 | 綁 `argCancel`;`Test case 'argCancel(n:)' passed on …` 與 `Test case 'argCancel(n:)' skipped on …`,另補「Executed 1 test」 | 證不出 | 實測 2026-12-26:平行的 Xcode,兩組輸入取消一組 |
| S15 | 綁停用的測試,跑規格閘的判定、手動的合約測試閘、推送前那段(擋與低風險各一次) | 都看得到「逐支結果:」那段;沒有「一支都沒跑」「設定檔在」「去修測試指令」;低風險那次的那一行符合掛鉤的轉印樣式 | 編排者推定:照模組指令表那幾條的做法 |
| S18 | 兩個模組各有一支 `testSame`,一個通過、一個跳過 | 規格閘是弱證據、合約測試閘證不出,兩邊的說明都有「逐支結果:」與模組名 | 編排者推定:既有的多模組說明會把原因包在裡面 |
| S19 | 風險低計劃的留痕測試後來被停用;改成只跑到別支;兩個模組同名、都只跑到別支;兩個模組同名、一個被停用 | 四種都擋;第一、四種記一筆漏網,第二、三種沒有 | 編排者推定:同模組指令表那幾條的分法 |
| S13 | 25 萬字六種:一整行符號、一整行引號、一整行空白、`Test "` 重複、`Test Case '` 重複、`Test "` 後面接大量「引號加空白」;另把一整行色碼與後三種放大到 100 萬字先過截斷 | 各自 2 秒處理器時間內判完 | 編排者推定:比既有 jest 長行測試的 3 秒嚴一點 |
| S14 | 自造套件;`swift test --filter`、`xcodebuild test -only-testing` (不平行)各綁一支停用、一支丟 `XCTSkip`、一支通過;`swift test --parallel` 綁丟 `XCTSkip` 的那支 | 前兩支證不出、第三支綠;平行那次證不出 | 編排者推定:照 S1 與 S6 推出 |

**維持既有行為的例子**(要照舊,不是新行為):

- S6:綁 `disp`;`✔ Test "顯示 skipped." passed after 0.001 seconds.` → 綠(實測 2026-12-26:顯示名稱裡剛好有 skipped 字樣)
- S6:綁 `raw name with space`;`✔ Test "raw name with space" passed after …`,或 `` Test case '`raw name with space`()' passed on … `` 加總結行 → 綠(實測 2026-12-26)
- S6:綁 `testOk`;自己通過,`testSkip` 跳過 → 綠(實測 2026-12-26)
- S6:綁 `testPay`;`Test Case 'PayX.testPay' passed (0.001 seconds)` 與 `✔ Test testPayRefund() passed after …` → 綠(Linux 的 XCTest 印法,照原始碼組的)
- S6:綁 `testNoisy`;`dotTest Case '-[PayTests.PayX testNoisy]' passed (0.001 seconds).`,另有別支通過的行 → 綠(實測 2026-12-26:測試印字沒換行)
- S6:綁 `stArgOk`;`✔ Test stArgOk(n:) with 2 test cases passed after 0.001 seconds.`,別支帶已知問題 → 綠(實測 2026-12-26)
- S6:綁 `discount`,只有它在跑;`◇ Test "折扣" started.` 與 `✔ Test "折扣" with 2 test cases passed after 0.001 seconds.` → 綠(實測 2026-12-26:有顯示名稱又有兩組輸入)
- S6:綁 `quoted`,只有它在跑;`✔ Test "甲 "引號" skipped." passed after 0.001 seconds.` → 綠(實測 2026-12-26:引號不跳脫)
- S6:綁 `discount`,只有它在跑;`✔ Test "折扣" passed after 0.001 seconds with 2 warnings.` → 綠(實測 2026-12-26:只帶警告仍是通過)
- S7:只有「Executed 1 test, with 0 failures」 → 綠([[Projects/iOS跑過才算跑過_計劃]] S4)
- S8:整套跑;`testOk` 沒有任何行,`testSkip` 跳過,總結行 5 支 → 綠(整套跑)(編排者推定:整套跑本來就證不出哪一支跑過,照舊)
- S11:綁的那支沒有行,別支有,前後各墊 20 萬字,尾端有總結行 → 綠(編排者推定:被截掉的可能就是綁的那支通過的行,不能怪它沒跑)
- S12:測試格式是 python,輸出有 `Test Case '-[A testX]' skipped` 與「1 passed」 → 綠(編排者推定:這支函式只管 Swift)

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 總結行不能當跑過的證據 | 支數是「開始或跳過的測試數」 | https://github.com/swiftlang/swift-testing/blob/main/Sources/Testing/Events/Recorder/Event.HumanReadableOutputRecorder.swift |
| 認逐支結果行 | 除了 `swift test --parallel` 底下的 XCTest,其他跑法都印;xcbeautify 認同一組 | 實測 2026-12-26:自造套件 24 支測試、四種跑法;https://github.com/cpisciotta/xcbeautify/blob/main/Sources/XcbeautifyLib/CaptureGroups.swift |
| 平行時只看得到開跑行就證不出 | 通過與跳過印的一樣;結果檔也把跳過記成通過 | 實測 2026-12-26:`swift test --parallel --filter testSkip` 只印開跑行;https://github.com/swiftlang/swift-package-manager/issues/7383 |
| 認綁的那支不要求行首 | 測試印字沒換行會把結果行黏在後面 | 實測 2026-12-26:兩種黏行;https://github.com/golang/go/issues/38063 |
| 原因碼旁路、分流、說明原樣用 | 模組指令表那幾條的既有做法 | [[Projects/測試沒跑或跑壞時輸出講原因_計劃]] |
| 不讀 `swift test` 的結果檔 | 不平行時沒有 XCTest 那份;平行時跳過沒有記號;取消寫成沒跳過 | 實測 2026-12-26:`--xunit-output` 不平行 16 次、平行 1 次 |
| 已知問題也算證不出 | 轉接指令把預期失敗算沒跑成,兩條路要一致 | [[Projects/iOS測試照名字自動對到完整名稱_計劃]] |
| Linux 的 XCTest 行 | 印「類別.方法」,沒有 `-[…]` | https://github.com/swiftlang/swift-corelibs-xctest/blob/main/Sources/XCTest/Private/PrintObserver.swift |
| 帶警告的通過行 | 警告印在已知問題前面;只有警告仍算通過 | 實測 2026-12-26:`Issue.record` 給 `severity: .warning`;同上那支 HumanReadableOutputRecorder.swift |
| 同名要全部通過 | C# 與轉接指令同一個規矩 | [[Projects/CSharp綁定測試讀結果檔_計劃]] |
| 單支跑要看到綁的那支 | `--filter` 不分大小寫、比對部分字串 | 實測 2026-12-26:`--filter stOk` 跑到 `testOk` |
| 截斷時兩種行各有名額 | 總結行每個類別一行,會吃光共用的 20 行 | 實測 2026-12-26:400 個類別的假輸出;[[Systems/bound-tests-gate]] |

## 實務隱患

- **併發**:已排除:只讀一段已經收完的輸出,不開程序、不寫檔。
- **效能**:每支綁定多掃一次輸出(上限約 256KB),一次比一行;S13 用刁鑽輸入量。
- **安全**:測試自己可以印一行假的「通過」騙過第 3 列;能改測試的人本來就能讓它空過,這道檢查不防這個。原文印出前消毒。
- **相容**:原本判綠的可能變成證不出、推送被擋:綁到停用測試的、同名有一支停用的、篩選連到別支的、用 `--parallel` 跑 XCTest 而且混著 Swift Testing 的(通過的也會擋,說明叫人拿掉 `--parallel`)。這是要的結果,說明帶修法。輸出格式跟著 Xcode 改版會變:全部認不得就退回現在的判法;只有綁的那支的通過行認不得、別支的還認得,會落到第 7 列誤擋,說明會叫人改用轉接指令。
- **資料**:已排除:不寫任何資料。
- **外部呼叫**:已排除:沒有。
- **守衛面**:會動到擋推送的閘。最怕誤擋真的通過的測試:第 3、6 列守著,S6 把量到的名字寫法全部釘住。

## 回退

還原這個提交即可,設定檔與筆記不用改。還原後綁到停用測試的合約又會判綠。

## 審計修正紀錄

- **r1(2026-12-26,四席)**:28 條、blocking 13 條(歸併後 7 個不同的問題),全部折入。
  - `swift test --parallel` 不印 XCTest 的逐支結果(三席各自指出)→ 新增開跑行那一列與 S17;原本寫「四種跑法都印」是錯的。
  - 截斷名額被總結行吃光 → 兩種行各有名額。例:400 個類別、54 萬字的輸出,跳過行原本會消失,現在留得住。
  - 判法表跟範圍 2 對「只有顯示名稱在跑」說法不同 → 以範圍為準,混進一支有函式名的別支就證不出。
  - 認行的寫法漏了組數、複數的已知問題、詳細模式的函式名、名稱裡的引號、黏在別的字後面的行 → 改成拿綁的名字去找、不要求行首。
  - 用說明開頭分種類是第二套做法,多模組時還會認不到 → 改走既有的原因碼旁路;規格閘多認包了一層的那種。
  - 訊息不只標題要改 → 講「一支都沒跑」的句子全換,掛鉤轉印的開頭不動。
  - 折完再派一位沒參與的核對,抓到四處照字面做會錯的(有顯示名稱的參數化行、started 行、多模組的漏網、截斷漏列兩種行),已改。
  - 參數化全部取消仍印通過 → 輸出裡沒有線索,寫進〈看不到的〉與 REVISIT。
  - 不加新機制的最小解為什麼不夠:截斷名額放大到更多行只是把門檻往後推,類別再多一樣吃光;原因碼沿用既有旁路,沒有新開通道。

## 實作結果(2026-12-26)

- 真工具驗收(S14):`swift test` 單支、`swift test --parallel` 單支與整套、`xcodebuild test` 不平行與平行,判定都跟預期值表一致;輸出存在卷證 `governance/review-reports/iOS綁到停用測試要擋/s14-真工具實跑.txt`。
- 逐處改壞:新加的判斷改壞 51 種,全部有測試翻紅。過程補了 10 種原本沒測到的情況,刪掉 1 個多餘的條件。
- 改壞時順便讀了 swift-testing 原始碼,抓到兩個設計沒寫到的錯,都先紅後綠修掉:綁的那支同時有警告與已知問題時會漏判;只有顯示名稱、通過但帶警告的會被誤擋。
- 沒有在 Linux 實跑過;Linux 的樣本照原始碼組。
- 效能:2375 萬字的輸出,截斷從 0.67 秒變 1.28 秒;整套 300 支的判讀 3.66 秒。
