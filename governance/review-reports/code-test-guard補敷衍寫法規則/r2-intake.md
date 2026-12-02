# code-test-guard補敷衍寫法規則 代碼審 r2 收貨紀錄

兩席(正確性-sonnet、架構對齊-sonnet)讀同一包 r2-pack.patch(修補差異要重讀的部分加整份改動的程式部分);從逐字稿存檔,report-normalize 已正規化、quote-check 對 r2-pack.patch 全數錨定、refcheck 全對得上。共 5 條:C1、C2、A1–A3;major 1 條(C1)。輪內有 major,全部折入。

## 機械重現(編排者)

| id | 重現 | 結果 |
|---|---|---|
| C1 | `_tg_const_cond("(" + " \|\| ".join(["a"]*n) + ") && false", "assertFalse")`:n=8000 0.34 秒、n=32000 5.59 秒(四倍輸入、約十六倍耗時) | HIT |
| C2 | `assertEquals("C++", "C++")` 修後 `_tg_fn_findings` 回空 | HIT |
| A1 | `_tg_depth` 自數括號,與 `_rg_bracket_map` 並存 | HIT(讀碼) |
| A2 | 取條件那一行在 `_tg_const_stmt` 與 `_tg_self_compare` 各一份 | HIT(讀碼) |
| A3 | `_tg_value_end` 自數深度,呼叫端已有 `br` | HIT(讀碼) |

refuted:無。

## 歸因

- C1:有證據的修復回歸——r1 修補新增的「最外層沒有 ||」逐個往前數括號;修前(87d6989b)同輸入 0.15 秒、修後 5.57 秒,結果相同只差耗時(席位兩版實跑,編排者重現修後)。
- C2:有證據的修復回歸——r1 修補新增的 `++` 排除沒剝字串;修前列、修後不列(席位兩版實跑,編排者重現修後)。
- A1–A3:r1 修補新增的小工具,屬做法對齊,非行為回歸。

## 處置(全折)

1. C1、A1:`_tg_const_cond` 改用 `_rg_bracket_map` 跳過括號一遍掃完(字串先換成同長度空白);拿掉 `_tg_depth`。n=128000 0.035 秒。補長條件 30000 個 `||` 的大輸入案例;改回逐個數括號會翻紅。
2. C2:`++`/`--` 先剝字串常值再找;補 `assertEquals("C++", "C++")` 正例;不剝字串會翻紅。
3. A2:抽出 `_tg_flip_cond`,`_tg_const_stmt` 與 `_tg_self_compare` 共用。
4. A3:`_tg_value_end` 改用呼叫端的 `br` 跳過括號;原本「值的括號跨行就不收」改壞後不會紅(跨行值正規化成 `listOf( a )`,本來就比不中斷言),拿掉,計劃同步。

## 先查世界

- PRIOR-ART:括號深度與最外層運算子——一遍掃描、遇到開括號查配對表跳到右括號,是線性時間的標準做法(同本檔 `_rg_bracket_map` 給測試防竄改比對用的配對表);逐個位置重算前綴深度是平方級。https://en.wikipedia.org/wiki/Shunting_yard_algorithm(運算子優先序與括號層級一遍處理)
- PRIOR-ART:副作用運算子——Kotlin 的 `++`/`--` 是遞增遞減運算子,字串常值裡的同樣字元不是運算子;先剝字串再判斷。https://kotlinlang.org/docs/operator-overloading.html#increments-and-decrements
