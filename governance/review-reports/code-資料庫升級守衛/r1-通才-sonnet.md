severity: major
**結論:有 3 條 major。** 其中兩條會把正當操作擋死,雲端沒有單次略過可用;第三條讓「要你點頭才跑專案程式」這道守衛在建起點版時失效。

重現用的是假 host 加假 `ask` 的小 Python 片段,沒跑 dotnet、test_lumos 或任何閘。臨時目錄已刪,repo 沒動。

---

**G1**
severity: major
blocking: 是
引句:「        self._judge_snapshots([s for s in alone if s.context not in changed], now, base)」
file: `scripts/ef_guard.py:435`
依據: repro: 假 host;起點有 001、002 兩支升級檔,被推版刪掉 002、快照退回 v1(即 git revert)

```
case2 [('', 'ShopDb 的模型快照改了,卻沒有新的升級檔(多半是升級檔產了又被刪掉,快照沒退回去)')]
```

1. 主線上有人合了一支加欄位的升級檔,事後 `git revert` 那個提交,升級檔、模型、快照一起退回。
2. 快照有改、沒有新升級檔、沒有舊升級檔的操作變了,於是跟起點版比資料表定義。兩版一定不同,所以被擋。
3. 快照其實已經正確退回,訊息卻叫人「先把快照還原」。這類發現沒有逐筆放行。雲端只能另開合併請求把閘關掉,急著回退時特別糟。
4. 這跟計劃〈不做〉的「刪掉已上主線的升級檔不查」直接衝突。

修的方向:起點有、現在沒有的升級檔屬於這個資料庫物件時,改成提醒。也可以比「快照是否等於剩下的升級檔」。

**G2**
severity: major
blocking: 是
引句:「    gone = sorted(n for n in was if now[n] < was[n])」
file: `scripts/ef_guard.py:309`
依據: repro: 同一個 `ShopDb` 有 Sql 與 Pg 兩組升級檔,被推版整組刪掉 Pg

```
case1 needed= False ['ShopDb 的模型快照(ModelSnapshot.cs)不見了,可是 ShopDb 還在用']
```

1. 專案不再支援第二種資料庫,把 `Migrations/Pg/` 整個拿掉。快照數從 2 變 1,類別還在,於是被擋。
2. 計數用的是類別短名。兩個模組各有一個 `AppDbContext`、整個拿掉其中一個模組時,走的是同一段,一樣被擋。
3. 要「把快照檔加回來」才過得了,沒有放行路徑。`needed()` 回 False,其他檢查也一併不跑。
4. 計劃寫的是「起點有快照、**現在沒有**」才擋,這裡是還有一份。

修的方向:只在該資料庫物件的快照歸零時擋,或按(context, 命名空間)比,並讓整組升級檔一起消失的情形只提醒。

**G3**
severity: major
blocking: 是
引句:「            use = use or [pick_startup(self.host, self.was)[0]]」
file: `scripts/ef_guard.py:477`
依據: repro: 起點版 `Program.cs` 沒有建主機呼叫,被推版才加上;起點版有欠操作的比較需求

```
case3 (rev, entry, builds_host)= [('t', 'Shop.csproj', True), ('s', 'Shop.csproj', True)] | pick_startup(start)= False
```

1. `_base` 呼叫 `self._answers(self.start, use, …)` 時沒傳 `builds_host`,預設是 True。這一行又把 `pick_startup` 算出的旗標用 `[0]` 丟掉。
2. 最常走到的路徑是 `use` 直接取自 `entries`,那個旗標只驗過被推版的程式。
3. 具體情境:起點版是一支帶 Hosting 套件、不建主機、直接做事的主控台程式(清資料、寄信),這次推送把它改成 `WebApplication.CreateBuilder`,同時改到模型。建起點版時 EF Core 會用推送者的環境變數把舊程式整支跑完,沒有問人。
4. S10 的測試只驗被推版,拿掉或不傳起點的旗標,測試照綠。

修的方向:起點版也算一次 `builds_host`;算出 False 就不建起點版,全部當成新的。

**G4**
severity: minor
blocking: 否
引句:「    return Entry(found[0], "", ()), not runs or any(_BUILDER.search(t) for t in host.read(tip.rev, mine).values())」
file: `scripts/ef_guard.py:183`
依據: file: `scripts/ef_guard.py:31`

1. 搜尋前沒有去掉註解。註解掉的 `// var b = Host.CreateDefaultBuilder(args);` 也算「有建主機」。
2. 樣式 `Create\w*Builder` 比計劃列的四個名字寬。`factory.CreateConnectionStringBuilder()`、`CreateCommandBuilder()` 這類呼叫也算。
3. 兩種情形下,一支沒建主機的主控台程式都會被整支執行。
4. 修法:先用 `_COMMENT` 清掉註解,樣式收成計劃列的四個名字。未跑重現,由正規式逐字判讀。

**G5**
severity: minor
blocking: 否
引句:「        base, mark, ctx = _BASE.search(m[3]), _MARK.search(head), _CONTEXT.search(head)」
file: `scripts/ef_guard.py:69`
依據: repro: `sources()` 餵兩段程式

```
case4 [('A.Runner', True, '')]
case4 [('A.SqlBase', True, '')]
```

1. `class Runner<T> where T : Migration` 的泛型條件,以及非 abstract 的共用基底 `class SqlBase : Migration`,都被當成「沒有編號標記的升級檔」。前提是那支檔提到 EntityFrameworkCore。
2. 新增這種檔就被擋,訊息叫人「刪掉它重產」,而且沒有放行。
3. 修法:比對基底前切掉 `where` 之後的部分;被別的升級類別繼承的類別不算 orphan。

**G6**
severity: minor
blocking: 否
引句:「        tables = snapshot is null ? [] : differ.GetDifferences(null, snapshot).Select(o => Detail(o, values: false)).Order(StringComparer.Ordinal).ToList(),」
file: `scripts/templates/ef-guard-reader.cs.txt:104`
依據: rule:Projects/資料庫升級守衛_計劃#S19

1. 只改 `HasData` 的值,產了升級檔又刪掉、快照沒退。
2. `owed` 是空的,因為快照已是新值。兩版的 `tables` 不含種子值,所以相同,於是放行。正式資料庫永遠收不到這次改值。
3. 計劃〈不做〉只承認「起點已欠種子資料」那一種,沒涵蓋這種。未能重現(需要 dotnet)。

**G7**
severity: minor
blocking: 否
引句:「        .Prepend(Full(u.Schema, u.Table)).Append($"{u.Columns[column]}={u.Values[row, column]}"));」
file: `scripts/templates/ef-guard-reader.cs.txt:166`
依據: file: `scripts/templates/ef-guard-reader.cs.txt:166`

1. `byte[]` 或陣列值的字串化結果只是型別名(`System.Byte[]`)。
2. 同一張表、同一筆、同一欄有官方算出的種子改值時,手改成別的位元組仍被判成「官方有算出」,不要求說明。
3. 同一個檔的 `Detail` 有逐元素展開的 `Dump`,這裡該用同一套。未能重現。

**G8**
severity: minor
blocking: 否
引句:「            mine = next(c["tables"] for c in now.good.values() if c["snapshot"] == s.name)」
file: `scripts/ef_guard.py:504`
依據: file: `scripts/ef_guard.py:474`

1. `_account` 放過屬於「跳過」(非關聯式)資料庫物件的快照,這種快照不在 `now.good` 裡。
2. 情境:啟動程式在 Development 環境改用 InMemory,而這次只改了該物件的快照。
3. `next()` 丟 `StopIteration`,畫面只剩「lumos 內部錯誤(StopIteration)」,看不出原因。仍然會擋。未能重現。

---

**pitfalls manifest**
- `scripts/ef_guard.py:255`:誤報。`誤報: E19ab8421e987 理由:用 with 開結果檔,而且有讀取上限`
- `scripts/lumos:74615`:誤報。`誤報: E5fdddf0fa901 理由:_tail 用 with 開檔,只讀最後一段`
- 棧別題(E876b46d7022a 等 5 筆):沒有對應到額外的發現。外呼走 `_lint_spawn`、`_lint_wait`,有截止時間與畫面大小上限。

**固定席筆記**:這次沒附節點(鏡頭計算超時),沒有要逐條判的合約。

總結:最高等級 major(G1、G2、G3)
