# code-決定分類與等價證據與有值斷言 代碼審 r3 收貨紀錄

修訂輪(標準級第 3 輪,上限那一輪)。修補鏡頭:修前 2d4de6fa069ab2f74c9cc43b63f37e601174e627 → 修後 5ead3df36208dd6a5feeed50462265d382324f7d;材料 r3-repair.patch(385 行)、r3-repair-binding.json、r2-behavior-cases.md。兩席:正確性-sonnet、架構對齊-sonnet(外家照預設不派)。派工前修正關卡 r2 全部通過(r2-fixcheck.txt;第一次因登記的測試名對到兩支沒過,補一條範本檢查後重跑通過)、指著改過的檔的殺傷力配方重跑全 killed;派工前一刻暖過鏡頭,兩席都說沒附到固定席節點。

## 收貨三道

- quote-check:正確性席 3 句、架構對齊席 2 句全錨。
- refcheck:架構對齊席 7 處全對;正確性席 2 處對、1 處 missing——那處是 `governance/residual-index.json`,席位寫的是「這份檔不在差異裡」,檔本來就不存在,不是錯引。
- 兩份報告都已是正規化格式。`git status` 看過,repo 沒被審查席動過;兩席臨時目錄已刪。
- 編號:正確性席 c1–c3、架構對齊席 a1–a2。

## 機械重現

| id | 做了什麼 | 結果 |
|---|---|---|
| c1 | 新寫的 Kotlin 測試 `assertNotNull(r)`+`expect(5, { r.size })` | HIT:修後列 tq/presence-only(加成 n23,修前不列、修後紅)。採信 |
| c2 | `assertNotNull(r)`+`check(r != null, { "要有值" })`、`check(r != null, lazyMessage = { "m" })` | HIT:修前修後都不列(加成 p17、p18,修後紅)。採信 |
| c3 | 把 check 分支的 `_tg_present_args(args)` 改成 `list(args)` | HIT:席位實跑 47 passed 照綠。採信 |
| a1 | 本體交錯 999 句 `assertNotNull` 與 999 句 `check(x != null)`,量 `_tg_presence_only` 對只切句的耗時 | HIT:修後 1.29 秒對 0.008 秒(160 倍);直接量 `_tg_present_other` 2000 句 5.5 秒,增加比句數快(加成 S12 第二組,修後紅)。採信 |
| a2 | 讀 `_choice_layer_tried_errs` 的切段 | HIT:`_CHOICE_LAYER_TRIED_ARROW_RE`(`→|->`)只在整項沒有 → 時走到,等於只切 ->;常數名與語意對不上。採信 |

## 歸因

- c1:有證據的修復回歸(修前 expect( 一律當驗值,修後只認後面接 `{`)。
- c2:有證據的原有漏查(修前修後都漏)。
- c3:這輪新加的程式路徑,沒有修前可比;測試缺口屬實。
- a1:有證據的修復回歸(修前是一條 regex 的 search,沒有每個呼叫重剝剩下整段)。
- a2:有證據的修復回歸(修前只有一種切法)。

## 分組(依根因)

- 甲 每個呼叫重做整段(a1):`_tg_present_other` 每中一個 check/expect 就把「從那裡到結尾」交給 `_tg_call_scan`,裡面每次重剝、重建括號表。同族掃一次:`_tg_call_scan` 其他呼叫端(`_tg_present_stmt`、`_tg_call_parts` 各處)都只餵切好的一句,沒有同形狀;`raw[...].lstrip()` 也是對剩下整段做,一併改掉。
- 乙 lambda 形式的引數不認(c1、c2,含正確性席順帶指出的 `expect<Int>(5) { … }` 原有漏查):JUnit 5 的 `Supplier<String>` 訊息、Kotlin `check` 的 `lazyMessage`、kotlin.test `expect(expected, block)` 把 lambda 放進括號裡,同一件事——lambda 是引數之一。統一規則:拆訊息的 `_tg_present_args` 把最後一個 `{ … }` 或具名 `lazyMessage =` 當訊息(三個呼叫端 check、assertNotNull、assertTrue 各補一案 p17–p20);expect 兩個引數、第二個是 `{ … }` 算驗值;regex 認泛型寫法。
- 丙 沒有命名或沒有測試守的判準(c3、a2):p17 讓「先拆訊息」那一步有案例守;切段改成「分隔符只選一種」一行寫完、拿掉語意對不上的常數。

## 先查世界

- 這是第 3 輪,有值提醒的「哪些呼叫算驗值」已連三輪出 minor,每輪範圍縮小(r1 只看呼叫名 → r2 前置條件與錄製 → r3 lambda 引數寫法),都是同一份判準往邊角補,不是同一個洞重現;不換形狀。考慮過的換法:整類拿掉 check/expect 的特判(一律不當驗值)——會讓 `assertNotNull`+`check(r.size == 3)` 這類真的在驗值的測試被提醒,計劃第 16 點明寫要放掉,不採。
- PRIOR-ART:Kotlin 標準庫 `check(value: Boolean, lazyMessage: () -> Any)`——lambda 只在條件不成立時算出錯誤訊息;JUnit 5 `assertNotNull(Object, Supplier<String>)`——訊息延後產生。兩者都說明括號裡的 lambda 是訊息不是條件,採用「最後一個引數是 lambda 就當訊息」。來源(2026-12-22 查過)https://kotlinlang.org/api/core/kotlin-stdlib/kotlin/check.html 、https://junit.org/junit5/docs/5.3.0/api/org/junit/jupiter/api/Assertions.html ;kotlin.test `expect(expected, block)` 第 2 輪已查 https://kotlinlang.org/api/core/kotlin-test/kotlin.test/expect.html 。
- a1:括號表一趟算完、每個呼叫只拆自己那一段,是同檔 `_rg_bracket_map` 文件寫明的用法(「同一段文字要查很多個用這一支,深巢狀不會變平方級」),不另找外部做法。

## 修了什麼

- a1:`_tg_present_other(st, kraw)` 在剝過的本體算一次括號表,每個 check/expect 只把 `kraw` 裡它自己那一段交給 `_tg_call_scan`;後面接不接 `{` 改用定位比對,不再對剩下整段 lstrip。括號沒配上的跳過(編譯不過的本體)。拆引數改吃只剝註解、保留字串的那一份(架構席指出的字串版本不同)。測試:S12 加一組交錯 999 句 check,判讀耗時不超過只切句的 3 倍。
- 乙:`_tg_present_args` 多認 lambda 與 `lazyMessage =`;expect 兩引數第二個是 `{` 算驗值;`_TG_PRESENT_OTHER` 認 `expect<Int>(`。測試:p17–p20 要列、n23–n24 不列。
- a2:`t.split("→" if "→" in t else "->")`,拿掉 `_CHOICE_LAYER_TRIED_ARROW_RE`。
- 計劃第 16 點、S10 與 S12 預期值表、天花板照改。

## 去向

| id | 席 | 等級 | 去向 |
|---|---|---|---|
| c1 | 正確性 | minor | 折:expect 兩引數第二個是 lambda 算驗值 |
| c2 | 正確性 | minor | 折:拆訊息多認 lambda 與 lazyMessage = |
| c3 | 正確性 | minor | 折:p17 守住先拆訊息 |
| a1 | 架構對齊 | minor | 折:括號表算一次、每個呼叫只拆自己那段 |
| a2 | 架構對齊 | minor | 折:分隔符只選一種,拿掉常數 |
