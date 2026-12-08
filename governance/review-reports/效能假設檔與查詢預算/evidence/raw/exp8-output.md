| 變慢的寫法 | 查詢次數 原版(小/大)→變慢版(小/大) | 讀的頁數 原版(小/大)→變慢版(小/大) | ①次數不隨資料量增加 | ②次數不超過原版 | ③a 出現新的循序掃描 | ③b 讀的頁數超過原版 1.1 倍 | ③c 計畫簽名不同 | 至少一種抓到 |
|---|---|---|---|---|---|---|---|---|
| 01 一次載入改成逐筆查(N+1) | 1/1 → 11/301 | 53/1505 → 53/1505 | 抓到 | 抓到 | — | — | 抓到 | 抓到 |
| 02 拿掉筆數上限 | 1/1 → 1/1 | 2013/2013 → 18712/18712 | — | — | — | 抓到 | 抓到 | 抓到 |
| 03 條件欄位包函式 | 1/1 → 1/1 | 4/4 → 1955/1955 | — | — | 抓到 | 抓到 | 抓到 | 抓到 |
| 04 前綴比對改成前置萬用 | 1/1 → 1/1 | 175/175 → 1955/1955 | — | — | 抓到 | 抓到 | 抓到 | 抓到 |
| 05 拿掉只取兩欄的投影 | 1/1 → 1/1 | 13/303 → 13/303 | — | — | — | — | — | — |
| 06 批次查改成逐筆查 | 1/1 → 10/300 | 4/6 → 40/1200 | 抓到 | 抓到 | — | 抓到 | — | 抓到 |
| 07 單一查詢改成拆開查 | 1/1 → 2/2 | 53/1505 → 66/1808 | — | 抓到 | — | 抓到 | 抓到 | 抓到 |
| 08 接續式分頁改成跳過前面幾筆 | 1/1 → 1/1 | 4/4 → 9/6042 | — | — | — | 抓到 | — | 抓到 |
| 09 參數型別不合造成隱式轉型 | 1/1 → 1/1 | 13/303 → 18692/18692 | — | — | 抓到 | 抓到 | 抓到 | 抓到 |
| 10 拿掉不追蹤 | 1/1 → 1/1 | 13/303 → 13/303 | — | — | — | — | — | — |
| **合計(10 種)** | | | 2 | 3 | 3 | 7 | 6 | 8 |

各寫法的計畫簽名(大資料那次):
- 01 一次載入改成逐筆查(N+1)
  - 原版:['items:Idx(items_order_id), orders:Bitmap(orders_user_id) | NL | orders>items']
  - 變慢版:['items:Idx(items_order_id) | - | items', 'orders:Bitmap(orders_user_id) | - | orders']
- 02 拿掉筆數上限
  - 原版:['orders:Idx(orders_created_at) | - | orders']
  - 變慢版:['orders:Idx(orders_status) | - | orders']
- 03 條件欄位包函式
  - 原版:['users:Idx(users_email) | - | users']
  - 變慢版:['users:Seq | - | users']
- 04 前綴比對改成前置萬用
  - 原版:['users:Bitmap(users_email) | - | users']
  - 變慢版:['users:Seq | - | users']
- 05 拿掉只取兩欄的投影
  - 原版:['orders:Bitmap(orders_user_id) | - | orders']
  - 變慢版:['orders:Bitmap(orders_user_id) | - | orders']
- 06 批次查改成逐筆查
  - 原版:['orders:Idx(orders_pkey) | - | orders']
  - 變慢版:['orders:Idx(orders_pkey) | - | orders']
- 07 單一查詢改成拆開查
  - 原版:['items:Idx(items_order_id), orders:Bitmap(orders_user_id) | NL | orders>items']
  - 變慢版:['items:Idx(items_order_id), orders:Bitmap(orders_user_id) | NL | orders>items', 'orders:Bitmap(orders_user_id) | - | orders']
- 08 接續式分頁改成跳過前面幾筆
  - 原版:['orders:Idx(orders_pkey) | - | orders']
  - 變慢版:['orders:Idx(orders_pkey) | - | orders']
- 09 參數型別不合造成隱式轉型
  - 原版:['orders:Bitmap(orders_user_id) | - | orders']
  - 變慢版:['orders:Seq | - | orders']
- 10 拿掉不追蹤
  - 原版:['orders:Bitmap(orders_user_id) | - | orders']
  - 變慢版:['orders:Bitmap(orders_user_id) | - | orders']
