# 第 7 輪收貨紀錄(只看第 6 輪的修補;資安席看最後一版全部)

兩席(正確性、資安)都交回之後才存檔與動手,原文照存。兩席用的都是 claude-sonnet-5-6(查過逐字稿)。

## 重現表

| 發現 | 結果 | 說明 |
|---|---|---|
| P1 | HIT | 主線上快照先進、升級檔後補;退到那個半套的樣子,寫一行說明就整個放行。自己重現過(`r7-repro.txt` 最前面) |
| S1 | HIT | 跟 P1 同一件事 |
| P2 | HIT | 退掉手寫塞資料的升級檔,怎麼寫說明都過不了,還說成快照記著它。自己重現過 |
| P3 | HIT | 資料夾搬過家的專案,退掉搬家前的最後一支過不了 |
| P4 | HIT | 有一支升級檔找不到檔(寫在套件裡)時,每一種退回都過不了 |
| P5 | HIT | 起點建不起來、快照沒動時沒有出路,訊息還叫人還原沒改過的快照 |
| S2 | HIT | 升級檔編號夾換行時,擋下訊息會多出一行 |

證據包 41 筆密鑰命中,兩席各自逐筆判,全是誤報(27 筆是帳本裡修正關卡的事件編號與它的差異複本,14 筆是遮罩考題的假帳密,主機是 x)。

## 裁決(協調者 2026-12-28,代裁待主人複核)

停下來問過,附三個選項。裁 A:不查歷史、不替人判斷,快照的差異固定多擋一筆、另寫一行說明。另要求先試「快照跟剩下最後一支升級檔記的模型一致就少寫一行」;已有反例就直接走純 A。

- 反例是第 5 輪 P1:兩條分支合併過的專案,最後一支只記得自己那條分支的模型;模型拿掉另一條分支那一塊、沒產升級檔,快照剛好跟它一致(`r5-repro.txt`,離開碼 0)。所以走純 A。
- 補的條件:快照那行說明綁住列出的差異,細到欄位;訊息提醒「多出來的東西是不是拿掉的那幾支原本刪掉的」。
- 接受的限制:退回的同一次,模型跟快照一起多改一塊、升級檔又沒產,機器分不出來,會列出來但寫了說明就會過。

## 依根因分組、同族一次掃完

| 組 | 發現 | 換成什麼 |
|---|---|---|
| 從主線歷史猜「快照對不對」 | P1 P2 P3 P4 P5 S1 | 查歷史的程式整段拿掉。拿掉主線上的升級檔固定印兩行:少了哪幾支、快照的差異(少了多了哪幾欄、拿掉的那幾支做了什麼);兩行都要各自的說明 |
| 專案給的文字沒接成一行 | S2 | 編號在印出來的三個地方(少了哪幾支、唯一一支、做了什麼)都接成一行;欄位清單在收結果時就接好 |

## 先查世界

- 官方 migrations remove 第一步是拿前一支記的模型跟快照比,再決定要不要退快照(原始碼 MigrationsScaffolder)。https://github.com/dotnet/efcore/blob/main/src/EFCore.Design/Migrations/Design/MigrationsScaffolder.cs
- 官方多人協作文件:平行的升級檔合併之後不要跑 migrations remove。所以這個比法不能當放行條件。https://learn.microsoft.com/en-us/ef/core/managing-schemas/migrations/teams
- PRIOR-ART:沒有現成工具會判斷退回算不算正當;列出事實、交給人逐筆說明,跟會遺失資料的操作用同一套放行。

機檢:boundary 正確性-sonnet#P1

## 修前選例(repair=原問題,preserve=要維持的行為)

修前固定版本 2f5398c8b(第 7 輪被審的那一版)。修前輸出在 `r7-repro.txt`。

| 組 | repair | preserve |
|---|---|---|
| 從主線歷史猜 | t_efg_restore_snapshot_line_lists、t_efg_restore_snapshot_unchanged、t_efg_restore_moved_or_packaged、t_efg_restore_start_unreadable、t_efg_restore_reason_covers_only_that | t_efg_snapshot_without_migration、t_efg_snapshot_drift_after_merge、t_efg_only_migration_removed、t_efg_drop_one_set_or_revert |
| 說明綁住差異 | t_efg_restore_snapshot_line_binds、t_efg_restore_by_hand_says_how | t_efg_reason_checked_at_push |
| 沒接成一行 | t_efg_restore_moved_or_packaged〈拿掉的那支編號夾換行〉 | t_efg_undecided_blocks |

照實補充:
- 「修前會整個放行」「修前怎麼寫都過不了」的直接證據是 `r7-repro.txt` 前半段單獨重現的兩件(P1 離開碼 0、P2 寫完說明仍離開碼 1),P3 到 P5 靠該席的兩版輸出。後半段新考題配舊版的紅,多數是因為舊版只印一行、訊息不同,不能當成修好漏擋的證據。
- 這次的判斷各改壞一次,40 處全紅(兩處改在讀取器,用真的 EF Core 驗)。
- 差異清單用真的 EF Core 驗過:退掉加欄、加索引、刪欄三種,欄位、索引、多出來的欄位都列得對;只差產品版本註記的那份快照不算變。
