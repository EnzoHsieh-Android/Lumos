severity: major

第 5 輪正確性席(sonnet)。上一輪三條重大問題裡點名的輸入都處理到了。但這次新增的放行條件 ②(快照等於最後一支升級檔記的模型)開了兩條新的漏擋路,修前都會擋。

## 發現

### P1 分支合併過的 repo,「產了升級檔又刪掉、快照沒退」會被靜默放行
severity: major
blocking: 是
引句:「if self._settled(mine) or (gone and self._undone(s, mine.values(), was.values())):」
file: `scripts/ef_guard.py:652`
依據: repro: `python3.14 -I repro.py`(匯入兩版 ef_guard.py,`Check._judge_snapshots` 配假的讀取結果)
```
輸入:起點快照資料表 [base,X,Y];被推版快照 [base,Y],升級檔仍是 001_A、002_B
     settled=True(快照等於 002_B 記的模型),改到的檔只有 M/Snap.cs、Shop.cs
merged-drop-X old BLOCK []
merged-drop-X new PASS []
```

**失敗場景:**
1. 兩個分支各產一支升級檔:A 加欄 X,B 加欄 Y,B 的時間戳較晚。合併後 `002_B.Designer.cs` 記的模型不含 X。這是平行分支的常態,讀取器與考題的註解也承認這種狀態。
2. 開發者從模型拿掉 X,產 `DropX`,接著為了不寫遺失資料的說明,手動刪掉 `DropX` 兩支檔,快照沒退。
3. 此時快照是 {base,Y},剛好等於 B 記的模型,`settled` 為真。因為 B 的 `.Designer.cs` 這次沒改,`kept` 不看。
4. 模型也沒有 X,所以 `owed` 是空的;`gone` 是空的,所以連提醒都沒有。
5. 結果放行。資料庫裡 X 還在;若 X 是必填且沒有預設值,上線後新增資料會失敗。這正是 S19 要擋的「升級檔產了又被刪掉,快照沒退回去」。

歸因:有證據的修復回歸。同一輸入在 9e17d33fb 是擋,在 4e1824b40 是放行。`settled` 的值是照讀取器第 116 行的定義給的,沒有實跑 dotnet。

### P2 `kept` 只比「哪種操作、哪個名字」,不比內容,兩支一起手改仍可過
severity: major
blocking: 是
引句:「kept = last.Count > 0 && !differ.GetDifferences(last.Count > 1 ? ends[0] : null, ends[^1]).Select(Where).Except(last[^1].UpOperations.Select(Where)).Any(),」
file: `scripts/templates/ef-guard-reader.cs.txt:117`
依據: repro: 同上的 `repro.py`;`kept=True` 是照 `Where` 的定義(第 169 行)推出來的輸入
```
輸入:最後一支 002_Orders 建表 Orders(Id);手改它的 .Designer.cs 與快照成 Orders(Id,Fax),Up 沒動
edit-CreateTable old BLOCK []
edit-CreateTable new PASS []
```

**失敗場景:**
- `Where` 只回傳「操作型別 + schema.表.名字」。
- 最後一支是建表 `Orders` 時,在模型、`.Designer.cs`、快照三處加欄 `Fax`,`Up` 不改。
  - 前一支到最後一支的差異仍是一個 `CreateTableOperation Orders`,新欄藏在它裡面。
  - `Up` 裡也有 `CreateTableOperation Orders`,所以 `kept` 為真。
  - `owed` 是空的,於是放行;新建的資料庫沒有 `Fax`。
- 同形:最後一支是 `AddColumn X(50)` 或 `AlterColumn X`,手改長度成 200,`Where` 一樣,放行。
- 這違反 `_settled` 說明寫的「它真的做了記下的每一項改動」。
- 現有考題 `t_efg_real_snapshot_edited_together` 只考「最後一支完全沒碰那一欄」(B 的 `Up` 是空的),抓不到這種。

⚠ 判定端已重現。讀取器端只做了靜態推導,機器限制不准跑 dotnet,所以沒有端到端重現。若編排者認定這樣不夠,照規則應降成 minor。建議補一支真 .NET 考題:建表的那支之後加欄,三處一起手改。

歸因:有證據的修復回歸(判定端)。修前沒有 `settled` 這條放行路,同一輸入是擋。

### P3 搬家配對是全有全無:同一次多一組或少一組,沒變的搬家組就配不到起點
severity: minor
blocking: 否
引句:「if [t for t, _k in moved] == [t for t, _k in gone]:」
file: `scripts/ef_guard.py:407`
依據: repro: 同上的 `repro.py`
```
輸入:起點兩組 Sql、Pg;被推版拿掉 Sql、Pg 搬到 DbPg,資料表沒變;最後一支屬合併過的形狀(settled=False)
move+drop old PASS []
move+drop new BLOCK []
```

**失敗場景:**
- 拿掉一種資料庫並搬資料夾,或「加第二種資料庫並把原本的升級檔搬進子資料夾」時,兩邊剩下的組數不同,沒有任何一組配得到起點。
- 沒變的搬家組只能靠 `settled`/`kept`。最後一支是合併過的形狀,或是手寫的(空 `Up` 基準、純 SQL,且 `.Designer.cs` 因搬家算改過)時,正當的搬家會被擋。
- 這一組起點原本就欠的操作,也會被當成這次新欠的。
- 一般鷹架產的升級檔靠 `settled` 仍會放行,所以列 minor。

相鄰的另一點,只讀碼、未重現:兩組資料表完全相同時,`zip` 實際上是按路徑排序配對,改路徑後可能交叉配到。要靜默放行,還得同一次推送剛好清掉另一組的舊欠帳,很牽強。

歸因:有證據的修復回歸(`move+drop` 那個輸入)。

### P4 git 2.38、2.39 與更舊版本,所有「退回唯一一支升級檔」都會被擋,訊息沒講是版本問題
severity: minor
blocking: 否
引句:「r = _lens_git(self.root, "merge-tree", "--write-tree", "--no-messages", f"--merge-base={one}", start, before, timeout=60)」
file: `scripts/lumos:75204`
依據: file: `scripts/lumos:75204`

**失敗場景:**
- 就我所知,`--merge-base` 是 git 2.40 才有;Debian bookworm 內建 2.39。
- 這種機器上指令回非 0,`reverted` 回假,然後擋下。
- 擋下訊息叫使用者「用 git revert 整個還原」,但使用者已經這樣做了,只提到解衝突的情形,沒提 git 版本。
- 說明文字有寫「太舊的當成不是」,屬於刻意往嚴的方向;缺的是訊息提示。
- 未能重現:本機是 2.54。

歸因:未判定(新引入的相依,沒有舊版 git 可跑)。

## 上一輪三條與小問題

| 症狀 | 判定 | 行為證據 |
|---|---|---|
| a 同名兩組一起搬、其中一組漏產 | 讀碼看,點名的輸入會擋 | 本席沒實跑。`r4-repro.txt` 只有修前紅(rc=0);修後綠是作者自述 |
| b 資料庫物件改名被擋 | 讀碼看,資料表相同就配得上、放行 | 同上,未實跑 |
| c 主線後來改過同一支檔,正當還原被擋 | 修好 | 本席用真 git 暫存 repo 跑 `_EfgHost.reverted`:`revert-after-later-edit True` |
| 小:只刪快照、模型沒退 | 修好 | 同一支腳本:`delete-snapshot-only False` |
| 小:還原之外又改專案檔 | 修好 | 同一支腳本:`revert+csproj False` |
| 小:還原之外又換子模組版本 | 讀碼看有比 `link` | 未實跑 |

**三問:**
1. **原問題的修復效果:** c 與兩個小問題有實跑證據;a、b 只有讀碼。
2. **正常、錯誤與相鄰路徑:** 不完全成立,見 P1、P2(漏擋)與 P3(誤擋)。
   - `merge-tree` 有衝突、逾時或失敗時都回假,也就是擋下。
   - `_undone` 只在 `gone` 非空時呼叫。
   - `_whole` 要求新欄位 `settled`、`kept`,讀取器與判定模組各有內容指紋釘住。
3. **同一案例修前修後:** P1、P2 是修前擋、修後放;P3 是修前放、修後擋;P4 沒有對照。

**考慮過但不報:** 「改模型」與「加第一支升級檔」分在兩個提交時,手動刪掉升級檔等同還原後者,會放行。這在語意上就是還原,修前也放行。

**角色卡:**
- `be-api-compat`:沒有對外 API;讀取器結果的新欄位與判定端同版出貨。
- `be-authz`:沒有端點,不適用。

**圖譜鏡頭:** 本次沒附固定席節點。

## 密鑰命中逐條(全部誤報)

- 誤報: E3bbea49b3824, Ee3b783ab7eea, E95efc2dfff41, Eefa86afcc0e8 理由:四支治理帳的 `token` 欄是 fix-check 紀錄的 32 位十六進位識別碼,旁邊是提交編號與耗時,不是任何服務的憑證。
- 誤報: Ecd7414da5012, E7d5995b682a7, E1808617bde4c, E85d3ec105452, Ee6501cbef14c, Ed30f8a79b8fe, E4c26a96290b9, Ed70ce58fa7c4, E0825f08f1be2, Ea91bf106c4a8, E8c144b27cb1f, E9c850903da85, Ea456e26771a6, E947900c5e652, E9ee5cf37907c 理由:是同一批帳本紀錄被收進審查用的 patch,各行開頭都是 `"gate": "fix-check"` 的紀錄。
- 誤報: E7b53b95df081, E8f5cf8dc280b, E473e25e19d6c, Eaec6f563d06d, E60d3c252806a, E7fe7a844e857, Ef0882a3fe7cd, E919a1e864bee, Edd49f4c35f74 理由:是遮罩功能考題的假帳密(`admin:abc123XYZ` 打 `https://x`)及其測試輸出。

**其他證據:**
- E04432198332d、Ece2b264d12f3(資源)與 py 系列五題:本次修補沒有新增檔案控制代碼、程序或迴圈熱路徑,沒看出問題。
- `reverted` 最多跑 20 次 `merge-tree`,有上限。

## 未驗範圍
- 沒跑 `scripts/test_lumos.py`、dotnet、lumos 閘。
- 讀取器的 C# 行為全部是讀碼推得。
- 子模組版本比對、大輸入效能沒有重驗。

本席的暫存目錄已刪。實驗期間沒有改 repo 內任何檔。

總結:最高等級 major
