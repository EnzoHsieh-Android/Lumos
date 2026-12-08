真資料 user_id 分布: 1|400000 ; 100|300 ; 2002|10
均勻庫的欄位統計: user_id|200000|t|t ; status|5|t|t

| 欄位與參數 | 查詢形狀 | 真資料的計畫 | 搬真統計 | 均勻統計 | 均勻估計列/真統計估計列 | 選錯的代價(讀的頁數:錯的/對的) |
|---|---|---|---|---|---|---|
| user_id=1 熱門(占 20%) | 等值 | orders:Bitmap(orders_user_id) | - | orders | 同 | 同 | 10/388000 |  |
| user_id=1 熱門(占 20%) | 等值+排序取 20 | orders:Idx(orders_created_at) | - | orders | 同 | **不同**:orders:Bitmap(orders_user_id) | - | orders | 10/388000 | 19085/97(196.8 倍) |
| user_id=1 熱門(占 20%) | 連接品項 | items:Seq, orders:Bitmap(orders_user_id) | HJ | items>orders | 同 | **不同**:items:IdxOnly(items_order_id), orders:Bitmap(orders_user_id) | NL | orders>items | 10/161667 | 1621621/44509(36.4 倍) |
| user_id=1 熱門(占 20%) | 連接使用者 | orders:Bitmap(orders_user_id), users:Idx(users_pkey) | NL | orders>users | 同 | **不同**:orders:Bitmap(orders_user_id), users:Idx(users_pkey) | NL | users>orders | 10/161667 | None/19101(強制不出那個計畫,沒量) |
| user_id=100 中間(約 300 筆) | 等值 | orders:Bitmap(orders_user_id) | - | orders | 同 | 同 | 10/56 |  |
| user_id=100 中間(約 300 筆) | 等值+排序取 20 | orders:Bitmap(orders_user_id) | - | orders | 同 | 同 | 10/56 |  |
| user_id=100 中間(約 300 筆) | 連接品項 | items:IdxOnly(items_order_id), orders:Bitmap(orders_user_id) | NL | orders>items | 同 | 同 | 10/56 |  |
| user_id=100 中間(約 300 筆) | 連接使用者 | orders:Bitmap(orders_user_id), users:Idx(users_pkey) | NL | users>orders | 同 | 同 | 10/56 |  |
| user_id=2002 冷門(10 筆) | 等值 | orders:Bitmap(orders_user_id) | - | orders | 同 | 同 | 10/56 |  |
| user_id=2002 冷門(10 筆) | 等值+排序取 20 | orders:Bitmap(orders_user_id) | - | orders | 同 | 同 | 10/56 |  |
| user_id=2002 冷門(10 筆) | 連接品項 | items:IdxOnly(items_order_id), orders:Bitmap(orders_user_id) | NL | orders>items | 同 | 同 | 10/56 |  |
| user_id=2002 冷門(10 筆) | 連接使用者 | orders:Bitmap(orders_user_id), users:Idx(users_pkey) | NL | users>orders | 同 | 同 | 10/56 |  |
| status='done' 熱門(占 90%) | 等值 | orders:Seq | - | orders | 同 | **不同**:orders:Bitmap(orders_status) | - | orders | 400000/1800133 | 20210/18692(1.1 倍) |
| status='done' 熱門(占 90%) | 等值+排序取 20 | orders:Idx(orders_created_at) | - | orders | 同 | 同 | 400000/1800133 |  |
| status='done' 熱門(占 90%) | 連接品項 | items:Seq, orders:Seq | HJ | items>orders | 同 | **不同**:items:Seq, orders:Bitmap(orders_status) | HJ | items>orders | 166667/750055 | None/44170(強制不出那個計畫,沒量) |
| status='done' 熱門(占 90%) | 連接使用者 | orders:Seq, users:Seq | HJ | orders>users | 同 | **不同**:orders:Bitmap(orders_status), users:Seq | HJ | orders>users | 166667/750055 | None/20663(強制不出那個計畫,沒量) |
| status='paid' 中間(占 3%) | 等值 | orders:Bitmap(orders_status) | - | orders | 同 | 同 | 400000/60733 |  |
| status='paid' 中間(占 3%) | 等值+排序取 20 | orders:Idx(orders_created_at) | - | orders | 同 | 同 | 400000/60733 |  |
| status='paid' 中間(占 3%) | 連接品項 | items:Seq, orders:Bitmap(orders_status) | HJ | items>orders | 同 | 同 | 166667/25305 |  |
| status='paid' 中間(占 3%) | 連接使用者 | orders:Bitmap(orders_status), users:Seq | HJ | orders>users | 同 | 同 | 166667/25305 |  |
| status='new' 冷門(占 1%) | 等值 | orders:Idx(orders_status) | - | orders | 同 | **不同**:orders:Bitmap(orders_status) | - | orders | 400000/20067 | 18712/18712(1.0 倍) |
| status='new' 冷門(占 1%) | 等值+排序取 20 | orders:Idx(orders_created_at) | - | orders | 同 | 同 | 400000/20067 |  |
| status='new' 冷門(占 1%) | 連接品項 | items:IdxOnly(items_order_id), orders:Bitmap(orders_status) | NL | orders>items | 同 | **不同**:items:Seq, orders:Bitmap(orders_status) | HJ | items>orders | 166667/8361 | 44190/98881(0.4 倍) |
| status='new' 冷門(占 1%) | 連接使用者 | orders:Bitmap(orders_status), users:Seq | HJ | orders>users | **不同**:orders:Idx(orders_status), users:Idx(users_pkey) | MJ | users>orders | 同 | 166667/20067 |  |

搬真統計:一致 23/24;均勻統計:一致 16/24
均勻統計依參數冷熱: {'熱門': '2/8', '中間': '8/8', '冷門': '6/8'}
