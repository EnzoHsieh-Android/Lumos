severity: major

# 設計審報告:效能假設檔與查詢預算(第 2 輪,邊界與可執行性鏡頭,sonnet)

審的是凍結快照 `r2-snapshot.md` 全文。逐節已讀:摘要、白話、為什麼、現況、範圍 1–14、之後才能升成擋、落地順序、不做、實務隱患、要人裁、依據來源、實驗證據存哪、舊否決比對、驗收條款、預期值表、回退、審計修正紀錄、對不上。

- 內部交叉引用(範圍 N、〈要人裁〉第 9 項、〈審計修正紀錄〉、〈舊否決比對〉等)都找得到目標。
- 「摘要」「白話」「為什麼」「現況」「之後才能升成擋」「舊否決比對」「對不上」等節已讀,無 finding。
- 實跑:在 `lumos-seat-bj-sonnet-pg18`(postgres:latest,18.6)、`lumos-seat-bj-sonnet-pg16`(16-alpine)、`lumos-seat-bj-sonnet-pg17`(17-alpine)三個拋棄式容器做,另用本機 python3.14 查 JSON 與浮點行為。容器已全部移除。

## F1 每請求查詢數沒有輸出位置,S12 卻要驗它

severity: major
blocking: 是。實作者找不到欄位可填,只能自己發明形狀,S12 的測試也就沒有定義。

引句:「請求數、尖峰每秒與量尖峰用的粒度、錯誤數、延遲第 50/95/99 百分位」
引句:「每請求查詢數由 `trace_id` 對回端點算出。」
引句:「輪廓的每端點請求數與每請求查詢數 應 等於量測檔裡數得出來的值」

- 範圍 3 的 `endpoints` 欄位清單沒有「每請求查詢數」,`queries` 清單也沒有。
- 範圍 3 末尾的 `budgets` 只放假設檔來的「每請求查詢次數上限」,不放實測。
- 範圍 6 與 S12 都要輸出並驗證這個數,卻沒有任何一張表有欄位放它。
- 同一端點每請求次數不固定時,要取平均、最大還是分布,也沒寫。
- 請求數該數 `metric` 行還是 `req` 行,兩種讀法算出來的數不同。
- 邊界輸入:有 `dbcmd` 沒有對應 `req` 的孤兒 trace、`req` 後面沒有任何 `dbcmd`(0 道)。這兩種怎麼算,spec 沒寫。

## F2 校正比對能把假設檔來的輪廓洗成「measured」

severity: major
blocking: 是。這會破壞整份計劃最重要的合約,「依假設成立」不得當成實測。

引句:「拿任一個轉接輸出的輪廓對假設檔,只提醒。」
引句:「每列另帶 `basis`:假設檔來的一律是 `assumed`。」
引句:「`confirmed` 改成輪廓 `captured_at` 換成本機時區之後的日期」

- 「任一個轉接」包含假設檔轉接。
- 步驟:先跑 `profile --source assumptions > p.json`,再跑 `calibrate --measured p.json`。
- 這時請求數等於 `rps.expected` 乘時間窗,「每個有實測值的端點各一段」建議修改照字面成立,建議把 `source` 改成 `measured`、`confirmed` 改成今天。
- 整份計劃都在防「假設被當成事實」,這條路徑卻沒有任何一句擋 `basis: assumed` 的輪廓進 `calibrate`。
- 同一條建議規則還有第二個洞:`captured_at` 是「工具產生這份輪廓的時間」,不是資料取得的時間。拿三週前匯出的 CSV 在今天跑 `--file`,建議的 `confirmed` 就是今天,過期提醒被重置。

## F3 日期「不晚於執行當天(本機時區)」是硬錯誤,換時區或時鐘偏移就整支擋住

severity: major
blocking: 是。「只提醒」的工具,會因時區讓 `budget` 與 `calibrate` 整支回 2。

引句:「要是日曆上存在的日子,而且不晚於執行當天(本機時區)」
引句:「假設檔本身讀不了或有格式錯時,這支指令同樣回 2」

- 假設檔是會提交進 repo 的共用檔。
- 台北(UTC+8)的人在 2026-12-09 清晨寫 `confirmed: 2026-12-09`。
- UTC 時區的 CI 在 2026-12-08 跑 `check`,這筆被列成格式錯、回 2。
- 同一份檔上的 `budget`、`calibrate` 也跟著回 2,而 `budget` 已寫明「先叫人跑 check」。
- VM 還原或時鐘往回跳,也會讓整份檔變成未來日期而全部被擋。
- spec 沒有寬限天數,也沒有把「未來日期」降成提醒。
- 兩個解法都可以:未來日期只提醒,或允許 +1 天。

## F4 「六個環境變數有任何一個就呼叫」達不到它自己寫的目的

severity: major
blocking: 是。工具會連到非專案指定的資料庫,並把結果當專案實測。

引句:「不然用戶端會照預設去連本機、用作業系統帳號名當角色」

- 規則是六個變數有任一個就算「有連線資訊」。實跑(PG18 容器內):

```
$ PGUSER=postgres psql -X -w -q -At -c "select current_user, inet_server_addr(), current_setting('unix_socket_directories')"
postgres||/var/run/postgresql      rc=0     (只設 PGUSER,照預設連本機 socket 成功)
$ PGHOST= PGUSER=postgres psql ... "select 'connected via default socket'"
connected via default socket       rc=0     (PGHOST 設成空字串也一樣)
```

- 實際情況:開發機常在 shell 設 `PGUSER`、`PGDATABASE` 或 `PGPORT`。工具會去連本機的開發資料庫,撈回來的統計進輪廓,`calibrate` 再建議標成 `measured`。
- 規則的理由是避免預設連本機,但只要不是 `PGHOST`、`PGHOSTADDR`、`PGSERVICE` 其中之一帶非空值,就一樣預設連本機。
- 決策紀錄第 13 項明寫「只設了密碼檔或其他變數的不算有連線資訊」,與此相反。
- 「有設」沒說空字串算不算。S22 只測六個都沒設。

## F5 表大小的 2000 列上限沒有排序,被截掉的表會被報成「沒有實測」

severity: major
blocking: 是。校正比對可能對最大、最重要的表說「沒有實測」。

引句:「不含系統與暫存的結構描述,最多 2000 列」
引句:「假設檔有宣告、輪廓沒有對應列(或那一格是空值)→ 列「沒有實測」」

- 累計統計寫了「照總耗時由大到小」取 5000 列,表大小的 2000 列沒寫排序。
- file: `evidence/exp14-live-shape/run.sh.txt:` 的 E1 段(`TS=` 那行)實際用 `order by 1,2 limit 2000`,也就是按名稱排。
- 分割表每個分割區各佔一列,一張有 3000 個分割區的表就能排擠其他所有表。
- `gaps` 雖記了「被截斷」,但 `calibrate` 的規則完全不看截斷,對被截掉的宣告表照樣印「沒有實測」,等於斷言一個存在的表沒資料。
- 要補:排序鍵(例如 `relpages` 由大到小),以及截斷時 `calibrate` 要改印「被截斷,不能判」。

## F6 `reltuples` 的文字形式與列數必須是整數的規則會撞上

severity: major
blocking: 是。`--live` 對 spec 自己的範例表(2,000,000 列)就跑不出整數。

引句:「列數、每請求查詢次數上限、每請求頁數上限要是整數」
引句:「`expected` 改成實測值」

- 實跑(PG18,2,000,000 列的表):

```
select relname, reltuples, relpages from pg_class ...  (--csv)
orders,2e+06,21673
select reltuples::bigint ...  →  2000000
```

- `reltuples` 是 float4,CSV 會印成 `2e+06`。用 `int()` 照字面解析會例外。
- 估計值也可以是小數(例如 333.33),spec 沒寫轉整數或四捨五入。
- 若原樣當 `rows.expected` 寫進建議修改,使用者照改後,`check` 會因「列數要是整數」把這份檔判成格式錯。
- S34 的假資料用 1000、6,不會走到這條。
- 查詢要不要 cast、解析要不要容許指數記號、建議值要不要取整,三件都沒寫。

## F7 失敗分類的「五碼錯誤碼」沒有解析文法,S25 的保證靠它

severity: major
blocking: 是。實作者可能因寬鬆解析而印出埠號,或把鎖逾時錯歸類。

引句:「用戶端結束碼 2 而且沒有五碼錯誤碼」
引句:「等鎖逾時 1 秒」

- 沒說從 stderr 哪個位置取碼。連線失敗的訊息不受 `VERBOSITY=sqlstate` 影響。實跑:

```
PGHOST=127.0.0.1 PGPORT=15432 psql -X -w -v VERBOSITY=sqlstate -c "select 1"
psql: error: connection to server at "127.0.0.1", port 15432 failed: Connection refused   rc=2
```

- 這行含五位數字 `15432`。用「任何 5 碼英數字」去掃,會把它當錯誤碼、歸成「其他失敗」並印出,與 S25「不含埠」衝突。
- 這種埠(15432、54321)在 docker 本機設定常見。
- S25 的測試用埠 1,測不到這種情形。
- 設了 `lock_timeout` 1 秒,卻沒有把鎖逾時的碼列進分類。實跑:

```
BEGIN TRANSACTION READ ONLY; SET LOCAL lock_timeout='1s'; select count(*) from lk; COMMIT;
ERROR:  55P03   rc=1
```

- 範圍 12 的逾時只列 57014、25P04,55P03 落進「其他失敗」,但它是 spec 自己設的逾時。
- 另兩種沒寫:用戶端結束碼 1 而 stderr 沒有任何碼,以及結束碼 0 卻找不到預期標記字的列。
- 要補:錨定行首 `ERROR:  `、`FATAL:  ` 加 5 碼的文法,並補列 55P03 與分類順序。

## F8 輪廓只輸出 JSON,但「印一行提醒」沒說印到哪個串流

severity: major
blocking: 是。照字面實作,輸出再導向成檔就不再是合法 JSON,下游 `calibrate` 回 2。

引句:「`profile` 本來就只輸出 JSON」
引句:「專案沒有假設檔時印一行「這個專案沒有效能假設檔」、結束碼 0。」

- `calibrate --measured <輪廓檔>` 要吃輪廓檔,但全文沒有 `--output`,輪廓只能靠 stdout 再導向。
- `profile --source assumptions` 在沒有假設檔時照 S20 印一行中文加回 0。
- `--live` 失敗的「印一行提醒」同理。
- 只有「擋下:」明寫走錯誤輸出,其餘提醒沒寫。
- 實作者若把提醒印到 stdout,`profile --live > p.json` 就會得到一個含中文句子的 JSON 檔。
- 要寫明:`profile` 的所有提醒走 stderr,只有 JSON 走 stdout。

## F9 本機指標檔轉接沿用「資料庫已正規化」的文字規則,但這條來源沒有正規化

severity: major
blocking: 是。規則的前提對這個來源不成立,結果既擋不到敏感值,也留不下 C# 主力棧的文字。

引句:「理由:資料庫已經把常數換成參數符號,還留著這些字元的就是註解或沒被參數化的字面值」
引句:「查詢文字照範圍 9 的文字規則決定能不能輸出」

- 範圍 6 的 `dbcmd.statement` 是應用程式端的原始命令文字,spec 沒有任何一步把它正規化。
- 範圍 3 卻說輪廓的查詢文字是「常數已換成參數符號的版本」。
- 兩個後果:
  - 擋不到:原始文字裡的數字常數、`$$…$$` 字串不含 `'`、`@`、`--`、`/*`,規則全放行。例如 Dapper 拼出 `WHERE ssn = 123456789` 照樣輸出。
  - 把主力棧全擋:EF Core 的參數名帶 `@`。file: `evidence/raw/12-builtin-summary.md:20`(以及 21–23)的真實命令文字就是 `... WHERE "i"."OrderId" = @__o_Id_0`。按「文字含 `@` 就只收次數」,EF Core 本機指標檔幾乎每一列都沒有文字與摘要。
- 「查詢識別碼是工具對正規化文字算的雜湊」也沒有正規化演算法。含字面常數的原始文字會讓每次呼叫產生一個新 id,列數膨脹。
- 要定義:本機指標檔來源要自己正規化,或一律不輸出文字。

## F10 pg-stat-statements 的字元規則在 PG18 會誤擋所有 IN 清單,理由句本身不成立

severity: minor
blocking: 否。結果是資訊變少,不產生錯誤結果。

- 實跑(PG18.6,預設設定):

```
select count(*) from orders where id in (1,2,3,4,5)   → 輪廓文字 "...id in ($1 /*, ... */)"   (calls 合併成 3)
select count(*) from orders where tags @> array[1] and id<3   → 含 @
select count(*) from orders where doc ? 'k' and id<3          → 正常
```

- PG18 自己把 IN 清單壓成含 `/*` 的註解。這是資料庫產生的,不是應用程式留的註解。
- 範圍 9 的理由「還留著這些字元的就是註解」因此不成立。
- 所有 IN 清單查詢,以及用 `@>`、`@@` 的陣列、jsonb 與全文檢索查詢,都被判成「有註解」而不輸出文字與摘要。
- spec 已承認「擋掉多少沒有量過」,但量一次只要十幾行,而 18 的 IN 壓縮是預設。
- 另外三處未定:
  - 開頭是 `-- …` 行註解時,在「整列不收」(第一個字不在白名單)與「收次數、不輸出文字」之間走哪邊,spec 只對開頭 `/* */` 有明文(S31)。
  - `select(1)` 或 `select*from` 的「第一個字」怎麼切。
  - 文字是 NULL 或空字串(CSV 分不出)時走哪一類。
- 我也試過 `SELECT ... INTO` 與 `CREATE TABLE AS`,PG18 的文字常數照樣被換成 `$1`,沒有洩漏,這點可放心。

## F11 唯讀交易的逾時設定在 PG16 以下會讓每次 `--live` 失敗,`engine_major` 沒有用

severity: minor
blocking: 否。結果安全(0 列加回 0),只是對舊版永遠用不了而且訊息不清。

引句:「哪一版開始有沒查到,這份計劃只做 18」
引句:「全域:`format`(必填,目前只認整數 1)、`engine` 與 `engine_major`(必填)」

- 實跑:PG16.15 對 `SET LOCAL transaction_timeout='10s'` 回 `ERROR:  42704`。PG17.11 正常。
- 這個錯碼在範圍 12 會歸「其他失敗」,使用者看到的只有 `42704`,看不出是版本問題。
- `engine`、`engine_major` 是必填欄位,但全文沒有任何規則使用它們。`--live` 沒用它判斷,`engine: mysql` 該是格式錯還是略過也沒寫。
- 要補:`--live` 對 42704 單列一類「伺服器版本太舊」,並寫明 `engine`、`engine_major` 的合法值與用途。

## F12 查詢尾端的固定記號沒有寫出字面值

severity: minor
blocking: 否。

引句:「每道查詢尾端帶一個固定記號的註解」

- 全文沒給記號字串。字面只出現在卷證的實驗腳本。
- 累計統計跨工具版本累積。日後版本改了記號,舊版留下的工具自己的列會被當成使用者查詢進輪廓,不能以「照字面實作」避免。
- 應用程式的查詢若碰巧帶同一記號字樣,也會被整列丟掉。
- 記號是否為合約的一部分,需要明寫字面值與版本政策。

## F13 驗收條款裡的 120 字上限與「既有函式」的行為不一致

severity: minor
blocking: 否。

引句:「一律先過既有那支清外來文字的函式,並截到 120 個字」
引句:「名字不超過 120 個字」

- file: `scripts/lumos:22852`。`_esc_clean(v, limit)` 的尾端是 `out[:limit] + "…"`,超過就回 `limit + 1` 個字。
- 照 spec 用既有函式、limit=120,輸出 121 個字,S37 預期值表的「不超過 120 個字」會紅。
- 兩邊要擇一:改預期值為「至多 121(含…)」,或寫明包一層。

## F14 「每一行開頭帶『依假設成立』」與其他必須固定的輸出句互相抵觸

severity: minor
blocking: 否。

引句:「輸出每一行開頭帶「依假設成立」字樣」

- `budget` 的 S20 要求沒有假設檔時輸出固定一句「這個專案沒有效能假設檔」,「只量了一種資料量」「略過了幾列」「擋下:」也是固定句首。這些都不以「依假設成立」開頭。
- S8 預期值表寫的是「含」,與「開頭」不同。
- `budget --json` 的輸出形狀完全沒寫,「每一行」在 JSON 下沒有意義。
- 結果檔的 `route` 含 `?` 或 `@` 時,是「略過並計數」還是「列成假設檔沒宣告(印第幾個端點)」,範圍 4 沒寫。範圍 14 只說訊息不印原文,沒寫這一列去了哪。

## F15 空的、極端的假設檔與各欄值域沒有定義

severity: minor
blocking: 否。

引句:「全域:`format`(必填,目前只認整數 1)、`engine` 與 `engine_major`(必填)」
引句:「`distinct`(絕對數,或 0 到 1 之間代表佔列數的比例)」
引句:「時間窗秒數由 `--window-seconds` 給,沒給就是 86400」

- 全域欄位清單沒提 `tables`、`endpoints`。它們缺了、是空物件、是清單,格式錯還是略過,沒寫。
- `distinct: 1` 是「一種值」還是「100%」,`distinct: 0.5` 在絕對數的讀法下是不是合法,沒寫。
- 沒寫值域的欄位:`null_frac` 可不可以是 5,`skew.top` 的和可不可以大於 1、可不可以是空清單,`error_rate` 範圍,`peak_rps` 可不可以小於 `rps.expected`。
- 「要是整數」對 `2e6`、`5.0` 的判法也沒寫。實跑:`json.loads('{"rows": 2e6}')` 得到 `2000000.0`,`isinstance(json.loads("5.0"), int)` 為 `False`。
- `--window-seconds` 給 0、負數、`nan`、小數時行為沒寫。請求數 = `rps.expected` × 窗可為小數,但輪廓「請求數」像整數。
- `profile --source assumptions` 讀到格式錯但仍是合法 JSON 的假設檔時怎麼辦,沒寫。只有 `budget` 與 `calibrate` 明寫回 2,`profile` 沒寫,而 `rps.expected` 缺會直接當掉。

## F16 「剛好等於不提醒」用浮點數照字面算會在小數邊界翻面

severity: minor
blocking: 否。

引句:「實測大於 `expected` 乘門檻、或小於 `expected` 除以門檻」

- 每秒次數可以是小數。實跑(python3.14):

```
0.7*3 = 2.0999999999999996   63/30 = 2.1   measured>expected*3 → True
```

- `rps.expected = 0.7`、門檻 3、實測 63 個請求落在 30 秒窗(2.1),恰是三倍,卻會提醒。
- 表大小用整數不受影響,端點流量與 `peak_rps` 會碰到。
- spec 沒寫用精確小數(Decimal 或有理數)比較,或加容差。

## F17 讀取頁數基線的邊界沒寫:基線不存在、重複列、`pages` 型別

severity: minor
blocking: 否。

引句:「加 `--baseline <上一次的結果檔>` 時」
引句:「同一個端點同一種資料量有多列:取次數最大的那列,並印一行說有重複列。」

- CI 第一次跑時,基線檔路徑指到不存在的檔。範圍 14 說「讀不了」回 2,範圍 7 說「沒給 `--baseline` 就不做」,沒寫「給了但不存在」。照字面這個最常見的情境第一次就失敗。
- 範圍 4 的重複列取次數最大那列,範圍 7 比的是 `pages`。重複列的 `pages` 取哪一列(那列自己的,還是各列最大)沒寫,次數相同時取哪一列也沒寫。
- 這兩種都會讓同樣輸入因實作選擇而一邊提醒、一邊不提醒。
- `pages`、`queries` 為 `2.0`、`true` 時,「值不合法略過」的判準沒寫。

## F18 `calibrate` 對只含一類資料的輪廓,輸出哪種提醒有兩種讀法

severity: minor
blocking: 否。

引句:「這份輪廓沒有端點流量,只比得了表」
引句:「假設檔有宣告、輪廓沒有對應列(或那一格是空值)→ 列「沒有實測」」

- 資料庫累計統計輪廓 `tables` 是空的,表大小輪廓 `endpoints` 是空的。
- 對一份只有表的輪廓,假設檔宣告的 500 個端點是各印一行「沒有實測」,還是只印那一句總說明?兩句字面都成立。
- 反過來,累計統計輪廓沒有 `tables`,那句對稱的總說明沒寫。
- 一次只能吃一個 `--measured`,所以要同時比表和端點得跑兩次,每次都會對另一類印滿「沒有實測」,卻沒有合併兩份輪廓的辦法。

## F19 路由樣板檢查擋不到百分比編碼,前導斜線假設也只驗過一種框架

severity: minor
blocking: 否。

引句:「鍵裡出現 `?` 或 `@` 就判格式錯」

- 原始路徑若是 URL 編碼(例如 `/lookup/user301%40example.test`),不含 `?`、`@`,會通過檢查,而且會原樣印進訊息與輪廓。
- 範圍 14 的「第幾個端點」保護也只在含這兩字元時啟動。
- ⚠ 交編排者:範圍 1 強制路由「以 `/` 開頭」,並教專案「直接抄框架回報的路由樣板」。
  - 卷證(`raw/12-builtin-summary.md`)只量了 minimal API 風格,路由都帶前導斜線。
  - ASP.NET Core 屬性路由(控制器)回報的 `http.route` 是否帶前導斜線,我沒有實測,只憑記憶覺得有版本差異。
  - 若不帶,「抄來的樣板」會被 `check` 判格式錯,與 S3 預期值表的 `/customers/lookup/{email}` 形狀不同。

## F20 資源上限只管了逾時,沒管輸出大小與檔案大小

severity: minor
blocking: 否。

引句:「一行一個 JSON 物件」
引句:「任何一道失敗,整次取數就當失敗,不輸出部分結果」

- 範圍 12 只限了行數(5000、2000),沒限 `psql` 標準輸出的位元組數。累計統計的查詢文字欄是完整文字(輸出端才截 2000 字),大型 ORM 查詢文字可能很大,全收進記憶體才處理。
- 本 repo 已有先例:file: `scripts/lumos:47367` 的 `_lint_wt_fsize_cap` 對外部工具輸出設上限,spec 沒說要不要照做。
- 範圍 6 的本機指標檔可能是整天的逐筆紀錄,要為 `trace_id` 對回端點存一份表、為分位數存所有延遲,記憶體隨請求數成長,也沒有檔案大小或單行長度上限。
- `Ctrl-C` 與例外寫了先收子程序,CI 取消用的 SIGTERM 沒寫。伺服器端 10 秒上限會兜住,所以只是殘留幾秒。
- `psql` 輸出的編碼沒寫:資料庫編碼不是 UTF-8 時,用 UTF-8 解碼可能丟例外。

## F21 檔案編碼與 JSON 解析器行為的處理沒寫

severity: minor
blocking: 否。

引句:「一行一個 JSON 物件」

- 實跑(python3.14):

```
json.loads('\ufeff{"a":1}')  →  JSONDecodeError: Unexpected UTF-8 BOM
json.loads('{"a": NaN}')     →  {'a': nan}   (預設接受非標準 NaN)
json.loads("1"*5000)         →  ValueError: Exceeds the limit (4300 digits) ...   (不是 JSONDecodeError)
```

- C# 專案常見的 `new StreamWriter(path, false, Encoding.UTF8)` 會寫 BOM。
  - 結果檔因此被整份擋下(回 2)。
  - 本機指標檔的第一行會被當作「讀不懂的行」靜默略過並計數。
- 「合法 JSON」是否容忍 `NaN`、`Infinity`,有兩種讀法:整份擋下,或當成非有限值,那一列略過。兩者結束碼不同(2 對 0)。
- 5000 位的整數用 `except json.JSONDecodeError` 接不到,按 S27 的「不丟例外」就會漏。
- 要寫明讀檔用 `utf-8-sig`、嚴格解析器(拒 `NaN`),以及接哪些例外類別。

## F22 `--live`、`--file`、`--source` 的組合沒有定義

severity: minor
blocking: 否。

引句:「一段寫死在工具裡的固定文字,不收使用者或設定檔給的 SQL」
引句:「查詢只有這幾道:角色檢查」

- `--source pg-stat-statements` 不給 `--file` 也不給 `--live`、兩個都給、`pg-table-sizes` 配 `--file`,各自怎麼辦沒寫。
- 範圍 12 說「`--no-query-text`」寫在 `--live` 下,`--file` 也有同樣的文字外洩面,有沒有這個旗標沒寫。
- ⚠ 範圍 12 的「一段寫死的固定文字」是單數,且寫了「任何一道失敗,整次取數就當失敗」。一種讀法是每次 `--live`(不論哪個轉接)都送出角色檢查、累計統計、表大小三道。這樣沒裝 `pg_stat_statements` 的資料庫(42P01)連 `pg-table-sizes` 也失敗。另一種讀法是每個轉接只送自己那幾道。範圍 12 的失敗表又寫「對應的那張表不輸出」,偏向後者,但沒有直接說。建議明寫。

## F23 階段切分:第一階段登記的子指令包含第三階段才有的 `calibrate`

severity: minor
blocking: 否。

引句:「新指令與四個子指令都登記進指令說明表」
引句:「`calibrate` 是第三階段才有的子指令」

- 範圍 14 說第一階段就落地,並登記四個子指令。照字面第一階段會把一個不存在的 `calibrate` 登記進說明表,而且「每個子指令都有什麼時候用說明」的守衛測試會要求它有說明。
- 回退節說第三階段回退只拿掉 `calibrate`,沒說指令表那一行也要退。
- S20(第一階段,scope:14)與 S41(第三階段,scope:14)綁同一個範圍但分屬兩個階段,所以「範圍 14 的哪一部分哪一階段做」只靠註解。

## 唯讀防線與正式庫的實務隱患對照

- 唯讀防線:實驗 14 的 B1–B3 與我重跑的複合語句都在同一個 `-c` 交易裡,寫入被擋(25006、25001)。這條成立。
- 連線資訊外洩:F4(預設連本機)與 F7(埠號)是這個鏡頭下的主要缺口。
- 查詢文字敏感內容:F9(本機指標檔)是真缺口,F10 是誤擋過多。PG18 的 `SELECT INTO`、`CREATE TABLE AS` 常數都被正規化,沒有洩漏。
- 對正式庫負載:F5、F20。其餘(5 秒、1 秒、10 秒、20 秒)與實驗 14 對得上,無 finding。
- 併發:兩人同跑是兩條唯讀連線,spec 已寫明,無 finding。
- 回退:順序與內容一致,無 finding。

## 實跑留下的容器與映像

- 起過並已 `docker rm -f` 移除:`lumos-seat-bj-sonnet-pg18`(postgres:latest,埠只綁 127.0.0.1:55418)、`lumos-seat-bj-sonnet-pg16`(postgres:16-alpine)、`lumos-seat-bj-sonnet-pg17`(postgres:17-alpine)。
- 沒有拉任何新映像,三個都是本機既有映像。
- 沒動 `lumos-seat-zq-pg`(別人的容器)。
- 暫存都在 `/tmp/lumos-seat-work/效能假設檔與查詢預算/邊界-sonnet/`。

最嚴重 severity 是 major;blocking 共 9 條(F1–F9)。
