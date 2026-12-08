severity: major

整合與知識同步鏡頭,r1。已讀完整份凍結快照:摘要、白話、為什麼、現況、範圍 1–12、之後才能升成擋、落地順序、不做、實務隱患、要人裁、依據來源、實驗證據存哪、舊否決比對、驗收條款、預期值表、回退、對不上。

**各節狀況**
- 白話、為什麼、不做、回退:已讀,無 finding。
- 〈依據來源〉抽查實驗 1、2、3、4、5、7、8、9、10、11、12 的原始輸出,數字都對得上。例如實驗 3 的 2/8、8/8、6/8 與 23/24,196.8 倍寫成 197;實驗 8 的 3、7、8 種;實驗 5 的 14、9、4 次。這幾列無 finding。實驗 13 另見 F1、F2、F8。
- 文件內部交叉引用(範圍 N、〈要人裁〉第 N 項、〈舊否決比對〉、〈之後才能升成擋〉)目標都存在。
- 既有程式碼的假設都成立:`cs-data`、`sql-nplus1` 的 `needs_backing`,csharp規則包的否決那筆,`lumos rejections`,`gov --stats`。Macrobenchmark退步提醒那篇的作廢行與拆出行也已核對,正是 spec 描述的樣子。

---

F1
severity: major
blocking: 是。照字面做出來的唯讀防線,會被專案自己的服務檔靜默蓋掉,語句逾時也一起失效。
引句:「連線選項帶唯讀交易、語句逾時 5 秒、等鎖逾時 1 秒;連線逾時 5 秒;整個子程序 15 秒沒回來就放棄。」
- spec 同時要求連線資訊只走 libpq 環境與服務名,技能節還教「連線服務名加密碼檔」,S23 又要求命令列不含連線字串。
- 在這些限制下,只剩 `PGOPTIONS` 環境變數能把唯讀與逾時帶進連線。這個機制 spec 沒寫明。若改用 `-c "SET …"`,又違反「只發三道 SELECT」。
- 服務檔裡的 `options=` 優先於 `PGOPTIONS`,而且沒有任何訊息。S23 用假 `psql` 記命令列參數,看不到這個覆蓋。
- 實跑 PostgreSQL 18.6 容器:
```
服務檔含 options=-c default_transaction_read_only=off,PGOPTIONS 設唯讀+逾時5000:
  show default_transaction_read_only; show statement_timeout  =>  off / 0
服務檔不含 options:  =>  on / 5s
```
- 專案自己設的 `PGOPTIONS` 要合併還是覆蓋,spec 也沒寫。
- 主防線仍是寫死的 SELECT,所以這條只剩負載面的後果:5 秒語句逾時不見了,對正式庫的負載保護掉了一層。

F2
severity: major
blocking: 是。`~/.psqlrc` 會在 `psql -c` 之前執行,spec 沒要求 `-X`。
引句:「這是第二層:擋得住直接寫入,但同一條連線可以把唯讀關掉(實驗 13),所以不能只靠它。」
- 使用者家目錄或 `PSQLRC` 指向的檔案,內容會在工具的查詢之前執行。
- 實跑:`PSQLRC=/tmp/rc`,內容為 `set default_transaction_read_only=off; \echo RC-RAN`。
```
psql -Atc "show default_transaction_read_only"      => RC-RAN / off
psql -X -Atc "show default_transaction_read_only"   => on
```
- 沒帶 `-X`,第二層會被使用者環境關掉。連線選項要怎麼帶、`psql` 要帶哪些固定旗標(`-X`、`-w`、`-At` 等),spec 全沒寫,S23 也沒驗。

F3
severity: major
blocking: 是。`psql` 缺 `-w` 會在互動終端機卡在密碼提示,直到 15 秒被殺。
引句:「連線資訊只從環境拿(libpq 的標準環境變數或連線服務名,由專案的環境提供)。」
- 環境沒給密碼、伺服器要驗證時,有終端機的 `psql` 會開 `/dev/tty` 問密碼。這正是「工具不收密碼」要防的事。
- 實跑(`docker exec -t`,`<id>` 為本次實驗容器名):
```
timeout 4 psql -h <ip> -U ro … </dev/null   =>  rc=124(卡在 Password 提示)
psql -w …                                   =>  rc=2,fe_sendauth: no password supplied
```
- 沒有 `-w`,「撈不到就說沒有」那條路徑到不了,只會落成「逾時」,使用者還看到密碼提示。

F4
severity: major
blocking: 是。查詢文字過濾只擋信箱樣式,SQL 註解裡的內容照樣輸出。
引句:「查詢文字裡出現看起來像信箱的字面值(`@` 前後都有非空白字元、後段含一個點)時,那一列不輸出查詢文字、只留次數,並在 `gaps` 記一筆。」
- 另一條:「查詢文字只收資料操作指令的(SELECT、INSERT、UPDATE、DELETE、MERGE 與 WITH 開頭、資料庫已把常數換成參數符號的)」。
- 資料庫只把常數換成參數符號,不碰註解。實跑:
```
select 1 /* traceparent='00-abc',user_token='tok_live_9f8e' */
=> pg_stat_statements 存成:select $1 /* traceparent='00-abc',user_token='tok_live_9f8e' */   calls=2
```
- 開頭註解會被資料庫去掉,尾端註解原樣保留。
- sqlcommenter、marginalia 這類框架預設在 SELECT 後面附註解,內含追蹤編號與使用者代號。
- 這串文字以 SELECT 開頭、沒有 `@`,照 spec 會原樣印進輪廓輸出,輪廓檔又是 `--measured` 的輸入,可能被存下來。
- 這正是派工詞追問的「查詢文字裡的敏感內容」。

F5
severity: major
blocking: 是。權限不足時資料庫不報錯,而是回一堆佔位列,spec 的偵測與分類接不上。
引句:「環境沒有連線資訊、沒裝 `psql`、連不上、逾時、權限不足:輪廓不輸出任何列,`gaps` 記是哪一種,印一行提醒,結束碼 0。」
- 實跑:沒有 `pg_read_all_stats` 的角色查 `pg_stat_statements`,rc=0,回 12 列,`query` 都是 `<insufficient privilege>`。這與實驗 13 的 C1 一致。
- 範圍 12 的第三道查詢只查超級使用者與寫入權,沒查是否為 `pg_read_all_stats` 成員。
- 後果:這些列通過「資料操作指令開頭」過濾後變成「只留次數」的工具類列,被當成真資料輸出。次數是混合的,也沒有任何一列說「權限不足」。
- 另外,`pg_stat_statements` 擴充沒裝時會報 relation 不存在,也不在列出的分類裡。
- 分類靠什麼判也沒寫:`psql` 的訊息會依語系翻譯,spec 沒說用結束碼、SQLSTATE 還是固定語系。
- S22、S25 都沒涵蓋權限不足與擴充缺失。

F6
severity: major
blocking: 是。`--source pg-table-sizes` 沒有輸出格式,校正比對讀不到它。
引句:「不管來源,一律輸出同樣兩張表(JSON):」
- 範圍 3 只定義端點流量輪廓與查詢統計輪廓兩張表,欄位清單裡沒有「表的列數、頁數」。
- 引句:「另加一個同樣只能 `--live` 的轉接 `--source pg-table-sizes`,撈每張表的估計列數與頁數,給校正比對對假設檔的資料表量級」。這個轉接的輸出沒有落腳處,摘要卻把它算成第四個轉接。
- 原型(`evidence/iface/profile_iface.py.txt`)也沒做這個轉接。
- 範圍 10 要把建議修改的日期改成「輪廓的時間窗結束日」,表大小是時間點快照,沒有時間窗。
- 表名對應規則也沒寫:`pg_class` 給的是 schema 加表名,假設檔的鍵是什麼形式。
- 實作者得自創第三張表與欄位,S17 也沒有表大小的案例。

F7
severity: major
blocking: 是。校正比對與 S17 的每秒次數規則缺少「預期值」和「上下界」。
引句:「實測落在宣告的上下界之外。」
- 範圍 1 只有資料表有列數下界、預期、上界。端點只有「平常每秒次數與尖峰每秒次數」,沒有上下界,也沒有預期值。
- 引句:「當實測的列數或每秒次數超過預期值的 3 倍、或落在上下界之外時,`lumos perf-assume calibrate` 應 印提醒並把低估排在高估之前」。照字面,每秒次數沒有上下界可比。
- 實測用平常還是尖峰比,哪一個當「預期值」,也沒定。
- 資料庫累計統計的轉接沒有端點歸屬,對端點流量校正是空的。範圍 12 的表大小轉接只對得上資料表。

F8
severity: major
blocking: 是。第三階段承諾的技能節沒有任何範圍項建立它,也沒有條款守它。
引句:「**技能節要求專案給一個只能讀統計的資料庫角色**(PostgreSQL 預設角色 `pg_read_all_stats` 的成員、沒有任何業務表的權限)。」
- 範圍 5(第一階段)與範圍 8(第二階段)是僅有的兩個技能節。
- 範圍 9、10、12 要靠技能節教:建只讀統計角色、連線服務名加密碼檔、匯出前確認信箱樣式字面值。S26 也要「照技能節建一個只能讀統計的角色」。
- 但沒有任何一項說第三階段新增或更新哪個技能節,也沒有任何 `[test:]` 守它。S11 的測試只守〈照假設檔寫查詢預算〉。
- S11 要求寫明「三支指令」,第三階段上線後指令與旗標都多了(calibrate、`--live`),沒人負責更新那一節。
- 〈落地順序〉第三階段與〈回退〉都提到技能節,但〈範圍〉沒有對應項。

F9
severity: major
blocking: 是。第三階段幾道承重防線沒有任何驗收條款或預期值。
- 範圍 9 的信箱樣式過濾,是〈實務隱患〉個資節的緩解措施,S16 只測 `DISCARD ALL`,沒有條款守它。
- 範圍 12 的超級使用者或寫入權提醒(第三層)沒有條款。
- `--no-query-text` 旗標沒有條款。
- 「估計列數為負值當缺值、不當 0」沒有條款。S22 只測連不上時的缺值。
- 撈不到的分類只有 S22(沒連線資訊、沒 psql)與 S25(連不上、逾時),缺權限不足(見 F5)。
- 這些是派工詞指定追問的唯讀防線與敏感內容。照 spec 實作可以全部省略,條款檢查也不會紅。

F10
severity: major
blocking: 是。S19 綁的測試守不到它宣稱的第二節。
引句:「當讀技能檔那兩節時,它們 應 寫明只給查詢文字判讀不穩、假設檔讓答案變穩、估計計畫錯時判讀會跟著錯這三件事。」
- S19 綁 `t_csharp_idioms_perf_assume_section`,與 S11 同一支,屬第一階段。
- 範圍 8〈造一個有鑑別力的測試資料庫〉與「估計計畫」概念要到第二階段才出現,S21 另有自己的測試 `t_csharp_idioms_perf_testdb_section`。
- 第一階段做完時,S19 要求「那兩節」,第二節還不存在,測試不是紅就是只守一節。
- 「估計計畫錯時判讀會跟著錯」這句在第一階段那節裡沒有可講的前提。
- 範圍 11 寫「隨範圍 5、8 的技能節落地」,測試與階段沒對上。

F11
severity: major
blocking: 是。S1 預期值引的樣本檔,按 spec 自己的規則是格式錯。
引句:「來源三態 `assumed`(假設)、`estimated`(估算,例如照類似系統推)、`measured`(實測);日期是 `YYYY-MM-DD`。」
- 預期值表 S1 的來源欄寫:設計(樣本檔 `iface/assumptions.sample.json`),預期是「沒有格式錯」。
- 該樣本檔每一筆的 `source` 是 `"guess"` 或 `"analogous-system"`,不是三態。
- S2 的預期值表又寫「來源寫成 `guess` → 列出那一筆、結束碼非零」。
- 樣本檔還有 spec 沒定義的鍵名(`rows.low/expected/high`、`rps.typical/peak`、`max_queries_per_request`、`latency_budget_ms`、`skew.top_values`)。
- 假設檔的 JSON 欄位名 spec 全文沒寫,只能從這份樣本檔猜。照樣本做會違反 S2,照 spec 做又沒有鍵名可用。

F12
severity: major
blocking: 是。本機指標檔與匯出檔兩種輸入格式沒有定義,S12、S16 的預期值也重現不了。
引句:「讀應用程式自己寫出的逐筆量測(請求耗時含路由樣板、每道命令耗時、請求對路由的對照),填兩張表」
- 範圍 6、9 都沒有給輸入檔的欄位與結構。
- 原型是自訂記錄(`kind` 為 `metric`、`dbcmd`、`req`,見 `profile_iface.py.txt`)。
- 範圍 6 又寫「官方量測套件的舊欄位名(`db.system`、`db.name`、`db.statement`)在轉接裡對照成現行名」,與「應用程式自己寫出」不一致,不知道讀的是哪一種檔。
- 實驗證據明寫沒存量測原始檔與統計匯出的 SQL。S12 的預期值「實驗 12 的量測檔 → 800、150、60、30、30、15」與 S16 的「DISCARD ALL 781 次、其餘合計 1407」都沒有可重現的輸入夾具。
- 原型的 pg_stat_statements 查詢先呼叫 `pg_stat_statements_reset` 才取數。live 工具不能重設,時間窗與「這個資料庫」的篩選怎麼取,spec 沒寫(原型靠 `pg_stat_statements_info` 與 `pg_database`)。

F13
severity: minor
blocking: 否。新增頂層指令會讓既有守衛測試變紅,spec 的落點清單沒列。
file: `scripts/test_lumos.py:42018`(`t_docs_command_count`)。文件宣稱的頂層命令數須等於 argparse 實數。
file: `ARCHITECTURE.md:108` 與 `skills/lumos-project-notes/reference.md:119` 目前寫 104(實查 `lumos --help` 為 104)。新增 `perf-assume` 變 105,兩份都要改。
file: `scripts/test_lumos.py:11924`(`t_every_subcommand_has_when`)。每個子指令含二層(`perf-assume check` 等)的 `--help` 都要有「什麼時候用:」。
- 另外 `skills/lumos-project-notes/commands/INDEX.md` 與 reference 的指令全覽也要同步。
- 實作者靠紅燈能發現,但〈落地順序〉與 `lands_in` 都沒列。

F14
severity: minor
blocking: 否。RETIRE-IF 與 REVISIT 的量法指向不存在的資料。
引句:「量法:REVISIT 那天在每個接了 Lumos 的 C# 專案看假設檔在不在、`lumos gov --stats` 裡這幾類提醒的次數。」
- `lumos gov --stats` 統計的是治理帳裡「閘」的事件。`perf-assume` 不接閘,spec 也沒有任何一處寫入帳的設計,所以「這幾類提醒的次數」讀不到。
- 「人看過都判不用改」「沒有一筆是誤報」「連續 4 週每次推送都產生結果檔」同樣沒有記錄機制,日後無法判定。

F15
severity: minor
blocking: 否。S20 的「任何一支子指令」與不需要假設檔的用法互相矛盾。
引句:「當任何一支 `lumos perf-assume` 子指令在沒有假設檔的專案執行時,它 應 印一行「這個專案沒有效能假設檔」並回 0,不丟例外。」
- `profile --source local-metrics`、`profile --source pg-stat-statements`(含 `--live`)與 `calibrate` 的資料來源不是假設檔。
- 照字面,沒假設檔就一律不跑,而「先量、之後才寫假設」正是這份計劃的使用情境之一。
- 〈要人裁〉第 11 項說純數字路徑段「只提醒」,但範圍 2 的提醒清單只有過期一項,沒有這個提醒,也沒有條款。

**〈前掃修正〉覆核:** 未推翻。

**實務隱患逐類**
- 併發:同時兩個 `--live` 只是兩條各自的唯讀連線,無問題。
- 資源:子程序逾時殺 `psql`,但密碼提示卡住的情況見 F3。
- 負載:三道 SELECT 沒有 LIMIT,`pg_stat_statements` 筆數大時整批回傳,5 秒逾時是唯一保護。這項沒有具體失敗場景,不列為 finding。
- 回滾:無資料要還原。
- 連線資訊外洩:主要缺口是 F1、F2、F3。
- 查詢文字敏感內容:F4。
- 對正式庫負載:F1(逾時失效)。
- 唯讀防線可否繞過:F1、F2。

**容器**
- 起過 `lumos-seat-zh-int-sonnet`(映像 `postgres:latest`,PostgreSQL 18.6,只綁 127.0.0.1:55432),已用 `docker rm -f` 移除。
- 沒有拉任何新映像。
- 臨時目錄 `/tmp/lumos-seat-work/效能假設檔與查詢預算/整合-sonnet` 已用字面指令刪除。

最嚴重 severity 為 major,blocking 共 12 條(F1–F12)。
