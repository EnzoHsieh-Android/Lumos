severity: minor

**1. 分層與依賴方向:對齊。**
- `_situation_rule_import_path` 放在 `scripts/lumos` 的 `_situation_rule_header_imports`(約 78580)與 `_situation_rule_has_import`(約 78592)之間。
- 前綴、擺放位置和「小函式在前、用的人在後」的順序,都跟既有 `_situation_rule_*` 一致。
- 呼叫端有兩個:同族的 `_situation_rule_has_import`,以及 `_choice_also`。
- `_choice_also` 修補前就已經直呼 `_situation_rule_header_scan`、`_situation_rule_header_imports`、`_situation_rule_imports_problem`(snapshot 中 `_choice_also` 內文)。所以這不是新的跨層直呼,是沿用既有方向。
- 修補把原本散在 `_situation_rule_has_import` 裡的拆法抽成一份,兩邊共用,沒有出現第二份拆法。

**2. 命名與錯誤處理:大致對齊,只有註解字樣不一致。**
- 列號常數 `_CB5_IDS`、`_CB5_SKIP`、`_CB5_RULES` 沿用 `_CB3_IDS` 的寫法(`_CB3_IDS` 在 `scripts/test_lumos.py:149239`):固定集合,跟表取交集。
- 規則 message 前綴全是「業務情境 …(換成 X,…)」,跟 `api.yml` 第三批列(約 435–679 行)一致。
- 測試名 `t_choice_points_batch5_*`、`t_choice_samples_batch5`、`t_choice_rule_shape_batch5` 跟 `t_choice_*_batch3` 同形。
- 批次稱呼在這輪統一成「第五批」。
- 不一致處:`_cb5_ids` 實際是 `& _CB5_IDS` 取交集,但兩個測試的 docstring 還寫「這批的列從出處欄讀」或「從型錄出處欄讀」。見下面第 3 問。

**3. 第二種做法:結構上沒有,只剩過期字樣。**
- `_situation_rule_import_path` 回傳 `(路徑, 別名)` 二元組。同族的 `_situation_rule_imports_problem` 本來就回 `(also, why)` 二元組,所以不算新形狀。
- 補 import 的判斷仍走既有的 `_situation_rule_imports_problem`,沒有另立原寫法套件表。
- 第五批認列的機制是固定常數 `_CB5_IDS`。修補已把計劃 S5 的「從出處欄讀,不寫死常數」改掉。
- 殘留的「出處欄」字樣在 `t_choice_samples_batch5` 和 `t_choice_rule_shape_batch5` 的 docstring,對不上實作。它是文字殘留,不是第二種機制。

severity: minor
blocking: 否
引句:「這批的列從出處欄讀;表裡已沒有的列號跳過、樣本檔不存在整個跳過;」

severity: minor
blocking: 否
引句:「不准再有雙重否定;這批 16 條都用到 has,預期全部要包。這批的列從型錄出處欄讀;規則檔裡一條這批規則都沒有時整段跳過(撤列)。」

不對齊共 2 條,其中 major 0 條
