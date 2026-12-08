# 實驗 10 原始輸出

版本: 8.4.13
真相庫建了直方圖的欄位: ['items.order_id', 'orders.created_at', 'orders.status', 'orders.total', 'orders.user_id', 'users.city', 'users.email']
lab_empty 抄完統計後 information_schema 看到的列數: items=1995011,orders=998670,users=99913 ;統計表: items=1995011,orders=998670,users=99913
lab_small 抄完統計後 information_schema 看到的列數: items=20053,orders=9737,users=1000 ;統計表: items=1995011,orders=998670,users=99913

## 一致率(計畫簽名=每張表的存取方式+用哪個索引+連接順序;跟不帶直方圖的真相比)

| 環境 | 一致題數 |
|---|---|
| T+直方圖 | 21/22 |
| E0 原樣 | 15/22 |
| E1 抄統計 | 19/22 |
| E1 抄統計+關掉探測 | 20/22 |
| E2 抄統計+抄直方圖 | 18/22 |
| S0 原樣 | 20/22 |
| S1 抄統計 | 20/22 |
| S1 抄統計+關掉探測 | 21/22 |
| S2 抄統計+抄直方圖 | 19/22 |

跟「帶直方圖的真相」比:
- E0 原樣:15/22
- E1 抄統計:18/22
- E1 抄統計+關掉探測:19/22
- E2 抄統計+抄直方圖:19/22
- S0 原樣:19/22
- S1 抄統計:19/22
- S1 抄統計+關掉探測:20/22
- S2 抄統計+抄直方圖:20/22

## 逐題:計畫與 orders 表的估計(估計列數×過濾後留下的百分比)

| 查詢 | T | T+直方圖 | E0 原樣 | E1 抄統計 | E2 抄統計+抄直方圖 | S1 抄統計 | S2 抄統計+抄直方圖 |
|---|---|---|---|---|---|---|---|
| q01 主鍵等值 | orders:const(PRIMARY) [1×100.00%] | orders:const(PRIMARY) [1×100.00%] | **不同** NULL:NULL [NULL×NULL%] | **不同** NULL:NULL [NULL×NULL%] | **不同** NULL:NULL [NULL×NULL%] | orders:const(PRIMARY) [1×100.00%] | orders:const(PRIMARY) [1×100.00%] |
| q02 索引等值 冷門(10 筆) | orders:ref(orders_user_id) [10×100.00%] | orders:ref(orders_user_id) [10×100.00%] | orders:ref(orders_user_id) [1×100.00%] | orders:ref(orders_user_id) [1×100.00%] | orders:ref(orders_user_id) [1×100.00%] | orders:ref(orders_user_id) [1×100.00%] | orders:ref(orders_user_id) [1×100.00%] |
| q02b 索引等值 中間(300 筆) | orders:ref(orders_user_id) [300×100.00%] | orders:ref(orders_user_id) [300×100.00%] | orders:ref(orders_user_id) [1×100.00%] | orders:ref(orders_user_id) [1×100.00%] | orders:ref(orders_user_id) [1×100.00%] | orders:ref(orders_user_id) [1×100.00%] | orders:ref(orders_user_id) [1×100.00%] |
| q02c 索引等值 熱門(20 萬筆) | orders:ref(orders_user_id) [412070×100.00%] | orders:ref(orders_user_id) [412070×100.00%] | orders:ref(orders_user_id) [1×100.00%] | orders:ref(orders_user_id) [1×100.00%] | orders:ref(orders_user_id) [1×100.00%] | orders:ref(orders_user_id) [2000×100.00%] | orders:ref(orders_user_id) [2000×100.00%] |
| q03 索引窄範圍 | orders:range(orders_created_at) [2795×100.00%] | orders:range(orders_created_at) [2795×100.00%] | orders:range(orders_created_at) [1×100.00%] | orders:range(orders_created_at) [1×100.00%] | orders:range(orders_created_at) [1×100.00%] | orders:range(orders_created_at) [85×100.00%] | orders:range(orders_created_at) [85×100.00%] |
| q04 索引寬範圍 | orders:ALL [998670×50.00%] | orders:ALL [998670×50.00%] | **不同** orders:range(orders_created_at) [1×100.00%] | **不同** orders:range(orders_created_at) [1×100.00%] | **不同** orders:range(orders_created_at) [1×100.00%] | **不同** orders:range(orders_created_at) [10000×100.00%] | **不同** orders:range(orders_created_at) [10000×100.00%] |
| q05 狀態冷門+排序取 20 | orders:index(orders_created_at) [1997×1.00%] | orders:index(orders_created_at) [1997×1.00%] | **不同** orders:ref(orders_status) [1×100.00%] | **不同** orders:ref(orders_status) [1×100.00%] | **不同** orders:ref(orders_status) [1×100.00%] | **不同** orders:ref(orders_status) [100×100.00%] | **不同** orders:ref(orders_status) [100×100.00%] |
| q05b 狀態熱門(90%) | orders:ref(orders_status) [499335×100.00%] | orders:ref(orders_status) [499335×100.00%] | orders:ref(orders_status) [1×100.00%] | orders:ref(orders_status) [1×100.00%] | orders:ref(orders_status) [1×100.00%] | orders:ref(orders_status) [9000×100.00%] | orders:ref(orders_status) [9000×100.00%] |
| q06 兩表連接 | u:ref(users_city) > o:ref(orders_user_id) [18×100.00%] | u:ref(users_city) > o:ref(orders_user_id) [18×100.00%] | u:ref(users_city) > o:ref(orders_user_id) [1×100.00%] | u:ref(users_city) > o:ref(orders_user_id) [18×100.00%] | u:ref(users_city) > o:ref(orders_user_id) [18×100.00%] | u:ref(users_city) > o:ref(orders_user_id) [18×100.00%] | u:ref(users_city) > o:ref(orders_user_id) [18×100.00%] |
| q07 三表連接 | u:ref(users_email) > o:ref(orders_user_id) > i:ref(items_order_id) [18×100.00%] | u:ref(users_email) > o:ref(orders_user_id) > i:ref(items_order_id) [18×100.00%] | u:ref(users_email) > o:ref(orders_user_id) > i:ref(items_order_id) [1×100.00%] | u:ref(users_email) > o:ref(orders_user_id) > i:ref(items_order_id) [18×100.00%] | u:ref(users_email) > o:ref(orders_user_id) > i:ref(items_order_id) [18×100.00%] | u:ref(users_email) > o:ref(orders_user_id) > i:ref(items_order_id) [18×100.00%] | u:ref(users_email) > o:ref(orders_user_id) > i:ref(items_order_id) [18×100.00%] |
| q08 聚合 | orders:index(orders_status) [998670×100.00%] | orders:index(orders_status) [998670×100.00%] | orders:index(orders_status) [1×100.00%] | orders:index(orders_status) [998670×100.00%] | orders:index(orders_status) [998670×100.00%] | orders:index(orders_status) [998670×100.00%] | orders:index(orders_status) [998670×100.00%] |
| q09 IN 10 個 | orders:range(orders_user_id) [55×100.00%] | orders:range(orders_user_id) [55×100.00%] | **不同** orders:ALL [1×100.00%] | orders:range(orders_user_id) [10×100.00%] | orders:range(orders_user_id) [10×100.00%] | orders:range(orders_user_id) [10×100.00%] | orders:range(orders_user_id) [10×100.00%] |
| q09b IN 250 個(超過探測上限) | orders:range(orders_user_id) [4500×100.00%] | orders:range(orders_user_id) [4500×100.00%] | **不同** orders:ALL [1×100.00%] | orders:range(orders_user_id) [4500×100.00%] | orders:range(orders_user_id) [4500×100.00%] | orders:range(orders_user_id) [4500×100.00%] | orders:range(orders_user_id) [4500×100.00%] |
| q10 LIKE 前綴 | users:range(users_email) [1111×100.00%] | users:range(users_email) [1111×100.00%] | users:range(users_email) [1×100.00%] | users:range(users_email) [1×100.00%] | users:range(users_email) [1×100.00%] | users:range(users_email) [11×100.00%] | users:range(users_email) [11×100.00%] |
| q11 LIKE 前置萬用 | users:ALL [99913×11.11%] | users:ALL [99913×11.11%] | users:ALL [1×100.00%] | users:ALL [99913×11.11%] | users:ALL [99913×11.11%] | users:ALL [99913×11.11%] | users:ALL [99913×11.11%] |
| q12 EXISTS | u:ALL > <subquery2>:eq_ref(<auto_distinct_key>) > o:ALL [998670×33.33%] | **不同** <subquery2>:ALL > u:eq_ref(PRIMARY) > o:ALL [998670×0.10%] | **不同** u:ALL > o:ref(orders_user_id) [1×100.00%] | u:ALL > <subquery2>:eq_ref(<auto_distinct_key>) > o:ALL [998670×33.33%] | **不同** <subquery2>:ALL > u:eq_ref(PRIMARY) > o:ALL [998670×0.10%] | u:ALL > <subquery2>:eq_ref(<auto_distinct_key>) > o:ALL [998670×33.33%] | **不同** <subquery2>:ALL > u:eq_ref(PRIMARY) > o:ALL [998670×0.10%] |
| q13 逐單查品項 | items:ref(items_order_id) [2×100.00%] | items:ref(items_order_id) [2×100.00%] | items:ref(items_order_id) [1×100.00%] | items:ref(items_order_id) [1×100.00%] | items:ref(items_order_id) [1×100.00%] | items:ref(items_order_id) [2×100.00%] | items:ref(items_order_id) [2×100.00%] |
| q14 連接加聚合 | o:range(orders_created_at) > u:eq_ref(PRIMARY) [39930×100.00%] | o:range(orders_created_at) > u:eq_ref(PRIMARY) [39930×100.00%] | **不同** u:index(users_city) > o:ref(orders_user_id) [1×100.00%] | o:range(orders_created_at) > u:eq_ref(PRIMARY) [1×100.00%] | o:range(orders_created_at) > u:eq_ref(PRIMARY) [1×100.00%] | o:range(orders_created_at) > u:eq_ref(PRIMARY) [1×100.00%] | o:range(orders_created_at) > u:eq_ref(PRIMARY) [1×100.00%] |
| q15 沒索引等值 | orders:ALL [998670×10.00%] | orders:ALL [998670×0.10%] | orders:ALL [1×100.00%] | orders:ALL [998670×10.00%] | orders:ALL [998670×0.10%] | orders:ALL [998670×10.00%] | orders:ALL [998670×0.10%] |
| q16 沒索引範圍(千分之一) | orders:ALL [998670×33.33%] | orders:ALL [998670×0.10%] | orders:ALL [1×100.00%] | orders:ALL [998670×33.33%] | orders:ALL [998670×0.10%] | orders:ALL [998670×33.33%] | orders:ALL [998670×0.10%] |
| q17 熱門使用者連接品項 | o:ref(orders_user_id) > i:ref(items_order_id) [412070×100.00%] | o:ref(orders_user_id) > i:ref(items_order_id) [412070×100.00%] | o:ref(orders_user_id) > i:ref(items_order_id) [1×100.00%] | o:ref(orders_user_id) > i:ref(items_order_id) [1×100.00%] | o:ref(orders_user_id) > i:ref(items_order_id) [1×100.00%] | o:ref(orders_user_id) > i:ref(items_order_id) [2000×100.00%] | o:ref(orders_user_id) > i:ref(items_order_id) [2000×100.00%] |
| q18 沒索引條件後連接使用者 | o:ALL > u:eq_ref(PRIMARY) [998670×10.00%] | o:ALL > u:eq_ref(PRIMARY) [998670×0.10%] | o:ALL > u:eq_ref(PRIMARY) [1×100.00%] | o:ALL > u:eq_ref(PRIMARY) [998670×10.00%] | o:ALL > u:eq_ref(PRIMARY) [998670×0.10%] | o:ALL > u:eq_ref(PRIMARY) [998670×10.00%] | o:ALL > u:eq_ref(PRIMARY) [998670×0.10%] |

## 關掉索引探測(把等值探測上限設成 1)之後,E1、S1 的等值類題目

| 查詢 | T | E1 預設 | E1 關探測 | S1 預設 | S1 關探測 |
|---|---|---|---|---|---|
| q01 主鍵等值 | orders:const(PRIMARY) [1×100.00%] | NULL:NULL [-] | NULL:NULL [-] | orders:const(PRIMARY) [1×100.00%] | orders:const(PRIMARY) [1×100.00%] |
| q02 索引等值 冷門(10 筆) | orders:ref(orders_user_id) [10×100.00%] | orders:ref(orders_user_id) [1×100.00%] | orders:ref(orders_user_id) [18×100.00%] | orders:ref(orders_user_id) [1×100.00%] | orders:ref(orders_user_id) [18×100.00%] |
| q02b 索引等值 中間(300 筆) | orders:ref(orders_user_id) [300×100.00%] | orders:ref(orders_user_id) [1×100.00%] | orders:ref(orders_user_id) [18×100.00%] | orders:ref(orders_user_id) [1×100.00%] | orders:ref(orders_user_id) [18×100.00%] |
| q02c 索引等值 熱門(20 萬筆) | orders:ref(orders_user_id) [412070×100.00%] | orders:ref(orders_user_id) [1×100.00%] | orders:ref(orders_user_id) [18×100.00%] | orders:ref(orders_user_id) [2000×100.00%] | orders:ref(orders_user_id) [18×100.00%] |
| q09 IN 10 個 | orders:range(orders_user_id) [55×100.00%] | orders:range(orders_user_id) [10×100.00%] | orders:range(orders_user_id) [180×100.00%] | orders:range(orders_user_id) [10×100.00%] | orders:range(orders_user_id) [180×100.00%] |
| q09b IN 250 個(超過探測上限) | orders:range(orders_user_id) [4500×100.00%] | orders:range(orders_user_id) [4500×100.00%] | orders:range(orders_user_id) [4500×100.00%] | orders:range(orders_user_id) [4500×100.00%] | orders:range(orders_user_id) [4500×100.00%] |
| q15 沒索引等值 | orders:ALL [998670×10.00%] | orders:ALL [998670×10.00%] | orders:ALL [998670×10.00%] | orders:ALL [998670×10.00%] | orders:ALL [998670×10.00%] |

## 探針一:狀態欄(有索引、E2 也抄了直方圖),用索引與不准用索引時的估計

| 環境 | status='done' 可用索引 | status='done' 不准用索引 | status='new' 可用索引 | status='new' 不准用索引 | user_id=1 可用索引 | user_id=1 不准用索引 |
|---|---|---|---|---|---|---|
| T+直方圖 | ref(orders_status) 499335×100.00% | ALL(NULL) 998670×25.00% | ref(orders_status) 10000×100.00% | ALL(NULL) 998670×25.00% | ref(orders_user_id) 412070×100.00% | ALL(NULL) 998670×0.00% |
| E2 | ref(orders_status) 1×100.00% | ALL(NULL) 998670×25.00% | ref(orders_status) 1×100.00% | ALL(NULL) 998670×25.00% | ref(orders_user_id) 1×100.00% | ALL(NULL) 998670×0.00% |
| S2 | ref(orders_status) 9000×100.00% | ALL(NULL) 998670×25.00% | ref(orders_status) 100×100.00% | ALL(NULL) 998670×25.00% | ref(orders_user_id) 2000×100.00% | ALL(NULL) 998670×0.00% |

真相實際列數: sum(status='done') | sum(status='new') | sum(user_id=1) | sum(total=5000) | sum(total>9990) → 900000 | 10000 | 200000 | 100 | 900

## 探針二:在空表上手寫直方圖(total 欄:5000 占一半、其餘兩個值各四分之一)

指令回應: Table Op Msg_type Msg_text / lab_empty.orders histogram Error Unable to build histogram statistics for column 'total' in table 'lab_empty'.'orders' / lab_empty.orders histogram Error Missing attribute at '$."auto-update"'.
- total = 5000:ALL 估計 998670 列、留下 0.10%
- total = 1:ALL 估計 998670 列、留下 0.10%
- total = 7:ALL 估計 998670 列、留下 0.10%
- total > 5000:ALL 估計 998670 列、留下 50.76%

## 探針三:假統計什麼時候會被蓋掉

- 關掉自動重算時,插 3 列等 15 秒:統計表列數 998670 → 998670;查詢估計 998673
- 改表選項打開自動重算後列數 998670;再插 2000 列等 20 秒:998670;查詢估計 1000670
- 手動重跑統計後:2003
- 直方圖還在不在: 4 欄
