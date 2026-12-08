severity: major

# 設計審第 3 輪報告:邊界與可執行性鏡頭(Sonnet 5.5)

審的是凍結快照 `r3-snapshot.md` 全文 668 行。主要實跑環境是 PostgreSQL 18.6 和 17.11 的拋棄式容器、Python 3.14。

各節狀態:
- 摘要、白話、為什麼、現況:已讀,無 finding。
- 範圍 1、2、4、5、7、8、13:已讀,無 finding。
- 範圍 3、6、9、10、11、12、14:各有 finding,見下。
- 預期值表 131 列和條款 47 條:我逐列核對過,並手算過 S6、S13、S17 的數字,都對得上。唯一的對不上在 F7。
- 回退、實務隱患、〈要人裁〉、依據來源、舊否決:已讀,無 finding。

## F1
severity: major
blocking: 是。照字面實作,「只看得到自己那幾列」的帳號會被判成合格,角色檢查這道防線在這種帳號上失效。

引句:「是不是統計角色的成員、是不是超級使用者、對任何一般表有沒有寫入權(三個布林)」

- 第一個布林照範本寫成 `pg_has_role(current_user,'pg_read_all_stats','member')`。
- 帳號是 NOINHERIT,或授權時帶 `INHERIT FALSE` 時,`member` 是 `t`,但這個帳號並沒有繼承到統計權限。
- 資料庫這時對別人的列回傳查詢編號 NULL 和 `<insufficient privilege>`。編號 NULL 的列又被「查詢編號是空值的不取」整批濾掉。
- 結果是 `role` 列一切正常,不會記「權限不足」,輪廓 `queries` 靜悄悄地只剩帳號自己發的列,或乾脆是空的。這正是範圍 12 說「不能當資料」的那種情況。

實跑(PostgreSQL 18.6,依實驗 15 J1 的形狀建兩個帳號,都對 `pg_read_all_stats` 授權,一個帶 NOINHERIT):
```
== ro_noinh   (member=t, usage=f)
role,t,f,f
stmt,...,select,t      <- 只有工具自己的幾列
end
== ro_inh     (member=t, usage=t)
role,t,f,f
stmt,...,3,select,f    <- 看得到別人的 select 等十多列
```
同一帳號直接查 `pg_stat_statements`,別人的列是 `f,<insufficient privilege>`。

更正方向:第一個布林要改問「有沒有繼承到統計權限」(`pg_has_role(...,'usage')`),不是「是不是成員」。目前 S32 的預期值只有「不是成員」,沒有「是成員但沒繼承」這一列。

file: `scripts/lumos` 沒有相關實作,這是 spec 層的問題。

## F2
severity: major
blocking: 是。連到 17 版伺服器時結束碼是 0、輸出看似完整,實際上有開頭註解的查詢被靜靜丟掉。

引句:「伺服器版本不支援:錯誤碼 42704(16 版以前不認得交易總逾時這個設定;這份計劃只做 18)」

- 「只做 18」只靠 16 版以前的錯誤碼 42704 來擋,17 版不會被擋。17 版有 `transaction_timeout`,整段照跑,結束碼 0。
- 17 版的累計統計會保留查詢開頭的註解,18 版不留(實驗 15 J1 只在 18 驗過)。
- 「第一個字」那條規則在資料庫那頭用 `'^\s*(?:/\*.*?\*/\s*)*([A-Za-z]+)'` 取。PostgreSQL 正則整條式子的貪婪度跟著第一個量詞走,所以裡面的非貪婪 `.*?` 實際是貪婪的。
- 實跑(PostgreSQL 18 與 17 的 `psql` 都試過):
```
text: /* a */ select id /* b */ from x where y=$1
第一個字 -> from          (應是 select)
```
- 17 版容器實跑,跑工具那段固定文字,結束碼 0:
```
from,/* a */ select id /* b */ from orders where id=$1
```
- 後果:這一列在「整列不收」那條被當成非資料操作指令丟掉,只算進「沒收幾列」。有開頭註解又有行中註解的查詢整批消失,而且沒有任何版本警告。
- 另外 EF Core 的 `TagWith` 會產生開頭的 `-- 標籤` 行註解。在 17 版,這種註解的查詢在這條正則下取不到第一個字(NULL),也被丟掉。

結論:要嘛查 `server_version_num`、非 18 就當「伺服器版本不支援」,要嘛承認 17 並把那條正則改成不依賴貪婪度。目前兩邊都沒寫。

file: `evidence/exp15-r2-repro/run3.sh.txt`(第一個字那條正則的原型)。

## F3
severity: major
blocking: 是。`--json` 是機器讀的主要出口,它的契約自相矛盾。

引句:「加了 `--json`(以及 `profile`)時,所有提醒、說明、「這個專案沒有效能假設檔」那一行、「擋下:」都走錯誤輸出」

引句:「`findings`(清單);每一筆 `level`(`error` 格式錯、`remind` 提醒、`note` 說明)」

- 前一句說 `--json` 時提醒與說明都在錯誤輸出,標準輸出只放 JSON。
- 後一句和預期值表末列(`budget --json` 的 `findings` 有一筆 `level` 是 `remind`)說提醒放在標準輸出 JSON 的 `findings` 裡。
- S46 條款本身又寫「提醒與說明 應 都在錯誤輸出」。
- 實作者有兩種讀法:
  - 讀法 A:`findings` 只放格式錯,提醒只印到錯誤輸出。這樣 `--json` 的使用者看不到任何提醒,`basis`、`level: remind`、`note` 都沒用。
  - 讀法 B:兩邊都印。條款字面沒要求重複。
- 另外一個缺口:沒有假設檔時,`check --json`、`budget --json`、`calibrate --json` 的標準輸出是空的,還是帶一筆 `note` 的 JSON?只有 `profile` 被點名會是空的。

## F4
severity: major
blocking: 是。字面上有兩個數字路徑沒被「精確」規則涵蓋,會把合法輸入誤判成格式錯,或誤報提醒。

引句:「大小比較與乘除一律用十進位精確數,不用浮點數」

引句:「清單不可以是空的,每個值在 0 到 1 之間,加起來不超過 1」

(a)「加起來」是加法,不在上面那句涵蓋的比較與乘除內。
- 實跑:`top: [0.2, 0.4, 0.07, 0.33]` 十進位和剛好是 1,逐項累加的浮點和是 `1.0000000000000002`。
- 實作者若在 Python 迴圈裡直接累加,這個合法宣告會被判成格式錯並回 2。
- 預期值表沒有這一類的列。S28 的 0.7 乘 3 那一列只抓得到乘法。
- (Python 3.12 起 `sum()` 用補償加法,所以那個情境用 `sum()` 反而測不到。)

(b) 沒說浮點怎麼進到十進位。
- 範圍 14 要求用「既有那支嚴格的讀法」。實際的 `_secinv_json_loads` 只設了 `object_pairs_hook` 和 `parse_constant`,沒有 `parse_float`。
- 照它解析,`0.7` 是浮點數。直接 `Decimal(0.7) * 3` 得到 `2.0999999999999998667…`,比 `Decimal(63)/Decimal(30)` = `2.1` 小,S17 說「不提醒」的那一列會誤報。實跑確認:
```
Decimal(0.7)*3 = 2.099999999999999866773237045
Decimal(63)/Decimal(30) = 2.1
```
- 預期值表有這一列,測試會紅,但條文沒寫出改法。

(c) 上面的修法(解析時就轉十進位)會帶出新問題。
- 實跑:`rps.expected: 1e999999` 在 `parse_float=Decimal` 下是有限的合法數字。
- 範圍 3 的 `請求數 = rps.expected × 時間窗秒數` 會丟 `decimal.Overflow`。這不是「解析時」丟的,不在範圍 14 的「歸成讀不了」範圍內,會變成一長串錯誤堆疊,違反 S27 的「不丟例外」精神。
- 如果用浮點解析,`1e999` 是 `inf`,會被當非有限、格式錯。同一個輸入在兩種讀法下行為不同。
- 上界沒寫。

## F5
severity: minor
blocking: 否。

引句:「`confirmed` 是 `YYYY-MM-DD`,要是日曆上存在的日子」

- 最自然的實作 `datetime.date.fromisoformat`,在 Python 3.14 實跑:
```
20261208     -> 2026-12-08
2026-W50-1   -> 2026-12-07
```
- 這兩個都不是 `YYYY-MM-DD`,但會被放過。S28 的預期值只測了 `2026-02-30`。
- 條文沒寫「用固定寬度的 ASCII 數字樣式」,改成逐字比對一下的邊界案例也沒列。

## F6
severity: minor
blocking: 否。

引句:「`first-word` 摘要」不引。改引:「低基數摘要(第一個字加它後面第一個 `FROM`、`INTO` 或 `UPDATE` 之後的名字」

- 照字面實作會錯:
  - `select extract(epoch from created_at) from orders` → 第一個 `FROM` 是函式裡的,摘要變 `SELECT created_at`。
  - `substring(x from 2)`、`trim(both from ...)`、`is distinct from` 都有同樣問題。
  - `update orders set ...` 的第一個字本身就是 `UPDATE`,「它後面」再找下一個 `FROM`/`INTO`/`UPDATE` 找不到,摘要為空。
  - `with ... select`:第一個 `FROM` 在 CTE 裡。
- 摘要只是資訊欄、沒有任何規則吃它,所以標 minor。名字帶不帶結構描述、雙引號怎麼處理也沒寫。

## F7
severity: minor
blocking: 否。條款與正文對不上。

引句:「當 `psql` 的輸出沒有結尾標記列、或累計統計那一段缺角色檢查列時」

引句:「輸出裡沒有 `end` 列、或累計統計那一段缺 `role`、`info` 列」

- 正文是缺 `role` 或 `info`,S42 條款只寫角色檢查列,預期值也只有「只回 `end`」與「沒有 `end`」兩列。
- 缺 `info` 列沒有測試覆蓋。

## F8
severity: minor
blocking: 否。S33 的測試會抓到。

引句:「下列情況對應的那張表不輸出任何列,`gaps` 記是哪一種,在錯誤輸出印一行提醒,結束碼 0:」

- 各類別沒有判斷優先序。
- 實跑(PostgreSQL 18.6,`-c "select 1; select * from nonexist;"`,加 `ON_ERROR_STOP`、`VERBOSITY=sqlstate`):
```
1
ERROR:  42P01
rc=1
```
- 標準輸出已有前面的列,沒有 `end`,錯誤輸出又有符合的錯誤碼。
- 這時它同時符合「輸出不完整」和「沒有累計統計檢視」。條文只把「輸出不完整」列在清單裡,沒說先看錯誤碼還是先看結尾標記列。
- 先判「輸出不完整」會讓 S33 的所有錯誤碼分類全部失效。

## F9
severity: minor
blocking: 否。

引句:「表大小那一道:一般表與分割母表,不含系統與暫存的結構描述」

引句:「最多 2000 列(分割區很多時,被截掉的是小的)」

- 實跑(PostgreSQL 18.6):
```
ev_1|r|20000|89
...
ev_2|r|0|0
orders|r|0|0
ev|p|20000|-1       <- 分割母表,頁數 -1,照頁數由大到小排最後
```
- 分割母表的頁數是 -1,排在所有表(包括空表)之後。關係總數超過 2000 時,被截掉的最先是母表,不是小表。
- 假設檔最可能宣告的就是這種大分割母表。後果是校正比對一律回「輪廓被截斷,不能判」。這是誠實地回「不能判」,不是錯數字,所以只標 minor。
- 「被截掉的是小的」這句話對母表不成立。

## F10
severity: minor
blocking: 否。

引句:「對每一個有 `req` 行的 `trace_id`,數它底下有幾行 `dbcmd`」

引句:「逐行讀,不把整份檔一次載入」

- 資源:`dbcmd` 通常先於同一請求的 `req` 行出現,所以要為每個 `trace_id` 保留計數,直到看到 `req`。
  - 實測 250 萬個不同 `trace_id`(256 MiB 檔的量級)的字典約 330 MB。
  - 「逐行讀」成立,但記憶體不是常數,上限也沒寫。
- 沒寫的邊界:
  - 同一個 `trace_id` 底下有兩行 `req`,或 `trace_id` 是空字串/全零(沒有 Activity 時),會把不相干的 `dbcmd` 全算到同一端點。
  - 量測行的路由欄位缺失(ASP.NET 對沒配到路由的請求不帶 `http.route`)怎麼處理沒說。
  - 其他名字的 `metric` 行(例如資料庫端的耗時)會不會被「只數 `metric` 行」數進請求數沒說清楚。
  - 端點的相異數量沒有上限(資料庫那頭有 5000、2000 的上限,這裡沒有)。路由只擋 `?`、`@`、`%`,沒有樣板化的原始路徑會一路長出來,可能讓輪廓檔超過範圍 14 自己對輪廓檔的 64 MiB 讀取上限。

## F11
severity: minor
blocking: 否。

引句:「資料庫來的是那一段查詢帶回的資料庫時間,範圍 9」

引句:「這一段的輸出形狀:`tbl` 零到多列(結構描述名.表名、估計列數、頁數)加 `end` 一列」

- 表大小那一段沒有 `info` 列,沒有資料庫時間。`pg-table-sizes` 的輪廓 `captured_at` 沒定義:空值,還是工具當下時間?
- 這影響 `calibrate` 建議改 `confirmed` 與 `source` 的行為,即 S18 的「輪廓沒有資料取得時間時不建議改」,對表大小來說有兩種讀法。
- 另外輪廓的欄位字面名只定了 `format`、`kind`、`captured_at`、`source`、`gaps`、`basis`。端點流量、查詢統計、表大小各欄、被截斷旗標、「取樣沒還原」等都只有中文描述。`calibrate` 與 S44 要讀這些欄位,實作者得自己取名。

## F12
severity: minor
blocking: 否。階段歸屬與交叉引用。

引句:「第一階段(範圍 1–5、14,加範圍 11 的前兩件事)一個功能提交」

引句:「當 `calibrate` 在沒有假設檔的專案執行時」

- S41 的 `[scope:14]` 屬第一階段,但條款的主體是第三階段才存在的 `calibrate`。S46 預期值表的第一列用的是第三階段的 `profile --source pg-stat-statements --live`。
- 第一階段做不出這兩支測試。
- 交叉引用:範圍 12 寫的是「(下面〈量的上限〉)」,對應的段落標題是「時間與量的上限」,不是這個詞。

引句:「所以上限改成邊讀邊數位元組(下面〈量的上限〉)」

## F13
severity: minor
blocking: 否。

引句:「結束碼只有兩種:0,以及 2(讀不了、格式錯、旗標組合不對;」

- 旗標組合只寫了兩種該擋的(S47、S48)。其他組合沒寫:
  - `--window-seconds` 配本機指標檔。
  - `--with-query-text` 配 `pg-table-sizes` 或 `assumptions`。
  - `--live` 配 `local-metrics`。
  - `--file` 配 `assumptions`。
- 這些組合要略過還是回 2,實作者有兩種讀法。

## 實務隱患逐類(風險類:對外連線)

- **連線資訊外洩**:無新 finding。工具不印環境變數值、錯誤只印分類,S25 和那兩列預期值都對得上。
- **查詢文字敏感內容**:無新 finding。預設不收文字,要收時用字元規則,對 `/*`、`--`、`'`、`@` 擋掉。我沒找到現實中繞過它的 DML 字面值。
- **對正式庫的負載**:
  - 範圍 12 說「讀的那幾秒擋住新登記,最久到 5 秒」。我對照了 PostgreSQL 18 的 `pg_stat_statements.c`。查詢文字檔是在拿共享鎖之前先讀的,鎖內只掃記憶體雜湊表。
  - 實際鎖時間比文件寫的短,屬保守方向,不構成 finding。
- **唯讀防線能不能被繞過**:
  - 唯讀交易加三個逾時的做法,我用 18.6 實跑過,`transaction_timeout`(`25P04`、用戶端結束碼 2)和 `statement_timeout`(`57014`、結束碼 1)都生效。
  - 在這個範圍內沒找到繞過的路徑。
  - 唯一的破口是 F1:角色檢查本身不是防線,但它是「別拿殘缺資料當真資料」的防線,在 NOINHERIT 帳號上會漏掉。
- **併發**:範圍 12 已寫「兩個人同時跑是各自的唯讀連線」,無新 finding。
- **資源釋放**:子程序強制結束、逾時、收訊號都有條文,無新 finding。
- **回滾**:無新 finding。

## 已確認、沒問題的新句子

- 兩段固定文字和結尾標記列的形狀,我在 18.6 實跑過,與實驗 15 一致。
- 錯誤碼整行比對:`VERBOSITY=sqlstate` 下錯誤輸出就是 `ERROR:  42P01` 這種整行。`FATAL:  25P04` 之後用戶端會再印「server closed the connection」之類的行,不會被誤抓。
- `2e+06` 轉成整數、分割母表 `-1` 的缺值規則都對。

## 起過與移除的容器

- 起過:
  - `lumos-seat-bj-pg`,映像 `postgres:latest`(18.6),本機既有,綁 `127.0.0.1:55433`。
  - `lumos-seat-bj-pg17`,映像 `postgres:17`(17.11),本機既有,綁 `127.0.0.1:55434`。
- 已 `docker rm -f` 兩個,`docker ps -a` 確認沒有 `lumos-seat-bj` 開頭的殘留。
- 沒有拉任何新映像。
- 暫存檔在 `/tmp/lumos-seat-work/效能假設檔與查詢預算/邊界-sonnet/`(含 `pgss.c`,從官方 REL_18_STABLE 取回,只當資料看)。

最嚴重 severity 是 major,blocking 共 4 條(F1、F2、F3、F4)。
