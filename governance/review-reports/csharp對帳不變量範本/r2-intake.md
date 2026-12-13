# csharp對帳不變量範本 r2 收貨紀錄

preflight-4: ran

## 收貨核對

- 四席報告原樣存檔;report-normalize 四份都已是正規化格式;quote-check 四份全數錨定;refcheck 沒有 missing。
- `git reflog -3` 只有編排者自己的三個提交,席位沒動 repo;兩席實跑用的臨時目錄都自報已刪。
- 編號:正確性席 c1–c3、邊界可執行席 b1–b8、整合同步席 i1–i6、架構對齊席 a1–a3(各報告的第 N 條)。
- 回歸判定:r2 的 20 條裡,i5/b7/a1/c3 末段「失敗名取最後一段不用修」是 r1 折入 a4 時編排者寫錯既有程式的現況;c2/b1/i1「範例與三個圍欄衝突」是 r1 折入 i7 時新加的句子造成。其餘是 r1 沒審到的面。

## 重現表

| id | 命令 | 結果 |
|---|---|---|
| c1 | 讀兩席實測(正確性席探針 4 條執行緒、邊界席 6 條、單例帳本 L00 紅) | HIT(席位實跑,兩席獨立一致);折入後八個 `Sample` 都帶 `threads: 1`,十三種情境紅綠不變 |
| b1 | 讀計劃:範圍 2 要求附範例、S3 與範圍 4 寫死三個圍欄、`_csperf_fences` 只依語言回清單 | HIT:照字面會多一個 csharp 圍欄 |
| c3 | 範本副本拿掉 `#nullable enable`,夾具 `Nullable=disable`、`TreatWarningsAsErrors=true` 建置 | HIT:兩個 CS8632 建置失敗;加回後 0 error |
| i5 | 讀 `_arch_tpl_cs_dotnet_test` | HIT:已有 `split(".")[-1]` 與 `extra` 參數,計劃說要修是錯的 |
| b8 | 讀觸發判斷迴圈 | HIT:先以 `_PITFALL_DIFF_TEST_PAT` 排除整支檔,`tests/` 目錄排除、`X.Tests/` 不排除 |
| b2 | 讀範本產生器 `Ops` | HIT:同一筆可重複產生同沖正編號的 `ReverseOp` |

## 處置

| id | 等級 | 去向 | 怎麼折 |
|---|---|---|---|
| c1 | major | 折 | 八條性質都設 `threads: 1`;使用前提寫原因;形狀守衛與 S3 檢查 |
| c2 | minor | 折 | 同 b1 |
| c3 | minor | 折 | ③ 開頭 `#nullable enable`;夾具改 Nullable 關閉加警告當錯誤;形狀守衛檢查 |
| b1 | major | 折 | 轉接範例寫成 ② 圍欄裡的註解,固定三個圍欄 |
| b2 | minor | 折 | 假設改成「同一個沖正編號可能重送」;轉接契約寫重送不丟例外;限制 L05 那句同步 |
| b3 | minor | 折 | 轉接契約:工廠每次回全新實例、`Balance` 對沒入帳的帳戶回 0 |
| b4 | minor | 折 | 同 c3 |
| b5 | minor | 折 | 轉接層用完整名稱;容差方向要連產生器那一種一起改;對帳金額可能為 0 或負寫進假設 |
| b6 | minor | 折 | 新增還原與建置小輔助、三種結果;跑不起來算紅、不比預期值表;S4 與預期值表加一列 |
| b7 | minor | 折 | 同 i5 |
| b8 | minor | 折 | 實務隱患改寫成依路徑而定 |
| i1 | minor | 折 | 同 b1 |
| i2 | minor | 折 | 效能檢核目錄那格補對帳兩題子句 |
| i3 | minor | 折 | 同步清單加 README 那段 |
| i4 | minor | 折 | 回退「只拿掉題目」補改回指入句與 README |
| i5 | minor | 折 | 範圍 3 改成「既有擷取不改」,語言變數只由這支經新參數傳入 |
| i6 | minor | 折 | 範圍 5 寫明測試說明寫進哪兩個家;新 WHY 帶 `[test:t_csharp_t4_recon_dotnet]` |
| a1 | minor | 折 | 同 i5;既有呼叫端子程序環境不變、docstring 改寫 |
| a2 | minor | 折 | 加 REVISIT:夾具到兩個類別以上或要第二份夾具就搬成獨立檔另開節點 |
| a3 | minor | 折 | 測試改名 `t_cs_ledger_recon_*`、`t_csharp_t4_recon_*`,常數 `_CS_LEDGER_RECON_QIDS`,觸發字具名常數 `_CS_LEDGER_WHEN`、`_CS_RECON_WHEN` |

## 先查世界

- PRIOR-ART: 並行迭代(c1)——CsCheck README 寫 `Sample` 預設多執行緒、提供 `threads` 參數(https://github.com/AnthonyLloyd/CsCheck);性質測試共用可變狀態會讓反例不可重現,是性質測試的通則(同 r1 引的 CsCheck 作者文 https://anthonylloyd.github.io/blog/2024/07/07/cscheck-happy-state)。採用:範本一律 `threads: 1`,以可重現換速度,實測整套仍約一分鐘。
- PRIOR-ART: nullable(c3)——`#nullable enable` 是檔案層指示詞,覆寫專案設定(https://learn.microsoft.com/dotnet/csharp/language-reference/preprocessor-directives#nullable-context);採用:③ 開頭加這行。
- PRIOR-ART: 其餘(圍欄、轉接契約、同步清單、命名)——專案內前例與文件,不查世界。
- 方向:對 — 兩輪的 major 都不同族(r1 是判準與編譯前提,r2 是執行緒與圍欄數),沒有同一根因連兩輪。
