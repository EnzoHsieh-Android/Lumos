**先講一件事:報告檔沒有落地。** 寫 `/private/tmp/claude-501/s/775841488459/scratchpad/cs-choice-research/report.md` 時被工具擋下(子代理不准寫報告檔),我沒有繞過去。完整內容放在這則回覆,請編排者自行存檔。抓下來的網頁原檔與擷取腳本在 `/private/tmp/claude-501/s/775841488459/scratchpad/cs-choice-research/pages/` 與同層的 `q.py`、`en.py`(這個會談建的,收貨後可整個目錄刪掉)。

## 摘要

- **主表候選 60 項**:①純語法可換 32、②需要型別資訊 3、③只適合分析器或審查提問 25。
- **現有型錄**:已有 11、部分 9、沒有 40。「沒有」裡含計劃已明文裁過不收或緩收的,表內有註明。
- **「查詢語句」一類另計 24 項**:
  - 需求面 Q1–Q17:① 13、② 3、混合 1(Q17);已有 5、部分 3、沒有 9。
  - 效能面 P1–P7:全部 ③。
- **「效能決策要用的資料」獨立一節**(第 7 節),不算進候選數。

### 前 15 項(建議先收)

1. `TimeSpan.TotalMinutes → Minutes` 一族(TotalDays、TotalHours、TotalSeconds 同)
2. 條件取反:`if (flag)` → `if (!(flag))`(Kotlin 型錄 C-17 有,C# 缺)
3. `+= ↔ -=`、`++ ↔ --`(排除字串、事件訂閱、`for` 更新式)
4. `Math.Round(x, n)` 沒寫模式 → 補 `MidpointRounding.AwayFromZero`
5. `StringComparer.Ordinal ↔ OrdinalIgnoreCase`
6. `ThenBy ↔ ThenByDescending`、`ThenBy → OrderBy`、分頁次鍵 `ThenBy` 整個呼叫拿掉
7. `JsonIgnoreCondition.WhenWritingNull ↔ WhenWritingDefault`(→ `Never`)
8. `StringSplitOptions.RemoveEmptyEntries ↔ None`
9. `Math.Truncate → Floor`
10. `Last ↔ First`、`LastOrDefault ↔ FirstOrDefault`
11. `DateTimeOffset.UtcDateTime → DateTime`
12. `Sum → Max`、`Average → Min`
13. 查詢:`Contains → StartsWith`(同時問到需求與用不用得到索引)
14. 查詢:左連接的 `DefaultIfEmpty()` 整個呼叫拿掉(變內連接)
15. `Forbid() ↔ Unauthorized()`(鄰近舊否決第 9 列,要人裁)

### 最大的不確定點

- **所有「換完編得過」都是照 API 簽章推的,沒實換、沒建置。** 型錄規矩要求的開工前硬門一項都還沒做,這份只到「候選」。
- **SQL 變異運算子表是二手來源。** Tuya 2007 原文被典藏站的機器人檢查擋下,表抄自轉載它的 Derezińska 2009 論文表一。
- **「業務常見度」沒有量化資料。** 用 Stack Overflow 票數、官方警語、Stryker 是否收錄當代理指標。
- **三項要人裁政策**:Dapper 取一筆家族撞「不收第三方套件專屬寫法」;`Forbid↔Unauthorized` 鄰近舊否決第 9 列;整個 `.Where(…)` 拿掉偏故障注入(舊否決第 3 列的尺)。
- **一個前置**:現有方法名規則打不到帶泛型引數的名字。不先擴,`QueryFirstOrDefaultAsync<T>`、`GetRequiredService<T>`、`OfType<T>` 三項收不進來。

---

# 完整報告

調研日 2026-12-08,唯讀。網頁引句逐字抄自當天抓下的頁面。Stack Overflow 票數是當天用 Stack Exchange 公開 API 查到的分數。判定:①純語法可換 ②需要型別資訊 ③不適合做成選擇點。

## 1. 現有型錄長怎樣

來源:`<工作樹上層>/lumos-csharp-l5-perf/skills/csharp-idioms/checks-catalog.md`,以及同 repo `docs/lumos-toolchain-knowledge/Projects/` 的 `CSharp型錄與業務選擇點_計劃.md`、`CSharp選擇點回指_計劃.md`。

- **規模**:〈選擇點表〉69 列(CS-1 到 CS-75,6 個空號)、〈乾節點規則〉3 列、〈情境決策表〉16 列(只給審查看,不接閘)。
- **每列形狀**:一條 ast-grep 規則 + 錨點 + 一組一對一壞法。
  - 錨點七種:運算子、陳述起始、方法名、條件存取符、整個呼叫、運算元起始、引數。
  - 壞法三種:樣板替換、(刪掉)、(拿掉呼叫)。
  - 型別前提只有三種近似,語法樹沒有型別。
- **已收**:
  - 比較 CS-1~6、邏輯 CS-7~8(候選含只留一邊)、`!` 拿掉 CS-9、算術 CS-10~14、刪呼叫陳述 CS-15、空值 CS-16~18。
  - LINQ:`First/Single/…OrDefault`(含非同步版)、`Any↔All`、`Skip↔Take`、`OrderBy↔OrderByDescending`、`Min↔Max`、`Union↔Concat`。
  - 字串:`StartsWith↔EndsWith`、大小寫轉換、`IsNullOrEmpty↔IsNullOrWhiteSpace`、`StringComparison.Ordinal↔OrdinalIgnoreCase`。
  - 數值與時間:`MidpointRounding` 成員互換與拿掉模式、`Floor↔Ceiling`、`AddDays→AddHours`、`CultureInfo` 互換。
  - 其他:`Include`/`ThenInclude`/`IgnoreQueryFilters` 拿掉、`EnsureSuccessStatusCode`、韌性處理器與重試次數、`[Authorize(…)]` 引數刪掉、`TransactionScopeOption`、`OriginalValue` 指派。
- **計劃明寫不收或緩收**:
  - 只有一邊對的歸靜態告警:JWT 旗標、整個 `[Authorize]`、`RequireAuthorization`、非同步交易 `Suppress`。
  - 測試分不出、看時區或會掛住:`Count()>0↔Any()`、`ConfigureAwait`、`Now↔UtcNow`、取消權杖換 `default`(後兩項 REVISIT 2027-03-05)、`ClockSkew` 這類連續數值。
  - 沒實跑先不收(REVISIT 2027-03-05):`Distinct`/`Trim` 拿掉、`WhenAll↔WhenAny`、`Add↔TryAdd`。
  - 型別敏感或要新錨點:`is↔is not`、樣式比對、`checked`、轉型、`await` 拿掉。
  - 規則打不到:泛型方法名、裸呼叫、方法群組、字串內插洞。
  - 政策:不收第三方套件專屬寫法、不收 `(double)` 轉型、不收屬性型的列與 EF Migrate 五列;冪等、補償、訊息重送、快取一致只收成情境題。
- **入場尺**(〈舊否決比對〉第 1 列):兩邊都是合法的業務選擇才收。

## 2. 候選清單(主表,60 項)

| # | 類別 | 寫法 | 常見錯法與後果 | 建議壞法互換 | 判定 | 現有 | 來源 |
|---|---|---|---|---|---|---|---|
| 1 | 金額與數值 | `Math.Truncate`/`decimal.Truncate` | 負數(退款)時去尾與無條件捨去差 1 | `Truncate` → `Floor`(另一候選 `Round`) | ① | 沒有(CS-45、46 只有 `Floor↔Ceiling`) | 「Truncate rounds d to the nearest integer towards zero.」 https://learn.microsoft.com/en-us/dotnet/api/system.math.truncate |
| 2 | 金額與數值 | `Math.Round(x, n)` 不寫模式 | 預設銀行家捨入,2.5 變 2 | → `Math.Round($A, $B, MidpointRounding.AwayFromZero)` | ① | 部分(CS-43、44、59、73、75;這個方向沒有) | 「rounds midpoint values to the nearest even number」 https://learn.microsoft.com/en-us/dotnet/api/system.math.round ;SO 494 票 https://stackoverflow.com/questions/977796/why-does-math-round2-5-return-2-instead-of-3 |
| 3 | 金額與數值 | `Convert.ToInt32(x)` 對 `(int)x` | 一個中點取偶、一個去尾 | `Convert.ToInt32($A)` → `(int)($A)` | ②(引數是字串時編不過) | 沒有 | 「If value is halfway between two whole numbers, the even number is returned; that is, 4.5 is converted to 4, and 5.5 is converted to 6.」 https://learn.microsoft.com/en-us/dotnet/api/system.convert.toint32 |
| 4 | 金額與數值 | 整數相除再指派給 `decimal` | 小數先被丟掉 | — | ③(Sonar S2184) | 部分(CS-13) | 「For the operands of integer types, the result of the / operator is of an integer type and equals the quotient of the two operands rounded toward zero」 https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/arithmetic-operators |
| 5 | 金額與數值 | `ToString("F2")` 用格式字串捨入 | 顯示的捨入跟入帳的不是同一套 | — | ③(審查提問) | 沒有 | 「On .NET Core 2.1 and later, the runtime selects the result with an even least significant digit (that is, using MidpointRounding.ToEven).」 https://learn.microsoft.com/en-us/dotnet/standard/base-types/standard-numeric-format-strings |
| 6 | 金額與數值 | 金額用 `double` | 0.1 不準,加總有尾差 | — | ③(計劃明寫不收) | 沒有(D-15 有寫) | 「there's no double or float instance that exactly represents 0.1」 https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/builtin-types/floating-point-numeric-types ;SO 2503 票 https://stackoverflow.com/questions/618535/difference-between-decimal-float-and-double-in-net |
| 7 | 金額與數值 | `decimal.Parse(s)`/`ToString()` 不帶文化 | 小數點與千分位解讀相反 | — | ③(CA1305、MA0011) | 部分(CS-60、74) | https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca1305 |
| 8 | 金額與數值 | `+=`/`-=`、`++`/`--` | 餘額、庫存加減方向寫反 | `+=↔-=`;`++↔--` | ①(排除字串 `+=`、事件訂閱、`for` 更新式) | 沒有 | Stryker.NET「Assignment Statements」「Update Operators」 https://stryker-mutator.io/docs/stryker-net/mutations/ |
| 9 | 金額與數值 | `Sum`/`Average` | 該加總的取成最大或平均;空集合行為不同 | `Sum → Max`;`Average → Min` | ① | 沒有 | Stryker「Sum() → Max()」「Average() → Min()」;「This method returns zero if source contains no elements.」 https://learn.microsoft.com/en-us/dotnet/api/system.linq.enumerable.sum ;`Max` 空集合丟例外 https://learn.microsoft.com/en-us/dotnet/api/system.linq.enumerable.max |
| 10 | 時間與時區 | `TimeSpan.TotalMinutes` 對 `Minutes`(同族) | 要總分鐘卻拿到 0–59 的欄位 | `TotalMinutes → Minutes` | ①(只做這個方向;反向算 ②) | 沒有 | 「The TotalMinutes property represents whole and fractional minutes, whereas the Minutes property represents whole minutes.」 https://learn.microsoft.com/en-us/dotnet/api/system.timespan.totalminutes ;SO 77 票 https://stackoverflow.com/questions/1030869/how-do-i-get-timespan-in-minutes-given-two-dates |
| 11 | 時間與時區 | `DateTime.Now` 對 `UtcNow`;`DateTimeKind` | 存本機時間、跨時區錯位 | `Now ↔ UtcNow` | ③(現行裁定緩收;Sonar S6563、S6562) | 沒有(計劃緩收) | https://github.com/SonarSource/sonar-dotnet/tree/master/analyzers/rspec/cs |
| 12 | 時間與時區 | `DateTimeOffset.UtcDateTime` 對 `.DateTime` | `.DateTime` 丟掉時差 | `UtcDateTime → DateTime` | ①(不看機器時區;反向算 ②) | 沒有 | 「The DateTime property is not affected by the value of the Offset property.」 https://learn.microsoft.com/en-us/dotnet/api/system.datetimeoffset.datetime |
| 13 | 時間與時區 | `AddMonths(1)` 對 `AddDays(30)` | 月底與二月對不上 | `AddMonths → AddDays` | ① | 部分(CS-47) | 「The AddMonths method calculates the resulting month and year, taking into account leap years and the number of days in a month」 https://learn.microsoft.com/en-us/dotnet/api/system.datetime.addmonths |
| 14 | 時間與時區 | `DateTime.Parse(s)` 不帶提供者;`DateTime` 對 `DateTimeOffset` | 解析看伺服器文化;不帶時差有歧義 | — | ③(Sonar S6580、S6566) | 沒有 | 「consider DateTimeOffset as the default date and time type for application development.」 https://learn.microsoft.com/en-us/dotnet/standard/datetime/choosing-between-datetime ;SO 1192 票 https://stackoverflow.com/questions/4331189/datetime-vs-datetimeoffset |
| 15 | LINQ 與集合 | `First/Single/…OrDefault`、`Any↔All` | 該唯一卻取第一筆 | (已有) | ① | 已有(CS-19~24、50、51、67、68) | SO 969 票 https://stackoverflow.com/questions/1024559/when-to-use-first-and-when-to-use-firstordefault-with-linq ;SO 641 票 https://stackoverflow.com/questions/1745691/linq-when-to-use-singleordefault-vs-firstordefault-with-filtering-criteria |
| 16 | LINQ 與集合 | `Any()` 對 `Count() > 0` | 效能差、結果同 | — | ③(CA1827) | 沒有(計劃不收) | https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca1827 |
| 17 | LINQ 與集合 | `ThenBy`/`ThenByDescending`;連寫兩個 `OrderBy` | 次鍵方向反;第二個 `OrderBy` 蓋掉第一個 | `ThenBy ↔ ThenByDescending`;`ThenBy → OrderBy` | ① | 沒有 | Stryker LINQ 表;「Doing this introduces a new primary ordering that ignores the previously established ordering.」 https://learn.microsoft.com/en-us/dotnet/api/system.linq.enumerable.thenby ;Sonar S3169 |
| 18 | LINQ 與集合 | `Last`/`LastOrDefault` | 最新一筆取成最舊 | `Last → First`;`LastOrDefault → FirstOrDefault` | ① | 沒有 | Stryker「Last() → First()」 |
| 19 | LINQ 與集合 | `Except`/`Intersect`/`Union` | 扣掉已處理的寫成交集 | `Except → Intersect`;`Intersect → Union` | ① | 部分(CS-31、32) | Stryker LINQ 表 |
| 20 | LINQ 與集合 | `TakeWhile↔SkipWhile`、`TakeLast↔SkipLast`、`MaxBy↔MinBy`、`Order↔OrderDescending` | 舊版寫法的新名字 | 照 Stryker 對照 | ① | 部分(CS-25~30 有舊名) | Stryker LINQ 表 |
| 21 | LINQ 與集合 | `OfType<T>()` 對 `Cast<T>()` | 一個默默濾掉、一個丟例外 | `OfType ↔ Cast` | ①(要先擴規則認泛型名) | 沒有 | 「To receive an exception if an element cannot be cast to type TResult, use Cast<TResult>(IEnumerable).」 https://learn.microsoft.com/en-us/dotnet/api/system.linq.enumerable.oftype |
| 22 | LINQ 與集合 | `Dictionary.Add` 對索引子對 `TryAdd`;`ToDictionary` 重複鍵 | 重複鍵該炸、覆蓋還是略過 | `Add → TryAdd` | ②(成員名太通用) | 沒有(計劃緩收) | 「An element with the same key already exists in the Dictionary<TKey,TValue>.」 https://learn.microsoft.com/en-us/dotnet/api/system.collections.generic.dictionary-2.add ; https://learn.microsoft.com/en-us/dotnet/api/system.linq.enumerable.todictionary |
| 23 | LINQ 與集合 | 延遲查詢被列舉多次 | 同一查詢跑兩次 | — | ③(CA1851,預設不開) | 沒有 | https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca1851 |
| 24 | EF Core | `Include`/`ThenInclude`/`IgnoreQueryFilters` | 關聯沒載、篩選被繞過 | (已有) | ① | 已有(CS-48、64、65) | https://learn.microsoft.com/en-us/ef/core/performance/efficient-querying |
| 25 | EF Core | `AsNoTracking`、`AsSplitQuery`、`SaveChanges` 位置、`ExecuteUpdate`、隔離層級、日界線 | 結果相同或要併發才分得出 | — | ③ | 已有(D-1、D-5~8、D-16) | 「the functions are completely unaware of EF's change tracker」「do not implicitly start a transaction」 https://learn.microsoft.com/en-us/ef/core/saving/execute-insert-update-delete |
| 26 | EF Core | 斷線實體 `Update` 對 `Attach` | 全欄位標已修改,或什麼都不存 | `Update → Attach` | ②(成員名太通用) | 沒有 | https://learn.microsoft.com/en-us/ef/core/saving/disconnected-entities |
| 27 | EF Core | `EntityState.Modified` | 該新增標成修改 | `Modified ↔ Unchanged`(或 `Added`) | ① | 沒有 | 同上頁 |
| 28 | EF Core | `FromSqlRaw($"…")` | SQL 注入 | — | ③(EF1002 預設警告) | 沒有 | 「the FromSqlRaw method can be vulnerable to SQL injection attacks, if improperly used.」 https://learn.microsoft.com/en-us/ef/core/querying/sql-queries ; https://github.com/dotnet/efcore/blob/main/src/EFCore.Analyzers/AnalyzerReleases.Shipped.md |
| 29 | 交易與並行 | 同一個 `DbContext` 並行查 | 執行期例外 | — | ③ | 沒有 | 「Entity Framework Core does not support multiple parallel operations being run on the same DbContext instance.」 https://learn.microsoft.com/en-us/ef/core/dbcontext-configuration/ |
| 30 | 交易與並行 | 忘了 `Commit()`/`Complete()`;`TransactionScopeOption` | 交易默默回滾 | (已有) | ① | 已有(CS-15、CS-61~63) | https://learn.microsoft.com/en-us/ef/core/saving/transactions |
| 31 | 非同步 | `Task.WhenAll` 對 `WhenAny` | 只等到第一個 | `WhenAll → WhenAny` | ①(限單獨一句的形狀) | 沒有(計劃緩收) | https://learn.microsoft.com/en-us/dotnet/api/system.threading.tasks.task.whenany |
| 32 | 非同步 | 漏 `await` | 例外沒人接 | — | ③(編譯器 CS4014) | 沒有(計劃不收) | https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/compiler-messages/cs4014 |
| 33 | 非同步 | `.Result`/`.Wait()`、`async void` | 執行緒池餓死、程序被打掛 | — | ③ | 已有(SGC-2、SGC-3) | 「The use of async void in ASP.NET Core applications is ALWAYS bad. Avoid it, never do it.」 https://github.com/davidfowl/AspNetCoreDiagnosticScenarios/blob/master/AsyncGuidance.md |
| 34 | 非同步 | 取消權杖沒傳、`ConfigureAwait` | 斷線後查詢還在跑 | — | ③(CA2016 建議等級) | 沒有(計劃緩收/不收) | https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca2016 |
| 35 | 快取與冪等 | `ConcurrentDictionary.GetOrAdd` 工廠、`IMemoryCache.GetOrCreateAsync` | 工廠並行時跑多次 | — | ③ | 部分(D-12) | 「valueFactory may be called multiple times」 https://learn.microsoft.com/en-us/dotnet/api/system.collections.concurrent.concurrentdictionary-2.getoradd ;「GetOrCreate and GetOrCreateAsync aren't atomic.」 https://learn.microsoft.com/en-us/aspnet/core/performance/caching/memory |
| 36 | 字串與比較 | `StringComparison` 成員、`StartsWith↔EndsWith`、大小寫、`IsNullOr…` | 大小寫該不該分 | (已有) | ① | 已有(CS-33~42) | SO 3497 票 https://stackoverflow.com/questions/444798/how-to-make-containsstring-case-insensitive |
| 37 | 字串與比較 | `StringComparer.Ordinal` 對 `OrdinalIgnoreCase` | 字典鍵大小寫視為不同 | 兩者互換 | ① | 沒有(CS-41、42 只認 `StringComparison.`) | Meziantou MA0002 https://github.com/meziantou/Meziantou.Analyzer ; https://learn.microsoft.com/en-us/dotnet/standard/base-types/best-practices-strings |
| 38 | 字串與比較 | 沒帶 `StringComparison` 的 `IndexOf(string)` 等 | 預設吃目前文化 | — | ③(CA1310、MA0001、RCS1155) | 沒有 | 「Don't use overloads that don't explicitly or implicitly specify the string comparison rules for string operations.」同上頁 |
| 39 | 字串與比較 | `TrimStart↔TrimEnd`、`IndexOf↔LastIndexOf`、`PadLeft↔PadRight` | 補零補錯邊 | 照 Stryker 對照 | ① | 沒有 | Stryker「String Methods」 |
| 40 | 字串與比較 | `StringSplitOptions.None` 對 `RemoveEmptyEntries` | 連續分隔符產生空字串 | 兩者互換 | ① | 沒有 | 「Omit array elements that contain an empty string from the result.」 https://learn.microsoft.com/en-us/dotnet/api/system.stringsplitoptions |
| 41 | 字串與比較 | `s.Replace(…)` 回傳值沒接 | 以為改到原字串 | — | ③(Sonar S2201) | 沒有 | Sonar S2201 |
| 42 | null 與預設值 | `??`、`?.`、`??=` | 空值該給預設還是該炸 | (已有) | ① | 已有(CS-16~18) | Stryker「Null-coalescing Operators」 |
| 43 | null 與預設值 | `GetValueOrDefault()` 對 `.Value` | 沒值時默默當 0 | `$A.GetValueOrDefault()` → `$A.Value` | ①(限不帶引數) | 沒有 | Sonar S3655 |
| 44 | null 與預設值 | 沒有 `!` 的條件;`is null` 對 `is not null` | 判斷方向寫反 | `$C` → `!($C)` | ①(`is↔is not` 計劃不收) | 沒有(Kotlin C-17 有) | Stryker「Boolean Literals」:`if(person.IsAdult())` → `if(!person.IsAdult())` |
| 45 | null 與預設值 | `GetService<T>()` 對 `GetRequiredService<T>()` | 沒註冊時回 null | 兩者互換 | ①(要先擴泛型名) | 沒有 | 「There is no service of type serviceType.」 https://learn.microsoft.com/en-us/dotnet/api/microsoft.extensions.dependencyinjection.serviceproviderserviceextensions.getrequiredservice |
| 46 | 授權與驗證 | 值型別屬性沒送當 0;沒查 `ModelState.IsValid` | 少送欄位被當合法 | — | ③(Sonar S6964、S6967) | 沒有 | https://learn.microsoft.com/en-us/aspnet/core/mvc/models/validation |
| 47 | 序列化與設定 | `JsonIgnoreCondition` 成員 | `WhenWritingDefault` 連 0 與 false 都不輸出 | `WhenWritingNull ↔ WhenWritingDefault`;→ `Never` | ① | 沒有 | 「WhenWritingDefault - The property is ignored on serialization if it's a reference type null, a nullable value type null, or a value type default.」 https://learn.microsoft.com/en-us/dotnet/standard/serialization/system-text-json/ignore-properties |
| 48 | 序列化與設定 | `JsonSerializerDefaults.Web` 對 `General` | 屬性名大小寫對不上 | 兩者互換 | ① | 沒有 | https://learn.microsoft.com/en-us/dotnet/standard/serialization/system-text-json/configure-options |
| 49 | 序列化與設定 | `PropertyNameCaseInsensitive = true` | 同上,單一旗標 | `true ↔ false`(只認這個屬性名) | ① | 沒有 | 「By default, deserialization looks for case-sensitive property name matches」 https://learn.microsoft.com/en-us/dotnet/standard/serialization/system-text-json/character-casing |
| 50 | 序列化與設定 | `IOptions`/`IOptionsSnapshot`/`IOptionsMonitor`;`AddSingleton/Scoped/Transient` | 設定改了不生效;俘虜相依 | — | ③(啟動時範圍驗證) | 沒有 | https://learn.microsoft.com/en-us/dotnet/core/extensions/options ; https://learn.microsoft.com/en-us/dotnet/core/extensions/dependency-injection-guidelines |
| 51 | 其他 | `new HttpClient()` 生命週期 | 連接埠耗盡、DNS 不更新 | — | ③(Sonar S6962) | 沒有 | 「HttpClient only resolves DNS entries when a connection is created.」 https://learn.microsoft.com/en-us/dotnet/fundamentals/networking/http/httpclient-guidelines |
| 52 | 其他 | `EnsureSuccessStatusCode`、韌性、重試次數 | 非成功當成功 | (已有) | ① | 已有(CS-52~56) | — |
| 53 | 授權與驗證 | `Roles = "A,B"`(任一)對疊屬性(都要) | 以為逗號是都要 | —(要改結構) | ③ | 部分(CS-58) | 「members of the `Admin` role *or* the `SuperUser` role.」「When multiple attributes are applied, the user must be a member of *all* of the roles specified.」 https://learn.microsoft.com/en-us/aspnet/core/security/authorization/roles |
| 54 | 授權與驗證 | `Forbid()` 對 `Unauthorized()` | 沒權限回 401,前端跳重新登入 | 兩者互換 | ①(鄰近舊否決第 9 列,要人裁) | 沒有 | https://learn.microsoft.com/en-us/dotnet/api/microsoft.aspnetcore.mvc.controllerbase.forbid ; https://learn.microsoft.com/en-us/dotnet/api/microsoft.aspnetcore.mvc.controllerbase.unauthorized ;SO 3703 票 https://stackoverflow.com/questions/3297048/403-forbidden-vs-401-unauthorized-http-responses |
| 55 | 授權與驗證 | 整個 `[Authorize]` 拿掉、JWT 旗標 | 端點變公開 | — | ③ | 已有(SGC-6~18、CA5404、範本 T1) | 型錄〈資安涵蓋〉 |
| 56 | 快取與冪等 | `SlidingExpiration` 對 `AbsoluteExpirationRelativeToNow` | 熱門項目永不過期 | 屬性名互換 | ①(要測試能控時間) | 部分(D-12) | 「A cached item set with only a sliding expiration is at risk of never expiring.」 https://learn.microsoft.com/en-us/aspnet/core/performance/caching/memory |
| 57 | 快取與冪等 | 寫庫與刪快取先後、冪等鍵、訊息確認時機 | 舊值寫回、重複處理 | —(順序問題) | ③ | 已有(D-10~12) | https://learn.microsoft.com/en-us/azure/service-bus-messaging/message-transfers-locks-settlement |
| 58 | 其他 | Dapper `QueryFirst/QuerySingle/…OrDefault` | 同 LINQ 那一題 | 比照 CS-19~22 | ①(要擴泛型名;撞第三方政策) | 沒有 | 「// single-row query ({Single\|First}[OrDefault])」 https://github.com/DapperLib/Dapper ; https://www.learndapper.com/dapper-query/selecting-single-rows |
| 59 | 其他 | Dapper `buffered: false`、varchar 參數、交易引數漏傳 | 吃記憶體、索引用不上 | — | ③ | 沒有 | 「Dapper's default behavior is to execute your SQL and buffer the entire reader on return.」同上;交易引數那條只有搜尋摘要 https://github.com/DapperLib/Dapper/issues/1944 |
| 60 | 其他 | `throw ex;`、空 `catch` | 堆疊被洗、例外被吞 | — | ③(CA2200 預設警告) | 已有(SGC-1) | https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/overview |

## 3. 查詢語句:SQL 能不能用選擇點從需求與效能做 review

**需求面可以,效能面不行、要換一種斷言。** 條件、連接種類、去重、排序、聚合換了結果會變,所以問得出「有沒有需求守住」。N+1、整表掃描、先撈回記憶體再篩,換不換結果都一樣,變異測試天生抓不到。

### 3.1 既有研究與工具

- **Tuya、Suárez-Cabal、de la Riva〈Mutating database queries〉**(Information and Software Technology 49(4) 398–417,2007)。書目見 https://github.com/giis-uniovi/tdrules 與 https://digibuo.uniovi.es/dspace/handle/10651/29255 。原文被擋,下表逐字抄自 Derezińska(IMCSIT 2009,pp. 559–566)表一 https://archive.fedcsis.org/proceedings/2009/PTI/pliks/178.pdf :
  - 四類:「SC - mutations for main SQL clauses」「OR - mutations of conditions and expressions (typical standard mutations for general purpose languages)」「NL - mutations related to the handling of NULL values」「IR - replacement of identifiers in SELECT clauses」。
  - **SC**:
    - SEL「Swap of keywords SELECT and SELECT DISTINCT」
    - JOI「Each keyword (INNER JOIN, LEFT OUTER JOIN, RIGHT OUTER JOIN, FULL OUTER JOIN, CROSS JOIN) is replaced by another」
    - SUB「Mutation of subquery predicates」
    - GRU「GROUP BY expressions are removed」
    - AGR「Each aggregate function {MIN, MAX, AVG, AVG(DISTINCT), SUM, SUM(DISTINCT), COUNT, COUNT(DISTINCT)} is replaced by another」
    - UNI「Swap of keywords UNION and UNION ALL or removal of union queries」
    - ORD「Swap of ASC, DESC keywords or removal of order-by expressions」
  - **OR**:
    - ROR「Each relational operator {=, <>, <, <=, >,>=} is replaced by another, by falseop or trueop」
    - LCR「Each logical operator {AND, OR} is replaced by another, by falseop, trueop, leftop or rightop」
    - UOI「Each arithmetic expression or reference to a number e is replaced by - e, e + 1 and e - 1」
    - ABS「…is replaced by ABS(e) and - ABS(e)」
    - AOR「Each arithmetic operator { =, -, *, /, %} is replaced by another or leftop and rightop are applied」(`=` 是該表原文)
    - BTW「Each condition a BETWEEN x AND y is replaced by a>x AND a<=y, and by a>=x AND a<y」
    - LIKE「Mutations of string conditions a LIKE s (removing, replacing, adding wildcards {%,_}, ...)」
  - **NL**:
    - NLF「Swap of predicates IS NULL and IS NOT NULL」
    - NLS「Each column reference c in the select-list is replaced by a function that substitutes a value c by r when a null value is encountered in c (syntax depends on the DBMS vendor)」
    - NLI「Force a true value of the condition where there is a null value (each attribute a in condition C is replaced by C OR a IS NULL)」
    - NLO「Other combinations (each attribute a in condition C is replaced by NOT C OR a IS NULL, a IS NULL, a IS NOT NULL)」
  - **IR**:
    - IRC「Each column reference is replaced by another column reference, constant or parameter (type compatible) from SELECT clause」
    - IRT、IRP 同形(對象是常數、參數)
    - IRH「Each column attribute reference is replaced by another (type compatible) defined in its table, but not applied by IRC, IRT or IRP operator」
- **SQLMutation 工具**(現併入 TdRules):「The SQLMutation criterion generates mutants of SQL SELECT statements (queries).」 https://test4data.uniovi.es/sqlmutation 。只管 SELECT。
- **XData**(IIT Bombay):替查詢產生殺得掉變異的測試資料。「A mutation Q' of a query Q is killed by a dataset D if Q(D) ≠ Q'(D).」 https://arxiv.org/pdf/1411.6704 。啟示:連接種類與比較的變異要殺得掉,測試資料得刻意放「沒有對應列」「值相等」的資料。
- McCormick 碩論〈Towards A Sufficient Set of Mutation Operators for Structured Query Language (SQL)〉 https://vtechworks.lib.vt.edu/items/3dc59ee6-5364-4e06-bcda-e4cf9c468760 ,只看到標題,沒讀。

### 3.2 LINQ/EF Core 上的對應互換

| # | SQL 變異 | 寫法 | 需求題 | 壞法 | 判定 | 現有 | 來源 |
|---|---|---|---|---|---|---|---|
| Q1 | SEL | `Distinct()` | 重複的要不要去掉 | 整個呼叫拿掉 | ① | 沒有(計劃緩收) | 3.1 |
| Q2 | JOI | 左連接的 `DefaultIfEmpty()` | 沒有對應資料的主檔要不要出現 | 整個呼叫拿掉(變內連接) | ① | 沒有 | 3.1;`Join`「naturally translates to INNER JOIN on relational databases」 https://learn.microsoft.com/en-us/ef/core/querying/complex-query-operators (.NET 10 獨立左連接運算子沒查到原句) |
| Q3 | SUB | `Any(…)`/`All(…)`/`!Contains` | 任一筆還是每一筆 | (已有) | ① | 已有(CS-23、24、9) | 3.1 |
| Q4 | AGR | `Sum/Average/Min/Max` | 加總、平均還是最大 | 主表 9 | ① | 部分 | 3.1 |
| Q5 | AGR DISTINCT | `Select(k).Distinct().Count()` | 數幾筆還是幾種 | 同 Q1 | ① | 沒有 | 3.1 |
| Q6 | GRU | `GroupBy` 拿掉 | 分組鍵對不對 | — | ②(型別整個變) | 沒有 | 3.1 |
| Q7 | UNI | `Union` 對 `Concat` | 重複的要不要留 | (已有) | ① | 已有(CS-31、32) | 3.1 |
| Q8 | ORD 方向 | `OrderBy`/`ThenBy` 方向 | 新到舊還是舊到新 | 主表 17 | ① | 部分 | 3.1 |
| Q9 | ORD 拿掉 | 分頁的唯一次鍵 `ThenBy(x => x.Id)` | 同排序值跨頁會不會漏 | 整個呼叫拿掉 | ①(要有同值測試資料) | 沒有 | 「always make sure that your ordering is fully unique.」 https://learn.microsoft.com/en-us/ef/core/querying/pagination |
| Q10 | ROR/LCR/AOR/BTW | `Where` 裡的比較與邏輯 | 含不含邊界、少一個條件行不行 | (已有;CS-7、8 含只留一邊) | ① | 已有(CS-1~14) | 3.1 |
| Q11 | LCR trueop | 整個 `.Where(…)` | 這個篩選有沒有測試守 | 整個呼叫拿掉 | ①(偏故障注入,要人裁) | 沒有 | 3.1 |
| Q12 | UOI | `Take(n)`、`Skip(n)` | 每頁幾筆有沒有差一 | `Take($N)` → `Take($N + 1)` | ① | 沒有 | 3.1 |
| Q13 | LIKE | `Contains` 對 `StartsWith` | 包含還是開頭符合;同時是索引題 | `Contains → StartsWith` | ①(接收者是集合時編不過,沒把握算 ②) | 部分 | 「Matches on start, so uses an index (on SQL Server)」「Matches on end, so does not use the index」 https://learn.microsoft.com/en-us/ef/core/performance/efficient-querying |
| Q14 | NLF/NLS | `== null`、`??` | 空值算不算符合 | (已有) | ① | 已有(CS-5、6、16) | 3.1 |
| Q15 | NLI/NLO | 條件補「或該欄為空」 | 空值的列要不要放進來 | — | ② | 沒有 | 3.1 |
| Q16 | IR | 欄位換成同型別另一欄(`BuyerId` 對 `SellerId`) | 用的是不是對的欄位 | — | ②(要型別找兄弟屬性) | 沒有 | 3.1 |
| Q17 | EF 特有 | `Include`、`IgnoreQueryFilters`、`AsNoTracking`、`Count↔LongCount/Any`、`FromSqlRaw` | — | — | 前兩個 ① 已有;`AsNoTracking` 與 `Count` 類 ③ 結果相同;`FromSqlRaw` ③ 歸 EF1002 | 已有/計劃不收 | 主表 16、24、25、28 |

### 3.3 寫在字串裡的 SQL(Dapper)

- **現況**:引擎把字串整段當字串、不挑,Dapper 的 SQL 目前沒有選擇點。
- **要挑得先剖成語法樹**。查到的 C# 解析器:
  - **Microsoft.SqlServer.TransactSql.ScriptDom**:「SQL Script DOM is a .NET library that provides formatting and parsing capabilities to analyze SQL Scripts.」 https://github.com/microsoft/SqlScriptDOM 。只認 T-SQL。MIT 授權一事只讀到搜尋摘要 https://techcommunity.microsoft.com/blog/azuresqlblog/scriptdom-net-library-for-t-sql-parsing-is-now-open-source/3804284 。
  - **SqlParserCS**:「This project is .NET port from the original Rust sqlparser-rs project.」「…capable of parsing SQL statements into an abstract syntax tree (AST)…conforms with the ANSI/ISO SQL standard and other dialects.」 https://github.com/TylerBrinks/SqlParser-cs 。
  - ast-grep 內建語言有沒有 SQL:沒查。
- **判定 ③(以現引擎而言)**,理由:
  - 要新增「字串裡再剖一次」的機制。
  - 拼接或內插的 SQL 剖不了,方言也不同。
  - 壞法換完 C# 編得過、SQL 執行期才炸,會被記成「殺掉」,給假安全感。這跟不收 EF Migrate 五列是同一種顧慮。
- **不改引擎的替代**:
  - 靜態字面值的 SQL 用 3.1 的運算子表當審查提問清單。
  - Dapper 取一筆家族照主表 58 收(那是 C# 側的選擇點)。

### 3.4 效能面:結果相同、變異抓不到的,業界怎麼變成可斷言

| # | 問題 | 斷言做法 | 判定 | 現有 | 來源 |
|---|---|---|---|---|---|
| P1 | N+1 | **斷言查詢次數**:量基準、多塞資料再量,次數不該跟著長。Django `assertNumQueries`;GitLab QueryRecorder「As a rule, merge requests should not increase query counts.」「First a control count is taken, then you add new records to the database and rerun the count.」;Java QuickPerf `@ExpectSelect`。EF Core 無內建,可用 `IDbCommandInterceptor` 或 `LogTo` 自己數;現成小套件 KiwiQuery.EFCore、QueryGuard.AspNetCore.Testing(只讀到搜尋摘要,新而小,沒核授權與維護狀況) | ③(測試範本) | 沒有 | https://docs.djangoproject.com/en/5.2/topics/testing/tools/ ; https://docs.gitlab.com/development/database/query_recorder/ ; https://github.com/quick-perf/doc/wiki/SQL-annotations ; https://learn.microsoft.com/en-us/ef/core/logging-events-diagnostics/interceptors ; https://www.nuget.org/packages/KiwiQuery.EFCore ; https://www.nuget.org/packages/QueryGuard.AspNetCore.Testing/0.1.0 |
| P2 | 延遲載入 | 把 `CoreEventId.NavigationLazyLoading`(「A navigation property is being lazy-loaded.」)、`LazyLoadOnDisposedContextWarning`、`DetachedLazyLoadingWarning` 用 `ConfigureWarnings` 升成例外 | ③(設定範本) | 沒有 | https://learn.microsoft.com/en-us/dotnet/api/microsoft.entityframeworkcore.diagnostics.coreeventid ; https://learn.microsoft.com/en-us/dotnet/api/microsoft.entityframeworkcore.dbcontextoptionsbuilder.configurewarnings |
| P3 | 一次 `Include` 多個集合 | `RelationalEventId.MultipleCollectionIncludeWarning`(「A query is loading multiple related collections without configuring a QuerySplittingBehavior.」)升成例外 | ③ | 部分(D-7) | https://learn.microsoft.com/en-us/dotnet/api/microsoft.entityframeworkcore.diagnostics.relationaleventid |
| P4 | 記憶體內篩選 | 不小心的用戶端求值 EF Core 3.0 起已直接丟例外(「…then it throws a runtime exception.」)。自己明寫 `ToList()` 再篩只能靠審查,或用 `ToQueryString()` 斷言 SQL 含 `WHERE`(官方標明除錯用) | ③ | 沒有 | https://learn.microsoft.com/en-us/ef/core/querying/client-eval ; https://learn.microsoft.com/en-us/dotnet/api/microsoft.entityframeworkcore.entityframeworkqueryableextensions.toquerystring |
| P5 | 整表掃描 | 測試裡跑 `EXPLAIN`、斷言出現預期索引節點(要斷言「出現」而非「沒有循序掃描」,見 https://github.com/jdatcmd/pgcolumnar/pull/207 ,只讀摘要);pgTAP `performs_ok( :sql, :milliseconds, :description )`。**要真資料庫與接近正式的量級或統計**,見第 7 節 | ③ | 沒有 | https://pgtap.org/documentation.html ; https://www.postgresql.org/docs/18/using-explain.html |
| P6 | 沒上限的查詢、撈整個實體 | 沒有現成斷言;QuickPerf 有 `@ExpectMaxSelectedColumn`,EF Core 沒查到對應 | ③ | 沒有 | 「test databases frequently contain little data, so that everything works well while testing, but performance problems suddenly appear…」 https://learn.microsoft.com/en-us/ef/core/performance/efficient-querying |
| P7 | 測試替身資料庫行為不同 | 查詢類選擇點要在跟正式同款的資料庫上跑才算數 | ③(接入說明) | 沒有 | 「a database test double may perform case-sensitive string comparisons, whereas the production database system does case-insensitive comparisons.」 https://learn.microsoft.com/en-us/ef/core/testing/choosing-a-testing-strategy |

EF Core「沒排序就取第一筆/取前幾筆」的警告事件:兩頁都沒查到說明文字,不列。

**落點建議**:
- 需求面照 Q1、Q2、Q9、Q12、Q13 進選擇點候選。
- 效能面比照資安那一層:出「查詢次數斷言」測試範本(P1)加「三個 EF 事件升成例外」設定範本(P2、P3)。
- 其餘進情境決策表或審查提問。

## 4. 現成分析器已經會抓的

| 規則 | 套件 | 抓什麼 | 預設 |
|---|---|---|---|
| CS4014 | C# 編譯器 | 沒 await 的非同步呼叫 | 預設警告 |
| CA2200、CA2021 | .NET SDK 內建 | `throw ex;`;`Cast/OfType` 型別不相容 | 預設警告 |
| CA2016、CA2012、CA1827~1829、CA1836、CA1860、CA1806 | .NET SDK 內建 | 取消權杖沒傳、`ValueTask` 用錯、`Count` 該用 `Any`、回傳值沒用 | 建議等級(建置不會紅) |
| CA1304、CA1305、CA1309、CA1310、CA1311 | .NET SDK 內建 | 沒帶文化或 `StringComparison` | 預設不啟用(清單 Hidden,規則頁寫 No) |
| CA1307、CA1849、CA1851、CA2007、CA2008、CA2000、CA1031、CA2100 | .NET SDK 內建 | 字串比較、阻塞、多次列舉、`ConfigureAwait`、釋放、SQL 字串等 | 停用 |
| EF1002(新版另有 EF1003) | Microsoft.EntityFrameworkCore.Analyzers | 原生 SQL 吃內插或串接字串 | 預設警告(EF Core 8 起) |
| S2184、S3169、S2201、S3655、S1244、S2077 | SonarAnalyzer.CSharp | 整數除法、多個 `OrderBy`、回傳值被丟、空可空值、浮點等號、動態 SQL | 在 Sonar way |
| S6562、S6580、S6588、S6575 | SonarAnalyzer.CSharp | 日期時間建立與解析 | 在 Sonar way |
| S6563、S6566、S6585 | SonarAnalyzer.CSharp | 用 UTC、用 `DateTimeOffset`、別寫死格式 | 不在 Sonar way |
| S6964、S6967、S6962、S6966、S6965、S6961、S6968 | SonarAnalyzer.CSharp | under-posting、`ModelState.IsValid`、`HttpClient` 連線池等 | 在 Sonar way |
| S3168、S4586 | SonarAnalyzer.CSharp | `async void`、回傳 Task 的方法回 null | 在 Sonar way |
| S4462、S4457、S6602 | SonarAnalyzer.CSharp | 阻塞等非同步等 | 不在 Sonar way |
| MA0001、0002、0006、0011、0074、0076、0004、0040、0042、0100、0134、0147、0132、0133 | Meziantou.Analyzer | 字串比較與文化、非同步、`DateTimeOffset` 隱含轉換 | 啟用 |
| MA0032、MA0045、MA0155 | Meziantou.Analyzer | 更嚴的取消權杖、阻塞、`async void` | 不啟用 |
| VSTHRD002、100、103、110、114 | Microsoft.VisualStudio.Threading.Analyzers | 同步等待、`async void`、結果沒觀察等 | 各條預設狀態沒逐條核對 |
| RCS1155、RCS1210 | Roslynator | 字串比較、回傳 null 的 Task | Default Severity Warning |
| RCS1090 | Roslynator | `ConfigureAwait` | disabled by default |
| RCS1077、RCS1229、RCS1261 | Roslynator | LINQ 最佳化等 | Info |

出處:
- .NET SDK:https://github.com/dotnet/sdk/blob/main/src/Microsoft.CodeAnalysis.NetAnalyzers/src/Microsoft.CodeAnalysis.NetAnalyzers/AnalyzerReleases.Shipped.md (由抓取工具轉述,不是逐字)與各規則頁。
- Sonar:https://github.com/SonarSource/sonar-dotnet/tree/master/analyzers/rspec/cs 的 `Sonar_way_profile.json`,只核標題與是否在預設規則集,沒實跑。
- Meziantou:https://github.com/meziantou/Meziantou.Analyzer 規則表。
- Roslynator:https://josefpihrt.github.io/docs/roslynator/analyzers/ 各規則頁。
- VSTHRD:https://microsoft.github.io/vs-threading/analyzers/index.html 。
- EF:https://github.com/dotnet/efcore/blob/main/src/EFCore.Analyzers/AnalyzerReleases.Shipped.md 。

**提醒**:SDK 內建規則裡跟業務誤用最相關的幾條,預設不是不啟用就是建議等級。官方原句:「In the default analysis mode (`Default`), only a small number of rules are enabled as build warnings.」( https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/overview )。走告警型錄時要在分析器配方裡寫明升哪幾條。

## 5. 排序建議

排序依據,照這個先後:
1. 兩邊都是合法的業務選擇(入場尺)。
2. 純語法可換、照簽章推編得過、成員名夠專屬。
3. 業務常見度(高票 SO 題、官方專門警語、Stryker 已收)。
4. 測試分得出(不看時區、不掛住、不必併發)。
5. 不撞舊否決;撞到的排後、標要人裁。

前 15 項見開頭摘要,各自理由:

| 順位 | 項目 | 理由 |
|---|---|---|
| 1 | 主表 10 | 成員名專屬 `TimeSpan`,官方專門寫差別,計費與逾時都會用 |
| 2 | 主表 44 | 每個專案都有;Kotlin 已有同一列 |
| 3 | 主表 8 | 餘額、庫存核心;要三個排除 |
| 4 | 主表 2 | 現有捨入列的反方向缺口;D-15 可互指 |
| 5 | 主表 37 | 跟 CS-41、42 同題,規則只差型別名 |
| 6 | 主表 17 + Q9 | Stryker、Sonar、EF 官方分頁頁三方都點名 |
| 7 | 主表 47 | 列舉成員互換是現成形狀;吃掉 0 是對外介面常見事故 |
| 8 | 主表 40 | 同上形狀;匯入解析常用 |
| 9 | 主表 1 | 跟 CS-45、46 同族;只在負數有差,正好逼出退款測試 |
| 10 | 主表 18 | 跟 CS-19~22 同形 |
| 11 | 主表 12 | 時間類裡少數不撞「緩收」理由的 |
| 12 | 主表 9 | 報表對帳常用;空集合行為可多問一題 |
| 13 | Q13 | 一題同時問到需求與索引 |
| 14 | Q2 | SQL 變異研究的頭號運算子;「整個呼叫拿掉」是現成錨點 |
| 15 | 主表 54 | SO 3703 票;鄰近舊否決,先請人裁 |

排不進前 15 但值得記:
- **先擴規則認帶泛型引數的方法名**,主表 21、45、58 才收得進來。
- 主表 13、19、20、27、39、43、48、49、56、Q1、Q12:形狀現成,常見度或可殺度低一階。
- 主表 31 與 Q1:計劃已有 REVISIT 2027-03-05,照原排程走硬門。

## 6. 沒查到、沒把握的

- Tuya 2007 原文沒讀到。
- 編得過都沒實測。
- 常見度沒有量化。
- **想得到但沒找到夠格出處、沒列入的**:`TimeSpan.FromMinutes↔FromSeconds`、`Math.Abs` 拿掉、`GetSection↔GetRequiredSection`、`Enum.TryParse` 收數值字串。
- .NET 10 左連接運算子、EF「沒排序取第一筆」警告事件:沒查到原句。
- ast-grep 有沒有 SQL 語法:沒查。
- Sonar 只核標題沒實跑;VSTHRD 預設狀態沒逐條核。
- Dapper 交易引數那條只有搜尋摘要。

## 7. 效能決策要用的資料(獨立一節,不算候選數)

對應使用者三句話:要判斷表的量級、要知道實際流量、現在沒有正式環境資料,想先用假的把功能打底、之後再校正。

**結論:做得到,而且三家資料庫都有「不碰資料、只拿統計」的官方管道。** 最佳化器選計畫靠的是統計(筆數、欄位分布),不是資料本身。所以可以先手寫一份「量級與流量假設」,把統計灌進空的資料庫讓它照假設選計畫;之後正式環境用唯讀權限匯出真的統計來換掉假設。PostgreSQL 18 與 MySQL 官方都明寫統計可以手動寫入;SQL Server 用結構複本。

### 7.1 用唯讀權限匯出筆數、索引使用、欄位分布

| 資料庫 | 表筆數 | 索引使用 | 欄位分布 | 權限 | 來源 |
|---|---|---|---|---|---|
| SQL Server | `sys.dm_db_partition_stats` 的 `row_count`(「The approximate number of rows in the partition.」) | `sys.dm_db_index_usage_stats`(「Returns counts of different types of index operations and the time each type of operation was last performed.」)。注意:「The counters are initialized to empty whenever the database engine is started.」 | `sys.dm_db_stats_histogram`(「Returns the statistics histogram for the specified database object…」) | 前兩者要 `VIEW DATABASE STATE`(新版 `VIEW DATABASE PERFORMANCE STATE`);直方圖要對統計欄位有 SELECT 權限或更高角色 | https://learn.microsoft.com/en-us/sql/relational-databases/system-dynamic-management-views/sys-dm-db-partition-stats-transact-sql ; https://learn.microsoft.com/en-us/sql/relational-databases/system-dynamic-management-views/sys-dm-db-index-usage-stats-transact-sql ; https://learn.microsoft.com/en-us/sql/relational-databases/system-dynamic-management-views/sys-dm-db-stats-histogram-transact-sql |
| PostgreSQL | `pg_class.reltuples`(「This is only an estimate used by the planner.」;沒分析過是 -1);`pg_stat_user_tables` 的 `n_live_tup`(「Estimated number of live rows」) | `pg_stat_user_indexes` 的 `idx_scan`(「Number of index scans initiated on this index」) | `pg_stats` 檢視(「provides access to the information stored in the pg_statistic catalog」),含 `most_common_vals`、`n_distinct` | 預設角色 `pg_monitor`(「allows reading/executing various monitoring views and functions」,含 `pg_read_all_stats`) | https://www.postgresql.org/docs/current/catalog-pg-class.html ; https://www.postgresql.org/docs/current/monitoring-stats.html ; https://www.postgresql.org/docs/current/view-pg-stats.html ; https://www.postgresql.org/docs/current/predefined-roles.html |
| MySQL | `information_schema.TABLES` 的 `TABLE_ROWS`。InnoDB 是估計值,手冊說可能與實際差到 40% 到 50%(只讀到搜尋摘要)。另有 `mysql.innodb_table_stats`、`mysql.innodb_index_stats` | `performance_schema.table_io_waits_summary_by_index_usage`;`sys.schema_unused_indexes`(「These views display indexes for which there are no events, which indicates that they are not being used.」「most useful when the server has been up and processing long enough that its workload is representative」) | `column_statistics` 資料字典表(「stores histogram statistics about column values」,用 `ANALYZE TABLE` 管理) | 各檢視要什麼權限這次沒逐一查到 | https://dev.mysql.com/doc/refman/8.4/en/information-schema-tables-table.html ;鏡像 https://docs.oracle.com/cd/E17952_01/mysql-8.4-en/innodb-persistent-stats.html 、 `…/sys-schema-unused-indexes.html` 、 `…/optimizer-statistics.html` 、 `…/performance-schema-table-wait-summary-tables.html` (dev.mysql.com 直接抓回 403,原句取自甲骨文鏡像站同一份手冊) |

**個資注意**:直方圖與常見值清單(`most_common_vals`、SQL Server 直方圖的邊界值)裡面是真實的欄位值,可能就是姓名、電話、信箱。只匯筆數與索引使用是安全的;匯欄位分布要先挑欄位或遮罩。

### 7.2 只含結構與統計、不含資料的複本

- **SQL Server:`DBCC CLONEDATABASE`**
  - 官方:「Generates a schema-only, read-only copy of a database by using DBCC CLONEDATABASE in order to investigate performance issues related to the query optimizer.」
  - 選項:`NO_STATISTICS`、`NO_QUERYSTORE`、`VERIFY_CLONEDB`、`BACKUP_CLONEDB`。預設會帶統計與 Query Store。
  - 限制:「A clone of a database generated with DBCC CLONEDATABASE is only intended for troubleshooting and diagnostic purposes.」「Any other use of a clone database isn't supported.」
  - 權限:「Requires membership in the sysadmin fixed server role.」所以不是唯讀帳號做得到的,要請 DBA 做。
  - 個資:官方另有一頁〈Understanding data security in cloned databases〉,這次沒抓到內文。理由同 7.1(統計裡有真實值),交出複本前要過個資審。
  - 來源:https://learn.microsoft.com/en-us/sql/t-sql/database-console-commands/dbcc-clonedatabase-transact-sql
- **PostgreSQL:18 版起官方支援**
  - `pg_dump --statistics-only`:「Dump only the statistics, not the schema (data definitions) or data.」18 版發行說明:「Add pg_dump, pg_dumpall, and pg_restore options --statistics-only, --no-statistics, --no-data, and --no-schema」。
  - 函式:「Add functions to modify per-relation and per-column optimizer statistics」「pg_restore_relation_stats(), pg_restore_attribute_stats(), pg_clear_relation_stats(), and pg_clear_attribute_stats()」。說明:「Ordinarily, these statistics are collected automatically…However, it is useful after a restore to enable the optimizer to choose better plans if ANALYZE has not been run yet.」要有表的 `MAINTAIN` 權限或是資料庫擁有者。
  - 做法:`pg_dump --schema-only` 加 `--statistics-only` 兩份,還原到空庫。
  - 17 版以前官方沒有對應,有沒有擴充套件這次沒查。
  - 來源:https://www.postgresql.org/docs/current/app-pgdump.html ; https://www.postgresql.org/docs/current/functions-admin.html ; https://www.postgresql.org/docs/release/18.0/
- **MySQL**
  - 沒查到跟 `CLONEDATABASE` 對等的單一指令。
  - 但官方明寫統計表可以手改:「The innodb_table_stats and innodb_index_stats tables can be updated manually, which makes it possible to force a specific query optimization plan or test alternative plans without modifying the database. If you manually update statistics, use the FLUSH TABLE tbl_name statement to load the updated statistics.」
  - 所以「只倒結構 + 複製這兩張統計表」湊得出來,直方圖怎麼搬沒查到。
  - 來源:https://docs.oracle.com/cd/E17952_01/mysql-8.4-en/innodb-persistent-stats.html

### 7.3 假設性索引

- **PostgreSQL:HypoPG**。「A hypothetical -- or virtual -- index is an index that doesn't really exist, and thus doesn't cost CPU, disk or any resource to create. They're useful to know if specific indexes can increase performance for problematic queries, since you can know if PostgreSQL will use these indexes or not without having to spend resources to create them.」只在自己那條連線有效,搭配 `EXPLAIN` 用。 https://github.com/HypoPG/hypopg
- **MySQL**:沒有假設性索引;有反方向的隱形索引:「Invisible indexes make it possible to test the effect of removing an index on query performance, without making a destructive change」。 https://docs.oracle.com/cd/E17952_01/mysql-8.4-en/invisible-indexes.html
- **SQL Server**:官方文件化的假設性索引做法這次沒查到。

### 7.4 查詢排行與流量統計

| 資料庫 | 來源 | 內容 | 注意 | 來源網址 |
|---|---|---|---|---|
| SQL Server | Query Store(`sys.query_store_query`、`sys.query_store_plan`、`sys.query_store_runtime_stats`) | 「Query Store automatically captures a history of queries, plans, and runtime statistics, and retains these for your review.」 | `CLONEDATABASE` 預設會一起帶走 | https://learn.microsoft.com/en-us/sql/relational-databases/performance/monitoring-performance-by-using-the-query-store |
| PostgreSQL | `pg_stat_statements` | 「provides a means for tracking planning and execution statistics of all SQL statements executed by a server.」每條正規化查詢的 `calls`(「Number of times the statement was executed」)、時間、列數 | 要加進 `shared_preload_libraries`(要重啟) | https://www.postgresql.org/docs/current/pgstatstatements.html |
| MySQL | `performance_schema.events_statements_summary_by_digest` | 依正規化後的語句摘要(`DIGEST_TEXT`)彙總 | — | https://docs.oracle.com/cd/E17952_01/mysql-8.4-en/performance-schema-statement-summary-tables.html |

匯出格式:三者都是系統檢視,用一條 SELECT 倒成 CSV 或 JSON 即可。有沒有業界通用的交換格式,沒查到。

「流量」在這裡就是每條查詢的呼叫次數乘上每次耗時。有了它才知道哪條查詢值得最佳化:一天跑一次的報表整表掃描可能沒關係,每秒跑一百次的就不行。

### 7.5 沒有正式資料時,怎麼先打底、之後校正

- **合成資料**:
  - Bogus:「Bogus is a simple fake data generator for .NET languages」「will help you load databases, UI and apps with fake data for your testing needs」。 https://github.com/bchavez/Bogus
  - 依量級灌資料的官方先例是 pgbench 的倍率:「At the default "scale factor" of 1, the tables initially contain this many rows」(`pgbench_accounts` 100000)。 https://www.postgresql.org/docs/current/pgbench.html
- **不灌資料、直接寫統計假設**:7.2 的 PostgreSQL 18 函式與 MySQL 手改統計表,官方都明寫可以這樣做。這比灌一億筆假資料快得多,而且計畫斷言(P5)就有意義了。
- **宣告式的「表量級與流量假設檔」**:**沒查到現成的業界標準或工具叫這個**。最接近的零件是上面兩項加上查詢次數斷言。這塊是要自己拼的。
- **「查詢預算」**:沒查到 EF Core 官方有這個概念。查到兩個小套件在做「每個請求最多幾條查詢」的斷言(KiwiQuery.EFCore、QueryGuard.AspNetCore.Testing,見 P1),名稱裡沒用 budget 這個字;Rails 那邊 GitLab 的規矩「merge requests should not increase query counts」是同一個意思。
- **事後校正**:
  - 正式環境用唯讀角色照 7.1、7.4 匯出真的筆數與查詢排行,跟假設檔逐表逐查詢比,差一個數量級以上的列出來改。
  - PostgreSQL 18 可以直接把正式的統計倒進開發庫(`--statistics-only`)。
  - 這套「比對與改寫」流程本身有沒有先例,沒查到,是推論。

**對 Lumos 的落點(建議,不是查到的先例)**:
1. 專案宣告一份假設檔:每張表的量級區間、每個端點的頻率級距。
2. 工具照假設把統計寫進測試資料庫(PostgreSQL 18、MySQL 可行;SQL Server 要另想辦法,沒查到官方的手寫統計管道)。
3. 查詢次數斷言加 `EXPLAIN` 節點斷言當閘。
4. 假設檔每列帶來源欄(「人工假設」或「某日正式匯出」),正式資料到手後整批換來源。

這跟圖譜裡 FACT 行要帶 `[來源:]` 與 `[confirmed:]` 是同一個紀律。

### 7.6 把正式環境查詢統計餵回開發期工具的先例

- **Dexter**(PostgreSQL):「The automatic indexer for Postgres」。「Dexter needs a connection to your database and a source of queries (like pg_stat_statements) to process.」它讀查詢統計或慢查詢記錄,用 HypoPG 試假設性索引,再建議或直接建索引。這是「正式流量 → 假設性索引 → 建議」的完整先例。 https://github.com/ankane/dexter
- **SQL Server 自動調校**:「Automatic plan correction identifies problematic query execution plans…and fixes query execution plan-related performance problems by forcing the last known good plan before the regression occurred.」靠 Query Store 的歷史。這是在正式環境內閉環,不是餵回開發期。 https://learn.microsoft.com/en-us/sql/relational-databases/automatic-tuning/automatic-tuning
- **把正式統計餵回「寫程式當下」或「AI 決策」的工具**:沒查到。pganalyze 這類商用服務有沒有做,這次沒查。
