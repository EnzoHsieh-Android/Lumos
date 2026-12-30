# 第 8 輪收貨紀錄(只看第 7 輪的修補;資安席看最後一版全部)

兩席(正確性、資安)都交回之後才存檔與動手,原文照存。兩席用的都是 claude-sonnet-5-6(查過逐字稿)。

## 重現表

| 發現 | 結果 | 說明 |
|---|---|---|
| P1 | HIT | 差異清單看不到索引唯一性、外鍵刪除行為、檢查條件,訊息卻說只有三樣沒列。Python 那半自己重現過(`r8-repro.txt`);讀取器那半由真的 EF Core 考題修前紅、修後綠證實 |
| S2 | HIT | 跟 P1 同一件事,資安席獨立找到 |
| P2 | HIT | 兩個啟動專案項目看同一份快照時每欄重複列,擠掉真正的差異。自己重現過 |
| P3 | HIT | 只刪升級檔、快照沒退時,訊息說「沒有少、也沒有多」,沒有提醒。自己重現過 |
| P4、S1 | HIT | 舊升級檔少做一步那句,編號夾換行會多印一行 |
| S3 | HIT | 指進子模組的專案路徑夾換行,判不出訊息會多一行。該席只讀程式,新考題修後綠、改壞紅 |
| P5 | 讀碼成立 | 搬資料夾又同時退回,沒有放行可寫;分兩次推就過。原有行為,沒有另外實跑 |

證據包 48 筆密鑰命中,兩席各自逐筆判,全是誤報(31 筆是帳本裡修正關卡的事件編號與它的差異複本,17 筆是遮罩考題的假帳密,主機是 x)。

## 依根因分組、同族一次掃完

| 組 | 發現 | 換成什麼 |
|---|---|---|
| 差異清單要列什麼是手挑的 | P1 S2 P2 P3 | 走訪 EF Core 操作的每一項屬性與註記,全部照列,只有種子資料的值不列;同一份快照被好幾個項目看到取聯集;固定提醒「加過的沒少就是快照沒有跟著退」;一項太長截掉時講明 |
| 專案給的文字沒接成一行 | P4 S1 S3 | 把模組裡每一句會印出專案文字的地方重看一遍,只剩這兩處漏,都接成一行 |
| 出路沒講清楚 | P5 | 擋下訊息的「分開推」補上退回升級檔 |

## 先查世界

這次先寫了考題與修法才查,順序晚了,照實記。

- Alembic(Python 的資料庫升級工具)的官方文件專門列出「比得出、要開才比、比不出」三張清單,並寫明產出一定要人工複核。清單沒涵蓋的要講明,是同一個道理。https://alembic.sqlalchemy.org/en/latest/autogenerate.html
- EF Core 原始碼:索引操作的唯一性、排序方向、篩選條件都是獨立屬性,排序方向可以不寫。所以「沒寫」跟「空的」不能混為一談,照實列。https://github.com/dotnet/efcore/blob/main/src/EFCore.Relational/Migrations/Operations/CreateIndexOperation.cs
- PRIOR-ART:指紋與兩版比對本來就走訪每一項屬性,清單改用同一支走訪,不另寫。

機檢:boundary 正確性-sonnet#P1

## 修前選例(repair=原問題,preserve=要維持的行為)

修前固定版本 1eb07530c(第 8 輪被審的那一版)。修前輸出在 `r8-repro.txt`。

| 組 | repair | preserve |
|---|---|---|
| 清單手挑 | t_efg_real_restore_lists、t_efg_restore_snapshot_line_lists、t_efg_restore_snapshot_unchanged | t_efg_restore_snapshot_line_binds、t_efg_restore_reason_covers_only_that、t_efg_restore_one_line |
| 沒接成一行 | t_efg_restore_moved_or_packaged〈少做一步的那支編號夾換行〉、t_efg_every_file_accounted〈子模組專案的路徑夾換行〉 | t_efg_undecided_blocks |

照實補充:
- 新考題在修前紅了 8 條(真的 EF Core 3 條、假結果 5 條);子模組那條是修後才補的,靠改壞驗證會紅。
- 這次的修法各改壞一次,8 處全紅(3 處改在讀取器,用真的 EF Core 驗)。
- 兩席都沒有打穿「擋不擋」的判法;重大的兩條都在給人看的清單。
- 接主線時,主線把暫存工作樹改成只收自己的;守衛被中止時的收尾改走同一支,另補一支不動使用者工作區的考題。
