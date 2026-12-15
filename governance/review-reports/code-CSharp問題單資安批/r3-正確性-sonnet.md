severity: minor

我只審了修補差異(修前 8b81cc2e 到修後 66ecd7a1)。這段差異只動風險分級的 SQL 注入判定,資安證據閘的 exit_codes 和手冊清單不在其中,我沒有重審。

我實際呼叫 `_pitfall_sqli_hit` 跑了 18 個輸入。`env -u FORCE_COLOR LUMOS_TEST_TIMEOUT=600 python3.14 scripts/test_lumos.py -k sql_injection` 跑出 32 passed、0 failed。

**Findings**

1. 這條只是權衡,不是缺陷,不擋推送。
severity: minor
   blocking: 否
   引句:「FromSqlRaw 與 SqlQuery 照問(EF6 的 Database.SqlQuery 收一般字串,分不出版本)」
   file: `scripts/lumos:46891-46905`(`_PITFALL_SQLI_EF_SAFE` 移除 `SqlQuery`)。
   失敗場景:EF Core 7 以上的 `db.Database.SqlQuery<int>($"SELECT Id FROM Orders WHERE Id = {id}")` 其實會自動參數化,現在會被問注入,屬於多問。這是依 r2 的取捨刻意做的:EF6 的同名方法收一般字串,那邊插值才是真注入,分不出版本就照問,偏向資安。
   歸因:有證據的修復造成的行為改變,不是誤傷。修前判不中,修後 True,測試 Ef4 已改用 ExecuteSqlInterpolatedAsync。

2. 單行極長輸入的效能。
severity: minor
   blocking: 否
   引句:「cur.execute(\"SELECT * FROM users WHERE id = %s\" % uid)」(只作定位用)
   file: `scripts/lumos:46891-46912`。
   失敗場景:一行 `x.FromSql($"SELECT * FROM T WHERE a = ` 後面接 N 個 `\"`,耗時隨 N 平方成長:N=2000 約 0.05 秒,4000 約 0.2 秒,8000 約 0.8 秒。真實 diff 的行不會這麼長,所以不給更高等級。
   歸因:未判定。我沒有跑修前版本對照,不能說是修復造成的。

**逐項核對(repair 與 preserve 分開報)**

repair 案例,修後行為如下;修前結果沒有跑兩版對照,是從差異推出來的:
- `db.Database.SqlQuery<int>($"…{id}")` 修後 True。修前因 `SqlQuery` 在安全清單裡,應為 False。
- `db.Orders.FromSql($"…{id}" + extra)` 修後 True。修前整段被換成 `SAFE(`,拼接看不到,應為 False。
- `"…%(id)s" % {"id": uid}` 修後 True。修前 `% {` 不中,應為 False。
- 變體 `FromSql($"…"+extra)`、`FromSql($"…" , extra + "x")`、`FromSql(extra + $"…")`、`FromSql(sql + $"…")` 修後都是 True。
- 變體 `FromSql($"…{id} AND n = {d["k"]}" + extra)`(插值裡有內層引號)修後是 True。

preserve 案例,修後都符合預期:
- `FromSql($"…{id}")` 為 False,`$"""…"""` 三引號版也是 False。
- `FromSql($"…{id}", extra)` 為 False,`FromSqlRaw(…, @p0, id)` 為 False。
- 常數 LIKE `'%{abc'` 為 False,`% (uid,)` 元組形式為 True。
- 常數 LIKE `'%abc'` 與 `FromSqlInterpolated` 純插值,兩者都在已通過的測試清單裡。

唯一一個我認為偏向多問的輸入是 `FromSql($"…{id}").Where(x => x.N == "a" + b)`。它回 True,是同一行上無關的拼接觸發的,多問一題,不是漏判。

**三問**

①原問題的修復效果有行為證據:上面三個 repair 案例我親手呼叫函式驗過,修後都是 True,測試清單也納入了它們。
②相鄰路徑仍成立:安全 API 純插值不問,`FromSqlRaw` 與參數化寫法的結果沒變。替換成 `SAFE("")` 之後,後面接拼接會被偵測到,而且不會製造出新的動態誤判。
③新發現的同一案例修前修後:只有 finding 1 是行為改變,方向是偏向資安。我沒找到「沒掃過卻判合格」的漏判。

本席沒有建立暫存目錄,不需要刪檔。

總結:整份最高等級 minor