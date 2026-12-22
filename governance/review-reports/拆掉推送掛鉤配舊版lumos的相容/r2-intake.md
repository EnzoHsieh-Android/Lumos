# r2 收貨紀錄(拆掉推送掛鉤配舊版lumos的相容)

## 收貨(2026-12-20,6 席全數交回後一次存檔)

- 六席報告從各自逐字稿取最後一則回覆原樣存檔;正確性席跑過 `report-normalize --write`(只把縮排的等級行搬成頂格,10 處)。
- 機器數條數:正確性 10、邊界 10、整合 12、資源併發 5、回滾 9、架構對齊 5,共 51 條;major 8(正確性 1、整合 4、回滾 2、架構對齊 1),其餘 minor。
- quote-check:六席全錨,沒有要機械重現的引句。
- 席位臨時目錄 `/tmp/lumos-seat-work/拆掉推送掛鉤配舊版lumos的相容/` 收貨時已是空的。

### 編排者自己驗過的觀察

| 觀察 | 指令 | 結果 |
|---|---|---|
| 掛鉤讀 python-path 已經去 `\r` | `grep -n "tr -d '\\r'" scripts/hooks/pre-push` | 第 251、291、296 行命中 |
| 逐 ref 的閘是九道 | 讀 `scripts/hooks/pre-push` 逐 ref 迴圈 | 每支檔有家、筆記形狀、規格閘、代碼審判定、存量漂移、Room 守衛、秘密掃描、介面契約差異、回頭重讀,共九道 |

## 分組

- 組 A 測試清單列不全(i1、i2、h2、c7、c8、b5、s1、s5、h8):第一輪整合 3 已經是 major,這輪又被打穿——同一根因第二次。
- 組 B 彙總計數與三欄舊檔呈現(i3、i4、c5、c6、b2、b3、b4、s3、h3、a4)。
- 組 C 逐 ref 閘數與只推刪除(c3、c4、b1、i5、i6、h4、h5、s4)。
- 組 D 握手失敗的判法與訊息(c1、c2、s2、i7、i8、b7、b8、i9)。
- 組 E 舊掛鉤靠原文字樣、版本號漏加(c10、b9、h6、h7)。
- 組 F 筆記同步與落點(c9、b10、i10、h9、a5)。
- 組 G 回退順序(h1)。
- 組 H 架構一致性(a1、a2、a3)、其他(b6、i11、i12)。

## 先查世界

- 組 A
  - PRIOR-ART:共用的假實作放一處、大家引用,並讓同一組契約測試同時跑真的與假的,假的才不會漂移(Fowler〈ContractTest〉https://martinfowler.com/bliki/ContractTest.html ;共用假實作放在最底層共用處,https://recca0120.github.io/en/2026/04/20/monorepo-shared-fake-testing/ )。採用:所有會被掛鉤叫到的假 lumos 接同一段共用片段,加掃描守衛;不再逐支列舉要改的測試。
  - 排除:在計劃裡逐支列舉會紅的測試——兩輪各漏一批,列舉表會漏。
  - 方向:要換 — 由逐支列舉改成共用片段加掃描守衛(上面兩個網址);不改使用者的裁定,只改做法,不另攤人裁。
- 組 D
  - PRIOR-ART:bash 命令替換只去掉結尾換行,CR 不算換行會留下(Cygwin 郵件串 https://cygwin.com/pipermail/cygwin/2017-September/234367.html );掛鉤既有寫法已經對 python-path 的輸出 `tr -d '\r'`,照用。
- 組 B、C、E、F、G、H:專案內既有做法(治理帳狀態詞、既有閘名清單、舊掛鉤支援的方向),不查外部。

## 去向

全部折進計劃,沒有放行、沒有重現不到的。

| id | 席 | 等級 | 去向 |
|---|---|---|---|
| c1 | 正確性 1 | major | 折:〈範圍〉5 去 `\r` |
| c2 | 正確性 2 | minor | 折:訊息帶離開碼、空輸出寫「沒有輸出」 |
| c3 | 正確性 3 | minor | 折:九道 |
| c4 | 正確性 4 | minor | 折:只推刪除時九道記 skipped |
| c5 | 正確性 5 | minor | 折:全三欄不印其他閘 |
| c6 | 正確性 6 | minor | 折:N、M、遺失、帳只數 blocked |
| c7 | 正確性 7 | minor | 折:〈範圍〉8 hook-api 登記三處 |
| c8 | 正確性 8 | minor | 折:共用假 lumos 片段加守衛 |
| c9 | 正確性 9 | minor | 折:舊計劃 S7 標作廢 |
| c10 | 正確性 10 | minor | 折:舊掛鉤字樣守衛 S12 |
| b1 | 邊界 F1 | minor | 折:九道 |
| b2 | 邊界 F2 | minor | 折:只數 blocked |
| b3 | 邊界 F3a | minor | 折:全三欄不印其他閘 |
| b4 | 邊界 F3b | minor | 折:三欄句子原樣印 |
| b5 | 邊界 F4 | minor | 折:〈範圍〉9 改 secev 那支、子集加關鍵字 |
| b6 | 邊界 F5 | minor | 折:規格閘沒有知識庫先判再叫、記 skipped |
| b7 | 邊界 F6 | minor | 折:訊息帶離開碼、消費專案寫 lumos update |
| b8 | 邊界 F7 | minor | 折:寫明只推刪除也握手與替代做法 |
| b9 | 邊界 F8 | minor | 折:S12 |
| b10 | 邊界 F9 | minor | 折:〈範圍〉8 點名兩份進行中計劃與家筆記各行 |
| i1 | 整合 1 | major | 折:共用假 lumos 片段加守衛、子集改到實作後 |
| i2 | 整合 2 | major | 折:〈範圍〉8 hook-api 登記三處 |
| i3 | 整合 3 | major | 折:只數 blocked |
| i4 | 整合 4 | major | 折:三欄句子原樣印 |
| i5 | 整合 5 | minor | 折:九道 |
| i6 | 整合 6 | minor | 折:只推刪除記 skipped |
| i7 | 整合 7 | minor | 折:第二行分本 repo 與消費專案 |
| i8 | 整合 8 | minor | 折:訊息帶離開碼 |
| i9 | 整合 9 | minor | 折:〈範圍〉6 沒擋下的那一句 |
| i10 | 整合 10 | minor | 折:作廢與改綁分兩種 |
| i11 | 整合 11 | minor | 折:〈不做〉改寫保留探針的理由 |
| i12 | 整合 12 | minor | 折:〈實務隱患〉CI 時限刷新耗時表 |
| s1 | 資源併發 1 | minor | 折:共用假 lumos 片段加守衛 |
| s2 | 資源併發 2 | minor | 折:lumos 跑壞另一句,不說版本對不上 |
| s3 | 資源併發 3 | minor | 折:全三欄不印、只推刪除記 skipped |
| s4 | 資源併發 4 | minor | 折:九道 |
| s5 | 資源併發 5 | minor | 折:S9 新守衛有名有條款 |
| h1 | 回滾 1 | major | 折:〈回退〉改兩步 |
| h2 | 回滾 2 | major | 折:共用假 lumos 片段加守衛 |
| h3 | 回滾 3 | minor | 折:三欄句子原樣印 |
| h4 | 回滾 4 | minor | 折:只推刪除記 skipped |
| h5 | 回滾 5 | minor | 折:九道 |
| h6 | 回滾 6 | minor | 折:S12 |
| h7 | 回滾 7 | minor | 折:S10 旗標指紋守衛 |
| h8 | 回滾 8 | minor | 折:S3 測試對寫死句子斷言 |
| h9 | 回滾 9 | minor | 折:〈範圍〉8 進行中計劃散文改寫 |
| a1 | 架構對齊 1 | major | 折:中文名統一、S8 雙向核對三處 |
| a2 | 架構對齊 2 | minor | 折:`pp_record_gate` 參數順序比照 |
| a3 | 架構對齊 3 | minor | 折:狀態詞改 blocked、passed、skipped |
| a4 | 架構對齊 4 | minor | 折:三欄句子原樣印 |
| a5 | 架構對齊 5 | minor | 折:新 WHY 寫進 bound-tests-gate |
