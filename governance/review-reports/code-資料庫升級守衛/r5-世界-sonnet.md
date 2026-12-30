severity: major

## 四題回答

### 1. EF Core 8、9、10 怎麼比

- **官方 `migrations remove` 的比法**:先把最後一支的 TargetModel 與快照各過一次 `SnapshotModelProcessor`,再用 `HasDifferences` 直接比兩個模型。相同才刪掉最後一支。不同就當「升級檔被手動刪過」,一支都不刪,只用最後一支的模型重寫快照。
  - 來源:https://github.com/dotnet/efcore/blob/release/10.0/src/EFCore.Design/Migrations/Design/MigrationsScaffolder.cs (v8.0.11、v9.0.6 同一套分支)
  - `HasDifferences` 是 `Diff(source, target).Any()`:https://github.com/dotnet/efcore/blob/release/10.0/src/EFCore.Relational/Migrations/Internal/MigrationsModelDiffer.cs
- **我們的比法**:比「從空的到快照」與「從空的到最後一支」兩串操作,排序後逐字比。這比官方嚴,偏向誤擋。
  - 版本註記 `ProductVersion` 是模型註記,不會變成操作。
  - 種子資料會列入比較。排除在升級之外的表,兩邊都不產操作。
  - 我們沒過 `SnapshotModelProcessor`。它的原始碼這次沒抓成功,所以很舊版本產的 Designer 檔會不會因此判錯,未能查證。
  - 這台沒跑 dotnet,操作順序與註記的影響沒有實跑。
- **`has-pending-model-changes`**:比的是快照與現在的程式模型,對應我們的 `owed`,不是 `settled`。
- **結論**:比法本身可以。問題在「相同」之後的結論,官方拿它決定能不能刪最後一支,我們拿它當「快照沒問題」(W1)。

### 2. 最後一支記的模型什麼時候跟快照不同或沒有

官方來源:https://learn.microsoft.com/en-us/ef/core/managing-schemas/migrations/teams

| 情況 | 這道守衛怎樣 |
|---|---|
| 多人分支合併:時間較晚的那支 Designer 不含另一支的改動 | 平常靠③認。快照被改回最後一支時,②會放行(W1) |
| 合併時帶著新升級檔 | 快照算「新的」,不查(舊行為) |
| 手寫升級檔、沒覆寫 `BuildTargetModel` | 記的模型是空的,②不成立,退到③,偏保守 |
| 刪掉 Designer 檔 | 沒有編號標記,由「孤兒升級檔」那條擋 |
| 空的升級檔 | 快照沒變,不查 |
| 排序不是時間順序 | 跟官方一樣照編號排 |
| squash 重整 | 重產的那支 Designer 等於快照,②或「新升級檔」會過 |

### 3. `git merge-tree` 拿來算還原

來源:https://git-scm.com/docs/git-merge-tree 、https://raw.githubusercontent.com/git/git/master/Documentation/RelNotes/2.40.0.adoc

- **跟 `git revert` 的關係**:基底與兩邊的放法跟 revert 相同,一般情況結果一致。
- **離開碼**:0 是乾淨,1 是衝突,其他是跑不起來。我們只認 0,跟官方一致。
- **`--merge-base`**:git 2.40 才有。更舊的版本一律當「不是還原」(W3)。
- **合併提交 `-m 1`**:我用臨時 repo 實跑,`git log -m` 帶路徑仍列得出合併提交,認得到。
- **子模組**:離開碼與子模組指標都有另外檢查,偏保守。
- **合併驅動、換行設定、改名偵測**:官方 merge-tree 頁沒寫,我沒實跑,不下結論。算錯時的方向多半是結果對不上而擋下。

### 4. 常見操作誤擋或安靜放過

- **安靜放過**:合併過的歷史上跑 `migrations remove`(W1)。
- **誤擋**:兩組一起搬資料夾、其中一組同時加升級檔(W2);舊版 git 上的正確還原(W3)。
- **也會擋,但屬計劃寫明的條件**:加第一支升級檔與改模型分成兩個提交、只還原其中一個。

## 發現

### W1 合併過的歷史上,快照被改回「最後一支記的模型」會放行,少掉別的分支的欄位
severity: major
blocking: 是
引句:「if self._settled(mine) or (gone and self._undone(s, mine.values(), was.values())):」
file: `scripts/ef_guard.py:652`
依據: https://learn.microsoft.com/en-us/ef/core/managing-schemas/migrations/teams

官方原文寫明:平行升級檔合併後不要跑 `dotnet ef migrations remove`,因為它還原的是前一支 Designer 記的模型,可能不含另一支分支的改動。

失敗場景:
1. 主線有 `001`、`002_AddA`(分支甲)、`003_AddB`(分支乙,它的 Designer 不含 A),快照含 A 與 B。
2. 開發者把屬性 A 從程式拿掉,誤跑 `dotnet ef migrations remove`。官方發現最後一支跟快照不同,一支都不刪,只把快照改寫成 `003` 記的模型(只有 B)。
3. 守衛:快照跟起點不同,但 `settled` 為真。`003` 的 Designer 沒改,不看 `kept`。`gone` 是空的,所以連提醒都沒有。
4. `owed` 也是空的,因為模型與快照都沒有 A。推送安靜通過。資料庫仍有欄位 A,若它是必填且無預設值,上線後新增資料會失敗。

變體:程式裡還留著 A 時,只剩 `owed` 會擋,並叫人 `migrations add`。照做會產出第二次 `AddColumn A`,下一次推送因為是新升級檔而通過,部署時撞到欄位已存在。

重現(假的讀取器結果,直接呼叫 `_judge_snapshots`:起點資料表 `Id,A,B`,被推版 `Id,B`、`settled=True`、升級檔三支不變):
```
修後:found: [] notes: []
修前:['ShopDb 的模型快照改了,卻沒有新的升級檔(多半是升級檔產了又被刪掉,快照沒退回去)']
```

②至少要多一個條件,例如這次真的拿掉了升級檔(`gone` 非空),或起點的快照原本就等於起點最後一支記的模型。

歸因:有證據的修復回歸(兩版都跑過,修前擋、修後放)

### W2 搬家改名「全部一起對」,只要有一組同時變了,沒變的那組也對不到起點
severity: minor
blocking: 否
引句:「if [t for t, _k in moved] == [t for t, _k in gone]:」
file: `scripts/ef_guard.py:407`
依據: 重現如下

失敗場景:`Sql`、`Pg` 兩組一起搬資料夾,`Pg` 同時加一支升級檔,`Sql` 起點本來就欠一筆。兩串資料表清單不相等,兩組都不配對。`Sql` 的舊欠帳被當成這次新欠而擋下。`Sql` 的最後一支若是合併過的(`settled` 為假),它沒變的快照也會被擋。

```
paired: [] owing(new): ({('Sql', 'DbSql/S.cs'): ('e', ['debt'])}, [])
```

搬 A 組資料夾、同一次推送又新增 B 資料庫物件,兩邊組數不同,也是同樣結果。

歸因:未判定(沒有拿修前版跑這個案例)

### W3 git 舊於 2.40 時,正確的還原一律被擋,訊息又叫人做他剛做過的事
severity: minor
blocking: 否
引句:「還原會撞到後來的改動、或這個 git 太舊不會算的,都當成不是。」
file: `scripts/lumos:75204`
依據: https://raw.githubusercontent.com/git/git/master/Documentation/RelNotes/2.40.0.adoc

失敗場景:開發機是 Ubuntu 22.04 內建的 git 2.34。使用者照提示 `git revert` 加第一支升級檔的提交後推送,`merge-tree` 不認得這些參數,離開碼非 0。擋下訊息仍寫「用 git revert 把加它的那個提交整個還原」,只提到解過衝突認不出來,沒提 git 版本,使用者只能猜。最小修法是在訊息裡分出這一種。這台是 git 2.54,舊版行為未實跑。

歸因:未判定

總結:最高等級 major
