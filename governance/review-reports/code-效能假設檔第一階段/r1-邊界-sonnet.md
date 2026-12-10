severity: major

臨時目錄已刪(`rm -rf /tmp/lumos-seat-work/code-效能假設檔第一階段/邊界-sonnet` 已跑,上層目錄還在)。我用 `python3.14 scripts/lumos perf-assume` 在臨時目錄跑了約 230 個輸入。其中 3 個讓程式出現問題,另有 4 個計劃沒寫清楚的情況標 ⚠ 交編排者。

### F1 假設檔裡有孤立代理字元的端點鍵,會讓 `profile --source assumptions` 丟出錯誤堆疊
severity: major
blocking: 是
引句:「print(_json.dumps(out, ensure_ascii=False, default=_pa_jsonable))」
file: `scripts/lumos:49799`

- 重現:假設檔 `endpoints` 放一個鍵 `"GET /1\ud800b"`(JSON 檔裡寫成 `\ud800` 跳脫序列),內容其餘合法。
  - `check` 與 `check --json` 都回 0,因為印名字前先過清理函式,代理字元被換掉。
  - `profile --source assumptions` 回 1,錯誤輸出出現 `Traceback ... UnicodeEncodeError: 'utf-8' codec can't encode character '\ud800' in position 907: surrogates not allowed`,標準輸出是空的。
- 原因:`\S+` 與 `_pa_validate` 都放行這個鍵,所以 `_pa_need` 的驗證會過。`profile` 輸出的 `route` 是原文,不過 `_pa_name`,`ensure_ascii=False` 的 `print` 在標準輸出編碼時炸掉。
- 違反:範圍 14 的結束碼只有 0 與 2,以及「不印錯誤堆疊」。
- `_pa_dispatch` 只攔 `ArithmeticError`,所以這個例外會穿出去。
- 對照:budget 的結果檔路由走 `_pa_name`,沒有這個問題。

### F2 `check` 的「假設檔是空的」提醒,遇到只有不認得的鍵的檔就不出現
severity: minor
blocking: 否
引句:「if not tables and not endpoints and not F:」
file: `scripts/lumos:49543`(約略位置,取自 patch 第 219 行)

- 重現:`{"version":1,"engine":"postgresql","engine_major":18,"foo":1}`,結果只印 `提醒:假設檔:有不認得的鍵(略過):foo`,回 0,沒有「假設檔是空的」。
- 計劃範圍 1 寫的是「兩個都沒有或都是空的,check 印一行提醒」。測試只涵蓋「都空但另有格式錯」。
- 條件裡的 `not F` 把「提醒級」的發現也算進去了,所以只有 remind 時也被壓掉。

### F3 一份 4 MiB 以內的檔,可以讓 `check` 跑到幾乎不結束,或印出 70 MB
severity: minor
blocking: 否
引句:「if not isinstance(back, list) or cname not in back:」
file: `scripts/lumos:49564`(約略位置,取自 patch 第 265 行)

- 重現:兩個欄位 a、b 互相宣告相關,b 的清單把 a 放在最後。b 的清單有 N 個其他名字,a 的清單有 N 個 `"b"`。
  - 外層迴圈對 a 的每個 `"b"` 都去掃 b 的整張清單,是 N 平方。
  - N=20000(0.25 MB)跑 4.1 秒、N=40000(0.5 MB)13 秒、N=80000(1.0 MB)49 秒。N=250000(3.9 MB,在 4 MiB 上限內)超過 90 秒仍未結束。
- 另一個形狀:`correlated_with` 放 60 萬個不存在的 `"z"`,檔案只有 2.4 MB,每個都產生一筆格式錯,標準輸出約 72.6 MB。
- 範圍 14 的大小上限只擋檔案大小,不擋時間與輸出量。單人自用的威脅模型下我只標 minor。

### 計劃沒寫清楚,標 ⚠ 交編排者(我不自己定對錯)

- ⚠ `latency_budget_ms: null` 不報錯,回 0。`error_rate: null`、`rw: null`、`calibrate_ratio: null`、`skew: null` 都報格式錯。計劃寫「選填」,沒說 `null` 算不算有寫。
  - 引句:「if lat is not None:」
- ⚠ 零寬空白 U+200B 通過 `_out_clean`,原樣印到終端與 `--json`。例:`GET /1<U+200B>b` 印出來看起來像 `GET /1b`,能做視覺偽裝。
  - RLO(U+202E)、isolate(U+2066)、ESC、C1 控制碼、NUL、BOM 都被換成空白。
  - 計劃規定用既有清理函式,所以這是既有函式的邊界。
  - 引句:「return _out_clean(v, _PA_NAME_LEN)」
- ⚠ 巢狀大括號的處理:`{x{y?}}` 放行,`{x?{y}}` 判格式錯。
  - 原因:`re.sub(r"\{[^{}]*\}","")` 只做一輪,先拿掉最內層。
  - 計劃只寫「成對大括號包住的樣板段整段拿掉」,沒說巢狀怎麼算。
  - 引句:「return any(ch in re.sub(r"\{[^{}]*\}", "", route) for ch in "?@%")」
- ⚠ 三個小項:
  - `profile --window-seconds 1000000000` 回 2,訊息卻說「要是正整數」。上限是 `[0-9]{1,9}`,計劃沒寫上限。
  - 沒有假設檔又沒給 `--results` 時,`budget` 回 2(要給 --results);計劃預期值表 S20 寫的是「各一行說明、結束碼 0」。
  - `--repo` 指向不存在的目錄,視同沒有假設檔,回 0。

### 確認沒問題的(多數過關)

- 型別錯、缺鍵、數字邊界、日期、路由寫法、檔案層、旗標、`--json` 形狀都符合計劃。
  - 型別與缺鍵:各欄位給字串、布林、null、清單、物件都報格式錯,沒有堆疊。
  - 數字:`10**15` 剛好過、`10**15+1` 報格式錯;`5.0`、`2e6` 不算整數;`1e-400`、`-0`、`-0.0` 通過;`1e999999` 報格式錯;5000 位整數與指數 `1e9999999999999999999999` 回 2 且沒有堆疊。
  - 日期:明天提醒、後天格式錯、90 天不提醒、91 天提醒、2 月 30 日、`2100-02-29`、全形數字、`20261208`、週曆、尾端換行都符合預期。
  - 檔案層:空檔、BOM、雙 BOM、latin-1、UTF-16、NaN/Infinity、重複鍵、深巢狀 10 萬層、剛好 4 MiB 與多 1 位元組、目錄當檔案、無讀取權限、`.lumos` 是檔案、懸空連結都符合預期,沒有堆疊。
  - 旗標與輸出:用不到的旗標一律回 2,`--window-seconds` 各種怪值回 2。`--json` 輸出恰為一行合法 JSON,擋下時標準輸出為空,`profile` 標準輸出是單行 JSON 或空。
- 圖譜鏡頭:這次沒附固定席節點(鏡頭計算超時),也沒有備援段,所以沒有節點可逐條答。

### 試過的輸入簡表(每組都實跑,「對」代表符合計劃)

| 類別 | 輸入 | 結束碼 | 判斷 |
|---|---|---|---|
| 型別 | rps.expected 為字串、布林、null、清單;rps 為數字;endpoints 為清單;tables 為字串或 null;端點值為數字;欄位為清單 | 2 | 對 |
| 型別 | skew 為 null、空清單、uniform 帶多餘鍵、top 含布林;correlated_with 為字串、`[1]`、null;columns 為 null | 2 | 對 |
| 型別 | latency_budget_ms 為 null | 0 | ⚠ 見上 |
| 型別 | latency_budget_ms 為清單、p50 為負、p99 為字串 | 2、2、0(提醒不認得的鍵) | 對 |
| 型別 | error_rate、rw、calibrate_ratio 為 null;source 為 null、清單、`Assumed`;version 為 `true`、`"1"`、`1.0` | 2 | 對 |
| 缺鍵或多鍵 | `{}`;只有 version;空 tables 與 endpoints;含不認得的鍵 | 2;2;0 提醒空;0 | 最後一項見 F2 |
| 數字 | rows 的 expected 為 `2e6` 或 `2000000.0`;high 為 `10**15+1` | 2 | 對 |
| 數字 | high 為 `10**15`;rps.low 為 `1e-400`、`-0`、`-0.0` | 0 | 對 |
| 數字 | rps.expected 為 `1e999999`;5000 位整數;指數 `1e9999999999999999999999` | 2 | 對,無堆疊 |
| 數字 | calibrate_ratio 為 `1.0000`;engine_major 為 `18.0` 或布林 | 2 | 對 |
| 數字 | calibrate_ratio 為 `1.0000000000000000000000000000001` | 0 | 對(精確數) |
| 數字 | skew top `[0.2,0.4,0.07,0.33]`、`[1]`;distinct 為 1、0.5 | 0 | 對 |
| 數字 | distinct 為 0、1.0、1.5;null_frac 為 7 或布林;max_queries 為 2.0 或 -1;peak 小於 expected;growth 為字串 | 2 | 對 |
| 數字 | `avg_row_bytes: 1.5` | 0 | 對(計劃只要求整數的幾項) |
| 數字 | 欄位自己相關自己 | 0 | 計劃沒寫,放行 |
| 字串 | 路由含 ESC 序列、RLO、isolate、NUL、DEL、C1、OSC、U+0085;很長;中文;表情 | 0 | 對:`check` 與 `--json` 都清乾淨,`--json` 仍是一行合法 JSON |
| 字串 | 路由含 U+200B | 0 | ⚠ 原樣印出 |
| 字串 | 路由含孤立代理字元 | check 0、profile 1 | F1 |
| 字串 | 表名、欄位名、不認得的鍵、相關欄位名含 ESC 或 RLO;很長的表名 | 2 | 對,截到 120 字加省略符號 |
| 字串 | 空字串當表名或欄位名 | 2、0 | 訊息主詞為空,可讀性差,不算違規 |
| 字串 | 重複鍵名含 ESC | 2 | 對,「擋下:」且已清理 |
| 路由 | `{id}`、`{id?}`、`{id:int}`、`{id:int?}/items`、不成對 `{` 或 `}`、`{}`、`{123}` | 0 | 對 |
| 路由 | `/orders/{id}?page=2`、大括號外的 `@` 與 `%` | 2 | 對 |
| 路由 | 大括號內的 `@` 與 `%` | 0 | 對 |
| 路由 | 巢狀 `{x{y?}}` 與 `{x?{y}}` | 0 與 2 | ⚠ 見上 |
| 路由 | `GET orders/{id}`;`/orders/12345`;`/orders/１２３`;`/orders/²` | 0 | 對,皆為提醒 |
| 路由 | 尾端斜線、只有 `/` | 0 | 對 |
| 路由 | 小寫方法、空路由、`GET`、只有路徑、方法與路由間兩個空白、tab、換行 | 2 | 對 |
| 日期 | 今天、90 天前、91 天前(measured 不提醒)、`2024-02-29`、明天、後天、`9999-12-31`、`0000-01-01` | 0、0、0、0、0 提醒、2、2、2 | 對 |
| 日期 | 91 天前的 assumed 或 estimated | 0 | 對,提醒 |
| 日期 | `2026-02-30`、`2100-02-29`、`2026-2-3`、帶時間、全形、`20261208`、週曆、尾端換行、前導空白、整數、null | 2 | 對 |
| 檔案層 | 空檔、全空白、截斷、尾逗號、NaN、Infinity、重複鍵、UTF-16、latin-1、雙 BOM | 2 | 對,「擋下:」且無堆疊 |
| 檔案層 | 最外層為清單、字串、null | 2 | 對 |
| 檔案層 | 單 BOM | 0 | 對 |
| 檔案層 | 深巢狀 10 萬層(清單與物件) | 解析成功,未報格式錯 | 對,以格式錯回 2 是因為我的測試檔缺 engine |
| 檔案層 | 剛好 4 MiB;4 MiB 加 1 | 0;2 | 對 |
| 檔案層 | 假設檔路徑是目錄、無權限、懸空連結 | 2 | 對 |
| 檔案層 | `.lumos` 是檔案 | 0 | 對,視為沒有假設檔 |
| 檔案層 | `--repo` 不存在 | 0 | ⚠ 見上 |
| 結果檔 | `--results` 為不存在檔、目錄、空字串、空檔、NaN、重複鍵 | 2 | 對 |
| 結果檔 | version 為 2、`true`;kind 錯;rows 為物件或 null;最外層為清單 | 2 | 對 |
| 結果檔 | 列不是物件、queries 為字串、布林、負數、`10**15+1`、`1e999999`;size 為 `Small`、清單、物件;方法為空、`GÉT`、`GET `;路由為空、含 `?`、含換行、含全形空白 | 0 | 對,略過並計數 |
| 結果檔 | 小寫與混合大小寫的方法 | 0 | 對,轉大寫後比對,上限與增長提醒照出 |
| 結果檔 | 單一資料量、重複列 | 0 | 對,有說明行 |
| 結果檔 | 上限 0 且量到 1;上限 0 且量到 0 | 0 | 對,前者提醒、後者不提醒 |
| 結果檔 | 結果檔 BOM | 0 | 對 |
| 結果檔 | queries 為 `10**15`,小大資料量相同 | 0 | 對 |
| 結果檔 | 結果檔深巢狀 10 萬層 | 0 | 對,略過 1 列 |
| 旗標 | `check` 配 `--window-seconds`、`--source`、`--results` | 2 | 對 |
| 旗標 | `profile` 配 `--json` 或 `--results`;`budget` 配 `--source` 或 `--window-seconds` | 2 | 對 |
| 旗標 | `--window-seconds` 給 0、-1、1.5、1e3、空字串、`" 5"`、`"5 "`、`5\n`、全形 ５、阿拉伯數字 ٣、`0x10`、`+5` | 2 | 對 |
| 旗標 | `--window-seconds` 給 `007` 與 `999999999` | 0 | 對 |
| 旗標 | `--window-seconds 1000000000` | 2 | ⚠ 見上 |
| 旗標 | `--source` 給 `Assumptions`、空字串、`baseline` | 2 | 對 |
| 旗標 | 沒給子指令、子指令拼錯或大寫、`check` 多一個位置參數、`--repo` 沒給值 | 2 | 對,訊息是繁中的「擋下:」 |
| 旗標 | `--res`、`--window` 縮寫 | 0 | argparse 預設縮寫,未擋 |
| 沒有假設檔 | `check`、`check --json`、`profile --source assumptions`(含 `--window-seconds 5`)、`budget --results`(不存在的檔) | 0 | 對 |
| 沒有假設檔 | `budget` 沒給 `--results` | 2 | ⚠ 見上 |
| 輸出 | `check --json` 與 `budget --json` | 0 | 對,一行合法 JSON,錯誤輸出為空 |
| 輸出 | `profile` | 0 | 對,標準輸出一行 JSON,錯誤輸出為空 |
| 輸出 | `profile` 帶假設檔 | 0 | 對,6 個端點約 10 MB 輸出,25k 端點 1.4 秒 |
| 規模 | 25k 端點 3.5 MB | 0 | 對 |
| 規模 | 20 萬個不認得的鍵、1.5 萬張表 | 2 | 檔案超過 4 MiB 上限,被正確擋下 |

共 3 條 finding,最高等級 major。
