# code-決定分類與等價證據與有值斷言 r2 修補的配對案例

給第 3 輪新席核對用:每組列「原問題(repair)」與「要維持的既有行為(preserve)」。這只是待驗範圍,不是作者判定已修好的證據;新席可以補案例。修前版本固定 2d4de6fa069ab2f74c9cc43b63f37e601174e627,修後版本見 r3-repair-binding.json 的 after_commit。出處欄寫計劃 `Projects/決定分類與等價證據與有值斷言_計劃` 的〈AI 自己補的決定〉點號或預期值表的條款編號。

| 組 | 角色 | 待驗行為 | 出處 | 選例依據 | 證據指標 | 沒涵蓋 |
|---|---|---|---|---|---|---|
| G1 | repair | `require(file.exists())` 加 `assertNotNull(r)` → 列 tq/presence-only(require 當前置條件,不算驗值) | 第 16 點;S10 | 第 2 輪正確性席的重現;Kotlin 官方文件:require 驗引數 | t_tq_guard_presence_detect p13 | 自寫的驗值輔助函式(計劃明寫不判) |
| G1 | repair | `assertNotNull(r)` 加 `require(r.v == 1)` → 照列(require 不論內容一律當前置條件) | 第 16 點;S10 | 同上 | t_tq_guard_presence_detect p14 | 拿 require 驗結果值的測試會被報(天花板) |
| G1 | repair | `assertNotNull(r)` 加 `check(r != null)` → 列(check 只問有值,跟其他有值斷言同類) | 第 16 點;S10 | 第 2 輪正確性席的重現 | t_tq_guard_presence_detect p15 | — |
| G1 | repair | `expect(repo.find()).andReturn(x)` 加 `assertNotNull(r)` → 列(EasyMock 錄製,後面不是 `{` 區塊) | 第 16 點;S10 | 第 2 輪正確性席的重現;EasyMock 使用手冊 | t_tq_guard_presence_detect p16 | — |
| G1 | preserve | `assertNotNull(r)` 加 `check(r.size == 3)`;`assertNotNull(foo())` 加 `expect(5) { r.size }` → 不列 | 第 16 點;S10 | 比對值的 check 與 kotlin.test 的 expect 區塊會丟例外,是真的驗值 | t_tq_guard_presence_detect n19、n20 | — |
| G1 | preserve | p1–p12 照列、n1–n18 與 n22 照不列 | 第 16 點;S10 | 該報的不能變漏報、不該報的不能變誤報 | t_tq_guard_presence_detect | `x.shouldNot(beNull())` 點呼叫寫法不列(第 2 輪放行) |
| G2 | repair | tried 項 `{ x -> x + 1 } 套在 1 → 2 → 2` → 收(有 → 就只用 → 切) | 第 9 點;S7 | 第 2 輪正確性席的重現:Kotlin 輸入常帶 lambda 的 -> | t_choice_layer_equiv_evidence 收下的案例 | — |
| G2 | repair | tried 項 `a->b -> x -> x`(只用 -> 卻切出四段)→ 退,訊息含「→」與「輸入本身」提示改用 → | 第 9 點;S7 | 寫不出三段時要告訴 AI 怎麼改 | t_choice_layer_equiv_evidence 退件那一案 | — |
| G2 | repair | 作答格式的例子後面多一句「輸入本身帶 -> 的,三段之間改用 →」 | 第 9 點;S7 | 提示要先講,不要等退件才講 | t_choice_layer_template | — |
| G2 | preserve | 只用 `->` 的三段、只用 `→` 的三段、只差空白的前後 → 收;兩段、四段、前後不同 → 退 | 第 9 點;S7 | 第 1 輪定下的規則不能變 | t_choice_layer_equiv_evidence 的 ★對照★ 與退件表 | 混用 → 與 -> 時以 → 為準,-> 當成輸入的字 |

修補自己的改壞驗證原始輸出在 r2-repro.txt。
