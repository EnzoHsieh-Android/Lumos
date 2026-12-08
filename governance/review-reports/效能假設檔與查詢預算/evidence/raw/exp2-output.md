| 環境 | orders 實際頁數/宣告頁數 | 活的列數 | q02 估計列(真 10) | q04 估計列(真 99 萬) | q06 估計列(真 2 萬) | 跟真灌計畫一致的查詢數 |
|---|---|---|---|---|---|---|
| exp_a | 18692/18692 | 2000000 | 10 | 990385 | 20070 | 15/15 |
| exp2_p0 | 0/18692 | 0 | 1 | 1 | 1 | 4/15 |
| exp2_p1 | 186/18692 | 744 | 1 | 9851 | 2 | 10/15 |
| exp2_p10 | 1869/18692 | 7476 | 1 | 99025 | 202 | 11/15 |
| exp2_p100 | 18692/18692 | 74768 | 10 | 990385 | 20070 | 14/15 |
| exp2_dead | 18692/18692 | 0 | 10 | 990185 | 20070 | 14/15 |

exp2_p0 不同的: q01→orders:Seq | - | orders ;; q02→orders:Seq | - | orders ;; q03→orders:Seq | - | orders ;; q05→orders:Seq | - | orders ;; q06→orders:Seq, users:Seq | NL | users>orders ;; q07→items:Seq, orders:Seq, users:Seq | NL/NL | users>orders>items ;; q09→orders:Seq | - | orders ;; q10→users:Seq | - | users ;; q12→orders:Seq, users:Seq | NL | users>orders ;; q13→items:Seq | - | items ;; q14→orders:Seq, users:Seq | NL | users>orders

exp2_p1 不同的: q02→orders:Idx(orders_user_id) | - | orders ;; q04→orders:Bitmap(orders_created_at) | - | orders ;; q06→orders:Idx(orders_user_id), users:Bitmap(users_city) | NL | users>orders ;; q07→items:Idx(items_order_id), orders:Idx(orders_user_id), users:Idx(users_email) | NL/NL | users>orders>items ;; q09→orders:Idx(orders_user_id) | - | orders

exp2_p10 不同的: q02→orders:Idx(orders_user_id) | - | orders ;; q04→orders:Bitmap(orders_created_at) | - | orders ;; q06→orders:Idx(orders_user_id), users:Bitmap(users_city) | NL | users>orders ;; q07→items:Idx(items_order_id), orders:Idx(orders_user_id), users:Idx(users_email) | NL/NL | users>orders>items

exp2_p100 不同的: q04→orders:Bitmap(orders_created_at) | - | orders

exp2_dead 不同的: q04→orders:Bitmap(orders_created_at) | - | orders
