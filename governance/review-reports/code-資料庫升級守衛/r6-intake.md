# 第 6 輪收貨紀錄(只看第 5 輪的刪減)

依協調者裁決只派一席(正確性)。交回之後才存檔與動手,原文照存,引句全部錨得到凍結的材料。

## 重現表

重現用的是該席自己造的真 git 臨時 repo 與假的讀取結果,兩版都跑過、輸出在報告裡。

| 發現 | 結果 | 說明 |
|---|---|---|
| P1 | HIT | 寫過說明之後,再改剩下的升級檔也照過;同時少做一步的那句也沒講 |
| P2 | HIT | 主線上快照跟升級檔分兩步進來、那一步又順手動過別支時,半套的那一版仍被當成正當退回而放行 |
| P3 | HIT | 只有手寫 SQL 的升級檔不動快照,正當的還原比不到中間那幾版,反而被擋、說明也講錯 |
| P4 | HIT | 起點建不起來時沒有放行的路,還說成「快照改了」 |
| P5 | HIT | 計劃的依據表留著兩列已拿掉的規則 |

證據包 35 筆密鑰命中判誤報(帳本裡修正關卡的隨機執行編號、它的差異複本、遮罩考題的假帳密)。

## 裁決

第 5 輪裁決原話:「若這一塊又有重大問題,就停下來,改走 C:這次先不自動認退回,一律擋,另開卡設計。」照做,不再補判斷。待主人複核。

## 依根因分組、同族一次掃完

| 組 | 發現 | 換成什麼 |
|---|---|---|
| 自動認「算不算正當的退回」 | P2 P3 | 認主線歷史的整段拿掉(程式、考題、說明)。主線上的升級檔少了一律擋,由人寫一行說明 |
| 說明管得太寬 | P1 | 指紋加上剩下每一支升級檔(本體與 .Designer.cs)的內容;「少做一步」另外列,不被說明蓋掉,也沒有放行可寫 |
| 起點讀不出來 | P4 | 少了哪幾支改從 git 看,照樣印放行指令;只改快照的講明是比不了 |
| 說明沒刪乾淨 | P5 | 兩列刪掉,相關段落一起重寫 |

## 先查世界

方向:照協調者的裁決,不再找新的自動認法。官方文件只講升級檔套用過就不要刪、合併後別跑 migrations remove,沒有講怎麼自動判斷一個還原提交是不是正當的;所以交給人。https://learn.microsoft.com/en-us/ef/core/managing-schemas/migrations/managing 、https://learn.microsoft.com/en-us/ef/core/managing-schemas/migrations/teams

機檢:boundary 正確性-sonnet#P2

## 修前選例(repair=原問題,preserve=要維持的行為)

修前固定版本 21ed08693(第 6 輪被審的那一版)。修前輸出在 `r6-repro.txt`。

| 組 | repair | preserve |
|---|---|---|
| 自動認退回 | t_efg_restore_one_line、t_efg_restore_merged_lines、t_efg_same_name_restore、t_efg_drop_one_set_or_revert | t_efg_only_migration_removed、t_efg_snapshot_drift_after_merge、t_efg_snapshot_without_migration |
| 說明管得太寬 | t_efg_restore_by_hand_says_how、t_efg_restore_one_line〈退掉一支,同時舊的又少做一步〉 | t_efg_reason_checked_at_push |
| 起點讀不出來 | t_efg_restore_start_unreadable | t_efg_pending_only_new_blocks |

照實補充:
- 修前真的放行(rc=0)的:一字不差退掉最後一支(一條線、合併過、兩組同名各三種)。「快照退到以前、升級檔多拿掉一支」「快照沒動、升級檔少一支」「退掉一支同時少做一步」「起點讀不出來」這幾條修前就有擋,紅的是訊息字樣或沒有放行指令,不能當成修好漏擋的證據。
- 「剩下的升級檔又變了,舊說明還算數」修前沒有一支直接的紅(那支考題在前一條就先紅、沒走到);靠該席的兩版輸出,以及把指紋裡那幾樣各拿掉一次、考題都紅來驗。
- 這次的判斷各改壞一次,19 處全紅。整批 t_efg 258 過、0 敗;放行、工具自裝、內容差異、慣例技能、技能檔子集都全過。
- 掛鉤子集 1300 過、1 支逾時:t_suite_strips_git_env_from_hook_invocation(不是這次改的)在機器忙時超過 360 秒。依協調者的規矩單獨重跑,結果記在 r6-repro.txt 最後。
- t_efg_gate_wired 忙的時候跑到 61.2 秒,照單支 60 秒的規定把推主線與推標籤拆成兩支。
