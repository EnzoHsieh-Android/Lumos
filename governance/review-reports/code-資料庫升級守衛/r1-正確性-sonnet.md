severity: major
**正確性席 r1(正確性-sonnet)**

我跑的是小型 Python 片段,匯入 `scripts/ef_guard.py`,配假的 host,`ask` 用假資料頂替。C# 讀取器沒有執行(沒跑 dotnet),只靠讀碼和我對 EF Core 公開介面的了解。實驗目錄 `/tmp/lumos-seat-work/code-資料庫升級守衛/正確性-sonnet` 已刪,repo 沒有改動。

## 發現

### C1 有升級檔的資料庫物件被判成「非關聯式」就整個跳過,忘了產升級檔會放行
severity: major
blocking: 是
引句:「if (!db.Database.IsRelational()) return new { name = context.FullName, skipped = "不是關聯式資料庫" };」
file: `scripts/ef_guard.py:468`
依據: repro: python3.14 匯入 ef_guard;起點與被推版都有 ShopDb 的快照和一支升級檔,被推版只改 `ShopDb.cs`;假的 `ask` 回 `skipped`;跑 `Check.needed()` 再跑 `run()`
```
needed True
found [] read 0 notes ['Shop.ShopDb 不是關聯式資料庫,跳過']
```
- **輸入**:啟動程式寫 `if (env.IsDevelopment()) options.UseInMemoryDatabase(...)`,其他環境用 SQL Server。讀取器固定用 Development 執行。
- **走法**:`IsRelational()` 回 false,讀取器回 `skipped`。`_account` 的快照對帳用 `s.context not in map(_short, now.skipped)` 把這份快照排除掉。這次沒改升級檔,所以升級檔那邊也沒有東西可對。
- **結果**:模型加了欄位卻沒產升級檔,離開碼 0。
- **判斷**:這個資料庫物件明明有升級檔和快照,不可能是文件型資料庫。讀不到它應算判不出,不是跳過。
- **相關**:同一情境若快照檔有改(落進 `alone`),`_judge_snapshots` 的 `next(...)` 找不到對應項,會丟 `StopIteration`,畫面只剩「lumos 內部錯誤」。這一點是讀碼推得,未能重現。

### C2 兩個組件裡有同名的升級檔類別,第二份的操作完全不看
severity: major
blocking: 是
引句:「self.migrations.setdefault(m["cls"], (name, m))」
file: `scripts/ef_guard.py:283`
依據: repro: python3.14 匯入 ef_guard;假的 `ask` 回兩個資料庫物件 `A.Db`、`B.Db`,各有一支 `cls="Shop.Migrations.Init"`,只有 B 那支帶 `DropColumn`(loses=True);呼叫 `explain(Answers(...), {"Shop.Migrations.Init"}, None, …)`
```
([], [], set())
```
- **輸入**:兩個升級檔組件(兩個模組,或兩種資料庫各一個專案)用同一個命名空間,類別同名,例如都叫 `Shop.Migrations.Init`。
- **走法**:`Answers.migrations` 只用類別全名當鍵,`setdefault` 只留第一份。`_account` 的 `s.name not in now.migrations` 因為同名而判定「看得到」。`Version.ids` 也用同一個鍵。
- **結果**:第二份裡的刪欄沒有任何發現,推送放行。
- **修向**:鍵要帶資料庫物件,同名的每一份都要判。

### C3 拿掉第二種資料庫(或同短名的另一個資料庫物件)會被擋,而且沒有正當出路
severity: major
blocking: 是
引句:「gone = sorted(n for n in was if now[n] < was[n])」
file: `scripts/ef_guard.py:309`
依據: repro: python3.14 匯入 ef_guard;起點有 `Sql/` 和 `Pg/` 兩份 `ShopDbModelSnapshot`,被推版刪掉 `Pg/`;跑 `Check.needed()`
```
False ['ShopDb 的模型快照(ModelSnapshot.cs)不見了,可是 ShopDb 還在用']
```
- **輸入**:專案不再支援 PostgreSQL,刪掉那一組升級檔和快照,`ShopDb` 類別照常存在。另一種情況是 `Sales.AppDbContext` 和 `Billing.AppDbContext` 並存,整個拿掉 Billing。
- **走法**:計數用資料庫物件短名,2 變 1。`git grep class ShopDb` 找得到,於是歸進 `alive`。
- **結果**:這條發現沒有指紋,不能放行。提示叫人「把快照檔加回來」,正確的改動過不了。本機只能整道略過,雲端沒有略過。

### C4 「有沒有建服務主機」的判斷太寬,不相干的呼叫或註解也算數
severity: minor
blocking: 否
引句:「_BUILDER = re.compile(r"\bCreate\w*Builder\s*[(<]|\bnew\s+(?:Web)?HostBuilder\b")」
file: `scripts/ef_guard.py:31`
依據: repro: python3.14 `ef_guard._BUILDER.search(...)` 三個字串
```
True var b = factory.CreateCommandBuilder();
True // 這支沒有呼叫 CreateBuilder(args)
True DbConnectionStringBuilder x = f.CreateConnectionStringBuilder();
```
- **輸入**:帶主機套件的主控台程式,沒有建主機,但用了 `CreateConnectionStringBuilder()`,設定沒寫 `projects`。
- **結果**:`builds_host=True`,EF Core 為了找資料庫物件把整支 `Main` 跑完。這正是 S10 要先經人點頭的情況。
- **對照**:計劃範圍 4 只列了四個呼叫名稱,程式比它寬,而且比對前沒有去掉註解。

### C5 只改種子資料、升級檔又被刪掉時,快照比對看不出來
severity: minor
blocking: 否
引句:「tables = snapshot is null ? [] : differ.GetDifferences(null, snapshot).Select(o => Detail(o, values: false))」
file: `scripts/templates/ef-guard-reader.cs.txt:104`
依據: file: `scripts/templates/ef-guard-reader.cs.txt:180`
- **輸入**:改 `HasData` 裡的某個值並產升級檔,之後刪掉升級檔,快照留著新值。
- **走法**:快照和模型一致,所以沒有欠的操作。兩版的 `tables` 都丟掉了 `Values` 和 `KeyValues`,內容相同,`_judge_snapshots` 放行。
- **結果**:正式資料庫永遠拿不到新的種子資料,與 S19 不符。
- **理由**:快照裡的值是寫死的字面值,「現在時間、亂數每次不同」的顧慮只適用於欠的操作那一側。
- **限制**:C# 端未能重現,所以降一級。

### C6 泛型限制 `where T : Migration` 被當成缺編號標記的升級檔
severity: minor
blocking: 否
引句:「base, mark, ctx = _BASE.search(m[3]), _MARK.search(head), _CONTEXT.search(head)」
file: `scripts/ef_guard.py:69`
依據: repro: python3.14 `ef_guard.sources("R.cs", "using Microsoft.EntityFrameworkCore;\nnamespace S;\npublic class Runner<T> where T : Migration { }\n")`
```
[Source(path='R.cs', name='S.Runner', context='', id='', base=True, snapshot=False)]
```
- **結果**:新增這種輔助類別會進 `orphans`,被擋下並叫人「刪掉它」,沒有放行路徑。

## pitfalls manifest 與證據
誤報: E19ab8421e987, E5fdddf0fa901 理由:兩處的 `open` 都在 `with` 裡(`ef_guard.py:255` 的 `out.open("rb")`,以及 `_EfgHost._tail`)。

棧別題 Efd5da2dd1c6e、E876b46d7022a、Ef346573f6e5f、Eec3e726527a6、Ec13ee3166176 是泛用提問,沒有指到位置。就我讀過的部分,外呼有共用截止時間,結果檔和畫面輸出都有大小上限,沒有另外的發現。

## 其他鏡頭
- **圖譜固定席**:這次沒附固定席節點,不逐條答。
- **角色卡 be-api-compat / be-authz**:這份 diff 沒有新增或改動任何端點,不適用。

總結:最高等級 major(C1、C2、C3 阻擋;C4–C6 不阻擋)
