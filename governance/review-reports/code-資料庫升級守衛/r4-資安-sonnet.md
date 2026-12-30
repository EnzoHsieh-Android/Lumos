severity: major

第 4 輪資安席(sonnet)。修補對「只搬一組快照」這條路有效,但兩組同名快照同一次推送一起搬家時,原問題②照樣安靜放行。

## 三類逐類

**① 提示注入:已看,無可報。**
- 欄名、例外訊息、升級檔操作文字都先經 `_line` 接成單行,再過 `_out_clean`。
- 建置輸出與例外訊息先經 `_kill_mask_creds` 遮憑證。
- 擋下訊息第一行走 `_say_block`,同樣會消毒。
- 給人或 AI 照貼的指令(`dotnet ef …`、`lint-waive …`)參數有加 shell 引號。

**② 讀寫與執行越界、密鑰:已看,無可報。**
- `parse_projects` 擋絕對路徑與 `..`。
- 暫存工作樹只刪 `mkdtemp` 自己開的上層資料夾;中止時的登記表收尾也只刪這些。
- 讀取器結果有一次性字串與大小上限,只用 `json` 解析。
- 執行專案程式碼、繼承推送者的環境變數是明寫的設計(`skills/csharp-idioms/ef-guard.md`〈它看不到什麼〉)。
- CI 範本的變數都走 env 加引號。
- 考題資料只有 `Server=none`、`Host=none`、`Data Source=none` 這類假連線字串,搜不到信箱、本機路徑或會執行的命令。

**③ 一步繞過的守衛:S1(major)、S2(minor)。**

## 發現

### S1 兩組同名快照一起搬家時,忘了產升級檔仍被另一組的舊表定義蓋掉

severity: major
blocking: 是

- **誰**:照常操作的使用者或 AI。專案有兩組同名的升級檔(兩種資料庫,或從同一份範本複製的兩個服務)。
- **從哪**:同一條分支的推送。
- **送什麼**:整理資料夾,把兩組升級檔都搬走(例:`Sql/`→`DbSql/`、`Pg/`→`DbPg/`)。同一次推送裡 Pg 多了一欄,但升級檔產了又刪掉、快照沒退回。Sql 早就有那一欄。
- **拿到什麼**:守衛放行,沒有任何發現或提醒。Pg 的正式資料庫少那一欄,程式上線後出錯。

原因在 `same_set` 的後備配對:起點的快照檔在被推那一版找不到時,改用短名配對。兩組都搬走時,兩份舊快照都符合,`_judge_snapshots` 只要新的 `tables` 等於其中任一份就 `continue`。欠操作那道也抓不到,因為快照跟模型一致。這違反 S19。

「拿掉一整組,同時把留下那組的快照搬家」走的是同一條後備配對(這個變體只讀程式判斷,沒有實跑)。

引句:「or [(e, x) for e, x in rows if _short(x["name"]) == _short(c["name"]) and x["file"] not in here])」

file: `scripts/ef_guard.py:379`(使用端在 `scripts/ef_guard.py:636`)

依據: repro: `python3.14 -I h.py <before|after> <move-one|move-both>`

重現方式:臨時 git repo 配兩版的 `ef_guard.py` 與真的 `_EfgHost`,只把 `ask()`(EF Core 的回答)和工作樹換成假的,沒有跑 dotnet。起點是 Sql 快照 v3、Pg 快照 v2;被推那一版把 Pg(或兩組)搬家,並把 Pg 快照改成 v3。腳本放在席位暫存目錄,收工已刪。

```
before move-one  findings= []
after  move-one  findings= [('snapshot', 'DbPg/ShopDbModelSnapshot.cs', 'ShopDb 的模型快照改了,卻沒有新的升級檔…')]
before move-both findings= [] notes= []
after  move-both findings= [] notes= []
```

歸因:有證據的原有漏查。修前 ec0c43c6 與修後 898fde51 跑同一案例都放行;修補只補好了只搬一組的情況。

修法方向:後備配對要一對一。用搬家前後的檔案對應(例如相同的 blob,或同組 `.Designer.cs` 的搬移路徑)認出是哪一組;認不出剛好一份時,不要拿任一份相等就放行。補一支兩組都搬家的先紅測試。

### S2 只刪唯一一支升級檔與快照、模型早已在主線上時仍只提醒

severity: minor
blocking: 否

- **誰**:照常操作的使用者或 AI。
- **從哪**:一次只含刪除的推送。
- **送什麼**:刪掉唯一一支升級檔和快照;加這支升級檔時一起改的模型早已在主線上,沒有跟著還原。
- **拿到什麼**:只印「有一整組升級檔連同快照拿掉了」就放行,模型有資料表、卻沒有任何升級檔。之後再改模型,因為兩版都沒有升級檔,守衛回「還沒有 EF Core 的升級檔」。

新條件只比這次推送改到的 `.cs`,沒改到的模型檔不比,所以不能證明「回到加它之前」。擋下訊息又建議「單獨推那個還原」,照做分兩個合併請求就走得過。計劃寫明條件只看「這次推送改到的 C# 檔」,屬已寫下的取捨,所以列 minor。子模組指標與非 `.cs` 檔同樣不在比對範圍(讀程式判斷)。

引句:「code = [p for _s, p, _g in touched if p.lower().endswith(".cs")]」

file: `scripts/ef_guard.py:505`

依據: repro: `python3.14 -I h.py <before|after> delete-only`(同上腳本)

```
before delete-only needed=False findings=[] notes=['ShopDb 有一整組升級檔連同快照拿掉了,那一組沒有再查']
after  delete-only needed=False findings=[] notes=['ShopDb 有一整組升級檔連同快照拿掉了,那一組沒有再查']
```

歸因:有證據的原有漏查,兩版結果相同。

## 秘密掃描 22 筆:全部誤報

逐筆打開看過那一行。編號照證據包順序。

| # | 編號 | 判定與依據 |
|---|---|---|
| 1 | E3bbea49b3824 | 誤報:治理帳的 `token` 欄,是事件去重用的流水號 |
| 2 | Ee3b783ab7eea | 誤報:同上 |
| 3 | E95efc2dfff41 | 誤報:同上 |
| 4 | Eefa86afcc0e8 | 誤報:同上 |
| 5 | Ecd7414da5012 | 誤報:卷證差異檔裡抄到第 1 筆 |
| 6 | E7d5995b682a7 | 誤報:抄到第 2 筆 |
| 7 | E1808617bde4c | 誤報:抄到第 3 筆 |
| 8 | E7b53b95df081 | 誤報:重現紀錄裡的假帳密 `admin:abc123XYZ`,用來測遮罩 |
| 9 | E8f5cf8dc280b | 誤報:同上 |
| 10 | E473e25e19d6c | 誤報:同上 |
| 11 | E85d3ec105452 | 誤報:卷證快照抄到第 1 筆 |
| 12 | Ee6501cbef14c | 誤報:抄到第 2 筆 |
| 13 | Ed30f8a79b8fe | 誤報:抄到第 3 筆 |
| 14 | E4c26a96290b9 | 誤報:抄到第 4 筆 |
| 15 | Eaec6f563d06d | 誤報:卷證裡抄到測試的假帳密 |
| 16 | E60d3c252806a | 誤報:同上 |
| 17 | Ed70ce58fa7c4 | 誤報:抄到第 1 筆 |
| 18 | E0825f08f1be2 | 誤報:抄到第 2 筆 |
| 19 | Ea91bf106c4a8 | 誤報:抄到第 3 筆 |
| 20 | E8c144b27cb1f | 誤報:抄到第 4 筆 |
| 21 | E7fe7a844e857 | 誤報:抄到測試的假帳密 |
| 22 | Ef0882a3fe7cd | 誤報:同上 |

誤報: E3bbea49b3824, Ee3b783ab7eea, E95efc2dfff41, Eefa86afcc0e8, Ecd7414da5012, E7d5995b682a7, E1808617bde4c, E7b53b95df081, E8f5cf8dc280b, E473e25e19d6c, E85d3ec105452, Ee6501cbef14c, Ed30f8a79b8fe, E4c26a96290b9, Eaec6f563d06d, E60d3c252806a, Ed70ce58fa7c4, E0825f08f1be2, Ea91bf106c4a8, E8c144b27cb1f, E7fe7a844e857, Ef0882a3fe7cd 理由:流水號或測試用假帳密,不是可用憑證

其他證據(E04432198332d、Eca51c9b11b94 與五題 py 棧別)屬資源與一般寫法,沒看到資安面的洞。

## 三問

**① 原問題的修復效果有何行為證據?**
- 刪唯一升級檔又改模型:新增測試 `t_efg_drop_one_set_or_revert` 有對應案例(只讀、沒跑)。同一次推送裡改了 `.cs` 會擋;分成兩次合併的情況見 S2。
- 同名別組蓋掉忘產:我的重現裡,只搬一組時修前放行、修後擋下;兩組都搬時修後仍放行(S1)。所以只修好一部分。

**② 正常、錯誤與相鄰路徑是否仍成立?**
- 讀程式看,`past` 回 `None`(第一個提交就有快照)時,`Version` 與 `alike` 都當成空樹處理,不會出錯。
- `file_of` 對不出唯一檔案時回空字串,由 `_account` 對帳擋成判不出。
- `_whole` 缺欄位時走判不出。
- 除 S1、S2 外,沒發現修補弄壞別的資安行為。

**③ 新發現的案例在修前、修後各是什麼結果?** S1 兩版都放行;S2 兩版都只提醒後放行。

## 未驗範圍

- 沒跑 dotnet、測試總檔或任何閘。真的 EF Core 與 PDB 回報的路徑行為、CI 範本實際執行結果都未驗。
- 圖譜筆記、README、ARCHITECTURE、帳本與其他測試檔沒有逐行讀,只做信箱、本機路徑、私鑰與權杖樣式搜尋,加上關鍵字抽看。唯一的信箱樣式命中是一個郵件串編號,不是個資。

總結:最高等級 major
