severity: clean

本輪沒有 finding。

## 三問

**1. 原問題的修復效果有何行為證據？**
- claim：字面 "lint-new" 讓 `t_gov_split_pairs_drift` 找得到 `("lint-new","passed")` 的寫入點。
- input：修後 c157ccdc 的 `scripts/lumos`。
- expected：該測試綠。
- case_source：測試的 `call` regex 是 `_gate_event\w*\([^()\n]*"lint-new", *"passed"`。
- 修後命令：`python3.14 scripts/test_lumos.py -k t_gov_split_pairs_drift`，結果 4 passed、0 failed。
- 修前（變異法）：我在修後樹上把字面改回 `_LINT_NEW_GATE_NAME`，同一命令變成 3 passed、1 failed（測試紅）。
- 修前沒有在 a9bdfb29 上實跑，依據是這個變異。CI 在 a9bdfb29 的第 9–10 片紅，與變異一致。
- comparison：修前紅、修後綠。歸因：修補有效，是有證據的修復。

**2. 修補處的正常、錯誤與相鄰呼叫路徑是否仍成立？**
- `scripts/lumos` 的 `_LINT_NEW_GATE_NAME` 值是 "lint-new"，常數仍在，其他寫入點仍用它。
  - 47280 行寫 waived。
  - 91385 行寫 `_kind`。
  - 這些都不受這次字面改動影響。
- `_KNOWN_GATES` 在 18768 行收了 "lint-new"，`_GOV_LOCAL_PAIRS` 在 1642 行有 `("lint-new","passed")`，兩者都認得。
- 「乾淨通過記 passed、沒檢查到不記」由 `t_csharp_lab_fixes_batch2`（184123–184131 行）覆蓋。
- 本席跑 `-k t_csharp_lab_fixes_batch`，結果 64 passed、0 failed。

**3. 新發現的同一案例在修前、修後各是什麼結果？**
沒有新發現。

## 其他核對

- **S36 正則**：`scripts/templates/csharp-arch-target.md` 第 228 行是 `MongoDB\.(Driver|Bson)(\.|$)`。
  - MongoDB.Bson：中（歸「該中」，正確）。
  - MongoDBX.Bson：不中，因為 `MongoDB` 後面接的是 X，不是 `\.`。
  - MongoDB：不中，因為沒有 `.Driver` 或 `.Bson`。
- **S36 測試**：`t_arch_template_csharp_rule_shapes` 整支 426 passed、0 failed。
- **全 repo grep**：MongoDB.Bson 只出現在下列幾處，沒有任何地方仍把它當「不該中」。
  - `scripts/test_lumos.py` 的 118380 行（hit 清單）。
  - `scripts/test_lumos.py` 的 183988 行（`t_csharp_lab_fixes_batch1` 的「該中」）。
  - 範本與兩篇筆記。
- **對照組強度**：`t_csharp_lab_fixes_batch1` 在 183990 行另外有 MongoDBX.Bson、Shop.Domain.Bson、MongoDB 三個不中案例，已獨立覆蓋。S36 的 MongoDBX.Bson 只是重複守衛，不構成缺口。
- **弱點（只記不報）**：`t_gov_split_pairs_drift` 的 regex 只看字面 `"lint-new", "passed"` 存在於 `_gate_event*(` 括號內，不驗證它真的是 clean 路徑上那一行。我沒有證據顯示有誤配，其他位置也沒有同字面的寫入。

## 圖譜鏡頭

- 固定席節點沒附（鏡頭超時），派工詞說不用補算，所以不逐條答。
- 兩篇筆記只各新增一條 PITFALL，沒有改既有宣稱。
  - `Systems/csharp-arch-template.md` 補的是 S36 對照組。
  - `Systems/pitfalls-lint-adapter.md` 補的是閘名字面。
  - 兩條都帶 `[出處:]` `[根因:]` `[test:]`，指向的測試存在且本席跑綠。
- 本席沒有讀 `residual-index.json`，也沒翻殘留索引的問答編號。
- 角色卡：這次沒附，略過。
- ruff 類不報。

## 未驗範圍

- 沒跑全套，也沒在 a9bdfb29 上實跑修前測試，修前只有變異對照。
- `t_gov_split_pairs_drift` 的 regex 屬性沒做更多變異。我只驗了「改回常數會紅」。

總結:最高嚴重度 clean
