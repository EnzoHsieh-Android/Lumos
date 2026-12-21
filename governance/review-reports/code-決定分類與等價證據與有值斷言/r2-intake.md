# code-決定分類與等價證據與有值斷言 代碼審 r2 收貨紀錄

修訂輪。修補鏡頭:修前 1ba1e1a298cb6231b74bd3b6eefaac2d2aa36005 → 修後 b41b9308cd2d6825de5b1c860d112e25be6655d7;材料 r2-repair.patch(1209 行)、r2-repair-binding.json、r1-behavior-cases.md。兩席:正確性-sonnet、架構對齊-sonnet(標準級一位審查員加架構對齊;外家照預設不派)。派工前修正關卡 r1 全部通過(r1-fixcheck.txt)、指著改過的檔的殺傷力配方重跑全 killed;派工前一刻暖過鏡頭,兩席都說沒附到固定席節點。

## 收貨三道

- quote-check:正確性席 3 句全錨;架構對齊席 0 條發現。
- refcheck:兩席引的檔與行號都對得上(4、9 處)。
- 兩份報告都已是正規化格式(派工詞要最後一行寫「總結:…」)。`git status` 看過,repo 沒被審查席動過。
- 編號:正確性席 c1–c3。

## 機械重現

| id | 做了什麼 | 結果 |
|---|---|---|
| c1 | 新寫的 Kotlin 測試 `require(file.exists())`+`assertNotNull(r)`、`assertNotNull(r)`+`require(r.v == 1)`、`assertNotNull(r)`+`check(r != null)`、`expect(repo.find()).andReturn(x)`+`assertNotNull(r)` | HIT:修後(b41b9308)四案都不列 tq/presence-only(加成 p13–p16,修前紅);席位量修前 1ba1e1a2 會列。採信 |
| c2 | `_choice_layer_tried_errs(["a->b -> x -> x"])`、`["{ x -> x + 1 } 套在 1 → 2 → 2"]` | HIT:修後兩個都退;第二個是 Kotlin lambda 用 → 隔開的合法寫法。採信 |
| c3 | `x.shouldNot(beNull())` | HIT:修前修後都不列(走非中綴那條、呼叫名是 shouldNot)。採信 |

## 歸因

- c1:有證據的修復回歸。r1 把 check、require、expect 一律當成在驗值,修前報的四種寫法修後漏報(席位兩版各跑一次;編排者的 p13–p16 在修後版本紅)。
- c2:有證據的修復回歸。r1 改成剛好三段,輸入本身帶 `->` 的被多切一段;修前收、修後退。
- c3:有證據的原有漏查(修前修後結果相同)。

## 分組(依根因)

- 甲 r1 修補把判準收太緊或放太寬(c1、c2):兩條都是 r1 修法的副作用——只看呼叫名不看引數(c1)、切段只看箭頭字樣不看輸入裡本來就有的箭頭(c2)。同族掃一次:r1 新加的判準還有「改壞前後相同」(比的是去空白的整段,不受箭頭影響)、份號(整數判斷,不受字樣影響),沒有同形狀的。
- 乙 原有漏查(c3)。

## 先查世界

- PRIOR-ART:c1——Kotlin 標準庫文件:`require` 是「引數不合要求時丟 IllegalArgumentException」的前置條件、`check` 是「狀態不對時丟 IllegalStateException」;kotlin.test 的 `expect(expected) { block }` 比對區塊的回傳值;EasyMock 的 `expect(mock.call()).andReturn(v)` 是錄製預期呼叫,不是斷言。採用:require 一律當前置條件(不算驗值)、check 的條件只問有沒有值時照有值算、expect 後面要接 `{` 才算驗值。不選「照參數猜是不是前置條件」:分不出來,只提醒的通道寧可少一種誤報規則。來源(2026-12-22 查過)https://kotlinlang.org/api/kotlin-stdlib/kotlin/require.html 、https://kotlinlang.org/docs/exceptions.html (require 驗引數丟 IllegalArgumentException、check 驗狀態丟 IllegalStateException)、https://kotlinlang.org/api/core/kotlin-test/kotlin.test/expect.html (`expect(expected, block)` 區塊回傳值不同就丟 AssertionError)、https://easymock.org/user-guide (mock 在錄製狀態時呼叫都變成預期,`expect(…).andReturn(…)` 是設定回傳值)
- c2:沒有外部做法要選;整項有 `→` 就只用 `→` 切,沒有 `→` 才用 `->`,錯誤訊息與作答說明都講改用 →。
- 方向:這是第 2 輪,c1、c2 與 r1 同一組(有值提醒、證據形狀)各再出現一次,但都是 minor、而且是 r1 修法的副作用不是同一個洞重現,不另換形狀;r1 收貨已查過分段上傳與等價變體的做法。

## 修了什麼

- c1:`_TG_PRESENT_OTHER` 只認 check 與 expect;新函式 `_tg_present_other` 逐個看:check 的條件用既有的 `_tg_present_cond` 判,只問有值就不算;expect 要接 `{`。測試:n21 拿掉,補 p13–p16(四種都要列);n19、n20(check 比對值、expect { })照舊不列。
- c2:`_choice_layer_tried_errs` 有 `→` 就只用 `→` 切;錯誤訊息與判讀材料的作答說明補「輸入本身帶 -> 的,三段之間改用 →」。測試:收 `{ x -> x + 1 } 套在 1 → 2 → 2`;`a->b -> x -> x` 退且訊息教改用 →。
- 計劃第 9、16 點、S7 與 S10 預期值表、天花板照改。

## 去向

| id | 席 | 等級 | 去向 |
|---|---|---|---|
| c1 | 正確性 | minor | 折:require 當前置條件、check 只問有值不算、expect 要接 { |
| c2 | 正確性 | minor | 折:有 → 就只用 → 切 |
| c3 | 正確性 | minor | 放行:修前就漏(不是這次修補造成)、這條只提醒不擋;點呼叫的比對器寫法要另外拆引數判,計劃第 16 點範圍只列中綴寫法,寫進天花板 |
