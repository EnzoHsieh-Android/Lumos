# 模式:builtin  檔:raw/builtin/builtin.jsonl

## 每端點:量到的 對 打出去的
| 路由樣板 | 打出去 | 量到 | 尖峰每秒(打/量,1 秒窗) | 中位數毫秒(用戶端/伺服器) | p99 毫秒(用戶端/伺服器逐筆/伺服器只留桶) | 每請求查詢數(平均/最小/最大) |
|---|---|---|---|---|---|---|
| `/orders/{id:int}` | 800 | 800 | 120/120 | 1.28/0.52 | 17.09/5.40/7.22 | 1.00/1/1 |
| `/customers/{id:int}/orders-batch` | 150 | 150 | 5/5 | 1.67/0.75 | 19.87/8.24/9.38 | 1.00/1/1 |
| `/customers/{id:int}/orders-nplus1` | 60 | 60 | 2/2 | 2.21/1.20 | 85.65/59.09/60.00 | 11.00/11/11 |
| `/customers/lookup/{email}` | 30 | 30 | 1/1 | 1.79/0.56 | 68.01/43.36/42.50 | 1.00/1/1 |
| `/customers/by-email` | 30 | 30 | 1/1 | 1.41/0.53 | 68.55/44.16/42.50 | 1.00/1/1 |
| `/orders/expensive` | 15 | 15 | 1/1 | 2.68/1.33 | 70.60/43.85/46.25 | 1.00/1/1 |

不在流量計畫裡、但量到的路由: {'/healthz': 1, '/seed': 1}
打出去的回應碼: {200: 1085}

## 每道查詢(只算流量端點發的;文字取前 110 字)
| 次數 | 平均毫秒 | p99 毫秒 | 總秒 | 來自哪些路由 | 查詢文字 |
|---|---|---|---|---|---|
| 800 | 0.074 | 0.479 | 0.059 | {'/orders/{id:int}': 800} | `SELECT "o"."Id", "o"."CreatedAt", "o"."CustomerId", "o"."Status", "o"."Total" FROM "Orders" AS "o" WHERE "o"."` |
| 600 | 0.021 | 0.232 | 0.012 | {'/customers/{id:int}/orders-nplus1': 600} | `SELECT COUNT(*) FROM "Items" AS "i" WHERE "i"."OrderId" = @__o_Id_0` |
| 150 | 0.213 | 1.179 | 0.032 | {'/customers/{id:int}/orders-batch': 150} | `SELECT "o"."Id", "o"."CreatedAt", "o"."CustomerId", "o"."Status", "o"."Total", "i"."Id", "i"."OrderId", "i"."Q` |
| 60 | 0.087 | 0.937 | 0.005 | {'/customers/by-email': 30, '/customers/lookup/{email}': 30} | `SELECT EXISTS ( SELECT 1 FROM "Customers" AS "c" WHERE "c"."Email" = @__email_0)` |
| 60 | 0.089 | 0.991 | 0.005 | {'/customers/{id:int}/orders-nplus1': 60} | `SELECT "o"."Id", "o"."CreatedAt", "o"."CustomerId", "o"."Status", "o"."Total" FROM "Orders" AS "o" WHERE "o"."` |
| 15 | 1.625 | 6.021 | 0.024 | {'/orders/expensive': 15} | `SELECT COUNT(*) FROM "Orders" AS "o" WHERE "o"."Total" >= @__min_0` |

## 實際出現的欄位名
- http 指標:['http.request.method', 'http.response.status_code', 'http.route', 'network.protocol.version', 'url.scheme']
- db 指標:['db.operation.name', 'db.query.text', 'db.system.name']

## 個資檢查(流量裡的信箱都是 userN@example.test)
{'原始路徑含信箱': 30, '原始查詢字串含信箱': 30}
