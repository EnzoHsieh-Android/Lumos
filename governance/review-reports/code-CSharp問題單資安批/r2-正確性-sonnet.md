severity: minor

我只在這一輪的新增行上找到三個小問題,沒有 blocker 或 major。三個測試都過:`t_pitfalls_diff_sql_injection` 29 筆、`t_secev_osv_exit_codes` 22 筆、`t_secguide_tool_list_matches_code` 7 筆。樣本檔與臨時目錄已刪(`/tmp/lumos-seat-work/code-CSharp問題單資安批/正確性-sonnet-r2`)。

我把修前版(85ee58bc)與修後版(0d0a4039)的 `scripts/lumos` 各用 `git show` 取出,對同一批輸入呼叫 `_pitfall_sqli_hit` 比對結果。

## Findings

**1.**
severity: minor
blocking: 否
引句:「r"|\b[Ss]tring\.[Ff]ormat\s*\(|\.format(?:ted)?\s*\(|\bSprintf\s*\(")  # 格式化」(所在的 EF 豁免是 `_PITFALL_SQLI_EF_SAFE`,清單含 `SqlQuery`)
file: `scripts/lumos`(0d0a4039)的 `_PITFALL_SQLI_EF_SAFE`,測試案例 `Ef4.cs` 把它當成安全寫法固定下來
失敗場景:輸入 `db.Database.SqlQuery<int>($"SELECT Id FROM O WHERE Id = {id}");`。
- 在 EF Core 7 以上,這個寫法會自動參數化,不用問。
- 在 EF6,`Database.SqlQuery<T>(string, params object[])` 收的是普通字串,插值就是真的注入。這個 repo 的 C# 技能針對 ASP.NET Core,所以影響小。
- 同一個豁免也讓 `FromSql($"…{id}" + " OR 1=1")` 不再被問。
歸因:有證據的修復回歸。修前 `_pitfall_sqli_hit` 回 True,修後回 False,查證用上述 `git show` 取出兩版比對。

**2.**
severity: minor
blocking: 否
引句:「r"\s*(?:<[^>()]*>)?\s*\(\s*(?:\$@?|@\$)\"(?:\\.|\"\"|[^\"\\])*\"")」
file: `scripts/lumos`(0d0a4039)的 `_PITFALL_SQLI_EF_SAFE`
失敗場景:多行逐字插值字串,第一行是 `var q = db.O.FromSql($@"SELECT * FROM O WHERE Id = {id}`,沒有結尾引號。豁免要求同一行有結尾引號,所以不會生效,安全的 `FromSql` 照樣被問注入。
歸因:有證據的原有漏查。修前修後都回 True,修補沒處理到多行。

**3.**
severity: minor
blocking: 否
引句:「_PITFALL_SQLI_PCT = re.compile(r"[\"']\s*%\s*[\w(\[]")」
file: `scripts/lumos`(0d0a4039)的 `_PITFALL_SQLI_PCT`
失敗場景:輸入 `cur.execute("SELECT * FROM t WHERE id = %(id)s" % {"id": uid})`。`%` 後面接 `{`,不在字元集 `[\w(\[]` 裡,所以真正的注入沒被問到。
歸因:有證據的原有漏查。修前修後都回 False。

## 對照

repair 與 preserve 分開報,另外補了作者清單沒有的案例:

| 案例 | 修前 | 修後 |
|---|---|---|
| `LIKE '%abc'`(repair) | True | False |
| FromSqlInterpolated / FromSql / ExecuteSqlAsync 的 `$@` 寫法(repair) | 部分命中 | 不問(符合預期) |
| FromSqlRaw 與 FromSqlInterpolated 同一行,Raw 在前或在後(preserve) | True | True |
| `SqlQueryRaw<int>($"…")`(preserve) | True | True |
| `"…%d"%uid`、`% uid`、三引號字串後接 `% uid`(preserve) | True | True |
| 插值字串內含跳脫引號(`\"` 與 `""`) | False | False |

- 效能:對長達 8000 次重複的輸入量過,每次 8 毫秒以內。`SELECT .*FROM` 對 35k 字元的重複 SELECT 要 0.7 秒,修前修後相同,不是修補造成的。
- 測試覆蓋:`ExecuteSqlInterpolated`、`ExecuteSqlInterpolatedAsync` 以及 FromSqlRaw 與 Interpolated 同行這幾種,即使常數被改壞,現有測試也不會翻紅。這只是覆蓋可以更完整,屬 minor,未另立一條。

## 結束碼閘(鏡頭 4)

沒找到讓沒真掃過的 osv 報告仍判 qualified 的路徑。
- **缺欄位:** 缺 `exit_codes` 判 invalid,三道少任何一道也判 invalid;非 sarif 寫 `exit_codes` 也判 invalid。
- **型別:** `_secev_int` 用 `type(v) is int`,所以 `False` 不會被當成 0 放過。
- **檢查位置:** `_secev_exit_problem` 在 `why` 提前返回之後、讀覆蓋檔之前,每個 osv 證據都會走到。
- **覆蓋證明換掉:** 分支把覆蓋證明換掉會被 `_secev_tool_weak` 抓到,並用主線版取嚴。
- **新舊互讀:** 舊證據沒有 `exit_codes` 一律 invalid,這是刻意的擋下,手冊與 Issue 都有寫。舊版 lumos 讀新檔會因為「有未列出的鍵」整塊判讀不出來,同樣是擋下不是放行。
- **殘餘信任邊界:** `exit_codes` 是自己申報的,閘驗不了結束碼是不是真的。例如沒掃卻填 0、0、1 一樣過。這屬於本工具鏈既有的「不防 AI 刻意偽造」模型,手冊也已寫明要靠 CI 步驟自己擋。

## pitfalls manifest

r1-manifest 裡落在這次新增行範圍的只有一筆:`scripts/lumos` 77832,ruff C901,`cmd_test_layers` 複雜度 18。這是原有函式,不是新增行造成的。沒有併發類題目。

## 圖譜固定席

這次沒有附固定席節點,我只依 diff 裡動到的筆記判斷。
- **安全證據閘 / 安全主張驗收閘 / 三個 Issue:** 新增 `scan_exit_unrecorded` 與 `scan_exit_failed` 兩個 invalid 碼,方向是更嚴,不破壞原有合約。
- **pitfalls-code-loop:** 新增 WHY 行的 `[test:t_pitfalls_diff_sql_injection]` 存在且會跑,測試通過。
- **手冊漂移測試:** 能抓到「拿掉 `exit_codes` 鍵名」這類改壞,已用測試中的改壞案例確認會報。

## 三問

1. **原問題修好了嗎?** 修好了。連線失敗那份報告(`report` 或 `coverage` 為 127)、少記、記錯,都判 invalid,測試有逐道改壞的證據。SQL 的 `LIKE '%abc'` 與 EF `FromSql` 一類修前是 True、修後是 False;`FromSqlRaw` 與各語言拼接修前修後都是 True。
2. **修補處的正常、錯誤與相鄰路徑還成立嗎?** 大致成立。唯一的退步是 `SqlQuery` 豁免過寬(finding 1)。正常、報告 `1` 的有發現、`coverage` 為 1 都是 qualified,沒有校準檔時不多報結束碼。
3. **新發現的同一案例修前修後各是什麼?** 見上面三條 finding 與對照表。

總結:整份最高等級 minor
