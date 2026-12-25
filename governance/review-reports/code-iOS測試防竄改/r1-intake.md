# 代碼審 r1 收貨紀錄

## 派工

- 材料 4613 行,拆三包(主程式、測試、文件);五席找問題,另派架構對齊與資安。資安拿整份,不拆。
- 圖譜固定席筆記由編排者先算好交給各席。
- 八份報告引句全數錨得到,引到的檔都在。

## 重現

「新測試對舊版」指 `test_swift_tq_guard_syntax.py` 先寫好、跑在還沒修的程式上(51 條斷言紅 36 條);修完再跑全綠。

| id | 席位 | 命令或查證 | 輸出 | 判定 |
|---|---|---|---|---|
| c1 | 正確性 F1 | 新測試對舊版:丟例外的預期 | 互換不列 | HIT |
| c2 | 正確性 F2 | 新測試對舊版:等待被拿掉 | 不列 | HIT |
| c3 | 正確性 F3 | 新測試對舊版:`Bool(true)` | 不列 | HIT |
| c4 | 正確性 F4 | 新測試對舊版:`where` 帶 `==` | 刪掉測試不列 | HIT |
| b1 | 邊界 F1 | 新測試對舊版:條件有 `try?`、`as?` | 改預期值不列 | HIT |
| b2 | 邊界 F2 | 新測試對舊版:最外層有泛型 | 改預期值不列 | HIT |
| b3 | 邊界 F3 | 同 c4 | 同 c4 | HIT |
| b4 | 邊界 F4 | 新測試對舊版:`return /a\(/` | 整支判讀不了 | HIT |
| b5 | 邊界 F5 | 新測試跑 `--json`(測試計劃檔帶 `\ud800`);席位報告的輸出 | 輸出時編碼錯誤 | HIT |
| i1 | 整合 F1 | 讀三處說明 | 沒提 Swift | HIT |
| i2 | 整合 F2 | 讀天花板清單 | 沒寫這兩項 | HIT |
| i3 | 整合 F3 | 計劃對 `measure-正式程式.md` | 305568 對 305770、253 對 278 | HIT |
| i4 | 整合 F4 | 標準對 `_tg_sw_is_test_text` | 少寫 `@Suite`、跳過呼叫、`XCTestCase` | HIT |
| r1 | 資源 F1 | 新測試對舊版:三萬與十二萬個底線 | 9.4 秒 → 152.5 秒 | HIT |
| r2 | 資源 F2 | 新測試對舊版:三萬與十二萬個 `#`(插值裡、常值裡) | 0.45 → 7.1 秒;3.6 → 58.8 秒 | HIT |
| r3 | 資源 F3 | 新測試對舊版:巢狀 `XCTSkipIf`、`.disabled(if:)` | 0.97 → 15.2 秒;0.03 → 0.34 秒 | HIT |
| r4 | 資源 F4 | 新測試對舊版:`#if` 疊 101 層 | 照比、沒擋 | HIT |
| r5 | 資源 F5 | 舊版單獨量:同一行 1000 與 4000 個檢查 | 0.29 → 4.59 秒 | HIT |
| r6 | 資源 F6 | 新測試對舊版:同一行很多反引號名 | 0.24 → 2.96 秒 | HIT |
| r7 | 資源 F7 | 舊版單獨量:巢狀區域函式 1000/4000、長 `if` 配 `return` 500/2000、全是斜線的測試名 2 萬/8 萬字 | 0.63 → 10.17 秒;0.07 → 1.09 秒;0.08 → 1.12 秒 | HIT |
| g1 | 通才 F1 | 同 b1 | 同 b1 | HIT |
| g2 | 通才 F2 | 同 c1 | 同 c1 | HIT |
| g3 | 通才 F3 | 新測試對舊版:`#expect(false == x)` 之後 `return` | 不列 | HIT |
| g4 | 通才 F4 | 新測試對舊版:`__Snapshots__` 底下的 `.swift` | 不列 | HIT |
| g5 | 通才 F5 | 新測試對舊版:`repeat … while` 後的閉包 | 誤列提早離開 | HIT |
| g6 | 通才 F6 | 新測試對舊版:拿掉停用的目標 | 誤列一筆 | HIT |
| t1 | 測試 F1 | 新測試對舊版:`!a == b` 改成 `!a == c` | 不列,舊表把它寫成預期 | HIT |
| t2 | 測試 F2 | 新測試對舊版:前後有無關的等待 | 不列,舊表三列寫成預期 | HIT |
| t3 | 測試 F3 | 搜測試檔 | 沒有一支驗 Swift 配不平;行為本身是對的 | HIT |
| t4 | 測試 F4 | 讀 `t_tq_guard_sw_gate_and_docs` | 只查說明字典 | HIT |
| t5 | 測試 F5 | 讀 `t_tq_guard_sw_routing` | 只測 Swift 用完的方向 | HIT |
| t6 | 測試 F6 | 讀 `_tqf_table` | 有指定規則時不看判讀不了 | HIT |
| t7 | 測試 F7 | 新測試對舊版:停用改成某版以上 | 誤列,舊表寫成預期 | HIT |
| a1 | 架構對齊 F1 | 搜 `lru_cache` 與存在函式 dict 的結果 | 只有 Swift 段有,沒寫理由 | HIT |
| a2 | 架構對齊 F2 | 讀兩份遮罩迴圈 | 跟 C# 那支一樣 | HIT |
| a3 | 架構對齊 F3 | 讀 `_tg_cs_compared` | 兩種語言共用 | HIT |
| s1 | 資安 F1 | 新測試對舊版:`@Suite(.disabled { true })` | 不列 | HIT |

## 根因分組與折法

- **條件的最外層看錯**(b1、b2、g1、t1、g3、c3):以前用「整句有沒有問號加冒號」這種字樣猜。改成先抹掉括號內容與成對的型別清單,只在最外層找運算子;`!` 只管緊接的那個值;`Bool(true)` 折成字面。同族一起測 22 種左邊寫法乘三種改法。
- **例外的預期沒拆**(c1、g2):兩個框架拆成同一種形狀。
- **等待**(c2、t2):等待整個拿掉要列;跟例外無關的等待不能替它開脫。
- **宣告切不準**(c4、b3、b4、s1、t7、g5):`==` 不是預設值、關鍵字後面可以接正規式、屬性裡的大括號不是界線、停用改成某版以上是放寬、`repeat` 尾端的 `while` 沒有本體。
- **整支檔層級**(g4、g6、b5、t3、t4、t5、t6):分類與計劃檔照改;四條測試缺口補上。
- **大輸入平方級**(r1–r7):每處量小與大四倍兩次;會重複取同一段的,改成只取一次或加總額度。
- **說明與寫法**(i1–i4、a1–a3):全部照改。

改了預期的舊測試共 8 列(t1 一列、t2 三列、t7 一列、`where` 一列、`!!a` 一列、括號裡的三元一列)外加快照分類一列:都是舊表把上面判定為錯的行為寫成預期,不是為了讓紅燈消失。

## 先查世界

- 泛型的角括號 `PRIOR-ART:` Swift 解析器先試泛型、失敗才當運算子,看 `>` 後面的字(https://sources.debian.org/src/swiftlang/6.1.3-1/swift/lib/Parse/ParseGeneric.cpp 、https://forums.swift.org/t/lack-of-turbofish-like-syntax-for-generics-in-expressions/73889 )。採用同一個方向:成對而且裡面只有型別會有的字就當泛型。`try?` 與三元的優先序沒查到出處,判法只靠「標籤都在括號裡」。
- `Bool(true)` `PRIOR-ART:` Swift Testing 自家測試就這樣寫(https://sources.debian.org/src/swiftlang/6.0.3-2/swift-testing/Tests/TestingTests/IssueTests.swift )。採用。
- 等待拿掉 `PRIOR-ART:` 沒等待的斷言會靜默通過(https://developer.apple.com/forums/thread/730788 、https://developer.apple.com/documentation/xctest/asynchronous-tests-and-expectations )。採用;沒有找到現成工具抓「等待被拿掉」。
- 平方級樣式 `PRIOR-ART:` CodeQL 與 Sonar 的規則頁都說沒錨定的重複樣式會從每個位置重來(https://codeql.github.com/codeql-query-help/java/java-polynomial-redos 、https://rules.sonarsource.com/python/type/Security%20Hotspot/RSPEC-5852 )。採用前面加「不是同一種字」。
- 其餘(測試缺口、說明不一致、改名、遮罩抽共用):本專案自己的寫法,不查。
