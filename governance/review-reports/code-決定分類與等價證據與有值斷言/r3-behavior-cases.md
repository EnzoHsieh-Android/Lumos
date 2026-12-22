# code-決定分類與等價證據與有值斷言 r3 修補的配對案例

給第 4 輪新席核對用:每組列「原問題(repair)」與「要維持的既有行為(preserve)」。這只是待驗範圍,不是作者判定已修好的證據;新席可以補案例。修前版本固定 6120583759074e6d47c9729b7a9895501cd8691f,修後版本見 r4-repair-binding.json 的 after_commit。出處欄寫計劃 `Projects/決定分類與等價證據與有值斷言_計劃` 的〈AI 自己補的決定〉點號或預期值表的條款編號。

| 組 | 角色 | 待驗行為 | 出處 | 選例依據 | 證據指標 | 沒涵蓋 |
|---|---|---|---|---|---|---|
| G1 | repair | 一支新測試交錯 999 句 `assertNotNull(xN)` 與 999 句 `check(xN != null)` → 列 tq/presence-only,判讀耗時不超過只切句的 3 倍 | 第 16 點;S12 | 第 3 輪架構對齊席:每個呼叫重剝剩下整段 | t_tq_guard_presence_detect 的 S12 第二組 | 深巢狀 `check(check(…))` 這種編譯不過或不合理的寫法沒量 |
| G1 | preserve | 1999 句 `assertNotNull(x)` 照列、耗時不超過只切句的 3 倍;剛好 2000 句不列 | S12;S10 | 原本的大輸入條款 | t_tq_guard_presence_detect 的 S12 第一組、S10 上限案 | — |
| G2 | repair | `assertNotNull(r)` 加 `check(r != null, { "要有值" })`;`check(r != null, lazyMessage = { "m" })` 加 `assertNotNull(r)` → 列 | 第 16 點;S10 | 第 3 輪正確性席;Kotlin `check(value, lazyMessage)` 的 lambda 是訊息 | t_tq_guard_presence_detect p17、p18 | — |
| G2 | repair | `assertNotNull(r, { "要有值" })`、`assertTrue(r != null, { "要有值" })` → 列 | 第 16 點;S10 | 拆訊息的函式三個呼叫端各一案;JUnit 5 `Supplier<String>` 訊息 | t_tq_guard_presence_detect p19、p20 | — |
| G2 | repair | `assertNotNull(r)` 加 `expect(5, { r.size })`、`expect<Int>(5) { r.size }` → 不列 | 第 16 點;S10 | 第 3 輪正確性席;kotlin.test `expect(expected, block)` | t_tq_guard_presence_detect n23、n24 | — |
| G2 | preserve | `check(r.size == 3)`、`expect(5) { r.size }` → 不列;`check(r != null)`、`require(…)`、EasyMock `expect(…).andReturn(…)` → 列;p1–p16、n1–n22 照舊 | 第 16 點;S10 | 前兩輪定下的判法 | t_tq_guard_presence_detect | `x.shouldNot(beNull())` 點呼叫寫法不列(第 2 輪放行) |
| G3 | repair | check 分支先拆訊息那一步改壞(改成 `list(args)`)→ 測試紅 | 第 16 點 | 第 3 輪正確性席:原本照綠 | p17;r3-repro.txt 的 R6 | — |
| G4 | repair | tried 的切段只選一種分隔符:有 → 只用 → 切,沒有才用 ->;用不到的常數拿掉 | 第 9 點;S7 | 第 3 輪架構對齊席:同一個常數掛兩種語意 | t_choice_layer_equiv_evidence;r3-repro.txt 的 R8 | — |
| G4 | preserve | `{ x -> x + 1 } 套在 1 → 2 → 2`、`1 -> 2 -> 2`、只差空白 → 收;`a->b -> x -> x` 退且訊息教改用 → | 第 9 點;S7 | 第 2 輪定下的規則 | t_choice_layer_equiv_evidence | — |

修補自己的改壞驗證原始輸出在 r3-repro.txt。
