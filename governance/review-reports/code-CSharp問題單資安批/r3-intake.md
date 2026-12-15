# r3 收貨紀錄(code-CSharp問題單資安批)

一席:正確性-sonnet(全新席,帶修補鏡頭)。引句全錨、行號全對;report-normalize 只搬了兩行縮排。整輪最高 minor,共 2 條。r3 是 standard 上限輪,只掃修補差異與 blocking 級。

## 發現與去向

| id | 嚴重度 | 一句 | 歸因 | 去向 | 重現 |
|---|---|---|---|---|---|
| n1 | minor | EF Core 7 以上 `Database.SqlQuery<int>($"...{id}")` 會自動參數化,現在被問注入(多問) | 上一輪修補刻意造成(r2 把 SqlQuery 移出安全清單) | 放行 | HIT:修後 `_pitfall_sqli_hit` 回 True |
| n2 | minor | 單行 FromSql 插值後接 N 個 `\"`,耗時隨 N 平方成長 | 原有(修前修後同速) | 放行 | HIT:修後 N=2000/4000/8000 為 0.05/0.199/0.813 秒;修前版本(8b81cc2e)0.049/0.199/0.806 秒 |

regression_set:n1(上一輪修補造成的行為改變,方向是多問,屬刻意取捨)。

## 先查世界

- PRIOR-ART:n1 沿用 r2 查過的 EF 官方文件:EF Core 7 起 `Database.SqlQuery<T>(FormattableString)` 自動參數化,EF6 的 `Database.SqlQuery<T>(string, params object[])` 插值直接組進 SQL;一行看不出版本,資安題寧可多問。來源 https://github.com/dotnet/entityframework.docs/blob/main/entity-framework/core/querying/sql-queries.md 。不改。
- PRIOR-ART:n2 正則回溯成本:Python `re` 是回溯引擎,交替分支加星號在病態輸入上會超線性(https://docs.python.org/3/howto/regex.html 、OWASP ReDoS https://owasp.org/www-community/attacks/Regular_expression_Denial_of_Service_-_ReDoS )。這裡是平方而非指數,8000 字的單行 0.8 秒;風險分級吃的是 diff 行,真實程式行遠短於此。不改。

## 放行理由

- n1:刻意取捨,方向是多問(安全寫法被問一題),不會漏掉注入;分不出 EF 版本時偏向資安。
- n2:修補前就有、平方級不是指數級,真實 diff 行長度下耗時可忽略;上限輪不再開新改動。
