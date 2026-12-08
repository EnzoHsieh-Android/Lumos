# SQL 效能與需求審查:用假設先打底、之後校正——業界做法、理論與可自行驗證的實驗

調研日期:2026-12-08。情境:C#/.NET 後端(ASP.NET Core、EF Core、Dapper),資料庫未定(SQL Server、PostgreSQL、MySQL 都涵蓋),AI 寫程式、人審;工具鏈在推送前與 CI 跑檢查,目前只有「數查詢次數、不隨資料量增加」。

本報告只做調研,沒有改任何 repo、沒有安裝任何東西、實驗都還沒跑。

## 1. 一頁摘要

**對使用者五個問題的直接回答**

1. **SQL 能不能從效能與需求兩面用選擇點做 review?** 需求面可以,而且有現成理論:Tuya 等人 2007 年的 SQL 變異運算子(四類 SC/OR/NL/IR)與 2010 年的 SQLFpc 覆蓋準則,還有 .NET 可接的工具(QACover)。效能面沒有先例——沒有人定義過「把查詢改慢但結果不變」的變異集合。形狀上可行,但殺這種變異體的不能是結果斷言,只能是查詢次數預算或執行計畫/讀取頁數斷言;抓得到幾種要自己做實驗(實驗 8)。
2. **怎麼用工具判斷資料表量級、收集數據輔助決策?** 三家資料庫都能「不灌資料就問執行計畫」:把統計資訊匯入或直接寫進空資料庫,再用 EXPLAIN 問。PostgreSQL 18 起有官方函式,MySQL 官方文件明寫可以手改統計表,SQL Server 有複製統計的官方指令(手動偽造列數的語法存在但官方不支援)。量級本身沒有工具能憑空知道,只能宣告(沒上線前)或從系統目錄讀(上線後)。
3. **還要知道實際流量嗎?** 要。微軟自己判斷「計畫變差值不值得修」的公式就是「次數 × 每次差額」;索引該多該少官方原則也是看讀寫比與最常跑的查詢。
4. **先用 mock 打底、正式使用再校正,行不行?** 行,而且這正是 Software Performance Engineering(Smith、Williams)三十年來的做法:資料不足時用上下界估計,先看最好與最壞情況,找出最敏感的假設優先拿實測替換。文獻沒給的是自動化的校正流程與「偏多少要重看」的數字,那部分要自己定。
5. **業界做法與理論**:見下面三張清單與 A–I 各節;第 4 節給 12 個可以在本機做的驗證實驗。

**有業界做法與理論支持的**
- 查詢次數預算(Django、Rails、GitLab 每請求 100 道、Java QuickPerf)——大廠在用。
- 統計資訊搬到空庫重現執行計畫(SQL Server `DBCC CLONEDATABASE` 是微軟支援流程;PostgreSQL 18 `pg_dump --statistics-only`;開源工具 RegreSQL 2.0 已把「可攜統計+計畫回歸測試」做成產品,但只支援 PostgreSQL、只吃 .sql 檔)。
- 假設性索引(PostgreSQL 的 HypoPG;SQL Server 調校工具內部使用;理論源自 AutoAdmin 1998)。
- 效能假設帶上下界、之後量測替換(SPE);流量輪廓從 Query Store、pg_stat_statements、APM 取(GitLab 等)。
- SQL 需求面變異測試(Tuya 2007、SQLFpc 2010)。
- 命令列取觀測數據與跟廠商無關的欄位定義(OpenTelemetry 語意慣例等,見 I 節)。

**沒有先例、是我們自己發明的**
- 一支機器可讀的「量級+流量假設檔」直接驅動推送前的計畫檢查。(最接近:AutoAdmin 的列數倍率、RegreSQL 的可攜統計——但兩者的統計都來自真環境,不是宣告。)
- 效能面的 SQL 變異運算子。
- 「假設 vs 實測偏離超過門檻就要求重看受影響的查詢」的自動化校正迴圈。
- 三家資料庫共用一套「偽造統計→問計畫→斷言」的抽象。

**文獻明講會失準的**
- **基數估計**:Leis 等(VLDB 2015)——PostgreSQL 一個連接就有 16% 估錯十倍以上,兩個連接 32%、三個連接 52%;所有受測系統都「routinely」估錯一千倍以上,且系統性低估。成本模型本身的中位誤差 38%,但影響遠小於基數估計。
- **合成資料**:同一篇指出 TPC-H 這類產生器用的正是最佳化器的簡化假設(均勻、獨立),所以估計在假資料上「好得不真實」。
- **縮小資料**:IBM 文件——小資料庫的計畫可能與大資料庫不同,執行時間也很少與表大小成線性。
- **偽造統計**:PostgreSQL 規劃器會依表的實際頁數把宣告的列數縮放回去(空表偽造會失效);SQL Server 的偽造語法官方不支援;MySQL 對有索引的欄位會直接探真資料而不看直方圖。
- **假設性索引的成本**:微軟研究院 2026 年的評估指出 what-if 成本不準會導致錯誤建議甚至效能倒退。
- **LLM**:改寫無法保證等價(現有等價檢查器在 TPC-DS 上對 LLM 的改寫一道都驗不出來);索引建議品質變異大。
- **計畫斷言**:PostgreSQL 自己的回歸測試都承認計畫會隨設定改變;RegreSQL 作者選擇比讀取頁數,不比成本也不比時間。

**一句話結論**:單表查詢「有沒有可用索引、會不會無界掃描、每請求幾道查詢」可以靠宣告的假設機械把關;多表連接的計畫與任何成本數字只能當提醒;流量與量級先宣告上下界、介面留好,上線後用實測替換並依偏離程度觸發重看。先在 PostgreSQL 18 一家把實驗跑完再擴。

## 2. 各面調研(A–I)

標示慣例:**〔原文〕**=我讀過原文並逐字引;**〔摘要〕**=只讀到摘要頁或工具回傳的節錄;**〔二手〕**=只看到搜尋結果的轉述,沒讀到原文;**〔未查核〕**=這次沒查,列名僅供後續追。

---

### A. 沒有正式資料時的開發期效能把關

#### A-1 宣告式的量級/流量假設(效能需求寫成檔)

- **Software Performance Engineering(SPE)**——Connie U. Smith、Lloyd G. Williams,〈Best Practices for Software Performance Engineering〉(CMG 2003)〔原文〕 https://www.perfeng.com/papers/bestprac.pdf
  - 要求先有量化目標:「Precise, quantitative performance objectives help you…」(§2 一帶)。
  - 對「還沒有資料」的處理是成形的方法,不是臨時湊的:§3.3 標題逐字「Use Best- And Worst-Case Estimates Of Resource Requirements To Establish Bounds On Expected Performance And Manage Uncertainty In Estimates」;內文「Early in the software process, however, your knowledge of the details of the software is sketchy, and it is difficult to precisely estimate resource requirements. Because of this, SPE uses adaptive strategies, such as the best- and worst-case strategy.」
  - 判讀規則(同文):「If the predicted best-case performance is unsatisfactory, you look for feasible alternatives. If the worst-case prediction is satisfactory, you proceed to the next step of the development process with confidence. If the results are somewhere in between, the model analyses identify critical components whose resource estimates have the greatest effect, and you can focus on obtaining more precise data for them.」
- **Google SRE 書第 18 章(Auxon,意圖式容量規劃)**〔原文節錄〕 https://sre.google/sre-book/software-engineering-in-sre/ :「Specify the requirements, not the implementation.」「Traditional capacity planning produces a resource allocation plan that can be disrupted by any seemingly minor change.」「Data becomes stale, and tracking changes becomes difficult.」
- **Brendan Gregg 方法論頁**〔原文節錄〕 https://www.brendangregg.com/methodology.html :Workload Characterization 四問「Who is causing the load?」「Why is the load called?」「What is the load?」「How is the load changing over time?」;Capacity Planning 五步「Instrument the system」「Monitor system usage」「Characterize workload」「Predict performance under different alternatives」「Select the lowest cost, highest performance alternative」。
- **效能門檻寫成程式(threshold as code)**:k6〔原文節錄〕 https://grafana.com/docs/k6/latest/using-k6/thresholds/ :「Thresholds are the pass/fail criteria that you define for your test metrics.」不過門檻時「k6 would exit with a non-zero exit code.」GitLab 把查詢時間指引寫進開發文件(見 C)。
- **判斷**:量級與流量「先宣告、帶上下界、之後量測替換」有三十年以上的方法論(SPE)與大廠做法(SRE);**但把「每張表的列數、每個端點的 QPS」寫成一支機器可讀檔、再用它驅動執行計畫檢查,這個組合我沒找到現成先例**——最接近的是 RegreSQL 2.0 的「可攜統計」(見 B)與 AutoAdmin 的「database scaling value」(見 B-3)。

#### A-2 合成資料產生

| 類別 | 代表 | 來源 | 要點 |
|---|---|---|---|
| 學術:依查詢產生資料 | QAGen(Binnig、Kossmann、Lo、Özsu,SIGMOD 2007,pp.341–352) | 〔二手〕 https://se.ifi.uni-heidelberg.de/fileadmin/pdf/publications/2007_QAGen_Sigmod.pdf (下載被擋) | 依測試案例控制每個運算子的輸入輸出基數;後續文獻指它無法產生一份同時滿足多道查詢約束的資料庫 |
| 學術:依工作負載「再生」 | Hydra(Sanghi、Sood、Haritsa、Tirthapura,EDBT 2018) | 〔原文〕 https://dsl.cds.iisc.ac.in/publications/conference/hydra_edbt.pdf | 摘要:「workload-dependent database regenerator」,目標是「volumetric similarity」;前提逐字「assuming a common choice of query execution plans at the client and vendor sites (ensured through "plan forcing" [3] or "metadata matching" [8])」——**它需要先有客戶端的執行計畫與基數**,不是從零宣告 |
| 學術:同族 | Touchstone、Mirage(ICDE 2024)、PiGen(PVLDB 15(5))、DataSynth | 〔二手〕 | 都以「正式環境的查詢計畫/基數約束」為輸入 |
| 學術:放大縮小 | UpSizeR(Tay 等,Information Systems 38(8),2013)、DSCALER、ReX | 〔二手〕 | 給一份真資料與倍率 s 產生相似資料;作者自承「the scale up in join sizes may be wrong when new values are introduced」 |
| 學術:只縮放統計不產資料 | CODD(IISc) | 〔二手〕 https://dsl.cds.iisc.ac.in/projects/CODD/ (逾時) | 「dataless」:直接建構/縮放資料庫的中繼資料與統計來測最佳化器 |
| 基準 | TPC-H / TPC-DS(DBGen) | Leis 等〔原文〕§2.1 | **明講失真**:見下方引文 |
| 業界:假資料函式庫 | Bogus(.NET,MIT,可固定種子) | 〔原文節錄〕 https://github.com/bchavez/Bogus | 「Randomizer.Seed」讓資料可重現;分佈要自己寫 |
| 業界:從正式環境取子集 | Snaplet(2024 收掉、MIT 開源:Copycat、Seed、Snapshot)、fixturize(boringSQL) | 〔二手〕 https://supabase.com/blog/snaplet-is-now-open-source ;〔原文〕投影片 | fixturize:「Extract consistent subgraphs from production… Follow foreign keys. Mask PII.」——需要正式資料 |
| 業界:其他 | Tonic、Synth、pg_sample、Faker | 〔未查核〕 | — |

**關鍵失準(文獻明講)**——Leis 等,〈How Good Are Query Optimizers, Really?〉PVLDB 9(3):204–215,2015,§2.1〔原文〕 https://www.vldb.org/pvldb/vol9/p204-leis.pdf :

> 「…we argue that they are not good benchmarks for the cardinality estimation component of query optimizers. The reason is that in order to easily be able to scale the benchmark data, the data generators are using the very same simplifying assumptions (uniformity, independence, principle of inclusion) that query optimizers make. Real-world data sets, in contrast, are full of correlations and non-uniform data distributions, which makes cardinality estimation much harder.」

意思是:**用均勻、獨立的假資料測出來的執行計畫會「好得不真實」**——假資料剛好符合最佳化器的假設,所以估得準;真資料有偏斜與相關,才是出事的地方。§3.3 同文:「Clearly, the TPC-H query workload does not present many hard challenges for cardinality estimators.」

#### A-3 等比例縮小後計畫還準不準

- IBM Informix 效能指南〔原文節錄〕 https://www.ibm.com/docs/en/informix-servers/14.10?topic=performance-test-queries-using-dedicated-test-system :「The optimizer can make different choices in a small database than in a large one.」(搜尋摘要顯示同句後半為「even when the relative sizes of tables are the same」〔二手〕)「Verify that the query plan is the same in the real and the model databases.」「Execution time is rarely a linear function of table size.」
- SQL Server 索引設計指南〔原文〕 https://learn.microsoft.com/en-us/sql/relational-databases/sql-server-index-design-guide :「Indexing small tables might not be optimal because it can take the Database Engine longer to traverse the index searching for data than to perform a base table scan. Therefore, indexes on small tables might never be used…」——小表上最佳化器本來就會選掃描,所以**在小資料上斷言「不准全表掃描」會誤紅,在小資料上看到「有用索引」也不保證大資料時會用**。
- RegreSQL 作者投影片(PGConf.DE 2026)〔原文〕 https://www.postgresql.eu/events/pgconfde2026/sessions/session/7519/slides/886/It-works-on-my-database_PG_CONF_DE.pdf 的對照表:Rows「100 / 1,000 / 10,000,000」、Distribution「Uniform / Uniform / Heavily skewed」(筆電/CI/正式),結論「You can't tell from reading SQL」。
- **判斷**:沒有找到「等比例縮小 N 倍,計畫保真度 X%」這種定量實證;廠商文件一致的說法是「不保證一樣,要驗」。這是可以自己做實驗補的洞(實驗 1)。

---

### B. 不用資料就能問執行計畫

#### B-1 SQL Server

- **DBCC CLONEDATABASE**〔原文〕 https://learn.microsoft.com/en-us/sql/t-sql/database-console-commands/dbcc-clonedatabase-transact-sql :「Generates a schema-only, read-only copy of a database by using `DBCC CLONEDATABASE` in order to investigate performance issues related to the query optimizer.」步驟含「Copies statistics for all indexes from the source to the destination database.」限制:「A clone of a database generated with `DBCC CLONEDATABASE` is only intended for troubleshooting and diagnostic purposes.… Any other use of a clone database isn't supported.」權限:「Requires membership in the **sysadmin** fixed server role.」版本:NO_STATISTICS 選項「SQL Server 2014 (12.x) Service Pack 2 CU 3, SQL Server 2016 (13.x) Service Pack 1, and later versions」。**它需要一個有真統計的來源庫**。
- **統計腳本(stats-only database)**〔原文〕 https://learn.microsoft.com/en-us/troubleshoot/sql/database-engine/performance/stats-only-db-script :SSMS 產生指令碼時選「Script Statistics | Script statistics and histograms」。微軟自己列出要重現最佳化器行為需模擬三類資訊:「database metadata / hardware environment / database session state」,並說明「Table size (number of rows and pages)… The table size is used to calculate the cost of a scan」「The cost for sort and hash operators depends on the relative amount of memory that is available to SQL Server.」個資警語:「The keys saved within this data might contain PII information.… each step's high key value will be in the generated statistics script.」
- **手動偽造列數/頁數**:`UPDATE STATISTICS … WITH ROWCOUNT = n, PAGECOUNT = n`、`STATS_STREAM`——語法出現在官方文件,但說明只有一句〔原文〕 https://learn.microsoft.com/en-us/sql/t-sql/statements/update-statistics-transact-sql :「Identified for informational purposes only. Not supported. Future compatibility is not guaranteed.」**可以用、官方不背書**。
- **假設性索引**:`CREATE INDEX … WITH STATISTICS_ONLY`、`DBCC AUTOPILOT`——只找到部落格(Red Gate Simple Talk 等)〔二手〕 https://www.red-gate.com/simple-talk/sql/database-administration/hypothetical-indexes-on-sql-server/ ,一致描述為 undocumented;官方只在 `sys.indexes.is_hypothetical` 欄位提到〔二手〕。理論源頭是 Chaudhuri、Narasayya〈AutoAdmin "What-if" Index Analysis Utility〉SIGMOD 1998,pp.367–378〔原文〕 https://www.cs.ubc.ca/~rap/teaching/504/2006/readings/autoadmin.pdf (即 DTA 的前身)。

#### B-2 PostgreSQL

- **PostgreSQL 18 起可以直接寫入統計**〔原文〕 https://www.postgresql.org/docs/18/functions-admin.html (§9.28.7,Table 9.105):
  - `pg_restore_relation_stats`:「Updates table-level statistics.」範例逐字:
    `SELECT pg_restore_relation_stats('schemaname', 'myschema', 'relname', 'mytable', 'relpages', 173::integer, 'reltuples', 10000::real);`
    支援「`relpages`…`reltuples`…`relallvisible`…`relallfrozen`」。
  - `pg_restore_attribute_stats`:「Creates or updates column-level statistics.」參數對應 `pg_stats` 的欄(null_frac、avg_width、n_distinct、most_common_vals 等)。
  - 警語:「Changes made by these statistics manipulation functions are likely to be overwritten by autovacuum (or manual `VACUUM` or `ANALYZE`) and should be considered temporary.」
  - 權限:「The caller must have the `MAINTAIN` privilege on the table or be the owner of the database.」
- **pg_dump 匯出統計(18 起)**〔原文〕 https://www.postgresql.org/docs/18/app-pgdump.html :`--statistics-only`「Dump only the statistics, not the schema (data definitions) or data.」`--no-statistics`「Do not dump statistics. This is the default.」缺口:「This does not include all statistics, such as those created explicitly with CREATE STATISTICS, custom statistics added by an extension…」
- **空表寫 reltuples 會被打折——最重要的坑**〔原文〕 https://www.postgresql.org/docs/current/row-estimation-examples.html :「The planner then fetches the actual current number of pages in the table (this is a cheap operation, not requiring a table scan). If that is different from `relpages` then `reltuples` is scaled accordingly to arrive at a current number-of-rows estimate.」也就是**在空表或小表上偽造「一千萬列」,規劃器會依實際檔案大小把它縮回去**。boringSQL 的文章〔原文節錄〕 https://boringsql.com/posts/portable-stats/ 寫「The planner checks the actual physical file size.」,解法是自家擴充 `pg_regresql`(用 `get_relation_info_hook` 讓規劃器信任注入值),或讓測試資料量相當。同文:延伸統計「Those still require `ANALYZE` after restore.」;整庫統計「under 1MB」。
- **pg_class 欄位語意**〔原文〕 https://www.postgresql.org/docs/current/catalog-pg-class.html :reltuples「This is only an estimate used by the planner.… If the table has never yet been vacuumed or analyzed, `reltuples` contains `-1`」。
- **假設性索引 HypoPG**〔原文節錄〕 https://hypopg.readthedocs.io/en/rel1_stable/usage.html :索引「are not stored in any catalog, but in your connection's private memory」;「HypoPG makes sure they will only be used using a simple EXPLAIN statement (without the ANALYZE option).」支援 btree、brin、hash、bloom;也能「hide both existing and hypothetical indexes hypothetically」。開源擴充,需安裝。

#### B-3 MySQL

- **InnoDB 持久統計表可手改**〔原文〕 https://dev.mysql.com/doc/refman/8.4/en/innodb-persistent-stats.html :「The `innodb_table_stats` and `innodb_index_stats` tables can be updated manually, which makes it possible to force a specific query optimization plan or test alternative plans without modifying the database. If you manually update statistics, use the `FLUSH TABLE tbl_name` statement to load the updated statistics.」欄位含 `n_rows`、`clustered_index_size`、`stat_value`。**三家裡唯一在官方文件裡把「手改統計來測替代計畫」寫成正當用途的**。
- **直方圖可由 JSON 指定**〔原文〕 https://dev.mysql.com/doc/refman/8.4/en/analyze-table.html :`ANALYZE TABLE tbl_name UPDATE HISTOGRAM ON col_name USING DATA 'json_data'`;「MySQL also supports setting the histogram of a single column to a user-defined JSON value.」(起始版本該頁沒寫;搜尋印象為 8.0.31,〔未查核〕)。直方圖限制〔原文〕 https://dev.mysql.com/doc/refman/8.4/en/optimizer-statistics.html :「Histogram statistics are useful primarily for nonindexed columns.」「The optimizer prefers range optimizer row estimates to those obtained from histogram statistics.」(有索引的欄位用 index dive 直接探真資料——**所以空表上有索引的欄位,偽造直方圖不會被採用**)。
- **假設性索引:沒有**。Zhang 等〈VIDEX: A Disaggregated and Extensible Virtual Index for the Cloud and AI Era〉PVLDB 18(ByteDance)〔原文〕 https://www.vldb.org/pvldb/vol18/p5231-zhang.pdf :「the widely-used MySQL is the only evaluated system that completely lacks this functionality.」VIDEX 是他們補上的開源方案。MySQL 原生只有 invisible index(索引要真的建好,只是讓最佳化器不看)。

#### B-4 Oracle(對照)

- DBMS_STATS〔原文節錄〕 https://docs.oracle.com/en/database/oracle/oracle-database/19/arpls/DBMS_STATS.html :SET_TABLE_STATS「Sets table-related information」;EXPORT_*/IMPORT_* 用於「transfer statistics」;LOCK_* 「either freeze the current set of the statistics or to keep the statistics untouched」。這是「偽造統計+鎖住」最成熟的官方支援。

#### B-5 「連列數倍率都能假設」的先例

- AutoAdmin 論文 §3〔原文,PDF 文字層有黏字〕:假設性組態可帶「database scaling value」——「A database scaling value is a set of multipliers that captures the size…」,用來模擬「number of rows is scaled to 10,000,000」時的計畫。**也就是「宣告表會長到多大、問最佳化器屆時怎麼跑」在 1998 年就是 SQL Server 調校工具的設計**,只是沒對一般使用者公開成正式語法。

#### B 面判斷

| 引擎 | 匯入真統計 | 手動偽造列數 | 偽造欄位分佈 | 假設性索引 | 官方背書 |
|---|---|---|---|---|---|
| SQL Server | CLONEDATABASE(要 sysadmin 與來源庫) | `ROWCOUNT/PAGECOUNT`(不支援) | `STATS_STREAM`(二進位、不支援) | 有但 undocumented | 匯入有,偽造沒有 |
| PostgreSQL 18+ | `pg_dump --statistics-only` | `pg_restore_relation_stats`(但會被實際頁數縮放) | `pg_restore_attribute_stats` | HypoPG(擴充) | 函式有,「用來偽造」是社群用法 |
| MySQL 8.x | 複製 innodb_*_stats 列 | 手改 `n_rows`(官方明寫可) | `UPDATE HISTOGRAM … USING DATA` | 無(VIDEX 為外掛) | 有 |

---

### C. 執行計畫當測試斷言

#### C-1 直接斷言計畫

- **RegreSQL(boringSQL,Go,PostgreSQL License,2.0 beta)**〔原文節錄〕 https://github.com/boringSQL/regresql :「Records EXPLAIN cost estimates and I/O buffers for each query」;嚴重度政策可「turn seq scans on critical tables into failures」;`--stats` 注入統計需「PostgreSQL 18+ and the `pg_regresql` extension」,統計檔就是「`pg_dump --statistics-only` output」;限制:「RegreSQL tests `.sql` files, so if your queries come out of an ORM」就接不上(另有 qshape 從 pg_stat_statements 反推)。作者投影片的立場:**不比時間(「The timing trap」三次跑 154/119/105 ms)、不比成本(「Why not cost? that's estimate」)、比 buffers(同查詢三台機器都是 24,108)**,門檻例「56 <= 56 * 102%」。——這是目前找到最接近「計畫回歸測試+不需要正式資料」的現成工具,**只支援 PostgreSQL、只吃 .sql 檔**。
- **Kestra 藍圖「postgres-query-plan-regression-guard」**〔二手〕 https://kestra.io/blueprints/postgres-query-plan-regression-guard :跑 `EXPLAIN (FORMAT JSON)`,節點型別為 `Seq Scan` 就標記。
- **PostgreSQL 自己的回歸測試**把 `EXPLAIN (COSTS OFF)` 的輸出當期望檔,官方文件承認會因設定而誤紅〔原文節錄〕 https://www.postgresql.org/docs/current/regress-evaluation.html :「When running the tests against an existing installation, some non-default parameter settings could cause the tests to fail.」(該頁並點名 `enable_seqscan`、`work_mem` 等會改變計畫)。
- **GitLab 的資料庫審查**(大廠人審流程,不是自動斷言)〔原文節錄〕 https://docs.gitlab.com/development/database_review/ 、 https://docs.gitlab.com/development/database/query_performance/ :每道新 SQL 要附計畫,計畫從 Database Lab(正式資料的薄複本)取;「General guideline is for queries to come in below 100ms execution time」;**也處理「表還沒長大」**:「If the plan can change as the table grows, insert synthetic rows in Database Lab up to the expected size」「Choose values that make the query read the most data, not values that are cheap because the tables hold no rows for them.」「Use the largest input the code can send, such as the batch size or the number of IDs in an `IN` list.」
- **SQL Server Query Store 自動計畫修正**(線上回歸偵測)〔原文〕 https://learn.microsoft.com/en-us/sql/relational-databases/automatic-tuning/automatic-tuning :「the Database Engine will automatically force any recommendation where the estimated CPU gain is higher than 10 seconds, or the number of errors in the new plan is higher than the number of errors in the recommended plan」;估計公式逐字 `(regressedPlanExecutionCount + recommendedPlanExecutionCount) * (regressedPlanCpuTimeAverage - recommendedPlanCpuTimeAverage)/1000000`——**判回歸用的是「次數×每次差額」,要流量才算得出來**。
- **auto_explain**〔原文節錄〕 https://www.postgresql.org/docs/current/auto-explain.html :「provides a means for logging execution plans of slow statements automatically」;`log_analyze` 警語「This can have an extremely negative impact on performance.」;可 `log_format` json。
- **DBMS 自身的效能錯誤測試**:AMOEBA(Liu、Zhou、Arulraj、Orso,arXiv 2105.10016)〔摘要〕 https://arxiv.org/abs/2105.10016 :造語意等價的查詢對、比回應時間;在 PostgreSQL 與 CockroachDB 找到 20 個未知效能錯誤。(名字有 Mutations,但對象是資料庫引擎,不是應用程式查詢。)
- pgMustard、pev2、EverSQL、pg_hint_plan、Oracle SPM〔未查核〕。

#### C-2 靜態效能 lint

- squawk〔原文節錄〕 https://github.com/sbdchd/squawk :「linter… for Postgres migrations and SQL」,規則如 `require-concurrent-index-creation`、`ban-drop-column`(管遷移安全,不看查詢效能)。
- sqlcheck〔原文節錄〕 https://github.com/jarulraj/sqlcheck :偵測反樣式(SELECT *、ORDER BY RAND、pattern matching 等),Apache-2.0。
- QuickPerf(Java)有兩條靜態性質的註記:`@DisableLikeWithLeadingWildcard`、`@DisableQueriesWithoutBindParameters`〔原文節錄〕 https://github.com/quick-perf/doc/wiki/SQL-annotations 。

#### C-3 ORM 層的查詢預算

| 生態 | 工具 | 來源 | 斷言什麼 |
|---|---|---|---|
| Django | `assertNumQueries` | 〔原文〕 https://docs.djangoproject.com/en/5.2/topics/testing/tools/ | 「Asserts that when `func` is called… that `num` database queries are executed.」 |
| Rails | Prosopite | 〔原文節錄〕 https://github.com/charkost/prosopite | 「reports the queries that run more than once from the same call stack and have the same fingerprint」;自稱「zero false positives and false negatives」(無獨立量測) |
| Rails | GitLab QueryLimiting | 〔原文節錄〕 https://docs.gitlab.com/development/database/query_count_limits/ | 「Each controller, API endpoint and Sidekiq worker is allowed to execute up to 100 SQL queries.」「In test environments, we raise an error when this threshold is exceeded.」 |
| Java | QuickPerf | 〔原文節錄〕同上 | `@ExpectSelect`、`@ExpectMaxSelect`、`@ExpectMaxSelectedColumn`、`@ExpectJdbcBatching`、`@ExpectMaxQueryExecutionTime`、`@DisableSameSelectTypesWithDifferentParamValues` |
| Java | hibernate-query-asserts、Hypersistence Utils、assertsqlcount | 〔二手〕 | 語句數 |
| .NET | EF Core 攔截器 | 〔原文〕 https://learn.microsoft.com/en-us/ef/core/logging-events-diagnostics/interceptors | 「enable interception, modification, and/or suppression of EF Core operations」;`IDbCommandInterceptor`。**Dapper 不經過它**,要包 `DbConnection` 才數得到 |
| .NET | KiwiQuery.EFCore、NPlusOne.EntityFrameworkCore、KeelMatrix.QueryWatch.EfCore、EFCore.QueryGuard | 〔二手〕NuGet | 都是 2026 年的新套件、下載量低、維護狀況不明 |

**判斷**:「數次數」是各語言都有的成熟做法;**QuickPerf 的「上限型」註記(最多幾次、最多幾欄、要批次)比「等於幾次」更耐改**,值得照抄形狀。計畫斷言則只有 PostgreSQL 圈有現成工具,而且作者自己選的指標是 buffers 不是計畫形狀。

---

### D. 成本模型與基數估計:理論與已知失準

主要來源:Leis、Gubichev、Mirchev、Boncz、Kemper、Neumann,〈How Good Are Query Optimizers, Really?〉PVLDB 9(3):204–215,2015〔原文,全文讀過〕 https://www.vldb.org/pvldb/vol9/p204-leis.pdf 。以下逐字。

- **架構(Selinger 式)**:§1「…the classical, cost-based approach, which dates back to System R [36].… Using cardinality estimates as its principal input, the cost model then chooses the cheapest alternative from semantically equivalent plan alternatives.」〔36〕=Selinger 等,〈Access path selection in a relational database management system〉SIGMOD 1979(本次未另讀原文)。
- **三個簡化假設**(§2.3):「uniformity: all values, except for the most-frequent ones, are assumed to have the same number of tuples / independence: predicates on attributes (in the same table or from joined tables) are independent / principle of inclusion: the domains of the join keys overlap such that the keys from the smaller domain have matches in the larger domain」。
- **單表估計(Table 1,629 個基表選擇的 q-error)**:

  | | median | 90th | 95th | max |
  |---|---|---|---|---|
  | PostgreSQL | 1.00 | 2.08 | 6.10 | 207 |
  | DBMS A | 1.01 | 1.33 | 1.98 | 43.4 |
  | DBMS B | 1.00 | 6.03 | 30.2 | 104000 |
  | DBMS C | 1.06 | 1677 | 5367 | 20471 |
  | HyPer | 1.02 | 4.47 | 8.00 | 2084 |

  §3.1:「The median q-error is close to the optimal value of 1 for all systems, indicating that the majority of all selections are estimated correctly. However, all systems produce misestimates for some queries…」
- **誤差隨連接數放大**(§3.2):「For all systems we routinely observe misestimates by a factor of 1000 or more. Furthermore, as witnessed by the increasing height of the box plots, the errors grow exponentially (note the logarithmic scale) as the number of joins increases [21]. For PostgreSQL 16% of the estimates for 1 join are wrong by a factor of 10 or more. This percentage increases to 32% with 2 joins, and to 52% with 3 joins.」〔21〕=Ioannidis、Christodoulakis,〈On the Propagation of Errors in the Size of Join Results〉SIGMOD 1991,pp.268–277〔原文摘要〕 https://www.csd.uoc.gr/~hy460/pdf/p268-ioannidis.pdf :「These statistics contain errors that transitively affect many estimates derived by the optimizer.」
- **系統性低估**(§3.2):「all tested systems… tend to systematically underestimate the results sizes of queries with multiple joins.」「No system tested was able to detect join-crossing correlations.」
- **估計很脆**(§3.2):「Simply by swapping predicates or relations, we observed the estimates of 3, 9, 128, or 310 rows for the same query (with a true cardinality of 2600)」。
- **改善統計未必改善**(§3.4):換成真實 distinct 值後「the trend to underestimate cardinalities becomes even more pronounced… two wrongs that make a right」。
- **估錯不一定慢,但索引越多越危險**(§4、§4.3):「large errors do *not necessarily* lead to slow query plans.」「The more indexes are available, the harder the problem becomes for the query optimizer」;加上外鍵索引後「40% of the queries being slower by a factor of 2!」(只有主鍵索引時多數查詢接近最佳)。
- **成本模型相對不重要**(§5.2、§5.4、§8):「Using the default cost model of PostgreSQL and the true cardinalities, the median error of the cost model is 38%.」「cardinality estimation is much more crucial than the cost model.」結論「…relational database systems produce large estimation errors that quickly grow as the number of joins increases, and that these errors are usually the reason for bad plans. In contrast to cardinality estimation, the contribution of the cost model to the overall query performance is limited.」
- **q-error 的理論界**(§3.1):「The q-error furthermore provides a theoretical upper bound for the plan quality if the q-errors of a query are bounded [30].」〔30〕=Moerkotte、Neumann、Steidl,PVLDB 2(1),2009(未另讀)。
- **成本參數本身官方就說沒法定**(§5.1 引 PostgreSQL 文件):「Unfortunately, there is no well-defined method for determining ideal values for the cost variables.」

**相關欄位與偏斜的官方說法**:
- PostgreSQL〔原文〕 https://www.postgresql.org/docs/current/planner-stats.html :「The planner normally assumes that multiple conditions are independent of each other, an assumption that does not hold when column values are correlated.」延伸統計要手動建;functional dependencies「are currently only applied when considering simple equality conditions that compare columns to constant values, and `IN` clauses with constant values.」
- SQL Server 參數嗅探〔原文〕 https://learn.microsoft.com/en-us/sql/relational-databases/performance/parameter-sensitive-plan-optimization :「It addresses the scenario where a single cached plan for a parameterized query isn't optimal for all possible incoming parameter values. This is the case with non-uniform data distributions.」限制:「The PSP optimization feature currently only works with equality predicates.」最多挑三個述詞;需 SQL Server 2022、相容層級 160。
- 索引調校工具的 what-if 成本也會錯:Wang、Wu、Narasayya、Chaudhuri(arXiv 2603.09181,2026)〔原文節錄〕:「inaccuracies in cost estimates can lead to suboptimal index recommendations… sometimes even resulting in query performance regressions (QPRs)」。

**對「用假設統計做決策」的意義(我的推論,非引文)**:
1. 假設統計**最可信的用途是單表、等值或範圍條件、有沒有可用索引**——這一層連真統計的中位誤差都接近 1。
2. **三個以上的連接**,即使給真統計,PostgreSQL 也有過半估錯十倍;假設統計不會比真統計好,所以多表連接的計畫只能當「提醒」,不能當「擋」。
3. 假資料若是均勻獨立的,估計會**假性準確**(A-2 的 TPC-H 引文);要測得出問題,假設檔必須能宣告偏斜與相關。
4. 「估計成本」不適合當門檻(成本模型中位誤差 38%,且跨版本會變);**「有沒有可用的存取路徑」這種結構性問題比成本數字穩**。

---

### E. 流量/工作負載輪廓(加重)

「還要知道實際流量對嗎」——**對,而且文獻與官方工具都把「次數」放進判斷式裡**:
- SQL Server 自動計畫修正的增益公式是「(兩個計畫的執行次數和)×(每次 CPU 差)」(C-1 引文)。沒有次數就算不出「值不值得修」。
- SQL Server 索引設計指南〔原文〕:第一步「Understand the characteristics of the database and the application」,第二步「Understand the characteristics of the most frequently used queries」;「A large number of indexes on a table affect the performance of `INSERT`, `UPDATE`, `DELETE`, and `MERGE` statements… Avoid over-indexing heavily updated tables and keep indexes narrow」「You can have more indexes on tables that have few data modifications but large volumes of data.… However, don't create indexes speculatively. Monitor index usage, and remove unused indexes over time.」——**讀寫比決定索引該多該少,這是官方原則,但沒有給數字門檻**(我沒找到任何來源給「讀寫比超過多少就不加索引」的定量法則)。
- AutoAdmin 把 workload 定義為「a set of SQL statements」,索引選擇以整個工作負載的估計成本為目標〔原文〕。
- Gregg 的 Workload Characterization 四問(A-1)。

**從哪裡拿**(細節與取數指令見 I 節):
| 來源 | 拿得到 | 備註 |
|---|---|---|
| SQL Server Query Store | 每道查詢的次數、CPU、讀取、計畫歷史 | SQL Server 2022 起新資料庫預設開(PSP 文件原句:「Starting with SQL Server 2022 (16.x), Query Store is now enabled by default for all newly created databases.」) |
| pg_stat_statements | 每個正規化查詢的 calls、總時間、rows、buffers | GitLab 以 30 秒間隔快照〔二手〕 https://handbook.gitlab.com/handbook/engineering/infrastructure/core-platform/data_stores/database/doc/workload-analysis/ |
| MySQL performance_schema digest | 每個 digest 的次數與耗時 | 見 I |
| APM / OpenTelemetry | 每端點請求數、延遲、每請求的 db span 數 | **唯一能把「端點→查詢」接起來的來源**;見 I |

**業界怎麼把正式環境的統計餵回開發期**:
- **薄複本**:DBLab Engine(postgres.ai,Apache 2.0)〔原文節錄〕 https://postgres.ai/docs/database-lab :「Thin cloning takes only a few seconds, regardless of the database size.」用途含「temporary full-size database clones for SQL query optimization」;GitLab 用它讓每個 MR 都能對正式量級資料跑 EXPLAIN。需要正式資料與 ZFS/LVM。
- **只搬統計**:RegreSQL + `pg_dump --statistics-only`(B-2、C-1);DBCC CLONEDATABASE 連 Query Store 一起搬(「Query Store data will be copied to the clone if the Query Store is enabled in the source database」)。
- **從查詢統計反推測試案例**:boringSQL qshape「Extract query shapes from pg_stat_statements / Synthesize realistic parameters from stats + fixtures / Feed them back into RegreSQL」〔原文,投影片〕。
- **重播**:pgreplay(PostgreSQL log 重播;「COPY statements will not be replayed」〔二手〕 https://wiki.postgresql.org/wiki/Statement_Playback )、WorkloadTools(SQL Server,MIT)〔原文節錄〕 https://github.com/spaghettidba/WorkloadTools :「A collection of tools to collect, analyze and replay SQL Server workloads」。**微軟官方的兩個已退場**:Distributed Replay 在 SQL Server 2022 列為 deprecated〔二手〕 https://learn.microsoft.com/en-us/sql/database-engine/deprecated-database-engine-features-in-sql-server-2022 ;Database Experimentation Assistant〔原文〕 https://learn.microsoft.com/en-us/sql/dea/database-experimentation-assistant-overview :「This tool was retired on **December 15, 2024**.」
- **索引建議器**:Azure SQL 自動索引管理(建了之後持續驗證,沒改善就還原)〔原文〕;pganalyze Index Advisor(商用)〔原文節錄,細節不足〕;EDB Query Advisor「only single and two-column indexes」〔二手〕。

**已知失準**:
- Query Store 與 pg_stat_statements 只有資料庫端視角,**不知道是哪個端點發的**;要接端點得靠 trace 或在 SQL 加標記(EF Core `TagWith`)。
- 重播工具不重現並行時序與鎖競爭的全部細節;GitLab 文件也提醒複本是樂觀情境:「A Database Lab clone is also a best case for a statement that reads dead index entries… On the clone, no other transaction holds a snapshot.」
- SRE 書:「Data becomes stale, and tracking changes becomes difficult.」——流量輪廓有保存期限。

**判斷**:流量是必要輸入,業界做法成熟(大廠在用),但**全部以「已經有正式環境」為前提**。在還沒有正式流量時,能做的是 SPE 的上下界估計+介面先留好(見 I 節的介面欄位),上線後換真值。

---

### F. SQL 的變異測試(需求面)

- **SQLMutation**——Tuya、Suárez-Cabal、de la Riva,〈Mutating database queries〉Information and Software Technology 49(4):398–417,2007〔原文〕 https://giis.uniovi.es/testing/papers/ist-2006-sqlmutation.pdf 。§3 分類逐字:
  - 「Mutations for the main SQL clauses (SC).」
  - 「Mutations for the operators that are present in conditions and expressions (OR).」
  - 「Mutations related to the handling of NULL values (NL).」
  - 「Replacement of identifiers: column references, constants and parameters (IR).」
  
  各類的運算子(§3.1–3.4 標題逐字):
  - **SC**:SEL「SELECT Clause」(SELECT↔SELECT DISTINCT)、JOI「JOIN Clause」(INNER/LEFT OUTER/RIGHT OUTER/FULL OUTER/CROSS 互換)、SUB「Subquery Predicates」(ALL/ANY/SOME、IN/NOT IN、EXISTS/NOT EXISTS)、GRU「Groupings」、AGR「Aggregate functions」、UNI「Query concatenation」(UNION↔UNION ALL、拿掉一支)、ORD「Ordering of the result set」。
  - **OR**:ROR「Relational operator replacement」、LCR「Logical connector operator」、UOI「Unary Operator Insertion」(e 換成 -e、e+1、e-1)、ABS「Absolute Value Insertion」、AOR「Arithmetic operator replacement」、BTW「Between predicate」(換成 `a>x AND a<=y` 與 `a>=x AND a<y`)、LKE「Like predicate」(萬用字元增刪換)。
  - **NL**:NLF「Null check predicates」、NLS「Null in select list」、NLI「Include nulls」、NLO「Other nulls」。
  - **IR**:IRC「Column replacement」、IRT「Constant replacement」、IRP「Parameter replacement」、IRH「Hidden column replacement」。
  
  實證(§4、§5):以 NIST SQL Conformance Test Suite 的查詢為對象;原測試資料「has achieved 69.6% mutation coverage ranging from 51.4% for NL…」;選擇性變異的結論「The SC and NL operators are very specific to SQL features and it does not seem appropriate to remove them」「NLO… is the only clear candidate to be removed」。
- **SQLFpc**——Tuya、Suárez-Cabal、de la Riva,〈Full predicate coverage for testing SQL database queries〉Software Testing, Verification and Reliability,2010〔原文摘要〕 https://giis.uniovi.es/testing/papers/stvr-2010-sqlfpc.pdf :「It is based on Masking Modified Condition Decision Coverage (MCDC) or Full Predicate Coverage and takes into account a wide range of the syntax and semantics of SQL, including selection, joining, grouping, aggregations, subqueries, case expressions and null values.… expressed as a set of rules that are automatically generated and efficiently evaluated against a test database.」——每條覆蓋規則本身是一道 SQL,**對測試資料庫跑,有回傳列就算這個情境有被資料覆蓋**。這剛好回答「怎麼知道測試資料夠不夠殺變異」。
- **工具現況**:TdRules(原 SQLRules)REST 服務產生 SQLFpc 規則與 SQLMutation 變異體〔原文節錄〕 https://test4data.uniovi.es/sqlmutation ;**QACover 有 .NET 版**〔原文節錄〕 https://github.com/giis-uniovi/qacover :支援「ADO.NET, using a connection wrapper, and Entity Framework, using a custom `DbContext`」,執行時攔截查詢、呼叫規則服務、對本機資料庫評估。限制:規則產生依賴外部服務;.NET 程式碼多由 Java 自動轉換。
- **用規則產生測試資料**:de la Riva、Suárez-Cabal、Tuya 以 SQLFpc 規則為需求、用 Alloy 求解產生資料庫(AST 2010)〔二手〕 https://giis.uniovi.es/testing/papers/ast2010-testgeneration.pdf 。
- **後續實證**:Virginia Tech 碩論〈Towards A Sufficient Set of Mutation Operators for SQL〉發現半數運算子在真實測試套件上的偵測分數明顯低於研究用套件〔二手〕 https://vtechworks.lib.vt.edu/handle/10919/32526 。
- **LINQ/ORM**:Stryker.NET 有 LINQ 方法變異〔原文節錄〕 https://stryker-mutator.io/docs/stryker-net/mutations/ :`First()`↔`FirstOrDefault()`、`Any()`↔`All()`、`OrderBy()`↔`OrderByDescending()`、`Take()`↔`Skip()`、`Count()`→`Sum()`、`Union()`↔`Intersect()` 等,加上一般的相等、邏輯運算子變異。**它不解析 SQL 字串**(字串只會整個換成空字串)——所以 Dapper 的 SQL 文字需要另一套運算子,Tuya 的分類正好可用。**沒查到**專門針對 EF Core/LINQ-to-SQL 語意(例如 `Include` 拿掉、`AsNoTracking`、`Where` 順序)的學術變異研究。
- **效能面的變異:沒有先例**。Tuya 的運算子全部是殺「結果錯」的;我沒找到任何文獻定義「把查詢改慢但結果不變」的變異運算子集合(例如拿掉分頁、把批次查詢改成迴圈、`SELECT` 多撈欄位、條件包函式讓索引失效)並評估測試能不能抓到。AMOEBA 方向相反(找引擎的錯)。**這一塊是自己發明。**

**判斷(回答問題 1)**:需求面——有成熟理論(2007 起)、有分類可逐字照用、有 .NET 可接的覆蓋工具,學術原型等級但可用。效能面——用選擇點做 review 沒有先例,但形狀可行:變異體「結果相同、成本不同」,所以殺它的不能是結果斷言,只能是次數預算或計畫/buffers 斷言,實驗 8 就是驗這件事。

---

### G. AI/LLM 輔助查詢最佳化(2023–2026)

| 工作 | 來源 | 給模型什麼 | 怎麼驗等價/效果 | 限制 |
|---|---|---|---|---|
| **Narasayya、Chaudhuri**,〈Leveraging Query Optimizers to Verify the Soundness of LLM-based Query Rewrites…〉CIDR 2026 | 〔原文〕 https://www.vldb.org/cidrdb/papers/2026/p33-narasayya.pdf | 逐字:「We augment each prompt with additional information: (a) The total number of rows of each table referenced in the query. (b) Information extracted from executing the plan for the original query specifically: the logical/physical operators in the plan, and for each operator its estimated cost, estimated cardinality and actual…」 | QO-Verify:用最佳化器自己的轉換規則驗等價;「The median time for QO-Verify overall is around 0.85 sec.」 | 摘要:「since LLMs cannot guarantee semantic equivalence of the rewrite, checking if the rewritten query is indeed equivalent is a major impediment that limits the practical adoption」;§1:「on TPC-DS the state-of-the-art query equivalence checkers are unable to verify equivalence for any of the LLM generated rewrites.」並指出公開基準很可能在訓練資料裡,所以改用 118 道企業私有查詢 |
| **GenRewrite**(arXiv 2403.09060,v3 2025-12) | 〔原文摘要〕 | 自然語言改寫規則(NLR2)當提示 | 「counterexample-guided technique that iteratively corrects the syntactic and semantic errors in the rewritten query」 | TPC-DS 上的結果;等價靠反例測試,不是證明 |
| **LLM 索引調校 vs DTA**(Wang、Wu、Narasayya、Chaudhuri,arXiv 2603.09181,2026) | 〔原文節錄〕 | 查詢、schema、計畫資訊(估計成本與基數) | 以**實際執行時間**為準 | 「they suffer from high variance in index recommendation quality」;LLM 勝出的多是「DTA's recommendation is misled by inaccurate optimizer cost estimates」的查詢;但以估計成本看 LLM「often substantially worse than DTA」 |
| **λ-Tune**(Giannakouris、Trummer,arXiv 2411.03500,SIGMOD 2025) | 〔摘要〕 | 「a large input document, describing the tuning context」,把提示組裝當成本最佳化問題、限制 token | 產生數個候選設定、實跑挑最好 | 對象是 OLAP 的系統參數與索引 |
| **LLM-QO**(Tan 等,arXiv 2502.05562,2025) | 〔摘要〕 | 「the database's meta data, queries and corresponding plans」序列化成文字,並微調 | 直接產生執行計畫 | 作者自述「generalization, efficiency and adaptivity deserve further research efforts」 |
| LLM4Hint(2507.03384)、LLM Evolutionary Sampling(2602.10387)、LLMIA(2503.07884)、LLM-R²、DB-GPT、QUITE(2506.07675) | 〔二手〕 | 統計與計畫太長,要壓縮或編成 soft prompt | — | 未讀原文 |
| Google AlloyDB `ai.tune_sql` | 〔二手〕 https://docs.cloud.google.com/alloydb/docs/tune-sql-queries-ai | 執行計畫 | — | 產品文件,未讀 |

**「光看 SQL 文字會判錯」有沒有實證?** 沒找到直接做「只給 SQL 文字 vs 加給統計與計畫」消融、並報告判錯率的論文。間接證據:(1) 上表每一篇有效果的系統都額外餵了列數、計畫或統計,沒有一篇只給 SQL;(2) 微軟那篇特意加了「每張表總列數」與「原查詢實際執行的計畫資訊」;(3) RegreSQL 作者的實務斷言「You can't tell from reading SQL」(投影片,非實驗);(4) Leis 論文顯示連最佳化器拿著統計都會估錯千倍。**這個消融是可以自己做的實驗(實驗 9)。**

**判斷**:學術原型到大廠內部評估階段。共通結論三條——要給脈絡(列數、計畫、統計);LLM 的建議變異大,**一定要有獨立的驗證步驟**(實跑、反例、最佳化器驗證);以估計成本當裁判會冤枉也會放過。對我們的情境:AI 寫 SQL 時,工具鏈該提供的是「把假設檔的列數與流量、加上 EXPLAIN 結果,塞進 AI 的視野」,而不是期待 AI 從 SQL 文字推效能。

---

### H. 先假設後校正

- **SPE(Smith、Williams 2003)**〔原文〕——這就是「先 mock 打底、之後校正」的方法論出處:
  - §3.3 上下界策略(A-1 已引)。
  - §3.5 標題「Use Performance Measurements to Gather Data For Constructing SPE Models and Validating Their Results」;內文「Even when you begin with estimates, use the models to study the sensitivity of model results to the estimates. Identify estimates with the greatest sensitivity, and obtain measurements to substitute for the estimates as early as possible.」「Mix measurements of implemented components with walkthroughs of others to develop model specifications.」
  - 基線與變更管制:「Baselines for scenarios and models should be established following their initial validation and verification. Once an artifact has been baselined, it may only be changed using the established change control procedure.」
- **Woodside、Franks、Petriu**,〈The Future of Software Performance Engineering〉FOSE 2007〔原文〕 https://www.ctr.unican.es/asignaturas/dec/Doc/Woodside_2007-PerformanceEngineering.pdf :「Model validation: validation is critical for a model created to represent an existing system in detail. For a planned system, on the contrary, it is a non-issue. The model simply summarizes the designer's knowledge. Like a project budget, which also represents the future, it represents knowledge with uncertainty which is validated by experience in using it. Like a budget, it has an element of risk.」——把假設當**預算**看:事前不驗真偽,事後對帳。同文也承認模型與量測的整合一直沒做好(搜尋摘要轉述「this integration has been elusive」〔二手〕)。
- **Smith**,〈Software Performance Engineering Then and Now: A Position Paper〉WOSP-C/ICPE 2015〔原文摘要〕 https://research.spec.org/icpe_proceedings/2015/wospc/p1.pdf :「Despite its effectiveness, performance problems continue to occur.」
- **SRE 書**:intent 的前置條件之一是 performance metrics,而「Deriving appropriate performance metrics for a service can involve load testing and resource usage monitoring.」
- **資料庫內建的「估計對實際」回饋**是同一個想法的機器版:Leis 論文 §4.1 提到 PostgreSQL 9.5 起雜湊表依實際列數重調;SQL Server 自動計畫修正「If the forced plan is not better than the regressed plan, the new plan will be unforced」;RegreSQL `--analyze` 模式檢查「cardinality error (q-error)」。

**怎麼判斷假設偏到要重看決策**——文獻給的是原則,沒有現成的數字門檻;可組合的依據:
1. **敏感度優先**(SPE §3.5):不是每個假設都要追,先追「改了它結論會翻」的那幾個。機器化做法:把列數設成下界與上界各問一次計畫,**兩次計畫不同的查詢才標成「對假設敏感」**。
2. **用 q-error 當偏離量**(Leis §3.1 的定義:「the factor by which an estimate differs from the true cardinality」,10 與 1000 對 100 都是 q-error 10)。假設 vs 實測的列數、選擇率、QPS 都可用同一把尺。
3. **門檻的參考點**:Leis 的資料顯示單表 q-error 的 95 分位在好的系統是 2–8;以「實測落在宣告的上下界之外」為硬觸發、「q-error > 某倍(例如 10,一個數量級)」為軟觸發是合理起點——**這個數字是我建議的起點,不是文獻給的**。
4. **保存期限**(SRE「Data becomes stale」):每筆假設帶確認日期,過期就提醒。

**判斷**:「先假設後校正」本身有方法論支持(成熟度:方法論成熟、工具化不足——Woodside 明講整合沒做好)。使用者提的「先用 mock 把功能打底、正式使用時再校正」跟 SPE 的做法一致;**文獻沒給的是校正的自動化流程與重看門檻,那部分要自己定、自己驗(實驗 6、7)。**

---

### I. 能用命令列或 API 拿到資料的觀測與資料庫工具

> 查證日:2026-12-08。每項的引句都是當天用 WebFetch 讀官方頁面取得;讀取工具會先把頁面交給小模型摘錄,所以**引號內的句子是摘錄結果,正式引用前請點網址對一次原文**。沒讀到原文、只憑印象的地方一律標「〔未查證〕」。
> 本機盤點(唯讀):`dotnet 9.0.117`;`dotnet tool list -g` 是空的;有 `sqlcmd`、`sqlite3`、`jq`、`curl`、`ab`、`k6`、`python3.14`、`docker`(映像有 postgres:17、mssql 2022、grafana/grafana);**沒有** `dotnet-counters`、`dotnet-trace`、`dotnet-monitor`、`promtool`、`logcli`、`tempo-cli`、`gcx`、`az`、`aws`、`psql`、`mysql`、`pgbadger`、`pt-query-digest`、`newrelic`、`sentry`、`pup`、`otelcol`。

先講結論(一句人話):**「每端點請求數與延遲分位數」靠指標後端(Prometheus 類)最穩,「每道 SQL 的次數與耗時」靠資料庫自己的統計檢視最準**;trace 與 log 類工具兩種都估得出來,但會被取樣與保留期打折。所有工具都能用命令列或 HTTP API 取數,差別在權杖能不能縮到唯讀、查詢要不要錢、以及 SQL 文字會不會把個資帶出來。

#### I.0 總表

| 工具 | 每端點請求數/尖峰 | 延遲分位數 | 每道 SQL 次數與耗時 | 輸出 | 認證 | 授權 | 適合 AI 唯讀 |
|---|---|---|---|---|---|---|---|
| Prometheus | 拿得到(要有 `http.route` 標籤) | 拿得到(直方圖桶估算) | 只有接了 exporter 或用戶端 DB 指標才有 | JSON | 本體預設無;可設 basic auth/TLS | Apache-2.0〔未查證〕 | 適合;API 本來就只讀,但沒有權限分層 |
| Grafana(API/gcx) | 透過資料來源轉查 | 同左 | 同左 | JSON/YAML | 服務帳號權杖(Viewer) | AGPLv3;gcx 為 Apache 2.0 | 很適合;Viewer 權杖即可查 |
| Loki(logcli) | 拿得到(從 log 算,要有結構化欄位) | 拿得到(`quantile_over_time`+`unwrap`) | 只有把 SQL log 送進去才有 | 文字/raw/jsonl、API 為 JSON | 本體無;靠前置代理 | AGPLv3 | 可以;但 log 最容易帶個資 |
| Tempo / Jaeger | 估得到(受取樣影響) | 估得到(TraceQL metrics) | 估得到(DB span) | JSON/protobuf | 本體無;多租戶用標頭 | AGPLv3 / Apache-2.0〔未查證〕 | 可以;次數要標「取樣後」 |
| OTel Collector | 不能查(不是儲存) | 不能查 | 不能查 | 檔案匯出為 OTLP JSON 行 | — | Apache-2.0〔未查證〕 | 只能當「落檔再離線算」的來源 |
| Azure Monitor / App Insights | 拿得到(`requests` 表) | 拿得到(KQL `percentile`) | 拿得到(`dependencies` 表,受取樣影響) | JSON/TSV/表格 | Entra 身分+RBAC | 商用計費 | 適合;有唯讀角色,有限流 |
| AWS CloudWatch | 拿得到(要有對應指標或 log) | 拿得到(延伸統計或 Logs Insights) | 只有 log 或自訂指標才有 | JSON/文字/表格 | IAM | 商用計費 | 適合;有唯讀受管政策,查詢按量計費 |
| Datadog(API/pup) | 拿得到 | 拿得到 | 拿得到(APM/DBM,須另購) | JSON/CSV/YAML 等 | API 金鑰+應用程式金鑰(可限範圍) | 商用;pup 為 Apache 2.0 | 適合;應用程式金鑰可只給查詢範圍 |
| New Relic(CLI/NerdGraph) | 拿得到(NRQL) | 拿得到(NRQL `percentile`) | 拿得到(APM 資料) | JSON/文字/YAML | 使用者金鑰(綁人) | 商用 | 可以;但文件沒寫唯讀金鑰,要靠角色 |
| Sentry(API/新版 CLI) | 估得到(span 資料集,受取樣影響) | 拿得到(`p95(span.duration)`) | 估得到(DB span) | JSON | Bearer 權杖(`org:read`) | FSL(非 OSI) | 可以;範圍可縮到 `org:read` |
| Elastic(ES\|QL/_search) | 拿得到(APM 交易指標) | 拿得到(直方圖欄位) | 估得到(span) | JSON/CSV/TSV 等 | API 金鑰(可限角色) | AGPLv3/SSPL/ELv2 三選 | 適合;金鑰可限 `read` |
| 資料庫統計(Query Store / pg_stat_statements / performance_schema) | 拿不到(資料庫不知道端點) | 多數只有平均與極值;MySQL 有 p95/p99 | **最準** | 文字/CSV | 資料庫帳號+檢視權限 | 內建 | 適合;開唯讀監看帳號 |
| .NET 端(dotnet-counters/monitor、內建指標) | 拿得到(單一程序、當下) | 拿得到(直方圖) | 拿得到(用戶端 DB 指標) | CSV/JSON/Prometheus 文字 | 同使用者或 API 金鑰 | MIT〔未查證〕 | 開發機適合;不是歷史資料庫 |

---

#### I.1 Prometheus

- **拿得到哪些數字**:指標有 `http.route` 類標籤時,每端點請求數(`increase(..._count[1d])`)、尖峰(`max_over_time(rate(...)[1d:1m])`)、延遲分位數(`histogram_quantile`)都拿得到。每道 SQL 要另外接 exporter(見 I.14)或應用程式吐 `db.client.operation.duration`;預設拿不到 SQL 文字。
- **取數範例**(官方):
  - `curl 'http://localhost:9090/api/v1/query?query=up&time=2015-07-01T20:10:51.781Z'`
  - `curl 'http://localhost:9090/api/v1/query_range?query=up&start=2015-07-01T20:10:30.781Z&end=2015-07-01T20:11:00.781Z&step=15s'`
  - `promtool query instant <server> <expr>`、`promtool query range --start --end --step <server> <expr>`(官方描述:"Run instant query." / "Run range query.";`-o, --format` 為 "Output format of the query.",預設 `promql`;頁面沒列可用值,`json` 是否可用〔未查證〕)。
- **輸出格式**:JSON,外層固定 `"status": "success" | "error", "data": <data>`。
- **認證**:API 頁沒寫認證。資安頁明講:"It is presumed that untrusted users have access to the Prometheus HTTP endpoint and logs." 以及 "They have access to all time series information contained in the database"。支援 TLS 與 basic auth("Prometheus, and most exporters, support TLS.")。
- **授權**:Apache-2.0〔未查證,憑印象〕。
- **適不適合 AI 唯讀**:適合。查詢 API 本身不寫資料;管理 API 預設關("This is disabled by default.")。但沒有「只准查某些指標」的分層,要靠前置代理。自架沒有查詢費,只有查詢逾時與負載。
- **個資與權限注意**:官方立場是 "metrics are not considered secret."——所以**不要把使用者識別碼、原始網址、SQL 文字放進標籤**。預設保留期 15 天("the retention time defaults to `15d`"),要看月度趨勢得調長或接遠端儲存。
- 網址:<https://prometheus.io/docs/prometheus/latest/querying/api/>、<https://prometheus.io/docs/prometheus/latest/command-line/promtool/>、<https://prometheus.io/docs/operating/security/>、<https://prometheus.io/docs/prometheus/latest/storage/>

#### I.2 Grafana

- **拿得到哪些數字**:Grafana 自己不存資料,拿得到什麼取決於背後的資料來源;它的價值是**一把權杖、一個入口查所有來源**。
- **官方 CLI 有三種,別搞混**:
  1. `grafana cli`(舊名 grafana-cli):"a small executable bundled with Grafana server",只有 "`plugins` and `admin` commands",**不能查資料**。
  2. `grafanactl`:已被 gcx 取代("If you want to migrate from `grafanactl` to `gcx`, search-and-replace `grafanactl` with `gcx`.")。
  3. **`gcx`**:"`gcx` is a single CLI that allows you and your AI coding agent structured access to both Grafana…";"available for Grafana Cloud and Grafana OSS/Enterprise v12 or later."
- **取數範例**:
  - `gcx metrics query 'rate(http_requests_total[5m])' --since 1h`、`gcx logs query '{app="nginx"} |= "error"' --since 1h`(出自 gcx README)。
  - HTTP API:`POST /api/ds/query`("Queries a data source having a backend implementation."),或 `GET /api/datasources/proxy/uid/:uid/*`("Proxies all calls to the actual data source identified by the `uid`.")。
- **輸出格式**:JSON;gcx 用 `-o json` 或 `-o yaml`。
- **認證**:服務帳號權杖,`Authorization: Bearer glsa_…`。"Service accounts replace API keys as the primary way to authenticate applications that interact with Grafana." gcx 用環境變數 `GRAFANA_SERVER`、`GRAFANA_TOKEN`。
- **授權**:Grafana 本體 AGPLv3(2021-04-20 起,"our core open source projects will be moving from the Apache License v2.0 to AGPLv3.");gcx README 寫 "Apache 2.0"。
- **適不適合 AI 唯讀**:很適合。gcx 認證頁原句:"**Viewer** is enough for querying (metrics, logs, traces, profiles) and reading dashboards or folders." 權杖預設不過期("By default, service account tokens don't have an expiration date."),**要自己設到期日**。
- **個資與權限注意**:`/api/ds/query` 需要哪個權限,資料來源 API 頁沒寫(只說 Enterprise 的部分端點要特定權限)〔沒查到〕。Viewer 能查的資料來源若含 log,就等於能讀 log 內的個資。
- 網址:<https://grafana.com/docs/grafana/latest/cli/>、<https://grafana.com/docs/grafana/latest/as-code/observability-as-code/grafana-cli/gcx/overview/>、<https://grafana.com/docs/grafana/latest/ai-tools/grafana-cli/gcx/authentication/>、<https://github.com/grafana/gcx>、<https://grafana.com/docs/grafana/latest/developers/http_api/data_source/>、<https://grafana.com/docs/grafana/latest/administration/service-accounts/>、<https://grafana.com/licensing/>

#### I.3 Loki(logcli、LogQL 指標查詢)

- **拿得到哪些數字**:只要每筆請求 log 有端點與耗時欄位,就能算每端點次數(`count_over_time`)與分位數(`quantile_over_time` 配 `unwrap`)。SQL 統計要先把 SQL log 送進 Loki。
- **取數範例**:`logcli query '{service_name="website"}'`;指標式 `sum by (host) (rate({job="mysql"} |= "error" != "timeout" | json | duration > 10s [1m]))`;HTTP 為 `GET /loki/api/v1/query` 與 `/loki/api/v1/query_range`。
- **輸出格式**:logcli `-o` 可選 "[default, raw, jsonl]";API 回 JSON,`resultType` 為 `matrix`/`vector`/`streams`。
- **認證**:"authorization is not part of the Loki API"、"Authorization needs to be done separately";多租戶用 `X-Scope-OrgID`。logcli 讀 `LOKI_ADDR`、`LOKI_USERNAME`、`LOKI_PASSWORD`、`LOKI_BEARER_TOKEN`、`LOKI_ORG_ID`。
- **授權**:AGPLv3。
- **適不適合 AI 唯讀**:可以,但要自己在前面擋一層(或走 Grafana Viewer 權杖)。logcli 預設只回 30 筆("The output is limited to 30 entries by default; use --limit to increase."),**用它數次數時要用指標式查詢,不要數回來的行**。
- **個資與權限注意**:log 是最容易夾帶個資的來源(請求本文、信箱、SQL 字面值)。Loki 文件沒查到預設遮罩機制〔沒查到〕。
- 網址:<https://grafana.com/docs/loki/latest/query/logcli/>、<https://grafana.com/docs/loki/latest/query/logcli/getting-started/>、<https://grafana.com/docs/loki/latest/query/metric_queries/>、<https://grafana.com/docs/loki/latest/reference/loki-http-api/>

#### I.4 Tempo / Jaeger

- **拿得到哪些數字**:單一請求裡跑了幾道 SQL(最直接回答「每請求查詢數」)、每道 span 耗時;用 TraceQL metrics 可算速率與分位數。**次數是取樣後的數字**,除非 100% 取樣。
- **取數範例**:
  - Tempo:`curl -G -s http://localhost:3200/api/search --data-urlencode 'q={ status=error }' | jq`;`GET /api/traces/<traceid>`;`GET /api/metrics/query_range?q=…`(回 "Prometheus-like time-series")。
  - tempo-cli:`tempo-cli query api search localhost:3200 '{status = error}' now-1h now`、`tempo-cli query api metrics localhost:3200 '{} | rate() by (resource.service.name)' now-1h now`。官方定位:"Although it's not required for a working installation, Tempo CLI can be helpful for deeper analysis or for troubleshooting."
  - Jaeger:gRPC `jaeger.api_v3.QueryService`("**Status**: Stable",埠 16685);HTTP `/api/traces/{trace-id}`(埠 16686)是內部介面:"This JSON API is intentionally undocumented and subject to change."
- **輸出格式**:Tempo 查 trace 預設 JSON,帶 `Accept: application/protobuf` 回 protobuf;tempo-cli 三個 `query api` 指令的輸出格式文件沒寫〔沒查到〕。
- **認證**:Tempo API 頁沒提認證〔沒查到〕;tempo-cli 有 `--org-id` 與 `--header`。Jaeger 頁也沒提。兩者實務上都靠前置代理。
- **授權**:Tempo AGPLv3;Jaeger Apache-2.0〔未查證〕。
- **適不適合 AI 唯讀**:可以。要寫腳本長期依賴的話,Jaeger 只能靠 gRPC 那支穩定介面,HTTP JSON 不保證不變。
- **個資與權限注意**:見 I.13 末段的 `db.query.text` 遮罩規則;span 屬性常夾帶網址參數與使用者識別碼。
- 網址:<https://grafana.com/docs/tempo/latest/api_docs/>、<https://grafana.com/docs/tempo/latest/operations/tempo_cli/>、<https://www.jaegertracing.io/docs/latest/architecture/apis/>

#### I.5 OpenTelemetry Collector

- **拿得到哪些數字**:**它不是儲存,沒有查詢能力**。官方定義:"vendor-agnostic implementation of how to receive, process and export telemetry data.";頁面完全沒提儲存或查詢。
- **能做的**:用 file exporter 把指標、trace、log 落成檔,再用 `jq`/`python` 離線算。官方:"Writes telemetry data to files on disk.";預設格式 "Newline-delimited OTLP JSON, one line per batch";`format` 為 "either `json` or `proto`";穩定度 "alpha: traces, metrics, logs"。
- **取數範例**:設定 `exporters: file: { path: ./otel.jsonl }`,之後 `jq` 讀 `resourceMetrics[].scopeMetrics[].metrics[]`(欄位路徑是 OTLP JSON 的結構〔未在本次查證逐欄確認〕)。
- **輸出格式**:JSON 行或 protobuf。
- **認證**:落檔無認證,靠檔案系統權限。
- **授權**:Apache-2.0〔未查證〕。
- **適不適合 AI 唯讀**:適合當**本機實驗**與「不想起一整套後端」時的來源;不適合當長期歷史庫(沒有索引、要自己輪替)。file exporter 還在 alpha。
- **個資與權限注意**:檔案內容就是全部遙測原文,含 SQL 文字與任何屬性;檔案放哪、誰讀得到要自己管。
- 網址:<https://opentelemetry.io/docs/collector/>、<https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/exporter/fileexporter/README.md>

#### I.6 Azure Monitor / Application Insights

- **拿得到哪些數字**:`requests` 表可算每端點每日與尖峰次數、分位數;`dependencies` 表有 SQL 呼叫的次數與耗時(受取樣影響,KQL 要用 `itemCount` 還原〔未查證〕)。
- **取數範例**(官方):
  - `az monitor app-insights query --app <guid> --analytics-query 'requests | summarize count() by bin(timestamp, 1h)' --offset 1h30m`
  - `az monitor log-analytics query -w <workspace-guid> --analytics-query "AzureActivity | summarize count() by bin(TimeGenerated, 1h)" -t P3DT12H`
  - 另有 `az monitor app-insights metrics show`("View the value of a single metric.")、`events show`。
- **輸出格式**:預設 `json`;可選 "json, jsonc, none, table, tsv, yaml, yamlc"。
- **認證**:`az login` 的 Entra 身分加 Azure RBAC。兩支查詢指令都屬擴充套件(`application-insights`、`log-analytics`),第一次執行會自動安裝——**在禁止安裝的環境要事先裝好**。
- **授權**:商用,按資料攝取與保留計費;查詢本身的單價本次沒查〔沒查到〕。
- **適不適合 AI 唯讀**:適合。Log Analytics Reader 角色:"View and search all monitoring data." 還能做資料表層級授權("Optional permissions that define specific data types in the workspace that you can access.")。限流:"Query rate | 200 queries per 30 seconds"、"Concurrent Analytics queries | 5"(皆為每使用者)。
- **個資與權限注意**:Log Analytics Reader 能讀**整個工作區**所有表,範圍偏大,建議用資料表層級或資源範圍授權縮小。.NET 的 SQL 指令全文預設收不收,這次讀到的 dependencies 頁沒寫〔沒查到;舊文件有 `EnableSqlCommandTextInstrumentation` 選項,未查證現況〕。
- 網址:<https://learn.microsoft.com/en-us/cli/azure/monitor/app-insights?view=azure-cli-latest>、<https://learn.microsoft.com/en-us/cli/azure/monitor/log-analytics?view=azure-cli-latest>、<https://learn.microsoft.com/en-us/azure/azure-monitor/logs/manage-access>、<https://learn.microsoft.com/en-us/azure/azure-monitor/fundamentals/service-limits>(後兩頁是透過 GitHub 上的文件原始檔 `MicrosoftDocs/azure-monitor-docs` 讀的)

#### I.7 AWS CloudWatch

- **拿得到哪些數字**:有對應指標(例如負載平衡器的每目標請求數、自訂 EMF 指標)或結構化 log 時,次數與分位數都拿得到。SQL 統計只有 log 或 RDS Performance Insights(本次沒查)。
- **取數範例**(官方):
  - `aws cloudwatch get-metric-data --metric-data-queries file://file.json --start-time 2024-09-29T22:10:00Z --end-time 2024-09-29T22:15:00Z`
  - `aws logs start-query --log-group-name … --start-time … --end-time … --query-string '…'`,再用 `get-query-results` 拿結果("You can use GetQueryResults to retrieve the results of a query, using the `queryId` that `StartQuery` returns.")。**是兩步、非同步**。
- **輸出格式**:`--output` 可選 json、text、table、yaml、yaml-stream、off。
- **認證**:IAM 憑證。
- **授權**:商用。
- **適不適合 AI 唯讀**:適合。受管政策 `CloudWatchReadOnlyAccess`("Provides read only access to CloudWatch.")已含 `cloudwatch:Get*`、`logs:StartQuery`、`logs:Get*`、`logs:FilterLogEvents`。**查詢要錢**:定價頁寫 GetMetricData 不在免費額度內("these 3 operations are always charged"),Metrics Insights 為 "$0.01 per 1,000 metrics analyzed";Logs Insights 每 GB 掃描量的單價這次沒讀到〔沒查到〕。限制:"Queries time out after 60 minutes of runtime."、"You can have up to 100 concurrent CloudWatch Logs insights queries"。
- **個資與權限注意**:唯讀政策範圍是 `Resource: *`,等於能讀所有 log 群組;要縮就自訂政策限定 log 群組。保留與降取樣:"Data points with a period of 60 seconds (1-minute) are available for 15 days."、5 分鐘粒度 63 天、1 小時粒度 455 天——**超過 15 天就看不到分鐘級尖峰**。
- 網址:<https://docs.aws.amazon.com/cli/latest/reference/cloudwatch/get-metric-data.html>、<https://docs.aws.amazon.com/cli/latest/reference/logs/start-query.html>、<https://docs.aws.amazon.com/aws-managed-policy/latest/reference/CloudWatchReadOnlyAccess.html>、<https://aws.amazon.com/cloudwatch/pricing/>

#### I.8 Datadog

- **拿得到哪些數字**:指標、log、trace 都能查;每道 SQL 的統計要 APM 或 Database Monitoring(產品細節本次沒查〔沒查到〕)。
- **官方 CLI**:Datadog 的 CLI 文件頁只介紹 **Pup**:"a comprehensive, AI-agent-ready command-line interface";README:"A comprehensive, AI-agent-ready CLI covering a wide range of Datadog product domains."。`dogshell` 與 `datadog-ci` 在該頁沒出現(datadog-ci 是 CI 用途,不是查資料〔未查證〕)。
- **取數範例**:
  - `pup metrics query --query="avg:system.cpu.user{*}"`、`pup logs search --query="status:error" --from="1h"`;trace 有 `traces search`、`traces aggregate`、`traces metrics`。
  - API:`curl -X GET "https://api.${DD_SITE}/api/v1/query?from=${from}&to=${to}&query=${query}" -H "Accept: application/json" -H "Authorization: Bearer ${DD_BEARER_TOKEN}"`;官方建議新寫的改用 v2:"Datadog recommends using the v2 `/api/v2/query/timeseries` endpoint over this endpoint"。
- **輸出格式**:pup `-o` 可選 "`json`, `table`, `yaml`, `csv`, `tsv`, or `markdown` where supported",預設 json。
- **認證**:pup 優先 OAuth2("OAuth2 is preferred; run `pup auth login`"),退回 `DD_API_KEY`+`DD_APP_KEY`。
- **授權**:服務商用;pup 本身 "Apache License 2.0"。
- **適不適合 AI 唯讀**:適合。應用程式金鑰可限範圍:"Scoped application keys are granted only the scopes specified by the user, and no other additional permissions.";查時序只需 `timeseries_query`("This endpoint requires the `timeseries_query` permission.")。**不限範圍的金鑰等於建立者本人的全部權限**("by default have the permissions of the user who created them.")。共用要用服務帳號。pup README 沒有唯讀模式的說明。限流:各端點不同,看回應標頭 `X-RateLimit-*`,超過回 429;查詢類的具體上限頁面沒列〔沒查到〕。
- **個資與權限注意**:pup 涵蓋大量寫入指令,給 AI 用**一定要發只含讀取範圍的金鑰**,不要用 OAuth 登入後的個人身分。
- 網址:<https://docs.datadoghq.com/cli/>、<https://github.com/DataDog/pup>、<https://docs.datadoghq.com/api/latest/metrics/>、<https://docs.datadoghq.com/api/latest/rate-limits/>、<https://docs.datadoghq.com/account_management/api-app-keys/>

#### I.9 New Relic

- **拿得到哪些數字**:NRQL 查 `Transaction` 可得每端點次數與 `percentile`;SQL 層級要 APM 的資料庫資料(本次沒逐項查〔沒查到〕)。
- **取數範例**:
  - `newrelic nrql query --accountId 12345678 --query 'SELECT count(*) FROM Transaction TIMESERIES'`
  - NerdGraph:`actor { account(id: YOUR_ACCOUNT_ID) { nrql(query: "SELECT count(*) FROM Transaction SINCE 1 HOUR AGO") { results } } }`;規定 "You must include the `results` field in your query."
- **輸出格式**:CLI `--format` 為 JSON、Text、YAML,預設 JSON。
- **認證**:使用者金鑰:"A user key is required to use NerdGraph, our GraphQL API, which is used for querying data and configuring features."、"A user key is tied to a specific New Relic user, and cannot be transferred."
- **授權**:商用。
- **適不適合 AI 唯讀**:可以但要多一步。API 金鑰頁**沒有提到唯讀金鑰**;同一把使用者金鑰既能查也能改設定,唯讀只能靠把那個使用者的角色設成唯讀〔角色細節沒查到〕。限流:"This limit is 3,000 queries per account per minute."、"We limit repetitive queries to 120 per minute.";查詢時限 "Original Data option: 1 minute";"The default timeout for querying with NerdGraph is 5 seconds."
- **個資與權限注意**:使用者金鑰能查「你被授權的所有帳號」,不限建金鑰的那個帳號。
- 網址:<https://docs.newrelic.com/docs/new-relic-solutions/tutorials/new-relic-cli/>、<https://github.com/newrelic/newrelic-cli/blob/main/docs/cli/newrelic_nrql_query.md>、<https://docs.newrelic.com/docs/apis/nerdgraph/examples/nerdgraph-nrql-tutorial/>、<https://docs.newrelic.com/docs/apis/intro-apis/new-relic-api-keys/>、<https://docs.newrelic.com/docs/query-your-data/nrql-new-relic-query-language/get-started/rate-limits-nrql-queries/>

#### I.10 Sentry

- **CLI 現況(跟印象不同,要注意)**:`docs.sentry.io/cli/` 現在轉址到新版文件。"Version 4 is a ground-up rewrite of the Sentry CLI.";"the tool is now called **`sentry`** (not `sentry-cli`)"。新版有 `api`、`event`、`explore`、`issue`、`log`、`span`、`trace` 等指令群。舊版 `sentry-cli` 的能力清單這次沒讀到原文〔沒查到;印象中是版本發佈、除錯檔與原始碼對應上傳,不能查效能資料〕。
- **拿得到哪些數字**:span 資料集可算每交易次數與分位數;DB span 可估每道查詢。受取樣率影響。
- **取數範例**:
  - `sentry explore my-org/cli -F span.op -F "p50(span.duration)" -F "p95(span.duration)" --dataset spans --period 1h`
  - REST:`GET /api/0/organizations/{organization_id_or_slug}/events/`,必填 `field`("At most 20 fields can be selected per request.")與 `dataset`(errors、logs、profile_functions、spans、tracemetrics、uptime_results)。
- **輸出格式**:JSON("All commands support `--json` for machine-readable output")。
- **認證**:`Authorization: Bearer <auth_token>`;CLI 可用 `SENTRY_AUTH_TOKEN`。
- **授權**:FSL;官方說它 "gives you all the freedoms provided you are not offering a commercial version of Sentry",兩年後 "turning into a bare Apache-2.0 license eventually"。
- **適不適合 AI 唯讀**:可以。該端點需要的範圍是 `org:admin`、`org:read`、`org:write` 三者之一,發 `org:read` 即可。官方提醒:"This endpoint is intended to get a table of results, and is not for doing a full export of data sent to Sentry." 限流與保留期該頁沒寫〔沒查到〕。
- **個資與權限注意**(.NET SDK):"It never sends the values of query parameters, so a parameterized query is sent as written.";但字面值預設照送:"Without it, statements are sent as your database client issued them, including any literal values."(要呼叫 `ConfigureDataCollection` 才會去掉)。HTTP 本文:"It defaults to all of them."
- 網址:<https://cli.sentry.dev/migrating-from-v3/>、<https://cli.sentry.dev/commands/explore/>、<https://docs.sentry.io/api/explore/query-explore-events-in-table-format/>、<https://docs.sentry.io/api/auth/>、<https://docs.sentry.io/platforms/dotnet/data-management/data-collected/>、<https://open.sentry.io/licensing/>

#### I.11 Elastic / Kibana

- **拿得到哪些數字**:APM 會把交易事件預先彙總成指標文件("either APM Server or managed inputs aggregates transaction events into latency distribution metrics."),用 `metricset.name: transaction` 找;欄位有 `transaction.name`、`transaction.duration.histogram`、`transaction.duration.summary`、`_doc_count`;資料流 `metrics-apm.transaction.<metricset.interval>-<namespace>`。怎麼從這些欄位算吞吐與分位數,該頁沒寫〔沒查到公式〕。
- **取數範例**:`curl -X POST "$ELASTICSEARCH_URL/_query" -H "Authorization: ApiKey $ELASTIC_API_KEY" -H "Content-Type: application/json" -d '{"query":"FROM … | STATS …"}'`(ES|QL,"Get search results for an ES|QL (Elasticsearch query language) query.");傳統的 `_search` 聚合這次沒另查。
- **輸出格式**:`format` 參數 "`csv`, `json`, `tsv`, `txt`, `yaml`, `cbor`, `smile`, `arrow`"。
- **認證**:API 金鑰;可指定角色與權限("configure access to specific Elasticsearch APIs and resources by assigning the key with predefined roles")。
- **授權**:原始碼 "available under SSPL 1.0, AGPLv3, and the Elastic License v2.";免費層級範圍這次沒讀到〔沒查到〕。
- **適不適合 AI 唯讀**:適合。ES|QL 端點只要 "Index privileges: `read`"。金鑰預設可不過期("By default the API key does not expire, but it's a good security practice to give the key a limited lifespan."),要自己設。
- **個資與權限注意**:`read` 權限若給到 log 與 span 索引,等於讀得到 SQL 文字與 log 個資;用索引樣式限定到 `metrics-apm.*`。
- 網址:<https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-esql-query>、<https://www.elastic.co/docs/solutions/observability/apm/metrics>、<https://www.elastic.co/docs/deploy-manage/api-keys/elasticsearch-api-keys>、<https://www.elastic.co/pricing/faq/licensing>

#### I.12 資料庫端

共同限制:**資料庫不知道 HTTP 端點**,所以每端點的數字拿不到;反過來,每道查詢的執行次數這裡最準(不受應用程式取樣影響)。

**(a) SQL Server:sqlcmd 撈 Query Store**

- 拿得到:"Query Store automatically captures a history of queries, plans, and runtime statistics, and retains these for your review."。`sys.query_store_runtime_stats` 有 `count_executions`("Total count of executions for the query plan within the aggregation interval.")、`avg_duration`/`min`/`max`/`stdev`/`last`("reported in microseconds")、`avg_logical_io_reads`、`avg_rowcount`。**沒有分位數欄位**。
- 預設開不開:"Query Store is enabled by default for new Azure SQL Database and Azure SQL Managed Instance databases.";新版 SQL Server 新建的資料庫預設 `READ_WRITE`(頁面用版本變數,摘錄讀不出版本號;印象是 2022〔未查證〕)。
- 取數範例(官方檢視名,查詢是照欄位組的):
  `sqlcmd -S <伺服器> -d <資料庫> -K ReadOnly -W -s"," -Q "SELECT TOP 50 q.query_id, SUM(rs.count_executions) AS execs, SUM(rs.avg_duration*rs.count_executions)/SUM(rs.count_executions) AS avg_us FROM sys.query_store_query q JOIN sys.query_store_plan p ON p.query_id=q.query_id JOIN sys.query_store_runtime_stats rs ON rs.plan_id=p.plan_id GROUP BY q.query_id ORDER BY execs DESC" -o qs.csv`
- 匯出:**沒查到官方的 Query Store 專用匯出功能**〔沒查到〕;實務就是對檢視下 `SELECT` 再用 `sqlcmd -s -W -o` 落檔。sqlcmd 文件沒提 JSON/CSV 輸出模式(`-s`:"Specifies the column-separator character."、`-W`:"Use this option together with the `-s` option when preparing data that you want to export to another application.");要 JSON 可在查詢尾端加 `FOR JSON`〔未查證〕。
- 認證與權限:`-U`/`-P`(官方警告 "Using `-P` is insecure.",改用 `SQLCMDPASSWORD`)、`-G`(Entra)、`-E`。讀統計檢視:"Requires the `VIEW DATABASE STATE` permission.",2022 起為 `VIEW DATABASE PERFORMANCE STATE`。
- 個資:`query_sql_text` 是 "SQL text of the query, as provided by the user. Includes whitespaces, hints, and comments."——**沒參數化的查詢,字面值就原樣存在裡面**(該頁沒明講字面值,這是由「as provided by the user」推得)。EF Core 與 Dapper 正常用法是參數化,但字串拼接的查詢會漏。Query Store 會不會存參數值:這次沒查到〔沒查到〕。
- 網址:<https://learn.microsoft.com/en-us/sql/relational-databases/performance/monitoring-performance-by-using-the-query-store>、<https://learn.microsoft.com/en-us/sql/relational-databases/system-catalog-views/sys-query-store-runtime-stats-transact-sql>、<https://learn.microsoft.com/en-us/sql/relational-databases/system-catalog-views/sys-query-store-query-text-transact-sql>、<https://learn.microsoft.com/en-us/sql/tools/sqlcmd/sqlcmd-utility>(皆透過 GitHub `MicrosoftDocs/sql-docs` 原始檔讀取)

**(b) PostgreSQL:psql 撈 pg_stat_statements**

- 拿得到:"The `pg_stat_statements` module provides a means for tracking planning and execution statistics of all SQL statements executed by a server."。欄位 `calls`、`total_exec_time`、`mean_exec_time`、`min`/`max`/`stddev_exec_time`(毫秒)、`rows`、`queryid`。**沒有分位數**。是**自上次重設以來的累計值**,要算「每日」得自己定時拍快照相減。
- 前置:"The module must be loaded by adding `pg_stat_statements` to shared_preload_libraries in `postgresql.conf` … a server restart is needed"。上限 "The default value is 5000."(超過會淘汰,低頻查詢可能不見)。
- 取數與匯出:`psql --csv -X -c "SELECT queryid, calls, total_exec_time, mean_exec_time, rows, query FROM pg_stat_statements ORDER BY total_exec_time DESC LIMIT 50" > pgss.csv`(`--csv`:"Switches to CSV (Comma-Separated Values) output mode.")。本機沒有 `psql`,可用 `docker exec <容器> psql …`。
- 權限:"For security reasons, only superusers and roles with privileges of the `pg_read_all_stats` role are allowed to see the SQL text and `queryid` of queries executed by other users."——**給 AI 的帳號授 `pg_read_all_stats`(或 `pg_monitor`)即可,不必給資料表讀取權**。
- 個資:常數會被換掉("the constant is replaced by a parameter symbol, such as `$1`"),所以**文字預設不含字面值**,是三家資料庫裡最乾淨的。
- 網址:<https://www.postgresql.org/docs/current/pgstatstatements.html>、<https://www.postgresql.org/docs/current/app-psql.html>

**(c) MySQL:performance_schema 與 sys schema**

- 拿得到:`events_statements_summary_by_digest` 有 `COUNT_STAR`、`SUM_TIMER_WAIT`、`AVG_TIMER_WAIT`、`FIRST_SEEN`、`LAST_SEEN`,**而且有分位數**:"`QUANTILE_95`: The 95th percentile of the statement latency, in picoseconds. This percentile is a high estimate, computed from the histogram data collected."(另有 `QUANTILE_99`、`QUANTILE_999`)。`sys.statement_analysis` 是整理好的檢視("These views list normalized statements with aggregated statistics. By default, rows are sorted by descending total latency.")。
- 取數範例:`mysql --batch -e "SELECT DIGEST, COUNT_STAR, AVG_TIMER_WAIT, QUANTILE_95, DIGEST_TEXT FROM performance_schema.events_statements_summary_by_digest ORDER BY SUM_TIMER_WAIT DESC LIMIT 50" > digest.tsv`(`--batch` 輸出 tab 分隔〔mysql 用戶端選項本次未查證〕)。
- 上限:表滿了會併進一列 "special “catch-all” row with `DIGEST` = `NULL`"——**看到 NULL 那列很大,代表統計已不完整**。
- 權限:需要對 `performance_schema` 的 `SELECT`〔本次未查到官方最小權限原句〕。
- 個資:`DIGEST_TEXT` 已正規化("Literal values are converted to parameter markers. A normalized statement does not retain information such as names, passwords, dates, and so forth.");但 **`QUERY_SAMPLE_TEXT` 是原句樣本**("A sample SQL statement that produces the digest value in the row."),會帶字面值——查詢時不要選這欄。
- 網址:<https://dev.mysql.com/doc/refman/8.4/en/performance-schema-statement-summary-tables.html>、<https://dev.mysql.com/doc/refman/8.4/en/performance-schema-statement-digests.html>、<https://dev.mysql.com/doc/refman/8.4/en/sys-statement-analysis.html>

**(d) 離線分析慢查詢紀錄**

- **pgBadger**:"pgBadger is a PostgreSQL log analyzer built for speed providing fully detailed reports";要先開 `log_min_duration_statement = 0`(官方:"You must first enable SQL query logging to have something to parse:");輸出 "text, html, bin or json";`--anonymize`:"obscure all literals in queries";授權 "PostgreSQL Licence"。例:`pgbadger /var/log/postgresql.log`。注意:把 `log_min_duration_statement` 設 0 等於每道查詢都寫 log,**字面值全進 log 檔**,量也大。網址:<https://github.com/darold/pgbadger>
- **pt-query-digest**:"analyzes MySQL queries from slow, general, and binary log files.";`--output` 有 report、slowlog、json、**json-anon**("JSON without example queries")、secure-slowlog("MySQL slow log with anonymized queries");指紋定義 "A fingerprint is an abstracted version of the query text with literals removed, whitespace collapsed, and so forth.";報表有 95 分位("The 95% column shows the 95th percentile")。授權 GPL v2 或 Perl Artistic。例:`pt-query-digest slow.log`。**只支援 MySQL 系**。網址:<https://docs.percona.com/percona-toolkit/pt-query-digest.html>
- 給 AI 讀的話,一律用 `--anonymize` 與 `json-anon`。

#### I.13 .NET 端

**(a) dotnet-counters**(需要先裝 `dotnet-counters`)

- 定位:"`dotnet-counters` is a performance monitoring tool for ad-hoc health monitoring and first-level performance investigation."
- 取數:`dotnet-counters collect --format json --counters System.Runtime,Microsoft.AspNetCore.Hosting -- dotnet mvc.dll`;`--format <csv|json>`("The format to be exported. Currently available: csv, json.")、`-o`、`--refresh-interval`;`monitor` 是即時看畫面。
- 輸出:CSV 或 JSON 檔(JSON 的欄位結構本次沒查到規格〔沒查到〕)。
- 認證:無權杖;"it needs to be run as the same user as the user running target process or as root."
- 適不適合:只看**一個本機程序、當下**的數字,適合本機實驗,不是歷史流量來源。

**(b) dotnet-trace**(需要先裝)

- "Enables the collection of .NET traces of a running process without a native profiler.";`collect --providers … --format Chromium|NetTrace|Speedscope -o …`,預設檔名 `<appname>_<yyyyMMdd>_<HHmmss>.nettrace`;`report`:"Creates a report into stdout from a previously generated trace."
- 回答的是「CPU 花在哪」,**不是請求數或查詢數的來源**。事件內容可能含 SQL 文字與參數(文件沒有個資警告〔沒查到〕)。

**(c) dotnet-monitor**(需要先裝)

- HTTP API 路由:`/processes`、`/dump`、`/gcdump`、`/trace`、`/metrics`("Captures metrics of a process in the Prometheus exposition format.")、`/livemetrics`、`/logs`、`/info`、`/operations`、`/collectionrules`。
- `/metrics`:"Gets a snapshot of metrics in the Prometheus exposition format of a single process.",`text/plain`;**不驗證**:"Authentication is not performed on requests to the metrics endpoint (by default, http://localhost:52325)."。其他路由要 API 金鑰:`curl -H "Authorization: Bearer <API Key from GenerateKey command>" https://localhost:52323/processes`。官方警告 `--no-auth`:"Disabling authentication could enable lower privileged processes to exfiltrate sensitive information."
- 收集規則:"to automatically collect diagnostic artifacts based on conditions within the discovered processes.";觸發有 `AspNetRequestCount`、`AspNetRequestDuration`、`AspNetResponseStatus`、`EventCounter`、`EventMeter`;動作有 `CollectDump`、`CollectTrace`、`CollectLogs`、`CollectLiveMetrics`。
- 給 AI 的話**只開 `/metrics`**;`/dump`、`/logs` 會吐出記憶體與 log 全文,不該給。

**(d) ASP.NET Core 內建指標**

- 計量器 `Microsoft.AspNetCore.Hosting` 吐 `http.server.request.duration`(其他還有 `Microsoft.AspNetCore.Routing`、`RateLimiting`、`HeaderParsing`、`Server.Kestrel`、`Http.Connections`、`Diagnostics`)。官方:".NET 11 起" 這些計量器 "emit data compliant with the required parts of the OpenTelemetry HTTP server semantic conventions",`OpenTelemetry.Instrumentation.AspNetCore` 套件變成選用。
- 屬性表本次沒讀到 ASP.NET 那一頁的細節〔沒查到;以 I.14 的 OTel 慣例為準〕;內建指標從 .NET 8 開始有〔未查證,憑印象〕。**這個專案用的是 .NET 9**,官方那句「符合慣例必要部分」只講到 .NET 11 起,9 版是否有差異要用本機實驗確認。
- 網址:<https://learn.microsoft.com/en-us/aspnet/core/log-mon/metrics/built-in>

**(e) 資料庫用戶端的 OpenTelemetry 儀器**

| 套件 | 穩定度 | 吐什麼 | SQL 文字與參數 |
|---|---|---|---|
| `OpenTelemetry.Instrumentation.EntityFrameworkCore` | Beta | **只有 trace**("collects traces about outgoing requests");只支援關聯式資料庫 | 參數預設不收:`OTEL_DOTNET_EXPERIMENTAL_EFCORE_ENABLE_TRACE_DB_QUERY_PARAMETERS` 預設 false;官方警告 "Query parameters may contain sensitive data"。README 沒寫 SQL 文字的預設行為〔沒查到〕 |
| `OpenTelemetry.Instrumentation.SqlClient` | Stable | trace+指標 `db.client.operation.duration`(Histogram,秒) | 列有 `db.query.text`、`db.query.summary` 屬性;文字有沒有遮罩、預設開不開,README 沒寫〔沒查到〕。參數同樣由環境變數控制、預設 false |
| Npgsql(`Npgsql.OpenTelemetry` + 內建計量器) | 文件自稱實驗性 | trace(`.AddNpgsql()`)+指標 `db.client.operation.duration (s)`、`db.client.operation.npgsql.executing`、`…bytes_read`、`…bytes_written`、`…prepared_ratio`、`db.client.connection.count`、`db.client.connection.max` | 可用 `ConfigureTracing` 設過濾與 span 名稱;文字與參數預設行為頁面沒寫〔沒查到〕。"Npgsql 10.0 changed the metrics names to align with the OpenTelemetry standard."——**升版會改指標名** |

- 重點:**EF Core 儀器沒有指標**,要「每道查詢次數」得靠底層驅動(SqlClient 或 Npgsql)的指標,或靠 trace 數 span。三者同時開會重複計數(EF Core span 與驅動 span 各一)〔推論,未查證〕。
- 網址:<https://github.com/open-telemetry/opentelemetry-dotnet-contrib/tree/main/src/OpenTelemetry.Instrumentation.EntityFrameworkCore>、<https://github.com/open-telemetry/opentelemetry-dotnet-contrib/tree/main/src/OpenTelemetry.Instrumentation.SqlClient>、<https://www.npgsql.org/doc/diagnostics/tracing.html>、<https://www.npgsql.org/doc/diagnostics/metrics.html>、<https://learn.microsoft.com/en-us/dotnet/core/diagnostics/dotnet-counters>、<https://learn.microsoft.com/en-us/dotnet/core/diagnostics/dotnet-trace>、<https://github.com/dotnet/dotnet-monitor/tree/main/documentation>

---

#### I.14 跟廠商無關的介面欄位

目的:把「流量與查詢統計從哪來」寫成一個介面,日後換監控廠商只換接頭。結論先講:**欄位名照 OpenTelemetry 語意慣例取,傳輸與查詢層不要綁任何一家的查詢語言**;介面只規定「回傳哪些欄位、單位是什麼、哪些可以是空的」。

##### (1) OpenTelemetry 語意慣例(逐字)

**HTTP 伺服器指標**

| 指標 | 型別 | 單位 | 穩定度 |
|---|---|---|---|
| `http.server.request.duration` | Histogram | `s` | Stable;說明 "Duration of HTTP server requests." |
| `http.server.active_requests` | UpDownCounter | — | Development |
| `http.server.request.body.size` | Histogram | — | Development |

`http.server.request.duration` 建議桶界:"[ 0.005, 0.01, 0.025, 0.05, 0.075, 0.1, 0.25, 0.5, 0.75, 1, 2.5, 5, 7.5, 10 ]"。屬性:`http.request.method`(Required,Stable)、`url.scheme`(Required)、`error.type`(有錯才有)、`http.response.status_code`(有才有)、**`http.route`(Conditionally Required,"if and only if it's available")**、`network.protocol.version`(Recommended)、`server.address`/`server.port`(Opt-In)。

`http.route` 低基數原句:"MUST NOT be populated when this is not supported by the HTTP server framework as the route attribute should have low-cardinality and the URI path can NOT substitute it."

**資料庫用戶端指標與 span**

| 名稱 | 型別 | 單位 | 穩定度 |
|---|---|---|---|
| `db.client.operation.duration` | Histogram | `s` | Stable;"Duration of database client operations." 桶界 `[ 0.001, 0.005, 0.01, 0.05, 0.1, 0.5, 1, 5, 10 ]` |
| `db.client.response.returned_rows` | Histogram | `{row}` | Development |
| `db.client.connection.count` 等連線池指標 | UpDownCounter 等 | `{connection}` | Development |

屬性(指標上):`db.system.name`(Required)、`db.collection.name`、`db.namespace`、`db.operation.name`、`db.response.status_code`、`error.type`、`server.address`(Recommended)、`db.query.summary`(Recommended)、`db.stored_procedure.name`、**`db.query.text`(Opt-In)**。皆 Stable。

span 屬性定義:`db.query.text`:"The database query being executed.";`db.query.summary`:"Low cardinality summary of a database query."、"It SHOULD have low-cardinality and SHOULD NOT contain any dynamic or sensitive data.";`db.query.parameter.<key>`(Development,Opt-In):"Instrumentations SHOULD NOT capture `db.query.parameter.<key>` by default"。

遮罩原句:
- "The `db.query.text` SHOULD be collected by default only if there is sanitization that excludes sensitive information."
- "Sanitization SHOULD replace all literals with a placeholder value."
- "The placeholder value SHOULD be `?`, unless it already has a defined meaning in the given database system,"
- "Parameterized query text SHOULD NOT be sanitized."

批次規則:"Batch operations SHOULD be recorded as a single operation."(**一個批次算一次**,跟資料庫端逐句計數會對不上)。

網址:<https://opentelemetry.io/docs/specs/semconv/http/http-metrics/>、<https://opentelemetry.io/docs/specs/semconv/db/database-metrics/>、<https://opentelemetry.io/docs/specs/semconv/db/database-spans/>

##### (2) 「統一查詢層」能不能當介面

| 候選 | 能不能當介面 | 依據 |
|---|---|---|
| Prometheus 文字格式 / OpenMetrics | **能當「傳輸格式」**,不能當查詢介面 | "Prometheus' text-based format is line oriented.";直方圖用 `x_bucket`、`x_sum`,"A histogram _must_ have a bucket with `{le="+Inf"}`.";OpenMetrics "is an effort to standardize metric wire formatting built off of Prometheus text format.",現有 1.0 與 "2.0 (draft)"。dotnet-monitor、各 exporter 都吐這個格式 |
| Prometheus HTTP API(`/api/v1/query`) | **能**,事實標準 | "The current stable HTTP API is reachable under /api/v1";Grafana 雲端、Mimir、Thanos 等都相容〔相容性未逐家查證〕 |
| Prometheus remote read | 不建議 | "This is not currently considered part of the stable API";回的是原始樣本("a list of raw samples matching the requested query"),且要 snappy+protobuf |
| Grafana `/api/ds/query` | **能當入口**,但查詢內容仍是各來源自己的語言 | "Queries a data source having a backend implementation.";統一的是認證與路由,不是語意 |
| postgres_exporter | 能把 pg_stat_statements 變成指標 | `--collector.stat_statements`:"Enable the `stat_statements` collector (default: disabled).";帶查詢文字要另開 `collector.stat_statements.include_query`("default: disabled"),長度上限 120;建議授 `pg_monitor`。自訂查詢功能已標棄用,官方改推 sql_exporter |
| mysqld_exporter | 能把 digest 表變成指標 | `collect.perf_schema.eventsstatements`:"Collect metrics from performance_schema.events_statements_summary_by_digest.";只取前 250 筆("default: 250")、文字截 120;授權範例 `GRANT PROCESS, REPLICATION CLIENT, SELECT ON *.*` |
| sql_exporter | 通用解 | "a flexible database-agnostic exporter that exposes metrics gathered from databases in Prometheus format.";README 沒列支援的資料庫、也沒有 Query Store 範例〔沒查到〕 |
| Query Store 專用 exporter | **沒查到官方的**〔沒查到〕 | 要自己用 sql_exporter 寫查詢 |
| Steampipe | 可當「用 SQL 查各家 API」的層,但偏雲端資源盤點 | "Steampipe provides zero-ETL tools for fetching data directly from APIs and services.";有沒有 Prometheus、Datadog、CloudWatch 外掛,文件首頁沒寫〔沒查到〕 |

建議:介面分兩層。**下層接頭**每家一支(Prometheus API、KQL、NRQL、資料庫檢視……),**上層只回下面 (4) 的兩張表**。不要讓呼叫端寫 PromQL 或 KQL。

##### (3) 各家對應時常見的落差

| 落差 | 說明 | 官方原句 |
|---|---|---|
| 路由樣板對原始網址 | 沒有路由樣板時不准拿網址路徑頂替;有些代理層或 log 只有原始網址,會高基數且無法跨日彙總 | "the route attribute should have low-cardinality and the URI path can NOT substitute it."(OTel) |
| 分位數是預先算好還是從桶估 | summary 的分位數不能跨實例合併;直方圖可合併但誤差看桶寬 | "summaries calculate streaming φ-quantiles within the instrumented program and expose them directly."、"you cannot aggregate quantiles"、"Error is limited by the width of the bucket the quantile is located in."(Prometheus)。MySQL 的 `QUANTILE_95` 是 "a high estimate"。Query Store 與 pg_stat_statements 根本沒有分位數 |
| 原生直方圖 | 新格式誤差較小,但不是每家後端都收 | Prometheus 建議 "use native histograms and prefer them over both classic histograms and summaries."〔各家支援度未查〕 |
| 取樣造成次數低估 | 從 trace 數次數要乘回倒數;非機率取樣就還原不了 | 調整後次數定義:"the mathematical inverse (reciprocal) of the sampling probability, the expected number of times an item should be counted, for it to be representative of the population.";"Adjusted count is not defined for spans that were obtained via non-probabilistic sampling."。該規格狀態是 "**Status**: Development"——**還不穩定,尾端取樣多半拿不到可靠的還原係數** |
| 保留期與降取樣 | 超過保留期看不到尖峰,或粒度變粗 | Prometheus "defaults to `15d`";CloudWatch "Data points with a period of 60 seconds (1-minute) are available for 15 days."、之後變 5 分鐘、1 小時 |
| 查詢文字正規化各家不同 | 三家的查詢識別碼**彼此不相容,也不保證跨版本穩定** | PostgreSQL:"it is not safe to assume that `queryid` will be stable across major versions of PostgreSQL.";MySQL:"computes a SHA-256 hash value (the digest hash value) from the normalized result.";Query Store 的 `query_hash` 定義這次沒查到〔沒查到〕;pt-query-digest 另有自己的指紋。OTel 的佔位符是 `?`,PostgreSQL 是 `$1` |
| 計數口徑 | 用戶端把批次算一次;資料庫端逐句算;pg_stat_statements 是累計值、Query Store 是分時段、performance_schema 是開機以來 | "Batch operations SHOULD be recorded as a single operation."(OTel) |
| 統計表會滿 | 低頻查詢被淘汰或併入雜項列 | pg_stat_statements "The default value is 5000.";MySQL 併入 "`DIGEST` = `NULL`" 那列;mysqld_exporter 只取前 250 |
| 時間窗與時區 | 「每日」以哪個時區切、視窗對不對齊,各家不同 | CloudWatch:查詢起點會被捨入到整分、5 分、1 小時("Round down to the nearest whole minute");Elastic:"The `@timestamp` field of these documents holds the start of the aggregation interval."。其餘各家的時區預設沒查到〔沒查到〕——**介面一律用 UTC 的起訖時間戳,不收「今天」這種字** |
| 單位 | OTel 用秒;Query Store 微秒;pg_stat_statements 毫秒;MySQL 皮秒 | 見各節引句 |

##### (4) 建議的最小欄位清單

**表一:端點流量輪廓**(一列=一個端點在一個時間窗)

| 欄位 | 型別 | 單位 | 對應 OTel | 來源 | 各家拿得到嗎 |
|---|---|---|---|---|---|
| `window_start` / `window_end` | 時間戳(UTC) | — | — | 查詢參數 | 都有 |
| `http_route` | 字串 | — | `http.route` | 指標標籤、APM 交易名 | 多數有;**只有原始網址的來源標「可能缺」** |
| `http_method` | 字串 | — | `http.request.method` | 同上 | 都有 |
| `request_count` | 整數 | 次 | `http.server.request.duration` 的 count | 指標、log 計數、trace 計數 | 都有;trace 來源要附 `sampling_adjusted` |
| `peak_rps` | 浮點 | 次/秒 | 由上者導出 | 指標 | **可能缺**:受保留期與粒度限制 |
| `peak_granularity_s` | 整數 | 秒 | — | 接頭填 | 必填,說明尖峰是用多細的粒度量的 |
| `error_count` | 整數 | 次 | `http.response.status_code` ≥ 500 或 `error.type` | 指標 | 都有 |
| `latency_p50_s` / `p95` / `p99` | 浮點 | 秒 | `http.server.request.duration` | 直方圖、APM | 多數有;**可能缺或為估計值** |
| `quantile_method` | 列舉 | — | — | 接頭填 | 必填:`histogram_bucket` / `native_histogram` / `precomputed` / `exact_from_events` |
| `sampling_adjusted` | 列舉 | — | — | 接頭填 | 必填:`not_sampled` / `adjusted` / `sampled_unadjusted` |
| `source` | 字串 | — | — | 接頭填 | 必填 |

**表二:查詢統計輪廓**(一列=一道正規化查詢在一個時間窗)

| 欄位 | 型別 | 單位 | 對應 OTel | 來源 | 各家拿得到嗎 |
|---|---|---|---|---|---|
| `window_start` / `window_end` | 時間戳(UTC) | — | — | 查詢參數 | 都有;累計型來源要兩次快照相減 |
| `db_system` | 字串 | — | `db.system.name` | 接頭填 | 都有 |
| `db_namespace` | 字串 | — | `db.namespace` | 資料庫檢視、span | 多數有 |
| `query_id` | 字串 | — | 無對應 | `queryid` / `query_id`+`query_hash` / `DIGEST` | 都有,但**不可跨資料庫、不可跨大版本比對** |
| `query_id_kind` | 列舉 | — | — | 接頭填 | 必填:`pg_queryid` / `mssql_query_hash` / `mysql_digest` / `otel_summary` / `tool_fingerprint` |
| `query_text_normalized` | 字串 | — | `db.query.text`(已遮罩) | 檢視、span | **可能缺**:預設可不提供;提供時必須是不含字面值的版本 |
| `query_summary` | 字串 | — | `db.query.summary` | span、指標 | **可能缺**:資料庫端沒有 |
| `exec_count` | 整數 | 次 | `db.client.operation.duration` 的 count | 資料庫檢視最準 | 都有;用戶端來源把批次算一次 |
| `total_time_s` / `mean_time_s` | 浮點 | 秒 | `db.client.operation.duration` 的 sum | 檢視、指標 | 都有(接頭負責換算單位) |
| `max_time_s` | 浮點 | 秒 | — | 檢視 | 資料庫端都有;指標來源**可能缺** |
| `latency_p95_s` / `p99_s` | 浮點 | 秒 | `db.client.operation.duration` | MySQL、用戶端直方圖、APM | **可能缺**:Query Store 與 pg_stat_statements 沒有 |
| `rows_total` | 整數 | 列 | `db.client.response.returned_rows`(Development) | 檢視 | 資料庫端有;用戶端**可能缺** |
| `calling_route` | 字串 | — | 由 trace 把 `http.route` 與 DB span 關聯 | 只有 trace 來源 | **多半缺**:這是「每請求查詢數」的關鍵,資料庫端永遠給不了 |
| `truncated` | 布林 | — | — | 接頭填 | 必填:統計表滿了或只取前 N 筆時為真 |
| `source` | 字串 | — | — | 接頭填 | 必填 |

各家都拿得到的:次數、平均與總耗時、方法、時間窗。要標「可能缺」的:路由樣板、尖峰(受粒度與保留期限制)、分位數(方法各異)、查詢文字、**查詢對端點的歸屬**(只有 trace 有,而且受取樣影響)。接頭必須誠實填 `quantile_method`、`sampling_adjusted`、`truncated` 三欄,這三欄決定數字能不能拿來做決定。

---

#### I.15 最小可行組合

**自架開源組合**

- **組成**:應用程式用 OpenTelemetry SDK(內建 `Microsoft.AspNetCore.Hosting` 計量器 + SqlClient 或 Npgsql 的指標)→ Prometheus 存指標;資料庫端開 Query Store 或 pg_stat_statements 直接查;Grafana 當唯一入口。trace(Tempo)先不上,等要追「哪個端點發了哪幾道查詢」再加。
- **為什麼**:要回答的四個數字裡,三個(每端點次數、尖峰、分位數)指標就夠,第四個(每道 SQL)資料庫自己最準。Prometheus API 是穩定的("stable HTTP API"),不取樣所以次數不會低估;log 與 trace 帶個資的風險最高,能晚上就晚上。
- **AI 唯讀要哪些權杖**:
  1. 一把 **Grafana 服務帳號權杖,角色 Viewer**,設到期日(查指標走 `gcx metrics query` 或 `/api/ds/query`)。不要讓 AI 直連 Prometheus,因為它沒有權限分層。
  2. 一個**資料庫監看帳號**:PostgreSQL 授 `pg_read_all_stats`;SQL Server 授 `VIEW DATABASE PERFORMANCE STATE`(2019 以前 `VIEW DATABASE STATE`);MySQL 授 `performance_schema` 的 `SELECT`。**不授任何業務資料表的讀取權**。
- **要先確認的**:Prometheus 預設只留 15 天,要評估月度流量得調 `--storage.tsdb.retention.time`;Grafana 是 AGPLv3(只當內部工具使用、不改碼再散佈的話通常無礙,但要法務點頭)。

**雲端託管組合**

- **若已在 Azure**:Application Insights(用 OpenTelemetry 發行版送資料)+ Azure SQL 內建 Query Store。AI 用一個服務主體,授 **Log Analytics Reader**(最好縮到資料表層級只給 `AppRequests`/`AppDependencies` 類的表),再加資料庫的 `VIEW DATABASE PERFORMANCE STATE`。取數全走 `az monitor app-insights query` 與 `sqlcmd -G`。限流 200 次/30 秒,夠用。
- **若沒有既定雲**:**Grafana Cloud**(同一套 Prometheus 相容 API 與 gcx,日後要搬回自架不用改介面)比 Datadog/New Relic 更貼近「可換廠商」的目標。Datadog 的優勢是 pup 與「金鑰可限到只有 `timeseries_query`」;New Relic 的弱點是文件上沒有唯讀金鑰。
- **為什麼**:託管省掉保留期與高可用的維運;選型標準是「唯讀權杖能縮多小」與「查詢要不要按次計費」——CloudWatch 的 GetMetricData 與 Logs Insights 都按量計費,讓 AI 自由查之前要設預算告警。

---

#### I.16 純本機可驗證的實驗(只寫步驟,沒有執行)

**要證明的事**:不靠任何雲端服務,能用命令列算出 (1) 每端點請求數、(2) 每請求平均查詢數,且數字跟已知的假流量對得上。

**本機現況**:有 dotnet SDK 9.0.117、docker(postgres:17)、k6、ab、jq、curl、python3.14。**沒有 dotnet-counters**。所以分兩條路,主路不需要裝任何全域工具:

**主路(不裝全域工具;只需 `dotnet restore` 抓 NuGet 套件)**

1. 起資料庫並開統計:`docker run -d --name perf-lab-pg -e POSTGRES_PASSWORD=lab -p 55432:5432 postgres:17 -c shared_preload_libraries=pg_stat_statements`,再 `docker exec perf-lab-pg psql -U postgres -c "CREATE EXTENSION pg_stat_statements"`(用容器內的 psql,主機不必裝)。
2. `dotnet new webapi` 建範例,放三個端點,查詢數是**設計好的已知值**:
   - `GET /orders/{id}`:1 道查詢
   - `GET /orders`:1 道查詢(一次撈 20 筆)
   - `GET /orders-nplus1`:1+20 道查詢(故意的 N+1)
3. 加套件 `OpenTelemetry.Extensions.Hosting`、`OpenTelemetry.Exporter.Prometheus.AspNetCore`(需確認目前是否仍為預覽版〔未查證〕)、`Npgsql.EntityFrameworkCore.PostgreSQL`;註冊 `AddMeter("Microsoft.AspNetCore.Hosting", "Npgsql")` 並開 `/metrics`。
   替代做法:改用 OTLP 匯出到檔——但那需要 Collector 的 file exporter,本機沒有 `otelcol`(**需要先裝 otelcol-contrib 或拉映像**),所以主路用 `/metrics` 文字格式。
4. 重設基準:`docker exec perf-lab-pg psql -U postgres -c "SELECT pg_stat_statements_reset()"`;`curl -s localhost:5000/metrics > before.prom`。
5. 用 k6 打**固定次數**(不是固定時間),例如三個端點各 300、200、100 次,`/orders/{id}` 用 50 個不同 id(用來驗路由樣板有沒有把 50 個 id 併成一條)。
6. 取數:
   - `curl -s localhost:5000/metrics > after.prom`,用 python 抓 `http_server_request_duration_seconds_count{…http_route="…"}` 兩次相減,得每端點請求數。
   - `docker exec perf-lab-pg psql -U postgres --csv -c "SELECT queryid, calls, mean_exec_time, query FROM pg_stat_statements ORDER BY calls DESC"` 得每道查詢次數。
   - 每請求查詢數 = 該端點期間的查詢總次數 ÷ 該端點請求數。為了能歸屬,**一次只打一個端點、每輪之間重設**(這正好示範「資料庫端沒有端點歸屬」這個落差)。
   - 交叉驗證:`/metrics` 裡 Npgsql 的 `db_client_operation_duration_seconds_count` 增量應等於 pg_stat_statements 的 `calls` 總和。

**副路(需要先裝 `dotnet-counters`:`dotnet tool install --global dotnet-counters`)**

- `dotnet-counters collect --format json --counters Microsoft.AspNetCore.Hosting,Npgsql -o counters.json -p <PID>`,打完流量後停止,用 jq 讀檔。用來確認「不改程式碼、只掛工具」拿不拿得到帶路由標籤的計數(dotnet-counters 的 JSON 會不會保留 `http.route` 標籤,文件沒寫〔沒查到〕,這正是要實驗的點)。

**要量什麼、怎樣算成功**

| 檢查 | 成功條件 |
|---|---|
| 每端點請求數 | 三個端點的增量**恰好等於** k6 送出的 300、200、100(k6 自己的摘要當基準) |
| 路由樣板 | `/orders/{id}` 只出現**一條**時間序列,不是 50 條 |
| 每請求查詢數 | 三個端點分別算出 1、1、21(容許 0 誤差;有偏差就要解釋,例如連線池的健康檢查查詢) |
| 兩個來源互相對得上 | 用戶端指標的查詢次數 = pg_stat_statements 的 `calls` 總和;對不上就記錄差在哪(批次、預備語句、EF Core 的額外查詢) |
| 查詢文字遮罩 | pg_stat_statements 的 `query` 欄只見 `$1`,看不到實際 id |
| 分位數可算 | 從 `_bucket` 用 python 算出 p95,並記錄它落在哪個桶(示範「誤差受桶寬限制」) |
| 介面可填 | 能把結果填進 I.14 (4) 的兩張表,`calling_route` 在資料庫來源為空、在分輪實驗中可由人工補上 |

**收尾**:`docker rm -f perf-lab-pg`;實驗目錄限定放在 `<已遮:本機暫存目錄>/section-I-tmp/` 底下,結束後用字面絕對路徑刪除。

**算失敗的情況**(也要記下來):.NET 9 的內建指標沒帶 `http.route`、Prometheus 匯出套件在 .NET 9 不相容、Npgsql 版本的指標名跟文件不同(文件說 10.0 改過名)。任何一項失敗都代表 I.14 的介面要把那一欄標成「可能缺」。

---

#### I.17 沒查到或拿不準的項目(彙整)

1. 開源授權未逐字查證:Prometheus、Jaeger、OpenTelemetry Collector(印象皆 Apache-2.0)、dotnet 診斷工具(印象 MIT)。
2. `promtool query --format` 的可用值(頁面只寫預設 `promql`)。
3. Grafana `/api/ds/query` 所需的確切權限;Tempo 與 Jaeger 的官方認證說明;tempo-cli 的輸出格式。
4. Loki 有沒有內建遮罩;各家「每日」的時區預設。
5. Azure:Application Insights 對 .NET 的 SQL 指令全文預設收不收;查詢的單價;取樣後用 `itemCount` 還原的官方原句。
6. AWS:Logs Insights 每 GB 掃描單價(頁面過長沒讀到那段);RDS Performance Insights 沒查。
7. Datadog:查詢類端點的具體限流數字;APM 與 Database Monitoring 能給的 SQL 統計細節;`dogshell`、`datadog-ci` 的現況(官方 CLI 頁只提 pup)。
8. New Relic:唯讀角色的做法;CLI 教學頁沒有 nrql 範例(範例取自 GitHub 上的指令文件)。
9. Sentry:舊版 `sentry-cli` 的能力清單原文(官方頁已轉址到新版 `sentry` CLI);API 限流與保留期;新版 CLI 的授權。
10. Elastic:從交易指標算吞吐與分位數的官方公式;免費層級範圍;`_search` 沒另查。
11. SQL Server:Query Store 有沒有官方匯出功能(沒查到,判斷是沒有);Query Store 會不會存參數值;`query_hash` 的定義;「預設開啟」的確切版本號。
12. MySQL:讀 `performance_schema` 的最小權限原句;`x$` 檢視與一般檢視的差別;計時欄位的單位(只有分位數欄明寫皮秒)。
13. .NET:ASP.NET Core HTTP 指標頁的屬性表(`learn.microsoft.com/en-us/aspnet/core/metrics/http` 沒讀);內建指標起始版本(印象 .NET 8);.NET 9 與官方「.NET 11 起符合慣例」之間的差異;dotnet-counters JSON 的欄位結構;EF Core 與 SqlClient 儀器對 SQL 文字的預設遮罩行為(README 沒寫)。
14. sql_exporter 支援的資料庫清單與授權;Steampipe 有沒有觀測類外掛;Query Store 的專用 exporter。
15. 所有引句都經過讀取工具的小模型摘錄,**不是我親眼逐字比對的原始 HTML**;要寫進正式文件前請抽查。


---

## 3. 總表

| 機制 | 先例(誰在做) | 理論依據 | 已知失準 | 成熟度 | 自己做的難度 |
|---|---|---|---|---|---|
| 量級/流量寫成宣告檔,帶上下界 | SPE(Smith、Williams);SRE 意圖式容量規劃;k6 門檻檔 | SPE §3.3 上下界策略 | 資料會過期(SRE);「機器可讀假設檔驅動計畫檢查」這個組合沒找到先例 | 方法論成熟、工具化沒有 | 低(一支 JSON/YAML+檢核) |
| 合成資料(依宣告產生) | Bogus、Snaplet Seed;學術 QAGen、Hydra、UpSizeR | 基數約束求解(Hydra 的 LP) | 均勻獨立的假資料讓估計假性準確(Leis §2.1);學術工具都要正式環境的計畫當輸入 | 假資料庫成熟;依統計產生是學術原型 | 中(要能宣告偏斜與相關) |
| 等比例縮小資料 | 廠商文件都說「要驗」;UpSizeR | 無保真定理 | IBM:「can make different choices in a small database」;小表本來就選掃描 | 無定量實證 | 低(做實驗即可) |
| 匯入真統計到空庫 | SQL Server CLONEDATABASE;PG18 `pg_dump --statistics-only`;RegreSQL | 最佳化器只看統計不看資料 | PG 會依實際頁數縮放 reltuples;延伸統計不搬;硬體與 session 設定也影響計畫;統計含個資 | 大廠在用(微軟支援流程);PG 為 2025 新功能 | 低–中 |
| 手動偽造統計(沒有來源庫) | MySQL 官方明寫可;Oracle DBMS_STATS;AutoAdmin scaling value | 同上 | SQL Server 的 ROWCOUNT/PAGECOUNT「Not supported」;PG 空表被縮放;MySQL 有索引欄位走 index dive 不看直方圖 | 有官方介面但非主流用法 | 中(三家三種寫法、各有坑) |
| 假設性索引 | HypoPG;SQL Server DTA(未公開語法);MySQL 無(VIDEX 補) | AutoAdmin what-if(SIGMOD 1998) | what-if 成本會誤導(Wang 等 2026);只支援 EXPLAIN 不能實跑 | PG 開源成熟;SQL Server 內部用;MySQL 學術新作 | 低(PG)/高(另兩家) |
| 執行計畫/buffers 當測試斷言 | RegreSQL;PostgreSQL 自家回歸測試;Kestra 藍圖 | — | 計畫隨設定、版本、統計變(PG 文件承認);作者自己改比 buffers 不比成本與時間 | 有開源工具(僅 PG、僅 .sql 檔) | 中(跨三家要各寫解析) |
| 查詢次數預算 | Django、Prosopite、GitLab(每請求 100 道)、QuickPerf | — | 只抓次數,抓不到「一道很慢的查詢」 | 大廠在用 | 已有;擴成上限型很低 |
| 線上計畫回歸偵測 | SQL Server 自動計畫修正;Azure 自動索引 | 次數×每次差額 | 要正式流量;門檻(CPU 增益 >10 秒)是廠商定的 | 大廠在用 | 不必自己做 |
| 流量輪廓回饋開發期 | GitLab+DBLab;qshape;WorkloadTools | Gregg 工作負載特徵化;AutoAdmin 以工作負載為輸入 | 資料庫端統計不知道端點;複本是樂觀情境;微軟兩個重播工具已退場 | 大廠在用,但都要先有正式環境 | 中(介面先行,見 I) |
| SQL 變異測試(需求面) | SQLMutation、TdRules、QACover(.NET);Stryker.NET 的 LINQ 變異 | Tuya 2007 四類運算子;SQLFpc(MCDC) | 真實套件上部分運算子偵測分數偏低(VT 碩論);等價變異體;Stryker 不解析 SQL 字串 | 學術原型但可用 | 中(Dapper 的 SQL 字串要自己解析) |
| SQL 變異測試(效能面) | **沒找到** | 無 | — | 自己發明 | 中–高 |
| LLM 改寫/索引建議+驗證 | 微軟研究院(QO-Verify)、GenRewrite、λ-Tune | — | 等價無保證;品質變異大;公開基準可能在訓練資料裡 | 學術原型/大廠內部評估 | 不建議自己做改寫;只做「餵脈絡」 |
| 假設→實測校正 | SPE §3.5;資料庫內建的估計回饋 | 敏感度分析、q-error | 模型與量測的整合長期沒做好(Woodside);重看門檻文獻沒給數字 | 方法論成熟、自動化沒有 | 中 |
| 命令列/API 取流量與查詢統計,做成跟廠商無關的介面 | Prometheus HTTP API、Grafana `/api/ds/query` 與 gcx、Azure/AWS/Datadog/New Relic 各自的 CLI;資料庫統計檢視(Query Store、pg_stat_statements、performance_schema) | OpenTelemetry 語意慣例(`http.server.request.duration`、`db.client.operation.duration` 為 Stable) | 分位數算法各家不同且資料庫統計多半沒有分位數;trace 次數被取樣低估;三家的查詢識別碼互不相容;SQL 原文可能帶個資 | 大廠在用 | 低–中(介面兩張表+每家一個接頭) |

---

## 4. 可自己實作驗證的實驗清單

**本機現況(只看不裝)**:docker 有 `postgres:latest`(18.6)、`postgres:17`(17.11)、`mcr.microsoft.com/mssql/server:2022-latest`、grafana;主機有 `sqlcmd`、`sqlite3` 3.50.6、`dotnet` SDK 9.0.117、`python3.14`、`pdftotext`。**沒有**:主機的 `psql`(用 `docker exec <容器> psql` 代替)、任何 MySQL 映像(需要先拉 `mysql:8.4`)、HypoPG 與 pg_regresql(需要先裝進映像)、dotnet-stryker(需要先裝)、全域 dotnet 工具(`dotnet tool list -g` 為空)。

每個實驗的共同做法:固定一組 10–15 道查詢(單表等值、單表範圍、排序分頁、兩表連接、三表連接、聚合、`IN` 清單、`LIKE` 前綴與前置萬用、`EXISTS`、N+1 形狀),計畫一律用 `EXPLAIN (FORMAT JSON)`(PG)或 `SET SHOWPLAN_XML ON`(SQL Server)取,**比對「每張表的存取方式+連接演算法+連接順序」三元組**,不比成本數字。

### 實驗 1:真灌、等比例縮小、空表加偽造統計,計畫一不一樣
- **假設**:單表查詢三種環境計畫相同;多表連接在「縮小」環境會開始不同;「空表+偽造統計」在 PostgreSQL 會因頁數縮放而失效(B-2)。
- **做法**:PG18 容器建四個庫——(a) 真灌 1,000 萬列訂單+100 萬列使用者;(b) 縮 100 倍;(c) 縮 10,000 倍;(d) 空表,把 (a) 的統計用 `pg_dump --statistics-only` 匯出後還原。SQL Server 2022 容器同樣四個庫,(d) 用 `DBCC CLONEDATABASE`,另加 (e) 空表+`UPDATE STATISTICS … WITH ROWCOUNT, PAGECOUNT`。
- **量**:每道查詢在各環境的計畫三元組與 (a) 是否一致;PG 另記 `EXPLAIN` 的估計列數。
- **支持/推翻**:(d) 與 (a) 一致率 ≥ 90% → 「只搬統計」可用;PG 的 (d) 估計列數被縮成個位數 → 證實需要 hook 或墊檔;(b)(c) 的一致率就是「縮小還準不準」的第一份自家數字。

### 實驗 2:PostgreSQL 空表偽造 reltuples 的縮放有多嚴重、墊檔能不能繞
- **假設**:空表上 `pg_restore_relation_stats(reltuples=1e7, relpages=1e5)` 後估計仍接近 0;若把表灌到跟宣告的 relpages 相同頁數(內容可為填充列)就會被信任。
- **做法**:PG18 容器,三組:空表、灌 1% 頁數、灌 100% 頁數(用寬填充欄位快速撐頁)。各自注入同一份統計,跑同一組查詢。要先 `ALTER TABLE … SET (autovacuum_enabled = false)`。
- **量**:估計列數/宣告列數的比值;計畫三元組。
- **支持/推翻**:比值 ≈ 實際頁數/宣告頁數 → 官方文件的縮放公式得證,且給出「最少要墊多少」的曲線;若空表也被信任則推翻(代表 18.x 行為已改)。
- **延伸**(需要先裝 pg_regresql):裝上後重跑空表組。

### 實驗 3:資料偏斜時,偽造的「均勻」統計會選錯多少
- **假設**:真資料為 Zipf 偏斜(1% 的客戶占 50% 訂單)時,用均勻統計問出來的計畫,對「熱門值」參數會選錯(該掃描卻走索引,或反之)。
- **做法**:PG18 與 SQL Server 2022 各建真偏斜資料庫(基準真相)與空庫兩份:一份注入真統計(含 most_common_vals/直方圖)、一份注入只有列數與 n_distinct 的均勻統計。參數取熱門值、中間值、冷門值各一。
- **量**:三種參數下,均勻統計的計畫與真相不同的比例;真相環境實跑兩種計畫的 buffers 差倍數(選錯的代價)。
- **支持/推翻**:冷門值一致、熱門值不一致 → 假設檔必須有「偏斜」欄位才有意義;全部一致 → 偏斜欄位可以先不做。
- **附帶**:SQL Server 用同一道參數化查詢先熱門後冷門執行,重現參數嗅探,記錄 Query Store 是否出現兩個計畫。

### 實驗 4:相關欄位(獨立假設)造成的低估
- **假設**:`WHERE city = ? AND zip = ?` 這類相關條件,在沒有延伸統計時估計列數會低估一到兩個數量級(Leis §3.2、PG 文件),連帶把連接選成巢狀迴圈。
- **做法**:PG18 真灌 100 萬列、city 與 zip 函數相依;比較有無 `CREATE STATISTICS (dependencies)` 的估計與 `EXPLAIN ANALYZE` 實際列數;再接一個連接看計畫有沒有變。
- **量**:q-error(估計對實際的倍數);連接演算法有沒有變。
- **支持/推翻**:q-error ≥ 10 且計畫改變 → 假設檔要能宣告「這兩欄相關」,且 `pg_dump --statistics-only` 不搬延伸統計是實質缺口;q-error 小 → 可忽略。

### 實驗 5:計畫斷言在無害改動下多常誤紅
- **假設**:比完整計畫形狀的斷言,對無害改動(加一個不相關索引、`work_mem` 改值、PG17→18、重跑 ANALYZE、連接順序等價改寫)誤紅率高;「存取路徑不得為全表掃描(限宣告為大表者)」與「buffers 不超過基線 N%」誤紅率低。
- **做法**:PG17 與 PG18 兩個容器,同一份 10 萬列資料;對 15 道查詢記錄基線,依序套用 8 種無害改動,每次重取計畫。三種斷言各算一次:完整形狀相等、只看大表有無 Seq Scan、buffers ≤ 基線×1.1(`EXPLAIN (ANALYZE, BUFFERS)`)。
- **量**:每種斷言的誤紅次數/(查詢數×改動數)。
- **支持/推翻**:完整形狀誤紅 > 10% 而另兩種 < 2% → 設計上只採後兩種;若三者都低 → 可以放心用形狀斷言。

### 實驗 6:假設敏感度——把列數設成下界與上界,哪些查詢的計畫會翻
- **假設**:多數查詢在宣告範圍內(例如 10 萬–1,000 萬)計畫不變;少數會翻,這些才需要人看、才需要追實測。
- **做法**:用實驗 1/2 驗過可行的偽造法(MySQL 手改 `n_rows`——需要先拉 mysql:8.4;SQL Server `ROWCOUNT`;PG 墊檔法),同一道查詢在下界、中點、上界各問一次。
- **量**:計畫翻轉的查詢比例;翻轉發生在哪個量級之間。
- **支持/推翻**:翻轉比例 < 30% → 「只對敏感查詢要求校正」能大幅省工,SPE 的敏感度策略可機器化;若多數都翻 → 假設檔的區間要求必須更窄,或這條路太吵。

### 實驗 7:校正門檻——假設偏幾倍,決策才會錯
- **假設**:列數假設偏 2–3 倍通常不改變計畫;偏 10 倍以上才會。
- **做法**:在實驗 1 的真資料庫 (a) 上,把注入統計的列數依序乘 0.1、0.3、0.5、2、3、10,看每道查詢的計畫從哪一格開始與真相不同;選錯的計畫在真資料上實跑,記 buffers 倍數。
- **量**:每道查詢的「翻轉倍率」分佈;選錯的代價分佈。
- **支持/推翻**:得到自家的「q-error 多少要重看」門檻,取代我在 H 節建議的起點值 10;若翻轉倍率很分散 → 只能用「每道查詢自己的敏感區間」(實驗 6 的產物),不能用全域門檻。

### 實驗 8:把查詢「改慢但結果不變」,數次數與計畫斷言各抓到幾種
- **假設**:次數預算只抓得到 N+1 類;計畫/buffers 斷言抓得到索引失效類;兩者都抓不到的類別存在(例如多撈欄位)。
- **做法**:dotnet 9 小專案(EF Core+Dapper,對 PG18 或 SQL Server 容器),對 10 個資料存取方法手工套「效能變異」:①`Include` 拿掉改成迴圈內查(N+1);②拿掉 `Take`/分頁;③條件包函式(`LOWER(col) = …`、日期轉型);④`LIKE 'x%'` 改 `'%x%'`;⑤投影拿掉改整列;⑥批次 `IN` 改逐筆;⑦`AsSplitQuery` 加/減;⑧`OFFSET` 深分頁;⑨隱式型別轉換(參數型別不符);⑩拿掉 `AsNoTracking`。每個變異確認功能測試仍綠。再各跑三種檢查:現有的次數不隨資料量增加、次數上限、計畫/buffers 斷言(用實驗 5 勝出的那種)。
- **量**:10 種變異×3 種檢查的偵測矩陣;等價變異(真的沒差)有幾個。
- **支持/推翻**:三種檢查合計抓到 ≥ 7 種 → 效能面的選擇點可行,矩陣直接成為運算子表;若計畫斷言在小資料上幾乎都沒紅 → 證實必須搭配偽造統計或墊檔(接實驗 1、2)。
- **對照**:同一批方法套 Tuya 的需求面變異(ROR、LCR、JOI、NLI 各取幾個)與 Stryker 的 LINQ 變異(需要先裝 dotnet-stryker;或手工改),記錄功能測試殺掉幾個——得到需求面與效能面兩張分數。

### 實驗 9:只看 SQL 文字,AI 會不會判錯
- **假設**:只給 SQL 文字時,模型對「會不會全表掃描/哪道較慢」的判斷正確率明顯低於加給列數、索引清單、EXPLAIN 的版本。
- **做法**:取實驗 1 的查詢與真相計畫,加上實驗 8 的變異前後成對查詢,共約 30 題。同一模型三種脈絡:①只有 SQL;②SQL+schema+索引+假設檔列數;③再加 EXPLAIN JSON。問固定格式的問題(哪張表會被全掃、A 與 B 哪個讀的頁多)。每種脈絡跑 3 次看變異。
- **量**:正確率、三次之間的一致率。
- **支持/推翻**:①比②低 20 個百分點以上 → 「把假設檔塞進 AI 視野」值得做成自動推送;②與③差距小 → 不必每次跑 EXPLAIN,有假設檔就夠;①就很準 → 這條投資不必要。

### 實驗 10:MySQL 手改統計與直方圖的效力邊界(需要先拉 mysql:8.4 映像)
- **假設**:手改 `innodb_table_stats.n_rows` 後 `FLUSH TABLE`,無索引欄位的估計會跟著變;有索引欄位因 index dive 探真資料,空表上估計仍是 0–1 列。
- **做法**:空表與 1 萬列表各一,改 `n_rows` 為 1,000 萬並用 `UPDATE HISTOGRAM … USING DATA` 指定偏斜直方圖,`EXPLAIN FORMAT=JSON` 看 rows 與 filtered。
- **量**:有索引/無索引欄位的估計是否採用偽造值。
- **支持/推翻**:有索引欄位不採用 → MySQL 上「空表+偽造統計」對最常見的索引查詢無效,只能走合成資料;採用 → MySQL 是三家裡最容易做的。

### 實驗 11:假設性索引的建議準不準(需要先在 PG 映像裝 HypoPG)
- **假設**:HypoPG 說「會用這個索引」的,真的建出來後 95% 以上會用;但估計成本的降幅與實際 buffers 降幅相關性弱。
- **做法**:實驗 1 的 (a) 庫,對 10 道缺索引的查詢先用 HypoPG 問,再真建索引實跑。
- **量**:計畫採用一致率;估計成本降幅對實際 buffers 降幅的等級相關。
- **支持/推翻**:一致率高 → 可以讓 AI 在開發期用假設性索引做篩選;成本相關性弱 → 驗證 Wang 等人的結論,最終仍要實跑。

### 實驗 12:本機流量輪廓取數(詳見 I 節末)
- 步驟寫在 I.16:postgres 容器開 pg_stat_statements、ASP.NET Core 範例開 `/metrics`、打固定次數的假流量,再用 curl、python 與容器內的 psql 取數。成功條件:各端點請求數恰等於送出次數、每請求查詢數算得出預期值(含一個刻意的 N+1 端點)、介面兩張表的必填欄位都填得出來;順便確認 .NET 9 的內建指標有沒有帶 `http.route`。副路需要先裝 dotnet-counters 或 otelcol-contrib。

---

## 5. 給設計的建議

### 5-1 假設檔該有的欄位(每欄後面是依據)

**每張表**
- `rows`: `{low, expected, high}`——SPE §3.3 上下界。
- `growth_per_month`(選填)——Gregg「How is the load changing over time?」。
- `avg_row_bytes` 或 `pages`(選填)——SQL Server 文件:頁數決定掃描成本;PG 以頁數縮放列數。
- `source`: `guess | analogous-system | load-test | production` 與 `confirmed: 日期`——SPE §3.5(量測替換估計)、SRE(資料會過期);對齊本 repo CLAUDE.md 既有的 `[來源:]` `[confirmed:]` 慣例。

**每個會出現在 WHERE/JOIN 的欄位**(選填,不填視為均勻)
- `distinct`: 絕對值或佔列數比例——PG 連接估計的主要輸入(Leis §2.3)。
- `skew`: `uniform | zipf(s) | top_values: [{value_share}]`——Leis §2.1、參數嗅探文件。
- `null_frac`。
- `correlated_with: [欄位]`——PG 文件的獨立假設、Leis「join-crossing correlations」。

**每個端點或背景工作**
- `rps`: `{typical, peak}` 或 `daily_calls`——SQL Server 自動調校的增益公式需要次數。
- `latency_budget_ms`: `{p50, p95}`——GitLab 100 ms 指引、k6 門檻。
- `max_queries_per_request`——GitLab 每請求 100 道;QuickPerf 上限型註記。
- `read_write`: `read | write | mixed`——索引設計指南。
- `worst_case_inputs`: 最大頁大小、`IN` 清單上限——GitLab:「Use the largest input the code can send」。

**全域**
- `engine` 與版本、`assumption_version`。

### 5-2 可以機械擋的(誤紅低、不依賴成本數字)

1. **每請求查詢次數上限**與**次數不隨資料量增加**(已有,擴成上限型)。
2. **無界查詢**:宣告 `rows.high` 超過門檻的表,查詢沒有 `LIMIT`/`TOP`/分頁也沒有主鍵或唯一鍵等值條件——純靜態可判。
3. **靜態反樣式**(QuickPerf、sqlcheck 同款):前置萬用 `LIKE`、沒有參數綁定、對宣告為大表的欄位在條件裡包函式。
4. **大表沒有任何可用存取路徑**:查詢條件與排序欄位,對照 schema 裡的索引前綴,找不到任何索引可用——這可以先做成不需要資料庫的靜態檢查;有資料庫時用 EXPLAIN 佐證。
5. **假設檔完整性**:查詢碰到的表沒有 `rows` 宣告、端點沒有 `rps`、`source: guess` 超過保存期限——擋「沒寫假設就寫查詢」。
6. **需求面變異存活**:沿用既有選擇點機制,對 SQL 字串加 Tuya 的 SC/OR/NL 運算子。

### 5-3 只能提醒的

1. **多表連接的計畫形狀與連接順序**——三個連接以上估計過半錯十倍(Leis),假設統計更不可靠。
2. **估計成本的任何門檻**——成本模型中位誤差 38%,RegreSQL 作者也不用。
3. **對假設敏感的查詢**(下界與上界計畫不同)——列出來請人裁,並標成上線後優先校正。
4. **要不要加索引**——取決於讀寫比與實際次數,官方原則是「don't create indexes speculatively」。
5. **AI 的改寫或索引建議**——變異大、等價無保證;只在有實跑證據時採納。
6. **實測時間**——跨機器不可比(投影片 154/119/105 ms);要比就比 buffers/邏輯讀取。

### 5-4 校正流程

1. **打底期(現在,沒有正式資料)**:假設檔全部 `source: guess`,但強制上下界;跑實驗 6 的敏感度掃描,產出「敏感查詢清單」。
2. **有測試環境或壓測資料時**:用量到的列數與分佈替換對應欄位,`source` 升級;重跑敏感度掃描。
3. **上線後**:透過 I 節的介面取 (a) 每張表實際列數(系統目錄)、(b) 每道查詢次數與耗時(Query Store / pg_stat_statements / digest)、(c) 每端點請求數與延遲。對每個欄位算 q-error。
4. **重看觸發**(由強到弱):實測落在宣告的上下界之外 → 擋下,要求更新假設並重跑受影響查詢的檢查;q-error 超過門檻但在界內 → 提醒;假設超過保存期限未確認 → 提醒。門檻起點用 10,待實驗 7 修正。
5. **基線管制**(SPE):假設檔進版控;改假設等同改規格,受影響的查詢清單由工具算出、隨變更一起審。
6. **撤除條件**:若上線後連續數個校正週期,敏感查詢清單為空或擋下的全是誤報,就把計畫類檢查降成純提醒。

### 5-5 我認為不該做的

1. **不要自己寫成本模型或基數估計器**。最佳化器廠商做了四十年仍估錯千倍;要問就問真的引擎(EXPLAIN+匯入或偽造統計),不要在 Python 裡模擬。
2. **不要把完整執行計畫形狀當相等斷言**。PostgreSQL 自己的回歸測試都承認會因設定而紅;先做實驗 5 再決定。
3. **不要在 CI 用實測時間當門檻**。
4. **不要用均勻隨機假資料的結果下「沒問題」的結論**(Leis §2.1)。可以用來抓「一定有問題」的(完全沒索引可用),不能用來放行。
5. **不要讓 AI 改寫的 SQL 未經等價驗證就合併**;我們也不必自己做等價驗證器(學界的檢查器在 TPC-DS 上全數驗不出來),靠需求面的變異測試與測試資料覆蓋(SQLFpc)把關即可。
6. **不要依賴 SQL Server 的 `STATS_STREAM` 當長期介面**(官方明寫不支援、不保證相容);`ROWCOUNT/PAGECOUNT` 只用在實驗與提醒級檢查。
7. **不要一開始就三家資料庫全做**。PostgreSQL 18 的官方介面最完整、本機已有映像;先在一家把實驗 1–8 跑完,再決定另外兩家值不值得。
8. **不要把流量輪廓的來源寫死成某一家監控**——使用者已裁示做成介面,見 I 節。

---

## 6. 沒查到的與拿不準的

**沒查到(找過、沒有結果)**
- 「等比例縮小 N 倍後計畫保真度」的定量研究。只有廠商文件的定性警語。
- 「把查詢改慢但結果不變」的效能變異運算子分類與評估。
- 針對 EF Core/LINQ-to-SQL 語意的學術變異研究(Stryker 的 LINQ 變異是工具文件,不是研究)。
- 「只給 SQL 文字 vs 加給統計與計畫」的 LLM 消融實驗。
- 讀寫比對索引數量的定量經驗法則(只有官方定性原則)。
- 「假設偏多少要重看決策」的數字門檻。
- SQL Server 假設性索引(`WITH STATISTICS_ONLY`、`DBCC AUTOPILOT`)的官方文件——只有部落格,一致稱為 undocumented。

**拿不到原文(只有摘要或二手)**
- QAGen 論文(下載回傳 HTML;DFKI 頁 403)。Touchstone、Mirage、PiGen、UpSizeR、DSCALER 只看搜尋摘要。
- CODD 專案頁逾時,只有搜尋摘要。
- Selinger 1979、Moerkotte 等 2009(q-error 界)只透過 Leis 論文的引用,沒另讀。
- Ioannidis、Christodoulakis 1991 只讀到摘要與引言;「誤差隨連接數指數成長」這句是 Leis 論文對它的引述。
- Woodside 2007 的「integration has been elusive」一句來自搜尋摘要,我在原文裡只核到驗證與校正那幾段。
- LLM-R²、DB-GPT、LLM4Hint、QUITE、LLMIA 只有二手描述。λ-Tune 與 LLM-QO 只讀摘要頁。
- Oracle DBMS_STATS 頁面過長,只讀到總表列的一句話描述。

**拿不準**
- I 節(觀測工具)的未查證項目另列在 I.17:多數開源授權只憑印象、費用與限流數字缺、各家儀器對 SQL 文字的預設遮罩行為沒查到;I 節的引句經抓頁工具摘錄,寫進正式文件前要抽查。
- MySQL `UPDATE HISTOGRAM … USING DATA` 的起始版本(印象 8.0.31,8.4 文件頁沒寫)。
- PostgreSQL 19 是否已有 `pg_restore_extended_stats()`(boringSQL 文章寫「expected」,未查 19 文件)。
- IBM 文件「even when the relative sizes of tables are the same」這半句:抓頁工具只回了前半,後半來自搜尋摘要。
- .NET 的幾個 N+1 套件(KiwiQuery 等)都是 2026 年新品、下載量低,維護狀況未查。
- Tonic、Synth、pg_sample、Faker、pgMustard、pev2、EverSQL、MiniProfiler、pg_hint_plan、Oracle SPM、OpenSLO:這次沒查核,報告裡只列名。
- 本報告的實驗清單都還沒跑;「PG 空表偽造會被縮放」是依官方文件與 boringSQL 文章推定,實驗 2 才是驗證。
