# r1 收貨與判讀

preflight-4: ran

## 首輪前掃(派審前,語意類)

- 編號會不會被拿來去重:修改前「編號沒有被拿來去重」→ 修改後「治理帳統計會用,撞號只影響統計、不影響擋不擋」。
- 重做合併再比需要的 git 版本:修改前 2.35 → 修改後 2.36(對過發行說明)。

## 收貨

- 六席都是 `claude-sonnet-5-6`(各席自報)。報告從逐字稿存檔,已是正規格式。
- 引句:五席全部錨定;整合席 F5 有一句錨不到,見下表。
- 引用:只有架構對齊席 1 個不存在,是計劃要新建的 `scripts/secret_scan_guard.py`,不是壞引用。
- 發現共 40 條:major 22、minor 18。全部折入,沒有放行,沒有重現不到的。

| 發現 | 怎麼重現 | 結果 |
|---|---|---|
| 整合F5 | 引句多了「系統」、「照舊」前後順序不同,原文是條款 S8。直接看 `scripts/lumos` 的 `_SS_INSTALL_NOTE`:寫「裝 8.19.0 以上」,而改前的計劃要求 8.30.1 | HIT,採信 |

## 分組與處置

| 組 | 根因 | 發現 | 處置 |
|---|---|---|---|
| A | 靠工具認壓縮檔,而工具會靜默 | 正確性F2、F3、F4;邊界F2、F3、F7;資源F4 | 換做法:lumos 自己解開 |
| B | 掃不了的內容沒有出路 | 邊界F5;回滾F4 | 換做法:當成一筆命中,可逐筆放行 |
| C | 靠工具數合併提交 | 正確性F5、F7;邊界F1;資源F2、F5 | 換做法:lumos 自己取出內容 |
| D | 探針的值與放法不可靠、會碰到使用者倉庫 | 正確性F1、F8;邊界F4、F6;資源F1、F6 | 固定值、完整路徑、清掉 git 變數、設上限 |
| E | 對外查詢會停下等人 | 資源F3 | 關掉詢問、逾時收整組 |
| F | 舊格式編號已在分支歷史 | 整合F1;回滾F1 | 一次性逐筆放行加公告 |
| G | 關掉閘與還原走不通 | 正確性F6;回滾F2、F3 | 主線關了就回 0;回退改成步驟 |
| H | 模組邊界與清單同步 | 架構對齊F1、F2、F3、F4、F5、F6;整合F4 | 照既有模組的邊界寫明 |
| I | 別的專案更新、既有測試與舊條款 | 整合F2、F3 | 訊息講要更新兩次;新增一節 |
| J | 文字與訊息 | 整合F5、F6;正確性F9;回滾F5、F6 | 逐條改 |

機檢:git-range 整合-sonnet#F1,回滾-sonnet#F1
機檢:subprocess-timeout 資源-sonnet#F3
機檢:json-text-parity 架構對齊-sonnet#F5
機檢:exit-code 正確性-sonnet#F6,回滾-sonnet#F2

## 先查世界

- A PRIOR-ART: 查 gitleaks 與 trufflehog 對壓縮檔的限制(深度、大小、時間)。兩家都有上限參數,但沒查到「因上限或壞檔而沒看」會不會講出來,trufflehog 的議題顯示有版本只印斷線。所以不靠工具,自己解開並自己數。Python 官方說明提醒解壓炸彈要自己限量。https://github.com/gitleaks/gitleaks 、https://github-redirect.dependabot.com/trufflesecurity/trufflehog/issues/2505 、https://docs.python.org/3/library/zipfile.html
- B PRIOR-ART: 沒查到同類工具把「看不到」做成可放行的一筆。沿用本專案介面契約閘的既有做法。查過的詞:unscannable files report、archive skipped silently。
- C PRIOR-ART: git 官方文件的重做合併再比,以及物件目錄與屬性來源兩個變數。https://git-scm.com/docs/git-diff-tree 、https://git-scm.com/docs/git
- D PRIOR-ART: 防毒軟體的公認無害測試檔。同一批資料也提醒:沒偵測到是訊號,不是證明,所以計劃的限制寫明探針只證明「這幾種有在抓」。掛鉤裡碰別的倉庫要先清 git 變數:https://lore.kernel.org/git/pull.1457.git.1673171924727.gitgitgadget@gmail.com/ 、https://en.wikipedia.org/wiki/EICAR_test_file
- E PRIOR-ART: git 官方文件的關閉終端機詢問變數。https://git-scm.com/docs/git
- F PRIOR-ART: gitleaks 與 detect-secrets 都用「既有清單」處理開啟前的舊命中,detect-secrets 另要求逐筆標真假。有人把還有效的金鑰一起收進清單而壓掉告警,所以這裡只收種類與欄位都對得上的。沒查到有人處理「還沒合併的分支」。https://dev.to/dwoitzik/the-gitleaks-baselinejson-that-suppressed-live-production-secrets-528a 、https://github.com/gitleaks/gitleaks
- G、H、I、J:本專案內部的規矩與文字,沒有外部做法可查。

## 小實驗(2026-12-26,gitleaks 8.30.1、git 2.54.0,機器負載 20 到 40)

| 要確認的事 | 結果 |
|---|---|
| 假金鑰放完整路徑,看得出工具照資料夾略過 | 六個路徑中,`node_modules`、`vendor`、圖片、鎖定檔四個沒抓到,一般檔兩個抓到 |
| 隨機的貼邊值可不可靠 | 4,500 個單個漏抓 28%;1,500 組三個一組,33 組全漏;8 字正常編號 1,500 個沒有誤報 |
| 固定值可不可靠 | 40 個裡抓到 28 個,值固定所以每次相同 |
| 標準庫能不能認出壞檔 | 截斷 zip、內容壞的 zip、加密 zip、截斷 gz 都會報錯 |
| 解壓炸彈 | 200 MiB 的 gz 讀到 64 MiB 就停,0.02 秒 |
| 重做合併的輸出 | 每一筆合併都有標頭;只改權限、改名時前後內容編號相同;三個來源只有標頭、沒有內容 |
| 暫存物件導到別處 | 真倉庫的物件資料夾沒有多東西 |
| 使用者設定的合併程式 | 預設會被執行;屬性來源指到空樹後沒有執行 |
| 重做合併的時間 | 主線最近 100 筆逐筆做:中位 0.06 秒、最慢 3.6 秒、27 筆超過 1 秒;一次交給 git 做完是 27.6 秒 |

## 折入後的前後核對

另派一個沒參與的代理(自報 `claude-sonnet-5-6`)拿改前、改後與六份報告核對:40 條沒有整條漏掉;另指出 22 處前後說法沒跟上或只改了一半,都已改齊,沒有新增機制。補做一個實驗:檔名是 bz2、zst、lz4、7z、rar、zip、gz、tar 的探針,工具抓不到但不印錯誤行。
