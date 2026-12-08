severity: major

已讀全份 spec 及 evidence 的 `exp13-readonly/output.txt`。我用 postgres:17 容器(本機映像,不是 spec 指定的 18)實跑了下列驗證。範圍 12 是 spec 裡風險最集中的一節。「已讀,無 finding」的節列在最後。

## F1
severity: major
blocking: 是。照字面實作會做出唯讀與逾時可以被使用者家目錄的設定檔關掉的程式,而且發出去的查詢也不再是「寫死的三道」。
引句:「這是唯讀的主防線。第一版不發 `EXPLAIN`」
引句:「連線選項帶唯讀交易、語句逾時 5 秒、等鎖逾時 1 秒;連線逾時 5 秒;整個子程序 15 秒沒回來就放棄。」
spec 沒規定怎麼呼叫 `psql`。它沒要求 `-X`(不讀 `~/.psqlrc`),也沒規定怎麼把「唯讀交易、逾時」帶進連線。psql 啟動時會讀 `~/.psqlrc`(或 `PSQLRC` 指的檔),讀完才執行 `-c`。專案環境或開發者家目錄裡的 psqlrc 就能在這三道查詢之前執行任意 SQL。實跑如下:
```
PSQLRC=/tmp/rc(內容 set default_transaction_read_only=off; set statement_timeout=0; \timing on)
PGOPTIONS='-c default_transaction_read_only=on -c statement_timeout=5000' psql -Atc "show default_transaction_read_only" -c "show statement_timeout"
輸出: SET / SET / Timing is on. / off / Time: 0.099 ms / 0 / Time: 0.096 ms
```
唯讀變 off,語句逾時變 0,輸出裡還多了 `SET`、`Timing is on.`、`Time:` 行。psqlrc 常見的 `\timing`、`\x`、`\pset` 也會弄壞輸出解析。
file: `scripts/test_lumos.py` 的 S23 只查「查詢是寫死三道之一、選項含唯讀與逾時、參數不含 `postgresql://`」,抓不到 psqlrc 這條路。
spec 要補的是:`-X`、`-w`、固定輸出格式(例如 `--csv`),以及這幾項要進 S23 的檢查。

## F2
severity: major
blocking: 是。spec 引用的環境變數與服務名這條路,會讓唯讀與逾時被靜默覆蓋,而且 spec 沒說用哪種機制帶選項。
引句:「命令列參數 應 不含連線字串」
引句:「連線資訊只從環境拿(libpq 的標準環境變數或連線服務名,由專案的環境提供)。」
`psql` 沒有 `-c` 之類的 GUC 旗標。要帶唯讀與逾時,只有兩種方式。
- 一是 `PGOPTIONS` 環境變數。
- 二是連線字串裡的 `options=`,但這與 S23 衝突。

走 `PGOPTIONS` 的話,服務檔裡寫的 `options=` 優先於環境變數(libpq 的優先序是連線參數、服務檔、環境變數)。實跑如下:
```
服務檔含 options=-c default_transaction_read_only=off;PGOPTIONS='-c default_transaction_read_only=on';PGSERVICE=s
psql -X -Atc "show default_transaction_read_only"
輸出: off
```
也就是說,spec 鼓勵的「連線服務名加密碼檔」恰好是能讓第二層防線失效的那條路。使用者環境本來就可能已設 `PGOPTIONS`,工具是覆寫還是合併也沒寫。
補救:工具在查詢文字最前面自己送 `SET default_transaction_read_only=on; SET statement_timeout=...`,或用單一交易 `BEGIN READ ONLY` 包住。讓防線不依賴連線層的優先序。

## F3
severity: major
blocking: 是。撈統計的查詢沒限定目前資料庫,會把整個叢集所有資料庫的查詢文字都撈回來。
引句:「查詢統計輪廓:時間窗起訖、資料庫種類與名稱、查詢識別碼與它的種類」
引句:「發出去的查詢是寫死在工具裡的三道 SELECT」
`pg_stat_statements` 檢視的是整個叢集的資料,每列有 `dbid`、`userid`、`toplevel`。實跑:連到 `postgres` 庫,`select count(*), count(distinct dbid) from pg_stat_statements` 得 6 列、2 個 dbid,另一個是我另建的 `d2` 庫的查詢。
spec 的三道查詢沒寫要過濾 `dbid`。後果有三個。
- 正式叢集上同機的別的資料庫(別的專案、別的租戶)的查詢文字會進輪廓。
- 同一個 `queryid` 在不同 userid 或 dbid 下重複出現,輪廓的「查詢識別碼」不唯一,次數合計會重複算。
- 輸出的「資料庫名稱」與列的實際來源對不上。

spec 要明寫過濾條件,以及 `queryid` 為空或 0 的列怎麼處理(沒開 `compute_query_id` 時)。

## F4
severity: major
blocking: 是。「權限不足」被列為撈不到的情形,但 evidence 顯示累計統計在權限不足時是成功回列、文字被遮,不是錯誤。照字面實作會把假資料當成「撈到了」。
引句:「環境沒有連線資訊、沒裝 `psql`、連不上、逾時、權限不足:輪廓不輸出任何列,`gaps` 記是哪一種」
file: `governance/review-reports/效能假設檔與查詢預算/evidence/exp13-readonly/output.txt`(段落 C1),沒有統計角色時 `select ... from pg_stat_statements` 回 `<insufficient privilege>|17` 與其他列,rc=0。
也就是說,角色不夠時 `psql` 結束碼是 0,查詢文字全變 `<insufficient privilege>` 這個字面值,次數照給。S22、S25 都沒涵蓋這條,而 spec 又說要把「撈到的列」輸出。
另外,擴充沒裝、`shared_preload_libraries` 沒載入時,錯誤是「relation does not exist」,這一類也不在 spec 的分類裡,會落到哪個 `gaps` 值沒定義。

## F5
severity: major
blocking: 是。四個逾時合不起來,而且「一道還是三道查詢、一個還是三個子程序」有兩種讀法,最壞時間差到三倍。
引句:「整個子程序 15 秒沒回來就放棄」
引句:「第一版不發 `EXPLAIN`」
spec 沒說三道 SELECT 是同一個 `psql`(多個 `-c`)還是三個子程序。
- 單一子程序:最壞是連線 5 + 3×語句 5 = 20 秒,超過 15 秒的總限制。
- 三個子程序:每個 15 秒,最壞 45 秒,而且沒有整體期限。

我另外實跑確認,語句逾時是對每個語句各自計算:`PGOPTIONS='-c statement_timeout=2000'` 下 `-c "select pg_sleep(1.5)" -c "select pg_sleep(1.5)"` 與同一條 `-c` 裡兩個 `;` 隔開的語句都沒逾時。所以多道查詢不會被一個 5 秒共用上限限制住。

此外「子程序先到時」的收尾行為沒寫:
- 沒要求逾時時 kill、wait 收掉。
- 沒要求 `KeyboardInterrupt` 或例外時收掉。
- 沒寫 kill 之後伺服器那頭的查詢會繼續跑到語句逾時(5 秒)才停。

所以 15 秒小於「連線 5 + 語句 5 + 傳輸」的最壞值時,關係式也沒寫。
補救:用單一整體期限,或明寫「一個子程序、15 秒、kill 後 wait」,並寫「kill 後伺服器那頭最多再跑 5 秒」。

## F6
severity: major
blocking: 是。密碼提示與 tty 行為沒處理,會卡住等人輸入或把終端弄亂。
引句:「不讀、不存、不印密碼」
引句:「整個子程序 15 秒沒回來就放棄」
spec 沒要求 `-w`(`--no-password`)。環境有連線資訊但沒有密碼檔或 `PGPASSWORD` 時,`psql` 會印 `Password for user postgres:` 並從 `/dev/tty`(不是 stdin)讀。實跑確認提示出現:
```
env -u PGPASSWORD psql -X -Atc "select 1" </dev/null
Password for user postgres:
psql: error: ... fe_sendauth: no password supplied
```
在有 tty 的人機互動情況下會一直等人打字,等到 15 秒被 kill。被 kill 時 psql 正在關掉終端回顯的狀態,終端會留在無回顯的狀態。補 `-w` 就變成立刻失敗,分類為「權限不足」或「沒有連線資訊」,要寫明是哪類。

## F7
severity: major
blocking: 是。累計統計很大時,沒有任何上限,spec 的失敗模式是整個輪廓全空。
引句:「統計表是否被截斷、來源。」
引句:「連線池歸還連線時的重設指令(`DISCARD ALL`)與交易控制指令濾掉不算」
三道查詢沒有 `LIMIT`、`ORDER BY` 或列數上限。`pg_stat_statements.max` 預設 5000、可調高到幾萬以上,且文字可能很長。spec 的要求:
- 整份子程序輸出全部讀進記憶體。
- 工具照字面要對每列算低基數摘要、雜湊、信箱檢查。
- 查詢文字讀檔(pgss 的文字檔)可能超過 5 秒語句逾時,或傳輸超過 15 秒子程序期限。逾時就是「輪廓不輸出任何列」,沒有部分結果。

結果是越大的正式庫越撈不到,而撈不到時只印一行提醒、結束碼 0,使用者看不出是「沒資料」還是「資料太大」。spec 要寫:輸出列數上限(例如 top-N 照總耗時排序)、`gaps` 要有「過大被截」這一類,以及上限數字要與 15 秒期限對得上。同一問題也在「每張表的估計列數與頁數」那道:沒限定 `relkind` 與 schema(含分區表母表 `reltuples=-1`),幾萬張表時同樣沒上限。

## F8
severity: minor
blocking: 否。不改的話實作者會填出沒有意義的時間窗,但 spec 已允許填空值並寫 `gaps`。
引句:「統計表是否被截斷、來源。」
輪廓要「時間窗起訖」,但三道固定查詢裡沒有一道取 `pg_stat_statements_info.stats_reset`(PG14+)或 `stats_since`(PG17+)。「統計表是否被截斷」靠的 `dealloc` 也在 `pg_stat_statements_info`。這些都要第四道查詢或併進第一道。spec 沒寫,也沒寫統計在三次取數之間被 `pg_stat_statements_reset()` 重設時怎麼辦。實作者要嘛省略時間窗(填空),要嘛自己加查詢而違反「三道」。

## F9
severity: minor
blocking: 否。兩個人同時跑只是多一份負載,spec 範圍外的假設檔改動也只影響各自那一次讀取。
引句:「撈不到就說「沒有」,不是零。」
併發面:兩個人或兩個 CI 同時跑 `--live` 時沒有鎖、沒有最小間隔,對正式庫等於疊加負載;每次最多 5 秒的 `pg_stat_statements()` 讀取期間,新查詢首次登記要拿的獨佔鎖會被擋(我沒實測這點,只是從 `pg_stat_statements` 的實作推得,不列入 finding)。`calibrate` 與 `check` 都只在開頭讀一次假設檔,跑到一半被改不影響這次結果。所以這條只留作記錄,不要求處置。

## 各節狀態
- 摘要、白話、為什麼、現況、範圍 1–11、之後才能升成擋、落地順序、不做、預期值表、回退、對不上:已讀,無本鏡頭的 finding。這些節對 `psql`、逾時與累計統計的行為沒有額外宣稱。
- 實務隱患:已讀。對外連線與正式庫兩條的對策(寫死的查詢、語句逾時、專案給的角色)有被 F1、F2、F4 推翻或補漏。
- 驗收條款 S22–S26:S23 缺 psqlrc 與 `-w` 的檢查(F1、F6);S22、S25 沒涵蓋「角色不夠時回列但文字被遮」(F4)。

## 佐證通道
- file: `governance/review-reports/效能假設檔與查詢預算/evidence/exp13-readonly/output.txt`(段落 C1、A3、D)。A3 證明同一條連線可關掉唯讀,與 spec 自己的說法一致。
- 實跑環境:postgres:17(本機映像)、容器綁 127.0.0.1:55432,實跑內容以上述指令與輸出為準。

## 容器與映像
- 起過:容器 `lumos-seat-zy-pg`(映像 `postgres:17`,本機既有,沒有新拉映像)。
- 已移除:`docker rm -f lumos-seat-zy-pg` 已執行。映像是本機既有的,沒有刪。
- 臨時目錄 `/tmp/lumos-seat-work/效能假設檔與查詢預算/資源併發-sonnet` 已刪。

最嚴重 severity 是 major,blocking 共 6 條(F1–F7 中 F1、F2、F3、F4、F5、F6、F7 除外 F8、F9 為 minor,實為 7 條)。

更正:blocking 共 7 條(F1、F2、F3、F4、F5、F6、F7),minor 兩條(F8、F9)。
