# 第 2 輪收貨紀錄

兩席(正確性、資安)全部交回之後才存檔與動手。引句全部錨得到凍結的材料。P1–P3 照正確性席附錄的腳本在本機重現成立;其餘讀程式並用新測試確認。原始輸出在 `r2-repro.txt`。

## 重現表

| 發現 | 結果 | 說明 |
|---|---|---|
| P1 | HIT | 只看「有舊升級檔不見了」就當成還原。上輪修補帶出來的 |
| P2 | HIT | 在整個專案找「冒號加名字」當成有人繼承。上輪修補帶出來的 |
| P3 | HIT | 上輪把「類別全名」換成「類別全名加組件名」,兩個服務從同一份範本複製時組件名也一樣。上輪修補帶出來的 |
| P4 | HIT | 產生指令只用類別名找快照 |
| P5 | HIT | 用資料夾與命名空間猜哪支升級檔屬於哪份快照,快照搬過家就猜錯 |
| P6 | HIT | 唯一一支升級檔退回去時沒有出口 |
| S1 | HIT | 跟 P1 同一件事 |
| S2 | HIT | 跟 P2 同一件事 |
| S3 | HIT | 設定的參數、專案路徑沒接成一行 |
| S4 | HIT | 憑證名稱清單少了 account key |

證據包兩筆命中(Ef5f38b7d49a9、E29c5e0545d02)兩席都判誤報:開檔用的是 with。

## 依根因分組、同族一次掃完

| 組 | 發現 | 同一個問題的其他出處(一起改) |
|---|---|---|
| 用名字猜哪支檔對應哪個類別 | P3 P4 P5 | 對帳、指紋、欠的操作、快照改了的比對、有沒有新升級檔、產生指令、整組拿掉,七處都改成拿檔案當身分;檔案由編譯器的除錯資訊回答 |
| 拿掉舊升級檔的出口開太大或沒開 | P1 S1 P6 | 還原的判法看 git 歷史;第一支退回去的另開出口 |
| 用字面認 C# 的繼承 | P2 S2 | 改走既有的類別走訪(去註解、只看類別宣告),往下找到有編號標記的才算 |
| 外來文字印出來 | S3 | 設定列的路徑、子模組名、專案路徑、框架、參數 |
| 憑證名稱清單 | S4 | 遮憑證只有這一份清單 |

## 先查世界

方向:要換 — 「從文字猜哪支檔對應哪個類別」連兩輪出重大問題,改成讓編譯器回答。.NET 官方文件站的「連到原始碼」與編譯器自己的「從除錯檔找原始檔」都是讀可攜式除錯檔的方法對文件表。https://devblogs.microsoft.com/dotnet/dotnet-docs-link-to-source-code/ 、https://source.dot.net/Microsoft.CodeAnalysis.Features/PdbSourceDocument/DocumentDebugInfoReader.cs.html

- PRIOR-ART:可攜式除錯檔的 Document 表。採用;官方提醒這個函式庫不是設計來處理不可信輸入,這裡讀的是剛剛自己建置、接著就會執行的專案,沒有多開風險。https://learn.microsoft.com/en-us/dotnet/api/system.reflection.metadata.document
- PRIOR-ART:EF Core 官方只講套用過的升級檔不要刪、要退回去另外下指令;手動刪檔會讓快照還留著那支升級檔的模型。沒查到官方直接講 git revert。取捨:快照與升級檔編號都跟歷史某一版一樣才算還原。https://learn.microsoft.com/en-us/ef/core/managing-schemas/migrations/managing 、https://milanjovanovic.tech/blog/ef-core-migration-rollback
- PRIOR-ART:C# 規定基底類別寫在介面前面,所以只看冒號後第一個。https://learn.microsoft.com/en-us/dotnet/csharp/misc/cs1722
- 其餘兩組接上本 repo 既有的共用函式(接成一行、遮憑證),沒有另查。

機檢:name-collision 正確性-sonnet#P3
機檢:substring-match 正確性-sonnet#P2,資安-sonnet#S2
機檢:control-char 資安-sonnet#S3

## 修前選例(repair=原問題,preserve=要維持的行為)

修前固定版本 9e1ba98c3(第 2 輪被審的那一版)。

| 組 | repair | preserve |
|---|---|---|
| 用名字猜檔 | t_efg_every_file_accounted〈兩組只有一組多一支〉、t_efg_real_same_name_projects、t_efg_pending_only_new_blocks〈指到欠的那個專案〉、t_efg_drop_one_set_or_revert〈快照搬過家〉 | t_efg_every_file_accounted〈只讀到一支照擋〉〈各要各的說明〉、t_efg_reformat_history_quiet |
| 拿掉舊升級檔的出口 | t_efg_drop_one_set_or_revert〈順手刪一支舊的〉〈刪掉的卻是另一支〉〈唯一一支退回去〉 | 同支測試〈還原提交只提醒〉〈有兩支的整組刪光照擋〉、t_efg_snapshot_without_migration |
| 用字面認繼承 | t_efg_orphan_or_shared_base〈註解〉〈三元運算〉〈具名引數〉〈自己也沒有編號標記的子類別〉 | 同支測試〈隔一層繼承的底子不算〉〈少了編號標記照擋〉 |
| 外來文字印出來 | t_efg_undecided_blocks〈路徑夾換行〉〈參數夾換行〉 | 同支測試其餘各種判不出 |
| 憑證名稱清單 | 覆蓋分析那支測試的〈AccountKey〉 | 同支測試〈不是憑證的診斷照印〉 |
