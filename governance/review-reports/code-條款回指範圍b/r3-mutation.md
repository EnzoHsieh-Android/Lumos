# code-條款回指範圍b r3 修補:機械式差異變異結果

做法:照 Google〈Practical Mutation Testing at Scale〉(https://arxiv.org/pdf/2102.11378)與 cargo-mutants `--in-diff`(https://mutants.rs/pr-diff.html),由實作代理在複本上對這次新增或改寫的範圍函式逐行一次套一個運算子(比較換鄰居、整數 ±1、字串換空、and/or、拿掉 not、條件換 True/False、return 換 None、刪陳述、正則量詞與錨點改寬改窄),每個變異跑範圍相關測試子集。變異腳本與逐筆結果留在編排者 scratchpad,不進卷證(卷證目錄不放腳本)。

| 項目 | 數量 |
|---|---|
| 變異總數 | 880 |
| 第一輪殺掉 | 717 |
| 第一輪存活 | 157 |
| 編不過 | 4 |
| 逾時 | 2(`_scope_items` 迴圈變無窮;不算成紅) |
| 存活之中補測試後殺掉 | 100 |
| 存活之中那一行被當多餘寫法刪掉或改寫 | 17 |
| 最後仍存活 | 40 |

最後存活 40 個:39 個判為行為等價(提早結束的加速判斷、已被上游截斷的長度、一定成立的邊界、只拿來自比對去重的編碼等);1 個(疑似變體正則「空白後接數字」的 `[0-9]` 改 `\d`)不等價,只影響 `[scope １]` 這種全形數字寫法會不會印提醒,計劃沒規定,刻意不補。

天花板:變異量測在拆函式(`_scope_items` 拆出 `_scope_pick_section`、`_scope_item_new`;`_choice_scope_hint` 拆出 `_choice_scope_route1`、`_choice_scope_route2`)之前做;拆分是原行搬移、相關測試全綠,但拆出的新函式沒有重跑變異。
