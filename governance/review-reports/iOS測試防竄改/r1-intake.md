# r1 收貨紀錄

preflight-4: ran

前掃(sonnet,1 席,2026-12-25):15 條,全部改進計劃才凍結。修改前→後:

1. 天花板清單加「Swift:」會讓既有斷言紅,沒寫 → 列進〈訊息與文件〉會跟著改的既有斷言。
2. 誠實層換句會讓兩支既有測試紅,沒寫 → 同上列出。
3. 「引擎不動」跟換框架對齊衝突 → 對齊放在 Swift 的「一支檔怎麼比」,先換鍵再交給引擎。
4. 測試計劃檔與快照的讀取路沒提 → 〈做法〉分開寫,快照新增的比照 `.verified.` 略過。
5. 「新寫的才全判」→ 本體或屬性有改的既有測試也判,只有「只檢查有值」限新寫。
6. 「C# 第二版否決過」→ 列在它的〈不做〉,紅燈版是另開計劃。
7. 「C# 也沒做,正當用法不少」→ 改寫成沒量過誤報多少。
8. 「會留帳」→ 有候選或比對出錯的那次才留。
9. 「規則引擎只查語言表」→ 寫明切函式、跳過與門檻字樣不經過這張表,那兩條用共用說明。
10. 「不是合法 JSON」→ 「不是 JSON 物件」,說明另寫。
11. 物件寫法沒提 → 補進做法、條款、預期值表(r1 席位再更正它的意思)。
12. 測試計劃檔的歷史寫在 4 個專案底下 → 另列一行寫 8 個專案。
13. `do` 裡先判失敗不報漏寫 → 補。
14. S14 只綁 Kotlin → 加綁一支 C# 測試。
15. 沒解釋的詞 → 補〈名詞〉與完整路徑。

## 收貨與重現

四席到齊後才存檔;引句全部對得回凍結材料。25 條(blocking 14)。「實測」是我自己另寫的套件跑 `swift test`(Xcode 27.3);「原型」是同一段輸入在折入前後各跑一次。

| id | 來源 | 重現 | 處置 |
|---|---|---|---|
| a1 `setUp`、輔助函式裡的跳過 | 正確性 F1 | HIT:實測,`setUpWithError` 丟 XCTSkip 與輔助函式丟的都印 skipped,`setUp` 裡 XCTExpectFailure 讓 XCTFail 變通過 | 折 |
| a2 四種不執行的寫法 | 正確性 F2 | HIT:實測,沒父類、NSObject、private extension、`@nonobjc` 都沒執行;泛型類別有具體子類別時照跑,所以泛型只列既有測試這次才變的 | 折 |
| a3 `@available` | 正確性 F3、邊界 F3 後半 | HIT:實測,函式上會 skipped;標在外層型別與 extension 上編譯不過,XCTest 方法照跑,所以只看 `@Test` 函式 | 折 |
| a4 這次才包的 `#if` | 正確性 F4 | HIT:原型修前 0 筆、修後 1 筆 | 折 |
| a5 期望值在左邊的建構式與陣列 | 正確性 F5 | HIT:原型修前 0 筆、修後 1 筆;`makeUser("a")` 這種沒做,寫進天花板 | 折 |
| a6 `checkout` 被當檢查 | 正確性 F6 | HIT:原型修前 0 筆、修後 1 筆 | 折 |
| a7 提早離開的兩個豁免 | 正確性 F7 | HIT:實測 `#available(macOS 99, *)` 的 return 讓後面的 XCTFail 沒跑到;原型修後各 1 筆 | 折 |
| a8 帶值的 return | 正確性 F8 | HIT:原型修前 0 筆、修後 1 筆 | 折 |
| b1 測試計劃檔的物件寫法 | 邊界 F1 | HIT:開源專案真檔的形狀就是 `suites` 與 `xctestClasses` | 折 |
| b2 快照資料夾名吃到 Jest 與 C# | 邊界 F2 | HIT(讀碼):`_TG_IMG_DIR` 帶不分大小寫 | 折 |
| b3 特徵後面接大括號 | 邊界 F3 前半 | HIT:實測兩種都 skipped | 折 |
| b4 CRLF | 邊界 F4 | HIT:原型修前 0 筆、修後 1 筆 | 折 |
| b5 `+` 串接與同名多載 | 邊界 F5 | HIT:原型修前誤報、修後 0 筆 | 折 |
| b6 `#if` 兩個分支各開一個大括號 | 邊界 F6 | HIT:原型修前解析不了,修後退回第一個分支 | 折 |
| b7 同名目標與 BOM | 邊界 F7 | HIT(讀碼):用名字建表會後蓋前;`_tg_read` 用 utf-8 解碼,BOM 會留在開頭 | 折 |
| b8 沒收尾的 `#/` | 邊界 F8 | HIT:原型修後放大 4 倍耗時約 4 倍 | 折 |
| c1 快照資料夾名吃到 Jest、syrupy | 整合 F1 | HIT:同 b2 | 折 |
| c2 測試計劃檔候選的指紋 | 整合 F2 | HIT(讀碼):指紋只含規則、檔案、身分字串、第幾個 | 折 |
| c3 放行小結寫死語言 | 整合 F3 | HIT(讀碼):`_cl_say_lint_ok` 與誠實層錯誤行 | 折 |
| c4 新增與改名的測試計劃檔 | 整合 F4 | HIT(讀碼):缺的一版是空字串,會被當成不是 JSON | 折 |
| d1 另立一套匯入判法 | 架構對齊 F1 | HIT(讀碼):既有 `SWIFT_TEST_IMPORT_RE`,路徑判法是 `_cs_choice_test_name`(它的說明寫明 Swift 走訪也用) | 折 |
| d2 剝註解兩套沒有回頭條件 | 架構對齊 F2 | HIT(讀碼) | 折(加 REVISIT) |
| d3 路徑判法沒指名 | 架構對齊 F3 | HIT;席位說的 `_sw_choice_test_name` 只看資料夾名,改用跟走訪同一支 | 折 |
| d4 換說明文字沒有路 | 架構對齊 F4 | HIT(讀碼):說明只能照語言與規則換 | 折(共用說明改寫、用附註指明) |
| d5 借用 C# 名字的輔助、另留一支剝註解 | 架構對齊 F5 | HIT(讀碼) | 折(註明 Swift 也用;實作時走共用入口) |

折完重量:21 個開源專案 11554 支測試檔沒有例外、沒有解析不了的;1400 個真實提交裡有候選的仍是 156 個。

## 先查世界

- PRIOR-ART: `@available` 與 Swift Testing(a3)。論壇有人回報不能跟 `@Suite` 並用、放在單支測試函式上應該可以,替代寫法是 `if #available`;沒有找到官方文件寫它會略過,以實測為準。https://forums.swift.org/t/swift-testing-and-available/76132
- PRIOR-ART: 跳過寫在 `setUp`(a1)。官方寫明 `setUp` 每支測試前都跑、`XCTSkip` 讓當下那支測試停下並標成略過;沒寫兩者合用的結果,以實測為準。https://developer.apple.com/documentation/xctest/set-up-and-tear-down-state-in-your-tests.md 、https://developer.apple.com/documentation/xctest/methods-for-skipping-tests.md
- PRIOR-ART: 測試計劃檔格式(b1、b7、c2、c4)。沒有官方格式說明;第三方工具只寫了字串清單那一種。所以照真檔的形狀認,認不得的鍵寧可多列。https://developer.apple.com/forums/thread/775964
- PRIOR-ART: 快照資料夾(b2、c1)。swift-snapshot-testing 的說明把基準放在大寫開頭的 `__Snapshots__`。採用分大小寫。`ReferenceImages` 那一半沒查到官方說明,照語料裡的資料夾名。https://cdn.jsdelivr.net/gh/pointfreeco/swift-snapshot-testing@main/README.md
- 其餘各組(期望值在哪邊、字首、return、CRLF、`+`、`#if`、沿用既有判法、話術)是原型與計劃自己的寫法問題,沒有上網查;判準用語料重量。
