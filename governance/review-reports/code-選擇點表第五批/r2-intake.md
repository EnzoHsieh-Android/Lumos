# code-選擇點表第五批 r2 收貨紀錄

## 修補配對案例(派工前列,給新席當待驗範圍;不是已修好的證明)

| 組 | 角色 | 待驗行為 | 出處 | 測試或 probe |
|---|---|---|---|---|
| G1 | repair | `_choice_also` 與 `_situation_rule_has_import` 共用同一支拆 import 路徑與別名的函式 | r1 a3/g4;專案單一源原則 | `t_situation_rule_import_flag_rejects`(Tab 隔開的 as 別名) |
| G1 | preserve | `_situation_rule_has_import` 對既有情境題的判斷不變(別名、萬用、同名) | Systems/規格閘 situation-rule WHY | `-k situation_rule` 全組 |
| G2 | repair | 第五批測試用固定常數 C-56~C-71 認列,不讀出處欄字樣 | r1 a2/i5;前幾批 `_CB3_IDS` | `t_choice_samples_batch5`、`t_choice_table_batch5` |
| G2 | preserve | 第三批篩法只看 C-38~C-55、第五批問題不讓第三批紅 | 計劃 S12 | `t_choice_samples_batch3` |
| G3 | repair | 原寫法用別名 import 時,`_choice_also` 現在會補兄弟寫法 import(新行為被釘住) | r1 g1/i4/c1 | `t_choice_points_batch5_also_edges` |
| G4 | repair | 無關萬用 import(`java.util.*`)也會補(天花板第 6 條承認的取捨被釘住) | 計劃天花板第 6 條 | `t_choice_points_batch5_also_edges` |
| G3/G4 | preserve | 前三批 Flow 列在「沒有任何 import」「只有 kotlinx.coroutines.*」時不補 | 計劃 S1 預期值表 | `t_choice_points_batch3_api`、`t_choice_points_batch5_saveable` |
| G5 | repair | 拿掉等價死碼 `p[:-2] != pkg`,結果不變 | r1 g3 | `t_choice_points_batch5_saveable` |
| G6 | repair | 16 條規則 message 前綴「業務情境」、型錄與測試批次稱呼統一「第五批」、翻案行「第五批翻案:」 | r1 a1 | `t_choice_table_batch5` |
| G6 | preserve | 第一版六支樣本檔挑法不變 | 計劃 S7 | `t_choice_points_batch5_stable` |

編排者自驗(派工前):把 `_CB5_IDS` 少算 C-71,第五批測試仍全綠——固定常數做法的既有弱點(前幾批同樣),漏算的列仍由規則包自檢的全樣本核對守;記為已知取捨,不開修補。
