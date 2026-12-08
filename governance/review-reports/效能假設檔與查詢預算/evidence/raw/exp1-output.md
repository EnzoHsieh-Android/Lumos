a 建好 13 秒
統計匯出 27514 位元組; 
exp_a items|4000000|25478|25478 ; orders|2000000|18692|18692 ; users|200000|1955|1955
exp_b items|40000|255|255 ; orders|20000|187|187 ; users|2000|19|19
exp_c items|400|3|3 ; orders|200|2|2 ; users|20|1|1
exp_d items|4000000|25478|0 ; orders|2000000|18692|0 ; users|200000|1955|0

| 查詢 | 真灌的計畫(存取 | 連接 | 順序) | 縮 100 倍 | 縮 10000 倍 | 空表+搬統計 | 頂層估計列數 a/b/c/d |
|---|---|---|---|---|---|
| q01 主鍵等值 | orders:Idx(orders_pkey) | - | orders | 同 | **不同**:orders:Seq | - | orders | **不同**:orders:Seq | - | orders | 1/1/1/1 |
| q02 外鍵等值 | orders:Bitmap(orders_user_id) | - | orders | 同 | **不同**:orders:Seq | - | orders | **不同**:orders:Seq | - | orders | 10/10/10/1 |
| q03 窄範圍 | orders:Bitmap(orders_created_at) | - | orders | **不同**:orders:Idx(orders_created_at) | - | orders | **不同**:orders:Seq | - | orders | **不同**:orders:Seq | - | orders | 5952/85/1/1 |
| q04 寬範圍 | orders:Seq | - | orders | 同 | 同 | 同 | 990385/15331/200/1 |
| q05 排序分頁 | orders:Idx(orders_created_at) | - | orders | 同 | **不同**:orders:Seq | - | orders | **不同**:orders:Seq | - | orders | 20/20/2/1 |
| q06 兩表連接 | orders:Seq, users:Bitmap(users_city) | HJ | orders>users | 同 | **不同**:orders:Seq, users:Seq | HJ | orders>users | **不同**:orders:Seq, users:Seq | NL | users>orders | 20070/200/10/1 |
| q07 三表連接 | items:Idx(items_order_id), orders:Bitmap(orders_user_id), users:Idx(users_email) | NL/NL | users>orders>items | 同 | **不同**:items:Idx(items_order_id), orders:Seq, users:Seq | NL/HJ | orders>users>items | **不同**:items:Seq, orders:Seq, users:Seq | NL/NL | users>orders>items | 20/20/20/1 |
| q08 聚合 | orders:Seq | - | orders | 同 | 同 | 同 | 5/5/5/1 |
| q09 IN 清單 | orders:Bitmap(orders_user_id) | - | orders | 同 | **不同**:orders:Seq | - | orders | **不同**:orders:Seq | - | orders | 101/100/100/1 |
| q10 LIKE 前綴 | users:Bitmap(users_email) | - | users | 同 | **不同**:users:Seq | - | users | **不同**:users:Seq | - | users | 10101/101/1/1 |
| q11 LIKE 前置萬用 | users:Seq | - | users | 同 | 同 | 同 | 2020/20/1/1 |
| q12 EXISTS | orders:Seq, users:Seq | HJ | users>orders | 同 | 同 | **不同**:orders:Seq, users:Seq | NL | users>orders | 1695/18/1/1 |
| q13 逐單查品項 | items:IdxOnly(items_order_id) | - | items | 同 | **不同**:items:Bitmap(items_order_id) | - | items | **不同**:items:Seq | - | items | 1/1/1/1 |
| q14 連接加聚合 | orders:Bitmap(orders_created_at), users:Seq | HJ | users>orders | **不同**:orders:Idx(orders_created_at), users:Seq | HJ | orders>users | **不同**:orders:Seq, users:Seq | HJ | users>orders | **不同**:orders:Seq, users:Seq | NL | users>orders | 10/10/1/1 |
| q15 沒索引的篩選 | orders:Seq | - | orders | 同 | 同 | 同 | 200/2/1/1 |
縮 100 倍:跟真灌一致 13/15
縮 10000 倍:跟真灌一致 5/15
空表+搬統計:跟真灌一致 4/15
