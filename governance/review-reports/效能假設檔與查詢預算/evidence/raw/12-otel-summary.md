# 模式:otel  檔:raw/otel/otel.jsonl

## 每端點:量到的 對 打出去的
| 路由樣板 | 打出去 | 量到 | 尖峰每秒(打/量,1 秒窗) | 中位數毫秒(用戶端/伺服器) | p99 毫秒(用戶端/伺服器逐筆/伺服器只留桶) | 每請求查詢數(平均/最小/最大) |
|---|---|---|---|---|---|---|
| `/orders/{id:int}` | 800 | 800 | 120/120 | 1.27/0.53 | 46.97/20.79/23.85 | 1.00/1/1 |
| `/customers/{id:int}/orders-batch` | 150 | 150 | 5/5 | 1.80/0.76 | 79.33/47.81/46.88 | 1.00/1/1 |
| `/customers/{id:int}/orders-nplus1` | 60 | 60 | 2/2 | 2.40/1.23 | 94.02/45.08/42.50 | 11.00/11/11 |
| `/customers/lookup/{email}` | 30 | 30 | 1/1 | 1.94/0.57 | 75.98/27.14/42.50 | 1.00/1/1 |
| `/customers/by-email` | 30 | 30 | 1/1 | 1.60/0.53 | 72.81/27.09/42.50 | 1.00/1/1 |
| `/orders/expensive` | 15 | 15 | 1/1 | 4.33/1.28 | 73.94/26.94/46.25 | 1.00/1/1 |

不在流量計畫裡、但量到的路由: {'/healthz': 1, '/seed': 1}
打出去的回應碼: {200: 1085}

## 每道查詢(只算流量端點發的;文字取前 110 字)
| 次數 | 平均毫秒 | p99 毫秒 | 總秒 | 來自哪些路由 | 查詢文字 |
|---|---|---|---|---|---|
| 800 | 0.129 | 1.632 | 0.103 | {'/orders/{id:int}': 800} | `SELECT "o"."Id", "o"."CreatedAt", "o"."CustomerId", "o"."Status", "o"."Total" FROM "Orders" AS "o" WHERE "o"."` |
| 600 | 0.083 | 0.306 | 0.050 | {'/customers/{id:int}/orders-nplus1': 600} | `SELECT COUNT(*) FROM "Items" AS "i" WHERE "i"."OrderId" = @__o_Id_0` |
| 150 | 0.790 | 26.366 | 0.118 | {'/customers/{id:int}/orders-batch': 150} | `SELECT "o"."Id", "o"."CreatedAt", "o"."CustomerId", "o"."Status", "o"."Total", "i"."Id", "i"."OrderId", "i"."Q` |
| 60 | 0.305 | 6.578 | 0.018 | {'/customers/lookup/{email}': 30, '/customers/by-email': 30} | `SELECT EXISTS ( SELECT 1 FROM "Customers" AS "c" WHERE "c"."Email" = @__email_0)` |
| 60 | 0.199 | 3.204 | 0.012 | {'/customers/{id:int}/orders-nplus1': 60} | `SELECT "o"."Id", "o"."CreatedAt", "o"."CustomerId", "o"."Status", "o"."Total" FROM "Orders" AS "o" WHERE "o"."` |
| 15 | 1.728 | 6.641 | 0.026 | {'/orders/expensive': 15} | `SELECT COUNT(*) FROM "Orders" AS "o" WHERE "o"."Total" >= @__min_0` |

## 實際出現的欄位名
- http span:['http.request.method', 'http.response.status_code', 'http.route', 'network.protocol.version', 'server.address', 'server.port', 'url.path', 'url.query', 'url.scheme', 'user_agent.original']
- db span:['db.name', 'db.statement', 'db.system', 'server.address']

## 個資檢查(流量裡的信箱都是 userN@example.test)
{'http span 的 url.path 含信箱': 30}
