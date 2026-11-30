severity: clean

本席沒有 finding。

**已驗的主張(都有實跑證據)**
1. `_choice_also` 的兩版行為一致。我在修前 `01f2a8179` 和修後 `4b45f2d9` 各跑同一支探針,分別呼叫 `_choice_also`。import 行的形狀涵蓋:
   - Tab 分隔、多個空白
   - `as` 在行尾(無別名)、`as rs`、Tab 隔開的 `as`、區塊註解夾在中間
   - 反引號識別字、跨行拆開的 import
   - 兄弟套件萬用 import、上層萬用 import
   - 兄弟寫法已用別名 import、別人的類別別名成 `remember`、尾巴相像的 `rememberSaveableX`
   - 分號串接
   - 兩版輸出逐字相同(`diff` 無差異)。
2. 萬用 import 判斷那行(`lower`)拿掉「兄弟套件本身不算」這個排除條件後,結果也不變。兄弟套件的萬用 import 會進到 `lower`,但下一步 `_situation_rule_imports_problem` 的 `has_import` 判斷會因為 `<套件>.*` 而回 `why`,最後還是不補。所以這處改動不改行為,只讓註解與實作一致。這不是回歸。
3. 共用函式 `_situation_rule_import_path` 的拆法跟修前 `_situation_rule_has_import` 內嵌的拆法等價:`got` 去空白,`alias` 取 `as` 後面並去空白。
4. 破壞測試,各改壞一次,先把 `-k` 子集的基準跑成全綠(`choice_points_batch5` 31 條、`situation_rule_import_flag` 49 條)才開始改:
   - M1(拆法不剝 `as`):`t_choice_points_batch5_also_edges` 和 `t_situation_rule_import_flag_rejects` 各一條紅(Tab 別名那條)。
   - M2(別名回傳固定空字串):第五批兩支都綠,只有 `t_situation_rule_import_flag_rejects` 紅。`_choice_also` 只取 `[0]`,不依賴別名,所以這是預期結果。
   - M4(拿掉 `not pkg.startswith(p[:-1])`):`t_choice_points_batch5_saveable` 的「`kotlinx.coroutines.*` 照舊不補」那條紅。

**回答三問**
- ① 原問題(`_choice_also` 與 `_situation_rule_has_import` 各拆一份、行為可能不一致)的修復證據:兩呼叫端共用 `_situation_rule_import_path`,上列 M1 讓兩邊的測試同時紅。
- ② 修補處的正常、錯誤與相鄰路徑:沒有任何探針輸入在修前修後給出不同結果,正常補、不補、拒絕三種路徑都一致。
- ③ 新發現的同一案例修前修後:本席沒有新發現,所以沒有對照案例。

**未驗範圍**
- 沒跑全套測試,只跑 `-k choice_points_batch5` 和 `-k situation_rule_import_flag`。
- 沒驗 ast-grep 規則與樣本的匹配。
- 沒驗型錄文字、WHY 筆記、計劃的內容正確性。
- 探針只用 `rememberSaveable` 這一列,其餘 15 列沒逐列走。

我建的暫存已清:`/tmp/lumos-seat-work/code-選擇點表第五批/正確性-sonnet/` 下的 `a`、`b` 兩個解包副本,和 4 個 `gctl-run-*` 現場。留著的只有 `probe.py`、`mut.py`、`lumos.orig` 等小檔。

最嚴重 severity:clean;blocking 共 0 條
