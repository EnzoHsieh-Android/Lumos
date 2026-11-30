# code-選擇點表第五批 r3 收貨紀錄

## 修補配對案例(派工前列,給新席當待驗範圍;不是已修好的證明)

| 組 | 角色 | 待驗行為 | 出處 | 測試或 probe |
|---|---|---|---|---|
| G1 | repair | 每條第五批規則的每個名稱錨定(`^…$`)改鬆時,樣本測試會紅(近似名稱 MISS 行) | r2 e1 | `t_choice_samples_batch5`(逐條拿掉錨定) |
| G1 | repair | 具名引數靠 `=` 記號認的錨定被改鬆時,`rememberSaveable(k1 == 0) {` 該命中卻不中而紅 | r2 e1 | `t_choice_samples_batch5` |
| G1 | preserve | 第五批原有 HIT/MISS 行與前四批樣本結果不變 | 計劃 S5、S12 | `-k choice_samples` 全組 |
| G2 | repair | 計劃天花板第 2 條列出四種漏判寫法並寫明只是舉例;規格閘筆記與天花板第 6 條寫「兄弟套件本身的萬用 import 會算進來、只有上層套件不算」 | r2 e2、i1 | 對照 `_choice_also` 實際行為:`t_choice_points_batch5_saveable`、`t_choice_points_batch5_also_edges` |
| G2 | repair | 計劃 S5–S10、範圍 1、回退的稱呼統一成第五批;測試說明列數與列號讀法照實 | r2 i2、i3、a1、a2 | `t_choice_table_batch5`(型錄稱呼) |
| G2 | preserve | `_choice_also` 行為沒有改(這輪只改文件與樣本) | r2 修補範圍 | 修補差異裡 `scripts/lumos` 沒有變動 |

編排者自驗(派工前):把 C-70 規則的 `^doWork$` 改成 `doWork`,`t_choice_samples_batch5` 紅一支;還原後檔案逐位元組一致。
