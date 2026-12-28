severity: minor

## F1 共用帳本連 zip 找結尾記號時讀過的位元組也算,內層帶註解的正常壓縮檔會被誤擋(be-api-compat)
severity: minor
blocking: 否
引句:「self._keep(most - fh.left)」
依據: repro: `python3.14 -I e.py`(在我的臨時目錄,分別載入 074ff19c0 版與 HEAD 版的 `leak_scan_guard.py`,呼叫 `unpack`)
```
外層 zip 裝 N 支內層 zip,每支內層是一個 80,000 位元組的未壓縮檔;commented 版多一段 40 位元組的 archive comment
100 commented | old_guard | ok 100 items          100 commented | new_guard | ok 100 items
140 commented | old_guard | ok 140 items          140 commented | new_guard | Unscannable: 標頭太大或太多(延伸標頭、目錄或稀疏檔的對照表)
140 plain     | old_guard | ok 140 items          140 plain     | new_guard | ok 140 items
```
歸因:有證據的修復回歸。同一份輸入,修前打得開,修後掃不了(上面輸出)。

- **走到哪**:`_zip` 把 `ZipFile()` 開檔時讀過的所有位元組都記進整支共用的 8 MiB。zip 帶註解時,標準庫為了找結尾記號會回頭讀最多 65,558 位元組,讀完就丟,並沒有「讀完還留著」。
- **壞在哪**:約 128 支帶註解、每支 64 KiB 以上的內層 zip 就用完額度。這裡內容只有約 11 MB、140 個內層檔,遠低於 64 MiB 與 10,000 個項目的上限。
- **哪些檔會帶註解**:`git archive --format=zip` 的輸出一定帶註解,內容是提交編號。
- **後果**:不漏掃。會多一筆 `lumos-unscannable-archive`,可以逐筆放行。訊息寫「標頭太大」,跟實際原因對不上。這種組合少見,所以列 minor。
- **修法方向**:記帳只算目錄本身(`z.infolist()` 對應的大小),讀取額度另外管。

同一本帳的另一個細節(只讀程式推算,沒跑):目錄和檔名一起算,所以 `_KEPT_MAX` 註解裡的「一萬個項目、每個約 800 位元組」實際只剩大約一半。名字平均三、四百字的 10,000 項 zip 就會超過。

## 上一輪重大問題有沒有修好(三問)

1. **行為證據**:我排隊跑了兩支測試。
   - `t_secret_scan_archive_memory` 那組含整次推送那支,70 項全過。隨機組合最高 94 MB;四支長檔名 59 MB,四支中等長檔名 57 MB。
   - `t_secret_scan_archive_names_counted` 3 項全過。
   - 修前版本的 290 MB 與 462 MB 我沒有重跑,所以「從多少降到多少」我沒有親自比對。
2. **相鄰路徑**:
   - 路徑截短:`tree_path` 本來就只取後 800 個位元組,後 800 個字編碼後一定涵蓋那一段,結果和修前相同。指紋、命中對回、放行用的是 `it.name` 與內容雜湊,不受影響。NUL 檢查與巢狀裡的檔名仍用完整的 `rel`。
   - 名單上限:`|外層 ∪ 前 5,000 個裡面的| + |more|` 和修前的合計相同,沒有少報。被拿去問的 5,000 個從「排序後前 5,000」變成「先遇到的前 5,000 再排序」,只影響超過上限時那行提醒點名哪幾支。
   - 占位代號:排在最後,只印前幾支,不會印出來;清單沒有去重,筆數照實。
   - 分批:單支超過上限時仍自成一批,沒有檔落在批次外。`_ss_ml_add` 傳的 `what[1]` 是路徑位元組,`len` 可用。
3. **新發現修前修後**:只有 F1,結果見上。

## 沒寫成發現的記憶體觀察
`chr(sys.maxunicode)` 每次都產生新物件。實測 100 萬個占位約 69 MB,`more` 集合也隨項目數線性長。要到 GB 級需要上千萬個項目,照我的推估,推送的時間上限會先到(沒實跑)。這只吃記憶體、不漏掃。

## 固定席筆記
- **`Systems/secret-scan`**:上限的說法與新增的 PITFALL 跟程式一致。F1 不違反它寫的合約。
- **`lumos-cli-read`、`測試假綠形態`、`guard-kill`、`design-loop`、`bound-tests-gate`**:這次修補沒碰它們的合約所管的 search、guard kill、處置閘與合約測試閘,判不影響。
- **其餘只列名的節點**:沒逐篇讀。
- **新增殘留**:固定席資料寫「算不出來」。r4 修補的檔案清單裡沒有 `residual-index.json` 或 `.governance-log.jsonl`,完整範圍我沒查。

## 證據包
誤報: E46d47931d685, E5b998905b84d, Ec1cd4b02cdd4, E9693bbcc1022, Ec47b838ffd64, E1563e932858e, E928eb03e5c71, Ea6d2376a64ee, E2ac36dc637c6, E3d787d840112, Ed08660965034, Ec033ab70169b, E537defdaaeea, Ee33824c83500 理由:第一筆是複雜度告警,不是行為問題;其餘指到的行是 `with` 內開檔、自家的 `open` 方法或遞迴呼叫,或由 `close()` 收掉的批次檔。

棧別題:
- **Efd5da2dd1c6e、E876b46d7022a、Ec13ee3166176**:同意不適用。
- **Eec3e726527a6**:綁的記憶體測試我跑過是綠的。
- **Ef346573f6e5f**:綁的 `t_secret_scan_batches` 我沒跑。

角色卡:`be-authz` 不適用,沒有端點。`be-api-compat` 對上的只有 F1。

## 沒驗到的
- 沒跑真的 gitleaks 端到端。
- 沒做改壞測試。
- 沒在 Linux 上驗量記憶體的測試;它們用 `tracemalloc` 算配置量,從程式看不依賴系統單位。

我的臨時目錄已用指定的那一行刪掉。

模型識別碼 claude-sonnet-5-6。總結:上一輪的記憶體問題在我跑的測試裡守住了,沒找到漏掃或少報;只有一個少見輸入下的誤擋(F1,minor)。
