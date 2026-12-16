# r1 收貨紀錄(code-CSharp問題單資安批)

兩席:正確性-sonnet、架構對齊-sonnet。兩份報告引句全錨(quote-check)、行號全對(refcheck)。整輪最高 minor,共 3 條。

## 發現與去向

| id | 席 | 嚴重度 | 一句 | 去向 | 重現 |
|---|---|---|---|---|---|
| c1 | 正確性-sonnet | minor | SQL 注入題對常數 `LIKE '%abc'` 與 EF Core 的 FromSqlInterpolated 安全寫法也命中 | 折入 | HIT:新增 5 條反面案例,修前 5 條紅(`24 passed, 5 failed`),修後 29 全過 |
| c2 | 正確性-sonnet | minor | 舊版 lumos 讀到 `exit_codes` 回未列出的鍵、整塊登記判讀不出;技能檔「工具比技能檔舊時」沒提 | 折入(文件) | HIT:讀 `_secev_item_problem` 的鍵白名單確認;方向是擋下,只補文件 |
| a1 | 架構對齊-sonnet | minor | pitfalls 迴圈多一條同一行可並存的獨立判斷,跟原表「每行取第一條」並存 | 放行 | 席位自己判 minor、交編排者;既有先例 stack_qs 平行路徑,diff 註解寫明不能放進表的理由 |

## 先查世界

- PRIOR-ART:c1 查 EF Core 官方 SQL Queries〈Passing parameters〉與 EF 10 新功能頁:FromSql、FromSqlInterpolated 收 FormattableString、一律把值當獨立參數,不會注入;FromSqlRaw 才可能注入,EF 10 另有分析器警告在 Raw API 內做字串拼接。採用:把這幾個 API 的插值字串排除在「動態組字串」之外,FromSqlRaw 照問。來源 https://github.com/dotnet/entityframework.docs/blob/main/entity-framework/core/querying/sql-queries.md 、 https://github.com/dotnet/entityframework.docs/blob/main/entity-framework/core/what-is-new/ef-core-10.0/whatsnew.md
- PRIOR-ART:c1 的 % 運算誤中,改用專案既有的 `_strip_string_literals` 先挖空字串字面再找「字串後接 %」——只看結構(在不在字串外),不再補字表。
- PRIOR-ART:c2 只補文件,不加相容層;舊版擋下是安全方向。

## 改壞驗證(c1 的新判斷,修後)

| 改壞 | 結果 |
|---|---|
| 拿掉 EF 安全替換 | 4 紅 |
| % 判斷不先挖空字串 | 1 紅 |
| 拿掉 % 判斷 | 2 紅 |
| FromSqlRaw 也當安全 | 1 紅 |

## 放行理由

- a1:同一行多題只放寬注入這一題,原表六條的取第一條不變;平行產出問題的路已有棧別追問先例,不是兩套做同一件事。
