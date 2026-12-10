真相:zip 完全決定 city;city7 且 z7-7 的使用者實際 2000 人(占 1%);(city, zip) 實際只有 100 組。

| 查詢 | 沒宣告:估計/實際(誤差倍數) | 宣告後:估計/實際(誤差倍數) | 計畫有沒有變 | 讀的頁數 沒宣告→宣告後 | 毫秒 沒宣告→宣告後 |
|---|---|---|---|---|---|
| 單表兩個條件 | 22/2000(91 倍) | 1987/2000(1.0 倍) | 沒變 | 1937→1937 | 2.2→7.8 |
| 連接訂單 | 22/2000(91 倍) | 1169/2000(1.7 倍) | **變了**:orders:Bitmap(orders_user_id), users:Bitmap(users_city) | NL | users>orders → orders:Seq, users:Bitmap(users_city) | HJ | orders>users | 27937→20629 | 592.2→119.9 |
| 連接訂單與品項 | 22/2000(91 倍) | 1169/2000(1.7 倍) | **變了**:items:IdxOnly(items_order_id), orders:Bitmap(orders_user_id), users:Bitmap(users_city) | NL/NL | users>orders>items → items:IdxOnly(items_order_id), orders:Seq, users:Bitmap(users_city) | NL/HJ | orders>users>items | 108065→100759 | 676.8→203.9 |
| 連接後排序取 50 | 22/2000(91 倍) | 1/50(50.5 倍) | **變了**:orders:Bitmap(orders_user_id), users:Bitmap(users_city) | NL | users>orders → orders:Idx(orders_created_at), users:Idx(users_pkey) | NL | orders>users | 27940→25261 | 681.0→13.5 |
| 兩欄分組 | 10000/100(100 倍) | 100/100(1.0 倍) | 沒變 | 1955→1963 | 39.2→27.9 |
