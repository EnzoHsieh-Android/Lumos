severity: major

## 三類逐類

**① 提示注入:已看,無。**
- 這次修補沒有新增任何印給人或 AI 看的外部文字。
- 讀取器新回的 `settled`、`kept` 是布林值。
- 提示裡的升級檔編號走 `notes`,經 `_out_clean(_kill_mask_creds(...))` 才印。
- 發現、修法、判不出的訊息也都經 `_out_clean`。
- hooks、CI 範本裡的分支名都經環境變數帶入且加了引號。

**② 讀寫與執行越界:已看,無可利用的洞。**
- 我實測確認 `git merge-tree --write-tree` 會執行自訂合併驅動(輸出 `merge driver ran: True`)。
- 驅動的命令只能來自使用者自己的 git 設定,repo 只能用 `.gitattributes` 挑用哪一個。
- 開了這道閘本來就會執行專案程式,所以沒有多出權限,不列發現。
- 暫存工作樹的建立與清除這次修補沒動。
- 對整份差異的新增行搜信箱、家目錄路徑、常見金鑰格式,零命中。
- 考題資料 `shop.txt` 只有 `none` 的假連線字串,搜 `Process.Start`、`<Exec`、`curl` 沒有命中。
- `dotnet` 子程序沿用使用者的環境變數,文件已寫明。

**③ 一步繞過守衛:有,見 S1、S2。**

## 發現

### S1 模型改動與產升級檔分兩個提交時,只刪升級檔與快照仍放行

severity: major
blocking: 是

1. 第一個提交加 `DbContext` 與實體,第二個提交才 `dotnet ef migrations add`。這是很常見的順序。
2. 之後刪掉整個 `Migrations/`(常見的「重置升級檔」做法),模型不動,然後推送。
3. `reverted()` 把「加快照的那個提交」(第二個)在起點上還原。結果只是拿掉升級檔與快照,跟被推那一版完全一樣。
4. 於是判成「整組拿掉」。`needed()` 回 False,連 `dotnet` 都不叫,只印一行提醒就放行。
5. 之後的推送兩版都沒有升級檔,也不會再查。
6. 計劃寫的預期是「只刪掉唯一一支升級檔與快照,模型沒退 → 離開碼 1」。新考題 `t_efg_first_migration_revert` 把模型和升級檔放在同一個提交,所以沒測到。

攻擊路徑:
- 誰:使用者本人或照常操作的 AI。
- 從哪:刪掉 `Migrations/` 資料夾後推送。
- 送什麼:只含刪除升級檔與快照的提交,而歷史上模型與升級檔分兩次提交。
- 拿到什麼:「忘了產升級檔會被擋」這道守衛被意外走過,模型有表、卻沒有任何升級檔的版本上了主線。

引句:「first = not tip.ids(n) and base.ids(n).total() == 1 and any(host.reverted(s.path, tip.rev, base.rev, TRIGGER) for s in base.snapshots if s.context == n)」
file: `scripts/ef_guard.py:427`、`scripts/lumos:75199`
依據: repro: `python3.14 repro.py`(臨時 git repo,用真的 `_EfgHost` 與 `Check.needed()`,不叫 dotnet)
```
修後 4e1824b40 工作樹:
same_commit  needed(叫 dotnet)= False found= ['ShopDb 的模型快照(ModelSnapshot.cs)不見了,可是 ShopDb 還在用'] model_still= True
split_commit needed(叫 dotnet)= False found= [] notes= ['ShopDb 有一整組升級檔連同快照拿掉了,那一組沒有再查'] model_still= True
修前 9e17d33f(git show 取出兩支檔後跑同一腳本):
same_commit  found= []   (放行)
split_commit found= []   (放行)
```
歸因: 有證據的原有漏查。修前兩種都放行,修後只擋住「同一個提交」那一種,也就是上一輪的問題只修好一部分。

修法方向:光靠「還原加快照的提交」認不出模型有沒有退。類別還在時,可以不自動放行、改請人用單次略過;或另外要求模型相關檔也真的退回。

### S2 快照與最後一支 `.Designer.cs` 一起手改時,同一張表的欄位改動照樣放行

severity: minor
blocking: 否

1. `kept` 只用「操作種類 + schema.表.名稱」比對。
2. 最後一支升級檔是 `CreateTable` 時(例如只有一支 `InitialCreate`),把快照和它的 `.Designer.cs` 一起加一欄或改型別,比對器算出來的仍只是 `CreateTable 表名`。它包含在 `Up` 裡,所以 `kept=True`、`settled=True`,放行。
3. 同理,最後一支是 `AddColumn X` 時,一起改 X 的型別或可空也會過。
4. 新考題只測「在較早建立的表上加欄」,沒蓋到這兩種。

攻擊路徑:
- 誰:照常操作的 AI 或使用者。
- 從哪:手改兩支自動產生的檔。
- 送什麼:快照、`.Designer.cs`、模型三處一致改,`Up` 不改。
- 拿到什麼:資料庫沒跟著改的版本通過守衛。

這要多步手改產生檔,接近「刻意偽造」;EF 那段我也沒能實跑(禁跑 dotnet),所以標 minor(⚠ 未能重現)。

引句:「kept = last.Count > 0 && !differ.GetDifferences(last.Count > 1 ? ends[0] : null, ends[^1]).Select(Where)」
file: `scripts/templates/ef-guard-reader.cs.txt:117`、`scripts/ef_guard.py:658`
依據: file: `scripts/templates/ef-guard-reader.cs.txt:117`
歸因: 未判定。讀兩版碼推論是這次修補引入:修前沒有拿掉任何升級檔時 `_undone` 回空、一律擋。但沒有實跑。

## 秘密掃描 28 筆:全部誤報

**帳本流水號(20 筆)。** 命中的是修正關卡帳本的 `token` 欄。我逐筆解 JSON 看過,是 32 位十六進位的紀錄流水號,同行只有 `loop`、`round`、`record_sha256`、耗時、項目名,不是任何服務的憑證。後面幾個檔是同幾行帳本被 patch 重抄。

誤報: E3bbea49b3824, Ee3b783ab7eea, E95efc2dfff41, Eefa86afcc0e8 理由:帳本原檔的流水號
誤報: Ecd7414da5012, E7d5995b682a7, E1808617bde4c 理由:r2-repair.patch 重抄同一批帳本行
誤報: E85d3ec105452, Ee6501cbef14c, Ed30f8a79b8fe 理由:r2-snapshot.patch 重抄
誤報: E4c26a96290b9 理由:r3-repair.patch 重抄
誤報: Ed70ce58fa7c4, E0825f08f1be2, Ea91bf106c4a8, E8c144b27cb1f 理由:r3-snapshot.patch 重抄
誤報: E9c850903da85, Ea456e26771a6, E947900c5e652, E9ee5cf37907c 理由:r4-snapshot.patch 重抄

**測試假帳密(9 筆)。** 內容是 `curl -u admin:abc123XYZ https://x` 這類遮蔽功能的考題,主機是 `x`,不能用。

誤報: E7b53b95df081, E8f5cf8dc280b, E473e25e19d6c 理由:r2-repro.txt 裡考題的通過輸出
誤報: Eaec6f563d06d, E60d3c252806a, E7fe7a844e857, Ef0882a3fe7cd, E919a1e864bee, Edd49f4c35f74 理由:patch 裡抄到的同一組測試假帳密

(上列共 29 個編號:第一組 19 個、第二組 9 個,合計 28 筆命中;帳本那組實際是 19 筆,不是標題寫的 20。)

其他證據:兩筆「資源」與五題棧別題不在資安範圍,未判。

## 三問

**① 原問題修好了嗎?**
- 同名兩組一起搬:我用假資料直接呼叫 `paired()`。純搬能一一配到原組;其中一組快照有變、或刪一組搬一組時完全不配對,走保守路徑。新考題我讀過,沒有跑。
- 只刪唯一一支升級檔:**只修好一半**,見 S1。

**② 修補處的正常、錯誤與相鄰路徑是否成立?**
- `merge-tree` 失敗、衝突或 git 太舊時當成「不是還原」,方向保守。
- `_whole` 已要求新欄位。
- 沒有任何升級檔時 `settled` 為 False,會短路,不會對空集合取 `max`。
- 相鄰的缺口是 S2。

**③ 同一案例修前、修後的結果?**
- S1:分開提交時,修前放行、修後放行。同一提交時,修前放行、修後擋。
- S2:修前擋、修後放行。這是讀碼推論,沒有實跑。

**未驗範圍**
- 沒跑 dotnet、測試套件和 lumos 閘。
- 圖譜筆記、`scripts/lumos` 守衛以外的段落、多支測試檔、canary、escape、kill 帳本只做關鍵字與樣式搜尋,沒有逐行讀。
- 考題資料沒有逐行讀。
- 兩組資料表完全相同又一起搬、且起點欠項不同時,`paired()` 按路徑排序可能配錯。情境很牽強,沒驗,不列發現。

我的臨時目錄 `/tmp/lumos-seat-work/code-資料庫升級守衛/資安-sonnet` 已刪。repo 內沒有改任何檔。

總結:最高等級 major
