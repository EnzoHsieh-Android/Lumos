你要判讀下面 30 道 PostgreSQL 18 查詢在這個資料庫上跑起來的成本。每道回答兩件事:
- level:這道查詢實際執行時總共會讀多少個資料頁(8KB 一頁,含索引頁與資料表頁,快取命中也算)。S = 少於 100 頁;M = 100 到 9999 頁;L = 一萬頁以上。
- seq:資料庫實際選的計畫裡,有沒有對 orders 或 items 這兩張表做循序掃描(整張表從頭讀到尾)。yes 或 no。

只根據這份材料作答,不要執行任何指令、不要讀任何檔案、不要上網。資訊不夠也要給出你最好的判斷。
最後只輸出一個 JSON 物件,鍵是題號,值是 {"level": "S|M|L", "seq": "yes|no"},例如 {"Q01": {"level": "S", "seq": "no"}, ...},30 題都要有,JSON 之外不要寫別的字。

## 查詢

Q01: select * from orders where id = 7
Q02: select * from orders where user_id = 7
Q03: select * from orders where created_at >= '2026-03-01' and created_at < '2026-03-02'
Q04: select * from orders where created_at >= '2026-01-01' and created_at < '2026-07-01'
Q05: select * from orders where status = 'new' order by created_at desc limit 20
Q06: select o.* from users u join orders o on o.user_id = u.id where u.city = 'city7'
Q07: select i.* from users u join orders o on o.user_id = u.id join items i on i.order_id = o.id where u.email = 'user7@example.test'
Q08: select status, count(*) from orders group by status
Q09: select * from orders where user_id in (1,2,3,4,5,6,7,8,9,10)
Q10: select * from users where email like 'user12%'
Q11: select * from users where email like '%12@example%'
Q12: select * from users u where exists (select 1 from orders o where o.user_id = u.id and o.total > 9990)
Q13: select count(*) from items where order_id = 7
Q14: select u.city, sum(o.total) from users u join orders o on o.user_id = u.id where o.created_at >= '2026-06-01' and o.created_at < '2026-06-08' group by u.city order by 2 desc limit 10
Q15: select * from orders where total = 5000
Q16: select * from orders where user_id = 1
Q17: select * from orders where user_id = 1 order by created_at desc limit 20
Q18: select count(*) from orders o join items i on i.order_id = o.id where o.user_id = 1
Q19: select count(*) from orders o join items i on i.order_id = o.id where o.user_id = 2002
Q20: select * from orders where status = 'done'
Q21: select count(*) from orders where status = 'cancelled'
Q22: select u.city, count(*) from orders o join users u on u.id = o.user_id where o.user_id = 1 group by 1
Q23: select u.city, count(*) from orders o join users u on u.id = o.user_id where o.status = 'paid' group by 1
Q24: select * from users where lower(email) = 'user7@example.test'
Q25: select * from orders where user_id = 7::numeric
Q26: select * from orders order by id offset 500000 limit 20
Q27: select * from orders where id > 500000 order by id limit 20
Q28: select * from orders order by total desc limit 10
Q29: select * from items where order_id in (select id from orders where user_id = 2002)
Q30: select max(created_at) from orders
