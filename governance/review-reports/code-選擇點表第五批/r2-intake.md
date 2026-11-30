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

## r2 席報告收貨(七席同輪收齊才落地,從逐字稿存)

格式退回兩席(邊界、整合:等級寫在列表項或縮排裡),只改格式;引句全錨定。正確性、通才、資安 clean。資源席自承在被審 repo 根誤跑一次 `git checkout -q --detach` 再切回;編排者核對 reflog:只有 checkout 兩筆、HEAD 與工作目錄沒變。三個審查席實驗目錄收齊後用字面路徑刪除。

席:正確性(clean)、邊界(minor,e1–e2)、資源(minor,r1)、整合(minor,i1–i3)、通才(clean)、架構對齊(minor,a1–a2)、資安(clean)。

| id | 一句 | 歸因(兩版證據) | 去向 |
|---|---|---|---|
| e1 | 樣本缺近似名稱 MISS(doWorkHelper、MyResult、MyOnConflictStrategy),名稱錨定被改鬆照綠 | 原有漏查(邊界席:樣本與錨定兩版相同) | 折:補近似名稱 MISS,逐條拿掉錨定驗紅 |
| e2 | 天花板第 2 條漏判清單不全(完整套件名 rememberSaveable、this.rememberSaveable、括號字面值、別的接收者賦值) | 原有漏查 | 折:補清單 |
| r1 | `_choice_also` 每次呼叫掃整份檔兩次 | 原有漏查(資源席兩版實測耗時相同) | 放行:修補前即如此,一般檔 import 不到百行 |
| i1 | 規格閘 WHY 與天花板第 6 條仍寫「兄弟套件本身不算」,程式已刪該條件 | 修補回歸(r1 G5 刪條件時文件沒跟上;輸出不變) | 折 |
| i2 | 測試說明寫 S1 六列,實為八列 | 修補回歸(r1 補兩列 S1 時沒改) | 折 |
| i3 | 計劃 S5、S7–S10、回退仍叫「Android 批」 | 修補回歸(r1 統一稱呼漏改) | 折 |
| a1、a2 | 兩支測試說明仍寫「從出處欄讀」 | 修補回歸(r1 G2 改固定常數時沒改說明) | 折 |

三問彙整:正確性、邊界兩席各自拿修前 01f2a817 與修後 4b45f2d9 載入 `_choice_also`,對同一批 30 種以上檔頭寫法比較回傳值,兩版逐字相同——修補沒有改變行為。通才席未跑完 `-k situation_rule` 全組(G1 preserve),整合席未在修前重跑「修前紅」;這兩項留給第三輪與推送前全套。
