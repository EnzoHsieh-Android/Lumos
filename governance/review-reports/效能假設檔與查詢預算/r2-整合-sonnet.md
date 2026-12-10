severity: major

# 設計審報告:效能假設檔與查詢預算(第 2 輪,整合與知識同步鏡頭)

已逐節讀完全文:摘要、白話、為什麼、現況、範圍 1–14、之後才能升成擋、落地順序、不做、實務隱患、要人裁、依據來源、實驗證據存哪、舊否決比對、驗收條款、預期值表、回退、審計修正紀錄、對不上。

**已讀、無 finding 的部分:**
- 文件內部交叉引用:範圍編號、〈要人裁〉第 2、8、9 項、各節名、各條款的 `[scope:N]` 都指得到,且 1 至 14 每個範圍至少有一條條款。
- 既有程式的接點:找外部工具(`_lint_wt_resolve_tool`)、清外來文字(`_out_clean`)、「擋下:」出口(`_say_block`)、指令說明表(`HELP_WHEN`)、`t_command_index_complete`、`t_every_subcommand_has_when`、`t_docs_command_count` 與測試自動收集,都跟計劃說的長相一致。
- 〈現況〉對 `cs-data`、`sql-nplus1`、csharp規則包那筆 BenchmarkDotNet 否決的描述屬實。
- Macrobenchmark 那篇的作廢行與拆行已在設計提交裡。
- 依據來源表的數字我抽查了 exp1、2、3、4、5、5-big、6、7、8、9、12、13、14,以及 iface 的 781 次與 1407 次。數字都跟原始輸出對得上,沒有發現不符。

## F1
severity: major
blocking: 是。照字面實作,「profile 輸出可交給 calibrate」這條鏈會被提醒行弄壞。
引句:「`profile` 本來就只輸出 JSON」
引句:「輪廓的那張表 0 列、`gaps` 記是哪一種、印一行提醒並回 0」
範圍 14 說 `profile` 只輸出 JSON。S22 又要求同一次執行「印一行提醒」,沒有假設檔時還要印一行「這個專案沒有效能假設檔」。
spec 沒說這些行走哪個串流。若走標準輸出,`lumos perf-assume profile --live > p.json` 就不是合法 JSON,`calibrate --measured p.json` 回 2。沒有假設檔時 `profile --source assumptions` 甚至完全沒有 JSON。
repo 既有慣例是 `--json` 下標準輸出只有一份 JSON,提醒放 hints 欄或標準錯誤(`scripts/test_lumos.py` 的 S8 那組斷言)。

## F2
severity: major
blocking: 是。「一律標明依假設成立」是這份計劃最核心的防誤用合約,JSON 路徑沒有被定義。
引句:「輸出每一行開頭帶「依假設成立」字樣」
引句:「`check`、`budget`、`calibrate` 收 `--json`」
範圍 14 要求 `budget` 收 `--json`,但全文沒有定義 JSON 的形狀。「每一行開頭」在 JSON 裡沒有對應物。〈實務隱患〉的「假設被當成事實」對策靠的就是這四個字。
實作者做出不帶標記的 JSON,字面上沒有違反任何條款,因為 S8、S9 只驗文字輸出。JSON 正是最容易被腳本當證據轉手的格式。

## F3
severity: major
blocking: 是。範圍 6 套用範圍 9 的規則,會讓 C# 主棧的查詢文字全部被擋掉,而數字型字面值反而漏過。
引句:「查詢文字照範圍 9 的文字規則決定能不能輸出。」
引句:「有註解、單引號或 `@` 的不輸出文字」
範圍 9 的 `@` 規則依據是「資料庫已經把常數換成參數符號($1)」。本機指標檔轉接讀的是應用程式端的 `db.query.text`,參數符號正是 `@`。
file: `governance/review-reports/效能假設檔與查詢預算/evidence/raw/12-builtin-summary.md`:實驗 12 的查詢文字有 `@__o_Id_0`、`@__email_0`、`@__min_0`。
所以 EF Core 加 Npgsql 的查詢幾乎每一條都含 `@`,範圍 6 的輸出文字與摘要會全部是空值。S12 沒有測到這一點。
反方向的洞:應用端文字沒有經過資料庫端的正規化,內嵌的數字字面值(例如 `where phone = 0912345678`)不含 `/*`、`--`、單引號、`@`,會被原樣輸出。這跟〈實務隱患〉個資那條「查詢文字只收參數化後的版本」不符。範圍 6 沒有定義任何正規化步驟。

## F4
severity: major
blocking: 是。第三階段兩條路進來的「那道固定查詢」沒有定義,而且規則互相矛盾。
引句:「匯出檔的欄數跟那道固定查詢對不上(例如拿別的查詢匯出的)回 2 並印「擋下:」」
引句:「匯出檔沒有這兩欄就填空並寫原因」
全文沒有列出那道查詢的欄位、順序和標記欄。範圍 12 又說它「連同上次重設時間與被擠掉的次數」。實驗 14 的 D5 顯示這兩個值在另一個檢視 `pg_stat_statements_info` 裡,H1 的彙總查詢也沒帶它們。
「欄數對不上就擋」跟「沒有這兩欄就填空」不能同時成立。S16 的匯出檔輸入(五列)沒有欄位定義就造不出來。
同一個缺口還有:`--live` 與 `--file` 都沒給、同時給、或 `pg-table-sizes` 不帶 `--live` 時,結束碼與訊息沒定義。

## F5
severity: major
blocking: 是。合成 psql 版本前提沒寫,舊版用戶端會在沒有任何錯誤的情況下丟掉前面幾道查詢的結果。
引句:「每次取數只起一個 `psql` 子程序。」
引句:「每道查詢尾端帶一個固定記號的註解,每列第一欄是固定的標記字,用來分辨是哪一道回來的。」
工具把角色檢查、累計統計、表大小三道查詢放進同一個 `-c` 字串送出。
file: PostgreSQL 14 官方文件 app-psql 的 `-c` 說明:「psql only prints the result of the last SQL command in the string」(我用網頁查證)。實驗 14 用的是 psql 18,印出全部結果;15 版起才改。
用戶端是 14 以下時,只剩最後一道的結果,角色檢查的列消失。spec 沒定義「缺少標記列」時怎麼辦。
照字面,角色檢查被略過,沒有統計角色的帳號的佔位文字風險就失去那一道防線。spec 沒有要求偵測用戶端版本,也沒有「缺列就算失敗」的規則。

## F6
severity: minor
blocking: 否。只影響診斷。
引句:「交易總逾時這個設定在 18 上實跑過;哪一版開始有沒查到,這份計劃只做 18」
假設檔要求 `engine_major`,但 `--live` 完全不看它。我在容器實跑:
```
postgres:16-alpine, psql 16:
$ psql -X -w -q -At --csv -v ON_ERROR_STOP=1 -v VERBOSITY=sqlstate -c "BEGIN TRANSACTION READ ONLY; SET LOCAL statement_timeout='5s'; SET LOCAL lock_timeout='1s'; SET LOCAL transaction_timeout='10s'; select 1; COMMIT;"
ERROR:  42704   rc=1
postgres:17-alpine: 1   rc=0
```
所以連 16 以下的伺服器一律歸成「其他失敗 42704」,使用者看不出原因。`pg_stat_statements_info` 要 14 以上也有同樣的問題。

## F7
severity: minor
blocking: 否。
引句:「並截到 120 個字」
引句:「名字不超過 120 個字」
我實跑既有函式:`_out_clean("x"*300, 120)` 回傳長度 121,因為它會在截斷處補「…」。照字面實作並用既有函式,S37 的「不超過 120 個字」會差一個字,測試或 spec 擇一要改。

## F8
severity: minor
blocking: 否。
引句:「表大小(一般表與分割母表,不含系統與暫存的結構描述,最多 2000 列)」
排序沒寫。實驗 14 的 E1 腳本用的是 `order by 1,2 limit 2000`,也就是按名字截,超過 2000 張表時最大的表可能被切掉,校正會誤報「沒有實測」。spec 應寫明按大小排。

## F9
severity: minor
blocking: 否。
引句:「`source` 改成 `measured`」
本機指標檔可能只是開發機上的 30 秒量測。建議修改照樣把來源改成 `measured`,之後 S5 的「實測不提醒過期」就永遠不再提醒。`pg-table-sizes` 取的 `reltuples` 也只是估計值。

## F10
severity: minor
blocking: 否。
引句:「`distinct`(絕對數,或 0 到 1 之間代表佔列數的比例)」
值剛好是 1(或 `1.0`)時有兩種讀法。數字規則只要求有限且不小於 0,`null_frac: 7` 也會通過 `check`。

## 風險類逐類

| 風險類 | 結論 |
|---|---|
| 對外連線:連線資訊外洩 | 帳密只從環境取,命令列不帶連線參數,失敗不回顯原始輸出,設計合理。成功時 psql 的標準錯誤輸出怎麼處理沒寫,僅是缺口,不構成 finding。 |
| 查詢文字敏感內容 | 資料庫端那條路由規則看字元是保守的,可用;範圍 6 的問題見 F3。 |
| 唯讀繞過 | 實驗 14 的 B1–B3 支持「唯讀寫在同一個交易裡」,我沒找到繞過字面規格的路徑,無 finding。 |
| 對正式庫的負載 | 語句 5 秒、交易 10 秒、子程序 20 秒有界。⚠ `pg_stat_statements()` 掃描期間持有共享鎖,我沒有實驗驗證它對「首次出現的查詢」的影響,請編排者決定要不要補驗。 |
| 併發 | 兩個人同時跑是兩條各自的唯讀連線,spec 已寫明,無 finding。 |
| 效能 / 資源 | 子程序結束後等待收掉有寫。輸出大小只在客戶端截 2000 字,SQL 端沒有限制;受 20 秒時限約束,不列 finding。 |
| 回滾 | 順序、技能節撤除步驟都有寫,無 finding。 |

起過並已移除的容器:`lumos-seat-zh-pg16`(postgres:16-alpine)、`lumos-seat-zh-pg17`(postgres:17-alpine)。兩者都綁 127.0.0.1,用的是本機既有映像,沒有拉新映像。

最嚴重 severity 是 major,blocking 共 5 條(F1–F5)。
