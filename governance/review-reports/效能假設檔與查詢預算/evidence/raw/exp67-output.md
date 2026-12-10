
## 三張表一起估錯 k 倍

| 假設列數是真實的幾倍 | orders 估計列數(q15 的全表) | 跟真實計畫不同的查詢數(共 15) | 哪幾道 | 選錯的代價(在真資料上實跑:錯的計畫讀的頁數/對的) |
|---|---|---|---|---|
| 0.1 | 200000 | 4 | q02, q04, q06, q07 | q02 13/13(1.0 倍); q04 10944/18692(0.6 倍); q06 27958/20629(1.4 倍); q07 57/57(1.0 倍) |
| 0.3 | 600000 | 2 | q04, q06 | q04 10944/18692(0.6 倍); q06 27958/20629(1.4 倍) |
| 0.5 | 1000000 | 2 | q04, q14 | q04 10944/18692(0.6 倍); q14 None/2452(逼不出來,沒量) |
| 1 | 2000000 | 1 | q04 | q04 10944/18692(0.6 倍) |
| 2 | 4000000 | 2 | q04, q14 | q04 10944/18692(0.6 倍); q14 None/2452(逼不出來,沒量) |
| 3 | 6000000 | 1 | q04 | q04 10944/18692(0.6 倍) |
| 10 | 20000000 | 1 | q14 | q14 None/2452(逼不出來,沒量) |

| 上下界 | 計畫在下界、中點、上界之間有翻的查詢數(共 15) | 哪幾道 |
|---|---|---|
| 0.5 倍–2 倍 | 1(7%) | q14 |
| 0.3 倍–3 倍 | 1(7%) | q06 |
| 0.1 倍–10 倍 | 5(33%) | q02, q04, q06, q07, q14 |

每道查詢在各倍數下的計畫(跟真實不同的才列):
- q02 外鍵等值(真實:orders:Bitmap(orders_user_id) | - | orders): 0.1 倍→orders:Idx(orders_user_id) | - | orders
- q04 寬範圍(真實:orders:Seq | - | orders): 0.1 倍→orders:Bitmap(orders_created_at) | - | orders ;; 0.3 倍→orders:Bitmap(orders_created_at) | - | orders ;; 0.5 倍→orders:Bitmap(orders_created_at) | - | orders ;; 1 倍→orders:Bitmap(orders_created_at) | - | orders ;; 2 倍→orders:Bitmap(orders_created_at) | - | orders ;; 3 倍→orders:Bitmap(orders_created_at) | - | orders
- q06 兩表連接(真實:orders:Seq, users:Bitmap(users_city) | HJ | orders>users): 0.1 倍→orders:Idx(orders_user_id), users:Bitmap(users_city) | NL | users>orders ;; 0.3 倍→orders:Idx(orders_user_id), users:Bitmap(users_city) | NL | users>orders
- q07 三表連接(真實:items:Idx(items_order_id), orders:Bitmap(orders_user_id), users:Idx(users_email) | NL/NL | users>orders>items): 0.1 倍→items:Idx(items_order_id), orders:Idx(orders_user_id), users:Idx(users_email) | NL/NL | users>orders>items
- q14 連接加聚合(真實:orders:Bitmap(orders_created_at), users:Seq | HJ | users>orders): 0.5 倍→orders:Bitmap(orders_created_at), users:Seq | HJ | orders>users ;; 2 倍→orders:Bitmap(orders_created_at), users:Seq | HJ | orders>users ;; 10 倍→orders:Bitmap(orders_created_at), users:Seq | HJ | orders>users

## 只有訂單與品項估錯 k 倍(使用者表估對)

| 假設列數是真實的幾倍 | orders 估計列數(q15 的全表) | 跟真實計畫不同的查詢數(共 15) | 哪幾道 | 選錯的代價(在真資料上實跑:錯的計畫讀的頁數/對的) |
|---|---|---|---|---|
| 0.1 | 200000 | 4 | q02, q04, q07, q12 | q02 13/13(1.0 倍); q04 10944/18692(0.6 倍); q07 57/57(1.0 倍); q12 19412/20647(0.9 倍) |
| 0.3 | 600000 | 2 | q04, q12 | q04 10944/18692(0.6 倍); q12 19412/20647(0.9 倍) |
| 0.5 | 1000000 | 2 | q04, q12 | q04 10944/18692(0.6 倍); q12 19412/20647(0.9 倍) |
| 1 | 2000000 | 1 | q04 | q04 10944/18692(0.6 倍) |
| 2 | 4000000 | 2 | q04, q14 | q04 10944/18692(0.6 倍); q14 None/2452(逼不出來,沒量) |
| 3 | 6000000 | 2 | q04, q14 | q04 10944/18692(0.6 倍); q14 None/2452(逼不出來,沒量) |
| 10 | 20000000 | 1 | q14 | q14 None/2452(逼不出來,沒量) |

| 上下界 | 計畫在下界、中點、上界之間有翻的查詢數(共 15) | 哪幾道 |
|---|---|---|
| 0.5 倍–2 倍 | 2(13%) | q12, q14 |
| 0.3 倍–3 倍 | 2(13%) | q12, q14 |
| 0.1 倍–10 倍 | 5(33%) | q02, q04, q07, q12, q14 |
