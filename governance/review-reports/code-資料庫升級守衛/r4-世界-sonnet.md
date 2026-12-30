severity: major

發現兩條:W1(major)是正當的 `git revert` 被誤擋,W2(minor)是一種退回手法被放過。四題裡其餘與本次修補相關的部分,沒有查到跟官方行為衝突。沒跑 dotnet,所以 C# 端的行為只靠規格和原始碼推得。

## 四題回答

**1. PDB 的 Document 什麼時候是空的**
- 官方規格寫的是:`MethodDebugInformation.Document` 為「所有序列點所在的單一文件」,方法沒有序列點或跨多份文件時為 0。跨多份文件時,文件改記在序列點資料裡。來源:https://raw.githubusercontent.com/dotnet/runtime/main/docs/design/specs/PortablePdb-Metadata.md
- 抽象、extern 方法沒有序列點。跨多份文件要靠 `#line` 指示詞,EF 產生的檔不會這樣寫。
- 建構子不在 `GetMethods` 的結果裡。
- 依我的既有知識,空的 `Up(){}` 仍會在大括號上有序列點。這點沒有用 dotnet 驗證。
- 所以常見寫法下,本體(`Up`/`Down`)、`.Designer.cs`(`BuildTargetModel`)、快照(`BuildModel`)都讀得到位置,跟我們的做法合。
- 另外查了拿掉 `using` 之後的讀取器生命週期:`MetadataReader` 會持有它的 provider(`memoryOwner: this`),沒有提早回收的問題。來源:https://github.com/dotnet/runtime/blob/v9.0.0/src/libraries/System.Reflection.Metadata/src/System/Reflection/Metadata/MetadataReaderProvider.cs

**2. `IMigrationsAssembly.Migrations` 的規則(EF 8、9、10)**
- 只取可建構的 `Migration` 子類別,`DbContext` 型別要完全相等,依編號排序。
- 沒有 `[Migration]` 編號的只記警告、略過。同編號兩支會讓 `SortedList.Add` 丟例外,讀取器會回報 error,守衛判不出而擋下。
- 組件依序取 `MigrationsAssembly` 名稱、(EF 10 起)組件物件、資料庫物件所在組件。
- EF 10 改成 `GetCustomAttribute<DbContextAttribute>(inherit: false)`。讀取器第 24 行的 `contextOf` 仍含繼承,這一行不是本次改的(與這次修補無關)。`every` 直接用官方清單,跟官方合。
- 來源:https://github.com/dotnet/efcore/blob/v10.0.0/src/EFCore.Relational/Migrations/Internal/MigrationsAssembly.cs(v8.0.0、v9.0.0 同路徑)

**3. 退回升級檔的官方做法**
- `migrations remove` 只移除最後一支,會改寫快照。套用到共用資料庫的不要刪,改加修正用的升級檔。來源:https://learn.microsoft.com/en-us/ef/core/managing-schemas/migrations/managing
- squash 是刪掉整個 Migrations 資料夾再產一支新的。新的那支會被當成新增,能通過。手寫內容遺失這件事守衛不查。
- 多人分支衝突,官方要求先移除自己那支、合併、再重產,結果是一支新升級檔加快照,能通過。來源:https://learn.microsoft.com/en-us/ef/core/managing-schemas/migrations/teams
- 快照裡帶 `ProductVersion`。升級 EF 套件後再 `remove`,重寫出的快照可能跟舊版不是一字不差而被擋。從 git 還原舊快照即可解,計劃也寫明要一字不差,所以不列發現。這一點沒有實測。
- 誤擋與放過各一種,見 W1、W2。

**4. 多資料庫、多資料庫物件的寫法**
- 官方兩種做法:每種資料庫一個衍生的 context 類別配 `--output-dir`;或同一個 context 拆成多個升級檔專案。
- 兩種做法的快照檔路徑都不同,同一組件裡同一個 context 本來就不能放兩組。用快照檔路徑配組跟官方合。
- 來源:https://learn.microsoft.com/en-us/ef/core/managing-schemas/migrations/providers

## 發現

### W1 唯一一支升級檔的正當 `git revert`,只要主線後來改過同一支 C# 檔就被擋

severity: major

blocking: 是

引句:「lost = lost_snapshots(self.host, self.now, self.was, lambda snap: any(self.host.alike(c, self.tip, code) for c in self.host.past(snap, self.tip, self.start)))」

file: `scripts/ef_guard.py:506`
file: `scripts/lumos:75196`

依據: repro: 臨時 git repo 配真的 `_EfgHost`、`Version`、`lost_snapshots`(python3.14,沒跑 dotnet)

```
changed ['Customer.cs', 'Migrations/1_Init.Designer.cs', 'Migrations/1_Init.cs', 'Migrations/ShopDbModelSnapshot.cs', 'ShopDb.cs']
alike [('ca4b29a', [('Customer.cs', True), ('Migrations/1_Init.Designer.cs', True), ('Migrations/1_Init.cs', True), ('Migrations/ShopDbModelSnapshot.cs', True), ('ShopDb.cs', False)])]
lost {'ShopDb': True}
```

1. 某個提交加了第一支升級檔,同時在 `ShopDb.cs` 加了 `DbSet`。
2. 之後另一個提交在 `ShopDb.cs` 加了一個無關的方法,已經在主線上。
3. 單獨 `git revert` 第 1 步那個提交,沒有衝突,推送內容只有這次還原。
4. `alike` 比的是整支檔。`ShopDb.cs` 因為第 2 步的修改,跟「加升級檔之前」那版不一樣,結果擋下。
5. 訊息叫人「單獨推那個還原,不要跟別的程式改動一起推」,但這次本來就是單獨推的。剩下的出路只有略過或改設定。

違反條款 S19「把主線上的升級檔提交還原,只提醒」。`DbContext`、`Program.cs` 這類檔後來又改過很常見。應改成比這次還原的差異,而不是比整支檔的內容。

歸因:有證據的修復回歸。修前 ec0c43c 是 `first = not tip.ids(n) and base.ids(n).total() == 1`,同一輸入會放行;898fde5 加了 `undone` 條件。

### W2 `migrations remove` 保留模型改動、只推移除:仍當成「回到還沒用升級檔」放行

severity: minor

blocking: 否

引句:「first = not tip.ids(n) and base.ids(n).total() == 1 and any(undone(s.path) for s in base.snapshots if s.context == n)」

file: `scripts/ef_guard.py:414`

依據: https://learn.microsoft.com/en-us/ef/core/managing-schemas/migrations/managing(`remove` 之後可以再改模型、重新產生,模型改動保留著)

1. 第一支升級檔和對應的實體類別改動都已在主線上。
2. 執行 `dotnet ef migrations remove`,打算重產,但忘了重產就推送。
3. 這次改到的 C# 檔只有升級檔和快照,都跟「加之前」一樣(不存在),所以 `alike` 為真。
4. 沒被這次推送碰到的實體類別不在比對範圍內,即使模型已經跟加升級檔之前不同,也只出提醒。之後沒有升級檔,守衛不再查欠的操作。

這一條是照程式推得,沒有另外重現。

歸因:有證據的原有漏查。修前 ec0c43c 同樣放行,本次只收緊了一部分。

總結:最高等級 major
