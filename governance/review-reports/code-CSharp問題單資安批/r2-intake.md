# r2 收貨紀錄(code-CSharp問題單資安批)

一席:正確性-sonnet(全新席,帶修補鏡頭)。引句全錨、行號全對。整輪最高 minor,共 3 條。

## 發現與去向

| id | 嚴重度 | 一句 | 歸因 | 去向 | 重現 |
|---|---|---|---|---|---|
| s1 | minor | 安全清單含 SqlQuery,EF6 的 Database.SqlQuery<T>(string) 插值是真注入卻不再問;安全 API 插值字串後接拼接也被放過 | 修復回歸(席位兩版實跑:修前 True、修後 False) | 折入 | HIT:新增 Sq.cs、EfCat.cs 兩條正面案例,修前紅(`29 passed, 3 failed` 中兩條) |
| s2 | minor | 多行逐字插值字串第一行沒結尾引號,安全豁免不生效,FromSql 照問 | 原有漏查(修前修後都問) | 放行 | 方向是多問;逐行判定的已知上限 |
| s3 | minor | Python `"..." % {"id": uid}` 的 % 後接字典沒判到 | 原有漏查(修前修後都不問) | 折入 | HIT:新增 q5.py 正面案例,修前紅 |

regression_set:s1(有兩版證據)。

## 先查世界

- PRIOR-ART:s1 查 EF6 與 EF Core 的 SqlQuery:EF Core 7 起 `Database.SqlQuery<T>(FormattableString)` 自動參數化;EF6 的 `Database.SqlQuery<T>(string, params object[])` 收一般字串,插值會直接組進 SQL。只看一行分不出專案用哪一版,資安題寧可多問,把 SqlQuery 移出安全清單。來源 https://github.com/dotnet/entityframework.docs/blob/main/entity-framework/core/querying/sql-queries.md
- PRIOR-ART:s1 後段(安全插值後接拼接):改成把安全插值字串換成空字串字面再判,沿用同一套「字串旁接變數」的判法,不另立規則。
- PRIOR-ART:s3 Python DB-API 的 `%(name)s` 搭配字典是常見格式化寫法(PEP 249 paramstyle pyformat 是交給驅動的參數,用 `%` 運算子自己格式化才是注入);% 後接 `{` 補進字元集。

## 修補自己的驗證

修前紅:`29 passed, 3 failed`(Sq.cs、EfCat.cs、q5.py);修後 `32 passed, 0 failed`;`-k pitfalls_diff` 92 全過。

| 改壞 | 結果 |
|---|---|
| 替換不留空字串 | 1 紅 |
| SqlQuery 放回安全清單 | 1 紅 |
| % 後不收字典 | 1 紅 |

## 放行理由

- s2:漏判方向是多問一題(安全寫法也被問),不會漏掉注入;逐行判定本來就看不到跨行字串。
