
### 端點流量輪廓:每個欄位各轉接填得出幾列(填出/總列數)

| 欄位 | 假設檔 | 本機指標檔 | 資料庫累計統計 |
|---|---|---|---|
| `window_start` | 6/6 | 6/6 | 整張空 |
| `window_end` | 6/6 | 6/6 | 整張空 |
| `http_route` | 6/6 | 6/6 | 整張空 |
| `http_method` | 6/6 | 6/6 | 整張空 |
| `request_count` | 6/6 | 6/6 | 整張空 |
| `peak_rps` | 6/6 | 6/6 | 整張空 |
| `peak_granularity_s` | 6/6 | 6/6 | 整張空 |
| `error_count` | **缺** | 6/6 | 整張空 |
| `latency_p50_s` | 6/6 | 6/6 | 整張空 |
| `latency_p95_s` | 6/6 | 6/6 | 整張空 |
| `latency_p99_s` | **缺** | 6/6 | 整張空 |
| `quantile_method` | 6/6 | 6/6 | 整張空 |
| `sampling_adjusted` | 6/6 | 6/6 | 整張空 |
| `source` | 6/6 | 6/6 | 整張空 |

### 查詢統計輪廓:每個欄位各轉接填得出幾列(填出/總列數)

| 欄位 | 假設檔 | 本機指標檔 | 資料庫累計統計 |
|---|---|---|---|
| `window_start` | 整張空 | 7/7 | 26/26 |
| `window_end` | 整張空 | 7/7 | 26/26 |
| `db_system` | 整張空 | 7/7 | 26/26 |
| `db_namespace` | 整張空 | **缺** | 26/26 |
| `query_id` | 整張空 | 7/7 | 26/26 |
| `query_id_kind` | 整張空 | 7/7 | 26/26 |
| `query_text_normalized` | 整張空 | 7/7 | 26/26 |
| `query_summary` | 整張空 | **缺** | **缺** |
| `exec_count` | 整張空 | 7/7 | 26/26 |
| `total_time_s` | 整張空 | 7/7 | 26/26 |
| `mean_time_s` | 整張空 | 7/7 | 26/26 |
| `max_time_s` | 整張空 | 7/7 | 26/26 |
| `latency_p95_s` | 整張空 | 7/7 | **缺** |
| `latency_p99_s` | 整張空 | 7/7 | **缺** |
| `rows_total` | 整張空 | **缺** | 26/26 |
| `calling_route` | 整張空 | 7/7 | **缺** |
| `truncated` | 整張空 | 7/7 | 26/26 |
| `source` | 整張空 | 7/7 | 26/26 |

### 填不出來的原因
- 假設檔|端點表 error_count:假設檔沒有錯誤率欄位
- 假設檔|端點表 latency_p99_s:假設檔的延遲預算只有 p50、p95
- 假設檔|端點表 quantile_method:介面原本的列舉沒有「這是預算不是量測」的值,這裡自創 assumed_budget
- 假設檔|查詢表(整張):假設檔只有每端點的查詢次數上限,沒有逐道查詢;整張表是空的
- 本機指標檔|查詢表 db_namespace:這份量測檔沒記資料庫名(可以補記)
- 本機指標檔|查詢表 query_summary:沒有產生低基數摘要
- 本機指標檔|查詢表 rows_total:應用程式端沒記回傳列數
- 資料庫累計統計|端點表(整張):資料庫不知道 HTTP 端點;整張表是空的
- 資料庫累計統計|查詢表 calling_route:資料庫端不知道是哪個端點發的
- 資料庫累計統計|查詢表 latency_p95_s/p99_s:這個檢視沒有分位數
- 資料庫累計統計|查詢表 query_summary:資料庫端沒有

### 同一個 30 秒時間窗,假設對量測(假設檔的每秒次數是照這次打的流量填的,所以次數應該相等)

| 端點 | 請求數 假設/量測 | 尖峰每秒 假設/量測 | p95 秒 預算/量測 | 每請求查詢數 上限/量測 |
|---|---|---|---|---|
| `/orders/{id:int}` | 600/800 | 120/120 | 0.1/0.0020 | 1/1.0 |
| `/customers/{id:int}/orders-batch` | 150/150 | 5/5 | 0.15/0.0031 | 1/1.0 |
| `/customers/{id:int}/orders-nplus1` | 60/60 | 2/2 | 0.15/0.0115 | 2/11.0 **超過** |
| `/orders/expensive` | 15/15 | 1/1 | 0.5/0.0438 | 1/1.0 |
| `/customers/by-email` | 30/30 | 1/1 | 0.1/0.0120 | 1/1.0 |
| `/customers/lookup/{email}` | 30/30 | 1/1 | 0.1/0.0213 | 1/1.0 |

### 資料庫累計統計的交叉核對

- 檢視裡這個資料庫的查詢共 26 道、呼叫次數合計 2188;同一段時間自動記錄計畫的日誌筆數是 1407。
- 次數最多的五道:
  - 781 次|DISCARD ALL
  - 620 次|SELECT i.id, i.order_id, i.qty, i.sku FROM items AS i WHERE i.order_id = $1
  - 620 次|select * from orders where id = $1
  - 80 次|select $1
  - 16 次|SELECT o.id, o.created_at, o.note, o.status, o.total, o.user_id FROM orders AS o WHERE o.user_id = $1
