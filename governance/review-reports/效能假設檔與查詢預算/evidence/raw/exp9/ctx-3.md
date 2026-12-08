你要判讀下面 30 道 PostgreSQL 18 查詢在這個資料庫上跑起來的成本。每道回答兩件事:
- level:這道查詢實際執行時總共會讀多少個資料頁(8KB 一頁,含索引頁與資料表頁,快取命中也算)。S = 少於 100 頁;M = 100 到 9999 頁;L = 一萬頁以上。
- seq:資料庫實際選的計畫裡,有沒有對 orders 或 items 這兩張表做循序掃描(整張表從頭讀到尾)。yes 或 no。

只根據這份材料作答,不要執行任何指令、不要讀任何檔案、不要上網。資訊不夠也要給出你最好的判斷。
最後只輸出一個 JSON 物件,鍵是題號,值是 {"level": "S|M|L", "seq": "yes|no"},例如 {"Q01": {"level": "S", "seq": "no"}, ...},30 題都要有,JSON 之外不要寫別的字。

## 資料表與索引

create table users (id int primary key, email text not null, city text not null, zip text not null, created_at timestamp not null);
create table orders (id int primary key, user_id int not null, status text not null, total int not null, created_at timestamp not null, note text);
create table items (id int primary key, order_id int not null, sku text not null, qty int not null);
create index orders_user_id on orders(user_id);
create index orders_created_at on orders(created_at);
create index orders_status on orders(status);
create index items_order_id on items(order_id);
create index users_email on users(email text_pattern_ops);
create index users_city on users(city);

## 量級與分布(假設檔)

| 表 | 列數 | 佔用頁數(8KB) |
|---|---|---|
| users | 200,000 | 1,955 |
| orders | 2,000,000 | 18,692 |
| items | 4,000,000 | 25,478 |

- users:id 1 到 200000 連續;email 每人唯一,格式 user<id>@example.test;city 共 100 種、平均分布(每種 2000 人)。
- orders:id 1 到 2000000 連續。user_id 很偏:使用者 1 一個人占 20%(40 萬筆);使用者 2 到 2000 合計占 30%(每人約 300 筆);其餘 50% 分散在約 99000 個使用者(每人約 10 筆)。status 共 5 種:done 90%、shipped 5%、paid 3%、new 1%、cancelled 1%。total 是 0 到 9999 平均分布(每個值約 200 筆)。created_at 在 2026 年全年平均分布,跟 id 的順序沒有關係(同一天的訂單散在整張表各處)。
- items:id 1 到 4000000 連續;每張訂單剛好 2 筆,order_id 跟 id 的順序一致(同一張訂單的品項相鄰)。
- 這三張表灌完之後跑過 ANALYZE,沒有跑過 VACUUM(可見性地圖是空的)。資料庫設定都是預設值。

## 查詢(每道附資料庫的 EXPLAIN 輸出:只有估計,沒有實際執行)

Q01: select * from orders where id = 7
```
Index Scan using orders_pkey on orders  (cost=0.30..8.32 rows=1 width=37)
  Index Cond: (id = 7)
```

Q02: select * from orders where user_id = 7
```
Bitmap Heap Scan on orders  (cost=4.74..220.24 rows=56 width=37)
  Recheck Cond: (user_id = 7)
  ->  Bitmap Index Scan on orders_user_id  (cost=0.00..4.72 rows=56 width=0)
        Index Cond: (user_id = 7)
```

Q03: select * from orders where created_at >= '2026-03-01' and created_at < '2026-03-02'
```
Bitmap Heap Scan on orders  (cost=57.34..11591.46 rows=5174 width=37)
  Recheck Cond: ((created_at >= '2026-03-01 00:00:00'::timestamp without time zone) AND (created_at < '2026-03-02 00:00:00'::timestamp without time zone))
  ->  Bitmap Index Scan on orders_created_at  (cost=0.00..56.04 rows=5174 width=0)
        Index Cond: ((created_at >= '2026-03-01 00:00:00'::timestamp without time zone) AND (created_at < '2026-03-02 00:00:00'::timestamp without time zone))
```

Q04: select * from orders where created_at >= '2026-01-01' and created_at < '2026-07-01'
```
Bitmap Heap Scan on orders  (cost=10264.85..43796.68 rows=989322 width=37)
  Recheck Cond: ((created_at >= '2026-01-01 00:00:00'::timestamp without time zone) AND (created_at < '2026-07-01 00:00:00'::timestamp without time zone))
  ->  Bitmap Index Scan on orders_created_at  (cost=0.00..10017.52 rows=989322 width=0)
        Index Cond: ((created_at >= '2026-01-01 00:00:00'::timestamp without time zone) AND (created_at < '2026-07-01 00:00:00'::timestamp without time zone))
```

Q05: select * from orders where status = 'new' order by created_at desc limit 20
```
Limit  (cost=0.30..109.93 rows=20 width=37)
  ->  Index Scan Backward using orders_created_at on orders  (cost=0.30..109998.69 rows=20067 width=37)
        Filter: (status = 'new'::text)
```

Q06: select o.* from users u join orders o on o.user_id = u.id where u.city = 'city7'
```
Gather  (cost=3067.75..34227.63 rows=19470 width=37)
  Workers Planned: 2
  ->  Parallel Hash Join  (cost=2067.75..31280.63 rows=8112 width=37)
        Hash Cond: (o.user_id = u.id)
        ->  Parallel Seq Scan on orders o  (cost=0.00..27025.33 rows=833333 width=37)
        ->  Parallel Hash  (cost=2053.44..2053.44 rows=1145 width=4)
              ->  Parallel Bitmap Heap Scan on users u  (cost=19.38..2053.44 rows=1145 width=4)
                    Recheck Cond: (city = 'city7'::text)
                    ->  Bitmap Index Scan on users_city  (cost=0.00..18.90 rows=1947 width=0)
                          Index Cond: (city = 'city7'::text)
```

Q07: select i.* from users u join orders o on o.user_id = u.id join items i on i.order_id = o.id where u.email = 'user7@example.test'
```
Nested Loop  (cost=6.21..294.25 rows=20 width=19)
  ->  Nested Loop  (cost=5.91..290.14 rows=10 width=4)
        ->  Index Scan using users_email on users u  (cost=1.04..9.06 rows=1 width=4)
              Index Cond: (email = 'user7@example.test'::text)
        ->  Bitmap Heap Scan on orders o  (cost=4.86..280.35 rows=72 width=8)
              Recheck Cond: (u.id = user_id)
              ->  Bitmap Index Scan on orders_user_id  (cost=0.00..4.84 rows=72 width=0)
                    Index Cond: (user_id = u.id)
  ->  Index Scan using items_order_id on items i  (cost=0.30..0.39 rows=2 width=19)
        Index Cond: (order_id = o.id)
```

Q08: select status, count(*) from orders group by status
```
Finalize GroupAggregate  (cost=32192.13..32193.64 rows=5 width=13)
  Group Key: status
  ->  Gather Merge  (cost=32192.13..32193.53 rows=12 width=13)
        Workers Planned: 2
        ->  Sort  (cost=31192.11..31192.12 rows=5 width=13)
              Sort Key: status
              ->  Partial HashAggregate  (cost=31192.00..31192.05 rows=5 width=13)
                    Group Key: status
                    ->  Parallel Seq Scan on orders  (cost=0.00..27025.33 rows=833333 width=5)
```

Q09: select * from orders where user_id in (1,2,3,4,5,6,7,8,9,10)
```
Bitmap Heap Scan on orders  (cost=3085.93..27605.46 rows=388502 width=37)
  Recheck Cond: (user_id = ANY ('{1,2,3,4,5,6,7,8,9,10}'::integer[]))
  ->  Bitmap Index Scan on orders_user_id  (cost=0.00..2988.78 rows=388502 width=0)
        Index Cond: (user_id = ANY ('{1,2,3,4,5,6,7,8,9,10}'::integer[]))
```

Q10: select * from users where email like 'user12%'
```
Bitmap Heap Scan on users  (cost=878.58..2957.34 rows=10101 width=46)
  Filter: (email ~~ 'user12%'::text)
  ->  Bitmap Index Scan on users_email  (cost=0.00..876.05 rows=9901 width=0)
        Index Cond: ((email ~>=~ 'user12'::text) AND (email ~<~ 'user13'::text))
```

Q11: select * from users where email like '%12@example%'
```
Seq Scan on users  (cost=0.00..4455.00 rows=20 width=46)
  Filter: (email ~~ '%12@example%'::text)
```

Q12: select * from users u where exists (select 1 from orders o where o.user_id = u.id and o.total > 9990)
```
Gather  (cost=30117.65..34652.70 rows=1725 width=46)
  Workers Planned: 1
  ->  Parallel Hash Semi Join  (cost=29117.65..33480.20 rows=1015 width=46)
        Hash Cond: (u.id = o.user_id)
        ->  Parallel Seq Scan on users u  (cost=0.00..3131.47 rows=117647 width=46)
        ->  Parallel Hash  (cost=29108.67..29108.67 rows=719 width=4)
              ->  Parallel Seq Scan on orders o  (cost=0.00..29108.67 rows=719 width=4)
                    Filter: (total > 9990)
```

Q13: select count(*) from items where order_id = 7
```
Aggregate  (cost=8.35..8.36 rows=1 width=8)
  ->  Index Only Scan using items_order_id on items  (cost=0.30..8.34 rows=2 width=0)
        Index Cond: (order_id = 7)
```

Q14: select u.city, sum(o.total) from users u join orders o on o.user_id = u.id where o.created_at >= '2026-06-01' and o.created_at < '2026-06-08' group by u.city order by 2 desc limit 10
```
Limit  (cost=25115.89..25115.91 rows=10 width=14)
  ->  Sort  (cost=25115.89..25116.14 rows=100 width=14)
        Sort Key: (sum(o.total)) DESC
        ->  Finalize GroupAggregate  (cost=25083.57..25113.73 rows=100 width=14)
              Group Key: u.city
              ->  Gather Merge  (cost=25083.57..25111.53 rows=240 width=14)
                    Workers Planned: 2
                    ->  Sort  (cost=24083.55..24083.80 rows=100 width=14)
                          Sort Key: u.city
                          ->  Partial HashAggregate  (cost=24079.23..24080.23 rows=100 width=14)
                                Group Key: u.city
                                ->  Parallel Hash Join  (cost=5015.04..23996.98 rows=16450 width=10)
                                      Hash Cond: (o.user_id = u.id)
                                      ->  Parallel Bitmap Heap Scan on orders o  (cost=412.98..19351.74 rows=16450 width=8)
                                            Recheck Cond: ((created_at >= '2026-06-01 00:00:00'::timestamp without time zone) AND (created_at < '2026-06-08 00:00:00'::timestamp without time zone))
                                            ->  Bitmap Index Scan on orders_created_at  (cost=0.00..403.11 rows=39481 width=0)
                                                  Index Cond: ((created_at >= '2026-06-01 00:00:00'::timestamp without time zone) AND (created_at < '2026-06-08 00:00:00'::timestamp without time zone))
                                      ->  Parallel Hash  (cost=3131.47..3131.47 rows=117647 width=10)
                                            ->  Parallel Seq Scan on users u  (cost=0.00..3131.47 rows=117647 width=10)
```

Q15: select * from orders where total = 5000
```
Gather  (cost=1000.00..30128.67 rows=200 width=37)
  Workers Planned: 2
  ->  Parallel Seq Scan on orders  (cost=0.00..29108.67 rows=83 width=37)
        Filter: (total = 5000)
```

Q16: select * from orders where user_id = 1
```
Bitmap Heap Scan on orders  (cost=3055.30..26597.30 rows=388000 width=37)
  Recheck Cond: (user_id = 1)
  ->  Bitmap Index Scan on orders_user_id  (cost=0.00..2958.30 rows=388000 width=0)
        Index Cond: (user_id = 1)
```

Q17: select * from orders where user_id = 1 order by created_at desc limit 20
```
Limit  (cost=0.30..5.97 rows=20 width=37)
  ->  Index Scan Backward using orders_created_at on orders  (cost=0.30..109998.69 rows=388000 width=37)
        Filter: (user_id = 1)
```

Q18: select count(*) from orders o join items i on i.order_id = o.id where o.user_id = 1
```
Finalize Aggregate  (cost=74117.20..74117.21 rows=1 width=8)
  ->  Gather  (cost=74116.98..74117.19 rows=2 width=8)
        Workers Planned: 2
        ->  Partial Aggregate  (cost=73116.98..73116.99 rows=1 width=8)
              ->  Parallel Hash Join  (cost=25788.97..72308.65 rows=323333 width=0)
                    Hash Cond: (i.order_id = o.id)
                    ->  Parallel Seq Scan on items i  (cost=0.00..42144.67 rows=1666667 width=4)
                    ->  Parallel Hash  (cost=23768.14..23768.14 rows=161667 width=4)
                          ->  Parallel Bitmap Heap Scan on orders o  (cost=3055.30..23768.14 rows=161667 width=4)
                                Recheck Cond: (user_id = 1)
                                ->  Bitmap Index Scan on orders_user_id  (cost=0.00..2958.30 rows=388000 width=0)
                                      Index Cond: (user_id = 1)
```

Q19: select count(*) from orders o join items i on i.order_id = o.id where o.user_id = 2002
```
Aggregate  (cost=632.68..632.69 rows=1 width=8)
  ->  Nested Loop  (cost=5.04..632.40 rows=112 width=0)
        ->  Bitmap Heap Scan on orders o  (cost=4.74..220.24 rows=56 width=4)
              Recheck Cond: (user_id = 2002)
              ->  Bitmap Index Scan on orders_user_id  (cost=0.00..4.72 rows=56 width=0)
                    Index Cond: (user_id = 2002)
        ->  Index Only Scan using items_order_id on items i  (cost=0.30..7.34 rows=2 width=4)
              Index Cond: (order_id = o.id)
```

Q20: select * from orders where status = 'done'
```
Seq Scan on orders  (cost=0.00..43692.00 rows=1800133 width=37)
  Filter: (status = 'done'::text)
```

Q21: select count(*) from orders where status = 'cancelled'
```
Aggregate  (cost=17417.26..17417.27 rows=1 width=8)
  ->  Index Only Scan using orders_status on orders  (cost=0.30..17369.09 rows=19267 width=0)
        Index Cond: (status = 'cancelled'::text)
```

Q22: select u.city, count(*) from orders o join users u on u.id = o.user_id where o.user_id = 1 group by 1
```
Finalize GroupAggregate  (cost=27605.67..27605.92 rows=1 width=14)
  Group Key: u.city
  ->  Gather Merge  (cost=27605.67..27605.90 rows=2 width=14)
        Workers Planned: 2
        ->  Sort  (cost=26605.64..26605.65 rows=1 width=14)
              Sort Key: u.city
              ->  Partial HashAggregate  (cost=26605.62..26605.63 rows=1 width=14)
                    Group Key: u.city
                    ->  Nested Loop  (cost=3055.60..25797.29 rows=161667 width=6)
                          ->  Parallel Bitmap Heap Scan on orders o  (cost=3055.30..23768.14 rows=161667 width=4)
                                Recheck Cond: (user_id = 1)
                                ->  Bitmap Index Scan on orders_user_id  (cost=0.00..2958.30 rows=388000 width=0)
                                      Index Cond: (user_id = 1)
                          ->  Materialize  (cost=0.29..8.32 rows=1 width=10)
                                ->  Index Scan using users_pkey on users u  (cost=0.29..8.31 rows=1 width=10)
                                      Index Cond: (id = 1)
```

Q23: select u.city, count(*) from orders o join users u on u.id = o.user_id where o.status = 'paid' group by 1
```
Finalize GroupAggregate  (cost=25286.66..25316.81 rows=100 width=14)
  Group Key: u.city
  ->  Gather Merge  (cost=25286.66..25314.61 rows=240 width=14)
        Workers Planned: 2
        ->  Sort  (cost=24286.63..24286.88 rows=100 width=14)
              Sort Key: u.city
              ->  Partial HashAggregate  (cost=24282.31..24283.31 rows=100 width=14)
                    Group Key: u.city
                    ->  Parallel Hash Join  (cost=5081.04..24155.78 rows=25305 width=6)
                          Hash Cond: (o.user_id = u.id)
                          ->  Parallel Bitmap Heap Scan on orders o  (cost=478.98..19487.30 rows=25305 width=4)
                                Recheck Cond: (status = 'paid'::text)
                                ->  Bitmap Index Scan on orders_status  (cost=0.00..463.80 rows=60733 width=0)
                                      Index Cond: (status = 'paid'::text)
                          ->  Parallel Hash  (cost=3131.47..3131.47 rows=117647 width=10)
                                ->  Parallel Seq Scan on users u  (cost=0.00..3131.47 rows=117647 width=10)
```

Q24: select * from users where lower(email) = 'user7@example.test'
```
Gather  (cost=1000.00..4819.71 rows=1000 width=46)
  Workers Planned: 1
  ->  Parallel Seq Scan on users  (cost=0.00..3719.71 rows=588 width=46)
        Filter: (lower(email) = 'user7@example.test'::text)
```

Q25: select * from orders where user_id = 7::numeric
```
Gather  (cost=1000.00..33192.00 rows=10000 width=37)
  Workers Planned: 2
  ->  Parallel Seq Scan on orders  (cost=0.00..31192.00 rows=4167 width=37)
        Filter: ((user_id)::numeric = '7'::numeric)
```

Q26: select * from orders order by id offset 500000 limit 20
```
Limit  (cost=12381.05..12381.55 rows=20 width=37)
  ->  Index Scan using orders_pkey on orders  (cost=0.30..49523.30 rows=2000000 width=37)
```

Q27: select * from orders where id > 500000 order by id limit 20
```
Limit  (cost=0.30..0.85 rows=20 width=37)
  ->  Index Scan using orders_pkey on orders  (cost=0.30..40686.90 rows=1492320 width=37)
        Index Cond: (id > 500000)
```

Q28: select * from orders order by total desc limit 10
```
Limit  (cost=46033.38..46034.55 rows=10 width=37)
  ->  Gather Merge  (cost=46033.38..278966.23 rows=1999999 width=37)
        Workers Planned: 2
        ->  Sort  (cost=45033.36..47116.69 rows=833333 width=37)
              Sort Key: total DESC
              ->  Parallel Seq Scan on orders  (cost=0.00..27025.33 rows=833333 width=37)
```

Q29: select * from items where order_id in (select id from orders where user_id = 2002)
```
Nested Loop  (cost=5.04..632.40 rows=112 width=19)
  ->  Bitmap Heap Scan on orders  (cost=4.74..220.24 rows=56 width=4)
        Recheck Cond: (user_id = 2002)
        ->  Bitmap Index Scan on orders_user_id  (cost=0.00..4.72 rows=56 width=0)
              Index Cond: (user_id = 2002)
  ->  Index Scan using items_order_id on items  (cost=0.30..7.34 rows=2 width=19)
        Index Cond: (order_id = orders.id)
```

Q30: select max(created_at) from orders
```
Result  (cost=0.35..0.36 rows=1 width=8)
  InitPlan 1
    ->  Limit  (cost=0.30..0.35 rows=1 width=8)
          ->  Index Only Scan Backward using orders_created_at on orders  (cost=0.30..104998.69 rows=2000000 width=8)
```
