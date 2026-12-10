基線(PG18、預設設定)每道查詢讀的頁數: {'q01': 4, 'q02': 13, 'q03': 127, 'q04': 18692, 'q05': 2013, 'q06': 20629, 'q07': 57, 'q08': 18708, 'q09': 103, 'q10': 175, 'q11': 1955, 'q12': 20647, 'q13': 4, 'q14': 2452, 'q15': 18692}

| 無害改動 | 題數 | 完整形狀不等 | 存取+連接簽名不等 | 大表新出現循序掃描 | 讀的頁數 > 基線×1.1 | 讀的頁數 > 基線×1.1 且多 10 頁以上 |
|---|---|---|---|---|---|---|
| 加三個不相關的索引 | 15 | 0 | 0 | 0 | 0 | 0 |
| work_mem 4MB→64MB | 15 | 0 | 0 | 0 | 0 | 0 |
| work_mem 4MB→64kB | 15 | 2 | 2 | 1 | 2 | 2 |
| 重跑一次 ANALYZE | 15 | 0 | 0 | 0 | 0 | 0 |
| 跑一次 VACUUM | 15 | 1 | 1 | 0 | 0 | 0 |
| PG18→PG17(同資料) | 15 | 0 | 0 | 0 | 0 | 0 |
| 等價改寫(5 道) | 5 | 0 | 0 | 0 | 0 | 0 |
| 資料長 10% 後重新 ANALYZE | 15 | 0 | 0 | 0 | 0 | 0 |
| 關掉平行查詢(常見調校) | 15 | 5 | 0 | 0 | 0 | 0 |
| random_page_cost 4→1.1(固態硬碟常見調校) | 15 | 6 | 6 | 0 | 2 | 2 |
| **合計** | 140 | 14(10.0%) | 9(6.4%) | 1(0.7%) | 4(2.9%) | 4(2.9%) |

誤紅明細:
- work_mem 4MB→64kB / q03 窄範圍:形狀不等;簽名 orders:Bitmap(orders_created_at) | - | orders → orders:Idx(orders_created_at) | - | orders;頁數 127→5517
- work_mem 4MB→64kB / q14 連接加聚合:形狀不等;簽名 orders:Bitmap(orders_created_at), users:Seq | HJ | users>orders → orders:Seq, users:Seq | HJ | users>orders;新循序掃描 ['orders'];頁數 2452→20658
- 跑一次 VACUUM / q08 聚合:形狀不等;簽名 orders:Seq | - | orders → orders:IdxOnly(orders_status) | - | orders;(頁數 18708→1689)
- 關掉平行查詢(常見調校) / q06 兩表連接:形狀不等;(頁數 20629→20629)
- 關掉平行查詢(常見調校) / q08 聚合:形狀不等;(頁數 18708→18692)
- 關掉平行查詢(常見調校) / q12 EXISTS:形狀不等;(頁數 20647→20647)
- 關掉平行查詢(常見調校) / q14 連接加聚合:形狀不等;(頁數 2452→2444)
- 關掉平行查詢(常見調校) / q15 沒索引的篩選:形狀不等;(頁數 18692→18692)
- random_page_cost 4→1.1(固態硬碟常見調校) / q02 外鍵等值:形狀不等;簽名 orders:Bitmap(orders_user_id) | - | orders → orders:Idx(orders_user_id) | - | orders;(頁數 13→13)
- random_page_cost 4→1.1(固態硬碟常見調校) / q04 寬範圍:形狀不等;簽名 orders:Seq | - | orders → orders:Idx(orders_created_at) | - | orders;頁數 18692→998127
- random_page_cost 4→1.1(固態硬碟常見調校) / q06 兩表連接:形狀不等;簽名 orders:Seq, users:Bitmap(users_city) | HJ | orders>users → orders:Idx(orders_user_id), users:Bitmap(users_city) | NL | users>orders;頁數 20629→27958
- random_page_cost 4→1.1(固態硬碟常見調校) / q07 三表連接:形狀不等;簽名 items:Idx(items_order_id), orders:Bitmap(orders_user_id), users:Idx(users_email) | NL/NL | users>orders>items → items:Idx(items_order_id), orders:Idx(orders_user_id), users:Idx(users_email) | NL/NL | users>orders>items;(頁數 57→57)
- random_page_cost 4→1.1(固態硬碟常見調校) / q09 IN 清單:形狀不等;簽名 orders:Bitmap(orders_user_id) | - | orders → orders:Idx(orders_user_id) | - | orders;(頁數 103→103)
- random_page_cost 4→1.1(固態硬碟常見調校) / q12 EXISTS:形狀不等;簽名 orders:Seq, users:Seq | HJ | users>orders → orders:Seq, users:Idx(users_pkey) | NL | orders>users;(頁數 20647→19412)
