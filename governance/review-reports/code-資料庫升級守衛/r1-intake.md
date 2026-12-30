# 第 1 輪收貨紀錄

七席全部交回之後才存檔與動手。引句全部錨得到凍結的材料,refcheck 全部對得上。原始輸出(先紅後綠)在 `r1-repro.txt`。

## 重現表

| 發現 | 結果 | 說明 |
|---|---|---|
| C1 | HIT | 讀取器只列有升級檔或快照的資料庫物件,所以「不是關聯式就跳過」跳過的一定是該查的;跟 S3、G8 同一件事 |
| C2 | HIT | 兩個專案類別全名相同時,後讀的蓋掉先讀的 |
| C3 | HIT | 快照少一份就擋,只剩一種資料庫的正當改法沒有路走;跟 G2 同一件事 |
| C4 | HIT | 註解與 `CreateQueryBuilder(` 都被當成建主機;跟 G4 同一件事 |
| C5 | HIT | 快照比對不含種子資料的值;跟 G6 同一件事 |
| C6 | HIT | `where T : Migration` 被當成升級檔;跟 G5 同一件事 |
| E1 | HIT | 主線叫 trunk、複本沒記預設分支時從空樹算 |
| E2 | HIT | 子模組裡的路徑拿去查這一版的檔,找不到就出內部錯誤 |
| E3 | HIT | 先讀放行檔才判要不要查 |
| E4 | HIT | 理由裡的型別名 `List<string>` 被當成沒填的提示字 |
| R1 | HIT | 建立中、收掉中被終止都留下整份簽出與登記 |
| R2 | HIT | 每個類別都從檔頭重找命名空間 |
| R3 | HIT | 一次讀進全部升級檔 |
| G1 | HIT | 還原主線上的升級檔提交被當成「產了又刪掉」 |
| G2 | HIT | 同 C3 |
| G3 | HIT | 只驗被推那一版有沒有建主機,起點那一版照樣執行 |
| G4 | HIT | 同 C4 |
| G5 | HIT | 同 C6,另外含給別的升級檔繼承的共用底子 |
| G6 | HIT | 同 C5 |
| G7 | HIT | 位元組值只印型別名。查官方原始碼(MigrationsModelDiffer,9.0.6):改種子資料一律標可能遺失,所以「跟官方算的一樣就不用說明」這條路從來走不到,整段拿掉,改資料一律要說明 |
| G8 | HIT | 同 C1 |
| S1 | HIT | 名稱裡的換行原樣印出 |
| S2 | HIT | 例外訊息原樣印出 |
| S3 | HIT | 同 C1 |
| K1 | HIT | 產生指令沒帶專案、框架、參數 |
| K2 | HIT | 開關總表沒有這道 |
| K3 | HIT | 說明頁把「找不到建主機的呼叫」寫成「沒有用服務主機」 |
| K4 | HIT | 家筆記沒有秒數 |
| K5 | HIT | 「git 查不到」「工作樹開不起來」沒有測試 |
| K6 | HIT | 狀態值沒有「開著」這個字,斷言永遠為真 |
| A1 | HIT | 別版清單寫錯時安靜當成沒寫 |
| A2 | HIT | 指紋 20 字,同類 16 字 |
| A3 | HIT | 理由長度另寫一份,少了「要有實字」 |
| A4 | HIT | 掛鉤這一段沒有逃生說明 |
| A5 | HIT | 雲端範本條件寫法跟同檔其他步驟不同 |

證據包兩筆命中(E19ab8421e987、E5fdddf0fa901)七席都判誤報:開檔用的是 with,照做法不處理。

## 依根因分組、同族一次掃完

| 組 | 發現 | 同一個問題的其他出處(一起改) |
|---|---|---|
| 該查的被跳過 | C1 S3 G8 | 讀取器回報 skipped 的唯一一處、判定模組三處讀 skipped,整個概念拿掉 |
| 類別全名當唯一鍵 | C2 | 升級檔清單、對帳、找檔、指紋、舊操作比對、欠的操作,六處都改成帶項目與組件 |
| 正當的拿掉、還原被擋死 | C3 G2 G1 | 快照減少、快照改了沒升級檔,兩條判定各自留出口;拿掉快照卻留著升級檔照擋 |
| 要人點頭的檢查有漏 | G3 C4 G4 | 自動挑專案的兩個地方(被推那一版、起點那一版)都過同一支 |
| 用字面認 C# 類別 | C6 G5 R2 | 兩個走訪(認升級檔、認改到哪些)併成一支線性的 |
| 值比不出差別 | C5 G6 G7 | 快照、種子資料列、預設值、註記,四處共用同一支轉文字 |
| 找不到主線 | E1 | 新專案範本、給既有專案照貼的那段、擋下時的補法 |
| 讀的順序與範圍 | E2 E3 A1 | 清單三版、放行檔一版,都移到確定要查之後 |
| 外來文字印出來 | S1 S2 E4 | 操作文字、舊名新名、例外訊息在收結果那一步收成一行;判不出與提醒兩個出口都遮憑證 |
| 中斷殘留 | R1 | 共用的隔離工作樹自己登記;強制結束那條路也收 |
| 記憶體 | R3 | 認升級檔、認改到哪些、讀專案檔、找建主機,四處都分批 |
| 說明與一致性 | K1 K2 K3 K4 A2 A3 A4 A5 | 見重現表 |
| 測試缺口 | K5 K6 | 另補淺複本 |

## 先查世界

- PRIOR-ART:官方對多種資料庫有兩種放法(各一個資料庫物件;同一個資料庫物件、升級檔放不同專案、用參數切換)。照後一種,兩邊類別全名會相同、拿掉一組是正常維護。採用。https://learn.microsoft.com/en-us/ef/core/managing-schemas/migrations/providers 、https://learn.microsoft.com/ef/core/managing-schemas/migrations/projects
- PRIOR-ART:記憶體資料庫官方只建議測試用,`IsRelational` 只看這次設定的提供者,不能當「這個專案沒有升級檔」的證據。採用「有升級檔卻不是關聯式就判不出」,出路指到設計時工廠。https://learn.microsoft.com/en-us/dotnet/api/microsoft.entityframeworkcore.relationaldatabasefacadeextensions.isrelational 、https://learn.microsoft.com/en-us/ef/core/cli/dbcontext-creation
- PRIOR-ART:官方講退回升級檔要另外下指令、快照要跟著退;還原提交這個做法沒查到官方直接的說法(查過 git revert、remove migration、team environments)。取捨:只提醒並講明沒查什麼。https://learn.microsoft.com/ef/core/managing-schemas/migrations/teams 、https://learn.microsoft.com/en-us/ef/core/managing-schemas/migrations/managing
- PRIOR-ART:只取檔不複製的做法不會建立遠端預設分支的記號,git 維護者建議自己設。採用本 repo 雲端檔已經在用的寫法。https://lore.kernel.ime.usp.br/git/20241119184404.GA15723@coredump.intra.peff.net/
- PRIOR-ART:工作樹建到一半被殺會留著「初始化中」的鎖,要兩個 `-f` 才收得掉;本 repo 2026-12-05 已實測並寫在共用函式裡,這次沿用、改成由登記表負責。
- PRIOR-ART:官方產生指令的專案、啟動專案、框架選項,與 `--` 之後傳給程式的寫法。採用。https://learn.microsoft.com/en-us/ef/core/cli/dotnet
- 其餘幾組(分批讀、換行收成一行、遮憑證、引號、理由長度)是接上本 repo 既有的共用函式或寫法,沒有另查。

機檢:name-collision 正確性-sonnet#C2
機檢:substring-match 正確性-sonnet#C4,正確性-sonnet#C6,通才-sonnet#G4,通才-sonnet#G5,邊界-sonnet#E4
機檢:control-char 資安-sonnet#S1
機檢:test-gap 整合-sonnet#K5,整合-sonnet#K6
機檢:dup-impl 架構對齊-sonnet#A3

## 修前選例(repair=原問題,preserve=要維持的行為)

修前固定版本 51182da1c(第 1 輪被審的那一版)。repair 的「修前紅」是拿新測試配那一版的程式跑,原始輸出在 `r1-repro.txt`;preserve 是同一次跑裡維持綠的既有斷言。

| 組 | repair | preserve |
|---|---|---|
| 該查的被跳過 | t_efg_real_in_memory;t_efg_undecided_blocks〈不是關聯式〉 | t_efg_pending_only_new_blocks〈從來沒有升級檔的只提醒〉 |
| 類別全名當唯一鍵 | t_efg_every_file_accounted 三條同名案例 | t_efg_framework_and_args〈列兩項兩組都讀到〉、t_efg_reformat_history_quiet |
| 正當的拿掉、還原 | t_efg_drop_one_set_or_revert | t_efg_snapshot_without_migration(快照改了、不見了照擋)、同支測試的對照(只刪快照照擋) |
| 要人點頭的檢查有漏 | t_efg_startup_choice〈註解〉〈起點那一版〉 | 同支測試〈有建主機照跑〉〈點名了照跑〉 |
| 用字面認 C# 類別 | t_efg_every_file_accounted〈共用底子、泛型限制〉、t_efg_large_input | 同支測試〈少了編號標記照擋〉 |
| 值比不出差別 | t_efg_real_seed_snapshot | t_efg_real_exam_second_push(只改註解照放行) |
| 找不到主線 | t_efg_trunk_not_named_main | t_efg_whole_branch_each_push、t_newproj_ci_first_push_catches |
| 讀的順序與範圍 | t_efg_quiet_when_not_needed〈寫壞也不擋〉、t_efg_submodule_config、t_efg_no_self_relax〈主線清單寫錯〉 | t_efg_undecided_blocks〈放行檔讀不懂〉〈projects 寫錯〉照擋 |
| 外來文字印出來 | t_efg_pending_only_new_blocks〈夾換行〉、t_efg_undecided_git〈帶密碼〉、t_efg_reason_checked_at_push〈本來就有尖括號〉 | 同支測試〈照抄提示字照擋〉 |
| 中斷殘留 | t_efg_no_leftovers〈建立到一半〉〈收掉到一半〉 | 同支測試〈建置中〉〈平常跑完〉、t_isolated_worktree_shared、C# 告警閘的中斷測試 |
| 記憶體 | t_efg_large_input〈一批不超過一百支〉 | t_efg_real_exam |
| 說明與一致性 | t_efg_docs、t_efg_gate_wired〈逃生〉、t_efg_cloud_wired | 掛鉤既有離開碼案例 |
